# Part E — Textbook Part II「一维数值实验室」Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add textbook Part II (chapters 12–18, the one-dimensional numerical lab) with interactive 1D figures whose every caption number is recomputed from the lab's own payloads, an independent review kit, the Part I corrections M2 forces, 1D figure cards, verified citations and an independent adversarial physics review.

**Architecture:** Two phases. **Round 1** (tasks E0.*, parallel with the Python lane, before `quviz.lab1d` exists, nothing under `docs/` changes): a numpy review kit under `design/review-kit/m2/` that never imports `quviz`, a drafts checker, and the seven chapter drafts under `design/drafts/textbook/`, every number taken from spec §6 or the kit. **Round 2** (tasks E1–E7, after Parts A and B are merged): `tests/test_textbook.py` learns the 1D deep-link grammar from `quviz.lab1d.catalog` and a figure-number registry that recomputes every caption literal through `GET /api/one-d/{stationary,evolution}`; the drafts move into `docs/textbook/`; Part I pages, the appendices, the figure-card script, the bibliography and the physics review follow.

**Tech Stack:** Python 3.12 + numpy/scipy (review kit, pytest), FastAPI `TestClient` (payloads through the real routes), MkDocs 1.6 + Material with `md_in_html`/arithmatex and the project citation extension, ES5 `quviz-figure.js` tested under a Node fake DOM, uv, Git Bash.

**Spec:** `design/specs/2026-09-26-m2-1d-lab-design.md` (§1 criterion 4, §3 D6–D10/D18–D22, §4.4 stage and views, §4.5 textbook, §6 catalogue and numbers, §7 教材 tests) and the binding contracts `design/plans/2026-09-26-contracts.md` ("Part ownership", "Shared conventions", "B produces", "D produces → deep-link grammar", "E produces", "Shared commands"). Part E may assume Parts A and B and the grammar that Part D implements.

## Global Constraints

- **Files, round 1 (E0.1–E0.9):** create only `design/review-kit/m2/**` and `design/drafts/**`. Nothing under `docs/`, `src/`, `tests/`, `web/`, `scripts/`, `mkdocs.yml` or `references.bib` changes in round 1.
- **Files, round 2 (E1–E7):** only `tests/test_textbook.py`, `tests/test_quviz_figure_js.py`, `docs/textbook/**`, `docs/index.md` (the three passages E3.1 names), `docs/references/source-map.md` (one row), `docs/references/index.md` (regenerated, never hand-edited), `references.bib` (E5 only), `mkdocs.yml` (the 教材 nav only), `docs/assets/javascripts/quviz-figure.js`, `docs/assets/stylesheets/extra.css`, and the removal of `design/drafts/**`. Never `src/`, `web/`, `scripts/`, `.github/` or `README.md`: `GuideDialog`, the Pages e2e page count (15 → 22), the urlState key-order mirror test and README belong to Part F.
- **Contract names verbatim:** experiment ids, parameter ids, views, overlays, series ids, file names and H1s exactly as `design/plans/2026-09-26-contracts.md` spells them. Metric ids are not in the contract; Part E never names one (see "Contract questions").
- **1D figure markup:** exactly `<figure class="quviz-figure" data-lab="<deep link, no #>" markdown>` + newline + caption paragraph + newline + `</figure>`, blank lines around it. Deep link = `mode=lab1d&exp=<id>&<every parameter in catalogue order>&level=<k>` (stationary) or `&frame=<1..120>` (evolution; frame 0 is left out) `&view=<v>` and `&ov=<a,b>` (catalogue order, omitted when empty); numbers spelled like JavaScript `String(v)`; no `embed`.
- **Captions are verbatim.** Copy each caption exactly as the task prints it, including `【待复核】`; add or change nothing. A caption's numbers are its registered literals (Task E2), recomputed from the lab.
- **Caption digit rule:** inside `$…$` a caption may carry digits only as sub- or superscripts; every other number is plain text. Negative numbers use U+2212 `−`; percentages are written `15.73 %` (space before `%`); tiny numbers use `1e-11`. Small symbolic counts are Chinese numerals (一、两、三…).
- **Chapter template (Part II):** H1 `# 第 N 章 …` exactly as listed in "E produces"; every `##` heading ends with an ASCII `{#id}` and the ids appear exactly in the task's order; first `goals` («读完本章，你应当能够：» + bullets), last `misconceptions`, `exercises`, `further-reading`; ≥ 3 `??? question "思考题 N.k：…"` blocks with folded worked answers; each misconception is `!!! warning "误区：…"` + indented body; 120–240 Markdown lines; ≥ 1 citation.
- **Prose rules:** Chinese learner voice; no developer jargon (`/api/`, `tests/`, `web/src`, `PR-<n>`, `Phase 0`) and never 「详情面板」; `\lt` instead of `<` inside math; in table rows `\lvert…\rvert`, never a raw `|` inside `$…$`; no typographic quotes “ ” in `???`/`!!!` titles (use 「」); LF only, no TAB.
- **Numbers in body text** are either an analytic or kit value listed in the task (pinned by the review kit), a number printed in one of the same chapter's captions (pinned there), or one of the task's exact "prose literals" (pinned in `PART_II_PROSE_NUMBERS` by Task E2). Never add another lab-computed number. Never invent a page, equation or problem number.
- **Citations (only these strings):** `[@griffiths2018qm, ch. 2 (pp. 25--90)]`, `[@griffiths2018qm, ch. 4 (pp. 131--197)]`, `[@griffiths2018qm, problem 4.49, eqs. (4.220)--(4.221), pp. 187--188]`, `[@crank1947]` (only for "the scheme comes from the heat-conduction equation"), `[@feit1982-spectral]` (split operator / spectral method); `[@goldberg1967]` only in the one sentence Task E5 adds.
- **Terminology and symbols (spec §4.4, appendix B):** 工作台「氢原子」「一维」; 计算盒壁、物理墙、两端相接; 盒态 and the 「盒」 flag; 「低于求解精度」; 警告带; 可信度卡片; 「触墙」; 时间胶囊 with 「帧 f / 120」, 「每帧 s 步」, 「重播」 and the stationary text 「定态：|ψ|² 不随时间变化；实部与虚部按 e^{−iEt/ħ} 转动」; 场景契约 (the Inspector tab); ψ in bohr⁻¹ᐟ², ρ in bohr⁻¹, j in (ħ/Eₕ)⁻¹; carrier energy ε₀ = k₀²/2; transmission 𝒯(E) and its momentum average 𝒯̄; right-side probability $P_R$; levels $E_k$ with k from 0; run length $t_{\mathrm{end}}$; $E_{\mathrm{ref}}$ for the CN energy zero. These are the only lab strings a page may quote; describe views in words (能级视图、收敛视图、误差账本、概率密度视图、可观测量视图、诊断视图) because their on-screen labels belong to Parts C/D.
- **Links:** relative links only to pages that exist when the page is published; later chapters in plain text (「第 16 章」).
- **Zero skips / strict xfail** (`tests/conftest.py`, `xfail_strict`); never set `QUVIZ_ALLOW_SKIPS`.
- **Shell:** Git Bash from the repo root of the Part E worktree. Prefix every node/npm command with `export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && `. Do not write files with shell heredocs that contain backslashes (the Bash tool rewrites `\\`); use the editor tools.
- **Pre-commit gate (round 2, every task):** `uv run --locked --group docs pytest --cov=quviz --cov-report=term-missing -q` (exit 0, only `passed`, `Required test coverage of 85% reached.`), `uv run --locked ruff check <changed tests> && uv run --locked ruff format --check <changed tests>`, `uv run --locked --group docs mkdocs build --strict` (exit 0), `uv run --locked --group docs python scripts/render_reference_index.py --check` (exit 0). Never commit on a red or partial run.
- **Commits:** stage exact paths; `git commit -m "<type>(<scope>): <summary>" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"`.

## Review Focus

1. **A caption number the builders compute under a definition the contract leaves open** (display rounding, barrier substeps, the circular centroid of a periodic packet, which quantities are metrics or headline numbers). Expected: Task E2 re-pins only numbers marked `【待复核】` from builder output and escalates every other disagreement with the independent kit (value, kit line, contract clause) instead of editing the caption to pass; the registry test (E1) and E2 Step 6 exercise this.
2. **Deep links the lab re-serialises differently** (`frame=0` written, `ov` in the wrong order or as `%2C`, `width=2.0`, a missing parameter, `level` on an evolution figure). Expected: the validator rejects or decodes each one; E1's validator test pins every case.
3. **A lab-computed number stated in body text and pinned by nothing.** Expected: only the listed prose literals appear, each pinned in `PART_II_PROSE_NUMBERS` (E2) and re-checked by the reviewers (E6 check 2).
4. **A Part I sentence that M2 made false creeping back, or an existing `ReviewPin` broken by the edits.** Expected: E3.1 adds six new pins RED before GREEN and keeps every existing `right` fragment.
5. **The review kit not reproducing on another machine or library build.** Expected: E0.1 compares two runs byte for byte and prints round-off quantities only as pass/fail; E6 Step 1 stops the review on any difference.

---

## File Structure

| Path | Task | Responsibility |
|---|---|---|
| `design/review-kit/m2/reference.py` | E0.1 | Independent numpy reference: own grid, cell averages, tridiagonal eigensolver with the sign convention, Richardson ladder, CN on H − E_ref with per-step diagnostics, expm_multiply and eigen-expansion time-exact references, Strang split with FFT |
| `design/review-kit/m2/closed_forms.py` | E0.1 | Closed forms of spec §4.5 物理审校 (infinite well, HO/Hermite, finite well, double well, 𝒯(E) and its momentum average, free Gaussian, coherent state, ring, two-level, group velocity, Strang ω_eff) |
| `design/review-kit/m2/run_kit.py`, `expected.txt` | E0.1 | Sections K11–K17 (one per chapter); committed byte-exact output |
| `design/drafts/check_drafts.py` | E0.2 | Round-1 gate for the drafts: page rules imported from the test modules, caption digit rule, mirror of the contract grammar and static catalogue |
| `design/drafts/textbook/12-…md` … `18-…md` | E0.3–E0.9 | Chapter drafts (moved to `docs/textbook/` by E2) |
| `tests/test_textbook.py` | E1, E2, E3.1, E3.2, E6 | 1D validator, figure-number and prose-number registries, CHAPTERS, pins |
| `docs/textbook/12-…md` … `18-…md`, `index.md`, `mkdocs.yml` | E2 | Published Part II, nav, two-part chapter table |
| `docs/textbook/{index,00-how-to-use,09-superposition-time}.md`, `docs/index.md`, `docs/references/source-map.md` | E3.1 | Part I statements M2 falsifies |
| `docs/textbook/appendix-{a,b}-*.md` | E3.2 | 18 Part II misconception entries; 1D symbols and deep-link grammar |
| `docs/assets/javascripts/quviz-figure.js`, `docs/assets/stylesheets/extra.css`, `tests/test_quviz_figure_js.py` | E4 | 1D figure cards |
| `references.bib`, `docs/references/index.md` | E5 | Verified Griffiths ch. 2 locator, Goldberg 1967 |

**Task map.** Round 1: E0.1 kit → E0.2 checker → E0.3–E0.9 chapters 12–18 (the chapter tasks are independent of each other once E0.1 and E0.2 are in). Round 2, in order: E1 test machinery → E2 publish and pin → E3.1 Part I pages → E3.2 appendices → E4 figure cards (independent of E2–E3.2) → E5 citations (needs chapter 17 published) → E6 physics review → E7 final verification. Every task leaves the gates green, so the registrations that fail until pages exist are made in the task that adds the pages: the Part II `CHAPTERS` entries in E2, the grown appendix-A sections, the appendix-B quoted-link count and the 1D key-order literal in E3.2. The table-pipe rule is the existing recursive gate `test_table_rows_do_not_contain_unescaped_pipes_inside_math`, run in every docs step.

---

## Round 1 (parallel with the Python lane; worktree `../QuViz-wt-e`, branch `feat/m2-part-e`)

### Task E0.1: Independent review kit K11–K17

Complexity: mechanical

**Files:**
- Create: `design/review-kit/m2/reference.py`, `design/review-kit/m2/closed_forms.py`, `design/review-kit/m2/run_kit.py`, `design/review-kit/m2/expected.txt`

**Interfaces:**
- Consumes: nothing from `quviz` (the kit must never import it); numpy and scipy from the locked environment.
- Produces: `uv run --locked --no-sync python -B design/review-kit/m2/run_kit.py [K11 … K17]`, whose full output equals `expected.txt` byte for byte. Tasks E0.3–E0.9 run one section each; Task E6 re-runs all of it before any review.

The kit is the independent check spec §4.5 asks for. `design/` is excluded from ruff (`pyproject.toml`: `extend-exclude = ["design"]`) and from pytest collection (`testpaths = ["tests"]`), so no lint or test gate applies to it; its gate is the byte comparison below.

- [ ] **Step 1: Write `design/review-kit/m2/reference.py`** with exactly this content:

```python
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
```


- [ ] **Step 2: Write `design/review-kit/m2/closed_forms.py`** with exactly this content:

```python
"""Closed forms for the M2 physics review (hbar = m_e = 1). Independent of quviz and of reference.py."""

import math

import numpy as np
from scipy.integrate import quad
from scipy.optimize import brentq
from scipy.special import eval_hermite, erfc


def infinite_well(n, width):
    return (n * math.pi / width) ** 2 / 2


def infinite_well_discrete(n, width, dx):
    """Exact spectrum of the three-point matrix: (2/dx^2) sin^2(n pi dx / 2L)."""
    return 2 / dx**2 * math.sin(n * math.pi * dx / (2 * width)) ** 2


def harmonic(n, omega=1.0):
    return (n + 0.5) * omega


def hermite_function(n, x, omega=1.0):
    """(-1)^n times the normalised Hermite function: first lobe from the left positive."""
    xi = math.sqrt(omega) * np.asarray(x)
    norm = (omega / math.pi) ** 0.25 / math.sqrt(2.0**n * math.factorial(n))
    return (-1) ** n * norm * eval_hermite(n, xi) * np.exp(-(xi**2) / 2)


def harmonic_turning_point(n, omega=1.0):
    return math.sqrt((2 * n + 1) / omega)


def harmonic_forbidden(n, omega=1.0):
    """Probability beyond both classical turning points, by quadrature of the Hermite function."""
    xt = harmonic_turning_point(n, omega)
    return 2 * quad(lambda x: hermite_function(n, x, omega) ** 2, xt, np.inf, limit=200)[0]


def finite_well(depth, half_width=1.0):
    """Bound levels (E, parity, P outside |x| < a, 1/kappa) of V = -depth on |x| < a."""
    z0 = half_width * math.sqrt(2 * depth)
    levels = []
    for j in range(math.ceil(2 * z0 / math.pi)):
        lo, hi = j * math.pi / 2 + 1e-12, min((j + 1) * math.pi / 2, z0) - 1e-12

        def f(z, j=j):
            tail = math.sqrt(max(z0**2 - z**2, 0.0))
            return z * math.tan(z) - tail if j % 2 == 0 else -z / math.tan(z) - tail

        z = brentq(f, lo, hi, xtol=1e-15)
        k, energy = z / half_width, z**2 / (2 * half_width**2) - depth
        kappa = math.sqrt(-2 * energy)
        trig = math.cos(k * half_width) if j % 2 == 0 else math.sin(k * half_width)
        sign = 1 if j % 2 == 0 else -1
        inside = half_width + sign * math.sin(2 * k * half_width) / (2 * k)
        levels.append((energy, "even" if j % 2 == 0 else "odd", trig**2 / kappa / (inside + trig**2 / kappa), 1 / kappa))
    return levels


def double_well(depth, width, separation, count):
    """Levels of V = -depth on b/2 < |x| < b/2 + width: cosh/sinh in the barrier, psi' + kappa psi = 0 outside."""

    def mismatch(energy, parity):
        k, kappa = math.sqrt(2 * (energy + depth)), math.sqrt(-2 * energy)
        t = math.tanh(kappa * separation / 2)
        psi, slope = (1.0, kappa * t) if parity == "even" else (t, kappa)  # divided by cosh(kappa b/2)
        end, end_slope = psi * math.cos(k * width) + slope / k * math.sin(k * width), -psi * k * math.sin(k * width) + slope * math.cos(k * width)
        return end_slope + kappa * end

    grid = np.linspace(-depth + 1e-9, -1e-9, 20001)
    roots = []
    for parity in ("even", "odd"):
        values = [mismatch(e, parity) for e in grid]
        roots += [brentq(mismatch, grid[i], grid[i + 1], args=(parity,), xtol=1e-15)
                  for i in range(len(grid) - 1) if values[i] * values[i + 1] < 0]
    return sorted(roots)[:count]


def barrier_transmission(energy, height, width):
    if energy <= 0:
        return 0.0
    if abs(energy - height) < 1e-12:
        return 1 / (1 + height * width**2 / 2)
    if energy < height:
        kappa = math.sqrt(2 * (height - energy))
        return 1 / (1 + height**2 * math.sinh(kappa * width) ** 2 / (4 * energy * (height - energy)))
    q = math.sqrt(2 * (energy - height))
    return 1 / (1 + height**2 * math.sin(q * width) ** 2 / (4 * energy * (energy - height)))


def momentum_averaged_transmission(k0, sigma_k, height, width):
    """Average of T(k^2/2) over the Gaussian |phi(k)|^2 (mean k0, std sigma_k), k > 0 only."""
    density = lambda k: math.exp(-((k - k0) ** 2) / (2 * sigma_k**2)) / math.sqrt(2 * math.pi * sigma_k**2)
    edge = math.sqrt(2 * height)
    lo, hi = max(1e-12, k0 - 12 * sigma_k), k0 + 12 * sigma_k
    points = [edge] if lo < edge < hi else None
    return quad(lambda k: density(k) * barrier_transmission(k * k / 2, height, width), lo, hi, points=points, limit=400)[0]


def free_gaussian_mean(x0, k0, t):
    return x0 + k0 * t


def free_gaussian_width(sigma0, t):
    return sigma0 * math.sqrt(1 + (t / (2 * sigma0**2)) ** 2)


def coherent_mean(x0, omega, t):
    return x0 * math.cos(omega * t)


def ring_energy(m):
    return m * m / 2


def ring_current(m):
    return m / (2 * math.pi)


def ring_discrete(m, points):
    """Three-point energy (2/dx^2) sin^2(m dx/2) and edge current sin(m dx)/(2 pi dx) on 2 pi / points."""
    dx = 2 * math.pi / points
    return 2 / dx**2 * math.sin(m * dx / 2) ** 2, math.sin(m * dx) / (2 * math.pi * dx)


def two_level_right(t, delta_e, c):
    return 0.5 + c * math.cos(delta_e * t)


def group_velocity(k, dx):
    """Group velocity of the three-point dispersion E = (1 - cos k dx)/dx^2."""
    return math.sin(k * dx) / dx


def strang_frequency(dt, omega=1.0):
    """Effective frequency of Strang splitting on the harmonic oscillator: cos(w dt) = 1 - (omega dt)^2/2."""
    return math.acos(1 - (omega * dt) ** 2 / 2) / dt


def erfc_one():
    return erfc(1.0)
```

- [ ] **Step 3: Write `design/review-kit/m2/run_kit.py`** with exactly this content:

```python
"""Recompute kit K11-K17 for the Part II physics review (spec §4.5). It never imports quviz.

Run from the repository root:

    uv run --locked --no-sync python -B design/review-kit/m2/run_kit.py            # every section
    uv run --locked --no-sync python -B design/review-kit/m2/run_kit.py K13        # one section

The full output must equal design/review-kit/m2/expected.txt byte for byte. Round-off quantities are
printed as pass/fail against a stated bound, never as raw digits, so the output is stable.
"""

import math
import sys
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
        print(f"  dx={dx}: N={len(x)} levels={count} E1={w[0]:.6f} E2={w[1]:.6f} "
              f"E1 rel err={(w[0] - exact[0]) / exact[0]:.4e} discrete spectrum within 1e-12: {same}")
    x = R.interior(-1, 1, 0.25)
    w, u = R.eigen(x, 0.25, 0 * x, 7)
    sine = np.sin(7 * np.pi * (x + 1) / 2)
    sine = sine / np.sqrt(np.sum(sine**2) * 0.25) * np.sign(sine[0])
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
    print(f"  box 10 dx 0.02: E={fmt(w)}")
    print(f"  box 10 dx 0.02: p={fmt(order, 4)}")
    print(f"  box 10 dx 0.02: grid error law -(dx^2/32)(2n^2+2n+1) matches E - (n + 1/2) within 1 %: "
          f"{bool(np.all(np.abs((w - (np.arange(12) + 0.5)) / law - 1) < 0.01))}")
    for n in range(4):
        xt = C.harmonic_turning_point(n)
        outside = R.overlap(x, 0.02, -np.inf, -xt) + R.overlap(x, 0.02, xt, np.inf)
        kinetic = w[n] - float(np.sum(0.5 * x**2 * u[n] ** 2) * 0.02)
        sign_ok = bool(np.max(np.abs(u[n] - C.hermite_function(n, x))) < 1e-3)
        print(f"  n={n}: turning point {xt:.4f} forbidden lab={float(np.sum(outside * u[n] ** 2) * 0.02):.5f} "
              f"closed={C.harmonic_forbidden(n):.5f} <T>={kinetic:.4f} = E/2 {w[n] / 2:.4f} (-1)^n Hermite sign: {sign_ok}")
    print(f"  erfc(1)={C.erfc_one():.6f}")
    xs = R.interior(-400, 400, 0.05)
    vs = -1 / np.sqrt(xs**2 + 1)
    ws, us = R.eigen(xs, 0.05, vs, 6)
    kinetic = [ws[k] - float(np.sum(vs * us[k] ** 2) * 0.05) for k in range(6)]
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
        print(f"  V0={depth} box {half}: E={fmt(e)} bound={bound} p(bound)={fmt(order[:bound], 3)}")
        print(f"     P_out={fmt([float(np.sum(outside * u[k] ** 2) * 0.005) for k in range(bound)], 5)} "
              f"err vs root={fmt([e[k] - levels[k][0] for k in range(bound)], 7)} grid est={fmt(grid[:bound], 7)} box flag={flags}")
    e, _, _, order = R.ladder(-8, 8, 0.005, lambda x, dx: np.where(np.abs(x) < 1 - 1e-12, -10.0, 0.0), 3)
    roots = [level[0] for level in C.finite_well(10)]
    print(f"  one-sided point sampling V0=10 box 8: err={fmt([e[k] - roots[k] for k in range(3)], 5)} p={fmt(order, 3)}")


def k14():
    """Chapter 15: well superposition, free packet, coherent state (CN, 10 steps per frame)."""
    print("K14 chapter 15: beats, free packet, diagnostics, coherent state")
    dx = 1 / 128
    x = R.interior(-1, 1, dx)
    w, u = R.eigen(x, dx, 0 * x, 3)
    run = R.crank_nicolson(x, dx, 0 * x, (u[0] + u[1]) / math.sqrt(2), 3.4 / 3600, 30)
    xm = np.array(run["mean_x"])
    print(f"  well 1+2: <x>(0)={xm[0]:.6f} amplitude={np.max(np.abs(xm)):.6f} 32/(9 pi^2)={32 / (9 * math.pi**2):.6f} "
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
            print(f"  free k={k0} dx={h}: <x>(12)={xm[-1]:.4f} exact={C.free_gaussian_mean(-10, k0, 12):.1f} "
                  f"sigma(12)={sigma:.4f} exact={C.free_gaussian_width(2, 12):.4f} <x>(8)={xm[80]:.4f} "
                  f"lag(8)={C.free_gaussian_mean(-10, k0, 8) - xm[80]:.4f} k*dx={k0 * h:.2f} v_g={C.group_velocity(k0, h):.4f} "
                  f"first edge frame={first} max edge={edge.max():.2e}")
            if (k0, h) == (2, 0.05):
                below = max(max(run["norm"]), max(run["drift"]), max(run["residual"])) < 1e-11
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
    w, _ = R.eigen(x, 0.005, well(10)(x, 0.005), 3)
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
        print(f"  tunnelling b={b}: c={c:.5f} P_R(0)={right[0]:.5f} max={right.max():.5f} at frame {peak} "
              f"(t={times[peak]:.4f}) P_R(40)={right[-1]:.5f} two-level within 1e-5: {bool(np.max(np.abs(right - two)) < 1e-5)} "
              f"flux identity within 1e-11: {bool(np.max(np.abs(right - right[0] - flux)) < 1e-11)}")
        if b == 0.5:
            plain = R.crank_nicolson(x, 0.005, v, (u[0] + u[1]) / math.sqrt(2), 40 / 4080, 34, cut=0.0, shift=False)
            print(f"     max|P_R - two-level|: CN on H - E_ref {np.max(np.abs(right - two)):.1e}, "
                  f"CN on H itself {np.max(np.abs(np.array(plain['p_right']) - two)):.1e}")


def k16():
    """Chapter 17: barrier of height 1, box [-90, 90], dx 0.05, sigma0 5, x0 -25."""
    print("K16 chapter 17: barrier scattering")
    x = R.interior(-90, 90, 0.05)
    for energy, width in ((0.5, 1), (0.5, 2), (1, 1), (2, 1)):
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
        print(f"  eps0={energy} w={width}: k0={k0:.4f} T={duration:.4f} steps/frame={substeps} P_R(T)={right[-1]:.5f} "
              f"P_L(T)={left:.5f} Phi(T)={flux[-1]:.5f} Tbar={average:.5f} T(eps0)={plane:.5f} Tbar/T(eps0)-1={average / plane - 1:+.4f}"
              f" |P_R-Tbar|={abs(right[-1] - average):.1e} flux identity within 1e-11: {bool(np.max(np.abs(right - right[0] - flux)) < 1e-11)}"
              f" edge below 1e-6: {max(run['edge']) < 1e-6}")
        if (energy, width) == (0.5, 1):
            print(f"     t at frame 60={60 * duration / 120:.4f} half de Broglie wavelength pi/k0={math.pi / k0:.4f}")


def k17():
    """Chapter 18: ring, periodic packet, CN versus Strang splitting on the coherent state."""
    print("K17 chapter 18: ring, wrap-around, CN versus split operator")
    for m in range(4):
        energy, current = C.ring_discrete(m, 64)
        print(f"  ring N=64 m={m}: E={energy:.6f} (m^2/2={C.ring_energy(m):.1f}) j={current:.6f} (m/2pi={C.ring_current(m):.6f})"
              + (f" rel E={energy / C.ring_energy(m) - 1:+.4%} rel j={current / C.ring_current(m) - 1:+.4%}" if m else ""))
    x = -40 + 0.2 * np.arange(400)
    for k0 in (2, 4):
        run = R.strang(x, 0.2, 0 * x, R.gaussian(x, 0.2, -10, 2, k0), 0.05, 2)
        rho = np.abs(run["psi"][-1]) ** 2
        sigma = C.free_gaussian_width(2, 12)
        images = sum(np.exp(-((x + 80 * j - C.free_gaussian_mean(-10, k0, 12)) ** 2) / (2 * sigma**2)) for j in range(-3, 4))
        l2 = math.sqrt(float(np.sum((rho - images / (math.sqrt(2 * math.pi) * sigma)) ** 2) * 0.2))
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
        print(f"  coherent split {substeps} step/frame: energy wobble={wobble[substeps]:.4e} Ha "
              f"relative={wobble[substeps] / run['e0']:.3e} max dev={np.max(np.abs(mean - 3 * np.cos(times))):.4e}")
    dt = math.pi / 30
    print(f"  wobble ratio 1:10 steps={wobble[1] / wobble[10]:.2f} omega_eff(dt=pi/30)={C.strang_frequency(dt):.6f} "
          f"rel={C.strang_frequency(dt) - 1:.3e} dt^2/24={dt * dt / 24:.3e}")


SECTIONS = {"K11": k11, "K12": k12, "K13": k13, "K14": k14, "K15": k15, "K16": k16, "K17": k17}

if __name__ == "__main__":
    sys.stdout.reconfigure(newline="\n")  # the same bytes on every platform
    for name in sys.argv[1:] or SECTIONS:
        SECTIONS[name]()
```

- [ ] **Step 4: Write `design/review-kit/m2/expected.txt`** with exactly this content (it ends with a newline):

```text
K11 chapter 12: infinite well, width 2 bohr
  dx=0.25: N=7 levels=7 E1=1.217927 E2=4.686292 E1 rel err=-1.2785e-02 discrete spectrum within 1e-12: True
  dx=0.125: N=15 levels=8 E1=1.229742 E2=4.871710 E1 rel err=-3.2086e-03 discrete spectrum within 1e-12: True
  dx=0.0625: N=31 levels=8 E1=1.232710 E2=4.918968 E1 rel err=-8.0293e-04 discrete spectrum within 1e-12: True
  dx=0.03125: N=63 levels=8 E1=1.233453 E2=4.930840 E1 rel err=-2.0078e-04 discrete spectrum within 1e-12: True
  dx=0.015625: N=127 levels=8 E1=1.233639 E2=4.933811 E1 rel err=-5.0198e-05 discrete spectrum within 1e-12: True
  dx=0.25 E=[1.217927, 4.686292, 9.877065, 16.000000, 22.122935, 27.313708, 30.782073]
  dx=0.25 continuum=[1.233701, 4.934802, 11.103305, 19.739209, 30.842514, 44.413220, 60.451327]
  dx=0.25 top state equals the sampled sine within 1e-12: True; all E below 2/dx^2 = 32.0: True
  dx=0.25 points per half-wavelength=[8.05, 4.10, 2.83, 2.22, 1.89, 1.70, 1.60]
  ladder dx=0.03125/0.015625/0.0078125: level-0 p=1.9999 true err=-2.4770e-04 Richardson estimate=-2.4770e-04; all 8 errors negative: True
K12 chapter 13: harmonic oscillator, omega 1
  box 10 dx 0.02: E=[0.499987, 1.499937, 2.499837, 3.499687, 4.499487, 5.499237, 6.498937, 7.498587, 8.498187, 9.497737, 10.497237, 11.496687]
  box 10 dx 0.02: p=[2.0000, 2.0001, 2.0001, 2.0001, 2.0002, 2.0002, 2.0002, 2.0003, 2.0003, 2.0003, 2.0004, 2.0004]
  box 10 dx 0.02: grid error law -(dx^2/32)(2n^2+2n+1) matches E - (n + 1/2) within 1 %: True
  n=0: turning point 1.0000 forbidden lab=0.15732 closed=0.15730 <T>=0.2500 = E/2 0.2500 (-1)^n Hermite sign: True
  n=1: turning point 1.7321 forbidden lab=0.11159 closed=0.11161 <T>=0.7500 = E/2 0.7500 (-1)^n Hermite sign: True
  n=2: turning point 2.2361 forbidden lab=0.09505 closed=0.09507 <T>=1.2500 = E/2 1.2499 (-1)^n Hermite sign: True
  n=3: turning point 2.6458 forbidden lab=0.08544 closed=0.08548 <T>=1.7500 = E/2 1.7498 (-1)^n Hermite sign: True
  erfc(1)=0.157299
  soft Coulomb -1/sqrt(x^2+1), box 400, dx 0.05, nodes 1..5: E=[-0.2749, -0.1515, -0.0927, -0.0635, -0.0455] <T>=[0.1525, 0.1007, 0.0709, 0.0505, 0.0383]
  box 3 dx 0.02: E=[0.500379, 1.506019, 2.540952, 3.663814, 4.953318, 6.471641] actual err=[0.000379, 0.006019, 0.040952, 0.163814, 0.453318, 0.971641]
  box 3 dx 0.4 n=0: actual=-4.5965e-03 grid=-5.0014e-03 box=+3.9192e-04 grid+box=-4.6095e-03 residual=-1.3e-05
  box 3 dx 0.4 n=1: actual=-1.9426e-02 grid=-2.5643e-02 box=+6.0975e-03 grid+box=-1.9546e-02 residual=-1.2e-04
  box 3 dx 0.4 n=2: actual=-3.0979e-02 grid=-7.2599e-02 box=+4.1140e-02 grid+box=-3.1460e-02 residual=-4.8e-04
  box 3 dx 0.4 n=3: actual=-1.2302e-03 grid=-1.6631e-01 box=+1.6379e-01 grid+box=-2.5225e-03 residual=-1.3e-03
K13 chapter 14: finite well, half-width 1 bohr, dx 0.005
  closed V0=0.5: 1 bound: E=-0.226877 even P_out=0.32639 1/kappa=1.4845
  closed V0=10: 3 bound: E=-9.180260 even P_out=0.01551 1/kappa=0.2334; E=-6.779060 odd P_out=0.06879 1/kappa=0.2716; E=-3.054234 even P_out=0.20008 1/kappa=0.4046
  closed V0=20: 5 bound: E=-19.082130 even P_out=0.00639 1/kappa=0.1619; E=-16.353799 odd P_out=0.02713 1/kappa=0.1749; E=-11.907849 even P_out=0.06881 1/kappa=0.2049; E=-5.997840 odd P_out=0.15685 1/kappa=0.2887; E=-0.027417 even P_out=0.80915 1/kappa=4.2705
  single-well width 1 depth 10 (for chapter 16): E0=-7.7050 kappa=3.9256
  V0=10 box 8: E=[-9.180244, -6.779036, -3.054300, 0.078313, 0.102139, 0.308547] bound=3 p(bound)=[2.000, 2.000, 2.000]
     P_out=[0.01551, 0.06880, 0.20008] err vs root=[0.0000155, 0.0000243, -0.0000667] grid est=[0.0000155, 0.0000243, -0.0000667] box flag=[False, False, False]
  V0=0.5 box 32: E=[-0.226876, 0.004656, 0.005350, 0.018636] bound=1 p(bound)=[2.001]
     P_out=[0.32639] err vs root=[0.0000003] grid est=[0.0000003] box flag=[False]
  V0=0.5 box 8: E=[-0.226852, 0.068036, 0.114753, 0.278347] bound=1 p(bound)=[2.000]
     P_out=[0.32609] err vs root=[0.0000241] grid est=[0.0000003] box flag=[True]
  V0=20 box 8: E=[-19.082102, -16.353735, -11.907871, -5.998238, -0.023730, 0.100449, 0.169087, 0.400953] bound=5 p(bound)=[2.000, 2.000, 2.001, 2.000, 2.002]
     P_out=[0.00639, 0.02714, 0.06882, 0.15685, 0.78065] err vs root=[0.0000275, 0.0000638, -0.0000216, -0.0003987, 0.0036868] grid est=[0.0000275, 0.0000638, -0.0000216, -0.0003987, -0.0003557] box flag=[False, False, False, False, True]
  V0=20 box 32: E=[-19.082102, -16.353735, -11.907871, -5.998238, -0.027728, 0.005133, 0.006527, 0.020531] bound=5 p(bound)=[2.000, 2.000, 2.001, 2.000, 2.003]
     P_out=[0.00639, 0.02714, 0.06882, 0.15685, 0.80827] err vs root=[0.0000275, 0.0000638, -0.0000216, -0.0003987, -0.0003105] grid est=[0.0000275, 0.0000638, -0.0000216, -0.0003987, -0.0003107] box flag=[False, False, False, False, False]
  one-sided point sampling V0=10 box 8: err=[0.00331, 0.01261, 0.02456] p=[0.997, 0.995, 0.993]
K14 chapter 15: beats, free packet, diagnostics, coherent state
  well 1+2: <x>(0)=-0.360253 amplitude=0.360253 32/(9 pi^2)=0.360253 grid period=1.6978 continuum period=1.6977
  well 1: density change below 1e-10: True; well 1+3: max|<x>| below 1e-10: True
  free k=2 dx=0.2: <x>(12)=13.3359 exact=14.0 sigma(12)=3.4085 exact=3.6056 <x>(8)=5.5573 lag(8)=0.4427 k*dx=0.40 v_g=1.9471 first edge frame=None max edge=3.47e-12
  free k=2 dx=0.1: <x>(12)=13.8328 exact=14.0 sigma(12)=3.5552 exact=3.6056 <x>(8)=5.8886 lag(8)=0.1114 k*dx=0.20 v_g=1.9867 first edge frame=None max edge=1.62e-10
  free k=2 dx=0.05: <x>(12)=13.9581 exact=14.0 sigma(12)=3.5929 exact=3.6056 <x>(8)=5.9721 lag(8)=0.0279 k*dx=0.10 v_g=1.9967 first edge frame=None max edge=3.93e-10
     diagnostics: norm, energy drift and continuity all below 1e-11: True
  free k=4 dx=0.2: <x>(12)=32.9744 exact=38.0 sigma(12)=2.8602 exact=3.6056 <x>(8)=18.6583 lag(8)=3.3417 k*dx=0.80 v_g=3.5868 first edge frame=95 max edge=1.49e-01
     same grid, exact in time (expm_multiply): lag(8)=3.3416; norm and energy below 1e-11: True
  free k=4 dx=0.1: <x>(12)=36.1078 exact=38.0 sigma(12)=2.6964 exact=3.6056 <x>(8)=21.1435 lag(8)=0.8565 k*dx=0.40 v_g=3.8942 first edge frame=85 max edge=5.61e-01
  free k=4 dx=0.05: <x>(12)=36.5763 exact=38.0 sigma(12)=2.5138 exact=3.6056 <x>(8)=21.7844 lag(8)=0.2156 k*dx=0.20 v_g=3.9734 first edge frame=82 max edge=6.33e-01
  coherent CN 10 steps/frame: max|<x> - 3 cos t|=0.0067 <x>(4 pi)=3.0000
K15 chapter 16: double well
  b=0.5: roots=[-7.874581, -7.539651, -2.342500, -1.006891] grid=[-7.874527, -7.539588, -2.342543, -1.006954] dE root=0.3349295 grid=0.3349389 period 2 pi/dE=18.76
  b=1.0: roots=[-7.728532, -7.681428, -2.059016, -1.592944] grid=[-7.728474, -7.681367, -2.059055, -1.592988] dE root=0.0471037 grid=0.0471069 period 2 pi/dE=133.39
  b=1.5: roots=[-7.708316, -7.701699, -1.942058, -1.769707] grid=[-7.708256, -7.701639, -1.942097, -1.769747] dE root=0.0066167 grid=0.0066174 period 2 pi/dE=949.60
  ratios 7.110 7.119 e^(kappa/2)=7.119 kappa=3.9256
  b=0 is the finite well V0=10: [-9.180244, -6.779036, -3.054300] vs roots [-9.180260, -6.779060, -3.054234]
  tunnelling b=0.5: c=-0.49322 P_R(0)=0.00678 max=0.99316 at frame 28 (t=9.3333) P_R(40)=0.16757 two-level within 1e-5: True flux identity within 1e-11: True
     max|P_R - two-level|: CN on H - E_ref 1.2e-06, CN on H itself 7.8e-03
  tunnelling b=1.0: c=-0.49921 P_R(0)=0.00079 max=0.65394 at frame 120 (t=40.0000) P_R(40)=0.65394 two-level within 1e-5: True flux identity within 1e-11: True
  tunnelling b=1.5: c=-0.49989 P_R(0)=0.00011 max=0.01752 at frame 120 (t=40.0000) P_R(40)=0.01752 two-level within 1e-5: True flux identity within 1e-11: True
K16 chapter 17: barrier scattering
  eps0=0.5 w=1: k0=1.0000 T=55.0000 steps/frame=23 P_R(T)=0.41974 P_L(T)=0.58024 Phi(T)=0.41974 Tbar=0.41976 T(eps0)=0.41997 Tbar/T(eps0)-1=-0.0005 |P_R-Tbar|=1.1e-05 flux identity within 1e-11: True edge below 1e-6: True
     t at frame 60=27.5000 half de Broglie wavelength pi/k0=3.1416
  eps0=0.5 w=2: k0=1.0000 T=55.0000 steps/frame=23 P_R(T)=0.07597 P_L(T)=0.92403 Phi(T)=0.07597 Tbar=0.07597 T(eps0)=0.07065 Tbar/T(eps0)-1=+0.0753 |P_R-Tbar|=1.4e-06 flux identity within 1e-11: True edge below 1e-6: True
  eps0=1 w=1: k0=1.4142 T=38.8909 steps/frame=17 P_R(T)=0.66459 P_L(T)=0.33541 Phi(T)=0.66458 Tbar=0.66447 T(eps0)=0.66667 Tbar/T(eps0)-1=-0.0033 |P_R-Tbar|=1.2e-04 flux identity within 1e-11: True edge below 1e-6: True
  eps0=2 w=1: k0=2.0000 T=27.5000 steps/frame=12 P_R(T)=0.88938 P_L(T)=0.11062 Phi(T)=0.88938 Tbar=0.88923 T(eps0)=0.89130 Tbar/T(eps0)-1=-0.0023 |P_R-Tbar|=1.5e-04 flux identity within 1e-11: True edge below 1e-6: True
K17 chapter 18: ring, wrap-around, CN versus split operator
  ring N=64 m=0: E=0.000000 (m^2/2=0.0) j=0.000000 (m/2pi=0.000000)
  ring N=64 m=1: E=0.499599 (m^2/2=0.5) j=0.158899 (m/2pi=0.159155) rel E=-0.0803% rel j=-0.1606%
  ring N=64 m=2: E=1.993583 (m^2/2=2.0) j=0.316269 (m/2pi=0.318310) rel E=-0.3209% rel j=-0.6413%
  ring N=64 m=3: E=4.467565 (m^2/2=4.5) j=0.470592 (m/2pi=0.477465) rel E=-0.7208% rel j=-1.4395%
  ring packet k=2: circular centroid(12)=14.000 linear mean=14.000 L2 to periodised Gaussian below 1e-9: True
  ring packet k=4: circular centroid(12)=38.000 linear mean=14.073 L2 to periodised Gaussian below 1e-9: True
  coherent CN 1 step/frame: max dev=0.4151 <x>(4 pi)=2.8883 norm and energy below 1e-13: True 3 dH dt/2=0.333
  coherent CN 1 step/frame on H itself (no E_ref): max dev=2.4929 <x>(4 pi)=1.3070
  coherent, same grid exact in time: max dev=0.0023
  coherent split 1 step/frame: energy wobble=1.2335e-02 Ha relative=2.467e-03 max dev=1.5147e-02
  coherent split 10 step/frame: energy wobble=1.2337e-04 Ha relative=2.467e-05 max dev=1.5133e-04
  wobble ratio 1:10 steps=99.98 omega_eff(dt=pi/30)=1.000457 rel=4.575e-04 dt^2/24=4.569e-04
```

