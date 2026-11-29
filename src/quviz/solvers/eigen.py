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
