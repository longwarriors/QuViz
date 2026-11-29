"""Closed forms of the 1D lab against independent numerical integration.

Nothing here calls `quviz.solvers`: each closed form in
`quviz.physics.one_dimensional` is checked against quadrature, an ODE shooting
integration or a plain numpy FFT written in this file.
"""

from __future__ import annotations

import math
from collections.abc import Callable

import numpy as np
import pytest
from scipy.integrate import quad, solve_ivp
from scipy.special import ndtr, roots_hermite, roots_legendre

from quviz.physics import one_dimensional as od


def _brackets_a_root(regions: list[tuple[float, float]], energy: float, parity: str) -> bool:
    """Shoot through (width, V) layers; the exterior matching residual changes sign at a root."""

    def residual(trial: float) -> float:
        state = [1.0, 0.0] if parity == "even" else [0.0, 1.0]
        for width, potential in regions:

            def rhs(x: float, y: list[float], potential: float = potential) -> list[float]:
                return [y[1], 2.0 * (potential - trial) * y[0]]

            solution = solve_ivp(rhs, (0.0, width), state, method="DOP853", rtol=1e-12, atol=1e-14)
            assert solution.success
            state = solution.y[:, -1]
        return float(state[1] + math.sqrt(-2.0 * trial) * state[0])

    below = residual(energy - 1e-7)
    above = residual(energy + 1e-7)
    return below * above < 0.0


def test_infinite_well_energy_is_the_rayleigh_quotient_of_the_sine_mode() -> None:
    for width in (2.0, 0.7):
        for n in range(1, 5):
            k = n * math.pi / width
            kinetic, _ = quad(lambda x, k=k: 0.5 * (k * math.cos(k * x)) ** 2, 0.0, width)
            norm, _ = quad(lambda x, k=k: math.sin(k * x) ** 2, 0.0, width)
            assert od.infinite_well_energy(n, width) == pytest.approx(kinetic / norm, rel=1e-12)


def test_infinite_well_discrete_energy_is_an_eigenvalue_of_the_three_point_matrix() -> None:
    width, dx = 2.0, 0.25
    x = np.arange(1, 8) * dx
    for n in range(1, 8):
        mode = np.sin(n * math.pi * x / width)
        padded = np.concatenate([[0.0], mode, [0.0]])
        applied = -0.5 * (padded[2:] - 2.0 * padded[1:-1] + padded[:-2]) / dx**2
        energy = od.infinite_well_discrete_energy(n, width, dx)
        assert np.max(np.abs(applied - energy * mode)) <= 1e-12
    assert od.infinite_well_discrete_energy(4, 2.0, 0.25) == pytest.approx(16.0, rel=1e-15)
    assert round(od.infinite_well_discrete_energy(7, 2.0, 0.25), 6) == 30.782073
    assert round(od.infinite_well_energy(7, 2.0), 6) == 60.451327


def test_harmonic_eigenfunctions_are_orthonormal_by_quadrature() -> None:
    omega = 2.5
    xi, weights = roots_hermite(48)
    # The products include the Hermite rule's weight exp(-xi²).
    dx_weights = weights * np.exp(xi**2) / math.sqrt(omega)
    basis = np.array(
        [od.harmonic_eigenfunction(n, xi / math.sqrt(omega), omega) for n in range(12)]
    )
    overlap = (basis * dx_weights) @ basis.T
    assert np.max(np.abs(overlap - np.eye(12))) <= 1e-10


@pytest.mark.parametrize("omega", [1.0, 2.5])
def test_harmonic_eigenfunctions_solve_the_oscillator_equation(omega: float) -> None:
    x = np.linspace(-4.0, 4.0, 161) / math.sqrt(omega)
    h = 1e-3
    for n in range(12):

        def psi(y: np.ndarray, n: int = n) -> np.ndarray:
            return od.harmonic_eigenfunction(n, y, omega)

        second = (
            -psi(x + 2 * h) + 16 * psi(x + h) - 30 * psi(x) + 16 * psi(x - h) - psi(x - 2 * h)
        ) / (12 * h * h)
        residual = (
            -0.5 * second + 0.5 * omega**2 * x**2 * psi(x) - od.harmonic_energy(n, omega) * psi(x)
        )
        assert np.max(np.abs(residual)) <= 1e-5 * omega**2


