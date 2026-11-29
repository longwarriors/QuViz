# Part B: One-Dimensional Lab — Catalogue, Payloads, HTTP Routes and Static Export (M2) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Serve the eleven-experiment one-dimensional lab from Python — a data catalogue, typed and byte-deterministic payloads carrying every number with its evidence and the server's verdicts, three `/api/one-d/*` GET routes, the static-export plumbing that replays them onto Pages (spec format 2 with `one_d`, `catalog-one-d.json`), committed 1D fixtures, and the BD-1 input-fingerprint guard for `build_pages.py --skip-data`.

**Architecture:** `quviz.lab1d.catalog` is pure data (parameters, live lattices, static values, views, overlays, headline metric ids, deliberate demos) and imports nothing numerical. `quviz.lab1d.builders` turns a validated parameter set into a pydantic model from `quviz.lab1d.models`, calling Part A's `quviz.solvers.*` and `quviz.physics.one_dimensional`; it also sizes a request without solving (`stationary_workload`, `evolution_workload`). `quviz.api.one_d` validates the query against the catalogue, runs the workload guard before any solve, calls the builders through module-level names and maps every scientific refusal to a 422 with a Chinese `detail`. The static exporter fetches `GET /api/one-d/catalog` in `plan`, Part D's enumerator expands the 49 static combinations, and `render` replays them unchanged. `scripts/build_pages.py` records an input fingerprint in `build/pages/data/inputs.json` and refuses stale data under `--skip-data`.

**Tech Stack:** Python 3.12, numpy 2.5, scipy 1.18, pydantic 2.13, FastAPI 0.141 (Starlette 1.6), pytest with `fastapi.testclient`; TypeScript 5.9 + vitest 3 for the one web module this part owns (`web/src/api/staticCatalog.ts`); `scripts/build_pages.py` stays standard-library only.

**Spec:** `design/specs/2026-09-26-m2-1d-lab-design.md` (§3 D1, D2, D6–D14, D22–D26; §4.2; §4.3; §5; §6; §7 items 6 and 7). Binding cross-part contracts: `design/plans/2026-09-26-contracts.md` ("Shared conventions", "B produces", "Static export, fixtures, BD-1", "Shared commands"). Where this plan deviates from or adds to the contracts, the section "Contract questions" at the end says so; every such point is planned against the contract as written unless the contract is impossible to satisfy.

## Global Constraints

