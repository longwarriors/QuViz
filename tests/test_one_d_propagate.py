"""Time evolution: Crank-Nicolson and split-operator against independent references.

The references here (spec §7 item 4) are `scipy.sparse.linalg.expm_multiply` and a
dense eigen-decomposition of the same discrete Hamiltonian (time error only), the
closed forms of `quviz.physics.one_dimensional`, and short naive CN loops written
in this file for the regression guards (E_ref shift, per-step continuity scale).
"""

from __future__ import annotations

import math
from functools import cache

import numpy as np
import pytest
from scipy.sparse import csc_matrix, diags, identity
from scipy.sparse.linalg import expm_multiply, splu

from quviz.physics import one_dimensional as od
from quviz.solvers import propagate
from quviz.solvers.eigen import dirichlet_bound_states
from quviz.solvers.grid import DirichletGrid1D, PeriodicGrid1D
from quviz.solvers.potentials import HarmonicPotential, PiecewiseConstantPotential
from quviz.solvers.propagate import (
    EDGE_THRESHOLD,
    EDGE_ZONE_FRACTION,
    EvolutionResult,
    Region,
    crank_nicolson,
    gaussian_packet,
)


@cache
def _free_packet(k0: float, dx: float) -> EvolutionResult:
    """Spec §6 `free-packet`: box ±40, sigma0 = 2, x0 = -10, T = 12, dt = 0.005."""

    grid = DirichletGrid1D.from_spacing(-40.0, 40.0, dx)
    psi0 = gaussian_packet(grid, x0=-10.0, sigma0=2.0, k0=k0)
    return crank_nicolson(
        grid, np.zeros(grid.points), psi0, dt=0.005, substeps=20, wall_kind="computational"
    )


@cache
def _well_superposition(states: tuple[int, ...]) -> tuple[DirichletGrid1D, np.ndarray]:
    """Spec §6 `well-superposition`: L = 2, Δx = 1/128, initial state from the eigenstates."""

    grid = DirichletGrid1D.from_spacing(-1.0, 1.0, 1.0 / 128.0)
    bound = dirichlet_bound_states(grid, np.zeros(grid.points), 3)
    psi0 = sum(bound.states[j] for j in states) / math.sqrt(len(states))
    return grid, np.asarray(psi0, dtype=np.complex128)


def _coherent_cn(substeps: int) -> EvolutionResult:
    grid = DirichletGrid1D.from_spacing(-10.0, 10.0, 0.01)
    psi0 = gaussian_packet(grid, x0=3.0, sigma0=1.0 / math.sqrt(2.0), k0=0.0)
    return crank_nicolson(
        grid,
        HarmonicPotential(1.0).sample(grid),
        psi0,
        dt=(math.pi / 30.0) / substeps,
        substeps=substeps,
        wall_kind="computational",
    )


def _max_mean_deviation(result: EvolutionResult) -> float:
    reference = np.array([od.coherent_state_mean(3.0, 1.0, t) for t in result.times])
    return float(np.max(np.abs(result.mean_x - reference)))


def test_gaussian_packet_is_normalised_on_the_grid() -> None:
    grid = DirichletGrid1D.from_spacing(-40.0, 40.0, 0.2)
    psi = gaussian_packet(grid, x0=-10.0, sigma0=2.0, k0=2.0)
    assert grid.norm(psi) == pytest.approx(1.0, abs=1e-14)
    density = np.abs(psi) ** 2 * grid.dx
    mean = float(density @ grid.coordinates)
    assert mean == pytest.approx(-10.0, abs=1e-12)
    assert math.sqrt(float(density @ (grid.coordinates - mean) ** 2)) == pytest.approx(
        2.0, rel=1e-9
    )
    with pytest.raises(ValueError, match="sigma0"):
        gaussian_packet(grid, x0=0.0, sigma0=0.0, k0=0.0)


