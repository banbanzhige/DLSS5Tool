"""Opt-in experimental DLSSG video export, not production quality certification."""
import argparse
import ctypes
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import queue
import shutil
import struct
import subprocess
import threading
import time
import uuid

import cv2
import numpy as np

from dlss5tool import i18n
from dlss5tool import paths
from dlss5tool.gpu_decode import iter_timestamps, decode_options, BACKEND as DECODE_BACKEND
from dlss5tool.image_sequence import ImageSequence, is_sequence, open_capture, source_bytes, audio_source
from dlss5tool.guidance_color import analysis_rgba8, validate_analysis_frame
from dlss5tool.video_export import (
    FFmpegHDRVideoReader, FFmpegVideoWriter, find_ffmpeg, find_ffprobe,
    probe_video_stream, compose_hdr_frame, compose_output_frame, tone_map_hdr_preview,
    resize_original,
)
from dlss5tool.video_timeline import normalized_timeline_end

PINNED_RUNTIME = '135eaf0733c1e37381a8c28abcf7a862404a54132b81787c04e35d09efc5e36f'
WARNING = ('实验功能：普通视频采用 NVOFA 估计光流及平面深度；遮挡/字幕/HDR 画质未完整验收。'
           '3×/4×目前仅限本机 RTX 4070 SUPER 与固定运行库，已知部分生成帧时间位置偏差。'
           '不会自动降倍率或位深；正常帧对生成无效时停止。')


class Cancelled(RuntimeError):
    pass


def check_cancel(cancel):
    if cancel.is_set():
        raise Cancelled('已取消插帧导出')


def runtime_files():
    worker = paths.runtime_root() / 'dlssg_video_worker.exe'
    bundled = paths.runtime_root() / 'nvngx_dlssg.dll'
    runtime = bundled if bundled.is_file() else paths.project_root() / 'third_party/NVIDIA-DLSS/lib/Windows_x86_64/rel/nvngx_dlssg.dll'
    return worker, runtime


def _read_exact(pipe, size):
    data = bytearray(size)
    view = memoryview(data)
    offset = 0
    while offset < size:
        count = pipe.readinto(view[offset:])
        if not count:
            raise RuntimeError('插帧工作进程退出或输出不完整，请查看 native.log')
        offset += count
    return data


