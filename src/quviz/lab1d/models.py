"""Pydantic payload contract of the one-dimensional lab (``/api/one-d/*``).

Every field is always present; an absent value is ``null``, never an omitted
key (routes never use ``response_model_exclude_none``). Collections with an
order are arrays: the parameter echo is ``[{id, value}]`` in catalogue order.
Display arrays are rounded to 6 decimals by the builders; diagnostics are not
rounded. NaN and infinity are rejected here, before Starlette's JSON renderer
would refuse them with a 500, and every parallel array is length-checked.
"""

from __future__ import annotations

from collections.abc import Sized
from typing import Final, Literal, Self

from pydantic import BaseModel, ConfigDict, model_validator

FRAMES: Final = 121
MAXIMUM_DISPLAY_POINTS: Final = 1024
MAXIMUM_HEADLINES: Final = 3

WarningId = Literal[
    "resolution", "box", "wall", "time_step", "split_energy", "order", "near_degenerate"
]
MetricState = Literal["ok", "warn", "error", "info"]
MetricScope = Literal["level", "run", "frame"]
ReferenceKind = Literal[
    "解析解",
    "离散精确谱",
    "超越方程的根",
    "Richardson 外推",
    "动量平均透射率",
    "两能级公式",
    "周期化解析解",
    "无",
]
WallKind = Literal["physical", "computational", "periodic"]
Boundary = Literal["dirichlet", "periodic"]
Scheme = Literal["crank-nicolson", "split-operator"]


def _same_length(location: str, values: Sized | None, expected: int) -> None:
    if values is not None and len(values) != expected:
        raise ValueError(f"{location} has {len(values)} entries, expected {expected}")


class _Strict(BaseModel):
    model_config = ConfigDict(
        extra="forbid", allow_inf_nan=False, json_schema_serialization_defaults_required=True
    )


class OneDParameterValue(_Strict):
    """One ``{id, value}`` pair of an ordered parameter echo."""

    id: str
    value: float | str


class OneDParameter(_Strict):
    """One catalogue parameter: a number lattice or a list of choices."""

    id: str
    label: str
    unit: str | None
    kind: Literal["number", "choice"]
    default: float | str
    live_min: float | None
    live_max: float | None
    live_step: float | None
    live_choices: list[float | str] | None
    static_values: list[float | str]


class OneDDeliberateDemo(_Strict):
    """A static combination whose warnings are intended, with the reason."""

    combination: list[OneDParameterValue]
    warning_ids: list[WarningId]
    note: str


class OneDExperiment(_Strict):
    """One entry of ``GET /api/one-d/catalog``."""

    id: str
    kind: Literal["stationary", "evolution"]
    chapter: int
    title: str
    summary: str
    parameters: list[OneDParameter]
    views: list[str]
    default_view: str
    overlays: list[str]
    headline_metric_ids: dict[str, list[str]]
    level_count: int | None
    frame_count: int | None
    deliberate_demos: list[OneDDeliberateDemo]


class OneDWarning(_Strict):
    """A server verdict shown verbatim (JSON shape ``Warning`` in the contracts)."""

    id: WarningId
    text: str


class Metric(_Strict):
    """A number the stage, the trust card or a caption can quote, with its evidence."""

    id: str
    label: str
    unit: str | None
    value: float
    reference: float | None
    reference_kind: ReferenceKind
    error: float | None
    threshold: float | None
    state: MetricState
    scope: MetricScope


class Series(_Strict):
    """One per-frame curve (121 values), optionally with its reference curve."""

    id: str
    label: str
    unit: str | None
    scale: Literal["linear", "log"]
    values: list[float]
    reference_values: list[float] | None
    reference_kind: ReferenceKind
    threshold: float | None

    @model_validator(mode="after")
    def _frames(self) -> Self:
        _same_length(f"series {self.id}.values", self.values, FRAMES)
        _same_length(
            f"series {self.id}.reference_values",
            self.reference_values,
            FRAMES,
        )
        return self


class OneDUnits(_Strict):
    """Electron atomic units (hbar = m_e = 1), stated in every payload."""

    length: Literal["bohr"] = "bohr"
    energy: Literal["hartree"] = "hartree"
    time: Literal["hbar/hartree"] = "hbar/hartree"
    wavefunction: Literal["bohr^-1/2"] = "bohr^-1/2"
    particle: Literal["electron"] = "electron"


