"""``quviz.lab1d.models``: every field present, finite, and length-consistent.

The contract (``design/plans/2026-09-26-contracts.md``, "Payload JSON") says an
absent value is ``null`` and never an omitted key, that NaN and infinity never
reach the wire, and that parallel arrays agree. These tests build the smallest
valid payloads by hand and then break one rule at a time.
"""

from __future__ import annotations

import json
import math
from typing import Any

import pytest
from pydantic import ValidationError

from quviz.lab1d.models import (
    Metric,
    OneDEvolutionPayload,
    OneDStationaryPayload,
    OneDUnits,
    Series,
)

POINTS = 5


def metric(scope: str = "run", **patch: Any) -> dict[str, Any]:
    return {
        "id": "energy",
        "label": "能量 E",
        "unit": "hartree",
        "value": 1.0,
        "reference": None,
        "reference_kind": "无",
        "error": None,
        "threshold": None,
        "state": "info",
        "scope": scope,
        **patch,
    }


def metadata(**patch: Any) -> dict[str, Any]:
    return {
        "experiment": "infinite-well",
        "title": "无限深势阱",
        "parameters": [{"id": "width", "value": 2.0}, {"id": "dx", "value": 0.5}],
        "units": {},
        "boundary": "dirichlet",
        "scheme": None,
        "x_min_bohr": -1.0,
        "x_max_bohr": 1.0,
        "points": 3,
        "dx_bohr": 0.5,
        "display_stride": 1,
        "potential_sampling": "cell-average",
        "jumps_on_nodes": True,
        "sign_convention": "自左第一个显著值取正",
        "walls": {"left": "physical", "right": "physical"},
        "references": ["griffiths2018qm"],
        "warnings": [],
        "deliberate_demo": None,
        **patch,
    }


def level(**patch: Any) -> dict[str, Any]:
    return {
        "level": 0,
        "label": "n = 1",
        "energy_hartree": 1.2,
        "psi_real": [0.0, 0.7, 1.0, 0.7, 0.0],
        "psi_imag": None,
        "nodes": 0,
        "turning_points_bohr": [],
        "classification": "bound",
        "box_flag": False,
        "metrics": [metric("level")],
        **patch,
    }


def stationary(**patch: Any) -> dict[str, Any]:
    return {
        "metadata": metadata(),
        "x_bohr": [-1.0, -0.5, 0.0, 0.5, 1.0],
        "potential_hartree": [0.0] * POINTS,
        "potential_knots": None,
        "levels": [level()],
        "convergence": {
            "dx_bohr": [0.5, 0.25, 0.125],
            "energies_hartree": [[1.1], [1.2], [1.23]],
            "richardson_hartree": [1.233],
            "grid_error_estimate_hartree": [-0.133],
            "observed_order": [None],
            "reference_hartree": [1.2337],
            "point_sampling": None,
        },
        "box": None,
        "headline_metric_ids": {"levels": ["energy"]},
        "metrics": [],
        "trust": [metric()],
        "warnings": [],
        **patch,
    }


def series(**patch: Any) -> dict[str, Any]:
    return {
        "id": "norm_error",
        "label": "|N - 1|",
        "unit": None,
        "scale": "log",
        "values": [0.0] * 121,
        "reference_values": None,
        "reference_kind": "无",
        "threshold": 1e-10,
        **patch,
    }


def evolution(**patch: Any) -> dict[str, Any]:
    frames = [[0.0, 0.5, 1.0, 0.5, 0.0] for _ in range(121)]
    return {
        "metadata": metadata(
            scheme="crank-nicolson",
            dt_au=0.1,
            substeps_per_frame=2,
            steps=240,
            duration_au=24.0,
            e_ref_hartree=1.2,
            energy0_hartree=1.2,
        ),
        "x_bohr": [-1.0, -0.5, 0.0, 0.5, 1.0],
        "potential_hartree": [0.0] * POINTS,
        "potential_knots": {"x_bohr": [0.0, 0.0], "v_hartree": [0.0, 1.0]},
        "times_au": [f * 0.2 for f in range(121)],
        "psi_real": frames,
        "psi_imag": frames,
        "density_max": 1.0,
        "series": [series()],
        "first_edge_frame": None,
        "metrics": [metric()],
        "headline_metric_ids": {"density": ["norm_error"]},
        "trust": [metric()],
        "warnings": [],
        "reference_density": None,
        **patch,
    }


def test_the_smallest_valid_payloads_serialise_every_null_explicitly() -> None:
    still = OneDStationaryPayload.model_validate(stationary())
    moving = OneDEvolutionPayload.model_validate(evolution())
    still_json = json.loads(still.model_dump_json())
    moving_json = json.loads(moving.model_dump_json())
    assert still_json["box"] is None
    assert still_json["potential_knots"] is None
    assert still_json["levels"][0]["psi_imag"] is None
    assert still_json["convergence"]["observed_order"] == [None]
    assert still_json["metadata"]["scheme"] is None
    assert still_json["metadata"]["deliberate_demo"] is None
    assert still_json["metadata"]["units"] == {
        "length": "bohr",
        "energy": "hartree",
        "time": "hbar/hartree",
        "wavefunction": "bohr^-1/2",
        "particle": "electron",
    }
    units_schema = OneDUnits.model_json_schema(mode="serialization")
    assert set(units_schema["required"]) == set(still_json["metadata"]["units"])
    assert moving_json["first_edge_frame"] is None
    assert moving_json["reference_density"] is None
    assert moving_json["series"][0]["reference_values"] is None
    assert list(moving_json["metadata"])[-6:] == [
        "dt_au",
        "substeps_per_frame",
        "steps",
        "duration_au",
        "e_ref_hartree",
        "energy0_hartree",
    ]


