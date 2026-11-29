"""Stationary 1D states: spectrum, naming, convergence evidence and the ring (spec §7 item 3)."""

from __future__ import annotations

import math

import numpy as np
import pytest
from scipy.integrate import quad

from quviz.errors import ScientificComputationError
from quviz.physics import one_dimensional as od
from quviz.solvers import eigen
from quviz.solvers.eigen import (
    NEAR_DEGENERATE_GAP_HARTREE,
    NODE_FLOOR,
    apply_sign_convention,
    count_nodes,
    dirichlet_bound_states,
    operator_norm_1,
    region_weights,
)
from quviz.solvers.grid import DirichletGrid1D, PeriodicGrid1D
from quviz.solvers.potentials import HarmonicPotential, PiecewiseConstantPotential

FINITE_WELL = PiecewiseConstantPotential(edges=(-1.0, 1.0), values=(0.0, -10.0, 0.0))


@pytest.mark.parametrize("dx", [0.25, 0.125, 0.0625, 0.03125, 0.015625, 0.0078125])
def test_infinite_well_matches_the_discrete_exact_spectrum(dx: float) -> None:
    grid = DirichletGrid1D.from_spacing(-1.0, 1.0, dx)
    count = min(8, grid.points)
    states = dirichlet_bound_states(grid, np.zeros(grid.points), count)
    exact = np.array([od.infinite_well_discrete_energy(n + 1, 2.0, dx) for n in range(count)])
    assert np.max(np.abs(states.energies - exact) / exact) <= 1e-12
    assert states.energies.max() <= 2.0 / dx**2


def test_infinite_well_error_against_the_continuum_is_second_order_and_negative() -> None:
    errors = []
    for dx in (0.25, 0.125, 0.0625, 0.03125, 0.015625):
        grid = DirichletGrid1D.from_spacing(-1.0, 1.0, dx)
        ground = dirichlet_bound_states(grid, np.zeros(grid.points), 1).energies[0]
        continuum = od.infinite_well_energy(1, 2.0)
        errors.append((ground - continuum) / continuum)
    assert round(errors[0], 6) == -0.012785
    assert round(errors[-1], 8) == -5.02e-05
    assert all(error < 0.0 for error in errors)
    orders = np.log2(np.asarray(errors[:-1]) / errors[1:])
    np.testing.assert_allclose(orders, 2.0, rtol=0, atol=0.01)


def test_dirichlet_states_are_orthonormal_named_by_nodes_and_signed() -> None:
    grid = DirichletGrid1D.from_spacing(-10.0, 10.0, 0.02)
    states = dirichlet_bound_states(grid, HarmonicPotential(1.0).sample(grid), 12)
    assert states.nodes == tuple(range(12))
    assert [count_nodes(state) for state in states.states] == list(range(12))
    gram = np.array([[grid.inner_product(a, b).real for b in states.states] for a in states.states])
    assert np.max(np.abs(gram - np.eye(12))) <= 1e-12
    for n in range(4):
        hermite = od.harmonic_eigenfunction(n, grid.coordinates, 1.0)
        assert np.max(np.abs(states.states[n] - hermite)) <= 2e-4
    assert states.energies == pytest.approx(np.arange(12) + 0.5, abs=5e-3)


def test_count_nodes_ignores_values_below_the_floor() -> None:
    assert count_nodes(np.array([1.0, -1.0, 1.0])) == 2
    assert count_nodes(np.array([1.0, -1e-12, 1.0])) == 0
    assert count_nodes(np.array([1.0, -1e-12, 1.0]), floor=1e-13) == 2
    assert count_nodes(np.zeros(4)) == 0
    assert NODE_FLOOR == 1e-9
    with pytest.raises(ValueError, match="real"):
        count_nodes(np.array([1.0 + 1j, 1.0]))


def test_sign_convention_makes_the_first_significant_value_real_and_positive() -> None:
    real = apply_sign_convention(np.array([-1e-12, -2.0, 1.0]))
    assert real.tolist() == [1e-12, 2.0, -1.0]
    complex_state = apply_sign_convention(np.array([0.0, 1j, 1.0 + 0.0j]))
    assert complex_state == pytest.approx(np.array([0.0, 1.0, -1j]))
    assert apply_sign_convention(np.zeros(3)).tolist() == [0.0, 0.0, 0.0]


