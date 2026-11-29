"""Reduced radial Hamiltonians in electron atomic units. Run as a script."""

# ruff: noqa: E402 -- load the repository references without writing bytecode there.
import sys
from pathlib import Path
from time import perf_counter

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

import numpy as np
from scipy.linalg import eigh_tridiagonal

from quviz.physics.hydrogenic import hydrogenic_energy_hartree, radial_node_radii

SHELLS = ((1, 0), (2, 0), (3, 0), (4, 0), (2, 1), (3, 1), (3, 2), (4, 3))
SIZES = (200, 400, 800, 1600)


def label(n, ell):
    return f"{n}{'spdf'[ell]}"


def radial_grid(method, size, radius):
    xi = np.arange(size + 2) / (size + 1)
    if method == "A":
        return radius * xi, np.full(size, radius)
    if method == "B1":
        return radius * xi**2, 2 * radius * xi[1:-1]
    if method == "B2":
        r0 = 0.1
        alpha = np.log1p(radius / r0)
        return r0 * np.expm1(alpha * xi), r0 * alpha * np.exp(alpha * xi[1:-1])
    raise ValueError(method)


def solve(method, size, radius, ell, count, *, z=1, model="coulomb", scale=0.0):
    """Return E, r, mass and mass-normalized eigenvectors (columns).

    With J = dr/dxi and U(xi) = u(r), the exact weak equation is
    -(U'/J)'/2 + JV U = E J U. On a face, U'/J is the difference
    in U divided by the difference in r (the exact integrated J).
    Integrating the flux difference gives stiffness K, with Dirichlet
    endpoint values zero. The lumped mass M_j = h J_j is positive on
    the interior even for the quadratic map. Diagonalize M^-1/2 K M^-1/2
    + V. Its Euclidean eigenvector q = sqrt(h J) U = sqrt(h) J w,
    where w = U/sqrt(J) is the Liouville variable. This conservative
    form includes the metric without differentiating singular terms at 0.
    """
    full_r, jac = radial_grid(method, size, radius)
    mass = jac / (size + 1)
    r = full_r[1:-1]
    conductance = 0.5 / np.diff(full_r)
    if model == "coulomb":
        potential = -z / r
    elif model == "cut":
        potential = -z / np.maximum(r, scale)
    elif model == "soft":
        potential = -z / np.hypot(r, scale)
    elif model == "yukawa":
        potential = -z * np.exp(-scale * r) / r
    else:
        raise ValueError(model)
    diagonal = (conductance[:-1] + conductance[1:]) / mass
    diagonal += potential + ell * (ell + 1) / (2 * r**2)
    off = -conductance[1:-1] / np.sqrt(mass[:-1] * mass[1:])
    energies, q = eigh_tridiagonal(
        diagonal,
        off,
        select="i",
        select_range=(0, count - 1),
        lapack_driver="stebz",
        tol=np.finfo(float).tiny,
    )
    return energies, r, mass, q


def richardson(history):
    """Three successive independently solved grids, approximately 2:1 in h."""
    if len(history) < 3:
        return np.nan
    a, b, c = history[-3:]
    if a == b or b == c:
        return np.nan
    return np.log2(abs((a - b) / (b - c)))


