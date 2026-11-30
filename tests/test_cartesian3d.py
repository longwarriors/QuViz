"""Tests for the controlled 3D Cartesian Schrödinger solver and budget guards."""

from __future__ import annotations

import math

import numpy as np
import pytest

from quviz.solvers.cap import PolynomialCapSpec, cap_profile_3d
from quviz.solvers.cartesian3d import (
    MAX_3D_EIGEN_AXIS,
    MAX_3D_EVOLVE_AXIS,
    MAX_3D_STEPS,
    DirichletGrid3D,
    PeriodicGrid3D,
    eigenstates_3d,
    gaussian_packet_3d,
    harmonic_potential_3d,
    strang_split_3d,
)


def test_3d_harmonic_oscillator_eigenvalues_converge_and_preserve_degeneracy() -> None:
    errs = []
    for n in (20, 28):
        grid = DirichletGrid3D.from_bounds(-6.0, 6.0, -6.0, 6.0, -6.0, 6.0, nx=n, ny=n, nz=n)
        pot = harmonic_potential_3d(grid, omega_x=1.0, omega_y=1.0, omega_z=1.0)
        res = eigenstates_3d(grid, pot, count=4, return_states=(n == 20))
        assert res.energies_hartree[0] == pytest.approx(1.5, abs=0.06)
        assert np.allclose(res.energies_hartree[1:4], res.energies_hartree[1], atol=1e-9)
        assert res.energies_hartree[1] == pytest.approx(2.5, abs=0.14)
        errs.append(abs(float(res.energies_hartree[0]) - 1.5))
        if n == 20:
            assert res.states is not None
            assert res.states.shape == (4, 20, 20, 20)
            assert grid.norm(res.states[0]) == pytest.approx(1.0, abs=1e-10)
    assert errs[1] < errs[0]


def test_3d_strang_fft_coherent_oscillator_and_cap_ledger() -> None:
    grid = PeriodicGrid3D.from_bounds(-8.0, 8.0, -8.0, 8.0, -8.0, 8.0, nx=32, ny=32, nz=32)
    pot = harmonic_potential_3d(grid, omega_x=1.0, omega_y=1.0, omega_z=1.0)
    # Coherent state displaced by x0=1.0 with sigma = 1/sqrt(2): <x>(t) = cos(t)
    sigma = 1.0 / math.sqrt(2.0)
    psi0 = gaussian_packet_3d(
        grid, center_xyz=(1.0, 0.0, 0.0), sigma_xyz=(sigma, sigma, sigma), k_xyz=(0.0, 0.0, 0.0)
    )
    dt, steps = 0.02, 50  # T = 1.0
    res = strang_split_3d(grid, pot, psi0, dt=dt, steps=steps)
    assert res.global_balance_error < 1e-12
    assert res.absorbed_norm == 0.0
    assert res.energy_drift is not None and res.energy_drift < 1e-4
    assert res.energy0_hartree == pytest.approx(2.0, abs=1e-6)
    assert res.mean_xyz_bohr[0] == pytest.approx(math.cos(1.0), abs=1e-3)
    assert abs(res.mean_xyz_bohr[1]) < 1e-12
    assert abs(res.mean_xyz_bohr[2]) < 1e-12

    # Free packet hitting 3D CAP closes the discrete absorption ledger to round-off.
    cap = cap_profile_3d(
        grid.x,
        grid.y,
        grid.z,
        x_min=-8.0,
        x_max=8.0,
        y_min=-8.0,
        y_max=8.0,
        z_min=-8.0,
        z_max=8.0,
        spec=PolynomialCapSpec(width_bohr=3.0, strength_hartree=4.0, order=3),
    )
    free_psi = gaussian_packet_3d(
        grid, center_xyz=(0.0, 0.0, 0.0), sigma_xyz=(1.0, 1.0, 1.0), k_xyz=(2.0, 0.0, 0.0)
    )
    cap_run = strang_split_3d(grid, np.zeros(grid.shape), free_psi, dt=0.04, steps=95, absorber=cap)
    assert cap_run.absorbed_norm > 0.3
    assert cap_run.global_balance_error < 1e-12
    assert cap_run.energy_drift is None


def test_3d_cartesian_enforces_budget_caps_and_rejects_singular_potential() -> None:
    over_eigen = DirichletGrid3D.from_bounds(
        -5.0,
        5.0,
        -5.0,
        5.0,
        -5.0,
        5.0,
        nx=MAX_3D_EIGEN_AXIS + 1,
        ny=8,
        nz=8,
    )
    with pytest.raises(ValueError, match="budget"):
        eigenstates_3d(over_eigen, np.zeros(over_eigen.shape), count=1)

    over_evolve = PeriodicGrid3D.from_bounds(
        -5.0,
        5.0,
        -5.0,
        5.0,
        -5.0,
        5.0,
        nx=MAX_3D_EVOLVE_AXIS + 1,
        ny=8,
        nz=8,
    )
    with pytest.raises(ValueError, match="budget"):
        strang_split_3d(
            over_evolve,
            np.zeros(over_evolve.shape),
            np.ones(over_evolve.shape, dtype=np.complex128),
            dt=0.05,
            steps=1,
        )

    small_p = PeriodicGrid3D.from_bounds(-5.0, 5.0, -5.0, 5.0, -5.0, 5.0, nx=8, ny=8, nz=8)
    with pytest.raises(ValueError, match="budget"):
        strang_split_3d(
            small_p,
            np.zeros(small_p.shape),
            np.ones(small_p.shape, dtype=np.complex128),
            dt=0.05,
            steps=MAX_3D_STEPS + 1,
        )

    # A bare -1/r evaluated on a centered grid hits r=0 -> inf and is rejected cleanly.
    centered = DirichletGrid3D.from_bounds(-4.0, 4.0, -4.0, 4.0, -4.0, 4.0, nx=9, ny=9, nz=9)
    gx, gy, gz = np.meshgrid(centered.x, centered.y, centered.z, indexing="ij")
    with np.errstate(divide="ignore"):
        singular_v = -1.0 / np.sqrt(gx**2 + gy**2 + gz**2)
    with pytest.raises(ValueError, match="finite"):
        eigenstates_3d(centered, singular_v, count=1)
