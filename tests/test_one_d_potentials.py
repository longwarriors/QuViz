"""Potentials and their grid sampling rules (spec §4.1 potentials.py, §7 item 2)."""

from __future__ import annotations

import math

import numpy as np
import pytest
from scipy.integrate import quad

from quviz.solvers.grid import DirichletGrid1D, PeriodicGrid1D
from quviz.solvers.potentials import HarmonicPotential, PiecewiseConstantPotential


def _finite_well(depth: float = 10.0, half_width: float = 1.0) -> PiecewiseConstantPotential:
    return PiecewiseConstantPotential(edges=(-half_width, half_width), values=(0.0, -depth, 0.0))


def test_harmonic_potential_is_sampled_pointwise() -> None:
    potential = HarmonicPotential(omega=2.0, center=0.5)
    grid = DirichletGrid1D.from_spacing(-3.0, 3.0, 0.25)
    expected = 0.5 * 4.0 * (grid.coordinates - 0.5) ** 2
    assert potential.sample(grid).tolist() == expected.tolist()
    assert potential.evaluate([0.5, 1.5]).tolist() == [0.0, 2.0]
    assert HarmonicPotential.sampling == "point"
    assert potential.asymptotes == (math.inf, math.inf)
    assert potential.knots() is None


@pytest.mark.parametrize(
    ("omega", "center"), [(0.0, 0.0), (-1.0, 0.0), (float("nan"), 0.0), (1.0, float("inf"))]
)
def test_harmonic_potential_rejects_invalid_parameters(omega: float, center: float) -> None:
    with pytest.raises(ValueError):
        HarmonicPotential(omega=omega, center=center)


@pytest.mark.parametrize(
    ("edges", "values"),
    [
        ((1.0, -1.0), (0.0, 1.0, 0.0)),
        ((-1.0, 0.0, 0.0, 1.0), (0.0, -10.0, -10.0, -10.0, 0.0)),
        ((-1.0, 1.0), (0.0, 1.0)),
        ((-1.0, float("nan")), (0.0, 1.0, 0.0)),
        ((-1.0, 1.0), (0.0, float("inf"), 0.0)),
        ((), ()),
    ],
)
def test_piecewise_potential_rejects_invalid_shapes(
    edges: tuple[float, ...], values: tuple[float, ...]
) -> None:
    with pytest.raises(ValueError):
        PiecewiseConstantPotential(edges=edges, values=values)


def test_piecewise_potential_evaluates_open_regions_and_edge_means() -> None:
    potential = _finite_well()
    assert potential.evaluate([-2.0, -1.0, 0.0, 1.0, 2.0]).tolist() == [0.0, -5.0, -10.0, -5.0, 0.0]
    assert PiecewiseConstantPotential.sampling == "cell-average"
    assert potential.asymptotes == (0.0, 0.0)


def test_edge_mean_uses_the_relative_position_tolerance() -> None:
    step = PiecewiseConstantPotential(edges=(1000.0,), values=(1.0, 3.0))
    assert step.evaluate(1000.0 + np.array([-2e-9, -8e-10, 8e-10, 2e-9])).tolist() == [
        1.0,
        2.0,
        2.0,
        3.0,
    ]


def test_constant_potential_needs_no_edges() -> None:
    potential = PiecewiseConstantPotential(edges=(), values=(0.0,))
    grid = DirichletGrid1D.from_spacing(-1.0, 1.0, 0.25)
    assert potential.sample(grid).tolist() == [0.0] * 7
    assert potential.knots() == ((), ())


def test_cell_average_is_the_exact_mean_over_each_cell_even_off_node() -> None:
    potential = PiecewiseConstantPotential(edges=(-0.37, 0.21, 0.4), values=(1.0, -3.0, 2.5, 0.0))
    grid = DirichletGrid1D.from_spacing(-1.0, 1.0, 0.1)
    averages = potential.cell_average(grid)
    for x, value in zip(grid.coordinates, averages, strict=True):
        integral, _ = quad(
            lambda y: float(potential.evaluate(y)), x - 0.05, x + 0.05, points=[-0.37, 0.21, 0.4]
        )
        assert value == pytest.approx(integral / 0.1, abs=1e-12)


