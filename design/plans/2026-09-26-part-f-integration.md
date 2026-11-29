# Part F — M2 Integration and Release Preparation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Merge the web-wiring branch (Part D) and the textbook branch (Part E) into `feat/m2-1d-lab`, bind the two cross-part facts only the merged tree can check (the lab guide's chapter list against the MkDocs nav, and the textbook deep-link validator against `urlState.ts`), prove the one-dimensional lab end to end through a full Pages build and the three browser gates (Pages e2e, live full stack, Docker pixel gate with one new 1D baseline), and record the milestone (ADR-0006, status, roadmap, README, CONTRIBUTING, development guide) with the measured results of the local final check.

**Architecture:** Part F adds no runtime module, npm script, web script, Playwright spec file, workflow step or dependency. Every change is either a merge, one existing constant (`TEXTBOOK_CHAPTERS`), tests inside the existing single-spec browser suites and their closed manifests (`assert-pages-run.mjs`, `assert-visual-run.mjs` and their vitest mirrors), a visual-harness fixture mapping, one PNG baseline, or documentation. The browser tests only read hooks Part C/D publish in the contract (`[data-lab1d-stage][data-scene-ready]`, `[data-view]`, `[data-headline]`, `[data-lab1d-warning]`, …) and the static manifest's own keys, so each assertion is about the product rather than about F's guesses.

**Tech Stack:** pytest (Python 3.12, ruff, mypy strict), vitest 3 (jsdom), Playwright 1.62.1 (Pages and full-stack suites on Windows, visual suite only inside the digest-pinned `mcr.microsoft.com/playwright:v1.62.1-noble` container through `scripts/visual-docker.ps1`), MkDocs Material (`--strict`), PowerShell 7 (`scripts/check.ps1`), Git Bash, Docker Desktop, portable Node 22.22.2.

**Spec:** `design/specs/2026-09-26-m2-1d-lab-design.md` (§1 success criteria 3–5, §3 D16/D17/D19/D20/D25, §4.5 last bullet of 同时修改的既有内容, §4.6, §7 Pages e2e / fullstack / 视觉 / 本地最终检查, §9 第三轮) and the binding contracts `design/plans/2026-09-26-contracts.md` (Part F row; "D produces" hooks and deep-link grammar; "E produces"; "B produces" static export, fixtures and BD-1; "Shared commands").

## Global Constraints

- **Where F runs.** Round 3, after Parts D and E are complete (contracts "Execution"). F runs in the **main checkout** `C:\Users\SchrodingerFeiFei\Documents\GitHub\QuViz` on branch `feat/m2-1d-lab`, tasks strictly in order F1 → F7: the browser gates need that checkout's `build/` directory and Docker bind mount. Every command below is written relative to the repository root; if an executor hands a task a worktree instead, the same commands work there, but F2's full build must then be run in that worktree before F3.
- F may assume every "Produces" item of A–E exactly as the contracts file names it. A contract detail F needs that the file does not state is listed under "Contract questions" at the end, with the assumption each task makes and the evidence grep that checks it before any test is written.
- **Never** `git push`, merge into `master`, publish, enable anything on GitHub or delete a branch. Those are listed in F7 for the user.
- CLAUDE.md is binding:
  - debug by reproducing and finding the root cause before changing anything; never stack guesses;
  - claim nothing as fixed or passing without having run the command and seen its output;
  - before every commit that changes Python or anything Python tests read (`tests/`, `docs/`, `README.md`, `CONTRIBUTING.md`): `uv run --locked --group docs pytest --cov=quviz --cov-report=term-missing -q` (coverage ≥ 85 %, 0 skipped); before every commit that changes `web/`: `npm --prefix web run test` and `npm --prefix web run typecheck`; interface or rendering changes also run `test:fullstack` / `test:pages` / the Docker visual gate, which F3–F5 do as their deliverable;
  - tests never skip, `xfail_strict` holds, and nothing is weakened to pass a gate (`tests/conftest.py`, `web/src/guards.test.ts`).
