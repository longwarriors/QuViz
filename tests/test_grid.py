from __future__ import annotations

import numpy as np
import pytest

from quviz.solvers.grid import DirichletGrid1D, PeriodicGrid1D


def test_dirichlet_grid_coordinates_and_dx_share_one_contract() -> None:
    grid = DirichletGrid1D(-1.0, 1.0, points=3)
    assert grid.dx == pytest.approx(0.5)
    assert grid.coordinates == pytest.approx([-0.5, 0.0, 0.5])
    assert np.diff(grid.coordinates) == pytest.approx(np.full(2, grid.dx))

    expected = np.asarray([[-2.0, 1.0, 0.0], [1.0, -2.0, 1.0], [0.0, 1.0, -2.0]]) / grid.dx**2
    assert grid.laplacian().toarray() == pytest.approx(expected)


def test_periodic_grid_is_half_open() -> None:
    grid = PeriodicGrid1D(0.0, 2.0, points=4)
    assert grid.dx == pytest.approx(0.5)
    assert grid.coordinates == pytest.approx([0.0, 0.5, 1.0, 1.5])
    assert 2.0 not in grid.coordinates


@pytest.mark.parametrize(
    ("x_min", "x_max", "points"),
    [
        (float("nan"), 1.0, 5),
        (0.0, float("inf"), 5),
        (-float("inf"), 0.0, 5),
        (1.0, 1.0, 5),
        (2.0, 1.0, 5),
        (0.0, 1.0, 4.5),
        (0.0, 1.0, True),
        (0.0, 1.0, 2),
        (True, 2.0, 5),
        ("0", 1.0, 5),
    ],
)
def test_dirichlet_grid_rejects_invalid_construction(
    x_min: object, x_max: object, points: object
) -> None:
    with pytest.raises(ValueError):
        DirichletGrid1D(x_min, x_max, points)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("x_min", "x_max", "points"),
    [
        (float("nan"), 1.0, 8),
        (0.0, float("inf"), 8),
        (1.0, 0.0, 8),
        (0.0, 1.0, 8.5),
        (0.0, 1.0, False),
        (0.0, 1.0, 3),
    ],
)
def test_periodic_grid_rejects_invalid_construction(
    x_min: object, x_max: object, points: object
) -> None:
    with pytest.raises(ValueError):
        PeriodicGrid1D(x_min, x_max, points)  # type: ignore[arg-type]


def test_grids_canonicalise_numpy_scalars_to_python_numbers() -> None:
    grid = DirichletGrid1D(np.float32(-1.0), np.int64(1), np.int64(3))  # type: ignore[arg-type]
    assert type(grid.x_min) is float
    assert type(grid.x_max) is float
    assert type(grid.points) is int
    assert grid.dx == 0.5


def test_dirichlet_nodes_include_both_boundaries_and_share_the_spacing() -> None:
    grid = DirichletGrid1D(-1.0, 1.0, points=3)
    assert grid.nodes.tolist() == [-1.0, -0.5, 0.0, 0.5, 1.0]
    assert grid.coordinates.tolist() == grid.nodes[1:-1].tolist()


def test_weights_are_the_constant_spacing_on_both_grids() -> None:
    dirichlet = DirichletGrid1D(0.0, 2.0, points=7)
    periodic = PeriodicGrid1D(0.0, 2.0, points=8)
    assert dirichlet.weights.tolist() == [0.25] * 7
    assert periodic.weights.tolist() == [0.25] * 8


def test_dirichlet_weights_integrate_a_sine_mode_exactly() -> None:
    # sin(pi x) vanishes on both walls of [0, 1]; the trapezoidal rule with the
    # zero boundary values integrates sin^2 exactly: sum dx sin^2 = 1/2.
    grid = DirichletGrid1D(0.0, 1.0, points=9)
    mode = np.sin(np.pi * grid.coordinates)
    assert float(grid.weights @ mode**2) == pytest.approx(0.5, abs=1e-15)
    assert grid.norm(mode) == pytest.approx(np.sqrt(0.5), abs=1e-15)


def test_periodic_weights_integrate_resolved_fourier_modes_exactly() -> None:
    grid = PeriodicGrid1D(0.0, 2.0 * np.pi, points=16)
    x = grid.coordinates
    for m in range(-7, 8):
        mode = np.exp(1j * m * x)
        expected = 2.0 * np.pi if m == 0 else 0.0
        assert abs(grid.inner_product(np.ones(16), mode) - expected) <= 1e-13