These lines were produced by running the kit during planning (2026-09-26, numpy 2.5.2, scipy 1.18.1, the locked environment). They agree with spec §6 except where the spec itself asks for a re-pin or is in error:
- the free-packet ⟨x⟩(12) values are the E_ref-shifted ones (13.3359 / 13.8328 / 13.9581, spec: "移位后重钉");
- the ring's discrete current for m = 1 is 0.16 % below m/2π (the spec §6 ring row prints −0.08 %, which is the relative error of the *energy*; see "Contract questions" CQ-5).

- [ ] **Step 5: Run the kit and compare byte for byte, twice.**

Run: `uv run --locked --no-sync python -B design/review-kit/m2/run_kit.py > /tmp/kit-run-1.txt && uv run --locked --no-sync python -B design/review-kit/m2/run_kit.py | cmp - design/review-kit/m2/expected.txt && cmp /tmp/kit-run-1.txt design/review-kit/m2/expected.txt && echo KIT-EXACT`
Expected: `KIT-EXACT` (about 20 s per run). Any difference means the environment differs from the locked one: stop and report the differing lines; do not edit `expected.txt` to match.

- [ ] **Step 6: Run one section on its own** (the chapter tasks do this).

Run: `uv run --locked --no-sync python -B design/review-kit/m2/run_kit.py K16 | head -1`
Expected: `K16 chapter 17: barrier scattering`

- [ ] **Step 7: Prove the kit does not import quviz.**

Run: `grep -n "quviz" design/review-kit/m2/*.py`
Expected: exactly three lines, all docstring text: `reference.py:1:"""Independent numpy reference for the M2 physics review. It never imports quviz.`, `closed_forms.py:1:"""Closed forms for the M2 physics review (hbar = m_e = 1). Independent of quviz and of reference.py."""` and `run_kit.py:1:"""Recompute kit K11-K17 for the Part II physics review (spec §4.5). It never imports quviz.`

- [ ] **Step 8: Commit.** Nothing under `src/`, `tests/` or `docs/` changed, so the Python gate is unchanged; `git status --short` must list only the four new files.

```bash
git add design/review-kit/m2/reference.py design/review-kit/m2/closed_forms.py design/review-kit/m2/run_kit.py design/review-kit/m2/expected.txt
git commit -m "docs(review-kit): add the independent M2 review kit K11-K17 with its expected output" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

---

### Task E0.2: Drafts checker for chapters 12–18

Complexity: mechanical

**Files:**
- Create: `design/drafts/check_drafts.py`

**Interfaces:**
- Consumes: from `tests/test_textbook.py` (as it is on the round-1 base): `DEVELOPER_JARGON`, `HTML_TAG_LOOKALIKE`, `LEARNER_TAIL`, `QUESTION`, `_integer`, `_level_two_ids`, `figures_in`; from `tests/test_docs_integrity.py`: `INLINE_MATH`, `TABLE_ROW`, `control_byte_violations`, `corpus_orphan_patterns`, `orphan_fragment_violations`.
- Produces: `uv run --locked --no-sync python -B design/drafts/check_drafts.py [<file name> …]`, printing `OK <name> (<n> lines, <m> x 【待复核】)` plus each figure's caption literals, or `FAIL <name>` and one `  - <problem>` line per problem, exit 1. Tasks E0.3–E0.9 must end with an `OK` line. The `CHAPTERS` dict inside it is the registry of H1s, section ids and figure deep links that Task E2 copies into `tests/test_textbook.py`.

The drafts live outside `docs/` in round 1, so none of the textbook gates can see them. This checker applies the same rules now so that moving the drafts in round 2 is mechanical. Its deep-link check is a mirror of the contract's static catalogue; in round 2 the real `quviz.lab1d.catalog` replaces it (Task E1).

- [ ] **Step 1: Write `design/drafts/check_drafts.py`** with exactly this content:

```python
"""Round-1 gate for the Part II drafts in design/drafts/textbook/ (chapters 12-18).

The drafts are not under docs/ yet, so tests/test_textbook.py and tests/test_docs_integrity.py
cannot see them. This script applies the same page rules (imported from those modules, not
copied), the Part II caption-number rule, and a mirror of the 1D deep-link grammar and static
catalogue of design/plans/2026-09-26-contracts.md. In round 2 the drafts move into docs/textbook/
and tests/test_textbook.py checks them against the real quviz.lab1d catalogue instead.

    uv run --locked --no-sync python -B design/drafts/check_drafts.py                  # every draft present
    uv run --locked --no-sync python -B design/drafts/check_drafts.py 12-grid-infinite-well.md

Prints one OK line (with the caption literals) per clean draft; exits 1 on any problem.
"""

import re
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[2]
DRAFTS = ROOT / "design" / "drafts" / "textbook"
TEXTBOOK = ROOT / "docs" / "textbook"
sys.path.insert(0, str(ROOT / "tests"))

from test_docs_integrity import (  # noqa: E402
    INLINE_MATH,
    TABLE_ROW,
    control_byte_violations,
    corpus_orphan_patterns,
    orphan_fragment_violations,
)
from test_textbook import (  # noqa: E402
    DEVELOPER_JARGON,
    HTML_TAG_LOOKALIKE,
    LEARNER_TAIL,
    QUESTION,
    _integer,
    _level_two_ids,
    figures_in,
)

TAIL = list(LEARNER_TAIL)
CHAPTERS = {
    "12-grid-infinite-well.md": (
        "# 第 12 章 网格上的薛定谔方程：无限深势阱",
        ["goals", "one-dimension", "grid-matrix", "nodes", "sign-convention", "discrete-spectrum", "convergence", *TAIL],
        [
            "mode=lab1d&exp=infinite-well&width=2&dx=0.015625&level=0&view=levels&ov=ref",
            "mode=lab1d&exp=infinite-well&width=2&dx=0.25&level=6&view=state&ov=ref",
            "mode=lab1d&exp=infinite-well&width=2&dx=0.03125&level=0&view=convergence",
        ],
    ),
    "13-harmonic-oscillator.md": (
        "# 第 13 章 谐振子：网格误差与盒子误差",
        ["goals", "oscillator-levels", "turning-points", "computational-box", "grid-error", "error-budget", *TAIL],
        [
            "mode=lab1d&exp=harmonic-oscillator&omega=1&box=10&dx=0.02&level=0&view=levels&ov=ref,turning",
            "mode=lab1d&exp=harmonic-oscillator&omega=1&box=10&dx=0.02&level=0&view=state&ov=ref,forbidden",
            "mode=lab1d&exp=harmonic-oscillator&omega=1&box=3&dx=0.02&level=5&view=levels&ov=ref",
            "mode=lab1d&exp=harmonic-oscillator&omega=1&box=10&dx=0.02&level=11&view=convergence",
            "mode=lab1d&exp=harmonic-oscillator&omega=1&box=3&dx=0.4&level=3&view=budget",
        ],
    ),
    "14-finite-well.md": (
        "# 第 14 章 有限深势阱：禁区、盒态与跳变势",
        ["goals", "lower-the-walls", "counting-bound-states", "forbidden-region", "box-states", "near-threshold",
         "discontinuous-potential", *TAIL],
        [
            "mode=lab1d&exp=finite-well&depth=10&halfwidth=1&box=8&dx=0.005&level=2&view=levels&ov=ref,forbidden",
            "mode=lab1d&exp=finite-well&depth=0.5&halfwidth=1&box=32&dx=0.005&level=0&view=state&ov=ref,forbidden",
            "mode=lab1d&exp=finite-well&depth=20&halfwidth=1&box=8&dx=0.005&level=4&view=levels&ov=ref",
            "mode=lab1d&exp=finite-well&depth=10&halfwidth=1&box=8&dx=0.005&level=0&view=convergence&ov=point",
        ],
    ),
    "15-wave-packets.md": (
        "# 第 15 章 从定态到波包：拍频与 Crank–Nicolson",
        ["goals", "stationary-phase", "beats", "wave-packets", "crank-nicolson", "free-packet", "diagnostics",
         "dispersion", "coherent-state", *TAIL],
        [
            "mode=lab1d&exp=well-superposition&states=1-2&view=observable",
            "mode=lab1d&exp=free-packet&k=2&dx=0.05&frame=120&view=density&ov=ref,mean",
            "mode=lab1d&exp=free-packet&k=2&dx=0.05&frame=120&view=diagnostics",
            "mode=lab1d&exp=free-packet&k=4&dx=0.2&frame=80&view=density&ov=ref,mean",
            "mode=lab1d&exp=coherent-state&x0=3&scheme=crank-nicolson&substeps=10&view=observable",
        ],
    ),
    "16-double-well.md": (
        "# 第 16 章 双势阱：隧穿就是拍频",
        ["goals", "doublets", "splitting", "tunnelling-beat", "two-computations", "slow-not-absent", "hybrid-analogy",
         "energy-reference", *TAIL],
        [
            "mode=lab1d&exp=double-well&depth=10&sep=0.5&level=1&view=levels&ov=ref",
            "mode=lab1d&exp=double-well-tunnelling&sep=0.5&frame=28&view=density&ov=mean",
            "mode=lab1d&exp=double-well-tunnelling&sep=0.5&view=observable",
            "mode=lab1d&exp=double-well-tunnelling&sep=1.5&frame=120&view=density&ov=mean",
        ],
    ),
    "17-barrier-scattering.md": (
        "# 第 17 章 势垒散射：隧穿与动量平均",
        ["goals", "plane-wave-transmission", "packet-transmission", "momentum-average", "two-measurements",
         "over-barrier", "interference", "scattering-completion", *TAIL],
        [
            "mode=lab1d&exp=barrier&height=1&energy=0.5&width=1&frame=120&view=density&ov=mean",
            "mode=lab1d&exp=barrier&height=1&energy=0.5&width=2&view=observable",
            "mode=lab1d&exp=barrier&height=1&energy=2&width=1&frame=120&view=density&ov=mean",
            "mode=lab1d&exp=barrier&height=1&energy=0.5&width=1&frame=60&view=density",
        ],
    ),
    "18-periodic-split-operator.md": (
        "# 第 18 章 周期边界与分裂算符：怎样判断结果可信",
        ["goals", "ring", "degenerate-basis", "split-operator", "walls-and-wrap", "conservation-vs-accuracy",
         "checklist", "next", *TAIL],
        [
            "mode=lab1d&exp=ring&basis=complex&level=1&view=levels",
            "mode=lab1d&exp=free-packet&k=4&dx=0.05&frame=120&view=density&ov=ref",
            "mode=lab1d&exp=ring-packet&k=4&frame=120&view=density&ov=ref",
            "mode=lab1d&exp=coherent-state&x0=3&scheme=crank-nicolson&substeps=1&view=observable",
            "mode=lab1d&exp=coherent-state&x0=3&scheme=split-operator&substeps=1&view=diagnostics",
        ],
    ),
}

# Mirror of the contract catalogue: parameters (catalogue order, static values), kind, views, overlays.
STATIONARY_VIEWS = ("levels", "state", "convergence", "budget")
STATIONARY_OVERLAYS = ("ref", "grid", "turning", "forbidden")
EVOLUTION_VIEWS = ("density", "observable", "diagnostics")
CATALOGUE = {
    "infinite-well": ("stationary", {"width": ["2"], "dx": ["0.25", "0.125", "0.0625", "0.03125", "0.015625"]},
                      ("levels", "state", "convergence"), ("ref", "grid")),
    "harmonic-oscillator": ("stationary", {"omega": ["1"], "box": ["3", "10"], "dx": ["0.4", "0.1", "0.02"]},
                            STATIONARY_VIEWS, STATIONARY_OVERLAYS),
    "finite-well": ("stationary", {"depth": ["0.5", "10", "20"], "halfwidth": ["1"], "box": ["8", "32"], "dx": ["0.005"]},
                    STATIONARY_VIEWS, (*STATIONARY_OVERLAYS, "point")),
    "double-well": ("stationary", {"depth": ["10"], "sep": ["0.5", "1", "1.5"]}, STATIONARY_VIEWS, STATIONARY_OVERLAYS),
    "ring": ("stationary", {"basis": ["complex", "real"]}, ("levels", "state"), ("ref", "grid")),
    "well-superposition": ("evolution", {"states": ["1", "1-2", "1-3"]}, EVOLUTION_VIEWS, ("re", "im", "ref", "mean")),
    "free-packet": ("evolution", {"k": ["2", "4"], "dx": ["0.2", "0.1", "0.05"]}, EVOLUTION_VIEWS, ("re", "im", "ref", "mean")),
    "ring-packet": ("evolution", {"k": ["2", "4"]}, EVOLUTION_VIEWS, ("re", "im", "ref", "mean")),
    "coherent-state": ("evolution", {"x0": ["3"], "scheme": ["crank-nicolson", "split-operator"], "substeps": ["1", "10"]},
                       EVOLUTION_VIEWS, ("re", "im", "ref", "mean")),
    "barrier": ("evolution", {"height": ["1"], "energy": ["0.5", "1", "2"], "width": ["0.5", "1", "2"]},
                EVOLUTION_VIEWS, ("re", "im", "mean")),
    "double-well-tunnelling": ("evolution", {"sep": ["0.5", "1", "1.5"]}, EVOLUTION_VIEWS, ("re", "im", "mean")),
}
FINITE_WELL_BOUND = {"0.5": 1, "10": 3, "20": 5}  # ceil(2 z0 / pi), z0 = sqrt(2 V0) for half-width 1

ALLOWED_CITATIONS = {
    "[@griffiths2018qm, ch. 2 (pp. 25--90)]",
    "[@griffiths2018qm, ch. 4 (pp. 131--197)]",
    "[@griffiths2018qm, problem 4.49, eqs. (4.220)--(4.221), pp. 187--188]",
    "[@crank1947]",
    "[@feit1982-spectral]",
}
MINUS = "\N{MINUS SIGN}"
CAPTION_PREFIX = re.compile(r"^\*\*图 (?P<label>\d+\.\d+)\*\*")
CAPTION_MATH = re.compile(r"\$(?P<body>[^$]+)\$")
MATH_SCRIPT = re.compile(r"[_^](?:\{[^{}]*\}|\\[A-Za-z]+|.)")
CROSS_REFERENCE = re.compile(r"第 \d+ 章|图 \d+\.\d+")
NUMBER_LITERAL = re.compile(rf"(?<![0-9A-Za-z.])[{MINUS}+-]?[0-9]+(?:[.][0-9]+)?(?:e[{MINUS}+-]?[0-9]+)?(?: ?%)?")
LINK = re.compile(r"\]\((?P<target>[^)\s]+)\)")
CITATION = re.compile(r"(?<!\\)\[@[^\]]+\]")


def level_count(exp, values):
    if exp == "infinite-well":
        return min(8, round(2 / float(values["dx"])) - 1)
    if exp == "finite-well":
        return FINITE_WELL_BOUND[values["depth"]] + 3
    return {"harmonic-oscillator": 12, "double-well": 4, "ring": 7}[exp]


def deep_link_problems(link):
    pairs = [part.partition("=") for part in link.split("&")]
    if any(not sep or not key or not value for key, sep, value in pairs):
        return [f"malformed deep link {link!r}"]
    keys = [key for key, _, _ in pairs]
    state = {key: unquote(value) for key, _, value in pairs}
    if len(state) != len(keys) or state.get("mode") != "lab1d" or state.get("exp") not in CATALOGUE:
        return [f"{link!r}: duplicate keys, mode other than lab1d or unknown exp"]
    kind, parameters, views, overlays = CATALOGUE[state["exp"]]
    order = ["embed", "mode", "exp", *parameters, "level", "frame", "view", "ov"]
    if any(key not in order for key in keys) or keys != sorted(keys, key=order.index) or "embed" in keys:
        return [f"{link!r}: keys must be a subset of {order}, in that order, without embed"]
    problems = [f"{link!r}: {name} must be one of {values}" for name, values in parameters.items()
                if state.get(name) not in values]
    if problems:
        return problems
    if kind == "stationary":
        level = _integer(state.get("level", ""))
        if "frame" in state or level is None or not 0 <= level < level_count(state["exp"], state):
            problems.append(f"{link!r}: a stationary figure spells an exported level and no frame")
    elif "level" in state or ("frame" in state and _integer(state["frame"]) not in range(1, 121)):
        problems.append(f"{link!r}: an evolution figure spells frame=1..120 (or none for 0) and no level")
    if state.get("view") not in views:
        problems.append(f"{link!r}: view must be one of {views}")
    chosen = state["ov"].split(",") if "ov" in state else []
    if any(o not in overlays for o in chosen) or chosen != sorted(set(chosen), key=overlays.index):
        problems.append(f"{link!r}: ov must list overlays from {overlays} once, in that order")
    return problems


def caption_problems(label, caption):
    problems = []
    if not caption.startswith(f"**图 {label}**"):
        problems.append(f"caption must start with **图 {label}**")
    for span in CAPTION_MATH.finditer(caption):
        if re.search(r"[0-9]", MATH_SCRIPT.sub("", span.group("body"))):
            problems.append(f"图 {label}: digits in caption math {span.group(0)!r}; write numbers in plain text")
    text = CROSS_REFERENCE.sub("", CAPTION_MATH.sub("", CAPTION_PREFIX.sub("", caption)))
    return problems, NUMBER_LITERAL.findall(text)


def anchors_of(path):
    return set(re.findall(r"\{#([a-z0-9-]+)\}", path.read_text(encoding="utf-8")))


def link_problems(text):
    problems = []
    for match in LINK.finditer(text):
        target = match.group("target")
        if target.startswith(("http://", "https://", "#")):
            continue
        page, _, anchor = target.partition("#")
        candidates = [(TEXTBOOK / page), (DRAFTS / page)]
        found = next((c.resolve() for c in candidates if c.resolve().is_file()), None)
        if found is None:
            problems.append(f"link target {target!r} does not exist")
        elif anchor and found.suffix == ".md" and anchor not in anchors_of(found):
            problems.append(f"link anchor {target!r} does not exist")
    return problems


def check(name):
    h1, sections, links = CHAPTERS[name]
    path = DRAFTS / name
    data = path.read_bytes()
    text = data.decode("utf-8")
    lines = text.splitlines()
    problems = [f"byte {hit}" for hit in control_byte_violations(data)]
    problems += [f"LaTeX fragment {hit}" for hit in orphan_fragment_violations(data, corpus_orphan_patterns())]
    for number, line in enumerate(lines, 1):
        if TABLE_ROW.match(line) and any("|" in m.group("body") for m in INLINE_MATH.finditer(line.replace("\\|", ""))):
            problems.append(f"line {number}: raw | inside $...$ on a table row; write \\lvert...\\rvert")
        if HTML_TAG_LOOKALIKE.search(line):
            problems.append(f"line {number}: looks like raw HTML (write \\lt for <): {line.strip()[:60]!r}")
        if line.startswith(("???", "!!!")) and ("“" in line or "”" in line):
            problems.append(f"line {number}: typographic quotes in a ???/!!! title")
    if not lines or lines[0] != h1:
        problems.append(f"H1 must be exactly {h1!r}")
    ids, heading_problems = _level_two_ids(name, text)
    problems += heading_problems
    if ids != sections:
        problems.append(f"sections {ids} != {sections}")
    exercises = text.partition("{#exercises}")[2].partition("{#further-reading}")[0]
    if len(QUESTION.findall(exercises)) < 3:
        problems.append("needs at least three ??? question blocks under exercises")
    citations = CITATION.findall(text)
    if not citations:
        problems.append("cites nothing")
    problems += [f"citation {c!r} is not in the allowed list" for c in citations if c not in ALLOWED_CITATIONS]
    if match := DEVELOPER_JARGON.search(text):
        problems.append(f"developer jargon {match.group(0)!r}")
    if "详情面板" in text:
        problems.append("write 详情 tabs by name, never 详情面板")
    if not 120 <= len(lines) <= 240:
        problems.append(f"{len(lines)} lines; a chapter has 120-240")
    figures = figures_in(text)
    if [attrs.get("data-lab") for attrs, _ in figures] != links:
        problems.append(f"figures {[attrs.get('data-lab') for attrs, _ in figures]} != {links}")
    literals = {}
    number = name[:2]
    for index, (attrs, caption) in enumerate(figures, 1):
        if "quviz-figure" not in (attrs.get("class") or "").split() or "markdown" not in attrs:
            problems.append(f"figure {index}: needs class quviz-figure and the markdown attribute")
        problems += deep_link_problems(attrs.get("data-lab") or "")
        caption_issues, found = caption_problems(f"{number}.{index}", caption)
        problems += caption_issues
        literals[f"{number}.{index}"] = found
    problems += link_problems(text)
    return problems, literals, len(lines), text.count("【待复核】")