def test_every_run_has_121_frames_at_evenly_spaced_times() -> None:
    result = _free_packet(2.0, 0.2)
    assert result.times.shape == (121,)
    assert result.times[0] == 0.0
    assert result.times[-1] == pytest.approx(12.0, rel=1e-14)
    assert np.diff(result.times) == pytest.approx(np.full(120, 0.1), rel=1e-12)
    assert (result.steps, result.substeps, result.dt) == (2400, 20, 0.005)
    assert result.psi.shape == (121, result.display_index.size)
    for series in (result.norm_error, result.energy_drift, result.continuity_residual):
        assert series.shape == (121,)


def test_display_nodes_use_an_integer_stride_and_keep_the_last_node() -> None:
    dirichlet = DirichletGrid1D(0.0, 2047.0, 2046)
    psi0 = gaussian_packet(dirichlet, x0=1000.0, sigma0=50.0, k0=0.0)
    result = crank_nicolson(
        dirichlet, np.zeros(2046), psi0, dt=1.0, substeps=1, wall_kind="physical"
    )
    assert result.display_index[:3].tolist() == [0, 3, 6]
    assert result.display_index[-2:].tolist() == [2046, 2047]
    assert result.display_index.size == 684
    assert result.display_x[0] == 0.0
    assert result.display_x[-1] == 2047.0
    assert np.all(result.psi[:, 0] == 0.0)
    assert np.all(result.psi[:, -1] == 0.0)
    periodic = PeriodicGrid1D(0.0, 2048.0, 2048)
    ring = crank_nicolson(
        periodic,
        np.zeros(2048),
        gaussian_packet(periodic, x0=1000.0, sigma0=50.0, k0=0.0),
        dt=1.0,
        substeps=1,
        wall_kind="periodic",
    )
    assert ring.display_index[-2:].tolist() == [2046, 2047]
    assert ring.display_index.size == 684
    assert ring.display_x[-1] == 2047.0
    small = _free_packet(2.0, 0.2)
    assert small.display_index.tolist() == list(range(401))


def test_cn_is_second_order_in_time_against_expm_multiply() -> None:
    grid = DirichletGrid1D.from_spacing(-10.0, 10.0, 0.1)
    potential = HarmonicPotential(1.0).sample(grid)
    psi0 = gaussian_packet(grid, x0=2.0, sigma0=0.8, k0=1.0)
    hamiltonian = csc_matrix(-0.5 * grid.laplacian() + diags(potential))
    exact = expm_multiply(-1j * 2.4 * hamiltonian, psi0)
    errors = []
    for substeps in (1, 2, 4):
        result = crank_nicolson(
            grid,
            potential,
            psi0,
            dt=2.4 / (120 * substeps),
            substeps=substeps,
            wall_kind="computational",
        )
        errors.append(grid.norm(result.psi[-1][1:-1] - exact))
    orders = [math.log2(errors[i] / errors[i + 1]) for i in range(2)]
    assert orders == pytest.approx([2.0, 2.0], abs=0.01)


def test_cn_conserves_norm_energy_and_continuity_to_round_off() -> None:
    for k0, dx in ((2.0, 0.2), (4.0, 0.2)):
        result = _free_packet(k0, dx)
        assert result.norm_error.max() <= 1e-11
        assert result.energy_drift.max() <= 1e-11
        assert result.continuity_residual.max() <= 1e-11
        assert result.energy_drift[0] == 0.0
        assert result.continuity_residual[0] == 0.0


