"""HTTP API and scientific contract tests for ``/api/radial/*``."""

from __future__ import annotations

import itertools

import pytest
from fastapi.testclient import TestClient

from quviz.api.app import create_app

client = TestClient(create_app(mount_frontend=False))


def test_radial_catalog_lists_three_experiments() -> None:
    resp = client.get("/api/radial/catalog")
    assert resp.status_code == 200
    items = resp.json()
    assert [item["id"] for item in items] == ["coulomb", "yukawa", "spherical-well"]

    bad = client.get("/api/radial/catalog?foo=1")
    assert bad.status_code == 422


def test_radial_coulomb_matches_hydrogenic_and_kato_cusp() -> None:
    resp = client.get("/api/radial/stationary?exp=coulomb&z=1&ell=0&rmax=60&points=400")
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["mapping"] == "exponential"
    assert data["bound_count"] == 4
    assert data["observed_order"] == pytest.approx(2.0, abs=0.08)
    lvl0 = data["levels"][0]
    assert lvl0["label"] == "1s"
    assert lvl0["energy_hartree"] == pytest.approx(-0.5, abs=1e-4)
    assert lvl0["energy_error_hartree"] < 1e-4
    assert lvl0["node_count"] == 0
    assert lvl0["kato_cusp_ratio"] == pytest.approx(-1.0, abs=2e-3)
    assert lvl0["mean_r_bohr"] == pytest.approx(1.5, abs=2e-3)


def test_radial_yukawa_lifts_degeneracy_and_spherical_well_shallow_warning() -> None:
    r_s = client.get("/api/radial/stationary?exp=yukawa&z=1&mu=0.05&ell=0&rmax=60&points=400")
    r_p = client.get("/api/radial/stationary?exp=yukawa&z=1&mu=0.05&ell=1&rmax=60&points=400")
    assert r_s.status_code == 200 and r_p.status_code == 200
    e_2s = r_s.json()["levels"][1]["energy_hartree"]
    e_2p = r_p.json()["levels"][0]["energy_hartree"]
    assert e_2s < e_2p < 0.0

    # Shallow spherical well: V0 * a^2 = 0.2 * 4 = 0.8 < pi^2/8 ≈ 1.2337 -> no bound states!
    shallow = client.get(
        "/api/radial/stationary?exp=spherical-well&depth=0.2&radius=2&ell=0&rmax=20&points=400"
    )
    assert shallow.status_code == 200
    s_data = shallow.json()
    assert s_data["bound_count"] == 0
    assert any(w["id"] == "no_bound_state" for w in s_data["warnings"])

    deep = client.get(
        "/api/radial/stationary?exp=spherical-well&depth=2&radius=2&ell=0&rmax=20&points=400"
    )
    assert deep.status_code == 200
    d_data = deep.json()
    assert d_data["bound_count"] >= 1
    assert d_data["levels"][0]["reference_kind"] == "超越方程的根"
    assert d_data["levels"][0]["energy_error_hartree"] < 2e-3


def test_radial_validation_errors_return_422() -> None:
    for url in (
        "/api/radial/stationary",
        "/api/radial/stationary?exp=unknown",
        "/api/radial/stationary?exp=coulomb&foo=1",
        "/api/radial/stationary?exp=coulomb&z=1&z=2",
        "/api/radial/stationary?exp=coulomb&mu=0.05",
        "/api/radial/stationary?exp=coulomb&z=99",
        "/api/radial/stationary?exp=coulomb&z=abc",
    ):
        resp = client.get(url)
        assert resp.status_code == 422, url


def test_all_radial_static_combinations_succeed() -> None:
    catalog = client.get("/api/radial/catalog").json()
    count = 0
    for exp in catalog:
        param_names = [p["id"] for p in exp["parameters"]]
        value_lists = [p["static_values"] for p in exp["parameters"]]
        for combo in itertools.product(*value_lists):
            params = {"exp": exp["id"]}
            for name, val in zip(param_names, combo, strict=True):
                params[name] = (
                    str(int(val)) if isinstance(val, float) and val.is_integer() else str(val)
                )
            resp = client.get("/api/radial/stationary", params=params)
            assert resp.status_code == 200, (exp["id"], params, resp.text)
            count += 1
    assert count == 16