def main(names):
    failed = False
    for name in names:
        if not (DRAFTS / name).exists():
            print(f"MISSING {name}")
            failed = True
            continue
        problems, literals, count, pending = check(name)
        if problems:
            failed = True
            print(f"FAIL {name}")
            for problem in problems:
                print(f"  - {problem}")
        else:
            print(f"OK {name} ({count} lines, {pending} x 【待复核】)")
            for label, found in literals.items():
                print(f"  图 {label}: {' '.join(found)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    requested = sys.argv[1:] or [name for name in CHAPTERS if (DRAFTS / name).exists()]
    sys.exit(main(requested))
```

- [ ] **Step 2: Run it with no drafts present.**

Run: `uv run --locked --no-sync python -B design/drafts/check_drafts.py; echo "exit=$?"`
Expected: no `OK`/`FAIL` line (no draft exists yet) and `exit=0`.

- [ ] **Step 3: Prove it rejects a bad draft.** Create a throwaway file, run the checker on it, then delete it:

```bash
mkdir -p design/drafts/textbook
printf '# 第 12 章 错误的标题\n\n正文 $E<V_0$ 与 [@griffiths2018qm, p. 1]。\n' > design/drafts/textbook/12-grid-infinite-well.md
uv run --locked --no-sync python -B design/drafts/check_drafts.py 12-grid-infinite-well.md; echo "exit=$?"
rm design/drafts/textbook/12-grid-infinite-well.md
```

Expected: `FAIL 12-grid-infinite-well.md` followed by problem lines that include `looks like raw HTML`, `H1 must be exactly '# 第 12 章 网格上的薛定谔方程：无限深势阱'`, `citation '[@griffiths2018qm, p. 1]' is not in the allowed list`, `needs at least three ??? question blocks under exercises` and `lines; a chapter has 120-240`, then `exit=1`.

- [ ] **Step 4: Commit.**

```bash
git add design/drafts/check_drafts.py
git commit -m "docs(drafts): add the round-1 gate for the Part II chapter drafts" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

---

## Chapter drafts (Tasks E0.3–E0.9)

Each chapter task writes one file under `design/drafts/textbook/`. The Global Constraints hold, and so does everything in the task: the H1, the `##` ids in order, the figure blocks and captions verbatim, the misconception titles and exercise titles verbatim, and the exact body literals listed under "Body numbers". The prose between them is yours to write, as Chinese learner text in the voice of Part I (read `docs/textbook/09-superposition-time.md` and `docs/textbook/01-wavefunction.md` once for tone and markup). Every step of every chapter task is:

1. write the file to the chapter spec;
2. `uv run --locked --no-sync python -B design/drafts/check_drafts.py <file name>` until it prints `OK <file name>` and the printed caption literals equal the task's list;
3. run the task's kit section and compare every number in the chapter with it;
4. commit the one file.

### Task E0.3: Chapter 12 draft — 网格上的薛定谔方程：无限深势阱

Complexity: judgment

**Files:**
- Create: `design/drafts/textbook/12-grid-infinite-well.md`

**Interfaces:**
- Consumes: `design/drafts/check_drafts.py` (E0.2); kit section K11 (E0.1); Part I anchors `01-wavefunction.md#{born-rule,normalization,global-phase}`, `02-hydrogen-levels.md#{quantum-numbers,general-formula,energy-levels}`, `03-radial-nodes.md#radial-nodes`.
- Produces: anchors `12-grid-infinite-well.md#{goals,one-dimension,grid-matrix,nodes,sign-convention,discrete-spectrum,convergence,misconceptions,exercises,further-reading}` (chapters 13 and 14 link `#sign-convention` and `#convergence`); caption literals and prose literals that Task E2 registers.

- [ ] **Step 1: Write `design/drafts/textbook/12-grid-infinite-well.md`** to this spec.
  - **H1:** `# 第 12 章 网格上的薛定谔方程：无限深势阱`
  - **Opening (2–3 sentences, no heading):** Part I drew hydrogen from formulas; Part II puts the Schrödinger equation on a grid and each time asks 「这个数错了多少，我怎么知道」. It starts with a problem whose exact answer is known, so every error can be seen.
  - `## 学习目标 {#goals}` — «读完本章，你应当能够：» and five bullets:
    - write the 1D time-independent equation in atomic units and say why a 1D ψ is in bohr⁻¹ᐟ²;
    - turn the equation into the eigenvalue problem of an N×N tridiagonal matrix and say why N interior points give exactly N states;
    - order 1D bound states by their node count and state that the theorem is about the total energy;
    - explain why grid energies of the infinite well are always too low and shrink like Δx²;
    - estimate a grid error with the observed order p and Richardson extrapolation.
  - `## 一维的薛定谔方程 {#one-dimension}`:
    - $-\tfrac12\psi''(x)+V(x)\psi(x)=E\psi(x)$ with ħ = mₑ = 1 (x in bohr, E and V in Ha, appendix B).
    - Born rule in 1D, $dP=\lvert\psi(x)\rvert^2dx$ and $\int\lvert\psi\rvert^2dx=1$, so ψ is in bohr⁻¹ᐟ² (bohr⁻³ᐟ² in 3D). Link [第 1 章](01-wavefunction.md#born-rule) and, for units, [第 2 章](02-hydrogen-levels.md#general-formula).
    - The infinite well of width L = 2 bohr: V = 0 on (−1, 1), 物理墙 at ±1 where ψ = 0. Closed form $E_n=\frac{n^2\pi^2}{2L^2}$, n = 1, 2, …, i.e. about 1.2337 n² Ha here, with $\psi_n\propto\sin\!\big(n\pi(x+1)/2\big)$. The boundary conditions quantise the energy, like the single-valuedness condition of [第 2 章](02-hydrogen-levels.md#quantum-numbers).
    - Scaling: stretching lengths by L divides energies by L², so the results carry over to any width (dimensionless scaling).
    - Cite `[@griffiths2018qm, ch. 2 (pp. 25--90)]` for the infinite square well.
  - `## 把方程放上网格 {#grid-matrix}`:
    - Nodes $x_j=-1+j\Delta x$, $j=0,\dots,N+1$ with $\Delta x=L/(N+1)$; the walls are the nodes $j=0$ and $j=N+1$ where ψ = 0; the N interior values are the unknowns.
    - Three-point formula $\psi''(x_j)\approx(\psi_{j+1}-2\psi_j+\psi_{j-1})/\Delta x^2$.
    - The equation becomes $H\boldsymbol\psi=E\boldsymbol\psi$ with a symmetric tridiagonal H: diagonal $1/\Delta x^2+V_j$, off-diagonal $-1/(2\Delta x^2)$.
    - Discrete normalisation $\sum_j\lvert\psi_j\rvert^2\Delta x=1$.
    - The lab's resolution parameter is Δx; N is only a readout (Δx = 0.015625 bohr gives N = 127).
  - `## 节点与能级 {#nodes}`:
    - Counting from k = 0 in energy order, the k-th state has exactly k nodes. In 1D the bound-state energies increase strictly with the node count (the oscillation theorem); the statement is about the total energy E.
    - V symmetric about x = 0 → parity alternates.
    - E grows like n² here; hydrogen's levels go like 1/n² ([第 2 章](02-hydrogen-levels.md#energy-levels)); counting nodes continues [第 3 章](03-radial-nodes.md#radial-nodes).
    - The lab's `level` is this k (= node count). The levels view (能级视图) draws each ψ on its own level line with one arbitrary vertical scale («纵向比例任意»).
    - End the section with **Figure 12.1**:

```markdown
<figure class="quviz-figure" data-lab="mode=lab1d&exp=infinite-well&width=2&dx=0.015625&level=0&view=levels&ov=ref" markdown>
**图 12.1** 宽 2 bohr 的无限深势阱，网格间距 Δx = 0.015625 bohr。实验室导出能量最低的 8 个态，每个态的 ψ 画在自己的能级上（纵向比例任意）：从基态往上，每个态比前一个多一个节点，宇称交替。最低两个能级是 1.2336 Ha 与 4.9338 Ha，只比虚线所示的连续解略低。
</figure>
```

  - `## 符号约定 {#sign-convention}`:
    - An eigenvector is fixed only up to a factor; for a real state ψ and −ψ are the same physical state ([第 1 章](01-wavefunction.md#global-phase)).
    - The lab's rule: the first grid value from the left with |ψ| > 1e-9 · max|ψ| is made positive.
    - Consequences, in plain text: the harmonic oscillator's states come out as (−1)ⁿ times the usual Hermite functions (第 13 章), and the ⟨x⟩ of a two-state superposition at t = 0 has a sign fixed by this rule (第 15 章).
  - `## 离散精确谱 {#discrete-spectrum}`:
    - For V = 0 the matrix is diagonalised exactly by the continuum sines sampled on the nodes, with $E_n^{\Delta}=\frac{2}{\Delta x^2}\sin^2\frac{n\pi\Delta x}{2L}$, $n=1,\dots,N$.
    - Consequences: exactly N states; every one below $2/\Delta x^2$; and because $\sin\theta\lt\theta$, $E_n^{\Delta}\lt E_n$ — every grid level is too low. Expanding, $E_n^{\Delta}/E_n\approx1-(n\pi\Delta x)^2/(12L^2)$: the error shrinks like Δx² and grows with n.
    - The lab checks its eigensolver against this formula to a relative 1e-12 (a row of its own on the 可信度 card) and measures the discretisation error against the continuum value.
    - Resolution: with fewer than about 5 grid points per half wavelength the three-point formula fails; at Δx = 0.25 bohr the top state has only about 1.6 points per half wavelength, so the warning strip appears.
    - End the section with **Figure 12.2**:

```markdown
<figure class="quviz-figure" data-lab="mode=lab1d&exp=infinite-well&width=2&dx=0.25&level=6&view=state&ov=ref" markdown>
**图 12.2** 同一个势阱换用 Δx = 0.25 bohr 的粗网格：7 个内点只给出 7 个态。图中是最高的那个态，它的格点值恰好落在连续解的正弦曲线（虚线）上，能量却只有 30.78 Ha，而连续解是 60.45 Ha。舞台顶部的警告带提示这组网格对高能级太粗，这是有意的演示。
</figure>
```

  - `## 收敛与 Richardson 外推 {#convergence}`:
    - Error model $E(\Delta x)=E+a\Delta x^2+O(\Delta x^4)$.
    - Observed order $p=\log_2\frac{E(\Delta x)-E(\Delta x/2)}{E(\Delta x/2)-E(\Delta x/4)}$, about 2 when the model holds.
    - Richardson value $E_R=E(\Delta x/2)+\frac{E(\Delta x/2)-E(\Delta x)}{3}$ and grid estimate $E(\Delta x)-E_R$.
    - The lab computes this three-grid ladder for every level; the convergence view (收敛视图) plots the absolute error on log–log axes (filled: true error against the continuum; hollow: Richardson estimate) beside a slope-2 guide.
    - Richardson is an estimate with an O(Δx⁴) residual, not the exact value.
    - End the section with **Figure 12.3**:

```markdown
<figure class="quviz-figure" data-lab="mode=lab1d&exp=infinite-well&width=2&dx=0.03125&level=0&view=convergence" markdown>
**图 12.3** 基态能量误差对网格间距的对数–对数图，网格依次是 Δx = 0.03125、0.015625、0.0078125 bohr。实心点是相对连续解的真实误差，空心点是 Richardson 估计，两者几乎重合；点列与斜率为二的参考线平行，观测阶 p = 2.00。误差全为负：网格上的能量总是偏低。
</figure>
```

  - `## 常见误区 {#misconceptions}` — exactly these two, in this order:
    - `!!! warning "误区：格点上的值都对了，能量就一定对"` — body: the energy measures curvature through the difference formula; in 图 12.2 the grid values are exact samples of the sine, yet the energy is only about half the continuum value, because half a wavelength spans fewer than two grid points.
    - `!!! warning "误区：网格上有 N 个点，就能算出任意多个能级"` — body: N interior points give an N×N matrix with exactly N eigenstates, all below 2/Δx²; higher levels need a finer grid.
  - `## 思考题 {#exercises}` — exactly these four:
    - `??? question "思考题 12.1：Δx = 0.25 bohr 时，为什么第四个能级恰好是 16 Ha？"` Answer: $E_4^{\Delta}=\frac{2}{0.25^2}\sin^2\frac{4\pi\cdot0.25}{4}=32\sin^2\frac{\pi}{4}=16$ Ha; the lab prints 16.000000 Ha for this level, while the continuum value is 19.74 Ha.
    - `??? question "思考题 12.2：Δx 减半时，基态能量的相对误差变为原来的几分之一？"` Answer: about one quarter, because the error goes like Δx²; the lab's relative errors of the ground level are −8.03e-4 at Δx = 0.0625 bohr and −2.01e-4 at Δx = 0.03125 bohr, a ratio of 4.0; the expansion gives $-(\pi\Delta x)^2/48$.
    - `??? question "思考题 12.3：为什么网格上的能量总是偏低？"` Answer: $\sin\theta\lt\theta$ for $0\lt\theta\lt\pi/2$, so $E_n^{\Delta}\lt E_n$; the three-point formula underestimates the curvature of a sine.
    - `??? question "思考题 12.4：证明 Richardson 外推消去了 Δx² 项"` Answer: with $E(h)=E+ah^2+bh^4$, $E(h/2)+\frac{E(h/2)-E(h)}{3}=E-\frac{b}{4}h^4$.
  - `## 延伸阅读 {#further-reading}`:
    - [第 1 章](01-wavefunction.md#normalization)：归一化；
    - [第 2 章](02-hydrogen-levels.md#energy-levels)：氢原子能级的 1/n² 与这里的 n²；
    - [第 3 章](03-radial-nodes.md#radial-nodes)：径向节点的计数；
    - one sentence: the closed forms of this and the next two chapters are in Griffiths ch. 2 `[@griffiths2018qm, ch. 2 (pp. 25--90)]`.
  - **Body numbers.** Analytic (allowed): 1.2337, 2/Δx² = 32 at Δx = 0.25, N = 127 at Δx = 0.015625, 19.74, about 1.6 points per half wavelength, 1e-9 and 1e-12 (conventions), 5 points per half wavelength (rule). **Prose literals (write exactly):** `16.000000`, `−8.03e-4`, `−2.01e-4`.
  - **Citations (only):** `[@griffiths2018qm, ch. 2 (pp. 25--90)]`.

- [ ] **Step 2: Run the drafts checker.**

Run: `uv run --locked --no-sync python -B design/drafts/check_drafts.py 12-grid-infinite-well.md`
Expected: `OK 12-grid-infinite-well.md (<120–240> lines, 0 x 【待复核】)` followed by exactly:

```text
  图 12.1: 2 0.015625 8 1.2336 4.9338
  图 12.2: 0.25 7 7 30.78 60.45
  图 12.3: 0.03125 0.015625 0.0078125 2.00
```

- [ ] **Step 3: Physics self-check.** Run: `uv run --locked --no-sync python -B design/review-kit/m2/run_kit.py K11`
Expected (byte-identical to the K11 block of `expected.txt`):

```text
K11 chapter 12: infinite well, width 2 bohr
  dx=0.25: N=7 levels=7 E1=1.217927 E2=4.686292 E1 rel err=-1.2785e-02 discrete spectrum within 1e-12: True
  dx=0.125: N=15 levels=8 E1=1.229742 E2=4.871710 E1 rel err=-3.2086e-03 discrete spectrum within 1e-12: True
  dx=0.0625: N=31 levels=8 E1=1.232710 E2=4.918968 E1 rel err=-8.0293e-04 discrete spectrum within 1e-12: True
  dx=0.03125: N=63 levels=8 E1=1.233453 E2=4.930840 E1 rel err=-2.0078e-04 discrete spectrum within 1e-12: True
  dx=0.015625: N=127 levels=8 E1=1.233639 E2=4.933811 E1 rel err=-5.0198e-05 discrete spectrum within 1e-12: True
  dx=0.25 E=[1.217927, 4.686292, 9.877065, 16.000000, 22.122935, 27.313708, 30.782073]
  dx=0.25 continuum=[1.233701, 4.934802, 11.103305, 19.739209, 30.842514, 44.413220, 60.451327]
  dx=0.25 top state equals the sampled sine within 1e-12: True; all E below 2/dx^2 = 32.0: True
  dx=0.25 points per half-wavelength=[8.05, 4.10, 2.83, 2.22, 1.89, 1.70, 1.60]
  ladder dx=0.03125/0.015625/0.0078125: level-0 p=1.9999 true err=-2.4770e-04 Richardson estimate=-2.4770e-04; all 8 errors negative: True
```

Check against it: 1.2336 and 4.9338 (`dx=0.015625` E1, E2); 30.78 and 60.45 (`dx=0.25` E[6] and continuum[6]); 16.000000 (`dx=0.25` E[3]); −8.03e-4 and −2.01e-4 (E1 rel err at 0.0625 and 0.03125); p = 2.00 (`level-0 p=1.9999`); 1.6 points (last entry of the points-per-half-wavelength line); «误差全为负» (`all 8 errors negative: True`).

- [ ] **Step 4: Commit.**

```bash
git add design/drafts/textbook/12-grid-infinite-well.md
git commit -m "docs(drafts): draft chapter 12 on the grid and the infinite well" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

---

### Task E0.4: Chapter 13 draft — 谐振子：网格误差与盒子误差

Complexity: judgment

**Files:**
- Create: `design/drafts/textbook/13-harmonic-oscillator.md`

**Interfaces:**
- Consumes: `design/drafts/check_drafts.py`; kit K12; anchors `12-grid-infinite-well.md#{sign-convention,convergence}` (Task E0.3), `02-hydrogen-levels.md#{energy-levels,misconceptions}`, `appendix-a-misconceptions.md#nodes-and-kinetic-energy`.
- Produces: anchors `13-harmonic-oscillator.md#{goals,oscillator-levels,turning-points,computational-box,grid-error,error-budget,misconceptions,exercises,further-reading}` (chapters 14, 15 and appendix A link `#computational-box`, `#oscillator-levels`, `#misconceptions`).

- [ ] **Step 1: Write `design/drafts/textbook/13-harmonic-oscillator.md`** to this spec.
  - **H1:** `# 第 13 章 谐振子：网格误差与盒子误差`
  - **Opening:** the harmonic oscillator is the second problem with an exact answer, and the first that needs a 计算盒: the potential goes on forever, the grid does not. The chapter splits the energy error into a grid part and a box part and shows the two can cancel.
  - `## 学习目标 {#goals}` — five bullets: the level pattern (n+½)ħω, equal spacing, nonzero minimum; turning points and the probability in the classically forbidden region; 物理墙 versus 计算盒壁 and why the box error is positive; why the grid error of a smooth potential is negative and shrinks like Δx²; reading the error budget and recognising 「假精确」.
  - `## 等间距的能级 {#oscillator-levels}`:
    - $V(x)=\tfrac12\omega^2x^2$; $E_n=(n+\tfrac12)\hbar\omega$, n = 0, 1, …; spacing ħω; the zero-point energy ½ħω (confinement in x forces a spread in p).
    - With the sign convention of [第 12 章](12-grid-infinite-well.md#sign-convention) the lab's states are (−1)ⁿ times the usual normalised Hermite functions $H_n(x)e^{-x^2/2}$ (ω = 1).
    - Level patterns side by side: n² (infinite well), uniform (oscillator), 1/n² (hydrogen, [第 2 章](02-hydrogen-levels.md#energy-levels)).
    - The lab uses ω = 1 Eₕ/ħ and samples the smooth potential at the nodes.
    - Cite `[@griffiths2018qm, ch. 2 (pp. 25--90)]`.
    - End with **Figure 13.1**:

```markdown
<figure class="quviz-figure" data-lab="mode=lab1d&exp=harmonic-oscillator&omega=1&box=10&dx=0.02&level=0&view=levels&ov=ref,turning" markdown>
**图 13.1** 谐振子 V = ½ω²x²，ω = 1 Eₕ/ħ，计算盒半宽 10 bohr，Δx = 0.02 bohr。12 个能级等间距排列，间隔都是 ħω；最低的一条是零点能 0.5 Ha，而不是零。每条能级只画在两个经典转折点之间，转折点以外是经典禁区。
</figure>
```

  - `## 经典转折点与禁区 {#turning-points}`:
    - Turning points where E = V: $x_t=\pm\sqrt{2n+1}$ (ω = 1). Classical motion stays between them; outside is the classically forbidden region, where ψ decays but is not zero.
    - Ground state: $P=2\int_1^\infty\frac{e^{-x^2}}{\sqrt\pi}\,dx=\operatorname{erfc}(1)\approx0.1573$.
    - The lab measures region probabilities with cell-overlap weights $w_i=\lvert[x_i-\Delta x/2,\,x_i+\Delta x/2]\cap\text{区域}\rvert/\Delta x$ (a cut exactly on a node counts half), because turning points are in general not on nodes.
    - End with **Figure 13.2**:

```markdown
<figure class="quviz-figure" data-lab="mode=lab1d&exp=harmonic-oscillator&omega=1&box=10&dx=0.02&level=0&view=state&ov=ref,forbidden" markdown>
**图 13.2** 基态的概率密度（实线）与解析解（虚线）。经典转折点在 x = ±1 bohr，阴影是两侧的经典禁区：在那里找到粒子的概率是 15.73 %，正是余误差函数 erfc 在 1 处的值。
</figure>
```

  - `## 计算盒壁 {#computational-box}`:
    - The lab solves on [−X, X] with ψ = 0 at ±X. These are 计算盒壁 (drawn as thin bars), not physics — unlike the 物理墙 of chapter 12 (hatched).
    - Box error = E(box) − E(∞) ≥ 0: the walls add a constraint and raise every level, the high levels most, whose turning points approach the wall.
    - The box estimate compares Richardson values in the box and in a box twice as large with the same centre: $E_R(X)-E_R(2X)$.
    - A bound level is flagged 「盒」 when the box estimate exceeds both 1e-6 Ha and one tenth of its grid estimate. Box estimates below the solver's precision are shown as 「低于求解精度」.
    - End with **Figure 13.3**:

```markdown
<figure class="quviz-figure" data-lab="mode=lab1d&exp=harmonic-oscillator&omega=1&box=3&dx=0.02&level=5&view=levels&ov=ref" markdown>
**图 13.3** 把计算盒缩到半宽 3 bohr，Δx = 0.02 bohr 不变。盒壁把能级往上推，越高的能级推得越多：基态只高出 0.0004 Ha，选中的 n = 5 能级却从 5.5 Ha 升到 6.47 Ha。带「盒」标记的能级受盒子影响大，这组参数是有意的演示。
</figure>
```

  - `## 光滑势的网格误差 {#grid-error}`:
    - For a smooth potential the three-point error is negative and ∝ Δx²; for the oscillator its leading term is $-\frac{\Delta x^2}{32}(2n^2+2n+1)$ (ω = 1).
    - In a box of half-width 10 bohr the box error is negligible for all 12 exported levels; only the grid error remains, with observed order 2 ([第 12 章](12-grid-infinite-well.md#convergence)).
    - End with **Figure 13.4**:

```markdown
<figure class="quviz-figure" data-lab="mode=lab1d&exp=harmonic-oscillator&omega=1&box=10&dx=0.02&level=11&view=convergence" markdown>
**图 13.4** 回到半宽 10 bohr 的盒子。12 个能级的误差都随 Δx² 减小，观测阶都是 2.00；误差全为负，最高的 n = 11 能级误差为 −0.0033 Ha。对这样光滑的势，盒子已经足够大，剩下的只有网格误差。
</figure>
```

  - `## 误差账本 {#error-budget}`:
    - The two estimates are built to add: grid $=E(\Delta x,X)-E_R(X)$, box $=E_R(X)-E_R(2X)$, so grid + box $=E(\Delta x,X)-E_R(2X)\approx$ the actual error; what is left over is the Richardson residual.
    - The budget view shows three bars per level (grid, box, actual) and the note that their difference is the extrapolation residual.
    - A small total error does not show that the grid and the box are good: report both estimates.
    - End with **Figure 13.5**:

```markdown
<figure class="quviz-figure" data-lab="mode=lab1d&exp=harmonic-oscillator&omega=1&box=3&dx=0.4&level=3&view=budget" markdown>
**图 13.5** 盒半宽 3 bohr、Δx = 0.4 bohr 时 n = 3 能级的误差账本：网格估计 −0.166 Ha，盒子估计 +0.164 Ha，两者几乎抵消，实际误差只有 −0.0012 Ha。两项估计之和 −0.0025 Ha 与实际误差之差来自外推的残差。这个能量看上去很准，其实是两个大误差碰巧抵消——假精确。
</figure>
```

  - `## 常见误区 {#misconceptions}` — exactly these three:
    - `!!! warning "误区：谐振子的最低能量是零"` — body: the lowest level is ½ħω; confinement in x forces a spread in p; in the ground state ⟨T⟩ = ⟨V⟩ = 0.25 Ha for ω = 1.
    - `!!! warning "误区：节点越多，动能越大，这是一维的定理"` — body: the oscillation theorem orders the total energy E by node count. ⟨T⟩ = E in the infinite well and ⟨T⟩ = E/2 in the oscillator (virial theorem), so there ⟨T⟩ grows with the nodes; that is not a 1D theorem. In the Coulomb-like well $V=-1/\sqrt{x^2+1}$ the states with one to five nodes have E rising from −0.2749 to −0.0455 Ha while ⟨T⟩ falls from 0.1525 to 0.0383 Ha. The same warning for hydrogen is in [第 2 章](02-hydrogen-levels.md#misconceptions) and [附录 A](appendix-a-misconceptions.md#nodes-and-kinetic-energy).
    - `!!! warning "误区：误差很小，说明网格和盒子都够好"` — body: 图 13.5; two large errors of opposite sign nearly cancel; only the separate estimates show it.
  - `## 思考题 {#exercises}` — exactly these four:
    - `??? question "思考题 13.1：谐振子相邻能级之差是多少？为什么与 n 无关？"` Answer: ħω; E_n = (n+½)ħω (ladder operators raise the energy by one quantum each time); on the grid the spacing differs from ħω only by a term of order Δx².
    - `??? question "思考题 13.2：推导基态落在经典禁区的概率等于 erfc(1)"` Answer: $\psi_0=\pi^{-1/4}e^{-x^2/2}$, turning points ±1, $P=\frac{2}{\sqrt\pi}\int_1^\infty e^{-x^2}dx=\operatorname{erfc}(1)\approx0.1573$; 图 13.2 shows 15.73 %.
    - `??? question "思考题 13.3：为什么盒子误差总是正的？"` Answer: shrinking the box adds the constraint ψ(±X) = 0; by the variational (min–max) principle every eigenvalue can only rise; below the solver's precision the sign is noise, which is why the lab shows 「低于求解精度」.
    - `??? question "思考题 13.4：用图 13.5 的数验证误差账本是可加的"` Answer: grid + box $=E(\Delta x,X)-E_R(2X)$ by construction; in 图 13.5 their sum is −0.0025 Ha against the actual −0.0012 Ha, and the difference is the Richardson residual of the larger box.
  - `## 延伸阅读 {#further-reading}`: [第 12 章](12-grid-infinite-well.md#convergence)：收敛阶与 Richardson 外推；[第 2 章](02-hydrogen-levels.md#energy-levels)：三种能级模式；[附录 A](appendix-a-misconceptions.md#nodes-and-kinetic-energy)：节点与平均动能；one sentence with `[@griffiths2018qm, ch. 2 (pp. 25--90)]`.
  - **Body numbers.** Analytic or kit (allowed): 0.1573 (erfc 1), $\pm\sqrt{2n+1}$, $-\frac{\Delta x^2}{32}(2n^2+2n+1)$, 0.25 Ha, the soft-Coulomb values −0.2749, −0.0455, 0.1525, 0.0383 (kit K12), the flag rule constants 1e-6 Ha and one tenth. Caption repeats: 15.73 %, −0.166, +0.164, −0.0012, −0.0025. **Prose literals:** none.
  - **Citations (only):** `[@griffiths2018qm, ch. 2 (pp. 25--90)]`.

- [ ] **Step 2: Run the drafts checker.**

Run: `uv run --locked --no-sync python -B design/drafts/check_drafts.py 13-harmonic-oscillator.md`
Expected: `OK 13-harmonic-oscillator.md (<120–240> lines, 0 x 【待复核】)` followed by exactly:

```text
  图 13.1: 1 10 0.02 12 0.5
  图 13.2: 1 15.73 % 1
  图 13.3: 3 0.02 0.0004 5 5.5 6.47
  图 13.4: 10 12 2.00 11 −0.0033
  图 13.5: 3 0.4 3 −0.166 +0.164 −0.0012 −0.0025
```

- [ ] **Step 3: Physics self-check.** Run: `uv run --locked --no-sync python -B design/review-kit/m2/run_kit.py K12`
Expected:

```text
K12 chapter 13: harmonic oscillator, omega 1
  box 10 dx 0.02: E=[0.499987, 1.499937, 2.499837, 3.499687, 4.499487, 5.499237, 6.498937, 7.498587, 8.498187, 9.497737, 10.497237, 11.496687]
  box 10 dx 0.02: p=[2.0000, 2.0001, 2.0001, 2.0001, 2.0002, 2.0002, 2.0002, 2.0003, 2.0003, 2.0003, 2.0004, 2.0004]
  box 10 dx 0.02: grid error law -(dx^2/32)(2n^2+2n+1) matches E - (n + 1/2) within 1 %: True
  n=0: turning point 1.0000 forbidden lab=0.15732 closed=0.15730 <T>=0.2500 = E/2 0.2500 (-1)^n Hermite sign: True
  n=1: turning point 1.7321 forbidden lab=0.11159 closed=0.11161 <T>=0.7500 = E/2 0.7500 (-1)^n Hermite sign: True
  n=2: turning point 2.2361 forbidden lab=0.09505 closed=0.09507 <T>=1.2500 = E/2 1.2499 (-1)^n Hermite sign: True
  n=3: turning point 2.6458 forbidden lab=0.08544 closed=0.08548 <T>=1.7500 = E/2 1.7498 (-1)^n Hermite sign: True
  erfc(1)=0.157299
  soft Coulomb -1/sqrt(x^2+1), box 400, dx 0.05, nodes 1..5: E=[-0.2749, -0.1515, -0.0927, -0.0635, -0.0455] <T>=[0.1525, 0.1007, 0.0709, 0.0505, 0.0383]
  box 3 dx 0.02: E=[0.500379, 1.506019, 2.540952, 3.663814, 4.953318, 6.471641] actual err=[0.000379, 0.006019, 0.040952, 0.163814, 0.453318, 0.971641]
  box 3 dx 0.4 n=0: actual=-4.5965e-03 grid=-5.0014e-03 box=+3.9192e-04 grid+box=-4.6095e-03 residual=-1.3e-05
  box 3 dx 0.4 n=1: actual=-1.9426e-02 grid=-2.5643e-02 box=+6.0975e-03 grid+box=-1.9546e-02 residual=-1.2e-04
  box 3 dx 0.4 n=2: actual=-3.0979e-02 grid=-7.2599e-02 box=+4.1140e-02 grid+box=-3.1460e-02 residual=-4.8e-04
  box 3 dx 0.4 n=3: actual=-1.2302e-03 grid=-1.6631e-01 box=+1.6379e-01 grid+box=-2.5225e-03 residual=-1.3e-03
```

Check against it: 0.5 (box 10 E[0] = 0.499987); p = 2.00 for all 12 levels (the `p=` line); −0.0033 (box 10 E[11] − 11.5 = −0.003313); ±1 and 15.73 % (`n=0` line: turning point 1.0000, forbidden lab 0.15732); 0.0004, 5.5 → 6.47 (box 3 dx 0.02 actual err[0], E[5]); −0.166, +0.164, −0.0012, −0.0025 (the `n=3` budget line); 0.25 Ha (`n=0` ⟨T⟩); the soft-Coulomb line; the Hermite sign flags.

- [ ] **Step 4: Commit.**

```bash
git add design/drafts/textbook/13-harmonic-oscillator.md
git commit -m "docs(drafts): draft chapter 13 on the oscillator and the error budget" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

---

### Task E0.5: Chapter 14 draft — 有限深势阱：禁区、盒态与跳变势

Complexity: judgment

**Files:**
- Create: `design/drafts/textbook/14-finite-well.md`

**Interfaces:**
- Consumes: `design/drafts/check_drafts.py`; kit K13; anchors `12-grid-infinite-well.md#convergence`, `13-harmonic-oscillator.md#computational-box`.
- Produces: anchors `14-finite-well.md#{goals,lower-the-walls,counting-bound-states,forbidden-region,box-states,near-threshold,discontinuous-potential,misconceptions,exercises,further-reading}` (chapter 16 links `#counting-bound-states` and `#forbidden-region`).

- [ ] **Step 1: Write `design/drafts/textbook/14-finite-well.md`** to this spec.
  - **H1:** `# 第 14 章 有限深势阱：禁区、盒态与跳变势`
  - **Opening:** lower chapter 12's infinite walls to a finite depth: the particle leaks into the walls, only finitely many levels stay bound, and the grid also produces 盒态 that are not bound states. The chapter also puts a potential with jumps on the grid for the first time.
  - `## 学习目标 {#goals}` — five bullets: count bound states with z₀ and know a 1D well always binds at least one; compute the forbidden-region probability and the decay length 1/κ; tell bound states from 盒态; explain why a level near the top of the well needs a big box; compare cell averaging with one-sided point sampling and know that a step potential's grid error can have either sign.
  - `## 把墙降下来 {#lower-the-walls}`:
    - $V=-V_0$ for $\lvert x\rvert\lt a$ (a = 1 bohr), 0 outside. For $-V_0\lt E\lt0$: inside $k=\sqrt{2(E+V_0)}$, outside $\psi\propto e^{-\kappa\lvert x\rvert}$ with $\kappa=\sqrt{-2E}$.
    - Matching at x = a with $z=ka$, $z_0=a\sqrt{2V_0}$: even $z\tan z=\sqrt{z_0^2-z^2}$, odd $-z\cot z=\sqrt{z_0^2-z^2}$.
    - Same width as chapter 12's well: the ground state of the 10 Ha well sits 0.82 Ha above the bottom instead of 1.23 Ha, because ψ leaks into the walls and relaxes.
    - Cite `[@griffiths2018qm, ch. 2 (pp. 25--90)]`.
  - `## 数一数束缚态 {#counting-bound-states}`:
    - The number of bound states is $\lceil 2z_0/\pi\rceil$: 3 for V₀ = 10 Ha (z₀ ≈ 4.47), 5 for 20 Ha (z₀ ≈ 6.32), 1 for 0.5 Ha (z₀ = 1). The even equation always has a root, so a 1D well binds at least one state however shallow.
    - Classification: a level with E above the lower of the two asymptotic potentials (here E > 0) is a 盒态; the stage draws it dotted and labelled 「盒态」.
    - End with **Figure 14.1**:

```markdown
<figure class="quviz-figure" data-lab="mode=lab1d&exp=finite-well&depth=10&halfwidth=1&box=8&dx=0.005&level=2&view=levels&ov=ref,forbidden" markdown>
**图 14.1** 深 10 Ha、半宽 1 bohr 的有限深势阱（计算盒半宽 8 bohr，Δx = 0.005 bohr）有 3 个束缚态，能量 −9.1802、−6.7790、−3.0543 Ha。在阱外禁区里找到粒子的概率依次是 1.6 %、6.9 % 与 20.0 %：能级越靠近阱口，尾巴伸得越远。阱口上方标着「盒态」的点线能级来自计算盒，不是这个势阱的束缚态。
</figure>
```

  - `## 禁区里的概率 {#forbidden-region}`:
    - Even states: $P_{\text{外}}=\dfrac{\cos^2(ka)/\kappa}{a+\sin(2ka)/(2k)+\cos^2(ka)/\kappa}$; odd states use $\sin^2$ and the opposite sign of the $\sin(2ka)$ term. Decay length 1/κ; the closer a level is to the top, the longer its tail.
    - The jumps sit on grid nodes, so the lab's cell-overlap weight gives the node at x = ±a half weight.
    - End with **Figure 14.2**:

```markdown
<figure class="quviz-figure" data-lab="mode=lab1d&exp=finite-well&depth=0.5&halfwidth=1&box=32&dx=0.005&level=0&view=state&ov=ref,forbidden" markdown>
**图 14.2** 把阱深降到 0.5 Ha，计算盒放大到半宽 32 bohr：只剩下一个束缚态，能量 −0.2269 Ha，有 32.6 % 的概率在阱外的禁区里，尾巴的衰减长度是 1.48 bohr。一维的有限深势阱无论多浅，至少有一个束缚态。
</figure>
```

  - `## 盒态 {#box-states}`:
    - Above E = 0 the true spectrum is continuous; the computational box turns it into a discrete set whose energies depend on the box size. These 盒态 are not states of the well; doubling the box moves them a lot while the bound levels barely move.
    - The 「盒」 flag of chapter 13 applies only to bound levels.
  - `## 贴近阱口的能级 {#near-threshold}`:
    - The top bound level of the 20 Ha well has 1/κ ≈ 4.27 bohr: its tail reaches a box wall at 8 bohr and is squeezed upward (图 14.3). With a box of half-width 32 bohr it comes back to −0.0277 Ha; the remaining −0.0003 Ha against the root is grid error.
    - Lesson: levels near the threshold need big boxes; check them with the box estimate.
    - End with **Figure 14.3**:

```markdown
<figure class="quviz-figure" data-lab="mode=lab1d&exp=finite-well&depth=20&halfwidth=1&box=8&dx=0.005&level=4&view=levels&ov=ref" markdown>
**图 14.3** 深 20 Ha 的阱有 5 个束缚态。最高的一个紧贴阱口，超越方程给出 −0.0274 Ha，尾巴很长；半宽 8 bohr 的计算盒把它挤高到 −0.0237 Ha，所以它带着「盒」标记。它上方是三个盒态。这组参数是有意的演示。
</figure>
```

  - `## 跳变的势怎样放上网格 {#discontinuous-potential}`:
    - The lab puts every jump on a grid node and gives each node the exact mean of V over its cell, so the jump node takes the mean of the two sides: the error stays O(Δx²).
    - One-sided point sampling (the jump node takes the side of smaller |V|, here the outside value 0) gives an O(Δx) error and energies too high.
    - If a jump sat between nodes, the O(Δx²) error constant would depend on where inside the cell the jump falls and would change as Δx halves, so the observed order and Richardson extrapolation would both fail; this is why the lab refuses jumps off the nodes.
    - The grid error of a step potential can have either sign: for the three bound states of the 10 Ha well at Δx = 0.005 bohr the grid estimates are +1.6e-5, +2.4e-5 and −6.7e-5 Ha. The sign alone cannot tell a grid error from a box error.
    - End with **Figure 14.4**:

```markdown
<figure class="quviz-figure" data-lab="mode=lab1d&exp=finite-well&depth=10&halfwidth=1&box=8&dx=0.005&level=0&view=convergence&ov=point" markdown>
**图 14.4** 同一个 10 Ha 的阱，两种把跳变的势放上网格的办法。跳变落在格点上、每个格点取精确的格平均时，观测阶 p = 2.00；按单侧逐点取样时 p = 1.00，Δx = 0.005 bohr 时基态能量就已经偏高 0.0033 Ha。
</figure>
```

  - `## 常见误区 {#misconceptions}` — exactly these three:
    - `!!! warning "误区：粒子不可能出现在势能高于它总能量的地方"` — body: ψ decays in the forbidden region but is not zero; 1.6 %, 6.9 % and 20.0 % in 图 14.1; energy and position cannot both be sharp, so nothing is violated.
    - `!!! warning "误区：计算盒里算出的每个能级都是这个势的束缚态"` — body: levels above the asymptotic potential are 盒态, the box's discretisation of the continuum; they move when the box changes.
    - `!!! warning "误区：网格上的能量总是偏低，所以误差为正一定来自盒子"` — body: for smooth potentials the grid error is negative; with jumps it can be positive (two of the three bound states here); estimate the grid and box errors separately.
  - `## 思考题 {#exercises}` — exactly these four:
    - `??? question "思考题 14.1：深 10 Ha、半宽 1 bohr 的方阱有几个束缚态？"` Answer: $z_0=\sqrt{20}\approx4.47$, $2z_0/\pi\approx2.85$, so three.
    - `??? question "思考题 14.2：为什么一维方阱无论多浅都至少有一个束缚态？"` Answer: on $0\lt z\lt\pi/2$ the left side $z\tan z$ rises from 0 to ∞ while the right side $\sqrt{z_0^2-z^2}$ falls from $z_0$ to 0 (or to its end at $z_0$), so they cross once for any $z_0\gt0$.
    - `??? question "思考题 14.3：把图 14.3 的计算盒放大到半宽 32 bohr，最高的束缚态会怎样？"` Answer: it drops to −0.0277 Ha, now slightly below the root −0.0274 Ha; the −0.0003 Ha left is the grid error, and the 「盒」 flag disappears.
    - `??? question "思考题 14.4：为什么单侧逐点取样只有一阶精度？"` Answer: the jump node gets the wrong value over a cell of width Δx, a perturbation of size about V₀ on a length of order Δx; first-order perturbation theory gives an energy shift of order $V_0\lvert\psi(a)\rvert^2\Delta x$.
  - `## 延伸阅读 {#further-reading}`: [第 13 章](13-harmonic-oscillator.md#computational-box)：计算盒与盒子估计；[第 12 章](12-grid-infinite-well.md#convergence)：收敛阶；one sentence with `[@griffiths2018qm, ch. 2 (pp. 25--90)]` (the finite square well).
  - **Body numbers.** Analytic or kit (allowed): 0.82 and 1.23 Ha, z₀ = 4.47, 6.32, 1, 2.85, 1/κ ≈ 4.27 bohr, the roots −0.0274 (and the others in K13). Caption repeats: 1.6 %, 6.9 %, 20.0 %. **Prose literals (write exactly):** `+1.6e-5`, `+2.4e-5`, `−6.7e-5`, `−0.0277`, `−0.0003`.
  - **Citations (only):** `[@griffiths2018qm, ch. 2 (pp. 25--90)]`.

- [ ] **Step 2: Run the drafts checker.**

Run: `uv run --locked --no-sync python -B design/drafts/check_drafts.py 14-finite-well.md`
Expected: `OK 14-finite-well.md (<120–240> lines, 0 x 【待复核】)` followed by exactly:

```text
  图 14.1: 10 1 8 0.005 3 −9.1802 −6.7790 −3.0543 1.6 % 6.9 % 20.0 %
  图 14.2: 0.5 32 −0.2269 32.6 % 1.48
  图 14.3: 20 5 −0.0274 8 −0.0237
  图 14.4: 10 2.00 1.00 0.005 0.0033
```

- [ ] **Step 3: Physics self-check.** Run: `uv run --locked --no-sync python -B design/review-kit/m2/run_kit.py K13`
Expected:

```text
K13 chapter 14: finite well, half-width 1 bohr, dx 0.005
  closed V0=0.5: 1 bound: E=-0.226877 even P_out=0.32639 1/kappa=1.4845
  closed V0=10: 3 bound: E=-9.180260 even P_out=0.01551 1/kappa=0.2334; E=-6.779060 odd P_out=0.06879 1/kappa=0.2716; E=-3.054234 even P_out=0.20008 1/kappa=0.4046
  closed V0=20: 5 bound: E=-19.082130 even P_out=0.00639 1/kappa=0.1619; E=-16.353799 odd P_out=0.02713 1/kappa=0.1749; E=-11.907849 even P_out=0.06881 1/kappa=0.2049; E=-5.997840 odd P_out=0.15685 1/kappa=0.2887; E=-0.027417 even P_out=0.80915 1/kappa=4.2705
  single-well width 1 depth 10 (for chapter 16): E0=-7.7050 kappa=3.9256
  V0=10 box 8: E=[-9.180244, -6.779036, -3.054300, 0.078313, 0.102139, 0.308547] bound=3 p(bound)=[2.000, 2.000, 2.000]
     P_out=[0.01551, 0.06880, 0.20008] err vs root=[0.0000155, 0.0000243, -0.0000667] grid est=[0.0000155, 0.0000243, -0.0000667] box flag=[False, False, False]
  V0=0.5 box 32: E=[-0.226876, 0.004656, 0.005350, 0.018636] bound=1 p(bound)=[2.001]
     P_out=[0.32639] err vs root=[0.0000003] grid est=[0.0000003] box flag=[False]
  V0=0.5 box 8: E=[-0.226852, 0.068036, 0.114753, 0.278347] bound=1 p(bound)=[2.000]
     P_out=[0.32609] err vs root=[0.0000241] grid est=[0.0000003] box flag=[True]
  V0=20 box 8: E=[-19.082102, -16.353735, -11.907871, -5.998238, -0.023730, 0.100449, 0.169087, 0.400953] bound=5 p(bound)=[2.000, 2.000, 2.001, 2.000, 2.002]
     P_out=[0.00639, 0.02714, 0.06882, 0.15685, 0.78065] err vs root=[0.0000275, 0.0000638, -0.0000216, -0.0003987, 0.0036868] grid est=[0.0000275, 0.0000638, -0.0000216, -0.0003987, -0.0003557] box flag=[False, False, False, False, True]
  V0=20 box 32: E=[-19.082102, -16.353735, -11.907871, -5.998238, -0.027728, 0.005133, 0.006527, 0.020531] bound=5 p(bound)=[2.000, 2.000, 2.001, 2.000, 2.003]
     P_out=[0.00639, 0.02714, 0.06882, 0.15685, 0.80827] err vs root=[0.0000275, 0.0000638, -0.0000216, -0.0003987, -0.0003105] grid est=[0.0000275, 0.0000638, -0.0000216, -0.0003987, -0.0003107] box flag=[False, False, False, False, False]
  one-sided point sampling V0=10 box 8: err=[0.00331, 0.01261, 0.02456] p=[0.997, 0.995, 0.993]
```

Check against it: −9.1802, −6.7790, −3.0543 and 1.6 %, 6.9 %, 20.0 % (`V0=10 box 8` lines); −0.2269, 32.6 %, 1.48 (`V0=0.5 box 32` and the closed `V0=0.5` 1/kappa); −0.0274, −0.0237 and the flag (`closed V0=20` last root, `V0=20 box 8` E[4], box flag True); −0.0277 and −0.0003 (`V0=20 box 32` E[4] and its grid est); +1.6e-5, +2.4e-5, −6.7e-5 (`V0=10 box 8` grid est); p = 2.00 and 1.00, +0.0033 (`p(bound)` and the one-sided point sampling line); 0.82 = −9.180260 + 10; 1/κ = 4.2705 for the top level of V0 = 20.

- [ ] **Step 4: Commit.**

```bash
git add design/drafts/textbook/14-finite-well.md
git commit -m "docs(drafts): draft chapter 14 on the finite well, box states and step potentials" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

---

### Task E0.6: Chapter 15 draft — 从定态到波包：拍频与 Crank–Nicolson

Complexity: judgment

**Files:**
- Create: `design/drafts/textbook/15-wave-packets.md`

**Interfaces:**
- Consumes: `design/drafts/check_drafts.py`; kit K14; anchors `09-superposition-time.md#{time-evolution,interference,bohr-oscillation}`, `08-probability-current.md#{current,continuity}`, `13-harmonic-oscillator.md#oscillator-levels`.
- Produces: anchors `15-wave-packets.md#{goals,stationary-phase,beats,wave-packets,crank-nicolson,free-packet,diagnostics,dispersion,coherent-state,misconceptions,exercises,further-reading}` (chapter 17 links `#wave-packets`).

- [ ] **Step 1: Write `design/drafts/textbook/15-wave-packets.md`** to this spec.
  - **H1:** `# 第 15 章 从定态到波包：拍频与 Crank–Nicolson`
  - **Opening:** the first three chapters were stationary. Here time runs: two stationary states beat; then Crank–Nicolson pushes a wave packet step by step, and a diagnostics ledger tells whether the steps can be trusted. The chapter also supplies the Fourier transform the later chapters need.
  - `## 学习目标 {#goals}` — five bullets: why |ψ|² of a stationary state is constant and a two-energy superposition beats at ΔE/ħ; a Gaussian packet as a superposition of plane waves with σ_k = 1/(2σ₀); why one Crank–Nicolson step is unitary and why the lab subtracts E_ref; read the norm, energy and continuity ledger; explain with the grid dispersion relation why a numerical packet can lag while everything is conserved.
  - `## 定态的相位 {#stationary-phase}`:
    - $\psi(x)e^{-iEt/\hbar}$: |ψ|² constant, Re and Im rotate with period $2\pi\hbar/E$; only relative phases are observable ([第 9 章](09-superposition-time.md#time-evolution)).
    - In the lab the time capsule of a stationary state reads 「定态：$\lvert\psi\rvert^2$ 不随时间变化；实部与虚部按 $e^{-iEt/\hbar}$ 转动」.
  - `## 两个定态的拍频 {#beats}`:
    - $\Psi=(\psi_1e^{-iE_1t}+\psi_2e^{-iE_2t})/\sqrt2$; the cross term gives $\langle x\rangle(t)=x_{12}\cos(\Delta E\,t/\hbar)$ with $x_{12}=\langle\psi_1\vert x\vert\psi_2\rangle$.
    - Infinite well of width 2: $\lvert x_{12}\rvert=32/(9\pi^2)\approx0.3603$ bohr, $\Delta E=3\pi^2/8$ Ha, period $16/(3\pi)\approx1.698\,\hbar/E_h$, about 41 as.
    - With the sign convention of chapter 12 the density starts on the left: ⟨x⟩ = −0.3603 bohr at t = 0. Same mechanism as the Bohr oscillation of [第 9 章](09-superposition-time.md#bohr-oscillation); the ground state plus the second excited state (both even) keeps ⟨x⟩ ≡ 0 and only breathes, like 1s + 3d_{z²}.
    - The lab's reference here is the discrete eigen-expansion, exact in time.
    - End with **Figure 15.1**:

```markdown
<figure class="quviz-figure" data-lab="mode=lab1d&exp=well-superposition&states=1-2&view=observable" markdown>
**图 15.1** 无限深势阱基态与第一激发态的等权叠加。⟨x⟩（实线）以振幅 0.3603 bohr 来回摆动，周期 1.698 ħ/Eₕ，由两个能级之差决定，与虚线所示的精确解重合。按本书的符号约定，开始时 ⟨x⟩ 为负，密度偏向左边。这与第 9 章氢原子的 Bohr 振荡是同一个机制。
</figure>
```

  - `## 波包与 Fourier 变换 {#wave-packets}`:
    - Plane waves $e^{ikx}$ with energy $k^2/2$. $\psi(x)=\frac{1}{\sqrt{2\pi}}\int\phi(k)e^{ikx}dk$, $\phi(k)=\frac{1}{\sqrt{2\pi}}\int\psi(x)e^{-ikx}dx$, and $\int\lvert\psi\rvert^2dx=\int\lvert\phi\rvert^2dk$.
    - Gaussian $\psi_0\propto\exp\!\big(-\frac{(x-x_0)^2}{4\sigma_0^2}+ik_0x\big)$ (σ₀ is the standard deviation of |ψ|²): $\lvert\phi(k)\rvert^2$ is a Gaussian about $k_0$ with $\sigma_k=1/(2\sigma_0)$; $\sigma_0\sigma_k=\tfrac12$.
    - Free motion: $\langle x\rangle=x_0+k_0t$ and $\sigma(t)=\sigma_0\sqrt{1+\big(t/(2\sigma_0^2)\big)^2}$ — the spreading is physics.
    - The 1D current $j=\operatorname{Im}(\psi^*\partial_x\psi)$ restates [第 8 章](08-probability-current.md#current).
    - Cite `[@griffiths2018qm, ch. 2 (pp. 25--90)]` (the free particle).
  - `## Crank–Nicolson {#crank-nicolson}`:
    - One step $U=(1-iH\Delta t/2)(1+iH\Delta t/2)^{-1}$; derive unitarity in three lines: H Hermitian, real eigenvalues E, $\lvert(1-iE\Delta t/2)/(1+iE\Delta t/2)\rvert=1$, hence $U^\dagger U=1$ and the norm is kept for any Δt.
    - Each eigencomponent turns by $2\arctan(E\Delta t/2)$ instead of $E\Delta t$: the phase error grows with |E|Δt. So the lab steps $H-E_{\mathrm{ref}}$ with $E_{\mathrm{ref}}=\langle H\rangle$ of the initial state and restores $e^{-iE_{\mathrm{ref}}t}$ exactly on the output frames; the restored phase changes neither |ψ|² nor ⟨x⟩.
    - Each step solves one tridiagonal linear system. A run has 121 frames at $t_f=f\,t_{\mathrm{end}}/120$ and s steps per frame (「每帧 s 步」).
    - The scheme first appeared for the heat-conduction equation `[@crank1947]`.
  - `## 自由波包 {#free-packet}`:
    - Setting: 计算盒壁 at ±40 bohr, x₀ = −10 bohr, σ₀ = 2 bohr, k₀ = 2 or 4 bohr⁻¹, Δt = 0.005, $t_{\mathrm{end}}=12$.
    - On the grids Δx = 0.2, 0.1 and 0.05 bohr the centre at t = 12 is 13.336【待复核】, 13.833【待复核】 and 13.958 bohr against the exact 14; at Δx = 0.05 bohr the width is 3.593 bohr against the analytic 3.606 bohr.
    - End with **Figure 15.2**:

```markdown
<figure class="quviz-figure" data-lab="mode=lab1d&exp=free-packet&k=2&dx=0.05&frame=120&view=density&ov=ref,mean" markdown>
**图 15.2** 自由高斯波包，初始中心 −10 bohr、宽度 σ₀ = 2 bohr、载波波数 k₀ = 2 bohr⁻¹，Δx = 0.05 bohr。t = 12 ħ/Eₕ 时，数值解（实线）与解析解（虚线）几乎重合：⟨x⟩ = 13.958 bohr【待复核】，解析值 14 bohr。波包在传播中展宽，这是物理，不是误差。
</figure>
```

  - `## 诊断账本 {#diagnostics}`:
    - Every frame value is the maximum over all steps in that frame's interval, so a spike between frames cannot hide.
    - The ledger: the norm error |N − 1|; the relative drift of ⟨H⟩ (with the scheme's own H); the continuity residual of the discrete equation Δρ/Δt + ΔJ/Δx = 0, computed on the steps of H − E_ref and divided by one scale fixed for the whole run; and the probability in the edge band, 5 % of the box length next to each 计算盒壁. The first frame whose edge band exceeds 1e-6 gets a 「触墙」 tick on the time capsule.
    - Thresholds: 1e-10 for norm, energy and continuity; 1e-6 for the edge band. The logarithmic axis stops at 1e-16; smaller values are drawn hollow at the floor.
    - End with **Figure 15.3**:

```markdown
<figure class="quviz-figure" data-lab="mode=lab1d&exp=free-packet&k=2&dx=0.05&frame=120&view=diagnostics" markdown>
**图 15.3** 同一次运行的诊断账本，纵轴取对数。范数误差、⟨H⟩ 的相对漂移和连续性残差都在 1e-11 以下，远低于 1e-10 的阈值线；盒壁带的概率最大只有 3.9e-10，波包没有碰到计算盒壁。每个点取一帧之内所有时间步的最大值。
</figure>
```

  - `## 数值色散 {#dispersion}`:
    - On the grid a plane wave has $E(k)=(1-\cos k\Delta x)/\Delta x^2$ instead of $k^2/2$, so the group velocity is $v_g=\sin(k\Delta x)/\Delta x\lt k$.
    - At k₀Δx = 0.8 the packet lags although the diagnostics show norm and energy conserved to 1e-11: 守恒不等于准确.
    - The lab warns when $k_{\max}\Delta x\gt0.5$ with $k_{\max}=\lvert k_0\rvert+3\sigma_k$.
    - End with **Figure 15.4**:

```markdown
<figure class="quviz-figure" data-lab="mode=lab1d&exp=free-packet&k=4&dx=0.2&frame=80&view=density&ov=ref,mean" markdown>
**图 15.4** 把载波波数加倍到 k₀ = 4 bohr⁻¹，网格放粗到 Δx = 0.2 bohr，k₀Δx = 0.8。t = 8 ħ/Eₕ 时，数值波包比解析解落后 3.34 bohr【待复核】，诊断账本里的范数和能量却依然守恒：守恒不等于准确。原因是网格上的色散关系，群速度只有 sin(k₀Δx)/Δx = 3.59 bohr·Eₕ/ħ。警告带提示分辨率不足和随后的触墙，这是有意的演示。
</figure>
```

  - `## 相干态 {#coherent-state}`:
    - The oscillator ground state shifted by x₀: it stays a Gaussian of the same width $1/\sqrt{2\omega}$ and its centre follows the classical $x_0\cos\omega t$; it is a superposition of many oscillator levels ([第 13 章](13-harmonic-oscillator.md#oscillator-levels)).
    - The lab: 计算盒壁 at ±10 bohr, Δx = 0.01 bohr, frame interval π/30, $t_{\mathrm{end}}=4\pi$; with ten steps per frame the deviation is small (图 15.5); chapter 18 repeats the run with one step.
    - End with **Figure 15.5**:

```markdown
<figure class="quviz-figure" data-lab="mode=lab1d&exp=coherent-state&x0=3&scheme=crank-nicolson&substeps=10&view=observable" markdown>
**图 15.5** 把谐振子的基态整体平移 3 bohr，得到相干态，用 Crank–Nicolson 每帧 10 步推进。⟨x⟩（实线）与经典解 x₀cos ωt（虚线）的最大偏差只有 0.0067 bohr：波包像经典粒子一样来回摆动，形状保持不变。
</figure>
```

  - `## 常见误区 {#misconceptions}` — exactly these three:
    - `!!! warning "误区：定态里什么都不动"` — body: |ψ|² and every observable's statistics are constant, but Re and Im rotate; relative phases between different energies become visible beats.
    - `!!! warning "误区：范数和能量都守恒，数值解就是准确的"` — body: 图 15.4: Crank–Nicolson keeps both exactly and still lags; conservation rules out one kind of error only.
    - `!!! warning "误区：自由波包越走越宽，是数值误差"` — body: σ(t) grows in the exact solution too; numerical error shows as a departure from the analytic curve.
  - `## 思考题 {#exercises}` — exactly these four:
    - `??? question "思考题 15.1：证明 Crank–Nicolson 的一步是幺正的"` Answer: the three lines above; each eigenvalue of U has modulus 1 and U is a function of the Hermitian H.
    - `??? question "思考题 15.2：σ₀ = 2 bohr 的自由高斯波包在 t = 12 时有多宽？"` Answer: $\sigma(12)=2\sqrt{1+(12/8)^2}=2\sqrt{3.25}\approx3.606$ bohr; the lab gives 3.593 bohr at Δx = 0.05 bohr.
    - `??? question "思考题 15.3：为什么 k₀Δx 越大，数值波包跑得越慢？"` Answer: $v_g=\sin(k\Delta x)/\Delta x$; for k = 4 bohr⁻¹ and Δx = 0.2 bohr it is 3.59 instead of 4.
    - `??? question "思考题 15.4：为什么高斯波包的 σ_k 等于 1/(2σ₀)？"` Answer: the Fourier transform of $e^{-x^2/(4\sigma_0^2)}$ is proportional to $e^{-\sigma_0^2k^2}$, so $\lvert\phi\rvert^2\propto e^{-2\sigma_0^2k^2}$, whose standard deviation is $1/(2\sigma_0)$.
  - `## 延伸阅读 {#further-reading}`: [第 9 章](09-superposition-time.md#interference)：干涉项与拍频；[第 8 章](08-probability-current.md#continuity)：连续性方程；[第 13 章](13-harmonic-oscillator.md#oscillator-levels)：谐振子的能级；one sentence with `[@griffiths2018qm, ch. 2 (pp. 25--90)]` (the free particle and wave packets).
  - **Body numbers.** Analytic or kit (allowed): 32/(9π²) ≈ 0.3603, 3π²/8, 16/(3π) ≈ 1.698, about 41 as, 14, 3.606, 3.59, 0.5, 1e-10, 1e-6, 5 %, 121, 120, 1e-16, σ₀ = 2, x₀ = −10, Δt = 0.005, $t_{\mathrm{end}}$ = 12, π/30, 4π, $1/\sqrt{2\omega}$. Caption repeats: 13.958, 1e-11. **Prose literals (write exactly):** `−0.3603`, `13.336【待复核】`, `13.833【待复核】`, `3.593`, `1e-11` (the 1e-11 of the dispersion section refers to the k₀ = 4, Δx = 0.2 bohr run).
  - **Citations (only):** `[@griffiths2018qm, ch. 2 (pp. 25--90)]`, `[@crank1947]`.

- [ ] **Step 2: Run the drafts checker.**

Run: `uv run --locked --no-sync python -B design/drafts/check_drafts.py 15-wave-packets.md`
Expected: `OK 15-wave-packets.md (<120–240> lines, 4 x 【待复核】)` followed by exactly:

```text
  图 15.1: 0.3603 1.698
  图 15.2: −10 2 2 0.05 12 13.958 14
  图 15.3: 1e-11 1e-10 3.9e-10
  图 15.4: 4 0.2 0.8 8 3.34 3.59
  图 15.5: 3 10 0.0067
```

- [ ] **Step 3: Physics self-check.** Run: `uv run --locked --no-sync python -B design/review-kit/m2/run_kit.py K14`
Expected:

```text
K14 chapter 15: beats, free packet, diagnostics, coherent state
  well 1+2: <x>(0)=-0.360253 amplitude=0.360253 32/(9 pi^2)=0.360253 grid period=1.6978 continuum period=1.6977
  well 1: density change below 1e-10: True; well 1+3: max|<x>| below 1e-10: True
  free k=2 dx=0.2: <x>(12)=13.3359 exact=14.0 sigma(12)=3.4085 exact=3.6056 <x>(8)=5.5573 lag(8)=0.4427 k*dx=0.40 v_g=1.9471 first edge frame=None max edge=3.47e-12
  free k=2 dx=0.1: <x>(12)=13.8328 exact=14.0 sigma(12)=3.5552 exact=3.6056 <x>(8)=5.8886 lag(8)=0.1114 k*dx=0.20 v_g=1.9867 first edge frame=None max edge=1.62e-10
  free k=2 dx=0.05: <x>(12)=13.9581 exact=14.0 sigma(12)=3.5929 exact=3.6056 <x>(8)=5.9721 lag(8)=0.0279 k*dx=0.10 v_g=1.9967 first edge frame=None max edge=3.93e-10
     diagnostics: norm, energy drift and continuity all below 1e-11: True
  free k=4 dx=0.2: <x>(12)=32.9744 exact=38.0 sigma(12)=2.8602 exact=3.6056 <x>(8)=18.6583 lag(8)=3.3417 k*dx=0.80 v_g=3.5868 first edge frame=95 max edge=1.49e-01
     same grid, exact in time (expm_multiply): lag(8)=3.3416; norm and energy below 1e-11: True
  free k=4 dx=0.1: <x>(12)=36.1078 exact=38.0 sigma(12)=2.6964 exact=3.6056 <x>(8)=21.1435 lag(8)=0.8565 k*dx=0.40 v_g=3.8942 first edge frame=85 max edge=5.61e-01
  free k=4 dx=0.05: <x>(12)=36.5763 exact=38.0 sigma(12)=2.5138 exact=3.6056 <x>(8)=21.7844 lag(8)=0.2156 k*dx=0.20 v_g=3.9734 first edge frame=82 max edge=6.33e-01
  coherent CN 10 steps/frame: max|<x> - 3 cos t|=0.0067 <x>(4 pi)=3.0000
```

Check against it: −0.3603, 0.3603 and 1.698 (`well 1+2` line); ⟨x⟩(12) = 13.336, 13.833, 13.958 (the three `free k=2` lines) and 3.593 (`sigma(12)` at dx 0.05); 3.9e-10 (`max edge` at k=2 dx=0.05) and «below 1e-11» (the diagnostics line); 3.34 and 3.59 (`free k=4 dx=0.2`: lag(8) and v_g), and the expm_multiply line showing that the lag is spatial; 0.0067 (coherent line). The 【待复核】 marks stay: the lab's Crank–Nicolson with the E_ref shift is re-pinned against the builders in round 2 (Task E2).

- [ ] **Step 4: Commit.**

```bash
git add design/drafts/textbook/15-wave-packets.md
git commit -m "docs(drafts): draft chapter 15 on beats, wave packets and Crank-Nicolson" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

---

### Task E0.7: Chapter 16 draft — 双势阱：隧穿就是拍频

Complexity: judgment

**Files:**
- Create: `design/drafts/textbook/16-double-well.md`

**Interfaces:**
- Consumes: `design/drafts/check_drafts.py`; kit K15 (and the single-well line of K13); anchors `14-finite-well.md#{counting-bound-states,forbidden-region}`, `09-superposition-time.md#{interference,degenerate-controls,misconceptions}`, `11-symmetry-hybridization.md#hybrids-in-the-lab`.
- Produces: anchors `16-double-well.md#{goals,doublets,splitting,tunnelling-beat,two-computations,slow-not-absent,hybrid-analogy,energy-reference,misconceptions,exercises,further-reading}`.

- [ ] **Step 1: Write `design/drafts/textbook/16-double-well.md`** to this spec.
  - **H1:** `# 第 16 章 双势阱：隧穿就是拍频`
  - **Opening:** put two of chapter 14's wells side by side with a gap between them. The levels come in pairs, and a state that starts in the left well flows to the right and back: tunnelling. It is chapter 15's beat, at a frequency set by a very small splitting.
  - `## 学习目标 {#goals}` — five bullets: why the levels come in even/odd pairs; ΔE ∝ e^{−κb}; tunnelling as the two-level beat $P_R(t)=\tfrac12+c\cos(\Delta E\,t/\hbar)$; two independent computations (stationary ΔE and the movie) checking each other; slow tunnelling is still tunnelling, and why Crank–Nicolson subtracts $E_{\mathrm{ref}}$.
  - `## 成对的能级 {#doublets}`:
    - Two square wells of width 1 bohr and depth 10 Ha, separated by a gap b in which V = 0 (V = 0 outside the wells as well); 计算盒壁 at ±8 bohr, Δx = 0.005 bohr. For b = 0 this is exactly chapter 14's 10 Ha well ([第 14 章](14-finite-well.md#counting-bound-states)).
    - Each single-well level splits into an even (lower, no extra node) and an odd (upper) partner; 1D bound levels are never degenerate, so the partners never meet.
    - Cite `[@griffiths2018qm, ch. 2 (pp. 25--90)]`.
    - End with **Figure 16.1**:

```markdown
<figure class="quviz-figure" data-lab="mode=lab1d&exp=double-well&depth=10&sep=0.5&level=1&view=levels&ov=ref" markdown>
**图 16.1** 两个深 10 Ha 的方阱，相隔 b = 0.5 bohr。能级两两成对：最低一对是 −7.8745 Ha 与 −7.5396 Ha，分别是偶宇称（无节点）与奇宇称（一个节点），劈裂 ΔE = 0.3349 Ha。每一对都来自单个方阱的一个能级。
</figure>
```

  - `## 劈裂与间距 {#splitting}`:
    - The exact levels solve a transcendental equation: cosh or sinh in the gap, a cosine and sine in each well, $\psi'+\kappa\psi=0$ outside. This table (write it exactly; the two ratio cells are analytic):

      | 间距 $b$（bohr） | 超越方程的 $\Delta E$（Ha） | 网格上的 $\Delta E$（Ha） | 与下一行之比 |
      |---|---|---|---|
      | 0.5 | 0.334929 | 0.334939 | 7.110 |
      | 1.0 | 0.0471037 | 0.047107 | 7.119 |
      | 1.5 | 0.0066167 | 0.006617 | — |

    - The ratio per 0.5 bohr is close to $e^{\kappa\cdot0.5}=7.12$ with $\kappa=\sqrt{2\times7.705}\approx3.93\ \text{bohr}^{-1}$ from the ground level −7.705 Ha of one well of width 1 bohr: $\Delta E\propto e^{-\kappa b}$.
  - `## 隧穿就是拍频 {#tunnelling-beat}`:
    - With the sign convention both lowest states have their first lobe positive, so $(\psi_0+\psi_1)/\sqrt2$ sits in the left well. Then $P_R(t)=\tfrac12+c\cos(\Delta E\,t/\hbar)$ with $c=\langle\psi_0\vert w_R\vert\psi_1\rangle$ close to −½.
    - Half a beat period, $\pi\hbar/\Delta E\approx9.38\,\hbar/E_h$ for b = 0.5 bohr, carries the probability to the right well; by t = 40 it has come back down to 0.1676.
    - End with **Figure 16.2**:

```markdown
<figure class="quviz-figure" data-lab="mode=lab1d&exp=double-well-tunnelling&sep=0.5&frame=28&view=density&ov=mean" markdown>
**图 16.2** 从左阱出发的态：最低两个定态的等权叠加。t = 9.33 ħ/Eₕ（第 28 帧，约半个拍周期）时，99.3 % 的概率已经在右阱；开始时右阱只有 0.7 %。
</figure>
```

  - `## 两个独立的计算 {#two-computations}`:
    - ΔE comes from the stationary eigensolver; $P_R(t)$ comes from stepping the time-dependent equation with Crank–Nicolson. Neither uses the other, and they agree.
    - End with **Figure 16.3**:

```markdown
<figure class="quviz-figure" data-lab="mode=lab1d&exp=double-well-tunnelling&sep=0.5&view=observable" markdown>
**图 16.3** 右阱概率 $P_R(t)$（实线）与两能级公式（虚线）在整段 40 ħ/Eₕ 里重合，最大相差不到 1e-5。公式里的能级差来自定态计算，曲线来自一步步推进的电影：两个独立的计算互相印证，预测周期 18.76 ħ/Eₕ。
</figure>
```

  - `## 慢，但不是没有 {#slow-not-absent}`:
    - For b = 1.5 bohr the period is about 950 ħ/Eₕ; the run of 40 ħ/Eₕ covers only its first few percent.
    - End with **Figure 16.4**:

```markdown
<figure class="quviz-figure" data-lab="mode=lab1d&exp=double-well-tunnelling&sep=1.5&frame=120&view=density&ov=mean" markdown>
**图 16.4** 把两阱的间距拉大到 b = 1.5 bohr，劈裂缩小到约五十分之一，拍周期将近一千 ħ/Eₕ。同样过了 40 ħ/Eₕ，右阱的概率只有 1.75 %：隧穿变慢了，但并没有消失。
</figure>
```

  - `## 与杂化轨道的联系 {#hybrid-analogy}`:
    - The left-localised state is the 1D analogue of the sp hybrid $(\psi_{2s}+\psi_{2p_z})/\sqrt2$ of [第 11 章](11-symmetry-hybridization.md#hybrids-in-the-lab) and [第 9 章](09-superposition-time.md#degenerate-controls). In hydrogen $E_{2s}=E_{2p}$, ΔE = 0, and the lopsided density never moves; in the double well ΔE ≠ 0 and it tunnels with period $2\pi\hbar/\Delta E$, which diverges as ΔE → 0.
  - `## Crank–Nicolson 的能量参照 {#energy-reference}`:
    - Adding a constant to V changes no physics but changes Crank–Nicolson's phase error, which depends on $(E-E_{\mathrm{ref}})\Delta t$. For b = 0.5 bohr with 34 steps per frame, stepping H itself would leave the movie up to 7.8e-3 away from the two-level formula; stepping $H-E_{\mathrm{ref}}$, as the lab does, leaves 1.2e-6.
    - The lab shows $E_{\mathrm{ref}}$ in the 场景契约 tab.
  - `## 常见误区 {#misconceptions}` — exactly these two:
    - `!!! warning "误区：隧穿振荡说明电子在两个阱之间来回穿梭"` — body: the state is one wavefunction whose density flows continuously between the wells; at no moment is the electron 「在左阱」 or 「在右阱」; a position measurement finds the whole electron on one side with probabilities $P_L$ and $P_R$. Same point as [第 9 章](09-superposition-time.md#misconceptions).
    - `!!! warning "误区：两个阱离得足够远，粒子就不会隧穿"` — body: ΔE falls like $e^{-\kappa b}$ but stays nonzero; the beat only gets slower (图 16.4).
  - `## 思考题 {#exercises}` — exactly these four:
    - `??? question "思考题 16.1：用表中的数验证劈裂随间距按指数减小"` Answer: ratios 7.110 and 7.119 against $e^{\kappa/2}=e^{1.96}\approx7.12$ with $\kappa=\sqrt{2\times7.705}\approx3.93$.
    - `??? question "思考题 16.2：b = 0.5 bohr 时，从左阱出发多久以后概率几乎全在右阱？"` Answer: half a period, $\pi/0.3349\approx9.38\,\hbar/E_h$; 图 16.2 at t = 9.33 ħ/Eₕ shows 99.3 %.
    - `??? question "思考题 16.3：给势能加一个常数，为什么物理不变，Crank–Nicolson 的误差却会变？"` Answer: a constant shifts every energy and only multiplies ψ by a global phase; Crank–Nicolson's phase error per step depends on $(E-E_{\mathrm{ref}})\Delta t$, which the shift changes.
    - `??? question "思考题 16.4：氢原子的 2s + 2p_z 态也偏向一侧，为什么它不隧穿？"` Answer: its two terms are degenerate, ΔE = 0, the period is infinite ([第 9 章](09-superposition-time.md#degenerate-controls)).
  - `## 延伸阅读 {#further-reading}`: [第 9 章](09-superposition-time.md#interference)：干涉项与拍频；[第 11 章](11-symmetry-hybridization.md#hybrids-in-the-lab)：实验室里的杂化；[第 14 章](14-finite-well.md#forbidden-region)：禁区与尾巴；one sentence with `[@griffiths2018qm, ch. 2 (pp. 25--90)]`.
  - **Body numbers.** Analytic or kit (allowed): the root column 0.334929, 0.0471037, 0.0066167, the ratios 7.110 and 7.119, 7.12, κ ≈ 3.93, −7.705, 9.38, about 950, 7.8e-3 (kit K15), 34, 40. Caption repeats: 0.3349, 9.33, 99.3 %, 18.76. **Prose literals (write exactly):** `0.334939`, `0.047107`, `0.006617`, `0.1676`, `1.2e-6`.
  - **Citations (only):** `[@griffiths2018qm, ch. 2 (pp. 25--90)]`.

- [ ] **Step 2: Run the drafts checker.**

Run: `uv run --locked --no-sync python -B design/drafts/check_drafts.py 16-double-well.md`
Expected: `OK 16-double-well.md (<120–240> lines, 0 x 【待复核】)` followed by exactly:

```text
  图 16.1: 10 0.5 −7.8745 −7.5396 0.3349
  图 16.2: 9.33 28 99.3 % 0.7 %
  图 16.3: 40 1e-5 18.76
  图 16.4: 1.5 40 1.75 %
```

- [ ] **Step 3: Physics self-check.** Run: `uv run --locked --no-sync python -B design/review-kit/m2/run_kit.py K15`
Expected:

```text
K15 chapter 16: double well
  b=0.5: roots=[-7.874581, -7.539651, -2.342500, -1.006891] grid=[-7.874527, -7.539588, -2.342543, -1.006954] dE root=0.3349295 grid=0.3349389 period 2 pi/dE=18.76
  b=1.0: roots=[-7.728532, -7.681428, -2.059016, -1.592944] grid=[-7.728474, -7.681367, -2.059055, -1.592988] dE root=0.0471037 grid=0.0471069 period 2 pi/dE=133.39
  b=1.5: roots=[-7.708316, -7.701699, -1.942058, -1.769707] grid=[-7.708256, -7.701639, -1.942097, -1.769747] dE root=0.0066167 grid=0.0066174 period 2 pi/dE=949.60
  ratios 7.110 7.119 e^(kappa/2)=7.119 kappa=3.9256
  b=0 is the finite well V0=10: [-9.180244, -6.779036, -3.054300] vs roots [-9.180260, -6.779060, -3.054234]
  tunnelling b=0.5: c=-0.49322 P_R(0)=0.00678 max=0.99316 at frame 28 (t=9.3333) P_R(40)=0.16757 two-level within 1e-5: True flux identity within 1e-11: True
     max|P_R - two-level|: CN on H - E_ref 1.2e-06, CN on H itself 7.8e-03
  tunnelling b=1.0: c=-0.49921 P_R(0)=0.00079 max=0.65394 at frame 120 (t=40.0000) P_R(40)=0.65394 two-level within 1e-5: True flux identity within 1e-11: True
  tunnelling b=1.5: c=-0.49989 P_R(0)=0.00011 max=0.01752 at frame 120 (t=40.0000) P_R(40)=0.01752 two-level within 1e-5: True flux identity within 1e-11: True
```

Check against it: −7.8745, −7.5396, 0.3349 (`b=0.5` grid levels and dE); the table (dE root and grid for b = 0.5, 1.0, 1.5 rounded to the printed digits); 7.110, 7.119, 7.12, 3.93 (`ratios` line); 18.76 (`period 2 pi/dE` for b = 0.5); 0.7 %, 99.3 % at frame 28, t = 9.33, 0.1676 at t = 40 (`tunnelling b=0.5`); 1.75 % (`tunnelling b=1.5`); 1.2e-6 and 7.8e-3 (the `max|P_R - two-level|` line); about 950 (`period 2 pi/dE=949.60`).

- [ ] **Step 4: Commit.**

```bash
git add design/drafts/textbook/16-double-well.md
git commit -m "docs(drafts): draft chapter 16 on the double well and tunnelling as a beat" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

---

### Task E0.8: Chapter 17 draft — 势垒散射：隧穿与动量平均

Complexity: judgment

**Files:**
- Create: `design/drafts/textbook/17-barrier-scattering.md`

**Interfaces:**
- Consumes: `design/drafts/check_drafts.py`; kit K16; anchors `08-probability-current.md#continuity`, `10-experiment.md#repeated-measurements`, `15-wave-packets.md#wave-packets`.
- Produces: anchors `17-barrier-scattering.md#{goals,plane-wave-transmission,packet-transmission,momentum-average,two-measurements,over-barrier,interference,scattering-completion,misconceptions,exercises,further-reading}`; the `further-reading` section is where Task E5 adds the one Goldberg sentence.

- [ ] **Step 1: Write `design/drafts/textbook/17-barrier-scattering.md`** to this spec.
  - **H1:** `# 第 17 章 势垒散射：隧穿与动量平均`
  - **Opening:** the last potential is a square barrier. A packet without enough energy still partly gets through; a packet with plenty of energy is still partly reflected. The chapter measures the transmission in two independent ways and explains why a packet's transmission is not the plane-wave transmission at its carrier energy.
  - `## 学习目标 {#goals}` — five bullets: write the plane-wave transmission 𝒯(E) for E below, at and above V₀; read a transmission probability as a prediction for repeated experiments; measure it by the right-side probability and by the accumulated flux and explain why they agree; write a packet's transmission as the momentum average 𝒯̄; decide when scattering is 「完成」 and how large the box must be.
  - `## 平面波的透射率 {#plane-wave-transmission}`:
    - Barrier $V=V_0$ on $\lvert x\rvert\lt w/2$. For $E\lt V_0$: $\mathcal T=\big[1+\frac{V_0^2\sinh^2(\kappa w)}{4E(V_0-E)}\big]^{-1}$, $\kappa=\sqrt{2(V_0-E)}$; for $E=V_0$: $\mathcal T=1/(1+V_0w^2/2)$; for $E\gt V_0$: $\mathcal T=\big[1+\frac{V_0^2\sin^2(qw)}{4E(E-V_0)}\big]^{-1}$, $q=\sqrt{2(E-V_0)}$.
    - Cite `[@griffiths2018qm, ch. 2 (pp. 25--90)]`.
  - `## 波包穿过势垒 {#packet-transmission}`:
    - The lab: $V_0$ = 1 Ha, widths 0.5, 1 and 2 bohr, Gaussian packets with σ₀ = 5 bohr starting at x₀ = −25 bohr, carrier energy $\varepsilon_0=k_0^2/2$ of 0.5, 1 or 2 Ha, 计算盒壁 at ±90 bohr, Δx = 0.05 bohr, $t_{\mathrm{end}}=55/k_0$, Δt at most 0.02. The barrier edges sit on nodes; $P_L$, the probability inside the barrier and $P_R$ use cell-overlap weights.
    - A transmission probability predicts the fraction of repeated experiments that find the electron on the right ([第 10 章](10-experiment.md#repeated-measurements)).
    - End with **Figure 17.1**:

```markdown
<figure class="quviz-figure" data-lab="mode=lab1d&exp=barrier&height=1&energy=0.5&width=1&frame=120&view=density&ov=mean" markdown>
**图 17.1** 高 1 Ha、宽 1 bohr 的方势垒。入射波包的载波能量 ε₀ = 0.5 Ha，只有势垒高度的一半。散射结束时（t = 55 ħ/Eₕ），右侧仍有 42.0 % 的概率，其余 58.0 % 被反射回左侧。
</figure>
```

  - `## 动量平均 {#momentum-average}`:
    - The packet's $\lvert\phi(k)\rvert^2$ is a Gaussian about $k_0$ with $\sigma_k=1/(2\sigma_0)=0.1\ \text{bohr}^{-1}$ ([第 15 章](15-wave-packets.md#wave-packets)); its transmission is $\bar{\mathcal T}=\int_0^\infty\lvert\phi(k)\rvert^2\,\mathcal T(k^2/2)\,dk$.
    - Deep in the tunnelling regime 𝒯 grows almost exponentially with k, so for the 2 bohr barrier the average exceeds $\mathcal T(\varepsilon_0)$ by about 7.5 %; for the 1 bohr barrier the two differ only in the fourth decimal (0.41976 and 0.41997).
  - `## 两种独立的测量 {#two-measurements}`:
    - (1) $P_R(t_{\mathrm{end}})$; (2) the accumulated flux through the right edge $x=w/2$, $\Phi(t)=\sum\Delta t\,\tfrac12\big(J_{c-1/2}+J_{c+1/2}\big)$. Continuity ([第 8 章](08-probability-current.md#continuity)) gives $P_R(t)-P_R(0)=\Phi(t)$; the lab's discrete version holds as an identity at every frame.
    - End with **Figure 17.2**:

```markdown
<figure class="quviz-figure" data-lab="mode=lab1d&exp=barrier&height=1&energy=0.5&width=2&view=observable" markdown>
**图 17.2** 势垒加宽到 2 bohr。右侧概率 $P_R(t)$ 与流过势垒右缘的累积通量 $\Phi(t)$ 是两种独立的测量，它们重合并稳定在 0.0760。这个值等于按波包的动量分布平均的透射率 0.07597，却比载波能量处的平面波透射率 0.07065 高：波包里动量较大的成分更容易穿过。
</figure>
```

  - `## 越过势垒也会反射 {#over-barrier}`:
    - For $\varepsilon_0=2V_0$ the plane-wave transmission is 0.8913; the packet is partly reflected (图 17.3). 𝒯 = 1 only at the resonances $qw=n\pi$.
    - End with **Figure 17.3**:

```markdown
<figure class="quviz-figure" data-lab="mode=lab1d&exp=barrier&height=1&energy=2&width=1&frame=120&view=density&ov=mean" markdown>
**图 17.3** 载波能量 ε₀ = 2 Ha，是势垒高度的两倍，仍有 11.1 % 的概率被反射回左侧；经典粒子在这里会全部越过势垒。
</figure>
```

  - `## 碰撞时的干涉 {#interference}`:
    - Incident and reflected waves add: $\lvert e^{ik_0x}+re^{-ik_0x}\rvert^2=1+\lvert r\rvert^2+2\lvert r\rvert\cos(2k_0x+\varphi)$, fringes spaced by $\pi/k_0$, half a de Broglie wavelength.
    - End with **Figure 17.4**:

```markdown
<figure class="quviz-figure" data-lab="mode=lab1d&exp=barrier&height=1&energy=0.5&width=1&frame=60&view=density" markdown>
**图 17.4** 回到 ε₀ = 0.5 Ha。波包正撞上势垒时（t = 27.5 ħ/Eₕ），入射波与反射波在势垒左侧叠出干涉条纹，相邻亮纹相距约 3.14 bohr，也就是半个德布罗意波长 π/k₀。
</figure>
```

  - `## 散射何时完成 {#scattering-completion}`:
    - Read $P_R$ only after the packet has left the barrier region: $t_{\mathrm{end}}=55/k_0$ carries the centre from −25 bohr to about +30 bohr; the slow components of the momentum spread arrive later. The walls at ±90 bohr keep the edge band below 1e-6 for the whole run, so no 「触墙」 tick appears (chapter 18 shows one).
  - `## 常见误区 {#misconceptions}` — exactly these three:
    - `!!! warning "误区：透射 42 % 表示 42 % 的电子穿过了势垒"` — body: one position measurement always finds the whole electron on one side; 42 % is the probability of finding it on the right, i.e. the fraction over many identically prepared electrons ([第 10 章](10-experiment.md#repeated-measurements)).
    - `!!! warning "误区：能量高于势垒，就一定全部通过"` — body: waves are partly reflected at every step of the potential; 图 17.3.
    - `!!! warning "误区：波包的透射率就是载波能量处的平面波透射率"` — body: a packet carries a spread of momenta; its transmission is the average $\bar{\mathcal T}$; 图 17.2.
  - `## 思考题 {#exercises}` — exactly these four:
    - `??? question "思考题 17.1：ε = V₀ 时平面波的透射率是多少？"` Answer: both formulas tend to $\mathcal T=1/(1+V_0w^2/2)$, which is 2/3 for $V_0$ = 1 Ha and w = 1 bohr; the lab's packet with $\varepsilon_0$ = 1 Ha on that barrier ends with 0.665 on the right, slightly below because it averages 𝒯 over the kink at $E=V_0$.
    - `??? question "思考题 17.2：为什么右侧概率与累积通量一定相等？"` Answer: $dP_R/dt=j(w/2)$ by continuity; integrating from 0 to t gives $P_R(t)-P_R(0)=\Phi(t)$; the lab builds $\Phi$ from the same half-step currents as its continuity check, so the identity holds step by step.
    - `??? question "思考题 17.3：为什么要等到 t = 55/k₀ 才读透射率？"` Answer: before that part of the packet is still inside or next to the barrier; the slower components need longer; reading too early mixes transmitted and not-yet-scattered probability.
    - `??? question "思考题 17.4：为什么宽势垒上动量平均的透射率比载波能量处的大？"` Answer: $\ln\mathcal T\approx-2\kappa w$ makes 𝒯 grow almost exponentially with k; averaging such a convex function over a symmetric spread raises it (Jensen); the thicker the barrier, the stronger the curvature.
  - `## 延伸阅读 {#further-reading}`: [第 8 章](08-probability-current.md#continuity)：连续性方程；[第 10 章](10-experiment.md#repeated-measurements)：重复测量；[第 15 章](15-wave-packets.md#wave-packets)：波包与 Fourier 变换；one sentence with `[@griffiths2018qm, ch. 2 (pp. 25--90)]` (scattering in one dimension).
  - **Body numbers.** Analytic or kit (allowed): the 𝒯 formulas, 0.1, 7.5 %, 0.41976, 0.41997, 0.8913, 2/3, 55/k₀, −25, +30, ±90, 1e-6. Caption repeats: 42.0 % (write the misconception title with 42 % as given), 0.0760, 0.07597, 0.07065, 11.1 %, 3.14. **Prose literals (write exactly):** `0.665`.
  - **Citations (only):** `[@griffiths2018qm, ch. 2 (pp. 25--90)]`.

- [ ] **Step 2: Run the drafts checker.**

Run: `uv run --locked --no-sync python -B design/drafts/check_drafts.py 17-barrier-scattering.md`
Expected: `OK 17-barrier-scattering.md (<120–240> lines, 0 x 【待复核】)` followed by exactly:

```text
  图 17.1: 1 1 0.5 55 42.0 % 58.0 %
  图 17.2: 2 0.0760 0.07597 0.07065
  图 17.3: 2 11.1 %
  图 17.4: 0.5 27.5 3.14
```

- [ ] **Step 3: Physics self-check.** Run: `uv run --locked --no-sync python -B design/review-kit/m2/run_kit.py K16`
Expected:

```text
K16 chapter 17: barrier scattering
  eps0=0.5 w=1: k0=1.0000 T=55.0000 steps/frame=23 P_R(T)=0.41974 P_L(T)=0.58024 Phi(T)=0.41974 Tbar=0.41976 T(eps0)=0.41997 Tbar/T(eps0)-1=-0.0005 |P_R-Tbar|=1.1e-05 flux identity within 1e-11: True edge below 1e-6: True
     t at frame 60=27.5000 half de Broglie wavelength pi/k0=3.1416
  eps0=0.5 w=2: k0=1.0000 T=55.0000 steps/frame=23 P_R(T)=0.07597 P_L(T)=0.92403 Phi(T)=0.07597 Tbar=0.07597 T(eps0)=0.07065 Tbar/T(eps0)-1=+0.0753 |P_R-Tbar|=1.4e-06 flux identity within 1e-11: True edge below 1e-6: True
  eps0=1 w=1: k0=1.4142 T=38.8909 steps/frame=17 P_R(T)=0.66459 P_L(T)=0.33541 Phi(T)=0.66458 Tbar=0.66447 T(eps0)=0.66667 Tbar/T(eps0)-1=-0.0033 |P_R-Tbar|=1.2e-04 flux identity within 1e-11: True edge below 1e-6: True
  eps0=2 w=1: k0=2.0000 T=27.5000 steps/frame=12 P_R(T)=0.88938 P_L(T)=0.11062 Phi(T)=0.88938 Tbar=0.88923 T(eps0)=0.89130 Tbar/T(eps0)-1=-0.0023 |P_R-Tbar|=1.5e-04 flux identity within 1e-11: True edge below 1e-6: True
```

Check against it: t = 55, 42.0 % and 58.0 % (`eps0=0.5 w=1`: T, P_R(T), P_L(T)); 0.0760, 0.07597, 0.07065 and +7.5 % (`eps0=0.5 w=2`: P_R(T), Tbar, T(eps0), Tbar/T(eps0)-1); 0.41976 and 0.41997 (`eps0=0.5 w=1`); 0.665 and 2/3 (`eps0=1 w=1`: P_R(T) = 0.66459, T(eps0) = 0.66667); 11.1 % and 0.8913 (`eps0=2 w=1`: P_L(T), T(eps0)); 27.5 and 3.14 (the frame-60 line); «edge below 1e-6: True» everywhere.

- [ ] **Step 4: Commit.**

```bash
git add design/drafts/textbook/17-barrier-scattering.md
git commit -m "docs(drafts): draft chapter 17 on barrier scattering and momentum averaging" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

---

### Task E0.9: Chapter 18 draft — 周期边界与分裂算符：怎样判断结果可信

Complexity: judgment

**Files:**
- Create: `design/drafts/textbook/18-periodic-split-operator.md`

**Interfaces:**
- Consumes: `design/drafts/check_drafts.py`; kit K17 (and K14 for the coherent state); anchors `02-hydrogen-levels.md#quantum-numbers`, `04-real-complex.md#basis-change`, `08-probability-current.md#complex-states`, `11-symmetry-hybridization.md#basis-freedom`, `15-wave-packets.md#{crank-nicolson,coherent-state}`; the page `../project/roadmap.md`.
- Produces: anchors `18-periodic-split-operator.md#{goals,ring,degenerate-basis,split-operator,walls-and-wrap,conservation-vs-accuracy,checklist,next,misconceptions,exercises,further-reading}`.

- [ ] **Step 1: Write `design/drafts/textbook/18-periodic-split-operator.md`** to this spec.
  - **H1:** `# 第 18 章 周期边界与分裂算符：怎样判断结果可信`
  - **Opening:** the last chapter changes two things, the boundary and the algorithm. Joining the ends of the grid gives a ring whose levels come in degenerate pairs; the split-operator method is exact when the potential vanishes. The chapter ends by collecting the book's checks into one trust checklist.
  - `## 学习目标 {#goals}` — five bullets: why ring levels come in degenerate pairs and why the 1D non-degeneracy theorem does not apply on a ring; choose a complex or a real basis in a degenerate pair and state each basis's current; tell reflection at a Dirichlet wall from wrap-around on a periodic grid; write one Strang split step and say when it is exact; compare the time-step errors of Crank–Nicolson and the split operator on the same coherent state and judge a 1D result with the checklist.
  - `## 环 {#ring}`:
    - A periodic grid on $[0,2\pi)$ with 64 points (两端相接), V = 0, the three-point Laplacian closed around the ring.
    - Continuum: $\psi_m=e^{imx}/\sqrt{2\pi}$, $E_m=m^2/2$, integer m (the same argument as the azimuthal quantisation of [第 2 章](02-hydrogen-levels.md#quantum-numbers)); current $j=m/(2\pi)$.
    - Grid: $E_m=\frac{2}{\Delta x^2}\sin^2\frac{m\Delta x}{2}$, 0.08 %, 0.32 % and 0.72 % below $m^2/2$ for m = 1, 2, 3; the discrete edge current $\sin(m\Delta x)/(2\pi\Delta x)$ is 0.16 %, 0.64 % and 1.44 % below $m/(2\pi)$.
    - The lab orders the complex-basis states m = 0, +1, −1, +2, −2, +3, −3 (a fixed order: energy cannot order a degenerate pair) and draws |ψ|² solid with Re and Im dashed.
    - End with **Figure 18.1**:

```markdown
<figure class="quviz-figure" data-lab="mode=lab1d&exp=ring&basis=complex&level=1&view=levels" markdown>
**图 18.1** 一个两端相接的环，取 64 个格点。复基里角动量相反的两个态能量相同，两两简并。选中的是最低激发对里沿正方向转的那个态：能量 0.4996 Ha（连续解 0.5 Ha），概率流 0.1589 (ħ/Eₕ)⁻¹，比连续解的 0.1592 略小，与能量一样来自三点差分。
</figure>
```

  - `## 简并与基的选择 {#degenerate-basis}`:
    - $\pm m$ are degenerate, so any combination is an eigenstate. The complex basis $e^{\pm imx}$ diagonalises the momentum (currents $\pm m/(2\pi)$); the real basis $\cos mx$, $\sin mx$ diagonalises the reflection $x\to-x$ (current 0, 2m nodes). Same choice as $p_x$, $p_y$ versus $m=\pm1$ ([第 4 章](04-real-complex.md#basis-change)) and the basis freedom of [第 11 章](11-symmetry-hybridization.md#basis-freedom); the currents continue [第 8 章](08-probability-current.md#complex-states).
    - The eigensolver alone cannot pick a basis; the lab diagonalises the chosen symmetry inside each pair. The static catalogue also has the real basis.
    - No contradiction with 1D non-degeneracy: that theorem needs ψ → 0 at both ends or walls; a ring has no ends.
  - `## 分裂算符 {#split-operator}`:
    - $e^{-iH\Delta t}\approx e^{-iV\Delta t/2}\,e^{-iT\Delta t}\,e^{-iV\Delta t/2}$ (Strang): error $O(\Delta t^3)$ per step, $O(\Delta t^2)$ over a fixed time. On a periodic grid the kinetic factor is exact in Fourier space (FFT). Every factor is unitary, so the norm is kept; the energy, computed with the spectral kinetic operator, oscillates with an $O(\Delta t^2)$ amplitude — an oscillation, not a drift.
    - For V = 0 the split is exact in time and the spectral kinetic energy is exact for the grid's plane waves.
    - Cite `[@feit1982-spectral]`.
  - `## 墙与绕回 {#walls-and-wrap}`:
    - A packet that reaches a 计算盒壁 reflects (the k₀ = 4 packet of 第 15 章, 图 18.2); on a periodic grid it leaves one end and comes back through the other (图 18.3). Across the seam a linear mean is wrong, so the lab reports the circular centroid (the angle of $\langle e^{2\pi i(x-a)/L}\rangle$).
    - Neither boundary is open space; absorbing boundaries are for the next milestone.
    - End with **Figure 18.2** and then **Figure 18.3**:

```markdown
<figure class="quviz-figure" data-lab="mode=lab1d&exp=free-packet&k=4&dx=0.05&frame=120&view=density&ov=ref" markdown>
**图 18.2** 第 15 章的自由波包，k₀ = 4 bohr⁻¹、Δx = 0.05 bohr，计算盒只到 ±40 bohr。从第 82 帧（t = 8.2 ħ/Eₕ）起，盒壁带里的概率越过阈值，时间轴上出现「触墙」刻度；到 t = 12 ħ/Eₕ，波包已被盒壁反射，数值解与自由空间的解析解（虚线）完全不同。
</figure>
```

```markdown
<figure class="quviz-figure" data-lab="mode=lab1d&exp=ring-packet&k=4&frame=120&view=density&ov=ref" markdown>
**图 18.3** 同样的波包放在周期网格 [−40, 40) bohr 上，用分裂算符推进：波包从右端出去，又从左端进来。t = 12 ħ/Eₕ 时，它的圆周质心在 38.000 bohr【待复核】。势为零时分裂算符的动能步是精确的，数值解与周期化的解析解（虚线）逐点重合。
</figure>
```

  - `## 守恒不等于准确 {#conservation-vs-accuracy}`:
    - The coherent state of [第 15 章](15-wave-packets.md#coherent-state) with one step per frame: Crank–Nicolson keeps norm and energy to 1e-13, but its phase error makes ⟨x⟩ drift away (图 18.4). With the time made exact on the same grid the deviation would be about 0.002 bohr, so almost all of it is the time step; without the $E_{\mathrm{ref}}$ shift ([第 15 章](15-wave-packets.md#crank-nicolson)) it would reach 2.4929 bohr.
    - The split operator at the same step (图 18.5): the energy oscillates by a relative 2.5e-3 and shrinks to 2.5e-5 with ten steps per frame, a factor of a hundred as $\Delta t^2$ predicts, while the largest deviation of ⟨x⟩ from $x_0\cos t$ is only 0.015 bohr (write this number here in the body, not in the caption: the lab shows it in the observable view, and 图 18.5 opens the diagnostics view). This advantage belongs to quadratic potentials: Strang splitting maps a Gaussian to a Gaussian and only renormalises the frequency, $\omega_{\mathrm{eff}}=\arccos(1-\Delta t^2/2)/\Delta t\approx\omega(1+\Delta t^2/24)$, a relative 4.6e-4 at Δt = π/30, which over 4π accumulates to a lag of about 0.017 bohr.
    - End with **Figure 18.4** and then **Figure 18.5**:

```markdown
<figure class="quviz-figure" data-lab="mode=lab1d&exp=coherent-state&x0=3&scheme=crank-nicolson&substeps=1&view=observable" markdown>
**图 18.4** 第 15 章的相干态，Crank–Nicolson 每帧只走 1 步。⟨x⟩ 偏离经典解最多 0.4151 bohr，最后一帧只摆到 2.8883 bohr，而诊断账本里的范数和能量都守恒到舍入误差的水平：守恒不等于准确。警告带提示时间步太大，这是有意的演示。
</figure>
```

```markdown
<figure class="quviz-figure" data-lab="mode=lab1d&exp=coherent-state&x0=3&scheme=split-operator&substeps=1&view=diagnostics" markdown>
**图 18.5** 同样每帧 1 步，换成分裂算符。能量不再逐位守恒，而是以相对 2.5e-3 的幅度起伏——这是 O(Δt²) 的起伏，不是漂移；⟨x⟩ 却几乎贴着精确轨迹（观测量视图）。这个优势是二次势特有的：分裂算符把高斯波包映成高斯波包，只把振动频率改了一点点，不能推广到一般的势。
</figure>
```

  - `## 可信度清单 {#checklist}` — a list of the checks the lab runs and the chapter where each was introduced: the exact discrete spectrum (relative 1e-12; 第 12 章); node count = level (第 12 章); observed order p ≈ 2 and Richardson (第 12 章); box estimate and the 「盒」 flag (第 13 章); resolution — at least 5 points per half wavelength for levels, $k_{\max}\Delta x\le0.5$ for Crank–Nicolson, $k_{\max}\lt\pi/\Delta x$ for the split operator; norm, energy and continuity (1e-10; the split operator warns when its relative energy oscillation exceeds 1e-3); the edge band (1e-6); the Crank–Nicolson step $3\Delta H\,\Delta t/2\le0.15$; and cross-checks by two independent routes (ΔE against the beat period, $P_R$ against Φ, Crank–Nicolson against the split operator). The warning strip quotes the first warning verbatim and names deliberate demonstrations.
  - `## 展望 {#next}` — plain text, no dates: the radial equation for $u=rR$ is a one-dimensional problem on a half-line (the Coulomb origin); absorbing boundaries; two- and three-dimensional grids. Link [开发路线图](../project/roadmap.md).
  - `## 常见误区 {#misconceptions}` — exactly these two:
    - `!!! warning "误区：分裂算符总比 Crank–Nicolson 准"` — body: 图 18.5 is quadratic-potential luck: a Gaussian stays Gaussian and only the frequency shifts; in a general potential the non-commuting kinetic and potential terms leave a splitting error; which method is better depends on the potential, the boundary and the step (思考题 18.1).
    - `!!! warning "误区：周期边界就相当于无限大的空间"` — body: a periodic grid is a ring; a packet comes back and overlaps itself (图 18.3); open space needs a much larger box or absorbing boundaries.
  - `## 思考题 {#exercises}` — exactly these four:
    - `??? question "思考题 18.1：推导 Strang 分裂在谐振子上的有效频率 ω_eff = arccos(1 − Δt²/2)/Δt"` Answer: with ω = 1 one step is a half kick $p\to p-x\Delta t/2$, a drift $x\to x+p\Delta t$ and a half kick; for ⟨x⟩ and ⟨p⟩ this is the matrix (write it as indented display math `$$…$$`, as chapter 10 does inside an answer) $\begin{pmatrix}1-\Delta t^2/2&\Delta t\\-\Delta t(1-\Delta t^2/4)&1-\Delta t^2/2\end{pmatrix}$ with determinant 1 and trace $2-\Delta t^2$, so its eigenvalues are $e^{\pm i\omega_{\mathrm{eff}}\Delta t}$ with $\cos(\omega_{\mathrm{eff}}\Delta t)=1-\Delta t^2/2$; expanding, $\omega_{\mathrm{eff}}\approx1+\Delta t^2/24$, 4.6e-4 at Δt = π/30, and over t = 4π the phase slips by about 5.7e-3, i.e. ⟨x⟩ = 3 cos(…) lags by about 0.017 bohr.
    - `??? question "思考题 18.2：一维束缚态不简并，为什么环上的能级却两两简并？"` Answer: two solutions with the same E that both vanish at an end have a zero Wronskian and are proportional; a ring has no end, and periodicity admits $e^{\pm imx}$.
    - `??? question "思考题 18.3：每帧从 1 步加到 10 步，分裂算符的能量起伏缩小多少？"` Answer: the step shrinks tenfold and the $O(\Delta t^2)$ oscillation a hundredfold; the lab shows 2.5e-3 and 2.5e-5.
    - `??? question "思考题 18.4：拿到一个新的一维数值结果，你会先做哪几项检查？"` Answer: the checklist above, in the order: reference (exact or discrete spectrum), convergence order, box, conservation and continuity, edge band, resolution and time step, an independent second method.
  - `## 延伸阅读 {#further-reading}`: [第 2 章](02-hydrogen-levels.md#quantum-numbers)：方位角量子化；[第 4 章](04-real-complex.md#basis-change)：基变换；[第 11 章](11-symmetry-hybridization.md#basis-freedom)：简并子空间里的基自由；[第 8 章](08-probability-current.md#complex-states)：复本征态的环流；one sentence with `[@feit1982-spectral]` and one with `[@griffiths2018qm, ch. 2 (pp. 25--90)]`.
  - **Body numbers.** Analytic or kit (allowed): 64, the ring percentages 0.08, 0.32, 0.72, 0.16, 0.64, 1.44 %, $m/(2\pi)$, 0.002 (kit K17: 0.0023), 2.4929, 4.6e-4, 5.7e-3, 0.017, π/30, 4π, 1e-12, 1e-10, 1e-3, 1e-6, 0.5, 0.15, 5. Caption repeats: 2.5e-3, 0.4151, 2.8883, 82, 8.2, 38.000. **Prose literals (write exactly):** `1e-13`, `2.5e-5`, `0.015`.
  - **Citations (only):** `[@feit1982-spectral]`, `[@griffiths2018qm, ch. 2 (pp. 25--90)]`.

- [ ] **Step 2: Run the drafts checker.**

Run: `uv run --locked --no-sync python -B design/drafts/check_drafts.py 18-periodic-split-operator.md`
Expected: `OK 18-periodic-split-operator.md (<120–240> lines, 1 x 【待复核】)` followed by exactly:

```text
  图 18.1: 64 0.4996 0.5 0.1589 0.1592
  图 18.2: 4 0.05 40 82 8.2 12
  图 18.3: −40 40 12 38.000
  图 18.4: 1 0.4151 2.8883
  图 18.5: 1 2.5e-3
```

- [ ] **Step 3: Physics self-check.** Run: `uv run --locked --no-sync python -B design/review-kit/m2/run_kit.py K17`
Expected:

```text
K17 chapter 18: ring, wrap-around, CN versus split operator
  ring N=64 m=0: E=0.000000 (m^2/2=0.0) j=0.000000 (m/2pi=0.000000)
  ring N=64 m=1: E=0.499599 (m^2/2=0.5) j=0.158899 (m/2pi=0.159155) rel E=-0.0803% rel j=-0.1606%
  ring N=64 m=2: E=1.993583 (m^2/2=2.0) j=0.316269 (m/2pi=0.318310) rel E=-0.3209% rel j=-0.6413%
  ring N=64 m=3: E=4.467565 (m^2/2=4.5) j=0.470592 (m/2pi=0.477465) rel E=-0.7208% rel j=-1.4395%
  ring packet k=2: circular centroid(12)=14.000 linear mean=14.000 L2 to periodised Gaussian below 1e-9: True
  ring packet k=4: circular centroid(12)=38.000 linear mean=14.073 L2 to periodised Gaussian below 1e-9: True
  coherent CN 1 step/frame: max dev=0.4151 <x>(4 pi)=2.8883 norm and energy below 1e-13: True 3 dH dt/2=0.333
  coherent CN 1 step/frame on H itself (no E_ref): max dev=2.4929 <x>(4 pi)=1.3070
  coherent, same grid exact in time: max dev=0.0023
  coherent split 1 step/frame: energy wobble=1.2335e-02 Ha relative=2.467e-03 max dev=1.5147e-02
  coherent split 10 step/frame: energy wobble=1.2337e-04 Ha relative=2.467e-05 max dev=1.5133e-04
  wobble ratio 1:10 steps=99.98 omega_eff(dt=pi/30)=1.000457 rel=4.575e-04 dt^2/24=4.569e-04
```

Check against it: 0.4996, 0.5, 0.1589, 0.1592 and the percentages (`ring N=64` lines); 38.000 (`ring packet k=4` circular centroid) and the periodised-Gaussian flag; 0.4151, 2.8883 and «below 1e-13» (`coherent CN 1 step/frame`); 2.4929 (`on H itself`); 0.002 (`same grid exact in time` 0.0023); 2.5e-3, 2.5e-5, 0.015 (the two `coherent split` lines, relative and max dev); 100 and 4.6e-4 (`wobble ratio` line). Also rerun K14: `free k=4 dx=0.05` has `first edge frame=82`, i.e. t = 8.2 (图 18.2).

- [ ] **Step 4: Commit.**

```bash
git add design/drafts/textbook/18-periodic-split-operator.md
git commit -m "docs(drafts): draft chapter 18 on periodic boundaries, the split operator and trust" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

---

## Round 2 (after Parts A and B are merged; merge `feat/m2-1d-lab` into `feat/m2-part-e` first)

### Task E1: 1D deep-link validator and the figure-number registry machinery

Complexity: integration

**Files:**
- Modify: `tests/test_textbook.py` (imports; `deep_link_problems`; appended Part II section)

**Interfaces:**
- Consumes (Part B, contracts "B produces"): `quviz.lab1d.catalog.EXPERIMENTS: tuple[Experiment, ...]`, `Experiment` (`id`, `kind: "stationary" | "evolution"`, `parameters`, `views`, `overlays`, `level_count: int | None`), `Parameter` (`id`, `static_values: tuple[float | str, ...]`); `quviz.api.app.create_app(mount_frontend=False)`; routes `GET /api/one-d/stationary` and `GET /api/one-d/evolution` with `exp` first and every parameter of the experiment in catalogue order; payload JSON fields `metadata.{points,x_min_bohr,x_max_bohr}`, `levels[].{energy_hartree,classification,turning_points_bohr,metrics}`, `convergence.{dx_bohr,reference_hartree,grid_error_estimate_hartree,observed_order,point_sampling.{energies_hartree,observed_order}}`, `box.box_error_estimate_hartree`, `metrics`, `headline_metric_ids`, `times_au`, `series[].{id,values,reference_values,threshold}`, `first_edge_frame`; `Metric.{id,value,reference,error}`.
- Produces (Tasks E2, E3.2, E6): `LAB1D_EXPERIMENTS`, `LAB1D_LEADING_KEYS = ("embed", "mode", "exp")`, `LAB1D_TRAILING_KEYS = ("level", "frame", "view", "ov")`, `lab1d_key_order(experiment)`, `lab1d_deep_link_problems(deep_link) -> list[str]` (and `deep_link_problems` dispatching `mode=lab1d` to it), `one_d_payload(deep_link) -> dict` (cached, asserts HTTP 200), `MINUS`, `caption_literals(caption) -> (literals, problems)`, `literal_value`, `literal_tolerance`, `FigureNumber(kind, arg=None)`, `FORMULAS`, `CLOSED_FORMS`, `CONTEXT_KINDS`, `DRAWN_KINDS`, `BOUND_KINDS`, `PART_II_FIGURE_NUMBERS: dict[tuple[str, str], FigureNumber]` (empty here), `PART_II_PROSE_NUMBERS: dict[tuple[str, str], tuple[str, FigureNumber]]` (empty here), `figure_number_values`, `figure_number_problems`, `link_state`, `number_matches`, `part_ii_figures()`, `figure_numbers_report(label) -> str`, `PENDING_REVIEW = "【待复核】"`.
- Part F's key-order mirror test compares `web/src/state/urlState.ts`'s `LAB1D_FIXED_KEYS` with `(*LAB1D_LEADING_KEYS, *LAB1D_TRAILING_KEYS)` from this file.

Why this shape: the contract names no metric ids, so the registry resolves every number through fields the contract does define (energies, the convergence and box arrays, series, `times_au`) or by value among a level's or the run's metrics and the view's headline numbers. Payloads come through the real routes, so every figure is also proven to be a static combination that answers 200. `DRAWN_KINDS` encodes spec §4.4: the numbers each view draws on its stage (level energies and references, the convergence plot's p, the budget bars, region-probability labels, the maxima labelled on diagnostic curves, the observable view's reference lines); `CONTEXT_KINDS` are the figure's own setting (parameters, grid size, clock).

- [ ] **Step 1: Check the round-1 merge is in place.**

Run: `uv run --locked --no-sync python -c "from fastapi.testclient import TestClient; from quviz.api.app import create_app; from quviz.lab1d.catalog import EXPERIMENTS; r = TestClient(create_app(mount_frontend=False)).get('/api/one-d/catalog'); print(len(EXPERIMENTS), r.status_code, [e['id'] for e in r.json()])"`
Expected: `11 200 ['infinite-well', 'harmonic-oscillator', 'finite-well', 'double-well', 'ring', 'well-superposition', 'free-packet', 'ring-packet', 'coherent-state', 'barrier', 'double-well-tunnelling']` (a StarletteDeprecationWarning line may precede it). If the import fails, Parts A/B are not merged: stop.

- [ ] **Step 2: Write the failing tests.** Append this block at the end of `tests/test_textbook.py`, after `test_chapters_10_and_11_figures_match_the_degenerate_slice_builder` (two blank lines before it):

```python
def test_no_textbook_page_keeps_a_pending_review_marker() -> None:
    marked = [
        p.name
        for p in sorted(TEXTBOOK.glob("*.md"))
        if PENDING_REVIEW in p.read_text(encoding="utf-8")
    ]
    assert marked == [], (
        f"resolve every {PENDING_REVIEW} from the builders before publishing: {marked}"
    )


def test_lab1d_validator_accepts_catalogue_figures_and_rejects_the_rest() -> None:
    valid = (
        "mode=lab1d&exp=infinite-well&width=2&dx=0.25&level=6&view=state&ov=ref",
        "mode=lab1d&exp=harmonic-oscillator&omega=1&box=3&dx=0.4&level=3&view=budget",
        "mode=lab1d&exp=finite-well&depth=10&halfwidth=1&box=8&dx=0.005&level=0&view=convergence&ov=point",
        "mode=lab1d&exp=ring&basis=complex&level=1&view=levels",
        "mode=lab1d&exp=well-superposition&states=1-2&view=observable",
        "mode=lab1d&exp=free-packet&k=4&dx=0.2&frame=80&view=density&ov=ref,mean",
        "mode=lab1d&exp=free-packet&k=4&dx=0.2&frame=80&view=density&ov=ref%2Cmean",
        "mode=lab1d&exp=coherent-state&x0=3&scheme=split-operator&substeps=1&view=diagnostics",
        "mode=lab1d&exp=double-well-tunnelling&sep=0.5&frame=28&view=density&ov=mean",
    )
    for deep_link in valid:
        assert lab1d_deep_link_problems(deep_link) == [], deep_link
        assert deep_link_problems(deep_link) == [], deep_link
    invalid = (
        "mode=lab1d&exp=box&width=2&dx=0.25&level=0&view=levels",
        "mode=lab1d&exp=infinite-well&dx=0.25&width=2&level=0&view=levels",
        "mode=lab1d&exp=infinite-well&dx=0.25&level=0&view=levels",
        "mode=lab1d&exp=infinite-well&width=2&dx=0.3&level=0&view=levels",
        "mode=lab1d&exp=infinite-well&width=2.0&dx=0.25&level=0&view=levels",
        "mode=lab1d&exp=infinite-well&width=2&dx=0.25&view=levels",
        "mode=lab1d&exp=infinite-well&width=2&dx=0.25&level=0&view=budget",
        "mode=lab1d&exp=infinite-well&width=2&dx=0.25&level=0&view=levels&ov=turning",
        "mode=lab1d&exp=harmonic-oscillator&omega=1&box=10&dx=0.02&level=0&view=levels&ov=turning,ref",
        "mode=lab1d&exp=harmonic-oscillator&omega=1&box=10&dx=0.02&level=-1&view=levels",
        "mode=lab1d&exp=free-packet&k=2&dx=0.05&frame=0&view=density",
        "mode=lab1d&exp=free-packet&k=2&dx=0.05&frame=121&view=density",
        "mode=lab1d&exp=free-packet&k=2&dx=0.05&level=0&view=density",
        "mode=lab1d&exp=barrier&height=1&energy=0.5&width=1&view=density&ov=ref",
        "embed=1&mode=lab1d&exp=ring&basis=real&level=0&view=levels",
        "mode=lab1d&exp=ring&basis=real&level=0&view=levels&z=1",
    )
    for deep_link in invalid:
        assert lab1d_deep_link_problems(deep_link), deep_link
        assert deep_link_problems(deep_link), deep_link


def test_caption_literals_skip_the_label_math_scripts_and_cross_references() -> None:
    caption = (
        f"**图 13.4** 盒半宽 3 bohr, $\\Delta x^2$ 与 $E_{{12}}$: 网格 {MINUS}0.166 Ha, 盒子 +0.164 Ha, "
        f"实际 {MINUS}0.0012 Ha, 残差 2.5e-3, 禁区 15.73 % 与 1.6% (第 9 章, 图 9.2)."
    )
    literals, problems = caption_literals(caption)
    expected = ["3", f"{MINUS}0.166", "+0.164", f"{MINUS}0.0012", "2.5e-3", "15.73 %", "1.6%"]
    assert literals == expected
    assert problems == []
    assert caption_literals("**图 12.1** $2\\pi$ 与 $E_1$")[1] != []
    values = [literal_value(x) for x in (f"{MINUS}0.166", "15.73 %", "1.6%", "2.5e-3")]
    assert values == pytest.approx([-0.166, 0.1573, 0.016, 0.0025])
    tolerances = [literal_tolerance(x) for x in (f"{MINUS}0.166", "42.0 %", "3.9e-10", "12")]
    assert tolerances == pytest.approx([5e-4, 5e-4, 5e-12, 0.5])


def test_figure_numbers_read_the_contract_payload_fields() -> None:
    level = {
        "energy_hartree": -0.02373,
        "classification": "bound",
        "turning_points_bohr": [-1.0, 1.0],
        "metrics": [{"id": "p", "value": 0.8, "reference": 0.81, "error": None, "scope": "level"}],
    }
    stationary = {
        "metadata": {"points": 3199, "x_min_bohr": -8.0, "x_max_bohr": 8.0},
        "levels": [level, {**level, "energy_hartree": 0.1, "classification": "box"}],
        "convergence": {
            "dx_bohr": [0.4, 0.2, 0.1],
            "reference_hartree": [-0.027417, None],
            "grid_error_estimate_hartree": [-0.16631, 0.0],
            "observed_order": [1.9999, None],
            "point_sampling": {"energies_hartree": [[-0.024, 0.2]], "observed_order": [0.997, 1.0]},
        },
        "box": {"box_error_estimate_hartree": [0.16379, 0.0]},
        "headline_metric_ids": {"levels": ["p"]},
        "metrics": [],
    }
    state = {"exp": "finite-well", "level": "0", "view": "levels", "depth": "20", "energy": "2"}
    cases = {
        FigureNumber("energy", 0): [-0.02373],
        FigureNumber("reference", 0): [-0.027417],
        FigureNumber("gap", 0): [pytest.approx(0.12373)],
        FigureNumber("bound_count"): [1.0],
        FigureNumber("budget_sum", 0): [pytest.approx(-0.00252)],
        FigureNumber("point_error", 0): [pytest.approx(0.003417)],
        FigureNumber("level_metric", 0): [0.8, 0.81],
        FigureNumber("headline"): [0.8, 0.81],
        FigureNumber("param", "depth"): [20.0],
        FigureNumber("formula", "pi/sqrt(2*energy)"): [pytest.approx(math.pi / 2)],
        FigureNumber("closed", "16/(3*pi)"): [pytest.approx(1.6976527)],
        FigureNumber("relative_error", 0): [pytest.approx(-0.1344786)],
        FigureNumber("turning", 0): [1.0],
        FigureNumber("x_max"): [8.0],
    }
    for entry, expected in cases.items():
        assert figure_number_values(entry, stationary, state, "1") == expected, entry
    series = {
        "id": "mean_x",
        "values": [0.0, 1.0, 2.0],
        "reference_values": [0.0, 1.5, 2.0],
        "threshold": 1e-10,
    }
    evolution = {
        "times_au": [0.0, 0.5, 1.0],
        "series": [
            series,
            {**series, "id": "norm_error"},
            {**series, "id": "energy_drift"},
            {**series, "id": "continuity_residual"},
        ],
        "first_edge_frame": None,
        "metrics": [],
        "headline_metric_ids": {"density": ["mean_x"]},
    }
    state = {"exp": "free-packet", "frame": "1", "view": "density"}
    assert figure_number_values(FigureNumber("series", "mean_x"), evolution, state, "1") == [1.0]
    assert figure_number_values(FigureNumber("series", ("mean_x", 2)), evolution, state, "1") == [
        2.0
    ]
    assert figure_number_values(FigureNumber("series_lag", "mean_x"), evolution, state, "1") == [
        0.5
    ]
    assert figure_number_values(
        FigureNumber("series_deviation", "mean_x"), evolution, state, "1"
    ) == [0.5]
    assert figure_number_values(FigureNumber("time"), evolution, state, "1") == [0.5]
    assert figure_number_values(FigureNumber("headline"), evolution, state, "1") == [1.0]
    assert (
        figure_number_values(FigureNumber("diagnostics_below"), evolution, state, "1") == [2.0] * 3
    )
    assert (
        figure_number_values(FigureNumber("conservation_below"), evolution, state, "1") == [2.0] * 2
    )
    deviation = FigureNumber("deviation_below", "mean_x")
    assert figure_number_values(deviation, evolution, state, "1") == [0.5]
    assert number_matches(deviation, [0.5], "0.6") and not number_matches(deviation, [0.5], "0.4")
    assert number_matches(FigureNumber("energy"), [-0.02373], f"{MINUS}0.0237")
    assert not number_matches(FigureNumber("energy"), [-0.02373], "0.0237")
    assert number_matches(FigureNumber("order_all"), [1.9996, 2.0004], "2.00")
    assert not number_matches(FigureNumber("order_all"), [2.0, 2.2], "2.00")
    orders = {"observed_order": [2.0, None]}
    assert (
        figure_number_values(FigureNumber("order_all"), {"convergence": orders}, {}, "2.00") == []
    )
    assert figure_number_values(FigureNumber("order", 1), {"convergence": orders}, {}, "2.00") == []


def test_every_part_ii_caption_number_is_registered_and_matches_the_lab() -> None:
    problems: list[str] = []
    seen: set[tuple[str, str]] = set()
    for label, deep_link, caption in part_ii_figures():
        literals, caption_problems = caption_literals(caption)
        problems += [f"图 {label}: {problem}" for problem in caption_problems]
        for literal in dict.fromkeys(literals):
            seen.add((label, literal))
            entry = PART_II_FIGURE_NUMBERS.get((label, literal))
            if entry is None:
                problems.append(f"图 {label}: {literal!r} is printed but not registered")
            else:
                problems += figure_number_problems(label, deep_link, literal, entry)
    stale = sorted(set(PART_II_FIGURE_NUMBERS) - seen)
    assert problems == [] and stale == [], "\n".join([*problems, f"not printed any more: {stale}"])


def test_every_part_ii_stationary_figure_selects_an_exported_level() -> None:
    problems = []
    for label, deep_link, _ in part_ii_figures():
        state = link_state(deep_link)
        if LAB1D_EXPERIMENTS[state["exp"]].kind == "stationary":
            count = len(one_d_payload(deep_link)["levels"])
            if int(state["level"]) >= count:
                problems.append(
                    f"图 {label}: level={state['level']} but the payload has {count} levels"
                )
    assert problems == [], "\n".join(problems)


def test_part_ii_prose_numbers_match_the_lab() -> None:
    problems: list[str] = []
    for (page, literal), (deep_link, entry) in PART_II_PROSE_NUMBERS.items():
        assert page in CHAPTERS, page
        assert lab1d_deep_link_problems(deep_link) == [], deep_link
        if literal not in (TEXTBOOK / page).read_text(encoding="utf-8"):
            problems.append(f"{page}: {literal!r} is registered but not in the text")
            continue
        values = figure_number_values(
            entry, one_d_payload(deep_link), link_state(deep_link), literal
        )
        if not number_matches(entry, values, literal):
            problems.append(f"{page}: {literal} ({deep_link}): the lab computes {values}")
    assert problems == [], "\n".join(problems)
```

- [ ] **Step 3: Run them and see them fail.**

Run: `uv run --locked --group docs pytest tests/test_textbook.py -q`
Expected: `7 failed, 17 passed`; the seven failures are exactly the appended tests (`test_no_textbook_page_keeps_a_pending_review_marker`, `test_lab1d_validator_accepts_catalogue_figures_and_rejects_the_rest`, `test_caption_literals_skip_the_label_math_scripts_and_cross_references`, `test_figure_numbers_read_the_contract_payload_fields`, `test_every_part_ii_caption_number_is_registered_and_matches_the_lab`, `test_every_part_ii_stationary_figure_selects_an_exported_level`, `test_part_ii_prose_numbers_match_the_lab`), each with a `NameError`.

- [ ] **Step 4: Implement.** Four edits to `tests/test_textbook.py`.

(a) Replace the import block

```python
import math
import re
from functools import cache
from html.parser import HTMLParser
from pathlib import Path
from typing import NamedTuple

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from quviz.api.routes import _parse_superposition, superposition_catalog
```

with

```python
import math
import re
from collections.abc import Callable
from functools import cache
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, NamedTuple
from urllib.parse import unquote, urlencode

import numpy as np
import pytest
from fastapi.testclient import TestClient
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from quviz.api.app import create_app
from quviz.api.routes import _parse_superposition, superposition_catalog
```

and replace `from quviz.export.catalog_spec import DEFAULT_SPEC` with the two lines

```python
from quviz.export.catalog_spec import DEFAULT_SPEC
from quviz.lab1d.catalog import EXPERIMENTS, Experiment, Parameter
```

(b) In `deep_link_problems`, replace

```python
        pairs.append((key, value))
    keys = [key for key, _ in pairs]
    problems: list[str] = []
    if len(set(keys)) != len(keys):
```

with

```python
        pairs.append((key, value))
    if dict(pairs).get("mode") == "lab1d":
        return lab1d_deep_link_problems(deep_link)
    keys = [key for key, _ in pairs]
    problems: list[str] = []
    if len(set(keys)) != len(keys):
```

(c) In the same function replace `        problems.append(f"mode must be eigenstate or superposition, not {mode!r}")` with `        problems.append(f"mode must be eigenstate, superposition or lab1d, not {mode!r}")`.

(d) Insert this block between `test_chapters_10_and_11_figures_match_the_degenerate_slice_builder` and the tests appended in Step 2 (two blank lines on each side):

```python
# ---------------------------------------------------------------------------
# Part II (chapters 12-18): the one-dimensional lab.
#
# A 1D figure is `mode=lab1d&exp=<id>&<every parameter, catalogue order>&level|frame&view&ov`
# (contracts, "D produces", deep-link grammar). The validator reads the Python
# catalogue itself (quviz.lab1d.catalog), not a copy. Every number printed in a
# Part II caption is registered in PART_II_FIGURE_NUMBERS and recomputed from the
# payload the lab loads for that figure, through the same /api/one-d route.
# ---------------------------------------------------------------------------

LAB1D_EXPERIMENTS = {experiment.id: experiment for experiment in EXPERIMENTS}
LAB1D_LEADING_KEYS = ("embed", "mode", "exp")
LAB1D_TRAILING_KEYS = ("level", "frame", "view", "ov")
LAST_FRAME = 120


def lab1d_key_order(experiment: Experiment) -> tuple[str, ...]:
    """embed, mode, exp, the experiment's parameters in catalogue order, level, frame, view, ov."""

    return (*LAB1D_LEADING_KEYS, *(p.id for p in experiment.parameters), *LAB1D_TRAILING_KEYS)


def _lab1d_value_problem(parameter: Parameter, raw: str) -> str | None:
    values = parameter.static_values
    if all(isinstance(value, str) for value in values):
        return None if raw in values else f"{parameter.id}={raw!r} is not a static value {values}"
    try:
        number = float(raw)
    except ValueError:
        return f"{parameter.id}={raw!r} is not a number"
    for value in values:
        if not isinstance(value, str) and abs(float(value) - number) <= 1e-12 * max(
            1.0, abs(number)
        ):
            spelled = js_number(float(value))
            return None if raw == spelled else f"{parameter.id}={raw!r} must be spelled {spelled!r}"
    return f"{parameter.id}={raw!r} is not a static value {values}"


def lab1d_deep_link_problems(deep_link: str) -> list[str]:
    """Why a `mode=lab1d` deep link is not a precomputed Part II figure; empty when it is."""

    if not deep_link or deep_link.startswith("#"):
        return ["the deep link must be non-empty and carry no leading '#'"]
    pairs: list[tuple[str, str]] = []
    for part in deep_link.split("&"):
        key, sep, value = part.partition("=")
        if not sep or not key or not value:
            return [f"malformed pair {part!r}"]
        pairs.append((key, unquote(value)))
    keys = [key for key, _ in pairs]
    state = dict(pairs)
    if len(state) != len(keys):
        return [f"duplicate keys in {keys}"]
    if state.get("mode") != "lab1d":
        return [f"mode must be lab1d, not {state.get('mode')!r}"]
    experiment = LAB1D_EXPERIMENTS.get(state.get("exp", ""))
    if experiment is None:
        return [f"exp must be one of {tuple(LAB1D_EXPERIMENTS)}, not {state.get('exp')!r}"]
    order = lab1d_key_order(experiment)
    unknown = [key for key in keys if key not in order]
    if unknown:
        return [f"unknown keys {unknown} for {experiment.id}"]
    problems: list[str] = []
    if keys != sorted(keys, key=order.index):
        problems.append(f"keys {keys} are not in the lab's order {order}")
    if "embed" in state:
        problems.append("embed=1 is added by quviz-figure.js; a figure must not carry it")
    for parameter in experiment.parameters:
        if parameter.id not in state:
            problems.append(f"missing parameter {parameter.id}: a figure spells every parameter")
        elif (problem := _lab1d_value_problem(parameter, state[parameter.id])) is not None:
            problems.append(problem)
    if experiment.kind == "stationary":
        if "frame" in state:
            problems.append("frame belongs to evolution figures")
        level = _integer(state.get("level", ""))
        if level is None or level < 0:
            problems.append("a stationary figure spells level=<k>, k >= 0")
        elif experiment.level_count is not None and level >= experiment.level_count:
            problems.append(f"level={level} but {experiment.id} exports {experiment.level_count}")
    else:
        if "level" in state:
            problems.append("level belongs to stationary figures")
        if "frame" in state:
            frame = _integer(state["frame"])
            if frame is None or not 1 <= frame <= LAST_FRAME:
                problems.append(
                    f"frame={state['frame']!r}: write 1..{LAST_FRAME}; frame 0 is left out"
                )
    if state.get("view") not in experiment.views:
        problems.append(f"view must be one of {experiment.views}, not {state.get('view')!r}")
    if "ov" in state:
        overlays = state["ov"].split(",")
        if any(item not in experiment.overlays for item in overlays):
            problems.append(f"ov={state['ov']!r} must use {experiment.overlays}")
        elif overlays != sorted(set(overlays), key=experiment.overlays.index):
            problems.append(f"ov={state['ov']!r} must list overlays once, in catalogue order")
    return problems


_ONE_D_CLIENT = TestClient(create_app(mount_frontend=False))


@cache
def _one_d_response(route: str, query: str) -> dict[str, Any]:
    """One GET per distinct request for the whole test session."""

    response = _ONE_D_CLIENT.get(f"/api/one-d/{route}?{query}")
    assert response.status_code == 200, (
        f"{route}?{query}: {response.status_code} {response.text[:300]}"
    )
    payload: dict[str, Any] = response.json()
    return payload


def one_d_payload(deep_link: str) -> dict[str, Any]:
    """The payload the lab loads for a figure: GET /api/one-d/<kind>?exp=...&<parameters>."""

    state = link_state(deep_link)
    experiment = LAB1D_EXPERIMENTS[state["exp"]]
    query = urlencode(
        [("exp", experiment.id), *((p.id, state[p.id]) for p in experiment.parameters)]
    )
    return _one_d_response(experiment.kind, query)


MINUS = "\N{MINUS SIGN}"
CAPTION_PREFIX = re.compile(r"^\*\*图 (?P<label>\d+\.\d+)\*\*")
CAPTION_MATH = re.compile(r"\$(?P<body>[^$]+)\$")
MATH_SCRIPT = re.compile(r"[_^](?:\{[^{}]*\}|\\[A-Za-z]+|.)")
CROSS_REFERENCE = re.compile(r"第 \d+ 章|图 \d+\.\d+")
NUMBER_LITERAL = re.compile(
    rf"(?<![0-9A-Za-z.])[{MINUS}+-]?[0-9]+(?:[.][0-9]+)?(?:e[{MINUS}+-]?[0-9]+)?(?: ?%)?"
)


def caption_literals(caption: str) -> tuple[list[str], list[str]]:
    """The decimal literals a Part II caption prints, and the caption-rule problems.

    Digits inside ``$...$`` may only be sub- or superscripts; every other number
    is written in plain text, where it is extracted. The figure label and
    cross-references (``第 N 章``, ``图 N.k``) are not numbers of the figure.
    """

    problems: list[str] = []
    for math_span in CAPTION_MATH.finditer(caption):
        if re.search(r"[0-9]", MATH_SCRIPT.sub("", math_span.group("body"))):
            problems.append(
                f"digits in caption math {math_span.group(0)!r}: write numbers in plain text"
            )
    text = CROSS_REFERENCE.sub("", CAPTION_MATH.sub("", CAPTION_PREFIX.sub("", caption)))
    return NUMBER_LITERAL.findall(text), problems


def literal_value(literal: str) -> float:
    value = float(literal.replace(MINUS, "-").rstrip("%").rstrip())
    return value / 100 if literal.endswith("%") else value


def literal_tolerance(literal: str) -> float:
    """Half a unit in the last printed digit: the honest-rounding tolerance of a literal."""

    base, _, exponent = literal.replace(MINUS, "-").lstrip("+-").rstrip("%").rstrip().partition("e")
    tolerance = 0.5 * 10.0 ** (int(exponent or 0) - len(base.partition(".")[2]))
    return tolerance / 100 if literal.endswith("%") else tolerance


class FigureNumber(NamedTuple):
    """How a literal printed in a Part II caption is recomputed from the lab's payload.

    ``kind`` names a payload field (contracts, "Payload JSON") or a context value
    and ``arg`` selects inside it (a level, a series id, ``(series id, frame)``, a
    parameter id, a FORMULAS key or a CLOSED_FORMS key). A bound kind (``*_below``)
    states an upper bound that every bounded value must respect.
    """

    kind: str
    arg: str | int | tuple[str, int] | None = None


#: Closed forms of a figure's own deep-link parameters that a caption may quote.
FORMULAS: dict[str, Callable[[dict[str, float]], float]] = {
    "k*dx": lambda p: p["k"] * p["dx"],
    "sin(k*dx)/dx": lambda p: math.sin(p["k"] * p["dx"]) / p["dx"],
    "pi/sqrt(2*energy)": lambda p: math.pi / math.sqrt(2 * p["energy"]),
}
#: Analytic constants a caption may quote next to the lab's numbers (review kit K11-K17).
CLOSED_FORMS: dict[str, float] = {
    "16/(3*pi)": 16 / (3 * math.pi),  # beat period of the infinite well (width 2), levels 1 and 2
}

#: Kinds that describe the figure's setting (deep-link parameters, grid, clock, a
#: closed form) rather than a computed result; allowed on any view.
CONTEXT_KINDS = frozenset(
    {
        "param",
        "formula",
        "closed",
        "points",
        "ladder_dx",
        "level",
        "time",
        "frame",
        "x_min",
        "x_max",
    }
)
#: Computed kinds each view draws on the stage (spec §4.4), besides the view's headline numbers.
DRAWN_KINDS: dict[str, frozenset[str]] = {
    "levels": frozenset(
        {
            "count",
            "bound_count",
            "energy",
            "gap",
            "reference",
            "actual_error",
            "turning",
            "level_metric",
        }
    ),
    "state": frozenset({"energy", "reference", "actual_error", "turning", "level_metric"}),
    "convergence": frozenset(
        {"count", "order", "order_all", "point_order", "point_error", "actual_error"}
    ),
    "budget": frozenset({"grid_estimate", "box_estimate", "actual_error", "budget_sum"}),
    "density": frozenset({"series", "series_lag", "series_reference", "first_edge_frame"}),
    "observable": frozenset(
        {
            "series",
            "series_max",
            "series_deviation",
            "deviation_below",
            "series_reference",
            "run_metric",
        }
    ),
    "diagnostics": frozenset(
        {
            "series_max",
            "series_threshold",
            "diagnostics_below",
            "conservation_below",
            "first_edge_frame",
        }
    ),
}
BOUND_KINDS = frozenset({"diagnostics_below", "conservation_below", "deviation_below"})

#: (figure label, literal as printed) -> how the lab computes it. Filled in by the
#: task that moves the Part II chapters into docs/textbook/.
PART_II_FIGURE_NUMBERS: dict[tuple[str, str], FigureNumber] = {}

#: (page, literal as printed in the body text) -> (the static deep link whose payload
#: computes it, how). Pins the quantitative claims a Part II chapter makes in prose.
PART_II_PROSE_NUMBERS: dict[tuple[str, str], tuple[str, FigureNumber]] = {}


def _series(payload: dict[str, Any], series_id: str) -> dict[str, Any]:
    matches = [series for series in payload["series"] if series["id"] == series_id]
    assert len(matches) == 1, f"series {series_id!r} in {[s['id'] for s in payload['series']]}"
    return matches[0]


def _metric_values(metrics: list[dict[str, Any]]) -> list[float]:
    return [
        float(metric[field])
        for metric in metrics
        for field in ("value", "reference", "error")
        if metric[field] is not None
    ]


def _headline_values(payload: dict[str, Any], view: str, level: int, frame: int) -> list[float]:
    """Contracts "Headline resolution": level ids in the level's metrics, run ids in
    the payload metrics, frame ids in the same-id series at the frame."""

    found: list[float] = []
    for metric_id in payload["headline_metric_ids"].get(view, []):
        if payload.get("levels") is not None and level < len(payload["levels"]):
            level_metrics = payload["levels"][level]["metrics"]
            found += _metric_values([m for m in level_metrics if m["id"] == metric_id])
        found += _metric_values([m for m in payload["metrics"] if m["id"] == metric_id])
        found += [s["values"][frame] for s in payload.get("series", []) if s["id"] == metric_id]
    return found


def figure_number_values(
    entry: FigureNumber, payload: dict[str, Any], state: dict[str, str], literal: str
) -> list[float]:
    """The payload value(s) a registered literal stands for (bounds: every bounded value)."""

    kind, arg = entry.kind, entry.arg
    level = int(state.get("level", "0"))
    frame = int(state.get("frame", "0"))
    levels = payload.get("levels") or []
    convergence = payload.get("convergence") or {}
    at = level if arg is None else arg
    if kind == "param":
        return [float(state[str(arg)])]
    if kind == "formula":
        return [FORMULAS[str(arg)]({k: float(v) for k, v in state.items() if _number(v)})]
    if kind == "closed":
        return [CLOSED_FORMS[str(arg)]]
    if kind == "points":
        return [float(payload["metadata"]["points"])]
    if kind in ("x_min", "x_max"):
        return [float(payload["metadata"][f"{kind}_bohr"])]
    if kind == "level":
        return [float(level)]
    if kind == "frame":
        return [float(frame if arg is None else arg)]
    if kind == "time":
        return [float(payload["times_au"][frame if arg is None else int(arg)])]
    if kind == "ladder_dx":
        return [float(convergence["dx_bohr"][int(at)])]
    if kind == "count":
        return [float(len(levels))]
    if kind == "bound_count":
        return [float(sum(item["classification"] == "bound" for item in levels))]
    if kind == "energy":
        return [float(levels[int(at)]["energy_hartree"])]
    if kind == "gap":
        return [float(levels[int(at) + 1]["energy_hartree"] - levels[int(at)]["energy_hartree"])]
    if kind == "reference":
        return [float(convergence["reference_hartree"][int(at)])]
    if kind in ("actual_error", "relative_error"):
        k = int(at)
        reference = convergence["reference_hartree"][k]
        error = levels[k]["energy_hartree"] - reference
        return [float(error if kind == "actual_error" else error / reference)]
    if kind == "grid_estimate":
        return [float(convergence["grid_error_estimate_hartree"][int(at)])]
    if kind == "box_estimate":
        return [float(payload["box"]["box_error_estimate_hartree"][int(at)])]
    if kind == "budget_sum":
        k = int(at)
        grid = convergence["grid_error_estimate_hartree"][k]
        return [float(grid + payload["box"]["box_error_estimate_hartree"][k])]
    if kind == "order":
        order = convergence["observed_order"][int(at)]
        return [] if order is None else [float(order)]
    if kind == "order_all":
        # Every level's p (skipped levels are None and fail the check by being absent).
        orders = convergence["observed_order"]
        return [] if None in orders else [float(p) for p in orders]
    if kind == "point_order":
        return [float(convergence["point_sampling"]["observed_order"][int(at)])]
    if kind == "point_error":
        k = int(at)
        point = convergence["point_sampling"]["energies_hartree"][0][k]
        return [float(point - convergence["reference_hartree"][k])]
    if kind == "turning":
        return [float(levels[int(at)]["turning_points_bohr"][-1])]
    if kind == "level_metric":
        return _metric_values(levels[int(at)]["metrics"])
    if kind == "run_metric":
        return _metric_values(payload["metrics"])
    if kind == "headline":
        return _headline_values(payload, state["view"], level, frame)
    if kind in ("series", "series_reference"):
        series_id, series_frame = arg if isinstance(arg, tuple) else (str(arg), frame)
        field = "values" if kind == "series" else "reference_values"
        return [float(_series(payload, series_id)[field][series_frame])]
    if kind == "series_max":
        return [max(abs(float(v)) for v in _series(payload, str(arg))["values"])]
    if kind == "series_threshold":
        return [float(_series(payload, str(arg))["threshold"])]
    if kind in ("series_deviation", "deviation_below", "series_lag"):
        series = _series(payload, str(arg))
        gaps = [
            float(r - v) for v, r in zip(series["values"], series["reference_values"], strict=True)
        ]
        return [gaps[frame]] if kind == "series_lag" else [max(abs(g) for g in gaps)]
    if kind == "first_edge_frame":
        return [float(payload["first_edge_frame"])]
    if kind in ("diagnostics_below", "conservation_below"):
        names = ("norm_error", "energy_drift", "continuity_residual")
        return [
            max(abs(float(v)) for v in _series(payload, name)["values"])
            for name in names[: 3 if kind == "diagnostics_below" else 2]
        ]
    raise AssertionError(f"unknown figure-number kind {kind!r}")


def _number(text: str) -> bool:
    try:
        float(text)
    except ValueError:
        return False
    return True


def figure_number_problems(
    label: str, deep_link: str, literal: str, entry: FigureNumber
) -> list[str]:
    """Why a registered caption literal does not match what the lab computes."""

    state = link_state(deep_link)
    problems: list[str] = []
    if entry.kind not in CONTEXT_KINDS | {"headline"} | DRAWN_KINDS[state["view"]]:
        problems.append(
            f"图 {label} {literal}: {entry.kind!r} is not drawn in the {state['view']!r} view"
        )
    values = figure_number_values(entry, one_d_payload(deep_link), state, literal)
    if not number_matches(entry, values, literal):
        problems.append(f"图 {label} {literal}: the lab computes {values}")
    return problems


def link_state(deep_link: str) -> dict[str, str]:
    return {
        key: unquote(value) for key, _, value in (p.partition("=") for p in deep_link.split("&"))
    }


def number_matches(entry: FigureNumber, values: list[float], literal: str) -> bool:
    """A bound holds for every value; ``order_all`` rounds to the literal for every level;
    any other literal is one of the values, honestly rounded."""

    target = literal_value(literal)
    if entry.kind in BOUND_KINDS:
        return bool(values) and max(values) <= target
    close = [abs(value - target) <= literal_tolerance(literal) for value in values]
    return bool(close) and all(close) if entry.kind == "order_all" else any(close)


def part_ii_figures() -> list[tuple[str, str, str]]:
    """(label, deep link, caption) of every figure on a Part II page (chapters 12-18)."""

    found = []
    for name in CHAPTERS:
        number = _chapter_number(name)
        if number is None or number < 12:
            continue
        for index, (attrs, caption) in enumerate(
            figures_in((TEXTBOOK / name).read_text(encoding="utf-8")), 1
        ):
            found.append((f"{number}.{index}", attrs.get("data-lab") or "", caption))
    return found


def figure_numbers_report(label: str) -> str:
    """Every number a Part II caption prints next to what the lab computes (for authors and reviewers).

    uv run --locked --no-sync python -B -c "import sys; sys.path.insert(0, 'tests');
    from test_textbook import figure_numbers_report as r; print(r('17.2'))"
    """

    rows: list[str] = []
    for figure_label, deep_link, caption in part_ii_figures():
        if figure_label != label:
            continue
        rows.append(f"图 {label}: {deep_link}")
        for literal in dict.fromkeys(caption_literals(caption)[0]):
            entry = PART_II_FIGURE_NUMBERS.get((label, literal))
            if entry is None:
                rows.append(f"  {literal}: NOT REGISTERED")
                continue
            values = figure_number_values(
                entry, one_d_payload(deep_link), link_state(deep_link), literal
            )
            verdict = "ok" if number_matches(entry, values, literal) else "MISMATCH"
            rows.append(f"  {literal}: {entry.kind} {entry.arg!r} -> {values} {verdict}")
    return "\n".join(rows) or f"no Part II figure {label}"


PENDING_REVIEW = "【待复核】"
```

- [ ] **Step 5: Format, lint and run.**

Run: `uv run --locked ruff format tests/test_textbook.py && uv run --locked ruff check tests/test_textbook.py && uv run --locked ruff format --check tests/test_textbook.py`
Expected: `1 file left unchanged` (or `1 file reformatted` the first time), `All checks passed!`, `1 file already formatted`.
Run: `uv run --locked --group docs pytest tests/test_textbook.py -q`
Expected: `24 passed`. (No Part II page exists yet, so the registry tests pass vacuously; Task E2 fills them.)

- [ ] **Step 6: Prove the validator reads the real catalogue.** The planning prototype ran against a contract-shaped stand-in; this step checks the real one.

Run: `uv run --locked --no-sync python -B -c "import sys; sys.path.insert(0, 'tests'); import test_textbook as t; print(t.lab1d_key_order(t.LAB1D_EXPERIMENTS['coherent-state'])); print(t.lab1d_deep_link_problems('mode=lab1d&exp=barrier&height=1&energy=0.5&width=2&view=observable')); print(t.lab1d_deep_link_problems('mode=lab1d&exp=barrier&height=1&energy=0.75&width=2&view=observable'))"`
Expected:

```text
('embed', 'mode', 'exp', 'x0', 'scheme', 'substeps', 'level', 'frame', 'view', 'ov')
[]
["energy='0.75' is not a static value (0.5, 1.0, 2.0)"]
```

(The last line prints the catalogue's `static_values` tuple as Part B spells it; any spelling of 0.5, 1 and 2 is fine, a different set of values is not.)

- [ ] **Step 7: Pre-commit gate, then commit.**

Run: `uv run --locked --group docs pytest --cov=quviz --cov-report=term-missing -q`
Expected: exit 0, only `passed`, and `Required test coverage of 85% reached.`
Run: `uv run --locked --group docs mkdocs build --strict` and `uv run --locked --group docs python scripts/render_reference_index.py --check`
Expected: both exit 0.

```bash
git add tests/test_textbook.py
git commit -m "test(textbook): validate 1D figure deep links and recompute Part II caption numbers from the lab" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

---

### Task E2: Publish chapters 12–18 and pin every number to the builders

Complexity: judgment

**Files:**
- Move: `design/drafts/textbook/12-grid-infinite-well.md` … `18-periodic-split-operator.md` → `docs/textbook/` (same names, `git mv`)
- Delete: `design/drafts/check_drafts.py` (its rules now run in `tests/test_textbook.py` against the real catalogue)
- Modify: `tests/test_textbook.py` (`CHAPTERS`, `PART_II_FIGURE_NUMBERS`, `PART_II_PROSE_NUMBERS`), `mkdocs.yml` (教材 nav), `docs/textbook/index.md` (the chapter tables)

**Interfaces:**
- Consumes: the seven drafts (E0.3–E0.9); everything Task E1 produces; the builders through `GET /api/one-d/*` (Part B).
- Produces (Part F, contracts "E produces"): the seven pages and H1s of "E produces", placed in the 教材 nav after chapter 11 and before the appendices (built textbook page count 22); `CHAPTERS` entries in page order 0–11, 12–18, A, B; `PART_II_FIGURE_NUMBERS` (132 entries) and `PART_II_PROSE_NUMBERS` (22 entries), which Part F's Pages e2e may read to know which caption literals the embed stage shows.

- [ ] **Step 1: Register the chapters (failing test).** In `tests/test_textbook.py`, insert these entries into the `CHAPTERS` dict literal directly before the line `    "appendix-a-misconceptions.md": Chapter(`, so the registry order matches the nav (the index-order test compares positions in this order):

```python
    "12-grid-infinite-well.md": Chapter(
        sections=(
            "goals",
            "one-dimension",
            "grid-matrix",
            "nodes",
            "sign-convention",
            "discrete-spectrum",
            "convergence",
            "misconceptions",
            "exercises",
            "further-reading",
        ),
        figures=(
            "mode=lab1d&exp=infinite-well&width=2&dx=0.015625&level=0&view=levels&ov=ref",
            "mode=lab1d&exp=infinite-well&width=2&dx=0.25&level=6&view=state&ov=ref",
            "mode=lab1d&exp=infinite-well&width=2&dx=0.03125&level=0&view=convergence",
        ),
    ),
    "13-harmonic-oscillator.md": Chapter(
        sections=(
            "goals",
            "oscillator-levels",
            "turning-points",
            "computational-box",
            "grid-error",
            "error-budget",
            "misconceptions",
            "exercises",
            "further-reading",
        ),
        figures=(
            "mode=lab1d&exp=harmonic-oscillator&omega=1&box=10&dx=0.02&level=0&view=levels&ov=ref,turning",
            "mode=lab1d&exp=harmonic-oscillator&omega=1&box=10&dx=0.02&level=0&view=state&ov=ref,forbidden",
            "mode=lab1d&exp=harmonic-oscillator&omega=1&box=3&dx=0.02&level=5&view=levels&ov=ref",
            "mode=lab1d&exp=harmonic-oscillator&omega=1&box=10&dx=0.02&level=11&view=convergence",
            "mode=lab1d&exp=harmonic-oscillator&omega=1&box=3&dx=0.4&level=3&view=budget",
        ),
    ),
    "14-finite-well.md": Chapter(
        sections=(
            "goals",
            "lower-the-walls",
            "counting-bound-states",
            "forbidden-region",
            "box-states",
            "near-threshold",
            "discontinuous-potential",
            "misconceptions",
            "exercises",
            "further-reading",
        ),
        figures=(
            "mode=lab1d&exp=finite-well&depth=10&halfwidth=1&box=8&dx=0.005&level=2&view=levels&ov=ref,forbidden",
            "mode=lab1d&exp=finite-well&depth=0.5&halfwidth=1&box=32&dx=0.005&level=0&view=state&ov=ref,forbidden",
            "mode=lab1d&exp=finite-well&depth=20&halfwidth=1&box=8&dx=0.005&level=4&view=levels&ov=ref",
            "mode=lab1d&exp=finite-well&depth=10&halfwidth=1&box=8&dx=0.005&level=0&view=convergence&ov=point",
        ),
    ),
    "15-wave-packets.md": Chapter(
        sections=(
            "goals",
            "stationary-phase",
            "beats",
            "wave-packets",
            "crank-nicolson",
            "free-packet",
            "diagnostics",
            "dispersion",
            "coherent-state",
            "misconceptions",
            "exercises",
            "further-reading",
        ),
        figures=(
            "mode=lab1d&exp=well-superposition&states=1-2&view=observable",
            "mode=lab1d&exp=free-packet&k=2&dx=0.05&frame=120&view=density&ov=ref,mean",
            "mode=lab1d&exp=free-packet&k=2&dx=0.05&frame=120&view=diagnostics",
            "mode=lab1d&exp=free-packet&k=4&dx=0.2&frame=80&view=density&ov=ref,mean",
            "mode=lab1d&exp=coherent-state&x0=3&scheme=crank-nicolson&substeps=10&view=observable",
        ),
    ),
    "16-double-well.md": Chapter(
        sections=(
            "goals",
            "doublets",
            "splitting",
            "tunnelling-beat",
            "two-computations",
            "slow-not-absent",
            "hybrid-analogy",
            "energy-reference",
            "misconceptions",
            "exercises",
            "further-reading",
        ),
        figures=(
            "mode=lab1d&exp=double-well&depth=10&sep=0.5&level=1&view=levels&ov=ref",
            "mode=lab1d&exp=double-well-tunnelling&sep=0.5&frame=28&view=density&ov=mean",
            "mode=lab1d&exp=double-well-tunnelling&sep=0.5&view=observable",
            "mode=lab1d&exp=double-well-tunnelling&sep=1.5&frame=120&view=density&ov=mean",
        ),
    ),
    "17-barrier-scattering.md": Chapter(
        sections=(
            "goals",
            "plane-wave-transmission",
            "packet-transmission",
            "momentum-average",
            "two-measurements",
            "over-barrier",
            "interference",
            "scattering-completion",
            "misconceptions",
            "exercises",
            "further-reading",
        ),
        figures=(
            "mode=lab1d&exp=barrier&height=1&energy=0.5&width=1&frame=120&view=density&ov=mean",
            "mode=lab1d&exp=barrier&height=1&energy=0.5&width=2&view=observable",
            "mode=lab1d&exp=barrier&height=1&energy=2&width=1&frame=120&view=density&ov=mean",
            "mode=lab1d&exp=barrier&height=1&energy=0.5&width=1&frame=60&view=density",
        ),
    ),
    "18-periodic-split-operator.md": Chapter(
        sections=(
            "goals",
            "ring",
            "degenerate-basis",
            "split-operator",
            "walls-and-wrap",
            "conservation-vs-accuracy",
            "checklist",
            "next",
            "misconceptions",
            "exercises",
            "further-reading",
        ),
        figures=(
            "mode=lab1d&exp=ring&basis=complex&level=1&view=levels",
            "mode=lab1d&exp=free-packet&k=4&dx=0.05&frame=120&view=density&ov=ref",
            "mode=lab1d&exp=ring-packet&k=4&frame=120&view=density&ov=ref",
            "mode=lab1d&exp=coherent-state&x0=3&scheme=crank-nicolson&substeps=1&view=observable",
            "mode=lab1d&exp=coherent-state&x0=3&scheme=split-operator&substeps=1&view=diagnostics",
        ),
    ),
```

- [ ] **Step 2: Run and see it fail.**

Run: `uv run --locked --group docs pytest tests/test_textbook.py -q`
Expected: `6 failed, 18 passed`: `test_textbook_pages_are_exactly_the_registered_chapters`, `test_registered_chapters_match_their_sections_and_figures`, `test_numbered_chapters_follow_the_learner_template`, `test_textbook_index_links_every_chapter_in_order`, `test_every_part_ii_caption_number_is_registered_and_matches_the_lab` and `test_every_part_ii_stationary_figure_selects_an_exported_level` (the pages are not there yet).

- [ ] **Step 3: Move the drafts, add the nav and the tables.**

Run: `for f in design/drafts/textbook/1[2-8]-*.md; do git mv "$f" docs/textbook/; done && git rm -q design/drafts/check_drafts.py && ls docs/textbook | wc -l`
Expected: `22`.

In `mkdocs.yml`, after the line `      - 11 对称性与杂化: textbook/11-symmetry-hybridization.md` insert:

```yaml
      - 12 网格上的薛定谔方程：无限深势阱: textbook/12-grid-infinite-well.md
      - 13 谐振子：网格误差与盒子误差: textbook/13-harmonic-oscillator.md
      - 14 有限深势阱：禁区、盒态与跳变势: textbook/14-finite-well.md
      - 15 从定态到波包：拍频与 Crank–Nicolson: textbook/15-wave-packets.md
      - 16 双势阱：隧穿就是拍频: textbook/16-double-well.md
      - 17 势垒散射：隧穿与动量平均: textbook/17-barrier-scattering.md
      - 18 周期边界与分裂算符：怎样判断结果可信: textbook/18-periodic-split-operator.md
```

In `docs/textbook/index.md` replace

```markdown
章节按下表顺序展开。

| 章 | 主题 | 核心问题 |
|---|---|---|
```

with

```markdown
章节按下表顺序展开。

**第一部分：看得见的氢原子**

| 章 | 主题 | 核心问题 |
|---|---|---|
```

and directly after the row `| 11 | [对称性与杂化](11-symmetry-hybridization.md) | 杂化轨道是新的量子态，还是换了一组基？ |` insert (the two appendix rows that follow stay as they are and now form the third table):

```markdown

**第二部分：一维数值实验室**

| 章 | 主题 | 核心问题 |
|---|---|---|
| 12 | [网格上的薛定谔方程：无限深势阱](12-grid-infinite-well.md) | 把方程放上网格，算出的能级错在哪里、错多少？ |
| 13 | [谐振子：网格误差与盒子误差](13-harmonic-oscillator.md) | 能级为什么等间距、最低能量为什么不为零？误差来自网格还是盒子？ |
| 14 | [有限深势阱：禁区、盒态与跳变势](14-finite-well.md) | 有限深的阱能束缚几个态？粒子会出现在禁区吗？跳变的势怎样放上网格？ |
| 15 | [从定态到波包：拍频与 Crank–Nicolson](15-wave-packets.md) | 什么在动、以什么频率动？怎样知道一步步推进的结果可信？ |
| 16 | [双势阱：隧穿就是拍频](16-double-well.md) | 从左阱出发的概率流到右阱、再流回来，这个周期由什么决定？ |
| 17 | [势垒散射：隧穿与动量平均](17-barrier-scattering.md) | 能量不够的波包有多大概率穿过势垒？怎样用两种方法核对？ |
| 18 | [周期边界与分裂算符：怎样判断结果可信](18-periodic-split-operator.md) | 换一种边界、换一种算法，什么变好了、什么变差了？ |

**附录**

| 附录 | 主题 | 内容 |
|---|---|---|
```

- [ ] **Step 4: Fill the registries.** In `tests/test_textbook.py` replace the line `PART_II_FIGURE_NUMBERS: dict[tuple[str, str], FigureNumber] = {}` with:

```python
PART_II_FIGURE_NUMBERS: dict[tuple[str, str], FigureNumber] = {
    # chapter 12
    ("12.1", "2"): FigureNumber("param", "width"),
    ("12.1", "0.015625"): FigureNumber("param", "dx"),
    ("12.1", "8"): FigureNumber("count"),
    ("12.1", "1.2336"): FigureNumber("energy", 0),
    ("12.1", "4.9338"): FigureNumber("energy", 1),
    ("12.2", "0.25"): FigureNumber("param", "dx"),
    ("12.2", "7"): FigureNumber("points"),
    ("12.2", "30.78"): FigureNumber("energy", 6),
    ("12.2", "60.45"): FigureNumber("reference", 6),
    ("12.3", "0.03125"): FigureNumber("param", "dx"),
    ("12.3", "0.015625"): FigureNumber("ladder_dx", 1),
    ("12.3", "0.0078125"): FigureNumber("ladder_dx", 2),
    ("12.3", "2.00"): FigureNumber("order", 0),
    # chapter 13
    ("13.1", "1"): FigureNumber("param", "omega"),
    ("13.1", "10"): FigureNumber("param", "box"),
    ("13.1", "0.02"): FigureNumber("param", "dx"),
    ("13.1", "12"): FigureNumber("count"),
    ("13.1", "0.5"): FigureNumber("energy", 0),
    ("13.2", "1"): FigureNumber("turning", 0),
    ("13.2", "15.73 %"): FigureNumber("level_metric", 0),
    ("13.3", "3"): FigureNumber("param", "box"),
    ("13.3", "0.02"): FigureNumber("param", "dx"),
    ("13.3", "0.0004"): FigureNumber("actual_error", 0),
    ("13.3", "5"): FigureNumber("level"),
    ("13.3", "5.5"): FigureNumber("reference", 5),
    ("13.3", "6.47"): FigureNumber("energy", 5),
    ("13.4", "10"): FigureNumber("param", "box"),
    ("13.4", "12"): FigureNumber("count"),
    ("13.4", "2.00"): FigureNumber("order_all"),
    ("13.4", "11"): FigureNumber("level"),
    ("13.4", f"{MINUS}0.0033"): FigureNumber("actual_error", 11),
    ("13.5", "3"): FigureNumber("param", "box"),
    ("13.5", "0.4"): FigureNumber("param", "dx"),
    ("13.5", f"{MINUS}0.166"): FigureNumber("grid_estimate", 3),
    ("13.5", "+0.164"): FigureNumber("box_estimate", 3),
    ("13.5", f"{MINUS}0.0012"): FigureNumber("actual_error", 3),
    ("13.5", f"{MINUS}0.0025"): FigureNumber("budget_sum", 3),
    # chapter 14
    ("14.1", "10"): FigureNumber("param", "depth"),
    ("14.1", "1"): FigureNumber("param", "halfwidth"),
    ("14.1", "8"): FigureNumber("param", "box"),
    ("14.1", "0.005"): FigureNumber("param", "dx"),
    ("14.1", "3"): FigureNumber("bound_count"),
    ("14.1", f"{MINUS}9.1802"): FigureNumber("energy", 0),
    ("14.1", f"{MINUS}6.7790"): FigureNumber("energy", 1),
    ("14.1", f"{MINUS}3.0543"): FigureNumber("energy", 2),
    ("14.1", "1.6 %"): FigureNumber("level_metric", 0),
    ("14.1", "6.9 %"): FigureNumber("level_metric", 1),
    ("14.1", "20.0 %"): FigureNumber("level_metric", 2),
    ("14.2", "0.5"): FigureNumber("param", "depth"),
    ("14.2", "32"): FigureNumber("param", "box"),
    ("14.2", f"{MINUS}0.2269"): FigureNumber("energy", 0),
    ("14.2", "32.6 %"): FigureNumber("level_metric", 0),
    ("14.2", "1.48"): FigureNumber("level_metric", 0),
    ("14.3", "20"): FigureNumber("param", "depth"),
    ("14.3", "5"): FigureNumber("bound_count"),
    ("14.3", f"{MINUS}0.0274"): FigureNumber("reference", 4),
    ("14.3", "8"): FigureNumber("param", "box"),
    ("14.3", f"{MINUS}0.0237"): FigureNumber("energy", 4),
    ("14.4", "10"): FigureNumber("param", "depth"),
    ("14.4", "2.00"): FigureNumber("order", 0),
    ("14.4", "1.00"): FigureNumber("point_order", 0),
    ("14.4", "0.005"): FigureNumber("param", "dx"),
    ("14.4", "0.0033"): FigureNumber("point_error", 0),
    # chapter 15
    ("15.1", "0.3603"): FigureNumber("series_max", "mean_x"),
    ("15.1", "1.698"): FigureNumber("closed", "16/(3*pi)"),
    ("15.2", f"{MINUS}10"): FigureNumber("series", ("mean_x", 0)),
    ("15.2", "2"): FigureNumber("param", "k"),
    ("15.2", "0.05"): FigureNumber("param", "dx"),
    ("15.2", "12"): FigureNumber("time"),
    ("15.2", "13.958"): FigureNumber("series", "mean_x"),
    ("15.2", "14"): FigureNumber("series_reference", "mean_x"),
    ("15.3", "1e-11"): FigureNumber("diagnostics_below"),
    ("15.3", "1e-10"): FigureNumber("series_threshold", "norm_error"),
    ("15.3", "3.9e-10"): FigureNumber("series_max", "edge_probability"),
    ("15.4", "4"): FigureNumber("param", "k"),
    ("15.4", "0.2"): FigureNumber("param", "dx"),
    ("15.4", "0.8"): FigureNumber("formula", "k*dx"),
    ("15.4", "8"): FigureNumber("time"),
    ("15.4", "3.34"): FigureNumber("series_lag", "mean_x"),
    ("15.4", "3.59"): FigureNumber("formula", "sin(k*dx)/dx"),
    ("15.5", "3"): FigureNumber("param", "x0"),
    ("15.5", "10"): FigureNumber("param", "substeps"),
    ("15.5", "0.0067"): FigureNumber("series_deviation", "mean_x"),
    # chapter 16
    ("16.1", "10"): FigureNumber("param", "depth"),
    ("16.1", "0.5"): FigureNumber("param", "sep"),
    ("16.1", f"{MINUS}7.8745"): FigureNumber("energy", 0),
    ("16.1", f"{MINUS}7.5396"): FigureNumber("energy", 1),
    ("16.1", "0.3349"): FigureNumber("gap", 0),
    ("16.2", "9.33"): FigureNumber("time"),
    ("16.2", "28"): FigureNumber("frame"),
    ("16.2", "99.3 %"): FigureNumber("series", "p_right"),
    ("16.2", "0.7 %"): FigureNumber("series", ("p_right", 0)),
    ("16.3", "40"): FigureNumber("time", 120),
    ("16.3", "1e-5"): FigureNumber("deviation_below", "p_right"),
    ("16.3", "18.76"): FigureNumber("run_metric"),
    ("16.4", "1.5"): FigureNumber("param", "sep"),
    ("16.4", "40"): FigureNumber("time"),
    ("16.4", "1.75 %"): FigureNumber("series", "p_right"),
    # chapter 17
    ("17.1", "1"): FigureNumber("param", "height"),
    ("17.1", "0.5"): FigureNumber("param", "energy"),
    ("17.1", "55"): FigureNumber("time"),
    ("17.1", "42.0 %"): FigureNumber("series", "p_right"),
    ("17.1", "58.0 %"): FigureNumber("series", "p_left"),
    ("17.2", "2"): FigureNumber("param", "width"),
    ("17.2", "0.0760"): FigureNumber("series", ("p_right", 120)),
    ("17.2", "0.07597"): FigureNumber("run_metric"),
    ("17.2", "0.07065"): FigureNumber("run_metric"),
    ("17.3", "2"): FigureNumber("param", "energy"),
    ("17.3", "11.1 %"): FigureNumber("series", "p_left"),
    ("17.4", "0.5"): FigureNumber("param", "energy"),
    ("17.4", "27.5"): FigureNumber("time"),
    ("17.4", "3.14"): FigureNumber("formula", "pi/sqrt(2*energy)"),
    # chapter 18
    ("18.1", "64"): FigureNumber("points"),
    ("18.1", "0.4996"): FigureNumber("energy", 1),
    ("18.1", "0.5"): FigureNumber("level_metric", 1),
    ("18.1", "0.1589"): FigureNumber("level_metric", 1),
    ("18.1", "0.1592"): FigureNumber("level_metric", 1),
    ("18.2", "4"): FigureNumber("param", "k"),
    ("18.2", "0.05"): FigureNumber("param", "dx"),
    ("18.2", "40"): FigureNumber("x_max"),
    ("18.2", "82"): FigureNumber("first_edge_frame"),
    ("18.2", "8.2"): FigureNumber("time", 82),
    ("18.2", "12"): FigureNumber("time"),
    ("18.3", f"{MINUS}40"): FigureNumber("x_min"),
    ("18.3", "40"): FigureNumber("x_max"),
    ("18.3", "12"): FigureNumber("time"),
    ("18.3", "38.000"): FigureNumber("series", "mean_x"),
    ("18.4", "1"): FigureNumber("param", "substeps"),
    ("18.4", "0.4151"): FigureNumber("series_deviation", "mean_x"),
    ("18.4", "2.8883"): FigureNumber("series", ("mean_x", 120)),
    ("18.5", "1"): FigureNumber("param", "substeps"),
    ("18.5", "2.5e-3"): FigureNumber("series_max", "energy_drift"),
}
```

and the line `PART_II_PROSE_NUMBERS: dict[tuple[str, str], tuple[str, FigureNumber]] = {}` with:

```python
PART_II_PROSE_NUMBERS: dict[tuple[str, str], tuple[str, FigureNumber]] = {
    ("12-grid-infinite-well.md", "16.000000"): (
        "mode=lab1d&exp=infinite-well&width=2&dx=0.25&level=3&view=levels",
        FigureNumber("energy", 3),
    ),
    ("12-grid-infinite-well.md", f"{MINUS}8.03e-4"): (
        "mode=lab1d&exp=infinite-well&width=2&dx=0.0625&level=0&view=levels",
        FigureNumber("relative_error", 0),
    ),
    ("12-grid-infinite-well.md", f"{MINUS}2.01e-4"): (
        "mode=lab1d&exp=infinite-well&width=2&dx=0.03125&level=0&view=levels",
        FigureNumber("relative_error", 0),
    ),
    ("14-finite-well.md", "+1.6e-5"): (
        "mode=lab1d&exp=finite-well&depth=10&halfwidth=1&box=8&dx=0.005&level=0&view=convergence",
        FigureNumber("grid_estimate", 0),
    ),
    ("14-finite-well.md", "+2.4e-5"): (
        "mode=lab1d&exp=finite-well&depth=10&halfwidth=1&box=8&dx=0.005&level=0&view=convergence",
        FigureNumber("grid_estimate", 1),
    ),
    ("14-finite-well.md", f"{MINUS}6.7e-5"): (
        "mode=lab1d&exp=finite-well&depth=10&halfwidth=1&box=8&dx=0.005&level=0&view=convergence",
        FigureNumber("grid_estimate", 2),
    ),
    ("14-finite-well.md", f"{MINUS}0.0277"): (
        "mode=lab1d&exp=finite-well&depth=20&halfwidth=1&box=32&dx=0.005&level=4&view=levels",
        FigureNumber("energy", 4),
    ),
    ("14-finite-well.md", f"{MINUS}0.0003"): (
        "mode=lab1d&exp=finite-well&depth=20&halfwidth=1&box=32&dx=0.005&level=4&view=levels",
        FigureNumber("grid_estimate", 4),
    ),
    ("15-wave-packets.md", f"{MINUS}0.3603"): (
        "mode=lab1d&exp=well-superposition&states=1-2&view=observable",
        FigureNumber("series", ("mean_x", 0)),
    ),
    ("15-wave-packets.md", "13.336"): (
        "mode=lab1d&exp=free-packet&k=2&dx=0.2&frame=120&view=density",
        FigureNumber("series", ("mean_x", 120)),
    ),
    ("15-wave-packets.md", "13.833"): (
        "mode=lab1d&exp=free-packet&k=2&dx=0.1&frame=120&view=density",
        FigureNumber("series", ("mean_x", 120)),
    ),
    ("15-wave-packets.md", "3.593"): (
        "mode=lab1d&exp=free-packet&k=2&dx=0.05&frame=120&view=density",
        FigureNumber("series", ("sigma_x", 120)),
    ),
    ("15-wave-packets.md", "1e-11"): (
        "mode=lab1d&exp=free-packet&k=4&dx=0.2&view=diagnostics",
        FigureNumber("conservation_below"),
    ),
    ("16-double-well.md", "0.334939"): (
        "mode=lab1d&exp=double-well&depth=10&sep=0.5&level=0&view=levels",
        FigureNumber("gap", 0),
    ),
    ("16-double-well.md", "0.047107"): (
        "mode=lab1d&exp=double-well&depth=10&sep=1&level=0&view=levels",
        FigureNumber("gap", 0),
    ),
    ("16-double-well.md", "0.006617"): (
        "mode=lab1d&exp=double-well&depth=10&sep=1.5&level=0&view=levels",
        FigureNumber("gap", 0),
    ),
    ("16-double-well.md", "0.1676"): (
        "mode=lab1d&exp=double-well-tunnelling&sep=0.5&frame=120&view=density",
        FigureNumber("series", ("p_right", 120)),
    ),
    ("16-double-well.md", "1.2e-6"): (
        "mode=lab1d&exp=double-well-tunnelling&sep=0.5&view=observable",
        FigureNumber("series_deviation", "p_right"),
    ),
    ("17-barrier-scattering.md", "0.665"): (
        "mode=lab1d&exp=barrier&height=1&energy=1&width=1&frame=120&view=density",
        FigureNumber("series", ("p_right", 120)),
    ),
    ("18-periodic-split-operator.md", "1e-13"): (
        "mode=lab1d&exp=coherent-state&x0=3&scheme=crank-nicolson&substeps=1&view=diagnostics",
        FigureNumber("conservation_below"),
    ),
    ("18-periodic-split-operator.md", "2.5e-5"): (
        "mode=lab1d&exp=coherent-state&x0=3&scheme=split-operator&substeps=10&view=diagnostics",
        FigureNumber("series_max", "energy_drift"),
    ),
    ("18-periodic-split-operator.md", "0.015"): (
        "mode=lab1d&exp=coherent-state&x0=3&scheme=split-operator&substeps=1&view=observable",
        FigureNumber("series_deviation", "mean_x"),
    ),
}
```

Every entry was checked during planning against the review kit's value (the kit line is named in each chapter task's Step 3); Step 5 checks them against the builders.

Run: `uv run --locked ruff format tests/test_textbook.py && uv run --locked ruff check tests/test_textbook.py`
Expected: `1 file left unchanged` and `All checks passed!`.

- [ ] **Step 5: Recompute every number from the builders.**

Run: `uv run --locked --group docs pytest tests/test_textbook.py -q --durations=5`
Expected at this point: everything passes except `test_no_textbook_page_keeps_a_pending_review_marker` (the drafts still carry five `【待复核】`), plus any registry mismatch. Record the five slowest durations in the task report (spec §7 budgets 30 s for all new Python tests; the payloads are cached per session by `one_d_payload`).

Print what the builders compute for every marked or mismatched literal:

Run: `uv run --locked --no-sync python -B -c "import sys; sys.path.insert(0, 'tests'); from test_textbook import figure_numbers_report as r; print('\n\n'.join(r(label) for label in ('15.2', '15.4', '18.3')))"`
Run: `uv run --locked --no-sync python -B -c "import sys; sys.path.insert(0, 'tests'); import test_textbook as t; [print(page, literal, t.figure_number_values(entry, t.one_d_payload(link), t.link_state(link), literal)) for (page, literal), (link, entry) in t.PART_II_PROSE_NUMBERS.items()]"`

Expected: one row per literal with the builder's values; with the planning kit they read 13.9581 (15.2), 3.3417 (15.4), 38.000 (18.3), 13.3359 and 13.8328 (prose, chapter 15).

- [ ] **Step 6: Resolve, following these rules exactly.**
  1. **A literal marked `【待复核】`** (13.958 and 3.34 in captions 15.2 and 15.4, 38.000 in caption 18.3, 13.336 and 13.833 in chapter 15's body): if the builder's value rounds to the printed literal, delete the marker; otherwise replace the literal on the page by the builder's value rounded to the same number of decimals, change the registry key to the new literal, then delete the marker. Nothing else about the sentence changes.
  2. **Any other mismatch** (a literal without a marker whose builder value does not round to it): do not edit the page or the registry. Compare with the kit line named in that chapter's task. If the kit agrees with the page, the builder and the independent reference disagree: stop and report the literal, both values, the kit line and the contract clause in question to the controller (it may be a Part B defect). If the kit agrees with the builder, report it as a planning error.
  3. **A metric the payload does not carry** (`level_metric`, `run_metric` or `headline` returning no matching value): remove that number from the caption, keep the physics in words, restate the value in the body only if it is analytic (erfc 1, 1/κ, 𝒯(ε₀), 𝒯̄, m/2π) and record the change in the task report for Part B.
  4. Never widen a tolerance, change a `FigureNumber` kind to a context kind, or add a caption number to make a test pass.

Run: `uv run --locked --group docs pytest tests/test_textbook.py -q`
Expected: all passed (`24 passed`).

- [ ] **Step 7: Run the docs gates.**

Run: `uv run --locked --group docs pytest tests/test_textbook.py tests/test_mkdocs_system.py tests/test_docs_integrity.py tests/test_bibliography.py -q`
Expected: all passed.
Run: `uv run --locked --group docs mkdocs build --strict`
Expected: exit 0, no warnings (every cross-link and anchor in Part II resolves).
Run: `grep -rn "【待复核】" docs/ ; echo "exit=$?"`
Expected: `exit=1` (nothing found).

- [ ] **Step 8: Pre-commit gate, then commit.**

Run: `uv run --locked --group docs pytest --cov=quviz --cov-report=term-missing -q`
Expected: exit 0, only `passed`, `Required test coverage of 85% reached.`
Run: `uv run --locked ruff check tests/test_textbook.py && uv run --locked ruff format --check tests/test_textbook.py && uv run --locked --group docs python scripts/render_reference_index.py --check`
Expected: `All checks passed!`, `1 file already formatted`, exit 0.

```bash
git add tests/test_textbook.py mkdocs.yml docs/textbook design/drafts
git commit -m "docs(textbook): publish Part II chapters 12-18 with every figure number pinned to the builders" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

---

### Task E3.1: Part I statements that M2 makes false (index, chapter 0, chapter 9, home, source map)

Complexity: integration

**Files:**
- Modify: `docs/textbook/index.md` (title, introduction, reading item 1), `docs/textbook/00-how-to-use.md` (reading path, lab tour, figures, static catalogue, exercise 0.3), `docs/textbook/09-superposition-time.md` (lines about the analytic clock), `docs/index.md` (the three passages of spec §4.5: lines 9–10, 43 and 59), `docs/references/source-map.md` (the TISE/TDSE row), `tests/test_textbook.py` (six `ReviewPin`s)

**Interfaces:**
- Consumes: Part II pages and anchors (E2); spec §4.4 wording for the 1D workbench (工作台「氢原子」「一维」, SVG 舞台, 可信度 card, 警告带, 时间胶囊 with 「帧 f / 120」 and 「重播」).
- Produces: corrected Part I pages for the physics review (E6). The home-page pins of `tests/test_docs_integrity.py` (`解析含时叠加态`, `平面切片`, the 教材 link before the Phase 0 link) and every existing `ReviewPin` `right` fragment on chapters 0 and 9 stay true. README's capability sentence belongs to Part F.

- [ ] **Step 1: Pin the corrections (failing test).** In `tests/test_textbook.py`, append these entries at the end of the `PHYSICS_REVIEW_PINS` tuple, after the last existing `ReviewPin(...)` and before the closing `)`:

```python
    # M2 (Part II): Part I sentences that the one-dimensional lab made false.
    ReviewPin("00-how-to-use.md", "全书分四个阶段", "全书分两部分"),
    ReviewPin("00-how-to-use.md", "实验室是一块铺满屏幕的三维画布", "「一维」是一张 SVG 图表舞台"),
    ReviewPin(
        "00-how-to-use.md",
        "- 实验室需要浏览器支持 WebGL。",
        "一维工作台只画 SVG，不需要 WebGL",  # noqa: RUF001
    ),
    ReviewPin(
        "09-superposition-time.md", "实验室正是这样计算叠加态的", "氢原子工作台正是这样计算叠加态的"
    ),
    ReviewPin("09-superposition-time.md", "\n最后一帧之后回到", "一维工作台的演化实验不循环"),
    ReviewPin(
        "09-superposition-time.md",
        "误区：实验室里的时间演化是数值积分出来的",  # noqa: RUF001
        "误区：氢原子工作台里的时间演化是数值积分出来的",  # noqa: RUF001
    ),
```

- [ ] **Step 2: Run and see it fail.**

Run: `uv run --locked --group docs pytest tests/test_textbook.py -q -k physics_review`
Expected: `1 failed`, with exactly six `the reviewed error is back: …` lines and six `the correction is missing: …` lines, one pair per new pin. This is the red run CLAUDE.md requires.

- [ ] **Step 3: Edit the pages.** Make each replacement below exactly once (each old text occurs exactly once; use the editor, not the shell).

`docs/textbook/index.md` — replace

```markdown
# 教材：看得见的氢原子量子力学

这套教材面向正在学习本科量子力学或结构化学的读者，假设你熟悉微积分、复数和矩阵的基本运算。
全书只讨论一个体系——氢原子（以及把核电荷换成 $Z$ 的类氢离子），但从波函数、能级和径向分布一路讲到
相位、概率流、含时叠加态和实验测量。每一章的交互图都来自同一套 Python 解析计算，浏览器只负责绘制。
```

with

```markdown
# 教材：从氢原子到一维数值实验室

这套教材面向正在学习本科量子力学或结构化学的读者，假设你熟悉微积分、复数和矩阵的基本运算；第二部分还用到
Fourier 变换，所需的部分在第 15 章给出。全书分两部分。第一部分只讨论一个体系——氢原子（以及把核电荷换成 $Z$
的类氢离子），从波函数、能级和径向分布一路讲到相位、概率流、含时叠加态和实验测量，交互图来自 Python 的解析计算。
第二部分是一维数值实验室：把薛定谔方程放到网格上求解，从有公式可以对照的势阱与谐振子，一直算到双势阱与势垒，
并且每一次都追问“这个数错了多少，我怎么知道”。两部分的计算都在 Python 中完成，浏览器只负责绘制。
```

and replace

```markdown
1. 按章节顺序阅读：后面的章节默认你已经熟悉前面的记号。
```

with

```markdown
1. 第一部分按章节顺序阅读；第二部分的第 12–14 章只需要第 1 章，第 15–18 章还用到第 8 章的概率流和第 9 章的拍频。
   后面的章节默认你已经熟悉前面的记号。
```

`docs/textbook/00-how-to-use.md` — ten replacements. (1) Replace

```markdown
预备知识是微积分、复数，以及线性代数中“基与基之间的幺正变换”。量子力学的其余概念都在用到时引入。

全书分四个阶段：
```

with

```markdown
预备知识是微积分、复数，以及线性代数中“基与基之间的幺正变换”；第二部分还用到 Fourier 变换，所需的部分在
第 15 章给出。量子力学的其余概念都在用到时引入。

全书分两部分。第一部分（第 1–11 章）用公式画出氢原子，分四个阶段：
```

(2) Replace

```markdown
4. 第 10–11 章回答“图与实验、化学是什么关系”：从密度到实验图样、对称性与杂化。
```

with

```markdown
4. 第 10–11 章回答“图与实验、化学是什么关系”：从密度到实验图样、对称性与杂化。

第二部分（第 12–18 章）是一维数值实验室：把薛定谔方程放到网格上求解，每一次都追问“这个数错了多少，我怎么知道”。
第 12–14 章讲定态（无限深势阱、谐振子、有限深势阱），只需要第 1 章；第 15–18 章讲时间演化（波包、双势阱、势垒、
周期边界），还用到第 8 章的概率流与连续性方程和第 9 章的拍频。
```

(3) Replace

```markdown
实验室是一块铺满屏幕的三维画布，所有控件都是浮在画布上的半透明面板。
```

with

```markdown
实验室有两个工作台：「氢原子」是一块铺满屏幕的三维画布，「一维」是一张 SVG 图表舞台；所有控件都是浮在舞台上的
半透明面板。宽屏时，顶栏的品牌旁边有「氢原子 / 一维」切换；窄屏时，它在控制面板的第一行。下面先介绍氢原子工作台，
最后一条介绍一维工作台。
```

(4) Replace

```markdown
  五个按钮。在本地实时版里，药丸标签显示「实时计算」，「查看 OpenAPI」取代「教材」按钮。
```

with

```markdown
  五个按钮。在本地实时版里，药丸标签显示「实时计算」，「查看 OpenAPI」取代「教材」按钮。「保存图像」在氢原子工作台
  保存画布的 PNG，在一维工作台保存舞台的 SVG。
```

(5) Replace

```markdown
    - 能量简并的叠加态显示「能量简并：密度不随时间变化」。
```

with

```markdown
    - 能量简并的叠加态显示「能量简并：密度不随时间变化」；
    - 一维工作台的定态显示「定态：$\lvert\psi\rvert^2$ 不随时间变化；实部与虚部按 $e^{-iEt/\hbar}$ 转动」；一维的演化实验是一个
      有限的时钟，共 121 帧，读数写成「帧 f / 120」，播完停在最后一帧并提供「重播」，从不自动播放。
```

(6) Replace

```markdown
- 在宽度不超过 820px 的屏幕上，控制面板和「科学详情」面板改为从底部拉出的抽屉。
```

with

```markdown
- 在宽度不超过 820px 的屏幕上，控制面板和「科学详情」面板改为从底部拉出的抽屉。
- **一维工作台**的舞台画势能曲线、能级或概率密度，也可以切换到收敛图、误差账本、可观测量和诊断图；「科学详情」的
  「概览」里多一张「可信度」卡片，逐行列出范数、能量、收敛阶、盒子等检查的数值、阈值与判定。结果需要提醒、或者
  这组参数是故意演示时，舞台顶部会出现一条警告带，嵌入图里也看得见。
```

(7) Replace

```markdown
- **加载交互图**：在页面内运行实验室的嵌入模式。嵌入模式只保留画布、图例胶囊、时间胶囊、左上角的一条状态提示和一个
  「在实验室中打开」链接，其余面板都隐藏，方便你专注于这一张图。
```

with

```markdown
- **加载交互图**：在页面内运行实验室的嵌入模式。嵌入模式只保留画布（一维图是图表舞台）、图例胶囊、时间胶囊、
  左上角的一条状态提示和一个「在实验室中打开」链接，一维图还保留舞台顶部的警告带；其余面板都隐藏，方便你专注于这一张图。
```

(8) Replace

```markdown
  顶栏的「复制链接」复制的就是带有深链接的完整地址。深链接中每个键的含义见附录 B。
- 实验室需要浏览器支持 WebGL。浏览器不运行 JavaScript 时，交互图不可用，但图注仍然作为普通图注显示，可以照常阅读。
```

with

```markdown
  一维图的深链接以 `mode=lab1d` 开头，记录实验、它的全部参数、选中的能级或暂停时的帧、视图和叠加层。
  顶栏的「复制链接」复制的就是带有深链接的完整地址。深链接中每个键的含义见附录 B。
- 氢原子工作台需要浏览器支持 WebGL；一维工作台只画 SVG，不需要 WebGL。浏览器不运行 JavaScript 时，交互图不可用，
  但图注仍然作为普通图注显示，可以照常阅读。
```

(9) Replace

```markdown
  时间取播放器的各帧。两个能量简并的预设（$2s+2p_z$ 与 $2p_{+1}+2p_{-1}$）密度不随时间变化，只存 $t=0$ 一帧。

在教材版里，样本数、随机种子、网格、包围概率、流线种子数和 $Z$ 都固定为目录中的值，只能查看，不能修改。
```

with

```markdown
  时间取播放器的各帧。两个能量简并的预设（$2s+2p_z$ 与 $2p_{+1}+2p_{-1}$）密度不随时间变化，只存 $t=0$ 一帧；
- 一维工作台的 11 个实验：每个参数取目录列出的几个值，各参数的全部组合共 49 组，第 12–18 章的每张一维图都在其中；
  演化实验一次存下全部 121 帧。

在教材版里，样本数、随机种子、网格、包围概率、流线种子数和 $Z$ 都固定为目录中的值，只能查看，不能修改；一维实验的
滑块只停在预先计算的取值上。
```

(10) Replace

```markdown
??? question "思考题 0.3：为什么同一页面同时只保留一个交互图？"

    每张交互图都是一个独立的实验室页面，各自持有一个 WebGL 上下文和相应的显存，而浏览器能同时保持存活的
    WebGL 上下文数量是有限的。先关掉旧的再加载新的，可以避免浏览器自行回收某个上下文，让已经打开的图突然失效。
```

with

```markdown
??? question "思考题 0.3：为什么同一页面同时只保留一个交互图？"

    每张交互图都是一个独立的实验室页面。氢原子图各自持有一个 WebGL 上下文和相应的显存，而浏览器能同时保持存活的
    WebGL 上下文数量是有限的；一维图虽然只画 SVG、不用 WebGL，也要加载一整个实验室。先关掉旧的再加载新的，
    可以避免浏览器自行回收某个上下文、让已经打开的图突然失效，也让页面保持轻快。
```

`docs/textbook/09-superposition-time.md` — three replacements. (1) Replace

```markdown
实验室正是这样计算叠加态的：给每一项乘上它的解析相位因子，再把各项相加。其中没有数值的时间步进，所以也没有随时间累积的误差。
```

with

```markdown
氢原子工作台正是这样计算叠加态的：给每一项乘上它的解析相位因子，再把各项相加。其中没有数值的时间步进，所以也没有随时间累积的误差。
一维工作台处理的多是没有这样现成解的问题，要一步一步地推进时间，所以它的每次运行都附带范数、能量与连续性的诊断（第 15 章）。
```

(2) Replace

```markdown
最后一帧之后回到 $t=0$。每一帧的时刻都由帧号单独算出，取整误差不会逐帧累积，每一圈都重复完全相同的帧。
```

with

```markdown
对这两个三维预设，最后一帧之后回到 $t=0$。每一帧的时刻都由帧号单独算出，取整误差不会逐帧累积，每一圈都重复完全相同的帧。
一维工作台的演化实验不循环：它只算有限的一段时间，播完停在最后一帧（第 15 章）。
```

(3) Replace

```markdown
!!! warning "误区：实验室里的时间演化是数值积分出来的"

    实验室直接用解析的相位因子 $e^{-iE_kt/\hbar}$ 计算每一时刻的 $\Psi$，没有时间步进，也就没有随时间累积的误差。
    $0.2\,\hbar/E_h$ 的时间格点只决定画出哪些时刻，不影响每一帧的精度。
```

with

```markdown
!!! warning "误区：氢原子工作台里的时间演化是数值积分出来的"

    氢原子工作台直接用解析的相位因子 $e^{-iE_kt/\hbar}$ 计算每一时刻的 $\Psi$，没有时间步进，也就没有随时间累积的误差。
    $0.2\,\hbar/E_h$ 的时间格点只决定画出哪些时刻，不影响每一帧的精度。一维工作台则确实做数值的时间步进
    （Crank–Nicolson 与分裂算符，第 15 章、第 18 章），所以它的每次运行都附带守恒量与连续性残差的诊断。
```

`docs/index.md` — three replacements (keep every other line, including the hero, the buttons and the `$$` block). (1) Replace

```markdown
QuViz 是一本可以动手的氢原子量子力学教材：每章的交互图都是真实计算出的量子态，点开就能在三维实验室里
旋转、切片、播放时间演化。科学计算与前端渲染分开：Python 负责状态、observable、采样与验证；
```

with

```markdown
QuViz 是一本可以动手的量子力学教材：第一部分的交互图都是真实计算出的氢原子量子态，点开就能在三维实验室里
旋转、切片、播放时间演化；第二部分在一维数值实验室里求解势阱、谐振子、双势阱与势垒，每个数都带着参照与误差。
科学计算与前端渲染分开：Python 负责状态、observable、采样与验证；
```

(2) Replace

```markdown
当前 Alpha 基线覆盖解析氢样轨道、实/复球谐、概率密度、相位、定态与解析含时叠加态概率流、单一可分离态的独立采样、$\psi$/相位平面切片，以及受验证范围约束的三维等值面和浏览器场景。1D/2D/3D TISE/TDSE、一般叠加态与多电子采样、完整点群与 SALC、分子轨道和实验前向模型仍属于路线图。
```

with

```markdown
当前 Alpha 基线覆盖解析氢样轨道、实/复球谐、概率密度、相位、定态与解析含时叠加态概率流、单一可分离态的独立采样、$\psi$/相位平面切片、受验证范围约束的三维等值面和浏览器场景，以及一维 TISE/TDSE 数值实验室（Dirichlet 与周期边界、网格与盒长收敛、Crank–Nicolson 与分裂算符、范数/能量/连续性诊断）。2D/3D TISE/TDSE、一般叠加态与多电子采样、完整点群与 SALC、分子轨道和实验前向模型仍属于路线图。
```

(3) Replace

```markdown
- [教材](textbook/index.md)：按学习顺序讲氢原子的波函数、能级、径向分布、相位、概率流与含时叠加态，每章配交互图；
```

with

```markdown
- [教材](textbook/index.md)：第一部分按学习顺序讲氢原子的波函数、能级、径向分布、相位、概率流与含时叠加态；第二部分在一维网格上求解薛定谔方程，并讲清每个数值结果的误差从哪里来；每章配交互图；
```

`docs/references/source-map.md` — replace the table row

```markdown
| TISE/TDSE 方法路线 | [@crank1947; @feit1982-spectral] | 尚待 M2：收敛、范数、能量、连续性 | 文献存在不等于求解器已实现 |
```

with

```markdown
| 一维 TISE/TDSE 方法 | [@crank1947; @feit1982-spectral] | M2 一维实验室：Richardson 收敛阶、盒子估计、范数、能量、连续性与通量恒等式（`tests/test_one_d_eigen.py`、`tests/test_one_d_propagate.py`） | `crank1947` 只支撑格式的来源（热传导方程）；CN 对薛定谔方程的幺正性由算符形式直接推出；二维、三维与径向 Coulomb 属于 M3 |
```

- [ ] **Step 4: Run and see it pass.**

Run: `uv run --locked --group docs pytest tests/test_textbook.py tests/test_mkdocs_system.py tests/test_docs_integrity.py tests/test_bibliography.py -q`
Expected: all passed, including `test_physics_review_corrections_stay_fixed`, `test_capability_summaries_do_not_regress_to_pre_slice_status` and `test_home_page_leads_into_the_textbook_and_keeps_the_browser_smoke_targets`.
Run: `uv run --locked --group docs mkdocs build --strict`
Expected: exit 0.
Run: `wc -l docs/textbook/00-how-to-use.md docs/textbook/09-superposition-time.md`
Expected: `175 docs/textbook/00-how-to-use.md` and `241 docs/textbook/09-superposition-time.md` (the edits add 19 lines to chapter 0 and 3 to chapter 9).

- [ ] **Step 5: Pre-commit gate, then commit.**

Run: `uv run --locked --group docs pytest --cov=quviz --cov-report=term-missing -q`
Expected: exit 0, only `passed`, `Required test coverage of 85% reached.`
Run: `uv run --locked ruff check tests/test_textbook.py && uv run --locked ruff format --check tests/test_textbook.py && uv run --locked --group docs python scripts/render_reference_index.py --check`
Expected: `All checks passed!`, `1 file already formatted`, exit 0.

```bash
git add tests/test_textbook.py docs/textbook/index.md docs/textbook/00-how-to-use.md docs/textbook/09-superposition-time.md docs/index.md docs/references/source-map.md
git commit -m "docs(textbook): scope Part I statements to hydrogen and introduce the 1D workbench" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

---

### Task E3.2: Appendices — Part II misconceptions, 1D symbols and the 1D deep-link grammar

Complexity: integration

**Files:**
- Modify: `docs/textbook/appendix-a-misconceptions.md` (18 new sections before the closing paragraph; one sentence in `#nodes-and-kinetic-energy`), `docs/textbook/appendix-b-notation-units.md` (new section `#one-dimension`; the 1D grammar in `#deep-links`), `tests/test_textbook.py` (`CHAPTERS` for both appendices; `test_quoted_deep_links_are_catalogue_states_in_the_lab_key_order`)

**Interfaces:**
- Consumes: the `#misconceptions` anchors of chapters 12–18 and 9, 10 (E2); `LAB1D_LEADING_KEYS`, `LAB1D_TRAILING_KEYS`, and `deep_link_problems` dispatching `mode=lab1d` (E1).
- Produces: anchors `appendix-a-misconceptions.md#{grid-values-vs-energy,…,periodic-is-not-open}` (one per Part II misconception, in chapter order) and `appendix-b-notation-units.md#one-dimension`; the appendix-B 1D key-order literal `` `embed, mode, exp, <各参数按目录顺序>, level, frame, view, ov` `` and a third quoted deep link. Part F's urlState mirror test may read `LAB1D_LEADING_KEYS`/`LAB1D_TRAILING_KEYS`.

- [ ] **Step 1: Register the new sections and the new literal (failing test).** In `tests/test_textbook.py`:

(a) In the `"appendix-a-misconceptions.md"` entry of `CHAPTERS`, replace

```python
            "detector-image-is-not-density",
            "hybrids-are-not-observables",
        ),
```

with

```python
            "detector-image-is-not-density",
            "hybrids-are-not-observables",
            "grid-values-vs-energy",
            "n-points-n-states",
            "zero-point-energy",
            "nodes-order-energy",
            "fake-accuracy",
            "forbidden-region",
            "box-states-are-not-bound",
            "grid-error-sign",
            "stationary-phase-rotates",
            "conservation-is-not-accuracy",
            "spreading-is-physics",
            "tunnelling-is-not-shuttling",
            "slow-is-not-absent",
            "transmission-is-a-probability",
            "over-barrier-reflection",
            "packet-transmission-is-averaged",
            "split-operator-is-not-always-better",
            "periodic-is-not-open",
        ),
```

(b) In the `"appendix-b-notation-units.md"` entry replace

```python
        sections=("atomic-units", "coordinates", "symbols", "representations", "deep-links"),
```

with

```python
        sections=(
            "atomic-units",
            "coordinates",
            "symbols",
            "one-dimension",
            "representations",
            "deep-links",
        ),
```

(c) In `test_quoted_deep_links_are_catalogue_states_in_the_lab_key_order` replace

```python
    appendix = "appendix-b-notation-units.md"
    assert len(quoted[appendix]) == 2
    order = f"`{', '.join(DEEP_LINK_KEY_ORDER)}`"
    assert order in (TEXTBOOK / appendix).read_text(encoding="utf-8")
```

with

```python
    appendix = "appendix-b-notation-units.md"
    assert len(quoted[appendix]) == 3
    text = (TEXTBOOK / appendix).read_text(encoding="utf-8")
    assert f"`{', '.join(DEEP_LINK_KEY_ORDER)}`" in text
    one_d = (*LAB1D_LEADING_KEYS, "<各参数按目录顺序>", *LAB1D_TRAILING_KEYS)
    assert f"`{', '.join(one_d)}`" in text
```

- [ ] **Step 2: Run and see it fail.**

Run: `uv run --locked --group docs pytest tests/test_textbook.py -q`
Expected: `2 failed`: `test_registered_chapters_match_their_sections_and_figures` (the appendix section lists) and `test_quoted_deep_links_are_catalogue_states_in_the_lab_key_order`.

- [ ] **Step 3: Edit the appendices** (each old text occurs exactly once; use the editor).

`docs/textbook/appendix-a-misconceptions.md` — (1) replace the first line of the closing paragraph

```markdown
这个附录只收录读图和学习中的误区。对具体资料（包括上面引用的科普视频）的逐条纠正，以及本项目自己写错过的内容，
```

with the eighteen new sections followed by that same line:

```markdown
## 格点值对了，能量不一定对 {#grid-values-vs-energy}

**误区**：网格上每个格点的值都与连续解相同，算出的能量就一定准确。

**正解**：能量取决于格点之间的弯曲程度，也就是差分公式对二阶导数的近似。无限深势阱的离散本征矢恰好是正弦在格点上的取样，
可是半个波长只跨两三个格点时，差分把弯曲低估一半，能量只有连续值的一半左右（图 12.2）。

详见[第 12 章](12-grid-infinite-well.md#misconceptions)。

## 网格有几个点，就只有几个态 {#n-points-n-states}

**误区**：网格上的矩阵能算出任意多个能级，想要多少取多少。

**正解**：$N$ 个内点给出 $N\times N$ 的矩阵，只有 $N$ 个本征态，能量也都低于 $2/\Delta x^2$。想要更高的能级，就要更细的网格。

详见[第 12 章](12-grid-infinite-well.md#misconceptions)。

## 谐振子的最低能量不是零 {#zero-point-energy}

**误区**：谐振子的最低能量是零，粒子可以静止在势能最低点。

**正解**：谐振子的能级是 $(n+\tfrac12)\hbar\omega$，最低的是零点能 $\tfrac12\hbar\omega$。位置被限制在势阱里，动量就不能确定为零，
动能与势能的平均值都大于零。

详见[第 13 章](13-harmonic-oscillator.md#misconceptions)。

## 节点排定的是总能量，不是动能 {#nodes-order-energy}

**误区**：节点越多，动能越大，这是一维的定理。

**正解**：一维束缚态按节点数排序的是总能量 $E$（振荡定理）。平均动能随节点增加而增大，只在无限深势阱（$\langle T\rangle=E$）
和谐振子（$\langle T\rangle=E/2$）里成立，不是一维的定理；在能级趋近阱口的类库仑势里，平均动能反而随能级升高而减小。
附录的[节点与平均动能](#nodes-and-kinetic-energy)对氢原子说的是同一件事。

详见[第 13 章](13-harmonic-oscillator.md#misconceptions)。

## 误差小不等于网格和盒子都够好 {#fake-accuracy}

**误区**：一个能级与精确值只差一点点，说明网格和计算盒都足够好。

**正解**：网格误差（对光滑的势为负）与盒子误差（为正）可能大半抵消：盒半宽 3 bohr、$\Delta x=0.4$ bohr 时，谐振子
$n=3$ 能级的两项估计分别约为 $-0.166$ 与 $+0.164$ Ha，实际误差却只有 $-0.0012$ Ha（图 13.5）。要分别估计两项，才知道结果为什么准。

详见[第 13 章](13-harmonic-oscillator.md#misconceptions)。

## 禁区里也能找到粒子 {#forbidden-region}

**误区**：粒子不可能出现在势能高于它总能量的地方。

**正解**：在经典禁区里波函数按指数衰减，但并不为零。深 10 Ha、半宽 1 bohr 的有限深势阱中，三个束缚态在阱外的概率依次约为
1.6 %、6.9 % 与 20.0 %（图 14.1）。能量守恒并不被破坏：能量与位置不能同时取确定值。

详见[第 14 章](14-finite-well.md#misconceptions)。

## 盒态不是束缚态 {#box-states-are-not-bound}

**误区**：计算盒里算出的每个能级都是这个势的束缚态。

**正解**：能量高于两侧势能渐近值的能级是被计算盒离散化了的连续谱，叫作盒态；盒子一变，它们就跟着变。只有能量低于渐近值、
在盒壁处已经衰减掉的能级才是束缚态。

详见[第 14 章](14-finite-well.md#misconceptions)。

## 网格误差的符号说明不了来源 {#grid-error-sign}

**误区**：网格上的能量总是偏低，所以误差为正一定来自盒子。

**正解**：对光滑的势，网格误差为负；势有跳变时，网格误差可正可负，同一个阱的三个束缚态就可能两正一负。
不能只凭误差的符号判断它来自网格还是盒子，要分别做网格加密和盒子加倍。

详见[第 14 章](14-finite-well.md#misconceptions)。

## 定态的相位在转 {#stationary-phase-rotates}

**误区**：定态里什么都不动。

**正解**：定态的 $\lvert\psi\rvert^2$ 与一切可观测量的统计都不随时间变化，但波函数整体乘着 $e^{-iEt/\hbar}$，实部与虚部在转动。
两个能量不同的定态叠加时，相对相位的转动就变成了看得见的拍频（第 9 章、第 15 章）。

详见[第 15 章](15-wave-packets.md#misconceptions)。

## 守恒不等于准确 {#conservation-is-not-accuracy}

**误区**：范数和能量都守恒，数值解就是准确的。

**正解**：Crank–Nicolson 在任何步长下都严格保持范数，也保持能量；可是网格太粗或步长太大时，波包照样跑慢、摆错。
$k_0\Delta x=0.8$ 的自由波包在守恒完好的情况下落后了三个多 bohr（图 15.4）。守恒量只能排除一类错误。

详见[第 15 章](15-wave-packets.md#misconceptions)。

## 波包展宽是物理 {#spreading-is-physics}

**误区**：自由波包越走越宽，是数值误差。

**正解**：自由高斯波包的宽度按 $\sigma(t)=\sigma_0\sqrt{1+(t/2\sigma_0^2)^2}$ 增大，这是不同动量成分以不同速度传播的结果，
解析解也一样展宽。数值误差表现为与解析解的偏离，而不是展宽本身。

详见[第 15 章](15-wave-packets.md#misconceptions)。

## 隧穿振荡不是来回穿梭 {#tunnelling-is-not-shuttling}

**误区**：隧穿振荡说明电子在两个阱之间来回穿梭。

**正解**：从左阱出发的态是两个定态的叠加，它的密度随时间连续地从左阱流到右阱、再流回来，在任何时刻电子都不是「在左阱」
或「在右阱」。一次位置测量总在某一侧找到整个电子，概率是那一刻的 $P_L$ 与 $P_R$。这与第 9 章的叠加态是同一件事。

详见[第 16 章](16-double-well.md#misconceptions)与[第 9 章](09-superposition-time.md#misconceptions)。

## 隧穿慢不等于没有隧穿 {#slow-is-not-absent}

**误区**：两个阱离得足够远，粒子就不会隧穿。

**正解**：劈裂 $\Delta E$ 随间距按 $e^{-\kappa b}$ 减小，拍周期 $2\pi\hbar/\Delta E$ 随之变长，但只要 $\Delta E\neq0$，
隧穿就会发生，只是要等得更久（图 16.4）。

详见[第 16 章](16-double-well.md#misconceptions)。

## 透射率是概率，不是电子的份额 {#transmission-is-a-probability}

**误区**：透射 42 % 表示 42 % 的电子穿过了势垒。

**正解**：一次位置测量总在势垒的某一侧找到整个电子。42 % 是在右侧找到它的概率，也就是对许多个同样制备的电子重复实验时
在右侧找到的比例，正如第 10 章的重复测量。

详见[第 17 章](17-barrier-scattering.md#misconceptions)与[第 10 章](10-experiment.md#misconceptions)。

## 能量高于势垒也会反射 {#over-barrier-reflection}

**误区**：能量高于势垒，就一定全部通过。

**正解**：量子力学的波在势能突变处总有部分反射。载波能量是势垒高度两倍的波包，仍有约 11 % 被反射回来（图 17.3）。

详见[第 17 章](17-barrier-scattering.md#misconceptions)。

## 波包的透射率是平均值 {#packet-transmission-is-averaged}

**误区**：波包的透射率就是载波能量处的平面波透射率 $\mathcal T(\varepsilon_0)$。

**正解**：波包含有一段动量分布，透射率是 $\mathcal T$ 按这个分布的平均 $\bar{\mathcal T}$。宽 2 bohr 的势垒上两者相差约 7.5 %：
动量较大的成分更容易穿过（图 17.2）。

详见[第 17 章](17-barrier-scattering.md#misconceptions)。

## 分裂算符并不总比 Crank–Nicolson 准 {#split-operator-is-not-always-better}

**误区**：分裂算符总比 Crank–Nicolson 准。

**正解**：在谐振子上，分裂算符把高斯波包映成高斯波包，只改动一点振动频率，所以同样的步长下它的 $\langle x\rangle$ 偏差小得多；
这是二次势特有的。一般的势里，动能与势能不对易带来的分裂误差照样存在，哪种方法更准要看势、边界与步长。

详见[第 18 章](18-periodic-split-operator.md#misconceptions)。

## 周期边界不是无限大的空间 {#periodic-is-not-open}

**误区**：周期边界就相当于无限大的空间，波包可以一直走下去。

**正解**：周期网格描述的是一个环：波包从一端出去，就从另一端进来，与自己重叠（图 18.3）。要模拟开放空间，需要足够大的盒子，
或者 M3 才会引入的吸收边界。

详见[第 18 章](18-periodic-split-operator.md#misconceptions)。

这个附录只收录读图和学习中的误区。对具体资料（包括上面引用的科普视频）的逐条纠正，以及本项目自己写错过的内容，
```

(2) In `## 节点与平均动能 {#nodes-and-kinetic-energy}` replace

```markdown
[@griffiths2018qm, p. 125 (virial theorem) and ch. 4 (pp. 131--197)]。详见[第 2 章](02-hydrogen-levels.md#misconceptions)。
```

with

```markdown
[@griffiths2018qm, p. 125 (virial theorem) and ch. 4 (pp. 131--197)]。详见[第 2 章](02-hydrogen-levels.md#misconceptions)。
一维的情形见[第 13 章](13-harmonic-oscillator.md#misconceptions)：节点数排定的是总能量，平均动能随节点增加只在个别势里成立。
```

`docs/textbook/appendix-b-notation-units.md` — (1) replace

```markdown
## 表示法与场 {#representations}
```

with

```markdown
## 一维符号 {#one-dimension}

第二部分同样使用电子的原子单位 $\hbar=m_e=1$。一维波函数的单位是 $\mathrm{bohr}^{-1/2}$，所以 $\lvert\psi\rvert^2$ 是
单位长度内的概率（三维时是单位体积内的概率）。把长度放大 $L$ 倍、能量缩小 $L^2$ 倍，方程的形式不变，所以一维实验室的结论
可以换算到任何尺度。

| 符号 | 含义 | 单位 |
|---|---|---|
| $\psi(x)$ | 一维波函数 | $\mathrm{bohr}^{-1/2}$ |
| $\rho=\lvert\psi\rvert^2$ | 一维概率密度：单位长度内找到粒子的概率 | $\mathrm{bohr}^{-1}$ |
| $j$ | 一维概率流 $\operatorname{Im}(\psi^*\partial_x\psi)$：单位时间流过一点的概率 | $(\hbar/E_h)^{-1}$ |
| $\Delta x$、$N$ | 网格间距与内点数 | bohr、无量纲 |
| $E_k$ | 第 $k$ 个能级，$k$ 从 0 起按能量排序，等于节点数 | Ha |
| $V_0$ | 势阱深度或势垒高度 | Ha |
| $k_0$、$\varepsilon_0=k_0^2/2$ | 波包的载波波数与载波能量 | $\mathrm{bohr}^{-1}$、Ha |
| $\sigma_0$、$\sigma_k=1/(2\sigma_0)$ | 波包在位置与波数上的标准差 | bohr、$\mathrm{bohr}^{-1}$ |
| $\mathcal T(E)$、$\bar{\mathcal T}$ | 平面波透射率，以及它按波包动量分布的平均 | 无量纲 |
| $P_R$ | 右侧概率：势垒右侧，或两阱中线右侧 | 无量纲 |
| $\Phi(t)$ | 流过切割点的累积概率通量 | 无量纲 |
| $\Delta t$、$t_{\mathrm{end}}$ | 时间步长与一次运行的时长 | $\hbar/E_h$ |
| $E_{\mathrm{ref}}$ | Crank–Nicolson 推进前扣掉的能量零点，取初态的 $\langle H\rangle$ | Ha |

## 表示法与场 {#representations}
```

(2) replace

```markdown
本地实时版还接受 `z`（核电荷数），以及经过验证的范围内超出教材目录的其他取值，例如更大的 $n$。
```

with

```markdown
一维工作台的深链接以 `mode=lab1d` 开头，实验室按
`embed, mode, exp, <各参数按目录顺序>, level, frame, view, ov` 的顺序写出这些键：`exp` 是实验，随后是这个实验的
全部参数，顺序由实验目录规定，而且总是全部写出；定态写 `level`（从 0 起按能量排序，环上按目录规定的固定顺序），演化
实验暂停时写 `frame`（1 到 120，第 0 帧不写）；`view` 是视图；`ov` 是用逗号连接的叠加层，没有叠加层时不写。
实验室写回地址栏时把逗号编码成 `%2C`，两种写法等价。例如：

- `#mode=lab1d&exp=barrier&height=1&energy=0.5&width=1&frame=120&view=density&ov=mean`：高 1 Ha、宽 1 bohr 的势垒，
  载波能量 0.5 Ha 的波包在最后一帧的概率密度（图 17.1）。

本地实时版还接受 `z`（核电荷数），以及经过验证的范围内超出教材目录的其他取值，例如更大的 $n$；一维实验的参数
可以取实时格点上的任意值。
```

- [ ] **Step 4: Run and see it pass.**

Run: `uv run --locked --group docs pytest tests/test_textbook.py tests/test_mkdocs_system.py tests/test_docs_integrity.py tests/test_bibliography.py -q`
Expected: all passed (the quoted 1D example link is validated through `deep_link_problems` against the real catalogue).
Run: `uv run --locked --group docs mkdocs build --strict`
Expected: exit 0 (the new same-page link `#nodes-and-kinetic-energy` and the chapter links resolve).
Run: `wc -l docs/textbook/appendix-a-misconceptions.md docs/textbook/appendix-b-notation-units.md`
Expected: `289 docs/textbook/appendix-a-misconceptions.md` and `141 docs/textbook/appendix-b-notation-units.md`.

- [ ] **Step 5: Pre-commit gate, then commit.**

Run: `uv run --locked --group docs pytest --cov=quviz --cov-report=term-missing -q`
Expected: exit 0, only `passed`, `Required test coverage of 85% reached.`
Run: `uv run --locked ruff check tests/test_textbook.py && uv run --locked ruff format --check tests/test_textbook.py && uv run --locked --group docs python scripts/render_reference_index.py --check`
Expected: `All checks passed!`, `1 file already formatted`, exit 0.

```bash
git add tests/test_textbook.py docs/textbook/appendix-a-misconceptions.md docs/textbook/appendix-b-notation-units.md
git commit -m "docs(textbook): index the Part II misconceptions and document 1D symbols and deep links" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

---

### Task E4: One-dimensional figure cards (`quviz-figure.js`, `extra.css`)

Complexity: mechanical

**Files:**
- Modify: `docs/assets/javascripts/quviz-figure.js`, `docs/assets/stylesheets/extra.css`, `tests/test_quviz_figure_js.py`

**Interfaces:**
- Consumes: the figure markup (a `data-lab` starting `mode=lab1d&…`).
- Produces (contracts "E produces"): a `mode=lab1d` figure gets `data-kind="1d"`, the badge `交互图 · 一维` and the note `点击后才加载实验室；同一页面同时只运行一个交互图。` (no WebGL wording); `window.QuvizFigure.isOneD(deepLink)`; a 4:3 stage on desktop (≥ 45em) and the existing 4:5 on phones. Hydrogen figures are unchanged. Part F's Pages e2e can select 1D cards with `figure.quviz-figure[data-kind="1d"]`.

- [ ] **Step 1: Write the failing tests.** In `tests/test_quviz_figure_js.py`, inside the `HARNESS` string, insert before the line `console.log('quviz-figure.js: ok')`:

```javascript
// 5. A one-dimensional figure (mode=lab1d) is an SVG chart: its card says 一维 and never mentions WebGL.
{
  const ONE_D = 'mode=lab1d&exp=barrier&height=1&energy=0.5&width=1&frame=120&view=density&ov=mean'
  const { window, article } = page({
    href: 'https://example.test/repo/learn/textbook/17-barrier-scattering/',
    config: JSON.stringify({ base: '../..' }),
    lab: '../',
    figures: [[ONE_D, '图 17.1'], [EIGEN, '图 1.1']],
  })
  const [oneD, threeD] = article.querySelectorAll('figure.quviz-figure')
  // 0xff1b is the full-width semicolon of the note.
  const SEMICOLON = String.fromCharCode(0xff1b)
  assert.equal(oneD.getAttribute('data-kind'), '1d')
  assert.equal(oneD.querySelector('.quviz-figure__badge').textContent, '交互图 · 一维')
  assert.equal(oneD.querySelector('.quviz-figure__note').textContent, '点击后才加载实验室' + SEMICOLON + '同一页面同时只运行一个交互图。')
  assert.equal(oneD.querySelector('.quviz-figure__open').getAttribute('href'), `https://example.test/repo/#${ONE_D}`)
  oneD.querySelector('.quviz-figure__load').click()
  assert.equal(oneD.querySelector('iframe').getAttribute('src'), `https://example.test/repo/#embed=1&${ONE_D}`)
  assert.equal(threeD.getAttribute('data-kind'), null)
  assert.equal(threeD.querySelector('.quviz-figure__badge').textContent, '交互图 · WebGL')
  assert.ok(threeD.querySelector('.quviz-figure__note').textContent.includes('WebGL'))
  assert.equal(window.QuvizFigure.isOneD('exp=ring&mode=lab1d'), true)
  assert.equal(window.QuvizFigure.isOneD('mode=lab1dx&exp=ring'), false)
  assert.equal(window.QuvizFigure.isOneD(EIGEN), false)
}

```

and append this test at the end of the file:

```python


def test_one_d_figure_cards_use_a_4_3_stage_on_desktop_and_4_5_on_phones() -> None:
    css = (ROOT / "docs" / "assets" / "stylesheets" / "extra.css").read_text(encoding="utf-8")
    desktop = css.index("@media screen and (min-width: 45em) {")
    rule = css.index('.quviz-figure[data-kind="1d"] .quviz-figure__stage {', desktop)
    declaration = ["{", "aspect-ratio:", "4", "/"]
    assert css[rule : css.index("}", rule)].split()[-5:] == [*declaration, "3;"]
    phone = css.rindex("@media screen and (max-width: 44.9375em) {")
    assert desktop < rule < phone
    assert css[phone : css.index("}", phone)].split()[-6:] == [
        ".quviz-figure__stage",
        *declaration,
        "5;",
    ]
```

- [ ] **Step 2: Run and see them fail.**

Run: `export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && uv run --locked --group docs pytest tests/test_quviz_figure_js.py -q`
Expected: `2 failed`: the fake-DOM test with `AssertionError [ERR_ASSERTION]: Expected values to be strictly equal` (`null` vs `'1d'`), and the CSS test with `ValueError: substring not found`.

- [ ] **Step 3: Implement.** In `docs/assets/javascripts/quviz-figure.js`:

(a) replace

```javascript
  function enhanceFigure(figure, setting) {
    if (figure.hasAttribute(READY)) return
    figure.setAttribute(READY, '')
    var caption = textOf(figure).replace(/\s+/g, ' ').trim().slice(0, 80)
    var urls = labUrls(setting, SITE_ROOT, figure.getAttribute('data-lab'))
```

with

```javascript
  // 一维实验室（mode=lab1d）画的是 SVG 图表，不需要 WebGL；卡片的标记与说明按图的种类区分。
  function isOneD(deepLink) {
    return /(^|&)mode=lab1d(&|$)/.test(String(deepLink == null ? '' : deepLink))
  }

  function enhanceFigure(figure, setting) {
    if (figure.hasAttribute(READY)) return
    figure.setAttribute(READY, '')
    var caption = textOf(figure).replace(/\s+/g, ' ').trim().slice(0, 80)
    var oneD = isOneD(figure.getAttribute('data-lab'))
    if (oneD) figure.setAttribute('data-kind', '1d')
    var urls = labUrls(setting, SITE_ROOT, figure.getAttribute('data-lab'))
```

(b) replace `      note.textContent = '点击后才加载实验室（需要 WebGL）；同一页面同时只运行一个交互图。'` with

```javascript
      note.textContent = oneD
        ? '点击后才加载实验室；同一页面同时只运行一个交互图。'
        : '点击后才加载实验室（需要 WebGL）；同一页面同时只运行一个交互图。'
```

(c) replace `    placeholder.appendChild(element('span', 'quviz-figure__badge', '交互图 · WebGL'))` with `    placeholder.appendChild(element('span', 'quviz-figure__badge', oneD ? '交互图 · 一维' : '交互图 · WebGL'))`;

(d) replace `  window.QuvizFigure = { siteRootFrom: siteRootFrom, labRoot: labRoot, labUrls: labUrls, enhance: enhance }` with `  window.QuvizFigure = { siteRootFrom: siteRootFrom, labRoot: labRoot, labUrls: labUrls, isOneD: isOneD, enhance: enhance }`.

In `docs/assets/stylesheets/extra.css`, directly before the last block

```css
@media screen and (max-width: 44.9375em) {
  .quviz-figure__stage {
    aspect-ratio: 4 / 5;
  }
}
```

insert

```css
/* 一维交互图画的是 SVG 图表，桌面上用 4:3 的舞台；手机上与三维图一样用下面的 4:5。 */
@media screen and (min-width: 45em) {
  .quviz-figure[data-kind="1d"] .quviz-figure__stage {
    aspect-ratio: 4 / 3;
  }
}

```

- [ ] **Step 4: Run and see them pass.**

Run: `export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && uv run --locked --group docs pytest tests/test_quviz_figure_js.py tests/test_mkdocs_system.py -q`
Expected: all passed.
Run: `uv run --locked ruff format tests/test_quviz_figure_js.py && uv run --locked ruff check tests/test_quviz_figure_js.py`
Expected: `1 file left unchanged` and `All checks passed!`.
Run: `uv run --locked --group docs mkdocs build --strict && grep -c 'data-kind' site/assets/javascripts/quviz-figure.js`
Expected: exit 0, then `1`.

- [ ] **Step 5: Pre-commit gate, then commit.**

Run: `export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && uv run --locked --group docs pytest --cov=quviz --cov-report=term-missing -q`
Expected: exit 0, only `passed`, `Required test coverage of 85% reached.`

```bash
git add docs/assets/javascripts/quviz-figure.js docs/assets/stylesheets/extra.css tests/test_quviz_figure_js.py
git commit -m "feat(textbook): label 1D figure cards and give them a 4:3 desktop stage" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

---

### Task E5: Citations — Griffiths chapter 2 locator and Goldberg, Schey & Schwartz 1967

Complexity: integration

**Files:**
- Modify: `references.bib` (the `griffiths2018qm` note; a new `goldberg1967` entry after `feit1982-spectral`), `docs/references/index.md` (regenerated only), `docs/textbook/17-barrier-scattering.md` (one sentence at the end of `## 延伸阅读 {#further-reading}`)

**Interfaces:**
- Consumes: the published chapters (E2), which already cite `[@griffiths2018qm, ch. 2 (pp. 25--90)]`.
- Produces: a bibliography note that records the verified chapter-2 locator; the key `goldberg1967`, cited once, in chapter 17 only.

Planning checked both records against Crossref on 2026-09-26: `10.1017/9781316995433.003` is the book chapter 「Time-Independent Schrödinger Equation」, pages 25–90, in *Introduction to Quantum Mechanics*; `10.1119/1.1973991` is Goldberg, Schey and Schwartz, 「Computer-Generated Motion Pictures of One-Dimensional Quantum-Mechanical Transmission and Reflection Phenomena」, *American Journal of Physics* 35 (3), 177–186, 1967. The source policy requires re-verifying before writing.

- [ ] **Step 1: Re-verify both records against Crossref.** Use the WebFetch tool:
  - URL `https://api.crossref.org/works/10.1017/9781316995433.003`, prompt 「Return verbatim the title, page, type, container-title and DOI fields」. Expected: title `Time-Independent Schrödinger Equation`, page `25-90`, type `book-chapter`, container-title `Introduction to Quantum Mechanics`.
  - URL `https://api.crossref.org/works/10.1119/1.1973991`, prompt 「Return verbatim the title, every author (given and family), container-title, volume, issue, page and year」. Expected: the title above; Abraham Goldberg, Harry M. Schey, Judah L. Schwartz; American Journal of Physics; 35; 3; 177-186; 1967.
  If either record differs, stop: correct nothing from memory, and report the difference.

- [ ] **Step 2: Record the chapter-2 locator.** In `references.bib`, in the `note` of `griffiths2018qm`, replace

```text
ch. 1 The Wave Function, pp. 3--24, 10.1017/9781316995433.002; ch. 4
```

with

```text
ch. 1 The Wave Function, pp. 3--24, 10.1017/9781316995433.002; ch. 2 Time-Independent Schrödinger Equation, pp. 25--90, 10.1017/9781316995433.003; ch. 4
```

- [ ] **Step 3: Add the entry and see the orphan gate fail.** In `references.bib`, directly after the closing `}` of `@article{feit1982-spectral, … }` and its blank line, insert:

```bibtex
@article{goldberg1967,
  author = {Goldberg, Abraham and Schey, Harry M. and Schwartz, Judah L.},
  title = {Computer-Generated Motion Pictures of One-Dimensional Quantum-Mechanical Transmission and Reflection Phenomena},
  journal = {American Journal of Physics},
  volume = {35},
  number = {3},
  pages = {177--186},
  year = {1967},
  doi = {10.1119/1.1973991},
  keywords = {physics,numerics,teaching}
}

```

Run: `uv run --locked --group docs python scripts/render_reference_index.py --check; echo "exit=$?"`
Expected:

```text
orphan bibliography entries (cited nowhere, tag `keywords = {tooling}` if that is intended): ['goldberg1967']
exit=1
```

- [ ] **Step 4: Cite it once.** In `docs/textbook/17-barrier-scattering.md`, append this paragraph as the last line of the page (after the existing further-reading sentence, one blank line before it):

```markdown
经典的一维波包散射计算机动画最早见 Goldberg、Schey 与 Schwartz 的工作 [@goldberg1967]。
```

- [ ] **Step 5: Regenerate the index and run the citation gates.**

Run: `uv run --locked --group docs python scripts/render_reference_index.py && uv run --locked --group docs python scripts/render_reference_index.py --check; echo "exit=$?"`
Expected: `exit=0`; `git diff --stat docs/references/index.md` shows `1 file changed, 16 insertions(+), 1 deletion(-)` (the Goldberg block and the one changed Griffiths note row).
Run: `uv run --locked --group docs pytest tests/test_bibliography.py tests/test_citation_gates.py tests/test_textbook.py -q`
Expected: all passed.
Run: `uv run --locked --group docs mkdocs build --strict`
Expected: exit 0.

- [ ] **Step 6: Pre-commit gate, then commit.**

Run: `uv run --locked --group docs pytest --cov=quviz --cov-report=term-missing -q`
Expected: exit 0, only `passed`, `Required test coverage of 85% reached.`

```bash
git add references.bib docs/references/index.md docs/textbook/17-barrier-scattering.md
git commit -m "docs(references): verify the Griffiths chapter-2 locator and cite Goldberg, Schey and Schwartz 1967" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

---

### Task E6: Independent adversarial physics review of Part II and the edited Part I pages (special task)

Complexity: judgment

> **Special task.** The executor (controller) dispatches **one fresh, independent reviewer per page**, in parallel, with the Step 2 prompt; reviewers never wrote or edited the page, see only the prompt, and work read-only. The implementer of this task **only** runs the kit, adjudicates, pins, fixes, re-verifies and records. If the session cannot start independent reviewers, stop and ask the user; the authoring session never reviews its own pages. This mirrors Task C15 of `design/plans/2026-09-25-part-c-textbook.md`, adapted to the 1D lab.

**Files:**
- Modify, only for findings being fixed: the reviewed pages under `docs/textbook/`; `tests/test_textbook.py` (`PHYSICS_REVIEW_PINS`; for number fixes, `PART_II_FIGURE_NUMBERS` / `PART_II_PROSE_NUMBERS`; the one-line change of Step 4).
- If nothing is fixed, no file changes and there is no commit; the record still goes into the hand-off.

**Interfaces:**
- Consumes: the twelve pages `12-grid-infinite-well.md`, `13-harmonic-oscillator.md`, `14-finite-well.md`, `15-wave-packets.md`, `16-double-well.md`, `17-barrier-scattering.md`, `18-periodic-split-operator.md`, `index.md`, `00-how-to-use.md`, `09-superposition-time.md`, `appendix-a-misconceptions.md`, `appendix-b-notation-units.md`; the kit (E0.1); `figure_numbers_report`, `deep_link_problems`, the registries (E1, E2).
- Produces: one review record row per page (reviewer, verdict, every finding with disposition and evidence, fix commit); for every fixed wording finding a `ReviewPin`; for every fixed number a registry entry recomputed from the builders. Task E7 checks the record.

- [ ] **Step 1: Re-run the kit.** The reviewers receive it, so first prove it still reproduces on this tree.

Run: `uv run --locked --no-sync python -B design/review-kit/m2/run_kit.py | cmp - design/review-kit/m2/expected.txt && echo KIT-EXACT`
Expected: `KIT-EXACT`. Any difference stops the review until explained.

Run: `uv run --locked --group docs pytest tests/test_textbook.py -q`
Expected: all passed (every caption and prose number currently matches the builders).

- [ ] **Step 2: Dispatch one reviewer per page** with the prompt below, filling `{PAGE}`, `{SPEC}` and `{SOURCES}` from this table:

| `{PAGE}` | `{SPEC}` (in `design/plans/2026-09-26-part-e-textbook.md`) | `{SOURCES}` |
|---|---|---|
| `12-grid-infinite-well.md` | Task E0.3, Step 1 | spec §4.5 row 12, §6 `infinite-well`; kit K11 |
| `13-harmonic-oscillator.md` | Task E0.4, Step 1 | spec §4.5 row 13, D22, §6 `harmonic-oscillator`; kit K12 |
| `14-finite-well.md` | Task E0.5, Step 1 | spec §4.5 row 14, D4, §4.1 potentials, §6 `finite-well`; kit K13 |
| `15-wave-packets.md` | Task E0.6, Step 1 | spec §4.5 row 15, D8–D10, §6 `well-superposition`, `free-packet`, `coherent-state`; kit K14 |
| `16-double-well.md` | Task E0.7, Step 1 | spec §4.5 row 16, D8, §6 `double-well`, `double-well-tunnelling`; kit K15 and the single-well line of K13 |
| `17-barrier-scattering.md` | Task E0.8, Step 1, and Task E5 Step 4 | spec §4.5 row 17, §4.1 flux identity, §6 `barrier`; kit K16 |
| `18-periodic-split-operator.md` | Task E0.9, Step 1 | spec §4.5 row 18, D7, §6 `ring`, `ring-packet`, `coherent-state`; kit K17 and K14 |
| `index.md` | Task E2 Step 3 and Task E3.1 Step 3 | spec §1 解读, §4.5 同时修改 |
| `00-how-to-use.md` | Task E3.1 Step 3 | spec §4.4 (shell, time capsule, embed), §4.5 同时修改, contracts "E produces" |
| `09-superposition-time.md` | Task E3.1 Step 3 | spec §4.5 同时修改; chapters 15 and 18 |
| `appendix-a-misconceptions.md` | Task E3.2 Step 3 | the `#misconceptions` sections of chapters 12–18 |
| `appendix-b-notation-units.md` | Task E3.2 Step 3 | spec D3, §4.5 附录 B, contracts "D produces → deep-link grammar" |

The prompt (send it verbatim apart from the three fields):

~~~text
You are an adversarial physics reviewer for Part II ("一维数值实验室") of a Chinese undergraduate
quantum-mechanics textbook in the repository C:\Users\SchrodingerFeiFei\Documents\GitHub\QuViz (Part I is
about the hydrogen atom). Your job is to find errors, not to approve. You did not write this page. Do not
edit, create or delete any file. Run only read-only commands, Python as `uv run --locked --no-sync python -B ...`.

Page under review: docs/textbook/{PAGE}
What the page was required to say: design/plans/2026-09-26-part-e-textbook.md, {SPEC}
Sources it may draw on: design/specs/2026-09-26-m2-1d-lab-design.md ({SOURCES}), the contracts
design/plans/2026-09-26-contracts.md, and the independent review kit design/review-kit/m2/.

Conventions of the lab (verify the page states them correctly wherever it relies on them):
- Units: electron atomic units, hbar = m_e = 1; x in bohr, E and V in hartree, t in hbar/E_h (24.19 as);
  1D psi in bohr^-1/2, |psi|^2 in bohr^-1, current j = Im(psi* d psi/dx) in (hbar/E_h)^-1.
- Grids: Dirichlet boxes [a, b] with nodes a + j dx, psi = 0 on both boundary nodes; walls are either
  physical (infinite well) or computational (a numerical box); periodic grids are half-open rings.
- A piecewise-constant potential puts every jump on a node and gives each node the exact mean of V over its
  cell (a jump node gets the mean of the two sides); smooth potentials are sampled at the nodes. One-sided
  point sampling (a jump node takes the side of smaller |V|) is shown only as a comparison.
- Eigenvectors: the first grid value with |psi| > 1e-9 max|psi| is positive (so harmonic-oscillator states
  are (-1)^n times the usual Hermite functions). For Dirichlet experiments `level` = energy order from 0 =
  node count; the ring uses the fixed order m = 0, +1, -1, +2, -2, +3, -3 (complex) or 1, cos x, sin x, ...
- Refinement: E(dx), E(dx/2), E(dx/4); Richardson E_R = E(dx/2) + (E(dx/2) - E(dx))/3; grid estimate
  E(dx) - E_R; observed order p = log2((E(dx) - E(dx/2))/(E(dx/2) - E(dx/4))).
- Additive error budget: box estimate E_R(X) - E_R(2X) (same centre), so grid + box = E(dx, X) - E_R(2X),
  which approximates the actual error; the difference is the Richardson residual. A bound level is flagged
  「盒」 when |box| > max(1e-6 Ha, 0.1 |grid|).
- Box states: a level is a 盒态 iff E > min(the two asymptotic potentials); the oscillator and the infinite
  well never have box states.
- Region probabilities use cell-overlap weights w_i = |[x_i - dx/2, x_i + dx/2] ∩ region| / dx (a cut on a
  node counts half); the flux through a node cut is sum dt (J_{c-1/2} + J_{c+1/2})/2, so P_R(t) - P_R(0) =
  Phi(t) exactly.
- Crank-Nicolson steps H - E_ref with E_ref = <H> of the initial state and restores exp(-i E_ref t)
  analytically on output frames; split operator is Strang V/2-T-V/2 with an exact FFT kinetic step and
  energy measured with the spectral kinetic operator.
- Evolution runs have 121 frames at t_f = f t_end / 120; each diagnostic frame value is the maximum over all
  steps of the interval ((f-1)s, fs] (frame 0 = the initial state). Continuity residual: discrete continuity
  on the unshifted iterates divided by one scale S fixed for the run, S = max(max|drho/dt|, max rho / t_end).
- Edge band: 5 % of the box length next to each computational wall (at least 3 nodes); none for physical
  walls or periodic grids; the first frame above 1e-6 is the 「触墙」 frame.
- Warnings: norm/energy/continuity 1e-10 (CN); split energy oscillation relative 1e-3; resolution: at least
  5 points per half wavelength (levels), k_max dx <= 0.5 (CN, k_max = |k0| + 3 sigma_k), k_max < pi/dx
  (split); CN step 3 dH dt / 2 <= 0.15; deliberate demonstrations are named on the stage's warning strip.

Treat every statement as wrong until you have verified it yourself. Check:
1. Every formula: signs, factors of 2 and pi, units, normalisation, the conventions above.
2. Every number, with honest rounding. For each figure print what the lab computes:
   uv run --locked --no-sync python -B -c "import sys; sys.path.insert(0, 'tests'); from test_textbook import figure_numbers_report as r; print(r('<N.k>'))"
   For body-text numbers pinned to the lab:
   uv run --locked --no-sync python -B -c "import sys; sys.path.insert(0, 'tests'); import test_textbook as t; [print(p, l, t.figure_number_values(e, t.one_d_payload(k), t.link_state(k), l)) for (p, l), (k, e) in t.PART_II_PROSE_NUMBERS.items()]"
   For analytic numbers use the kit: uv run --locked --no-sync python -B design/review-kit/m2/run_kit.py K11 (… K17),
   or derive them yourself.
3. Every exercise answer (`??? question` blocks): re-derive it.
4. Every misconception block (`!!! warning`): the correct statement must be correct and must not overreach.
5. Every figure caption against its `data-lab`: the experiment, parameters, level or frame, view and
   overlays must show what the caption says. Run for each data-lab value
   uv run --locked --no-sync python -B -c "import sys; sys.path.insert(0, 'tests'); from test_textbook import deep_link_problems; print(deep_link_problems('<data-lab value>'))"
   and it must print [].
6. Every citation: the locator must support the sentence (Griffiths ch. 2 is cited at chapter level only;
   crank1947 supports only the heat-conduction origin of the scheme; feit1982-spectral the split/spectral
   method; goldberg1967 only the sentence about the classic 1D scattering animations).
7. Every claim about the lab and the static catalogue: it must match the contracts (views, overlays, static
   combinations, 121 frames, warnings) and never promise a combination the catalogue lacks.

Report format. Either the line NO FINDINGS followed by every formula, number, caption and exercise you checked
and how, or one block per finding:
  id: {PAGE}-<k>
  severity: P1 = wrong physics: a formula, number, sign or unit, or a false claim
            P2 = true but misleading, or missing a necessary condition; or a caption that does not match its figure
            P3 = imprecise wording that a learner could misread
  where: docs/textbook/{PAGE}:<line>
  quote: <exact text copied from the page>
  problem: <one sentence>
  correct: <replacement text in Chinese, ready to paste; empty if the fix is a deletion>
  evidence: <the command and its output, a derivation, or file:line of a source>
~~~

- [ ] **Step 3: Adjudicate every finding** (CLAUDE.md 接收评审). Re-run each finding's evidence yourself.
  - **Confirmed** only when the evidence reproduces and the physics holds; otherwise **refuted**, with the counter-evidence (a command and output, a derivation, or a `file:line`).
  - Every confirmed P1 and P2 is fixed; a confirmed P3 is fixed only when its replacement text is itself verified; otherwise the record says why the text stays.
  - A finding that a *number the lab prints* is wrong is a builder question: reproduce it with the kit; if the kit agrees with the reviewer and disagrees with the builder, record it and raise it with the controller for Part B instead of editing the number.
  - Record every finding:

    | Page | Reviewer | Verdict / finding id | Severity | Disposition | Evidence | Fix commit |
    |---|---|---|---|---|---|---|

  - If nothing is to be fixed on any page, go to Step 9.

- [ ] **Step 4: Pin the findings to be fixed (failing test).**
  - Make pins on `index.md` possible (it is not a `CHAPTERS` page): in `test_physics_review_corrections_stay_fixed` replace `        assert pin.page in CHAPTERS, pin.page` with `        assert pin.page in (*CHAPTERS, "index.md"), pin.page`.
  - Append one `ReviewPin(page, wrong, right)` per wording fix at the end of `PHYSICS_REVIEW_PINS`, after the M2 pins of Task E3.1, under the comment `    # M2 physics review (Task E6).`: `wrong` is the shortest fragment of the finding's quote that still contains the error and occurs exactly once on the unfixed page; `right` is the shortest fragment of the correction that carries the fix (`""` for a deletion). Full-width punctuation inside a pin string needs `# noqa: RUF001` on that line.
  - A number fix changes the caption or body literal and its `PART_II_FIGURE_NUMBERS` / `PART_II_PROSE_NUMBERS` key together; its kind stays the same unless the finding is about the kind.

Run: `uv run --locked --group docs pytest tests/test_textbook.py -q -k "physics_review or part_ii"`
Expected: FAIL, with one `the reviewed error is back: …` line per pin and one `the correction is missing: …` line per non-empty `right`, and (for number fixes) one `is printed but not registered` or `not printed any more` line per changed literal. This is the required red run.

- [ ] **Step 5: Fix the pages.** Apply each finding's `correct` text. Keep H1s, `##` ids, figure deep links and citation strings unless the finding is about one of them. A caption fix keeps its `**图 N.k**` prefix and the caption digit rule; a deep-link fix must pass `deep_link_problems` and changes the page's `CHAPTERS` entry in the same edit; a citation fix may use only the strings of the Global Constraints. A fix touches only the page and `tests/test_textbook.py`; anything else (nav, another page, the kit, a builder) goes to the controller.

- [ ] **Step 6: Run and see it pass.**

Run: `uv run --locked --group docs pytest tests/test_textbook.py tests/test_mkdocs_system.py tests/test_docs_integrity.py tests/test_bibliography.py -q`
Expected: all passed.
Run: `uv run --locked --group docs mkdocs build --strict && uv run --locked --group docs python scripts/render_reference_index.py --check`
Expected: both exit 0.
For every number a fix introduced or changed, paste the output of `figure_numbers_report` (or the kit section) into the record.

- [ ] **Step 7: Re-verify with the reviewer.** Send each corrected page back to the reviewer who found its problems (or, if gone, to a new independent reviewer with the Step 2 prompt), appending:

~~~text
Your earlier findings on this page, the disposition of each, and the applied corrections follow (the page's rows
of the review record, then the output of `git diff -- docs/textbook/{PAGE}`). For each confirmed finding, confirm
that the correction resolves it. For each refuted finding, say whether the counter-evidence convinces you. Review
every changed line with the same rigour as before and report any new finding in the same format.
~~~

Expected: every fixed finding reported resolved and no new P1 or P2. A new finding goes through Steps 3–6 again; loop until no P1 or P2 is open. P3-only notes after a re-verification are recorded as deferred minors and do not start another loop.

- [ ] **Step 8: Pre-commit gate, then commit** (only if Steps 4–7 changed files).

Run: `uv run --locked --group docs pytest --cov=quviz --cov-report=term-missing -q`
Expected: exit 0, only `passed`, `Required test coverage of 85% reached.`
Run: `uv run --locked ruff check tests/test_textbook.py && uv run --locked ruff format --check tests/test_textbook.py`
Expected: `All checks passed!` and `1 file already formatted`.
Run: `git status --short -- docs tests mkdocs.yml references.bib`
Expected: ` M tests/test_textbook.py` and one ` M docs/textbook/<page>.md` line per corrected page, nothing else.

```bash
git add tests/test_textbook.py docs/textbook
git commit -m "fix(textbook): correct the findings of the independent Part II physics review" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

Fill the commit hash into the "Fix commit" column of every fixed row.

- [ ] **Step 9: Hand off the review record** — twelve rows, one per page, each with the reviewer, the verdict (`NO FINDINGS` or the finding ids), every disposition with its evidence, fix commits, the Step 1 kit result and any item raised for Part B. Keep it with the task report (`.superpowers/sdd/…` is git-ignored; also paste the table into the hand-off message so it survives).

---

### Task E7: Final verification of Part E

Complexity: integration

**Files:**
- None, unless a gate fails; a fix then stays inside the scope of the task that owns the file and gets its own commit.

**Interfaces:**
- Consumes: every commit of Tasks E0.1–E6 on `feat/m2-part-e`.
- Produces: the Part E hand-off for the merge into `feat/m2-1d-lab` and for Part F.

- [ ] **Step 1: Scope.**

Run: `git diff --stat feat/m2-1d-lab...HEAD -- src web scripts .github README.md CONTRIBUTING.md; echo "---"; git diff --name-only feat/m2-1d-lab...HEAD`
Expected: nothing before `---`; after it only `design/review-kit/m2/*`, `docs/assets/javascripts/quviz-figure.js`, `docs/assets/stylesheets/extra.css`, `docs/index.md`, `docs/references/index.md`, `docs/references/source-map.md`, `docs/textbook/*.md`, `mkdocs.yml`, `references.bib`, `tests/test_quviz_figure_js.py`, `tests/test_textbook.py`. (`design/drafts/` was created and removed on this branch, so it does not appear.)

- [ ] **Step 2: Kit and markers.**

Run: `uv run --locked --no-sync python -B design/review-kit/m2/run_kit.py | cmp - design/review-kit/m2/expected.txt && echo KIT-EXACT; grep -rn "【待复核】" docs; test -e design/drafts; echo "drafts=$?"`
Expected: `KIT-EXACT`, no grep output, `drafts=1`.

- [ ] **Step 3: Registry size.**

Run: `uv run --locked --no-sync python -B -c "import sys; sys.path.insert(0, 'tests'); import test_textbook as t; print(len(t.part_ii_figures()), len(t.PART_II_FIGURE_NUMBERS), len(t.PART_II_PROSE_NUMBERS), len([n for n in t.CHAPTERS if n[:2].isdigit() and int(n[:2]) >= 12]))"`
Expected: `30 132 22 7` (if Task E6 changed a caption, the middle numbers follow its record exactly).

- [ ] **Step 4: Python and docs gates** (contracts "Shared commands").

Run each and expect exit 0:
- `uv run --locked ruff check .` → `All checks passed!`
- `uv run --locked ruff format --check .` → `… files already formatted`
- `uv run --locked mypy` → `Success: no issues found …`
- `export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && uv run --locked --group docs pytest --cov=quviz --cov-report=term-missing -q` → only `passed`, `Required test coverage of 85% reached.`
- `uv run --locked --group docs mkdocs build --strict`
- `uv run --locked --group docs python scripts/render_reference_index.py --check`
- `uv run --locked --group docs python scripts/render_openapi_reference.py --check`

- [ ] **Step 5: The project's single local runner.**

Run: `export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && pwsh -NoProfile -File scripts/check.ps1`
Expected: exit 0 with every step reported passing. Part E changes nothing under `web/`, so the npm steps it runs must be unchanged from the merged base.

- [ ] **Step 6: Review record.** Confirm the Task E6 record has twelve rows (the seven Part II chapters, `index.md`, `00-how-to-use.md`, `09-superposition-time.md`, `appendix-a-misconceptions.md`, `appendix-b-notation-units.md`), each naming an independent reviewer, with no open P1 or P2, every fixed finding carrying a pin or a registry change and a commit hash, and the Step 1 kit result `KIT-EXACT`.

- [ ] **Step 7: Hand-off note** (no commit). Report what was run with results and timings, and list for Part F:
  - the Pages e2e textbook page count is now 22 (`site.spec.ts`), and `GuideDialog`'s `TEXTBOOK_CHAPTERS` gains the seven Part II paths;
  - 1D figure cards are `figure.quviz-figure[data-kind="1d"]`; the literals each embed stage must show are the `PART_II_FIGURE_NUMBERS` entries whose kind is in `DRAWN_KINDS[view]` or is `headline` (compare numerically, not as strings — see "Contract questions" CQ-4);
  - the urlState key-order mirror compares `LAB1D_FIXED_KEYS` with `(*LAB1D_LEADING_KEYS, *LAB1D_TRAILING_KEYS)` in `tests/test_textbook.py`;
  - `docs/index.md` lines 9–10, 43 and 59 are already updated (CQ-6); README's capability sentence is still Part F's;
  - any item Task E2 Step 6 or Task E6 raised for Part B.

---

## Contract questions

Part E plans against the contract as written. None of these blocks a task; each names what Part E does today and the amendment it proposes.

- **CQ-1 — metric ids are not in the contract.** Several captions quote metrics: a level's forbidden probability and 1/κ (figures 13.2, 14.1, 14.2), the ring's discrete current and its continuum reference (18.1), the barrier's 𝒯̄ and 𝒯(ε₀) (17.2), the double well's predicted period (16.3). Part E finds them **by value** among `levels[k].metrics`, the payload `metrics` and the view's resolved headline numbers (`level_metric`, `run_metric`, `headline` kinds), never by id. *Proposed amendment (B produces → Payload JSON):* every stationary level of `harmonic-oscillator`, `finite-well` and `double-well` carries a forbidden-probability metric; `finite-well` bound levels a 1/κ metric; `ring` levels a current metric with `reference = m/(2π)` and an energy metric with `reference = m²/2`; `barrier` payload `metrics` carry 𝒯̄ (`reference_kind` 动量平均透射率) and 𝒯(ε₀) (解析解); `double-well-tunnelling` payload `metrics` carry the predicted period 2π/ΔE. (Part B's plan, read at the end of planning, already names these metrics — for example `forbidden_probability`, `decay_length`, `current`, `transmission_mean`, `transmission_plane_wave`, `tunnelling_period` — so the amendment is to copy B's ids into the contract; the chapter 18 split-operator ⟨x⟩ deviation 0.015 is a body literal pinned by `series_deviation` on `mean_x`, because B's `coherent-state` diagnostics headlines are norm and energy only.) If B chooses otherwise, Task E2 Step 6 rule 3 applies.
- **CQ-2 — reference series and definitions the contract leaves open.** Part E reads `series["mean_x"].reference_values` for `free-packet` (x₀ + k₀t), `coherent-state` (x₀ cos ωt) and `well-superposition` (the exact eigen-expansion); `series["p_right"].reference_values` for `double-well-tunnelling` (stated in the contract); `series["sigma_x"]`; `series["norm_error"].threshold = 1e-10`; and `series["mean_x"]` on a periodic grid as the circular centroid (spec §6 「圆周质心 38.000」). *Proposed amendment:* state these four facts in "B produces → Series ids". Energies may be rounded to 6 decimals without breaking any caption (all energy literals have ≤ 6 decimals).
- **CQ-3 — builder signatures and the shared payload cache.** The contract names `build_stationary`/`build_evolution` but not their Python signatures, so Part E recomputes through the routes (`TestClient`), which the contract does define. *Proposed amendment:* record the signatures, and give the routes (or builders) the session-level cache that spec §7 asks for, so the ~25 payloads Part E requests reuse Part B's; Task E2 Step 5 records the durations.
- **CQ-4 — embed readability in Part F's Pages e2e.** Stage numbers pass through `formatFinite`, captions use book typography (U+2212 minus, `15.73 %`, `1e-11`), so a string match between caption and stage fails even when the numbers agree. *Proposal for Part F:* for one figure per chapter (suggested 12.2, 13.5, 14.1, 15.4 — the `free-packet k=4 dx=0.2` warning strip of spec §7 — 16.2, 17.2, 18.5), parse the numbers in the embed stage's text and compare each registered literal whose kind is in `DRAWN_KINDS[view]` or is `headline` with the caption's rounding.
- **CQ-5 — spec §6 errata found while recomputing.** The ring row says the discrete current differs from m/2π by −0.08 % for m = 1; the kit gives −0.16 % (−0.08 % is the energy's relative error; −0.64 % and −1.44 % for m = 2, 3 are right). The double-well-tunnelling row says maximum 0.9931 and P_R(40) = 0.1675; the kit gives 0.99316 and 0.16757 (0.9932 and 0.1676). The free-packet ⟨x⟩(12) values are the unshifted ones, as the spec itself says; the shifted ones are 13.3359, 13.8328 and 13.9581. Part E's chapters use the recomputed values. *Proposed amendment:* correct the spec rows.
- **CQ-6 — ownership of `docs/index.md` capability text.** Spec §4.5 and the Part E assignment put `docs/index.md` lines 9, 43 and 59 in Part E (Task E3.1); spec §4.6 also lists 「README 与 `docs/index.md` 的能力表述」 under the ledger work of Part F. *Proposed amendment:* Part F leaves those three passages alone and owns README's capability sentence (line 19).
- **CQ-7 — the urlState mirror.** The contract gives `LAB1D_FIXED_KEYS = ['embed','mode','exp','level','frame','view','ov']` to Part D and the mirror test to Part F. Part E's validator defines `LAB1D_LEADING_KEYS` and `LAB1D_TRAILING_KEYS` in `tests/test_textbook.py`; the mirror compares `LAB1D_FIXED_KEYS` with their concatenation.

## Self-review

1. **Spec coverage (§4.5, §7 教材, §1 criterion 4).** Chapters 12–18 with the table's titles, questions and physics/numerics columns → E0.3–E0.9, published by E2; 3–5 figures per chapter with the §4.5 figure catalogue (12: 3; 13: 5; 14: 4; 15: 5; 16: 4; 17: 4; 18: 5) → E0.x; the required misconceptions (ch 16 shuttling, ch 17 「42 %」, ch 18 split operator with the ω_eff exercise, ch 13 Sturm/⟨T⟩) → E0.4, E0.7–E0.9; links to Part I anchors → each chapter's spec; Part I edits (index, ch 0 lines 30/34–35/42–45/62/66–69/71, exercise 0.3, static inventory, ch 9 lines 37/167/194–197, appendix A entries, appendix B symbols/grammar/literal/count, `docs/index.md` 9/43/59, source-map 23) → E3.1, E3.2; `quviz-figure.js` wording and 4:3 → E4; citations → E5; `PART_II_FIGURE_NUMBERS`, prose pins, 1D validator importing the catalogue, appendix-B count, table-pipe rule (existing recursive gate, run in every docs step) → E1–E3.2; independent review with the conventions, the kit K11+ and a caption-number command → E0.1, E6; nav and page count 22 → E2 (the Pages e2e count, `GuideDialog` and the urlState mirror are Part F).
2. **Placeholder scan.** Every code step shows the full code; the only author-supplied content is the chapter prose between the fixed elements, which the chapter specs bound (sections, figures, captions, misconception and exercise titles and answers, allowed numbers, citations).
3. **Type and name consistency.** `FigureNumber(kind, arg)`, the kinds of `figure_number_values`, `CONTEXT_KINDS`, `DRAWN_KINDS` and `BOUND_KINDS`, and the 132 + 22 registry entries were run together in the planning prototype: `test_textbook.py` 24 passed with the E1 code; the E2 `CHAPTERS` block, nav, index tables and the E3 edits and pins passed the textbook, mkdocs-system and docs-integrity tests and a strict MkDocs build on skeleton pages carrying the exact captions; and the three registry tests passed end to end when `_one_d_response` was replaced by contract-shaped payloads computed with the review kit (all 30 figures, then 133 caption literals and 21 prose literals, including the drawn-kind, headline, run-metric, level-metric and bound checks). The last planning edit moved one literal, 0.015, from the figure 18.5 caption (a `headline` that Part B's `coherent-state` diagnostics headlines do not carry) into the chapter 18 body as a `series_deviation` prose pin; that one entry was rechecked alone (kit split-operator max |⟨x⟩ − 3 cos t| = 0.01515 against 0.015 ± 0.0005; the revised caption extracts exactly `1 2.5e-3`), not by rerunning the whole simulation.
4. **Review Focus.** Each line has its test in the owning task: 1 → E1 registry test + E2 Step 6; 2 → E1 validator test (including `%2C`, `frame=0`, `2.0`, missing parameter, `level` on evolution); 3 → `test_part_ii_prose_numbers_match_the_lab` (E1/E2) + E6 check 2; 4 → the six E3.1 pins (red before green) + existing pins; 5 → E0.1 Step 5 and E6 Step 1.

**What planning could not run:** the real `quviz.lab1d` catalogue and builders (Parts A/B were not written yet); a contract-shaped stand-in catalogue exercised the validator, and synthetic contract-shaped payloads exercised the resolvers. Whether B's payloads carry the metrics of CQ-1, how B rounds, and how long the payload builds take are checked first in Task E2. The chapter prose itself is written by the implementers and checked by the drafts checker, the textbook gates and the independent review.
