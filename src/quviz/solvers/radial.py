"""Spherically symmetric radial Schrödinger solver on mapped grids.

Solves the reduced radial equation for ``u(r) = r R_{n,ell}(r)`` with exact
Dirichlet boundary conditions ``u(0) = 0`` and ``u(r_max) = 0`` in electron
atomic units (``hbar = m_e = 1``):

    -1/2 * u''(r) + (ell * (ell + 1) / (2 r^2) + V(r)) u(r) = E u(r).

Instead of truncating the ``-Z/r`` Coulomb singularity with an arbitrary
hard cutoff near the nucleus, this solver maps a uniform computational grid
``xi_k = k / (N + 1)`` onto ``[0, r_max]`` (exponential by default, clustering
nodes near the nucleus while reaching large ``r_max``) and applies the
conservative finite-volume / lumped P1-FEM Sturm-Liouville discretisation:

- Face conductances ``c_k = 1 / (2 (r_{k+1} - r_k))`` give the symmetric
  tridiagonal stiffness matrix ``K``.
- Dual-cell lumped mass weights ``M_j = (r_{j+1} - r_{j-1}) / 2`` make the
  discrete inner product ``sum(M_j conj(u_j) v_j)`` identical to the composite
  trapezoidal rule on physical ``r`` (with ``u(0) = u(r_max) = 0``) to machine
  precision.
- Similarity transformation ``q = sqrt(M) u`` yields the real symmetric
  tridiagonal eigenproblem ``M^{-1/2} K M^{-1/2} + V_eff``, solved with
  ``scipy.linalg.eigh_tridiagonal(..., lapack_driver="stebz", tol=tiny)``.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass
from numbers import Integral, Real
from typing import Final, Literal

import numpy as np
from numpy.typing import ArrayLike
from scipy.linalg import eigh_tridiagonal

from quviz.errors import ScientificComputationError

from .eigen import apply_sign_convention, count_nodes
from .grid import FloatArray

type RadialMappingKind = Literal["exponential", "quadratic", "uniform"]
type RadialLevelKind = Literal["bound", "box"]

_TINY: Final = float(np.finfo(np.float64).tiny)
_EPS: Final = float(np.finfo(np.float64).eps)
_MIN_POINTS: Final = 16
_ORDER_FLOOR_HARTREE: Final = 1e-9
_MAPPING_KINDS: Final[frozenset[str]] = frozenset({"exponential", "quadratic", "uniform"})


def _positive_real(name: str, value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise ValueError(f"{name} must be a real number")
    number = float(value)
    if not math.isfinite(number) or number <= 0.0:
        raise ValueError(f"{name} must be finite and positive")
    return number


def _non_negative_real(name: str, value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise ValueError(f"{name} must be a real number")
    number = float(value)
    if not math.isfinite(number) or number < 0.0:
        raise ValueError(f"{name} must be finite and non-negative")
    return number


def _non_negative_int(name: str, value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, Integral):
        raise ValueError(f"{name} must be an integer")
    number = int(value)
    if number < 0:
        raise ValueError(f"{name} must be non-negative")
    return number


@dataclass(frozen=True, slots=True)
class RadialGrid:
    """Mapped radial grid on ``[0, r_max_bohr]`` with ``u(0) = u(r_max) = 0``."""

    r_max_bohr: float
    points: int
    mapping: RadialMappingKind = "exponential"
    r0_bohr: float = 0.1

    def __post_init__(self) -> None:
        r_max = _positive_real("r_max_bohr", self.r_max_bohr)
        if isinstance(self.points, bool) or not isinstance(self.points, Integral):
            raise ValueError("points must be an integer")
        count = int(self.points)
        if count < _MIN_POINTS:
            raise ValueError(f"points must be at least {_MIN_POINTS}")
        if self.mapping not in _MAPPING_KINDS:
            raise ValueError(
                f"mapping must be one of {sorted(_MAPPING_KINDS)}, got {self.mapping!r}"
            )
        r0 = _positive_real("r0_bohr", self.r0_bohr)
        object.__setattr__(self, "r_max_bohr", r_max)
        object.__setattr__(self, "points", count)
        object.__setattr__(self, "r0_bohr", r0)

    @property
    def nodes(self) -> FloatArray:
        """All ``points + 2`` radial nodes from ``0.0`` to ``r_max_bohr``."""

        xi = np.arange(self.points + 2, dtype=np.float64) / (self.points + 1)
        if self.mapping == "uniform":
            full = self.r_max_bohr * xi
        elif self.mapping == "quadratic":
            full = self.r_max_bohr * (xi**2)
        else:
            alpha = math.log1p(self.r_max_bohr / self.r0_bohr)
            full = self.r0_bohr * np.expm1(alpha * xi)
        full[0] = 0.0
        full[-1] = self.r_max_bohr
        return np.asarray(full, dtype=np.float64)

    @property
    def coordinates(self) -> FloatArray:
        """Strictly positive interior radial nodes ``r_1 < ... < r_N``."""

        return self.nodes[1:-1]

    @property
    def weights(self) -> FloatArray:
        """Exact dual-cell quadrature weights ``(r_{j+1} - r_{j-1}) / 2``."""

        full = self.nodes
        return np.asarray(0.5 * (full[2:] - full[:-2]), dtype=np.float64)

    @property
    def h(self) -> float:
        """Uniform computational spacing ``1 / (points + 1)``."""

        return 1.0 / (self.points + 1)

    def refined(self, factor: int = 2) -> RadialGrid:
        """Return a grid whose computational spacing ``h`` is divided by ``factor``."""

        if isinstance(factor, bool) or not isinstance(factor, Integral) or int(factor) < 2:
            raise ValueError("factor must be an integer >= 2")
        scale = int(factor)
        return RadialGrid(
            r_max_bohr=self.r_max_bohr,
            points=scale * (self.points + 1) - 1,
            mapping=self.mapping,
            r0_bohr=self.r0_bohr,
        )

    def inner_product(self, left: ArrayLike, right: ArrayLike) -> complex:
        """Weighted inner product ``sum(w_j conj(left_j) right_j)``."""

        a = np.asarray(left, dtype=np.complex128)
        b = np.asarray(right, dtype=np.complex128)
        if a.shape != (self.points,) or b.shape != (self.points,):
            raise ValueError(f"inner_product needs two arrays of shape ({self.points},)")
        return complex(np.sum(self.weights * np.conj(a) * b))

    def norm(self, state: ArrayLike) -> float:
        """Radial ``L^2`` norm of ``u(r)`` under the dual-cell weights."""

        value = self.inner_product(state, state).real
        return math.sqrt(max(value, 0.0))

    def kinetic_tridiagonal(self, ell: int = 0) -> tuple[FloatArray, FloatArray]:
        """Diagonal and sub-diagonal of symmetric ``M^{-1/2} K M^{-1/2} + ell(ell+1)/(2 r^2)``."""

        angular = _non_negative_int("ell", ell)
        full = self.nodes
        mass = 0.5 * (full[2:] - full[:-2])
        conductance = 0.5 / np.diff(full)
        r = full[1:-1]
        diag = (conductance[:-1] + conductance[1:]) / mass
        if angular > 0:
            diag = diag + (angular * (angular + 1)) / (2.0 * (r**2))
        off = -conductance[1:-1] / np.sqrt(mass[:-1] * mass[1:])
        return np.asarray(diag, dtype=np.float64), np.asarray(off, dtype=np.float64)


def coulomb_potential(r: ArrayLike, *, z: float = 1.0) -> FloatArray:
    """Bare attractive Coulomb potential ``-Z / r`` (no origin cutoff)."""

    charge = _positive_real("z", z)
    radii = np.asarray(r, dtype=np.float64)
    if radii.ndim != 1 or radii.size == 0 or not np.all(np.isfinite(radii)):
        raise ValueError("r must be a non-empty finite 1D array")
    if float(radii.min()) <= 0.0:
        raise ValueError("r must be strictly positive")
    return np.asarray(-charge / radii, dtype=np.float64)


def yukawa_potential(r: ArrayLike, *, z: float = 1.0, screening: float) -> FloatArray:
    """Screened Coulomb (Yukawa) potential ``-Z exp(-mu r) / r``."""

    charge = _positive_real("z", z)
    mu = _non_negative_real("screening", screening)
    radii = np.asarray(r, dtype=np.float64)
    if radii.ndim != 1 or radii.size == 0 or not np.all(np.isfinite(radii)):
        raise ValueError("r must be a non-empty finite 1D array")
    if float(radii.min()) <= 0.0:
        raise ValueError("r must be strictly positive")
    return np.asarray(-charge * np.exp(-mu * radii) / radii, dtype=np.float64)


def hard_cutoff_coulomb_potential(
    r: ArrayLike, *, z: float = 1.0, cutoff_bohr: float
) -> FloatArray:
    """Naive hard-cutoff Coulomb ``-Z / max(r, r_cut)`` — strictly a negative control."""

    charge = _positive_real("z", z)
    cutoff = _positive_real("cutoff_bohr", cutoff_bohr)
    radii = np.asarray(r, dtype=np.float64)
    if radii.ndim != 1 or radii.size == 0 or not np.all(np.isfinite(radii)):
        raise ValueError("r must be a non-empty finite 1D array")
    if float(radii.min()) <= 0.0:
        raise ValueError("r must be strictly positive")
    return np.asarray(-charge / np.maximum(radii, cutoff), dtype=np.float64)


def spherical_well_potential(
    grid: RadialGrid, *, radius_bohr: float, depth_hartree: float
) -> FloatArray:
    """Cell-averaged 3D spherical finite well: ``-V0`` for ``r < a``, ``0`` for ``r > a``."""

    radius = _positive_real("radius_bohr", radius_bohr)
    depth = _positive_real("depth_hartree", depth_hartree)
    if radius >= grid.r_max_bohr:
        raise ValueError("radius_bohr must be strictly less than grid.r_max_bohr")

    full = grid.nodes
    midpoints = 0.5 * (full[:-1] + full[1:])
    cell_left = midpoints[:-1]
    cell_right = midpoints[1:]
    overlap = np.clip(np.minimum(cell_right, radius) - cell_left, 0.0, None)
    widths = cell_right - cell_left
    return np.asarray(-depth * (overlap / widths), dtype=np.float64)


@dataclass(frozen=True, slots=True, eq=False)
class RadialEigenResult:
    """Stationary radial states ``u(r) = r R_{n,ell}(r)`` and physical diagnostics."""

    grid: RadialGrid
    ell: int
    energies_hartree: FloatArray
    u_states: FloatArray
    mean_r_bohr: FloatArray
    mean_r2_bohr2: FloatArray
    kato_cusp_ratios: tuple[float | None, ...]
    classifications: tuple[RadialLevelKind, ...]
    orthonormality_error: float
    operator_norm_1: float


@dataclass(frozen=True, slots=True, eq=False)
class RadialRefinementResult:
    """Three-grid Richardson convergence evidence at ``h``, ``h/2``, and ``h/4``."""

    coarse: RadialEigenResult
    medium: RadialEigenResult
    fine: RadialEigenResult
    richardson_hartree: FloatArray
    grid_error_estimate_hartree: FloatArray
    observed_order: tuple[float | None, ...]


@dataclass(frozen=True, slots=True)
class RadialBoxErrorResult:
    """Additive box-size error ``E_R(R) - E_R(2R)`` comparing two outer radii."""

    small_radius_bohr: float
    large_radius_bohr: float
    box_error_hartree: FloatArray
    precision_floor_hartree: float


def _potential_vector(grid: RadialGrid, potential: ArrayLike) -> FloatArray:
    if np.iscomplexobj(potential):
        raise ValueError("potential must be real")
    values = np.asarray(potential, dtype=np.float64)
    if values.shape != (grid.points,):
        raise ValueError(f"potential must have shape ({grid.points},)")
    if not np.all(np.isfinite(values)):
        raise ValueError("potential must be finite")
    return values


def _tridiagonal_norm_1(diag: FloatArray, off: FloatArray) -> float:
    columns = np.abs(diag).copy()
    columns[:-1] += np.abs(off)
    columns[1:] += np.abs(off)
    return float(columns.max())


def _kato_cusp_ratio(r: FloatArray, u: FloatArray) -> float:
    """One-sided quadratic extrapolation of ``R'(0) / R(0)`` for ``R(r) = u(r) / r``."""

    scale = float(r[2])
    a0, a1, _ = np.polynomial.polynomial.polyfit(r[:3] / scale, u[:3] / r[:3], 2)
    return float(a1 / (scale * a0))


