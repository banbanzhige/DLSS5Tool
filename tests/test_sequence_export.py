"""Lossless PNG image-sequence export, 16-bit SDR input, ICC profiles, and routing."""
from pathlib import Path
import queue
import stat
import struct
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest import mock
import zlib

import cv2
import numpy as np
from PIL import Image, ImageCms

from dlss5tool import export_queue, frame_generation as fg, gui, image_sequence as seq, render_cache as rc
from dlss5tool import sequence_export as png_export
from dlss5tool.frame_generation import Cancelled
from dlss5tool.sequence_export import (
    ImageSequenceWriter,
    SEQUENCE_OUTPUT_CONTAINER,
    estimate_sequence_output_bytes,
    is_sequence_output_container,
)
from dlss5tool.video_export import FFmpegHDRVideoReader
from tests.tk_subprocess import run_tk_check


def _fake_icc_profile(description: str) -> bytes:
    """Give a valid RGB profile a distinct description for metadata tests."""
    profile = bytearray(ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes())
    description_bytes = description.encode("utf-16-be")
    desc_tag = struct.pack(">4s4xII4sII", b"mluc", 1, 12, b"enUS", len(description_bytes), 28)
    desc_tag += description_bytes
    count = struct.unpack_from(">I", profile, 128)[0]
    for offset in range(132, 132 + count * 12, 12):
        if profile[offset:offset + 4] == b"desc":
            struct.pack_into(">II", profile, offset + 4, len(profile), len(desc_tag))
            profile.extend(desc_tag)
            profile.extend(bytes(-len(profile) % 4))
            struct.pack_into(">I", profile, 0, len(profile))
            profile[84:100] = bytes(16)
            return bytes(profile)
    raise AssertionError("sRGB test profile has no description tag")


def _write_png(path: Path, pixels: np.ndarray, *, icc_profile: bytes | None = None) -> Path:
    if icc_profile is not None and pixels.dtype == np.uint8:
        rgb = cv2.cvtColor(pixels, cv2.COLOR_BGR2RGB)
        Image.fromarray(rgb, mode="RGB").save(str(path), format="PNG", icc_profile=icc_profile)
        return path
    ok, encoded = cv2.imencode(path.suffix, pixels)
    assert ok
    encoded.tofile(str(path))
    return path