- **Worktree and order.** Part B runs after Part A in the same worktree `../QuViz-wt-py` on branch `feat/m2-part-py` (contracts, "Part ownership and execution order"). Every Part A name this plan uses must already exist with the contract signature: `DirichletGrid1D`/`PeriodicGrid1D` (`from_spacing`, `nodes`, `coordinates`, `dx`, `points`, `is_node`, `norm`, `inner_product`), `HarmonicPotential`, `PiecewiseConstantPotential` (`edges`, `values`, `asymptotes`, `sampling`, `evaluate`, `sample`, `jumps_on_nodes`, `knots`), `dirichlet_bound_states`, `count_nodes`, `refine`, `box_error_estimate`, `ring_states`, `region_weights`, `crank_nicolson`, `split_operator`, `gaussian_packet`, `Region`, `EvolutionResult`, `EDGE_THRESHOLD`, and the closed forms of `quviz.physics.one_dimensional`. If one is missing or has another signature, stop and report; do not re-implement Part A here.
- **Provenance of every number.** All code blocks and every expected value in this plan were run on 2026-09-26 in a scratch worktree of `3e7524a`, against a stand-in of Part A written from the contract (not Part A's final code). If a pinned value misses its tolerance once Part A has landed, stop: compare Part A's implementation with the contract line the failing assertion depends on (edge band, `E_ref` shift, fixed continuity scale, cell-overlap weights, sign convention) and report the difference. Never widen a tolerance or re-pin a number to make a test pass.
- **Contracts win** over the spec on names, fields, paths and commands. Exact spellings used here: experiment ids `infinite-well, harmonic-oscillator, finite-well, double-well, ring, well-superposition, free-packet, ring-packet, coherent-state, barrier, double-well-tunnelling`; scheme ids `crank-nicolson, split-operator`; wall kinds `physical, computational, periodic`; warning ids `resolution, box, wall, time_step, split_energy, order, near_degenerate`; 121 frames with `times_au[f] = f * duration / 120`.
- **Units.** Electron atomic units (ħ = mₑ = 1). Field suffixes `_bohr`, `_hartree`, `_au`; unit strings `"bohr"`, `"hartree"`, `"hbar/hartree"`, `"bohr^-1/2"`, `"bohr^-1"` (two more are introduced and listed under Contract questions).
- **Determinism.** No timing fields, no randomness; the same request built twice gives identical bytes. Display arrays are `np.round(…, 6)`; diagnostics and metrics are not rounded.
- **Chinese UI text and ruff.** `RUF001` flags the full-width `，：（）` and the math signs `−`, `–` that Chinese UI text needs. Each production module that carries UI text (`src/quviz/lab1d/catalog.py`, `src/quviz/lab1d/builders.py`, `src/quviz/api/one_d.py`) starts with the line `# ruff: noqa: RUF001 -- the Chinese UI text below uses full-width punctuation on purpose.` (for `one_d.py`: `… Chinese refusal text …`). Tests and scripts use a per-line `# noqa: RUF001`. No other ruff rule is silenced.
- **Line endings.** Every file is LF (`.gitattributes` has `* text=auto eol=lf`). Use the Edit/Write tools; if a step uses a Python one-liner to write a file, it writes bytes (`Path.write_bytes(text.encode("utf-8"))`), never `open(p, "w")`, which writes CRLF on Windows.
- **Shell.** Commands are Git Bash from the repository root. Python: `uv run --locked …`. Node/npm: prefix every command with `export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && `; run direct vitest/tsc from `web/`, e.g. `(cd web && npm exec --no -- vitest run src/api/staticCatalog.test.ts)`.
- **Typing and lint.** mypy strict over `quviz` (tests and scripts are not type-checked), ruff `E F I B UP SIM RUF`, line length 100. Before each gate run `uv run --locked ruff check --fix <touched .py files>` and `uv run --locked ruff format <touched .py files>`.
- **Tests.** Zero skips (`tests/conftest.py`) and `xfail_strict`; never bypass either. Each new test module was shown failing before its implementation existed.
- **Test time.** Each static payload is built at most once per pytest session through the session-scoped `one_d_payload` fixture added to `tests/conftest.py` in Task B3. Measured with the stand-in solvers: all new Part B tests together take about 17 s without coverage and about 20 s under `--cov` (the 49 builds are about 15 s of that, the barrier and double-well-tunnelling runs dominate). The real figure depends on Part A's cost per time step; report it in the task report.
- **Pre-commit gate (CLAUDE.md).** A commit that touches `src/`, `tests/` or `scripts/` first runs, from the repository root:
  `uv run --locked ruff check .`, `uv run --locked ruff format --check .`, `uv run --locked mypy`, `uv run --locked --group docs pytest --cov=quviz --cov-report=term-missing -q` (coverage at least 85%; the prototype measured 94%). A commit that also touches `web/` first runs `npm --prefix web run test` and `npm --prefix web run typecheck` (with the PATH prefix). A commit that touches `docs/` also runs `uv run --locked --group docs mkdocs build --strict`, `uv run --locked --group docs python scripts/render_openapi_reference.py --check` and `uv run --locked --group docs python scripts/render_reference_index.py --check`.
- **No new dependencies**, Python or npm. No new `web/src` module, so `web/coverage-scope.json` is unchanged.
- **Commit trailer.** Every commit message ends with a blank line and `Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo`; each commit step does this with a second `-m`.

## Review Focus

1. **A live value that is on the lattice but numerically degenerate** — `exp=double-well&depth=30&sep=3` has a ground-pair gap of 6.6e-10 Ha. It must answer 422 with a string `detail`, never 500 (Task B5, `test_a_near_degenerate_pair_on_the_live_lattice_is_a_422_not_a_500`).
2. **Query strings the lab never sends** — a duplicated key, an unknown key, `2.0` versus `2`, `0.30000000000000004`, `nan`, `inf`, an empty `exp`. Each is a 422 with a Chinese reason or is canonicalised to the catalogue's lattice value (Tasks B1 and B5).
3. **A static combination the exporter would silently publish as a 422** — every one of the 49 must answer 200 through the real route, use at most 80% of its budget, and fire exactly its declared warnings (Task B6).
4. **A payload that drops a key or carries NaN** — nulls are always serialised, and NaN/Inf and ragged arrays are refused by the models before Starlette would answer 500 (Task B2).
5. **`--skip-data` after an input changed** — it must refuse before deleting anything; two consecutive `--skip-data` runs, and one after a failed `build:pages`, must still compare (Task B10).

## File Structure

| Path | Task | Responsibility |
|---|---|---|
| `src/quviz/lab1d/__init__.py` | B1 | Package docstring only (re-exports nothing) |
| `src/quviz/lab1d/catalog.py` | B1, B6 | The eleven experiments as data; lattice checks; `parse_values`; the deliberate-demo table (B6) |
| `src/quviz/lab1d/models.py` | B2 | Pydantic payload contract with finiteness and parallel-length validators |
| `src/quviz/lab1d/builders.py` | B3, B4 | `catalog_models`, `stationary_workload`, `build_stationary` (B3); `evolution_workload`, `build_evolution` (B4) |
| `src/quviz/api/one_d.py` | B5 | `APIRouter(prefix="/api/one-d")`: catalogue, stationary, evolution; validation, guard, 422 mapping |
| `src/quviz/api/app.py` | B5 | `include_router(one_d_router)` |
| `src/quviz/export/catalog_spec.py` | B8 | `SPEC_FORMAT = "quviz-static-spec/2"`, `OneDCatalogSpec`, `StaticCatalogSpec.one_d` |
| `src/quviz/export/static_site.py` | B8 | `plan` fetches and validates the 1D catalogue and writes `catalog-one-d.json`; `_SLOW_ROUTES` gains `/api/one-d/evolution` |
| `web/src/api/staticCatalog.ts` (+ `.test.ts`) | B8 | `StaticSpec.one_d` required; format 2 |
| `web/tools/fixtures/spec.json` | B8 | Regenerated from `DEFAULT_SPEC` |
| `scripts/write_visual_fixtures.py`, `tests/test_visual_fixtures.py` | B9 | `catalog-one-d` (byte-gated) and two `ONE_D_NAMES` payload fixtures (structural) |
| `tests/fixtures/visual/catalog-one-d.json`, `one-d-infinite-well-dx0.25.json`, `one-d-free-packet-small.json` | B9 | Generated fixtures |
| `scripts/build_pages.py`, `tests/test_build_pages.py` | B10 | BD-1 input fingerprint |
| `tests/conftest.py` | B3 | Session-scoped `one_d_payload` cache |
| `tests/test_lab1d_catalog.py` | B1 | Catalogue contract, lattices, `parse_values` |
| `tests/test_lab1d_models.py` | B2 | Model validators |
| `tests/test_lab1d_stationary.py` | B3 | Stationary numbers and invariants |
| `tests/test_lab1d_evolution.py` | B4 | Evolution frames, diagnostics and numbers |
| `tests/test_one_d_api.py` | B5 | Routes, 422s, guards, lattice probes, OpenAPI |
| `tests/test_one_d_static_combinations.py` | B6 | The 49 combinations and the normative warning table |
| `tests/test_api.py` | B5 | 422 mapping table gains a `module` column and two rows |
| `tests/fixtures/openapi.json`, `web/src/api/schema.gen.ts`, `docs/reference/http-schema.md` | B5 | Regenerated OpenAPI chain |
| `docs/reference/api.md` | B5 | Three hand-written route sections |
| `docs/reference/quality-gates.md` | B5, B6, B10 | “九类”; the 1D route gate line; the BD-1 sentence |
| `docs/reference/scene-contract.md`, `docs/reference/physics-api.md`, `tests/test_mkdocs_system.py` | B7 | 1D payload section; the three lab1d modules documented and pinned |
| `tests/test_export_catalog_spec.py`, `tests/test_export_static_site.py` | B8 | Spec format 2; `plan` writes four files; 1D keys under the process pool |
| `docs/project/status.md`, `tests/test_docs_integrity.py` | B10 | BD-1 removed from 剩余限制; its pin flipped |

---

### Task B1: The experiment catalogue (`quviz.lab1d.catalog`)

**Complexity:** judgment

**Files:**
- Create: `src/quviz/lab1d/__init__.py`
- Create: `src/quviz/lab1d/catalog.py`
- Test: `tests/test_lab1d_catalog.py` (create)

**Interfaces:**
- Consumes: nothing (standard library only; the textbook validator imports this module, so it must not import numpy, scipy or pydantic).
- Produces (contract "B produces / Catalogue", exact names):
  - `@dataclass(frozen=True, slots=True) class Parameter(id: str, label: str, unit: str | None, kind: Literal["number", "choice"], default: float | str, live_min: float | None, live_max: float | None, live_step: float | None, live_choices: tuple[float | str, ...] | None, static_values: tuple[float | str, ...])` — validates itself in `__post_init__`.
  - `@dataclass(frozen=True, slots=True) class DeliberateDemo(combination: tuple[tuple[str, float | str], ...], warning_ids: tuple[str, ...], note: str)`
  - `@dataclass(frozen=True, slots=True) class Experiment(id, kind, chapter, title, summary, parameters, views, default_view, overlays, headline_metric_ids: Mapping[str, tuple[str, ...]], level_count: int | None, frame_count: int | None, deliberate_demos: tuple[DeliberateDemo, ...])` with `parameter(parameter_id) -> Parameter`
  - `EXPERIMENTS: tuple[Experiment, ...]` (11, contract order); `experiment(experiment_id: str) -> Experiment` (ValueError `未知的一维实验 …` for an unknown id)
  - `static_combinations(exp) -> list[dict[str, float | str]]` (cartesian, catalogue order)
  - `parse_values(exp, raw: Mapping[str, str | None]) -> dict[str, float | str]` (ValueError, Chinese)
- Produces (Part B helpers, also used by later tasks and proposed to Part E under Contract questions): `ParameterValue = float | str`; `Combination`; `LATTICE_TOLERANCE = 1e-9`; `spell(value) -> str` (JavaScript `String(value)` for these plain decimals); `lattice_value(parameter, value) -> float | str | None`; `combination_key(exp, values) -> Combination`; `level_count_for(exp, values) -> int | None`; `deliberate_demo_for(exp, values) -> DeliberateDemo | None`; `QUERY_PARAMETERS` (the 15 query names in the route's order); `STATIONARY_VIEWS`, `EVOLUTION_VIEWS`, `FRAME_COUNT = 121`.

The live lattices follow the contract table with three tightenings, each forced by a rule the spec says must hold on every lattice point (see Contract questions): `infinite-well.width` starts at 1.0 (at 0.5 with Δx = 0.25 the grid has one interior point), `harmonic-oscillator.box` starts at 3 (box 2 with Δx = 0.4 has 9 interior points for 12 levels), and `finite-well.box` stops at 47 (box 48 at Δx = 0.005 needs 403,191 interior points against the 400,000 budget). Task B5's lattice probe test pins all three. The five `_…_DEMOS` tuples are empty here; Task B6 fills them from real builds.

- [ ] **Step 1: Write the failing test** — create `tests/test_lab1d_catalog.py`:

```python
"""``quviz.lab1d.catalog``: the eleven experiments are the cross-part contract.

``design/plans/2026-09-26-contracts.md`` ("B produces") fixes the ids, their
order, every parameter's static values and live lattice, and the view and
overlay rules. ``CONTRACT`` below is copied from that table, with the two
lattice floors and one ceiling this plan tightened (see the plan's Contract
questions), so a drift on either side fails here.
"""

from __future__ import annotations

import dataclasses
from typing import Any

import pytest

from quviz.lab1d.catalog import (
    EXPERIMENTS,
    QUERY_PARAMETERS,
    Parameter,
    combination_key,
    experiment,
    level_count_for,
    parse_values,
    spell,
    static_combinations,
)

DX_WELL = (0.25, 0.125, 0.0625, 0.03125, 0.015625)

#: experiment id -> [(parameter id, static values, (min, max, step) or choices)]
CONTRACT: dict[str, list[tuple[str, tuple[Any, ...], Any]]] = {
    "infinite-well": [
        ("width", (2.0,), (1.0, 20.0, 0.5)),
        ("dx", DX_WELL, (*DX_WELL, 0.0078125)),
    ],
    "harmonic-oscillator": [
        ("omega", (1.0,), (0.2, 5.0, 0.1)),
        ("box", (3.0, 10.0), (3.0, 20.0, 1.0)),
        ("dx", (0.4, 0.1, 0.02), (0.4, 0.2, 0.1, 0.05, 0.02, 0.01)),
    ],
    "finite-well": [
        ("depth", (0.5, 10.0, 20.0), (0.5, 50.0, 0.5)),
        ("halfwidth", (1.0,), (0.25, 3.0, 0.25)),
        ("box", (8.0, 32.0), (4.0, 47.0, 1.0)),
        ("dx", (0.005,), (0.025, 0.01, 0.005)),
    ],
    "double-well": [
        ("depth", (10.0,), (2.0, 30.0, 1.0)),
        ("sep", (0.5, 1.0, 1.5), (0.0, 3.0, 0.05)),
    ],
    "ring": [("basis", ("complex", "real"), ("complex", "real"))],
    "well-superposition": [("states", ("1", "1-2", "1-3"), ("1", "1-2", "1-3"))],
    "free-packet": [
        ("k", (2.0, 4.0), (-6.0, 6.0, 0.5)),
        ("dx", (0.2, 0.1, 0.05), (0.4, 0.2, 0.1, 0.05, 0.025)),
    ],
    "ring-packet": [("k", (2.0, 4.0), (-6.0, 6.0, 0.5))],
    "coherent-state": [
        ("x0", (3.0,), (0.0, 5.0, 0.5)),
        ("scheme", ("crank-nicolson", "split-operator"), ("crank-nicolson", "split-operator")),
        ("substeps", (1.0, 10.0), (1.0, 2.0, 5.0, 10.0, 20.0)),
    ],
    "barrier": [
        ("height", (1.0,), (0.0, 3.0, 0.25)),
        ("energy", (0.5, 1.0, 2.0), (0.25, 4.0, 0.25)),
        ("width", (0.5, 1.0, 2.0), (0.1, 5.0, 0.1)),
    ],
    "double-well-tunnelling": [("sep", (0.5, 1.0, 1.5), (0.0, 2.0, 0.05))],
}

#: Number parameters use a (min, max, step) lattice; these use live_choices.
CHOICE_PARAMETERS = {"dx", "basis", "states", "scheme", "substeps"}


def test_the_catalogue_holds_the_eleven_contract_ids_in_order() -> None:
    assert [entry.id for entry in EXPERIMENTS] == list(CONTRACT)
    assert [entry.kind for entry in EXPERIMENTS] == ["stationary"] * 5 + ["evolution"] * 6


@pytest.mark.parametrize("experiment_id", list(CONTRACT))
def test_parameters_are_the_contract_table_in_catalogue_order(experiment_id: str) -> None:
    entry = experiment(experiment_id)
    expected = CONTRACT[experiment_id]
    assert [parameter.id for parameter in entry.parameters] == [row[0] for row in expected]
    for parameter, (_, static, live) in zip(entry.parameters, expected, strict=True):
        assert parameter.static_values == static
        assert parameter.default in parameter.static_values
        if parameter.id in CHOICE_PARAMETERS:
            assert parameter.kind == "choice"
            assert parameter.live_choices == live
            assert (parameter.live_min, parameter.live_max, parameter.live_step) == (None,) * 3
        else:
            assert parameter.kind == "number"
            assert (parameter.live_min, parameter.live_max, parameter.live_step) == live
            assert parameter.live_choices is None


def test_views_overlays_and_headlines_follow_the_contract_rules() -> None:
    for entry in EXPERIMENTS:
        if entry.kind == "stationary":
            expected_views = {
                "ring": ("levels", "state"),
                "infinite-well": ("levels", "state", "convergence"),
            }.get(entry.id, ("levels", "state", "convergence", "budget"))
            assert entry.views == expected_views
            assert entry.default_view == "levels"
            overlays = ["ref", "grid"]
            if entry.id not in ("ring", "infinite-well"):
                overlays += ["turning", "forbidden"]
            if entry.id == "finite-well":
                overlays.append("point")
            assert entry.overlays == tuple(overlays)
            assert entry.frame_count is None
        else:
            assert entry.views == ("density", "observable", "diagnostics")
            assert entry.default_view == "density"
            with_ref = entry.id in (
                "free-packet",
                "ring-packet",
                "coherent-state",
                "well-superposition",
            )
            assert entry.overlays == (
                ("re", "im", "ref", "mean") if with_ref else ("re", "im", "mean")
            )
            assert entry.level_count is None
            assert entry.frame_count == 121
        assert set(entry.headline_metric_ids) == set(entry.views)
        assert all(1 <= len(ids) <= 3 for ids in entry.headline_metric_ids.values())


def test_level_counts_are_fixed_where_the_combination_cannot_change_them() -> None:
    counts = {entry.id: entry.level_count for entry in EXPERIMENTS if entry.kind == "stationary"}
    assert counts == {
        "infinite-well": 8,
        "harmonic-oscillator": 12,
        "finite-well": None,
        "double-well": 4,
        "ring": 7,
    }


@pytest.mark.parametrize(
    ("experiment_id", "values", "expected"),
    [
        ("infinite-well", {"width": 2.0, "dx": 0.25}, 7),
        ("infinite-well", {"width": 2.0, "dx": 0.0625}, 8),
        ("infinite-well", {"width": 1.0, "dx": 0.25}, 3),
        ("harmonic-oscillator", {"omega": 1.0, "box": 3.0, "dx": 0.4}, 12),
        ("finite-well", {"depth": 0.5, "halfwidth": 1.0, "box": 8.0, "dx": 0.005}, 4),
        ("finite-well", {"depth": 10.0, "halfwidth": 1.0, "box": 8.0, "dx": 0.005}, 6),
        ("finite-well", {"depth": 20.0, "halfwidth": 1.0, "box": 32.0, "dx": 0.005}, 8),
        ("ring", {"basis": "real"}, 7),
        ("barrier", {"height": 1.0, "energy": 0.5, "width": 1.0}, None),
    ],
)
def test_level_count_for_names_how_many_levels_a_combination_exports(
    experiment_id: str, values: dict[str, float | str], expected: int | None
) -> None:
    assert level_count_for(experiment(experiment_id), values) == expected


def test_static_combinations_are_the_49_cartesian_requests_in_catalogue_order() -> None:
    counts = {entry.id: len(static_combinations(entry)) for entry in EXPERIMENTS}
    assert counts == {
        "infinite-well": 5,
        "harmonic-oscillator": 6,
        "finite-well": 6,
        "double-well": 3,
        "ring": 2,
        "well-superposition": 3,
        "free-packet": 6,
        "ring-packet": 2,
        "coherent-state": 4,
        "barrier": 9,
        "double-well-tunnelling": 3,
    }
    stationary = sum(
        n
        for entry, n in zip(EXPERIMENTS, counts.values(), strict=True)
        if entry.kind == "stationary"
    )
    assert (stationary, sum(counts.values()) - stationary) == (22, 27)
    first = static_combinations(experiment("coherent-state"))[1]
    assert list(first) == ["x0", "scheme", "substeps"]
    assert first == {"x0": 3.0, "scheme": "crank-nicolson", "substeps": 10.0}
    assert combination_key(experiment("coherent-state"), first) == (
        ("x0", 3.0),
        ("scheme", "crank-nicolson"),
        ("substeps", 10.0),
    )


def test_query_parameters_cover_every_catalogue_parameter_once() -> None:
    used = {parameter.id for entry in EXPERIMENTS for parameter in entry.parameters}
    assert set(QUERY_PARAMETERS) == used
    assert len(QUERY_PARAMETERS) == len(set(QUERY_PARAMETERS)) == 15


@pytest.mark.parametrize(
    ("value", "spelled"),
    [
        (2.0, "2"),
        (0.0078125, "0.0078125"),
        (0.1, "0.1"),
        (-6.0, "-6"),
        (0.05, "0.05"),
        ("real", "real"),
    ],
)
def test_spell_matches_javascript_string(value: float | str, spelled: str) -> None:
    assert spell(value) == spelled


def test_parse_values_returns_catalogue_values_in_catalogue_order() -> None:
    barrier = experiment("barrier")
    values = parse_values(barrier, {"width": "0.30000000000000004", "energy": "1", "height": "1"})
    assert list(values) == ["height", "energy", "width"]
    assert values == {"height": 1.0, "energy": 1.0, "width": 0.3}
    coherent = parse_values(
        experiment("coherent-state"), {"x0": "3", "scheme": "split-operator", "substeps": "10"}
    )
    assert coherent == {"x0": 3.0, "scheme": "split-operator", "substeps": 10.0}
    assert parse_values(experiment("ring"), {"basis": "real", "dx": None}) == {"basis": "real"}


@pytest.mark.parametrize(
    ("experiment_id", "raw", "message"),
    [
        ("infinite-well", {"width": "2"}, "实验 infinite-well 缺少参数 dx"),
        ("infinite-well", {"width": "2", "dx": ""}, "缺少参数 dx"),
        ("infinite-well", {"width": "2", "dx": "0.25", "k": "2"}, "不接受参数 k"),
        ("infinite-well", {"width": "2", "dx": "0.25", "foo": "1"}, "不接受参数 foo"),
        ("infinite-well", {"width": "2.25", "dx": "0.25"}, "width = 2.25 不在实时格点上"),
        ("infinite-well", {"width": "0.5", "dx": "0.25"}, "width = 0.5 不在实时格点上"),
        ("infinite-well", {"width": "21", "dx": "0.25"}, "width = 21 不在实时格点上"),
        ("infinite-well", {"width": "2", "dx": "0.3"}, "dx = 0.3 不是可选值之一"),
        ("infinite-well", {"width": "two", "dx": "0.25"}, "width = 'two' 不是数"),
        ("infinite-well", {"width": "nan", "dx": "0.25"}, "不是有限数"),
        ("infinite-well", {"width": "inf", "dx": "0.25"}, "不是有限数"),
        ("ring", {"basis": "polar"}, "basis = polar 不是可选值之一：complex、real"),  # noqa: RUF001
        ("coherent-state", {"x0": "3", "scheme": "euler", "substeps": "1"}, "scheme = euler"),
        (
            "coherent-state",
            {"x0": "3", "scheme": "split-operator", "substeps": "3"},
            "substeps = 3",
        ),
        ("harmonic-oscillator", {"omega": "1", "box": "2", "dx": "0.4"}, "box = 2 不在实时格点上"),
    ],
)
def test_parse_values_refuses_with_a_chinese_reason(
    experiment_id: str, raw: dict[str, str | None], message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        parse_values(experiment(experiment_id), raw)


def test_an_unknown_experiment_is_a_value_error_naming_the_known_ones() -> None:
    with pytest.raises(ValueError, match=r"未知的一维实验 'nope'.*infinite-well"):
        experiment("nope")


def test_a_parameter_that_contradicts_itself_is_refused_at_import_time() -> None:
    dx = experiment("infinite-well").parameter("dx")
    width = experiment("infinite-well").parameter("width")
    with pytest.raises(ValueError, match="不在实时格点上"):
        dataclasses.replace(width, static_values=(2.25,), default=2.25)
    with pytest.raises(ValueError, match="默认值必须是一个静态取值"):
        dataclasses.replace(width, default=3.0)
    with pytest.raises(ValueError, match="必须给出 live_min"):
        dataclasses.replace(width, live_step=None)
    with pytest.raises(ValueError, match="只能给出 live_choices"):
        dataclasses.replace(dx, live_min=0.0)
    with pytest.raises(ValueError, match="非空且不重复"):
        dataclasses.replace(dx, static_values=(0.25, 0.25))
    assert isinstance(width, Parameter)
```

- [ ] **Step 2: Run it and see it fail**

Run: `uv run --locked --no-sync pytest tests/test_lab1d_catalog.py -q`
Expected: a collection error, `ModuleNotFoundError: No module named 'quviz.lab1d'`.

- [ ] **Step 3: Implement.** Create `src/quviz/lab1d/__init__.py`:

```python
"""The one-dimensional numerical lab: experiment catalogue, payload models and builders.

``quviz.lab1d.catalog`` is the single source of truth for the eleven experiments
(parameters, live lattices, static values, views and deliberate demos);
``quviz.lab1d.models`` is the pydantic payload contract served by
``/api/one-d/*``; ``quviz.lab1d.builders`` turns a validated parameter set
into a deterministic payload through ``quviz.solvers``. The package re-exports
nothing on purpose: importing the catalogue must not import the solvers.
"""
```

Create `src/quviz/lab1d/catalog.py`:

```python
# ruff: noqa: RUF001 -- the Chinese UI text below uses full-width punctuation on purpose.
"""The eleven one-dimensional experiments: parameters, lattices, views and deliberate demos.

This module is data (spec D13): the web controls, the static capability
overlay, the request enumerator and the textbook deep-link validator all read
it, the first three through ``GET /api/one-d/catalog``. It imports nothing
numerical, so the validator can import it cheaply.

Every numeric parameter carries a live lattice ``live_min + i * live_step``
(``live_step`` set, ``live_choices`` None) or a list of ``live_choices``; the
lattices are chosen so that every jump and box edge lands on a grid node at
every allowed ``dx`` (spec D4, D23) and every lattice combination stays inside
the route's workload budget. ``static_values`` are what the Pages site
precomputes; their cartesian product is :func:`static_combinations` (49
requests in all). A deliberate demo is a static combination whose warnings are
intended -- the textbook uses it to show a failure -- and the builder attaches
its note to the payload so the warning is never unexplained.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from itertools import product
from types import MappingProxyType
from typing import Final, Literal

ParameterValue = float | str
Combination = tuple[tuple[str, ParameterValue], ...]

#: How far a parsed number may sit from its lattice point and still name it.
LATTICE_TOLERANCE: Final = 1e-9


def spell(value: ParameterValue) -> str:
    """``value`` as JavaScript ``String(value)`` spells it for these plain decimals."""

    if isinstance(value, str):
        return value
    return str(int(value)) if float(value).is_integer() else repr(float(value))


@dataclass(frozen=True, slots=True)
class Parameter:
    """One control of one experiment, in catalogue order (== query order == hash order)."""

    id: str
    label: str
    unit: str | None
    kind: Literal["number", "choice"]
    default: ParameterValue
    live_min: float | None
    live_max: float | None
    live_step: float | None
    live_choices: tuple[ParameterValue, ...] | None
    static_values: tuple[ParameterValue, ...]

    def __post_init__(self) -> None:
        if not self.static_values or len(set(self.static_values)) != len(self.static_values):
            raise ValueError(f"参数 {self.id} 的静态取值必须非空且不重复")
        if self.kind == "number":
            if (
                self.live_min is None
                or self.live_max is None
                or self.live_step is None
                or self.live_choices is not None
            ):
                raise ValueError(f"数值参数 {self.id} 必须给出 live_min、live_max 与 live_step")
            if not (self.live_min < self.live_max and self.live_step > 0):
                raise ValueError(f"数值参数 {self.id} 的实时范围无效")
            if lattice_value(self, self.live_max) is None:
                raise ValueError(f"数值参数 {self.id} 的上限不在格点上")
        else:
            if not self.live_choices or any(
                v is not None for v in (self.live_min, self.live_max, self.live_step)
            ):
                raise ValueError(f"选择参数 {self.id} 只能给出 live_choices")
        for value in self.static_values:
            if lattice_value(self, value) is None:
                raise ValueError(f"参数 {self.id} 的静态取值 {spell(value)} 不在实时格点上")
        if self.default not in self.static_values:
            raise ValueError(f"参数 {self.id} 的默认值必须是一个静态取值")


def lattice_value(parameter: Parameter, value: ParameterValue) -> ParameterValue | None:
    """The catalogue's own spelling of ``value`` if it is on the live lattice, else None."""

    if parameter.live_choices is not None:
        for choice in parameter.live_choices:
            if isinstance(choice, str) or isinstance(value, str):
                if choice == value:
                    return choice
            elif abs(float(value) - choice) <= LATTICE_TOLERANCE * max(1.0, abs(choice)):
                return choice
        return None
    if isinstance(value, str):
        return None
    assert parameter.live_min is not None and parameter.live_max is not None
    assert parameter.live_step is not None
    number = float(value)
    tolerance = LATTICE_TOLERANCE * max(1.0, abs(number))
    if number < parameter.live_min - tolerance or number > parameter.live_max + tolerance:
        return None
    index = round((number - parameter.live_min) / parameter.live_step)
    canonical = round(parameter.live_min + index * parameter.live_step, 12)
    return canonical if abs(canonical - number) <= tolerance else None


@dataclass(frozen=True, slots=True)
class DeliberateDemo:
    """A static combination whose warnings are intended, with the sentence that says so."""

    combination: Combination
    warning_ids: tuple[str, ...]
    note: str


@dataclass(frozen=True, slots=True)
class Experiment:
    """One experiment of the lab; ``parameters`` order is the query and deep-link order."""

    id: str
    kind: Literal["stationary", "evolution"]
    chapter: int
    title: str
    summary: str
    parameters: tuple[Parameter, ...]
    views: tuple[str, ...]
    default_view: str
    overlays: tuple[str, ...]
    headline_metric_ids: Mapping[str, tuple[str, ...]]
    level_count: int | None
    frame_count: int | None
    deliberate_demos: tuple[DeliberateDemo, ...]

    def parameter(self, parameter_id: str) -> Parameter:
        for parameter in self.parameters:
            if parameter.id == parameter_id:
                return parameter
        raise KeyError(parameter_id)


def _number(
    parameter_id: str,
    label: str,
    unit: str | None,
    default: float,
    live: tuple[float, float, float],
    static: tuple[float, ...],
) -> Parameter:
    return Parameter(
        id=parameter_id,
        label=label,
        unit=unit,
        kind="number",
        default=default,
        live_min=live[0],
        live_max=live[1],
        live_step=live[2],
        live_choices=None,
        static_values=static,
    )


def _choice(
    parameter_id: str,
    label: str,
    unit: str | None,
    default: ParameterValue,
    choices: tuple[ParameterValue, ...],
    static: tuple[ParameterValue, ...],
) -> Parameter:
    return Parameter(
        id=parameter_id,
        label=label,
        unit=unit,
        kind="choice",
        default=default,
        live_min=None,
        live_max=None,
        live_step=None,
        live_choices=choices,
        static_values=static,
    )


#: Static combinations whose warnings are intended, per experiment.
_INFINITE_WELL_DEMOS: Final[tuple[DeliberateDemo, ...]] = ()
_HARMONIC_DEMOS: Final[tuple[DeliberateDemo, ...]] = ()
_FINITE_WELL_DEMOS: Final[tuple[DeliberateDemo, ...]] = ()
_FREE_PACKET_DEMOS: Final[tuple[DeliberateDemo, ...]] = ()
_COHERENT_DEMOS: Final[tuple[DeliberateDemo, ...]] = ()


STATIONARY_VIEWS: Final = ("levels", "state", "convergence", "budget")
EVOLUTION_VIEWS: Final = ("density", "observable", "diagnostics")
FRAME_COUNT: Final = 121
_DIAGNOSTICS: Final = ("norm_error_max", "energy_drift_max", "continuity_residual_max")


def _headlines(**views: tuple[str, ...]) -> Mapping[str, tuple[str, ...]]:
    return MappingProxyType(dict(views))


INFINITE_WELL = Experiment(
    id="infinite-well",
    kind="stationary",
    chapter=12,
    title="无限深势阱",
    summary="网格上的三点差分：能级、节点与 O(Δx²) 收敛。",
    parameters=(
        _number("width", "阱宽 L", "bohr", 2.0, (1.0, 20.0, 0.5), (2.0,)),
        _choice(
            "dx",
            "网格间距 Δx",
            "bohr",
            0.03125,
            (0.25, 0.125, 0.0625, 0.03125, 0.015625, 0.0078125),
            (0.25, 0.125, 0.0625, 0.03125, 0.015625),
        ),
    ),
    views=("levels", "state", "convergence"),
    default_view="levels",
    overlays=("ref", "grid"),
    headline_metric_ids=_headlines(
        levels=("energy", "half_wave_points"),
        state=("energy",),
        convergence=("observed_order", "grid_estimate", "actual_error"),
    ),
    level_count=8,
    frame_count=None,
    deliberate_demos=_INFINITE_WELL_DEMOS,
)

HARMONIC_OSCILLATOR = Experiment(
    id="harmonic-oscillator",
    kind="stationary",
    chapter=13,
    title="谐振子",
    summary="等间距能级与零点能；网格误差与盒子误差的账本。",
    parameters=(
        _number("omega", "角频率 ω", "hartree", 1.0, (0.2, 5.0, 0.1), (1.0,)),
        _number("box", "计算盒半宽 X", "bohr", 10.0, (3.0, 20.0, 1.0), (3.0, 10.0)),
        _choice(
            "dx", "网格间距 Δx", "bohr", 0.1, (0.4, 0.2, 0.1, 0.05, 0.02, 0.01), (0.4, 0.1, 0.02)
        ),
    ),
    views=STATIONARY_VIEWS,
    default_view="levels",
    overlays=("ref", "grid", "turning", "forbidden"),
    headline_metric_ids=_headlines(
        levels=("energy", "forbidden_probability"),
        state=("energy", "forbidden_probability"),
        convergence=("observed_order", "grid_estimate", "actual_error"),
        budget=("grid_estimate", "box_estimate", "actual_error"),
    ),
    level_count=12,
    frame_count=None,
    deliberate_demos=_HARMONIC_DEMOS,
)

FINITE_WELL = Experiment(
    id="finite-well",
    kind="stationary",
    chapter=14,
    title="有限深势阱",
    summary="束缚态、禁区概率与盒态；格平均与单侧逐点取样的收敛对比。",
    parameters=(
        _number("depth", "阱深 V₀", "hartree", 10.0, (0.5, 50.0, 0.5), (0.5, 10.0, 20.0)),
        _number("halfwidth", "半宽 a", "bohr", 1.0, (0.25, 3.0, 0.25), (1.0,)),
        _number("box", "计算盒半宽 X", "bohr", 8.0, (4.0, 47.0, 1.0), (8.0, 32.0)),
        _choice("dx", "网格间距 Δx", "bohr", 0.005, (0.025, 0.01, 0.005), (0.005,)),
    ),
    views=STATIONARY_VIEWS,
    default_view="levels",
    overlays=("ref", "grid", "turning", "forbidden", "point"),
    headline_metric_ids=_headlines(
        levels=("energy", "forbidden_probability", "decay_length"),
        state=("energy", "forbidden_probability", "decay_length"),
        convergence=("observed_order", "point_order", "grid_estimate"),
        budget=("grid_estimate", "box_estimate", "actual_error"),
    ),
    level_count=None,
    frame_count=None,
    deliberate_demos=_FINITE_WELL_DEMOS,
)

DOUBLE_WELL = Experiment(
    id="double-well",
    kind="stationary",
    chapter=16,
    title="双势阱",
    summary="能级成对出现，劈裂 ΔE 随间隔 b 指数减小。",
    parameters=(
        _number("depth", "阱深 V₀", "hartree", 10.0, (2.0, 30.0, 1.0), (10.0,)),
        _number("sep", "间隔 b", "bohr", 1.0, (0.0, 3.0, 0.05), (0.5, 1.0, 1.5)),
    ),
    views=STATIONARY_VIEWS,
    default_view="levels",
    overlays=("ref", "grid", "turning", "forbidden"),
    headline_metric_ids=_headlines(
        levels=("energy", "delta_e"),
        state=("energy", "forbidden_probability"),
        convergence=("observed_order", "grid_estimate", "actual_error"),
        budget=("grid_estimate", "box_estimate", "actual_error"),
    ),
    level_count=4,
    frame_count=None,
    deliberate_demos=(),
)

RING = Experiment(
    id="ring",
    kind="stationary",
    chapter=18,
    title="环（周期边界）",
    summary="±m 成对简并：复基按动量命名，实基按宇称命名。",
    parameters=(_choice("basis", "基", None, "complex", ("complex", "real"), ("complex", "real")),),
    views=("levels", "state"),
    default_view="levels",
    overlays=("ref", "grid"),
    headline_metric_ids=_headlines(levels=("energy", "current"), state=("energy", "current")),
    level_count=7,
    frame_count=None,
    deliberate_demos=(),
)

WELL_SUPERPOSITION = Experiment(
    id="well-superposition",
    kind="evolution",
    chapter=15,
    title="阱中叠加态",
    summary="无限深势阱中两个定态的叠加：⟨x⟩ 以拍频振荡。",
    parameters=(
        _choice("states", "叠加的能级", None, "1-2", ("1", "1-2", "1-3"), ("1", "1-2", "1-3")),
    ),
    views=EVOLUTION_VIEWS,
    default_view="density",
    overlays=("re", "im", "ref", "mean"),
    headline_metric_ids=_headlines(
        density=("mean_x",),
        observable=("mean_x", "mean_x_amplitude", "beat_period"),
        diagnostics=_DIAGNOSTICS,
    ),
    level_count=None,
    frame_count=FRAME_COUNT,
    deliberate_demos=(),
)

FREE_PACKET = Experiment(
    id="free-packet",
    kind="evolution",
    chapter=15,
    title="自由波包",
    summary="高斯波包的平移与展宽；网格上的数值色散与计算盒壁。",
    parameters=(
        _number("k", "载波波数 k₀", "bohr^-1", 2.0, (-6.0, 6.0, 0.5), (2.0, 4.0)),
        _choice("dx", "网格间距 Δx", "bohr", 0.1, (0.4, 0.2, 0.1, 0.05, 0.025), (0.2, 0.1, 0.05)),
    ),
    views=EVOLUTION_VIEWS,
    default_view="density",
    overlays=("re", "im", "ref", "mean"),
    headline_metric_ids=_headlines(
        density=("mean_x", "sigma_x"),
        observable=("mean_x", "mean_x_final", "group_velocity"),
        diagnostics=("norm_error_max", "energy_drift_max", "edge_probability_max"),
    ),
    level_count=None,
    frame_count=FRAME_COUNT,
    deliberate_demos=_FREE_PACKET_DEMOS,
)

RING_PACKET = Experiment(
    id="ring-packet",
    kind="evolution",
    chapter=18,
    title="环上的波包",
    summary="周期边界上的自由波包：分裂算符在 V = 0 时精确，波包绕过接缝。",
    parameters=(_number("k", "载波波数 k₀", "bohr^-1", 2.0, (-6.0, 6.0, 0.5), (2.0, 4.0)),),
    views=EVOLUTION_VIEWS,
    default_view="density",
    overlays=("re", "im", "ref", "mean"),
    headline_metric_ids=_headlines(
        density=("mean_x",),
        observable=("mean_x", "mean_x_final", "density_error_max"),
        diagnostics=_DIAGNOSTICS,
    ),
    level_count=None,
    frame_count=FRAME_COUNT,
    deliberate_demos=(),
)

COHERENT_STATE = Experiment(
    id="coherent-state",
    kind="evolution",
    chapter=15,
    title="相干态",
    summary="平移的谐振子基态整体摆动：Crank–Nicolson 与分裂算符的时间步误差。",
    parameters=(
        _number("x0", "初始位移 x₀", "bohr", 3.0, (0.0, 5.0, 0.5), (3.0,)),
        _choice(
            "scheme",
            "格式",
            None,
            "crank-nicolson",
            ("crank-nicolson", "split-operator"),
            ("crank-nicolson", "split-operator"),
        ),
        _choice("substeps", "每帧步数", None, 10.0, (1.0, 2.0, 5.0, 10.0, 20.0), (1.0, 10.0)),
    ),
    views=EVOLUTION_VIEWS,
    default_view="density",
    overlays=("re", "im", "ref", "mean"),
    headline_metric_ids=_headlines(
        density=("mean_x",),
        observable=("mean_x", "mean_x_max_deviation", "mean_x_final"),
        diagnostics=("norm_error_max", "energy_drift_max", "energy_change_max"),
    ),
    level_count=None,
    frame_count=FRAME_COUNT,
    deliberate_demos=_COHERENT_DEMOS,
)

BARRIER = Experiment(
    id="barrier",
    kind="evolution",
    chapter=17,
    title="方势垒散射",
    summary="透射概率是动量平均：末态右侧概率与通量积分两种独立测量。",
    parameters=(
        _number("height", "势垒高 V₀", "hartree", 1.0, (0.0, 3.0, 0.25), (1.0,)),
        _number("energy", "载波能量 ε₀", "hartree", 0.5, (0.25, 4.0, 0.25), (0.5, 1.0, 2.0)),
        _number("width", "势垒宽 w", "bohr", 1.0, (0.1, 5.0, 0.1), (0.5, 1.0, 2.0)),
    ),
    views=EVOLUTION_VIEWS,
    default_view="density",
    overlays=("re", "im", "mean"),
    headline_metric_ids=_headlines(
        density=("p_right", "p_left"),
        observable=("p_right_final", "transmission_mean", "transmission_plane_wave"),
        diagnostics=("norm_error_max", "continuity_residual_max", "flux_identity"),
    ),
    level_count=None,
    frame_count=FRAME_COUNT,
    deliberate_demos=(),
)

DOUBLE_WELL_TUNNELLING = Experiment(
    id="double-well-tunnelling",
    kind="evolution",
    chapter=16,
    title="双势阱隧穿",
    summary="从左阱出发的态：隧穿就是两个定态的拍频。",
    parameters=(_number("sep", "间隔 b", "bohr", 1.0, (0.0, 2.0, 0.05), (0.5, 1.0, 1.5)),),
    views=EVOLUTION_VIEWS,
    default_view="density",
    overlays=("re", "im", "mean"),
    headline_metric_ids=_headlines(
        density=("p_right", "p_left"),
        observable=("p_right", "tunnelling_period", "p_right_final"),
        diagnostics=_DIAGNOSTICS,
    ),
    level_count=None,
    frame_count=FRAME_COUNT,
    deliberate_demos=(),
)

EXPERIMENTS: Final[tuple[Experiment, ...]] = (
    INFINITE_WELL,
    HARMONIC_OSCILLATOR,
    FINITE_WELL,
    DOUBLE_WELL,
    RING,
    WELL_SUPERPOSITION,
    FREE_PACKET,
    RING_PACKET,
    COHERENT_STATE,
    BARRIER,
    DOUBLE_WELL_TUNNELLING,
)

#: Every query name any experiment uses, in the route's declared order.
QUERY_PARAMETERS: Final = (
    "width",
    "dx",
    "omega",
    "box",
    "depth",
    "halfwidth",
    "sep",
    "basis",
    "states",
    "k",
    "x0",
    "scheme",
    "substeps",
    "height",
    "energy",
)


def experiment(experiment_id: str) -> Experiment:
    """The experiment called ``experiment_id``; ValueError (Chinese) for an unknown id."""

    for entry in EXPERIMENTS:
        if entry.id == experiment_id:
            return entry
    known = "、".join(entry.id for entry in EXPERIMENTS)
    raise ValueError(f"未知的一维实验 {experiment_id!r}；可用的实验为 {known}")


def static_combinations(exp: Experiment) -> list[dict[str, ParameterValue]]:
    """The cartesian product of ``static_values``, in catalogue order."""

    ids = [parameter.id for parameter in exp.parameters]
    return [
        dict(zip(ids, values, strict=True))
        for values in product(*(parameter.static_values for parameter in exp.parameters))
    ]


def combination_key(exp: Experiment, values: Mapping[str, ParameterValue]) -> Combination:
    """``values`` as an ordered tuple, the form a deliberate demo is keyed by."""

    return tuple((parameter.id, values[parameter.id]) for parameter in exp.parameters)


def parse_values(exp: Experiment, raw: Mapping[str, str | None]) -> dict[str, ParameterValue]:
    """Validate raw query strings against the catalogue; return values in catalogue order.

    Every parameter the experiment declares must be present and on its live
    lattice; every other key must be absent. The returned numbers are the
    catalogue's own lattice spelling, so ``0.30000000000000004`` names ``0.3``.
    Raises ValueError with a Chinese reason, which the route answers as 422.
    """

    declared = {parameter.id for parameter in exp.parameters}
    extra = sorted(key for key, text in raw.items() if text is not None and key not in declared)
    if extra:
        raise ValueError(f"实验 {exp.id} 不接受参数 {'、'.join(extra)}")
    values: dict[str, ParameterValue] = {}
    for parameter in exp.parameters:
        text = raw.get(parameter.id)
        if text is None or text.strip() == "":
            raise ValueError(f"实验 {exp.id} 缺少参数 {parameter.id}")
        candidate: ParameterValue
        numeric = parameter.kind == "number" or not isinstance(
            (parameter.live_choices or ("",))[0], str
        )
        if numeric:
            try:
                candidate = float(text)
            except ValueError:
                raise ValueError(f"参数 {parameter.id} = {text!r} 不是数") from None
            if not math.isfinite(candidate):
                raise ValueError(f"参数 {parameter.id} = {text!r} 不是有限数")
        else:
            candidate = text
        value = lattice_value(parameter, candidate)
        if value is None:
            if parameter.kind == "number":
                raise ValueError(
                    f"参数 {parameter.id} = {text} 不在实时格点上："
                    f"允许 [{spell(parameter.live_min or 0.0)}, {spell(parameter.live_max or 0.0)}]、"
                    f"步长 {spell(parameter.live_step or 0.0)}"
                )
            choices = "、".join(spell(choice) for choice in parameter.live_choices or ())
            raise ValueError(f"参数 {parameter.id} = {text} 不是可选值之一：{choices}")
        values[parameter.id] = value
    return values


def level_count_for(exp: Experiment, values: Mapping[str, ParameterValue]) -> int | None:
    """How many levels the stationary payload of ``values`` exports (None for evolution)."""

    if exp.kind == "evolution":
        return None
    if exp.id == "infinite-well":
        return min(8, round(float(values["width"]) / float(values["dx"])) - 1)
    if exp.id == "finite-well":
        z0 = float(values["halfwidth"]) * math.sqrt(2.0 * float(values["depth"]))
        cells = round(2.0 * float(values["box"]) / float(values["dx"]))
        return min(math.ceil(2.0 * z0 / math.pi) + 3, cells - 1)
    return exp.level_count


def deliberate_demo_for(
    exp: Experiment, values: Mapping[str, ParameterValue]
) -> DeliberateDemo | None:
    """The deliberate demo declared for exactly this combination, if any."""

    key = combination_key(exp, values)
    for demo in exp.deliberate_demos:
        if demo.combination == key:
            return demo
    return None
```

- [ ] **Step 4: Run it and see it pass**

Run: `uv run --locked --no-sync pytest tests/test_lab1d_catalog.py -q`
Expected: `49 passed`.

- [ ] **Step 5: Gate and commit**

```bash
uv run --locked ruff check --fix src/quviz/lab1d tests/test_lab1d_catalog.py
uv run --locked ruff format src/quviz/lab1d tests/test_lab1d_catalog.py
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy
uv run --locked --group docs pytest --cov=quviz --cov-report=term-missing -q
git add src/quviz/lab1d/__init__.py src/quviz/lab1d/catalog.py tests/test_lab1d_catalog.py
git commit -m "feat(lab1d): add the one-dimensional experiment catalogue" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

Expected: ruff and mypy clean (mypy's only findings, if any, belong to Part A files and must be zero after Part A), pytest all green, coverage at least 85%.

---

### Task B2: The payload models (`quviz.lab1d.models`)

**Complexity:** mechanical

**Files:**
- Create: `src/quviz/lab1d/models.py`
- Test: `tests/test_lab1d_models.py` (create)

**Interfaces:**
- Consumes: nothing from earlier tasks.
- Produces (JSON shapes of contract "Payload JSON"; OpenAPI component names in parentheses where they differ from the contract's shape names):
  - Literal aliases `WarningId`, `MetricState`, `MetricScope`, `ReferenceKind` (the eight Chinese kinds), `WallKind`, `Boundary`, `Scheme`; constants `FRAMES = 121`, `MAXIMUM_DISPLAY_POINTS = 1024`, `MAXIMUM_HEADLINES = 3`.
  - `OneDParameterValue(id, value)`, `OneDParameter`, `OneDDeliberateDemo(combination, warning_ids, note)`, `OneDExperiment`.
  - `OneDWarning(id, text)` (the contract's `Warning`), `Metric`, `Series`.
  - `OneDUnits` (all five fields default to the contract values), `OneDWalls(left, right)`, `OneDDeliberateDemoNote(warning_ids, note)`, `OneDMetadata`.
  - `OneDPotentialKnots(x_bohr, v_hartree)`, `LevelResult`, `OneDPointSampling`, `OneDConvergence`, `OneDBoxEstimate`, `OneDStationaryPayload`.
  - `OneDEvolutionMetadata(OneDMetadata)` adding `dt_au, substeps_per_frame, steps, duration_au, e_ref_hartree, energy0_hartree`; `OneDEvolutionPayload`.
- Every model forbids extra keys; every field is required (no omitted keys, `null` for absence). The stationary and evolution payload validators check: finite numbers everywhere (lists may hold `None` only in `observed_order`/`reference_hartree`), parallel lengths (display arrays, 121 frames, the 3 × k ladder, k-long box arrays), payload `warnings == metadata.warnings`, at most 3 headline ids per view, level metrics have `scope="level"`, payload metrics `scope="run"`, a stationary payload has `scheme = null`, an evolution one names its scheme and `steps == 120 * substeps_per_frame`.

- [ ] **Step 1: Write the failing test** — create `tests/test_lab1d_models.py`:

```python
"""``quviz.lab1d.models``: every field present, finite, and length-consistent.

The contract (``design/plans/2026-09-26-contracts.md``, "Payload JSON") says an
absent value is ``null`` and never an omitted key, that NaN and infinity never
reach the wire, and that parallel arrays agree. These tests build the smallest
valid payloads by hand and then break one rule at a time.
"""

from __future__ import annotations

import json
import math
from typing import Any

import pytest
from pydantic import ValidationError

from quviz.lab1d.models import (
    Metric,
    OneDEvolutionPayload,
    OneDStationaryPayload,
    Series,
)

POINTS = 5


def metric(scope: str = "run", **patch: Any) -> dict[str, Any]:
    return {
        "id": "energy",
        "label": "能量 E",
        "unit": "hartree",
        "value": 1.0,
        "reference": None,
        "reference_kind": "无",
        "error": None,
        "threshold": None,
        "state": "info",
        "scope": scope,
        **patch,
    }


def metadata(**patch: Any) -> dict[str, Any]:
    return {
        "experiment": "infinite-well",
        "title": "无限深势阱",
        "parameters": [{"id": "width", "value": 2.0}, {"id": "dx", "value": 0.5}],
        "units": {},
        "boundary": "dirichlet",
        "scheme": None,
        "x_min_bohr": -1.0,
        "x_max_bohr": 1.0,
        "points": 3,
        "dx_bohr": 0.5,
        "display_stride": 1,
        "potential_sampling": "cell-average",
        "jumps_on_nodes": True,
        "sign_convention": "自左第一个显著值取正",
        "walls": {"left": "physical", "right": "physical"},
        "references": ["griffiths2018qm"],
        "warnings": [],
        "deliberate_demo": None,
        **patch,
    }


def level(**patch: Any) -> dict[str, Any]:
    return {
        "level": 0,
        "label": "n = 1",
        "energy_hartree": 1.2,
        "psi_real": [0.0, 0.7, 1.0, 0.7, 0.0],
        "psi_imag": None,
        "nodes": 0,
        "turning_points_bohr": [],
        "classification": "bound",
        "box_flag": False,
        "metrics": [metric("level")],
        **patch,
    }


def stationary(**patch: Any) -> dict[str, Any]:
    return {
        "metadata": metadata(),
        "x_bohr": [-1.0, -0.5, 0.0, 0.5, 1.0],
        "potential_hartree": [0.0] * POINTS,
        "potential_knots": None,
        "levels": [level()],
        "convergence": {
            "dx_bohr": [0.5, 0.25, 0.125],
            "energies_hartree": [[1.1], [1.2], [1.23]],
            "richardson_hartree": [1.233],
            "grid_error_estimate_hartree": [-0.133],
            "observed_order": [None],
            "reference_hartree": [1.2337],
            "point_sampling": None,
        },
        "box": None,
        "headline_metric_ids": {"levels": ["energy"]},
        "metrics": [],
        "trust": [metric()],
        "warnings": [],
        **patch,
    }


def series(**patch: Any) -> dict[str, Any]:
    return {
        "id": "norm_error",
        "label": "|N - 1|",
        "unit": None,
        "scale": "log",
        "values": [0.0] * 121,
        "reference_values": None,
        "reference_kind": "无",
        "threshold": 1e-10,
        **patch,
    }


def evolution(**patch: Any) -> dict[str, Any]:
    frames = [[0.0, 0.5, 1.0, 0.5, 0.0] for _ in range(121)]
    return {
        "metadata": metadata(
            scheme="crank-nicolson",
            dt_au=0.1,
            substeps_per_frame=2,
            steps=240,
            duration_au=24.0,
            e_ref_hartree=1.2,
            energy0_hartree=1.2,
        ),
        "x_bohr": [-1.0, -0.5, 0.0, 0.5, 1.0],
        "potential_hartree": [0.0] * POINTS,
        "potential_knots": {"x_bohr": [0.0, 0.0], "v_hartree": [0.0, 1.0]},
        "times_au": [f * 0.2 for f in range(121)],
        "psi_real": frames,
        "psi_imag": frames,
        "density_max": 1.0,
        "series": [series()],
        "first_edge_frame": None,
        "metrics": [metric()],
        "headline_metric_ids": {"density": ["norm_error"]},
        "trust": [metric()],
        "warnings": [],
        "reference_density": None,
        **patch,
    }


def test_the_smallest_valid_payloads_serialise_every_null_explicitly() -> None:
    still = OneDStationaryPayload.model_validate(stationary())
    moving = OneDEvolutionPayload.model_validate(evolution())
    still_json = json.loads(still.model_dump_json())
    moving_json = json.loads(moving.model_dump_json())
    assert still_json["box"] is None
    assert still_json["potential_knots"] is None
    assert still_json["levels"][0]["psi_imag"] is None
    assert still_json["convergence"]["observed_order"] == [None]
    assert still_json["metadata"]["scheme"] is None
    assert still_json["metadata"]["deliberate_demo"] is None
    assert still_json["metadata"]["units"] == {
        "length": "bohr",
        "energy": "hartree",
        "time": "hbar/hartree",
        "wavefunction": "bohr^-1/2",
        "particle": "electron",
    }
    assert moving_json["first_edge_frame"] is None
    assert moving_json["reference_density"] is None
    assert moving_json["series"][0]["reference_values"] is None
    assert list(moving_json["metadata"])[-6:] == [
        "dt_au",
        "substeps_per_frame",
        "steps",
        "duration_au",
        "e_ref_hartree",
        "energy0_hartree",
    ]


@pytest.mark.parametrize(
    ("patch", "message"),
    [
        ({"x_bohr": [-1.0, -0.5, math.nan, 0.5, 1.0]}, "x_bohr must contain only finite"),
        ({"potential_hartree": [0.0] * 4}, "potential_hartree has 4 entries, expected 5"),
        ({"levels": [level(psi_real=[0.0, math.inf, 1.0, 0.7, 0.0])]}, "psi_real must contain"),
        ({"levels": [level(psi_imag=[0.0])]}, "psi_imag has 1 entries"),
        ({"levels": [level(psi_real=[0.0, 1.0])]}, "psi_real has 2 entries, expected 5"),
        ({"levels": [level(metrics=[metric("run")])]}, "must have scope 'level'"),
        ({"metrics": [metric("level")]}, "payload metrics must have scope 'run'"),
        ({"warnings": [{"id": "box", "text": "盒子影响显著"}]}, "must equal metadata.warnings"),
        ({"headline_metric_ids": {"levels": ["a", "b", "c", "d"]}}, "at most 3 headline"),
        ({"metadata": metadata(scheme="crank-nicolson")}, "no time-stepping scheme"),
        ({"metadata": metadata(x_max_bohr=-2.0)}, "x_max_bohr must exceed"),
        ({"metadata": metadata(dx_bohr=math.inf)}, "dx_bohr must be finite"),
        ({"potential_knots": {"x_bohr": [0.0, 0.0], "v_hartree": [1.0]}}, "v_hartree has 1"),
        (
            {
                "box": {
                    "x_min_doubled_bohr": -2.0,
                    "x_max_doubled_bohr": 2.0,
                    "box_error_estimate_hartree": [0.1, 0.2],
                    "below_precision": [False, False],
                }
            },
            "box_error_estimate_hartree has 2 entries, expected 1",
        ),
        ({"trust": [metric(value=math.nan)]}, "metric energy.value must be finite"),
        ({"unknown": 1}, "Extra inputs are not permitted"),
    ],
)
def test_a_stationary_payload_that_breaks_one_rule_is_refused(
    patch: dict[str, Any], message: str
) -> None:
    with pytest.raises(ValidationError, match=message):
        OneDStationaryPayload.model_validate(stationary(**patch))


def test_the_convergence_ladder_is_three_rows_of_k_and_orders_may_be_null() -> None:
    ladder = stationary()["convergence"]
    ladder["observed_order"] = [math.nan]
    with pytest.raises(ValidationError, match="observed_order must contain only finite"):
        OneDStationaryPayload.model_validate(stationary(convergence=ladder))
    ladder = stationary()["convergence"]
    ladder["energies_hartree"] = [[1.1], [1.2]]
    with pytest.raises(ValidationError, match="energies_hartree has 2 entries, expected 3"):
        OneDStationaryPayload.model_validate(stationary(convergence=ladder))
    ladder = stationary()["convergence"]
    ladder["point_sampling"] = {"energies_hartree": [[1.0], [1.1], [1.2]], "observed_order": [1.0]}
    OneDStationaryPayload.model_validate(stationary(convergence=ladder))


@pytest.mark.parametrize(
    ("patch", "message"),
    [
        ({"times_au": [0.0] * 120}, "times_au has 120 entries, expected 121"),
        ({"psi_real": [[0.0] * 5] * 120}, "psi_real has 120 entries, expected 121"),
        ({"psi_imag": [[0.0] * 4] * 121}, r"psi_imag\[\] has 4 entries, expected 5"),
        ({"reference_density": [[math.nan] * 5] * 121}, "reference_density must contain"),
        ({"density_max": math.inf}, "density_max must be finite"),
        ({"first_edge_frame": 121}, "first_edge_frame must index"),
        ({"series": [series(values=[0.0] * 3)]}, "series norm_error.values has 3 entries"),
        ({"series": [series(reference_values=[1.0] * 120)]}, "reference_values has 120"),
    ],
)
def test_an_evolution_payload_that_breaks_one_rule_is_refused(
    patch: dict[str, Any], message: str
) -> None:
    with pytest.raises(ValidationError, match=message):
        OneDEvolutionPayload.model_validate(evolution(**patch))


def test_evolution_metadata_records_a_consistent_clock() -> None:
    broken = evolution()
    broken["metadata"]["steps"] = 241
    with pytest.raises(ValidationError, match=r"steps must equal 120 \* substeps_per_frame"):
        OneDEvolutionPayload.model_validate(broken)
    broken = evolution()
    broken["metadata"]["scheme"] = None
    with pytest.raises(ValidationError, match="an evolution payload names its scheme"):
        OneDEvolutionPayload.model_validate(broken)


def test_metric_and_series_enumerations_are_closed() -> None:
    with pytest.raises(ValidationError):
        Metric.model_validate(metric(state="fine"))
    with pytest.raises(ValidationError):
        Metric.model_validate(metric(scope="global"))
    with pytest.raises(ValidationError):
        Metric.model_validate(metric(reference_kind="数值解"))
    with pytest.raises(ValidationError):
        Series.model_validate(series(scale="symlog"))
    with pytest.raises(ValidationError):
        OneDStationaryPayload.model_validate(stationary(warnings=[{"id": "norm", "text": "x"}]))
```

- [ ] **Step 2: Run it and see it fail**

Run: `uv run --locked --no-sync pytest tests/test_lab1d_models.py -q`
Expected: a collection error, `ModuleNotFoundError: No module named 'quviz.lab1d.models'`.

- [ ] **Step 3: Implement.** Create `src/quviz/lab1d/models.py`:

```python
"""Pydantic payload contract of the one-dimensional lab (``/api/one-d/*``).

Every field is always present; an absent value is ``null``, never an omitted
key (routes never use ``response_model_exclude_none``). Collections with an
order are arrays: the parameter echo is ``[{id, value}]`` in catalogue order.
Display arrays are rounded to 6 decimals by the builders; diagnostics are not
rounded. NaN and infinity are rejected here, before Starlette's JSON renderer
would refuse them with a 500, and every parallel array is length-checked.
"""

from __future__ import annotations

from collections.abc import Sequence, Sized
from typing import Final, Literal, Self

import numpy as np
from pydantic import BaseModel, ConfigDict, model_validator

FRAMES: Final = 121
MAXIMUM_DISPLAY_POINTS: Final = 1024
MAXIMUM_HEADLINES: Final = 3

WarningId = Literal[
    "resolution", "box", "wall", "time_step", "split_energy", "order", "near_degenerate"
]
MetricState = Literal["ok", "warn", "error", "info"]
MetricScope = Literal["level", "run", "frame"]
ReferenceKind = Literal[
    "解析解",
    "离散精确谱",
    "超越方程的根",
    "Richardson 外推",
    "动量平均透射率",
    "两能级公式",
    "周期化解析解",
    "无",
]
WallKind = Literal["physical", "computational", "periodic"]
Boundary = Literal["dirichlet", "periodic"]
Scheme = Literal["crank-nicolson", "split-operator"]


def _finite(location: str, values: object, *, nullable: bool = False) -> None:
    """Refuse NaN or infinity anywhere in a float, a list, or a list of lists.

    ``nullable`` lists may hold ``None`` (an order that was not measured); only
    their numbers are checked. Every other list goes through one numpy pass.
    """

    if values is None:
        return
    if isinstance(values, list):
        numbers = [value for value in _flatten(values) if value is not None] if nullable else values
        array = np.asarray(numbers, dtype=np.float64)
        if array.size and not bool(np.all(np.isfinite(array))):
            raise ValueError(f"{location} must contain only finite numbers")
        return
    if isinstance(values, float) and not np.isfinite(values):
        raise ValueError(f"{location} must be finite, got {values!r}")


def _flatten(values: Sequence[object]) -> list[object]:
    flat: list[object] = []
    for item in values:
        if isinstance(item, list):
            flat.extend(_flatten(item))
        else:
            flat.append(item)
    return flat


def _same_length(location: str, values: Sized | None, expected: int) -> None:
    if values is not None and len(values) != expected:
        raise ValueError(f"{location} has {len(values)} entries, expected {expected}")


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class OneDParameterValue(_Strict):
    """One ``{id, value}`` pair of an ordered parameter echo."""

    id: str
    value: float | str

    @model_validator(mode="after")
    def _finite_value(self) -> Self:
        _finite(f"parameter {self.id}", self.value)
        return self


class OneDParameter(_Strict):
    """One catalogue parameter: a number lattice or a list of choices."""

    id: str
    label: str
    unit: str | None
    kind: Literal["number", "choice"]
    default: float | str
    live_min: float | None
    live_max: float | None
    live_step: float | None
    live_choices: list[float | str] | None
    static_values: list[float | str]


class OneDDeliberateDemo(_Strict):
    """A static combination whose warnings are intended, with the reason."""

    combination: list[OneDParameterValue]
    warning_ids: list[WarningId]
    note: str


class OneDExperiment(_Strict):
    """One entry of ``GET /api/one-d/catalog``."""

    id: str
    kind: Literal["stationary", "evolution"]
    chapter: int
    title: str
    summary: str
    parameters: list[OneDParameter]
    views: list[str]
    default_view: str
    overlays: list[str]
    headline_metric_ids: dict[str, list[str]]
    level_count: int | None
    frame_count: int | None
    deliberate_demos: list[OneDDeliberateDemo]


class OneDWarning(_Strict):
    """A server verdict shown verbatim (JSON shape ``Warning`` in the contracts)."""

    id: WarningId
    text: str


class Metric(_Strict):
    """A number the stage, the trust card or a caption can quote, with its evidence."""

    id: str
    label: str
    unit: str | None
    value: float
    reference: float | None
    reference_kind: ReferenceKind
    error: float | None
    threshold: float | None
    state: MetricState
    scope: MetricScope

    @model_validator(mode="after")
    def _finite_numbers(self) -> Self:
        for name in ("value", "reference", "error", "threshold"):
            _finite(f"metric {self.id}.{name}", getattr(self, name))
        return self


class Series(_Strict):
    """One per-frame curve (121 values), optionally with its reference curve."""

    id: str
    label: str
    unit: str | None
    scale: Literal["linear", "log"]
    values: list[float]
    reference_values: list[float] | None
    reference_kind: ReferenceKind
    threshold: float | None

    @model_validator(mode="after")
    def _frames(self) -> Self:
        _same_length(f"series {self.id}.values", self.values, FRAMES)
        _same_length(
            f"series {self.id}.reference_values",
            self.reference_values,
            FRAMES,
        )
        _finite(f"series {self.id}.values", self.values)
        _finite(f"series {self.id}.reference_values", self.reference_values)
        _finite(f"series {self.id}.threshold", self.threshold)
        return self


class OneDUnits(_Strict):
    """Electron atomic units (hbar = m_e = 1), stated in every payload."""

    length: Literal["bohr"] = "bohr"
    energy: Literal["hartree"] = "hartree"
    time: Literal["hbar/hartree"] = "hbar/hartree"
    wavefunction: Literal["bohr^-1/2"] = "bohr^-1/2"
    particle: Literal["electron"] = "electron"


class OneDWalls(_Strict):
    left: WallKind
    right: WallKind


class OneDDeliberateDemoNote(_Strict):
    warning_ids: list[WarningId]
    note: str


class OneDMetadata(_Strict):
    """What was computed, on which grid, with which boundary, sampling and verdicts."""

    experiment: str
    title: str
    parameters: list[OneDParameterValue]
    units: OneDUnits
    boundary: Boundary
    scheme: Scheme | None
    x_min_bohr: float
    x_max_bohr: float
    points: int
    dx_bohr: float
    display_stride: int
    potential_sampling: Literal["point", "cell-average"]
    jumps_on_nodes: bool
    sign_convention: str
    walls: OneDWalls
    references: list[str]
    warnings: list[OneDWarning]
    deliberate_demo: OneDDeliberateDemoNote | None

    @model_validator(mode="after")
    def _grid(self) -> Self:
        for name in ("x_min_bohr", "x_max_bohr", "dx_bohr"):
            _finite(name, getattr(self, name))
        if not self.x_max_bohr > self.x_min_bohr:
            raise ValueError("x_max_bohr must exceed x_min_bohr")
        if self.points < 3 or self.display_stride < 1 or self.dx_bohr <= 0:
            raise ValueError("points, display_stride and dx_bohr must be positive")
        return self


class OneDPotentialKnots(_Strict):
    """Exact steps of a piecewise-constant potential (each edge listed twice)."""

    x_bohr: list[float]
    v_hartree: list[float]

    @model_validator(mode="after")
    def _parallel(self) -> Self:
        _same_length("potential_knots.v_hartree", self.v_hartree, len(self.x_bohr))
        _finite("potential_knots", [self.x_bohr, self.v_hartree])
        return self


class LevelResult(_Strict):
    """One exported stationary state on the display grid."""

    level: int
    label: str
    energy_hartree: float
    psi_real: list[float]
    psi_imag: list[float] | None
    nodes: int | None
    turning_points_bohr: list[float]
    classification: Literal["bound", "box"]
    box_flag: bool
    metrics: list[Metric]

    @model_validator(mode="after")
    def _level(self) -> Self:
        _same_length(f"level {self.level}.psi_imag", self.psi_imag, len(self.psi_real))
        _finite(f"level {self.level}.energy_hartree", self.energy_hartree)
        _finite(f"level {self.level}.psi_real", self.psi_real)
        _finite(f"level {self.level}.psi_imag", self.psi_imag)
        _finite(f"level {self.level}.turning_points_bohr", self.turning_points_bohr)
        if any(metric.scope != "level" for metric in self.metrics):
            raise ValueError(f"level {self.level} metrics must have scope 'level'")
        return self


class OneDPointSampling(_Strict):
    """The one-sided point-sampled ladder (finite well only), for contrast."""

    energies_hartree: list[list[float]]
    observed_order: list[float | None]


class OneDConvergence(_Strict):
    """The dx, dx/2, dx/4 ladder, Richardson values and observed orders."""

    dx_bohr: list[float]
    energies_hartree: list[list[float]]
    richardson_hartree: list[float]
    grid_error_estimate_hartree: list[float]
    observed_order: list[float | None]
    reference_hartree: list[float | None]
    point_sampling: OneDPointSampling | None

    @model_validator(mode="after")
    def _ladder(self) -> Self:
        count = len(self.richardson_hartree)
        _same_length("convergence.dx_bohr", self.dx_bohr, 3)
        _same_length("convergence.energies_hartree", self.energies_hartree, 3)
        for row in self.energies_hartree:
            _same_length("convergence.energies_hartree[]", row, count)
        for name in ("grid_error_estimate_hartree", "observed_order", "reference_hartree"):
            _same_length(f"convergence.{name}", getattr(self, name), count)
        if self.point_sampling is not None:
            _same_length(
                "convergence.point_sampling.energies_hartree",
                self.point_sampling.energies_hartree,
                3,
            )
            for row in self.point_sampling.energies_hartree:
                _same_length("convergence.point_sampling.energies_hartree[]", row, count)
            _same_length(
                "convergence.point_sampling.observed_order",
                self.point_sampling.observed_order,
                count,
            )
            _finite("convergence.point_sampling", self.point_sampling.energies_hartree)
            _finite(
                "convergence.point_sampling.observed_order",
                self.point_sampling.observed_order,
                nullable=True,
            )
        for name in (
            "dx_bohr",
            "energies_hartree",
            "richardson_hartree",
            "grid_error_estimate_hartree",
        ):
            _finite(f"convergence.{name}", getattr(self, name))
        for name in ("observed_order", "reference_hartree"):
            _finite(f"convergence.{name}", getattr(self, name), nullable=True)
        return self


class OneDBoxEstimate(_Strict):
    """E_R(X) - E_R(2X) per level (spec D22), with the below-precision flags."""

    x_min_doubled_bohr: float
    x_max_doubled_bohr: float
    box_error_estimate_hartree: list[float]
    below_precision: list[bool]

    @model_validator(mode="after")
    def _parallel(self) -> Self:
        _same_length(
            "box.below_precision",
            self.below_precision,
            len(self.box_error_estimate_hartree),
        )
        _finite("box.box_error_estimate_hartree", self.box_error_estimate_hartree)
        _finite("box.x_min_doubled_bohr", self.x_min_doubled_bohr)
        _finite("box.x_max_doubled_bohr", self.x_max_doubled_bohr)
        return self


def _check_common(
    metadata: OneDMetadata,
    x_bohr: list[float],
    potential_hartree: list[float],
    headline_metric_ids: dict[str, list[str]],
    metrics: list[Metric],
    warnings: list[OneDWarning],
) -> None:
    if len(x_bohr) > MAXIMUM_DISPLAY_POINTS:
        raise ValueError(f"x_bohr has {len(x_bohr)} points, above {MAXIMUM_DISPLAY_POINTS}")
    _same_length("potential_hartree", potential_hartree, len(x_bohr))
    _finite("x_bohr", x_bohr)
    _finite("potential_hartree", potential_hartree)
    if any(len(ids) > MAXIMUM_HEADLINES for ids in headline_metric_ids.values()):
        raise ValueError(f"at most {MAXIMUM_HEADLINES} headline metrics per view")
    if any(metric.scope != "run" for metric in metrics):
        raise ValueError("payload metrics must have scope 'run'")
    if warnings != metadata.warnings:
        raise ValueError("payload warnings must equal metadata.warnings")


class OneDStationaryPayload(_Strict):
    """``GET /api/one-d/stationary``: levels, ladder, box estimate, verdicts."""

    metadata: OneDMetadata
    x_bohr: list[float]
    potential_hartree: list[float]
    potential_knots: OneDPotentialKnots | None
    levels: list[LevelResult]
    convergence: OneDConvergence | None
    box: OneDBoxEstimate | None
    headline_metric_ids: dict[str, list[str]]
    metrics: list[Metric]
    trust: list[Metric]
    warnings: list[OneDWarning]

    @model_validator(mode="after")
    def _consistent(self) -> Self:
        _check_common(
            self.metadata,
            self.x_bohr,
            self.potential_hartree,
            self.headline_metric_ids,
            self.metrics,
            self.warnings,
        )
        if self.metadata.scheme is not None:
            raise ValueError("a stationary payload has no time-stepping scheme")
        count = len(self.levels)
        for level in self.levels:
            _same_length(f"level {level.level}.psi_real", level.psi_real, len(self.x_bohr))
        if self.convergence is not None:
            _same_length(
                "convergence.richardson_hartree", self.convergence.richardson_hartree, count
            )
        if self.box is not None:
            _same_length(
                "box.box_error_estimate_hartree", self.box.box_error_estimate_hartree, count
            )
        return self


class OneDEvolutionMetadata(OneDMetadata):
    """Stationary metadata plus the time-stepping record (spec D8, D11)."""

    dt_au: float
    substeps_per_frame: int
    steps: int
    duration_au: float
    e_ref_hartree: float
    energy0_hartree: float

    @model_validator(mode="after")
    def _time(self) -> Self:
        for name in ("dt_au", "duration_au", "e_ref_hartree", "energy0_hartree"):
            _finite(name, getattr(self, name))
        if self.scheme is None:
            raise ValueError("an evolution payload names its scheme")
        if self.steps != (FRAMES - 1) * self.substeps_per_frame:
            raise ValueError("steps must equal 120 * substeps_per_frame")
        return self


class OneDEvolutionPayload(_Strict):
    """``GET /api/one-d/evolution``: all 121 frames plus per-frame diagnostics."""

    metadata: OneDEvolutionMetadata
    x_bohr: list[float]
    potential_hartree: list[float]
    potential_knots: OneDPotentialKnots | None
    times_au: list[float]
    psi_real: list[list[float]]
    psi_imag: list[list[float]]
    density_max: float
    series: list[Series]
    first_edge_frame: int | None
    metrics: list[Metric]
    headline_metric_ids: dict[str, list[str]]
    trust: list[Metric]
    warnings: list[OneDWarning]
    reference_density: list[list[float]] | None

    @model_validator(mode="after")
    def _consistent(self) -> Self:
        _check_common(
            self.metadata,
            self.x_bohr,
            self.potential_hartree,
            self.headline_metric_ids,
            self.metrics,
            self.warnings,
        )
        points = len(self.x_bohr)
        _same_length("times_au", self.times_au, FRAMES)
        _finite("times_au", self.times_au)
        _finite("density_max", self.density_max)
        for name in ("psi_real", "psi_imag", "reference_density"):
            frames = getattr(self, name)
            if frames is None:
                continue
            _same_length(name, frames, FRAMES)
            for frame in frames:
                _same_length(f"{name}[]", frame, points)
            _finite(name, frames)
        if self.first_edge_frame is not None and not 0 <= self.first_edge_frame < FRAMES:
            raise ValueError("first_edge_frame must index one of the 121 frames")
        return self
```

- [ ] **Step 4: Run it and see it pass**

Run: `uv run --locked --no-sync pytest tests/test_lab1d_models.py -q`
Expected: `28 passed`.

- [ ] **Step 5: Gate and commit**

```bash
uv run --locked ruff check --fix src/quviz/lab1d/models.py tests/test_lab1d_models.py
uv run --locked ruff format src/quviz/lab1d/models.py tests/test_lab1d_models.py
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy
uv run --locked --group docs pytest --cov=quviz --cov-report=term-missing -q
git add src/quviz/lab1d/models.py tests/test_lab1d_models.py
git commit -m "feat(lab1d): add the one-dimensional payload models" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

Expected: clean, all green, coverage at least 85%.

---

### Task B3: Stationary builders and the session payload cache

**Complexity:** judgment

**Files:**
- Create: `src/quviz/lab1d/builders.py` (stationary half; Task B4 adds the evolution half)
- Modify: `tests/conftest.py` (append the `one_d_payload` fixture; add two imports)
- Test: `tests/test_lab1d_stationary.py` (create)

**Interfaces:**
- Consumes: Task B1 (`EXPERIMENTS`, `Experiment`, `ParameterValue`, `experiment`, `level_count_for`, `deliberate_demo_for`); Task B2 models; Part A: `DirichletGrid1D.from_spacing`, `PeriodicGrid1D`, `HarmonicPotential`, `PiecewiseConstantPotential`, `dirichlet_bound_states(grid, potential, count) -> BoundStates`, `refine(potential, x_min, x_max, dx, count, *, point=False) -> Refinement`, `box_error_estimate(potential, x_min, x_max, dx, count, refinement) -> BoxEstimate`, `ring_states(grid, m_max, basis) -> RingStates`, `count_nodes(psi)`, `region_weights(grid, lower, upper)`, and `quviz.physics.one_dimensional` (`infinite_well_energy`, `infinite_well_discrete_energy`, `harmonic_energy`, `harmonic_eigenfunction`, `harmonic_turning_point`, `finite_well_levels`, `finite_well_outside_probability(depth, half_width, energy, parity)`, `double_well_levels(depth, well_width, separation, count)`, `ring_energy`, `ring_current`).
- Produces:
  - `catalog_models() -> list[OneDExperiment]` (the `GET /api/one-d/catalog` document).
  - `stationary_workload(experiment_id: str, values: Mapping[str, float | str]) -> int` — interior points summed over **every** tridiagonal solve the build performs: the base solve at Δx, the Δx, Δx/2, Δx/4 ladder, the doubled box at Δx, Δx/2 (computational walls), and the point-sampled ladder (finite well). ValueError for an evolution id, an indivisible Δx, an off-node jump or fewer interior points than exported levels.
  - `build_stationary(experiment_id: str, values: Mapping[str, float | str]) -> OneDStationaryPayload` (module-level name; the route calls it).
  - Level metric ids (scope `level`): `energy`, `half_wave_points`, `forbidden_probability` (harmonic oscillator; finite and double well bound levels), `decay_length` (finite-well bound levels), `observed_order`, `point_order` (finite well), `grid_estimate`, `box_estimate` (computational walls), `actual_error` (where a reference exists), `current` (ring). Run metric ids: `spectrum_ceiling` (infinite well), `bound_count` (finite well), `delta_e` (double well). Trust ids in this order: `orthonormality`, `nodes` (Dirichlet), `discrete_spectrum` (infinite well, ring), `order` (ladder), `box` (computational walls), `resolution`.
  - `tests/conftest.py::one_d_payload` — session fixture `payload(experiment_id, values) -> model`, one build per combination per session.
- Rules implemented here (spec §4.1, §6): a level is `box` iff the walls are computational and E exceeds the lower asymptote; `box_flag` only for bound levels with |E_R(X) − E_R(2X)| > max(1e-6 Ha, 0.1 |E(Δx) − E_R|) and not below precision; `resolution` warns when a level has fewer than 5 points per half wave π/(Δx √(2(E − V_min))); `order` warns for bound, resolved levels whose measured order lies outside [1.8, 2.2]; the infinite well and the ring are referenced to the continuum and carry the discrete exact spectrum as the trust row `discrete_spectrum` (relative 1e-12); ring levels are labelled `m = 0, m = +1, m = -1, …` or `1, cos x, sin x, …`, complex ring states have `nodes = null` and real ones the cyclic sign-change count.

- [ ] **Step 1: Add the session payload cache to `tests/conftest.py`.** In the import block replace

```python
import os

import pytest
```

with

```python
import os
from collections.abc import Callable, Mapping
from typing import Any

import pytest
```

and append at the end of the file (after `pytest_sessionfinish`, two blank lines before it):

```python
@pytest.fixture(scope="session")
def one_d_payload() -> Callable[[str, Mapping[str, float | str]], Any]:
    """Build each one-dimensional payload at most once per test session.

    The 49 static payloads of ``quviz.lab1d`` take about 15 s to build, and
    the catalogue, builder, route and fixture tests all read them; this cache
    is how the whole set is paid for once (spec section 7). The imports are
    local so the zero-skip policy tests, which copy this file into throwaway
    projects, never import the solvers. The returned models are shared:
    treat them as read-only.
    """

    from quviz.lab1d import builders
    from quviz.lab1d.catalog import experiment

    cache: dict[tuple[str, tuple[tuple[str, float | str], ...]], Any] = {}

    def payload(experiment_id: str, values: Mapping[str, float | str]) -> Any:
        key = (experiment_id, tuple(sorted(values.items())))
        if key not in cache:
            stationary = experiment(experiment_id).kind == "stationary"
            builder = builders.build_stationary if stationary else builders.build_evolution
            cache[key] = builder(experiment_id, dict(values))
        return cache[key]

    return payload
```

The fixture looks `build_evolution` up on the module only when an evolution payload is requested, so it already works before Task B4 exists.

- [ ] **Step 2: Write the failing test** — create `tests/test_lab1d_stationary.py`:

```python
"""``quviz.lab1d.builders``: the stationary payloads carry the numbers spec section 6 quotes.

Every expected value below was measured from the builders at the catalogue
settings (plan Task B3). Payloads come from the session-scoped
``one_d_payload`` fixture in ``tests/conftest.py``, so each static combination
is built at most once per test session however many modules read it.
"""

from __future__ import annotations

import json
import math
from collections.abc import Callable, Mapping
from typing import Any

import pytest

from quviz.lab1d.builders import build_stationary, catalog_models, stationary_workload
from quviz.lab1d.catalog import EXPERIMENTS
from quviz.lab1d.models import LevelResult, Metric, OneDStationaryPayload

Payload = Callable[[str, Mapping[str, float | str]], Any]


def metric(level: LevelResult, metric_id: str) -> Metric:
    return next(entry for entry in level.metrics if entry.id == metric_id)


def run_metric(payload: OneDStationaryPayload, metric_id: str) -> Metric:
    return next(entry for entry in payload.metrics if entry.id == metric_id)


def trust(payload: OneDStationaryPayload, metric_id: str) -> Metric:
    return next(entry for entry in payload.trust if entry.id == metric_id)


def test_the_catalogue_models_mirror_the_python_catalogue() -> None:
    models = catalog_models()
    assert [model.id for model in models] == [entry.id for entry in EXPERIMENTS]
    finite = models[2]
    assert [parameter.id for parameter in finite.parameters] == ["depth", "halfwidth", "box", "dx"]
    assert finite.parameters[2].live_max == 47.0
    assert finite.parameters[3].live_choices == [0.025, 0.01, 0.005]
    assert finite.headline_metric_ids["convergence"] == [
        "observed_order",
        "point_order",
        "grid_estimate",
    ]
    assert models[4].parameters[0].static_values == ["complex", "real"]


@pytest.mark.parametrize(
    ("experiment_id", "values", "points"),
    [
        ("infinite-well", {"width": 2.0, "dx": 0.25}, 60),
        ("harmonic-oscillator", {"omega": 1.0, "box": 10.0, "dx": 0.02}, 13_994),
        ("finite-well", {"depth": 10.0, "halfwidth": 1.0, "box": 32.0, "dx": 0.005}, 268_791),
        ("double-well", {"depth": 10.0, "sep": 1.0}, 44_794),
        ("ring", {"basis": "complex"}, 64),
    ],
)
def test_stationary_workload_sums_the_interior_points_of_every_solve(
    experiment_id: str, values: dict[str, float | str], points: int
) -> None:
    assert stationary_workload(experiment_id, values) == points


@pytest.mark.parametrize(
    ("experiment_id", "values", "message"),
    [
        (
            "finite-well",
            {"depth": 10.0, "halfwidth": 1.0025, "box": 8.0, "dx": 0.005},
            "跳变不在格点上",
        ),
        ("infinite-well", {"width": 2.0, "dx": 0.3}, "网格间距不能整除"),
        ("harmonic-oscillator", {"omega": 1.0, "box": 2.0, "dx": 0.4}, "少于要导出的 12 个能级"),
        ("barrier", {"height": 1.0, "energy": 0.5, "width": 1.0}, "是演化实验"),
    ],
)
def test_the_preflight_refuses_an_impossible_grid_before_any_solve(
    experiment_id: str, values: dict[str, float | str], message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        stationary_workload(experiment_id, values)


def test_the_infinite_well_is_measured_against_the_continuum_and_the_discrete_spectrum(
    one_d_payload: Payload,
) -> None:
    coarse = one_d_payload("infinite-well", {"width": 2.0, "dx": 0.25})
    assert len(coarse.levels) == 7
    assert [round(level.energy_hartree, 6) for level in coarse.levels][3::3] == [16.0, 30.782073]
    references = [metric(level, "energy").reference for level in coarse.levels]
    assert round(references[3], 6) == 19.739209
    assert round(references[6], 6) == 60.451327
    assert all(level.energy_hartree <= 32.0 for level in coarse.levels)
    assert run_metric(coarse, "spectrum_ceiling").value == 32.0
    assert trust(coarse, "discrete_spectrum").value <= 1e-12
    assert [level.nodes for level in coarse.levels] == list(range(7))
    assert coarse.x_bohr[0] == -1.0 and coarse.x_bohr[-1] == 1.0
    assert all(level.psi_real[0] == 0.0 == level.psi_real[-1] for level in coarse.levels)
    relative = []
    for dx in (0.25, 0.125, 0.0625, 0.03125, 0.015625):
        ground = one_d_payload("infinite-well", {"width": 2.0, "dx": dx}).levels[0]
        energy = metric(ground, "energy")
        assert energy.reference_kind == "解析解"
        relative.append(energy.error / energy.reference)
    assert relative[0] == pytest.approx(-1.2785e-2, rel=1e-4)
    assert relative[-1] == pytest.approx(-5.0198e-5, rel=1e-4)
    assert all(value < 0 for value in relative)


def test_the_harmonic_budget_adds_up_and_the_fine_ladder_converges_at_second_order(
    one_d_payload: Payload,
) -> None:
    budget = one_d_payload("harmonic-oscillator", {"omega": 1.0, "box": 3.0, "dx": 0.4})
    n3 = budget.levels[3]
    assert metric(n3, "actual_error").value == pytest.approx(-1.2302e-3, rel=1e-4)
    assert metric(n3, "grid_estimate").value == pytest.approx(-0.16631, rel=1e-4)
    assert metric(n3, "box_estimate").value == pytest.approx(0.16379, rel=1e-4)
    for n, level in enumerate(budget.levels[:8]):
        gap = abs(
            metric(level, "grid_estimate").value
            + metric(level, "box_estimate").value
            - metric(level, "actual_error").value
        )
        assert gap <= (2e-3 if n <= 3 else 2e-2), n
    assert budget.headline_metric_ids["budget"] == ["grid_estimate", "box_estimate", "actual_error"]
    fine = one_d_payload("harmonic-oscillator", {"omega": 1.0, "box": 10.0, "dx": 0.02})
    assert all(1.99 <= metric(level, "observed_order").value <= 2.01 for level in fine.levels)
    ground = metric(fine.levels[0], "forbidden_probability")
    assert ground.reference == pytest.approx(math.erfc(1.0), rel=1e-9)
    assert abs(ground.value - ground.reference) <= 5e-4
    for level in fine.levels[1:3]:
        forbidden = metric(level, "forbidden_probability")
        assert abs(forbidden.value - forbidden.reference) <= 5e-4
    middle = len(fine.x_bohr) // 2 + 5
    assert [level.psi_real[middle] > 0 for level in fine.levels[:4]] == [True, False, False, True]
    assert all(level.classification == "bound" for level in budget.levels)


def test_the_finite_well_separates_bound_and_box_states_and_contrasts_point_sampling(
    one_d_payload: Payload,
) -> None:
    ten = one_d_payload("finite-well", {"depth": 10.0, "halfwidth": 1.0, "box": 8.0, "dx": 0.005})
    assert [level.classification for level in ten.levels] == ["bound"] * 3 + ["box"] * 3
    bound = ten.levels[:3]
    assert [round(metric(level, "energy").reference, 6) for level in bound] == [
        -9.18026,
        -6.77906,
        -3.054234,
    ]
    forbidden = [metric(level, "forbidden_probability") for level in bound]
    assert [round(entry.reference, 5) for entry in forbidden] == [0.01551, 0.06879, 0.20008]
    assert all(abs(entry.value - entry.reference) <= 2e-5 for entry in forbidden)
    assert [metric(level, "actual_error").value > 0 for level in bound] == [True, True, False]
    assert all(1.95 <= metric(level, "observed_order").value <= 2.05 for level in bound)
    assert all(0.8 <= metric(level, "point_order").value <= 1.1 for level in bound)
    assert ten.convergence is not None and ten.convergence.point_sampling is not None
    point_error = ten.convergence.point_sampling.energies_hartree[0][0] - (-9.18026)
    assert point_error == pytest.approx(3.31e-3, rel=1e-2)
    assert run_metric(ten, "bound_count").value == 3.0 == run_metric(ten, "bound_count").reference
    assert ten.potential_knots is not None
    assert ten.potential_knots.x_bohr == [-1.0, -1.0, 1.0, 1.0]
    assert ten.levels[0].turning_points_bohr == [-1.0, 1.0]
    assert ten.levels[3].turning_points_bohr == []

    shallow = one_d_payload(
        "finite-well", {"depth": 0.5, "halfwidth": 1.0, "box": 32.0, "dx": 0.005}
    )
    assert round(shallow.levels[0].energy_hartree, 5) == -0.22688
    assert round(metric(shallow.levels[0], "forbidden_probability").value, 5) == 0.32639
    assert shallow.metadata.display_stride == 13 and len(shallow.x_bohr) == 986
    assert shallow.x_bohr[0] == -32.0 and shallow.x_bohr[-1] == 32.0

    squeezed = one_d_payload(
        "finite-well", {"depth": 20.0, "halfwidth": 1.0, "box": 8.0, "dx": 0.005}
    )
    relaxed = one_d_payload(
        "finite-well", {"depth": 20.0, "halfwidth": 1.0, "box": 32.0, "dx": 0.005}
    )
    assert round(squeezed.levels[4].energy_hartree, 5) == -0.02373
    assert round(relaxed.levels[4].energy_hartree, 5) == -0.02773
    assert round(metric(relaxed.levels[4], "energy").reference, 6) == -0.027417
    assert [level.box_flag for level in squeezed.levels] == [False] * 4 + [True] + [False] * 3
    assert not any(level.box_flag for level in relaxed.levels)


def test_the_double_well_splitting_shrinks_by_e_to_the_kappa_b(one_d_payload: Payload) -> None:
    splits = []
    for separation in (0.5, 1.0, 1.5):
        payload = one_d_payload("double-well", {"depth": 10.0, "sep": separation})
        delta = run_metric(payload, "delta_e")
        assert delta.reference_kind == "超越方程的根"
        assert abs(delta.value - delta.reference) <= 1e-5
        splits.append(delta.reference)
    assert splits == pytest.approx([0.334929, 0.0471037, 0.0066167], rel=5e-6)
    assert round(splits[0] / splits[1], 3) == 7.110
    assert round(splits[1] / splits[2], 3) == 7.119
    touching = build_stationary("double-well", {"depth": 10.0, "sep": 0.0})
    single = one_d_payload(
        "finite-well", {"depth": 10.0, "halfwidth": 1.0, "box": 8.0, "dx": 0.005}
    )
    for joined, alone in zip(touching.levels[:3], single.levels[:3], strict=True):
        assert joined.energy_hartree == pytest.approx(alone.energy_hartree, abs=1e-12)


def test_the_ring_names_degenerate_pairs_by_symmetry_not_by_index(one_d_payload: Payload) -> None:
    complex_ring = one_d_payload("ring", {"basis": "complex"})
    real_ring = one_d_payload("ring", {"basis": "real"})
    assert [level.label for level in complex_ring.levels] == [
        "m = 0",
        "m = +1",
        "m = -1",
        "m = +2",
        "m = -2",
        "m = +3",
        "m = -3",
    ]
    assert [level.label for level in real_ring.levels] == [
        "1",
        "cos x",
        "sin x",
        "cos 2x",
        "sin 2x",
        "cos 3x",
        "sin 3x",
    ]
    currents = [metric(level, "current") for level in complex_ring.levels]
    assert [round(entry.value, 6) for entry in currents[1::2]] == [0.158899, 0.316269, 0.470592]
    assert [round(entry.error / entry.reference, 5) for entry in currents[1::2]] == [
        -0.00161,
        -0.00641,
        -0.01439,
    ]
    assert all(
        entry.value == -twin.value
        for entry, twin in zip(currents[1::2], currents[2::2], strict=True)
    )
    assert all(metric(level, "current").value == 0.0 for level in real_ring.levels)
    assert [level.nodes for level in complex_ring.levels] == [None] * 7
    assert [level.nodes for level in real_ring.levels] == [0, 2, 2, 4, 4, 6, 6]
    assert all(level.psi_imag is not None for level in complex_ring.levels)
    assert all(level.psi_imag is None for level in real_ring.levels)
    assert trust(complex_ring, "discrete_spectrum").value <= 1e-12
    assert len(complex_ring.x_bohr) == 64 and complex_ring.x_bohr[-1] < 2 * math.pi
    document = json.loads(complex_ring.model_dump_json())
    assert document["convergence"] is None and document["box"] is None
    assert document["potential_knots"] is None
    assert [row["id"] for row in document["trust"]] == [
        "orthonormality",
        "discrete_spectrum",
        "resolution",
    ]


def test_stationary_trust_rows_follow_the_contract(one_d_payload: Payload) -> None:
    expectations = {
        ("infinite-well", (("width", 2.0), ("dx", 0.03125))): [
            "orthonormality",
            "nodes",
            "discrete_spectrum",
            "order",
            "resolution",
        ],
        ("harmonic-oscillator", (("omega", 1.0), ("box", 10.0), ("dx", 0.1))): [
            "orthonormality",
            "nodes",
            "order",
            "box",
            "resolution",
        ],
    }
    for (experiment_id, values), ids in expectations.items():
        payload = one_d_payload(experiment_id, dict(values))
        assert [row.id for row in payload.trust] == ids
        assert all(row.scope == "run" for row in payload.trust)
        assert payload.warnings == [] and payload.metadata.deliberate_demo is None


def test_a_stationary_build_is_byte_identical_when_repeated() -> None:
    for experiment_id, values in (
        ("infinite-well", {"width": 2.0, "dx": 0.0625}),
        ("ring", {"basis": "real"}),
    ):
        first = build_stationary(experiment_id, values).model_dump_json()
        second = build_stationary(experiment_id, values).model_dump_json()
        assert first == second
```

- [ ] **Step 3: Run it and see it fail**

Run: `uv run --locked --no-sync pytest tests/test_lab1d_stationary.py -q`
Expected: a collection error, `ModuleNotFoundError: No module named 'quviz.lab1d.builders'`.

- [ ] **Step 4: Implement.** Create `src/quviz/lab1d/builders.py`:

```python
# ruff: noqa: RUF001 -- the Chinese UI text below uses full-width punctuation on purpose.
"""Deterministic payload builders of the one-dimensional lab.

``build_stationary`` takes a validated parameter set
(:func:`quviz.lab1d.catalog.parse_values`) and returns the payload the route
serves; the same input built twice gives identical bytes (no timing fields,
no randomness). The experiment constants of spec section 6 live here; the
catalogue owns only what a reader can change. Every verdict -- ``trust`` rows,
``warnings``, the deliberate-demo note -- is computed here (spec D14), and the
front end displays it verbatim.

:func:`stationary_workload` sizes a request without solving anything, so the
route can refuse it before a builder runs.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Final, Literal, cast

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy.integrate import quad

from quviz.lab1d.catalog import (
    EXPERIMENTS,
    Experiment,
    ParameterValue,
    deliberate_demo_for,
    experiment,
    level_count_for,
)
from quviz.lab1d.models import (
    LevelResult,
    Metric,
    MetricState,
    OneDBoxEstimate,
    OneDConvergence,
    OneDDeliberateDemo,
    OneDDeliberateDemoNote,
    OneDExperiment,
    OneDMetadata,
    OneDParameter,
    OneDParameterValue,
    OneDPointSampling,
    OneDPotentialKnots,
    OneDStationaryPayload,
    OneDUnits,
    OneDWalls,
    OneDWarning,
    ReferenceKind,
    WallKind,
    WarningId,
)
from quviz.physics import one_dimensional as closed_form
from quviz.solvers.eigen import (
    box_error_estimate,
    count_nodes,
    dirichlet_bound_states,
    refine,
    region_weights,
    ring_states,
)
from quviz.solvers.grid import DirichletGrid1D, PeriodicGrid1D
from quviz.solvers.potentials import HarmonicPotential, PiecewiseConstantPotential

FloatArray = NDArray[np.float64]
ComplexArray = NDArray[np.complex128]
Potential = HarmonicPotential | PiecewiseConstantPotential

#: Display arrays are rounded to this many decimals (the payload convention).
DISPLAY_DECIMALS: Final = 6
#: The display grid never has more points than this (spec D11).
MAX_DISPLAY_POINTS: Final = 1024

#: Verdict thresholds (spec section 6).
NORM_TOLERANCE: Final = 1e-10
HALF_WAVE_POINTS_MINIMUM: Final = 5.0
ORDER_RANGE: Final = (1.8, 2.2)
BOX_FLAG_FLOOR_HARTREE: Final = 1e-6
BOX_FLAG_FRACTION: Final = 0.1

#: Stationary experiment constants (spec section 6).
DOUBLE_WELL_BOX_BOHR: Final = 8.0
DOUBLE_WELL_DX_BOHR: Final = 0.005
DOUBLE_WELL_WIDTH_BOHR: Final = 1.0
RING_POINTS: Final = 64
RING_M_MAX: Final = 3

_STATIONARY_REFERENCES: Final = ("griffiths2018qm",)
_DIRICHLET_SIGN = "实值定态自左第一个显著值（|ψ| > 1e-9·max|ψ|）取正"


# --- catalogue --------------------------------------------------------------------------


def catalog_models() -> list[OneDExperiment]:
    """``GET /api/one-d/catalog``: every experiment, in catalogue order."""

    return [_experiment_model(entry) for entry in EXPERIMENTS]


def _experiment_model(exp: Experiment) -> OneDExperiment:
    return OneDExperiment(
        id=exp.id,
        kind=exp.kind,
        chapter=exp.chapter,
        title=exp.title,
        summary=exp.summary,
        parameters=[
            OneDParameter(
                id=parameter.id,
                label=parameter.label,
                unit=parameter.unit,
                kind=parameter.kind,
                default=parameter.default,
                live_min=parameter.live_min,
                live_max=parameter.live_max,
                live_step=parameter.live_step,
                live_choices=None
                if parameter.live_choices is None
                else list(parameter.live_choices),
                static_values=list(parameter.static_values),
            )
            for parameter in exp.parameters
        ],
        views=list(exp.views),
        default_view=exp.default_view,
        overlays=list(exp.overlays),
        headline_metric_ids={view: list(ids) for view, ids in exp.headline_metric_ids.items()},
        level_count=exp.level_count,
        frame_count=exp.frame_count,
        deliberate_demos=[
            OneDDeliberateDemo(
                combination=[
                    OneDParameterValue(id=key, value=value) for key, value in demo.combination
                ],
                warning_ids=cast("list[WarningId]", list(demo.warning_ids)),
                note=demo.note,
            )
            for demo in exp.deliberate_demos
        ],
    )


# --- shared helpers ---------------------------------------------------------------------


def _metric(
    metric_id: str,
    label: str,
    unit: str | None,
    value: float,
    *,
    scope: Literal["level", "run", "frame"] = "run",
    reference: float | None = None,
    kind: ReferenceKind = "无",
    threshold: float | None = None,
    state: MetricState = "info",
    error: float | None = None,
) -> Metric:
    if error is None and reference is not None:
        error = value - reference
    return Metric(
        id=metric_id,
        label=label,
        unit=unit,
        value=float(value),
        reference=None if reference is None else float(reference),
        reference_kind=kind,
        error=None if error is None else float(error),
        threshold=threshold,
        state=state,
        scope=scope,
    )


def _rounded(values: ArrayLike) -> list[float]:
    return [float(v) for v in np.round(np.asarray(values, dtype=np.float64), DISPLAY_DECIMALS)]


def _display_nodes(grid: DirichletGrid1D | PeriodicGrid1D) -> tuple[NDArray[np.int64], FloatArray]:
    """Node indices 0, s, 2s, ... plus the last node, s = ceil(M / 1023) (spec D11)."""

    if isinstance(grid, DirichletGrid1D):
        cells, nodes, last = grid.points + 1, grid.nodes, grid.points + 1
    else:
        cells, nodes, last = grid.points, grid.coordinates, grid.points - 1
    stride = math.ceil(cells / (MAX_DISPLAY_POINTS - 1))
    index = list(range(0, last + 1, stride))
    if index[-1] != last:
        index.append(last)
    array = np.asarray(index, dtype=np.int64)
    return array, nodes[array]


def _with_boundaries(
    grid: DirichletGrid1D | PeriodicGrid1D, psi: NDArray[np.generic]
) -> NDArray[np.generic]:
    if isinstance(grid, DirichletGrid1D):
        return np.concatenate([[0.0], psi, [0.0]])
    return psi


def _knots(potential: Potential) -> OneDPotentialKnots | None:
    knots = potential.knots()
    if knots is None or not knots[0]:
        return None
    return OneDPotentialKnots(
        x_bohr=[float(x) for x in knots[0]], v_hartree=[float(v) for v in knots[1]]
    )


def _parameter_echo(
    exp: Experiment, values: Mapping[str, ParameterValue]
) -> list[OneDParameterValue]:
    return [OneDParameterValue(id=p.id, value=values[p.id]) for p in exp.parameters]


def _demo(exp: Experiment, values: Mapping[str, ParameterValue]) -> OneDDeliberateDemoNote | None:
    demo = deliberate_demo_for(exp, values)
    if demo is None:
        return None
    return OneDDeliberateDemoNote(
        warning_ids=cast("list[WarningId]", list(demo.warning_ids)), note=demo.note
    )


def _warnings(found: Mapping[WarningId, str]) -> list[OneDWarning]:
    order: tuple[WarningId, ...] = (
        "resolution",
        "box",
        "wall",
        "time_step",
        "split_energy",
        "order",
        "near_degenerate",
    )
    return [OneDWarning(id=key, text=found[key]) for key in order if key in found]


def _labels(labels: Sequence[str]) -> str:
    return "、".join(labels)


def _double_well(depth: float, separation: float) -> PiecewiseConstantPotential:
    half = separation / 2.0
    outer = half + DOUBLE_WELL_WIDTH_BOHR
    if separation == 0.0:
        return PiecewiseConstantPotential((-outer, outer), (0.0, -depth, 0.0))
    return PiecewiseConstantPotential((-outer, -half, half, outer), (0.0, -depth, 0.0, -depth, 0.0))


# --- stationary -------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class _StationarySetup:
    experiment: Experiment
    values: Mapping[str, ParameterValue]
    potential: Potential
    x_min: float
    x_max: float
    dx: float
    periodic: bool
    walls: tuple[WallKind, WallKind]
    count: int
    box_ladder: bool
    point_ladder: bool


def _stationary_setup(experiment_id: str, values: Mapping[str, ParameterValue]) -> _StationarySetup:
    exp = experiment(experiment_id)
    if exp.kind != "stationary":
        raise ValueError(f"实验 {exp.id} 是演化实验，不能请求定态载荷")
    count = level_count_for(exp, values)
    assert count is not None
    flat = PiecewiseConstantPotential((), (0.0,))
    computational: tuple[WallKind, WallKind] = ("computational", "computational")
    if exp.id == "infinite-well":
        half = float(values["width"]) / 2.0
        return _StationarySetup(
            exp, values, flat, -half, half, float(values["dx"]), False,
            ("physical", "physical"), count, False, False,
        )  # fmt: skip
    if exp.id == "harmonic-oscillator":
        box = float(values["box"])
        return _StationarySetup(
            exp, values, HarmonicPotential(float(values["omega"])), -box, box,
            float(values["dx"]), False, computational, count, True, False,
        )  # fmt: skip
    if exp.id == "finite-well":
        box, half = float(values["box"]), float(values["halfwidth"])
        well = PiecewiseConstantPotential((-half, half), (0.0, -float(values["depth"]), 0.0))
        return _StationarySetup(
            exp, values, well, -box, box, float(values["dx"]), False, computational,
            count, True, True,
        )  # fmt: skip
    if exp.id == "double-well":
        well = _double_well(float(values["depth"]), float(values["sep"]))
        return _StationarySetup(
            exp, values, well, -DOUBLE_WELL_BOX_BOHR, DOUBLE_WELL_BOX_BOHR,
            DOUBLE_WELL_DX_BOHR, False, computational, count, True, False,
        )  # fmt: skip
    return _StationarySetup(
        exp, values, flat, 0.0, 2.0 * math.pi, 2.0 * math.pi / RING_POINTS, True,
        ("periodic", "periodic"), count, False, False,
    )  # fmt: skip


def _check_jumps(potential: Potential, grid: DirichletGrid1D | PeriodicGrid1D) -> None:
    if isinstance(potential, PiecewiseConstantPotential):
        for edge in potential.edges:
            if not grid.is_node(edge):
                raise ValueError(f"跳变不在格点上：x = {edge:g} bohr 不是网格节点")


def stationary_workload(experiment_id: str, values: Mapping[str, ParameterValue]) -> int:
    """Interior points summed over every tridiagonal solve the build performs.

    The base solve at ``dx``, the ``dx, dx/2, dx/4`` ladder, the doubled box at
    ``dx, dx/2`` (computational walls) and the point-sampled ladder (finite
    well). Raises ValueError when ``dx`` does not divide the box or a jump is
    off-node, so the route refuses such a request before any solve.
    """

    setup = _stationary_setup(experiment_id, values)
    if setup.periodic:
        return RING_POINTS
    base = DirichletGrid1D.from_spacing(setup.x_min, setup.x_max, setup.dx)
    _check_jumps(setup.potential, base)
    if setup.count > base.points:
        raise ValueError(f"网格只有 {base.points} 个内点，少于要导出的 {setup.count} 个能级")
    ladder = (setup.dx, setup.dx / 2, setup.dx / 4)
    total = base.points + sum(
        DirichletGrid1D.from_spacing(setup.x_min, setup.x_max, h).points for h in ladder
    )
    if setup.box_ladder:
        centre, length = 0.5 * (setup.x_min + setup.x_max), setup.x_max - setup.x_min
        total += sum(
            DirichletGrid1D.from_spacing(centre - length, centre + length, h).points
            for h in ladder[:2]
        )
    if setup.point_ladder:
        total += sum(
            DirichletGrid1D.from_spacing(setup.x_min, setup.x_max, h).points for h in ladder
        )
    return total


def build_stationary(
    experiment_id: str, values: Mapping[str, ParameterValue]
) -> OneDStationaryPayload:
    """The stationary payload of one validated parameter set."""

    setup = _stationary_setup(experiment_id, values)
    if setup.periodic:
        return _build_ring(setup)
    return _build_dirichlet(setup)


def _half_wave_points(energy: float, v_min: float, dx: float) -> float | None:
    kinetic = energy - v_min
    if kinetic <= 1e-12:
        return None
    return math.pi / (dx * math.sqrt(2.0 * kinetic))


def _harmonic_forbidden(level: int, omega: float) -> float:
    turning = closed_form.harmonic_turning_point(level, omega)

    def density(x: float) -> float:
        return float(closed_form.harmonic_eigenfunction(level, np.asarray([x]), omega)[0] ** 2)

    tail, _ = quad(density, turning, turning + 40.0 / math.sqrt(omega), limit=200)
    return 2.0 * tail


def _build_dirichlet(setup: _StationarySetup) -> OneDStationaryPayload:
    exp, values = setup.experiment, setup.values
    grid = DirichletGrid1D.from_spacing(setup.x_min, setup.x_max, setup.dx)
    _check_jumps(setup.potential, grid)
    sampled = setup.potential.sample(grid)
    count = setup.count
    bound = dirichlet_bound_states(grid, sampled, count)
    refinement = refine(setup.potential, setup.x_min, setup.x_max, setup.dx, count)
    box = (
        box_error_estimate(setup.potential, setup.x_min, setup.x_max, setup.dx, count, refinement)
        if setup.box_ladder
        else None
    )
    point = (
        refine(setup.potential, setup.x_min, setup.x_max, setup.dx, count, point=True)
        if setup.point_ladder
        else None
    )
    computational = setup.walls[0] == "computational"
    asymptote = min(setup.potential.asymptotes)
    v_min = float(np.min(sampled))
    index, x_display = _display_nodes(grid)

    references: list[float | None] = [None] * count
    reference_kind: ReferenceKind = "无"
    if exp.id == "infinite-well":
        width = float(values["width"])
        references = [closed_form.infinite_well_energy(k + 1, width) for k in range(count)]
        reference_kind = "解析解"
    elif exp.id == "harmonic-oscillator":
        omega = float(values["omega"])
        references = [closed_form.harmonic_energy(k, omega) for k in range(count)]
        reference_kind = "解析解"
    elif exp.id in ("finite-well", "double-well"):
        exact = (
            closed_form.finite_well_levels(float(values["depth"]), float(values["halfwidth"]))
            if exp.id == "finite-well"
            else closed_form.double_well_levels(
                float(values["depth"]), DOUBLE_WELL_WIDTH_BOHR, float(values["sep"]), count
            )
        )
        reference_kind = "超越方程的根"
        for k in range(count):
            if k < len(exact) and bound.energies[k] < asymptote:
                references[k] = float(exact[k])

    levels: list[LevelResult] = []
    resolution_labels: list[str] = []
    order_labels: list[str] = []
    box_labels: list[str] = []
    worst_points = math.inf
    worst_order: float | None = None
    for k in range(count):
        energy = float(bound.energies[k])
        classification: Literal["bound", "box"] = (
            "box" if computational and energy > asymptote else "bound"
        )
        label = (
            f"n = {k + 1}"
            if exp.id == "infinite-well"
            else f"n = {k}"
            if exp.id == "harmonic-oscillator"
            else f"能级 {k}"
        )
        psi = bound.states[k]
        density = psi**2
        metrics: list[Metric] = []
        reference = references[k]
        metrics.append(
            _metric(
                "energy",
                "能量 E",
                "hartree",
                energy,
                scope="level",
                reference=reference,
                kind=reference_kind if reference is not None else "无",
            )
        )
        points = _half_wave_points(energy, v_min, setup.dx)
        resolved = True
        if points is not None:
            resolved = points >= HALF_WAVE_POINTS_MINIMUM
            worst_points = min(worst_points, points)
            if not resolved:
                resolution_labels.append(label)
            metrics.append(
                _metric(
                    "half_wave_points",
                    "每半波长格点数",
                    None,
                    points,
                    scope="level",
                    threshold=HALF_WAVE_POINTS_MINIMUM,
                    state="ok" if resolved else "warn",
                )
            )
        turning: list[float] = []
        if exp.id == "harmonic-oscillator":
            omega = float(values["omega"])
            edge = math.sqrt(2.0 * energy) / omega
            turning = [-edge, edge]
            outside = 1.0 - region_weights(grid, -edge, edge)
            metrics.append(
                _metric(
                    "forbidden_probability",
                    "禁区概率",
                    None,
                    float(np.sum(outside * density) * grid.dx),
                    scope="level",
                    reference=_harmonic_forbidden(k, omega),
                    kind="解析解",
                )
            )
        elif classification == "bound" and exp.id in ("finite-well", "double-well"):
            assert isinstance(setup.potential, PiecewiseConstantPotential)
            turning = list(setup.potential.edges)
            inside = sum(
                (
                    region_weights(grid, lo, hi)
                    for lo, hi, value in zip(
                        (-math.inf, *setup.potential.edges),
                        (*setup.potential.edges, math.inf),
                        setup.potential.values,
                        strict=True,
                    )
                    if value < energy
                ),
                np.zeros(grid.points),
            )
            forbidden = float(np.sum((1.0 - inside) * density) * grid.dx)
            if exp.id == "finite-well" and reference is not None:
                parity: Literal["even", "odd"] = "even" if k % 2 == 0 else "odd"
                metrics.append(
                    _metric(
                        "forbidden_probability",
                        "禁区概率",
                        None,
                        forbidden,
                        scope="level",
                        reference=closed_form.finite_well_outside_probability(
                            float(values["depth"]), float(values["halfwidth"]), reference, parity
                        ),
                        kind="超越方程的根",
                    )
                )
                metrics.append(
                    _metric(
                        "decay_length",
                        "禁区衰减长度 1/κ",
                        "bohr",
                        1.0 / math.sqrt(-2.0 * energy),
                        scope="level",
                        reference=1.0 / math.sqrt(-2.0 * reference),
                        kind="超越方程的根",
                    )
                )
            else:
                metrics.append(
                    _metric("forbidden_probability", "禁区概率", None, forbidden, scope="level")
                )
        order = refinement.observed_order[k]
        if order is not None:
            checked = classification == "bound" and resolved
            in_range = ORDER_RANGE[0] <= order <= ORDER_RANGE[1]
            if checked:
                if worst_order is None or abs(order - 2.0) > abs(worst_order - 2.0):
                    worst_order = order
                if not in_range:
                    order_labels.append(label)
            metrics.append(
                _metric(
                    "observed_order",
                    "观测收敛阶 p",
                    None,
                    order,
                    scope="level",
                    reference=2.0,
                    kind="Richardson 外推",
                    threshold=ORDER_RANGE[1] - 2.0,
                    state=("ok" if in_range else "warn") if checked else "info",
                )
            )
        point_order = None if point is None else point.observed_order[k]
        if point_order is not None:
            metrics.append(
                _metric(
                    "point_order",
                    "单侧逐点取样的收敛阶",
                    None,
                    point_order,
                    scope="level",
                    kind="Richardson 外推",
                )
            )
        grid_estimate = float(refinement.grid_error_estimate[k])
        metrics.append(
            _metric(
                "grid_estimate",
                "网格误差估计 E(Δx) − E_R",
                "hartree",
                grid_estimate,
                scope="level",
                kind="Richardson 外推",
            )
        )
        flagged = False
        if box is not None:
            below = box.below_precision[k]
            estimate = 0.0 if below else float(box.estimate[k])
            limit = max(BOX_FLAG_FLOOR_HARTREE, BOX_FLAG_FRACTION * abs(grid_estimate))
            flagged = classification == "bound" and not below and abs(estimate) > limit
            if flagged:
                box_labels.append(label)
            metrics.append(
                _metric(
                    "box_estimate",
                    "盒子误差估计 E_R(X) − E_R(2X)",
                    "hartree",
                    estimate,
                    scope="level",
                    kind="Richardson 外推",
                    threshold=limit,
                    state="warn" if flagged else ("ok" if classification == "bound" else "info"),
                )
            )
        if reference is not None:
            metrics.append(
                _metric(
                    "actual_error",
                    "实际误差 E(Δx) − E_精确",
                    "hartree",
                    energy - reference,
                    scope="level",
                    kind=reference_kind,
                )
            )
        levels.append(
            LevelResult(
                level=k,
                label=label,
                energy_hartree=energy,
                psi_real=_rounded(_with_boundaries(grid, psi)[index]),
                psi_imag=None,
                nodes=bound.nodes[k],
                turning_points_bohr=turning,
                classification=classification,
                box_flag=flagged,
                metrics=metrics,
            )
        )

    found: dict[WarningId, str] = {}
    if resolution_labels:
        found["resolution"] = (
            f"分辨率不足：{_labels(resolution_labels)} 每半波长不足 5 个格点"
            f"（最少 {worst_points:.1f} 个），这些能级的离散化误差已不是 O(Δx²) 的小量。"
        )
    if box_labels:
        found["box"] = (
            f"盒子影响显著：{_labels(box_labels)} 的盒子估计超过 max(1e-6 Ha, 0.1×网格估计)，"
            "计算盒壁把能级抬高了。"
        )
    if order_labels:
        found["order"] = (
            f"收敛阶偏离 2：{_labels(order_labels)} 的观测阶不在 [1.8, 2.2] 内，"
            "Richardson 估计不可信。"
        )
    warnings = _warnings(found)

    gram = bound.states @ bound.states.T * grid.dx
    deviation = float(np.max(np.abs(gram - np.eye(count))))
    trust = [
        _metric(
            "orthonormality",
            "正交归一 max|⟨ψᵢ|ψⱼ⟩ − δᵢⱼ|",
            None,
            deviation,
            threshold=NORM_TOLERANCE,
            state="ok" if deviation <= NORM_TOLERANCE else "error",
        ),
        _metric(
            "nodes",
            "节点数 = 序号的能级数",
            None,
            float(sum(1 for k, nodes in enumerate(bound.nodes) if nodes == k)),
            reference=float(count),
            threshold=None,
            state="ok" if all(nodes == k for k, nodes in enumerate(bound.nodes)) else "error",
        ),
    ]
    run_metrics: list[Metric] = []
    if exp.id == "infinite-well":
        width = float(values["width"])
        discrete = [
            closed_form.infinite_well_discrete_energy(k + 1, width, setup.dx) for k in range(count)
        ]
        spread = max(
            abs(float(bound.energies[k]) - discrete[k]) / max(abs(discrete[k]), 1.0)
            for k in range(count)
        )
        trust.append(
            _metric(
                "discrete_spectrum",
                "与离散精确谱的相对差",
                None,
                spread,
                kind="离散精确谱",
                threshold=1e-12,
                state="ok" if spread <= 1e-12 else "error",
            )
        )
        run_metrics.append(
            _metric("spectrum_ceiling", "离散谱上限 2/Δx²", "hartree", 2.0 / setup.dx**2)
        )
    trust.append(
        _metric(
            "order",
            "最偏离 2 的观测收敛阶",
            None,
            2.0 if worst_order is None else worst_order,
            reference=2.0,
            kind="Richardson 外推",
            threshold=ORDER_RANGE[1] - 2.0,
            state="info" if worst_order is None else ("warn" if order_labels else "ok"),
        )
    )
    if box is not None:
        worst_box = max(
            (
                abs(0.0 if box.below_precision[k] else float(box.estimate[k]))
                for k in range(count)
                if levels[k].classification == "bound"
            ),
            default=0.0,
        )
        trust.append(
            _metric(
                "box",
                "束缚态盒子估计的最大绝对值",
                "hartree",
                worst_box,
                threshold=BOX_FLAG_FLOOR_HARTREE,
                state="warn" if box_labels else "ok",
            )
        )
    trust.append(
        _metric(
            "resolution",
            "最少的每半波长格点数",
            None,
            worst_points,
            threshold=HALF_WAVE_POINTS_MINIMUM,
            state="warn" if resolution_labels else "ok",
        )
    )
    if exp.id == "finite-well":
        exact_count = len(
            closed_form.finite_well_levels(float(values["depth"]), float(values["halfwidth"]))
        )
        run_metrics.append(
            _metric(
                "bound_count",
                "束缚态数",
                None,
                float(sum(1 for level in levels if level.classification == "bound")),
                reference=float(exact_count),
                kind="超越方程的根",
            )
        )
    if exp.id == "double-well":
        exact = closed_form.double_well_levels(
            float(values["depth"]), DOUBLE_WELL_WIDTH_BOHR, float(values["sep"]), 2
        )
        run_metrics.append(
            _metric(
                "delta_e",
                "劈裂 ΔE = E₁ − E₀",
                "hartree",
                float(bound.energies[1] - bound.energies[0]),
                reference=float(exact[1] - exact[0]) if len(exact) >= 2 else None,
                kind="超越方程的根" if len(exact) >= 2 else "无",
            )
        )

    convergence = OneDConvergence(
        dx_bohr=list(refinement.dx),
        energies_hartree=[[float(v) for v in row] for row in refinement.energies],
        richardson_hartree=[float(v) for v in refinement.richardson],
        grid_error_estimate_hartree=[float(v) for v in refinement.grid_error_estimate],
        observed_order=list(refinement.observed_order),
        reference_hartree=references,
        point_sampling=None
        if point is None
        else OneDPointSampling(
            energies_hartree=[[float(v) for v in row] for row in point.energies],
            observed_order=list(point.observed_order),
        ),
    )
    box_model = (
        None
        if box is None
        else OneDBoxEstimate(
            x_min_doubled_bohr=box.x_min_doubled,
            x_max_doubled_bohr=box.x_max_doubled,
            box_error_estimate_hartree=[
                0.0 if below else float(value)
                for value, below in zip(box.estimate, box.below_precision, strict=True)
            ],
            below_precision=list(box.below_precision),
        )
    )
    metadata = OneDMetadata(
        experiment=exp.id,
        title=exp.title,
        parameters=_parameter_echo(exp, values),
        units=OneDUnits(),
        boundary="dirichlet",
        scheme=None,
        x_min_bohr=setup.x_min,
        x_max_bohr=setup.x_max,
        points=grid.points,
        dx_bohr=setup.dx,
        display_stride=int(index[1] - index[0]),
        potential_sampling=setup.potential.sampling,
        jumps_on_nodes=not isinstance(setup.potential, PiecewiseConstantPotential)
        or setup.potential.jumps_on_nodes(grid),
        sign_convention=_DIRICHLET_SIGN,
        walls=OneDWalls(left=setup.walls[0], right=setup.walls[1]),
        references=list(_STATIONARY_REFERENCES),
        warnings=warnings,
        deliberate_demo=_demo(exp, values),
    )
    return OneDStationaryPayload(
        metadata=metadata,
        x_bohr=_rounded(x_display),
        potential_hartree=_rounded(setup.potential.evaluate(x_display)),
        potential_knots=_knots(setup.potential),
        levels=levels,
        convergence=convergence,
        box=box_model,
        headline_metric_ids={view: list(ids) for view, ids in exp.headline_metric_ids.items()},
        metrics=run_metrics,
        trust=trust,
        warnings=warnings,
    )


def _cyclic_nodes(psi: FloatArray) -> int:
    start = int(np.argmax(np.abs(psi)))
    rolled = np.roll(psi, -start)
    return count_nodes(np.append(rolled, rolled[0]))


def _build_ring(setup: _StationarySetup) -> OneDStationaryPayload:
    exp, values = setup.experiment, setup.values
    basis: Literal["complex", "real"] = "complex" if values["basis"] == "complex" else "real"
    grid = PeriodicGrid1D(setup.x_min, setup.x_max, RING_POINTS)
    states = ring_states(grid, RING_M_MAX, basis)
    index, x_display = _display_nodes(grid)
    levels: list[LevelResult] = []
    worst_points = math.inf
    spread = 0.0
    for k, m in enumerate(states.m):
        psi = states.states[k]
        energy = float(states.energies[k])
        discrete = 2.0 * math.sin(m * grid.dx / 2.0) ** 2 / grid.dx**2
        spread = max(spread, abs(energy - discrete) / max(abs(discrete), 1.0))
        if basis == "complex":
            label = "m = 0" if m == 0 else f"m = {m:+d}"
        else:
            label = (
                "1"
                if m == 0
                else f"{'cos' if states.parity[k] == 'even' else 'sin'} {'' if m == 1 else m}x"
            )
        metrics = [
            _metric(
                "energy",
                "能量 E",
                "hartree",
                energy,
                scope="level",
                reference=closed_form.ring_energy(m),
                kind="解析解",
            ),
            _metric(
                "current",
                "概率流 j（离散边流）",
                "(hbar/hartree)^-1",
                float(states.current[k]),
                scope="level",
                reference=closed_form.ring_current(m) if basis == "complex" else 0.0,
                kind="解析解",
            ),
        ]
        points = _half_wave_points(energy, 0.0, grid.dx)
        if points is not None:
            worst_points = min(worst_points, points)
            metrics.append(
                _metric(
                    "half_wave_points",
                    "每半波长格点数",
                    None,
                    points,
                    scope="level",
                    threshold=HALF_WAVE_POINTS_MINIMUM,
                    state="ok" if points >= HALF_WAVE_POINTS_MINIMUM else "warn",
                )
            )
        levels.append(
            LevelResult(
                level=k,
                label=label,
                energy_hartree=energy,
                psi_real=_rounded(np.real(psi)[index]),
                psi_imag=_rounded(np.imag(psi)[index]) if basis == "complex" else None,
                nodes=None if basis == "complex" else _cyclic_nodes(np.real(psi)),
                turning_points_bohr=[],
                classification="bound",
                box_flag=False,
                metrics=metrics,
            )
        )
    gram = states.states.conj() @ states.states.T * grid.dx
    deviation = float(np.max(np.abs(gram - np.eye(len(states.m)))))
    resolution_ok = worst_points >= HALF_WAVE_POINTS_MINIMUM
    found: dict[WarningId, str] = {}
    if not resolution_ok:
        found["resolution"] = f"分辨率不足：每半波长最少只有 {worst_points:.1f} 个格点。"
    warnings = _warnings(found)
    trust = [
        _metric(
            "orthonormality",
            "正交归一 max|⟨ψᵢ|ψⱼ⟩ − δᵢⱼ|",
            None,
            deviation,
            threshold=NORM_TOLERANCE,
            state="ok" if deviation <= NORM_TOLERANCE else "error",
        ),
        _metric(
            "discrete_spectrum",
            "与离散精确谱的相对差",
            None,
            spread,
            kind="离散精确谱",
            threshold=1e-12,
            state="ok" if spread <= 1e-12 else "error",
        ),
        _metric(
            "resolution",
            "最少的每半波长格点数",
            None,
            worst_points,
            threshold=HALF_WAVE_POINTS_MINIMUM,
            state="ok" if resolution_ok else "warn",
        ),
    ]
    sign = (
        "复基：ψ_m 在 x = 0 处为正实数"
        if basis == "complex"
        else "实基：cos 态在 x = 0 处为正，sin 态在 x = 0 处斜率为正"
    )
    metadata = OneDMetadata(
        experiment=exp.id,
        title=exp.title,
        parameters=_parameter_echo(exp, values),
        units=OneDUnits(),
        boundary="periodic",
        scheme=None,
        x_min_bohr=setup.x_min,
        x_max_bohr=setup.x_max,
        points=grid.points,
        dx_bohr=grid.dx,
        display_stride=int(index[1] - index[0]),
        potential_sampling="cell-average",
        jumps_on_nodes=True,
        sign_convention=sign,
        walls=OneDWalls(left="periodic", right="periodic"),
        references=list(_STATIONARY_REFERENCES),
        warnings=warnings,
        deliberate_demo=_demo(exp, values),
    )
    return OneDStationaryPayload(
        metadata=metadata,
        x_bohr=_rounded(x_display),
        potential_hartree=_rounded(np.zeros(len(index))),
        potential_knots=None,
        levels=levels,
        convergence=None,
        box=None,
        headline_metric_ids={view: list(ids) for view, ids in exp.headline_metric_ids.items()},
        metrics=[],
        trust=trust,
        warnings=warnings,
    )
```

- [ ] **Step 5: Run it and see it pass**

Run: `uv run --locked --no-sync pytest tests/test_lab1d_stationary.py tests/test_lab1d_models.py tests/test_lab1d_catalog.py -q`
Expected: `94 passed` in about 4 s (17 + 28 + 49).

- [ ] **Step 6: Gate and commit**

```bash
uv run --locked ruff check --fix src/quviz/lab1d/builders.py tests/test_lab1d_stationary.py tests/conftest.py
uv run --locked ruff format src/quviz/lab1d/builders.py tests/test_lab1d_stationary.py tests/conftest.py
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy
uv run --locked --group docs pytest --cov=quviz --cov-report=term-missing -q
git add src/quviz/lab1d/builders.py tests/test_lab1d_stationary.py tests/conftest.py
git commit -m "feat(lab1d): build deterministic stationary payloads with server-side verdicts" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

Expected: clean, all green (including `tests/test_conftest_policy.py`, which copies `conftest.py` into throwaway projects; the fixture's imports are local, so those projects never import `quviz.lab1d`), coverage at least 85%.

---

### Task B4: Evolution builders

**Complexity:** judgment

**Files:**
- Modify: `src/quviz/lab1d/builders.py` (docstring, imports, constants, append the evolution section)
- Test: `tests/test_lab1d_evolution.py` (create)

**Interfaces:**
- Consumes: Task B3's `builders.py` helpers (`_metric`, `_rounded`, `_with_boundaries`, `_knots`, `_parameter_echo`, `_demo`, `_warnings`, `_double_well`, `_check_jumps`, `Potential`, `DOUBLE_WELL_*`, `NORM_TOLERANCE`, `_DIRICHLET_SIGN`); Part A: `crank_nicolson(grid, potential, psi0, *, dt, substeps, wall_kind, regions, cuts, max_display_points) -> EvolutionResult`, `split_operator(grid, potential, psi0, *, dt, substeps, regions, cuts, max_display_points) -> EvolutionResult`, `gaussian_packet(grid, *, x0, sigma0, k0)`, `Region(id, lower, upper)`, `EDGE_THRESHOLD`, `EvolutionResult` fields (`display_index`, `display_x`, `psi`, `norm_error`, `energy_drift`, `continuity_residual`, `edge_probability`, `mean_x`, `sigma_x`, `regions`, `flux`, `first_edge_frame`, `energy0`, `e_ref`, `steps`, `energy_spread`), and the closed forms `free_gaussian_mean/width/density`, `periodized_gaussian_density`, `coherent_state_mean`, `barrier_transmission`, `momentum_averaged_transmission(k0, sigma_k, height, width)`, `two_level_right_probability(t, *, delta_e, c)`, `double_well_levels`, `infinite_well_energy`.
- Produces:
  - `@dataclass(frozen=True, slots=True) class EvolutionWorkload(scheme, points, steps)`; `evolution_workload(experiment_id, values) -> EvolutionWorkload` (no propagation; ValueError for a stationary id or an off-node jump).
  - `build_evolution(experiment_id, values) -> OneDEvolutionPayload` (module-level name).
  - Series ids (contract): `norm_error`, `energy_drift`, `continuity_residual` (log), `mean_x`, `sigma_x` (linear), `edge_probability` (log, computational walls only), barrier `p_left`, `p_barrier`, `p_right`, `flux_right`, double-well-tunnelling `p_left`, `p_right` (two-level reference on `p_right`).
  - Run metric ids: `norm_error_max`, `energy_drift_max`, `continuity_residual_max` (all); `edge_probability_max` (computational walls); `mean_x_final`, `density_error_max` (experiments with a closed-form density); `group_velocity` (free packet); `mean_x_amplitude`, `beat_period` (well superposition; `beat_period` only for two states); `mean_x_max_deviation`, `energy_change_max` (coherent state); `p_right_final`, `transmission_mean`, `transmission_plane_wave`, `flux_identity` (barrier); `tunnelling_period`, `p_right_final`, `p_right_max` (double-well tunnelling). Trust ids: `norm`, `energy`, `continuity`, `edge` (computational walls), `resolution`, `time_step` (Crank–Nicolson).
- Rules implemented here (spec §6, D8–D11): `times_au[f] = f * T / 120`; `density_max` is taken from the rounded arrays so the fixed y range holds every drawn value; periodic grids report circular `mean_x`/`sigma_x` computed from the full-grid frames (so the ring packet's centroid crosses the seam continuously; Part A's `EvolutionResult.mean_x` is used only on Dirichlet grids); resolution is k_max·Δx ≤ 0.5 for Crank–Nicolson and < π for split-operator, with k_max = |k₀| + 3/(2σ₀) for packets and √(2(⟨H⟩ + 3ΔH − V_min)) otherwise; `time_step` warns when 3ΔH·Δt/2 > 0.15; `split_energy` warns when the relative ⟨H⟩ fluctuation exceeds 1e-3; `wall` when `first_edge_frame` is not null.

- [ ] **Step 1: Write the failing test** — create `tests/test_lab1d_evolution.py`:

```python
"""``quviz.lab1d.builders``: evolution payloads -- frames, diagnostics, references, verdicts.

Every expected value below was measured from the builders at the catalogue
settings (plan Task B4). Payloads come from the session-scoped
``one_d_payload`` fixture, so the 27 evolution payloads are built once per
session and shared with the route and fixture tests.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping
from typing import Any

import pytest

from quviz.lab1d.builders import build_evolution, evolution_workload
from quviz.lab1d.catalog import EXPERIMENTS, static_combinations
from quviz.lab1d.models import Metric, OneDEvolutionPayload, Series

Payload = Callable[[str, Mapping[str, float | str]], Any]

EVOLUTION_COMBINATIONS = [
    (entry.id, values)
    for entry in EXPERIMENTS
    if entry.kind == "evolution"
    for values in static_combinations(entry)
]


def run_metric(payload: OneDEvolutionPayload, metric_id: str) -> Metric:
    return next(entry for entry in payload.metrics if entry.id == metric_id)


def series(payload: OneDEvolutionPayload, series_id: str) -> Series:
    return next(entry for entry in payload.series if entry.id == series_id)


@pytest.mark.parametrize(
    ("experiment_id", "values", "expected"),
    [
        ("free-packet", {"k": 2.0, "dx": 0.1}, ("crank-nicolson", 799, 2_400)),
        ("barrier", {"height": 1.0, "energy": 0.5, "width": 1.0}, ("crank-nicolson", 3_599, 2_760)),
        (
            "barrier",
            {"height": 1.0, "energy": 0.25, "width": 1.0},
            ("crank-nicolson", 3_599, 3_960),
        ),
        ("double-well-tunnelling", {"sep": 1.0}, ("crank-nicolson", 3_199, 4_080)),
        ("well-superposition", {"states": "1-2"}, ("crank-nicolson", 255, 3_600)),
        ("ring-packet", {"k": 4.0}, ("split-operator", 400, 240)),
        (
            "coherent-state",
            {"x0": 3.0, "scheme": "split-operator", "substeps": 20.0},
            ("split-operator", 256, 2_400),
        ),
    ],
)
def test_evolution_workload_counts_grid_points_and_steps_without_propagating(
    experiment_id: str, values: dict[str, float | str], expected: tuple[str, int, int]
) -> None:
    work = evolution_workload(experiment_id, values)
    assert (work.scheme, work.points, work.steps) == expected


def test_a_stationary_experiment_is_not_an_evolution() -> None:
    with pytest.raises(ValueError, match="是定态实验"):
        evolution_workload("ring", {"basis": "real"})


@pytest.mark.parametrize(("experiment_id", "values"), EVOLUTION_COMBINATIONS)
def test_every_static_evolution_payload_keeps_the_frame_contract(
    one_d_payload: Payload, experiment_id: str, values: dict[str, float | str]
) -> None:
    payload = one_d_payload(experiment_id, values)
    meta = payload.metadata
    points = len(payload.x_bohr)
    assert points <= 1024
    assert len(payload.times_au) == 121 and payload.times_au[0] == 0.0
    assert payload.times_au[-1] == pytest.approx(meta.duration_au, abs=1e-6)
    for frame in (1, 60, 120):
        assert payload.times_au[frame] == round(frame * meta.duration_au / 120, 6)
    assert meta.steps == 120 * meta.substeps_per_frame
    assert meta.duration_au == pytest.approx(meta.steps * meta.dt_au, rel=1e-12)
    assert all(len(row) == points for row in (*payload.psi_real, *payload.psi_imag))
    stride = meta.display_stride
    assert payload.x_bohr[1] - payload.x_bohr[0] == pytest.approx(stride * meta.dx_bohr, abs=2e-6)
    if meta.boundary == "dirichlet":
        assert (payload.x_bohr[0], payload.x_bohr[-1]) == (meta.x_min_bohr, meta.x_max_bohr)
        assert all(row[0] == 0.0 == row[-1] for row in payload.psi_real)
    else:
        assert payload.x_bohr[0] == meta.x_min_bohr and payload.x_bohr[-1] < meta.x_max_bohr
    computational = meta.walls.left == "computational"
    ids = [entry.id for entry in payload.series]
    assert ids[:5] == ["norm_error", "energy_drift", "continuity_residual", "mean_x", "sigma_x"]
    assert ("edge_probability" in ids) is computational
    assert all(len(entry.values) == 121 for entry in payload.series)
    trust_ids = [row.id for row in payload.trust]
    expected_trust = ["norm", "energy", "continuity"]
    if computational:
        expected_trust.append("edge")
    expected_trust.append("resolution")
    if meta.scheme == "crank-nicolson":
        expected_trust.append("time_step")
        assert meta.e_ref_hartree == meta.energy0_hartree
    assert trust_ids == expected_trust
    checked = ("norm", "energy", "continuity") if meta.scheme == "crank-nicolson" else ("norm",)
    assert all(row.state == "ok" for row in payload.trust if row.id in checked)
    assert run_metric(payload, "norm_error_max").value <= 1e-10
    if meta.scheme == "crank-nicolson":
        assert run_metric(payload, "energy_drift_max").value <= 1e-10
        assert run_metric(payload, "continuity_residual_max").value <= 1e-10
    if payload.first_edge_frame is not None:
        edge = series(payload, "edge_probability").values
        assert edge[payload.first_edge_frame] > 1e-6
        assert all(value <= 1e-6 for value in edge[: payload.first_edge_frame])
    has_reference = "ref" in {entry.id: entry.overlays for entry in EXPERIMENTS}[experiment_id]
    assert (payload.reference_density is not None) is has_reference
    drawn = max(
        re * re + im * im
        for row_re, row_im in zip(payload.psi_real, payload.psi_imag, strict=True)
        for re, im in zip(row_re, row_im, strict=True)
    )
    assert payload.density_max >= drawn


def test_the_free_packet_lags_where_the_grid_disperses_and_meets_the_wall_at_k_4(
    one_d_payload: Payload,
) -> None:
    finals = [
        run_metric(one_d_payload("free-packet", {"k": 2.0, "dx": dx}), "mean_x_final")
        for dx in (0.2, 0.1, 0.05)
    ]
    assert [round(entry.value, 3) for entry in finals] == [13.336, 13.833, 13.958]
    assert all(entry.reference == 14.0 and entry.reference_kind == "解析解" for entry in finals)
    velocities = [
        run_metric(one_d_payload("free-packet", {"k": 4.0, "dx": dx}), "group_velocity").value
        for dx in (0.2, 0.1, 0.05)
    ]
    assert [round(value, 3) for value in velocities] == [3.587, 3.894, 3.973]
    frames = [
        one_d_payload("free-packet", {"k": 4.0, "dx": dx}).first_edge_frame
        for dx in (0.2, 0.1, 0.05)
    ]
    assert frames == [95, 85, 82]
    for dx in (0.2, 0.1, 0.05):
        calm = one_d_payload("free-packet", {"k": 2.0, "dx": dx})
        assert calm.first_edge_frame is None
        assert run_metric(calm, "edge_probability_max").value <= 4e-10


def test_the_well_superposition_beats_with_the_discrete_dipole_amplitude(
    one_d_payload: Payload,
) -> None:
    beating = one_d_payload("well-superposition", {"states": "1-2"})
    amplitude = run_metric(beating, "mean_x_amplitude")
    assert round(amplitude.reference, 6) == 0.360253
    assert amplitude.reference == pytest.approx(32 / (9 * math.pi**2), rel=1e-5)
    assert abs(amplitude.value - amplitude.reference) <= 1e-5
    assert series(beating, "mean_x").values[0] < 0
    assert round(run_metric(beating, "beat_period").value, 3) == 1.698
    for states in ("1", "1-2"):
        still = one_d_payload("well-superposition", {"states": states})
        assert run_metric(still, "continuity_residual_max").value <= 1e-10
    assert "beat_period" not in {
        entry.id for entry in one_d_payload("well-superposition", {"states": "1"}).metrics
    }


def test_the_ring_packet_is_exact_and_crosses_the_seam(one_d_payload: Payload) -> None:
    slow = one_d_payload("ring-packet", {"k": 2.0})
    fast = one_d_payload("ring-packet", {"k": 4.0})
    assert run_metric(slow, "mean_x_final").value == pytest.approx(14.0, abs=1e-9)
    assert run_metric(fast, "mean_x_final").value == pytest.approx(38.0, abs=1e-9)
    assert run_metric(fast, "mean_x_final").reference_kind == "周期化解析解"
    for payload in (slow, fast):
        assert run_metric(payload, "density_error_max").value <= 1e-9
        assert series(payload, "sigma_x").values[-1] == pytest.approx(math.sqrt(13.0), rel=1e-9)
        assert payload.first_edge_frame is None and payload.warnings == []


def test_the_coherent_state_separates_the_two_schemes(one_d_payload: Payload) -> None:
    def coherent(scheme: str, substeps: float) -> OneDEvolutionPayload:
        values = {"x0": 3.0, "scheme": scheme, "substeps": substeps}
        payload: OneDEvolutionPayload = one_d_payload("coherent-state", values)
        return payload

    cn_one, cn_ten = coherent("crank-nicolson", 1.0), coherent("crank-nicolson", 10.0)
    assert round(run_metric(cn_one, "mean_x_max_deviation").value, 4) == 0.4151
    assert round(run_metric(cn_one, "mean_x_final").value, 4) == 2.8883
    assert round(run_metric(cn_ten, "mean_x_max_deviation").value, 4) == 0.0067
    split_one, split_ten = coherent("split-operator", 1.0), coherent("split-operator", 10.0)
    assert round(run_metric(split_one, "energy_change_max").value, 5) == 0.01234
    assert round(run_metric(split_one, "energy_drift_max").value, 5) == 0.00247
    assert round(run_metric(split_one, "mean_x_max_deviation").value, 4) == 0.0151
    ratio = (
        run_metric(split_one, "energy_change_max").value
        / run_metric(split_ten, "energy_change_max").value
    )
    assert 95.0 <= ratio <= 105.0
    assert [row.state for row in split_one.trust if row.id == "energy"] == ["warn"]
    assert [row.state for row in cn_one.trust if row.id == "time_step"] == ["warn"]
    assert cn_one.metadata.e_ref_hartree == pytest.approx(5.0, abs=1e-5)


@pytest.mark.parametrize(
    ("energy", "width", "measured", "averaged", "plane"),
    [
        (0.5, 1.0, 0.41974, 0.41976, 0.41997),
        (0.5, 2.0, 0.07597, 0.07597, 0.07065),
        (1.0, 1.0, 0.66459, 0.66447, 0.66667),
        (2.0, 1.0, 0.88938, 0.88923, 0.8913),
    ],
)
def test_barrier_transmission_is_the_momentum_average_not_the_plane_wave_value(
    one_d_payload: Payload,
    energy: float,
    width: float,
    measured: float,
    averaged: float,
    plane: float,
) -> None:
    payload = one_d_payload("barrier", {"height": 1.0, "energy": energy, "width": width})
    assert round(run_metric(payload, "p_right_final").value, 5) == measured
    assert round(run_metric(payload, "transmission_mean").value, 5) == averaged
    assert round(run_metric(payload, "transmission_plane_wave").value, 5) == plane


@pytest.mark.parametrize("energy", [0.5, 1.0, 2.0])
@pytest.mark.parametrize("width", [0.5, 1.0, 2.0])
def test_every_barrier_run_matches_its_momentum_average_and_the_flux_identity(
    one_d_payload: Payload, energy: float, width: float
) -> None:
    payload = one_d_payload("barrier", {"height": 1.0, "energy": energy, "width": width})
    measured = run_metric(payload, "p_right_final")
    assert measured.reference_kind == "动量平均透射率"
    assert abs(measured.value - measured.reference) <= 2e-4
    assert run_metric(payload, "flux_identity").value <= 1e-11
    right, flux = series(payload, "p_right").values, series(payload, "flux_right").values
    assert max(abs(r - right[0] - f) for r, f in zip(right, flux, strict=True)) <= 1e-11


def test_double_well_tunnelling_follows_the_two_level_formula(one_d_payload: Payload) -> None:
    near = one_d_payload("double-well-tunnelling", {"sep": 0.5})
    right = series(near, "p_right")
    assert right.reference_kind == "两能级公式"
    assert round(right.values[0], 5) == 0.00678
    assert round(max(right.values), 4) == 0.9932
    assert round(right.values[-1], 4) == 0.1676
    assert (
        max(abs(a - b) for a, b in zip(right.values, right.reference_values or [], strict=True))
        <= 2e-6
    )
    assert round(run_metric(near, "tunnelling_period").value, 3) == 18.759
    far = one_d_payload("double-well-tunnelling", {"sep": 1.5})
    assert round(series(far, "p_right").values[-1], 4) == 0.0175


def test_an_evolution_build_is_byte_identical_when_repeated() -> None:
    values = {"k": 2.0}
    assert build_evolution("ring-packet", values).model_dump_json() == (
        build_evolution("ring-packet", values).model_dump_json()
    )
```

- [ ] **Step 2: Run it and see it fail**

Run: `uv run --locked --no-sync pytest tests/test_lab1d_evolution.py -q`
Expected: a collection error, `ImportError: cannot import name 'build_evolution' from 'quviz.lab1d.builders'`.

- [ ] **Step 3: Replace the module docstring.** In `src/quviz/lab1d/builders.py` replace

```python
# ruff: noqa: RUF001 -- the Chinese UI text below uses full-width punctuation on purpose.
"""Deterministic payload builders of the one-dimensional lab.

``build_stationary`` takes a validated parameter set
(:func:`quviz.lab1d.catalog.parse_values`) and returns the payload the route
serves; the same input built twice gives identical bytes (no timing fields,
no randomness). The experiment constants of spec section 6 live here; the
catalogue owns only what a reader can change. Every verdict -- ``trust`` rows,
``warnings``, the deliberate-demo note -- is computed here (spec D14), and the
front end displays it verbatim.

:func:`stationary_workload` sizes a request without solving anything, so the
route can refuse it before a builder runs.
"""
```

with

```python
# ruff: noqa: RUF001 -- the Chinese UI text below uses full-width punctuation on purpose.
"""Deterministic payload builders of the one-dimensional lab.

``build_stationary`` and ``build_evolution`` take a validated parameter set
(:func:`quviz.lab1d.catalog.parse_values`) and return the payload the route
serves; the same input built twice gives identical bytes (no timing fields,
no randomness). The experiment constants of spec section 6 live here; the
catalogue owns only what a reader can change. Every verdict -- ``trust`` rows,
``warnings``, the deliberate-demo note -- is computed here (spec D14), and the
front end displays it verbatim.

:func:`stationary_workload` and :func:`evolution_workload` size a request
without solving anything, so the route can refuse it before a builder runs.
"""
```

- [ ] **Step 4: Extend the imports.** Replace the block

```python
from quviz.lab1d.models import (
    LevelResult,
    Metric,
    MetricState,
    OneDBoxEstimate,
    OneDConvergence,
    OneDDeliberateDemo,
    OneDDeliberateDemoNote,
    OneDExperiment,
    OneDMetadata,
    OneDParameter,
    OneDParameterValue,
    OneDPointSampling,
    OneDPotentialKnots,
    OneDStationaryPayload,
    OneDUnits,
    OneDWalls,
    OneDWarning,
    ReferenceKind,
    WallKind,
    WarningId,
)
from quviz.physics import one_dimensional as closed_form
from quviz.solvers.eigen import (
    box_error_estimate,
    count_nodes,
    dirichlet_bound_states,
    refine,
    region_weights,
    ring_states,
)
from quviz.solvers.grid import DirichletGrid1D, PeriodicGrid1D
from quviz.solvers.potentials import HarmonicPotential, PiecewiseConstantPotential
```

with

```python
from quviz.lab1d.models import (
    FRAMES,
    LevelResult,
    Metric,
    MetricState,
    OneDBoxEstimate,
    OneDConvergence,
    OneDDeliberateDemo,
    OneDDeliberateDemoNote,
    OneDEvolutionMetadata,
    OneDEvolutionPayload,
    OneDExperiment,
    OneDMetadata,
    OneDParameter,
    OneDParameterValue,
    OneDPointSampling,
    OneDPotentialKnots,
    OneDStationaryPayload,
    OneDUnits,
    OneDWalls,
    OneDWarning,
    ReferenceKind,
    Series,
    WallKind,
    WarningId,
)
from quviz.physics import one_dimensional as closed_form
from quviz.solvers.eigen import (
    box_error_estimate,
    count_nodes,
    dirichlet_bound_states,
    refine,
    region_weights,
    ring_states,
)
from quviz.solvers.grid import DirichletGrid1D, PeriodicGrid1D
from quviz.solvers.potentials import HarmonicPotential, PiecewiseConstantPotential
from quviz.solvers.propagate import (
    EDGE_THRESHOLD,
    EvolutionResult,
    Region,
    crank_nicolson,
    gaussian_packet,
    split_operator,
)
```

- [ ] **Step 5: Add the evolution constants.** Replace the line

```python
_STATIONARY_REFERENCES: Final = ("griffiths2018qm",)
```

with that same line followed by this block (one blank line between them, as written):

```python
_STATIONARY_REFERENCES: Final = ("griffiths2018qm",)

#: Time-evolution verdict thresholds (spec section 6).
CN_ENERGY_TOLERANCE: Final = 1e-10
SPLIT_ENERGY_TOLERANCE: Final = 1e-3
CONTINUITY_TOLERANCE: Final = 1e-10
FLUX_IDENTITY_TOLERANCE: Final = 1e-10
CN_RESOLUTION_LIMIT: Final = 0.5
SPLIT_RESOLUTION_LIMIT: Final = math.pi
TIME_STEP_LIMIT: Final = 0.15

#: Time-evolution experiment constants (spec section 6).
TUNNELLING_DEPTH_HARTREE: Final = 10.0
TUNNELLING_DURATION_AU: Final = 40.0
TUNNELLING_SUBSTEPS: Final = 34
WELL_WIDTH_BOHR: Final = 2.0
WELL_DX_BOHR: Final = 1.0 / 128.0
WELL_DURATION_AU: Final = 3.4
WELL_SUBSTEPS: Final = 30
PACKET_X0_BOHR: Final = -10.0
PACKET_SIGMA0_BOHR: Final = 2.0
PACKET_DURATION_AU: Final = 12.0
FREE_BOX_BOHR: Final = 40.0
FREE_DT_AU: Final = 0.005
RING_PACKET_DX_BOHR: Final = 0.2
RING_PACKET_DT_AU: Final = 0.05
COHERENT_OMEGA: Final = 1.0
COHERENT_BOX_BOHR: Final = 10.0
COHERENT_CN_DX_BOHR: Final = 0.01
COHERENT_SPLIT_POINTS: Final = 256
COHERENT_FRAME_INTERVAL_AU: Final = math.pi / 30.0
BARRIER_BOX_BOHR: Final = 90.0
BARRIER_DX_BOHR: Final = 0.05
BARRIER_X0_BOHR: Final = -25.0
BARRIER_SIGMA0_BOHR: Final = 5.0
BARRIER_TRAVEL_BOHR: Final = 55.0
BARRIER_MAX_DT_AU: Final = 0.02

_CN_REFERENCES: Final = ("griffiths2018qm", "crank1947")
_SPLIT_REFERENCES: Final = ("griffiths2018qm", "feit1982-spectral")
```

- [ ] **Step 6: Append the evolution section** at the end of the file, after the last line of `_build_ring`, separated from it by exactly two blank lines:

```python
# --- evolution --------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class _EvolutionSetup:
    experiment: Experiment
    values: Mapping[str, ParameterValue]
    scheme: Literal["crank-nicolson", "split-operator"]
    grid: DirichletGrid1D | PeriodicGrid1D
    potential: Potential
    walls: tuple[WallKind, WallKind]
    dt: float
    substeps: int
    packet: tuple[float, float, float] | None


@dataclass(frozen=True, slots=True)
class EvolutionWorkload:
    """What the route guard needs: the scheme, grid points and time steps."""

    scheme: Literal["crank-nicolson", "split-operator"]
    points: int
    steps: int


def _evolution_setup(experiment_id: str, values: Mapping[str, ParameterValue]) -> _EvolutionSetup:
    exp = experiment(experiment_id)
    if exp.kind != "evolution":
        raise ValueError(f"实验 {exp.id} 是定态实验，不能请求演化载荷")
    flat = PiecewiseConstantPotential((), (0.0,))
    computational: tuple[WallKind, WallKind] = ("computational", "computational")
    cn: Literal["crank-nicolson"] = "crank-nicolson"
    if exp.id == "well-superposition":
        half = WELL_WIDTH_BOHR / 2.0
        grid: DirichletGrid1D | PeriodicGrid1D = DirichletGrid1D.from_spacing(
            -half, half, WELL_DX_BOHR
        )
        dt = WELL_DURATION_AU / ((FRAMES - 1) * WELL_SUBSTEPS)
        return _EvolutionSetup(
            exp, values, cn, grid, flat, ("physical", "physical"), dt, WELL_SUBSTEPS, None
        )
    if exp.id == "free-packet":
        grid = DirichletGrid1D.from_spacing(-FREE_BOX_BOHR, FREE_BOX_BOHR, float(values["dx"]))
        substeps = round(PACKET_DURATION_AU / ((FRAMES - 1) * FREE_DT_AU))
        packet = (PACKET_X0_BOHR, PACKET_SIGMA0_BOHR, float(values["k"]))
        return _EvolutionSetup(
            exp, values, cn, grid, flat, computational, FREE_DT_AU, substeps, packet
        )
    if exp.id == "ring-packet":
        grid = PeriodicGrid1D.from_spacing(-FREE_BOX_BOHR, FREE_BOX_BOHR, RING_PACKET_DX_BOHR)
        substeps = round(PACKET_DURATION_AU / ((FRAMES - 1) * RING_PACKET_DT_AU))
        packet = (PACKET_X0_BOHR, PACKET_SIGMA0_BOHR, float(values["k"]))
        return _EvolutionSetup(
            exp, values, "split-operator", grid, flat, ("periodic", "periodic"),
            RING_PACKET_DT_AU, substeps, packet,
        )  # fmt: skip
    if exp.id == "coherent-state":
        substeps = round(float(values["substeps"]))
        dt = COHERENT_FRAME_INTERVAL_AU / substeps
        oscillator = HarmonicPotential(COHERENT_OMEGA)
        if values["scheme"] == "split-operator":
            grid = PeriodicGrid1D(-COHERENT_BOX_BOHR, COHERENT_BOX_BOHR, COHERENT_SPLIT_POINTS)
            return _EvolutionSetup(
                exp, values, "split-operator", grid, oscillator, ("periodic", "periodic"),
                dt, substeps, None,
            )  # fmt: skip
        grid = DirichletGrid1D.from_spacing(
            -COHERENT_BOX_BOHR, COHERENT_BOX_BOHR, COHERENT_CN_DX_BOHR
        )
        return _EvolutionSetup(exp, values, cn, grid, oscillator, computational, dt, substeps, None)
    if exp.id == "barrier":
        grid = DirichletGrid1D.from_spacing(-BARRIER_BOX_BOHR, BARRIER_BOX_BOHR, BARRIER_DX_BOHR)
        k0 = math.sqrt(2.0 * float(values["energy"]))
        interval = BARRIER_TRAVEL_BOHR / k0 / (FRAMES - 1)
        substeps = math.ceil(interval / BARRIER_MAX_DT_AU - 1e-9)
        half = float(values["width"]) / 2.0
        barrier = PiecewiseConstantPotential((-half, half), (0.0, float(values["height"]), 0.0))
        packet = (BARRIER_X0_BOHR, BARRIER_SIGMA0_BOHR, k0)
        return _EvolutionSetup(
            exp, values, cn, grid, barrier, computational, interval / substeps, substeps, packet
        )
    grid = DirichletGrid1D.from_spacing(
        -DOUBLE_WELL_BOX_BOHR, DOUBLE_WELL_BOX_BOHR, DOUBLE_WELL_DX_BOHR
    )
    well = _double_well(TUNNELLING_DEPTH_HARTREE, float(values["sep"]))
    dt = TUNNELLING_DURATION_AU / ((FRAMES - 1) * TUNNELLING_SUBSTEPS)
    return _EvolutionSetup(
        exp, values, cn, grid, well, computational, dt, TUNNELLING_SUBSTEPS, None
    )


def evolution_workload(
    experiment_id: str, values: Mapping[str, ParameterValue]
) -> EvolutionWorkload:
    """Grid points and time steps of one evolution request, without propagating."""

    setup = _evolution_setup(experiment_id, values)
    _check_jumps(setup.potential, setup.grid)
    return EvolutionWorkload(setup.scheme, setup.grid.points, (FRAMES - 1) * setup.substeps)


def _circular(
    x: FloatArray, density: FloatArray, x_min: float, period: float
) -> tuple[float, float]:
    angle = 2.0 * math.pi * (x - x_min) / period
    moment = complex(np.sum(density * np.exp(1j * angle)) / np.sum(density))
    mean = x_min + period * (math.atan2(moment.imag, moment.real) % (2.0 * math.pi)) / (
        2.0 * math.pi
    )
    length = max(abs(moment), 1e-300)
    spread = period / (2.0 * math.pi) * math.sqrt(max(-2.0 * math.log(length), 0.0))
    return mean, spread


def _series(
    series_id: str,
    label: str,
    unit: str | None,
    scale: Literal["linear", "log"],
    values: Sequence[float] | FloatArray,
    *,
    reference: Sequence[float] | FloatArray | None = None,
    kind: ReferenceKind = "无",
    threshold: float | None = None,
) -> Series:
    return Series(
        id=series_id,
        label=label,
        unit=unit,
        scale=scale,
        values=[float(v) for v in values],
        reference_values=None if reference is None else [float(v) for v in reference],
        reference_kind=kind if reference is not None else "无",
        threshold=threshold,
    )


def build_evolution(
    experiment_id: str, values: Mapping[str, ParameterValue]
) -> OneDEvolutionPayload:
    """The evolution payload (all 121 frames) of one validated parameter set."""

    setup = _evolution_setup(experiment_id, values)
    exp, grid = setup.experiment, setup.grid
    _check_jumps(setup.potential, grid)
    sampled = setup.potential.sample(grid)
    x = grid.coordinates
    duration = (FRAMES - 1) * setup.substeps * setup.dt
    regions: tuple[Region, ...] = ()
    cuts: dict[str, float] = {}
    expansion: tuple[FloatArray, FloatArray, FloatArray] | None = None
    two_level: tuple[float, float] | None = None
    if setup.packet is not None:
        x0, sigma0, k0 = setup.packet
        psi0 = gaussian_packet(grid, x0=x0, sigma0=sigma0, k0=k0)
    elif exp.id == "well-superposition":
        assert isinstance(grid, DirichletGrid1D)
        chosen = {"1": (0,), "1-2": (0, 1), "1-3": (0, 2)}[str(setup.values["states"])]
        stationary = dirichlet_bound_states(grid, sampled, 3)
        coefficients = np.zeros(3)
        coefficients[list(chosen)] = 1.0 / math.sqrt(len(chosen))
        psi0 = (coefficients @ stationary.states).astype(np.complex128)
        expansion = (coefficients, stationary.energies, stationary.states)
    elif exp.id == "coherent-state":
        omega = COHERENT_OMEGA
        shifted = np.exp(-omega * (x - float(setup.values["x0"])) ** 2 / 2.0)
        psi0 = (shifted / grid.norm(shifted)).astype(np.complex128)
    else:
        assert isinstance(grid, DirichletGrid1D)
        pair = dirichlet_bound_states(grid, sampled, 2)
        psi0 = ((pair.states[0] + pair.states[1]) / math.sqrt(2.0)).astype(np.complex128)
        right = region_weights(grid, 0.0, grid.x_max)
        overlap = float(np.sum(right * pair.states[0] * pair.states[1]) * grid.dx)
        two_level = (float(pair.energies[1] - pair.energies[0]), overlap)
        regions = (Region("left", grid.x_min, 0.0), Region("right", 0.0, grid.x_max))
        cuts = {"right": 0.0}
    if exp.id == "barrier":
        half = float(setup.values["width"]) / 2.0
        regions = (
            Region("left", grid.x_min, -half),
            Region("barrier", -half, half),
            Region("right", half, grid.x_max),
        )
        cuts = {"right": half}

    if setup.scheme == "crank-nicolson":
        result = crank_nicolson(
            grid, sampled, psi0, dt=setup.dt, substeps=setup.substeps,
            wall_kind=setup.walls[0], regions=regions, cuts=cuts,
            max_display_points=MAX_DISPLAY_POINTS,
        )  # fmt: skip
    else:
        assert isinstance(grid, PeriodicGrid1D)
        result = split_operator(
            grid, sampled, psi0, dt=setup.dt, substeps=setup.substeps, regions=regions,
            cuts=cuts, max_display_points=MAX_DISPLAY_POINTS,
        )  # fmt: skip
    return _evolution_payload(setup, result, sampled, duration, expansion, two_level)


def _evolution_payload(
    setup: _EvolutionSetup,
    result: EvolutionResult,
    sampled: FloatArray,
    duration: float,
    expansion: tuple[FloatArray, FloatArray, FloatArray] | None,
    two_level: tuple[float, float] | None,
) -> OneDEvolutionPayload:
    exp, values, grid = setup.experiment, setup.values, setup.grid
    split = setup.scheme == "split-operator"
    times = np.asarray([f * duration / (FRAMES - 1) for f in range(FRAMES)])
    display_x = np.asarray(result.display_x)
    density = np.abs(result.psi) ** 2
    periodic = isinstance(grid, PeriodicGrid1D)
    period = grid.x_max - grid.x_min
    if periodic:
        assert len(result.display_index) == grid.points, "circular statistics need every node"
        stats = [_circular(display_x, density[f], grid.x_min, period) for f in range(FRAMES)]
        mean_x = np.asarray([mean for mean, _ in stats])
        sigma_x = np.asarray([spread for _, spread in stats])
    else:
        mean_x, sigma_x = np.asarray(result.mean_x), np.asarray(result.sigma_x)

    mean_reference: FloatArray | None = None
    sigma_reference: FloatArray | None = None
    reference_density: FloatArray | None = None
    kind: ReferenceKind = "无"
    if setup.packet is not None and exp.id != "barrier":
        x0, sigma0, k0 = setup.packet
        centre = np.asarray(closed_form.free_gaussian_mean(x0, k0, times))
        sigma_reference = np.asarray(closed_form.free_gaussian_width(sigma0, times))
        if periodic:
            kind = "周期化解析解"
            mean_reference = grid.x_min + np.mod(centre - grid.x_min, period)
            reference_density = np.asarray(
                [
                    closed_form.periodized_gaussian_density(
                        display_x, float(t), period=period, x0=x0, sigma0=sigma0, k0=k0
                    )
                    for t in times
                ]
            )
        else:
            kind = "解析解"
            mean_reference = centre
            reference_density = np.asarray(
                [
                    closed_form.free_gaussian_density(
                        display_x, float(t), x0=x0, sigma0=sigma0, k0=k0
                    )
                    for t in times
                ]
            )
    elif exp.id == "coherent-state":
        kind = "解析解"
        x0 = float(values["x0"])
        omega = COHERENT_OMEGA
        mean_reference = np.asarray(closed_form.coherent_state_mean(x0, omega, times))
        sigma_reference = np.full(FRAMES, 1.0 / math.sqrt(2.0 * omega))
        reference_density = np.asarray(
            [
                math.sqrt(omega / math.pi) * np.exp(-omega * (display_x - centre) ** 2)
                for centre in mean_reference
            ]
        )
    elif expansion is not None:
        kind = "离散精确谱"
        coefficients, energies, states = expansion
        full_x = grid.coordinates
        means, spreads, densities = [], [], []
        for t in times:
            psi_t = (coefficients * np.exp(-1j * energies * t)) @ states
            rho = np.abs(psi_t) ** 2
            mean = float(np.sum(full_x * rho) * grid.dx)
            means.append(mean)
            spreads.append(math.sqrt(max(float(np.sum((full_x - mean) ** 2 * rho) * grid.dx), 0.0)))
            densities.append(np.abs(_with_boundaries(grid, psi_t)[result.display_index]) ** 2)
        mean_reference, sigma_reference = np.asarray(means), np.asarray(spreads)
        reference_density = np.asarray(densities)

    energy_limit = SPLIT_ENERGY_TOLERANCE if split else CN_ENERGY_TOLERANCE
    series = [
        _series("norm_error", "|N − 1|", None, "log", result.norm_error, threshold=NORM_TOLERANCE),
        _series(
            "energy_drift",
            "⟨H⟩ 相对起伏" if split else "⟨H⟩ 相对漂移",
            None,
            "log",
            result.energy_drift,
            threshold=energy_limit,
        ),
        _series(
            "continuity_residual",
            "相对连续性残差",
            None,
            "log",
            result.continuity_residual,
            threshold=None if split else CONTINUITY_TOLERANCE,
        ),
        _series("mean_x", "⟨x⟩", "bohr", "linear", mean_x, reference=mean_reference, kind=kind),
        _series("sigma_x", "σₓ", "bohr", "linear", sigma_x, reference=sigma_reference, kind=kind),
    ]
    if result.edge_probability is not None:
        series.append(
            _series(
                "edge_probability",
                "盒壁带概率",
                None,
                "log",
                result.edge_probability,
                threshold=EDGE_THRESHOLD,
            )
        )
    if exp.id == "barrier":
        series.extend(
            [
                _series("p_left", "左侧概率 P_L", None, "linear", result.regions["left"]),
                _series("p_barrier", "势垒内概率", None, "linear", result.regions["barrier"]),
                _series("p_right", "右侧概率 P_R", None, "linear", result.regions["right"]),
                _series("flux_right", "通过右缘的累积通量 Φ", None, "linear", result.flux["right"]),
            ]
        )
    two_level_curve: FloatArray | None = None
    if two_level is not None:
        delta_e, overlap = two_level
        two_level_curve = np.asarray(
            closed_form.two_level_right_probability(times, delta_e=delta_e, c=overlap)
        )
        series.extend(
            [
                _series("p_left", "左侧概率 P_L", None, "linear", result.regions["left"]),
                _series(
                    "p_right",
                    "右侧概率 P_R",
                    None,
                    "linear",
                    result.regions["right"],
                    reference=two_level_curve,
                    kind="两能级公式",
                ),
            ]
        )

    norm_max = float(np.max(result.norm_error))
    drift_max = float(np.max(result.energy_drift))
    residual_max = float(np.max(result.continuity_residual))
    metrics = [
        _metric(
            "norm_error_max",
            "|N − 1| 的最大值",
            None,
            norm_max,
            threshold=NORM_TOLERANCE,
            state="ok" if norm_max <= NORM_TOLERANCE else "error",
        ),
        _metric(
            "energy_drift_max",
            "⟨H⟩ 相对起伏的最大值" if split else "⟨H⟩ 相对漂移的最大值",
            None,
            drift_max,
            threshold=energy_limit,
            state="ok" if drift_max <= energy_limit else ("warn" if split else "error"),
        ),
        _metric(
            "continuity_residual_max",
            "相对连续性残差的最大值",
            None,
            residual_max,
            threshold=None if split else CONTINUITY_TOLERANCE,
            state="info" if split else ("ok" if residual_max <= CONTINUITY_TOLERANCE else "error"),
        ),
    ]
    edge_max: float | None = None
    if result.edge_probability is not None:
        edge_max = float(np.max(result.edge_probability))
        metrics.append(
            _metric(
                "edge_probability_max",
                "盒壁带概率的最大值",
                None,
                edge_max,
                threshold=EDGE_THRESHOLD,
                state="warn" if edge_max > EDGE_THRESHOLD else "ok",
            )
        )
    if mean_reference is not None:
        metrics.append(
            _metric(
                "mean_x_final",
                "t = T 时的 ⟨x⟩",
                "bohr",
                float(mean_x[-1]),
                reference=float(mean_reference[-1]),
                kind=kind,
            )
        )
    if reference_density is not None:
        spacing = float(display_x[1] - display_x[0])
        l2 = max(
            math.sqrt(float(np.sum((density[f] - reference_density[f]) ** 2)) * spacing)
            for f in range(FRAMES)
        )
        metrics.append(
            _metric("density_error_max", "与参照密度的最大 L2 偏差", "bohr^-1/2", l2, kind=kind)
        )
    if exp.id == "free-packet":
        assert setup.packet is not None
        k0 = setup.packet[2]
        dx = grid.dx
        metrics.append(
            _metric(
                "group_velocity",
                "半离散群速度 sin(k₀Δx)/Δx",
                "bohr/(hbar/hartree)",
                math.sin(k0 * dx) / dx,
                reference=k0,
                kind="解析解",
            )
        )
    if exp.id == "well-superposition" and expansion is not None:
        coefficients, energies, states = expansion
        members = [int(index) for index in np.nonzero(coefficients)[0]]
        # A single stationary state does not move: its reference amplitude is 0 and it has
        # no beat. Two states beat with the discrete dipole element |<a|x|b>| as amplitude.
        dipole = 0.0
        if len(members) == 2:
            a, b = members
            dipole = abs(float(np.sum(grid.coordinates * states[a] * states[b]) * grid.dx))
        metrics.append(
            _metric(
                "mean_x_amplitude",
                "⟨x⟩ 的振幅",
                "bohr",
                float((np.max(mean_x) - np.min(mean_x)) / 2.0),
                reference=dipole,
                kind="离散精确谱",
            )
        )
        if len(members) == 2:
            a, b = members
            continuum = closed_form.infinite_well_energy(b + 1, WELL_WIDTH_BOHR) - (
                closed_form.infinite_well_energy(a + 1, WELL_WIDTH_BOHR)
            )
            metrics.append(
                _metric(
                    "beat_period",
                    "拍频周期 2π/ΔE",
                    "hbar/hartree",
                    2.0 * math.pi / float(energies[b] - energies[a]),
                    reference=2.0 * math.pi / continuum,
                    kind="解析解",
                )
            )
    if exp.id == "coherent-state" and mean_reference is not None:
        metrics.append(
            _metric(
                "mean_x_max_deviation",
                "⟨x⟩ 与 x₀cos t 的最大偏差",
                "bohr",
                float(np.max(np.abs(mean_x - mean_reference))),
                kind="解析解",
            )
        )
        metrics.append(
            _metric(
                "energy_change_max",
                "⟨H⟩ 的最大绝对变化",
                "hartree",
                drift_max * max(abs(result.energy0), 1e-12),
            )
        )
    if exp.id == "barrier":
        assert setup.packet is not None
        _, sigma0, k0 = setup.packet
        height, width = float(values["height"]), float(values["width"])
        mean_t = closed_form.momentum_averaged_transmission(k0, 1.0 / (2.0 * sigma0), height, width)
        plane = closed_form.barrier_transmission(k0 * k0 / 2.0, height, width)
        p_right = np.asarray(result.regions["right"])
        flux = np.asarray(result.flux["right"])
        identity = float(np.max(np.abs(p_right - p_right[0] - flux)))
        metrics.extend(
            [
                _metric(
                    "p_right_final",
                    "t = T 时的右侧概率 P_R",
                    None,
                    float(p_right[-1]),
                    reference=mean_t,
                    kind="动量平均透射率",
                ),
                _metric(
                    "transmission_mean",
                    "动量平均透射率 T̄",
                    None,
                    mean_t,
                    reference=plane,
                    kind="解析解",
                ),
                _metric("transmission_plane_wave", "平面波透射率 𝒯(E₀)", None, plane),
                _metric(
                    "flux_identity",
                    "max|P_R(t) − P_R(0) − Φ(t)|",
                    None,
                    identity,
                    threshold=FLUX_IDENTITY_TOLERANCE,
                    state="ok" if identity <= FLUX_IDENTITY_TOLERANCE else "error",
                ),
            ]
        )
    if two_level is not None and two_level_curve is not None:
        delta_e, overlap = two_level
        exact = closed_form.double_well_levels(
            TUNNELLING_DEPTH_HARTREE, DOUBLE_WELL_WIDTH_BOHR, float(values["sep"]), 2
        )
        p_right = np.asarray(result.regions["right"])
        metrics.extend(
            [
                _metric(
                    "tunnelling_period",
                    "隧穿周期 2π/ΔE",
                    "hbar/hartree",
                    2.0 * math.pi / delta_e,
                    reference=2.0 * math.pi / float(exact[1] - exact[0]),
                    kind="超越方程的根",
                ),
                _metric(
                    "p_right_final",
                    "t = T 时的右侧概率 P_R",
                    None,
                    float(p_right[-1]),
                    reference=float(two_level_curve[-1]),
                    kind="两能级公式",
                ),
                _metric(
                    "p_right_max",
                    "右侧概率的最大值",
                    None,
                    float(np.max(p_right)),
                    reference=0.5 + abs(overlap),
                    kind="两能级公式",
                ),
            ]
        )

    v_min = float(np.min(sampled))
    if setup.packet is not None:
        _, sigma0, k0 = setup.packet
        k_max = abs(k0) + 3.0 / (2.0 * sigma0)
    else:
        k_max = math.sqrt(max(2.0 * (result.energy0 + 3.0 * result.energy_spread - v_min), 0.0))
    resolution = k_max * grid.dx
    resolution_limit = SPLIT_RESOLUTION_LIMIT if split else CN_RESOLUTION_LIMIT
    resolved = resolution < resolution_limit if split else resolution <= resolution_limit
    step_measure = 3.0 * result.energy_spread * setup.dt / 2.0
    found: dict[WarningId, str] = {}
    if not resolved:
        found["resolution"] = (
            f"分辨率不足：k_max·Δx = {resolution:.2f} ≥ π，动量超出网格能表示的范围。"
            if split
            else f"分辨率不足：k_max·Δx = {resolution:.2f} > 0.5，网格上的数值色散会拖慢波包。"
        )
    if result.first_edge_frame is not None:
        frame = result.first_edge_frame
        found["wall"] = (
            f"波包触及计算盒壁：盒壁带概率在第 {frame} 帧（t = {times[frame]:.2f} ħ/Eₕ）"
            "首次超过 1e-6，之后的画面含盒壁反射。"
        )
    if not split and step_measure > TIME_STEP_LIMIT:
        found["time_step"] = (
            f"时间步偏大：3ΔH·Δt/2 = {step_measure:.3f} > 0.15，"
            "Crank–Nicolson 的相位误差显著（守恒量仍然精确）。"
        )
    if split and drift_max > SPLIT_ENERGY_TOLERANCE:
        found["split_energy"] = (
            f"分裂算符的能量起伏：⟨H⟩ 的相对起伏 {drift_max:.2e} > 1e-3，"
            "这是 O(Δt²) 的格式误差，不是漂移。"
        )
    warnings = _warnings(found)
    trust = [
        _metric(
            "norm",
            "范数 max|N − 1|",
            None,
            norm_max,
            threshold=NORM_TOLERANCE,
            state="ok" if norm_max <= NORM_TOLERANCE else "error",
        ),
        _metric(
            "energy",
            "⟨H⟩ 相对起伏的最大值" if split else "⟨H⟩ 相对漂移的最大值",
            None,
            drift_max,
            threshold=energy_limit,
            state="ok" if drift_max <= energy_limit else ("warn" if split else "error"),
        ),
        _metric(
            "continuity",
            "相对连续性残差的最大值",
            None,
            residual_max,
            threshold=None if split else CONTINUITY_TOLERANCE,
            state="info" if split else ("ok" if residual_max <= CONTINUITY_TOLERANCE else "error"),
        ),
    ]
    if edge_max is not None:
        trust.append(
            _metric(
                "edge",
                "盒壁带概率的最大值",
                None,
                edge_max,
                threshold=EDGE_THRESHOLD,
                state="warn" if edge_max > EDGE_THRESHOLD else "ok",
            )
        )
    trust.append(
        _metric(
            "resolution",
            "k_max·Δx",
            None,
            resolution,
            threshold=resolution_limit,
            state="ok" if resolved else "warn",
        )
    )
    if not split:
        trust.append(
            _metric(
                "time_step",
                "3ΔH·Δt/2",
                None,
                step_measure,
                threshold=TIME_STEP_LIMIT,
                state="ok" if step_measure <= TIME_STEP_LIMIT else "warn",
            )
        )

    if setup.packet is not None:
        sign = "高斯波包：e^{ik₀x} 乘以以 x₀ 为中心的正实高斯"
    elif exp.id == "coherent-state":
        sign = "平移到 x₀ 的谐振子基态，处处为正实数"
    else:
        sign = f"初态由定态叠加而成，定态的符号约定：{_DIRICHLET_SIGN}"
    metadata = OneDEvolutionMetadata(
        experiment=exp.id,
        title=exp.title,
        parameters=_parameter_echo(exp, values),
        units=OneDUnits(),
        boundary="periodic" if periodic else "dirichlet",
        scheme=setup.scheme,
        x_min_bohr=grid.x_min,
        x_max_bohr=grid.x_max,
        points=grid.points,
        dx_bohr=grid.dx,
        display_stride=int(result.display_index[1] - result.display_index[0]),
        potential_sampling=setup.potential.sampling,
        jumps_on_nodes=not isinstance(setup.potential, PiecewiseConstantPotential)
        or setup.potential.jumps_on_nodes(grid),
        sign_convention=sign,
        walls=OneDWalls(left=setup.walls[0], right=setup.walls[1]),
        references=list(_SPLIT_REFERENCES if split else _CN_REFERENCES),
        warnings=warnings,
        deliberate_demo=_demo(exp, values),
        dt_au=setup.dt,
        substeps_per_frame=setup.substeps,
        steps=result.steps,
        duration_au=duration,
        e_ref_hartree=result.e_ref,
        energy0_hartree=result.energy0,
    )
    psi_real = [_rounded(np.real(frame)) for frame in result.psi]
    psi_imag = [_rounded(np.imag(frame)) for frame in result.psi]
    reference_frames = (
        None if reference_density is None else [_rounded(frame) for frame in reference_density]
    )
    # The fixed y range must hold every drawn value, so it is taken from the rounded arrays.
    drawn = np.asarray(psi_real) ** 2 + np.asarray(psi_imag) ** 2
    density_max = float(np.max(drawn))
    if reference_frames is not None:
        density_max = max(density_max, float(np.max(reference_frames)))
    return OneDEvolutionPayload(
        metadata=metadata,
        x_bohr=_rounded(display_x),
        potential_hartree=_rounded(setup.potential.evaluate(display_x)),
        potential_knots=_knots(setup.potential),
        times_au=_rounded(times),
        psi_real=psi_real,
        psi_imag=psi_imag,
        density_max=density_max,
        series=series,
        first_edge_frame=result.first_edge_frame,
        metrics=metrics,
        headline_metric_ids={view: list(ids) for view, ids in exp.headline_metric_ids.items()},
        trust=trust,
        warnings=warnings,
        reference_density=reference_frames,
    )
```

- [ ] **Step 7: Run it and see it pass**

Run: `uv run --locked --no-sync pytest tests/test_lab1d_evolution.py tests/test_lab1d_stationary.py -q`
Expected: `71 passed` (54 + 17) in about 15 s; the 27 evolution payloads are built once through the session cache.

- [ ] **Step 8: Gate and commit**

```bash
uv run --locked ruff check --fix src/quviz/lab1d/builders.py tests/test_lab1d_evolution.py
uv run --locked ruff format src/quviz/lab1d/builders.py tests/test_lab1d_evolution.py
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy
uv run --locked --group docs pytest --cov=quviz --cov-report=term-missing -q
git add src/quviz/lab1d/builders.py tests/test_lab1d_evolution.py
git commit -m "feat(lab1d): build 121-frame evolution payloads with per-frame diagnostics" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

Expected: clean, all green, coverage at least 85%.

---

### Task B5: The `/api/one-d/*` routes, the 422 table and the OpenAPI chain

**Complexity:** integration

**Files:**
- Create: `src/quviz/api/one_d.py`
- Modify: `src/quviz/api/app.py` (import and include the router)
- Modify: `tests/test_api.py` (the 422 mapping table gains a `module` column and two rows)
- Regenerate: `tests/fixtures/openapi.json`, `web/src/api/schema.gen.ts`, `docs/reference/http-schema.md`
- Modify: `docs/reference/api.md` (append three sections), `docs/reference/quality-gates.md` (“七类” → “九类”)
- Test: `tests/test_one_d_api.py` (create)

**Interfaces:**
- Consumes: Task B1 (`QUERY_PARAMETERS`, `Experiment`, `ParameterValue`, `experiment`, `parse_values`, `EXPERIMENTS`, `Parameter`), Task B3/B4 (`build_stationary`, `build_evolution`, `catalog_models`, `stationary_workload`, `evolution_workload`), `quviz.api.routes._SCIENTIFIC_REQUEST_ERRORS` (the existing tuple `ValueError, ScientificComputationError, FloatingPointError, OverflowError`).
- Produces (contract "HTTP"):
  - `router = APIRouter(prefix="/api/one-d", tags=["QuViz 1D"])` with `GET /catalog -> list[OneDExperiment]`, `GET /stationary -> OneDStationaryPayload`, `GET /evolution -> OneDEvolutionPayload`; query names `exp, width, dx, omega, box, depth, halfwidth, sep, basis, states, k, x0, scheme, substeps, height, energy`, all optional strings, `exp` first.
  - Limits `STATIONARY_WORK_LIMIT = 400_000`, `CRANK_NICOLSON_WORK_LIMIT = 25_000_000`, `SPLIT_POINT_LIMIT = 4_096`, `SPLIT_STEP_LIMIT = 20_000`; `enforce_workload(operation, cost, limit, unit)` raising `HTTPException(422, "<operation>的计算量为 <cost> <unit>，上限为 <limit> <unit>")` (Chinese, as the contract requires; the wording mirrors `routes._enforce_request_workload`).
  - Refusals (422, Chinese string `detail`, never 404): missing or empty `exp`; unknown `exp`; `exp` of the other kind (the detail names the right route); a duplicated or unknown query key; a missing, extra, off-lattice, out-of-range, non-numeric or non-finite parameter (from `parse_values`); an indivisible grid, an off-node jump or too few interior points (from the workload preflight); a workload over budget; any `ValueError`/`ScientificComputationError`/`FloatingPointError`/`OverflowError` from a builder (e.g. Part A's near-degenerate gap).
- Nothing on the web side changes by hand here: `schema.gen.ts` is regenerated, and its own test (`web/src/api/schema.gen.test.ts`) compares it with the fixture.

- [ ] **Step 1: Write the failing test** — create `tests/test_one_d_api.py`:

```python
"""``/api/one-d/*``: validation, 422 reasons, workload guards and the OpenAPI surface.

Every refusal is a 422 whose ``detail`` is a Chinese string -- never a 404,
which would abort the static export, and never FastAPI's list-shaped
validation detail, because every query parameter is an optional string that
the catalogue validates. The workload guard runs before any solve; the tests
prove it by replacing the builders with functions that fail if reached.
"""

from __future__ import annotations

import itertools
from typing import Any

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from quviz.api import one_d as one_d_module
from quviz.api.app import create_app
from quviz.lab1d.builders import catalog_models, evolution_workload, stationary_workload
from quviz.lab1d.catalog import EXPERIMENTS, QUERY_PARAMETERS, Parameter

client = TestClient(create_app(mount_frontend=False))


def forbidden_builder(*args: object, **kwargs: object) -> None:
    raise AssertionError("builder was called before the workload guard")


def test_the_catalogue_route_serves_every_experiment_in_order() -> None:
    response = client.get("/api/one-d/catalog")
    assert response.status_code == 200
    assert response.json() == [model.model_dump(mode="json") for model in catalog_models()]
    assert [entry["id"] for entry in response.json()] == [entry.id for entry in EXPERIMENTS]


@pytest.mark.parametrize(
    ("target", "detail"),
    [
        ("/api/one-d/stationary", "缺少实验参数 exp"),
        ("/api/one-d/stationary?exp=", "缺少实验参数 exp"),
        ("/api/one-d/stationary?exp=nope", "未知的一维实验 'nope'"),
        (
            "/api/one-d/stationary?exp=barrier&height=1&energy=0.5&width=1",
            "实验 barrier 是演化实验，请改用 /api/one-d/evolution",  # noqa: RUF001
        ),
        (
            "/api/one-d/evolution?exp=ring&basis=real",
            "实验 ring 是定态实验，请改用 /api/one-d/stationary",  # noqa: RUF001
        ),
        ("/api/one-d/stationary?exp=infinite-well&width=2", "实验 infinite-well 缺少参数 dx"),
        ("/api/one-d/stationary?exp=infinite-well&width=2&dx=0.25&k=2", "不接受参数 k"),
        ("/api/one-d/stationary?exp=infinite-well&width=2&dx=0.25&foo=1", "未知参数 foo"),
        ("/api/one-d/stationary?exp=infinite-well&width=2&width=2&dx=0.25", "参数 width 重复出现"),
        (
            "/api/one-d/stationary?exp=infinite-well&width=2.25&dx=0.25",
            "width = 2.25 不在实时格点上",
        ),
        ("/api/one-d/stationary?exp=infinite-well&width=21&dx=0.25", "width = 21 不在实时格点上"),
        ("/api/one-d/stationary?exp=infinite-well&width=2&dx=0.3", "dx = 0.3 不是可选值之一"),
        ("/api/one-d/stationary?exp=infinite-well&width=nan&dx=0.25", "不是有限数"),
        ("/api/one-d/stationary?exp=infinite-well&width=abc&dx=0.25", "不是数"),
        (
            "/api/one-d/evolution?exp=coherent-state&x0=3&scheme=euler&substeps=1",
            "scheme = euler 不是可选值之一",
        ),
    ],
)
def test_every_refusal_is_a_422_with_a_chinese_string_detail(target: str, detail: str) -> None:
    response = client.get(target)
    assert response.status_code == 422
    assert isinstance(response.json()["detail"], str)
    assert detail in response.json()["detail"]


def test_a_near_degenerate_pair_on_the_live_lattice_is_a_422_not_a_500() -> None:
    response = client.get("/api/one-d/stationary?exp=double-well&depth=30&sep=3")
    assert response.status_code == 422
    assert isinstance(response.json()["detail"], str) and response.json()["detail"]


def test_the_named_workload_limit_accepts_the_limit_and_refuses_one_more() -> None:
    one_d_module.enforce_workload("边界", 400_000, one_d_module.STATIONARY_WORK_LIMIT, "个内点")
    with pytest.raises(HTTPException) as captured:
        one_d_module.enforce_workload("边界", 400_001, one_d_module.STATIONARY_WORK_LIMIT, "个内点")
    assert captured.value.status_code == 422
    assert captured.value.detail == "边界的计算量为 400001 个内点，上限为 400000 个内点"  # noqa: RUF001


@pytest.mark.parametrize(
    ("target", "limit_name", "limit", "builder_name", "detail"),
    [
        (
            "/api/one-d/stationary?exp=infinite-well&width=2&dx=0.25",
            "STATIONARY_WORK_LIMIT",
            59,
            "build_stationary",
            "一维定态请求的计算量为 60 个内点，上限为 59 个内点",  # noqa: RUF001
        ),
        (
            "/api/one-d/evolution?exp=free-packet&k=2&dx=0.1",
            "CRANK_NICOLSON_WORK_LIMIT",
            799 * 2400 - 1,
            "build_evolution",
            "一维 Crank–Nicolson 演化请求的计算量为 1917600 点·步",  # noqa: RUF001
        ),
        (
            "/api/one-d/evolution?exp=ring-packet&k=2",
            "SPLIT_POINT_LIMIT",
            399,
            "build_evolution",
            "一维分裂算符演化请求的网格的计算量为 400 个格点",
        ),
        (
            "/api/one-d/evolution?exp=ring-packet&k=2",
            "SPLIT_STEP_LIMIT",
            239,
            "build_evolution",
            "一维分裂算符演化请求的时间步的计算量为 240 步",
        ),
    ],
)
def test_the_workload_guard_refuses_before_any_builder_runs(
    monkeypatch: pytest.MonkeyPatch,
    target: str,
    limit_name: str,
    limit: int,
    builder_name: str,
    detail: str,
) -> None:
    monkeypatch.setattr(one_d_module, limit_name, limit)
    monkeypatch.setattr(one_d_module, builder_name, forbidden_builder)
    response = client.get(target)
    assert response.status_code == 422
    assert detail in response.json()["detail"]


def _probes(parameter: Parameter) -> list[float | str]:
    """min, max and three interior lattice points, or every choice."""

    if parameter.live_choices is not None:
        return list(parameter.live_choices)
    assert parameter.live_min is not None and parameter.live_max is not None
    assert parameter.live_step is not None
    last = round((parameter.live_max - parameter.live_min) / parameter.live_step)
    indices = sorted({0, last // 4, last // 2, (3 * last) // 4, last})
    return [round(parameter.live_min + i * parameter.live_step, 12) for i in indices]


@pytest.mark.parametrize("entry", EXPERIMENTS, ids=lambda entry: entry.id)
def test_every_live_lattice_probe_is_on_node_and_inside_the_budget(entry: Any) -> None:
    for combination in itertools.product(*(_probes(parameter) for parameter in entry.parameters)):
        values = dict(
            zip([parameter.id for parameter in entry.parameters], combination, strict=True)
        )
        if entry.kind == "stationary":
            assert stationary_workload(entry.id, values) <= one_d_module.STATIONARY_WORK_LIMIT, (
                values
            )
            continue
        work = evolution_workload(entry.id, values)
        if work.scheme == "crank-nicolson":
            assert work.points * work.steps <= one_d_module.CRANK_NICOLSON_WORK_LIMIT, values
        else:
            assert work.points <= one_d_module.SPLIT_POINT_LIMIT, values
            assert work.steps <= one_d_module.SPLIT_STEP_LIMIT, values


def test_the_finite_well_box_ceiling_is_the_largest_box_the_budget_admits() -> None:
    widest = {"depth": 10.0, "halfwidth": 1.0, "box": 47.0, "dx": 0.005}
    assert stationary_workload("finite-well", widest) == 394_791
    assert stationary_workload("finite-well", {**widest, "box": 48.0}) > (
        one_d_module.STATIONARY_WORK_LIMIT
    )


def test_the_openapi_surface_lists_exp_first_and_every_parameter_as_an_optional_string() -> None:
    schema = client.get("/openapi.json").json()
    for route, model in (
        ("/api/one-d/stationary", "OneDStationaryPayload"),
        ("/api/one-d/evolution", "OneDEvolutionPayload"),
    ):
        operation = schema["paths"][route]["get"]
        names = [parameter["name"] for parameter in operation["parameters"]]
        assert names == ["exp", *QUERY_PARAMETERS]
        assert all(parameter["required"] is False for parameter in operation["parameters"])
        assert all(
            parameter["schema"]["anyOf"] == [{"type": "string"}, {"type": "null"}]
            for parameter in operation["parameters"]
        )
        success = operation["responses"]["200"]["content"]["application/json"]["schema"]
        assert success == {"$ref": f"#/components/schemas/{model}"}
    catalogue = schema["paths"]["/api/one-d/catalog"]["get"]
    assert "parameters" not in catalogue
    assert catalogue["responses"]["200"]["content"]["application/json"]["schema"]["items"] == {
        "$ref": "#/components/schemas/OneDExperiment"
    }
```

- [ ] **Step 2: Run it and see it fail**

Run: `uv run --locked --no-sync pytest tests/test_one_d_api.py -q`
Expected: a collection error, `ImportError: cannot import name 'one_d' from 'quviz.api'`.

- [ ] **Step 3: Implement the router.** Create `src/quviz/api/one_d.py`:

```python
# ruff: noqa: RUF001 -- the Chinese refusal text below uses full-width punctuation on purpose.
"""HTTP routes of the one-dimensional lab: ``/api/one-d/{catalog,stationary,evolution}``.

Two path segments of lowercase letters and hyphens, because the static site's
manifest keys must match ``/api/[a-z-]+/[a-z-]+`` (spec D2). Every parameter
is an optional string in OpenAPI; the catalogue decides which ones an
experiment needs, so every refusal -- unknown ``exp``, wrong kind, a missing,
extra, duplicated, off-lattice or out-of-range parameter, an off-node jump, a
near-degenerate gap, a workload over budget -- is a 422 with a Chinese
``detail`` string, never a 404 (a 404 would abort the static export). The
workload guard runs before any solve, and the builders are called through the
module-level names ``build_stationary`` and ``build_evolution`` so the 422
mapping test can replace them.
"""

from __future__ import annotations

from typing import Annotated, Final, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from quviz.api.routes import _SCIENTIFIC_REQUEST_ERRORS
from quviz.lab1d.builders import (
    build_evolution,
    build_stationary,
    catalog_models,
    evolution_workload,
    stationary_workload,
)
from quviz.lab1d.catalog import (
    QUERY_PARAMETERS,
    Experiment,
    ParameterValue,
    experiment,
    parse_values,
)
from quviz.lab1d.models import OneDEvolutionPayload, OneDExperiment, OneDStationaryPayload

router = APIRouter(prefix="/api/one-d", tags=["QuViz 1D"])

#: Interior points summed over every tridiagonal solve of one stationary request.
STATIONARY_WORK_LIMIT: Final = 400_000
#: Grid points times time steps of one Crank-Nicolson request.
CRANK_NICOLSON_WORK_LIMIT: Final = 25_000_000
#: FFT grid points and time steps of one split-operator request.
SPLIT_POINT_LIMIT: Final = 4_096
SPLIT_STEP_LIMIT: Final = 20_000

OneDQuery = dict[str, str | None]


def _one_d_query(
    exp: Annotated[
        str | None, Query(description="实验 id（见 /api/one-d/catalog），查询串的第一个参数")
    ] = None,
    width: Annotated[str | None, Query(description="无限深势阱的阱宽或势垒宽度（bohr）")] = None,
    dx: Annotated[str | None, Query(description="网格间距 Δx（bohr），取目录中的可选值")] = None,
    omega: Annotated[str | None, Query(description="谐振子角频率 ω（hartree）")] = None,
    box: Annotated[str | None, Query(description="计算盒半宽 X（bohr）")] = None,
    depth: Annotated[str | None, Query(description="阱深 V₀（hartree）")] = None,
    halfwidth: Annotated[str | None, Query(description="有限深势阱半宽 a（bohr）")] = None,
    sep: Annotated[str | None, Query(description="双势阱间隔 b（bohr）")] = None,
    basis: Annotated[str | None, Query(description="环的基：complex 或 real")] = None,
    states: Annotated[str | None, Query(description="阱中叠加的能级：1、1-2 或 1-3")] = None,
    k: Annotated[str | None, Query(description="载波波数 k₀（bohr⁻¹）")] = None,
    x0: Annotated[str | None, Query(description="相干态初始位移 x₀（bohr）")] = None,
    scheme: Annotated[
        str | None, Query(description="时间推进格式：crank-nicolson 或 split-operator")
    ] = None,
    substeps: Annotated[str | None, Query(description="每帧时间步数")] = None,
    height: Annotated[str | None, Query(description="势垒高度 V₀（hartree）")] = None,
    energy: Annotated[str | None, Query(description="载波能量 ε₀ = k₀²/2（hartree）")] = None,
) -> OneDQuery:
    """Every query name of the three routes, ``exp`` first, all optional strings."""

    return {
        "exp": exp,
        "width": width,
        "dx": dx,
        "omega": omega,
        "box": box,
        "depth": depth,
        "halfwidth": halfwidth,
        "sep": sep,
        "basis": basis,
        "states": states,
        "k": k,
        "x0": x0,
        "scheme": scheme,
        "substeps": substeps,
        "height": height,
        "energy": energy,
    }


def _refuse(detail: str) -> HTTPException:
    return HTTPException(status_code=422, detail=detail)


def enforce_workload(operation: str, cost: int, limit: int, unit: str) -> None:
    """Refuse a request whose work exceeds ``limit`` before any solve starts."""

    if cost > limit:
        raise _refuse(f"{operation}的计算量为 {cost} {unit}，上限为 {limit} {unit}")


def _parse(
    request: Request, query: OneDQuery, kind: Literal["stationary", "evolution"]
) -> tuple[Experiment, dict[str, ParameterValue]]:
    for key in request.query_params:
        if len(request.query_params.getlist(key)) > 1:
            raise _refuse(f"参数 {key} 重复出现")
        if key != "exp" and key not in QUERY_PARAMETERS:
            raise _refuse(f"未知参数 {key}")
    experiment_id = query["exp"]
    if experiment_id is None or experiment_id == "":
        raise _refuse("缺少实验参数 exp")
    try:
        chosen = experiment(experiment_id)
    except ValueError as exc:
        raise _refuse(str(exc)) from exc
    if chosen.kind != kind:
        other = "/api/one-d/evolution" if chosen.kind == "evolution" else "/api/one-d/stationary"
        raise _refuse(
            f"实验 {chosen.id} 是{'演化' if chosen.kind == 'evolution' else '定态'}实验，请改用 {other}"
        )
    raw = {name: text for name, text in query.items() if name != "exp"}
    try:
        return chosen, parse_values(chosen, raw)
    except ValueError as exc:
        raise _refuse(str(exc)) from exc


@router.get("/catalog")
def one_d_catalog() -> list[OneDExperiment]:
    """The eleven experiments: parameters, live lattices, static values, views, demos."""

    return catalog_models()


@router.get("/stationary")
def one_d_stationary(
    request: Request, query: Annotated[OneDQuery, Depends(_one_d_query)]
) -> OneDStationaryPayload:
    """Levels, the dx/dx/2/dx/4 ladder, the box estimate and every verdict of one setting."""

    chosen, values = _parse(request, query, "stationary")
    try:
        cost = stationary_workload(chosen.id, values)
    except _SCIENTIFIC_REQUEST_ERRORS as exc:
        raise _refuse(str(exc)) from exc
    enforce_workload("一维定态请求", cost, STATIONARY_WORK_LIMIT, "个内点")
    try:
        return build_stationary(chosen.id, values)
    except _SCIENTIFIC_REQUEST_ERRORS as exc:
        raise _refuse(str(exc)) from exc


@router.get("/evolution")
def one_d_evolution(
    request: Request, query: Annotated[OneDQuery, Depends(_one_d_query)]
) -> OneDEvolutionPayload:
    """All 121 frames of one setting, with per-frame diagnostics and verdicts."""

    chosen, values = _parse(request, query, "evolution")
    try:
        work = evolution_workload(chosen.id, values)
    except _SCIENTIFIC_REQUEST_ERRORS as exc:
        raise _refuse(str(exc)) from exc
    if work.scheme == "crank-nicolson":
        enforce_workload(
            "一维 Crank–Nicolson 演化请求",
            work.points * work.steps,
            CRANK_NICOLSON_WORK_LIMIT,
            "点·步",
        )
    else:
        enforce_workload("一维分裂算符演化请求的网格", work.points, SPLIT_POINT_LIMIT, "个格点")
        enforce_workload("一维分裂算符演化请求的时间步", work.steps, SPLIT_STEP_LIMIT, "步")
    try:
        return build_evolution(chosen.id, values)
    except _SCIENTIFIC_REQUEST_ERRORS as exc:
        raise _refuse(str(exc)) from exc
```

- [ ] **Step 4: Include it in the app.** In `src/quviz/api/app.py` replace

```python
from quviz.api.routes import router
```

with

```python
from quviz.api.one_d import router as one_d_router
from quviz.api.routes import router
```

and replace

```python
    app.include_router(router)
```

with

```python
    app.include_router(router)
    app.include_router(one_d_router)
```

- [ ] **Step 5: Add the module column to the 422 mapping table.** In `tests/test_api.py` replace the import line `from math import tau` with

```python
import importlib
from math import tau
```

and replace the whole block that starts at `@pytest.mark.parametrize(` directly above `def test_scientific_floating_point_failures_are_explained_as_422(` and ends at that test's last line `    assert response.json()["detail"] == "numeric sentinel"` with:

```python
@pytest.mark.parametrize(
    ("module", "path", "params", "builder_name"),
    [
        (
            "quviz.api.routes",
            "/api/orbitals/point-cloud",
            {"n": 1, "l": 0, "m": 0, "samples": 1_000},
            "_point_cloud_bytes",
        ),
        (
            "quviz.api.routes",
            "/api/orbitals/isosurface",
            {"n": 1, "l": 0, "m": 0, "resolution": 49},
            "_cached_isosurface",
        ),
        (
            "quviz.api.routes",
            "/api/orbitals/current-field",
            {"n": 1, "l": 0, "m": 0, "seed_count": 1},
            "_cached_current_field",
        ),
        (
            "quviz.api.routes",
            "/api/orbitals/slice",
            {"n": 1, "l": 0, "m": 0, "resolution": 65},
            "build_slice",
        ),
        (
            "quviz.api.routes",
            "/api/superposition/isosurface",
            {"terms": "1,0,0,1", "resolution": 49},
            "_cached_superposition_isosurface",
        ),
        (
            "quviz.api.routes",
            "/api/superposition/current-field",
            {"terms": "1,0,0,1", "seed_count": 1},
            "_cached_superposition_current",
        ),
        (
            "quviz.api.routes",
            "/api/superposition/slice",
            {"terms": "1,0,0,1", "resolution": 65},
            "build_superposition_slice",
        ),
        (
            "quviz.api.one_d",
            "/api/one-d/stationary",
            {"exp": "infinite-well", "width": "2", "dx": "0.25"},
            "build_stationary",
        ),
        (
            "quviz.api.one_d",
            "/api/one-d/evolution",
            {"exp": "ring-packet", "k": "2"},
            "build_evolution",
        ),
    ],
)
def test_scientific_floating_point_failures_are_explained_as_422(
    monkeypatch: pytest.MonkeyPatch,
    module: str,
    path: str,
    params: dict[str, object],
    builder_name: str,
) -> None:
    def failed_builder(*args: object, **kwargs: object) -> None:
        raise FloatingPointError("numeric sentinel")

    monkeypatch.setattr(importlib.import_module(module), builder_name, failed_builder)
    response = client.get(path, params=params)

    assert response.status_code == 422
    assert response.json()["detail"] == "numeric sentinel"
```

The seven existing rows are unchanged apart from their new first column `"quviz.api.routes"`; `routes_module` stays imported because other tests use it.

- [ ] **Step 6: Run the route tests**

Run: `uv run --locked --no-sync pytest tests/test_one_d_api.py -q` — Expected: `35 passed`.
Run: `uv run --locked --no-sync pytest tests/test_api.py -q -k explained_as_422` — Expected: `9 passed, 98 deselected`.

- [ ] **Step 7: Regenerate the OpenAPI chain** (contracts, "Shared commands"):

```bash
uv run --locked python scripts/write_openapi.py
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run codegen
uv run --locked --group docs python scripts/render_openapi_reference.py
```

Expected: `tests\fixtures\openapi.json (124677 bytes)` (about that size), `generate-api-types: …\web\src\api\schema.gen.ts (64226 characters)`, `docs\reference\http-schema.md (7731 bytes)`. `http-schema.md` gains the three sections `## \`GET /api/one-d/catalog\``, `## \`GET /api/one-d/evolution\``, `## \`GET /api/one-d/stationary\``. Then:

Run: `uv run --locked --no-sync pytest tests/test_openapi_contract.py tests/test_openapi_reference.py -q` — Expected: `8 passed`.
Run: `export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && (cd web && npm exec --no -- vitest run src/api/schema.gen.test.ts src/api/capability.test.ts)` — Expected: `2 passed` test files, `98 passed` tests.

- [ ] **Step 8: Document the routes.** Append to the end of `docs/reference/api.md` (one blank line after the current last paragraph):

```markdown
## `GET /api/one-d/catalog`

无参数。返回一维实验室的 11 个实验（`OneDExperiment` 列表，目录顺序即 `infinite-well`、`harmonic-oscillator`、`finite-well`、`double-well`、`ring`、`well-superposition`、`free-packet`、`ring-packet`、`coherent-state`、`barrier`、`double-well-tunnelling`）。每个实验给出：

- `parameters`：按目录顺序排列，这一顺序同时是查询串顺序与深链接顺序。数值参数给出实时格点 `live_min + i·live_step`（`live_choices` 为 `null`），网格间距 `dx`、`substeps` 与字符串参数只给 `live_choices`；`static_values` 是静态教材站预计算的取值，全部实验的笛卡儿积共 49 个请求；
- `views`、`default_view`、`overlays`，以及按视图给出的至多 3 个题注指标 `headline_metric_ids`；
- `level_count`（定态实验导出的能级数；有限深势阱随参数变化，为 `null`）与 `frame_count`（演化实验恒为 121）；
- `deliberate_demos`：故意演示的静态组合、它们触发的警告 id 与中文说明。

实时格点保证每个跳变与盒边都落在网格节点上，并且每个格点组合都在下述工作量上限之内。

## `GET /api/one-d/stationary`

参数全部是可选字符串，第一个必须是 `exp`，其余为该实验在目录中声明的全部参数（按目录顺序），例如 `?exp=harmonic-oscillator&omega=1&box=3&dx=0.4`。服务端按目录校验：声明的参数必须齐全且落在实时格点上，未声明的参数（包括未知参数与重复参数）必须缺席；演化实验请求本端点、未知实验、格点外取值都返回 422，`detail` 为中文原因字符串，从不返回 404。

工作量在任何求解之前检查：本请求全部三对角本征求解（基网格、$\Delta x$、$\Delta x/2$、$\Delta x/4$ 阶梯，计算盒壁实验另有盒长加倍后的 $\Delta x$、$\Delta x/2$ 两级，有限深势阱另有单侧逐点取样阶梯）的内点数之和不得超过 400,000；静态组合中最大的是有限深势阱盒 32，为 268,791。相邻能级间隙小于 $10^{-8}$ Ha 时无法按能量顺序命名，返回 422。

返回 `OneDStationaryPayload`：显示网格 `x_bohr`（Dirichlet 含两端边界节点，周期网格为半开区间，显示步长 $s=\lceil M/1023\rceil$），显示点处的精确势与台阶 `potential_knots`，`levels`（能级、波函数、节点数、转折点、束缚态/盒态分类、盒旗标与逐能级指标），`convergence`（Richardson 阶梯与观测阶；环为 `null`），`box`（$E_R(X)-E_R(2X)$；物理墙与周期网格为 `null`），`trust` 与 `warnings`。

## `GET /api/one-d/evolution`

参数规则与定态端点相同，例如 `?exp=barrier&height=1&energy=0.5&width=1`；定态实验请求本端点返回 422。工作量在推进之前检查：Crank–Nicolson 为网格点数 × 时间步数 ≤ 25,000,000，分裂算符为网格点数 ≤ 4096 且时间步数 ≤ 20,000。

返回 `OneDEvolutionPayload`：一次带全部 121 帧（`times_au[f] = f·T/120`）的 $\psi$ 实部与虚部，逐帧诊断序列 `series`（每帧取帧间隔内所有时间步的最大值），`first_edge_frame`，运行级指标 `metrics`、`trust` 与 `warnings`；有闭式参照的实验另带 `reference_density`。Crank–Nicolson 推进 $H-E_{\mathrm{ref}}$（$E_{\mathrm{ref}}$ 为初态 $\langle H\rangle$，写在 `metadata.e_ref_hartree`），相位只在输出帧上补回。载荷逐字节确定：同一请求两次构建完全相同，不含计算耗时。
```

In `docs/reference/quality-gates.md`, section `## API 数值失败与缓存`, replace

```markdown
在全部七类科学资产 builder 路径上转成保留原因的 422
```

with

```markdown
在全部九类科学资产 builder 路径（七条三维场景路由，加上 `/api/one-d/stationary` 与 `/api/one-d/evolution`）上转成保留原因的 422
```

and, in the same bullet, replace its ending

```markdown
的负控制仍为 500 — `tests/test_api.py`；
- ✅ float64 极值
```

with

```markdown
的负控制仍为 500 — `tests/test_api.py`（映射表按模块列出 `quviz.api.routes` 的七个 builder 与 `quviz.api.one_d` 的 `build_stationary`、`build_evolution`）；
- ✅ float64 极值
```

- [ ] **Step 9: Gate and commit**

```bash
uv run --locked ruff check --fix src/quviz/api tests/test_one_d_api.py tests/test_api.py
uv run --locked ruff format src/quviz/api tests/test_one_d_api.py tests/test_api.py
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy
uv run --locked --group docs pytest --cov=quviz --cov-report=term-missing -q
uv run --locked --group docs mkdocs build --strict
uv run --locked --group docs python scripts/render_openapi_reference.py --check
uv run --locked --group docs python scripts/render_reference_index.py --check
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run test && npm --prefix web run typecheck
git add src/quviz/api/one_d.py src/quviz/api/app.py tests/test_one_d_api.py tests/test_api.py tests/fixtures/openapi.json web/src/api/schema.gen.ts docs/reference/http-schema.md docs/reference/api.md docs/reference/quality-gates.md
git commit -m "feat(api): serve the one-dimensional lab under /api/one-d with a pre-solve workload guard" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

Expected: every command exits 0; `http-schema.md is current`; `npm run test` ends with `assert-coverage-scope: all 63 meet the per-file thresholds`.

---

### Task B6: The 49 static combinations and the normative deliberate-demo table

**Complexity:** judgment

**Files:**
- Modify: `src/quviz/lab1d/catalog.py` (fill the five `_…_DEMOS` tuples)
- Modify: `docs/reference/quality-gates.md` (one ✅ line)
- Test: `tests/test_one_d_static_combinations.py` (create)

**Interfaces:**
- Consumes: Tasks B1–B5 (`static_combinations`, `combination_key`, `deliberate_demo_for`, `spell`, the router and its limits, the two workload functions, the `one_d_payload` fixture).
- Produces: `DeliberateDemo` rows for 15 of the 49 combinations (the table below, normative for Part E's captions). Every combination not listed fires no warning and carries `metadata.deliberate_demo = null`.

The table was recomputed from real builds of all 49 combinations (spec §6 "故意演示"); it matches the spec's expected list exactly, and the order warnings the spec review found at Δx = 0.25 (n = 7, 8) and at harmonic (10, 0.4) (n = 10, 11) do not fire because those levels already carry a resolution warning (spec §4.1).

| experiment | combination (catalogue order) | fired warnings |
|---|---|---|
| infinite-well | width 2, dx 0.25 / 0.125 / 0.0625 | `resolution` (levels n = 2–7 / 4–8 / 7–8) |
| harmonic-oscillator | omega 1, box 3, dx 0.4 | `resolution`, `box` |
| harmonic-oscillator | omega 1, box 3, dx 0.1 | `resolution` (n = 11), `box` |
| harmonic-oscillator | omega 1, box 3, dx 0.02 | `box` |
| harmonic-oscillator | omega 1, box 10, dx 0.4 | `resolution` (n ≥ 1) |
| finite-well | depth 0.5 / 20, halfwidth 1, box 8, dx 0.005 | `box` (the only / the top bound level) |
| free-packet | k 2, dx 0.2 | `resolution` (k_max·Δx = 0.55) |
| free-packet | k 4, dx 0.2 | `resolution` (0.95), `wall` (frame 95) |
| free-packet | k 4, dx 0.1 / 0.05 | `wall` (frames 85 / 82) |
| coherent-state | x0 3, crank-nicolson, substeps 1 | `time_step` (3ΔH·Δt/2 = 0.333) |
| coherent-state | x0 3, split-operator, substeps 1 | `split_energy` (relative 2.47e-3) |

- [ ] **Step 1: Write the failing test** — create `tests/test_one_d_static_combinations.py`:

```python
"""All 49 static combinations: 200 through the route, budget headroom, and declared demos.

Spec D12: every static combination the Pages site precomputes must answer 200
(the exporter would silently publish a 422), must stay at least 20 % under its
workload budget, and must fire exactly the warnings its deliberate demo
declares -- no textbook figure may carry an unexplained warning. The payloads
come from the session-scoped ``one_d_payload`` fixture: the route is exercised
for real (parsing, guard, response model, serialisation) while each payload is
built once per session.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

import pytest
from fastapi.testclient import TestClient

from quviz.api import one_d as one_d_module
from quviz.api.app import create_app
from quviz.lab1d.builders import evolution_workload, stationary_workload
from quviz.lab1d.catalog import (
    EXPERIMENTS,
    combination_key,
    deliberate_demo_for,
    experiment,
    spell,
    static_combinations,
)

Payload = Callable[[str, Mapping[str, float | str]], Any]
HEADROOM = 0.8

STATIC = [(entry.id, values) for entry in EXPERIMENTS for values in static_combinations(entry)]

#: The normative table (plan Task B6): combination -> fired warning ids. Everything
#: not listed fires nothing. Recomputed from real builds of all 49 combinations.
EXPECTED_WARNINGS: dict[tuple[str, tuple[tuple[str, float | str], ...]], tuple[str, ...]] = {
    ("infinite-well", (("width", 2.0), ("dx", 0.25))): ("resolution",),
    ("infinite-well", (("width", 2.0), ("dx", 0.125))): ("resolution",),
    ("infinite-well", (("width", 2.0), ("dx", 0.0625))): ("resolution",),
    ("harmonic-oscillator", (("omega", 1.0), ("box", 3.0), ("dx", 0.4))): ("resolution", "box"),
    ("harmonic-oscillator", (("omega", 1.0), ("box", 3.0), ("dx", 0.1))): ("resolution", "box"),
    ("harmonic-oscillator", (("omega", 1.0), ("box", 3.0), ("dx", 0.02))): ("box",),
    ("harmonic-oscillator", (("omega", 1.0), ("box", 10.0), ("dx", 0.4))): ("resolution",),
    ("finite-well", (("depth", 0.5), ("halfwidth", 1.0), ("box", 8.0), ("dx", 0.005))): ("box",),
    ("finite-well", (("depth", 20.0), ("halfwidth", 1.0), ("box", 8.0), ("dx", 0.005))): ("box",),
    ("free-packet", (("k", 2.0), ("dx", 0.2))): ("resolution",),
    ("free-packet", (("k", 4.0), ("dx", 0.2))): ("resolution", "wall"),
    ("free-packet", (("k", 4.0), ("dx", 0.1))): ("wall",),
    ("free-packet", (("k", 4.0), ("dx", 0.05))): ("wall",),
    ("coherent-state", (("x0", 3.0), ("scheme", "crank-nicolson"), ("substeps", 1.0))): (
        "time_step",
    ),
    ("coherent-state", (("x0", 3.0), ("scheme", "split-operator"), ("substeps", 1.0))): (
        "split_energy",
    ),
}


@pytest.fixture(scope="module")
def static_client(one_d_payload: Payload) -> Any:
    """A live app whose builders answer from the session cache."""

    patch = pytest.MonkeyPatch()
    patch.setattr(one_d_module, "build_stationary", one_d_payload)
    patch.setattr(one_d_module, "build_evolution", one_d_payload)
    yield TestClient(create_app(mount_frontend=False))
    patch.undo()


def test_there_are_22_stationary_and_27_evolution_combinations() -> None:
    kinds = [experiment(experiment_id).kind for experiment_id, _ in STATIC]
    assert (kinds.count("stationary"), kinds.count("evolution")) == (22, 27)


def test_the_normative_table_is_the_catalogue_s_deliberate_demos() -> None:
    declared = {
        (entry.id, demo.combination): demo.warning_ids
        for entry in EXPERIMENTS
        for demo in entry.deliberate_demos
    }
    assert declared == EXPECTED_WARNINGS
    for entry in EXPERIMENTS:
        keys = [combination_key(entry, values) for values in static_combinations(entry)]
        for demo in entry.deliberate_demos:
            assert demo.combination in keys, (entry.id, demo.combination)
            assert demo.note.startswith("故意演示")


@pytest.mark.parametrize(("experiment_id", "values"), STATIC)
def test_every_static_combination_answers_200_within_budget_with_only_declared_warnings(
    static_client: Any, experiment_id: str, values: dict[str, float | str]
) -> None:
    entry = experiment(experiment_id)
    route = "stationary" if entry.kind == "stationary" else "evolution"
    query = "&".join(
        [f"exp={experiment_id}", *(f"{key}={spell(value)}" for key, value in values.items())]
    )
    response = static_client.get(f"/api/one-d/{route}?{query}")
    assert response.status_code == 200, response.text

    if entry.kind == "stationary":
        load = stationary_workload(experiment_id, values) / one_d_module.STATIONARY_WORK_LIMIT
    else:
        work = evolution_workload(experiment_id, values)
        load = (
            work.points * work.steps / one_d_module.CRANK_NICOLSON_WORK_LIMIT
            if work.scheme == "crank-nicolson"
            else max(
                work.points / one_d_module.SPLIT_POINT_LIMIT,
                work.steps / one_d_module.SPLIT_STEP_LIMIT,
            )
        )
    assert load <= HEADROOM, f"{experiment_id} {values} uses {load:.0%} of its budget"

    body = response.json()
    fired = tuple(warning["id"] for warning in body["warnings"])
    expected = EXPECTED_WARNINGS.get((experiment_id, combination_key(entry, values)), ())
    assert fired == expected
    demo = deliberate_demo_for(entry, values)
    if demo is None:
        assert body["metadata"]["deliberate_demo"] is None
    else:
        assert body["metadata"]["deliberate_demo"] == {
            "warning_ids": list(demo.warning_ids),
            "note": demo.note,
        }
    assert body["metadata"]["parameters"] == [
        {"id": key, "value": value} for key, value in values.items()
    ]


@pytest.mark.parametrize(("experiment_id", "values"), STATIC)
def test_every_headline_id_names_a_metric_or_series_of_the_payload(
    one_d_payload: Payload, experiment_id: str, values: dict[str, float | str]
) -> None:
    payload = one_d_payload(experiment_id, values)
    run_ids = {metric.id for metric in payload.metrics}
    if hasattr(payload, "levels"):
        level_ids = {metric.id for level in payload.levels for metric in level.metrics}
        frame_ids: set[str] = set()
    else:
        level_ids = set()
        frame_ids = {entry.id for entry in payload.series}
    known = run_ids | level_ids | frame_ids
    for view, ids in payload.headline_metric_ids.items():
        missing = [metric_id for metric_id in ids if metric_id not in known]
        # One stationary state has no beat, so its period is the only headline that may be absent.
        allowed = ["beat_period"] if values == {"states": "1"} and view == "observable" else []
        assert missing == allowed, (experiment_id, values, view, missing)
```

- [ ] **Step 2: Run it and see it fail**

Run: `uv run --locked --no-sync pytest tests/test_one_d_static_combinations.py -q`
Expected: `1 failed, 99 passed` — `test_the_normative_table_is_the_catalogue_s_deliberate_demos` fails with `assert {} == {…}` because the catalogue declares no demos yet. (The per-combination test already passes: the builders fire exactly the table's warnings, and without demos both sides of the `deliberate_demo` comparison are `None`.)

- [ ] **Step 3: Implement.** In `src/quviz/lab1d/catalog.py` replace the block

```python
#: Static combinations whose warnings are intended, per experiment.
_INFINITE_WELL_DEMOS: Final[tuple[DeliberateDemo, ...]] = ()
_HARMONIC_DEMOS: Final[tuple[DeliberateDemo, ...]] = ()
_FINITE_WELL_DEMOS: Final[tuple[DeliberateDemo, ...]] = ()
_FREE_PACKET_DEMOS: Final[tuple[DeliberateDemo, ...]] = ()
_COHERENT_DEMOS: Final[tuple[DeliberateDemo, ...]] = ()
```

with:

```python
def _demo(combination: Combination, warning_ids: tuple[str, ...], note: str) -> DeliberateDemo:
    return DeliberateDemo(combination=combination, warning_ids=warning_ids, note=note)


#: Recomputed from real builds of all 49 static combinations; the fired warning set of
#: every combination must equal its row here (tests/test_one_d_static_combinations.py).
_INFINITE_WELL_DEMOS: Final = (
    _demo(
        (("width", 2.0), ("dx", 0.25)),
        ("resolution",),
        "故意演示（第 12 章）：Δx = 0.25 的粗网格只有 7 个内点、7 个态，高能级每半波长不足 5 个格点，"
        "能量明显偏低——这正是离散化误差的来源。",
    ),
    _demo(
        (("width", 2.0), ("dx", 0.125)),
        ("resolution",),
        "故意演示（第 12 章）：Δx = 0.125 时 n ≥ 4 的能级仍分辨不足；对比更细的网格，看误差怎样按 Δx² 缩小。",
    ),
    _demo(
        (("width", 2.0), ("dx", 0.0625)),
        ("resolution",),
        "故意演示（第 12 章）：Δx = 0.0625 时只剩最高的两个能级（n = 7、8）分辨不足。",
    ),
)

_HARMONIC_DEMOS: Final = (
    _demo(
        (("omega", 1.0), ("box", 3.0), ("dx", 0.4)),
        ("resolution", "box"),
        "故意演示（第 13 章）：盒 3 与 Δx = 0.4 同时出错。网格误差为负、盒子误差为正，"
        "两者几乎抵消，能量看起来“假精确”。",
    ),
    _demo(
        (("omega", 1.0), ("box", 3.0), ("dx", 0.1)),
        ("resolution", "box"),
        "故意演示（第 13 章）：盒 3 把全部能级抬高；最高的 n = 11 每半波长也不足 5 个格点。",
    ),
    _demo(
        (("omega", 1.0), ("box", 3.0), ("dx", 0.02)),
        ("box",),
        "故意演示（第 13 章）：网格已经足够细，剩下的误差几乎全部来自盒 3 的计算盒壁。",
    ),
    _demo(
        (("omega", 1.0), ("box", 10.0), ("dx", 0.4)),
        ("resolution",),
        "故意演示（第 13 章）：Δx = 0.4 对 n ≥ 1 的能级分辨不足；盒 10 足够大，误差来自网格。",
    ),
)

_FINITE_WELL_DEMOS: Final = (
    _demo(
        (("depth", 0.5), ("halfwidth", 1.0), ("box", 8.0), ("dx", 0.005)),
        ("box",),
        "故意演示（第 14 章）：V₀ = 0.5 的唯一束缚态尾巴很长，盒 8 把它抬高；第 14 章的图改用盒 32。",
    ),
    _demo(
        (("depth", 20.0), ("halfwidth", 1.0), ("box", 8.0), ("dx", 0.005)),
        ("box",),
        "故意演示（第 14 章）：V₀ = 20 的最高束缚态贴近阈值、尾巴很长，盒 8 把它挤高；盒 32 时恢复。",
    ),
)

_FREE_PACKET_DEMOS: Final = (
    _demo(
        (("k", 2.0), ("dx", 0.2)),
        ("resolution",),
        "故意演示（第 15 章）：加上动量展宽后 k_max·Δx 超过 0.5，数值色散让波包略慢于解析解。",
    ),
    _demo(
        (("k", 4.0), ("dx", 0.2)),
        ("resolution", "wall"),
        "故意演示（第 15 章）：k₀Δx = 0.8，范数与能量仍守恒到舍入误差，波包却明显落后——守恒不等于准确；"
        "波包随后触及计算盒壁。",
    ),
    _demo(
        (("k", 4.0), ("dx", 0.1)),
        ("wall",),
        "故意演示（第 15 章）：k₀ = 4 的波包在 t = 12 之前到达计算盒壁，之后的画面含盒壁反射。",
    ),
    _demo(
        (("k", 4.0), ("dx", 0.05)),
        ("wall",),
        "故意演示（第 15 章）：k₀ = 4 的波包在 t = 12 之前到达计算盒壁，之后的画面含盒壁反射。",
    ),
)

_COHERENT_DEMOS: Final = (
    _demo(
        (("x0", 3.0), ("scheme", "crank-nicolson"), ("substeps", 1.0)),
        ("time_step",),
        "故意演示（第 15、18 章）：每帧 1 步时 3ΔH·Δt/2 超过 0.15，Crank–Nicolson 的相位误差让 ⟨x⟩ "
        "明显偏离 x₀cos t，而范数与能量仍然守恒。",
    ),
    _demo(
        (("x0", 3.0), ("scheme", "split-operator"), ("substeps", 1.0)),
        ("split_energy",),
        "故意演示（第 18 章）：每帧 1 步时分裂算符的 ⟨H⟩ 相对起伏超过 1e-3——这是 O(Δt²) 的格式误差，"
        "不是漂移；每帧 10 步时缩小约 100 倍。",
    ),
)
```

(keep the two blank lines that follow, before `STATIONARY_VIEWS: Final = …`).

- [ ] **Step 4: Run it and see it pass**

Run: `uv run --locked --no-sync pytest tests/test_one_d_static_combinations.py tests/test_lab1d_catalog.py -q`
Expected: `149 passed` (100 + 49) in about 16 s.

- [ ] **Step 5: Record the gate.** In `docs/reference/quality-gates.md` insert, directly after the bullet that ends with `` `quviz.api.one_d` 的 `build_stationary`、`build_evolution`）； `` (Task B5), a new line:

```markdown
- ✅ 一维实验室路由的每一种拒绝（未知或错类的 `exp`、缺少/多余/重复/格点外的参数、离格点的跳变、近简并、超出工作量）都是 `detail` 为中文字符串的 422，从不是 404；工作量守卫在任何求解之前运行，上限处通过、上限加一被拒；49 个静态组合全部经路由返回 200，工作量不超过上限的 80%，触发的警告集合等于目录声明的故意演示 — `tests/test_one_d_api.py`、`tests/test_one_d_static_combinations.py`；
```

- [ ] **Step 6: Gate and commit**

```bash
uv run --locked ruff check --fix src/quviz/lab1d/catalog.py tests/test_one_d_static_combinations.py
uv run --locked ruff format src/quviz/lab1d/catalog.py tests/test_one_d_static_combinations.py
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy
uv run --locked --group docs pytest --cov=quviz --cov-report=term-missing -q
uv run --locked --group docs mkdocs build --strict
git add src/quviz/lab1d/catalog.py tests/test_one_d_static_combinations.py docs/reference/quality-gates.md
git commit -m "feat(lab1d): pin the 49 static combinations and the deliberate-demo table" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

Expected: clean, all green, coverage at least 85%.

---

### Task B7: Reference docs — the 1D payload section and the Python API page

**Complexity:** mechanical

**Files:**
- Modify: `docs/reference/scene-contract.md` (append one section)
- Modify: `docs/reference/physics-api.md` (one new section before `## Static export`)
- Modify: `tests/test_mkdocs_system.py` (three module names)

**Interfaces:**
- Consumes: the three modules of Tasks B1–B4 (mkdocstrings renders their docstrings).
- Produces: nothing new in code. Part A adds its own five modules to the same page and the same set; this task only adds `quviz.lab1d.builders`, `quviz.lab1d.catalog`, `quviz.lab1d.models` and inserts before `## Static export`, so it does not collide with Part A's entries.

- [ ] **Step 1: Write the failing test.** In `tests/test_mkdocs_system.py`, inside `test_phase_zero_python_api_reference_covers_public_modules`, replace

```python
        "quviz.export.static_site",
```

with

```python
        "quviz.export.static_site",
        "quviz.lab1d.builders",
        "quviz.lab1d.catalog",
        "quviz.lab1d.models",
```

- [ ] **Step 2: Run it and see it fail**

Run: `uv run --locked --no-sync pytest tests/test_mkdocs_system.py -q -k covers_public_modules`
Expected: `1 failed` — `assert documented == modules`, the three `quviz.lab1d.*` names are missing from the page.

- [ ] **Step 3: Document the modules.** In `docs/reference/physics-api.md` replace the line

```markdown
## Static export
```

with

```markdown
## One-dimensional lab

一维实验室的目录、载荷模型与构建器。目录是唯一的真值源；构建器把校验过的参数变成逐字节确定的载荷，并在服务端给出全部判定与警告。

::: quviz.lab1d.catalog

::: quviz.lab1d.models

::: quviz.lab1d.builders

## Static export
```

Append to the end of `docs/reference/scene-contract.md` (one blank line after the current last paragraph):

```markdown
## 一维实验室载荷 `OneDStationaryPayload` / `OneDEvolutionPayload`

一维实验室使用电子的原子单位（$\hbar=m_e=1$）：长度 bohr、能量 hartree、时间 $\hbar/E_h$、$\psi$ 的单位 $\text{bohr}^{-1/2}$，每个载荷在 `metadata.units` 中写明。字段契约的要点：

- 所有字段总是出现，缺失用 `null`，从不省略键；有顺序的集合一律是数组，参数回显为 `[{id, value}]`（目录顺序）；
- 显示数组（`x_bohr`、`potential_hartree`、$\psi$、`reference_density`）保留 6 位小数，显示点不超过 1024 个；诊断序列与指标不取整；
- NaN 与无穷在模型校验时拒绝，所有平行数组的长度在模型中互相校验；
- `Metric` 为 `{id, label, unit, value, reference, reference_kind, error, threshold, state, scope}`。`scope` 为 `level` 的指标在所选能级的 `metrics` 中查找，`run` 在载荷级 `metrics` 中查找，`frame` 取同 id 的 `Series` 在当前帧的值；
- `reference_kind` 取 `解析解`、`离散精确谱`、`超越方程的根`、`Richardson 外推`、`动量平均透射率`、`两能级公式`、`周期化解析解` 或 `无`；
- `warnings` 为 `[{id, text}]`，id 取 `resolution`、`box`、`wall`、`time_step`、`split_energy`、`order`、`near_degenerate`，`text` 由服务端写好、前端逐字显示；`metadata.deliberate_demo` 只在静态组合被目录声明为故意演示时非空。

定态载荷的 `levels[].level` 对 Dirichlet 实验是从 0 起的能量序并等于节点数（符号约定：自左第一个显著值取正）；环按目录的固定顺序命名：复基 $m=0,+1,-1,+2,-2,+3,-3$，实基 $1,\cos x,\sin x,\cos 2x,\sin 2x,\cos 3x,\sin 3x$。能级为盒态，当且仅当它处在计算盒壁之间且能量高于两侧渐近势中较低的一个；谐振子与无限深势阱从不为盒态。盒旗标只对束缚态：$\lvert E_R(X)-E_R(2X)\rvert>\max(10^{-6}\,\text{Ha},\,0.1\lvert E(\Delta x)-E_R\rvert)$。

演化载荷恰有 121 帧。诊断序列 `norm_error`、`energy_drift`、`continuity_residual`（对数刻度）与 `mean_x`、`sigma_x`（线性刻度）总是出现；`edge_probability` 只在计算盒壁时出现，盒壁带为每侧盒长的 5%（至少 3 个节点）。周期网格的 `mean_x` 与 `sigma_x` 是圆周统计量，因此波包跨过接缝时读数连续。
```

- [ ] **Step 4: Run it and see it pass**

Run: `uv run --locked --no-sync pytest tests/test_mkdocs_system.py tests/test_docs_integrity.py -q`
Expected: `36 passed` (10 + 26).
Run: `uv run --locked --group docs mkdocs build --strict`
Expected: `INFO - Documentation built in …` with no warning (mkdocstrings renders the three modules).

- [ ] **Step 5: Gate and commit**

```bash
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy
uv run --locked --group docs pytest --cov=quviz --cov-report=term-missing -q
uv run --locked --group docs mkdocs build --strict
uv run --locked --group docs python scripts/render_reference_index.py --check
git add docs/reference/scene-contract.md docs/reference/physics-api.md tests/test_mkdocs_system.py
git commit -m "docs(reference): document the one-dimensional payloads and lab1d modules" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

Expected: clean, all green.

---

### Task B8: Static spec format 2 (`one_d`), the web spec parser, and `plan`'s fourth file

**Complexity:** integration

**Files:**
- Modify: `src/quviz/export/catalog_spec.py`
- Modify: `src/quviz/export/static_site.py`
- Modify: `web/src/api/staticCatalog.ts`, `web/src/api/staticCatalog.test.ts`
- Regenerate: `web/tools/fixtures/spec.json`
- Test: `tests/test_export_catalog_spec.py`, `tests/test_export_static_site.py` (modify)

**Interfaces:**
- Consumes: Task B1 `EXPERIMENTS` (the default experiment list), Task B5's `GET /api/one-d/catalog`.
- Produces (contract "Static export, fixtures, BD-1"):
  - `SPEC_FORMAT = "quviz-static-spec/2"`; `@dataclass(frozen=True, slots=True) class OneDCatalogSpec(experiments: tuple[str, ...] = DEFAULT_ONE_D_EXPERIMENTS)` with `to_json() -> {"experiments": [...]}`; `DEFAULT_ONE_D_EXPERIMENTS` = the 11 ids in catalogue order; `StaticCatalogSpec.one_d: OneDCatalogSpec = OneDCatalogSpec()` (a default, so existing two-argument constructors keep working); `to_json` key order `format, eigenstates, superpositions, one_d`.
  - `static_site.ONE_D_CATALOG_ROUTE = "/api/one-d/catalog"`, `ONE_D_CATALOG_FILE = "catalog-one-d.json"`; `plan()` fetches the three catalogues, refuses a `spec.one_d.experiments` id the server does not publish **before writing anything**, then writes `catalog-orbitals.json`, `catalog-superpositions.json`, `catalog-one-d.json`, `spec.json` in that order; `_SLOW_ROUTES` ends with `"/api/one-d/evolution"`.
  - Web: `export interface StaticOneDSpec { experiments: readonly string[] }`; `StaticSpec.format: 'quviz-static-spec/2'`; `StaticSpec.one_d: StaticOneDSpec` (required). A spec without `one_d`, with an empty or repeated list, or with an id outside `^[a-z][a-z-]*$` is refused with a Chinese message naming the field. `web/src/main.test.tsx` needs no edit: it compares `staticCatalogSpec()` with the raw fixture, which now round-trips because the parser keeps `one_d` (verified).
- Part D (not this task) adds the fourth argument of `buildStaticRequestsFile` and the 1292-key count.

- [ ] **Step 1: Write the failing Python tests.** In `tests/test_export_catalog_spec.py`:

Replace the module docstring

```python
"""The v1 static catalogue specification is the cross-part contract, key for key.

``design/plans/2026-09-25-contracts.md`` fixes ``spec.json``: the web request
enumerator reads it and ``manifest.json`` embeds it. ``CONTRACT_SPEC`` below is
copied from that file, so a drift on either side fails here.
"""
```

with

```python
"""The static catalogue specification is the cross-part contract, key for key.

``design/plans/2026-09-25-contracts.md`` fixes ``spec.json`` and
``design/plans/2026-09-26-contracts.md`` ("Static export") adds format 2 with
its ``one_d`` section: the web request enumerator reads it and
``manifest.json`` embeds it. ``CONTRACT_SPEC`` below is copied from those
files, so a drift on either side fails here.
"""
```

Replace

```python
    SPEC_FORMAT,
    StaticCatalogSpec,
```

with

```python
    SPEC_FORMAT,
    OneDCatalogSpec,
    StaticCatalogSpec,
```

Replace `    "format": "quviz-static-spec/1",` with `    "format": "quviz-static-spec/2",`, and replace the end of `CONTRACT_SPEC`

```python
        "frames": "playback-lattice",
    },
}
```

with

```python
        "frames": "playback-lattice",
    },
    "one_d": {
        "experiments": [
            "infinite-well",
            "harmonic-oscillator",
            "finite-well",
            "double-well",
            "ring",
            "well-superposition",
            "free-packet",
            "ring-packet",
            "coherent-state",
            "barrier",
            "double-well-tunnelling",
        ]
    },
}
```

Replace `    assert text.startswith('{\n  "format": "quviz-static-spec/1",\n')` with `    assert text.startswith('{\n  "format": "quviz-static-spec/2",\n')`. In `test_json_list_values_are_plain_strings_not_enum_members` replace

```python
        superpositions["observables"],
    ]
```

with

```python
        superpositions["observables"],
        serialised["one_d"]["experiments"],
    ]
```

and append at the end of the file:

```python


@pytest.mark.parametrize(
    ("experiments", "message"),
    [
        ((), "one_d.experiments must not be empty"),
        (("ring", "ring"), "one_d.experiments must not repeat"),
        (("Ring",), "lowercase experiment ids"),
        (("ring-2",), "lowercase experiment ids"),
        (("",), "lowercase experiment ids"),
    ],
)
def test_one_d_spec_rejects_ids_no_catalogue_can_hold(
    experiments: tuple[str, ...], message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        OneDCatalogSpec(experiments=experiments)


def test_the_one_d_section_defaults_to_every_catalogue_experiment() -> None:
    narrow = StaticCatalogSpec(
        eigenstates=DEFAULT_SPEC.eigenstates, superpositions=DEFAULT_SPEC.superpositions
    )
    assert narrow.one_d == DEFAULT_SPEC.one_d
    assert list(narrow.to_json()) == ["format", "eigenstates", "superpositions", "one_d"]
    custom = dataclasses.replace(DEFAULT_SPEC, one_d=OneDCatalogSpec(experiments=("ring",)))
    assert custom.to_json()["one_d"] == {"experiments": ["ring"]}
```

In `tests/test_export_static_site.py`: replace `from quviz.export.catalog_spec import DEFAULT_SPEC, spec_json_text` with `from quviz.export.catalog_spec import DEFAULT_SPEC, OneDCatalogSpec, spec_json_text`. Replace the first test

```python
def test_plan_writes_both_catalogues_verbatim_and_the_spec(tmp_path: Path) -> None:
    out = tmp_path / "data"
    messages: list[str] = []

    written = plan(out, log=messages.append)

    assert [path.name for path in written] == [
        "catalog-orbitals.json",
        "catalog-superpositions.json",
        "spec.json",
    ]
    assert (out / "catalog-orbitals.json").read_bytes() == live.get("/api/orbitals/catalog").content
    assert (out / "catalog-superpositions.json").read_bytes() == live.get(
        "/api/superposition/catalog"
    ).content
    assert (out / "spec.json").read_bytes() == spec_json_text(DEFAULT_SPEC).encode("utf-8")
    assert len(messages) == 3
```

with

```python
def test_plan_writes_the_three_catalogues_verbatim_and_the_spec_in_order(
    tmp_path: Path,
) -> None:
    out = tmp_path / "data"
    messages: list[str] = []

    written = plan(out, log=messages.append)

    assert [path.name for path in written] == [
        "catalog-orbitals.json",
        "catalog-superpositions.json",
        "catalog-one-d.json",
        "spec.json",
    ]
    assert (out / "catalog-orbitals.json").read_bytes() == live.get("/api/orbitals/catalog").content
    assert (out / "catalog-superpositions.json").read_bytes() == live.get(
        "/api/superposition/catalog"
    ).content
    assert (out / "catalog-one-d.json").read_bytes() == live.get("/api/one-d/catalog").content
    assert (out / "spec.json").read_bytes() == spec_json_text(DEFAULT_SPEC).encode("utf-8")
    assert len(messages) == 4
    assert all(str(path) in message for path, message in zip(written, messages, strict=True))
```

(its last line `    assert all(message.startswith("wrote ") for message in messages)` stays). After the test `test_plan_refuses_a_spec_that_names_an_unpublished_preset` insert:

```python


def test_plan_refuses_a_spec_that_names_an_unpublished_one_d_experiment(tmp_path: Path) -> None:
    ghost = dataclasses.replace(
        DEFAULT_SPEC, one_d=OneDCatalogSpec(experiments=("ring", "no-such-experiment"))
    )
    with pytest.raises(StaticExportError, match=r"one-dimensional experiments.*no-such-experiment"):
        plan(tmp_path / "data", spec=ghost)
    assert not (tmp_path / "data").exists()
```

Replace

```python
REQUESTS = ("/api/orbitals/catalog", METADATA, METADATA_REORDERED, REFUSED, POINT_CLOUD)
```

with

```python
REQUESTS = ("/api/orbitals/catalog", METADATA, METADATA_REORDERED, REFUSED, POINT_CLOUD)
ONE_D_STATIONARY = "/api/one-d/stationary?exp=infinite-well&width=2&dx=0.25"
ONE_D_EVOLUTION = "/api/one-d/evolution?exp=ring-packet&k=2"
```

In `test_a_process_pool_writes_the_same_catalogue_as_one_process` replace `    keys = ("/api/orbitals/catalog", METADATA, REFUSED, POINT_CLOUD)` with

```python
    keys = (
        "/api/orbitals/catalog",
        METADATA,
        REFUSED,
        POINT_CLOUD,
        ONE_D_STATIONARY,
        ONE_D_EVOLUTION,
    )
```

and replace its last line `    assert outputs[0] == outputs[1]` with

```python
    assert outputs[0] == outputs[1]
    entries = json.loads(outputs[0][0])["entries"]
    for key in (ONE_D_STATIONARY, ONE_D_EVOLUTION):
        assert entries[key]["status"] == 200
        assert entries[key]["content_type"] == "application/json"
```

In `test_render_needs_the_spec_written_by_plan` replace

```python
    with pytest.raises(StaticExportError, match="is not a quviz-static-spec/1 document"):
        render(tmp_path, requests)
```

with

```python
    with pytest.raises(StaticExportError, match="is not a quviz-static-spec/2 document"):
        render(tmp_path, requests)
    (tmp_path / "spec.json").write_text('{"format": "quviz-static-spec/1"}', encoding="utf-8")
    with pytest.raises(StaticExportError, match="is not a quviz-static-spec/2 document"):
        render(tmp_path, requests)
```

In `test_submission_order_starts_the_slowest_routes_first` replace

```python
        "/api/orbitals/current-field?n=2",
    ]
    assert static_site._submission_order(keys) == [
        "/api/superposition/current-field?t=0",
        "/api/superposition/isosurface?t=0",
        "/api/orbitals/isosurface?n=1",
        "/api/orbitals/current-field?n=2",
        "/api/orbitals/catalog",
    ]
```

with

```python
        "/api/orbitals/current-field?n=2",
        "/api/one-d/stationary?exp=ring",
        "/api/one-d/evolution?exp=barrier",
    ]
    assert static_site._submission_order(keys) == [
        "/api/superposition/current-field?t=0",
        "/api/superposition/isosurface?t=0",
        "/api/orbitals/isosurface?n=1",
        "/api/orbitals/current-field?n=2",
        "/api/one-d/evolution?exp=barrier",
        "/api/one-d/stationary?exp=ring",
        "/api/orbitals/catalog",
    ]
```

(the two unprioritised keys sort by key: `/api/one-d/…` before `/api/orbitals/…`).

- [ ] **Step 2: Write the failing web test.** In `web/src/api/staticCatalog.test.ts`, in the `parseStaticSpec` mutation table, replace the row

```ts
    ['wrong format', (s) => ({ ...s, format: 'quviz-static-spec/2' }), 'spec.json.format'],
```

with

```ts
    ['the retired format 1', (s) => ({ ...s, format: 'quviz-static-spec/1' }), 'spec.json.format 必须是 "quviz-static-spec/2"。'],
    ['one_d missing', (s) => { const { one_d: _dropped, ...rest } = s; return rest }, 'spec.json.one_d 必须是 JSON 对象。'],
    ['one_d an array', (s) => ({ ...s, one_d: [] }), 'spec.json.one_d 必须是 JSON 对象。'],
    ['one_d experiments empty', (s) => ((s.one_d.experiments = []), s), 'spec.json.one_d.experiments 必须是非空数组。'],
    ['one_d experiment uppercase', (s) => ((s.one_d.experiments = ['Ring']), s), 'spec.json.one_d.experiments[0] 必须是由小写字母和连字符组成的一维实验 id。'],
    ['one_d experiment with a digit', (s) => ((s.one_d.experiments = ['ring-2']), s), 'spec.json.one_d.experiments[0]'],
    ['one_d experiment repeated', (s) => ((s.one_d.experiments = ['ring', 'ring']), s), 'spec.json.one_d.experiments[1] 重复出现 ring。'],
```

- [ ] **Step 3: Run them and see them fail**

Run: `uv run --locked --no-sync pytest tests/test_export_catalog_spec.py tests/test_export_static_site.py -q`
Expected: a collection error, `ImportError: cannot import name 'OneDCatalogSpec' from 'quviz.export.catalog_spec'`.
Run: `export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && (cd web && npm exec --no -- vitest run src/api/staticCatalog.test.ts)`
Expected: `Failed Tests 7` — exactly the seven new rows (`rejects the retired format 1 …`, `rejects one_d missing …`, `rejects one_d an array …`, `rejects one_d experiments empty …`, `rejects one_d experiment uppercase …`, `rejects one_d experiment with a digit …`, `rejects one_d experiment repeated …`), because the parser still reads format 1 and ignores `one_d`.

- [ ] **Step 4: Implement the Python side.** In `src/quviz/export/catalog_spec.py`:

Replace the first docstring line `"""The v1 static catalogue specification: what the GitHub Pages site precomputes.` with `"""The static catalogue specification: what the GitHub Pages site precomputes.`, and replace the docstring's closing

```python
oscillating preset on the live player's own 0.2 a.u. frame lattice and a
degenerate preset only at ``t = 0``.
"""
```

with

```python
oscillating preset on the live player's own 0.2 a.u. frame lattice and a
degenerate preset only at ``t = 0``.

Format 2 adds ``one_d``: the one-dimensional experiments whose static
combinations (the cartesian product of each parameter's ``static_values`` in
``GET /api/one-d/catalog``) the enumerator requests. A reader of format 2 must
refuse a format 1 file, which has no ``one_d`` section.
"""
```

Replace

```python
import json
from dataclasses import dataclass
```

with

```python
import json
import re
from dataclasses import dataclass
```

Replace

```python
from quviz.conventions import BasisKind, PrincipalPlane, RepresentationKind, SliceObservable
```

with

```python
from quviz.conventions import BasisKind, PrincipalPlane, RepresentationKind, SliceObservable
from quviz.lab1d.catalog import EXPERIMENTS
```

Replace `SPEC_FORMAT: Final = "quviz-static-spec/1"` with `SPEC_FORMAT: Final = "quviz-static-spec/2"`. Replace

```python
_MAXIMUM_PROBABILITY_MASS: Final = 0.99
```

with

```python
_MAXIMUM_PROBABILITY_MASS: Final = 0.99
_EXPERIMENT_ID: Final = re.compile(r"[a-z][a-z-]*")
#: Every one-dimensional experiment, in catalogue order (contracts file, "Static export").
DEFAULT_ONE_D_EXPERIMENTS: Final = tuple(entry.id for entry in EXPERIMENTS)
```

Replace the class `StaticCatalogSpec`

```python
@dataclass(frozen=True, slots=True)
class StaticCatalogSpec:
    """What the static site precomputes; serialised as ``spec.json``."""

    eigenstates: EigenstateCatalogSpec
    superpositions: SuperpositionCatalogSpec

    def to_json(self) -> dict[str, Any]:
        """The whole ``spec.json`` object, ``format`` first."""

        return {
            "format": SPEC_FORMAT,
            "eigenstates": self.eigenstates.to_json(),
            "superpositions": self.superpositions.to_json(),
        }
```

with

```python
@dataclass(frozen=True, slots=True)
class OneDCatalogSpec:
    """The one-dimensional experiments whose static combinations are precomputed."""

    experiments: tuple[str, ...] = DEFAULT_ONE_D_EXPERIMENTS

    def __post_init__(self) -> None:
        _require_distinct("one_d.experiments", self.experiments)
        malformed = [
            value
            for value in self.experiments
            if not isinstance(value, str) or _EXPERIMENT_ID.fullmatch(value) is None
        ]
        if malformed:
            raise ValueError(
                f"one_d.experiments must be lowercase experiment ids, got {malformed!r}"
            )

    def to_json(self) -> dict[str, Any]:
        """The ``one_d`` object of ``spec.json``."""

        return {"experiments": list(self.experiments)}


@dataclass(frozen=True, slots=True)
class StaticCatalogSpec:
    """What the static site precomputes; serialised as ``spec.json``."""

    eigenstates: EigenstateCatalogSpec
    superpositions: SuperpositionCatalogSpec
    one_d: OneDCatalogSpec = OneDCatalogSpec()

    def to_json(self) -> dict[str, Any]:
        """The whole ``spec.json`` object, ``format`` first."""

        return {
            "format": SPEC_FORMAT,
            "eigenstates": self.eigenstates.to_json(),
            "superpositions": self.superpositions.to_json(),
            "one_d": self.one_d.to_json(),
        }
```

Replace `#: The v1 catalogue (contracts file, "A -> B/E").` with `#: The default catalogue (contracts: 2026-09-25 "A -> B/E", 2026-09-26 "Static export").`, and replace the end of `DEFAULT_SPEC`

```python
        frames=PLAYBACK_LATTICE,
    ),
)
```

with

```python
        frames=PLAYBACK_LATTICE,
    ),
    one_d=OneDCatalogSpec(),
)
```

In `src/quviz/export/static_site.py`: replace `1. :func:`plan` writes both catalogue responses and ``spec.json``;` with `1. :func:`plan` writes the three catalogue responses and ``spec.json``;`. Replace

```python
SUPERPOSITION_CATALOG_ROUTE: Final = "/api/superposition/catalog"
```

with

```python
SUPERPOSITION_CATALOG_ROUTE: Final = "/api/superposition/catalog"
ONE_D_CATALOG_ROUTE: Final = "/api/one-d/catalog"
```

Replace

```python
SUPERPOSITION_CATALOG_FILE: Final = "catalog-superpositions.json"
```

with

```python
SUPERPOSITION_CATALOG_FILE: Final = "catalog-superpositions.json"
ONE_D_CATALOG_FILE: Final = "catalog-one-d.json"
```

Replace

```python
    "/api/orbitals/current-field",
)
```

with

```python
    "/api/orbitals/current-field",
    "/api/one-d/evolution",
)
```

Replace the docstring of `plan`

```python
    """Write both catalogue responses verbatim and ``spec.json`` into ``out``.

    The catalogue files are the exact bytes of ``GET /api/orbitals/catalog`` and
    ``GET /api/superposition/catalog``. The specification is checked against
    the published superposition catalogue before anything is written, so a
    preset the server no longer publishes fails here instead of turning into
    silent static misses later.
    """
```

with

```python
    """Write the three catalogue responses verbatim and ``spec.json`` into ``out``.

    The catalogue files are the exact bytes of ``GET /api/orbitals/catalog``,
    ``GET /api/superposition/catalog`` and ``GET /api/one-d/catalog``, written in
    that order and followed by ``spec.json``. The specification is checked
    against the published superposition presets and one-dimensional
    experiments before anything is written, so an id the server no longer
    publishes fails here instead of turning into silent static misses later.
    """
```

Replace `    for route in (ORBITAL_CATALOG_ROUTE, SUPERPOSITION_CATALOG_ROUTE):` with `    for route in (ORBITAL_CATALOG_ROUTE, SUPERPOSITION_CATALOG_ROUTE, ONE_D_CATALOG_ROUTE):`. Replace

```python
            f"{missing}; published: {sorted(published)}"
        )

    out.mkdir(parents=True, exist_ok=True)
```

with

```python
            f"{missing}; published: {sorted(published)}"
        )
    served = [str(entry["id"]) for entry in json.loads(bodies[ONE_D_CATALOG_ROUTE])]
    unknown = [name for name in spec.one_d.experiments if name not in served]
    if unknown:
        raise StaticExportError(
            "the specification names one-dimensional experiments the server does not publish: "
            f"{unknown}; published: {served}"
        )

    out.mkdir(parents=True, exist_ok=True)
```

and replace

```python
        (out / SUPERPOSITION_CATALOG_FILE, bodies[SUPERPOSITION_CATALOG_ROUTE]),
```

with

```python
        (out / SUPERPOSITION_CATALOG_FILE, bodies[SUPERPOSITION_CATALOG_ROUTE]),
        (out / ONE_D_CATALOG_FILE, bodies[ONE_D_CATALOG_ROUTE]),
```

- [ ] **Step 5: Regenerate the web spec fixture** (the command in `tests/test_web_static_spec_fixture.py`'s docstring):

```bash
uv run --locked --no-sync python -c "from pathlib import Path; from quviz.export.catalog_spec import DEFAULT_SPEC, spec_json_text; Path('web/tools/fixtures/spec.json').write_bytes(spec_json_text(DEFAULT_SPEC).encode('utf-8'))"
```

Expected: `web/tools/fixtures/spec.json` now starts `{\n  "format": "quviz-static-spec/2",` and ends with the `"one_d": {"experiments": [ … 11 ids … ]}` object.

- [ ] **Step 6: Implement the web parser.** In `web/src/api/staticCatalog.ts` replace

```ts
/** spec.json, with its JSON keys as they are (contract). */
export interface StaticSpec {
  format: 'quviz-static-spec/1'
  eigenstates: StaticEigenstateSpec
  superpositions: StaticSuperpositionSpec
}
```

with

```ts
/** The one-dimensional experiments whose static combinations were precomputed. */
export interface StaticOneDSpec {
  experiments: readonly string[]
}

/** spec.json, with its JSON keys as they are (contract). */
export interface StaticSpec {
  format: 'quviz-static-spec/2'
  eigenstates: StaticEigenstateSpec
  superpositions: StaticSuperpositionSpec
  one_d: StaticOneDSpec
}
```

Replace `const SPEC_FORMAT = 'quviz-static-spec/1'` with `const SPEC_FORMAT = 'quviz-static-spec/2'`. Replace

```ts
const VERSION = /^[0-9a-f]{16}$/
```

with

```ts
/** A one-dimensional experiment id (lowercase letters and hyphens, as in the 1D catalogue). */
const EXPERIMENT_ID = /^[a-z][a-z-]*$/
const VERSION = /^[0-9a-f]{16}$/
```

Replace

```ts
function specAt(raw: unknown, path: string): StaticSpec {
```

with

```ts
function experimentIdsAt(value: unknown, path: string): readonly string[] {
  const ids: string[] = []
  nonEmptyArrayAt(value, path).forEach((item, index) => {
    const id = stringAt(item, `${path}[${index}]`, EXPERIMENT_ID, '必须是由小写字母和连字符组成的一维实验 id。')
    if (ids.includes(id)) fail(`${path}[${index}]`, `重复出现 ${id}。`)
    ids.push(id)
  })
  return ids
}

function specAt(raw: unknown, path: string): StaticSpec {
```

Replace

```ts
  const superposed = objectAt(spec.superpositions, `${path}.superpositions`)
```

with

```ts
  const superposed = objectAt(spec.superpositions, `${path}.superpositions`)
  const oneD = objectAt(spec.one_d, `${path}.one_d`)
```

and replace

```ts
      frames: 'playback-lattice',
    },
  }
}
```

with

```ts
      frames: 'playback-lattice',
    },
    one_d: { experiments: experimentIdsAt(oneD.experiments, `${path}.one_d.experiments`) },
  }
}
```

- [ ] **Step 7: Run everything this touches and see it pass**

Run: `uv run --locked --no-sync pytest tests/test_export_catalog_spec.py tests/test_export_static_site.py tests/test_web_static_spec_fixture.py tests/test_cli.py -q`
Expected: `75 passed` (30 + 33 + 1 + 11); the process-pool test takes about 3 s because both worker counts replay the two 1D keys.
Run: `export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && (cd web && npm exec --no -- vitest run src/api/staticCatalog.test.ts src/main.test.tsx src/api/staticEnumeration.test.ts src/api/capability.static.test.ts)`
Expected: `4 passed` test files, `122 passed` tests (`main.test.tsx` unchanged and green; the enumerator still counts 1242 keys because Part D has not wired 1D yet).

- [ ] **Step 8: Gate and commit**

```bash
uv run --locked ruff check --fix src/quviz/export tests/test_export_catalog_spec.py tests/test_export_static_site.py
uv run --locked ruff format src/quviz/export tests/test_export_catalog_spec.py tests/test_export_static_site.py
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy
uv run --locked --group docs pytest --cov=quviz --cov-report=term-missing -q
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run test && npm --prefix web run typecheck
git add src/quviz/export/catalog_spec.py src/quviz/export/static_site.py tests/test_export_catalog_spec.py tests/test_export_static_site.py web/src/api/staticCatalog.ts web/src/api/staticCatalog.test.ts web/tools/fixtures/spec.json
git commit -m "feat(export): static spec format 2 with one_d and the 1D catalogue in plan" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