def test_diagnostics_take_the_max_over_every_step_in_a_frame_interval(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    original = propagate._norm_error
    calls = {"count": 0}

    def spiking(rho: np.ndarray, dx: float) -> float:
        call = calls["count"]
        calls["count"] += 1
        # Call 0 is frame 0; call n is step n. Step 15 sits inside frame 2 (steps 11..20).
        return 1e-3 if call == 15 else original(rho, dx)

    monkeypatch.setattr(propagate, "_norm_error", spiking)
    grid = DirichletGrid1D.from_spacing(-40.0, 40.0, 0.4)
    psi0 = gaussian_packet(grid, x0=-10.0, sigma0=2.0, k0=1.0)
    result = crank_nicolson(
        grid, np.zeros(grid.points), psi0, dt=0.01, substeps=10, wall_kind="computational"
    )
    assert calls["count"] == 1 + 1200
    assert result.norm_error[2] == 1e-3
    assert np.delete(result.norm_error, 2).max() <= 1e-12


def test_continuity_is_computed_on_the_unrestored_iterates() -> None:
    grid = DirichletGrid1D.from_spacing(-40.0, 40.0, 0.05)
    psi0 = gaussian_packet(grid, x0=-10.0, sigma0=2.0, k0=4.0)
    result = crank_nicolson(
        grid,
        np.zeros(grid.points),
        psi0,
        dt=0.005,
        substeps=1,
        wall_kind="computational",
        max_display_points=2000,
    )
    assert result.display_index.size == grid.points + 2
    assert result.e_ref == pytest.approx(8.004, abs=1e-3)
    assert result.continuity_residual.max() <= 1e-11

    def relative_residual(frames: np.ndarray) -> float:
        inner = frames[:, 1:-1]
        rho = np.abs(inner) ** 2
        rate = np.diff(rho, axis=0) / result.dt
        bar = 0.5 * (frames[1:] + frames[:-1])
        edges = np.imag(np.conj(bar[:, :-1]) * bar[:, 1:]) / grid.dx
        residual = rate + (edges[:, 1:] - edges[:, :-1]) / grid.dx
        scale = max(float(np.abs(rate).max()), float(rho.max()) / result.times[-1])
        return float(np.abs(residual).max()) / scale

    unrestored = result.psi * np.exp(1j * result.e_ref * result.times)[:, None]
    assert relative_residual(unrestored) <= 1e-11
    assert relative_residual(result.psi) >= 1e-4


def _naive_cn_per_step_scale(
    grid: DirichletGrid1D, psi0: np.ndarray, dt: float, steps: int
) -> float:
    """The rejected definition: each step's residual divided by that step's max|Δρ/Δt|."""

    hamiltonian = csc_matrix(-0.5 * grid.laplacian())
    energy = float(np.real(np.vdot(psi0, hamiltonian @ psi0))) * grid.dx
    unit = identity(grid.points, dtype=np.complex128, format="csc")
    shifted = hamiltonian - energy * unit
    solver = splu(csc_matrix(unit + 0.5j * dt * shifted))
    explicit = csc_matrix(unit - 0.5j * dt * shifted)
    psi = psi0.copy()
    worst = 0.0
    for _ in range(steps):
        following = solver.solve(explicit @ psi)
        rate = (np.abs(following) ** 2 - np.abs(psi) ** 2) / dt
        padded = np.concatenate([[0.0], 0.5 * (psi + following), [0.0]])
        edges = np.imag(np.conj(padded[:-1]) * padded[1:]) / grid.dx
        residual = rate + (edges[1:] - edges[:-1]) / grid.dx
        worst = max(worst, float(np.abs(residual).max()) / float(np.abs(rate).max()))
        psi = following
    return worst


@pytest.mark.parametrize("states", [(0,), (0, 1)])
def test_continuity_uses_one_fixed_scale_per_run(states: tuple[int, ...]) -> None:
    grid, psi0 = _well_superposition(states)
    result = crank_nicolson(
        grid, np.zeros(grid.points), psi0, dt=3.4 / 3600, substeps=30, wall_kind="physical"
    )
    assert result.continuity_residual.max() <= 1e-10
    assert _naive_cn_per_step_scale(grid, psi0, 3.4 / 3600, 3600) > 1e-10


def test_well_superposition_beats_with_the_sign_convention_amplitude() -> None:
    grid, psi0 = _well_superposition((0, 1))
    result = crank_nicolson(
        grid, np.zeros(grid.points), psi0, dt=3.4 / 3600, substeps=30, wall_kind="physical"
    )
    assert result.mean_x[0] == pytest.approx(-32.0 / (9.0 * math.pi**2), abs=1e-5)
    amplitude = (result.mean_x.max() - result.mean_x.min()) / 2.0
    assert round(float(amplitude), 6) == 0.360252
    assert round(abs(float(result.mean_x[0])), 6) == 0.360253
    assert result.edge_probability is None
    assert result.first_edge_frame is None


def test_flux_through_a_node_cut_equals_the_change_of_the_right_probability() -> None:
    grid = DirichletGrid1D.from_spacing(-30.0, 30.0, 0.05)
    potential = np.where(np.abs(grid.coordinates) < 0.5, 1.0, 0.0)
    potential[np.isclose(np.abs(grid.coordinates), 0.5)] = 0.5
    psi0 = gaussian_packet(grid, x0=-10.0, sigma0=2.0, k0=1.5)
    result = crank_nicolson(
        grid,
        potential,
        psi0,
        dt=0.01,
        substeps=10,
        wall_kind="computational",
        regions=(
            Region("left", -math.inf, -0.5),
            Region("barrier", -0.5, 0.5),
            Region("right", 0.5, math.inf),
        ),
        cuts={"right": 0.5},
    )
    right = result.regions["right"]
    assert np.max(np.abs(right - right[0] - result.flux["right"])) <= 1e-11
    total = result.regions["left"] + result.regions["barrier"] + right
    assert np.max(np.abs(total - 1.0)) <= 1e-11
    assert result.flux["right"][0] == 0.0
    assert right[-1] > 0.3


def test_cuts_must_be_interior_nodes_and_region_ids_unique() -> None:
    grid = DirichletGrid1D.from_spacing(-10.0, 10.0, 0.5)
    psi0 = gaussian_packet(grid, x0=0.0, sigma0=1.0, k0=0.0)
    with pytest.raises(ValueError, match="not an interior grid node"):
        crank_nicolson(
            grid,
            np.zeros(grid.points),
            psi0,
            dt=0.1,
            substeps=1,
            wall_kind="physical",
            cuts={"right": 0.25},
        )
    with pytest.raises(ValueError, match="unique"):
        crank_nicolson(
            grid,
            np.zeros(grid.points),
            psi0,
            dt=0.1,
            substeps=1,
            wall_kind="physical",
            regions=(Region("a", 0.0, 1.0), Region("a", 1.0, 2.0)),
        )
    with pytest.raises(ValueError, match="lower < upper"):
        Region("a", 1.0, 1.0)


def test_cn_rejects_a_wall_kind_that_does_not_fit_the_grid() -> None:
    grid = DirichletGrid1D.from_spacing(-10.0, 10.0, 0.5)
    psi0 = gaussian_packet(grid, x0=0.0, sigma0=1.0, k0=0.0)
    with pytest.raises(ValueError, match="wall_kind"):
        crank_nicolson(grid, np.zeros(grid.points), psi0, dt=0.1, substeps=1, wall_kind="periodic")
    ring = PeriodicGrid1D(-10.0, 10.0, 40)
    with pytest.raises(ValueError, match="wall_kind"):
        crank_nicolson(
            ring,
            np.zeros(40),
            gaussian_packet(ring, x0=0.0, sigma0=1.0, k0=0.0),
            dt=0.1,
            substeps=1,
            wall_kind="computational",
        )


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"dt": 0.0}, "dt"),
        ({"dt": float("nan")}, "dt"),
        ({"substeps": 0}, "substeps"),
        ({"substeps": True}, "substeps"),
        ({"max_display_points": 1}, "max_display_points"),
    ],
)
def test_cn_rejects_invalid_step_parameters(kwargs: dict[str, object], message: str) -> None:
    grid = DirichletGrid1D.from_spacing(-10.0, 10.0, 0.5)
    psi0 = gaussian_packet(grid, x0=0.0, sigma0=1.0, k0=0.0)
    arguments: dict[str, object] = {"dt": 0.1, "substeps": 1, "wall_kind": "physical"}
    arguments.update(kwargs)
    with pytest.raises(ValueError, match=message):
        crank_nicolson(grid, np.zeros(grid.points), psi0, **arguments)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="shape"):
        crank_nicolson(grid, np.zeros(3), psi0, dt=0.1, substeps=1, wall_kind="physical")


