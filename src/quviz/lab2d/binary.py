"""Compact little-endian binary wire format ``QV2D/1`` for 2D density, phase, and current fields."""

from __future__ import annotations

import math
import struct
from dataclasses import dataclass
from typing import Final

import numpy as np
from numpy.typing import ArrayLike

from quviz.solvers.grid import ComplexArray, FloatArray

QV2D_MAGIC: Final = b"QV2D"
QV2D_VERSION: Final = 1
QV2D_MEDIA_TYPE: Final = "application/vnd.quviz.field-2d"
QV2D_FORMAT_HEADER: Final = "QV2D/1"
QV2D_HEADER_SIZE: Final = 32
_HEADER: Final = struct.Struct("<4sHHHHHHH14s")
_ZERO_RESERVED: Final = b"\x00" * 14
_U16_MAX: Final = 65535.0
_U8_MAX: Final = 255.0


@dataclass(frozen=True, slots=True, eq=False)
class DecodedField2D:
    """Decoded frames from a ``QV2D/1`` binary payload."""

    frames: int
    nx: int
    ny: int
    current_nx: int
    current_ny: int
    density_scales: FloatArray
    density: FloatArray  # shape (frames, nx, ny), float32 reconstructed
    phase_rad: FloatArray  # shape (frames, nx, ny), float32 in [-pi, pi]
    current_x: FloatArray  # shape (frames, current_nx, current_ny), float32
    current_y: FloatArray  # shape (frames, current_nx, current_ny), float32


def _frame_byte_size(nx: int, ny: int, current_nx: int, current_ny: int) -> int:
    return 4 + (nx * ny * 2) + (nx * ny) + (current_nx * current_ny * 2 * 4)


def encode_field_2d(
    psi_frames: ArrayLike,
    *,
    current_x: ArrayLike | None = None,
    current_y: ArrayLike | None = None,
) -> bytes:
    """Encode complex 2D wavefunction frames and optional coarse current vectors into ``QV2D/1``."""

    psi: ComplexArray = np.asarray(psi_frames, dtype=np.complex128)
    if psi.ndim != 3:
        raise ValueError(f"psi_frames must have shape (frames, nx, ny), got {psi.shape}")
    if not np.all(np.isfinite(psi)):
        raise ValueError("psi_frames must be finite")
    frames, nx, ny = (int(dim) for dim in psi.shape)
    if frames < 1 or nx < 1 or ny < 1:
        raise ValueError("frames, nx, and ny must be positive")
    if max(frames, nx, ny) > 65535:
        raise ValueError("frames, nx, and ny must fit in uint16")

    if (current_x is None) != (current_y is None):
        raise ValueError("current_x and current_y must both be provided or both be None")
    if current_x is None or current_y is None:
        current_nx, current_ny = 0, 0
        jx_arr = np.zeros((frames, 0, 0), dtype="<f4")
        jy_arr = np.zeros((frames, 0, 0), dtype="<f4")
    else:
        jx_f64 = np.asarray(current_x, dtype=np.float64)
        jy_f64 = np.asarray(current_y, dtype=np.float64)
        if jx_f64.ndim != 3 or jy_f64.shape != jx_f64.shape or jx_f64.shape[0] != frames:
            raise ValueError("current_x and current_y must share shape (frames, cnx, cny)")
        if not np.all(np.isfinite(jx_f64)) or not np.all(np.isfinite(jy_f64)):
            raise ValueError("current_x and current_y must be finite")
        current_nx, current_ny = int(jx_f64.shape[1]), int(jx_f64.shape[2])
        if max(current_nx, current_ny) > 65535:
            raise ValueError("current_nx and current_ny must fit in uint16")
        jx_arr = jx_f64.astype("<f4")
        jy_arr = jy_f64.astype("<f4")

    header = _HEADER.pack(
        QV2D_MAGIC,
        QV2D_VERSION,
        0,
        frames,
        nx,
        ny,
        current_nx,
        current_ny,
        _ZERO_RESERVED,
    )
    chunks: list[bytes] = [header]
    for frame_idx in range(frames):
        field = psi[frame_idx]
        rho = np.real(field) ** 2 + np.imag(field) ** 2
        peak = float(np.max(rho))
        scale_f32 = np.float32(peak)
        if not math.isfinite(float(scale_f32)):
            raise ValueError(f"frame {frame_idx} density scale overflows float32")
        if float(scale_f32) > 0.0:
            scaled = np.clip(rho / float(scale_f32), 0.0, 1.0)
            density_u16 = np.rint(scaled * _U16_MAX).astype("<u2")
        else:
            density_u16 = np.zeros((nx, ny), dtype="<u2")
        # Map [-pi, pi] -> [0, 255]; zero-density pixels store 0 deterministically.
        angle = np.angle(field)
        phase_norm = np.clip((angle + math.pi) / (2.0 * math.pi), 0.0, 1.0)
        phase_u8 = np.where(rho > 0.0, np.rint(phase_norm * _U8_MAX), 0.0).astype(np.uint8)

        chunks.append(struct.pack("<f", float(scale_f32)))
        chunks.append(density_u16.tobytes(order="C"))
        chunks.append(phase_u8.tobytes(order="C"))
        if current_nx > 0 and current_ny > 0:
            interleaved = np.empty((current_nx, current_ny, 2), dtype="<f4")
            interleaved[:, :, 0] = jx_arr[frame_idx]
            interleaved[:, :, 1] = jy_arr[frame_idx]
            chunks.append(interleaved.tobytes(order="C"))
    return b"".join(chunks)