def radial_eigenstates(
    grid: RadialGrid,
    potential: ArrayLike,
    *,
    ell: int = 0,
    count: int = 1,
    asymptotic_potential_hartree: float = 0.0,
) -> RadialEigenResult:
    """Compute the lowest ``count`` radial eigenstates for angular momentum ``ell``."""

    angular = _non_negative_int("ell", ell)
    if isinstance(count, bool) or not isinstance(count, Integral) or int(count) < 1:
        raise ValueError("count must be a positive integer")
    level_count = int(count)
    if level_count > grid.points:
        raise ValueError(f"requested {level_count} radial levels on a {grid.points}-point grid")
    if isinstance(asymptotic_potential_hartree, bool) or not isinstance(
        asymptotic_potential_hartree, Real
    ):
        raise ValueError("asymptotic_potential_hartree must be real")
    asymptote = float(asymptotic_potential_hartree)
    if not math.isfinite(asymptote):
        raise ValueError("asymptotic_potential_hartree must be finite")

    v = _potential_vector(grid, potential)
    k_diag, off = grid.kinetic_tridiagonal(angular)
    diag = k_diag + v
    op_norm = _tridiagonal_norm_1(diag, off)

    energies, q_cols = eigh_tridiagonal(
        diag,
        off,
        select="i",
        select_range=(0, level_count - 1),
        lapack_driver="stebz",
        tol=_TINY,
    )
    weights = grid.weights
    sqrt_w = np.sqrt(weights)
    r = grid.coordinates

    u_rows = np.empty((level_count, grid.points), dtype=np.float64)
    mean_r = np.empty(level_count, dtype=np.float64)
    mean_r2 = np.empty(level_count, dtype=np.float64)
    cusps: list[float | None] = []
    classifications: list[RadialLevelKind] = []

    for idx in range(level_count):
        q = np.asarray(q_cols[:, idx], dtype=np.float64)
        u = apply_sign_convention(q / sqrt_w)
        nodes = count_nodes(u)
        if nodes != idx:
            raise ScientificComputationError(
                f"radial level {idx} (ell={angular}) has {nodes} interior nodes, expected {idx}"
            )
        u_rows[idx] = u
        prob = weights * (u**2)
        mean_r[idx] = float(prob @ r)
        mean_r2[idx] = float(prob @ (r**2))
        cusps.append(_kato_cusp_ratio(r, u) if angular == 0 else None)
        classifications.append("bound" if float(energies[idx]) < asymptote else "box")

    gram = (u_rows * weights) @ u_rows.T
    ortho_err = float(np.max(np.abs(gram - np.eye(level_count, dtype=np.float64))))
    return RadialEigenResult(
        grid=grid,
        ell=angular,
        energies_hartree=np.asarray(energies, dtype=np.float64),
        u_states=u_rows,
        mean_r_bohr=mean_r,
        mean_r2_bohr2=mean_r2,
        kato_cusp_ratios=tuple(cusps),
        classifications=tuple(classifications),
        orthonormality_error=ortho_err,
        operator_norm_1=op_norm,
    )