def test_harmonic_eigenfunctions_follow_the_lab_sign_convention() -> None:
    for n in range(12):
        left = -(od.harmonic_turning_point(n, 1.0) + 3.0)
        assert od.harmonic_eigenfunction(n, left, 1.0) > 0.0
        x = np.linspace(0.1, 3.0, 7)
        assert od.harmonic_eigenfunction(n, -x, 1.0) == pytest.approx(
            (-1) ** n * od.harmonic_eigenfunction(n, x, 1.0), rel=1e-12
        )


def test_harmonic_turning_point_is_where_the_potential_equals_the_level() -> None:
    for omega in (0.5, 1.0, 3.0):
        for n in range(6):
            x = od.harmonic_turning_point(n, omega)
            assert 0.5 * omega**2 * x**2 == pytest.approx(od.harmonic_energy(n, omega), rel=1e-14)


@pytest.mark.parametrize(
    ("depth", "expected"),
    [
        (10.0, [-9.180260, -6.779060, -3.054234]),
        (0.5, [-0.226877]),
        (20.0, [-19.082130, -16.353799, -11.907849, -5.997840, -0.027417]),
    ],
)
def test_finite_well_levels_match_the_spec_and_the_shooting_integration(
    depth: float, expected: list[float]
) -> None:
    levels = od.finite_well_levels(depth, 1.0)
    assert np.round(levels, 6).tolist() == expected
    assert len(levels) == math.ceil(2.0 * math.sqrt(2.0 * depth) / math.pi)

    for index, energy in enumerate(levels):
        assert _brackets_a_root([(1.0, -depth)], float(energy), "even" if index % 2 == 0 else "odd")


def test_every_one_dimensional_well_binds_at_least_one_state() -> None:
    levels = od.finite_well_levels(0.01, 1.0)
    assert len(levels) == 1
    assert -0.01 < levels[0] < 0.0


@pytest.mark.parametrize(
    ("depth", "index", "expected"),
    [(10.0, 0, 0.01551), (10.0, 1, 0.06879), (10.0, 2, 0.20008), (0.5, 0, 0.32639)],
)
def test_finite_well_outside_probability_matches_quadrature(
    depth: float, index: int, expected: float
) -> None:
    energy = float(od.finite_well_levels(depth, 1.0)[index])
    k = math.sqrt(2.0 * (energy + depth))
    kappa = math.sqrt(-2.0 * energy)
    shape = math.cos if index % 2 == 0 else math.sin
    inside, _ = quad(lambda x: shape(k * x) ** 2, 0.0, 1.0, epsabs=1e-14)
    outside, _ = quad(
        lambda x: shape(k) ** 2 * math.exp(-2.0 * kappa * (x - 1.0)), 1.0, np.inf, epsabs=1e-14
    )
    parity = "even" if index % 2 == 0 else "odd"
    value = od.finite_well_outside_probability(depth, 1.0, energy, parity)
    assert value == pytest.approx(outside / (inside + outside), abs=1e-12)
    assert round(value, 5) == expected


def test_double_well_reduces_to_the_single_well_when_the_barrier_vanishes() -> None:
    merged = od.double_well_levels(10.0, 1.0, 0.0, 3)
    assert merged == pytest.approx(od.finite_well_levels(10.0, 1.0), abs=1e-10)


def test_double_well_splittings_match_the_spec_and_fall_as_exp_minus_kappa_b() -> None:
    splittings = []
    for separation in (0.5, 1.0, 1.5):
        levels = od.double_well_levels(10.0, 1.0, separation, 4)
        splittings.append(float(levels[1] - levels[0]))

        for index, energy in enumerate(levels):
            assert _brackets_a_root(
                [(separation / 2, 0.0), (1.0, -10.0)],
                float(energy),
                "even" if index % 2 == 0 else "odd",
            )
    assert [round(s, 7) for s in splittings] == [0.3349295, 0.0471037, 0.0066167]
    single = float(od.finite_well_levels(10.0, 0.5)[0])
    kappa = math.sqrt(-2.0 * single)
    assert round(kappa, 4) == 3.9256
    assert splittings[0] / splittings[1] == pytest.approx(7.110, abs=5e-4)
    assert splittings[1] / splittings[2] == pytest.approx(math.exp(kappa / 2.0), rel=1e-3)


