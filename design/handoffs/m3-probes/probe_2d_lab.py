"""2D wave mechanics and measured static export sizes, in electron atomic units."""

# ruff: noqa: E402 -- configure BLAS and bytecode before importing numerical modules.
import gzip
import os
import sys
from time import perf_counter

os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"
sys.dont_write_bytecode = True

import numpy as np
from scipy.fft import fft, fft2, fftfreq, ifft, ifft2
from scipy.linalg import solve_banded
from scipy.signal import find_peaks
from scipy.sparse import diags, eye, kron
from scipy.sparse.linalg import eigsh


def gaussian(x, centre, sigma, momentum):
    return np.exp(-(((x - centre) / (2 * sigma)) ** 2) + 1j * momentum * x)


def normalized(psi, dx):
    return psi / np.sqrt(dx**2 * np.sum(abs(psi) ** 2))


def free_energy(psi, dx, k, method):
    if method == "FFT":
        p2 = k**2
        return 0.5 * dx**2 * np.sum((p2[:, None] + p2[None, :]) * abs(fft2(psi)) ** 2) / psi.size
    # Quadratic form of the Dirichlet FD kinetic energy, including wall edges.
    padded = np.pad(psi, 1)
    return 0.5 * sum(np.sum(abs(np.diff(padded, axis=i)) ** 2) for i in (0, 1))


def pr_step(psi, band, c):
    """Peaceman-Rachford: (I+i dt Hx/2) u*=(I-i dt Hy/2) u, then x <-> y."""
    rhs = (1 - 2 * c) * psi
    rhs[:, 1:] += c * psi[:, :-1]
    rhs[:, :-1] += c * psi[:, 1:]
    middle = solve_banded((1, 1), band, rhs, check_finite=False, overwrite_b=True)
    rhs = (1 - 2 * c) * middle
    rhs[1:, :] += c * middle[:-1, :]
    rhs[:-1, :] += c * middle[1:, :]
    return solve_banded((1, 1), band, rhs.T, check_finite=False, overwrite_b=True).T


def continuity(old, new, k, dt):
    # Common continuum diagnostic for both solvers. The packet is negligible
    # at the boundaries. Use spectral spatial derivatives and midpoint current.
    mid = 0.5 * (new + old)
    residual = (abs(new) ** 2 - abs(old) ** 2) / dt
    for axis, freq in ((0, k[:, None]), (1, k[None, :])):
        gradient = ifft(1j * freq * fft(mid, axis=axis), axis=axis)
        current = (mid.conj() * gradient).imag
        residual += ifft(1j * freq * fft(current, axis=axis), axis=axis).real
    return np.max(abs(residual))