class NativeStream:
    def __init__(self, width, height, multiplier, hdr, log_dir, cancel, *, gpu_worker=None,
                 cuda_session=None, color_profile=None, validate_cuda_frame=None):
        worker, runtime = runtime_files()
        self.gpu_mode=gpu_worker is not None
        self.shared_descriptor=None
        self._cuda_input=None
        self._source_frames=0
        self._cuda_color=color_profile if hdr else 'srgb'
        self._validate_cuda_frame=validate_cuda_frame
        if cuda_session is not None and (gpu_worker is None or hdr and (
                color_profile not in ('hdr10_pq','hdr10_hlg') or validate_cuda_frame is None)):
            raise ValueError('Device FG requires an explicit GPU worker, HDR color and validator')
        if self.gpu_mode:worker=Path(gpu_worker).resolve(strict=True)
        if not worker.is_file() or not runtime.is_file():
            raise RuntimeError('缺少插帧组件。源码环境请先运行 scripts\\build_dlssg_video.bat。')
        with runtime.open('rb') as handle:
            self.runtime_hash = hashlib.file_digest(handle, 'sha256').hexdigest()
        if multiplier > 2 and self.runtime_hash != PINNED_RUNTIME:
            raise RuntimeError('3×/4×实验路径与当前 DLSSG 运行库不匹配，未自动换库')
        self.shape = (height, width, 4)
        self.dtype = np.float16 if hdr else np.uint8
        self.bytes = height * width * 4 * np.dtype(self.dtype).itemsize
        self.multiplier, self.cancel = multiplier, cancel
        self.log = (log_dir / 'native.log').open('wb')
        self.proc = None
        try:
            self.proc = subprocess.Popen(
                [str(worker), str(runtime.parent), str(log_dir), str(width), str(height), str(multiplier),
                 'hdr-coded' if hdr else 'sdr', *(['gpu-device' if cuda_session is not None else 'gpu'] if self.gpu_mode else [])], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=self.log, cwd=log_dir, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0), bufsize=0,
            )
            magic, low, high = struct.unpack('<III', self.call(lambda: _read_exact(self.proc.stdout, 12)))
            if magic != (0x33474746 if cuda_session is not None else 0x32474746 if self.gpu_mode else 0x31474746):
                raise RuntimeError('插帧组件协议不匹配')
            self.luid = (high << 32) | low
            if self.gpu_mode:
                handle,allocation,pitch,pid=struct.unpack('<QQQQ',self.call(lambda:_read_exact(self.proc.stdout,32)))
                if pid!=self.proc.pid or pitch<width*(8 if hdr else 4) or pitch*height>allocation or allocation>1024**3:
                    raise RuntimeError('Invalid GPU output descriptor')
                self.shared_descriptor=dict(producer_pid=pid,handle=handle,allocation=allocation,
                    size=pitch*height,producer_luid=self.luid)
                self.shared_pitch=pitch
            if cuda_session is not None:
                from dlss5tool.cuda_interop import SharedCudaBuffer
                handle,allocation,pitch,pid=struct.unpack('<QQQQ',self.call(lambda:_read_exact(self.proc.stdout,32)))
                if pid!=self.proc.pid or pitch<width*(8 if hdr else 4) or pitch*height>allocation or allocation>1024**3:
                    raise RuntimeError('Invalid GPU input descriptor')
                self._cuda_input=SharedCudaBuffer(cuda_session,pid,handle,allocation,pitch*height,self.luid)
                self._cuda_input_pitch=pitch
        except BaseException:
            self.close()
            raise

    def call(self, operation, timeout=120):
        result = queue.Queue(maxsize=1)
        def run():
            try:
                result.put((True, operation()))
            except BaseException as exc:
                result.put((False, exc))
        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        deadline = time.monotonic() + timeout
        while True:
            if self.cancel.is_set() or time.monotonic() > deadline:
                if self.proc and self.proc.poll() is None:
                    self.proc.kill()
                    self.proc.wait(timeout=5)
                thread.join(timeout=2)
                check_cancel(self.cancel)
                raise RuntimeError('插帧工作进程超时，已停止；请查看 native.log')
            try:
                ok, value = result.get(timeout=.1)
                if not ok:
                    raise value
                return value
            except queue.Empty:
                continue

    def process(self, rgba, motion, reset):
        if getattr(self,'_cuda_input',None) is not None:raise RuntimeError('Device FG input requires a CUDA frame')
        if rgba.shape != self.shape or rgba.dtype != self.dtype:
            raise ValueError('插帧颜色尺寸或位深不匹配')
        if motion.shape != self.shape[:2] + (2,) or not np.isfinite(motion).all():
            raise ValueError('插帧运动向量不匹配')
        if self.dtype == np.float16 and (not np.isfinite(rgba).all() or rgba.min() < 0 or rgba.max() > 1):
            raise ValueError('HDR 插帧只接受归一化 PQ/HLG 值，未做截断或 SDR 转换')
        def exchange():
            for block in (struct.pack('<I', int(reset)), memoryview(np.ascontiguousarray(rgba)).cast('B'),
                          memoryview(np.ascontiguousarray(motion, dtype=np.float32)).cast('B')):
                view = memoryview(block)
                while view:
                    written = self.proc.stdin.write(view)
                    if not written:
                        raise RuntimeError('插帧输入管道已关闭')
                    view = view[written:]
            self.proc.stdin.flush()
            frames, valid = [], []
            for _ in range(self.multiplier - 1):
                valid.append(struct.unpack('<I', _read_exact(self.proc.stdout, 4))[0] == 1)
                frame = np.frombuffer(_read_exact(self.proc.stdout, self.bytes), dtype=self.dtype).reshape(self.shape)
                if self.dtype == np.float16 and not reset and (not np.isfinite(frame).all() or frame.min() < 0 or frame.max() > 1):
                    raise RuntimeError('DLSSG 返回无效 HDR 数值，未截断或降为 SDR')
                frames.append(frame)
            return frames, all(valid)
        from dlss5tool.memory_budget import memory_allocation
        with memory_allocation(self.bytes*(self.multiplier-1),stage='fg_output',
                               cancel=lambda:check_cancel(self.cancel)):
            return self.call(exchange)

    def process_device(self,rgba,motion,reset,consume):
        """Call consume(subframe, valid) on the owner thread before reuse ACK.

        Only pipe IO runs on the cancellable helper; CUDA/NVENC remains confined
        to the export thread. The worker waits for ACK after each completed D3D
        fence, including all 3x/4x subframes. Callback failure kills the worker.
        """
        if not self.gpu_mode:raise RuntimeError('GPU worker protocol not negotiated')
        if getattr(self,'_cuda_input',None) is not None:raise RuntimeError('Device FG input requires a CUDA frame')
        if rgba.shape!=self.shape or rgba.dtype!=self.dtype:raise ValueError('Wrong GPU input dimensions/type')
        if motion.shape!=self.shape[:2]+(2,) or not np.isfinite(motion).all():raise ValueError('Invalid motion')
        if self.dtype==np.float16 and (not np.isfinite(rgba).all() or rgba.min()<0 or rgba.max()>1):
            raise ValueError('Invalid HDR input')
        def send():
            for block in (struct.pack('<I',int(reset)|4),memoryview(np.ascontiguousarray(rgba)).cast('B'),
                          memoryview(np.ascontiguousarray(motion,dtype=np.float32)).cast('B')):
                view=memoryview(block)
                while view:
                    count=self.proc.stdin.write(view)
                    if not count:raise RuntimeError('GPU worker input pipe closed')
                    view=view[count:]
            self.proc.stdin.flush()
        try:
            self.call(send)
            for index in range(self.multiplier-1):
                flag=struct.unpack('<I',self.call(lambda:_read_exact(self.proc.stdout,4)))[0]
                if flag not in (0,1):raise RuntimeError('Invalid GPU frame validity flag')
                check_cancel(self.cancel)
                consume(index,flag==1)
                self.call(lambda:self._ack_device())
        except BaseException:
            if self.proc.poll() is None:
                self.proc.kill();self.proc.wait(timeout=5)
            raise

    def _ack_device(self):
        if self.proc.stdin.write(struct.pack('<I',0xA11CE001))!=4:raise RuntimeError('GPU ACK failed')
        self.proc.stdin.flush()

    def process_cuda_frame(self,frame,motion,reset,consume):
        """D2D input and completed output callbacks, with no full-frame pipe IO."""
        from dlss5tool.cuda_frame import ReadyCudaFrame
        if not isinstance(frame,ReadyCudaFrame):raise TypeError('Completed CUDA frame lease required')
        frame._check()
        if (self._cuda_input is None or (frame.width,frame.height)!=self.shape[:2][::-1]
                or frame.layout!=('rgba16f' if self.dtype==np.float16 else 'rgba8')
                or frame.color_profile!=self._cuda_color or frame.timing.sequence!=self._source_frames):
            raise ValueError('FG GPU input owner/geometry/color/sequence mismatch')
        if motion.shape!=self.shape[:2]+(2,) or not np.isfinite(motion).all():raise ValueError('Invalid motion')
        if self._validate_cuda_frame is not None:self._validate_cuda_frame(frame)
        self._cuda_input.copy_from(frame,self._cuda_input_pitch)
        def send():
            for block in (struct.pack('<I',int(bool(reset))|4|8),
                          memoryview(np.ascontiguousarray(motion,dtype=np.float32)).cast('B')):
                view=memoryview(block)
                while view:
                    count=self.proc.stdin.write(view)
                    if not count:raise RuntimeError('GPU FG motion pipe closed')
                    view=view[count:]
            self.proc.stdin.flush()
        try:
            self.call(send)
            for index in range(self.multiplier-1):
                flag=struct.unpack('<I',self.call(lambda:_read_exact(self.proc.stdout,4)))[0]
                if flag not in (0,1):raise RuntimeError('Invalid GPU frame validity flag')
                check_cancel(self.cancel)
                consume(index,flag==1)
                self.call(lambda:self._ack_device())
            self._source_frames+=1
        except BaseException:
            if self.proc.poll() is None:
                self.proc.kill();self.proc.wait(timeout=5)
            raise

    def close(self):
        if self.proc:
            try:
                if self.proc.poll() is None:
                    self.proc.stdin.write(struct.pack('<I', 2))
                    self.proc.stdin.flush()
                    self.proc.wait(timeout=5)
            except (OSError, subprocess.SubprocessError):
                if self.proc.poll() is None:
                    self.proc.kill()
                    self.proc.wait(timeout=5)
            for pipe in (self.proc.stdin, self.proc.stdout):
                if pipe:
                    pipe.close()
        if getattr(self,'_cuda_input',None) is not None:
            self._cuda_input.close();self._cuda_input=None
        self.log.close()


