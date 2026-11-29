"""Cartesian 3D cost and accuracy in electron atomic units."""

# ruff: noqa: E402 -- configure BLAS and bytecode before importing numerical modules.
import os
import sys
from time import perf_counter

# Keep BLAS reductions in ARPACK reproducible and avoid thread oversubscription.
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"
sys.dont_write_bytecode = True

import numpy as np
from probe_radial_coulomb import hydrogenic_energy_hartree, solve
from scipy.fft import fftfreq, fftn, ifftn
from scipy.sparse import diags, eye, kron
from scipy.sparse.linalg import eigsh


def peak_rss_mib():
    """Whole-process high-water mark including interpreter, libraries and FFT scratch."""
    if sys.platform == "win32":
        import ctypes as ct
        from ctypes.wintypes import BOOL, DWORD, HANDLE

        class Counters(ct.Structure):
            _fields_ = [("cb", DWORD), ("PageFaultCount", DWORD)] + [
                (name, ct.c_size_t)
                for name in (
                    "PeakWorkingSetSize",
                    "WorkingSetSize",
                    "QuotaPeakPagedPoolUsage",
                    "QuotaPagedPoolUsage",
                    "QuotaPeakNonPagedPoolUsage",
                    "QuotaNonPagedPoolUsage",
                    "PagefileUsage",
                    "PeakPagefileUsage",
                )
            ]

        memory = Counters()
        memory.cb = ct.sizeof(memory)
        get_process = ct.windll.kernel32.GetCurrentProcess
        get_process.restype = HANDLE
        get_memory = ct.windll.psapi.GetProcessMemoryInfo
        get_memory.argtypes = (HANDLE, ct.POINTER(Counters), DWORD)
        get_memory.restype = BOOL
        if not get_memory(get_process(), ct.byref(memory), memory.cb):
            raise ct.WinError()
        return memory.PeakWorkingSetSize / 2**20
    import resource

    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return peak / (2**20 if sys.platform == "darwin" else 1024)


def tensor_sum(one_dim):
    return one_dim[:, None, None] + one_dim[None, :, None] + one_dim[None, None, :]


def observables(state, dx, potential, kinetic):
    rho = abs(state) ** 2
    energy = (potential * rho).sum() + (kinetic * abs(fftn(state)) ** 2).sum() / state.size
    return dx**3 * rho.sum(), dx**3 * energy


def fft_benchmark():
    print(
        "Periodic oscillator, omega=1, displaced ground-state Gaussian, box [-8,8)^3,"
        " 100 Strang steps dt=0.02"
    )
    print(
        " N    evolve_s    ms/step   |N(T)-N(0)|     |E(T)-E(0)|    E(0)-exact"
        "    live_MiB   peak_RSS_MiB"
    )
    for size in (32, 48, 64, 96):
        dx, dt = 16 / size, 0.02
        x = np.arange(size) * dx - 8
        potential = tensor_sum(0.5 * x**2)
        kinetic = tensor_sum(0.5 * (2 * np.pi * fftfreq(size, dx)) ** 2)
        kick = np.exp(-0.5j * dt * potential)
        drift = np.exp(-1j * dt * kinetic)
        # Displacement 1 and mean momentum 0.75 along x; y,z stay centred.
        gx = np.exp(-0.5 * (x - 1) ** 2 + 0.75j * x)
        gy = np.exp(-0.5 * x**2)
        psi = gx[:, None, None] * gy[None, :, None] * gy[None, None, :]
        psi /= np.sqrt(dx**3 * np.sum(abs(psi) ** 2))

        initial, e0 = observables(psi, dx, potential, kinetic)
        start = perf_counter()
        for _ in range(100):
            psi *= kick
            modes = fftn(psi, overwrite_x=True)
            modes *= drift
            psi = ifftn(modes, overwrite_x=True)
            psi *= kick
        elapsed = perf_counter() - start
        final, e1 = observables(psi, dx, potential, kinetic)
        # The two transforms operate in-place on the contiguous complex array.
        arrays = [psi, potential, kinetic, kick, drift, x, gx, gy]
        if not np.shares_memory(modes, psi):
            arrays.append(modes)
        live = sum(a.nbytes for a in arrays) / 2**20
        exact = 1.5 + (1 + 0.75**2) / 2
        print(
            f"{size:3} {elapsed:11.3f} {10 * elapsed:10.2f} {abs(final - initial):14.3e} "
            f"{abs(e1 - e0):15.3e} {e0 - exact:+14.3e} {live:11.2f} {peak_rss_mib():14.2f}"
        )