- **Node.** Every `node`/`npm`/`npx` command is prefixed with `export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && ` (the host's Node 24.14.1 fails `engine-strict`). Single vitest files run from `web/`: `export PATH="…:$PATH" && cd web && npm exec --no -- vitest run <spec>`. Never run `npm ci`/`npm install` on the host outside that prefix, and add no npm or Python dependency.
- **Frozen structure (latches F must not trip):**
  - no new file under `web/scripts/` (`tests/test_check_script.py` `WEB_SCRIPTS`), no new npm script, no edit to the `test`, `test:pages`, `test:fullstack`, `test:visual` strings;
  - no new Playwright spec file or directory (`assert-pages-run.mjs`, `assert-fullstack-run.mjs`, `assert-visual-run.mjs` inventories; `web/src/guards.test.ts` suites; `web/tsconfig.e2e.json`); the fullstack suite keeps its one title;
  - no new `web/src` runtime module (`web/coverage-scope.json` is untouched);
  - no edit under `.github/` (the `node-version` counts in `tests/test_declared_versions.py` and the eight `pages.yml` steps in `tests/test_pages_workflow.py`), no new `scripts/check.ps1` step;
  - `docs/project/status.md` keeps the phrase `三个 Playwright 入口` and `` `assert-pages-run` ``.
- **Locate every edit by the quoted content, never by line number.** Line numbers in this plan were read on `3e7524a`; Parts A–E have moved most of them. If a quoted anchor is not found exactly once, stop and find out which part changed it before editing.
- Python strings must not contain fullwidth `，：（）；` without `# noqa: RUF001` (ruff `RUF`); the existing checkpoint pins already carry it.
- Long operations (`check.ps1` ≈ 5–6 min, the full build ≈ 2–3 min, `test:pages` ≈ 3 min, the Docker gate several minutes) run in the background with output to a log file; wait for the completion line, never for a fixed time.
- Commits: conventional style; every message ends with a blank line and `Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo`.

## Review Focus

1. **A 1D deep link to a live-lattice value the static catalogue skipped** (for example `width=3` for the infinite well on Pages). A reasonable reader expects the state to stay in the address bar and the lab to say 「静态教材版未预计算这一组合。…」 followed by 「最近的预计算组合：…」, fetching nothing, rather than a blank stage, a console error or a silent snap back to `width=2`. Pinned by F3's second new Pages test.
2. **Cross-workbench requests.** A 1D page must not load 3D catalogues or 3D scene data, and a 3D page must not load 1D data (D16/D17) — in the static site, against the live server, and in the visual harness. Pinned by F3 (existing opening test gains a no-1D assertion; the first new test asserts the 1D catalogue exactly once and no 3D key), F4 (per-load request ledger) and F5 (`ledger.declined` empty, `served` exactly the two 1D fixtures).
3. **Textbook embeds at the real iframe size** (measured while planning: 686 × 428 px on a 1280 px window). Every decimal number a Part II caption prints must be readable on the embedded stage, no headline number may sit under the embed chrome, and the deliberately under-resolved `free-packet k=4 dx=0.2` figure must show its warning strip. Pinned by F3's figure test.
4. **Deep-link spelling.** Overlays written as `ov=ref%2Cturning`, keys in the lab's order, `frame` only while paused and only when ≠ 0, a level change that adds no history entry, and a 1D hash that survives reload. Pinned by F3's second and third new Pages tests.
5. **Stale precomputed data.** `test:pages` serves the data of the last full build; after anything under the fingerprint inputs changes it must follow a new full build, and `--skip-data` must accept data the full build just wrote (BD-1). Pinned by F2 (verification script + a `--skip-data` run right after the full build) and by the order of F7.

---

## File Structure

| File | Task | Change |
|---|---|---|
| (merge) `feat/m2-part-d`, `feat/m2-part-e` → `feat/m2-1d-lab` | F1 | two `--no-ff` merges |
| `web/src/components/GuideDialog.tsx` | F1 | `TEXTBOOK_CHAPTERS` + 7 Part II entries, doc comment |
| `web/src/components/GuideDialog.test.tsx` | F1 | 21-path list; new test binding the list to the `mkdocs.yml` 教材 nav |
| `tests/test_textbook.py` | F1 | new tests reading `KEY_ORDER` / `LAB1D_FIXED_KEYS` out of `web/src/state/urlState.ts` and holding `deep_link_problems` to them, with a negative control |
| `web/pages-e2e/site.spec.ts` | F3 | 1D helpers; D17 assertion in the opening test; textbook page count 15 → 22; 4 new tests |
| `web/scripts/assert-pages-run.mjs`, `web/src/pagesGate.test.ts` | F3 | `REQUIRED_PAGES_TESTS` / `REVIEWED_TITLES` 9 → 13 titles |
| `docs/reference/quality-gates.md` | F3, F4, F5 | Pages count and coverage list; fullstack journey; visual baselines and required-title counts |
| `docs/getting-started/development.md` | F3, F5 | Pages count; visual baseline count |
| `docs/project/status.md` | F3, F4, F5, F6, F7 | ledger counts; M2 checkpoint section; capability rows; remaining limits; measured table |
| `web/fullstack-e2e/app.spec.ts` | F4 | 1D live loads inside the one existing test |
| `tests/test_check_script.py` | F4 | four more literal browser-contract pins for `app.spec.ts` |
| `web/e2e/fixtures.ts` | F5 | answers for `/api/one-d/catalog` and the stationary fixture |
| `web/e2e/slice.spec.ts` | F5 | header comments; `openLab1d`; one new required 1D title |
| `web/e2e/__screenshots__/slice.spec.ts/lab1d-infinite-well-levels.png` | F5 | new baseline (Docker, human-checked) |
| `web/scripts/assert-visual-run.mjs`, `web/src/visualGate.test.ts` | F5 | required title 8 → 9, one more AST-pinned screenshot, its mutation row |
| `README.md` | F5, F6 | visual wording; M2 capability wording, project tree, site bullets |
| `docs/adr/0006-one-dimensional-lab.md` (new), `docs/adr/index.md`, `mkdocs.yml` (决策记录 nav) | F6 | ADR-0006 |
| `docs/project/roadmap.md`, `CONTRIBUTING.md`, `tests/test_docs_integrity.py` | F6 | checkpoint strings and their pins; M2 done; 提交前 1D triggers |
| `docs/index.md`, `docs/references/source-map.md` | F6 | verify Part E's edits; fallback text only if E left the M2-stale sentence |

### Latch ledger (every latch the maps list, and who handles it)

| Latch | Where | Handled by |
|---|---|---|
| Pages closed title manifest | `assert-pages-run.mjs` `REQUIRED_PAGES_TESTS`, `pagesGate.test.ts` `REVIEWED_TITLES` | F3 (same commit, 13 titles) |
| Pages spec inventory = `site.spec.ts` only | `assert-pages-run.mjs`, `guards.test.ts`, `pagesGate.test.ts` | F3 adds tests, no files |
| Built textbook page count | `site.spec.ts` `toBe(15)` | F3 → 22 |
| Prose "9" Pages tests | `quality-gates.md` (coverage list + audit), `development.md`, `status.md` ledger row | F3 |
| Fullstack: one spec, one title | `assert-fullstack-run.mjs`, `fullstackGate.test.ts` | F4 keeps the title |
| Fullstack literal pins | `tests/test_check_script.py::test_fullstack_browser_gate_also_starts_and_exercises_mkdocs` | F4 keeps all 13, adds 4 |
| Visual required titles + AST screenshot manifest | `assert-visual-run.mjs`, `visualGate.test.ts` | F5 (8 → 9 titles, +1 screenshot, +1 mutation row) |
| Visual spec inventory = slice + webgl | `assert-visual-run.mjs`, `visualGate.test.ts`, `guards.test.ts` | F5 adds a test, no file |
| Existing baselines unchanged | `web/e2e/__screenshots__/` | F5 (`git status` shows only the new PNG) |
| Visual prose ("五张", "8 个", "7 条") | `quality-gates.md`, `development.md`, `README.md`, `status.md` | F5 |
| Lab guide chapter list | `GuideDialog.test.tsx` | F1 (+ nav binding) |
| Deep-link grammar mirror (comment only today) | `tests/test_textbook.py` vs `web/src/state/urlState.ts` | F1 (new test) |
| Checkpoint strings | `tests/test_docs_integrity.py::test_status_names_the_checkpoint_the_roadmap_names_and_records_open_follow_ups` | F6 |
| `三个 Playwright 入口`, `` `assert-pages-run` `` | same test | F6/F7 keep |
| ADR index + nav order | `tests/test_mkdocs_system.py::test_every_adr_is_indexed_and_listed_under_decision_records` | F6 |
| 提交前 trigger words | `tests/test_docs_integrity.py::test_contributing_asks_for_the_smallest_sufficient_static_site_checks` | F6 keeps every word |
| README/home pinned phrases | `test_capability_summaries_do_not_regress_to_pre_slice_status` | F6 keeps `解析含时叠加态`, `平面切片` |
| `WEB_SCRIPTS`, npm script strings, `check.ps1` 7 + 2 steps | `tests/test_check_script.py` | untouched |
| Workflow node-version counts, `pages.yml` steps | `tests/test_declared_versions.py`, `tests/test_pages_workflow.py` | untouched; F7 proves `git diff master -- .github` is empty |
| `web/coverage-scope.json`, `tsconfig.e2e.json` | `guards.test.ts` | untouched |
| Stale `--skip-data` data (BD-1) | `scripts/build_pages.py` | F2 order and check; F7 order |

---

### Task F1: Merge Parts D and E; bind the lab guide to the nav and the textbook validator to `urlState.ts`

Complexity: integration

**Files:**
- Merge: `feat/m2-part-d`, then `feat/m2-part-e`, into `feat/m2-1d-lab`
- Modify: `web/src/components/GuideDialog.tsx` (the `TEXTBOOK_CHAPTERS` constant and the comment above it)
- Modify: `web/src/components/GuideDialog.test.tsx` (the `describe('TEXTBOOK_CHAPTERS', …)` block and the `node:fs` import)
- Modify: `tests/test_textbook.py` (one import line; tests appended at the end of the file)

**Interfaces:**
- Consumes:
  - D: `web/src/state/urlState.ts` declares `export const LAB1D_FIXED_KEYS = ['embed','mode','exp','level','frame','view','ov']` (any spelling of the array literal, with or without a type annotation or `as const`) and still declares the 3D `const KEY_ORDER = [...]` unchanged.
  - E: the seven files `docs/textbook/12-grid-infinite-well.md` … `18-periodic-split-operator.md`, their `mkdocs.yml` nav entries under 教材 after chapter 11 and before the appendices, and `tests/test_textbook.py::deep_link_problems(deep_link: str) -> list[str]` returning `[]` for a valid `mode=lab1d` figure link and problems otherwise (contract question Q1).
  - B: `quviz.lab1d.catalog.EXPERIMENTS`, `Experiment` (`id`, `kind`, `default_view`, `overlays`), `static_combinations(exp) -> list[dict[str, float | str]]` in catalogue order.
  - existing `tests/test_textbook.py`: `ROOT`, `DEEP_LINK_KEY_ORDER`, `js_number(value: float) -> str`.
- Produces:
  - `TEXTBOOK_CHAPTERS` with 21 entries, equal (title and path) to the `mkdocs.yml` 教材 nav;
  - `tests/test_textbook.py`: `URL_STATE`, `CONTRACT_LAB1D_FIXED_KEYS`, `ts_string_array(source: str, name: str) -> tuple[str, ...]`, `lab1d_figure_link(fixed_keys, experiment, tail) -> str`, `lab1d_key_order_problems(fixed_keys: tuple[str, ...]) -> list[str]`, tests `test_textbook_deep_link_grammar_mirrors_url_state_ts` and `test_the_1d_key_order_check_sees_a_drifted_lab_order`.

- [ ] **Step 1: Preconditions**

```bash
git switch feat/m2-1d-lab
git status --short
git rev-parse --verify feat/m2-part-d feat/m2-part-e
git log --oneline -3 feat/m2-part-d
git log --oneline -3 feat/m2-part-e
git -C ../QuViz-wt-d status --short
git -C ../QuViz-wt-e status --short
```

Expected: `git switch` reports `Already on 'feat/m2-1d-lab'` (or switches cleanly); both `git status --short` and both worktree statuses print nothing; both branches resolve to a SHA; each log's top commit is that part's final task commit. If a worktree has uncommitted work, stop: that part is not finished.

- [ ] **Step 2: Predict the conflicts before touching the tree**

```bash
git merge-tree --write-tree --name-only feat/m2-1d-lab feat/m2-part-d; echo "exit=$?"
base=$(git merge-base feat/m2-part-d feat/m2-part-e)
comm -12 <(git diff --name-only "$base" feat/m2-part-d | sort) <(git diff --name-only "$base" feat/m2-part-e | sort)
```

Expected:
- the first command prints a tree SHA only and `exit=0` (D branched from the current `feat/m2-1d-lab`, so its merge cannot conflict);
- the second prints the files **both** D and E changed since their common base. By ownership (contracts table) it should be empty or a subset of `docs/reference/quality-gates.md`, `docs/project/status.md`, `README.md`, `docs/index.md`, `CONTRIBUTING.md`, `docs/getting-started/development.md`. Keep this list for Step 4. Any `web/src/**`, `src/quviz/**`, `tests/test_textbook.py` or generated file in it is a surprise: stop and report which part edited outside its scope.

- [ ] **Step 3: Merge Part D**

```bash
git merge --no-ff --no-commit feat/m2-part-d
git diff --cached --stat | tail -3
git diff feat/m2-part-d --stat
```

Expected: `Automatic merge went well; stopped before committing as requested`; the last command prints nothing (the merged tree equals D's tip, whose gates D already ran). If it prints anything, `feat/m2-1d-lab` moved after D branched: run `pwsh -NoProfile -File scripts/check.ps1` (Node prefix) and `npm --prefix web run typecheck` before committing.

```bash
git commit -m "merge: M2 part D -- web wiring of the one-dimensional lab" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

- [ ] **Step 4: Merge Part E and resolve conflicts by ownership**

```bash
git merge --no-ff --no-commit feat/m2-part-e
git diff --name-only --diff-filter=U
```

Expected: either `Automatic merge went well; stopped before committing as requested` and an empty conflict list, or conflicts only in files from Step 2's list. Resolve each conflicted file by these rules, then `git add` it:

| Path | Rule |
|---|---|
| `web/**` | D's side (E owns nothing under `web/`) |
| `docs/textbook/**`, the 教材 block of `mkdocs.yml`, `docs/assets/**`, `tests/test_textbook.py`, `tests/test_quviz_figure_js.py`, `references.bib`, `design/drafts/**`, `design/review-kit/**` | E's side |
| `docs/references/index.md` (generated) | E's side, then `uv run --locked --group docs python scripts/render_reference_index.py` and `… --check` |
| `docs/reference/quality-gates.md`, `docs/project/status.md`, `README.md`, `docs/index.md`, `CONTRIBUTING.md`, `docs/getting-started/*.md` | keep **both** sides: each hunk records a different deliverable. Re-read the whole paragraph afterwards; never drop a ✅/🕒 line, a test location, or a phrase pinned by `tests/test_docs_integrity.py` |
| `tests/fixtures/openapi.json`, `web/src/api/schema.gen.ts`, `docs/reference/http-schema.md` | cannot conflict (only B generates them); if they do, regenerate from the merged tree with the three contract "Regenerate" commands |
| anything else | stop and report; ownership says it cannot conflict |

Then verify the merged tree before committing (background, log to `build/f1-check.log`):

```bash
mkdir -p build && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && (time pwsh -NoProfile -File scripts/check.ps1) > build/f1-check.log 2>&1; echo "exit=$?" >> build/f1-check.log
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run typecheck
```

Expected in `build/f1-check.log`: `All checks passed!`, `… files already formatted`, `Success: no issues found in … source files`, a pytest summary with `passed` and no `skipped`, `Required test coverage of 85% reached`, both `--check` scripts silent, `Documentation built in`, `assert-no-skips: … all passed, 0 skipped, 0 todo.`, `assert-coverage-scope: all … meet the per-file thresholds`, `✓ built in`, and `exit=0`. `typecheck` exits 0. A failure here is an integration defect between D and E: find the root cause, fix it in the owning part's files with a test that fails before the fix, and re-run.

```bash
git commit -m "merge: M2 part E -- textbook Part II and the independent physics review" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

- [ ] **Step 5: Evidence for the two bindings**

```bash
grep -n "LAB1D_FIXED_KEYS" web/src/state/urlState.ts
grep -n "const KEY_ORDER" web/src/state/urlState.ts
sed -n '/^  - 教材:/,/^  - 深入阅读:/p' mkdocs.yml
grep -n "^def deep_link_problems\|mode=lab1d\|lab1d" tests/test_textbook.py | head -8
grep -n "^from quviz.lab1d.catalog import" tests/test_textbook.py
grep -n "def ts_string_array\|def lab1d_figure_link\|def lab1d_key_order_problems\|^URL_STATE\|^CONTRACT_LAB1D_FIXED_KEYS" tests/test_textbook.py
```

Expected: `LAB1D_FIXED_KEYS` is declared once with the seven keys; `const KEY_ORDER` still exists; the nav lists `textbook/12-grid-infinite-well.md` … `textbook/18-periodic-split-operator.md` between chapter 11 and 附录 A; `deep_link_problems` routes `mode=lab1d` links to E's 1D validator; E's import line exists (E's prototype spells it `from quviz.lab1d.catalog import EXPERIMENTS, Experiment, Parameter`); the last grep prints nothing. If the nav titles for 12–18 differ from the ones in Step 6, the Step 7 test will say so — copy E's titles verbatim, keep the paths.

- [ ] **Step 6: Write the failing guide tests**

In `web/src/components/GuideDialog.test.tsx`, replace

```ts
import { existsSync } from 'node:fs'
```

with

```ts
import { existsSync, readFileSync } from 'node:fs'
```

Replace the whole test that starts with `  it('lists the fourteen chapters in the textbook nav order', () => {` (through its closing `  })`) with:

```ts
  it('lists the twenty-one chapters and appendices in the textbook nav order', () => {
    expect(TEXTBOOK_CHAPTERS.map((chapter) => chapter.path)).toEqual([
      'learn/textbook/00-how-to-use/',
      'learn/textbook/01-wavefunction/',
      'learn/textbook/02-hydrogen-levels/',
      'learn/textbook/03-radial-nodes/',
      'learn/textbook/04-real-complex/',
      'learn/textbook/05-electron-cloud/',
      'learn/textbook/06-isosurface/',
      'learn/textbook/07-phase-slices/',
      'learn/textbook/08-probability-current/',
      'learn/textbook/09-superposition-time/',
      'learn/textbook/10-experiment/',
      'learn/textbook/11-symmetry-hybridization/',
      'learn/textbook/12-grid-infinite-well/',
      'learn/textbook/13-harmonic-oscillator/',
      'learn/textbook/14-finite-well/',
      'learn/textbook/15-wave-packets/',
      'learn/textbook/16-double-well/',
      'learn/textbook/17-barrier-scattering/',
      'learn/textbook/18-periodic-split-operator/',
      'learn/textbook/appendix-a-misconceptions/',
      'learn/textbook/appendix-b-notation-units/',
    ])
  })

  it('copies the mkdocs.yml 教材 nav title for title', () => {
    // The module comment promises "the nav titles verbatim"; this makes that a
    // check. mkdocs.yml is read as text (web/ has no YAML parser): every
    // `      - <title>: textbook/<page>.md` line between `  - 教材:` and the next
    // top-level tab, in order. The untitled `textbook/index.md` entry is the
    // section index, not a chapter.
    const config = readFileSync(resolve(process.cwd(), '..', 'mkdocs.yml'), 'utf-8')
    const lines = config.split(/\r?\n/)
    const start = lines.findIndex((line) => line.trimEnd() === '  - 教材:')
    expect(start, 'mkdocs.yml has no 教材 tab').toBeGreaterThan(-1)
    const end = lines.findIndex((line, index) => index > start && /^  - /.test(line))
    const nav = lines
      .slice(start + 1, end)
      .map((line) => /^ {6}- (.+): textbook\/([a-z0-9-]+)\.md\s*$/.exec(line))
      .filter((match): match is RegExpExecArray => match !== null)
      .map((match) => ({ title: match[1], path: `learn/textbook/${match[2]}/` }))
    expect(nav).toHaveLength(21)
    expect(TEXTBOOK_CHAPTERS).toEqual(nav)
  })
```

- [ ] **Step 7: Run them and see them fail**

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && cd web && npm exec --no -- vitest run src/components/GuideDialog.test.tsx
```

Expected: exactly the two tests above fail — `lists the twenty-one chapters…` with a 14-versus-21 array diff, and `copies the mkdocs.yml 教材 nav…` with a diff that shows the seven Part II nav entries missing from `TEXTBOOK_CHAPTERS` (measured on a stub tree while planning: `2 failed | 12 passed (14)`; D may have added tests, so only the two failures matter). Every other test passes.

- [ ] **Step 8: Extend `TEXTBOOK_CHAPTERS`**

In `web/src/components/GuideDialog.tsx`, replace

```ts
/**
 * Part C's textbook nav (mkdocs.yml `教材`), in reading order, with the nav
 * titles verbatim. GuideDialog.test.tsx checks each file exists under docs/.
 */
```

with

```ts
/**
 * The textbook nav (mkdocs.yml `教材`): Part I (chapters 0-11), Part II
 * (chapters 12-18, the one-dimensional lab) and the appendices, in reading
 * order, with the nav titles verbatim. GuideDialog.test.tsx checks that each
 * file exists under docs/ and that this list equals the nav.
 */
```

and after the line

```ts
  { title: '11 对称性与杂化', path: 'learn/textbook/11-symmetry-hybridization/' },
```

insert

```ts
  { title: '12 网格上的薛定谔方程：无限深势阱', path: 'learn/textbook/12-grid-infinite-well/' },
  { title: '13 谐振子：网格误差与盒子误差', path: 'learn/textbook/13-harmonic-oscillator/' },
  { title: '14 有限深势阱：禁区、盒态与跳变势', path: 'learn/textbook/14-finite-well/' },
  { title: '15 从定态到波包：拍频与 Crank–Nicolson', path: 'learn/textbook/15-wave-packets/' },
  { title: '16 双势阱：隧穿就是拍频', path: 'learn/textbook/16-double-well/' },
  { title: '17 势垒散射：隧穿与动量平均', path: 'learn/textbook/17-barrier-scattering/' },
  { title: '18 周期边界与分裂算符：怎样判断结果可信', path: 'learn/textbook/18-periodic-split-operator/' },
```

The titles follow the Part I nav convention (`第 N 章 <标题>` → `N <标题>`, contracts "E produces" H1 table). If Step 9 reports a title difference only, copy the nav's title verbatim; never edit `mkdocs.yml` here (E owns it).

- [ ] **Step 9: Run them and see them pass**

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && cd web && npm exec --no -- vitest run src/components/GuideDialog.test.tsx
```

Expected: all tests pass (`14 passed (14)` on the stub tree while planning).

- [ ] **Step 10: Bind the textbook validator to `urlState.ts`**

In `tests/test_textbook.py`, add `static_combinations` to E's `from quviz.lab1d.catalog import …` line (and `EXPERIMENTS`, `Experiment` if E's line lacks them). If E has no such line, add this one directly after `from quviz.export.catalog_spec import DEFAULT_SPEC`:

```python
from quviz.lab1d.catalog import EXPERIMENTS, Experiment, static_combinations
```

Append at the end of the file (after E's last test):

```python


# --- the lab's own deep-link grammar (web/src/state/urlState.ts) ---------------
#
# DEEP_LINK_KEY_ORDER and the one-dimensional rules above are this file's copy of
# the grammar the lab writes. These tests read the lab's constants out of the
# TypeScript source, so the copy cannot drift from what the lab serialises.

URL_STATE = ROOT / "web" / "src" / "state" / "urlState.ts"
#: The contract's `LAB1D_FIXED_KEYS` (design/plans/2026-09-26-contracts.md, "D produces").
CONTRACT_LAB1D_FIXED_KEYS = ("embed", "mode", "exp", "level", "frame", "view", "ov")


def ts_string_array(source: str, name: str) -> tuple[str, ...]:
    """The string elements of ``const <name> = [...]`` in a TypeScript source."""

    match = re.search(rf"\bconst\s+{name}\b[^=]*=\s*\[(?P<body>[^\]]*)\]", source)
    assert match is not None, f"urlState.ts declares no array constant {name}"
    return tuple(re.findall(r"""['"]([^'"]*)['"]""", match.group("body")))


def lab1d_figure_link(
    fixed_keys: tuple[str, ...], experiment: Experiment, tail: dict[str, str]
) -> str:
    """A figure link in ``fixed_keys`` order, with every parameter slotted in after ``exp``."""

    values = static_combinations(experiment)[0]
    known = {"mode": "lab1d", "exp": experiment.id, **tail}
    pairs: list[str] = []
    for key in fixed_keys:
        if key in known:
            pairs.append(f"{key}={known[key]}")
        if key == "exp":
            pairs.extend(
                f"{name}={value if isinstance(value, str) else js_number(value)}"
                for name, value in values.items()
            )
    return "&".join(pairs)


def lab1d_key_order_problems(fixed_keys: tuple[str, ...]) -> list[str]:
    """Where ``deep_link_problems`` disagrees with a 1D key order the lab might write.

    One stationary and one evolution figure link (the first experiment of each kind,
    its first static combination) are spelled in ``fixed_keys`` order. The validator
    must accept each, reject it with ``embed=1`` in front, and reject every variant
    that swaps two neighbouring keys -- so it enforces exactly this order, parameters
    included.
    """

    stationary = next(item for item in EXPERIMENTS if item.kind == "stationary")
    evolution = next(item for item in EXPERIMENTS if item.kind == "evolution")
    samples = (
        lab1d_figure_link(
            fixed_keys,
            stationary,
            {"level": "0", "view": stationary.default_view, "ov": stationary.overlays[0]},
        ),
        lab1d_figure_link(
            fixed_keys,
            evolution,
            {"frame": "60", "view": evolution.default_view, "ov": evolution.overlays[0]},
        ),
    )
    problems: list[str] = []
    for link in samples:
        refused = deep_link_problems(link)
        if refused:
            problems.append(f"the validator refuses the lab's own spelling {link!r}: {refused}")
            continue
        if not deep_link_problems(f"embed=1&{link}"):
            problems.append(f"the validator accepts embed=1 in front of {link!r}")
        pairs = link.split("&")
        for index in range(len(pairs) - 1):
            swapped = [*pairs[:index], pairs[index + 1], pairs[index], *pairs[index + 2 :]]
            if not deep_link_problems("&".join(swapped)):
                problems.append(
                    f"the validator accepts {pairs[index + 1]!r} before {pairs[index]!r}"
                )
    return problems


def test_textbook_deep_link_grammar_mirrors_url_state_ts() -> None:
    source = URL_STATE.read_text(encoding="utf-8")
    assert ts_string_array(source, "KEY_ORDER") == DEEP_LINK_KEY_ORDER
    fixed = ts_string_array(source, "LAB1D_FIXED_KEYS")
    assert fixed == CONTRACT_LAB1D_FIXED_KEYS
    assert lab1d_key_order_problems(fixed) == []


def test_the_1d_key_order_check_sees_a_drifted_lab_order() -> None:
    # Negative controls: the orders the lab would write if `view` and `ov` traded
    # places, or if `level` moved behind `view`. Both must be reported.
    assert lab1d_key_order_problems(("embed", "mode", "exp", "level", "frame", "ov", "view"))
    assert lab1d_key_order_problems(("embed", "mode", "exp", "frame", "view", "level", "ov"))
    assert ts_string_array("export const X = ['a', \"b\"] as const", "X") == ("a", "b")
```

- [ ] **Step 11: Run the binding tests**

```bash
uv run --locked --group docs pytest tests/test_textbook.py -k "mirrors_url_state or drifted_lab_order" -q
uv run --locked ruff check tests/test_textbook.py
uv run --locked ruff format --check tests/test_textbook.py
```

Expected: `2 passed`; `All checks passed!`; `1 file already formatted` (both were run against a contract-conforming stub catalogue, stub `LAB1D_FIXED_KEYS` and E's prototype-shaped validator while planning; the stationary sample was `mode=lab1d&exp=infinite-well&width=2&dx=0.25&level=0&view=levels&ov=ref`, the evolution sample `mode=lab1d&exp=well-superposition&states=<first static value>&frame=60&view=density&ov=re`).

If the first test fails:
- `urlState.ts declares no array constant …` — D renamed a constant; report it (contract "D produces" names `LAB1D_FIXED_KEYS`);
- `fixed == CONTRACT_LAB1D_FIXED_KEYS` — D's order differs from the contract: a D defect, fix `urlState.ts` and D's own `urlState.test.ts` together;
- `the validator refuses the lab's own spelling …` or `accepts … before …` — E's validator disagrees with the grammar: fix E's validator (the contract wins), and re-run `uv run --locked --group docs pytest tests/test_textbook.py -q`.

- [ ] **Step 12: Pre-commit gates, then commit**

```bash
uv run --locked --group docs pytest --cov=quviz --cov-report=term-missing -q
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run test
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run typecheck
```

Expected: pytest `passed`, 0 skipped, `Required test coverage of 85% reached`; `assert-no-skips: … all passed, 0 skipped, 0 todo.` and the three `assert-coverage-scope:` lines; typecheck exit 0.

```bash
git add web/src/components/GuideDialog.tsx web/src/components/GuideDialog.test.tsx tests/test_textbook.py
git commit -m "$(cat <<'EOF'
test(guide,textbook): list Part II in the lab guide and pin the deep-link grammar to urlState.ts

TEXTBOOK_CHAPTERS gains chapters 12-18 and is now checked against the
mkdocs.yml 教材 nav title for title. The textbook validator is held to
urlState.ts's KEY_ORDER and LAB1D_FIXED_KEYS: it must accept the lab's own
1D spelling and refuse every neighbour swap and embed=1.

Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo
EOF
)"
```

---

### Task F2: Full Pages build with the 1D data, verified against the contract

Complexity: integration

**Files:**
- Create (scratch, never committed): `<your scratchpad>/verify_pages_data.py`
- Modify: only if the build fails — the owning part's files, with a regression test (see Step 5)

**Interfaces:**
- Consumes: B's `quviz export-static plan` (writes `catalog-orbitals.json`, `catalog-superpositions.json`, `catalog-one-d.json`, `spec.json`, in that order), B's `data/inputs.json` = `{"format": "quviz-pages-inputs/1", "input_fingerprint": "<64 hex>"}` and `pages-build.json.input_fingerprint`; D's enumerator (1292 keys); `_SLOW_ROUTES` ending with `/api/one-d/evolution`.
- Produces: a current `build/pages/` (and `build/pages-build.json`) that F3 serves with `--skip-data`; the measured numbers F7 records (render wall time, full-build wall time, site and `data/` sizes, 1D data size).

- [ ] **Step 1: Preconditions**

```bash
git status --short
test -d web/node_modules && echo node_modules-present
```

Expected: nothing, then `node_modules-present`. F1 is committed.

- [ ] **Step 2: Run the full build (background)**

```bash
mkdir -p build && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && (time uv run --locked --no-sync python scripts/build_pages.py) > build/pages-build.log 2>&1; echo "exit=$?" >> build/pages-build.log
grep -E "^==>|    ok in|^wrote |^export-static render:|^  /api/|status counts|^manifest.json:|^site size|site ready|^real|^exit=" build/pages-build.log
```

Expected (the pre-M2 tree measured 1 min 45 s wall, render 81.2 s, 1242 requests, site 305.88 MB on this machine):
- `==> [1/5] plan the static catalog` with four `wrote …` lines, in this order: `catalog-orbitals.json`, `catalog-superpositions.json`, `catalog-one-d.json`, `spec.json`;
- `==> [2/5] enumerate the lab's requests`;
- `==> [3/5] render every precomputed response` and `export-static render: 1292 requests, 8 worker(s), data=…`;
- route lines including `  /api/one-d/catalog: 1 requests, …`, `  /api/one-d/evolution: 27 requests, …`, `  /api/one-d/stationary: 22 requests, …`;
- `  status counts: {200: 1291, 422: 1}; wall time …s`;
- `manifest.json: version …, 1292 entries, …`;
- `==> [4/5] build the lab in pages mode`, `==> [5/5] build the textbook`;
- `site size: … MB` below 1,000 MB and `build_pages: site ready in …`;
- `real …` and `exit=0`.

- [ ] **Step 3: Verify the data against the contract**

Write `verify_pages_data.py` into your scratchpad directory (not the repository):

```python
"""Check a finished full Pages build against the M2 contract (scratch; never committed).

Run from the repository root after `scripts/build_pages.py`:

    uv run --locked --no-sync python <scratchpad>/verify_pages_data.py

It prints the facts first and then asserts them, so a failing run still shows
every number. Expected counts come from design/plans/2026-09-26-contracts.md.
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path.cwd()
DATA = ROOT / "build" / "pages" / "data"
BUILD_INFO = ROOT / "build" / "pages-build.json"
# web/src/api/staticCatalog.ts REQUEST_KEY: the static lab refuses any other key shape.
REQUEST_KEY = re.compile(r"^/api/[a-z-]+/[a-z-]+(?:\?\S*)?$")
EXPECTED_KEYS = 1292
# The one known refusal: the 2s + 2p_z superposition isosurface (ADR-0005 records 422s).
EXPECTED_STATUSES = {200: 1291, 422: 1}
EXPECTED_ONE_D = {"/api/one-d/catalog": 1, "/api/one-d/stationary": 22, "/api/one-d/evolution": 27}


def main() -> int:
    requests = json.loads((DATA / "requests.json").read_text(encoding="utf-8"))["requests"]
    manifest = json.loads((DATA / "manifest.json").read_text(encoding="utf-8"))
    entries = manifest["entries"]
    statuses = Counter(entry["status"] for entry in entries.values())
    one_d = {key: entry for key, entry in entries.items() if key.startswith("/api/one-d/")}
    by_route = Counter(key.partition("?")[0] for key in one_d)
    refused = sorted(key for key, entry in one_d.items() if entry["status"] != 200)
    bad_shape = sorted(key for key in entries if not REQUEST_KEY.match(key))
    one_d_files = {entry["file"] for entry in one_d.values()}
    one_d_bytes = sum((DATA / name).stat().st_size for name in one_d_files)
    catalogue = DATA / "catalog-one-d.json"
    catalogue_matches = (
        catalogue.is_file()
        and "/api/one-d/catalog" in entries
        and catalogue.read_bytes() == (DATA / entries["/api/one-d/catalog"]["file"]).read_bytes()
    )
    inputs_path = DATA / "inputs.json"
    inputs = json.loads(inputs_path.read_text(encoding="utf-8")) if inputs_path.is_file() else {}
    build_info = json.loads(BUILD_INFO.read_text(encoding="utf-8"))

    print(f"requests.json keys:            {len(requests)}")
    print(f"manifest entries:              {len(entries)}")
    print(f"manifest statuses:             {dict(sorted(statuses.items()))}")
    print(f"one-d keys by route:           {dict(sorted(by_route.items()))}")
    print(f"one-d keys not 200:            {refused}")
    print(f"keys the static lab refuses:   {bad_shape}")
    print(f"catalog-one-d.json == replay:  {catalogue_matches}")
    print(f"one-d data files:              {len(one_d_files)} files, {one_d_bytes / 1e6:.2f} MB")
    print(f"data/inputs.json:              {inputs}")
    print(f"pages-build.json fingerprint:  {build_info.get('input_fingerprint')}")

    problems = []
    if len(requests) != EXPECTED_KEYS or len(entries) != EXPECTED_KEYS:
        problems.append(f"expected {EXPECTED_KEYS} requests and entries")
    if dict(statuses) != EXPECTED_STATUSES:
        problems.append(f"expected statuses {EXPECTED_STATUSES} (only the known 2s+2p_z refusal)")
    if dict(by_route) != EXPECTED_ONE_D:
        problems.append(f"expected one-d keys {EXPECTED_ONE_D}")
    if refused:
        problems.append("a static 1D combination is not 200 (spec success criterion 2)")
    if bad_shape:
        problems.append("the static lab would refuse the whole manifest (REQUEST_KEY)")
    if not catalogue_matches:
        problems.append("catalog-one-d.json is not the replayed /api/one-d/catalog body")
    if inputs.get("format") != "quviz-pages-inputs/1" or not re.fullmatch(
        r"[0-9a-f]{64}", str(inputs.get("input_fingerprint", ""))
    ):
        problems.append("data/inputs.json is missing or malformed (BD-1)")
    if build_info.get("input_fingerprint") != inputs.get("input_fingerprint"):
        problems.append("pages-build.json and data/inputs.json disagree on the fingerprint")
    for problem in problems:
        print(f"PROBLEM: {problem}")
    print(
        "verify_pages_data: OK"
        if not problems
        else f"verify_pages_data: {len(problems)} problem(s)"
    )
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
```

Run: `uv run --locked --no-sync python <scratchpad>/verify_pages_data.py`

Expected: `requests.json keys: 1292`, `manifest entries: 1292`, `manifest statuses: {200: 1291, 422: 1}`, `one-d keys by route: {'/api/one-d/catalog': 1, '/api/one-d/evolution': 27, '/api/one-d/stationary': 22}`, `one-d keys not 200: []`, `keys the static lab refuses: []`, `catalog-one-d.json == replay: True`, the 1D file count and size (record them), `data/inputs.json: {'format': 'quviz-pages-inputs/1', 'input_fingerprint': '<64 hex>'}`, the same fingerprint for `pages-build.json`, and `verify_pages_data: OK`; exit 0. (On the pre-M2 tree the script printed the facts and failed with 5 problems, which is how it was checked.)

- [ ] **Step 4: `--skip-data` accepts the data it was just given (BD-1)**

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && (time uv run --locked --no-sync python scripts/build_pages.py --skip-data) > build/pages-skip.log 2>&1; echo "exit=$?" >> build/pages-skip.log
grep -E "^==>|    ok in|^site size|site ready|^real|^exit=|指纹|fingerprint" build/pages-skip.log
```

Expected: `==> [1/2] build the lab in pages mode`, `==> [2/2] build the textbook`, the size report, `build_pages: site ready in …`, `exit=0` (pre-M2: 12.8 s). A `静态数据来自不同的输入（指纹 … ≠ …）` refusal right after a full build is a BD-1 defect (B): the fingerprint is not reproducible — find which input file differs between the two computations.

- [ ] **Step 5: If any step failed — diagnose, fix at the root, rebuild**

Do not retry blindly. Read the first failing line and use this table, then fix in the owning part's files with a test that fails before the fix, run that part's affected tests, commit, and restart from Step 2:

| First failing line | Where the root cause is |
|---|---|
| `export-static plan failed: …` naming a 1D experiment | `spec.one_d.experiments` vs the served catalogue (B, `catalog_spec.py` / `lab1d/catalog.py`) |
| step `[2/5]` throws while parsing `catalog-one-d.json` | D's enumerator or `lab1dContract.ts` vs B's catalogue JSON |
| `aborted after … requests` with status 404 | an enumerated 1D key uses a route or spelling the server lacks (D `requests.ts` vs B `api/one_d.py`) |
| `aborted …` with status 5xx | a builder error (B): replay that key with `fastapi.testclient.TestClient(create_app(mount_frontend=False)).get(key)` to reproduce |
| `status counts` shows a 422 for a `/api/one-d/` key | a static combination refused by the guard, an off-node jump or a near-degenerate gap: B's catalogue must be tightened (spec §6 "收紧格点，不放宽规则") |
| `build:pages` TypeScript error | D |
| MkDocs strict warning | E |
| size above 1 GB | payload growth (B): measure per-route sizes before changing anything |

If nothing failed there is nothing to commit in F2: report the numbers.

- [ ] **Step 6: Report**

Record in the task report, copied verbatim from the logs: the `real` line and each `ok in` of `build/pages-build.log`, the render `wall time`, `site size`, the `by top-level entry` rows, the 1D data size from Step 3, and the `real` line of `build/pages-skip.log`. F7 records the final values.

---

### Task F3: Pages e2e — the one-dimensional lab and the Part II embeds on the static site

Complexity: judgment

**Files:**
- Modify: `web/pages-e2e/site.spec.ts` (helpers inserted before the first `test(`; one assertion in `opens the lab from precomputed static data…`; the page count in `reflows every textbook page…`; four tests appended)
- Modify: `web/scripts/assert-pages-run.mjs` (`REQUIRED_PAGES_TESTS`)
- Modify: `web/src/pagesGate.test.ts` (`REVIEWED_TITLES`)
- Modify: `docs/reference/quality-gates.md`, `docs/getting-started/development.md`, `docs/project/status.md` (the Pages counts)

**Interfaces:**
- Consumes (contracts "D produces" hooks, spec §4.4): `[data-lab1d-stage][data-scene-ready]` (empty string until ready), `[data-lab1d-stage][data-view]`, `svg[role="img"]` inside the stage, `[data-headline]`, `[data-lab1d-warning]`, `[data-view-choice=<id>]`, `[data-level-option=<k>]`, `section[data-chrome][data-time-kind="finite"|"stationary-1d"]`, `input[data-time-scrubber]` (native range, max 120), `span[data-status]`, the 「一维」 `role="radio"` segment of `WorkbenchSwitch`, 0 `<canvas>` in 1D, `NOT_PRECOMPUTED_DETAIL` + 「最近的预计算组合：…」 on a static miss; the deep-link grammar (`ov` via `URLSearchParams`, `frame` only while paused and ≠ 0, `level` always for stationary); the static request keys `/api/one-d/stationary?exp=…&<params in catalogue order>`; E's chapter paths and `quviz-figure.js` embed.
- Consumes (F2): a current full build.
- Produces: 13 required Pages titles; the prose counts.

- [ ] **Step 1: Evidence for every hook this task reads**

```bash
grep -rln "data-lab1d-stage" web/src --include=*.tsx | head -3
grep -rn "data-view-choice\|data-level-option\|data-lab1d-warning\|data-headline" web/src/components --include=*.tsx -l
grep -rn "stationary-1d\|data-time-scrubber" web/src/components/lab1d --include=*.tsx | head -4
grep -rn "帧" web/src/components/lab1d/Lab1dTimePill.tsx | head -3
grep -rn "最近的预计算组合" web/src --include=*.ts --include=*.tsx | head -2
grep -rn "aria-checked" web/src/components/lab1d/WorkbenchSwitch.tsx | head -2
grep -rn "qv-group-head" web/src/components --include=*.tsx | head -2
grep -ln "mode=lab1d" docs/textbook/1[2-8]-*.md | wc -l
grep -n 'data-lab="mode=lab1d&exp=free-packet&k=4&dx=0.2&' docs/textbook/1[2-8]-*.md
```

Expected: every grep prints at least one hit; the `wc -l` prints `7`; the last grep shows the k = 4, Δx = 0.2 figure (spec §4.5: chapter 15). If a hook is missing, stop and report it as a C/D/E contract defect: do not invent a selector. If the time-pill readout does not print `帧 f / 120` (spec §4.4 时间胶囊), adapt only the regular expression in the second new test to what the pill prints and say so in the report.

- [ ] **Step 2: Add the helpers**

In `web/pages-e2e/site.spec.ts`, insert immediately before the line `test('opens the lab from precomputed static data with no API or off-origin request', async ({`:

```ts
/** A 1D stage that has drawn the requested state: its identity flag is non-empty. */
const LAB1D_READY = '[data-lab1d-stage][data-scene-ready]:not([data-scene-ready=""])'
/** The textbook's static stationary example (chapter 12): Δx = 0.25, the ground level. */
const LAB1D_WELL = 'mode=lab1d&exp=infinite-well&width=2&dx=0.25&level=0&view=levels'
const LAB1D_WELL_KEY = '/api/one-d/stationary?exp=infinite-well&width=2&dx=0.25'
/** A static evolution combination with no deliberate warning (free packet, k = 2, Δx = 0.2). */
const LAB1D_PACKET = 'mode=lab1d&exp=free-packet&k=2&dx=0.2&view=density'
const LAB1D_PACKET_KEY = '/api/one-d/evolution?exp=free-packet&k=2&dx=0.2'
/**
 * width = 3 lies on the live lattice ([0.5, 20] step 0.5) but not in the static values
 * ({2}): a valid state the static catalogue did not precompute.
 */
const LAB1D_NOT_PRECOMPUTED = 'mode=lab1d&exp=infinite-well&width=3&dx=0.25&level=0&view=levels'
/**
 * A stationary deep link that exercises every key class: all parameters, a non-zero
 * level, a non-default view and two overlays (written by the lab as `ref%2Cturning`).
 */
const LAB1D_ROUND_TRIP =
  'mode=lab1d&exp=harmonic-oscillator&omega=1&box=10&dx=0.1&level=2&view=state&ov=ref,turning'
const LAB1D_ROUND_TRIP_KEY = '/api/one-d/stationary?exp=harmonic-oscillator&omega=1&box=10&dx=0.1'
/** Textbook Part II, one page per chapter (contracts "E produces"). */
const PART_II_CHAPTERS: readonly string[] = [
  'learn/textbook/12-grid-infinite-well/',
  'learn/textbook/13-harmonic-oscillator/',
  'learn/textbook/14-finite-well/',
  'learn/textbook/15-wave-packets/',
  'learn/textbook/16-double-well/',
  'learn/textbook/17-barrier-scattering/',
  'learn/textbook/18-periodic-split-operator/',
]
/**
 * The deliberately under-resolved packet (k₀Δx = 0.8, spec §6 deliberate demos): its
 * figure must show the warning strip inside the embed.
 */
const WARNING_FIGURE_LINK = 'mode=lab1d&exp=free-packet&k=4&dx=0.2&'
/** `图 N.k`: a figure's own label or a reference to another figure, never a quantity. */
const FIGURE_REFERENCE = /图\s*\d+\.\d+/g
/** A decimal caption number (plain or e-notation), and whether a `%` follows it. */
const CAPTION_NUMBER = /(\d+\.\d+(?:e[-+]?\d+)?)(\s*%)?/gi
/** Any number the stage prints, sign dropped (U+2212 is normalised first). */
const STAGE_NUMBER = /\d+(?:\.\d+)?(?:e[-+]?\d+)?/gi

interface CaptionLiteral {
  readonly literal: string
  readonly percent: boolean
}

/** Every decimal number a caption prints (spec SC4: each must be readable on the stage). */
function captionLiterals(caption: string): CaptionLiteral[] {
  return [...caption.replace(FIGURE_REFERENCE, '').matchAll(CAPTION_NUMBER)].map((match) => ({
    literal: (match[1] as string).toLowerCase(),
    percent: match[2] !== undefined,
  }))
}

function stageNumbers(text: string): number[] {
  return [...text.replace(/\u2212/g, '-').matchAll(STAGE_NUMBER)].map((match) => Number(match[0]))
}

/**
 * A caption literal is readable when some number on the stage rounds to it at the
 * caption's own precision (a percentage may be printed on the stage as a fraction).
 */
function readableOnStage(printed: readonly number[], { literal, percent }: CaptionLiteral): boolean {
  const [mantissa = '', exponent] = literal.split('e')
  const decimals = mantissa.split('.')[1]?.length ?? 0
  return printed.some((value) =>
    [value, ...(percent ? [value * 100] : [])].some((candidate) =>
      exponent === undefined
        ? candidate.toFixed(decimals) === literal
        : candidate.toExponential(decimals) === literal,
    ),
  )
}

/** The 1D stage is drawn and the status chip agrees. */
async function lab1dReady(page: Page): Promise<void> {
  await expect(page.locator(LAB1D_READY)).toBeAttached(SETTLE)
  await expect(page.locator(STATUS)).toHaveAttribute('data-status', 'ready', SETTLE)
}

/** Paths (relative to `data/`) of every data file this page fetched, in order. */
function dataFiles(ledger: Ledger): string[] {
  const dataRoot = `${ledger.base.pathname}data/`
  return ledger.responses
    .map((response) => new URL(response.url()).pathname)
    .filter((path) => path.startsWith(dataRoot))
    .map((path) => path.slice(dataRoot.length))
}

/**
 * Make a control inside a folded control group clickable: open the group whose body
 * holds it (`.qv-group-head[aria-expanded="false"]`), then require it visible.
 */
async function reveal(page: Page, control: Locator): Promise<void> {
  const folded = page
    .locator('.qv-group')
    .filter({ has: control })
    .locator('.qv-group-head[aria-expanded="false"]')
  if ((await folded.count()) > 0) await folded.first().click()
  await expect(control).toBeVisible()
}

```

The caption helpers were run under Node while planning on a caption and a stage text built from spec §6 values: `0.25`, `16.000000`, `19.739209`, `1.2785e-2`, `15.73%` (stage `0.1573`) and `0.0760` (stage `0.07597`) are readable; `30.78` (absent) and `0.0759` (wrong rounding) are not. On the real chapter 9 page they extracted `0.745`, `8.4`, `4.2` from MathJax-typeset captions; the cross-reference `图 9.1` inside caption 9.2 is why `FIGURE_REFERENCE` is global.

- [ ] **Step 3: The 3D page must not load 1D data, and the textbook has 22 pages**

In the test `opens the lab from precomputed static data with no API or off-origin request`, after

```ts
  expect(
    answered(keys, '/api/orbitals/metadata', { n: '2', l: '1', m: '0', basis: 'real' }).length,
  ).toBeGreaterThan(0)
```

insert

```ts
  expect(
    keys.filter((key) => key.startsWith('/api/one-d/')),
    'the 3D page fetched one-dimensional data (D17)',
  ).toEqual([])
```

In the test `reflows every textbook page at phone width, long citations included`, replace

```ts
  expect(pages.length, 'the textbook index and its fourteen chapters').toBe(15)
```

with

```ts
  expect(pages.length, 'the textbook index, chapters 0-18 and the two appendices').toBe(22)
```

(Both edits were run on a pre-M2 full build with seven stub Part II pages while planning: `2 passed`.)

- [ ] **Step 4: Append the four 1D tests**

Append at the end of `web/pages-e2e/site.spec.ts`:

```ts

test('opens the 1D lab from precomputed data with one 1D catalogue request and no 3D data', async ({
  page,
  baseURL,
  request,
}) => {
  const base = baseOf(baseURL)
  const manifest = await readManifest(request)
  const byFile = keysByFile(manifest)
  const ledger = watch(page, base)

  const landing = await page.goto(`./#${LAB1D_WELL}`)
  expect(landing?.status(), 'the lab index under the sub-path').toBe(200)
  await lab1dReady(page)
  await expect(page.locator('[data-lab1d-stage]')).toHaveAttribute('data-view', 'levels')
  // D16: the 1D workbench draws SVG and mounts no WebGL canvas at all.
  await expect(page.locator('canvas'), 'the 1D workbench mounted a canvas').toHaveCount(0)
  await expect(page.locator('section[data-chrome][data-time-kind="stationary-1d"]')).toHaveCount(1)
  await expect(page.getByRole('radio', { name: '一维', exact: true })).toHaveAttribute(
    'aria-checked',
    'true',
  )

  const keys = answeredKeys(ledger, byFile)
  expect(keys, 'the 1D state was not answered from its precomputed file').toContain(LAB1D_WELL_KEY)
  // One catalogue load per page (D17): the 1D catalogue exactly once, the 3D ones never.
  const catalogue = manifest.entries['/api/one-d/catalog']
  expect(catalogue, 'the manifest carries no 1D catalogue').toBeDefined()
  const files = dataFiles(ledger)
  expect(
    files.filter((file) => file === catalogue?.file),
    'the 1D catalogue was not fetched exactly once',
  ).toHaveLength(1)
  for (const route of ['/api/orbitals/catalog', '/api/superposition/catalog']) {
    expect(files, `the 1D page fetched the 3D catalogue ${route}`).not.toContain(
      manifest.entries[route]?.file,
    )
  }
  expect(
    keys.filter((key) => !key.startsWith('/api/one-d/')),
    'the 1D page fetched 3D scene data (D16: no hidden canvas, no 3D requests)',
  ).toEqual([])
  expectClean(ledger)
})

test('switches 1D views and frames without new requests and explains a missing combination', async ({
  page,
  baseURL,
  request,
}) => {
  const base = baseOf(baseURL)
  const byFile = keysByFile(await readManifest(request))
  const ledger = watch(page, base)
  await page.goto(`./#${LAB1D_PACKET}`)
  await lab1dReady(page)
  expect(answeredKeys(ledger, byFile)).toContain(LAB1D_PACKET_KEY)
  const stage = page.locator('[data-lab1d-stage]')
  await expect(stage).toHaveAttribute('data-view', 'density')
  await expect(page.locator('canvas')).toHaveCount(0)
  // D11: one payload carries all 121 frames, so views and frames never fetch again.
  const fetched = dataFiles(ledger).length

  const diagnostics = page.locator('[data-view-choice="diagnostics"]')
  await reveal(page, diagnostics)
  await diagnostics.click()
  await expect(stage).toHaveAttribute('data-view', 'diagnostics')
  await expect(page.locator(LAB1D_READY)).toBeAttached(SETTLE)
  await expect.poll(() => hashOf(page.url()).get('view')).toBe('diagnostics')

  const pill = page.locator('section[data-chrome][data-time-kind="finite"]')
  await expect(pill).toHaveCount(1)
  const scrubber = pill.locator('input[data-time-scrubber]')
  await expect(scrubber).toHaveAttribute('max', '120')
  await expect(scrubber).toHaveValue('0')
  expect(hashOf(page.url()).has('frame'), 'frame 0 is the default and is not written').toBe(false)
  await scrubber.focus()
  await page.keyboard.press('End')
  await expect(scrubber).toHaveValue('120')
  await expect(pill).toContainText(/帧\s*120\s*\/\s*120/)
  await expect.poll(() => hashOf(page.url()).get('frame')).toBe('120')
  await page.keyboard.press('Home')
  await expect(scrubber).toHaveValue('0')
  await expect.poll(() => hashOf(page.url()).has('frame')).toBe(false)
  expect(dataFiles(ledger), 'a view or frame change fetched data').toHaveLength(fetched)

  // A lattice value the static catalogue skipped: the state stays addressable, nothing
  // is fetched for it, and the lab says why in Chinese and names the nearest combination.
  await page.goto('about:blank')
  await page.goto(`./#${LAB1D_NOT_PRECOMPUTED}`)
  await expect(page.getByText(NOT_PRECOMPUTED_OPENING).first()).toBeVisible(SETTLE)
  await expect(page.getByText('最近的预计算组合：').first()).toBeVisible()
  await expect(page.locator('[data-lab1d-stage]')).toHaveAttribute('data-scene-ready', '')
  await expect(page.locator(STATUS)).not.toHaveAttribute('data-status', 'ready')
  expect(hashOf(page.url()).get('width'), 'the refused state must stay addressable').toBe('3')
  expect(
    answeredKeys(ledger, byFile).filter((key) => key.includes('width=3')),
    'a file was fetched for a combination the manifest does not hold',
  ).toEqual([])
  expectClean(ledger)
})

test('restores a 1D deep link in lab key order and writes level changes without history', async ({
  page,
  baseURL,
  request,
}) => {
  const base = baseOf(baseURL)
  const byFile = keysByFile(await readManifest(request))
  const ledger = watch(page, base)
  const expected = Object.fromEntries(new URLSearchParams(LAB1D_ROUND_TRIP))
  await page.goto(`./#${LAB1D_ROUND_TRIP}`)
  await lab1dReady(page)
  expect(answeredKeys(ledger, byFile)).toContain(LAB1D_ROUND_TRIP_KEY)
  await expect(page.locator('[data-lab1d-stage]')).toHaveAttribute('data-view', 'state')

  // The lab rewrites the hash in its own grammar: the same pairs, in the order
  // embed, mode, exp, <parameters in catalogue order>, level, frame, view, ov, with the
  // overlay list written by URLSearchParams.
  const written = hashOf(page.url())
  expect(Object.fromEntries(written)).toEqual(expected)
  expect([...written.keys()]).toEqual(['mode', 'exp', 'omega', 'box', 'dx', 'level', 'view', 'ov'])
  expect(new URL(page.url()).hash).toContain('ov=ref%2Cturning')

  await page.reload()
  await lab1dReady(page)
  expect(Object.fromEntries(hashOf(page.url()))).toEqual(expected)

  const fetched = dataFiles(ledger).length
  const historyLength = await page.evaluate(() => window.history.length)
  const level = page.locator('[data-level-option="3"]')
  await reveal(page, level)
  await level.click()
  await expect.poll(() => hashOf(page.url()).get('level')).toBe('3')
  await expect(page.locator(LAB1D_READY)).toBeAttached(SETTLE)
  expect(await page.evaluate(() => window.history.length), 'a level change pushed history').toBe(
    historyLength,
  )
  expect(dataFiles(ledger), 'a level change fetched data').toHaveLength(fetched)
  expectClean(ledger)
})

test('embeds one 1D figure per Part II chapter with caption numbers readable on the stage', async ({
  page,
  baseURL,
}) => {
  test.setTimeout(600_000)
  const base = baseOf(baseURL)
  const ledger = watch(page, base, textbookCdnPrefixes())
  let headlinesChecked = 0
  let warningFigures = 0
  for (const chapter of PART_II_CHAPTERS) {
    await page.goto(chapter)
    const warned = page.locator(`figure.quviz-figure[data-lab^="${WARNING_FIGURE_LINK}"]`)
    const hasWarning = (await warned.count()) > 0
    const figure = hasWarning
      ? warned.first()
      : page.locator('figure.quviz-figure[data-lab^="mode=lab1d&"]').first()
    await expect(figure, `${chapter} has no one-dimensional figure`).toBeVisible()
    const literals = captionLiterals((await figure.locator(':scope > p').allTextContents()).join(' '))

    const open = figure.getByRole('link', { name: '在实验室中打开' })
    const cardState = Object.fromEntries(hashOf(new URL((await open.getAttribute('href')) as string, page.url()).href))
    await figure.getByRole('button', { name: /加载交互图/ }).click()
    const frame = figure.locator('iframe')
    await expect(frame).toHaveCount(1)
    const embedded = new URL((await frame.getAttribute('src')) as string, page.url())
    const embeddedState = hashOf(embedded.href)
    expect(embeddedState.get('embed')).toBe('1')
    embeddedState.delete('embed')
    expect(Object.fromEntries(embeddedState), `${chapter}: the iframe opens another state`).toEqual(
      cardState,
    )

    const lab = frame.contentFrame()
    await expect(lab.locator(LAB1D_READY), `${chapter}: the embedded 1D stage never drew`).toBeAttached(
      SETTLE,
    )
    await expect(lab.locator('canvas')).toHaveCount(0)
    // What a reader sees on the stage: every text node except the svg's <title>/<desc>.
    const stageText = await lab.locator('[data-lab1d-stage]').evaluate((stage) => {
      const visible = stage.cloneNode(true) as Element
      for (const hidden of visible.querySelectorAll('title, desc')) hidden.remove()
      return visible.textContent ?? ''
    })
    const printed = stageNumbers(stageText)
    const unreadable = literals
      .filter((literal) => !readableOnStage(printed, literal))
      .map(({ literal, percent }) => `${literal}${percent ? '%' : ''}`)
    expect(unreadable, `${chapter}: caption numbers no reader can find on the stage`).toEqual([])

    // Nothing in the embed chrome covers a headline number: the point at its centre
    // belongs to the stage's own svg.
    const covered = await lab.locator('[data-lab1d-stage]').evaluate((stage) => {
      const svg = stage.querySelector('svg[role="img"]')
      return [...stage.querySelectorAll('[data-headline]')].map((headline) => {
        const box = headline.getBoundingClientRect()
        const hit = document.elementFromPoint(box.x + box.width / 2, box.y + box.height / 2)
        const onStage = svg !== null && hit !== null && svg.contains(hit)
        return onStage
          ? null
          : `${headline.getAttribute('data-headline')} -> ${hit === null ? 'nothing' : `${hit.tagName}.${hit.getAttribute('class') ?? ''}`}`
      })
    })
    headlinesChecked += covered.length
    expect(covered.filter((entry) => entry !== null), `${chapter}: a headline is covered`).toEqual([])

    if (hasWarning) {
      warningFigures += 1
      await expect(lab.locator('[data-lab1d-warning]').first()).toBeVisible()
    }

    const reopen = lab.getByRole('link', { name: '在实验室中打开' })
    await expect(reopen).toBeVisible()
    const fromFrame = new URL((await reopen.getAttribute('href')) as string, embedded.href)
    expect(`${fromFrame.origin}${fromFrame.pathname}`).toBe(`${base.origin}${base.pathname}`)
    expect(Object.fromEntries(hashOf(fromFrame.href)), `${chapter}: 在实验室中打开 lost a key`).toEqual(
      cardState,
    )
    await figure.getByRole('button', { name: '关闭交互图' }).click()
    await expect(frame).toHaveCount(0)
  }
  expect(headlinesChecked, 'no Part II figure drew a headline number').toBeGreaterThan(0)
  expect(warningFigures, `no Part II figure links ${WARNING_FIGURE_LINK}`).toBeGreaterThan(0)
  expectClean(ledger)
})
```

- [ ] **Step 5: Close the manifests over the new titles**

In `web/scripts/assert-pages-run.mjs`, after the line

```js
    'answers only under the repository sub-path, with Pages content types',
```

insert

```js
    'opens the 1D lab from precomputed data with one 1D catalogue request and no 3D data',
    'switches 1D views and frames without new requests and explains a missing combination',
    'restores a 1D deep link in lab key order and writes level changes without history',
    'embeds one 1D figure per Part II chapter with caption numbers readable on the stage',
```

In `web/src/pagesGate.test.ts`, after the line

```ts
  'answers only under the repository sub-path, with Pages content types',
```

insert

```ts
  'opens the 1D lab from precomputed data with one 1D catalogue request and no 3D data',
  'switches 1D views and frames without new requests and explains a missing combination',
  'restores a 1D deep link in lab key order and writes level changes without history',
  'embeds one 1D figure per Part II chapter with caption numbers readable on the stage',
```

Run:

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run typecheck
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && cd web && npm exec --no -- vitest run src/pagesGate.test.ts src/guards.test.ts
```

Expected: typecheck exit 0 (it type-checks `pages-e2e/` through `tsconfig.e2e.json`); `2 passed` test files (measured while planning: 26 + 138 tests, `164 passed`).

- [ ] **Step 6: Run the Pages suite**

F2's build must be current (F1 and this task touch no fingerprint input). Background, log to `build/f3-pages.log`:

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && (time npm --prefix web run test:pages) > build/f3-pages.log 2>&1; echo "exit=$?" >> build/f3-pages.log
grep -E "✓|✘|passed|failed|assert-pages-run|^real|^exit=" build/f3-pages.log
```

Expected: 13 `✓` lines, `13 passed`, `assert-pages-run: all 13 required Pages tests ran exactly once and passed; 0 skipped, flaky, unexpected, missing, duplicate, or extra tests.`, `exit=0`. (While planning, on a pre-M2 build the first new test failed exactly as it should without Part D: `waiting for locator('[data-lab1d-stage][data-scene-ready]:not([data-scene-ready=""])')`.)

If a new test fails, read its error before changing anything:
- `caption numbers no reader can find on the stage: [...]` — the caption and the stage disagree (spec SC4). Check whether the stage prints the same quantity in another notation; fix the caption wording (E's page, keeping `PART_II_FIGURE_NUMBERS` consistent and `uv run --locked --group docs pytest tests/test_textbook.py -q` green) or the stage label (C/D) so a reader can match them. Never loosen `readableOnStage`.
- `a headline is covered` — the embed chrome overlaps the plot area: C/D's insets (`plotRect`, `lab.css` embed rules), not this test.
- `the 1D page fetched 3D scene data` or `fetched the 3D catalogue` — D16/D17 defect in D's shell.
- A selector timeout on a hook Step 1 found — read D's component to see which state it waits for; if the contract's behaviour is not implemented, that is a D defect.

A fix under `src/quviz/**`, `web/src/api/**`, `web/tools/**` or a lockfile changes the fingerprint: re-run F2 Step 2 before `test:pages`.

- [ ] **Step 7: Update the Pages counts in the prose**

In `docs/reference/quality-gates.md` replace

```text
`web/pages-e2e/site.spec.ts` 的 9 项测试覆盖：
```

with

```text
`web/pages-e2e/site.spec.ts` 的 13 项测试覆盖：
```

replace the line

```text
    - 子路径外一律 404。
```

with

```text
    - 子路径外一律 404；
    - 一维实验室只从 `data/` 加载：一维目录恰好请求一次，不请求三维目录与三维场景数据，也不挂载 canvas；
    - 一维视图与帧切换不再请求数据，`frame` 只在暂停且非 0 时写入 hash；实时格点上未预计算的组合显示以「静态教材版未预计算这一组合。」开头的原因，并给出最近的预计算组合；
    - 一维深链接按实验室的键序往返（叠加层写成 `ref%2Cturning`），改能级不产生历史记录；
    - 教材第二部分每章一张一维嵌入图：舞台就绪；图注里的每个小数都出现在舞台文字中；题注数的中心点不被嵌入界面遮挡；`free-packet` $k=4$、$\Delta x=0.2$ 的警告带可见；「在实验室中打开」与卡片深链接逐键相等。
```

and replace

```text
固定 spec 与 9 个标题各恰好一次通过
```

with

```text
固定 spec 与 13 个标题各恰好一次通过
```

In `docs/getting-started/development.md` replace

```text
嵌入模式、教材页及其手机宽度排版（教材页需要网络以加载 MathJax），然后由 `assert-pages-run.mjs` 审计报告，只有恰好 9 项测试各运行一次且全部通过才算绿。
```

with

```text
嵌入模式、教材页及其手机宽度排版（教材页需要网络以加载 MathJax），以及一维实验室的加载、视图与帧切换、未预计算提示、深链接和教材第二部分每章一张嵌入图，然后由 `assert-pages-run.mjs` 审计报告，只有恰好 13 项测试各运行一次且全部通过才算绿。
```

In `docs/project/status.md` (the 能力账本 row `静态实验室（GitHub Pages）`) replace

```text
`npm run test:pages` 的 9 项浏览器测试：零 `/api`、零离站请求、只在仓库子路径下访问
```

with

```text
`npm run test:pages` 的 13 项浏览器测试（含一维实验室与教材第二部分的嵌入图）：零 `/api`、零离站请求、只在仓库子路径下访问
```

and in the same row replace

```text
只包含 `StaticCatalogSpec` 列出的组合：
```

with

```text
只包含 `StaticCatalogSpec` 列出的组合（一维为目录列出的 49 个组合）：
```

Leave the `教材站 checkpoint（2026-09-25）` section's `9 条用户路径` alone: it records that checkpoint.

- [ ] **Step 8: Docs gates, pre-commit gates, commit**

```bash
uv run --locked --group docs pytest tests/test_docs_integrity.py tests/test_mkdocs_system.py -q
uv run --locked --group docs mkdocs build --strict
uv run --locked --group docs pytest --cov=quviz --cov-report=term-missing -q
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run test
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run typecheck
```

Expected: all passed; `Documentation built in`; coverage ≥ 85 %, 0 skipped; `assert-no-skips` and `assert-coverage-scope` lines; typecheck exit 0.

```bash
git add web/pages-e2e/site.spec.ts web/scripts/assert-pages-run.mjs web/src/pagesGate.test.ts docs/reference/quality-gates.md docs/getting-started/development.md docs/project/status.md
git commit -m "$(cat <<'EOF'
test(pages): drive the 1D lab and one Part II embed per chapter on the static site

Four new titles, closed in assert-pages-run and pagesGate: the 1D lab loads
from data/ with one 1D catalogue request and no 3D data, switches views and
frames without fetching and explains a missing combination, round-trips a
deep link in lab key order, and every Part II chapter embeds a figure whose
caption numbers are readable on the stage. The 3D opening page must fetch
no 1D data, and the built textbook has 22 pages.

Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo
EOF
)"
```

---

### Task F4: Full stack — live 1D loads inside the one product smoke

Complexity: integration

**Files:**
- Modify: `web/fullstack-e2e/app.spec.ts` (helpers before the test; a 1D block before `const docsHome = await page.goto(DOCS_ORIGIN)`)
- Modify: `tests/test_check_script.py` (the `browser_contract` tuple of `test_fullstack_browser_gate_also_starts_and_exercises_mkdocs`)
- Modify: `docs/reference/quality-gates.md`, `docs/project/status.md` (fullstack wording)

**Interfaces:**
- Consumes: B's live routes `/api/one-d/stationary` and `/api/one-d/evolution` (query `exp` then parameters in catalogue order, spelled `String(v)`), the guard limits (the static combinations used here are within them), D's 1D deep link and stage hooks.
- Produces: the one fullstack title unchanged; printed request times for F7; four more literal pins.

- [ ] **Step 1: Add the helpers**

In `web/fullstack-e2e/app.spec.ts`, insert immediately before the line `test('serves the built product and completes every core scene path against FastAPI', async ({`:

```ts
/** Spec §7: each live 1D request answers within 2 s on the local machine. */
const LAB1D_REQUEST_BUDGET_MS = 2_000
/**
 * The largest static stationary combination (finite well, box 32: about 2.56e5 interior
 * points over every tridiagonal solve) and the heaviest evolution (barrier, E0 = 0.5,
 * w = 2), both on the live lattice and both in the static catalogue.
 */
const LAB1D_LOADS = [
  {
    endpoint: '/api/one-d/stationary',
    link: 'mode=lab1d&exp=finite-well&depth=20&halfwidth=1&box=32&dx=0.005&level=0&view=levels',
    query: { exp: 'finite-well', depth: '20', halfwidth: '1', box: '32', dx: '0.005' },
    view: 'levels',
  },
  {
    endpoint: '/api/one-d/evolution',
    link: 'mode=lab1d&exp=barrier&height=1&energy=0.5&width=2&view=density',
    query: { exp: 'barrier', height: '1', energy: '0.5', width: '2' },
    view: 'density',
  },
] as const

async function expectLab1dSettled(page: Page, view: string): Promise<void> {
  await expect(
    page.locator('[data-lab1d-stage][data-scene-ready]:not([data-scene-ready=""])'),
  ).toBeAttached({ timeout: API_TIMEOUT })
  await expect(page.locator(STATUS)).toHaveAttribute('data-status', 'ready', {
    timeout: API_TIMEOUT,
  })
  await expect(page.locator('[data-lab1d-stage]')).toHaveAttribute('data-view', view)
  await expect(page.locator('canvas'), 'the 1D workbench mounted a canvas').toHaveCount(0)
}

/** Request start to last response byte, as Chromium measured it. */
async function requestMilliseconds(response: Response): Promise<number> {
  await response.finished()
  const { responseEnd } = response.request().timing()
  expect(responseEnd, 'Chromium reported no timing for this request').toBeGreaterThan(0)
  return responseEnd
}

```

- [ ] **Step 2: Add the 1D block**

Insert immediately before the line `  const docsHome = await page.goto(DOCS_ORIGIN)` (it follows the existing quiet-window poll after the superposition checks):

```ts

  // The one-dimensional workbench against the live API (spec §7): the largest static
  // stationary request and the heaviest evolution request, each loaded once from a
  // fresh page. Each must answer within LAB1D_REQUEST_BUDGET_MS on this machine (the
  // measured time is printed for the status page), the 1D page asks for the 1D
  // catalogue once and never for a 3D catalogue (D17), and the stage mounts no canvas.
  for (const load of LAB1D_LOADS) {
    const apiPaths: string[] = []
    const recordApiPath = (request: Request) => {
      const path = new URL(request.url()).pathname
      if (path.startsWith('/api/')) apiPaths.push(path)
    }
    await page.goto('about:blank')
    page.on('request', recordApiPath)
    const answer = waitForApi(page, load.endpoint)
    await page.goto(`/#${load.link}`)
    const response = await answer
    await expectApiSuccessful(response, load.query)
    await expectLab1dSettled(page, load.view)
    const milliseconds = await requestMilliseconds(response)
    console.log(`fullstack 1D: GET ${load.endpoint} (${load.query.exp}) answered in ${milliseconds.toFixed(0)} ms`)
    expect(
      milliseconds,
      `${load.endpoint} for ${load.query.exp} took ${milliseconds.toFixed(0)} ms`,
    ).toBeLessThanOrEqual(LAB1D_REQUEST_BUDGET_MS)
    page.off('request', recordApiPath)
    expect(apiPaths.filter((path) => path === '/api/one-d/catalog')).toHaveLength(1)
    expect(
      apiPaths.filter((path) => path === '/api/orbitals/catalog' || path === '/api/superposition/catalog'),
      'the 1D page asked for a 3D catalogue',
    ).toEqual([])
  }

  await expect
    .poll(
      () =>
        pendingApiRequests.size === 0 &&
        Date.now() - lastObservedActivityAt >= QUIET_WINDOW_MS,
      { intervals: [100], timeout: API_TIMEOUT },
    )
    .toBe(true)
```

The existing listeners keep recording every non-2xx `/api/` response, console error and page error for the 1D loads too; the test title is unchanged (`assert-fullstack-run.mjs` allows exactly one).

- [ ] **Step 3: Pin the 1D steps as browser contracts**

In `tests/test_check_script.py`, in `test_fullstack_browser_gate_also_starts_and_exercises_mkdocs`, replace

```python
        'a[href$="textbook/01-wavefunction/"]',
        "textbook-document-swap",
    ):
```

with

```python
        'a[href$="textbook/01-wavefunction/"]',
        "textbook-document-swap",
        "'/api/one-d/stationary'",
        "'/api/one-d/evolution'",
        "[data-lab1d-stage]",
        "LAB1D_REQUEST_BUDGET_MS = 2_000",
    ):
```

Run:

```bash
uv run --locked --group docs pytest tests/test_check_script.py -k fullstack_browser_gate_also_starts -q
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run typecheck
```

Expected: `1 passed`; typecheck exit 0 (both measured while planning).

- [ ] **Step 4: Run the full-stack gate**

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && (time npm --prefix web run test:fullstack) > build/f4-fullstack.log 2>&1; echo "exit=$?" >> build/f4-fullstack.log
grep -E "fullstack 1D:|✓|✘|passed|failed|assert-fullstack-run|^real|^exit=" build/f4-fullstack.log
```

Expected: two lines `fullstack 1D: GET /api/one-d/stationary (finite-well) answered in <n> ms` and `fullstack 1D: GET /api/one-d/evolution (barrier) answered in <n> ms` with each `<n>` ≤ 2000; `1 passed`; `assert-fullstack-run: the required product-path test ran exactly once and passed; 0 skipped, flaky, unexpected, missing, duplicate, or extra tests.`; `exit=0`. The pre-M2 test took 12.5 s of its 120 s budget. Record both times for F7.

A time above 2000 ms is a performance defect, not a flaky test: re-run once to separate a cold start from a real cost; if it persists, profile the builder (B) — never raise `LAB1D_REQUEST_BUDGET_MS`.

- [ ] **Step 5: Update the fullstack prose**

In `docs/reference/quality-gates.md` replace

```text
catalog 提供的 3d complex 概率流示例、3d 等值面与默认解析叠加态；
```

with

```text
catalog 提供的 3d complex 概率流示例、3d 等值面与默认解析叠加态，再在一维工作台上从新页面各加载一次最大的静态定态组合（有限深势阱，盒长 32）与最重的静态演化组合（势垒，$E_0=0.5$、$w=2$）：每个一维请求必须在本机 2 s 内返回并打印实测耗时，一维页面只请求一次一维目录、从不请求三维目录，且不挂载 canvas；
```

and replace `不解析测试体内六段旅程与断言的 AST` with `不解析测试体内七段旅程与断言的 AST`. In `docs/project/status.md` (剩余限制, item 1) replace `钉住固定标题测试体内的六段旅程与关键断言` with `钉住固定标题测试体内的七段旅程与关键断言`.

- [ ] **Step 6: Pre-commit gates, commit**

```bash
uv run --locked --group docs pytest tests/test_docs_integrity.py tests/test_mkdocs_system.py -q
uv run --locked --group docs mkdocs build --strict
uv run --locked --group docs pytest --cov=quviz --cov-report=term-missing -q
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run test
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run typecheck
```

Expected: all green as in F3 Step 8.

```bash
git add web/fullstack-e2e/app.spec.ts tests/test_check_script.py docs/reference/quality-gates.md docs/project/status.md
git commit -m "$(cat <<'EOF'
test(fullstack): load the largest 1D stationary and evolution requests live

Inside the one product smoke: each 1D request must answer within 2 s on the
local machine (printed), the 1D page asks for the 1D catalogue once and never
for a 3D catalogue, and the stage mounts no canvas. test_check_script pins
the 1D steps so the smoke cannot silently drop them.

Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo
EOF
)"
```

---

### Task F5: Visual — one 1D stationary baseline in the pinned container

Complexity: integration

**Files:**
- Modify: `web/e2e/fixtures.ts` (two route constants, two fixture answers, header comment)
- Modify: `web/e2e/slice.spec.ts` (header comments; `LAB1D_WELL_LINK`, `lab1dStageOf`, `openLab1d`; one test appended)
- Create: `web/e2e/__screenshots__/slice.spec.ts/lab1d-infinite-well-levels.png` (generated in Docker)
- Modify: `web/scripts/assert-visual-run.mjs` (`SLICE_TESTS`, `REQUIRED_VISUAL_SOURCE_ASSERTIONS`)
- Modify: `web/src/visualGate.test.ts` (`SLICE_SOURCE_MUTATIONS`)
- Modify: `docs/reference/quality-gates.md`, `docs/getting-started/development.md`, `README.md`, `docs/project/status.md` (baseline wording)

**Interfaces:**
- Consumes: B's committed fixtures `tests/fixtures/visual/catalog-one-d.json` (byte-identical to `GET /api/one-d/catalog`) and `tests/fixtures/visual/one-d-infinite-well-dx0.25.json` (`GET /api/one-d/stationary?exp=infinite-well&width=2&dx=0.25`); D's live request spelling (`exp`, then `width`, `dx`); the stage hooks; `hideChrome`, `settled`, `screenshotOptions`, `GUIDE_SEEN_KEY`, `installApiHarness` already in the suite.
- Produces: 9 required visual titles, 8 AST-pinned positive screenshots, one new PNG; all five existing PNGs byte-unchanged.

- [ ] **Step 1: Preconditions**

```bash
ls tests/fixtures/visual/catalog-one-d.json tests/fixtures/visual/one-d-infinite-well-dx0.25.json
docker info --format "{{.ServerVersion}}"
```

Expected: both files listed; a Docker server version. If `docker info` fails, start Docker Desktop (PowerShell: `& "C:\Program Files\Docker\Docker\Docker Desktop.exe"`) and wait with a Monitor until `docker info` succeeds.

- [ ] **Step 2: Answer the 1D questions from the committed fixtures**

In `web/e2e/fixtures.ts`, after

```ts
export const SUPERPOSITION_SLICE = '/api/superposition/slice'
```

insert

```ts
export const ONE_D_CATALOG = '/api/one-d/catalog'
export const ONE_D_STATIONARY = '/api/one-d/stationary'
```

In `VISUAL_FIXTURES`, replace

```ts
  [superpositionSliceQuestion({ terms: SUPERPOSITION_TERMS['1s-2pz'], time: '8.4' })]:
    '1s2pz-t8.4-xz',
}
```

with

```ts
  [superpositionSliceQuestion({ terms: SUPERPOSITION_TERMS['1s-2pz'], time: '8.4' })]:
    '1s2pz-t8.4-xz',

  // The one-dimensional workbench: its catalogue (byte-identical to
  // GET /api/one-d/catalog) and the chapter 12 stationary payload at dx = 0.25, the
  // query spelled exactly as oneDStationaryRequest writes it (exp, then width, dx).
  [ONE_D_CATALOG]: 'catalog-one-d',
  [question(ONE_D_STATIONARY, { exp: 'infinite-well', width: '2', dx: '0.25' })]:
    'one-d-infinite-well-dx0.25',
}
```

and in the header comment replace

```ts
 * So the app talks to this module instead. Each of the six slice payloads and
 * both catalogs is served VERBATIM from `tests/fixtures/visual/`, the files
```

with

```ts
 * So the app talks to this module instead. Each of the six slice payloads, the
 * one-dimensional stationary payload and all three catalogs is served VERBATIM
 * from `tests/fixtures/visual/`, the files
```

- [ ] **Step 3: Add the 1D test**

Append at the end of `web/e2e/slice.spec.ts`:

```ts

/**
 * The 1D stationary fixture's state (`tests/fixtures/visual/one-d-infinite-well-dx0.25.json`,
 * `GET /api/one-d/stationary?exp=infinite-well&width=2&dx=0.25`): the chapter 12 grid
 * with seven interior points and therefore seven levels, ground level selected.
 */
const LAB1D_WELL_LINK = 'mode=lab1d&exp=infinite-well&width=2&dx=0.25&level=0&view=levels'

/** The 1D stage's svg: the only thing the 1D baseline is of (the 1D workbench has no canvas). */
const lab1dStageOf = (page: Page): Locator => page.locator('.qv-stage svg[role="img"]')

/**
 * Open the lab directly on a 1D deep link with the API replaced by committed fixtures.
 * Unlike `openApp`, nothing is declined on the way: the 1D workbench asks for the 1D
 * catalogue and its one payload, and never for the 3D opening scene (D16/D17).
 */
async function openLab1d(page: Page, baseURL: string | undefined, link: string): Promise<RequestLedger> {
  expect(baseURL, 'the visual suite has no baseURL (playwright.config.ts sets it)').toBeDefined()
  const ledger = await installApiHarness(page, { origin: baseURL as string })
  await page.addInitScript((key) => {
    window.localStorage.setItem(key, 'seen')
  }, GUIDE_SEEN_KEY)
  await page.goto(`/#${link}`)
  await settled(page)
  return ledger
}

test('the 1D stage draws the infinite-well levels from the committed fixture', async ({
  page,
  baseURL,
}) => {
  const ledger = await openLab1d(page, baseURL, LAB1D_WELL_LINK)
  await expect(page.locator('[data-lab1d-stage]')).toHaveAttribute('data-view', 'levels')
  await expect(page.locator('canvas'), 'the 1D workbench mounted a canvas').toHaveCount(0)
  await expect(lab1dStageOf(page)).toHaveCount(1)
  // Deliberate demo (spec §6): at Δx = 0.25 the upper levels are under-resolved, and the
  // strip saying so is part of the picture.
  await expect(page.locator('[data-lab1d-warning]').first()).toBeVisible()

  // Provenance: exactly the 1D catalogue and the one stationary payload, nothing declined
  // (no 3D opening scene, no 3D catalogue), nothing off-origin.
  expect(ledger.declined, 'the 1D page asked the API something no fixture answers').toEqual([])
  expect([...ledger.served].sort()).toEqual(['catalog-one-d', 'one-d-infinite-well-dx0.25'])
  expect(ledger.offOrigin, 'a request was addressed off the preview origin').toEqual([])

  await hideChrome(page)
  await expect(lab1dStageOf(page)).toHaveScreenshot(
    'lab1d-infinite-well-levels.png',
    screenshotOptions(),
  )
  expect(ledger.offOrigin, 'a request escaped while the frame was being compared').toEqual([])
})
```

The callback stays linear at the top level and awaits its screenshot directly, which is the shape the AST audit requires of a required test.

- [ ] **Step 4: Make the new title required and its screenshot audited**

In `web/scripts/assert-visual-run.mjs`, replace

```js
  'the comparison rejects a two-percent plane-extent error beyond the AA fringe',
])
```

with

```js
  'the comparison rejects a two-percent plane-extent error beyond the AA fringe',
  'the 1D stage draws the infinite-well levels from the committed fixture',
])
```

and in `REQUIRED_VISUAL_SOURCE_ASSERTIONS[SLICE_SPEC]` replace

```js
      label: 'the geometry negated screenshot control',
    },
  ]),
