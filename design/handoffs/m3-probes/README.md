# M3 Numerical Probes Specification

These standalone, deterministic probe scripts live in `design/handoffs/m3-probes/` (mirroring `design/handoffs/m2-probes/`). They are **not** production code; they measure numerical accuracy, convergence orders, conservation laws, runtime, and static payload sizes on this machine so that the M3 Spec (`design/specs/`) and contracts (`design/plans/`) are grounded in empirical evidence.

## Shared Conventions

- Electron atomic units ($\hbar = m_e = 1$): lengths in bohr, energies in Ha, time in $\hbar/E_h$.
- Reuse existing `quviz.solvers.grid` / `quviz.physics.hydrogenic` where helpful (`sys.path.insert(0, "src")`, `sys.dont_write_bytecode = True`).
- No new third-party dependencies (use only `numpy`, `scipy`, and Python stdlib available in the repo `.venv`).
- Every script must be runnable via `uv run --locked --no-sync python design/handoffs/m3-probes/<script>.py`, finish in a reasonable time (ideally < 30–60 s per script), and print clear, structured tables with wall-clock timings.

---

## 1. `probe_cap.py` — Absorbing Boundary (CAP) Calibration & Conservation Ledger

Evaluate polynomial Complex Absorbing Potentials $V_{\mathrm{cap}}(x) = -i W(x)$ with
$$W(x) = \eta \left(\frac{d(x)}{L_{\mathrm{cap}}}\right)^p$$
placed on both margins of width $L_{\mathrm{cap}}$ of a 1D box.

Measure:
1. **Reflection & interior fidelity across $k_0 \in \{0.5, 1.0, 2.0, 4.0\}$** (initial Gaussian wavepacket with $\sigma_0 = 2.0$ bohr launched toward the right wall):
   - Compare $p \in \{2, 3, 4\}$, $L_{\mathrm{cap}} \in \{10.0, 20.0\}$ bohr, and a small scan of $\eta$ values.
   - Compare against a giant reflection-free reference box (no CAP).
   - Report: remaining norm inside physical interior after exit ($R_{\mathrm{cap}}$), interior $L^2$ error $\|\psi_{\mathrm{cap}} - \psi_{\mathrm{ref}}\|_{L^2(\text{interior})}$, and (for periodic split-operator) wrap-around leakage into the opposite margin.
2. **Exact discrete absorption continuity ledger (Crank–Nicolson with $H - iW$)**:
   - Using the half-step state $\bar{\psi} = (\psi^n + \psi^{n+1})/2$ and edge current $J_{j+1/2} = \operatorname{Im}(\bar{\psi}_j^* \bar{\psi}_{j+1})/\Delta x$:
     - Local residual: $\max_{n,j} \left|\frac{\rho_j^{n+1} - \rho_j^n}{\Delta t} + \frac{J_{j+1/2} - J_{j-1/2}}{\Delta x} + 2 W_j |\bar{\psi}_j|^2\right|$
     - Global norm balance: $\left|(N(T) - N(0)) + 2 \sum_n \Delta t \sum_j W_j |\bar{\psi}_j^n|^2 \Delta x\right|$
   - Verify whether both hold to $\sim 10^{-12}\text{–}10^{-14}$!
3. **Periodic Strang Split-Operator with CAP**:
   - Halve $\Delta t$ across 3–4 levels and verify temporal convergence order of the global norm-loss ledger and interior state error.

---

## 2. `probe_radial_coulomb.py` — Spherically Symmetric Radial Coulomb & Screened Yukawa

Addresses `docs/reference/quality-gates.md`: `🕒 Coulomb 原点不能用任意深势阱硬截断`.

Solve the reduced radial Schrödinger equation for $u(r) = r R_{n\ell}(r)$ with $u(0) = 0, u(R_{\max}) = 0$:
$$-\frac{1}{2} u''(r) + \left(\frac{\ell(\ell+1)}{2 r^2} + V(r)\right) u(r) = E u(r).$$

