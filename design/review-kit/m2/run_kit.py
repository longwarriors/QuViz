"""Recompute kit K11-K17 for the Part II physics review (spec §4.5). It never imports quviz.

Run from the repository root:

    uv run --locked --no-sync python -B design/review-kit/m2/run_kit.py            # every section
    uv run --locked --no-sync python -B design/review-kit/m2/run_kit.py K13        # one section

The full output must equal design/review-kit/m2/expected.txt byte for byte. Round-off quantities are
printed as pass/fail against a stated bound, never as raw digits, so the output is stable.
To compare the independent calculation with the production solvers, run check_part_a.py separately.
"""

import math
import sys
from itertools import product
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import closed_forms as C  # noqa: E402
import reference as R  # noqa: E402


def zero(x, dx):
    return 0 * x


def harmonic(x, dx):
    return 0.5 * x**2


def well(depth):
    return lambda x, dx: R.cell_average(x, dx, [(-1.0, 1.0, -depth)])


def double(separation):
    b = separation / 2
    return lambda x, dx: R.cell_average(x, dx, [(-b - 1, -b, -10.0), (b, b + 1, -10.0)])


def fmt(values, digits=6):
    return "[" + ", ".join(f"{v:.{digits}f}" for v in values) + "]"


def k11():
    """Chapter 12: infinite well of width 2 (walls at -1 and 1)."""
    print("K11 chapter 12: infinite well, width 2 bohr")
    for dx in (0.25, 0.125, 0.0625, 0.03125, 0.015625):
        x = R.interior(-1, 1, dx)
        count = min(8, len(x))
        w, _ = R.eigen(x, dx, 0 * x, count)
        exact = [C.infinite_well(n, 2) for n in range(1, count + 1)]
        discrete = [C.infinite_well_discrete(n, 2, dx) for n in range(1, count + 1)]
        same = max(abs(a - b) / b for a, b in zip(w, discrete)) <= 1e-12
        assert same, f"Discrete sine spectrum, dx={dx}"
        print(f"  dx={dx}: N={len(x)} levels={count} E1={w[0]:.6f} E2={w[1]:.6f} "
              f"E1 rel err={(w[0] - exact[0]) / exact[0]:.4e} discrete spectrum within 1e-12: {same}")
    x = R.interior(-1, 1, 0.25)
    w, u = R.eigen(x, 0.25, 0 * x, 7)
    sine = np.sin(7 * np.pi * (x + 1) / 2)
    sine = sine / np.sqrt(np.sum(sine**2) * 0.25) * np.sign(sine[0])
    np.testing.assert_allclose(u[6], sine, rtol=0, atol=1e-12)
    assert np.all(w < 2 / 0.25**2)
    print(f"  dx=0.25 E={fmt(w)}")
    print(f"  dx=0.25 continuum={fmt([C.infinite_well(n, 2) for n in range(1, 8)])}")
    print(f"  dx=0.25 top state equals the sampled sine within 1e-12: {bool(np.max(np.abs(u[6] - sine)) < 1e-12)}"
          f"; all E below 2/dx^2 = {2 / 0.25**2:.1f}: {bool(w.max() < 32)}")
    print(f"  dx=0.25 points per half-wavelength={fmt([math.pi / (0.25 * math.sqrt(2 * e)) for e in w], 2)}")
    e, richardson, grid, order = R.ladder(-1, 1, 0.03125, zero, 8)
    print(f"  ladder dx=0.03125/0.015625/0.0078125: level-0 p={order[0]:.4f} true err={e[0] - C.infinite_well(1, 2):.4e}"
          f" Richardson estimate={grid[0]:.4e}; all 8 errors negative: {bool(np.all(e < [C.infinite_well(n, 2) for n in range(1, 9)]))}")