def test_operator_norm_is_the_largest_column_sum_of_the_tridiagonal_hamiltonian() -> None:
    grid = DirichletGrid1D(0.0, 4.0, 3)
    potential = np.array([0.5, -3.0, 2.0])
    dense = np.diag(1.0 + potential) + np.diag([-0.5, -0.5], 1) + np.diag([-0.5, -0.5], -1)
    assert operator_norm_1(grid, potential) == pytest.approx(np.abs(dense).sum(axis=0).max())


def test_count_larger_than_the_grid_is_refused() -> None:
    grid = DirichletGrid1D.from_spacing(-1.0, 1.0, 0.25)
    with pytest.raises(ValueError, match="网格只有 7 个未知量"):
        dirichlet_bound_states(grid, np.zeros(grid.points), 8)
    with pytest.raises(ValueError, match="positive integer"):
        dirichlet_bound_states(grid, np.zeros(grid.points), 0)
    with pytest.raises(ValueError, match="shape"):
        dirichlet_bound_states(grid, np.zeros(3), 1)
    with pytest.raises(ValueError, match="finite"):
        dirichlet_bound_states(grid, np.full(grid.points, np.nan), 1)


def test_near_degenerate_levels_are_refused_rather_than_named_by_index() -> None:
    wells = PiecewiseConstantPotential(
        edges=(-3.5, -2.5, 2.5, 3.5), values=(0.0, -10.0, 0.0, -10.0, 0.0)
    )
    grid = DirichletGrid1D.from_spacing(-8.0, 8.0, 0.01)
    assert NEAR_DEGENERATE_GAP_HARTREE == 1e-8
    with pytest.raises(ScientificComputationError, match="近简并"):
        dirichlet_bound_states(grid, wells.sample(grid), 2)
    live_corner = PiecewiseConstantPotential(
        edges=(-2.5, -1.5, 1.5, 2.5), values=(0.0, -30.0, 0.0, -30.0, 0.0)
    )
    with pytest.raises(ScientificComputationError, match="近简并"):
        dirichlet_bound_states(grid, live_corner.sample(grid), 4)
    closer = PiecewiseConstantPotential(
        edges=(-2.0, -1.0, 1.0, 2.0), values=(0.0, -10.0, 0.0, -10.0, 0.0)
    )
    split = dirichlet_bound_states(grid, closer.sample(grid), 2)
    assert split.energies[1] - split.energies[0] > NEAR_DEGENERATE_GAP_HARTREE


