# Part A: 1D Numerical Core (grids, potentials, eigen, propagation, closed forms) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Give QuViz a gated one-dimensional numerical core: grid quadrature and spacing contracts,
potentials with an explicit sampling rule, Dirichlet and ring eigenstates with convergence and
box-size evidence, Crank–Nicolson and Strang split-operator propagation with a per-step
conservation ledger, and closed-form references that never touch the solvers. Flip the four
matching 🕒 bullets of `docs/reference/quality-gates.md` (数值求解) to ✅.

**Architecture:** Four modules under `quviz.solvers` build on each other: `grid` (coordinates,
`dx`, Laplacians, weights, inner product) → `potentials` (point sampling for smooth V, exact cell
averages with on-node jumps for piecewise-constant V) → `eigen` (tridiagonal eigensolve with an
explicit tolerance, node/sign naming, Richardson ladder, additive box estimate, ring states named
by symmetry, cell-overlap region weights) → `propagate` (one driver, 121 frames, per-step max
diagnostics, fixed-scale continuity on un-restored iterates, flux through node cuts; CN with an
E_ref shift and split-operator with spectral energy). `quviz.physics.one_dimensional` holds the
independent closed forms (numpy/scipy only). No route, payload or web file changes in Part A:
Part B builds the catalogue, payloads and HTTP on top of these names.

**Tech Stack:** Python 3.12, numpy 2.5.2, scipy 1.18.1 (`eigh_tridiagonal`, `eigh`, `splu`,
`expm_multiply`, `quad`, `solve_ivp`, `brentq`), pytest, mypy `--strict` with scipy-stubs,
ruff, MkDocs + mkdocstrings (Google docstrings).

**Spec:** `design/specs/2026-09-26-m2-1d-lab-design.md` (§3 D4–D10, D22; §4.1; §6; §7 items 1–5).
Binding cross-part contracts: `design/plans/2026-09-26-contracts.md` (section "A produces").

## Global Constraints

- **Worktree and order.** Part A runs first in the Python lane: worktree `../QuViz-wt-py`, branch
  `feat/m2-part-py`, branched from `feat/m2-1d-lab` (base `3e7524a`). Part B continues in the same
  worktree after A8. Execute A1 → A8 in order; each task assumes the previous ones are committed.
- **Names.** Every public name, field, parameter and spelling comes from the contracts file,
  section "A produces". Do not rename, add public names, or change a signature. Private helpers
  (leading underscore) are free. Where this plan fixes a detail the contract leaves open, the
  choice is listed under "Contract questions" at the end and is binding for Part A.
- **Files Part A may touch (and no others):** `src/quviz/solvers/grid.py`,
  `src/quviz/solvers/potentials.py`, `src/quviz/solvers/eigen.py`,
  `src/quviz/solvers/propagate.py`, `src/quviz/physics/one_dimensional.py`, `tests/test_grid.py`,
  `tests/test_one_d_references.py`, `tests/test_one_d_potentials.py`, `tests/test_one_d_eigen.py`,
  `tests/test_one_d_propagate.py`, `tests/test_mkdocs_system.py`, `docs/reference/physics-api.md`,
  `docs/reference/quality-gates.md`. `src/quviz/solvers/__init__.py` stays as it is. No `web/`,
  `scripts/`, OpenAPI or route change.
- **Keep `DirichletGrid1D.dx` semantics exactly:** `dx = (x_max - x_min) / (points + 1)`,
  `coordinates = linspace(x_min, x_max, points + 2)[1:-1]`. The two existing tests in
  `tests/test_grid.py` must keep passing unchanged.
- **Units:** electron atomic units (ħ = mₑ = 1): x in bohr, E and V in hartree, t in ħ/Eₕ.
- **Dependencies:** none new. `src/quviz` may import only numpy, scipy and the standard library
  here (`tests/test_declared_dependencies.py`). `quviz.physics.one_dimensional` must never import
  `quviz.solvers.eigen` or `quviz.solvers.propagate`.
- **Typing and lint:** mypy strict (`packages = ["quviz"]`), ruff `E F I B UP SIM RUF`, line length
  100. RUF001–RUF003 reject look-alike characters in Python strings, docstrings and comments:
  write ASCII `-` (not `−`), `x` or "times" (not `×`), `-` (not the en dash `–`), and spell
  `rho`/`sigma0` in docstrings. The user-facing Chinese error messages (listed under
  "Messages") contain full-width `：`/`，` and carry `# noqa: RUF001` exactly as written in this
  plan; ruff's RUF100 fails an unused `noqa`.
- **Line endings:** every file is LF. Create and change files with the Write/Edit tools. Do not
  use Python `Path.write_text` on Windows to edit files: it writes CRLF, and
  `tests/test_docs_integrity.py` rejects CR in `docs/**/*.md`.
- **Messages:** errors that a live-lattice request can reach (Part B maps them to a 422 whose
  `detail` must be Chinese) are Chinese and fixed here: `网格间距不能整除计算盒：…` and
  `网格太粗：…` (`from_spacing`), `跳变不在格点上：x = … bohr 不是网格节点` (`sample`),
  `请求 … 个能级，但网格只有 … 个未知量` (a level count above the unknowns), the near-degenerate gap
  (`…近简并的态不能按能量序号命名`) and the node-count mismatch (`…个节点，与能量序号不符`).
  Programming-level validation errors (wrong types, NaN, a wall kind that does not fit the grid)
  stay English, like the existing code.
- **Tests:** zero skips (`tests/conftest.py`), `xfail_strict`. Each task writes its tests first and
  shows them failing. Every numeric expectation below was produced by running this exact code on
  2026-09-26 (Windows 11, CPython 3.12.10, numpy 2.5.2, scipy 1.18.1 from `uv.lock`). If one fails
  for you, stop and report the value; never edit an expected value to make a test pass.
- **Test time budget:** all new Part A tests together ≤ 15 s (measured: 5.5 s for the five test
  files; no single test above 0.3 s). Keep it that way: no new slow tests.
- **Pre-commit gate (CLAUDE.md):** every task ends with, from the repository root in Git Bash:
  `uv run --locked ruff format <touched .py files>`, `uv run --locked ruff check .`,
  `uv run --locked ruff format --check .`, `uv run --locked mypy`,
  `uv run --locked --group docs pytest --cov=quviz --cov-report=term-missing -q` (coverage ≥ 85%;
  about 5.5 minutes; measured 94.30% after A8) and, because every task edits `docs/`,
  `uv run --locked --group docs mkdocs build --strict`. While developing inside a task run only
  the task's test file. Part A needs no Node.
- **Commit trailer:** every commit message ends with a blank line and
  `Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo`; the commit step does
  this with a second `-m`.
- **Docs:** `docs/reference/physics-api.md` `::: module` lines must equal the module set in
  `tests/test_mkdocs_system.py::test_phase_zero_python_api_reference_covers_public_modules`
  (set equality), so each task that adds a module edits both. Docstrings are Google style and
  must build under `mkdocs build --strict`.

## Review Focus

1. **A small live box with a coarse Δx has fewer unknowns than the requested levels** (for example
   harmonic box 2 with Δx 0.4 gives 9 unknowns for 12 levels, or infinite-well width 0.5 with
   Δx 0.25 gives one): the solvers must raise `ValueError` (Part B turns it into a 422), never an
   `IndexError`, and the message must be Chinese (`请求 12 个能级，但网格只有 9 个未知量`,
   `网格太粗：…`). Pinned by A5 `test_a_small_live_box_with_a_coarse_spacing_refuses_too_many_levels`
   and A1 `test_from_spacing_refuses_a_spacing_that_does_not_divide_the_box`.
2. **Double well with `sep = 0`** (on both live lattices): two wells that touch give duplicate
   edges, which `PiecewiseConstantPotential` refuses; the merged single well is the physics.
   Pinned by A3 `test_piecewise_potential_rejects_invalid_shapes` (the `(-1, 0, 0, 1)` row) and
   A2 `test_double_well_reduces_to_the_single_well_when_the_barrier_vanishes`.
3. **Near-degenerate live double wells** (deep and far apart): the solver must refuse with a
   Chinese `ScientificComputationError`, not name the pair by eigenvector index, while the
   closed-form reference still resolves the splitting. Pinned by A4
   `test_near_degenerate_levels_are_refused_rather_than_named_by_index` and A2
   `test_double_well_resolves_an_exponentially_small_splitting`.
4. **A packet that starts inside the edge zone** (live `x0` near a computational wall): the wall
   warning must fire at frame 0, not from frame 1. Pinned by A7
   `test_a_packet_that_starts_in_the_edge_zone_is_flagged_at_frame_zero`.
5. **A non-normalised initial state** (a superposition built without `1/√2`): the ledger must
   show `|N - 1|` from frame 0 instead of silently renormalising. Pinned by A7
   `test_a_non_normalised_initial_state_is_reported_not_renormalised`.

---

## File Structure

| File | Responsibility | Task |
|---|---|---|
| `src/quviz/solvers/grid.py` (rewrite) | Grid objects: validation, `dx`, nodes, weights, inner product, norm, `is_node`, `from_spacing`, Dirichlet and periodic Laplacians, FFT wavenumbers; `FloatArray`, `ComplexArray`, `Grid1D` aliases | A1 |
| `src/quviz/physics/one_dimensional.py` (new) | Closed forms, independent of the solvers | A2 |
| `src/quviz/solvers/potentials.py` (new) | `HarmonicPotential`, `PiecewiseConstantPotential`, `Potential1D` | A3 |
| `src/quviz/solvers/eigen.py` (new, grown in A4–A6) | Bound states, node/sign naming, operator norm, region weights (A4); Richardson ladder and box estimate (A5); ring states (A6) | A4–A6 |
| `src/quviz/solvers/propagate.py` (new, grown in A7–A8) | Evolution driver and ledger, `Region`, `EvolutionResult`, `gaussian_packet`, `crank_nicolson` (A7); `split_operator` (A8) | A7–A8 |
| `tests/test_grid.py` (extend) | §7 item 1 | A1 |
| `tests/test_one_d_references.py` (new) | §7 item 5 | A2 |
| `tests/test_one_d_potentials.py` (new) | §7 item 2 | A3 |
| `tests/test_one_d_eigen.py` (new, grown) | §7 item 3 (and the C(θ) item of §7 item 2) | A4–A6 |
| `tests/test_one_d_propagate.py` (new, grown) | §7 item 4 | A7–A8 |
| `docs/reference/physics-api.md`, `tests/test_mkdocs_system.py` | `:::` entries and the module set for the four new modules | A2, A3, A4, A7 |
| `docs/reference/quality-gates.md` | 数值求解 bullets | A1, A5, A6, A8 |

---

### Task A1: Grid contract: validation, weights, inner product, spacing, periodic Laplacian

Complexity: mechanical

**Files:**
- Modify: `src/quviz/solvers/grid.py` (replace the whole file)
- Test: `tests/test_grid.py` (append; keep the two existing tests)
- Modify: `docs/reference/quality-gates.md` (first two bullets under `## 数值求解`)

**Interfaces:**
- Consumes: nothing new.
- Produces (module `quviz.solvers.grid`):
  - `type FloatArray = NDArray[np.float64]`, `type ComplexArray = NDArray[np.complex128]`,
    `type Grid1D = DirichletGrid1D | PeriodicGrid1D`.
  - `DirichletGrid1D(x_min: float, x_max: float, points: int)` (frozen, slots; bounds finite reals,
    `x_max > x_min`, `points` an int ≥ 3, not bool; numpy scalars canonicalised to Python numbers):
    `dx`, `nodes` (all `points + 2` nodes), `coordinates`, `weights` (`np.full(points, dx)`),
    `laplacian() -> csr_matrix`, `inner_product(f, g) -> complex` (`dx * sum(conj(f) * g)`, shapes
    `(points,)`), `norm(f) -> float`, `is_node(x: float) -> bool` (within `1e-9 * dx`, boundary
    nodes included), `from_spacing(x_min, x_max, dx)` classmethod (`points = M - 1`).
  - `PeriodicGrid1D(x_min, x_max, points)` (same validation, `points` ≥ 4): `dx`, `coordinates`,
    `weights`, `laplacian()` (three-point circulant / dx²), `wavenumbers()`
    (`2π fftfreq(points, dx)`), `inner_product`, `norm`, `is_node` (nodes on `[x_min, x_max]`,
    the seam included), `from_spacing` (`points = M`).
  - `from_spacing` raises `ValueError("网格间距不能整除计算盒：L = … bohr，Δx = … bohr")` unless
    `|M dx - L| <= 1e-9 L` with `M = round(L / dx)`, and `ValueError("网格太粗：Δx = … bohr 只给出
    … 个内点，至少需要 3 个")` (periodic: `… 个格点，至少需要 4 个`) when the box is too small.

- [ ] **Step 1: Write the failing tests.** Append this to the end of `tests/test_grid.py`, after
  the existing last line `    assert 2.0 not in grid.coordinates`, separated by two blank lines:

```python
@pytest.mark.parametrize(
    ("x_min", "x_max", "points"),
    [
        (float("nan"), 1.0, 5),
        (0.0, float("inf"), 5),
        (-float("inf"), 0.0, 5),
        (1.0, 1.0, 5),
        (2.0, 1.0, 5),
        (0.0, 1.0, 4.5),
        (0.0, 1.0, True),
        (0.0, 1.0, 2),
        (True, 2.0, 5),
        ("0", 1.0, 5),
    ],
)
def test_dirichlet_grid_rejects_invalid_construction(
    x_min: object, x_max: object, points: object
) -> None:
    with pytest.raises(ValueError):
        DirichletGrid1D(x_min, x_max, points)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("x_min", "x_max", "points"),
    [
        (float("nan"), 1.0, 8),
        (0.0, float("inf"), 8),
        (1.0, 0.0, 8),
        (0.0, 1.0, 8.5),
        (0.0, 1.0, False),
        (0.0, 1.0, 3),
    ],
)
def test_periodic_grid_rejects_invalid_construction(
    x_min: object, x_max: object, points: object
) -> None:
    with pytest.raises(ValueError):
        PeriodicGrid1D(x_min, x_max, points)  # type: ignore[arg-type]


def test_grids_canonicalise_numpy_scalars_to_python_numbers() -> None:
    grid = DirichletGrid1D(np.float32(-1.0), np.int64(1), np.int64(3))  # type: ignore[arg-type]
    assert type(grid.x_min) is float
    assert type(grid.x_max) is float
    assert type(grid.points) is int
    assert grid.dx == 0.5


def test_dirichlet_nodes_include_both_boundaries_and_share_the_spacing() -> None:
    grid = DirichletGrid1D(-1.0, 1.0, points=3)
    assert grid.nodes.tolist() == [-1.0, -0.5, 0.0, 0.5, 1.0]
    assert grid.coordinates.tolist() == grid.nodes[1:-1].tolist()


def test_weights_are_the_constant_spacing_on_both_grids() -> None:
    dirichlet = DirichletGrid1D(0.0, 2.0, points=7)
    periodic = PeriodicGrid1D(0.0, 2.0, points=8)
    assert dirichlet.weights.tolist() == [0.25] * 7
    assert periodic.weights.tolist() == [0.25] * 8


def test_dirichlet_weights_integrate_a_sine_mode_exactly() -> None:
    # sin(pi x) vanishes on both walls of [0, 1]; the trapezoidal rule with the
    # zero boundary values integrates sin^2 exactly: sum dx sin^2 = 1/2.
    grid = DirichletGrid1D(0.0, 1.0, points=9)
    mode = np.sin(np.pi * grid.coordinates)
    assert float(grid.weights @ mode**2) == pytest.approx(0.5, abs=1e-15)
    assert grid.norm(mode) == pytest.approx(np.sqrt(0.5), abs=1e-15)


def test_periodic_weights_integrate_resolved_fourier_modes_exactly() -> None:
    grid = PeriodicGrid1D(0.0, 2.0 * np.pi, points=16)
    x = grid.coordinates
    for m in range(-7, 8):
        mode = np.exp(1j * m * x)
        expected = 2.0 * np.pi if m == 0 else 0.0
        assert abs(grid.inner_product(np.ones(16), mode) - expected) <= 1e-13


def test_inner_product_conjugates_the_first_argument() -> None:
    grid = PeriodicGrid1D(0.0, 1.0, points=4)
    f = np.array([1j, 0.0, 0.0, 0.0])
    g = np.array([1.0, 0.0, 0.0, 0.0])
    assert grid.inner_product(f, g) == pytest.approx(-0.25j)
    assert grid.inner_product(g, f) == pytest.approx(0.25j)
    assert grid.norm(f) == pytest.approx(0.5)


def test_inner_product_rejects_arrays_of_the_wrong_shape() -> None:
    grid = DirichletGrid1D(0.0, 1.0, points=3)
    with pytest.raises(ValueError, match=r"shape \(3,\)"):
        grid.inner_product(np.ones(4), np.ones(3))
    with pytest.raises(ValueError, match=r"shape \(3,\)"):
        grid.inner_product(np.ones(3), np.ones((3, 1)))


def test_is_node_accepts_boundary_nodes_and_rejects_everything_else() -> None:
    grid = DirichletGrid1D.from_spacing(-8.0, 8.0, 0.005)
    assert grid.is_node(-8.0)
    assert grid.is_node(8.0)
    assert grid.is_node(-1.0)
    assert grid.is_node(1.0 + 1e-13)
    assert not grid.is_node(1.0 + 1e-10)
    assert not grid.is_node(1.0025)
    assert not grid.is_node(8.005)
    assert not grid.is_node(float("nan"))
    periodic = PeriodicGrid1D(0.0, 2.0, points=4)
    assert periodic.is_node(0.0)
    assert periodic.is_node(1.5)
    assert periodic.is_node(2.0)
    assert not periodic.is_node(0.25)
    assert not periodic.is_node(2.5)


def test_from_spacing_builds_the_grid_whose_spacing_divides_the_box() -> None:
    grid = DirichletGrid1D.from_spacing(-8.0, 8.0, 0.005)
    assert grid.points == 3199
    assert grid.dx == pytest.approx(0.005, rel=1e-15)
    periodic = PeriodicGrid1D.from_spacing(-40.0, 40.0, 0.2)
    assert periodic.points == 400
    assert periodic.dx == pytest.approx(0.2, rel=1e-15)


def test_from_spacing_refuses_a_spacing_that_does_not_divide_the_box() -> None:
    with pytest.raises(ValueError, match="网格间距不能整除计算盒"):
        DirichletGrid1D.from_spacing(-1.0, 1.0, 0.3)
    with pytest.raises(ValueError, match="网格间距不能整除计算盒"):
        PeriodicGrid1D.from_spacing(0.0, 1.0, 0.3)
    with pytest.raises(ValueError, match="dx must be positive"):
        DirichletGrid1D.from_spacing(0.0, 1.0, -0.25)
    with pytest.raises(ValueError, match="网格太粗"):
        DirichletGrid1D.from_spacing(0.0, 1.0, 0.5)
    with pytest.raises(ValueError, match="网格太粗"):
        PeriodicGrid1D.from_spacing(0.0, 1.0, 0.5)


def test_periodic_laplacian_is_the_three_point_circulant() -> None:
    grid = PeriodicGrid1D(0.0, 2.0, points=4)
    expected = (
        np.asarray(
            [
                [-2.0, 1.0, 0.0, 1.0],
                [1.0, -2.0, 1.0, 0.0],
                [0.0, 1.0, -2.0, 1.0],
                [1.0, 0.0, 1.0, -2.0],
            ]
        )
        / grid.dx**2
    )
    assert grid.laplacian().toarray() == pytest.approx(expected)


def test_periodic_laplacian_and_wavenumbers_agree_on_fourier_modes() -> None:
    grid = PeriodicGrid1D(0.0, 2.0 * np.pi, points=32)
    k = grid.wavenumbers()
    assert k[:3].tolist() == pytest.approx([0.0, 1.0, 2.0])
    assert k[-1] == pytest.approx(-1.0)
    x = grid.coordinates
    for m in (1, 3, 7):
        mode = np.exp(1j * m * x)
        discrete = -4.0 * np.sin(m * grid.dx / 2.0) ** 2 / grid.dx**2
        assert np.max(np.abs(grid.laplacian() @ mode - discrete * mode)) <= 1e-12
        spectral = np.fft.ifft(-(k**2) * np.fft.fft(mode))
        assert np.max(np.abs(spectral + m**2 * mode)) <= 1e-12
```

- [ ] **Step 2: Run the tests and see them fail**

Run: `uv run --locked --no-sync pytest tests/test_grid.py -q`
Expected: `21 failed, 9 passed` (the validation rows do not raise yet, and `weights`, `nodes`,
`inner_product`, `norm`, `is_node`, `from_spacing`, `PeriodicGrid1D.laplacian` and `wavenumbers`
do not exist).

- [ ] **Step 3: Implement.** Replace the entire contents of `src/quviz/solvers/grid.py` with:

```python
"""One-dimensional grids: coordinates, spacing, boundary condition and quadrature in one object.

Every 1D solver in `quviz.solvers` takes its discretisation from a grid object,
so coordinates, the spacing `dx`, the Laplacian, the quadrature weights and the
inner product can never disagree.

**Dirichlet grids** (`DirichletGrid1D`) have `points` interior unknowns on
`[x_min, x_max]`. The two boundary nodes carry ψ = 0 and are not unknowns, so
`dx = (x_max - x_min) / (points + 1)` counts them. `nodes` lists all
`points + 2` nodes and `coordinates` the interior ones. The Laplacian is the
three-point stencil with the zero boundary values folded in. The quadrature
weights are the constant `dx`: with ψ = 0 on both boundary nodes this is the
composite trapezoidal rule.

**Periodic grids** (`PeriodicGrid1D`) have `points` nodes on the half-open
interval `[x_min, x_max)`, with `x_max` identified with `x_min`, so
`dx = (x_max - x_min) / points`. The Laplacian is the three-point circulant and
`wavenumbers()` gives the FFT wavenumbers of the same nodes. The weights are
the constant `dx`, the rectangle rule, which is the trapezoidal rule for a
periodic integrand.

On both grids `inner_product(f, g) = dx * sum(conj(f) * g)` and
`norm(f) = sqrt(inner_product(f, f))`; every norm, expectation value and
probability in `quviz.solvers` uses these weights. `from_spacing` builds a grid
from a spacing that must divide the box exactly, and `is_node` decides whether
a position (a potential jump, a region cut) lies on a node to within
`1e-9 * dx`. Construction rejects non-finite or non-real bounds, `x_max <= x_min`,
and a `points` that is not an integer (booleans included) or is too small.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from numbers import Integral, Real
from typing import Final

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy.sparse import csr_matrix, diags

type FloatArray = NDArray[np.float64]
type ComplexArray = NDArray[np.complex128]

#: A position lies on a node when it is within this many ``dx`` of one.
_NODE_TOLERANCE: Final = 1e-9
#: ``from_spacing`` accepts ``|cells * dx - L| <= 1e-9 * L``.
_SPACING_TOLERANCE: Final = 1e-9


def _real(name: str, value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise ValueError(f"{name} must be a real number")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"{name} must be finite")
    return number


def _bounds(x_min: object, x_max: object) -> tuple[float, float]:
    lower = _real("x_min", x_min)
    upper = _real("x_max", x_max)
    if upper <= lower:
        raise ValueError("x_max must be greater than x_min")
    return lower, upper


def _points(points: object, minimum: int) -> int:
    if isinstance(points, bool) or not isinstance(points, Integral):
        raise ValueError("points must be an integer")
    count = int(points)
    if count < minimum:
        raise ValueError(f"points must be at least {minimum}")
    return count


def _cells(x_min: float, x_max: float, dx: float) -> int:
    lower, upper = _bounds(x_min, x_max)
    spacing = _real("dx", dx)
    if spacing <= 0.0:
        raise ValueError("dx must be positive")
    length = upper - lower
    cells = round(length / spacing)
    if cells < 1 or abs(cells * spacing - length) > _SPACING_TOLERANCE * length:
        raise ValueError(
            f"网格间距不能整除计算盒：L = {length:g} bohr，Δx = {spacing:g} bohr"  # noqa: RUF001
        )
    return cells


def _inner_product(points: int, dx: float, f: ArrayLike, g: ArrayLike) -> complex:
    left = np.asarray(f)
    right = np.asarray(g)
    if left.shape != (points,) or right.shape != (points,):
        raise ValueError(f"inner_product needs two arrays of shape ({points},)")
    return complex(dx * np.vdot(left, right))


def _is_node(x_min: float, dx: float, last_index: int, x: float) -> bool:
    position = float(x)
    if not math.isfinite(position):
        return False
    index = round((position - x_min) / dx)
    if index < 0 or index > last_index:
        return False
    return abs(position - (x_min + index * dx)) <= _NODE_TOLERANCE * dx


@dataclass(frozen=True, slots=True)
class DirichletGrid1D:
    """Interior points on `[x_min, x_max]` with ψ = 0 on the two boundary nodes."""

    x_min: float
    x_max: float
    points: int

    def __post_init__(self) -> None:
        lower, upper = _bounds(self.x_min, self.x_max)
        object.__setattr__(self, "x_min", lower)
        object.__setattr__(self, "x_max", upper)
        object.__setattr__(self, "points", _points(self.points, 3))

    @classmethod
    def from_spacing(cls, x_min: float, x_max: float, dx: float) -> DirichletGrid1D:
        """Build the grid whose `dx` divides `x_max - x_min` exactly.

        Raises:
            ValueError: `dx` does not divide the box to `1e-9` relative
                (`网格间距不能整除计算盒`), or the box holds fewer than 3 interior
                points (`网格太粗`).
        """

        cells = _cells(x_min, x_max, dx)
        if cells - 1 < 3:
            raise ValueError(
                f"网格太粗：Δx = {dx:g} bohr 只给出 {cells - 1} 个内点，至少需要 3 个"  # noqa: RUF001
            )
        return cls(x_min, x_max, cells - 1)

    @property
    def dx(self) -> float:
        """Spacing including the two omitted boundary nodes."""

        return (self.x_max - self.x_min) / (self.points + 1)

    @property
    def nodes(self) -> FloatArray:
        """All `points + 2` nodes, both boundary nodes included."""

        return np.linspace(self.x_min, self.x_max, self.points + 2, dtype=np.float64)

    @property
    def coordinates(self) -> FloatArray:
        """The `points` interior nodes, where the unknowns live."""

        return np.linspace(self.x_min, self.x_max, self.points + 2, dtype=np.float64)[1:-1]

    @property
    def weights(self) -> FloatArray:
        """Trapezoidal weights on the interior nodes (the boundary values are zero)."""

        return np.full(self.points, self.dx, dtype=np.float64)

    def laplacian(self) -> csr_matrix:
        main = -2.0 * np.ones(self.points, dtype=np.float64)
        off = np.ones(self.points - 1, dtype=np.float64)
        matrix: csr_matrix[np.float64] = diags(
            [off.tolist(), main.tolist(), off.tolist()],
            offsets=[-1, 0, 1],
            shape=(self.points, self.points),
            format="csr",
            dtype=np.float64,
        )
        return matrix / self.dx**2

    def inner_product(self, f: ArrayLike, g: ArrayLike) -> complex:
        """`dx * sum(conj(f) * g)` over the interior nodes."""

        return _inner_product(self.points, self.dx, f, g)

    def norm(self, f: ArrayLike) -> float:
        return math.sqrt(self.inner_product(f, f).real)

    def is_node(self, x: float) -> bool:
        """Whether `x` is within `1e-9 * dx` of a node, boundary nodes included."""

        return _is_node(self.x_min, self.dx, self.points + 1, x)


@dataclass(frozen=True, slots=True)
class PeriodicGrid1D:
    """Cell-aligned periodic grid on `[x_min, x_max)`."""

    x_min: float
    x_max: float
    points: int

    def __post_init__(self) -> None:
        lower, upper = _bounds(self.x_min, self.x_max)
        object.__setattr__(self, "x_min", lower)
        object.__setattr__(self, "x_max", upper)
        object.__setattr__(self, "points", _points(self.points, 4))

    @classmethod
    def from_spacing(cls, x_min: float, x_max: float, dx: float) -> PeriodicGrid1D:
        """Build the grid whose `dx` divides the period exactly (`points` = cells).

        Raises:
            ValueError: `dx` does not divide the period to `1e-9` relative
                (`网格间距不能整除计算盒`), or the period holds fewer than 4 points
                (`网格太粗`).
        """

        cells = _cells(x_min, x_max, dx)
        if cells < 4:
            raise ValueError(
                f"网格太粗：Δx = {dx:g} bohr 只给出 {cells} 个格点，至少需要 4 个"  # noqa: RUF001
            )
        return cls(x_min, x_max, cells)

    @property
    def dx(self) -> float:
        return (self.x_max - self.x_min) / self.points

    @property
    def coordinates(self) -> FloatArray:
        return np.linspace(self.x_min, self.x_max, self.points, endpoint=False, dtype=np.float64)

    @property
    def weights(self) -> FloatArray:
        """Rectangle-rule weights, exact for trigonometric polynomials the grid resolves."""

        return np.full(self.points, self.dx, dtype=np.float64)

    def laplacian(self) -> csr_matrix:
        """Three-point circulant Laplacian (node 0 and node `points - 1` are neighbours)."""

        count = self.points
        main = -2.0 * np.ones(count, dtype=np.float64)
        off = np.ones(count - 1, dtype=np.float64)
        corner = np.ones(1, dtype=np.float64)
        matrix: csr_matrix[np.float64] = diags(
            [corner.tolist(), off.tolist(), main.tolist(), off.tolist(), corner.tolist()],
            offsets=[-(count - 1), -1, 0, 1, count - 1],
            shape=(count, count),
            format="csr",
            dtype=np.float64,
        )
        return matrix / self.dx**2

    def wavenumbers(self) -> FloatArray:
        """FFT wavenumbers `2π fftfreq(points, dx)` in the order `numpy.fft` uses."""

        return np.asarray(2.0 * np.pi * np.fft.fftfreq(self.points, d=self.dx), dtype=np.float64)

    def inner_product(self, f: ArrayLike, g: ArrayLike) -> complex:
        """`dx * sum(conj(f) * g)` over the `points` nodes."""

        return _inner_product(self.points, self.dx, f, g)

    def norm(self, f: ArrayLike) -> float:
        return math.sqrt(self.inner_product(f, f).real)

    def is_node(self, x: float) -> bool:
        """Whether `x` is within `1e-9 * dx` of a node on `[x_min, x_max]` (the seam included)."""

        return _is_node(self.x_min, self.dx, self.points, x)


type Grid1D = DirichletGrid1D | PeriodicGrid1D
```