def radial_refine(
    grid: RadialGrid,
    potential_fn: Callable[[RadialGrid], FloatArray],
    *,
    ell: int = 0,
    count: int = 1,
    asymptotic_potential_hartree: float = 0.0,
) -> RadialRefinementResult:
    """Solve on ``h``, ``h/2``, ``h/4`` to obtain Richardson value, error estimate, and order."""

    medium_grid = grid.refined(2)
    fine_grid = grid.refined(4)
    coarse = radial_eigenstates(
        grid,
        potential_fn(grid),
        ell=ell,
        count=count,
        asymptotic_potential_hartree=asymptotic_potential_hartree,
    )
    medium = radial_eigenstates(
        medium_grid,
        potential_fn(medium_grid),
        ell=ell,
        count=count,
        asymptotic_potential_hartree=asymptotic_potential_hartree,
    )
    fine = radial_eigenstates(
        fine_grid,
        potential_fn(fine_grid),
        ell=ell,
        count=count,
        asymptotic_potential_hartree=asymptotic_potential_hartree,
    )

    e1 = coarse.energies_hartree
    e2 = medium.energies_hartree
    e4 = fine.energies_hartree
    richardson = e2 + (e2 - e1) / 3.0
    grid_estimate = e1 - richardson
    floor = max(_ORDER_FLOOR_HARTREE, 100.0 * _EPS * fine.operator_norm_1)

    orders: list[float | None] = []
    for idx in range(count):
        d12 = float(e1[idx] - e2[idx])
        d24 = float(e2[idx] - e4[idx])
        if (
            coarse.classifications[idx] != "bound"
            or abs(d24) <= floor
            or d12 == 0.0
            or (d12 > 0.0) != (d24 > 0.0)
        ):
            orders.append(None)
        else:
            orders.append(math.log2(d12 / d24))

    return RadialRefinementResult(
        coarse=coarse,
        medium=medium,
        fine=fine,
        richardson_hartree=np.asarray(richardson, dtype=np.float64),
        grid_error_estimate_hartree=np.asarray(grid_estimate, dtype=np.float64),
        observed_order=tuple(orders),
    )