def test_a_node_count_that_disagrees_with_the_energy_order_is_refused(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    grid = DirichletGrid1D.from_spacing(-1.0, 1.0, 0.125)
    monkeypatch.setattr(eigen, "count_nodes", lambda psi, floor=NODE_FLOOR: 0)
    with pytest.raises(ScientificComputationError, match="节点"):
        dirichlet_bound_states(grid, np.zeros(grid.points), 2)


def test_region_weights_are_cell_overlaps_with_half_weight_on_a_node_cut() -> None:
    grid = DirichletGrid1D.from_spacing(-1.0, 1.0, 0.25)
    assert region_weights(grid, 0.0, math.inf).tolist() == [0, 0, 0, 0.5, 1, 1, 1]
    assert region_weights(grid, -math.inf, -0.3).tolist() == pytest.approx([1, 1, 0.3, 0, 0, 0, 0])
    assert region_weights(grid, -0.1, 0.1).tolist() == pytest.approx([0, 0, 0, 0.8, 0, 0, 0])
    narrow = region_weights(grid, 0.0, 1e-10 * grid.dx)
    assert narrow[3] == pytest.approx(1e-10, rel=1e-12, abs=0)
    ring = PeriodicGrid1D(0.0, 2.0, 8)
    assert region_weights(ring, 0.5, 1.0).tolist() == [0, 0, 0.5, 1, 0.5, 0, 0, 0]
    with pytest.raises(ValueError, match="lower < upper"):
        region_weights(grid, 0.5, 0.5)
    with pytest.raises(ValueError, match="lower < upper"):
        region_weights(grid, math.nan, 0.5)


@pytest.mark.parametrize("n", [1, 2])
def test_forbidden_probability_with_overlap_weights_matches_the_closed_form(n: int) -> None:
    grid = DirichletGrid1D.from_spacing(-10.0, 10.0, 0.02)
    state = dirichlet_bound_states(grid, HarmonicPotential(1.0).sample(grid), n + 1).states[n]
    turning = od.harmonic_turning_point(n, 1.0)
    outside = 1.0 - region_weights(grid, -turning, turning)
    probability = float(outside @ state**2) * grid.dx
    exact = (
        2.0 * quad(lambda x: float(od.harmonic_eigenfunction(n, x, 1.0)) ** 2, turning, np.inf)[0]
    )
    assert probability == pytest.approx(exact, abs=5e-4)


def test_ground_state_forbidden_probability_is_erfc_one() -> None:
    grid = DirichletGrid1D.from_spacing(-10.0, 10.0, 0.02)
    state = dirichlet_bound_states(grid, HarmonicPotential(1.0).sample(grid), 1).states[0]
    outside = 1.0 - region_weights(grid, -1.0, 1.0)
    assert round(float(outside @ state**2) * grid.dx, 4) == 0.1573


def test_off_node_jump_error_constant_changes_sign_with_the_jump_position() -> None:
    exact = float(od.finite_well_levels(10.0, 1.0)[0])
    constants = {}
    for theta in (0.0, 0.25, 0.5, 0.75):
        shift = theta * 0.02
        grid = DirichletGrid1D.from_spacing(-8.0 - shift, 8.0 - shift, 0.02)
        ground = dirichlet_bound_states(grid, FINITE_WELL.cell_average(grid), 1).energies[0]
        constants[theta] = (ground - exact) / 0.02**2
    assert constants[0.0] == pytest.approx(0.62, abs=0.02)
    assert constants[0.5] == pytest.approx(-0.80, abs=0.02)
    assert constants[0.25] == pytest.approx(constants[0.75], abs=1e-3)
    assert min(constants.values()) >= -0.82
    assert max(constants.values()) <= 0.64


def test_bound_and_box_levels_split_at_the_lower_asymptote() -> None:
    grid = DirichletGrid1D.from_spacing(-8.0, 8.0, 0.005)
    levels = dirichlet_bound_states(grid, FINITE_WELL.sample(grid), 6).energies
    threshold = min(FINITE_WELL.asymptotes)
    assert [bool(e > threshold) for e in levels] == [False, False, False, True, True, True]
    oscillator = HarmonicPotential(1.0)
    small_box = DirichletGrid1D.from_spacing(-3.0, 3.0, 0.1)
    energies = dirichlet_bound_states(small_box, oscillator.sample(small_box), 12).energies
    assert not any(e > min(oscillator.asymptotes) for e in energies)


def test_richardson_value_grid_estimate_and_order_follow_their_formulas(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Level 0 converges at order 2; level 1 has an unresolved finest difference
    # (below 1e-9 Ha); level 2 changes direction; level 3 is below 100 eps ||H||_1
    # of the finest grid (norm 1e8 gives a floor of about 2.2e-6 Ha).
    ladders = {
        0.4: (np.array([1.0, 2.0, 3.0, 4.0]), 1.0),
        0.2: (np.array([0.76, 2.0 + 1e-10, 2.8, 4.0 - 4e-6]), 1.0),
        0.1: (np.array([0.7, 2.0 + 2e-11, 2.9, 4.0 - 5e-6]), 1e8),
    }

    def crafted(
        potential: object, x_min: float, x_max: float, dx: float, count: int, *, point: bool
    ) -> tuple[np.ndarray, float]:
        return ladders[dx]

    monkeypatch.setattr(eigen, "_ladder_energies", crafted)
    result = eigen.refine(HarmonicPotential(1.0), -1.0, 1.0, 0.4, 4)
    assert result.dx == (0.4, 0.2, 0.1)
    assert result.energies.shape == (3, 4)
    expected = [0.68, 2.0 + 1e-10 + 1e-10 / 3, 2.8 - 0.2 / 3, 4.0 - 4e-6 - 4e-6 / 3]
    assert result.richardson == pytest.approx(expected, abs=1e-15)
    assert result.grid_error_estimate == pytest.approx(
        [1.0 - expected[0], 2.0 - expected[1], 3.0 - expected[2], 4.0 - expected[3]], abs=1e-15
    )
    assert result.observed_order[0] == pytest.approx(2.0, abs=1e-12)
    assert result.observed_order[1:] == (None, None, None)


def test_oscillator_ladder_converges_at_second_order_for_all_twelve_states() -> None:
    ladder = eigen.refine(HarmonicPotential(1.0), -10.0, 10.0, 0.02, 12)
    assert all(order is not None and 1.99 <= order <= 2.01 for order in ladder.observed_order)
    exact = np.arange(12) + 0.5
    assert np.max(np.abs(ladder.richardson - exact)) < np.max(np.abs(ladder.energies[0] - exact))


def test_cell_average_converges_at_second_order_and_point_sampling_at_first() -> None:
    cell = eigen.refine(FINITE_WELL, -8.0, 8.0, 0.005, 3)
    point = eigen.refine(FINITE_WELL, -8.0, 8.0, 0.005, 3, point=True)
    assert all(p is not None and 1.95 <= p <= 2.05 for p in cell.observed_order)
    assert all(p is not None and 0.8 <= p <= 1.1 for p in point.observed_order)
    exact = od.finite_well_levels(10.0, 1.0)
    assert round(float(point.energies[0][0] - exact[0]), 5) == 0.00331
    grid_errors = cell.energies[0] - exact
    assert grid_errors[0] > 0.0 > grid_errors[2]


def test_orders_below_the_resolvable_difference_are_not_reported() -> None:
    ladder = eigen.refine(HarmonicPotential(0.2), -20.0, 20.0, 0.005, 1)
    assert abs(ladder.energies[1][0] - ladder.energies[2][0]) < 1e-8
    assert ladder.observed_order == (None,)


def test_point_sampling_needs_a_piecewise_constant_potential() -> None:
    with pytest.raises(ValueError, match="piecewise-constant"):
        eigen.refine(HarmonicPotential(1.0), -3.0, 3.0, 0.1, 2, point=True)


def test_grid_and_box_estimates_add_up_to_the_actual_error() -> None:
    oscillator = HarmonicPotential(1.0)
    ladder = eigen.refine(oscillator, -3.0, 3.0, 0.4, 12)
    box = eigen.box_error_estimate(oscillator, -3.0, 3.0, 0.4, 12, ladder)
    actual = ladder.energies[0] - (np.arange(12) + 0.5)
    assert (box.x_min_doubled, box.x_max_doubled) == (-6.0, 6.0)
    assert round(float(actual[3]), 7) == -0.0012302
    assert round(float(ladder.grid_error_estimate[3]), 4) == -0.1663
    assert round(float(box.estimate[3]), 4) == 0.1638
    budget = ladder.grid_error_estimate + box.estimate - actual
    assert np.max(np.abs(budget[:4])) <= 2e-3
    assert np.max(np.abs(budget[:8])) <= 2e-2
    assert not any(box.below_precision)


def test_box_estimate_below_the_solver_precision_is_flagged() -> None:
    oscillator = HarmonicPotential(1.0)
    ladder = eigen.refine(oscillator, -10.0, 10.0, 0.1, 12)
    box = eigen.box_error_estimate(oscillator, -10.0, 10.0, 0.1, 12, ladder)
    assert all(box.below_precision)
    assert np.max(np.abs(box.estimate)) < 1e-11


def test_box_estimate_separates_a_box_limited_well_from_a_converged_one() -> None:
    shallow = PiecewiseConstantPotential(edges=(-1.0, 1.0), values=(0.0, -0.5, 0.0))
    small = eigen.box_error_estimate(
        shallow, -8.0, 8.0, 0.005, 2, eigen.refine(shallow, -8.0, 8.0, 0.005, 2)
    )
    assert round(float(small.estimate[0]), 7) == 2.38e-05
    assert not small.below_precision[0]
    deep = eigen.box_error_estimate(
        FINITE_WELL, -8.0, 8.0, 0.005, 3, eigen.refine(FINITE_WELL, -8.0, 8.0, 0.005, 3)
    )
    assert all(deep.below_precision)


def test_box_estimate_refuses_a_mismatched_refinement() -> None:
    oscillator = HarmonicPotential(1.0)
    ladder = eigen.refine(oscillator, -3.0, 3.0, 0.4, 4)
    with pytest.raises(ValueError, match="refinement"):
        eigen.box_error_estimate(oscillator, -3.0, 3.0, 0.2, 4, ladder)
    with pytest.raises(ValueError, match="refinement"):
        eigen.box_error_estimate(oscillator, -3.0, 3.0, 0.4, 3, ladder)


def test_a_small_live_box_with_a_coarse_spacing_refuses_too_many_levels() -> None:
    with pytest.raises(ValueError, match="网格只有 9 个未知量"):
        eigen.refine(HarmonicPotential(1.0), -2.0, 2.0, 0.4, 12)
    with pytest.raises(ValueError, match="网格太粗"):
        eigen.refine(PiecewiseConstantPotential(edges=(), values=(0.0,)), -0.25, 0.25, 0.25, 1)


@pytest.mark.parametrize(("box_limit", "spacing"), [(3.0, 0.2), (3.0, 0.1), (6.0, 0.2), (6.0, 0.1)])
def test_box_precision_uses_each_grid_in_the_two_richardson_estimates(
    box_limit: float, spacing: float, monkeypatch: pytest.MonkeyPatch
) -> None:
    potential = HarmonicPotential(1.0)
    ladder = eigen.refine(potential, -3.0, 3.0, 0.2, 1)
    resolved = eigen.box_error_estimate(potential, -3.0, 3.0, 0.2, 1, ladder)
    assert resolved.estimate[0] > 1e-5

    def controlled_norm(grid: DirichletGrid1D, values: np.ndarray) -> float:
        return 1e13 if (grid.x_max, grid.dx) == (box_limit, spacing) else 1.0

    monkeypatch.setattr(eigen, "operator_norm_1", controlled_norm)
    unresolved = eigen.box_error_estimate(potential, -3.0, 3.0, 0.2, 1, ladder)
    assert unresolved.below_precision == (True,)
    assert unresolved.estimate.tolist() == [0.0]


@pytest.mark.parametrize(
    ("limit", "energy", "outside_probability"),
    [(8.0, -0.226852, 0.32609), (32.0, -0.226876, 0.32639)],
)
def test_shallow_finite_well_box_size_changes_ground_energy_and_tail_probability(
    limit: float, energy: float, outside_probability: float
) -> None:
    grid = DirichletGrid1D.from_spacing(-limit, limit, 0.005)
    well = PiecewiseConstantPotential(edges=(-1.0, 1.0), values=(0.0, -0.5, 0.0))
    ground = dirichlet_bound_states(grid, well.sample(grid), 1)
    tails = 1.0 - region_weights(grid, -1.0, 1.0)
    probability = grid.dx * (tails @ ground.states[0] ** 2)
    assert round(float(ground.energies[0]), 6) == energy
    assert round(float(probability), 5) == outside_probability


def test_richardson_ladder_refuses_a_near_degenerate_energy_only_solve() -> None:
    wells = PiecewiseConstantPotential(
        edges=(-2.5, -1.5, 1.5, 2.5), values=(0.0, -30.0, 0.0, -30.0, 0.0)
    )
    with pytest.raises(ScientificComputationError, match="近简并"):
        eigen.refine(wells, -8.0, 8.0, 0.01, 4)


def test_box_estimate_refuses_a_gap_that_closes_on_the_doubled_box() -> None:
    wells = PiecewiseConstantPotential(
        edges=(-2.475, -1.475, 1.475, 2.475), values=(0.0, -25.0, 0.0, -25.0, 0.0)
    )
    ladder = eigen.refine(wells, -2.525, 2.525, 0.005, 2)
    assert np.all(ladder.energies[:, 1] - ladder.energies[:, 0] > NEAR_DEGENERATE_GAP_HARTREE)
    with pytest.raises(ScientificComputationError, match="近简并"):
        eigen.box_error_estimate(wells, -2.525, 2.525, 0.005, 2, ladder)


RING = PeriodicGrid1D(0.0, 2.0 * math.pi, 64)


@pytest.mark.parametrize("basis", ["complex", "real"])
def test_ring_levels_follow_the_catalogue_order_with_the_discrete_spectrum(basis: str) -> None:
    states = eigen.ring_states(RING, 3, basis)  # type: ignore[arg-type]
    if basis == "complex":
        assert states.m == (0, 1, -1, 2, -2, 3, -3)
        assert states.parity == (None,) * 7
    else:
        assert states.m == (0, 1, 1, 2, 2, 3, 3)
        assert states.parity == ("even", "even", "odd", "even", "odd", "even", "odd")
    m = np.array(states.m, dtype=float)
    discrete = 2.0 * np.sin(m * RING.dx / 2.0) ** 2 / RING.dx**2
    assert abs(states.energies[0]) <= 1e-12
    assert np.max(np.abs(states.energies[1:] - discrete[1:]) / discrete[1:]) <= 1e-12
    gram = np.array([[RING.inner_product(a, b) for b in states.states] for a in states.states])
    assert np.max(np.abs(gram - np.eye(7))) <= 1e-12


def test_complex_ring_states_are_plane_waves_with_psi_at_zero_real_and_positive() -> None:
    states = eigen.ring_states(RING, 3, "complex")
    x = RING.coordinates
    for m, state in zip(states.m, states.states, strict=True):
        assert state[0].imag == 0.0
        assert state[0].real > 0.0
        plane_wave = np.exp(1j * m * x) / math.sqrt(2.0 * math.pi)
        assert np.max(np.abs(state - plane_wave)) <= 1e-12


def test_real_ring_states_are_cos_and_sin_with_the_phase_convention() -> None:
    states = eigen.ring_states(RING, 3, "real")
    x = RING.coordinates
    assert np.max(np.abs(states.states.imag)) == 0.0
    for m, parity, state in zip(states.m, states.parity, states.states, strict=True):
        if m == 0:
            expected = np.full(x.size, 1.0 / math.sqrt(2.0 * math.pi))
        elif parity == "even":
            expected = np.cos(m * x) / math.sqrt(math.pi)
            assert state[0].real > 0.0
        else:
            expected = np.sin(m * x) / math.sqrt(math.pi)
            assert state[1].real > 0.0
        assert np.max(np.abs(state.real - expected)) <= 1e-12


def test_ring_current_is_the_discrete_edge_current_of_each_state() -> None:
    complex_states = eigen.ring_states(RING, 3, "complex")
    expected = np.sin(np.array(complex_states.m) * RING.dx) / (2.0 * math.pi * RING.dx)
    assert complex_states.current == pytest.approx(expected, abs=1e-12)
    relative = [
        (current - od.ring_current(m)) / od.ring_current(m)
        for m, current in zip(complex_states.m[1::2], complex_states.current[1::2], strict=True)
    ]
    assert [round(value, 4) for value in relative] == [-0.0016, -0.0064, -0.0144]
    real_states = eigen.ring_states(RING, 3, "real")
    assert np.max(np.abs(real_states.current)) <= 1e-14


def test_ring_states_reject_invalid_requests() -> None:
    with pytest.raises(ValueError, match="m_max"):
        eigen.ring_states(RING, -1, "complex")
    with pytest.raises(ValueError, match="points / 2"):
        eigen.ring_states(PeriodicGrid1D(0.0, 2.0 * math.pi, 6), 3, "complex")
    with pytest.raises(ValueError, match="basis"):
        eigen.ring_states(RING, 1, "polar")  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="node at x = 0"):
        eigen.ring_states(PeriodicGrid1D(0.05, 2.0 * math.pi + 0.05, 64), 1, "real")


@pytest.mark.parametrize("basis", ["complex", "real"])
def test_ring_uses_the_physical_origin_for_phase_and_parity(basis: str) -> None:
    # The zero node is inside this period of length 4, at index 8.
    grid = PeriodicGrid1D(-1.0, 3.0, 32)
    states = eigen.ring_states(grid, 3, basis)  # type: ignore[arg-type]
    for m, parity, state in zip(states.m, states.parity, states.states, strict=True):
        angle = (2 * math.pi / 4.0) * m * grid.coordinates
        if basis == "complex":
            expected = np.exp(1j * angle) / 2
        elif m == 0:
            expected = np.full(grid.points, 0.5)
        elif parity == "even":
            expected = np.cos(angle) / math.sqrt(2.0)
        else:
            expected = np.sin(angle) / math.sqrt(2.0)
        np.testing.assert_allclose(state, expected, rtol=0.0, atol=1e-12)
