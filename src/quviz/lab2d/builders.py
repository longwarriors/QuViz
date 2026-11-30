# ruff: noqa: RUF001 -- Chinese scientific labels and warnings use full-width punctuation.
"""Deterministic 2D stationary/evolution builders and paired QV2D/1 binary payloads."""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache
from urllib.parse import urlencode

import numpy as np

from quviz.lab2d.binary import encode_field_2d
from quviz.lab2d.catalog import EXPERIMENTS, ParameterValue, experiment
from quviz.lab2d.models import (
    TwoDEvolutionPayload,
    TwoDExperiment,
    TwoDGeometryOverlay,
    TwoDGridMeta,
    TwoDParameterValue,
    TwoDScreenInterference,
    TwoDStationaryPayload,
    TwoDStationaryState,
    TwoDUnits,
    TwoDWarning,
)
from quviz.solvers.cap import PolynomialCapSpec, cap_profile_2d
from quviz.solvers.eigen2d import SymmetryBasis2D, eigenstates_2d, harmonic_potential_2d
from quviz.solvers.grid2d import DirichletGrid2D, PeriodicGrid2D
from quviz.solvers.propagate2d import (
    circular_barrier_potential,
    double_slit_potential,
    gaussian_packet_2d,
    strang_split_2d,
)


@dataclass(frozen=True, slots=True)
class TwoDWorkCost:
    points: int
    steps: int


def catalog_models() -> list[TwoDExperiment]:
    return [entry.to_model() for entry in EXPERIMENTS]


def two_d_workload(experiment_id: str, values: dict[str, ParameterValue]) -> TwoDWorkCost:
    spec = experiment(experiment_id)
    n = int(float(values["grid"]))
    if spec.kind == "stationary":
        return TwoDWorkCost(points=n * n, steps=1)
    if experiment_id == "free-packet":
        return TwoDWorkCost(points=n * n, steps=180)
    if experiment_id == "double-slit":
        steps = 300 if values.get("cap", "on") == "off" else 900  # includes 2 single-slit refs
        return TwoDWorkCost(points=n * n, steps=steps)
    return TwoDWorkCost(points=n * n, steps=240)


def _format_param(val: ParameterValue) -> str:
    if isinstance(val, str):
        return val
    if abs(val - round(val)) <= 1e-12:
        return str(round(val))
    return f"{val:g}"


def _field_request_key(experiment_id: str, frozen: tuple[tuple[str, ParameterValue], ...]) -> str:
    pairs = [("exp", experiment_id), *((k, _format_param(v)) for k, v in frozen)]
    return f"/api/two-d/field?{urlencode(pairs)}"


def _round_list(arr: np.ndarray, decimals: int = 6) -> list[float]:
    return [round(float(v), decimals) for v in arr]


