"""The static catalog's 90%-mass surfaces, independently reconstructed in a meridian."""

from __future__ import annotations

from math import pi, sqrt, tau
from unittest.mock import patch

import numpy as np
import pytest
from scipy.integrate import simpson
from scipy.optimize import brentq
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.special import lambertw
from skimage.measure import find_contours

from quviz.physics import finite_box, superposition
from quviz.physics.superposition import SuperpositionState, SuperpositionTerm
from quviz.scene import builders
from quviz.scene.builders import build_superposition_isosurface
from quviz.scene.nodal import separating_phase
from test_textbook import playback_frames

PRESETS = {
    "1s-2pz": (((1, 0, 0), (2, 1, 0)), tau / (3 / 8)),
    "1s-3dz2": (((1, 0, 0), (3, 2, 0)), tau / (4 / 9)),
    "2pplus-2pminus": (((2, 1, 1), (2, 1, -1)), 0.0),
}

# Independently known component Euler characteristics at each transition and
# its immediately adjacent connected controls. A list of component counts
# alone would miss the torus in the 1s + 3d state.
TRANSITIONS = {
    "1s-2pz": {0.0: (2, 2), 0.6: (2,), 7.8: (2,), 8.4: (2, 2), 9.0: (2,), 16.2: (2, 2)},
    "1s-3dz2": {
        0.0: (0, 2),
        0.6: (0, 2),
        1.2: (2,),
        6.4: (2,),
        7.0: (2, 2, 2),
        7.6: (2, 2, 2),
        13.0: (2,),
        13.6: (0, 2),
    },
}


def _wavefunction(preset: str, r: np.ndarray, mu: np.ndarray, t: float) -> np.ndarray:
    """Closed hydrogenic forms in atomic units; mu is the symmetry-axis cosine."""
    if preset == "2pplus-2pminus":
        # Equal complex m=±1 terms give -i times the real p_y orbital.
        return -1j * r * mu * np.exp(-r / 2 + 1j * t / 8) / (4 * sqrt(2 * pi))
    one_s = np.exp(-r + 1j * t / 2) / sqrt(2 * pi)
    if preset == "1s-2pz":
        return one_s + r * mu * np.exp(-r / 2 + 1j * t / 8) / (8 * sqrt(pi))
    return one_s + r**2 * (3 * mu**2 - 1) * np.exp(-r / 3 + 1j * t / 18) / (81 * sqrt(12 * pi))


def _meridian_oracle(
    preset: str, t: float, reported_level: float
) -> tuple[float, tuple[int, ...], float]:
    # In (r, cos theta), the azimuth-integrated probability element is
    # 2 pi r^2 |Psi|^2 dr dmu. This uses neither the Cartesian renderer nor
    # its wavefunction, mass-threshold, or connected-component routines.
    radius, dr = np.linspace(0, 50, 2001, retstep=True)
    mu, dmu = np.linspace(-1, 1, 401, retstep=True)
    density = np.abs(_wavefunction(preset, radius[:, None], mu, t)) ** 2
    mass = tau * radius[:, None] ** 2 * density * dr * dmu
    mass[[0, -1], :] *= 0.5
    mass[:, [0, -1]] *= 0.5
    assert mass.sum() == pytest.approx(1, abs=5e-5)
    order = np.argsort(density, axis=None)[::-1]
    threshold_index = np.searchsorted(mass.ravel()[order].cumsum(), 0.9)
    level = float(density.flat[order[threshold_index]])

    def signature(c: float) -> tuple[int, ...]:
        components = []
        for contour in find_contours(density, c):
            if np.array_equal(contour[0], contour[-1]):
                components.append(0)  # rotating a closed meridian gives a torus
            else:
                # An arc with both ends on the axis of rotation sweeps a sphere.
                assert all(endpoint[1] in (0, mu.size - 1) for endpoint in contour[[0, -1]])
                components.append(2)
        return tuple(sorted(components))

    topology = signature(level)
    # The classification must survive a bracket wider than the quadrature error.
    assert signature(level * 0.995) == topology == signature(level * 1.005)
    return level, topology, float(mass[density >= reported_level].sum())