```

with

```js
      label: 'the geometry negated screenshot control',
    },
    {
      key: screenshotKey(
        SLICE_TESTS[7],
        false,
        'lab1d-infinite-well-levels.png',
        'screenshotOptions',
      ),
      label: 'the 1D stage positive screenshot',
    },
  ]),
```

In `web/src/visualGate.test.ts`, in `SLICE_SOURCE_MUTATIONS`, replace

```ts
    'geometryRejectionOptions()',
    'notAuditedOptions()',
    'the geometry negated screenshot control',
  ],
] as const
```

with

```ts
    'geometryRejectionOptions()',
    'notAuditedOptions()',
    'the geometry negated screenshot control',
  ],
  [
    REQUIRED_VISUAL_TESTS[SLICE_SPEC]![7]!,
    'screenshotOptions()',
    'notAuditedOptions()',
    'the 1D stage positive screenshot',
  ],
] as const
```

Run:

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run typecheck
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && cd web && npm exec --no -- vitest run src/visualGate.test.ts src/guards.test.ts
```

Expected: typecheck exit 0; `2 passed` test files (measured while planning: `229 passed`, including `fails when "the 1D stage draws…" loses the 1D stage positive screenshot` and `accepts the committed slice and WebGL source`).

- [ ] **Step 5: Update the suite's own documentation of its baselines**

