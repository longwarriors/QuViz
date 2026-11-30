"""2D time-dependent Schrödinger solver using Strang FFT splitting with CAP.

Propagates ``i d/dt psi = (-1/2 (d^2/dx^2 + d^2/dy^2) + V(x, y) - i W(x, y)) psi``
on a :class:`PeriodicGrid2D` in electron atomic units. Provides:

- Exact discrete Strang absorption ledger (closing ``|N(t) - N(0) + Absorbed(t)|``
  to round-off, ``<= 1e-12``) alongside energy conservation when ``W == 0``;
- Time-integrated normal probability flux on a detector screen
  ``Phi(y) = integral_0^T j_x(x_screen, y, t) dt`` computed with exact periodic
  Fourier derivative rows;
- Outgoing/incoming crossing flux monitors to certify CAP reflection suppression;
- Subsampled 2D probability current vector fields ``(j_x, j_y)`` per frame.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from numbers import Integral, Real
from typing import Final, Literal

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy.fft import fft2, ifft, ifft2

from .cap import strang_absorption_weights
from .grid import ComplexArray, FloatArray
from .grid2d import Grid2D, PeriodicGrid2D

type SlitMode = Literal["both", "lower", "upper", "none"]
type IntArray = NDArray[np.int64]

MAX_2D_EVOLVE_WORK: Final = 40_000_000
_ENERGY_FLOOR: Final = 1e-12


def _finite_real(name: str, value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise ValueError(f"{name} must be a real number")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"{name} must be finite")
    return number


def _positive_real(name: str, value: object) -> float:
    number = _finite_real(name, value)
    if number <= 0.0:
        raise ValueError(f"{name} must be positive")
    return number


def _positive_int(name: str, value: object, minimum: int = 1) -> int:
    if isinstance(value, bool) or not isinstance(value, Integral):
        raise ValueError(f"{name} must be an integer")
    count = int(value)
    if count < minimum:
        raise ValueError(f"{name} must be at least {minimum}")
    return count


def gaussian_packet_2d(
    grid: Grid2D,
    *,
    x0: float,
    y0: float,
    sigma_x: float,
    sigma_y: float,
    kx0: float,
    ky0: float,
) -> ComplexArray:
    """Normalized 2D Gaussian wavepacket whose ``|psi|^2`` std devs are ``(sigma_x, sigma_y)``."""

    cx = _finite_real("x0", x0)
    cy = _finite_real("y0", y0)
    sx = _positive_real("sigma_x", sigma_x)
    sy = _positive_real("sigma_y", sigma_y)
    kx = _finite_real("kx0", kx0)
    ky = _finite_real("ky0", ky0)

    gx = np.exp(-(((grid.x - cx) / (2.0 * sx)) ** 2) + 1j * kx * grid.x)
    gy = np.exp(-(((grid.y - cy) / (2.0 * sy)) ** 2) + 1j * ky * grid.y)
    psi = np.asarray(gx[:, None] * gy[None, :], dtype=np.complex128)
    norm = grid.norm(psi)
    if norm == 0.0 or not math.isfinite(norm):
        raise ValueError("Gaussian wavepacket has zero norm on this grid")
    return np.asarray(psi / norm, dtype=np.complex128)


def _smooth_window(axis: FloatArray, center: float, width: float, edge: float) -> FloatArray:
    offset = axis - center
    return np.asarray(
        0.5 * (np.tanh((offset + 0.5 * width) / edge) - np.tanh((offset - 0.5 * width) / edge)),
        dtype=np.float64,
    )


def double_slit_potential(
    grid: Grid2D,
    *,
    barrier_x_bohr: float,
    barrier_thickness_bohr: float,
    barrier_height_hartree: float,
    slit_separation_bohr: float,
    slit_width_bohr: float,
    edge_width_bohr: float = 0.25,
    slits: SlitMode = "both",
) -> FloatArray:
    """Smooth-edged 2D barrier with two slits centered at ``y = +-slit_separation / 2``."""

    bx = _finite_real("barrier_x_bohr", barrier_x_bohr)
    thickness = _positive_real("barrier_thickness_bohr", barrier_thickness_bohr)
    height = _positive_real("barrier_height_hartree", barrier_height_hartree)
    sep = _positive_real("slit_separation_bohr", slit_separation_bohr)
    width = _positive_real("slit_width_bohr", slit_width_bohr)
    edge = _positive_real("edge_width_bohr", edge_width_bohr)
    if width >= sep:
        raise ValueError("slit_width_bohr must be strictly less than slit_separation_bohr")
    if slits not in ("both", "lower", "upper", "none"):
        raise ValueError(f"slits must be 'both', 'lower', 'upper', or 'none', got {slits!r}")
    if slits == "none":
        return np.zeros(grid.shape, dtype=np.float64)

    wall = height * _smooth_window(grid.x, bx, thickness, edge)
    blocked = np.ones(grid.ny, dtype=np.float64)
    if slits in ("both", "lower"):
        blocked -= _smooth_window(grid.y, -0.5 * sep, width, edge)
    if slits in ("both", "upper"):
        blocked -= _smooth_window(grid.y, 0.5 * sep, width, edge)
    blocked = np.clip(blocked, 0.0, 1.0)
    return np.asarray(wall[:, None] * blocked[None, :], dtype=np.float64)


def circular_barrier_potential(
    grid: Grid2D,
    *,
    center_x_bohr: float,
    center_y_bohr: float,
    radius_bohr: float,
    height_hartree: float,
    edge_width_bohr: float = 0.25,
) -> FloatArray:
    """Smooth circular repulsive barrier (``height > 0``) or attractive well (``height < 0``)."""

    cx = _finite_real("center_x_bohr", center_x_bohr)
    cy = _finite_real("center_y_bohr", center_y_bohr)
    radius = _positive_real("radius_bohr", radius_bohr)
    height = _finite_real("height_hartree", height_hartree)
    edge = _positive_real("edge_width_bohr", edge_width_bohr)
    gx, gy = grid.meshgrid()
    dist = np.hypot(gx - cx, gy - cy)
    profile = 0.5 * (1.0 - np.tanh((dist - radius) / edge))
    return np.asarray(height * profile, dtype=np.float64)


def fraunhofer_fringe_spacing_bohr(
    *, kx0: float, screen_distance_bohr: float, slit_separation_bohr: float
) -> float:
    """Far-field double-slit fringe spacing ``(2 pi / k0) * L / d`` in bohr."""

    k = _positive_real("kx0", kx0)
    dist = _positive_real("screen_distance_bohr", screen_distance_bohr)
    sep = _positive_real("slit_separation_bohr", slit_separation_bohr)
    return float((2.0 * math.pi / k) * dist / sep)


def _fourier_derivative_rows(size: int, spacing: float, indices: IntArray) -> ComplexArray:
    """Exact rows of the periodic Fourier first-derivative matrix at ``indices``."""

    freqs = 2.0 * math.pi * np.fft.fftfreq(size, d=spacing)
    kernel = np.asarray(ifft(1j * freqs), dtype=np.complex128)
    cols = np.arange(size, dtype=np.int64)
    return np.asarray(kernel[(indices[:, None] - cols[None, :]) % size], dtype=np.complex128)


def _sample_indices(size: int, target: int) -> IntArray:
    count = min(size, target)
    return np.asarray(
        np.linspace(0, size - 1, count, endpoint=True, dtype=np.int64), dtype=np.int64
    )


def spectral_current_2d(
    psi: ComplexArray,
    grid: PeriodicGrid2D,
    *,
    sample_x: IntArray,
    sample_y: IntArray,
) -> tuple[FloatArray, FloatArray]:
    """Evaluate 2D probability current ``(j_x, j_y)`` at ``(sample_x, sample_y)`` via Fourier rows."""

    dx_rows = _fourier_derivative_rows(grid.nx, grid.dx, sample_x)
    dy_rows = _fourier_derivative_rows(grid.ny, grid.dy, sample_y)
    sub_conj = np.conj(psi[np.ix_(sample_x, sample_y)])
    jx = np.imag(sub_conj * (dx_rows @ psi[:, sample_y]))
    jy = np.imag(sub_conj * (dy_rows @ psi[sample_x, :].T).T)
    return np.asarray(jx, dtype=np.float64), np.asarray(jy, dtype=np.float64)


def _spectral_energy_2d(
    psi: ComplexArray,
    potential: FloatArray,
    kinetic_k2: FloatArray,
    cell_area: float,
) -> float:
    rho = np.abs(psi) ** 2
    potential_e = float(np.sum(potential * rho))
    modes = fft2(psi)
    kinetic_e = float(np.sum(kinetic_k2 * (np.abs(modes) ** 2)) / psi.size)
    return cell_area * (potential_e + kinetic_e)


@dataclass(frozen=True, slots=True, eq=False)
class EvolutionResult2D:
    """2D wavepacket evolution frames, diagnostics, current vectors, and flux screen."""

    grid: PeriodicGrid2D
    times_au: FloatArray
    psi_frames: ComplexArray
    current_x_indices: IntArray
    current_y_indices: IntArray
    current_x_frames: FloatArray
    current_y_frames: FloatArray
    norm: FloatArray
    absorbed_norm: FloatArray
    balance_error: FloatArray
    energy_drift: FloatArray | None
    mean_x_bohr: FloatArray
    mean_y_bohr: FloatArray
    sigma_x_bohr: FloatArray
    sigma_y_bohr: FloatArray
    screen_x_bohr: float | None
    screen_flux: FloatArray | None
    monitor_x_bohr: tuple[float, ...]
    monitor_forward_flux: FloatArray
    monitor_backward_flux: FloatArray
    monitor_backflow_ratio: FloatArray
    dt_au: float
    steps: int
    energy0_hartree: float


def strang_split_2d(
    grid: PeriodicGrid2D,
    potential: ArrayLike,
    psi0: ArrayLike,
    *,
    dt: float,
    steps: int,
    absorber: ArrayLike | None = None,
    frames: int = 61,
    screen_x_bohr: float | None = None,
    monitor_x_bohr: tuple[float, ...] = (),
    current_grid_size: int = 16,
) -> EvolutionResult2D:
    """Propagate a 2D wavepacket using Strang FFT splitting with optional CAP and flux screen."""

    step = _positive_real("dt", dt)
    step_count = _positive_int("steps", steps, minimum=1)
    frame_count = _positive_int("frames", frames, minimum=2)
    cur_size = _positive_int("current_grid_size", current_grid_size, minimum=2)

    work = grid.size * step_count
    if work > MAX_2D_EVOLVE_WORK:
        raise ValueError(f"2D evolution workload {work} exceeds budget {MAX_2D_EVOLVE_WORK}")
    if step_count % (frame_count - 1) != 0:
        raise ValueError(
            f"steps ({step_count}) must be divisible by frames - 1 ({frame_count - 1})"
        )

    if np.iscomplexobj(potential):
        raise ValueError("potential must be real")
    v = np.asarray(potential, dtype=np.float64)
    if v.shape != grid.shape or not np.all(np.isfinite(v)):
        raise ValueError(f"potential must be a finite real array of shape {grid.shape}")

    psi = np.asarray(psi0, dtype=np.complex128).copy()
    if psi.shape != grid.shape or not np.all(np.isfinite(psi)):
        raise ValueError(f"psi0 must be a finite complex array of shape {grid.shape}")

    has_cap = absorber is not None
    if absorber is None:
        w = np.zeros(grid.shape, dtype=np.float64)
    else:
        if np.iscomplexobj(absorber):
            raise ValueError("absorber must be real")
        w = np.asarray(absorber, dtype=np.float64)
        if w.shape != grid.shape or not np.all(np.isfinite(w)) or float(w.min()) < 0.0:
            raise ValueError(f"absorber must be a finite non-negative array of shape {grid.shape}")

    kx, ky = grid.wavenumbers()
    kinetic_k2 = np.asarray(0.5 * (kx[:, None] ** 2 + ky[None, :] ** 2), dtype=np.float64)
    drift = np.exp(-1j * step * kinetic_k2)
    kick = np.exp(-0.5 * step * (w + 1j * v))

    first_w, last_w = strang_absorption_weights(w, step)
    both_w = first_w + last_w

    # Detector planes (optional screen + optional backflow monitors).
    plane_xs: list[float] = []
    if screen_x_bohr is not None:
        plane_xs.append(_finite_real("screen_x_bohr", screen_x_bohr))
    monitor_xs = tuple(_finite_real("monitor_x_bohr", x_val) for x_val in monitor_x_bohr)
    plane_xs.extend(monitor_xs)

    plane_indices = np.array(
        [int(np.argmin(np.abs(grid.x - px))) for px in plane_xs], dtype=np.int64
    )
    plane_deriv = (
        _fourier_derivative_rows(grid.nx, grid.dx, plane_indices) if plane_indices.size else None
    )
    resolved_screen_x = float(grid.x[plane_indices[0]]) if screen_x_bohr is not None else None
    resolved_monitor_xs = tuple(
        float(grid.x[idx]) for idx in plane_indices[1 if screen_x_bohr is not None else 0 :]
    )

    sample_x = _sample_indices(grid.nx, cur_size)
    sample_y = _sample_indices(grid.ny, cur_size)
    dx_rows = _fourier_derivative_rows(grid.nx, grid.dx, sample_x)
    dy_rows = _fourier_derivative_rows(grid.ny, grid.dy, sample_y)

    stride = step_count // (frame_count - 1)
    times = np.arange(frame_count, dtype=np.float64) * (stride * step)
    psi_frames = np.empty((frame_count, grid.nx, grid.ny), dtype=np.complex128)
    jx_frames = np.empty((frame_count, sample_x.size, sample_y.size), dtype=np.float64)
    jy_frames = np.empty((frame_count, sample_x.size, sample_y.size), dtype=np.float64)
    norm_arr = np.empty(frame_count, dtype=np.float64)
    absorbed_arr = np.empty(frame_count, dtype=np.float64)
    balance_arr = np.empty(frame_count, dtype=np.float64)
    energy_drift_arr = None if has_cap else np.empty(frame_count, dtype=np.float64)
    mean_x_arr = np.empty(frame_count, dtype=np.float64)
    mean_y_arr = np.empty(frame_count, dtype=np.float64)
    sigma_x_arr = np.empty(frame_count, dtype=np.float64)
    sigma_y_arr = np.empty(frame_count, dtype=np.float64)

    screen_flux = np.zeros(grid.ny, dtype=np.float64) if screen_x_bohr is not None else None
    forward_flux = np.zeros(len(monitor_xs), dtype=np.float64)
    backward_flux = np.zeros(len(monitor_xs), dtype=np.float64)

    rho = np.abs(psi) ** 2
    n0 = float(grid.cell_area * np.sum(rho))
    e0 = _spectral_energy_2d(psi, v, kinetic_k2, grid.cell_area)
    e_scale = max(abs(e0), _ENERGY_FLOOR)

    def _record_frame(
        frame_idx: int,
        state: ComplexArray,
        rho_now: FloatArray,
        abs_total: float,
        max_bal: float,
        max_edrift: float,
    ) -> None:
        psi_frames[frame_idx] = state
        sub_conj = np.conj(state[np.ix_(sample_x, sample_y)])
        jx_frames[frame_idx] = np.imag(sub_conj * (dx_rows @ state[:, sample_y]))
        jy_frames[frame_idx] = np.imag(sub_conj * (dy_rows @ state[sample_x, :].T).T)
        n_now = float(grid.cell_area * np.sum(rho_now))
        norm_arr[frame_idx] = n_now
        absorbed_arr[frame_idx] = abs_total
        balance_arr[frame_idx] = max_bal
        if energy_drift_arr is not None:
            energy_drift_arr[frame_idx] = max_edrift
        if n_now > 0.0:
            px_marg = (grid.cell_area / n_now) * np.sum(rho_now, axis=1)
            py_marg = (grid.cell_area / n_now) * np.sum(rho_now, axis=0)
            mx = float(px_marg @ grid.x)
            my = float(py_marg @ grid.y)
            sx = math.sqrt(max(float(np.sum(px_marg * ((grid.x - mx) ** 2))), 0.0))
            sy = math.sqrt(max(float(np.sum(py_marg * ((grid.y - my) ** 2))), 0.0))
        else:
            mx = my = sx = sy = 0.0
        mean_x_arr[frame_idx] = mx
        mean_y_arr[frame_idx] = my
        sigma_x_arr[frame_idx] = sx
        sigma_y_arr[frame_idx] = sy

    def _accumulate_planes(state: ComplexArray, time_weight: float) -> None:
        if plane_deriv is None:
            return
        j_planes = np.imag(np.conj(state[plane_indices]) * (plane_deriv @ state))
        offset = 0
        if screen_flux is not None:
            screen_flux[:] += time_weight * j_planes[0]
            offset = 1
        if monitor_xs:
            j_mon = j_planes[offset:]
            forward_flux[:] += time_weight * grid.dy * np.sum(np.maximum(j_mon, 0.0), axis=1)
            backward_flux[:] += time_weight * grid.dy * np.sum(np.maximum(-j_mon, 0.0), axis=1)

    _accumulate_planes(psi, 0.5 * step)
    _record_frame(0, psi, rho, 0.0, 0.0, 0.0)

    # Exact Strang absorption sum: at step k (1..steps),
    # absorbed_after(k) = cell_area * (sum(first * rho_0) + sum_{m=1}^{k-1} sum(both * rho_m) + sum(last * rho_k)).
    pre_acc = float(np.sum(first_w * rho))
    frame_cursor = 1
    interval_max_bal = 0.0
    interval_max_edrift = 0.0

    for step_idx in range(1, step_count + 1):
        psi *= kick
        modes = fft2(psi, overwrite_x=True)
        modes *= drift
        psi = np.asarray(ifft2(modes, overwrite_x=True), dtype=np.complex128)
        psi *= kick

        rho = np.abs(psi) ** 2
        n_now = float(grid.cell_area * np.sum(rho))
        abs_now = float(grid.cell_area * (pre_acc + float(np.sum(last_w * rho))))
        bal_now = abs(n_now - n0 + abs_now)
        interval_max_bal = max(interval_max_bal, bal_now)

        if not has_cap:
            e_now = _spectral_energy_2d(psi, v, kinetic_k2, grid.cell_area)
            interval_max_edrift = max(interval_max_edrift, abs(e_now - e0) / e_scale)

        if step_idx < step_count:
            pre_acc += float(np.sum(both_w * rho))

        _accumulate_planes(psi, (0.5 if step_idx == step_count else 1.0) * step)

        if step_idx % stride == 0:
            _record_frame(frame_cursor, psi, rho, abs_now, interval_max_bal, interval_max_edrift)
            frame_cursor += 1
            interval_max_bal = 0.0
            interval_max_edrift = 0.0

    ratios = np.where(forward_flux > 0.0, backward_flux / forward_flux, 0.0)
    return EvolutionResult2D(
        grid=grid,
        times_au=times,
        psi_frames=psi_frames,
        current_x_indices=sample_x,
        current_y_indices=sample_y,
        current_x_frames=jx_frames,
        current_y_frames=jy_frames,
        norm=norm_arr,
        absorbed_norm=absorbed_arr,
        balance_error=balance_arr,
        energy_drift=energy_drift_arr,
        mean_x_bohr=mean_x_arr,
        mean_y_bohr=mean_y_arr,
        sigma_x_bohr=sigma_x_arr,
        sigma_y_bohr=sigma_y_arr,
        screen_x_bohr=resolved_screen_x,
        screen_flux=screen_flux,
        monitor_x_bohr=resolved_monitor_xs,
        monitor_forward_flux=forward_flux,
        monitor_backward_flux=backward_flux,
        monitor_backflow_ratio=np.asarray(ratios, dtype=np.float64),
        dt_au=step,
        steps=step_count,
        energy0_hartree=e0,
    )
