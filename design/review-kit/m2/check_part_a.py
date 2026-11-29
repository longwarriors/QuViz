"""Compare Part A to the independent E0 calculation, before the Part B routes exist.

    uv run --locked --no-sync python -B design/review-kit/m2/check_part_a.py

This is a consumer of the kit. The independent run_kit.py never calls this script
or uses a production result as its reference. Compare full grids and frame series
before rounding, including probabilities on cut cells and per-substep diagnostics.
"""

import math
from itertools import product

import numpy as np
from numpy.testing import assert_allclose

import closed_forms as forms
import reference
from quviz.physics import one_dimensional as physics
from quviz.solvers import eigen, propagate
from quviz.solvers.grid import DirichletGrid1D, PeriodicGrid1D
from quviz.solvers.potentials import HarmonicPotential, PiecewiseConstantPotential
from run_kit import double, harmonic, well, zero


FREE = PiecewiseConstantPotential((), (0,))
OSCILLATOR = HarmonicPotential(1)
DIRICHLET = DirichletGrid1D.from_spacing


def double_potential(sep):
    edge = sep / 2
    return PiecewiseConstantPotential((-edge - 1, -edge, edge, edge + 1), (0, -10, 0, -10, 0))


def stationary(half, dx, potential, sample, count, *, box=False):
    grid = DIRICHLET(-half, half, dx)
    x = reference.interior(-half, half, dx)
    values = sample(x, dx)
    assert_allclose(grid.coordinates, x, rtol=0, atol=1e-13)
    assert_allclose(potential.sample(grid), values, rtol=0, atol=8e-11)
    levels = eigen.dirichlet_bound_states(grid, potential.sample(grid), count)
    energies, states = reference.eigen(x, dx, values, count)
    assert_allclose(levels.energies, energies, rtol=0, atol=3e-10)
    assert_allclose(levels.states, states, rtol=0, atol=2e-8)
    assert levels.nodes == tuple(range(count))
    refined = eigen.refine(potential, -half, half, dx, count)
    _, rich, grid_error, order = reference.ladder(-half, half, dx, sample, count)
    assert_allclose(refined.richardson, rich, rtol=0, atol=5e-10)
    assert_allclose(refined.grid_error_estimate, grid_error, rtol=0, atol=5e-10)
    for k, (coarse, middle, fine) in enumerate(refined.energies.T):
        # Near the solver precision floor the extrapolated energies above
        # are comparable, but the ratio of their differences loses digits.
        if abs(middle - fine) > 1e-7 and (coarse - middle) * (middle - fine) > 0:
            observed = refined.observed_order[k]
            assert observed is not None
            assert_allclose(observed, order[k], rtol=0, atol=0.001)
    if box:
        estimate = eigen.box_error_estimate(potential, -half, half, dx, count, refined)
        _, doubled, _, _ = reference.ladder(-2 * half, 2 * half, dx, sample, count)
        assert_allclose(estimate.estimate, rich - doubled, rtol=0, atol=1e-8)
    return levels