In `web/e2e/slice.spec.ts` (header comment) replace

```ts
 *                        Bohr period apart: the positive control the negative
 *                        one is only meaningful against.
```

with

```ts
 *                        Bohr period apart: the positive control the negative
 *                        one is only meaningful against.
 *   lab1d-infinite-well-levels
 *                        the one-dimensional workbench draws SVG, not WebGL:
 *                        the chapter 12 infinite well at dx = 0.25, seven
 *                        levels between two hatched walls, each psi with as
 *                        many nodes as its index, under the deliberate-demo
 *                        warning strip. It pins the stage's geometry and its
 *                        insets from the (hidden) chrome.
```

replace

```ts
 * Five Linux/SwiftShader PNGs are committed in `e2e/__screenshots__/`. Every
 * file is 1280 x 800 = 1024000 pixels -- the full-bleed canvas IS the
```

with

```ts
 * Six Linux/SwiftShader PNGs are committed in `e2e/__screenshots__/`: five
 * of the WebGL canvas and one of the 1D stage's svg. Every file is 1280 x 800
 * = 1024000 pixels -- the full-bleed canvas (or 1D stage) IS the
```

replace

```ts
 *      -z at t = 8.4, no DOM chrome in any frame -- and re-measures the
```

with

```ts
 *      -z at t = 8.4, the 1D stage's seven levels between two hatched
 *      walls under its warning strip with every label a glyph (no tofu
 *      boxes), no DOM chrome in any frame -- and re-measures the
```

