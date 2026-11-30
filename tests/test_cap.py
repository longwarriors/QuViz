"""Tests for Complex Absorbing Potentials and discrete absorption conservation ledgers."""

from __future__ import annotations

import numpy as np
import pytest
from scipy.fft import fft, ifft

from quviz.solvers.cap import (
    PolynomialCapSpec,
    cap_profile_1d,
    cap_profile_2d,
    cap_profile_3d,
    cn_absorption_step_diagnostics,
    crank_nicolson_cap_1d,
    strang_absorption_weights,
)
from quviz.solvers.grid import DirichletGrid1D, PeriodicGrid1D
from quviz.solvers.propagate import gaussian_packet


def test_polynomial_cap_spec_rejects_invalid_inputs() -> None:
    with pytest.raises(ValueError, match="width_bohr"):
        PolynomialCapSpec(width_bohr=0.0, strength_hartree=1.0)
    with pytest.raises(ValueError, match="width_bohr"):
        PolynomialCapSpec(width_bohr=True, strength_hartree=1.0)
    with pytest.raises(ValueError, match="width_bohr"):
        PolynomialCapSpec(width_bohr=float("inf"), strength_hartree=1.0)
    with pytest.raises(ValueError, match="strength_hartree"):
        PolynomialCapSpec(width_bohr=5.0, strength_hartree=-0.1)
    with pytest.raises(ValueError, match="order"):
        PolynomialCapSpec(width_bohr=5.0, strength_hartree=1.0, order=1)
    with pytest.raises(ValueError, match="order"):
        PolynomialCapSpec(width_bohr=5.0, strength_hartree=1.0, order=True)


def test_cap_profile_1d_is_zero_in_interior_and_monotone_in_margins() -> None:
    grid = DirichletGrid1D.from_spacing(-60.0, 60.0, 0.25)
    spec = PolynomialCapSpec(width_bohr=20.0, strength_hartree=2.0, order=3)
    w = cap_profile_1d(grid.coordinates, x_min=-60.0, x_max=60.0, spec=spec)
    interior = np.abs(grid.coordinates) <= 40.0
    assert np.all(w[interior] == 0.0)
    right = grid.coordinates > 40.0
    assert np.all(np.diff(w[right]) > 0.0)
    assert np.allclose(w, w[::-1], atol=1e-14)

    w_right = cap_profile_1d(grid.coordinates, x_min=-60.0, x_max=60.0, spec=spec, sides="right")
    assert np.all(w_right[grid.coordinates <= 40.0] == 0.0)
    assert np.allclose(w_right[right], w[right])

    w_left = cap_profile_1d(grid.coordinates, x_min=-60.0, x_max=60.0, spec=spec, sides="left")
    assert np.all(w_left[grid.coordinates >= -40.0] == 0.0)


def test_cap_profile_1d_validation_rejects_empty_interior_and_bad_coords() -> None:
    spec = PolynomialCapSpec(width_bohr=10.0, strength_hartree=1.0)
    with pytest.raises(ValueError, match="x_max"):
        cap_profile_1d([0.0], x_min=5.0, x_max=5.0, spec=spec)
    with pytest.raises(ValueError, match="sides"):
        cap_profile_1d([0.0], x_min=-30.0, x_max=30.0, spec=spec, sides="invalid")  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="physical interior"):
        cap_profile_1d([0.0], x_min=-10.0, x_max=10.0, spec=spec, sides="both")
    with pytest.raises(ValueError, match="inside"):
        cap_profile_1d([-31.0, 0.0], x_min=-30.0, x_max=30.0, spec=spec)
    with pytest.raises(ValueError, match="real"):
        cap_profile_1d([1.0 + 1j], x_min=-30.0, x_max=30.0, spec=spec)
    with pytest.raises(ValueError, match="finite"):
        cap_profile_1d([float("nan")], x_min=-30.0, x_max=30.0, spec=spec)