class SequenceWriterTests(unittest.TestCase):
    def test_finish_waits_for_slow_writes_when_queue_is_full(self):
        started = threading.Event()
        release = threading.Event()
        encode_png = png_export._encode_png

        def slow_encode(path, image, **options):
            if not started.is_set():
                started.set()
                if not release.wait(3):
                    raise RuntimeError("test did not release the writer")
            encode_png(path, image, **options)

        with tempfile.TemporaryDirectory() as tmp:
            destination = Path(tmp) / "full-queue"
            writer = ImageSequenceWriter(destination, 16, 16, 24, max_pending=2)
            original_put = writer._queue.put
            waited_for_space = False

            def put(item, **options):
                nonlocal waited_for_space
                if item is None and waited_for_space:
                    release.set()
                try:
                    return original_put(item, **options)
                except queue.Full:
                    waited_for_space = True
                    raise

            try:
                with mock.patch.object(png_export, "_encode_png", side_effect=slow_encode):
                    writer.write(np.zeros((16, 16, 3), np.uint8))
                    self.assertTrue(started.wait(2))
                    for value in (1, 2):
                        writer.write(np.full((16, 16, 3), value, np.uint8))
                    with mock.patch.object(writer._queue, "put", side_effect=put):
                        writer.finish()
                self.assertTrue(waited_for_space)
                self.assertEqual(
                    sorted(path.name for path in destination.iterdir()),
                    ["frame_000001.png", "frame_000002.png", "frame_000003.png"],
                )
            finally:
                release.set()
                writer.abort()

    def test_staging_cleanup_rejects_link_reparse_points_and_changed_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            parent = Path(tmp) / "destination"
            parent.mkdir()
            staging = parent / (".frames.seq-" + "a" * 32)
            staging.mkdir()
            identity = png_export._staging_identity(staging)
            probe = staging / "keep.png"
            probe.touch()
            path_type = type(staging)
            lstat = path_type.lstat
            stat_fn = path_type.stat
            for tag_name, tag in (
                ("unspecified", 0),
                ("junction", getattr(stat, "IO_REPARSE_TAG_MOUNT_POINT", 0xA0000003)),
                ("symlink", getattr(stat, "IO_REPARSE_TAG_SYMLINK", 0xA000000C)),
            ):
                with self.subTest(tag=tag_name):
                    def reparse_info(path, *, _tag=tag):
                        if path == staging:
                            return SimpleNamespace(
                                st_mode=stat.S_IFDIR,
                                st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT,
                                st_reparse_tag=_tag,
                            )
                        return lstat(path)

                    with mock.patch.object(path_type, "lstat", reparse_info):
                        with self.assertRaisesRegex(ValueError, "重解析点"):
                            png_export._safe_remove_temp_dir(staging, identity)
                    self.assertTrue(probe.is_file())

            parent_id, staging_id = identity
            for label, bad_identity in (
                ("staging-changed", (parent_id, (staging_id[0], staging_id[1] + 1))),
                ("parent-changed", ((parent_id[0], parent_id[1] + 1), staging_id)),
            ):
                with self.subTest(case=label):
                    with self.assertRaisesRegex(ValueError, "已被替换"):
                        png_export._safe_remove_temp_dir(staging, bad_identity)
                    self.assertTrue(probe.is_file())

            def reparse_child(path):
                if path == probe:
                    return SimpleNamespace(
                        st_mode=stat.S_IFREG,
                        st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT,
                        st_reparse_tag=getattr(stat, "IO_REPARSE_TAG_SYMLINK", 0xA000000C),
                    )
                return lstat(path)

            with mock.patch.object(path_type, "lstat", reparse_child):
                png_export._safe_remove_temp_dir(staging, identity)
            self.assertTrue(probe.is_file())

            # Windows OneDrive Cloud Files folders carry FILE_ATTRIBUTE_REPARSE_POINT
            # with a non-surrogate cloud tag (0x9000*01A), and users may also store
            # exports beneath a junctioned media drive; neither should block export.
            cloud_tag = 0x9000601A
            mount_tag = getattr(stat, "IO_REPARSE_TAG_MOUNT_POINT", 0xA0000003)

            def cloud_and_mounted_parent_lstat(path):
                real = lstat(path)
                if path == parent:
                    return SimpleNamespace(
                        st_mode=real.st_mode,
                        st_dev=real.st_dev,
                        st_ino=real.st_ino,
                        st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT,
                        st_reparse_tag=mount_tag,
                    )
                if path.parent == parent or path.parent.parent == parent:
                    return SimpleNamespace(
                        st_mode=real.st_mode,
                        st_dev=real.st_dev,
                        st_ino=real.st_ino,
                        st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT,
                        st_reparse_tag=cloud_tag,
                    )
                return real

            out_dir = parent / "onedrive_out"
            cancel_dir = parent / "onedrive_cancelled"
            with mock.patch.object(path_type, "lstat", cloud_and_mounted_parent_lstat), \
                    mock.patch.object(path_type, "stat", stat_fn):
                writer = ImageSequenceWriter(out_dir, 16, 16, 24)
                try:
                    writer.write(np.zeros((16, 16, 3), np.uint8))
                    writer.finish()
                finally:
                    writer.abort()
                cancelled = ImageSequenceWriter(cancel_dir, 16, 16, 24)
                cancelled.write(np.zeros((16, 16, 3), np.uint8))
                cancelled.abort()
            self.assertEqual([p.name for p in out_dir.iterdir()], ["frame_000001.png"])
            self.assertFalse(cancel_dir.exists())
            self.assertEqual(list(parent.glob(".onedrive_cancelled.seq-*")), [])

    def test_sdr_sequence_preserves_original_names_pixels_and_icc(self):
        icc = _fake_icc_profile("Display P3")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src_dir = root / "src"
            src_dir.mkdir()
            expected = []
            for idx in range(50, 54):
                frame = np.full((32, 48, 3), (idx, 120, 210), dtype=np.uint8)
                expected.append(frame)
                _write_png(src_dir / f"镜头{idx:04d}.png", frame, icc_profile=icc)
            source_seq = seq.ImageSequence.scan(src_dir / "镜头0050.png", 24)
            self.assertEqual(seq.describe_icc_profile(source_seq.icc_profile), "Display P3")
            self.assertEqual(seq.non_srgb_icc_name(source_seq.icc_profile), "Display P3")

            out_dir = root / "镜头0050_dlss"
            writer = ImageSequenceWriter(
                out_dir, 48, 32, 24,
                source_sequence=source_seq,
            )
            for frame in expected:
                writer.write(frame)
            writer.finish()

            written = sorted(out_dir.iterdir())
            self.assertEqual([p.name for p in written], [f"镜头{i:04d}.png" for i in range(50, 54)])
            for path, orig in zip(written, expected):
                decoded = cv2.imdecode(np.fromfile(path, dtype=np.uint8), cv2.IMREAD_UNCHANGED)
                np.testing.assert_array_equal(decoded, orig)
                self.assertEqual(seq.read_icc_profile(path), icc)
            self.assertEqual(list(root.glob(".*.seq-*")), [])

    def test_icc_follows_each_source_frame_or_a_uniform_interpolated_sequence(self):
        sm = _fake_icc_profile("sRGB IEC61966-2.1")
        p3 = _fake_icc_profile("Display P3")
        pixels = np.full((16, 16, 3), (40, 120, 200), np.uint8)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            files = tuple(_write_png(root / f"scene_{i}.png", pixels, icc_profile=icc)
                          for i, icc in enumerate((sm, p3), 1))
            source = seq.ImageSequence.scan(files[0], 24)
            self.assertEqual(seq.propose(files[0])[0].icc_name, "Display P3")
            for name, multiplier, expected in (("same-rate", 1, (sm, p3)), ("interpolated", 2, (None,) * 4)):
                with self.subTest(name=name):
                    output = root / name
                    writer = ImageSequenceWriter(output, 16, 16, 24 * multiplier,
                                                 source_sequence=source, multiplier=multiplier)
                    try:
                        for _ in expected:
                            writer.write(pixels)
                        writer.finish()
                    finally:
                        writer.abort()
                    written = sorted(output.iterdir())
                    self.assertEqual(tuple(seq.read_icc_profile(path) for path in written), expected)
                    if multiplier == 2:
                        with Image.open(written[0]) as image:
                            self.assertIn("srgb", image.info)

            _write_png(files[0], pixels, icc_profile=p3)
            source = seq.ImageSequence.scan(files[0], 24)
            for name, source_sequence, multiplier, expected in (
                ("uniform", source, 2, p3),
                ("tone-mapped", SimpleNamespace(files=files, color_profile="hdr10_pq"), 1, None),
            ):
                with self.subTest(name=name):
                    output = root / name
                    writer = ImageSequenceWriter(output, 16, 16, 24 * multiplier,
                                                 source_sequence=source_sequence, multiplier=multiplier)
                    try:
                        for _ in range(len(files) * multiplier):
                            writer.write(pixels)
                        writer.finish()
                    finally:
                        writer.abort()
                    self.assertTrue(all(seq.read_icc_profile(path) == expected for path in output.iterdir()))

    def test_hdr_cicp_signals_full_range_pq_and_hlg_without_changing_rgb_samples(self):
        frame = np.full((16, 16, 4), (0.25, 0.5, 0.75, 1), np.float32)
        expected_bgr = np.rint(frame[..., 2::-1] * 65535).astype(np.uint16)
        with tempfile.TemporaryDirectory() as tmp:
            for transfer, code in (("smpte2084", 16), ("arib-std-b67", 18)):
                with self.subTest(transfer=transfer):
                    output = Path(tmp) / transfer
                    writer = ImageSequenceWriter(
                        output, 16, 16, 24,
                        hdr_metadata=dict(color_transfer=transfer, color_primaries="bt2020",
                                          color_space="bt2020nc", color_range="tv"),
                    )
                    try:
                        writer.write(frame)
                        writer.finish()
                    finally:
                        writer.abort()
                    path = output / "frame_000001.png"
                    data = path.read_bytes()
                    size, kind, payload, crc = struct.unpack_from(">I4s4sI", data, 33)
                    self.assertEqual((size, kind, payload), (4, b"cICP", bytes((9, code, 0, 1))))
                    self.assertEqual(crc, zlib.crc32(kind + payload))
                    decoded = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_UNCHANGED)
                    np.testing.assert_array_equal(decoded, expected_bgr)

    def test_hdr_16bit_png_sequence_roundtrips_with_hdr_reader(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            out_dir = root / "hdr_out"
            hdr_meta = {
                "is_hdr": True,
                "profile": "hdr10_pq",
                "color_transfer": "smpte2084",
                "color_primaries": "bt2020",
                "color_space": "bt2020nc",
                "color_range": "pc",
            }
            ramp = np.linspace(0.0, 1.0, 32 * 48, dtype=np.float32).reshape(32, 48)
            frames = []
            for idx in range(3):
                rgba = np.ones((32, 48, 4), dtype=np.float32)
                rgba[..., 0] = np.clip(ramp + idx * 0.01, 0.0, 1.0)
                rgba[..., 1] = np.clip(ramp * 0.5 + 0.1, 0.0, 1.0)
                rgba[..., 2] = np.clip(1.0 - ramp * 0.6, 0.0, 1.0)
                frames.append(rgba.astype(np.float16))

            writer = ImageSequenceWriter(
                out_dir, 48, 32, 24,
                hdr_metadata=hdr_meta,
                stem="高光",
                total_frames=len(frames),
            )
            for frame in frames:
                writer.write(frame)
            writer.finish()

            outputs = sorted(out_dir.iterdir())
            self.assertEqual([p.name for p in outputs], ["高光_000001.png", "高光_000002.png", "高光_000003.png"])
            reimported = seq.ImageSequence.scan(outputs[0], 24, color_profile="hdr10_pq")
            manifest = reimported.save(root / "records")
            reader = FFmpegHDRVideoReader(manifest, 48, 32, reimported.metadata)
            try:
                for orig in frames:
                    restored = reader.read()
                    self.assertIsNotNone(restored)
                    self.assertEqual(restored.dtype, np.float16)
                    np.testing.assert_allclose(
                        restored[..., :3].astype(np.float32),
                        orig[..., :3].astype(np.float32),
                        atol=1e-3,
                    )
            finally:
                reader.close()

    def test_interpolated_naming_resize_and_cancellation_cleanup(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src_dir = root / "src"
            src_dir.mkdir()
            for idx in (1, 2):
                _write_png(src_dir / f"shot_{idx:03d}_a.jpg", np.full((32, 64, 3), idx * 40, np.uint8))
            source_seq = seq.ImageSequence.scan(src_dir / "shot_001_a.jpg", 24)

            out_dir = root / "resized"
            writer = ImageSequenceWriter(
                out_dir, 64, 32, 48,
                output_size=(32, 16),
                source_sequence=source_seq,
                multiplier=2,
                total_frames=4,
            )
            for idx in range(4):
                writer.write(np.full((32, 64, 3), idx * 50, np.uint8))
            writer.finish()
            files = sorted(out_dir.iterdir())
            self.assertEqual(
                [p.name for p in files],
                ["shot_000001_a.png", "shot_000002_a.png", "shot_000003_a.png", "shot_000004_a.png"],
            )
            sample = cv2.imdecode(np.fromfile(files[0], dtype=np.uint8), cv2.IMREAD_UNCHANGED)
            self.assertEqual(sample.shape, (16, 32, 3))

            # Refuses overwriting an existing directory.
            with self.assertRaises(FileExistsError):
                ImageSequenceWriter(out_dir, 64, 32, 24)

            # Cancelled writer cleans its private staging folder cleanly.
            cancel = threading.Event()
            cancelled_dir = root / "cancelled"
            writer2 = ImageSequenceWriter(cancelled_dir, 64, 32, 24, cancel=cancel)
            writer2.write(np.zeros((32, 64, 3), np.uint8))
            cancel.set()
            with self.assertRaises(Cancelled):
                writer2.finish()
            self.assertFalse(cancelled_dir.exists())
            self.assertEqual(list(root.glob(".*.seq-*")), [])


class SixteenBitSdrAndIccSequenceTests(unittest.TestCase):
    def test_srgb16_sequence_decodes_rounded_8bit_and_is_not_hdr(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            values = np.array([[[0, 32768, 65535], [16384, 49152, 257]]], dtype=np.uint16)
            for idx in (1, 2):
                _write_png(root / f"cg_{idx:03d}.png", values)
            sequence = seq.ImageSequence.scan(root / "cg_001.png", 24, color_profile="srgb16")
            manifest = sequence.save(root / "records")
            loaded = seq.ImageSequence.load(manifest)
            self.assertEqual(loaded.color_profile, "srgb16")
            self.assertFalse(loaded.metadata["is_hdr"])
            self.assertEqual(loaded.metadata["profile"], "srgb")
            frame = loaded.read(0)
            self.assertEqual(frame.dtype, np.uint8)
            np.testing.assert_array_equal(frame, np.array([[[0, 128, 255], [64, 191, 1]]], dtype=np.uint8))

    def test_propose_detects_non_srgb_icc_and_ignores_srgb_icc(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            p3 = _fake_icc_profile("Display P3")
            srgb = _fake_icc_profile("sRGB IEC61966-2.1")
            for idx in (1, 2):
                _write_png(root / f"p3_{idx:02d}.png", np.full((16, 16, 3), 100, np.uint8), icc_profile=p3)
                _write_png(root / f"srgb_{idx:02d}.png", np.full((16, 16, 3), 100, np.uint8), icc_profile=srgb)
            groups = seq.propose(root / "p3_01.png")
            by_first = {g.files[0].name: g for g in groups}
            self.assertEqual(by_first["p3_01.png"].icc_name, "Display P3")
            self.assertEqual(by_first["srgb_01.png"].icc_name, "")

    def test_import_dialog_supports_srgb16_and_displays_icc_warning(self):
        # Tcl's interpreter state can affect the next Tk test in this process.
        run_tk_check(_check_import_dialog)


def _check_import_dialog():
    import tkinter as tk
    from tkinter import ttk
    from dlss5tool import i18n, image_sequence_dialog as dialog

    with tempfile.TemporaryDirectory() as tmp:
        root_dir = Path(tmp)
        p3 = _fake_icc_profile("Display P3")
        for idx in (1, 2):
            _write_png(root_dir / f"c_{idx:02d}.png", np.full((16, 16, 3), 100, np.uint8), icc_profile=p3)
            _write_png(root_dir / f"sixteen_{idx:02d}.png", np.full((16, 16, 3), 32768, np.uint16))

        def state_path(name):
            if name == "image-sequences":
                return root_dir / "dialog-records"
            return root_dir / name

        def walk(widget):
            yield widget
            for child in widget.winfo_children():
                yield from walk(child)

        def widget_shown(widget):
            node = widget
            top = widget.winfo_toplevel()
            while node is not None and node is not top:
                parent = node.master
                if node.winfo_manager():
                    node = parent
                    continue
                if parent is not None and parent.winfo_class() == "Canvas":
                    node = parent
                    continue
                return False
            return True

        previous_language = i18n.get_language()
        tk_root = submit_after = timer = None
        failures = []
        seen_icc_notice = []

        def submit():
            nonlocal submit_after
            submit_after = None
            widgets = list(walk(tk_root))
            confirms = [
                w for w in widgets
                if callable(getattr(w, "invoke", None))
                and _safe_cget(w, "text") == dialog.tr("sequence.confirm")
                and _safe_cget(w, "state") == "normal"
            ]
            combos = [w for w in widgets if isinstance(w, ttk.Combobox) and widget_shown(w)]
            labels = [str(_safe_cget(w, "text")) for w in widgets if isinstance(w, ttk.Label) and widget_shown(w)]
            if not confirms or not combos:
                submit_after = tk_root.after(30, submit)
                return
            if any("Display P3" in text for text in labels):
                seen_icc_notice.append(True)
            # Index 2 corresponds to srgb16 (16-bit SDR PNG).
            combos[0].current(2)
            combos[0].event_generate("<<ComboboxSelected>>")
            confirms[0].invoke()

        def _safe_cget(widget, option):
            try:
                return str(widget.cget(option))
            except tk.TclError:
                return ""

        def timeout():
            failures.append("dialog timeout")
            for child in tk_root.winfo_children():
                if isinstance(child, tk.Toplevel):
                    child.destroy()

        try:
            i18n.set_language("zh_CN")
            tk_root = tk.Tk()
            tk_root.withdraw()
            tk_root.report_callback_exception = lambda _type, error, _traceback: failures.append(str(error))
            submit_after = tk_root.after(50, submit)
            timer = tk_root.after(5000, timeout)
            with mock.patch.object(dialog.paths, "state_path", side_effect=state_path):
                manifests = dialog.ask_sequence(
                    tk_root, [root_dir / "c_01.png", root_dir / "sixteen_01.png"]
                )
            assert not failures, failures
            assert seen_icc_notice
            loaded = {seq.ImageSequence.load(path).color_profile for path in manifests}
            assert loaded == {"srgb", "srgb16"}, loaded
        finally:
            i18n.set_language(previous_language)
            if tk_root is not None:
                for callback in (submit_after, timer):
                    if callback is not None:
                        tk_root.after_cancel(callback)
                tk_root.destroy()
                tk_root = None


class SequenceExportIntegrationTests(unittest.TestCase):
    @staticmethod
    def _cached_session(source, *, width=48, height=32, count=3):
        metadata = dict(
            width=width, height=height, source_frames=count, hdr_metadata=None,
            output_rate="24", source_rate="24", source_metadata={},
        )
        session = mock.Mock(source=source, multiplier=1, settings={}, result={})
        session.wait_metadata.return_value = metadata
        session.metadata = metadata
        session.snapshot.return_value = {"computed": count}
        session.condition = threading.RLock()
        session.cache = {}

        def wait_frame(index, _cancel):
            rgba = np.full((height, width, 4), (index * 30 + 10, 80, 160, 255), np.uint8)
            return rgba, rgba

        session.wait.side_effect = wait_frame
        return session

    def test_encode_cached_exports_resized_pngs_with_source_frame_names(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src_dir = root / "src"
            src_dir.mkdir()
            for idx in range(10, 13):
                _write_png(src_dir / f"clip_{idx:04d}.png", np.full((32, 48, 3), idx * 10, np.uint8))
            source_seq = seq.ImageSequence.scan(src_dir / "clip_0010.png", 24)
            manifest = source_seq.save(root / "records")

            session = self._cached_session(manifest)
            destination = root / "clip_0010_dlss"
            with mock.patch.object(rc.shutil, "disk_usage", return_value=SimpleNamespace(free=100 * 1024**3)):
                result = rc.encode_cached(
                    session, destination,
                    {"output_container": SEQUENCE_OUTPUT_CONTAINER, "output_size": (24, 16)},
                    threading.Event(), lambda *_: None,
                )
            self.assertEqual(result["status"], "complete")
            self.assertTrue(destination.is_dir())
            outputs = sorted(destination.iterdir())
            self.assertEqual([p.name for p in outputs], ["clip_0010.png", "clip_0011.png", "clip_0012.png"])
            first = cv2.imdecode(np.fromfile(outputs[0], dtype=np.uint8), cv2.IMREAD_UNCHANGED)
            self.assertEqual(first.shape, (16, 24, 3))
            # RGBA(10, 80, 160) -> BGR(160, 80, 10)
            self.assertEqual(tuple(int(v) for v in first[8, 12]), (160, 80, 10))

    def test_plain_png_export_accepts_small_and_odd_source_dimensions(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for width, height in ((64, 32), (321, 181)):
                with self.subTest(size=(width, height)):
                    source = root / f"source-{width}"
                    source.mkdir()
                    frame = np.full((height, width, 3), (32, 140, 192), np.uint8)
                    for index in (1, 2):
                        _write_png(source / f"take_{index}.png", frame)
                    manifest = seq.ImageSequence.scan(source / "take_1.png", 24).save(root / "records")
                    settings = {"output_container": SEQUENCE_OUTPUT_CONTAINER, "nr_quality": {"total": 0}}
                    destination = root / f"output-{width}"
                    cache = rc.RenderCache(32 * 1024**2)
                    try:
                        with mock.patch.object(fg.paths, "state_path", side_effect=lambda name: root / name), \
                                mock.patch.object(rc.shutil, "disk_usage", return_value=SimpleNamespace(free=100 * 1024**3)), \
                                mock.patch("dlss5tool.super_resolution.query_gpu_memory", return_value=None), \
                                mock.patch("dlss5tool.memory_budget.require_memory_headroom"):
                            session = cache.session(manifest, settings)
                            result = rc.encode_cached(session, destination, settings, threading.Event(), lambda *_: None)
                    finally:
                        cache.close()
                    self.assertEqual(result["status"], "complete")
                    with Image.open(destination / "take_1.png") as image:
                        self.assertEqual(image.size, (width, height))

    def test_cached_png_cancel_after_rename_keeps_completed_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            destination = root / "frames"
            cancel = threading.Event()
            rename = png_export.os.rename

            def cancel_at_publication(source, target):
                rename(source, target)
                cancel.set()

            session = self._cached_session(str(root / "clip.mp4"))
            with mock.patch.object(png_export.os, "rename", side_effect=cancel_at_publication), \
                    mock.patch.object(rc.shutil, "disk_usage", return_value=SimpleNamespace(free=100 * 1024**3)):
                result = rc.encode_cached(
                    session, destination, {"output_container": SEQUENCE_OUTPUT_CONTAINER}, cancel, lambda *_: None,
                )
            self.assertTrue(cancel.is_set())
            self.assertEqual(result["status"], "complete")
            self.assertEqual(len(list(destination.glob("*.png"))), 3)
            session.suspend.assert_not_called()

    def test_cached_publish_rechecks_source_after_png_and_video_writes(self):
        with tempfile.TemporaryDirectory() as tmp:
            for container in (SEQUENCE_OUTPUT_CONTAINER, "mp4"):
                with self.subTest(container=container):
                    root = Path(tmp) / container
                    root.mkdir()
                    files = [root / f"shot_{index}.png" for index in (1, 2)]
                    for path in files:
                        _write_png(path, np.zeros((32, 48, 3), np.uint8))
                    manifest = seq.ImageSequence.scan(files[0], 24).save(root / "records")
                    session = self._cached_session(manifest, count=2)
                    encode_png = png_export._encode_png

                    def modify_during_png_write(path, image, **options):
                        encode_png(path, image, **options)
                        if path.name == files[-1].name:
                            files[-1].write_bytes(b"changed during PNG write")

                    def make_video_writer(staging, *_args, **_options):
                        def finish():
                            Path(staging).write_bytes(b"staged video")
                            files[-1].write_bytes(b"changed during video finish")
                        return mock.Mock(finish=finish)

                    destination = root / ("frames" if container == SEQUENCE_OUTPUT_CONTAINER else "video.mp4")
                    with mock.patch.object(png_export, "_encode_png", side_effect=modify_during_png_write), \
                            mock.patch("dlss5tool.gpu_export_runtime.create_video_writer", side_effect=make_video_writer), \
                            mock.patch.object(rc.shutil, "disk_usage", return_value=SimpleNamespace(free=100 * 1024**3)):
                        with self.assertRaisesRegex(ValueError, files[-1].name):
                            rc.encode_cached(
                                session, destination, {"output_container": container}, threading.Event(), lambda *_: None,
                            )
                    self.assertFalse(destination.exists())
                    self.assertEqual(list(root.glob(".*.seq-*")) + list(root.glob(".*.cache-*")), [])

    def test_gui_routes_video_and_sequence_png_sequence_outputs_and_normalizes_queue_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            app = gui.App.__new__(gui.App)
            app._queue_jobs = []
            app.queue_output_dir_var = SimpleNamespace(get=lambda: "")
            app._collect_export_settings = lambda: {"output_container": SEQUENCE_OUTPUT_CONTAINER}

            src_dir = root / "seq"
            src_dir.mkdir()
            for idx in (1, 2):
                _write_png(src_dir / f"scene_{idx:03d}.png", np.full((16, 16, 3), idx * 50, np.uint8))
            sequence = seq.ImageSequence.scan(src_dir / "scene_001.png", 24)
            manifest = sequence.save(root / "records")

            # "source" follows .dlssseq -> png_sequence directory; mp4 -> .mp4 file.
            out_follow = app._new_queue_output_path(manifest, "video", {"output_container": "source"})
            self.assertEqual(Path(out_follow), src_dir / "scene_001_dlss")
            out_video_seq = app._new_queue_output_path(
                str(root / "v1.2_clip.mp4"), "video", {"output_container": SEQUENCE_OUTPUT_CONTAINER}
            )
            self.assertEqual(Path(out_video_seq), root / "v1.2_clip_dlss")

            # Switching container back and forth preserves dotted folder stems.
            job = export_queue.ExportJob.create(
                str(root / "v1.2_clip.mp4"), out_video_seq, {},
                {"output_container": "mp4"},
            )
            app._queue_jobs = [job]
            as_mp4 = app._normalize_queue_output_path(job)
            self.assertEqual(Path(as_mp4), root / "v1.2_clip_dlss.mp4")
            job.output_path = as_mp4
            job.export_settings["output_container"] = SEQUENCE_OUTPUT_CONTAINER
            as_seq = app._normalize_queue_output_path(job)
            self.assertEqual(Path(as_seq), root / "v1.2_clip_dlss")

            # Export dispatch routes ordinary video with png_sequence through shared renderer.
            video_file = root / "movie.mp4"
            video_file.write_bytes(b"placeholder")
            app._collect_settings = lambda: {"output_view": 0, "output_mix": 1}
            config = dict(
                mode="parallel", output_container=SEQUENCE_OUTPUT_CONTAINER,
                output_resolution="source", custom_output_width=64, custom_output_height=64,
                super_resolution_scale=1, frame_generation_multiplier=1, hdr_mode=False,
                rate_control="quality", quality_profile="high", nvenc_preset="p5",
                video_bitrate_mbps=20,
            )
            app._collect_export_settings = lambda: config.copy()
            app._video_info = lambda *_a, **_kw: (4, 24.0, 64, 64)
            app._ensure_shared_cache_pool = lambda: SimpleNamespace(name="test")
            app._confirm_super_resolution_export = lambda *a, **kw: True
            for name in ("_wait_play_dlss", "_close_super_resolution", "_close_live",
                         "logln", "_end_export_ui", "_remember_export", "_cleanup_video_export"):
                setattr(app, name, mock.Mock())
            app._begin_export_ui = lambda _: setattr(app, "_export_t0", time.perf_counter())
            app._export_frame_generated_video = mock.Mock(return_value={
                "real_frames": 4, "generated_frames": 0, "output_rate": "24",
            })
            result = app._export_video_source(
                str(video_file), {}, config, {"is_hdr": False, "profile": "srgb"},
                out_path=str(root / "movie_dlss"), notify=False,
            )
            self.assertTrue(result["success"])
            passed = app._export_frame_generated_video.call_args.args[3]
            self.assertEqual(passed["mode"], "single")
            self.assertEqual(passed["resolved_container"], SEQUENCE_OUTPUT_CONTAINER)
            self.assertTrue(is_sequence_output_container(passed["resolved_container"]))
            self.assertEqual(
                estimate_sequence_output_bytes(1920, 1080, 10, is_hdr=False),
                1920 * 1080 * 3 * 10,
            )
            self.assertEqual(
                estimate_sequence_output_bytes(1920, 1080, 10, is_hdr=True),
                1920 * 1080 * 6 * 10,
            )

    def test_resident_routes_reject_sequence_output_and_unverified_sdr_bt709(self):
        from dlss5tool import device_sr_plan, resident_hdr, resident_sr

        settings = dict(
            super_resolution_scale=2, frame_generation_multiplier=1,
            nr_quality={"total": 0}, hdr_mode=False, output_view=0,
            output_container=SEQUENCE_OUTPUT_CONTAINER,
        )
        self.assertFalse(resident_sr.eligible_settings(settings))
        self.assertFalse(device_sr_plan.eligible_settings(settings))

        # Without explicit sdr_color_space='bt709' in loaded components, resident SDR falls back.
        sdr_video_settings = dict(settings, output_container="mp4")
        manager = mock.Mock()
        with mock.patch("dlss5tool.resident_sr_runtime.load_components", return_value={"verified_devices": []}):
            self.assertIsNone(
                resident_sr.try_export(
                    manager, "clip.mp4", "out.mp4", sdr_video_settings,
                    cancel=threading.Event(), progress=mock.Mock(),
                )
            )
        manager.inspect.assert_not_called()

        # resident_hdr also blocks SDR device_plan without BT.709 support.
        with mock.patch("dlss5tool.resident_hdr_runtime.load_components",
                        return_value={"verified_devices": [[4318, 10115]]}), \
                mock.patch("dlss5tool.dlss_engine.available_render_adapters",
                           return_value=[{"id": "gpu", "vendor_id": 4318, "device_id": 10115, "cuda_index": 0, "luid_high": 0, "luid_low": 1}]), \
                mock.patch("dlss5tool.device_sr_plan.make_plan",
                           return_value={"frames": 120, "width": 960, "height": 540, "scale": 2, "multiplier": 1, "rate": "24", "quality": "high"}):
            manager.has_complete_spatial.return_value = False
            self.assertIsNone(
                resident_hdr.try_export(
                    manager, "clip.mp4", "out.mp4",
                    dict(sdr_video_settings, nr_quality={"total": 1}),
                    cancel=threading.Event(), progress=mock.Mock(),
                )
            )


if __name__ == "__main__":
    unittest.main()