- [ ] **Step 4: Run the tests and see them pass**

Run: `uv run --locked --no-sync pytest tests/test_grid.py -q`
Expected: `30 passed`.

- [ ] **Step 5: Update the quality-gates ledger.** In `docs/reference/quality-gates.md`, under
  `## 数值求解`, replace these two lines:

```text
- ✅ 网格坐标、`dx` 和边界条件来自同一 Grid 对象 — `tests/test_grid.py`；`DirichletGrid1D` 的 `coordinates`、`dx` 与 `laplacian()` 共用同一间距（`dx` 计入两个被省略的边界节点），`PeriodicGrid1D` 的坐标是半开区间，测试对二者各断言一次；
- 🕒 积分权重和内积**尚未**由 Grid 提供：`quviz.solvers.grid` 当前只有坐标、`dx` 和 Dirichlet Laplacian，没有求积权重，也没有内积，`tests/test_grid.py` 因此也没有相应断言；完整的数值契约（权重、内积、范数与能量的一致定义）随[路线图](../project/roadmap.md) M2 的 1D TISE/TDSE 求解器一并落地；
```

  with:

```text
- ✅ 网格坐标、`dx` 和边界条件来自同一 Grid 对象 — `tests/test_grid.py`；`DirichletGrid1D` 的 `nodes`、`coordinates`、`dx` 与 `laplacian()` 共用同一间距（`dx` 计入两个被省略的边界节点），`PeriodicGrid1D` 的坐标是半开区间，它的三点循环 `laplacian()` 与 `wavenumbers()` 在 Fourier 模上一致；构造时拒绝非有限或非实数的边界、`x_max <= x_min`、非整数（含布尔值）或过少的点数；
- ✅ 积分权重和内积由 Grid 提供 — `tests/test_grid.py`；两种网格的 `weights` 都是常数 $\Delta x$（Dirichlet 零边界下的梯形规则、周期网格的矩形规则），`inner_product` 与 `norm` 由同一权重定义，测试以正弦模与 Fourier 模验证其精确；`from_spacing` 拒绝不能整除盒长的间距，`is_node` 以 $10^{-9}\Delta x$ 判定跳变与切割点是否落在格点上；
```

- [ ] **Step 6: Gates and commit**

```bash
uv run --locked ruff format src/quviz/solvers/grid.py tests/test_grid.py
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy
uv run --locked --group docs pytest --cov=quviz --cov-report=term-missing -q
uv run --locked --group docs mkdocs build --strict
git add src/quviz/solvers/grid.py tests/test_grid.py docs/reference/quality-gates.md
git commit -m "feat(solvers): give the 1D grids weights, an inner product and strict spacing checks" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

Expected: `All checks passed!`; no file would be reformatted; `Success: no issues found in 38
source files`; pytest all passed (28 more tests than before the task), coverage ≥ 85%; mkdocs
`Documentation built`.

---

### Task A2: Closed-form references (`quviz.physics.one_dimensional`)

Complexity: mechanical

**Files:**
- Create: `src/quviz/physics/one_dimensional.py`
- Test: `tests/test_one_d_references.py` (create)
- Modify: `docs/reference/physics-api.md`, `tests/test_mkdocs_system.py`

**Interfaces:**
- Consumes: nothing from `quviz.solvers` (by design).
- Produces (module `quviz.physics.one_dimensional`, all arguments validated, `ValueError` outside
  the domain):
  - `infinite_well_energy(n: int, width: float) -> float`
  - `infinite_well_discrete_energy(n: int, width: float, dx: float) -> float`
  - `harmonic_energy(n: int, omega: float) -> float`
  - `harmonic_eigenfunction(n: int, x: ArrayLike, omega: float) -> FloatArray` ((−1)ⁿ × normalised Hermite function)
  - `harmonic_turning_point(n: int, omega: float) -> float`
  - `finite_well_levels(depth: float, half_width: float) -> FloatArray` (all bound levels, ascending)
  - `finite_well_outside_probability(depth: float, half_width: float, energy: float, parity: Literal["even", "odd"]) -> float`
  - `double_well_levels(depth: float, well_width: float, separation: float, count: int) -> FloatArray` (`ValueError` if fewer than `count` bound levels)
  - `barrier_transmission(energy: float, height: float, width: float) -> float`
  - `momentum_averaged_transmission(k0: float, sigma_k: float, height: float, width: float) -> float`
  - `free_gaussian_mean(x0: float, k0: float, t: float) -> float`
  - `free_gaussian_width(sigma0: float, t: float) -> float`
  - `free_gaussian_density(x: ArrayLike, t: float, *, x0: float, sigma0: float, k0: float) -> FloatArray`
  - `periodized_gaussian_density(x: ArrayLike, t: float, *, period: float, x0: float, sigma0: float, k0: float, images: int = 3) -> FloatArray`
  - `coherent_state_mean(x0: float, omega: float, t: float) -> float`
  - `ring_energy(m: int) -> float`, `ring_current(m: int) -> float`
  - `two_level_right_probability(t: ArrayLike, *, delta_e: float, c: float) -> FloatArray`

- [ ] **Step 1: Write the failing tests.** Create `tests/test_one_d_references.py`:

```python
"""Closed forms of the 1D lab against independent numerical integration.

Nothing here calls `quviz.solvers`: each closed form in
`quviz.physics.one_dimensional` is checked against quadrature, an ODE shooting
integration or a plain numpy FFT written in this file.
"""

from __future__ import annotations

import math
from collections.abc import Callable

import numpy as np
import pytest
from scipy.integrate import quad, solve_ivp
from scipy.special import ndtr

from quviz.physics import one_dimensional as od


def _shoot(potential: Callable[[float], float], energy: float, parity: str, end: float) -> float:
    """ψ(end) for ψ'' = 2(V - E)ψ started at x = 0 with the given parity."""

    start = [1.0, 0.0] if parity == "even" else [0.0, 1.0]

    def rhs(x: float, y: list[float]) -> list[float]:
        return [y[1], 2.0 * (potential(x) - energy) * y[0]]

    solution = solve_ivp(rhs, (0.0, end), start, method="DOP853", rtol=1e-12, atol=1e-14)
    return float(solution.y[0, -1])


def _brackets_a_root(potential: Callable[[float], float], energy: float, parity: str) -> bool:
    end = 6.0 + 14.0 / math.sqrt(-2.0 * energy)
    below = _shoot(potential, energy - 1e-7, parity, end)
    above = _shoot(potential, energy + 1e-7, parity, end)
    return below * above < 0.0


def test_infinite_well_energy_is_the_rayleigh_quotient_of_the_sine_mode() -> None:
    for width in (2.0, 0.7):
        for n in range(1, 5):
            k = n * math.pi / width
            kinetic, _ = quad(lambda x, k=k: 0.5 * (k * math.cos(k * x)) ** 2, 0.0, width)
            norm, _ = quad(lambda x, k=k: math.sin(k * x) ** 2, 0.0, width)
            assert od.infinite_well_energy(n, width) == pytest.approx(kinetic / norm, rel=1e-12)


def test_infinite_well_discrete_energy_is_an_eigenvalue_of_the_three_point_matrix() -> None:
    width, dx = 2.0, 0.25
    x = np.arange(1, 8) * dx
    for n in range(1, 8):
        mode = np.sin(n * math.pi * x / width)
        padded = np.concatenate([[0.0], mode, [0.0]])
        applied = -0.5 * (padded[2:] - 2.0 * padded[1:-1] + padded[:-2]) / dx**2
        energy = od.infinite_well_discrete_energy(n, width, dx)
        assert np.max(np.abs(applied - energy * mode)) <= 1e-12
    assert od.infinite_well_discrete_energy(4, 2.0, 0.25) == pytest.approx(16.0, rel=1e-15)
    assert round(od.infinite_well_discrete_energy(7, 2.0, 0.25), 6) == 30.782073
    assert round(od.infinite_well_energy(7, 2.0), 6) == 60.451327


def test_harmonic_eigenfunctions_are_orthonormal_by_quadrature() -> None:
    omega = 2.5
    for n in range(12):
        for m in range(n, 12):
            overlap, _ = quad(
                lambda x, n=n, m=m: float(
                    od.harmonic_eigenfunction(n, x, omega) * od.harmonic_eigenfunction(m, x, omega)
                ),
                -np.inf,
                np.inf,
                epsabs=1e-13,
                limit=200,
            )
            assert overlap == pytest.approx(1.0 if n == m else 0.0, abs=1e-10)


@pytest.mark.parametrize("omega", [1.0, 2.5])
def test_harmonic_eigenfunctions_solve_the_oscillator_equation(omega: float) -> None:
    x = np.linspace(-4.0, 4.0, 161) / math.sqrt(omega)
    h = 1e-3
    for n in range(12):

        def psi(y: np.ndarray, n: int = n) -> np.ndarray:
            return od.harmonic_eigenfunction(n, y, omega)

        second = (
            -psi(x + 2 * h) + 16 * psi(x + h) - 30 * psi(x) + 16 * psi(x - h) - psi(x - 2 * h)
        ) / (12 * h * h)
        residual = (
            -0.5 * second + 0.5 * omega**2 * x**2 * psi(x) - od.harmonic_energy(n, omega) * psi(x)
        )
        assert np.max(np.abs(residual)) <= 1e-5 * omega**2


def test_harmonic_eigenfunctions_follow_the_lab_sign_convention() -> None:
    for n in range(12):
        left = -(od.harmonic_turning_point(n, 1.0) + 3.0)
        assert od.harmonic_eigenfunction(n, left, 1.0) > 0.0
        x = np.linspace(0.1, 3.0, 7)
        assert od.harmonic_eigenfunction(n, -x, 1.0) == pytest.approx(
            (-1) ** n * od.harmonic_eigenfunction(n, x, 1.0), rel=1e-12
        )


def test_harmonic_turning_point_is_where_the_potential_equals_the_level() -> None:
    for omega in (0.5, 1.0, 3.0):
        for n in range(6):
            x = od.harmonic_turning_point(n, omega)
            assert 0.5 * omega**2 * x**2 == pytest.approx(od.harmonic_energy(n, omega), rel=1e-14)


@pytest.mark.parametrize(
    ("depth", "expected"),
    [
        (10.0, [-9.180260, -6.779060, -3.054234]),
        (0.5, [-0.226877]),
        (20.0, [-19.082130, -16.353799, -11.907849, -5.997840, -0.027417]),
    ],
)
def test_finite_well_levels_match_the_spec_and_the_shooting_integration(
    depth: float, expected: list[float]
) -> None:
    levels = od.finite_well_levels(depth, 1.0)
    assert np.round(levels, 6).tolist() == expected
    assert len(levels) == math.ceil(2.0 * math.sqrt(2.0 * depth) / math.pi)

    def potential(x: float) -> float:
        return -depth if abs(x) < 1.0 else 0.0

    for index, energy in enumerate(levels):
        assert _brackets_a_root(potential, float(energy), "even" if index % 2 == 0 else "odd")


def test_every_one_dimensional_well_binds_at_least_one_state() -> None:
    levels = od.finite_well_levels(0.01, 1.0)
    assert len(levels) == 1
    assert -0.01 < levels[0] < 0.0


@pytest.mark.parametrize(
    ("depth", "index", "expected"),
    [(10.0, 0, 0.01551), (10.0, 1, 0.06879), (10.0, 2, 0.20008), (0.5, 0, 0.32639)],
)
def test_finite_well_outside_probability_matches_quadrature(
    depth: float, index: int, expected: float
) -> None:
    energy = float(od.finite_well_levels(depth, 1.0)[index])
    k = math.sqrt(2.0 * (energy + depth))
    kappa = math.sqrt(-2.0 * energy)
    shape = math.cos if index % 2 == 0 else math.sin
    inside, _ = quad(lambda x: shape(k * x) ** 2, 0.0, 1.0, epsabs=1e-14)
    outside, _ = quad(
        lambda x: shape(k) ** 2 * math.exp(-2.0 * kappa * (x - 1.0)), 1.0, np.inf, epsabs=1e-14
    )
    parity = "even" if index % 2 == 0 else "odd"
    value = od.finite_well_outside_probability(depth, 1.0, energy, parity)
    assert value == pytest.approx(outside / (inside + outside), abs=1e-12)
    assert round(value, 5) == expected


def test_double_well_reduces_to_the_single_well_when_the_barrier_vanishes() -> None:
    merged = od.double_well_levels(10.0, 1.0, 0.0, 3)
    assert merged == pytest.approx(od.finite_well_levels(10.0, 1.0), abs=1e-10)


def test_double_well_splittings_match_the_spec_and_fall_as_exp_minus_kappa_b() -> None:
    splittings = []
    for separation in (0.5, 1.0, 1.5):
        levels = od.double_well_levels(10.0, 1.0, separation, 4)
        splittings.append(float(levels[1] - levels[0]))

        def potential(x: float, b: float = separation) -> float:
            return -10.0 if b / 2.0 <= abs(x) < b / 2.0 + 1.0 else 0.0

        for index, energy in enumerate(levels):
            assert _brackets_a_root(potential, float(energy), "even" if index % 2 == 0 else "odd")
    assert [round(s, 7) for s in splittings] == [0.3349295, 0.0471037, 0.0066167]
    single = float(od.finite_well_levels(10.0, 0.5)[0])
    kappa = math.sqrt(-2.0 * single)
    assert round(kappa, 4) == 3.9256
    assert splittings[0] / splittings[1] == pytest.approx(7.110, abs=5e-4)
    assert splittings[1] / splittings[2] == pytest.approx(math.exp(kappa / 2.0), rel=1e-3)


def test_double_well_resolves_an_exponentially_small_splitting() -> None:
    levels = od.double_well_levels(10.0, 1.0, 4.0, 2)
    assert 0.0 < levels[1] - levels[0] < 1e-6


def test_double_well_refuses_more_levels_than_exist() -> None:
    with pytest.raises(ValueError, match="bound levels exist"):
        od.double_well_levels(2.0, 1.0, 0.5, 9)


def _transfer_transmission(energy: float, height: float, width: float) -> float:
    """1/|A|² from integrating the transmitted wave e^{ikx} back through the barrier."""

    k = math.sqrt(2.0 * energy)
    right = width / 2.0

    def rhs(x: float, y: np.ndarray) -> np.ndarray:
        return np.array([y[1], 2.0 * (height - energy) * y[0]])

    start = np.array([np.exp(1j * k * right), 1j * k * np.exp(1j * k * right)])
    solution = solve_ivp(rhs, (right, -right), start, method="DOP853", rtol=1e-12, atol=1e-14)
    value, slope = solution.y[0, -1], solution.y[1, -1]
    incident = 0.5 * (value + slope / (1j * k)) * np.exp(1j * k * right)
    return float(1.0 / abs(incident) ** 2)


@pytest.mark.parametrize(
    ("energy", "height", "width"),
    [(0.5, 1.0, 1.0), (0.5, 1.0, 2.0), (1.0, 1.0, 1.0), (2.0, 1.0, 1.0), (1.3, 2.5, 0.7)],
)
def test_barrier_transmission_matches_the_transfer_integration(
    energy: float, height: float, width: float
) -> None:
    assert od.barrier_transmission(energy, height, width) == pytest.approx(
        _transfer_transmission(energy, height, width), abs=1e-9
    )


def test_barrier_transmission_is_continuous_at_the_barrier_top_and_one_without_a_barrier() -> None:
    at_top = od.barrier_transmission(1.0, 1.0, 1.0)
    assert at_top == pytest.approx(2.0 / 3.0, rel=1e-15)
    assert od.barrier_transmission(1.0 - 1e-7, 1.0, 1.0) == pytest.approx(at_top, abs=1e-6)
    assert od.barrier_transmission(1.0 + 1e-7, 1.0, 1.0) == pytest.approx(at_top, abs=1e-6)
    assert od.barrier_transmission(0.3, 0.0, 2.0) == 1.0


@pytest.mark.parametrize(
    ("energy", "width", "averaged", "at_centre"),
    [
        (0.5, 1.0, 0.41976, 0.41997),
        (0.5, 2.0, 0.07597, 0.07065),
        (1.0, 1.0, 0.66447, 0.66667),
        (2.0, 1.0, 0.88923, 0.89130),
    ],
)
def test_momentum_averaged_transmission_matches_a_dense_trapezoid(
    energy: float, width: float, averaged: float, at_centre: float
) -> None:
    k0, sigma_k = math.sqrt(2.0 * energy), 0.1
    k = np.linspace(k0 - 9 * sigma_k, k0 + 9 * sigma_k, 36001)
    weights = np.exp(-0.5 * ((k - k0) / sigma_k) ** 2) / (sigma_k * math.sqrt(2.0 * math.pi))
    transmission = np.array([od.barrier_transmission(0.5 * q * q, 1.0, width) for q in k])
    trapezoid = float(np.trapezoid(transmission * weights, k))
    value = od.momentum_averaged_transmission(k0, sigma_k, 1.0, width)
    assert value == pytest.approx(trapezoid, abs=1e-9)
    assert round(value, 5) == averaged
    assert round(od.barrier_transmission(energy, 1.0, width), 5) == at_centre


def test_momentum_average_counts_only_right_moving_components() -> None:
    assert od.momentum_averaged_transmission(0.2, 0.3, 0.0, 1.0) == pytest.approx(
        float(ndtr(0.2 / 0.3)), abs=1e-10
    )
    assert od.momentum_averaged_transmission(-9.0, 0.1, 1.0, 1.0) == 0.0


def test_free_gaussian_density_matches_numpy_fft_propagation() -> None:
    x0, sigma0, k0, t = -10.0, 2.0, 2.0, 12.0
    x = np.linspace(-200.0, 200.0, 8192, endpoint=False)
    dx = x[1] - x[0]
    psi0 = (2 * math.pi * sigma0**2) ** -0.25 * np.exp(
        -((x - x0) ** 2) / (4 * sigma0**2) + 1j * k0 * x
    )
    k = 2 * math.pi * np.fft.fftfreq(x.size, d=dx)
    psi = np.fft.ifft(np.exp(-0.5j * k**2 * t) * np.fft.fft(psi0))
    density = od.free_gaussian_density(x, t, x0=x0, sigma0=sigma0, k0=k0)
    assert np.max(np.abs(np.abs(psi) ** 2 - density)) <= 1e-12
    mean, _ = quad(
        lambda y: y * float(od.free_gaussian_density(y, t, x0=x0, sigma0=sigma0, k0=k0)),
        -60.0,
        80.0,
        points=[14.0],
    )
    variance, _ = quad(
        lambda y: (
            (y - 14.0) ** 2 * float(od.free_gaussian_density(y, t, x0=x0, sigma0=sigma0, k0=k0))
        ),
        -60.0,
        80.0,
        points=[14.0],
    )
    assert od.free_gaussian_mean(x0, k0, t) == 14.0
    assert mean == pytest.approx(14.0, abs=1e-10)
    assert math.sqrt(variance) == pytest.approx(od.free_gaussian_width(sigma0, t), rel=1e-10)


@pytest.mark.parametrize("k0", [2.0, 4.0])
def test_periodized_gaussian_density_matches_numpy_fft_on_the_ring(k0: float) -> None:
    x = np.linspace(-40.0, 40.0, 400, endpoint=False)
    dx = x[1] - x[0]
    psi0 = (8 * math.pi) ** -0.25 * np.exp(-((x + 10.0) ** 2) / 16.0 + 1j * k0 * x)
    k = 2 * math.pi * np.fft.fftfreq(x.size, d=dx)
    psi = np.fft.ifft(np.exp(-0.5j * k**2 * 12.0) * np.fft.fft(psi0))
    density = od.periodized_gaussian_density(x, 12.0, period=80.0, x0=-10.0, sigma0=2.0, k0=k0)
    assert math.sqrt(float(np.sum((np.abs(psi) ** 2 - density) ** 2) * dx)) <= 1e-9
    assert float(np.sum(density) * dx) == pytest.approx(1.0, abs=1e-12)


def test_coherent_state_mean_matches_a_hermite_expansion_by_quadrature() -> None:
    x0, omega = 3.0, 1.0

    def ground(x: float) -> float:
        return math.pi**-0.25 * math.exp(-0.5 * (x - x0) ** 2)

    coefficients = [
        quad(
            lambda x, n=n: float(od.harmonic_eigenfunction(n, x, omega)) * ground(x),
            -12.0,
            15.0,
            epsabs=1e-14,
            limit=200,
        )[0]
        for n in range(31)
    ]
    energies = [od.harmonic_energy(n, omega) for n in range(31)]
    grid = np.linspace(-12.0, 15.0, 6001)
    basis = np.array([od.harmonic_eigenfunction(n, grid, omega) for n in range(31)])
    for t in (0.0, 0.7, 2.0, math.pi):
        phases = np.array(
            [c * np.exp(-1j * e * t) for c, e in zip(coefficients, energies, strict=True)]
        )
        density = np.abs(phases @ basis) ** 2
        mean = float(np.trapezoid(grid * density, grid))
        assert mean == pytest.approx(od.coherent_state_mean(x0, omega, t), abs=1e-9)