def validate_timestamps(timestamps, rate):
    """Reject VFR instead of silently re-timing it through the existing CFR writer."""
    expected = 1 / rate
    previous = None
    count = 0
    for timestamp in timestamps:
        timestamp = Fraction(timestamp)
        if previous is not None and abs((timestamp - previous) - expected) > max(Fraction(2, 1000000), expected / 500):
            raise ValueError('这个视频是变帧率或时间戳不连续，实验入口暂不重定时；未转换为恒定帧率')
        previous = timestamp
        count += 1
    if not count:
        raise ValueError('视频没有可解码画面')
    return count


def _emit_progress(progress, text, fraction, counts=None):
    if not progress:
        return
    try:
        progress(text, fraction, counts)
    except TypeError:
        progress(text, fraction)


def inspect_source(source, cancel, progress=None, *, allow_vfr=False, allow_cpu_fallback=False):
    if is_sequence(source):
        sequence = ImageSequence.load(source)
        sequence.validate(lambda: check_cancel(cancel))
        return sequence.metadata, sequence.rate, sequence.width, sequence.height, len(sequence.files)
    ffmpeg = find_ffmpeg()
    probe = find_ffprobe(ffmpeg)
    if not probe:
        raise RuntimeError('实验入口需要 ffprobe 检查真实帧时间戳，请安装完整 FFmpeg')
    meta = probe_video_stream(ffmpeg, source)
    try:
        if allow_vfr:
            try:
                rate = Fraction(meta['avg_frame_rate'])
                if rate <= 0:
                    raise ValueError()
            except (KeyError, ValueError, ZeroDivisionError):
                rate = Fraction(meta['r_frame_rate'])
        else:
            rate = Fraction(meta['r_frame_rate'])
        width, height = int(meta['width']), int(meta['height'])
        if rate <= 0:
            raise ValueError()
    except (KeyError, ValueError, ZeroDivisionError):
        raise ValueError('无法确定视频尺寸和准确帧率') from None
    try:
        expected = int(meta.get('frames') or meta.get('nb_frames') or 0)
    except (TypeError, ValueError):
        expected = 0
    def emit(done, total=expected):
        if total:
            text = i18n.tr('status.inspect_timestamps')
            fraction = min(done / total, 1.0) if total else 0
            _emit_progress(progress, text, fraction, (done, total))
        else:
            _emit_progress(
                progress, i18n.tr('status.inspect_timestamps_unknown', done=done), 0,
            )
    emit(0)
    actual_backends = []
    last_duration = [None]
    timestamp_options = {'duration_sink': lambda value: last_duration.__setitem__(0, value)}
    if allow_cpu_fallback:
        timestamp_options.update(allow_cpu_fallback=True, backend_sink=actual_backends.append)
    def timestamps():
        last_report = 0.0
        count = 0
        for field in iter_timestamps(source, lambda: check_cancel(cancel), **timestamp_options):
            if field:
                count += 1
                if count == 1:
                    # Clips may keep their original PTS. Render from frame zero,
                    # but retain the decoded origin for final audio alignment.
                    meta['_source_video_start'] = str(Fraction(field))
                now = time.monotonic()
                if count == 1 or (expected and count >= expected) or now - last_report >= 0.2:
                    last_report = now
                    emit(count)
                yield field
    scan = timestamps()
    try:
        if allow_vfr:
            stamps = list(scan)
            count = len(stamps)
            if not count:
                raise ValueError('视频没有可解码画面')
            values = [Fraction(value) for value in stamps]
            if any(right <= left for left, right in zip(values, values[1:])):
                raise ValueError('视频时间戳重复或倒退，无法保留原时间线')
            stamps = [str(value - values[0]) for value in values]
            try:
                validate_timestamps(stamps, rate)
            except ValueError:
                meta['_is_vfr'] = True
                meta['_source_pts'] = stamps
                meta['_source_end'] = str(normalized_timeline_end(
                    meta, values[0], stamps, rate, last_duration[0]))
        else:
            count = validate_timestamps(scan, rate)
    finally:
        scan.close()
    meta['decode_backend'] = actual_backends[-1] if actual_backends else DECODE_BACKEND
    emit(count, expected or count)
    return meta, rate, width, height, count


def scene_thumbnail(frame):
    """Own one small scene history; resize packed RGBA before selecting RGB."""
    return cv2.resize(frame, (64, 64), interpolation=cv2.INTER_AREA)


def is_cut(previous, current):
    # Conservative experimental cut detector; does not certify arbitrary edits.
    a = previous if previous.shape[:2] == (64, 64) else scene_thumbnail(previous)
    b = current if current.shape[:2] == (64, 64) else scene_thumbnail(current)
    a, b = a[..., :3].astype(np.float32), b[..., :3].astype(np.float32)
    return float(np.mean(np.abs(a-b))) / 255 > .45