and replace

```ts
 * **Only the canvas is compared.** The scene is WebGL; every panel is a DOM
```

with

```ts
 * **Only the canvas (in 1D, the stage svg) is compared.** The scene is WebGL;
 * every panel is a DOM
```

Re-run `cd web && npm exec --no -- vitest run src/visualGate.test.ts` (Node prefix): still all passed (the audit parses the file).

- [ ] **Step 6: Generate the baseline in the pinned container**

```bash
git status --short web/e2e/__screenshots__
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && (time pwsh -NoProfile -File scripts/visual-docker.ps1 -Mode update) > build/f5-visual-update.log 2>&1; echo "exit=$?" >> build/f5-visual-update.log
grep -E "visual-docker|✓|✘|passed|failed|assert-visual-run|^real|^exit=" build/f5-visual-update.log
git status --short web/e2e/__screenshots__
```

Expected:
- the first `git status` prints nothing;
- the log shows `visual-docker: image Node v24.… satisfies engines …`, an update run (bare `--update-snapshots` is `changed` in Playwright 1.62: only missing or mismatching baselines are written), then the check run with `9 passed` and `assert-visual-run: all 9 required tests in 2 e2e spec file(s) passed with their required visual assertions, compared against committed baselines (updateSnapshots = none).`, and `exit=0`;
- the last `git status` prints exactly `?? web/e2e/__screenshots__/slice.spec.ts/lab1d-infinite-well-levels.png`. Any ` M` on an existing PNG means the 3D rendering changed: stop — the five canvas baselines must not move in M2 (spec §7 视觉); find what changed in D's shell.