def test_double_well_resolves_an_exponentially_small_splitting() -> None:
    levels = od.double_well_levels(10.0, 1.0, 4.0, 2)
    assert 0.0 < levels[1] - levels[0] < 1e-6


def test_double_well_finds_the_weakly_bound_fourth_level_near_threshold() -> None:
    # This live-lattice level lies within the last 0.002% of the well depth.
    energy = float(od.double_well_levels(6.0, 1.0, 1.75, 4)[-1])
    assert -1e-4 < energy < -1e-5
    assert _brackets_a_root([(0.875, 0.0), (1.0, -6.0)], energy, "odd")


def test_double_well_refuses_more_levels_than_exist() -> None:
    with pytest.raises(ValueError, match="bound levels exist"):
        od.double_well_levels(2.0, 1.0, 0.5, 9)


def _transfer_transmission(energy: float, height: float, width: float) -> float:
    """1/|A|² from integrating the transmitted wave e^{ikx} back through the barrier."""

    k = math.sqrt(2.0 * energy)
    right = width / 2.0

    def rhs(x: float, y: np.ndarray) -> np.ndarray:
        return np.array([y[1], 2.0 * (height - energy) * y[0]])

    start = np.array([np.exp(1j * k * right), 1j * k * np.exp(1j * k * right)])
    solution = solve_ivp(rhs, (right, -right), start, method="DOP853", rtol=1e-12, atol=1e-14)
    value, slope = solution.y[0, -1], solution.y[1, -1]
    incident = 0.5 * (value + slope / (1j * k)) * np.exp(1j * k * right)
    return float(1.0 / abs(incident) ** 2)


@pytest.mark.parametrize(
    ("energy", "height", "width"),
    [(0.5, 1.0, 1.0), (0.5, 1.0, 2.0), (1.0, 1.0, 1.0), (2.0, 1.0, 1.0), (1.3, 2.5, 0.7)],
)
def test_barrier_transmission_matches_the_transfer_integration(
    energy: float, height: float, width: float
) -> None:
    assert od.barrier_transmission(energy, height, width) == pytest.approx(
        _transfer_transmission(energy, height, width), abs=1e-9
    )


def test_barrier_transmission_is_continuous_at_the_barrier_top_and_one_without_a_barrier() -> None:
    at_top = od.barrier_transmission(1.0, 1.0, 1.0)
    assert at_top == pytest.approx(2.0 / 3.0, rel=1e-15)
    assert od.barrier_transmission(1.0 - 1e-7, 1.0, 1.0) == pytest.approx(at_top, abs=1e-6)
    assert od.barrier_transmission(1.0 + 1e-7, 1.0, 1.0) == pytest.approx(at_top, abs=1e-6)
    assert od.barrier_transmission(0.3, 0.0, 2.0) == 1.0
    assert od.barrier_transmission(0.5, 1.0, 360.0) == pytest.approx(
        4 * math.exp(-720.0), abs=1e-322
    )


@pytest.mark.parametrize(
    ("energy", "width", "averaged", "at_centre"),
    [
        (0.5, 1.0, 0.41976, 0.41997),
        (0.5, 2.0, 0.07597, 0.07065),
        (1.0, 1.0, 0.66447, 0.66667),
        (2.0, 1.0, 0.88923, 0.89130),
    ],
)
def test_momentum_averaged_transmission_matches_a_dense_trapezoid(
    energy: float, width: float, averaged: float, at_centre: float
) -> None:
    k0, sigma_k = math.sqrt(2.0 * energy), 0.1
    k = np.linspace(k0 - 9 * sigma_k, k0 + 9 * sigma_k, 36001)
    weights = np.exp(-0.5 * ((k - k0) / sigma_k) ** 2) / (sigma_k * math.sqrt(2.0 * math.pi))
    transmission = np.array([od.barrier_transmission(0.5 * q * q, 1.0, width) for q in k])
    trapezoid = float(np.trapezoid(transmission * weights, k))
    value = od.momentum_averaged_transmission(k0, sigma_k, 1.0, width)
    assert value == pytest.approx(trapezoid, abs=1e-9)
    assert round(value, 5) == averaged
    assert round(od.barrier_transmission(energy, 1.0, width), 5) == at_centre