def k12():
    """Chapter 13: harmonic oscillator, omega = 1."""
    print("K12 chapter 13: harmonic oscillator, omega 1")
    x = R.interior(-10, 10, 0.02)
    w, u = R.eigen(x, 0.02, 0.5 * x**2, 12)
    e, richardson, grid, order = R.ladder(-10, 10, 0.02, harmonic, 12)
    law = [-(0.02**2 / 32) * (2 * n * n + 2 * n + 1) for n in range(12)]
    np.testing.assert_allclose(w - (np.arange(12) + 0.5), law, rtol=0.01)
    assert np.all((order > 1.99) & (order < 2.01))
    print(f"  box 10 dx 0.02: E={fmt(w)}")
    print(f"  box 10 dx 0.02: p={fmt(order, 4)}")
    print(f"  box 10 dx 0.02: grid error law -(dx^2/32)(2n^2+2n+1) matches E - (n + 1/2) within 1 %: "
          f"{bool(np.all(np.abs((w - (np.arange(12) + 0.5)) / law - 1) < 0.01))}")
    for n in range(4):
        xt = C.harmonic_turning_point(n)
        outside = R.overlap(x, 0.02, -np.inf, -xt) + R.overlap(x, 0.02, xt, np.inf)
        kinetic = w[n] - float(np.sum(0.5 * x**2 * u[n] ** 2) * 0.02)
        sign_ok = bool(np.max(np.abs(u[n] - C.hermite_function(n, x))) < 1e-3)
        assert sign_ok
        np.testing.assert_allclose(np.sum(outside * u[n] ** 2) * 0.02, C.harmonic_forbidden(n), atol=1e-4)
        print(f"  n={n}: turning point {xt:.4f} forbidden lab={float(np.sum(outside * u[n] ** 2) * 0.02):.5f} "
              f"closed={C.harmonic_forbidden(n):.5f} <T>={kinetic:.4f} = E/2 {w[n] / 2:.4f} (-1)^n Hermite sign: {sign_ok}")
    print(f"  erfc(1)={C.erfc_one():.6f}")
    xs = R.interior(-400, 400, 0.05)
    vs = -1 / np.sqrt(xs**2 + 1)
    ws, us = R.eigen(xs, 0.05, vs, 6)
    kinetic = [ws[k] - float(np.sum(vs * us[k] ** 2) * 0.05) for k in range(6)]
    assert np.all(np.diff(ws[1:]) > 0) and np.all(np.diff(kinetic[1:]) < 0)
    print(f"  soft Coulomb -1/sqrt(x^2+1), box 400, dx 0.05, nodes 1..5: E={fmt(ws[1:], 4)} <T>={fmt(kinetic[1:], 4)}")
    x3 = R.interior(-3, 3, 0.02)
    w3, _ = R.eigen(x3, 0.02, 0.5 * x3**2, 12)
    print(f"  box 3 dx 0.02: E={fmt(w3[:6])} actual err={fmt(w3[:6] - (np.arange(6) + 0.5), 6)}")
    e, richardson, grid, order = R.ladder(-3, 3, 0.4, harmonic, 12)
    e2, richardson2, _, _ = R.ladder(-6, 6, 0.4, harmonic, 12)
    box = richardson - richardson2
    for n in range(4):
        actual = e[n] - (n + 0.5)
        print(f"  box 3 dx 0.4 n={n}: actual={actual:+.4e} grid={grid[n]:+.4e} box={box[n]:+.4e} "
              f"grid+box={grid[n] + box[n]:+.4e} residual={grid[n] + box[n] - actual:+.1e}")