def _cartesian_integral(preset: str, t: float, extent: float, resolution: int) -> float:
    axis, spacing = np.linspace(-extent, extent, resolution, retstep=True)
    x, y, z = np.meshgrid(axis, axis, axis, indexing="ij", sparse=True)
    radius = np.sqrt(x**2 + y**2 + z**2)
    axial = y if preset == "2pplus-2pminus" else z
    mu = np.divide(axial, radius, where=radius > 0, out=np.zeros_like(radius))
    density = np.abs(_wavefunction(preset, radius, mu, t)) ** 2
    return float(simpson(simpson(simpson(density, dx=spacing), dx=spacing), dx=spacing))


def _nodal_peak(preset: str, t: float, rotation: complex) -> float:
    # On Re(a A + b B) = 0, |Im(Psi)| is a constant times the strictly
    # decreasing 1s radial amplitude A. B/A grows as r^l exp((1-1/n) r),
    # so the first cancelling radius is attained at the opposing angular
    # extremum. This solves directly for that radius in the analytic orbital.
    n = 2 if preset == "1s-2pz" else 3
    a = rotation * np.exp(1j * t / 2)
    b = rotation * np.exp(1j * t / (2 * n**2))
    negative_extremum = -1 if n == 2 else 0
    mu = negative_extremum if a.real * b.real > 0 else 1

    def rotated(r: float) -> complex:
        return complex(rotation * _wavefunction(preset, np.asarray(r), np.asarray(mu), t))

    radius = brentq(lambda r: rotated(r).real, 0, 40)
    return rotated(radius).imag ** 2


@pytest.mark.parametrize(
    ("preset", "time"),
    [(preset, t) for preset, (_, period) in PRESETS.items() for t in playback_frames(period)],
)
def test_static_superposition_isosurface(preset: str, time: float) -> None:
    quantum_numbers, _ = PRESETS[preset]
    state = SuperpositionState(
        tuple(SuperpositionTerm(*numbers, sqrt(0.5)) for numbers in quantum_numbers)
    )
    with patch.object(builders, "_signed_surface", wraps=builders._signed_surface) as signed:
        payload = build_superposition_isosurface(
            state, time=time, resolution=65, probability_mass=0.90
        )
    level, expected, measured_mass = _meridian_oracle(preset, time, payload.density_level)
    if time in TRANSITIONS.get(preset, {}):
        assert expected == TRANSITIONS[preset][time]
    if preset != "2pplus-2pminus":
        n = quantum_numbers[1][0]
        moment = np.exp(1j * time) + np.exp(1j * time / n**2)
        rotation = np.exp(-0.5j * np.angle(moment))
        assert signed.call_count == int(_nodal_peak(preset, time, rotation) < payload.density_level)
        if signed.called:
            # Check the actual rotation used to contour. The two signs give
            # the same partition. At the origin only 1s contributes.
            aligned = signed.call_args.args[0]
            center = aligned.shape[0] // 2
            actual_rotation = aligned[center, center, center] * sqrt(2 * pi) * np.exp(-0.5j * time)
            assert actual_rotation**2 == pytest.approx(rotation**2, abs=1e-12)

    vertices, faces = np.array(payload.vertices), np.array(payload.faces)
    normals, phases = np.array(payload.normals), np.array(payload.phase)
    assert np.isfinite(vertices).all() and np.isfinite(phases).all()
    np.testing.assert_allclose(np.linalg.norm(normals, axis=1), 1, atol=2e-6)

    # Every edge belongs to exactly two triangles traversing it in opposite
    # directions. Then chi = V - E + F = V - F/2 on each closed component.
    edges = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    a, b = edges.T
    adjacency = coo_matrix((np.ones(len(a)), (a, b)), shape=(len(vertices),) * 2).tocsr()
    assert np.all(adjacency.data == 1) and (adjacency != adjacency.T).nnz == 0
    count, labels = connected_components(adjacency, directed=False)
    face_labels = labels[faces[:, 0]]
    chi = np.bincount(labels) - np.bincount(face_labels) // 2
    assert tuple(sorted(chi)) == expected

    def psi_at(points: np.ndarray) -> np.ndarray:
        r = np.linalg.norm(points, axis=1)
        axis = 1 if preset == "2pplus-2pminus" else 2
        return _wavefunction(preset, r, points[:, axis] / r, time)

    triangles = vertices[faces]
    areas = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
    volume_terms = np.einsum("ij,ij->i", triangles[:, 0], areas)
    aligned = np.einsum("ij,ij->i", areas, normals[faces].mean(axis=1)) > 0
    outward = np.abs(psi_at(vertices + 1e-3 * normals)) < np.abs(psi_at(vertices - 1e-3 * normals))
    for component in range(count):
        selected = face_labels == component
        assert volume_terms[selected].sum() > 0  # right-handed, outward winding
        assert aligned[selected].mean() > 0.99
        assert outward[labels == component].all()
    np.testing.assert_allclose(
        np.exp(1j * phases), np.exp(1j * np.angle(psi_at(vertices))), atol=1e-5
    )
    assert payload.density_level == pytest.approx(level, rel=0.015)
    assert payload.integration_rule == "spherical_gauss_legendre_level_cartesian_simpson_integral"
    assert payload.requested_probability_mass == 0.90
    assert payload.captured_probability_mass == pytest.approx(measured_mass, abs=0.001)
    assert payload.grid_resolution == 65
    assert payload.grid_spacing_bohr == pytest.approx(2 * payload.extent_bohr / 64)
    assert payload.finite_grid_density_integral == pytest.approx(
        _cartesian_integral(preset, time, payload.extent_bohr, 65), abs=1e-13, rel=0
    )