def test_edge_zone_marks_the_first_frame_the_packet_reaches_a_computational_wall() -> None:
    assert (EDGE_ZONE_FRACTION, EDGE_THRESHOLD) == (0.05, 1e-6)
    touching = _free_packet(4.0, 0.2)
    assert touching.edge_probability is not None
    assert touching.first_edge_frame == 95
    assert touching.edge_probability[94] <= EDGE_THRESHOLD < touching.edge_probability[95]
    staying = _free_packet(2.0, 0.2)
    assert staying.edge_probability is not None
    assert staying.first_edge_frame is None
    assert staying.edge_probability.max() <= 3.93e-10
    assert touching.edge_probability[0] == pytest.approx(staying.edge_probability[0], rel=1e-9)


def test_edge_probability_is_null_on_physical_walls_and_periodic_grids() -> None:
    ring = PeriodicGrid1D(-10.0, 10.0, 40)
    psi0 = gaussian_packet(ring, x0=9.0, sigma0=1.0, k0=0.0)
    periodic = crank_nicolson(ring, np.zeros(40), psi0, dt=0.1, substeps=1, wall_kind="periodic")
    assert periodic.edge_probability is None
    assert periodic.first_edge_frame is None
    grid = DirichletGrid1D.from_spacing(-10.0, 10.0, 0.1)
    walled = crank_nicolson(
        grid,
        np.zeros(grid.points),
        gaussian_packet(grid, x0=9.0, sigma0=0.5, k0=0.0),
        dt=0.01,
        substeps=1,
        wall_kind="physical",
    )
    assert walled.edge_probability is None
    assert walled.first_edge_frame is None


