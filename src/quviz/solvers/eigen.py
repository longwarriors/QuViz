"""Stationary states of the 1D Schrödinger equation and the evidence that goes with them.

The Hamiltonian is `H = -½ d²/dx² + V` on a grid from `quviz.solvers.grid`, in
electron atomic units.

- `dirichlet_bound_states` diagonalises the tridiagonal Dirichlet matrix with
  `scipy.linalg.eigh_tridiagonal(select="i", tol=np.finfo(float).tiny)`: the
  explicit tolerance makes each eigenvalue accurate to about `eps * ||H||` (the
  default bisection tolerance is coarse enough to fake a convergence order on a
  fine grid). A 1D Dirichlet spectrum is non-degenerate, so a level is named by
  its energy order, which must equal its node count (Sturm); a gap below
  `NEAR_DEGENERATE_GAP_HARTREE` is refused rather than named by eigenvector index.
- Sign convention: the first value from the left with `|ψ| > NODE_FLOOR * max|ψ|`
  is real and positive. For the oscillator this makes ψₙ = (-1)ⁿ times the Hermite function.
- `refine` solves at `dx`, `dx/2` and `dx/4`: Richardson value
  `E_R = E(dx/2) + (E(dx/2) - E(dx))/3`, grid estimate `E(dx) - E_R`, observed order
  `log2((E(dx) - E(dx/2)) / (E(dx/2) - E(dx/4)))`, reported only when the finest
  difference is resolved.
- `box_error_estimate` is `E_R(X) - E_R(2X)`, Richardson on both boxes, so the
  grid and box estimates add up to `E(dx, X) - E_R(2X)`.
- `region_weights` gives the cell-overlap weights used for every region probability.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from numbers import Integral
from typing import Final, overload

import numpy as np
from numpy.typing import ArrayLike
from scipy.linalg import eigh_tridiagonal

from quviz.errors import ScientificComputationError

from .grid import ComplexArray, DirichletGrid1D, FloatArray, Grid1D
from .potentials import PiecewiseConstantPotential, Potential1D

NEAR_DEGENERATE_GAP_HARTREE: Final = 1e-8
NODE_FLOOR: Final = 1e-9
_TINY: Final = float(np.finfo(np.float64).tiny)


def _count(count: object, maximum: int) -> int:
    if isinstance(count, bool) or not isinstance(count, Integral) or int(count) < 1:
        raise ValueError("count must be a positive integer")
    if int(count) > maximum:
        raise ValueError(f"请求 {int(count)} 个能级，但网格只有 {maximum} 个未知量")  # noqa: RUF001
    return int(count)


def _potential_array(grid: Grid1D, potential: ArrayLike) -> FloatArray:
    if np.iscomplexobj(potential):
        raise ValueError("potential must be real")
    values = np.asarray(potential, dtype=np.float64)
    if values.shape != (grid.points,):
        raise ValueError(f"potential must have shape ({grid.points},)")
    if not np.all(np.isfinite(values)):
        raise ValueError("potential must be finite")
    return values


def count_nodes(psi: ArrayLike, *, floor: float = NODE_FLOOR) -> int:
    """Sign changes among the entries with `|ψ| > floor * max|ψ|` (a real array)."""

    values = np.asarray(psi)
    if np.iscomplexobj(values):
        raise ValueError("count_nodes needs a real array")
    magnitude = np.abs(values)
    peak = float(magnitude.max()) if magnitude.size else 0.0
    if peak == 0.0:
        return 0
    signs = np.sign(values[magnitude > floor * peak])
    return int(np.count_nonzero(signs[1:] != signs[:-1]))


@overload
def apply_sign_convention(psi: FloatArray, *, floor: float = NODE_FLOOR) -> FloatArray: ...
@overload
def apply_sign_convention(psi: ComplexArray, *, floor: float = NODE_FLOOR) -> ComplexArray: ...
def apply_sign_convention(
    psi: FloatArray | ComplexArray, *, floor: float = NODE_FLOOR
) -> FloatArray | ComplexArray:
    """Return ψ rotated so its first entry with `|ψ| > floor * max|ψ|` is real and positive."""

    magnitude = np.abs(psi)
    significant = np.flatnonzero(magnitude > floor * magnitude.max(initial=0.0))
    if not significant.size:
        return psi.copy()
    anchor = int(significant[0])
    first = psi[anchor]
    if np.iscomplexobj(psi):
        rotated = np.asarray(psi * (np.conj(first) / abs(first)), dtype=np.complex128)
        rotated[anchor] = abs(first)
        return rotated
    return np.asarray(psi if first > 0 else -psi, dtype=np.float64)


def operator_norm_1(grid: DirichletGrid1D, potential: ArrayLike) -> float:
    """`||H||_1` (largest column sum) of the tridiagonal Dirichlet `H = -½Δ + V`."""

    values = _potential_array(grid, potential)
    inverse = 1.0 / grid.dx**2
    columns = np.abs(inverse + values) + inverse
    columns[0] -= 0.5 * inverse
    columns[-1] -= 0.5 * inverse
    return float(columns.max())


def _tridiagonal(grid: DirichletGrid1D, values: FloatArray) -> tuple[FloatArray, FloatArray]:
    inverse = 1.0 / grid.dx**2
    return inverse + values, np.full(grid.points - 1, -0.5 * inverse, dtype=np.float64)


def _check_gaps(energies: FloatArray) -> None:
    gaps = np.diff(energies)
    if gaps.size and float(gaps.min()) < NEAR_DEGENERATE_GAP_HARTREE:
        index = int(np.argmin(gaps))
        raise ScientificComputationError(
            f"第 {index} 与第 {index + 1} 个能级的间隙 {float(gaps[index]):.3e} Ha "
            f"小于 {NEAR_DEGENERATE_GAP_HARTREE:g} Ha：近简并的态不能按能量序号命名"  # noqa: RUF001
        )


@dataclass(frozen=True, slots=True, eq=False)
class BoundStates:
    """The lowest `k` Dirichlet eigenstates: ascending energies, unit grid norm, sign convention."""

    energies: FloatArray
    states: FloatArray
    nodes: tuple[int, ...]


def dirichlet_bound_states(grid: DirichletGrid1D, potential: FloatArray, count: int) -> BoundStates:
    """Lowest `count` eigenstates of the Dirichlet Hamiltonian on `grid`.

    Raises:
        ValueError: `count` exceeds the number of unknowns, or the potential has
            the wrong shape or a non-finite value.
        ScientificComputationError: two returned levels are closer than
            `NEAR_DEGENERATE_GAP_HARTREE`, or a level's node count differs from
            its energy order.
    """

    wanted = _count(count, grid.points)
    diagonal, off = _tridiagonal(grid, _potential_array(grid, potential))
    energies, vectors = eigh_tridiagonal(
        diagonal, off, select="i", select_range=(0, wanted - 1), tol=_TINY
    )
    _check_gaps(energies)
    scale = 1.0 / math.sqrt(grid.dx)
    states = np.empty((wanted, grid.points), dtype=np.float64)
    for index in range(wanted):
        state = apply_sign_convention(np.asarray(vectors[:, index] * scale, dtype=np.float64))
        nodes = count_nodes(state)
        if nodes != index:
            raise ScientificComputationError(
                f"第 {index} 个能级有 {nodes} 个节点，与能量序号不符"  # noqa: RUF001
            )
        states[index] = state
    return BoundStates(
        energies=np.asarray(energies, dtype=np.float64),
        states=states,
        nodes=tuple(range(wanted)),
    )


def region_weights(grid: Grid1D, lower: float, upper: float) -> FloatArray:
    """Cell-overlap weights `|[x_i - dx/2, x_i + dx/2] ∩ [lower, upper]| / dx` on the unknowns.

    A cut exactly on a node gives that node the weight ½; `lower` may be `-inf`
    and `upper` `+inf`.

    Raises:
        ValueError: a bound is NaN or `lower >= upper`.
    """

    low, high = float(lower), float(upper)
    if math.isnan(low) or math.isnan(high) or low >= high:
        raise ValueError("region bounds must satisfy lower < upper")
    x = grid.coordinates
    left = np.clip((low - x) / grid.dx, -0.5, 0.5)
    right = np.clip((high - x) / grid.dx, -0.5, 0.5)
    return np.asarray(right - left, dtype=np.float64)


#: Machine epsilon, the unit of the order and box floors below.
_EPS: Final = float(np.finfo(np.float64).eps)
#: An observed order needs `|E(dx/2) - E(dx/4)|` above this many hartree ...
_ORDER_FLOOR_HARTREE: Final = 1e-9
#: ... and above this many `eps * ||H_{dx/4}||_1`.
_ORDER_FLOOR_EPS: Final = 100.0
#: A box estimate below this many `eps * ||H||_1` is below the solver precision.
_BOX_FLOOR_EPS: Final = 100.0


def _ladder_energies(
    potential: Potential1D, x_min: float, x_max: float, dx: float, count: int, *, point: bool
) -> tuple[FloatArray, float]:
    grid = DirichletGrid1D.from_spacing(x_min, x_max, dx)
    if point:
        if not isinstance(potential, PiecewiseConstantPotential):
            raise ValueError("point sampling applies only to piecewise-constant potentials")
        values = potential.point_sample(grid)
    else:
        values = potential.sample(grid)
    wanted = _count(count, grid.points)
    diagonal, off = _tridiagonal(grid, values)
    energies = eigh_tridiagonal(
        diagonal, off, eigvals_only=True, select="i", select_range=(0, wanted - 1), tol=_TINY
    )
    _check_gaps(energies)
    return np.asarray(energies, dtype=np.float64), operator_norm_1(grid, values)


@dataclass(frozen=True, slots=True, eq=False)
class Refinement:
    """Energies on the `dx`, `dx/2`, `dx/4` ladder with Richardson values and observed orders."""

    dx: tuple[float, float, float]
    energies: FloatArray
    richardson: FloatArray
    grid_error_estimate: FloatArray
    observed_order: tuple[float | None, ...]


def refine(
    potential: Potential1D,
    x_min: float,
    x_max: float,
    dx: float,
    count: int,
    *,
    point: bool = False,
) -> Refinement:
    """Solve the lowest `count` levels at `dx`, `dx/2` and `dx/4` on `[x_min, x_max]`.

    Grids come from `DirichletGrid1D.from_spacing`; the potential is put on them
    with `sample` (or the one-sided `point_sample` when `point=True`). The
    observed order is `None` unless `|E(dx/2) - E(dx/4)|` exceeds
    `max(1e-9 Ha, 100 * eps * ||H_{dx/4}||_1)` and the two differences have the
    same sign.

    Raises:
        ValueError: a spacing does not divide the box, a jump is off-node, or
            `point=True` for a potential without `point_sample`.
        ScientificComputationError: any ladder has a gap below `NEAR_DEGENERATE_GAP_HARTREE`.
    """

    spacings = (dx, dx / 2.0, dx / 4.0)
    solved = [_ladder_energies(potential, x_min, x_max, h, count, point=point) for h in spacings]
    energies = np.vstack([levels for levels, _ in solved])
    richardson = energies[1] + (energies[1] - energies[0]) / 3.0
    floor = max(_ORDER_FLOOR_HARTREE, _ORDER_FLOOR_EPS * _EPS * solved[2][1])
    orders: list[float | None] = []
    for coarse, middle, fine in energies.T:
        first, second = float(coarse - middle), float(middle - fine)
        if abs(second) > floor and first / second > 0.0:
            orders.append(math.log2(first / second))
        else:
            orders.append(None)
    return Refinement(
        dx=spacings,
        energies=energies,
        richardson=richardson,
        grid_error_estimate=energies[0] - richardson,
        observed_order=tuple(orders),
    )


@dataclass(frozen=True, slots=True, eq=False)
class BoxEstimate:
    """Box-size error `E_R(X) - E_R(2X)` with the doubled box `[c - L, c + L]`."""

    x_min_doubled: float
    x_max_doubled: float
    estimate: FloatArray
    below_precision: tuple[bool, ...]


def box_error_estimate(
    potential: Potential1D,
    x_min: float,
    x_max: float,
    dx: float,
    count: int,
    refinement: Refinement,
) -> BoxEstimate:
    """`E_R(X) - E_R(2X)`: Richardson values on the box and on the box doubled about its centre.

    `refinement` must be `refine(potential, x_min, x_max, dx, count)`. An estimate
    with `|estimate| < 100 * eps * ||H||_1` (largest norm over the four grids
    involved) is flagged `below_precision` and reported as zero.

    Raises:
        ValueError: `refinement` was computed for a different `dx` or `count`.
        ScientificComputationError: a doubled-box solve has a near-degenerate pair.
    """

    if refinement.dx[0] != dx or refinement.energies.shape[1] != count:
        raise ValueError("refinement does not match dx and count")
    centre = 0.5 * (x_min + x_max)
    length = x_max - x_min
    lower, upper = centre - length, centre + length
    coarse, coarse_norm = _ladder_energies(potential, lower, upper, dx, count, point=False)
    fine, fine_norm = _ladder_energies(potential, lower, upper, dx / 2.0, count, point=False)
    doubled = fine + (fine - coarse) / 3.0
    estimate = refinement.richardson - doubled
    norms = [coarse_norm, fine_norm]
    for spacing in refinement.dx[:2]:
        grid = DirichletGrid1D.from_spacing(x_min, x_max, spacing)
        norms.append(operator_norm_1(grid, potential.sample(grid)))
    below = np.abs(estimate) < _BOX_FLOOR_EPS * _EPS * max(norms)
    return BoxEstimate(
        x_min_doubled=lower,
        x_max_doubled=upper,
        estimate=np.where(below, 0.0, estimate),
        below_precision=tuple(bool(flag) for flag in below),
    )