def k13():
    """Chapter 14: finite well of half-width 1."""
    print("K13 chapter 14: finite well, half-width 1 bohr, dx 0.005")
    for depth in (0.5, 10, 20):
        levels = C.finite_well(depth)
        print(f"  closed V0={depth}: {len(levels)} bound: "
              + "; ".join(f"E={e:.6f} {parity} P_out={p:.5f} 1/kappa={t:.4f}" for e, parity, p, t in levels))
    print(f"  single-well width 1 depth 10 (for chapter 16): E0={C.finite_well(10, 0.5)[0][0]:.4f} "
          f"kappa={math.sqrt(-2 * C.finite_well(10, 0.5)[0][0]):.4f}")
    for depth, half in ((10, 8), (0.5, 32), (0.5, 8), (20, 8), (20, 32)):
        levels = C.finite_well(depth)
        bound = len(levels)
        e, richardson, grid, order = R.ladder(-half, half, 0.005, well(depth), bound + 3)
        e2, richardson2, _, _ = R.ladder(-2 * half, 2 * half, 0.005, well(depth), bound + 3)
        box = richardson - richardson2
        x = R.interior(-half, half, 0.005)
        _, u = R.eigen(x, 0.005, well(depth)(x, 0.005), bound + 3)
        outside = R.overlap(x, 0.005, -np.inf, -1) + R.overlap(x, 0.005, 1, np.inf)
        flags = [bool(abs(box[k]) > max(1e-6, 0.1 * abs(grid[k]))) for k in range(bound)]
        assert np.count_nonzero(e < 0) == bound
        if depth == 0.5:
            target_e, target_p = {32: (-0.226876, 0.32639), 8: (-0.226852, 0.32609)}[half]
            np.testing.assert_allclose(e[0], target_e, rtol=0, atol=5e-7)
            np.testing.assert_allclose(np.sum(outside * u[0] ** 2) * 0.005, target_p, rtol=0, atol=5e-6)
        print(f"  V0={depth} box {half}: E={fmt(e)} bound={bound} p(bound)={fmt(order[:bound], 3)}")
        print(f"     P_out={fmt([float(np.sum(outside * u[k] ** 2) * 0.005) for k in range(bound)], 5)} "
              f"err vs root={fmt([e[k] - levels[k][0] for k in range(bound)], 7)} grid est={fmt(grid[:bound], 7)} box flag={flags}")
    e, _, _, order = R.ladder(-8, 8, 0.005, lambda x, dx: np.where(np.abs(x) < 1 - 1e-12, -10.0, 0.0), 3)
    roots = [level[0] for level in C.finite_well(10)]
    print(f"  one-sided point sampling V0=10 box 8: err={fmt([e[k] - roots[k] for k in range(3)], 5)} p={fmt(order, 3)}")
    # Base eigenvectors; three grid energies; two enlarged-box energies; three point-sampled energies.
    solves = [(32, 0.005)] + [(32, 0.005 / m) for m in (1, 2, 4)]
    solves += [(64, 0.005 / m) for m in (1, 2)] + [(32, 0.005 / m) for m in (1, 2, 4)]
    points = sum(len(R.interior(-half, half, dx)) for half, dx in solves)
    assert points == 268_791
    print(f"  static workload, box 32: {points} interior points across {len(solves)} solves")


