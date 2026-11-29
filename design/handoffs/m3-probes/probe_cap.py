"""Polynomial absorbing margins in 1D. Length, energy and time in electron a.u."""

# ruff: noqa: E402 -- disable bytecode before importing numerical modules.
import sys
from itertools import product
from time import perf_counter

sys.dont_write_bytecode = True

import numpy as np
from scipy.fft import fft, fftfreq, ifft
from scipy.sparse import diags
from scipy.sparse.linalg import splu

DX = 0.125
INTERIOR = 40.0


def packet(x, k0):
    psi = np.exp(-(((x + 8) / 4) ** 2) + 1j * k0 * x)  # density standard deviation = 2
    return psi / np.sqrt(DX * np.sum(abs(psi) ** 2))


def absorber(x, width, power, eta):
    return eta * (np.maximum(abs(x) - INTERIOR, 0) / width) ** power


def kinetic_step(size, dt):
    k = 2 * np.pi * fftfreq(size, DX)
    return np.exp(-0.5j * dt * k**2)


def free_reference(k0, time):
    # Same dx and origin, with walls farther than 14 packet widths even at the
    # longest time. One Fourier step is exact for the discrete free Hamiltonian.
    x = np.arange(-1024, 1024, DX)
    psi = ifft(kinetic_step(x.size, time) * fft(packet(x, k0)))
    guard = DX * np.sum(abs(psi[abs(x) > 960]) ** 2)
    assert guard < 1e-24
    return psi[abs(x) < INTERIOR]


def seam_flux(psi, derivative):
    # Positive current crosses the periodic seam from the right edge into the
    # left margin. The derivative row uses the propagator's Fourier modes.
    deriv = np.einsum("ij,j->i", psi, derivative)
    return np.maximum((psi[..., 0].conj() * deriv).imag, 0)


def calibration():
    dt = 0.125
    print(f"Periodic Strang CAP scan; dx={DX}, dt={dt}, interior |x|<40, x0=-8, sigma=2")
    print(
        "Rcap and Rfree are final interior probabilities. Wrap is the time integral"
        " of positive seam current. Timings cover the nine (p,eta) runs in each batch."
    )
    print(" k0   T    L  p  eta       Rcap       Rfree    L2(interior)     wrap       batch_ms")
    for k0 in (0.5, 1.0, 2.0, 4.0):
        time = 112 / k0  # free packet centre ends at +104 for every momentum
        reference = free_reference(k0, time)
        rfree = DX * np.sum(abs(reference) ** 2)
        for width in (10, 20):
            start = perf_counter()
            edge = INTERIOR + width
            x = np.arange(-edge, edge, DX)
            interior = abs(x) < INTERIOR
            scan = list(product((2, 3, 4), (0.5, 2.0, 6.0)))
            W = np.stack([absorber(x, width, p, eta) for p, eta in scan])
            damping = np.exp(-0.5 * dt * W)
            kinetic = kinetic_step(x.size, dt)
            # Row zero of the circulant Fourier differentiation matrix.
            kernel = ifft(2j * np.pi * fftfreq(x.size, DX))
            derivative = kernel[-np.arange(x.size)]
            psi = np.tile(packet(x, k0), (len(scan), 1))
            prior = seam_flux(psi, derivative)
            wrap = np.zeros(len(scan))
            for _ in range(round(time / dt)):
                psi = damping * ifft(kinetic * fft(damping * psi))
                current = seam_flux(psi, derivative)
                wrap += 0.5 * dt * (prior + current)
                prior = current
            elapsed = 1000 * (perf_counter() - start)
            for (power, eta), state, leak in zip(scan, psi[:, interior], wrap, strict=True):
                rcap = DX * np.sum(abs(state) ** 2)
                error = np.sqrt(DX * np.sum(abs(state - reference) ** 2))
                print(
                    f"{k0:3.1f} {time:4.0f} {width:4} {power:2} {eta:4.1f} {rcap:11.3e}"
                    f" {rfree:11.3e} {error:14.3e} {leak:11.3e} {elapsed:12.2f}"
                )