def laplacian_3d(size, dx, parity=None):
    """Seven-point kinetic energy; optional exact reflection reduction to an octant."""
    identity = eye(size, format="csr")
    off = np.full(size - 1, -0.5 / dx**2)
    kinetic = []
    for sign in (0, 0, 0) if parity is None else parity:
        diagonal = np.full(size, 1 / dx**2)
        # Across the central plane the ghost value equals sign*u(first cell).
        diagonal[0] -= sign * 0.5 / dx**2
        kinetic.append(diags((off, diagonal, off), (-1, 0, 1), format="csr"))
    plane = kron(kinetic[1], identity, format="csr") + kron(identity, kinetic[2], format="csr")
    return kron(kinetic[0], eye(size**2), format="csr") + kron(identity, plane, format="csr")


def lowest(matrix, count, ncv):
    v0 = np.random.default_rng(314159).standard_normal(matrix.shape[0])
    values = eigsh(
        matrix, k=count, which="SA", ncv=ncv, v0=v0, tol=2e-11, return_eigenvectors=False
    )
    return np.sort(values)


def oscillator_states():
    print("\nFull 3D Dirichlet oscillator, walls at +/-7; assembly + eigsh, ten lowest states")
    print(
        " N    dx      seconds   E0-1.5     triplet errors vs 2.5"
        "                six errors vs 3.5 (Ha)"
    )
    target = np.repeat([1.5, 2.5, 3.5], [1, 3, 6])
    for size in (24, 32, 48):
        start = perf_counter()
        dx = 14 / (size + 1)
        x = (np.arange(size) - (size - 1) / 2) * dx
        hamiltonian = laplacian_3d(size, dx)
        hamiltonian.setdiag(hamiltonian.diagonal() + tensor_sum(0.5 * x**2).ravel())
        energies = lowest(hamiltonian, 10, 56)
        errors = energies - target
        assert max(abs(errors)) < 0.25
        print(
            f"{size:3} {dx:7.4f} {perf_counter() - start:9.3f}  "
            + " ".join(f"{err:+9.5f}" for err in errors)
        )


def hydrogen():
    print("\nHydrogen Z=1. Bare -1/r, even N with half-shifted centres, Dirichlet at +/-16.")
    print(
        "Exact octant parity sectors of the full N^3 stencil: (+++) gives 1s and 2s,"
        " (-++) gives 2px (2py and 2pz are symmetry copies)."
    )
    print(
        "method             N      dx      seconds        E1s       dE1s"
        "         E2s       dE2s         E2p       dE2p"
    )
    target = np.array([hydrogenic_energy_hartree(n) for n in (1, 2, 2)])

    def row(name, size, dx, elapsed, energies):
        print(
            f"{name:<16} {size:4} {dx:8.4f} {elapsed:10.4f}  "
            + "  ".join(
                f"{e:10.7f} {e - ref:+10.3e}" for e, ref in zip(energies, target, strict=True)
            )
        )

    for size in (32, 48, 64):
        start = perf_counter()
        dx = 32 / (size + 1)
        positive = (np.arange(size // 2) + 0.5) * dx
        potential = -1 / np.sqrt(tensor_sum(positive**2))
        energies = []
        for parity, count in (((1, 1, 1), 2), ((-1, 1, 1), 1)):
            matrix = laplacian_3d(size // 2, dx, parity)
            matrix.setdiag(matrix.diagonal() + potential.ravel())
            energies.extend(lowest(matrix, count, 24))
        row("Cartesian", size, dx, perf_counter() - start, energies)
    for size in (200, 1600):
        start = perf_counter()
        s, r, *_ = solve("B2", size, 60, 0, 2)
        p, *_ = solve("B2", size, 60, 1, 1)
        row("radial B2 R=60", size, r[0], perf_counter() - start, [*s, p[0]])
    print("dx for radial rows is the first interval. Errors include each domain's wall bias.")


if __name__ == "__main__":
    started = perf_counter()
    fft_benchmark()
    oscillator_states()
    hydrogen()
    print(f"Total wall time {perf_counter() - started:.3f} s")