class OneDWalls(_Strict):
    left: WallKind
    right: WallKind


class OneDDeliberateDemoNote(_Strict):
    warning_ids: list[WarningId]
    note: str


class OneDMetadata(_Strict):
    """What was computed, on which grid, with which boundary, sampling and verdicts."""

    experiment: str
    title: str
    parameters: list[OneDParameterValue]
    units: OneDUnits
    boundary: Boundary
    scheme: Scheme | None
    x_min_bohr: float
    x_max_bohr: float
    points: int
    dx_bohr: float
    display_stride: int
    potential_sampling: Literal["point", "cell-average"]
    jumps_on_nodes: bool
    sign_convention: str
    walls: OneDWalls
    references: list[str]
    warnings: list[OneDWarning]
    deliberate_demo: OneDDeliberateDemoNote | None

    @model_validator(mode="after")
    def _grid(self) -> Self:
        if self.x_max_bohr <= self.x_min_bohr:
            raise ValueError("x_max_bohr must exceed x_min_bohr")
        if self.points < 3 or self.display_stride < 1 or self.dx_bohr <= 0:
            raise ValueError("points, display_stride and dx_bohr must be positive")
        return self


class OneDPotentialKnots(_Strict):
    """Exact steps of a piecewise-constant potential (each edge listed twice)."""

    x_bohr: list[float]
    v_hartree: list[float]

    @model_validator(mode="after")
    def _parallel(self) -> Self:
        _same_length("potential_knots.v_hartree", self.v_hartree, len(self.x_bohr))
        return self


class LevelResult(_Strict):
    """One exported stationary state on the display grid."""

    level: int
    label: str
    energy_hartree: float
    psi_real: list[float]
    psi_imag: list[float] | None
    nodes: int | None
    turning_points_bohr: list[float]
    classification: Literal["bound", "box"]
    box_flag: bool
    metrics: list[Metric]

    @model_validator(mode="after")
    def _level(self) -> Self:
        _same_length(f"level {self.level}.psi_imag", self.psi_imag, len(self.psi_real))
        if any(metric.scope != "level" for metric in self.metrics):
            raise ValueError(f"level {self.level} metrics must have scope 'level'")
        return self


class OneDPointSampling(_Strict):
    """The one-sided point-sampled ladder (finite well only), for contrast."""

    energies_hartree: list[list[float]]
    observed_order: list[float | None]

    @model_validator(mode="after")
    def _ladder(self) -> Self:
        _same_length("point_sampling.energies_hartree", self.energies_hartree, 3)
        for row in self.energies_hartree:
            _same_length("point_sampling.energies_hartree[]", row, len(self.observed_order))
        return self


class OneDConvergence(_Strict):
    """The dx, dx/2, dx/4 ladder, Richardson values and observed orders."""

    dx_bohr: list[float]
    energies_hartree: list[list[float]]
    richardson_hartree: list[float]
    grid_error_estimate_hartree: list[float]
    observed_order: list[float | None]
    reference_hartree: list[float | None]
    point_sampling: OneDPointSampling | None

    @model_validator(mode="after")
    def _ladder(self) -> Self:
        count = len(self.richardson_hartree)
        _same_length("convergence.dx_bohr", self.dx_bohr, 3)
        _same_length("convergence.energies_hartree", self.energies_hartree, 3)
        for row in self.energies_hartree:
            _same_length("convergence.energies_hartree[]", row, count)
        for name in ("grid_error_estimate_hartree", "observed_order", "reference_hartree"):
            _same_length(f"convergence.{name}", getattr(self, name), count)
        if self.point_sampling is not None:
            _same_length(
                "convergence.point_sampling.observed_order",
                self.point_sampling.observed_order,
                count,
            )
        return self


class OneDBoxEstimate(_Strict):
    """E_R(X) - E_R(2X) per level (spec D22), with the below-precision flags."""

    x_min_doubled_bohr: float
    x_max_doubled_bohr: float
    box_error_estimate_hartree: list[float]
    below_precision: list[bool]

    @model_validator(mode="after")
    def _parallel(self) -> Self:
        _same_length(
            "box.below_precision",
            self.below_precision,
            len(self.box_error_estimate_hartree),
        )
        return self


