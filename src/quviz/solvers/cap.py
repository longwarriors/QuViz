"""Complex Absorbing Potentials (CAP) and discrete absorption conservation ledgers.

A polynomial Complex Absorbing Potential adds an imaginary damping term
``-i W(r)`` with ``W(r) = eta * (d(r) / L_cap) ** p >= 0`` inside a finite
margin of width ``L_cap`` around a reflection-free physical interior (where
``W = 0`` identically). Because ``H - i W`` is non-Hermitian, norm is
intentionally absorbed rather than conserved; numerical trustworthiness is
therefore verified by the **absorption continuity ledger**:

- For Crank-Nicolson on ``(I + i dt (H - i W) / 2) psi^{n+1} = (I - i dt (H - i W) / 2) psi^n``,
  evaluating the discrete edge current and sink ``2 W |psi_bar|^2`` on the
  half-step state ``psi_bar = (psi^n + psi^{n+1}) / 2`` satisfies
  ``(rho^{n+1} - rho^n) / dt + D . J + 2 W |psi_bar|^2 = 0`` identically to
  floating-point round-off, both locally and globally.
- For Strang splitting ``exp(-dt W / 2) exp(-i dt T) exp(-dt W / 2)``, the
  exact discrete probability removed across a step is weighted by
  ``first = -expm1(-dt W)`` before the first half-kick and
  ``last = expm1(dt W)`` after the second half-kick, closing the global
  balance to round-off while the physical trapezoidal integral of ``2 W rho``
  converges at second order ``O(dt^2)``.

All quantities use electron atomic units (``hbar = m_e = 1``: bohr, hartree,
``hbar / hartree``).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from numbers import Integral, Real
from typing import Final, Literal

import numpy as np
from numpy.typing import ArrayLike
from scipy.sparse import csc_matrix, diags, identity
from scipy.sparse.linalg import splu

from .grid import ComplexArray, FloatArray, Grid1D, PeriodicGrid1D

type CapSide = Literal["both", "left", "right"]

_ALLOWED_ORDERS: Final[frozenset[int]] = frozenset({2, 3, 4})
_BOUND_TOLERANCE: Final = 1e-12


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


def _real_1d_array(name: str, values: ArrayLike) -> FloatArray:
    if np.iscomplexobj(values):
        raise ValueError(f"{name} must be real")
    array = np.asarray(values, dtype=np.float64)
    if array.ndim != 1 or array.size == 0:
        raise ValueError(f"{name} must be a non-empty 1D array")
    if not np.all(np.isfinite(array)):
        raise ValueError(f"{name} must be finite")
    return array


@dataclass(frozen=True, slots=True)
class PolynomialCapSpec:
    """Parameters of a polynomial Complex Absorbing Potential ``eta * (d / width)^order``."""

    width_bohr: float
    strength_hartree: float
    order: int = 3

    def __post_init__(self) -> None:
        width = _positive_real("width_bohr", self.width_bohr)
        strength = _finite_real("strength_hartree", self.strength_hartree)
        if strength < 0.0:
            raise ValueError("strength_hartree must be non-negative")
        if isinstance(self.order, bool) or not isinstance(self.order, Integral):
            raise ValueError("order must be an integer")
        order = int(self.order)
        if order not in _ALLOWED_ORDERS:
            raise ValueError(f"order must be one of {sorted(_ALLOWED_ORDERS)}, got {order}")
        object.__setattr__(self, "width_bohr", width)
        object.__setattr__(self, "strength_hartree", strength)
        object.__setattr__(self, "order", order)


@dataclass(frozen=True, slots=True)
class CapStepDiagnostics:
    """Single-step Crank-Nicolson absorption continuity diagnostics."""

    max_local_residual: float
    absorbed_step: float


@dataclass(frozen=True, slots=True, eq=False)
class CapRunResult1D:
    """Outcome and exact conservation ledger of a 1D Crank-Nicolson + CAP run."""

    psi_final: ComplexArray
    initial_norm: float
    final_norm: float
    absorbed_norm: float
    global_balance_error: float
    max_local_residual: float


def cap_profile_1d(
    coordinates: ArrayLike,
    *,
    x_min: float,
    x_max: float,
    spec: PolynomialCapSpec,
    sides: CapSide = "both",
) -> FloatArray:
    """Evaluate a non-negative 1D polynomial CAP ``W(x)`` in hartree.

    The physical interior has ``W(x) == 0`` identically. Raises ``ValueError``
    if the absorbing margins leave no strictly positive physical interior or if
    any coordinate lies outside ``[x_min, x_max]``.
    """

    lower = _finite_real("x_min", x_min)
    upper = _finite_real("x_max", x_max)
    if upper <= lower:
        raise ValueError("x_max must be greater than x_min")
    if sides not in ("both", "left", "right"):
        raise ValueError(f"sides must be 'both', 'left', or 'right', got {sides!r}")

    length = upper - lower
    required_width = 2.0 * spec.width_bohr if sides == "both" else spec.width_bohr
    if required_width >= length:
        raise ValueError(
            "CAP width must leave a strictly positive physical interior "
            f"(required < {length:g} bohr, got {required_width:g} bohr)"
        )

    coords = _real_1d_array("coordinates", coordinates)
    pad = _BOUND_TOLERANCE * length
    if float(coords.min()) < lower - pad or float(coords.max()) > upper + pad:
        raise ValueError("coordinates must lie inside [x_min, x_max]")

    distance = np.zeros_like(coords, dtype=np.float64)
    if sides in ("both", "left"):
        left_inner = lower + spec.width_bohr
        distance = np.maximum(distance, left_inner - coords)
    if sides in ("both", "right"):
        right_inner = upper - spec.width_bohr
        distance = np.maximum(distance, coords - right_inner)

    scaled = np.clip(distance / spec.width_bohr, 0.0, 1.0)
    return np.asarray(spec.strength_hartree * (scaled**spec.order), dtype=np.float64)


def cap_profile_2d(
    x: ArrayLike,
    y: ArrayLike,
    *,
    x_min: float,
    x_max: float,
    y_min: float,
    y_max: float,
    spec: PolynomialCapSpec,
    x_sides: CapSide = "both",
    y_sides: CapSide = "both",
) -> FloatArray:
    """Additive 2D polynomial CAP ``W(x, y) = W_x(x) + W_y(y)`` with shape ``(nx, ny)``."""

    wx = cap_profile_1d(x, x_min=x_min, x_max=x_max, spec=spec, sides=x_sides)
    wy = cap_profile_1d(y, x_min=y_min, x_max=y_max, spec=spec, sides=y_sides)
    return np.asarray(wx[:, None] + wy[None, :], dtype=np.float64)


def cap_profile_3d(
    x: ArrayLike,
    y: ArrayLike,
    z: ArrayLike,
    *,
    x_min: float,
    x_max: float,
    y_min: float,
    y_max: float,
    z_min: float,
    z_max: float,
    spec: PolynomialCapSpec,
) -> FloatArray:
    """Additive 3D polynomial CAP ``W_x(x) + W_y(y) + W_z(z)`` with shape ``(nx, ny, nz)``."""

    wx = cap_profile_1d(x, x_min=x_min, x_max=x_max, spec=spec)
    wy = cap_profile_1d(y, x_min=y_min, x_max=y_max, spec=spec)
    wz = cap_profile_1d(z, x_min=z_min, x_max=z_max, spec=spec)
    return np.asarray(wx[:, None, None] + wy[None, :, None] + wz[None, None, :], dtype=np.float64)


def strang_absorption_weights(absorber: ArrayLike, dt: float) -> tuple[FloatArray, FloatArray]:
    """Exact pre-step and post-step weights closing the Strang CAP norm ledger.

    For ``psi^{n+1} = exp(-dt W / 2) U_T exp(-dt W / 2) psi^n``, the exact
    probability removed during step ``n`` is
    ``dV * sum(first * |psi^n|^2 + last * |psi^{n+1}|^2)`` where
    ``first = -expm1(-dt * W)`` and ``last = expm1(dt * W)``.
    """

    step = _positive_real("dt", dt)
    if np.iscomplexobj(absorber):
        raise ValueError("absorber must be real")
    w = np.asarray(absorber, dtype=np.float64)
    if w.size == 0 or not np.all(np.isfinite(w)):
        raise ValueError("absorber must be a non-empty finite array")
    if float(w.min()) < 0.0:
        raise ValueError("absorber must be non-negative")
    product = step * w
    first = np.asarray(-np.expm1(-product), dtype=np.float64)
    last = np.asarray(np.expm1(product), dtype=np.float64)
    return first, last


def cn_absorption_step_diagnostics(
    psi_old: ArrayLike,
    psi_new: ArrayLike,
    *,
    dx: float,
    dt: float,
    absorber: ArrayLike,
    periodic: bool = False,
) -> CapStepDiagnostics:
    """Local residual and step absorbed probability of Crank-Nicolson with ``-i W``."""

    spacing = _positive_real("dx", dx)
    step = _positive_real("dt", dt)
    old = np.asarray(psi_old, dtype=np.complex128)
    new = np.asarray(psi_new, dtype=np.complex128)
    w = _real_1d_array("absorber", absorber)
    if old.ndim != 1 or new.ndim != 1 or old.shape != new.shape or old.shape != w.shape:
        raise ValueError("psi_old, psi_new, and absorber must be 1D arrays of equal length")
    if not (np.all(np.isfinite(old)) and np.all(np.isfinite(new))):
        raise ValueError("wavefunction arrays must be finite")
    if float(w.min()) < 0.0:
        raise ValueError("absorber must be non-negative")

    middle = 0.5 * (old + new)
    if periodic:
        edge_current = np.imag(np.conj(middle) * np.roll(middle, -1)) / spacing
        divergence = (edge_current - np.roll(edge_current, 1)) / spacing
    else:
        edge_current = np.zeros(middle.size + 1, dtype=np.float64)
        edge_current[1:-1] = np.imag(np.conj(middle[:-1]) * middle[1:]) / spacing
        divergence = np.diff(edge_current) / spacing

    drho_dt = (np.abs(new) ** 2 - np.abs(old) ** 2) / step
    sink = 2.0 * w * (np.abs(middle) ** 2)
    residual = drho_dt + divergence + sink
    return CapStepDiagnostics(
        max_local_residual=float(np.max(np.abs(residual))),
        absorbed_step=float(step * spacing * np.sum(sink)),
    )


def crank_nicolson_cap_1d(
    grid: Grid1D,
    potential: ArrayLike,
    psi0: ArrayLike,
    *,
    absorber: ArrayLike,
    dt: float,
    steps: int,
) -> CapRunResult1D:
    """Propagate a 1D wavefunction under ``H - i W`` with Crank-Nicolson and exact CAP ledger."""

    step = _positive_real("dt", dt)
    step_count = _positive_int("steps", steps)
    v = _real_1d_array("potential", potential)
    w = _real_1d_array("absorber", absorber)
    psi = np.asarray(psi0, dtype=np.complex128).copy()
    if v.shape != (grid.points,) or w.shape != (grid.points,) or psi.shape != (grid.points,):
        raise ValueError(f"potential, absorber, and psi0 must have shape ({grid.points},)")
    if not np.all(np.isfinite(psi)):
        raise ValueError("psi0 must be finite")
    if float(w.min()) < 0.0:
        raise ValueError("absorber must be non-negative")

    hamiltonian = csc_matrix(-0.5 * grid.laplacian() + diags(v - 1j * w, format="csc"))
    ident = identity(grid.points, dtype=np.complex128, format="csc")
    lhs = splu(csc_matrix(ident + 0.5j * step * hamiltonian))
    rhs = csc_matrix(ident - 0.5j * step * hamiltonian)

    periodic = isinstance(grid, PeriodicGrid1D)
    initial_norm = float(grid.norm(psi) ** 2)
    absorbed = 0.0
    worst_local = 0.0
    for _ in range(step_count):
        nxt = np.asarray(lhs.solve(rhs @ psi), dtype=np.complex128)
        diag = cn_absorption_step_diagnostics(
            psi, nxt, dx=grid.dx, dt=step, absorber=w, periodic=periodic
        )
        absorbed += diag.absorbed_step
        worst_local = max(worst_local, diag.max_local_residual)
        psi = nxt

    final_norm = float(grid.norm(psi) ** 2)
    return CapRunResult1D(
        psi_final=psi,
        initial_norm=initial_norm,
        final_norm=final_norm,
        absorbed_norm=absorbed,
        global_balance_error=abs(final_norm - initial_norm + absorbed),
        max_local_residual=worst_local,
    )