def test_ring_energy_and_current_of_the_plane_waves() -> None:
    for m in (-3, -1, 0, 2, 3):
        kinetic, _ = quad(lambda x, m=m: 0.5 * m * m / (2 * math.pi), 0.0, 2 * math.pi)
        assert od.ring_energy(m) == pytest.approx(kinetic, rel=1e-14, abs=1e-15)
        x, h = 0.4, 1e-6
        psi = np.exp(1j * m * np.array([x - h, x, x + h])) / math.sqrt(2 * math.pi)
        current = float(np.imag(np.conj(psi[1]) * (psi[2] - psi[0]) / (2 * h)))
        assert od.ring_current(m) == pytest.approx(current, abs=1e-9)
    assert od.ring_current(1) == pytest.approx(1 / (2 * math.pi))


def test_two_level_right_probability_matches_the_superposed_density() -> None:
    c, _ = quad(
        lambda x: float(
            od.harmonic_eigenfunction(0, x, 1.0) * od.harmonic_eigenfunction(1, x, 1.0)
        ),
        0.0,
        np.inf,
    )
    times = np.array([0.0, 0.5, 1.3, 2.9])
    predicted = od.two_level_right_probability(times, delta_e=1.0, c=c)
    for t, value in zip(times, predicted, strict=True):
        right, _ = quad(
            lambda x, t=t: float(
                abs(
                    (
                        od.harmonic_eigenfunction(0, x, 1.0) * np.exp(-0.5j * t)
                        + od.harmonic_eigenfunction(1, x, 1.0) * np.exp(-1.5j * t)
                    )
                    / math.sqrt(2.0)
                )
                ** 2
            ),
            0.0,
            np.inf,
        )
        assert value == pytest.approx(right, abs=1e-10)


@pytest.mark.parametrize(
    "call",
    [
        lambda: od.infinite_well_energy(0, 2.0),
        lambda: od.infinite_well_energy(True, 2.0),
        lambda: od.infinite_well_discrete_energy(1, 2.0, 0.0),
        lambda: od.harmonic_energy(-1, 1.0),
        lambda: od.harmonic_eigenfunction(0, 0.0, -1.0),
        lambda: od.finite_well_levels(float("nan"), 1.0),
        lambda: od.finite_well_outside_probability(10.0, 1.0, 0.5, "even"),
        lambda: od.finite_well_outside_probability(10.0, 1.0, -1.0, "both"),
        lambda: od.double_well_levels(10.0, 1.0, -0.5, 2),
        lambda: od.barrier_transmission(0.0, 1.0, 1.0),
        lambda: od.momentum_averaged_transmission(1.0, 0.0, 1.0, 1.0),
        lambda: od.free_gaussian_width(0.0, 1.0),
        lambda: od.periodized_gaussian_density(0.0, 1.0, period=0.0, x0=0.0, sigma0=1.0, k0=0.0),
        lambda: od.ring_energy(1.5),
        lambda: od.ring_current(False),
        lambda: od.two_level_right_probability(0.0, delta_e=float("inf"), c=0.1),
    ],
)
def test_references_reject_inputs_outside_their_domain(call: Callable[[], object]) -> None:
    with pytest.raises(ValueError):
        call()
```

- [ ] **Step 2: Run the tests and see them fail**

Run: `uv run --locked --no-sync pytest tests/test_one_d_references.py -q`
Expected: collection error `ImportError: cannot import name 'one_dimensional' from 'quviz.physics'`.

- [ ] **Step 3: Implement.** Create `src/quviz/physics/one_dimensional.py`:

```python
"""Closed-form references for the one-dimensional lab (electron atomic units, ħ = mₑ = 1).

Every function here is independent of the numerical solvers: this module never
imports `quviz.solvers.eigen` or `quviz.solvers.propagate`, so a solver result
compared against it is compared against separately derived physics. Lengths
are in bohr, energies in hartree and times in ħ/Eₕ.

Conventions shared with the solvers:

- Harmonic-oscillator eigenfunctions carry the lab's sign convention (the first
  significant value from the left is positive), so `harmonic_eigenfunction` is
  (-1)ⁿ times the textbook normalised Hermite function.
- Wave packets are `exp(-(x - x0)**2 / (4 sigma0**2) + 1j * k0 * x)`, so `sigma0` is
  the standard deviation of |ψ|² and the momentum spread is `1 / (2 sigma0)`.
- The ring has radius 1 (period 2π): `E_m = m²/2` and `j_m = m / 2π`.
"""

from __future__ import annotations

import math
from numbers import Integral, Real
from typing import Final, Literal

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy.integrate import quad
from scipy.optimize import brentq

type FloatArray = NDArray[np.float64]
type ComplexArray = NDArray[np.complex128]

#: Scan points per parity when bracketing double-well roots.
_DOUBLE_WELL_SCAN: Final = 4000


def _integer(name: str, value: object, minimum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, Integral) or int(value) < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}")
    return int(value)


def _signed_integer(name: str, value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, Integral):
        raise ValueError(f"{name} must be an integer")
    return int(value)


