"""``quviz.lab1d.builders``: evolution payloads -- frames, diagnostics, references, verdicts.

Every expected value below was measured from the builders at the catalogue
settings (plan Task B4). Payloads come from the session-scoped
``one_d_payload`` fixture, so the 27 evolution payloads are built once per
session and shared with the route and fixture tests.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping
from typing import Any

import pytest

from quviz.lab1d.builders import build_evolution, evolution_workload
from quviz.lab1d.catalog import EXPERIMENTS, static_combinations
from quviz.lab1d.models import Metric, OneDEvolutionPayload, Series

Payload = Callable[[str, Mapping[str, float | str]], Any]

EVOLUTION_COMBINATIONS = [
    (entry.id, values)
    for entry in EXPERIMENTS
    if entry.kind == "evolution"
    for values in static_combinations(entry)
]


def run_metric(payload: OneDEvolutionPayload, metric_id: str) -> Metric:
    return next(entry for entry in payload.metrics if entry.id == metric_id)


def series(payload: OneDEvolutionPayload, series_id: str) -> Series:
    return next(entry for entry in payload.series if entry.id == series_id)


@pytest.mark.parametrize(
    ("experiment_id", "values", "expected"),
    [
        ("free-packet", {"k": 2.0, "dx": 0.1}, ("crank-nicolson", 799, 2_400)),
        ("barrier", {"height": 1.0, "energy": 0.5, "width": 1.0}, ("crank-nicolson", 3_599, 2_760)),
        (
            "barrier",
            {"height": 1.0, "energy": 0.25, "width": 1.0},
            ("crank-nicolson", 3_599, 3_960),
        ),
        ("double-well-tunnelling", {"sep": 1.0}, ("crank-nicolson", 3_199, 4_080)),
        ("well-superposition", {"states": "1-2"}, ("crank-nicolson", 255, 3_600)),
        ("ring-packet", {"k": 4.0}, ("split-operator", 400, 240)),
        (
            "coherent-state",
            {"x0": 3.0, "scheme": "split-operator", "substeps": 20.0},
            ("split-operator", 256, 2_400),
        ),
    ],
)
def test_evolution_workload_counts_grid_points_and_steps_without_propagating(
    experiment_id: str, values: dict[str, float | str], expected: tuple[str, int, int]
) -> None:
    work = evolution_workload(experiment_id, values)
    assert (work.scheme, work.points, work.steps) == expected


def test_a_stationary_experiment_is_not_an_evolution() -> None:
    with pytest.raises(ValueError, match="是定态实验"):
        evolution_workload("ring", {"basis": "real"})


@pytest.mark.parametrize(("experiment_id", "values"), EVOLUTION_COMBINATIONS)
def test_every_static_evolution_payload_keeps_the_frame_contract(
    one_d_payload: Payload, experiment_id: str, values: dict[str, float | str]
) -> None:
    payload = one_d_payload(experiment_id, values)
    meta = payload.metadata
    points = len(payload.x_bohr)
    assert points <= 1024
    assert len(payload.times_au) == 121 and payload.times_au[0] == 0.0
    assert payload.times_au[-1] == pytest.approx(meta.duration_au, abs=1e-6)
    for frame in (1, 60, 120):
        assert payload.times_au[frame] == round(frame * meta.duration_au / 120, 6)
    assert meta.steps == 120 * meta.substeps_per_frame
    assert meta.duration_au == pytest.approx(meta.steps * meta.dt_au, rel=1e-12)
    assert all(len(row) == points for row in (*payload.psi_real, *payload.psi_imag))
    stride = meta.display_stride
    assert payload.x_bohr[1] - payload.x_bohr[0] == pytest.approx(stride * meta.dx_bohr, abs=2e-6)
    if meta.boundary == "dirichlet":
        assert (payload.x_bohr[0], payload.x_bohr[-1]) == (meta.x_min_bohr, meta.x_max_bohr)
        assert all(row[0] == 0.0 == row[-1] for row in payload.psi_real)
    else:
        assert payload.x_bohr[0] == meta.x_min_bohr and payload.x_bohr[-1] < meta.x_max_bohr
    computational = meta.walls.left == "computational"
    ids = [entry.id for entry in payload.series]
    assert ids[:5] == ["norm_error", "energy_drift", "continuity_residual", "mean_x", "sigma_x"]
    extra_series = ["edge_probability"] if computational else []
    if experiment_id == "barrier":
        extra_series += ["p_left", "p_barrier", "p_right", "flux_right"]
    elif experiment_id == "double-well-tunnelling":
        extra_series += ["p_left", "p_right"]
    assert ids[5:] == extra_series
    assert [entry.scale for entry in payload.series[:5]] == ["log"] * 3 + ["linear"] * 2
    assert series(payload, "norm_error").threshold == 1e-10
    assert all(len(entry.values) == 121 for entry in payload.series)
    common_metrics = {"norm_error_max", "energy_drift_max", "continuity_residual_max"}
    if computational:
        common_metrics.add("edge_probability_max")
    observable_metrics = {
        "well-superposition": {"mean_x_amplitude"},
        "free-packet": {"group_velocity"},
        "ring-packet": set(),
        "coherent-state": {"mean_x_max_deviation", "energy_change_max"},
        "barrier": {
            "p_right_final",
            "transmission_mean",
            "transmission_plane_wave",
            "flux_identity",
        },
        "double-well-tunnelling": {"p_right_final", "p_right_max", "tunnelling_period"},
    }[experiment_id]
    if experiment_id == "well-superposition" and values["states"] != "1":
        observable_metrics.add("beat_period")
    if experiment_id not in {"barrier", "double-well-tunnelling"}:
        observable_metrics.update(("mean_x_final", "density_error_max"))
        assert all(
            series(payload, key).reference_values is not None for key in ("mean_x", "sigma_x")
        )
    assert {metric.id for metric in payload.metrics} == common_metrics | observable_metrics
    assert all(metric.scope == "run" for metric in payload.metrics)
    trust_ids = [row.id for row in payload.trust]
    expected_trust = ["norm", "energy", "continuity"]
    if computational:
        expected_trust.append("edge")
    expected_trust.append("resolution")
    if meta.scheme == "crank-nicolson":
        expected_trust.append("time_step")
    assert meta.e_ref_hartree == meta.energy0_hartree
    assert trust_ids == expected_trust
    checked = ("norm", "energy", "continuity") if meta.scheme == "crank-nicolson" else ("norm",)
    assert all(row.state == "ok" for row in payload.trust if row.id in checked)
    assert run_metric(payload, "norm_error_max").value <= 1e-10
    if meta.scheme == "crank-nicolson":
        assert run_metric(payload, "energy_drift_max").value <= 1e-10
        assert run_metric(payload, "continuity_residual_max").value <= 1e-10
    if payload.first_edge_frame is not None:
        edge = series(payload, "edge_probability").values
        assert edge[payload.first_edge_frame] > 1e-6
        assert all(value <= 1e-6 for value in edge[: payload.first_edge_frame])
    has_reference = "ref" in {entry.id: entry.overlays for entry in EXPERIMENTS}[experiment_id]
    assert (payload.reference_density is not None) is has_reference
    drawn = max(
        re * re + im * im
        for row_re, row_im in zip(payload.psi_real, payload.psi_imag, strict=True)
        for re, im in zip(row_re, row_im, strict=True)
    )
    assert payload.density_max >= drawn


def test_the_free_packet_lags_where_the_grid_disperses_and_meets_the_wall_at_k_4(
    one_d_payload: Payload,
) -> None:
    finals = [
        run_metric(one_d_payload("free-packet", {"k": 2.0, "dx": dx}), "mean_x_final")
        for dx in (0.2, 0.1, 0.05)
    ]
    assert [round(entry.value, 4) for entry in finals] == [13.3359, 13.8328, 13.9581]
    assert all(entry.reference == 14.0 and entry.reference_kind == "解析解" for entry in finals)
    velocities = [
        run_metric(one_d_payload("free-packet", {"k": 4.0, "dx": dx}), "group_velocity").value
        for dx in (0.2, 0.1, 0.05)
    ]
    assert [round(value, 3) for value in velocities] == [3.587, 3.894, 3.973]
    frames = [
        one_d_payload("free-packet", {"k": 4.0, "dx": dx}).first_edge_frame
        for dx in (0.2, 0.1, 0.05)
    ]
    assert frames == [95, 85, 82]
    for dx in (0.2, 0.1, 0.05):
        calm = one_d_payload("free-packet", {"k": 2.0, "dx": dx})
        assert calm.first_edge_frame is None
        assert run_metric(calm, "edge_probability_max").value <= 3.93e-10


def test_the_well_superposition_beats_with_the_discrete_dipole_amplitude(
    one_d_payload: Payload,
) -> None:
    beating = one_d_payload("well-superposition", {"states": "1-2"})
    amplitude = run_metric(beating, "mean_x_amplitude")
    assert round(amplitude.value, 6) == 0.360252
    assert round(amplitude.reference, 6) == 0.360253
    assert amplitude.reference == pytest.approx(32 / (9 * math.pi**2), rel=1e-5)
    assert abs(amplitude.value - amplitude.reference) <= 1e-5
    assert series(beating, "mean_x").values[0] < 0
    assert round(run_metric(beating, "beat_period").value, 3) == 1.698
    for states in ("1", "1-2", "1-3"):
        still = one_d_payload("well-superposition", {"states": states})
        assert run_metric(still, "continuity_residual_max").value <= 1e-11
    assert "beat_period" not in {
        entry.id for entry in one_d_payload("well-superposition", {"states": "1"}).metrics
    }


def test_the_ring_packet_is_exact_and_crosses_the_seam(one_d_payload: Payload) -> None:
    slow = one_d_payload("ring-packet", {"k": 2.0})
    fast = one_d_payload("ring-packet", {"k": 4.0})
    assert run_metric(slow, "mean_x_final").value == pytest.approx(14.0, abs=1e-9)
    assert run_metric(fast, "mean_x_final").value == pytest.approx(38.0, abs=1e-9)
    assert run_metric(fast, "mean_x_final").reference_kind == "周期化解析解"
    for payload in (slow, fast):
        assert run_metric(payload, "density_error_max").value <= 1e-9
        assert series(payload, "sigma_x").values[-1] == pytest.approx(math.sqrt(13.0), rel=1e-9)
        assert payload.first_edge_frame is None and payload.warnings == []


def test_the_coherent_state_separates_the_two_schemes(one_d_payload: Payload) -> None:
    def coherent(scheme: str, substeps: float) -> OneDEvolutionPayload:
        values = {"x0": 3.0, "scheme": scheme, "substeps": substeps}
        payload: OneDEvolutionPayload = one_d_payload("coherent-state", values)
        return payload

    cn_one, cn_ten = coherent("crank-nicolson", 1.0), coherent("crank-nicolson", 10.0)
    assert round(run_metric(cn_one, "mean_x_max_deviation").value, 4) == 0.4151
    assert round(run_metric(cn_one, "mean_x_final").value, 4) == 2.8883
    assert round(run_metric(cn_ten, "mean_x_max_deviation").value, 4) == 0.0067
    split_one, split_ten = coherent("split-operator", 1.0), coherent("split-operator", 10.0)
    assert round(run_metric(split_one, "energy_change_max").value, 5) == 0.01234
    assert round(run_metric(split_one, "energy_drift_max").value, 5) == 0.00247
    assert round(run_metric(split_one, "mean_x_max_deviation").value, 4) == 0.0151
    assert round(run_metric(split_ten, "energy_change_max").value, 7) == 0.0001234
    assert round(run_metric(split_ten, "mean_x_max_deviation").value, 5) == 0.00015
    ratio = (
        run_metric(split_one, "energy_change_max").value
        / run_metric(split_ten, "energy_change_max").value
    )
    assert 95.0 <= ratio <= 105.0
    assert [row.state for row in split_one.trust if row.id == "energy"] == ["warn"]
    assert [row.state for row in cn_one.trust if row.id == "time_step"] == ["warn"]
    assert cn_one.metadata.e_ref_hartree == pytest.approx(5.0, abs=1e-5)


@pytest.mark.parametrize(
    ("energy", "width", "measured", "averaged", "plane"),
    [
        (0.5, 1.0, 0.41974, 0.41976, 0.41997),
        (0.5, 2.0, 0.07597, 0.07597, 0.07065),
        (1.0, 1.0, 0.66459, 0.66447, 0.66667),
        (2.0, 1.0, 0.88938, 0.88923, 0.8913),
    ],
)
def test_barrier_transmission_is_the_momentum_average_not_the_plane_wave_value(
    one_d_payload: Payload,
    energy: float,
    width: float,
    measured: float,
    averaged: float,
    plane: float,
) -> None:
    payload = one_d_payload("barrier", {"height": 1.0, "energy": energy, "width": width})
    assert round(run_metric(payload, "p_right_final").value, 5) == measured
    assert round(run_metric(payload, "transmission_mean").value, 5) == averaged
    assert round(run_metric(payload, "transmission_plane_wave").value, 5) == plane


@pytest.mark.parametrize("energy", [0.5, 1.0, 2.0])
@pytest.mark.parametrize("width", [0.5, 1.0, 2.0])
def test_every_barrier_run_matches_its_momentum_average_and_the_flux_identity(
    one_d_payload: Payload, energy: float, width: float
) -> None:
    payload = one_d_payload("barrier", {"height": 1.0, "energy": energy, "width": width})
    measured = run_metric(payload, "p_right_final")
    averaged = run_metric(payload, "transmission_mean")
    plane = run_metric(payload, "transmission_plane_wave")
    assert measured.reference_kind == "动量平均透射率"
    assert (measured.reference, averaged.reference) == (averaged.value, plane.value)
    assert averaged.reference_kind == "解析解" and plane.reference is None
    assert abs(measured.value - measured.reference) <= 2e-4
    assert run_metric(payload, "flux_identity").value <= 1e-11
    right, flux = series(payload, "p_right").values, series(payload, "flux_right").values
    assert max(abs(r - right[0] - f) for r, f in zip(right, flux, strict=True)) <= 1e-11


def test_double_well_tunnelling_follows_the_two_level_formula(one_d_payload: Payload) -> None:
    near = one_d_payload("double-well-tunnelling", {"sep": 0.5})
    right = series(near, "p_right")
    assert right.reference_kind == "两能级公式"
    assert round(right.values[0], 5) == 0.00678
    assert round(max(right.values), 5) == 0.99316
    assert round(right.values[-1], 5) == 0.16757
    assert (
        max(abs(a - b) for a, b in zip(right.values, right.reference_values or [], strict=True))
        <= 2e-6
    )
    assert round(run_metric(near, "tunnelling_period").value, 3) == 18.759
    far = one_d_payload("double-well-tunnelling", {"sep": 1.5})
    assert round(series(far, "p_right").values[-1], 4) == 0.0175


def test_an_evolution_build_is_byte_identical_when_repeated() -> None:
    values = {"k": 2.0}
    assert build_evolution("ring-packet", values).model_dump_json() == (
        build_evolution("ring-packet", values).model_dump_json()
    )


def test_zero_height_and_touching_wells_export_only_actual_potential_jumps(
    one_d_payload: Payload,
) -> None:
    barrier = one_d_payload("barrier", {"energy": 4.0, "width": 0.1, "height": 0.0})
    assert barrier.potential_knots is None
    assert run_metric(barrier, "transmission_plane_wave").value == 1.0
    joined = one_d_payload("double-well-tunnelling", {"sep": 0.0})
    assert joined.potential_knots.x_bohr == [-1.0, -1.0, 1.0, 1.0]
    assert joined.potential_knots.v_hartree == [0.0, -10.0, -10.0, 0.0]


def test_periodic_moments_follow_the_centroid_through_the_seam(one_d_payload: Payload) -> None:
    wrapped = one_d_payload("ring-packet", {"k": -6.0})
    centroid = series(wrapped, "mean_x")
    assert centroid.reference_values[50] == -40.0
    assert centroid.reference_values[-1] == -2.0
    assert centroid.values == pytest.approx(centroid.reference_values, abs=1e-9)
    assert series(wrapped, "sigma_x").values[-1] == pytest.approx(math.sqrt(13.0), rel=1e-9)