def test_e_ref_shift_is_what_makes_the_one_step_coherent_run_accurate() -> None:
    shifted = _coherent_cn(1)
    assert round(_max_mean_deviation(shifted), 4) == 0.4151
    assert round(float(shifted.mean_x[-1]), 4) == 2.8883
    assert shifted.e_ref == shifted.energy0 == pytest.approx(5.0, abs=1e-5)
    grid = DirichletGrid1D.from_spacing(-10.0, 10.0, 0.01)
    x = grid.coordinates
    psi = gaussian_packet(grid, x0=3.0, sigma0=1.0 / math.sqrt(2.0), k0=0.0)
    hamiltonian = csc_matrix(-0.5 * grid.laplacian() + diags(0.5 * x**2))
    unit = identity(grid.points, dtype=np.complex128, format="csc")
    dt = math.pi / 30.0
    solver = splu(csc_matrix(unit + 0.5j * dt * hamiltonian))
    explicit = csc_matrix(unit - 0.5j * dt * hamiltonian)
    worst = 0.0
    for n in range(1, 121):
        psi = solver.solve(explicit @ psi)
        mean = float(np.abs(psi) ** 2 @ x) * grid.dx
        worst = max(worst, abs(mean - od.coherent_state_mean(3.0, 1.0, n * dt)))
    assert round(worst, 4) == 2.4929


def test_converged_coherent_state_follows_x0_cos_t() -> None:
    result = _coherent_cn(10)
    assert round(_max_mean_deviation(result), 4) == 0.0067
    assert result.energy_spread == pytest.approx(3.0 / math.sqrt(2.0), rel=1e-5)


def test_a_packet_that_starts_in_the_edge_zone_is_flagged_at_frame_zero() -> None:
    grid = DirichletGrid1D.from_spacing(-10.0, 10.0, 0.1)
    psi0 = gaussian_packet(grid, x0=9.0, sigma0=0.5, k0=0.0)
    result = crank_nicolson(
        grid, np.zeros(grid.points), psi0, dt=0.01, substeps=1, wall_kind="computational"
    )
    assert result.edge_probability is not None
    assert result.edge_probability[0] > EDGE_THRESHOLD
    assert result.first_edge_frame == 0


def test_a_non_normalised_initial_state_is_reported_not_renormalised() -> None:
    grid = DirichletGrid1D.from_spacing(-10.0, 10.0, 0.1)
    psi0 = 1.1 * gaussian_packet(grid, x0=0.0, sigma0=1.0, k0=0.0)
    result = crank_nicolson(
        grid, np.zeros(grid.points), psi0, dt=0.01, substeps=1, wall_kind="physical"
    )
    assert result.norm_error[0] == pytest.approx(0.21, abs=1e-12)
    assert result.norm_error.min() == pytest.approx(0.21, abs=1e-11)


