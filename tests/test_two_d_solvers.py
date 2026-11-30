"""Tests for 2D grids, symmetry-resolved 2D eigenstates, wavepackets, double-slit, and scattering."""

from __future__ import annotations

import math

import numpy as np
import pytest
from scipy.signal import find_peaks

from quviz.errors import ScientificComputationError
from quviz.solvers.cap import PolynomialCapSpec, cap_profile_2d
from quviz.solvers.eigen2d import eigenstates_2d, harmonic_potential_2d
from quviz.solvers.grid2d import DirichletGrid2D, PeriodicGrid2D
from quviz.solvers.propagate2d import (
    circular_barrier_potential,
    double_slit_potential,
    fraunhofer_fringe_spacing_bohr,
    gaussian_packet_2d,
    spectral_current_2d,
    strang_split_2d,
)


def test_2d_grids_inner_product_laplacian_and_validation() -> None:
    dgrid = DirichletGrid2D.from_spacing(-2.0, 2.0, -1.0, 1.0, dx=0.5, dy=0.5)
    assert dgrid.shape == (7, 3)
    assert dgrid.cell_area == pytest.approx(0.25)
    gx, gy = dgrid.meshgrid()
    mode = np.sin(math.pi * (gx + 2.0) / 4.0) * np.sin(math.pi * (gy + 1.0) / 2.0)
    assert dgrid.norm(mode) ** 2 == pytest.approx(2.0, rel=1e-12)
    lap = dgrid.laplacian()
    assert lap.shape == (21, 21)

    pgrid = PeriodicGrid2D.from_spacing(-4.0, 4.0, -4.0, 4.0, dx=0.5, dy=0.5)
    assert pgrid.shape == (16, 16)
    kx, ky = pgrid.wavenumbers()
    assert kx.shape == (16,) and ky.shape == (16,)
    assert pgrid.laplacian().shape == (256, 256)
    with pytest.raises(ValueError, match="shape"):
        dgrid.inner_product(np.zeros((2, 2)), np.zeros((2, 2)))
    with pytest.raises(ValueError, match="shape"):
        pgrid.inner_product(np.zeros((2, 2)), np.zeros((2, 2)))


def test_2d_harmonic_oscillator_converges_and_labels_degenerate_doublet_by_symmetry() -> None:
    errors = []
    dxs = []
    for n in (49, 79):
        grid = DirichletGrid2D.from_bounds(-7.0, 7.0, -7.0, 7.0, nx=n, ny=n)
        v = harmonic_potential_2d(grid, omega_x=1.0, omega_y=1.0)
        res_lz = eigenstates_2d(grid, v, count=3, sigma=1.8, symmetry_basis="angular_momentum")
        assert res_lz.orthonormality_error < 1e-12
        assert res_lz.labels[0] == "level 0"
        assert res_lz.labels[1:] == ("m = -1", "m = +1")
        assert res_lz.lz_expectations[1] == pytest.approx(-1.0, abs=0.03)
        assert res_lz.lz_expectations[2] == pytest.approx(+1.0, abs=0.03)
        errors.append(abs(float(res_lz.energies_hartree[0]) - 1.0))
        dxs.append(grid.dx)

        res_par = eigenstates_2d(grid, v, count=3, sigma=1.8, symmetry_basis="parity")
        assert res_par.orthonormality_error < 1e-12
        assert res_par.labels[1:] == ("Px=-, Py=+", "Px=+, Py=-")
        assert res_par.parity_x[1:] == (-1, 1)
        assert res_par.parity_y[1:] == (1, -1)
        assert np.allclose(res_par.lz_expectations, 0.0, atol=1e-10)

    order = math.log(errors[0] / errors[1]) / math.log(dxs[0] / dxs[1])
    assert 1.9 < order < 2.1