def k14():
    """Chapter 15: well superposition, free packet, coherent state (CN, 10 steps per frame)."""
    print("K14 chapter 15: beats, free packet, diagnostics, coherent state")
    dx = 1 / 128
    x = R.interior(-1, 1, dx)
    w, u = R.eigen(x, dx, 0 * x, 3)
    run = R.crank_nicolson(x, dx, 0 * x, (u[0] + u[1]) / math.sqrt(2), 3.4 / 3600, 30)
    xm = np.array(run["mean_x"])
    amplitude = np.ptp(xm) / 2
    dipole = abs(np.sum(x * u[0] * u[1]) * dx)
    np.testing.assert_allclose([amplitude, dipole], [0.360252, 0.360253], rtol=0, atol=5e-7)
    print(f"  well 1+2: <x>(0)={xm[0]:.6f} amplitude={amplitude:.6f} discrete dipole={dipole:.6f} 32/(9 pi^2)={32 / (9 * math.pi**2):.6f} "
          f"grid period={2 * math.pi / (w[1] - w[0]):.4f} continuum period={16 / (3 * math.pi):.4f}")
    still = R.crank_nicolson(x, dx, 0 * x, u[0], 3.4 / 3600, 30)
    change = max(float(np.max(np.abs(np.abs(p) ** 2 - np.abs(u[0]) ** 2))) for p in still["psi"])
    breathe = R.crank_nicolson(x, dx, 0 * x, (u[0] + u[2]) / math.sqrt(2), 3.4 / 3600, 30)
    print(f"  well 1: density change below 1e-10: {change < 1e-10}; well 1+3: max|<x>| below 1e-10: "
          f"{max(abs(v) for v in breathe['mean_x']) < 1e-10}")
    for k0 in (2, 4):
        for h in (0.2, 0.1, 0.05):
            x = R.interior(-40, 40, h)
            run = R.crank_nicolson(x, h, 0 * x, R.gaussian(x, h, -10, 2, k0), 0.005, 20, walls=(-40, 40))
            xm, edge = np.array(run["mean_x"]), np.array(run["edge"])
            rho = np.abs(run["psi"][-1]) ** 2
            sigma = math.sqrt(float(np.sum(x**2 * rho) * h) - xm[-1] ** 2)
            first = int(np.argmax(edge > 1e-6)) if np.any(edge > 1e-6) else None
            if k0 == 2:
                target = {0.2: 13.3359, 0.1: 13.8328, 0.05: 13.9581}[h]
                np.testing.assert_allclose(xm[-1], target, rtol=0, atol=5e-5)
                assert edge.max() <= 3.93e-10
            else:
                assert first == {0.2: 95, 0.1: 85, 0.05: 82}[h]
            print(f"  free k={k0} dx={h}: <x>(12)={xm[-1]:.4f} exact={C.free_gaussian_mean(-10, k0, 12):.1f} "
                  f"sigma(12)={sigma:.4f} exact={C.free_gaussian_width(2, 12):.4f} <x>(8)={xm[80]:.4f} "
                  f"lag(8)={C.free_gaussian_mean(-10, k0, 8) - xm[80]:.4f} k*dx={k0 * h:.2f} v_g={C.group_velocity(k0, h):.4f} "
                  f"first edge frame={first} max edge={edge.max():.2e}")
            if (k0, h) == (2, 0.05):
                below = max(max(run["norm"]), max(run["drift"]), max(run["residual"])) < 1e-11
                assert below
                print(f"     diagnostics: norm, energy drift and continuity all below 1e-11: {below}")
            if (k0, h) == (4, 0.2):
                exact_time = R.time_exact(x, h, 0 * x, R.gaussian(x, h, -10, 2, k0), 8, frames=1)[-1]
                lag = C.free_gaussian_mean(-10, 4, 8) - float(np.sum(x * np.abs(exact_time) ** 2) * h)
                print(f"     same grid, exact in time (expm_multiply): lag(8)={lag:.4f}; "
                      f"norm and energy below 1e-11: {max(max(run['norm']), max(run['drift'])) < 1e-11}")
    x = R.interior(-10, 10, 0.01)
    psi0 = np.exp(-((x - 3) ** 2) / 2)
    psi0 = psi0 / np.sqrt(np.sum(psi0**2) * 0.01)
    run = R.crank_nicolson(x, 0.01, 0.5 * x**2, psi0, math.pi / 300, 10, walls=(-10, 10))
    times = np.arange(121) * math.pi / 30
    deviation = np.max(np.abs(np.array(run["mean_x"]) - 3 * np.cos(times)))
    print(f"  coherent CN 10 steps/frame: max|<x> - 3 cos t|={deviation:.4f} <x>(4 pi)={run['mean_x'][-1]:.4f}")