@pytest.mark.parametrize(
    ("dx", "mean", "edge_frame"), [(0.2, 13.3359, 95), (0.1, 13.8328, 85), (0.05, 13.9581, 82)]
)
def test_free_packet_grid_dispersion_and_wall_arrival(
    dx: float, mean: float, edge_frame: int
) -> None:
    free = _free_packet(2.0, dx)
    assert round(float(free.mean_x[-1]), 4) == mean
    assert free.edge_probability is not None
    assert free.edge_probability.max() <= 3.93e-10
    assert _free_packet(4.0, dx).first_edge_frame == edge_frame


@pytest.mark.parametrize(("points", "x", "weight"), [(15, 3, 0.5), (15, 4, 0.0), (3, 2, 1.0)])
def test_edge_zone_covers_at_least_three_cells_and_counts_each_once(
    points: int, x: int, weight: float
) -> None:
    grid = DirichletGrid1D(0.0, float(points + 1), points)
    psi0 = np.asarray(grid.coordinates == x, dtype=np.complex128)
    run = crank_nicolson(
        grid, np.zeros(points), psi0, dt=0.01, substeps=1, wall_kind="computational"
    )
    assert run.edge_probability is not None
    assert run.edge_probability[0] == weight


def test_periodic_centroid_at_the_seam_belongs_to_the_half_open_box() -> None:
    grid = PeriodicGrid1D(-2.0, 2.0, 16)
    psi0 = np.zeros(grid.points, dtype=np.complex128)
    psi0[0], psi0[-1] = 2, 1e-12
    run = crank_nicolson(
        grid, np.zeros(grid.points), psi0, dt=0.1, substeps=1, wall_kind="periodic"
    )
    assert np.all((grid.x_min <= run.mean_x) & (run.mean_x < grid.x_max))
    assert run.mean_x[0] == grid.x_min


def test_a_zero_wavefunction_cannot_define_position_moments() -> None:
    grid = DirichletGrid1D(0, 10, 19)
    with pytest.raises(ValueError, match="zero norm"):
        crank_nicolson(grid, np.zeros(19), np.zeros(19), dt=0.01, substeps=1, wall_kind="physical")


def test_evolution_requires_a_real_potential() -> None:
    grid = DirichletGrid1D(0, 10, 19)
    with pytest.raises(ValueError, match="potential must be real"):
        crank_nicolson(grid, np.full(19, 1j), np.ones(19), dt=0.1, substeps=1, wall_kind="physical")


def test_both_periodic_seam_coordinates_identify_the_same_flux_cut() -> None:
    grid = PeriodicGrid1D(0, math.tau, 64)
    state = np.exp(1j * grid.coordinates) / math.sqrt(math.tau)
    run = crank_nicolson(
        grid,
        np.zeros(64),
        state,
        dt=0.02,
        substeps=2,
        wall_kind="periodic",
        cuts={"left": grid.x_min, "right": grid.x_max},
    )
    current = math.sin(grid.dx) / (math.tau * grid.dx)
    np.testing.assert_allclose(run.flux["right"], current * run.times, atol=1e-13, rtol=0.0)
    np.testing.assert_array_equal(run.flux["left"], run.flux["right"])


def test_shifted_cn_double_well_tunnelling_agrees_with_two_level_probability() -> None:
    grid = DirichletGrid1D.from_spacing(-8.0, 8.0, 0.005)
    potential = PiecewiseConstantPotential(
        (-1.25, -0.25, 0.25, 1.25), (0.0, -10.0, 0.0, -10.0, 0.0)
    ).sample(grid)
    bound = dirichlet_bound_states(grid, potential, 2)
    left = np.asarray((bound.states[0] + bound.states[1]) / math.sqrt(2), dtype=np.complex128)
    run = crank_nicolson(
        grid,
        potential,
        left,
        dt=40.0 / (120 * 34),
        substeps=34,
        wall_kind="computational",
        regions=(Region("right", 0.0, math.inf),),
    )
    right = run.regions["right"]
    assert round(float(right[0]), 5) == 0.00678
    assert round(float(right.max()), 5) == 0.99316
    assert round(float(right[-1]), 5) == 0.16757
    reference = 0.5 + (right[0] - 0.5) * np.cos(np.diff(bound.energies)[0] * run.times)
    assert np.max(np.abs(right - reference)) <= 1.3e-6