@pytest.mark.parametrize(
    ("patch", "message"),
    [
        ({"x_bohr": [-1.0, -0.5, math.nan, 0.5, 1.0]}, "Input should be a finite number"),
        ({"potential_hartree": [0.0] * 4}, "potential_hartree has 4 entries, expected 5"),
        (
            {"levels": [level(psi_real=[0.0, math.inf, 1.0, 0.7, 0.0])]},
            "Input should be a finite number",
        ),
        ({"levels": [level(level=1)]}, "levels must be numbered consecutively"),
        ({"levels": [level(psi_imag=[0.0])]}, "psi_imag has 1 entries"),
        ({"levels": [level(psi_real=[0.0, 1.0])]}, "psi_real has 2 entries, expected 5"),
        ({"levels": [level(metrics=[metric("run")])]}, "must have scope 'level'"),
        ({"metrics": [metric("level")]}, "payload metrics must have scope 'run'"),
        ({"warnings": [{"id": "box", "text": "盒子影响显著"}]}, "must equal metadata.warnings"),
        ({"headline_metric_ids": {"levels": ["a", "b", "c", "d"]}}, "at most 3 headline"),
        ({"metadata": metadata(scheme="crank-nicolson")}, "no time-stepping scheme"),
        ({"metadata": metadata(x_max_bohr=-2.0)}, "x_max_bohr must exceed"),
        ({"metadata": metadata(dx_bohr=math.inf)}, "Input should be a finite number"),
        ({"potential_knots": {"x_bohr": [0.0, 0.0], "v_hartree": [1.0]}}, "v_hartree has 1"),
        (
            {
                "box": {
                    "x_min_doubled_bohr": -2.0,
                    "x_max_doubled_bohr": 2.0,
                    "box_error_estimate_hartree": [0.1, 0.2],
                    "below_precision": [False, False],
                }
            },
            "box_error_estimate_hartree has 2 entries, expected 1",
        ),
        ({"trust": [metric(value=math.nan)]}, "Input should be a finite number"),
        ({"unknown": 1}, "Extra inputs are not permitted"),
    ],
)
def test_a_stationary_payload_that_breaks_one_rule_is_refused(
    patch: dict[str, Any], message: str
) -> None:
    with pytest.raises(ValidationError, match=message):
        OneDStationaryPayload.model_validate(stationary(**patch))


def test_the_convergence_ladder_is_three_rows_of_k_and_orders_may_be_null() -> None:
    ladder = stationary()["convergence"]
    ladder["observed_order"] = [math.nan]
    with pytest.raises(ValidationError, match="Input should be a finite number"):
        OneDStationaryPayload.model_validate(stationary(convergence=ladder))
    ladder = stationary()["convergence"]
    ladder["energies_hartree"] = [[1.1], [1.2]]
    with pytest.raises(ValidationError, match="energies_hartree has 2 entries, expected 3"):
        OneDStationaryPayload.model_validate(stationary(convergence=ladder))
    ladder = stationary()["convergence"]
    ladder["point_sampling"] = {"energies_hartree": [[1.0], [1.1], [1.2]], "observed_order": [None]}
    OneDStationaryPayload.model_validate(stationary(convergence=ladder))


@pytest.mark.parametrize(
    ("patch", "message"),
    [
        ({"times_au": [0.0] * 120}, "times_au has 120 entries, expected 121"),
        ({"psi_real": [[0.0] * 5] * 120}, "psi_real has 120 entries, expected 121"),
        ({"psi_imag": [[0.0] * 4] * 121}, r"psi_imag\[\] has 4 entries, expected 5"),
        ({"reference_density": [[math.nan] * 5] * 121}, "Input should be a finite number"),
        ({"density_max": math.inf}, "Input should be a finite number"),
        ({"first_edge_frame": 121}, "first_edge_frame must index"),
        ({"series": [series(values=[0.0] * 3)]}, "series norm_error.values has 3 entries"),
        ({"series": [series(reference_values=[1.0] * 120)]}, "reference_values has 120"),
    ],
)
def test_an_evolution_payload_that_breaks_one_rule_is_refused(
    patch: dict[str, Any], message: str
) -> None:
    with pytest.raises(ValidationError, match=message):
        OneDEvolutionPayload.model_validate(evolution(**patch))


def test_evolution_metadata_records_a_consistent_clock() -> None:
    broken = evolution()
    broken["metadata"]["steps"] = 241
    with pytest.raises(ValidationError, match=r"steps must equal 120 \* substeps_per_frame"):
        OneDEvolutionPayload.model_validate(broken)
    broken = evolution()
    broken["metadata"]["scheme"] = None
    with pytest.raises(ValidationError, match="an evolution payload names its scheme"):
        OneDEvolutionPayload.model_validate(broken)


def test_metric_and_series_enumerations_are_closed() -> None:
    with pytest.raises(ValidationError):
        Metric.model_validate(metric(state="fine"))
    with pytest.raises(ValidationError):
        Metric.model_validate(metric(scope="global"))
    with pytest.raises(ValidationError):
        Metric.model_validate(metric(reference_kind="数值解"))
    with pytest.raises(ValidationError):
        Series.model_validate(series(scale="symlog"))
    with pytest.raises(ValidationError):
        OneDStationaryPayload.model_validate(stationary(warnings=[{"id": "norm", "text": "x"}]))
