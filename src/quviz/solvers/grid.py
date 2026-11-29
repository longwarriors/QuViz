"""One-dimensional grids: coordinates, spacing, boundary condition and quadrature in one object.

Every 1D solver in `quviz.solvers` takes its discretisation from a grid object,
so coordinates, the spacing `dx`, the Laplacian, the quadrature weights and the
inner product can never disagree.

**Dirichlet grids** (`DirichletGrid1D`) have `points` interior unknowns on
`[x_min, x_max]`. The two boundary nodes carry ψ = 0 and are not unknowns, so
`dx = (x_max - x_min) / (points + 1)` counts them. `nodes` lists all
`points + 2` nodes and `coordinates` the interior ones. The Laplacian is the
three-point stencil with the zero boundary values folded in. The quadrature
weights are the constant `dx`: with ψ = 0 on both boundary nodes this is the
composite trapezoidal rule.

**Periodic grids** (`PeriodicGrid1D`) have `points` nodes on the half-open
interval `[x_min, x_max)`, with `x_max` identified with `x_min`, so
`dx = (x_max - x_min) / points`. The Laplacian is the three-point circulant and
`wavenumbers()` gives the FFT wavenumbers of the same nodes. The weights are
the constant `dx`, the rectangle rule, which is the trapezoidal rule for a
periodic integrand.

On both grids `inner_product(f, g) = dx * sum(conj(f) * g)` and
`norm(f) = sqrt(inner_product(f, f))`; every norm, expectation value and
probability in `quviz.solvers` uses these weights. `from_spacing` builds a grid
from a spacing that must divide the box exactly, and `is_node` decides whether
a position (a potential jump, a region cut) lies on a node to within
`1e-9 * dx`. Construction rejects non-finite or non-real bounds, `x_max <= x_min`,
and a `points` that is not an integer (booleans included) or is too small.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from numbers import Integral, Real
from typing import Final

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy.sparse import csr_matrix, diags

type FloatArray = NDArray[np.float64]
type ComplexArray = NDArray[np.complex128]

#: A position lies on a node when it is within this many ``dx`` of one.
_NODE_TOLERANCE: Final = 1e-9
#: ``from_spacing`` accepts ``|cells * dx - L| <= 1e-9 * L``.
_SPACING_TOLERANCE: Final = 1e-9


def _real(name: str, value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise ValueError(f"{name} must be a real number")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"{name} must be finite")
    return number


def _bounds(x_min: object, x_max: object) -> tuple[float, float]:
    lower = _real("x_min", x_min)
    upper = _real("x_max", x_max)
    if upper <= lower:
        raise ValueError("x_max must be greater than x_min")
    return lower, upper


def _points(points: object, minimum: int) -> int:
    if isinstance(points, bool) or not isinstance(points, Integral):
        raise ValueError("points must be an integer")
    count = int(points)
    if count < minimum:
        raise ValueError(f"points must be at least {minimum}")
    return count


def _cells(x_min: float, x_max: float, dx: float) -> int:
    lower, upper = _bounds(x_min, x_max)
    spacing = _real("dx", dx)
    if spacing <= 0.0:
        raise ValueError("dx must be positive")
    length = upper - lower
    cells = round(length / spacing)
    if cells < 1 or abs(cells * spacing - length) > _SPACING_TOLERANCE * length:
        raise ValueError(
            f"网格间距不能整除计算盒：L = {length:g} bohr，Δx = {spacing:g} bohr"  # noqa: RUF001
        )
    return cells


def _inner_product(points: int, dx: float, f: ArrayLike, g: ArrayLike) -> complex:
    left = np.asarray(f, dtype=np.complex128)
    right = np.asarray(g, dtype=np.complex128)
    if left.shape != (points,) or right.shape != (points,):
        raise ValueError(f"inner_product needs two arrays of shape ({points},)")
    return complex(dx * np.vdot(left, right))


def _is_node(x_min: float, dx: float, last_index: int, x: float) -> bool:
    position = float(x)
    if not math.isfinite(position):
        return False
    offset = (position - x_min) / dx
    if not -_NODE_TOLERANCE <= offset <= last_index + _NODE_TOLERANCE:
        return False
    index = round(offset)
    return abs(position - (x_min + index * dx)) <= _NODE_TOLERANCE * dx


@dataclass(frozen=True, slots=True)
class DirichletGrid1D:
    """Interior points on `[x_min, x_max]` with ψ = 0 on the two boundary nodes."""

    x_min: float
    x_max: float
    points: int

    def __post_init__(self) -> None:
        lower, upper = _bounds(self.x_min, self.x_max)
        object.__setattr__(self, "x_min", lower)
        object.__setattr__(self, "x_max", upper)
        object.__setattr__(self, "points", _points(self.points, 3))

    @classmethod
    def from_spacing(cls, x_min: float, x_max: float, dx: float) -> DirichletGrid1D:
        """Build the grid whose `dx` divides `x_max - x_min` exactly.

        Raises:
            ValueError: `dx` does not divide the box to `1e-9` relative
                (`网格间距不能整除计算盒`), or the box holds fewer than 3 interior
                points (`网格太粗`).
        """

        cells = _cells(x_min, x_max, dx)
        if cells - 1 < 3:
            raise ValueError(
                f"网格太粗：Δx = {dx:g} bohr 只给出 {cells - 1} 个内点，至少需要 3 个"  # noqa: RUF001
            )
        return cls(x_min, x_max, cells - 1)

    @property
    def dx(self) -> float:
        """Spacing including the two omitted boundary nodes."""

        return (self.x_max - self.x_min) / (self.points + 1)

    @property
    def nodes(self) -> FloatArray:
        """All `points + 2` nodes, both boundary nodes included."""

        return np.linspace(self.x_min, self.x_max, self.points + 2, dtype=np.float64)

    @property
    def coordinates(self) -> FloatArray:
        """The `points` interior nodes, where the unknowns live."""

        return self.nodes[1:-1]

    @property
    def weights(self) -> FloatArray:
        """Trapezoidal weights on the interior nodes (the boundary values are zero)."""

        return np.full(self.points, self.dx, dtype=np.float64)

    def laplacian(self) -> csr_matrix:
        main = -2.0 * np.ones(self.points, dtype=np.float64)
        off = np.ones(self.points - 1, dtype=np.float64)
        matrix: csr_matrix[np.float64] = diags(
            [off.tolist(), main.tolist(), off.tolist()],
            offsets=[-1, 0, 1],
            shape=(self.points, self.points),
            format="csr",
            dtype=np.float64,
        )
        return matrix / self.dx**2

    def inner_product(self, f: ArrayLike, g: ArrayLike) -> complex:
        """`dx * sum(conj(f) * g)` over the interior nodes."""

        return _inner_product(self.points, self.dx, f, g)

    def norm(self, f: ArrayLike) -> float:
        return math.sqrt(self.inner_product(f, f).real)

    def is_node(self, x: float) -> bool:
        """Whether `x` is within `1e-9 * dx` of a node, boundary nodes included."""

        return _is_node(self.x_min, self.dx, self.points + 1, x)


@dataclass(frozen=True, slots=True)
class PeriodicGrid1D:
    """Cell-aligned periodic grid on `[x_min, x_max)`."""

    x_min: float
    x_max: float
    points: int

    def __post_init__(self) -> None:
        lower, upper = _bounds(self.x_min, self.x_max)
        object.__setattr__(self, "x_min", lower)
        object.__setattr__(self, "x_max", upper)
        object.__setattr__(self, "points", _points(self.points, 4))

    @classmethod
    def from_spacing(cls, x_min: float, x_max: float, dx: float) -> PeriodicGrid1D:
        """Build the grid whose `dx` divides the period exactly (`points` = cells).

        Raises:
            ValueError: `dx` does not divide the period to `1e-9` relative
                (`网格间距不能整除计算盒`), or the period holds fewer than 4 points
                (`网格太粗`).
        """

        cells = _cells(x_min, x_max, dx)
        if cells < 4:
            raise ValueError(
                f"网格太粗：Δx = {dx:g} bohr 只给出 {cells} 个格点，至少需要 4 个"  # noqa: RUF001
            )
        return cls(x_min, x_max, cells)

    @property
    def dx(self) -> float:
        return (self.x_max - self.x_min) / self.points

    @property
    def coordinates(self) -> FloatArray:
        return np.linspace(self.x_min, self.x_max, self.points, endpoint=False, dtype=np.float64)

    @property
    def weights(self) -> FloatArray:
        """Rectangle-rule weights, exact for trigonometric polynomials the grid resolves."""

        return np.full(self.points, self.dx, dtype=np.float64)

    def laplacian(self) -> csr_matrix:
        """Three-point circulant Laplacian (node 0 and node `points - 1` are neighbours)."""

        count = self.points
        main = -2.0 * np.ones(count, dtype=np.float64)
        off = np.ones(count - 1, dtype=np.float64)
        corner = np.ones(1, dtype=np.float64)
        matrix: csr_matrix[np.float64] = diags(
            [corner.tolist(), off.tolist(), main.tolist(), off.tolist(), corner.tolist()],
            offsets=[-(count - 1), -1, 0, 1, count - 1],
            shape=(count, count),
            format="csr",
            dtype=np.float64,
        )
        return matrix / self.dx**2

    def wavenumbers(self) -> FloatArray:
        """FFT wavenumbers `2π fftfreq(points, dx)` in the order `numpy.fft` uses."""

        return np.asarray(2.0 * np.pi * np.fft.fftfreq(self.points, d=self.dx), dtype=np.float64)

    def inner_product(self, f: ArrayLike, g: ArrayLike) -> complex:
        """`dx * sum(conj(f) * g)` over the `points` nodes."""

        return _inner_product(self.points, self.dx, f, g)

    def norm(self, f: ArrayLike) -> float:
        return math.sqrt(self.inner_product(f, f).real)

    def is_node(self, x: float) -> bool:
        """Whether `x` is within `1e-9 * dx` of a node on `[x_min, x_max]` (the seam included)."""

        return _is_node(self.x_min, self.dx, self.points, x)


type Grid1D = DirichletGrid1D | PeriodicGrid1D