def test_cell_average_with_jumps_on_nodes_gives_region_values_and_edge_means() -> None:
    potential = _finite_well()
    grid = DirichletGrid1D.from_spacing(-8.0, 8.0, 0.005)
    averages = potential.sample(grid)
    x = grid.coordinates
    jump = np.isclose(np.abs(x), 1.0, rtol=0.0, atol=1e-9)
    assert np.count_nonzero(jump) == 2
    assert averages[jump].tolist() == [-5.0, -5.0]
    inside = (np.abs(x) < 1.0) & ~jump
    outside = (np.abs(x) > 1.0) & ~jump
    assert set(averages[inside].tolist()) == {-10.0}
    assert set(averages[outside].tolist()) == {0.0}


def test_sample_refuses_a_jump_that_is_not_on_a_node() -> None:
    potential = PiecewiseConstantPotential(edges=(-0.375, 0.375), values=(0.0, -10.0, 0.0))
    grid = DirichletGrid1D.from_spacing(-8.0, 8.0, 0.05)
    assert not potential.jumps_on_nodes(grid)
    with pytest.raises(ValueError, match=r"跳变不在格点上：x = -0.375 bohr 不是网格节点"):  # noqa: RUF001
        potential.sample(grid)
    on_node = DirichletGrid1D.from_spacing(-8.0, 8.0, 0.025)
    assert potential.jumps_on_nodes(on_node)
    assert potential.sample(on_node).shape == (on_node.points,)


def test_jumps_on_nodes_also_works_on_periodic_grids() -> None:
    potential = PiecewiseConstantPotential(edges=(-0.5, 0.5), values=(0.0, 1.0, 0.0))
    assert potential.jumps_on_nodes(PeriodicGrid1D.from_spacing(-2.0, 2.0, 0.25))
    assert not potential.jumps_on_nodes(PeriodicGrid1D.from_spacing(-2.0, 2.0, 0.4))


def test_point_sampling_is_the_one_sided_finite_well_rule() -> None:
    potential = _finite_well()
    grid = DirichletGrid1D.from_spacing(-8.0, 8.0, 0.005)
    x = grid.coordinates
    point = potential.point_sample(grid)
    assert point.tolist() == np.where(np.abs(x) < 1.0 - 1e-9, -10.0, 0.0).tolist()
    differs = np.flatnonzero(point != potential.sample(grid))
    assert np.abs(x[differs]).tolist() == pytest.approx([1.0, 1.0], abs=1e-12)


def test_point_sampling_takes_the_smaller_magnitude_side_on_a_jump_node() -> None:
    grid = DirichletGrid1D.from_spacing(-1.0, 1.0, 0.25)
    step_down = PiecewiseConstantPotential(edges=(0.0,), values=(-4.0, 1.0))
    step_up = PiecewiseConstantPotential(edges=(0.0,), values=(3.0, -1.0))
    middle = int(np.argmin(np.abs(grid.coordinates)))
    assert step_down.point_sample(grid)[middle] == 1.0
    assert step_up.point_sample(grid)[middle] == -1.0
    assert step_down.sample(grid)[middle] == -1.5
    tie = PiecewiseConstantPotential(edges=(0.0,), values=(-1.0, 1.0))
    assert tie.point_sample(grid)[middle] == -1.0


def test_cell_average_preserves_narrow_off_node_regions() -> None:
    grid = DirichletGrid1D(-1.0, 1.0, points=7)
    width = 1e-10 * grid.dx
    thin_barrier = PiecewiseConstantPotential(edges=(0.0, width), values=(0.0, 1e10, 0.0))
    assert thin_barrier.cell_average(grid)[3] == pytest.approx(1.0, abs=1e-6)


def test_knots_duplicate_every_edge_and_omit_the_box_ends() -> None:
    potential = PiecewiseConstantPotential(
        edges=(-2.0, -1.0, 1.0, 2.0), values=(0.0, -10.0, 0.0, -10.0, 0.0)
    )
    xs, vs = potential.knots()
    assert xs == (-2.0, -2.0, -1.0, -1.0, 1.0, 1.0, 2.0, 2.0)
    assert vs == (0.0, -10.0, -10.0, 0.0, 0.0, -10.0, -10.0, 0.0)