Expected: all green; `npm run test` reports every spec file passing and `all 63 meet the per-file thresholds` (6 more vitest cases than before).

---

### Task B9: One-dimensional visual fixtures (`catalog-one-d` and two `ONE_D_NAMES` payloads)

**Complexity:** integration

**Files:**
- Modify: `scripts/write_visual_fixtures.py`
- Modify: `tests/test_visual_fixtures.py`
- Create (generated): `tests/fixtures/visual/catalog-one-d.json`, `tests/fixtures/visual/one-d-infinite-well-dx0.25.json`, `tests/fixtures/visual/one-d-free-packet-small.json`

**Interfaces:**
- Consumes: `catalog_models`, `build_stationary`, `build_evolution` (Tasks B3–B4), the route (Task B5), the deliberate demos (Task B6: the infinite-well fixture carries its demo note).
- Produces (contract "Static export, fixtures, BD-1"; Parts C/D read these files):
  - `tests/fixtures/visual/catalog-one-d.json` — the canonical dump (sorted keys, indent 2, UTF-8, LF) of the `GET /api/one-d/catalog` JSON document, in `CATALOG_NAMES` and therefore byte-gated against the builder; a test asserts it parses to exactly the route's JSON.
  - `one-d-infinite-well-dx0.25.json` (`exp=infinite-well&width=2&dx=0.25`, 7 levels, a `resolution` warning and its deliberate-demo note) and `one-d-free-packet-small.json` (`exp=free-packet&k=2&dx=0.4`, a live-lattice request: 121 frames × 201 points, a `resolution` warning, `deliberate_demo = null`) — class `ONE_D_NAMES`, compared structurally with the existing 1e-12 relative machinery, written compactly (no indent) so the pair stays under 600 KB (measured 13,283 + 467,692 bytes).
  - `VisualFixture.compact: bool = False`, `VisualFixture.text() -> str`, `canonical(value, *, compact=False)`.

