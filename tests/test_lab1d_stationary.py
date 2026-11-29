"""``quviz.lab1d.builders``: the stationary payloads carry the numbers spec section 6 quotes.

Every expected value below was measured from the builders at the catalogue
settings (plan Task B3). Payloads come from the session-scoped
``one_d_payload`` fixture in ``tests/conftest.py``, so each static combination
is built at most once per test session however many modules read it.
"""

from __future__ import annotations

import json
import math
from collections.abc import Callable, Mapping
from typing import Any

import pytest

from quviz.lab1d.builders import build_stationary, catalog_models, stationary_workload
from quviz.lab1d.catalog import EXPERIMENTS
from quviz.lab1d.models import LevelResult, Metric, OneDStationaryPayload

Payload = Callable[[str, Mapping[str, float | str]], Any]


def metric(level: LevelResult, metric_id: str) -> Metric:
    return next(entry for entry in level.metrics if entry.id == metric_id)


def run_metric(payload: OneDStationaryPayload, metric_id: str) -> Metric:
    return next(entry for entry in payload.metrics if entry.id == metric_id)


def trust(payload: OneDStationaryPayload, metric_id: str) -> Metric:
    return next(entry for entry in payload.trust if entry.id == metric_id)


def test_the_catalogue_models_mirror_the_python_catalogue() -> None:
    models = catalog_models()
    assert [model.id for model in models] == [entry.id for entry in EXPERIMENTS]
    finite = models[2]
    assert [parameter.id for parameter in finite.parameters] == ["depth", "halfwidth", "box", "dx"]
    assert finite.parameters[2].live_max == 47.0
    assert finite.parameters[3].live_choices == [0.025, 0.01, 0.005]
    assert finite.headline_metric_ids["convergence"] == [
        "observed_order",
        "point_order",
        "grid_estimate",
    ]
    assert models[4].parameters[0].static_values == ["complex", "real"]


@pytest.mark.parametrize(
    ("experiment_id", "values", "points"),
    [
        ("infinite-well", {"width": 2.0, "dx": 0.25}, 60),
        ("harmonic-oscillator", {"omega": 1.0, "box": 10.0, "dx": 0.02}, 13_994),
        ("finite-well", {"depth": 10.0, "halfwidth": 1.0, "box": 32.0, "dx": 0.005}, 268_791),
        ("double-well", {"depth": 10.0, "sep": 1.0}, 44_794),
        ("ring", {"basis": "complex"}, 64),
    ],
)
def test_stationary_workload_sums_the_interior_points_of_every_solve(
    experiment_id: str, values: dict[str, float | str], points: int
) -> None:
    assert stationary_workload(experiment_id, values) == points