def test_momentum_average_counts_only_right_moving_components() -> None:
    assert od.momentum_averaged_transmission(0.2, 0.3, 0.0, 1.0) == pytest.approx(
        float(ndtr(0.2 / 0.3)), abs=1e-10
    )
    assert od.momentum_averaged_transmission(-9.0, 0.1, 1.0, 1.0) == 0.0
    assert od.momentum_averaged_transmission(-13.0, 1.0, 0.0, 1.0) == pytest.approx(
        float(ndtr(-13.0)), rel=1e-10, abs=0.0
    )


def test_free_gaussian_density_matches_numpy_fft_propagation() -> None:
    x0, sigma0, k0, t = -10.0, 2.0, 2.0, 12.0
    x = np.linspace(-200.0, 200.0, 8192, endpoint=False)
    dx = x[1] - x[0]
    psi0 = (2 * math.pi * sigma0**2) ** -0.25 * np.exp(
        -((x - x0) ** 2) / (4 * sigma0**2) + 1j * k0 * x
    )
    k = 2 * math.pi * np.fft.fftfreq(x.size, d=dx)
    psi = np.fft.ifft(np.exp(-0.5j * k**2 * t) * np.fft.fft(psi0))
    density = od.free_gaussian_density(x, t, x0=x0, sigma0=sigma0, k0=k0)
    assert np.max(np.abs(np.abs(psi) ** 2 - density)) <= 1e-12
    mean, _ = quad(
        lambda y: y * float(od.free_gaussian_density(y, t, x0=x0, sigma0=sigma0, k0=k0)),
        -60.0,
        80.0,
        points=[14.0],
    )
    variance, _ = quad(
        lambda y: (
            (y - 14.0) ** 2 * float(od.free_gaussian_density(y, t, x0=x0, sigma0=sigma0, k0=k0))
        ),
        -60.0,
        80.0,
        points=[14.0],
    )
    assert od.free_gaussian_mean(x0, k0, t) == 14.0
    assert mean == pytest.approx(14.0, abs=1e-10)
    assert math.sqrt(variance) == pytest.approx(od.free_gaussian_width(sigma0, t), rel=1e-10)


@pytest.mark.parametrize("k0", [2.0, 4.0])
def test_periodized_gaussian_density_matches_numpy_fft_on_the_ring(k0: float) -> None:
    x = np.linspace(-40.0, 40.0, 400, endpoint=False)
    dx = x[1] - x[0]
    psi0 = (8 * math.pi) ** -0.25 * np.exp(-((x + 10.0) ** 2) / 16.0 + 1j * k0 * x)
    k = 2 * math.pi * np.fft.fftfreq(x.size, d=dx)
    psi = np.fft.ifft(np.exp(-0.5j * k**2 * 12.0) * np.fft.fft(psi0))
    density = od.periodized_gaussian_density(x, 12.0, period=80.0, x0=-10.0, sigma0=2.0, k0=k0)
    assert math.sqrt(float(np.sum((np.abs(psi) ** 2 - density) ** 2) * dx)) <= 1e-9
    assert float(np.sum(density) * dx) == pytest.approx(1.0, abs=1e-12)