- [ ] **Step 1: Write the failing gate.** In `tests/test_visual_fixtures.py`:

Replace the module docstring's opening

```python
``tests/fixtures/visual/`` holds the eight canned server responses the front-end
screenshot suite renders: six slice payloads at ``resolution=65`` and the two
preset catalogs. They are committed for the same reason
```

with

```python
``tests/fixtures/visual/`` holds the eleven canned server responses the front-end
screenshot suite and the web unit tests render: six slice payloads at
``resolution=65``, three catalogs and two one-dimensional payloads (see
``ONE_D_NAMES``). They are committed for the same reason
```

Replace

```python
CATALOG_NAMES: Final[tuple[str, ...]] = ("catalog-orbitals", "catalog-superposition")
```

with

```python
CATALOG_NAMES: Final[tuple[str, ...]] = (
    "catalog-orbitals",
    "catalog-superposition",
    "catalog-one-d",
)

#: The one-dimensional payloads (contracts file, "Static export, fixtures, BD-1"):
#: solver output, so compared structurally like the slices, and written compactly.
ONE_D_NAMES: Final[tuple[str, ...]] = ("one-d-free-packet-small", "one-d-infinite-well-dx0.25")
```

Replace

```python
    name for name in FIXTURE_NAMES if name not in CATALOG_NAMES
```