@pytest.mark.parametrize(
    ("experiment_id", "values", "message"),
    [
        (
            "finite-well",
            {"depth": 10.0, "halfwidth": 1.0025, "box": 8.0, "dx": 0.005},
            "跳变不在格点上",
        ),
        ("infinite-well", {"width": 2.0, "dx": 0.3}, "网格间距不能整除"),
        ("harmonic-oscillator", {"omega": 1.0, "box": 2.0, "dx": 0.4}, "少于要导出的 12 个能级"),
        ("barrier", {"height": 1.0, "energy": 0.5, "width": 1.0}, "是演化实验"),
    ],
)
def test_the_preflight_refuses_an_impossible_grid_before_any_solve(
    experiment_id: str, values: dict[str, float | str], message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        stationary_workload(experiment_id, values)


def test_the_infinite_well_is_measured_against_the_continuum_and_the_discrete_spectrum(
    one_d_payload: Payload,
) -> None:
    coarse = one_d_payload("infinite-well", {"width": 2.0, "dx": 0.25})
    assert len(coarse.levels) == 7
    assert [round(level.energy_hartree, 6) for level in coarse.levels][3::3] == [16.0, 30.782073]
    references = [metric(level, "energy").reference for level in coarse.levels]
    assert round(references[3], 6) == 19.739209
    assert round(references[6], 6) == 60.451327
    assert all(level.energy_hartree <= 32.0 for level in coarse.levels)
    assert coarse.potential_knots is None
    assert run_metric(coarse, "spectrum_ceiling").value == 32.0
    assert trust(coarse, "discrete_spectrum").value <= 1e-12
    assert [level.nodes for level in coarse.levels] == list(range(7))
    assert coarse.x_bohr[0] == -1.0 and coarse.x_bohr[-1] == 1.0
    assert all(level.psi_real[0] == 0.0 == level.psi_real[-1] for level in coarse.levels)
    relative = []
    for dx in (0.25, 0.125, 0.0625, 0.03125, 0.015625):
        ground = one_d_payload("infinite-well", {"width": 2.0, "dx": dx}).levels[0]
        energy = metric(ground, "energy")
        assert energy.reference_kind == "解析解"
        relative.append(energy.error / energy.reference)
    assert relative[0] == pytest.approx(-1.2785e-2, rel=1e-4)
    assert relative[-1] == pytest.approx(-5.0198e-5, rel=1e-4)
    assert all(value < 0 for value in relative)


def test_the_harmonic_budget_adds_up_and_the_fine_ladder_converges_at_second_order(
    one_d_payload: Payload,
) -> None:
    budget = one_d_payload("harmonic-oscillator", {"omega": 1.0, "box": 3.0, "dx": 0.4})
    n3 = budget.levels[3]
    assert metric(n3, "actual_error").value == pytest.approx(-1.2302e-3, rel=1e-4)
    assert metric(n3, "grid_estimate").value == pytest.approx(-0.16631, rel=1e-4)
    assert metric(n3, "box_estimate").value == pytest.approx(0.16379, rel=1e-4)
    for n, level in enumerate(budget.levels[:8]):
        gap = abs(
            metric(level, "grid_estimate").value
            + metric(level, "box_estimate").value
            - metric(level, "actual_error").value
        )
        assert gap <= (2e-3 if n <= 3 else 2e-2), n
    assert budget.headline_metric_ids["budget"] == ["grid_estimate", "box_estimate", "actual_error"]
    fine = one_d_payload("harmonic-oscillator", {"omega": 1.0, "box": 10.0, "dx": 0.02})
    assert fine.potential_knots is None
    assert all(1.99 <= metric(level, "observed_order").value <= 2.01 for level in fine.levels)
    ground = metric(fine.levels[0], "forbidden_probability")
    assert ground.reference == pytest.approx(math.erfc(1.0), rel=1e-9)
    assert abs(ground.value - ground.reference) <= 5e-4
    for level in fine.levels[1:3]:
        forbidden = metric(level, "forbidden_probability")
        assert abs(forbidden.value - forbidden.reference) <= 5e-4
    middle = len(fine.x_bohr) // 2 + 5
    assert [level.psi_real[middle] > 0 for level in fine.levels[:4]] == [True, False, False, True]
    assert all(level.classification == "bound" for level in budget.levels)


def test_the_finite_well_separates_bound_and_box_states_and_contrasts_point_sampling(
    one_d_payload: Payload,
) -> None:
    ten = one_d_payload("finite-well", {"depth": 10.0, "halfwidth": 1.0, "box": 8.0, "dx": 0.005})
    assert [level.classification for level in ten.levels] == ["bound"] * 3 + ["box"] * 3
    bound = ten.levels[:3]
    assert [round(metric(level, "energy").reference, 6) for level in bound] == [
        -9.18026,
        -6.77906,
        -3.054234,
    ]
    forbidden = [metric(level, "forbidden_probability") for level in bound]
    assert [round(entry.reference, 5) for entry in forbidden] == [0.01551, 0.06879, 0.20008]
    assert all(abs(entry.value - entry.reference) <= 2e-5 for entry in forbidden)
    assert [metric(level, "actual_error").value > 0 for level in bound] == [True, True, False]
    assert all(1.95 <= metric(level, "observed_order").value <= 2.05 for level in bound)
    assert all(0.8 <= metric(level, "point_order").value <= 1.1 for level in bound)
    assert ten.convergence is not None and ten.convergence.point_sampling is not None
    point_error = ten.convergence.point_sampling.energies_hartree[0][0] - (-9.18026)
    assert point_error == pytest.approx(3.31e-3, rel=1e-2)
    assert run_metric(ten, "bound_count").value == 3.0 == run_metric(ten, "bound_count").reference
    assert ten.potential_knots is not None
    assert ten.potential_knots.x_bohr == [-1.0, -1.0, 1.0, 1.0]
    assert ten.levels[0].turning_points_bohr == [-1.0, 1.0]
    assert ten.levels[3].turning_points_bohr == []

    shallow = one_d_payload(
        "finite-well", {"depth": 0.5, "halfwidth": 1.0, "box": 32.0, "dx": 0.005}
    )
    assert round(shallow.levels[0].energy_hartree, 6) == -0.226876
    assert round(metric(shallow.levels[0], "forbidden_probability").value, 5) == 0.32639
    assert shallow.metadata.display_stride == 13 and len(shallow.x_bohr) == 986
    assert shallow.x_bohr[0] == -32.0 and shallow.x_bohr[-1] == 32.0
    small_box = one_d_payload(
        "finite-well", {"depth": 0.5, "halfwidth": 1.0, "box": 8.0, "dx": 0.005}
    )
    assert round(small_box.levels[0].energy_hartree, 6) == -0.226852
    assert round(metric(small_box.levels[0], "forbidden_probability").value, 5) == 0.32609

    squeezed = one_d_payload(
        "finite-well", {"depth": 20.0, "halfwidth": 1.0, "box": 8.0, "dx": 0.005}
    )
    relaxed = one_d_payload(
        "finite-well", {"depth": 20.0, "halfwidth": 1.0, "box": 32.0, "dx": 0.005}
    )
    assert round(squeezed.levels[4].energy_hartree, 5) == -0.02373
    assert round(relaxed.levels[4].energy_hartree, 5) == -0.02773
    assert round(metric(relaxed.levels[4], "energy").reference, 6) == -0.027417
    assert [level.box_flag for level in squeezed.levels] == [False] * 4 + [True] + [False] * 3
    assert not any(level.box_flag for level in relaxed.levels)


def test_the_double_well_splitting_shrinks_by_e_to_the_kappa_b(one_d_payload: Payload) -> None:
    splits = []
    for separation in (0.5, 1.0, 1.5):
        payload = one_d_payload("double-well", {"depth": 10.0, "sep": separation})
        delta = run_metric(payload, "delta_e")
        assert delta.reference_kind == "超越方程的根"
        assert abs(delta.value - delta.reference) <= 1e-5
        splits.append(delta.reference)
    assert splits == pytest.approx([0.334929, 0.0471037, 0.0066167], rel=5e-6)
    assert round(splits[0] / splits[1], 3) == 7.110
    assert round(splits[1] / splits[2], 3) == 7.119
    touching = build_stationary("double-well", {"depth": 10.0, "sep": 0.0})
    assert touching.potential_knots.x_bohr == [-1.0, -1.0, 1.0, 1.0]
    single = one_d_payload(
        "finite-well", {"depth": 10.0, "halfwidth": 1.0, "box": 8.0, "dx": 0.005}
    )
    for joined, alone in zip(touching.levels[:3], single.levels[:3], strict=True):
        assert joined.energy_hartree == pytest.approx(alone.energy_hartree, abs=1e-12)


def test_shallow_double_well_exports_box_levels_without_bound_references(
    one_d_payload: Payload,
) -> None:
    payload = one_d_payload("double-well", {"depth": 2.0, "sep": 0.0})
    assert [level.classification for level in payload.levels] == ["bound", "bound", "box", "box"]
    assert payload.convergence.reference_hartree[2:] == [None, None]
    for level in payload.levels[2:]:
        assert metric(level, "energy").reference is None
        assert {"actual_error", "forbidden_probability", "decay_length"}.isdisjoint(
            row.id for row in level.metrics
        )


def test_the_ring_names_degenerate_pairs_by_symmetry_not_by_index(one_d_payload: Payload) -> None:
    complex_ring = one_d_payload("ring", {"basis": "complex"})
    real_ring = one_d_payload("ring", {"basis": "real"})
    assert [level.label for level in complex_ring.levels] == [
        "m = 0",
        "m = +1",
        "m = -1",
        "m = +2",
        "m = -2",
        "m = +3",
        "m = -3",
    ]
    assert [level.label for level in real_ring.levels] == [
        "1",
        "cos x",
        "sin x",
        "cos 2x",
        "sin 2x",
        "cos 3x",
        "sin 3x",
    ]
    currents = [metric(level, "current") for level in complex_ring.levels]
    energy = metric(complex_ring.levels[1], "energy")
    assert round(100 * energy.error / energy.reference, 2) == -0.08
    assert [round(entry.value, 6) for entry in currents[1::2]] == [0.158899, 0.316269, 0.470592]
    assert [round(entry.error / entry.reference, 5) for entry in currents[1::2]] == [
        -0.00161,
        -0.00641,
        -0.01439,
    ]
    assert all(
        entry.value == -twin.value
        for entry, twin in zip(currents[1::2], currents[2::2], strict=True)
    )
    assert all(metric(level, "current").value == 0.0 for level in real_ring.levels)
    assert [level.nodes for level in complex_ring.levels] == [None] * 7
    assert [level.nodes for level in real_ring.levels] == [0, 2, 2, 4, 4, 6, 6]
    assert all(level.psi_imag is not None for level in complex_ring.levels)
    assert all(level.psi_imag is None for level in real_ring.levels)
    assert trust(complex_ring, "discrete_spectrum").value <= 1e-12
    assert len(complex_ring.x_bohr) == 64 and complex_ring.x_bohr[-1] < 2 * math.pi
    document = json.loads(complex_ring.model_dump_json())
    assert document["convergence"] is None and document["box"] is None
    assert document["potential_knots"] is None
    assert [row["id"] for row in document["trust"]] == [
        "orthonormality",
        "discrete_spectrum",
        "resolution",
    ]


def test_stationary_trust_rows_follow_the_contract(one_d_payload: Payload) -> None:
    expectations = {
        ("infinite-well", (("width", 2.0), ("dx", 0.03125))): [
            "orthonormality",
            "nodes",
            "discrete_spectrum",
            "order",
            "resolution",
        ],
        ("harmonic-oscillator", (("omega", 1.0), ("box", 10.0), ("dx", 0.1))): [
            "orthonormality",
            "nodes",
            "order",
            "box",
            "resolution",
        ],
    }
    for (experiment_id, values), ids in expectations.items():
        payload = one_d_payload(experiment_id, dict(values))
        assert [row.id for row in payload.trust] == ids
        assert all(row.scope == "run" for row in payload.trust)
        assert payload.warnings == [] and payload.metadata.deliberate_demo is None


def test_a_stationary_build_is_byte_identical_when_repeated() -> None:
    for experiment_id, values in (
        ("infinite-well", {"width": 2.0, "dx": 0.0625}),
        ("ring", {"basis": "real"}),
    ):
        first = build_stationary(experiment_id, values).model_dump_json()
        second = build_stationary(experiment_id, values).model_dump_json()
        assert first == second


def test_trust_reports_an_empty_comparison_set_as_a_count(one_d_payload: Payload) -> None:
    underresolved = one_d_payload("infinite-well", {"width": 1.0, "dx": 0.25})
    all_box = one_d_payload(
        "finite-well", {"depth": 0.5, "halfwidth": 0.25, "box": 4.0, "dx": 0.025}
    )
    assert all(level.classification == "box" for level in all_box.levels)
    for row in (trust(underresolved, "order"), trust(all_box, "order"), trust(all_box, "box")):
        assert row.value == 0.0 and row.unit is None and row.state == "info"
        assert row.reference is None and row.threshold is None
        assert "能级数" in row.label