def _positive(name: str, value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise ValueError(f"{name} must be a real number")
    number = float(value)
    if not math.isfinite(number) or number <= 0.0:
        raise ValueError(f"{name} must be positive and finite")
    return number


def _finite(name: str, value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise ValueError(f"{name} must be a real number")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"{name} must be finite")
    return number


def infinite_well_energy(n: int, width: float) -> float:
    """Continuum level `n²π² / (2 L²)` of the infinite well of width `L` (n ≥ 1)."""

    level = _integer("n", n, 1)
    length = _positive("width", width)
    return level**2 * math.pi**2 / (2.0 * length**2)


def infinite_well_discrete_energy(n: int, width: float, dx: float) -> float:
    """Exact eigenvalue `(2/dx²) sin²(nπ dx / (2L))` of the three-point Dirichlet matrix."""

    level = _integer("n", n, 1)
    length = _positive("width", width)
    spacing = _positive("dx", dx)
    return 2.0 / spacing**2 * math.sin(level * math.pi * spacing / (2.0 * length)) ** 2


def harmonic_energy(n: int, omega: float) -> float:
    """Oscillator level `ω (n + ½)` (n ≥ 0)."""

    return _positive("omega", omega) * (_integer("n", n, 0) + 0.5)


def harmonic_eigenfunction(n: int, x: ArrayLike, omega: float) -> FloatArray:
    """Normalised oscillator eigenfunction with the lab sign convention.

    Returns `(-1)**n` times the textbook Hermite function, so the first
    significant lobe from the left is positive. The Hermite functions are
    built by the stable three-term recurrence on `ξ = sqrt(ω) x`.
    """

    level = _integer("n", n, 0)
    frequency = _positive("omega", omega)
    xi = math.sqrt(frequency) * np.asarray(x, dtype=np.float64)
    with np.errstate(under="ignore"):
        previous = np.zeros_like(xi)
        current = math.pi**-0.25 * np.exp(-0.5 * xi**2)
        for j in range(level):
            following = math.sqrt(2.0 / (j + 1)) * xi * current - math.sqrt(j / (j + 1)) * previous
            previous, current = current, following
    return np.asarray((-1) ** level * frequency**0.25 * current, dtype=np.float64)


def harmonic_turning_point(n: int, omega: float) -> float:
    """Classical turning point `sqrt((2n + 1) / ω)` where `½ω²x² = ω(n + ½)`."""

    return math.sqrt((2 * _integer("n", n, 0) + 1) / _positive("omega", omega))


def _finite_well_root(z0: float, index: int) -> float:
    lower = index * math.pi / 2.0
    upper = min((index + 1) * math.pi / 2.0, z0)

    def even(z: float) -> float:
        return z * math.sin(z) - math.sqrt(max(z0 * z0 - z * z, 0.0)) * math.cos(z)

    def odd(z: float) -> float:
        return -z * math.cos(z) - math.sqrt(max(z0 * z0 - z * z, 0.0)) * math.sin(z)

    function = even if index % 2 == 0 else odd
    return float(
        brentq(function, lower, upper, xtol=1e-15, rtol=4.0 * np.finfo(float).eps, maxiter=200)
    )


def finite_well_levels(depth: float, half_width: float) -> FloatArray:
    """All bound levels of `V = -depth` on `|x| < half_width` (0 outside), ascending.

    With `z0 = a sqrt(2 V0)` there are `ceil(2 z0 / π)` bound states; the roots of
    `z tan z = sqrt(z0² - z²)` (even) and `-z cot z = sqrt(z0² - z²)` (odd) give
    `E = z² / (2a²) - V0`.
    """

    well_depth = _positive("depth", depth)
    a = _positive("half_width", half_width)
    z0 = a * math.sqrt(2.0 * well_depth)
    count = math.ceil(2.0 * z0 / math.pi)
    roots = [_finite_well_root(z0, index) for index in range(count)]
    return np.asarray([z * z / (2.0 * a * a) - well_depth for z in roots], dtype=np.float64)


def finite_well_outside_probability(
    depth: float, half_width: float, energy: float, parity: Literal["even", "odd"]
) -> float:
    """Probability outside `|x| < a` of the finite-well bound state at `energy`.

    With `k = sqrt(2(E + V0))` and `κ = sqrt(-2E)`, the even state is `cos kx`
    inside and `cos(ka) e^{-κ(|x|-a)}` outside, the odd state the same with sine.
    """

    well_depth = _positive("depth", depth)
    a = _positive("half_width", half_width)
    level = _finite("energy", energy)
    if not -well_depth < level < 0.0:
        raise ValueError("energy must lie strictly between -depth and 0")
    k = math.sqrt(2.0 * (level + well_depth))
    kappa = math.sqrt(-2.0 * level)
    if parity == "even":
        inside = a + math.sin(2.0 * k * a) / (2.0 * k)
        outside = math.cos(k * a) ** 2 / kappa
    elif parity == "odd":
        inside = a - math.sin(2.0 * k * a) / (2.0 * k)
        outside = math.sin(k * a) ** 2 / kappa
    else:
        raise ValueError("parity must be 'even' or 'odd'")
    return outside / (inside + outside)


def _double_well_mismatch(
    energy: ArrayLike,
    depth: float,
    width: float,
    separation: float,
    parity: Literal["even", "odd"],
) -> FloatArray:
    level = np.asarray(energy, dtype=np.float64)
    kappa = np.sqrt(-2.0 * level)
    k = np.sqrt(2.0 * (level + depth))
    half = 0.5 * kappa * separation
    # cosh/sinh(κx) on the barrier, divided by cosh(κb/2) so nothing overflows.
    if parity == "even":
        value, slope = np.ones_like(level), kappa * np.tanh(half)
    else:
        value, slope = np.tanh(half), kappa
    sin_over_k = width * np.sinc(k * width / np.pi)
    outer_value = value * np.cos(k * width) + slope * sin_over_k
    outer_slope = -value * k * np.sin(k * width) + slope * np.cos(k * width)
    return np.asarray(outer_slope + kappa * outer_value, dtype=np.float64)


def double_well_levels(
    depth: float, well_width: float, separation: float, count: int
) -> FloatArray:
    """Lowest `count` bound levels of two wells `V = -depth`, each `well_width` wide, `separation` apart.

    For `x >= 0` the barrier solution is `cosh κx` (even) or `sinh κx` (odd),
    scaled by `1 / cosh(κb/2)`; it is carried through the well and must leave
    with `ψ' + κψ = 0`. Each parity is bracketed on its own scan, so even an
    exponentially small splitting is resolved; the roots are refined by `brentq`.

    Raises:
        ValueError: fewer than `count` bound levels exist.
    """

    well_depth = _positive("depth", depth)
    width = _positive("well_width", well_width)
    gap = _finite("separation", separation)
    if gap < 0.0:
        raise ValueError("separation must be non-negative")
    wanted = _integer("count", count, 1)
    scan = -well_depth + well_depth * (np.arange(_DOUBLE_WELL_SCAN) + 0.5) / _DOUBLE_WELL_SCAN
    levels: list[float] = []
    parities: tuple[Literal["even", "odd"], ...] = ("even", "odd")
    for parity in parities:
        values = _double_well_mismatch(scan, well_depth, width, gap, parity)

        def mismatch(e: float, parity: Literal["even", "odd"] = parity) -> float:
            return float(_double_well_mismatch(e, well_depth, width, gap, parity))

        for j in np.flatnonzero(values[:-1] * values[1:] < 0.0):
            root = brentq(
                mismatch,
                float(scan[j]),
                float(scan[j + 1]),
                xtol=1e-15,
                rtol=4.0 * np.finfo(float).eps,
                maxiter=200,
            )
            levels.append(float(root))
    levels.sort()
    if len(levels) < wanted:
        raise ValueError(f"only {len(levels)} bound levels exist, {wanted} requested")
    return np.asarray(levels[:wanted], dtype=np.float64)


def barrier_transmission(energy: float, height: float, width: float) -> float:
    """Transmission `T(E)` through `V = height` on an interval of length `width`.

    `E < V0`: `1 / (1 + V0² sinh²(κw) / (4E(V0 - E)))`; `E = V0`:
    `1 / (1 + V0 w² / 2)`; `E > V0`: `1 / (1 + V0² sin²(qw) / (4E(E - V0)))`.
    """

    level = _positive("energy", energy)
    barrier = _finite("height", height)
    length = _positive("width", width)
    if barrier == 0.0:
        return 1.0
    if level < barrier:
        kappa = math.sqrt(2.0 * (barrier - level))
        return 1.0 / (
            1.0 + barrier**2 * math.sinh(kappa * length) ** 2 / (4.0 * level * (barrier - level))
        )
    if level == barrier:
        return 1.0 / (1.0 + barrier * length**2 / 2.0)
    q = math.sqrt(2.0 * (level - barrier))
    return 1.0 / (1.0 + barrier**2 * math.sin(q * length) ** 2 / (4.0 * level * (level - barrier)))


def momentum_averaged_transmission(k0: float, sigma_k: float, height: float, width: float) -> float:
    """`∫_0^∞ T(k²/2) g(k) dk` for the Gaussian momentum density `g = N(k0, sigma_k²)`.

    Only `k > 0` contributes: the left-moving components never reach the
    barrier from the left. The integral runs over `k0 ± 12 sigma_k`, clipped at 0.
    """

    centre = _finite("k0", k0)
    spread = _positive("sigma_k", sigma_k)
    lower = max(0.0, centre - 12.0 * spread)
    upper = centre + 12.0 * spread
    if upper <= 0.0:
        return 0.0

    def integrand(k: float) -> float:
        density = math.exp(-0.5 * ((k - centre) / spread) ** 2) / (
            spread * math.sqrt(2.0 * math.pi)
        )
        if k <= 0.0:
            return 0.0
        return barrier_transmission(0.5 * k * k, height, width) * density

    value, _ = quad(integrand, lower, upper, epsabs=1e-14, epsrel=1e-12, limit=400)
    return float(value)


def free_gaussian_mean(x0: float, k0: float, t: float) -> float:
    """`<x>(t) = x0 + k0 t` for a free packet."""

    return _finite("x0", x0) + _finite("k0", k0) * _finite("t", t)


def free_gaussian_width(sigma0: float, t: float) -> float:
    """`sigma(t) = sigma0 sqrt(1 + (t / (2 sigma0²))²)`."""

    spread = _positive("sigma0", sigma0)
    return spread * math.sqrt(1.0 + (_finite("t", t) / (2.0 * spread**2)) ** 2)


def _free_gaussian_amplitude(
    x: FloatArray, t: float, x0: float, sigma0: float, k0: float
) -> ComplexArray:
    tau = t / (2.0 * sigma0**2)
    factor = 1.0 + 1j * tau
    exponent = (
        -((x - x0 - k0 * t) ** 2) / (4.0 * sigma0**2 * factor) + 1j * k0 * x - 0.5j * k0**2 * t
    )
    with np.errstate(under="ignore"):
        amplitude = (2.0 * math.pi * sigma0**2) ** -0.25 * np.exp(exponent) / np.sqrt(factor)
    return np.asarray(amplitude, dtype=np.complex128)


def free_gaussian_density(
    x: ArrayLike, t: float, *, x0: float, sigma0: float, k0: float
) -> FloatArray:
    """`|ψ(x, t)|²` of the free packet: a normal density with mean `x0 + k0 t`, width `sigma(t)`."""

    positions = np.asarray(x, dtype=np.float64)
    mean = free_gaussian_mean(x0, k0, t)
    width = free_gaussian_width(sigma0, t)
    with np.errstate(under="ignore"):
        density = np.exp(-0.5 * ((positions - mean) / width) ** 2) / (
            math.sqrt(2.0 * math.pi) * width
        )
    return np.asarray(density, dtype=np.float64)


def periodized_gaussian_density(
    x: ArrayLike,
    t: float,
    *,
    period: float,
    x0: float,
    sigma0: float,
    k0: float,
    images: int = 3,
) -> FloatArray:
    """`|Σ_j ψ(x + j·period, t)|²` over `j = -images … images`: the free packet on a ring.

    The images are summed as amplitudes, so any overlap between them interferes.
    """

    positions = np.asarray(x, dtype=np.float64)
    length = _positive("period", period)
    count = _integer("images", images, 0)
    time = _finite("t", t)
    centre = _finite("x0", x0)
    spread = _positive("sigma0", sigma0)
    wavenumber = _finite("k0", k0)
    total = np.zeros(positions.shape, dtype=np.complex128)
    for j in range(-count, count + 1):
        total += _free_gaussian_amplitude(positions + j * length, time, centre, spread, wavenumber)
    return np.asarray(np.abs(total) ** 2, dtype=np.float64)


def coherent_state_mean(x0: float, omega: float, t: float) -> float:
    """`<x>(t) = x0 cos ωt` for the displaced oscillator ground state."""

    return _finite("x0", x0) * math.cos(_positive("omega", omega) * _finite("t", t))


def ring_energy(m: int) -> float:
    """`E_m = m²/2` on the ring of radius 1."""

    return 0.5 * _signed_integer("m", m) ** 2


def ring_current(m: int) -> float:
    """`j_m = m / 2π` for `e^{imx} / sqrt(2π)` on the ring of radius 1."""

    return _signed_integer("m", m) / (2.0 * math.pi)


def two_level_right_probability(t: ArrayLike, *, delta_e: float, c: float) -> FloatArray:
    """`P_R(t) = ½ + c cos(ΔE t)` for a two-level superposition of even and odd states."""

    times = np.asarray(t, dtype=np.float64)
    return np.asarray(
        0.5 + _finite("c", c) * np.cos(_finite("delta_e", delta_e) * times), dtype=np.float64
    )
```

- [ ] **Step 4: Document the module.** In `docs/reference/physics-api.md`, insert these lines
  immediately before the line `## Static export` (keep one blank line before it):

```markdown
## One-dimensional closed-form references

::: quviz.physics.one_dimensional

```

  In `tests/test_mkdocs_system.py`, in the `modules` set of
  `test_phase_zero_python_api_reference_covers_public_modules`, replace the line
  `        "quviz.physics.observables",` with:

```python
        "quviz.physics.observables",
        "quviz.physics.one_dimensional",
```

- [ ] **Step 5: Run the tests and see them pass**

Run: `uv run --locked --no-sync --group docs pytest tests/test_one_d_references.py tests/test_mkdocs_system.py -q`
Expected: `62 passed` (52 reference tests, 10 MkDocs system tests), in about 3.5 s.

- [ ] **Step 6: Gates and commit**

```bash
uv run --locked ruff format src/quviz/physics/one_dimensional.py tests/test_one_d_references.py tests/test_mkdocs_system.py
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy
uv run --locked --group docs pytest --cov=quviz --cov-report=term-missing -q
uv run --locked --group docs mkdocs build --strict
git add src/quviz/physics/one_dimensional.py tests/test_one_d_references.py tests/test_mkdocs_system.py docs/reference/physics-api.md
git commit -m "feat(physics): add closed-form 1D references checked against independent integration" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

Expected: `All checks passed!`; no file would be reformatted; `Success: no issues found in 39
source files`; pytest all passed (52 more tests), coverage ≥ 85%; mkdocs `Documentation built`.

---

### Task A3: Potentials and their sampling rules (`quviz.solvers.potentials`)

Complexity: mechanical

**Files:**
- Create: `src/quviz/solvers/potentials.py`
- Test: `tests/test_one_d_potentials.py` (create)
- Modify: `docs/reference/physics-api.md`, `tests/test_mkdocs_system.py`

**Interfaces:**
- Consumes (A1): `quviz.solvers.grid.FloatArray`, `Grid1D`, `DirichletGrid1D`, `PeriodicGrid1D`,
  `grid.coordinates`, `grid.dx`, `grid.is_node(x)`, `DirichletGrid1D.from_spacing`.
- Produces (module `quviz.solvers.potentials`):
  - `HarmonicPotential(omega: float, center: float = 0.0)` (frozen; `omega > 0`, both finite):
    `sampling: ClassVar[Literal["point"]] = "point"`, `asymptotes -> (inf, inf)`,
    `evaluate(x) -> FloatArray`, `sample(grid) -> FloatArray`, `knots() -> None`.
  - `PiecewiseConstantPotential(edges: tuple[float, ...], values: tuple[float, ...])` (frozen;
    edges strictly increasing, `len(values) == len(edges) + 1`, all finite; no edges = constant):
    `sampling: ClassVar[Literal["cell-average"]] = "cell-average"`, `asymptotes -> (values[0],
    values[-1])`, `evaluate(x)` (open region; within `1e-12·max(1, |edge|)` of an edge → mean of
    the two sides), `cell_average(grid)` (exact cell mean, no node check),
    `jumps_on_nodes(grid) -> bool`, `sample(grid)` (cell averages; raises
    `ValueError("跳变不在格点上：x = … bohr 不是网格节点")`), `point_sample(grid)` (one-sided; a jump
    node takes the adjacent value of smaller |V|, the left one on a tie),
    `knots() -> tuple[tuple[float, ...], tuple[float, ...]]` (every edge twice, no box ends).
  - `type Potential1D = HarmonicPotential | PiecewiseConstantPotential`.

- [ ] **Step 1: Write the failing tests.** Create `tests/test_one_d_potentials.py`:

```python
"""Potentials and their grid sampling rules (spec §4.1 potentials.py, §7 item 2)."""

from __future__ import annotations

import math

import numpy as np
import pytest
from scipy.integrate import quad

from quviz.solvers.grid import DirichletGrid1D, PeriodicGrid1D
from quviz.solvers.potentials import HarmonicPotential, PiecewiseConstantPotential


def _finite_well(depth: float = 10.0, half_width: float = 1.0) -> PiecewiseConstantPotential:
    return PiecewiseConstantPotential(edges=(-half_width, half_width), values=(0.0, -depth, 0.0))


def test_harmonic_potential_is_sampled_pointwise() -> None:
    potential = HarmonicPotential(omega=2.0, center=0.5)
    grid = DirichletGrid1D.from_spacing(-3.0, 3.0, 0.25)
    expected = 0.5 * 4.0 * (grid.coordinates - 0.5) ** 2
    assert potential.sample(grid).tolist() == expected.tolist()
    assert potential.evaluate([0.5, 1.5]).tolist() == [0.0, 2.0]
    assert HarmonicPotential.sampling == "point"
    assert potential.asymptotes == (math.inf, math.inf)
    assert potential.knots() is None


@pytest.mark.parametrize(
    ("omega", "center"), [(0.0, 0.0), (-1.0, 0.0), (float("nan"), 0.0), (1.0, float("inf"))]
)
def test_harmonic_potential_rejects_invalid_parameters(omega: float, center: float) -> None:
    with pytest.raises(ValueError):
        HarmonicPotential(omega=omega, center=center)


@pytest.mark.parametrize(
    ("edges", "values"),
    [
        ((1.0, -1.0), (0.0, 1.0, 0.0)),
        ((-1.0, 0.0, 0.0, 1.0), (0.0, -10.0, -10.0, -10.0, 0.0)),
        ((-1.0, 1.0), (0.0, 1.0)),
        ((-1.0, float("nan")), (0.0, 1.0, 0.0)),
        ((-1.0, 1.0), (0.0, float("inf"), 0.0)),
        ((), ()),
    ],
)
def test_piecewise_potential_rejects_invalid_shapes(
    edges: tuple[float, ...], values: tuple[float, ...]
) -> None:
    with pytest.raises(ValueError):
        PiecewiseConstantPotential(edges=edges, values=values)


def test_piecewise_potential_evaluates_open_regions_and_edge_means() -> None:
    potential = _finite_well()
    assert potential.evaluate([-2.0, -1.0, 0.0, 1.0, 2.0]).tolist() == [0.0, -5.0, -10.0, -5.0, 0.0]
    assert PiecewiseConstantPotential.sampling == "cell-average"
    assert potential.asymptotes == (0.0, 0.0)


def test_constant_potential_needs_no_edges() -> None:
    potential = PiecewiseConstantPotential(edges=(), values=(0.0,))
    grid = DirichletGrid1D.from_spacing(-1.0, 1.0, 0.25)
    assert potential.sample(grid).tolist() == [0.0] * 7
    assert potential.knots() == ((), ())


def test_cell_average_is_the_exact_mean_over_each_cell_even_off_node() -> None:
    potential = PiecewiseConstantPotential(edges=(-0.37, 0.21, 0.4), values=(1.0, -3.0, 2.5, 0.0))
    grid = DirichletGrid1D.from_spacing(-1.0, 1.0, 0.1)
    averages = potential.cell_average(grid)
    for x, value in zip(grid.coordinates, averages, strict=True):
        integral, _ = quad(
            lambda y: float(potential.evaluate(y)), x - 0.05, x + 0.05, points=[-0.37, 0.21, 0.4]
        )
        assert value == pytest.approx(integral / 0.1, abs=1e-12)


def test_cell_average_with_jumps_on_nodes_gives_region_values_and_edge_means() -> None:
    potential = _finite_well()
    grid = DirichletGrid1D.from_spacing(-8.0, 8.0, 0.005)
    averages = potential.sample(grid)
    x = grid.coordinates
    jump = np.isclose(np.abs(x), 1.0, rtol=0.0, atol=1e-9)
    assert np.count_nonzero(jump) == 2
    assert averages[jump].tolist() == [-5.0, -5.0]
    inside = (np.abs(x) < 1.0) & ~jump
    outside = (np.abs(x) > 1.0) & ~jump
    assert set(averages[inside].tolist()) == {-10.0}
    assert set(averages[outside].tolist()) == {0.0}


def test_sample_refuses_a_jump_that_is_not_on_a_node() -> None:
    potential = PiecewiseConstantPotential(edges=(-0.375, 0.375), values=(0.0, -10.0, 0.0))
    grid = DirichletGrid1D.from_spacing(-8.0, 8.0, 0.05)
    assert not potential.jumps_on_nodes(grid)
    with pytest.raises(ValueError, match=r"跳变不在格点上：x = -0.375 bohr 不是网格节点"):  # noqa: RUF001
        potential.sample(grid)
    on_node = DirichletGrid1D.from_spacing(-8.0, 8.0, 0.025)
    assert potential.jumps_on_nodes(on_node)
    assert potential.sample(on_node).shape == (on_node.points,)


def test_jumps_on_nodes_also_works_on_periodic_grids() -> None:
    potential = PiecewiseConstantPotential(edges=(-0.5, 0.5), values=(0.0, 1.0, 0.0))
    assert potential.jumps_on_nodes(PeriodicGrid1D.from_spacing(-2.0, 2.0, 0.25))
    assert not potential.jumps_on_nodes(PeriodicGrid1D.from_spacing(-2.0, 2.0, 0.4))


def test_point_sampling_is_the_one_sided_finite_well_rule() -> None:
    potential = _finite_well()
    grid = DirichletGrid1D.from_spacing(-8.0, 8.0, 0.005)
    x = grid.coordinates
    point = potential.point_sample(grid)
    assert point.tolist() == np.where(np.abs(x) < 1.0 - 1e-9, -10.0, 0.0).tolist()
    differs = np.flatnonzero(point != potential.sample(grid))
    assert np.abs(x[differs]).tolist() == pytest.approx([1.0, 1.0], abs=1e-12)


def test_point_sampling_takes_the_smaller_magnitude_side_on_a_jump_node() -> None:
    grid = DirichletGrid1D.from_spacing(-1.0, 1.0, 0.25)
    step_down = PiecewiseConstantPotential(edges=(0.0,), values=(-4.0, 1.0))
    step_up = PiecewiseConstantPotential(edges=(0.0,), values=(3.0, -1.0))
    middle = int(np.argmin(np.abs(grid.coordinates)))
    assert step_down.point_sample(grid)[middle] == 1.0
    assert step_up.point_sample(grid)[middle] == -1.0
    assert step_down.sample(grid)[middle] == -1.5


def test_knots_duplicate_every_edge_and_omit_the_box_ends() -> None:
    potential = PiecewiseConstantPotential(
        edges=(-2.0, -1.0, 1.0, 2.0), values=(0.0, -10.0, 0.0, -10.0, 0.0)
    )
    xs, vs = potential.knots()
    assert xs == (-2.0, -2.0, -1.0, -1.0, 1.0, 1.0, 2.0, 2.0)
    assert vs == (0.0, -10.0, -10.0, 0.0, 0.0, -10.0, -10.0, 0.0)
```

- [ ] **Step 2: Run the tests and see them fail**

Run: `uv run --locked --no-sync pytest tests/test_one_d_potentials.py -q`
Expected: collection error `ModuleNotFoundError: No module named 'quviz.solvers.potentials'`.

- [ ] **Step 3: Implement.** Create `src/quviz/solvers/potentials.py`:

```python
"""Potentials for the 1D solvers, each with an explicit rule for putting it on a grid.

- `HarmonicPotential` is smooth and sampled pointwise (`sampling = "point"`).
- `PiecewiseConstantPotential` is sampled by exact cell averages
  (`sampling = "cell-average"`): node `x_j` gets the mean of V over
  `[x_j - dx/2, x_j + dx/2]`. `sample` insists that every jump lies on a grid
  node, where the average is the mean of the two sides. Off-node jumps are
  refused because the O(dx²) error constant then depends on where the jump sits
  inside its cell and changes sign as the grid is halved, which destroys the
  observed order and the Richardson estimate. `cell_average` itself has no node
  check, so the off-node behaviour can still be measured.
- `point_sample` is the one-sided pointwise sampling kept for the teaching
  comparison: the open-region value everywhere, and on a jump node the adjacent
  value of smaller |V| (for a finite well, `np.where(abs(x) < a, -V0, 0)`). It
  differs from the cell average only on jump nodes and converges at first order.

Every potential reports its two asymptotic values (`asymptotes`), used to tell
bound states from box states, and `knots()` gives the exact vertical steps of a
piecewise-constant potential for drawing (`None` for a smooth one).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from itertools import pairwise
from numbers import Real
from typing import ClassVar, Final, Literal

import numpy as np
from numpy.typing import ArrayLike

from .grid import FloatArray, Grid1D

#: `evaluate` treats a position within this relative distance of an edge as on it.
_EDGE_TOLERANCE: Final = 1e-12
#: Cell-overlap fractions within this of 0, 1/2 or 1 are snapped to them.
_FRACTION_TOLERANCE: Final = 1e-9


def _finite(name: str, value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise ValueError(f"{name} must be a real number")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"{name} must be finite")
    return number


@dataclass(frozen=True, slots=True)
class HarmonicPotential:
    """`V(x) = ½ ω² (x - center)²`, sampled pointwise."""

    omega: float
    center: float = 0.0
    sampling: ClassVar[Literal["point"]] = "point"

    def __post_init__(self) -> None:
        omega = _finite("omega", self.omega)
        if omega <= 0.0:
            raise ValueError("omega must be positive")
        object.__setattr__(self, "omega", omega)
        object.__setattr__(self, "center", _finite("center", self.center))

    @property
    def asymptotes(self) -> tuple[float, float]:
        return (math.inf, math.inf)

    def evaluate(self, x: ArrayLike) -> FloatArray:
        positions = np.asarray(x, dtype=np.float64)
        return np.asarray(0.5 * self.omega**2 * (positions - self.center) ** 2, dtype=np.float64)

    def sample(self, grid: Grid1D) -> FloatArray:
        return self.evaluate(grid.coordinates)

    def knots(self) -> None:
        return None


@dataclass(frozen=True, slots=True)
class PiecewiseConstantPotential:
    """`values[r]` on region r, where the regions are cut by the strictly increasing `edges`.

    `values[0]` holds left of `edges[0]` and `values[-1]` right of `edges[-1]`;
    with no edges the potential is the constant `values[0]`.
    """

    edges: tuple[float, ...]
    values: tuple[float, ...]
    sampling: ClassVar[Literal["cell-average"]] = "cell-average"

    def __post_init__(self) -> None:
        edges = tuple(_finite("edges", edge) for edge in self.edges)
        values = tuple(_finite("values", value) for value in self.values)
        if any(right <= left for left, right in pairwise(edges)):
            raise ValueError("edges must be strictly increasing")
        if len(values) != len(edges) + 1:
            raise ValueError("values must have exactly one more entry than edges")
        object.__setattr__(self, "edges", edges)
        object.__setattr__(self, "values", values)

    @property
    def asymptotes(self) -> tuple[float, float]:
        return (self.values[0], self.values[-1])

    def _open_region_values(self, positions: FloatArray) -> FloatArray:
        index = np.searchsorted(np.asarray(self.edges, dtype=np.float64), positions, side="right")
        return np.asarray(np.asarray(self.values, dtype=np.float64)[index], dtype=np.float64)

    def evaluate(self, x: ArrayLike) -> FloatArray:
        """Open-region value; a position on an edge gets the mean of the two sides."""

        positions = np.asarray(x, dtype=np.float64)
        result = self._open_region_values(positions)
        for k, edge in enumerate(self.edges):
            on_edge = np.abs(positions - edge) <= _EDGE_TOLERANCE * max(1.0, abs(edge))
            mean = 0.5 * self.values[k] + 0.5 * self.values[k + 1]
            result = np.where(on_edge, mean, result)
        return np.asarray(result, dtype=np.float64)

    def cell_average(self, grid: Grid1D) -> FloatArray:
        """Exact mean of V over `[x_j - dx/2, x_j + dx/2]` at every unknown; no node check."""

        x = grid.coordinates
        half = 0.5 * grid.dx
        bounds = (-math.inf, *self.edges, math.inf)
        result = np.zeros_like(x)
        for region, value in enumerate(self.values):
            overlap = np.minimum(x + half, bounds[region + 1]) - np.maximum(
                x - half, bounds[region]
            )
            fraction = np.clip(overlap / grid.dx, 0.0, 1.0)
            fraction = np.where(fraction <= _FRACTION_TOLERANCE, 0.0, fraction)
            fraction = np.where(fraction >= 1.0 - _FRACTION_TOLERANCE, 1.0, fraction)
            fraction = np.where(np.abs(fraction - 0.5) <= _FRACTION_TOLERANCE, 0.5, fraction)
            result = result + value * fraction
        return np.asarray(result, dtype=np.float64)

    def jumps_on_nodes(self, grid: Grid1D) -> bool:
        return all(grid.is_node(edge) for edge in self.edges)

    def sample(self, grid: Grid1D) -> FloatArray:
        """Cell averages, after checking that every jump lies on a grid node.

        Raises:
            ValueError: an edge is not a node of `grid`.
        """

        for edge in self.edges:
            if not grid.is_node(edge):
                raise ValueError(f"跳变不在格点上：x = {edge:g} bohr 不是网格节点")  # noqa: RUF001
        return self.cell_average(grid)

    def point_sample(self, grid: Grid1D) -> FloatArray:
        """One-sided pointwise sampling: a node on an edge takes the side of smaller |V|."""

        x = grid.coordinates
        result = self._open_region_values(x)
        tolerance = 1e-9 * grid.dx
        for k, edge in enumerate(self.edges):
            left, right = self.values[k], self.values[k + 1]
            chosen = left if abs(left) <= abs(right) else right
            result = np.where(np.abs(x - edge) <= tolerance, chosen, result)
        return np.asarray(result, dtype=np.float64)

    def knots(self) -> tuple[tuple[float, ...], tuple[float, ...]]:
        """Vertical steps `(x, V)`: every edge twice, with the values on its two sides."""

        xs = tuple(edge for edge in self.edges for _ in range(2))
        vs = tuple(
            value for k in range(len(self.edges)) for value in (self.values[k], self.values[k + 1])
        )
        return xs, vs


type Potential1D = HarmonicPotential | PiecewiseConstantPotential
```

- [ ] **Step 4: Document the module.** In `docs/reference/physics-api.md`, insert these lines
  immediately before the line `## Static export`:

```markdown
## One-dimensional potentials

::: quviz.solvers.potentials

```

  In `tests/test_mkdocs_system.py`, in the same `modules` set, replace the line
  `        "quviz.solvers.grid",` with:

```python
        "quviz.solvers.grid",
        "quviz.solvers.potentials",
```

- [ ] **Step 5: Run the tests and see them pass**

Run: `uv run --locked --no-sync --group docs pytest tests/test_one_d_potentials.py tests/test_mkdocs_system.py -q`
Expected: `30 passed` (20 potential tests, 10 MkDocs system tests).

- [ ] **Step 6: Gates and commit**

```bash
uv run --locked ruff format src/quviz/solvers/potentials.py tests/test_one_d_potentials.py tests/test_mkdocs_system.py
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy
uv run --locked --group docs pytest --cov=quviz --cov-report=term-missing -q
uv run --locked --group docs mkdocs build --strict
git add src/quviz/solvers/potentials.py tests/test_one_d_potentials.py tests/test_mkdocs_system.py docs/reference/physics-api.md
git commit -m "feat(solvers): add 1D potentials with exact on-node cell averages and one-sided point sampling" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

Expected: `All checks passed!`; no file would be reformatted; `Success: no issues found in 40
source files`; pytest all passed (20 more tests), coverage ≥ 85%; mkdocs `Documentation built`.

---

### Task A4: Dirichlet bound states, naming, sign convention and region weights (`quviz.solvers.eigen`)

Complexity: integration

**Files:**
- Create: `src/quviz/solvers/eigen.py`
- Test: `tests/test_one_d_eigen.py` (create)
- Modify: `docs/reference/physics-api.md`, `tests/test_mkdocs_system.py`

**Interfaces:**
- Consumes (A1–A3): `DirichletGrid1D` (`dx`, `points`, `coordinates`, `from_spacing`),
  `PeriodicGrid1D`, `Grid1D`, `FloatArray`, `ComplexArray`; `HarmonicPotential`,
  `PiecewiseConstantPotential` (`sample`, `cell_average`, `asymptotes`) in tests;
  `quviz.physics.one_dimensional` in tests only; `quviz.errors.ScientificComputationError`.
- Produces (module `quviz.solvers.eigen`):
  - `NEAR_DEGENERATE_GAP_HARTREE: Final = 1e-8`, `NODE_FLOOR: Final = 1e-9`.
  - `@dataclass(frozen=True, slots=True, eq=False) class BoundStates`: `energies: FloatArray`
    `(k,)` ascending; `states: FloatArray` `(k, points)` with `grid.norm == 1` and the sign
    convention; `nodes: tuple[int, ...] == tuple(range(k))`.
  - `dirichlet_bound_states(grid: DirichletGrid1D, potential: FloatArray, count: int) -> BoundStates`
    (`eigh_tridiagonal(d, e, select="i", select_range=(0, count - 1), tol=np.finfo(float).tiny)`;
    `ValueError` if `count > grid.points` (`请求 … 个能级，但网格只有 … 个未知量`), a wrong shape or
    a non-finite V;
    `ScientificComputationError` on a gap `< 1e-8` Ha (message contains `近简并`) or a node count
    that differs from the index (message contains `节点`)).
  - `count_nodes(psi, *, floor: float = NODE_FLOOR) -> int`,
    `apply_sign_convention(psi, *, floor: float = NODE_FLOOR)` (real in → real out, complex in →
    complex out), `operator_norm_1(grid: DirichletGrid1D, potential) -> float`.
  - `region_weights(grid: Grid1D, lower: float, upper: float) -> FloatArray`
    (`|[x_i - dx/2, x_i + dx/2] ∩ [lower, upper]| / dx`; a cut on a node gives ½; ±inf allowed;
    `ValueError` unless `lower < upper`).
  - Private helpers later tasks rely on: `_count(count, maximum) -> int`,
    `_potential_array(grid, potential) -> FloatArray`,
    `_tridiagonal(grid, values) -> tuple[FloatArray, FloatArray]`, `_TINY`.

- [ ] **Step 1: Write the failing tests.** Create `tests/test_one_d_eigen.py`:

```python
"""Stationary 1D states: spectrum, naming, convergence evidence and the ring (spec §7 item 3)."""

from __future__ import annotations

import math

import numpy as np
import pytest
from scipy.integrate import quad

from quviz.errors import ScientificComputationError
from quviz.physics import one_dimensional as od
from quviz.solvers import eigen
from quviz.solvers.eigen import (
    NEAR_DEGENERATE_GAP_HARTREE,
    NODE_FLOOR,
    apply_sign_convention,
    count_nodes,
    dirichlet_bound_states,
    operator_norm_1,
    region_weights,
)
from quviz.solvers.grid import DirichletGrid1D, PeriodicGrid1D
from quviz.solvers.potentials import HarmonicPotential, PiecewiseConstantPotential

FINITE_WELL = PiecewiseConstantPotential(edges=(-1.0, 1.0), values=(0.0, -10.0, 0.0))


@pytest.mark.parametrize("dx", [0.25, 0.125, 0.0625, 0.03125, 0.015625, 0.0078125])
def test_infinite_well_matches_the_discrete_exact_spectrum(dx: float) -> None:
    grid = DirichletGrid1D.from_spacing(-1.0, 1.0, dx)
    count = min(8, grid.points)
    states = dirichlet_bound_states(grid, np.zeros(grid.points), count)
    exact = np.array([od.infinite_well_discrete_energy(n + 1, 2.0, dx) for n in range(count)])
    assert np.max(np.abs(states.energies - exact) / exact) <= 1e-12
    assert states.energies.max() <= 2.0 / dx**2


def test_infinite_well_error_against_the_continuum_is_second_order_and_negative() -> None:
    errors = []
    for dx in (0.25, 0.125, 0.0625, 0.03125, 0.015625):
        grid = DirichletGrid1D.from_spacing(-1.0, 1.0, dx)
        ground = dirichlet_bound_states(grid, np.zeros(grid.points), 1).energies[0]
        continuum = od.infinite_well_energy(1, 2.0)
        errors.append((ground - continuum) / continuum)
    assert round(errors[0], 6) == -0.012785
    assert round(errors[-1], 8) == -5.02e-05
    assert all(error < 0.0 for error in errors)


def test_dirichlet_states_are_orthonormal_named_by_nodes_and_signed() -> None:
    grid = DirichletGrid1D.from_spacing(-10.0, 10.0, 0.02)
    states = dirichlet_bound_states(grid, HarmonicPotential(1.0).sample(grid), 12)
    assert states.nodes == tuple(range(12))
    assert [count_nodes(state) for state in states.states] == list(range(12))
    gram = np.array([[grid.inner_product(a, b).real for b in states.states] for a in states.states])
    assert np.max(np.abs(gram - np.eye(12))) <= 1e-12
    for n in range(4):
        hermite = od.harmonic_eigenfunction(n, grid.coordinates, 1.0)
        assert np.max(np.abs(states.states[n] - hermite)) <= 2e-4
    assert states.energies == pytest.approx(np.arange(12) + 0.5, abs=5e-3)


def test_count_nodes_ignores_values_below_the_floor() -> None:
    assert count_nodes(np.array([1.0, -1.0, 1.0])) == 2
    assert count_nodes(np.array([1.0, -1e-12, 1.0])) == 0
    assert count_nodes(np.array([1.0, -1e-12, 1.0]), floor=1e-13) == 2
    assert count_nodes(np.zeros(4)) == 0
    assert NODE_FLOOR == 1e-9
    with pytest.raises(ValueError, match="real"):
        count_nodes(np.array([1.0 + 1j, 1.0]))


def test_sign_convention_makes_the_first_significant_value_real_and_positive() -> None:
    real = apply_sign_convention(np.array([-1e-12, -2.0, 1.0]))
    assert real.tolist() == [1e-12, 2.0, -1.0]
    complex_state = apply_sign_convention(np.array([0.0, 1j, 1.0 + 0.0j]))
    assert complex_state == pytest.approx(np.array([0.0, 1.0, -1j]))
    assert apply_sign_convention(np.zeros(3)).tolist() == [0.0, 0.0, 0.0]


def test_operator_norm_is_the_largest_column_sum_of_the_tridiagonal_hamiltonian() -> None:
    grid = DirichletGrid1D(0.0, 4.0, 3)
    potential = np.array([0.5, -3.0, 2.0])
    dense = np.diag(1.0 + potential) + np.diag([-0.5, -0.5], 1) + np.diag([-0.5, -0.5], -1)
    assert operator_norm_1(grid, potential) == pytest.approx(np.abs(dense).sum(axis=0).max())


def test_count_larger_than_the_grid_is_refused() -> None:
    grid = DirichletGrid1D.from_spacing(-1.0, 1.0, 0.25)
    with pytest.raises(ValueError, match="网格只有 7 个未知量"):
        dirichlet_bound_states(grid, np.zeros(grid.points), 8)
    with pytest.raises(ValueError, match="positive integer"):
        dirichlet_bound_states(grid, np.zeros(grid.points), 0)
    with pytest.raises(ValueError, match="shape"):
        dirichlet_bound_states(grid, np.zeros(3), 1)
    with pytest.raises(ValueError, match="finite"):
        dirichlet_bound_states(grid, np.full(grid.points, np.nan), 1)


def test_near_degenerate_levels_are_refused_rather_than_named_by_index() -> None:
    wells = PiecewiseConstantPotential(
        edges=(-3.5, -2.5, 2.5, 3.5), values=(0.0, -10.0, 0.0, -10.0, 0.0)
    )
    grid = DirichletGrid1D.from_spacing(-8.0, 8.0, 0.01)
    assert NEAR_DEGENERATE_GAP_HARTREE == 1e-8
    with pytest.raises(ScientificComputationError, match="近简并"):
        dirichlet_bound_states(grid, wells.sample(grid), 2)
    closer = PiecewiseConstantPotential(
        edges=(-2.0, -1.0, 1.0, 2.0), values=(0.0, -10.0, 0.0, -10.0, 0.0)
    )
    split = dirichlet_bound_states(grid, closer.sample(grid), 2)
    assert split.energies[1] - split.energies[0] > NEAR_DEGENERATE_GAP_HARTREE


def test_a_node_count_that_disagrees_with_the_energy_order_is_refused(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    grid = DirichletGrid1D.from_spacing(-1.0, 1.0, 0.125)
    monkeypatch.setattr(eigen, "count_nodes", lambda psi, floor=NODE_FLOOR: 0)
    with pytest.raises(ScientificComputationError, match="节点"):
        dirichlet_bound_states(grid, np.zeros(grid.points), 2)


def test_region_weights_are_cell_overlaps_with_half_weight_on_a_node_cut() -> None:
    grid = DirichletGrid1D.from_spacing(-1.0, 1.0, 0.25)
    assert region_weights(grid, 0.0, math.inf).tolist() == [0, 0, 0, 0.5, 1, 1, 1]
    assert region_weights(grid, -math.inf, -0.3).tolist() == pytest.approx([1, 1, 0.3, 0, 0, 0, 0])
    assert region_weights(grid, -0.1, 0.1).tolist() == pytest.approx([0, 0, 0, 0.8, 0, 0, 0])
    ring = PeriodicGrid1D(0.0, 2.0, 8)
    assert region_weights(ring, 0.5, 1.0).tolist() == [0, 0, 0.5, 1, 0.5, 0, 0, 0]
    with pytest.raises(ValueError, match="lower < upper"):
        region_weights(grid, 0.5, 0.5)
    with pytest.raises(ValueError, match="lower < upper"):
        region_weights(grid, math.nan, 0.5)


@pytest.mark.parametrize("n", [1, 2])
def test_forbidden_probability_with_overlap_weights_matches_the_closed_form(n: int) -> None:
    grid = DirichletGrid1D.from_spacing(-10.0, 10.0, 0.02)
    state = dirichlet_bound_states(grid, HarmonicPotential(1.0).sample(grid), n + 1).states[n]
    turning = od.harmonic_turning_point(n, 1.0)
    outside = 1.0 - region_weights(grid, -turning, turning)
    probability = float(outside @ state**2) * grid.dx
    exact = (
        2.0 * quad(lambda x: float(od.harmonic_eigenfunction(n, x, 1.0)) ** 2, turning, np.inf)[0]
    )
    assert probability == pytest.approx(exact, abs=5e-4)


def test_ground_state_forbidden_probability_is_erfc_one() -> None:
    grid = DirichletGrid1D.from_spacing(-10.0, 10.0, 0.02)
    state = dirichlet_bound_states(grid, HarmonicPotential(1.0).sample(grid), 1).states[0]
    outside = 1.0 - region_weights(grid, -1.0, 1.0)
    assert round(float(outside @ state**2) * grid.dx, 4) == 0.1573


def test_off_node_jump_error_constant_changes_sign_with_the_jump_position() -> None:
    exact = float(od.finite_well_levels(10.0, 1.0)[0])
    constants = {}
    for theta in (0.0, 0.25, 0.5, 0.75):
        shift = theta * 0.02
        grid = DirichletGrid1D.from_spacing(-8.0 - shift, 8.0 - shift, 0.02)
        ground = dirichlet_bound_states(grid, FINITE_WELL.cell_average(grid), 1).energies[0]
        constants[theta] = (ground - exact) / 0.02**2
    assert constants[0.0] == pytest.approx(0.62, abs=0.02)
    assert constants[0.5] == pytest.approx(-0.80, abs=0.02)
    assert constants[0.25] == pytest.approx(constants[0.75], abs=1e-3)
    assert min(constants.values()) >= -0.82
    assert max(constants.values()) <= 0.64


def test_bound_and_box_levels_split_at_the_lower_asymptote() -> None:
    grid = DirichletGrid1D.from_spacing(-8.0, 8.0, 0.005)
    levels = dirichlet_bound_states(grid, FINITE_WELL.sample(grid), 6).energies
    threshold = min(FINITE_WELL.asymptotes)
    assert [bool(e > threshold) for e in levels] == [False, False, False, True, True, True]
    oscillator = HarmonicPotential(1.0)
    small_box = DirichletGrid1D.from_spacing(-3.0, 3.0, 0.1)
    energies = dirichlet_bound_states(small_box, oscillator.sample(small_box), 12).energies
    assert not any(e > min(oscillator.asymptotes) for e in energies)
```

- [ ] **Step 2: Run the tests and see them fail**

Run: `uv run --locked --no-sync pytest tests/test_one_d_eigen.py -q`
Expected: collection error `ImportError: cannot import name 'eigen' from 'quviz.solvers'`.

- [ ] **Step 3: Implement.** Create `src/quviz/solvers/eigen.py`:

```python
"""Stationary states of the 1D Schrödinger equation and the evidence that goes with them.

The Hamiltonian is `H = -½ d²/dx² + V` on a grid from `quviz.solvers.grid`, in
electron atomic units.

- `dirichlet_bound_states` diagonalises the tridiagonal Dirichlet matrix with
  `scipy.linalg.eigh_tridiagonal(select="i", tol=np.finfo(float).tiny)`: the
  explicit tolerance makes each eigenvalue accurate to about `eps * ||H||` (the
  default bisection tolerance is coarse enough to fake a convergence order on a
  fine grid). A 1D Dirichlet spectrum is non-degenerate, so a level is named by
  its energy order, which must equal its node count (Sturm); a gap below
  `NEAR_DEGENERATE_GAP_HARTREE` is refused rather than named by eigenvector index.
- Sign convention: the first value from the left with `|ψ| > NODE_FLOOR * max|ψ|`
  is real and positive. For the oscillator this makes ψₙ = (-1)ⁿ times the Hermite function.
- `region_weights` gives the cell-overlap weights used for every region probability.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from numbers import Integral
from typing import Final, overload

import numpy as np
from numpy.typing import ArrayLike
from scipy.linalg import eigh_tridiagonal

from quviz.errors import ScientificComputationError

from .grid import ComplexArray, DirichletGrid1D, FloatArray, Grid1D

NEAR_DEGENERATE_GAP_HARTREE: Final = 1e-8
NODE_FLOOR: Final = 1e-9
_TINY: Final = float(np.finfo(np.float64).tiny)
#: Snap cell-overlap fractions within this of 0, 1/2 or 1.
_FRACTION_TOLERANCE: Final = 1e-9


def _count(count: object, maximum: int) -> int:
    if isinstance(count, bool) or not isinstance(count, Integral) or int(count) < 1:
        raise ValueError("count must be a positive integer")
    if int(count) > maximum:
        raise ValueError(f"请求 {int(count)} 个能级，但网格只有 {maximum} 个未知量")  # noqa: RUF001
    return int(count)


def _potential_array(grid: Grid1D, potential: ArrayLike) -> FloatArray:
    values = np.asarray(potential, dtype=np.float64)
    if values.shape != (grid.points,):
        raise ValueError(f"potential must have shape ({grid.points},)")
    if not np.all(np.isfinite(values)):
        raise ValueError("potential must be finite")
    return values


def count_nodes(psi: ArrayLike, *, floor: float = NODE_FLOOR) -> int:
    """Sign changes among the entries with `|ψ| > floor * max|ψ|` (a real array)."""

    values = np.asarray(psi)
    if np.iscomplexobj(values):
        raise ValueError("count_nodes needs a real array")
    magnitude = np.abs(values)
    peak = float(magnitude.max()) if magnitude.size else 0.0
    if peak == 0.0:
        return 0
    signs = np.sign(values[magnitude > floor * peak])
    return int(np.count_nonzero(signs[1:] != signs[:-1]))


@overload
def apply_sign_convention(psi: FloatArray, *, floor: float = NODE_FLOOR) -> FloatArray: ...
@overload
def apply_sign_convention(psi: ComplexArray, *, floor: float = NODE_FLOOR) -> ComplexArray: ...
def apply_sign_convention(
    psi: FloatArray | ComplexArray, *, floor: float = NODE_FLOOR
) -> FloatArray | ComplexArray:
    """Return ψ rotated so its first entry with `|ψ| > floor * max|ψ|` is real and positive."""

    magnitude = np.abs(psi)
    peak = float(magnitude.max()) if magnitude.size else 0.0
    if peak == 0.0:
        return psi.copy()
    first = psi[int(np.argmax(magnitude > floor * peak))]
    if np.iscomplexobj(psi):
        return np.asarray(psi * (abs(first) / first), dtype=np.complex128)
    return np.asarray(psi if first > 0 else -psi, dtype=np.float64)


def operator_norm_1(grid: DirichletGrid1D, potential: ArrayLike) -> float:
    """`||H||_1` (largest column sum) of the tridiagonal Dirichlet `H = -½Δ + V`."""

    values = _potential_array(grid, potential)
    inverse = 1.0 / grid.dx**2
    columns = np.abs(inverse + values) + inverse
    columns[0] -= 0.5 * inverse
    columns[-1] -= 0.5 * inverse
    return float(columns.max())


def _tridiagonal(grid: DirichletGrid1D, values: FloatArray) -> tuple[FloatArray, FloatArray]:
    inverse = 1.0 / grid.dx**2
    return inverse + values, np.full(grid.points - 1, -0.5 * inverse, dtype=np.float64)


@dataclass(frozen=True, slots=True, eq=False)
class BoundStates:
    """The lowest `k` Dirichlet eigenstates: ascending energies, unit grid norm, sign convention."""

    energies: FloatArray
    states: FloatArray
    nodes: tuple[int, ...]


def dirichlet_bound_states(grid: DirichletGrid1D, potential: FloatArray, count: int) -> BoundStates:
    """Lowest `count` eigenstates of the Dirichlet Hamiltonian on `grid`.

    Raises:
        ValueError: `count` exceeds the number of unknowns, or the potential has
            the wrong shape or a non-finite value.
        ScientificComputationError: two returned levels are closer than
            `NEAR_DEGENERATE_GAP_HARTREE`, or a level's node count differs from
            its energy order.
    """

    wanted = _count(count, grid.points)
    diagonal, off = _tridiagonal(grid, _potential_array(grid, potential))
    energies, vectors = eigh_tridiagonal(
        diagonal, off, select="i", select_range=(0, wanted - 1), tol=_TINY
    )
    gaps = np.diff(energies)
    if gaps.size and float(gaps.min()) < NEAR_DEGENERATE_GAP_HARTREE:
        index = int(np.argmin(gaps))
        raise ScientificComputationError(
            f"第 {index} 与第 {index + 1} 个能级的间隙 {float(gaps[index]):.3e} Ha "
            f"小于 {NEAR_DEGENERATE_GAP_HARTREE:g} Ha：近简并的态不能按能量序号命名"  # noqa: RUF001
        )
    scale = 1.0 / math.sqrt(grid.dx)
    states = np.empty((wanted, grid.points), dtype=np.float64)
    for index in range(wanted):
        state = apply_sign_convention(np.asarray(vectors[:, index] * scale, dtype=np.float64))
        nodes = count_nodes(state)
        if nodes != index:
            raise ScientificComputationError(
                f"第 {index} 个能级有 {nodes} 个节点，与能量序号不符"  # noqa: RUF001
            )
        states[index] = state
    return BoundStates(
        energies=np.asarray(energies, dtype=np.float64),
        states=states,
        nodes=tuple(range(wanted)),
    )


def region_weights(grid: Grid1D, lower: float, upper: float) -> FloatArray:
    """Cell-overlap weights `|[x_i - dx/2, x_i + dx/2] ∩ [lower, upper]| / dx` on the unknowns.

    A cut exactly on a node gives that node the weight ½; `lower` may be `-inf`
    and `upper` `+inf`.

    Raises:
        ValueError: a bound is NaN or `lower >= upper`.
    """

    low, high = float(lower), float(upper)
    if math.isnan(low) or math.isnan(high) or low >= high:
        raise ValueError("region bounds must satisfy lower < upper")
    x = grid.coordinates
    half = 0.5 * grid.dx
    overlap = np.minimum(x + half, high) - np.maximum(x - half, low)
    fraction = np.clip(overlap / grid.dx, 0.0, 1.0)
    fraction = np.where(fraction <= _FRACTION_TOLERANCE, 0.0, fraction)
    fraction = np.where(fraction >= 1.0 - _FRACTION_TOLERANCE, 1.0, fraction)
    fraction = np.where(np.abs(fraction - 0.5) <= _FRACTION_TOLERANCE, 0.5, fraction)
    return np.asarray(fraction, dtype=np.float64)
```

- [ ] **Step 4: Document the module.** In `docs/reference/physics-api.md`, insert these lines
  immediately before the line `## Static export`:

```markdown
## One-dimensional stationary states

::: quviz.solvers.eigen

```

  In `tests/test_mkdocs_system.py`, in the same `modules` set, replace the line
  `        "quviz.solvers.grid",` with:

```python
        "quviz.solvers.eigen",
        "quviz.solvers.grid",
```

- [ ] **Step 5: Run the tests and see them pass**

Run: `uv run --locked --no-sync --group docs pytest tests/test_one_d_eigen.py tests/test_mkdocs_system.py -q`
Expected: `30 passed` (20 eigen tests, 10 MkDocs system tests). What they pin: the infinite-well
spectrum equals `(2/dx²) sin²(nπdx/2L)` to ≤ 1e-12 relative at all six live Δx; the continuum
error `-1.2785e-2 … -5.02e-5`; node count = index and the (−1)ⁿ Hermite sign; the
near-degenerate refusal (double well depth 10, sep 5: gap 7.15e-9 Ha); forbidden probabilities
with overlap weights (harmonic box 10, Δx 0.02, n = 1, 2 within 5e-4; n = 0 rounds to 0.1573);
the off-node error constant C(θ) = +0.62 at θ = 0 and −0.80 at θ = ½ (±0.02); the bound/box split
at `min(potential.asymptotes)`.

- [ ] **Step 6: Gates and commit**

```bash
uv run --locked ruff format src/quviz/solvers/eigen.py tests/test_one_d_eigen.py tests/test_mkdocs_system.py
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy
uv run --locked --group docs pytest --cov=quviz --cov-report=term-missing -q
uv run --locked --group docs mkdocs build --strict
git add src/quviz/solvers/eigen.py tests/test_one_d_eigen.py tests/test_mkdocs_system.py docs/reference/physics-api.md
git commit -m "feat(solvers): solve 1D Dirichlet bound states named by node count, with overlap region weights" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

Expected: `All checks passed!`; no file would be reformatted; `Success: no issues found in 41
source files`; pytest all passed (20 more tests), coverage ≥ 85%; mkdocs `Documentation built`.

---

### Task A5: Richardson ladder and additive box estimate (`refine`, `box_error_estimate`)

Complexity: integration

**Files:**
- Modify: `src/quviz/solvers/eigen.py` (docstring bullet, one import line, append a block)
- Test: `tests/test_one_d_eigen.py` (append)
- Modify: `docs/reference/quality-gates.md` (the `报告盒长和网格收敛` bullet)

**Interfaces:**
- Consumes (A1, A3, A4): `DirichletGrid1D.from_spacing`, `Potential1D`, `PiecewiseConstantPotential`
  (`sample`, `point_sample`), `operator_norm_1`, `_count`, `_tridiagonal`, `_TINY`.
- Produces (module `quviz.solvers.eigen`):
  - `@dataclass(frozen=True, slots=True, eq=False) class Refinement`:
    `dx: tuple[float, float, float]` = `(dx, dx/2, dx/4)`; `energies: FloatArray` `(3, k)`;
    `richardson: FloatArray` `(k,)` = `E(dx/2) + (E(dx/2) - E(dx))/3`;
    `grid_error_estimate: FloatArray` `(k,)` = `E(dx) - richardson`;
    `observed_order: tuple[float | None, ...]` = `log2((E(dx)-E(dx/2))/(E(dx/2)-E(dx/4)))`, `None`
    unless `|E(dx/2)-E(dx/4)| > max(1e-9, 100·eps·||H_{dx/4}||_1)` and the two differences have
    the same sign.
  - `refine(potential: Potential1D, x_min: float, x_max: float, dx: float, count: int, *, point: bool = False) -> Refinement`
    (grids from `from_spacing`, `sample` or `point_sample`; `ValueError` for `point=True` on a
    harmonic potential, a spacing that does not divide the box, an off-node jump, or `count`
    above the unknowns of the coarsest grid).
  - `@dataclass(frozen=True, slots=True, eq=False) class BoxEstimate`: `x_min_doubled`,
    `x_max_doubled` (`[c - L, c + L]`), `estimate: FloatArray` `(k,)` = `E_R(X) - E_R(2X)`,
    `below_precision: tuple[bool, ...]` (`|estimate| < 100·eps·max ||H||_1` over the four grids).
  - `box_error_estimate(potential: Potential1D, x_min: float, x_max: float, dx: float, count: int, refinement: Refinement) -> BoxEstimate`
    (`ValueError` if `refinement` has another `dx` or `count`).
  - Private: `_ladder_energies(potential, x_min, x_max, dx, count, *, point) -> tuple[FloatArray, float]`
    (the test monkeypatches it by this name).

- [ ] **Step 1: Write the failing tests.** Append this to the end of `tests/test_one_d_eigen.py`,
  separated from the last test by two blank lines:

```python
def test_richardson_value_grid_estimate_and_order_follow_their_formulas(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Level 0 converges at order 2; level 1 has an unresolved finest difference
    # (below 1e-9 Ha); level 2 changes direction; level 3 is below 100 eps ||H||_1
    # of the finest grid (norm 1e8 gives a floor of about 2.2e-6 Ha).
    ladders = {
        0.4: (np.array([1.0, 2.0, 3.0, 4.0]), 1.0),
        0.2: (np.array([0.76, 2.0 + 1e-10, 2.8, 4.0 - 4e-6]), 1.0),
        0.1: (np.array([0.7, 2.0 + 2e-11, 2.9, 4.0 - 5e-6]), 1e8),
    }

    def crafted(
        potential: object, x_min: float, x_max: float, dx: float, count: int, *, point: bool
    ) -> tuple[np.ndarray, float]:
        return ladders[dx]

    monkeypatch.setattr(eigen, "_ladder_energies", crafted)
    result = eigen.refine(HarmonicPotential(1.0), -1.0, 1.0, 0.4, 4)
    assert result.dx == (0.4, 0.2, 0.1)
    assert result.energies.shape == (3, 4)
    expected = [0.68, 2.0 + 1e-10 + 1e-10 / 3, 2.8 - 0.2 / 3, 4.0 - 4e-6 - 4e-6 / 3]
    assert result.richardson == pytest.approx(expected, abs=1e-15)
    assert result.grid_error_estimate == pytest.approx(
        [1.0 - expected[0], 2.0 - expected[1], 3.0 - expected[2], 4.0 - expected[3]], abs=1e-15
    )
    assert result.observed_order[0] == pytest.approx(2.0, abs=1e-12)
    assert result.observed_order[1:] == (None, None, None)


def test_oscillator_ladder_converges_at_second_order_for_all_twelve_states() -> None:
    ladder = eigen.refine(HarmonicPotential(1.0), -10.0, 10.0, 0.02, 12)
    assert all(order is not None and 1.99 <= order <= 2.01 for order in ladder.observed_order)
    exact = np.arange(12) + 0.5
    assert np.max(np.abs(ladder.richardson - exact)) < np.max(np.abs(ladder.energies[0] - exact))


def test_cell_average_converges_at_second_order_and_point_sampling_at_first() -> None:
    cell = eigen.refine(FINITE_WELL, -8.0, 8.0, 0.005, 3)
    point = eigen.refine(FINITE_WELL, -8.0, 8.0, 0.005, 3, point=True)
    assert all(p is not None and 1.95 <= p <= 2.05 for p in cell.observed_order)
    assert all(p is not None and 0.8 <= p <= 1.1 for p in point.observed_order)
    exact = od.finite_well_levels(10.0, 1.0)
    assert round(float(point.energies[0][0] - exact[0]), 5) == 0.00331
    grid_errors = cell.energies[0] - exact
    assert grid_errors[0] > 0.0 > grid_errors[2]


def test_orders_below_the_resolvable_difference_are_not_reported() -> None:
    ladder = eigen.refine(HarmonicPotential(0.2), -20.0, 20.0, 0.005, 1)
    assert abs(ladder.energies[1][0] - ladder.energies[2][0]) < 1e-8
    assert ladder.observed_order == (None,)


def test_point_sampling_needs_a_piecewise_constant_potential() -> None:
    with pytest.raises(ValueError, match="piecewise-constant"):
        eigen.refine(HarmonicPotential(1.0), -3.0, 3.0, 0.1, 2, point=True)


def test_grid_and_box_estimates_add_up_to_the_actual_error() -> None:
    oscillator = HarmonicPotential(1.0)
    ladder = eigen.refine(oscillator, -3.0, 3.0, 0.4, 12)
    box = eigen.box_error_estimate(oscillator, -3.0, 3.0, 0.4, 12, ladder)
    actual = ladder.energies[0] - (np.arange(12) + 0.5)
    assert (box.x_min_doubled, box.x_max_doubled) == (-6.0, 6.0)
    assert round(float(actual[3]), 7) == -0.0012302
    assert round(float(ladder.grid_error_estimate[3]), 4) == -0.1663
    assert round(float(box.estimate[3]), 4) == 0.1638
    budget = ladder.grid_error_estimate + box.estimate - actual
    assert np.max(np.abs(budget[:4])) <= 2e-3
    assert np.max(np.abs(budget[:8])) <= 2e-2
    assert not any(box.below_precision)


def test_box_estimate_below_the_solver_precision_is_flagged() -> None:
    oscillator = HarmonicPotential(1.0)
    ladder = eigen.refine(oscillator, -10.0, 10.0, 0.1, 12)
    box = eigen.box_error_estimate(oscillator, -10.0, 10.0, 0.1, 12, ladder)
    assert all(box.below_precision)
    assert np.max(np.abs(box.estimate)) < 1e-11


def test_box_estimate_separates_a_box_limited_well_from_a_converged_one() -> None:
    shallow = PiecewiseConstantPotential(edges=(-1.0, 1.0), values=(0.0, -0.5, 0.0))
    small = eigen.box_error_estimate(
        shallow, -8.0, 8.0, 0.005, 2, eigen.refine(shallow, -8.0, 8.0, 0.005, 2)
    )
    assert round(float(small.estimate[0]), 7) == 2.38e-05
    assert not small.below_precision[0]
    deep = eigen.box_error_estimate(
        FINITE_WELL, -8.0, 8.0, 0.005, 3, eigen.refine(FINITE_WELL, -8.0, 8.0, 0.005, 3)
    )
    assert all(deep.below_precision)


def test_box_estimate_refuses_a_mismatched_refinement() -> None:
    oscillator = HarmonicPotential(1.0)
    ladder = eigen.refine(oscillator, -3.0, 3.0, 0.4, 4)
    with pytest.raises(ValueError, match="refinement"):
        eigen.box_error_estimate(oscillator, -3.0, 3.0, 0.2, 4, ladder)
    with pytest.raises(ValueError, match="refinement"):
        eigen.box_error_estimate(oscillator, -3.0, 3.0, 0.4, 3, ladder)


def test_a_small_live_box_with_a_coarse_spacing_refuses_too_many_levels() -> None:
    with pytest.raises(ValueError, match="网格只有 9 个未知量"):
        eigen.refine(HarmonicPotential(1.0), -2.0, 2.0, 0.4, 12)
    with pytest.raises(ValueError, match="网格太粗"):
        eigen.refine(PiecewiseConstantPotential(edges=(), values=(0.0,)), -0.25, 0.25, 0.25, 1)
```

- [ ] **Step 2: Run the tests and see them fail**

Run: `uv run --locked --no-sync pytest tests/test_one_d_eigen.py -q`
Expected: `10 failed, 20 passed` (`AttributeError: module 'quviz.solvers.eigen' has no attribute
'refine'`, or `'_ladder_energies'` for the monkeypatch test).

- [ ] **Step 3: Implement.** Three edits to `src/quviz/solvers/eigen.py`.

  (a) In the module docstring, insert these lines immediately before the line
  ``- `region_weights` gives the cell-overlap weights used for every region probability.``:

```text
- `refine` solves at `dx`, `dx/2` and `dx/4`: Richardson value
  `E_R = E(dx/2) + (E(dx/2) - E(dx))/3`, grid estimate `E(dx) - E_R`, observed order
  `log2((E(dx) - E(dx/2)) / (E(dx/2) - E(dx/4)))`, reported only when the finest
  difference is resolved.
- `box_error_estimate` is `E_R(X) - E_R(2X)`, Richardson on both boxes, so the
  grid and box estimates add up to `E(dx, X) - E_R(2X)`.
```

  (b) Replace the import line
  `from .grid import ComplexArray, DirichletGrid1D, FloatArray, Grid1D` with:

```python
from .grid import ComplexArray, DirichletGrid1D, FloatArray, Grid1D
from .potentials import PiecewiseConstantPotential, Potential1D
```

  (c) Append this block to the end of the file, after `region_weights`, separated by two blank
  lines:

```python
#: Machine epsilon, the unit of the order and box floors below.
_EPS: Final = float(np.finfo(np.float64).eps)
#: An observed order needs `|E(dx/2) - E(dx/4)|` above this many hartree ...
_ORDER_FLOOR_HARTREE: Final = 1e-9
#: ... and above this many `eps * ||H_{dx/4}||_1`.
_ORDER_FLOOR_EPS: Final = 100.0
#: A box estimate below this many `eps * ||H||_1` is below the solver precision.
_BOX_FLOOR_EPS: Final = 100.0


def _ladder_energies(
    potential: Potential1D, x_min: float, x_max: float, dx: float, count: int, *, point: bool
) -> tuple[FloatArray, float]:
    grid = DirichletGrid1D.from_spacing(x_min, x_max, dx)
    if point:
        if not isinstance(potential, PiecewiseConstantPotential):
            raise ValueError("point sampling applies only to piecewise-constant potentials")
        values = potential.point_sample(grid)
    else:
        values = potential.sample(grid)
    wanted = _count(count, grid.points)
    diagonal, off = _tridiagonal(grid, values)
    energies = eigh_tridiagonal(
        diagonal, off, eigvals_only=True, select="i", select_range=(0, wanted - 1), tol=_TINY
    )
    return np.asarray(energies, dtype=np.float64), operator_norm_1(grid, values)


@dataclass(frozen=True, slots=True, eq=False)
class Refinement:
    """Energies on the `dx`, `dx/2`, `dx/4` ladder with Richardson values and observed orders."""

    dx: tuple[float, float, float]
    energies: FloatArray
    richardson: FloatArray
    grid_error_estimate: FloatArray
    observed_order: tuple[float | None, ...]


def refine(
    potential: Potential1D,
    x_min: float,
    x_max: float,
    dx: float,
    count: int,
    *,
    point: bool = False,
) -> Refinement:
    """Solve the lowest `count` levels at `dx`, `dx/2` and `dx/4` on `[x_min, x_max]`.

    Grids come from `DirichletGrid1D.from_spacing`; the potential is put on them
    with `sample` (or the one-sided `point_sample` when `point=True`). The
    observed order is `None` unless `|E(dx/2) - E(dx/4)|` exceeds
    `max(1e-9 Ha, 100 * eps * ||H_{dx/4}||_1)` and the two differences have the
    same sign.

    Raises:
        ValueError: a spacing does not divide the box, a jump is off-node, or
            `point=True` for a potential without `point_sample`.
    """

    spacings = (dx, dx / 2.0, dx / 4.0)
    solved = [_ladder_energies(potential, x_min, x_max, h, count, point=point) for h in spacings]
    energies = np.vstack([levels for levels, _ in solved])
    richardson = energies[1] + (energies[1] - energies[0]) / 3.0
    floor = max(_ORDER_FLOOR_HARTREE, _ORDER_FLOOR_EPS * _EPS * solved[2][1])
    orders: list[float | None] = []
    for coarse, middle, fine in energies.T:
        first, second = float(coarse - middle), float(middle - fine)
        if abs(second) > floor and first / second > 0.0:
            orders.append(math.log2(first / second))
        else:
            orders.append(None)
    return Refinement(
        dx=spacings,
        energies=energies,
        richardson=richardson,
        grid_error_estimate=energies[0] - richardson,
        observed_order=tuple(orders),
    )


@dataclass(frozen=True, slots=True, eq=False)
class BoxEstimate:
    """Box-size error `E_R(X) - E_R(2X)` with the doubled box `[c - L, c + L]`."""

    x_min_doubled: float
    x_max_doubled: float
    estimate: FloatArray
    below_precision: tuple[bool, ...]


def box_error_estimate(
    potential: Potential1D,
    x_min: float,
    x_max: float,
    dx: float,
    count: int,
    refinement: Refinement,
) -> BoxEstimate:
    """`E_R(X) - E_R(2X)`: Richardson values on the box and on the box doubled about its centre.

    `refinement` must be `refine(potential, x_min, x_max, dx, count)`. An estimate
    with `|estimate| < 100 * eps * ||H||_1` (largest norm over the four grids
    involved) is flagged `below_precision`: its sign is round-off.

    Raises:
        ValueError: `refinement` was computed for a different `dx` or `count`.
    """

    if refinement.dx[0] != dx or refinement.energies.shape[1] != count:
        raise ValueError("refinement does not match dx and count")
    centre = 0.5 * (x_min + x_max)
    length = x_max - x_min
    lower, upper = centre - length, centre + length
    coarse, coarse_norm = _ladder_energies(potential, lower, upper, dx, count, point=False)
    fine, fine_norm = _ladder_energies(potential, lower, upper, dx / 2.0, count, point=False)
    doubled = fine + (fine - coarse) / 3.0
    estimate = refinement.richardson - doubled
    small_norm = operator_norm_1(
        DirichletGrid1D.from_spacing(x_min, x_max, dx / 2.0),
        potential.sample(DirichletGrid1D.from_spacing(x_min, x_max, dx / 2.0)),
    )
    floor = _BOX_FLOOR_EPS * _EPS * max(coarse_norm, fine_norm, small_norm)
    return BoxEstimate(
        x_min_doubled=lower,
        x_max_doubled=upper,
        estimate=estimate,
        below_precision=tuple(bool(abs(value) < floor) for value in estimate),
    )
```

- [ ] **Step 4: Run the tests and see them pass**

Run: `uv run --locked --no-sync pytest tests/test_one_d_eigen.py -q`
Expected: `30 passed`, in about 1 s. What the new tests pin: the Richardson, grid-estimate and
order formulas on a crafted ladder (order 2.0; `None` below 1e-9 Ha, on a sign change and below
`100·eps·||H||_1`); harmonic box 10, Δx 0.02: all 12 orders in [1.99, 2.01]; finite well
V₀ = 10, box 8, Δx 0.005: cell average p ∈ [1.95, 2.05], one-sided point sampling p ∈ [0.8, 1.1]
with an E₀ error that rounds to +0.00331; the harmonic budget at box 3, Δx 0.4, n = 3 (actual
−0.0012302, grid −0.1663, box +0.1638) and additivity (|grid + box − actual| ≤ 2e-3 for n ≤ 3,
≤ 2e-2 for n ≤ 7); box 10 below precision; finite well V₀ = 0.5, box 8, level 0 box estimate
rounds to 2.38e-5; small boxes refuse too many levels.

- [ ] **Step 5: Flip the quality-gates bullet.** In `docs/reference/quality-gates.md`, replace
  the line:

```text
- 🕒 报告盒长和网格收敛；
```

  with:

```text
- ✅ 报告盒长和网格收敛 — `tests/test_one_d_eigen.py`；`refine` 在 $\Delta x$、$\Delta x/2$、$\Delta x/4$ 上求解，给出 Richardson 值、网格估计与观测阶（谐振子盒 10、$\Delta x=0.02$ 的 12 个态 $p\in[1.99,2.01]$；有限深势阱格平均 $p\in[1.95,2.05]$，单侧逐点取样 $p\in[0.8,1.1]$；最细差值不超过 $\max(10^{-9}\,\text{Ha},100\varepsilon\lVert H\rVert_1)$ 时不报告阶）；`box_error_estimate` 取两盒 Richardson 值之差，网格估计与盒子估计可加（谐振子盒 3、$\Delta x=0.4$：$n\le3$ 时两者之和与实际误差相差不超过 $2\times10^{-3}$，$n\le7$ 时不超过 $2\times10^{-2}$），低于求解精度的盒子估计单独标记；
```

- [ ] **Step 6: Gates and commit**

```bash
uv run --locked ruff format src/quviz/solvers/eigen.py tests/test_one_d_eigen.py
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy
uv run --locked --group docs pytest --cov=quviz --cov-report=term-missing -q
uv run --locked --group docs mkdocs build --strict
git add src/quviz/solvers/eigen.py tests/test_one_d_eigen.py docs/reference/quality-gates.md
git commit -m "feat(solvers): report grid convergence and an additive box-size estimate for 1D levels" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

Expected: `All checks passed!`; no file would be reformatted; `Success: no issues found in 41
source files`; pytest all passed (10 more tests), coverage ≥ 85%; mkdocs `Documentation built`.

---

### Task A6: Ring states named by symmetry (`ring_states`)

Complexity: mechanical

**Files:**
- Modify: `src/quviz/solvers/eigen.py` (docstring bullet, three import lines, append a block)
- Test: `tests/test_one_d_eigen.py` (append)
- Modify: `docs/reference/quality-gates.md` (the `简并子空间` bullet)

**Interfaces:**
- Consumes (A1, A4): `PeriodicGrid1D` (`laplacian`, `is_node`, `dx`, `points`, `x_min`,
  `inner_product` in tests), `quviz.physics.one_dimensional.ring_current` in tests.
- Produces (module `quviz.solvers.eigen`):
  - `@dataclass(frozen=True, slots=True, eq=False) class RingStates`: `m: tuple[int, ...]`
    (complex `0, 1, -1, 2, -2, 3, -3`; real `0, 1, 1, 2, 2, 3, 3`),
    `parity: tuple[Literal["even", "odd"] | None, ...]` (complex all `None`; real
    `even, even, odd, even, odd, even, odd`), `energies: FloatArray` (numerical, equal to
    `2 sin²(m dx/2)/dx²`), `states: ComplexArray` `(2 m_max + 1, points)` with `grid.norm == 1`,
    `current: FloatArray` (discrete edge current `Im(conj ψ_i ψ_{i+1})/dx`, uniform).
  - `ring_states(grid: PeriodicGrid1D, m_max: int, basis: Literal["complex", "real"]) -> RingStates`
    (phases: complex ψ(0) real > 0; constant and cos ψ(0) > 0; sin ψ(dx) > 0; `ValueError` for a
    negative `m_max`, `2 m_max >= points`, an unknown basis, or no node at x = 0).

- [ ] **Step 1: Write the failing tests.** Append this to the end of `tests/test_one_d_eigen.py`,
  separated by two blank lines:

```python
RING = PeriodicGrid1D(0.0, 2.0 * math.pi, 64)


@pytest.mark.parametrize("basis", ["complex", "real"])
def test_ring_levels_follow_the_catalogue_order_with_the_discrete_spectrum(basis: str) -> None:
    states = eigen.ring_states(RING, 3, basis)  # type: ignore[arg-type]
    if basis == "complex":
        assert states.m == (0, 1, -1, 2, -2, 3, -3)
        assert states.parity == (None,) * 7
    else:
        assert states.m == (0, 1, 1, 2, 2, 3, 3)
        assert states.parity == ("even", "even", "odd", "even", "odd", "even", "odd")
    m = np.array(states.m, dtype=float)
    discrete = 2.0 * np.sin(m * RING.dx / 2.0) ** 2 / RING.dx**2
    assert abs(states.energies[0]) <= 1e-12
    assert np.max(np.abs(states.energies[1:] - discrete[1:]) / discrete[1:]) <= 1e-12
    gram = np.array([[RING.inner_product(a, b) for b in states.states] for a in states.states])
    assert np.max(np.abs(gram - np.eye(7))) <= 1e-12


def test_complex_ring_states_are_plane_waves_with_psi_at_zero_real_and_positive() -> None:
    states = eigen.ring_states(RING, 3, "complex")
    x = RING.coordinates
    for m, state in zip(states.m, states.states, strict=True):
        assert state[0].imag == 0.0
        assert state[0].real > 0.0
        plane_wave = np.exp(1j * m * x) / math.sqrt(2.0 * math.pi)
        assert np.max(np.abs(state - plane_wave)) <= 1e-12


def test_real_ring_states_are_cos_and_sin_with_the_phase_convention() -> None:
    states = eigen.ring_states(RING, 3, "real")
    x = RING.coordinates
    assert np.max(np.abs(states.states.imag)) == 0.0
    for m, parity, state in zip(states.m, states.parity, states.states, strict=True):
        if m == 0:
            expected = np.full(x.size, 1.0 / math.sqrt(2.0 * math.pi))
        elif parity == "even":
            expected = np.cos(m * x) / math.sqrt(math.pi)
            assert state[0].real > 0.0
        else:
            expected = np.sin(m * x) / math.sqrt(math.pi)
            assert state[1].real > 0.0
        assert np.max(np.abs(state.real - expected)) <= 1e-12


def test_ring_current_is_the_discrete_edge_current_of_each_state() -> None:
    complex_states = eigen.ring_states(RING, 3, "complex")
    expected = np.sin(np.array(complex_states.m) * RING.dx) / (2.0 * math.pi * RING.dx)
    assert complex_states.current == pytest.approx(expected, abs=1e-12)
    relative = [
        (current - od.ring_current(m)) / od.ring_current(m)
        for m, current in zip(complex_states.m[1::2], complex_states.current[1::2], strict=True)
    ]
    assert [round(value, 4) for value in relative] == [-0.0016, -0.0064, -0.0144]
    real_states = eigen.ring_states(RING, 3, "real")
    assert np.max(np.abs(real_states.current)) <= 1e-14


def test_ring_states_reject_invalid_requests() -> None:
    with pytest.raises(ValueError, match="m_max"):
        eigen.ring_states(RING, -1, "complex")
    with pytest.raises(ValueError, match="points / 2"):
        eigen.ring_states(PeriodicGrid1D(0.0, 2.0 * math.pi, 6), 3, "complex")
    with pytest.raises(ValueError, match="basis"):
        eigen.ring_states(RING, 1, "polar")  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="node at x = 0"):
        eigen.ring_states(PeriodicGrid1D(0.05, 2.0 * math.pi + 0.05, 64), 1, "real")
```

- [ ] **Step 2: Run the tests and see them fail**

Run: `uv run --locked --no-sync pytest tests/test_one_d_eigen.py -q`
Expected: `6 failed, 30 passed` (`AttributeError: module 'quviz.solvers.eigen' has no attribute
'ring_states'`).

- [ ] **Step 3: Implement.** Edits to `src/quviz/solvers/eigen.py`.

  (a) In the module docstring, insert these lines immediately before the line
  ``- `region_weights` gives the cell-overlap weights used for every region probability.``:

```text
- `ring_states` solves the periodic ring and names each degenerate ±m pair by
  symmetry (momentum or parity), never by eigenvector index.
```

  (b) Replace `from typing import Final, overload` with `from typing import Final, Literal, overload`;
  replace `from scipy.linalg import eigh_tridiagonal` with
  `from scipy.linalg import eigh, eigh_tridiagonal`; replace
  `from .grid import ComplexArray, DirichletGrid1D, FloatArray, Grid1D` with
  `from .grid import ComplexArray, DirichletGrid1D, FloatArray, Grid1D, PeriodicGrid1D`.

  (c) Append this block to the end of the file, after `box_error_estimate`, separated by two
  blank lines:

```python
@dataclass(frozen=True, slots=True, eq=False)
class RingStates:
    """Ring eigenstates in the catalogue order, labelled by symmetry."""

    m: tuple[int, ...]
    parity: tuple[Literal["even", "odd"] | None, ...]
    energies: FloatArray
    states: ComplexArray
    current: FloatArray


def _node_index(grid: PeriodicGrid1D, x: float) -> int:
    if not grid.is_node(x):
        raise ValueError("the ring grid must have a node at x = 0")
    return round((x - grid.x_min) / grid.dx) % grid.points


def ring_states(grid: PeriodicGrid1D, m_max: int, basis: Literal["complex", "real"]) -> RingStates:
    """Lowest `2 m_max + 1` states of `-½Δ` on the ring, one symmetry label each.

    The states come from a numerical eigensolve of the three-point circulant.
    Within each degenerate pair the momentum `-i(ψ_{i+1} - ψ_{i-1})/(2dx)`
    (complex basis) or the parity `x → -x` about `x = 0` (real basis) is
    diagonalised. Order: complex m = 0, +1, -1, +2, -2, …; real 1, cos x, sin x,
    cos 2x, sin 2x, …. Phases: complex ψ(0) real and positive; the constant and
    cos states ψ(0) > 0; sin states ψ(dx) > 0 (so ψ'(0) > 0). `current` is the
    discrete edge current `Im(conj(ψ_i) ψ_{i+1}) / dx`, uniform around the ring.

    Raises:
        ValueError: `m_max` is negative, `2 m_max + 1 > points`, `m_max >= points/2`,
            `basis` is unknown, or the grid has no node at `x = 0`.
    """

    if isinstance(m_max, bool) or not isinstance(m_max, Integral) or int(m_max) < 0:
        raise ValueError("m_max must be a non-negative integer")
    top = int(m_max)
    if 2 * top >= grid.points:
        raise ValueError("m_max must be below points / 2")
    if basis not in ("complex", "real"):
        raise ValueError("basis must be 'complex' or 'real'")
    origin = _node_index(grid, 0.0)
    count = 2 * top + 1
    hamiltonian = -0.5 * grid.laplacian().toarray()
    energies, vectors = eigh(hamiltonian, subset_by_index=(0, count - 1))
    size = grid.points
    scale = 1.0 / math.sqrt(grid.dx)
    shift_right = np.roll(np.eye(size), 1, axis=1)
    derivative = (shift_right - shift_right.T) / (2.0 * grid.dx)
    reflect = np.zeros((size, size))
    for j in range(size):
        reflect[(2 * origin - j) % size, j] = 1.0

    constant = vectors[:, 0].astype(np.complex128) * scale
    constant = constant * (abs(constant[origin]) / constant[origin])
    ms: list[int] = [0]
    parities: list[Literal["even", "odd"] | None] = [None if basis == "complex" else "even"]
    ordered_energies: list[float] = [float(energies[0])]
    ordered_states: list[ComplexArray] = [constant]
    for m in range(1, top + 1):
        pair = vectors[:, 2 * m - 1 : 2 * m + 1]
        pair_energies = energies[2 * m - 1 : 2 * m + 1]
        if basis == "complex":
            operator = pair.T @ (-1j * derivative) @ pair
            values, mixing = np.linalg.eigh(operator)
            rotated = pair @ mixing
            chosen = (int(np.argmax(values)), int(np.argmin(values)))
            labels: tuple[tuple[int, Literal["even", "odd"] | None], ...] = ((m, None), (-m, None))
        else:
            operator = pair.T @ reflect @ pair
            values, mixing = np.linalg.eigh(operator)
            rotated = pair @ mixing
            chosen = (int(np.argmax(values)), int(np.argmin(values)))
            labels = ((m, "even"), (m, "odd"))
        for column, (label, parity) in zip(chosen, labels, strict=True):
            state = np.asarray(rotated[:, column], dtype=np.complex128) * scale
            if basis == "complex" or parity == "even":
                anchor = state[origin]
            else:
                anchor = state[(origin + 1) % size]
            state = state * (abs(anchor) / anchor)
            if basis == "real":
                state = state.real.astype(np.complex128)
            ms.append(label)
            parities.append(parity)
            ordered_energies.append(float(pair_energies[column]))
            ordered_states.append(state)
    states = np.vstack(ordered_states)
    currents = np.imag(np.conj(states) * np.roll(states, -1, axis=1)) / grid.dx
    return RingStates(
        m=tuple(ms),
        parity=tuple(parities),
        energies=np.asarray(ordered_energies, dtype=np.float64),
        states=states,
        current=np.asarray(currents.mean(axis=1), dtype=np.float64),
    )
```

- [ ] **Step 4: Run the tests and see them pass**

Run: `uv run --locked --no-sync pytest tests/test_one_d_eigen.py -q`
Expected: `36 passed`. What the new tests pin (ring N = 64 on [0, 2π)): the catalogue order and
parity labels; energies against `2 sin²(m dx/2)/dx²` ≤ 1e-12 relative and `|E₀| ≤ 1e-12`;
orthonormality ≤ 1e-12; complex states equal `e^{imx}/√(2π)` and real states `cos(mx)/√π`,
`sin(mx)/√π` to 1e-12 with the phase rules; current `sin(m dx)/(2π dx)`, i.e. −0.16 %, −0.64 %,
−1.44 % against `m/2π` for m = 1, 2, 3; zero current for the real basis.

- [ ] **Step 5: Flip the quality-gates bullet.** In `docs/reference/quality-gates.md`, replace
  the line:

```text
- 🕒 简并子空间不能只按“第几个本征向量”命名；
```

  with:

```text
- ✅ 简并子空间不能只按“第几个本征向量”命名 — `tests/test_one_d_eigen.py`；一维 Dirichlet 能级按能量序命名并硬检查“序号 = 节点数”，相邻间隙小于 $10^{-8}$ Ha 时以 `ScientificComputationError` 拒绝；环上 $\pm m$ 简并对在对内对角化动量（复基）或宇称（实基），按对称标签的固定顺序命名（复基 $m=0,+1,-1,\ldots$，实基 $1,\cos x,\sin x,\ldots$），相位约定与离散边流由测试钉住；
```

- [ ] **Step 6: Gates and commit**

```bash
uv run --locked ruff format src/quviz/solvers/eigen.py tests/test_one_d_eigen.py
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy
uv run --locked --group docs pytest --cov=quviz --cov-report=term-missing -q
uv run --locked --group docs mkdocs build --strict
git add src/quviz/solvers/eigen.py tests/test_one_d_eigen.py docs/reference/quality-gates.md
git commit -m "feat(solvers): name degenerate ring states by momentum or parity, never by index" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

Expected: `All checks passed!`; no file would be reformatted; `Success: no issues found in 41
source files`; pytest all passed (6 more tests), coverage ≥ 85%; mkdocs `Documentation built`.

---

### Task A7: Crank–Nicolson propagation with the per-step ledger (`quviz.solvers.propagate`)

Complexity: judgment

**Files:**
- Create: `src/quviz/solvers/propagate.py`
- Test: `tests/test_one_d_propagate.py` (create)
- Modify: `docs/reference/physics-api.md`, `tests/test_mkdocs_system.py`

**Interfaces:**
- Consumes (A1–A4): `DirichletGrid1D` (`nodes`, `coordinates`, `dx`, `laplacian`, `norm`,
  `is_node`, `from_spacing`), `PeriodicGrid1D`, `Grid1D`, `FloatArray`, `ComplexArray`,
  `region_weights`; in tests `dirichlet_bound_states`, `HarmonicPotential`,
  `quviz.physics.one_dimensional`.
- Produces (module `quviz.solvers.propagate`):
  - `EDGE_ZONE_FRACTION: Final = 0.05`, `EDGE_THRESHOLD: Final = 1e-6`.
  - `@dataclass(frozen=True, slots=True) class Region`: `id: str`, `lower: float`, `upper: float`
    (`ValueError` unless `lower < upper`; ±inf allowed).
  - `@dataclass(frozen=True, slots=True, eq=False) class EvolutionResult` with exactly the
    contract fields: `times` (121,), `display_index` (int64), `display_x`, `psi` (121, P)
    phase-restored, `norm_error`, `energy_drift`, `continuity_residual`,
    `edge_probability: FloatArray | None`, `mean_x`, `sigma_x`, `regions: Mapping[str, FloatArray]`,
    `flux: Mapping[str, FloatArray]`, `first_edge_frame: int | None`, `energy0`, `e_ref`, `dt`,
    `substeps`, `steps`, `energy_spread`.
  - `gaussian_packet(grid: Grid1D, *, x0: float, sigma0: float, k0: float) -> ComplexArray`.
  - `crank_nicolson(grid: Grid1D, potential: FloatArray, psi0: ComplexArray, *, dt: float, substeps: int, wall_kind: Literal["physical", "computational", "periodic"], regions: Iterable[Region] = (), cuts: Mapping[str, float] = _NO_CUTS, max_display_points: int = 1024) -> EvolutionResult`.
  - Private names A8 and the tests rely on: `_norm_error(rho, dx) -> float` (the spike test
    monkeypatches it), `_validated_inputs`, `_evolve(...)`, `_NO_CUTS`, `_Step`, `_Current`.

- [ ] **Step 1: Write the failing tests.** Create `tests/test_one_d_propagate.py`:

```python
"""Time evolution: Crank-Nicolson against independent references (spec §7 item 4).

The references here are `scipy.sparse.linalg.expm_multiply` on the same discrete
Hamiltonian (time error only), the closed forms of `quviz.physics.one_dimensional`,
and short naive CN loops written in this file for the regression guards (E_ref
shift, per-step continuity scale).
"""

from __future__ import annotations

import math
from functools import cache

import numpy as np
import pytest
from scipy.sparse import csc_matrix, diags, identity
from scipy.sparse.linalg import expm_multiply, splu

from quviz.physics import one_dimensional as od
from quviz.solvers import propagate
from quviz.solvers.eigen import dirichlet_bound_states
from quviz.solvers.grid import DirichletGrid1D, PeriodicGrid1D
from quviz.solvers.potentials import HarmonicPotential
from quviz.solvers.propagate import (
    EDGE_THRESHOLD,
    EDGE_ZONE_FRACTION,
    EvolutionResult,
    Region,
    crank_nicolson,
    gaussian_packet,
)


@cache
def _free_packet(k0: float, dx: float) -> EvolutionResult:
    """Spec §6 `free-packet`: box ±40, sigma0 = 2, x0 = -10, T = 12, dt = 0.005."""

    grid = DirichletGrid1D.from_spacing(-40.0, 40.0, dx)
    psi0 = gaussian_packet(grid, x0=-10.0, sigma0=2.0, k0=k0)
    return crank_nicolson(
        grid, np.zeros(grid.points), psi0, dt=0.005, substeps=20, wall_kind="computational"
    )


@cache
def _well_superposition(states: tuple[int, ...]) -> tuple[DirichletGrid1D, np.ndarray]:
    """Spec §6 `well-superposition`: L = 2, Δx = 1/128, initial state from the eigenstates."""

    grid = DirichletGrid1D.from_spacing(-1.0, 1.0, 1.0 / 128.0)
    bound = dirichlet_bound_states(grid, np.zeros(grid.points), 3)
    psi0 = sum(bound.states[j] for j in states) / math.sqrt(len(states))
    return grid, np.asarray(psi0, dtype=np.complex128)


def _coherent_cn(substeps: int) -> EvolutionResult:
    grid = DirichletGrid1D.from_spacing(-10.0, 10.0, 0.01)
    psi0 = gaussian_packet(grid, x0=3.0, sigma0=1.0 / math.sqrt(2.0), k0=0.0)
    return crank_nicolson(
        grid,
        HarmonicPotential(1.0).sample(grid),
        psi0,
        dt=(math.pi / 30.0) / substeps,
        substeps=substeps,
        wall_kind="computational",
    )


def _max_mean_deviation(result: EvolutionResult) -> float:
    reference = np.array([od.coherent_state_mean(3.0, 1.0, t) for t in result.times])
    return float(np.max(np.abs(result.mean_x - reference)))


def test_gaussian_packet_is_normalised_on_the_grid() -> None:
    grid = DirichletGrid1D.from_spacing(-40.0, 40.0, 0.2)
    psi = gaussian_packet(grid, x0=-10.0, sigma0=2.0, k0=2.0)
    assert grid.norm(psi) == pytest.approx(1.0, abs=1e-14)
    density = np.abs(psi) ** 2 * grid.dx
    mean = float(density @ grid.coordinates)
    assert mean == pytest.approx(-10.0, abs=1e-12)
    assert math.sqrt(float(density @ (grid.coordinates - mean) ** 2)) == pytest.approx(
        2.0, rel=1e-9
    )
    with pytest.raises(ValueError, match="sigma0"):
        gaussian_packet(grid, x0=0.0, sigma0=0.0, k0=0.0)


def test_every_run_has_121_frames_at_evenly_spaced_times() -> None:
    result = _free_packet(2.0, 0.2)
    assert result.times.shape == (121,)
    assert result.times[0] == 0.0
    assert result.times[-1] == pytest.approx(12.0, rel=1e-14)
    assert np.diff(result.times) == pytest.approx(np.full(120, 0.1), rel=1e-12)
    assert (result.steps, result.substeps, result.dt) == (2400, 20, 0.005)
    assert result.psi.shape == (121, result.display_index.size)
    for series in (result.norm_error, result.energy_drift, result.continuity_residual):
        assert series.shape == (121,)


def test_display_nodes_use_an_integer_stride_and_keep_the_last_node() -> None:
    dirichlet = DirichletGrid1D(0.0, 2047.0, 2046)
    psi0 = gaussian_packet(dirichlet, x0=1000.0, sigma0=50.0, k0=0.0)
    result = crank_nicolson(
        dirichlet, np.zeros(2046), psi0, dt=1.0, substeps=1, wall_kind="physical"
    )
    assert result.display_index[:3].tolist() == [0, 3, 6]
    assert result.display_index[-2:].tolist() == [2046, 2047]
    assert result.display_index.size == 684
    assert result.display_x[0] == 0.0
    assert result.display_x[-1] == 2047.0
    assert np.all(result.psi[:, 0] == 0.0)
    assert np.all(result.psi[:, -1] == 0.0)
    periodic = PeriodicGrid1D(0.0, 2048.0, 2048)
    ring = crank_nicolson(
        periodic,
        np.zeros(2048),
        gaussian_packet(periodic, x0=1000.0, sigma0=50.0, k0=0.0),
        dt=1.0,
        substeps=1,
        wall_kind="periodic",
    )
    assert ring.display_index[-2:].tolist() == [2046, 2047]
    assert ring.display_index.size == 684
    assert ring.display_x[-1] == 2047.0
    small = _free_packet(2.0, 0.2)
    assert small.display_index.tolist() == list(range(401))


def test_cn_is_second_order_in_time_against_expm_multiply() -> None:
    grid = DirichletGrid1D.from_spacing(-10.0, 10.0, 0.1)
    potential = HarmonicPotential(1.0).sample(grid)
    psi0 = gaussian_packet(grid, x0=2.0, sigma0=0.8, k0=1.0)
    hamiltonian = csc_matrix(-0.5 * grid.laplacian() + diags(potential))
    exact = expm_multiply(-1j * 2.4 * hamiltonian, psi0)
    errors = []
    for substeps in (1, 2, 4):
        result = crank_nicolson(
            grid,
            potential,
            psi0,
            dt=2.4 / (120 * substeps),
            substeps=substeps,
            wall_kind="computational",
        )
        errors.append(grid.norm(result.psi[-1][1:-1] - exact))
    orders = [math.log2(errors[i] / errors[i + 1]) for i in range(2)]
    assert orders == pytest.approx([2.0, 2.0], abs=0.01)


def test_cn_conserves_norm_energy_and_continuity_to_round_off() -> None:
    for k0, dx in ((2.0, 0.2), (4.0, 0.2)):
        result = _free_packet(k0, dx)
        assert result.norm_error.max() <= 1e-11
        assert result.energy_drift.max() <= 1e-11
        assert result.continuity_residual.max() <= 1e-11
        assert result.energy_drift[0] == 0.0
        assert result.continuity_residual[0] == 0.0


def test_diagnostics_take_the_max_over_every_step_in_a_frame_interval(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    original = propagate._norm_error
    calls = {"count": 0}

    def spiking(rho: np.ndarray, dx: float) -> float:
        call = calls["count"]
        calls["count"] += 1
        # Call 0 is frame 0; call n is step n. Step 15 sits inside frame 2 (steps 11..20).
        return 1e-3 if call == 15 else original(rho, dx)

    monkeypatch.setattr(propagate, "_norm_error", spiking)
    grid = DirichletGrid1D.from_spacing(-40.0, 40.0, 0.4)
    psi0 = gaussian_packet(grid, x0=-10.0, sigma0=2.0, k0=1.0)
    result = crank_nicolson(
        grid, np.zeros(grid.points), psi0, dt=0.01, substeps=10, wall_kind="computational"
    )
    assert calls["count"] == 1 + 1200
    assert result.norm_error[2] == 1e-3
    assert np.delete(result.norm_error, 2).max() <= 1e-12


def test_continuity_is_computed_on_the_unrestored_iterates() -> None:
    grid = DirichletGrid1D.from_spacing(-40.0, 40.0, 0.05)
    psi0 = gaussian_packet(grid, x0=-10.0, sigma0=2.0, k0=4.0)
    result = crank_nicolson(
        grid,
        np.zeros(grid.points),
        psi0,
        dt=0.005,
        substeps=1,
        wall_kind="computational",
        max_display_points=2000,
    )
    assert result.display_index.size == grid.points + 2
    assert result.e_ref == pytest.approx(8.004, abs=1e-3)
    assert result.continuity_residual.max() <= 1e-11

    def relative_residual(frames: np.ndarray) -> float:
        inner = frames[:, 1:-1]
        rho = np.abs(inner) ** 2
        rate = np.diff(rho, axis=0) / result.dt
        bar = 0.5 * (frames[1:] + frames[:-1])
        edges = np.imag(np.conj(bar[:, :-1]) * bar[:, 1:]) / grid.dx
        residual = rate + (edges[:, 1:] - edges[:, :-1]) / grid.dx
        scale = max(float(np.abs(rate).max()), float(rho.max()) / result.times[-1])
        return float(np.abs(residual).max()) / scale

    unrestored = result.psi * np.exp(1j * result.e_ref * result.times)[:, None]
    assert relative_residual(unrestored) <= 1e-11
    assert relative_residual(result.psi) >= 1e-4


def _naive_cn_per_step_scale(
    grid: DirichletGrid1D, psi0: np.ndarray, dt: float, steps: int
) -> float:
    """The rejected definition: each step's residual divided by that step's max|Δρ/Δt|."""

    hamiltonian = csc_matrix(-0.5 * grid.laplacian())
    energy = float(np.real(np.vdot(psi0, hamiltonian @ psi0))) * grid.dx
    unit = identity(grid.points, dtype=np.complex128, format="csc")
    shifted = hamiltonian - energy * unit
    solver = splu(csc_matrix(unit + 0.5j * dt * shifted))
    explicit = csc_matrix(unit - 0.5j * dt * shifted)
    psi = psi0.copy()
    worst = 0.0
    for _ in range(steps):
        following = solver.solve(explicit @ psi)
        rate = (np.abs(following) ** 2 - np.abs(psi) ** 2) / dt
        padded = np.concatenate([[0.0], 0.5 * (psi + following), [0.0]])
        edges = np.imag(np.conj(padded[:-1]) * padded[1:]) / grid.dx
        residual = rate + (edges[1:] - edges[:-1]) / grid.dx
        worst = max(worst, float(np.abs(residual).max()) / float(np.abs(rate).max()))
        psi = following
    return worst


@pytest.mark.parametrize("states", [(0,), (0, 1)])
def test_continuity_uses_one_fixed_scale_per_run(states: tuple[int, ...]) -> None:
    grid, psi0 = _well_superposition(states)
    result = crank_nicolson(
        grid, np.zeros(grid.points), psi0, dt=3.4 / 3600, substeps=30, wall_kind="physical"
    )
    assert result.continuity_residual.max() <= 1e-10
    assert _naive_cn_per_step_scale(grid, psi0, 3.4 / 3600, 3600) > 1e-10


def test_well_superposition_beats_with_the_sign_convention_amplitude() -> None:
    grid, psi0 = _well_superposition((0, 1))
    result = crank_nicolson(
        grid, np.zeros(grid.points), psi0, dt=3.4 / 3600, substeps=30, wall_kind="physical"
    )
    assert result.mean_x[0] == pytest.approx(-32.0 / (9.0 * math.pi**2), abs=1e-5)
    assert (result.mean_x.max() - result.mean_x.min()) / 2.0 == pytest.approx(0.360253, abs=1e-5)
    assert result.edge_probability is None
    assert result.first_edge_frame is None


def test_flux_through_a_node_cut_equals_the_change_of_the_right_probability() -> None:
    grid = DirichletGrid1D.from_spacing(-30.0, 30.0, 0.05)
    potential = np.where(np.abs(grid.coordinates) < 0.5, 1.0, 0.0)
    potential[np.isclose(np.abs(grid.coordinates), 0.5)] = 0.5
    psi0 = gaussian_packet(grid, x0=-10.0, sigma0=2.0, k0=1.5)
    result = crank_nicolson(
        grid,
        potential,
        psi0,
        dt=0.01,
        substeps=10,
        wall_kind="computational",
        regions=(
            Region("left", -math.inf, -0.5),
            Region("barrier", -0.5, 0.5),
            Region("right", 0.5, math.inf),
        ),
        cuts={"right": 0.5},
    )
    right = result.regions["right"]
    assert np.max(np.abs(right - right[0] - result.flux["right"])) <= 1e-11
    total = result.regions["left"] + result.regions["barrier"] + right
    assert np.max(np.abs(total - 1.0)) <= 1e-11
    assert result.flux["right"][0] == 0.0
    assert right[-1] > 0.3


def test_cuts_must_be_interior_nodes_and_region_ids_unique() -> None:
    grid = DirichletGrid1D.from_spacing(-10.0, 10.0, 0.5)
    psi0 = gaussian_packet(grid, x0=0.0, sigma0=1.0, k0=0.0)
    with pytest.raises(ValueError, match="not an interior grid node"):
        crank_nicolson(
            grid,
            np.zeros(grid.points),
            psi0,
            dt=0.1,
            substeps=1,
            wall_kind="physical",
            cuts={"right": 0.25},
        )
    with pytest.raises(ValueError, match="unique"):
        crank_nicolson(
            grid,
            np.zeros(grid.points),
            psi0,
            dt=0.1,
            substeps=1,
            wall_kind="physical",
            regions=(Region("a", 0.0, 1.0), Region("a", 1.0, 2.0)),
        )
    with pytest.raises(ValueError, match="lower < upper"):
        Region("a", 1.0, 1.0)


def test_cn_rejects_a_wall_kind_that_does_not_fit_the_grid() -> None:
    grid = DirichletGrid1D.from_spacing(-10.0, 10.0, 0.5)
    psi0 = gaussian_packet(grid, x0=0.0, sigma0=1.0, k0=0.0)
    with pytest.raises(ValueError, match="wall_kind"):
        crank_nicolson(grid, np.zeros(grid.points), psi0, dt=0.1, substeps=1, wall_kind="periodic")
    ring = PeriodicGrid1D(-10.0, 10.0, 40)
    with pytest.raises(ValueError, match="wall_kind"):
        crank_nicolson(
            ring,
            np.zeros(40),
            gaussian_packet(ring, x0=0.0, sigma0=1.0, k0=0.0),
            dt=0.1,
            substeps=1,
            wall_kind="computational",
        )


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"dt": 0.0}, "dt"),
        ({"dt": float("nan")}, "dt"),
        ({"substeps": 0}, "substeps"),
        ({"substeps": True}, "substeps"),
        ({"max_display_points": 1}, "max_display_points"),
    ],
)
def test_cn_rejects_invalid_step_parameters(kwargs: dict[str, object], message: str) -> None:
    grid = DirichletGrid1D.from_spacing(-10.0, 10.0, 0.5)
    psi0 = gaussian_packet(grid, x0=0.0, sigma0=1.0, k0=0.0)
    arguments: dict[str, object] = {"dt": 0.1, "substeps": 1, "wall_kind": "physical"}
    arguments.update(kwargs)
    with pytest.raises(ValueError, match=message):
        crank_nicolson(grid, np.zeros(grid.points), psi0, **arguments)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="shape"):
        crank_nicolson(grid, np.zeros(3), psi0, dt=0.1, substeps=1, wall_kind="physical")


