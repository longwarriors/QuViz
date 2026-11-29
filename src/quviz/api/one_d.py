# ruff: noqa: RUF001 -- the Chinese refusal text below uses full-width punctuation on purpose.
"""Catalogue, validated requests and pre-solve workload limits for the 1D lab."""

from __future__ import annotations

from typing import Annotated, Final, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from quviz.api.routes import _SCIENTIFIC_REQUEST_ERRORS
from quviz.lab1d.builders import (
    build_evolution,
    build_stationary,
    catalog_models,
    evolution_workload,
    stationary_workload,
)
from quviz.lab1d.catalog import (
    QUERY_PARAMETERS,
    Experiment,
    ParameterValue,
    experiment,
    parse_values,
)
from quviz.lab1d.models import OneDEvolutionPayload, OneDExperiment, OneDStationaryPayload

router = APIRouter(
    prefix="/api/one-d",
    tags=["QuViz 1D"],
    responses={
        422: {
            "description": "请求参数或数值计算被拒绝",
            "content": {
                "application/json": {
                    "schema": {
                        "type": "object",
                        "required": ["detail"],
                        "properties": {"detail": {"type": "string"}},
                    }
                }
            },
        }
    },
)

#: Interior points summed over every tridiagonal solve of one stationary request.
STATIONARY_WORK_LIMIT: Final = 400_000
#: Grid points times time steps of one Crank-Nicolson request.
CRANK_NICOLSON_WORK_LIMIT: Final = 25_000_000
#: FFT grid points and time steps of one split-operator request.
SPLIT_POINT_LIMIT: Final = 4_096
SPLIT_STEP_LIMIT: Final = 20_000

OneDQuery = dict[str, str | None]


def _one_d_query(
    exp: Annotated[
        str | None, Query(description="实验 id（见 /api/one-d/catalog），查询串的第一个参数")
    ] = None,
    width: Annotated[str | None, Query(description="无限深势阱的阱宽或势垒宽度（bohr）")] = None,
    dx: Annotated[str | None, Query(description="网格间距 Δx（bohr），取目录中的可选值")] = None,
    omega: Annotated[str | None, Query(description="谐振子角频率 ω（hartree）")] = None,
    box: Annotated[str | None, Query(description="计算盒半宽 X（bohr）")] = None,
    depth: Annotated[str | None, Query(description="阱深 V₀（hartree）")] = None,
    halfwidth: Annotated[str | None, Query(description="有限深势阱半宽 a（bohr）")] = None,
    sep: Annotated[str | None, Query(description="双势阱间隔 b（bohr）")] = None,
    basis: Annotated[str | None, Query(description="环的基：complex 或 real")] = None,
    states: Annotated[str | None, Query(description="阱中叠加的能级：1、1-2 或 1-3")] = None,
    k: Annotated[str | None, Query(description="载波波数 k₀（bohr⁻¹）")] = None,
    x0: Annotated[str | None, Query(description="相干态初始位移 x₀（bohr）")] = None,
    scheme: Annotated[
        str | None, Query(description="时间推进格式：crank-nicolson 或 split-operator")
    ] = None,
    substeps: Annotated[str | None, Query(description="每帧时间步数")] = None,
    height: Annotated[str | None, Query(description="势垒高度 V₀（hartree）")] = None,
    energy: Annotated[str | None, Query(description="载波能量 ε₀ = k₀²/2（hartree）")] = None,
) -> OneDQuery:
    """Every query name of the three routes, ``exp`` first, all optional strings."""

    return {
        "exp": exp,
        "width": width,
        "dx": dx,
        "omega": omega,
        "box": box,
        "depth": depth,
        "halfwidth": halfwidth,
        "sep": sep,
        "basis": basis,
        "states": states,
        "k": k,
        "x0": x0,
        "scheme": scheme,
        "substeps": substeps,
        "height": height,
        "energy": energy,
    }


def _refuse(detail: str) -> HTTPException:
    return HTTPException(status_code=422, detail=detail)


def enforce_workload(operation: str, cost: int, limit: int, unit: str) -> None:
    """Refuse a request whose work exceeds ``limit`` before any solve starts."""

    if cost > limit:
        raise _refuse(f"{operation}的计算量为 {cost} {unit}，上限为 {limit} {unit}")


def _parse(
    request: Request, query: OneDQuery, kind: Literal["stationary", "evolution"]
) -> tuple[Experiment, dict[str, ParameterValue]]:
    for key in request.query_params:
        if len(request.query_params.getlist(key)) > 1:
            raise _refuse(f"参数 {key} 重复出现")
        if key != "exp" and key not in QUERY_PARAMETERS:
            raise _refuse(f"未知参数 {key}")
    experiment_id = query["exp"]
    if not experiment_id:
        raise _refuse("缺少实验参数 exp")
    try:
        chosen = experiment(experiment_id)
    except ValueError as exc:
        raise _refuse(str(exc)) from exc
    if chosen.kind != kind:
        other = "/api/one-d/evolution" if chosen.kind == "evolution" else "/api/one-d/stationary"
        raise _refuse(
            f"实验 {chosen.id} 是{'演化' if chosen.kind == 'evolution' else '定态'}实验，请改用 {other}"
        )
    raw = {name: text for name, text in query.items() if name != "exp"}
    try:
        return chosen, parse_values(chosen, raw)
    except ValueError as exc:
        raise _refuse(str(exc)) from exc


@router.get("/catalog")
def one_d_catalog(request: Request) -> list[OneDExperiment]:
    """The eleven experiments: parameters, live lattices, static values, views, demos."""

    for key in request.query_params:
        raise _refuse(f"一维实验目录不接受参数 {key}")
    return catalog_models()


@router.get("/stationary")
def one_d_stationary(
    request: Request, query: Annotated[OneDQuery, Depends(_one_d_query)]
) -> OneDStationaryPayload:
    """Levels, the dx/dx/2/dx/4 ladder, the box estimate and every verdict of one setting."""

    chosen, values = _parse(request, query, "stationary")
    try:
        cost = stationary_workload(chosen.id, values)
        enforce_workload("一维定态请求", cost, STATIONARY_WORK_LIMIT, "个内点")
        return build_stationary(chosen.id, values)
    except _SCIENTIFIC_REQUEST_ERRORS as exc:
        raise _refuse(f"一维计算被拒绝：{exc}") from exc


@router.get("/evolution")
def one_d_evolution(
    request: Request, query: Annotated[OneDQuery, Depends(_one_d_query)]
) -> OneDEvolutionPayload:
    """All 121 frames of one setting, with per-frame diagnostics and verdicts."""

    chosen, values = _parse(request, query, "evolution")
    try:
        work = evolution_workload(chosen.id, values)
        if work.scheme == "crank-nicolson":
            enforce_workload(
                "一维 Crank–Nicolson 演化请求",
                work.points * work.steps,
                CRANK_NICOLSON_WORK_LIMIT,
                "点·步",
            )
        else:
            enforce_workload("一维分裂算符演化请求的网格", work.points, SPLIT_POINT_LIMIT, "个格点")
            enforce_workload("一维分裂算符演化请求的时间步", work.steps, SPLIT_STEP_LIMIT, "步")
        return build_evolution(chosen.id, values)
    except _SCIENTIFIC_REQUEST_ERRORS as exc:
        raise _refuse(f"一维计算被拒绝：{exc}") from exc