def k15():
    """Chapter 16: double well, wells of width 1 and depth 10, box [-8, 8], dx 0.005."""
    print("K15 chapter 16: double well")
    splitting = {}
    for b in (0.5, 1.0, 1.5):
        roots = C.double_well(10, 1, b, 4)
        x = R.interior(-8, 8, 0.005)
        w, _ = R.eigen(x, 0.005, double(b)(x, 0.005), 4)
        splitting[b] = roots[1] - roots[0]
        print(f"  b={b}: roots={fmt(roots)} grid={fmt(w)} dE root={roots[1] - roots[0]:.7f} grid={w[1] - w[0]:.7f} "
              f"period 2 pi/dE={2 * math.pi / (roots[1] - roots[0]):.2f}")
    kappa = math.sqrt(-2 * C.finite_well(10, 0.5)[0][0])
    print(f"  ratios {splitting[0.5] / splitting[1.0]:.3f} {splitting[1.0] / splitting[1.5]:.3f} "
          f"e^(kappa/2)={math.exp(kappa / 2):.3f} kappa={kappa:.4f}")
    x = R.interior(-8, 8, 0.005)
    joined = double(0)(x, 0.005)
    np.testing.assert_allclose(joined, well(10)(x, 0.005), atol=1e-12)
    w, _ = R.eigen(x, 0.005, joined, 3)
    print(f"  b=0 is the finite well V0=10: {fmt(w)} vs roots {fmt([l[0] for l in C.finite_well(10)])}")
    for b in (0.5, 1.0, 1.5):
        v = double(b)(x, 0.005)
        w, u = R.eigen(x, 0.005, v, 2)
        c = float(np.sum(R.overlap(x, 0.005, 0, np.inf) * u[0] * u[1]) * 0.005)
        run = R.crank_nicolson(x, 0.005, v, (u[0] + u[1]) / math.sqrt(2), 40 / 4080, 34, cut=0.0)
        right, flux = np.array(run["p_right"]), np.array(run["flux"])
        times = np.arange(121) * 40 / 120
        two = np.array([C.two_level_right(t, w[1] - w[0], c) for t in times])
        peak = int(np.argmax(right))
        np.testing.assert_allclose(right, two, rtol=0, atol=1e-5)
        np.testing.assert_allclose(right - right[0], flux, rtol=0, atol=1e-11)
        print(f"  tunnelling b={b}: c={c:.5f} P_R(0)={right[0]:.5f} max={right.max():.5f} at frame {peak} "
              f"(t={times[peak]:.4f}) P_R(40)={right[-1]:.5f} two-level within 1e-5: {bool(np.max(np.abs(right - two)) < 1e-5)} "
              f"flux identity within 1e-11: {bool(np.max(np.abs(right - right[0] - flux)) < 1e-11)}")
        if b == 0.5:
            assert peak == 28
            np.testing.assert_allclose([right[peak], right[-1]], [0.99316, 0.16757], rtol=0, atol=5e-6)
            plain = R.crank_nicolson(x, 0.005, v, (u[0] + u[1]) / math.sqrt(2), 40 / 4080, 34, cut=0.0, shift=False)
            print(f"     max|P_R - two-level|: CN on H - E_ref {np.max(np.abs(right - two)):.1e}, "
                  f"CN on H itself {np.max(np.abs(np.array(plain['p_right']) - two)):.1e}")


