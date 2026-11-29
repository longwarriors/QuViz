"""All 49 static combinations: 200 through the route, budget headroom, and declared demos.

Spec D12: every static combination the Pages site precomputes must answer 200
(the exporter would silently publish a 422), must stay at least 20 % under its
workload budget, and must fire exactly the warnings its deliberate demo
declares -- no textbook figure may carry an unexplained warning. The payloads
come from the session-scoped ``one_d_payload`` fixture: the route is exercised
for real (parsing, guard, response model, serialisation) while each payload is
built once per session.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping

import pytest
from fastapi.testclient import TestClient

from quviz.api import one_d as one_d_module
from quviz.api.app import create_app
from quviz.lab1d.builders import evolution_workload, stationary_workload
from quviz.lab1d.catalog import (
    EXPERIMENTS,
    combination_key,
    deliberate_demo_for,
    experiment,
    spell,
    static_combinations,
)
from quviz.lab1d.models import OneDEvolutionPayload, OneDStationaryPayload

Payload = Callable[[str, Mapping[str, float | str]], OneDStationaryPayload | OneDEvolutionPayload]
HEADROOM = 0.8

STATIC = [(entry.id, values) for entry in EXPERIMENTS for values in static_combinations(entry)]

#: The normative table (plan Task B6): combination -> fired warning ids. Everything
#: not listed fires nothing. Recomputed from real builds of all 49 combinations.
EXPECTED_WARNINGS: dict[tuple[str, tuple[tuple[str, float | str], ...]], tuple[str, ...]] = {
    ("infinite-well", (("width", 2.0), ("dx", 0.25))): ("resolution",),
    ("infinite-well", (("width", 2.0), ("dx", 0.125))): ("resolution",),
    ("infinite-well", (("width", 2.0), ("dx", 0.0625))): ("resolution",),
    ("harmonic-oscillator", (("omega", 1.0), ("box", 3.0), ("dx", 0.4))): ("resolution", "box"),
    ("harmonic-oscillator", (("omega", 1.0), ("box", 3.0), ("dx", 0.1))): ("resolution", "box"),
    ("harmonic-oscillator", (("omega", 1.0), ("box", 3.0), ("dx", 0.02))): ("box",),
    ("harmonic-oscillator", (("omega", 1.0), ("box", 10.0), ("dx", 0.4))): ("resolution",),
    ("finite-well", (("depth", 0.5), ("halfwidth", 1.0), ("box", 8.0), ("dx", 0.005))): ("box",),
    ("finite-well", (("depth", 20.0), ("halfwidth", 1.0), ("box", 8.0), ("dx", 0.005))): ("box",),
    ("free-packet", (("k", 2.0), ("dx", 0.2))): ("resolution",),
    ("free-packet", (("k", 4.0), ("dx", 0.2))): ("resolution", "wall"),
    ("free-packet", (("k", 4.0), ("dx", 0.1))): ("wall",),
    ("free-packet", (("k", 4.0), ("dx", 0.05))): ("wall",),
    ("coherent-state", (("x0", 3.0), ("scheme", "crank-nicolson"), ("substeps", 1.0))): (
        "time_step",
    ),
    ("coherent-state", (("x0", 3.0), ("scheme", "split-operator"), ("substeps", 1.0))): (
        "split_energy",
    ),
}


@pytest.fixture(scope="module")
def static_client(one_d_payload: Payload) -> Iterator[TestClient]:
    """A live app whose builders answer from the session cache."""

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(one_d_module, "build_stationary", one_d_payload)
        patch.setattr(one_d_module, "build_evolution", one_d_payload)
        with TestClient(create_app(mount_frontend=False)) as client:
            yield client


def test_there_are_22_stationary_and_27_evolution_combinations() -> None:
    kinds = [experiment(experiment_id).kind for experiment_id, _ in STATIC]
    assert (kinds.count("stationary"), kinds.count("evolution")) == (22, 27)


def test_the_normative_table_is_the_catalogue_s_deliberate_demos() -> None:
    declared = {
        (entry.id, demo.combination): demo.warning_ids
        for entry in EXPERIMENTS
        for demo in entry.deliberate_demos
    }
    assert declared == EXPECTED_WARNINGS
    for entry in EXPERIMENTS:
        keys = [combination_key(entry, values) for values in static_combinations(entry)]
        for demo in entry.deliberate_demos:
            assert demo.combination in keys, (entry.id, demo.combination)
            assert demo.note.startswith("故意演示")


@pytest.mark.parametrize(("experiment_id", "values"), STATIC)
def test_every_static_combination_answers_200_within_budget_with_only_declared_warnings(
    static_client: TestClient, experiment_id: str, values: dict[str, float | str]
) -> None:
    entry = experiment(experiment_id)
    query = "&".join(
        [f"exp={experiment_id}", *(f"{key}={spell(value)}" for key, value in values.items())]
    )
    response = static_client.get(f"/api/one-d/{entry.kind}?{query}")
    assert response.status_code == 200, response.text

    if entry.kind == "stationary":
        load = stationary_workload(experiment_id, values) / one_d_module.STATIONARY_WORK_LIMIT
    else:
        work = evolution_workload(experiment_id, values)
        load = (
            work.points * work.steps / one_d_module.CRANK_NICOLSON_WORK_LIMIT
            if work.scheme == "crank-nicolson"
            else max(
                work.points / one_d_module.SPLIT_POINT_LIMIT,
                work.steps / one_d_module.SPLIT_STEP_LIMIT,
            )
        )
    assert load <= HEADROOM, f"{experiment_id} {values} uses {load:.0%} of its budget"

    body = response.json()
    assert body["metadata"]["warnings"] == body["warnings"]
    fired = tuple(warning["id"] for warning in body["warnings"])
    expected = EXPECTED_WARNINGS.get((experiment_id, combination_key(entry, values)), ())
    assert fired == expected
    demo = deliberate_demo_for(entry, values)
    if demo is None:
        assert body["metadata"]["deliberate_demo"] is None
    else:
        assert body["metadata"]["deliberate_demo"] == {
            "warning_ids": list(demo.warning_ids),
            "note": demo.note,
        }
    assert body["metadata"]["parameters"] == [
        {"id": key, "value": value} for key, value in values.items()
    ]


@pytest.mark.parametrize(("experiment_id", "values"), STATIC)
def test_every_headline_id_names_a_metric_or_series_of_the_payload(
    one_d_payload: Payload, experiment_id: str, values: dict[str, float | str]
) -> None:
    payload = one_d_payload(experiment_id, values)
    assert payload.headline_metric_ids == {
        view: list(ids) for view, ids in experiment(experiment_id).headline_metric_ids.items()
    }
    run_ids = {metric.id for metric in payload.metrics}
    if isinstance(payload, OneDStationaryPayload):
        level_ids = {metric.id for level in payload.levels for metric in level.metrics}
        frame_ids: set[str] = set()
        _check_stationary_metrics(payload)
    else:
        level_ids = set()
        frame_ids = {entry.id for entry in payload.series}
        _check_evolution_metrics(payload)
    known = run_ids | level_ids | frame_ids
    for view, ids in payload.headline_metric_ids.items():
        missing = [metric_id for metric_id in ids if metric_id not in known]
        # One stationary state has no beat, so its period is the only headline that may be absent.
        allowed = ["beat_period"] if values == {"states": "1"} and view == "observable" else []
        assert missing == allowed, (experiment_id, values, view, missing)


def _check_stationary_metrics(payload: OneDStationaryPayload) -> None:
    experiment_id = payload.metadata.experiment
    assert {metric.id for metric in payload.metrics} == {
        "infinite-well": {"spectrum_ceiling"},
        "harmonic-oscillator": set(),
        "finite-well": {"bound_count"},
        "double-well": {"delta_e"},
        "ring": set(),
    }[experiment_id]
    for k, level in enumerate(payload.levels):
        assert level.level == k
        expected = {"energy"}
        if level.energy_hartree - min(payload.potential_hartree) > 1e-12:
            expected.add("half_wave_points")
        if experiment_id == "ring":
            expected.add("current")
        if experiment_id in {"harmonic-oscillator", "finite-well", "double-well"}:
            expected.add("box_estimate")
            if level.classification == "bound":
                expected.add("forbidden_probability")
        ladder = payload.convergence
        if ladder is not None:
            expected.add("grid_estimate")
            if ladder.observed_order[k] is not None:
                expected.add("observed_order")
            if ladder.point_sampling and ladder.point_sampling.observed_order[k] is not None:
                expected.add("point_order")
            if ladder.reference_hartree[k] is not None:
                expected.add("actual_error")
                if experiment_id == "finite-well" and level.classification == "bound":
                    expected.add("decay_length")
        assert {metric.id for metric in level.metrics} == expected


def _check_evolution_metrics(payload: OneDEvolutionPayload) -> None:
    experiment_id = payload.metadata.experiment
    expected_metrics = {"norm_error_max", "energy_drift_max", "continuity_residual_max"}
    expected_series = {"norm_error", "energy_drift", "continuity_residual", "mean_x", "sigma_x"}
    if payload.metadata.walls.left == "computational":
        expected_metrics.add("edge_probability_max")
        expected_series.add("edge_probability")
    expected_metrics.update(
        {
            "well-superposition": {"mean_x_final", "mean_x_amplitude", "density_error_max"},
            "free-packet": {"mean_x_final", "group_velocity", "density_error_max"},
            "ring-packet": {"mean_x_final", "density_error_max"},
            "coherent-state": {
                "mean_x_final",
                "mean_x_max_deviation",
                "energy_change_max",
                "density_error_max",
            },
            "barrier": {
                "p_right_final",
                "transmission_mean",
                "transmission_plane_wave",
                "flux_identity",
            },
            "double-well-tunnelling": {"p_right_final", "tunnelling_period", "p_right_max"},
        }[experiment_id]
    )
    if experiment_id == "well-superposition" and payload.metadata.parameters[0].value != "1":
        expected_metrics.add("beat_period")
    if experiment_id in {"barrier", "double-well-tunnelling"}:
        expected_series.update(("p_left", "p_right"))
    if experiment_id == "barrier":
        expected_series.update(("p_barrier", "flux_right"))
    assert {metric.id for metric in payload.metrics} == expected_metrics
    assert {series.id for series in payload.series} == expected_series
