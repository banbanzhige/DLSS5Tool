"""Transactional lossless PNG image-sequence export with bounded async I/O.

Designed as an independent writer sharing the core write/finish/abort surface
used by cached and sequence exports, without coupling to Tkinter widgets.
"""
from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import queue
import re
import stat
import struct
import threading
import uuid
import zlib

import cv2
import numpy as np

from dlss5tool.image_sequence import HDR_COLOR_PROFILES, read_icc_profile


SEQUENCE_OUTPUT_CONTAINER = "png_sequence"
_INVALID_STEM_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]+')
_STAGING_DIR_NAME = re.compile(r"\..+\.seq-[0-9a-f]{32}")
_PNG_IHDR_END = 33
_CICP_PRIMARIES = {"bt709": 1, "bt2020": 9, "smpte431": 11, "smpte432": 12}
_CICP_TRANSFERS = {"smpte2084": 16, "arib-std-b67": 18}
_REPARSE_TAG_NAME_SURROGATE = 0x20000000
_LINK_REPARSE_TAGS = (
    getattr(stat, "IO_REPARSE_TAG_SYMLINK", 0xA000000C),
    getattr(stat, "IO_REPARSE_TAG_MOUNT_POINT", 0xA0000003),
)


def is_sequence_output_container(value) -> bool:
    return str(value or "").strip().lower() == SEQUENCE_OUTPUT_CONTAINER


def estimate_sequence_output_bytes(width: int, height: int, total_frames: int, *, is_hdr: bool = False) -> int:
    """Conservative upper bound for PNG sequence output disk preflight."""
    pixels = max(1, int(width)) * max(1, int(height))
    bytes_per_pixel = 6 if is_hdr else 3
    return pixels * bytes_per_pixel * max(1, int(total_frames))


def _safe_stem(value: str, fallback: str = "frame") -> str:
    cleaned = _INVALID_STEM_CHARS.sub("_", str(value or "").strip()).strip(". ")
    return cleaned or fallback


def _numbered_parts(path: Path):
    match = re.fullmatch(r"(.*?)([0-9]+)([^0-9]*)", path.stem)
    if not match:
        return None
    return match.groups()


@dataclass(frozen=True)
class SequenceNamingPlan:
    source_stems: tuple[str, ...] | None
    prefix: str
    suffix: str
    digits: int
    start_index: int = 1

    @classmethod
    def build(cls, *, source_sequence=None, multiplier: int = 1, stem: str = "frame", total_frames: int | None = None):
        multiplier = max(1, int(multiplier or 1))
        if source_sequence is not None and multiplier == 1:
            return cls(
                source_stems=tuple(_safe_stem(Path(path).stem) for path in source_sequence.files),
                prefix="",
                suffix="",
                digits=6,
            )
        count = int(total_frames or 0)
        if source_sequence is not None:
            count = max(count, len(source_sequence.files) * multiplier)
            parts = _numbered_parts(Path(source_sequence.files[0]))
            if parts is not None:
                raw_prefix, raw_number, raw_suffix = parts
                prefix = _safe_stem(raw_prefix, fallback="") if raw_prefix else ""
                suffix = _safe_stem(raw_suffix, fallback="") if raw_suffix else ""
                if not prefix and not suffix:
                    prefix = "frame_"
                digits = max(len(raw_number), len(str(max(count, 1))), 6)
                return cls(source_stems=None, prefix=prefix, suffix=suffix, digits=digits, start_index=1)
        clean_stem = _safe_stem(stem, fallback="frame")
        digits = max(6, len(str(max(count, 1))))
        return cls(source_stems=None, prefix=f"{clean_stem}_", suffix="", digits=digits, start_index=1)

    def filename(self, index: int) -> str:
        if self.source_stems is not None and 0 <= index < len(self.source_stems):
            return f"{self.source_stems[index]}.png"
        number = self.start_index + int(index)
        return f"{self.prefix}{number:0{self.digits}d}{self.suffix}.png"


def _resolve_target_size(width: int, height: int, output_size):
    width, height = int(width), int(height)
    if output_size is None:
        return width, height
    try:
        out_w, out_h = (int(value) for value in output_size)
    except (TypeError, ValueError):
        return width, height
    if out_w <= 0 or out_h <= 0:
        return width, height
    return out_w, out_h