def _coherent_split(substeps: int) -> EvolutionResult:
    grid = PeriodicGrid1D(-10.0, 10.0, 256)
    psi0 = gaussian_packet(grid, x0=3.0, sigma0=1.0 / math.sqrt(2.0), k0=0.0)
    return propagate.split_operator(
        grid,
        HarmonicPotential(1.0).sample(grid),
        psi0,
        dt=(math.pi / 30.0) / substeps,
        substeps=substeps,
    )


def test_split_operator_is_second_order_in_time_against_exact_spectral_propagation() -> None:
    grid = PeriodicGrid1D(-10.0, 10.0, 128)
    potential = HarmonicPotential(1.0).sample(grid)
    psi0 = gaussian_packet(grid, x0=2.0, sigma0=0.8, k0=1.0)
    k = grid.wavenumbers()
    kinetic = np.fft.ifft(0.5 * k[:, None] ** 2 * np.fft.fft(np.eye(128), axis=0), axis=0)
    energies, vectors = np.linalg.eigh(kinetic + np.diag(potential))
    exact = vectors @ (np.exp(-2.4j * energies) * (vectors.conj().T @ psi0))
    errors = []
    for substeps in (1, 2, 4):
        result = propagate.split_operator(
            grid, potential, psi0, dt=2.4 / (120 * substeps), substeps=substeps
        )
        errors.append(grid.norm(result.psi[-1] - exact))
    orders = [math.log2(errors[i] / errors[i + 1]) for i in range(2)]
    assert orders == pytest.approx([2.0, 2.0], abs=0.01)


def test_split_energy_wobble_is_spectral_and_scales_as_dt_squared() -> None:
    one, ten = _coherent_split(1), _coherent_split(10)
    assert one.energy0 == pytest.approx(5.0, abs=1e-12)
    assert round(float(one.energy_drift.max()), 6) == 0.002467
    assert round(float(one.energy_drift.max()) * one.energy0, 5) == 0.01234
    assert round(float(ten.energy_drift.max()) * ten.energy0, 7) == 0.0001234
    assert one.energy_drift.max() / ten.energy_drift.max() == pytest.approx(100.0, rel=0.05)
    assert round(_max_mean_deviation(one), 4) == 0.0151
    assert round(_max_mean_deviation(ten), 5) == 0.00015
    assert one.norm_error.max() <= 1e-12


@pytest.mark.parametrize(("k0", "centre"), [(2.0, 14.0), (4.0, 38.0)])
def test_split_operator_is_exact_in_time_without_a_potential(k0: float, centre: float) -> None:
    grid = PeriodicGrid1D.from_spacing(-40.0, 40.0, 0.2)
    psi0 = gaussian_packet(grid, x0=-10.0, sigma0=2.0, k0=k0)
    coarse = propagate.split_operator(grid, np.zeros(grid.points), psi0, dt=0.05, substeps=2)
    fine = propagate.split_operator(grid, np.zeros(grid.points), psi0, dt=0.025, substeps=4)
    assert np.max(np.abs(coarse.psi - fine.psi)) <= 1e-12
    density = od.periodized_gaussian_density(
        grid.coordinates, 12.0, period=80.0, x0=-10.0, sigma0=2.0, k0=k0
    )
    l2 = math.sqrt(float(np.sum((np.abs(coarse.psi[-1]) ** 2 - density) ** 2)) * grid.dx)
    assert l2 <= 1e-9
    assert coarse.mean_x[-1] == pytest.approx(centre, abs=1e-9)
    assert coarse.sigma_x[-1] == pytest.approx(od.free_gaussian_width(2.0, 12.0), rel=1e-9)
    assert coarse.energy_drift.max() <= 1e-12


