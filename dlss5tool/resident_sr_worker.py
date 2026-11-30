"""One-shot isolated NVDEC -> CUDA VSR -> existing NVENC owner.

Private inherited JSON pipe; device pointers stay inside this process. Native
work starts only after the parent arms its Windows kill-on-close Job.
"""
import gc
import json
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
WORKER_FLAG = '--resident-sr-worker'
MAX_MESSAGE = 128*1024


def run(request, notify):
    import ctypes as C
    from fractions import Fraction
    import av
    from av.codec.hwaccel import HWAccel
    from dlss5tool.cuda_session import CudaSession, bind, check
    from dlss5tool.cuda_frame import FrameTiming
    from dlss5tool.cuda_nv12 import CudaNv12Converter
    from dlss5tool.cuda_vsr import CudaVSR
    from dlss5tool.gpu_video_export import NativeGpuVideoWriter
    from dlss5tool.memory_budget import memory_scope, memory_allocation, require_memory_headroom
    from dlss5tool.shared_cache_budget import SharedCacheBudget
    from dlss5tool.export_metrics import ExportTelemetry
    from dlss5tool.resident_sr import safe_path, source_identity

    # This is a disposable worker. FFmpeg's Python logging callback can deadlock
    # native decoder threads; no global logging change is made in the GUI.
    av.logging.restore_default_callback()
    plan, components = request['plan'], request['components']
    hdr = plan.get('color_profile', 'srgb') != 'srgb'
    multiplier = plan.get('multiplier', 1)
    if components.get('pyav') and (av.__version__ != components['pyav'] or
            {name:list(version) for name,version in av.library_versions.items()} != components.get('av_libraries')):
        raise RuntimeError('PyAV/FFmpeg libraries differ from resident conversion acceptance')
    width, height, scale = plan['width'], plan['height'], plan['scale']
    rate, total = Fraction(plan['rate']), plan['frames']
    source = safe_path(request['source'], exists=True)
    output = safe_path(request['staging'])
    if source_identity(source) != request['source_identity']:
        raise RuntimeError('Source changed after export preflight')
    component_keys = (('p010_ptx', 'hdr_vsr_library', 'hdr_pack_ptx', 'hdr_ptx') if hdr else ('nv12_ptx',))
    consumer_keys = (('device_host',) if plan.get('nr') else ()) + (('device_worker',) if multiplier > 1 else ())
    if components.get('analysis_ptx'):
        consumer_keys += ('analysis_ptx', 'analysis_tables')
    for key in (*component_keys, *consumer_keys, 'native_library', 'sdr_ptx'):
        path = safe_path(components[key], exists=True)
        from dlss5tool.cuda_vsr_runtime import sha256
        if sha256(path) != components.get('component_hashes', {}).get(key):
            raise RuntimeError('Resident component changed after preflight: '+key)
    from dlss5tool import paths
    if sha256(paths.runtime_root()/'vsr-cuda/manifest.json') != components.get('cuda_vsr_manifest'):
        raise RuntimeError('CUDA VSR pair changed after preflight')
    pool = SharedCacheBudget(request['pool']) if request.get('pool') else None
    telemetry = ExportTelemetry()
    cuda = converter = vsr = writer = container = stream = iterator = frame = None
    consumers = None
    hashes = []
    vram_admission = None
    completed = False
    try:
      with memory_scope(pool):
        with telemetry.measure('initialize'), memory_allocation(
                512*1024**2+width*height*64+(width*height*scale*scale)*24, stage='resident_sr_initialize') as ticket:
            cuda = CudaSession(plan['adapter']['cuda_index'])
            expected_luid = ((plan['adapter']['luid_high'] & 0xffffffff)<<32)|plan['adapter']['luid_low']
            if cuda.luid != expected_luid:
                raise RuntimeError('Actual CUDA adapter differs from the selected physical GPU')
            from dlss5tool.device_memory import admit_plan
            vram_admission = admit_plan(cuda, plan, encoder=True)
            if components.get('analysis_cpu'):
                from dlss5tool.analysis_quantization import cpu_fingerprint
                if components['analysis_cpu'] != cpu_fingerprint():
                    raise RuntimeError('Analysis CPU dispatch changed after preflight')
            with cuda.current():
                container = av.open(str(source), mode='r', timeout=(20, 60), hwaccel=HWAccel('cuda',
                    device=plan['adapter']['cuda_index'], allow_software_fallback=False, is_hw_owned=True,
                    options={'primary_ctx':'0', 'current_ctx':'1'}))
                stream = container.streams.video[0]
                stream.codec_context.thread_count = 1
                if not stream.codec_context.is_hwaccel:
                    raise RuntimeError('Resident export requires confirmed NVDEC decoding')
                iterator = container.decode(stream)
                if hdr:
                    from dlss5tool.cuda_p010 import CudaP010Converter
                    converter = CudaP010Converter(cuda, components['p010_ptx'], width, height,
                                                 color_profile=plan['color_profile'])
                    vsr = CudaVSR(cuda, width, height, scale, log_path=request['native_log'],
                        library_path=components['hdr_vsr_library'],
                        cudart_directory=components['cudart_directory'], runtime_directory=components['runtime_directory'],
                        color_profile=plan['color_profile'], hdr_ptx=components['hdr_pack_ptx'])
                else:
                    converter = CudaNv12Converter(cuda, components['nv12_ptx'], width, height)
                    vsr = CudaVSR.from_runtime(cuda, width, height, scale, log_path=request['native_log'])
                writer = NativeGpuVideoWriter(output, width*scale, height*scale, rate*multiplier,
                    audio_source=str(source), native_library=components['native_library'],
                    source_video_start=plan.get('source_video_start', '0'),
                    sdr_ptx=components['sdr_ptx'], cuda_session=cuda, device_input=True,
                    hdr_ptx=components.get('hdr_ptx'), hdr_metadata=plan.get('hdr_metadata'),
                    device_ordinal=plan['adapter']['cuda_index'], use_nvenc=True,
                    sdr_color_space=components.get('sdr_color_space', 'legacy'),
                    nvenc_preset='p5', rate_control='quality', quality_profile=plan['quality'], codec='hevc' if hdr else 'h264')
            def encode_frame(pixels, source_index=None, kind='real'):
                if request.get('audit'):
                    import hashlib
                    import numpy as np
                    snapshot = pixels._owner.download(pixels)
                    encoded_input = snapshot if hdr else np.ascontiguousarray(snapshot[..., 2::-1])
                    hashes.append(hashlib.sha256(memoryview(encoded_input)).hexdigest())
                with telemetry.measure('encode'):
                    writer.write_cuda_frame(pixels, strict_hdr=not (plan.get('nr') and kind == 'real'))
            if plan.get('nr') or multiplier > 1:
                from dlss5tool.device_consumers import DeviceConsumers
                config = dict(plan['consumer_settings'], render_gpu=plan['adapter']['id'],
                    color_profile=plan.get('color_profile', 'srgb'), frame_format='rgba16f' if hdr else 'rgba8',
                    color_primaries=plan.get('hdr_metadata', {}).get('color_primaries', 'bt709'))
                consumers = DeviceConsumers(cuda, width*scale, height*scale, rate, config, components,
                    Path(request['native_log']).parent, encode_frame,
                    validate_hdr=vsr._hdr_packing.validate if hdr else None, telemetry=telemetry)
            if ticket:
                ticket.consume(512*1024**2+width*height*64+width*height*scale*scale*24)
        notify('initialized', adapter_luid=cuda.luid)
        count = 0
        previous = None
        started_frames = last_progress = time.perf_counter()
        while True:
            require_memory_headroom(1, stage='resident_sr_frame')
            with telemetry.measure('decode'), cuda.current():
                frame = next(iterator, None)
            if frame is None:
                break
            timestamp = Fraction(frame.pts)*frame.time_base if frame.pts is not None else None
            interval = 1/rate
            if (timestamp is None or count >= total
                    or (count == 0 and timestamp != Fraction(plan.get('source_video_start', '0')))
                    or previous is not None and abs(timestamp-previous-interval) > max(Fraction(2, 1000000), interval/500)
                    or int(round(getattr(frame, 'rotation', 0)/90)) % 4):
                raise ValueError('Source frame count, CFR timeline or orientation differs from preflight')
            if (not hdr and frame.color_trc in (16, 18)) or frame.interlaced_frame:
                raise ValueError('Frame color/interlace contract changed during resident export')
            timing = FrameTiming(count, frame.pts, Fraction(frame.time_base), count == 0)
            with telemetry.measure('nv12_rgba'):
                decoded = converter.convert(frame, timing)
            with decoded:
                with telemetry.measure('super_resolution'):
                    processed = vsr.process_device(decoded)
                with processed:
                    if consumers:
                        consumers.feed(processed)
                    else:
                        encode_frame(processed)
            frame = None
            previous = timestamp
            count += 1
            now = time.perf_counter()
            if count == 1 or count == total or now-last_progress >= .2:
                notify('progress', frames=count, total=total,
                       encoded_frames=consumers.outputs if consumers else count, total_output_frames=total*multiplier)
                last_progress = now
        if count != total:
            raise ValueError('Source ended before the inspected frame count')
        consumer_result = consumers.finish() if consumers else dict(generated_frames=0)
        consumer_result['real_frames'] = count
        if multiplier > 1:
            # Endpoint holds are encoded by finish(), after the final source
            # progress. Publish their real count before draining/publication.
            notify('progress', frames=count, total=total, encoded_frames=count*multiplier,
                   total_output_frames=total*multiplier)
        frame_seconds = time.perf_counter()-started_frames
        # Release decoder frames and codec references while their owner is current.
        with telemetry.measure('decoder_close'), cuda.current():
            iterator.close(); iterator = None
            container.close(); container = None
            frame = stream = None
            gc.collect()
        with telemetry.measure('encode_finish'):
            writer.finish()
        audio_mode = writer.audio_mode
        writer = None
        if consumers:
            consumers.close(); consumers = None
        converter.close(); converter = None
        if source_identity(source) != request['source_identity']:
            raise RuntimeError('Source changed while exporting')
        result = dict(status='complete', route='resident-cuda-hdr-sr' if hdr else 'resident-cuda-sr',
            **consumer_result, output_rate=str(rate*multiplier), width=width*scale, height=height*scale,
            adapter=plan['adapter'], actual_luid=cuda.luid, audio_mode=audio_mode,
            frame_seconds=frame_seconds, frame_fps=count/frame_seconds, frame_hashes=hashes,
            audit=bool(request.get('audit')), performance=telemetry.snapshot(),
            vram_admission=vram_admission,
            decode_backend='NVDEC → CUDA VSR → NVENC', new_frames=count, cache_hits=0)
        if multiplier > 1:
            from dlss5tool.frame_generation import WARNING
            result.update(experimental=True, warning=WARNING)
        completed = True
        # The output is drained/muxed, and NVDEC/NVENC owners are released. The
        # parent retires this process before final publication, even if NGX
        # global shutdown blocks after feature destruction on this driver.
        notify('complete', result=result)
    except BaseException as error:
        from dlss5tool.memory_budget import pressure_details
        pressure = pressure_details(error)
        if pressure is not None:
            pressure['source_pid'] = os.getpid()
        notify('failed', error=(type(error).__name__+': '+str(error))[:4000], memory_pressure=pressure)
        raise
    finally:
        if writer:
            writer.abort()
        if consumers:
            consumers.close()
        if iterator:
            iterator.close()
        frame = iterator = None
        if container:
            container.close()
        container = stream = None
        gc.collect()
        if converter:
            converter.close()
        if vsr:
            vsr.close()
        if cuda:
            cuda.close()
        if pool:
            pool.close()
    return completed