def test_inner_product_conjugates_the_first_argument() -> None:
    grid = PeriodicGrid1D(0.0, 1.0, points=4)
    f = np.array([1j, 0.0, 0.0, 0.0])
    g = np.array([1.0, 0.0, 0.0, 0.0])
    assert grid.inner_product(f, g) == pytest.approx(-0.25j)
    assert grid.inner_product(g, f) == pytest.approx(0.25j)
    assert grid.norm(f) == pytest.approx(0.5)


def test_inner_product_rejects_arrays_of_the_wrong_shape() -> None:
    grid = DirichletGrid1D(0.0, 1.0, points=3)
    with pytest.raises(ValueError, match=r"shape \(3,\)"):
        grid.inner_product(np.ones(4), np.ones(3))
    with pytest.raises(ValueError, match=r"shape \(3,\)"):
        grid.inner_product(np.ones(3), np.ones((3, 1)))


def test_is_node_accepts_boundary_nodes_and_rejects_everything_else() -> None:
    grid = DirichletGrid1D.from_spacing(-8.0, 8.0, 0.005)
    assert grid.is_node(-8.0)
    assert grid.is_node(8.0)
    assert grid.is_node(-1.0)
    assert grid.is_node(1.0 + 1e-13)
    assert not grid.is_node(1.0 + 1e-10)
    assert not grid.is_node(1.0025)
    assert not grid.is_node(8.005)
    assert not grid.is_node(float("nan"))
    periodic = PeriodicGrid1D(0.0, 2.0, points=4)
    assert periodic.is_node(0.0)
    assert periodic.is_node(1.5)
    assert periodic.is_node(2.0)
    assert not periodic.is_node(0.25)
    assert not periodic.is_node(2.5)


def test_from_spacing_builds_the_grid_whose_spacing_divides_the_box() -> None:
    grid = DirichletGrid1D.from_spacing(-8.0, 8.0, 0.005)
    assert grid.points == 3199
    assert grid.dx == pytest.approx(0.005, rel=1e-15)
    periodic = PeriodicGrid1D.from_spacing(-40.0, 40.0, 0.2)
    assert periodic.points == 400
    assert periodic.dx == pytest.approx(0.2, rel=1e-15)


def test_from_spacing_refuses_a_spacing_that_does_not_divide_the_box() -> None:
    with pytest.raises(ValueError, match="网格间距不能整除计算盒"):
        DirichletGrid1D.from_spacing(-1.0, 1.0, 0.3)
    with pytest.raises(ValueError, match="网格间距不能整除计算盒"):
        PeriodicGrid1D.from_spacing(0.0, 1.0, 0.3)
    with pytest.raises(ValueError, match="dx must be positive"):
        DirichletGrid1D.from_spacing(0.0, 1.0, -0.25)
    with pytest.raises(ValueError, match="网格太粗"):
        DirichletGrid1D.from_spacing(0.0, 1.0, 0.5)
    with pytest.raises(ValueError, match="网格太粗"):
        PeriodicGrid1D.from_spacing(0.0, 1.0, 0.5)


def test_periodic_laplacian_is_the_three_point_circulant() -> None:
    grid = PeriodicGrid1D(0.0, 2.0, points=4)
    expected = (
        np.asarray(
            [
                [-2.0, 1.0, 0.0, 1.0],
                [1.0, -2.0, 1.0, 0.0],
                [0.0, 1.0, -2.0, 1.0],
                [1.0, 0.0, 1.0, -2.0],
            ]
        )
        / grid.dx**2
    )
    assert grid.laplacian().toarray() == pytest.approx(expected)


def test_periodic_laplacian_and_wavenumbers_agree_on_fourier_modes() -> None:
    grid = PeriodicGrid1D(0.0, 2.0 * np.pi, points=32)
    k = grid.wavenumbers()
    assert k[:3].tolist() == pytest.approx([0.0, 1.0, 2.0])
    assert k[-1] == pytest.approx(-1.0)
    x = grid.coordinates
    for m in (1, 3, 7):
        mode = np.exp(1j * m * x)
        discrete = -4.0 * np.sin(m * grid.dx / 2.0) ** 2 / grid.dx**2
        assert np.max(np.abs(grid.laplacian() @ mode - discrete * mode)) <= 1e-12
        spectral = np.fft.ifft(-(k**2) * np.fft.fft(mode))
        assert np.max(np.abs(spectral + m**2 * mode)) <= 1e-12
