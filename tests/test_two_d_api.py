"""HTTP API and scientific contract tests for ``/api/two-d/*``."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from quviz.api.app import create_app
from quviz.lab2d.binary import QV2D_FORMAT_HEADER, QV2D_MEDIA_TYPE, decode_field_2d

client = TestClient(create_app(mount_frontend=False))


def test_two_d_catalog_and_harmonic_oscillator_bases() -> None:
    cat = client.get("/api/two-d/catalog")
    assert cat.status_code == 200
    assert [e["id"] for e in cat.json()] == [
        "harmonic-oscillator",
        "free-packet",
        "double-slit",
        "barrier-scattering",
    ]
    assert client.get("/api/two-d/catalog?bad=1").status_code == 422

    ang = client.get(
        "/api/two-d/stationary?exp=harmonic-oscillator&ratio=1&basis=angular-momentum&grid=48"
    )
    assert ang.status_code == 200, ang.text
    ang_data = ang.json()
    assert len(ang_data["states"]) == 3
    assert ang_data["states"][1]["lz_expectation"] == pytest.approx(-1.0, abs=0.05)
    assert ang_data["states"][2]["lz_expectation"] == pytest.approx(1.0, abs=0.05)

    field = client.get(ang_data["field_request"])
    assert field.status_code == 200
    assert field.headers["content-type"] == QV2D_MEDIA_TYPE
    assert field.headers["x-quviz-format"] == QV2D_FORMAT_HEADER
    assert field.headers["x-quviz-frames"] == "3"
    assert field.headers["x-quviz-grid"] == "48x48"
    dec = decode_field_2d(field.content)
    assert (dec.frames, dec.nx, dec.ny) == (3, 48, 48)

    par = client.get("/api/two-d/stationary?exp=harmonic-oscillator&ratio=1&basis=parity&grid=48")
    assert par.status_code == 200
    p_states = par.json()["states"]
    assert {
        (p_states[1]["parity_x"], p_states[1]["parity_y"]),
        (p_states[2]["parity_x"], p_states[2]["parity_y"]),
    } == {
        (-1, 1),
        (1, -1),
    }


def test_two_d_free_packet_double_slit_and_barrier_scattering() -> None:
    free = client.get("/api/two-d/evolution?exp=free-packet&kx=2&ky=0&grid=96")
    assert free.status_code == 200, free.text
    f_data = free.json()
    assert len(f_data["times_au"]) == 61
    assert f_data["max_balance_error"] < 1e-12
    assert f_data["energy_drift"] is not None and f_data["energy_drift"] < 1e-10
    assert f_data["mean_x_bohr"][-1] > f_data["mean_x_bohr"][0] + 6.0

    # Double-slit with CAP on: interference vs single-slit classical sum + low backflow.
    ds = client.get("/api/two-d/evolution?exp=double-slit&sep=4&k=3.5&cap=on&grid=128")
    assert ds.status_code == 200, ds.text
    ds_data = ds.json()
    assert ds_data["max_balance_error"] < 1e-11
    assert ds_data["backflow_ratio"] < 1e-2
    assert ds_data["absorbed_series"][-1] > 0.3
    screen = ds_data["screen"]
    assert screen is not None
    assert screen["single_slit_sum_flux"] is not None
    assert screen["interference_contrast"] is not None and screen["interference_contrast"] > 0.35
    assert screen["visibility"] is not None and screen["visibility"] > 0.75

    # Paired QV2D/1 field decodes cleanly.
    ds_field = client.get(ds_data["field_request"])
    assert ds_field.status_code == 200
    dec = decode_field_2d(ds_field.content)
    assert (dec.frames, dec.nx, dec.ny) == (61, 128, 128)
    assert (dec.current_nx, dec.current_ny) == (16, 16)

    # Double-slit with CAP off emits explicit cap_disabled warning.
    ds_off = client.get("/api/two-d/evolution?exp=double-slit&sep=4&k=3.5&cap=off&grid=128")
    assert ds_off.status_code == 200
    assert any(w["id"] == "cap_disabled" for w in ds_off.json()["warnings"])

    # Barrier scattering with CAP.
    bar = client.get("/api/two-d/evolution?exp=barrier-scattering&height=4&radius=2&k=3&grid=96")
    assert bar.status_code == 200
    b_data = bar.json()
    assert b_data["max_balance_error"] < 1e-11
    assert b_data["overlay"]["kind"] == "disk-barrier"


def test_two_d_validation_and_kind_mismatch_return_422() -> None:
    for url in (
        "/api/two-d/stationary",
        "/api/two-d/stationary?exp=free-packet",
        "/api/two-d/evolution?exp=harmonic-oscillator",
        "/api/two-d/field?exp=unknown",
        "/api/two-d/stationary?exp=harmonic-oscillator&bad=1",
        "/api/two-d/stationary?exp=harmonic-oscillator&ratio=1&ratio=1.4",
        "/api/two-d/stationary?exp=harmonic-oscillator&basis=invalid",
        "/api/two-d/evolution?exp=double-slit&grid=999",
    ):
        resp = client.get(url)
        assert resp.status_code == 422, url