def test_2d_eigenstates_refuses_split_multiplet_and_budget_overflow() -> None:
    grid = DirichletGrid2D.from_bounds(-6.0, 6.0, -6.0, 6.0, nx=39, ny=39)
    v = harmonic_potential_2d(grid)
    # count=2 splits the degenerate E=2 doublet -> must fail closed!
    with pytest.raises(ScientificComputationError, match="splits a degenerate 2D multiplet"):
        eigenstates_2d(grid, v, count=2, sigma=1.8)

    # Off-center grid cannot use Cartesian parity basis for a degenerate doublet.
    off = DirichletGrid2D.from_bounds(-5.0, 7.0, -6.0, 6.0, nx=39, ny=39)
    gx, gy = off.meshgrid()
    v_off = 0.5 * ((gx - 1.0) ** 2 + gy**2)
    with pytest.raises(ScientificComputationError, match="centered"):
        eigenstates_2d(off, v_off, count=3, sigma=1.8, symmetry_basis="parity")

    big = DirichletGrid2D.from_bounds(-5.0, 5.0, -5.0, 5.0, nx=160, ny=160)
    with pytest.raises(ValueError, match="budget"):
        eigenstates_2d(big, np.zeros(big.shape), count=1)


def test_2d_free_gaussian_wavepacket_matches_analytic_kinematics_and_conservation() -> None:
    grid = PeriodicGrid2D.from_bounds(-24.0, 24.0, -24.0, 24.0, nx=128, ny=128)
    zeros = np.zeros(grid.shape, dtype=np.float64)
    x0, y0, sx0, sy0, kx0, ky0 = -3.0, -2.0, 1.6, 2.0, 1.6, 0.8
    psi0 = gaussian_packet_2d(grid, x0=x0, y0=y0, sigma_x=sx0, sigma_y=sy0, kx0=kx0, ky0=ky0)

    res = strang_split_2d(grid, zeros, psi0, dt=0.05, steps=80, frames=21, current_grid_size=8)
    duration = 4.0
    assert res.times_au[-1] == pytest.approx(duration)
    assert res.mean_x_bohr[-1] == pytest.approx(x0 + kx0 * duration, abs=1e-11)
    assert res.mean_y_bohr[-1] == pytest.approx(y0 + ky0 * duration, abs=1e-11)
    assert res.sigma_x_bohr[-1] == pytest.approx(math.hypot(sx0, duration / (2.0 * sx0)), abs=1e-11)
    assert res.sigma_y_bohr[-1] == pytest.approx(math.hypot(sy0, duration / (2.0 * sy0)), abs=1e-11)
    assert float(np.max(np.abs(res.norm - 1.0))) < 1e-12
    assert float(np.max(res.balance_error)) < 1e-12
    assert res.energy_drift is not None and float(np.max(res.energy_drift)) < 1e-12

    # Verify standalone spectral_current_2d matches frame 0 current.
    jx0, jy0 = spectral_current_2d(
        psi0, grid, sample_x=res.current_x_indices, sample_y=res.current_y_indices
    )
    assert np.allclose(jx0, res.current_x_frames[0], atol=1e-14)
    assert np.allclose(jy0, res.current_y_frames[0], atol=1e-14)