A check-run failure right after the update means the SVG stage renders nondeterministically (a ResizeObserver race, a font fallback, an animation): find what moves; never widen `COMPARISON`.

- [ ] **Step 7: Self-check the PNG, then hand it to the controller**

Open the PNG with the Read tool and check every row; the controller repeats this check before accepting the task:

| Criterion | Must show |
|---|---|
| Frame | exactly 1280 × 800, background `#0e0f11`, no panel, button, header, legend, time pill or backdrop blur |
| Walls | two hatched vertical bands at the left and right ends of the x axis, labelled 「无限高墙」 |
| Levels | seven horizontal level lines, spacing growing upward; the top one near 30.78 Ha on the energy axis (spec §6: E₇ = 30.782073), all below 2/Δx² = 32 |
| States | each level carries ψ drawn on it with 0, 1, …, 6 sign changes from bottom to top; the note 「纵向比例任意」 |
| Warning | the strip at the top of the plot area with ⚠ and the deliberate-demo note, not cut off |
| Text | every Chinese label drawn as glyphs (no tofu boxes), nothing clipped at the plot edges |
| Canvas | none (the page has 0 `<canvas>`) |

Any mismatch is a rendering defect in C/D: fix it there, delete the PNG, and repeat Step 6. Never commit a PNG that fails a row.

- [ ] **Step 8: Update the baseline wording in the docs**

In `docs/reference/quality-gates.md` replace

```text
`1s2pz-t0` / `-t8.4` 是相差半个 Bohr 周期的两张）
```

with

```text
`1s2pz-t0` / `-t8.4` 是相差半个 Bohr 周期的两张；另有一张一维舞台基线 `lab1d-infinite-well-levels`：一维工作台没有 canvas，截图对象是 `.qv-stage` 中的舞台 svg，同样在隐藏全部浮层后按 `1280×800` 比较）
```

replace `（六份切片 payload 与两份 catalog 逐字节取自` with `（六份切片 payload、一份一维定态 payload 与三份 catalog 逐字节取自`, replace `钉住 2 个 spec、8 个必需测试标题及其恰好一次执行` with `钉住 2 个 spec、9 个必需测试标题及其恰好一次执行`, replace `把 7 条正向截图比较、` with `把 8 条正向截图比较、`, and replace `重写五张 PNG 并立即再比较一次。` with `重写有变化或缺失的 PNG 并立即再比较一次。`.

In `docs/getting-started/development.md` replace

```text
`web/playwright.config.ts` 在非 Linux 上直接拒绝加载：五张基线是固定镜像里 SwiftShader 的像素。
```

with

```text
`web/playwright.config.ts` 在非 Linux 上直接拒绝加载：六张基线（五张画布切片与一张一维 SVG 舞台）是固定镜像里渲染出的像素。
```

In `README.md` replace `并在提交前逐张人工检查重写的五张基线。` with `并在提交前逐张人工检查重写或新增的基线。`. In `docs/project/status.md` (剩余限制, item 1) replace `但五张像素基线仍只覆盖固定 Linux/Chromium/SwiftShader 的切片主路径；` with `但像素基线（五张切片画布与一张一维舞台）仍只覆盖固定 Linux/Chromium/SwiftShader；`.

- [ ] **Step 9: Pre-commit gates, commit**

```bash
uv run --locked --group docs pytest tests/test_docs_integrity.py tests/test_mkdocs_system.py tests/test_declared_versions.py -q
uv run --locked --group docs mkdocs build --strict
uv run --locked --group docs pytest --cov=quviz --cov-report=term-missing -q
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run test
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run typecheck
```

Expected: all green. The Docker check run in Step 6 is the rendering gate.

```bash
git add web/e2e/fixtures.ts web/e2e/slice.spec.ts web/e2e/__screenshots__/slice.spec.ts/lab1d-infinite-well-levels.png web/scripts/assert-visual-run.mjs web/src/visualGate.test.ts docs/reference/quality-gates.md docs/getting-started/development.md README.md docs/project/status.md
git commit -m "$(cat <<'EOF'
test(visual): pin the 1D infinite-well stage as a required Docker baseline

The visual harness answers /api/one-d/catalog and the dx = 0.25 stationary
query from the committed fixtures; the new required title screenshots the
stage svg after hiding the chrome and asserts that the 1D page asks for
nothing else. The five canvas baselines are unchanged; the new PNG was
generated in the pinned image and checked row by row.

Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo
EOF
)"
```

---

### Task F6: ADR-0006 and the milestone documents

Complexity: mechanical

**Files:**
- Create: `docs/adr/0006-one-dimensional-lab.md`
- Modify: `docs/adr/index.md`, `mkdocs.yml` (决策记录 nav only)
- Modify: `docs/project/status.md`, `docs/project/roadmap.md`, `tests/test_docs_integrity.py`
- Modify: `README.md`, `CONTRIBUTING.md`
- Verify (fallback edit only if stale): `docs/index.md`, `docs/references/source-map.md`

**Interfaces:**
- Consumes: the delivered A–E features (Step 1 evidence).
- Produces: the checkpoint strings `当前 checkpoint 是 M2 一维数值实验室 checkpoint（<CHECKPOINT_DATE>）` (status) and `当前 checkpoint：M2 一维数值实验室（<CHECKPOINT_DATE>）` (roadmap), pinned by the test; the section `## M2 一维数值实验室 checkpoint（<CHECKPOINT_DATE>）` that F7 appends its measured table to. `<CHECKPOINT_DATE>` is the output of `date +%F` in Step 1, used verbatim everywhere below.

- [ ] **Step 1: Evidence for every claim, and the checkpoint date**

```bash
date +%F
uv run --locked --no-sync python -c "from quviz.lab1d.catalog import EXPERIMENTS; print(len(EXPERIMENTS), sum(e.kind == 'stationary' for e in EXPERIMENTS))"
grep -n "SPEC_FORMAT" src/quviz/export/catalog_spec.py
ls src/quviz/solvers src/quviz/physics/one_dimensional.py src/quviz/api/one_d.py src/quviz/lab1d
ls docs/textbook/1[2-8]-*.md
grep -c 'class="quviz-figure"' docs/textbook/1[2-8]-*.md
grep -n 'ReviewPin("1[2-8]-' tests/test_textbook.py | wc -l
grep -n "PART_II_FIGURE_NUMBERS" tests/test_textbook.py | head -1
grep -rln "deliberate" tests/*.py | head -3
grep -rln "WorkbenchSwitch" web/src/components | head -2
grep -n "1D 网格契约\|数值 TDSE 的概率流属 M2\|现在 M2 是下一步" docs/project/status.md
grep -n "1D/2D/3D TISE/TDSE" docs/index.md
grep -n "尚待 M2" docs/references/source-map.md
```

