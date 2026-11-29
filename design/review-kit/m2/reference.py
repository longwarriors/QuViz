"""Independent numpy reference for the M2 physics review. It never imports quviz.

Conventions (spec 2026-09-26 §3-§4): hbar = m_e = 1; Dirichlet boxes [a, b] with interior
nodes a + j dx; jumps of a piecewise-constant V sit on nodes and V is the exact cell mean;
eigenvector sign: first entry with |psi| > 1e-9 max|psi| is positive; CN steps H - E_ref
with E_ref = <H>(0); region probabilities use cell-overlap weights; the edge band is 5 % of
the box per side (at least 3 dx); diagnostics are maxima over every step of a frame interval.
"""

import numpy as np
from scipy.linalg import eigh_tridiagonal
from scipy.sparse import diags, identity
from scipy.sparse.linalg import expm_multiply, splu


def interior(a, b, dx):
    cells = round((b - a) / dx)
    assert abs(cells * dx - (b - a)) <= 1e-9 * (b - a), (a, b, dx)
    return a + dx * np.arange(1, cells)


def overlap(x, dx, lo, hi):
    return np.clip(np.minimum(x + dx / 2, hi) - np.maximum(x - dx / 2, lo), 0.0, None) / dx


def cell_average(x, dx, pieces):
    return sum((value * overlap(x, dx, lo, hi) for lo, hi, value in pieces), np.zeros_like(x))


def eigen(x, dx, v, count):
    w, u = eigh_tridiagonal(1 / dx**2 + v, np.full(len(x) - 1, -0.5 / dx**2),
                            select="i", select_range=(0, count - 1), tol=np.finfo(float).tiny)
    u = u.T / np.sqrt(dx)
    for row in u:
        row *= np.sign(row[np.flatnonzero(np.abs(row) > 1e-9 * np.abs(row).max())[0]])
    return w, u


def ladder(a, b, dx, potential, count):
    """E(dx), Richardson E_R = E(dx/2) + (E(dx/2) - E(dx))/3, E(dx) - E_R and the observed order."""
    e = [eigen(x := interior(a, b, h), h, potential(x, h), count)[0] for h in (dx, dx / 2, dx / 4)]
    richardson = e[1] + (e[1] - e[0]) / 3
    return e[0], richardson, e[0] - richardson, np.log2(np.abs((e[0] - e[1]) / (e[1] - e[2])))


def hamiltonian(dx, v):
    off = np.full(len(v) - 1, -0.5 / dx**2)
    return diags([off, 1 / dx**2 + v, off], [-1, 0, 1], format="csc")