def test_edge_zone_marks_the_first_frame_the_packet_reaches_a_computational_wall() -> None:
    assert (EDGE_ZONE_FRACTION, EDGE_THRESHOLD) == (0.05, 1e-6)
    touching = _free_packet(4.0, 0.2)
    assert touching.edge_probability is not None
    assert touching.first_edge_frame == 95
    assert touching.edge_probability[94] <= EDGE_THRESHOLD < touching.edge_probability[95]
    staying = _free_packet(2.0, 0.2)
    assert staying.edge_probability is not None
    assert staying.first_edge_frame is None
    assert staying.edge_probability.max() <= 1e-9
    assert touching.edge_probability[0] == pytest.approx(staying.edge_probability[0], rel=1e-9)


def test_edge_probability_is_null_on_physical_walls_and_periodic_grids() -> None:
    ring = PeriodicGrid1D(-10.0, 10.0, 40)
    psi0 = gaussian_packet(ring, x0=9.0, sigma0=1.0, k0=0.0)
    periodic = crank_nicolson(ring, np.zeros(40), psi0, dt=0.1, substeps=1, wall_kind="periodic")
    assert periodic.edge_probability is None
    assert periodic.first_edge_frame is None
    grid = DirichletGrid1D.from_spacing(-10.0, 10.0, 0.1)
    walled = crank_nicolson(
        grid,
        np.zeros(grid.points),
        gaussian_packet(grid, x0=9.0, sigma0=0.5, k0=0.0),
        dt=0.01,
        substeps=1,
        wall_kind="physical",
    )
    assert walled.edge_probability is None
    assert walled.first_edge_frame is None


