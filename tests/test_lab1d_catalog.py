"""``quviz.lab1d.catalog``: the eleven experiments are the cross-part contract.

``design/plans/2026-09-26-contracts.md`` ("B produces") fixes the ids, their
order, every parameter's static values and live lattice, and the view and
overlay rules. ``CONTRACT`` below is copied from that table, with the two
lattice floors and one ceiling this plan tightened (see the plan's Contract
questions), so a drift on either side fails here.
"""

from __future__ import annotations

import dataclasses
from typing import Any

import pytest

from quviz.lab1d.catalog import (
    EXPERIMENTS,
    QUERY_PARAMETERS,
    Parameter,
    combination_key,
    experiment,
    level_count_for,
    parse_values,
    spell,
    static_combinations,
)

DX_WELL = (0.25, 0.125, 0.0625, 0.03125, 0.015625)

#: experiment id -> [(parameter id, static values, (min, max, step) or choices)]
CONTRACT: dict[str, list[tuple[str, tuple[Any, ...], Any]]] = {
    "infinite-well": [
        ("width", (2.0,), (1.0, 20.0, 0.5)),
        ("dx", DX_WELL, (*DX_WELL, 0.0078125)),
    ],
    "harmonic-oscillator": [
        ("omega", (1.0,), (0.2, 5.0, 0.1)),
        ("box", (3.0, 10.0), (3.0, 20.0, 1.0)),
        ("dx", (0.4, 0.1, 0.02), (0.4, 0.2, 0.1, 0.05, 0.02, 0.01)),
    ],
    "finite-well": [
        ("depth", (0.5, 10.0, 20.0), (0.5, 50.0, 0.5)),
        ("halfwidth", (1.0,), (0.25, 3.0, 0.25)),
        ("box", (8.0, 32.0), (4.0, 47.0, 1.0)),
        ("dx", (0.005,), (0.025, 0.01, 0.005)),
    ],
    "double-well": [
        ("depth", (10.0,), (2.0, 30.0, 1.0)),
        ("sep", (0.5, 1.0, 1.5), (0.0, 3.0, 0.05)),
    ],
    "ring": [("basis", ("complex", "real"), ("complex", "real"))],
    "well-superposition": [("states", ("1", "1-2", "1-3"), ("1", "1-2", "1-3"))],
    "free-packet": [
        ("k", (2.0, 4.0), (-6.0, 6.0, 0.5)),
        ("dx", (0.2, 0.1, 0.05), (0.4, 0.2, 0.1, 0.05, 0.025)),
    ],
    "ring-packet": [("k", (2.0, 4.0), (-6.0, 6.0, 0.5))],
    "coherent-state": [
        ("x0", (3.0,), (0.0, 5.0, 0.5)),
        ("scheme", ("crank-nicolson", "split-operator"), ("crank-nicolson", "split-operator")),
        ("substeps", (1.0, 10.0), (1.0, 2.0, 5.0, 10.0, 20.0)),
    ],
    "barrier": [
        ("height", (1.0,), (0.0, 3.0, 0.25)),
        ("energy", (0.5, 1.0, 2.0), (0.25, 4.0, 0.25)),
        ("width", (0.5, 1.0, 2.0), (0.1, 5.0, 0.1)),
    ],
    "double-well-tunnelling": [("sep", (0.5, 1.0, 1.5), (0.0, 2.0, 0.05))],
}

#: Number parameters use a (min, max, step) lattice; these use live_choices.
CHOICE_PARAMETERS = {"dx", "basis", "states", "scheme", "substeps"}


def test_the_catalogue_holds_the_eleven_contract_ids_in_order() -> None:
    assert [entry.id for entry in EXPERIMENTS] == list(CONTRACT)
    assert [entry.kind for entry in EXPERIMENTS] == ["stationary"] * 5 + ["evolution"] * 6


@pytest.mark.parametrize("experiment_id", list(CONTRACT))
def test_parameters_are_the_contract_table_in_catalogue_order(experiment_id: str) -> None:
    entry = experiment(experiment_id)
    expected = CONTRACT[experiment_id]
    assert [parameter.id for parameter in entry.parameters] == [row[0] for row in expected]
    for parameter, (_, static, live) in zip(entry.parameters, expected, strict=True):
        assert parameter.static_values == static
        assert parameter.default in parameter.static_values
        if parameter.id in CHOICE_PARAMETERS:
            assert parameter.kind == "choice"
            assert parameter.live_choices == live
            assert (parameter.live_min, parameter.live_max, parameter.live_step) == (None,) * 3
        else:
            assert parameter.kind == "number"
            assert (parameter.live_min, parameter.live_max, parameter.live_step) == live
            assert parameter.live_choices is None


