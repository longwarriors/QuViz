"""2D stationary Schrödinger eigensolver with symmetry-resolved degenerate subspaces.

Solves ``H psi = (-1/2 (d^2/dx^2 + d^2/dy^2) + V(x, y)) psi = E psi`` on a
:class:`DirichletGrid2D` in electron atomic units. Degenerate multiplets (gap
below ``degeneracy_tol_hartree``) are NEVER named by arbitrary ARPACK vector
index: each degenerate subspace is diagonalised either by the discrete angular
momentum operator ``L_z = -i (x d/dy - y d/dx)`` (complex basis) or by the
Cartesian reflections ``(P_x, P_y)`` (real parity basis). If the chosen
symmetry operator fails to split a degenerate cluster, or if ``count`` splits
a multiplet in half, the solver fails closed with
:class:`quviz.errors.ScientificComputationError`.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from numbers import Integral, Real
from typing import Final, Literal

import numpy as np
from numpy.typing import ArrayLike
from scipy.sparse import csc_matrix, diags
from scipy.sparse.linalg import eigsh

from quviz.errors import ScientificComputationError

from .eigen import apply_sign_convention
from .grid import ComplexArray, FloatArray
from .grid2d import DirichletGrid2D

type SymmetryBasis2D = Literal["angular_momentum", "parity"]

MAX_2D_EIGEN_POINTS: Final = 25_000
_DEFAULT_DEGENERACY_TOL_HARTREE: Final = 1e-7
_SYMMETRY_SPLIT_MIN_GAP: Final = 1e-3
_PARITY_TOL: Final = 1e-4
_ARPACK_SEED: Final = 20260301


@dataclass(frozen=True, slots=True, eq=False)
class EigenResult2D:
    """Lowest 2D eigenstates, energies, symmetry labels, and diagnostics."""

    grid: DirichletGrid2D
    energies_hartree: FloatArray
    states: ComplexArray
    labels: tuple[str, ...]
    lz_expectations: FloatArray
    parity_x: tuple[int | None, ...]
    parity_y: tuple[int | None, ...]
    orthonormality_error: float


def harmonic_potential_2d(
    grid: DirichletGrid2D, *, omega_x: float = 1.0, omega_y: float = 1.0
) -> FloatArray:
    """2D harmonic oscillator potential ``0.5 * (omega_x^2 x^2 + omega_y^2 y^2)``."""

    for name, val in (("omega_x", omega_x), ("omega_y", omega_y)):
        if isinstance(val, bool) or not isinstance(val, Real) or not math.isfinite(float(val)):
            raise ValueError(f"{name} must be a finite real number")
        if float(val) <= 0.0:
            raise ValueError(f"{name} must be positive")
    gx, gy = grid.meshgrid()
    return np.asarray(0.5 * ((float(omega_x) * gx) ** 2 + (float(omega_y) * gy) ** 2), np.float64)


def _apply_lz(grid: DirichletGrid2D, state: ComplexArray) -> ComplexArray:
    """Discrete Hermitian ``L_z = -i (x d/dy - y d/dx)`` with Dirichlet zero ghosts."""

    padded = np.pad(state, ((1, 1), (1, 1)), mode="constant")
    d_x = (padded[2:, 1:-1] - padded[:-2, 1:-1]) / (2.0 * grid.dx)
    d_y = (padded[1:-1, 2:] - padded[1:-1, :-2]) / (2.0 * grid.dy)
    return np.asarray(-1j * (grid.x[:, None] * d_y - grid.y[None, :] * d_x), dtype=np.complex128)


def _is_centered(grid: DirichletGrid2D) -> bool:
    tol_x = 1e-12 * max(1.0, abs(grid.x_grid.x_max - grid.x_grid.x_min))
    tol_y = 1e-12 * max(1.0, abs(grid.y_grid.x_max - grid.y_grid.x_min))
    return (
        abs(grid.x_grid.x_min + grid.x_grid.x_max) <= tol_x
        and abs(grid.y_grid.x_min + grid.y_grid.x_max) <= tol_y
    )


def _resolve_cluster(
    grid: DirichletGrid2D,
    basis_cols: FloatArray,
    symmetry_basis: SymmetryBasis2D,
) -> tuple[list[ComplexArray], list[str], list[float], list[int | None], list[int | None]]:
    """Diagonalise a degenerate cluster in ``basis_cols`` (shape ``(size, deg)``)."""

    deg = basis_cols.shape[1]
    states_3d = basis_cols.reshape(grid.nx, grid.ny, deg)

    if symmetry_basis == "angular_momentum":
        lz_cols = np.empty((grid.size, deg), dtype=np.complex128)
        for col in range(deg):
            lz_cols[:, col] = _apply_lz(grid, states_3d[:, :, col].astype(np.complex128)).ravel()
        lz_mat = basis_cols.T @ lz_cols
        # Symmetrise tiny numerical asymmetry before Hermitian diagonalisation.
        if not np.allclose(lz_mat, lz_mat.conj().T, atol=1e-9):
            raise ScientificComputationError(
                "discrete L_z is not Hermitian on this grid; cannot label by angular momentum"
            )
        lz_mat = 0.5 * (lz_mat + lz_mat.conj().T)
        m_vals, coeffs = np.linalg.eigh(lz_mat)
        if deg > 1 and float(np.min(np.diff(m_vals))) < _SYMMETRY_SPLIT_MIN_GAP:
            raise ScientificComputationError(
                "degenerate 2D subspace is not split by discrete L_z; refusing arbitrary index"
            )
        out_states: list[ComplexArray] = []
        out_labels: list[str] = []
        out_lz: list[float] = []
        out_px: list[int | None] = []
        out_py: list[int | None] = []
        for idx in range(deg):
            vec: ComplexArray = np.asarray(
                (basis_cols @ coeffs[:, idx]) / math.sqrt(grid.cell_area),
                dtype=np.complex128,
            )
            fixed: ComplexArray = np.asarray(
                apply_sign_convention(vec), dtype=np.complex128
            ).reshape(grid.shape)
            m_val = float(m_vals[idx])
            m_int = round(m_val)
            label = f"m = {m_int:+d}" if abs(m_val - m_int) < 0.05 else f"m = {m_val:+.2f}"
            out_states.append(fixed)
            out_labels.append(label)
            out_lz.append(m_val)
            out_px.append(None)
            out_py.append(None)
        return out_states, out_labels, out_lz, out_px, out_py

    # Real Cartesian parity basis (P_x, P_y).
    if not _is_centered(grid):
        raise ScientificComputationError(
            "parity basis requires a grid centered at the origin (x_min = -x_max, y_min = -y_max)"
        )
    px_mat = basis_cols.T @ states_3d[::-1, :, :].reshape(grid.size, deg)
    py_mat = basis_cols.T @ states_3d[:, ::-1, :].reshape(grid.size, deg)
    px_mat = 0.5 * (px_mat + px_mat.T)
    py_mat = 0.5 * (py_mat + py_mat.T)
    # Simultaneous diagonalisation of commuting (P_x, P_y) via linear combination 2*P_x + P_y.
    if not np.allclose(px_mat @ py_mat, py_mat @ px_mat, atol=1e-7):
        raise ScientificComputationError("P_x and P_y do not commute in this degenerate subspace")
    _, parity_coeffs = np.linalg.eigh(2.0 * px_mat + py_mat)
    px_diag = np.diag(parity_coeffs.T @ px_mat @ parity_coeffs)
    py_diag = np.diag(parity_coeffs.T @ py_mat @ parity_coeffs)

    pairs: list[tuple[int, int]] = []
    for px_v, py_v in zip(px_diag, py_diag, strict=True):
        if abs(abs(px_v) - 1.0) > _PARITY_TOL or abs(abs(py_v) - 1.0) > _PARITY_TOL:
            raise ScientificComputationError(
                "degenerate 2D subspace does not have definite (P_x, P_y) parity eigenvalues"
            )
        pairs.append((1 if px_v > 0 else -1, 1 if py_v > 0 else -1))
    if len(set(pairs)) != deg:
        raise ScientificComputationError(
            "degenerate 2D subspace has duplicate (P_x, P_y) parity pairs; "
            "refusing arbitrary eigenvector index"
        )

    order = sorted(range(deg), key=lambda i: pairs[i])
    out_states = []
    out_labels = []
    out_lz = []
    out_px = []
    out_py = []
    for idx in order:
        vec_real = (basis_cols @ parity_coeffs[:, idx]) / math.sqrt(grid.cell_area)
        fixed_real = apply_sign_convention(np.asarray(vec_real, dtype=np.float64))
        state_2d = fixed_real.astype(np.complex128).reshape(grid.shape)
        px_i, py_i = pairs[idx]
        lz_exp = float(np.real(grid.inner_product(state_2d, _apply_lz(grid, state_2d))))
        out_states.append(state_2d)
        out_labels.append(f"Px={'+' if px_i > 0 else '-'}, Py={'+' if py_i > 0 else '-'}")
        out_lz.append(lz_exp)
        out_px.append(px_i)
        out_py.append(py_i)
    return out_states, out_labels, out_lz, out_px, out_py


def eigenstates_2d(
    grid: DirichletGrid2D,
    potential: ArrayLike,
    *,
    count: int,
    sigma: float | None = None,
    symmetry_basis: SymmetryBasis2D = "angular_momentum",
    degeneracy_tol_hartree: float = _DEFAULT_DEGENERACY_TOL_HARTREE,
) -> EigenResult2D:
    """Compute the lowest ``count`` 2D Dirichlet eigenstates with symmetry-labeled multiplets."""

    if grid.size > MAX_2D_EIGEN_POINTS:
        raise ValueError(
            f"2D eigenproblem grid size {grid.size} exceeds budget {MAX_2D_EIGEN_POINTS}"
        )
    if isinstance(count, bool) or not isinstance(count, Integral) or int(count) < 1:
        raise ValueError("count must be a positive integer")
    level_count = int(count)
    if level_count >= grid.size - 1:
        raise ValueError("count must be at most grid.size - 2 for sparse eigsh")
    if symmetry_basis not in ("angular_momentum", "parity"):
        raise ValueError(
            f"symmetry_basis must be 'angular_momentum' or 'parity', got {symmetry_basis!r}"
        )
    if (
        isinstance(degeneracy_tol_hartree, bool)
        or not isinstance(degeneracy_tol_hartree, Real)
        or not math.isfinite(float(degeneracy_tol_hartree))
        or float(degeneracy_tol_hartree) <= 0.0
    ):
        raise ValueError("degeneracy_tol_hartree must be positive and finite")
    deg_tol = float(degeneracy_tol_hartree)

    if np.iscomplexobj(potential):
        raise ValueError("potential must be real")
    v = np.asarray(potential, dtype=np.float64)
    if v.shape != grid.shape:
        raise ValueError(f"potential must have shape {grid.shape}")
    if not np.all(np.isfinite(v)):
        raise ValueError("potential must be finite")

    hamiltonian = csc_matrix(-0.5 * grid.laplacian() + diags(v.ravel(), format="csr"))
    # Fetch one extra eigenvalue to detect if ``count`` cuts through a degenerate multiplet.
    k_fetch = level_count + 1
    v0 = np.random.default_rng(_ARPACK_SEED).standard_normal(grid.size)
    shift = float(v.min()) - 0.1 if sigma is None else float(sigma)
    if not math.isfinite(shift):
        raise ValueError("sigma must be finite")

    raw_vals, raw_vecs = eigsh(
        hamiltonian,
        k=k_fetch,
        sigma=shift,
        which="LM",
        v0=v0,
        tol=1e-12,
    )
    order = np.argsort(raw_vals)
    vals = np.asarray(raw_vals[order], dtype=np.float64)
    vecs = np.asarray(raw_vecs[:, order], dtype=np.float64)

    if abs(float(vals[level_count]) - float(vals[level_count - 1])) < deg_tol:
        raise ScientificComputationError(
            f"requested count={level_count} splits a degenerate 2D multiplet at "
            f"E = {float(vals[level_count - 1]):.6f} Ha; include the full multiplet"
        )

    vals = vals[:level_count]
    vecs = vecs[:, :level_count]

    # Partition [0, level_count) into degenerate clusters.
    clusters: list[tuple[int, int]] = []
    start = 0
    for idx in range(1, level_count):
        if float(vals[idx] - vals[idx - 1]) >= deg_tol:
            clusters.append((start, idx))
            start = idx
    clusters.append((start, level_count))

    states_list: list[ComplexArray] = []
    labels: list[str] = []
    lz_list: list[float] = []
    px_list: list[int | None] = []
    py_list: list[int | None] = []

    centered = _is_centered(grid)
    for lo, hi in clusters:
        if hi - lo == 1:
            vec_real = apply_sign_convention(vecs[:, lo] / math.sqrt(grid.cell_area))
            state_2d = vec_real.astype(np.complex128).reshape(grid.shape)
            lz_exp = float(np.real(grid.inner_product(state_2d, _apply_lz(grid, state_2d))))
            px_i: int | None = None
            py_i: int | None = None
            if centered:
                px_v = float(np.real(grid.inner_product(state_2d, state_2d[::-1, :])))
                py_v = float(np.real(grid.inner_product(state_2d, state_2d[:, ::-1])))
                if abs(abs(px_v) - 1.0) <= _PARITY_TOL:
                    px_i = 1 if px_v > 0 else -1
                if abs(abs(py_v) - 1.0) <= _PARITY_TOL:
                    py_i = 1 if py_v > 0 else -1
            states_list.append(state_2d)
            labels.append(f"level {lo}")
            lz_list.append(lz_exp)
            px_list.append(px_i)
            py_list.append(py_i)
        else:
            c_states, c_labels, c_lz, c_px, c_py = _resolve_cluster(
                grid, vecs[:, lo:hi], symmetry_basis
            )
            states_list.extend(c_states)
            labels.extend(c_labels)
            lz_list.extend(c_lz)
            px_list.extend(c_px)
            py_list.extend(c_py)

    stacked = np.stack(states_list, axis=0)
    flat = stacked.reshape(level_count, grid.size)
    gram = grid.cell_area * (flat.conj() @ flat.T)
    ortho_err = float(np.max(np.abs(gram - np.eye(level_count, dtype=np.complex128))))

    return EigenResult2D(
        grid=grid,
        energies_hartree=vals,
        states=stacked,
        labels=tuple(labels),
        lz_expectations=np.asarray(lz_list, dtype=np.float64),
        parity_x=tuple(px_list),
        parity_y=tuple(py_list),
        orthonormality_error=ortho_err,
    )
