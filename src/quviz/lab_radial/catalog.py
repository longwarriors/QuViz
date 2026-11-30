# ruff: noqa: RUF001 -- Chinese UI titles and refusal messages use full-width punctuation.
"""Catalogue and query parser for the spherical radial laboratory."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final, Literal

from quviz.lab_radial.models import RadialExperiment, RadialParameter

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

    def to_model(self) -> RadialParameter:
        return RadialParameter(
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
    chapter: int
    title: str
    summary: str
    parameters: tuple[ParameterSpec, ...]
    level_count: int

    def to_model(self) -> RadialExperiment:
        return RadialExperiment(
            id=self.id,
            chapter=self.chapter,
            title=self.title,
            summary=self.summary,
            parameters=[p.to_model() for p in self.parameters],
            level_count=self.level_count,
        )


EXPERIMENTS: Final[tuple[ExperimentSpec, ...]] = (
    ExperimentSpec(
        id="coulomb",
        chapter=20,
        title="裸库仑势与氢样径向态",
        summary="指数径向坐标映射无截断求解 −Z/r 径向方程，检验解析能级、径向节点数与 Kato 尖点条件。",
        parameters=(
            ParameterSpec(
                id="z",
                label="核电荷 Z",
                unit=None,
                kind="number",
                default=1.0,
                live_choices=(1.0, 2.0, 3.0),
                static_values=(1.0, 2.0),
            ),
            ParameterSpec(
                id="ell",
                label="角动量量子数 ℓ",
                unit=None,
                kind="number",
                default=0.0,
                live_choices=(0.0, 1.0, 2.0),
                static_values=(0.0, 1.0, 2.0),
            ),
            ParameterSpec(
                id="rmax",
                label="径向截断半径 r_max",
                unit="bohr",
                kind="number",
                default=60.0,
                live_choices=(30.0, 60.0, 100.0),
                static_values=(60.0,),
            ),
            ParameterSpec(
                id="points",
                label="径向内点数 N",
                unit=None,
                kind="number",
                default=400.0,
                live_choices=(200.0, 400.0, 800.0),
                static_values=(400.0,),
            ),
        ),
        level_count=4,
    ),
    ExperimentSpec(
        id="yukawa",
        chapter=21,
        title="Yukawa 屏蔽势与简并破缺",
        summary="求解屏蔽库仑势 −Z e^{−μr}/r，定量观察 2s/2p 与 3s/3p/3d 偶发简并破缺及高角动量束缚态消失。",
        parameters=(
            ParameterSpec(
                id="z",
                label="核电荷 Z",
                unit=None,
                kind="number",
                default=1.0,
                live_choices=(1.0, 2.0),
                static_values=(1.0,),
            ),
            ParameterSpec(
                id="mu",
                label="屏蔽参数 μ",
                unit="bohr⁻¹",
                kind="number",
                default=0.05,
                live_choices=(0.02, 0.05, 0.1, 0.2),
                static_values=(0.05, 0.1),
            ),
            ParameterSpec(
                id="ell",
                label="角动量量子数 ℓ",
                unit=None,
                kind="number",
                default=0.0,
                live_choices=(0.0, 1.0, 2.0),
                static_values=(0.0, 1.0, 2.0),
            ),
            ParameterSpec(
                id="rmax",
                label="径向截断半径 r_max",
                unit="bohr",
                kind="number",
                default=60.0,
                live_choices=(40.0, 60.0, 100.0),
                static_values=(60.0,),
            ),
            ParameterSpec(
                id="points",
                label="径向内点数 N",
                unit=None,
                kind="number",
                default=400.0,
                live_choices=(200.0, 400.0, 800.0),
                static_values=(400.0,),
            ),
        ),
        level_count=4,
    ),
    ExperimentSpec(
        id="spherical-well",
        chapter=21,
        title="球形有限深势阱",
        summary="球对称有限深势阱的径向束缚态与箱态分界：ℓ=0 对照解析超越方程 k cot(ka) = −κ，并验证浅阱无束缚态阈值。",
        parameters=(
            ParameterSpec(
                id="depth",
                label="势阱深度 V₀",
                unit="hartree",
                kind="number",
                default=2.0,
                live_choices=(0.2, 1.0, 2.0, 4.0),
                static_values=(0.2, 2.0),
            ),
            ParameterSpec(
                id="radius",
                label="势阱半径 a",
                unit="bohr",
                kind="number",
                default=2.0,
                live_choices=(1.5, 2.0, 3.0),
                static_values=(2.0,),
            ),
            ParameterSpec(
                id="ell",
                label="角动量量子数 ℓ",
                unit=None,
                kind="number",
                default=0.0,
                live_choices=(0.0, 1.0, 2.0),
                static_values=(0.0, 1.0),
            ),
            ParameterSpec(
                id="rmax",
                label="径向截断半径 r_max",
                unit="bohr",
                kind="number",
                default=20.0,
                live_choices=(15.0, 20.0, 30.0),
                static_values=(20.0,),
            ),
            ParameterSpec(
                id="points",
                label="径向内点数 N",
                unit=None,
                kind="number",
                default=400.0,
                live_choices=(200.0, 400.0, 800.0),
                static_values=(400.0,),
            ),
        ),
        level_count=4,
    ),
)

_BY_ID: Final[dict[str, ExperimentSpec]] = {entry.id: entry for entry in EXPERIMENTS}
QUERY_PARAMETERS: Final[frozenset[str]] = frozenset(
    param.id for entry in EXPERIMENTS for param in entry.parameters
)


def experiment(experiment_id: str) -> ExperimentSpec:
    if experiment_id not in _BY_ID:
        raise ValueError(f"未知径向实验 {experiment_id}")
    return _BY_ID[experiment_id]


def parse_values(chosen: ExperimentSpec, raw: dict[str, str | None]) -> dict[str, ParameterValue]:
    allowed_ids = {param.id for param in chosen.parameters}
    for key, text in raw.items():
        if text is not None and key not in allowed_ids:
            raise ValueError(f"径向实验 {chosen.id} 不接受参数 {key}")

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