def export_video(source, output, *, multiplier=2, scale=1, enhance=False, settings=None,
                 cancel=None, progress=None, log_dir=None, frame_sink=None, render_gate=None,
                 metadata_sink=None, input_session=None, source_inspector=None, gpu_export=None,
                 telemetry=None):
    from dlss5tool.export_metrics import ExportTelemetry
    telemetry = telemetry or ExportTelemetry()
    def measured(name, function, *args, **kwargs):
        with telemetry.measure(name):
            return function(*args, **kwargs)
    cancel = cancel or threading.Event()
    progress = progress or (lambda text, value: None)
    source = Path(source).resolve(strict=True)
    output = Path(output).resolve() if output is not None else None
    render_only = frame_sink is not None
    if not render_only and output is None:
        raise ValueError('输出路径缺失')
    if output is not None and (output.exists() or source == output):
        raise ValueError('请使用新的输出文件名，不覆盖源文件或已有结果')
    if output is not None and output.suffix.lower() not in ('.mp4', '.mkv', '.mov'):
        raise ValueError('请选择 MP4 / MKV / MOV 输出文件')
    if type(multiplier) is not int or multiplier not in (1, 2, 3, 4) or type(scale) is not int or scale not in (1, 2, 4):
        raise ValueError('不支持的倍率')
    if output is not None and not output.parent.is_dir():
        raise ValueError('输出目录不存在')
    log_root = (Path(os.environ['DLSS5TOOL_FG_LOG_ROOT']) if os.environ.get('DLSS5TOOL_FG_LOG_ROOT')
                else paths.state_path('fg-experiments'))
    log_dir = Path(log_dir) if log_dir else log_root / uuid.uuid4().hex
    log_dir.mkdir(parents=True, exist_ok=False)
    report = {'experimental': True, 'warning': WARNING, 'source': str(source), 'output': str(output),
              'multiplier': multiplier, 'spatial_scale': scale, 'enhance': enhance, 'status': 'running',
              'real_frames': 0, 'generated_frames': 0, 'cut_holds': 0, 'endpoint_holds': 0}
    writer = native = flow = capture = sr = nr = shared_output = shared_enhancement = None
    staging = output.with_name(f'.{output.stem}.fg-{uuid.uuid4().hex}{output.suffix}') if output else None
    try:
        if input_session is None:
            inspect = source_inspector or inspect_source
            try:
                if source_inspector is None:
                    meta, rate, w, h, total = inspect(
                        source, cancel, progress=progress, allow_vfr=multiplier == 1, **decode_options(settings),
                    )
                else:
                    meta, rate, w, h, total = inspect(source, cancel, progress=progress)
            except TypeError:
                meta, rate, w, h, total = inspect(source, cancel)
        else:
            upstream = input_session.wait_metadata(cancel)
            if upstream.get('super_resolution_adapter'):
                report['super_resolution_adapter'] = dict(upstream['super_resolution_adapter'])
            meta = upstream['source_metadata']
            rate = Fraction(upstream['source_rate'])
            w, h = upstream['width'], upstream['height']
            total = upstream['source_frames']
        if multiplier > 1 and meta.get('_is_vfr'):
            raise ValueError('这个视频是变帧率或时间戳不连续，插帧入口暂不重定时；未转换为恒定帧率')
        config = dict(settings or {})
        process_w, process_h = (w, h) if input_session else (w*scale, h*scale)
        ow, oh = config.get('output_size') or (process_w, process_h)
        view = int(config.get('output_view', 0))
        if view not in (0, 1, 2):
            raise ValueError('不支持的输出预览模式')
        from dlss5tool.super_resolution import MAX_TEXTURE_DIMENSION, query_gpu_memory
        if multiplier > 1 or scale > 1:
            if min(ow, oh) < 128 or max(ow, oh) > 8192 or ow % 2 or oh % 2:
                raise ValueError('插帧和超分要求最终宽高均为偶数、128～8192，不会自动缩小或裁剪')
        elif min(ow, oh) <= 0 or max(ow, oh) > MAX_TEXTURE_DIMENSION:
            raise ValueError(f'最终宽高必须为正数且不超过 {MAX_TEXTURE_DIMENSION}')
        estimate = ow*oh*(8 if meta['is_hdr'] else 4)*20
        disk_need = source_bytes(source)*multiplier*scale*scale*3
        if not render_only and shutil.disk_usage(output.parent).free < disk_need + 15*1024**3:
            raise ValueError('输出盘余量不足预计峰值＋15 GiB，请选择其他输出目录')
        hdr = bool(meta['is_hdr'] and config.get('hdr_mode', True))
        from dlss5tool import appearance
        appearance.preflight(config, hdr=hdr)
        bypass = appearance.enhancement_bypass(config) if enhance else None
        needs_nr = bool(enhance and bypass is None)
        creates_nr = needs_nr and (input_session is None or config.get('_render_stage') == 'base')
        uses_sr = bool(scale > 1 and input_session is None)
        uses_fg = bool(multiplier > 1)
        uses_render_gpu = bool(uses_sr or creates_nr)
        render_gpu = str(config.get('render_gpu') or 'auto')
        checks_selected_gpu = bool(uses_render_gpu and render_gpu != 'auto')
        checks_default_gpu = bool(uses_fg or not uses_render_gpu or (creates_nr and render_gpu == 'auto'))
        checks_vsr_auto_gpu = bool(uses_sr and render_gpu == 'auto')
        adapters = None
        if checks_selected_gpu or uses_fg or uses_render_gpu:
            try:
                from dlss5tool.dlss_engine import available_render_adapters
                adapters = list(available_render_adapters() or ())
            except Exception:
                adapters = []
        preflight_targets = []
        seen_target_ids = set()
        has_fallback_target = False
        def _add_preflight_target(adapter):
            nonlocal has_fallback_target
            if adapter is None:
                if not has_fallback_target:
                    preflight_targets.append(None)
                    has_fallback_target = True
                return
            target_id = adapter.get('id')
            if target_id is not None and target_id in seen_target_ids:
                return
            preflight_targets.append(adapter)
            if target_id is not None:
                seen_target_ids.add(target_id)
        if checks_default_gpu:
            default_adapter = next((record for record in (adapters or ()) if isinstance(record, dict)), None)
            _add_preflight_target(default_adapter)
        if checks_vsr_auto_gpu:
            if adapters:
                # vsr_host CreateDevice() strictly requires D3D_FEATURE_LEVEL_12_0.
                vsr_adapter = next(
                    (record for record in adapters
                     if isinstance(record, dict) and (record.get('d3d12_feature_level') or '12_0') == '12_0'),
                    None,
                )
                if vsr_adapter is not None:
                    _add_preflight_target(vsr_adapter)
            else:
                _add_preflight_target(None)
        if checks_selected_gpu:
            selected_adapter = next(
                (record for record in (adapters or ())
                 if isinstance(record, dict) and record.get('id') == render_gpu),
                None,
            )
            _add_preflight_target(selected_adapter if isinstance(selected_adapter, dict) else {'id': render_gpu})
        for target_adapter in preflight_targets:
            if target_adapter is None:
                memory = query_gpu_memory(cache_seconds=0)
            else:
                try:
                    memory = query_gpu_memory(cache_seconds=0, adapter_info=target_adapter)
                except TypeError:
                    memory = query_gpu_memory(cache_seconds=0)
            if memory and memory['free_bytes'] < estimate + 1024**3:
                raise ValueError('当前显存余量不足此配置，请关闭其他 GPU 任务或自行更改配置；未自动降级')
        from dlss5tool.memory_budget import require_memory_headroom
        from dlss5tool.super_resolution import estimate_resources
        plan = estimate_resources(w, h, 1 if input_session else scale, hdr, in_flight=1,
            use_super_resolution=scale > 1 and input_session is None,
            use_enhancement=creates_nr,decode_buffer=0 if input_session else 1,
            decode_is_hdr=meta['is_hdr'],frame_generation_multiplier=multiplier,
            frame_generation_size=(ow,oh))
        resize_frames = ow*oh*(8 if hdr else 4)*2 if (ow, oh) != (process_w, process_h) else 0
        # The shared system reserve already covers model/driver headroom. Only
        # charge known buffers of stages this invocation actually creates.
        require_memory_headroom(plan['known_ram_bytes'] + resize_frames,
            stage='render_plan',cancel=lambda:check_cancel(cancel),
            recommended_bytes=plan['recommended_ram_bytes']+resize_frames)
        if gpu_export is None and hdr and not render_only and input_session is None and not view and not meta.get('_is_vfr'):
            from dlss5tool.gpu_export_runtime import eligible,load_components
            if ow*oh>=1920*1080 and eligible(ow,oh,hdr_metadata=meta,
                nvenc_preset=config.get('nvenc_preset','p5'),rate_control=config.get('rate_control','quality'),
                quality_profile=config.get('quality_profile','high')):
                gpu_export=load_components()
        if gpu_export is not None:
            if render_only or input_session is not None or view:
                raise ValueError('GPU export currently accepts direct final-view output only; no silent fallback')
            if hdr and not gpu_export.get('hdr_ptx'):raise ValueError('GPU HDR export requires verified HDR PTX')
        config.update(frame_format='rgba16f' if hdr else 'rgba8', color_profile=meta['profile'] if hdr else 'srgb',
                      color_primaries=meta['color_primaries'], host_auto_fallback=False,
                      host_in_flight=1, guidance_flow_fallback=False)
        direct_enhancement=bool(gpu_export is not None and gpu_export.get('host_library') and needs_nr
            and multiplier==1 and scale==1 and (ow,oh)==(w,h) and not view and config.get('output_mix',1)==1
            and not appearance.active(config))
        if direct_enhancement:
            config['_gpu_export_host']=str(gpu_export['host_library'])
            config['host_backend']='v2'
        cached_components=cached_adapter=None
        cached_device_fg=False
        if (render_only and input_session is not None and not view and (ow,oh)==(process_w,process_h)
                and 1920*1080<=ow*oh<=3840*2160 and config['color_profile'] in ('srgb','hdr10_pq','hdr10_hlg')):
            from dlss5tool.resident_hdr_runtime import load_components as cached_gpu_components
            from dlss5tool.device_cached import adapter_for
            cached_components=cached_gpu_components()
            if cached_components is not None:
                cached_adapter=adapter_for(config,cached_components)
                if cached_adapter is None:cached_components=None
        if multiplier > 1:
            _emit_progress(progress, i18n.tr('status.init_dlssg'), 0)
        if multiplier>1 and cached_components is not None and cached_adapter.get('cuda_index') == 0:
            from dlss5tool.device_cached import DeviceFrameGeneration
            native=DeviceFrameGeneration(ow,oh,multiplier,hdr,log_dir,cancel,config,cached_components,cached_adapter)
            cached_device_fg=True
        else:
            native = (NativeStream(ow,oh,multiplier,hdr,log_dir,cancel,
                  **({'gpu_worker':gpu_export['worker']} if gpu_export is not None else {}))
                  if multiplier>1 else None)
        need_reference = bool(view or render_only)
        from dlss5tool.nvofa import OpticalFlow, align_size
        fw, fh = align_size(ow, oh)
        if native and not cached_device_fg:
            flow = OpticalFlow(fw, fh, grid=1)
            raw_luid = ctypes.create_string_buffer(8)
            node = ctypes.c_uint32()
            get_luid = flow._bind(flow.cuda, 'cuDeviceGetLuid', ctypes.c_int,
                                 ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint32), ctypes.c_int)
            flow.check(get_luid(raw_luid, ctypes.byref(node), flow.device), 'CUDA LUID')
            if int.from_bytes(raw_luid.raw, 'little') != native.luid:
                raise RuntimeError('NVOFA 与 DLSSG 不在同一物理显卡，已停止，未自动换卡')
        if scale > 1 and input_session is None:
            from dlss5tool.super_resolution import ProcessSuperResolution
            _emit_progress(progress, i18n.tr('status.init_super_resolution'), 0)
            sr = measured('super_resolution_init', ProcessSuperResolution, w, h, scale, is_hdr=hdr,
                          render_gpu=config.get('render_gpu', 'auto'))
            report['super_resolution_adapter'] = dict(getattr(sr, 'adapter_info', {}) or {})
        if creates_nr:
            from dlss5tool.dlss_host_process import ProcessLive
            _emit_progress(progress, i18n.tr('status.init_enhancement'), 0)
            if (cached_components is not None and not config.get('guidance_mode')
                    and config.get('host_backend','auto') in ('auto','v2') and not config.get('host_tiled_mode')
                    and config.get('host_submission','merged')=='merged' and config.get('host_persistent_buffers',True)):
                from dlss5tool.device_cached import DeviceEnhancement
                nr=measured('enhancement_init',DeviceEnhancement,process_w,process_h,config,cached_components,cached_adapter)
            else:
                nr = measured('enhancement_init', ProcessLive, process_w, process_h, config)
            if getattr(nr, 'adapter_info', None):
                config['_composition_adapter'] = dict(nr.adapter_info)
        if input_session is None:
            capture = (FFmpegHDRVideoReader(source, w, h, meta, **decode_options(config))
                       if meta['is_hdr'] else open_capture(source, **decode_options(config)))
            backend = getattr(capture, 'backend', None)
            report['decode_backend'] = backend if isinstance(backend, str) else meta.get('decode_backend', 'unknown')
            meta['decode_backend'] = report['decode_backend']
        writer_class=FFmpegVideoWriter
        writer_options={}
        if meta.get('_is_vfr') and not render_only:
            if gpu_export is not None:
                raise ValueError('变帧率超分导出暂不支持原生 GPU 写入器')
            writer_options.update(frame_timestamps=meta['_source_pts'], timeline_end=meta['_source_end'])
        if gpu_export is not None:
            from dlss5tool.gpu_export_process import ProcessGpuVideoWriter
            writer_class=ProcessGpuVideoWriter
            writer_options={key:gpu_export[key] for key in ('native_library','sdr_ptx')}
            writer_options['hdr_ptx']=gpu_export.get('hdr_ptx')
            writer_options['device_ordinal']=gpu_export.get('device_ordinal',0)
            writer_options['cancel']=cancel
        if 'sdr_color_space' in config:
            writer_options['sdr_color_space'] = config['sdr_color_space']
        writer = None if render_only else writer_class(staging, ow, oh, float(rate*multiplier), audio_source=audio_source(source),
                                   source_video_start=meta.get('_source_video_start'),
                                   use_nvenc=True, hdr_metadata=meta if hdr else None,
                                   nvenc_preset=config.get('nvenc_preset', 'p5'),
                                   rate_control=config.get('rate_control', 'quality'),
                                   quality_profile=config.get('quality_profile', 'high'),
                                   video_bitrate_mbps=config.get('video_bitrate_mbps', 20),**writer_options)
        if gpu_export is not None and native:
            shared_output=writer.import_shared_output(**native.shared_descriptor)
        if direct_enhancement:
            descriptor=nr.gpu_output_create()
            enhancement_pitch=descriptor.pop('pitch')
            shared_enhancement=writer.import_shared_output(**descriptor)
        report.update(width=ow, height=oh, source_rate=str(rate), output_rate=str(rate*multiplier),
                      enhancement_bypassed=bool(enhance and bypass), enhancement_bypass=bypass,
                      appearance_version=appearance.VERSION,
                      composition_backend='cpu-reference' if appearance.active(config) else 'neutral-bypass',
                      color=meta['profile'] if hdr else 'srgb', output_view=view,
                      runtime_sha256=native.runtime_hash if native else None, log_dir=str(log_dir))
        scene_cuts = []
        def publish_metadata():
            if metadata_sink:
                metadata_sink({**report, 'source_frames': total, 'source_metadata': meta,
                               'scene_cuts': tuple(scene_cuts), 'hdr_metadata': meta if hdr else None})
        publish_metadata()
        previous = previous_proxy = previous_scene_proxy = None
        previous_reference = None
        input_pair = None
        index = 0
        output_index = 0
        def write(rgba, reference=None, mix_source=None):
            nonlocal output_index
            check_cancel(cancel)
            if render_only:
                options = {} if mix_source is None else {'mix_source': mix_source}
                if getattr(frame_sink, 'accepts_source_pair', False):
                    options['source_pair'] = input_pair
                frame_sink(output_index, rgba, reference, **options)
                output_index += 1
                return
            if view:
                if hdr:
                    rgba = compose_hdr_frame(reference, rgba, view=view, mix=1, profile=meta['profile'])
                else:
                    result = compose_output_frame(cv2.cvtColor(reference, cv2.COLOR_RGBA2BGR),
                        cv2.cvtColor(rgba, cv2.COLOR_RGBA2BGR), view=view, mix=1)
                    writer.write(result)
                    return
            writer.write(rgba if hdr else cv2.cvtColor(rgba, cv2.COLOR_RGBA2BGR))
        def motion_for(proxy, earlier, reset):
            if reset:
                return np.zeros((oh, ow, 2), np.float32)
            a = cv2.copyMakeBorder(proxy[..., :3], 0, fh-oh, 0, fw-ow, cv2.BORDER_REPLICATE)
            b = cv2.copyMakeBorder(earlier[..., :3], 0, fh-oh, 0, fw-ow, cv2.BORDER_REPLICATE)
            return np.ascontiguousarray(flow.calculate(a, b)[:oh, :ow])
        def final_size(rgba):
            if (ow, oh) != (process_w, process_h):
                dtype = rgba.dtype
                working = rgba.astype(np.float32) if dtype == np.float16 else rgba
                return np.ascontiguousarray(cv2.resize(working, (ow, oh), interpolation=cv2.INTER_LANCZOS4).astype(dtype))
            return np.ascontiguousarray(rgba)
        while True:
            check_cancel(cancel)
            if render_gate:
                render_gate(index)
            mix_source = None
            composition_encoded = False
            if input_session is not None:
                if index >= total:
                    break
                pair = measured('upstream_wait', input_session.wait, index, cancel)
                input_pair = pair
                rgba, reference = pair
                mix_source = getattr(pair, 'mix_source', reference)
            elif meta['is_hdr']:
                rgba = measured('decode', capture.read)
                if rgba is None:
                    break
                if not hdr:
                    coded_bgr = np.ascontiguousarray(rgba[..., 2::-1])
                    rgba = cv2.cvtColor(tone_map_hdr_preview(coded_bgr, meta), cv2.COLOR_BGR2RGBA)
            else:
                ok, bgr = measured('decode', capture.read)
                if not ok:
                    break
                rgba = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGBA)
            if rgba.shape[:2] != (h, w):
                raise ValueError('视频帧尺寸变化，已停止')
            if input_session is None and need_reference:
                # Capture before VSR: the original side must contain source pixels.
                reference = resize_original(rgba, (ow, oh)).copy()
            if sr:
                _emit_progress(progress, i18n.tr('status.super_resolution_frame', frame=index+1), index/max(total, 1))
                # ProcessSuperResolution returns an owned snapshot already.
                rgba = measured('super_resolution', sr.process, rgba)
            if input_session is not None:
                # Metadata is published before its frame. Keep the input
                # validation, but do not recompute cuts that are overwritten.
                measured('scene_input_validation', validate_analysis_frame, rgba, config)
                scene_proxy = None
                cut = index in input_session.metadata.get('scene_cuts', ())
            else:
                # HDR analysis remains full resolution before the area resize;
                # changing this order would change the nonlinear color math.
                scene_proxy = measured('scene_analysis', lambda: scene_thumbnail(analysis_rgba8(rgba, config)))
                cut = previous_scene_proxy is not None and is_cut(previous_scene_proxy, scene_proxy)
            if cut:
                scene_cuts.append(index)
                publish_metadata()
            if not need_reference:
                reference = None
            if config.get('_render_stage') == 'base':
                # Keep SR-only pixels as the composition input even when NR is
                # absent. The labelled original remains the source reference.
                mix_source = rgba
            if shared_enhancement:
                nr.process_device(rgba,reset=index==0 or cut)
                writer.write_device(shared_enhancement.pointer.value,shared_enhancement.size,
                    'rgba16f' if hdr else 'rgba',writer.adapter_luid,enhancement_pitch,strict_hdr=False)
            elif nr or (bypass == 'native-zero' and (input_session is None or config.get('_render_stage') == 'base')):
                mix_source = rgba
                if nr:
                    _emit_progress(progress, i18n.tr('status.enhancement_frame', frame=index+1), index/max(total, 1))
                    processed = measured('enhancement', nr.process, rgba, reset=index == 0 or cut)
                else:
                    processed = appearance.bypass_frame(rgba, bypass)
                if processed is None:
                    raise RuntimeError('DLSS 5 增强失败')
                if (not native and writer is not None and not render_only and not view
                        and (ow,oh)==(process_w,process_h)):
                    from dlss5tool.residual_composition import compose_to_gpu_writer
                    composition_encoded = compose_to_gpu_writer(rgba,processed,config,writer,
                        profile=meta['profile'] if hdr else 'srgb',mix=config.get('output_mix',1))
                    if composition_encoded:
                        report['composition_gpu_frames'] = report.get('composition_gpu_frames',0)+1
                        report['composition_backend'] = 'native-shared-gpu'
                if composition_encoded:
                    rgba = processed  # No FG or CPU consumer; only scene-source bookkeeping remains.
                elif hdr:
                    rgba = measured('composition', compose_hdr_frame, rgba, processed, view=0,
                        mix=1 if view else config.get('output_mix', 1), profile=meta['profile'], settings=config)
                else:
                    from dlss5tool.video_export import compose_sdr_rgba
                    rgba = measured('composition', compose_sdr_rgba, rgba, processed,
                        mix=1 if view else config.get('output_mix',1), settings=config)
            elif input_session is not None and config.get('_render_stage') == 'output':
                if appearance.enhancement_bypass(config) == 'source':
                    rgba = mix_source
                elif hdr:
                    rgba = measured('composition', compose_hdr_frame, mix_source, rgba, view=0,
                        mix=config.get('output_mix', 1), profile=meta['profile'], settings=config)
                else:
                    from dlss5tool.video_export import compose_sdr_rgba
                    rgba = measured('composition', compose_sdr_rgba, mix_source, rgba,
                        mix=config.get('output_mix',1), settings=config)
            rgba = final_size(rgba)
            if input_session is not None and config.get('_render_stage') == 'output' and reference is not None:
                reference = final_size(reference)
            proxy = analysis_rgba8(rgba, config) if native and not cached_device_fg else None
            if cached_device_fg:
                def consume_cached_generated(subframe,valid,pixels):
                    if previous is None:return
                    if cut:
                        write(previous,previous_reference);report['cut_holds']+=1
                    else:
                        if not valid:raise RuntimeError(f'帧对 {index-1}→{index} 返回无效插帧')
                        write(pixels._owner.download(pixels),previous_reference)
                        report['generated_frames']+=1
                native.process_cached(rgba,previous is None or cut,consume_cached_generated)
                frames,valid=[],True
            elif shared_output:
                motion=motion_for(proxy,previous_proxy,previous is None or cut)
                def consume_generated(subframe,valid):
                    if previous is None:return
                    if cut:
                        write(previous,previous_reference)
                        report['cut_holds']+=1
                    else:
                        if not valid:raise RuntimeError(f'帧对 {index-1}→{index} 返回无效插帧')
                        writer.write_device(shared_output.pointer.value,shared_output.size,'rgba16f' if hdr else 'rgba',
                            native.luid,native.shared_pitch)
                        report['generated_frames']+=1
                native.process_device(rgba,motion,previous is None or cut,consume_generated)
                frames,valid=[],True
            elif native:
                motion = motion_for(proxy, previous_proxy, previous is None or cut)
                frames, valid = native.process(rgba, motion, reset=previous is None or cut)
            else:
                frames, valid = [], True
            if previous is not None and shared_output is None and not cached_device_fg:
                if not cut and not valid:
                    raise RuntimeError(f'帧对 {index-1}→{index} 返回无效插帧，已停止，未补重复帧')
                for interpolated in frames:
                    # No source frame exists at an interpolated timestamp. Hold
                    # the preceding real source, never synthesize an "original".
                    write(previous if cut else interpolated, previous_reference)
                report['cut_holds' if cut else 'generated_frames'] += multiplier-1
            # Real frames do not depend on a future frame. Publish immediately;
            # the next iteration inserts the intervening generated frames.
            if shared_enhancement is None and not composition_encoded:
                write(rgba, reference, mix_source=(mix_source
                      if config.get('_render_stage') == 'base' and scale > 1 else None))
            # Only FG needs independent previous-frame pixels. Ordinary SR/NR
            # retains a frame for endpoint bookkeeping, without another copy.
            previous = rgba.copy() if native else rgba
            previous_proxy = proxy.copy() if proxy is not None else None
            previous_reference = reference
            previous_scene_proxy = scene_proxy
            index += 1
            report['real_frames'] = index
            progress(f'处理 {index}/{total} 源帧 · 输出 {rate*multiplier} fps', min(index/total, .99))
        if index != total or previous is None:
            raise RuntimeError(f'解码帧数与时间戳扫描不一致：{index}/{total}')
        for _ in range(multiplier-1):
            write(previous, previous_reference)
        report['endpoint_holds'] = multiplier-1
        progress('编码完成，正在封装原音轨…', .99)
        if shared_output:
            shared_output.close();shared_output=None
        if shared_enhancement:
            shared_enhancement.close();shared_enhancement=None
        if writer:
            writer.finish()
        check_cancel(cancel)
        if writer:
            os.rename(staging, output)  # Windows refuses replacement if another writer won.
        report['status'] = 'complete'
        progress(f'已导出：{output}', 1)
        return report
    except BaseException as error:
        report.update(status='cancelled' if isinstance(error, Cancelled) else 'failed', error=str(error))
        from dlss5tool.memory_budget import memory_events
        report['memory_pressure_events']=memory_events()
        if isinstance(error, Cancelled):
            raise
        raise RuntimeError(f'{error}\n诊断记录：{log_dir}') from error
    finally:
        cleanup_errors = []
        actions = []
        from dlss5tool.residual_composition import release_native_composer
        actions.append(release_native_composer)
        if shared_output:
            actions.append(shared_output.close)
        if shared_enhancement:
            actions.append(shared_enhancement.close)
        if writer and report['status'] != 'complete':
            actions.append(writer.abort)
        for item in (native, flow, capture, nr, sr):
            if item is not None:
                actions.append(item.close if hasattr(item, 'close') else item.release)
        for action in actions:
            first_error = None
            for attempt in range(1, 4):
                try:
                    action()
                except Exception as cleanup:
                    if first_error is None:
                        first_error = str(cleanup)
                    if attempt == 3:
                        detail = str(cleanup)
                        cleanup_errors.append(
                            first_error if detail == first_error
                            else f'{first_error} (final attempt {attempt}: {detail})'
                        )
                else:
                    if first_error is not None:
                        cleanup_errors.append(f'{first_error} (recovered on retry {attempt - 1})')
                    break
        if staging is not None and staging.exists():
            try:
                staging.unlink()
            except OSError as cleanup:
                cleanup_errors.append(str(cleanup))
        report['cleanup_errors'] = cleanup_errors
        report['performance'] = telemetry.snapshot()
        (log_dir / 'result.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')


