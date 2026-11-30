from pathlib import Path
from fractions import Fraction
import tempfile
import threading
import unittest
from unittest.mock import Mock,patch

import numpy as np

from dlss5tool.cuda_hdr_yuv import chroma_tables,CudaHdrConverter
from dlss5tool.encoding_contract import frame_encoding_contract
from dlss5tool.gpu_export_runtime import eligible,create_video_writer
from dlss5tool.gpu_export_process import ProcessGpuVideoWriter


class HdrContractTests(unittest.TestCase):
    def test_chroma_filters_preserve_dc_and_stay_inside_image(self):
        for size in (16,32,180,322,2160):
            for precision in (4096,16384):
                indices,weights=chroma_tables(size,precision)
                self.assertEqual(indices.shape,(size//2,8))
                self.assertTrue(np.all(weights.sum(axis=1)==precision))
                self.assertGreaterEqual(indices.min(),0);self.assertLess(indices.max(),size)

    def test_hdr_contract_rejects_scaling_sdr_wrong_matrix(self):
        for metadata in (None,dict(color_transfer='smpte2084',color_primaries='bt709',color_space='bt709')):
            contract=frame_encoding_contract(320,180,24,320,180,False,metadata)
            with self.assertRaises(ValueError):CudaHdrConverter.from_contract('unused',contract)
        metadata=dict(color_transfer='arib-std-b67',color_primaries='bt2020',color_space='bt2020nc')
        contract=frame_encoding_contract(320,180,24,640,360,True,metadata)
        with self.assertRaises(ValueError):CudaHdrConverter.from_contract('unused',contract)
        contract=frame_encoding_contract(320,180,24,320,180,False,metadata)
        with patch.object(CudaHdrConverter,'__init__',return_value=None) as initialize:
            CudaHdrConverter.from_contract('ptx',contract);initialize.assert_called_once_with('ptx',320,180)


class RoutingTests(unittest.TestCase):
    def test_ordered_packet_remux_routes_to_encoder_without_b_frames(self):
        with patch('dlss5tool.video_export.FFmpegVideoWriter') as legacy, \
                patch('dlss5tool.gpu_export_runtime.load_components') as components:
            create_video_writer('out.mp4', 320, 180, 24, disable_b_frames=True)
        legacy.assert_called_once_with('out.mp4', 320, 180, 24, cancel=None, disable_b_frames=True)
        components.assert_not_called()

    def test_unsupported_contracts_keep_original_encoder(self):
        for options in (dict(use_nvenc=False),dict(nvenc_preset='p7'),dict(rate_control='bitrate'),
                        dict(quality_profile='maximum'),dict(codec='hevc'),dict(output_size=(640,360))):
            self.assertFalse(eligible(320,180,**options))
            with patch('dlss5tool.video_export.FFmpegVideoWriter') as legacy:
                create_video_writer('out.mp4',320,180,24,**options)
                legacy.assert_called_once_with('out.mp4',320,180,24,**options)

    def test_missing_components_do_not_change_existing_export(self):
        with patch('dlss5tool.gpu_export_runtime.load_components',return_value=None), \
             patch('dlss5tool.video_export.FFmpegVideoWriter') as legacy:
            create_video_writer('out.mp4',320,180,24)
            legacy.assert_called_once()

    def test_cpu_origin_sdr_never_auto_selects_known_slower_path(self):
        with patch('dlss5tool.gpu_export_runtime.load_components') as load, \
             patch('dlss5tool.video_export.FFmpegVideoWriter') as legacy:
            create_video_writer('out.mp4',1920,1080,24)
            load.assert_not_called();legacy.assert_called_once()

    def test_tagged_bt709_sdr_routes_to_ffmpeg_until_native_bt709_ships(self):
        self.assertFalse(eligible(1920,1080))
        self.assertTrue(eligible(1920,1080,sdr_color_space='legacy'))
        with patch('dlss5tool.gpu_export_runtime.load_components') as load, \
             patch('dlss5tool.video_export.FFmpegVideoWriter') as legacy:
            create_video_writer('out.mp4',1920,1080,24,gpu_options={'sdr_ptx':'ptx'})
            load.assert_not_called();legacy.assert_called_once()

    def test_explicit_legacy_reaches_the_native_writer(self):
        from dlss5tool.gpu_video_export import NativeGpuVideoWriter

        with tempfile.TemporaryDirectory() as tmp, \
                patch("dlss5tool.gpu_video_export.CudaSession") as cuda, \
                patch("dlss5tool.gpu_video_export.CudaSdrConverter.from_contract") as converter, \
                patch("dlss5tool.gpu_video_export.NativeYuvEncoder"), \
                patch("dlss5tool.gpu_video_export.PacketVideoWriter"):
            cuda.return_value.device.value = 0
            writer = NativeGpuVideoWriter(
                Path(tmp) / "legacy.mp4", 320, 180, 24,
                native_library="encoder.dll", sdr_ptx="sdr.ptx", sdr_color_space="legacy",
            )
            try:
                self.assertEqual(writer.frame_contract.output_color_args, ())
                converter.assert_called_once_with("sdr.ptx", writer.frame_contract)
            finally:
                writer.abort()

    def test_legacy_factory_routes_to_native_process_with_its_contract(self):
        components = {"native_library": "encoder.dll", "sdr_ptx": "sdr.ptx"}
        with patch("dlss5tool.gpu_export_runtime.eligible", return_value=True), \
                patch("dlss5tool.video_export.find_ffmpeg", return_value="ffmpeg"), \
                patch("dlss5tool.video_export.select_video_encoder", return_value=("h264", True)), \
                patch("dlss5tool.gpu_export_process.ProcessGpuVideoWriter") as process_writer:
            writer = create_video_writer(
                "out.mp4", 320, 180, 24, gpu_options=components, sdr_color_space="legacy",
            )
        self.assertIs(writer, process_writer.return_value)
        process_writer.assert_called_once_with(
            "out.mp4", 320, 180, 24, cancel=None, device_ordinal=0,
            sdr_color_space="legacy", **components,
        )

    def test_legacy_factory_fallback_passes_contract_to_ffmpeg(self):
        with tempfile.TemporaryDirectory() as tmp:
            destination = Path(tmp) / "legacy.mp4"
            writer = create_video_writer(
                destination, 64, 32, 24, gpu_options={"sdr_ptx": "unused"},
                use_nvenc=False, sdr_color_space="legacy",
            )
            try:
                self.assertFalse(writer.uses_nvenc)
                self.assertEqual(writer.frame_contract.output_color_args, ())
                writer.write(np.zeros((32, 64, 3), np.uint8))
                writer.finish()
                self.assertTrue(destination.is_file())
            finally:
                writer.abort()

    def test_native_capability_probe_can_select_original_software(self):
        hdr=dict(color_transfer='smpte2084',color_primaries='bt2020',color_space='bt2020nc')
        with patch('dlss5tool.video_export.select_video_encoder',return_value=('hevc',False)), \
             patch('dlss5tool.video_export.find_ffmpeg',return_value='ffmpeg'), \
             patch('dlss5tool.video_export.FFmpegVideoWriter') as legacy:
            create_video_writer('out.mp4',1920,1080,24,hdr_metadata=hdr,gpu_options={'hdr_ptx':'ptx'})
            legacy.assert_called_once()


class WorkerContainmentTests(unittest.TestCase):
    def session(self):
        s=ProcessGpuVideoWriter.__new__(ProcessGpuVideoWriter)
        s._cancel=None;s._timeout=0;s._closed=False;s._failed=False
        s._connection=Mock();s._connection.poll.return_value=False;s._proc=Mock()
        s._proc.is_alive.return_value=True;s._terminate=Mock()
        return s

    def test_timeout_terminates_owner(self):
        s=self.session()
        with self.assertRaisesRegex(RuntimeError,'timed out'):s._receive()
        s._terminate.assert_called_once()

    def test_disconnect_terminates_owner(self):
        s=self.session();s._connection.send.side_effect=BrokenPipeError()
        with self.assertRaisesRegex(RuntimeError,'connection'):s._request({})
        s._terminate.assert_called_once()

    def test_cancel_terminates_owner(self):
        from dlss5tool.frame_generation import Cancelled
        s=self.session();s._cancel=threading.Event();s._cancel.set()
        with self.assertRaises(Cancelled):s._receive()
        s._terminate.assert_called_once()
