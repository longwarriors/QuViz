# ruff: noqa: RUF001 -- Chinese scientific labels and warnings use full-width punctuation.
"""Deterministic radial lab payload builders with analytic and Richardson references."""

from __future__ import annotations

import math
from functools import lru_cache

import numpy as np
from scipy.optimize import brentq

from quviz.lab_radial.catalog import EXPERIMENTS, ParameterValue, experiment
from quviz.lab_radial.models import (
    RadialConvergenceRow,
    RadialExperiment,
    RadialLevel,
    RadialMapping,
    RadialParameterValue,
    RadialReferenceKind,
    RadialStationaryPayload,
    RadialUnits,
    RadialWarning,
)
from quviz.physics.hydrogenic import hydrogenic_energy_hartree
from quviz.solvers.radial import (
    RadialGrid,
    coulomb_potential,
    radial_box_error,
    radial_eigenstates,
    radial_refine,
    spherical_well_potential,
    yukawa_potential,
)

_ELL_LETTERS = ("s", "p", "d", "f", "g")
_DISPLAY_POINTS = 320


def catalog_models() -> list[RadialExperiment]:
    return [entry.to_model() for entry in EXPERIMENTS]


def radial_workload(experiment_id: str, values: dict[str, ParameterValue]) -> int:
    _ = experiment(experiment_id)
    points = int(float(values["points"]))
    # Refinement ladder solves N/2, N, 2N plus one box check at 1.25*r_max.
    return (points // 2) + points + (2 * points) + points


def _spherical_well_s_roots(depth: float, radius: float, max_roots: int) -> list[float]:
    """Exact s-wave bound energies solving k cot(k a) = -kappa for E in (-V0, 0)."""

    roots: list[float] = []
    if depth <= 0.0 or radius <= 0.0:
        return roots
    k_max = math.sqrt(2.0 * depth)
    # Odd-parity 1D well roots lie in ((m - 1/2) pi / a, m pi / a) for m = 1, 2, ...
    m = 1
    while len(roots) < max_roots:
        lo_k = (m - 0.5) * math.pi / radius + 1e-11
        if lo_k >= k_max:
            break
        hi_k = min(m * math.pi / radius - 1e-11, k_max - 1e-11)
        if hi_k <= lo_k:
            break

        def _f(k_val: float) -> float:
            kappa = math.sqrt(max(2.0 * depth - k_val * k_val, 0.0))
            return k_val / math.tan(k_val * radius) + kappa

        if _f(lo_k) * _f(hi_k) < 0.0:
            root_k = float(brentq(_f, lo_k, hi_k, xtol=1e-13, rtol=1e-13))
            roots.append(0.5 * root_k * root_k - depth)
        m += 1
    return roots


def _round_list(arr: np.ndarray, indices: np.ndarray, decimals: int = 6) -> list[float]:
    return [round(float(arr[i]), decimals) for i in indices]


def _display_indices(n_points: int) -> np.ndarray:
    if n_points <= _DISPLAY_POINTS:
        return np.arange(n_points, dtype=np.int64)
    return np.unique(np.linspace(0, n_points - 1, _DISPLAY_POINTS, dtype=np.int64))


def _state_label(k: int, ell: int) -> str:
    n_eff = k + ell + 1
    letter = _ELL_LETTERS[ell] if ell < len(_ELL_LETTERS) else f"l={ell}"
    return f"{n_eff}{letter}"


@lru_cache(maxsize=64)
def _build_cached(
    experiment_id: str,
    frozen_params: tuple[tuple[str, ParameterValue], ...],
) -> RadialStationaryPayload:
    spec = experiment(experiment_id)
    values = dict(frozen_params)
    ell = int(float(values["ell"]))
    r_max = float(values["rmax"])
    points = int(float(values["points"]))

    mapping: RadialMapping = "uniform" if experiment_id == "spherical-well" else "exponential"
    r0_bohr = 0.1 if experiment_id != "coulomb" else 0.1 / max(float(values["z"]), 1.0)
    grid = RadialGrid(r_max_bohr=r_max, points=points, mapping=mapping, r0_bohr=r0_bohr)

    def _potential_fn(g: RadialGrid) -> np.ndarray:
        if experiment_id == "coulomb":
            return coulomb_potential(g.coordinates, z=float(values["z"]))
        if experiment_id == "yukawa":
            return yukawa_potential(
                g.coordinates, z=float(values["z"]), screening=float(values["mu"])
            )
        return spherical_well_potential(
            g, radius_bohr=float(values["radius"]), depth_hartree=float(values["depth"])
        )

    pot = _potential_fn(grid)
    res = radial_eigenstates(grid, pot, ell=ell, count=spec.level_count)

    # Refinement ladder (N/2 -> N -> 2N) and box-size ledger for the lowest level.
    coarse_grid = RadialGrid(
        r_max_bohr=r_max, points=max(16, (points + 1) // 2 - 1), mapping=mapping, r0_bohr=r0_bohr
    )
    ladder = radial_refine(coarse_grid, _potential_fn, ell=ell, count=1)
    box_res = radial_box_error(coarse_grid, _potential_fn, ell=ell, count=1)
    box_err = abs(float(box_res.box_error_hartree[0]))

    # Analytic reference energies where closed-form or root-found references exist.
    analytic_refs: list[float | None] = [None] * spec.level_count
    if experiment_id == "coulomb":
        z_val = float(values["z"])
        for k in range(spec.level_count):
            analytic_refs[k] = hydrogenic_energy_hartree(k + ell + 1, z=z_val)
    elif experiment_id == "spherical-well" and ell == 0:
        roots = _spherical_well_s_roots(
            float(values["depth"]), float(values["radius"]), spec.level_count
        )
        for k, root_e in enumerate(roots):
            analytic_refs[k] = root_e

    # Effective potential clipped for plotting near r -> 0 (actual solver uses exact pot).
    v_eff = pot + 0.5 * ell * (ell + 1) / (grid.coordinates**2)
    v_clip = np.clip(v_eff, -50.0, 50.0)
    pot_clip = np.clip(pot, -50.0, 50.0)
    idx = _display_indices(grid.points)

    levels: list[RadialLevel] = []
    bound_count = 0
    for k in range(spec.level_count):
        e_val = float(res.energies_hartree[k])
        cls = res.classifications[k]
        if cls == "bound":
            bound_count += 1
        ref_e = analytic_refs[k]
        lvl_ref_kind: RadialReferenceKind
        if experiment_id == "coulomb":
            lvl_ref_kind = "解析解"
        elif experiment_id == "spherical-well" and ell == 0 and ref_e is not None:
            lvl_ref_kind = "超越方程的根"
        elif k == 0 and cls == "bound":
            ref_e = float(ladder.richardson_hartree[0])
            lvl_ref_kind = "Richardson 外推"
        else:
            lvl_ref_kind = "无"

        err_e = abs(e_val - ref_e) if ref_e is not None else None
        cusp = res.kato_cusp_ratios[k]
        cusp_err: float | None = None
        if cusp is not None and experiment_id in ("coulomb", "yukawa"):
            cusp_err = abs(cusp + float(values["z"]))

        u_arr = res.u_states[k]
        rho_arr = u_arr**2
        levels.append(
            RadialLevel(
                k=k,
                n_effective=k + ell + 1,
                ell=ell,
                label=_state_label(k, ell),
                energy_hartree=e_val,
                reference_energy_hartree=ref_e,
                reference_kind=lvl_ref_kind,
                energy_error_hartree=err_e,
                classification=cls,
                node_count=k,
                kato_cusp_ratio=cusp,
                kato_cusp_error=cusp_err,
                mean_r_bohr=float(res.mean_r_bohr[k]),
                mean_r2_bohr2=float(res.mean_r2_bohr2[k]),
                u_values=_round_list(u_arr, idx),
                radial_density=_round_list(rho_arr, idx),
            )
        )

    base_ref = (
        analytic_refs[0] if analytic_refs[0] is not None else float(ladder.richardson_hartree[0])
    )
    stages = (ladder.coarse, ladder.medium, ladder.fine)
    conv_rows = [
        RadialConvergenceRow(
            points=stage.grid.points,
            energy_hartree=float(stage.energies_hartree[0]),
            error_hartree=abs(float(stage.energies_hartree[0]) - base_ref),
            observed_order=(
                float(ladder.observed_order[0])
                if row_idx == 2 and ladder.observed_order[0] is not None
                else None
            ),
        )
        for row_idx, stage in enumerate(stages)
    ]

    warnings: list[RadialWarning] = []
    if bound_count == 0:
        warnings.append(
            RadialWarning(
                id="no_bound_state",
                text="当前参数下不存在负能量束缚态，所列全部为受限于 r_max 的计算箱态（E ≥ 0）。",
            )
        )
    elif bound_count < spec.level_count:
        warnings.append(
            RadialWarning(
                id="unbound_state",
                text=f"仅前 {bound_count} 个能级为束缚态（E < 0），其余为计算盒箱态（依赖 r_max）。",
            )
        )
    if box_err > 1e-4 and bound_count > 0:
        warnings.append(
            RadialWarning(
                id="box",
                text=f"截断半径 r_max={r_max:g} bohr 对基态能量仍有 {box_err:.2e} Ha 盒长偏移，请增大 r_max。",
            )
        )
    if levels[0].energy_error_hartree is not None and levels[0].energy_error_hartree > 1e-3:
        warnings.append(
            RadialWarning(
                id="resolution",
                text=f"当前网格 N={points} 基态误差为 {levels[0].energy_error_hartree:.2e} Ha，可加密径向网格。",
            )
        )
    if (
        levels[0].kato_cusp_error is not None
        and levels[0].kato_cusp_error > 5e-3
        and bound_count > 0
    ):
        warnings.append(
            RadialWarning(
                id="cusp",
                text=f"近核 Kato 尖点误差 {levels[0].kato_cusp_error:.2e} 偏大，请加密网格以解析核尖点。",
            )
        )

    return RadialStationaryPayload(
        experiment=spec.id,
        title=spec.title,
        parameters=[
            RadialParameterValue(id=param.id, value=values[param.id]) for param in spec.parameters
        ],
        units=RadialUnits(),
        mapping=mapping,
        r_max_bohr=r_max,
        points=points,
        ell=ell,
        r_bohr=_round_list(grid.coordinates, idx),
        potential_hartree=_round_list(pot_clip, idx),
        effective_potential_hartree=_round_list(v_clip, idx),
        levels=levels,
        convergence=conv_rows,
        richardson_energy_hartree=float(ladder.richardson_hartree[0]),
        observed_order=(
            float(ladder.observed_order[0]) if ladder.observed_order[0] is not None else None
        ),
        box_error_hartree=box_err,
        orthonormality_error=res.orthonormality_error,
        bound_count=bound_count,
        warnings=warnings,
    )


def build_radial_stationary(
    experiment_id: str, values: dict[str, ParameterValue]
) -> RadialStationaryPayload:
    spec = experiment(experiment_id)
    frozen = tuple((param.id, values[param.id]) for param in spec.parameters)
    return _build_cached(experiment_id, frozen)
