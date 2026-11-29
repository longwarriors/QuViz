"""Closed-form references for the one-dimensional lab (electron atomic units, ħ = mₑ = 1).

Every function here is independent of the numerical solvers: this module never
imports `quviz.solvers.eigen` or `quviz.solvers.propagate`, so a solver result
compared against it is compared against separately derived physics. Lengths
are in bohr, energies in hartree and times in ħ/Eₕ.

Conventions shared with the solvers:

- Harmonic-oscillator eigenfunctions carry the lab's sign convention (the first
  significant value from the left is positive), so `harmonic_eigenfunction` is
  (-1)ⁿ times the textbook normalised Hermite function.
- Wave packets are `exp(-(x - x0)**2 / (4 sigma0**2) + 1j * k0 * x)`, so `sigma0` is
  the standard deviation of |ψ|² and the momentum spread is `1 / (2 sigma0)`.
- The ring has radius 1 (period 2π): `E_m = m²/2` and `j_m = m / 2π`.
"""

from __future__ import annotations

import math
from numbers import Integral, Real
from typing import Literal

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy.integrate import quad
from scipy.optimize import brentq

type FloatArray = NDArray[np.float64]
type ComplexArray = NDArray[np.complex128]


def _integer(name: str, value: object, minimum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, Integral) or int(value) < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}")
    return int(value)


def _signed_integer(name: str, value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, Integral):
        raise ValueError(f"{name} must be an integer")
    return int(value)


def _positive(name: str, value: object) -> float:
    number = _finite(name, value)
    if number <= 0.0:
        raise ValueError(f"{name} must be positive and finite")
    return number


def _finite(name: str, value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise ValueError(f"{name} must be a real number")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"{name} must be finite")
    return number


def _finite_array(name: str, value: ArrayLike) -> FloatArray:
    array = np.asarray(value)
    if array.dtype.kind not in "fiu" or not np.all(np.isfinite(array)):
        raise ValueError(f"{name} must contain finite real numbers")
    return np.asarray(array, dtype=np.float64)


def infinite_well_energy(n: int, width: float) -> float:
    """Continuum level `n²π² / (2 L²)` of the infinite well of width `L` (n ≥ 1)."""

    level = _integer("n", n, 1)
    length = _positive("width", width)
    return level**2 * math.pi**2 / (2.0 * length**2)


def infinite_well_discrete_energy(n: int, width: float, dx: float) -> float:
    """Exact eigenvalue `(2/dx²) sin²(nπ dx / (2L))` of the three-point Dirichlet matrix."""

    level = _integer("n", n, 1)
    length = _positive("width", width)
    spacing = _positive("dx", dx)
    return 2.0 / spacing**2 * math.sin(level * math.pi * spacing / (2.0 * length)) ** 2


def harmonic_energy(n: int, omega: float) -> float:
    """Oscillator level `ω (n + ½)` (n ≥ 0)."""

    return _positive("omega", omega) * (_integer("n", n, 0) + 0.5)


def harmonic_eigenfunction(n: int, x: ArrayLike, omega: float) -> FloatArray:
    """Normalised oscillator eigenfunction with the lab sign convention.

    Returns `(-1)**n` times the textbook Hermite function, so the first
    significant lobe from the left is positive. The Hermite functions are
    built by the stable three-term recurrence on `ξ = sqrt(ω) x`.
    """

    level = _integer("n", n, 0)
    frequency = _positive("omega", omega)
    xi = math.sqrt(frequency) * _finite_array("x", x)
    with np.errstate(under="ignore"):
        previous = np.zeros_like(xi)
        current = math.pi**-0.25 * np.exp(-0.5 * xi**2)
        for j in range(level):
            following = math.sqrt(2.0 / (j + 1)) * xi * current - math.sqrt(j / (j + 1)) * previous
            previous, current = current, following
    return np.asarray((-1) ** level * frequency**0.25 * current, dtype=np.float64)


def harmonic_turning_point(n: int, omega: float) -> float:
    """Classical turning point `sqrt((2n + 1) / ω)` where `½ω²x² = ω(n + ½)`."""

    return math.sqrt((2 * _integer("n", n, 0) + 1) / _positive("omega", omega))


def finite_well_levels(depth: float, half_width: float) -> FloatArray:
    """All bound levels of `V = -depth` on `|x| < half_width` (0 outside), ascending.

    With `z0 = a sqrt(2 V0)` there are `ceil(2 z0 / π)` bound states; the roots of
    `z tan z = sqrt(z0² - z²)` (even) and `-z cot z = sqrt(z0² - z²)` (odd) give
    `E = z² / (2a²) - V0`.
    """

    well_depth = _positive("depth", depth)
    a = _positive("half_width", half_width)
    z0 = a * math.sqrt(2.0 * well_depth)
    count = math.ceil(2.0 * z0 / math.pi)

    # z = z0 cos(theta) and κa = z0 sin(theta) remove the poles and avoid
    # cancellation in a weakly bound energy close to zero.
    def phase(theta: float, index: int) -> float:
        return z0 * math.cos(theta) - theta - index * (math.pi / 2)

    angles = [
        brentq(phase, 0.0, math.pi / 2, args=(index,), xtol=np.finfo(float).tiny)
        for index in range(count)
    ]
    return np.asarray([-well_depth * math.sin(theta) ** 2 for theta in angles])


