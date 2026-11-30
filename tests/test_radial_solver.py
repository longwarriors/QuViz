"""Tests for the spherically symmetric radial Schrödinger solver and Coulomb origin gates."""

from __future__ import annotations

import math

import numpy as np
import pytest
from scipy.optimize import brentq

from quviz.physics.hydrogenic import hydrogenic_energy_hartree, radial_node_radii
from quviz.solvers.radial import (
    RadialGrid,
    coulomb_potential,
    hard_cutoff_coulomb_potential,
    radial_box_error,
    radial_eigenstates,
    radial_refine,
    spherical_well_potential,
    yukawa_potential,
)


def test_radial_grid_dual_cell_weights_match_physical_trapezoid_exactly() -> None:
    for mapping in ("exponential", "quadratic", "uniform"):
        grid = RadialGrid(r_max_bohr=60.0, points=120, mapping=mapping, r0_bohr=0.1)
        r = grid.coordinates
        u = r * np.exp(-r / 2.0)
        trap = float(np.trapezoid(np.r_[0.0, u**2, 0.0], grid.nodes))
        assert grid.norm(u) ** 2 == pytest.approx(trap, rel=1e-14, abs=1e-15)
        # Inner product conjugates the first argument.
        ip = grid.inner_product(1j * u, u)
        assert ip.real == pytest.approx(0.0, abs=1e-15)
        assert ip.imag == pytest.approx(-trap, rel=1e-14)


def test_radial_grid_and_potential_validation() -> None:
    with pytest.raises(ValueError, match="r_max_bohr"):
        RadialGrid(r_max_bohr=0.0, points=32)
    with pytest.raises(ValueError, match="r_max_bohr"):
        RadialGrid(r_max_bohr=True, points=32)
    with pytest.raises(ValueError, match="points"):
        RadialGrid(r_max_bohr=10.0, points=8)
    with pytest.raises(ValueError, match="points"):
        RadialGrid(r_max_bohr=10.0, points=True)
    with pytest.raises(ValueError, match="mapping"):
        RadialGrid(r_max_bohr=10.0, points=32, mapping="log")  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="r0_bohr"):
        RadialGrid(r_max_bohr=10.0, points=32, r0_bohr=-0.1)

    grid = RadialGrid(r_max_bohr=20.0, points=32)
    with pytest.raises(ValueError, match="factor"):
        grid.refined(1)
    with pytest.raises(ValueError, match="shape"):
        grid.inner_product([1.0], [1.0])
    with pytest.raises(ValueError, match="strictly positive"):
        coulomb_potential([0.0, 1.0])
    with pytest.raises(ValueError, match="screening"):
        yukawa_potential([1.0], screening=-0.1)
    with pytest.raises(ValueError, match="cutoff_bohr"):
        hard_cutoff_coulomb_potential([1.0], cutoff_bohr=0.0)
    with pytest.raises(ValueError, match="radius_bohr"):
        spherical_well_potential(grid, radius_bohr=20.0, depth_hartree=1.0)


@pytest.mark.parametrize("z", [1, 2])
def test_exponential_radial_solver_matches_analytic_hydrogen_and_kato_cusp(z: int) -> None:
    grid = RadialGrid(r_max_bohr=60.0, points=799, mapping="exponential", r0_bohr=0.1 / z)
    for ell, ns in ((0, (1, 2, 3)), (1, (2, 3)), (2, (3,))):
        result = radial_eigenstates(
            grid, coulomb_potential(grid.coordinates, z=z), ell=ell, count=max(ns) - ell
        )
        assert result.orthonormality_error < 1e-12
        for n in ns:
            idx = n - ell - 1
            e_ref = hydrogenic_energy_hartree(n, z=z)
            l2 = ell * (ell + 1)
            r_ref = (3 * n * n - l2) / (2 * z)
            r2_ref = n * n * (5 * n * n + 1 - 3 * l2) / (2 * z * z)

            assert result.energies_hartree[idx] == pytest.approx(e_ref, rel=5e-5)
            assert result.mean_r_bohr[idx] == pytest.approx(r_ref, rel=3e-4)
            assert result.mean_r2_bohr2[idx] == pytest.approx(r2_ref, rel=5e-4)
            assert result.classifications[idx] == "bound"
            assert len(radial_node_radii(n, ell, z=z)) == idx
            if ell == 0:
                cusp = result.kato_cusp_ratios[idx]
                assert cusp is not None
                assert cusp == pytest.approx(-float(z), rel=1e-3)
            else:
                assert result.kato_cusp_ratios[idx] is None


