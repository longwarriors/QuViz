"""Potentials for the 1D solvers, each with an explicit rule for putting it on a grid.

- `HarmonicPotential` is smooth and sampled pointwise (`sampling = "point"`).
- `PiecewiseConstantPotential` is sampled by exact cell averages
  (`sampling = "cell-average"`): node `x_j` gets the mean of V over
  `[x_j - dx/2, x_j + dx/2]`. `sample` insists that every jump lies on a grid
  node, where the average is the mean of the two sides. Off-node jumps are
  refused because the O(dx²) error constant then depends on where the jump sits
  inside its cell and changes sign as the grid is halved, which destroys the
  observed order and the Richardson estimate. `cell_average` itself has no node
  check, so the off-node behaviour can still be measured.
- `point_sample` is the one-sided pointwise sampling kept for the teaching
  comparison: the open-region value everywhere, and on a jump node the adjacent
  value of smaller |V| (for a finite well, `np.where(abs(x) < a, -V0, 0)`). It
  differs from the cell average only on jump nodes and converges at first order.

Every potential reports its two asymptotic values (`asymptotes`), used to tell
bound states from box states, and `knots()` gives the exact vertical steps of a
piecewise-constant potential for drawing (`None` for a smooth one).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from itertools import pairwise
from numbers import Real
from typing import ClassVar, Final, Literal

import numpy as np
from numpy.typing import ArrayLike

from .grid import FloatArray, Grid1D

#: `evaluate` treats a position within this relative distance of an edge as on it.
_EDGE_TOLERANCE: Final = 1e-12


def _finite(name: str, value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise ValueError(f"{name} must be a real number")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"{name} must be finite")
    return number


@dataclass(frozen=True, slots=True)
class HarmonicPotential:
    """`V(x) = ½ ω² (x - center)²`, sampled pointwise."""

    omega: float
    center: float = 0.0
    sampling: ClassVar[Literal["point"]] = "point"

    def __post_init__(self) -> None:
        omega = _finite("omega", self.omega)
        if omega <= 0.0:
            raise ValueError("omega must be positive")
        object.__setattr__(self, "omega", omega)
        object.__setattr__(self, "center", _finite("center", self.center))

    @property
    def asymptotes(self) -> tuple[float, float]:
        return (math.inf, math.inf)

    def evaluate(self, x: ArrayLike) -> FloatArray:
        positions = np.asarray(x, dtype=np.float64)
        return np.asarray(0.5 * self.omega**2 * (positions - self.center) ** 2, dtype=np.float64)

    def sample(self, grid: Grid1D) -> FloatArray:
        return self.evaluate(grid.coordinates)

    def knots(self) -> None:
        return None


@dataclass(frozen=True, slots=True)
class PiecewiseConstantPotential:
    """`values[r]` on region r, where the regions are cut by the strictly increasing `edges`.

    `values[0]` holds left of `edges[0]` and `values[-1]` right of `edges[-1]`;
    with no edges the potential is the constant `values[0]`.
    """

    edges: tuple[float, ...]
    values: tuple[float, ...]
    sampling: ClassVar[Literal["cell-average"]] = "cell-average"

    def __post_init__(self) -> None:
        edges = tuple(_finite("edges", edge) for edge in self.edges)
        values = tuple(_finite("values", value) for value in self.values)
        if any(right <= left for left, right in pairwise(edges)):
            raise ValueError("edges must be strictly increasing")
        if len(values) != len(edges) + 1:
            raise ValueError("values must have exactly one more entry than edges")
        object.__setattr__(self, "edges", edges)
        object.__setattr__(self, "values", values)

    @property
    def asymptotes(self) -> tuple[float, float]:
        return (self.values[0], self.values[-1])

    def _open_region_values(self, positions: FloatArray) -> FloatArray:
        index = np.searchsorted(np.asarray(self.edges, dtype=np.float64), positions, side="right")
        return np.asarray(np.asarray(self.values, dtype=np.float64)[index], dtype=np.float64)

    def evaluate(self, x: ArrayLike) -> FloatArray:
        """Open-region value; a position on an edge gets the mean of the two sides."""

        positions = np.asarray(x, dtype=np.float64)
        result = self._open_region_values(positions)
        for k, edge in enumerate(self.edges):
            on_edge = np.abs(positions - edge) <= _EDGE_TOLERANCE * max(1.0, abs(edge))
            mean = 0.5 * self.values[k] + 0.5 * self.values[k + 1]
            result = np.where(on_edge, mean, result)
        return np.asarray(result, dtype=np.float64)

    def cell_average(self, grid: Grid1D) -> FloatArray:
        """Exact mean of V over `[x_j - dx/2, x_j + dx/2]` at every unknown; no node check."""

        x = grid.coordinates
        result = np.zeros_like(x)
        left = np.full_like(x, -0.5)
        for i, edge in enumerate(self.edges):
            # Local endpoints in cell units keep even thin off-node regions.
            right = np.clip((edge - x) / grid.dx, -0.5, 0.5)
            result += self.values[i] * (right - left)
            left = right
        return result + self.values[-1] * (0.5 - left)

    def jumps_on_nodes(self, grid: Grid1D) -> bool:
        return all(grid.is_node(edge) for edge in self.edges)

    def sample(self, grid: Grid1D) -> FloatArray:
        """Cell averages, after checking that every jump lies on a grid node.

        Raises:
            ValueError: an edge is not a node of `grid`.
        """

        for edge in self.edges:
            if not grid.is_node(edge):
                raise ValueError(f"跳变不在格点上：x = {edge:g} bohr 不是网格节点")  # noqa: RUF001
        return self.cell_average(grid)

    def point_sample(self, grid: Grid1D) -> FloatArray:
        """One-sided pointwise sampling: a node on an edge takes the side of smaller |V|."""

        x = grid.coordinates
        result = self._open_region_values(x)
        tolerance = 1e-9 * grid.dx
        for k, edge in enumerate(self.edges):
            left, right = self.values[k], self.values[k + 1]
            chosen = left if abs(left) <= abs(right) else right
            result = np.where(np.abs(x - edge) <= tolerance, chosen, result)
        return np.asarray(result, dtype=np.float64)

    def knots(self) -> tuple[tuple[float, ...], tuple[float, ...]]:
        """Vertical steps `(x, V)`: every edge twice, with the values on its two sides."""

        xs = tuple(edge for edge in self.edges for _ in range(2))
        vs = tuple(
            value for k in range(len(self.edges)) for value in (self.values[k], self.values[k + 1])
        )
        return xs, vs


type Potential1D = HarmonicPotential | PiecewiseConstantPotential