def radial_box_error(
    grid: RadialGrid,
    potential_fn: Callable[[RadialGrid], FloatArray],
    *,
    ell: int = 0,
    count: int = 1,
    asymptotic_potential_hartree: float = 0.0,
) -> RadialBoxErrorResult:
    """Additive box-size error ``E_R(R) - E_R(2R)`` using Richardson energies on both boxes."""

    small = radial_refine(
        grid,
        potential_fn,
        ell=ell,
        count=count,
        asymptotic_potential_hartree=asymptotic_potential_hartree,
    )
    doubled_grid = RadialGrid(
        r_max_bohr=2.0 * grid.r_max_bohr,
        points=2 * (grid.points + 1) - 1,
        mapping=grid.mapping,
        r0_bohr=grid.r0_bohr,
    )
    large = radial_refine(
        doubled_grid,
        potential_fn,
        ell=ell,
        count=count,
        asymptotic_potential_hartree=asymptotic_potential_hartree,
    )
    precision_floor = (
        100.0
        * _EPS
        * max(
            small.coarse.operator_norm_1,
            small.medium.operator_norm_1,
            large.coarse.operator_norm_1,
            large.medium.operator_norm_1,
        )
    )
    diff = small.richardson_hartree - large.richardson_hartree
    diff = np.where(np.abs(diff) < precision_floor, 0.0, diff)
    return RadialBoxErrorResult(
        small_radius_bohr=grid.r_max_bohr,
        large_radius_bohr=doubled_grid.r_max_bohr,
        box_error_hartree=np.asarray(diff, dtype=np.float64),
        precision_floor_hartree=precision_floor,
    )