def crank_nicolson(x, dx, v, psi0, dt, substeps, frames=120, cut=None, walls=None, shift=True):
    """Crank-Nicolson on H - E_ref (splu of I + i dt (H - E_ref)/2); per-frame series.

    shift=False steps H itself (E_ref = 0): only to show why the lab shifts (spec D8).
    """
    h = hamiltonian(dx, v)
    energy0 = float(np.real(np.vdot(psi0, h @ psi0)) * dx)
    e_ref = energy0 if shift else 0.0
    shifted = h - e_ref * identity(len(x), format="csc")
    lu = splu((identity(len(x), format="csc") + 0.5j * dt * shifted).tocsc())
    rhs = (identity(len(x), format="csc") - 0.5j * dt * shifted).tocsc()
    right = overlap(x, dx, cut, np.inf) if cut is not None else 0 * x
    c = int(np.argmin(np.abs(x - cut))) if cut is not None else 0
    band = 0 * x
    if walls is not None:
        width = max(0.05 * (walls[1] - walls[0]), 3 * dx)
        band = overlap(x, dx, walls[0], walls[0] + width) + overlap(x, dx, walls[1] - width, walls[1])
    psi, flux, scale, peak = psi0.astype(complex), 0.0, 0.0, float(np.max(np.abs(psi0) ** 2))
    keys = ("mean_x", "drift", "norm", "residual", "edge", "p_right", "flux", "psi")
    out = {key: [] for key in keys} | {"e_ref": e_ref}

    def record(drift, norm, residual, edge):
        rho = np.abs(psi) ** 2
        values = (float(np.sum(x * rho) * dx), drift, norm, residual, edge,
                  float(np.sum(right * rho) * dx), flux, psi.copy())
        for key, value in zip(keys, values):
            out[key].append(value)

    record(0.0, abs(float(np.sum(np.abs(psi) ** 2) * dx) - 1), 0.0, float(np.sum(band * np.abs(psi) ** 2) * dx))
    for _ in range(frames):
        drift = norm = residual = edge = 0.0
        for _ in range(substeps):
            new = lu.solve(rhs @ psi)
            half = np.concatenate(([0], 0.5 * (psi + new), [0]))
            current = np.imag(np.conj(half[:-1]) * half[1:]) / dx
            rate = (np.abs(new) ** 2 - np.abs(psi) ** 2) / dt
            residual = max(residual, float(np.max(np.abs(rate + np.diff(current) / dx))))
            scale = max(scale, float(np.max(np.abs(rate))))
            peak = max(peak, float(np.max(np.abs(new) ** 2)))
            flux += dt * 0.5 * (current[c] + current[c + 1])
            psi = new
            drift = max(drift, abs(float(np.real(np.vdot(psi, h @ psi)) * dx) - energy0) / abs(energy0))
            norm = max(norm, abs(float(np.sum(np.abs(psi) ** 2) * dx) - 1))
            edge = max(edge, float(np.sum(band * np.abs(psi) ** 2) * dx))
        record(drift, norm, residual, edge)
    scale = max(scale, peak / (frames * substeps * dt))  # spec D10: S fixed for the whole run
    out["residual"] = [r / scale for r in out["residual"]]
    return out


def time_exact(x, dx, v, psi0, duration, frames=120):
    """The same semi-discrete H - E_ref propagated exactly in time (expm_multiply): CN's Delta t -> 0 limit."""
    h = hamiltonian(dx, v)
    e_ref = float(np.real(np.vdot(psi0, h @ psi0)) * dx)
    shifted = (h - e_ref * identity(len(x), format="csc")).tocsc()
    return expm_multiply(-1j * shifted, psi0.astype(complex), start=0, stop=duration, num=frames + 1, endpoint=True)


def eigen_expansion(x, dx, v, psi0, times):
    """psi(t) from every eigenpair of the same grid H: exact in time, carries only the grid error."""
    w, u = eigen(x, dx, v, len(x))
    c = u @ psi0 * dx
    return [(c * np.exp(-1j * w * t)) @ u for t in times]


def strang(x, dx, v, psi0, dt, substeps, frames=120):
    """Strang V/2-T-V/2 on the half-open periodic grid x; energy with the spectral kinetic term."""
    k = 2 * np.pi * np.fft.fftfreq(len(x), d=dx)
    half, kinetic = np.exp(-0.5j * dt * v), np.exp(-0.5j * dt * k**2)

    def energy(p):
        return float(np.real(np.vdot(p, np.fft.ifft(0.5 * k**2 * np.fft.fft(p)) + v * p)) * dx)

    psi = psi0.astype(complex)
    e0 = energy(psi)
    out = {"psi": [psi.copy()], "wobble": [0.0], "e0": e0}
    for _ in range(frames):
        wobble = 0.0
        for _ in range(substeps):
            psi = half * np.fft.ifft(kinetic * np.fft.fft(half * psi))
            wobble = max(wobble, abs(energy(psi) - e0))
        out["psi"].append(psi.copy())
        out["wobble"].append(wobble)
    return out


def gaussian(x, dx, x0, sigma0, k0):
    psi = np.exp(-((x - x0) ** 2) / (4 * sigma0**2) + 1j * k0 * x)
    return psi / np.sqrt(np.sum(np.abs(psi) ** 2) * dx)


def circular_mean(x, dx, rho, a, b):
    """Centroid on the ring [a, b): the argument of <exp(2 pi i (x - a)/(b - a))>."""
    phase = np.angle(np.sum(rho * np.exp(2j * np.pi * (x - a) / (b - a))) * dx)
    return a + (phase % (2 * np.pi)) * (b - a) / (2 * np.pi)