def error_order(old, new, size):
    if old is None or new == 0 or old == 0:
        return np.nan
    return np.log(abs(old / new)) / np.log((size + 1) / (size // 2 + 1))


def coulomb_tables():
    print("A=uniform, B1=quadratic, B2=exponential(r0=0.1); Rmax=60 bohr")
    print(
        "Signed errors vs infinite-space hydrogen; pE,pr,pr2,pc use analytic errors; "
        "p3 uses three grid energies. ms is the solve for the entire ell block."
    )
    print("nan indicates that an order or an s-state cusp is inapplicable.")
    print(
        "map Z    N st       E(Ha)        dE      pE    p3 nodes/ref"
        "      <r>       dr    pr      <r^2>      dr2   pr2     cusp    pc     ms"
    )
    scores = {}
    norm_defect = 0.0
    physical_norm_errors = np.zeros(len(SIZES))
    for method in ("A", "B1", "B2"):
        for z in (1, 2):
            past, previous = {}, {}
            score = []
            for level, size in enumerate(SIZES):
                for ell in range(4):
                    ns = [n for n, l in SHELLS if l == ell]
                    start = perf_counter()
                    energies, r, mass, vectors = solve(method, size, 60, ell, max(ns) - ell, z=z)
                    elapsed = 1000 * (perf_counter() - start)
                    for n in ns:
                        i = n - ell - 1
                        energy, q = energies[i], vectors[:, i]
                        u = q / np.sqrt(mass)
                        jac = mass * (size + 1)
                        w = u / np.sqrt(jac)
                        norm_defect = max(
                            norm_defect,
                            abs(np.sum(mass * u**2) - 1),
                            abs(np.sum(w**2 * jac**2) / (size + 1) - 1),
                        )
                        # Independent quadrature on physical r, with both zero endpoints.
                        physical_norm = np.trapezoid(np.r_[0, u**2, 0], np.r_[0, r, 60])
                        physical_norm_errors[level] = max(
                            physical_norm_errors[level], abs(physical_norm - 1)
                        )
                        # Ignore exponentially small roundoff tails in node detection.
                        resolved = u[np.abs(u) > 1e-10 * np.max(np.abs(u))]
                        nodes = np.count_nonzero(np.diff(np.signbit(resolved)))
                        target_nodes = len(radial_node_radii(n, ell, z=z))
                        assert nodes == target_nodes
                        e_ref = hydrogenic_energy_hartree(n, z=z)
                        l2 = ell * (ell + 1)
                        r_ref = (3 * n * n - l2) / (2 * z)
                        r2_ref = n * n * (5 * n * n + 1 - 3 * l2) / (2 * z * z)
                        mean, square = q**2 @ r, q**2 @ r**2
                        cusp = np.nan
                        if ell == 0:
                            # One-sided quadratic extrapolation of R=u/r, in scaled r.
                            a, b, _ = np.polynomial.polynomial.polyfit(
                                r[:3] / r[2], u[:3] / r[:3], 2
                            )
                            cusp = b / (r[2] * a)
                        errors = (energy - e_ref, mean - r_ref, square - r2_ref, cusp + z)
                        key = (n, ell)
                        old = previous.get(key, (None,) * 4)
                        pe, pr, pr2, pc = [
                            error_order(o, e, size) for o, e in zip(old, errors, strict=True)
                        ]
                        previous[key] = errors
                        history = past.setdefault(key, [])
                        history.append(energy)
                        print(
                            f"{method:>3} {z} {size:4} {label(n, ell)} {energy:12.8f} "
                            f"{errors[0]:+9.2e} {pe:5.2f} {richardson(history):5.2f} "
                            f" {nodes}/{target_nodes} {mean:9.5f} {errors[1]:+9.2e} {pr:5.2f}"
                            f" {square:10.5f} {errors[2]:+9.2e} {pr2:5.2f} "
                            f"{cusp:8.4f} {pc:5.2f} {elapsed:6.2f}"
                        )
                        if size == SIZES[-1] and n <= 3:
                            score.append((errors[0] / e_ref) ** 2)
            if z == 1 and method != "A":
                scores[method] = np.sqrt(np.mean(score))
    assert norm_defect < 1e-12
    best = min(scores, key=scores.get)
    print(
        f"Max Jacobian-weighted U/w norm defect {norm_defect:.2e}. Independent trapezoidal"
        " norm defects on physical r (max across states/maps/Z, in refinement order):",
        " ".join(f"{error:.2e}" for error in physical_norm_errors),
    )
    print(
        "Z=1, n<=3 finest-grid RMS relative energy errors:",
        ", ".join(f"{name} {score:.3e}" for name, score in scores.items()),
        f"; selected {best}.",
    )
    return best


def controls(method):
    print("\nPotential bias vs bare Z=1 (Ha); fixed potential scale throughout refinement")
    print("model  scale    N          dE1s          dE2s          dE2p          dE3d     ms")
    for model, scales in (("cut", (0.05, 0.1, 0.25, 0.5)), ("soft", (0.05, 0.1, 0.25))):
        for scale in scales:
            for size in SIZES:
                start = perf_counter()
                biases = []
                for ell, ns in ((0, (1, 2)), (1, (2,)), (2, (3,))):
                    e, *_ = solve(method, size, 60, ell, max(ns) - ell, model=model, scale=scale)
                    biases.extend(e[n - ell - 1] - hydrogenic_energy_hartree(n) for n in ns)
                print(
                    f"{model:5} {scale:5.2f} {size:4} "
                    + " ".join(f"{b:+13.6e}" for b in biases)
                    + f" {1000 * (perf_counter() - start):6.2f}"
                )


def yukawa(method):
    print("\nYukawa Z=1; p3 from three grids at FIXED R. Energies and gaps in Ha.")
    print(
        "  mu   R    N       E2s       E2p       E3s       E3p       E3d"
        "     2p-2s     3p-3s     3d-3p      p3 in the same state order       ms"
    )
    for mu in (0.05, 0.1):
        limits = []
        for radius in (60, 120):
            histories = [[] for _ in range(5)]
            for size in SIZES:
                start = perf_counter()
                blocks = [
                    solve(method, size, radius, ell, 3 - ell, model="yukawa", scale=mu)[0]
                    for ell in range(3)
                ]
                es = (blocks[0][1], blocks[1][0], blocks[0][2], blocks[1][1], blocks[2][0])
                for h, e in zip(histories, es, strict=True):
                    h.append(e)
                gaps = (es[1] - es[0], es[3] - es[2], es[4] - es[3])
                assert min(gaps) > 0
                print(
                    f"{mu:4.2f} {radius:3} {size:4} "
                    + " ".join(f"{e:9.6f}" for e in es)
                    + " "
                    + " ".join(f"{g:9.6f}" for g in gaps)
                    + "  "
                    + " ".join(f"{richardson(h):5.2f}" for h in histories)
                    + f"  {1000 * (perf_counter() - start):7.2f}"
                )
            # Eliminate the leading h^2 grid error before comparing the two walls.
            factor = ((SIZES[-1] + 1) / (SIZES[-2] + 1)) ** 2 - 1
            limits.append(np.array([h[-1] + (h[-1] - h[-2]) / factor for h in histories]))
        print(
            "  Box shift E_ext(120)-E_ext(60):",
            " ".join(f"{x:+.3e}" for x in limits[1] - limits[0]),
        )
        print("  Positive levels above the E=0 continuum threshold are box states.")


if __name__ == "__main__":
    started = perf_counter()
    method = coulomb_tables()
    controls(method)
    yukawa(method)
    print(f"Total wall time {perf_counter() - started:.3f} s")
