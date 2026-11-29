"""``/api/one-d/*``: validation, 422 reasons, workload guards and the OpenAPI surface.

Every refusal is a 422 whose ``detail`` is a Chinese string -- never a 404,
which would abort the static export, and never FastAPI's list-shaped
validation detail, because every query parameter is an optional string that
the catalogue validates. The workload guard runs before any solve; the tests
prove it by replacing the builders with functions that fail if reached.
"""

from __future__ import annotations

import itertools
from typing import Any

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from quviz.api import one_d as one_d_module
from quviz.api.app import create_app
from quviz.lab1d.builders import catalog_models, evolution_workload, stationary_workload
from quviz.lab1d.catalog import EXPERIMENTS, QUERY_PARAMETERS, Parameter

client = TestClient(create_app(mount_frontend=False))


def forbidden_builder(*args: object, **kwargs: object) -> None:
    raise AssertionError("builder was called before the workload guard")


def test_the_catalogue_route_serves_every_experiment_in_order() -> None:
    response = client.get("/api/one-d/catalog")
    assert response.status_code == 200
    assert response.json() == [model.model_dump(mode="json") for model in catalog_models()]
    assert [entry["id"] for entry in response.json()] == [entry.id for entry in EXPERIMENTS]


@pytest.mark.parametrize(
    ("target", "detail"),
    [
        ("/api/one-d/catalog?exp=ring", "目录不接受参数 exp"),
        ("/api/one-d/stationary", "缺少实验参数 exp"),
        ("/api/one-d/stationary?exp=", "缺少实验参数 exp"),
        ("/api/one-d/stationary?exp=nope", "未知的一维实验 'nope'"),
        (
            "/api/one-d/stationary?exp=barrier&height=1&energy=0.5&width=1",
            "实验 barrier 是演化实验，请改用 /api/one-d/evolution",  # noqa: RUF001
        ),
        (
            "/api/one-d/evolution?exp=ring&basis=real",
            "实验 ring 是定态实验，请改用 /api/one-d/stationary",  # noqa: RUF001
        ),
        ("/api/one-d/stationary?exp=infinite-well&width=2", "实验 infinite-well 缺少参数 dx"),
        ("/api/one-d/stationary?exp=infinite-well&width=2&dx=0.25&k=2", "不接受参数 k"),
        ("/api/one-d/stationary?exp=infinite-well&width=2&dx=0.25&foo=1", "未知参数 foo"),
        ("/api/one-d/stationary?exp=infinite-well&width=2&width=2&dx=0.25", "参数 width 重复出现"),
        (
            "/api/one-d/stationary?exp=infinite-well&width=2.25&dx=0.25",
            "width = 2.25 不在实时格点上",
        ),
        ("/api/one-d/stationary?exp=infinite-well&width=21&dx=0.25", "width = 21 不在实时格点上"),
        ("/api/one-d/stationary?exp=infinite-well&width=2&dx=0.3", "dx = 0.3 不是可选值之一"),
        ("/api/one-d/stationary?exp=infinite-well&width=nan&dx=0.25", "不是有限数"),
        ("/api/one-d/stationary?exp=infinite-well&width=abc&dx=0.25", "不是数"),
        (
            "/api/one-d/evolution?exp=coherent-state&x0=3&scheme=euler&substeps=1",
            "scheme = euler 不是可选值之一",
        ),
    ],
)
def test_every_refusal_is_a_422_with_a_chinese_string_detail(target: str, detail: str) -> None:
    response = client.get(target)
    assert response.status_code == 422
    assert isinstance(response.json()["detail"], str)
    assert detail in response.json()["detail"]


def test_a_near_degenerate_pair_on_the_live_lattice_is_a_422_not_a_500() -> None:
    response = client.get("/api/one-d/stationary?exp=double-well&depth=30&sep=3")
    assert response.status_code == 422
    assert "近简并" in response.json()["detail"]


def test_the_named_workload_limit_accepts_the_limit_and_refuses_one_more() -> None:
    one_d_module.enforce_workload("边界", 400_000, one_d_module.STATIONARY_WORK_LIMIT, "个内点")
    with pytest.raises(HTTPException) as captured:
        one_d_module.enforce_workload("边界", 400_001, one_d_module.STATIONARY_WORK_LIMIT, "个内点")
    assert captured.value.status_code == 422
    assert captured.value.detail == "边界的计算量为 400001 个内点，上限为 400000 个内点"  # noqa: RUF001