def k16():
    """Chapter 17: barrier of height 1, box [-90, 90], dx 0.05, sigma0 5, x0 -25."""
    print("K16 chapter 17: barrier scattering")
    x = R.interior(-90, 90, 0.05)
    for energy, width in product((0.5, 1, 2), (0.5, 1, 2)):
        k0 = math.sqrt(2 * energy)
        duration = 55 / k0
        substeps = math.ceil(duration / 120 / 0.02)
        v = R.cell_average(x, 0.05, [(-width / 2, width / 2, 1.0)])
        run = R.crank_nicolson(x, 0.05, v, R.gaussian(x, 0.05, -25, 5, k0), duration / 120 / substeps, substeps,
                               cut=width / 2, walls=(-90, 90))
        right, flux = np.array(run["p_right"]), np.array(run["flux"])
        rho = np.abs(run["psi"][-1]) ** 2
        left = float(np.sum(R.overlap(x, 0.05, -np.inf, -width / 2) * rho) * 0.05)
        average = C.momentum_averaged_transmission(k0, 0.1, 1.0, width)
        plane = C.barrier_transmission(energy, 1.0, width)
        np.testing.assert_allclose(right - right[0], flux, rtol=0, atol=1e-11)
        assert abs(right[-1] - average) <= 1.5e-4, (energy, width, right[-1] - average)
        assert max(run["edge"]) < 1e-6
        print(f"  eps0={energy} w={width}: k0={k0:.4f} T={duration:.4f} steps/frame={substeps} P_R(T)={right[-1]:.5f} "
              f"P_L(T)={left:.5f} Phi(T)={flux[-1]:.5f} Tbar={average:.5f} T(eps0)={plane:.5f} Tbar/T(eps0)-1={average / plane - 1:+.4f}"
              f" |P_R-Tbar|={abs(right[-1] - average):.1e} flux identity within 1e-11: {bool(np.max(np.abs(right - right[0] - flux)) < 1e-11)}"
              f" edge below 1e-6: {max(run['edge']) < 1e-6}")
        if (energy, width) == (0.5, 1):
            print(f"     t at frame 60={60 * duration / 120:.4f} half de Broglie wavelength pi/k0={math.pi / k0:.4f}")