Expected: the date (use it as `<CHECKPOINT_DATE>`); `11 5`; `quviz-static-spec/2`; the solver, reference, route and `lab1d` files; seven chapter files, each with at least 3 figures; a non-zero Part II review-pin count; the registry line; at least one test file mentioning deliberate demos; `WorkbenchSwitch`; the three stale status phrases (they are about to change); ideally nothing for the last two greps (E's edits). If a feature has no evidence, delete its clause from the text below rather than claiming it.

- [ ] **Step 2: ADR-0006**

Create `docs/adr/0006-one-dimensional-lab.md`:

```markdown
# ADR-0006：一维数值实验室

- 状态：Accepted
- 日期：2026-09-26

## 背景

M2 交付一维 TISE/TDSE 数值实验室与教材第二部分（第 12–18 章）。第一部分的氢样态有解析公式；这里的每个数都来自网格上的数值求解，所以读者除了“算出了什么”，还要看到“错了多少、怎么知道”。[ADR-0001](0001-core-renderer-boundary.md) 规定物理只在 Python 中计算，[ADR-0005](0005-static-hosting.md) 规定 GitHub Pages 上只有预计算组合。完整的设计与评审裁决在 `design/specs/2026-09-26-m2-1d-lab-design.md`。

## 决策

1. **数据路径**：一维数据走新的 GET 路由 `/api/one-d/catalog`、`/api/one-d/stationary`、`/api/one-d/evolution`，静态导出沿用 ADR-0005 的 ASGI 逐字回放，manifest 格式不变。路由段只含小写字母与连字符，因为静态实验室只接受两段 `[a-z-]+` 的请求键；实验选择参数名为 `exp`，放在查询串第一位，与深链接同名。
2. **单位**：电子的原子单位，$\hbar=m_e=1$：长度用 bohr，能量用 Ha，时间用 $\hbar/E_h$，一维波函数用 bohr$^{-1/2}$；字段名沿用 `_bohr`、`_hartree`、`_au` 后缀。
3. **不连续势**：取精确格平均，并要求每个跳变点与盒边都落在格点上，否则请求以 422 拒绝；分辨率参数是 $\Delta x$，格点数 $N$ 只是读数。跳变不在格点上时，$O(\Delta x^2)$ 误差常数随跳变在格内的位置变号，观测阶与 Richardson 外推随之失效。
4. **能级命名**：Dirichlet 实验的 `level` 是从 0 起的能量序，必须等于离散节点数；请求的相邻能级间隙小于 $10^{-8}$ Ha 时拒绝。环（周期网格）上的 $\pm m$ 简并对，在对角化动量（复基）或宇称（实基）之后按目录固定的顺序命名，而不是按“第几个本征向量”。
5. **时间推进与诊断**：Crank–Nicolson 推进 $H-E_{\mathrm{ref}}$（$E_{\mathrm{ref}}$ 为初态的 $\langle H\rangle$），相位 $e^{-iE_{\mathrm{ref}}t}$ 只在输出帧上解析补回 [@crank1947]；分裂算符按 Strang 顺序 $V/2$–$T$–$V/2$，动能步在 FFT 空间精确 [@feit1982-spectral]。范数、能量、连续性残差与盒壁带概率逐步计算，每一帧报告帧间隔内所有步的最大值；连续性残差对未补相位的迭代量计算，尺度对整次运行固定。
6. **单一真值源**：实验目录（参数、实时格点、静态取值、题注数与故意演示）只在 Python 中定义，经 `/api/one-d/catalog` 发布；前端控件、静态能力覆盖层、请求枚举器与教材深链接校验器都读它。判定与警告（ok/warn/error、盒子旗标、分辨率、触墙、步长、收敛阶）由服务端计算，前端逐字显示，警告带在嵌入模式中同样可见。
7. **外壳**：一维工作台的舞台是 SVG。一维时不挂载 WebGL 画布，也不挂载三维的时间胶囊、图例、查找与目录加载；三维场景的失败状态只属于三维，不外溢到一维。
8. **可加的误差账本**：网格估计 $=E(\Delta x,X)-E_R(X)$，盒子估计 $=E_R(X)-E_R(2X)$，两盒都用 Richardson 外推值，所以两项之和 $=E(\Delta x,X)-E_R(2X)$，近似等于实际误差，差值是外推残差。
9. **陈旧数据**：完整构建把输入指纹写入 `build/pages/data/inputs.json`（`--skip-data` 保留整个 `data/`）；`--skip-data` 在删除任何东西之前重算并比对，不一致即拒绝。两种构建都把指纹写入 `build/pages-build.json`。

## 原因

- 与三维场景共用一条解码与回放路径：实时、开发与 Pages 三种模式读同一份载荷，逐字回放继续保证静态文件与实时响应字节一致；
- 一维求解本身很便宜，但判定（收敛阶、盒子误差、守恒量）是物理，只能有一份实现；
- 跳变落在格点上、固定尺度的连续性残差与逐步最大值，都是评审中复算出的失效方式的直接对策：不这样做，教材图上的收敛阶、守恒账本或触墙时刻会是错的；
- M2 的每个提交都会改变预计算数据，没有输入指纹时 Pages 浏览器门禁可能在旧数据上变绿。

## 后果

- 载荷确定，不含计算耗时等随运行变化的字段；实时模式由前端测量并显示本机往返耗时，静态模式显示“预计算”；
- 教材站只有目录列出的 49 个静态组合加 1 个目录，请求键从 1242 个增加到 1292 个；实时格点上的其他组合在静态站显示“未预计算”及最近的预计算组合，任意参数仍需本地 `quviz serve`；
- 实时请求受工作量守卫约束：定态单个请求内全部三对角求解的内点数之和不超过 $4\times10^5$，Crank–Nicolson 的点数乘步数不超过 $2.5\times10^7$，分裂算符不超过 4096 点与 $2\times10^4$ 步；
- 视觉像素门禁新增一张一维舞台基线，三维的五张画布基线不变。

## 未采用的方案

- 浏览器端求解器：违反 ADR-0001，会在浏览器里形成第二份物理实现；
- 单独的数据目录（例如 `build/pages/data1d/`）：`--skip-data` 会删除它，它也脱离 manifest、内容哈希与逐字回放，实时与静态模式要各写一套加载代码；
- `/api/lab1d/…` 这类路由名：路由段含数字，静态实验室校验请求键时会拒绝整个 manifest，整站无法启动；
- 允许跳变落在任意位置：误差常数随位置在正负之间变化，收敛阶与 Richardson 外推失效；
- 设计初稿中不可加的误差账本：网格估计与盒子估计在不同条件下测得，两者相加并不近似实际误差（谐振子盒长 3、$\Delta x=0.4$、$n=3$：$-0.166+0.129=-0.037$，而实际误差是 $-0.0012$）。
```

In `docs/adr/index.md`, after `- [ADR-0005：静态托管与预计算目录](0005-static-hosting.md)` add the line

```markdown
- [ADR-0006：一维数值实验室](0006-one-dimensional-lab.md)
```

In `mkdocs.yml`, after the line `          - ADR-0005 静态托管与预计算目录: adr/0005-static-hosting.md` add

```yaml
          - ADR-0006 一维数值实验室: adr/0006-one-dimensional-lab.md
```

Every number in the ADR is quoted from the spec (§3 D4, D22; §4.2 guards; §4.3 key counts).

- [ ] **Step 3: Pin the new checkpoint first (RED)**

In `tests/test_docs_integrity.py`, `test_status_names_the_checkpoint_the_roadmap_names_and_records_open_follow_ups`, replace the docstring

```python
    """The status page is the project's source of truth: it must not open by
    calling Phase 0 the current pause point while the roadmap says the textbook
    checkpoint is current, and the final review's open items stay recorded."""
```

with

```python
    """The status page is the project's source of truth: it must name the same
    current checkpoint as the roadmap (M2, the one-dimensional lab), not Phase 0
    or the textbook site, and the final review's open items stay recorded."""
```

replace

```python
    assert "当前 checkpoint：教材站（2026-09-25）" in roadmap  # noqa: RUF001
```

with (using the Step 1 date)

```python
    assert "当前 checkpoint：M2 一维数值实验室（<CHECKPOINT_DATE>）" in roadmap  # noqa: RUF001
```

and replace

```python
    assert "当前 checkpoint 是教材站 checkpoint（2026-09-25）" in status  # noqa: RUF001
```

with

```python
    assert "当前 checkpoint 是 M2 一维数值实验室 checkpoint（<CHECKPOINT_DATE>）" in status  # noqa: RUF001
    assert "现在 M2 是下一步" not in status
```

Run: `uv run --locked --group docs pytest tests/test_docs_integrity.py -k checkpoint -q`
Expected: `1 failed` on the roadmap assertion (the docs still name the textbook checkpoint).

- [ ] **Step 4: `docs/project/status.md`**

Replace

```text
当前 checkpoint 是教材站 checkpoint（2026-09-25），
    建在它之上，见下一节与[开发路线图](roadmap.md)。
```

with

```text
当前 checkpoint 是 M2 一维数值实验室 checkpoint（<CHECKPOINT_DATE>），
    建在它与教材站 checkpoint（2026-09-25）之上，见下两节与[开发路线图](roadmap.md)。
```

Replace `M2–M6 当时保持暂停；现在 M2 是下一步，M2–M6 均未交付，不得从本页推断为已交付。` with `M2–M6 当时保持暂停；M2 现已交付（见下一节），M3–M6 均未交付，不得从本页推断为已交付。`

Insert immediately before `## 教材站 checkpoint（2026-09-25）`:

```markdown
## M2 一维数值实验室 checkpoint（<CHECKPOINT_DATE>）

在教材站 checkpoint 之上，M2 交付一维 TISE/TDSE 数值实验室与教材第二部分；决定记录在 [ADR-0006](../adr/0006-one-dimensional-lab.md)。

**数值核心**（`quviz.solvers`、`quviz.physics.one_dimensional`）

- 网格提供权重、内积与范数，以及 Dirichlet 与周期两种三点 Laplacian；`from_spacing` 要求 $\Delta x$ 整除盒长。
- 不连续势取精确格平均，跳变与盒边必须落在格点上；另有单侧逐点取样作教学对照。
- Dirichlet 本征求解的能级序号必须等于节点数；Richardson 阶梯报告观测阶，盒长加倍给出盒子估计，网格与盒子两项误差可加。
- 环上的 $\pm m$ 简并对按动量或宇称定标，不按“第几个本征向量”命名。
- Crank–Nicolson（Dirichlet 与周期）推进 $H-E_{\mathrm{ref}}$；Strang 分裂算符在 FFT 空间精确处理动能。范数、能量、连续性残差与盒壁带概率逐步计算、按帧取最大值；分区概率与流过切割点的累积通量满足离散恒等式。
- 解析参照独立于求解器：无限深势阱（连续与离散精确谱）、谐振子、有限深势阱、双势阱、方势垒透射及其动量平均、自由与周期化高斯、相干态、环与两能级拍频。

**实验目录与路由**：`quviz.lab1d` 定义 11 个实验（5 个定态、6 个演化），经 `/api/one-d/catalog`、`/api/one-d/stationary`、`/api/one-d/evolution` 发布。参数必须齐全且落在实时格点上，否则 422；每个请求先过工作量守卫；载荷带完整的数值出处、参照、判定与警告，同一请求两次构建逐字节相同。

**静态导出**：静态规格升为 `quviz-static-spec/2`，新增 `one_d` 节；导出器另写出 `catalog-one-d.json`，请求键从 1242 个增加到 1292 个（49 个一维静态组合加 1 个目录）。完整构建把输入指纹写入 `data/inputs.json`，输入变化后 `--skip-data` 拒绝陈旧数据。

**一维工作台**：顶栏的「氢原子 / 一维」切换；SVG 舞台（0 个 canvas）画势、能级、波函数与密度，定态有能级、状态、收敛与误差账本视图，演化有密度、可观测量与诊断视图；有限时钟（121 帧，从不自动播放）；可信度卡片与警告带（嵌入模式同样可见）；深链接 `mode=lab1d`。三维工作台的行为、请求台账与像素基线不变。

**教材第二部分**：第 12–18 章（网格与无限深势阱、谐振子、有限深势阱、波包与 Crank–Nicolson、双势阱、势垒散射、周期边界与分裂算符），每章都有一维交互图。图注里的每个数都登记在数值钉注册表中，由调用构建器的测试在目录设置下复算；每章与受影响的第一部分页面都经过独立的物理审校。

**对外动作（未执行，需维护者确认）**：推送分支、合并到 master、发布教材站。

```

In the 能力账本, replace the row

```text
| 1D 网格契约 | 坐标、间距和边界测试通过 | 还没有 TISE/TDSE 求解器 |
```

with

```text
| 一维 TISE/TDSE 数值实验室（M2） | 网格权重与内积、格平均且跳变在格点上、三对角本征求解（序号 = 节点数）、Richardson 阶与可加的网格/盒子误差账本、环的简并定标、Crank–Nicolson 与 Strang 分裂算符的时间阶、逐步最大值的范数/能量/连续性账本与通量恒等式，均对照解析参照或独立数值积分测试；49 个静态组合全部经路由返回 200，每个组合的警告集合等于故意演示规范表；前端一维工作台单测、`test:pages` 的一维测试、`test:fullstack` 的实时加载与一张一维像素基线 | 只有一维：没有吸收边界、二维/三维求解与径向 Coulomb（M3）；教材站只有目录列出的 49 个组合，其余实时格点组合需本地 `quviz serve`；实时请求受工作量守卫约束 |
```

(If an earlier part already rewrote that row, replace the rewritten row instead.) In the row `概率密度、相位与定态概率流` replace `数值 TDSE 的概率流属 M2` with `一维数值 TDSE 的连续性残差与通量随 M2 交付（见一维行），二维/三维属 M3`.

In `## 剩余限制`, append these three items after the last numbered item, continuing its numbering:

```text
一维像素基线只有一张（无限深势阱 $\Delta x=0.25$ 的能级视图）；演化视图、其他一维实验与移动视口的画面只由 SVG 几何单测与 Pages 浏览器测试覆盖，没有像素比较；
全栈门禁在实时模式下只加载两个一维请求（最大的静态定态组合与最重的静态演化组合）；实时格点上的其他组合只由服务端的格点测试与工作量守卫的 limit/limit+1 测试覆盖，没有浏览器加载；
一维实验室没有吸收边界：势垒与自由波包依靠足够大的计算盒，波包触及计算盒壁时由盒壁带概率报告，而不是被吸收。
```

- [ ] **Step 5: `docs/project/roadmap.md`**

Replace

```markdown
!!! info "当前 checkpoint：教材站（2026-09-25）"

    在 Phase 0 checkpoint（M0R、M1、切片、浏览器产品路径与文档系统收口）之上，教材站 checkpoint
    交付了 GitHub Pages 静态实验室、Weather Lab 式界面与 `learn/` 教材。下一步是 M2（一维 TISE/TDSE
    数值实验室），它将另立设计文档后开始；M3–M6 仍待开发。路线图描述的是目标，不是当前产品能力。
```

with

```markdown
!!! info "当前 checkpoint：M2 一维数值实验室（<CHECKPOINT_DATE>）"

    在教材站 checkpoint（2026-09-25）之上，M2 交付了一维 TISE/TDSE 数值实验室（实验室的「一维」工作台与
    `/api/one-d/*` 路由）与教材第二部分（第 12–18 章）。下一步是 M3（二维、径向与受控三维求解），
    它将另立设计文档后开始；M4–M6 仍待开发。路线图描述的是目标，不是当前产品能力。
```

Replace the heading `## M2：1D TISE / TDSE 数值实验室（下一步）` with `## M2：1D TISE / TDSE 数值实验室（<CHECKPOINT_DATE> 完成）`, and after that section's bullet `- 范数、能量与连续性残差随时间展示 [@crank1947; @feit1982-spectral]。` insert a blank line and:

```markdown
已交付：11 个实验（无限深势阱、谐振子、有限深势阱、双势阱、环；势阱叠加、自由波包、环上波包、相干态、势垒、双势阱隧穿）经 `/api/one-d/*` 发布，教材站预计算其中 49 个组合；每个能量都带 Richardson 收敛阶与可加的网格/盒子误差账本，每段演化逐步报告范数、能量与连续性残差。决定记录在 [ADR-0006](../adr/0006-one-dimensional-lab.md)，实测结果见[当前状态](status.md)。
```

Keep the following paragraph (the `mocquin2022-fdm` / `numpy-sliding-window` citations must stay cited somewhere in prose).

- [ ] **Step 6: `README.md` and `CONTRIBUTING.md`**

In `README.md` replace `它仍不代表通用 TISE/TDSE、一般叠加态采样或多电子求解器已经完成。` with

```text
M2 另交付一维 TISE/TDSE 数值实验室：有限深势阱、谐振子、双势阱、势垒与环上的数值本征求解（Richardson 收敛阶与网格/盒子误差账本），以及 Crank–Nicolson 与分裂算符的时间推进（范数、能量与连续性残差逐步报告）。它仍不代表二维/三维 TISE/TDSE、一般叠加态采样或多电子求解器已经完成。
```

replace

```text
- 根路径是全屏 3D 实验室的**静态教学版**：
```

with

```text
- 根路径是实验室的**静态教学版**（「氢原子」三维工作台与「一维」数值工作台）：
```

replace

```text
- `learn/` 是教材：按学习顺序排列的章节、公式、引用、思考题。每章的交互图都可以一键在实验室中打开。
```

with

```text
- `learn/` 是教材：按学习顺序排列的章节、公式、引用、思考题；第一部分讲氢原子，第二部分（第 12–18 章）讲一维数值求解。每章的交互图都可以一键在实验室中打开。
```

and in the project tree replace

```text
│   ├── solvers/       # 数值网格与后续 TISE/TDSE 扩展点
```

with

```text
│   ├── solvers/       # 一维网格、势、本征求解与时间推进
│   ├── lab1d/         # 一维实验目录、载荷模型与构建器
```

In `CONTRIBUTING.md` (section `## 提交前`) replace

```text
或会改变这些请求答案的服务端场景构建与路由。
```

with

```text
或会改变这些请求答案的服务端场景构建与路由（含一维的实验目录与构建器 `src/quviz/lab1d/`、求解器 `src/quviz/solvers/` 与路由 `src/quviz/api/one_d.py`）。
```

and replace

```text
只在改动了画进画布的内容（场景组件、着色器、配色、相机）时运行：
```

with

```text
只在改动了画进画布的内容（场景组件、着色器、配色、相机）或一维舞台（`web/src/components/lab1d/`）时运行：
```

If Part B already reworded the first sentence for BD-1, add the same parenthesis to B's wording; every pinned trigger word (导出器, 目录规格, 请求枚举器, 请求构造, 场景构建与路由, `test:pages`, `--skip-data`, `visual-docker.ps1`, 画进画布) must remain.

- [ ] **Step 7: Part E's M2-stale sentences (verify; fallback only)**

Part E owns these lines (spec §4.5); edit them only if Step 1 showed E left them. If the `docs/index.md` grep printed the sentence, replace

```text
1D/2D/3D TISE/TDSE、一般叠加态与多电子采样、完整点群与 SALC、分子轨道和实验前向模型仍属于路线图。
```

with

```text
二维/三维 TISE/TDSE、一般叠加态与多电子采样、完整点群与 SALC、分子轨道和实验前向模型仍属于路线图；一维 TISE/TDSE 数值实验室已随 M2 交付（教材第二部分）。
```

If the `source-map.md` grep printed the row, replace

```text
| TISE/TDSE 方法路线 | [@crank1947; @feit1982-spectral] | 尚待 M2：收敛、范数、能量、连续性 | 文献存在不等于求解器已实现 |
```

with

```text
| TISE/TDSE 方法路线 | [@crank1947; @feit1982-spectral] | 一维（M2）：`tests/test_one_d_eigen.py`（收敛阶、盒子估计）、`tests/test_one_d_propagate.py`（范数、能量、连续性、通量） | 只有一维；二维/三维与径向 Coulomb 属 M3 |
```

Before using that row, confirm both test files exist (`ls tests/test_one_d_eigen.py tests/test_one_d_propagate.py`; spec §7 names them); mention either fallback in the report as a Part E miss.

- [ ] **Step 8: GREEN and the docs gates**

```bash
uv run --locked --group docs pytest tests/test_docs_integrity.py tests/test_mkdocs_system.py tests/test_bibliography.py tests/test_declared_versions.py tests/test_citation_gates.py -q
uv run --locked ruff check tests/test_docs_integrity.py
uv run --locked ruff format --check tests/test_docs_integrity.py
uv run --locked --group docs python scripts/render_reference_index.py --check
uv run --locked --group docs mkdocs build --strict
git diff --stat
```

Expected: all passed (measured while planning with a stand-in date on the pre-M2 tree: `563 passed` for the first command); `All checks passed!`; `1 file already formatted`; the `--check` exits 0; `Documentation built in`; `git diff --stat` lists exactly the files of this task. `grep -rn "github.io" docs/` must print nothing new.

- [ ] **Step 9: Pre-commit gate, commit**

```bash
uv run --locked --group docs pytest --cov=quviz --cov-report=term-missing -q
```

Expected: passed, 0 skipped, coverage ≥ 85 %.

```bash
git add docs/adr/0006-one-dimensional-lab.md docs/adr/index.md mkdocs.yml docs/project/status.md docs/project/roadmap.md tests/test_docs_integrity.py README.md CONTRIBUTING.md
git commit -m "$(cat <<'EOF'
docs: record the M2 checkpoint, ADR-0006 and the one-dimensional capabilities

ADR-0006 records the 1D lab decisions and the rejected alternatives. status
and roadmap name the M2 checkpoint (pinned by test_docs_integrity), the
capability ledger gains the 1D row and the remaining limits its three open
items; README and CONTRIBUTING describe the 1D workbench and its commit-time
triggers.

Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo
EOF
)"
```

(Add `docs/index.md` / `docs/references/source-map.md` to `git add` only if Step 7 changed them.)

---

### Task F7: Local final check in the spec's order, with recorded wall times

Complexity: mechanical

**Files:**
- Modify: `docs/project/status.md` (measured table at the end of `## M2 一维数值实验室 checkpoint（<CHECKPOINT_DATE>）`, before `**对外动作（未执行，需维护者确认）**`; the React/Three.js ledger row's visual count)

**Interfaces:**
- Consumes: F1–F6 committed; Docker Desktop running.
- Produces: the recorded verdict and the list of outward actions for the user.

- [ ] **Step 1: Clean tree, untouched workflows**

```bash
git status --short
git diff master --stat -- .github/
```

Expected: no output from either (no workflow change: the `node-version` counts and the eight `pages.yml` steps stand).

- [ ] **Step 2: Run the six gates in the spec §7 order (each in the background, timed)**

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && (time pwsh -NoProfile -File scripts/check.ps1) > build/f7-1-check.log 2>&1; echo "exit=$?" >> build/f7-1-check.log
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && (time npm --prefix web run typecheck) > build/f7-2-typecheck.log 2>&1; echo "exit=$?" >> build/f7-2-typecheck.log
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && (time uv run --locked --no-sync python scripts/build_pages.py) > build/f7-3-build.log 2>&1; echo "exit=$?" >> build/f7-3-build.log
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && (time npm --prefix web run test:pages) > build/f7-4-pages.log 2>&1; echo "exit=$?" >> build/f7-4-pages.log
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && (time npm --prefix web run test:fullstack) > build/f7-5-fullstack.log 2>&1; echo "exit=$?" >> build/f7-5-fullstack.log
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && (time pwsh -NoProfile -File scripts/visual-docker.ps1 -Mode check) > build/f7-6-visual.log 2>&1; echo "exit=$?" >> build/f7-6-visual.log
```

Run them one after another, never in parallel (the build and the browser suites share `build/` and ports). After each, check its log ends with `exit=0` before starting the next. Expected key lines:

| Log | Expected |
|---|---|
| `f7-1-check.log` | `All checks passed!`, `… files already formatted`, `Success: no issues found in <n> source files`, pytest `<n> passed` with no `skipped`, `Required test coverage of 85% reached. Total coverage: <xx.xx>%`, `Documentation built in`, `assert-no-skips: <n> tests in <m> spec files, all passed, 0 skipped, 0 todo.`, `assert-coverage-scope: all <k> meet the per-file thresholds …`, `✓ built in` |
| `f7-2-typecheck.log` | no diagnostics, `exit=0` |
| `f7-3-build.log` | the F2 Step 2 lines: `1292 requests`, `status counts: {200: 1291, 422: 1}`, `site ready`; then run F2's `verify_pages_data.py` again: `verify_pages_data: OK` |
| `f7-4-pages.log` | `13 passed`, `assert-pages-run: all 13 required Pages tests ran exactly once and passed; …` |
| `f7-5-fullstack.log` | the two `fullstack 1D: …` lines (each ≤ 2000 ms), `1 passed`, `assert-fullstack-run: the required product-path test ran exactly once and passed; …` |
| `f7-6-visual.log` | `visual-docker: image Node v24.… satisfies engines …`, `9 passed`, `assert-visual-run: all 9 required tests in 2 e2e spec file(s) passed with their required visual assertions, compared against committed baselines (updateSnapshots = none).` |

Each log's `real` line is that gate's wall time. If any gate fails, stop: diagnose the root cause per CLAUDE.md, fix it in the owning files with a failing-first test, commit, and restart this step from gate 1. Never record a partial pass.

- [ ] **Step 3: Record the results**

Insert, in `docs/project/status.md`, directly before `**对外动作（未执行，需维护者确认）**：推送分支、合并到 master、发布教材站。`:

```markdown
本树最终实测（<CHECKPOINT_DATE>，Windows 11、CPython 3.12、同一工作树；按设计文档 §7 的顺序执行，耗时为墙钟时间）：

| 门禁 | 结果 | 耗时 |
|---|---|---|
| `scripts/check.ps1` | ruff、format、mypy strict（<n> 个源文件）通过；Python <n> passed，0 skipped，总覆盖率 <xx.xx>%；两个 `--check` 与 `mkdocs build --strict` 通过；前端 <m> 个 spec 文件、<n> passed，0 skipped、0 todo，<k> 个模块逐文件达标；生产构建通过 | <t> |
| `npm run typecheck` | 通过 | <t> |
| `build_pages.py` 完整构建 | 1292 个请求，状态 {200: 1291, 422: 1}；站点 <s> MB（`data/` <s> MB，其中一维 <s> MB） | <t> |
| `npm run test:pages` | 13/13 通过 | <t> |
| `npm run test:fullstack` | 1/1 通过；一维定态 <ms> ms、演化 <ms> ms（上限 2000 ms） | <t> |
| `scripts/visual-docker.ps1` | 9/9 通过（1280×800：五张切片画布基线与一张一维舞台基线） | <t> |

```

Replace every `<…>` with the value from the log named here, copied verbatim:

| Slot | Source |
|---|---|
| mypy source files | `Success: no issues found in <n> source files` in `f7-1-check.log` |
| Python passed, coverage | the pytest summary line and `Total coverage: <xx.xx>%` in `f7-1-check.log` |
| spec files, vitest passed, modules | `assert-no-skips: <n> tests in <m> spec files` and `assert-coverage-scope: … <k> module(s)` in `f7-1-check.log` |
| site, `data/` sizes | `site size:` and the `data/` row of `by top-level entry:` in `f7-3-build.log` (MB with two decimals) |
| 1D data size | `one-d data files: … MB` from `verify_pages_data.py` |
| 1D request times | the two `fullstack 1D:` lines in `f7-5-fullstack.log` |
| wall times | each log's `real` line (for example `5m42.1s` becomes `5 min 42 s`) |

In the 能力账本 row `React/Three.js 场景`, replace `实测 8/8` with `实测 9/9（含一张一维舞台基线）`, keeping `三个 Playwright 入口` and `` `assert-pages-run` `` in that row.

Run:

```bash
uv run --locked --group docs pytest tests/test_docs_integrity.py tests/test_mkdocs_system.py -q
uv run --locked --group docs mkdocs build --strict
```

Expected: all passed; `Documentation built in`.

```bash
git add docs/project/status.md
git commit -m "$(cat <<'EOF'
docs(status): record the measured M2 final check

check.ps1, typecheck, the full Pages build, test:pages, test:fullstack and
the Docker visual gate, in the order the design specifies, with their wall
times and the measured 1D request times.

Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo
EOF
)"
```

- [ ] **Step 4: Report, and list the outward actions (do NOT perform them)**

Report every command of Step 2 with its result and wall time, what was not verified (real GPU, other browsers, mobile viewports, the live Pages deployment), and the outcome of the full-stack timings. Then list, each needing the user's explicit confirmation:

1. push `feat/m2-1d-lab` (`git push -u origin feat/m2-1d-lab`);
2. open a pull request into `master` and merge it (this triggers `.github/workflows/pages.yml`, which rebuilds and publishes the site);
3. after the deployment, open `https://longwarriors.github.io/QuViz/#mode=lab1d&exp=infinite-well&width=2&dx=0.25&level=0&view=levels` and one Part II chapter under `learn/textbook/` to confirm the live site;
4. the final multi-dimension review (spec §9 step 5) runs on the merged branch before step 2.

---

## Contract questions

These are details F relies on that `design/plans/2026-09-26-contracts.md` does not state. F plans against the contract as written plus the assumption shown; each assumption is checked by an evidence grep before any test is written (F1 Step 5, F3 Step 1).

- **Q1 — the 1D validator's entry point (E).** The contract says the textbook validator mirrors the grammar but names no function. F1 assumes `tests/test_textbook.py::deep_link_problems(deep_link: str) -> list[str]` accepts both grammars and returns `[]` for a valid `mode=lab1d` figure link (Part E's prototype does this, routing to `lab1d_deep_link_problems`). Proposed amendment under "E produces": "`deep_link_problems(deep_link) -> list[str]` in `tests/test_textbook.py` validates 3D and 1D figure links; `[]` means valid."
- **Q2 — the Part II nav titles (E).** The contract fixes the files and H1s but not the `mkdocs.yml` nav titles, which `TEXTBOOK_CHAPTERS` must copy verbatim. F1 assumes the Part I convention (`第 N 章 <标题>` → `N <标题>`) and adds a test that binds `TEXTBOOK_CHAPTERS` to the nav, so any difference is caught and resolved by copying E's titles. Proposed amendment: list the seven nav titles `12 网格上的薛定谔方程：无限深势阱` … `18 周期边界与分裂算符：怎样判断结果可信` in "E produces".
- **Q3 — the static-miss surface for 1D (D).** The contract says a static miss shows `NOT_PRECOMPUTED_DETAIL` followed by 「最近的预计算组合：…」 but not where, nor what `span[data-status]` reads. F3 asserts only that both texts are visible, the stage's `data-scene-ready` is empty, the status is not `ready`, the hash keeps the value and nothing is fetched. Proposed amendment: "a 1D static miss reports `data-status="unavailable"` with the reason, as in 3D."
- **Q4 — the WorkbenchSwitch selected state (C/D).** `role="radio"` implies `aria-checked`; F3 asserts `aria-checked="true"` on 「一维」 in a 1D page. Proposed amendment: state "the active segment has `aria-checked="true"`".
- **Q5 — what "readable on the stage" means for caption numbers (spec SC4, §7; C/E).** F3 treats a caption decimal as readable when some number printed on the embedded stage (svg text, `<title>`/`<desc>` excluded) rounds to it at the caption's own precision, in the same notation (plain or e-notation), a percentage also matching a stage fraction ×100; `图 N.k` labels and cross-references are not quantities. Proposed amendment: adopt this rule for E's captions and C's stage labels so the registry test and the Pages test cannot disagree.
- **Q6 — the time-pill readout text (C).** Spec §4.4 gives 「帧 f / 120（共 121 帧）」; the contract gives only the hooks. F3 matches `/帧\s*120\s*\/\s*120/` on the pill and adapts only that expression if C's readout differs (F3 Step 1).
- **Q7 — folded control groups (C).** The contract gives the control hooks but not whether 「参数」/「显示」 can be folded. F3's `reveal()` opens a folded `.qv-group` whose body holds the control and otherwise just requires the control visible.
- **Q8 — the visual 1D test is made *required* (F's decision, not a contract conflict).** The spec allows a new title in `slice.spec.ts`; F5 also adds it to `REQUIRED_VISUAL_TESTS` and the AST screenshot manifest so the 1D baseline cannot be deleted silently. This moves the visual audit line from 8 to 9 required tests.

## Self-review

### Spec coverage

| Spec | Requirement | Task |
|---|---|---|
| §9 第三轮 | merge D and E | F1 Steps 1–4 |
| §4.5 最后一项, contracts "E produces" | `GuideDialog` 章节表 +7 | F1 Steps 6–9 (+ nav binding) |
| §7 教材 (一条测试读取 `urlState.ts` 的一维键序常量，与校验器比对) | mirror test | F1 Steps 10–11 |
| §1 SC5, §7 本地最终检查 3 | full build with 1D data; 1292 keys; `inputs.json` | F2, F7 |
| §1 SC2 | 49 static combinations all 200 | F2 Step 3 (and B's tests) |
| §3 D25 | `--skip-data` accepts current data | F2 Step 4 |
| §7 Pages e2e | 1D load, one catalogue request, no 3D catalogue | F3 test 1 |
| §7 Pages e2e | view and frame switching; not-precomputed reason | F3 test 2 |
| §7 Pages e2e | deep-link round trip; 0 canvas in 1D | F3 tests 3, 1, 2 |
| §7 Pages e2e | one figure per chapter: ready, caption literals on stage, `elementFromPoint` hits the stage svg, `free-packet k=4 dx=0.2` warning, open link equals card link key by key | F3 test 4 |
| §7 Pages e2e | textbook page count 22 | F3 Step 3 |
| §7 Pages e2e | closed manifests and prose counts | F3 Steps 5, 7 |
| §3 D17 | 3D page makes no 1D request | F3 Step 3 |
| §7 fullstack | 1D stationary + evolution live, each ≤ 2 s, times recorded, title unchanged | F4 |
| §7 视觉 | new 1D stationary title, `.qv-stage svg`, 1D fixtures, Docker baseline, human check, existing baselines unchanged | F5 |
| §4.6 | ADR-0006 with the listed decisions and rejected alternatives | F6 Step 2 |
| §4.6 | status (checkpoint, ledger, gates, limits), roadmap (M2 done), README, CONTRIBUTING, development | F6, F3, F4, F5, F7 |
| §4.6 | pinned checkpoint strings (`test_docs_integrity.py`) | F6 Step 3 |
| §7 本地最终检查 | six gates in order with wall times | F7 |
| §2 非目标 | no push, merge to master or publish | Global Constraints, F7 Step 4 |

Items of §4.6 owned by other parts are not repeated here: `quality-gates.md` 数值求解 flips and `physics-api.md` (A), "九类" and `api.md`/`scene-contract.md` (B), `docs/index.md` lines 9/43/59 and `source-map.md` (E; F6 Step 7 only verifies them).

### What was run while planning (throwaway worktree on `3e7524a`, removed afterwards)

- F1: the guide tests failed (`2 failed | 12 passed (14)`) and then passed (`14 passed`) against seven stub chapter files and nav entries; the mirror tests passed (`2 passed`) against a contract-shaped stub catalogue, a stub `LAB1D_FIXED_KEYS` and an E-shaped stub validator; the two drifted orders were reported; ruff check and format clean.
- F2: a full build of the pre-M2 tree (1 min 45 s wall, render 81.2 s, `{200: 1241, 422: 1}`, 305.88 MB) and the verification script against it (5 expected problems, all M2-specific); `--skip-data` 12.8 s.
- F3: typecheck clean; `pagesGate` + `guards` `164 passed`; on the real pre-M2 build with stub Part II pages the edited opening test and the 22-page count passed, and the first new test failed where it must without Part D; the caption helpers were run in Node and against the real chapter 9 page (MathJax-typeset captions, 686 × 428 iframe).
- F4: typecheck clean; the `test_check_script` pin test `1 passed`.
- F5: typecheck clean; `visualGate` + `guards` `229 passed`, including the new mutation row and the AST audit of the new test.
- F6: `test_docs_integrity`, `test_mkdocs_system`, `test_bibliography`, `test_declared_versions`, `test_citation_gates` `563 passed` with a stand-in date; `mkdocs build --strict` built the ADR.
- `npm run test` on the combined prototype: `1555 passed` in 66 spec files, 63 modules meeting 90/85/90/90, 33.7 s.

### Not verifiable before A–E exist

The runtime behaviour of the new Pages, full-stack and visual tests against the real 1D lab; the 1D render timings and data sizes; the actual merge conflicts; Part B's exact `build_pages.py` output for BD-1; Part E's nav titles and caption numbers; Part C/D's DOM details listed in Q3–Q7. Each is either checked by an evidence grep before tests are written or measured by the task that needs it.