with

```python
    name for name in FIXTURE_NAMES if name not in CATALOG_NAMES and name not in ONE_D_NAMES
```

In `test_main_writes_every_declared_fixture_with_unix_line_endings` replace

```python
        assert written == write_visual_fixtures.canonical(
            write_visual_fixtures.fixture_named(name).build()
        ), (
```

with

```python
        assert written == write_visual_fixtures.fixture_named(name).text(), (
```

In `test_the_fixture_directory_holds_exactly_the_declared_set` replace

```python
    assert sorted([*CATALOG_NAMES, *SLICE_NAMES]) == sorted(FIXTURE_NAMES)
    assert not set(CATALOG_NAMES) & set(SLICE_NAMES)
    assert CATALOG_NAMES and SLICE_NAMES, "a gate parametrised over nothing asserts nothing"
```

with

```python
    assert sorted([*CATALOG_NAMES, *SLICE_NAMES, *ONE_D_NAMES]) == sorted(FIXTURE_NAMES)
    assert not set(CATALOG_NAMES) & set(SLICE_NAMES)
    assert not set(ONE_D_NAMES) & (set(CATALOG_NAMES) | set(SLICE_NAMES))
    assert CATALOG_NAMES and SLICE_NAMES and ONE_D_NAMES, (
        "a gate parametrised over nothing asserts nothing"
    )
```