def _resize_frame(frame: np.ndarray, target_width: int, target_height: int) -> np.ndarray:
    src_h, src_w = frame.shape[:2]
    if (src_w, src_h) == (target_width, target_height):
        return frame
    shrinking = src_w > target_width or src_h > target_height
    interpolation = cv2.INTER_AREA if shrinking else cv2.INTER_LANCZOS4
    return cv2.resize(frame, (target_width, target_height), interpolation=interpolation)


def _png_chunk(kind: bytes, payload: bytes) -> bytes:
    return struct.pack(">I", len(payload)) + kind + payload + struct.pack(">I", zlib.crc32(kind + payload))


def _png_color_chunk(hdr_metadata) -> bytes:
    if hdr_metadata is None:
        return _png_chunk(b"sRGB", b"\0")
    primaries = _CICP_PRIMARIES.get(hdr_metadata["color_primaries"].lower(), 2)
    transfer = _CICP_TRANSFERS[hdr_metadata["color_transfer"]]
    # PNG stores RGB samples at full range. These fields describe the stored
    # pixels, regardless of the matrix and range of the source video.
    return _png_chunk(b"cICP", bytes((primaries, transfer, 0, 1)))


def _encode_png(path: Path, image: np.ndarray, *, icc_profile: bytes | None,
                color_chunk: bytes, compression: int) -> None:
    if icc_profile and image.dtype == np.uint8:
        from PIL import Image

        if image.ndim == 3 and image.shape[2] == 4:
            rgb = cv2.cvtColor(image, cv2.COLOR_BGRA2RGBA)
            pil = Image.fromarray(rgb, mode="RGBA")
        else:
            rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            pil = Image.fromarray(rgb, mode="RGB")
        with path.open("xb") as handle:
            pil.save(handle, format="PNG", compress_level=compression, icc_profile=icc_profile)
        return
    ok, encoded = cv2.imencode(".png", image, [cv2.IMWRITE_PNG_COMPRESSION, compression])
    if not ok:
        raise RuntimeError(f"PNG 编码失败：{path.name}")
    data = memoryview(encoded)
    with path.open("xb") as handle:
        handle.write(data[:_PNG_IHDR_END])
        handle.write(color_chunk)
        handle.write(data[_PNG_IHDR_END:])