def cn_ledger():
    dt, steps, width = 0.0625, 800, 20
    edge = INTERIOR + width
    x = np.arange(-edge + DX, edge, DX)  # omit the two Dirichlet walls
    W = absorber(x, width, 3, 2.0)
    off = np.full(x.size - 1, -0.5 / DX**2)
    hamiltonian = diags((off, 1 / DX**2 - 1j * W, off), (-1, 0, 1), format="csc")
    identity = diags([np.ones(x.size)], [0], format="csc")
    start = perf_counter()
    lhs = splu(identity + 0.5j * dt * hamiltonian)
    rhs = identity - 0.5j * dt * hamiltonian
    psi = packet(x, 2.0)
    rho = abs(psi) ** 2
    initial = DX * rho.sum()
    current = np.zeros(x.size + 1)  # J at the two Dirichlet wall edges is zero
    absorbed, worst = 0.0, 0.0
    for _ in range(steps):
        new = lhs.solve(rhs @ psi)
        middle = 0.5 * (psi + new)
        current[1:-1] = (middle[:-1].conj() * middle[1:]).imag / DX
        sink = 2 * W * abs(middle) ** 2
        new_rho = abs(new) ** 2
        residual = (new_rho - rho) / dt + np.diff(current) / DX + sink
        worst = max(worst, np.max(abs(residual)))
        absorbed += dt * DX * sink.sum()
        psi, rho = new, new_rho
    final = DX * rho.sum()
    balance = abs(final - initial + absorbed)
    print("\nDirichlet CN; k0=2, L=20, p=3, eta=2, dx=0.125, dt=0.0625, T=50")
    print("     N(0)       N(T)    integrated sink   max local residual   |global balance|     ms")
    print(
        f"{initial:9.6f} {final:10.6f} {absorbed:18.12f} {worst:20.3e}"
        f" {balance:18.3e} {1000 * (perf_counter() - start):7.2f}"
    )
    assert max(worst, balance) < 1e-12


def strang_run(x, W, dt, time):
    damping = np.exp(-0.5 * dt * W)
    kinetic = kinetic_step(x.size, dt)
    psi = packet(x, 2.0)
    rho = abs(psi) ** 2
    initial = DX * rho.sum()
    # Trapezoidal endpoint quadrature of the physical loss 2*W*rho.
    # Measuring exact damping subflows instead would give only roundoff.
    loss = dt * DX * np.sum(W * rho)
    steps = round(time / dt)
    for step in range(1, steps + 1):
        psi = damping * ifft(kinetic * fft(damping * psi))
        rho = abs(psi) ** 2
        loss += (1 if step == steps else 2) * dt * DX * np.sum(W * rho)
    return psi, abs(DX * rho.sum() - initial + loss)


def strang_convergence():
    x = np.arange(-60, 60, DX)
    W = absorber(x, 20, 3, 2.0)
    time = 48
    reference_dt = 1 / 2048
    start = perf_counter()
    reference, _ = strang_run(x, W, reference_dt, time)
    print(
        f"\nPeriodic Strang; same CAP/grid, T={time}, k0=2, L=20, p=3, eta=2. "
        f"Ref dt={reference_dt}, {1000 * (perf_counter() - start):.1f} ms."
    )
    print("     dt     |norm-loss ledger|   order       interior L2   order       ms")
    previous = None
    # Resolve even the largest grid kinetic frequency. A cusp in the periodic
    # extension of W at the seam also drives weak high-frequency components.
    for dt in (1 / 64, 1 / 128, 1 / 256):
        start = perf_counter()
        psi, balance = strang_run(x, W, dt, time)
        error = np.sqrt(
            DX * np.sum(abs(psi[abs(x) < INTERIOR] - reference[abs(x) < INTERIOR]) ** 2)
        )
        metrics = np.array([balance, error])
        orders = np.log2(previous / metrics) if previous is not None else (np.nan, np.nan)
        print(
            f"{dt:9.6f} {balance:20.3e} {orders[0]:7.3f} {error:17.3e}"
            f" {orders[1]:7.3f} {1000 * (perf_counter() - start):8.2f}"
        )
        previous = metrics
    assert all(1.8 < p < 2.2 for p in orders)


if __name__ == "__main__":
    started = perf_counter()
    calibration()
    cn_ledger()
    strang_convergence()
    print(f"Total wall time {perf_counter() - started:.3f} s")