Compare against independent analytic references from `quviz.physics.hydrogenic` ($E_n = -Z^2/(2n^2)$, analytic $\langle r \rangle$, $\langle r^2 \rangle$, radial node count $n - \ell - 1$, and Kato cusp condition $R'_{n0}(0)/R_{n0}(0) = -Z$):
1. **Method A — Uniform 3-pt FD** ($r_j = j \Delta r$, $j = 1 \dots N$, $R_{\max} = 60$ bohr, $N \in \{200, 400, 800, 1600\}$):
   - Report errors and observed convergence orders for $1s, 2s, 3s, 4s, 2p, 3p, 3d, 4f$ ($Z=1$).
2. **Method B — Symmetric Sturm–Liouville Coordinate Mapping** (stays real symmetric tridiagonal for `scipy.linalg.eigh_tridiagonal(select="i", tol=tiny)`):
   - Derive and test two smooth monotone mappings $r(\xi)$ with $r(0)=0, r(1)=R_{\max}$:
     - **B1 (Quadratic)**: $r(\xi) = R_{\max} \xi^2$
     - **B2 (Exponential/sinh-like)**: $r(\xi) = r_0 (e^{\alpha \xi} - 1)$ with $r(1) = R_{\max}$ (e.g. $r_0 = 0.05$ or $0.1$)
   - Use the Liouville transformation $w(\xi) = (r'(\xi))^{-1/2} u(r(\xi))$ (check the exact symmetric tridiagonal discretization of $-\frac{1}{2} \frac{d}{d\xi}\left(\frac{1}{r'(\xi)} \frac{d}{d\xi}\right)$ or the transformed potential $V_{\mathrm{eff}}(\xi)$ including the Schwarzian derivative term, and verify normalization $\int |u(r)|^2 dr = \int |w(\xi)|^2 (r'(\xi))^2 d\xi$ or $\int |u|^2 dr = \int |y|^2 d\xi$ with exact Jacobian!).
   - Report eigenvalue errors, observed Richardson orders, node counts, $\langle r \rangle$, $\langle r^2 \rangle$, $s$-state cusp estimate, and runtime in ms for $N \in \{200, 400, 800, 1600\}$. Also test $Z=2$ scaling.
3. **Method C — Negative Control: Hard-Cutoff & Soft-Core Coulomb**:
   - $V_{\mathrm{cut}}(r) = -Z / \max(r, r_{\mathrm{cut}})$ for $r_{\mathrm{cut}} \in \{0.05, 0.1, 0.25, 0.5\}$ bohr, and soft-core $-Z / \sqrt{r^2 + a^2}$ for $a \in \{0.05, 0.1, 0.25\}$.
   - Report systematic energy bias on $1s, 2s$ vs $2p, 3d$ (showing large $s$-state error that does not vanish with grid refinement).
4. **Screened Yukawa Potential** $V(r) = -Z e^{-\mu r}/r$ ($\mu = 0.05, 0.1$):
   - Use the best mapped solver to show $2s\text{–}2p$ and $3s\text{–}3p\text{–}3d$ degeneracy lifting ($E_{2s} < E_{2p}$), Richardson convergence order, and box-size error separation ($R_{\max} = 60$ vs $120$).

---

## 3. `probe_2d_lab.py` — 2D TISE, 2D TDSE (Wavepacket / Double-Slit / Scattering) & Payload Budget

1. **2D Free Gaussian Wavepacket (Strang 2D FFT Split-Operator vs 2D ADI Peaceman–Rachford CN)**:
   - Compare accuracy ($\langle x\rangle, \langle y\rangle, \sigma_x, \sigma_y$, norm error, energy drift), 2D continuity residual $\partial_t \rho + \partial_x j_x + \partial_y j_y$, and wall-clock time on $128\times 128$ and $256\times 256$ grids.
2. **2D Double-Slit Interference with CAP**:
   - Incident 2D Gaussian wavepacket hitting a smooth-edged or cell-aligned barrier with two slits (separation $d$, width $w$), surrounded by CAP margins on all sides.
   - Benchmark $128^2, 192^2, 256^2, 384^2$ (400 steps): runtime, CAP norm-loss balance, reflection check.
   - Compute detector screen pattern $P(y)$ via **time-integrated normal probability flux** $\Phi(y) = \int_0^T j_x(x_{\mathrm{screen}}, y, t)\,dt$ for: (a) both slits open, (b) slit A only, (c) slit B only.
   - Report fringe spacing $\Delta y$ vs Fraunhofer estimate $(2\pi / k_0) L / d$, interference visibility $(I_{\max} - I_{\min})/(I_{\max} + I_{\min})$, and discrepancy against classical sum $\Phi_A(y) + \Phi_B(y)$.
3. **2D Stationary States & Degeneracy Labeling**:
   - 2D isotropic harmonic oscillator ($\omega = 1$) on $N \times N$ ($N \in \{49, 79, 99, 129\}$) with `eigsh` shift-invert: runtime, accuracy, convergence order.
   - Verify degenerate first-excited doublet ($E = 2$ Ha): diagonalize discrete $L_z = -i(x \partial_y - y \partial_x)$ inside the 2D subspace to separate $m = \pm 1$ vs Cartesian parity states.
4. **Static Export Payload Budget**:
   - Measure raw and gzip-compressed sizes for 61 frames of a 2D evolution at $128\times 128$ and $160\times 160$ in: (a) complex float32, (b) float32 density + float32 phase, (c) uint16 quantized density + uint8 phase + subsampled $16\times 16$ current vectors. Print implied total MB for 10, 20, and 30 static combinations.

---

## 4. `probe_3d_budget.py` — Controlled 3D Cartesian Feasibility & Coulomb Comparison

1. **3D FFT Split-Operator Benchmark** (100 steps, 3D harmonic oscillator / free packet) at $32^3, 48^3, 64^3, 96^3$: runtime, memory footprint, norm/energy error.
2. **3D `eigsh` Benchmark** (3D isotropic harmonic oscillator, 10 lowest states) at $24^3, 32^3, 48^3$: runtime, eigenvalue error for $E_0 = 1.5, E_{1,2,3} = 2.5, E_{4..9} = 3.5$.
3. **3D Cartesian Uniform-Grid Hydrogen Coulomb Comparison** ($-1/r$ on half-shifted grid avoiding $r=0$, $32^3, 48^3, 64^3$): runtime and $1s, 2s, 2p$ eigenvalue errors compared directly against `probe_radial_coulomb.py`, empirically quantifying why 3D Cartesian grids are unsuitable for bare Coulomb nuclei and identifying where controlled 3D Cartesian solving is actually viable.
