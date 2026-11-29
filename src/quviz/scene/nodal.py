"""Certify phase-separated density lobes of a compact hydrogenic superposition."""

from __future__ import annotations

from cmath import exp, phase
from math import log, pi, sqrt
from sys import float_info

from quviz.conventions import BasisKind
from quviz.physics.hydrogenic import radial_wavefunction
from quviz.physics.superposition import SuperpositionState


def separating_phase(state: SuperpositionState, time: float, level: float) -> complex | None:
    r"""Return a rotation only if the entire real nodal surface is below the level.

    For a 1s function A and a real, radially nodeless harmonic B, write the
    rotated wavefunction as a A + b B. On Re(psi) = 0 its imaginary amplitude
    is exactly |Im(a conj(b))| A / |Re(b)|. A decreases exponentially. Thus
    a dangerous node could occur only up to the radius where that amplitude
    falls to sqrt(level). Conversely, the largest cancelling |B|/A increases
    as r^l exp((1-1/n)r) in Coulomb units. Bounding it at that one radius
    therefore covers every angle and radius, including gaps between voxels.
    """
    if len(state.terms) != 2:
        return None
    (ground, ground_energy), (orbital, energy) = sorted(
        zip(state.terms, state.energies, strict=True), key=lambda pair: pair[0].n
    )
    if (
        ground.n != 1
        or orbital.n != orbital.l + 1
        or (orbital.m != 0 and state.basis is BasisKind.COMPLEX)
    ):
        return None

    a = ground.coefficient * exp(-1j * ground_energy * time)
    b = orbital.coefficient * exp(-1j * energy * time)
    # Orthonormal real orbitals give integral(psi^2 dV) = a^2 + b^2.
    moment = a * a + b * b
    tolerance = 64.0 * float_info.epsilon
    if abs(moment) <= tolerance:
        return None
    rotation = exp(-0.5j * phase(moment))
    a *= rotation
    b *= rotation
    if abs(b.real) <= tolerance * abs(b) or abs(a.real) <= tolerance * abs(a):
        return None
    determinant = abs((a * b.conjugate()).imag) + tolerance * abs(a) * abs(b)
    if determinant == 0.0:
        return None
    # A(0) = (Z/a_mu)^(3/2) / sqrt(pi). Use logs to avoid overflowing
    # products of normalization, coefficients and inverse density threshold.
    critical_radius = (
        log(determinant)
        - log(abs(b.real))
        + 1.5 * (log(state.z) - log(state.a_mu))
        - 0.5 * (log(pi) + log(level))
    )
    critical_radius += tolerance * max(1.0, abs(critical_radius))
    if critical_radius <= 0.0:
        return rotation

    # The addition theorem bounds any real harmonic by sqrt((2l+1)/(4pi)).
    # For P2 the negative extremum is only -1/2; it controls cancellation
    # when the radial terms have the same sign. Both wavefunctions below
    # share the same Coulomb normalization, which cancels in their ratio.
    angular_bound = sqrt(2 * orbital.l + 1)
    if orbital.l == 2 and orbital.m == 0 and (a.real > 0) == (b.real > 0):
        angular_bound *= 0.5
    ground_amplitude = abs(a.real) * float(radial_wavefunction(1, 0, critical_radius))
    opposing_bound = (
        abs(b.real)
        * angular_bound
        * float(radial_wavefunction(orbital.n, orbital.l, critical_radius))
    )
    return rotation if ground_amplitude > (1.0 + tolerance) * opposing_bound else None
