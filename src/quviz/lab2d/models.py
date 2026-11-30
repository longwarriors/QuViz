"""Pydantic payload contract for the two-dimensional quantum lab (``/api/two-d/*``)."""

from __future__ import annotations

from collections.abc import Sized
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, model_validator

TwoDWarningId = Literal[
    "cap_disabled",
    "backflow",
    "absorption_balance",
    "energy_drift",
    "degeneracy",
]
TwoDKind = Literal["stationary", "evolution"]


def _same_length(location: str, values: Sized | None, expected: int) -> None:
    if values is not None and len(values) != expected:
        raise ValueError(f"{location} has {len(values)} entries, expected {expected}")


class _Strict(BaseModel):
    model_config = ConfigDict(
        extra="forbid", allow_inf_nan=False, json_schema_serialization_defaults_required=True
    )


class TwoDParameterValue(_Strict):
    id: str
    value: float | str


class TwoDParameter(_Strict):
    id: str
    label: str
    unit: str | None
    kind: Literal["number", "choice"]
    default: float | str
    live_choices: list[float | str]
    static_values: list[float | str]


class TwoDExperiment(_Strict):
    """One entry of ``GET /api/two-d/catalog``."""

    id: str
    kind: TwoDKind
    chapter: int
    title: str
    summary: str
    parameters: list[TwoDParameter]
    state_count: int | None
    frame_count: int | None


class TwoDWarning(_Strict):
    id: TwoDWarningId
    text: str


class TwoDUnits(_Strict):
    length: Literal["bohr"] = "bohr"
    energy: Literal["hartree"] = "hartree"
    time: Literal["hbar/hartree"] = "hbar/hartree"
    density: Literal["bohr^-2"] = "bohr^-2"
    particle: Literal["electron"] = "electron"


class TwoDGridMeta(_Strict):
    x_min_bohr: float
    x_max_bohr: float
    y_min_bohr: float
    y_max_bohr: float
    nx: int
    ny: int
    dx_bohr: float
    dy_bohr: float
    cap_width_bohr: float | None
    current_nx: int
    current_ny: int


class TwoDGeometryOverlay(_Strict):
    """Optional geometric features drawn over the 2D density canvas (slits, disk barrier, screen)."""

    kind: Literal["none", "double-slit", "disk-barrier"]
    wall_x_bohr: float | None
    wall_thickness_bohr: float | None
    slit_centers_y_bohr: list[float] | None
    slit_half_width_bohr: float | None
    screen_x_bohr: float | None
    disk_center_xy_bohr: list[float] | None
    disk_radius_bohr: float | None


class TwoDStationaryState(_Strict):
    index: int
    energy_hartree: float
    reference_energy_hartree: float | None
    label: str
    lz_expectation: float
    parity_x: int | None
    parity_y: int | None


class TwoDStationaryPayload(_Strict):
    """Metadata payload of ``GET /api/two-d/stationary`` paired with ``/api/two-d/field``."""

    experiment: str
    title: str
    parameters: list[TwoDParameterValue]
    units: TwoDUnits
    symmetry_basis: Literal["angular_momentum", "parity"]
    grid: TwoDGridMeta
    states: list[TwoDStationaryState]
    orthonormality_error: float
    field_request: str
    warnings: list[TwoDWarning]


class TwoDScreenInterference(_Strict):
    """Time-integrated flux on a 2D detector screen with single-slit classical comparison."""

    screen_x_bohr: float
    y_bohr: list[float]
    double_slit_flux: list[float]
    single_slit_sum_flux: list[float] | None
    interference_contrast: float | None
    fringe_spacing_bohr: float | None
    fraunhofer_spacing_bohr: float | None
    visibility: float | None

    @model_validator(mode="after")
    def _check_lengths(self) -> Self:
        n = len(self.y_bohr)
        _same_length("double_slit_flux", self.double_slit_flux, n)
        _same_length("single_slit_sum_flux", self.single_slit_sum_flux, n)
        return self


class TwoDEvolutionPayload(_Strict):
    """Metadata, conservation ledger, and screen flux of ``GET /api/two-d/evolution``."""

    experiment: str
    title: str
    parameters: list[TwoDParameterValue]
    units: TwoDUnits
    grid: TwoDGridMeta
    overlay: TwoDGeometryOverlay
    dt_au: float
    steps: int
    times_au: list[float]
    norm_series: list[float]
    absorbed_series: list[float]
    mean_x_bohr: list[float]
    mean_y_bohr: list[float]
    sigma_x_bohr: list[float]
    sigma_y_bohr: list[float]
    max_balance_error: float
    energy0_hartree: float
    energy_drift: float | None
    backflow_ratio: float
    screen: TwoDScreenInterference | None
    field_request: str
    warnings: list[TwoDWarning]

    @model_validator(mode="after")
    def _check_frames(self) -> Self:
        n = len(self.times_au)
        if n < 2:
            raise ValueError("times_au must have at least 2 frames")
        _same_length("norm_series", self.norm_series, n)
        _same_length("absorbed_series", self.absorbed_series, n)
        _same_length("mean_x_bohr", self.mean_x_bohr, n)
        _same_length("mean_y_bohr", self.mean_y_bohr, n)
        _same_length("sigma_x_bohr", self.sigma_x_bohr, n)
        _same_length("sigma_y_bohr", self.sigma_y_bohr, n)
        return self