def test_coulomb_origin_hard_cutoff_negative_control_and_mapped_convergence() -> None:
    """Closing quality-gates.md: a hard Coulomb cutoff leaves an irreducible 1s bias."""

    coarse = RadialGrid(r_max_bohr=60.0, points=199, mapping="exponential", r0_bohr=0.1)
    ref = radial_refine(coarse, lambda g: coulomb_potential(g.coordinates, z=1.0), ell=0, count=2)
    assert ref.observed_order[0] is not None and 1.95 < ref.observed_order[0] < 2.05
    assert ref.observed_order[1] is not None and 1.95 < ref.observed_order[1] < 2.05
    assert abs(ref.fine.energies_hartree[0] - (-0.5)) < 1e-5
    assert abs(ref.richardson_hartree[0] - (-0.5)) < 1e-7

    # Exponential map is dramatically more accurate than uniform grid at the same N.
    uniform = RadialGrid(r_max_bohr=60.0, points=399, mapping="uniform")
    u_res = radial_eigenstates(
        uniform, coulomb_potential(uniform.coordinates, z=1.0), ell=0, count=1
    )
    assert abs(u_res.energies_hartree[0] - (-0.5)) > 50.0 * abs(
        ref.medium.energies_hartree[0] - (-0.5)
    )

    # Negative control: hard cutoff at r_cut = 0.25 bohr raises 1s by ~+0.0267 Ha
    # even on the finest grid; refining the mesh cannot remove the wrong origin physics.
    cut_ref = radial_refine(
        coarse,
        lambda g: hard_cutoff_coulomb_potential(g.coordinates, z=1.0, cutoff_bohr=0.25),
        ell=0,
        count=1,
    )
    assert cut_ref.fine.energies_hartree[0] - (-0.5) > 0.025


def test_yukawa_screening_lifts_hydrogen_degeneracy_and_separates_box_error() -> None:
    grid = RadialGrid(r_max_bohr=60.0, points=199, mapping="exponential", r0_bohr=0.1)
    # mu = 0.05: 2s < 2p and 3s < 3p < 3d all bound with clean second-order convergence.
    s_ref = radial_refine(
        grid, lambda g: yukawa_potential(g.coordinates, z=1.0, screening=0.05), ell=0, count=3
    )
    p_ref = radial_refine(
        grid, lambda g: yukawa_potential(g.coordinates, z=1.0, screening=0.05), ell=1, count=2
    )
    d_ref = radial_refine(
        grid, lambda g: yukawa_potential(g.coordinates, z=1.0, screening=0.05), ell=2, count=1
    )
    e2s = float(s_ref.fine.energies_hartree[1])
    e2p = float(p_ref.fine.energies_hartree[0])
    e3s = float(s_ref.fine.energies_hartree[2])
    e3p = float(p_ref.fine.energies_hartree[1])
    e3d = float(d_ref.fine.energies_hartree[0])
    assert e2s < e2p < 0.0
    assert e3s < e3p < e3d < 0.0
    assert e2p - e2s == pytest.approx(0.001031, abs=1e-5)
    assert s_ref.observed_order[1] is not None and 1.95 < s_ref.observed_order[1] < 2.05

    # mu = 0.10: 3d is pushed into the continuum -> classified as a box state.
    d_unbound = radial_eigenstates(
        grid.refined(2),
        yukawa_potential(grid.refined(2).coordinates, z=1.0, screening=0.10),
        ell=2,
        count=1,
    )
    assert d_unbound.classifications[0] == "box"
    assert d_unbound.energies_hartree[0] > 0.0

    # Box error ledger on 4s bare hydrogen at R=40 vs R=80 is clearly non-zero and positive.
    box_grid = RadialGrid(r_max_bohr=40.0, points=199, mapping="exponential", r0_bohr=0.1)
    box = radial_box_error(
        box_grid, lambda g: coulomb_potential(g.coordinates, z=1.0), ell=0, count=4
    )
    assert box.box_error_hartree[0] == 0.0  # 1s is exponentially unaffected by R=40 wall
    assert box.box_error_hartree[3] > 1e-4  # 4s feels the R=40 wall strongly


def test_spherical_finite_well_matches_analytic_s_wave_root_and_threshold() -> None:
    radius, depth = 2.0, 5.0
    # s-wave bound-state transcendental equation: k * cot(k * a) = -kappa, k^2 + kappa^2 = 2 V0
    z0 = radius * math.sqrt(2.0 * depth)

    def f(z: float) -> float:
        return z / math.tan(z) + math.sqrt(z0 * z0 - z * z)

    root = float(brentq(f, math.pi / 2 + 1e-9, min(math.pi - 1e-9, z0 - 1e-9)))
    e0_exact = root * root / (2.0 * radius * radius) - depth

    grid = RadialGrid(r_max_bohr=20.0, points=399, mapping="uniform")
    pot = spherical_well_potential(grid, radius_bohr=radius, depth_hartree=depth)
    res = radial_eigenstates(grid, pot, ell=0, count=1)
    assert res.classifications[0] == "bound"
    assert res.energies_hartree[0] == pytest.approx(e0_exact, abs=5e-4)

    # Below threshold V0 * a^2 < pi^2 / 8, a 3D spherical well has NO bound state.
    shallow_depth = (math.pi**2) / (8.0 * radius**2) * 0.6
    shallow = radial_eigenstates(
        grid,
        spherical_well_potential(grid, radius_bohr=radius, depth_hartree=shallow_depth),
        ell=0,
        count=1,
    )
    assert shallow.classifications[0] == "box"
    assert shallow.energies_hartree[0] > 0.0