def worker_main(handle, nonce):
    from multiprocessing.connection import PipeConnection
    connection = PipeConnection(handle, readable=True, writable=True)
    def notify(kind, **value):
        data = json.dumps(dict(version=1, nonce=nonce, pid=os.getpid(), kind=kind, **value)).encode('utf-8')
        if len(data) > MAX_MESSAGE:
            raise ValueError('Resident SR protocol message exceeds limit')
        connection.send_bytes(data)
    try:
        if not connection.poll(20):
            raise RuntimeError('Parent startup confirmation timed out')
        message = json.loads(connection.recv_bytes(MAX_MESSAGE).decode('utf-8'))
        if message.get('version') != 1 or message.get('nonce') != nonce or message.get('operation') != 'start':
            raise ValueError('Invalid resident export startup confirmation')
        try:
            if message['request'].get('mode') == 'preview':
                from dlss5tool.resident_preview_worker import run as preview_run
                def control():
                    from dlss5tool.memory_budget import require_memory_headroom
                    while not connection.poll(.2):
                        require_memory_headroom(1,stage='resident_preview_idle')
                    reply = json.loads(connection.recv_bytes(MAX_MESSAGE).decode('utf-8'))
                    if reply.get('version') != 1 or reply.get('nonce') != nonce:
                        raise ValueError('Invalid preview control envelope')
                    return reply
                preview_run(message['request'], notify, control)
            else:
                run(message['request'], notify)
        except BaseException as error:
            from dlss5tool.memory_budget import pressure_details
            pressure = pressure_details(error)
            if pressure is not None:
                pressure['source_pid'] = os.getpid()
            notify('failed', error=(type(error).__name__+': '+str(error))[:4000], memory_pressure=pressure)
            raise SystemExit(1)
    finally:
        connection.close()


def dispatch(argv=None):
    import re
    args = list(sys.argv[1:] if argv is None else argv)
    if WORKER_FLAG not in args:
        return False
    if len(args) != 3 or args[0] != WORKER_FLAG or not args[1].isdigit() or not re.fullmatch('[0-9a-f]{32}', args[2]):
        raise SystemExit(2)
    worker_main(int(args[1]), args[2])
    return True


if __name__ == '__main__':
    sys.path.insert(0, str(ROOT))
    raise SystemExit(0 if dispatch() else 2)