def _is_link_reparse_point(info) -> bool:
    """Return True for symlinks, NTFS directory junctions, and mount points.

    Non-surrogate cloud placeholders (such as Windows OneDrive Cloud Files tags
    0x9000*01A) are regular synced directories rather than directory links and
    should not block exports into OneDrive folders.
    """
    if stat.S_ISLNK(info.st_mode):
        return True
    if not (getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
        return False
    tag = getattr(info, "st_reparse_tag", 0)
    if not tag:
        return True
    return bool(tag & _REPARSE_TAG_NAME_SURROGATE) or tag in _LINK_REPARSE_TAGS


def _parent_directory_identity(parent: Path):
    info = parent.stat()
    if not stat.S_ISDIR(info.st_mode):
        raise ValueError(f"图像序列输出路径不是目录：{parent}")
    return info.st_dev, info.st_ino


def _staging_identity(temp_dir: Path):
    if not temp_dir.is_absolute() or not _STAGING_DIR_NAME.fullmatch(temp_dir.name):
        raise ValueError(f"图像序列暂存目录无效：{temp_dir}")
    parent_identity = _parent_directory_identity(temp_dir.parent)
    info = temp_dir.lstat()
    if _is_link_reparse_point(info):
        raise ValueError(f"图像序列暂存目录包含重解析点：{temp_dir}")
    if not stat.S_ISDIR(info.st_mode):
        raise ValueError(f"图像序列暂存目录不是目录：{temp_dir}")
    return parent_identity, (info.st_dev, info.st_ino)


def _check_staging_dir(temp_dir: Path, identity) -> None:
    if _staging_identity(temp_dir) != identity:
        raise ValueError(f"图像序列暂存目录已被替换：{temp_dir}")


def _safe_remove_temp_dir(temp_dir: Path, identity) -> None:
    """Remove regular files from the staging directory created by this writer."""
    try:
        _check_staging_dir(temp_dir, identity)
    except FileNotFoundError:
        return
    for child in temp_dir.iterdir():
        try:
            info = child.lstat()
            if stat.S_ISREG(info.st_mode) and not _is_link_reparse_point(info):
                child.unlink()
        except FileNotFoundError:
            pass
    try:
        temp_dir.rmdir()
    except OSError:
        pass


class ImageSequenceWriter:
    """Write SDR 8-bit or HDR 16-bit PNG frames into an atomic output folder."""

    def __init__(
        self,
        output_dir,
        width: int,
        height: int,
        fps: float,
        *,
        hdr_metadata=None,
        output_size=None,
        source_sequence=None,
        multiplier: int = 1,
        stem: str = "frame",
        total_frames: int | None = None,
        icc_profile: bytes | None = None,
        cancel=None,
        compression: int = 1,
        max_pending: int = 2,
    ):
        from dlss5tool.video_export import classify_color_info

        self.output_path = os.path.abspath(str(output_dir))
        destination = Path(self.output_path)
        if os.path.lexists(destination):
            raise FileExistsError(f"输出目录已存在，不覆盖：{destination}")
        self.width = int(width)
        self.height = int(height)
        if self.width <= 0 or self.height <= 0:
            raise ValueError("图像序列导出尺寸必须为正整数")
        self.fps = float(fps)
        self.hdr_metadata = classify_color_info(hdr_metadata) if hdr_metadata else None
        self.is_hdr = bool(self.hdr_metadata and self.hdr_metadata["is_hdr"])
        self.output_width, self.output_height = _resolve_target_size(self.width, self.height, output_size)
        self._resize_output = (self.output_width, self.output_height) != (self.width, self.height)
        self.output_container = SEQUENCE_OUTPUT_CONTAINER
        self.uses_nvenc = False
        self.codec = "png16" if self.is_hdr else "png8"
        self.encoder_name = (
            "PNG 图像序列（16-bit HDR 无损）" if self.is_hdr else "PNG 图像序列（8-bit 无损）"
        )
        self.audio_mode = "图像序列不含音轨"
        self._cancel = cancel
        self._compression = max(0, min(9, int(compression)))
        self._color_chunk = _png_color_chunk(self.hdr_metadata if self.is_hdr else None)
        self._icc_profile = None
        self._icc_source_files = ()
        multiplier = max(1, int(multiplier or 1))
        if not self.is_hdr:
            if source_sequence is None:
                self._icc_profile = bytes(icc_profile) if icc_profile else None
            elif getattr(source_sequence, "color_profile", "srgb") not in HDR_COLOR_PROFILES:
                if multiplier == 1:
                    self._icc_source_files = tuple(source_sequence.files)
                else:
                    self._icc_profile = self._common_icc_profile(source_sequence.files)
        self._naming = SequenceNamingPlan.build(
            source_sequence=source_sequence,
            multiplier=multiplier,
            stem=stem or destination.name,
            total_frames=total_frames,
        )
        self._temp_dir = destination.parent / f".{destination.name}.seq-{uuid.uuid4().hex}"
        self._queue: queue.Queue = queue.Queue(maxsize=max(1, int(max_pending)))
        self._error: BaseException | None = None
        self._error_lock = threading.Lock()
        self._stop_event = threading.Event()
        self._frames = 0
        self._written_frames = 0
        self._finished = False
        self._aborted = False
        self._published = False
        self._check_cancel()
        try:
            _parent_directory_identity(destination.parent)
        except FileNotFoundError:
            raise ValueError(f"输出目录的父路径不存在：{destination.parent}") from None
        self._temp_dir.mkdir(exist_ok=False)
        self._temp_identity = _staging_identity(self._temp_dir)
        self._worker = threading.Thread(
            target=self._run_writer, name="dlss-sequence-writer", daemon=True,
        )
        try:
            self._worker.start()
        except BaseException:
            self._cleanup_temp()
            raise

    def _check_cancel(self) -> None:
        if self._cancel is not None and self._cancel.is_set():
            from dlss5tool.frame_generation import Cancelled
            raise Cancelled("导出已取消")

    def _common_icc_profile(self, files) -> bytes | None:
        if not files:
            return None
        self._check_cancel()
        profile = read_icc_profile(files[0])
        if profile is None:
            return None
        for path in files[1:]:
            self._check_cancel()
            if read_icc_profile(path) != profile:
                return None
        return profile

    def _get_error(self) -> BaseException | None:
        with self._error_lock:
            return self._error

    def _set_error(self, error: BaseException) -> None:
        with self._error_lock:
            if self._error is None:
                self._error = error

    def _run_writer(self) -> None:
        try:
            while True:
                item = self._queue.get()
                if item is None:
                    return
                if self._stop_event.is_set():
                    continue
                target_path, image, source_path = item
                icc_profile = self._icc_profile if source_path is None else read_icc_profile(source_path)
                _check_staging_dir(self._temp_dir, self._temp_identity)
                _encode_png(
                    target_path,
                    image,
                    icc_profile=icc_profile,
                    color_chunk=self._color_chunk,
                    compression=self._compression,
                )
                self._written_frames += 1
        except BaseException as error:
            self._set_error(error)
            self._stop_event.set()

    def _raise_writer_error(self) -> None:
        error = self._get_error()
        if error is not None:
            raise RuntimeError(f"图像序列写入失败：{error}") from error

    def _put(self, item) -> None:
        while True:
            self._raise_writer_error()
            self._check_cancel()
            if self._stop_event.is_set() or not self._worker.is_alive():
                self._raise_writer_error()
                raise RuntimeError("图像序列写入已中止")
            try:
                self._queue.put(item, timeout=0.05)
                return
            except queue.Full:
                continue

    def write(self, frame: np.ndarray) -> None:
        if self._finished or self._aborted:
            raise RuntimeError("不能向已经结束的导出任务写入帧")
        self._raise_writer_error()
        if self.is_hdr:
            if frame.shape != (self.height, self.width, 4) or frame.dtype not in (np.float16, np.float32):
                raise ValueError(
                    f"HDR 帧应为 {self.width}x{self.height} RGBA float16/32，实际为 {frame.shape}/{frame.dtype}"
                )
            rgb = np.asarray(frame[..., :3], dtype=np.float32)
            if self._resize_output:
                rgb = _resize_frame(rgb, self.output_width, self.output_height)
            bgr16 = np.rint(np.clip(rgb[..., ::-1], 0.0, 1.0) * 65535.0).astype(np.uint16)
            prepared = np.ascontiguousarray(bgr16)
        else:
            if frame.ndim != 3 or frame.shape[:2] != (self.height, self.width) or frame.shape[2] not in (3, 4) or frame.dtype != np.uint8:
                raise ValueError(
                    f"帧格式应为 {self.width}x{self.height} BGR/BGRA uint8，实际为 {frame.shape}/{frame.dtype}"
                )
            if self._resize_output:
                prepared = np.ascontiguousarray(_resize_frame(frame, self.output_width, self.output_height))
            else:
                prepared = np.array(frame, copy=True, order="C")
        target = self._temp_dir / self._naming.filename(self._frames)
        source_path = self._icc_source_files[self._frames] if self._frames < len(self._icc_source_files) else None
        self._put((target, prepared, source_path))
        self._frames += 1

    def _join_worker(self, *, drain: bool) -> None:
        if drain:
            self._put(None)
            while self._worker.is_alive():
                self._worker.join(timeout=0.05)
                self._check_cancel()
        else:
            self._stop_event.set()
            while True:
                try:
                    self._queue.get_nowait()
                except queue.Empty:
                    break
            if self._worker.is_alive():
                self._queue.put_nowait(None)
            self._worker.join()

    def finish(self, before_publish=None) -> None:
        if self._finished:
            return
        self._finished = True
        try:
            if self._frames == 0:
                raise RuntimeError("没有可导出的图像帧")
            self._join_worker(drain=True)
            self._raise_writer_error()
            if self._written_frames != self._frames:
                raise RuntimeError(f"图像序列写入帧数不符：{self._written_frames}/{self._frames}")
            if before_publish is not None:
                before_publish()
            _check_staging_dir(self._temp_dir, self._temp_identity)
            destination = Path(self.output_path)
            if os.path.lexists(destination):
                raise FileExistsError(f"输出目录已存在，不覆盖：{destination}")
            self._check_cancel()
            os.rename(self._temp_dir, destination)
            self._published = True
        except BaseException:
            self.abort()
            raise

    def abort(self) -> None:
        if self._aborted or self._published:
            return
        self._aborted = True
        self._finished = True
        self._join_worker(drain=False)
        self._cleanup_temp()

    def _cleanup_temp(self) -> None:
        _safe_remove_temp_dir(self._temp_dir, self._temp_identity)