def test_cap_profile_2d_and_3d_are_additive_and_zero_in_interior() -> None:
    axis = np.linspace(-15.0, 15.0, 31)
    spec = PolynomialCapSpec(width_bohr=5.0, strength_hartree=3.0, order=2)
    w2 = cap_profile_2d(axis, axis, x_min=-15.0, x_max=15.0, y_min=-15.0, y_max=15.0, spec=spec)
    assert w2.shape == (31, 31)
    inner = np.abs(axis) <= 10.0
    assert np.all(w2[np.ix_(inner, inner)] == 0.0)
    assert np.isclose(w2[0, 0], 6.0)

    w3 = cap_profile_3d(
        axis,
        axis,
        axis,
        x_min=-15.0,
        x_max=15.0,
        y_min=-15.0,
        y_max=15.0,
        z_min=-15.0,
        z_max=15.0,
        spec=spec,
    )
    assert w3.shape == (31, 31, 31)
    assert np.all(w3[np.ix_(inner, inner, inner)] == 0.0)
    assert np.isclose(w3[0, 0, 0], 9.0)


def test_cn_cap_closes_local_and_global_absorption_ledger_and_beats_hard_wall() -> None:
    grid = DirichletGrid1D.from_spacing(-60.0, 60.0, 0.25)
    zeros = np.zeros(grid.points, dtype=np.float64)
    psi0 = gaussian_packet(grid, x0=-8.0, sigma0=2.0, k0=2.0)
    spec = PolynomialCapSpec(width_bohr=20.0, strength_hartree=2.0, order=3)
    w = cap_profile_1d(grid.coordinates, x_min=-60.0, x_max=60.0, spec=spec)

    run = crank_nicolson_cap_1d(grid, zeros, psi0, absorber=w, dt=0.1, steps=600)
    assert run.initial_norm == pytest.approx(1.0, abs=1e-13)
    assert run.absorbed_norm > 0.995
    assert run.final_norm < 5e-3
    assert run.max_local_residual < 1e-12
    assert run.global_balance_error < 1e-12

    # Hard-wall control (strength = 0) reflects the entire packet back into the interior.
    wall = crank_nicolson_cap_1d(grid, zeros, psi0, absorber=zeros, dt=0.1, steps=600)
    assert wall.absorbed_norm == 0.0
    assert wall.final_norm == pytest.approx(1.0, abs=1e-12)
    interior = np.abs(grid.coordinates) < 40.0
    cap_interior_prob = float(grid.dx * np.sum(np.abs(run.psi_final[interior]) ** 2))
    wall_interior_prob = float(grid.dx * np.sum(np.abs(wall.psi_final[interior]) ** 2))
    assert cap_interior_prob < 5e-3
    assert wall_interior_prob > 0.95


def test_cn_cap_periodic_and_sign_mutation_negative_control() -> None:
    grid = PeriodicGrid1D.from_spacing(-30.0, 30.0, 0.25)
    zeros = np.zeros(grid.points, dtype=np.float64)
    psi0 = gaussian_packet(grid, x0=0.0, sigma0=2.0, k0=2.0)
    spec = PolynomialCapSpec(width_bohr=10.0, strength_hartree=2.0, order=3)
    w = cap_profile_1d(grid.coordinates, x_min=-30.0, x_max=30.0, spec=spec)

    run = crank_nicolson_cap_1d(grid, zeros, psi0, absorber=w, dt=0.05, steps=200)
    assert run.max_local_residual < 1e-12
    assert run.global_balance_error < 1e-12

    # Negative control: omitting absorber or flipping sign breaks the step continuity ledger.
    step_one = crank_nicolson_cap_1d(grid, zeros, psi0, absorber=w, dt=0.05, steps=1)
    # Wait until packet reaches the margin so W * |psi|^2 is appreciable.
    psi_in_margin = gaussian_packet(grid, x0=24.0, sigma0=1.5, k0=2.0)
    nxt = crank_nicolson_cap_1d(grid, zeros, psi_in_margin, absorber=w, dt=0.05, steps=1).psi_final
    exact = cn_absorption_step_diagnostics(
        psi_in_margin, nxt, dx=grid.dx, dt=0.05, absorber=w, periodic=True
    )
    broken = cn_absorption_step_diagnostics(
        psi_in_margin, nxt, dx=grid.dx, dt=0.05, absorber=zeros, periodic=True
    )
    assert exact.max_local_residual < 1e-12
    assert broken.max_local_residual > 1e-2
    assert step_one.global_balance_error < 1e-12


