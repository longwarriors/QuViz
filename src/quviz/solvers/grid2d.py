"""Two-dimensional tensor-product grids built directly from the 1D grid contracts.

Composing :class:`DirichletGrid1D` and :class:`PeriodicGrid1D` guarantees that
2D coordinates, spacings ``(dx, dy)``, cell area ``dx * dy``, Laplacians, and
FFT wavenumbers inherit the exact boundary semantics and input validation of
:mod:`quviz.solvers.grid`. Arrays follow ``indexing="ij"`` with shape
``(nx, ny)`` (axis 0 is ``x``, axis 1 is ``y``).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike
from scipy.sparse import csr_matrix, eye, kron

from .grid import DirichletGrid1D, FloatArray, PeriodicGrid1D


@dataclass(frozen=True, slots=True)
class DirichletGrid2D:
    """Interior 2D Cartesian points on ``[x_min, x_max] x [y_min, y_max]`` with ``psi = 0`` walls."""

    x_grid: DirichletGrid1D
    y_grid: DirichletGrid1D

    @classmethod
    def from_bounds(
        cls,
        x_min: float,
        x_max: float,
        y_min: float,
        y_max: float,
        *,
        nx: int,
        ny: int,
    ) -> DirichletGrid2D:
        return cls(
            x_grid=DirichletGrid1D(x_min, x_max, points=nx),
            y_grid=DirichletGrid1D(y_min, y_max, points=ny),
        )

    @classmethod
    def from_spacing(
        cls,
        x_min: float,
        x_max: float,
        y_min: float,
        y_max: float,
        *,
        dx: float,
        dy: float,
    ) -> DirichletGrid2D:
        return cls(
            x_grid=DirichletGrid1D.from_spacing(x_min, x_max, dx),
            y_grid=DirichletGrid1D.from_spacing(y_min, y_max, dy),
        )

    @property
    def x(self) -> FloatArray:
        return self.x_grid.coordinates

    @property
    def y(self) -> FloatArray:
        return self.y_grid.coordinates

    @property
    def dx(self) -> float:
        return self.x_grid.dx

    @property
    def dy(self) -> float:
        return self.y_grid.dx

    @property
    def nx(self) -> int:
        return self.x_grid.points

    @property
    def ny(self) -> int:
        return self.y_grid.points

    @property
    def shape(self) -> tuple[int, int]:
        return (self.nx, self.ny)

    @property
    def size(self) -> int:
        return self.nx * self.ny

    @property
    def cell_area(self) -> float:
        return self.dx * self.dy

    def meshgrid(self) -> tuple[FloatArray, FloatArray]:
        gx, gy = np.meshgrid(self.x, self.y, indexing="ij")
        return np.asarray(gx, dtype=np.float64), np.asarray(gy, dtype=np.float64)

    def inner_product(self, left: ArrayLike, right: ArrayLike) -> complex:
        a = np.asarray(left, dtype=np.complex128)
        b = np.asarray(right, dtype=np.complex128)
        if a.shape != self.shape or b.shape != self.shape:
            raise ValueError(f"inner_product needs two arrays of shape {self.shape}")
        return complex(self.cell_area * np.vdot(a, b))

    def norm(self, state: ArrayLike) -> float:
        value = self.inner_product(state, state).real
        return math.sqrt(max(value, 0.0))

    def laplacian(self) -> csr_matrix:
        """Five-point Dirichlet Laplacian ``L_x (x) I_y + I_x (x) L_y`` in CSR format."""

        lx = self.x_grid.laplacian()
        ly = self.y_grid.laplacian()
        ix = eye(self.nx, format="csr", dtype=np.float64)
        iy = eye(self.ny, format="csr", dtype=np.float64)
        return csr_matrix(kron(lx, iy, format="csr") + kron(ix, ly, format="csr"))


@dataclass(frozen=True, slots=True)
class PeriodicGrid2D:
    """Half-open periodic 2D grid on ``[x_min, x_max) x [y_min, y_max)``."""

    x_grid: PeriodicGrid1D
    y_grid: PeriodicGrid1D

    @classmethod
    def from_bounds(
        cls,
        x_min: float,
        x_max: float,
        y_min: float,
        y_max: float,
        *,
        nx: int,
        ny: int,
    ) -> PeriodicGrid2D:
        return cls(
            x_grid=PeriodicGrid1D(x_min, x_max, points=nx),
            y_grid=PeriodicGrid1D(y_min, y_max, points=ny),
        )

    @classmethod
    def from_spacing(
        cls,
        x_min: float,
        x_max: float,
        y_min: float,
        y_max: float,
        *,
        dx: float,
        dy: float,
    ) -> PeriodicGrid2D:
        return cls(
            x_grid=PeriodicGrid1D.from_spacing(x_min, x_max, dx),
            y_grid=PeriodicGrid1D.from_spacing(y_min, y_max, dy),
        )

    @property
    def x(self) -> FloatArray:
        return self.x_grid.coordinates

    @property
    def y(self) -> FloatArray:
        return self.y_grid.coordinates

    @property
    def dx(self) -> float:
        return self.x_grid.dx

    @property
    def dy(self) -> float:
        return self.y_grid.dx

    @property
    def nx(self) -> int:
        return self.x_grid.points

    @property
    def ny(self) -> int:
        return self.y_grid.points

    @property
    def shape(self) -> tuple[int, int]:
        return (self.nx, self.ny)

    @property
    def size(self) -> int:
        return self.nx * self.ny

    @property
    def cell_area(self) -> float:
        return self.dx * self.dy

    def meshgrid(self) -> tuple[FloatArray, FloatArray]:
        gx, gy = np.meshgrid(self.x, self.y, indexing="ij")
        return np.asarray(gx, dtype=np.float64), np.asarray(gy, dtype=np.float64)

    def inner_product(self, left: ArrayLike, right: ArrayLike) -> complex:
        a = np.asarray(left, dtype=np.complex128)
        b = np.asarray(right, dtype=np.complex128)
        if a.shape != self.shape or b.shape != self.shape:
            raise ValueError(f"inner_product needs two arrays of shape {self.shape}")
        return complex(self.cell_area * np.vdot(a, b))

    def norm(self, state: ArrayLike) -> float:
        value = self.inner_product(state, state).real
        return math.sqrt(max(value, 0.0))

    def laplacian(self) -> csr_matrix:
        """Five-point periodic Laplacian in CSR format."""

        lx = self.x_grid.laplacian()
        ly = self.y_grid.laplacian()
        ix = eye(self.nx, format="csr", dtype=np.float64)
        iy = eye(self.ny, format="csr", dtype=np.float64)
        return csr_matrix(kron(lx, iy, format="csr") + kron(ix, ly, format="csr"))

    def wavenumbers(self) -> tuple[FloatArray, FloatArray]:
        """FFT angular wavenumbers ``(kx, ky)`` for axis 0 and axis 1."""

        return self.x_grid.wavenumbers(), self.y_grid.wavenumbers()


type Grid2D = DirichletGrid2D | PeriodicGrid2D
