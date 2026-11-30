"""Tests for the QV2D/1 compact binary codec and cross-language golden fixtures."""

from __future__ import annotations

import json
import math
import struct
from pathlib import Path

import numpy as np
import pytest

from quviz.lab2d.binary import (
    QV2D_HEADER_SIZE,
    QV2D_MAGIC,
    QV2D_VERSION,
    decode_field_2d,
    encode_field_2d,
)

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def test_qv2d_roundtrip_quantization_and_zero_frame() -> None:
    psi = np.array(
        [
            [[1.0 + 0.0j, 0.0 + 1.0j, -1.0 + 0.0j], [0.0 - 1.0j, 0.5 + 0.5j, 0.0 + 0.0j]],
            [[0.0 + 0.0j, 0.0 + 0.0j, 0.0 + 0.0j], [0.0 + 0.0j, 0.0 + 0.0j, 0.0 + 0.0j]],
        ],
        dtype=np.complex128,
    )
    jx = np.array([[[0.25, -0.5], [1.0, 0.0]], [[0.0, 0.0], [0.0, 0.0]]], dtype=np.float64)
    jy = np.array([[[-0.125, 0.75], [0.0, -0.25]], [[0.0, 0.0], [0.0, 0.0]]], dtype=np.float64)
    raw = encode_field_2d(psi, current_x=jx, current_y=jy)
    assert raw[:4] == QV2D_MAGIC
    assert len(raw) == QV2D_HEADER_SIZE + 2 * (4 + 6 * 2 + 6 + 4 * 2 * 4)

    dec = decode_field_2d(raw)
    assert (dec.frames, dec.nx, dec.ny) == (2, 2, 3)
    assert (dec.current_nx, dec.current_ny) == (2, 2)
    assert dec.density_scales[0] == pytest.approx(1.0, abs=1e-6)
    assert dec.density_scales[1] == 0.0
    assert np.allclose(dec.density[0], np.abs(psi[0]) ** 2, atol=2e-5)
    assert np.all(dec.density[1] == 0.0)
    assert dec.phase_rad[0, 0, 1] == pytest.approx(0.5 * math.pi, abs=0.03)
    assert np.allclose(dec.current_x, jx, atol=1e-6)
    assert np.allclose(dec.current_y, jy, atol=1e-6)

    # Also test without current vectors.
    no_cur = encode_field_2d(psi[:1])
    dec_no_cur = decode_field_2d(no_cur)
    assert (dec_no_cur.current_nx, dec_no_cur.current_ny) == (0, 0)
    assert dec_no_cur.current_x.shape == (1, 0, 0)


def test_qv2d_matches_committed_cross_language_golden_fixture() -> None:
    bin_bytes = (FIXTURES / "qv2d_golden.bin").read_bytes()
    meta = json.loads((FIXTURES / "qv2d_golden.json").read_text(encoding="utf-8"))
    assert len(bin_bytes) == meta["byteLength"]

    dec = decode_field_2d(bin_bytes)
    assert dec.frames == meta["frames"]
    assert dec.nx == meta["nx"]
    assert dec.ny == meta["ny"]
    assert dec.current_nx == meta["currentNx"]
    assert dec.current_ny == meta["currentNy"]
    assert list(dec.density_scales) == pytest.approx(meta["densityScales"])
    assert np.allclose(dec.density[0], meta["frame0Density"], atol=1e-6)
    assert np.allclose(dec.phase_rad[0], meta["frame0PhaseRad"], atol=1e-6)
    assert np.allclose(dec.current_x[0], meta["frame0CurrentX"], atol=1e-6)
    assert np.allclose(dec.current_y[0], meta["frame0CurrentY"], atol=1e-6)


def test_qv2d_rejects_corrupt_headers_lengths_and_nonfinite_inputs() -> None:
    psi = np.ones((1, 2, 2), dtype=np.complex128)
    valid = bytearray(encode_field_2d(psi))

    with pytest.raises(ValueError, match="short"):
        decode_field_2d(b"QV2D")

    bad_magic = bytearray(valid)
    bad_magic[:4] = b"NOPE"
    with pytest.raises(ValueError, match="magic"):
        decode_field_2d(bad_magic)

    bad_ver = bytearray(valid)
    struct.pack_into("<H", bad_ver, 4, QV2D_VERSION + 1)
    with pytest.raises(ValueError, match="version"):
        decode_field_2d(bad_ver)

    bad_flags = bytearray(valid)
    struct.pack_into("<H", bad_flags, 6, 1)
    with pytest.raises(ValueError, match="flags"):
        decode_field_2d(bad_flags)

    bad_reserved = bytearray(valid)
    bad_reserved[20] = 1
    with pytest.raises(ValueError, match="reserved"):
        decode_field_2d(bad_reserved)

    with pytest.raises(ValueError, match="mismatch"):
        decode_field_2d(bytes(valid) + b"\x00")

    bad_scale = bytearray(valid)
    struct.pack_into("<f", bad_scale, QV2D_HEADER_SIZE, float("nan"))
    with pytest.raises(ValueError, match="density scale"):
        decode_field_2d(bad_scale)

    with pytest.raises(ValueError, match="finite"):
        encode_field_2d(np.array([[[complex(float("nan"), 0.0)]]]))

    with pytest.raises(ValueError, match="both be provided"):
        encode_field_2d(psi, current_x=np.zeros((1, 1, 1)))
