# Part C — 1D Lab Web Presentation Layer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build every presentational piece of the 1D TISE/TDSE workbench — log/symlog chart axes, the view models, the SVG stage with all stationary and evolution views, the charts, the trust card, the level list, the finite-clock time pill, the legend, the control and detail panels, the workbench switch and the SVG export — as pure components driven only by the view models of `web/src/components/lab1d/model.ts`, so Part D can wire them to data without touching drawing code.

**Architecture:** Nothing here fetches, reads a store or touches the URL: every module takes the contract's view models (`Lab1dModel`, `ParameterControl`, …) in props and reports every change through callbacks. The stage measures its own pixel box (ResizeObserver) and draws one `<svg>` whose viewBox is that box; a pure layout function (`stageLayout.ts`) puts the warning strip, the ≤ 3 headline chips and the view body inside `plotRect(size, insets)`, and a geometry spec renders every view at the seven spec §7 viewports and proves every rect, line, circle, path point and text extent lands inside that rectangle. Charts are hand-written SVG over `axes.ts`; colours are lab.css classes over the existing `--qv-*` tokens.

**Tech Stack:** React 19.2 (`useId`, `useLayoutEffect`), TypeScript 5.9 strict, lucide-react 1.33, vitest 3 + jsdom 30 + `react-dom/server` `renderToStaticMarkup`, hand-written SVG. No new npm dependencies.

**Spec:** `design/specs/2026-09-26-m2-1d-lab-design.md` (v2) — §4.4 前端：一维工作台 is the authority for everything here, §5 for the payload semantics, §6 for the numbers the fixtures use, §7 Web 单测 for the tests. **Contracts:** `design/plans/2026-09-26-contracts.md`, section "C produces (web presentation) — consumed by D" (every name, prop, hook and path below comes from it; where this plan adds a name, the task says so and "Contract questions" at the end lists it).

## Global Constraints

- **Where this runs:** worktree `../QuViz-wt-c`, branch `feat/m2-part-c`, created from `feat/m2-1d-lab` @ `3e7524a` (contracts "Execution", round 1). Part C does not depend on Parts A, B, D or E and must not wait for them.
- **What Part C may touch (and nothing else):** create files under `web/src/components/lab1d/`; create `web/src/components/charts/SeriesChart.tsx` and its spec; create `web/src/test/lab1dFixtures.ts` and its spec; edit `web/src/components/charts/axes.ts` and `axes.test.ts` (additions only); edit `web/src/components/Legend.tsx` only as Task C13 shows (export `LegendFrame`, add `className`); append to `web/src/lab.css`; add one `describe` to `web/src/styleContract.test.ts` (Task C16); add entries to `web/coverage-scope.json`. Never edit `App.tsx`, `main.tsx`, `styles.css`, `web/src/api/**`, `web/src/state/**`, `vitest.config.ts`, `src/guards.test.ts`, `web/scripts/**`, `package.json` or `package-lock.json`.
- **No payload, fetch, store or URL** in any Part C module: the view models of contract "C produces" are the only input (contracts: "D may assume … C"; C may assume nothing of D).
- **No new npm or Python dependencies** (spec §2). Charts stay hand-written SVG over `web/src/components/charts/axes.ts`.
- **Specs never use JSX** (vitest.config.ts declares no React plugin): build elements with `createElement`. A spec that needs a DOM starts with the line-1 docblock `/** @vitest-environment jsdom */`; the rest run in the default `node` environment. Every interaction in a jsdom spec goes through the file's own `interact()` helper, which sets `IS_REACT_ACT_ENVIRONMENT` around `act` exactly as `Inspector.test.tsx` and `rows.test.tsx` do — the suite must stay free of "not configured to support act(...)" warnings.
- **Coverage latch:** every new non-test `.ts`/`.tsx` under `web/src/` goes into **both** `coverageGated` and `pragmaScanned` of `web/coverage-scope.json`, kept in JavaScript default `.sort()` order (upper case before lower case) and duplicate-free, in the task that creates it — each task gives the exact `node -e` command. Per-file floor 90 % statements, 85 % branches, 90 % functions, 90 % lines, met by that task's own specs. No coverage-ignore pragmas, no `skip`/`only`/`todo`.
- **No type-only modules** (contracts "C produces"): view-model types live in `model.ts` next to its runtime helpers.
- **lab.css:** append new rules at the **end of the file only**; reuse the `--qv-*` tokens and add no new custom property; never write a rule whose whole selector is `:root`, `.inspector-panel`, `.legend`, `.qv-search`, `.qv-search-pill` or `.qv-time-pill` (the geometry tests in `styleContract.test.ts` read the *first* such rule); never write `visibility: visible`, `-webkit-backdrop-filter` or an `@media` block. `styles.css` is not touched (spec §4.4 样式).
- **Numbers on screen:** every number goes through `formatFinite`/`formatFiniteUnit` (`web/src/components/format.ts`) or `formatMetricValue` (`model.ts`, which calls `formatFinite`); no rendered markup may contain `NaN` or `Infinity`, and the specs assert it.
- **Chinese copy** is exactly what the code blocks contain (the strings are pinned by the specs). Spec §4.4 wording that the code quotes verbatim: 「无限高墙」「计算盒壁」「两端相接」「盒态」「盒」「触墙」「纵向比例任意」「≤ 1e-16」「两项估计之和 ≈ 实际误差，差为外推残差」「O(Δt²) 起伏，不是漂移」「定态：|ψ|² 不随时间变化；实部与虚部按 e^{−iEt/ħ} 转动」「另有 n 条（见可信度卡片）」「一维数据载入失败」.
- **Hooks are contract names** (contracts "C produces"): `div.qv-lab1d-stage[data-lab1d-stage][data-view][data-scene-ready]`, `[data-headline]`, `[data-lab1d-warning]`, `[data-wall][data-wall-kind]`, `[data-level]`, `[data-level-option]`, `section.qv-time-pill.qv-glass[data-chrome][data-time-kind=finite|stationary-1d]`, `[data-control=playback]`, `input[data-time-scrubber]`, `output[data-time-readout]`, `[data-edge-frame]`, `[data-metric][data-state]`, `[data-experiment]`, `[data-lab1d-parameter]`, `[data-view-choice]`, `[data-overlay]`, `button[data-workbench]`. Do not rename them.
- **Commands** run in Git Bash from the worktree root. Every node/npm command is prefixed with `export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && ` (engine-strict needs Node 22.22.2). A single spec runs as `… && cd web && npm exec --no -- vitest run <spec>`.
- **Gates per commit** (CLAUDE.md "提交前"; the project has no CI verdict): `npm --prefix web run test` and `npm --prefix web run typecheck`, both exit 0. Browser suites (fullstack, pages, visual) are Part F's; this part changes nothing they load.
- **Locating edits:** every edit to an existing file quotes the exact text to replace; line numbers are never the locator.
- **Commits:** conventional style; every message ends with a blank line and `Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo` (each task's commit step has the full command). Never commit on `master` or `feat/m2-1d-lab`.
- **Expected numbers in the steps** (test counts, rendered strings) were produced by running exactly this code on `3e7524a`; a different number means a step was applied differently — stop and diff, do not edit the expectation.

## Review Focus

1. **A deep link or a stale store names a level, frame or view the model does not have** (level 9 of a 7-level well, frame 500, `view=budget` on an evolution): the stage falls back to the lowest level, the clamped frame and the kind's default view and still draws — never a blank stage, never `NaN`. Pinned in C2 (`selectedLevel`, `clampFrame`, `resolveView`), C8 (frame clamp) and C9 (fallback view).
2. **The stage squeezed by chrome** (a phone drawer open leaves 366 × 153 px; the 360 × 450 embed): every drawn box stays inside `plotRect`, the strip never takes more than half the height, a chip that cannot fit is dropped only in that transient state, and a body too small for axes says 「可绘区太小…」 instead of overflowing. Pinned in C3 (layout at all seven viewports) and C9 (rendered geometry of every view at all seven viewports, and the tiny-body message).
3. **Server text longer than the strip** (a 60-character warning plus a demo note in a 336 px embed): wrapped at any character, cut with 「…」, and kept whole in the strip's `<title>` and in the trust card, which the strip's 「另有 n 条（见可信度卡片）」 points to. Pinned in C3 and C10.
4. **Values a log axis cannot place** (an exact 0 at frame 0, 6e-39 edge probability, a zero true error, values above the axis): drawn on the 1e-16 floor as hollow markers with 「≤ 1e-16」, clamped at the top, never dropped silently and never `NaN`. Pinned in C1, C4 and C5.
5. **Keyboard focus** in a page full of sliders and tablists: time keys act only on the time pill's own scrubber (nothing registered on `document`), ↑/↓ only on the level list, arrows on the workbench radiogroup select and move focus, and a degenerate ring pair does not make the level list or the stage misbehave. Pinned in C7 (degenerate pair), C11, C12 and C16.

## File Structure

| File | Responsibility | Task |
|---|---|---|
| `web/src/components/charts/axes.ts` (+ spec) | adds `LOG_FLOOR`, `belowFloor`, `logScale`, `logTicks`, `formatLogTick`, `symlogScale`, `symlogTicks` | C1 |
| `web/src/components/lab1d/model.ts` (+ spec) | contract view models, `plotRect`, `headlinesFor`, `ExperimentOption`, `ParameterControl`, `OverlayOption`, `Lab1dSelection`, labels, view resolution, number formatting, small helpers | C2 |
| `web/src/test/lab1dFixtures.ts` (+ spec) | realistic models built from spec §6 numbers and the seven §7 viewports, shared by every lab1d spec | C2 |
| `web/src/components/lab1d/stageLayout.ts`, `WarningStrip.tsx` (+ spec) | text measurement, strip/chip/body layout inside `plotRect`, axis margins, overlay availability; the warning strip | C3 |
| `web/src/components/charts/SeriesChart.tsx`, `lab1d/evolutionPlots.ts` (+ spec) | time-series plot (linear/log, floor markers, thresholds, markers, frame cursor, max key) and card; which series the observable and diagnostics views draw | C4 |
| `web/src/components/lab1d/ConvergenceChart.tsx` (+ spec) | log–log absolute error against Δx, plot and card | C5 |
| `web/src/components/lab1d/BudgetChart.tsx` (+ spec) | symmetric-log error-ledger bars and card | C6 |
| `web/src/components/lab1d/StageFrame.tsx`, `StationaryViews.tsx` (+ spec) | axes over the whole box, walls, V(x) steps; `levels` and `state` views | C7 |
| `web/src/components/lab1d/DensityView.tsx` (+ spec) | evolution `density` view | C8 |
| `web/src/components/lab1d/Lab1dStage.tsx` (+ spec) | the measuring stage, headline chips, view dispatch, geometry at seven viewports | C9 |
| `web/src/components/lab1d/TrustCard.tsx` (+ spec) | 可信度 rows, warnings, demo note | C10 |
| `web/src/components/lab1d/LevelList.tsx` (+ spec) | keyboard level listbox | C11 |
| `web/src/components/lab1d/useFiniteClock.ts`, `Lab1dTimePill.tsx` (+ specs) | finite clock and the 1D time pill | C12 |
| `web/src/components/lab1d/Lab1dLegend.tsx` (+ spec), `Legend.tsx` (export) | 1D legend pill | C13 |
| `web/src/components/lab1d/Lab1dControlsView.tsx` (+ spec) | 1D control panel | C14 |
| `web/src/components/lab1d/Lab1dInspectorView.tsx` (+ spec) | 1D detail panel | C15 |
| `web/src/components/lab1d/WorkbenchSwitch.tsx` (+ spec), `styleContract.test.ts` | workbench radiogroup and its header geometry pin | C16 |
| `web/src/components/lab1d/exportSvg.ts` (+ spec) | standalone SVG serialisation for 保存图像 | C17 |
| `web/src/lab.css` | appended 1D blocks (C3, C4, C6–C13, C15, C16) | — |
| `web/coverage-scope.json` | 21 new modules in both lists | per task |

Dependency order is the task order: each task's code imports only modules of earlier tasks (and existing `format.ts`, `rovingTabs.ts`, `controls/*`, `Legend.tsx`, `test/mount.tsx`).

---

### Task C1: Log and symmetric-log axes

Complexity: mechanical

The 1D charts need three things `axes.ts` lacks (web-lab map §6.3): a log scale for residuals near 1e-13 and convergence errors, a fixed floor so an exact 0 or a 6e-39 edge probability is drawn and not dropped (spec §4.4 diagnostics, UX-11), and a symmetric log scale so the ledger's −0.166, +0.164 and −0.0012 share one axis (spec D22). Existing exports are untouched.

**Files:**
- Modify: `web/src/components/charts/axes.ts`
- Modify: `web/src/components/charts/axes.test.ts`
- Test: `web/src/components/charts/axes.test.ts`

**Interfaces:**
- Consumes: `Scale`, `linearScale` (existing, same file).
- Produces: `LOG_FLOOR = 1e-16`; `belowFloor(value: number, floor?: number): boolean` (finite and `< floor`); `logScale(domain: readonly [number, number], range: readonly [number, number]): Scale` (values ≤ min map to min, above max to max); `logTicks(min: number, max: number, maxCount = 6): number[]` (powers of ten, top decade kept); `formatLogTick(value: number): string` (`'1e-16'`, `'0.001'`, `'—'`); `symlogScale(domain, range, linthresh: number): Scale`; `symlogTicks(maxAbs: number, linthresh: number, perSide = 3): number[]`.

- [ ] **Step 1: Write the failing test**

In `web/src/components/charts/axes.test.ts`, replace exactly:

```ts
import { formatTick, linearScale, linePath, nearestSortedIndex, niceStep, niceTicks } from './axes'
```

with:

```ts
import {
  belowFloor,
  formatLogTick,
  formatTick,
  linearScale,
  linePath,
  LOG_FLOOR,
  logScale,
  logTicks,
  nearestSortedIndex,
  niceStep,
  niceTicks,
  symlogScale,
  symlogTicks,
} from './axes'
```

Append to the end of `web/src/components/charts/axes.test.ts`:

```ts

describe('log and symmetric-log axes (1D lab)', () => {
  it('maps decades evenly and pins 0, sub-floor and over-range values to the ends', () => {
    const y = logScale([1e-16, 1], [200, 0])
    expect(y(1)).toBe(0)
    expect(y(1e-16)).toBe(200)
    expect(y(1e-8)).toBe(100)
    expect(y(1e-4)).toBe(50)
    expect(y(0)).toBe(200)
    expect(y(1e-39)).toBe(200)
    expect(y(10)).toBe(0)
    expect(logScale([1, 1], [0, 10])(1)).toBe(5)
  })

  it('marks exactly the finite values below the floor', () => {
    expect(LOG_FLOOR).toBe(1e-16)
    expect(belowFloor(0)).toBe(true)
    expect(belowFloor(1e-39)).toBe(true)
    expect(belowFloor(-1)).toBe(true)
    expect(belowFloor(1e-16)).toBe(false)
    expect(belowFloor(2e-16)).toBe(false)
    expect(belowFloor(Number.NaN)).toBe(false)
  })

  it('ticks powers of ten, thinned from the top decade down', () => {
    expect(logTicks(1e-16, 1)).toEqual([1e-16, 1e-12, 1e-8, 1e-4, 1])
    expect(logTicks(0.01, 0.4)).toEqual([0.01, 0.1])
    expect(logTicks(1e-7, 1e-6)).toEqual([1e-7, 1e-6])
    expect(logTicks(0, 1)).toEqual([])
    expect(logTicks(1e-3, 1e-3)).toEqual([])
  })

  it('labels log ticks plainly near unity and as 1eN far from it', () => {
    expect(formatLogTick(1e-16)).toBe('1e-16')
    expect(formatLogTick(1e-4)).toBe('1e-4')
    expect(formatLogTick(1e4)).toBe('1e4')
    expect(formatLogTick(0.001)).toBe('0.001')
    expect(formatLogTick(1)).toBe('1')
    expect(formatLogTick(0)).toBe('—')
  })

  it('keeps sign and order on a symmetric log axis, with zero in the middle', () => {
    const y = symlogScale([-0.2, 0.2], [100, 0], 2e-5)
    expect(y(0)).toBe(50)
    expect(y(0.2)).toBe(0)
    expect(y(-0.2)).toBe(100)
    expect(y(Number.NaN)).toBe(50)
    expect(y(0.1663)).toBeCloseTo(1.0016, 3)
    expect(y(-0.1663)).toBeCloseTo(98.9984, 3)
    // -0.0012 stays clearly off zero instead of collapsing onto it.
    expect(y(-0.0012302)).toBeCloseTo(72.4491, 3)
    expect(symlogTicks(0.1663, 1.663e-5)).toEqual([-0.1, -0.01, -0.001, 0, 0.001, 0.01, 0.1])
    expect(symlogTicks(0, 1)).toEqual([0])
  })
})
```

- [ ] **Step 2: Run it and watch it fail**

Run:

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && cd web && npm exec --no -- vitest run src/components/charts/axes.test.ts
```

Expected: FAIL, because the new exports do not exist yet. The reference run printed:

```text
TypeError: (0 , logScale) is not a function
Test Files  1 failed (1)
Tests  5 failed | 8 passed (13)
```

- [ ] **Step 3: Implement**

Append to the end of `web/src/components/charts/axes.ts`:

```ts

/**
 * The lowest value a log axis in the lab shows. A value below it -- an exact
 * 0 at frame 0, or an edge-band probability of 6e-39 -- is drawn ON the floor
 * with a hollow marker and the axis says "≤ 1e-16"; it is never dropped and
 * never allowed to stretch the axis over forty decades.
 */
export const LOG_FLOOR = 1e-16

/** True for a finite value strictly below `floor` (0 and negatives included). */
export function belowFloor(value: number, floor: number = LOG_FLOOR): boolean {
  return Number.isFinite(value) && value < floor
}

/**
 * A base-10 scale over a positive domain. Values at or below the domain
 * minimum (0 included) map to the minimum and values above the maximum to the
 * maximum, so a caller can never produce an off-axis or NaN coordinate from a
 * finite value. Non-finite values are the caller's to skip.
 */
export function logScale(
  domain: readonly [number, number],
  range: readonly [number, number],
): Scale {
  const [d0, d1] = domain
  const [r0, r1] = range
  const low = Math.log10(d0)
  const span = Math.log10(d1) - low
  return (value) => {
    if (!(span > 0) || !Number.isFinite(span)) return (r0 + r1) / 2
    const clamped = value > d0 ? Math.min(value, d1) : d0
    return r0 + ((Math.log10(clamped) - low) / span) * (r1 - r0)
  }
}

/**
 * Powers of ten inside [min, max], thinned to at most `maxCount` ticks and
 * always keeping the top decade. Empty for a domain that is not positive.
 */
export function logTicks(min: number, max: number, maxCount = 6): number[] {
  if (!(min > 0) || !(max > min) || !Number.isFinite(max)) return []
  const low = Math.ceil(Math.log10(min) - 1e-9)
  const high = Math.floor(Math.log10(max) + 1e-9)
  if (high < low) return []
  const stride = Math.max(1, Math.ceil((high - low) / Math.max(1, maxCount - 1)))
  const ticks: number[] = []
  for (let exponent = high; exponent >= low; exponent -= stride) ticks.unshift(Number(`1e${exponent}`))
  return ticks
}

/** A log tick label: plain between 1e-3 and 1e3, `1e-16` style outside. */
export function formatLogTick(value: number): string {
  if (!(value > 0) || !Number.isFinite(value)) return '—'
  if (value >= 1e-3 && value <= 1e3) return String(value)
  return `1e${Math.round(Math.log10(value))}`
}

/**
 * A symmetric log scale: linear within ±`linthresh`, logarithmic outside,
 * sign preserved, so a -0.166 grid estimate and a -0.0012 actual error sit on
 * one axis without the small one collapsing onto zero.
 */
export function symlogScale(
  domain: readonly [number, number],
  range: readonly [number, number],
  linthresh: number,
): Scale {
  const threshold = linthresh > 0 && Number.isFinite(linthresh) ? linthresh : 1
  const transform = (value: number): number =>
    Math.sign(value) * Math.log10(1 + Math.abs(value) / threshold)
  const inner = linearScale([transform(domain[0]), transform(domain[1])], range)
  return (value) => inner(transform(Number.isFinite(value) ? value : 0))
}

/**
 * Ticks for a symmetric log axis over [-maxAbs, maxAbs]: 0 plus at most
 * `perSide` powers of ten above `linthresh` on each side.
 */
export function symlogTicks(maxAbs: number, linthresh: number, perSide = 3): number[] {
  if (!(maxAbs > 0) || !Number.isFinite(maxAbs) || !(linthresh > 0)) return [0]
  const positive = logTicks(Math.min(linthresh * 10, maxAbs), maxAbs, perSide)
  return [...positive.map((tick) => -tick).reverse(), 0, ...positive]
}
```

- [ ] **Step 4: Run the task's specs and watch them pass**

Run:

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && cd web && npm exec --no -- vitest run src/components/charts/axes.test.ts
```

Expected: `Test Files  1 passed (1)` and `Tests  13 passed (13)`.

- [ ] **Step 5: Run the gates**

Run (from the worktree root):

```bash
set -o pipefail && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run test 2>&1 | tail -4
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run typecheck
```

Expected: the test run ends with

```text
assert-no-skips: 1557 tests in 66 spec files, all passed, 0 skipped, 0 todo.
assert-coverage-scope: this run RESOLVED the coverage config coverage-scope.json carries (provider v8, no custom provider module), captured from vitest's own resolved config by globalSetup.
assert-coverage-scope: the report lists 63 module(s), exactly matching coverage-scope.json.
assert-coverage-scope: all 63 meet the per-file thresholds (statements 90%, branches 85%, functions 90%, lines 90%), recomputed from the report this run wrote (not observed while instrumenting).
```

and `typecheck` prints nothing after its `> tsc -b --pretty false` banner and exits 0.

- [ ] **Step 6: Commit**

```bash
git add web/src/components/charts/axes.test.ts \
  web/src/components/charts/axes.ts
git commit -F - <<'MSG'
feat(web): log and symmetric-log axes for the 1D lab charts

Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo
MSG
```


---

### Task C2: View models (`model.ts`) and the shared 1D fixtures

Complexity: integration

`model.ts` is the contract's "C produces" block made real: the view-model interfaces exactly as the contract prints them, `plotRect`, `headlinesFor`, and the `ExperimentOption` / `ParameterControl` types the controls take, plus the small pure helpers every later task shares (labels, view resolution, the one number format, lattice snapping). `web/src/test/lab1dFixtures.ts` builds realistic models from the spec §6 numbers (infinite well Δx = 0.25 with E₇ = 30.782073 against 60.451327; the oscillator ledger −0.1663 / +0.1638 / −0.0012302; the k = 4 free packet that hits the wall at frame 95; the barrier with P_T = T̄ = 0.07597 and T(E₀) = 0.07065; the complex ring; a split-operator ring packet) and the seven spec §7 viewports with their chrome insets. Like `src/test/mount.tsx` it is a gated helper module pinned by its own spec, not a spec.

**Files:**
- Create: `web/src/components/lab1d/model.ts`
- Create: `web/src/test/lab1dFixtures.ts`
- Modify: `web/coverage-scope.json`
- Test: `web/src/components/lab1d/model.test.ts`
- Test: `web/src/test/lab1dFixtures.test.ts`

**Interfaces:**
- Consumes: `formatFinite`, `PLACEHOLDER` from `web/src/components/format.ts` (existing).
- Produces: From `model.ts` — contract types verbatim: `WallKind`, `MetricState`, `MetricScope`, `MetricModel`, `WarningModel`, `SeriesModel`, `PotentialModel`, `LevelModel`, `ConvergenceModel`, `BudgetModel`, `StationaryModel`, `EvolutionModel`, `Lab1dModel`, `Insets`; `plotRect(width: number, height: number, insets: Insets): Rect`; `headlinesFor(model: Lab1dModel, view: string, level: number, frame: number): readonly MetricModel[]`. Added by this plan: `Rect {x, y, width, height}`; `ExperimentOption {id, kind, chapter, title, summary}`; `ParameterDomain = {kind:'lattice'; min; max; step} | {kind:'values'; values: readonly (number|string)[]; labels?}`; `ParameterControl {id, label, unit, value, domain, valueTexts?}`; `OverlayOption {id, active, reason: string | null}`; `Lab1dSelection {experimentId, view, level}`; `VIEW_LABELS`, `OVERLAY_LABELS`; `STATIONARY_VIEWS`, `EVOLUTION_VIEWS`, `resolveView(model, view): string`; `ATTOSECONDS_PER_AU`; `unitLabel(unit): string`; `selectedLevel(model, level): LevelModel | null`; `clampFrame(model, frame): number`; `seriesById(model, id): SeriesModel | null`; `frameMetric(series, frame): MetricModel`; `formatMetricValue(value): string`; `headlineText(metric): string`; `headlineQualifier(model, metric): string | null`; `isSplitOperator(model): boolean`; `referenceEnergy(level): number | null`; `snapToLattice(value, min, max, step): number`; `pointsPerWavelength(model, frame): number`. From `web/src/test/lab1dFixtures.ts`: `infiniteWellModel()`, `oscillatorModel()`, `ringModel()` (stationary), `freePacketModel()`, `barrierModel()`, `ringPacketModel()` (evolution), `StageViewport {name, width, height, insets, roomy}`, `STAGE_VIEWPORTS` (7 entries).

- [ ] **Step 1: Write the failing test**

File: `web/src/components/lab1d/model.test.ts`

```ts
import { describe, expect, it } from 'vitest'

import {
  barrierModel,
  freePacketModel,
  infiniteWellModel,
  oscillatorModel,
  ringModel,
  ringPacketModel,
} from '../../test/lab1dFixtures'
import {
  ATTOSECONDS_PER_AU,
  clampFrame,
  EVOLUTION_VIEWS,
  formatMetricValue,
  headlineQualifier,
  headlinesFor,
  headlineText,
  isSplitOperator,
  OVERLAY_LABELS,
  plotRect,
  pointsPerWavelength,
  referenceEnergy,
  resolveView,
  selectedLevel,
  seriesById,
  snapToLattice,
  STATIONARY_VIEWS,
  unitLabel,
  VIEW_LABELS,
} from './model'

describe('plotRect', () => {
  it('subtracts every open chrome box from the measured stage', () => {
    expect(plotRect(1600, 900, { top: 64, right: 392, bottom: 160, left: 352 })).toEqual({
      x: 352,
      y: 64,
      width: 856,
      height: 676,
    })
  })

  it('never returns a negative or NaN box', () => {
    expect(plotRect(300, 100, { top: 80, right: 200, bottom: 80, left: 200 })).toEqual({
      x: 200,
      y: 80,
      width: 0,
      height: 0,
    })
    expect(plotRect(Number.NaN, -5, { top: Number.NaN, right: -3, bottom: 0, left: 0 })).toEqual({
      x: 0,
      y: 0,
      width: 0,
      height: 0,
    })
  })
})

describe('headlinesFor', () => {
  it('resolves scope=level ids in the selected level', () => {
    const model = oscillatorModel()
    expect(headlinesFor(model, 'budget', 3, 0).map((metric) => [metric.id, metric.value])).toEqual([
      ['grid_estimate', -0.1663],
      ['box_estimate', 0.1638],
      ['energy', 3.4987698],
    ])
  })

  it('falls back to the lowest level for a level that does not exist', () => {
    const model = infiniteWellModel()
    expect(selectedLevel(model, 42)?.level).toBe(0)
    expect(headlinesFor(model, 'levels', 42, 0)[0].value).toBe(model.levels[0].energy)
    expect(selectedLevel({ ...model, levels: [] }, 0)).toBeNull()
  })

  it('resolves scope=run ids in the run metrics and scope=frame ids at the clamped frame', () => {
    const packet = freePacketModel()
    const [mean, sigma] = headlinesFor(packet, 'density', 0, 60)
    expect(mean).toMatchObject({ id: 'mean_x', scope: 'frame', unit: 'bohr', state: 'info' })
    expect(mean.value).toBeCloseTo(-10 + (Math.sin(0.8) / 0.2) * 6, 12)
    expect(mean.reference).toBeCloseTo(14, 12)
    expect(mean.error).toBeCloseTo(mean.value - 14, 12)
    expect(sigma.id).toBe('sigma_x')
    expect(headlinesFor(packet, 'density', 0, 999)[0].value).toBe(packet.series[4].values[120])
    const [end] = headlinesFor(packet, 'observable', 0, 0)
    expect(end).toMatchObject({ id: 'mean_x_end', scope: 'run', reference: 38 })
  })

  it('skips ids that nothing carries and caps a view at three', () => {
    const model = { ...infiniteWellModel(), headlineIds: { levels: ['nope', 'energy', 'energy', 'energy', 'energy'] } }
    expect(headlinesFor(model, 'levels', 0, 0)).toHaveLength(2)
    expect(headlinesFor(model, 'unknown-view', 0, 0)).toEqual([])
    const packet = { ...freePacketModel(), headlineIds: { density: ['missing'] } }
    expect(headlinesFor(packet, 'density', 0, 0)).toEqual([])
    expect(headlinesFor({ ...infiniteWellModel(), levels: [] }, 'levels', 0, 0)).toEqual([])
  })

  it('shows a series that is shorter than the frames as no number, not a stale one', () => {
    const packet = freePacketModel()
    const short = { ...packet, series: packet.series.map((series) => ({ ...series, values: [] })) }
    const [mean] = headlinesFor(short, 'density', 0, 60)
    expect(mean.value).toBeNaN()
    expect(headlineText(mean)).toBe('⟨x⟩ = —（解析解 14.0000）')
  })

  it('reports a frame value with no reference as having no error', () => {
    const [right] = headlinesFor(barrierModel(), 'density', 0, 120)
    expect(right).toMatchObject({ id: 'p_right', reference: null, error: null })
  })
})

describe('headline text', () => {
  it('prints value, unit and reference in the one stage format', () => {
    const [energy] = headlinesFor(infiniteWellModel(), 'levels', 6, 0)
    expect(headlineText(energy)).toBe('E = 30.7821 Ha（解析解 60.4513）')
    expect(formatMetricValue(-0.0012302)).toBe('-0.0012')
    expect(formatMetricValue(5.02e-5)).toBe('5.020e-5')
    expect(formatMetricValue(Number.NaN)).toBe('—')
    expect(headlineText({ ...energy, value: Number.NaN, reference: null })).toBe('E = —')
    const [transmission] = headlinesFor(barrierModel(), 'observable', 0, 0)
    expect(headlineText(transmission)).toBe('P_T = 0.0760（动量平均透射率 0.0760）')
  })

  it('qualifies run values of an evolution with the end of the run, and nothing else', () => {
    const packet = freePacketModel()
    const [end] = headlinesFor(packet, 'observable', 0, 0)
    expect(headlineQualifier(packet, end)).toBe('截至 t = 12.00 ħ/Eₕ')
    const [mean] = headlinesFor(packet, 'density', 0, 0)
    expect(headlineQualifier(packet, mean)).toBeNull()
    const well = infiniteWellModel()
    expect(headlineQualifier(well, { ...well.levels[0].metrics[0], scope: 'run' })).toBeNull()
  })

  it('names units the way the lab prints them', () => {
    expect(['bohr', 'hartree', 'hbar/hartree', 'bohr^-1/2', 'bohr^-1', 'furlong', null].map(unitLabel)).toEqual([
      'bohr',
      'Ha',
      'ħ/Eₕ',
      'bohr⁻¹ᐟ²',
      'bohr⁻¹',
      'furlong',
      '',
    ])
    expect(VIEW_LABELS.diagnostics).toBe('守恒诊断')
    expect(OVERLAY_LABELS.point).toBe('单侧逐点取样')
    expect(ATTOSECONDS_PER_AU).toBeCloseTo(24.188843, 6)
  })
})

describe('small model helpers', () => {
  it('clamps and rounds frames', () => {
    const packet = freePacketModel()
    expect([clampFrame(packet, -3), clampFrame(packet, 60.4), clampFrame(packet, 500), clampFrame(packet, Number.NaN)]).toEqual([
      0, 60, 120, 0,
    ])
    expect(clampFrame({ ...packet, times: [] }, 5)).toBe(0)
    expect(seriesById(packet, 'nope')).toBeNull()
  })

  it('falls back to the kind default for a view the model does not have', () => {
    expect(resolveView(infiniteWellModel(), 'density')).toBe('levels')
    expect(resolveView(freePacketModel(), 'budget')).toBe('density')
    expect(resolveView(freePacketModel(), 'diagnostics')).toBe('diagnostics')
    expect(STATIONARY_VIEWS).toEqual(['levels', 'state', 'convergence', 'budget'])
    expect(EVOLUTION_VIEWS).toEqual(['density', 'observable', 'diagnostics'])
  })

  it('tells split-operator runs by their missing time-step trust row', () => {
    expect(isSplitOperator(ringPacketModel())).toBe(true)
    expect(isSplitOperator(freePacketModel())).toBe(false)
    expect(isSplitOperator(infiniteWellModel())).toBe(false)
  })

  it('finds a level reference energy through the metric that carries the level energy', () => {
    expect(referenceEnergy(infiniteWellModel().levels[3])).toBeCloseTo(19.739209, 6)
    expect(referenceEnergy({ ...ringModel().levels[1], metrics: [] })).toBeNull()
  })

  it('snaps slider values onto the live lattice as plain decimals', () => {
    expect(snapToLattice(0.30000000000000004, 0.2, 5, 0.1)).toBe(0.3)
    expect(snapToLattice(0.26, 0.25, 3, 0.25)).toBe(0.25)
    expect(snapToLattice(99, -6, 6, 0.5)).toBe(6)
    expect(snapToLattice(-7, -6, 6, 0.5)).toBe(-6)
    expect(snapToLattice(1.2345, 0, 3, 0.05)).toBe(1.25)
    expect(snapToLattice(Number.NaN, 2, 20, 1)).toBe(2)
    expect(snapToLattice(3, 2, 20, 0)).toBe(2)
  })

  it('counts display points per wavelength from the phase steps', () => {
    // k = 4 on Δx = 0.2: a phase step of 0.8 rad, 2π/0.8 = 7.85 points.
    expect(pointsPerWavelength(freePacketModel(), 0)).toBeCloseTo((2 * Math.PI) / 0.8, 9)
    const still = freePacketModel()
    const flat = { ...still, psiImag: still.psiImag.map((row) => row.map(() => 0)), psiReal: still.psiReal.map((row) => row.map(Math.abs)) }
    expect(pointsPerWavelength(flat, 0)).toBe(Number.POSITIVE_INFINITY)
    expect(pointsPerWavelength({ ...still, times: [], psiReal: [], psiImag: [] }, 0)).toBe(Number.POSITIVE_INFINITY)
  })
})
```

File: `web/src/test/lab1dFixtures.test.ts`

```ts
import { describe, expect, it } from 'vitest'

import type { EvolutionModel, Lab1dModel } from '../components/lab1d/model'
import {
  barrierModel,
  freePacketModel,
  infiniteWellModel,
  oscillatorModel,
  ringModel,
  ringPacketModel,
  STAGE_VIEWPORTS,
} from './lab1dFixtures'

const ALL: readonly (() => Lab1dModel)[] = [
  infiniteWellModel,
  oscillatorModel,
  ringModel,
  freePacketModel,
  barrierModel,
  ringPacketModel,
]

/** Every number reachable from a model, flattened. */
function numbers(value: unknown): number[] {
  if (typeof value === 'number') return [value]
  if (Array.isArray(value)) return value.flatMap(numbers)
  if (value !== null && typeof value === 'object') return Object.values(value).flatMap(numbers)
  return []
}

describe('lab1d fixtures', () => {
  it.each(ALL.map((build) => [build.name, build] as const))('%s is finite and self-consistent', (_name, build) => {
    const model = build()
    expect(numbers(model).every(Number.isFinite)).toBe(true)
    expect(model.potential.x).toHaveLength(model.x.length)
    expect(model.potential.v).toHaveLength(model.x.length)
    for (const ids of Object.values(model.headlineIds)) expect(ids.length).toBeLessThanOrEqual(3)
    if (model.kind === 'stationary') {
      for (const level of model.levels) {
        expect(level.psiReal).toHaveLength(model.x.length)
        if (level.psiImag !== null) expect(level.psiImag).toHaveLength(model.x.length)
      }
    } else {
      const evolution: EvolutionModel = model
      expect(evolution.times).toHaveLength(121)
      expect(evolution.psiReal).toHaveLength(121)
      expect(evolution.psiImag).toHaveLength(121)
      for (const row of [...evolution.psiReal, ...evolution.psiImag]) expect(row).toHaveLength(model.x.length)
      for (const series of evolution.series) expect(series.values).toHaveLength(121)
    }
  })

  it('carries the spec §6 numbers the textbook quotes', () => {
    const well = infiniteWellModel()
    expect(well.levels).toHaveLength(7)
    expect(well.levels[3].energy).toBeCloseTo(16, 9)
    expect(well.levels[6].energy).toBeCloseTo(30.782073, 6)
    expect(well.levels[6].metrics[0].reference).toBeCloseTo(60.451327, 6)
    expect(oscillatorModel().budget?.levels[3]).toMatchObject({ grid: -0.1663, box: 0.1638, actual: -0.0012302 })
    expect(freePacketModel().firstEdgeFrame).toBe(95)
    expect(freePacketModel().series.find((series) => series.id === 'edge_probability')?.values[0]).toBeLessThan(1e-38)
    expect(barrierModel().runMetrics.map((metric) => metric.value)).toEqual([0.07597, 0.07065])
    expect(ringModel().levels.map((level) => level.label)).toEqual([
      'm = 0',
      'm = +1',
      'm = −1',
      'm = +2',
      'm = −2',
      'm = +3',
      'm = −3',
    ])
  })

  it('uses the sign convention: the first significant value from the left is positive', () => {
    for (const model of [infiniteWellModel(), oscillatorModel()]) {
      for (const level of model.levels) {
        const first = level.psiReal.find((value) => Math.abs(value) > 1e-9)
        expect(first, level.label).toBeGreaterThan(0)
      }
    }
  })

  it('lists the seven spec §7 viewports with non-negative insets', () => {
    expect(STAGE_VIEWPORTS.map((viewport) => `${viewport.width}×${viewport.height}`)).toEqual([
      '1600×900',
      '1280×800',
      '1180×800',
      '390×844',
      '390×844',
      '686×429',
      '360×450',
    ])
    for (const viewport of STAGE_VIEWPORTS) {
      expect(Object.values(viewport.insets).every((inset) => inset >= 0)).toBe(true)
    }
  })
})
```

- [ ] **Step 2: Run it and watch it fail**

Run:

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && cd web && npm exec --no -- vitest run src/components/lab1d/model.test.ts src/test/lab1dFixtures.test.ts
```

Expected: FAIL, because the module under test does not exist yet (vitest words it `Cannot find module …` in the node environment and `Failed to resolve import …` under jsdom). With two specs in one run the error line may name either spec's missing module; the tallies are fixed. The reference run printed:

```text
Error: Cannot find module './lab1dFixtures' imported from '<worktree>/web/src/test/lab1dFixtures.test.ts'
Test Files  2 failed (2)
Tests  no tests
```

- [ ] **Step 3: Implement**

File: `web/src/components/lab1d/model.ts`

```ts
/**
 * The 1D lab's view models (contract "C produces") and the pure helpers every
 * 1D component shares. Part D's adapter turns a validated payload into these
 * shapes; nothing under components/lab1d/ reads a payload, a store or the URL.
 *
 * Kept next to runtime code on purpose: a type-only module would carry no
 * coverable statement, and the coverage gate rejects those.
 */
import { formatFinite, PLACEHOLDER } from '../format'

export type WallKind = 'physical' | 'computational' | 'periodic'
export type MetricState = 'ok' | 'warn' | 'error' | 'info'
export type MetricScope = 'level' | 'run' | 'frame'

export interface MetricModel {
  id: string
  label: string
  unit: string | null
  value: number
  reference: number | null
  referenceKind: string
  error: number | null
  threshold: number | null
  state: MetricState
  scope: MetricScope
}

export interface WarningModel {
  id: string
  text: string
}

export interface SeriesModel {
  id: string
  label: string
  unit: string | null
  scale: 'linear' | 'log'
  values: readonly number[]
  reference: readonly number[] | null
  referenceKind: string
  threshold: number | null
}

export interface PotentialModel {
  x: readonly number[]
  v: readonly number[]
  knots: { x: readonly number[]; v: readonly number[] } | null
  asymptoteLabel: string | null
}

export interface LevelModel {
  level: number
  label: string
  energy: number
  psiReal: readonly number[]
  psiImag: readonly number[] | null
  nodes: number | null
  turningPoints: readonly number[]
  classification: 'bound' | 'box'
  boxFlag: boolean
  metrics: readonly MetricModel[]
}

export interface ConvergenceModel {
  dx: readonly number[]
  levels: readonly {
    level: number
    label: string
    trueErrors: readonly (number | null)[]
    estimates: readonly (number | null)[]
    order: number | null
  }[]
  pointSampling: readonly { level: number; errors: readonly (number | null)[]; order: number | null }[] | null
}

export interface BudgetModel {
  levels: readonly {
    level: number
    label: string
    grid: number | null
    box: number | null
    boxBelowPrecision: boolean
    actual: number | null
  }[]
}

interface CommonModel {
  identity: string
  title: string
  x: readonly number[]
  potential: PotentialModel
  walls: { left: WallKind; right: WallKind }
  headlineIds: Readonly<Record<string, readonly string[]>>
  runMetrics: readonly MetricModel[]
  trust: readonly MetricModel[]
  warnings: readonly WarningModel[]
  deliberateDemo: { warningIds: readonly string[]; note: string } | null
  signConvention: string
  contract: readonly { label: string; value: string }[]
}

export interface StationaryModel extends CommonModel {
  kind: 'stationary'
  levels: readonly LevelModel[]
  convergence: ConvergenceModel | null
  budget: BudgetModel | null
}

export interface EvolutionModel extends CommonModel {
  kind: 'evolution'
  times: readonly number[]
  psiReal: readonly (readonly number[])[]
  psiImag: readonly (readonly number[])[]
  densityMax: number
  energy0: number
  series: readonly SeriesModel[]
  firstEdgeFrame: number | null
  stepsPerFrame: number
  dt: number
  referenceDensity: readonly (readonly number[])[] | null
}

export type Lab1dModel = StationaryModel | EvolutionModel

export interface Insets {
  top: number
  right: number
  bottom: number
  left: number
}

/** A box in stage pixels. */
export interface Rect {
  x: number
  y: number
  width: number
  height: number
}

/** One experiment row of the 实验 group (from the served catalogue). */
export interface ExperimentOption {
  id: string
  kind: 'stationary' | 'evolution'
  chapter: number
  title: string
  summary: string
}

/**
 * The values a parameter row offers. `lattice` is a live number lattice
 * (native range, snapped to `step`); `values` is a finite list: the static
 * values in the static build, or a live `live_choices` list.
 */
export type ParameterDomain =
  | { kind: 'lattice'; min: number; max: number; step: number }
  | { kind: 'values'; values: readonly (number | string)[]; labels?: readonly string[] }

/** One row of the 参数 group. */
export interface ParameterControl {
  id: string
  label: string
  unit: string | null
  value: number | string
  domain: ParameterDomain
  /**
   * Accessible value text per entry of a `values` domain, e.g.
   * 「Δx = 0.0625 bohr（N = 31）」. Defaults to `label = value unit`.
   */
  valueTexts?: readonly string[]
}

/** One overlay switch; a non-null `reason` means unavailable, and says why. */
export interface OverlayOption {
  id: string
  active: boolean
  reason: string | null
}

/** What the 1D controls show as selected. */
export interface Lab1dSelection {
  experimentId: string
  view: string
  level: number
}

/** Chinese labels of the catalogue's view ids (contract "B produces"). */
export const VIEW_LABELS: Readonly<Record<string, string>> = {
  levels: '能级',
  state: '波函数',
  convergence: '网格收敛',
  budget: '误差账本',
  density: '概率密度',
  observable: '可观测量',
  diagnostics: '守恒诊断',
}

/** Chinese labels of the catalogue's overlay ids. */
export const OVERLAY_LABELS: Readonly<Record<string, string>> = {
  ref: '参照',
  grid: '网格点',
  turning: '转折点',
  forbidden: '禁区',
  point: '单侧逐点取样',
  re: '实部 Re ψ',
  im: '虚部 Im ψ',
  mean: '⟨x⟩ ± σₓ',
}

/** The catalogue's views per kind, default first (contract "Views and overlays"). */
export const STATIONARY_VIEWS: readonly string[] = ['levels', 'state', 'convergence', 'budget']
export const EVOLUTION_VIEWS: readonly string[] = ['density', 'observable', 'diagnostics']

/** The view actually drawn: the requested one when the model kind has it, else the kind's default. */
export function resolveView(model: Lab1dModel, view: string): string {
  const views = model.kind === 'stationary' ? STATIONARY_VIEWS : EVOLUTION_VIEWS
  return views.includes(view) ? view : views[0]
}

/** Display text of the contract's unit strings. */
const UNIT_LABELS: Readonly<Record<string, string>> = {
  bohr: 'bohr',
  hartree: 'Ha',
  'hbar/hartree': 'ħ/Eₕ',
  'bohr^-1/2': 'bohr⁻¹ᐟ²',
  'bohr^-1': 'bohr⁻¹',
}

/** Attoseconds per atomic unit of time ħ/Eₕ (CODATA 2018: 2.4188843265857e-17 s). */
export const ATTOSECONDS_PER_AU = 24.188843265857

/** How a unit string is printed: an unknown unit verbatim, none as ''. */
export function unitLabel(unit: string | null): string {
  if (unit === null) return ''
  return UNIT_LABELS[unit] ?? unit
}

const nonNegative = (value: number): number => (Number.isFinite(value) && value > 0 ? value : 0)

/**
 * The drawable rectangle: the stage's measured pixel box minus every open
 * chrome box (spec §4.4 可绘区). Never negative, never NaN.
 */
export function plotRect(width: number, height: number, insets: Insets): Rect {
  const left = nonNegative(insets.left)
  const top = nonNegative(insets.top)
  return {
    x: left,
    y: top,
    width: Math.max(0, nonNegative(width) - left - nonNegative(insets.right)),
    height: Math.max(0, nonNegative(height) - top - nonNegative(insets.bottom)),
  }
}

/** The level a (possibly stale or deep-linked) `level` names, else the lowest one. */
export function selectedLevel(model: StationaryModel, level: number): LevelModel | null {
  return model.levels.find((entry) => entry.level === level) ?? model.levels[0] ?? null
}

/** `frame` rounded and clamped to the model's frames (0 when there are none). */
export function clampFrame(model: EvolutionModel, frame: number): number {
  const last = model.times.length - 1
  if (last < 0 || !Number.isFinite(frame)) return 0
  return Math.min(last, Math.max(0, Math.round(frame)))
}

export function seriesById(model: EvolutionModel, id: string): SeriesModel | null {
  return model.series.find((series) => series.id === id) ?? null
}

/** A series' value at a frame, as a `scope=frame` metric (no number when the series is short). */
export function frameMetric(series: SeriesModel, frame: number): MetricModel {
  const value = series.values[frame] ?? Number.NaN
  const reference = series.reference?.[frame] ?? null
  return {
    id: series.id,
    label: series.label,
    unit: series.unit,
    value,
    reference,
    referenceKind: series.referenceKind,
    error: reference === null ? null : value - reference,
    threshold: series.threshold,
    state: 'info',
    scope: 'frame',
  }
}

/**
 * The ≤ 3 headline metrics of a view (contract "Headline resolution"): an id
 * is looked up in the selected level's metrics (scope level), then in the run
 * metrics (scope run), then as the same-id series at the clamped current
 * frame (scope frame). An id found nowhere is skipped, never invented.
 */
export function headlinesFor(
  model: Lab1dModel,
  view: string,
  level: number,
  frame: number,
): readonly MetricModel[] {
  const ids = (model.headlineIds[view] ?? []).slice(0, 3)
  const levelMetrics = model.kind === 'stationary' ? (selectedLevel(model, level)?.metrics ?? []) : []
  const found: MetricModel[] = []
  for (const id of ids) {
    const fromLevel = levelMetrics.find((metric) => metric.id === id)
    const fromRun = model.runMetrics.find((metric) => metric.id === id)
    const series = model.kind === 'evolution' ? seriesById(model, id) : null
    if (fromLevel !== undefined) found.push(fromLevel)
    else if (fromRun !== undefined) found.push(fromRun)
    else if (series !== null && model.kind === 'evolution') {
      found.push(frameMetric(series, clampFrame(model, frame)))
    }
  }
  return found
}

/**
 * The one way a headline or trust number is printed: 4 decimals near unity,
 * scientific outside [1e-3, 1e3), a dash for a non-finite value. Textbook
 * captions quote stage numbers in exactly this form.
 */
export function formatMetricValue(value: number): string {
  return formatFinite(value, { kind: 'magnitude', digits: 4 })
}

/** `label = value unit（referenceKind reference）`: the text of a headline chip. */
export function headlineText(metric: MetricModel): string {
  const unit = unitLabel(metric.unit)
  const value = formatMetricValue(metric.value)
  const body = `${metric.label} = ${value}${unit === '' || value === PLACEHOLDER ? '' : ` ${unit}`}`
  return metric.reference === null
    ? body
    : `${body}（${metric.referenceKind} ${formatMetricValue(metric.reference)}）`
}

/**
 * The time qualifier of a `scope=run` headline in an evolution model. A run
 * value is "as of" the end of the run, whether it is the final value or a
 * maximum over the run. Null for level and frame scopes and for stationary
 * models.
 */
export function headlineQualifier(model: Lab1dModel, metric: MetricModel): string | null {
  if (metric.scope !== 'run' || model.kind !== 'evolution') return null
  const end = model.times[model.times.length - 1]
  return `截至 t = ${formatFinite(end, { kind: 'fixed', digits: 2 })} ħ/Eₕ`
}

/**
 * Whether an evolution ran the split-operator scheme. The contract's trust
 * ids carry it: `time_step` is reported for Crank–Nicolson only.
 */
export function isSplitOperator(model: Lab1dModel): boolean {
  return model.kind === 'evolution' && !model.trust.some((metric) => metric.id === 'time_step')
}

/** A level's reference energy: the reference of the metric whose value IS the level energy. */
export function referenceEnergy(level: LevelModel): number | null {
  const metric = level.metrics.find((entry) => entry.value === level.energy && entry.reference !== null)
  return metric?.reference ?? null
}

/**
 * Snap a slider value onto a live lattice and return it as a plain decimal:
 * 0.30000000000000004 → 0.3, and out-of-range values clamp. Request keys spell
 * numbers with String(value), so a float-dusted value would miss its key.
 */
export function snapToLattice(value: number, min: number, max: number, step: number): number {
  if (!(step > 0) || !Number.isFinite(value)) return min
  const index = Math.round((Math.min(max, Math.max(min, value)) - min) / step)
  const digits = Math.min(12, Math.max(0, 1 - Math.floor(Math.log10(step))))
  return Number((min + index * step).toFixed(digits))
}

/**
 * Display points per wavelength of a frame's wavefunction: 2π over the
 * largest phase step between neighbouring display points where the density
 * is not negligible (> 1e-6 of its peak). Infinity for a phase-free frame.
 */
export function pointsPerWavelength(model: EvolutionModel, frame: number): number {
  const shown = clampFrame(model, frame)
  const real = model.psiReal[shown] ?? []
  const imag = model.psiImag[shown] ?? []
  const density = real.map((value, index) => value * value + imag[index] * imag[index])
  const peak = Math.max(0, ...density)
  let largestStep = 0
  for (let index = 0; index + 1 < real.length; index += 1) {
    if (!(Math.min(density[index], density[index + 1]) > 1e-6 * peak)) continue
    // arg(ψ_{i+1} · conj ψ_i)
    const re = real[index + 1] * real[index] + imag[index + 1] * imag[index]
    const im = imag[index + 1] * real[index] - real[index + 1] * imag[index]
    largestStep = Math.max(largestStep, Math.abs(Math.atan2(im, re)))
  }
  return largestStep > 0 ? (2 * Math.PI) / largestStep : Number.POSITIVE_INFINITY
}
```

File: `web/src/test/lab1dFixtures.ts`

```ts
/**
 * Realistic 1D view models for the lab1d specs, built in code from the
 * numbers of spec §6 (no network, no Python, no payload files). Each builder
 * returns a fresh object, so a spec may mutate its copy.
 *
 * Like src/test/mount.tsx this is a helper compiled with the app, not a spec:
 * it imports nothing from vitest, and what it promises (121 frames, arrays of
 * equal length, finite numbers, the spec §6 values) is pinned by
 * src/test/lab1dFixtures.test.ts.
 */
import type {
  EvolutionModel,
  Insets,
  LevelModel,
  MetricModel,
  SeriesModel,
  StationaryModel,
} from '../components/lab1d/model'

const SIGN_CONVENTION = '自左第一个显著值（|ψ| > 1e-9·max）为正'

const range = <T>(count: number, at: (index: number) => T): T[] => Array.from({ length: count }, (_, index) => at(index))

function metric(fields: Partial<MetricModel> & Pick<MetricModel, 'id' | 'label' | 'value'>): MetricModel {
  const reference = fields.reference ?? null
  return {
    unit: null,
    reference,
    referenceKind: '无',
    error: reference === null ? null : fields.value - reference,
    threshold: null,
    state: 'info',
    scope: 'level',
    ...fields,
  }
}

function trustRow(id: string, label: string, value: number, threshold: number | null, state: MetricModel['state']): MetricModel {
  return metric({ id, label, value, threshold, state, scope: 'run' })
}

/** `infinite-well`, width 2, Δx = 0.25: 7 interior points, 7 levels (spec §6). */
export function infiniteWellModel(): StationaryModel {
  const dx = 0.25
  const width = 2
  const x = range(9, (index) => -1 + index * dx)
  const discrete = (n: number, step: number): number => (2 / step ** 2) * Math.sin((n * Math.PI * step) / (2 * width)) ** 2
  const exact = (n: number): number => (n * n * Math.PI * Math.PI) / (2 * width * width)
  const levels: LevelModel[] = range(7, (index) => {
    const n = index + 1
    const energy = discrete(n, dx)
    return {
      level: index,
      label: `n = ${n}`,
      energy,
      psiReal: x.map((position) => Math.sin((n * Math.PI * (position + 1)) / width)).map((value, at) =>
        at === 0 || at === 8 ? 0 : value,
      ),
      psiImag: null,
      nodes: index,
      turningPoints: [],
      classification: 'bound',
      boxFlag: false,
      metrics: [
        metric({ id: 'energy', label: 'E', unit: 'hartree', value: energy, reference: exact(n), referenceKind: '解析解' }),
      ],
    }
  })
  const ladder = [dx, dx / 2, dx / 4]
  return {
    kind: 'stationary',
    identity: 'lab1d:infinite-well?width=2&dx=0.25',
    title: '无限深势阱',
    x,
    potential: { x, v: x.map(() => 0), knots: null, asymptoteLabel: null },
    walls: { left: 'physical', right: 'physical' },
    headlineIds: { levels: ['energy'], state: ['energy'], convergence: ['energy'] },
    runMetrics: [],
    trust: [
      trustRow('orthonormality', '正交归一', 1.1e-15, 1e-12, 'ok'),
      trustRow('nodes', '节点数 = 序号', 0, 0, 'ok'),
      trustRow('discrete_spectrum', '离散精确谱', 3.6e-15, 1e-12, 'ok'),
      trustRow('order', '收敛阶 p', 2.0, null, 'ok'),
      trustRow('resolution', '每半波长格点数', 2.3, 5, 'warn'),
    ],
    warnings: [{ id: 'resolution', text: 'Δx = 0.25 bohr 时 n ≥ 4 的能级每半波长不足 5 个格点，能量明显偏低。' }],
    deliberateDemo: { warningIds: ['resolution'], note: '第 12 章的粗网格教学点：7 个态全部低于连续值。' },
    signConvention: SIGN_CONVENTION,
    contract: [
      { label: '边界', value: 'Dirichlet（物理墙）' },
      { label: 'Δx', value: '0.25 bohr' },
      { label: 'N', value: '7' },
    ],
    levels,
    convergence: {
      dx: ladder,
      levels: levels.map((level, index) => {
        const n = index + 1
        const energies = ladder.map((step) => discrete(n, step))
        const richardson = energies[1] + (energies[1] - energies[0]) / 3
        return {
          level: level.level,
          label: level.label,
          trueErrors: energies.map((energy) => energy - exact(n)),
          estimates: [energies[0] - richardson, energies[1] - richardson, null],
          order: Math.log2((energies[0] - energies[1]) / (energies[1] - energies[2])),
        }
      }),
      pointSampling: null,
    },
    budget: null,
  }
}

/** Normalised Hermite function h_n (n ≤ 3), times (−1)ⁿ: the project's sign convention. */
function hermite(n: number, position: number): number {
  const ground = Math.PI ** -0.25 * Math.exp(-(position ** 2) / 2)
  const shapes = [1, Math.SQRT2 * position, (2 * position ** 2 - 1) / Math.SQRT2, (2 * position ** 3 - 3 * position) / Math.sqrt(3)]
  return (-1) ** n * shapes[n] * ground
}

/** `harmonic-oscillator`, ω = 1, box ±3, Δx = 0.4: the ch 13 "false accuracy" ledger (spec §6). */
export function oscillatorModel(): StationaryModel {
  const dx = 0.4
  const x = range(16, (index) => Number((-3 + index * dx).toFixed(10)))
  const grid = [-0.005, -0.0253, -0.0671, -0.1663]
  const box = [0.0002, 0.0042, 0.0412, 0.1638]
  const actual = [-0.0049, -0.0212, -0.0262, -0.0012302]
  const levels: LevelModel[] = range(4, (n) => {
    const energy = n + 0.5 + actual[n]
    const raw = x.map((position, at) => (at === 0 || at === 15 ? 0 : hermite(n, position)))
    const norm = Math.sqrt(dx * raw.reduce((sum, value) => sum + value * value, 0))
    const turning = Math.sqrt(2 * energy)
    return {
      level: n,
      label: `n = ${n}`,
      energy,
      psiReal: raw.map((value) => value / norm),
      psiImag: null,
      nodes: n,
      turningPoints: [-turning, turning],
      classification: 'bound',
      boxFlag: n >= 2,
      metrics: [
        metric({ id: 'energy', label: 'E', unit: 'hartree', value: energy, reference: n + 0.5, referenceKind: '解析解' }),
        metric({ id: 'grid_estimate', label: '网格估计', unit: 'hartree', value: grid[n], referenceKind: 'Richardson 外推' }),
        metric({ id: 'box_estimate', label: '盒子估计', unit: 'hartree', value: box[n], referenceKind: 'Richardson 外推' }),
      ],
    }
  })
  return {
    kind: 'stationary',
    identity: 'lab1d:harmonic-oscillator?omega=1&box=3&dx=0.4',
    title: '谐振子',
    x,
    potential: { x, v: x.map((position) => position ** 2 / 2), knots: null, asymptoteLabel: '+∞' },
    walls: { left: 'computational', right: 'computational' },
    headlineIds: {
      levels: ['energy'],
      state: ['energy'],
      convergence: ['energy'],
      budget: ['grid_estimate', 'box_estimate', 'energy'],
    },
    runMetrics: [],
    trust: [
      trustRow('orthonormality', '正交归一', 8.9e-16, 1e-12, 'ok'),
      trustRow('nodes', '节点数 = 序号', 0, 0, 'ok'),
      trustRow('order', '收敛阶 p', 1.99, null, 'ok'),
      trustRow('box', '盒子估计', 0.1638, 1e-6, 'warn'),
      trustRow('resolution', '每半波长格点数', 3.1, 5, 'warn'),
    ],
    warnings: [
      { id: 'box', text: '盒长 ±3 bohr 使 n ≥ 2 的能级被盒壁抬高：盒子估计超过网格估计的 10%。' },
      { id: 'resolution', text: 'Δx = 0.4 bohr 对 n ≥ 1 的能级每半波长不足 5 个格点。' },
    ],
    deliberateDemo: {
      warningIds: ['box', 'resolution'],
      note: '第 13 章的“假精确”：网格误差与盒子误差几乎抵消。',
    },
    signConvention: SIGN_CONVENTION,
    contract: [
      { label: '边界', value: 'Dirichlet（计算盒壁 ±3 bohr）' },
      { label: 'Δx', value: '0.4 bohr' },
    ],
    levels,
    convergence: {
      dx: [0.4, 0.2, 0.1],
      levels: levels.map((level, n) => ({
        level: level.level,
        label: level.label,
        trueErrors: [actual[n], box[n] + grid[n] / 4, box[n] + grid[n] / 16],
        estimates: [grid[n], grid[n] / 4, null],
        order: n === 3 ? null : [2.0, 2.0, 1.99][n],
      })),
      pointSampling: null,
    },
    budget: {
      levels: levels.map((level, n) => ({
        level: level.level,
        label: level.label,
        grid: grid[n],
        box: box[n],
        boxBelowPrecision: false,
        actual: actual[n],
      })),
    },
  }
}

/** `ring`, complex basis: N = 64 on [0, 2π), m = 0, +1, −1, +2, −2, +3, −3 (spec D7, §6). */
export function ringModel(): StationaryModel {
  const points = 64
  const dx = (2 * Math.PI) / points
  const x = range(points, (index) => index * dx)
  const ms = [0, 1, -1, 2, -2, 3, -3]
  const currentDeficit: Readonly<Record<number, number>> = { 0: 0, 1: 0.0008, 2: 0.0064, 3: 0.0144 }
  const levels: LevelModel[] = ms.map((m, index) => {
    const energy = (2 * Math.sin((m * dx) / 2) ** 2) / dx ** 2
    const current = (m / (2 * Math.PI)) * (1 - currentDeficit[Math.abs(m)])
    return {
      level: index,
      label: m === 0 ? 'm = 0' : `m = ${m > 0 ? '+' : '−'}${Math.abs(m)}`,
      energy,
      psiReal: x.map((position) => Math.cos(m * position) / Math.sqrt(2 * Math.PI)),
      psiImag: x.map((position) => Math.sin(m * position) / Math.sqrt(2 * Math.PI)),
      nodes: null,
      turningPoints: [],
      classification: 'bound',
      boxFlag: false,
      metrics: [
        metric({ id: 'energy', label: 'E', unit: 'hartree', value: energy, reference: (m * m) / 2, referenceKind: '解析解' }),
        metric({ id: 'current', label: 'j', unit: null, value: current, reference: m / (2 * Math.PI), referenceKind: '解析解' }),
      ],
    }
  })
  return {
    kind: 'stationary',
    identity: 'lab1d:ring?basis=complex',
    title: '环上的粒子',
    x,
    potential: { x, v: x.map(() => 0), knots: null, asymptoteLabel: null },
    walls: { left: 'periodic', right: 'periodic' },
    headlineIds: { levels: ['energy', 'current'], state: ['energy', 'current'] },
    runMetrics: [],
    trust: [
      trustRow('orthonormality', '正交归一', 6.7e-16, 1e-12, 'ok'),
      trustRow('discrete_spectrum', '离散精确谱', 2.2e-15, 1e-12, 'ok'),
      trustRow('resolution', '每半波长格点数', 10.7, 5, 'ok'),
    ],
    warnings: [],
    deliberateDemo: null,
    signConvention: '复基：ψ_m 在 x = 0 处为正实数',
    contract: [{ label: '边界', value: '周期（两端相接）' }],
    levels,
    convergence: null,
    budget: null,
  }
}

const FRAMES = 121

/** A normalised Gaussian density with mean `mean` and standard deviation `sigma`. */
const gaussian = (position: number, mean: number, sigma: number): number =>
  Math.exp(-((position - mean) ** 2) / (2 * sigma * sigma)) / (Math.sqrt(2 * Math.PI) * sigma)

function series(fields: Partial<SeriesModel> & Pick<SeriesModel, 'id' | 'label' | 'values'>): SeriesModel {
  return { unit: null, scale: 'linear', reference: null, referenceKind: '无', threshold: null, ...fields }
}

function logSeries(id: string, label: string, values: number[], threshold: number): SeriesModel {
  return series({ id, label, values, scale: 'log', threshold })
}

/** The conservation ledger every Crank–Nicolson run carries (frame 0 is the initial state). */
function ledger(): SeriesModel[] {
  return [
    logSeries('norm_error', '|N − 1|', range(FRAMES, (f) => (f === 0 ? 2.2e-16 : 3.1e-15 + f * 1e-17)), 1e-10),
    logSeries('energy_drift', '相对能量漂移', range(FRAMES, (f) => (f === 0 ? 0 : 1.2e-14 + f * 2e-16)), 1e-10),
    logSeries('continuity_residual', '相对连续性残差', range(FRAMES, (f) => (f === 0 ? 0 : 2.5e-13 + f * 1e-15)), 1e-10),
  ]
}

/** `free-packet`, k = 4, Δx = 0.2 on ±40: numerically slow and hits the wall at frame 95 (spec §6). */
export function freePacketModel(): EvolutionModel {
  const dx = 0.2
  const k = 4
  const x = range(401, (index) => Number((-40 + index * dx).toFixed(10)))
  const times = range(FRAMES, (f) => (f * 12) / 120)
  const sigma = (t: number): number => 2 * Math.sqrt(1 + (t / 8) ** 2)
  const velocity = Math.sin(k * dx) / dx
  const densities = times.map((t) =>
    x.map((position, at) => (at === 0 || at === 400 ? 0 : gaussian(position, -10 + velocity * t, sigma(t)))),
  )
  const phase = (position: number, t: number): number => k * (position + 10) - (k * k * t) / 2
  const edge = range(FRAMES, (f) => Math.min(0.5, 10 ** (-38.2 + (f * 32.21) / 95)))
  return {
    kind: 'evolution',
    identity: 'lab1d:free-packet?k=4&dx=0.2',
    title: '自由波包',
    x,
    potential: { x, v: x.map(() => 0), knots: null, asymptoteLabel: '0' },
    walls: { left: 'computational', right: 'computational' },
    headlineIds: {
      density: ['mean_x', 'sigma_x'],
      observable: ['mean_x_end'],
      diagnostics: ['norm_error', 'energy_drift', 'continuity_residual'],
    },
    runMetrics: [
      metric({
        id: 'mean_x_end',
        label: '⟨x⟩',
        unit: 'bohr',
        value: -10 + velocity * 12,
        reference: 38,
        referenceKind: '解析解',
        state: 'warn',
        scope: 'run',
      }),
    ],
    trust: [
      trustRow('norm', '|N − 1|', 4.3e-15, 1e-10, 'ok'),
      trustRow('energy', '相对能量漂移', 3.6e-14, 1e-10, 'ok'),
      trustRow('continuity', '相对连续性残差', 3.7e-13, 1e-10, 'ok'),
      trustRow('edge', '盒壁带概率', 0.5, 1e-6, 'warn'),
      trustRow('resolution', 'k_max·Δx', 1.175, 0.5, 'warn'),
      trustRow('time_step', '3ΔH·Δt/2', 0.0087, 0.15, 'ok'),
    ],
    warnings: [
      { id: 'wall', text: '波包在第 95 帧（t = 9.5 ħ/Eₕ）触及计算盒壁：盒壁带概率超过 1e-6，此后的结果受盒子影响。' },
      { id: 'resolution', text: 'k·Δx = 0.8 > 0.5：每个波长只有约 8 个格点，数值色散使波包走慢。' },
    ],
    deliberateDemo: { warningIds: ['resolution', 'wall'], note: '故意演示：粗网格让波包走慢，盒子太小让波包撞墙。' },
    signConvention: SIGN_CONVENTION,
    contract: [
      { label: '格式', value: 'Crank–Nicolson' },
      { label: 'Δx', value: '0.2 bohr' },
      { label: 'Δt', value: '0.005 ħ/Eₕ' },
    ],
    times,
    psiReal: densities.map((row, f) => row.map((rho, at) => Math.sqrt(rho) * Math.cos(phase(x[at], times[f])))),
    psiImag: densities.map((row, f) => row.map((rho, at) => Math.sqrt(rho) * Math.sin(phase(x[at], times[f])))),
    densityMax: gaussian(0, 0, 2),
    energy0: k * k / 2 + 1 / (8 * 4),
    series: [
      ...ledger(),
      logSeries('edge_probability', '盒壁带概率', edge, 1e-6),
      series({
        id: 'mean_x',
        label: '⟨x⟩',
        unit: 'bohr',
        values: times.map((t) => -10 + velocity * t),
        reference: times.map((t) => -10 + k * t),
        referenceKind: '解析解',
      }),
      series({
        id: 'sigma_x',
        label: 'σₓ',
        unit: 'bohr',
        values: times.map(sigma),
        reference: times.map(sigma),
        referenceKind: '解析解',
      }),
    ],
    firstEdgeFrame: 95,
    stepsPerFrame: 20,
    dt: 0.005,
    referenceDensity: times.map((t) => x.map((position) => gaussian(position, -10 + k * t, sigma(t)))),
  }
}

/** `barrier`, E₀ = 0.5, w = 2: P_T = T̄ = 0.07597 against T(E₀) = 0.07065 (spec §6). */
export function barrierModel(): EvolutionModel {
  const x = range(901, (index) => Number((-90 + index * 0.2).toFixed(10)))
  const times = range(FRAMES, (f) => (f * 55) / 120)
  const transmitted = 0.07597
  const sigma = (t: number): number => 5 * Math.sqrt(1 + (t / 50) ** 2)
  const logistic = (t: number): number => 1 / (1 + Math.exp(-(t - 25) / 3))
  const densities = times.map((t) =>
    x.map((position, at) => {
      if (at === 0 || at === 900) return 0
      if (t <= 25) return gaussian(position, -25 + t, sigma(t))
      return (1 - transmitted) * gaussian(position, 25 - t, sigma(t)) + transmitted * gaussian(position, t - 25, sigma(t))
    }),
  )
  const right = times.map((t) => transmitted * logistic(t))
  const inside = times.map((t) => 0.02 * Math.exp(-(((t - 25) / 3) ** 2)))
  return {
    kind: 'evolution',
    identity: 'lab1d:barrier?height=1&energy=0.5&width=2',
    title: '方势垒散射',
    x,
    potential: {
      x,
      v: x.map((position) => (Math.abs(position) < 1 ? 1 : Math.abs(position) === 1 ? 0.5 : 0)),
      knots: { x: [-1, -1, 1, 1], v: [0, 1, 1, 0] },
      asymptoteLabel: '0',
    },
    walls: { left: 'computational', right: 'computational' },
    headlineIds: {
      density: ['p_right'],
      observable: ['transmission', 'plane_wave_transmission'],
      diagnostics: ['norm_error', 'continuity_residual'],
    },
    runMetrics: [
      metric({
        id: 'transmission',
        label: 'P_T',
        value: transmitted,
        reference: 0.07597,
        referenceKind: '动量平均透射率',
        scope: 'run',
        state: 'ok',
      }),
      metric({ id: 'plane_wave_transmission', label: 'T(E₀)', value: 0.07065, referenceKind: '解析解', scope: 'run' }),
    ],
    trust: [
      trustRow('norm', '|N − 1|', 5.1e-15, 1e-10, 'ok'),
      trustRow('energy', '相对能量漂移', 2.2e-14, 1e-10, 'ok'),
      trustRow('continuity', '相对连续性残差', 4.4e-13, 1e-10, 'ok'),
      trustRow('edge', '盒壁带概率', 2.0e-11, 1e-6, 'ok'),
      trustRow('resolution', 'k_max·Δx', 0.08, 0.5, 'ok'),
      trustRow('time_step', '3ΔH·Δt/2', 0.0021, 0.15, 'ok'),
    ],
    warnings: [],
    deliberateDemo: null,
    signConvention: SIGN_CONVENTION,
    contract: [{ label: '格式', value: 'Crank–Nicolson' }],
    times,
    psiReal: densities.map((row) => row.map((rho, at) => Math.sqrt(rho) * Math.cos(x[at]))),
    psiImag: densities.map((row) => row.map((rho, at) => Math.sqrt(rho) * Math.sin(x[at]))),
    densityMax: gaussian(0, 0, 5),
    energy0: 0.505,
    series: [
      ...ledger(),
      logSeries('edge_probability', '盒壁带概率', range(FRAMES, (f) => 10 ** (-28.7 + f * 0.15)), 1e-6),
      series({ id: 'mean_x', label: '⟨x⟩', unit: 'bohr', values: times.map((t) => (t <= 25 ? -25 + t : 25 - t)) }),
      series({ id: 'sigma_x', label: 'σₓ', unit: 'bohr', values: times.map(sigma) }),
      series({ id: 'p_left', label: 'P_L', values: right.map((value, f) => 1 - value - inside[f]) }),
      series({ id: 'p_barrier', label: 'P_势垒', values: inside }),
      series({ id: 'p_right', label: 'P_R', values: right }),
      series({ id: 'flux_right', label: 'Φ', values: right.map((value) => value - 1e-13) }),
    ],
    firstEdgeFrame: null,
    stepsPerFrame: 23,
    dt: 55 / 120 / 23,
    referenceDensity: null,
  }
}

/** `ring-packet`, k = 2: split-operator on the periodic [−40, 40) (spec §6). */
export function ringPacketModel(): EvolutionModel {
  const x = range(400, (index) => Number((-40 + index * 0.2).toFixed(10)))
  const times = range(FRAMES, (f) => (f * 12) / 120)
  const sigma = (t: number): number => 2 * Math.sqrt(1 + (t / 8) ** 2)
  const densities = times.map((t) => x.map((position) => gaussian(position, -10 + 2 * t, sigma(t))))
  return {
    kind: 'evolution',
    identity: 'lab1d:ring-packet?k=2',
    title: '环上的波包',
    x,
    potential: { x, v: x.map(() => 0), knots: null, asymptoteLabel: null },
    walls: { left: 'periodic', right: 'periodic' },
    headlineIds: { density: ['mean_x'], observable: [], diagnostics: ['energy_drift'] },
    runMetrics: [],
    trust: [
      trustRow('norm', '|N − 1|', 1.3e-13, 1e-10, 'ok'),
      trustRow('energy', '相对能量起伏', 2.1e-5, 1e-3, 'ok'),
      trustRow('continuity', '相对连续性残差', 4.0e-5, 1e-3, 'ok'),
      trustRow('resolution', 'k_max/(π/Δx)', 0.15, 1, 'ok'),
    ],
    warnings: [],
    deliberateDemo: null,
    signConvention: SIGN_CONVENTION,
    contract: [{ label: '格式', value: '分裂算符（Strang）' }],
    times,
    psiReal: densities.map((row) => row.map((rho, at) => Math.sqrt(rho) * Math.cos(2 * x[at]))),
    psiImag: densities.map((row) => row.map((rho, at) => Math.sqrt(rho) * Math.sin(2 * x[at]))),
    densityMax: gaussian(0, 0, 2),
    energy0: 2.03125,
    series: [
      logSeries('norm_error', '|N − 1|', range(FRAMES, (f) => (f === 0 ? 2.2e-16 : 1.3e-13)), 1e-10),
      logSeries('energy_drift', '相对能量起伏', range(FRAMES, (f) => (f === 0 ? 0 : 2.1e-5 * Math.abs(Math.sin(f / 7)))), 1e-3),
      logSeries('continuity_residual', '相对连续性残差', range(FRAMES, (f) => (f === 0 ? 0 : 4.0e-5)), 1e-3),
      series({ id: 'mean_x', label: '⟨x⟩', unit: 'bohr', values: times.map((t) => -10 + 2 * t) }),
      series({ id: 'sigma_x', label: 'σₓ', unit: 'bohr', values: times.map(sigma) }),
    ],
    firstEdgeFrame: null,
    stepsPerFrame: 2,
    dt: 0.05,
    referenceDensity: densities,
  }
}

/** A viewport and the chrome insets the shell reserves there (spec §4.4 可绘区). */
export interface StageViewport {
  name: string
  width: number
  height: number
  insets: Insets
  /** False where a transient drawer leaves too little room to promise every chip. */
  roomy: boolean
}

/**
 * The spec §7 geometry viewports. Insets: controls 16 + 320 + 16 = 352 open;
 * detail 16 + 360 + 16 = 392 open, or 16 + 120 + 16 for its closed opener;
 * header 56 + 8; desktop time pill ≈ 136 + 24; phone header, chip and
 * legend ≈ 100; embed link, chip and legend 12 + 36 + 8 … ≈ 106; embed
 * compact time pill ≈ 60 + 12 + 8 (spec-review UX-1 arithmetic).
 */
export const STAGE_VIEWPORTS: readonly StageViewport[] = [
  { name: '1600×900 panels open', width: 1600, height: 900, insets: { top: 64, right: 392, bottom: 160, left: 352 }, roomy: true },
  { name: '1280×800 panels open', width: 1280, height: 800, insets: { top: 64, right: 392, bottom: 160, left: 352 }, roomy: true },
  { name: '1180×800 detail closed', width: 1180, height: 800, insets: { top: 64, right: 152, bottom: 160, left: 352 }, roomy: true },
  { name: '390×844 drawers closed', width: 390, height: 844, insets: { top: 100, right: 12, bottom: 150, left: 12 }, roomy: true },
  { name: '390×844 drawer open', width: 390, height: 844, insets: { top: 100, right: 12, bottom: 591, left: 12 }, roomy: false },
  { name: 'embed 686×429', width: 686, height: 429, insets: { top: 106, right: 12, bottom: 80, left: 12 }, roomy: true },
  { name: 'embed 360×450', width: 360, height: 450, insets: { top: 106, right: 12, bottom: 80, left: 12 }, roomy: true },
]
```

- [ ] **Step 4: Register the new modules in the coverage manifest (both lists, sorted)**

Run (from the worktree root):

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && node -e "const fs=require('fs');const p='web/coverage-scope.json';const s=JSON.parse(fs.readFileSync(p,'utf8'));const add=['src/components/lab1d/model.ts','src/test/lab1dFixtures.ts'];for(const k of ['coverageGated','pragmaScanned']){s[k]=[...new Set([...s[k],...add])].sort()}fs.writeFileSync(p,JSON.stringify(s,null,2)+'\n');console.log(s.coverageGated.length, s.pragmaScanned.length)"
```

Expected output: `65 67` (the `coverageGated` and `pragmaScanned` lengths).

- [ ] **Step 5: Run the task's specs and watch them pass**

Run:

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && cd web && npm exec --no -- vitest run src/components/lab1d/model.test.ts src/test/lab1dFixtures.test.ts
```

Expected: `Test Files  2 passed (2)` and `Tests  26 passed (26)`.

- [ ] **Step 6: Run the gates**

Run (from the worktree root):

```bash
set -o pipefail && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run test 2>&1 | tail -4
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run typecheck
```

Expected: the test run ends with

```text
assert-no-skips: 1583 tests in 68 spec files, all passed, 0 skipped, 0 todo.
assert-coverage-scope: this run RESOLVED the coverage config coverage-scope.json carries (provider v8, no custom provider module), captured from vitest's own resolved config by globalSetup.
assert-coverage-scope: the report lists 65 module(s), exactly matching coverage-scope.json.
assert-coverage-scope: all 65 meet the per-file thresholds (statements 90%, branches 85%, functions 90%, lines 90%), recomputed from the report this run wrote (not observed while instrumenting).
```

and `typecheck` prints nothing after its `> tsc -b --pretty false` banner and exits 0.

- [ ] **Step 7: Commit**

```bash
git add web/coverage-scope.json \
  web/src/components/lab1d/model.test.ts \
  web/src/components/lab1d/model.ts \
  web/src/test/lab1dFixtures.test.ts \
  web/src/test/lab1dFixtures.ts
git commit -F - <<'MSG'
feat(web): 1D lab view models and spec-number fixtures

Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo
MSG
```


---

### Task C3: Stage layout inside `plotRect`, and the warning strip

Complexity: judgment

Spec §4.4 可绘区 and the spec-review finding UX-1: the drawable area is the measured stage minus every open chrome box, and the warning strip, the headline chips, the axes and the walls must all land inside it — including the 686 × 429 and 360 × 450 textbook embeds. `stageLayout.ts` is the pure arithmetic: an upper-bound text width (CJK and ⚠ one em, everything else 0.62 em), a wrapping/cutting rule, the strip on top (at most half the height; ⚠ + the first warning verbatim, the deliberate-demo note verbatim, 「另有 n 条（见可信度卡片）」), the chips flowing under it, and the body below; `axisFrame` gives every view the same axis margins; `overlayReason` says why `grid` (nodes < 4 px apart) or `re`/`im` (< 6 display points per wavelength) cannot be offered (spec §4.4 叠加层). `WarningStrip` draws the strip inside the stage svg, so embeds show it (spec D14, UX-5), with every text whole in its `<title>`. The spec renders the strip inside an `<svg>` because React 19 hoists a `<title>` rendered outside one to the document head.

**Files:**
- Create: `web/src/components/lab1d/stageLayout.ts`
- Create: `web/src/components/lab1d/WarningStrip.tsx`
- Modify: `web/src/lab.css`
- Modify: `web/coverage-scope.json`
- Test: `web/src/components/lab1d/stageLayout.test.ts`

**Interfaces:**
- Consumes: From C2: `headlineQualifier`, `headlineText`, `pointsPerWavelength`, `Lab1dModel`, `MetricModel`, `Rect`, fixtures and `STAGE_VIEWPORTS`.
- Produces: `STAGE_FONT_SIZE = 12`, `LINE_HEIGHT = 16`, `CHIP_HEIGHT = 22`, `CHIP_GAP = 6`, `PAD = 8`, `AXIS_MARGIN = {top: 16, right: 46, bottom: 34, left: 46, rightBare: 12}`; `textWidth(text, fontSize): number`; `truncateText(text, maxWidth, fontSize): string`; `wrapText(text, maxWidth, fontSize, maxLines): string[]`; `WarningContent`, `warningContent(model): WarningContent | null`; `WarningLayout {box, lines, full}`; `HeadlineLayout {metric, text, box}`; `StageLayout {plot, warning, headlines, body}`; `chipLabel(model, metric): string`; `layoutStage(model, plot: Rect, headlines): StageLayout`; `axisFrame(body: Rect, rightAxis: boolean): Rect`; `insideRect(inner, outer): boolean`; `GRID_MIN_SPACING_PX = 4`; `MIN_POINTS_PER_WAVELENGTH = 6`; `overlayReason(model, overlay: string, frame: number, plotWidth: number): string | null`; `WarningStrip({ layout: WarningLayout | null })` → `g.qv-lab1d-warning[data-lab1d-warning][data-box=warning]`.

- [ ] **Step 1: Write the failing test**

File: `web/src/components/lab1d/stageLayout.test.ts`

```ts
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'

import {
  barrierModel,
  freePacketModel,
  infiniteWellModel,
  oscillatorModel,
  ringModel,
  ringPacketModel,
  STAGE_VIEWPORTS,
} from '../../test/lab1dFixtures'
import { headlinesFor, plotRect, type Lab1dModel, type Rect } from './model'
import {
  axisFrame,
  chipLabel,
  insideRect,
  layoutStage,
  overlayReason,
  textWidth,
  truncateText,
  warningContent,
  wrapText,
} from './stageLayout'
import { WarningStrip } from './WarningStrip'

const MODELS: readonly (() => Lab1dModel)[] = [
  infiniteWellModel,
  oscillatorModel,
  ringModel,
  freePacketModel,
  barrierModel,
  ringPacketModel,
]

/** Markup with the three entities React escapes turned back into characters. */
const unescape = (markup: string): string =>
  markup.replaceAll('&gt;', '>').replaceAll('&lt;', '<').replaceAll('&amp;', '&')

const overlap = (a: Rect, b: Rect): boolean =>
  Math.min(a.x + a.width, b.x + b.width) > Math.max(a.x, b.x) + 0.01 &&
  Math.min(a.y + a.height, b.y + b.height) > Math.max(a.y, b.y) + 0.01

describe('text measurement', () => {
  it('counts CJK and ⚠ as a full em and everything else as 0.62 em', () => {
    expect(textWidth('盒壁', 12)).toBe(24)
    expect(textWidth('⚠', 10)).toBe(10)
    expect(textWidth('ab', 10)).toBeCloseTo(12.4, 12)
    expect(textWidth('', 12)).toBe(0)
  })

  it('cuts with an ellipsis only when the text does not fit', () => {
    expect(truncateText('盒壁带概率', 60, 12)).toBe('盒壁带概率')
    expect(truncateText('盒壁带概率', 40, 12)).toBe('盒壁…')
    expect(truncateText('盒壁带概率', 5, 12)).toBe('')
  })

  it('wraps at any character and marks left-over text on the last line', () => {
    expect(wrapText('一二三四五六', 36, 12, 3)).toEqual(['一二三', '四五六'])
    expect(wrapText('一二三四五六七', 36, 12, 2)).toEqual(['一二三', '四五…'])
    expect(wrapText('一二三', 36, 12, 0)).toEqual([])
    expect(wrapText('', 36, 12, 2)).toEqual([])
  })
})

describe('warningContent', () => {
  it('takes the first warning and the deliberate-demo note verbatim and counts the rest', () => {
    const packet = freePacketModel()
    expect(warningContent(packet)).toEqual({
      first: packet.warnings[0].text,
      note: '故意演示：粗网格让波包走慢，盒子太小让波包撞墙。',
      more: 1,
      full: [...packet.warnings.map((warning) => warning.text), packet.deliberateDemo!.note].join('\n'),
    })
    expect(warningContent(barrierModel())).toBeNull()
    expect(warningContent({ ...barrierModel(), deliberateDemo: { warningIds: [], note: '只有说明' } })).toMatchObject({
      first: null,
      note: '只有说明',
      more: 0,
    })
  })
})

describe('layoutStage keeps the strip, the chips and the body inside plotRect', () => {
  for (const viewport of STAGE_VIEWPORTS) {
    it(`at ${viewport.name}`, () => {
      const plot = plotRect(viewport.width, viewport.height, viewport.insets)
      for (const build of MODELS) {
        const model = build()
        for (const view of Object.keys(model.headlineIds)) {
          const headlines = headlinesFor(model, view, 3, 60)
          const layout = layoutStage(model, plot, headlines)
          const boxes = [
            ...(layout.warning === null ? [] : [layout.warning.box]),
            ...layout.headlines.map((chip) => chip.box),
            layout.body,
            axisFrame(layout.body, true),
          ]
          for (const box of boxes) expect(insideRect(box, plot), `${model.title} ${view}`).toBe(true)
          for (const [index, chip] of layout.headlines.entries()) {
            if (layout.warning !== null) expect(overlap(chip.box, layout.warning.box)).toBe(false)
            for (const other of layout.headlines.slice(index + 1)) expect(overlap(chip.box, other.box)).toBe(false)
            expect(chip.box.y + chip.box.height).toBeLessThanOrEqual(layout.body.y)
          }
          if (viewport.roomy) {
            expect(layout.headlines).toHaveLength(headlines.length)
            expect(layout.body.height).toBeGreaterThanOrEqual(80)
          }
          if (warningContent(model) !== null && viewport.roomy) expect(layout.warning).not.toBeNull()
        }
      }
    })
  }

  it('draws the view alone in a plot too small to furnish', () => {
    const model = freePacketModel()
    const plot = { x: 10, y: 10, width: 30, height: 200 }
    expect(layoutStage(model, plot, headlinesFor(model, 'density', 0, 0))).toEqual({
      plot,
      warning: null,
      headlines: [],
      body: plot,
    })
  })

  it('cuts a chip wider than the plot with an ellipsis instead of overflowing', () => {
    const model = freePacketModel()
    const plot = { x: 0, y: 0, width: 120, height: 400 }
    const [chip] = layoutStage(model, plot, headlinesFor(model, 'observable', 0, 0)).headlines
    expect(chip.box.width).toBe(120)
    expect(chip.text.endsWith('…')).toBe(true)
    expect(chipLabel(model, chip.metric)).toBe('⟨x⟩ = 33.0414 bohr（解析解 38.0000） · 截至 t = 12.00 ħ/Eₕ')
  })

  it('gives the axes their margins and never a negative frame', () => {
    expect(axisFrame({ x: 0, y: 0, width: 400, height: 300 }, true)).toEqual({ x: 46, y: 16, width: 308, height: 250 })
    expect(axisFrame({ x: 0, y: 0, width: 400, height: 300 }, false)).toEqual({ x: 46, y: 16, width: 342, height: 250 })
    expect(axisFrame({ x: 0, y: 0, width: 20, height: 20 }, true)).toEqual({ x: 46, y: 16, width: 0, height: 0 })
  })
})

describe('WarningStrip', () => {
  it('shows the first warning and the demo note, and keeps every text whole in its title', () => {
    const model = freePacketModel()
    const plot = plotRect(686, 429, { top: 106, right: 12, bottom: 80, left: 12 })
    const layout = layoutStage(model, plot, [])
    // Inside an <svg>, as on the stage: outside one, React 19 hoists <title> to the document head.
    const markup = unescape(
      renderToStaticMarkup(createElement('svg', null, createElement(WarningStrip, { layout: layout.warning }))),
    )
    expect(markup).toContain(
      `<g class="qv-lab1d-warning" data-lab1d-warning="" data-box="warning"><title>${model.warnings[0].text}\n${model.warnings[1].text}\n${model.deliberateDemo!.note}</title>`,
    )
    const shown = markup.replace(/<title>[\s\S]*?<\/title>/, '').replace(/<[^>]+>/g, '')
    expect(shown).toContain(`⚠ ${model.warnings[0].text}`)
    expect(shown).toContain(model.deliberateDemo!.note)
    expect(shown).toContain('另有 1 条（见可信度卡片）')
    expect(markup).not.toMatch(/NaN|Infinity/)
  })

  it('renders nothing without warnings', () => {
    expect(renderToStaticMarkup(createElement(WarningStrip, { layout: null }))).toBe('')
  })
})

describe('overlayReason', () => {
  it('refuses the grid overlay when display nodes would be closer than 4 px on screen', () => {
    // 401 display nodes across a 662 − 92 = 570 px frame: 1.4 px apart.
    expect(overlayReason(freePacketModel(), 'grid', 0, 662)).toBe('网格点过密：屏幕上相邻格点约 1.4 px，不足 4 px')
    expect(overlayReason(infiniteWellModel(), 'grid', 0, 662)).toBeNull()
  })

  it('refuses Re/Im when a wavelength has fewer than 6 display points, and allows them otherwise', () => {
    // k = 4 on Δx = 0.2: 2π / 0.8 = 7.85 points per wavelength.
    expect(overlayReason(freePacketModel(), 're', 0, 800)).toBeNull()
    const coarse = freePacketModel()
    const x = coarse.x
    const fast = {
      ...coarse,
      psiReal: coarse.psiReal.map((row) => row.map((value, at) => Math.hypot(value, coarse.psiImag[0][at]) * Math.cos(8 * x[at]))),
      psiImag: coarse.psiImag.map((row) => row.map((value, at) => Math.hypot(coarse.psiReal[0][at], value) * Math.sin(8 * x[at]))),
    }
    expect(overlayReason(fast, 'im', 0, 800)).toBe('每个波长只有约 3.9 个显示点（少于 6 个），实部与虚部画出来会失真')
    expect(overlayReason(infiniteWellModel(), 're', 0, 800)).toBeNull()
    expect(overlayReason(freePacketModel(), 'ref', 0, 800)).toBeNull()
  })
})
```

- [ ] **Step 2: Run it and watch it fail**

Run:

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && cd web && npm exec --no -- vitest run src/components/lab1d/stageLayout.test.ts
```

Expected: FAIL, because the module under test does not exist yet (vitest words it `Cannot find module …` in the node environment and `Failed to resolve import …` under jsdom). The reference run printed:

```text
Error: Cannot find module './stageLayout' imported from '<worktree>/web/src/components/lab1d/stageLayout.test.ts'
Test Files  1 failed (1)
Tests  no tests
```

- [ ] **Step 3: Implement**

File: `web/src/components/lab1d/stageLayout.ts`

```ts
/**
 * Where the stage puts its furniture inside the drawable rectangle: the
 * warning strip on top, the ≤ 3 headline chips under it, and the body (the
 * view with its own axes) below. Pure arithmetic over an upper-bound text
 * width, so the geometry tests can prove every box stays inside plotRect at
 * every spec §7 viewport without a layout engine.
 */
import { headlineQualifier, headlineText, pointsPerWavelength, type Lab1dModel, type MetricModel, type Rect } from './model'

export const STAGE_FONT_SIZE = 12
export const LINE_HEIGHT = 16
export const CHIP_HEIGHT = 22
export const CHIP_GAP = 6
export const PAD = 8
/** Room the body's own axes take inside it: tick labels, titles, the right energy axis. */
export const AXIS_MARGIN = { top: 16, right: 46, bottom: 34, left: 46, rightBare: 12 } as const

/** Below this the stage draws the view alone: no strip, no chips. */
const MIN_FURNISHED = { width: 40, height: 24 } as const

/** CJK, full-width forms and symbols such as ⚠ take a full em; everything else ≤ 0.62 em. */
function isWide(codePoint: number): boolean {
  return (
    (codePoint >= 0x1100 && codePoint <= 0x115f) ||
    (codePoint >= 0x2600 && codePoint <= 0x27bf) ||
    (codePoint >= 0x2e80 && codePoint <= 0xa4cf) ||
    (codePoint >= 0xac00 && codePoint <= 0xd7a3) ||
    (codePoint >= 0xf900 && codePoint <= 0xfaff) ||
    (codePoint >= 0xfe30 && codePoint <= 0xfe4f) ||
    (codePoint >= 0xff00 && codePoint <= 0xff60) ||
    (codePoint >= 0xffe0 && codePoint <= 0xffe6)
  )
}

/** An upper bound on the rendered width of `text` at `fontSize` px. */
export function textWidth(text: string, fontSize: number): number {
  let ems = 0
  for (const character of text) ems += isWide(character.codePointAt(0) ?? 0) ? 1 : 0.62
  return ems * fontSize
}

/** `text` cut to fit `maxWidth`, ending in "…" when anything was cut. */
export function truncateText(text: string, maxWidth: number, fontSize: number): string {
  if (textWidth(text, fontSize) <= maxWidth) return text
  const characters = Array.from(text)
  while (characters.length > 0 && textWidth(`${characters.join('')}…`, fontSize) > maxWidth) characters.pop()
  return characters.length === 0 ? '' : `${characters.join('')}…`
}

/**
 * Greedy wrap at any character (the lab's text is mostly CJK) into at most
 * `maxLines` lines; the last line ends in "…" when text was left over.
 */
export function wrapText(text: string, maxWidth: number, fontSize: number, maxLines: number): string[] {
  if (maxLines <= 0 || maxWidth <= 0 || text === '') return []
  const lines: string[] = []
  let current = ''
  for (const character of text) {
    if (current !== '' && textWidth(current + character, fontSize) > maxWidth) {
      lines.push(current)
      current = ''
    }
    current += character
  }
  lines.push(current)
  if (lines.length <= maxLines) return lines
  const kept = lines.slice(0, maxLines)
  kept[maxLines - 1] = truncateText(`${kept[maxLines - 1]}${lines[maxLines]}`, maxWidth, fontSize)
  return kept
}

export interface WarningContent {
  /** The first warning verbatim, or null. */
  first: string | null
  /** The deliberate-demo note verbatim, or null. */
  note: string | null
  /** How many further warnings the trust card lists. */
  more: number
  /** Every warning and the note, verbatim, for the strip's <title>. */
  full: string
}

/** What the warning strip says (spec §4.4): ⚠ + the first warning, the demo note, "另有 n 条". */
export function warningContent(model: Lab1dModel): WarningContent | null {
  const first = model.warnings[0]?.text ?? null
  const note = model.deliberateDemo?.note ?? null
  if (first === null && note === null) return null
  const full = [...model.warnings.map((warning) => warning.text), ...(note === null ? [] : [note])].join('\n')
  return { first, note, more: Math.max(0, model.warnings.length - 1), full }
}

export interface WarningLayout {
  box: Rect
  lines: readonly string[]
  full: string
}

export interface HeadlineLayout {
  metric: MetricModel
  /** The chip text as drawn (cut with "…" only when the plot is narrower than it). */
  text: string
  box: Rect
}

export interface StageLayout {
  plot: Rect
  warning: WarningLayout | null
  headlines: readonly HeadlineLayout[]
  /** Where the view draws, its own axes included. */
  body: Rect
}

function layoutWarning(content: WarningContent, plot: Rect): WarningLayout | null {
  const width = plot.width - 2 * PAD
  const budget = Math.max(0, Math.floor((plot.height / 2 - PAD) / LINE_HEIGHT))
  const lines = [
    ...wrapText(`⚠ ${content.first ?? content.note ?? ''}`, width, STAGE_FONT_SIZE, 2),
    ...(content.first === null || content.note === null ? [] : wrapText(content.note, width, STAGE_FONT_SIZE, 2)),
    ...(content.more > 0 ? [truncateText(`另有 ${content.more} 条（见可信度卡片）`, width, STAGE_FONT_SIZE)] : []),
  ].slice(0, budget)
  if (lines.length === 0) return null
  return {
    box: { x: plot.x, y: plot.y, width: plot.width, height: lines.length * LINE_HEIGHT + PAD },
    lines,
    full: content.full,
  }
}

/** The chip label: headline text, plus the run qualifier when there is one. */
export function chipLabel(model: Lab1dModel, metric: MetricModel): string {
  const qualifier = headlineQualifier(model, metric)
  const text = headlineText(metric)
  return qualifier === null ? text : `${text} · ${qualifier}`
}

/**
 * Lay out the strip, the chips and the body inside `plot`. The strip takes
 * at most half the height; chips flow left to right and wrap; a chip that
 * would push the body below the plot is dropped (only in a transient, tiny
 * plot such as a phone with a drawer open).
 */
export function layoutStage(model: Lab1dModel, plot: Rect, headlines: readonly MetricModel[]): StageLayout {
  if (plot.width < MIN_FURNISHED.width || plot.height < MIN_FURNISHED.height) {
    return { plot, warning: null, headlines: [], body: plot }
  }
  const bottom = plot.y + plot.height
  const content = warningContent(model)
  const warning = content === null ? null : layoutWarning(content, plot)
  let top = warning === null ? plot.y : warning.box.y + warning.box.height + CHIP_GAP
  const chips: HeadlineLayout[] = []
  let x = plot.x
  let rowTop = top
  for (const metric of headlines) {
    const full = chipLabel(model, metric)
    const width = Math.min(textWidth(full, STAGE_FONT_SIZE) + 2 * PAD, plot.width)
    if (x > plot.x && x + width > plot.x + plot.width) {
      x = plot.x
      rowTop += CHIP_HEIGHT + CHIP_GAP
    }
    if (rowTop + CHIP_HEIGHT > bottom) break
    chips.push({
      metric,
      text: truncateText(full, width - 2 * PAD, STAGE_FONT_SIZE),
      box: { x, y: rowTop, width, height: CHIP_HEIGHT },
    })
    x += width + CHIP_GAP
  }
  if (chips.length > 0) top = rowTop + CHIP_HEIGHT + CHIP_GAP
  return {
    plot,
    warning,
    headlines: chips,
    body: { x: plot.x, y: Math.min(top, bottom), width: plot.width, height: Math.max(0, bottom - top) },
  }
}

/** The data rectangle inside a body once its axes have their margins. */
export function axisFrame(body: Rect, rightAxis: boolean): Rect {
  const left = AXIS_MARGIN.left
  const right = rightAxis ? AXIS_MARGIN.right : AXIS_MARGIN.rightBare
  return {
    x: body.x + left,
    y: body.y + AXIS_MARGIN.top,
    width: Math.max(0, body.width - left - right),
    height: Math.max(0, body.height - AXIS_MARGIN.top - AXIS_MARGIN.bottom),
  }
}

/** True when `inner` lies inside `outer` (to a hundredth of a pixel). */
export function insideRect(inner: Rect, outer: Rect): boolean {
  const slack = 0.01
  return (
    inner.x >= outer.x - slack &&
    inner.y >= outer.y - slack &&
    inner.x + inner.width <= outer.x + outer.width + slack &&
    inner.y + inner.height <= outer.y + outer.height + slack
  )
}

/** The `grid` overlay needs this many pixels between neighbouring display nodes (spec §4.4). */
export const GRID_MIN_SPACING_PX = 4
/** Re ψ / Im ψ need this many display points per wavelength (spec §4.4). */
export const MIN_POINTS_PER_WAVELENGTH = 6

/**
 * Why an overlay cannot be offered on a plot `plotWidth` px wide, or null
 * when it can. The shell passes this as OverlayOption.reason, so the control
 * says the same thing the stage would otherwise have to hide.
 */
export function overlayReason(model: Lab1dModel, overlay: string, frame: number, plotWidth: number): string | null {
  if (overlay === 'grid') {
    const frameWidth = Math.max(0, plotWidth - AXIS_MARGIN.left - AXIS_MARGIN.right)
    const spacing = frameWidth / Math.max(1, model.x.length - 1)
    return spacing < GRID_MIN_SPACING_PX
      ? `网格点过密：屏幕上相邻格点约 ${spacing.toFixed(1)} px，不足 ${GRID_MIN_SPACING_PX} px`
      : null
  }
  if ((overlay === 're' || overlay === 'im') && model.kind === 'evolution') {
    const points = pointsPerWavelength(model, frame)
    return points < MIN_POINTS_PER_WAVELENGTH
      ? `每个波长只有约 ${points.toFixed(1)} 个显示点（少于 ${MIN_POINTS_PER_WAVELENGTH} 个），实部与虚部画出来会失真`
      : null
  }
  return null
}
```

File: `web/src/components/lab1d/WarningStrip.tsx`

```tsx
import { LINE_HEIGHT, PAD, STAGE_FONT_SIZE, type WarningLayout } from './stageLayout'

/**
 * The warning strip at the top of the drawable area (spec §4.4, D14): ⚠ and
 * the server's first warning verbatim, the deliberate-demo note verbatim, and
 * 「另有 n 条（见可信度卡片）」. Drawn inside the stage svg, so an embedded
 * textbook figure shows it too; the <title> carries every text in full when a
 * narrow plot had to wrap or cut a line.
 */
export function WarningStrip({ layout }: { layout: WarningLayout | null }) {
  if (layout === null) return null
  const { box, lines, full } = layout
  return (
    <g className="qv-lab1d-warning" data-lab1d-warning="" data-box="warning">
      <title>{full}</title>
      <rect x={box.x} y={box.y} width={box.width} height={box.height} rx={6} />
      <text>
        {lines.map((line, index) => (
          <tspan
            key={index}
            x={box.x + PAD}
            y={box.y + PAD / 2 + STAGE_FONT_SIZE + index * LINE_HEIGHT}
          >
            {line}
          </tspan>
        ))}
      </text>
    </g>
  )
}
```

Append to the end of `web/src/lab.css`:

```css

/* ---- 1D lab: warning strip (spec §4.4; drawn inside the stage svg) ---- */
.qv-lab1d-warning rect { fill: rgba(253,214,99,.12); stroke: rgba(253,214,99,.5); stroke-width: 1; }
.qv-lab1d-warning text { fill: var(--qv-warn); font-size: 12px; }
```

- [ ] **Step 4: Register the new modules in the coverage manifest (both lists, sorted)**

Run (from the worktree root):

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && node -e "const fs=require('fs');const p='web/coverage-scope.json';const s=JSON.parse(fs.readFileSync(p,'utf8'));const add=['src/components/lab1d/WarningStrip.tsx','src/components/lab1d/stageLayout.ts'];for(const k of ['coverageGated','pragmaScanned']){s[k]=[...new Set([...s[k],...add])].sort()}fs.writeFileSync(p,JSON.stringify(s,null,2)+'\n');console.log(s.coverageGated.length, s.pragmaScanned.length)"
```

Expected output: `67 69` (the `coverageGated` and `pragmaScanned` lengths).

- [ ] **Step 5: Run the task's specs and watch them pass**

Run:

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && cd web && npm exec --no -- vitest run src/components/lab1d/stageLayout.test.ts
```

Expected: `Test Files  1 passed (1)` and `Tests  18 passed (18)`.

- [ ] **Step 6: Run the gates**

Run (from the worktree root):

```bash
set -o pipefail && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run test 2>&1 | tail -4
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run typecheck
```

Expected: the test run ends with

```text
assert-no-skips: 1601 tests in 69 spec files, all passed, 0 skipped, 0 todo.
assert-coverage-scope: this run RESOLVED the coverage config coverage-scope.json carries (provider v8, no custom provider module), captured from vitest's own resolved config by globalSetup.
assert-coverage-scope: the report lists 67 module(s), exactly matching coverage-scope.json.
assert-coverage-scope: all 67 meet the per-file thresholds (statements 90%, branches 85%, functions 90%, lines 90%), recomputed from the report this run wrote (not observed while instrumenting).
```

and `typecheck` prints nothing after its `> tsc -b --pretty false` banner and exits 0.

- [ ] **Step 7: Commit**

```bash
git add web/coverage-scope.json \
  web/src/components/lab1d/WarningStrip.tsx \
  web/src/components/lab1d/stageLayout.test.ts \
  web/src/components/lab1d/stageLayout.ts \
  web/src/lab.css
git commit -F - <<'MSG'
feat(web): 1D stage layout inside the drawable area and the warning strip

Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo
MSG
```


---

### Task C4: Series charts (`SeriesChart`) and the observable / diagnostics selection

Complexity: judgment

One plot component serves the stage's `observable` and `diagnostics` views and the detail panel's 图表 cards (spec §4.4). On a log axis the range is fixed to [1e-16, max(1, 10 × the largest threshold)]; a value that is 0 or below the floor sits on the floor as a hollow marker and the axis says 「≤ 1e-16」 (contract "C produces"); every curve's maximum is keyed with a shape glyph so series are not told apart by hue alone; each distinct threshold is ruled once; the frame cursor marks the current frame. `evolutionPlots.ts` decides what is drawn from contract series ids only: `p_right` + `flux_right` for the barrier, `p_right` (with its two-level reference) for the double well, `mean_x` otherwise; the run-scope headline metrics of the `observable` view become rules — a time-valued one (unit `hbar/hartree`, the predicted period) vertical, one in the series' unit a dashed horizontal rule at its reference, or at its value when it has none, so T̄ and T(E₀) are two rules with two labels. The split-operator energy curve gets 「O(Δt²) 起伏，不是漂移」 on its own key row; the scheme is read from the contract's trust ids (`time_step` is CN-only). This task also appends the shared line-style classes (numeric solid, reference dashed 6 4, box state dotted 1 3, ⟨H⟩ dash-dot) that later tasks use.

**Files:**
- Create: `web/src/components/charts/SeriesChart.tsx`
- Create: `web/src/components/lab1d/evolutionPlots.ts`
- Modify: `web/src/lab.css`
- Modify: `web/coverage-scope.json`
- Test: `web/src/components/charts/SeriesChart.test.tsx`

**Interfaces:**
- Consumes: From C1: `belowFloor`, `formatLogTick`, `formatTick`, `linearScale`, `LOG_FLOOR`, `logScale`, `logTicks`, `niceTicks`, `Scale`. From C2: `Rect`, `SeriesModel`, `EvolutionModel`, `formatMetricValue`, `isSplitOperator`, `seriesById`, `unitLabel`. From C3: `axisFrame`, `truncateText`. Existing: `formatFinite`.
- Produces: `SeriesMarker {id, label, value, axis: 'x' | 'y'}`; `SeriesPlotProps {rect, times, series, frame, scale, yTitle, xTitle?, markers?, showMax?, seriesNotes?}`; `gappedPath(points: readonly ([number, number] | null)[]): string`; `seriesDomain(series, scale, markers): [number, number]`; `SeriesPlot(props)` → `g.qv-lab1d-series-plot[data-series-plot][data-box=series]` with `[data-series]`, `[data-series-reference]`, `[data-threshold]`, `[data-marker]`, `[data-floor]`, `[data-floor-note]`, `[data-series-max]`, `[data-series-note]`, `[data-frame-cursor]`; `SeriesChart({chart, title, …plot props without rect})` → `figure.qv-chart[data-chart]` (320 × 200). From `evolutionPlots.ts`: `SeriesPlotModel {series, scale, yTitle, markers, seriesNotes}`, `SPLIT_ENERGY_NOTE`, `observablePlot(model: EvolutionModel)`, `diagnosticsPlot(model: EvolutionModel)`.

- [ ] **Step 1: Write the failing test**

File: `web/src/components/charts/SeriesChart.test.tsx`

```tsx
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'

import { barrierModel, freePacketModel, ringPacketModel } from '../../test/lab1dFixtures'
import { diagnosticsPlot, observablePlot, SPLIT_ENERGY_NOTE } from '../lab1d/evolutionPlots'
import type { SeriesModel } from '../lab1d/model'
import { gappedPath, SeriesChart, SeriesPlot, seriesDomain, type SeriesPlotProps } from './SeriesChart'

const RECT = { x: 0, y: 0, width: 320, height: 200 }

const plot = (props: Omit<SeriesPlotProps, 'rect'>): string =>
  renderToStaticMarkup(createElement('svg', null, createElement(SeriesPlot, { rect: RECT, ...props })))

const flat = (id: string, values: number[], fields: Partial<SeriesModel> = {}): SeriesModel => ({
  id,
  label: id,
  unit: null,
  scale: 'log',
  values,
  reference: null,
  referenceKind: '无',
  threshold: null,
  ...fields,
})

describe('gappedPath / seriesDomain', () => {
  it('restarts the polyline after every missing point', () => {
    expect(gappedPath([[0, 1], [1, 2], null, [3, 4]])).toBe('M0.00,1.00L1.00,2.00M3.00,4.00')
    expect(gappedPath([])).toBe('')
  })

  it('fixes the log axis to [1e-16, max(1, 10 × largest threshold)]', () => {
    expect(seriesDomain([flat('a', [1e-3], { threshold: 1e-10 })], 'log', [])).toEqual([1e-16, 1])
    expect(seriesDomain([flat('a', [1e-3], { threshold: 0.5 })], 'log', [])).toEqual([1e-16, 5])
  })

  it('pads the linear axis around every value, reference and horizontal marker', () => {
    const [low, high] = seriesDomain(
      [flat('a', [0, 1], { scale: 'linear', reference: [0, 2] })],
      'linear',
      [{ id: 'm', label: 'm', value: -1, axis: 'y' }, { id: 't', label: 't', value: 99, axis: 'x' }],
    )
    expect(low).toBeCloseTo(-1.18, 12)
    expect(high).toBeCloseTo(2.18, 12)
    expect(seriesDomain([], 'linear', [])).toEqual([0, 1])
    expect(seriesDomain([flat('a', [2, 2], { scale: 'linear' })], 'linear', [])).toEqual([1.5, 2.5])
  })
})

describe('SeriesPlot on a log axis (diagnostics)', () => {
  it('draws 0 and 1e-39 on the floor as hollow markers, notes 「≤ 1e-16」, never NaN', () => {
    const times = [0, 1, 2]
    const markup = plot({
      times,
      frame: 1,
      scale: 'log',
      yTitle: '相对误差',
      series: [flat('energy_drift', [0, 1e-14, 2e-14]), flat('edge_probability', [1e-39, 1e-20, 1e-7])],
    })
    expect(markup.match(/data-floor="energy_drift"/g)).toHaveLength(1)
    expect(markup.match(/data-floor="edge_probability"/g)).toHaveLength(2)
    expect(markup).toContain('data-floor-note=""')
    expect(markup).toContain('≤ 1e-16')
    expect(markup).not.toMatch(/NaN|Infinity/)
    for (const tick of ['>1e-16<', '>1e-12<', '>1e-8<', '>1e-4<', '>1<']) expect(markup).toContain(tick)
  })

  it('rules each distinct threshold once and labels every curve with its maximum', () => {
    const packet = freePacketModel()
    const diagnostics = diagnosticsPlot(packet)
    const markup = plot({ times: packet.times, frame: 95, ...diagnostics, showMax: true })
    expect(markup.match(/data-threshold="1e-10"/g)).toHaveLength(1)
    expect(markup.match(/data-threshold="0.000001"/g)).toHaveLength(1)
    expect(markup).toContain('阈值 1e-10')
    expect(markup).toContain('|N − 1| 最大 4.3e-15')
    expect(markup).toContain('盒壁带概率 最大 5.0e-1')
    expect(markup).toContain('data-frame-cursor="95"')
    expect(markup).not.toContain(SPLIT_ENERGY_NOTE)
  })

  it('says the split-operator energy curve oscillates at O(Δt²) instead of drifting', () => {
    const packet = ringPacketModel()
    const markup = plot({ times: packet.times, frame: 0, ...diagnosticsPlot(packet), showMax: true })
    expect(markup).toContain('相对能量起伏 最大 2.1e-5')
    expect(markup).toMatch(/data-series-note="energy_drift"[^>]*>O\(Δt²\) 起伏，不是漂移<\/text>/)
    expect(markup).not.toContain('data-series="edge_probability"')
  })
})

describe('SeriesPlot on a linear axis (observable)', () => {
  it('draws ⟨x⟩ with its dashed analytic reference and the end-of-run rule', () => {
    const packet = freePacketModel()
    const observable = observablePlot(packet)
    expect(observable.series.map((series) => series.id)).toEqual(['mean_x'])
    expect(observable.yTitle).toBe('⟨x⟩ / bohr')
    expect(observable.markers).toEqual([{ id: 'mean_x_end', axis: 'y', value: 38, label: '解析解 38.0000' }])
    const markup = plot({ times: packet.times, frame: 120, ...observable })
    expect(markup).toContain('data-series="mean_x"')
    expect(markup).toContain('data-series-reference="mean_x"')
    expect(markup).toContain('data-marker="mean_x_end"')
    expect(markup).not.toContain('data-floor')
  })

  it('draws P_R and Φ for the barrier, with T̄ and T(E₀) as two differently labelled rules', () => {
    const observable = observablePlot(barrierModel())
    expect(observable.series.map((series) => series.id)).toEqual(['p_right', 'flux_right'])
    expect(observable.yTitle).toBe('P_R、Φ')
    expect(observable.markers.map((marker) => marker.label)).toEqual(['动量平均透射率 0.0760', 'T(E₀) = 0.0707'])
  })

  it('draws a time-valued headline (a predicted period) as a vertical rule, and skips one it cannot place', () => {
    const packet = freePacketModel()
    const model = {
      ...packet,
      headlineIds: { observable: ['period', 'nothing', 'other_unit'] },
      runMetrics: [
        { ...packet.runMetrics[0], id: 'period', label: '预测周期', unit: 'hbar/hartree', value: 6, reference: null },
        { ...packet.runMetrics[0], id: 'other_unit', unit: 'hartree' },
      ],
    }
    const observable = observablePlot(model)
    expect(observable.markers).toEqual([{ id: 'period', axis: 'x', value: 6, label: '预测周期 = 6.0000' }])
    const markup = plot({ times: packet.times, frame: 0, ...observable })
    expect(markup).toContain('data-marker="period"')
    const outside = plot({ times: packet.times, frame: 0, ...observable, markers: [{ ...observable.markers[0], value: 99 }] })
    expect(outside).not.toContain('data-marker="period"')
  })

  it('uses the double-well P_R when there is no flux series', () => {
    const barrier = barrierModel()
    const model = { ...barrier, series: barrier.series.filter((series) => series.id !== 'flux_right') }
    expect(observablePlot(model).series.map((series) => series.id)).toEqual(['p_right'])
  })
})

describe('SeriesChart', () => {
  it('is a labelled detail-panel card around one plot', () => {
    const packet = freePacketModel()
    const markup = renderToStaticMarkup(
      createElement(SeriesChart, { chart: 'observable', title: '可观测量', times: packet.times, frame: 3, ...observablePlot(packet) }),
    )
    expect(markup).toContain('data-chart="observable"')
    expect(markup).toContain('viewBox="0 0 320 200"')
    expect(markup).toContain('>可观测量</figcaption>')
    expect(markup).toContain('data-frame-cursor="3"')
  })

  it('draws nothing time-bound for an empty run', () => {
    const markup = plot({ times: [], frame: 0, scale: 'linear', yTitle: 'y', series: [] })
    expect(markup).not.toContain('data-frame-cursor')
    expect(markup).not.toMatch(/NaN|Infinity/)
  })
})
```

- [ ] **Step 2: Run it and watch it fail**

Run:

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && cd web && npm exec --no -- vitest run src/components/charts/SeriesChart.test.tsx
```

Expected: FAIL, because the module under test does not exist yet (vitest words it `Cannot find module …` in the node environment and `Failed to resolve import …` under jsdom). The reference run printed:

```text
Error: Cannot find module '../lab1d/evolutionPlots' imported from '<worktree>/web/src/components/charts/SeriesChart.test.tsx'
Test Files  1 failed (1)
Tests  no tests
```

- [ ] **Step 3: Implement**

File: `web/src/components/charts/SeriesChart.tsx`

```tsx
import { useId } from 'react'

import type { Rect, SeriesModel } from '../lab1d/model'
import { axisFrame, truncateText } from '../lab1d/stageLayout'
import { formatFinite } from '../format'
import {
  belowFloor,
  formatLogTick,
  formatTick,
  linearScale,
  LOG_FLOOR,
  logScale,
  logTicks,
  niceTicks,
  type Scale,
} from './axes'

/** A labelled rule across the plot: a y value (horizontal) or a time (vertical). */
export interface SeriesMarker {
  id: string
  label: string
  value: number
  axis: 'x' | 'y'
}

export interface SeriesPlotProps {
  /** The outer box; the plot keeps its ticks and titles inside it. */
  rect: Rect
  times: readonly number[]
  series: readonly SeriesModel[]
  frame: number
  scale: 'linear' | 'log'
  yTitle: string
  xTitle?: string
  markers?: readonly SeriesMarker[]
  /** Label every curve with its maximum (the diagnostics view). */
  showMax?: boolean
  /** Extra words after a series' key row, e.g. the split-operator energy note. */
  seriesNotes?: Readonly<Record<string, string>>
}

const KEY_FONT = 10
const KEY_ROW = 13
const EXP1 = { kind: 'exponential', digits: 1 } as const
/** Four marker shapes, so the series are told apart by shape and not by hue alone. */
const GLYPHS = ['circle', 'square', 'triangle', 'diamond'] as const

function glyphPath(kind: (typeof GLYPHS)[number], x: number, y: number, r: number): string {
  switch (kind) {
    case 'circle':
      return `M${(x - r).toFixed(2)},${y.toFixed(2)}a${r},${r} 0 1,0 ${2 * r},0a${r},${r} 0 1,0 ${-2 * r},0`
    case 'square':
      return `M${(x - r).toFixed(2)},${(y - r).toFixed(2)}h${2 * r}v${2 * r}h${-2 * r}Z`
    case 'triangle':
      return `M${x.toFixed(2)},${(y - r).toFixed(2)}L${(x + r).toFixed(2)},${(y + r).toFixed(2)}L${(x - r).toFixed(2)},${(y + r).toFixed(2)}Z`
    case 'diamond':
      return `M${x.toFixed(2)},${(y - r).toFixed(2)}L${(x + r).toFixed(2)},${y.toFixed(2)}L${x.toFixed(2)},${(y + r).toFixed(2)}L${(x - r).toFixed(2)},${y.toFixed(2)}Z`
  }
}

/**
 * The diagnostics key: one row per curve, "label 最大 value", with the
 * curve's glyph at the row and at the curve's maximum; a series note (the
 * split-operator energy remark) gets its own row under its curve.
 */
function MaxKey({
  plot,
  times,
  series,
  x,
  y,
  notes,
}: {
  plot: Rect
  times: readonly number[]
  series: readonly SeriesModel[]
  x: Scale
  y: Scale
  notes: Readonly<Record<string, string>>
}) {
  let row = 0
  return (
    <g data-series-key="">
      {series.map((entry, index) => {
        const finite = entry.values.filter(Number.isFinite)
        const max = finite.length === 0 ? Number.NaN : Math.max(...finite)
        const at = entry.values.indexOf(max)
        const glyph = GLYPHS[index % GLYPHS.length]
        const note = notes[entry.id]
        row += 1
        const rowY = plot.y + 4 + row * KEY_ROW
        if (note !== undefined) row += 1
        return (
          <g key={entry.id} className={`qv-lab1d-series-${index % GLYPHS.length}`} data-series-max={entry.id}>
            {at < 0 ? null : <path className="qv-lab1d-glyph" d={glyphPath(glyph, x(times[at] ?? 0), y(max), 3.5)} />}
            <path className="qv-lab1d-glyph" d={glyphPath(glyph, plot.x + plot.width - 8, rowY - 3.5, 3.5)} />
            <text className="qv-lab1d-key" x={plot.x + plot.width - 16} y={rowY} textAnchor="end">
              {truncateText(`${entry.label} 最大 ${formatFinite(max, EXP1)}`, Math.max(0, plot.width - 24), KEY_FONT)}
            </text>
            {note === undefined ? null : (
              <text className="qv-lab1d-key" data-series-note={entry.id} x={plot.x + plot.width - 16} y={rowY + KEY_ROW} textAnchor="end">
                {truncateText(note, Math.max(0, plot.width - 24), KEY_FONT)}
              </text>
            )}
          </g>
        )
      })}
    </g>
  )
}

/** A polyline through the finite points, restarting after every gap. */
export function gappedPath(points: readonly ([number, number] | null)[]): string {
  let path = ''
  let open = false
  for (const point of points) {
    if (point === null) {
      open = false
      continue
    }
    path += `${open ? 'L' : 'M'}${point[0].toFixed(2)},${point[1].toFixed(2)}`
    open = true
  }
  return path
}

/** The y domain: the fixed log range of spec §4.4, or the padded span of everything drawn. */
export function seriesDomain(
  series: readonly SeriesModel[],
  scale: 'linear' | 'log',
  markers: readonly SeriesMarker[],
): [number, number] {
  if (scale === 'log') {
    const thresholds = series.map((entry) => entry.threshold ?? 0).filter((value) => value > 0)
    return [LOG_FLOOR, Math.max(1, 10 * Math.max(0, ...thresholds))]
  }
  const values = [
    ...series.flatMap((entry) => [...entry.values, ...(entry.reference ?? [])]),
    ...markers.filter((marker) => marker.axis === 'y').map((marker) => marker.value),
  ].filter(Number.isFinite)
  if (values.length === 0) return [0, 1]
  const low = Math.min(...values)
  const high = Math.max(...values)
  const pad = high > low ? (high - low) * 0.06 : Math.max(Math.abs(high) * 0.1, 0.5)
  return [low - pad, high + pad]
}

/**
 * Time series in a box: a linear or log y axis, dashed references, threshold
 * rules, a frame cursor, labelled markers, and on a log axis every value at
 * or below 1e-16 drawn ON the floor as a hollow marker with a 「≤ 1e-16」 note.
 */
export function SeriesPlot({
  rect,
  times,
  series,
  frame,
  scale,
  yTitle,
  xTitle = 't / (ħ/Eₕ)',
  markers = [],
  showMax = false,
  seriesNotes = {},
}: SeriesPlotProps) {
  const plot = axisFrame(rect, false)
  const t0 = times[0] ?? 0
  const t1 = times[times.length - 1] ?? 1
  const x = linearScale([t0, t1 > t0 ? t1 : t0 + 1], [plot.x, plot.x + plot.width])
  const [low, high] = seriesDomain(series, scale, markers)
  const range: [number, number] = [plot.y + plot.height, plot.y]
  const y: Scale = scale === 'log' ? logScale([low, high], range) : linearScale([low, high], range)
  const yTicks = scale === 'log' ? logTicks(low, high, 5) : niceTicks(low, high, 4)
  const xTicks = niceTicks(t0, t1, 4)
  const shown = Math.min(Math.max(0, Math.round(frame)), Math.max(0, times.length - 1))
  const point = (value: number, index: number): [number, number] | null =>
    Number.isFinite(value) && Number.isFinite(times[index]) ? [x(times[index]), y(value)] : null
  const thresholds = [...new Set(series.map((entry) => entry.threshold).filter((value): value is number => value !== null && value > 0))]
  const floorHits = scale === 'log' && series.some((entry) => entry.values.some((value) => belowFloor(value)))
  const tickText = scale === 'log' ? formatLogTick : formatTick

  return (
    <g className="qv-lab1d-series-plot" data-series-plot={scale} data-box="series">
      <g className="qv-chart-grid">
        {yTicks.map((tick) => (
          <line key={tick} x1={plot.x} x2={plot.x + plot.width} y1={y(tick)} y2={y(tick)} />
        ))}
      </g>
      <g className="qv-chart-axis" data-axis="y">
        {yTicks.map((tick) => (
          <text key={tick} x={plot.x - 5} y={y(tick) + 3} textAnchor="end">
            {tickText(tick)}
          </text>
        ))}
        <text className="qv-chart-axis-title" x={plot.x} y={rect.y + 11}>
          {truncateText(yTitle, Math.max(0, plot.width), KEY_FONT)}
        </text>
      </g>
      <g className="qv-chart-axis" data-axis="x">
        <line x1={plot.x} x2={plot.x + plot.width} y1={plot.y + plot.height} y2={plot.y + plot.height} />
        {xTicks.map((tick) => (
          <text key={tick} x={x(tick)} y={plot.y + plot.height + 14} textAnchor="middle">
            {formatTick(tick)}
          </text>
        ))}
        <text className="qv-chart-axis-title" x={plot.x + plot.width} y={rect.y + rect.height - 3} textAnchor="end">
          {xTitle}
        </text>
      </g>
      {thresholds.map((threshold) =>
        threshold <= high ? (
          <g key={threshold} data-threshold={threshold}>
            <line className="qv-lab1d-threshold" x1={plot.x} x2={plot.x + plot.width} y1={y(threshold)} y2={y(threshold)} />
            <text className="qv-lab1d-note" x={plot.x + 4} y={y(threshold) - 3}>
              {`阈值 ${formatLogTick(threshold)}`}
            </text>
          </g>
        ) : null,
      )}
      {markers.map((marker) =>
        !Number.isFinite(marker.value) ? null : marker.axis === 'y' ? (
          <g key={marker.id} data-marker={marker.id}>
            <line className="qv-lab1d-ref" x1={plot.x} x2={plot.x + plot.width} y1={y(marker.value)} y2={y(marker.value)} />
            <text className="qv-lab1d-note" x={plot.x + plot.width - 4} y={y(marker.value) - 3} textAnchor="end">
              {truncateText(marker.label, plot.width - 8, KEY_FONT)}
            </text>
          </g>
        ) : marker.value >= t0 && marker.value <= t1 ? (
          <g key={marker.id} data-marker={marker.id}>
            <line className="qv-lab1d-ref" x1={x(marker.value)} x2={x(marker.value)} y1={plot.y} y2={plot.y + plot.height} />
            <text className="qv-lab1d-note" x={x(marker.value) + 3} y={plot.y + plot.height - 4}>
              {truncateText(marker.label, Math.max(0, plot.x + plot.width - x(marker.value) - 6), KEY_FONT)}
            </text>
          </g>
        ) : null,
      )}
      {series.map((entry, index) => (
        <g key={entry.id} className={`qv-lab1d-series-${index % GLYPHS.length}`}>
          {entry.reference === null ? null : (
            <path
              className="qv-lab1d-ref"
              data-series-reference={entry.id}
              d={gappedPath(entry.reference.map(point))}
            />
          )}
          <path className="qv-lab1d-num" data-series={entry.id} d={gappedPath(entry.values.map(point))} />
          {scale === 'log'
            ? entry.values.map((value, frameIndex) =>
                belowFloor(value) ? (
                  <circle
                    key={frameIndex}
                    className="qv-lab1d-hollow"
                    data-floor={entry.id}
                    cx={x(times[frameIndex] ?? t0)}
                    cy={y(LOG_FLOOR)}
                    r={2.5}
                  />
                ) : null,
              )
            : null}
        </g>
      ))}
      {floorHits ? (
        <text className="qv-lab1d-note" data-floor-note="" x={plot.x + 4} y={y(LOG_FLOOR) - 4}>
          ≤ 1e-16
        </text>
      ) : null}
      {showMax ? <MaxKey plot={plot} times={times} series={series} x={x} y={y} notes={seriesNotes} /> : null}
      {times.length === 0 ? null : (
        <line
          className="qv-chart-crosshair"
          data-frame-cursor={shown}
          x1={x(times[shown])}
          x2={x(times[shown])}
          y1={plot.y}
          y2={plot.y + plot.height}
        />
      )}
    </g>
  )
}

/** A detail-panel card holding one SeriesPlot, same frame as the stage. */
export function SeriesChart({
  chart,
  title,
  ...plot
}: Omit<SeriesPlotProps, 'rect'> & { chart: string; title: string }) {
  const titleId = useId()
  const width = 320
  const height = 200
  return (
    <figure className="qv-chart" data-chart={chart}>
      <figcaption className="qv-chart-title" id={titleId}>
        {title}
      </figcaption>
      <svg viewBox={`0 0 ${width} ${height}`} role="img" aria-labelledby={titleId}>
        <SeriesPlot rect={{ x: 0, y: 0, width, height }} {...plot} />
      </svg>
    </figure>
  )
}

```

File: `web/src/components/lab1d/evolutionPlots.ts`

```ts
/**
 * Which series the evolution's `observable` and `diagnostics` views draw,
 * decided from contract series ids only (contract "Series ids, evolution").
 * The stage and the detail panel's 图表 cards both read these, so the two
 * pictures of one run cannot disagree.
 */
import type { SeriesMarker } from '../charts/SeriesChart'
import {
  formatMetricValue,
  isSplitOperator,
  seriesById,
  unitLabel,
  type EvolutionModel,
  type SeriesModel,
} from './model'

export interface SeriesPlotModel {
  series: readonly SeriesModel[]
  scale: 'linear' | 'log'
  yTitle: string
  markers: readonly SeriesMarker[]
  seriesNotes: Readonly<Record<string, string>>
}

/** The split-operator energy curve's label (spec §4.4 diagnostics). */
export const SPLIT_ENERGY_NOTE = 'O(Δt²) 起伏，不是漂移'

/**
 * The key observable (spec §4.4): P_R and Φ for the barrier, P_R (with its
 * two-level reference) for the double well, ⟨x⟩ otherwise. The run-scope
 * headline metrics of the `observable` view become rules: a time-valued one
 * (a predicted period) is a vertical rule; one in the series' unit is a
 * dashed horizontal rule at its reference, or at its value when it has none
 * (so T̄ and T(E₀) are two rules with two labels).
 */
export function observablePlot(model: EvolutionModel): SeriesPlotModel {
  const ids = seriesById(model, 'flux_right') !== null
    ? ['p_right', 'flux_right']
    : seriesById(model, 'p_right') !== null
      ? ['p_right']
      : ['mean_x']
  const series = ids.map((id) => seriesById(model, id)).filter((entry): entry is SeriesModel => entry !== null)
  const unit = series[0]?.unit ?? null
  const yTitle =
    unit === null ? series.map((entry) => entry.label).join('、') : `${series[0].label} / ${unitLabel(unit)}`
  const markers: SeriesMarker[] = []
  for (const id of model.headlineIds.observable ?? []) {
    const metric = model.runMetrics.find((entry) => entry.id === id)
    if (metric === undefined) continue
    if (metric.unit === 'hbar/hartree') {
      markers.push({ id, axis: 'x', value: metric.value, label: `${metric.label} = ${formatMetricValue(metric.value)}` })
    } else if (metric.unit === unit) {
      markers.push(
        metric.reference === null
          ? { id, axis: 'y', value: metric.value, label: `${metric.label} = ${formatMetricValue(metric.value)}` }
          : { id, axis: 'y', value: metric.reference, label: `${metric.referenceKind} ${formatMetricValue(metric.reference)}` },
      )
    }
  }
  return { series, scale: 'linear', yTitle, markers, seriesNotes: {} }
}

/** Every log-scale series (the conservation ledger and the edge band), on the fixed [1e-16, …] axis. */
export function diagnosticsPlot(model: EvolutionModel): SeriesPlotModel {
  return {
    series: model.series.filter((entry) => entry.scale === 'log'),
    scale: 'log',
    yTitle: '相对误差与概率',
    markers: [],
    seriesNotes: isSplitOperator(model) ? { energy_drift: SPLIT_ENERGY_NOTE } : {},
  }
}
```

Append to the end of `web/src/lab.css`:

```css

/* ---- 1D lab: line-style semantics (spec §4.4): numeric solid, reference
   dashed 6 4, box state dotted 1 3, <H> dash-dot; and the series charts ---- */
.qv-lab1d-num { fill: none; stroke: var(--qv-accent); stroke-width: 2; stroke-linejoin: round; stroke-linecap: round; }
.qv-lab1d-ref { fill: none; stroke: var(--qv-text-2); stroke-width: 1.5; stroke-dasharray: 6 4; }
.qv-lab1d-box-state { fill: none; stroke: var(--qv-text-2); stroke-width: 1.5; stroke-dasharray: 1 3; stroke-linecap: round; }
.qv-lab1d-energy { fill: none; stroke: var(--qv-ok); stroke-width: 1.5; stroke-dasharray: 8 3 2 3; }
.qv-lab1d-threshold { stroke: var(--qv-warn); stroke-width: 1; stroke-opacity: .7; }
.qv-lab1d-hollow { fill: none; stroke: currentColor; stroke-width: 1.25; }
.qv-lab1d-dot { fill: var(--qv-accent); stroke: none; }
.qv-lab1d-glyph { fill: currentColor; stroke: none; }
.qv-lab1d-note { fill: var(--qv-text-3); font-size: 10px; }
.qv-lab1d-key { fill: var(--qv-text-2); font-size: 10px; }
.qv-lab1d-series-plot { color: var(--qv-text); }
.qv-lab1d-series-0 { color: var(--qv-accent); }
.qv-lab1d-series-1 { color: var(--qv-ok); }
.qv-lab1d-series-2 { color: var(--qv-text); }
.qv-lab1d-series-3 { color: var(--qv-danger); }
[class*="qv-lab1d-series-"] > .qv-lab1d-num,
.qv-lab1d-num[class*="qv-lab1d-series-"] { stroke: currentColor; }
```

- [ ] **Step 4: Register the new modules in the coverage manifest (both lists, sorted)**

Run (from the worktree root):

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && node -e "const fs=require('fs');const p='web/coverage-scope.json';const s=JSON.parse(fs.readFileSync(p,'utf8'));const add=['src/components/charts/SeriesChart.tsx','src/components/lab1d/evolutionPlots.ts'];for(const k of ['coverageGated','pragmaScanned']){s[k]=[...new Set([...s[k],...add])].sort()}fs.writeFileSync(p,JSON.stringify(s,null,2)+'\n');console.log(s.coverageGated.length, s.pragmaScanned.length)"
```

Expected output: `69 71` (the `coverageGated` and `pragmaScanned` lengths).

- [ ] **Step 5: Run the task's specs and watch them pass**

Run:

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && cd web && npm exec --no -- vitest run src/components/charts/SeriesChart.test.tsx
```

Expected: `Test Files  1 passed (1)` and `Tests  12 passed (12)`.

- [ ] **Step 6: Run the gates**

Run (from the worktree root):

```bash
set -o pipefail && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run test 2>&1 | tail -4
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run typecheck
```

Expected: the test run ends with

```text
assert-no-skips: 1613 tests in 70 spec files, all passed, 0 skipped, 0 todo.
assert-coverage-scope: this run RESOLVED the coverage config coverage-scope.json carries (provider v8, no custom provider module), captured from vitest's own resolved config by globalSetup.
assert-coverage-scope: the report lists 69 module(s), exactly matching coverage-scope.json.
assert-coverage-scope: all 69 meet the per-file thresholds (statements 90%, branches 85%, functions 90%, lines 90%), recomputed from the report this run wrote (not observed while instrumenting).
```

and `typecheck` prints nothing after its `> tsc -b --pretty false` banner and exits 0.

- [ ] **Step 7: Commit**

```bash
git add web/coverage-scope.json \
  web/src/components/charts/SeriesChart.test.tsx \
  web/src/components/charts/SeriesChart.tsx \
  web/src/components/lab1d/evolutionPlots.ts \
  web/src/lab.css
git commit -F - <<'MSG'
feat(web): series charts with a floored log axis for the 1D diagnostics

Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo
MSG
```


---

### Task C5: Convergence chart (log–log error against Δx)

Complexity: integration

Spec §4.4 `convergence`: for the selected level, the true error against the continuous reference as filled dots, the Richardson estimates as hollow dots, a dashed slope-2 reference through the coarsest non-zero true error, and the observed order p (「未计算」 when the server withheld it); with the `point` overlay the one-sided point-sampling ladder is added as triangles (finite well, spec §4.1). A zero error sits on the 1e-16 floor as a hollow marker with the 「≤ 1e-16」 note. `ConvergencePlot` draws into a box (the stage uses it); `ConvergenceChart` is the 320 × 200 card.

**Files:**
- Create: `web/src/components/lab1d/ConvergenceChart.tsx`
- Modify: `web/coverage-scope.json`
- Test: `web/src/components/lab1d/ConvergenceChart.test.tsx`

**Interfaces:**
- Consumes: From C1: `belowFloor`, `formatLogTick`, `LOG_FLOOR`, `logScale`, `logTicks`. From C2: `ConvergenceModel`, `Rect`. From C3: `axisFrame`, `truncateText`. From C4: `gappedPath`. Existing: `formatFinite`.
- Produces: `ConvergencePlotProps {rect, model: ConvergenceModel, level, showPoint}`; `convergenceDomain(values): [number, number]`; `ConvergencePlot(props)` → `g.qv-lab1d-convergence[data-box=convergence][data-level-shown]` with `[data-point=true|estimate|point]`, `[data-slope-reference]`, `[data-floor]`, `[data-floor-note]`; `ConvergenceChart({model, level, showPoint})` → `figure.qv-chart[data-chart=convergence]`.

- [ ] **Step 1: Write the failing test**

File: `web/src/components/lab1d/ConvergenceChart.test.tsx`

```tsx
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'

import { infiniteWellModel, oscillatorModel } from '../../test/lab1dFixtures'
import { ConvergenceChart, convergenceDomain, ConvergencePlot } from './ConvergenceChart'
import type { ConvergenceModel } from './model'

const RECT = { x: 0, y: 0, width: 320, height: 200 }

const inSvg = (element: ReturnType<typeof createElement>): string =>
  renderToStaticMarkup(createElement('svg', null, element))

describe('ConvergencePlot', () => {
  it('draws true errors filled, Richardson estimates hollow, the slope-2 reference and p', () => {
    const model = infiniteWellModel().convergence!
    const markup = inSvg(createElement(ConvergencePlot, { rect: RECT, model, level: 0, showPoint: false }))
    expect(markup.match(/data-point="true"/g)).toHaveLength(3)
    expect(markup.match(/data-point="estimate"/g)).toHaveLength(2)
    expect(markup).toContain('data-slope-reference=""')
    expect(markup).toContain('>n = 1 · p = 1.99</text>')
    expect(markup).toContain('>实心：真实误差 · 空心：Richardson 估计</text>')
    expect(markup).toContain('虚线：斜率 2')
    for (const tick of ['>0.25<', '>0.125<', '>0.0625<']) expect(markup).toContain(tick)
    expect(markup).not.toContain('data-point="point"')
    expect(markup).not.toMatch(/NaN|Infinity/)
  })

  it('falls back to the lowest level and says when p was not computed', () => {
    const model = oscillatorModel().convergence!
    expect(inSvg(createElement(ConvergencePlot, { rect: RECT, model, level: 3, showPoint: false }))).toContain(
      '>n = 3 · p = 未计算</text>',
    )
    expect(inSvg(createElement(ConvergencePlot, { rect: RECT, model, level: 99, showPoint: false }))).toContain(
      'data-level-shown="0"',
    )
  })

  it('adds the point-sampling ladder only with the point overlay', () => {
    const base = infiniteWellModel().convergence!
    const model: ConvergenceModel = {
      ...base,
      pointSampling: [{ level: 0, errors: [3.3e-3, 1.7e-3, null], order: 1.0 }],
    }
    const markup = inSvg(createElement(ConvergencePlot, { rect: RECT, model, level: 0, showPoint: true }))
    expect(markup.match(/data-point="point"/g)).toHaveLength(2)
    expect(markup).toContain('三角：单侧逐点取样 p = 1.00')
    expect(inSvg(createElement(ConvergencePlot, { rect: RECT, model, level: 0, showPoint: false }))).not.toContain(
      'data-point="point"',
    )
    // The overlay on an experiment without the ladder draws nothing extra.
    expect(inSvg(createElement(ConvergencePlot, { rect: RECT, model: base, level: 0, showPoint: true }))).not.toContain(
      'data-point="point"',
    )
  })

  it('skips missing errors and draws no slope line without a non-zero true error', () => {
    const base = infiniteWellModel().convergence!
    const model: ConvergenceModel = {
      ...base,
      levels: [{ ...base.levels[0], trueErrors: [null, null, null], estimates: [1e-3, null, null] }],
    }
    const markup = inSvg(createElement(ConvergencePlot, { rect: RECT, model, level: 0, showPoint: false }))
    expect(markup).not.toContain('data-point="true"')
    expect(markup).not.toContain('data-slope-reference')
    expect(markup.match(/data-point="estimate"/g)).toHaveLength(1)
  })

  it('puts an exact-zero error on the 1e-16 floor as a hollow marker with the note', () => {
    const base = infiniteWellModel().convergence!
    const model: ConvergenceModel = {
      ...base,
      levels: [{ ...base.levels[0], trueErrors: [1e-3, 2.5e-4, 0], estimates: [null, null, null] }],
    }
    const markup = inSvg(createElement(ConvergencePlot, { rect: RECT, model, level: 0, showPoint: false }))
    expect(markup.match(/data-floor="true"/g)).toHaveLength(1)
    expect(markup).toContain('data-floor-note=""')
    expect(markup).not.toMatch(/NaN|Infinity/)
  })

  it('says so when there is no ladder at all', () => {
    const markup = inSvg(
      createElement(ConvergencePlot, { rect: RECT, model: { dx: [], levels: [], pointSampling: null }, level: 0, showPoint: false }),
    )
    expect(markup).toContain('没有收敛阶梯')
  })

  it('pads the |error| domain by ×3 and keeps it at or above the floor', () => {
    expect(convergenceDomain([1e-3, -1e-5, null])).toEqual([1e-5 / 3, 3e-3])
    expect(convergenceDomain([0])).toEqual([1e-16, 1e-15])
    expect(convergenceDomain([null, Number.NaN])).toEqual([1e-16, 1])
  })

  it('is a detail-panel card titled with the level', () => {
    const markup = renderToStaticMarkup(
      createElement(ConvergenceChart, { model: infiniteWellModel().convergence!, level: 2, showPoint: false }),
    )
    expect(markup).toContain('data-chart="convergence"')
    expect(markup).toContain('网格收敛 · n = 3')
    const fallback = renderToStaticMarkup(
      createElement(ConvergenceChart, { model: infiniteWellModel().convergence!, level: 99, showPoint: false }),
    )
    expect(fallback).toContain('网格收敛 · n = 1')
    const empty = renderToStaticMarkup(
      createElement(ConvergenceChart, { model: { dx: [], levels: [], pointSampling: null }, level: 0, showPoint: false }),
    )
    expect(empty).toContain('>网格收敛 · </figcaption>')
  })
})
```

- [ ] **Step 2: Run it and watch it fail**

Run:

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && cd web && npm exec --no -- vitest run src/components/lab1d/ConvergenceChart.test.tsx
```

Expected: FAIL, because the module under test does not exist yet (vitest words it `Cannot find module …` in the node environment and `Failed to resolve import …` under jsdom). The reference run printed:

```text
Error: Cannot find module './ConvergenceChart' imported from '<worktree>/web/src/components/lab1d/ConvergenceChart.test.tsx'
Test Files  1 failed (1)
Tests  no tests
```

- [ ] **Step 3: Implement**

File: `web/src/components/lab1d/ConvergenceChart.tsx`

```tsx
import { useId } from 'react'

import { belowFloor, formatLogTick, LOG_FLOOR, logScale, logTicks } from '../charts/axes'
import { gappedPath } from '../charts/SeriesChart'
import { formatFinite } from '../format'
import type { ConvergenceModel, Rect } from './model'
import { axisFrame, truncateText } from './stageLayout'

export interface ConvergencePlotProps {
  rect: Rect
  model: ConvergenceModel
  level: number
  /** The `point` overlay: add the one-sided point-sampling ladder (finite well). */
  showPoint: boolean
}

const FIXED2 = { kind: 'fixed', digits: 2 } as const
const KEY_FONT = 10

/** An error whose magnitude sits below the 1e-16 floor (an exact 0 included). */
const atFloor = (error: number | null): boolean => error !== null && belowFloor(Math.abs(error))

const orderText = (order: number | null): string => (order === null ? '未计算' : formatFinite(order, FIXED2))

/** The |error| domain of one level: every finite magnitude, floored at 1e-16, padded by ×3. */
export function convergenceDomain(values: readonly (number | null)[]): [number, number] {
  const magnitudes = values
    .filter((value): value is number => value !== null && Number.isFinite(value))
    .map((value) => Math.max(Math.abs(value), LOG_FLOOR))
  if (magnitudes.length === 0) return [LOG_FLOOR, 1]
  const low = Math.max(LOG_FLOOR, Math.min(...magnitudes) / 3)
  return [low, Math.max(Math.max(...magnitudes) * 3, low * 10)]
}

/**
 * |error| against Δx on log–log axes for the selected level (spec §4.4
 * convergence): the true error against the continuous reference as filled
 * dots, the Richardson estimates as hollow dots, a dashed slope-2 reference
 * through the coarsest true error, the observed order p, and with the
 * `point` overlay the point-sampling ladder as triangles.
 */
export function ConvergencePlot({ rect, model, level, showPoint }: ConvergencePlotProps) {
  const plot = axisFrame(rect, false)
  const entry = model.levels.find((candidate) => candidate.level === level) ?? model.levels[0]
  const point = showPoint ? (model.pointSampling?.find((candidate) => candidate.level === entry?.level) ?? null) : null
  if (entry === undefined || model.dx.length === 0) {
    return (
      <text className="qv-lab1d-note" data-box="convergence" x={rect.x + 4} y={rect.y + 14}>
        没有收敛阶梯
      </text>
    )
  }
  const dxLow = Math.min(...model.dx) / 1.5
  const dxHigh = Math.max(...model.dx) * 1.5
  const x = logScale([dxLow, dxHigh], [plot.x, plot.x + plot.width])
  const [low, high] = convergenceDomain([...entry.trueErrors, ...entry.estimates, ...(point?.errors ?? [])])
  const y = logScale([low, high], [plot.y + plot.height, plot.y])
  const at = (errors: readonly (number | null)[]): ([number, number] | null)[] =>
    errors.map((error, index) =>
      error === null || !Number.isFinite(error) ? null : [x(model.dx[index]), y(Math.abs(error))],
    )
  const trueAt = at(entry.trueErrors)
  // The slope-2 reference runs through the coarsest non-zero true error.
  const slopeIndex = entry.trueErrors.findIndex((error) => error !== null && Number.isFinite(error) && error !== 0)
  const slopeFrom =
    slopeIndex < 0 ? null : { dx: model.dx[slopeIndex], error: Math.abs(entry.trueErrors[slopeIndex] as number) }
  const floorHit = [...entry.trueErrors, ...entry.estimates].some(atFloor)
  const keyWidth = Math.max(0, plot.width - 8)

  return (
    <g className="qv-lab1d-convergence" data-box="convergence" data-level-shown={entry.level}>
      <g className="qv-chart-grid">
        {logTicks(low, high, 5).map((tick) => (
          <line key={tick} x1={plot.x} x2={plot.x + plot.width} y1={y(tick)} y2={y(tick)} />
        ))}
      </g>
      <g className="qv-chart-axis" data-axis="y">
        {logTicks(low, high, 5).map((tick) => (
          <text key={tick} x={plot.x - 5} y={y(tick) + 3} textAnchor="end">
            {formatLogTick(tick)}
          </text>
        ))}
        <text className="qv-chart-axis-title" x={plot.x} y={rect.y + 11}>
          |误差| / Ha
        </text>
      </g>
      <g className="qv-chart-axis" data-axis="x">
        <line x1={plot.x} x2={plot.x + plot.width} y1={plot.y + plot.height} y2={plot.y + plot.height} />
        {model.dx.map((step) => (
          <text key={step} x={x(step)} y={plot.y + plot.height + 14} textAnchor="middle">
            {String(step)}
          </text>
        ))}
        <text className="qv-chart-axis-title" x={plot.x + plot.width} y={rect.y + rect.height - 3} textAnchor="end">
          Δx / bohr
        </text>
      </g>
      {slopeFrom === null ? null : (
        <path
          className="qv-lab1d-ref"
          data-slope-reference=""
          d={gappedPath([
            [x(dxHigh), y(slopeFrom.error * (dxHigh / slopeFrom.dx) ** 2)],
            [x(dxLow), y(slopeFrom.error * (dxLow / slopeFrom.dx) ** 2)],
          ])}
        />
      )}
      <path className="qv-lab1d-num" data-convergence-line="true" d={gappedPath(trueAt)} />
      {trueAt.map((position, index) =>
        position === null ? null : (
          <circle
            key={index}
            className={atFloor(entry.trueErrors[index]) ? 'qv-lab1d-hollow' : 'qv-lab1d-dot'}
            data-point="true"
            data-floor={atFloor(entry.trueErrors[index]) ? 'true' : undefined}
            cx={position[0]}
            cy={position[1]}
            r={4}
          />
        ),
      )}
      {at(entry.estimates).map((position, index) =>
        position === null ? null : (
          <circle
            key={index}
            className="qv-lab1d-hollow"
            data-point="estimate"
            data-floor={atFloor(entry.estimates[index]) ? 'true' : undefined}
            cx={position[0]}
            cy={position[1]}
            r={4}
          />
        ),
      )}
      {point === null ? null : (
        <g data-point-sampling="">
          <path className="qv-lab1d-num qv-lab1d-series-3" d={gappedPath(at(point.errors))} />
          {at(point.errors).map((position, index) =>
            position === null ? null : (
              <path
                key={index}
                className="qv-lab1d-glyph qv-lab1d-series-3"
                data-point="point"
                d={`M${position[0].toFixed(2)},${(position[1] - 4).toFixed(2)}l4,8h-8Z`}
              />
            ),
          )}
        </g>
      )}
      {floorHit ? (
        <text className="qv-lab1d-note" data-floor-note="" x={plot.x + 4} y={y(LOG_FLOOR) - 4}>
          ≤ 1e-16
        </text>
      ) : null}
      <g className="qv-lab1d-key-block">
        {[
          `${entry.label} · p = ${orderText(entry.order)}`,
          '实心：真实误差 · 空心：Richardson 估计',
          '虚线：斜率 2',
          ...(point === null ? [] : [`三角：单侧逐点取样 p = ${orderText(point.order)}`]),
        ].map((line, row) => (
          <text key={line} className="qv-lab1d-key" x={plot.x + 4} y={plot.y + 12 + row * 13}>
            {truncateText(line, keyWidth, KEY_FONT)}
          </text>
        ))}
      </g>
    </g>
  )
}

/** The detail-panel card: the same plot for the selected level. */
export function ConvergenceChart({ model, level, showPoint }: Omit<ConvergencePlotProps, 'rect'>) {
  const titleId = useId()
  const label = (model.levels.find((entry) => entry.level === level) ?? model.levels[0])?.label ?? ''
  return (
    <figure className="qv-chart" data-chart="convergence">
      <figcaption className="qv-chart-title" id={titleId}>
        {`网格收敛 · ${label}`}
      </figcaption>
      <svg viewBox="0 0 320 200" role="img" aria-labelledby={titleId}>
        <ConvergencePlot rect={{ x: 0, y: 0, width: 320, height: 200 }} model={model} level={level} showPoint={showPoint} />
      </svg>
    </figure>
  )
}
```

- [ ] **Step 4: Register the new modules in the coverage manifest (both lists, sorted)**

Run (from the worktree root):

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && node -e "const fs=require('fs');const p='web/coverage-scope.json';const s=JSON.parse(fs.readFileSync(p,'utf8'));const add=['src/components/lab1d/ConvergenceChart.tsx'];for(const k of ['coverageGated','pragmaScanned']){s[k]=[...new Set([...s[k],...add])].sort()}fs.writeFileSync(p,JSON.stringify(s,null,2)+'\n');console.log(s.coverageGated.length, s.pragmaScanned.length)"
```

Expected output: `70 72` (the `coverageGated` and `pragmaScanned` lengths).

- [ ] **Step 5: Run the task's specs and watch them pass**

Run:

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && cd web && npm exec --no -- vitest run src/components/lab1d/ConvergenceChart.test.tsx
```

Expected: `Test Files  1 passed (1)` and `Tests  8 passed (8)`.

- [ ] **Step 6: Run the gates**

Run (from the worktree root):

```bash
set -o pipefail && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run test 2>&1 | tail -4
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run typecheck
```

Expected: the test run ends with

```text
assert-no-skips: 1621 tests in 71 spec files, all passed, 0 skipped, 0 todo.
assert-coverage-scope: this run RESOLVED the coverage config coverage-scope.json carries (provider v8, no custom provider module), captured from vitest's own resolved config by globalSetup.
assert-coverage-scope: the report lists 70 module(s), exactly matching coverage-scope.json.
assert-coverage-scope: all 70 meet the per-file thresholds (statements 90%, branches 85%, functions 90%, lines 90%), recomputed from the report this run wrote (not observed while instrumenting).
```

and `typecheck` prints nothing after its `> tsc -b --pretty false` banner and exits 0.

- [ ] **Step 7: Commit**

```bash
git add web/coverage-scope.json \
  web/src/components/lab1d/ConvergenceChart.test.tsx \
  web/src/components/lab1d/ConvergenceChart.tsx
git commit -F - <<'MSG'
feat(web): 1D convergence chart with Richardson estimates and slope-2 reference

Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo
MSG
```


---

### Task C6: Error-ledger chart (symmetric-log bars)

Complexity: integration

Spec §4.4 `budget` and D22: per level three bars — grid estimate, box estimate, actual error (only when there is a reference) — on one symmetric log axis, the selected level banded, and under it 「两项估计之和 ≈ 实际误差，差为外推残差」. A box estimate below solver precision is drawn as zero and a key row says so (spec §4.1 低于求解精度). Level labels shrink to their index when the bands are narrow (12 oscillator levels in a 320 px card).

**Files:**
- Create: `web/src/components/lab1d/BudgetChart.tsx`
- Modify: `web/src/lab.css`
- Modify: `web/coverage-scope.json`
- Test: `web/src/components/lab1d/BudgetChart.test.tsx`

**Interfaces:**
- Consumes: From C1: `formatLogTick`, `symlogScale`, `symlogTicks`. From C2: `BudgetModel`, `Rect`. From C3: `axisFrame`, `textWidth`, `truncateText`.
- Produces: `BudgetPlotProps {rect, model: BudgetModel, level}`; `BUDGET_NOTE`; `budgetExtent(model): number`; `BudgetPlot(props)` → `g.qv-lab1d-budget[data-box=budget]` with `[data-budget-level][data-selected]`, `rect.qv-lab1d-bar[data-bar=grid|box|actual][data-value]`, `[data-budget-note]`, `[data-below-precision-note]`; `BudgetChart({model, level})` → `figure.qv-chart[data-chart=budget]`.

- [ ] **Step 1: Write the failing test**

File: `web/src/components/lab1d/BudgetChart.test.tsx`

```tsx
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'

import { oscillatorModel } from '../../test/lab1dFixtures'
import { BUDGET_NOTE, BudgetChart, budgetExtent, BudgetPlot } from './BudgetChart'
import type { BudgetModel } from './model'

const RECT = { x: 0, y: 0, width: 320, height: 200 }

const inSvg = (element: ReturnType<typeof createElement>): string =>
  renderToStaticMarkup(createElement('svg', null, element))

describe('BudgetPlot', () => {
  it('draws grid, box and actual bars for every level on one symmetric log axis', () => {
    const model = oscillatorModel().budget!
    const markup = inSvg(createElement(BudgetPlot, { rect: RECT, model, level: 3 }))
    expect(markup.match(/data-bar="grid" data-value/g)).toHaveLength(4)
    expect(markup.match(/data-bar="box" data-value/g)).toHaveLength(4)
    expect(markup.match(/data-bar="actual" data-value/g)).toHaveLength(4)
    expect(markup).toContain('data-bar="grid" data-value="-0.1663"')
    expect(markup).toContain('data-bar="box" data-value="0.1638"')
    expect(markup).toContain('data-bar="actual" data-value="-0.0012302"')
    expect(markup).toContain('data-budget-level="3" data-selected="true"')
    expect(markup).toContain(BUDGET_NOTE)
    for (const tick of ['>−0.1<', '>0<', '>0.1<']) expect(markup).toContain(tick)
    expect(markup).not.toMatch(/NaN|Infinity/)
  })

  it('draws a box estimate below solver precision as zero and says so; no reference, no actual bar', () => {
    const model: BudgetModel = {
      levels: [{ level: 0, label: 'n = 0', grid: -0.005, box: 3e-15, boxBelowPrecision: true, actual: null }],
    }
    const markup = inSvg(createElement(BudgetPlot, { rect: RECT, model, level: 0 }))
    expect(markup).toContain('data-bar="box" data-value="0"')
    expect(markup).not.toContain('data-bar="actual" data-value')
    expect(markup).toContain('盒子估计低于求解精度者按 0 画')
  })

  it('shortens level labels to their index when the bars are narrow', () => {
    const base = oscillatorModel().budget!.levels[0]
    const model: BudgetModel = { levels: Array.from({ length: 12 }, (_, level) => ({ ...base, level, label: `n = ${level}` })) }
    const markup = inSvg(createElement(BudgetPlot, { rect: RECT, model, level: 0 }))
    expect(markup).toContain('>11</text>')
    expect(markup).not.toContain('>n = 11</text>')
  })

  it('keeps an axis for an all-zero or empty budget', () => {
    expect(budgetExtent({ levels: [] })).toBe(1e-12)
    expect(budgetExtent(oscillatorModel().budget!)).toBe(0.1663)
    expect(inSvg(createElement(BudgetPlot, { rect: RECT, model: { levels: [] }, level: 0 }))).not.toMatch(/NaN|Infinity/)
  })

  it('is a detail-panel card with the ledger sentence', () => {
    const markup = renderToStaticMarkup(createElement(BudgetChart, { model: oscillatorModel().budget!, level: 0 }))
    expect(markup).toContain('data-chart="budget"')
    expect(markup).toContain(`<p class="qv-chart-note">${BUDGET_NOTE}</p>`)
  })
})
```

- [ ] **Step 2: Run it and watch it fail**

Run:

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && cd web && npm exec --no -- vitest run src/components/lab1d/BudgetChart.test.tsx
```

Expected: FAIL, because the module under test does not exist yet (vitest words it `Cannot find module …` in the node environment and `Failed to resolve import …` under jsdom). The reference run printed:

```text
Error: Cannot find module './BudgetChart' imported from '<worktree>/web/src/components/lab1d/BudgetChart.test.tsx'
Test Files  1 failed (1)
Tests  no tests
```

- [ ] **Step 3: Implement**

File: `web/src/components/lab1d/BudgetChart.tsx`

```tsx
import { useId } from 'react'

import { formatLogTick, symlogScale, symlogTicks } from '../charts/axes'
import type { BudgetModel, Rect } from './model'
import { axisFrame, textWidth, truncateText } from './stageLayout'

export interface BudgetPlotProps {
  rect: Rect
  model: BudgetModel
  level: number
}

/** The sentence under every budget (spec §4.4). */
export const BUDGET_NOTE = '两项估计之和 ≈ 实际误差，差为外推残差'

const KEY_FONT = 10
const BARS = ['grid', 'box', 'actual'] as const
type BarKind = (typeof BARS)[number]
const BAR_LABELS: Readonly<Record<BarKind, string>> = { grid: '网格估计', box: '盒子估计', actual: '实际误差' }

/** A symmetric-log tick: 0, or a signed power of ten. */
const tickText = (value: number): string => (value === 0 ? '0' : `${value < 0 ? '−' : ''}${formatLogTick(Math.abs(value))}`)

/** The largest magnitude drawn, never 0 (an all-zero budget still gets an axis). */
export function budgetExtent(model: BudgetModel): number {
  const values = model.levels
    .flatMap((level) => [level.grid, level.box, level.actual])
    .filter((value): value is number => value !== null && Number.isFinite(value))
    .map(Math.abs)
  return Math.max(1e-12, ...values)
}

/**
 * The additive error ledger per level (spec D22): grid estimate, box
 * estimate and actual error as three bars on a symmetric log axis, so a
 * −0.166 grid estimate, a +0.164 box estimate and a −0.0012 actual error all
 * read off one picture. A box estimate below solver precision is drawn as
 * zero and says so.
 */
export function BudgetPlot({ rect, model, level }: BudgetPlotProps) {
  const plot = axisFrame(rect, false)
  const extent = budgetExtent(model) * 1.1
  const linthresh = Math.max(1e-15, extent * 1e-4)
  const y = symlogScale([-extent, extent], [plot.y + plot.height, plot.y], linthresh)
  const count = Math.max(1, model.levels.length)
  const band = plot.width / count
  const barWidth = Math.max(1, band * 0.22)
  const zero = y(0)
  const belowPrecision = model.levels.some((entry) => entry.boxBelowPrecision)
  return (
    <g className="qv-lab1d-budget" data-box="budget">
      <g className="qv-chart-grid">
        {symlogTicks(extent, linthresh, 2).map((tick) => (
          <line key={tick} x1={plot.x} x2={plot.x + plot.width} y1={y(tick)} y2={y(tick)} />
        ))}
      </g>
      <g className="qv-chart-axis" data-axis="y">
        {symlogTicks(extent, linthresh, 2).map((tick) => (
          <text key={tick} x={plot.x - 5} y={y(tick) + 3} textAnchor="end">
            {tickText(tick)}
          </text>
        ))}
        <text className="qv-chart-axis-title" x={plot.x} y={rect.y + 11}>
          误差 / Ha（对称对数）
        </text>
        <line x1={plot.x} x2={plot.x + plot.width} y1={zero} y2={zero} />
      </g>
      {model.levels.map((entry, index) => {
        const left = plot.x + index * band
        const label = textWidth(entry.label, KEY_FONT) + 4 <= band ? entry.label : String(entry.level)
        return (
          <g key={entry.level} data-budget-level={entry.level} data-selected={entry.level === level ? 'true' : 'false'}>
            {entry.level === level ? (
              <rect className="qv-lab1d-budget-selected" x={left} y={plot.y} width={band} height={plot.height} />
            ) : null}
            {BARS.map((kind, slot) => {
              const raw = entry[kind]
              const value = kind === 'box' && entry.boxBelowPrecision ? 0 : raw
              if (value === null || !Number.isFinite(value)) return null
              const top = Math.min(y(value), zero)
              return (
                <rect
                  key={kind}
                  className="qv-lab1d-bar"
                  data-bar={kind}
                  data-value={String(value)}
                  x={left + band * 0.14 + slot * (barWidth + band * 0.03)}
                  y={top}
                  width={barWidth}
                  height={Math.max(value === 0 ? 1 : 0.5, Math.abs(y(value) - zero))}
                />
              )
            })}
            <text className="qv-chart-label" x={left + band / 2} y={plot.y + plot.height + 14} textAnchor="middle">
              {label}
            </text>
          </g>
        )
      })}
      <g className="qv-lab1d-key-block">
        {BARS.map((kind, slot) => (
          <g key={kind} data-bar-key={kind}>
            <rect className="qv-lab1d-bar" data-bar={kind} x={plot.x + 4 + slot * 70} y={plot.y + 4} width={8} height={8} />
            <text className="qv-lab1d-key" x={plot.x + 16 + slot * 70} y={plot.y + 12}>
              {BAR_LABELS[kind]}
            </text>
          </g>
        ))}
      </g>
      <text className="qv-chart-axis-title" data-budget-note="" x={plot.x + plot.width} y={rect.y + rect.height - 3} textAnchor="end">
        {truncateText(BUDGET_NOTE, Math.max(0, rect.width - 4), KEY_FONT)}
      </text>
      {belowPrecision ? (
        <text className="qv-lab1d-key" data-below-precision-note="" x={plot.x + 4} y={plot.y + 25}>
          {truncateText('盒子估计低于求解精度者按 0 画', Math.max(0, plot.width - 8), KEY_FONT)}
        </text>
      ) : null}
    </g>
  )
}

/** The detail-panel card for the ledger. */
export function BudgetChart({ model, level }: Omit<BudgetPlotProps, 'rect'>) {
  const titleId = useId()
  return (
    <figure className="qv-chart" data-chart="budget">
      <figcaption className="qv-chart-title" id={titleId}>
        误差账本
      </figcaption>
      <svg viewBox="0 0 320 200" role="img" aria-labelledby={titleId}>
        <BudgetPlot rect={{ x: 0, y: 0, width: 320, height: 200 }} model={model} level={level} />
      </svg>
      <p className="qv-chart-note">{BUDGET_NOTE}</p>
    </figure>
  )
}
```

Append to the end of `web/src/lab.css`:

```css

/* ---- 1D lab: error-ledger bars ---- */
.qv-lab1d-bar[data-bar="grid"] { fill: var(--qv-accent); }
.qv-lab1d-bar[data-bar="box"] { fill: var(--qv-text-2); }
.qv-lab1d-bar[data-bar="actual"] { fill: none; stroke: var(--qv-text); stroke-width: 1.5; }
.qv-lab1d-budget-selected { fill: rgba(138,180,248,.08); }
```

- [ ] **Step 4: Register the new modules in the coverage manifest (both lists, sorted)**

Run (from the worktree root):

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && node -e "const fs=require('fs');const p='web/coverage-scope.json';const s=JSON.parse(fs.readFileSync(p,'utf8'));const add=['src/components/lab1d/BudgetChart.tsx'];for(const k of ['coverageGated','pragmaScanned']){s[k]=[...new Set([...s[k],...add])].sort()}fs.writeFileSync(p,JSON.stringify(s,null,2)+'\n');console.log(s.coverageGated.length, s.pragmaScanned.length)"
```

Expected output: `71 73` (the `coverageGated` and `pragmaScanned` lengths).

- [ ] **Step 5: Run the task's specs and watch them pass**

Run:

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && cd web && npm exec --no -- vitest run src/components/lab1d/BudgetChart.test.tsx
```

Expected: `Test Files  1 passed (1)` and `Tests  5 passed (5)`.

- [ ] **Step 6: Run the gates**

Run (from the worktree root):

```bash
set -o pipefail && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run test 2>&1 | tail -4
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run typecheck
```

Expected: the test run ends with

```text
assert-no-skips: 1626 tests in 72 spec files, all passed, 0 skipped, 0 todo.
assert-coverage-scope: this run RESOLVED the coverage config coverage-scope.json carries (provider v8, no custom provider module), captured from vitest's own resolved config by globalSetup.
assert-coverage-scope: the report lists 71 module(s), exactly matching coverage-scope.json.
assert-coverage-scope: all 71 meet the per-file thresholds (statements 90%, branches 85%, functions 90%, lines 90%), recomputed from the report this run wrote (not observed while instrumenting).
```

and `typecheck` prints nothing after its `> tsc -b --pretty false` banner and exits 0.

- [ ] **Step 7: Commit**

```bash
git add web/coverage-scope.json \
  web/src/components/lab1d/BudgetChart.test.tsx \
  web/src/components/lab1d/BudgetChart.tsx \
  web/src/lab.css
git commit -F - <<'MSG'
feat(web): 1D error-ledger chart on a symmetric log axis

Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo
MSG
```


---

### Task C7: Stage frame and the stationary `levels` / `state` views

Complexity: judgment

`StageFrame.tsx` is the furniture every spatial view shares (spec §4.4 舞台): the x axis over the whole computational box (both boundary nodes for Dirichlet, one full period for a ring), the left axis and an optional right axis, the three wall kinds named in words (「无限高墙」 hatched band, 「计算盒壁」 thin bar, 「两端相接」 double line) and V(x) drawn with exact vertical steps from the knots (smooth potentials through the display points), clamped into the axis. `StationaryViews.tsx` draws `levels` — each level solid between its classical turning points and faint outside, every ψ on its own line at one common arbitrary scale noted 「纵向比例任意」, the sign convention noted, 「盒」 next to a box-flagged level, a box state dotted with 「盒态」, only the selected ψ and hit band when lines are closer than 24 px (a degenerate ±m ring pair counts once), transparent ≥ 24 px `[data-level]` hit bands for pointer selection (`data-export-omit`, never focusable) — and `state`, the selected ψ in bohr⁻¹ᐟ² (a complex ring state as |ψ|² solid on the right axis with Re/Im dashed, spec §4.4). Overlays: `ref` (dashed reference level: the reference of the metric whose value is the level energy), `turning`, `forbidden` (shaded, labelled with the level's `forbidden_probability` and `decay_length` metrics when the payload has them — see Contract questions), `grid` (node ticks, or a note when they would be < 4 px apart).

**Files:**
- Create: `web/src/components/lab1d/StageFrame.tsx`
- Create: `web/src/components/lab1d/StationaryViews.tsx`
- Modify: `web/src/lab.css`
- Modify: `web/coverage-scope.json`
- Test: `web/src/components/lab1d/StationaryViews.test.tsx`

**Interfaces:**
- Consumes: From C1/existing axes: `formatTick`, `linearScale`, `linePath`, `niceTicks`, `Scale`. From C2: `formatMetricValue`, `headlineText`, `referenceEnergy`, `selectedLevel`, `LevelModel`, `Lab1dModel`, `PotentialModel`, `Rect`, `StationaryModel`, `WallKind`. From C3: `axisFrame`, `GRID_MIN_SPACING_PX`, `truncateText`. Existing: `formatFinite`, `test/mount`.
- Produces: From `StageFrame.tsx`: `boxExtent(model): [number, number]`; `paddedDomain(values, lowPad, highPad): [number, number]`; `potentialPath(potential, extent, x, y, clamp): string`; `AxisSpec {domain, title}`; `StageAxes({rect, frame, x, xDomain, left, right?})`; `Walls({frame, walls, hatchId})` → `g[data-wall=left|right][data-wall-kind]`; `StageDefs({hatchId, clipId, frame})`; `svgId(raw, suffix): string`. From `StationaryViews.tsx`: `StationaryViewProps {model, level, overlays, rect, onSelectLevel}`; `CROWDED_GAP_PX = 24`; `FORBIDDEN_METRIC_IDS`; `distinctGap(ys): number`; `allowedIntervals(level, extent)`; `forbiddenIntervals(level, extent)`; `LevelsView(props)` → `g[data-stage-view=levels]`; `StateView(props)` → `g[data-stage-view=state]`.

- [ ] **Step 1: Write the failing test**

File: `web/src/components/lab1d/StationaryViews.test.tsx`

```tsx
/** @vitest-environment jsdom */
import { act, createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it, vi } from 'vitest'

import { barrierModel, infiniteWellModel, oscillatorModel, ringModel } from '../../test/lab1dFixtures'
import { mount } from '../../test/mount'
import { linearScale } from '../charts/axes'
import type { StationaryModel } from './model'
import { boxExtent, paddedDomain, potentialPath, svgId } from './StageFrame'
import { allowedIntervals, distinctGap, forbiddenIntervals, LevelsView, StateView, type StationaryViewProps } from './StationaryViews'

/** Run `body` in act with React's act flag on (the pattern of Inspector.test.tsx and rows.test.tsx). */
async function interact(body: () => void | Promise<void>): Promise<void> {
  const scope = globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }
  const had = 'IS_REACT_ACT_ENVIRONMENT' in scope
  const previous = scope.IS_REACT_ACT_ENVIRONMENT
  scope.IS_REACT_ACT_ENVIRONMENT = true
  try {
    await act(async () => {
      await body()
    })
  } finally {
    if (had) scope.IS_REACT_ACT_ENVIRONMENT = previous
    else delete scope.IS_REACT_ACT_ENVIRONMENT
  }
}

const RECT = { x: 0, y: 0, width: 860, height: 640 }

function render(view: typeof LevelsView, props: Partial<StationaryViewProps> & { model: StationaryModel }): string {
  const markup = renderToStaticMarkup(
    createElement('svg', null, createElement(view, { level: 0, overlays: [], rect: RECT, onSelectLevel: () => {}, ...props })),
  )
  return markup.replaceAll('&gt;', '>').replaceAll('&lt;', '<')
}

describe('stage frame helpers', () => {
  it('spans the whole box: both boundary nodes, or one period for a ring', () => {
    expect(boxExtent(infiniteWellModel())).toEqual([-1, 1])
    const [start, end] = boxExtent(ringModel())
    expect(start).toBe(0)
    expect(end).toBeCloseTo(2 * Math.PI, 12)
    expect(boxExtent({ ...infiniteWellModel(), x: [] })).toEqual([0, 1])
  })

  it('pads a domain and survives a flat or empty one', () => {
    expect(paddedDomain([0, 10], 0.1, 0.2)).toEqual([-1, 12])
    expect(paddedDomain([2, 2], 0.5, 0.5)).toEqual([1, 3])
    expect(paddedDomain([Number.NaN], 0.1, 0.1)).toEqual([0, 1])
  })

  it('draws V with exact vertical steps from the knots, extended to the box ends, clamped to the axis', () => {
    const model = barrierModel()
    const identity = linearScale([0, 1], [0, 1])
    expect(potentialPath(model.potential, [-90, 90], identity, identity, [0, 0.5])).toBe(
      'M-90.00,0.00L-1.00,0.00L-1.00,0.50L1.00,0.50L1.00,0.00L90.00,0.00',
    )
    const smooth = oscillatorModel().potential
    expect(potentialPath(smooth, [-3, 3], identity, identity, [0, 1]).startsWith('M-3.00,1.00L-2.60,1.00')).toBe(true)
  })

  it('makes useId output safe inside url(#…)', () => {
    expect(svgId(':r1:', 'clip')).toBe('qvr1-clip')
    expect(svgId('_R_2_', 'hatch')).toBe('qv_R_2_-hatch')
  })
})

describe('allowed and forbidden intervals', () => {
  it('reads turning points as allowed [a, b] pairs and the rest of the box as forbidden', () => {
    const level = oscillatorModel().levels[0]
    const [a, b] = level.turningPoints
    expect(allowedIntervals(level, [-3, 3])).toEqual([[a, b]])
    expect(forbiddenIntervals(level, [-3, 3])).toEqual([[-3, a], [b, 3]])
  })

  it('treats no (or an odd count of) turning points as allowed everywhere', () => {
    const level = infiniteWellModel().levels[0]
    expect(allowedIntervals(level, [-1, 1])).toEqual([[-1, 1]])
    expect(forbiddenIntervals(level, [-1, 1])).toEqual([])
    expect(allowedIntervals({ ...level, turningPoints: [0.2] }, [-1, 1])).toEqual([[-1, 1]])
    expect(allowedIntervals({ ...level, turningPoints: [-2, -1, 1, 2] }, [-3, 3])).toEqual([[-2, -1], [1, 2]])
  })
})

describe('LevelsView', () => {
  it('draws every level between its turning points, faint outside, with its ψ on it and a pointer hit band', () => {
    const markup = render(LevelsView, { model: oscillatorModel(), level: 1 })
    expect(markup.match(/data-level-line=/g)).toHaveLength(4)
    expect(markup.match(/qv-lab1d-level-faint/g)).toHaveLength(4)
    expect(markup.match(/data-psi=/g)).toHaveLength(4)
    expect(markup.match(/data-level="/g)).toHaveLength(4)
    expect(markup).toContain('data-level-line="1" data-selected="true"')
    expect(markup).toContain('E = 1.4788 Ha')
    expect(markup).toContain('纵向比例任意')
    expect(markup).toContain(`符号约定：${oscillatorModel().signConvention}`)
    expect(markup).toContain('data-export-omit=""')
    expect(markup).not.toMatch(/NaN|Infinity/)
  })

  it('labels a box-flagged level 「盒」 and draws a box state dotted with 「盒态」', () => {
    const model = oscillatorModel()
    const withBoxState: StationaryModel = {
      ...model,
      levels: model.levels.map((level) => (level.level === 3 ? { ...level, classification: 'box' as const } : level)),
    }
    const markup = render(LevelsView, { model: withBoxState })
    expect(markup).toContain('n = 2 · 盒<')
    expect(markup).toContain('n = 3 · 盒 · 盒态')
    expect(markup).toContain('class="qv-lab1d-box-state"')
    expect(markup).toContain('data-classification="box"')
  })

  it('draws each wall kind with its words', () => {
    expect(render(LevelsView, { model: infiniteWellModel() })).toMatch(/data-wall="left" data-wall-kind="physical">[\s\S]*?无限高墙/)
    expect(render(LevelsView, { model: oscillatorModel() })).toMatch(/data-wall="right" data-wall-kind="computational">[\s\S]*?计算盒壁/)
    expect(render(LevelsView, { model: ringModel() })).toMatch(/data-wall="left" data-wall-kind="periodic">[\s\S]*?两端相接/)
  })

  it('draws ref, turning, forbidden and grid overlays only when asked', () => {
    const model = oscillatorModel()
    const plain = render(LevelsView, { model, level: 1 })
    expect(plain).not.toMatch(/data-reference-level|data-turning-point|data-forbidden|data-grid/)
    const markup = render(LevelsView, { model, level: 1, overlays: ['ref', 'turning', 'forbidden', 'grid'] })
    expect(markup.match(/data-reference-level=/g)).toHaveLength(4)
    expect(markup.match(/data-turning-point=/g)).toHaveLength(2)
    expect(markup.match(/data-forbidden="/g)).toHaveLength(2)
    expect(markup).toContain('阴影：经典禁区')
    expect(markup).toContain('data-grid-ticks="16"')
    expect(markup).toContain('虚线：参照能级')
  })

  it('labels the forbidden shading with the level forbidden-region metrics when the payload has them', () => {
    const model = oscillatorModel()
    const level = {
      ...model.levels[0],
      metrics: [
        ...model.levels[0].metrics,
        { ...model.levels[0].metrics[0], id: 'forbidden_probability', label: '禁区概率', unit: null, value: 0.1573, reference: 0.157299, referenceKind: '解析解' },
      ],
    }
    const markup = render(LevelsView, { model: { ...model, levels: [level] }, overlays: ['forbidden'] })
    expect(markup).toContain('阴影：经典禁区 · 禁区概率 = 0.1573（解析解 0.1573）')
  })

  it('says why the grid ticks are absent when the nodes are closer than 4 px', () => {
    const markup = render(LevelsView, { model: infiniteWellModel(), overlays: ['grid'], rect: { x: 0, y: 0, width: 80, height: 640 } })
    expect(markup).toContain('网格点过密（间距小于 4 px），未画出')
  })

  it('draws only the selected ψ and hit band when the levels crowd', () => {
    const crowded = render(LevelsView, { model: infiniteWellModel(), level: 2, rect: { x: 0, y: 0, width: 400, height: 300 } })
    expect(crowded.match(/data-level="/g)).toHaveLength(1)
    expect(crowded).toContain('data-level="2"')
    expect(crowded.match(/data-psi=/g)).toHaveLength(1)
    expect(crowded).toContain('能级拥挤：只画选中态')
  })

  it('selects a level from a pointer click on its hit band', async () => {
    const onSelectLevel = vi.fn()
    const tree = await mount(
      createElement('svg', null, createElement(LevelsView, { model: infiniteWellModel(), level: 0, overlays: [], rect: RECT, onSelectLevel })),
    )
    await interact(() => {
      tree.container.querySelector('[data-level="4"]')!.dispatchEvent(new MouseEvent('click', { bubbles: true }))
    })
    expect(onSelectLevel).toHaveBeenCalledWith(4)
    await tree.unmount()
  })

  it('counts a degenerate pair as one line, so the ring is not crowded by its ±m pairs', () => {
    expect(distinctGap([10, 40, 40, 90])).toBe(30)
    expect(distinctGap([5])).toBe(Number.POSITIVE_INFINITY)
    expect(distinctGap([5, 5])).toBe(Number.POSITIVE_INFINITY)
    const markup = render(LevelsView, { model: ringModel(), level: 1 })
    expect(markup.match(/data-psi=/g)).toHaveLength(7)
    expect(markup).not.toContain('能级拥挤')
  })

  it('draws nothing selected for a model without levels', () => {
    const markup = render(LevelsView, { model: { ...infiniteWellModel(), levels: [] } })
    expect(markup).not.toContain('data-level=')
    expect(markup).not.toMatch(/NaN|Infinity/)
  })
})

describe('StateView', () => {
  it('draws the selected real ψ in bohr⁻¹ᐟ² with the sign convention', () => {
    const markup = render(StateView, { model: oscillatorModel(), level: 2 })
    expect(markup).toContain('data-psi="2"')
    expect(markup).toContain('ψ / bohr⁻¹ᐟ²')
    expect(markup).toContain('n = 2 · E = 2.4738 Ha')
    expect(markup).not.toContain('data-axis="energy"')
  })

  it('draws a complex ring state as |ψ|² solid on the right axis and Re/Im dashed', () => {
    const markup = render(StateView, { model: ringModel(), level: 1 })
    expect(markup).toContain('data-psi-density=""')
    expect(markup).toContain('class="qv-lab1d-ref qv-lab1d-part-re" data-psi-part="re"')
    expect(markup).toContain('class="qv-lab1d-ref qv-lab1d-part-im" data-psi-part="im"')
    expect(markup).toContain('|ψ|² / bohr⁻¹')
    expect(markup).toContain('实线：|ψ|²（右轴）· 虚线：Re ψ、Im ψ')
  })

  it('keeps the turning and forbidden overlays and says when there is no level', () => {
    expect(render(StateView, { model: oscillatorModel(), overlays: ['turning', 'forbidden', 'grid'] })).toContain('data-turning-point')
    const empty = render(StateView, { model: { ...oscillatorModel(), levels: [] } })
    expect(empty).toContain('没有能级')
    expect(empty).not.toMatch(/NaN|Infinity/)
  })
})
```

- [ ] **Step 2: Run it and watch it fail**

Run:

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && cd web && npm exec --no -- vitest run src/components/lab1d/StationaryViews.test.tsx
```

Expected: FAIL, because the module under test does not exist yet (vitest words it `Cannot find module …` in the node environment and `Failed to resolve import …` under jsdom). The reference run printed:

```text
Error: Failed to resolve import "./StageFrame" from "src/components/lab1d/StationaryViews.test.tsx". Does the file exist?
Test Files  1 failed (1)
Tests  no tests
```

- [ ] **Step 3: Implement**

File: `web/src/components/lab1d/StageFrame.tsx`

```tsx
/**
 * The stage furniture every spatial view shares (spec §4.4 舞台): the x axis
 * over the whole computational box, the left and optional right axes, the
 * three wall kinds (physical hatched band 「无限高墙」, computational thin bar
 * 「计算盒壁」, periodic double line 「两端相接」) and V(x) with exact vertical
 * steps from the knots.
 */
import { formatTick, linearScale, linePath, niceTicks, type Scale } from '../charts/axes'
import type { Lab1dModel, PotentialModel, Rect, WallKind } from './model'

const WALL_LABELS: Readonly<Record<WallKind, string>> = {
  physical: '无限高墙',
  computational: '计算盒壁',
  periodic: '两端相接',
}

/** The x extent drawn: both boundary nodes for Dirichlet, [x₀, x₀ + L) for a periodic grid. */
export function boxExtent(model: Lab1dModel): [number, number] {
  const x = model.x
  const first = x[0] ?? 0
  const last = x[x.length - 1] ?? 1
  if (model.walls.right !== 'periodic' || x.length < 2) return last > first ? [first, last] : [first, first + 1]
  return [first, last + (last - x[x.length - 2])]
}

/** A padded span over the finite `values`; [0, 1] when there are none. */
export function paddedDomain(values: readonly number[], lowPad: number, highPad: number): [number, number] {
  const finite = values.filter(Number.isFinite)
  if (finite.length === 0) return [0, 1]
  const low = Math.min(...finite)
  const high = Math.max(...finite)
  const span = high > low ? high - low : Math.max(Math.abs(high), 1)
  return [low - lowPad * span, high + highPad * span]
}

/**
 * V(x) as drawn: through the knots with their duplicated edges (a vertical
 * step at every jump) extended to both box ends, or through the display
 * points for a smooth potential. Values are clamped into the axis range so a
 * steep parabola leaves the frame at its edge instead of flying off.
 */
export function potentialPath(potential: PotentialModel, extent: [number, number], x: Scale, y: Scale, clamp: [number, number]): string {
  const bounded = (value: number): number => Math.min(clamp[1], Math.max(clamp[0], value))
  const points: [number, number][] =
    potential.knots === null
      ? potential.x.map((position, index) => [x(position), y(bounded(potential.v[index]))])
      : [
          [x(extent[0]), y(bounded(potential.knots.v[0]))],
          ...potential.knots.x.map((position, index): [number, number] => [x(position), y(bounded(potential.knots!.v[index]))]),
          [x(extent[1]), y(bounded(potential.knots.v[potential.knots.v.length - 1]))],
        ]
  return linePath(points.filter(([px, py]) => Number.isFinite(px) && Number.isFinite(py)))
}

export interface AxisSpec {
  domain: [number, number]
  title: string
}

/** The x axis, the left y axis and (for the density view) the right energy axis, all inside `rect`. */
export function StageAxes({
  rect,
  frame,
  x,
  xDomain,
  left,
  right,
}: {
  rect: Rect
  frame: Rect
  x: Scale
  xDomain: [number, number]
  left: AxisSpec
  right?: AxisSpec
}) {
  const bottom = frame.y + frame.height
  const yLeft = linearScale(left.domain, [bottom, frame.y])
  const yRight = right === undefined ? null : linearScale(right.domain, [bottom, frame.y])
  const xTickCount = frame.width >= 480 ? 6 : 4
  return (
    <g className="qv-lab1d-axes">
      <g className="qv-chart-grid">
        {niceTicks(left.domain[0], left.domain[1], 4).map((tick) => (
          <line key={tick} x1={frame.x} x2={frame.x + frame.width} y1={yLeft(tick)} y2={yLeft(tick)} />
        ))}
      </g>
      <g className="qv-chart-axis" data-axis="x">
        <line x1={frame.x} x2={frame.x + frame.width} y1={bottom} y2={bottom} />
        {niceTicks(xDomain[0], xDomain[1], xTickCount).map((tick) => (
          <text key={tick} x={x(tick)} y={bottom + 14} textAnchor="middle">
            {formatTick(tick)}
          </text>
        ))}
        <text className="qv-chart-axis-title" x={frame.x + frame.width} y={rect.y + rect.height - 3} textAnchor="end">
          x / bohr
        </text>
      </g>
      <g className="qv-chart-axis" data-axis="y">
        {niceTicks(left.domain[0], left.domain[1], 4).map((tick) => (
          <text key={tick} x={frame.x - 5} y={yLeft(tick) + 3} textAnchor="end">
            {formatTick(tick)}
          </text>
        ))}
        <text className="qv-chart-axis-title" x={frame.x} y={rect.y + 11}>
          {left.title}
        </text>
      </g>
      {right === undefined || yRight === null ? null : (
        <g className="qv-chart-axis" data-axis="energy">
          {niceTicks(right.domain[0], right.domain[1], 4).map((tick) => (
            <text key={tick} x={frame.x + frame.width + 5} y={yRight(tick) + 3} textAnchor="start">
              {formatTick(tick)}
            </text>
          ))}
          <text className="qv-chart-axis-title" x={rect.x + rect.width - 2} y={rect.y + 11} textAnchor="end">
            {right.title}
          </text>
        </g>
      )}
    </g>
  )
}

/** The two box ends, drawn by kind and labelled in words, not by colour alone. */
export function Walls({ frame, walls, hatchId }: { frame: Rect; walls: Lab1dModel['walls']; hatchId: string }) {
  const bottom = frame.y + frame.height
  const side = (edge: 'left' | 'right', kind: WallKind) => {
    const at = edge === 'left' ? frame.x : frame.x + frame.width
    const inward = edge === 'left' ? 1 : -1
    const band =
      kind === 'physical' ? (
        <rect
          className="qv-lab1d-wall-physical"
          x={edge === 'left' ? at : at - 10}
          y={frame.y}
          width={10}
          height={frame.height}
          fill={`url(#${hatchId})`}
        />
      ) : kind === 'computational' ? (
        <rect className="qv-lab1d-wall-computational" x={edge === 'left' ? at : at - 3} y={frame.y} width={3} height={frame.height} />
      ) : (
        <g className="qv-lab1d-wall-periodic">
          <line x1={at} x2={at} y1={frame.y} y2={bottom} />
          <line x1={at + inward * 3} x2={at + inward * 3} y1={frame.y} y2={bottom} />
        </g>
      )
    return (
      <g key={edge} data-wall={edge} data-wall-kind={kind}>
        {band}
        <text
          className="qv-lab1d-wall-label"
          x={at + inward * 13}
          y={bottom - 6}
          textAnchor={edge === 'left' ? 'start' : 'end'}
        >
          {WALL_LABELS[kind]}
        </text>
      </g>
    )
  }
  return (
    <g className="qv-lab1d-walls">
      {side('left', walls.left)}
      {side('right', walls.right)}
    </g>
  )
}

/** The hatch the physical walls are filled with; ids come from the view's useId. */
export function StageDefs({ hatchId, clipId, frame }: { hatchId: string; clipId: string; frame: Rect }) {
  return (
    <defs>
      <pattern id={hatchId} width={6} height={6} patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
        <line className="qv-lab1d-hatch" x1={0} y1={0} x2={0} y2={6} />
      </pattern>
      <clipPath id={clipId}>
        <rect x={frame.x} y={frame.y} width={frame.width} height={frame.height} />
      </clipPath>
    </defs>
  )
}

/** An id React's useId can hand out, made safe inside url(#…). */
export function svgId(raw: string, suffix: string): string {
  return `qv${raw.replace(/[^A-Za-z0-9_-]/g, '')}-${suffix}`
}
```

File: `web/src/components/lab1d/StationaryViews.tsx`

```tsx
/**
 * The two spatial stationary views (spec §4.4 定态视图): `levels` — energy
 * lines between the classical turning points, faint outside, every ψ on its
 * own line at one arbitrary common scale — and `state` — the selected ψ (or
 * |ψ|² with Re/Im for a complex ring state) in real units.
 */
import { useId } from 'react'

import { linearScale, linePath, type Scale } from '../charts/axes'
import { formatFinite } from '../format'
import {
  formatMetricValue,
  headlineText,
  referenceEnergy,
  selectedLevel,
  type LevelModel,
  type Rect,
  type StationaryModel,
} from './model'
import { axisFrame, GRID_MIN_SPACING_PX, truncateText } from './stageLayout'
import { boxExtent, paddedDomain, potentialPath, StageAxes, StageDefs, svgId, Walls } from './StageFrame'

export interface StationaryViewProps {
  model: StationaryModel
  level: number
  overlays: readonly string[]
  rect: Rect
  onSelectLevel: (level: number) => void
}

/** Level lines closer than this on screen are "crowded": only the selected state keeps its ψ and hit band. */
export const CROWDED_GAP_PX = 24
/** Level metrics the `forbidden` overlay labels its shading with (see the plan's contract questions). */
export const FORBIDDEN_METRIC_IDS = ['forbidden_probability', 'decay_length'] as const

const NOTE_FONT = 10

/**
 * The smallest screen gap between level lines, counting a degenerate pair
 * (the ring's ±m, drawn on one line) once; Infinity for fewer than two lines.
 */
export function distinctGap(ys: readonly number[]): number {
  const sorted = [...ys].sort((a, b) => a - b)
  const gaps = sorted.slice(1).map((value, index) => value - sorted[index]).filter((gap) => gap > 1e-6)
  return gaps.length === 0 ? Number.POSITIVE_INFINITY : Math.min(...gaps)
}

/**
 * The classically allowed x intervals of a level: its turning points read as
 * [a₀, b₀, a₁, b₁, …]. No (or an odd count of) turning points means allowed
 * everywhere, as in the infinite well and for a box state.
 */
export function allowedIntervals(level: LevelModel, extent: [number, number]): [number, number][] {
  const points = level.turningPoints
  if (points.length === 0 || points.length % 2 === 1) return [extent]
  const intervals: [number, number][] = []
  for (let index = 0; index < points.length; index += 2) intervals.push([points[index], points[index + 1]])
  return intervals
}

/** The complement of the allowed intervals inside the box: the classically forbidden x ranges. */
export function forbiddenIntervals(level: LevelModel, extent: [number, number]): [number, number][] {
  const forbidden: [number, number][] = []
  let from = extent[0]
  for (const [start, end] of allowedIntervals(level, extent)) {
    if (start > from) forbidden.push([from, start])
    from = Math.max(from, end)
  }
  if (from < extent[1]) forbidden.push([from, extent[1]])
  return forbidden
}

/** The `turning` and `forbidden` overlays of the selected level, shared by both views. */
function LevelOverlays({
  level,
  overlays,
  frame,
  x,
  extent,
}: {
  level: LevelModel
  overlays: readonly string[]
  frame: Rect
  x: Scale
  extent: [number, number]
}) {
  const bottom = frame.y + frame.height
  const label = FORBIDDEN_METRIC_IDS.map((id) => level.metrics.find((metric) => metric.id === id))
    .filter((metric) => metric !== undefined)
    .map((metric) => headlineText(metric))
    .join(' · ')
  return (
    <g className="qv-lab1d-level-overlays">
      {overlays.includes('forbidden')
        ? forbiddenIntervals(level, extent).map(([start, end]) => (
            <rect
              key={start}
              className="qv-lab1d-forbidden"
              data-forbidden={`${start},${end}`}
              x={x(start)}
              y={frame.y}
              width={Math.max(0, x(end) - x(start))}
              height={frame.height}
            />
          ))
        : null}
      {overlays.includes('forbidden') ? (
        <text className="qv-lab1d-note" data-forbidden-label="" x={frame.x + 14} y={frame.y + 26}>
          {truncateText(label === '' ? '阴影：经典禁区' : `阴影：经典禁区 · ${label}`, Math.max(0, frame.width - 28), NOTE_FONT)}
        </text>
      ) : null}
      {overlays.includes('turning')
        ? level.turningPoints.map((point) => (
            <line key={point} className="qv-lab1d-turning" data-turning-point={point} x1={x(point)} x2={x(point)} y1={frame.y} y2={bottom} />
          ))
        : null}
    </g>
  )
}

/** Node ticks along the bottom when they are ≥ 4 px apart, else a note saying why they are absent. */
function GridTicks({ positions, frame, x }: { positions: readonly number[]; frame: Rect; x: Scale }) {
  const spacing = positions.length < 2 ? 0 : Math.abs(x(positions[1]) - x(positions[0]))
  const bottom = frame.y + frame.height
  if (spacing < GRID_MIN_SPACING_PX) {
    return (
      <text className="qv-lab1d-note" data-grid-note="" x={frame.x + frame.width / 2} y={bottom - 20} textAnchor="middle">
        网格点过密（间距小于 4 px），未画出
      </text>
    )
  }
  return (
    <g className="qv-lab1d-grid-ticks" data-grid-ticks={positions.length}>
      {positions.map((position) => (
        <line key={position} x1={x(position)} x2={x(position)} y1={bottom - 5} y2={bottom} />
      ))}
    </g>
  )
}

/** Right-aligned note rows at the top of the frame; rows that would leave the frame are dropped. */
function Notes({ frame, lines }: { frame: Rect; lines: readonly string[] }) {
  const fitting = lines.filter((_, index) => 12 + index * 13 <= frame.height)
  return (
    <g className="qv-lab1d-notes">
      {fitting.map((line, index) => (
        <text key={line} className="qv-lab1d-note" x={frame.x + frame.width - 14} y={frame.y + 12 + index * 13} textAnchor="end">
          {truncateText(line, Math.max(0, frame.width - 28), NOTE_FONT)}
        </text>
      ))}
    </g>
  )
}

/** The `levels` view. */
export function LevelsView({ model, level, overlays, rect, onSelectLevel }: StationaryViewProps) {
  const ids = useId()
  const hatchId = svgId(ids, 'hatch')
  const clipId = svgId(ids, 'clip')
  const frame = axisFrame(rect, false)
  const extent = boxExtent(model)
  const x = linearScale(extent, [frame.x, frame.x + frame.width])
  const energies = model.levels.map((entry) => entry.energy)
  const potentialMin = Math.min(...model.potential.v.filter(Number.isFinite))
  const domain = paddedDomain([...energies, Number.isFinite(potentialMin) ? potentialMin : (energies[0] ?? 0)], 0.06, 0.14)
  const y = linearScale(domain, [frame.y + frame.height, frame.y])
  const selected = selectedLevel(model, level)
  const minGap = distinctGap(energies.map(y))
  const crowded = minGap < CROWDED_GAP_PX
  const shown = crowded ? (selected === null ? [] : [selected]) : model.levels
  const peak = Math.max(0, ...shown.flatMap((entry) => entry.psiReal.map(Math.abs))) || 1
  // One arbitrary scale for every ψ drawn: 42 % of the tightest gap, or 18 % of the frame when crowded.
  const amplitude = (crowded ? 0.18 * frame.height : 0.42 * Math.min(minGap, frame.height)) / peak
  const clampY = (value: number): number => Math.min(frame.y + frame.height, Math.max(frame.y, value))
  const psiPath = (entry: LevelModel): string =>
    linePath(model.x.map((position, index) => [x(position), y(entry.energy) - amplitude * entry.psiReal[index]]))
  const lines = model.levels.map((entry) => {
    const isSelected = entry.level === selected?.level
    const lineY = y(entry.energy)
    const kind = entry.classification === 'box' ? 'qv-lab1d-box-state' : 'qv-lab1d-level'
    return (
      <g key={entry.level} data-level-line={entry.level} data-selected={isSelected ? 'true' : 'false'} data-classification={entry.classification}>
        <line className={`${kind} qv-lab1d-level-faint`} x1={frame.x} x2={frame.x + frame.width} y1={lineY} y2={lineY} />
        {allowedIntervals(entry, extent).map(([start, end]) => (
          <line key={start} className={kind} x1={x(Math.max(start, extent[0]))} x2={x(Math.min(end, extent[1]))} y1={lineY} y2={lineY} />
        ))}
        {!crowded || isSelected ? (
          <text className="qv-lab1d-level-label" x={frame.x + frame.width - 14} y={lineY - 4} textAnchor="end">
            {`${entry.label}${entry.boxFlag ? ' · 盒' : ''}${entry.classification === 'box' ? ' · 盒态' : ''}`}
          </text>
        ) : null}
      </g>
    )
  })
  const referenceLines = overlays.includes('ref')
    ? shown.flatMap((entry) => {
        const reference = referenceEnergy(entry)
        return reference === null || reference < domain[0] || reference > domain[1]
          ? []
          : [<line key={entry.level} className="qv-lab1d-ref" data-reference-level={entry.level} x1={frame.x} x2={frame.x + frame.width} y1={y(reference)} y2={y(reference)} />]
      })
    : []
  return (
    <g className="qv-lab1d-view" data-stage-view="levels" data-box="body">
      <StageDefs hatchId={hatchId} clipId={clipId} frame={frame} />
      <StageAxes rect={rect} frame={frame} x={x} xDomain={extent} left={{ domain, title: 'E, V / Ha' }} />
      <g clipPath={`url(#${clipId})`}>
        <path className="qv-lab1d-potential" d={potentialPath(model.potential, extent, x, y, domain)} />
        {selected === null ? null : (
          <LevelOverlays level={selected} overlays={overlays} frame={frame} x={x} extent={extent} />
        )}
        {referenceLines}
        {lines}
        {shown.map((entry) => (
          <path key={entry.level} className="qv-lab1d-num" data-psi={entry.level} data-selected={entry.level === selected?.level ? 'true' : 'false'} d={psiPath(entry)} />
        ))}
        {selected === null ? null : (
          <text className="qv-lab1d-level-value" x={frame.x + 14} y={y(selected.energy) - 4}>
            {`E = ${formatMetricValue(selected.energy)} Ha`}
          </text>
        )}
      </g>
      {overlays.includes('grid') ? <GridTicks positions={model.x} frame={frame} x={x} /> : null}
      <Walls frame={frame} walls={model.walls} hatchId={hatchId} />
      {shown.map((entry) => (
        <rect
          key={entry.level}
          className="qv-lab1d-hit"
          data-level={entry.level}
          data-export-omit=""
          x={frame.x}
          y={clampY(y(entry.energy) - CROWDED_GAP_PX / 2)}
          width={frame.width}
          height={Math.max(0, clampY(y(entry.energy) + CROWDED_GAP_PX / 2) - clampY(y(entry.energy) - CROWDED_GAP_PX / 2))}
          onClick={() => onSelectLevel(entry.level)}
        />
      ))}
      <Notes
        frame={frame}
        lines={[
          '纵向比例任意',
          `符号约定：${model.signConvention}`,
          ...(crowded ? ['能级拥挤：只画选中态'] : []),
          ...(overlays.includes('ref') ? ['虚线：参照能级'] : []),
        ]}
      />
    </g>
  )
}

/** The `state` view: the selected level alone, in real units. */
export function StateView({ model, level, overlays, rect }: StationaryViewProps) {
  const ids = useId()
  const hatchId = svgId(ids, 'hatch')
  const clipId = svgId(ids, 'clip')
  const selected = selectedLevel(model, level)
  const complex = selected !== null && selected.psiImag !== null
  const frame = axisFrame(rect, complex)
  const extent = boxExtent(model)
  const x = linearScale(extent, [frame.x, frame.x + frame.width])
  const real = selected?.psiReal ?? []
  const imag = selected?.psiImag ?? []
  const peak = Math.max(0, ...real.map(Math.abs), ...imag.map(Math.abs))
  const amplitude = (peak > 0 ? peak : 1) * 1.1
  const y = linearScale([-amplitude, amplitude], [frame.y + frame.height, frame.y])
  const density = real.map((value, index) => value * value + (complex ? imag[index] * imag[index] : 0))
  const densityTop = Math.max(...density, 0) > 0 ? Math.max(...density) * 1.1 : 1
  const yDensity = linearScale([0, densityTop], [frame.y + frame.height, frame.y])
  const path = (values: readonly number[], scale: Scale): string =>
    linePath(values.map((value, index) => [x(model.x[index]), scale(value)]))
  return (
    <g className="qv-lab1d-view" data-stage-view="state" data-box="body">
      <StageDefs hatchId={hatchId} clipId={clipId} frame={frame} />
      <StageAxes
        rect={rect}
        frame={frame}
        x={x}
        xDomain={extent}
        left={{ domain: [-amplitude, amplitude], title: complex ? 'Re ψ, Im ψ / bohr⁻¹ᐟ²' : 'ψ / bohr⁻¹ᐟ²' }}
        right={complex ? { domain: [0, densityTop], title: '|ψ|² / bohr⁻¹' } : undefined}
      />
      <g clipPath={`url(#${clipId})`}>
        <line className="qv-chart-axis-zero" x1={frame.x} x2={frame.x + frame.width} y1={y(0)} y2={y(0)} />
        {selected === null ? null : (
          <LevelOverlays level={selected} overlays={overlays} frame={frame} x={x} extent={extent} />
        )}
        {complex ? (
          <>
            <path className="qv-lab1d-num" data-psi-density="" d={path(density, yDensity)} />
            <path className="qv-lab1d-ref qv-lab1d-part-re" data-psi-part="re" d={path(real, y)} />
            <path className="qv-lab1d-ref qv-lab1d-part-im" data-psi-part="im" d={path(imag, y)} />
          </>
        ) : (
          <path className="qv-lab1d-num" data-psi={selected?.level ?? 0} d={path(real, y)} />
        )}
      </g>
      {overlays.includes('grid') ? <GridTicks positions={model.x} frame={frame} x={x} /> : null}
      <Walls frame={frame} walls={model.walls} hatchId={hatchId} />
      <Notes
        frame={frame}
        lines={[
          selected === null ? '没有能级' : `${selected.label} · E = ${formatFinite(selected.energy, { kind: 'magnitude', digits: 4 })} Ha`,
          complex ? '实线：|ψ|²（右轴）· 虚线：Re ψ、Im ψ' : `符号约定：${model.signConvention}`,
        ]}
      />
    </g>
  )
}
```

Append to the end of `web/src/lab.css`:

```css

/* ---- 1D lab: stage frame and stationary views ---- */
.qv-lab1d-potential { fill: none; stroke: var(--qv-text-2); stroke-width: 1.5; }
.qv-lab1d-level { stroke: var(--qv-text-2); stroke-width: 1.5; }
.qv-lab1d-level-faint { stroke-opacity: .3; }
[data-selected="true"] > .qv-lab1d-level { stroke: var(--qv-accent); stroke-width: 2.5; }
.qv-lab1d-num[data-selected="false"] { stroke-opacity: .55; }
.qv-lab1d-level-label { fill: var(--qv-text-2); font-size: 11px; }
.qv-lab1d-level-value { fill: var(--qv-text); font-size: 11px; }
.qv-lab1d-hit { fill: transparent; cursor: pointer; }
.qv-lab1d-turning { stroke: var(--qv-text-3); stroke-width: 1; stroke-dasharray: 1 3; }
.qv-lab1d-forbidden { fill: rgba(242,139,130,.08); }
.qv-lab1d-grid-ticks line { stroke: var(--qv-text-3); stroke-width: 1; }
.qv-lab1d-part-re { fill: none; stroke: var(--qv-ok); stroke-width: 1.25; }
.qv-lab1d-part-im { fill: none; stroke: var(--qv-danger); stroke-width: 1.25; }
.qv-chart-axis-zero { stroke: rgba(255,255,255,.25); stroke-width: 1; }
.qv-lab1d-hatch { stroke: var(--qv-text-3); stroke-width: 1.5; }
.qv-lab1d-wall-physical { stroke: var(--qv-text-3); stroke-width: 1; }
.qv-lab1d-wall-computational { fill: var(--qv-text-3); }
.qv-lab1d-wall-periodic line { stroke: var(--qv-text-2); stroke-width: 1; }
.qv-lab1d-wall-label { fill: var(--qv-text-3); font-size: 10px; }
```

- [ ] **Step 4: Register the new modules in the coverage manifest (both lists, sorted)**

Run (from the worktree root):

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && node -e "const fs=require('fs');const p='web/coverage-scope.json';const s=JSON.parse(fs.readFileSync(p,'utf8'));const add=['src/components/lab1d/StageFrame.tsx','src/components/lab1d/StationaryViews.tsx'];for(const k of ['coverageGated','pragmaScanned']){s[k]=[...new Set([...s[k],...add])].sort()}fs.writeFileSync(p,JSON.stringify(s,null,2)+'\n');console.log(s.coverageGated.length, s.pragmaScanned.length)"
```

Expected output: `73 75` (the `coverageGated` and `pragmaScanned` lengths).

- [ ] **Step 5: Run the task's specs and watch them pass**

Run:

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && cd web && npm exec --no -- vitest run src/components/lab1d/StationaryViews.test.tsx
```

Expected: `Test Files  1 passed (1)` and `Tests  19 passed (19)`.

- [ ] **Step 6: Run the gates**

Run (from the worktree root):

```bash
set -o pipefail && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run test 2>&1 | tail -4
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run typecheck
```

Expected: the test run ends with

```text
assert-no-skips: 1645 tests in 73 spec files, all passed, 0 skipped, 0 todo.
assert-coverage-scope: this run RESOLVED the coverage config coverage-scope.json carries (provider v8, no custom provider module), captured from vitest's own resolved config by globalSetup.
assert-coverage-scope: the report lists 73 module(s), exactly matching coverage-scope.json.
assert-coverage-scope: all 73 meet the per-file thresholds (statements 90%, branches 85%, functions 90%, lines 90%), recomputed from the report this run wrote (not observed while instrumenting).
```

and `typecheck` prints nothing after its `> tsc -b --pretty false` banner and exits 0.

- [ ] **Step 7: Commit**

```bash
git add web/coverage-scope.json \
  web/src/components/lab1d/StageFrame.tsx \
  web/src/components/lab1d/StationaryViews.test.tsx \
  web/src/components/lab1d/StationaryViews.tsx \
  web/src/lab.css
git commit -F - <<'MSG'
feat(web): 1D stage frame, walls and the stationary levels and state views

Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo
MSG
```


---

### Task C8: Evolution `density` view

Complexity: integration

Spec §4.4 演化视图 `density`: |ψ|² filled on a y range fixed for the whole run ([0, 1.08 × densityMax], so the picture does not rescale while playing), V(x) on the right energy axis, ⟨H⟩ as the dash-dot line labelled 「⟨H⟩ = … Ha」, the region probabilities `p_left` / `p_barrier` / `p_right` at the frame, and the overlays `re`, `im` (on a √max|ψ|² scale, said so), `ref` (the closed-form density, dashed) and `mean` (⟨x⟩ ± σₓ). The energy axis runs from min(V, ⟨H⟩) to twice ⟨H⟩'s height above it and stretches to show a barrier top up to four times that height. Path strings are memoised per frame (spec §4.4) and a frame outside the run is clamped.

**Files:**
- Create: `web/src/components/lab1d/DensityView.tsx`
- Modify: `web/src/lab.css`
- Modify: `web/coverage-scope.json`
- Test: `web/src/components/lab1d/DensityView.test.tsx`

**Interfaces:**
- Consumes: From C2: `clampFrame`, `formatMetricValue`, `seriesById`, `EvolutionModel`, `Rect`. From C3: `axisFrame`, `truncateText`. From C7: `boxExtent`, `paddedDomain`, `potentialPath`, `StageAxes`, `StageDefs`, `svgId`, `Walls`. Existing axes: `linearScale`, `linePath`.
- Produces: `DensityViewProps {model, frame, overlays, rect}`; `energyDomain(model: EvolutionModel): [number, number]`; `DensityView(props)` → `g[data-stage-view=density][data-frame]` with `[data-density]`, `[data-potential]`, `[data-energy-expectation]`, `[data-reference-density]`, `[data-psi-part=re|im]`, `g.qv-lab1d-mean`, `[data-region]`.

- [ ] **Step 1: Write the failing test**

File: `web/src/components/lab1d/DensityView.test.tsx`

```tsx
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'

import { barrierModel, freePacketModel, ringPacketModel } from '../../test/lab1dFixtures'
import { DensityView, energyDomain, type DensityViewProps } from './DensityView'
import type { EvolutionModel } from './model'

const RECT = { x: 0, y: 0, width: 860, height: 640 }

const render = (props: Partial<DensityViewProps> & { model: EvolutionModel }): string =>
  renderToStaticMarkup(createElement('svg', null, createElement(DensityView, { frame: 0, overlays: [], rect: RECT, ...props })))

/** The left axis block, whose ticks must not move while the movie plays. */
const leftAxis = (markup: string): string => markup.match(/<g class="qv-chart-axis" data-axis="y">[\s\S]*?<\/g>/)?.[0] ?? ''

describe('energyDomain', () => {
  it('runs from min(V, ⟨H⟩) to twice ⟨H⟩ above it, padded 8 %', () => {
    // V = 0, ⟨H⟩ = 8.03125: [0, 16.0625] padded by 8 % of its span.
    const [low, high] = energyDomain(freePacketModel())
    expect(low).toBeCloseTo(-1.285, 12)
    expect(high).toBeCloseTo(17.3475, 12)
  })

  it('stretches to show a barrier top that is at most four times ⟨H⟩ high', () => {
    // V₀ = 1 ≤ 4 × 0.505, so the barrier top is inside: [0, 1.01] padded.
    const [low, high] = energyDomain(barrierModel())
    expect(low).toBeCloseTo(-0.0808, 12)
    expect(high).toBeCloseTo(1.0908, 12)
  })
})

describe('DensityView', () => {
  it('fills |ψ|² on a y range fixed for the whole run and marks ⟨H⟩ on the energy axis', () => {
    const packet = freePacketModel()
    const early = render({ model: packet, frame: 0 })
    const late = render({ model: packet, frame: 120 })
    expect(leftAxis(early)).toBe(leftAxis(late))
    expect(early).not.toBe(late)
    expect(early).toContain('data-density="0"')
    expect(late).toContain('data-density="120"')
    expect(early).toContain('⟨H⟩ = 8.0313 Ha')
    expect(early).toContain('data-energy-expectation=""')
    expect(early).toContain('data-axis="energy"')
    expect(early).toContain('V, ⟨H⟩ / Ha')
    expect(early).not.toMatch(/NaN|Infinity/)
  })

  it('clamps a frame outside the run', () => {
    expect(render({ model: freePacketModel(), frame: 500 })).toContain('data-frame="120"')
    expect(render({ model: freePacketModel(), frame: -4 })).toContain('data-frame="0"')
  })

  it('draws re, im, ref and mean only when asked', () => {
    const packet = freePacketModel()
    const plain = render({ model: packet, frame: 30 })
    expect(plain).not.toMatch(/data-psi-part|data-reference-density|qv-lab1d-mean/)
    const all = render({ model: packet, frame: 30, overlays: ['re', 'im', 'ref', 'mean'] })
    expect(all).toContain('data-psi-part="re"')
    expect(all).toContain('data-psi-part="im"')
    expect(all).toContain('data-reference-density="30"')
    expect(all).toContain('class="qv-lab1d-mean"')
    expect(all).toContain('Re ψ、Im ψ 按 √max|ψ|² 缩放')
  })

  it('shows no reference density where the payload has none', () => {
    expect(render({ model: barrierModel(), overlays: ['ref'] })).not.toContain('data-reference-density')
  })

  it('labels the region probabilities at the frame, and draws V with its exact steps', () => {
    const markup = render({ model: barrierModel(), frame: 120 })
    expect(markup).toContain('data-region="p_left"')
    expect(markup).toContain('data-region="p_barrier"')
    expect(markup).toContain('data-region="p_right"')
    expect(markup).toContain('P_R = 0.0760')
    expect(markup).toContain('data-potential=""')
    expect(render({ model: freePacketModel() })).not.toContain('data-region')
  })

  it('draws the periodic seam for a ring packet and computational walls for a box', () => {
    expect(render({ model: ringPacketModel() })).toMatch(/data-wall="right" data-wall-kind="periodic"/)
    expect(render({ model: freePacketModel() })).toMatch(/data-wall="left" data-wall-kind="computational"/)
  })

  it('survives a run with no frames', () => {
    const packet = freePacketModel()
    const empty = { ...packet, times: [], psiReal: [], psiImag: [], series: [] }
    expect(render({ model: empty, overlays: ['mean', 're', 'im', 'ref'] })).not.toMatch(/NaN|Infinity/)
  })
})
```

- [ ] **Step 2: Run it and watch it fail**

Run:

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && cd web && npm exec --no -- vitest run src/components/lab1d/DensityView.test.tsx
```

Expected: FAIL, because the module under test does not exist yet (vitest words it `Cannot find module …` in the node environment and `Failed to resolve import …` under jsdom). The reference run printed:

```text
Error: Cannot find module './DensityView' imported from '<worktree>/web/src/components/lab1d/DensityView.test.tsx'
Test Files  1 failed (1)
Tests  no tests
```

- [ ] **Step 3: Implement**

File: `web/src/components/lab1d/DensityView.tsx`

```tsx
/**
 * The evolution `density` view (spec §4.4 演化视图): |ψ|² filled on a y range
 * fixed for the whole run, V(x) and the dash-dot ⟨H⟩ on the right energy
 * axis, the region probabilities, and the overlays re / im / ref / mean.
 * Path strings are memoised per frame; nothing here depends on playback.
 */
import { useId, useMemo } from 'react'

import { linearScale, linePath } from '../charts/axes'
import {
  clampFrame,
  formatMetricValue,
  seriesById,
  type EvolutionModel,
  type Rect,
} from './model'
import { axisFrame, truncateText } from './stageLayout'
import { boxExtent, paddedDomain, potentialPath, StageAxes, StageDefs, svgId, Walls } from './StageFrame'

export interface DensityViewProps {
  model: EvolutionModel
  frame: number
  overlays: readonly string[]
  rect: Rect
}

/** Region series and where their labels sit across the frame. */
const REGION_LABELS = [
  { id: 'p_left', at: 1 / 6 },
  { id: 'p_barrier', at: 1 / 2 },
  { id: 'p_right', at: 5 / 6 },
] as const

/**
 * The right energy axis: from min(V, ⟨H⟩) to twice ⟨H⟩'s height above it,
 * stretched to include a barrier top up to four times that height, padded 8 %.
 */
export function energyDomain(model: EvolutionModel): [number, number] {
  const potential = model.potential.v.filter(Number.isFinite)
  const low = Math.min(model.energy0, ...potential)
  const rise = Math.max(model.energy0 - low, 1e-9)
  const top = Math.max(...potential, low)
  const high = top <= low + 4 * rise ? Math.max(low + 2 * rise, top) : low + 2 * rise
  return paddedDomain([low, high], 0.08, 0.08)
}

export function DensityView({ model, frame, overlays, rect }: DensityViewProps) {
  const ids = useId()
  const hatchId = svgId(ids, 'hatch')
  const clipId = svgId(ids, 'clip')
  const shown = clampFrame(model, frame)
  const box = axisFrame(rect, true)
  const extent = boxExtent(model)
  const bottom = box.y + box.height
  const x = linearScale(extent, [box.x, box.x + box.width])
  const densityTop = Math.max(model.densityMax, 1e-300) * 1.08
  const y = linearScale([0, densityTop], [bottom, box.y])
  const energy = energyDomain(model)
  const yEnergy = linearScale(energy, [bottom, box.y])
  const amplitude = Math.sqrt(densityTop)
  const yPart = linearScale([-amplitude, amplitude], [bottom, box.y])
  // Path strings per frame (spec §4.4): x, y and yPart are pure functions of the listed inputs.
  const paths = useMemo(() => {
    const real = model.psiReal[shown] ?? []
    const imag = model.psiImag[shown] ?? []
    const line = real.map((value, index): [number, number] => [x(model.x[index]), y(value * value + imag[index] * imag[index])])
    const reference = model.referenceDensity?.[shown] ?? null
    return {
      area: `${linePath(line)}L${x(extent[1]).toFixed(2)},${bottom.toFixed(2)}L${x(extent[0]).toFixed(2)},${bottom.toFixed(2)}Z`,
      line: linePath(line),
      real: linePath(real.map((value, index) => [x(model.x[index]), yPart(value)])),
      imag: linePath(imag.map((value, index) => [x(model.x[index]), yPart(value)])),
      reference: reference === null ? null : linePath(reference.map((value, index) => [x(model.x[index]), y(value)])),
    }
  }, [model, shown, box.x, box.y, box.width, box.height]) // eslint-disable-line react-hooks/exhaustive-deps
  const mean = seriesById(model, 'mean_x')?.values[shown]
  const sigma = seriesById(model, 'sigma_x')?.values[shown]
  const energyY = yEnergy(model.energy0)
  return (
    <g className="qv-lab1d-view" data-stage-view="density" data-box="body" data-frame={shown}>
      <StageDefs hatchId={hatchId} clipId={clipId} frame={box} />
      <StageAxes
        rect={rect}
        frame={box}
        x={x}
        xDomain={extent}
        left={{ domain: [0, densityTop], title: '|ψ|² / bohr⁻¹' }}
        right={{ domain: energy, title: 'V, ⟨H⟩ / Ha' }}
      />
      <g clipPath={`url(#${clipId})`}>
        <path className="qv-lab1d-potential" data-potential="" d={potentialPath(model.potential, extent, x, yEnergy, energy)} />
        <path className="qv-lab1d-density-area" d={paths.area} />
        <path className="qv-lab1d-num" data-density={shown} d={paths.line} />
        {overlays.includes('ref') && paths.reference !== null ? (
          <path className="qv-lab1d-ref" data-reference-density={shown} d={paths.reference} />
        ) : null}
        {overlays.includes('re') ? <path className="qv-lab1d-part-re" data-psi-part="re" d={paths.real} /> : null}
        {overlays.includes('im') ? <path className="qv-lab1d-part-im" data-psi-part="im" d={paths.imag} /> : null}
        <line className="qv-lab1d-energy" data-energy-expectation="" x1={box.x} x2={box.x + box.width} y1={energyY} y2={energyY} />
        {overlays.includes('mean') && mean !== undefined && sigma !== undefined && Number.isFinite(mean) && Number.isFinite(sigma) ? (
          <g className="qv-lab1d-mean" data-mean={mean}>
            <line x1={x(mean)} x2={x(mean)} y1={box.y + 30} y2={bottom} />
            <line x1={x(mean - sigma)} x2={x(mean + sigma)} y1={box.y + 34} y2={box.y + 34} />
            <text className="qv-lab1d-note" x={x(mean) + 4} y={box.y + 30}>
              ⟨x⟩ ± σₓ
            </text>
          </g>
        ) : null}
      </g>
      <text className="qv-lab1d-energy-label" x={box.x + box.width - 14} y={Math.max(box.y + 10, Math.min(bottom - 4, energyY - 4))} textAnchor="end">
        {`⟨H⟩ = ${formatMetricValue(model.energy0)} Ha`}
      </text>
      {REGION_LABELS.map(({ id, at }) => {
        const series = seriesById(model, id)
        const value = series?.values[shown]
        return series === null || value === undefined ? null : (
          <text key={id} className="qv-lab1d-region" data-region={id} x={box.x + box.width * at} y={box.y + 12} textAnchor="middle">
            {truncateText(`${series.label} = ${formatMetricValue(value)}`, box.width / 3 - 4, 11)}
          </text>
        )
      })}
      {overlays.includes('re') || overlays.includes('im') ? (
        <text className="qv-lab1d-note" x={box.x + 14} y={bottom - 20}>
          Re ψ、Im ψ 按 √max|ψ|² 缩放
        </text>
      ) : null}
      <Walls frame={box} walls={model.walls} hatchId={hatchId} />
    </g>
  )
}
```

Append to the end of `web/src/lab.css`:

```css

/* ---- 1D lab: evolution density view ---- */
.qv-lab1d-density-area { fill: rgba(138,180,248,.18); stroke: none; }
.qv-lab1d-energy-label { fill: var(--qv-ok); font-size: 11px; }
.qv-lab1d-region { fill: var(--qv-text-2); font-size: 11px; }
.qv-lab1d-mean line { stroke: var(--qv-text); stroke-width: 1; }
```

- [ ] **Step 4: Register the new modules in the coverage manifest (both lists, sorted)**

Run (from the worktree root):

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && node -e "const fs=require('fs');const p='web/coverage-scope.json';const s=JSON.parse(fs.readFileSync(p,'utf8'));const add=['src/components/lab1d/DensityView.tsx'];for(const k of ['coverageGated','pragmaScanned']){s[k]=[...new Set([...s[k],...add])].sort()}fs.writeFileSync(p,JSON.stringify(s,null,2)+'\n');console.log(s.coverageGated.length, s.pragmaScanned.length)"
```

Expected output: `74 76` (the `coverageGated` and `pragmaScanned` lengths).

- [ ] **Step 5: Run the task's specs and watch them pass**

Run:

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && cd web && npm exec --no -- vitest run src/components/lab1d/DensityView.test.tsx
```

Expected: `Test Files  1 passed (1)` and `Tests  9 passed (9)`.

- [ ] **Step 6: Run the gates**

Run (from the worktree root):

```bash
set -o pipefail && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run test 2>&1 | tail -4
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run typecheck
```

Expected: the test run ends with

```text
assert-no-skips: 1654 tests in 74 spec files, all passed, 0 skipped, 0 todo.
assert-coverage-scope: this run RESOLVED the coverage config coverage-scope.json carries (provider v8, no custom provider module), captured from vitest's own resolved config by globalSetup.
assert-coverage-scope: the report lists 74 module(s), exactly matching coverage-scope.json.
assert-coverage-scope: all 74 meet the per-file thresholds (statements 90%, branches 85%, functions 90%, lines 90%), recomputed from the report this run wrote (not observed while instrumenting).
```

and `typecheck` prints nothing after its `> tsc -b --pretty false` banner and exits 0.

- [ ] **Step 7: Commit**

```bash
git add web/coverage-scope.json \
  web/src/components/lab1d/DensityView.test.tsx \
  web/src/components/lab1d/DensityView.tsx \
  web/src/lab.css
git commit -F - <<'MSG'
feat(web): 1D evolution density view on a fixed range with the energy axis

Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo
MSG
```


---

### Task C9: `Lab1dStage`: measuring stage, headline chips, view dispatch, geometry at seven viewports

Complexity: judgment

The contract's `Lab1dStage`: `div.qv-lab1d-stage[data-lab1d-stage][data-view][data-scene-ready]` (never `data-chrome`) measures itself with a ResizeObserver (one `getBoundingClientRect` when there is none) and draws `StageSvg` with the measured box as viewBox — no fixed aspect ratio (spec §4.4 可绘区). `data-scene-ready` holds `model.identity` only when a `ready` model is drawn at a real size, else ''; a `loading` status over a model dims it (`data-stale`, spec §4.4 旧帧变暗). The svg is `role="img"`, `focusable="false"`, no tab stop, `aria-describedby` = `describedBy`, and its `<desc>` does not depend on the frame (spec §4.4: not re-announced per frame). Headline chips carry `[data-headline=<id>]` and `data-value=String(value)`. The body dispatches to C7/C8 views and to C4–C6 plots, says so when a stationary experiment has no ladder or no ledger, and says 「可绘区太小…」 when the body is under 120 × 60 px. The geometry spec renders every view of each of the six fixtures at the seven spec §7 viewports with every overlay on, parses the markup with DOMParser and asserts that every rect, line, circle, path M/L point and text extent outside a clip group lies inside `plotRect`.

**Files:**
- Create: `web/src/components/lab1d/Lab1dStage.tsx`
- Modify: `web/src/lab.css`
- Modify: `web/coverage-scope.json`
- Test: `web/src/components/lab1d/Lab1dStage.test.tsx`

**Interfaces:**
- Consumes: From C2: `clampFrame`, `headlinesFor`, `plotRect`, `resolveView`, `VIEW_LABELS`, `Insets`, `Lab1dModel`, `Rect`, fixtures. From C3: `layoutStage`, `PAD`, `STAGE_FONT_SIZE`, `truncateText`, `textWidth` (spec), `HeadlineLayout`, `WarningStrip`. From C4: `SeriesPlot`, `diagnosticsPlot`, `observablePlot`. From C5: `ConvergencePlot`. From C6: `BudgetPlot`. From C7: `LevelsView`, `StateView`. From C8: `DensityView`.
- Produces: `Lab1dStageProps` (contract props exactly: `{ model: Lab1dModel | null; view: string; overlays: readonly string[]; level: number; frame: number; insets: Insets; onSelectLevel(level: number): void; status: 'loading' | 'ready' | 'error'; describedBy?: string }`); `Lab1dStage(props)`; `StageSvgProps` (the same minus `status`, plus `model: Lab1dModel`, `width`, `height`); `StageSvg(props)`; `stageDescription(model, view): string`; `MIN_BODY = {width: 120, height: 60}`.

- [ ] **Step 1: Write the failing test**

File: `web/src/components/lab1d/Lab1dStage.test.tsx`

```tsx
/** @vitest-environment jsdom */
import { act, createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { afterEach, describe, expect, it, vi } from 'vitest'

import {
  barrierModel,
  freePacketModel,
  infiniteWellModel,
  oscillatorModel,
  ringModel,
  ringPacketModel,
  STAGE_VIEWPORTS,
} from '../../test/lab1dFixtures'
import { mount } from '../../test/mount'
import { Lab1dStage, stageDescription, StageSvg, type StageSvgProps } from './Lab1dStage'
import { plotRect, type Insets, type Lab1dModel, type Rect } from './model'
import { textWidth } from './stageLayout'

/** Run `body` in act with React's act flag on (the pattern of Inspector.test.tsx and rows.test.tsx). */
async function interact(body: () => void | Promise<void>): Promise<void> {
  const scope = globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }
  const had = 'IS_REACT_ACT_ENVIRONMENT' in scope
  const previous = scope.IS_REACT_ACT_ENVIRONMENT
  scope.IS_REACT_ACT_ENVIRONMENT = true
  try {
    await act(async () => {
      await body()
    })
  } finally {
    if (had) scope.IS_REACT_ACT_ENVIRONMENT = previous
    else delete scope.IS_REACT_ACT_ENVIRONMENT
  }
}

const NO_INSETS: Insets = { top: 0, right: 0, bottom: 0, left: 0 }

const MODELS: readonly (() => Lab1dModel)[] = [
  infiniteWellModel,
  oscillatorModel,
  ringModel,
  freePacketModel,
  barrierModel,
  ringPacketModel,
]

const VIEWS: Readonly<Record<Lab1dModel['kind'], readonly string[]>> = {
  stationary: ['levels', 'state', 'convergence', 'budget'],
  evolution: ['density', 'observable', 'diagnostics'],
}

function svgMarkup(props: Partial<StageSvgProps> & Pick<StageSvgProps, 'model' | 'width' | 'height'>): string {
  return renderToStaticMarkup(
    createElement(StageSvg, {
      view: props.model.kind === 'stationary' ? 'levels' : 'density',
      overlays: [],
      level: 0,
      frame: 0,
      insets: NO_INSETS,
      onSelectLevel: () => {},
      ...props,
    }),
  )
}

function parse(markup: string): SVGSVGElement {
  return new DOMParser().parseFromString(markup, 'image/svg+xml').documentElement as unknown as SVGSVGElement
}

const numberAttribute = (element: Element, name: string): number => Number(element.getAttribute(name) ?? 'NaN')

/** The font size the stylesheet gives a text, as an upper bound for its width. */
function fontSize(element: Element): number {
  if (element.closest('.qv-lab1d-warning, .qv-lab1d-headline') !== null) return 12
  const text = element.closest('text')
  const named = ['qv-lab1d-region', 'qv-lab1d-level-label', 'qv-lab1d-level-value', 'qv-lab1d-energy-label']
  return named.some((name) => text?.classList.contains(name)) ? 11 : 10
}

/**
 * Everything drawn outside a clip group must sit inside `plot`: rect corners,
 * line ends, circle centres, path M/L points, and each text's anchored extent
 * (its baseline minus a 9 px ascent at the top).
 */
function strays(svg: Element, plot: Rect): string[] {
  const inside = (x: number, y: number): boolean =>
    x >= plot.x - 0.5 && x <= plot.x + plot.width + 0.5 && y >= plot.y - 0.5 && y <= plot.y + plot.height + 0.5
  const problems: string[] = []
  const check = (element: Element, points: readonly [number, number][]): void => {
    for (const [x, y] of points) {
      if (!inside(x, y)) problems.push(`${element.tagName} ${element.outerHTML.slice(0, 120)} at ${x},${y}`)
    }
  }
  for (const element of svg.querySelectorAll('rect, line, circle, path, text, tspan')) {
    if (element.closest('defs, [clip-path], title, desc') !== null) continue
    const tag = element.tagName
    if (tag === 'rect') {
      const [x, y] = [numberAttribute(element, 'x'), numberAttribute(element, 'y')]
      check(element, [[x, y], [x + numberAttribute(element, 'width'), y + numberAttribute(element, 'height')]])
    } else if (tag === 'line') {
      check(element, [
        [numberAttribute(element, 'x1'), numberAttribute(element, 'y1')],
        [numberAttribute(element, 'x2'), numberAttribute(element, 'y2')],
      ])
    } else if (tag === 'circle') {
      check(element, [[numberAttribute(element, 'cx'), numberAttribute(element, 'cy')]])
    } else if (tag === 'path') {
      const d = element.getAttribute('d') ?? ''
      const points = [...d.matchAll(/[ML](-?[\d.]+),(-?[\d.]+)/g)].map((match): [number, number] => [Number(match[1]), Number(match[2])])
      check(element, points)
    } else if (element.getAttribute('x') !== null && element.children.length === 0) {
      const x = numberAttribute(element, 'x')
      const y = numberAttribute(element, 'y')
      const width = textWidth(element.textContent ?? '', fontSize(element))
      const anchor = element.getAttribute('text-anchor') ?? element.closest('text')?.getAttribute('text-anchor') ?? 'start'
      const left = anchor === 'end' ? x - width : anchor === 'middle' ? x - width / 2 : x
      check(element, [[left, y - 9], [left + width, y]])
    }
  }
  return problems
}

describe('StageSvg geometry: everything lands inside plotRect at every spec §7 viewport', () => {
  for (const viewport of STAGE_VIEWPORTS) {
    it(`at ${viewport.name}`, () => {
      const plot = plotRect(viewport.width, viewport.height, viewport.insets)
      for (const build of MODELS) {
        const model = build()
        for (const view of VIEWS[model.kind]) {
          const markup = svgMarkup({
            model,
            view,
            width: viewport.width,
            height: viewport.height,
            insets: viewport.insets,
            level: 1,
            frame: 60,
            overlays: ['ref', 'grid', 'turning', 'forbidden', 'point', 're', 'im', 'mean'],
          })
          expect(markup, `${model.title} ${view}`).not.toMatch(/NaN|Infinity/)
          expect(strays(parse(markup), plot), `${model.title} ${view} @ ${viewport.name}`).toEqual([])
        }
      }
    })
  }
})

describe('StageSvg content', () => {
  const size = { width: 1600, height: 900, insets: { top: 64, right: 392, bottom: 160, left: 352 } }

  it('uses the measured box as viewBox and is a non-focusable img described by the summary table', () => {
    const markup = svgMarkup({ model: infiniteWellModel(), ...size, describedBy: 'lab1d-summary' })
    expect(markup).toContain('viewBox="0 0 1600 900"')
    expect(markup).toContain('role="img"')
    expect(markup).toContain('focusable="false"')
    expect(markup).not.toContain('tabindex')
    expect(markup).toContain('aria-describedby="lab1d-summary"')
    expect(markup).toContain('一维 · 无限深势阱 · 能级 · 7 个能级。')
  })

  it('draws the headline chips with their ids and raw values', () => {
    const well = infiniteWellModel()
    const markup = svgMarkup({ model: well, ...size, level: 6 })
    expect(markup).toContain(`data-headline="energy" data-value="${String(well.levels[6].energy)}"`)
    expect(markup).toContain('E = 30.7821 Ha（解析解 60.4513）')
    const packet = freePacketModel()
    const observable = svgMarkup({ model: packet, ...size, view: 'observable' })
    expect(observable).toContain('⟨x⟩ = 33.0414 bohr（解析解 38.0000） · 截至 t = 12.00 ħ/Eₕ')
  })

  it('shows the warning strip on the stage, verbatim, only when there is something to say', () => {
    const packet = freePacketModel()
    const markup = svgMarkup({ model: packet, ...size })
    expect(markup).toContain('data-lab1d-warning=""')
    expect(markup.replaceAll('&gt;', '>')).toContain(packet.warnings[1].text)
    expect(svgMarkup({ model: barrierModel(), ...size })).not.toContain('data-lab1d-warning')
  })

  it('draws the convergence, budget, observable and diagnostics views on the stage', () => {
    expect(svgMarkup({ model: infiniteWellModel(), ...size, view: 'convergence' })).toContain('data-slope-reference')
    expect(svgMarkup({ model: oscillatorModel(), ...size, view: 'budget' })).toContain('data-bar="box"')
    expect(svgMarkup({ model: infiniteWellModel(), ...size, view: 'budget' })).toContain('此实验没有计算盒壁，没有误差账本')
    expect(svgMarkup({ model: ringModel(), ...size, view: 'convergence' })).toContain('此实验没有收敛阶梯')
    expect(svgMarkup({ model: barrierModel(), ...size, view: 'observable' })).toContain('data-series="flux_right"')
    expect(svgMarkup({ model: freePacketModel(), ...size, view: 'diagnostics', frame: 99 })).toContain('data-frame-cursor="99"')
  })

  it('says so instead of squeezing a view into a body too small for its axes', () => {
    const markup = svgMarkup({ model: freePacketModel(), width: 400, height: 150, insets: NO_INSETS })
    expect(markup).toContain('可绘区太小')
    expect(markup).not.toContain('data-stage-view')
  })

  it('falls back to the default view for a view the model kind does not have', () => {
    expect(svgMarkup({ model: infiniteWellModel(), ...size, view: 'density' })).toContain('data-stage-view="levels"')
    expect(svgMarkup({ model: freePacketModel(), ...size, view: 'budget' })).toContain('data-stage-view="density"')
    expect(stageDescription(freePacketModel(), 'mystery')).toContain('mystery · 121 帧，每帧 20 步')
  })
})

/** A ResizeObserver stand-in the spec can fire by hand. */
class FakeResizeObserver {
  static instances: FakeResizeObserver[] = []
  observed: Element[] = []
  disconnected = false
  constructor(private readonly callback: ResizeObserverCallback) {
    FakeResizeObserver.instances.push(this)
  }
  observe(element: Element): void {
    this.observed.push(element)
  }
  unobserve(): void {}
  disconnect(): void {
    this.disconnected = true
  }
  resize(width: number, height: number): void {
    this.callback([{ contentRect: { width, height } } as ResizeObserverEntry], this as unknown as ResizeObserver)
  }
}

describe('Lab1dStage (measuring shell)', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
    FakeResizeObserver.instances = []
  })

  const props = {
    view: 'levels',
    overlays: [] as readonly string[],
    level: 0,
    frame: 0,
    insets: NO_INSETS,
    onSelectLevel: () => {},
  }

  it('draws nothing and is not ready until it has a size; then marks the identity ready', async () => {
    vi.stubGlobal('ResizeObserver', FakeResizeObserver)
    const model = infiniteWellModel()
    const tree = await mount(createElement(Lab1dStage, { ...props, model, status: 'ready' }))
    const root = tree.container.querySelector('[data-lab1d-stage]')!
    expect(root.getAttribute('data-scene-ready')).toBe('')
    expect(root.querySelector('svg')).toBeNull()
    expect(root.hasAttribute('data-chrome')).toBe(false)
    await interact(() => FakeResizeObserver.instances[0].resize(800, 600))
    expect(root.getAttribute('data-scene-ready')).toBe(model.identity)
    expect(root.getAttribute('data-view')).toBe('levels')
    expect(root.querySelector('svg')?.getAttribute('viewBox')).toBe('0 0 800 600')
    await tree.unmount()
    expect(FakeResizeObserver.instances[0].disconnected).toBe(true)
  })

  it('is not ready while loading, dims the stale picture, and says when there is nothing to show', async () => {
    vi.stubGlobal('ResizeObserver', FakeResizeObserver)
    const model = freePacketModel()
    const tree = await mount(createElement(Lab1dStage, { ...props, view: 'density', model, status: 'loading' }))
    await interact(() => FakeResizeObserver.instances[0].resize(800, 600))
    const root = tree.container.querySelector('[data-lab1d-stage]')!
    expect(root.getAttribute('data-scene-ready')).toBe('')
    expect(root.getAttribute('data-stale')).toBe('true')
    await tree.update(createElement(Lab1dStage, { ...props, view: 'density', model: null, status: 'error' }))
    expect(root.textContent).toContain('一维数据载入失败')
    expect(root.getAttribute('data-view')).toBe('density')
    await tree.unmount()
  })

  it('selects a level from a pointer click on its hit band', async () => {
    vi.stubGlobal('ResizeObserver', FakeResizeObserver)
    const onSelectLevel = vi.fn()
    const tree = await mount(createElement(Lab1dStage, { ...props, model: infiniteWellModel(), status: 'ready', onSelectLevel }))
    await interact(() => FakeResizeObserver.instances[0].resize(1200, 800))
    await interact(() => {
      tree.container.querySelector<SVGRectElement>('[data-level="4"]')!.dispatchEvent(new MouseEvent('click', { bubbles: true }))
    })
    expect(onSelectLevel).toHaveBeenCalledWith(4)
    await tree.unmount()
  })

  it('works without ResizeObserver (a one-off measurement), leaving the stage undrawn in a zero box', async () => {
    const tree = await mount(createElement(Lab1dStage, { ...props, model: infiniteWellModel(), status: 'ready' }))
    expect(tree.container.querySelector('svg')).toBeNull()
    await tree.unmount()
  })
})
```

- [ ] **Step 2: Run it and watch it fail**

Run:

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && cd web && npm exec --no -- vitest run src/components/lab1d/Lab1dStage.test.tsx
```

Expected: FAIL, because the module under test does not exist yet (vitest words it `Cannot find module …` in the node environment and `Failed to resolve import …` under jsdom). The reference run printed:

```text
Error: Failed to resolve import "./Lab1dStage" from "src/components/lab1d/Lab1dStage.test.tsx". Does the file exist?
Test Files  1 failed (1)
Tests  no tests
```

- [ ] **Step 3: Implement**

File: `web/src/components/lab1d/Lab1dStage.tsx`

```tsx
import { useId, useLayoutEffect, useRef, useState } from 'react'

import { SeriesPlot } from '../charts/SeriesChart'
import { BudgetPlot } from './BudgetChart'
import { ConvergencePlot } from './ConvergenceChart'
import { DensityView } from './DensityView'
import { diagnosticsPlot, observablePlot } from './evolutionPlots'
import {
  clampFrame,
  headlinesFor,
  plotRect,
  resolveView,
  VIEW_LABELS,
  type Insets,
  type Lab1dModel,
  type Rect,
} from './model'
import { layoutStage, PAD, STAGE_FONT_SIZE, truncateText, type HeadlineLayout } from './stageLayout'
import { LevelsView, StateView } from './StationaryViews'
import { WarningStrip } from './WarningStrip'

export interface Lab1dStageProps {
  model: Lab1dModel | null
  view: string
  overlays: readonly string[]
  level: number
  frame: number
  insets: Insets
  onSelectLevel(level: number): void
  status: 'loading' | 'ready' | 'error'
  describedBy?: string
}

/** The accessible description. Frame-independent on purpose: it is not re-announced 12 times a second. */
export function stageDescription(model: Lab1dModel, view: string): string {
  const shape =
    model.kind === 'stationary'
      ? `${model.levels.length} 个能级`
      : `${model.times.length} 帧，每帧 ${model.stepsPerFrame} 步`
  return `一维 · ${model.title} · ${VIEW_LABELS[view] ?? view} · ${shape}。各数值与参照见科学详情“图表”页的数据表。`
}

function HeadlineChips({ chips }: { chips: readonly HeadlineLayout[] }) {
  return (
    <g className="qv-lab1d-headlines">
      {chips.map((chip) => (
        <g
          key={chip.metric.id}
          className="qv-lab1d-headline"
          data-headline={chip.metric.id}
          data-value={String(chip.metric.value)}
          data-box="headline"
        >
          <rect x={chip.box.x} y={chip.box.y} width={chip.box.width} height={chip.box.height} rx={11} />
          <text x={chip.box.x + PAD} y={chip.box.y + STAGE_FONT_SIZE + 3}>
            {chip.text}
          </text>
        </g>
      ))}
    </g>
  )
}

/** Below this the body cannot hold a view with its axes: the stage says so instead. */
export const MIN_BODY = { width: 120, height: 60 } as const

function Unavailable({ rect, text }: { rect: Rect; text: string }) {
  return rect.height < 14 ? null : (
    <text className="qv-lab1d-note" data-box="body" data-view-unavailable="" x={rect.x + 8} y={rect.y + 12}>
      {truncateText(text, Math.max(0, rect.width - 16), 10)}
    </text>
  )
}

function StageBody({
  model,
  view,
  overlays,
  level,
  frame,
  rect,
  onSelectLevel,
}: {
  model: Lab1dModel
  view: string
  overlays: readonly string[]
  level: number
  frame: number
  rect: Rect
  onSelectLevel: (level: number) => void
}) {
  if (model.kind === 'stationary') {
    if (view === 'state') return <StateView model={model} level={level} overlays={overlays} rect={rect} onSelectLevel={onSelectLevel} />
    if (view === 'convergence') {
      return model.convergence === null ? (
        <Unavailable rect={rect} text="此实验没有收敛阶梯" />
      ) : (
        <ConvergencePlot rect={rect} model={model.convergence} level={level} showPoint={overlays.includes('point')} />
      )
    }
    if (view === 'budget') {
      return model.budget === null ? (
        <Unavailable rect={rect} text="此实验没有计算盒壁，没有误差账本" />
      ) : (
        <BudgetPlot rect={rect} model={model.budget} level={level} />
      )
    }
    return <LevelsView model={model} level={level} overlays={overlays} rect={rect} onSelectLevel={onSelectLevel} />
  }
  const shown = clampFrame(model, frame)
  if (view === 'observable') {
    return <SeriesPlot rect={rect} times={model.times} frame={shown} {...observablePlot(model)} />
  }
  if (view === 'diagnostics') {
    return <SeriesPlot rect={rect} times={model.times} frame={shown} showMax {...diagnosticsPlot(model)} />
  }
  return <DensityView model={model} frame={shown} overlays={overlays} rect={rect} />
}

export interface StageSvgProps extends Omit<Lab1dStageProps, 'model' | 'status'> {
  model: Lab1dModel
  width: number
  height: number
}

/**
 * The drawing at a given pixel size: viewBox = the measured box, so nothing
 * is letterboxed, and everything lands inside plotRect (spec §4.4 可绘区).
 * Exported for the geometry tests, which render it at the spec §7 viewports.
 */
export function StageSvg({ model, view, overlays, level, frame, insets, onSelectLevel, describedBy, width, height }: StageSvgProps) {
  const ids = useId()
  const shownView = resolveView(model, view)
  const plot = plotRect(width, height, insets)
  const layout = layoutStage(model, plot, headlinesFor(model, shownView, level, frame))
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      viewBox={`0 0 ${width} ${height}`}
      width={width}
      height={height}
      role="img"
      focusable="false"
      aria-labelledby={`${ids}-title ${ids}-desc`}
      aria-describedby={describedBy}
    >
      <title id={`${ids}-title`}>{`${model.title} · ${VIEW_LABELS[shownView] ?? shownView}`}</title>
      <desc id={`${ids}-desc`}>{stageDescription(model, shownView)}</desc>
      {layout.body.width >= MIN_BODY.width && layout.body.height >= MIN_BODY.height ? (
        <StageBody
          model={model}
          view={shownView}
          overlays={overlays}
          level={level}
          frame={frame}
          rect={layout.body}
          onSelectLevel={onSelectLevel}
        />
      ) : (
        <Unavailable rect={layout.body} text="可绘区太小：放大窗口或收起面板后显示图" />
      )}
      <WarningStrip layout={layout.warning} />
      <HeadlineChips chips={layout.headlines} />
    </svg>
  )
}

/**
 * The 1D stage (contract "C produces"): measures its own pixel box with a
 * ResizeObserver and draws StageSvg in it. `data-scene-ready` holds the
 * model identity once a ready model is drawn at a real size, else ''. It is
 * never chrome: no data-chrome, no tab stop; levels are chosen by pointer
 * here and by keyboard in the level list.
 */
export function Lab1dStage({ model, view, overlays, level, frame, insets, onSelectLevel, status, describedBy }: Lab1dStageProps) {
  const root = useRef<HTMLDivElement | null>(null)
  const [size, setSize] = useState({ width: 0, height: 0 })
  useLayoutEffect(() => {
    const node = root.current
    if (node === null) return undefined
    const measure = (width: number, height: number): void => {
      const next = { width: Math.round(width), height: Math.round(height) }
      setSize((current) => (current.width === next.width && current.height === next.height ? current : next))
    }
    const box = node.getBoundingClientRect()
    measure(box.width, box.height)
    if (typeof ResizeObserver === 'undefined') return undefined
    const observer = new ResizeObserver((entries) => {
      const rect = entries[entries.length - 1]?.contentRect
      if (rect !== undefined) measure(rect.width, rect.height)
    })
    observer.observe(node)
    return () => observer.disconnect()
  }, [])
  const drawn = model !== null && size.width > 0 && size.height > 0
  return (
    <div
      ref={root}
      className="qv-lab1d-stage"
      data-lab1d-stage=""
      data-view={model === null ? view : resolveView(model, view)}
      data-scene-ready={drawn && status === 'ready' ? model.identity : ''}
      data-stale={model !== null && status === 'loading' ? 'true' : undefined}
    >
      {drawn ? (
        <StageSvg
          model={model}
          view={view}
          overlays={overlays}
          level={level}
          frame={frame}
          insets={insets}
          onSelectLevel={onSelectLevel}
          describedBy={describedBy}
          width={size.width}
          height={size.height}
        />
      ) : null}
      {model === null && status === 'error' ? <p className="qv-lab1d-stage-empty">一维数据载入失败</p> : null}
    </div>
  )
}
```

Append to the end of `web/src/lab.css`:

```css

/* ---- 1D lab: the stage (inside .qv-stage; never chrome) ---- */
.qv-lab1d-stage { position: absolute; inset: 0; }
.qv-lab1d-stage > svg { display: block; width: 100%; height: 100%; font-family: var(--qv-font); }
.qv-lab1d-stage[data-stale="true"] > svg { opacity: .45; }
.qv-lab1d-stage-empty { position: absolute; top: 50%; left: 50%; color: var(--qv-text-2); font-size: 13px; transform: translate(-50%, -50%); }
.qv-lab1d-headline rect { fill: var(--qv-glass-strong); stroke: var(--qv-border); stroke-width: 1; }
.qv-lab1d-headline text { fill: var(--qv-text); font-size: 12px; }
```

- [ ] **Step 4: Register the new modules in the coverage manifest (both lists, sorted)**

Run (from the worktree root):

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && node -e "const fs=require('fs');const p='web/coverage-scope.json';const s=JSON.parse(fs.readFileSync(p,'utf8'));const add=['src/components/lab1d/Lab1dStage.tsx'];for(const k of ['coverageGated','pragmaScanned']){s[k]=[...new Set([...s[k],...add])].sort()}fs.writeFileSync(p,JSON.stringify(s,null,2)+'\n');console.log(s.coverageGated.length, s.pragmaScanned.length)"
```

Expected output: `75 77` (the `coverageGated` and `pragmaScanned` lengths).

- [ ] **Step 5: Run the task's specs and watch them pass**

Run:

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && cd web && npm exec --no -- vitest run src/components/lab1d/Lab1dStage.test.tsx
```

Expected: `Test Files  1 passed (1)` and `Tests  17 passed (17)`.

- [ ] **Step 6: Run the gates**

Run (from the worktree root):

```bash
set -o pipefail && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run test 2>&1 | tail -4
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run typecheck
```

Expected: the test run ends with

```text
assert-no-skips: 1671 tests in 75 spec files, all passed, 0 skipped, 0 todo.
assert-coverage-scope: this run RESOLVED the coverage config coverage-scope.json carries (provider v8, no custom provider module), captured from vitest's own resolved config by globalSetup.
assert-coverage-scope: the report lists 75 module(s), exactly matching coverage-scope.json.
assert-coverage-scope: all 75 meet the per-file thresholds (statements 90%, branches 85%, functions 90%, lines 90%), recomputed from the report this run wrote (not observed while instrumenting).
```

and `typecheck` prints nothing after its `> tsc -b --pretty false` banner and exits 0.

- [ ] **Step 7: Commit**

```bash
git add web/coverage-scope.json \
  web/src/components/lab1d/Lab1dStage.test.tsx \
  web/src/components/lab1d/Lab1dStage.tsx \
  web/src/lab.css
git commit -F - <<'MSG'
feat(web): 1D stage that measures itself and keeps every mark inside the drawable area

Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo
MSG
```


---

### Task C10: Trust card

Complexity: mechanical

Spec §4.4 详情面板 概览 「可信度」: one row per server check `[data-metric=<id>][data-state=<state>]` with value, threshold and the server's verdict word (通过 / 警告 / 错误 / 信息 — the verdicts are the server's, D14), then every warning and the deliberate-demo note in full, verbatim. The stage's warning strip ends in 「另有 n 条（见可信度卡片）」: this is that card.

**Files:**
- Create: `web/src/components/lab1d/TrustCard.tsx`
- Modify: `web/src/lab.css`
- Modify: `web/coverage-scope.json`
- Test: `web/src/components/lab1d/TrustCard.test.tsx`

**Interfaces:**
- Consumes: From C2: `formatMetricValue`, `unitLabel`, `MetricModel`, `MetricState`, `WarningModel`, fixtures.
- Produces: `TrustCardProps {trust, warnings, deliberateDemo}`; `TrustCard(props)` → `section.qv-trust[data-trust]` with `li.qv-trust-row[data-metric][data-state]`, `.warning-card[data-warning]`, `.warning-card[data-deliberate-demo]`.

- [ ] **Step 1: Write the failing test**

File: `web/src/components/lab1d/TrustCard.test.tsx`

```tsx
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'

import { barrierModel, freePacketModel } from '../../test/lab1dFixtures'
import { TrustCard } from './TrustCard'

const render = (model: ReturnType<typeof freePacketModel>): string =>
  renderToStaticMarkup(
    createElement(TrustCard, { trust: model.trust, warnings: model.warnings, deliberateDemo: model.deliberateDemo }),
  ).replaceAll('&gt;', '>')

describe('TrustCard', () => {
  it('has one row per check with its value, threshold and the server verdict word', () => {
    const markup = render(freePacketModel())
    expect(markup.match(/data-metric="/g)).toHaveLength(6)
    expect(markup).toContain(
      '<li class="qv-trust-row" data-metric="norm" data-state="ok"><span class="qv-trust-label">|N − 1|</span><span class="qv-trust-value">4.300e-15</span><span class="qv-trust-threshold">阈值 1.000e-10</span><span class="qv-trust-state">通过</span></li>',
    )
    expect(markup).toContain('data-metric="edge" data-state="warn"')
    expect(markup).toContain('<span class="qv-trust-state">警告</span>')
  })

  it('lists every warning and the deliberate-demo note verbatim', () => {
    const model = freePacketModel()
    const markup = render(model)
    for (const warning of model.warnings) expect(markup).toContain(`data-warning="${warning.id}"`)
    for (const warning of model.warnings) expect(markup).toContain(`<span>${warning.text}</span>`)
    expect(markup).toContain(`<strong>故意演示</strong> ${model.deliberateDemo!.note}`)
  })

  it('shows no warning cards for a clean run, the error and info words, and a dash for no threshold', () => {
    const model = barrierModel()
    const trust = [
      { ...model.trust[0], state: 'error' as const },
      { ...model.trust[1], state: 'info' as const, threshold: null, unit: 'hartree' },
    ]
    const markup = renderToStaticMarkup(createElement(TrustCard, { trust, warnings: [], deliberateDemo: null }))
    expect(markup).not.toContain('warning-card')
    expect(markup).toContain('<span class="qv-trust-state">错误</span>')
    expect(markup).toContain('<span class="qv-trust-state">信息</span>')
    expect(markup).toContain('<span class="qv-trust-value">2.200e-14 Ha</span><span class="qv-trust-threshold">—</span>')
  })

  it('says so when there are no checks', () => {
    expect(renderToStaticMarkup(createElement(TrustCard, { trust: [], warnings: [], deliberateDemo: null }))).toContain(
      '没有可信度检查。',
    )
  })
})
```

- [ ] **Step 2: Run it and watch it fail**

Run:

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && cd web && npm exec --no -- vitest run src/components/lab1d/TrustCard.test.tsx
```

Expected: FAIL, because the module under test does not exist yet (vitest words it `Cannot find module …` in the node environment and `Failed to resolve import …` under jsdom). The reference run printed:

```text
Error: Cannot find module './TrustCard' imported from '<worktree>/web/src/components/lab1d/TrustCard.test.tsx'
Test Files  1 failed (1)
Tests  no tests
```

- [ ] **Step 3: Implement**

File: `web/src/components/lab1d/TrustCard.tsx`

```tsx
import { AlertTriangle, Info } from 'lucide-react'

import { formatMetricValue, unitLabel, type MetricModel, type MetricState, type WarningModel } from './model'

const STATE_LABELS: Readonly<Record<MetricState, string>> = {
  ok: '通过',
  warn: '警告',
  error: '错误',
  info: '信息',
}

export interface TrustCardProps {
  trust: readonly MetricModel[]
  warnings: readonly WarningModel[]
  deliberateDemo: { warningIds: readonly string[]; note: string } | null
}

/**
 * The 可信度 card (spec §4.4 详情面板): one row per server check with its
 * value, threshold and verdict word — the verdicts are the server's (D14),
 * shown verbatim — then every warning and the deliberate-demo note in full,
 * which is where the stage's 「另有 n 条」 points.
 */
export function TrustCard({ trust, warnings, deliberateDemo }: TrustCardProps) {
  return (
    <section className="qv-trust" data-trust="" aria-label="可信度">
      <h3 className="qv-trust-title">可信度</h3>
      {trust.length === 0 ? (
        <p className="inspector-empty">没有可信度检查。</p>
      ) : (
        <ul className="qv-trust-list">
          {trust.map((metric) => {
            const unit = unitLabel(metric.unit)
            return (
              <li key={metric.id} className="qv-trust-row" data-metric={metric.id} data-state={metric.state}>
                <span className="qv-trust-label">{metric.label}</span>
                <span className="qv-trust-value">{`${formatMetricValue(metric.value)}${unit === '' ? '' : ` ${unit}`}`}</span>
                <span className="qv-trust-threshold">
                  {metric.threshold === null ? '—' : `阈值 ${formatMetricValue(metric.threshold)}`}
                </span>
                <span className="qv-trust-state">{STATE_LABELS[metric.state]}</span>
              </li>
            )
          })}
        </ul>
      )}
      {warnings.map((warning) => (
        <div key={warning.id} className="warning-card" data-warning={warning.id}>
          <AlertTriangle size={16} aria-hidden="true" />
          <span>{warning.text}</span>
        </div>
      ))}
      {deliberateDemo === null ? null : (
        <div className="warning-card" data-deliberate-demo="">
          <Info size={16} aria-hidden="true" />
          <span>
            <strong>故意演示</strong> {deliberateDemo.note}
          </span>
        </div>
      )}
    </section>
  )
}
```

Append to the end of `web/src/lab.css`:

```css

/* ---- 1D lab: trust card ---- */
.qv-trust { display: grid; gap: 6px; margin-top: 12px; }
.qv-trust-title { font-size: 13px; font-weight: 500; }
.qv-trust-list { display: grid; gap: 4px; margin: 0; padding: 0; list-style: none; }
.qv-trust-row { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 2px 8px; padding: 8px 10px; border-radius: 12px; background: var(--qv-band); font-size: 12px; }
.qv-trust-label { color: var(--qv-text-2); }
.qv-trust-value { text-align: right; }
.qv-trust-threshold { color: var(--qv-text-3); }
.qv-trust-state { justify-self: end; font-weight: 500; }
.qv-trust-row[data-state="ok"] .qv-trust-state { color: var(--qv-ok); }
.qv-trust-row[data-state="warn"] .qv-trust-state { color: var(--qv-warn); }
.qv-trust-row[data-state="error"] .qv-trust-state { color: var(--qv-danger); }
.qv-trust-row[data-state="info"] .qv-trust-state { color: var(--qv-text-2); }
```

- [ ] **Step 4: Register the new modules in the coverage manifest (both lists, sorted)**

Run (from the worktree root):

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && node -e "const fs=require('fs');const p='web/coverage-scope.json';const s=JSON.parse(fs.readFileSync(p,'utf8'));const add=['src/components/lab1d/TrustCard.tsx'];for(const k of ['coverageGated','pragmaScanned']){s[k]=[...new Set([...s[k],...add])].sort()}fs.writeFileSync(p,JSON.stringify(s,null,2)+'\n');console.log(s.coverageGated.length, s.pragmaScanned.length)"
```

Expected output: `76 78` (the `coverageGated` and `pragmaScanned` lengths).

- [ ] **Step 5: Run the task's specs and watch them pass**

Run:

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && cd web && npm exec --no -- vitest run src/components/lab1d/TrustCard.test.tsx
```

Expected: `Test Files  1 passed (1)` and `Tests  4 passed (4)`.

- [ ] **Step 6: Run the gates**

Run (from the worktree root):

```bash
set -o pipefail && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run test 2>&1 | tail -4
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run typecheck
```

Expected: the test run ends with

```text
assert-no-skips: 1675 tests in 76 spec files, all passed, 0 skipped, 0 todo.
assert-coverage-scope: this run RESOLVED the coverage config coverage-scope.json carries (provider v8, no custom provider module), captured from vitest's own resolved config by globalSetup.
assert-coverage-scope: the report lists 76 module(s), exactly matching coverage-scope.json.
assert-coverage-scope: all 76 meet the per-file thresholds (statements 90%, branches 85%, functions 90%, lines 90%), recomputed from the report this run wrote (not observed while instrumenting).
```

and `typecheck` prints nothing after its `> tsc -b --pretty false` banner and exits 0.

- [ ] **Step 7: Commit**

```bash
git add web/coverage-scope.json \
  web/src/components/lab1d/TrustCard.test.tsx \
  web/src/components/lab1d/TrustCard.tsx \
  web/src/lab.css
git commit -F - <<'MSG'
feat(web): 1D trust card with the server verdicts and every warning

Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo
MSG
```


---

### Task C11: Level list (keyboard `listbox`)

Complexity: mechanical

Spec §4.4 键盘 and UX-6: the stage svg is `role=img` and never focusable, so levels are chosen from the keyboard in an HTML `role="listbox"` in the 参数 group: highest energy on top, ↑ to the next higher level, ↓ to the next lower, Home / End to the ends, `aria-activedescendant` on the selected option, options `[data-level-option=<k>]` with the energy and 「盒」 / 「盒态」 tags. A degenerate pair keeps catalogue order. It writes the same `level` as the stage's pointer hit bands.

**Files:**
- Create: `web/src/components/lab1d/LevelList.tsx`
- Modify: `web/src/lab.css`
- Modify: `web/coverage-scope.json`
- Test: `web/src/components/lab1d/LevelList.test.tsx`

**Interfaces:**
- Consumes: From C2: `formatMetricValue`, `LevelModel`, fixtures. Existing: `test/mount`.
- Produces: `LevelListProps {levels, selected, onSelect(level: number): void}`; `levelOrder(levels): LevelModel[]`; `LevelList(props)` → `ul.qv-lab1d-levels[role=listbox][aria-label=能级][tabindex=0]` with `li[role=option][data-level-option]`.

- [ ] **Step 1: Write the failing test**

File: `web/src/components/lab1d/LevelList.test.tsx`

```tsx
/** @vitest-environment jsdom */
import { act, createElement } from 'react'
import { describe, expect, it, vi } from 'vitest'

import { infiniteWellModel, oscillatorModel, ringModel } from '../../test/lab1dFixtures'
import { mount } from '../../test/mount'
import { LevelList, levelOrder } from './LevelList'

/** Run `body` in act with React's act flag on (the pattern of Inspector.test.tsx and rows.test.tsx). */
async function interact(body: () => void | Promise<void>): Promise<void> {
  const scope = globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }
  const had = 'IS_REACT_ACT_ENVIRONMENT' in scope
  const previous = scope.IS_REACT_ACT_ENVIRONMENT
  scope.IS_REACT_ACT_ENVIRONMENT = true
  try {
    await act(async () => {
      await body()
    })
  } finally {
    if (had) scope.IS_REACT_ACT_ENVIRONMENT = previous
    else delete scope.IS_REACT_ACT_ENVIRONMENT
  }
}

async function press(target: Element, key: string): Promise<KeyboardEvent> {
  const event = new KeyboardEvent('keydown', { key, bubbles: true, cancelable: true })
  await interact(() => {
    target.dispatchEvent(event)
  })
  return event
}

describe('levelOrder', () => {
  it('puts the highest energy on top and keeps a degenerate pair in catalogue order', () => {
    expect(levelOrder(infiniteWellModel().levels).map((level) => level.level)).toEqual([6, 5, 4, 3, 2, 1, 0])
    expect(levelOrder(ringModel().levels).map((level) => level.level)).toEqual([5, 6, 3, 4, 1, 2, 0])
  })
})

describe('LevelList', () => {
  it('is a focusable listbox whose options name the level, its energy and its box tags', async () => {
    const tree = await mount(createElement(LevelList, { levels: oscillatorModel().levels, selected: 2, onSelect: () => {} }))
    const list = tree.container.querySelector('[role="listbox"]')!
    expect(list.getAttribute('aria-label')).toBe('能级')
    expect(list.getAttribute('tabindex')).toBe('0')
    const options = [...list.querySelectorAll('[role="option"]')]
    expect(options.map((option) => option.getAttribute('data-level-option'))).toEqual(['3', '2', '1', '0'])
    const chosen = list.querySelector('[data-level-option="2"]')!
    expect(chosen.getAttribute('aria-selected')).toBe('true')
    expect(list.getAttribute('aria-activedescendant')).toBe(chosen.id)
    expect(chosen.textContent).toBe('n = 2' + '2.4738 Ha' + '盒')
    await tree.unmount()
  })

  it('moves up to a higher level with ↑, down with ↓, and to the ends with Home / End', async () => {
    const onSelect = vi.fn()
    const levels = infiniteWellModel().levels
    const tree = await mount(createElement(LevelList, { levels, selected: 3, onSelect }))
    const list = tree.container.querySelector('[role="listbox"]')!
    expect((await press(list, 'ArrowUp')).defaultPrevented).toBe(true)
    expect(onSelect).toHaveBeenLastCalledWith(4)
    await press(list, 'ArrowDown')
    expect(onSelect).toHaveBeenLastCalledWith(2)
    await press(list, 'Home')
    expect(onSelect).toHaveBeenLastCalledWith(6)
    await press(list, 'End')
    expect(onSelect).toHaveBeenLastCalledWith(0)
    expect((await press(list, 'Tab')).defaultPrevented).toBe(false)
    expect(onSelect).toHaveBeenCalledTimes(4)
    await tree.unmount()
  })

  it('stays put at the ends and starts from the lowest level when nothing is selected', async () => {
    const onSelect = vi.fn()
    const levels = infiniteWellModel().levels
    const tree = await mount(createElement(LevelList, { levels, selected: 6, onSelect }))
    const list = tree.container.querySelector('[role="listbox"]')!
    await press(list, 'ArrowUp')
    expect(onSelect).not.toHaveBeenCalled()
    await tree.update(createElement(LevelList, { levels, selected: 42, onSelect }))
    expect(list.hasAttribute('aria-activedescendant')).toBe(false)
    await press(list, 'ArrowUp')
    expect(onSelect).toHaveBeenLastCalledWith(1)
    await tree.update(createElement(LevelList, { levels: [], selected: 0, onSelect }))
    await press(list, 'ArrowUp')
    expect(onSelect).toHaveBeenCalledTimes(1)
    await tree.unmount()
  })

  it('selects a level on click and marks a box state', async () => {
    const onSelect = vi.fn()
    const model = oscillatorModel()
    const levels = model.levels.map((level) => (level.level === 0 ? { ...level, classification: 'box' as const } : level))
    const tree = await mount(createElement(LevelList, { levels, selected: 0, onSelect }))
    const option = tree.container.querySelector('[data-level-option="1"]')!
    await interact(() => {
      option.dispatchEvent(new MouseEvent('click', { bubbles: true }))
    })
    expect(onSelect).toHaveBeenCalledWith(1)
    expect(tree.container.querySelector('[data-level-option="0"]')!.textContent).toContain('盒态')
    await tree.unmount()
  })
})
```

- [ ] **Step 2: Run it and watch it fail**

Run:

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && cd web && npm exec --no -- vitest run src/components/lab1d/LevelList.test.tsx
```

Expected: FAIL, because the module under test does not exist yet (vitest words it `Cannot find module …` in the node environment and `Failed to resolve import …` under jsdom). The reference run printed:

```text
Error: Failed to resolve import "./LevelList" from "src/components/lab1d/LevelList.test.tsx". Does the file exist?
Test Files  1 failed (1)
Tests  no tests
```

- [ ] **Step 3: Implement**

File: `web/src/components/lab1d/LevelList.tsx`

```tsx
import { useEffect, useId, type KeyboardEvent } from 'react'

import { formatMetricValue, type LevelModel } from './model'

export interface LevelListProps {
  levels: readonly LevelModel[]
  selected: number
  onSelect(level: number): void
}

/** Highest energy on top, as on an energy diagram; a degenerate pair keeps catalogue order. */
export function levelOrder(levels: readonly LevelModel[]): LevelModel[] {
  return [...levels].sort((a, b) => b.energy - a.energy || a.level - b.level)
}

/**
 * The keyboard and screen-reader way to choose a level (spec §4.4 键盘): a
 * listbox in the 参数 group, ↑ to the next higher level, ↓ to the next lower,
 * Home / End to the top / bottom. The stage's hit bands are only a pointer
 * convenience; both write the same `level`.
 */
export function LevelList({ levels, selected, onSelect }: LevelListProps) {
  const baseId = useId()
  const ordered = levelOrder(levels)
  const index = ordered.findIndex((level) => level.level === selected)
  const optionId = (level: number): string => `${baseId}-level-${level}`

  useEffect(() => {
    if (index < 0) return
    document.getElementById(optionId(selected))?.scrollIntoView?.({ block: 'nearest' })
    // optionId is derived from baseId, which is stable for the component's life.
  }, [index, selected]) // eslint-disable-line react-hooks/exhaustive-deps

  const onKeyDown = (event: KeyboardEvent<HTMLUListElement>): void => {
    if (ordered.length === 0) return
    const current = index < 0 ? ordered.length - 1 : index
    const next =
      event.key === 'ArrowUp'
        ? Math.max(0, current - 1)
        : event.key === 'ArrowDown'
          ? Math.min(ordered.length - 1, current + 1)
          : event.key === 'Home'
            ? 0
            : event.key === 'End'
              ? ordered.length - 1
              : undefined
    if (next === undefined) return
    event.preventDefault()
    if (ordered[next].level !== selected) onSelect(ordered[next].level)
  }

  return (
    <ul
      className="qv-lab1d-levels"
      role="listbox"
      aria-label="能级"
      tabIndex={0}
      aria-activedescendant={index < 0 ? undefined : optionId(selected)}
      onKeyDown={onKeyDown}
    >
      {ordered.map((level) => (
        <li
          key={level.level}
          id={optionId(level.level)}
          className="qv-lab1d-level-option"
          role="option"
          aria-selected={level.level === selected}
          data-level-option={level.level}
          onClick={() => onSelect(level.level)}
        >
          <span className="qv-lab1d-level-name">{level.label}</span>
          <span className="qv-lab1d-level-energy">{`${formatMetricValue(level.energy)} Ha`}</span>
          {level.boxFlag ? (
            <span className="qv-tag" data-tone="warn">
              盒
            </span>
          ) : null}
          {level.classification === 'box' ? <span className="qv-tag">盒态</span> : null}
        </li>
      ))}
    </ul>
  )
}
```

Append to the end of `web/src/lab.css`:

```css

/* ---- 1D lab: level list (in the 参数 group) ---- */
.qv-lab1d-levels { max-height: 180px; margin: 4px 0 0; padding: 4px; overflow-y: auto; list-style: none; border-radius: 10px; background: rgba(0,0,0,.25); scrollbar-width: thin; }
.qv-lab1d-level-option { display: flex; align-items: center; gap: 8px; min-height: 28px; padding: 2px 8px; border-radius: 8px; font-size: 13px; cursor: pointer; }
.qv-lab1d-level-option[aria-selected="true"] { background: rgba(138,180,248,.16); color: var(--qv-accent); }
.qv-lab1d-level-energy { margin-left: auto; color: var(--qv-text-2); font-size: 12px; }
```

- [ ] **Step 4: Register the new modules in the coverage manifest (both lists, sorted)**

Run (from the worktree root):

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && node -e "const fs=require('fs');const p='web/coverage-scope.json';const s=JSON.parse(fs.readFileSync(p,'utf8'));const add=['src/components/lab1d/LevelList.tsx'];for(const k of ['coverageGated','pragmaScanned']){s[k]=[...new Set([...s[k],...add])].sort()}fs.writeFileSync(p,JSON.stringify(s,null,2)+'\n');console.log(s.coverageGated.length, s.pragmaScanned.length)"
```

Expected output: `77 79` (the `coverageGated` and `pragmaScanned` lengths).

- [ ] **Step 5: Run the task's specs and watch them pass**

Run:

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && cd web && npm exec --no -- vitest run src/components/lab1d/LevelList.test.tsx
```

Expected: `Test Files  1 passed (1)` and `Tests  5 passed (5)`.

- [ ] **Step 6: Run the gates**

Run (from the worktree root):

```bash
set -o pipefail && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run test 2>&1 | tail -4
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run typecheck
```

Expected: the test run ends with

```text
assert-no-skips: 1680 tests in 77 spec files, all passed, 0 skipped, 0 todo.
assert-coverage-scope: this run RESOLVED the coverage config coverage-scope.json carries (provider v8, no custom provider module), captured from vitest's own resolved config by globalSetup.
assert-coverage-scope: the report lists 77 module(s), exactly matching coverage-scope.json.
assert-coverage-scope: all 77 meet the per-file thresholds (statements 90%, branches 85%, functions 90%, lines 90%), recomputed from the report this run wrote (not observed while instrumenting).
```

and `typecheck` prints nothing after its `> tsc -b --pretty false` banner and exits 0.

- [ ] **Step 7: Commit**

```bash
git add web/coverage-scope.json \
  web/src/components/lab1d/LevelList.test.tsx \
  web/src/components/lab1d/LevelList.tsx \
  web/src/lab.css
git commit -F - <<'MSG'
feat(web): keyboard level list for the 1D lab

Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo
MSG
```


---

### Task C12: Finite clock (`useFiniteClock`) and the 1D time pill

Complexity: integration

Spec §4.4 时间胶囊: a stationary state shows 「定态：|ψ|² 不随时间变化；实部与虚部按 e^{−iEt/ħ} 转动」 and no playback control; an evolution is a finite clock — never autoplays, 0.5× / 1× / 2× with 1× = 12 frames per second, stops on the last frame and offers 「重播」, reduced motion still plays whole frames (there is no tweening to drop). The readout is 「t = … ħ/Eₕ（≈ … as）· 帧 f / 120（共 121 帧）· 每帧 s 步」 with f from 0 (the deep link's `frame`). The scrubber is a native range whose own keydown handler moves ←/→ ±1, PageUp/PageDown a fixed ±10, Home/End to the ends, and Space/Enter toggle play — nothing is registered on `document`. The first wall-contact frame gets an amber 「▲ 触墙」 tick `[data-edge-frame]` and joins the scrubber's `aria-valuetext` from that frame on. `compact` is the one-row embed form (spec §4.4 ≈ 60 px). The pill is controlled (frame/playing/speed in props); `useFiniteClock` is the clock the shell can drive it with.

**Files:**
- Create: `web/src/components/lab1d/useFiniteClock.ts`
- Create: `web/src/components/lab1d/Lab1dTimePill.tsx`
- Modify: `web/src/lab.css`
- Modify: `web/coverage-scope.json`
- Test: `web/src/components/lab1d/useFiniteClock.test.tsx`
- Test: `web/src/components/lab1d/Lab1dTimePill.test.tsx`

**Interfaces:**
- Consumes: From C2: `ATTOSECONDS_PER_AU`, `clampFrame`, `EvolutionModel`, `Lab1dModel`, fixtures. Existing: `formatFinite`, `test/mount`.
- Produces: From `useFiniteClock.ts`: `ClockSpeed = 0.5 | 1 | 2`; `CLOCK_SPEEDS`; `FiniteClock {frame, playing, speed, play(), pause(), replay(), step(delta), seek(frame), setSpeed(speed)}`; `useFiniteClock(frameCount: number, fps = 12): FiniteClock`. From `Lab1dTimePill.tsx`: `Lab1dTimePillProps` (contract props exactly); `STATIONARY_1D_TEXT`; `timeReadout(model, frame): string`; `scrubberText(model, frame): string`; `Lab1dTimePill(props)` → `section.qv-time-pill.qv-glass[data-chrome][data-time-kind=finite|stationary-1d][data-compact?]` with `[data-control=playback][data-playback-state]`, `input[data-time-scrubber]`, `output[data-time-readout]`, `[data-edge-frame]`, `[data-speed]`, `[data-time-step]`.

- [ ] **Step 1: Write the failing test**

File: `web/src/components/lab1d/useFiniteClock.test.tsx`

```tsx
/** @vitest-environment jsdom */
import { act, createElement } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { mount, type MountedTree } from '../../test/mount'
import { useFiniteClock, type FiniteClock } from './useFiniteClock'

let clock: FiniteClock

function Harness({ count, fps }: { count: number; fps?: number }) {
  clock = useFiniteClock(count, fps)
  return null
}

/** Run `body` inside act with React's act flag on (as src/test/mount.tsx does for its own calls). */
async function inAct(body: () => void | Promise<void>): Promise<void> {
  const scope = globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }
  const had = 'IS_REACT_ACT_ENVIRONMENT' in scope
  const previous = scope.IS_REACT_ACT_ENVIRONMENT
  scope.IS_REACT_ACT_ENVIRONMENT = true
  try {
    await act(async () => {
      await body()
    })
  } finally {
    if (had) scope.IS_REACT_ACT_ENVIRONMENT = previous
    else delete scope.IS_REACT_ACT_ENVIRONMENT
  }
}

const run = (body: () => void): Promise<void> => inAct(body)

/**
 * Advance the fake clock `ticks` times by `ms` each, one act per tick: every
 * frame's timer is scheduled by the effect that the previous frame's render
 * runs, and act flushes that effect only when its scope ends.
 */
async function advance(ms: number, ticks = 1): Promise<void> {
  for (let tick = 0; tick < ticks; tick += 1) await inAct(() => vi.advanceTimersByTimeAsync(ms).then(() => undefined))
}

describe('useFiniteClock', () => {
  let tree: MountedTree

  beforeEach(() => {
    vi.useFakeTimers()
  })

  afterEach(async () => {
    await tree.unmount()
    vi.useRealTimers()
    vi.unstubAllGlobals()
  })

  it('never starts by itself', async () => {
    tree = await mount(createElement(Harness, { count: 121 }))
    await advance(2000)
    expect(clock).toMatchObject({ frame: 0, playing: false, speed: 1 })
  })

  it('plays 12 frames a second at 1×, 6 at 0.5× and 24 at 2×', async () => {
    tree = await mount(createElement(Harness, { count: 121 }))
    await run(() => clock.play())
    await advance(1000 / 12 + 0.01, 12)
    expect(clock.frame).toBe(12)
    await run(() => clock.setSpeed(0.5))
    await advance(1000 / 6 + 0.01, 6)
    expect(clock.frame).toBe(18)
    await run(() => clock.setSpeed(2))
    await advance(1000 / 24 + 0.01, 24)
    expect(clock.frame).toBe(42)
    // A tick shorter than the 1× period moves nothing.
    await run(() => clock.setSpeed(1))
    await advance(80)
    expect(clock.frame).toBe(42)
  })

  it('stops on the last frame instead of wrapping, and play or replay from there starts over', async () => {
    tree = await mount(createElement(Harness, { count: 5 }))
    await run(() => clock.play())
    await advance(100, 6)
    expect(clock).toMatchObject({ frame: 4, playing: false })
    await run(() => clock.play())
    expect(clock).toMatchObject({ frame: 0, playing: true })
    await run(() => clock.seek(4))
    await advance(100, 2)
    await run(() => clock.replay())
    expect(clock).toMatchObject({ frame: 0, playing: true })
    await run(() => clock.pause())
    await advance(1000)
    expect(clock).toMatchObject({ frame: 0, playing: false })
  })

  it('steps (pausing) and seeks, clamped to the run, ignoring a non-finite seek', async () => {
    tree = await mount(createElement(Harness, { count: 121 }))
    await run(() => clock.play())
    await run(() => clock.step(10))
    expect(clock).toMatchObject({ frame: 10, playing: false })
    await run(() => clock.step(-50))
    expect(clock.frame).toBe(0)
    await run(() => clock.seek(500))
    expect(clock.frame).toBe(120)
    await run(() => clock.seek(Number.NaN))
    expect(clock.frame).toBe(120)
    await run(() => clock.seek(60.4))
    expect(clock.frame).toBe(60)
  })

  it('still plays under reduced motion, one whole frame per tick (there is no tweening to drop)', async () => {
    vi.stubGlobal('matchMedia', (query: string) => ({
      matches: query === '(prefers-reduced-motion: reduce)',
      addEventListener: () => {},
      removeEventListener: () => {},
    }))
    tree = await mount(createElement(Harness, { count: 121 }))
    await run(() => clock.play())
    await advance(1000 / 12 + 0.01)
    expect(clock.frame).toBe(1)
    await advance(1000 / 12 + 0.01)
    expect(clock.frame).toBe(2)
  })

  it('has nothing to play for a single frame, and clamps when the run gets shorter', async () => {
    tree = await mount(createElement(Harness, { count: 1 }))
    await run(() => clock.play())
    expect(clock.playing).toBe(false)
    await run(() => clock.replay())
    expect(clock.playing).toBe(false)
    await tree.update(createElement(Harness, { count: 121 }))
    await run(() => clock.seek(100))
    await tree.update(createElement(Harness, { count: 50 }))
    expect(clock.frame).toBe(49)
    await tree.update(createElement(Harness, { count: Number.NaN }))
    expect(clock.frame).toBe(0)
  })
})
```

File: `web/src/components/lab1d/Lab1dTimePill.test.tsx`

```tsx
/** @vitest-environment jsdom */
import { act, createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it, vi } from 'vitest'

import { barrierModel, freePacketModel, infiniteWellModel } from '../../test/lab1dFixtures'
import { mount } from '../../test/mount'
import { Lab1dTimePill, scrubberText, STATIONARY_1D_TEXT, timeReadout, type Lab1dTimePillProps } from './Lab1dTimePill'

/** Run `body` in act with React's act flag on (the pattern of Inspector.test.tsx and rows.test.tsx). */
async function interact(body: () => void | Promise<void>): Promise<void> {
  const scope = globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }
  const had = 'IS_REACT_ACT_ENVIRONMENT' in scope
  const previous = scope.IS_REACT_ACT_ENVIRONMENT
  scope.IS_REACT_ACT_ENVIRONMENT = true
  try {
    await act(async () => {
      await body()
    })
  } finally {
    if (had) scope.IS_REACT_ACT_ENVIRONMENT = previous
    else delete scope.IS_REACT_ACT_ENVIRONMENT
  }
}

function props(overrides: Partial<Lab1dTimePillProps> = {}): Lab1dTimePillProps {
  return {
    model: freePacketModel(),
    frame: 0,
    playing: false,
    speed: 1,
    compact: false,
    onFrame: vi.fn(),
    onPlay: vi.fn(),
    onPause: vi.fn(),
    onReplay: vi.fn(),
    onSpeed: vi.fn(),
    ...overrides,
  }
}

async function press(target: Element, key: string): Promise<KeyboardEvent> {
  const event = new KeyboardEvent('keydown', { key, bubbles: true, cancelable: true })
  await interact(() => {
    target.dispatchEvent(event)
  })
  return event
}

async function click(target: Element): Promise<void> {
  await interact(() => {
    target.dispatchEvent(new MouseEvent('click', { bubbles: true }))
  })
}

describe('readouts', () => {
  it('reads time in ħ/Eₕ and attoseconds, the 0-based frame of 120, the frame count and the steps per frame', () => {
    expect(timeReadout(freePacketModel(), 95)).toBe('t = 9.50 ħ/Eₕ（≈ 229.8 as）· 帧 95 / 120（共 121 帧）· 每帧 20 步')
    expect(timeReadout(freePacketModel(), 999)).toBe('t = 12.00 ħ/Eₕ（≈ 290.3 as）· 帧 120 / 120（共 121 帧）· 每帧 20 步')
  })

  it('tells the scrubber when the packet has reached the wall, and only from that frame on', () => {
    expect(scrubberText(freePacketModel(), 94)).toBe('t = 9.40 ħ/Eₕ，帧 94 / 120')
    expect(scrubberText(freePacketModel(), 95)).toBe('t = 9.50 ħ/Eₕ，帧 95 / 120；第 95 帧起波包触及盒壁')
    expect(scrubberText(barrierModel(), 120)).toBe('t = 55.00 ħ/Eₕ，帧 120 / 120')
  })
})

describe('Lab1dTimePill', () => {
  it('says why a stationary state has no clock, and waits without controls while loading', () => {
    const stationary = renderToStaticMarkup(createElement(Lab1dTimePill, props({ model: infiniteWellModel() })))
    expect(stationary).toContain('data-time-kind="stationary-1d"')
    expect(stationary).toContain('data-chrome=""')
    expect(stationary).toContain(STATIONARY_1D_TEXT)
    expect(stationary).not.toContain('data-time-scrubber')
    expect(STATIONARY_1D_TEXT).toBe('定态：|ψ|² 不随时间变化；实部与虚部按 e^{−iEt/ħ} 转动')
    const loading = renderToStaticMarkup(createElement(Lab1dTimePill, props({ model: null, compact: true })))
    expect(loading).toContain('正在载入一维数据')
    expect(loading).toContain('data-compact="true"')
  })

  it('is a finite clock: readout, native range 0…120, three speeds, and the amber 「触墙」 tick', () => {
    const markup = renderToStaticMarkup(createElement(Lab1dTimePill, props({ frame: 95 })))
    expect(markup).toContain('data-time-kind="finite"')
    expect(markup).toContain('<output class="qv-lab1d-readout" data-time-readout="">t = 9.50 ħ/Eₕ（≈ 229.8 as）')
    expect(markup).toMatch(/<input type="range"[^>]*data-time-scrubber=""[^>]*min="0" max="120" step="1" value="95"/)
    expect(markup).toContain('aria-valuetext="t = 9.50 ħ/Eₕ，帧 95 / 120；第 95 帧起波包触及盒壁"')
    expect(markup).toContain('data-edge-frame="95" style="left:79.16666666666666%"')
    expect(markup).toContain('▲ 触墙')
    for (const speed of ['0.5', '1', '2']) expect(markup).toContain(`data-speed="${speed}"`)
    expect(markup).toContain('data-speed="1" class="active" aria-pressed="true"')
    expect(renderToStaticMarkup(createElement(Lab1dTimePill, props({ model: barrierModel() })))).not.toContain('data-edge-frame')
  })

  it('offers play, pause while playing, and 重播 on the last frame', async () => {
    const onPlay = vi.fn()
    const onPause = vi.fn()
    const onReplay = vi.fn()
    const tree = await mount(createElement(Lab1dTimePill, props({ onPlay, onPause, onReplay })))
    const button = (): Element => tree.container.querySelector('[data-control="playback"]')!
    expect(button().getAttribute('aria-label')).toBe('播放')
    await click(button())
    expect(onPlay).toHaveBeenCalledTimes(1)
    await tree.update(createElement(Lab1dTimePill, props({ onPlay, onPause, onReplay, playing: true, frame: 40 })))
    expect(button().getAttribute('data-playback-state')).toBe('playing')
    await click(button())
    expect(onPause).toHaveBeenCalledTimes(1)
    await tree.update(createElement(Lab1dTimePill, props({ onPlay, onPause, onReplay, frame: 120 })))
    expect(button().getAttribute('aria-label')).toBe('重播')
    await click(button())
    expect(onReplay).toHaveBeenCalledTimes(1)
    await tree.unmount()
  })

  it('moves frames only from its own scrubber keys: ←/→ ±1, PageUp/PageDown ±10, Home/End, Space toggles', async () => {
    const onFrame = vi.fn()
    const onPlay = vi.fn()
    const tree = await mount(createElement(Lab1dTimePill, props({ frame: 50, onFrame, onPlay })))
    const scrubber = tree.container.querySelector('[data-time-scrubber]')!
    for (const [key, expected] of [
      ['ArrowRight', 51],
      ['ArrowUp', 51],
      ['ArrowLeft', 49],
      ['ArrowDown', 49],
      ['PageUp', 60],
      ['PageDown', 40],
      ['Home', 0],
      ['End', 120],
    ] as const) {
      expect((await press(scrubber, key)).defaultPrevented).toBe(true)
      expect(onFrame).toHaveBeenLastCalledWith(expected)
    }
    expect((await press(scrubber, ' ')).defaultPrevented).toBe(true)
    expect((await press(scrubber, 'Enter')).defaultPrevented).toBe(true)
    expect(onPlay).toHaveBeenCalledTimes(2)
    expect((await press(scrubber, 'Tab')).defaultPrevented).toBe(false)
    // Nothing is registered on the document: the same keys there do nothing.
    const calls = onFrame.mock.calls.length
    await press(document.body, 'ArrowRight')
    await press(document.body, ' ')
    expect(onFrame).toHaveBeenCalledTimes(calls)
    expect(onPlay).toHaveBeenCalledTimes(2)
    await tree.unmount()
  })

  it('clamps the page keys at the ends of the run', async () => {
    const onFrame = vi.fn()
    const tree = await mount(createElement(Lab1dTimePill, props({ frame: 115, onFrame })))
    const scrubber = tree.container.querySelector('[data-time-scrubber]')!
    await press(scrubber, 'PageUp')
    expect(onFrame).toHaveBeenLastCalledWith(120)
    await tree.update(createElement(Lab1dTimePill, props({ frame: 3, onFrame })))
    await press(scrubber, 'PageDown')
    expect(onFrame).toHaveBeenLastCalledWith(0)
    await tree.unmount()
  })

  it('reports a dragged scrubber, the step buttons and the speed chips', async () => {
    const onFrame = vi.fn()
    const onSpeed = vi.fn()
    const tree = await mount(createElement(Lab1dTimePill, props({ frame: 10, onFrame, onSpeed })))
    const scrubber = tree.container.querySelector<HTMLInputElement>('[data-time-scrubber]')!
    await interact(() => {
      const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value')!.set!
      setter.call(scrubber, '33')
      scrubber.dispatchEvent(new Event('input', { bubbles: true }))
    })
    expect(onFrame).toHaveBeenLastCalledWith(33)
    await click(tree.container.querySelector('[data-time-step="1"]')!)
    expect(onFrame).toHaveBeenLastCalledWith(11)
    await click(tree.container.querySelector('[data-time-step="-1"]')!)
    expect(onFrame).toHaveBeenLastCalledWith(9)
    await click(tree.container.querySelector('[data-speed="2"]')!)
    expect(onSpeed).toHaveBeenCalledWith(2)
    await tree.update(createElement(Lab1dTimePill, props({ frame: 0, onFrame })))
    expect(tree.container.querySelector<HTMLButtonElement>('[data-time-step="-1"]')!.disabled).toBe(true)
    await tree.unmount()
  })

  it('has a one-row compact form for embeds: step, play, scrubber, step, short readout', () => {
    const markup = renderToStaticMarkup(createElement(Lab1dTimePill, props({ compact: true, frame: 95 })))
    expect(markup).toContain('data-compact="true"')
    expect(markup.match(/class="qv-time-row"/g)).toHaveLength(1)
    expect(markup).toContain('t = 9.50 · 帧 95/120')
    expect(markup).not.toContain('data-speed')
  })
})
```

- [ ] **Step 2: Run it and watch it fail**

Run:

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && cd web && npm exec --no -- vitest run src/components/lab1d/useFiniteClock.test.tsx src/components/lab1d/Lab1dTimePill.test.tsx
```

Expected: FAIL, because the module under test does not exist yet (vitest words it `Cannot find module …` in the node environment and `Failed to resolve import …` under jsdom). With two specs in one run the error line may name either spec's missing module; the tallies are fixed. The reference run printed:

```text
Error: Failed to resolve import "./Lab1dTimePill" from "src/components/lab1d/Lab1dTimePill.test.tsx". Does the file exist?
Test Files  2 failed (2)
Tests  no tests
```

- [ ] **Step 3: Implement**

File: `web/src/components/lab1d/useFiniteClock.ts`

```ts
import { useEffect, useState } from 'react'

export type ClockSpeed = 0.5 | 1 | 2

export const CLOCK_SPEEDS: readonly ClockSpeed[] = [0.5, 1, 2]

export interface FiniteClock {
  frame: number
  playing: boolean
  speed: ClockSpeed
  play(): void
  pause(): void
  replay(): void
  step(delta: number): void
  seek(frame: number): void
  setSpeed(speed: ClockSpeed): void
}

/**
 * The 1D movie clock (spec §4.4 时间胶囊): a finite run of `frameCount`
 * frames at `fps` × speed frames per second (1× = 12 fps). It never starts by
 * itself, stops on the last frame instead of wrapping, and `play` from the
 * end starts over. Frames are whole indices, so there is no tweening between
 * them under any motion preference: reduced motion still plays, frame by
 * frame, exactly as spec §4.4 asks.
 */
export function useFiniteClock(frameCount: number, fps = 12): FiniteClock {
  const last = Math.max(0, Math.floor(Number.isFinite(frameCount) ? frameCount : 0) - 1)
  const [frame, setFrame] = useState(0)
  const [playing, setPlaying] = useState(false)
  const [speed, setSpeed] = useState<ClockSpeed>(1)
  const shown = Math.min(frame, last)

  useEffect(() => {
    if (!playing) return undefined
    if (shown >= last) {
      setPlaying(false)
      return undefined
    }
    const timer = setTimeout(() => setFrame((current) => Math.min(last, current + 1)), 1000 / (fps * speed))
    return () => clearTimeout(timer)
  }, [playing, shown, last, fps, speed])

  const clamp = (value: number): number => Math.min(last, Math.max(0, Math.round(value)))
  return {
    frame: shown,
    playing,
    speed,
    play: () => {
      if (last === 0) return
      if (shown >= last) setFrame(0)
      setPlaying(true)
    },
    pause: () => setPlaying(false),
    replay: () => {
      setFrame(0)
      setPlaying(last > 0)
    },
    step: (delta) => {
      setPlaying(false)
      setFrame(clamp(shown + delta))
    },
    seek: (value) => {
      if (Number.isFinite(value)) setFrame(clamp(value))
    },
    setSpeed,
  }
}
```

File: `web/src/components/lab1d/Lab1dTimePill.tsx`

```tsx
import { ChevronLeft, ChevronRight, Pause, Play, RotateCcw } from 'lucide-react'
import type { KeyboardEvent } from 'react'

import { formatFinite } from '../format'
import { ATTOSECONDS_PER_AU, clampFrame, type EvolutionModel, type Lab1dModel } from './model'
import { CLOCK_SPEEDS, type ClockSpeed } from './useFiniteClock'

export interface Lab1dTimePillProps {
  model: Lab1dModel | null
  frame: number
  playing: boolean
  speed: ClockSpeed
  compact: boolean
  onFrame(frame: number): void
  onPlay(): void
  onPause(): void
  onReplay(): void
  onSpeed(speed: ClockSpeed): void
}

/** The stationary headline (spec §4.4 时间胶囊). */
export const STATIONARY_1D_TEXT = '定态：|ψ|² 不随时间变化；实部与虚部按 e^{−iEt/ħ} 转动'

const FIXED1 = { kind: 'fixed', digits: 1 } as const
const FIXED2 = { kind: 'fixed', digits: 2 } as const
/** PageUp / PageDown move a fixed ten frames (a native range would move ~10 % of its span). */
const PAGE = 10

/** 「t = … ħ/Eₕ（≈ … as）· 帧 f / 120（共 121 帧）· 每帧 s 步」, f from 0 = the deep link's `frame`. */
export function timeReadout(model: EvolutionModel, frame: number): string {
  const shown = clampFrame(model, frame)
  const time = model.times[shown]
  const last = model.times.length - 1
  return `t = ${formatFinite(time, FIXED2)} ħ/Eₕ（≈ ${formatFinite(time * ATTOSECONDS_PER_AU, FIXED1)} as）· 帧 ${shown} / ${last}（共 ${model.times.length} 帧）· 每帧 ${model.stepsPerFrame} 步`
}

/** The scrubber's aria-valuetext, with the wall-contact frame when it has been reached. */
export function scrubberText(model: EvolutionModel, frame: number): string {
  const shown = clampFrame(model, frame)
  const base = `t = ${formatFinite(model.times[shown], FIXED2)} ħ/Eₕ，帧 ${shown} / ${model.times.length - 1}`
  const edge = model.firstEdgeFrame
  return edge !== null && shown >= edge ? `${base}；第 ${edge} 帧起波包触及盒壁` : base
}

/**
 * The 1D time pill (contract "C produces"): a finite clock for an evolution
 * — step, play / pause / 重播, speeds 0.5× 1× 2×, a native range scrubber
 * whose keys (and only its keys) move frames, the frame readout, and an amber
 * 「触墙」 tick at the first wall-contact frame — or the stationary sentence.
 * `compact` is the one-row embed form.
 */
export function Lab1dTimePill({ model, frame, playing, speed, compact, onFrame, onPlay, onPause, onReplay, onSpeed }: Lab1dTimePillProps) {
  if (model === null || model.kind === 'stationary' || model.times.length === 0) {
    return (
      <section className="qv-time-pill qv-glass" data-chrome="" data-time-kind="stationary-1d" data-compact={compact ? 'true' : undefined} aria-label="时间演化">
        <div className="qv-time-row">
          <span className="qv-time-glyph" aria-hidden="true">
            <Play size={18} />
          </span>
          <p className="qv-time-headline">{model === null ? '正在载入一维数据' : STATIONARY_1D_TEXT}</p>
        </div>
      </section>
    )
  }
  const last = model.times.length - 1
  const shown = clampFrame(model, frame)
  const ended = shown >= last
  const toggle = (): void => {
    if (playing) onPause()
    else if (ended) onReplay()
    else onPlay()
  }
  const onScrubberKey = (event: KeyboardEvent<HTMLInputElement>): void => {
    const target =
      event.key === 'ArrowLeft' || event.key === 'ArrowDown'
        ? shown - 1
        : event.key === 'ArrowRight' || event.key === 'ArrowUp'
          ? shown + 1
          : event.key === 'PageUp'
            ? shown + PAGE
            : event.key === 'PageDown'
              ? shown - PAGE
              : event.key === 'Home'
                ? 0
                : event.key === 'End'
                  ? last
                  : null
    if (target !== null) {
      event.preventDefault()
      onFrame(Math.min(last, Math.max(0, target)))
    } else if (event.key === ' ' || event.key === 'Enter') {
      event.preventDefault()
      toggle()
    }
  }
  const stepButton = (delta: -1 | 1) => (
    <button
      type="button"
      className="qv-time-step"
      data-time-step={String(delta)}
      aria-label={delta < 0 ? '上一帧' : '下一帧'}
      disabled={delta < 0 ? shown === 0 : ended}
      onClick={() => onFrame(shown + delta)}
    >
      {delta < 0 ? <ChevronLeft size={18} aria-hidden="true" /> : <ChevronRight size={18} aria-hidden="true" />}
    </button>
  )
  const playButton = (
    <button
      type="button"
      className="qv-play"
      data-control="playback"
      data-playback-state={playing ? 'playing' : ended ? 'ended' : 'paused'}
      aria-pressed={playing}
      aria-label={playing ? '暂停' : ended ? '重播' : '播放'}
      title={playing ? '暂停' : ended ? '重播' : '播放'}
      onClick={toggle}
    >
      {playing ? <Pause size={18} aria-hidden="true" /> : ended ? <RotateCcw size={18} aria-hidden="true" /> : <Play size={18} aria-hidden="true" />}
    </button>
  )
  const edge = model.firstEdgeFrame
  const scrubber = (
    <div className="qv-lab1d-scrub">
      <input
        type="range"
        className="qv-time-scrubber"
        data-time-scrubber=""
        aria-label="帧"
        aria-valuetext={scrubberText(model, shown)}
        min={0}
        max={last}
        step={1}
        value={shown}
        onChange={(event) => onFrame(Number(event.target.value))}
        onKeyDown={onScrubberKey}
      />
      {edge === null || edge > last ? null : (
        <span
          className="qv-lab1d-edge-tick"
          data-edge-frame={edge}
          style={{ left: `${(edge / Math.max(1, last)) * 100}%` }}
          title={`第 ${edge} 帧起波包触及盒壁`}
        >
          ▲ 触墙
        </span>
      )}
    </div>
  )
  const readout = (
    <output className="qv-lab1d-readout" data-time-readout="">
      {compact
        ? `t = ${formatFinite(model.times[shown], FIXED2)} · 帧 ${shown}/${last}`
        : timeReadout(model, shown)}
    </output>
  )
  return (
    <section
      className="qv-time-pill qv-glass qv-lab1d-time"
      data-chrome=""
      data-time-kind="finite"
      data-compact={compact ? 'true' : undefined}
      aria-label="时间演化"
    >
      {compact ? (
        <div className="qv-time-row">
          {stepButton(-1)}
          {playButton}
          {scrubber}
          {stepButton(1)}
          {readout}
        </div>
      ) : (
        <>
          <div className="qv-time-row">
            {stepButton(-1)}
            {readout}
            {stepButton(1)}
          </div>
          <div className="qv-time-row">
            {playButton}
            {scrubber}
            <div className="qv-chips qv-lab1d-speeds" role="group" aria-label="播放速度">
              {CLOCK_SPEEDS.map((option) => (
                <button
                  type="button"
                  key={option}
                  data-speed={String(option)}
                  className={option === speed ? 'active' : ''}
                  aria-pressed={option === speed}
                  onClick={() => onSpeed(option)}
                >
                  {`${option}×`}
                </button>
              ))}
            </div>
          </div>
        </>
      )}
    </section>
  )
}
```

Append to the end of `web/src/lab.css`:

```css

/* ---- 1D lab: time pill (finite clock; one row in embeds) ---- */
.qv-lab1d-scrub { position: relative; display: flex; flex: 1; align-items: center; min-width: 0; min-height: 24px; }
.qv-lab1d-edge-tick { position: absolute; top: -12px; color: var(--qv-warn); font-size: 10px; white-space: nowrap; transform: translateX(-50%); pointer-events: none; }
.qv-lab1d-readout { color: var(--qv-text-2); font-size: 12px; text-align: center; overflow-wrap: anywhere; }
.qv-lab1d-time .qv-time-step:disabled { opacity: .35; cursor: default; }
.qv-lab1d-speeds button { min-width: 36px; }
.qv-time-pill[data-compact="true"] { gap: 0; padding: 8px 12px; }
.qv-time-pill[data-compact="true"] .qv-lab1d-readout { flex: 0 0 auto; white-space: nowrap; }
```

- [ ] **Step 4: Register the new modules in the coverage manifest (both lists, sorted)**

Run (from the worktree root):

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && node -e "const fs=require('fs');const p='web/coverage-scope.json';const s=JSON.parse(fs.readFileSync(p,'utf8'));const add=['src/components/lab1d/Lab1dTimePill.tsx','src/components/lab1d/useFiniteClock.ts'];for(const k of ['coverageGated','pragmaScanned']){s[k]=[...new Set([...s[k],...add])].sort()}fs.writeFileSync(p,JSON.stringify(s,null,2)+'\n');console.log(s.coverageGated.length, s.pragmaScanned.length)"
```

Expected output: `79 81` (the `coverageGated` and `pragmaScanned` lengths).

- [ ] **Step 5: Run the task's specs and watch them pass**

Run:

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && cd web && npm exec --no -- vitest run src/components/lab1d/useFiniteClock.test.tsx src/components/lab1d/Lab1dTimePill.test.tsx
```

Expected: `Test Files  2 passed (2)` and `Tests  15 passed (15)`.

- [ ] **Step 6: Run the gates**

Run (from the worktree root):

```bash
set -o pipefail && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run test 2>&1 | tail -4
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run typecheck
```

Expected: the test run ends with

```text
assert-no-skips: 1695 tests in 79 spec files, all passed, 0 skipped, 0 todo.
assert-coverage-scope: this run RESOLVED the coverage config coverage-scope.json carries (provider v8, no custom provider module), captured from vitest's own resolved config by globalSetup.
assert-coverage-scope: the report lists 79 module(s), exactly matching coverage-scope.json.
assert-coverage-scope: all 79 meet the per-file thresholds (statements 90%, branches 85%, functions 90%, lines 90%), recomputed from the report this run wrote (not observed while instrumenting).
```

and `typecheck` prints nothing after its `> tsc -b --pretty false` banner and exits 0.

- [ ] **Step 7: Commit**

```bash
git add web/coverage-scope.json \
  web/src/components/lab1d/Lab1dTimePill.test.tsx \
  web/src/components/lab1d/Lab1dTimePill.tsx \
  web/src/components/lab1d/useFiniteClock.test.tsx \
  web/src/components/lab1d/useFiniteClock.ts \
  web/src/lab.css
git commit -F - <<'MSG'
feat(web): finite clock and the 1D time pill

Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo
MSG
```


---

### Task C13: 1D legend pill

Complexity: mechanical

Spec §4.4 and UX-2: the 1D legend reuses the lab's legend frame (`.legend[data-chrome]`, collapsible, collapsed in embeds by the shell's `defaultExpanded`) and lists only the line styles the current view draws — numeric solid, reference dashed, box state dotted, ⟨H⟩ dash-dot, the wall kinds in words, the 「▲ 触墙」 tick, hollow floor markers — capped at 194 px of height by `.qv-lab1d-legend` (contract). `LegendFrame` is currently private to `Legend.tsx`; this task exports it and gives it an optional `className`, which changes nothing for the 3D legend.

**Files:**
- Create: `web/src/components/lab1d/Lab1dLegend.tsx`
- Modify: `web/src/components/Legend.tsx`
- Modify: `web/src/lab.css`
- Modify: `web/coverage-scope.json`
- Test: `web/src/components/lab1d/Lab1dLegend.test.tsx`

**Interfaces:**
- Consumes: From C1: `belowFloor`. From C2: `resolveView`, `VIEW_LABELS`, `Lab1dModel`, `WallKind`, fixtures. Existing: `LegendFrame` (exported here).
- Produces: `LegendFrame` exported from `web/src/components/Legend.tsx` with `className?: string`; `LegendSwatch`; `LegendEntry {id, swatch, text}`; `legendEntries(model, view, overlays): LegendEntry[]`; `Lab1dLegendProps {model, view, overlays, defaultExpanded?}`; `Lab1dLegend(props)` → `div.legend.qv-glass.qv-lab1d-legend[data-chrome][data-expanded]` with `li[data-legend-entry]`.

- [ ] **Step 1: Write the failing test**

File: `web/src/components/lab1d/Lab1dLegend.test.tsx`

```tsx
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'

import { barrierModel, freePacketModel, infiniteWellModel, oscillatorModel, ringModel, ringPacketModel } from '../../test/lab1dFixtures'
import { Lab1dLegend, legendEntries } from './Lab1dLegend'

const ids = (entries: ReturnType<typeof legendEntries>): string[] => entries.map((entry) => entry.id)

describe('legendEntries lists only what the current view draws', () => {
  it('levels: numeric ψ and V, reference and box-state styles only when present, the wall kind in words', () => {
    expect(ids(legendEntries(infiniteWellModel(), 'levels', []))).toEqual(['psi', 'potential', 'wall-physical'])
    const model = oscillatorModel()
    const boxed = { ...model, levels: model.levels.map((level) => ({ ...level, classification: 'box' as const })) }
    expect(ids(legendEntries(boxed, 'levels', ['ref', 'forbidden', 'turning']))).toEqual([
      'psi',
      'potential',
      'box-state',
      'ref',
      'forbidden',
      'turning',
      'wall-computational',
    ])
  })

  it('state: ψ for a real state, |ψ|² and dashed Re/Im for a complex ring state', () => {
    expect(ids(legendEntries(oscillatorModel(), 'state', []))).toEqual(['psi', 'wall-computational'])
    expect(ids(legendEntries(ringModel(), 'state', []))).toEqual(['density', 'parts', 'wall-periodic'])
  })

  it('convergence and budget: markers, slope reference, point sampling on request, the three bars', () => {
    expect(ids(legendEntries(infiniteWellModel(), 'convergence', []))).toEqual(['true-error', 'estimate', 'slope'])
    expect(ids(legendEntries(infiniteWellModel(), 'convergence', ['point']))).toEqual(['true-error', 'estimate', 'slope', 'point'])
    expect(ids(legendEntries(oscillatorModel(), 'budget', []))).toEqual(['grid', 'box', 'actual'])
  })

  it('density: |ψ|², V, ⟨H⟩, overlays when on, the 「触墙」 tick only for a run that reaches the wall', () => {
    expect(ids(legendEntries(freePacketModel(), 'density', ['ref', 're', 'im', 'mean']))).toEqual([
      'density',
      'potential',
      'energy',
      'ref',
      're',
      'im',
      'mean',
      'edge',
      'wall-computational',
    ])
    expect(ids(legendEntries(barrierModel(), 'density', ['ref']))).toEqual(['density', 'potential', 'energy', 'wall-computational'])
    expect(ids(legendEntries(ringPacketModel(), 'nonsense', []))).toEqual(['density', 'potential', 'energy', 'wall-periodic'])
  })

  it('observable and diagnostics: references, thresholds, the floor marker and the frame cursor', () => {
    expect(ids(legendEntries(freePacketModel(), 'observable', []))).toEqual(['series', 'ref', 'cursor'])
    expect(ids(legendEntries(ringPacketModel(), 'observable', []))).toEqual(['series', 'cursor'])
    expect(ids(legendEntries(freePacketModel(), 'diagnostics', []))).toEqual(['series', 'threshold', 'floor', 'cursor'])
    const clean = { ...barrierModel(), series: barrierModel().series.filter((series) => series.id === 'norm_error') }
    expect(ids(legendEntries(clean, 'diagnostics', []))).toEqual(['series', 'threshold', 'cursor'])
  })
})

describe('Lab1dLegend', () => {
  it('is the shared glass legend frame with the 1D height-cap class, titled by the view', () => {
    const markup = renderToStaticMarkup(createElement(Lab1dLegend, { model: freePacketModel(), view: 'density', overlays: [] }))
    expect(markup).toContain('class="legend qv-glass qv-lab1d-legend"')
    expect(markup).toContain('data-chrome=""')
    expect(markup).toContain('data-expanded="true"')
    expect(markup).toContain('图例 · 概率密度')
    expect(markup).toContain('data-legend-entry="edge"')
    expect(markup).toContain('▲ 触墙：波包触及盒壁的帧（时间胶囊）')
    expect(markup).toContain('qv-lab1d-swatch-energy')
  })

  it('starts collapsed when asked (embeds) and waits politely without a model', () => {
    const collapsed = renderToStaticMarkup(
      createElement(Lab1dLegend, { model: oscillatorModel(), view: 'budget', overlays: [], defaultExpanded: false }),
    )
    expect(collapsed).toContain('data-expanded="false"')
    expect(collapsed).toContain('qv-lab1d-swatch-bar-grid')
    const waiting = renderToStaticMarkup(createElement(Lab1dLegend, { model: null, view: 'levels', overlays: [] }))
    expect(waiting).toContain('等待一维数据。')
    expect(waiting).toContain('>图例<')
  })

  it('draws every swatch kind without NaN', () => {
    const markup = [
      renderToStaticMarkup(createElement(Lab1dLegend, { model: infiniteWellModel(), view: 'convergence', overlays: ['point'] })),
      renderToStaticMarkup(createElement(Lab1dLegend, { model: ringModel(), view: 'levels', overlays: ['forbidden', 'turning'] })),
    ].join('')
    for (const kind of ['dot', 'hollow', 'triangle', 'ref', 'forbidden', 'turning', 'wall-periodic']) {
      expect(markup).toContain(`qv-lab1d-swatch-${kind}`)
    }
    expect(markup).not.toMatch(/NaN|Infinity/)
  })
})
```

- [ ] **Step 2: Run it and watch it fail**

Run:

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && cd web && npm exec --no -- vitest run src/components/lab1d/Lab1dLegend.test.tsx
```

Expected: FAIL, because the module under test does not exist yet (vitest words it `Cannot find module …` in the node environment and `Failed to resolve import …` under jsdom). The reference run printed:

```text
Error: Cannot find module './Lab1dLegend' imported from '<worktree>/web/src/components/lab1d/Lab1dLegend.test.tsx'
Test Files  1 failed (1)
Tests  no tests
```

- [ ] **Step 3: Implement**

In `web/src/components/Legend.tsx`, replace exactly:

```tsx
/**
 * The frame every legend body shares: a floating glass pill that starts open,
 * can be collapsed to just its title, and never removes the explanatory
 * sentences from the DOM -- collapsing hides them, it does not discard them.
 */
function LegendFrame({
  title,
  emptyFlow,
  visual,
  defaultExpanded,
  children,
}: {
  title: string
  emptyFlow?: string
  visual?: ReactNode
  defaultExpanded: boolean
  children: ReactNode
}) {
  const [expanded, setExpanded] = useState(defaultExpanded)
  const detailsId = useId()
  return (
    <div
      className="legend qv-glass"
```

with:

```tsx
/**
 * The frame every legend body shares: a floating glass pill that starts open,
 * can be collapsed to just its title, and never removes the explanatory
 * sentences from the DOM -- collapsing hides them, it does not discard them.
 * Exported for the 1D legend (components/lab1d/Lab1dLegend.tsx), which adds
 * its own class for its height cap.
 */
export function LegendFrame({
  title,
  emptyFlow,
  visual,
  defaultExpanded,
  className,
  children,
}: {
  title: string
  emptyFlow?: string
  visual?: ReactNode
  defaultExpanded: boolean
  className?: string
  children: ReactNode
}) {
  const [expanded, setExpanded] = useState(defaultExpanded)
  const detailsId = useId()
  return (
    <div
      className={className === undefined ? 'legend qv-glass' : `legend qv-glass ${className}`}
```

File: `web/src/components/lab1d/Lab1dLegend.tsx`

```tsx
import { belowFloor } from '../charts/axes'
import { LegendFrame } from '../Legend'
import { resolveView, VIEW_LABELS, type Lab1dModel, type WallKind } from './model'

/** How a legend row's swatch is drawn; each maps to the class the stage uses for that mark. */
export type LegendSwatch =
  | 'num'
  | 'ref'
  | 'box-state'
  | 'energy'
  | 'area'
  | 'potential'
  | 'dot'
  | 'hollow'
  | 'triangle'
  | 'threshold'
  | 'cursor'
  | 'edge'
  | 'forbidden'
  | 'turning'
  | 'part-re'
  | 'part-im'
  | 'bar-grid'
  | 'bar-box'
  | 'bar-actual'
  | 'wall-physical'
  | 'wall-computational'
  | 'wall-periodic'

export interface LegendEntry {
  id: string
  swatch: LegendSwatch
  text: string
}

const WALL_ENTRIES: Readonly<Record<WallKind, LegendEntry>> = {
  physical: { id: 'wall-physical', swatch: 'wall-physical', text: '无限高墙（斜线带）' },
  computational: { id: 'wall-computational', swatch: 'wall-computational', text: '计算盒壁（细竖条）' },
  periodic: { id: 'wall-periodic', swatch: 'wall-periodic', text: '两端相接（双竖线）' },
}

function wallEntries(model: Lab1dModel): LegendEntry[] {
  return [...new Set([model.walls.left, model.walls.right])].map((kind) => WALL_ENTRIES[kind])
}

/**
 * Only the line styles the current view actually draws (spec §4.4 线型):
 * numeric solid, reference dashed 6 4, box state dotted 1 3, ⟨H⟩ dash-dot,
 * the three wall kinds, the amber 「触墙」 tick, hollow floor markers.
 */
export function legendEntries(model: Lab1dModel, view: string, overlays: readonly string[]): LegendEntry[] {
  const on = (id: string): boolean => overlays.includes(id)
  const shown = resolveView(model, view)
  if (model.kind === 'stationary') {
    if (shown === 'convergence') {
      return [
        { id: 'true-error', swatch: 'dot', text: '真实误差（实心点）' },
        { id: 'estimate', swatch: 'hollow', text: 'Richardson 估计（空心点）' },
        { id: 'slope', swatch: 'ref', text: '斜率 2（虚线）' },
        ...(on('point') ? [{ id: 'point', swatch: 'triangle' as const, text: '单侧逐点取样（三角）' }] : []),
      ]
    }
    if (shown === 'budget') {
      return [
        { id: 'grid', swatch: 'bar-grid', text: '网格估计' },
        { id: 'box', swatch: 'bar-box', text: '盒子估计' },
        { id: 'actual', swatch: 'bar-actual', text: '实际误差（空心柱）' },
      ]
    }
    const complex = shown === 'state' && model.levels.some((level) => level.psiImag !== null)
    const entries: LegendEntry[] =
      shown === 'state'
        ? complex
          ? [
              { id: 'density', swatch: 'num', text: '|ψ|²（实线，右轴）' },
              { id: 'parts', swatch: 'ref', text: 'Re ψ、Im ψ（虚线）' },
            ]
          : [{ id: 'psi', swatch: 'num', text: 'ψ（实线，数值）' }]
        : [
            { id: 'psi', swatch: 'num', text: '能级与 ψ（实线，数值；ψ 纵向比例任意）' },
            { id: 'potential', swatch: 'potential', text: 'V(x)' },
            ...(model.levels.some((level) => level.classification === 'box')
              ? [{ id: 'box-state', swatch: 'box-state' as const, text: '盒态（点线）' }]
              : []),
            ...(on('ref') ? [{ id: 'ref', swatch: 'ref' as const, text: '参照能级（虚线）' }] : []),
          ]
    return [
      ...entries,
      ...(on('forbidden') ? [{ id: 'forbidden', swatch: 'forbidden' as const, text: '经典禁区（阴影）' }] : []),
      ...(on('turning') ? [{ id: 'turning', swatch: 'turning' as const, text: '经典转折点' }] : []),
      ...wallEntries(model),
    ]
  }
  if (shown === 'observable') {
    return [
      { id: 'series', swatch: 'num', text: '数值（实线）' },
      ...(model.series.some((series) => series.reference !== null) || (model.headlineIds.observable ?? []).length > 0
        ? [{ id: 'ref', swatch: 'ref' as const, text: '参照（虚线）' }]
        : []),
      { id: 'cursor', swatch: 'cursor', text: '当前帧' },
    ]
  }
  if (shown === 'diagnostics') {
    const floor = model.series.some((series) => series.scale === 'log' && series.values.some((value) => belowFloor(value)))
    return [
      { id: 'series', swatch: 'num', text: '数值（实线，标注最大值）' },
      { id: 'threshold', swatch: 'threshold', text: '阈值' },
      ...(floor ? [{ id: 'floor', swatch: 'hollow' as const, text: '≤ 1e-16：画在下限的空心点' }] : []),
      { id: 'cursor', swatch: 'cursor', text: '当前帧' },
    ]
  }
  return [
    { id: 'density', swatch: 'area', text: '|ψ|²（实线填充，数值）' },
    { id: 'potential', swatch: 'potential', text: 'V(x)（右轴）' },
    { id: 'energy', swatch: 'energy', text: '⟨H⟩（点划线，右轴）' },
    ...(on('ref') && model.referenceDensity !== null ? [{ id: 'ref', swatch: 'ref' as const, text: '参照 |ψ|²（虚线）' }] : []),
    ...(on('re') ? [{ id: 're', swatch: 'part-re' as const, text: 'Re ψ' }] : []),
    ...(on('im') ? [{ id: 'im', swatch: 'part-im' as const, text: 'Im ψ' }] : []),
    ...(on('mean') ? [{ id: 'mean', swatch: 'turning' as const, text: '⟨x⟩ ± σₓ' }] : []),
    ...(model.firstEdgeFrame === null ? [] : [{ id: 'edge', swatch: 'edge' as const, text: '▲ 触墙：波包触及盒壁的帧（时间胶囊）' }]),
    ...wallEntries(model),
  ]
}

function Swatch({ kind }: { kind: LegendSwatch }) {
  const className = `qv-lab1d-swatch qv-lab1d-swatch-${kind}`
  return (
    <svg className={className} width={28} height={12} viewBox="0 0 28 12" aria-hidden="true">
      {kind === 'dot' || kind === 'hollow' ? (
        <circle cx={14} cy={6} r={4} />
      ) : kind === 'triangle' || kind === 'edge' ? (
        <path d="M14,1L19,11H9Z" />
      ) : kind.startsWith('bar-') || kind === 'area' || kind === 'forbidden' || kind.startsWith('wall-') ? (
        <rect x={kind.startsWith('wall-') ? 11 : 4} y={1} width={kind.startsWith('wall-') ? 6 : 20} height={10} />
      ) : (
        <line x1={1} x2={27} y1={6} y2={6} />
      )}
    </svg>
  )
}

export interface Lab1dLegendProps {
  model: Lab1dModel | null
  view: string
  overlays: readonly string[]
  defaultExpanded?: boolean
}

/**
 * The 1D legend pill (contract "C produces"): the shared glass legend frame
 * (`.legend[data-chrome]`, collapsed in embeds by the shell), capped at 194 px
 * of height by `.qv-lab1d-legend`, listing only what the current view draws.
 */
export function Lab1dLegend({ model, view, overlays, defaultExpanded = true }: Lab1dLegendProps) {
  if (model === null) {
    return (
      <LegendFrame title="图例" defaultExpanded={defaultExpanded} className="qv-lab1d-legend">
        <p>等待一维数据。</p>
      </LegendFrame>
    )
  }
  const entries = legendEntries(model, view, overlays)
  return (
    <LegendFrame title={`图例 · ${VIEW_LABELS[resolveView(model, view)]}`} defaultExpanded={defaultExpanded} className="qv-lab1d-legend">
      <ul className="qv-lab1d-legend-list">
        {entries.map((entry) => (
          <li key={entry.id} data-legend-entry={entry.id}>
            <Swatch kind={entry.swatch} />
            <span>{entry.text}</span>
          </li>
        ))}
      </ul>
    </LegendFrame>
  )
}
```

Append to the end of `web/src/lab.css`:

```css

/* ---- 1D lab: legend pill (the shared .legend frame, capped at 194px, then it scrolls) ---- */
.qv-lab1d-legend { max-height: 194px; overflow-y: auto; }
.qv-lab1d-legend-list { display: grid; gap: 4px; margin: 0; padding: 0; list-style: none; color: var(--qv-text-2); font-size: 12px; }
.qv-lab1d-legend-list li { display: flex; align-items: center; gap: 8px; }
.qv-lab1d-swatch { flex: 0 0 auto; overflow: visible; }
.qv-lab1d-swatch line { stroke-width: 2; }
.qv-lab1d-swatch-num line { stroke: var(--qv-accent); }
.qv-lab1d-swatch-ref line { stroke: var(--qv-text-2); stroke-dasharray: 6 4; }
.qv-lab1d-swatch-box-state line { stroke: var(--qv-text-2); stroke-dasharray: 1 3; }
.qv-lab1d-swatch-energy line { stroke: var(--qv-ok); stroke-dasharray: 8 3 2 3; }
.qv-lab1d-swatch-potential line { stroke: var(--qv-text-2); }
.qv-lab1d-swatch-threshold line { stroke: var(--qv-warn); }
.qv-lab1d-swatch-cursor line { stroke: rgba(255,255,255,.4); }
.qv-lab1d-swatch-turning line { stroke: var(--qv-text-3); stroke-dasharray: 1 3; }
.qv-lab1d-swatch-part-re line { stroke: var(--qv-ok); }
.qv-lab1d-swatch-part-im line { stroke: var(--qv-danger); }
.qv-lab1d-swatch-area rect { fill: rgba(138,180,248,.18); stroke: var(--qv-accent); }
.qv-lab1d-swatch-forbidden rect { fill: rgba(242,139,130,.2); }
.qv-lab1d-swatch-dot circle { fill: var(--qv-accent); }
.qv-lab1d-swatch-hollow circle { fill: none; stroke: var(--qv-text); stroke-width: 1.25; }
.qv-lab1d-swatch-triangle path { fill: var(--qv-danger); }
.qv-lab1d-swatch-edge path { fill: var(--qv-warn); }
.qv-lab1d-swatch-bar-grid rect { fill: var(--qv-accent); }
.qv-lab1d-swatch-bar-box rect { fill: var(--qv-text-2); }
.qv-lab1d-swatch-bar-actual rect { fill: none; stroke: var(--qv-text); stroke-width: 1.5; }
.qv-lab1d-swatch-wall-physical rect { fill: var(--qv-text-3); }
.qv-lab1d-swatch-wall-computational rect { fill: var(--qv-text-3); }
.qv-lab1d-swatch-wall-periodic rect { fill: none; stroke: var(--qv-text-2); }
```

- [ ] **Step 4: Register the new modules in the coverage manifest (both lists, sorted)**

Run (from the worktree root):

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && node -e "const fs=require('fs');const p='web/coverage-scope.json';const s=JSON.parse(fs.readFileSync(p,'utf8'));const add=['src/components/lab1d/Lab1dLegend.tsx'];for(const k of ['coverageGated','pragmaScanned']){s[k]=[...new Set([...s[k],...add])].sort()}fs.writeFileSync(p,JSON.stringify(s,null,2)+'\n');console.log(s.coverageGated.length, s.pragmaScanned.length)"
```

Expected output: `80 82` (the `coverageGated` and `pragmaScanned` lengths).

- [ ] **Step 5: Run the task's specs and watch them pass**

Run:

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && cd web && npm exec --no -- vitest run src/components/lab1d/Lab1dLegend.test.tsx
```

Expected: `Test Files  1 passed (1)` and `Tests  8 passed (8)`.

- [ ] **Step 6: Run the gates**

Run (from the worktree root):

```bash
set -o pipefail && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run test 2>&1 | tail -4
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run typecheck
```

Expected: the test run ends with

```text
assert-no-skips: 1703 tests in 80 spec files, all passed, 0 skipped, 0 todo.
assert-coverage-scope: this run RESOLVED the coverage config coverage-scope.json carries (provider v8, no custom provider module), captured from vitest's own resolved config by globalSetup.
assert-coverage-scope: the report lists 80 module(s), exactly matching coverage-scope.json.
assert-coverage-scope: all 80 meet the per-file thresholds (statements 90%, branches 85%, functions 90%, lines 90%), recomputed from the report this run wrote (not observed while instrumenting).
```

and `typecheck` prints nothing after its `> tsc -b --pretty false` banner and exits 0.

- [ ] **Step 7: Commit**

```bash
git add web/coverage-scope.json \
  web/src/components/Legend.tsx \
  web/src/components/lab1d/Lab1dLegend.test.tsx \
  web/src/components/lab1d/Lab1dLegend.tsx \
  web/src/lab.css
git commit -F - <<'MSG'
feat(web): 1D legend pill listing only the line styles on screen

Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo
MSG
```


---

### Task C14: 1D control panel view

Complexity: integration

Spec §4.4 控件 in the 3D panel's glass and rows: 实验 (experiments grouped by chapter, `[data-experiment]`, a 定态/演化 tag), 参数 (one row per `ParameterControl` `[data-lab1d-parameter=<id>]`: a live lattice is a native range snapped with `snapToLattice` so request keys stay plain decimals; more than three values is an index slider whose `aria-valuetext` names the physical value, e.g. 「Δx = 0.0625 bohr（N = 31）」; three or fewer are chips; a single value is read-only with 「静态教材版固定此参数」 in the static build; the not-precomputed reason verbatim in a `role=status` notice; the level list) and 显示 (view chips `[data-view-choice]`, overlay switches `[data-overlay]` — an unavailable one stays focusable with `aria-disabled` and says why). It folds to the round 调节 button like the 3D panel, and `headSlot` puts the workbench switch first in its head at ≤ 1180 px (spec §4.4 工作台切换; the shell decides when).

**Files:**
- Create: `web/src/components/lab1d/Lab1dControlsView.tsx`
- Modify: `web/coverage-scope.json`
- Test: `web/src/components/lab1d/Lab1dControlsView.test.tsx`

**Interfaces:**
- Consumes: From C2: `OVERLAY_LABELS`, `snapToLattice`, `unitLabel`, `VIEW_LABELS`, `ExperimentOption`, `Lab1dSelection`, `LevelModel`, `OverlayOption`, `ParameterControl`, fixtures. From C11: `LevelList`. Existing: `ControlGroup`, `OptionRow` (`web/src/components/controls/`), `test/mount`.
- Produces: `Lab1dControlsViewProps {experiments, selection: Lab1dSelection, parameters, views: readonly string[], overlays: readonly OverlayOption[], levels?, staticMode, notPrecomputed?: string | null, open?, headSlot?, onOpenChange?(open), onExperiment(id), onParameter(id, value: number | string), onView(view), onOverlay(id, active), onLevel(level)}`; `Lab1dControlsView(props)` → `aside.qv-controls.qv-glass[data-chrome][data-lab1d-controls][aria-label=控制面板]` or `button.qv-controls-fab[data-action=open-controls]`.

- [ ] **Step 1: Write the failing test**

File: `web/src/components/lab1d/Lab1dControlsView.test.tsx`

```tsx
/** @vitest-environment jsdom */
import { act, createElement } from 'react'
import { describe, expect, it, vi } from 'vitest'

import { infiniteWellModel } from '../../test/lab1dFixtures'
import { mount } from '../../test/mount'
import { Lab1dControlsView, type Lab1dControlsViewProps } from './Lab1dControlsView'
import type { ExperimentOption, ParameterControl } from './model'

/** Run `body` in act with React's act flag on (the pattern of Inspector.test.tsx and rows.test.tsx). */
async function interact(body: () => void | Promise<void>): Promise<void> {
  const scope = globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }
  const had = 'IS_REACT_ACT_ENVIRONMENT' in scope
  const previous = scope.IS_REACT_ACT_ENVIRONMENT
  scope.IS_REACT_ACT_ENVIRONMENT = true
  try {
    await act(async () => {
      await body()
    })
  } finally {
    if (had) scope.IS_REACT_ACT_ENVIRONMENT = previous
    else delete scope.IS_REACT_ACT_ENVIRONMENT
  }
}

const EXPERIMENTS: readonly ExperimentOption[] = [
  { id: 'infinite-well', kind: 'stationary', chapter: 12, title: '无限深势阱', summary: '网格上的能级' },
  { id: 'harmonic-oscillator', kind: 'stationary', chapter: 13, title: '谐振子', summary: '网格误差与盒子误差' },
  { id: 'free-packet', kind: 'evolution', chapter: 15, title: '自由波包', summary: 'Crank–Nicolson' },
]

/** infinite-well in the static build: width {2}, dx five static values. */
const STATIC_PARAMETERS: readonly ParameterControl[] = [
  { id: 'width', label: '阱宽 L', unit: 'bohr', value: 2, domain: { kind: 'values', values: [2] } },
  {
    id: 'dx',
    label: 'Δx',
    unit: 'bohr',
    value: 0.0625,
    domain: { kind: 'values', values: [0.25, 0.125, 0.0625, 0.03125, 0.015625] },
    valueTexts: ['Δx = 0.25 bohr（N = 7）', 'Δx = 0.125 bohr（N = 15）', 'Δx = 0.0625 bohr（N = 31）', 'Δx = 0.03125 bohr（N = 63）', 'Δx = 0.015625 bohr（N = 127）'],
  },
]

function props(overrides: Partial<Lab1dControlsViewProps> = {}): Lab1dControlsViewProps {
  return {
    experiments: EXPERIMENTS,
    selection: { experimentId: 'infinite-well', view: 'levels', level: 2 },
    parameters: STATIC_PARAMETERS,
    views: ['levels', 'state', 'convergence'],
    overlays: [
      { id: 'ref', active: true, reason: null },
      { id: 'grid', active: false, reason: '网格点过密（间距小于 4 px）' },
    ],
    levels: infiniteWellModel().levels,
    staticMode: true,
    onExperiment: vi.fn(),
    onParameter: vi.fn(),
    onView: vi.fn(),
    onOverlay: vi.fn(),
    onLevel: vi.fn(),
    ...overrides,
  }
}

async function click(target: Element): Promise<void> {
  await interact(() => {
    target.dispatchEvent(new MouseEvent('click', { bubbles: true }))
  })
}

async function slide(input: HTMLInputElement, value: string): Promise<void> {
  await interact(() => {
    Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value')!.set!.call(input, value)
    input.dispatchEvent(new Event('input', { bubbles: true }))
  })
}

describe('Lab1dControlsView', () => {
  it('is chrome with the three groups 实验 / 参数 / 显示 and experiments grouped by chapter', async () => {
    const tree = await mount(createElement(Lab1dControlsView, props()))
    const panel = tree.container.querySelector('aside.qv-controls')!
    expect(panel.getAttribute('data-chrome')).toBe('')
    expect([...panel.querySelectorAll('nav[aria-label="控制上下文"] button')].map((button) => button.textContent)).toEqual([
      '实验',
      '参数',
      '显示',
    ])
    expect([...panel.querySelectorAll('[data-chapter] > .qv-subhead')].map((node) => node.textContent)).toEqual([
      '第 12 章',
      '第 13 章',
      '第 15 章',
    ])
    const chosen = panel.querySelector('[data-experiment="infinite-well"]')!
    expect(chosen.getAttribute('aria-pressed')).toBe('true')
    expect(chosen.textContent).toContain('定态')
    expect(panel.querySelector('[data-experiment="free-packet"]')!.textContent).toContain('演化')
    await tree.unmount()
  })

  it('reports an experiment choice', async () => {
    const onExperiment = vi.fn()
    const tree = await mount(createElement(Lab1dControlsView, props({ onExperiment })))
    await click(tree.container.querySelector('[data-experiment="free-packet"]')!)
    expect(onExperiment).toHaveBeenCalledWith('free-packet')
    await tree.unmount()
  })

  it('shows a single static value read-only and five static values as an index slider named in physical units', async () => {
    const onParameter = vi.fn()
    const tree = await mount(createElement(Lab1dControlsView, props({ onParameter })))
    const width = tree.container.querySelector('[data-lab1d-parameter="width"] output')!
    expect(width.textContent).toBe('2')
    expect(width.getAttribute('title')).toBe('静态教材版固定此参数')
    const slider = tree.container.querySelector<HTMLInputElement>('[data-lab1d-parameter="dx"] input[type="range"]')!
    expect(slider.getAttribute('data-index-slider')).toBe('true')
    expect([slider.min, slider.max, slider.step, slider.value]).toEqual(['0', '4', '1', '2'])
    expect(slider.getAttribute('aria-valuetext')).toBe('Δx = 0.0625 bohr（N = 31）')
    expect(tree.container.querySelector('[data-lab1d-parameter="dx"] .qv-param-label')!.textContent).toBe('Δx / bohr')
    await slide(slider, '4')
    expect(onParameter).toHaveBeenCalledWith('dx', 0.015625)
    await tree.unmount()
  })

  it('renders three or fewer values as chips, string choices included', async () => {
    const onParameter = vi.fn()
    const parameters: ParameterControl[] = [
      { id: 'depth', label: 'V₀', unit: 'hartree', value: 10, domain: { kind: 'values', values: [0.5, 10, 20] } },
      {
        id: 'scheme',
        label: '格式',
        unit: null,
        value: 'crank-nicolson',
        domain: { kind: 'values', values: ['crank-nicolson', 'split-operator'], labels: ['Crank–Nicolson', '分裂算符'] },
      },
    ]
    const tree = await mount(createElement(Lab1dControlsView, props({ parameters, onParameter })))
    const chips = [...tree.container.querySelectorAll('[data-lab1d-parameter="depth"] [data-choice-value]')]
    expect(chips.map((chip) => chip.getAttribute('data-choice-value'))).toEqual(['0.5', '10', '20'])
    expect(chips[1].getAttribute('aria-pressed')).toBe('true')
    expect(chips[0].getAttribute('title')).toBe('V₀ = 0.5 Ha')
    await click(chips[2])
    expect(onParameter).toHaveBeenLastCalledWith('depth', 20)
    const split = tree.container.querySelector('[data-lab1d-parameter="scheme"] [data-choice-value="split-operator"]')!
    expect(split.textContent).toBe('分裂算符')
    await click(split)
    expect(onParameter).toHaveBeenLastCalledWith('scheme', 'split-operator')
    await tree.unmount()
  })

  it('snaps a live lattice slider to plain lattice decimals', async () => {
    const onParameter = vi.fn()
    const parameters: ParameterControl[] = [
      { id: 'omega', label: 'ω', unit: null, value: 1, domain: { kind: 'lattice', min: 0.2, max: 5, step: 0.1 } },
    ]
    const tree = await mount(createElement(Lab1dControlsView, props({ parameters, staticMode: false, onParameter })))
    const slider = tree.container.querySelector<HTMLInputElement>('[data-lab1d-parameter="omega"] input')!
    expect([slider.min, slider.max, slider.step]).toEqual(['0.2', '5', '0.1'])
    expect(slider.getAttribute('aria-valuetext')).toBe('ω = 1')
    await slide(slider, '0.30000000000000004')
    expect(onParameter).toHaveBeenLastCalledWith('omega', 0.3)
    await tree.unmount()
  })

  it('shows the not-precomputed reason verbatim and says when there is nothing to adjust', async () => {
    const reason = '该组合未预计算。最近的预计算组合：Δx = 0.0625'
    const tree = await mount(createElement(Lab1dControlsView, props({ parameters: [], notPrecomputed: reason, levels: [] })))
    expect(tree.container.querySelector('[data-not-precomputed]')!.textContent).toBe(reason)
    expect(tree.container.textContent).toContain('此实验没有可调参数。')
    expect(tree.container.querySelector('[role="listbox"]')).toBeNull()
    await tree.unmount()
  })

  it('offers the level list for a stationary experiment and reports its choice', async () => {
    const onLevel = vi.fn()
    const tree = await mount(createElement(Lab1dControlsView, props({ onLevel })))
    const list = tree.container.querySelector('[role="listbox"]')!
    expect(list.querySelector('[data-level-option="2"]')!.getAttribute('aria-selected')).toBe('true')
    await click(list.querySelector('[data-level-option="5"]')!)
    expect(onLevel).toHaveBeenCalledWith(5)
    await tree.unmount()
  })

  it('offers view chips and overlay switches; an unavailable overlay says why and cannot be switched', async () => {
    const onView = vi.fn()
    const onOverlay = vi.fn()
    const tree = await mount(createElement(Lab1dControlsView, props({ onView, onOverlay })))
    const views = [...tree.container.querySelectorAll('[data-view-choice]')]
    expect(views.map((view) => view.textContent)).toEqual(['能级', '波函数', '网格收敛'])
    expect(views[0].getAttribute('aria-pressed')).toBe('true')
    await click(views[2])
    expect(onView).toHaveBeenCalledWith('convergence')
    const ref = tree.container.querySelector('[data-overlay="ref"]')!
    expect(ref.getAttribute('role')).toBe('switch')
    expect(ref.getAttribute('aria-checked')).toBe('true')
    await click(ref)
    expect(onOverlay).toHaveBeenCalledWith('ref', false)
    const grid = tree.container.querySelector('[data-overlay="grid"]')!
    expect(grid.getAttribute('aria-disabled')).toBe('true')
    expect(grid.getAttribute('aria-checked')).toBe('false')
    expect(tree.container.querySelector(`#${grid.getAttribute('aria-describedby')}`)!.textContent).toBe('网格点过密（间距小于 4 px）')
    await click(grid)
    expect(onOverlay).toHaveBeenCalledTimes(1)
    await tree.unmount()
  })

  it('folds to the 调节 button and back, puts the head slot first, and folds groups', async () => {
    const tree = await mount(
      createElement(Lab1dControlsView, props({ headSlot: createElement('span', { 'data-slot': '' }, '切换') })),
    )
    const head = tree.container.querySelector('.qv-controls-head')!
    expect(head.firstElementChild!.getAttribute('data-slot')).toBe('')
    const displayHead = tree.container.querySelector('[data-group="lab1d-display"] .qv-group-head')!
    await click(displayHead)
    expect(displayHead.getAttribute('aria-expanded')).toBe('false')
    await click(tree.container.querySelector('nav[aria-label="控制上下文"] button:nth-child(3)')!)
    expect(displayHead.getAttribute('aria-expanded')).toBe('true')
    await click(tree.container.querySelector('[data-action="collapse-controls"]')!)
    expect(tree.container.querySelector('aside')).toBeNull()
    const fab = tree.container.querySelector('[data-action="open-controls"]')!
    expect(fab.getAttribute('aria-label')).toBe('调节')
    await click(fab)
    expect(tree.container.querySelector('aside')).not.toBeNull()
    await tree.unmount()
  })

  it('follows a controlled open state', async () => {
    const onOpenChange = vi.fn()
    const tree = await mount(createElement(Lab1dControlsView, props({ open: false, onOpenChange })))
    await click(tree.container.querySelector('[data-action="open-controls"]')!)
    expect(onOpenChange).toHaveBeenCalledWith(true)
    expect(tree.container.querySelector('aside')).toBeNull()
    await tree.unmount()
  })

  it('names a single live choice as the only legal value', async () => {
    const parameters: ParameterControl[] = [
      { id: 'halfwidth', label: 'a', unit: 'bohr', value: 1, domain: { kind: 'values', values: [1] } },
      { id: 'empty', label: '空', unit: null, value: 0, domain: { kind: 'values', values: [] } },
    ]
    const tree = await mount(createElement(Lab1dControlsView, props({ parameters, staticMode: false })))
    expect(tree.container.querySelector('[data-lab1d-parameter="halfwidth"] output')!.getAttribute('title')).toBe(
      '此实验的合法取值只有这一个',
    )
    expect(tree.container.querySelector('[data-lab1d-parameter="empty"] output')!.textContent).toBe('—')
    await tree.unmount()
  })
})
```

- [ ] **Step 2: Run it and watch it fail**

Run:

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && cd web && npm exec --no -- vitest run src/components/lab1d/Lab1dControlsView.test.tsx
```

Expected: FAIL, because the module under test does not exist yet (vitest words it `Cannot find module …` in the node environment and `Failed to resolve import …` under jsdom). The reference run printed:

```text
Error: Failed to resolve import "./Lab1dControlsView" from "src/components/lab1d/Lab1dControlsView.test.tsx". Does the file exist?
Test Files  1 failed (1)
Tests  no tests
```

- [ ] **Step 3: Implement**

File: `web/src/components/lab1d/Lab1dControlsView.tsx`

```tsx
import { Eye, FlaskConical, SlidersHorizontal, X, type LucideIcon } from 'lucide-react'
import { useRef, useState, type ReactNode } from 'react'

import { ControlGroup } from '../controls/ControlGroup'
import { OptionRow } from '../controls/rows'
import { LevelList } from './LevelList'
import {
  OVERLAY_LABELS,
  snapToLattice,
  unitLabel,
  VIEW_LABELS,
  type ExperimentOption,
  type Lab1dSelection,
  type LevelModel,
  type OverlayOption,
  type ParameterControl,
} from './model'

type GroupId = 'experiment' | 'parameters' | 'display'

const GROUPS: readonly { id: GroupId; label: string; icon: LucideIcon }[] = [
  { id: 'experiment', label: '实验', icon: FlaskConical },
  { id: 'parameters', label: '参数', icon: SlidersHorizontal },
  { id: 'display', label: '显示', icon: Eye },
]

export interface Lab1dControlsViewProps {
  experiments: readonly ExperimentOption[]
  selection: Lab1dSelection
  parameters: readonly ParameterControl[]
  /** The experiment's views, catalogue order. */
  views: readonly string[]
  overlays: readonly OverlayOption[]
  /** The stationary levels, for the keyboard level list; absent for an evolution. */
  levels?: readonly LevelModel[]
  staticMode: boolean
  /** Why the chosen combination has no data in the static build (shown verbatim), or null. */
  notPrecomputed?: string | null
  /** Expanded panel, or the round 调节 button. Uncontrolled default: open. */
  open?: boolean
  /** What the shell puts first in the panel head (the workbench switch at ≤ 1180 px). */
  headSlot?: ReactNode
  onOpenChange?(open: boolean): void
  onExperiment(id: string): void
  onParameter(id: string, value: number | string): void
  onView(view: string): void
  onOverlay(id: string, active: boolean): void
  onLevel(level: number): void
}

/** A parameter's visible label: `label / unit`, or the label alone. */
function parameterLabel(control: ParameterControl): string {
  const unit = unitLabel(control.unit)
  return unit === '' ? control.label : `${control.label} / ${unit}`
}

/**
 * One 参数 row (spec §4.4 控件): a live lattice is a native range snapped to
 * the lattice; a list of more than three values (the static values, or a
 * live Δx list) is an index slider whose aria-valuetext names the physical
 * value; three or fewer are chips; a single value is shown read-only.
 */
function ParameterRow({
  control,
  staticMode,
  onChange,
}: {
  control: ParameterControl
  staticMode: boolean
  onChange: (id: string, value: number | string) => void
}) {
  const { id, domain } = control
  const unit = unitLabel(control.unit)
  const suffix = unit === '' ? '' : ` ${unit}`
  const label = parameterLabel(control)
  if (domain.kind === 'lattice') {
    const value = Number(control.value)
    return (
      <label className="qv-param-row" data-lab1d-parameter={id}>
        <span className="qv-param-label">{label}</span>
        <input
          type="range"
          min={domain.min}
          max={domain.max}
          step={domain.step}
          value={value}
          aria-valuetext={`${control.label} = ${String(value)}${suffix}`}
          onChange={(event) => onChange(id, snapToLattice(Number(event.target.value), domain.min, domain.max, domain.step))}
        />
        <span className="qv-param-value">{String(value)}</span>
      </label>
    )
  }
  const values = domain.values
  const text = (index: number): string => domain.labels?.[index] ?? String(values[index])
  const valueText = (index: number): string => control.valueTexts?.[index] ?? `${control.label} = ${String(values[index])}${suffix}`
  const index = Math.max(0, values.indexOf(control.value))
  if (values.length <= 1) {
    return (
      <div className="qv-param-row" data-lab1d-parameter={id}>
        <span className="qv-param-label">{label}</span>
        <output data-readonly-parameter="true" title={staticMode ? '静态教材版固定此参数' : '此实验的合法取值只有这一个'}>
          {values.length === 0 ? '—' : text(0)}
        </output>
      </div>
    )
  }
  if (values.length <= 3) {
    return (
      <div className="qv-choice-row" data-lab1d-parameter={id}>
        <span className="qv-param-label">{label}</span>
        <div className="qv-chips" role="group" aria-label={control.label}>
          {values.map((option, at) => (
            <button
              type="button"
              key={String(option)}
              data-choice-value={String(option)}
              className={option === control.value ? 'active' : ''}
              aria-pressed={option === control.value}
              title={valueText(at)}
              onClick={() => onChange(id, option)}
            >
              {text(at)}
            </button>
          ))}
        </div>
      </div>
    )
  }
  return (
    <label className="qv-param-row" data-lab1d-parameter={id}>
      <span className="qv-param-label">{label}</span>
      <input
        type="range"
        min={0}
        max={values.length - 1}
        step={1}
        value={index}
        aria-valuetext={valueText(index)}
        data-index-slider="true"
        onChange={(event) => onChange(id, values[Number(event.target.value)])}
      />
      <span className="qv-param-value">{text(index)}</span>
    </label>
  )
}

function OverlaySwitch({ option, onChange }: { option: OverlayOption; onChange: (id: string, active: boolean) => void }) {
  const reasonId = `qv-lab1d-overlay-reason-${option.id}`
  const unavailable = option.reason !== null
  return (
    <>
      <button
        type="button"
        role="switch"
        className="qv-switch-row"
        data-overlay={option.id}
        aria-checked={option.active && !unavailable}
        aria-disabled={unavailable ? 'true' : undefined}
        aria-describedby={unavailable ? reasonId : undefined}
        onClick={() => {
          if (!unavailable) onChange(option.id, !option.active)
        }}
      >
        <span>{OVERLAY_LABELS[option.id] ?? option.id}</span>
        <span className="qv-switch" aria-hidden="true" />
      </button>
      {unavailable ? (
        <p className="qv-notice" data-tone="info" id={reasonId} data-overlay-reason={option.id}>
          {option.reason}
        </p>
      ) : null}
    </>
  )
}

/**
 * The 1D control panel (contract "C produces"): 实验 (by chapter), 参数 (the
 * parameter rows, the not-precomputed reason and the level list) and 显示
 * (view chips and overlay switches), in the 3D panel's glass and rows. It
 * reads no store: everything arrives in props, every change leaves as a
 * callback.
 */
export function Lab1dControlsView({
  experiments,
  selection,
  parameters,
  views,
  overlays,
  levels,
  staticMode,
  notPrecomputed = null,
  open: controlledOpen,
  headSlot,
  onOpenChange,
  onExperiment,
  onParameter,
  onView,
  onOverlay,
  onLevel,
}: Lab1dControlsViewProps) {
  const [localOpen, setLocalOpen] = useState(true)
  const open = controlledOpen ?? localOpen
  const setOpen = onOpenChange ?? setLocalOpen
  const [expanded, setExpanded] = useState<Record<GroupId, boolean>>({ experiment: true, parameters: true, display: true })
  const [active, setActive] = useState<GroupId>('experiment')
  const sections = useRef<Partial<Record<GroupId, HTMLElement | null>>>({})

  if (!open) {
    return (
      <button
        type="button"
        className="qv-controls-fab qv-glass"
        data-chrome=""
        data-action="open-controls"
        aria-label="调节"
        title="展开控制面板"
        onClick={() => setOpen(true)}
      >
        <SlidersHorizontal size={22} aria-hidden="true" />
      </button>
    )
  }

  const chapters = [...new Set(experiments.map((experiment) => experiment.chapter))].sort((a, b) => a - b)
  const reveal = (id: GroupId): void => {
    setActive(id)
    setExpanded((current) => ({ ...current, [id]: true }))
    sections.current[id]?.scrollIntoView?.({ block: 'nearest' })
  }
  const body: Record<GroupId, ReactNode> = {
    experiment: chapters.map((chapter) => (
      <div className="qv-band" key={chapter} data-chapter={chapter}>
        <p className="qv-subhead">{`第 ${chapter} 章`}</p>
        {experiments
          .filter((experiment) => experiment.chapter === chapter)
          .map((experiment) => (
            <OptionRow
              key={experiment.id}
              label={experiment.title}
              note={experiment.summary}
              pressed={experiment.id === selection.experimentId}
              tags={[{ text: experiment.kind === 'evolution' ? '演化' : '定态' }]}
              data={{ 'data-experiment': experiment.id }}
              onClick={() => onExperiment(experiment.id)}
            />
          ))}
      </div>
    )),
    parameters: (
      <div className="qv-band">
        {parameters.length === 0 ? <p className="qv-empty">此实验没有可调参数。</p> : null}
        {parameters.map((control) => (
          <ParameterRow key={control.id} control={control} staticMode={staticMode} onChange={onParameter} />
        ))}
        {notPrecomputed === null ? null : (
          <p className="qv-notice" role="status" data-not-precomputed="">
            {notPrecomputed}
          </p>
        )}
        {levels === undefined || levels.length === 0 ? null : (
          <>
            <p className="qv-subhead">能级（↑/↓ 选择）</p>
            <LevelList levels={levels} selected={selection.level} onSelect={onLevel} />
          </>
        )}
      </div>
    ),
    display: (
      <div className="qv-band">
        <div className="qv-choice-row">
          <span className="qv-param-label">视图</span>
          <div className="qv-chips" role="group" aria-label="视图">
            {views.map((view) => (
              <button
                type="button"
                key={view}
                data-view-choice={view}
                className={view === selection.view ? 'active' : ''}
                aria-pressed={view === selection.view}
                onClick={() => onView(view)}
              >
                {VIEW_LABELS[view] ?? view}
              </button>
            ))}
          </div>
        </div>
        {overlays.map((option) => (
          <OverlaySwitch key={option.id} option={option} onChange={onOverlay} />
        ))}
      </div>
    ),
  }

  return (
    <aside className="qv-controls qv-glass" data-chrome="" data-lab1d-controls="" aria-label="控制面板">
      <div className="qv-controls-head">
        {headSlot}
        <h2>控制</h2>
        <button
          type="button"
          className="qv-icon-button"
          data-action="collapse-controls"
          aria-label="收起控制面板"
          title="收起为“调节”按钮"
          onClick={() => setOpen(false)}
        >
          <X size={18} aria-hidden="true" />
        </button>
      </div>
      <nav className="qv-context-nav" aria-label="控制上下文">
        {GROUPS.map(({ id, label }) => (
          <button type="button" key={id} aria-pressed={active === id} onClick={() => reveal(id)}>
            {label}
          </button>
        ))}
      </nav>
      <div className="qv-controls-body">
        {GROUPS.map(({ id, label, icon }) => (
          <ControlGroup
            key={id}
            id={`lab1d-${id}`}
            title={label}
            icon={icon}
            expanded={expanded[id]}
            onToggle={() => {
              setActive(id)
              setExpanded((current) => ({ ...current, [id]: !current[id] }))
            }}
            sectionRef={(node) => {
              sections.current[id] = node
            }}
          >
            {body[id]}
          </ControlGroup>
        ))}
      </div>
    </aside>
  )
}
```

- [ ] **Step 4: Register the new modules in the coverage manifest (both lists, sorted)**

Run (from the worktree root):

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && node -e "const fs=require('fs');const p='web/coverage-scope.json';const s=JSON.parse(fs.readFileSync(p,'utf8'));const add=['src/components/lab1d/Lab1dControlsView.tsx'];for(const k of ['coverageGated','pragmaScanned']){s[k]=[...new Set([...s[k],...add])].sort()}fs.writeFileSync(p,JSON.stringify(s,null,2)+'\n');console.log(s.coverageGated.length, s.pragmaScanned.length)"
```

Expected output: `81 83` (the `coverageGated` and `pragmaScanned` lengths).

- [ ] **Step 5: Run the task's specs and watch them pass**

Run:

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && cd web && npm exec --no -- vitest run src/components/lab1d/Lab1dControlsView.test.tsx
```

Expected: `Test Files  1 passed (1)` and `Tests  11 passed (11)`.

- [ ] **Step 6: Run the gates**

Run (from the worktree root):

```bash
set -o pipefail && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run test 2>&1 | tail -4
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run typecheck
```

Expected: the test run ends with

```text
assert-no-skips: 1714 tests in 81 spec files, all passed, 0 skipped, 0 todo.
assert-coverage-scope: this run RESOLVED the coverage config coverage-scope.json carries (provider v8, no custom provider module), captured from vitest's own resolved config by globalSetup.
assert-coverage-scope: the report lists 81 module(s), exactly matching coverage-scope.json.
assert-coverage-scope: all 81 meet the per-file thresholds (statements 90%, branches 85%, functions 90%, lines 90%), recomputed from the report this run wrote (not observed while instrumenting).
```

and `typecheck` prints nothing after its `> tsc -b --pretty false` banner and exits 0.

- [ ] **Step 7: Commit**

```bash
git add web/coverage-scope.json \
  web/src/components/lab1d/Lab1dControlsView.test.tsx \
  web/src/components/lab1d/Lab1dControlsView.tsx
git commit -F - <<'MSG'
feat(web): 1D control panel with lattice, index and chip parameter rows

Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo
MSG
```


---

### Task C15: 1D detail panel view

Complexity: integration

Spec §4.4 详情面板 with the Inspector's glass, head and roving tabs 概览 / 图表 / 场景契约 / 引用 (the tab labels are pinned for the 3D Inspector too). 概览: the selected level's metrics (stationary) or every series at the current frame plus the run metrics (evolution), then the trust card. 图表: the convergence and budget cards, or the observable and diagnostics cards sharing the frame cursor — mounted only while the tab is active — and the summary table (levels: E, 参照, 误差, 节点, p, 分类; evolution: one row per 10 frames) with `id = describedBy`, which stays in the (hidden) panel so the stage's `aria-describedby` always resolves (see Contract questions). 场景契约: the model's contract rows, 符号约定, and 耗时 — 「预计算」 in the static build, 「本机往返耗时 … ms」 live (spec D26). 引用: the reference keys. The root keeps the 3D Inspector's `id="science-inspector"` so the shell's opener `aria-controls` works whichever panel is mounted.

**Files:**
- Create: `web/src/components/lab1d/Lab1dInspectorView.tsx`
- Modify: `web/src/lab.css`
- Modify: `web/coverage-scope.json`
- Test: `web/src/components/lab1d/Lab1dInspectorView.test.tsx`

**Interfaces:**
- Consumes: From C2: `clampFrame`, `formatMetricValue`, `frameMetric`, `selectedLevel`, `unitLabel`, `EvolutionModel`, `Lab1dModel`, `MetricModel`, `StationaryModel`, fixtures. From C4: `SeriesChart`, `observablePlot`, `diagnosticsPlot`. From C5: `ConvergenceChart`. From C6: `BudgetChart`. From C10: `TrustCard`. Existing: `formatFinite`, `formatFiniteUnit`, `nextRovingIndex`, `test/mount`.
- Produces: `Lab1dInspectorViewProps {model, status, errorText?, level, frame, overlays, describedBy, references: readonly string[], staticMode, roundTripMs: number | null, open?, mobileOpen?, onClose?()}`; `Lab1dInspectorView(props)` → `aside#science-inspector.inspector-panel.qv-glass[data-chrome][data-lab1d-inspector]` with `table#<describedBy>[data-summary=stationary|evolution]`, `[data-metric-row]`, `[data-lab1d-charts]`, `[data-timing]`, `[data-lab1d-error]`.

- [ ] **Step 1: Write the failing test**

File: `web/src/components/lab1d/Lab1dInspectorView.test.tsx`

```tsx
/** @vitest-environment jsdom */
import { act, createElement } from 'react'
import { describe, expect, it, vi } from 'vitest'

import { freePacketModel, infiniteWellModel, oscillatorModel, ringModel } from '../../test/lab1dFixtures'
import { mount } from '../../test/mount'
import { Lab1dInspectorView, type Lab1dInspectorViewProps } from './Lab1dInspectorView'

/** Run `body` in act with React's act flag on (the pattern of Inspector.test.tsx and rows.test.tsx). */
async function interact(body: () => void | Promise<void>): Promise<void> {
  const scope = globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }
  const had = 'IS_REACT_ACT_ENVIRONMENT' in scope
  const previous = scope.IS_REACT_ACT_ENVIRONMENT
  scope.IS_REACT_ACT_ENVIRONMENT = true
  try {
    await act(async () => {
      await body()
    })
  } finally {
    if (had) scope.IS_REACT_ACT_ENVIRONMENT = previous
    else delete scope.IS_REACT_ACT_ENVIRONMENT
  }
}

function props(overrides: Partial<Lab1dInspectorViewProps> = {}): Lab1dInspectorViewProps {
  return {
    model: oscillatorModel(),
    status: 'ready',
    level: 3,
    frame: 0,
    overlays: [],
    describedBy: 'lab1d-summary',
    references: ['griffiths2018qm', 'crank1947'],
    staticMode: true,
    roundTripMs: null,
    ...overrides,
  }
}

async function click(target: Element): Promise<void> {
  await interact(() => {
    target.dispatchEvent(new MouseEvent('click', { bubbles: true }))
  })
}

async function press(target: Element, key: string): Promise<void> {
  await interact(() => {
    target.dispatchEvent(new KeyboardEvent('keydown', { key, bubbles: true, cancelable: true }))
  })
}

const tabs = (root: ParentNode): HTMLButtonElement[] => [...root.querySelectorAll<HTMLButtonElement>('[role="tab"]')]

describe('Lab1dInspectorView', () => {
  it('is the detail panel: chrome, the four tabs in order, the level in the head', async () => {
    const tree = await mount(createElement(Lab1dInspectorView, props()))
    const panel = tree.container.querySelector('aside#science-inspector')!
    expect(panel.getAttribute('data-chrome')).toBe('')
    expect(panel.classList.contains('is-open')).toBe(true)
    expect(tabs(panel).map((tab) => tab.textContent)).toEqual(['概览', '图表', '场景契约', '引用'])
    expect(panel.querySelector('h2')!.textContent).toBe('谐振子')
    expect(panel.querySelector('.qv-detail-sub')!.textContent).toBe('n = 3')
    expect(panel.querySelector('.energy-pill')!.textContent).toBe('3.498770 Ha')
    await tree.unmount()
  })

  it('shows the selected level metrics and the trust card in 概览', async () => {
    const tree = await mount(createElement(Lab1dInspectorView, props()))
    const overview = tree.container.querySelector('[role="tabpanel"]')!
    expect(overview.querySelector('caption')!.textContent).toBe('n = 3 的指标')
    expect(overview.querySelector('[data-metric-row="grid_estimate"]')!.textContent).toBe('网格估计-0.1663 Ha—' + '—')
    expect(overview.querySelector('[data-metric-row="energy"]')!.textContent).toBe('E3.4988 Ha解析解 3.5000-0.0012')
    expect(overview.querySelectorAll('[data-metric][data-state]')).toHaveLength(5)
    await tree.unmount()
  })

  it('shows the current frame and the run for an evolution', async () => {
    const tree = await mount(createElement(Lab1dInspectorView, props({ model: freePacketModel(), frame: 95 })))
    const panel = tree.container.querySelector('aside')!
    expect(panel.querySelector('.qv-detail-sub')!.textContent).toBe('帧 95 / 120 · t = 9.50 ħ/Eₕ')
    expect(panel.querySelector('.energy-pill')!.textContent).toBe('8.031250 Ha')
    const captions = [...panel.querySelectorAll('caption')].map((caption) => caption.textContent)
    expect(captions).toContain('第 95 帧')
    expect(captions).toContain('整次运行')
    expect(panel.querySelector('[data-metric-row="mean_x_end"]')).not.toBeNull()
    await tree.unmount()
  })

  it('mounts the chart cards only while 图表 is active, and always keeps the summary table with the describedBy id', async () => {
    const tree = await mount(createElement(Lab1dInspectorView, props()))
    const panel = tree.container.querySelector('aside')!
    expect(panel.querySelector('[data-lab1d-charts]')).toBeNull()
    const summary = panel.querySelector('#lab1d-summary')!
    expect(summary.getAttribute('data-summary')).toBe('stationary')
    expect(summary.querySelector('[data-summary-level="3"]')!.textContent).toBe('n = 33.49883.5000-0.00123—束缚态 · 盒')
    await click(tabs(panel)[1])
    expect(panel.querySelector('[data-chart="convergence"]')).not.toBeNull()
    expect(panel.querySelector('[data-chart="budget"]')).not.toBeNull()
    await click(tabs(panel)[0])
    expect(panel.querySelector('[data-lab1d-charts]')).toBeNull()
    expect(panel.querySelector('#lab1d-summary')).not.toBeNull()
    await tree.unmount()
  })

  it('charts an evolution as observable and diagnostics cards sharing the frame cursor, with a 10-frame summary', async () => {
    const tree = await mount(createElement(Lab1dInspectorView, props({ model: freePacketModel(), frame: 40 })))
    const panel = tree.container.querySelector('aside')!
    await click(tabs(panel)[1])
    expect(panel.querySelector('[data-chart="observable"] [data-frame-cursor="40"]')).not.toBeNull()
    expect(panel.querySelector('[data-chart="diagnostics"] [data-frame-cursor="40"]')).not.toBeNull()
    const summary = panel.querySelector('#lab1d-summary')!
    expect(summary.getAttribute('data-summary')).toBe('evolution')
    expect(summary.querySelectorAll('[data-summary-frame]')).toHaveLength(13)
    expect([...summary.querySelectorAll('thead th')].map((cell) => cell.textContent)).toEqual([
      '帧',
      't / (ħ/Eₕ)',
      '⟨x⟩',
      '|N − 1|',
      '相对能量漂移',
      '相对连续性残差',
      '盒壁带概率',
    ])
    await tree.unmount()
  })

  it('lists the scene contract with the sign convention and the timing, 预计算 in the static build', async () => {
    const tree = await mount(createElement(Lab1dInspectorView, props()))
    const panel = tree.container.querySelector('aside')!
    await click(tabs(panel)[2])
    const contract = panel.querySelector('.contract-list')!
    expect(contract.textContent).toContain('Δx0.4 bohr')
    expect(contract.textContent).toContain(`符号约定${oscillatorModel().signConvention}`)
    expect(contract.querySelector('[data-timing] dd')!.textContent).toBe('预计算')
    await tree.update(createElement(Lab1dInspectorView, props({ staticMode: false, roundTripMs: 142.4 })))
    expect(contract.querySelector('[data-timing] dd')!.textContent).toBe('本机往返耗时 142 ms')
    await tree.update(createElement(Lab1dInspectorView, props({ staticMode: false, roundTripMs: null })))
    expect(contract.querySelector('[data-timing] dd')!.textContent).toBe('—')
    await tree.unmount()
  })

  it('lists the reference keys, or says there are none', async () => {
    const tree = await mount(createElement(Lab1dInspectorView, props()))
    const panel = tree.container.querySelector('aside')!
    await click(tabs(panel)[3])
    expect([...panel.querySelectorAll('.reference-block code')].map((code) => code.textContent)).toEqual([
      'griffiths2018qm',
      'crank1947',
    ])
    await tree.update(createElement(Lab1dInspectorView, props({ references: [] })))
    expect(panel.textContent).toContain('当前实验尚未报告参考文献 key。')
    await tree.unmount()
  })

  it('moves between tabs with the shared roving keys', async () => {
    const tree = await mount(createElement(Lab1dInspectorView, props()))
    const panel = tree.container.querySelector('aside')!
    await press(tabs(panel)[0], 'ArrowLeft')
    expect(tabs(panel)[3].getAttribute('aria-selected')).toBe('true')
    expect(document.activeElement).toBe(tabs(panel)[3])
    await press(tabs(panel)[3], 'Enter')
    expect(tabs(panel)[3].getAttribute('aria-selected')).toBe('true')
    await tree.unmount()
  })

  it('closes on Escape and the close button, and hides itself when closed', async () => {
    const onClose = vi.fn()
    const tree = await mount(createElement(Lab1dInspectorView, props({ onClose })))
    const panel = tree.container.querySelector('aside')!
    await press(panel, 'Escape')
    await click(panel.querySelector('.inspector-close')!)
    expect(onClose).toHaveBeenCalledTimes(2)
    await tree.update(createElement(Lab1dInspectorView, props({ open: false })))
    expect(panel.classList.contains('is-open')).toBe(false)
    expect(panel.getAttribute('aria-hidden')).toBe('true')
    await press(panel, 'Escape')
    await tree.update(createElement(Lab1dInspectorView, props({ open: false, mobileOpen: true })))
    expect(panel.className).toContain('mobile-open')
    await tree.unmount()
  })

  it('waits, and reports a failed request, without a model', async () => {
    const tree = await mount(createElement(Lab1dInspectorView, props({ model: null, status: 'loading' })))
    const panel = tree.container.querySelector('aside')!
    expect(panel.querySelector('h2')!.textContent).toBe('计算中…')
    expect(panel.querySelector('.qv-detail-sub')!.textContent).toBe('等待一维数据')
    expect(panel.querySelector('.energy-pill')!.textContent).toBe('—')
    expect(panel.querySelector('#lab1d-summary')!.textContent).toBe('暂无数据表。')
    await tree.update(createElement(Lab1dInspectorView, props({ model: null, status: 'error', errorText: 'HTTP 422' })))
    expect(panel.querySelector('h2')!.textContent).toBe('暂无数据')
    expect(panel.querySelector('.qv-detail-sub')!.textContent).toBe('请求失败，没有数据可显示')
    expect(panel.querySelector('[data-lab1d-error]')!.textContent).toBe('请求失败 · HTTP 422')
    await tree.unmount()
  })

  it('handles a ring (no nodes, no ladder) and a model without levels', async () => {
    const tree = await mount(createElement(Lab1dInspectorView, props({ model: ringModel(), level: 1 })))
    const panel = tree.container.querySelector('aside')!
    expect(panel.querySelector('[data-summary-level="1"]')!.textContent).toBe('m = +10.49960.5000-4.015e-4——束缚态')
    await click(tabs(panel)[1])
    expect(panel.querySelector('[data-chart]')).toBeNull()
    await tree.update(createElement(Lab1dInspectorView, props({ model: { ...infiniteWellModel(), levels: [] } })))
    expect(panel.querySelector('.qv-detail-sub')!.textContent).toBe('没有能级')
    await tree.unmount()
  })
})
```

- [ ] **Step 2: Run it and watch it fail**

Run:

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && cd web && npm exec --no -- vitest run src/components/lab1d/Lab1dInspectorView.test.tsx
```

Expected: FAIL, because the module under test does not exist yet (vitest words it `Cannot find module …` in the node environment and `Failed to resolve import …` under jsdom). The reference run printed:

```text
Error: Failed to resolve import "./Lab1dInspectorView" from "src/components/lab1d/Lab1dInspectorView.test.tsx". Does the file exist?
Test Files  1 failed (1)
Tests  no tests
```

- [ ] **Step 3: Implement**

File: `web/src/components/lab1d/Lab1dInspectorView.tsx`

```tsx
import { AlertTriangle, X } from 'lucide-react'
import { useId, useRef, useState, type KeyboardEvent } from 'react'

import { SeriesChart } from '../charts/SeriesChart'
import { formatFinite, formatFiniteUnit } from '../format'
import { nextRovingIndex } from '../rovingTabs'
import { BudgetChart } from './BudgetChart'
import { ConvergenceChart } from './ConvergenceChart'
import { diagnosticsPlot, observablePlot } from './evolutionPlots'
import {
  clampFrame,
  formatMetricValue,
  frameMetric,
  selectedLevel,
  unitLabel,
  type EvolutionModel,
  type Lab1dModel,
  type MetricModel,
  type StationaryModel,
} from './model'
import { TrustCard } from './TrustCard'

export interface Lab1dInspectorViewProps {
  model: Lab1dModel | null
  status: 'loading' | 'ready' | 'error'
  /** The request failure to show when status is 'error'. */
  errorText?: string | null
  level: number
  frame: number
  overlays: readonly string[]
  /** The id the stage svg's aria-describedby names: the summary table's id. */
  describedBy: string
  /** `metadata.references`: bib keys, shown in 引用. */
  references: readonly string[]
  staticMode: boolean
  /** Live mode: the measured round trip of the request on screen, or null. */
  roundTripMs: number | null
  open?: boolean
  mobileOpen?: boolean
  onClose?(): void
}

type Tab = 'overview' | 'charts' | 'contract' | 'references'

const TABS: readonly { id: Tab; label: string }[] = [
  { id: 'overview', label: '概览' },
  { id: 'charts', label: '图表' },
  { id: 'contract', label: '场景契约' },
  { id: 'references', label: '引用' },
]

const FIXED2 = { kind: 'fixed', digits: 2 } as const
const FIXED6 = { kind: 'fixed', digits: 6 } as const

const withUnit = (value: number, unit: string | null): string => {
  const text = formatMetricValue(value)
  const shown = unitLabel(unit)
  return shown === '' || text === '—' ? text : `${text} ${shown}`
}

/** Metrics as a four-column table: quantity, value, reference, error. */
function MetricTable({ metrics, caption }: { metrics: readonly MetricModel[]; caption: string }) {
  if (metrics.length === 0) return null
  return (
    <table className="qv-lab1d-metrics">
      <caption>{caption}</caption>
      <thead>
        <tr>
          <th scope="col">量</th>
          <th scope="col">数值</th>
          <th scope="col">参照</th>
          <th scope="col">误差</th>
        </tr>
      </thead>
      <tbody>
        {metrics.map((metric) => (
          <tr key={metric.id} data-metric-row={metric.id}>
            <th scope="row">{metric.label}</th>
            <td>{withUnit(metric.value, metric.unit)}</td>
            <td>{metric.reference === null ? '—' : `${metric.referenceKind} ${formatMetricValue(metric.reference)}`}</td>
            <td>{metric.error === null ? '—' : formatMetricValue(metric.error)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

function StationarySummary({ model, id }: { model: StationaryModel; id: string }) {
  const orders = new Map((model.convergence?.levels ?? []).map((entry) => [entry.level, entry.order]))
  return (
    <table className="qv-lab1d-summary" id={id} data-summary="stationary">
      <caption>各能级摘要</caption>
      <thead>
        <tr>
          <th scope="col">能级</th>
          <th scope="col">E / Ha</th>
          <th scope="col">参照</th>
          <th scope="col">误差</th>
          <th scope="col">节点</th>
          <th scope="col">p</th>
          <th scope="col">分类</th>
        </tr>
      </thead>
      <tbody>
        {model.levels.map((level) => {
          const energy = level.metrics.find((metric) => metric.value === level.energy)
          const order = orders.get(level.level) ?? null
          return (
            <tr key={level.level} data-summary-level={level.level}>
              <th scope="row">{level.label}</th>
              <td>{formatMetricValue(level.energy)}</td>
              <td>{energy === undefined || energy.reference === null ? '—' : formatMetricValue(energy.reference)}</td>
              <td>{energy === undefined || energy.error === null ? '—' : formatMetricValue(energy.error)}</td>
              <td>{level.nodes === null ? '—' : String(level.nodes)}</td>
              <td>{order === null ? '—' : formatFinite(order, FIXED2)}</td>
              <td>{`${level.classification === 'box' ? '盒态' : '束缚态'}${level.boxFlag ? ' · 盒' : ''}`}</td>
            </tr>
          )
        })}
      </tbody>
    </table>
  )
}

function EvolutionSummary({ model, id }: { model: EvolutionModel; id: string }) {
  const columns = [...observablePlot(model).series, ...diagnosticsPlot(model).series]
  const frames = model.times.map((_, frame) => frame).filter((frame) => frame % 10 === 0)
  return (
    <table className="qv-lab1d-summary" id={id} data-summary="evolution">
      <caption>每 10 帧摘要</caption>
      <thead>
        <tr>
          <th scope="col">帧</th>
          <th scope="col">t / (ħ/Eₕ)</th>
          {columns.map((series) => (
            <th scope="col" key={series.id}>
              {series.label}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {frames.map((frame) => (
          <tr key={frame} data-summary-frame={frame}>
            <th scope="row">{String(frame)}</th>
            <td>{formatFinite(model.times[frame], FIXED2)}</td>
            {columns.map((series) => (
              <td key={series.id}>{formatMetricValue(series.values[frame])}</td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  )
}

/**
 * The 1D detail panel (contract "C produces"): the Inspector's glass, head
 * and roving tabs 概览 / 图表 / 场景契约 / 引用. 概览 holds the selected level's
 * or the current frame's numbers and the trust card; 图表 mounts its chart
 * cards only while active and always holds the summary table the stage svg
 * is described by (a hidden panel keeps it in the DOM for that reference).
 */
export function Lab1dInspectorView({
  model,
  status,
  errorText = null,
  level,
  frame,
  overlays,
  describedBy,
  references,
  staticMode,
  roundTripMs,
  open = true,
  mobileOpen = false,
  onClose,
}: Lab1dInspectorViewProps) {
  const [active, setActive] = useState<Tab>('overview')
  const baseId = useId()
  const tabRefs = useRef<Array<HTMLButtonElement | null>>([])
  const visible = open || mobileOpen
  const tabId = (tab: Tab): string => `${baseId}-${tab}-tab`
  const panelId = (tab: Tab): string => `${baseId}-${tab}-panel`
  const onTabKey = (event: KeyboardEvent<HTMLButtonElement>, index: number): void => {
    const next = nextRovingIndex(event.key, index, TABS.length)
    if (next === undefined) return
    event.preventDefault()
    setActive(TABS[next].id)
    tabRefs.current[next]?.focus()
  }
  const selected = model?.kind === 'stationary' ? selectedLevel(model, level) : null
  const shownFrame = model?.kind === 'evolution' ? clampFrame(model, frame) : 0
  const title = model?.title ?? (status === 'loading' ? '计算中…' : '暂无数据')
  const subtitle =
    model === null
      ? status === 'error'
        ? '请求失败，没有数据可显示'
        : '等待一维数据'
      : model.kind === 'stationary'
        ? (selected?.label ?? '没有能级')
        : `帧 ${shownFrame} / ${model.times.length - 1} · t = ${formatFinite(model.times[shownFrame], FIXED2)} ħ/Eₕ`
  const energy = model === null ? undefined : model.kind === 'stationary' ? selected?.energy : model.energy0
  const timing = staticMode ? '预计算' : roundTripMs === null ? '—' : `本机往返耗时 ${formatFinite(roundTripMs, { kind: 'fixed', digits: 0 })} ms`

  return (
    <aside
      id="science-inspector"
      className={`inspector-panel qv-glass${visible ? ' is-open' : ''}${mobileOpen ? ' mobile-open' : ''}`}
      aria-label="科学详情"
      aria-hidden={!visible}
      inert={!visible}
      data-chrome=""
      data-lab1d-inspector=""
      onKeyDown={(event) => {
        if (event.key !== 'Escape' || onClose === undefined) return
        event.preventDefault()
        event.stopPropagation()
        onClose()
      }}
    >
      <div className="qv-detail-head">
        <div className="qv-detail-title">
          <h2>{title}</h2>
          <p className="qv-detail-sub">{subtitle}</p>
        </div>
        <span className="energy-pill">{formatFiniteUnit(energy, FIXED6, 'Ha')}</span>
        {onClose === undefined ? null : (
          <button type="button" className="inspector-close qv-icon-button" onClick={onClose} aria-label="关闭科学详情" title="关闭科学详情">
            <X size={17} aria-hidden="true" />
          </button>
        )}
      </div>
      <div className="inspector-tabs" role="tablist" aria-label="科学详情视图">
        {TABS.map((tab, index) => (
          <button
            type="button"
            role="tab"
            key={tab.id}
            id={tabId(tab.id)}
            ref={(node) => {
              tabRefs.current[index] = node
            }}
            aria-selected={active === tab.id}
            aria-controls={panelId(tab.id)}
            tabIndex={active === tab.id ? 0 : -1}
            className={active === tab.id ? 'active' : ''}
            onClick={() => setActive(tab.id)}
            onKeyDown={(event) => onTabKey(event, index)}
          >
            {tab.label}
          </button>
        ))}
      </div>
      <div className="inspector-body">
        <section id={panelId('overview')} className="inspector-tab-panel" role="tabpanel" aria-labelledby={tabId('overview')} hidden={active !== 'overview'}>
          {model === null ? null : model.kind === 'stationary' ? (
            <MetricTable metrics={[...(selected?.metrics ?? []), ...model.runMetrics]} caption={`${selected?.label ?? ''} 的指标`} />
          ) : (
            <>
              <MetricTable metrics={model.series.map((series) => frameMetric(series, shownFrame))} caption={`第 ${shownFrame} 帧`} />
              <MetricTable metrics={model.runMetrics} caption="整次运行" />
            </>
          )}
          {model === null ? null : <TrustCard trust={model.trust} warnings={model.warnings} deliberateDemo={model.deliberateDemo} />}
          {status === 'error' && errorText !== null ? (
            <div className="warning-card error" data-lab1d-error="">
              <AlertTriangle size={16} aria-hidden="true" />
              <span>{`请求失败 · ${errorText}`}</span>
            </div>
          ) : null}
        </section>
        <section id={panelId('charts')} className="inspector-tab-panel charts-panel" role="tabpanel" aria-labelledby={tabId('charts')} hidden={active !== 'charts'}>
          {/* Chart cards mount only while this tab is open; the summary table below stays for aria-describedby. */}
          {active === 'charts' && model !== null ? (
            <div className="qv-charts" data-lab1d-charts="">
              {model.kind === 'stationary' ? (
                <>
                  {model.convergence === null ? null : (
                    <ConvergenceChart model={model.convergence} level={level} showPoint={overlays.includes('point')} />
                  )}
                  {model.budget === null ? null : <BudgetChart model={model.budget} level={level} />}
                </>
              ) : (
                <>
                  <SeriesChart chart="observable" title="可观测量" times={model.times} frame={shownFrame} {...observablePlot(model)} />
                  <SeriesChart chart="diagnostics" title="守恒诊断" times={model.times} frame={shownFrame} showMax {...diagnosticsPlot(model)} />
                </>
              )}
            </div>
          ) : null}
          {model === null ? (
            <p className="inspector-empty" id={describedBy}>
              暂无数据表。
            </p>
          ) : model.kind === 'stationary' ? (
            <StationarySummary model={model} id={describedBy} />
          ) : (
            <EvolutionSummary model={model} id={describedBy} />
          )}
        </section>
        <section id={panelId('contract')} className="inspector-tab-panel contract-panel" role="tabpanel" aria-labelledby={tabId('contract')} hidden={active !== 'contract'}>
          <dl className="contract-list">
            {(model?.contract ?? []).map((row) => (
              <div key={row.label}>
                <dt>{row.label}</dt>
                <dd>{row.value}</dd>
              </div>
            ))}
            {model === null ? null : (
              <div>
                <dt>符号约定</dt>
                <dd>{model.signConvention}</dd>
              </div>
            )}
            <div data-timing="">
              <dt>耗时</dt>
              <dd>{timing}</dd>
            </div>
          </dl>
        </section>
        <section id={panelId('references')} className="inspector-tab-panel references-panel" role="tabpanel" aria-labelledby={tabId('references')} hidden={active !== 'references'}>
          {references.length > 0 ? (
            <div className="reference-block">
              <span>参考文献 key</span>
              {references.map((reference) => (
                <code key={reference}>{reference}</code>
              ))}
            </div>
          ) : (
            <p className="inspector-empty">当前实验尚未报告参考文献 key。</p>
          )}
        </section>
      </div>
    </aside>
  )
}
```

Append to the end of `web/src/lab.css`:

```css

/* ---- 1D lab: detail-panel tables ---- */
.qv-lab1d-metrics,
.qv-lab1d-summary { width: 100%; margin-top: 8px; border-collapse: collapse; font-size: 12px; }
.qv-lab1d-metrics caption,
.qv-lab1d-summary caption { padding-bottom: 4px; color: var(--qv-text-2); text-align: left; }
.qv-lab1d-metrics th,
.qv-lab1d-metrics td,
.qv-lab1d-summary th,
.qv-lab1d-summary td { padding: 4px 6px; border-top: 1px solid rgba(255,255,255,.08); text-align: right; }
.qv-lab1d-metrics th,
.qv-lab1d-summary th { color: var(--qv-text-2); font-weight: 400; text-align: left; }
```

- [ ] **Step 4: Register the new modules in the coverage manifest (both lists, sorted)**

Run (from the worktree root):

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && node -e "const fs=require('fs');const p='web/coverage-scope.json';const s=JSON.parse(fs.readFileSync(p,'utf8'));const add=['src/components/lab1d/Lab1dInspectorView.tsx'];for(const k of ['coverageGated','pragmaScanned']){s[k]=[...new Set([...s[k],...add])].sort()}fs.writeFileSync(p,JSON.stringify(s,null,2)+'\n');console.log(s.coverageGated.length, s.pragmaScanned.length)"
```

Expected output: `82 84` (the `coverageGated` and `pragmaScanned` lengths).

- [ ] **Step 5: Run the task's specs and watch them pass**

Run:

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && cd web && npm exec --no -- vitest run src/components/lab1d/Lab1dInspectorView.test.tsx
```

Expected: `Test Files  1 passed (1)` and `Tests  11 passed (11)`.

- [ ] **Step 6: Run the gates**

Run (from the worktree root):

```bash
set -o pipefail && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run test 2>&1 | tail -4
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run typecheck
```

Expected: the test run ends with

```text
assert-no-skips: 1725 tests in 82 spec files, all passed, 0 skipped, 0 todo.
assert-coverage-scope: this run RESOLVED the coverage config coverage-scope.json carries (provider v8, no custom provider module), captured from vitest's own resolved config by globalSetup.
assert-coverage-scope: the report lists 82 module(s), exactly matching coverage-scope.json.
assert-coverage-scope: all 82 meet the per-file thresholds (statements 90%, branches 85%, functions 90%, lines 90%), recomputed from the report this run wrote (not observed while instrumenting).
```

and `typecheck` prints nothing after its `> tsc -b --pretty false` banner and exits 0.

- [ ] **Step 7: Commit**

```bash
git add web/coverage-scope.json \
  web/src/components/lab1d/Lab1dInspectorView.test.tsx \
  web/src/components/lab1d/Lab1dInspectorView.tsx \
  web/src/lab.css
git commit -F - <<'MSG'
feat(web): 1D detail panel with trust card, lazy chart cards and summary table

Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo
MSG
```


---

### Task C16: Workbench switch and its header geometry pin

Complexity: mechanical

Spec §4.4 工作台切换: `role="radiogroup" aria-label="工作台"` with two `role="radio"` buttons `[data-workbench=hydrogen|lab1d]` labelled 「氢原子」「一维」; one tab stop on the checked segment; the arrow keys move to and select the other segment; `focusOnMount` puts focus on the checked segment when the shell remounts the switch in the other workbench's header or panel. The styleContract case pins the spec's geometry at 1181, 1280 and 1600 px: brand right edge (191 px, measured in Chromium in spec review UX-9) + the header gap + switch width + 8 ≤ the status chip's left edge, and each segment is at least 24 × 24 px (WCAG 2.2 2.5.8).

**Files:**
- Create: `web/src/components/lab1d/WorkbenchSwitch.tsx`
- Modify: `web/src/styleContract.test.ts`
- Modify: `web/src/lab.css`
- Modify: `web/coverage-scope.json`
- Test: `web/src/components/lab1d/WorkbenchSwitch.test.tsx`
- Test: `web/src/styleContract.test.ts`

**Interfaces:**
- Consumes: Existing: `test/mount`; in styleContract.test.ts the file's own `labCss`, `pixels`, `declaration` helpers.
- Produces: `WorkbenchId = 'hydrogen' | 'lab1d'`; `WorkbenchSwitchProps {value: WorkbenchId, onChange(next: WorkbenchId): void, focusOnMount?: boolean}`; `WorkbenchSwitch(props)` → `div.qv-workbench-switch[role=radiogroup][aria-label=工作台]` with `button[role=radio][data-workbench]`.

- [ ] **Step 1: Write the failing test**

File: `web/src/components/lab1d/WorkbenchSwitch.test.tsx`

```tsx
/** @vitest-environment jsdom */
import { act, createElement } from 'react'
import { describe, expect, it, vi } from 'vitest'

import { mount } from '../../test/mount'
import { WorkbenchSwitch } from './WorkbenchSwitch'

/** Run `body` in act with React's act flag on (the pattern of Inspector.test.tsx and rows.test.tsx). */
async function interact(body: () => void | Promise<void>): Promise<void> {
  const scope = globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }
  const had = 'IS_REACT_ACT_ENVIRONMENT' in scope
  const previous = scope.IS_REACT_ACT_ENVIRONMENT
  scope.IS_REACT_ACT_ENVIRONMENT = true
  try {
    await act(async () => {
      await body()
    })
  } finally {
    if (had) scope.IS_REACT_ACT_ENVIRONMENT = previous
    else delete scope.IS_REACT_ACT_ENVIRONMENT
  }
}

async function press(target: Element, key: string): Promise<KeyboardEvent> {
  const event = new KeyboardEvent('keydown', { key, bubbles: true, cancelable: true })
  await interact(() => {
    target.dispatchEvent(event)
  })
  return event
}

describe('WorkbenchSwitch', () => {
  it('is a 工作台 radiogroup of 氢原子 and 一维 with one tab stop on the checked segment', async () => {
    const tree = await mount(createElement(WorkbenchSwitch, { value: 'lab1d', onChange: () => {} }))
    const group = tree.container.querySelector('[role="radiogroup"]')!
    expect(group.getAttribute('aria-label')).toBe('工作台')
    const radios = [...group.querySelectorAll('[role="radio"]')]
    expect(radios.map((radio) => [radio.getAttribute('data-workbench'), radio.textContent, radio.getAttribute('aria-checked'), radio.getAttribute('tabindex')])).toEqual([
      ['hydrogen', '氢原子', 'false', '-1'],
      ['lab1d', '一维', 'true', '0'],
    ])
    expect(radios.every((radio) => radio.tagName === 'BUTTON')).toBe(true)
    await tree.unmount()
  })

  it('selects and focuses the other segment with the arrow keys, and ignores other keys', async () => {
    const onChange = vi.fn()
    const tree = await mount(createElement(WorkbenchSwitch, { value: 'hydrogen', onChange }))
    const hydrogen = tree.container.querySelector('[data-workbench="hydrogen"]')!
    const lab1d = tree.container.querySelector('[data-workbench="lab1d"]')!
    expect((await press(hydrogen, 'ArrowRight')).defaultPrevented).toBe(true)
    expect(onChange).toHaveBeenLastCalledWith('lab1d')
    expect(document.activeElement).toBe(lab1d)
    await press(hydrogen, 'ArrowLeft')
    expect(onChange).toHaveBeenLastCalledWith('lab1d')
    await press(hydrogen, 'ArrowDown')
    await press(hydrogen, 'ArrowUp')
    expect(onChange).toHaveBeenCalledTimes(4)
    expect((await press(hydrogen, 'Tab')).defaultPrevented).toBe(false)
    expect(onChange).toHaveBeenCalledTimes(4)
    await tree.unmount()
  })

  it('reports a click on the other segment and not on the checked one', async () => {
    const onChange = vi.fn()
    const tree = await mount(createElement(WorkbenchSwitch, { value: 'hydrogen', onChange }))
    await interact(() => {
      tree.container.querySelector('[data-workbench="hydrogen"]')!.dispatchEvent(new MouseEvent('click', { bubbles: true }))
      tree.container.querySelector('[data-workbench="lab1d"]')!.dispatchEvent(new MouseEvent('click', { bubbles: true }))
    })
    expect(onChange).toHaveBeenCalledTimes(1)
    expect(onChange).toHaveBeenCalledWith('lab1d')
    await tree.unmount()
  })

  it('puts focus on the checked segment when remounted after a switch', async () => {
    const tree = await mount(createElement(WorkbenchSwitch, { value: 'lab1d', onChange: () => {}, focusOnMount: true }))
    expect(document.activeElement).toBe(tree.container.querySelector('[data-workbench="lab1d"]'))
    await tree.unmount()
    const quiet = await mount(createElement(WorkbenchSwitch, { value: 'lab1d', onChange: () => {} }))
    expect(document.activeElement).toBe(document.body)
    await quiet.unmount()
  })
})
```

In `web/src/styleContract.test.ts`, replace exactly:

```ts
describe('self-hosted Google Sans Flex', () => {
```

with:

```ts
describe('the 1D workbench switch fits between the brand and the status chip', () => {
  // Spec §4.4 工作台切换: at >= 1181px the switch sits in the header after the
  // brand, and brand right edge + switch width + 8 must not reach the status
  // chip, which floats over the header (z 21) and swallows clicks. The brand
  // block (.qv-pill-tag) ends 191px from the left, measured in Chromium with
  // the real lab.css and font (spec review UX-9); the chip is centred and at
  // most `min(460px, 100vw - 760px)` wide above 1180px.
  const BRAND_RIGHT = 191

  it.each([1181, 1280, 1600])('at %ipx', (width) => {
    const css = labCss()
    const segment = pixels(css, '.qv-workbench-switch button', 'width')
    const switchWidth =
      2 * segment + pixels(css, '.qv-workbench-switch', 'gap') + 2 * pixels(css, '.qv-workbench-switch', 'padding') + 2
    const chipMax = /^min\((\d+)px, calc\(100vw - (\d+)px\)\)$/.exec(declaration(css, '.qv-status-chip', 'max-width'))
    expect(chipMax).not.toBeNull()
    const chipWidth = Math.min(Number(chipMax![1]), width - Number(chipMax![2]))
    const chipLeft = width / 2 - chipWidth / 2
    const headerGap = pixels(css, '.qv-header', 'gap')
    expect(BRAND_RIGHT + headerGap + switchWidth + 8).toBeLessThanOrEqual(chipLeft)
    // And each segment is a WCAG 2.2 2.5.8 target (>= 24 x 24 CSS px).
    expect(segment).toBeGreaterThanOrEqual(24)
    expect(pixels(css, '.qv-workbench-switch button', 'height')).toBeGreaterThanOrEqual(24)
  })
})

describe('self-hosted Google Sans Flex', () => {
```

- [ ] **Step 2: Run it and watch it fail**

Run:

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && cd web && npm exec --no -- vitest run src/components/lab1d/WorkbenchSwitch.test.tsx src/styleContract.test.ts
```

Expected: FAIL, because `WorkbenchSwitch.tsx` does not exist yet and the three new styleContract cases find no `.qv-workbench-switch` rule (the other 18 styleContract cases still pass). The reference run printed:

```text
Error: Failed to resolve import "./WorkbenchSwitch" from "src/components/lab1d/WorkbenchSwitch.test.tsx". Does the file exist?
Test Files  2 failed (2)
Tests  3 failed | 18 passed (21)
```

- [ ] **Step 3: Implement**

File: `web/src/components/lab1d/WorkbenchSwitch.tsx`

```tsx
import { useEffect, useRef, type KeyboardEvent } from 'react'

/** The two workbenches (the same union Part D's state/workbench.ts holds). */
export type WorkbenchId = 'hydrogen' | 'lab1d'

const SEGMENTS: readonly { id: WorkbenchId; label: string }[] = [
  { id: 'hydrogen', label: '氢原子' },
  { id: 'lab1d', label: '一维' },
]

export interface WorkbenchSwitchProps {
  value: WorkbenchId
  onChange(next: WorkbenchId): void
  /**
   * Focus the selected segment on mount. The shell remounts the switch in the
   * other workbench's header or panel after a change; this puts focus back on
   * it instead of letting it fall to <body> (spec §4.4 工作台切换).
   */
  focusOnMount?: boolean
}

/**
 * 「工作台」 radiogroup with two radio segments, 「氢原子」 and 「一维」: one tab
 * stop (the checked segment), and the arrow keys move to and select the other
 * segment, as the WAI-ARIA radio pattern does.
 */
export function WorkbenchSwitch({ value, onChange, focusOnMount = false }: WorkbenchSwitchProps) {
  const buttons = useRef<Partial<Record<WorkbenchId, HTMLButtonElement | null>>>({})

  useEffect(() => {
    if (focusOnMount) buttons.current[value]?.focus()
    // Only on mount: a later value change is the user's own click or key.
  }, []) // eslint-disable-line react-hooks/exhaustive-deps

  const onKeyDown = (event: KeyboardEvent<HTMLButtonElement>, index: number): void => {
    const step =
      event.key === 'ArrowRight' || event.key === 'ArrowDown' ? 1 : event.key === 'ArrowLeft' || event.key === 'ArrowUp' ? -1 : 0
    if (step === 0) return
    event.preventDefault()
    const next = SEGMENTS[(index + step + SEGMENTS.length) % SEGMENTS.length].id
    buttons.current[next]?.focus()
    if (next !== value) onChange(next)
  }

  return (
    <div className="qv-workbench-switch" role="radiogroup" aria-label="工作台">
      {SEGMENTS.map((segment, index) => (
        <button
          type="button"
          key={segment.id}
          role="radio"
          data-workbench={segment.id}
          aria-checked={segment.id === value}
          tabIndex={segment.id === value ? 0 : -1}
          ref={(node) => {
            buttons.current[segment.id] = node
          }}
          onClick={() => {
            if (segment.id !== value) onChange(segment.id)
          }}
          onKeyDown={(event) => onKeyDown(event, index)}
        >
          {segment.label}
        </button>
      ))}
    </div>
  )
}
```

Append to the end of `web/src/lab.css`:

```css

/* ---- 1D lab: workbench switch (header at >= 1181px, panel head at <= 1180px) ---- */
.qv-workbench-switch { display: inline-flex; flex: 0 0 auto; gap: 2px; padding: 2px; border: 1px solid var(--qv-border); border-radius: var(--qv-radius-pill); }
.qv-workbench-switch button { width: 56px; height: 28px; padding: 0; border: 0; border-radius: var(--qv-radius-pill); background: transparent; color: var(--qv-text-2); font-size: 12px; font-weight: 500; cursor: pointer; }
.qv-workbench-switch button[aria-checked="true"] { background: rgba(138,180,248,.16); color: var(--qv-accent); }
```

- [ ] **Step 4: Register the new modules in the coverage manifest (both lists, sorted)**

Run (from the worktree root):

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && node -e "const fs=require('fs');const p='web/coverage-scope.json';const s=JSON.parse(fs.readFileSync(p,'utf8'));const add=['src/components/lab1d/WorkbenchSwitch.tsx'];for(const k of ['coverageGated','pragmaScanned']){s[k]=[...new Set([...s[k],...add])].sort()}fs.writeFileSync(p,JSON.stringify(s,null,2)+'\n');console.log(s.coverageGated.length, s.pragmaScanned.length)"
```

Expected output: `83 85` (the `coverageGated` and `pragmaScanned` lengths).

- [ ] **Step 5: Run the task's specs and watch them pass**

Run:

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && cd web && npm exec --no -- vitest run src/components/lab1d/WorkbenchSwitch.test.tsx src/styleContract.test.ts
```

Expected: `Test Files  2 passed (2)` and `Tests  25 passed (25)`.

- [ ] **Step 6: Run the gates**

Run (from the worktree root):

```bash
set -o pipefail && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run test 2>&1 | tail -4
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run typecheck
```

Expected: the test run ends with

```text
assert-no-skips: 1732 tests in 83 spec files, all passed, 0 skipped, 0 todo.
assert-coverage-scope: this run RESOLVED the coverage config coverage-scope.json carries (provider v8, no custom provider module), captured from vitest's own resolved config by globalSetup.
assert-coverage-scope: the report lists 83 module(s), exactly matching coverage-scope.json.
assert-coverage-scope: all 83 meet the per-file thresholds (statements 90%, branches 85%, functions 90%, lines 90%), recomputed from the report this run wrote (not observed while instrumenting).
```

and `typecheck` prints nothing after its `> tsc -b --pretty false` banner and exits 0.

- [ ] **Step 7: Commit**

```bash
git add web/coverage-scope.json \
  web/src/components/lab1d/WorkbenchSwitch.test.tsx \
  web/src/components/lab1d/WorkbenchSwitch.tsx \
  web/src/lab.css \
  web/src/styleContract.test.ts
git commit -F - <<'MSG'
feat(web): workbench switch radiogroup with its header geometry pin

Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo
MSG
```


---

### Task C17: SVG export for 保存图像

Complexity: integration

Spec §4.4 保存图像（一维） and UX-8: the stage is painted by lab.css classes over `var(--qv-*)`, so a bare copy of its svg would lose every colour and draw lines as black blobs on no background. `serializeStageSvg` clones the svg, writes each element's computed paint and font (`fill`, `stroke`, `stroke-width`, `stroke-dasharray`, opacities, line caps and joins, `font-size`/`weight`/`style`, and `display`/`visibility` when they hide) as attributes, resolving any `var(--…)` a DOM leaves unresolved through the root's custom properties (jsdom does; browsers return resolved colours), drops `[data-export-omit]` pointer layers, puts a `#0e0f11` background rect first, and writes the xmlns (through the xmlns namespace, so it is not duplicated), pixel width and height and the font family. `stageSvgFileName` gives `quviz-1d-<exp>-<ISO time>.svg`. Part D wires the header button and toasts (「保存当前舞台为 SVG」「舞台尚未就绪，无法保存」).

**Files:**
- Create: `web/src/components/lab1d/exportSvg.ts`
- Modify: `web/coverage-scope.json`
- Test: `web/src/components/lab1d/exportSvg.test.ts`

**Interfaces:**
- Consumes: Nothing from earlier tasks (DOM APIs only).
- Produces: `resolveVariables(value: string, root: CSSStyleDeclaration, depth = 0): string | null`; `stageSvgFileName(experimentId: string, now?: Date): string`; `serializeStageSvg(svg: SVGSVGElement): string` (contract).

- [ ] **Step 1: Write the failing test**

File: `web/src/components/lab1d/exportSvg.test.ts`

```ts
/** @vitest-environment jsdom */
import { afterEach, describe, expect, it } from 'vitest'

import { resolveVariables, serializeStageSvg, stageSvgFileName } from './exportSvg'

const STYLE = `
  :root { --qv-bg: #0e0f11; --qv-accent: #8ab4f8; --qv-text: #fff; --qv-alias: var(--qv-accent);
    --qv-font: "Google Sans Flex", sans-serif; }
  svg { font-family: var(--qv-font); }
  .num { fill: none; stroke: var(--qv-accent); stroke-width: 2; }
  .ref { fill: none; stroke: var(--qv-alias); stroke-dasharray: 6 4; }
  .label { fill: var(--qv-text); font-size: 11px; }
  .gone { stroke: var(--qv-missing); }
  .hidden { display: none; }
`

function stage(): SVGSVGElement {
  const style = document.createElement('style')
  style.textContent = STYLE
  document.head.appendChild(style)
  document.body.innerHTML = `
    <div class="qv-lab1d-stage">
      <svg viewBox="0 0 800 600" width="800" height="600" role="img">
        <path class="num" d="M0,0L10,10"/>
        <path class="ref" d="M0,5L10,5"/>
        <text class="label" x="4" y="12">E = 1.0000 Ha</text>
        <line class="gone" style="stroke: var(--qv-missing)" x1="0" x2="1" y1="0" y2="1"/>
        <g class="hidden"><circle r="2"/></g>
        <rect class="qv-lab1d-hit" data-export-omit="" x="0" y="0" width="10" height="10"/>
      </svg>
    </div>`
  return document.querySelector('svg')!
}

afterEach(() => {
  document.head.innerHTML = ''
  document.body.innerHTML = ''
})

describe('resolveVariables', () => {
  const root = (): CSSStyleDeclaration => {
    stage()
    return getComputedStyle(document.documentElement)
  }

  it('replaces tokens, tokens made of tokens, and falls back when a token is missing', () => {
    const declared = root()
    expect(resolveVariables('var(--qv-accent)', declared)).toBe('#8ab4f8')
    expect(resolveVariables('var(--qv-alias)', declared)).toBe('#8ab4f8')
    expect(resolveVariables('var(--qv-missing, #123456)', declared)).toBe('#123456')
    expect(resolveVariables('rgb(1, 2, 3)', declared)).toBe('rgb(1, 2, 3)')
  })

  it('gives up (null) on a token nothing defines, a malformed var(, or runaway nesting', () => {
    const declared = root()
    expect(resolveVariables('var(--qv-missing)', declared)).toBeNull()
    expect(resolveVariables('var(oops', declared)).toBeNull()
    expect(resolveVariables('var(--qv-accent)', declared, 9)).toBeNull()
  })
})

describe('serializeStageSvg', () => {
  it('inlines the computed paint of every element and leaves no var(--', () => {
    const out = serializeStageSvg(stage())
    expect(out).not.toContain('var(--')
    expect(out).toMatch(/<path class="num" d="M0,0L10,10" fill="[^"]+"[^>]* stroke="#8ab4f8" stroke-width="2"/)
    expect(out).toMatch(/<path class="ref"[^>]*stroke="#8ab4f8"[^>]*stroke-dasharray="6 4"/)
    expect(out).toMatch(/<text class="label"[^>]*fill="#fff"[^>]*font-size="11px"/)
    expect(out).not.toMatch(/ style="/)
    for (const path of out.match(/<path [^>]*>/g) ?? []) {
      expect(path).toMatch(/ fill="/)
      expect(path).toMatch(/ stroke="/)
    }
  })

  it('puts a #0e0f11 background first, writes xmlns and the pixel size, keeps hidden things hidden, drops pointer layers', () => {
    const out = serializeStageSvg(stage())
    expect(out.match(/xmlns="http:\/\/www.w3.org\/2000\/svg"/g)).toHaveLength(1)
    expect(new DOMParser().parseFromString(out, 'image/svg+xml').querySelector('parsererror')).toBeNull()
    expect(out).toMatch(/<svg [^>]*width="800" height="600"/)
    expect(out).toMatch(/<svg [^>]*font-family="&quot;Google Sans Flex&quot;,\s?sans-serif"/)
    expect(out).toMatch(/<svg [^>]*><rect width="100%" height="100%" fill="#0e0f11"\/>/)
    expect(out).toMatch(/<g class="hidden"[^>]*display="none"/)
    expect(out).not.toContain('data-export-omit')
    expect(out).not.toContain('qv-lab1d-hit')
  })

  it('falls back to the page colour and the width attribute when neither a token nor a viewBox is there', () => {
    document.body.innerHTML = '<svg width="320" height="200"><path d="M0,0"/></svg>'
    const out = serializeStageSvg(document.querySelector('svg')!)
    expect(out).toMatch(/<svg [^>]*width="320" height="200"/)
    expect(out).toContain('<rect width="100%" height="100%" fill="#0e0f11"/>')
  })

  it('still writes a document without a window to compute styles in', () => {
    const doc = document.implementation.createDocument('http://www.w3.org/2000/svg', 'svg', null)
    const svg = doc.documentElement as unknown as SVGSVGElement
    svg.setAttribute('viewBox', '0 0 10 10')
    const out = serializeStageSvg(svg)
    expect(out).toContain('<rect width="100%" height="100%" fill="#0e0f11"/>')
    expect(out).toMatch(/width="10" height="10"/)
  })
})

describe('stageSvgFileName', () => {
  it('names the file after the experiment and a colon-free ISO time', () => {
    expect(stageSvgFileName('free-packet', new Date('2026-09-26T12:34:56.789Z'))).toBe(
      'quviz-1d-free-packet-2026-09-26T12-34-56.789Z.svg',
    )
  })
})
```

- [ ] **Step 2: Run it and watch it fail**

Run:

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && cd web && npm exec --no -- vitest run src/components/lab1d/exportSvg.test.ts
```

Expected: FAIL, because the module under test does not exist yet (vitest words it `Cannot find module …` in the node environment and `Failed to resolve import …` under jsdom). The reference run printed:

```text
Error: Failed to resolve import "./exportSvg" from "src/components/lab1d/exportSvg.test.ts". Does the file exist?
Test Files  1 failed (1)
Tests  no tests
```

- [ ] **Step 3: Implement**

File: `web/src/components/lab1d/exportSvg.ts`

```ts
/**
 * 「保存图像」 for the 1D stage (spec §4.4): the stage is styled by lab.css
 * classes over var(--qv-*) tokens, so a bare copy of its svg would lose every
 * colour, render filled black blobs for lines and sit on no background. This
 * writes the computed paint of every element onto the element itself.
 */

/** Presentation properties copied from the computed style onto each element. */
const PAINT = [
  'fill',
  'fill-opacity',
  'stroke',
  'stroke-width',
  'stroke-dasharray',
  'stroke-opacity',
  'stroke-linecap',
  'stroke-linejoin',
  'opacity',
  'font-size',
  'font-weight',
  'font-style',
] as const

const SVG_NS = 'http://www.w3.org/2000/svg'

/** The page background, `--qv-bg`, used when the root does not declare it. */
const BACKGROUND = '#0e0f11'

/**
 * `value` with every var(--name[, fallback]) replaced by the root's custom
 * property (recursively, for tokens defined through other tokens), or by the
 * fallback; null when some variable resolves to nothing.
 */
export function resolveVariables(value: string, root: CSSStyleDeclaration, depth = 0): string | null {
  if (!value.includes('var(')) return value
  if (depth > 8) return null
  const match = /var\(\s*(--[\w-]+)\s*(?:,\s*([^()]*(?:\([^()]*\))?[^()]*))?\)/.exec(value)
  if (match === null) return null
  const declared = root.getPropertyValue(match[1]).trim()
  const replacement = declared !== '' ? declared : (match[2]?.trim() ?? '')
  if (replacement === '') return null
  return resolveVariables(value.replace(match[0], replacement), root, depth + 1)
}

/** `quviz-1d-<exp>-<ISO time>.svg`, with ':' replaced (Windows refuses it in file names). */
export function stageSvgFileName(experimentId: string, now: Date = new Date()): string {
  return `quviz-1d-${experimentId}-${now.toISOString().replaceAll(':', '-')}.svg`
}

/**
 * A standalone SVG document of the stage: every visible element carries its
 * computed paint and font as attributes (no var(--…) survives), pointer-only
 * layers (`[data-export-omit]`) are dropped, a `#0e0f11` background rect is
 * the first child, and the root has xmlns and pixel width / height.
 */
export function serializeStageSvg(svg: SVGSVGElement): string {
  const clone = svg.cloneNode(true) as SVGSVGElement
  const view = svg.ownerDocument.defaultView
  const originals = [svg, ...svg.querySelectorAll('*')]
  const copies = [clone, ...clone.querySelectorAll('*')]
  const root = view === null ? null : view.getComputedStyle(svg.ownerDocument.documentElement)
  if (view !== null && root !== null) {
    originals.forEach((element, index) => {
      const style = view.getComputedStyle(element)
      const copy = copies[index]
      for (const property of PAINT) {
        const raw = style.getPropertyValue(property).trim()
        const value = raw === '' ? null : resolveVariables(raw, root)
        if (value !== null && value !== '') copy.setAttribute(property, value)
      }
      if (style.getPropertyValue('display') === 'none') copy.setAttribute('display', 'none')
      if (style.getPropertyValue('visibility') === 'hidden') copy.setAttribute('visibility', 'hidden')
      const inline = copy.getAttribute('style')
      if (inline !== null && inline.includes('var(')) copy.removeAttribute('style')
    })
    const family = resolveVariables(view.getComputedStyle(svg).getPropertyValue('font-family').trim(), root)
    if (family !== null && family !== '') clone.setAttribute('font-family', family)
  }
  for (const element of clone.querySelectorAll('[data-export-omit]')) element.remove()
  const viewBox = svg.viewBox.baseVal
  const width = viewBox !== null && viewBox.width > 0 ? viewBox.width : Number(svg.getAttribute('width') ?? 0)
  const height = viewBox !== null && viewBox.height > 0 ? viewBox.height : Number(svg.getAttribute('height') ?? 0)
  // Through the xmlns namespace, so the serializer merges it with the element's own namespace declaration.
  clone.setAttributeNS('http://www.w3.org/2000/xmlns/', 'xmlns', SVG_NS)
  clone.setAttribute('width', String(width))
  clone.setAttribute('height', String(height))
  const background = svg.ownerDocument.createElementNS(SVG_NS, 'rect')
  background.setAttribute('width', '100%')
  background.setAttribute('height', '100%')
  background.setAttribute('fill', (root === null ? '' : resolveVariables('var(--qv-bg)', root)) || BACKGROUND)
  clone.insertBefore(background, clone.firstChild)
  return new XMLSerializer().serializeToString(clone)
}
```

- [ ] **Step 4: Register the new modules in the coverage manifest (both lists, sorted)**

Run (from the worktree root):

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && node -e "const fs=require('fs');const p='web/coverage-scope.json';const s=JSON.parse(fs.readFileSync(p,'utf8'));const add=['src/components/lab1d/exportSvg.ts'];for(const k of ['coverageGated','pragmaScanned']){s[k]=[...new Set([...s[k],...add])].sort()}fs.writeFileSync(p,JSON.stringify(s,null,2)+'\n');console.log(s.coverageGated.length, s.pragmaScanned.length)"
```

Expected output: `84 86` (the `coverageGated` and `pragmaScanned` lengths).

- [ ] **Step 5: Run the task's specs and watch them pass**

Run:

```bash
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && cd web && npm exec --no -- vitest run src/components/lab1d/exportSvg.test.ts
```

Expected: `Test Files  1 passed (1)` and `Tests  7 passed (7)`.

- [ ] **Step 6: Run the gates**

Run (from the worktree root):

```bash
set -o pipefail && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run test 2>&1 | tail -4
export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm --prefix web run typecheck
```

Expected: the test run ends with

```text
assert-no-skips: 1739 tests in 84 spec files, all passed, 0 skipped, 0 todo.
assert-coverage-scope: this run RESOLVED the coverage config coverage-scope.json carries (provider v8, no custom provider module), captured from vitest's own resolved config by globalSetup.
assert-coverage-scope: the report lists 84 module(s), exactly matching coverage-scope.json.
assert-coverage-scope: all 84 meet the per-file thresholds (statements 90%, branches 85%, functions 90%, lines 90%), recomputed from the report this run wrote (not observed while instrumenting).
```

and `typecheck` prints nothing after its `> tsc -b --pretty false` banner and exits 0.

- [ ] **Step 7: Commit**

```bash
git add web/coverage-scope.json \
  web/src/components/lab1d/exportSvg.test.ts \
  web/src/components/lab1d/exportSvg.ts
git commit -F - <<'MSG'
feat(web): standalone SVG export of the 1D stage with inlined paint

Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo
MSG
```


---

## Self-review

**Spec coverage (spec §4.4, §5, §7 Web 单测, and contracts "C produces"):**

| Requirement | Where |
|---|---|
| `axes.ts` gains `logScale`, `logTicks`, `symlogScale`; log floor 1e-16, 0 and 1e-39 on the floor, hollow, no NaN | C1, C4 (floor markers), C5 |
| `model.ts` contract types, `plotRect`, `headlinesFor`, `ExperimentOption`, `ParameterControl`; headline resolution level → run → frame series | C2 |
| 可绘区 = viewport minus chrome; strip, chips, axes, walls inside it; embed 686 × 429 and 360 × 450; 1600 × 900, 1280 × 800, 1180 × 800, 390 × 844 | C3 (layout), C9 (rendered geometry, all views, all overlays) |
| Warning strip in the stage (also in embeds), ⚠ + first warning + demo note + 「另有 n 条」, `data-lab1d-warning` | C3, C9 |
| x axis over the whole box; physical / computational / periodic walls in words; V(x) exact steps | C7 |
| Line styles: numeric solid, reference dashed 6 4, box state dotted 1 3 + 「盒态」, ⟨H⟩ dash-dot labelled, 触墙 amber triangle + word | C4 (classes), C7, C8, C12, C13 |
| ≤ 3 headline chips, run values qualified by time, `[data-headline]` | C2 (`headlinesFor`, `headlineQualifier`), C3, C9 |
| Sign-convention note with ψ; complex ring \|ψ\|² solid, Re/Im dashed | C7 |
| `data-scene-ready` = identity when drawn and ready; not focusable `role=img`; `<desc>` not per frame; paths memoised per frame | C9, C8 |
| `levels`: lines between turning points, faint outside; common arbitrary ψ scale 「纵向比例任意」; crowded → selected only; 「盒」 | C7 |
| `state`, `convergence` (true filled, Richardson hollow, slope 2, p), `budget` (three symlog bars, note) | C7, C5, C6 |
| Overlays `ref`, `grid` (≥ 4 px), `turning`, `forbidden`, `point`; `re`/`im` disabled under 6 points per wavelength with the reason | C7, C5, C8, C3 (`overlayReason`) |
| `density`: fixed y range, V on the right energy axis, ⟨H⟩, ⟨x⟩ ± σₓ, region probabilities | C8 |
| `observable`: ⟨x⟩; barrier P_R and Φ with T̄ and T(E₀) as two labelled rules; double well P_R with its two-level reference and predicted period | C4 |
| `diagnostics`: fixed [1e-16, max(1, 10 × largest threshold)], thresholds, frame cursor, 「≤ 1e-16」, split-operator 「O(Δt²) 起伏，不是漂移」, each curve's maximum | C4 |
| Detail panel four tabs, trust card rows `[data-metric][data-state]`, charts mounted only when active, summary table as the stage's description, contract with 耗时 | C10, C15 |
| Time pill: stationary sentence; finite clock readout; 0.5×/1×/2×, 12 fps; stop at end + 重播; never autoplay; reduced motion plays; `data-edge-frame` + aria-valuetext; compact embed form | C12 |
| Keys only on their own controls (scrubber, level listbox, workbench radiogroup); no document shortcuts | C11, C12, C16 |
| Controls: experiments by chapter; live lattice sliders; static index sliders with `aria-valuetext`; chips ≤ 3; not-precomputed reason slot; views; overlays; level list | C14 |
| Touch targets ≥ 24 × 24 CSS px without resizing shared 3D classes | C7 (hit bands), C11 (28 px options), C12, C16 (styleContract pin) |
| Workbench switch radiogroup, focus on remount, styleContract geometry at 1181 / 1280 / 1600 px | C16 |
| Legend ≤ 194 px listing only visible styles | C13 |
| SVG export: computed styles inlined, background rect, xmlns, pixel size, no `var(--`, hover layers removed, file name | C17 |
| lab.css classes over existing tokens, no styles.css change, nothing before the first `.inspector-panel` / `.legend` rules, styleContract green | every CSS step; C16 adds its pin |
| Every module in both coverage lists at 90/85/90/90; no type-only module | every task's Step 4 and gates |

**Not in Part C (by the contract's ownership):** the adapter from payload to view model, stores, URL grammar, the shell's overlay composition and insets arithmetic, header placement of the switch, save-image button and toasts, the static not-precomputed text, fetching and debouncing (Part D); `quviz-figure.js` and textbook captions (Part E); the Pages, fullstack and visual suites (Part F).

**Placeholder scan:** every code step is the full file or an exact quoted replacement; every command has its expected output, measured on `3e7524a` with this code.

**Type consistency:** names used by later tasks are exactly those listed in each earlier task's **Produces** line; the replay described below applied the tasks in order from this document and ran both gates after each one.

**How this plan was verified:** every code block was run. The plan text itself was replayed task by task in a throwaway worktree of `3e7524a`: Step 1 blocks applied, Step 2 command run (the quoted failure is its output), Step 3 blocks applied, Step 4 command run, Step 5 and Step 6 commands run (the quoted counts are their output), and each commit's `git add` list checked to leave no untracked or unstaged file behind.

## Contract questions

These are places where the contracts file is silent or where this plan had to add a name another part must know. Part C plans against the contract as written; each item proposes an amendment for the contracts owner.

1. **Headline number format and a raw value hook.** The stage prints every headline as `formatMetricValue(value)` — 4 decimals for |v| in [1e-3, 1e3), else 4-significant-digit exponential (`30.7821`, `0.0760`, `-0.0012`, `5.020e-5`) — with the unit and, when present, `（<reference_kind> <reference>）`, and each `[data-headline=<id>]` also carries `data-value="<String(value)>"`. Spec §7 Pages e2e requires "登记的题注字面量出现在舞台文本中": the textbook captions (Part E) must therefore quote stage numbers in exactly this format, or Part F must compare `data-value` numerically. *Proposed amendment:* add to "C produces" — "`[data-headline]` carries `data-value`; headline text uses `formatMetricValue`; caption literals quote that text."
2. **Metric and series ids Part C reads beyond the contract.** (a) The `forbidden` overlay labels its shading with the selected level's metrics `forbidden_probability` and `decay_length` when present (spec §4.4 "显示服务端的禁区概率与 1/κ"); the contract names no metric ids. (b) The `observable` view draws the run-scope metrics listed in `headline_metric_ids.observable` as rules: unit `hbar/hartree` → a vertical rule (the double well's predicted period); the series' unit → a dashed horizontal rule at the metric's reference, else at its value. For the barrier, B's catalogue must therefore list the P_T metric (with reference T̄, `reference_kind` 动量平均透射率) and a T(E₀) metric there; for the double well, a period metric. *Proposed amendment:* list these ids and the rule in "B produces … Headline resolution".
3. **Scheme of an evolution.** `EvolutionModel` has no scheme field; C infers split-operator from the absence of the `time_step` trust id (contract: "`time_step` (CN only)"). *Proposed amendment:* add `scheme: 'crank-nicolson' | 'split-operator'` to `EvolutionModel` (C would then read it instead).
4. **References.** `CommonModel` has no `references`, but the 引用 tab lists `metadata.references` (spec §4.4). `Lab1dInspectorView` takes `references: readonly string[]` as a prop. *Proposed amendment:* either keep the prop (D passes `metadata.references`) or add `references` to `CommonModel`.
5. **Summary table mounting.** The contract says the 图表 tab "mounts only while active and holds the summary table with `id` = `describedBy`". Taken literally, the stage's `aria-describedby` would point at nothing whenever another tab is open. C mounts the chart cards only while 图表 is active and keeps the summary table always rendered inside the (hidden) 图表 panel. *Proposed amendment:* "chart cards mount only while active; the summary table is always present in the 图表 panel".
6. **Props and names this plan defines that D must use.** `Lab1dControlsView` props (`selection: Lab1dSelection {experimentId, view, level}`, `views: readonly string[]`, `overlays: readonly OverlayOption[] {id, active, reason}`, `levels?`, `staticMode`, `notPrecomputed?`, `open?`, `headSlot?`, `onOpenChange?`, `onExperiment`, `onParameter(id, value)`, `onView`, `onOverlay(id, active)`, `onLevel`); `ParameterControl.domain` (`lattice` or `values`) and `valueTexts`; `Lab1dInspectorView` props (C15); `Lab1dLegend {model, view, overlays, defaultExpanded?}`; `WorkbenchSwitch {value, onChange, focusOnMount?}` (`WorkbenchId` is the same union as D's `workbench`); `overlayReason(model, overlay, frame, plotWidth)` for `OverlayOption.reason`; `stageSvgFileName(exp, now)`; `useFiniteClock` returns the contract shape and `ClockSpeed` is `0.5 | 1 | 2`. *Proposed amendment:* record these in "C produces".
7. **A module outside `components/lab1d/`.** `web/src/test/lab1dFixtures.ts` is a gated test-support module (like `src/test/mount.tsx`), shared by every lab1d spec and usable by D's specs. The contract's "All modules sit under `web/src/components/lab1d/`, except the charts" does not mention it. *Proposed amendment:* allow it.
8. **A 3D module touched.** `Legend.tsx` gains `export` on `LegendFrame` and an optional `className` (no behaviour change for the 3D legend), so the 1D legend reuses the frame instead of duplicating it. *Proposed amendment:* note it under C's scope.
9. **Insets.** The contract gives D the insets ("Stage insets come from lab.css layout tokens and the open/closed state of the panels"). C's geometry specs use the arithmetic of spec-review UX-1 (`STAGE_VIEWPORTS` in the fixtures: panels 352 / 392 px, header 64, desktop time pill 160, phone 100 / 150, drawer bottom 591, embed 106 / 80 with the compact pill). D may reuse the numbers; if D's measured insets differ, the stage still stays inside whatever `plotRect` they give — that is what C9 proves.
10. **Loading time pill.** With `model === null` the time pill renders `data-time-kind="stationary-1d"` with 「正在载入一维数据」 and no controls (the contract lists only `finite | stationary-1d`). *Proposed amendment:* state it, or add a third kind.
11. **Detail panel id.** `Lab1dInspectorView` keeps `id="science-inspector"` so the shell's existing opener (`aria-controls="science-inspector"`) works; only one of the two panels may be mounted at a time.