def test_coherent_state_mean_matches_a_hermite_expansion_by_quadrature() -> None:
    x0, omega = 3.0, 1.0
    nodes, weights = roots_legendre(160)
    # Gauss-Legendre on [-12, 15] for the overlaps with the displaced ground state.
    x = 1.5 + 13.5 * nodes
    incident = math.pi**-0.25 * np.exp(-0.5 * (x - x0) ** 2)
    weighted = 13.5 * weights * incident
    coefficients = [np.dot(od.harmonic_eigenfunction(n, x, omega), weighted) for n in range(31)]
    energies = [od.harmonic_energy(n, omega) for n in range(31)]
    grid = np.linspace(-12.0, 15.0, 6001)
    basis = np.array([od.harmonic_eigenfunction(n, grid, omega) for n in range(31)])
    for t in (0.0, 0.7, 2.0, math.pi):
        phases = np.array(
            [c * np.exp(-1j * e * t) for c, e in zip(coefficients, energies, strict=True)]
        )
        density = np.abs(phases @ basis) ** 2
        mean = float(np.trapezoid(grid * density, grid))
        assert mean == pytest.approx(od.coherent_state_mean(x0, omega, t), abs=1e-9)


def test_ring_energy_and_current_of_the_plane_waves() -> None:
    for m in (-3, -1, 0, 2, 3):
        kinetic, _ = quad(lambda x, m=m: 0.5 * m * m / (2 * math.pi), 0.0, 2 * math.pi)
        assert od.ring_energy(m) == pytest.approx(kinetic, rel=1e-14, abs=1e-15)
        x, h = 0.4, 1e-6
        psi = np.exp(1j * m * np.array([x - h, x, x + h])) / math.sqrt(2 * math.pi)
        current = float(np.imag(np.conj(psi[1]) * (psi[2] - psi[0]) / (2 * h)))
        assert od.ring_current(m) == pytest.approx(current, abs=1e-9)
    assert od.ring_current(1) == pytest.approx(1 / (2 * math.pi))


def test_two_level_right_probability_matches_the_superposed_density() -> None:
    c, _ = quad(
        lambda x: float(
            od.harmonic_eigenfunction(0, x, 1.0) * od.harmonic_eigenfunction(1, x, 1.0)
        ),
        0.0,
        np.inf,
    )
    times = np.array([0.0, 0.5, 1.3, 2.9])
    predicted = od.two_level_right_probability(times, delta_e=1.0, c=c)
    for t, value in zip(times, predicted, strict=True):
        right, _ = quad(
            lambda x, t=t: float(
                abs(
                    (
                        od.harmonic_eigenfunction(0, x, 1.0) * np.exp(-0.5j * t)
                        + od.harmonic_eigenfunction(1, x, 1.0) * np.exp(-1.5j * t)
                    )
                    / math.sqrt(2.0)
                )
                ** 2
            ),
            0.0,
            np.inf,
        )
        assert value == pytest.approx(right, abs=1e-10)


@pytest.mark.parametrize(
    "call",
    [
        lambda: od.infinite_well_energy(0, 2.0),
        lambda: od.infinite_well_energy(True, 2.0),
        lambda: od.infinite_well_discrete_energy(1, 2.0, 0.0),
        lambda: od.harmonic_energy(-1, 1.0),
        lambda: od.harmonic_eigenfunction(0, 0.0, -1.0),
        lambda: od.harmonic_eigenfunction(0, [0.0, np.nan], 1.0),
        lambda: od.finite_well_levels(float("nan"), 1.0),
        lambda: od.finite_well_outside_probability(10.0, 1.0, 0.5, "even"),
        lambda: od.finite_well_outside_probability(10.0, 1.0, -1.0, "both"),
        lambda: od.double_well_levels(10.0, 1.0, -0.5, 2),
        lambda: od.barrier_transmission(0.0, 1.0, 1.0),
        lambda: od.momentum_averaged_transmission(1.0, 0.0, 1.0, 1.0),
        lambda: od.momentum_averaged_transmission(-90.0, 1.0, 1.0, -1.0),
        lambda: od.free_gaussian_width(0.0, 1.0),
        lambda: od.periodized_gaussian_density(0.0, 1.0, period=0.0, x0=0.0, sigma0=1.0, k0=0.0),
        lambda: od.ring_energy(1.5),
        lambda: od.ring_current(False),
        lambda: od.two_level_right_probability(0.0, delta_e=float("inf"), c=0.1),
        lambda: od.two_level_right_probability([np.nan], delta_e=1.0, c=0.1),
    ],
)
def test_references_reject_inputs_outside_their_domain(call: Callable[[], object]) -> None:
    with pytest.raises(ValueError):
        call()
