"""Closed forms for the M2 physics review (hbar = m_e = 1). Independent of quviz and of reference.py."""

import math

import numpy as np
from scipy.integrate import quad
from scipy.optimize import brentq
from scipy.special import eval_hermite, erfc


def infinite_well(n, width):
    return (n * math.pi / width) ** 2 / 2


def infinite_well_discrete(n, width, dx):
    """Exact spectrum of the three-point matrix: (2/dx^2) sin^2(n pi dx / 2L)."""
    return 2 / dx**2 * math.sin(n * math.pi * dx / (2 * width)) ** 2


def harmonic(n, omega=1.0):
    return (n + 0.5) * omega


def hermite_function(n, x, omega=1.0):
    """(-1)^n times the normalised Hermite function: first lobe from the left positive."""
    xi = math.sqrt(omega) * np.asarray(x)
    norm = (omega / math.pi) ** 0.25 / math.sqrt(2.0**n * math.factorial(n))
    return (-1) ** n * norm * eval_hermite(n, xi) * np.exp(-(xi**2) / 2)


def harmonic_turning_point(n, omega=1.0):
    return math.sqrt((2 * n + 1) / omega)


def harmonic_forbidden(n, omega=1.0):
    """Probability beyond both classical turning points, by quadrature of the Hermite function."""
    xt = harmonic_turning_point(n, omega)
    return 2 * quad(lambda x: hermite_function(n, x, omega) ** 2, xt, np.inf, limit=200)[0]


def finite_well(depth, half_width=1.0):
    """Bound levels (E, parity, P outside |x| < a, 1/kappa) of V = -depth on |x| < a."""
    z0 = half_width * math.sqrt(2 * depth)
    levels = []
    for j in range(math.ceil(2 * z0 / math.pi)):
        lo, hi = j * math.pi / 2 + 1e-12, min((j + 1) * math.pi / 2, z0) - 1e-12

        def f(z, j=j):
            tail = math.sqrt(max(z0**2 - z**2, 0.0))
            return z * math.tan(z) - tail if j % 2 == 0 else -z / math.tan(z) - tail

        z = brentq(f, lo, hi, xtol=1e-15)
        k, energy = z / half_width, z**2 / (2 * half_width**2) - depth
        kappa = math.sqrt(-2 * energy)
        trig = math.cos(k * half_width) if j % 2 == 0 else math.sin(k * half_width)
        sign = 1 if j % 2 == 0 else -1
        inside = half_width + sign * math.sin(2 * k * half_width) / (2 * k)
        levels.append((energy, "even" if j % 2 == 0 else "odd", trig**2 / kappa / (inside + trig**2 / kappa), 1 / kappa))
    return levels


def double_well(depth, width, separation, count):
    """Levels of V = -depth on b/2 < |x| < b/2 + width: cosh/sinh in the barrier, psi' + kappa psi = 0 outside."""

    def mismatch(energy, parity):
        k, kappa = math.sqrt(2 * (energy + depth)), math.sqrt(-2 * energy)
        t = math.tanh(kappa * separation / 2)
        psi, slope = (1.0, kappa * t) if parity == "even" else (t, kappa)  # divided by cosh(kappa b/2)
        end, end_slope = psi * math.cos(k * width) + slope / k * math.sin(k * width), -psi * k * math.sin(k * width) + slope * math.cos(k * width)
        return end_slope + kappa * end

    grid = np.linspace(-depth + 1e-9, -1e-9, 20001)
    roots = []
    for parity in ("even", "odd"):
        values = [mismatch(e, parity) for e in grid]
        roots += [brentq(mismatch, grid[i], grid[i + 1], args=(parity,), xtol=1e-15)
                  for i in range(len(grid) - 1) if values[i] * values[i + 1] < 0]
    return sorted(roots)[:count]


def barrier_transmission(energy, height, width):
    if energy <= 0:
        return 0.0
    if abs(energy - height) < 1e-12:
        return 1 / (1 + height * width**2 / 2)
    if energy < height:
        kappa = math.sqrt(2 * (height - energy))
        return 1 / (1 + height**2 * math.sinh(kappa * width) ** 2 / (4 * energy * (height - energy)))
    q = math.sqrt(2 * (energy - height))
    return 1 / (1 + height**2 * math.sin(q * width) ** 2 / (4 * energy * (energy - height)))


def momentum_averaged_transmission(k0, sigma_k, height, width):
    """Average of T(k^2/2) over the Gaussian |phi(k)|^2 (mean k0, std sigma_k), k > 0 only."""
    density = lambda k: math.exp(-((k - k0) ** 2) / (2 * sigma_k**2)) / math.sqrt(2 * math.pi * sigma_k**2)
    edge = math.sqrt(2 * height)
    lo, hi = max(1e-12, k0 - 12 * sigma_k), k0 + 12 * sigma_k
    points = [edge] if lo < edge < hi else None
    return quad(lambda k: density(k) * barrier_transmission(k * k / 2, height, width), lo, hi, points=points, limit=400)[0]


def free_gaussian_mean(x0, k0, t):
    return x0 + k0 * t


def free_gaussian_width(sigma0, t):
    return sigma0 * math.sqrt(1 + (t / (2 * sigma0**2)) ** 2)


def periodized_density(x, t, period, x0, sigma0, k0):
    """Sum complex Gaussian images before squaring, including interference at the seam."""
    width = 1 + 1j * t / (2 * sigma0**2)
    norm = (2 * math.pi * sigma0**2) ** (-0.25) / np.sqrt(width)
    total = np.zeros_like(x, dtype=complex)
    for image in range(-3, 4):
        position = x + image * period
        phase = k0 * position - k0**2 * t / 2
        total += norm * np.exp(-((position - x0 - k0 * t) ** 2) / (4 * sigma0**2 * width) + 1j * phase)
    return np.abs(total) ** 2


def coherent_mean(x0, omega, t):
    return x0 * math.cos(omega * t)


def ring_energy(m):
    return m * m / 2


def ring_current(m):
    return m / (2 * math.pi)


def ring_discrete(m, points):
    """Three-point energy (2/dx^2) sin^2(m dx/2) and edge current sin(m dx)/(2 pi dx) on 2 pi / points."""
    dx = 2 * math.pi / points
    return 2 / dx**2 * math.sin(m * dx / 2) ** 2, math.sin(m * dx) / (2 * math.pi * dx)


def two_level_right(t, delta_e, c):
    return 0.5 + c * math.cos(delta_e * t)


def group_velocity(k, dx):
    """Group velocity of the three-point dispersion E = (1 - cos k dx)/dx^2."""
    return math.sin(k * dx) / dx


def strang_frequency(dt, omega=1.0):
    """Effective frequency of Strang splitting on the harmonic oscillator: cos(w dt) = 1 - (omega dt)^2/2."""
    return math.acos(1 - (omega * dt) ** 2 / 2) / dt


def erfc_one():
    return erfc(1.0)