and append at the end of the file:

```python


@pytest.mark.parametrize("name", ONE_D_NAMES)
def test_the_builders_reproduce_the_committed_one_d_payloads(name: str) -> None:
    """The 1D payloads are solver output: exact structure, floats within ``1e-12``."""

    _assert_fixture_is_where_the_script_puts_it(name)
    mismatch = _mismatch(name, write_visual_fixtures.fixture_named(name).text())
    if mismatch is not None:
        pytest.fail(
            f"tests/fixtures/visual/{name}.json is not what the 1D builders produce. Regenerate "
            "with `uv run python scripts/write_visual_fixtures.py` and review the diff.\n"
            f"{mismatch}"
        )


def test_the_one_d_fixtures_are_what_the_routes_serve_and_stay_small() -> None:
    """The catalogue is the route's document; the payloads are routable and under 600 KB."""

    from fastapi.testclient import TestClient

    from quviz.api.app import create_app
    from quviz.lab1d.catalog import experiment, parse_values

    live = TestClient(create_app(mount_frontend=False))
    assert _document_list("catalog-one-d") == live.get("/api/one-d/catalog").json()
    assert parse_values(experiment("free-packet"), {"k": "2", "dx": "0.4"}) == {"k": 2.0, "dx": 0.4}
    stationary = _document("one-d-infinite-well-dx0.25")
    assert len(stationary["levels"]) == 7
    assert [warning["id"] for warning in stationary["warnings"]] == ["resolution"]
    evolution = _document("one-d-free-packet-small")
    assert len(evolution["times_au"]) == 121 and len(evolution["x_bohr"]) == 201
    assert evolution["metadata"]["deliberate_demo"] is None
    assert [warning["id"] for warning in evolution["warnings"]] == ["resolution"]
    size = sum((DIRECTORY / f"{name}.json").stat().st_size for name in ONE_D_NAMES)
    assert size <= 600_000, f"the two 1D payload fixtures hold {size} bytes, above 600 KB"


def _document_list(name: str) -> list[Any]:
    document: list[Any] = json.loads(_committed_text(name))
    return document
```

