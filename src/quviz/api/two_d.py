# ruff: noqa: RUF001 -- Chinese refusal text uses full-width punctuation on purpose.
"""HTTP endpoints for the two-dimensional quantum lab (``/api/two-d/*``)."""

from __future__ import annotations

from typing import Annotated, Final, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import Response

from quviz.api.routes import _SCIENTIFIC_REQUEST_ERRORS
from quviz.lab2d.binary import QV2D_FORMAT_HEADER, QV2D_MEDIA_TYPE
from quviz.lab2d.builders import (
    build_two_d_evolution,
    build_two_d_field,
    build_two_d_stationary,
    catalog_models,
    two_d_workload,
)
from quviz.lab2d.catalog import (
    QUERY_PARAMETERS,
    ExperimentSpec,
    ParameterValue,
    experiment,
    parse_values,
)
from quviz.lab2d.models import TwoDEvolutionPayload, TwoDExperiment, TwoDStationaryPayload

router = APIRouter(
    prefix="/api/two-d",
    tags=["QuViz 2D"],
    responses={
        422: {
            "description": "请求参数或二维数值计算被拒绝",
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

TWO_D_STATIONARY_POINTS_LIMIT: Final = 16_384
TWO_D_EVOLUTION_WORK_LIMIT: Final = 40_000_000

TwoDQuery = dict[str, str | None]


def _two_d_query(
    exp: Annotated[str | None, Query(description="二维实验 id（见 /api/two-d/catalog）")] = None,
    ratio: Annotated[str | None, Query(description="二维谐振子频率比 ω_y/ω_x")] = None,
    basis: Annotated[
        str | None, Query(description="二维简并基：angular-momentum 或 parity")
    ] = None,
    kx: Annotated[str | None, Query(description="自由波包 x 方向波数 k_x（bohr⁻¹）")] = None,
    ky: Annotated[str | None, Query(description="自由波包 y 方向波数 k_y（bohr⁻¹）")] = None,
    sep: Annotated[str | None, Query(description="双缝中心间距 d（bohr）")] = None,
    k: Annotated[str | None, Query(description="入射波数 k₀（bohr⁻¹）")] = None,
    cap: Annotated[str | None, Query(description="复吸收边界开关：on 或 off")] = None,
    height: Annotated[str | None, Query(description="圆形势垒高度 V₀（hartree）")] = None,
    radius: Annotated[str | None, Query(description="圆形势垒半径 R（bohr）")] = None,
    grid: Annotated[str | None, Query(description="二维每轴格点数 N")] = None,
) -> TwoDQuery:
    return {
        "exp": exp,
        "ratio": ratio,
        "basis": basis,
        "kx": kx,
        "ky": ky,
        "sep": sep,
        "k": k,
        "cap": cap,
        "height": height,
        "radius": radius,
        "grid": grid,
    }


def _refuse(detail: str) -> HTTPException:
    return HTTPException(status_code=422, detail=detail)


def _parse(
    request: Request, query: TwoDQuery, kind: Literal["stationary", "evolution", "any"]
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
    if kind != "any" and chosen.kind != kind:
        other = "/api/two-d/evolution" if chosen.kind == "evolution" else "/api/two-d/stationary"
        raise _refuse(
            f"实验 {chosen.id} 是{'演化' if chosen.kind == 'evolution' else '定态'}实验，请改用 {other}"
        )
    raw = {name: text for name, text in query.items() if name != "exp"}
    try:
        return chosen, parse_values(chosen, raw)
    except ValueError as exc:
        raise _refuse(str(exc)) from exc


def _enforce_workload(chosen: ExperimentSpec, values: dict[str, ParameterValue]) -> None:
    cost = two_d_workload(chosen.id, values)
    if chosen.kind == "stationary":
        if cost.points > TWO_D_STATIONARY_POINTS_LIMIT:
            raise _refuse(
                f"二维定态请求网格为 {cost.points} 个格点，上限为 {TWO_D_STATIONARY_POINTS_LIMIT} 个格点"
            )
    else:
        work = cost.points * cost.steps
        if work > TWO_D_EVOLUTION_WORK_LIMIT:
            raise _refuse(
                f"二维演化请求的计算量为 {work} 点·步，上限为 {TWO_D_EVOLUTION_WORK_LIMIT} 点·步"
            )


@router.get("/catalog")
def two_d_catalog(request: Request) -> list[TwoDExperiment]:
    """The four two-dimensional experiments and their parameter lattices."""

    for key in request.query_params:
        raise _refuse(f"二维实验目录不接受参数 {key}")
    return catalog_models()


@router.get("/stationary")
def two_d_stationary(
    request: Request, query: Annotated[TwoDQuery, Depends(_two_d_query)]
) -> TwoDStationaryPayload:
    """2D stationary energies, symmetry labels, and paired QV2D/1 field reference."""

    chosen, values = _parse(request, query, "stationary")
    try:
        _enforce_workload(chosen, values)
        return build_two_d_stationary(chosen.id, values)
    except _SCIENTIFIC_REQUEST_ERRORS as exc:
        raise _refuse(f"二维定态计算被拒绝：{exc}") from exc


@router.get("/evolution")
def two_d_evolution(
    request: Request, query: Annotated[TwoDQuery, Depends(_two_d_query)]
) -> TwoDEvolutionPayload:
    """2D Strang FFT evolution ledger, screen interference, and paired QV2D/1 field reference."""

    chosen, values = _parse(request, query, "evolution")
    try:
        _enforce_workload(chosen, values)
        return build_two_d_evolution(chosen.id, values)
    except _SCIENTIFIC_REQUEST_ERRORS as exc:
        raise _refuse(f"二维演化计算被拒绝：{exc}") from exc


@router.get(
    "/field",
    response_class=Response,
    responses={
        200: {
            "description": "QV2D/1 紧凑二进制二维概率密度、相位与概率流场",
            "content": {
                QV2D_MEDIA_TYPE: {
                    "schema": {"type": "string", "format": "binary"},
                }
            },
        }
    },
)
def two_d_field(request: Request, query: Annotated[TwoDQuery, Depends(_two_d_query)]) -> Response:
    """Compact ``QV2D/1`` binary stream for any 2D stationary or evolution setting."""

    chosen, values = _parse(request, query, "any")
    try:
        _enforce_workload(chosen, values)
        payload, frames, nx, ny = build_two_d_field(chosen.id, values)
        return Response(
            content=payload,
            media_type=QV2D_MEDIA_TYPE,
            headers={
                "X-QuViz-Format": QV2D_FORMAT_HEADER,
                "X-QuViz-Frames": str(frames),
                "X-QuViz-Grid": f"{nx}x{ny}",
            },
        )
    except _SCIENTIFIC_REQUEST_ERRORS as exc:
        raise _refuse(f"二维场二进制导出被拒绝：{exc}") from exc