def test_e_ref_shift_is_what_makes_the_one_step_coherent_run_accurate() -> None:
    shifted = _coherent_cn(1)
    assert round(_max_mean_deviation(shifted), 4) == 0.4151
    assert round(float(shifted.mean_x[-1]), 4) == 2.8883
    assert shifted.e_ref == shifted.energy0 == pytest.approx(5.0, abs=1e-5)
    grid = DirichletGrid1D.from_spacing(-10.0, 10.0, 0.01)
    x = grid.coordinates
    psi = gaussian_packet(grid, x0=3.0, sigma0=1.0 / math.sqrt(2.0), k0=0.0)
    hamiltonian = csc_matrix(-0.5 * grid.laplacian() + diags(0.5 * x**2))
    unit = identity(grid.points, dtype=np.complex128, format="csc")
    dt = math.pi / 30.0
    solver = splu(csc_matrix(unit + 0.5j * dt * hamiltonian))
    explicit = csc_matrix(unit - 0.5j * dt * hamiltonian)
    worst = 0.0
    for n in range(1, 121):
        psi = solver.solve(explicit @ psi)
        mean = float(np.abs(psi) ** 2 @ x) * grid.dx
        worst = max(worst, abs(mean - od.coherent_state_mean(3.0, 1.0, n * dt)))
    assert round(worst, 4) == 2.4929