def stationary_cases():
    for dx in (0.25, 0.125, 0.0625, 0.03125, 0.015625):
        n_levels = min(8, round(2 / dx) - 1)
        result = stationary(1, dx, FREE, zero, n_levels)
        for n, energy in enumerate(result.energies, 1):
            assert_allclose(energy, forms.infinite_well_discrete(n, 2, dx), rtol=1e-12)
            assert_allclose(physics.infinite_well_energy(n, 2), forms.infinite_well(n, 2))
    for half, dx in product((3, 10), (0.4, 0.1, 0.02)):
        levels = stationary(half, dx, OSCILLATOR, harmonic, 12, box=True)
        if (half, dx) == (10, 0.02):
            grid = DIRICHLET(-half, half, dx)
            turning = physics.harmonic_turning_point(0, 1)
            outside = eigen.region_weights(grid, -np.inf, -turning) + eigen.region_weights(
                grid, turning, np.inf
            )
            probability = np.sum(outside * levels.states[0] ** 2) * dx
            assert_allclose(probability, forms.harmonic_forbidden(0), rtol=0, atol=3e-5)
    for depth, half in product((0.5, 10, 20), (8, 32)):
        potential = PiecewiseConstantPotential((-1, 1), (0, -depth, 0))
        closed = forms.finite_well(depth)
        roots = physics.finite_well_levels(depth, 1)
        assert_allclose(roots, [row[0] for row in closed], rtol=0, atol=1e-12)
        n_levels = len(roots) + 3
        levels = stationary(half, 0.005, potential, well(depth), n_levels, box=True)
        grid = DIRICHLET(-half, half, 0.005)
        outside = eigen.region_weights(grid, -np.inf, -1) + eigen.region_weights(grid, 1, np.inf)
        independent = reference.overlap(grid.coordinates, grid.dx, -np.inf, -1) + reference.overlap(
            grid.coordinates, grid.dx, 1, np.inf
        )
        assert_allclose(outside, independent, rtol=0, atol=2e-12)
        if depth == 0.5:
            expected_energy, expected_outside = (
                (-0.226876, 0.32639) if half == 32 else (-0.226852, 0.32609)
            )
            assert_allclose(levels.energies[0], expected_energy, rtol=0, atol=0.5e-6)
            assert_allclose(
                grid.dx * np.sum(outside * levels.states[0] ** 2),
                expected_outside,
                rtol=0,
                atol=0.5e-5,
            )
        for energy, (_, parity, analytic_outside, _) in zip(roots, closed, strict=True):
            assert_allclose(
                physics.finite_well_outside_probability(depth, 1, energy, parity), analytic_outside
            )
        if depth == 10 and half == 8:  # Fig. 14.4 uses the one-sided ladder.
            point = eigen.refine(potential, -half, half, 0.005, n_levels, point=True)
            sample = lambda x, h: np.where(np.abs(x) < 1 - h * 1e-9, -depth, 0.0)
            energies, _, _, order = reference.ladder(-half, half, 0.005, sample, n_levels)
            assert_allclose(point.energies[0], energies, atol=3e-10)
            assert_allclose(point.observed_order[: len(roots)], order[: len(roots)], atol=1e-6)
    for sep in (0.5, 1, 1.5):
        stationary(8, 0.005, double_potential(sep), double(sep), 4)
        assert_allclose(physics.double_well_levels(10, 1, sep, 4), forms.double_well(10, 1, sep, 4))
    ring = PeriodicGrid1D(0, 2 * math.pi, 64)
    for basis in ("complex", "real"):
        levels = eigen.ring_states(ring, 3, basis)
        for k, m in enumerate(levels.m):
            energy, current = forms.ring_discrete(m, 64)
            assert_allclose(levels.energies[k], energy, rtol=0, atol=1e-12)
            assert_allclose(
                levels.current[k], current if basis == "complex" else 0, rtol=0, atol=1e-12
            )
    print("OK 22 stationary settings (including both ring bases)", flush=True)

    # The counterexample in chapter 13 is outside the static catalogue.
    grid = DIRICHLET(-400, 400, 0.05)
    v = -1 / np.sqrt(1 + grid.coordinates**2)
    levels = eigen.dirichlet_bound_states(grid, v, 6)
    mean_t = levels.energies - grid.dx * np.sum(levels.states**2 * v, axis=1)
    assert_allclose(levels.energies[[1, 5]], [-0.2749, -0.0455], rtol=0, atol=0.5e-4)
    assert_allclose(mean_t[[1, 5]], [0.1525, 0.0383], rtol=0, atol=0.5e-4)


def gaussian(grid, x0, sigma, k):
    packet = propagate.gaussian_packet(grid, x0=x0, sigma0=sigma, k0=k)
    independent = reference.gaussian(grid.coordinates, grid.dx, x0, sigma, k)
    assert_allclose(packet, independent, rtol=0, atol=1e-14)
    return packet


def cn(grid, potential, initial, duration, steps, *, cut=None, physical=False):
    regions = [] if cut is None else [propagate.Region("right", cut, np.inf)]
    dt = duration / (120 * steps)
    result = propagate.crank_nicolson(
        grid,
        potential,
        initial,
        dt=dt,
        substeps=steps,
        wall_kind="physical" if physical else "computational",
        regions=regions,
        cuts={} if cut is None else {"right": cut},
        max_display_points=grid.points + 2,
    )
    independent = reference.crank_nicolson(
        grid.coordinates,
        grid.dx,
        potential,
        initial,
        dt,
        steps,
        cut=cut,
        walls=None if physical else (grid.x_min, grid.x_max),
    )
    assert_allclose(result.e_ref, independent["e_ref"], rtol=0, atol=3e-11)
    frames = np.asarray(independent["psi"])
    # A restores the physical phase in its exported wavefunctions.
    restored = frames * np.exp(-1j * independent["e_ref"] * result.times[:, None])
    assert_allclose(result.psi[:, 1:-1], restored, rtol=0, atol=2e-9)
    assert_allclose(result.mean_x, independent["mean_x"], rtol=0, atol=2e-9)
    variances = (
        np.sum(abs(frames) ** 2 * (grid.coordinates - result.mean_x[:, None]) ** 2, axis=1)
        * grid.dx
    )
    assert_allclose(result.sigma_x, np.sqrt(variances), rtol=0, atol=2e-9)
    assert_allclose(result.norm_error, independent["norm"], rtol=0, atol=1e-11)
    assert_allclose(result.energy_drift, independent["drift"], rtol=0, atol=1e-11)
    if not physical:
        assert_allclose(result.edge_probability, independent["edge"], rtol=0, atol=2e-11)
        touches = np.flatnonzero(np.array(independent["edge"]) > 1e-6)
        assert result.first_edge_frame == (touches[0] if touches.size else None)
    if cut is not None:
        assert_allclose(result.regions["right"], independent["p_right"], rtol=0, atol=3e-10)
        assert_allclose(result.flux["right"], independent["flux"], rtol=0, atol=3e-10)
        assert_allclose(
            result.regions["right"] - result.regions["right"][0],
            result.flux["right"],
            rtol=0,
            atol=1e-11,
        )
    return result