def frozen_check_main(argv):
    """Explicit release verification entry, using the production shared cache."""
    parser = argparse.ArgumentParser()
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('report', type=Path)
    parser.add_argument('--multiplier', type=int, choices=[1, 2, 3, 4], default=2)
    parser.add_argument('--scale', type=int, choices=[1, 2, 4], default=1)
    args = parser.parse_args(argv)
    if args.report.exists() or args.output.exists():
        raise ValueError('Verification output already exists')
    from dlss5tool.render_cache import RenderCache, encode_cached
    config = {'frame_generation_multiplier': args.multiplier, 'super_resolution_scale': args.scale,
              'guidance_mode': 0, 'host_backend': 'v2', 'dlss_runtime': '__bundled__',
              'host_zero_fast_path': True, 'hdr_mode': True, 'output_mix': .7, 'intensity': .5}
    manager = RenderCache(1024**3)
    cancel = threading.Event()
    timer = threading.Timer(180, cancel.set)
    timer.start()
    try:
        session = manager.session(args.source, config)
        metadata = session.wait_metadata(cancel)
        for index in range(metadata['source_frames']*args.multiplier):
            session.wait(index, cancel)
        result = encode_cached(session, args.output, config, cancel, lambda *_: None)
        result['runtime_files'] = [str(p) for p in runtime_files()]
        args.report.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    finally:
        timer.cancel()
        manager.close()