def test_converged_coherent_state_follows_x0_cos_t() -> None:
    result = _coherent_cn(10)
    assert round(_max_mean_deviation(result), 4) == 0.0067
    assert result.energy_spread == pytest.approx(3.0 / math.sqrt(2.0), rel=1e-5)


def test_a_packet_that_starts_in_the_edge_zone_is_flagged_at_frame_zero() -> None:
    grid = DirichletGrid1D.from_spacing(-10.0, 10.0, 0.1)
    psi0 = gaussian_packet(grid, x0=9.0, sigma0=0.5, k0=0.0)
    result = crank_nicolson(
        grid, np.zeros(grid.points), psi0, dt=0.01, substeps=1, wall_kind="computational"
    )
    assert result.edge_probability is not None
    assert result.edge_probability[0] > EDGE_THRESHOLD
    assert result.first_edge_frame == 0


def test_a_non_normalised_initial_state_is_reported_not_renormalised() -> None:
    grid = DirichletGrid1D.from_spacing(-10.0, 10.0, 0.1)
    psi0 = 1.1 * gaussian_packet(grid, x0=0.0, sigma0=1.0, k0=0.0)
    result = crank_nicolson(
        grid, np.zeros(grid.points), psi0, dt=0.01, substeps=1, wall_kind="physical"
    )
    assert result.norm_error[0] == pytest.approx(0.21, abs=1e-12)
    assert result.norm_error.min() == pytest.approx(0.21, abs=1e-11)
```

- [ ] **Step 2: Run the tests and see them fail**

Run: `uv run --locked --no-sync pytest tests/test_one_d_propagate.py -q`
Expected: collection error `ImportError: cannot import name 'propagate' from 'quviz.solvers'`.

- [ ] **Step 3: Implement.** Create `src/quviz/solvers/propagate.py`:

```python
"""Time evolution of the 1D Schrödinger equation with per-step conservation diagnostics.

Every scheme runs through one driver and one diagnostic ledger:

- `crank_nicolson` solves `(I + iΔt H̃/2) ψⁿ⁺¹ = (I - iΔt H̃/2) ψⁿ` with a sparse LU
  factorisation, on a Dirichlet or a periodic grid, where `H̃ = H - E_ref` and
  `E_ref = <H>` of the initial state. The CN time error depends on the energy
  zero, so the run propagates `H - E_ref` and the phase `exp(-i E_ref t)` is
  restored analytically on the output frames only. Its `<H>` uses the three-point
  Laplacian and its current `J_{i+½} = Im(conj ψ̄_i ψ̄_{i+1}) / dx` makes the
  continuity residual vanish identically.

Every run has exactly 121 frames at `t_f = f * duration / 120`. The diagnostics of
frame `f >= 1` are the maximum over every step in `((f-1)s, fs]`, so a spike between
frames is never missed; frame 0 holds the initial state's own value.

- Norm error `|N - 1|` with `N = sum |ψ|² dx`.
- Energy drift `|<H> - <H>_0| / max(|<H>_0|, 1e-12)` with the scheme's own
  kinetic operator.
- Continuity residual `r = Δrho/Δt + ∂J` on the un-restored iterates ψ̃ (the ones
  the scheme actually steps), with `J` from the half-step state `(ψ̃ⁿ + ψ̃ⁿ⁺¹)/2`.
  The frame value is `max|r| / S` with one scale per run,
  `S = max(max|Δrho/Δt|, max rho / duration)`, so stationary states and beat turning
  points (where `Δrho/Δt` vanishes) are judged on the same scale as the rest of the run.
- Edge probability: the probability in the outer `max(5 % of the box, 3 dx)` on
  each side, only when both walls are computational Dirichlet walls; `None` for a
  physical wall and on a periodic grid. `first_edge_frame` is the first frame
  above `EDGE_THRESHOLD`.
- Region probabilities use the cell-overlap weights of `region_weights`. The flux
  through a cut on node `c` accumulates `Δt (J_{c-½} + J_{c+½}) / 2` from the same
  half-step state, so for CN `P([c, ∞), t) - P([c, ∞), 0) = Φ(t)` holds exactly.

Display points are the nodes `0, s, 2s, …` plus the last node, with
`s = ceil(M / (max_display_points - 1))` for `M` cells; on a Dirichlet grid both
boundary nodes (where ψ = 0) count. On a periodic grid `mean_x` is the circular
mean and `sigma_x` the spread of the minimum-image distances from it.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from numbers import Integral, Real
from types import MappingProxyType
from typing import Final, Literal

import numpy as np
from numpy.typing import NDArray
from scipy.sparse import csc_matrix, diags, identity
from scipy.sparse.linalg import splu

from .eigen import region_weights
from .grid import ComplexArray, DirichletGrid1D, FloatArray, Grid1D, PeriodicGrid1D

EDGE_ZONE_FRACTION: Final = 0.05
EDGE_THRESHOLD: Final = 1e-6
_EDGE_ZONE_MIN_CELLS: Final = 3
_FRAMES: Final = 121
_ENERGY_FLOOR: Final = 1e-12
_NO_CUTS: Final[Mapping[str, float]] = MappingProxyType({})

type IntArray = NDArray[np.int64]
type WallKind = Literal["physical", "computational", "periodic"]
type _Step = Callable[[ComplexArray], ComplexArray]
type _Current = Callable[[ComplexArray], tuple[FloatArray, FloatArray]]


@dataclass(frozen=True, slots=True)
class Region:
    """A named interval whose probability is reported on every frame."""

    id: str
    lower: float
    upper: float

    def __post_init__(self) -> None:
        if not self.id:
            raise ValueError("a region needs an id")
        lower, upper = float(self.lower), float(self.upper)
        if math.isnan(lower) or math.isnan(upper) or lower >= upper:
            raise ValueError("region bounds must satisfy lower < upper")
        object.__setattr__(self, "lower", lower)
        object.__setattr__(self, "upper", upper)


@dataclass(frozen=True, slots=True, eq=False)
class EvolutionResult:
    """121 frames of a run plus its per-frame diagnostics and run constants."""

    times: FloatArray
    display_index: IntArray
    display_x: FloatArray
    psi: ComplexArray
    norm_error: FloatArray
    energy_drift: FloatArray
    continuity_residual: FloatArray
    edge_probability: FloatArray | None
    mean_x: FloatArray
    sigma_x: FloatArray
    regions: Mapping[str, FloatArray]
    flux: Mapping[str, FloatArray]
    first_edge_frame: int | None
    energy0: float
    e_ref: float
    dt: float
    substeps: int
    steps: int
    energy_spread: float


def gaussian_packet(grid: Grid1D, *, x0: float, sigma0: float, k0: float) -> ComplexArray:
    """`exp(-(x - x0)² / (4 sigma0²) + i k0 x)` on the unknowns, normalised with `grid.norm`.

    Raises:
        ValueError: `sigma0` is not positive, or the packet has no weight on the grid.
    """

    if not sigma0 > 0.0 or not math.isfinite(sigma0):
        raise ValueError("sigma0 must be positive and finite")
    x = grid.coordinates
    with np.errstate(under="ignore"):
        psi = np.exp(-((x - x0) ** 2) / (4.0 * sigma0**2) + 1j * k0 * x)
    norm = grid.norm(psi)
    if not norm > 0.0 or not math.isfinite(norm):
        raise ValueError("the packet has no weight on the grid")
    return np.asarray(psi / norm, dtype=np.complex128)


def _norm_error(rho: FloatArray, dx: float) -> float:
    """`|sum rho dx - 1|`, the norm error of one iterate."""

    return abs(float(np.sum(rho)) * dx - 1.0)


def _display_index(grid: Grid1D, max_display_points: int) -> IntArray:
    if isinstance(grid, DirichletGrid1D):
        cells, last = grid.points + 1, grid.points + 1
    else:
        cells, last = grid.points, grid.points - 1
    stride = math.ceil(cells / (max_display_points - 1))
    index = np.arange(0, last + 1, stride, dtype=np.int64)
    if index[-1] != last:
        index = np.append(index, np.int64(last))
    return index


def _validated_inputs(
    grid: Grid1D,
    potential: FloatArray,
    psi0: ComplexArray,
    dt: float,
    substeps: int,
    max_display_points: int,
) -> tuple[FloatArray, ComplexArray, float, int]:
    values = np.asarray(potential, dtype=np.float64)
    state = np.asarray(psi0, dtype=np.complex128)
    if values.shape != (grid.points,) or state.shape != (grid.points,):
        raise ValueError(f"potential and psi0 must have shape ({grid.points},)")
    if not np.all(np.isfinite(values)) or not np.all(np.isfinite(state)):
        raise ValueError("potential and psi0 must be finite")
    if isinstance(dt, bool) or not isinstance(dt, Real) or not 0.0 < float(dt) < math.inf:
        raise ValueError("dt must be positive and finite")
    if isinstance(substeps, bool) or not isinstance(substeps, Integral) or int(substeps) < 1:
        raise ValueError("substeps must be a positive integer")
    if (
        isinstance(max_display_points, bool)
        or not isinstance(max_display_points, Integral)
        or int(max_display_points) < 2
    ):
        raise ValueError("max_display_points must be an integer >= 2")
    return values, state, float(dt), int(substeps)


def _cut_indices(grid: Grid1D, cuts: Mapping[str, float]) -> dict[str, int]:
    indices: dict[str, int] = {}
    x = grid.coordinates
    for name, position in cuts.items():
        index = int(np.argmin(np.abs(x - position)))
        if not grid.is_node(position) or abs(x[index] - position) > 1e-9 * grid.dx:
            raise ValueError(f"cut {name!r} at x = {position:g} is not an interior grid node")
        indices[name] = index
    return indices


def _edge_weights(grid: DirichletGrid1D) -> FloatArray:
    zone = max(EDGE_ZONE_FRACTION * (grid.x_max - grid.x_min), _EDGE_ZONE_MIN_CELLS * grid.dx)
    left = region_weights(grid, grid.x_min, grid.x_min + zone)
    right = region_weights(grid, grid.x_max - zone, grid.x_max)
    return np.asarray(left + right, dtype=np.float64)


def _moments(grid: Grid1D, rho: FloatArray) -> tuple[float, float]:
    x = grid.coordinates
    total = float(np.sum(rho))
    if isinstance(grid, PeriodicGrid1D):
        length = grid.x_max - grid.x_min
        angle = 2.0 * math.pi * (x - grid.x_min) / length
        phase = float(np.angle(np.sum(rho * np.exp(1j * angle))))
        mean = grid.x_min + (phase % (2.0 * math.pi)) * length / (2.0 * math.pi)
        distance = (x - mean + 0.5 * length) % length - 0.5 * length
        return mean, math.sqrt(float(np.sum(rho * distance**2)) / total)
    mean = float(np.sum(rho * x)) / total
    return mean, math.sqrt(float(np.sum(rho * (x - mean) ** 2)) / total)


def _evolve(
    grid: Grid1D,
    psi0: ComplexArray,
    *,
    dt: float,
    substeps: int,
    step: _Step,
    energy: Callable[[ComplexArray], float],
    current: _Current,
    energy0: float,
    energy_spread: float,
    edge: FloatArray | None,
    regions: Iterable[Region],
    cuts: Mapping[str, float],
    max_display_points: int,
) -> EvolutionResult:
    dx = grid.dx
    steps = (_FRAMES - 1) * substeps
    duration = steps * dt
    times = np.arange(_FRAMES, dtype=np.float64) * duration / (_FRAMES - 1)
    region_list = tuple(regions)
    if len({region.id for region in region_list}) != len(region_list):
        raise ValueError("region ids must be unique")
    region_weight = {
        region.id: region_weights(grid, region.lower, region.upper) for region in region_list
    }
    cut_index = _cut_indices(grid, cuts)
    display_index = _display_index(grid, max_display_points)
    if isinstance(grid, DirichletGrid1D):
        display_x = grid.nodes[display_index]
    else:
        display_x = grid.coordinates[display_index]

    norm_error = np.zeros(_FRAMES)
    energy_drift = np.zeros(_FRAMES)
    residual = np.zeros(_FRAMES)
    edge_probability = None if edge is None else np.zeros(_FRAMES)
    mean_x = np.zeros(_FRAMES)
    sigma_x = np.zeros(_FRAMES)
    region_series = {name: np.zeros(_FRAMES) for name in region_weight}
    flux_series = {name: np.zeros(_FRAMES) for name in cut_index}
    flux_total = dict.fromkeys(cut_index, 0.0)
    psi_frames = np.zeros((_FRAMES, display_index.size), dtype=np.complex128)
    energy_scale = max(abs(energy0), _ENERGY_FLOOR)

    def record(frame: int, state: ComplexArray, rho: FloatArray) -> None:
        restored = np.exp(-1j * energy0 * times[frame]) * state
        if isinstance(grid, DirichletGrid1D):
            restored = np.concatenate([[0.0], restored, [0.0]])
        psi_frames[frame] = restored[display_index]
        mean_x[frame], sigma_x[frame] = _moments(grid, rho)
        for name, weight in region_weight.items():
            region_series[name][frame] = float(weight @ rho) * dx
        for name in cut_index:
            flux_series[name][frame] = flux_total[name]

    psi = psi0.copy()
    rho = np.abs(psi) ** 2
    norm_error[0] = _norm_error(rho, dx)
    if edge_probability is not None and edge is not None:
        edge_probability[0] = float(edge @ rho) * dx
    record(0, psi, rho)
    max_rate = 0.0
    max_density = float(rho.max())
    for frame in range(1, _FRAMES):
        for _ in range(substeps):
            following = step(psi)
            rho_following = np.abs(following) ** 2
            divergence, edge_current = current(0.5 * (psi + following))
            rate = (rho_following - rho) / dt
            residual[frame] = max(residual[frame], float(np.max(np.abs(rate + divergence))))
            max_rate = max(max_rate, float(np.max(np.abs(rate))))
            max_density = max(max_density, float(rho_following.max()))
            norm_error[frame] = max(norm_error[frame], _norm_error(rho_following, dx))
            drift = abs(energy(following) - energy0) / energy_scale
            energy_drift[frame] = max(energy_drift[frame], drift)
            if edge_probability is not None and edge is not None:
                edge_probability[frame] = max(
                    edge_probability[frame], float(edge @ rho_following) * dx
                )
            for name, index in cut_index.items():
                flux_total[name] += dt * float(edge_current[index])
            psi, rho = following, rho_following
        record(frame, psi, rho)
    scale = max(max_rate, max_density / duration)
    first_edge_frame: int | None = None
    if edge_probability is not None:
        above = np.flatnonzero(edge_probability > EDGE_THRESHOLD)
        first_edge_frame = int(above[0]) if above.size else None
    return EvolutionResult(
        times=times,
        display_index=display_index,
        display_x=np.asarray(display_x, dtype=np.float64),
        psi=psi_frames,
        norm_error=norm_error,
        energy_drift=energy_drift,
        continuity_residual=residual / scale,
        edge_probability=edge_probability,
        mean_x=mean_x,
        sigma_x=sigma_x,
        regions=region_series,
        flux=flux_series,
        first_edge_frame=first_edge_frame,
        energy0=energy0,
        e_ref=energy0,
        dt=dt,
        substeps=substeps,
        steps=steps,
        energy_spread=energy_spread,
    )


def crank_nicolson(
    grid: Grid1D,
    potential: FloatArray,
    psi0: ComplexArray,
    *,
    dt: float,
    substeps: int,
    wall_kind: WallKind,
    regions: Iterable[Region] = (),
    cuts: Mapping[str, float] = _NO_CUTS,
    max_display_points: int = 1024,
) -> EvolutionResult:
    """Propagate `psi0` for `120 * substeps` Crank-Nicolson steps of `dt` with `H - E_ref`.

    `wall_kind` is `"physical"` or `"computational"` on a Dirichlet grid and
    `"periodic"` on a periodic grid; only computational walls get an edge probability.
    `cuts` maps a flux id to an interior node.

    Raises:
        ValueError: mismatched shapes, a non-finite input, a wall kind that does
            not fit the grid, a cut that is not an interior node, or duplicate
            region ids.
    """

    values, state, step_size, count = _validated_inputs(
        grid, potential, psi0, dt, substeps, max_display_points
    )
    periodic = isinstance(grid, PeriodicGrid1D)
    if periodic != (wall_kind == "periodic") or wall_kind not in (
        "physical",
        "computational",
        "periodic",
    ):
        raise ValueError("wall_kind must be 'periodic' exactly when the grid is periodic")
    dx = grid.dx
    hamiltonian = csc_matrix(-0.5 * grid.laplacian() + diags(values))
    applied = hamiltonian @ state
    energy0 = float(np.real(np.vdot(state, applied))) * dx
    spread = math.sqrt(max(float(np.real(np.vdot(applied, applied))) * dx - energy0**2, 0.0))
    unit = identity(grid.points, dtype=np.complex128, format="csc")
    shifted = hamiltonian - energy0 * unit
    solver = splu(csc_matrix(unit + 0.5j * step_size * shifted))
    explicit = csc_matrix(unit - 0.5j * step_size * shifted)

    def step(psi: ComplexArray) -> ComplexArray:
        return np.asarray(solver.solve(explicit @ psi), dtype=np.complex128)

    def energy(psi: ComplexArray) -> float:
        return float(np.real(np.vdot(psi, hamiltonian @ psi))) * dx

    def current(bar: ComplexArray) -> tuple[FloatArray, FloatArray]:
        if periodic:
            edges = np.imag(np.conj(bar) * np.roll(bar, -1)) / dx
            divergence = (edges - np.roll(edges, 1)) / dx
            at_nodes = 0.5 * (edges + np.roll(edges, 1))
        else:
            padded = np.concatenate([[0.0], bar, [0.0]])
            edges = np.imag(np.conj(padded[:-1]) * padded[1:]) / dx
            divergence = (edges[1:] - edges[:-1]) / dx
            at_nodes = 0.5 * (edges[1:] + edges[:-1])
        return np.asarray(divergence, dtype=np.float64), np.asarray(at_nodes, dtype=np.float64)

    edge = (
        _edge_weights(grid)
        if isinstance(grid, DirichletGrid1D) and wall_kind == "computational"
        else None
    )
    return _evolve(
        grid,
        state,
        dt=step_size,
        substeps=count,
        step=step,
        energy=energy,
        current=current,
        energy0=energy0,
        energy_spread=spread,
        edge=edge,
        regions=regions,
        cuts=cuts,
        max_display_points=int(max_display_points),
    )
```

- [ ] **Step 4: Document the module.** In `docs/reference/physics-api.md`, insert these lines
  immediately before the line `## Static export`:

```markdown
## One-dimensional time evolution

::: quviz.solvers.propagate

```

  In `tests/test_mkdocs_system.py`, in the same `modules` set, replace the line
  `        "quviz.solvers.potentials",` with:

```python
        "quviz.solvers.potentials",
        "quviz.solvers.propagate",
```

- [ ] **Step 5: Run the tests and see them pass**

Run: `uv run --locked --no-sync --group docs pytest tests/test_one_d_propagate.py tests/test_mkdocs_system.py -q`
Expected: `34 passed` (24 propagation tests, 10 MkDocs system tests), in about 3 s. What they pin:
121 frames at `f·T/120`; the display rule (M = 2047 cells → stride 3, 684 points, both boundary
nodes, ψ = 0 there; periodic 2048 → 684); CN time order 2 against `expm_multiply` (±0.01);
norm, energy and continuity ≤ 1e-11 on the free packets; an injected mid-interval spike appears
in frame 2; the continuity residual on un-restored iterates ≤ 1e-11 while restored iterates give
≥ 1e-4 (free packet k = 4, E_ref ≈ 8.004); the fixed scale S keeps `well-superposition` states 1
and 1-2 ≤ 1e-10 while the per-step scale fails; ⟨x⟩(0) = −32/9π² for the 1-2 beat; the flux
identity per frame ≤ 1e-11; the edge zone first exceeds 1e-6 at frame 95 for free packet (4, 0.2)
and never for (2, 0.2) (≤ 1e-9); null edge series on physical walls and periodic grids; the E_ref
guard (coherent state, one step per frame: 0.4151 shifted, 2.4929 unshifted naive loop,
⟨x⟩(4π) = 2.8883); 10 steps per frame 0.0067.

- [ ] **Step 6: Gates and commit**

```bash
uv run --locked ruff format src/quviz/solvers/propagate.py tests/test_one_d_propagate.py tests/test_mkdocs_system.py
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy
uv run --locked --group docs pytest --cov=quviz --cov-report=term-missing -q
uv run --locked --group docs mkdocs build --strict
git add src/quviz/solvers/propagate.py tests/test_one_d_propagate.py tests/test_mkdocs_system.py docs/reference/physics-api.md
git commit -m "feat(solvers): propagate 1D states with shifted Crank-Nicolson and a per-step conservation ledger" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

Expected: `All checks passed!`; no file would be reformatted; `Success: no issues found in 42
source files`; pytest all passed (24 more tests), coverage ≥ 85%; mkdocs `Documentation built`.

---

### Task A8: Strang split-operator (`split_operator`) and the TDSE gate flip

Complexity: integration

**Files:**
- Modify: `src/quviz/solvers/propagate.py` (docstring bullet, append `split_operator`)
- Test: `tests/test_one_d_propagate.py` (module docstring, append)
- Modify: `docs/reference/quality-gates.md` (the `TDSE` bullet)

**Interfaces:**
- Consumes (A1, A7): `PeriodicGrid1D.wavenumbers`, `_validated_inputs`, `_evolve`, `_NO_CUTS`,
  `Region`, `EvolutionResult`; `quviz.physics.one_dimensional.periodized_gaussian_density`,
  `free_gaussian_width`, `coherent_state_mean` in tests.
- Produces: `split_operator(grid: PeriodicGrid1D, potential: FloatArray, psi0: ComplexArray, *, dt: float, substeps: int, regions: Iterable[Region] = (), cuts: Mapping[str, float] = _NO_CUTS, max_display_points: int = 1024) -> EvolutionResult`
  (Strang `V/2 − T − V/2` with `V − E_ref`; spectral `<H>`, spectral current and flux; edge
  probability always `None`; `ValueError` for a non-periodic grid).

- [ ] **Step 1: Write the failing tests.** In `tests/test_one_d_propagate.py`, replace the module
  docstring (the first seven lines):

```python
"""Time evolution: Crank-Nicolson against independent references (spec §7 item 4).

