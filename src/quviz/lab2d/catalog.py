# ruff: noqa: RUF001 -- Chinese UI titles and refusal messages use full-width punctuation.
"""Catalogue and query parser for the two-dimensional laboratory."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final, Literal

from quviz.lab2d.models import TwoDExperiment, TwoDKind, TwoDParameter

ParameterValue = float | str


@dataclass(frozen=True, slots=True)
class ParameterSpec:
    id: str
    label: str
    unit: str | None
    kind: Literal["number", "choice"]
    default: ParameterValue
    live_choices: tuple[ParameterValue, ...]
    static_values: tuple[ParameterValue, ...]

    def to_model(self) -> TwoDParameter:
        return TwoDParameter(
            id=self.id,
            label=self.label,
            unit=self.unit,
            kind=self.kind,
            default=self.default,
            live_choices=list(self.live_choices),
            static_values=list(self.static_values),
        )


@dataclass(frozen=True, slots=True)
class ExperimentSpec:
    id: str
    kind: TwoDKind
    chapter: int
    title: str
    summary: str
    parameters: tuple[ParameterSpec, ...]
    state_count: int | None
    frame_count: int | None

    def to_model(self) -> TwoDExperiment:
        return TwoDExperiment(
            id=self.id,
            kind=self.kind,
            chapter=self.chapter,
            title=self.title,
            summary=self.summary,
            parameters=[p.to_model() for p in self.parameters],
            state_count=self.state_count,
            frame_count=self.frame_count,
        )


EXPERIMENTS: Final[tuple[ExperimentSpec, ...]] = (
    ExperimentSpec(
        id="harmonic-oscillator",
        kind="stationary",
        chapter=22,
        title="二维谐振子与简并对称基",
        summary="在二维狄利克雷网格上求解各向同性/各向异性谐振子，对比角动量本征基 L_z 与实宇称基 (P_x, P_y)。",
        parameters=(
            ParameterSpec(
                id="ratio",
                label="频率比 ω_y/ω_x",
                unit=None,
                kind="number",
                default=1.0,
                live_choices=(1.0, 1.4),
                static_values=(1.0,),
            ),
            ParameterSpec(
                id="basis",
                label="简并子空间基",
                unit=None,
                kind="choice",
                default="angular-momentum",
                live_choices=("angular-momentum", "parity"),
                static_values=("angular-momentum", "parity"),
            ),
            ParameterSpec(
                id="grid",
                label="每轴格点数 N",
                unit=None,
                kind="number",
                default=48.0,
                live_choices=(40.0, 48.0, 64.0),
                static_values=(48.0,),
            ),
        ),
        state_count=3,
        frame_count=None,
    ),
    ExperimentSpec(
        id="free-packet",
        kind="evolution",
        chapter=19,
        title="二维自由高斯波包扩散",
        summary="二维 Strang FFT 推进自由高斯波包，验证质心直线运动、各向同性展宽、相位波前与概率流矢量场。",
        parameters=(
            ParameterSpec(
                id="kx",
                label="x 方向波数 k_x",
                unit="bohr⁻¹",
                kind="number",
                default=2.0,
                live_choices=(1.5, 2.0, 2.5),
                static_values=(2.0,),
            ),
            ParameterSpec(
                id="ky",
                label="y 方向波数 k_y",
                unit="bohr⁻¹",
                kind="number",
                default=0.0,
                live_choices=(0.0, 1.0),
                static_values=(0.0, 1.0),
            ),
            ParameterSpec(
                id="grid",
                label="每轴格点数 N",
                unit=None,
                kind="number",
                default=128.0,
                live_choices=(96.0, 128.0),
                static_values=(128.0,),
            ),
        ),
        state_count=None,
        frame_count=61,
    ),
    ExperimentSpec(
        id="double-slit",
        kind="evolution",
        chapter=23,
        title="二维双缝干涉与复吸收边界",
        summary="平面入射高斯波包穿过双缝并由四周 CAP 吸收，记录探测屏时间积分法向通量，并与单缝经典和直接对比。",
        parameters=(
            ParameterSpec(
                id="sep",
                label="双缝中心间距 d",
                unit="bohr",
                kind="number",
                default=4.0,
                live_choices=(3.5, 4.0, 5.0),
                static_values=(4.0,),
            ),
            ParameterSpec(
                id="k",
                label="入射波数 k₀",
                unit="bohr⁻¹",
                kind="number",
                default=3.5,
                live_choices=(3.0, 3.5, 4.0),
                static_values=(3.5,),
            ),
            ParameterSpec(
                id="cap",
                label="复吸收边界 CAP",
                unit=None,
                kind="choice",
                default="on",
                live_choices=("on", "off"),
                static_values=("on", "off"),
            ),
            ParameterSpec(
                id="grid",
                label="每轴格点数 N",
                unit=None,
                kind="number",
                default=128.0,
                live_choices=(128.0, 192.0),
                static_values=(128.0,),
            ),
        ),
        state_count=None,
        frame_count=61,
    ),
    ExperimentSpec(
        id="barrier-scattering",
        kind="evolution",
        chapter=24,
        title="二维圆盘势垒散射与绕射",
        summary="高斯波包入射二维光滑圆形排斥势垒，观察反射波、前向阴影绕射、概率流分流与 CAP 吸收守恒账本。",
        parameters=(
            ParameterSpec(
                id="height",
                label="势垒高度 V₀",
                unit="hartree",
                kind="number",
                default=4.0,
                live_choices=(2.0, 4.0, 8.0),
                static_values=(2.0, 8.0),
            ),
            ParameterSpec(
                id="radius",
                label="圆盘半径 R",
                unit="bohr",
                kind="number",
                default=2.0,
                live_choices=(1.5, 2.0, 2.5),
                static_values=(2.0,),
            ),
            ParameterSpec(
                id="k",
                label="入射波数 k₀",
                unit="bohr⁻¹",
                kind="number",
                default=3.0,
                live_choices=(2.5, 3.0, 3.5),
                static_values=(3.0,),
            ),
            ParameterSpec(
                id="grid",
                label="每轴格点数 N",
                unit=None,
                kind="number",
                default=128.0,
                live_choices=(96.0, 128.0),
                static_values=(128.0,),
            ),
        ),
        state_count=None,
        frame_count=61,
    ),
)

_BY_ID: Final[dict[str, ExperimentSpec]] = {entry.id: entry for entry in EXPERIMENTS}
QUERY_PARAMETERS: Final[frozenset[str]] = frozenset(
    param.id for entry in EXPERIMENTS for param in entry.parameters
)


def experiment(experiment_id: str) -> ExperimentSpec:
    if experiment_id not in _BY_ID:
        raise ValueError(f"未知二维实验 {experiment_id}")
    return _BY_ID[experiment_id]


def parse_values(chosen: ExperimentSpec, raw: dict[str, str | None]) -> dict[str, ParameterValue]:
    allowed_ids = {param.id for param in chosen.parameters}
    for key, text in raw.items():
        if text is not None and key not in allowed_ids:
            raise ValueError(f"二维实验 {chosen.id} 不接受参数 {key}")

    parsed: dict[str, ParameterValue] = {}
    for param in chosen.parameters:
        text = raw.get(param.id)
        if text is None:
            parsed[param.id] = param.default
            continue
        if param.kind == "choice":
            if text not in param.live_choices:
                allowed = "、".join(str(v) for v in param.live_choices)
                raise ValueError(f"参数 {param.id} 必须取自 {allowed}")
            parsed[param.id] = text
        else:
            try:
                num = float(text)
            except ValueError as exc:
                raise ValueError(f"参数 {param.id} 必须是有限实数") from exc
            matched = next(
                (
                    float(opt)
                    for opt in param.live_choices
                    if isinstance(opt, (int, float)) and abs(float(opt) - num) <= 1e-12
                ),
                None,
            )
            if matched is None:
                allowed = "、".join(str(v) for v in param.live_choices)
                raise ValueError(f"参数 {param.id} 必须取自 {allowed}")
            parsed[param.id] = matched
    return parsed