def test_split_operator_needs_a_periodic_grid() -> None:
    grid = DirichletGrid1D.from_spacing(-10.0, 10.0, 0.5)
    psi0 = gaussian_packet(grid, x0=0.0, sigma0=1.0, k0=0.0)
    with pytest.raises(ValueError, match="PeriodicGrid1D"):
        propagate.split_operator(grid, np.zeros(grid.points), psi0, dt=0.1, substeps=1)  # type: ignore[arg-type]


def test_split_operator_has_no_edge_zone_and_uses_the_same_display_rule() -> None:
    periodic = PeriodicGrid1D(0.0, 2048.0, 2048)
    ring = propagate.split_operator(
        periodic,
        np.zeros(2048),
        gaussian_packet(periodic, x0=2040.0, sigma0=5.0, k0=0.0),
        dt=1.0,
        substeps=1,
    )
    assert ring.edge_probability is None
    assert ring.first_edge_frame is None
    assert ring.display_index[-2:].tolist() == [2046, 2047]
    assert ring.display_index.size == 684


def test_split_flux_and_continuity_use_shifted_midpoint_spectral_current() -> None:
    grid = PeriodicGrid1D(0.0, math.tau, 64)
    dt = 0.04
    potential = np.full(grid.points, 10.0)
    modes = np.array([1.0, 3.0])
    energies = 10.0 + 0.5 * modes**2
    coefficients = np.array([0.6, 0.8])
    waves = (
        coefficients[:, None] * np.exp(1j * modes[:, None] * grid.coordinates) / math.sqrt(math.tau)
    )
    cut_index = 5
    run = propagate.split_operator(
        grid,
        potential,
        waves.sum(axis=0),
        dt=dt,
        substeps=1,
        cuts={"cut": grid.coordinates[cut_index]},
    )
    e_ref = float(coefficients**2 @ energies)
    assert run.e_ref == run.energy0 == pytest.approx(e_ref, abs=1e-14)
    exact = np.exp(-1j * run.times[:, None] * energies) @ waves
    np.testing.assert_allclose(run.psi, exact, atol=1e-13, rtol=0.0)

    # Differentiate the two Fourier modes analytically to obtain J and dJ/dx.
    phase = np.exp(-1j * run.times[:, None] * (energies - e_ref))
    midpoint = (phase[:-1] + phase[1:]) / 2
    bar = midpoint @ waves
    current = np.imag(bar.conj() * (midpoint @ (1j * modes[:, None] * waves)))
    divergence = np.imag(bar.conj() * (midpoint @ (-(modes[:, None] ** 2) * waves)))
    flux = dt * np.cumsum(current[:, cut_index])
    np.testing.assert_allclose(run.flux["cut"][1:], flux, atol=1e-13, rtol=0.0)
    density = np.abs(exact) ** 2
    rate = np.diff(density, axis=0) / dt
    scale = max(np.abs(rate).max(), density.max() / run.times[-1])
    relative = np.abs(rate + divergence).max(axis=1) / scale
    np.testing.assert_allclose(run.continuity_residual[1:], relative, atol=1e-12, rtol=0.0)


def test_energy_spread_of_two_modes_is_independent_of_the_potential_offset() -> None:
    grid = PeriodicGrid1D(0.0, math.tau, 64)
    x = grid.coordinates
    state = (0.6 * np.exp(1j * x) + 0.8 * np.exp(3j * x)) / math.sqrt(math.tau)
    potential = np.full(grid.points, 1e8)
    cn = crank_nicolson(grid, potential, state, dt=0.02, substeps=1, wall_kind="periodic")
    split = propagate.split_operator(grid, potential, state, dt=0.02, substeps=1)
    finite_difference_gap = (math.cos(grid.dx) - math.cos(3 * grid.dx)) / grid.dx**2
    assert cn.energy_spread == pytest.approx(0.6 * 0.8 * finite_difference_gap, abs=1e-8)
    assert split.energy_spread == pytest.approx(0.6 * 0.8 * (4.5 - 0.5), abs=1e-8)