def finite_well_outside_probability(
    depth: float, half_width: float, energy: float, parity: Literal["even", "odd"]
) -> float:
    """Probability outside `|x| < a` of the finite-well bound state at `energy`.

    With `k = sqrt(2(E + V0))` and `κ = sqrt(-2E)`, the even state is `cos kx`
    inside and `cos(ka) e^{-κ(|x|-a)}` outside, the odd state the same with sine.
    """

    well_depth = _positive("depth", depth)
    a = _positive("half_width", half_width)
    level = _finite("energy", energy)
    if not -well_depth < level < 0.0:
        raise ValueError("energy must lie strictly between -depth and 0")
    k = math.sqrt(2.0 * (level + well_depth))
    kappa = math.sqrt(-2.0 * level)
    if parity == "even":
        inside = a + math.sin(2.0 * k * a) / (2.0 * k)
        outside = math.cos(k * a) ** 2 / kappa
    elif parity == "odd":
        inside = a - math.sin(2.0 * k * a) / (2.0 * k)
        outside = math.sin(k * a) ** 2 / kappa
    else:
        raise ValueError("parity must be 'even' or 'odd'")
    return outside / (inside + outside)


def double_well_levels(
    depth: float, well_width: float, separation: float, count: int
) -> FloatArray:
    """Lowest `count` bound levels of two wells `V = -depth`, each `well_width` wide, `separation` apart.

    For `x >= 0` the barrier solution is `cosh κx` (even) or `sinh κx` (odd),
    scaled by `1 / cosh(κb/2)`; it is carried through the well and must leave
    with `ψ' + κψ = 0`. For each parity the matching phase crosses successive
    multiples of π monotonically, giving a separate bracket for each root.

    Raises:
        ValueError: fewer than `count` bound levels exist.
    """

    well_depth = _positive("depth", depth)
    width = _positive("well_width", well_width)
    gap = _finite("separation", separation)
    if gap < 0.0:
        raise ValueError("separation must be non-negative")
    wanted = _integer("count", count, 1)
    wave = math.sqrt(2.0 * well_depth)

    def phase(theta: float, odd: bool, index: int) -> float:
        # k and κ inside/outside the well. The well solution is cos(kx - entry)
        # measured from its inner edge; the outside matching angle is theta.
        k = wave * math.cos(theta)
        kappa = wave * math.sin(theta)
        tangent = math.tanh(kappa * gap / 2)
        if odd:
            # ψ / ψ' = tanh(κb/2) / κ, including the E -> 0 limit.
            ratio = tangent / kappa if kappa else gap / 2
            entry = math.atan2(1.0, k * ratio)
        else:
            entry = math.atan2(kappa * tangent, k)
        return k * width - entry - theta - index * math.pi

    if gap == 0.0:
        levels = finite_well_levels(well_depth, width).tolist()
    else:
        levels = []
        for n in range(wanted):
            # Bound levels in a symmetric one-dimensional well alternate parity.
            args = (bool(n % 2), n // 2)
            if phase(0.0, *args) <= 0.0:
                break
            theta = brentq(phase, 0.0, math.pi / 2, args=args, xtol=np.finfo(float).tiny)
            levels.append(-well_depth * math.sin(theta) ** 2)
    if len(levels) < wanted:
        raise ValueError(f"only {len(levels)} bound levels exist, {wanted} requested")
    return np.asarray(levels[:wanted], dtype=np.float64)


def barrier_transmission(energy: float, height: float, width: float) -> float:
    """Transmission `T(E)` through `V = height` on an interval of length `width`.

    `E < V0`: `1 / (1 + V0² sinh²(κw) / (4E(V0 - E)))`; `E = V0`:
    `1 / (1 + V0 w² / 2)`; `E > V0`: `1 / (1 + V0² sin²(qw) / (4E(E - V0)))`.
    """

    level = _positive("energy", energy)
    barrier = _finite("height", height)
    length = _positive("width", width)
    if barrier == 0.0:
        return 1.0
    if level < barrier:
        kappa = math.sqrt(2.0 * (barrier - level))
        # Divide through by cosh² so an opaque barrier can underflow to zero.
        decay = math.exp(-2.0 * kappa * length)
        sech_squared = 4.0 * decay / (1.0 + decay) ** 2
        incident = 4.0 * (level / barrier) * ((barrier - level) / barrier) * sech_squared
        return incident / (incident + math.tanh(kappa * length) ** 2)
    if level == barrier:
        return 1.0 / (1.0 + barrier * length**2 / 2.0)
    q = math.sqrt(2.0 * (level - barrier))
    return 1.0 / (1.0 + barrier**2 * math.sin(q * length) ** 2 / (4.0 * level * (level - barrier)))


def momentum_averaged_transmission(k0: float, sigma_k: float, height: float, width: float) -> float:
    """`∫_0^∞ T(k²/2) g(k) dk` for the Gaussian momentum density `g = N(k0, sigma_k²)`.

    Only `k > 0` contributes: the left-moving components never reach the
    barrier from the left. Integrating in standard deviations keeps narrow
    packets resolved; beyond 39 standard deviations the density underflows.
    """

    centre = _finite("k0", k0)
    spread = _positive("sigma_k", sigma_k)
    barrier = _finite("height", height)
    length = _positive("width", width)
    lower = max(-39.0, -centre / spread)
    if lower >= 39.0:
        return 0.0

    def integrand(z: float) -> float:
        k = centre + spread * z
        density = math.exp(-0.5 * z * z) / math.sqrt(2.0 * math.pi)
        return barrier_transmission(0.5 * k * k, barrier, length) * density

    value, _ = quad(integrand, lower, 39.0, epsabs=1e-300, epsrel=1e-12, limit=400)
    return float(value)


def free_gaussian_mean(x0: float, k0: float, t: float) -> float:
    """`<x>(t) = x0 + k0 t` for a free packet."""

    return _finite("x0", x0) + _finite("k0", k0) * _finite("t", t)


def free_gaussian_width(sigma0: float, t: float) -> float:
    """`sigma(t) = sigma0 sqrt(1 + (t / (2 sigma0²))²)`."""

    spread = _positive("sigma0", sigma0)
    return math.hypot(spread, 0.5 * _finite("t", t) / spread)


def _free_gaussian_amplitude(
    x: FloatArray, t: float, x0: float, sigma0: float, k0: float
) -> ComplexArray:
    tau = t / (2.0 * sigma0**2)
    factor = 1.0 + 1j * tau
    exponent = (
        -((x - x0 - k0 * t) ** 2) / (4.0 * sigma0**2 * factor) + 1j * k0 * x - 0.5j * k0**2 * t
    )
    with np.errstate(under="ignore"):
        amplitude = (2.0 * math.pi * sigma0**2) ** -0.25 * np.exp(exponent) / np.sqrt(factor)
    return np.asarray(amplitude, dtype=np.complex128)


def free_gaussian_density(
    x: ArrayLike, t: float, *, x0: float, sigma0: float, k0: float
) -> FloatArray:
    """`|ψ(x, t)|²` of the free packet: a normal density with mean `x0 + k0 t`, width `sigma(t)`."""

    positions = _finite_array("x", x)
    mean = free_gaussian_mean(x0, k0, t)
    width = free_gaussian_width(sigma0, t)
    with np.errstate(under="ignore"):
        density = np.exp(-0.5 * ((positions - mean) / width) ** 2) / (
            math.sqrt(2.0 * math.pi) * width
        )
    return np.asarray(density, dtype=np.float64)


def periodized_gaussian_density(
    x: ArrayLike,
    t: float,
    *,
    period: float,
    x0: float,
    sigma0: float,
    k0: float,
    images: int = 3,
) -> FloatArray:
    """`|Σ_j ψ(x + j·period, t)|²` over `j = -images … images`: the free packet on a ring.

    The images are summed as amplitudes, so any overlap between them interferes.
    """

    positions = _finite_array("x", x)
    length = _positive("period", period)
    count = _integer("images", images, 0)
    time = _finite("t", t)
    centre = _finite("x0", x0)
    spread = _positive("sigma0", sigma0)
    wavenumber = _finite("k0", k0)
    total = np.zeros(positions.shape, dtype=np.complex128)
    for j in range(-count, count + 1):
        total += _free_gaussian_amplitude(positions + j * length, time, centre, spread, wavenumber)
    return np.asarray(np.abs(total) ** 2, dtype=np.float64)


def coherent_state_mean(x0: float, omega: float, t: float) -> float:
    """`<x>(t) = x0 cos ωt` for the displaced oscillator ground state."""

    return _finite("x0", x0) * math.cos(_positive("omega", omega) * _finite("t", t))


def ring_energy(m: int) -> float:
    """`E_m = m²/2` on the ring of radius 1."""

    return 0.5 * _signed_integer("m", m) ** 2


def ring_current(m: int) -> float:
    """`j_m = m / 2π` for `e^{imx} / sqrt(2π)` on the ring of radius 1."""

    return _signed_integer("m", m) / (2.0 * math.pi)


def two_level_right_probability(t: ArrayLike, *, delta_e: float, c: float) -> FloatArray:
    """`P_R(t) = ½ + c cos(ΔE t)` for a two-level superposition of even and odd states."""

    times = _finite_array("t", t)
    return np.asarray(
        0.5 + _finite("c", c) * np.cos(_finite("delta_e", delta_e) * times), dtype=np.float64
    )