def test_strang_absorption_ledger_closes_exactly_and_physical_loss_is_second_order() -> None:
    grid = PeriodicGrid1D.from_spacing(-60.0, 60.0, 0.25)
    k = grid.wavenumbers()
    spec = PolynomialCapSpec(width_bohr=20.0, strength_hartree=2.0, order=3)
    w = cap_profile_1d(grid.coordinates, x_min=-60.0, x_max=60.0, spec=spec)
    psi0 = gaussian_packet(grid, x0=-8.0, sigma0=2.0, k0=2.0)

    def run(dt: float, duration: float = 40.0) -> tuple[float, float]:
        steps = round(duration / dt)
        damping = np.exp(-0.5 * dt * w)
        kinetic = np.exp(-0.5j * dt * (k**2))
        first, last = strang_absorption_weights(w, dt)
        both = first + last

        psi = psi0.copy()
        rho = np.abs(psi) ** 2
        n0 = float(grid.dx * np.sum(rho))
        exact_absorbed = float(grid.dx * np.sum(first * rho))
        trap_absorbed = float(dt * grid.dx * np.sum(w * rho))
        for idx in range(1, steps + 1):
            psi = damping * ifft(kinetic * fft(damping * psi))
            rho = np.abs(psi) ** 2
            weight = last if idx == steps else both
            exact_absorbed += float(grid.dx * np.sum(weight * rho))
            trap_absorbed += float((1.0 if idx == steps else 2.0) * dt * grid.dx * np.sum(w * rho))
        n_end = float(grid.dx * np.sum(rho))
        return abs(n_end - n0 + exact_absorbed), abs(n_end - n0 + trap_absorbed)

    exact_errs = []
    trap_errs = []
    for dt in (1 / 16, 1 / 32, 1 / 64):
        ex, tr = run(dt)
        exact_errs.append(ex)
        trap_errs.append(tr)

    assert max(exact_errs) < 1e-12
    order = float(np.log2(trap_errs[1] / trap_errs[2]))
    assert 1.85 < order < 2.15


def test_cap_diagnostics_and_weights_validation() -> None:
    with pytest.raises(ValueError, match="non-negative"):
        strang_absorption_weights([-0.1, 0.0], dt=0.1)
    with pytest.raises(ValueError, match="real"):
        strang_absorption_weights([1j], dt=0.1)
    with pytest.raises(ValueError, match="finite"):
        strang_absorption_weights([float("nan")], dt=0.1)
    with pytest.raises(ValueError, match="dt"):
        strang_absorption_weights([0.0], dt=0.0)

    with pytest.raises(ValueError, match="equal length"):
        cn_absorption_step_diagnostics([1.0], [1.0, 2.0], dx=0.1, dt=0.1, absorber=[0.0])
    with pytest.raises(ValueError, match="finite"):
        cn_absorption_step_diagnostics([float("nan")], [1.0], dx=0.1, dt=0.1, absorber=[0.0])
    with pytest.raises(ValueError, match="non-negative"):
        cn_absorption_step_diagnostics([1.0], [1.0], dx=0.1, dt=0.1, absorber=[-1.0])

    grid = DirichletGrid1D.from_spacing(-10.0, 10.0, 0.5)
    zeros = np.zeros(grid.points)
    with pytest.raises(ValueError, match="steps"):
        crank_nicolson_cap_1d(grid, zeros, zeros, absorber=zeros, dt=0.1, steps=0)
    with pytest.raises(ValueError, match="shape"):
        crank_nicolson_cap_1d(grid, zeros, np.zeros(3), absorber=zeros, dt=0.1, steps=1)
    with pytest.raises(ValueError, match="finite"):
        bad = zeros.copy()
        bad[0] = float("nan")
        crank_nicolson_cap_1d(grid, zeros, bad, absorber=zeros, dt=0.1, steps=1)
    with pytest.raises(ValueError, match="non-negative"):
        crank_nicolson_cap_1d(grid, zeros, zeros, absorber=-np.ones(grid.points), dt=0.1, steps=1)