- [ ] **Step 2: Extend the generator.** In `scripts/write_visual_fixtures.py`:

Replace

```python
**Why these eight.** Six slices and two catalogs, chosen so that between them
they exercise every branch a slice renderer has:
```

with

```python
**Why these eleven.** Six slices, three catalogs and two one-dimensional
payloads. The slices are chosen so that between them they exercise every
branch a slice renderer has:
```

Replace

```python
* the two catalogs, so the preset strip renders the same buttons in the same
  order in every screenshot rather than tracking whatever the route returns
  that day.
```

with

```python
* the two scene catalogs, so the preset strip renders the same buttons in the
  same order in every screenshot rather than tracking whatever the route
  returns that day.
* ``catalog-one-d`` -- ``GET /api/one-d/catalog``, which the 1D controls, the
  static overlay and the request enumerator read in the web unit tests.
* ``one-d-infinite-well-dx0.25`` -- a stationary 1D payload on the coarse grid:
  seven levels, the resolution warning and its deliberate-demo note.
* ``one-d-free-packet-small`` -- a small evolution payload
  (``exp=free-packet&k=2&dx=0.4``, a live-lattice request): 121 frames of 201
  points with a resolution warning and no demo note.

The two 1D payloads are written compactly (no indent): with 121 frames an
indented dump is about 1 MB, and the spec caps the pair at 600 KB. Their
comparison is structural anyway, so the indent bought no readable diff.
```