def split(grid, potential, initial, duration, steps):
    dt = duration / (120 * steps)
    result = propagate.split_operator(grid, potential, initial, dt=dt, substeps=steps)
    independent = reference.strang(grid.coordinates, grid.dx, potential, initial, dt, steps)
    assert_allclose(result.psi, independent["psi"], rtol=0, atol=2e-11)
    assert_allclose(
        result.energy_drift, np.array(independent["wobble"]) / independent["e0"], rtol=0, atol=2e-11
    )
    means = [
        reference.circular_mean(grid.coordinates, grid.dx, abs(p) ** 2, grid.x_min, grid.x_max)
        for p in independent["psi"]
    ]
    assert_allclose(result.mean_x, means, rtol=0, atol=2e-10)
    return result


def evolution_cases():
    grid = DIRICHLET(-1, 1, 1 / 128)
    v = FREE.sample(grid)
    u = eigen.dirichlet_bound_states(grid, v, 3).states
    for states, state in (
        ("1", u[0]),
        ("1-2", (u[0] + u[1]) / math.sqrt(2)),
        ("1-3", (u[0] + u[2]) / math.sqrt(2)),
    ):
        result = cn(grid, v, state, 3.4, 30, physical=True)
        assert max(result.continuity_residual) < 1e-11
        if states == "1-2":
            amplitude = np.ptp(result.mean_x) / 2
            dipole = abs(grid.inner_product(u[0], grid.coordinates * u[1]))
            assert_allclose([amplitude, dipole], [0.360252, 0.360253], rtol=0, atol=0.5e-6)
    for k, dx in product((2, 4), (0.2, 0.1, 0.05)):
        grid = DIRICHLET(-40, 40, dx)
        result = cn(grid, FREE.sample(grid), gaussian(grid, -10, 2, k), 12, 20)
        assert max(result.continuity_residual) < 1e-11
    for k in (2, 4):
        grid = PeriodicGrid1D(-40, 40, 400)
        result = split(grid, FREE.sample(grid), gaussian(grid, -10, 2, k), 12, 2)
        expected = physics.periodized_gaussian_density(
            grid.coordinates, 12, period=80, x0=-10, sigma0=2, k0=k
        )
        assert np.linalg.norm(abs(result.psi[-1]) ** 2 - expected) * math.sqrt(grid.dx) < 1e-9
    for steps in (1, 10):
        grid = DIRICHLET(-10, 10, 0.01)
        result = cn(
            grid,
            OSCILLATOR.sample(grid),
            gaussian(grid, 3, 1 / math.sqrt(2), 0),
            4 * math.pi,
            steps,
        )
        if steps == 1:
            assert max(result.energy_drift) < 1e-13
        ring = PeriodicGrid1D(-10, 10, 256)
        split(
            ring,
            OSCILLATOR.sample(ring),
            gaussian(ring, 3, 1 / math.sqrt(2), 0),
            4 * math.pi,
            steps,
        )
    for energy, width in product((0.5, 1, 2), (0.5, 1, 2)):
        grid = DIRICHLET(-90, 90, 0.05)
        v = PiecewiseConstantPotential((-width / 2, width / 2), (0, 1, 0)).sample(grid)
        assert_allclose(
            v,
            reference.cell_average(grid.coordinates, grid.dx, [(-width / 2, width / 2, 1)]),
            atol=1e-12,
        )
        k = math.sqrt(2 * energy)
        duration = 55 / k
        result = cn(
            grid,
            v,
            gaussian(grid, -25, 5, k),
            duration,
            math.ceil(duration / 120 / 0.02),
            cut=width / 2,
        )
        average = forms.momentum_averaged_transmission(k, 0.1, 1, width)
        assert_allclose(
            physics.momentum_averaged_transmission(k, 0.1, 1, width), average, atol=1e-12
        )
        assert_allclose(
            physics.barrier_transmission(energy, 1, width),
            forms.barrier_transmission(energy, 1, width),
        )
        assert abs(result.regions["right"][-1] - average) < 2e-4
    for sep in (0.5, 1, 1.5):
        grid = DIRICHLET(-8, 8, 0.005)
        v = double_potential(sep).sample(grid)
        levels = eigen.dirichlet_bound_states(grid, v, 2)
        even, odd = levels.states
        result = cn(grid, v, (even + odd) / math.sqrt(2), 40, 34, cut=0)
        c = grid.dx * np.sum(eigen.region_weights(grid, 0, np.inf) * even * odd)
        two = physics.two_level_right_probability(
            result.times, delta_e=np.diff(levels.energies).item(), c=c
        )
        assert_allclose(result.regions["right"], two, rtol=0, atol=1e-5)
    print("OK 27 evolution settings (121 frames per run, all nine barriers)")


if __name__ == "__main__":
    stationary_cases()
    evolution_cases()