def _stationary_current_2d(
    grid: DirichletGrid2D, states: np.ndarray, stride: int
) -> tuple[np.ndarray, np.ndarray]:
    """Compute coarse probability current (jx, jy) for stationary complex eigenstates."""

    n_states = states.shape[0]
    sample_x = slice(stride // 2, grid.nx, stride)
    sample_y = slice(stride // 2, grid.ny, stride)
    cnx = len(range(*sample_x.indices(grid.nx)))
    cny = len(range(*sample_y.indices(grid.ny)))
    jx_out = np.zeros((n_states, cnx, cny), dtype=np.float64)
    jy_out = np.zeros((n_states, cnx, cny), dtype=np.float64)
    for idx in range(n_states):
        padded = np.pad(states[idx], ((1, 1), (1, 1)), mode="constant")
        d_x = (padded[2:, 1:-1] - padded[:-2, 1:-1]) / (2.0 * grid.dx)
        d_y = (padded[1:-1, 2:] - padded[1:-1, :-2]) / (2.0 * grid.dy)
        jx = np.imag(np.conj(states[idx]) * d_x)
        jy = np.imag(np.conj(states[idx]) * d_y)
        jx_out[idx] = jx[sample_x, sample_y]
        jy_out[idx] = jy[sample_x, sample_y]
    return jx_out, jy_out


@lru_cache(maxsize=24)
def _solve_stationary_bundle(
    experiment_id: str,
    frozen: tuple[tuple[str, ParameterValue], ...],
) -> tuple[TwoDStationaryPayload, bytes]:
    spec = experiment(experiment_id)
    values = dict(frozen)
    n = int(float(values["grid"]))
    ratio = float(values["ratio"])
    basis_str = str(values["basis"])
    symmetry_basis: SymmetryBasis2D = (
        "angular_momentum" if basis_str == "angular-momentum" else "parity"
    )
    count = spec.state_count or 6

    grid = DirichletGrid2D.from_bounds(-6.0, 6.0, -6.0, 6.0, nx=n, ny=n)
    pot = harmonic_potential_2d(grid, omega_x=1.0, omega_y=ratio)
    res = eigenstates_2d(grid, pot, count=count, symmetry_basis=symmetry_basis)

    # Analytic 2D harmonic oscillator energies E_{nx, ny} = (nx + 1/2) + ratio*(ny + 1/2).
    analytic = sorted(
        (nx_i + 0.5) + ratio * (ny_i + 0.5) for nx_i in range(count) for ny_i in range(count)
    )[:count]

    stride = max(1, n // 16)
    jx, jy = _stationary_current_2d(grid, res.states, stride)
    binary = encode_field_2d(res.states, current_x=jx, current_y=jy)

    states = [
        TwoDStationaryState(
            index=i,
            energy_hartree=float(res.energies_hartree[i]),
            reference_energy_hartree=float(analytic[i]),
            label=res.labels[i],
            lz_expectation=float(res.lz_expectations[i]),
            parity_x=res.parity_x[i],
            parity_y=res.parity_y[i],
        )
        for i in range(count)
    ]

    warnings: list[TwoDWarning] = []
    if abs(ratio - 1.0) > 1e-9:
        warnings.append(
            TwoDWarning(
                id="degeneracy",
                text=f"各向异性频率比 ω_y/ω_x = {ratio:g} 已解除各向同性简并，各本征态由能量唯一确定。",
            )
        )

    payload = TwoDStationaryPayload(
        experiment=spec.id,
        title=spec.title,
        parameters=[TwoDParameterValue(id=p.id, value=values[p.id]) for p in spec.parameters],
        units=TwoDUnits(),
        symmetry_basis=symmetry_basis,
        grid=TwoDGridMeta(
            x_min_bohr=-6.0,
            x_max_bohr=6.0,
            y_min_bohr=-6.0,
            y_max_bohr=6.0,
            nx=grid.nx,
            ny=grid.ny,
            dx_bohr=grid.dx,
            dy_bohr=grid.dy,
            cap_width_bohr=None,
            current_nx=int(jx.shape[1]),
            current_ny=int(jx.shape[2]),
        ),
        states=states,
        orthonormality_error=res.orthonormality_error,
        field_request=_field_request_key(spec.id, frozen),
        warnings=warnings,
    )
    return payload, binary


def _measure_double_slit_fringes(
    y: np.ndarray, flux: np.ndarray, *, y_window: float = 8.0
) -> tuple[float | None, float | None]:
    """Estimate central fringe spacing and visibility around y = 0."""

    mask = np.abs(y) <= y_window
    y_sub = y[mask]
    f_sub = np.maximum(flux[mask], 0.0)
    if f_sub.size < 7 or float(np.max(f_sub)) <= 0.0:
        return None, None
    peaks = [
        i
        for i in range(1, f_sub.size - 1)
        if f_sub[i] > f_sub[i - 1]
        and f_sub[i] >= f_sub[i + 1]
        and f_sub[i] > 0.15 * float(np.max(f_sub))
    ]
    if len(peaks) < 2:
        return None, None
    # Pick central peak closest to y = 0 and its nearest neighbor peak.
    center_idx = min(peaks, key=lambda idx: abs(float(y_sub[idx])))
    other_peaks = [p for p in peaks if p != center_idx]
    neighbor_idx = min(other_peaks, key=lambda idx: abs(idx - center_idx))
    lo, hi = min(center_idx, neighbor_idx), max(center_idx, neighbor_idx)
    spacing = abs(float(y_sub[hi] - y_sub[lo]))
    i_max = 0.5 * (float(f_sub[lo]) + float(f_sub[hi]))
    i_min = float(np.min(f_sub[lo : hi + 1]))
    visibility = (i_max - i_min) / (i_max + i_min) if (i_max + i_min) > 0.0 else None
    return spacing, visibility


@lru_cache(maxsize=16)
def _solve_evolution_bundle(
    experiment_id: str,
    frozen: tuple[tuple[str, ParameterValue], ...],
) -> tuple[TwoDEvolutionPayload, bytes]:
    spec = experiment(experiment_id)
    values = dict(frozen)
    n = int(float(values["grid"]))
    frames = spec.frame_count or 61
    warnings: list[TwoDWarning] = []
    screen: TwoDScreenInterference | None = None

    if experiment_id == "free-packet":
        kx = float(values["kx"])
        ky = float(values["ky"])
        grid = PeriodicGrid2D.from_bounds(-14.0, 14.0, -14.0, 14.0, nx=n, ny=n)
        pot = np.zeros(grid.shape, dtype=np.float64)
        psi0 = gaussian_packet_2d(
            grid, x0=-5.0, y0=-2.0 * ky, sigma_x=1.4, sigma_y=1.4, kx0=kx, ky0=ky
        )
        res = strang_split_2d(
            grid, pot, psi0, dt=0.025, steps=180, frames=frames, current_grid_size=16
        )
        cap_width: float | None = None
        overlay = TwoDGeometryOverlay(
            kind="none",
            wall_x_bohr=None,
            wall_thickness_bohr=None,
            slit_centers_y_bohr=None,
            slit_half_width_bohr=None,
            screen_x_bohr=None,
            disk_center_xy_bohr=None,
            disk_radius_bohr=None,
        )
    elif experiment_id == "double-slit":
        sep = float(values["sep"])
        k0 = float(values["k"])
        cap_on = str(values["cap"]) == "on"
        grid = PeriodicGrid2D.from_bounds(-20.0, 20.0, -16.0, 16.0, nx=n, ny=n)
        wall_x = 0.0
        wall_thick = 0.8
        slit_hw = 0.65
        screen_x = 11.0
        cap_width = 4.0 if cap_on else None
        absorber = (
            cap_profile_2d(
                grid.x,
                grid.y,
                x_min=-20.0,
                x_max=20.0,
                y_min=-16.0,
                y_max=16.0,
                spec=PolynomialCapSpec(width_bohr=4.0, strength_hartree=3.0, order=3),
            )
            if cap_on
            else None
        )
        pot = double_slit_potential(
            grid,
            barrier_x_bohr=wall_x,
            barrier_thickness_bohr=wall_thick,
            barrier_height_hartree=40.0,
            slit_separation_bohr=sep,
            slit_width_bohr=2.0 * slit_hw,
            slits="both",
        )
        psi0 = gaussian_packet_2d(grid, x0=-8.0, y0=0.0, sigma_x=1.6, sigma_y=3.0, kx0=k0, ky0=0.0)
        res = strang_split_2d(
            grid,
            pot,
            psi0,
            dt=0.025,
            steps=300,
            absorber=absorber,
            frames=frames,
            screen_x_bohr=screen_x,
            monitor_x_bohr=(screen_x,),
            current_grid_size=16,
        )
        assert res.screen_flux is not None
        single_sum: np.ndarray | None = None
        contrast: float | None = None
        if cap_on:
            pot_a = double_slit_potential(
                grid,
                barrier_x_bohr=wall_x,
                barrier_thickness_bohr=wall_thick,
                barrier_height_hartree=40.0,
                slit_separation_bohr=sep,
                slit_width_bohr=2.0 * slit_hw,
                slits="lower",
            )
            pot_b = double_slit_potential(
                grid,
                barrier_x_bohr=wall_x,
                barrier_thickness_bohr=wall_thick,
                barrier_height_hartree=40.0,
                slit_separation_bohr=sep,
                slit_width_bohr=2.0 * slit_hw,
                slits="upper",
            )
            res_a = strang_split_2d(
                grid,
                pot_a,
                psi0,
                dt=0.025,
                steps=300,
                absorber=absorber,
                frames=2,
                screen_x_bohr=screen_x,
            )
            res_b = strang_split_2d(
                grid,
                pot_b,
                psi0,
                dt=0.025,
                steps=300,
                absorber=absorber,
                frames=2,
                screen_x_bohr=screen_x,
            )
            assert res_a.screen_flux is not None and res_b.screen_flux is not None
            single_sum = res_a.screen_flux + res_b.screen_flux
            denom = float(np.sum(np.abs(res.screen_flux)))
            if denom > 0.0:
                contrast = float(np.sum(np.abs(res.screen_flux - single_sum)) / denom)
        else:
            warnings.append(
                TwoDWarning(
                    id="cap_disabled",
                    text="复吸收边界 CAP 已关闭：出射波包将在周期边界处回卷并干扰探测屏干涉条纹。",
                )
            )
        spacing, visibility = _measure_double_slit_fringes(grid.y, res.screen_flux)
        fraunhofer = (2.0 * math.pi / k0) * (screen_x - wall_x) / sep
        screen = TwoDScreenInterference(
            screen_x_bohr=screen_x,
            y_bohr=_round_list(grid.y),
            double_slit_flux=_round_list(res.screen_flux),
            single_slit_sum_flux=_round_list(single_sum) if single_sum is not None else None,
            interference_contrast=contrast,
            fringe_spacing_bohr=spacing,
            fraunhofer_spacing_bohr=fraunhofer,
            visibility=visibility,
        )
        overlay = TwoDGeometryOverlay(
            kind="double-slit",
            wall_x_bohr=wall_x,
            wall_thickness_bohr=wall_thick,
            slit_centers_y_bohr=[-0.5 * sep, 0.5 * sep],
            slit_half_width_bohr=slit_hw,
            screen_x_bohr=screen_x,
            disk_center_xy_bohr=None,
            disk_radius_bohr=None,
        )
    else:
        # barrier-scattering
        height = float(values["height"])
        radius = float(values["radius"])
        k0 = float(values["k"])
        grid = PeriodicGrid2D.from_bounds(-18.0, 18.0, -16.0, 16.0, nx=n, ny=n)
        cap_width = 3.5
        absorber = cap_profile_2d(
            grid.x,
            grid.y,
            x_min=-18.0,
            x_max=18.0,
            y_min=-16.0,
            y_max=16.0,
            spec=PolynomialCapSpec(width_bohr=cap_width, strength_hartree=3.0, order=3),
        )
        pot = circular_barrier_potential(
            grid,
            center_x_bohr=0.0,
            center_y_bohr=0.0,
            radius_bohr=radius,
            height_hartree=height,
            edge_width_bohr=0.35,
        )
        psi0 = gaussian_packet_2d(grid, x0=-7.5, y0=0.0, sigma_x=1.5, sigma_y=2.2, kx0=k0, ky0=0.0)
        res = strang_split_2d(
            grid,
            pot,
            psi0,
            dt=0.025,
            steps=240,
            absorber=absorber,
            frames=frames,
            screen_x_bohr=8.0,
            monitor_x_bohr=(8.0,),
            current_grid_size=16,
        )
        overlay = TwoDGeometryOverlay(
            kind="disk-barrier",
            wall_x_bohr=None,
            wall_thickness_bohr=None,
            slit_centers_y_bohr=None,
            slit_half_width_bohr=None,
            screen_x_bohr=8.0,
            disk_center_xy_bohr=[0.0, 0.0],
            disk_radius_bohr=radius,
        )

    binary = encode_field_2d(
        res.psi_frames, current_x=res.current_x_frames, current_y=res.current_y_frames
    )

    max_bal = float(np.max(res.balance_error))
    max_e_drift = float(np.max(res.energy_drift)) if res.energy_drift is not None else None
    backflow = (
        float(np.max(res.monitor_backflow_ratio)) if res.monitor_backflow_ratio.size > 0 else 0.0
    )

    if backflow > 0.02 and cap_width is not None:
        warnings.append(
            TwoDWarning(
                id="backflow",
                text=f"探测面检测到回流比 {backflow:.2e}，请检查 CAP 吸收强度或盒长。",
            )
        )
    if max_bal > 1e-10:
        warnings.append(
            TwoDWarning(
                id="absorption_balance",
                text=f"离散吸收账本残差达到 {max_bal:.2e}。",
            )
        )
    if max_e_drift is not None and max_e_drift > 1e-3:
        warnings.append(
            TwoDWarning(
                id="energy_drift",
                text=f"无吸收演化能量相对漂移达到 {max_e_drift:.2e}。",
            )
        )

    payload = TwoDEvolutionPayload(
        experiment=spec.id,
        title=spec.title,
        parameters=[TwoDParameterValue(id=p.id, value=values[p.id]) for p in spec.parameters],
        units=TwoDUnits(),
        grid=TwoDGridMeta(
            x_min_bohr=grid.x_grid.x_min,
            x_max_bohr=grid.x_grid.x_max,
            y_min_bohr=grid.y_grid.x_min,
            y_max_bohr=grid.y_grid.x_max,
            nx=grid.nx,
            ny=grid.ny,
            dx_bohr=grid.dx,
            dy_bohr=grid.dy,
            cap_width_bohr=cap_width,
            current_nx=int(res.current_x_frames.shape[1]),
            current_ny=int(res.current_x_frames.shape[2]),
        ),
        overlay=overlay,
        dt_au=res.dt_au,
        steps=res.steps,
        times_au=_round_list(res.times_au),
        norm_series=_round_list(res.norm),
        absorbed_series=_round_list(res.absorbed_norm),
        mean_x_bohr=_round_list(res.mean_x_bohr),
        mean_y_bohr=_round_list(res.mean_y_bohr),
        sigma_x_bohr=_round_list(res.sigma_x_bohr),
        sigma_y_bohr=_round_list(res.sigma_y_bohr),
        max_balance_error=max_bal,
        energy0_hartree=res.energy0_hartree,
        energy_drift=max_e_drift,
        backflow_ratio=backflow,
        screen=screen,
        field_request=_field_request_key(spec.id, frozen),
        warnings=warnings,
    )
    return payload, binary


def build_two_d_stationary(
    experiment_id: str, values: dict[str, ParameterValue]
) -> TwoDStationaryPayload:
    spec = experiment(experiment_id)
    frozen = tuple((p.id, values[p.id]) for p in spec.parameters)
    payload, _ = _solve_stationary_bundle(experiment_id, frozen)
    return payload


def build_two_d_evolution(
    experiment_id: str, values: dict[str, ParameterValue]
) -> TwoDEvolutionPayload:
    spec = experiment(experiment_id)
    frozen = tuple((p.id, values[p.id]) for p in spec.parameters)
    payload, _ = _solve_evolution_bundle(experiment_id, frozen)
    return payload


def build_two_d_field(
    experiment_id: str, values: dict[str, ParameterValue]
) -> tuple[bytes, int, int, int]:
    """Return ``(qv2d_bytes, frames, nx, ny)`` for any 2D stationary or evolution experiment."""

    spec = experiment(experiment_id)
    frozen = tuple((p.id, values[p.id]) for p in spec.parameters)
    if spec.kind == "stationary":
        payload, binary = _solve_stationary_bundle(experiment_id, frozen)
        return binary, len(payload.states), payload.grid.nx, payload.grid.ny
    evo_payload, binary = _solve_evolution_bundle(experiment_id, frozen)
    return binary, len(evo_payload.times_au), evo_payload.grid.nx, evo_payload.grid.ny