Replace

```python
from quviz.conventions import BasisKind, PrincipalPlane, SliceObservable
```

with

```python
from quviz.conventions import BasisKind, PrincipalPlane, SliceObservable
from quviz.lab1d.builders import build_evolution, build_stationary, catalog_models
```

Replace the class `VisualFixture`

```python
@dataclass(frozen=True, slots=True)
class VisualFixture:
    """One committed response: the file it lives in, why it exists, how to rebuild it."""

    name: str
    purpose: str
    build: Callable[[], Any]

    @property
    def path(self) -> Path:
        return DIRECTORY / f"{self.name}.json"
```

with

```python
def _one_d_catalog() -> list[dict[str, Any]]:
    """``GET /api/one-d/catalog`` as the JSON document the route serves."""

    return [entry.model_dump(mode="json") for entry in catalog_models()]


def _one_d_stationary() -> BaseModel:
    """The coarse infinite well: seven levels and a deliberate resolution warning."""

    return build_stationary("infinite-well", {"width": 2.0, "dx": 0.25})


def _one_d_evolution() -> BaseModel:
    """A small free packet on the live lattice: 121 frames of 201 display points."""

    return build_evolution("free-packet", {"k": 2.0, "dx": 0.4})


@dataclass(frozen=True, slots=True)
class VisualFixture:
    """One committed response: the file it lives in, why it exists, how to rebuild it."""

    name: str
    purpose: str
    build: Callable[[], Any]
    compact: bool = False

    @property
    def path(self) -> Path:
        return DIRECTORY / f"{self.name}.json"

    def text(self) -> str:
        """The exact text this fixture's file holds."""

        return canonical(self.build(), compact=self.compact)
```

Replace the end of `FIXTURES`

```python
    VisualFixture(
        name="catalog-superposition",
        purpose="the superposition preset strip, likewise pinned",
        build=superposition_catalog,
    ),
)
```

with

```python
    VisualFixture(
        name="catalog-superposition",
        purpose="the superposition preset strip, likewise pinned",
        build=superposition_catalog,
    ),
    VisualFixture(
        name="catalog-one-d",
        purpose="the one-dimensional experiment catalogue the 1D controls and enumerator read",
        build=_one_d_catalog,
    ),
    VisualFixture(
        name="one-d-infinite-well-dx0.25",
        purpose="a stationary 1D payload: seven coarse-grid levels with a resolution warning",
        build=_one_d_stationary,
        compact=True,
    ),
    VisualFixture(
        name="one-d-free-packet-small",
        purpose="a small 1D evolution payload: 121 frames of 201 points (exp=free-packet&k=2&dx=0.4)",
        build=_one_d_evolution,
        compact=True,
    ),
)
```

Replace `def canonical(value: Any) -> str:` with `def canonical(value: Any, *, compact: bool = False) -> str:`, and inside it replace

```python
        indent=2,
        sort_keys=True,
```

with

```python
        indent=None if compact else 2,
        separators=(",", ":") if compact else None,
        sort_keys=True,
```

In `main` replace `        fixture.path.write_text(canonical(fixture.build()), encoding="utf-8", newline="\n")` with `        fixture.path.write_text(fixture.text(), encoding="utf-8", newline="\n")`.

- [ ] **Step 3: Run the gate and see it fail**

Run: `uv run --locked --no-sync pytest tests/test_visual_fixtures.py -q`
Expected: `9 failed, 25 passed` — the three new fixture files do not exist yet (`test_the_builders_reproduce_the_committed_catalog_bytes[catalog-one-d]`, `test_main_writes_every_declared_fixture_with_unix_line_endings`, `test_the_fixture_directory_holds_exactly_the_declared_set`, three `test_no_fixture_carries_a_token_a_strict_json_parser_would_reject[…]`, two `test_the_builders_reproduce_the_committed_one_d_payloads[…]`, `test_the_one_d_fixtures_are_what_the_routes_serve_and_stay_small`).

- [ ] **Step 4: Generate the fixtures**

Run: `uv run --locked python scripts/write_visual_fixtures.py`
Expected: eleven lines; the eight existing files are rewritten byte-identically (`git status --short tests/fixtures/visual` lists only the three new files), and the new ones are `catalog-one-d.json (24143 bytes)`, `one-d-infinite-well-dx0.25.json (13283 bytes)`, `one-d-free-packet-small.json (467692 bytes)` (about those sizes).

- [ ] **Step 5: Run the gate and see it pass**

Run: `uv run --locked --no-sync pytest tests/test_visual_fixtures.py -q`
Expected: `34 passed`.

- [ ] **Step 6: Gate and commit**

```bash
uv run --locked ruff check --fix scripts/write_visual_fixtures.py tests/test_visual_fixtures.py
uv run --locked ruff format scripts/write_visual_fixtures.py tests/test_visual_fixtures.py
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy
uv run --locked --group docs pytest --cov=quviz --cov-report=term-missing -q
git add scripts/write_visual_fixtures.py tests/test_visual_fixtures.py tests/fixtures/visual/catalog-one-d.json tests/fixtures/visual/one-d-infinite-well-dx0.25.json tests/fixtures/visual/one-d-free-packet-small.json
git commit -m "test(fixtures): commit the 1D catalogue and two 1D payload fixtures" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

Expected: clean, all green.

---

### Task B10: BD-1 — the input fingerprint guards `--skip-data`

**Complexity:** integration

**Files:**
- Modify: `scripts/build_pages.py`
- Modify: `tests/test_build_pages.py`
- Modify: `docs/project/status.md` (剩余限制: remove item 7, renumber item 8 → 7)
- Modify: `tests/test_docs_integrity.py` (flip the BD-1 pin)
- Modify: `docs/reference/quality-gates.md` (the orchestration bullet)

**Interfaces:**
- Consumes: nothing from earlier tasks (the script is standard-library only and imports nothing from `quviz`).
- Produces (contract "Static export, fixtures, BD-1"):
  - `INPUTS_FORMAT = "quviz-pages-inputs/1"`; `FINGERPRINT_PATTERNS = ("src/quviz/**/*.py", "web/tools/**/*", "web/src/api/**/*")`, `FINGERPRINT_FILES = ("uv.lock", "web/package-lock.json")`.
  - `input_fingerprint(root: Path) -> str` — SHA-256 of the sorted lines `<posix relpath>\t<sha256 hex>\n` over those files (files that do not exist are skipped).
  - `read_input_fingerprint(data_dir: Path) -> str | None`, `write_input_fingerprint(data_dir: Path, fingerprint: str) -> None` — `build/pages/data/inputs.json` = `{"format": "quviz-pages-inputs/1", "input_fingerprint": "<64 hex>"}`.
  - `prepare_output(layout, skip_data, fingerprint)` (new third parameter): with `skip_data`, after the existing manifest check and **before deleting anything**, refuses with `BuildError("静态数据来自不同的输入（指纹 <recorded or 缺失> ≠ <current>）：请先运行完整构建")`.
  - `build_site` computes the fingerprint first, a full build writes `data/inputs.json` after render and `read_manifest_version`, and both kinds of build write `input_fingerprint` into `build/pages-build.json`.

- [ ] **Step 1: Write the failing tests.** In `tests/test_build_pages.py` add `import hashlib` to the imports (after `from __future__ import annotations`, before `import http.client`). Replace

```python
    (layout.data / "manifest.json").write_text(json.dumps(MANIFEST), encoding="utf-8")


def test_a_full_build_runs_every_step_in_order_and_assembles_the_site(
```

with

```python
    (layout.data / "manifest.json").write_text(json.dumps(MANIFEST), encoding="utf-8")
    build_pages.write_input_fingerprint(layout.data, build_pages.input_fingerprint(layout.root))


def test_a_full_build_runs_every_step_in_order_and_assembles_the_site(
```

Replace

```python
        "data_version": "0123456789abcdef",
    }
    assert f'site_url: "{PAGES_URL}learn/"' in layout.mkdocs_config.read_text(encoding="utf-8")
```

with

```python
        "data_version": "0123456789abcdef",
        "input_fingerprint": build_pages.input_fingerprint(layout.root),
    }
    assert build_pages.read_input_fingerprint(layout.data) == build_pages.input_fingerprint(
        layout.root
    )
    assert f'site_url: "{PAGES_URL}learn/"' in layout.mkdocs_config.read_text(encoding="utf-8")
```

and append at the end of the file:

```python


# --- BD-1: the data must come from the current inputs --------------------------------


def _write_inputs(root: Path) -> Path:
    """A miniature checkout holding one file of each fingerprinted kind and one that is not."""

    files = {
        "src/quviz/a.py": b"A = 1\n",
        "src/quviz/sub/b.py": b"B = 2\n",
        "src/quviz/notes.txt": b"not a module\n",
        "web/tools/static-requests.ts": b"export {}\n",
        "web/tools/fixtures/spec.json": b"{}\n",
        "web/src/api/requests.ts": b"export {}\n",
        "web/src/state/store.ts": b"export {}\n",
        "uv.lock": b"lock\n",
        "web/package-lock.json": b"{}\n",
    }
    for relative, content in files.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    return root / "src/quviz/sub/b.py"


def test_the_input_fingerprint_hashes_sorted_paths_and_contents_of_the_inputs(
    tmp_path: Path,
) -> None:
    module = _write_inputs(tmp_path)
    counted = sorted(
        [
            "src/quviz/a.py",
            "src/quviz/sub/b.py",
            "uv.lock",
            "web/package-lock.json",
            "web/src/api/requests.ts",
            "web/tools/fixtures/spec.json",
            "web/tools/static-requests.ts",
        ]
    )
    lines = "".join(
        f"{relative}\t{hashlib.sha256((tmp_path / relative).read_bytes()).hexdigest()}\n"
        for relative in counted
    )
    expected = hashlib.sha256(lines.encode("utf-8")).hexdigest()
    assert build_pages.input_fingerprint(tmp_path) == expected

    (tmp_path / "src/quviz/notes.txt").write_bytes(b"edited\n")
    (tmp_path / "web/src/state/store.ts").write_bytes(b"edited\n")
    assert build_pages.input_fingerprint(tmp_path) == expected, "only the inputs count"
    module.write_bytes(b"B = 3\n")
    assert build_pages.input_fingerprint(tmp_path) != expected


def test_a_full_build_records_the_fingerprint_and_skip_data_accepts_it_twice(
    tmp_path: Path,
) -> None:
    layout = _layout(tmp_path)
    _write_inputs(layout.root)
    build_pages.build_site(
        layout, build_pages.BuildOptions(PAGES_URL, 3, False), TOOLS, FakeRunner()
    )
    fingerprint = build_pages.input_fingerprint(layout.root)
    assert json.loads((layout.data / "inputs.json").read_text(encoding="utf-8")) == {
        "format": "quviz-pages-inputs/1",
        "input_fingerprint": fingerprint,
    }
    for _ in range(2):
        runner = FakeRunner()
        build_pages.build_site(layout, build_pages.BuildOptions(PAGES_URL, 3, True), TOOLS, runner)
        assert runner.calls == _expected_commands(layout, 3)[3:]
        build_info = json.loads(layout.build_info.read_text(encoding="utf-8"))
        assert build_info["input_fingerprint"] == fingerprint


def test_skip_data_refuses_data_rendered_from_other_inputs_before_deleting_anything(
    tmp_path: Path,
) -> None:
    layout = _layout(tmp_path)
    module = _write_inputs(layout.root)
    build_pages.build_site(
        layout, build_pages.BuildOptions(PAGES_URL, 3, False), TOOLS, FakeRunner()
    )
    recorded = build_pages.input_fingerprint(layout.root)
    module.write_bytes(b"B = 4\n")
    runner = FakeRunner()
    with pytest.raises(build_pages.BuildError, match="静态数据来自不同的输入") as refused:
        build_pages.build_site(layout, build_pages.BuildOptions(PAGES_URL, 3, True), TOOLS, runner)
    assert recorded in str(refused.value)
    assert build_pages.input_fingerprint(layout.root) in str(refused.value)
    assert "请先运行完整构建" in str(refused.value)
    assert runner.calls == []
    assert (layout.pages / "index.html").is_file(), "a refusal must not delete the previous site"
    assert layout.build_info.is_file()


def test_skip_data_refuses_data_that_records_no_fingerprint(tmp_path: Path) -> None:
    layout = _layout(tmp_path)
    _write_previous_data(layout)
    (layout.data / "inputs.json").unlink()
    with pytest.raises(build_pages.BuildError, match="指纹 缺失"):
        build_pages.build_site(
            layout, build_pages.BuildOptions(PAGES_URL, 3, True), TOOLS, FakeRunner()
        )


class _FailingLabBuild(FakeRunner):
    def __call__(self, label: str, argv: Sequence[str], cwd: Path) -> None:
        if "build:pages" in argv:
            self.calls.append((list(argv), cwd))
            raise build_pages.BuildError("step 'build the lab' failed with exit code 2")
        super().__call__(label, argv, cwd)


def test_a_skip_data_build_that_fails_leaves_a_fingerprint_the_next_one_can_compare(
    tmp_path: Path,
) -> None:
    layout = _layout(tmp_path)
    _write_inputs(layout.root)
    build_pages.build_site(
        layout, build_pages.BuildOptions(PAGES_URL, 3, False), TOOLS, FakeRunner()
    )
    with pytest.raises(build_pages.BuildError, match="exit code 2"):
        build_pages.build_site(
            layout, build_pages.BuildOptions(PAGES_URL, 3, True), TOOLS, _FailingLabBuild()
        )
    assert not layout.build_info.exists()
    runner = FakeRunner()
    build_pages.build_site(layout, build_pages.BuildOptions(PAGES_URL, 3, True), TOOLS, runner)
    assert runner.calls == _expected_commands(layout, 3)[3:]
```

In `tests/test_docs_integrity.py` replace

```python
    # BD-1 and the preview server's case-insensitive paths stay open follow-ups.
    assert "输入指纹" in remaining
    assert "大小写" in remaining
```

with

```python
    # BD-1 is closed: build_pages.py records the input fingerprint in data/inputs.json
    # and --skip-data refuses stale data. The preview server's case-insensitive paths
    # stay an open follow-up.
    assert "输入指纹" not in remaining
    assert "大小写" in remaining
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run --locked --no-sync pytest tests/test_build_pages.py tests/test_docs_integrity.py -q`
Expected: `7 failed` — in `test_build_pages.py` (`6 failed, 72 passed`): `test_a_full_build_runs_every_step_in_order_and_assembles_the_site`, `test_skip_data_keeps_the_previous_data_and_runs_only_the_site_steps`, `test_the_input_fingerprint_hashes_sorted_paths_and_contents_of_the_inputs`, `test_a_full_build_records_the_fingerprint_and_skip_data_accepts_it_twice`, `test_skip_data_refuses_data_rendered_from_other_inputs_before_deleting_anything`, `test_skip_data_refuses_data_that_records_no_fingerprint` (`AttributeError: module 'build_pages' has no attribute 'write_input_fingerprint'` / `input_fingerprint`); in `test_docs_integrity.py`: `test_status_names_the_checkpoint_the_roadmap_names_and_records_open_follow_ups` (`assert '输入指纹' not in remaining`). `test_a_skip_data_build_that_fails_leaves_a_fingerprint_the_next_one_can_compare` already passes today (there is no check yet); it exists to reject the design the spec review refuted — a fingerprint kept only in `build/pages-build.json`, which every build deletes first.

- [ ] **Step 3: Implement.** In `scripts/build_pages.py` add `import hashlib` after `import contextlib`. Replace

```python
BUILD_INFO_FORMAT = "quviz-pages-build/1"
MANIFEST_FORMAT = "quviz-static/1"
```

with

```python
BUILD_INFO_FORMAT = "quviz-pages-build/1"
MANIFEST_FORMAT = "quviz-static/1"
INPUTS_FORMAT = "quviz-pages-inputs/1"
#: Everything that decides what build/pages/data/ answers (spec D25): every quviz
#: module, the request enumerator, the web request layer and both lockfiles.
FINGERPRINT_PATTERNS = ("src/quviz/**/*.py", "web/tools/**/*", "web/src/api/**/*")
FINGERPRINT_FILES = ("uv.lock", "web/package-lock.json")
_FINGERPRINT = re.compile(r"[0-9a-f]{64}")
```

Replace

```python
def prepare_output(layout: Layout, skip_data: bool) -> None:
    """Start from an empty site; with ``skip_data`` keep only the previous ``data/``."""

    manifest = layout.data / "manifest.json"
    if skip_data:
        if not manifest.is_file():
            raise BuildError(
                f"--skip-data reuses the data of a previous full build, but {manifest} does "
                "not exist; run once without --skip-data"
            )
        for child in layout.pages.iterdir():
```

with

```python
def input_fingerprint(root: Path) -> str:
    """SHA-256 of the sorted ``<posix relpath> TAB <sha256 hex> LF`` lines of every input."""

    paths = {path for pattern in FINGERPRINT_PATTERNS for path in root.glob(pattern)}
    paths.update(root / name for name in FINGERPRINT_FILES)
    lines = sorted(
        f"{path.relative_to(root).as_posix()}\t{hashlib.sha256(path.read_bytes()).hexdigest()}\n"
        for path in paths
        if path.is_file()
    )
    return hashlib.sha256("".join(lines).encode("utf-8")).hexdigest()


def read_input_fingerprint(data_dir: Path) -> str | None:
    """The fingerprint a full build recorded in ``data/inputs.json``, or None."""

    path = data_dir / "inputs.json"
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(document, dict) or document.get("format") != INPUTS_FORMAT:
        return None
    fingerprint = document.get("input_fingerprint")
    if not isinstance(fingerprint, str) or _FINGERPRINT.fullmatch(fingerprint) is None:
        return None
    return fingerprint


def write_input_fingerprint(data_dir: Path, fingerprint: str) -> None:
    """Record which inputs rendered ``data/``; ``--skip-data`` keeps the file."""

    document = {"format": INPUTS_FORMAT, "input_fingerprint": fingerprint}
    (data_dir / "inputs.json").write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")


def prepare_output(layout: Layout, skip_data: bool, fingerprint: str) -> None:
    """Start from an empty site; with ``skip_data`` keep only the previous ``data/``.

    ``--skip-data`` first proves the kept data was rendered from the current
    inputs: it compares ``fingerprint`` with the one the full build recorded
    and refuses before deleting anything when they differ or none was recorded.
    """

    manifest = layout.data / "manifest.json"
    if skip_data:
        if not manifest.is_file():
            raise BuildError(
                f"--skip-data reuses the data of a previous full build, but {manifest} does "
                "not exist; run once without --skip-data"
            )
        recorded = read_input_fingerprint(layout.data)
        if recorded != fingerprint:
            raise BuildError(
                f"静态数据来自不同的输入（指纹 {recorded or '缺失'} ≠ {fingerprint}）：请先运行完整构建"  # noqa: RUF001
            )
        for child in layout.pages.iterdir():
```

Replace

```python
    site_url = normalize_site_url(options.site_url)
    prepare_output(layout, options.skip_data)
```

with

```python
    site_url = normalize_site_url(options.site_url)
    fingerprint = input_fingerprint(layout.root)
    prepare_output(layout, options.skip_data, fingerprint)
```

Replace

```python
    data_version = read_manifest_version(layout.data)
```

with

```python
    data_version = read_manifest_version(layout.data)
    if not options.skip_data:
        write_input_fingerprint(layout.data, fingerprint)
```

and replace

```python
                "data_version": data_version,
            },
```

with

```python
                "data_version": data_version,
                "input_fingerprint": fingerprint,
            },
```

- [ ] **Step 4: Close the ledger entries.** In `docs/project/status.md`, section `## 剩余限制`, delete the whole item that begins `7. \`build_pages.py --skip-data\`（因而 \`npm run test:pages\`）接受任何一次早先构建留下的 \`build/pages/data\`` (one line, ending `先做一次完整构建；`) and renumber the next item from `8. 预览服务器在 Windows 上` to `7. 预览服务器在 Windows 上`. In `docs/reference/quality-gates.md`, section `## 静态教材站与发布`, replace

```markdown
`--skip-data` 复用上次数据，缺少 `manifest.json` 时在任何步骤之前失败；导出器写出其他格式的 manifest 时停在构建实验室之前。
```

with

```markdown
`--skip-data` 复用上次数据，缺少 `manifest.json` 时在任何步骤之前失败。完整构建把输入指纹（`src/quviz/**/*.py`、`web/tools/**`、`web/src/api/**`、`uv.lock`、`web/package-lock.json` 的排序后“相对路径 + SHA-256”行再取 SHA-256）写入 `build/pages/data/inputs.json`，两种构建都把它写进 `build/pages-build.json`；`--skip-data` 在删除任何东西之前重算指纹，与记录不符或没有记录即拒绝，所以改了会改变预计算答案的输入却只跑 `--skip-data` 不会在旧数据上变绿；连续两次 `--skip-data`、以及一次在 `build:pages` 失败的 `--skip-data` 之后，指纹仍可比对；导出器写出其他格式的 manifest 时停在构建实验室之前。
```

- [ ] **Step 5: Run them and see them pass**

Run: `uv run --locked --no-sync pytest tests/test_build_pages.py tests/test_docs_integrity.py tests/test_pages_workflow.py -q`
Expected: `129 passed` (78 + 26 + 25).

- [ ] **Step 6: Gate and commit**

```bash
uv run --locked ruff check --fix scripts/build_pages.py tests/test_build_pages.py tests/test_docs_integrity.py
uv run --locked ruff format scripts/build_pages.py tests/test_build_pages.py tests/test_docs_integrity.py
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy
uv run --locked --group docs pytest --cov=quviz --cov-report=term-missing -q
uv run --locked --group docs mkdocs build --strict
git add scripts/build_pages.py tests/test_build_pages.py tests/test_docs_integrity.py docs/project/status.md docs/reference/quality-gates.md
git commit -m "fix(pages): refuse --skip-data on data rendered from other inputs (BD-1)" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

Expected: clean, all green. The real `build_pages.py` full build (Part F) is the first run that writes `build/pages/data/inputs.json`; until then an old `build/pages/data/` makes `--skip-data` refuse with `指纹 缺失`, which is the intended behaviour.

---

## Re-derived spec §6 numbers (for Part E's captions and registry)

Every value below comes from the builders at the catalogue settings (prototype run, 2026-09-26). The metric or series id is the one a caption registry entry should point at; "ref" is the metric's `reference`.

| experiment and setting | quantity (id) | value |
|---|---|---|
| infinite-well width 2, Δx 0.25 … 0.015625 | ground-level relative error (`energy`: `error / reference`) | −1.2785e-2, −3.2086e-3, −8.0293e-4, −2.0078e-4, −5.0198e-5 |
| infinite-well Δx 0.25 | levels; E₄ (`energy`, ref); E₇; ceiling (`spectrum_ceiling`) | 7 levels; 16.000000 (19.739209); 30.782073 (60.451327); 32 |
| infinite-well, every Δx | discrete-spectrum relative difference (trust `discrete_spectrum`) | ≤ 8.6e-14 |
| harmonic box 3, Δx 0.4, n = 3 | `actual_error`, `grid_estimate`, `box_estimate` | −1.2302e-3, −0.16631, +0.16379 (sum − actual = −1.29e-3) |
| harmonic box 3, Δx 0.4, n = 0…7 | \|grid + box − actual\| | ≤ 1.3e-3 for n ≤ 3, ≤ 1.43e-2 for n ≤ 7 |
| harmonic box 10, Δx 0.02 | `observed_order`, all 12 levels | 2.000 (to 3 decimals) |
| harmonic box 10, Δx 0.02 | `forbidden_probability` n = 0, 1, 2 (ref) | 0.15732 (0.15730 = erfc 1), 0.11160 (0.11161), 0.09507 (0.09507) |
| finite-well V₀ 10, box 8 | bound `energy` (ref) | −9.180244 (−9.180260), −6.779036 (−6.779060), −3.054300 (−3.054234) |
| finite-well V₀ 10, box 8 | `actual_error` | +1.553e-5, +2.430e-5, −6.673e-5 (sign flips, spec PED-17) |
| finite-well V₀ 10, box 8 | `forbidden_probability` (ref); `decay_length` | 0.01551 (0.01551), 0.06880 (0.06879), 0.20008 (0.20008); 0.2334, 0.2716, 0.4046 bohr |
| finite-well V₀ 10, box 8 | `observed_order`; `point_order`; point-sampled E₀ error | 2.000; 0.997, 0.995, 0.993; +3.31e-3 |
| finite-well V₀ 0.5, box 8 / box 32 | ground `energy`; `forbidden_probability` | −0.226852 / −0.226876 (exact −0.226877); 0.32609 / 0.32639 |
| finite-well V₀ 20, box 8 / box 32 | top bound `energy` (exact −0.027417) | −0.023730 (box flag) / −0.027728 |
| double-well V₀ 10, b 0.5 / 1 / 1.5 | `delta_e` value (ref) | 0.334939 (0.3349295), 0.0471069 (0.0471037), 0.0066174 (0.0066167); ref ratios 7.110, 7.119 |
| ring, complex basis | `current` m = +1, +2, +3 (relative error vs m/2π) | 0.158899, 0.316269, 0.470592 (−0.161 %, −0.641 %, −1.439 %) |
| well-superposition 1-2 | `mean_x_amplitude` value (ref = discrete dipole); ⟨x⟩(0) (`mean_x` frame 0); `beat_period` (ref) | 0.360252 (0.360253 = 32/9π² to 1e-5); −0.360253; 1.69776 (1.69765) |
| well-superposition 1 / 1-2 / 1-3 | `continuity_residual_max` | 7.4e-12 / 1.7e-12 / 6.1e-13 |
| free-packet k 2, Δx 0.2 / 0.1 / 0.05 | `mean_x_final` (ref 14) | **13.336 / 13.833 / 13.958** (the spec's 13.335 / 13.832 were measured before the E_ref shift) |
| free-packet k 4, Δx 0.2 / 0.1 / 0.05 | `first_edge_frame` (t); `group_velocity` | 95 / 85 / 82 (9.5 / 8.5 / 8.2); 3.587 / 3.894 / 3.973 |
| free-packet k 2, all Δx | `edge_probability_max` | ≤ 3.93e-10 |
| ring-packet k 2 / 4 | `mean_x_final` (circular); `density_error_max`; σₓ(12) | 14.000 / 38.000; ≤ 2e-14; 3.6056 = √13 |
| coherent-state CN, 1 / 10 substeps | `mean_x_max_deviation`; `mean_x_final` | 0.4151 / 0.0067; 2.8883 / 3.0000 |
| coherent-state split, 1 / 10 substeps | `energy_change_max` (Ha); `energy_drift_max` (relative); `mean_x_max_deviation` | 1.2335e-2 / 1.2337e-4; 2.467e-3 / 2.467e-5; 0.0151 / 1.51e-4 (ratio 99.99) |
| barrier V₀ 1, (E₀, w) = (0.5, 0.5), (0.5, 1), (0.5, 2) | `p_right_final` / `transmission_mean` / `transmission_plane_wave` | 0.78257 / 0.78261 / 0.78645; 0.41974 / 0.41976 / 0.41997; 0.07597 / 0.07597 / 0.07065 |
| barrier (1, 0.5), (1, 1), (1, 2) | same | 0.88749 / 0.88742 / 0.88889; 0.66459 / 0.66447 / 0.66667; 0.34695 / 0.34702 / 0.33333 |
| barrier (2, 0.5), (2, 1), (2, 2) | same | 0.94953 / 0.94943 / 0.94989; 0.88938 / 0.88923 / 0.89130; 0.97370 / 0.97381 / 0.98828 |
| barrier, all nine | max \|P_T − T̄\|; `flux_identity` | 1.466e-4 at (2, 1); ≤ 4.6e-13 |
| double-well-tunnelling b 0.5 | `p_right` frame 0, max, frame 120 | 0.00678, **0.99316**, **0.16757** (spec: 0.9931, 0.1675) |
| double-well-tunnelling b 1.0 / 1.5 | `p_right` frame 120 | 0.65394 / 0.01752 |
| double-well-tunnelling b 0.5 / 1 / 1.5 | `tunnelling_period` (ref) | 18.759 (18.760), 133.38 (133.39), 949.49 (949.60) |
| double-well-tunnelling b 0.5 | max \|P_R − two-level formula\| | 1.2e-6 |
| static workloads | largest stationary; largest Crank–Nicolson | finite-well box 32: 268,791 interior points (67 % of 400,000); double-well-tunnelling: 3,199 × 4,080 = 13,051,920 point-steps (52 % of 25,000,000) |

## Contract questions

Each item is planned against `design/plans/2026-09-26-contracts.md` as written unless it says otherwise; the proposed amendment is what this plan would like the contracts file to record.

1. **Python class names for the payload sub-models.** The contract names JSON shapes (`Warning`, `Metric`, `Series`, `OneDMetadata`, `LevelResult`, the three payloads). A pydantic class called `Warning` would shadow Python's built-in exception, so the class is `OneDWarning` (OpenAPI component `OneDWarning`); the JSON shape `{id, text}` is unchanged. The other sub-models are `OneDParameterValue`, `OneDParameter`, `OneDDeliberateDemo`, `OneDUnits`, `OneDWalls`, `OneDDeliberateDemoNote`, `OneDPotentialKnots`, `OneDPointSampling`, `OneDConvergence`, `OneDBoxEstimate`, `OneDEvolutionMetadata`. **Amendment:** list these component names in "Payload JSON" so Part D's runtime validator can reference `components['schemas'][…]` by name.
2. **Three live-lattice tightenings** (the contract allows "may only tighten"): `infinite-well.width` [1, 20] (not 0.5 — one interior point at Δx 0.25), `harmonic-oscillator.box` [3, 20] (not 2 — 9 interior points for 12 levels at Δx 0.4), `finite-well.box` [4, 47] (not 64 — at Δx 0.005 box 48 needs 403,191 > 400,000 interior points). **Amendment:** update the contract's lattice table.
3. **Stationary workload counts every solve, the base solve included.** The contract's parenthesis lists the ladder, the 2X ladder and the point ladder; the builders also solve the base grid for the eigenvectors, so the guard counts it (the largest static combination is 268,791, not the spec's "about 2.56 × 10⁵"). **Amendment:** "Σ interior points of every tridiagonal solve (base, ladder, 2X ladder, point ladder)".
4. **Metric, series and headline ids per experiment are a cross-part name set** that Parts C/D (headline rendering) and E (caption registry, `PART_II_FIGURE_NUMBERS`) consume, but the contract does not list them. They are fixed in Task B1 (`headline_metric_ids`) and Tasks B3/B4 (ids listed in their Interfaces). **Amendment:** add a "Metric and series ids" table copied from Tasks B3/B4 and the catalogue's `headline_metric_ids`.
5. **Level count per combination.** `Experiment.level_count` is `None` for `finite-well` (bound count + 3 depends on depth and half-width) and 8 for `infinite-well` although Δx 0.25 exports 7. Part E's deep-link validator needs "level < the level count exported for that combination". **Amendment:** name `quviz.lab1d.catalog.level_count_for(exp, values) -> int | None` as the function the validator calls.
6. **Numbers that differ from spec §6** (details in the table above): free-packet ⟨x⟩(12) is 13.336 / 13.833 / 13.958 after the E_ref shift; the ring current's relative differences are −0.161 % / −0.641 % / −1.439 % (the spec's "−0.08 %" for m = 1 is the relative error of the **energy**, not of the current); double-well-tunnelling b 0.5 gives max P_R 0.99316 and P_R(40) 0.16757 (4-decimal captions: 0.9932, 0.1676); the finite-well V₀ 0.5 numbers −0.22688 / 0.32639 hold at box 32 only (box 8 is the deliberate box demo: −0.226852, 0.32609); the well-superposition amplitude metric's **value** is 0.360252 while its reference (the discrete dipole element, equal to 32/9π² within 1e-5) is 0.360253. **Amendment:** Part E quotes these values.
7. **`near_degenerate` is in the warning enum but no builder emits it.** The spec's only rule for near degeneracy is the 1e-8 Ha refusal (a 422 from Part A's solver), and it defines no warning threshold. The live-lattice corner `double-well depth=30 sep=3` (gap 6.6e-10 Ha) answers that 422; the lattice is kept because the refusal is itself the D6 teaching point, and Task B5 pins it. **Amendment:** either define a warning level or drop the id from the enum.
8. **"`catalog-one-d.json`, byte-identical to `/api/one-d/catalog`".** `CATALOG_NAMES` fixtures are byte-gated against `canonical()` (sorted keys, indent 2), not against the wire bytes, so the committed file is the canonical dump of the route's JSON document; a test asserts `json.loads(file) == GET /api/one-d/catalog`. The two `ONE_D_NAMES` payload fixtures are written compactly (the indented free-packet dump is about 1 MB, over the 600 KB cap). **Amendment:** "byte-identical (canonical dump) to the route's JSON document".
9. **`convergence.point_sampling.observed_order`** may hold `null` (an order the gate did not measure), like `convergence.observed_order`; the contract writes `[k]` without "null allowed".
10. **Unit strings beyond the contract's list:** `"(hbar/hartree)^-1"` for the ring current, `"bohr/(hbar/hartree)"` for the group velocity; ω is labelled `"hartree"` (ħω). **Amendment:** add the two strings.
11. **Periodic ⟨x⟩ and σₓ.** On periodic grids the builders compute circular statistics from `EvolutionResult.psi` (the display grid covers every node for both periodic experiments), so the ring packet's centroid is continuous across the seam; Part A's `mean_x`/`sigma_x` are used on Dirichlet grids only. The contract does not say what `EvolutionResult.e_ref` is for `split_operator`; the payload reports whatever Part A returns (the stand-in returned 0.0) and no Part B test pins it. **Amendment:** state both.
12. **`potential_knots` is `null`** for every potential without an edge (harmonic oscillator, flat infinite well, ring), not only for "smooth" potentials.

## Self-review

- **Spec coverage.** §4.2 catalogue → B1, B6; models → B2; builders → B3, B4; routes, guard, 422 table, “九类”, `_SLOW_ROUTES`, OpenAPI chain, `api.md` → B5, B8; §4.3 spec `/2`, web parser, `plan` → B8; fixtures → B9; BD-1 → B10; §4.6 `physics-api.md`, module set, `scene-contract.md` → B7; §5 payload rules → B2–B4; §6 constants, lattices, verdict rules, deliberate demos → B1, B3, B4, B6; §7 item 6 → B1–B6, item 7 (spec `/2`, `plan`, two 1D keys at workers 1 and 2, BD-1 three regressions, fixtures) → B8–B10. The enumerator (1292 keys), all web wiring and the textbook registry belong to Parts D and E.
- **Placeholders.** None: every code step carries the code that was run; generated files are produced by the named command.
- **Type consistency.** Names used across tasks: `build_stationary`, `build_evolution`, `stationary_workload`, `evolution_workload`, `EvolutionWorkload`, `catalog_models`, `level_count_for`, `deliberate_demo_for`, `combination_key`, `spell`, `QUERY_PARAMETERS`, `enforce_workload`, the four limit constants, `OneDCatalogSpec`, `ONE_D_CATALOG_ROUTE`, `ONE_D_CATALOG_FILE`, `input_fingerprint`, `read_input_fingerprint`, `write_input_fingerprint`, `one_d_payload` — each defined once and used with the same signature.
- **Review Focus.** Each of the five lines has its test in the owning task (B5, B1/B5, B6, B2, B10).