def test_views_overlays_and_headlines_follow_the_contract_rules() -> None:
    for entry in EXPERIMENTS:
        if entry.kind == "stationary":
            expected_views = {
                "ring": ("levels", "state"),
                "infinite-well": ("levels", "state", "convergence"),
            }.get(entry.id, ("levels", "state", "convergence", "budget"))
            assert entry.views == expected_views
            assert entry.default_view == "levels"
            overlays = ["ref", "grid"]
            if entry.id not in ("ring", "infinite-well"):
                overlays += ["turning", "forbidden"]
            if entry.id == "finite-well":
                overlays.append("point")
            assert entry.overlays == tuple(overlays)
            assert entry.frame_count is None
        else:
            assert entry.views == ("density", "observable", "diagnostics")
            assert entry.default_view == "density"
            with_ref = entry.id in (
                "free-packet",
                "ring-packet",
                "coherent-state",
                "well-superposition",
            )
            assert entry.overlays == (
                ("re", "im", "ref", "mean") if with_ref else ("re", "im", "mean")
            )
            assert entry.level_count is None
            assert entry.frame_count == 121
        assert set(entry.headline_metric_ids) == set(entry.views)
        assert all(1 <= len(ids) <= 3 for ids in entry.headline_metric_ids.values())


def test_level_counts_are_fixed_where_the_combination_cannot_change_them() -> None:
    counts = {entry.id: entry.level_count for entry in EXPERIMENTS if entry.kind == "stationary"}
    assert counts == {
        "infinite-well": 8,
        "harmonic-oscillator": 12,
        "finite-well": None,
        "double-well": 4,
        "ring": 7,
    }


@pytest.mark.parametrize(
    ("experiment_id", "values", "expected"),
    [
        ("infinite-well", {"width": 2.0, "dx": 0.25}, 7),
        ("infinite-well", {"width": 2.0, "dx": 0.0625}, 8),
        ("infinite-well", {"width": 1.0, "dx": 0.25}, 3),
        ("harmonic-oscillator", {"omega": 1.0, "box": 3.0, "dx": 0.4}, 12),
        ("finite-well", {"depth": 0.5, "halfwidth": 1.0, "box": 8.0, "dx": 0.005}, 4),
        ("finite-well", {"depth": 10.0, "halfwidth": 1.0, "box": 8.0, "dx": 0.005}, 6),
        ("finite-well", {"depth": 20.0, "halfwidth": 1.0, "box": 32.0, "dx": 0.005}, 8),
        ("ring", {"basis": "real"}, 7),
        ("barrier", {"height": 1.0, "energy": 0.5, "width": 1.0}, None),
    ],
)
def test_level_count_for_names_how_many_levels_a_combination_exports(
    experiment_id: str, values: dict[str, float | str], expected: int | None
) -> None:
    assert level_count_for(experiment(experiment_id), values) == expected


def test_static_combinations_are_the_49_cartesian_requests_in_catalogue_order() -> None:
    counts = {entry.id: len(static_combinations(entry)) for entry in EXPERIMENTS}
    assert counts == {
        "infinite-well": 5,
        "harmonic-oscillator": 6,
        "finite-well": 6,
        "double-well": 3,
        "ring": 2,
        "well-superposition": 3,
        "free-packet": 6,
        "ring-packet": 2,
        "coherent-state": 4,
        "barrier": 9,
        "double-well-tunnelling": 3,
    }
    stationary = sum(
        n
        for entry, n in zip(EXPERIMENTS, counts.values(), strict=True)
        if entry.kind == "stationary"
    )
    assert (stationary, sum(counts.values()) - stationary) == (22, 27)
    first = static_combinations(experiment("coherent-state"))[1]
    assert list(first) == ["x0", "scheme", "substeps"]
    assert first == {"x0": 3.0, "scheme": "crank-nicolson", "substeps": 10.0}
    assert combination_key(experiment("coherent-state"), first) == (
        ("x0", 3.0),
        ("scheme", "crank-nicolson"),
        ("substeps", 10.0),
    )