def test_zonal_pair_full_grid_work_matches_cold_estimate_and_is_reused_at_later_times(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    state = SuperpositionState(
        (SuperpositionTerm(1, 0, 0, sqrt(0.5)), SuperpositionTerm(2, 1, 0, sqrt(0.5)))
    )
    estimate = builders.estimate_superposition_isosurface_workload(
        state, resolution=49, probability_mass=0.9
    )
    assert estimate.resolutions == (49,)
    calls = []
    original = builders.hydrogenic_wavefunction

    def record(
        n: int, l: int, m: int, r: np.ndarray, *args: object, **kwargs: object
    ) -> np.ndarray:
        shape = np.shape(r)
        if len(shape) == 3 and shape == (shape[0],) * 3:
            calls.append((n, l, m, np.size(r)))
        return original(n, l, m, r, *args, **kwargs)

    for module in (builders, superposition, finite_box):
        monkeypatch.setattr(module, "hydrogenic_wavefunction", record)
    builders._zonal_render_orbitals.cache_clear()
    try:
        build_superposition_isosurface(state, resolution=49, time=0)
        assert calls == [(1, 0, 0, 49**3), (2, 1, 0, 49**3)]
        assert sum(call[-1] for call in calls) == estimate.term_voxel_evaluations
        calls.clear()
        warm = build_superposition_isosurface(state, resolution=49, time=1)
        assert not calls
        builders._zonal_render_orbitals.cache_clear()
        assert build_superposition_isosurface(state, resolution=49, time=1) == warm
    finally:
        builders._zonal_render_orbitals.cache_clear()


def test_nodal_certificate_requires_strict_separation_at_the_scaled_unequal_pair_peak() -> None:
    a, b = sqrt(0.65) * np.exp(0.34j), sqrt(0.35) * np.exp(-0.22j)
    state = SuperpositionState(
        (SuperpositionTerm(2, 1, 0, b), SuperpositionTerm(1, 0, 0, a)), z=3, a_mu=0.75
    )
    rotation = np.exp(-0.5j * np.angle(a**2 + b**2))
    # The first node is on the negative z axis. In s = Z r/a_mu it solves
    # s exp(s/2) = 4 sqrt(2) Re(a')/Re(b') for the rotated coefficients.
    s = 2 * lambertw(2 * sqrt(2) * (rotation * a).real / (rotation * b).real).real
    psi = (
        (state.z / state.a_mu) ** 1.5
        / sqrt(pi)
        * (a * np.exp(-s) - b * s * np.exp(-s / 2) / (4 * sqrt(2)))
    )
    peak = abs(psi) ** 2
    assert separating_phase(state, 0, peak) is None
    assert separating_phase(state, 0, peak * (1 - 1e-6)) is None
    assert separating_phase(state, 0, peak * (1 + 1e-6)) == pytest.approx(rotation)


def test_zero_phase_moment_cannot_certify_a_separating_direction() -> None:
    state = SuperpositionState(
        (SuperpositionTerm(1, 0, 0, sqrt(0.5)), SuperpositionTerm(2, 1, 0, 1j * sqrt(0.5)))
    )
    assert separating_phase(state, 0, 1e-4) is None