def k17():
    """Chapter 18: ring, periodic packet, CN versus Strang splitting on the coherent state."""
    print("K17 chapter 18: ring, wrap-around, CN versus split operator")
    dx = 2 * math.pi / 64
    ring_x = dx * np.arange(64)
    for m in range(4):
        energy, current = C.ring_discrete(m, 64)
        # Apply the cyclic matrix and edge-current operator to the sampled wave.
        psi = np.exp(1j * m * ring_x) / math.sqrt(2 * math.pi)
        h_psi = (2 * psi - np.roll(psi, 1) - np.roll(psi, -1)) / (2 * dx**2)
        j = np.imag(psi.conj() * np.roll(psi, -1)) / dx
        np.testing.assert_allclose(h_psi, energy * psi, rtol=0, atol=1e-12)
        np.testing.assert_allclose(j, current, rtol=0, atol=1e-12)
        if m:
            # The conjugate wave has the same energy and opposite current. Both real
            # combinations are eigenstates too, and have zero edge current everywhere.
            for real in (psi.real, psi.imag):
                np.testing.assert_allclose((2 * real - np.roll(real, 1) - np.roll(real, -1)) / (2 * dx**2),
                                           energy * real, rtol=0, atol=1e-12)
                assert np.all(np.imag(real * np.roll(real, -1)) == 0)
            target = (-0.161, -0.641, -1.439)[m - 1]
            np.testing.assert_allclose(100 * (current / C.ring_current(m) - 1), target, rtol=0, atol=0.0005)
        print(f"  ring N=64 m={m}: E={energy:.6f} (m^2/2={C.ring_energy(m):.1f}) j={current:.6f} (m/2pi={C.ring_current(m):.6f})"
              + (f" rel E={energy / C.ring_energy(m) - 1:+.4%} rel j={current / C.ring_current(m) - 1:+.3%}" if m else ""))
    x = -40 + 0.2 * np.arange(400)
    for k0 in (2, 4):
        run = R.strang(x, 0.2, 0 * x, R.gaussian(x, 0.2, -10, 2, k0), 0.05, 2)
        rho = np.abs(run["psi"][-1]) ** 2
        l2 = max(math.sqrt(np.sum((np.abs(p)**2 - C.periodized_density(x, frame * 0.1, 80, -10, 2, k0))**2) * 0.2)
                 for frame, p in enumerate(run["psi"]))
        assert l2 < 1e-9
        print(f"  ring packet k={k0}: circular centroid(12)={R.circular_mean(x, 0.2, rho, -40, 40):.3f} "
              f"linear mean={float(np.sum(x * rho) * 0.2):.3f} L2 to periodised Gaussian below 1e-9: {l2 < 1e-9}")
    xd = R.interior(-10, 10, 0.01)
    psi0 = np.exp(-((xd - 3) ** 2) / 2)
    psi0 = psi0 / np.sqrt(np.sum(psi0**2) * 0.01)
    times = np.arange(121) * math.pi / 30
    run = R.crank_nicolson(xd, 0.01, 0.5 * xd**2, psi0, math.pi / 30, 1, walls=(-10, 10))
    deviation = np.max(np.abs(np.array(run["mean_x"]) - 3 * np.cos(times)))
    h = R.hamiltonian(0.01, 0.5 * xd**2)
    spread = math.sqrt(float(np.real(np.vdot(h @ psi0, h @ psi0)) * 0.01) - run["e_ref"] ** 2)
    print(f"  coherent CN 1 step/frame: max dev={deviation:.4f} <x>(4 pi)={run['mean_x'][-1]:.4f} "
          f"norm and energy below 1e-13: {max(max(run['norm']), max(run['drift'])) < 1e-13} 3 dH dt/2={3 * spread * math.pi / 60:.3f}")
    plain = R.crank_nicolson(xd, 0.01, 0.5 * xd**2, psi0, math.pi / 30, 1, shift=False)
    print(f"  coherent CN 1 step/frame on H itself (no E_ref): max dev={np.max(np.abs(np.array(plain['mean_x']) - 3 * np.cos(times))):.4f} "
          f"<x>(4 pi)={plain['mean_x'][-1]:.4f}")
    exact = R.eigen_expansion(xd, 0.01, 0.5 * xd**2, psi0, times)
    print(f"  coherent, same grid exact in time: max dev={np.max(np.abs([np.sum(xd * np.abs(p) ** 2) * 0.01 for p in exact] - 3 * np.cos(times))):.4f}")
    xs = -10 + (20 / 256) * np.arange(256)
    p0 = np.exp(-((xs - 3) ** 2) / 2)
    p0 = p0 / np.sqrt(np.sum(p0**2) * 20 / 256)
    wobble = {}
    for substeps in (1, 10):
        run = R.strang(xs, 20 / 256, 0.5 * xs**2, p0, math.pi / 30 / substeps, substeps)
        mean = np.array([np.sum(xs * np.abs(p) ** 2) * 20 / 256 for p in run["psi"]])
        wobble[substeps] = max(run["wobble"])
        if substeps == 1:
            np.testing.assert_allclose(np.max(np.abs(mean - 3 * np.cos(times))), 0.01515, rtol=0, atol=5e-6)
        print(f"  coherent split {substeps} step/frame: energy wobble={wobble[substeps]:.4e} Ha "
              f"relative={wobble[substeps] / run['e0']:.3e} max dev={np.max(np.abs(mean - 3 * np.cos(times))):.4e}")
    dt = math.pi / 30
    np.testing.assert_allclose(wobble[1] / wobble[10], 100, rtol=0.05)
    print(f"  wobble ratio 1:10 steps={wobble[1] / wobble[10]:.2f} omega_eff(dt=pi/30)={C.strang_frequency(dt):.6f} "
          f"rel={C.strang_frequency(dt) - 1:.3e} dt^2/24={dt * dt / 24:.3e}")


SECTIONS = {"K11": k11, "K12": k12, "K13": k13, "K14": k14, "K15": k15, "K16": k16, "K17": k17}

if __name__ == "__main__":
    sys.stdout.reconfigure(newline="\n")  # the same bytes on every platform
    for name in sys.argv[1:] or SECTIONS:
        SECTIONS[name]()
