"""Time evolution of the 1D Schrödinger equation with per-step conservation diagnostics.

Every scheme runs through one driver and one diagnostic ledger:

- `crank_nicolson` solves `(I + iΔt H̃/2) ψⁿ⁺¹ = (I - iΔt H̃/2) ψⁿ` with a sparse LU
  factorisation, on a Dirichlet or a periodic grid, where `H̃ = H - E_ref` and
  `E_ref = <H>` of the initial state. The CN time error depends on the energy
  zero, so the run propagates `H - E_ref` and the phase `exp(-i E_ref t)` is
  restored analytically on the output frames only. Its `<H>` uses the three-point
  Laplacian and its current `J_{i+½} = Im(conj ψ̄_i ψ̄_{i+1}) / dx` makes the
  continuity residual vanish identically.
- `split_operator` is Strang splitting `V/2 - T - V/2` on a periodic grid, with the
  kinetic step exact in FFT space; it propagates `V - E_ref` the same way. Its
  `<H>` uses the spectral kinetic energy and its current is spectral, so its
  continuity residual is O(Δt²) rather than zero; the flux through a cut is the
  spectral current at the cut node.

Every run has exactly 121 frames at `t_f = f * duration / 120`. The diagnostics of
frame `f >= 1` are the maximum over every step in `((f-1)s, fs]`, so a spike between
frames is never missed; frame 0 holds the initial state's own value.

- Norm error `|N - 1|` with `N = sum |ψ|² dx`.
- Energy drift `|<H> - <H>_0| / max(|<H>_0|, 1e-12)` with the scheme's own
  kinetic operator.
- Continuity residual `r = Δrho/Δt + ∂J` on the un-restored iterates ψ̃ (the ones
  the scheme actually steps), with `J` from the half-step state `(ψ̃ⁿ + ψ̃ⁿ⁺¹)/2`.
  The frame value is `max|r| / S` with one scale per run,
  `S = max(max|Δrho/Δt|, max rho / duration)`, so stationary states and beat turning
  points (where `Δrho/Δt` vanishes) are judged on the same scale as the rest of the run.
- Edge probability: the probability in the outer `max(5 % of the box, 3 dx)` on
  each side, only when both walls are computational Dirichlet walls; `None` for a
  physical wall and on a periodic grid. `first_edge_frame` is the first frame
  above `EDGE_THRESHOLD`.
- Region probabilities use the cell-overlap weights of `region_weights`. The flux
  through a cut on node `c` accumulates `Δt (J_{c-½} + J_{c+½}) / 2` from the same
  half-step state, so for CN `P([c, ∞), t) - P([c, ∞), 0) = Φ(t)` holds exactly.

Display points are the nodes `0, s, 2s, …` plus the last node, with
`s = ceil(M / (max_display_points - 1))` for `M` cells; on a Dirichlet grid both
boundary nodes (where ψ = 0) count. On a periodic grid `mean_x` is the circular
mean and `sigma_x` the spread of the minimum-image distances from it.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from numbers import Integral, Real
from types import MappingProxyType
from typing import Final, Literal

import numpy as np
from numpy.typing import NDArray
from scipy.sparse import csc_matrix, diags, identity
from scipy.sparse.linalg import splu

from .eigen import _potential_array, region_weights
from .grid import ComplexArray, DirichletGrid1D, FloatArray, Grid1D, PeriodicGrid1D

EDGE_ZONE_FRACTION: Final = 0.05
EDGE_THRESHOLD: Final = 1e-6
_EDGE_ZONE_MIN_CELLS: Final = 3
_FRAMES: Final = 121
_ENERGY_FLOOR: Final = 1e-12
_NO_CUTS: Final[Mapping[str, float]] = MappingProxyType({})

type IntArray = NDArray[np.int64]
type WallKind = Literal["physical", "computational", "periodic"]
type _Step = Callable[[ComplexArray], ComplexArray]
type _Current = Callable[[ComplexArray], tuple[FloatArray, FloatArray]]


@dataclass(frozen=True, slots=True)
class Region:
    """A named interval whose probability is reported on every frame."""

    id: str
    lower: float
    upper: float

    def __post_init__(self) -> None:
        if not self.id:
            raise ValueError("a region needs an id")
        lower, upper = float(self.lower), float(self.upper)
        if math.isnan(lower) or math.isnan(upper) or lower >= upper:
            raise ValueError("region bounds must satisfy lower < upper")
        object.__setattr__(self, "lower", lower)
        object.__setattr__(self, "upper", upper)


@dataclass(frozen=True, slots=True, eq=False)
class EvolutionResult:
    """121 frames of a run plus its per-frame diagnostics and run constants."""

    times: FloatArray
    display_index: IntArray
    display_x: FloatArray
    psi: ComplexArray
    norm_error: FloatArray
    energy_drift: FloatArray
    continuity_residual: FloatArray
    edge_probability: FloatArray | None
    mean_x: FloatArray
    sigma_x: FloatArray
    regions: Mapping[str, FloatArray]
    flux: Mapping[str, FloatArray]
    first_edge_frame: int | None
    energy0: float
    e_ref: float
    dt: float
    substeps: int
    steps: int
    energy_spread: float


def gaussian_packet(grid: Grid1D, *, x0: float, sigma0: float, k0: float) -> ComplexArray:
    """`exp(-(x - x0)² / (4 sigma0²) + i k0 x)` on the unknowns, normalised with `grid.norm`.

    Raises:
        ValueError: `sigma0` is not positive, or the packet has no weight on the grid.
    """

    if not sigma0 > 0.0 or not math.isfinite(sigma0):
        raise ValueError("sigma0 must be positive and finite")
    x = grid.coordinates
    with np.errstate(under="ignore"):
        psi = np.exp(-((x - x0) ** 2) / (4.0 * sigma0**2) + 1j * k0 * x)
    norm = grid.norm(psi)
    if not norm > 0.0 or not math.isfinite(norm):
        raise ValueError("the packet has no weight on the grid")
    return np.asarray(psi / norm, dtype=np.complex128)


def _norm_error(rho: FloatArray, dx: float) -> float:
    """`|sum rho dx - 1|`, the norm error of one iterate."""

    return abs(float(np.sum(rho)) * dx - 1.0)


def _initial_energy(
    grid: Grid1D, state: ComplexArray, applied: ComplexArray
) -> tuple[float, float]:
    """Return the initial energy integral and the RMS spread about the mean energy."""

    energy = grid.inner_product(state, applied).real
    norm = grid.norm(state)
    # Center H before squaring so a constant potential offset cannot cancel the variance.
    centered = applied - (energy / norm**2) * state
    return energy, grid.norm(centered) / norm


def _display_index(grid: Grid1D, max_display_points: int) -> IntArray:
    if isinstance(grid, DirichletGrid1D):
        cells, last = grid.points + 1, grid.points + 1
    else:
        cells, last = grid.points, grid.points - 1
    stride = math.ceil(cells / (max_display_points - 1))
    index = np.arange(0, last + 1, stride, dtype=np.int64)
    if index[-1] != last:
        index = np.append(index, np.int64(last))
    return index


def _validated_inputs(
    grid: Grid1D,
    potential: FloatArray,
    psi0: ComplexArray,
    dt: float,
    substeps: int,
    max_display_points: int,
) -> tuple[FloatArray, ComplexArray, float, int]:
    values = _potential_array(grid, potential)
    state = np.asarray(psi0, dtype=np.complex128)
    if state.shape != (grid.points,):
        raise ValueError(f"psi0 must have shape ({grid.points},)")
    if not np.all(np.isfinite(state)):
        raise ValueError("psi0 must be finite")
    if grid.norm(state) == 0.0:
        raise ValueError("psi0 has zero norm")
    if isinstance(dt, bool) or not isinstance(dt, Real) or not 0.0 < float(dt) < math.inf:
        raise ValueError("dt must be positive and finite")
    if isinstance(substeps, bool) or not isinstance(substeps, Integral) or int(substeps) < 1:
        raise ValueError("substeps must be a positive integer")
    if (
        isinstance(max_display_points, bool)
        or not isinstance(max_display_points, Integral)
        or int(max_display_points) < 2
    ):
        raise ValueError("max_display_points must be an integer >= 2")
    return values, state, float(dt), int(substeps)


def _cut_indices(grid: Grid1D, cuts: Mapping[str, float]) -> dict[str, int]:
    indices: dict[str, int] = {}
    for name, position in cuts.items():
        if not grid.is_node(position):
            raise ValueError(f"cut {name!r} at x = {position:g} is not an interior grid node")
        node = round((position - grid.x_min) / grid.dx)
        if isinstance(grid, PeriodicGrid1D):
            indices[name] = node % grid.points
        elif 1 <= node <= grid.points:
            indices[name] = node - 1
        else:
            raise ValueError(f"cut {name!r} at x = {position:g} is not an interior grid node")
    return indices


def _edge_weights(grid: DirichletGrid1D) -> FloatArray:
    zone = max(EDGE_ZONE_FRACTION * (grid.x_max - grid.x_min), _EDGE_ZONE_MIN_CELLS * grid.dx)
    left = region_weights(grid, grid.x_min, grid.x_min + zone)
    right = region_weights(grid, grid.x_max - zone, grid.x_max)
    # For a small box the two minimum-width zones overlap.
    return np.minimum(left + right, 1.0)


def _moments(grid: Grid1D, rho: FloatArray) -> tuple[float, float]:
    x = grid.coordinates
    total = float(np.sum(rho))
    if isinstance(grid, PeriodicGrid1D):
        length = grid.x_max - grid.x_min
        angle = 2.0 * math.pi * (x - grid.x_min) / length
        phase = float(np.angle(np.sum(rho * np.exp(1j * angle))))
        mean = grid.x_min + (phase % (2.0 * math.pi)) * length / (2.0 * math.pi)
        if mean >= grid.x_max:  # A tiny negative phase can round to a full turn.
            mean = grid.x_min
        distance = (x - mean + 0.5 * length) % length - 0.5 * length
        return mean, math.sqrt(float(np.sum(rho * distance**2)) / total)
    mean = float(np.sum(rho * x)) / total
    return mean, math.sqrt(float(np.sum(rho * (x - mean) ** 2)) / total)


def _evolve(
    grid: Grid1D,
    psi0: ComplexArray,
    *,
    dt: float,
    substeps: int,
    step: _Step,
    energy: Callable[[ComplexArray], float],
    current: _Current,
    energy0: float,
    energy_spread: float,
    edge: FloatArray | None,
    regions: Iterable[Region],
    cuts: Mapping[str, float],
    max_display_points: int,
) -> EvolutionResult:
    dx = grid.dx
    steps = (_FRAMES - 1) * substeps
    duration = steps * dt
    times = np.arange(_FRAMES, dtype=np.float64) * duration / (_FRAMES - 1)
    region_list = tuple(regions)
    if len({region.id for region in region_list}) != len(region_list):
        raise ValueError("region ids must be unique")
    region_weight = {
        region.id: region_weights(grid, region.lower, region.upper) for region in region_list
    }
    cut_index = _cut_indices(grid, cuts)
    display_index = _display_index(grid, max_display_points)
    if isinstance(grid, DirichletGrid1D):
        display_x = grid.nodes[display_index]
    else:
        display_x = grid.coordinates[display_index]

    norm_error = np.zeros(_FRAMES)
    energy_drift = np.zeros(_FRAMES)
    residual = np.zeros(_FRAMES)
    edge_probability = None if edge is None else np.zeros(_FRAMES)
    mean_x = np.zeros(_FRAMES)
    sigma_x = np.zeros(_FRAMES)
    region_series = {name: np.zeros(_FRAMES) for name in region_weight}
    flux_series = {name: np.zeros(_FRAMES) for name in cut_index}
    flux_total = dict.fromkeys(cut_index, 0.0)
    psi_frames = np.zeros((_FRAMES, display_index.size), dtype=np.complex128)
    energy_scale = max(abs(energy0), _ENERGY_FLOOR)

    def record(frame: int, state: ComplexArray, rho: FloatArray) -> None:
        restored = np.exp(-1j * energy0 * times[frame]) * state
        if isinstance(grid, DirichletGrid1D):
            restored = np.concatenate([[0.0], restored, [0.0]])
        psi_frames[frame] = restored[display_index]
        mean_x[frame], sigma_x[frame] = _moments(grid, rho)
        for name, weight in region_weight.items():
            region_series[name][frame] = float(weight @ rho) * dx
        for name in cut_index:
            flux_series[name][frame] = flux_total[name]

    psi = psi0.copy()
    rho = np.abs(psi) ** 2
    norm_error[0] = _norm_error(rho, dx)
    if edge_probability is not None and edge is not None:
        edge_probability[0] = float(edge @ rho) * dx
    record(0, psi, rho)
    max_rate = 0.0
    max_density = float(rho.max())
    for frame in range(1, _FRAMES):
        for _ in range(substeps):
            following = step(psi)
            rho_following = np.abs(following) ** 2
            divergence, edge_current = current(0.5 * (psi + following))
            rate = (rho_following - rho) / dt
            residual[frame] = max(residual[frame], float(np.max(np.abs(rate + divergence))))
            max_rate = max(max_rate, float(np.max(np.abs(rate))))
            max_density = max(max_density, float(rho_following.max()))
            norm_error[frame] = max(norm_error[frame], _norm_error(rho_following, dx))
            drift = abs(energy(following) - energy0) / energy_scale
            energy_drift[frame] = max(energy_drift[frame], drift)
            if edge_probability is not None and edge is not None:
                edge_probability[frame] = max(
                    edge_probability[frame], float(edge @ rho_following) * dx
                )
            for name, index in cut_index.items():
                flux_total[name] += dt * float(edge_current[index])
            psi, rho = following, rho_following
        record(frame, psi, rho)
    scale = max(max_rate, max_density / duration)
    first_edge_frame: int | None = None
    if edge_probability is not None:
        above = np.flatnonzero(edge_probability > EDGE_THRESHOLD)
        first_edge_frame = int(above[0]) if above.size else None
    return EvolutionResult(
        times=times,
        display_index=display_index,
        display_x=np.asarray(display_x, dtype=np.float64),
        psi=psi_frames,
        norm_error=norm_error,
        energy_drift=energy_drift,
        continuity_residual=residual / scale,
        edge_probability=edge_probability,
        mean_x=mean_x,
        sigma_x=sigma_x,
        regions=region_series,
        flux=flux_series,
        first_edge_frame=first_edge_frame,
        energy0=energy0,
        e_ref=energy0,
        dt=dt,
        substeps=substeps,
        steps=steps,
        energy_spread=energy_spread,
    )


def crank_nicolson(
    grid: Grid1D,
    potential: FloatArray,
    psi0: ComplexArray,
    *,
    dt: float,
    substeps: int,
    wall_kind: WallKind,
    regions: Iterable[Region] = (),
    cuts: Mapping[str, float] = _NO_CUTS,
    max_display_points: int = 1024,
) -> EvolutionResult:
    """Propagate `psi0` for `120 * substeps` Crank-Nicolson steps of `dt` with `H - E_ref`.

    `wall_kind` is `"physical"` or `"computational"` on a Dirichlet grid and
    `"periodic"` on a periodic grid; only computational walls get an edge probability.
    `cuts` maps a flux id to an interior node.

    Raises:
        ValueError: mismatched shapes, a non-finite input, a wall kind that does
            not fit the grid, a cut that is not an interior node, or duplicate
            region ids.
    """

    values, state, step_size, count = _validated_inputs(
        grid, potential, psi0, dt, substeps, max_display_points
    )
    periodic = isinstance(grid, PeriodicGrid1D)
    if periodic != (wall_kind == "periodic") or wall_kind not in (
        "physical",
        "computational",
        "periodic",
    ):
        raise ValueError("wall_kind must be 'periodic' exactly when the grid is periodic")
    dx = grid.dx
    hamiltonian = csc_matrix(-0.5 * grid.laplacian() + diags(values))
    applied = np.asarray(hamiltonian @ state, dtype=np.complex128)
    energy0, spread = _initial_energy(grid, state, applied)
    unit = identity(grid.points, dtype=np.complex128, format="csc")
    shifted = hamiltonian - energy0 * unit
    solver = splu(csc_matrix(unit + 0.5j * step_size * shifted))
    explicit = csc_matrix(unit - 0.5j * step_size * shifted)

    def step(psi: ComplexArray) -> ComplexArray:
        return np.asarray(solver.solve(explicit @ psi), dtype=np.complex128)

    def energy(psi: ComplexArray) -> float:
        return float(np.real(np.vdot(psi, hamiltonian @ psi))) * dx

    def current(bar: ComplexArray) -> tuple[FloatArray, FloatArray]:
        if periodic:
            edges = np.imag(np.conj(bar) * np.roll(bar, -1)) / dx
            divergence = (edges - np.roll(edges, 1)) / dx
            at_nodes = 0.5 * (edges + np.roll(edges, 1))
        else:
            padded = np.concatenate([[0.0], bar, [0.0]])
            edges = np.imag(np.conj(padded[:-1]) * padded[1:]) / dx
            divergence = (edges[1:] - edges[:-1]) / dx
            at_nodes = 0.5 * (edges[1:] + edges[:-1])
        return np.asarray(divergence, dtype=np.float64), np.asarray(at_nodes, dtype=np.float64)

    edge = (
        _edge_weights(grid)
        if isinstance(grid, DirichletGrid1D) and wall_kind == "computational"
        else None
    )
    return _evolve(
        grid,
        state,
        dt=step_size,
        substeps=count,
        step=step,
        energy=energy,
        current=current,
        energy0=energy0,
        energy_spread=spread,
        edge=edge,
        regions=regions,
        cuts=cuts,
        max_display_points=int(max_display_points),
    )


def split_operator(
    grid: PeriodicGrid1D,
    potential: FloatArray,
    psi0: ComplexArray,
    *,
    dt: float,
    substeps: int,
    regions: Iterable[Region] = (),
    cuts: Mapping[str, float] = _NO_CUTS,
    max_display_points: int = 1024,
) -> EvolutionResult:
    """Propagate `psi0` for `120 * substeps` Strang steps `V/2 - T - V/2` of `dt` on a ring.

    The kinetic step is exact in FFT space, so with `V = 0` the scheme is exact
    in time. `<H>` uses the spectral kinetic energy; the flux through a cut is
    the spectral current at that node.

    Raises:
        ValueError: `grid` is not periodic, mismatched shapes, a non-finite input,
            a cut that is not a grid node, or duplicate region ids.
    """

    if not isinstance(grid, PeriodicGrid1D):
        raise ValueError("split_operator needs a PeriodicGrid1D")
    values, state, step_size, count = _validated_inputs(
        grid, potential, psi0, dt, substeps, max_display_points
    )
    dx = grid.dx
    k = grid.wavenumbers()
    kinetic_symbol = 0.5 * k**2

    def kinetic(psi: ComplexArray) -> ComplexArray:
        return np.asarray(np.fft.ifft(kinetic_symbol * np.fft.fft(psi)), dtype=np.complex128)

    energy0, spread = _initial_energy(grid, state, kinetic(state) + values * state)
    half_potential = np.exp(-0.5j * step_size * (values - energy0))
    kinetic_step = np.exp(-1j * step_size * kinetic_symbol)

    def step(psi: ComplexArray) -> ComplexArray:
        inner = np.fft.ifft(kinetic_step * np.fft.fft(half_potential * psi))
        return np.asarray(half_potential * inner, dtype=np.complex128)

    def energy(psi: ComplexArray) -> float:
        return float(np.real(np.vdot(psi, kinetic(psi) + values * psi))) * dx

    def current(bar: ComplexArray) -> tuple[FloatArray, FloatArray]:
        gradient = np.fft.ifft(1j * k * np.fft.fft(bar))
        flow = np.imag(np.conj(bar) * gradient)
        divergence = np.real(np.fft.ifft(1j * k * np.fft.fft(flow)))
        return np.asarray(divergence, dtype=np.float64), np.asarray(flow, dtype=np.float64)

    return _evolve(
        grid,
        state,
        dt=step_size,
        substeps=count,
        step=step,
        energy=energy,
        current=current,
        energy0=energy0,
        energy_spread=spread,
        edge=None,
        regions=regions,
        cuts=cuts,
        max_display_points=int(max_display_points),
    )