def _check_common(
    metadata: OneDMetadata,
    x_bohr: list[float],
    potential_hartree: list[float],
    headline_metric_ids: dict[str, list[str]],
    metrics: list[Metric],
    warnings: list[OneDWarning],
) -> None:
    if len(x_bohr) > MAXIMUM_DISPLAY_POINTS:
        raise ValueError(f"x_bohr has {len(x_bohr)} points, above {MAXIMUM_DISPLAY_POINTS}")
    _same_length("potential_hartree", potential_hartree, len(x_bohr))
    if any(len(ids) > MAXIMUM_HEADLINES for ids in headline_metric_ids.values()):
        raise ValueError(f"at most {MAXIMUM_HEADLINES} headline metrics per view")
    if any(metric.scope != "run" for metric in metrics):
        raise ValueError("payload metrics must have scope 'run'")
    if warnings != metadata.warnings:
        raise ValueError("payload warnings must equal metadata.warnings")


class OneDStationaryPayload(_Strict):
    """``GET /api/one-d/stationary``: levels, ladder, box estimate, verdicts."""

    metadata: OneDMetadata
    x_bohr: list[float]
    potential_hartree: list[float]
    potential_knots: OneDPotentialKnots | None
    levels: list[LevelResult]
    convergence: OneDConvergence | None
    box: OneDBoxEstimate | None
    headline_metric_ids: dict[str, list[str]]
    metrics: list[Metric]
    trust: list[Metric]
    warnings: list[OneDWarning]

    @model_validator(mode="after")
    def _consistent(self) -> Self:
        _check_common(
            self.metadata,
            self.x_bohr,
            self.potential_hartree,
            self.headline_metric_ids,
            self.metrics,
            self.warnings,
        )
        if self.metadata.scheme is not None:
            raise ValueError("a stationary payload has no time-stepping scheme")
        count = len(self.levels)
        for index, level in enumerate(self.levels):
            if level.level != index:
                raise ValueError("levels must be numbered consecutively from zero")
            _same_length(f"level {level.level}.psi_real", level.psi_real, len(self.x_bohr))
        if self.convergence is not None:
            _same_length(
                "convergence.richardson_hartree", self.convergence.richardson_hartree, count
            )
        if self.box is not None:
            _same_length(
                "box.box_error_estimate_hartree", self.box.box_error_estimate_hartree, count
            )
        return self


class OneDEvolutionMetadata(OneDMetadata):
    """Stationary metadata plus the time-stepping record (spec D8, D11)."""

    dt_au: float
    substeps_per_frame: int
    steps: int
    duration_au: float
    e_ref_hartree: float
    energy0_hartree: float

    @model_validator(mode="after")
    def _time(self) -> Self:
        if self.scheme is None:
            raise ValueError("an evolution payload names its scheme")
        if self.steps != (FRAMES - 1) * self.substeps_per_frame:
            raise ValueError("steps must equal 120 * substeps_per_frame")
        return self


class OneDEvolutionPayload(_Strict):
    """``GET /api/one-d/evolution``: all 121 frames plus per-frame diagnostics."""

    metadata: OneDEvolutionMetadata
    x_bohr: list[float]
    potential_hartree: list[float]
    potential_knots: OneDPotentialKnots | None
    times_au: list[float]
    psi_real: list[list[float]]
    psi_imag: list[list[float]]
    density_max: float
    series: list[Series]
    first_edge_frame: int | None
    metrics: list[Metric]
    headline_metric_ids: dict[str, list[str]]
    trust: list[Metric]
    warnings: list[OneDWarning]
    reference_density: list[list[float]] | None

    @model_validator(mode="after")
    def _consistent(self) -> Self:
        _check_common(
            self.metadata,
            self.x_bohr,
            self.potential_hartree,
            self.headline_metric_ids,
            self.metrics,
            self.warnings,
        )
        points = len(self.x_bohr)
        _same_length("times_au", self.times_au, FRAMES)
        for name in ("psi_real", "psi_imag", "reference_density"):
            frames = getattr(self, name)
            if frames is None:
                continue
            _same_length(name, frames, FRAMES)
            for frame in frames:
                _same_length(f"{name}[]", frame, points)
        if self.first_edge_frame is not None and not 0 <= self.first_edge_frame < FRAMES:
            raise ValueError("first_edge_frame must index one of the 121 frames")
        return self