The references here are `scipy.sparse.linalg.expm_multiply` on the same discrete
Hamiltonian (time error only), the closed forms of `quviz.physics.one_dimensional`,
and short naive CN loops written in this file for the regression guards (E_ref
shift, per-step continuity scale).
"""
```

  with:

```python
"""Time evolution: Crank-Nicolson and split-operator against independent references.

The references here (spec §7 item 4) are `scipy.sparse.linalg.expm_multiply` and a
dense eigen-decomposition of the same discrete Hamiltonian (time error only), the
closed forms of `quviz.physics.one_dimensional`, and short naive CN loops written
in this file for the regression guards (E_ref shift, per-step continuity scale).
"""
```

  Then append this to the end of the file, separated by two blank lines:

```python
def _coherent_split(substeps: int) -> EvolutionResult:
    grid = PeriodicGrid1D(-10.0, 10.0, 256)
    psi0 = gaussian_packet(grid, x0=3.0, sigma0=1.0 / math.sqrt(2.0), k0=0.0)
    return propagate.split_operator(
        grid,
        HarmonicPotential(1.0).sample(grid),
        psi0,
        dt=(math.pi / 30.0) / substeps,
        substeps=substeps,
    )


def test_split_operator_is_second_order_in_time_against_exact_spectral_propagation() -> None:
    grid = PeriodicGrid1D(-10.0, 10.0, 128)
    potential = HarmonicPotential(1.0).sample(grid)
    psi0 = gaussian_packet(grid, x0=2.0, sigma0=0.8, k0=1.0)
    k = grid.wavenumbers()
    kinetic = np.fft.ifft(0.5 * k[:, None] ** 2 * np.fft.fft(np.eye(128), axis=0), axis=0)
    energies, vectors = np.linalg.eigh(kinetic + np.diag(potential))
    exact = vectors @ (np.exp(-2.4j * energies) * (vectors.conj().T @ psi0))
    errors = []
    for substeps in (1, 2, 4):
        result = propagate.split_operator(
            grid, potential, psi0, dt=2.4 / (120 * substeps), substeps=substeps
        )
        errors.append(grid.norm(result.psi[-1] - exact))
    orders = [math.log2(errors[i] / errors[i + 1]) for i in range(2)]
    assert orders == pytest.approx([2.0, 2.0], abs=0.01)


def test_split_energy_wobble_is_spectral_and_scales_as_dt_squared() -> None:
    one, ten = _coherent_split(1), _coherent_split(10)
    assert one.energy0 == pytest.approx(5.0, abs=1e-12)
    assert round(float(one.energy_drift.max()), 6) == 0.002467
    assert round(float(one.energy_drift.max()) * one.energy0, 5) == 0.01234
    assert round(float(ten.energy_drift.max()) * ten.energy0, 7) == 0.0001234
    assert one.energy_drift.max() / ten.energy_drift.max() == pytest.approx(100.0, rel=0.05)
    assert round(_max_mean_deviation(one), 4) == 0.0151
    assert round(_max_mean_deviation(ten), 5) == 0.00015
    assert one.norm_error.max() <= 1e-12


@pytest.mark.parametrize(("k0", "centre"), [(2.0, 14.0), (4.0, 38.0)])
def test_split_operator_is_exact_in_time_without_a_potential(k0: float, centre: float) -> None:
    grid = PeriodicGrid1D.from_spacing(-40.0, 40.0, 0.2)
    psi0 = gaussian_packet(grid, x0=-10.0, sigma0=2.0, k0=k0)
    coarse = propagate.split_operator(grid, np.zeros(grid.points), psi0, dt=0.05, substeps=2)
    fine = propagate.split_operator(grid, np.zeros(grid.points), psi0, dt=0.025, substeps=4)
    assert np.max(np.abs(coarse.psi - fine.psi)) <= 1e-12
    density = od.periodized_gaussian_density(
        grid.coordinates, 12.0, period=80.0, x0=-10.0, sigma0=2.0, k0=k0
    )
    l2 = math.sqrt(float(np.sum((np.abs(coarse.psi[-1]) ** 2 - density) ** 2)) * grid.dx)
    assert l2 <= 1e-9
    assert coarse.mean_x[-1] == pytest.approx(centre, abs=1e-9)
    assert coarse.sigma_x[-1] == pytest.approx(od.free_gaussian_width(2.0, 12.0), rel=1e-9)
    assert coarse.energy_drift.max() <= 1e-12


def test_split_operator_needs_a_periodic_grid() -> None:
    grid = DirichletGrid1D.from_spacing(-10.0, 10.0, 0.5)
    psi0 = gaussian_packet(grid, x0=0.0, sigma0=1.0, k0=0.0)
    with pytest.raises(ValueError, match="PeriodicGrid1D"):
        propagate.split_operator(grid, np.zeros(grid.points), psi0, dt=0.1, substeps=1)  # type: ignore[arg-type]


def test_split_operator_has_no_edge_zone_and_uses_the_same_display_rule() -> None:
    periodic = PeriodicGrid1D(0.0, 2048.0, 2048)
    ring = propagate.split_operator(
        periodic,
        np.zeros(2048),
        gaussian_packet(periodic, x0=2040.0, sigma0=5.0, k0=0.0),
        dt=1.0,
        substeps=1,
    )
    assert ring.edge_probability is None
    assert ring.first_edge_frame is None
    assert ring.display_index[-2:].tolist() == [2046, 2047]
    assert ring.display_index.size == 684
```

- [ ] **Step 2: Run the tests and see them fail**

Run: `uv run --locked --no-sync pytest tests/test_one_d_propagate.py -q`
Expected: `6 failed, 24 passed` (`AttributeError: module 'quviz.solvers.propagate' has no
attribute 'split_operator'`).

- [ ] **Step 3: Implement.** Two edits to `src/quviz/solvers/propagate.py`.

  (a) In the module docstring, insert these lines immediately after the line
  `  continuity residual vanish identically.` (the last line of the `crank_nicolson` bullet):

```text
- `split_operator` is Strang splitting `V/2 - T - V/2` on a periodic grid, with the
  kinetic step exact in FFT space; it propagates `V - E_ref` the same way. Its
  `<H>` uses the spectral kinetic energy and its current is spectral, so its
  continuity residual is O(Δt²) rather than zero; the flux through a cut is the
  spectral current at the cut node.
```

  (b) Append this function to the end of the file, after `crank_nicolson`, separated by two
  blank lines:

```python
def split_operator(
    grid: PeriodicGrid1D,
    potential: FloatArray,
    psi0: ComplexArray,
    *,
    dt: float,
    substeps: int,
    regions: Iterable[Region] = (),
    cuts: Mapping[str, float] = _NO_CUTS,
    max_display_points: int = 1024,
) -> EvolutionResult:
    """Propagate `psi0` for `120 * substeps` Strang steps `V/2 - T - V/2` of `dt` on a ring.

    The kinetic step is exact in FFT space, so with `V = 0` the scheme is exact
    in time. `<H>` uses the spectral kinetic energy; the flux through a cut is
    the spectral current at that node.

    Raises:
        ValueError: `grid` is not periodic, mismatched shapes, a non-finite input,
            a cut that is not a grid node, or duplicate region ids.
    """

    if not isinstance(grid, PeriodicGrid1D):
        raise ValueError("split_operator needs a PeriodicGrid1D")
    values, state, step_size, count = _validated_inputs(
        grid, potential, psi0, dt, substeps, max_display_points
    )
    dx = grid.dx
    k = grid.wavenumbers()
    kinetic_symbol = 0.5 * k**2

    def kinetic(psi: ComplexArray) -> ComplexArray:
        return np.asarray(np.fft.ifft(kinetic_symbol * np.fft.fft(psi)), dtype=np.complex128)

    applied = kinetic(state) + values * state
    energy0 = float(np.real(np.vdot(state, applied))) * dx
    spread = math.sqrt(max(float(np.real(np.vdot(applied, applied))) * dx - energy0**2, 0.0))
    half_potential = np.exp(-0.5j * step_size * (values - energy0))
    kinetic_step = np.exp(-1j * step_size * kinetic_symbol)

    def step(psi: ComplexArray) -> ComplexArray:
        inner = np.fft.ifft(kinetic_step * np.fft.fft(half_potential * psi))
        return np.asarray(half_potential * inner, dtype=np.complex128)

    def energy(psi: ComplexArray) -> float:
        return float(np.real(np.vdot(psi, kinetic(psi) + values * psi))) * dx

    def current(bar: ComplexArray) -> tuple[FloatArray, FloatArray]:
        gradient = np.fft.ifft(1j * k * np.fft.fft(bar))
        flow = np.imag(np.conj(bar) * gradient)
        divergence = np.real(np.fft.ifft(1j * k * np.fft.fft(flow)))
        return np.asarray(divergence, dtype=np.float64), np.asarray(flow, dtype=np.float64)

    return _evolve(
        grid,
        state,
        dt=step_size,
        substeps=count,
        step=step,
        energy=energy,
        current=current,
        energy0=energy0,
        energy_spread=spread,
        edge=None,
        regions=regions,
        cuts=cuts,
        max_display_points=int(max_display_points),
    )
```

- [ ] **Step 4: Run the tests and see them pass**

Run: `uv run --locked --no-sync pytest tests/test_one_d_propagate.py -q`
Expected: `30 passed`. What the new tests pin: split time order 2 against exact spectral
propagation (±0.01); coherent state on the periodic [−10, 10), N = 256: relative energy wobble
rounds to 0.002467 (absolute 0.01234 Ha) with 1 step per frame and 0.0001234 Ha with 10, ratio
100 ± 5 %, ⟨x⟩ deviation 0.0151 and 0.00015; with V = 0 the scheme is exact in time (Δt and Δt/2
agree to 1e-12, L2 against the periodized Gaussian ≤ 1e-9, circular ⟨x⟩(12) = 14 and 38 across
the seam, width `free_gaussian_width(2, 12)`); no edge zone on a ring.

- [ ] **Step 5: Flip the quality-gates bullet.** In `docs/reference/quality-gates.md`, replace
  the line:

```text
- 🕒 TDSE 检查范数、能量和连续性残差（定态退化情形 $\nabla\cdot\mathbf j=0$ 已门禁，见下）。
```

  with:

```text
- ✅ TDSE 检查范数、能量和连续性残差 — `tests/test_one_d_propagate.py`；Crank–Nicolson 与 Strang 分裂算符逐步计算范数误差、$\langle H\rangle$ 相对漂移（各用自身的动能算符）与连续性残差，帧值取帧间隔内所有步的最大值（注入的帧间尖峰必须出现在帧值上）；连续性残差对未补相位的迭代量计算，并以整次运行固定的尺度归一；CN 的三项不超过 $10^{-11}$，经节点切割的通量恒等式逐帧不超过 $10^{-11}$，对照 `expm_multiply` 为时间二阶；分裂算符为时间二阶、能量起伏随 $\Delta t^2$ 缩放、$V=0$ 时在时间上精确（定态退化情形 $\nabla\cdot\mathbf j=0$ 已门禁，见下）。
```

  After this edit the section must read, in order: ✅ grid, ✅ weights, ✅ box/grid convergence,
  🕒 Coulomb origin (unchanged, M3), ✅ degenerate naming, ✅ TDSE.

- [ ] **Step 6: Whole-part check.** Run all Part A tests together and confirm the time budget:

Run: `uv run --locked --no-sync --group docs pytest tests/test_grid.py tests/test_one_d_references.py tests/test_one_d_potentials.py tests/test_one_d_eigen.py tests/test_one_d_propagate.py tests/test_mkdocs_system.py tests/test_docs_integrity.py -q --durations=5`
Expected: `204 passed` in under 15 s (measured 6.4 s); no listed duration above 0.3 s.

Run: `uv run --locked --no-sync python -c "import ast,sys; t=ast.parse(open('src/quviz/physics/one_dimensional.py',encoding='utf-8').read()); names=[a.module or '' for a in ast.walk(t) if isinstance(a, ast.ImportFrom)]+[n.name for a in ast.walk(t) if isinstance(a, ast.Import) for n in a.names]; bad=[n for n in names if 'solvers' in n]; print(bad); sys.exit(1 if bad else 0)"`
Expected: `[]` (the closed forms stay independent of the solvers).

- [ ] **Step 7: Gates and commit**

```bash
uv run --locked ruff format src/quviz/solvers/propagate.py tests/test_one_d_propagate.py
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy
uv run --locked --group docs pytest --cov=quviz --cov-report=term-missing -q
uv run --locked --group docs mkdocs build --strict
git add src/quviz/solvers/propagate.py tests/test_one_d_propagate.py docs/reference/quality-gates.md
git commit -m "feat(solvers): add the Strang split-operator and gate TDSE norm, energy and continuity" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

Expected: `All checks passed!`; no file would be reformatted; `Success: no issues found in 42
source files`; pytest all passed (6 more tests; 1829 in total on base `3e7524a` plus
Part A), coverage ≥ 85% (measured 94.30%); mkdocs `Documentation built`.

---

## Contract questions

Each item is a detail the contracts file leaves open or gets wrong. Part A implements the choice
shown (it is binding for A); none adds a cross-part name. Proposed amendments for the
contracts "Amendments" section are in bold.

1. **Spec §6 `ring` row, m = 1 current difference.** The spec prints "−0.08 %"; the discrete edge
   current `sin(mΔx)/(2πΔx)` (the contract's `RingStates.current`) differs from `m/2π` by
   −0.16 %, −0.64 %, −1.44 % for m = 1, 2, 3 at N = 64 (the spec-review evidence
   0.158899 vs 0.159155 is also −0.16 %). **Amend spec §6 to "−0.16 %、−0.64 %、−1.44 %"; Parts B
   and E use −0.16 %.** A6 pins the three values.
2. **`Refinement.observed_order` when the ladder changes direction.** The contract gives only the
   resolution floor. A also returns `None` when `(E(dx) − E(dx/2))` and `(E(dx/2) − E(dx/4))`
   have opposite signs (the logarithm is undefined). **Amend: "None unless |E(dx/2)−E(dx/4)| >
   max(1e-9, 100·eps·‖H_{dx/4}‖₁) and both differences have the same sign".** In the static
   combinations this happens only for box states (finite well V₀ = 0.5 box 8, levels 1–2;
   V₀ = 20 box 32, levels 5 and 7), which B excludes from the order check anyway.
3. **`BoxEstimate.below_precision` norm.** "100·eps·‖H‖₁" does not say which H. A uses the largest
   `operator_norm_1` over the four grids that enter `E_R(X)` and `E_R(2X)` (box and doubled box at
   dx and dx/2). **Amend accordingly.**
4. **`cuts` default.** The contract writes `cuts: Mapping[str, float] = {}`; ruff B006 forbids a
   mutable default, so A uses an immutable empty `MappingProxyType`. Callers see no difference.
   **Amend the signature text to `cuts: Mapping[str, float] = _NO_CUTS` (an empty `MappingProxyType`).**
5. **`mean_x` / `sigma_x` on a periodic grid.** The contract is silent; spec §6 `ring-packet`
   needs the circular centroid ("圆周质心 38.000，跨接缝"). A: circular mean mapped into
   `[x_min, x_max)`; `sigma_x` = RMS minimum-image distance from it (A8 pins 14.000, 38.000 and
   `free_gaussian_width(2, 12)`). **Amend `EvolutionResult` comment.**
6. **`split_operator` also shifts by E_ref.** It propagates `V − E_ref` and restores the phase on
   the frames, exactly like CN, so `e_ref == energy0` for both schemes and both continuity
   residuals use un-restored iterates. **Amend: say so under `split_operator`.**
7. **Flux for split-operator.** `flux` accumulates `Δt · J(c)` with the spectral current at the
   cut node; the identity `P_R(t) − P_R(0) = Φ(t)` is exact (≤ 1e-11) only for CN, where A7 pins
   it. The static `barrier` experiment is CN, so nothing downstream depends on a split flux
   identity. **Amend the `flux` comment.**
8. **Edge-zone width.** "at least 3 nodes" is implemented as a zone of `max(0.05·L, 3·dx)` per
   side, weighted with `region_weights` (so a cut on a node counts ½). All static combinations
   use 5 % (≥ 20 cells). **Amend `EDGE_ZONE_FRACTION` comment.**
9. **Harmonic forbidden probability has no closed form in the contract list**, but B's
   `forbidden` overlay needs a `解析解` reference per level (spec §4.4; n = 0 gives erfc 1 =
   0.1573). A adds no name. **Proposed: add `harmonic_outside_probability(n: int, omega: float) ->
   float` to `quviz.physics.one_dimensional` in a later Part A follow-up.** Until then B can
   integrate `harmonic_eigenfunction(n, x, omega) ** 2` beyond `harmonic_turning_point` with
   `scipy.integrate.quad`, exactly as A4's test does (n = 1: 0.111610, n = 2: 0.095069).
10. **Double well with `sep = 0`.** Both live lattices include `sep = 0`, where the two wells
    touch. `PiecewiseConstantPotential` requires strictly increasing edges, so B must build the
    merged well `edges=(-1.0, 1.0), values=(0.0, -depth, 0.0)` for `sep == 0`; A2 pins
    `double_well_levels(10, 1, 0, 3) == finite_well_levels(10, 1)`.
11. **Double-well live lattice meets the near-degenerate rule.** Scanning `double_well_levels`
    at depth 2, 3, 4, 5, 10, 15, 20, 25 and 30 over `sep = 0.05 … 3` (step 0.05), a bound-pair
    gap first drops below 1e-8 Ha at `sep = 2.95` for depth 25 and `sep = 2.65` for depth 30;
    no scanned depth ≤ 20 reaches it (depths 21–24 were not scanned). `dirichlet_bound_states`
    then refuses with `ScientificComputationError` (a 422). **B's catalogue task must either
    tighten the `double-well` live lattice (for example `sep ≤ 2.5`) or document those 422s.**
    Also, depth < π²/2 ≈ 4.93 binds only one level per well, so `double_well_levels(depth, 1,
    sep, 4)` raises `ValueError` there: B must ask the reference for the bound count only.
12. **Parameter types the contract leaves open:** `finite_well_outside_probability(..., parity:
    Literal["even", "odd"])`; `momentum_averaged_transmission` integrates the normalised Gaussian
    over k > 0 only, without renormalising to the k > 0 mass; `PiecewiseConstantPotential` with no
    edges is a constant potential whose `knots()` is `((), ())` (B decides whether a constant V
    gets `potential_knots: null`); `evaluate` treats a position within `1e-12·max(1, |edge|)` of
    an edge as on it, so linspace display nodes that coincide with a jump get the two-sided mean.
13. **Spec §6 `free-packet` ⟨x⟩(12) after the shift.** The shifted CN gives 13.3359, 13.8328,
    13.9581 (k = 2, Δx = 0.2 / 0.1 / 0.05); the spec prints 13.335 / 13.832 / 13.958 (truncated,
    and it already says "移位后重钉"). B's pins should use 13.336 / 13.833 / 13.958 when rounding
    to three decimals. The first edge frames 95 / 85 / 82 for k = 4 and max ≤ 3.93e-10 for k = 2
    are reproduced exactly.