def decode_field_2d(payload: bytes | bytearray | memoryview) -> DecodedField2D:
    """Decode and strictly validate a ``QV2D/1`` binary payload."""

    view = memoryview(payload)
    if len(view) < QV2D_HEADER_SIZE:
        raise ValueError(f"QV2D payload too short: {len(view)} bytes (need >= {QV2D_HEADER_SIZE})")
    magic, version, flags, frames, nx, ny, cnx, cny, reserved = _HEADER.unpack_from(view, 0)
    if magic != QV2D_MAGIC:
        raise ValueError(f"invalid QV2D magic: {magic!r}")
    if version != QV2D_VERSION:
        raise ValueError(f"unsupported QV2D version: {version}")
    if flags != 0:
        raise ValueError(f"unsupported non-zero QV2D flags: {flags}")
    if reserved != _ZERO_RESERVED:
        raise ValueError("non-zero reserved bytes in QV2D header")
    if frames < 1 or nx < 1 or ny < 1:
        raise ValueError("QV2D frames, nx, and ny must be positive")
    if (cnx == 0) != (cny == 0):
        raise ValueError("QV2D current_nx and current_ny must either both be 0 or both positive")

    frame_bytes = _frame_byte_size(nx, ny, cnx, cny)
    expected = QV2D_HEADER_SIZE + frames * frame_bytes
    if len(view) != expected:
        raise ValueError(f"QV2D byte length mismatch: got {len(view)}, expected {expected}")

    scales = np.empty(frames, dtype=np.float64)
    density = np.empty((frames, nx, ny), dtype=np.float64)
    phase_rad = np.empty((frames, nx, ny), dtype=np.float64)
    cur_x = np.empty((frames, cnx, cny), dtype=np.float64)
    cur_y = np.empty((frames, cnx, cny), dtype=np.float64)

    offset = QV2D_HEADER_SIZE
    n_cells = nx * ny
    for frame_idx in range(frames):
        (scale,) = struct.unpack_from("<f", view, offset)
        offset += 4
        if not math.isfinite(scale) or scale < 0.0:
            raise ValueError(f"invalid density scale at frame {frame_idx}: {scale}")
        scales[frame_idx] = scale

        rho_u16 = np.frombuffer(view[offset : offset + 2 * n_cells], dtype="<u2").reshape((nx, ny))
        offset += 2 * n_cells
        density[frame_idx] = (rho_u16.astype(np.float64) / _U16_MAX) * scale

        ph_u8 = np.frombuffer(view[offset : offset + n_cells], dtype=np.uint8).reshape((nx, ny))
        offset += n_cells
        phase_rad[frame_idx] = (ph_u8.astype(np.float64) / _U8_MAX) * (2.0 * math.pi) - math.pi

        if cnx > 0 and cny > 0:
            c_bytes = cnx * cny * 2 * 4
            cur = np.frombuffer(view[offset : offset + c_bytes], dtype="<f4").reshape((cnx, cny, 2))
            offset += c_bytes
            if not np.all(np.isfinite(cur)):
                raise ValueError(f"non-finite current vector at frame {frame_idx}")
            cur_x[frame_idx] = cur[:, :, 0]
            cur_y[frame_idx] = cur[:, :, 1]

    return DecodedField2D(
        frames=frames,
        nx=nx,
        ny=ny,
        current_nx=cnx,
        current_ny=cny,
        density_scales=scales,
        density=density,
        phase_rad=phase_rad,
        current_x=cur_x,
        current_y=cur_y,
    )