@pytest.mark.parametrize(
    ("target", "limit_name", "limit", "builder_name", "detail"),
    [
        (
            "/api/one-d/stationary?exp=infinite-well&width=2&dx=0.25",
            "STATIONARY_WORK_LIMIT",
            59,
            "build_stationary",
            "一维定态请求的计算量为 60 个内点，上限为 59 个内点",  # noqa: RUF001
        ),
        (
            "/api/one-d/evolution?exp=free-packet&k=2&dx=0.1",
            "CRANK_NICOLSON_WORK_LIMIT",
            799 * 2400 - 1,
            "build_evolution",
            "一维 Crank–Nicolson 演化请求的计算量为 1917600 点·步",  # noqa: RUF001
        ),
        (
            "/api/one-d/evolution?exp=ring-packet&k=2",
            "SPLIT_POINT_LIMIT",
            399,
            "build_evolution",
            "一维分裂算符演化请求的网格的计算量为 400 个格点",
        ),
        (
            "/api/one-d/evolution?exp=ring-packet&k=2",
            "SPLIT_STEP_LIMIT",
            239,
            "build_evolution",
            "一维分裂算符演化请求的时间步的计算量为 240 步",
        ),
    ],
)
def test_the_workload_guard_refuses_before_any_builder_runs(
    monkeypatch: pytest.MonkeyPatch,
    target: str,
    limit_name: str,
    limit: int,
    builder_name: str,
    detail: str,
) -> None:
    monkeypatch.setattr(one_d_module, limit_name, limit)
    monkeypatch.setattr(one_d_module, builder_name, forbidden_builder)
    response = client.get(target)
    assert response.status_code == 422
    assert detail in response.json()["detail"]


def _probes(parameter: Parameter) -> list[float | str]:
    """min, max and three interior lattice points, or every choice."""

    if parameter.live_choices is not None:
        return list(parameter.live_choices)
    assert parameter.live_min is not None and parameter.live_max is not None
    assert parameter.live_step is not None
    last = round((parameter.live_max - parameter.live_min) / parameter.live_step)
    indices = sorted({0, last // 4, last // 2, (3 * last) // 4, last})
    return [round(parameter.live_min + i * parameter.live_step, 12) for i in indices]


@pytest.mark.parametrize("entry", EXPERIMENTS, ids=lambda entry: entry.id)
def test_every_live_lattice_probe_is_on_node_and_inside_the_budget(entry: Any) -> None:
    for combination in itertools.product(*(_probes(parameter) for parameter in entry.parameters)):
        values = dict(
            zip([parameter.id for parameter in entry.parameters], combination, strict=True)
        )
        if entry.kind == "stationary":
            assert stationary_workload(entry.id, values) <= one_d_module.STATIONARY_WORK_LIMIT, (
                values
            )
            continue
        work = evolution_workload(entry.id, values)
        if work.scheme == "crank-nicolson":
            assert work.points * work.steps <= one_d_module.CRANK_NICOLSON_WORK_LIMIT, values
        else:
            assert work.points <= one_d_module.SPLIT_POINT_LIMIT, values
            assert work.steps <= one_d_module.SPLIT_STEP_LIMIT, values


def test_the_finite_well_box_ceiling_is_the_largest_box_the_budget_admits() -> None:
    widest = {"depth": 10.0, "halfwidth": 1.0, "box": 47.0, "dx": 0.005}
    assert stationary_workload("finite-well", widest) == 394_791
    assert stationary_workload("finite-well", {**widest, "box": 48.0}) > (
        one_d_module.STATIONARY_WORK_LIMIT
    )


def test_the_openapi_surface_lists_exp_first_and_every_parameter_as_an_optional_string() -> None:
    schema = client.get("/openapi.json").json()
    for route, model in (
        ("/api/one-d/stationary", "OneDStationaryPayload"),
        ("/api/one-d/evolution", "OneDEvolutionPayload"),
    ):
        operation = schema["paths"][route]["get"]
        names = [parameter["name"] for parameter in operation["parameters"]]
        assert names == ["exp", *QUERY_PARAMETERS]
        assert all(parameter["required"] is False for parameter in operation["parameters"])
        assert all(
            parameter["schema"]["anyOf"] == [{"type": "string"}, {"type": "null"}]
            for parameter in operation["parameters"]
        )
        refusal = operation["responses"]["422"]["content"]["application/json"]["schema"]
        assert refusal["properties"]["detail"]["type"] == "string"
        success = operation["responses"]["200"]["content"]["application/json"]["schema"]
        assert success == {"$ref": f"#/components/schemas/{model}"}
    catalogue = schema["paths"]["/api/one-d/catalog"]["get"]
    assert "parameters" not in catalogue
    assert catalogue["responses"]["200"]["content"]["application/json"]["schema"]["items"] == {
        "$ref": "#/components/schemas/OneDExperiment"
    }


def test_openapi_keeps_the_component_names_consumed_by_the_web_client() -> None:
    schemas = client.get("/openapi.json").json()["components"]["schemas"]
    assert {name for name in schemas if name.startswith("OneD")} == {
        "OneDExperiment",
        "OneDParameter",
        "OneDParameterValue",
        "OneDDeliberateDemo",
        "OneDStationaryPayload",
        "OneDEvolutionPayload",
        "OneDMetadata",
        "OneDEvolutionMetadata",
        "OneDUnits",
        "OneDWalls",
        "OneDDeliberateDemoNote",
        "OneDWarning",
        "OneDPotentialKnots",
        "OneDPointSampling",
        "OneDConvergence",
        "OneDBoxEstimate",
    }
    assert {"Metric", "Series", "LevelResult"} <= schemas.keys()
