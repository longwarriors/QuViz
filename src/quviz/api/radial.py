# ruff: noqa: RUF001 -- Chinese refusal text uses full-width punctuation on purpose.
"""HTTP endpoints for the spherical radial laboratory (``/api/radial/*``)."""

from __future__ import annotations

from typing import Annotated, Final

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from quviz.api.routes import _SCIENTIFIC_REQUEST_ERRORS
from quviz.lab_radial.builders import build_radial_stationary, catalog_models, radial_workload
from quviz.lab_radial.catalog import (
    QUERY_PARAMETERS,
    ExperimentSpec,
    ParameterValue,
    experiment,
    parse_values,
)
from quviz.lab_radial.models import RadialExperiment, RadialStationaryPayload

router = APIRouter(
    prefix="/api/radial",
    tags=["QuViz Radial"],
    responses={
        422: {
            "description": "请求参数或径向数值计算被拒绝",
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

RADIAL_WORK_LIMIT: Final = 50_000

RadialQuery = dict[str, str | None]


def _radial_query(
    exp: Annotated[str | None, Query(description="径向实验 id（见 /api/radial/catalog）")] = None,
    z: Annotated[str | None, Query(description="核电荷 Z")] = None,
    ell: Annotated[str | None, Query(description="角动量量子数 ℓ")] = None,
    mu: Annotated[str | None, Query(description="Yukawa 屏蔽参数 μ（bohr⁻¹）")] = None,
    depth: Annotated[str | None, Query(description="球形势阱深度 V₀（hartree）")] = None,
    radius: Annotated[str | None, Query(description="球形势阱半径 a（bohr）")] = None,
    rmax: Annotated[str | None, Query(description="径向截断半径 r_max（bohr）")] = None,
    points: Annotated[str | None, Query(description="径向网格内点数 N")] = None,
) -> RadialQuery:
    return {
        "exp": exp,
        "z": z,
        "ell": ell,
        "mu": mu,
        "depth": depth,
        "radius": radius,
        "rmax": rmax,
        "points": points,
    }


def _refuse(detail: str) -> HTTPException:
    return HTTPException(status_code=422, detail=detail)


def _parse(
    request: Request, query: RadialQuery
) -> tuple[ExperimentSpec, dict[str, ParameterValue]]:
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
    raw = {name: text for name, text in query.items() if name != "exp"}
    try:
        return chosen, parse_values(chosen, raw)
    except ValueError as exc:
        raise _refuse(str(exc)) from exc


@router.get("/catalog")
def radial_catalog(request: Request) -> list[RadialExperiment]:
    """The three spherical radial experiments and their parameter lattices."""

    for key in request.query_params:
        raise _refuse(f"径向实验目录不接受参数 {key}")
    return catalog_models()


@router.get("/stationary")
def radial_stationary(
    request: Request, query: Annotated[RadialQuery, Depends(_radial_query)]
) -> RadialStationaryPayload:
    """Radial eigenstates, effective potential, convergence ladder and diagnostics."""

    chosen, values = _parse(request, query)
    try:
        cost = radial_workload(chosen.id, values)
        if cost > RADIAL_WORK_LIMIT:
            raise _refuse(
                f"径向定态请求的计算量为 {cost} 个内点，上限为 {RADIAL_WORK_LIMIT} 个内点"
            )
        return build_radial_stationary(chosen.id, values)
    except _SCIENTIFIC_REQUEST_ERRORS as exc:
        raise _refuse(f"径向计算被拒绝：{exc}") from exc