def test_query_parameters_cover_every_catalogue_parameter_once() -> None:
    used = {parameter.id for entry in EXPERIMENTS for parameter in entry.parameters}
    assert set(QUERY_PARAMETERS) == used
    assert len(QUERY_PARAMETERS) == len(set(QUERY_PARAMETERS)) == 15


@pytest.mark.parametrize(
    ("value", "spelled"),
    [
        (2.0, "2"),
        (0.0078125, "0.0078125"),
        (0.1, "0.1"),
        (-6.0, "-6"),
        (0.05, "0.05"),
        ("real", "real"),
    ],
)
def test_spell_matches_javascript_string(value: float | str, spelled: str) -> None:
    assert spell(value) == spelled


def test_parse_values_returns_catalogue_values_in_catalogue_order() -> None:
    barrier = experiment("barrier")
    values = parse_values(barrier, {"width": "0.30000000000000004", "energy": "1", "height": "1"})
    assert list(values) == ["height", "energy", "width"]
    assert values == {"height": 1.0, "energy": 1.0, "width": 0.3}
    coherent = parse_values(
        experiment("coherent-state"), {"x0": "3", "scheme": "split-operator", "substeps": "10"}
    )
    assert coherent == {"x0": 3.0, "scheme": "split-operator", "substeps": 10.0}
    assert parse_values(experiment("ring"), {"basis": "real", "dx": None}) == {"basis": "real"}


@pytest.mark.parametrize(
    ("experiment_id", "raw", "message"),
    [
        ("infinite-well", {"width": "2"}, "实验 infinite-well 缺少参数 dx"),
        ("infinite-well", {"width": "2", "dx": ""}, "缺少参数 dx"),
        ("infinite-well", {"width": "2", "dx": "0.25", "k": "2"}, "不接受参数 k"),
        ("infinite-well", {"width": "2", "dx": "0.25", "foo": "1"}, "不接受参数 foo"),
        ("infinite-well", {"width": "2.25", "dx": "0.25"}, "width = 2.25 不在实时格点上"),
        ("infinite-well", {"width": "0.5", "dx": "0.25"}, "width = 0.5 不在实时格点上"),
        ("infinite-well", {"width": "21", "dx": "0.25"}, "width = 21 不在实时格点上"),
        ("infinite-well", {"width": "2", "dx": "0.3"}, "dx = 0.3 不是可选值之一"),
        ("infinite-well", {"width": "two", "dx": "0.25"}, "width = 'two' 不是数"),
        ("infinite-well", {"width": "nan", "dx": "0.25"}, "不是有限数"),
        ("infinite-well", {"width": "inf", "dx": "0.25"}, "不是有限数"),
        ("ring", {"basis": "polar"}, "basis = polar 不是可选值之一：complex、real"),  # noqa: RUF001
        ("coherent-state", {"x0": "3", "scheme": "euler", "substeps": "1"}, "scheme = euler"),
        (
            "coherent-state",
            {"x0": "3", "scheme": "split-operator", "substeps": "3"},
            "substeps = 3",
        ),
        ("harmonic-oscillator", {"omega": "1", "box": "2", "dx": "0.4"}, "box = 2 不在实时格点上"),
    ],
)
def test_parse_values_refuses_with_a_chinese_reason(
    experiment_id: str, raw: dict[str, str | None], message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        parse_values(experiment(experiment_id), raw)


def test_an_unknown_experiment_is_a_value_error_naming_the_known_ones() -> None:
    with pytest.raises(ValueError, match=r"未知的一维实验 'nope'.*infinite-well"):
        experiment("nope")


def test_a_parameter_that_contradicts_itself_is_refused_at_import_time() -> None:
    dx = experiment("infinite-well").parameter("dx")
    width = experiment("infinite-well").parameter("width")
    with pytest.raises(ValueError, match="不在实时格点上"):
        dataclasses.replace(width, static_values=(2.25,), default=2.25)
    with pytest.raises(ValueError, match="默认值必须是一个静态取值"):
        dataclasses.replace(width, default=3.0)
    with pytest.raises(ValueError, match="必须给出 live_min"):
        dataclasses.replace(width, live_step=None)
    with pytest.raises(ValueError, match="只能给出 live_choices"):
        dataclasses.replace(dx, live_min=0.0)
    with pytest.raises(ValueError, match="非空且不重复"):
        dataclasses.replace(dx, static_values=(0.25, 0.25))
    assert isinstance(width, Parameter)
