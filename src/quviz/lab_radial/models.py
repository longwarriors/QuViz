"""Pydantic payload contract for the spherical radial lab (``/api/radial/*``)."""

from __future__ import annotations

from collections.abc import Sized
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, model_validator

RadialWarningId = Literal["resolution", "box", "unbound_state", "cusp", "no_bound_state"]
RadialClassification = Literal["bound", "box"]
RadialMapping = Literal["exponential", "quadratic", "uniform"]
RadialReferenceKind = Literal["解析解", "超越方程的根", "Richardson 外推", "无"]


def _same_length(location: str, values: Sized | None, expected: int) -> None:
    if values is not None and len(values) != expected:
        raise ValueError(f"{location} has {len(values)} entries, expected {expected}")


class _Strict(BaseModel):
    model_config = ConfigDict(
        extra="forbid", allow_inf_nan=False, json_schema_serialization_defaults_required=True
    )


class RadialParameterValue(_Strict):
    """One ``{id, value}`` pair in catalogue order."""

    id: str
    value: float | str


class RadialParameter(_Strict):
    """One selectable parameter in the radial experiment catalogue."""

    id: str
    label: str
    unit: str | None
    kind: Literal["number", "choice"]
    default: float | str
    live_choices: list[float | str]
    static_values: list[float | str]


class RadialExperiment(_Strict):
    """One entry of ``GET /api/radial/catalog``."""

    id: str
    chapter: int
    title: str
    summary: str
    parameters: list[RadialParameter]
    level_count: int


class RadialWarning(_Strict):
    """Server-side numerical or physical warning for a radial solve."""

    id: RadialWarningId
    text: str


class RadialUnits(_Strict):
    """Electron atomic units (hbar = m_e = 1)."""

    length: Literal["bohr"] = "bohr"
    energy: Literal["hartree"] = "hartree"
    reduced_wavefunction: Literal["bohr^-1/2"] = "bohr^-1/2"
    radial_density: Literal["bohr^-1"] = "bohr^-1"
    particle: Literal["electron"] = "electron"


class RadialLevel(_Strict):
    """One radial eigenstate u_{n,ell}(r) = r R_{n,ell}(r) with diagnostics."""

    k: int
    n_effective: int
    ell: int
    label: str
    energy_hartree: float
    reference_energy_hartree: float | None
    reference_kind: RadialReferenceKind
    energy_error_hartree: float | None
    classification: RadialClassification
    node_count: int
    kato_cusp_ratio: float | None
    kato_cusp_error: float | None
    mean_r_bohr: float
    mean_r2_bohr2: float
    u_values: list[float]
    radial_density: list[float]


class RadialConvergenceRow(_Strict):
    """One grid point of the N/2 -> N -> 2N refinement ladder for the lowest level."""

    points: int
    energy_hartree: float
    error_hartree: float | None
    observed_order: float | None


class RadialStationaryPayload(_Strict):
    """Response payload of ``GET /api/radial/stationary``."""

    experiment: str
    title: str
    parameters: list[RadialParameterValue]
    units: RadialUnits
    mapping: RadialMapping
    r_max_bohr: float
    points: int
    ell: int
    r_bohr: list[float]
    potential_hartree: list[float]
    effective_potential_hartree: list[float]
    levels: list[RadialLevel]
    convergence: list[RadialConvergenceRow]
    richardson_energy_hartree: float | None
    observed_order: float | None
    box_error_hartree: float
    orthonormality_error: float
    bound_count: int
    warnings: list[RadialWarning]

    @model_validator(mode="after")
    def _check_lengths(self) -> Self:
        n_disp = len(self.r_bohr)
        if n_disp < 2:
            raise ValueError("r_bohr must contain at least 2 points")
        _same_length("potential_hartree", self.potential_hartree, n_disp)
        _same_length("effective_potential_hartree", self.effective_potential_hartree, n_disp)
        for level in self.levels:
            _same_length(f"level {level.label}.u_values", level.u_values, n_disp)
            _same_length(f"level {level.label}.radial_density", level.radial_density, n_disp)
        return self
