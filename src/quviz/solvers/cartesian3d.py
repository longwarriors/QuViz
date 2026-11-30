"""Controlled 3D Cartesian Schrödinger solver with strict workload guards.

Per the M3 roadmap and empirical probe ``design/handoffs/m3-probes/probe_3d_budget.py``:

- Uniform 3D Cartesian grids are **unsuitable** for bare nuclear Coulomb
  singularities (a ``64^3`` grid has a ``+0.025 Ha`` 1s error — 30,000x worse
  than :mod:`quviz.solvers.radial` in 2 ms). Central Coulomb potentials must
  use :mod:`quviz.solvers.radial`.
- Controlled 3D Cartesian grids are reserved for smooth, non-separable 3D
  potentials within explicit per-axis caps (``MAX_3D_EIGEN_AXIS = 48`` for
  sparse ``eigsh`` and ``MAX_3D_EVOLVE_AXIS = 64``, ``MAX_3D_STEPS = 400`` for
  Strang FFT splitting with optional 3D CAP). Limits are enforced *before*
  allocating 3D arrays or assembling sparse matrices.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from numbers import Integral, Real
from typing import Final

import numpy as np
from numpy.typing import ArrayLike
from scipy.fft import dstn, fftn, idstn, ifftn
from scipy.sparse import csr_matrix, diags, eye, kron
from scipy.sparse.linalg import LinearOperator, lobpcg

from .cap import strang_absorption_weights
from .grid import ComplexArray, DirichletGrid1D, FloatArray, PeriodicGrid1D

MAX_3D_EIGEN_AXIS: Final = 48
MAX_3D_EVOLVE_AXIS: Final = 64
MAX_3D_STEPS: Final = 400
_ARPACK_SEED: Final = 314159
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


def _positive_int(name: str, value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, Integral):
        raise ValueError(f"{name} must be an integer")
    count = int(value)
    if count < 1:
        raise ValueError(f"{name} must be at least 1")
    return count


@dataclass(frozen=True, slots=True)
class DirichletGrid3D:
    """Interior 3D Cartesian grid with zero Dirichlet walls."""

    x_grid: DirichletGrid1D
    y_grid: DirichletGrid1D
    z_grid: DirichletGrid1D

    @classmethod
    def from_bounds(
        cls,
        x_min: float,
        x_max: float,
        y_min: float,
        y_max: float,
        z_min: float,
        z_max: float,
        *,
        nx: int,
        ny: int,
        nz: int,
    ) -> DirichletGrid3D:
        return cls(
            x_grid=DirichletGrid1D(x_min, x_max, points=nx),
            y_grid=DirichletGrid1D(y_min, y_max, points=ny),
            z_grid=DirichletGrid1D(z_min, z_max, points=nz),
        )

    @property
    def x(self) -> FloatArray:
        return self.x_grid.coordinates

    @property
    def y(self) -> FloatArray:
        return self.y_grid.coordinates

    @property
    def z(self) -> FloatArray:
        return self.z_grid.coordinates

    @property
    def shape(self) -> tuple[int, int, int]:
        return (self.x_grid.points, self.y_grid.points, self.z_grid.points)

    @property
    def size(self) -> int:
        nx, ny, nz = self.shape
        return nx * ny * nz

    @property
    def cell_volume(self) -> float:
        return self.x_grid.dx * self.y_grid.dx * self.z_grid.dx

    def inner_product(self, left: ArrayLike, right: ArrayLike) -> complex:
        a = np.asarray(left, dtype=np.complex128)
        b = np.asarray(right, dtype=np.complex128)
        if a.shape != self.shape or b.shape != self.shape:
            raise ValueError(f"inner_product needs two arrays of shape {self.shape}")
        return complex(self.cell_volume * np.vdot(a, b))

    def norm(self, state: ArrayLike) -> float:
        return math.sqrt(max(self.inner_product(state, state).real, 0.0))

    def laplacian(self) -> csr_matrix:
        """Seven-point 3D Dirichlet Laplacian in CSR format."""

        nx, ny, nz = self.shape
        if max(nx, ny, nz) > MAX_3D_EIGEN_AXIS:
            raise ValueError(
                f"3D Dirichlet Laplacian axis size {max(nx, ny, nz)} exceeds cap "
                f"{MAX_3D_EIGEN_AXIS}"
            )
        lx = self.x_grid.laplacian()
        ly = self.y_grid.laplacian()
        lz = self.z_grid.laplacian()
        ix = eye(nx, format="csr", dtype=np.float64)
        iy = eye(ny, format="csr", dtype=np.float64)
        iz = eye(nz, format="csr", dtype=np.float64)
        plane = kron(ly, iz, format="csr") + kron(iy, lz, format="csr")
        return csr_matrix(kron(lx, eye(ny * nz, format="csr"), format="csr") + kron(ix, plane))


@dataclass(frozen=True, slots=True)
class PeriodicGrid3D:
    """Half-open periodic 3D grid for Strang FFT evolution."""

    x_grid: PeriodicGrid1D
    y_grid: PeriodicGrid1D
    z_grid: PeriodicGrid1D

    @classmethod
    def from_bounds(
        cls,
        x_min: float,
        x_max: float,
        y_min: float,
        y_max: float,
        z_min: float,
        z_max: float,
        *,
        nx: int,
        ny: int,
        nz: int,
    ) -> PeriodicGrid3D:
        return cls(
            x_grid=PeriodicGrid1D(x_min, x_max, points=nx),
            y_grid=PeriodicGrid1D(y_min, y_max, points=ny),
            z_grid=PeriodicGrid1D(z_min, z_max, points=nz),
        )

    @property
    def x(self) -> FloatArray:
        return self.x_grid.coordinates

    @property
    def y(self) -> FloatArray:
        return self.y_grid.coordinates

    @property
    def z(self) -> FloatArray:
        return self.z_grid.coordinates

    @property
    def shape(self) -> tuple[int, int, int]:
        return (self.x_grid.points, self.y_grid.points, self.z_grid.points)

    @property
    def size(self) -> int:
        nx, ny, nz = self.shape
        return nx * ny * nz

    @property
    def cell_volume(self) -> float:
        return self.x_grid.dx * self.y_grid.dx * self.z_grid.dx

    def wavenumbers(self) -> tuple[FloatArray, FloatArray, FloatArray]:
        return self.x_grid.wavenumbers(), self.y_grid.wavenumbers(), self.z_grid.wavenumbers()

    def inner_product(self, left: ArrayLike, right: ArrayLike) -> complex:
        a = np.asarray(left, dtype=np.complex128)
        b = np.asarray(right, dtype=np.complex128)
        if a.shape != self.shape or b.shape != self.shape:
            raise ValueError(f"inner_product needs two arrays of shape {self.shape}")
        return complex(self.cell_volume * np.vdot(a, b))

    def norm(self, state: ArrayLike) -> float:
        return math.sqrt(max(self.inner_product(state, state).real, 0.0))


@dataclass(frozen=True, slots=True, eq=False)
class EigenResult3D:
    """Lowest 3D Cartesian eigenvalues (and optional states) under strict axis budget."""

    grid: DirichletGrid3D
    energies_hartree: FloatArray
    states: FloatArray | None


@dataclass(frozen=True, slots=True, eq=False)
class EvolutionResult3D:
    """Controlled 3D Strang FFT evolution endpoint, moments, and conservation ledger."""

    grid: PeriodicGrid3D
    psi_final: ComplexArray
    initial_norm: float
    final_norm: float
    absorbed_norm: float
    global_balance_error: float
    energy0_hartree: float
    energy_final_hartree: float
    energy_drift: float | None
    mean_xyz_bohr: tuple[float, float, float]
    dt_au: float
    steps: int


def harmonic_potential_3d(
    grid: DirichletGrid3D | PeriodicGrid3D,
    *,
    omega_x: float = 1.0,
    omega_y: float = 1.0,
    omega_z: float = 1.0,
) -> FloatArray:
    """3D (optionally anisotropic) harmonic potential ``0.5 * (wx^2 x^2 + wy^2 y^2 + wz^2 z^2)``."""

    wx = _positive_real("omega_x", omega_x)
    wy = _positive_real("omega_y", omega_y)
    wz = _positive_real("omega_z", omega_z)
    vx = 0.5 * ((wx * grid.x) ** 2)
    vy = 0.5 * ((wy * grid.y) ** 2)
    vz = 0.5 * ((wz * grid.z) ** 2)
    return np.asarray(vx[:, None, None] + vy[None, :, None] + vz[None, None, :], dtype=np.float64)


def gaussian_packet_3d(
    grid: PeriodicGrid3D,
    *,
    center_xyz: tuple[float, float, float],
    sigma_xyz: tuple[float, float, float],
    k_xyz: tuple[float, float, float],
) -> ComplexArray:
    """Normalized 3D Gaussian wavepacket on ``grid``."""

    cx, cy, cz = (_finite_real("center", val) for val in center_xyz)
    sx, sy, sz = (_positive_real("sigma", val) for val in sigma_xyz)
    kx, ky, kz = (_finite_real("k", val) for val in k_xyz)
    gx = np.exp(-(((grid.x - cx) / (2.0 * sx)) ** 2) + 1j * kx * grid.x)
    gy = np.exp(-(((grid.y - cy) / (2.0 * sy)) ** 2) + 1j * ky * grid.y)
    gz = np.exp(-(((grid.z - cz) / (2.0 * sz)) ** 2) + 1j * kz * grid.z)
    psi = np.asarray(gx[:, None, None] * gy[None, :, None] * gz[None, None, :], dtype=np.complex128)
    norm = grid.norm(psi)
    if norm == 0.0 or not math.isfinite(norm):
        raise ValueError("3D Gaussian wavepacket has zero norm on this grid")
    return np.asarray(psi / norm, dtype=np.complex128)


def eigenstates_3d(
    grid: DirichletGrid3D,
    potential: ArrayLike,
    *,
    count: int,
    return_states: bool = False,
) -> EigenResult3D:
    """Compute the lowest ``count`` 3D Dirichlet eigenvalues within ``MAX_3D_EIGEN_AXIS``."""

    if max(grid.shape) > MAX_3D_EIGEN_AXIS:
        raise ValueError(
            f"3D eigenproblem axis size {max(grid.shape)} exceeds budget {MAX_3D_EIGEN_AXIS}"
        )
    level_count = _positive_int("count", count)
    if level_count >= grid.size - 1:
        raise ValueError("count must be at most grid.size - 2")

    if np.iscomplexobj(potential):
        raise ValueError("potential must be real")
    v = np.asarray(potential, dtype=np.float64)
    if v.shape != grid.shape or not np.all(np.isfinite(v)):
        raise ValueError(f"potential must be a finite real array of shape {grid.shape}")

    hamiltonian = csr_matrix(-0.5 * grid.laplacian() + diags(v.ravel(), format="csr"))
    nx, ny, nz = grid.shape
    v_min = float(np.min(v))
    shift = 1.0 - v_min if v_min <= 0.0 else 0.0
    shifted = hamiltonian + diags(np.full(grid.size, shift, dtype=np.float64), format="csr")

    # Exact DST-I kinetic preconditioner for the 7-point 3D Dirichlet Laplacian.
    kx = 2.0 * (1.0 - np.cos(math.pi * np.arange(1, nx + 1) / (nx + 1))) / (grid.x_grid.dx**2)
    ky = 2.0 * (1.0 - np.cos(math.pi * np.arange(1, ny + 1) / (ny + 1))) / (grid.y_grid.dx**2)
    kz = 2.0 * (1.0 - np.cos(math.pi * np.arange(1, nz + 1) / (nz + 1))) / (grid.z_grid.dx**2)
    t_diag = 0.5 * (kx[:, None, None] + ky[None, :, None] + kz[None, None, :])
    inv_diag = np.asarray(1.0 / (t_diag + 2.0), dtype=np.float64)

    def _precond(block: FloatArray) -> FloatArray:
        if block.ndim == 1:
            arr = block.reshape(grid.shape)
            out = idstn(inv_diag * dstn(arr, type=1), type=1)
            return np.asarray(out, dtype=np.float64).ravel()
        arr = block.reshape((*grid.shape, block.shape[1]))
        out = idstn(inv_diag[..., None] * dstn(arr, type=1, axes=(0, 1, 2)), type=1, axes=(0, 1, 2))
        return np.asarray(out, dtype=np.float64).reshape(block.shape)

    preconditioner = LinearOperator(
        (grid.size, grid.size), matvec=_precond, matmat=_precond, dtype=np.float64
    )
    rng = np.random.default_rng(_ARPACK_SEED)
    initial_block = rng.standard_normal((grid.size, level_count))
    raw_vals, raw_vecs = lobpcg(
        shifted,
        initial_block,
        M=preconditioner,
        largest=False,
        tol=5e-7,
        maxiter=300,
    )
    order = np.argsort(raw_vals)[:level_count]
    vals = np.asarray(raw_vals[order] - shift, dtype=np.float64)
    if return_states:
        vecs = np.asarray(
            raw_vecs[:, order].T.reshape((level_count, *grid.shape)) / math.sqrt(grid.cell_volume),
            dtype=np.float64,
        )
        return EigenResult3D(grid=grid, energies_hartree=vals, states=vecs)

    return EigenResult3D(grid=grid, energies_hartree=vals, states=None)


def _spectral_energy_3d(
    psi: ComplexArray,
    potential: FloatArray,
    kinetic_k2: FloatArray,
    cell_volume: float,
) -> float:
    rho = np.abs(psi) ** 2
    pot_e = float(np.sum(potential * rho))
    modes = fftn(psi)
    kin_e = float(np.sum(kinetic_k2 * (np.abs(modes) ** 2)) / psi.size)
    return cell_volume * (pot_e + kin_e)


def strang_split_3d(
    grid: PeriodicGrid3D,
    potential: ArrayLike,
    psi0: ArrayLike,
    *,
    dt: float,
    steps: int,
    absorber: ArrayLike | None = None,
) -> EvolutionResult3D:
    """Propagate a 3D wavepacket via Strang FFT splitting within ``MAX_3D_EVOLVE_AXIS``."""

    if max(grid.shape) > MAX_3D_EVOLVE_AXIS:
        raise ValueError(
            f"3D evolution axis size {max(grid.shape)} exceeds budget {MAX_3D_EVOLVE_AXIS}"
        )
    step = _positive_real("dt", dt)
    step_count = _positive_int("steps", steps)
    if step_count > MAX_3D_STEPS:
        raise ValueError(f"3D evolution steps {step_count} exceeds budget {MAX_3D_STEPS}")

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

    kx, ky, kz = grid.wavenumbers()
    kinetic_k2 = np.asarray(
        0.5 * (kx[:, None, None] ** 2 + ky[None, :, None] ** 2 + kz[None, None, :] ** 2),
        dtype=np.float64,
    )
    drift = np.exp(-1j * step * kinetic_k2)
    kick = np.exp(-0.5 * step * (w + 1j * v))
    first_w, last_w = strang_absorption_weights(w, step)
    both_w = first_w + last_w

    rho = np.abs(psi) ** 2
    n0 = float(grid.cell_volume * np.sum(rho))
    e0 = _spectral_energy_3d(psi, v, kinetic_k2, grid.cell_volume)
    absorbed_sum = float(np.sum(first_w * rho))

    for step_idx in range(1, step_count + 1):
        psi *= kick
        modes = fftn(psi, overwrite_x=True)
        modes *= drift
        psi = np.asarray(ifftn(modes, overwrite_x=True), dtype=np.complex128)
        psi *= kick
        rho = np.abs(psi) ** 2
        absorbed_sum += float(np.sum((last_w if step_idx == step_count else both_w) * rho))

    n_final = float(grid.cell_volume * np.sum(rho))
    absorbed_norm = float(grid.cell_volume * absorbed_sum)
    e_final = _spectral_energy_3d(psi, v, kinetic_k2, grid.cell_volume)
    e_drift = None if has_cap else abs(e_final - e0) / max(abs(e0), _ENERGY_FLOOR)

    if n_final > 0.0:
        px = (grid.cell_volume / n_final) * np.sum(rho, axis=(1, 2))
        py = (grid.cell_volume / n_final) * np.sum(rho, axis=(0, 2))
        pz = (grid.cell_volume / n_final) * np.sum(rho, axis=(0, 1))
        mean_xyz = (float(px @ grid.x), float(py @ grid.y), float(pz @ grid.z))
    else:
        mean_xyz = (0.0, 0.0, 0.0)

    return EvolutionResult3D(
        grid=grid,
        psi_final=psi,
        initial_norm=n0,
        final_norm=n_final,
        absorbed_norm=absorbed_norm,
        global_balance_error=abs(n_final - n0 + absorbed_norm),
        energy0_hartree=e0,
        energy_final_hartree=e_final,
        energy_drift=e_drift,
        mean_xyz_bohr=mean_xyz,
        dt_au=step,
        steps=step_count,
    )