def main():
    parser = argparse.ArgumentParser(description=WARNING)
    parser.add_argument('source')
    parser.add_argument('output')
    parser.add_argument('--multiplier', type=int, choices=[1, 2, 3, 4], default=2)
    parser.add_argument('--scale', type=int, choices=[1, 2, 4], default=1)
    parser.add_argument('--enhance', action='store_true')
    parser.add_argument('--gpu-worker',type=Path,help='Explicit candidate worker (SDR final-view only)')
    parser.add_argument('--gpu-encoder',type=Path,help='Explicit candidate NVENC DLL')
    parser.add_argument('--gpu-sdr-ptx',type=Path,help='Verified SDR conversion PTX')
    parser.add_argument('--gpu-hdr-ptx',type=Path,help='Verified HDR conversion PTX')
    parser.add_argument('--gpu-host',type=Path,help='Compatible v2 enhancement host for GPU output')
    parser.add_argument('--gpu-device',type=int,default=0)
    args = parser.parse_args()
    selected=(args.gpu_worker,args.gpu_encoder,args.gpu_sdr_ptx)
    if any(selected) and not all(selected):parser.error('All three GPU candidate paths are required')
    gpu_export=(dict(worker=args.gpu_worker,native_library=args.gpu_encoder,sdr_ptx=args.gpu_sdr_ptx,
        hdr_ptx=args.gpu_hdr_ptx,host_library=args.gpu_host,device_ordinal=args.gpu_device) if all(selected) else None)
    export_video(args.source, args.output, multiplier=args.multiplier, scale=args.scale,
                 enhance=args.enhance, progress=lambda message, _: print(message, flush=True),
                 settings={'sdr_color_space': 'legacy'} if gpu_export is not None else None,
                 gpu_export=gpu_export)


if __name__ == '__main__':
    main()