def test_2d_double_slit_interference_flux_screen_and_cap_suppression() -> None:
    grid = PeriodicGrid2D.from_bounds(-32.0, 32.0, -32.0, 32.0, nx=192, ny=192)
    cap = cap_profile_2d(
        grid.x,
        grid.y,
        x_min=-32.0,
        x_max=32.0,
        y_min=-32.0,
        y_max=32.0,
        spec=PolynomialCapSpec(width_bohr=8.0, strength_hartree=4.0, order=3),
    )
    kx0 = 2.5
    psi0 = gaussian_packet_2d(grid, x0=-16.0, y0=0.0, sigma_x=2.25, sigma_y=5.5, kx0=kx0, ky0=0.0)
    kwargs = dict(
        barrier_x_bohr=-4.0,
        barrier_thickness_bohr=1.5,
        barrier_height_hartree=16.0,
        slit_separation_bohr=6.0,
        slit_width_bohr=2.0,
        edge_width_bohr=0.25,
    )

    res_ab = strang_split_2d(
        grid,
        double_slit_potential(grid, slits="both", **kwargs),
        psi0,
        dt=0.08,
        steps=400,
        absorber=cap,
        frames=21,
        screen_x_bohr=16.0,
        monitor_x_bohr=(-12.0, 22.0),
    )
    res_a = strang_split_2d(
        grid,
        double_slit_potential(grid, slits="lower", **kwargs),
        psi0,
        dt=0.08,
        steps=400,
        absorber=cap,
        frames=21,
        screen_x_bohr=16.0,
    )
    res_b = strang_split_2d(
        grid,
        double_slit_potential(grid, slits="upper", **kwargs),
        psi0,
        dt=0.08,
        steps=400,
        absorber=cap,
        frames=21,
        screen_x_bohr=16.0,
    )

    assert float(np.max(res_ab.balance_error)) < 1e-11
    assert res_ab.absorbed_norm[-1] > 0.999
    # Outgoing backflow just before the right CAP is tiny (< 1e-3), proving no wall echo.
    assert float(res_ab.monitor_backflow_ratio[1]) < 1e-3

    assert res_ab.screen_flux is not None
    assert res_a.screen_flux is not None and res_b.screen_flux is not None
    both = res_ab.screen_flux
    classical = res_a.screen_flux + res_b.screen_flux

    # Interference strongly departs from the classical single-slit sum A + B.
    rel_l1 = float(np.sum(np.abs(both - classical)) / np.sum(classical))
    assert rel_l1 > 0.40

    # Fringe spacing agrees with Fraunhofer formula and shows high visibility.
    peaks = find_peaks(both, prominence=0.01 * float(both.max()))[0]
    centre = peaks[int(np.argmin(np.abs(grid.y[peaks])))]
    left = peaks[peaks < centre][-1]
    right = peaks[peaks > centre][0]
    measured_spacing = 0.5 * float(grid.y[right] - grid.y[left])
    expected_spacing = fraunhofer_fringe_spacing_bohr(
        kx0=kx0, screen_distance_bohr=20.0, slit_separation_bohr=6.0
    )
    assert abs(measured_spacing - expected_spacing) / expected_spacing < 0.10
    dark = 0.5 * (float(both[left:centre].min()) + float(both[centre:right].min()))
    visibility = (float(both[centre]) - dark) / (float(both[centre]) + dark)
    assert visibility > 0.85


def test_2d_circular_barrier_scattering_and_budget_guard() -> None:
    grid = PeriodicGrid2D.from_bounds(-24.0, 24.0, -24.0, 24.0, nx=128, ny=128)
    cap = cap_profile_2d(
        grid.x,
        grid.y,
        x_min=-24.0,
        x_max=24.0,
        y_min=-24.0,
        y_max=24.0,
        spec=PolynomialCapSpec(width_bohr=6.0, strength_hartree=4.0, order=3),
    )
    pot = circular_barrier_potential(
        grid, center_x_bohr=0.0, center_y_bohr=0.0, radius_bohr=3.0, height_hartree=6.0
    )
    psi0 = gaussian_packet_2d(grid, x0=-10.0, y0=0.0, sigma_x=2.0, sigma_y=2.0, kx0=2.0, ky0=0.0)
    res = strang_split_2d(
        grid,
        pot,
        psi0,
        dt=0.05,
        steps=200,
        absorber=cap,
        frames=11,
        monitor_x_bohr=(-6.0, 8.0),
    )
    assert float(np.max(res.balance_error)) < 1e-11
    # Barrier reflects a substantial fraction back through x=-6 while transmitting around it.
    assert float(res.monitor_backward_flux[0]) > 0.05
    assert float(res.monitor_forward_flux[1]) > 0.10

    with pytest.raises(ValueError, match="budget"):
        strang_split_2d(grid, pot, psi0, dt=0.05, steps=3000, frames=11)
    with pytest.raises(ValueError, match="divisible"):
        strang_split_2d(grid, pot, psi0, dt=0.05, steps=15, frames=11)