def free_packets():
    dt, steps = 0.04, 100
    time = dt * steps
    centres = np.array([-3.0, -2.0])
    widths = np.array([1.6, 2.0])
    momenta = np.array([1.6, 0.8])
    final_mean = centres + momenta * time
    final_sigma = np.sqrt(widths**2 + (time / (2 * widths)) ** 2)
    print(f"Free packet, T={time}, dt={dt}, exact means {final_mean}, widths {final_sigma}")
    print(
        "Signed moment errors; drift uses each solver's kinetic operator. Continuity is"
        " max over all cells and steps (density difference and spectral div of midpoint j)."
    )
    print(
        "method    N      d<x>      d<y>    dSigmaX    dSigmaY      |N-1|"
        "       |dE|    continuity    step_s   total_s"
    )
    for size in (128, 256):
        dx = 48 / size
        # Periodic interval [-24,24); PR uses zero ghosts one spacing outside the mesh.
        x = (np.arange(size) - size // 2) * dx
        k = 2 * np.pi * fftfreq(size, dx)
        gx, gy = [gaussian(x, a, s, p) for a, s, p in zip(centres, widths, momenta, strict=True)]
        initial = normalized(gx[:, None] * gy[None, :], dx)
        kinetic = np.exp(-0.5j * dt * (k[:, None] ** 2 + k[None, :] ** 2))
        c = 0.25j * dt / dx**2
        band = np.full((3, size), -c)
        band[1] = 1 + 2 * c
        band[0, 0] = band[2, -1] = 0
        for method in ("FFT", "PR-ADI"):
            start = perf_counter()
            psi = initial
            e0 = free_energy(psi, dx, k, method)
            worst, evolution = 0.0, 0.0
            for _ in range(steps):
                tick = perf_counter()
                new = ifft2(kinetic * fft2(psi)) if method == "FFT" else pr_step(psi, band, c)
                evolution += perf_counter() - tick
                worst = max(worst, continuity(psi, new, k, dt))
                psi = new
            rho = abs(psi) ** 2 * dx**2
            norm = rho.sum()
            marginals = np.array([rho.sum(axis=1), rho.sum(axis=0)]) / norm
            means = marginals @ x
            sigmas = np.sqrt(np.sum(marginals * (x - means[:, None]) ** 2, axis=1))
            errors = [*(means - final_mean), *(sigmas - final_sigma)]
            drift = abs(free_energy(psi, dx, k, method) - e0)
            print(
                f"{method:6} {size:4} "
                + " ".join(f"{e:+10.3e}" for e in errors)
                + f" {abs(norm - 1):10.3e} {drift:10.3e} {worst:13.3e}"
                f" {evolution:9.3f} {perf_counter() - start:9.3f}"
            )


SLIT_DT = 0.08
SLIT_STEPS = 400
K0 = 2.5
BARRIER_X, SCREEN_X = -4.0, 16.0
SPACING, WIDTH = 6.0, 2.0


def window(axis, centre, width, edge):
    offset = axis - centre
    return 0.5 * (np.tanh((offset + width / 2) / edge) - np.tanh((offset - width / 2) / edge))


def slit_setup(size, slits):
    dx = 64 / size
    x = (np.arange(size) - size // 2) * dx
    psi = normalized(gaussian(x, -16, 2.25, K0)[:, None] * gaussian(x, 0, 5.5, 0), dx)
    margin = 4 * (np.maximum(abs(x) - 24, 0) / 8) ** 3
    W = margin[:, None] + margin[None, :]
    wall = 16 * window(x, BARRIER_X, 1.5, 0.25)
    blocked = np.ones(size)
    if slits == "free":
        wall[:] = 0
    else:
        for slit, centre in (("A", -SPACING / 2), ("B", SPACING / 2)):
            if slit in slits:
                blocked -= window(x, centre, WIDTH, 0.25)
    potential = wall[:, None] * blocked[None, :]
    kick = np.exp(-0.5 * SLIT_DT * (W + 1j * potential))
    k = 2 * np.pi * fftfreq(size, dx)
    drift = np.exp(-0.5j * SLIT_DT * (k[:, None] ** 2 + k[None, :] ** 2))
    return x, dx, W, kick, drift, psi


def split_step(psi, kick, drift):
    psi *= kick
    modes = fft2(psi, overwrite_x=True)
    modes *= drift
    psi = ifft2(modes, overwrite_x=True)
    psi *= kick
    return psi


def derivative_rows(size, dx, indices):
    """Rows of the periodic Fourier derivative, evaluated only at detectors."""
    kernel = ifft(1j * 2 * np.pi * fftfreq(size, dx))
    return kernel[(indices[:, None] - np.arange(size)) % size]


def slit_run(size, slits):
    start = perf_counter()
    x, dx, W, kick, drift, psi = slit_setup(size, slits)
    # x=-12 measures the incident/reflected pulse; x=22 monitors backflow just
    # inside the right CAP. Use the same unscaled incident packet in all runs.
    indices = np.array([np.argmin(abs(x - plane)) for plane in (SCREEN_X, -12, 22)])
    derivative = derivative_rows(size, dx, indices)
    phi = np.zeros(size)
    forward = np.zeros(2)
    backward = np.zeros(2)
    # A half kick changes density by exp(-dt W). In terms of density BEFORE
    # the first kick and AFTER the second kick, the positive loss weights are
    # 1-exp(-dt W) and exp(dt W)-1. Interior time endpoints contribute both.
    first = -np.expm1(-SLIT_DT * W)
    last = np.expm1(SLIT_DT * W)
    both = first + last
    rho = abs(psi) ** 2
    norm0 = dx**2 * rho.sum()
    absorbed = np.sum(first * rho)
    for step in range(SLIT_STEPS + 1):
        if step:
            psi = split_step(psi, kick, drift)
            rho = abs(psi) ** 2
            weight = last if step == SLIT_STEPS else both
            absorbed += np.einsum("ij,ij->", weight, rho)
        weight_t = SLIT_DT * (0.5 if step in (0, SLIT_STEPS) else 1.0)
        j = (psi[indices].conj() * (derivative @ psi)).imag
        phi += weight_t * j[0]  # signed time-integrated flux density per unit y
        forward += weight_t * dx * np.maximum(j[1:], 0).sum(axis=1)
        backward += weight_t * dx * np.maximum(-j[1:], 0).sum(axis=1)
    final = dx**2 * rho.sum()
    balance = abs(final - norm0 + dx**2 * absorbed)
    assert balance < 1e-10
    print(
        f"{size:3} {slits:4} {perf_counter() - start:8.3f} {final:11.4e} {dx**2 * absorbed:11.7f}"
        f" {balance:12.3e} {dx * phi.sum():11.6f} {backward[0] / forward[0]:12.3e}"
        f" {backward[1] / forward[1]:12.3e}"
    )
    return x, phi


def fringe_metrics(y, both, classical):
    # First resolved side maximum on each side of the central peak. Quadratic
    # interpolation avoids rounding the measured spacing to a whole cell.
    peaks = find_peaks(both, prominence=0.01 * both.max())[0]
    centre = peaks[np.argmin(abs(y[peaks]))]
    left, right = peaks[peaks < centre][-1], peaks[peaks > centre][0]

    def position(i):
        a, b, c = both[i - 1 : i + 2]
        return y[i] + 0.5 * (y[1] - y[0]) * (a - c) / (a - 2 * b + c)

    spacing = 0.5 * (position(right) - position(left))
    dark = 0.5 * (both[left:centre].min() + both[centre:right].min())
    bright = both[centre]
    visibility = (bright - dark) / (bright + dark)
    discrepancy = np.sum(abs(both - classical)) / np.sum(classical)
    return spacing, visibility, discrepancy


def double_slit():
    estimate = (2 * np.pi / K0) * (SCREEN_X - BARRIER_X) / SPACING
    print(
        f"\nDouble slit: box [-32,32)^2, k0={K0}, x0=-16, sigma=(2.25,5.5), "
        f"d={SPACING}, w={WIDTH}, barrier x={BARRIER_X}, screen x={SCREEN_X}."
    )
    print(
        "400 steps dt=0.08; backward/forward crossing ratios at the incident plane (-12)"
        " and before the outgoing CAP (+22). 'free' removes the barrier for a control."
    )
    print(
        "  N slit  seconds        N(T)    absorbed    |balance|    int(Phi)   back(-12)"
        "     back(+22)"
    )
    results = []
    for size in (128, 192, 256, 384):
        y, both = slit_run(size, "AB")
        _, a = slit_run(size, "A")
        _, b = slit_run(size, "B")
        slit_run(size, "free")
        results.append((size, *fringe_metrics(y, both, a + b)))
    print(
        "\nFlux fringe spacing vs Fraunhofer, central peak / first minima visibility,"
        " L1 difference from A+B divided by integral(A+B)"
    )
    print("  N      spacing    Fraunhofer    visibility     relative_L1")
    for size, spacing, visibility, discrepancy in results:
        print(f"{size:3} {spacing:12.4f} {estimate:13.4f} {visibility:13.4f} {discrepancy:15.4f}")
    print("\nFinest-grid signed flux samples (per bohr)")
    print("    y         AB           A           B          A+B")
    for i in np.flatnonzero((abs(y) <= 16) & (np.arange(len(y)) % 12 == 0)):
        print(f"{y[i]:5.1f} {both[i]:11.4e} {a[i]:11.4e} {b[i]:11.4e} {a[i] + b[i]:11.4e}")


def oscillator():
    print("\n2D Dirichlet oscillator, omega=1, walls at +/-7, shift-invert eigsh sigma=1.8")
    print(
        "  N      dx       E0-1   p0       E1-2    p1      split       m-       m+"
        "     Py in Px=(-,+)     ms"
    )
    old_errors, old_dx = None, None
    for size in (49, 79, 99, 129):
        start = perf_counter()
        dx = 14 / (size + 1)
        x = (np.arange(size) - (size - 1) / 2) * dx
        off = np.full(size - 1, -0.5 / dx**2)
        one = diags((off, 1 / dx**2 + 0.5 * x**2, off), (-1, 0, 1))
        H = kron(one, eye(size), format="csc") + kron(eye(size), one, format="csc")
        v0 = np.random.default_rng(2026).standard_normal(size**2)
        energies, vecs = eigsh(H, k=3, sigma=1.8, which="LM", v0=v0, tol=1e-12)
        basis = vecs[:, 1:3]
        states = basis.reshape(size, size, 2)
        padded = np.pad(states, ((1, 1), (1, 1), (0, 0)))
        d_x = (padded[2:, 1:-1] - padded[:-2, 1:-1]) / (2 * dx)
        d_y = (padded[1:-1, 2:] - padded[1:-1, :-2]) / (2 * dx)
        lz_states = -1j * (x[:, None, None] * d_y - x[None, :, None] * d_x)
        lz = basis.T @ lz_states.reshape(-1, 2)
        assert np.allclose(lz, lz.conj().T)
        m, _ = np.linalg.eigh(lz)
        # Resolve the real Cartesian parity basis in the very same doublet.
        px, cartesian = np.linalg.eigh(basis.T @ states[::-1].reshape(-1, 2))
        py = np.diag(cartesian.T @ (basis.T @ states[:, ::-1].reshape(-1, 2)) @ cartesian)
        assert np.allclose(px, [-1, 1]) and np.allclose(py, -px)
        assert np.allclose(np.diag(cartesian.T @ lz @ cartesian), 0)
        errors = energies[:2] - [1, 2]
        orders = (
            (np.nan, np.nan)
            if old_errors is None
            else np.log(abs(old_errors / errors)) / np.log(old_dx / dx)
        )
        print(
            f"{size:3} {dx:7.4f} {errors[0]:+10.3e} {orders[0]:4.2f} {errors[1]:+10.3e}"
            f" {orders[1]:5.2f} {energies[2] - energies[1]:10.2e} {m[0]:9.5f} {m[1]:8.5f}"
            f"     {py[0]:+.0f},{py[1]:+.0f}      {1000 * (perf_counter() - start):7.2f}"
        )
        old_errors, old_dx = errors, dx


def payloads():
    print(
        "\n61 double-slit frames (every 6 steps, t=0..28.8); little-endian frame-major bytes,"
        " gzip level 6, decimal MB. c64 is two float32 components."
    )
    print(
        "Packed frame: float32 density scale, uint16 density, uint8 phase on [-pi,pi],"
        " then two float32 current components on 16x16 sites."
    )
    print(
        "  N format          raw_MB gzip_MB    raw x10/x20/x30 MB       gzip x10/x20/x30 MB    ms*"
    )
    for size in (128, 160):
        start = perf_counter()
        _, dx, _, kick, drift, psi = slit_setup(size, "AB")
        buffers = {key: bytearray() for key in ("complex64", "rho+phase32", "packed")}
        sample = np.arange(0, size, size // 16)
        derivative = derivative_rows(size, dx, sample)
        for frame in range(61):
            if frame:
                for _ in range(6):
                    psi = split_step(psi, kick, drift)
            rho = (abs(psi) ** 2).astype("<f4")
            phase = np.angle(psi).astype("<f4")
            buffers["complex64"].extend(psi.astype("<c8").tobytes())
            buffers["rho+phase32"].extend(rho.tobytes())
            buffers["rho+phase32"].extend(phase.tobytes())
            sampled_conj = psi[np.ix_(sample, sample)].conj()
            jx = (sampled_conj * (derivative @ psi[:, sample])).imag
            jy = (sampled_conj * (derivative @ psi[sample].T).T).imag
            vectors = np.stack((jx, jy), axis=-1).astype("<f4")
            scale = rho.max()
            packed = buffers["packed"]
            packed.extend(np.array(scale, dtype="<f4").tobytes())
            packed.extend(np.rint(65535 * (rho / scale)).astype("<u2").tobytes())
            packed.extend(np.rint(255 * (phase + np.pi) / (2 * np.pi)).astype("u1").tobytes())
            packed.extend(vectors.tobytes())
        capture_ms = 1000 * (perf_counter() - start)
        for name, data in buffers.items():
            start = perf_counter()
            raw = len(data) / 1e6
            zipped = len(gzip.compress(data, compresslevel=6, mtime=0)) / 1e6
            totals = [mb * count for mb in (raw, zipped) for count in (10, 20, 30)]
            print(
                f"{size:3} {name:12} {raw:8.3f} {zipped:7.3f}  "
                + " ".join(f"{v:7.1f}" for v in totals)
                + f"  {capture_ms + 1000 * (perf_counter() - start):8.1f}"
            )
    print("* Shared evolution/encoding time plus compression of that format.")


if __name__ == "__main__":
    started = perf_counter()
    free_packets()
    double_slit()
    oscillator()
    payloads()
    print(f"Total wall time {perf_counter() - started:.3f} s")
