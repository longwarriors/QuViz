# Part D — Web wiring of the one-dimensional lab Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Wire Part B's `/api/one-d/*` routes and Part C's SVG components into a working "一维" workbench of the lab — types, request spelling, validated fetchers, payload → view model, stores, the 1D deep-link grammar, the static-site overlay and enumerator (1292 keys), the shell branch (no canvas in 1D), the workbench switch, embed mode and save-as-SVG — without changing any 3D behaviour, request ledger or pixel baseline.

**Architecture:** The current workbench is a zustand store (`state/workbench.ts`); the URL only serialises it, and the 3D `SceneMode` stays binary (spec D15). Data flows `requests.ts` (one spelling) → `client.ts` + `lab1dContract.ts` (validated at the wire) → `lab1dAdapter.ts` (payload → Part C's `Lab1dModel`) → `useLab1dAsset` (fetch, abort, debounce, round trip) → `Lab1dWorkbench` (SVG stage in `.qv-stage` + glass chrome through a shared `ShellOverlay`). The static site is answered by `lab1dCapability.ts` from the manifest key set, and the build-time enumerator walks the same catalogue with the same request builders. `App.tsx` mounts exactly one workbench: in 1D no `WebGLGate`/`OrbitalCanvas`, 3D `TimePill`/`Legend`/`SearchPill` or `useCatalogs()` exists (spec D16/D17).

**Tech Stack:** React 19.2.8, zustand 5.0.14, TypeScript 5.9.2 (strict), vitest 3.2.7 + jsdom 30 (`@vitest-environment jsdom` per spec), vite 8 / vite-node, lucide-react 1.33. No new npm or Python dependencies.

**Spec:** `design/specs/2026-09-26-m2-1d-lab-design.md` (§3 D2, D11, D12, D15–D17, D20, D23, D26; §4.3; §4.4; §5; §7 "Web 单测") · **Contracts (binding):** `design/plans/2026-09-26-contracts.md` ("B produces", "C produces", "D produces").

## Global Constraints

- **Round 2.** D runs in `/c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d` on branch `feat/m2-part-d`, cut from `feat/m2-1d-lab` after the Python lane (A+B) and Part C merged. If the orchestrator put the worktree elsewhere, replace that prefix in every command of this plan. Every command is Git Bash; the working directory resets between calls, so every command starts with its own `cd`.
- **Node:** every `npm`/`node` command is prefixed `export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && ` (engine-strict; the global Node 24.14.1 cannot run `npm ci`). Direct vitest and tsc run from `web/`: `cd …/web && npm exec --no -- vitest run <spec>`.
- **Consumed from B (must exist before D1):** `components['schemas']['OneDExperiment' | 'OneDStationaryPayload' | 'OneDEvolutionPayload']` in `web/src/api/schema.gen.ts`; the fixtures `tests/fixtures/visual/catalog-one-d.json`, `one-d-infinite-well-dx0.25.json`, `one-d-free-packet-small.json`; `StaticSpec.one_d: { experiments: readonly string[] }` parsed (required) by `web/src/api/staticCatalog.ts`, and `web/tools/fixtures/spec.json` carrying `one_d`.
- **Consumed from C (must exist before D1):** under `web/src/components/lab1d/`: `model.ts` (every type of contracts "C produces", `plotRect`, `headlinesFor`, `ExperimentOption`, `ParameterControl`), `Lab1dStage.tsx`, `Lab1dTimePill.tsx`, `useFiniteClock.ts`, `Lab1dControlsView.tsx`, `Lab1dLegend.tsx`, `Lab1dInspectorView.tsx`, `WorkbenchSwitch.tsx`, `exportSvg.ts`. The contract leaves several of their props open; the table "Part C props this plan assumes" below is what D passes. **Never edit a Part C module.** Where C's actual prop names differ, adapt D's call site and D's test probes (D12 Step 1, D13 Step 1, D14 Step 1 do this check) and record every difference in the commit message.
- **Names are contract names.** Experiment ids, parameter ids and order, view and overlay ids, `LAB1D_FIXED_KEYS`, `ONE_D_CATALOG_REQUEST`, `oneDStationaryRequest`, `oneDEvolutionRequest`, `fetchOneDCatalog`, `fetchOneDStationary`, `fetchOneDEvolution`, `lab1dContract.ts`, `lab1dAdapter.ts`, `useLab1dStore.ts`, `workbench.ts` are spelled exactly as `2026-09-26-contracts.md` prints them.
- **Request spelling:** `exp` first, then every parameter of the experiment in catalogue order, each `String(value)`; a missing value throws (never defaulted). Every 1D key must match the SPA's `REQUEST_KEY` (`/^\/api\/[a-z-]+\/[a-z-]+(?:\?\S*)?$/`).
- **URL grammar (contracts "Deep-link grammar for 1D"):** keys `embed, mode, exp, <every parameter in catalogue order>, level, frame, view, ov`; `mode=lab1d`; `level` always for stationary; `frame` only while paused and only when ≠ 0; `view` always; `ov` omitted when empty, else catalogue order joined by `,` (URLSearchParams writes `%2C`). Parsing is tolerant; a 1D link is applied only after the 1D catalogue loaded, and the hash is not written while waiting. Only the active workbench's store is serialised.
- **Shell (spec D16/D17, §4.4):** in 1D, `.qv-stage` holds only the 1D stage (0 `<canvas>`); no 3D `TimePill`, `Legend`, `SearchPill`, `useCatalogs()`, `WebGLGate` or `OrbitalCanvas` is mounted; the 3D catalogues load on the first switch to 3D. `sceneFailure` belongs to 3D only (a trip to 1D neither reads nor clears it). Every direct child of `.qv-overlay` carries `data-chrome=""`; `.qv-stage` and its descendants never do (except the failure notices, as in 3D today). The five-case `span[data-status]` precedence of `StatusChip` is unchanged.
- **Static misses** show `NOT_PRECOMPUTED_DETAIL` verbatim, followed by 「最近的预计算组合：…」, and make no request.
- **Styles:** only `web/src/lab.css`, appended at the end, reusing tokens; never `styles.css`; no new rule for `.inspector-panel` or `.legend`.
- **Modules:** `.ts`/`.tsx` only; no type-only module (types live next to runtime code, or in `api/types.ts`); each new `web/src` module is inserted, in JavaScript default sort order and without duplicates, into **both** `coverageGated` and `pragmaScanned` of `web/coverage-scope.json` in the task that creates it, and reaches per-file 90/85/90/90.
- **Specs:** no JSX in test files (build elements with `createElement`); jsdom specs read fixtures with `resolve(process.cwd(), '..', 'tests', 'fixtures', 'visual', name)` (Vite rewrites `new URL(<template>, import.meta.url)` into an asset glob under jsdom and fails with "Denied ID"); node-environment specs may use `new URL(…, import.meta.url)`. Zero skips, no `.only`/`.todo`.
- **Out of scope:** `GuideDialog` (Part F), anything under `docs/` (Part E), Python (A/B), the Playwright suites. `npm run test:fullstack`, `npm run test:pages` and `pwsh scripts/visual-docker.ps1` are NOT run in this worktree; Part F runs them (commands in "Deferred to Part F").
- **Before every commit** (CLAUDE.md "提交前", web): `npm run test` and `npm run typecheck` from `web/`, both exit 0. Commit messages are conventional and end with a blank line and `Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo` (two `-m` flags produce exactly that). Never commit on `master`.
- **Edits are located by quoted content**, never by line number alone: A and C merged before D, so line numbers moved.

## Review Focus

1. **A 1D link opened on the static site with a value only the live lattice has** (a reader copies `#mode=lab1d&exp=infinite-well&width=3.5&…` from `quviz serve` into the textbook site): the lab must keep the value, make no request, and say `NOT_PRECOMPUTED_DETAIL` + 「最近的预计算组合：…」 in the status chip and to the controls — never a blank stage or an error. Pinned by D4 (`lab1dAvailability`), D7 (`keeps a live-lattice value…`), D8 (`refuses, without a request…`), D12 (`says why a static combination is missing…`).
2. **Back/forward or an edited hash while the 1D catalogue is still loading:** the newest hash wins; a stale catalogue answer must neither apply the old link nor rewrite the address bar, and an unbound binding must stop. Pinned by D7 (`goes back to the hydrogen workbench on a 3D hashchange, and a newer hash beats a stale catalogue`, `stops following 1D links after unbind`, `leaves the link in the address bar when the catalogue cannot load`).
3. **Playback running when the selection changes from outside** (a hashchange to another frame, a new experiment): the clock stops, the new frame stays, and the URL gains the frame only once paused. Pinned by D10 (`stops the clock when a link or a new experiment pauses the store…`) and D7 (`never lets a 3D store change rewrite a 1D hash, and writes every 1D change`).
4. **A machine without WebGL (a textbook iframe on a locked-down PC):** a 1D page never probes WebGL or mounts a canvas, and a 3D failure never becomes the 1D status. Pinned by D13 (`draws the SVG stage instead of the 3D scene…`, `keeps a missing WebGL to the 3D workbench, and offers the 1D lab…`, `does not let a 3D crash leak into 1D…`).
5. **A payload from a mismatched server build** (120 frames, a headline id naming nothing, an edge series between physical walls, a wavefunction one node short): a Chinese contract error in the status chip, never a plausible wrong picture, and the last good picture kept. Pinned by D2 (mutation tables) and D8 (`keeps the last picture while the next loads, and after a failure`).

## File Structure

| Module | Responsibility | Task |
|---|---|---|
| `web/src/api/types.ts` (modify) | `OneDExperiment`, `OneDStationaryPayload`, `OneDEvolutionPayload` aliases of the generated schema, plus indexed-access element types | D1 |
| `web/src/api/requests.ts` (modify) | `ONE_D_*_ROUTE`, `ONE_D_CATALOG_REQUEST`, `oneDStationaryRequest`, `oneDEvolutionRequest`, `oneDRequest`, `OneDValue(s)` | D1 |
| `web/src/api/lab1dContract.ts` (new) | runtime validation of the catalogue and both payloads; `Lab1dContractError` | D2 |
| `web/src/api/client.ts` (modify) | `fetchOneDCatalog`, `fetchOneDStationary`, `fetchOneDEvolution` | D2 |
| `web/src/api/lab1dAdapter.ts` (new) | payload → `Lab1dModel`; display units; scene-contract rows; convergence and budget models; references; timing text | D3 |
| `web/src/api/lab1dCapability.ts` (new) | live lattice, static stops, cartesian static combinations, nearest combination, static availability, `ParameterControl`s | D4 |
| `web/src/api/capability.ts` (modify) | `hasStaticEntry(key)` | D4 |
| `web/src/api/staticEnumeration.ts`, `web/tools/static-requests.ts` (modify), `web/src/api/staticCatalog.ts` (export `REQUEST_KEY`) | the 4th catalogue and the 50 1D keys (1292 total) | D5 |
| `web/src/state/workbench.ts` (new) | `useWorkbenchStore`: `'hydrogen' \| 'lab1d'` | D6 |
| `web/src/state/useLab1dStore.ts` (new) | the 1D selection `{experimentId, values, level, frame, view, overlays, playing, speed}` | D6 |
| `web/src/state/lab1dCatalog.ts` (new) | one `/api/one-d/catalog` request per page | D6 |
| `web/src/state/urlState.ts` (modify) | 1D grammar, `LAB1D_FIXED_KEYS`, catalogue deferral, writer dispatched by workbench | D7 |
| `web/src/components/EmbedBar.tsx` (modify) | `embedLabHref` dispatched on `mode` | D7 |
| `web/src/components/useLab1dAsset.ts` (new) | fetch / abort / status / 300 ms live debounce / round trip; chip and stage status | D8 |
| `web/src/components/lab1dLayout.ts` (new) | stage insets measured from the open chrome | D9 |
| `web/src/components/useLab1dClock.ts` (new) | bridges C's `useFiniteClock` and the store-held frame | D10 |
| `web/src/components/ShellOverlay.tsx` (new), `LoadingOverlay.tsx` (modify), `App.tsx` (modify) | the overlay both workbenches share | D11 |
| `web/src/components/Lab1dWorkbench.tsx` (new) | the 1D stage and chrome; the only module that calls Part C components | D12 |
| `web/src/App.tsx`, `WebGLGate.tsx` (modify) | the workbench branch; `sceneFailure` 3D-only; 「改看一维实验室」 | D13 |
| `web/src/components/Header.tsx`, `ControlPanel.tsx`, `ShellOverlay.tsx`, `App.tsx`, `web/src/lab.css`, `web/src/styleContract.test.ts` (modify) | workbench switch placement, focus, geometry | D14 |
| `web/src/components/lab1dCapture.ts` (new), `Header.tsx` (modify) | save the stage as SVG | D15 |

Dependency order: D1 → D2 → D3 → D4 → D5; D6 (needs D4) → D7; D8 (D2–D4); D9; D10 (D6); D11; D12 (D6–D11); D13 (D12); D14 (D13); D15 (D6, D14); D16.

## Copy deck (new Chinese strings; the only source for new copy)

| Where | Text |
|---|---|
| Request builder errors | `一维实验 {id} 的请求缺少参数 {parameter}。` · `一维实验 {id} 是{定态/演化}实验，不能请求 {route}。` |
| Payload validation | prefix `一维载荷 {path} ` + the expectation (e.g. `必须恰有 {n} 个元素，实际 {m} 个。`) |
| Enumerator | `静态目录规格引用了服务端目录中不存在的一维实验 {id}。` |
| Static miss | `{NOT_PRECOMPUTED_DETAIL}最近的预计算组合：{label} = {value} {unit}，…。` · `{NOT_PRECOMPUTED_DETAIL}目录没有收录这个一维实验。` |
| Parameter value text | `{label} = {value} {unit}` and, for a grid spacing whose box is a parameter, `（N = {n}）` |
| Status chip kind | `一维实验` (reads `一维实验暂不可用 · {reason}`) |
| Catalogue failure | `一维实验目录无法加载：{message}` · loading `正在载入一维实验目录…` |
| Stage failure | `一维舞台无法显示` (status `一维舞台无法显示：{message}`) |
| Loading card detail (1D) | `求解或读取载荷 · 校验 · SVG 绘制` |
| Detail panel (1D) | subtitle `一维定态` / `一维演化` / `等待已验证的一维载荷`; title fallback `计算中…` / `暂无资产` |
| Scene-contract rows | `边界` `计算盒` `格点数 N` `Δx` `显示步长` `取势规则` `跳变在格点上` `本征求解器` \| `格式` `Δt` `每帧步数` `总步数` `帧数` `运行时长` `E_ref` `初态 ⟨H⟩` · `符号约定` `参照种类` `耗时` |
| Timing | `预计算` · `本机往返耗时 {ms} ms` |
| WebGL notice | button `改看一维实验室` |
| Save image | title `保存当前舞台为 SVG`; toast `舞台尚未就绪，无法保存` (success toast unchanged `图像已保存`) |

## Part C props this plan assumes

The contract fixes some Part C props verbatim and leaves others as `on…` or unstated. D passes exactly this; the open ones are proposed in "Contract questions" Q1–Q3.

| Part C export (`web/src/components/lab1d/…`) | What D passes / relies on | In the contract? |
|---|---|---|
| `Lab1dStage` | `{ model, view, overlays, level, frame, insets, onSelectLevel(level), status: 'loading'\|'ready'\|'error', describedBy }`; root `[data-lab1d-stage][data-scene-ready]`, an `<svg>` inside | verbatim |
| `Lab1dTimePill` | `{ model, frame, playing, speed, compact, onFrame, onPlay, onPause, onReplay, onSpeed }` | verbatim |
| `useFiniteClock(frameCount)` | `{ frame, playing, speed, play, pause, replay, seek, setSpeed }` with: `seek(f)` clamps and leaves `playing` as it is; `play()` starts from the current frame; playback stops by itself on the last frame; `replay()` = frame 0 and play; `pause()` stops | signature only (Q3) |
| `Lab1dControlsView` | `{ experiments: ExperimentOption[], selection: { experimentId, view, overlays, level }, parameters: ParameterControl[], views: string[], overlays: string[], levels?: LevelModel[], staticMode, notice: string \| null, onExperiment(id), onParameter(id, value), onView(view), onOverlay(id, on), onLevel(level) }`; renders the 实验/参数/显示 groups only — D owns the `aside.qv-controls` frame, head and 调节 button | partly (Q1) |
| `ExperimentOption` (model.ts) | `{ id, title, chapter, kind }` | name only (Q1) |
| `ParameterControl` (model.ts) | `{ id, label, unit, presentation: 'slider'\|'chips', options: (number\|string)[], optionTexts: string[], index }` (`index` −1 = not a stop) | name only (Q1) |
| `Lab1dLegend` | `{ model, view, overlays, defaultExpanded }`; root `.legend[data-chrome][data-expanded]` | root only (Q1) |
| `Lab1dInspectorView` | `{ model, view, level, frame, references: string[], describedBy }`; the tabs and bodies only — D owns `aside#science-inspector` and its head | tabs only (Q1, Q2) |
| `WorkbenchSwitch` | `{ value: 'hydrogen'\|'lab1d', onChange(next) }`; `[role=radiogroup]` with `[data-workbench]` segments; fits a 132 px slot | ARIA only (Q1) |
| `serializeStageSvg(svg)` | returns the standalone SVG text | verbatim |

---

### Task D1: 1D wire types and the one request spelling

Complexity: mechanical

**Files:**
- Modify: `web/src/api/types.ts` (append at the end)
- Modify: `web/src/api/requests.ts` (the type import at the top; a new block after `SUPERPOSITION_CATALOG_REQUEST`)
- Test: `web/src/api/requests.test.ts` (imports; a new `describe` appended)

**Interfaces:**
- Consumes: `components['schemas']['OneDExperiment' | 'OneDStationaryPayload' | 'OneDEvolutionPayload']` (Part B, generated); `tests/fixtures/visual/catalog-one-d.json` (Part B).
- Produces (later tasks rely on these exact names):
  - `web/src/api/types.ts`: `OneDExperiment`, `OneDStationaryPayload`, `OneDEvolutionPayload`, `OneDPayload` (their union), `OneDParameter` (= `OneDExperiment['parameters'][number]`), `OneDLevel`, `OneDMetric`, `OneDWarning`, `OneDSeries`.
  - `web/src/api/requests.ts`: `ONE_D_CATALOG_ROUTE = '/api/one-d/catalog'`, `ONE_D_STATIONARY_ROUTE`, `ONE_D_EVOLUTION_ROUTE`, `type OneDValue = number | string`, `type OneDValues = Readonly<Record<string, OneDValue>>`, `ONE_D_CATALOG_REQUEST: ApiRequest` (frozen, `query: null`), `oneDStationaryRequest(entry: OneDExperiment, values: OneDValues): ApiRequest`, `oneDEvolutionRequest(entry, values): ApiRequest`, `oneDRequest(entry, values): ApiRequest` (dispatches on `entry.kind`). Both builders throw `一维实验 {id} 的请求缺少参数 {p}。` for a missing value and `一维实验 {id} 是{定态|演化}实验，不能请求 {route}。` for the wrong kind.

- [ ] **Step 1: Reconnaissance of the merged A/B/C state (read-only).**

Run:

```bash
cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d && git log --oneline -15 && grep -n "        OneDExperiment: {\|        OneDStationaryPayload: {\|        OneDEvolutionPayload: {\|dt_au" web/src/api/schema.gen.ts && ls tests/fixtures/visual | grep "one-d" && grep -n "one_d" web/src/api/staticCatalog.ts web/tools/fixtures/spec.json | head -5 && ls web/src/components/lab1d && grep -hn "^export" web/src/components/lab1d/*.ts web/src/components/lab1d/*.tsx
```

Expected:
- `schema.gen.ts` has one line each for `OneDExperiment: {`, `OneDStationaryPayload: {`, `OneDEvolutionPayload: {`, and `dt_au` appears inside the schema the evolution payload's `metadata` refers to (contracts: "metadata + {dt_au, …}").
- `catalog-one-d.json`, `one-d-free-packet-small.json`, `one-d-infinite-well-dx0.25.json` are listed.
- `staticCatalog.ts` types and parses `one_d`; `web/tools/fixtures/spec.json` has `"one_d"`.
- `web/src/components/lab1d/` holds at least `Lab1dControlsView.tsx Lab1dInspectorView.tsx Lab1dLegend.tsx Lab1dStage.tsx Lab1dTimePill.tsx WorkbenchSwitch.tsx exportSvg.ts model.ts useFiniteClock.ts`, and the export list includes `Lab1dModel`, `StationaryModel`, `EvolutionModel`, `Insets`, `ExperimentOption`, `ParameterControl`, `plotRect`, `headlinesFor`, `useFiniteClock`, `serializeStageSvg`, and the seven components.

If a schema name differs (for example an `-Output` suffix), or the evolution extras are not inside `metadata`, stop and report: every later task types against these names.

- [ ] **Step 2: Write the failing tests.** In `web/src/api/requests.test.ts`, replace the first import line

```ts
import { describe, expect, it } from 'vitest'
```

with

```ts
import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
```

replace

```ts
  metadataRequest,
  ORBITAL_CATALOG_REQUEST,
```

with

```ts
  metadataRequest,
  ONE_D_CATALOG_REQUEST,
  ONE_D_CATALOG_ROUTE,
  ONE_D_EVOLUTION_ROUTE,
  ONE_D_STATIONARY_ROUTE,
  oneDEvolutionRequest,
  oneDRequest,
  oneDStationaryRequest,
  ORBITAL_CATALOG_REQUEST,
```

replace

```ts
import type { OrbitalParameters } from './types'
```

with

```ts
import type { OneDExperiment, OrbitalParameters } from './types'
```

and append at the end of the file:

```ts

/* ------------------------------------------------------------ one-dimensional lab */

describe('one-dimensional request formation (contracts: HTTP)', () => {
  const CATALOG = JSON.parse(
    readFileSync(new URL('../../../tests/fixtures/visual/catalog-one-d.json', import.meta.url), 'utf-8'),
  ) as OneDExperiment[]
  const experiment = (id: string): OneDExperiment => {
    const found = CATALOG.find((entry) => entry.id === id)
    if (found === undefined) throw new Error(`catalog-one-d.json lists no ${id}`)
    return found
  }

  it('asks for the catalogue with no query', () => {
    expect(key(ONE_D_CATALOG_REQUEST)).toBe('/api/one-d/catalog')
    expect(ONE_D_CATALOG_REQUEST.query).toBeNull()
    expect(Object.isFrozen(ONE_D_CATALOG_REQUEST)).toBe(true)
    expect([ONE_D_CATALOG_ROUTE, ONE_D_STATIONARY_ROUTE, ONE_D_EVOLUTION_ROUTE]).toEqual([
      '/api/one-d/catalog',
      '/api/one-d/stationary',
      '/api/one-d/evolution',
    ])
  })

  it.each([
    ['infinite-well', { width: 2, dx: 0.25 }, '/api/one-d/stationary?exp=infinite-well&width=2&dx=0.25'],
    ['infinite-well', { width: 20, dx: 0.0078125 }, '/api/one-d/stationary?exp=infinite-well&width=20&dx=0.0078125'],
    [
      'harmonic-oscillator',
      { omega: 1, box: 3, dx: 0.4 },
      '/api/one-d/stationary?exp=harmonic-oscillator&omega=1&box=3&dx=0.4',
    ],
    [
      'finite-well',
      { depth: 0.5, halfwidth: 1, box: 32, dx: 0.005 },
      '/api/one-d/stationary?exp=finite-well&depth=0.5&halfwidth=1&box=32&dx=0.005',
    ],
    ['ring', { basis: 'real' }, '/api/one-d/stationary?exp=ring&basis=real'],
    ['free-packet', { k: 2, dx: 0.4 }, '/api/one-d/evolution?exp=free-packet&k=2&dx=0.4'],
    ['free-packet', { k: -6, dx: 0.025 }, '/api/one-d/evolution?exp=free-packet&k=-6&dx=0.025'],
    [
      'coherent-state',
      { x0: 3, scheme: 'split-operator', substeps: 10 },
      '/api/one-d/evolution?exp=coherent-state&x0=3&scheme=split-operator&substeps=10',
    ],
  ])('%s %j', (id, values, expected) => {
    expect(key(oneDRequest(experiment(id), values))).toBe(expected)
  })

  it('spells the parameters in catalogue order, whatever order the values object has', () => {
    expect(key(oneDEvolutionRequest(experiment('barrier'), { width: 1, energy: 0.5, height: 1 }))).toBe(
      '/api/one-d/evolution?exp=barrier&height=1&energy=0.5&width=1',
    )
  })

  it('sends exactly the experiment\'s parameters: a stray value cannot reach the query', () => {
    expect(key(oneDStationaryRequest(experiment('infinite-well'), { dx: 0.25, width: 2, omega: 1 }))).toBe(
      '/api/one-d/stationary?exp=infinite-well&width=2&dx=0.25',
    )
  })

  it('refuses a missing parameter and a route of the wrong kind, rather than letting the server 422', () => {
    expect(() => oneDStationaryRequest(experiment('infinite-well'), { width: 2 })).toThrow(
      '一维实验 infinite-well 的请求缺少参数 dx。',
    )
    expect(() => oneDStationaryRequest(experiment('free-packet'), { k: 2, dx: 0.4 })).toThrow(
      '一维实验 free-packet 是演化实验，不能请求 /api/one-d/stationary。',
    )
    expect(() => oneDEvolutionRequest(experiment('ring'), { basis: 'real' })).toThrow(
      '一维实验 ring 是定态实验，不能请求 /api/one-d/evolution。',
    )
  })

  it('keeps the 1D routes out of the scene capability matrix', () => {
    const planned = Object.values(CAPABILITY_ROUTE_CONSTRAINTS).map((route) => route.endpoint as string)
    for (const route of [ONE_D_CATALOG_ROUTE, ONE_D_STATIONARY_ROUTE, ONE_D_EVOLUTION_ROUTE]) {
      expect(planned).not.toContain(route)
    }
  })
})
```

- [ ] **Step 3: Run it and watch it fail.**

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm exec --no -- vitest run src/api/requests.test.ts`
Expected: FAIL — 12 of the 13 new tests fail (`ONE_D_CATALOG_REQUEST` and the builders are undefined; `keeps the 1D routes out of the scene capability matrix` already holds); the 23 existing tests pass.

- [ ] **Step 4: Add the type aliases.** Append to the end of `web/src/api/types.ts`:

```ts

/**
 * The one-dimensional lab's wire types (`/api/one-d/*`), RE-EXPORTED from the
 * generated schema for the same reason as the slice types above: an alias
 * cannot say something the API does not. The element types are derived from
 * the three payload types by indexed access, so they follow whatever the
 * Python models name their nested classes.
 */
export type OneDExperiment = components['schemas']['OneDExperiment']
export type OneDStationaryPayload = components['schemas']['OneDStationaryPayload']
export type OneDEvolutionPayload = components['schemas']['OneDEvolutionPayload']
export type OneDPayload = OneDStationaryPayload | OneDEvolutionPayload
export type OneDParameter = OneDExperiment['parameters'][number]
export type OneDLevel = OneDStationaryPayload['levels'][number]
export type OneDMetric = OneDStationaryPayload['trust'][number]
export type OneDWarning = OneDStationaryPayload['warnings'][number]
export type OneDSeries = OneDEvolutionPayload['series'][number]
```

- [ ] **Step 5: Add the request builders.** In `web/src/api/requests.ts`, replace

```ts
import type { BasisKind, OrbitalParameters, PrincipalPlane, SliceObservable } from './types'
```

with

```ts
import type {
  BasisKind,
  OneDExperiment,
  OrbitalParameters,
  PrincipalPlane,
  SliceObservable,
} from './types'
```

and replace

```ts
export const SUPERPOSITION_CATALOG_REQUEST: ApiRequest = Object.freeze({
  route: SUPERPOSITION_CATALOG_ROUTE,
  query: null,
})
```

with

```ts
export const SUPERPOSITION_CATALOG_REQUEST: ApiRequest = Object.freeze({
  route: SUPERPOSITION_CATALOG_ROUTE,
  query: null,
})

/* ------------------------------------------------------------ one-dimensional lab */

export const ONE_D_CATALOG_ROUTE = '/api/one-d/catalog'
export const ONE_D_STATIONARY_ROUTE = '/api/one-d/stationary'
export const ONE_D_EVOLUTION_ROUTE = '/api/one-d/evolution'

/** One 1D parameter value: a number on the live lattice, or a choice id. */
export type OneDValue = number | string
/** Every parameter of one experiment, by parameter id. */
export type OneDValues = Readonly<Record<string, OneDValue>>

export const ONE_D_CATALOG_REQUEST: ApiRequest = Object.freeze({
  route: ONE_D_CATALOG_ROUTE,
  query: null,
})

/**
 * `exp` first, then EVERY parameter of the experiment in catalogue order,
 * each spelled `String(value)` (contracts: "Shared conventions"). A missing
 * value is a caller bug, not something to default: the server would answer
 * 422, and the static site would miss the key and say "未预计算".
 */
function oneDQuery(entry: OneDExperiment, values: OneDValues): URLSearchParams {
  const entries: QueryEntry[] = [['exp', entry.id]]
  for (const parameter of entry.parameters) {
    const value = values[parameter.id]
    if (value === undefined) {
      throw new Error(`一维实验 ${entry.id} 的请求缺少参数 ${parameter.id}。`)
    }
    entries.push([parameter.id, value])
  }
  return query(entries)
}

function kindRequest(
  entry: OneDExperiment,
  values: OneDValues,
  kind: OneDExperiment['kind'],
  route: string,
): ApiRequest {
  if (entry.kind !== kind) {
    throw new Error(`一维实验 ${entry.id} 是${entry.kind === 'stationary' ? '定态' : '演化'}实验，不能请求 ${route}。`)
  }
  return { route, query: oneDQuery(entry, values) }
}

/** `/api/one-d/stationary?exp=<id>&<p1>=<v1>&...` for a stationary experiment. */
export function oneDStationaryRequest(entry: OneDExperiment, values: OneDValues): ApiRequest {
  return kindRequest(entry, values, 'stationary', ONE_D_STATIONARY_ROUTE)
}

/** `/api/one-d/evolution?exp=<id>&<p1>=<v1>&...` for an evolution experiment. */
export function oneDEvolutionRequest(entry: OneDExperiment, values: OneDValues): ApiRequest {
  return kindRequest(entry, values, 'evolution', ONE_D_EVOLUTION_ROUTE)
}

/** The request an experiment of either kind makes: the lab, the enumerator and the overlay all call this. */
export function oneDRequest(entry: OneDExperiment, values: OneDValues): ApiRequest {
  return entry.kind === 'stationary'
    ? oneDStationaryRequest(entry, values)
    : oneDEvolutionRequest(entry, values)
}
```

- [ ] **Step 6: Run the spec again.**

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm exec --no -- vitest run src/api/requests.test.ts`
Expected: PASS — `Tests  36 passed (36)`.

- [ ] **Step 7: Full web gates, then commit.**

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm run test && npm run typecheck`
Expected: both exit 0 (`requests.ts` stays at per-file 90/85/90/90; `types.ts` is type-only and excluded).

```bash
cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d && git add web/src/api/types.ts web/src/api/requests.ts web/src/api/requests.test.ts && git commit -m "feat(web): 1D wire types and the one spelling of /api/one-d requests" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

### Task D2: Runtime validation of the 1D wire format, and the three fetchers

Complexity: integration

**Files:**
- Create: `web/src/api/lab1dContract.ts`
- Create (test): `web/src/api/lab1dContract.test.ts`
- Modify: `web/src/api/client.ts` (imports; three fetchers appended)
- Test: `web/src/api/client.test.ts` (imports; a new `describe` appended)
- Modify: `web/coverage-scope.json` (one entry in both lists)

**Interfaces:**
- Consumes: D1's `OneDExperiment`, `OneDStationaryPayload`, `OneDEvolutionPayload`, `ONE_D_CATALOG_REQUEST`, `oneDStationaryRequest`, `oneDEvolutionRequest`, `OneDValues`; the three Part B fixtures.
- Produces:
  - `lab1dContract.ts`: `ONE_D_FRAME_COUNT = 121`, `ONE_D_MAX_DISPLAY_POINTS = 1024`, `ONE_D_WARNING_IDS`, `ONE_D_REFERENCE_KINDS`, `class Lab1dContractError extends Error { readonly path: string }` (message `一维载荷 {path} {expectation}`), `parseOneDCatalog(raw: unknown): OneDExperiment[]`, `parseOneDStationaryPayload(raw: unknown): OneDStationaryPayload`, `parseOneDEvolutionPayload(raw: unknown): OneDEvolutionPayload`. Each returns its input unchanged when valid.
  - `client.ts`: `fetchOneDCatalog(signal?): Promise<OneDExperiment[]>`, `fetchOneDStationary(entry, values, signal?): Promise<OneDStationaryPayload>`, `fetchOneDEvolution(entry, values, signal?): Promise<OneDEvolutionPayload>`; a non-OK response throws the FastAPI `detail` (as every 3D fetcher does), a malformed body throws `Lab1dContractError`.
- The rules checked are the contract's (every field present, null where absent; P ≤ 1024; 121 frames with `times_au[f] = f · duration_au / 120` to the 6-decimal rounding; per-level convergence and box arrays of length `len(levels)`; the always-present series; the edge band only between two computational walls; every headline id resolving to a run metric, a level metric or (evolution) a series).

- [ ] **Step 1: Write the failing validator test** `web/src/api/lab1dContract.test.ts`:

```ts
import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'

import {
  Lab1dContractError,
  ONE_D_FRAME_COUNT,
  parseOneDCatalog,
  parseOneDEvolutionPayload,
  parseOneDStationaryPayload,
} from './lab1dContract'

/** Part B's committed fixtures (tests/fixtures/visual, contracts "Static export, fixtures"). */
const fixture = (name: string): unknown =>
  JSON.parse(readFileSync(new URL(`../../../tests/fixtures/visual/${name}`, import.meta.url), 'utf-8'))

const CATALOG = fixture('catalog-one-d.json')
const STATIONARY = fixture('one-d-infinite-well-dx0.25.json')
const EVOLUTION = fixture('one-d-free-packet-small.json')

/** Loose JSON, for the mutation tables below. */
type Json = Record<string, any>

/** A deep copy of `raw` with `change` applied: the fixtures themselves are never touched. */
function mutated(raw: unknown, change: (copy: Json) => void): unknown {
  const copy = structuredClone(raw) as Json
  change(copy)
  return copy
}

function rejection(parse: (raw: unknown) => unknown, raw: unknown): Lab1dContractError {
  try {
    parse(raw)
  } catch (error) {
    if (error instanceof Lab1dContractError) return error
    throw error
  }
  throw new Error('the payload was accepted')
}

describe('parseOneDCatalog', () => {
  it('accepts the committed catalogue and returns it unchanged, in the contract order', () => {
    const catalog = parseOneDCatalog(CATALOG)
    expect(catalog).toEqual(CATALOG)
    expect(catalog.map((entry) => entry.id)).toEqual([
      'infinite-well',
      'harmonic-oscillator',
      'finite-well',
      'double-well',
      'ring',
      'well-superposition',
      'free-packet',
      'ring-packet',
      'coherent-state',
      'barrier',
      'double-well-tunnelling',
    ])
  })

  it.each<[string, (copy: Json) => void, string]>([
    ['a duplicate id', (copy) => copy.push(structuredClone(copy[0])), 'catalog'],
    ['an id with a digit-led or upper-case spelling', (copy) => (copy[0].id = 'Well'), 'catalog[0].id'],
    ['an unknown kind', (copy) => (copy[0].kind = 'static'), 'catalog[0].kind'],
    ['a default view it does not offer', (copy) => (copy[0].default_view = 'budget'), 'catalog[0].default_view'],
    ['half a live lattice', (copy) => (copy[0].parameters[0].live_step = null), 'catalog[0].parameters[0]'],
    ['a lattice and choices at once', (copy) => (copy[0].parameters[0].live_choices = [1, 2]), 'catalog[0].parameters[0]'],
    ['no static values', (copy) => (copy[0].parameters[0].static_values = []), 'catalog[0].parameters[0].static_values'],
    ['a duplicate parameter', (copy) => copy[0].parameters.push(copy[0].parameters[0]), 'catalog[0].parameters'],
    ['a headline for a view it lacks', (copy) => (copy[0].headline_metric_ids.nope = []), 'catalog[0].headline_metric_ids.nope'],
    ['four headlines for one view', (copy) => (copy[0].headline_metric_ids.levels = ['a', 'b', 'c', 'd']), 'catalog[0].headline_metric_ids.levels'],
  ])('rejects %s', (_name, change, path) => {
    expect(rejection(parseOneDCatalog, mutated(CATALOG, change)).path).toBe(path)
  })

  it('rejects a catalogue that is not a non-empty array', () => {
    expect(() => parseOneDCatalog({})).toThrow('一维载荷 catalog 必须是数组。')
    expect(() => parseOneDCatalog([])).toThrow('一维载荷 catalog 必须至少列出一个实验。')
  })
})

describe('parseOneDStationaryPayload', () => {
  it('accepts the committed infinite-well payload and returns it unchanged', () => {
    expect(parseOneDStationaryPayload(STATIONARY)).toEqual(STATIONARY)
  })

  it.each<[string, (copy: Json) => void, string]>([
    ['a scheme on a stationary payload', (copy) => (copy.metadata.scheme = 'crank-nicolson'), 'metadata.scheme'],
    ['an unknown wall kind', (copy) => (copy.metadata.walls.left = 'soft'), 'metadata.walls.left'],
    ['an unknown warning id', (copy) => (copy.warnings = [{ id: 'mystery', text: '？' }]), 'warnings[0].id'],
    ['a display grid that is not increasing', (copy) => (copy.x_bohr[1] = copy.x_bohr[0]), 'x_bohr[1]'],
    ['a potential of the wrong length', (copy) => copy.potential_hartree.pop(), 'potential_hartree'],
    ['a wavefunction one node short', (copy) => copy.levels[0].psi_real.pop(), 'levels[0].psi_real'],
    ['a non-finite energy', (copy) => (copy.levels[1].energy_hartree = Number.NaN), 'levels[1].energy_hartree'],
    ['levels out of order', (copy) => (copy.levels[1].level = 2), 'levels[1].level'],
    ['an unknown reference kind', (copy) => (copy.levels[0].metrics[0].reference_kind = '猜测'), 'levels[0].metrics[0].reference_kind'],
    ['a metric scope outside level/run/frame', (copy) => (copy.metrics[0].scope = 'view'), 'metrics[0].scope'],
    ['a convergence ladder that does not shrink', (copy) => (copy.convergence.dx_bohr = [0.25, 0.25, 0.0625]), 'convergence.dx_bohr'],
    ['a convergence row per level missing', (copy) => copy.convergence.energies_hartree[2].pop(), 'convergence.energies_hartree[2]'],
    ['an order list of the wrong length', (copy) => copy.convergence.observed_order.pop(), 'convergence.observed_order'],
    ['a headline that names nothing', (copy) => (copy.headline_metric_ids.levels = ['no_such_metric']), 'headline_metric_ids.levels'],
  ])('rejects %s', (_name, change, path) => {
    expect(rejection(parseOneDStationaryPayload, mutated(STATIONARY, change)).path).toBe(path)
  })

  it('checks a box estimate per level when a box block is present', () => {
    const k = (STATIONARY as Json).levels.length
    const withBox = mutated(STATIONARY, (copy) => {
      copy.box = {
        x_min_doubled_bohr: -2,
        x_max_doubled_bohr: 2,
        box_error_estimate_hartree: Array.from({ length: k }, () => 0),
        below_precision: Array.from({ length: k }, () => true),
      }
    })
    expect(() => parseOneDStationaryPayload(withBox)).not.toThrow()
    const short = mutated(withBox, (copy) => copy.box.below_precision.pop())
    expect(rejection(parseOneDStationaryPayload, short).path).toBe('box.below_precision')
  })

  it('names the field in Chinese, prefixed so the status chip reads as a payload error', () => {
    const error = rejection(parseOneDStationaryPayload, mutated(STATIONARY, (copy) => copy.levels[0].psi_real.pop()))
    expect(error.name).toBe('Lab1dContractError')
    expect(error.message).toMatch(/^一维载荷 levels\[0\]\.psi_real 必须恰有 \d+ 个元素，实际 \d+ 个。$/)
  })
})

describe('parseOneDEvolutionPayload', () => {
  it('accepts the committed free-packet payload and returns it unchanged', () => {
    const payload = parseOneDEvolutionPayload(EVOLUTION)
    expect(payload).toEqual(EVOLUTION)
    expect(payload.times_au).toHaveLength(ONE_D_FRAME_COUNT)
  })

  it.each<[string, (copy: Json) => void, string]>([
    ['a missing scheme', (copy) => (copy.metadata.scheme = null), 'metadata.scheme'],
    ['120 frames', (copy) => copy.times_au.pop(), 'times_au'],
    ['a frame time off the f * T / 120 lattice', (copy) => (copy.times_au[60] += 0.01), 'times_au[60]'],
    ['a frame of the wrong width', (copy) => copy.psi_imag[7].pop(), 'psi_imag[7]'],
    ['a diagnostic series one frame short', (copy) => copy.series[0].values.pop(), 'series[0].values'],
    ['no norm series', (copy) => (copy.series = copy.series.filter((item: Json) => item.id !== 'norm_error')), 'series'],
    ['a first edge frame past the last frame', (copy) => (copy.first_edge_frame = ONE_D_FRAME_COUNT), 'first_edge_frame'],
    ['a negative density maximum', (copy) => (copy.density_max = -1), 'density_max'],
    ['a reference density of the wrong shape', (copy) => (copy.reference_density = [[0]]), 'reference_density'],
  ])('rejects %s', (_name, change, path) => {
    expect(rejection(parseOneDEvolutionPayload, mutated(EVOLUTION, change)).path).toBe(path)
  })

  it('keeps the edge band to computational walls, as the contract says', () => {
    const physical = mutated(EVOLUTION, (copy) => {
      copy.metadata.walls = { left: 'physical', right: 'physical' }
    })
    expect(rejection(parseOneDEvolutionPayload, physical).message).toContain('不能有 edge_probability 序列')
    const noBand = mutated(EVOLUTION, (copy) => {
      copy.series = copy.series.filter((item: Json) => item.id !== 'edge_probability')
    })
    expect(rejection(parseOneDEvolutionPayload, noBand).message).toContain('缺少计算盒壁的 edge_probability 序列')
    const periodicEdge = mutated(EVOLUTION, (copy) => {
      copy.metadata.walls = { left: 'periodic', right: 'periodic' }
      copy.series = copy.series.filter((item: Json) => item.id !== 'edge_probability')
      copy.first_edge_frame = 3
    })
    expect(rejection(parseOneDEvolutionPayload, periodicEdge).path).toBe('first_edge_frame')
  })

  it('refuses a stationary payload on the evolution route and vice versa', () => {
    expect(() => parseOneDEvolutionPayload(STATIONARY)).toThrow(Lab1dContractError)
    expect(() => parseOneDStationaryPayload(EVOLUTION)).toThrow(Lab1dContractError)
  })
})
```

- [ ] **Step 2: Run it and watch it fail.**

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm exec --no -- vitest run src/api/lab1dContract.test.ts`
Expected: FAIL — `Failed to resolve import "./lab1dContract"`.

- [ ] **Step 3: Write `web/src/api/lab1dContract.ts`:**

```ts
/**
 * Runtime validation of the one-dimensional lab's wire format.
 *
 * `schema.gen.ts` types `/api/one-d/*`; it cannot check them. A payload whose
 * `psi_real` rows are one node short, whose frame count is 120, or whose
 * headline id names nothing type-checks perfectly and then draws a plausible
 * wrong picture. Every rule below restates, on the client, a sentence of
 * design/plans/2026-09-26-contracts.md ("Payload JSON"), so a broken payload
 * fails at the boundary with the offending field named -- in Chinese, because
 * the message reaches the status chip verbatim.
 *
 * Deliberately an independent restatement, not generated from the models: the
 * point of a client-side check is that it fails when the server changes in a
 * way nobody meant to change.
 */
import type { OneDEvolutionPayload, OneDExperiment, OneDStationaryPayload } from './types'

/** contracts "Shared conventions": exactly 121 frames, f = 0...120. */
export const ONE_D_FRAME_COUNT = 121
/** contracts "Payload JSON": P <= 1024 display points. */
export const ONE_D_MAX_DISPLAY_POINTS = 1024

export const ONE_D_WARNING_IDS = [
  'resolution',
  'box',
  'wall',
  'time_step',
  'split_energy',
  'order',
  'near_degenerate',
] as const
export const ONE_D_REFERENCE_KINDS = [
  '解析解',
  '离散精确谱',
  '超越方程的根',
  'Richardson 外推',
  '动量平均透射率',
  '两能级公式',
  '周期化解析解',
  '无',
] as const
const WALL_KINDS = ['physical', 'computational', 'periodic'] as const
const METRIC_STATES = ['ok', 'warn', 'error', 'info'] as const
const METRIC_SCOPES = ['level', 'run', 'frame'] as const
/** contracts "Series ids, evolution: always". */
const ALWAYS_SERIES = ['norm_error', 'energy_drift', 'continuity_residual', 'mean_x', 'sigma_x'] as const
const EXPERIMENT_ID = /^[a-z][a-z0-9-]*$/

export class Lab1dContractError extends Error {
  readonly path: string

  constructor(path: string, detail: string) {
    super(`一维载荷 ${path} ${detail}`)
    this.name = 'Lab1dContractError'
    this.path = path
  }
}

type RawRecord = Record<string, unknown>

function fail(path: string, detail: string): never {
  throw new Lab1dContractError(path, detail)
}

function record(value: unknown, path: string): RawRecord {
  if (typeof value !== 'object' || value === null || Array.isArray(value)) fail(path, '必须是 JSON 对象。')
  return value as RawRecord
}

function array(value: unknown, path: string): unknown[] {
  if (!Array.isArray(value)) fail(path, '必须是数组。')
  return value
}

function text(value: unknown, path: string): string {
  if (typeof value !== 'string' || value.trim() === '') fail(path, '必须是非空字符串。')
  return value
}

function optionalText(value: unknown, path: string): string | null {
  return value === null ? null : text(value, path)
}

function finite(value: unknown, path: string): number {
  if (typeof value !== 'number' || !Number.isFinite(value)) fail(path, '必须是有限数。')
  return value
}

function optionalFinite(value: unknown, path: string): number | null {
  return value === null ? null : finite(value, path)
}

function integer(value: unknown, path: string, min: number, max = Number.MAX_SAFE_INTEGER): number {
  if (typeof value !== 'number' || !Number.isInteger(value) || value < min || value > max) {
    fail(path, `必须是 ${min}..${max} 之间的整数。`)
  }
  return value
}

function flag(value: unknown, path: string): boolean {
  if (typeof value !== 'boolean') fail(path, '必须是布尔值。')
  return value
}

function member<T extends string>(value: unknown, path: string, allowed: readonly T[]): T {
  const found = allowed.find((candidate) => candidate === value)
  if (found === undefined) fail(path, `必须是 ${allowed.join('、')} 之一。`)
  return found
}

/** A finite-number array, of `length` entries when given. */
function numbers(value: unknown, path: string, length?: number): number[] {
  const items = array(value, path)
  if (length !== undefined && items.length !== length) fail(path, `必须恰有 ${length} 个元素，实际 ${items.length} 个。`)
  items.forEach((item, index) => finite(item, `${path}[${index}]`))
  return items as number[]
}

/** Finite numbers or null, `length` entries. */
function optionalNumbers(value: unknown, path: string, length: number): void {
  const items = array(value, path)
  if (items.length !== length) fail(path, `必须恰有 ${length} 个元素，实际 ${items.length} 个。`)
  items.forEach((item, index) => optionalFinite(item, `${path}[${index}]`))
}

function rows(value: unknown, path: string, count: number, width: number): void {
  const items = array(value, path)
  if (items.length !== count) fail(path, `必须恰有 ${count} 行，实际 ${items.length} 行。`)
  items.forEach((row, index) => numbers(row, `${path}[${index}]`, width))
}

function scalarValue(value: unknown, path: string): number | string {
  if (typeof value === 'string') return text(value, path)
  return finite(value, path)
}

function textList(value: unknown, path: string): string[] {
  return array(value, path).map((item, index) => text(item, `${path}[${index}]`))
}

/* ------------------------------------------------------------ catalogue */

function parameterAt(value: unknown, path: string): void {
  const raw = record(value, path)
  text(raw.id, `${path}.id`)
  text(raw.label, `${path}.label`)
  optionalText(raw.unit, `${path}.unit`)
  member(raw.kind, `${path}.kind`, ['number', 'choice'] as const)
  scalarValue(raw.default, `${path}.default`)
  const lattice = [raw.live_min, raw.live_max, raw.live_step].map((item, index) =>
    optionalFinite(item, `${path}.${['live_min', 'live_max', 'live_step'][index]}`),
  )
  const choices = raw.live_choices === null ? null : array(raw.live_choices, `${path}.live_choices`)
  choices?.forEach((item, index) => scalarValue(item, `${path}.live_choices[${index}]`))
  const latticeCount = lattice.filter((item) => item !== null).length
  if (latticeCount !== 0 && latticeCount !== 3) fail(path, 'live_min、live_max、live_step 必须同时给出或同时为 null。')
  if (latticeCount === 3 && choices !== null) fail(path, '不能同时给出实时格点与 live_choices。')
  if (latticeCount === 3) {
    const [min, max, step] = lattice as [number, number, number]
    if (!(step > 0) || !(max >= min)) fail(path, '的实时格点必须满足 live_step > 0 且 live_max ≥ live_min。')
  }
  const statics = array(raw.static_values, `${path}.static_values`)
  if (statics.length === 0) fail(`${path}.static_values`, '必须是非空数组。')
  statics.forEach((item, index) => scalarValue(item, `${path}.static_values[${index}]`))
}

function experimentAt(value: unknown, path: string): OneDExperiment {
  const raw = record(value, path)
  const id = text(raw.id, `${path}.id`)
  if (!EXPERIMENT_ID.test(id)) fail(`${path}.id`, '必须由小写字母、数字和连字符组成。')
  member(raw.kind, `${path}.kind`, ['stationary', 'evolution'] as const)
  integer(raw.chapter, `${path}.chapter`, 1)
  text(raw.title, `${path}.title`)
  text(raw.summary, `${path}.summary`)
  const parameters = array(raw.parameters, `${path}.parameters`)
  parameters.forEach((item, index) => parameterAt(item, `${path}.parameters[${index}]`))
  const ids = parameters.map((item) => (item as RawRecord).id)
  if (new Set(ids).size !== ids.length) fail(`${path}.parameters`, '的参数 id 不能重复。')
  const views = textList(raw.views, `${path}.views`)
  if (views.length === 0) fail(`${path}.views`, '必须是非空数组。')
  if (!views.includes(text(raw.default_view, `${path}.default_view`))) fail(`${path}.default_view`, '必须是 views 之一。')
  textList(raw.overlays, `${path}.overlays`)
  headlinesAt(raw.headline_metric_ids, `${path}.headline_metric_ids`, views)
  if (raw.level_count !== null) integer(raw.level_count, `${path}.level_count`, 1)
  if (raw.frame_count !== null) integer(raw.frame_count, `${path}.frame_count`, 1)
  array(raw.deliberate_demos, `${path}.deliberate_demos`).forEach((item, index) => {
    const demo = record(item, `${path}.deliberate_demos[${index}]`)
    array(demo.combination, `${path}.deliberate_demos[${index}].combination`).forEach((pair, at) => {
      const entry = record(pair, `${path}.deliberate_demos[${index}].combination[${at}]`)
      text(entry.id, `${path}.deliberate_demos[${index}].combination[${at}].id`)
      scalarValue(entry.value, `${path}.deliberate_demos[${index}].combination[${at}].value`)
    })
    textList(demo.warning_ids, `${path}.deliberate_demos[${index}].warning_ids`)
    text(demo.note, `${path}.deliberate_demos[${index}].note`)
  })
  return raw as unknown as OneDExperiment
}

/** `/api/one-d/catalog`: the experiments, in catalogue order. */
export function parseOneDCatalog(raw: unknown): OneDExperiment[] {
  const items = array(raw, 'catalog')
  if (items.length === 0) fail('catalog', '必须至少列出一个实验。')
  const catalog = items.map((item, index) => experimentAt(item, `catalog[${index}]`))
  const ids = catalog.map((entry) => entry.id)
  if (new Set(ids).size !== ids.length) fail('catalog', '的实验 id 不能重复。')
  return catalog
}

/* ------------------------------------------------------------ payloads */

/** `{view: [id, ...]}` with at most three ids per view. */
function headlinesAt(value: unknown, path: string, views?: readonly string[]): Record<string, string[]> {
  const raw = record(value, path)
  const out: Record<string, string[]> = {}
  for (const [view, ids] of Object.entries(raw)) {
    if (views !== undefined && !views.includes(view)) fail(`${path}.${view}`, '不是该实验的视图。')
    const list = textList(ids, `${path}.${view}`)
    if (list.length > 3) fail(`${path}.${view}`, '最多 3 个题注数。')
    out[view] = list
  }
  return out
}

function metricAt(value: unknown, path: string): string {
  const raw = record(value, path)
  const id = text(raw.id, `${path}.id`)
  text(raw.label, `${path}.label`)
  optionalText(raw.unit, `${path}.unit`)
  finite(raw.value, `${path}.value`)
  optionalFinite(raw.reference, `${path}.reference`)
  member(raw.reference_kind, `${path}.reference_kind`, ONE_D_REFERENCE_KINDS)
  optionalFinite(raw.error, `${path}.error`)
  optionalFinite(raw.threshold, `${path}.threshold`)
  member(raw.state, `${path}.state`, METRIC_STATES)
  member(raw.scope, `${path}.scope`, METRIC_SCOPES)
  return id
}

function metricsAt(value: unknown, path: string): string[] {
  return array(value, path).map((item, index) => metricAt(item, `${path}[${index}]`))
}

function warningsAt(value: unknown, path: string): void {
  array(value, path).forEach((item, index) => {
    const raw = record(item, `${path}[${index}]`)
    member(raw.id, `${path}[${index}].id`, ONE_D_WARNING_IDS)
    text(raw.text, `${path}[${index}].text`)
  })
}

function metadataAt(value: unknown, path: string): RawRecord {
  const raw = record(value, path)
  text(raw.experiment, `${path}.experiment`)
  text(raw.title, `${path}.title`)
  array(raw.parameters, `${path}.parameters`).forEach((item, index) => {
    const pair = record(item, `${path}.parameters[${index}]`)
    text(pair.id, `${path}.parameters[${index}].id`)
    scalarValue(pair.value, `${path}.parameters[${index}].value`)
  })
  const units = record(raw.units, `${path}.units`)
  for (const unit of ['length', 'energy', 'time', 'wavefunction'] as const) text(units[unit], `${path}.units.${unit}`)
  member(units.particle, `${path}.units.particle`, ['electron'] as const)
  member(raw.boundary, `${path}.boundary`, ['dirichlet', 'periodic'] as const)
  if (raw.scheme !== null) member(raw.scheme, `${path}.scheme`, ['crank-nicolson', 'split-operator'] as const)
  const xMin = finite(raw.x_min_bohr, `${path}.x_min_bohr`)
  if (!(finite(raw.x_max_bohr, `${path}.x_max_bohr`) > xMin)) fail(`${path}.x_max_bohr`, '必须大于 x_min_bohr。')
  integer(raw.points, `${path}.points`, 1)
  if (!(finite(raw.dx_bohr, `${path}.dx_bohr`) > 0)) fail(`${path}.dx_bohr`, '必须为正。')
  integer(raw.display_stride, `${path}.display_stride`, 1)
  member(raw.potential_sampling, `${path}.potential_sampling`, ['point', 'cell-average'] as const)
  flag(raw.jumps_on_nodes, `${path}.jumps_on_nodes`)
  text(raw.sign_convention, `${path}.sign_convention`)
  const walls = record(raw.walls, `${path}.walls`)
  member(walls.left, `${path}.walls.left`, WALL_KINDS)
  member(walls.right, `${path}.walls.right`, WALL_KINDS)
  textList(raw.references, `${path}.references`)
  warningsAt(raw.warnings, `${path}.warnings`)
  if (raw.deliberate_demo !== null) {
    const demo = record(raw.deliberate_demo, `${path}.deliberate_demo`)
    textList(demo.warning_ids, `${path}.deliberate_demo.warning_ids`)
    text(demo.note, `${path}.deliberate_demo.note`)
  }
  return raw
}

/** x_bohr, potential_hartree and the knots; returns P. */
function gridAt(raw: RawRecord): number {
  const x = numbers(raw.x_bohr, 'x_bohr')
  if (x.length < 2 || x.length > ONE_D_MAX_DISPLAY_POINTS) {
    fail('x_bohr', `必须有 2..${ONE_D_MAX_DISPLAY_POINTS} 个显示点，实际 ${x.length} 个。`)
  }
  x.forEach((value, index) => {
    if (index > 0 && !(value > x[index - 1])) fail(`x_bohr[${index}]`, '必须严格递增。')
  })
  numbers(raw.potential_hartree, 'potential_hartree', x.length)
  if (raw.potential_knots !== null) {
    const knots = record(raw.potential_knots, 'potential_knots')
    const kx = numbers(knots.x_bohr, 'potential_knots.x_bohr')
    numbers(knots.v_hartree, 'potential_knots.v_hartree', kx.length)
    kx.forEach((value, index) => {
      if (index > 0 && value < kx[index - 1]) fail(`potential_knots.x_bohr[${index}]`, '必须单调不减。')
    })
  }
  return x.length
}

/** Every headline id resolves: a run metric, a level metric, or (evolution) a series. */
function headlinesResolve(headlines: Record<string, string[]>, known: ReadonlySet<string>): void {
  for (const [view, ids] of Object.entries(headlines)) {
    for (const id of ids) {
      if (!known.has(id)) fail(`headline_metric_ids.${view}`, `的 ${id} 不对应任何指标或序列。`)
    }
  }
}

/** `/api/one-d/stationary`. */
export function parseOneDStationaryPayload(raw: unknown): OneDStationaryPayload {
  const payload = record(raw, 'stationary')
  const metadata = metadataAt(payload.metadata, 'metadata')
  if (metadata.scheme !== null) fail('metadata.scheme', '定态载荷必须为 null。')
  const points = gridAt(payload)
  const levels = array(payload.levels, 'levels')
  if (levels.length === 0) fail('levels', '必须至少有一个能级。')
  const known = new Set<string>()
  levels.forEach((item, index) => {
    const path = `levels[${index}]`
    const level = record(item, path)
    integer(level.level, `${path}.level`, index, index)
    text(level.label, `${path}.label`)
    finite(level.energy_hartree, `${path}.energy_hartree`)
    numbers(level.psi_real, `${path}.psi_real`, points)
    if (level.psi_imag !== null) numbers(level.psi_imag, `${path}.psi_imag`, points)
    if (level.nodes !== null) integer(level.nodes, `${path}.nodes`, 0)
    numbers(level.turning_points_bohr, `${path}.turning_points_bohr`)
    member(level.classification, `${path}.classification`, ['bound', 'box'] as const)
    flag(level.box_flag, `${path}.box_flag`)
    for (const id of metricsAt(level.metrics, `${path}.metrics`)) known.add(id)
  })
  const k = levels.length
  if (payload.convergence !== null) {
    const convergence = record(payload.convergence, 'convergence')
    const dx = numbers(convergence.dx_bohr, 'convergence.dx_bohr', 3)
    if (!(dx[0] > dx[1] && dx[1] > dx[2] && dx[2] > 0)) fail('convergence.dx_bohr', '必须是递减的正数阶梯。')
    rows(convergence.energies_hartree, 'convergence.energies_hartree', 3, k)
    numbers(convergence.richardson_hartree, 'convergence.richardson_hartree', k)
    numbers(convergence.grid_error_estimate_hartree, 'convergence.grid_error_estimate_hartree', k)
    optionalNumbers(convergence.observed_order, 'convergence.observed_order', k)
    optionalNumbers(convergence.reference_hartree, 'convergence.reference_hartree', k)
    if (convergence.point_sampling !== null) {
      const point = record(convergence.point_sampling, 'convergence.point_sampling')
      rows(point.energies_hartree, 'convergence.point_sampling.energies_hartree', 3, k)
      optionalNumbers(point.observed_order, 'convergence.point_sampling.observed_order', k)
    }
  }
  if (payload.box !== null) {
    const box = record(payload.box, 'box')
    finite(box.x_min_doubled_bohr, 'box.x_min_doubled_bohr')
    finite(box.x_max_doubled_bohr, 'box.x_max_doubled_bohr')
    numbers(box.box_error_estimate_hartree, 'box.box_error_estimate_hartree', k)
    const below = array(box.below_precision, 'box.below_precision')
    if (below.length !== k) fail('box.below_precision', `必须恰有 ${k} 个元素，实际 ${below.length} 个。`)
    below.forEach((item, index) => flag(item, `box.below_precision[${index}]`))
  }
  for (const id of metricsAt(payload.metrics, 'metrics')) known.add(id)
  metricsAt(payload.trust, 'trust')
  warningsAt(payload.warnings, 'warnings')
  headlinesResolve(headlinesAt(payload.headline_metric_ids, 'headline_metric_ids'), known)
  return payload as unknown as OneDStationaryPayload
}

/** `/api/one-d/evolution`. */
export function parseOneDEvolutionPayload(raw: unknown): OneDEvolutionPayload {
  const payload = record(raw, 'evolution')
  const metadata = metadataAt(payload.metadata, 'metadata')
  if (metadata.scheme === null) fail('metadata.scheme', '演化载荷必须给出格式。')
  if (!(finite(metadata.dt_au, 'metadata.dt_au') > 0)) fail('metadata.dt_au', '必须为正。')
  integer(metadata.substeps_per_frame, 'metadata.substeps_per_frame', 1)
  integer(metadata.steps, 'metadata.steps', 1)
  const duration = finite(metadata.duration_au, 'metadata.duration_au')
  if (!(duration > 0)) fail('metadata.duration_au', '必须为正。')
  finite(metadata.e_ref_hartree, 'metadata.e_ref_hartree')
  finite(metadata.energy0_hartree, 'metadata.energy0_hartree')
  const points = gridAt(payload)
  const times = numbers(payload.times_au, 'times_au', ONE_D_FRAME_COUNT)
  times.forEach((time, frame) => {
    // Arrays are np.round(..., 6): the lattice is f * duration / 120 to 1e-6.
    if (Math.abs(time - (frame * duration) / (ONE_D_FRAME_COUNT - 1)) > 1e-6 + 1e-12 * duration) {
      fail(`times_au[${frame}]`, `必须等于 ${frame} × duration_au / 120。`)
    }
  })
  rows(payload.psi_real, 'psi_real', ONE_D_FRAME_COUNT, points)
  rows(payload.psi_imag, 'psi_imag', ONE_D_FRAME_COUNT, points)
  if (!(finite(payload.density_max, 'density_max') >= 0)) fail('density_max', '不能为负。')
  const known = new Set<string>()
  array(payload.series, 'series').forEach((item, index) => {
    const path = `series[${index}]`
    const series = record(item, path)
    known.add(text(series.id, `${path}.id`))
    text(series.label, `${path}.label`)
    optionalText(series.unit, `${path}.unit`)
    member(series.scale, `${path}.scale`, ['linear', 'log'] as const)
    numbers(series.values, `${path}.values`, ONE_D_FRAME_COUNT)
    if (series.reference_values !== null) numbers(series.reference_values, `${path}.reference_values`, ONE_D_FRAME_COUNT)
    member(series.reference_kind, `${path}.reference_kind`, ONE_D_REFERENCE_KINDS)
    optionalFinite(series.threshold, `${path}.threshold`)
  })
  for (const id of ALWAYS_SERIES) {
    if (!known.has(id)) fail('series', `缺少序列 ${id}。`)
  }
  // contracts: the edge band exists only between two computational walls.
  const walls = metadata.walls as RawRecord
  const computational = walls.left === 'computational' && walls.right === 'computational'
  if (known.has('edge_probability') !== computational) {
    fail('series', computational ? '缺少计算盒壁的 edge_probability 序列。' : '在物理墙或周期网格上不能有 edge_probability 序列。')
  }
  if (payload.first_edge_frame !== null) {
    integer(payload.first_edge_frame, 'first_edge_frame', 0, ONE_D_FRAME_COUNT - 1)
    if (!computational) fail('first_edge_frame', '在物理墙或周期网格上必须为 null。')
  }
  for (const id of metricsAt(payload.metrics, 'metrics')) known.add(id)
  metricsAt(payload.trust, 'trust')
  warningsAt(payload.warnings, 'warnings')
  headlinesResolve(headlinesAt(payload.headline_metric_ids, 'headline_metric_ids'), known)
  if (payload.reference_density !== null) rows(payload.reference_density, 'reference_density', ONE_D_FRAME_COUNT, points)
  return payload as unknown as OneDEvolutionPayload
}
```

- [ ] **Step 4: Run the validator test.**

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm exec --no -- vitest run src/api/lab1dContract.test.ts`
Expected: PASS — `Tests  41 passed (41)`. If the committed Part B fixtures fail a rule, the failing path names the contract sentence they break: stop and report it (a B defect or a contract question), never loosen the rule to pass.

- [ ] **Step 5: Write the failing fetcher tests.** In `web/src/api/client.test.ts`, replace

```ts
  fetchMetadata,
  fetchOrbitalMetadata,
```

with

```ts
  fetchMetadata,
  fetchOneDCatalog,
  fetchOneDEvolution,
  fetchOneDStationary,
  fetchOrbitalMetadata,
```

replace

```ts
import { parsePointCloud as parsePointCloudFromQvpc } from './qvpc'
```

with

```ts
import { Lab1dContractError } from './lab1dContract'
import { parsePointCloud as parsePointCloudFromQvpc } from './qvpc'
```

replace

```ts
  CurrentFieldPayload,
  OrbitalMetadata,
```

(inside the `import type { … } from './types'` block) with

```ts
  CurrentFieldPayload,
  OneDExperiment,
  OrbitalMetadata,
```

and append at the end of the file:

```ts
describe('the one-dimensional fetchers', () => {
  // Served as the committed bytes: a JSON.stringify round trip would turn the
  // fixtures' -0.0 samples into 0 and no longer be the payload the server sent.
  const visualText = (name: string): string =>
    readFileSync(fileURLToPath(new URL(`../../../tests/fixtures/visual/${name}`, import.meta.url)), 'utf-8')
  const served = (name: string): Response =>
    new Response(visualText(name), { status: 200, headers: { 'content-type': 'application/json' } })
  const CATALOG = JSON.parse(visualText('catalog-one-d.json')) as OneDExperiment[]
  const STATIONARY: unknown = JSON.parse(visualText('one-d-infinite-well-dx0.25.json'))
  const EVOLUTION: unknown = JSON.parse(visualText('one-d-free-packet-small.json'))
  const experiment = (id: string): OneDExperiment => CATALOG.find((entry) => entry.id === id) as OneDExperiment

  it('fetch the catalogue and both payload kinds by the one request spelling, validated', async () => {
    routeFetch({
      '/api/one-d/catalog': () => served('catalog-one-d.json'),
      '/api/one-d/stationary': () => served('one-d-infinite-well-dx0.25.json'),
      '/api/one-d/evolution': () => served('one-d-free-packet-small.json'),
    })
    const { signal } = new AbortController()

    expect((await fetchOneDCatalog(signal)).map((entry) => entry.id)).toContain('barrier')
    expect(await fetchOneDStationary(experiment('infinite-well'), { width: 2, dx: 0.25 }, signal)).toEqual(STATIONARY)
    expect(await fetchOneDEvolution(experiment('free-packet'), { k: 2, dx: 0.4 }, signal)).toEqual(EVOLUTION)

    expect(requestTo('/api/one-d/catalog').url.search).toBe('')
    expect(requestTo('/api/one-d/stationary').url.search).toBe('?exp=infinite-well&width=2&dx=0.25')
    expect(requestTo('/api/one-d/evolution').url.search).toBe('?exp=free-packet&k=2&dx=0.4')
    expect(fetchMock.mock.calls.every(([, init]) => init?.signal === signal)).toBe(true)
  })

  it('surface a refusal as its FastAPI detail, and a malformed payload as a contract error', async () => {
    routeFetch({
      '/api/one-d/catalog': () => errorResponse('catalogue offline', 503),
      '/api/one-d/stationary': () => errorResponse('{"detail":"跳变不在格点上：x = 1.01 bohr 不是网格节点"}', 422),
      '/api/one-d/evolution': () => jsonResponse({ ...(EVOLUTION as object), times_au: [0] }),
    })
    await expect(fetchOneDCatalog()).rejects.toThrow('catalogue offline')
    await expect(fetchOneDStationary(experiment('infinite-well'), { width: 2, dx: 0.25 })).rejects.toThrow(
      '跳变不在格点上：x = 1.01 bohr 不是网格节点',
    )
    await expect(fetchOneDEvolution(experiment('free-packet'), { k: 2, dx: 0.4 })).rejects.toBeInstanceOf(
      Lab1dContractError,
    )
  })

  it('go through the installed transport, like every other fetcher', async () => {
    const seen: string[] = []
    setTransport({
      request(route, query) {
        seen.push(requestKey(route, query))
        return Promise.resolve(errorResponse('{"detail":"静态教材版未预计算这一组合。"}', 404))
      },
    })
    try {
      await expect(fetchOneDStationary(experiment('ring'), { basis: 'real' })).rejects.toThrow('静态教材版未预计算这一组合。')
    } finally {
      resetTransport()
    }
    expect(seen).toEqual(['/api/one-d/stationary?exp=ring&basis=real'])
    expect(fetchMock).not.toHaveBeenCalled()
  })
})
```

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm exec --no -- vitest run src/api/client.test.ts`
Expected: FAIL — the three new tests fail (`fetchOneDCatalog is not a function`); the 81 existing tests pass.

- [ ] **Step 6: Add the fetchers to `web/src/api/client.ts`.** Replace

```ts
import { parsePointCloud } from './qvpc'
import {
  currentFieldRequest,
  isosurfaceRequest,
  metadataRequest,
  ORBITAL_CATALOG_REQUEST,
```

with

```ts
import { parseOneDCatalog, parseOneDEvolutionPayload, parseOneDStationaryPayload } from './lab1dContract'
import { parsePointCloud } from './qvpc'
import {
  currentFieldRequest,
  isosurfaceRequest,
  metadataRequest,
  ONE_D_CATALOG_REQUEST,
  oneDEvolutionRequest,
  oneDStationaryRequest,
  ORBITAL_CATALOG_REQUEST,
```

replace

```ts
  type ApiRequest,
  type OrbitalRequestState,
} from './requests'
```

with

```ts
  type ApiRequest,
  type OneDValues,
  type OrbitalRequestState,
} from './requests'
```

replace

```ts
  IsosurfacePayload,
  OrbitalMetadata,
```

with

```ts
  IsosurfacePayload,
  OneDEvolutionPayload,
  OneDExperiment,
  OneDStationaryPayload,
  OrbitalMetadata,
```

and append at the end of the file:

```ts
/* ------------------------------------------------------------ one-dimensional lab */

/** `/api/one-d/catalog`, validated by `lab1dContract.ts`. */
export async function fetchOneDCatalog(signal?: AbortSignal): Promise<OneDExperiment[]> {
  const response = await send(ONE_D_CATALOG_REQUEST, signal)
  if (!response.ok) {
    throw await responseError(response)
  }
  return parseOneDCatalog(await response.json())
}

/**
 * One stationary experiment at one parameter combination. A refusal (422:
 * off-lattice value, workload, near-degenerate gap) or the static site's
 * "未预计算" 404 surfaces as its `detail`, exactly like the 3D routes.
 */
export async function fetchOneDStationary(
  entry: OneDExperiment,
  values: OneDValues,
  signal?: AbortSignal,
): Promise<OneDStationaryPayload> {
  const response = await send(oneDStationaryRequest(entry, values), signal)
  if (!response.ok) {
    throw await responseError(response)
  }
  return parseOneDStationaryPayload(await response.json())
}

/** One evolution run: all 121 frames in one payload, so scrubbing never asks again. */
export async function fetchOneDEvolution(
  entry: OneDExperiment,
  values: OneDValues,
  signal?: AbortSignal,
): Promise<OneDEvolutionPayload> {
  const response = await send(oneDEvolutionRequest(entry, values), signal)
  if (!response.ok) {
    throw await responseError(response)
  }
  return parseOneDEvolutionPayload(await response.json())
}
```

- [ ] **Step 7: Register the new module.** In `web/coverage-scope.json`, insert `"src/api/lab1dContract.ts",` into **both** `coverageGated` and `pragmaScanned`, right after `"src/api/client.ts",` (JavaScript default order: `client` < `lab1dContract` < `qvpc`). Check the order:

```bash
cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && node -e "const s=require('./coverage-scope.json');for(const k of ['coverageGated','pragmaScanned']){const a=s[k];if(JSON.stringify(a)!==JSON.stringify([...a].sort())||new Set(a).size!==a.length)throw new Error(k+' is not sorted and unique')}console.log('coverage-scope sorted')"
```

Expected: `coverage-scope sorted`. (Use the same command after every later `coverage-scope.json` edit.)

- [ ] **Step 8: Run both specs.**

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm exec --no -- vitest run src/api/lab1dContract.test.ts src/api/client.test.ts`
Expected: PASS — `Tests  125 passed (125)` (41 + 84).

- [ ] **Step 9: Full web gates, then commit.**

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm run test && npm run typecheck`
Expected: both exit 0; `lab1dContract.ts` measured about 96/91/100/96 on the prototype (floor 90/85/90/90).

```bash
cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d && git add web/src/api/lab1dContract.ts web/src/api/lab1dContract.test.ts web/src/api/client.ts web/src/api/client.test.ts web/coverage-scope.json && git commit -m "feat(web): validate the 1D catalogue and payloads at the wire and fetch them" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

### Task D3: Payload → view model (`lab1dAdapter.ts`)

Complexity: judgment

**Files:**
- Create: `web/src/api/lab1dAdapter.ts`
- Create (test): `web/src/api/lab1dAdapter.test.ts`
- Modify: `web/coverage-scope.json` (one entry in both lists)

**Interfaces:**
- Consumes: D1 types; D2 `parseOneDStationaryPayload`, `parseOneDEvolutionPayload` (tests only); Part C `model.ts` types (`Lab1dModel`, `StationaryModel`, `EvolutionModel`, `LevelModel`, `MetricModel`, `SeriesModel`, `WarningModel`, `ConvergenceModel`, `BudgetModel`); `formatFinite`, `formatFiniteUnit` from `web/src/components/format.ts`.
- Produces:
  - `toLab1dModel(payload: OneDPayload, identity: string, elapsed: string): Lab1dModel` — `identity` is the request key the payload answers (the stage's `data-scene-ready` value); `elapsed` is `elapsedText(…)`.
  - `elapsedText(elapsedMs: number | null): string` — `预计算` for `null`, else `本机往返耗时 {ms} ms` (never NaN).
  - `contractRows(payload, elapsed): { label: string; value: string }[]` — the 场景契约 rows in the order of the copy deck.
  - `lab1dReferences(payload): readonly string[]` — `metadata.references` (contract question Q2).
  - `displayUnit(unit: string | null | undefined): string | null` — `hartree → Ha`, `hbar/hartree → ħ/Eₕ`, `bohr^-1/2 → bohr⁻¹ᐟ²`, `bohr^-1 → bohr⁻¹`, `bohr → bohr`, others unchanged. View-model units are display strings (Q9).
  - `isEvolutionPayload(payload): payload is OneDEvolutionPayload`.
- Semantics fixed here (nothing is computed but differences of the payload's own numbers, ADR-0001):
  - `ConvergenceModel.levels[k].trueErrors[i] = energies_hartree[i][k] − reference_hartree[k]` (null when the reference is null); `estimates[i] = energies_hartree[i][k] − richardson_hartree[k]`; `order = observed_order[k]`; `pointSampling[k].errors[i] = point_sampling.energies_hartree[i][k] − reference_hartree[k]`.
  - `BudgetModel` only when both `convergence` and `box` exist: `grid = grid_error_estimate_hartree[k]`, `box = 0` when `below_precision[k]` else `box_error_estimate_hartree[k]`, `boxBelowPrecision`, `actual = energies_hartree[0][k] − reference_hartree[k]`.
  - Warnings come from the payload's top-level `warnings`; the deliberate demo from `metadata.deliberate_demo` (Q5). `potential.asymptoteLabel` is `null` (no payload field carries it; Q4).

- [ ] **Step 1: Write the failing test** `web/src/api/lab1dAdapter.test.ts`:

```ts
import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'

import {
  contractRows,
  displayUnit,
  elapsedText,
  isEvolutionPayload,
  lab1dReferences,
  toLab1dModel,
} from './lab1dAdapter'
import { parseOneDEvolutionPayload, parseOneDStationaryPayload } from './lab1dContract'
import type { OneDEvolutionPayload, OneDStationaryPayload } from './types'

const visual = (name: string): unknown =>
  JSON.parse(readFileSync(new URL(`../../../tests/fixtures/visual/${name}`, import.meta.url), 'utf-8'))

const STATIONARY = parseOneDStationaryPayload(visual('one-d-infinite-well-dx0.25.json'))
const EVOLUTION = parseOneDEvolutionPayload(visual('one-d-free-packet-small.json'))
const STATIONARY_KEY = '/api/one-d/stationary?exp=infinite-well&width=2&dx=0.25'
const EVOLUTION_KEY = '/api/one-d/evolution?exp=free-packet&k=2&dx=0.4'

/** A deep copy with `change` applied; the parsed fixtures stay untouched. */
function edited<T>(payload: T, change: (copy: T) => void): T {
  const copy = structuredClone(payload)
  change(copy)
  return copy
}

describe('toLab1dModel: a stationary payload', () => {
  const model = toLab1dModel(STATIONARY, STATIONARY_KEY, '预计算')
  if (model.kind !== 'stationary') throw new Error('expected a stationary model')

  it('keeps identity, title, grid, walls, headlines and the server verdicts as sent', () => {
    expect(model.identity).toBe(STATIONARY_KEY)
    expect(model.title).toBe(STATIONARY.metadata.title)
    expect(model.x).toBe(STATIONARY.x_bohr)
    expect(model.potential).toEqual({ x: STATIONARY.x_bohr, v: STATIONARY.potential_hartree, knots: null, asymptoteLabel: null })
    expect(model.walls).toEqual({ left: 'physical', right: 'physical' })
    expect(model.headlineIds).toBe(STATIONARY.headline_metric_ids)
    expect(model.warnings).toEqual(STATIONARY.warnings.map(({ id, text }) => ({ id, text })))
    expect(model.trust.map((metric) => [metric.id, metric.state])).toEqual(
      STATIONARY.trust.map((metric) => [metric.id, metric.state]),
    )
    expect(model.signConvention).toBe(STATIONARY.metadata.sign_convention)
    const demo = STATIONARY.metadata.deliberate_demo
    expect(model.deliberateDemo).toEqual(demo === null ? null : { warningIds: demo.warning_ids, note: demo.note })
  })

  it('maps every level field, and prints hartree as Ha', () => {
    expect(model.levels).toHaveLength(STATIONARY.levels.length)
    STATIONARY.levels.forEach((level, k) => {
      expect(model.levels[k]).toMatchObject({
        level: level.level,
        label: level.label,
        energy: level.energy_hartree,
        psiReal: level.psi_real,
        psiImag: level.psi_imag,
        nodes: level.nodes,
        turningPoints: level.turning_points_bohr,
        classification: level.classification,
        boxFlag: level.box_flag,
      })
      level.metrics.forEach((metric, index) => {
        expect(model.levels[k].metrics[index]).toMatchObject({
          id: metric.id,
          value: metric.value,
          referenceKind: metric.reference_kind,
          unit: displayUnit(metric.unit),
          scope: metric.scope,
        })
      })
    })
    // Spec §6: at Δx = 0.25 the fourth level is exactly 16 Ha (continuum 19.739209 Ha).
    expect(model.levels[3].energy).toBeCloseTo(16, 6)
  })

  it('measures the true error against the continuum reference and the estimate against Richardson', () => {
    const convergence = STATIONARY.convergence
    if (convergence === null || model.convergence === null) throw new Error('the fixture carries a ladder')
    expect(model.convergence.dx).toEqual(convergence.dx_bohr)
    expect(model.convergence.levels).toHaveLength(STATIONARY.levels.length)
    const fourth = model.convergence.levels[3]
    expect(fourth.trueErrors[0]).toBeCloseTo(16 - 19.739209, 5)
    fourth.trueErrors.forEach((error, row) => {
      expect(error).toBeCloseTo(convergence.energies_hartree[row][3] - (convergence.reference_hartree[3] as number), 12)
    })
    fourth.estimates.forEach((estimate, row) => {
      expect(estimate).toBeCloseTo(convergence.energies_hartree[row][3] - convergence.richardson_hartree[3], 12)
    })
    expect(fourth.order).toBe(convergence.observed_order[3])
    expect(model.convergence.pointSampling).toBeNull()
    // Physical walls: no box to double, so no budget.
    expect(model.budget).toBeNull()
  })

  it('keeps a missing reference or order as null, never as a number', () => {
    const noReference = edited(STATIONARY, (copy) => {
      if (copy.convergence === null) throw new Error('ladder expected')
      copy.convergence.reference_hartree[0] = null
      copy.convergence.observed_order[0] = null
    })
    const edit = toLab1dModel(noReference, STATIONARY_KEY, '预计算')
    if (edit.kind !== 'stationary' || edit.convergence === null) throw new Error('stationary expected')
    expect(edit.convergence.levels[0].trueErrors).toEqual([null, null, null])
    expect(edit.convergence.levels[0].order).toBeNull()
  })

  it('builds the point-sampling comparison and the error budget when the payload has them', () => {
    const k = STATIONARY.levels.length
    const withBox: OneDStationaryPayload = edited(STATIONARY, (copy) => {
      if (copy.convergence === null) throw new Error('ladder expected')
      copy.convergence.point_sampling = {
        energies_hartree: copy.convergence.energies_hartree.map((row) => row.map((value) => value + 0.001)),
        observed_order: Array.from({ length: k }, () => 1),
      }
      copy.box = {
        x_min_doubled_bohr: -2,
        x_max_doubled_bohr: 2,
        box_error_estimate_hartree: Array.from({ length: k }, (_, index) => 0.01 * (index + 1)),
        below_precision: Array.from({ length: k }, (_, index) => index === 0),
      }
    })
    const edit = toLab1dModel(withBox, STATIONARY_KEY, '预计算')
    if (edit.kind !== 'stationary' || edit.budget === null || edit.convergence?.pointSampling == null) {
      throw new Error('budget and point sampling expected')
    }
    const convergence = withBox.convergence as NonNullable<OneDStationaryPayload['convergence']>
    expect(edit.convergence.pointSampling[2].errors[0]).toBeCloseTo(
      convergence.energies_hartree[0][2] + 0.001 - (convergence.reference_hartree[2] as number),
      12,
    )
    expect(edit.convergence.pointSampling[2].order).toBe(1)
    // Below solver precision: reported as 0, and flagged so the chart can say 「低于求解精度」.
    expect(edit.budget.levels[0]).toMatchObject({ box: 0, boxBelowPrecision: true })
    expect(edit.budget.levels[1]).toMatchObject({
      level: 1,
      label: withBox.levels[1].label,
      grid: convergence.grid_error_estimate_hartree[1],
      box: 0.02,
      boxBelowPrecision: false,
    })
    expect(edit.budget.levels[1].actual).toBeCloseTo(
      convergence.energies_hartree[0][1] - (convergence.reference_hartree[1] as number),
      12,
    )
  })

  it('writes the scene-contract rows in the spec §4.4 order, the timing last', () => {
    expect(model.contract.map((row) => row.label)).toEqual([
      '边界',
      '计算盒',
      '格点数 N',
      'Δx',
      '显示步长',
      '取势规则',
      '跳变在格点上',
      '本征求解器',
      '符号约定',
      '参照种类',
      '耗时',
    ])
    const row = (label: string): string => model.contract.find((entry) => entry.label === label)?.value ?? ''
    expect(row('边界')).toBe('Dirichlet（ψ = 0）；左：无限高墙，右：无限高墙')
    expect(row('计算盒')).toBe('[-1.0000, 1.0000 bohr]，盒长 2.0000 bohr')
    expect(row('格点数 N')).toBe(String(STATIONARY.metadata.points))
    expect(row('Δx')).toBe('0.2500 bohr')
    expect(row('跳变在格点上')).toBe('光滑势，无跳变')
    expect(row('本征求解器')).toBe('三对角本征求解（eigh_tridiagonal）')
    expect(row('参照种类')).toContain('解析解')
    expect(row('耗时')).toBe('预计算')
  })
})

describe('toLab1dModel: an evolution payload', () => {
  const model = toLab1dModel(EVOLUTION, EVOLUTION_KEY, elapsedText(812.4))
  if (model.kind !== 'evolution') throw new Error('expected an evolution model')

  it('carries all 121 frames, the series and the run numbers as sent', () => {
    expect(isEvolutionPayload(EVOLUTION)).toBe(true)
    expect(isEvolutionPayload(STATIONARY)).toBe(false)
    expect(model.times).toBe(EVOLUTION.times_au)
    expect(model.times).toHaveLength(121)
    expect(model.psiReal).toBe(EVOLUTION.psi_real)
    expect(model.psiImag).toBe(EVOLUTION.psi_imag)
    expect(model.densityMax).toBe(EVOLUTION.density_max)
    expect(model.energy0).toBe(EVOLUTION.metadata.energy0_hartree)
    expect(model.stepsPerFrame).toBe(EVOLUTION.metadata.substeps_per_frame)
    expect(model.dt).toBe(EVOLUTION.metadata.dt_au)
    expect(model.firstEdgeFrame).toBe(EVOLUTION.first_edge_frame)
    expect(model.referenceDensity).toBe(EVOLUTION.reference_density)
    expect(model.walls).toEqual({ left: 'computational', right: 'computational' })
    expect(model.series.map((series) => series.id)).toEqual(EVOLUTION.series.map((series) => series.id))
    const mean = model.series.find((series) => series.id === 'mean_x')
    expect(mean?.unit).toBe('bohr')
    expect(mean?.values).toBe(EVOLUTION.series.find((series) => series.id === 'mean_x')?.values)
  })

  it('adds the time-stepping rows and the measured round trip', () => {
    expect(model.contract.map((row) => row.label)).toEqual([
      '边界',
      '计算盒',
      '格点数 N',
      'Δx',
      '显示步长',
      '取势规则',
      '跳变在格点上',
      '格式',
      'Δt',
      '每帧步数',
      '总步数',
      '帧数',
      '运行时长',
      'E_ref',
      '初态 ⟨H⟩',
      '符号约定',
      '参照种类',
      '耗时',
    ])
    const row = (label: string): string => model.contract.find((entry) => entry.label === label)?.value ?? ''
    expect(row('边界')).toBe('Dirichlet（ψ = 0）；左：计算盒壁，右：计算盒壁')
    expect(row('格式')).toBe('Crank–Nicolson（推进 H − E_ref）')
    expect(row('帧数')).toBe('121（f = 0…120）')
    expect(row('耗时')).toBe('本机往返耗时 812 ms')
  })
})

describe('the small helpers', () => {
  it('prints the wire units the way the lab does, and passes unknown ones through', () => {
    expect(['bohr', 'hartree', 'hbar/hartree', 'bohr^-1/2', 'bohr^-1', 'rad', null, undefined].map(displayUnit)).toEqual([
      'bohr',
      'Ha',
      'ħ/Eₕ',
      'bohr⁻¹ᐟ²',
      'bohr⁻¹',
      'rad',
      null,
      null,
    ])
  })

  it('says 预计算 for the static site and never prints a non-finite time', () => {
    expect(elapsedText(null)).toBe('预计算')
    expect(elapsedText(Number.NaN)).toBe('本机往返耗时 — ms')
  })

  it('names a periodic grid, a stepped potential and the references', () => {
    const ring: OneDStationaryPayload = edited(STATIONARY, (copy) => {
      copy.metadata.boundary = 'periodic'
      copy.metadata.walls = { left: 'periodic', right: 'periodic' }
      copy.potential_knots = { x_bohr: [-0.5, -0.5], v_hartree: [0, -10] }
      copy.metadata.jumps_on_nodes = false
      copy.trust = []
      copy.metrics = []
      copy.levels = copy.levels.map((level) => ({ ...level, metrics: [] }))
    })
    const rows = contractRows(ring, '预计算')
    const row = (label: string): string => rows.find((entry) => entry.label === label)?.value ?? ''
    expect(row('边界')).toBe('周期（两端相接）；左：两端相接，右：两端相接')
    expect(row('本征求解器')).toBe('循环矩阵本征求解，简并对内按对称性定标')
    expect(row('跳变在格点上')).toBe('否')
    expect(row('参照种类')).toBe('无')
    expect(lab1dReferences(STATIONARY)).toBe(STATIONARY.metadata.references)
    const stepped = toLab1dModel(ring, STATIONARY_KEY, '预计算')
    expect(stepped.potential.knots).toEqual({ x: [-0.5, -0.5], v: [0, -10] })
  })

  it('reads the reference kinds of an evolution run from its series too', () => {
    const quiet: OneDEvolutionPayload = edited(EVOLUTION, (copy) => {
      copy.metrics = []
      copy.trust = []
      copy.series = copy.series.map((series) => ({ ...series, reference_kind: '无' as const }))
    })
    expect(contractRows(quiet, '预计算').find((row) => row.label === '参照种类')?.value).toBe('无')
  })
})
```

The two physics anchors (`levels[3].energy ≈ 16` and the fourth level's true error ≈ 16 − 19.739209 at Δx = 0.25) are spec §6's infinite-well numbers: the discrete spectrum `(2/Δx²)·sin²(nπΔx/(2L))` gives exactly 16 Ha for n = 4, L = 2, Δx = 0.25, and the continuum value is `n²π²/(2L²)` = 19.739209 Ha.

- [ ] **Step 2: Run it and watch it fail.**

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm exec --no -- vitest run src/api/lab1dAdapter.test.ts`
Expected: FAIL — `Failed to resolve import "./lab1dAdapter"`.

- [ ] **Step 3: Write `web/src/api/lab1dAdapter.ts`:**

```ts
/**
 * Payload -> view model: the one place the 1D wire format (snake_case,
 * `lab1dContract.ts`-validated) becomes Part C's `Lab1dModel`.
 *
 * Nothing here computes physics (ADR-0001): every number is the server's,
 * copied or differenced against another number of the same payload (a true
 * error is an energy minus its reference). What the adapter adds is
 * presentation: display units, the scene-contract rows, and the models of the
 * convergence and budget views.
 */
import type {
  BudgetModel,
  ConvergenceModel,
  EvolutionModel,
  Lab1dModel,
  LevelModel,
  MetricModel,
  SeriesModel,
  StationaryModel,
  WarningModel,
} from '../components/lab1d/model'
import { formatFinite, formatFiniteUnit } from '../components/format'
import type {
  OneDEvolutionPayload,
  OneDLevel,
  OneDMetric,
  OneDPayload,
  OneDSeries,
  OneDStationaryPayload,
  OneDWarning,
} from './types'

/** The wire's unit strings (contracts "Shared conventions") as the lab prints them. */
const DISPLAY_UNITS: Readonly<Record<string, string>> = {
  bohr: 'bohr',
  hartree: 'Ha',
  'hbar/hartree': 'ħ/Eₕ',
  'bohr^-1/2': 'bohr⁻¹ᐟ²',
  'bohr^-1': 'bohr⁻¹',
}

export function displayUnit(unit: string | null | undefined): string | null {
  if (unit === null || unit === undefined) return null
  return DISPLAY_UNITS[unit] ?? unit
}

const BOUNDARY_TEXT: Readonly<Record<string, string>> = {
  dirichlet: 'Dirichlet（ψ = 0）',
  periodic: '周期（两端相接）',
}
const WALL_TEXT: Readonly<Record<string, string>> = {
  physical: '无限高墙',
  computational: '计算盒壁',
  periodic: '两端相接',
}
const SCHEME_TEXT: Readonly<Record<string, string>> = {
  'crank-nicolson': 'Crank–Nicolson（推进 H − E_ref）',
  'split-operator': 'Strang 分裂算符（V/2 – T – V/2，动能步用 FFT）',
}
const SAMPLING_TEXT: Readonly<Record<string, string>> = {
  'cell-average': '精确格平均',
  point: '逐点取样',
}

/** A timing row value: the measured live round trip, or the static site's word for it. */
export function elapsedText(elapsedMs: number | null): string {
  return elapsedMs === null ? '预计算' : `本机往返耗时 ${formatFinite(elapsedMs, { kind: 'fixed', digits: 0 })} ms`
}

export function isEvolutionPayload(payload: OneDPayload): payload is OneDEvolutionPayload {
  return 'times_au' in payload
}

function metricModel(metric: OneDMetric): MetricModel {
  return {
    id: metric.id,
    label: metric.label,
    unit: displayUnit(metric.unit),
    value: metric.value,
    reference: metric.reference ?? null,
    referenceKind: metric.reference_kind,
    error: metric.error ?? null,
    threshold: metric.threshold ?? null,
    state: metric.state,
    scope: metric.scope,
  }
}

function warningModel(warning: OneDWarning): WarningModel {
  return { id: warning.id, text: warning.text }
}

function seriesModel(series: OneDSeries): SeriesModel {
  return {
    id: series.id,
    label: series.label,
    unit: displayUnit(series.unit),
    scale: series.scale,
    values: series.values,
    reference: series.reference_values ?? null,
    referenceKind: series.reference_kind,
    threshold: series.threshold ?? null,
  }
}

function levelModel(level: OneDLevel): LevelModel {
  return {
    level: level.level,
    label: level.label,
    energy: level.energy_hartree,
    psiReal: level.psi_real,
    psiImag: level.psi_imag ?? null,
    nodes: level.nodes ?? null,
    turningPoints: level.turning_points_bohr,
    classification: level.classification,
    boxFlag: level.box_flag,
    metrics: level.metrics.map(metricModel),
  }
}

/** `a - b`, or null when either side is missing: an error needs both numbers. */
const difference = (a: number | null | undefined, b: number | null | undefined): number | null =>
  a === null || a === undefined || b === null || b === undefined ? null : a - b

function convergenceModel(payload: OneDStationaryPayload): ConvergenceModel | null {
  const convergence = payload.convergence ?? null
  if (convergence === null) return null
  const reference = convergence.reference_hartree
  const point = convergence.point_sampling ?? null
  return {
    dx: convergence.dx_bohr,
    levels: payload.levels.map((level, k) => ({
      level: level.level,
      label: level.label,
      // True error: against the continuum reference (analytic, root, ...).
      trueErrors: convergence.energies_hartree.map((row) => difference(row[k], reference[k])),
      // Richardson estimate: against the extrapolated value.
      estimates: convergence.energies_hartree.map((row) => difference(row[k], convergence.richardson_hartree[k])),
      order: convergence.observed_order[k] ?? null,
    })),
    pointSampling:
      point === null
        ? null
        : payload.levels.map((level, k) => ({
            level: level.level,
            errors: point.energies_hartree.map((row) => difference(row[k], reference[k])),
            order: point.observed_order[k] ?? null,
          })),
  }
}

/** Only where a computational box was doubled (spec §4.4 budget view). */
function budgetModel(payload: OneDStationaryPayload): BudgetModel | null {
  const convergence = payload.convergence ?? null
  const box = payload.box ?? null
  if (convergence === null || box === null) return null
  return {
    levels: payload.levels.map((level, k) => {
      const below = box.below_precision[k]
      return {
        level: level.level,
        label: level.label,
        grid: convergence.grid_error_estimate_hartree[k],
        // contracts: a box estimate below solver precision is reported as 0.
        box: below ? 0 : box.box_error_estimate_hartree[k],
        boxBelowPrecision: below,
        actual: difference(convergence.energies_hartree[0][k], convergence.reference_hartree[k]),
      }
    }),
  }
}

const bohr = (value: number): string => formatFiniteUnit(value, { kind: 'magnitude', digits: 4 }, 'bohr')
const hartree = (value: number): string => formatFiniteUnit(value, { kind: 'magnitude', digits: 6 }, 'Ha')
const timeAu = (value: number): string => formatFiniteUnit(value, { kind: 'magnitude', digits: 4 }, 'ħ/Eₕ')

/** Every reference kind the payload's numbers are checked against, "无" left out. */
function referenceKinds(payload: OneDPayload): string {
  const kinds = new Set<string>()
  const add = (kind: string): void => {
    if (kind !== '无') kinds.add(kind)
  }
  for (const metric of [...payload.metrics, ...payload.trust]) add(metric.reference_kind)
  if (isEvolutionPayload(payload)) {
    for (const series of payload.series) add(series.reference_kind)
  } else {
    for (const level of payload.levels) for (const metric of level.metrics) add(metric.reference_kind)
  }
  return kinds.size === 0 ? '无' : [...kinds].join('、')
}

/** The 场景契约 tab: how this picture was computed, one row per convention (spec §4.4). */
export function contractRows(payload: OneDPayload, elapsed: string): { label: string; value: string }[] {
  const meta = payload.metadata
  const length = meta.x_max_bohr - meta.x_min_bohr
  const rows: { label: string; value: string }[] = [
    { label: '边界', value: `${BOUNDARY_TEXT[meta.boundary] ?? meta.boundary}；左：${WALL_TEXT[meta.walls.left]}，右：${WALL_TEXT[meta.walls.right]}` },
    { label: '计算盒', value: `[${formatFinite(meta.x_min_bohr, { kind: 'magnitude', digits: 4 })}, ${bohr(meta.x_max_bohr)}]，盒长 ${bohr(length)}` },
    { label: '格点数 N', value: String(meta.points) },
    { label: 'Δx', value: bohr(meta.dx_bohr) },
    { label: '显示步长', value: `每 ${meta.display_stride} 个节点取 1 个显示点` },
    { label: '取势规则', value: SAMPLING_TEXT[meta.potential_sampling] ?? meta.potential_sampling },
    {
      label: '跳变在格点上',
      value: payload.potential_knots === null || payload.potential_knots === undefined ? '光滑势，无跳变' : meta.jumps_on_nodes ? '是' : '否',
    },
  ]
  if (isEvolutionPayload(payload)) {
    const run = payload.metadata
    rows.push(
      { label: '格式', value: SCHEME_TEXT[run.scheme ?? ''] ?? String(run.scheme) },
      { label: 'Δt', value: timeAu(run.dt_au) },
      { label: '每帧步数', value: String(run.substeps_per_frame) },
      { label: '总步数', value: String(run.steps) },
      { label: '帧数', value: `${payload.times_au.length}（f = 0…${payload.times_au.length - 1}）` },
      { label: '运行时长', value: timeAu(run.duration_au) },
      { label: 'E_ref', value: hartree(run.e_ref_hartree) },
      { label: '初态 ⟨H⟩', value: hartree(run.energy0_hartree) },
    )
  } else {
    rows.push({
      label: '本征求解器',
      value: meta.boundary === 'periodic' ? '循环矩阵本征求解，简并对内按对称性定标' : '三对角本征求解（eigh_tridiagonal）',
    })
  }
  rows.push(
    { label: '符号约定', value: meta.sign_convention },
    { label: '参照种类', value: referenceKinds(payload) },
    { label: '耗时', value: elapsed },
  )
  return rows
}

/** The bibliography keys the 引用 tab lists (contracts: `metadata.references`). */
export function lab1dReferences(payload: OneDPayload): readonly string[] {
  return payload.metadata.references
}

/**
 * The view model C's stage, inspector, legend and time pill draw.
 * `identity` is the request key the payload answers; `elapsed` is
 * `elapsedText(...)` for this fetch.
 */
export function toLab1dModel(payload: OneDPayload, identity: string, elapsed: string): Lab1dModel {
  const meta = payload.metadata
  const knots = payload.potential_knots ?? null
  const common = {
    identity,
    title: meta.title,
    x: payload.x_bohr,
    potential: {
      x: payload.x_bohr,
      v: payload.potential_hartree,
      knots: knots === null ? null : { x: knots.x_bohr, v: knots.v_hartree },
      asymptoteLabel: null,
    },
    walls: { left: meta.walls.left, right: meta.walls.right },
    headlineIds: payload.headline_metric_ids,
    runMetrics: payload.metrics.map(metricModel),
    trust: payload.trust.map(metricModel),
    warnings: payload.warnings.map(warningModel),
    deliberateDemo:
      meta.deliberate_demo === null || meta.deliberate_demo === undefined
        ? null
        : { warningIds: meta.deliberate_demo.warning_ids, note: meta.deliberate_demo.note },
    signConvention: meta.sign_convention,
    contract: contractRows(payload, elapsed),
  }
  if (isEvolutionPayload(payload)) {
    const evolution: EvolutionModel = {
      ...common,
      kind: 'evolution',
      times: payload.times_au,
      psiReal: payload.psi_real,
      psiImag: payload.psi_imag,
      densityMax: payload.density_max,
      energy0: payload.metadata.energy0_hartree,
      series: payload.series.map(seriesModel),
      firstEdgeFrame: payload.first_edge_frame ?? null,
      stepsPerFrame: payload.metadata.substeps_per_frame,
      dt: payload.metadata.dt_au,
      referenceDensity: payload.reference_density ?? null,
    }
    return evolution
  }
  const stationary: StationaryModel = {
    ...common,
    kind: 'stationary',
    levels: payload.levels.map(levelModel),
    convergence: convergenceModel(payload),
    budget: budgetModel(payload),
  }
  return stationary
}
```

- [ ] **Step 4: Run the test.**

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm exec --no -- vitest run src/api/lab1dAdapter.test.ts`
Expected: PASS — `Tests  12 passed (12)`.

- [ ] **Step 5: Register the module.** In `web/coverage-scope.json`, insert `"src/api/lab1dAdapter.ts",` into both `coverageGated` and `pragmaScanned`, right after `"src/api/client.ts",` (so the order is `client.ts`, `lab1dAdapter.ts`, `lab1dContract.ts`). Run the sort check from D2 Step 7; expected `coverage-scope sorted`.

- [ ] **Step 6: Full web gates, then commit.**

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm run test && npm run typecheck`
Expected: both exit 0 (the prototype measured 100/87.7/100/100 for `lab1dAdapter.ts`).

```bash
cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d && git add web/src/api/lab1dAdapter.ts web/src/api/lab1dAdapter.test.ts web/coverage-scope.json && git commit -m "feat(web): turn 1D payloads into the stage's view model and scene-contract rows" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

### Task D4: Live lattice, static stops and the static overlay (`lab1dCapability.ts`)

Complexity: integration

**Files:**
- Create: `web/src/api/lab1dCapability.ts`
- Create (test): `web/src/api/lab1dCapability.test.ts`
- Modify: `web/src/api/capability.ts` (one exported function before `staticCapabilityFor`)
- Modify: `web/coverage-scope.json` (one entry in both lists)

**Interfaces:**
- Consumes: D1 `oneDRequest`, `OneDValue`, `OneDValues`, `OneDExperiment`, `OneDParameter`; D2 `parseOneDCatalog` (tests); D3 `displayUnit`; `capability.ts`'s `NOT_PRECOMPUTED_DETAIL`, `staticCatalogSpec()`, `setStaticCatalog()`; Part B's `StaticSpec.one_d.experiments`; Part C's `ExperimentOption`, `ParameterControl` (shapes in "Part C props this plan assumes").
- Produces:
  - `capability.ts`: `hasStaticEntry(key: string): boolean` — true when the installed static manifest lists the literal key; false live.
  - `lab1dCapability.ts`: `CHIP_LIMIT = 3`; `liveOptions(p): readonly OneDValue[]` (`live_choices`, else `live_min + i·live_step` spelled with 12 significant digits so `0.1 × 3` is `0.3`, else `static_values`); `controlOptions(p, staticMode)`; `matchOption(options, raw): OneDValue | undefined` (strings by id, numbers within 1e-9 relative, only plain decimals; returns the catalogue's own value); `defaultValues(entry)`; `staticCombinations(entry): Record<string, OneDValue>[]` (cartesian, catalogue order); `nearestStaticValues(entry, values)`; `parameterValueText(entry, p, value, values)` (「label = value unit」 plus 「（N = L/Δx − 1）」 for `dx` where the box is a parameter: `width` of `infinite-well`, `2·box` of `harmonic-oscillator` and `finite-well`); `parameterControls(entry, values, staticMode): ParameterControl[]`; `experimentOptions(catalog): ExperimentOption[]`; `type Lab1dAvailability = { status: 'available' } | { status: 'not_precomputed'; reason: string }`; `lab1dAvailability(entry, values): Lab1dAvailability` (live: always available; static: the manifest key decides; a miss says `NOT_PRECOMPUTED_DETAIL` + `最近的预计算组合：…。`, or `NOT_PRECOMPUTED_DETAIL` + `目录没有收录这个一维实验。` when the spec left the experiment out).

- [ ] **Step 1: Write the failing test** `web/src/api/lab1dCapability.test.ts`:

```ts
import { readFileSync } from 'node:fs'
import { afterEach, describe, expect, it } from 'vitest'

import { NOT_PRECOMPUTED_DETAIL, setStaticCatalog } from './capability'
import {
  CHIP_LIMIT,
  controlOptions,
  defaultValues,
  experimentOptions,
  lab1dAvailability,
  liveOptions,
  matchOption,
  nearestStaticValues,
  parameterControls,
  parameterValueText,
  staticCombinations,
} from './lab1dCapability'
import { parseOneDCatalog } from './lab1dContract'
import { oneDRequest } from './requests'
import { parseStaticSpec, type StaticManifest } from './staticCatalog'
import { requestKey } from './transport'
import type { OneDExperiment, OneDParameter } from './types'

const readJson = (relative: string): unknown =>
  JSON.parse(readFileSync(new URL(relative, import.meta.url), 'utf-8'))

const CATALOG = parseOneDCatalog(readJson('../../../tests/fixtures/visual/catalog-one-d.json'))
const SPEC = parseStaticSpec(readJson('../../tools/fixtures/spec.json'))
const experiment = (id: string): OneDExperiment => {
  const found = CATALOG.find((entry) => entry.id === id)
  if (found === undefined) throw new Error(`no ${id}`)
  return found
}
const parameter = (id: string, name: string): OneDParameter => {
  const found = experiment(id).parameters.find((entry) => entry.id === name)
  if (found === undefined) throw new Error(`no ${id}.${name}`)
  return found
}
const keyOf = (entry: OneDExperiment, values: Record<string, string | number>): string => {
  const request = oneDRequest(entry, values)
  return requestKey(request.route, request.query)
}

/** A manifest listing exactly the static combinations, as the enumerator exports them. */
function staticSite(): StaticManifest {
  const keys = CATALOG.flatMap((entry) => staticCombinations(entry).map((values) => keyOf(entry, values)))
  return {
    format: 'quviz-static/1',
    version: '0000000000000000',
    spec: SPEC,
    entries: Object.fromEntries(
      keys.map((key) => [key, { file: 'files/000000000000000000000000.json', status: 200, content_type: 'application/json', headers: {} }]),
    ),
  }
}

afterEach(() => {
  setStaticCatalog(null)
})

describe('the live lattice', () => {
  it('steps from live_min to live_max, spelled without float dust', () => {
    const width = liveOptions(parameter('infinite-well', 'width'))
    expect(width).toHaveLength(40)
    expect([width[0], width[1], width[39]]).toEqual([0.5, 1, 20])
    const sep = liveOptions(parameter('double-well', 'sep'))
    expect(sep).toHaveLength(61)
    expect(sep[7]).toBe(0.35)
    expect(sep[60]).toBe(3)
    expect(liveOptions(parameter('free-packet', 'k'))).toContain(-6)
  })

  it('uses live_choices where the catalogue lists them', () => {
    expect(liveOptions(parameter('infinite-well', 'dx'))).toEqual(parameter('infinite-well', 'dx').live_choices)
    expect(liveOptions(parameter('ring', 'basis'))).toContain('real')
  })

  it('spells every live option as a plain decimal or a choice id, as the request keys need', () => {
    for (const entry of CATALOG) {
      for (const each of entry.parameters) {
        for (const option of liveOptions(each)) {
          if (typeof option === 'number') expect(String(option), `${entry.id}.${each.id}`).toMatch(/^-?\d+(?:\.\d+)?$/)
          else expect(option, `${entry.id}.${each.id}`).toMatch(/^[a-z0-9][a-z0-9-]*$/)
        }
      }
    }
  })

  it('holds every static value on the live lattice, so a textbook link survives the parser', () => {
    for (const entry of CATALOG) {
      for (const each of entry.parameters) {
        for (const value of each.static_values) {
          expect(matchOption(liveOptions(each), value), `${entry.id}.${each.id}=${String(value)}`).toBe(value)
        }
        expect(matchOption(liveOptions(each), each.default), `${entry.id}.${each.id} default`).toBe(each.default)
      }
    }
  })
})

describe('matchOption', () => {
  const sep = liveOptions(parameter('double-well', 'sep'))

  it.each<[string | number, number | string | undefined]>([
    ['0.35', 0.35],
    [0.35000000000000003, 0.35],
    ['3', 3],
    ['0.351', undefined],
    ['3.05', undefined],
    ['1e-1', undefined],
    ['.5', undefined],
    ['abc', undefined],
  ])('finds %j on the separation lattice as %j', (raw, expected) => {
    expect(matchOption(sep, raw)).toBe(expected)
  })

  it('matches choices by their id, a number by value, and -0 as 0', () => {
    expect(matchOption(['complex', 'real'], 'real')).toBe('real')
    expect(matchOption(['complex', 'real'], 'Real')).toBeUndefined()
    expect(matchOption(liveOptions(parameter('free-packet', 'k')), '-0')).toBe(0)
    expect(Object.is(matchOption(liveOptions(parameter('free-packet', 'k')), '-0'), 0)).toBe(true)
  })
})

describe('static combinations', () => {
  it('are the cartesian product of the static values: 49 over the catalogue (spec §6)', () => {
    expect(CATALOG.map((entry) => staticCombinations(entry).length)).toEqual([5, 6, 6, 3, 2, 3, 6, 2, 4, 9, 3])
    expect(CATALOG.reduce((total, entry) => total + staticCombinations(entry).length, 0)).toBe(49)
  })

  it('list every parameter, in catalogue order', () => {
    const [first] = staticCombinations(experiment('barrier'))
    expect(Object.keys(first)).toEqual(['height', 'energy', 'width'])
    expect(first).toEqual({ height: 1, energy: 0.5, width: 0.5 })
    expect(defaultValues(experiment('barrier'))).toEqual(
      Object.fromEntries(experiment('barrier').parameters.map((each) => [each.id, each.default])),
    )
  })

  it('find the nearest exported combination, the first of a tie', () => {
    expect(nearestStaticValues(experiment('infinite-well'), { width: 3, dx: 0.0078125 })).toEqual({
      width: 2,
      dx: 0.015625,
    })
    expect(nearestStaticValues(experiment('infinite-well'), { width: 2, dx: 0.1875 })).toEqual({ width: 2, dx: 0.25 })
    expect(nearestStaticValues(experiment('ring'), { basis: 'real' })).toEqual({ basis: 'real' })
    expect(nearestStaticValues(experiment('ring'), { basis: 'mystery' })).toEqual({ basis: 'complex' })
  })
})

describe('parameterControls', () => {
  it('offers the live lattice as a slider, with the physical value spoken', () => {
    const entry = experiment('infinite-well')
    const [width, dx] = parameterControls(entry, { width: 2, dx: 0.0625 }, false)
    expect(width).toMatchObject({ id: 'width', presentation: 'slider', index: 3, unit: 'bohr' })
    expect(width.options).toHaveLength(40)
    expect(dx).toMatchObject({ id: 'dx', presentation: 'slider', index: 2 })
    expect(dx.optionTexts[2]).toBe(`${parameter('infinite-well', 'dx').label} = 0.0625 bohr（N = 31）`)
  })

  it('offers the static values by index on the static site, as chips when there are 3 or fewer', () => {
    const entry = experiment('harmonic-oscillator')
    const controls = parameterControls(entry, { omega: 1, box: 10, dx: 0.02 }, true)
    expect(controls.map((control) => [control.id, control.presentation, control.options.length, control.index])).toEqual([
      ['omega', 'chips', 1, 0],
      ['box', 'chips', 2, 1],
      ['dx', 'chips', 3, 2],
    ])
    // N = 2X / Δx - 1 for a ±X box.
    expect(controls[2].optionTexts[2]).toBe(`${parameter('harmonic-oscillator', 'dx').label} = 0.02 bohr（N = 999）`)
    expect(CHIP_LIMIT).toBe(3)
  })

  it('says -1 when the value is not a stop, and leaves N out where no box length is a parameter', () => {
    const [width] = parameterControls(experiment('infinite-well'), { width: 3, dx: 0.25 }, true)
    expect(width.index).toBe(-1)
    const entry = experiment('free-packet')
    expect(parameterValueText(entry, parameter('free-packet', 'dx'), 0.4, { k: 2, dx: 0.4 })).toBe(
      `${parameter('free-packet', 'dx').label} = 0.4 bohr`,
    )
    expect(controlOptions(parameter('free-packet', 'k'), true)).toEqual(parameter('free-packet', 'k').static_values)
  })

  it('counts the interior points of a ±X box, and falls back to the default for a missing value', () => {
    const well = experiment('finite-well')
    expect(parameterValueText(well, parameter('finite-well', 'dx'), 0.005, { depth: 10, halfwidth: 1, box: 8, dx: 0.005 })).toBe(
      `${parameter('finite-well', 'dx').label} = 0.005 bohr（N = 3199）`,
    )
    const ring = experiment('ring')
    const [basis] = parameterControls(ring, {}, false)
    expect(basis.options[basis.index]).toBe(parameter('ring', 'basis').default)
    expect(basis.unit).toBeNull()
  })

  it('lists the experiments in catalogue order', () => {
    expect(experimentOptions(CATALOG)[9]).toEqual({ id: 'barrier', title: experiment('barrier').title, chapter: 17, kind: 'evolution' })
  })
})

describe('lab1dAvailability', () => {
  it('always answers "available" live: the server is the judge there', () => {
    expect(lab1dAvailability(experiment('infinite-well'), { width: 3.5, dx: 0.0078125 })).toEqual({ status: 'available' })
  })

  it('answers from the manifest on the static site, naming the nearest exported combination', () => {
    setStaticCatalog(staticSite())
    const entry = experiment('infinite-well')
    expect(lab1dAvailability(entry, { width: 2, dx: 0.125 })).toEqual({ status: 'available' })
    const miss = lab1dAvailability(entry, { width: 3, dx: 0.0078125 })
    expect(miss.status).toBe('not_precomputed')
    const reason = miss.status === 'not_precomputed' ? miss.reason : ''
    expect(reason.startsWith(NOT_PRECOMPUTED_DETAIL)).toBe(true)
    expect(reason).toBe(
      `${NOT_PRECOMPUTED_DETAIL}最近的预计算组合：${parameter('infinite-well', 'width').label} = 2 bohr，` +
        `${parameter('infinite-well', 'dx').label} = 0.015625 bohr。`,
    )
  })

  it('names a unitless choice without a unit', () => {
    setStaticCatalog(staticSite())
    expect(lab1dAvailability(experiment('ring'), { basis: 'hexagonal' })).toEqual({
      status: 'not_precomputed',
      reason: `${NOT_PRECOMPUTED_DETAIL}最近的预计算组合：${parameter('ring', 'basis').label} = complex。`,
    })
  })

  it('says so when the spec left the whole experiment out', () => {
    setStaticCatalog({ ...staticSite(), spec: { ...SPEC, one_d: { experiments: ['ring'] } }, entries: {} })
    const miss = lab1dAvailability(experiment('barrier'), { height: 1, energy: 0.5, width: 1 })
    expect(miss).toEqual({ status: 'not_precomputed', reason: `${NOT_PRECOMPUTED_DETAIL}目录没有收录这个一维实验。` })
  })
})
```

The static-combination counts `[5, 6, 6, 3, 2, 3, 6, 2, 4, 9, 3]` (49 in all) are spec §6's; the test `holds every static value on the live lattice…` is the guard that a textbook deep link to a static combination survives the tolerant parser of D7.

- [ ] **Step 2: Run it and watch it fail.**

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm exec --no -- vitest run src/api/lab1dCapability.test.ts`
Expected: FAIL — `Failed to resolve import "./lab1dCapability"`.

- [ ] **Step 3: Add `hasStaticEntry` to `web/src/api/capability.ts`.** Replace

```ts
/** The static answer for a spec, without an installed catalogue: the enumerator's view. */
```

with

```ts
/**
 * True when the installed static catalogue lists this literal request key.
 * Live mode: false. The 1D lab (lab1dCapability.ts) asks this before it
 * fetches, exactly as `isPrecomputed` does for a scene plan.
 */
export function hasStaticEntry(key: string): boolean {
  return staticOverlay !== null && staticOverlay.keys.has(key)
}

/** The static answer for a spec, without an installed catalogue: the enumerator's view. */
```

- [ ] **Step 4: Write `web/src/api/lab1dCapability.ts`:**

```ts
/**
 * What the 1D controls may offer, and what the static site can answer.
 *
 * The catalogue (`/api/one-d/catalog`, contracts "Catalogue") is the single
 * source: a numeric parameter lives on `live_min + i * live_step` or on its
 * `live_choices`; the static site exported the cartesian product of every
 * parameter's `static_values` (spec D12). Nothing here knows an experiment's
 * physics -- only the lattice the server promised to accept.
 */
import type { ExperimentOption, ParameterControl } from '../components/lab1d/model'
import { hasStaticEntry, NOT_PRECOMPUTED_DETAIL, staticCatalogSpec } from './capability'
import { displayUnit } from './lab1dAdapter'
import { oneDRequest, type OneDValue, type OneDValues } from './requests'
import { requestKey } from './transport'
import type { OneDExperiment, OneDParameter } from './types'

/** Relative tolerance for "this number is that lattice point" (contracts: Python parses with float()). */
const LATTICE_TOLERANCE = 1e-9
/** A plain decimal as `String(number)` spells a lattice value: no exponent, no leading '+'. */
const DECIMAL = /^-?\d+(?:\.\d+)?$/
/** Spec §4.4: a parameter with this many stops or fewer renders as chips. */
export const CHIP_LIMIT = 3

/** `min + index * step`, with float dust removed (0.1 + 2 * 0.1 is 0.3, not 0.30000000000000004). */
function latticeValue(min: number, step: number, index: number): number {
  return Number((min + index * step).toPrecision(12))
}

/** The values the live server accepts for a parameter, in order. */
export function liveOptions(parameter: OneDParameter): readonly OneDValue[] {
  const choices = parameter.live_choices ?? null
  if (choices !== null) return choices
  const min = parameter.live_min ?? null
  const max = parameter.live_max ?? null
  const step = parameter.live_step ?? null
  if (min === null || max === null || step === null) return parameter.static_values
  const count = Math.round((max - min) / step)
  return Array.from({ length: count + 1 }, (_, index) => latticeValue(min, step, index))
}

/** The stops a control moves over: the static values on the static site, the live lattice otherwise. */
export function controlOptions(parameter: OneDParameter, staticMode: boolean): readonly OneDValue[] {
  return staticMode ? parameter.static_values : liveOptions(parameter)
}

/**
 * The option `raw` names -- the catalogue's own value, so the canonical
 * spelling wins -- or undefined. `raw` is a link's string or a stored value.
 */
export function matchOption(options: readonly OneDValue[], raw: OneDValue): OneDValue | undefined {
  const text = String(raw)
  const number = typeof raw === 'number' ? raw : DECIMAL.test(raw) ? Number(raw) : Number.NaN
  return options.find((option) =>
    typeof option === 'string'
      ? option === text
      : Math.abs(option - number) <= LATTICE_TOLERANCE * Math.max(1, Math.abs(option)),
  )
}

/** Every parameter at its catalogue default. */
export function defaultValues(entry: OneDExperiment): Record<string, OneDValue> {
  return Object.fromEntries(entry.parameters.map((parameter) => [parameter.id, parameter.default]))
}

/** The static site's combinations for one experiment: the cartesian product, catalogue order (spec D12). */
export function staticCombinations(entry: OneDExperiment): Record<string, OneDValue>[] {
  return entry.parameters.reduce<Record<string, OneDValue>[]>(
    (combinations, parameter) =>
      combinations.flatMap((combination) =>
        parameter.static_values.map((value) => ({ ...combination, [parameter.id]: value })),
      ),
    [{}],
  )
}

/** Per parameter, the static value nearest the current one (the first of a tie). */
export function nearestStaticValues(entry: OneDExperiment, values: OneDValues): Record<string, OneDValue> {
  return Object.fromEntries(
    entry.parameters.map((parameter) => {
      const current = values[parameter.id] ?? parameter.default
      const statics = parameter.static_values
      const exact = matchOption(statics, current)
      if (exact !== undefined) return [parameter.id, exact]
      const target = typeof current === 'number' ? current : Number.NaN
      const numeric = statics.filter((value): value is number => typeof value === 'number')
      if (numeric.length === 0 || !Number.isFinite(target)) {
        return [parameter.id, matchOption(statics, parameter.default) ?? statics[0]]
      }
      const nearest = numeric.reduce((best, value) =>
        Math.abs(value - target) < Math.abs(best - target) ? value : best,
      )
      return [parameter.id, nearest]
    }),
  )
}

/**
 * The box length the resolution parameter divides, where the catalogue
 * exposes it as a parameter: `width` for the infinite well, and the half-width
 * `box` = X of a ±X box. Elsewhere N is not shown.
 */
const BOX_LENGTH: Readonly<Record<string, (values: OneDValues) => number>> = {
  'infinite-well': (values) => Number(values.width),
  'harmonic-oscillator': (values) => 2 * Number(values.box),
  'finite-well': (values) => 2 * Number(values.box),
}

/** 「label = value unit」, plus 「（N = …）」 for a grid spacing whose box is known. */
export function parameterValueText(
  entry: OneDExperiment,
  parameter: OneDParameter,
  value: OneDValue,
  values: OneDValues,
): string {
  const unit = displayUnit(parameter.unit ?? null)
  const base = `${parameter.label} = ${String(value)}${unit === null ? '' : ` ${unit}`}`
  const length = BOX_LENGTH[entry.id]?.(values)
  if (parameter.id !== 'dx' || length === undefined || typeof value !== 'number' || !Number.isFinite(length)) {
    return base
  }
  return `${base}（N = ${Math.round(length / value) - 1}）`
}

/** What the 参数 group draws for each parameter (Part C's `ParameterControl`). */
export function parameterControls(
  entry: OneDExperiment,
  values: OneDValues,
  staticMode: boolean,
): ParameterControl[] {
  return entry.parameters.map((parameter) => {
    const options = controlOptions(parameter, staticMode)
    const current = matchOption(options, values[parameter.id] ?? parameter.default)
    return {
      id: parameter.id,
      label: parameter.label,
      unit: displayUnit(parameter.unit ?? null),
      presentation: options.length <= CHIP_LIMIT ? 'chips' : 'slider',
      options,
      optionTexts: options.map((option) => parameterValueText(entry, parameter, option, values)),
      // -1: the current value is not one of these stops (a live-only value on the static site).
      index: current === undefined ? -1 : options.indexOf(current),
    }
  })
}

/** The 实验 group's rows, in catalogue order. */
export function experimentOptions(catalog: readonly OneDExperiment[]): ExperimentOption[] {
  return catalog.map((entry) => ({ id: entry.id, title: entry.title, chapter: entry.chapter, kind: entry.kind }))
}

export type Lab1dAvailability =
  | { status: 'available' }
  | { status: 'not_precomputed'; reason: string }

/**
 * Whether this combination can be shown. Live: always (the server judges).
 * Static: only if the manifest holds its exact key; otherwise the contract
 * sentence verbatim, then the nearest exported combination (contracts "D
 * produces": 「最近的预计算组合：…」).
 */
export function lab1dAvailability(entry: OneDExperiment, values: OneDValues): Lab1dAvailability {
  const spec = staticCatalogSpec()
  if (spec === null) return { status: 'available' }
  const request = oneDRequest(entry, values)
  if (hasStaticEntry(requestKey(request.route, request.query))) return { status: 'available' }
  if (!spec.one_d.experiments.includes(entry.id)) {
    return { status: 'not_precomputed', reason: `${NOT_PRECOMPUTED_DETAIL}目录没有收录这个一维实验。` }
  }
  const nearest = nearestStaticValues(entry, values)
  const described = entry.parameters
    .map((parameter) => {
      const unit = displayUnit(parameter.unit ?? null)
      return `${parameter.label} = ${String(nearest[parameter.id])}${unit === null ? '' : ` ${unit}`}`
    })
    .join('，')
  return { status: 'not_precomputed', reason: `${NOT_PRECOMPUTED_DETAIL}最近的预计算组合：${described}。` }
}
```

- [ ] **Step 5: Run the test.**

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm exec --no -- vitest run src/api/lab1dCapability.test.ts`
Expected: PASS — `Tests  25 passed (25)`. A failure in `holds every static value on the live lattice…` or in the counts means Part B's catalogue breaks spec §6: stop and report.

- [ ] **Step 6: Register the module.** In `web/coverage-scope.json`, insert `"src/api/lab1dCapability.ts",` into both lists between `"src/api/lab1dAdapter.ts",` and `"src/api/lab1dContract.ts",`. Run the sort check from D2 Step 7.

- [ ] **Step 7: Full web gates, then commit.**

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm run test && npm run typecheck`
Expected: both exit 0 (the prototype measured 100/92.5/100/100 for `lab1dCapability.ts`; `capability.ts` keeps its floor — `hasStaticEntry` is exercised by the availability tests).

```bash
cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d && git add web/src/api/lab1dCapability.ts web/src/api/lab1dCapability.test.ts web/src/api/capability.ts web/coverage-scope.json && git commit -m "feat(web): 1D live lattice, static stops and the not-precomputed reason" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

### Task D5: The static enumerator reads `catalog-one-d.json` (1292 keys)

Complexity: integration

**Files:**
- Modify: `web/src/api/staticEnumeration.ts` (imports; a third parameter; the 1D loop; a fourth file)
- Modify: `web/tools/static-requests.ts` (doc comment; read `catalog-one-d.json`)
- Modify: `web/src/api/staticCatalog.ts` (export `REQUEST_KEY`)
- Test: `web/src/api/staticEnumeration.test.ts`

**Interfaces:**
- Consumes: D1 `ONE_D_CATALOG_REQUEST`, `oneDRequest`; D2 `parseOneDCatalog`; D4 `staticCombinations`, `lab1dAvailability`; Part B's `StaticSpec.one_d.experiments` and `web/tools/fixtures/spec.json`.
- Produces (contracts "Static export, fixtures, BD-1": "D implements this"):
  - `enumerateStaticRequests(spec, superpositionCatalog, oneDCatalog: readonly OneDExperiment[]): string[]` — adds `/api/one-d/catalog` and every static combination of every `spec.one_d.experiments` entry; throws `静态目录规格引用了服务端目录中不存在的一维实验 {id}。` for an id the catalogue lacks.
  - `buildStaticRequestsFile(rawSpec, rawOrbitalCatalog, rawSuperpositionCatalog, rawOneDCatalog)`.
  - `web/tools/static-requests.ts` reads `<data>/catalog-one-d.json` (written by Part B's `plan`).
  - `staticCatalog.ts`: `export const REQUEST_KEY` (the SPA manifest-key pattern, now testable from outside).

- [ ] **Step 1: Write the failing tests.** In `web/src/api/staticEnumeration.test.ts`, replace

```ts
import { parseStaticSpec, type StaticManifest } from './staticCatalog'
```

with

```ts
import { lab1dAvailability, staticCombinations } from './lab1dCapability'
import { parseOneDCatalog } from './lab1dContract'
import { parseStaticManifest, parseStaticSpec, REQUEST_KEY, type StaticManifest } from './staticCatalog'
```

replace

```ts
const SPEC = parseStaticSpec(RAW_SPEC)
const SUPERPOSITIONS = parseSuperpositionCatalog(RAW_SUPERPOSITIONS)
```

with

```ts
const RAW_ONE_D = readJson('../../../tests/fixtures/visual/catalog-one-d.json')
const SPEC = parseStaticSpec(RAW_SPEC)
const SUPERPOSITIONS = parseSuperpositionCatalog(RAW_SUPERPOSITIONS)
const ONE_D = parseOneDCatalog(RAW_ONE_D)
```

replace

```ts
const REQUESTS = enumerateStaticRequests(SPEC, SUPERPOSITIONS)
```

with

```ts
const REQUESTS = enumerateStaticRequests(SPEC, SUPERPOSITIONS, ONE_D)
```

replace

```ts
    // + 324 superposition requests ((28 + 1 + 24 + 1) frames x (1 isosurface + 4 xz slices + 1 streamline set)).
    expect(REQUESTS).toHaveLength(1242)
```

with

```ts
    // + 324 superposition requests ((28 + 1 + 24 + 1) frames x (1 isosurface + 4 xz slices + 1 streamline set))
    // + the 1D catalogue + 49 static 1D combinations (22 stationary + 27 evolution, spec §6).
    expect(REQUESTS).toHaveLength(1292)
```

replace

```ts
    expect(() => enumerateStaticRequests(SPEC, SUPERPOSITIONS.slice(1))).toThrow(
```

with

```ts
    expect(() => enumerateStaticRequests(SPEC, SUPERPOSITIONS.slice(1), ONE_D)).toThrow(
```

replace

```ts
    const file = buildStaticRequestsFile(RAW_SPEC, RAW_ORBITALS, RAW_SUPERPOSITIONS)
```

with

```ts
    const file = buildStaticRequestsFile(RAW_SPEC, RAW_ORBITALS, RAW_SUPERPOSITIONS, RAW_ONE_D)
```

replace the whole test `it('fails on a malformed spec or catalogue before enumerating anything', () => { … })` with

```ts
  it('fails on a malformed spec or catalogue before enumerating anything', () => {
    expect(() => buildStaticRequestsFile({ format: 'x' }, RAW_ORBITALS, RAW_SUPERPOSITIONS, RAW_ONE_D)).toThrow(
      'spec.json.format',
    )
    expect(() => buildStaticRequestsFile(RAW_SPEC, { presets: [] }, RAW_SUPERPOSITIONS, RAW_ONE_D)).toThrow(
      'orbital catalog must be an array',
    )
    expect(() => buildStaticRequestsFile(RAW_SPEC, RAW_ORBITALS, null, RAW_ONE_D)).toThrow(
      'superposition catalog must be an array',
    )
    expect(() => buildStaticRequestsFile(RAW_SPEC, RAW_ORBITALS, RAW_SUPERPOSITIONS, { experiments: [] })).toThrow(
      '一维载荷 catalog 必须是数组。',
    )
  })
```

and insert, right before the line `describe('buildStaticRequestsFile', () => {`:

```ts
describe('the one-dimensional lab in the static catalogue', () => {
  const ONE_D_KEYS = REQUESTS.filter((key) => key.startsWith('/api/one-d/'))

  it('lists the 1D catalogue and every static combination: 50 keys', () => {
    expect(ONE_D_KEYS).toHaveLength(50)
    expect(ONE_D_KEYS.filter((key) => key.startsWith('/api/one-d/stationary?'))).toHaveLength(22)
    expect(ONE_D_KEYS.filter((key) => key.startsWith('/api/one-d/evolution?'))).toHaveLength(27)
    for (const key of [
      '/api/one-d/catalog',
      '/api/one-d/stationary?exp=infinite-well&width=2&dx=0.015625',
      '/api/one-d/stationary?exp=harmonic-oscillator&omega=1&box=3&dx=0.4',
      '/api/one-d/stationary?exp=finite-well&depth=20&halfwidth=1&box=8&dx=0.005',
      '/api/one-d/stationary?exp=double-well&depth=10&sep=1.5',
      '/api/one-d/stationary?exp=ring&basis=real',
      '/api/one-d/evolution?exp=well-superposition&states=1-3',
      '/api/one-d/evolution?exp=free-packet&k=4&dx=0.05',
      '/api/one-d/evolution?exp=ring-packet&k=4',
      '/api/one-d/evolution?exp=coherent-state&x0=3&scheme=split-operator&substeps=1',
      '/api/one-d/evolution?exp=barrier&height=1&energy=0.5&width=2',
      '/api/one-d/evolution?exp=double-well-tunnelling&sep=0.5',
    ]) {
      expect(REQUESTS, key).toContain(key)
    }
  })

  it('spells every 1D key so that the SPA manifest parser accepts it (spec D2)', () => {
    for (const key of ONE_D_KEYS) expect(key, key).toMatch(REQUEST_KEY)
    const entry = { file: 'files/000000000000000000000000.json', status: 200, content_type: 'application/json', headers: {} }
    expect(() =>
      parseStaticManifest({
        format: 'quviz-static/1',
        version: '0000000000000000',
        spec: RAW_SPEC,
        entries: Object.fromEntries(ONE_D_KEYS.map((key) => [key, entry])),
      }),
    ).not.toThrow()
  })

  it('finds every static combination precomputed when the running lab asks', () => {
    setStaticCatalog(manifestFor(REQUESTS))
    for (const entry of ONE_D) {
      for (const values of staticCombinations(entry)) {
        expect(lab1dAvailability(entry, values), `${entry.id} ${JSON.stringify(values)}`).toEqual({ status: 'available' })
      }
    }
  })

  it('refuses a spec experiment the server catalogue does not list', () => {
    expect(() => enumerateStaticRequests(SPEC, SUPERPOSITIONS, ONE_D.slice(1))).toThrow(
      '静态目录规格引用了服务端目录中不存在的一维实验 infinite-well。',
    )
  })
})
```

- [ ] **Step 2: Run it and watch it fail.**

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm exec --no -- vitest run src/api/staticEnumeration.test.ts`
Expected: FAIL — the count is 1242, not 1292; the 1D keys are missing; `REQUEST_KEY` is undefined.

- [ ] **Step 3: Export the manifest-key pattern.** In `web/src/api/staticCatalog.ts`, replace

```ts
const REQUEST_KEY = /^\/api\/[a-z-]+\/[a-z-]+(?:\?\S*)?$/
```

with

```ts
/** Every manifest key: two lower-case, digit-free path segments under /api (spec D2). */
export const REQUEST_KEY = /^\/api\/[a-z-]+\/[a-z-]+(?:\?\S*)?$/
```

- [ ] **Step 4: Enumerate the 1D keys.** In `web/src/api/staticEnumeration.ts`, replace

```ts
import { parseOrbitalCatalog, parseSuperpositionCatalog } from './client'
import {
  metadataRequest,
  ORBITAL_CATALOG_REQUEST,
```

with

```ts
import { parseOrbitalCatalog, parseSuperpositionCatalog } from './client'
import { staticCombinations } from './lab1dCapability'
import { parseOneDCatalog } from './lab1dContract'
import {
  metadataRequest,
  ONE_D_CATALOG_REQUEST,
  oneDRequest,
  ORBITAL_CATALOG_REQUEST,
```

replace

```ts
import type { BasisKind, OrbitalParameters, SuperpositionPreset } from './types'
```

with

```ts
import type { BasisKind, OneDExperiment, OrbitalParameters, SuperpositionPreset } from './types'
```

replace

```ts
export function enumerateStaticRequests(
  spec: StaticSpec,
  superpositionCatalog: readonly SuperpositionPreset[],
): string[] {
  const keys = new Set<string>([keyOf(ORBITAL_CATALOG_REQUEST), keyOf(SUPERPOSITION_CATALOG_REQUEST)])
```

with

```ts
export function enumerateStaticRequests(
  spec: StaticSpec,
  superpositionCatalog: readonly SuperpositionPreset[],
  oneDCatalog: readonly OneDExperiment[],
): string[] {
  const keys = new Set<string>([
    keyOf(ORBITAL_CATALOG_REQUEST),
    keyOf(SUPERPOSITION_CATALOG_REQUEST),
    // The 1D workbench asks for its catalogue on first use, on any page.
    keyOf(ONE_D_CATALOG_REQUEST),
  ])
```

replace (the end of `enumerateStaticRequests`)

```ts
        })
      }
    }
  }
  return [...keys].sort()
}
```

with

```ts
        })
      }
    }
  }

  // Every static combination of every exported 1D experiment (spec D12), through
  // the same request builder the lab fetches with.
  for (const id of spec.one_d.experiments) {
    const entry = oneDCatalog.find((experiment) => experiment.id === id)
    if (entry === undefined) {
      throw new Error(`静态目录规格引用了服务端目录中不存在的一维实验 ${id}。`)
    }
    for (const values of staticCombinations(entry)) keys.add(keyOf(oneDRequest(entry, values)))
  }
  return [...keys].sort()
}
```

and replace

```ts
/** Parse the three exporter files and enumerate; the tool writes the result as requests.json. */
export function buildStaticRequestsFile(
  rawSpec: unknown,
  rawOrbitalCatalog: unknown,
  rawSuperpositionCatalog: unknown,
): StaticRequestsFile {
```

with

```ts
/** Parse the four exporter files and enumerate; the tool writes the result as requests.json. */
export function buildStaticRequestsFile(
  rawSpec: unknown,
  rawOrbitalCatalog: unknown,
  rawSuperpositionCatalog: unknown,
  rawOneDCatalog: unknown,
): StaticRequestsFile {
```

and

```ts
    requests: enumerateStaticRequests(spec, parseSuperpositionCatalog(rawSuperpositionCatalog)),
```

with

```ts
    requests: enumerateStaticRequests(
      spec,
      parseSuperpositionCatalog(rawSuperpositionCatalog),
      parseOneDCatalog(rawOneDCatalog),
    ),
```

- [ ] **Step 5: Read the fourth file in the tool.** In `web/tools/static-requests.ts`, replace

```ts
 * Reads <data>/spec.json, <data>/catalog-orbitals.json and
 * <data>/catalog-superpositions.json (written by `quviz export-static plan`)
 * and writes <data>/requests.json. All logic lives in
```

with

```ts
 * Reads <data>/spec.json, <data>/catalog-orbitals.json,
 * <data>/catalog-superpositions.json and <data>/catalog-one-d.json (written by
 * `quviz export-static plan`) and writes <data>/requests.json. All logic lives in
```

and

```ts
  readJson('catalog-superpositions.json'),
)
```

with

```ts
  readJson('catalog-superpositions.json'),
  readJson('catalog-one-d.json'),
)
```

- [ ] **Step 6: Run the spec.**

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm exec --no -- vitest run src/api/staticEnumeration.test.ts`
Expected: PASS — `Tests  14 passed (14)`.

- [ ] **Step 7: Run the real tool end to end on the committed fixtures.**

```bash
cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d && rm -rf build/d5-enumerate && mkdir -p build/d5-enumerate && cp web/tools/fixtures/spec.json tests/fixtures/visual/catalog-orbitals.json tests/fixtures/visual/catalog-one-d.json build/d5-enumerate/ && cp tests/fixtures/visual/catalog-superposition.json build/d5-enumerate/catalog-superpositions.json && cd web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm exec --no -- vite-node tools/static-requests.ts -- "$(cd ../build/d5-enumerate && pwd -W)" && grep -c '"/api/one-d/' ../build/d5-enumerate/requests.json
```

Expected: `static-requests: 写出 1292 个请求 -> …\build\d5-enumerate\requests.json`, then `50`. (`build/` is gitignored; delete `build/d5-enumerate` afterwards.)

- [ ] **Step 8: Full web gates, then commit.**

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm run test && npm run typecheck`
Expected: both exit 0 (`typecheck` also compiles `tools/static-requests.ts` through `tsconfig.tools.json`).

```bash
cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d && rm -rf build/d5-enumerate && git add web/src/api/staticEnumeration.ts web/src/api/staticEnumeration.test.ts web/src/api/staticCatalog.ts web/tools/static-requests.ts && git commit -m "feat(web): enumerate the 1D catalogue and its 49 static combinations (1292 keys)" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

### Task D6: The workbench store, the 1D selection store and the 1D catalogue loader

Complexity: mechanical

**Files:**
- Create: `web/src/state/workbench.ts`, `web/src/state/useLab1dStore.ts`, `web/src/state/lab1dCatalog.ts`
- Create (tests): `web/src/state/workbench.test.ts`, `web/src/state/useLab1dStore.test.ts`, `web/src/state/lab1dCatalog.test.ts`
- Modify: `web/coverage-scope.json` (three entries in both lists)

**Interfaces:**
- Consumes: D2 `fetchOneDCatalog`, `parseOneDCatalog` (tests); D4 `defaultValues`; D1 `OneDValue`, `OneDExperiment`.
- Produces:
  - `workbench.ts`: `type Workbench = 'hydrogen' | 'lab1d'`, `WORKBENCHES`, `useWorkbenchStore` (`{ workbench, setWorkbench(next) }`, default `'hydrogen'`, no notification when unchanged). The single discriminator (contracts "D produces").
  - `useLab1dStore.ts`: `type Lab1dSpeed = 0.5 | 1 | 2`, `LAB1D_SPEEDS`, `LAB1D_LAST_FRAME = 120`, `interface Lab1dSelection { experimentId: string | null; values; level; frame; view; overlays; playing; speed }` (exactly the contract's fields), `LAB1D_INITIAL_SELECTION`, `selectionFor(entry)`, `orderedOverlays(entry, overlays)`, `toggledOverlays(entry, current, id, on)`, `useLab1dStore` with `selectExperiment(entry)`, `setValue(id, value)`, `setLevel(level)` (whole, ≥ 0), `setFrame(frame)` (whole, 0…120), `setView`, `setOverlays`, `setPlaying`, `setSpeed`, `applySelection(selection)`.
  - `lab1dCatalog.ts`: `type Lab1dCatalogStatus`, `interface Lab1dCatalogState { experiments: readonly OneDExperiment[] | null; status; error }`, `useLab1dCatalogStore`, `ensureLab1dCatalog(): Promise<readonly OneDExperiment[] | null>` (one request per page, idempotent), `lab1dCatalogNow()`, `resetLab1dCatalog()`, `useLab1dCatalog()` (starts the load on first use).

- [ ] **Step 1: Write the three failing tests.**

`web/src/state/workbench.test.ts`:

```ts
import { afterEach, describe, expect, it, vi } from 'vitest'

import { useWorkbenchStore, WORKBENCHES } from './workbench'

afterEach(() => {
  useWorkbenchStore.setState({ workbench: 'hydrogen' })
})

describe('useWorkbenchStore', () => {
  it('opens on the hydrogen workbench and names exactly two', () => {
    expect(useWorkbenchStore.getState().workbench).toBe('hydrogen')
    expect(WORKBENCHES).toEqual(['hydrogen', 'lab1d'])
  })

  it('switches, and notifies nobody when asked for the workbench it already shows', () => {
    const listener = vi.fn()
    const unsubscribe = useWorkbenchStore.subscribe(listener)
    useWorkbenchStore.getState().setWorkbench('lab1d')
    expect(useWorkbenchStore.getState().workbench).toBe('lab1d')
    useWorkbenchStore.getState().setWorkbench('lab1d')
    expect(listener).toHaveBeenCalledTimes(1)
    unsubscribe()
  })
})
```

`web/src/state/useLab1dStore.test.ts`:

```ts
import { readFileSync } from 'node:fs'
import { beforeEach, describe, expect, it } from 'vitest'

import { parseOneDCatalog } from '../api/lab1dContract'
import type { OneDExperiment } from '../api/types'
import {
  LAB1D_INITIAL_SELECTION,
  LAB1D_LAST_FRAME,
  LAB1D_SPEEDS,
  orderedOverlays,
  selectionFor,
  toggledOverlays,
  useLab1dStore,
} from './useLab1dStore'

const CATALOG = parseOneDCatalog(
  JSON.parse(readFileSync(new URL('../../../tests/fixtures/visual/catalog-one-d.json', import.meta.url), 'utf-8')),
)
const experiment = (id: string): OneDExperiment => CATALOG.find((entry) => entry.id === id) as OneDExperiment
const read = () => useLab1dStore.getState()

beforeEach(() => {
  useLab1dStore.setState(LAB1D_INITIAL_SELECTION)
})

describe('useLab1dStore', () => {
  it('holds no experiment until one is chosen', () => {
    expect(read()).toMatchObject({ experimentId: null, values: {}, level: 0, frame: 0, view: '', overlays: [], playing: false, speed: 1 })
    expect(LAB1D_SPEEDS).toEqual([0.5, 1, 2])
  })

  it('opens an experiment on its defaults, default view, no overlays, paused at frame 0', () => {
    const barrier = experiment('barrier')
    read().setFrame(40)
    read().setPlaying(true)
    read().selectExperiment(barrier)
    expect(read()).toMatchObject({
      experimentId: 'barrier',
      values: Object.fromEntries(barrier.parameters.map((each) => [each.id, each.default])),
      level: 0,
      frame: 0,
      view: barrier.default_view,
      overlays: [],
      playing: false,
      speed: 1,
    })
    expect(selectionFor(barrier)).toEqual({
      experimentId: 'barrier',
      values: read().values,
      level: 0,
      frame: 0,
      view: barrier.default_view,
      overlays: [],
      playing: false,
      speed: 1,
    })
  })

  it('changes one parameter at a time and keeps the frame, so runs compare at the same instant', () => {
    read().selectExperiment(experiment('free-packet'))
    read().setFrame(60)
    const before = read().values
    read().setValue('dx', before.dx)
    expect(read().values).toBe(before)
    read().setValue('dx', 0.05)
    expect(read().values).toEqual({ ...before, dx: 0.05 })
    expect(read().frame).toBe(60)
  })

  it('keeps level and frame whole, the frame inside 0...120', () => {
    read().setLevel(2.6)
    expect(read().level).toBe(3)
    read().setLevel(-4)
    expect(read().level).toBe(0)
    read().setFrame(500)
    expect(read().frame).toBe(LAB1D_LAST_FRAME)
    read().setFrame(Number.NaN)
    expect(read().frame).toBe(0)
  })

  it('stores view, overlays, playback and speed as given, and applies a whole selection at once', () => {
    read().setView('diagnostics')
    read().setOverlays(['re', 'mean'])
    read().setPlaying(true)
    read().setSpeed(2)
    expect(read()).toMatchObject({ view: 'diagnostics', overlays: ['re', 'mean'], playing: true, speed: 2 })
    const link = { ...selectionFor(experiment('ring')), level: 4, view: 'state' }
    read().applySelection(link)
    expect(read()).toMatchObject(link)
  })
})

describe('overlay order', () => {
  it('keeps only the experiment’s overlays, in catalogue order, once each', () => {
    const packet = experiment('free-packet')
    expect(orderedOverlays(packet, ['mean', 'nope', 're', 're'])).toEqual(
      packet.overlays.filter((id) => id === 're' || id === 'mean'),
    )
    const on = toggledOverlays(packet, ['mean'], 're', true)
    expect(on).toEqual(packet.overlays.filter((id) => id === 're' || id === 'mean'))
    expect(toggledOverlays(packet, on, 'mean', false)).toEqual(['re'])
  })
})
```

`web/src/state/lab1dCatalog.test.ts`:

```ts
/** @vitest-environment jsdom */
import { createElement } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import type { OneDExperiment } from '../api/types'
import { mount } from '../test/mount'

const client = vi.hoisted(() => ({ catalog: vi.fn<(signal?: AbortSignal) => Promise<OneDExperiment[]>>() }))
vi.mock('../api/client', () => ({ fetchOneDCatalog: client.catalog }))

import { ensureLab1dCatalog, lab1dCatalogNow, resetLab1dCatalog, useLab1dCatalog, useLab1dCatalogStore } from './lab1dCatalog'

const ENTRY = { id: 'infinite-well' } as OneDExperiment
const flush = (): Promise<void> => new Promise((resolve) => setTimeout(resolve, 0))

beforeEach(() => {
  resetLab1dCatalog()
  client.catalog.mockReset()
})

describe('ensureLab1dCatalog', () => {
  it('asks once however many callers ask, and remembers the answer', async () => {
    client.catalog.mockResolvedValue([ENTRY])
    const first = ensureLab1dCatalog()
    expect(ensureLab1dCatalog()).toBe(first)
    expect(useLab1dCatalogStore.getState().status).toBe('loading')
    await expect(first).resolves.toEqual([ENTRY])
    expect(client.catalog).toHaveBeenCalledTimes(1)
    expect(useLab1dCatalogStore.getState()).toEqual({ experiments: [ENTRY], status: 'ready', error: null })
    expect(lab1dCatalogNow()).toEqual([ENTRY])
  })

  it('resolves null and records why when the catalogue cannot load', async () => {
    client.catalog.mockRejectedValue(new Error('offline'))
    await expect(ensureLab1dCatalog()).resolves.toBeNull()
    expect(useLab1dCatalogStore.getState()).toEqual({ experiments: null, status: 'error', error: 'offline' })
    resetLab1dCatalog()
    client.catalog.mockRejectedValue('plain')
    await ensureLab1dCatalog()
    expect(useLab1dCatalogStore.getState().error).toBe('plain')
  })

  it('lets a reset win over an answer still in flight', async () => {
    let settle: (value: OneDExperiment[]) => void = () => undefined
    client.catalog.mockReturnValue(new Promise((resolve) => (settle = resolve)))
    const late = ensureLab1dCatalog()
    resetLab1dCatalog()
    settle([ENTRY])
    await late
    expect(useLab1dCatalogStore.getState()).toEqual({ experiments: null, status: 'idle', error: null })
    client.catalog.mockRejectedValue(new Error('gone'))
    const failing = ensureLab1dCatalog()
    resetLab1dCatalog()
    await failing
    expect(useLab1dCatalogStore.getState().status).toBe('idle')
  })
})

describe('useLab1dCatalog', () => {
  it('starts the load when first used and re-renders with the answer', async () => {
    client.catalog.mockResolvedValue([ENTRY])
    let seen: string[] = []
    function Probe() {
      const state = useLab1dCatalog()
      seen = [...seen, state.status]
      return null
    }
    const tree = await mount(createElement(Probe))
    try {
      await flush()
      await tree.update(createElement(Probe))
      expect(client.catalog).toHaveBeenCalledTimes(1)
      expect(seen.at(-1)).toBe('ready')
    } finally {
      await tree.unmount()
    }
  })
})
```

- [ ] **Step 2: Run them and watch them fail.**

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm exec --no -- vitest run src/state/workbench.test.ts src/state/useLab1dStore.test.ts src/state/lab1dCatalog.test.ts`
Expected: FAIL — `Failed to resolve import` for each of the three modules.

- [ ] **Step 3: Write the three modules.**

`web/src/state/workbench.ts`:

```ts
import { create } from 'zustand'

/**
 * Which lab is on screen: the hydrogen (3D) workbench or the one-dimensional
 * one (spec D15). This store is the single discriminator; the URL only
 * serialises it (`mode=lab1d`), and the 3D `SceneMode` stays binary.
 */
export type Workbench = 'hydrogen' | 'lab1d'

export const WORKBENCHES: readonly Workbench[] = ['hydrogen', 'lab1d']

export interface WorkbenchState {
  workbench: Workbench
  setWorkbench(next: Workbench): void
}

export const useWorkbenchStore = create<WorkbenchState>()((set) => ({
  workbench: 'hydrogen',
  setWorkbench: (workbench) => set((state) => (state.workbench === workbench ? state : { workbench })),
}))
```

`web/src/state/useLab1dStore.ts`:

```ts
import { create } from 'zustand'

import { defaultValues } from '../api/lab1dCapability'
import type { OneDValue } from '../api/requests'
import type { OneDExperiment } from '../api/types'

/** Spec §4.4: 0.5x, 1x (12 frames per second) and 2x. */
export type Lab1dSpeed = 0.5 | 1 | 2
export const LAB1D_SPEEDS: readonly Lab1dSpeed[] = [0.5, 1, 2]
/** contracts "Shared conventions": frames 0...120. */
export const LAB1D_LAST_FRAME = 120

/** Everything the 1D lab's URL grammar and its controls read (contracts "D produces"). */
export interface Lab1dSelection {
  /** null until the catalogue (or a deep link) chose an experiment. */
  experimentId: string | null
  /** Every parameter of the experiment, by id. */
  values: Readonly<Record<string, OneDValue>>
  level: number
  frame: number
  view: string
  /** Overlay ids, always in catalogue order. */
  overlays: readonly string[]
  playing: boolean
  speed: Lab1dSpeed
}

export interface Lab1dStore extends Lab1dSelection {
  /** A new experiment: every parameter at its default, level 0, frame 0, default view, no overlays, paused. */
  selectExperiment(entry: OneDExperiment): void
  setValue(id: string, value: OneDValue): void
  setLevel(level: number): void
  setFrame(frame: number): void
  setView(view: string): void
  setOverlays(overlays: readonly string[]): void
  setPlaying(playing: boolean): void
  setSpeed(speed: Lab1dSpeed): void
  /** A deep link, applied as one update. */
  applySelection(selection: Lab1dSelection): void
}

export const LAB1D_INITIAL_SELECTION: Lab1dSelection = {
  experimentId: null,
  values: {},
  level: 0,
  frame: 0,
  view: '',
  overlays: [],
  playing: false,
  speed: 1,
}

/** The opening selection of an experiment. */
export function selectionFor(entry: OneDExperiment): Lab1dSelection {
  return {
    experimentId: entry.id,
    values: defaultValues(entry),
    level: 0,
    frame: 0,
    view: entry.default_view,
    overlays: [],
    playing: false,
    speed: 1,
  }
}

/** `overlays` restricted to the experiment's own and put in catalogue order, duplicates dropped. */
export function orderedOverlays(entry: OneDExperiment, overlays: readonly string[]): string[] {
  return entry.overlays.filter((id) => overlays.includes(id))
}

/** The overlay list after switching `id` on or off. */
export function toggledOverlays(
  entry: OneDExperiment,
  current: readonly string[],
  id: string,
  on: boolean,
): string[] {
  return orderedOverlays(entry, on ? [...current, id] : current.filter((each) => each !== id))
}

const wholeNonNegative = (value: number): number => (Number.isFinite(value) ? Math.max(0, Math.round(value)) : 0)

export const useLab1dStore = create<Lab1dStore>()((set) => ({
  ...LAB1D_INITIAL_SELECTION,
  selectExperiment: (entry) => set(selectionFor(entry)),
  setValue: (id, value) =>
    set((state) => (state.values[id] === value ? state : { values: { ...state.values, [id]: value } })),
  setLevel: (level) => set({ level: wholeNonNegative(level) }),
  setFrame: (frame) => set({ frame: Math.min(LAB1D_LAST_FRAME, wholeNonNegative(frame)) }),
  setView: (view) => set({ view }),
  setOverlays: (overlays) => set({ overlays: [...overlays] }),
  setPlaying: (playing) => set({ playing }),
  setSpeed: (speed) => set({ speed }),
  applySelection: (selection) => set({ ...selection }),
}))
```

`web/src/state/lab1dCatalog.ts`:

```ts
import { useEffect } from 'react'
import { create } from 'zustand'

import { fetchOneDCatalog } from '../api/client'
import type { OneDExperiment } from '../api/types'

export type Lab1dCatalogStatus = 'idle' | 'loading' | 'ready' | 'error'

export interface Lab1dCatalogState {
  experiments: readonly OneDExperiment[] | null
  status: Lab1dCatalogStatus
  error: string | null
}

const INITIAL: Lab1dCatalogState = { experiments: null, status: 'idle', error: null }

/** The 1D experiment catalogue: loaded once per page, and only when the 1D workbench (or a 1D link) needs it. */
export const useLab1dCatalogStore = create<Lab1dCatalogState>()(() => INITIAL)

let inFlight: Promise<readonly OneDExperiment[] | null> | null = null
let generation = 0

/**
 * Start the catalogue load unless it has started. Idempotent: the Pages
 * suite asserts one `/api/one-d/catalog` request per page (spec §7). Resolves
 * to the catalogue, or null when it could not be loaded.
 */
export function ensureLab1dCatalog(): Promise<readonly OneDExperiment[] | null> {
  if (inFlight !== null) return inFlight
  const current = (generation += 1)
  useLab1dCatalogStore.setState({ status: 'loading', error: null })
  inFlight = fetchOneDCatalog().then(
    (experiments) => {
      if (current === generation) useLab1dCatalogStore.setState({ experiments, status: 'ready', error: null })
      return experiments
    },
    (error: unknown) => {
      if (current === generation) {
        useLab1dCatalogStore.setState({
          experiments: null,
          status: 'error',
          error: error instanceof Error ? error.message : String(error),
        })
      }
      return null
    },
  )
  return inFlight
}

/** The catalogue already on hand, without a request. */
export function lab1dCatalogNow(): readonly OneDExperiment[] | null {
  return useLab1dCatalogStore.getState().experiments
}

/** Forget the catalogue (a test, or a fresh page). A load still in flight can no longer write. */
export function resetLab1dCatalog(): void {
  generation += 1
  inFlight = null
  useLab1dCatalogStore.setState(INITIAL, true)
}

/** The catalogue, with the load started on first use. */
export function useLab1dCatalog(): Lab1dCatalogState {
  useEffect(() => {
    void ensureLab1dCatalog()
  }, [])
  return useLab1dCatalogStore()
}
```

- [ ] **Step 4: Run the specs.**

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm exec --no -- vitest run src/state/workbench.test.ts src/state/useLab1dStore.test.ts src/state/lab1dCatalog.test.ts`
Expected: PASS — `Tests  12 passed (12)`.

- [ ] **Step 5: Register the modules.** In `web/coverage-scope.json`, in both lists: insert `"src/state/lab1dCatalog.ts",` right after `"src/state/catalogs.ts",`; `"src/state/useLab1dStore.ts",` right after `"src/state/urlState.ts",` (before `useSceneStore.ts`); `"src/state/workbench.ts",` right after `"src/state/useSceneStore.ts",` (before `"src/test/mount.tsx"`). Run the sort check from D2 Step 7.

- [ ] **Step 6: Full web gates, then commit.**

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm run test && npm run typecheck`
Expected: both exit 0 (all three modules measured 100% on the prototype).

```bash
cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d && git add web/src/state/workbench.ts web/src/state/workbench.test.ts web/src/state/useLab1dStore.ts web/src/state/useLab1dStore.test.ts web/src/state/lab1dCatalog.ts web/src/state/lab1dCatalog.test.ts web/coverage-scope.json && git commit -m "feat(web): workbench discriminator, 1D selection store and one-per-page 1D catalogue" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

### Task D7: The 1D deep-link grammar and the writer dispatched by workbench

Complexity: judgment

**Files:**
- Modify: `web/src/state/urlState.ts` (imports; a 1D block before `isEmbedMode`; `bindUrlState`)
- Test: `web/src/state/urlState.test.ts` (imports; `beforeEach`; new `describe`s appended)
- Modify: `web/src/components/EmbedBar.tsx` (`embedLabHref` dispatch)
- Test: `web/src/components/EmbedBar.test.tsx`

**Interfaces:**
- Consumes: D4 `liveOptions`, `matchOption`; D6 `useWorkbenchStore`/`Workbench`, `useLab1dStore`/`Lab1dSelection`/`LAB1D_LAST_FRAME`/`orderedOverlays`, `ensureLab1dCatalog`, `lab1dCatalogNow`; D2 `parseOneDCatalog` (tests).
- Produces (E's textbook validator mirrors the grammar; F relies on the hash):
  - `export const LAB1D_FIXED_KEYS = ['embed', 'mode', 'exp', 'level', 'frame', 'view', 'ov'] as const` — one line, single-quoted, exactly this literal (tests/test_textbook.py reads it).
  - `LAB1D_MODE = 'lab1d'`; `isLab1dLink(hash): boolean`; `parseLab1dLink(hash, catalog): Lab1dSelection` (tolerant, never throws: unknown key dropped, invalid value → default, missing parameter → catalogue default, unknown `exp` → first experiment; values must lie on the live lattice; `level` only for stationary and `< level_count` when that is not null; `frame` 0…120 only for evolution; `view` ∈ views; `ov` filtered and put in catalogue order; `playing: false, speed: 1`); `serializeLab1dLink(selection, entry, embed): string` (the canonical link, no `#`); `isLab1dLinkPending(): boolean`.
  - `bindUrlState()`: a `mode=lab1d` hash switches the workbench to `'lab1d'` at once, waits for the 1D catalogue (one request, shared with the workbench) without writing, then applies the link and writes the canonical hash; a failed catalogue leaves the hash as it is; a newer hash wins over a stale answer. Writing serialises only the active workbench's store (a 3D store change never rewrites a 1D hash; the lab1d store never rewrites a 3D hash); a bare 1D workbench writes `#mode=lab1d` (with `embed=1&` first in an embed).
  - `embedLabHref(hash)`: a 1D link keeps every key in order minus `embed`; a 3D link is unchanged.

- [ ] **Step 1: Write the failing tests.** In `web/src/state/urlState.test.ts`, replace

```ts
import { setStaticCatalog } from '../api/capability'
import { rememberSuperpositionCatalog } from '../api/client'
import { parseStaticSpec } from '../api/staticCatalog'
import type { SuperpositionPreset } from '../api/types'
import {
  applyDeepLink,
  bindUrlState,
  deepLinkFromStore,
  isEmbedMode,
  parseDeepLink,
  serializeDeepLink,
  type DeepLinkState,
} from './urlState'
import { useSceneStore } from './useSceneStore'
```

with

```ts
import { setStaticCatalog } from '../api/capability'
import { rememberSuperpositionCatalog } from '../api/client'
import { parseOneDCatalog } from '../api/lab1dContract'
import { parseStaticSpec } from '../api/staticCatalog'
import type { OneDExperiment, SuperpositionPreset } from '../api/types'
import { resetLab1dCatalog, useLab1dCatalogStore } from './lab1dCatalog'
import {
  applyDeepLink,
  bindUrlState,
  deepLinkFromStore,
  isEmbedMode,
  isLab1dLink,
  isLab1dLinkPending,
  LAB1D_FIXED_KEYS,
  parseDeepLink,
  parseLab1dLink,
  serializeDeepLink,
  serializeLab1dLink,
  type DeepLinkState,
} from './urlState'
import { LAB1D_INITIAL_SELECTION, selectionFor, useLab1dStore, type Lab1dSelection } from './useLab1dStore'
import { useSceneStore } from './useSceneStore'
import { useWorkbenchStore } from './workbench'
```

replace

```ts
beforeEach(() => {
  useSceneStore.setState(INITIAL, true)
  rememberSuperpositionCatalog(null)
  setHash('')
})
```

with

```ts
beforeEach(() => {
  useSceneStore.setState(INITIAL, true)
  rememberSuperpositionCatalog(null)
  useWorkbenchStore.setState({ workbench: 'hydrogen' })
  useLab1dStore.setState(LAB1D_INITIAL_SELECTION)
  resetLab1dCatalog()
  setHash('')
})
```

and append at the end of the file:

```ts
/* ------------------------------------------------------------ one-dimensional lab */

const ONE_D_RAW: unknown = JSON.parse(
  readFileSync(resolve(process.cwd(), '..', 'tests', 'fixtures', 'visual', 'catalog-one-d.json'), 'utf-8'),
)
const ONE_D = parseOneDCatalog(ONE_D_RAW)
const oneD = (id: string): OneDExperiment => {
  const found = ONE_D.find((entry) => entry.id === id)
  if (found === undefined) throw new Error(`no 1D experiment ${id}`)
  return found
}
const oneDCatalogResponse = () => ({ ok: true, status: 200, json: async () => ONE_D_RAW })
const knowOneDCatalog = (): void => {
  useLab1dCatalogStore.setState({ experiments: ONE_D, status: 'ready', error: null })
}
const barrierSelection = (patch: Partial<Lab1dSelection> = {}): Lab1dSelection => ({
  ...selectionFor(oneD('barrier')),
  values: { height: 1, energy: 0.5, width: 2 },
  ...patch,
})

describe('the 1D grammar', () => {
  it('fixes the key order the textbook validator mirrors', () => {
    expect(LAB1D_FIXED_KEYS).toEqual(['embed', 'mode', 'exp', 'level', 'frame', 'view', 'ov'])
  })

  it('recognises a 1D link by its mode alone', () => {
    expect(isLab1dLink('#mode=lab1d')).toBe(true)
    expect(isLab1dLink('embed=1&mode=lab1d&exp=ring')).toBe(true)
    expect(isLab1dLink('#mode=eigenstate&n=2')).toBe(false)
    expect(isLab1dLink('#%E0%A4%A')).toBe(false)
  })

  it('writes embed, mode, exp, every parameter in catalogue order, then frame, view and ov', () => {
    expect(serializeLab1dLink(barrierSelection({ frame: 60, overlays: ['mean', 're'] }), oneD('barrier'), false)).toBe(
      'mode=lab1d&exp=barrier&height=1&energy=0.5&width=2&frame=60&view=density&ov=re%2Cmean',
    )
    expect(serializeLab1dLink(barrierSelection(), oneD('barrier'), true)).toBe(
      'embed=1&mode=lab1d&exp=barrier&height=1&energy=0.5&width=2&view=density',
    )
  })

  it('writes the frame only while paused and only when it is not 0', () => {
    const playing = barrierSelection({ frame: 60, playing: true })
    expect(serializeLab1dLink(playing, oneD('barrier'), false)).not.toContain('frame=')
    expect(serializeLab1dLink(barrierSelection({ frame: 0 }), oneD('barrier'), false)).not.toContain('frame=')
  })

  it('always writes the level of a stationary experiment, and never a frame', () => {
    const ring = { ...selectionFor(oneD('ring')), values: { basis: 'real' }, level: 0, frame: 30, view: 'state' }
    expect(serializeLab1dLink(ring, oneD('ring'), false)).toBe('mode=lab1d&exp=ring&basis=real&level=0&view=state')
  })

  it('reads a link back into the selection it was written from', () => {
    const selection = barrierSelection({ frame: 95, view: 'diagnostics', overlays: ['re', 'mean'] })
    const link = serializeLab1dLink(selection, oneD('barrier'), false)
    expect(parseLab1dLink(`#${link}`, ONE_D)).toEqual(selection)
    const decoded = 'mode=lab1d&exp=barrier&height=1&energy=0.5&width=2&frame=95&view=diagnostics&ov=re,mean'
    expect(parseLab1dLink(decoded, ONE_D)).toEqual(selection)
  })

  it.each<[string, Partial<Lab1dSelection>]>([
    ['exp=nope', { experimentId: 'infinite-well' }],
    ['exp=barrier&width=2.05', { values: { ...selectionFor(oneD('barrier')).values } }],
    ['exp=barrier&energy=1e0&height=abc', { values: { ...selectionFor(oneD('barrier')).values } }],
    ['exp=barrier&frame=121', { frame: 0 }],
    ['exp=barrier&frame=-1', { frame: 0 }],
    ['exp=barrier&frame=2.5', { frame: 0 }],
    ['exp=barrier&view=levels', { view: oneD('barrier').default_view }],
    ['exp=barrier&ov=zzz,,mean,re,re', { overlays: ['re', 'mean'] }],
    ['exp=barrier&level=3', { level: 0 }],
    ['exp=ring&frame=12&level=1.5', { frame: 0, level: 0 }],
    ['exp=ring&unknown=1&n=2', {}],
  ])('falls back on an invalid value, never throwing: %s', (query, expected) => {
    const selection = parseLab1dLink(`#mode=lab1d&${query}`, ONE_D)
    expect(selection).toMatchObject(expected)
    expect(Object.keys(selection.values)).toEqual(
      oneD(selection.experimentId as string).parameters.map((parameter) => parameter.id),
    )
  })

  it('keeps a live-lattice value the static site did not export, and a level inside level_count', () => {
    const well = parseLab1dLink('#mode=lab1d&exp=infinite-well&width=3.5&dx=0.0078125&level=2', ONE_D)
    expect(well).toMatchObject({ values: { width: 3.5, dx: 0.0078125 }, level: 2 })
    const bounded = ONE_D.map((entry) => (entry.id === 'ring' ? { ...entry, level_count: 3 } : entry))
    expect(parseLab1dLink('#mode=lab1d&exp=ring&level=2', bounded).level).toBe(2)
    expect(parseLab1dLink('#mode=lab1d&exp=ring&level=3', bounded).level).toBe(0)
    const unbounded = ONE_D.map((entry) => (entry.id === 'ring' ? { ...entry, level_count: null } : entry))
    expect(parseLab1dLink('#mode=lab1d&exp=ring&level=6', unbounded).level).toBe(6)
  })
})

describe('bindUrlState with the 1D workbench', () => {
  it('shows the 1D workbench at once, applies the link when the catalogue arrives, and writes nothing meanwhile', async () => {
    const fetchMock = deferFetches()
    const link = '#mode=lab1d&exp=free-packet&k=4&dx=0.2&frame=95&view=diagnostics'
    setHash(link)
    const replace = vi.spyOn(window.history, 'replaceState')

    unbind = bindUrlState()
    expect(useWorkbenchStore.getState().workbench).toBe('lab1d')
    expect(isLab1dLinkPending()).toBe(true)
    expect(replace).not.toHaveBeenCalled()
    expect(fetchMock.mock.calls.map((call) => String(call[0]))).toEqual(['/api/one-d/catalog'])

    pending[0].resolve(oneDCatalogResponse())
    await flush()

    expect(isLab1dLinkPending()).toBe(false)
    expect(useLab1dStore.getState()).toMatchObject({
      experimentId: 'free-packet',
      values: { k: 4, dx: 0.2 },
      frame: 95,
      view: 'diagnostics',
    })
    expect(window.location.hash).toBe(link)
    // Still exactly one request: the 3D catalogues are not asked for on a 1D page.
    expect(fetchMock).toHaveBeenCalledTimes(1)
  })

  it('applies at once, without a request, when the catalogue is already known', () => {
    knowOneDCatalog()
    const fetchMock = vi.fn()
    vi.stubGlobal('fetch', fetchMock)
    setHash('#embed=1&mode=lab1d&exp=ring&basis=real&level=2&view=state&extra=1')

    unbind = bindUrlState()

    expect(fetchMock).not.toHaveBeenCalled()
    expect(useLab1dStore.getState()).toMatchObject({ experimentId: 'ring', values: { basis: 'real' }, level: 2 })
    expect(window.location.hash).toBe('#embed=1&mode=lab1d&exp=ring&basis=real&level=2&view=state')
  })

  it('never lets a 3D store change rewrite a 1D hash, and writes every 1D change', () => {
    knowOneDCatalog()
    setHash('#mode=lab1d&exp=barrier&height=1&energy=0.5&width=2&view=density')
    unbind = bindUrlState()
    const before = window.location.hash

    useSceneStore.getState().setOrbital({ n: 3 })
    useSceneStore.setState({ superpositionTerms: '3,0,0,1' })
    expect(window.location.hash).toBe(before)

    useLab1dStore.getState().setValue('energy', 1)
    expect(hashOf().get('energy')).toBe('1')
    useLab1dStore.getState().setPlaying(true)
    const replace = vi.spyOn(window.history, 'replaceState')
    useLab1dStore.getState().setFrame(10)
    useLab1dStore.getState().setFrame(11)
    expect(replace).not.toHaveBeenCalled()
    useLab1dStore.getState().setPlaying(false)
    expect(hashOf().get('frame')).toBe('11')
  })

  it('follows the workbench switch both ways, each workbench writing its own link', () => {
    unbind = bindUrlState()
    useWorkbenchStore.getState().setWorkbench('lab1d')
    expect(window.location.hash).toBe('#mode=lab1d')

    knowOneDCatalog()
    useLab1dStore.getState().selectExperiment(oneD('ring'))
    expect(hashOf().get('exp')).toBe('ring')

    useWorkbenchStore.getState().setWorkbench('hydrogen')
    expect(window.location.hash).toBe('#mode=eigenstate&n=2&l=1&m=0&basis=real&rep=point_cloud')
    useLab1dStore.getState().setLevel(3)
    expect(window.location.hash).toBe('#mode=eigenstate&n=2&l=1&m=0&basis=real&rep=point_cloud')
  })

  it('keeps the embed flag on a bare 1D workbench', () => {
    setHash('#embed=1&n=2')
    unbind = bindUrlState()
    useWorkbenchStore.getState().setWorkbench('lab1d')
    expect(window.location.hash).toBe('#embed=1&mode=lab1d')
  })

  it('goes back to the hydrogen workbench on a 3D hashchange, and a newer hash beats a stale catalogue', async () => {
    deferFetches()
    setHash('#mode=lab1d&exp=ring&basis=real&level=1&view=levels')
    unbind = bindUrlState()
    setHash('#mode=eigenstate&n=3&l=0&m=0')
    hashChanged()
    expect(useWorkbenchStore.getState().workbench).toBe('hydrogen')
    expect(isLab1dLinkPending()).toBe(false)

    pending[0].resolve(oneDCatalogResponse())
    await flush()
    expect(useLab1dStore.getState().experimentId).toBeNull()
    expect(window.location.hash).toBe('#mode=eigenstate&n=3&l=0&m=0&basis=real&rep=point_cloud')
  })

  it('leaves the link in the address bar when the catalogue cannot load', async () => {
    deferFetches()
    const link = '#mode=lab1d&exp=ring&basis=real&level=1&view=levels'
    setHash(link)
    unbind = bindUrlState()
    pending[0].reject(new TypeError('offline'))
    await flush()
    expect(isLab1dLinkPending()).toBe(false)
    expect(useLab1dStore.getState().experimentId).toBeNull()
    expect(window.location.hash).toBe(link)
  })

  it('stops following 1D links after unbind', async () => {
    deferFetches()
    setHash('#mode=lab1d&exp=ring&basis=real&level=1&view=levels')
    const stop = bindUrlState()
    stop()
    expect(isLab1dLinkPending()).toBe(false)
    pending[0].resolve(oneDCatalogResponse())
    await flush()
    expect(useLab1dStore.getState().experimentId).toBeNull()
  })
})
```

The barrier overlays asserted (`re`, `mean`) and `ring`/`free-packet`/`infinite-well` values come from the contract's catalogue ("Views and overlays"; parameter table).

- [ ] **Step 2: Run it and watch it fail.**

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm exec --no -- vitest run src/state/urlState.test.ts`
Expected: FAIL — the 26 new tests fail (`LAB1D_FIXED_KEYS`, `parseLab1dLink`… are undefined; a 1D hash does not switch the workbench); the 55 existing tests pass.

- [ ] **Step 3: Implement the grammar.** In `web/src/state/urlState.ts`, replace the imports

```ts
import { CAPABILITY_ROUTE_CONSTRAINTS, Z_CONSTRAINT } from '../api/capability'
import { fetchSuperpositionCatalog, lastSuperpositionCatalog } from '../api/client'
import { PRINCIPAL_PLANES, SLICE_OBSERVABLES } from '../api/sliceContract'
import { BASES, MAX_N, PRESET_ID, REPRESENTATIONS } from '../api/staticCatalog'
import type {
  BasisKind,
  OrbitalParameters,
  PrincipalPlane,
  RepresentationKind,
  SliceObservable,
  SuperpositionPreset,
} from '../api/types'
import { useSceneStore, type SceneMode } from './useSceneStore'
```

with

```ts
import { CAPABILITY_ROUTE_CONSTRAINTS, Z_CONSTRAINT } from '../api/capability'
import { fetchSuperpositionCatalog, lastSuperpositionCatalog } from '../api/client'
import { liveOptions, matchOption } from '../api/lab1dCapability'
import { PRINCIPAL_PLANES, SLICE_OBSERVABLES } from '../api/sliceContract'
import { BASES, MAX_N, PRESET_ID, REPRESENTATIONS } from '../api/staticCatalog'
import type {
  BasisKind,
  OneDExperiment,
  OrbitalParameters,
  PrincipalPlane,
  RepresentationKind,
  SliceObservable,
  SuperpositionPreset,
} from '../api/types'
import { ensureLab1dCatalog, lab1dCatalogNow } from './lab1dCatalog'
import { LAB1D_LAST_FRAME, orderedOverlays, useLab1dStore, type Lab1dSelection } from './useLab1dStore'
import { useSceneStore, type SceneMode } from './useSceneStore'
import { useWorkbenchStore, type Workbench } from './workbench'
```

replace the line

```ts
/** True when this page is a textbook figure (`#embed=1`). Read at call time. */
```

with

```ts
/* ------------------------------------------------------------ one-dimensional lab */

/**
 * The 1D grammar (contracts "Deep-link grammar for 1D"): the keys in this
 * order, with every parameter of the experiment, in catalogue order, slotted
 * in after `exp`. tests/test_textbook.py reads this literal.
 */
export const LAB1D_FIXED_KEYS = ['embed', 'mode', 'exp', 'level', 'frame', 'view', 'ov'] as const

/** The `mode` value of a 1D link. The 3D `SceneMode` never takes it. */
export const LAB1D_MODE = 'lab1d'

const hashParams = (hash: string): URLSearchParams => new URLSearchParams(hash.replace(/^#/, ''))

/** True for a `mode=lab1d` link: it belongs to the 1D workbench, whatever else it says. */
export function isLab1dLink(hash: string): boolean {
  return hashParams(hash).get('mode') === LAB1D_MODE
}

/** A whole number in [0, max], or undefined. */
const wholeIn = (value: string | null, max: number): number | undefined => numberIn(value, /^\d+$/, 0, max)

/**
 * The selection a 1D link names, validated against the catalogue. Tolerant:
 * an unknown key is dropped, an invalid value takes its default, a missing
 * parameter its catalogue default, an unknown `exp` the first experiment.
 * Never throws. Values must lie on the live lattice (lab1dCapability.ts); a
 * live-only value survives on the static site, which then says "未预计算".
 */
export function parseLab1dLink(hash: string, catalog: readonly OneDExperiment[]): Lab1dSelection {
  const params = hashParams(hash)
  const entry = catalog.find((candidate) => candidate.id === params.get('exp')) ?? catalog[0]
  const values = Object.fromEntries(
    entry.parameters.map((parameter) => {
      const raw = params.get(parameter.id)
      const value = raw === null ? undefined : matchOption(liveOptions(parameter), raw)
      return [parameter.id, value ?? parameter.default]
    }),
  )
  const levelCount = entry.level_count ?? null
  const view = params.get('view')
  return {
    experimentId: entry.id,
    values,
    level:
      entry.kind === 'stationary'
        ? (wholeIn(params.get('level'), levelCount === null ? Number.MAX_SAFE_INTEGER : levelCount - 1) ?? 0)
        : 0,
    frame: entry.kind === 'evolution' ? (wholeIn(params.get('frame'), LAB1D_LAST_FRAME) ?? 0) : 0,
    view: view !== null && entry.views.includes(view) ? view : entry.default_view,
    overlays: orderedOverlays(entry, (params.get('ov') ?? '').split(',')),
    playing: false,
    speed: 1,
  }
}

/**
 * The canonical 1D link, no leading '#': `embed, mode, exp, <parameters>,
 * level, frame, view, ov`. `level` always for a stationary experiment; `frame`
 * only while paused and only when not 0; `view` always; `ov` only when not
 * empty, comma-joined in catalogue order (URLSearchParams writes `%2C`).
 */
export function serializeLab1dLink(selection: Lab1dSelection, entry: OneDExperiment, embed: boolean): string {
  const params = new URLSearchParams()
  if (embed) params.set('embed', '1')
  params.set('mode', LAB1D_MODE)
  params.set('exp', entry.id)
  for (const parameter of entry.parameters) {
    params.set(parameter.id, String(selection.values[parameter.id] ?? parameter.default))
  }
  if (entry.kind === 'stationary') params.set('level', String(selection.level))
  else if (!selection.playing && selection.frame !== 0) params.set('frame', String(selection.frame))
  params.set('view', selection.view)
  const overlays = orderedOverlays(entry, selection.overlays)
  if (overlays.length > 0) params.set('ov', overlays.join(','))
  return params.toString()
}

/** The 1D hash for the store as it is now, or the bare workbench while no experiment is chosen. */
function lab1dHash(embed: boolean): string {
  const state = useLab1dStore.getState()
  const entry = lab1dCatalogNow()?.find((candidate) => candidate.id === state.experimentId)
  if (entry === undefined) return `#${embed ? 'embed=1&' : ''}mode=${LAB1D_MODE}`
  return `#${serializeLab1dLink(state, entry, embed)}`
}

let lab1dLinkWaiting = false

/**
 * True while a 1D link waits for the catalogue. The 1D workbench must not
 * open its default experiment meanwhile: the link is about to choose one.
 */
export function isLab1dLinkPending(): boolean {
  return lab1dLinkWaiting
}

/** True when this page is a textbook figure (`#embed=1`). Read at call time. */
```

replace the head of `bindUrlState` up to (not including) `try {`

```ts
/**
 * Hash -> store at start and on every hashchange; store -> hash through
 * `history.replaceState`, which adds no history entry. Returns the unbinder.
 */
export function bindUrlState(): () => void {
  const controller = new AbortController()
  let applying = false
  let pendingPreset = false
  let generation = 0

  const write = (): void => {
    if (applying || pendingPreset) return
    const state = useSceneStore.getState()
    const presetId = lastSuperpositionCatalog()?.find(
      (entry) => entry.terms === state.superpositionTerms,
    )?.id
    const next = `#${serializeDeepLink(deepLinkFromStore(state, presetId, isEmbedMode()))}`
    if (next === window.location.hash) return
```

with

```ts
/**
 * Hash -> store at start and on every hashchange; store -> hash through
 * `history.replaceState`, which adds no history entry. Returns the unbinder.
 *
 * Writing is dispatched by the workbench (contracts "D produces"): only the
 * store of the workbench on screen is serialised, so a 3D store change can
 * never rewrite a 1D hash, and the reverse.
 */
export function bindUrlState(): () => void {
  const controller = new AbortController()
  let applying = false
  let pendingPreset = false
  let generation = 0
  const workbench = (): Workbench => useWorkbenchStore.getState().workbench

  const hydrogenHash = (): string => {
    const state = useSceneStore.getState()
    const presetId = lastSuperpositionCatalog()?.find(
      (entry) => entry.terms === state.superpositionTerms,
    )?.id
    return `#${serializeDeepLink(deepLinkFromStore(state, presetId, isEmbedMode()))}`
  }

  const write = (): void => {
    if (applying || pendingPreset || lab1dLinkWaiting) return
    const next = workbench() === 'lab1d' ? lab1dHash(isEmbedMode()) : hydrogenHash()
    if (next === window.location.hash) return
```

replace the head of `follow`

```ts
  const follow = (): void => {
    if (window.location.hash === '') return
    const link = parseDeepLink(window.location.hash)
    const current = (generation += 1)
```

with

```ts
  /** Switch workbench without writing the hash in between: the link decides what it says. */
  const showWorkbench = (next: Workbench): void => {
    applying = true
    try {
      useWorkbenchStore.getState().setWorkbench(next)
    } finally {
      applying = false
    }
  }

  const followLab1d = (hash: string, current: number): void => {
    pendingPreset = false
    showWorkbench('lab1d')
    const resume = (catalog: readonly OneDExperiment[] | null): void => {
      if (controller.signal.aborted || current !== generation) return
      lab1dLinkWaiting = false
      // No catalogue: leave the link in the address bar for a reload to retry.
      if (catalog === null) return
      applying = true
      try {
        useLab1dStore.getState().applySelection(parseLab1dLink(hash, catalog))
      } finally {
        applying = false
      }
      write()
    }
    const known = lab1dCatalogNow()
    if (known !== null) {
      resume(known)
      return
    }
    lab1dLinkWaiting = true
    void ensureLab1dCatalog().then(resume)
  }

  const follow = (): void => {
    if (window.location.hash === '') return
    const current = (generation += 1)
    if (isLab1dLink(window.location.hash)) {
      followLab1d(window.location.hash, current)
      return
    }
    lab1dLinkWaiting = false
    showWorkbench('hydrogen')
    const link = parseDeepLink(window.location.hash)
```

and replace the tail

```ts
  follow()
  const unsubscribe = useSceneStore.subscribe(write)
  window.addEventListener('hashchange', follow)
  return () => {
    controller.abort()
    unsubscribe()
    window.removeEventListener('hashchange', follow)
  }
}
```

with

```ts
  follow()
  const unsubscribers = [
    useSceneStore.subscribe(() => {
      if (workbench() === 'hydrogen') write()
    }),
    useLab1dStore.subscribe(() => {
      if (workbench() === 'lab1d') write()
    }),
    useWorkbenchStore.subscribe(write),
  ]
  window.addEventListener('hashchange', follow)
  return () => {
    controller.abort()
    lab1dLinkWaiting = false
    for (const unsubscribe of unsubscribers) unsubscribe()
    window.removeEventListener('hashchange', follow)
  }
}
```

(The 3D part of `follow` below `const link = parseDeepLink(window.location.hash)` is unchanged; it still defines `current` before use, now one line earlier.)

- [ ] **Step 4: Run the urlState spec.**

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm exec --no -- vitest run src/state/urlState.test.ts`
Expected: PASS — `Tests  81 passed (81)`.

- [ ] **Step 5: Dispatch the embed link.** In `web/src/components/EmbedBar.test.tsx`, replace

```ts
  it('opens the lab root when the embed carried nothing else', () => {
    expect(embedLabHref('#embed=1')).toBe('./')
    expect(embedLabHref('')).toBe('./')
  })
})
```

with

```ts
  it('opens the lab root when the embed carried nothing else', () => {
    expect(embedLabHref('#embed=1')).toBe('./')
    expect(embedLabHref('')).toBe('./')
  })

  it('keeps every key of a 1D link, in order, minus the embed flag', () => {
    expect(embedLabHref('#embed=1&mode=lab1d&exp=barrier&energy=0.5&width=1&frame=60&view=density')).toBe(
      './#mode=lab1d&exp=barrier&energy=0.5&width=1&frame=60&view=density',
    )
    expect(embedLabHref('#embed=1&mode=lab1d&exp=ring&basis=real&level=2&view=state&ov=ref,grid')).toBe(
      './#mode=lab1d&exp=ring&basis=real&level=2&view=state&ov=ref%2Cgrid',
    )
    expect(new URLSearchParams(embedLabHref('#embed=1&mode=lab1d&ov=ref%2Cgrid').slice(3)).get('ov')).toBe('ref,grid')
  })
})
```

Run `npm exec --no -- vitest run src/components/EmbedBar.test.tsx` (same prefix as above): FAIL — the 3D parser drops every 1D key. Then in `web/src/components/EmbedBar.tsx` replace

```ts
import { parseDeepLink, serializeDeepLink, type DeepLinkState } from '../state/urlState'

/** The full-lab link for an embed: the same deep link, minus `embed`. */
export function embedLabHref(hash: string): string {
  const state: DeepLinkState = { ...parseDeepLink(hash) }
```

with

```ts
import { isLab1dLink, parseDeepLink, serializeDeepLink, type DeepLinkState } from '../state/urlState'

/**
 * The full-lab link for an embed: the same deep link, minus `embed`.
 * Dispatched on `mode` like the URL writer: a 1D link keeps every key in its
 * order (bindUrlState keeps it canonical), a 3D link is re-spelled by the 3D
 * grammar.
 */
export function embedLabHref(hash: string): string {
  if (isLab1dLink(hash)) {
    const params = new URLSearchParams(hash.replace(/^#/, ''))
    params.delete('embed')
    return `./#${params.toString()}`
  }
  const state: DeepLinkState = { ...parseDeepLink(hash) }
```

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm exec --no -- vitest run src/components/EmbedBar.test.tsx`
Expected: PASS — `Tests  4 passed (4)`.

- [ ] **Step 6: Full web gates, then commit.**

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm run test && npm run typecheck`
Expected: both exit 0 (`urlState.ts` measured 100/98.5/100/100 on the prototype).

```bash
cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d && git add web/src/state/urlState.ts web/src/state/urlState.test.ts web/src/components/EmbedBar.tsx web/src/components/EmbedBar.test.tsx && git commit -m "feat(web): 1D deep-link grammar, catalogue deferral and a URL writer dispatched by workbench" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

### Task D8: `useLab1dAsset` — fetch, abort, status, live debounce, round trip

Complexity: integration

**Files:**
- Create: `web/src/components/useLab1dAsset.ts`
- Create (test): `web/src/components/useLab1dAsset.test.tsx`
- Modify: `web/coverage-scope.json` (one entry in both lists)

**Interfaces:**
- Consumes: D2 `fetchOneDStationary`, `fetchOneDEvolution`; D3 `toLab1dModel`, `lab1dReferences`, `elapsedText`; D4 `lab1dAvailability`; D1 `oneDRequest`; `runtimeMode()`; `requestKey`; Part C `Lab1dModel`.
- Produces:
  - `LAB1D_DEBOUNCE_MS = 300`; `type Lab1dAssetStatus = 'idle' | 'loading' | 'ready' | 'error' | 'unavailable'`; `interface Lab1dAssetState { model: Lab1dModel | null; references: readonly string[]; status; error: string | null; identity: string | null }`.
  - `useLab1dAsset(entry: OneDExperiment | null, values: OneDValues, live = runtimeMode() === 'live'): Lab1dAssetState` — static: asks `lab1dAvailability` first (a miss is `unavailable` with its reason and no request), then fetches at once and times it as `预计算`; live: waits 300 ms after the last change, aborts the superseded request, measures `performance.now()` around fetch + validation → `本机往返耗时 … ms`; the previous model stays while the next loads and after a failure.
  - `lab1dSceneStatus(asset): SceneStatus` — `error` → `{loading:false, error}`; `unavailable` → `{loading:false, unavailable:{kind:'一维实验', reason, refusal:'not_precomputed'}}`; `ready` → `{loading:false}`; otherwise `{loading:true}` without a model, `{loading:false, refreshing:true}` with one (the StatusChip's precedence is unchanged).
  - `lab1dStageStatus(asset): 'loading' | 'ready' | 'error'` — `ready` only when the model's `identity` is the requested one.

- [ ] **Step 1: Write the failing test** `web/src/components/useLab1dAsset.test.tsx`:

```tsx
/** @vitest-environment jsdom */
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { act, createElement } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { setStaticCatalog } from '../api/capability'
import { parseOneDCatalog, parseOneDEvolutionPayload, parseOneDStationaryPayload } from '../api/lab1dContract'
import type { OneDValues } from '../api/requests'
import { parseStaticSpec } from '../api/staticCatalog'
import type { OneDExperiment, OneDEvolutionPayload, OneDStationaryPayload } from '../api/types'
import { mount, type MountedTree } from '../test/mount'

const client = vi.hoisted(() => ({
  stationary: vi.fn<(entry: unknown, values: unknown, signal?: AbortSignal) => Promise<OneDStationaryPayload>>(),
  evolution: vi.fn<(entry: unknown, values: unknown, signal?: AbortSignal) => Promise<OneDEvolutionPayload>>(),
}))
vi.mock('../api/client', () => ({ fetchOneDStationary: client.stationary, fetchOneDEvolution: client.evolution }))

import {
  LAB1D_DEBOUNCE_MS,
  lab1dSceneStatus,
  lab1dStageStatus,
  useLab1dAsset,
  type Lab1dAssetState,
} from './useLab1dAsset'

// jsdom specs resolve fixtures from the working directory (web/), as urlState.test.ts does:
// Vite rewrites `new URL(<template>, import.meta.url)` into an asset glob under jsdom.
const visual = (name: string): unknown =>
  JSON.parse(readFileSync(resolve(process.cwd(), '..', 'tests', 'fixtures', 'visual', name), 'utf-8'))
const CATALOG = parseOneDCatalog(visual('catalog-one-d.json'))
const STATIONARY = parseOneDStationaryPayload(visual('one-d-infinite-well-dx0.25.json'))
const EVOLUTION = parseOneDEvolutionPayload(visual('one-d-free-packet-small.json'))
const SPEC = parseStaticSpec(JSON.parse(readFileSync(resolve(process.cwd(), 'tools', 'fixtures', 'spec.json'), 'utf-8')))
const experiment = (id: string): OneDExperiment => CATALOG.find((entry) => entry.id === id) as OneDExperiment
const WELL = experiment('infinite-well')
const PACKET = experiment('free-packet')

let seen: Lab1dAssetState[] = []
function Probe({ entry, values, live }: { entry: OneDExperiment | null; values: OneDValues; live: boolean }) {
  seen.push(useLab1dAsset(entry, values, live))
  return null
}
const last = (): Lab1dAssetState => seen[seen.length - 1]
const probe = (entry: OneDExperiment | null, values: OneDValues, live: boolean) =>
  createElement(Probe, { entry, values, live })

async function settle(): Promise<void> {
  const scope = globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }
  scope.IS_REACT_ACT_ENVIRONMENT = true
  try {
    await act(async () => {
      await Promise.resolve()
    })
  } finally {
    delete scope.IS_REACT_ACT_ENVIRONMENT
  }
}

async function advance(ms: number): Promise<void> {
  const scope = globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }
  scope.IS_REACT_ACT_ENVIRONMENT = true
  try {
    await act(async () => {
      vi.advanceTimersByTime(ms)
      await Promise.resolve()
    })
  } finally {
    delete scope.IS_REACT_ACT_ENVIRONMENT
  }
}

let tree: MountedTree | null = null

beforeEach(() => {
  seen = []
  client.stationary.mockReset()
  client.evolution.mockReset()
})

afterEach(async () => {
  await tree?.unmount()
  tree = null
  setStaticCatalog(null)
  vi.useRealTimers()
  vi.restoreAllMocks()
})

describe('useLab1dAsset', () => {
  it('is idle with no experiment, and fetches nothing', async () => {
    tree = await mount(probe(null, {}, true))
    expect(last()).toEqual({ model: null, references: [], status: 'idle', error: null, identity: null })
    expect(client.stationary).not.toHaveBeenCalled()
  })

  it('fetches a static combination at once and says the time is precomputed', async () => {
    const key = '/api/one-d/stationary?exp=infinite-well&width=2&dx=0.25'
    setStaticCatalog({
      format: 'quviz-static/1',
      version: '0000000000000000',
      spec: SPEC,
      entries: { [key]: { file: 'files/000000000000000000000000.json', status: 200, content_type: 'application/json', headers: {} } },
    })
    client.stationary.mockResolvedValue(STATIONARY)
    tree = await mount(probe(WELL, { width: 2, dx: 0.25 }, false))
    await settle()

    expect(client.stationary).toHaveBeenCalledTimes(1)
    expect(client.stationary.mock.calls[0].slice(0, 2)).toEqual([WELL, { width: 2, dx: 0.25 }])
    expect(last()).toMatchObject({ status: 'ready', error: null, identity: key, references: STATIONARY.metadata.references })
    expect(last().model?.identity).toBe(key)
    expect(last().model?.contract.at(-1)).toEqual({ label: '耗时', value: '预计算' })
  })

  it('refuses, without a request, a combination the static site did not export', async () => {
    setStaticCatalog({ format: 'quviz-static/1', version: '0000000000000000', spec: SPEC, entries: {} })
    tree = await mount(probe(WELL, { width: 3, dx: 0.25 }, false))
    expect(client.stationary).not.toHaveBeenCalled()
    expect(last().status).toBe('unavailable')
    expect(last().error).toContain('最近的预计算组合：')
    expect(last().model).toBeNull()
  })

  it('waits 300 ms after the last live change, aborts the superseded request, and measures the round trip', async () => {
    vi.useFakeTimers()
    const clock = vi.spyOn(performance, 'now')
    clock.mockReturnValueOnce(100).mockReturnValueOnce(912.4)
    client.evolution.mockResolvedValue(EVOLUTION)

    tree = await mount(probe(PACKET, { k: 2, dx: 0.4 }, true))
    expect(last().status).toBe('loading')
    await advance(LAB1D_DEBOUNCE_MS - 1)
    expect(client.evolution).not.toHaveBeenCalled()
    await tree.update(probe(PACKET, { k: 2.5, dx: 0.4 }, true))
    await advance(LAB1D_DEBOUNCE_MS - 1)
    expect(client.evolution).not.toHaveBeenCalled()
    await advance(1)
    expect(client.evolution).toHaveBeenCalledTimes(1)
    expect(client.evolution.mock.calls[0][1]).toEqual({ k: 2.5, dx: 0.4 })
    await settle()
    expect(last().status).toBe('ready')
    expect(last().identity).toBe('/api/one-d/evolution?exp=free-packet&k=2.5&dx=0.4')
    expect(last().model?.contract.at(-1)).toEqual({ label: '耗时', value: '本机往返耗时 812 ms' })
  })

  it('keeps the last picture while the next loads, and after a failure', async () => {
    vi.useFakeTimers()
    client.evolution.mockResolvedValueOnce(EVOLUTION)
    tree = await mount(probe(PACKET, { k: 2, dx: 0.4 }, true))
    await advance(LAB1D_DEBOUNCE_MS)
    await settle()
    const first = last().model

    let fail: (error: Error) => void = () => undefined
    client.evolution.mockReturnValueOnce(new Promise((_resolve, reject) => (fail = reject)))
    await tree.update(probe(PACKET, { k: 3, dx: 0.4 }, true))
    expect(last()).toMatchObject({ status: 'loading', model: first })
    expect(lab1dSceneStatus(last())).toEqual({ loading: false, refreshing: true })
    expect(lab1dStageStatus(last())).toBe('loading')

    await advance(LAB1D_DEBOUNCE_MS)
    fail(new Error('workload over budget'))
    await settle()
    expect(last()).toMatchObject({ status: 'error', error: 'workload over budget', model: first })
  })

  it('aborts the request in flight when unmounted, and reports nothing after', async () => {
    let resolve: (payload: OneDStationaryPayload) => void = () => undefined
    client.stationary.mockReturnValue(new Promise((done) => (resolve = done)))
    tree = await mount(probe(WELL, { width: 2, dx: 0.25 }, false))
    const signal = client.stationary.mock.calls[0][2] as AbortSignal
    const count = seen.length
    await tree.unmount()
    tree = null
    expect(signal.aborted).toBe(true)
    resolve(STATIONARY)
    await Promise.resolve()
    expect(seen.length).toBe(count)
  })

  it('reports a non-Error rejection as text', async () => {
    client.stationary.mockRejectedValue('plain failure')
    tree = await mount(probe(WELL, { width: 2, dx: 0.25 }, false))
    await settle()
    expect(last()).toMatchObject({ status: 'error', error: 'plain failure' })
  })
})

describe('what the chip and the stage are told', () => {
  const asset = (patch: Partial<Lab1dAssetState>): Lab1dAssetState => ({
    model: null,
    references: [],
    status: 'idle',
    error: null,
    identity: null,
    ...patch,
  })
  const model = { identity: 'k' } as Lab1dAssetState['model']

  it.each<[Partial<Lab1dAssetState>, ReturnType<typeof lab1dSceneStatus>, ReturnType<typeof lab1dStageStatus>]>([
    [{ status: 'idle' }, { loading: true }, 'loading'],
    [{ status: 'loading' }, { loading: true }, 'loading'],
    [{ status: 'loading', model, identity: 'j' }, { loading: false, refreshing: true }, 'loading'],
    [{ status: 'ready', model, identity: 'k' }, { loading: false }, 'ready'],
    [{ status: 'ready', model, identity: 'j' }, { loading: false }, 'loading'],
    [{ status: 'error', error: 'boom' }, { loading: false, error: 'boom' }, 'error'],
    [{ status: 'error' }, { loading: false, error: '未知错误' }, 'error'],
    [
      { status: 'unavailable', error: '静态教材版未预计算这一组合。' },
      { loading: false, unavailable: { kind: '一维实验', reason: '静态教材版未预计算这一组合。', refusal: 'not_precomputed' } },
      'error',
    ],
    [
      { status: 'unavailable' },
      { loading: false, unavailable: { kind: '一维实验', reason: '', refusal: 'not_precomputed' } },
      'error',
    ],
  ])('%j', (patch, chip, stage) => {
    expect(lab1dSceneStatus(asset(patch))).toEqual(chip)
    expect(lab1dStageStatus(asset(patch))).toBe(stage)
  })
})
```

The 812 ms in the round-trip test is `912.4 − 100` from the stubbed `performance.now()`, printed with `formatFinite(…, fixed 0)`.

- [ ] **Step 2: Run it and watch it fail.**

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm exec --no -- vitest run src/components/useLab1dAsset.test.tsx`
Expected: FAIL — `Failed to resolve import "./useLab1dAsset"`.

- [ ] **Step 3: Write `web/src/components/useLab1dAsset.ts`:**

```ts
import { useEffect, useRef, useState } from 'react'

import { fetchOneDEvolution, fetchOneDStationary } from '../api/client'
import { elapsedText, lab1dReferences, toLab1dModel } from '../api/lab1dAdapter'
import { lab1dAvailability } from '../api/lab1dCapability'
import { oneDRequest, type OneDValues } from '../api/requests'
import { runtimeMode } from '../api/runtimeMode'
import { requestKey } from '../api/transport'
import type { OneDExperiment, SceneStatus } from '../api/types'
import type { Lab1dModel } from './lab1d/model'

/** Spec §4.4: live requests wait this long after the last control change. */
export const LAB1D_DEBOUNCE_MS = 300

export type Lab1dAssetStatus = 'idle' | 'loading' | 'ready' | 'error' | 'unavailable'

export interface Lab1dAssetState {
  /** The last payload drawn, as a view model; kept (and dimmed by the stage) while a newer one loads. */
  model: Lab1dModel | null
  /** `metadata.references` of that payload. */
  references: readonly string[]
  status: Lab1dAssetStatus
  /** The error message (`error`) or the static site's reason (`unavailable`). */
  error: string | null
  /** The request key being shown or fetched, or null. */
  identity: string | null
}

const IDLE: Lab1dAssetState = { model: null, references: [], status: 'idle', error: null, identity: null }

const messageOf = (error: unknown): string => (error instanceof Error ? error.message : String(error))

/**
 * The 1D payload for one experiment and parameter combination.
 *
 * - Live: waits `LAB1D_DEBOUNCE_MS` after the last change, then fetches;
 *   a newer combination aborts the older request. The round trip is measured
 *   here, because payloads carry no timing (spec D26).
 * - Static: asks the manifest first; a combination it lacks is `unavailable`
 *   with the contract sentence and the nearest exported combination, and no
 *   request is made.
 */
export function useLab1dAsset(
  entry: OneDExperiment | null,
  values: OneDValues,
  live: boolean = runtimeMode() === 'live',
): Lab1dAssetState {
  const availability = entry === null ? null : lab1dAvailability(entry, values)
  const reason = availability?.status === 'not_precomputed' ? availability.reason : null
  const request = entry === null || reason !== null ? null : oneDRequest(entry, values)
  const key = request === null ? null : requestKey(request.route, request.query)
  const latest = useRef({ entry, values })
  latest.current = { entry, values }
  const [state, setState] = useState<Lab1dAssetState>(IDLE)

  useEffect(() => {
    if (reason !== null) {
      setState({ model: null, references: [], status: 'unavailable', error: reason, identity: null })
      return undefined
    }
    const current = latest.current.entry
    if (key === null || current === null) {
      setState(IDLE)
      return undefined
    }
    const controller = new AbortController()
    setState((previous) => ({ ...previous, status: 'loading', error: null, identity: key }))
    const run = (): void => {
      const { values: asked } = latest.current
      const started = performance.now()
      const payload =
        current.kind === 'stationary'
          ? fetchOneDStationary(current, asked, controller.signal)
          : fetchOneDEvolution(current, asked, controller.signal)
      payload.then(
        (answer) => {
          if (controller.signal.aborted) return
          const elapsed = elapsedText(live ? performance.now() - started : null)
          setState({
            model: toLab1dModel(answer, key, elapsed),
            references: lab1dReferences(answer),
            status: 'ready',
            error: null,
            identity: key,
          })
        },
        (error: unknown) => {
          if (controller.signal.aborted) return
          setState((previous) => ({ ...previous, status: 'error', error: messageOf(error), identity: key }))
        },
      )
    }
    const timer = live ? window.setTimeout(run, LAB1D_DEBOUNCE_MS) : null
    if (timer === null) run()
    return () => {
      controller.abort()
      if (timer !== null) window.clearTimeout(timer)
    }
  }, [key, reason, live])

  return state
}

/** The status chip's reading of a 1D asset: the same five cases, the same precedence. */
export function lab1dSceneStatus(asset: Lab1dAssetState): SceneStatus {
  switch (asset.status) {
    case 'error':
      return { loading: false, error: asset.error ?? '未知错误' }
    case 'unavailable':
      return {
        loading: false,
        unavailable: { kind: '一维实验', reason: asset.error ?? '', refusal: 'not_precomputed' },
      }
    case 'ready':
      return { loading: false }
    default:
      return asset.model === null ? { loading: true } : { loading: false, refreshing: true }
  }
}

/** What the stage is told: ready only once the model on screen answers the request asked. */
export function lab1dStageStatus(asset: Lab1dAssetState): 'loading' | 'ready' | 'error' {
  if (asset.status === 'error' || asset.status === 'unavailable') return 'error'
  return asset.status === 'ready' && asset.model !== null && asset.model.identity === asset.identity
    ? 'ready'
    : 'loading'
}
```

- [ ] **Step 4: Run the test.**

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm exec --no -- vitest run src/components/useLab1dAsset.test.tsx`
Expected: PASS — `Tests  16 passed (16)`.

- [ ] **Step 5: Register the module.** In `web/coverage-scope.json`, insert `"src/components/useLab1dAsset.ts",` into both lists right after `"src/components/useDeferredDisposableRef.ts",` (before `useMediaQuery.ts`). Run the sort check from D2 Step 7.

- [ ] **Step 6: Full web gates, then commit.**

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm run test && npm run typecheck`
Expected: both exit 0 (the prototype measured 100/98.2/100/100).

```bash
cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d && git add web/src/components/useLab1dAsset.ts web/src/components/useLab1dAsset.test.tsx web/coverage-scope.json && git commit -m "feat(web): fetch the 1D payload on screen, debounced live and refused honestly on the static site" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

### Task D9: The stage's drawable area, measured from the open chrome

Complexity: integration

**Files:**
- Create: `web/src/components/lab1dLayout.ts`
- Create (test): `web/src/components/lab1dLayout.test.tsx`
- Modify: `web/coverage-scope.json` (one entry in both lists)

**Interfaces:**
- Consumes: Part C `Insets` (`web/src/components/lab1d/model.ts`).
- Produces:
  - `interface Box { top; right; bottom; left; width; height }`; `type ChromeRole = 'top' | 'bottom' | 'legend' | 'controls' | 'detail'`; `STAGE_CHROME` (selector → role, in the order `header.qv-header`, `.qv-status-chip`, `a.qv-embed-open`, `.qv-time-pill`, `.legend`, `.qv-controls`, `.qv-controls-fab`, `.inspector-panel.is-open`, `.qv-detail-toggle`); `BAND_GAP = 8`; `SIDE_GAP = 16`.
  - `insetsFromChrome(boxes, viewport, edge): Insets` — `top`/`bottom` roles take a band; `legend` takes the band of the half it sits in; `controls`/`detail` take a side while they are a rail and the bottom band when they are a full-width drawer or a round button in a bottom corner; a zero-size box is ignored; nothing → `edge` all round.
  - `useStageInsets(overlay: HTMLElement | null, edge: number, layoutKey: string): Insets` — measures on mount, on `layoutKey` change, on window resize, and when a ResizeObserver (if present) reports an overlay child resized.
- Spec §4.4 numbers this reproduces: left 16 + 320 + 16 = 352 with the controls open, 16 + 48 + 16 = 80 folded; right 16 + 360 + 16 = 392 with the details open. The test's boxes were measured in Chromium with `web/src/lab.css` at the spec §7 viewports (1600×900, 1280×800, 1180×800, 390×844, embed 686×429 and 360×450).

- [ ] **Step 1: Write the failing test** `web/src/components/lab1dLayout.test.tsx`:

```tsx
/** @vitest-environment jsdom */
import { act, createElement, useState } from 'react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import type { Insets } from './lab1d/model'
import { insetsFromChrome, STAGE_CHROME, useStageInsets, type Box, type ChromeRole } from './lab1dLayout'
import { mount } from '../test/mount'

const box = ([left, top, right, bottom]: readonly [number, number, number, number]): Box => ({
  left,
  top,
  right,
  bottom,
  width: right - left,
  height: bottom - top,
})

/**
 * Chrome boxes measured in Chromium with web/src/lab.css at the spec §7
 * viewports (header, status chip, a 96 px time pill, collapsed legend, the
 * 320 px control rail or its 48 px button, the 360 px detail panel or its
 * pill, the embed link and a 60 px compact time pill).
 */
const MEASURED: Readonly<Record<string, { viewport: [number, number]; edge: number; boxes: [ChromeRole, [number, number, number, number]][] }>> = {
  '1600x900, both panels open': {
    viewport: [1600, 900],
    edge: 16,
    boxes: [
      ['top', [0, 0, 1600, 56]],
      ['top', [735, 12, 865, 44]],
      ['bottom', [550, 780, 1050, 876]],
      ['legend', [1304, 816, 1584, 876]],
      ['controls', [16, 72, 336, 672]],
      ['detail', [1224, 128, 1584, 628]],
    ],
  },
  '1280x800, details closed': {
    viewport: [1280, 800],
    edge: 16,
    boxes: [
      ['top', [0, 0, 1280, 56]],
      ['top', [575, 12, 705, 44]],
      ['bottom', [390, 680, 890, 776]],
      ['legend', [984, 716, 1264, 776]],
      ['controls', [16, 72, 336, 672]],
      ['detail', [1178, 128, 1264, 168]],
    ],
  },
  '1180x800, controls folded': {
    viewport: [1180, 800],
    edge: 16,
    boxes: [
      ['top', [0, 0, 1180, 56]],
      ['top', [525, 12, 655, 44]],
      ['bottom', [340, 680, 840, 776]],
      ['legend', [884, 716, 1164, 776]],
      ['controls', [16, 72, 64, 120]],
      ['detail', [1078, 128, 1164, 168]],
    ],
  },
  '390x844, drawers closed': {
    viewport: [390, 844],
    edge: 12,
    boxes: [
      ['top', [0, 0, 390, 52]],
      ['top', [12, 60, 142, 90]],
      ['bottom', [68, 736, 322, 832]],
      ['legend', [252, 60, 326, 98]],
      ['controls', [12, 784, 60, 832]],
      ['detail', [330, 784, 378, 832]],
    ],
  },
  '390x844, control drawer open': {
    viewport: [390, 844],
    edge: 12,
    boxes: [
      ['top', [0, 0, 390, 52]],
      ['top', [12, 60, 142, 90]],
      ['bottom', [12, 267, 378, 363]],
      ['legend', [252, 60, 326, 98]],
      ['controls', [0, 371, 390, 844]],
    ],
  },
  'embed 686x429': {
    viewport: [686, 429],
    edge: 12,
    boxes: [
      ['top', [12, 60, 142, 90]],
      ['top', [553, 12, 674, 48]],
      ['bottom', [12, 357, 674, 417]],
      ['legend', [548, 60, 622, 98]],
    ],
  },
  'embed 360x450': {
    viewport: [360, 450],
    edge: 12,
    boxes: [
      ['top', [12, 60, 142, 90]],
      ['top', [227, 12, 348, 48]],
      ['bottom', [12, 378, 348, 438]],
      ['legend', [222, 60, 296, 98]],
    ],
  },
}

const EXPECTED: Readonly<Record<string, Insets>> = {
  // Spec §4.4: 16 + 320 + 16 on the left, 16 + 360 + 16 on the right.
  '1600x900, both panels open': { top: 64, right: 392, bottom: 128, left: 352 },
  '1280x800, details closed': { top: 64, right: 118, bottom: 128, left: 352 },
  // Spec §4.4: folded controls leave 16 + 48 + 16.
  '1180x800, controls folded': { top: 64, right: 118, bottom: 128, left: 80 },
  '390x844, drawers closed': { top: 106, right: 12, bottom: 116, left: 12 },
  '390x844, control drawer open': { top: 106, right: 12, bottom: 585, left: 12 },
  'embed 686x429': { top: 106, right: 12, bottom: 80, left: 12 },
  'embed 360x450': { top: 106, right: 12, bottom: 80, left: 12 },
}

describe('insetsFromChrome', () => {
  it.each(Object.keys(MEASURED))('%s', (name) => {
    const { viewport, edge, boxes } = MEASURED[name]
    const insets = insetsFromChrome(
      boxes.map(([role, edges]) => ({ role, box: box(edges) })),
      { width: viewport[0], height: viewport[1] },
      edge,
    )
    expect(insets).toEqual(EXPECTED[name])
    // A drawable area remains at every spec viewport.
    expect(viewport[0] - insets.left - insets.right).toBeGreaterThan(200)
    expect(viewport[1] - insets.top - insets.bottom).toBeGreaterThan(150)
  })

  it('ignores a box that is not displayed, and keeps the edge with no chrome at all', () => {
    expect(insetsFromChrome([{ role: 'top', box: box([0, 0, 0, 0]) }], { width: 800, height: 600 }, 16)).toEqual({
      top: 16,
      right: 16,
      bottom: 16,
      left: 16,
    })
  })

  it('names the chrome it measures by the selectors lab.css styles', () => {
    expect(STAGE_CHROME.map(([selector]) => selector)).toEqual([
      'header.qv-header',
      '.qv-status-chip',
      'a.qv-embed-open',
      '.qv-time-pill',
      '.legend',
      '.qv-controls',
      '.qv-controls-fab',
      '.inspector-panel.is-open',
      '.qv-detail-toggle',
    ])
  })
})

describe('useStageInsets', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
  })

  function rect(edges: [number, number, number, number]): DOMRect {
    return { ...box(edges), x: edges[0], y: edges[1], toJSON: () => ({}) } as DOMRect
  }

  it('measures the overlay chrome, and again on resize and when a chrome element resizes', async () => {
    const observed: Element[] = []
    let notify: () => void = () => undefined
    const disconnect = vi.fn()
    vi.stubGlobal(
      'ResizeObserver',
      class {
        constructor(callback: () => void) {
          notify = callback
        }
        observe(element: Element): void {
          observed.push(element)
        }
        disconnect(): void {
          disconnect()
        }
      },
    )
    vi.stubGlobal('innerWidth', 1600)
    vi.stubGlobal('innerHeight', 900)
    let pillTop = 780
    vi.spyOn(HTMLElement.prototype, 'getBoundingClientRect').mockImplementation(function (this: HTMLElement) {
      if (this.matches('header.qv-header')) return rect([0, 0, 1600, 56])
      if (this.matches('.qv-time-pill')) return rect([550, pillTop, 1050, 876])
      return rect([0, 0, 0, 0])
    })

    let seen: Insets[] = []
    function Probe({ layoutKey }: { layoutKey: string }) {
      const [overlay, setOverlay] = useState<HTMLElement | null>(null)
      seen = [...seen, useStageInsets(overlay, 16, layoutKey)]
      return createElement(
        'div',
        { className: 'qv-overlay', ref: setOverlay },
        createElement('header', { className: 'qv-header' }),
        createElement('section', { className: 'qv-time-pill' }),
      )
    }
    const tree = await mount(createElement(Probe, { layoutKey: 'a' }))
    try {
      expect(seen[0]).toEqual({ top: 16, right: 16, bottom: 16, left: 16 })
      expect(seen.at(-1)).toEqual({ top: 64, right: 16, bottom: 128, left: 16 })
      expect(observed).toHaveLength(2)

      pillTop = 700
      const scope = globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }
      scope.IS_REACT_ACT_ENVIRONMENT = true
      await act(async () => notify())
      expect(seen.at(-1)).toEqual({ top: 64, right: 16, bottom: 208, left: 16 })

      pillTop = 760
      await act(async () => window.dispatchEvent(new Event('resize')))
      delete scope.IS_REACT_ACT_ENVIRONMENT
      expect(seen.at(-1)).toEqual({ top: 64, right: 16, bottom: 148, left: 16 })

      const renders = seen.length
      await tree.update(createElement(Probe, { layoutKey: 'a' }))
      expect(seen.at(-1)).toBe(seen[renders - 1])
      await tree.update(createElement(Probe, { layoutKey: 'b' }))
      expect(disconnect).toHaveBeenCalledTimes(1)
    } finally {
      await tree.unmount()
    }
    expect(disconnect).toHaveBeenCalledTimes(2)
  })

  it('still measures once without ResizeObserver', async () => {
    vi.stubGlobal('ResizeObserver', undefined)
    let seen: Insets | null = null
    function Probe() {
      const [overlay, setOverlay] = useState<HTMLElement | null>(null)
      seen = useStageInsets(overlay, 12, 'x')
      return createElement('div', { ref: setOverlay })
    }
    const tree = await mount(createElement(Probe))
    try {
      expect(seen).toEqual({ top: 12, right: 12, bottom: 12, left: 12 })
    } finally {
      await tree.unmount()
    }
  })
})
```

- [ ] **Step 2: Run it and watch it fail.**

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm exec --no -- vitest run src/components/lab1dLayout.test.tsx`
Expected: FAIL — `Failed to resolve import "./lab1dLayout"`.

- [ ] **Step 3: Write `web/src/components/lab1dLayout.ts`:**

```ts
import { useLayoutEffect, useState } from 'react'

import type { Insets } from './lab1d/model'

/**
 * The 1D stage's drawable area (spec §4.4 "可绘区"): the viewport minus every
 * open chrome box. The stage is full-bleed under glass panels, so an axis
 * drawn at the viewport edge would sit under the control panel; these insets
 * are what the stage passes to `plotRect`.
 *
 * Measured, not assumed: the time pill, the legend and the drawers change
 * size with their content and with the media queries in lab.css, so the
 * boxes are read from the overlay whenever a panel opens or closes, the
 * window resizes, or a ResizeObserver reports a chrome element changed.
 */

/** The four edges and size of a box, as `getBoundingClientRect` reports them. */
export interface Box {
  top: number
  right: number
  bottom: number
  left: number
  width: number
  height: number
}

/**
 * How a chrome element takes room from the stage:
 * `top`/`bottom` take a band; `legend` takes the band of the half it sits in;
 * `controls`/`detail` take a side while they are a rail, the bottom band when
 * they are a full-width drawer or a round button in a bottom corner.
 */
export type ChromeRole = 'top' | 'bottom' | 'legend' | 'controls' | 'detail'

/** The overlay chrome the stage keeps clear of, by selector (the toast and the loading card float over it). */
export const STAGE_CHROME: readonly (readonly [string, ChromeRole])[] = [
  ['header.qv-header', 'top'],
  ['.qv-status-chip', 'top'],
  ['a.qv-embed-open', 'top'],
  ['.qv-time-pill', 'bottom'],
  ['.legend', 'legend'],
  ['.qv-controls', 'controls'],
  ['.qv-controls-fab', 'controls'],
  ['.inspector-panel.is-open', 'detail'],
  ['.qv-detail-toggle', 'detail'],
]

/** Clearance between the plot and a top or bottom band. */
export const BAND_GAP = 8
/** Clearance between the plot and a side rail (spec: 16 + 320 + 16). */
export const SIDE_GAP = 16

export function insetsFromChrome(
  boxes: readonly { role: ChromeRole; box: Box }[],
  viewport: { width: number; height: number },
  edge: number,
): Insets {
  const insets: Insets = { top: edge, right: edge, bottom: edge, left: edge }
  const toTop = (box: Box): void => {
    insets.top = Math.max(insets.top, box.bottom + BAND_GAP)
  }
  const toBottom = (box: Box): void => {
    insets.bottom = Math.max(insets.bottom, viewport.height - box.top + BAND_GAP)
  }
  for (const { role, box } of boxes) {
    if (box.width <= 0 || box.height <= 0) continue
    const lowerHalf = box.top + box.height / 2 >= viewport.height / 2
    const drawer = box.width >= viewport.width / 2 || lowerHalf
    switch (role) {
      case 'top':
        toTop(box)
        break
      case 'bottom':
        toBottom(box)
        break
      case 'legend':
        if (lowerHalf) toBottom(box)
        else toTop(box)
        break
      case 'controls':
        if (drawer) toBottom(box)
        else insets.left = Math.max(insets.left, box.right + SIDE_GAP)
        break
      case 'detail':
        if (drawer) toBottom(box)
        else insets.right = Math.max(insets.right, viewport.width - box.left + SIDE_GAP)
        break
    }
  }
  return insets
}

const sameInsets = (a: Insets, b: Insets): boolean =>
  a.top === b.top && a.right === b.right && a.bottom === b.bottom && a.left === b.left

/**
 * The stage insets for the overlay element `overlay`, re-measured when
 * `layoutKey` changes (panels opened or closed, a view with another time
 * pill), on window resize, and when any chrome element resizes.
 */
export function useStageInsets(overlay: HTMLElement | null, edge: number, layoutKey: string): Insets {
  const [insets, setInsets] = useState<Insets>(() => ({ top: edge, right: edge, bottom: edge, left: edge }))
  useLayoutEffect(() => {
    if (overlay === null) return undefined
    const measure = (): void => {
      const boxes = STAGE_CHROME.flatMap(([selector, role]) =>
        Array.from(overlay.querySelectorAll<HTMLElement>(selector), (element) => ({
          role,
          box: element.getBoundingClientRect(),
        })),
      )
      const next = insetsFromChrome(boxes, { width: window.innerWidth, height: window.innerHeight }, edge)
      setInsets((previous) => (sameInsets(previous, next) ? previous : next))
    }
    measure()
    window.addEventListener('resize', measure)
    const observer = typeof ResizeObserver === 'function' ? new ResizeObserver(measure) : null
    for (const child of Array.from(overlay.children)) observer?.observe(child)
    return () => {
      window.removeEventListener('resize', measure)
      observer?.disconnect()
    }
  }, [overlay, edge, layoutKey])
  return insets
}
```

- [ ] **Step 4: Run the test.**

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm exec --no -- vitest run src/components/lab1dLayout.test.tsx`
Expected: PASS — `Tests  11 passed (11)`.

- [ ] **Step 5: Register the module.** In `web/coverage-scope.json`, insert `"src/components/lab1dLayout.ts",` into both lists. JavaScript default order puts it after every `"src/components/lab1d/…"` entry Part C added (`/` sorts before `C` and `L`) and before `"src/components/rovingTabs.ts"`. Run the sort check from D2 Step 7.

- [ ] **Step 6: Full web gates, then commit.**

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm run test && npm run typecheck`
Expected: both exit 0 (100% on the prototype).

```bash
cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d && git add web/src/components/lab1dLayout.ts web/src/components/lab1dLayout.test.tsx web/coverage-scope.json && git commit -m "feat(web): measure the 1D stage's drawable area from the open chrome" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

### Task D10: The finite clock bridge (`useLab1dClock`)

Complexity: integration

**Files:**
- Create: `web/src/components/useLab1dClock.ts`
- Create (test): `web/src/components/useLab1dClock.test.tsx`
- Modify: `web/coverage-scope.json` (one entry in both lists)

**Interfaces:**
- Consumes: Part C `useFiniteClock(frameCount)` with the semantics listed in "Part C props this plan assumes" (Q3); D6 `useLab1dStore`, `Lab1dSpeed`.
- Produces: `interface Lab1dClockControls { frame; playing; speed; onFrame(frame); onPlay(); onPause(); onReplay(); onSpeed(speed) }` — exactly the playback props of `Lab1dTimePill` — and `useLab1dClock(frameCount: number): Lab1dClockControls`. The store stays the single truth for `frame`/`playing`/`speed` (the URL writes the frame while paused): while C's clock plays, its frames flow into the store; `onPlay` first seeks the clock to the store frame; a pause decided outside the clock (a link, a new experiment) stops the clock without letting its last frame overwrite the store.

- [ ] **Step 1: Check Part C's clock semantics (read-only).** Open `web/src/components/lab1d/useFiniteClock.ts` and its spec. Confirm: `seek(f)` clamps to 0…frameCount−1 and does not start or stop playback; `play()` plays from the current frame; playback stops by itself on the last frame; `replay()` goes to frame 0 and plays; `pause()` stops. If any differs, keep this task's code and adjust only the fake in Step 2 to C's real semantics; if a test then fails, stop and report (contract question Q3).

- [ ] **Step 2: Write the failing test** `web/src/components/useLab1dClock.test.tsx` (the fake below is Part C's hook with the assumed semantics):

```tsx
/** @vitest-environment jsdom */
import { act, createElement } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { mount, type MountedTree } from '../test/mount'
import { LAB1D_INITIAL_SELECTION, useLab1dStore } from '../state/useLab1dStore'

/**
 * A stand-in for Part C's useFiniteClock with the semantics this bridge
 * assumes (contract question Q3): seek clamps and keeps playing as it is,
 * play starts from the current frame, playback stops by itself on the last
 * frame, replay restarts from 0 and plays.
 */
const fake = vi.hoisted(() => ({ tick: (): void => undefined, calls: [] as string[] }))
vi.mock('./lab1d/useFiniteClock', async () => {
  const { useState } = await import('react')
  return {
    useFiniteClock: (frameCount: number) => {
      const [frame, setFrame] = useState(0)
      const [playing, setPlaying] = useState(false)
      const [speed, setSpeed] = useState<0.5 | 1 | 2>(1)
      const last = frameCount - 1
      fake.tick = () => {
        const next = Math.min(last, frame + 1)
        setFrame(next)
        if (next >= last) setPlaying(false)
      }
      return {
        frame,
        playing,
        speed,
        play: () => {
          fake.calls.push('play')
          setPlaying(true)
        },
        pause: () => {
          fake.calls.push('pause')
          setPlaying(false)
        },
        replay: () => {
          fake.calls.push('replay')
          setFrame(0)
          setPlaying(true)
        },
        step: (delta: number) => setFrame(frame + delta),
        seek: (next: number) => {
          fake.calls.push(`seek ${next}`)
          setFrame(Math.min(last, Math.max(0, next)))
        },
        setSpeed: (next: 0.5 | 1 | 2) => {
          fake.calls.push(`speed ${next}`)
          setSpeed(next)
        },
      }
    },
  }
})

import { useLab1dClock, type Lab1dClockControls } from './useLab1dClock'

let controls: Lab1dClockControls | null = null
function Probe({ frames }: { frames: number }) {
  controls = useLab1dClock(frames)
  return null
}
const current = (): Lab1dClockControls => {
  if (controls === null) throw new Error('not mounted')
  return controls
}

async function interact(body: () => void): Promise<void> {
  const scope = globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }
  scope.IS_REACT_ACT_ENVIRONMENT = true
  try {
    await act(async () => body())
  } finally {
    delete scope.IS_REACT_ACT_ENVIRONMENT
  }
}

let tree: MountedTree | null = null
const read = () => useLab1dStore.getState()

beforeEach(async () => {
  fake.calls = []
  useLab1dStore.setState(LAB1D_INITIAL_SELECTION)
  tree = await mount(createElement(Probe, { frames: 121 }))
})

afterEach(async () => {
  await tree?.unmount()
  tree = null
  controls = null
})

describe('useLab1dClock', () => {
  it('reads frame, playback and speed from the store', async () => {
    await interact(() => read().setFrame(30))
    expect(current()).toMatchObject({ frame: 30, playing: false, speed: 1 })
  })

  it('plays from the store frame and streams the clock into the store', async () => {
    await interact(() => read().setFrame(30))
    await interact(() => current().onPlay())
    expect(fake.calls).toEqual(['seek 30', 'speed 1', 'play'])
    expect(read()).toMatchObject({ frame: 30, playing: true })
    await interact(() => fake.tick())
    await interact(() => fake.tick())
    expect(read()).toMatchObject({ frame: 32, playing: true })
    expect(current().frame).toBe(32)
  })

  it('pauses on request and keeps the last frame shown', async () => {
    await interact(() => current().onPlay())
    await interact(() => fake.tick())
    await interact(() => current().onPause())
    expect(read()).toMatchObject({ frame: 1, playing: false })
  })

  it('stops by itself on the last frame', async () => {
    await interact(() => read().setFrame(119))
    await interact(() => current().onPlay())
    await interact(() => fake.tick())
    expect(read()).toMatchObject({ frame: 120, playing: false })
  })

  it('scrubs, changes speed and replays through the store', async () => {
    await interact(() => current().onFrame(64))
    expect(read().frame).toBe(64)
    expect(fake.calls).toContain('seek 64')
    await interact(() => current().onSpeed(2))
    expect(read().speed).toBe(2)
    expect(fake.calls).toContain('speed 2')
    await interact(() => current().onReplay())
    expect(fake.calls.slice(-2)).toEqual(['speed 2', 'replay'])
    expect(read()).toMatchObject({ frame: 0, playing: true })
  })

  it('stops the clock when a link or a new experiment pauses the store, keeping the store frame', async () => {
    await interact(() => current().onPlay())
    await interact(() => fake.tick())
    await interact(() => useLab1dStore.setState({ frame: 7, playing: false }))
    expect(fake.calls.at(-1)).toBe('pause')
    expect(read()).toMatchObject({ frame: 7, playing: false })
    expect(current()).toMatchObject({ frame: 7, playing: false })
  })
})
```

- [ ] **Step 3: Run it and watch it fail.**

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm exec --no -- vitest run src/components/useLab1dClock.test.tsx`
Expected: FAIL — `Failed to resolve import "./useLab1dClock"`.

- [ ] **Step 4: Write `web/src/components/useLab1dClock.ts`:**

```ts
import { useEffect, useRef } from 'react'

import { useLab1dStore, type Lab1dSpeed } from '../state/useLab1dStore'
import { useFiniteClock } from './lab1d/useFiniteClock'

/** Exactly the playback props `Lab1dTimePill` takes (contracts "C produces"). */
export interface Lab1dClockControls {
  frame: number
  playing: boolean
  speed: Lab1dSpeed
  onFrame(frame: number): void
  onPlay(): void
  onPause(): void
  onReplay(): void
  onSpeed(speed: Lab1dSpeed): void
}

/**
 * The 1D store holds `frame`, `playing` and `speed`, because the URL writes
 * the frame (only while paused) and a deep link sets it; Part C's
 * `useFiniteClock` is the ticking engine. While the clock plays, its frames
 * flow into the store; while paused, the store is the truth, and the clock is
 * moved to the store's frame before it plays again. A pause decided outside
 * the clock (a new link, a new experiment) stops the clock without letting
 * its last frame overwrite the store.
 */
export function useLab1dClock(frameCount: number): Lab1dClockControls {
  const clock = useFiniteClock(frameCount)
  const frame = useLab1dStore((state) => state.frame)
  const playing = useLab1dStore((state) => state.playing)
  const speed = useLab1dStore((state) => state.speed)
  // True once this clock's run has reached the store, false again when it stops.
  const ticking = useRef(false)

  useEffect(() => {
    if (clock.playing) {
      if (ticking.current && !playing) {
        ticking.current = false
        clock.pause()
        return
      }
      ticking.current = true
      const state = useLab1dStore.getState()
      if (state.frame !== clock.frame || !state.playing) {
        useLab1dStore.setState({ frame: clock.frame, playing: true })
      }
    } else if (ticking.current) {
      ticking.current = false
      useLab1dStore.setState({ frame: clock.frame, playing: false })
    }
    // `clock` is a fresh object every render; its frame and playing flag are what matter.
  }, [clock.frame, clock.playing, playing])

  return {
    frame,
    playing,
    speed,
    onFrame: (next) => {
      clock.seek(next)
      useLab1dStore.getState().setFrame(next)
    },
    onPlay: () => {
      clock.seek(frame)
      clock.setSpeed(speed)
      clock.play()
    },
    onPause: () => clock.pause(),
    onReplay: () => {
      clock.setSpeed(speed)
      clock.replay()
    },
    onSpeed: (next) => {
      clock.setSpeed(next)
      useLab1dStore.getState().setSpeed(next)
    },
  }
}
```

- [ ] **Step 5: Run the test.**

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm exec --no -- vitest run src/components/useLab1dClock.test.tsx`
Expected: PASS — `Tests  6 passed (6)`.

- [ ] **Step 6: Register the module.** In `web/coverage-scope.json`, insert `"src/components/useLab1dClock.ts",` into both lists right after `"src/components/useLab1dAsset.ts",`. Run the sort check from D2 Step 7.

- [ ] **Step 7: Full web gates, then commit.**

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm run test && npm run typecheck`
Expected: both exit 0 (100% on the prototype).

```bash
cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d && git add web/src/components/useLab1dClock.ts web/src/components/useLab1dClock.test.tsx web/coverage-scope.json && git commit -m "feat(web): drive the finite clock from the 1D store, which the URL reads" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

### Task D11: One overlay for both workbenches (`ShellOverlay`) — a refactor with no visible change

Complexity: integration

**Files:**
- Create: `web/src/components/ShellOverlay.tsx`
- Modify: `web/src/App.tsx` (whole file below)
- Modify: `web/src/components/LoadingOverlay.tsx` (whole file below), `web/src/components/LoadingOverlay.test.tsx`
- Modify: `web/coverage-scope.json` (one entry in both lists)

**Interfaces:**
- Consumes: nothing new.
- Produces:
  - `ShellOverlay.tsx`: `interface ShellProps { embed; compact; mobile; controlsOpen; onControlsChange(open); detailOpen; onOpenDetail(); onCloseDetail(); detailOpenerRef: RefObject<HTMLButtonElement | null>; guideOpen; onOpenGuide(); onCloseGuide(); switcher: ReactNode }` and `ShellOverlay({ shell, status, controls, search?, inspector, timePill, legend, loading, loadingDetail?, overlayRef? })` rendering, in the shell's existing order, header · status chip · controls · search · detail opener · detail panel · time pill · legend · embed link · loading card · guide (embed keeps status, time pill, legend, embed link and loading card). `switcher` is carried but unused until D14.
  - `LoadingOverlay`: `SCENE_LOADING_DETAIL = '采样 · 网格构建 · GPU 上传'`; an optional `detail` prop (default that string).
- This task changes no DOM: every assertion of `web/src/App.test.tsx` (17 tests, unedited) is the regression net.

- [ ] **Step 1: Write the failing LoadingOverlay test.** In `web/src/components/LoadingOverlay.test.tsx`, replace

```ts
    expect(markup).toContain('data-chrome=""')
  })
})
```

with

```ts
    expect(markup).toContain('data-chrome=""')
  })

  it('says what the 1D workbench is doing when told, instead of the GPU upload it does not do', () => {
    const markup = renderToStaticMarkup(createElement(LoadingOverlay, { visible: true, detail: '求解或读取载荷 · 校验 · SVG 绘制' }))
    expect(markup).toContain('求解或读取载荷 · 校验 · SVG 绘制')
    expect(markup).not.toContain('GPU')
  })
})
```

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm exec --no -- vitest run src/components/LoadingOverlay.test.tsx`
Expected: FAIL — the markup still says `采样 · 网格构建 · GPU 上传` (and `tsc -p tsconfig.test.json` would reject the unknown `detail` prop).

- [ ] **Step 2: Give the loading card a detail line.** Replace the whole of `web/src/components/LoadingOverlay.tsx` with:

```tsx
/** What the 3D scene is doing while the card is up. */
export const SCENE_LOADING_DETAIL = '采样 · 网格构建 · GPU 上传'

export function LoadingOverlay({ visible, detail = SCENE_LOADING_DETAIL }: { visible: boolean; detail?: string }) {
  if (!visible) return null
  return (
    <div className="loading-overlay qv-glass-strong" data-chrome="">
      <div className="loader-orbit"><i /><i /><i /></div>
      <strong>正在构建量子场</strong>
      <span>{detail}</span>
    </div>
  )
}
```

Run the same command. Expected: PASS — `Tests  3 passed (3)`.

- [ ] **Step 3: Write `web/src/components/ShellOverlay.tsx`:**

```tsx
import { PanelRightOpen } from 'lucide-react'
import type { ReactNode, Ref, RefObject } from 'react'

import type { SceneStatus } from '../api/types'
import { EmbedBar } from './EmbedBar'
import { GuideDialog } from './GuideDialog'
import { Header } from './Header'
import { LoadingOverlay } from './LoadingOverlay'
import { StatusChip } from './StatusChip'

/**
 * What both workbenches share: the layout flags, which panel is open, the
 * guide, and the workbench switch (null in embed). LabShell owns it, so an
 * open panel stays open across a switch of workbench.
 */
export interface ShellProps {
  embed: boolean
  compact: boolean
  mobile: boolean
  controlsOpen: boolean
  onControlsChange(open: boolean): void
  detailOpen: boolean
  onOpenDetail(): void
  onCloseDetail(): void
  detailOpenerRef: RefObject<HTMLButtonElement | null>
  guideOpen: boolean
  onOpenGuide(): void
  onCloseGuide(): void
  /**
   * The workbench switch, or null (embed). It sits in the header at >= 1181 px
   * and in the head of the control panel at <= 1180 px (spec §4.4).
   */
  switcher: ReactNode
}

export interface ShellOverlayProps {
  shell: ShellProps
  /** What the status chip reads. */
  status: SceneStatus
  /** The workbench's control panel (or its round button). */
  controls: ReactNode
  /** The 3D search pill; the 1D workbench has none. */
  search?: ReactNode
  /** The workbench's detail panel. */
  inspector: ReactNode
  timePill: ReactNode
  legend: ReactNode
  /** The loading card: only while there is no frame to keep. */
  loading: boolean
  loadingDetail?: string
  overlayRef?: Ref<HTMLDivElement>
}

/**
 * The glass chrome over the stage, in the order the shell always had:
 * header, status, controls, search, detail opener, detail panel, time pill,
 * legend, embed link, loading card, guide. Every direct child carries
 * `data-chrome` (App.test.tsx), and embed mode keeps only the status, the
 * time pill, the legend and the open-in-lab link.
 */
export function ShellOverlay({
  shell,
  status,
  controls,
  search = null,
  inspector,
  timePill,
  legend,
  loading,
  loadingDetail,
  overlayRef,
}: ShellOverlayProps) {
  const { embed } = shell
  return (
    <div className="qv-overlay" ref={overlayRef}>
      {embed ? null : <Header onOpenGuide={shell.onOpenGuide} />}
      <StatusChip status={status} />
      {embed ? null : controls}
      {embed ? null : search}
      {embed || shell.detailOpen ? null : (
        <button
          type="button"
          className="qv-detail-toggle qv-glass"
          data-chrome=""
          ref={shell.detailOpenerRef}
          aria-controls="science-inspector"
          aria-expanded={false}
          aria-label="打开科学详情"
          title="打开科学详情"
          onClick={shell.onOpenDetail}
        >
          <PanelRightOpen size={18} aria-hidden="true" />
          <span>科学详情</span>
        </button>
      )}
      {embed ? null : inspector}
      {timePill}
      {legend}
      {embed ? <EmbedBar /> : null}
      {/*
        Keyed to `loading` alone, deliberately: `refreshing` means a frame is
        still on screen and still true, and the status chip already says a
        newer one is on its way.
      */}
      <LoadingOverlay visible={loading} detail={loadingDetail} />
      {embed ? null : <GuideDialog open={shell.guideOpen} onClose={shell.onCloseGuide} />}
    </div>
  )
}
```

- [ ] **Step 4: Render the 3D chrome through it.** Replace the whole of `web/src/App.tsx` with the version below. Everything above `return (` is the current `LabShell` verbatim except the `PanelRightOpen`, `EmbedBar`, `GuideDialog`, `Header`, `LoadingOverlay`, `StatusChip` imports (now used by `ShellOverlay`) and the added `shell` object; the stage is unchanged; the overlay moves into `ShellOverlay`. If A/B/C left hunks in `App.tsx` (check `git log --oneline -- web/src/App.tsx` against `3e7524a`), carry them over and say so in the commit message.

```tsx
import { useCallback, useEffect, useRef, useState } from 'react'

import type { SceneStatus } from './api/types'
import { ControlPanel } from './components/ControlPanel'
import { ErrorBoundary, LabFailure } from './components/ErrorBoundary'
import { shouldAutoOpenGuide } from './components/GuideDialog'
import { Inspector } from './components/Inspector'
import { Legend } from './components/Legend'
import { OrbitalCanvas } from './components/OrbitalCanvas'
import { SearchPill } from './components/SearchPill'
import { ShellOverlay, type ShellProps } from './components/ShellOverlay'
import { TimePill } from './components/TimePill'
import { COMPACT_WORKSPACE_QUERY, MOBILE_QUERY, useMediaQuery } from './components/useMediaQuery'
import { WEBGL_UNAVAILABLE, WebGLGate } from './components/WebGLGate'
import { useCatalogs } from './state/catalogs'
import { isEmbedMode } from './state/urlState'
import { useSceneStore } from './state/useSceneStore'

/**
 * The lab: a full-bleed canvas layer and a pointer-transparent overlay of
 * glass panels. Every overlay child carries data-chrome, so hiding
 * [data-chrome] leaves exactly the one <canvas> (the visual suite relies on it).
 */
function LabShell() {
  const compact = useMediaQuery(COMPACT_WORKSPACE_QUERY)
  const mobile = useMediaQuery(MOBILE_QUERY)
  const [embed] = useState(() => isEmbedMode())
  const [status, setStatus] = useState<SceneStatus>({ loading: true })
  const [controlsOpen, setControlsOpen] = useState(() => !mobile)
  const [detailOpen, setDetailOpen] = useState(() => !compact)
  const [guideOpen, setGuideOpen] = useState(
    () => !embed && shouldAutoOpenGuide(window.location.hash),
  )
  // Why no scene is mounted at all (no WebGL, or the scene crashed), or null.
  // The canvas is the only source of status, so without this the shell would
  // wait for its first frame forever: a loading card over the notice, and a
  // time pill and colour key for a picture that does not exist.
  const [sceneFailure, setSceneFailure] = useState<string | null>(null)
  const bloom = useSceneStore((state) => state.bloom)
  const detailOpenerRef = useRef<HTMLButtonElement | null>(null)
  const restoreDetailFocus = useRef(false)
  const previousCompact = useRef(compact)
  const previousMobile = useRef(mobile)
  const handleStatus = useCallback((value: SceneStatus) => setStatus(value), [])
  const handleWebGLUnavailable = useCallback(() => setSceneFailure(WEBGL_UNAVAILABLE), [])
  const handleSceneCrash = useCallback(
    (error: Error) => setSceneFailure(`三维场景无法显示：${error.message}`),
    [],
  )
  const shownStatus: SceneStatus =
    sceneFailure === null ? status : { loading: false, error: sceneFailure }

  // One catalogue load per page, even for an embed that renders no controls:
  // the time pill needs the selected mixture's period and the planner its floors.
  // (The URL hash is bound once, before the first render, by main.tsx -- B11.)
  const { superpositions } = useCatalogs()

  useEffect(() => {
    // A permanent rail must not silently become a canvas-covering overlay when
    // the window narrows; leave the visible opener and wait for intent.
    const entered = compact && !previousCompact.current
    previousCompact.current = compact
    if (!entered) return
    restoreDetailFocus.current = false
    setDetailOpen(false)
  }, [compact])

  useEffect(() => {
    const entered = mobile && !previousMobile.current
    previousMobile.current = mobile
    if (!entered) return
    restoreDetailFocus.current = false
    setControlsOpen(false)
    setDetailOpen(false)
  }, [mobile])

  const openDetail = (): void => {
    restoreDetailFocus.current = false
    setDetailOpen(true)
    // Weather-Lab: the controls fold to their round button when details open on a narrow screen.
    if (compact || mobile) setControlsOpen(false)
  }

  const closeDetail = useCallback((): void => {
    restoreDetailFocus.current = true
    setDetailOpen(false)
  }, [])

  const changeControls = (open: boolean): void => {
    setControlsOpen(open)
    if (open && mobile) setDetailOpen(false)
  }

  useEffect(() => {
    if (detailOpen || !restoreDetailFocus.current) return
    restoreDetailFocus.current = false
    detailOpenerRef.current?.focus()
  }, [detailOpen])

  useEffect(() => {
    if (!detailOpen || guideOpen) return undefined
    const onKeyDown = (event: KeyboardEvent): void => {
      // An Escape some chrome already consumed (the search pill's combobox
      // closing itself, say) was that control's, not a request to close details.
      if (event.key !== 'Escape' || event.defaultPrevented) return
      event.preventDefault()
      closeDetail()
    }
    document.addEventListener('keydown', onKeyDown)
    return () => document.removeEventListener('keydown', onKeyDown)
  }, [closeDetail, detailOpen, guideOpen])

  const drawerOpen = mobile && (controlsOpen || detailOpen)
  const shell: ShellProps = {
    embed,
    compact,
    mobile,
    controlsOpen,
    onControlsChange: changeControls,
    detailOpen,
    onOpenDetail: openDetail,
    onCloseDetail: closeDetail,
    detailOpenerRef,
    guideOpen,
    onOpenGuide: () => setGuideOpen(true),
    onCloseGuide: () => setGuideOpen(false),
    switcher: null,
  }

  return (
    <div
      className="qv-app"
      data-embed={embed ? 'true' : undefined}
      data-drawer-open={drawerOpen ? 'true' : 'false'}
    >
      <div className="qv-stage">
        <ErrorBoundary
          onError={handleSceneCrash}
          fallback={(error, reset) => (
            <LabFailure
              title="三维场景无法显示"
              error={error}
              onRetry={() => {
                setSceneFailure(null)
                setStatus({ loading: true })
                reset()
              }}
            />
          )}
        >
          <WebGLGate embed={embed} onUnavailable={handleWebGLUnavailable}>
            <OrbitalCanvas onStatus={handleStatus} />
          </WebGLGate>
        </ErrorBoundary>
      </div>
      <ShellOverlay
        shell={shell}
        status={shownStatus}
        controls={<ControlPanel open={controlsOpen} onOpenChange={changeControls} />}
        search={<SearchPill />}
        inspector={
          <Inspector status={shownStatus} open={detailOpen} onClose={closeDetail} mixtures={superpositions} />
        }
        timePill={sceneFailure === null ? <TimePill status={status} /> : null}
        legend={
          sceneFailure === null ? (
            <Legend status={status} bloom={bloom} defaultExpanded={!embed && !mobile} />
          ) : null
        }
        loading={sceneFailure === null && status.loading}
      />
    </div>
  )
}

export default function App() {
  return (
    <ErrorBoundary fallback={(error) => <LabFailure title="实验室遇到错误" error={error} />}>
      <LabShell />
    </ErrorBoundary>
  )
}
```

- [ ] **Step 5: Run the shell specs.**

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm exec --no -- vitest run src/App.test.tsx src/components/LoadingOverlay.test.tsx`
Expected: PASS — `Tests  20 passed (20)` (17 + 3), with `App.test.tsx` unedited.

- [ ] **Step 6: Register the module.** In `web/coverage-scope.json`, insert `"src/components/ShellOverlay.tsx",` into both lists right after `"src/components/SearchPill.tsx",` (before `StatusChip.tsx`). Run the sort check from D2 Step 7.

- [ ] **Step 7: Full web gates, then commit.**

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm run test && npm run typecheck`
Expected: both exit 0; `App.tsx` and `ShellOverlay.tsx` measured 100% (App.test.tsx covers both).

```bash
cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d && git add web/src/components/ShellOverlay.tsx web/src/App.tsx web/src/components/LoadingOverlay.tsx web/src/components/LoadingOverlay.test.tsx web/coverage-scope.json && git commit -m "refactor(web): one glass overlay both workbenches render" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

### Task D12: The one-dimensional workbench (`Lab1dWorkbench`)

Complexity: judgment

**Files:**
- Create: `web/src/components/Lab1dWorkbench.tsx`
- Create (test): `web/src/components/Lab1dWorkbench.test.tsx`
- Modify: `web/coverage-scope.json` (one entry in both lists)

**Interfaces:**
- Consumes: D11 `ShellOverlay`, `ShellProps`; D8 `useLab1dAsset`, `lab1dSceneStatus`, `lab1dStageStatus`; D10 `useLab1dClock`; D9 `useStageInsets`; D6 `useLab1dCatalog`, `useLab1dStore`, `toggledOverlays`, `Lab1dSelection`; D7 `isLab1dLinkPending`; D4 `experimentOptions`, `parameterControls`; `staticCatalogSpec()`; `ErrorBoundary`, `LabFailure`; Part C `Lab1dStage`, `Lab1dTimePill`, `Lab1dLegend`, `Lab1dInspectorView`, `Lab1dControlsView`, `Lab1dModel`, `LevelModel` (props per "Part C props this plan assumes").
- Produces:
  - `Lab1dWorkbench({ shell }: { shell: ShellProps })` — returns a fragment: `<div className="qv-stage">` with the 1D stage inside its own `ErrorBoundary` (「一维舞台无法显示」, retry remounts the stage only), and a `ShellOverlay` with: the 1D control panel (D's `aside.qv-controls` frame, head `控制` + `shell.switcher` when `shell.compact` + collapse; `button.qv-controls-fab` 调节 when folded; Part C's controls view in the body), no search, the 1D detail panel (`aside#science-inspector.inspector-panel[.is-open]`, D's head with title and close, Escape inside closes, Part C's tabs inside), `Lab1dTimePill` (`compact` in embed), `Lab1dLegend` (`defaultExpanded` = not embed and not mobile), the loading card with `LAB1D_LOADING_DETAIL` only while there is no model to keep.
  - Opens the first catalogue experiment when none is chosen and no link is pending; brings a `level` beyond the payload's levels back to the highest one.
  - Status precedence for the chip: stage crash → catalogue failure (`一维实验目录无法加载：…`) → `lab1dSceneStatus(asset)`.
  - `LAB1D_SUMMARY_TABLE_ID = 'lab1d-summary-table'` (the stage's `describedBy`, the id of the 图表 tab's summary table); `LAB1D_LOADING_DETAIL = '求解或读取载荷 · 校验 · SVG 绘制'`.
  - This is the only D module that calls Part C components.

- [ ] **Step 1: Reconcile with Part C's real props (read-only, then decide).** Open `Lab1dControlsView.tsx`, `Lab1dInspectorView.tsx`, `Lab1dLegend.tsx`, `Lab1dStage.tsx`, `Lab1dTimePill.tsx` and `model.ts` (`ExperimentOption`, `ParameterControl`) under `web/src/components/lab1d/` and compare each props type with "Part C props this plan assumes". Where C's name or shape differs, change only the JSX in Step 4 and the matching probe expectation in Step 2 (for example `onOverlay(id, on)` ↔ `onOverlays(list)`: pass `(list) => store.setOverlays(orderedOverlays(entry, list))`). Where C's `Lab1dControlsView` or `Lab1dInspectorView` already renders its own `aside` frame, drop D's frame in Step 4 and pass `open`/`onClose`/`onCollapse` through instead. List every difference in the commit message. Never edit a Part C file.

- [ ] **Step 2: Write the failing test** `web/src/components/Lab1dWorkbench.test.tsx` (every Part C component is a probe that records its props; the test is about the wiring):

```tsx
/** @vitest-environment jsdom */
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { act, createElement } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { toLab1dModel } from '../api/lab1dAdapter'
import { parseOneDCatalog, parseOneDEvolutionPayload, parseOneDStationaryPayload } from '../api/lab1dContract'
import type { OneDExperiment } from '../api/types'
import { LAB1D_INITIAL_SELECTION, selectionFor, useLab1dStore } from '../state/useLab1dStore'
import { mount, type MountedTree } from '../test/mount'
import type { Lab1dModel } from './lab1d/model'
import type { ShellProps } from './ShellOverlay'
import type { Lab1dAssetState } from './useLab1dAsset'
import type { Lab1dClockControls } from './useLab1dClock'

/**
 * The workbench wires Part C's components; what is under test is the wiring,
 * so each C component is a probe that records the props it was given.
 */
const probe = vi.hoisted(() => ({
  props: {} as Record<string, Record<string, unknown>>,
  crash: false,
  asset: null as unknown as Lab1dAssetState,
  catalog: { experiments: null, status: 'loading', error: null } as {
    experiments: readonly unknown[] | null
    status: string
    error: string | null
  },
  pending: false,
  clock: null as unknown as Lab1dClockControls,
}))

vi.mock('./lab1d/Lab1dStage', async () => {
  const { createElement: element } = await import('react')
  return {
    Lab1dStage: (props: Record<string, unknown>) => {
      probe.props.stage = props
      if (probe.crash) throw new Error('path exploded')
      const model = props.model as { identity: string } | null
      return element(
        'div',
        {
          className: 'qv-lab1d-stage',
          'data-lab1d-stage': '',
          'data-view': props.view,
          'data-scene-ready': props.status === 'ready' && model !== null ? model.identity : '',
        },
        element('svg', { role: 'img' }),
      )
    },
  }
})
vi.mock('./lab1d/Lab1dTimePill', async () => {
  const { createElement: element } = await import('react')
  return {
    Lab1dTimePill: (props: Record<string, unknown>) => {
      probe.props.timePill = props
      return element('section', { className: 'qv-time-pill qv-glass', 'data-chrome': '', 'data-compact': String(props.compact) })
    },
  }
})
vi.mock('./lab1d/Lab1dLegend', async () => {
  const { createElement: element } = await import('react')
  return {
    Lab1dLegend: (props: Record<string, unknown>) => {
      probe.props.legend = props
      return element('aside', { className: 'legend qv-glass', 'data-chrome': '', 'data-expanded': String(props.defaultExpanded) })
    },
  }
})
vi.mock('./lab1d/Lab1dInspectorView', async () => {
  const { createElement: element } = await import('react')
  return {
    Lab1dInspectorView: (props: Record<string, unknown>) => {
      probe.props.inspector = props
      return element('div', { 'data-mock-inspector-view': '' })
    },
  }
})
vi.mock('./lab1d/Lab1dControlsView', async () => {
  const { createElement: element } = await import('react')
  return {
    Lab1dControlsView: (props: Record<string, unknown>) => {
      probe.props.controls = props
      return element('div', { 'data-mock-controls-view': '' })
    },
  }
})
vi.mock('./useLab1dAsset', async (importOriginal) => ({
  ...(await importOriginal<typeof import('./useLab1dAsset')>()),
  useLab1dAsset: () => probe.asset,
}))
vi.mock('./useLab1dClock', () => ({ useLab1dClock: () => probe.clock }))
vi.mock('../state/lab1dCatalog', () => ({ useLab1dCatalog: () => probe.catalog }))
vi.mock('../state/urlState', async (importOriginal) => ({
  ...(await importOriginal<typeof import('../state/urlState')>()),
  isLab1dLinkPending: () => probe.pending,
}))

import { LAB1D_LOADING_DETAIL, LAB1D_SUMMARY_TABLE_ID, Lab1dWorkbench } from './Lab1dWorkbench'

const visual = (name: string): unknown =>
  JSON.parse(readFileSync(resolve(process.cwd(), '..', 'tests', 'fixtures', 'visual', name), 'utf-8'))
const CATALOG = parseOneDCatalog(visual('catalog-one-d.json'))
const experiment = (id: string): OneDExperiment => CATALOG.find((entry) => entry.id === id) as OneDExperiment
const WELL_KEY = '/api/one-d/stationary?exp=infinite-well&width=2&dx=0.25'
const WELL_MODEL: Lab1dModel = toLab1dModel(parseOneDStationaryPayload(visual('one-d-infinite-well-dx0.25.json')), WELL_KEY, '预计算')
const WELL_LEVELS = WELL_MODEL.kind === 'stationary' ? WELL_MODEL.levels : []
const PACKET_MODEL: Lab1dModel = toLab1dModel(
  parseOneDEvolutionPayload(visual('one-d-free-packet-small.json')),
  '/api/one-d/evolution?exp=free-packet&k=2&dx=0.4',
  '预计算',
)

function shellProps(patch: Partial<ShellProps> = {}): ShellProps {
  return {
    embed: false,
    compact: false,
    mobile: false,
    controlsOpen: true,
    onControlsChange: vi.fn(),
    detailOpen: true,
    onOpenDetail: vi.fn(),
    onCloseDetail: vi.fn(),
    detailOpenerRef: { current: null },
    guideOpen: false,
    onOpenGuide: vi.fn(),
    onCloseGuide: vi.fn(),
    switcher: null,
    ...patch,
  }
}

const q = <T extends Element = HTMLElement>(tree: MountedTree, selector: string): T | null =>
  tree.container.querySelector<T>(selector)

async function interact(body: () => void): Promise<void> {
  const scope = globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }
  scope.IS_REACT_ACT_ENVIRONMENT = true
  try {
    await act(async () => body())
  } finally {
    delete scope.IS_REACT_ACT_ENVIRONMENT
  }
}

const ready = (model: Lab1dModel): Lab1dAssetState => ({
  model,
  references: ['griffiths2018qm'],
  status: 'ready',
  error: null,
  identity: model.identity,
})

let tree: MountedTree | null = null
const render = async (shell: ShellProps = shellProps()): Promise<MountedTree> => {
  tree = await mount(createElement(Lab1dWorkbench, { shell }))
  return tree
}

beforeEach(() => {
  probe.props = {}
  probe.crash = false
  probe.pending = false
  probe.catalog = { experiments: CATALOG, status: 'ready', error: null }
  probe.asset = ready(WELL_MODEL)
  probe.clock = {
    frame: 0,
    playing: false,
    speed: 1,
    onFrame: vi.fn(),
    onPlay: vi.fn(),
    onPause: vi.fn(),
    onReplay: vi.fn(),
    onSpeed: vi.fn(),
  }
  useLab1dStore.setState({ ...LAB1D_INITIAL_SELECTION, ...selectionFor(experiment('infinite-well')) })
})

afterEach(async () => {
  await tree?.unmount()
  tree = null
  vi.restoreAllMocks()
})

describe('Lab1dWorkbench: the stage', () => {
  it('draws an SVG stage on the stage layer: no canvas, no chrome, ready for the model it was asked for', async () => {
    const view = await render()
    const stage = q(view, '.qv-stage [data-lab1d-stage]')
    expect(stage?.getAttribute('data-scene-ready')).toBe(WELL_KEY)
    expect(view.container.querySelectorAll('canvas')).toHaveLength(0)
    expect(q(view, '.qv-stage')?.hasAttribute('data-chrome')).toBe(false)
    expect(q(view, '.qv-stage [data-chrome]')).toBeNull()
    for (const child of Array.from(q(view, '.qv-overlay')?.children ?? [])) {
      expect(child.hasAttribute('data-chrome'), child.outerHTML.slice(0, 60)).toBe(true)
    }
    expect(probe.props.stage).toMatchObject({
      model: WELL_MODEL,
      view: 'levels',
      overlays: [],
      level: 0,
      frame: 0,
      status: 'ready',
      describedBy: LAB1D_SUMMARY_TABLE_ID,
    })
    expect(probe.props.stage.insets).toEqual({ top: 16, right: 16, bottom: 16, left: 16 })
  })

  it('selects a level from the stage through the store', async () => {
    await render()
    await interact(() => (probe.props.stage.onSelectLevel as (level: number) => void)(4))
    expect(useLab1dStore.getState().level).toBe(4)
  })

  it('brings a level the payload lacks back to its highest one', async () => {
    useLab1dStore.setState({ level: 11 })
    await render()
    expect(useLab1dStore.getState().level).toBe(WELL_LEVELS.length - 1)
  })

  it('contains a crashed stage, says so in the status, and retries only the stage', async () => {
    vi.spyOn(console, 'error').mockImplementation(() => undefined)
    probe.crash = true
    const view = await render()
    expect(q(view, '.qv-stage [role="alert"]')?.textContent).toContain('一维舞台无法显示')
    expect(q(view, '[data-status]')?.getAttribute('data-status')).toBe('error')
    expect(q(view, '[data-status]')?.textContent).toContain('path exploded')
    probe.crash = false
    await interact(() => q<HTMLButtonElement>(view, '.qv-stage [role="alert"] button')?.click())
    expect(q(view, '.qv-stage [data-lab1d-stage]')).not.toBeNull()
    expect(q(view, '[data-status]')?.getAttribute('data-status')).toBe('ready')
  })
})

describe('Lab1dWorkbench: choosing what to show', () => {
  it('opens the first experiment once the catalogue is here, unless a link is choosing one', async () => {
    useLab1dStore.setState(LAB1D_INITIAL_SELECTION)
    probe.pending = true
    probe.asset = { model: null, references: [], status: 'idle', error: null, identity: null }
    const waiting = await render()
    expect(useLab1dStore.getState().experimentId).toBeNull()
    expect(q(waiting, '.qv-controls .qv-empty')?.textContent).toBe('正在载入一维实验目录…')
    await waiting.unmount()
    tree = null

    probe.pending = false
    await render()
    expect(useLab1dStore.getState().experimentId).toBe(CATALOG[0].id)
  })

  it('hands the controls view the catalogue, the parameter stops and the selection, and applies its choices', async () => {
    const view = await render()
    const controls = probe.props.controls
    expect(controls.experiments).toHaveLength(CATALOG.length)
    expect(controls.selection).toEqual({ experimentId: 'infinite-well', view: 'levels', overlays: [], level: 0 })
    expect((controls.parameters as { id: string }[]).map((control) => control.id)).toEqual(['width', 'dx'])
    expect(controls.views).toEqual(experiment('infinite-well').views)
    expect(controls.overlays).toEqual(experiment('infinite-well').overlays)
    expect(controls.levels).toBe(WELL_LEVELS)
    expect(controls.staticMode).toBe(false)
    expect(controls.notice).toBeNull()
    expect(q(view, '.qv-controls .qv-panel-switch')).toBeNull()

    const call = (name: string, ...args: unknown[]): void => (probe.props.controls[name] as (...values: unknown[]) => void)(...args)
    await interact(() => call('onParameter', 'dx', 0.125))
    expect(useLab1dStore.getState().values.dx).toBe(0.125)
    await interact(() => call('onView', 'state'))
    expect(useLab1dStore.getState().view).toBe('state')
    await interact(() => call('onOverlay', 'grid', true))
    await interact(() => call('onOverlay', 'ref', true))
    expect(useLab1dStore.getState().overlays).toEqual(experiment('infinite-well').overlays.filter((id) => id === 'ref' || id === 'grid'))
    await interact(() => call('onLevel', 2))
    expect(useLab1dStore.getState().level).toBe(2)
    await interact(() => call('onExperiment', 'nope'))
    expect(useLab1dStore.getState().experimentId).toBe('infinite-well')
    await interact(() => call('onExperiment', 'barrier'))
    expect(useLab1dStore.getState()).toMatchObject({ experimentId: 'barrier', view: experiment('barrier').default_view })
  })

  it('says why a static combination is missing, in the status chip and to the controls', async () => {
    const reason = '静态教材版未预计算这一组合。本地运行 quviz serve 可实时计算任意参数。最近的预计算组合：阱宽 L = 2 bohr。'
    probe.asset = { model: null, references: [], status: 'unavailable', error: reason, identity: null }
    const view = await render()
    expect(probe.props.controls.notice).toBe(reason)
    expect(q(view, '[data-status]')?.getAttribute('data-status')).toBe('unavailable')
    expect(q(view, '[data-status]')?.textContent).toContain(`一维实验暂不可用 · ${reason}`)
    expect(probe.props.stage.status).toBe('error')
    expect(q(view, '.loading-overlay')).toBeNull()
  })

  it('reports a catalogue that cannot load, and draws no loading card over it', async () => {
    probe.catalog = { experiments: null, status: 'error', error: 'offline' }
    probe.asset = { model: null, references: [], status: 'idle', error: null, identity: null }
    const view = await render()
    expect(q(view, '[data-status]')?.textContent).toContain('一维实验目录无法加载：offline')
    expect(q(view, '.qv-controls .qv-empty')?.textContent).toBe('一维实验目录无法加载：offline')
    expect(q(view, '.loading-overlay')).toBeNull()
  })

  it('shows the loading card only while there is nothing to draw, with its own words', async () => {
    probe.asset = { model: null, references: [], status: 'loading', error: null, identity: WELL_KEY }
    const first = await render()
    expect(q(first, '.loading-overlay')?.textContent).toContain(LAB1D_LOADING_DETAIL)
    expect(q(first, '[data-status]')?.getAttribute('data-status')).toBe('loading')
    await first.unmount()
    tree = null
    probe.asset = { ...ready(WELL_MODEL), status: 'loading', identity: 'another' }
    const kept = await render()
    expect(q(kept, '.loading-overlay')).toBeNull()
    expect(q(kept, '[data-status]')?.getAttribute('data-status')).toBe('refreshing')
    expect(probe.props.stage.status).toBe('loading')
  })
})

describe('Lab1dWorkbench: the chrome', () => {
  it('folds the controls to the round button, which asks to open them', async () => {
    const shell = shellProps({ controlsOpen: false })
    const view = await render(shell)
    await interact(() => q<HTMLButtonElement>(view, 'button.qv-controls-fab')?.click())
    expect(shell.onControlsChange).toHaveBeenCalledWith(true)
  })

  it('keeps the workbench switch out of the panel head on a wide screen', async () => {
    const view = await render(shellProps({ switcher: createElement('span', { 'data-switch-probe': '' }) }))
    expect(q(view, '.qv-controls [data-switch-probe]')).toBeNull()
  })

  it('collapses the open controls, and puts the workbench switch in their head on a compact screen', async () => {
    const shell = shellProps({ compact: true, switcher: createElement('span', { 'data-switch-probe': '' }) })
    const view = await render(shell)
    expect(q(view, '.qv-controls-head .qv-panel-switch [data-switch-probe]')).not.toBeNull()
    await interact(() => q<HTMLButtonElement>(view, '[data-action="collapse-controls"]')?.click())
    expect(shell.onControlsChange).toHaveBeenCalledWith(false)
  })

  it('frames the detail tabs in the shared panel, closed by its button and by Escape inside it', async () => {
    const shell = shellProps()
    const view = await render(shell)
    const panel = q(view, 'aside#science-inspector')
    expect(panel?.classList.contains('is-open')).toBe(true)
    expect(panel?.querySelector('h2')?.textContent).toBe(WELL_MODEL.title)
    expect(panel?.querySelector('.qv-detail-sub')?.textContent).toBe('一维定态')
    expect(probe.props.inspector).toMatchObject({
      model: WELL_MODEL,
      view: 'levels',
      level: 0,
      frame: 0,
      references: ['griffiths2018qm'],
      describedBy: LAB1D_SUMMARY_TABLE_ID,
    })
    await interact(() => q<HTMLButtonElement>(view, '.inspector-close')?.click())
    await interact(() => {
      panel?.dispatchEvent(new KeyboardEvent('keydown', { key: 'Tab', bubbles: true }))
      panel?.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true, cancelable: true }))
    })
    expect(shell.onCloseDetail).toHaveBeenCalledTimes(2)
  })

  it('titles a closed panel by what it is waiting for', async () => {
    probe.asset = { model: null, references: [], status: 'loading', error: null, identity: null }
    const view = await render(shellProps({ detailOpen: false }))
    expect(q(view, 'aside#science-inspector')?.classList.contains('is-open')).toBe(false)
    expect(q(view, 'aside#science-inspector h2')?.textContent).toBe('计算中…')
    expect(q(view, 'aside#science-inspector .qv-detail-sub')?.textContent).toBe('等待已验证的一维载荷')
    expect(q(view, '.qv-detail-toggle')).not.toBeNull()
  })

  it('drives the finite time pill from the clock, and the legend from the view', async () => {
    probe.asset = ready(PACKET_MODEL)
    useLab1dStore.setState(selectionFor(experiment('free-packet')))
    const view = await render()
    expect(probe.props.timePill).toMatchObject({ model: PACKET_MODEL, frame: 0, playing: false, speed: 1, compact: false })
    for (const name of ['onFrame', 'onPlay', 'onPause', 'onReplay', 'onSpeed'] as const) {
      expect(probe.props.timePill[name]).toBe(probe.clock[name])
    }
    expect(probe.props.legend).toMatchObject({ model: PACKET_MODEL, view: 'density', overlays: [], defaultExpanded: true })
    expect(q(view, '.qv-detail-sub')?.textContent).toBe('一维演化')
    const empty = shellProps({ detailOpen: false })
    probe.asset = { model: null, references: [], status: 'idle', error: null, identity: null }
    await view.update(createElement(Lab1dWorkbench, { shell: empty }))
    expect(q(view, 'aside#science-inspector h2')?.textContent).toBe('计算中…')
    probe.asset = { model: null, references: [], status: 'error', error: 'boom', identity: null }
    await view.update(createElement(Lab1dWorkbench, { shell: empty }))
    expect(q(view, 'aside#science-inspector h2')?.textContent).toBe('暂无资产')
  })

  it('embeds only the stage, the status, a compact time pill, a folded legend and the open-in-lab link', async () => {
    const view = await render(shellProps({ embed: true }))
    expect(q(view, 'header.qv-header')).toBeNull()
    expect(q(view, '.qv-controls')).toBeNull()
    expect(q(view, '.qv-controls-fab')).toBeNull()
    expect(q(view, 'aside#science-inspector')).toBeNull()
    expect(q(view, '.qv-detail-toggle')).toBeNull()
    expect(q(view, '[role="dialog"]')).toBeNull()
    expect(q(view, '.qv-stage svg')).not.toBeNull()
    expect(q(view, '[data-status]')).not.toBeNull()
    expect(q(view, '.qv-time-pill')?.getAttribute('data-compact')).toBe('true')
    expect(q(view, '.legend')?.getAttribute('data-expanded')).toBe('false')
    expect(q(view, 'a.qv-embed-open')?.textContent).toBe('在实验室中打开')
    expect(view.container.querySelectorAll('canvas')).toHaveLength(0)
  })

  it('folds the legend on a phone as well', async () => {
    await render(shellProps({ mobile: true }))
    expect(probe.props.legend.defaultExpanded).toBe(false)
  })
})
```

- [ ] **Step 3: Run it and watch it fail.**

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm exec --no -- vitest run src/components/Lab1dWorkbench.test.tsx`
Expected: FAIL — `Failed to resolve import "./Lab1dWorkbench"`.

- [ ] **Step 4: Write `web/src/components/Lab1dWorkbench.tsx`:**

```tsx
import { SlidersHorizontal, X } from 'lucide-react'
import { useEffect, useState, type ReactNode } from 'react'

import { staticCatalogSpec } from '../api/capability'
import { experimentOptions, parameterControls } from '../api/lab1dCapability'
import type { OneDExperiment, SceneStatus } from '../api/types'
import { useLab1dCatalog } from '../state/lab1dCatalog'
import { isLab1dLinkPending } from '../state/urlState'
import { toggledOverlays, useLab1dStore, type Lab1dSelection } from '../state/useLab1dStore'
import { ErrorBoundary, LabFailure } from './ErrorBoundary'
import { Lab1dControlsView } from './lab1d/Lab1dControlsView'
import { Lab1dInspectorView } from './lab1d/Lab1dInspectorView'
import { Lab1dLegend } from './lab1d/Lab1dLegend'
import { Lab1dStage } from './lab1d/Lab1dStage'
import { Lab1dTimePill } from './lab1d/Lab1dTimePill'
import type { Lab1dModel, LevelModel } from './lab1d/model'
import { useStageInsets } from './lab1dLayout'
import { ShellOverlay, type ShellProps } from './ShellOverlay'
import { lab1dSceneStatus, lab1dStageStatus, useLab1dAsset } from './useLab1dAsset'
import { useLab1dClock } from './useLab1dClock'

/** The id of the 图表 tab's summary table, which the stage svg is described by (spec §4.4). */
export const LAB1D_SUMMARY_TABLE_ID = 'lab1d-summary-table'
/** The loading card's second line on this workbench: nothing here is uploaded to a GPU. */
export const LAB1D_LOADING_DETAIL = '求解或读取载荷 · 校验 · SVG 绘制'

/** The 1D control panel: the same glass frame as the 3D one, around Part C's controls view. */
function Lab1dControlPanel({
  shell,
  catalog,
  catalogError,
  entry,
  selection,
  staticMode,
  notice,
  levels,
  switcher,
}: {
  shell: ShellProps
  catalog: readonly OneDExperiment[] | null
  catalogError: string | null
  entry: OneDExperiment | null
  selection: Lab1dSelection
  staticMode: boolean
  notice: string | null
  levels: readonly LevelModel[] | undefined
  switcher: ReactNode
}) {
  if (!shell.controlsOpen) {
    return (
      <button
        type="button"
        className="qv-controls-fab qv-glass"
        data-chrome=""
        data-action="open-controls"
        aria-label="调节"
        title="展开控制面板"
        onClick={() => shell.onControlsChange(true)}
      >
        <SlidersHorizontal size={22} aria-hidden="true" />
      </button>
    )
  }
  const store = useLab1dStore.getState()
  return (
    <aside className="qv-controls qv-glass" data-chrome="" aria-label="控制面板">
      <div className="qv-controls-head">
        <h2>控制</h2>
        {switcher === null ? null : <div className="qv-panel-switch">{switcher}</div>}
        <button
          type="button"
          className="qv-icon-button"
          data-action="collapse-controls"
          aria-label="收起控制面板"
          title="收起为“调节”按钮"
          onClick={() => shell.onControlsChange(false)}
        >
          <X size={18} aria-hidden="true" />
        </button>
      </div>
      <div className="qv-controls-body">
        {catalog === null || entry === null ? (
          <p className="qv-empty">{catalogError === null ? '正在载入一维实验目录…' : `一维实验目录无法加载：${catalogError}`}</p>
        ) : (
          <Lab1dControlsView
            experiments={experimentOptions(catalog)}
            selection={{
              experimentId: entry.id,
              view: selection.view,
              overlays: selection.overlays,
              level: selection.level,
            }}
            parameters={parameterControls(entry, selection.values, staticMode)}
            views={entry.views}
            overlays={entry.overlays}
            levels={levels}
            staticMode={staticMode}
            notice={notice}
            onExperiment={(id) => {
              const next = catalog.find((candidate) => candidate.id === id)
              if (next !== undefined) store.selectExperiment(next)
            }}
            onParameter={(id, value) => store.setValue(id, value)}
            onView={(view) => store.setView(view)}
            onOverlay={(id, on) => store.setOverlays(toggledOverlays(entry, selection.overlays, id, on))}
            onLevel={(level) => store.setLevel(level)}
          />
        )}
      </div>
    </aside>
  )
}

/** The 1D detail panel: the Inspector's glass frame and head, around Part C's tabs. */
function Lab1dInspector({
  shell,
  model,
  selection,
  frame,
  references,
  waiting,
}: {
  shell: ShellProps
  model: Lab1dModel | null
  selection: Lab1dSelection
  frame: number
  references: readonly string[]
  waiting: boolean
}) {
  const visible = shell.detailOpen
  return (
    <aside
      id="science-inspector"
      className={`inspector-panel qv-glass${visible ? ' is-open' : ''}`}
      aria-label="科学详情"
      aria-hidden={!visible}
      inert={!visible}
      data-chrome=""
      onKeyDown={(event) => {
        if (event.key !== 'Escape') return
        event.preventDefault()
        event.stopPropagation()
        shell.onCloseDetail()
      }}
    >
      <div className="qv-detail-head">
        <div className="qv-detail-title">
          <h2>{model?.title ?? (waiting ? '计算中…' : '暂无资产')}</h2>
          <p className="qv-detail-sub">
            {model === null ? '等待已验证的一维载荷' : model.kind === 'stationary' ? '一维定态' : '一维演化'}
          </p>
        </div>
        <button
          type="button"
          className="inspector-close qv-icon-button"
          onClick={shell.onCloseDetail}
          aria-label="关闭科学详情"
          title="关闭科学详情"
        >
          <X size={17} aria-hidden="true" />
        </button>
      </div>
      <Lab1dInspectorView
        model={model}
        view={selection.view}
        level={selection.level}
        frame={frame}
        references={references}
        describedBy={LAB1D_SUMMARY_TABLE_ID}
      />
    </aside>
  )
}

/**
 * The one-dimensional workbench (spec §4.4, D15–D17): an SVG stage in
 * `.qv-stage` -- no WebGL, no `<canvas>` -- and its glass chrome. None of the
 * 3D stage, time pill, legend, search or catalogues is mounted here; the only
 * requests are the 1D catalogue and the payload on screen.
 */
export function Lab1dWorkbench({ shell }: { shell: ShellProps }) {
  const catalog = useLab1dCatalog()
  const selection = useLab1dStore()
  const experiments = catalog.experiments
  const entry = experiments?.find((candidate) => candidate.id === selection.experimentId) ?? null
  const staticMode = staticCatalogSpec() !== null
  const asset = useLab1dAsset(entry, selection.values)
  const model = asset.model
  const clock = useLab1dClock(model?.kind === 'evolution' ? model.times.length : 1)
  const [overlay, setOverlay] = useState<HTMLDivElement | null>(null)
  const [stageCrash, setStageCrash] = useState<string | null>(null)
  const insets = useStageInsets(
    overlay,
    shell.mobile ? 12 : 16,
    `${shell.controlsOpen}|${shell.detailOpen}|${shell.embed}|${shell.compact}|${shell.mobile}|${model?.kind ?? ''}`,
  )

  // No link is choosing an experiment: open the first one of the catalogue.
  useEffect(() => {
    if (experiments === null || experiments.length === 0) return
    if (selection.experimentId !== null || isLab1dLinkPending()) return
    useLab1dStore.getState().selectExperiment(experiments[0])
  }, [experiments, selection.experimentId])

  // A level the payload does not have (a coarser grid has fewer states) becomes its highest.
  useEffect(() => {
    if (model?.kind !== 'stationary' || model.levels.length === 0) return
    if (selection.level >= model.levels.length) useLab1dStore.getState().setLevel(model.levels.length - 1)
  }, [model, selection.level])

  const status: SceneStatus =
    stageCrash !== null
      ? { loading: false, error: stageCrash }
      : catalog.status === 'error'
        ? { loading: false, error: `一维实验目录无法加载：${catalog.error ?? ''}` }
        : lab1dSceneStatus(asset)

  return (
    <>
      <div className="qv-stage">
        <ErrorBoundary
          onError={(error) => setStageCrash(`一维舞台无法显示：${error.message}`)}
          fallback={(error, reset) => (
            <LabFailure
              title="一维舞台无法显示"
              error={error}
              onRetry={() => {
                setStageCrash(null)
                reset()
              }}
            />
          )}
        >
          <Lab1dStage
            model={model}
            view={selection.view}
            overlays={selection.overlays}
            level={selection.level}
            frame={clock.frame}
            insets={insets}
            onSelectLevel={(level) => useLab1dStore.getState().setLevel(level)}
            status={lab1dStageStatus(asset)}
            describedBy={LAB1D_SUMMARY_TABLE_ID}
          />
        </ErrorBoundary>
      </div>
      <ShellOverlay
        shell={shell}
        overlayRef={setOverlay}
        status={status}
        controls={
          <Lab1dControlPanel
            shell={shell}
            catalog={experiments}
            catalogError={catalog.status === 'error' ? catalog.error : null}
            entry={entry}
            selection={selection}
            staticMode={staticMode}
            notice={asset.status === 'unavailable' ? asset.error : null}
            levels={model?.kind === 'stationary' ? model.levels : undefined}
            switcher={shell.compact ? shell.switcher : null}
          />
        }
        inspector={
          <Lab1dInspector
            shell={shell}
            model={model}
            selection={selection}
            frame={clock.frame}
            references={asset.references}
            waiting={asset.status === 'loading' || asset.status === 'idle'}
          />
        }
        timePill={
          <Lab1dTimePill
            model={model}
            frame={clock.frame}
            playing={clock.playing}
            speed={clock.speed}
            compact={shell.embed}
            onFrame={clock.onFrame}
            onPlay={clock.onPlay}
            onPause={clock.onPause}
            onReplay={clock.onReplay}
            onSpeed={clock.onSpeed}
          />
        }
        legend={
          <Lab1dLegend
            model={model}
            view={selection.view}
            overlays={selection.overlays}
            defaultExpanded={!shell.embed && !shell.mobile}
          />
        }
        loading={stageCrash === null && catalog.status !== 'error' && model === null && (asset.status === 'loading' || asset.status === 'idle')}
        loadingDetail={LAB1D_LOADING_DETAIL}
      />
    </>
  )
}
```

- [ ] **Step 5: Run the test.**

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm exec --no -- vitest run src/components/Lab1dWorkbench.test.tsx`
Expected: PASS — `Tests  17 passed (17)`.

- [ ] **Step 6: Register the module.** In `web/coverage-scope.json`, insert `"src/components/Lab1dWorkbench.tsx",` into both lists right after `"src/components/Inspector.tsx",` (before `Legend.tsx`: `La` < `Le`). Run the sort check from D2 Step 7.

- [ ] **Step 7: Full web gates, then commit.**

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm run test && npm run typecheck`
Expected: both exit 0 (the prototype measured 100/98.75/100/100).

```bash
cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d && git add web/src/components/Lab1dWorkbench.tsx web/src/components/Lab1dWorkbench.test.tsx web/coverage-scope.json && git commit -m "feat(web): the one-dimensional workbench: SVG stage, controls, details, finite clock, legend" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

### Task D13: The shell branch — one workbench at a time, `sceneFailure` 3D-only, 「改看一维实验室」

Complexity: judgment

**Files:**
- Modify: `web/src/App.tsx` (whole file below)
- Test: `web/src/App.test.tsx` (imports; hoisted probes and mocks; `beforeEach`; a new `describe`)
- Modify: `web/src/components/WebGLGate.tsx`, `web/src/components/WebGLGate.test.tsx`

**Interfaces:**
- Consumes: D12 `Lab1dWorkbench`; D11 `ShellOverlay`, `ShellProps`; D6 `useWorkbenchStore`; D6 `useLab1dStore`/`LAB1D_INITIAL_SELECTION` and D8 `Lab1dAssetState` (tests).
- Produces:
  - `App.tsx`: `LabShell` owns the shared shell state and reads `useWorkbenchStore`; it renders `Lab1dWorkbench` for `'lab1d'` and `HydrogenWorkbench` (local: the 3D stage and chrome, `useCatalogs()` inside it) for `'hydrogen'`. The 3D failure (`{ reason, crash }`) lives in `LabShell`, so a trip to 1D neither reads nor clears it; back in 3D a crash shows again with its retry, and a missing WebGL is re-probed.
  - `WebGLGate({ …, onSwitchToLab1d?: () => void })`: when given, the notice offers `button[data-action="switch-lab1d"]` 「改看一维实验室」 (the shell passes it outside embeds only).
  - Guarantees the spec §7 shell tests: 1D → no `OrbitalCanvas` rendered, no `useCatalogs()` call, 0 `<canvas>`, no `.qv-search`; every overlay child `data-chrome`, the stage none; WebGL unavailable → switch → status `ready`; the 1D embed contains only the stage svg, `.legend[data-expanded="false"]`, the 1D `.qv-time-pill`, `[data-status]` and `a.qv-embed-open`.

- [ ] **Step 1: Write the failing WebGLGate test.** In `web/src/components/WebGLGate.test.tsx`, insert before the line `  it('tells the shell once that no scene is coming, and never when one is', async () => {`:

```tsx
  it('offers the 1D workbench, which needs no WebGL, when the shell asks it to', async () => {
    const switchToLab1d = vi.fn()
    const tree = await mount(
      createElement(WebGLGate, { probe: () => false, onSwitchToLab1d: switchToLab1d, children: null }),
    )
    try {
      const button = tree.container.querySelector<HTMLButtonElement>('[data-webgl-unavailable] button[data-action="switch-lab1d"]')
      expect(button?.textContent).toBe('改看一维实验室')
      button?.click()
      expect(switchToLab1d).toHaveBeenCalledOnce()
    } finally {
      await tree.unmount()
    }
    const without = await mount(createElement(WebGLGate, { probe: () => false, children: null }))
    try {
      expect(without.container.querySelector('button[data-action="switch-lab1d"]')).toBeNull()
    } finally {
      await without.unmount()
    }
  })

```

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm exec --no -- vitest run src/components/WebGLGate.test.tsx`
Expected: FAIL — no `switch-lab1d` button.

- [ ] **Step 2: Offer the 1D lab in the WebGL notice.** In `web/src/components/WebGLGate.tsx`, replace

```tsx
export function WebGLGate({
  children,
  probe = detectWebGL,
  embed = false,
  onUnavailable,
}: {
  children: ReactNode
  probe?: () => boolean
  embed?: boolean
  onUnavailable?: () => void
}) {
```

with

```tsx
export function WebGLGate({
  children,
  probe = detectWebGL,
  embed = false,
  onUnavailable,
  onSwitchToLab1d,
}: {
  children: ReactNode
  probe?: () => boolean
  embed?: boolean
  onUnavailable?: () => void
  /** Offered when given: the 1D workbench draws SVG and needs no WebGL (spec §4.4). */
  onSwitchToLab1d?: () => void
}) {
```

and replace

```tsx
        三维实验室需要 WebGL。请在浏览器设置中开启硬件加速，或换用最新版 Chrome、Edge、Firefox 或 Safari。
      </p>
```

with

```tsx
        三维实验室需要 WebGL。请在浏览器设置中开启硬件加速，或换用最新版 Chrome、Edge、Firefox 或 Safari。
      </p>
      {onSwitchToLab1d === undefined ? null : (
        <div className="qv-fallback-actions">
          <button type="button" data-action="switch-lab1d" onClick={onSwitchToLab1d}>
            改看一维实验室
          </button>
        </div>
      )}
```

Run the same command. Expected: PASS — `Tests  10 passed (10)`.

- [ ] **Step 3: Write the failing shell tests.** In `web/src/App.test.tsx`:

(a) replace

```tsx
import App from './App'
import type { SceneStatus, SuperpositionMetadata, SuperpositionPreset } from './api/types'
import { GUIDE_SEEN_KEY } from './components/GuideDialog'
import { mount, type MountedTree } from './test/mount'
```

with

```tsx
import App from './App'
import type { SceneStatus, SuperpositionMetadata, SuperpositionPreset } from './api/types'
import { GUIDE_SEEN_KEY } from './components/GuideDialog'
import type { Lab1dAssetState } from './components/useLab1dAsset'
import { LAB1D_INITIAL_SELECTION, useLab1dStore } from './state/useLab1dStore'
import { useWorkbenchStore } from './state/workbench'
import { mount, type MountedTree } from './test/mount'
```

(b) replace

```tsx
const binding = vi.hoisted(() => ({ bound: 0 }))
const catalogue = vi.hoisted(() => ({ superpositions: [] as SuperpositionPreset[] }))

vi.mock('./components/OrbitalCanvas', () => ({
  OrbitalCanvas: ({ onStatus }: { onStatus: (status: SceneStatus) => void }) => {
    if (crash.scene) throw new Error('WebGL context lost')
    useEffect(() => {
      onStatus(reported.current)
    }, [onStatus])
    return null
  },
}))
```

with

```tsx
const binding = vi.hoisted(() => ({ bound: 0 }))
const catalogue = vi.hoisted(() => ({ superpositions: [] as SuperpositionPreset[], asked: 0 }))
const canvas = vi.hoisted(() => ({ rendered: 0 }))
const oneD = vi.hoisted(() => ({
  asset: { model: null, references: [], status: 'ready', error: null, identity: null } as unknown as Lab1dAssetState,
}))

vi.mock('./components/OrbitalCanvas', () => ({
  OrbitalCanvas: ({ onStatus }: { onStatus: (status: SceneStatus) => void }) => {
    canvas.rendered += 1
    if (crash.scene) throw new Error('WebGL context lost')
    useEffect(() => {
      onStatus(reported.current)
    }, [onStatus])
    return null
  },
}))

// The 1D workbench's Part C components, as light probes (Lab1dWorkbench.test.tsx
// covers what they are given); the shell under test only places them.
vi.mock('./components/lab1d/Lab1dStage', async () => {
  const { createElement: element } = await import('react')
  return {
    Lab1dStage: ({ status }: { status: string }) =>
      element('div', { className: 'qv-lab1d-stage', 'data-lab1d-stage': '', 'data-scene-ready': status === 'ready' ? 'k' : '' }, element('svg', { role: 'img' })),
  }
})
vi.mock('./components/lab1d/Lab1dTimePill', async () => {
  const { createElement: element } = await import('react')
  return {
    Lab1dTimePill: ({ compact }: { compact: boolean }) =>
      element('section', { className: 'qv-time-pill qv-glass', 'data-chrome': '', 'data-time-kind': 'finite', 'data-compact': String(compact) }),
  }
})
vi.mock('./components/lab1d/Lab1dLegend', async () => {
  const { createElement: element } = await import('react')
  return {
    Lab1dLegend: ({ defaultExpanded }: { defaultExpanded: boolean }) =>
      element('aside', { className: 'legend qv-glass', 'data-chrome': '', 'data-expanded': String(defaultExpanded), 'data-lab1d-legend': '' }),
  }
})
vi.mock('./components/lab1d/Lab1dInspectorView', () => ({ Lab1dInspectorView: () => null }))
vi.mock('./components/lab1d/Lab1dControlsView', () => ({ Lab1dControlsView: () => null }))
vi.mock('./components/useLab1dAsset', async (importOriginal) => ({
  ...(await importOriginal<typeof import('./components/useLab1dAsset')>()),
  useLab1dAsset: () => oneD.asset,
}))
vi.mock('./components/useLab1dClock', () => ({
  useLab1dClock: () => ({ frame: 0, playing: false, speed: 1, onFrame() {}, onPlay() {}, onPause() {}, onReplay() {}, onSpeed() {} }),
}))
vi.mock('./state/lab1dCatalog', () => ({
  useLab1dCatalog: () => ({ experiments: [], status: 'ready', error: null }),
}))
```

(c) replace the `WebGLGate` entry of the `vi.mock('./components/WebGLGate', …)` factory

```tsx
    // The real gate's contract: the scene, or its notice plus one onUnavailable report.
    WebGLGate: ({ children, onUnavailable }: { children: ReactNode; onUnavailable?: () => void }) => {
      const supported = webgl.current
      useLayoutEffect(() => {
        if (!supported) onUnavailable?.()
      }, [supported, onUnavailable])
      return supported ? children : element('div', { 'data-webgl-unavailable': '', 'data-chrome': '' }, 'no WebGL')
    },
```

with

```tsx
    // The real gate's contract: the scene, or its notice plus one onUnavailable report
    // (and the 1D offer when the shell passes one).
    WebGLGate: ({
      children,
      onUnavailable,
      onSwitchToLab1d,
    }: {
      children: ReactNode
      onUnavailable?: () => void
      onSwitchToLab1d?: () => void
    }) => {
      const supported = webgl.current
      useLayoutEffect(() => {
        if (!supported) onUnavailable?.()
      }, [supported, onUnavailable])
      return supported
        ? children
        : element(
            'div',
            { 'data-webgl-unavailable': '', 'data-chrome': '' },
            'no WebGL',
            onSwitchToLab1d === undefined
              ? null
              : element('button', { type: 'button', 'data-action': 'switch-lab1d', onClick: onSwitchToLab1d }, '改看一维实验室'),
          )
    },
```

(d) replace

```tsx
vi.mock('./state/catalogs', () => ({
  useCatalogs: () => ({
    orbitals: [],
    superpositions: catalogue.superpositions,
    orbitalStatus: 'ready',
    superpositionStatus: 'ready',
  }),
  ensureCatalogsLoaded: () => undefined,
}))
```

with

```tsx
vi.mock('./state/catalogs', () => ({
  useCatalogs: () => {
    catalogue.asked += 1
    return {
      orbitals: [],
      superpositions: catalogue.superpositions,
      orbitalStatus: 'ready',
      superpositionStatus: 'ready',
    }
  },
  ensureCatalogsLoaded: () => undefined,
}))
```

(e) replace

```tsx
  binding.bound = 0
  catalogue.superpositions = []
  localStorage.setItem(GUIDE_SEEN_KEY, 'seen')
})
```

with

```tsx
  binding.bound = 0
  catalogue.superpositions = []
  catalogue.asked = 0
  canvas.rendered = 0
  oneD.asset = { model: null, references: [], status: 'ready', error: null, identity: null }
  useWorkbenchStore.setState({ workbench: 'hydrogen' })
  useLab1dStore.setState(LAB1D_INITIAL_SELECTION)
  localStorage.setItem(GUIDE_SEEN_KEY, 'seen')
})
```

(f) append at the end of the file:

```tsx
describe('App: the one-dimensional workbench', () => {
  const lab1d = async (): Promise<void> => {
    await interact(() => useWorkbenchStore.getState().setWorkbench('lab1d'))
  }

  it('draws the SVG stage instead of the 3D scene: no canvas, and no 3D chrome or catalogue requests', async () => {
    useWorkbenchStore.setState({ workbench: 'lab1d' })
    const tree = await shell()
    try {
      expect(q(tree, '.qv-stage [data-lab1d-stage] svg')).not.toBeNull()
      expect(tree.container.querySelectorAll('canvas')).toHaveLength(0)
      expect(canvas.rendered).toBe(0)
      expect(catalogue.asked).toBe(0)
      expect(q(tree, '.qv-search')).toBeNull()
      expect(q(tree, '[data-mock-controls]')).toBeNull()
      expect(q(tree, '[data-mock-inspector]')).toBeNull()
      expect(q(tree, '.qv-time-pill')?.getAttribute('data-time-kind')).toBe('finite')
      expect(q(tree, '.legend')?.hasAttribute('data-lab1d-legend')).toBe(true)
      expect(q(tree, '[data-status]')?.getAttribute('data-status')).toBe('ready')
      const children = Array.from(q(tree, '.qv-overlay')?.children ?? [])
      for (const child of children) {
        expect(child.hasAttribute('data-chrome'), child.outerHTML.slice(0, 60)).toBe(true)
      }
      expect(q(tree, '.qv-stage')?.hasAttribute('data-chrome')).toBe(false)
      expect(q(tree, '.qv-stage [data-chrome]')).toBeNull()
    } finally {
      await tree.unmount()
    }
  })

  it('switches workbench in place, keeping which panels are open', async () => {
    stubMedia({ '(max-width: 1180px)': false, '(max-width: 820px)': false })
    const tree = await shell()
    try {
      expect(q(tree, '[data-mock-inspector]')?.dataset.open).toBe('true')
      await lab1d()
      expect(q(tree, '[data-mock-inspector]')).toBeNull()
      expect(q(tree, 'aside#science-inspector')?.classList.contains('is-open')).toBe(true)
      expect(q(tree, '.qv-controls')).not.toBeNull()
      await interact(() => useWorkbenchStore.getState().setWorkbench('hydrogen'))
      expect(q(tree, '[data-mock-inspector]')?.dataset.open).toBe('true')
      expect(q(tree, '.qv-stage [data-lab1d-stage]')).toBeNull()
    } finally {
      await tree.unmount()
    }
  })

  it('keeps a missing WebGL to the 3D workbench, and offers the 1D lab, which needs none', async () => {
    webgl.current = false
    const tree = await shell()
    try {
      expect(q(tree, '[data-status]')?.getAttribute('data-status')).toBe('error')
      await interact(() => q<HTMLButtonElement>(tree, '[data-webgl-unavailable] button[data-action="switch-lab1d"]')?.click())
      expect(useWorkbenchStore.getState().workbench).toBe('lab1d')
      expect(q(tree, '[data-status]')?.getAttribute('data-status')).toBe('ready')
      expect(q(tree, '.qv-time-pill')).not.toBeNull()
      expect(tree.container.querySelectorAll('canvas')).toHaveLength(0)
      await interact(() => useWorkbenchStore.getState().setWorkbench('hydrogen'))
      expect(q(tree, '[data-status]')?.textContent).toContain('此设备无法创建 WebGL 画布')
    } finally {
      await tree.unmount()
    }
  })

  it('offers no switch to 1D from inside a 3D embed', async () => {
    webgl.current = false
    embed.current = true
    const tree = await shell()
    try {
      expect(q(tree, '[data-webgl-unavailable]')).not.toBeNull()
      expect(q(tree, 'button[data-action="switch-lab1d"]')).toBeNull()
    } finally {
      await tree.unmount()
    }
  })

  it('does not let a 3D crash leak into 1D, and still shows it, with its retry, back in 3D', async () => {
    vi.spyOn(console, 'error').mockImplementation(() => undefined)
    crash.scene = true
    const tree = await shell()
    try {
      expect(q(tree, '[data-status]')?.textContent).toContain('WebGL context lost')
      await lab1d()
      expect(q(tree, '[data-status]')?.getAttribute('data-status')).toBe('ready')
      await interact(() => useWorkbenchStore.getState().setWorkbench('hydrogen'))
      expect(q(tree, '.qv-stage [role="alert"]')?.textContent).toContain('三维场景无法显示')
      expect(q(tree, '[data-status]')?.textContent).toContain('WebGL context lost')
      crash.scene = false
      await interact(() => q<HTMLButtonElement>(tree, '.qv-stage [role="alert"] button')?.click())
      expect(q(tree, '.qv-stage [role="alert"]')).toBeNull()
      expect(q(tree, '[data-status]')?.getAttribute('data-status')).toBe('ready')
    } finally {
      await tree.unmount()
    }
  })

  it('embeds only the stage, status, a compact finite time pill, a folded legend and the open-in-lab link', async () => {
    embed.current = true
    useWorkbenchStore.setState({ workbench: 'lab1d' })
    const tree = await shell()
    try {
      expect(q(tree, 'header.qv-header')).toBeNull()
      expect(q(tree, '.qv-controls, .qv-controls-fab')).toBeNull()
      expect(q(tree, '.qv-search')).toBeNull()
      expect(q(tree, 'aside#science-inspector')).toBeNull()
      expect(q(tree, '[role="dialog"]')).toBeNull()
      expect(q(tree, '.qv-stage svg')).not.toBeNull()
      expect(q(tree, '.legend')?.dataset.expanded).toBe('false')
      expect(q(tree, '.qv-time-pill')?.getAttribute('data-compact')).toBe('true')
      expect(q(tree, '[data-status]')).not.toBeNull()
      expect(q<HTMLAnchorElement>(tree, 'a.qv-embed-open')?.textContent).toBe('在实验室中打开')
      expect(tree.container.querySelectorAll('canvas')).toHaveLength(0)
    } finally {
      await tree.unmount()
    }
  })
})
```

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm exec --no -- vitest run src/App.test.tsx`
Expected: FAIL — 5 of the 6 new tests fail (the shell still mounts the 3D workbench whatever the store says; `offers no switch to 1D from inside a 3D embed` already holds); the 17 existing tests pass.

- [ ] **Step 4: Branch the shell.** Replace the whole of `web/src/App.tsx` with the version below (carry over any A/B/C hunk as in D11 Step 4):

```tsx
import { useCallback, useEffect, useRef, useState } from 'react'

import type { SceneStatus } from './api/types'
import { ControlPanel } from './components/ControlPanel'
import { ErrorBoundary, LabFailure } from './components/ErrorBoundary'
import { shouldAutoOpenGuide } from './components/GuideDialog'
import { Inspector } from './components/Inspector'
import { Lab1dWorkbench } from './components/Lab1dWorkbench'
import { Legend } from './components/Legend'
import { OrbitalCanvas } from './components/OrbitalCanvas'
import { SearchPill } from './components/SearchPill'
import { ShellOverlay, type ShellProps } from './components/ShellOverlay'
import { TimePill } from './components/TimePill'
import { COMPACT_WORKSPACE_QUERY, MOBILE_QUERY, useMediaQuery } from './components/useMediaQuery'
import { WEBGL_UNAVAILABLE, WebGLGate } from './components/WebGLGate'
import { useCatalogs } from './state/catalogs'
import { isEmbedMode } from './state/urlState'
import { useSceneStore } from './state/useSceneStore'
import { useWorkbenchStore } from './state/workbench'

/**
 * Why the 3D workbench has no scene (no WebGL, or the scene crashed), held by
 * the shell so a trip to the 1D workbench neither reads nor clears it: back
 * in 3D, the reason is still there (spec §4.4).
 */
interface SceneFailure {
  reason: string
  /** The crash itself, shown again with its retry after a trip to 1D; null for no WebGL. */
  crash: Error | null
}

/**
 * The hydrogen workbench: one `<canvas>` in `.qv-stage` and the 3D chrome.
 * Every overlay child carries data-chrome, so hiding [data-chrome] leaves
 * exactly the one <canvas> (the visual suite relies on it).
 */
function HydrogenWorkbench({
  shell,
  failure,
  onFailure,
  onRecover,
  onSwitchToLab1d,
}: {
  shell: ShellProps
  failure: SceneFailure | null
  onFailure(failure: SceneFailure): void
  onRecover(): void
  onSwitchToLab1d(): void
}) {
  const [status, setStatus] = useState<SceneStatus>({ loading: true })
  const bloom = useSceneStore((state) => state.bloom)
  // The canvas is the only source of status, so without `failure` the shell
  // would wait for its first frame forever: a loading card over the notice,
  // and a time pill and colour key for a picture that does not exist.
  const handleStatus = useCallback((value: SceneStatus) => setStatus(value), [])
  const handleWebGLUnavailable = useCallback(() => onFailure({ reason: WEBGL_UNAVAILABLE, crash: null }), [onFailure])
  const handleSceneCrash = useCallback(
    (error: Error) => onFailure({ reason: `三维场景无法显示：${error.message}`, crash: error }),
    [onFailure],
  )
  const retry = (reset?: () => void): void => {
    onRecover()
    setStatus({ loading: true })
    reset?.()
  }
  const shownStatus: SceneStatus = failure === null ? status : { loading: false, error: failure.reason }

  // One 3D catalogue load per page, once this workbench is first shown: the
  // time pill needs the selected mixture's period and the planner its floors.
  // (The URL hash is bound once, before the first render, by main.tsx -- B11.)
  const { superpositions } = useCatalogs()
  const { embed } = shell

  return (
    <>
      <div className="qv-stage">
        {failure !== null && failure.crash !== null ? (
          <LabFailure title="三维场景无法显示" error={failure.crash} onRetry={() => retry()} />
        ) : (
          <ErrorBoundary
            onError={handleSceneCrash}
            fallback={(error, reset) => (
              <LabFailure title="三维场景无法显示" error={error} onRetry={() => retry(reset)} />
            )}
          >
            <WebGLGate
              embed={embed}
              onUnavailable={handleWebGLUnavailable}
              onSwitchToLab1d={embed ? undefined : onSwitchToLab1d}
            >
              <OrbitalCanvas onStatus={handleStatus} />
            </WebGLGate>
          </ErrorBoundary>
        )}
      </div>
      <ShellOverlay
        shell={shell}
        status={shownStatus}
        controls={<ControlPanel open={shell.controlsOpen} onOpenChange={shell.onControlsChange} />}
        search={<SearchPill />}
        inspector={
          <Inspector status={shownStatus} open={shell.detailOpen} onClose={shell.onCloseDetail} mixtures={superpositions} />
        }
        timePill={failure === null ? <TimePill status={status} /> : null}
        legend={
          failure === null ? <Legend status={status} bloom={bloom} defaultExpanded={!embed && !shell.mobile} /> : null
        }
        loading={failure === null && status.loading}
      />
    </>
  )
}

/**
 * The lab shell: which workbench is on screen (the workbench store, which the
 * URL only serialises), and the panel, drawer, focus and guide state both
 * workbenches share.
 */
function LabShell() {
  const compact = useMediaQuery(COMPACT_WORKSPACE_QUERY)
  const mobile = useMediaQuery(MOBILE_QUERY)
  const [embed] = useState(() => isEmbedMode())
  const workbench = useWorkbenchStore((state) => state.workbench)
  const [controlsOpen, setControlsOpen] = useState(() => !mobile)
  const [detailOpen, setDetailOpen] = useState(() => !compact)
  const [guideOpen, setGuideOpen] = useState(
    () => !embed && shouldAutoOpenGuide(window.location.hash),
  )
  const [sceneFailure, setSceneFailure] = useState<SceneFailure | null>(null)
  const detailOpenerRef = useRef<HTMLButtonElement | null>(null)
  const restoreDetailFocus = useRef(false)
  const previousCompact = useRef(compact)
  const previousMobile = useRef(mobile)
  const recoverScene = useCallback(() => setSceneFailure(null), [])
  const switchToLab1d = useCallback(() => useWorkbenchStore.getState().setWorkbench('lab1d'), [])

  useEffect(() => {
    // A permanent rail must not silently become a canvas-covering overlay when
    // the window narrows; leave the visible opener and wait for intent.
    const entered = compact && !previousCompact.current
    previousCompact.current = compact
    if (!entered) return
    restoreDetailFocus.current = false
    setDetailOpen(false)
  }, [compact])

  useEffect(() => {
    const entered = mobile && !previousMobile.current
    previousMobile.current = mobile
    if (!entered) return
    restoreDetailFocus.current = false
    setControlsOpen(false)
    setDetailOpen(false)
  }, [mobile])

  const openDetail = (): void => {
    restoreDetailFocus.current = false
    setDetailOpen(true)
    // Weather-Lab: the controls fold to their round button when details open on a narrow screen.
    if (compact || mobile) setControlsOpen(false)
  }

  const closeDetail = useCallback((): void => {
    restoreDetailFocus.current = true
    setDetailOpen(false)
  }, [])

  const changeControls = (open: boolean): void => {
    setControlsOpen(open)
    if (open && mobile) setDetailOpen(false)
  }

  useEffect(() => {
    if (detailOpen || !restoreDetailFocus.current) return
    restoreDetailFocus.current = false
    detailOpenerRef.current?.focus()
  }, [detailOpen])

  useEffect(() => {
    if (!detailOpen || guideOpen) return undefined
    const onKeyDown = (event: KeyboardEvent): void => {
      // An Escape some chrome already consumed (the search pill's combobox
      // closing itself, say) was that control's, not a request to close details.
      if (event.key !== 'Escape' || event.defaultPrevented) return
      event.preventDefault()
      closeDetail()
    }
    document.addEventListener('keydown', onKeyDown)
    return () => document.removeEventListener('keydown', onKeyDown)
  }, [closeDetail, detailOpen, guideOpen])

  const drawerOpen = mobile && (controlsOpen || detailOpen)
  const shell: ShellProps = {
    embed,
    compact,
    mobile,
    controlsOpen,
    onControlsChange: changeControls,
    detailOpen,
    onOpenDetail: openDetail,
    onCloseDetail: closeDetail,
    detailOpenerRef,
    guideOpen,
    onOpenGuide: () => setGuideOpen(true),
    onCloseGuide: () => setGuideOpen(false),
    switcher: null,
  }

  return (
    <div
      className="qv-app"
      data-embed={embed ? 'true' : undefined}
      data-drawer-open={drawerOpen ? 'true' : 'false'}
    >
      {workbench === 'lab1d' ? (
        <Lab1dWorkbench shell={shell} />
      ) : (
        <HydrogenWorkbench
          shell={shell}
          failure={sceneFailure}
          onFailure={setSceneFailure}
          onRecover={recoverScene}
          onSwitchToLab1d={switchToLab1d}
        />
      )}
    </div>
  )
}

export default function App() {
  return (
    <ErrorBoundary fallback={(error) => <LabFailure title="实验室遇到错误" error={error} />}>
      <LabShell />
    </ErrorBoundary>
  )
}
```

- [ ] **Step 5: Run the shell specs.**

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm exec --no -- vitest run src/App.test.tsx src/components/WebGLGate.test.tsx src/components/Lab1dWorkbench.test.tsx`
Expected: PASS — `Tests  50 passed (50)` (23 + 10 + 17).

- [ ] **Step 6: Full web gates, then commit.**

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm run test && npm run typecheck`
Expected: both exit 0 (`App.tsx` measured 100/98.6/92.3/100 on the prototype).

```bash
cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d && git add web/src/App.tsx web/src/App.test.tsx web/src/components/WebGLGate.tsx web/src/components/WebGLGate.test.tsx && git commit -m "feat(web): mount one workbench at a time: no canvas in 1D, 3D failures stay 3D" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

### Task D14: The workbench switch — header at ≥ 1181 px, control-panel head at ≤ 1180 px, focus after a switch

Complexity: integration

**Files:**
- Modify: `web/src/components/Header.tsx`, `web/src/components/Header.test.tsx`
- Modify: `web/src/components/ControlPanel.tsx`, `web/src/components/ControlPanel.test.tsx`
- Modify: `web/src/components/ShellOverlay.tsx`
- Modify: `web/src/App.tsx`, `web/src/App.test.tsx`
- Modify: `web/src/lab.css` (append), `web/src/styleContract.test.ts`

**Interfaces:**
- Consumes: Part C `WorkbenchSwitch({ value, onChange })`; D6 `useWorkbenchStore`, `Workbench`; D11/D12/D13 shell.
- Produces:
  - `Header({ onOpenGuide?, switcher?: ReactNode })`: brand and switch share a new `div.qv-header-lead`; the switch sits in `div.qv-header-switch` right after `.qv-brand`.
  - `ControlPanel({ open?, onOpenChange?, switcher?: ReactNode })`: the switch in `div.qv-panel-switch` in the first row of `.qv-controls-head` (the 1D panel already does this, D12).
  - `ShellOverlay` passes `shell.switcher` to the header when not `compact`; `HydrogenWorkbench` passes it to `ControlPanel` when `compact`.
  - `App.tsx`: `shell.switcher` is `<WorkbenchSwitch value={workbench} onChange={changeWorkbench} />` (null in embed); a switch made through it (or through 「改看一维实验室」) moves focus to `[role="radiogroup"] [data-workbench="<new>"]` of the newly mounted switch; a switch made by the URL moves no focus.
  - `lab.css`: `.qv-header-lead { … gap: 12px … }`, `.qv-header-switch { flex: 0 0 132px; width: 132px; }`, `.qv-panel-switch { margin-left: auto; }`.
  - `styleContract.test.ts`: at 1181, 1280 and 1600 px, measured brand right (192 px) + lead gap + slot width + 8 ≤ the left edge of the widest status chip (spec §4.4).

- [ ] **Step 1: Reconcile with Part C's switch (read-only).** Open `web/src/components/lab1d/WorkbenchSwitch.tsx`. If its props are not `{ value: 'hydrogen' | 'lab1d'; onChange(next): void }`, use its names in Step 4's `App.tsx` line and in the `WorkbenchSwitch` probe of Step 2(c). Its segments must be `[data-workbench="hydrogen"]` and `[data-workbench="lab1d"]` inside `[role="radiogroup"]` (contract); if not, stop and report.

- [ ] **Step 2: Write the failing tests.**

(a) `web/src/components/Header.test.tsx`: insert before `  it('links the source repository in a new tab', async () => {`:

```tsx
  it('puts the workbench switch right after the brand, and nothing there without one', async () => {
    const withSwitch = await mount(
      createElement(Header, { switcher: createElement('span', { 'data-switch-probe': '' }) }),
    )
    try {
      const lead = withSwitch.container.querySelector('.qv-header-lead')
      expect(lead?.firstElementChild?.classList.contains('qv-brand')).toBe(true)
      expect(lead?.querySelector('.qv-header-switch [data-switch-probe]')).not.toBeNull()
    } finally {
      await withSwitch.unmount()
    }
    const without = await header()
    try {
      expect(without.container.querySelector('.qv-header-switch')).toBeNull()
    } finally {
      await without.unmount()
    }
  })

```

(b) `web/src/components/ControlPanel.test.tsx`: insert before `  it('keeps the reset action in the 量子态 group header, reachable while the group is folded', async () => {`:

```tsx
  it('puts a workbench switch it is given in the first row of its head', async () => {
    const tree = await mount(
      createElement(ControlPanel, { switcher: createElement('span', { 'data-switch-probe': '' }) }),
    )
    try {
      expect(tree.container.querySelector('.qv-controls-head .qv-panel-switch [data-switch-probe]')).not.toBeNull()
    } finally {
      await tree.unmount()
    }
    const without = await mount(createElement(ControlPanel))
    try {
      expect(without.container.querySelector('.qv-panel-switch')).toBeNull()
    } finally {
      await without.unmount()
    }
  })

```

(c) `web/src/App.test.tsx`: replace

```tsx
vi.mock('./components/lab1d/Lab1dInspectorView', () => ({ Lab1dInspectorView: () => null }))
```

with

```tsx
vi.mock('./components/lab1d/Lab1dInspectorView', () => ({ Lab1dInspectorView: () => null }))
vi.mock('./components/lab1d/WorkbenchSwitch', async () => {
  const { createElement: element } = await import('react')
  return {
    WorkbenchSwitch: ({ value, onChange }: { value: string; onChange: (next: string) => void }) =>
      element(
        'div',
        { role: 'radiogroup', 'aria-label': '工作台' },
        ['hydrogen', 'lab1d'].map((id) =>
          element(
            'button',
            { key: id, type: 'button', role: 'radio', 'data-workbench': id, 'aria-checked': value === id, onClick: () => onChange(id) },
            id === 'hydrogen' ? '氢原子' : '一维',
          ),
        ),
      ),
  }
})
```

and append at the end of the file:

```tsx
describe('App: the workbench switch', () => {
  it('sits in the header on a wide screen, and focus follows it into the other workbench', async () => {
    stubMedia({ '(max-width: 1180px)': false, '(max-width: 820px)': false })
    const tree = await shell()
    try {
      expect(q(tree, 'header.qv-header .qv-header-switch [role="radiogroup"]')).not.toBeNull()
      expect(q(tree, '.qv-controls [role="radiogroup"]')).toBeNull()
      await interact(() => q<HTMLButtonElement>(tree, 'header [data-workbench="lab1d"]')?.click())
      expect(useWorkbenchStore.getState().workbench).toBe('lab1d')
      expect(q(tree, '.qv-stage [data-lab1d-stage]')).not.toBeNull()
      expect(document.activeElement).toBe(q(tree, 'header [data-workbench="lab1d"]'))
      await interact(() => q<HTMLButtonElement>(tree, 'header [data-workbench="hydrogen"]')?.click())
      expect(useWorkbenchStore.getState().workbench).toBe('hydrogen')
      expect(document.activeElement).toBe(q(tree, 'header [data-workbench="hydrogen"]'))
    } finally {
      await tree.unmount()
    }
  })

  it('moves into the head of the control panel on a compact screen', async () => {
    stubMedia({ '(max-width: 1180px)': true, '(max-width: 820px)': false })
    const tree = await shell()
    try {
      expect(q(tree, 'header [role="radiogroup"]')).toBeNull()
      // The 3D panel is a probe here; ControlPanel.test.tsx pins where it puts the switch.
      await interact(() => useWorkbenchStore.getState().setWorkbench('lab1d'))
      expect(q(tree, '.qv-controls-head .qv-panel-switch [role="radiogroup"]')).not.toBeNull()
      expect(q(tree, 'header [role="radiogroup"]')).toBeNull()
    } finally {
      await tree.unmount()
    }
  })

  it('is not part of an embedded figure', async () => {
    embed.current = true
    const tree = await shell()
    try {
      expect(q(tree, '[role="radiogroup"]')).toBeNull()
    } finally {
      await tree.unmount()
    }
  })

  it('takes the focus when the WebGL notice switches to 1D', async () => {
    stubMedia({ '(max-width: 1180px)': false, '(max-width: 820px)': false })
    webgl.current = false
    const tree = await shell()
    try {
      await interact(() => q<HTMLButtonElement>(tree, 'button[data-action="switch-lab1d"]')?.click())
      expect(document.activeElement).toBe(q(tree, 'header [data-workbench="lab1d"]'))
    } finally {
      await tree.unmount()
    }
  })

  it('does not steal focus when the URL, not the switch, changes workbench', async () => {
    stubMedia({ '(max-width: 1180px)': false, '(max-width: 820px)': false })
    const tree = await shell()
    try {
      await interact(() => useWorkbenchStore.getState().setWorkbench('lab1d'))
      expect(document.activeElement).toBe(document.body)
    } finally {
      await tree.unmount()
    }
  })
})
```

(d) `web/src/styleContract.test.ts`: insert before `describe('self-hosted Google Sans Flex', () => {`:

```ts
describe('the workbench switch clears the status chip (spec §4.4)', () => {
  // Measured in Chromium with the self-hosted font: the brand block (mark,
  // "QuViz", runtime pill) ends at 191.3 px at every width >= 1181 px, and a
  // two-segment 「氢原子」「一维」 switch with 32 px segments is 121 px wide.
  const MEASURED_BRAND_RIGHT = 192
  const GAP = 8

  it.each([1181, 1280, 1600])('at %i px the brand, the switch slot and 8 px end left of the widest status chip', (width) => {
    const css = labCss()
    const lead = pixels(css, '.qv-header-lead', 'gap')
    const slot = pixels(css, '.qv-header-switch', 'width')
    expect(slot).toBeGreaterThanOrEqual(121)
    const chip = /^min\((\d+)px, calc\(100vw - (\d+)px\)\)$/.exec(declaration(css, '.qv-status-chip', 'max-width'))
    expect(chip, 'the >= 1181 px status chip rule').not.toBeNull()
    const chipWidth = Math.min(Number(chip?.[1]), width - Number(chip?.[2]))
    const chipLeft = width / 2 - chipWidth / 2
    expect(MEASURED_BRAND_RIGHT + lead + slot + GAP).toBeLessThanOrEqual(chipLeft)
  })
})

```

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm exec --no -- vitest run src/components/Header.test.tsx src/components/ControlPanel.test.tsx src/App.test.tsx src/styleContract.test.ts`
Expected: FAIL — the new Header and ControlPanel tests (no slot), 3 of the 5 new App tests (no switch yet; the embed and URL-driven ones already hold), and the 3 geometry tests (`.qv-header-lead sets no gap in px`).

- [ ] **Step 3: Give the header and the 3D panel a switch slot.**

In `web/src/components/Header.tsx`, replace

```tsx
import { useEffect, useState } from 'react'
```

with

```tsx
import { useEffect, useState, type ReactNode } from 'react'
```

replace

```tsx
/**
 * The 56 px glass header: brand, runtime pill, icon actions. No state read-out
 * -- the detail panel's title names the state on screen.
 */
export function Header({ onOpenGuide }: { onOpenGuide?: () => void }) {
```

with

```tsx
/**
 * The 56 px glass header: brand, runtime pill, the workbench switch (wide
 * screens only), icon actions. No state read-out -- the detail panel's title
 * names the state on screen.
 */
export function Header({ onOpenGuide, switcher = null }: { onOpenGuide?: () => void; switcher?: ReactNode }) {
```

and replace

```tsx
    <header className="qv-header" data-chrome="">
      <div className="qv-brand">
        <span className="qv-brand-mark" aria-hidden="true">
          <Orbit size={20} strokeWidth={1.6} />
        </span>
        <span className="qv-brand-name">QuViz</span>
        <span className="qv-pill-tag" data-runtime={mode}>
          {mode === 'static' ? '教学预览' : '实时计算'}
        </span>
      </div>
```

with

```tsx
    <header className="qv-header" data-chrome="">
      <div className="qv-header-lead">
        <div className="qv-brand">
          <span className="qv-brand-mark" aria-hidden="true">
            <Orbit size={20} strokeWidth={1.6} />
          </span>
          <span className="qv-brand-name">QuViz</span>
          <span className="qv-pill-tag" data-runtime={mode}>
            {mode === 'static' ? '教学预览' : '实时计算'}
          </span>
        </div>
        {switcher === null ? null : <div className="qv-header-switch">{switcher}</div>}
      </div>
```

In `web/src/components/ControlPanel.tsx`, replace

```tsx
import { useRef, useState } from 'react'
```

with

```tsx
import { useRef, useState, type ReactNode } from 'react'
```

replace

```tsx
  open?: boolean
  onOpenChange?: (open: boolean) => void
}
```

with

```tsx
  open?: boolean
  onOpenChange?: (open: boolean) => void
  /** The workbench switch, on compact screens (spec §4.4): first row of the head. */
  switcher?: ReactNode
}
```

replace

```tsx
export function ControlPanel({ open: controlledOpen, onOpenChange }: ControlPanelProps) {
```

with

```tsx
export function ControlPanel({ open: controlledOpen, onOpenChange, switcher = null }: ControlPanelProps) {
```

and replace

```tsx
        <h2>控制</h2>
        <button
          type="button"
          className="qv-icon-button"
          data-action="collapse-controls"
```

with

```tsx
        <h2>控制</h2>
        {switcher === null ? null : <div className="qv-panel-switch">{switcher}</div>}
        <button
          type="button"
          className="qv-icon-button"
          data-action="collapse-controls"
```

- [ ] **Step 4: Mount the switch and move focus with it.**

In `web/src/components/ShellOverlay.tsx`, replace

```tsx
      {embed ? null : <Header onOpenGuide={shell.onOpenGuide} />}
```

with

```tsx
      {embed ? null : <Header onOpenGuide={shell.onOpenGuide} switcher={shell.compact ? null : shell.switcher} />}
```

In `web/src/App.tsx`, replace

```tsx
import { WEBGL_UNAVAILABLE, WebGLGate } from './components/WebGLGate'
import { useCatalogs } from './state/catalogs'
import { isEmbedMode } from './state/urlState'
import { useSceneStore } from './state/useSceneStore'
import { useWorkbenchStore } from './state/workbench'
```

with

```tsx
import { WorkbenchSwitch } from './components/lab1d/WorkbenchSwitch'
import { WEBGL_UNAVAILABLE, WebGLGate } from './components/WebGLGate'
import { useCatalogs } from './state/catalogs'
import { isEmbedMode } from './state/urlState'
import { useSceneStore } from './state/useSceneStore'
import { useWorkbenchStore, type Workbench } from './state/workbench'
```

replace

```tsx
        controls={<ControlPanel open={shell.controlsOpen} onOpenChange={shell.onControlsChange} />}
```

with

```tsx
        controls={
          <ControlPanel
            open={shell.controlsOpen}
            onOpenChange={shell.onControlsChange}
            switcher={shell.compact ? shell.switcher : null}
          />
        }
```

replace

```tsx
  const recoverScene = useCallback(() => setSceneFailure(null), [])
  const switchToLab1d = useCallback(() => useWorkbenchStore.getState().setWorkbench('lab1d'), [])
```

with

```tsx
  const recoverScene = useCallback(() => setSceneFailure(null), [])
  // Switching unmounts the control that did it; focus then lands on the
  // selected segment of the switch the new workbench mounts (spec §4.4).
  const focusSwitch = useRef(false)
  const changeWorkbench = useCallback((next: Workbench) => {
    focusSwitch.current = true
    useWorkbenchStore.getState().setWorkbench(next)
  }, [])
  const switchToLab1d = useCallback(() => changeWorkbench('lab1d'), [changeWorkbench])

  useEffect(() => {
    if (!focusSwitch.current) return
    focusSwitch.current = false
    document.querySelector<HTMLElement>(`[role="radiogroup"] [data-workbench="${workbench}"]`)?.focus()
  }, [workbench])
```

and replace

```tsx
    onCloseGuide: () => setGuideOpen(false),
    switcher: null,
  }
```

with

```tsx
    onCloseGuide: () => setGuideOpen(false),
    switcher: embed ? null : <WorkbenchSwitch value={workbench} onChange={changeWorkbench} />,
  }
```

Append to the end of `web/src/lab.css`:

```css

/* ---- Workbench switch ---- */
/* The switch sits right after the brand at >= 1181 px, in a slot of fixed
   width so the header stays clear of the centred status chip
   (styleContract.test.ts); at <= 1180 px it moves into the control panel's head. */
.qv-header-lead { display: flex; align-items: center; gap: 12px; min-width: 0; }
.qv-header-switch { flex: 0 0 132px; width: 132px; }
.qv-panel-switch { margin-left: auto; }
```

- [ ] **Step 5: Run the specs.**

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm exec --no -- vitest run src/components/Header.test.tsx src/components/ControlPanel.test.tsx src/App.test.tsx src/styleContract.test.ts src/components/Lab1dWorkbench.test.tsx`
Expected: PASS — `Tests  184 passed (184)` (Header 9, ControlPanel 109, App 28, styleContract 21, Lab1dWorkbench 17).

- [ ] **Step 6: Check the real switch in a real browser (throwaway, not committed).** The geometry test is arithmetic on lab.css; this confirms Part C's switch fits its 132 px slot. Save as `build/measure-switch.mjs` (gitignored):

```js
// Throwaway (not committed): measure the built lab's header at 1181/1280/1600 px.
// Run from web/ after `npm run build`: node ../build/measure-switch.mjs
import { spawn } from 'node:child_process'
import { createRequire } from 'node:module'
import { fileURLToPath } from 'node:url'
const require = createRequire(new URL('../web/package.json', import.meta.url))
const { chromium } = require('playwright')
const vite = new URL('../web/node_modules/vite/bin/vite.js', import.meta.url)
const server = spawn(process.execPath, [fileURLToPath(vite), 'preview', '--host', '127.0.0.1', '--port', '4199', '--strictPort'], {
  cwd: fileURLToPath(new URL('../web/', import.meta.url)),
})
await new Promise((resolve, reject) => {
  server.stdout.on('data', (chunk) => { if (String(chunk).includes('4199')) resolve() })
  server.on('exit', (code) => reject(new Error(`vite preview exited ${code}`)))
})
const browser = await chromium.launch()
let failed = false
try {
  const page = await browser.newPage()
  for (const width of [1181, 1280, 1600]) {
    await page.setViewportSize({ width, height: 800 })
    await page.goto('http://127.0.0.1:4199/#mode=lab1d')
    await page.waitForSelector('header .qv-header-switch [role="radiogroup"]', { timeout: 15000 })
    await page.evaluate(() => document.fonts.ready)
    const box = await page.evaluate(() => {
      const rect = (selector) => document.querySelector(selector).getBoundingClientRect()
      const segments = [...document.querySelectorAll('.qv-header-switch [data-workbench]')]
      return {
        brandRight: Math.round(rect('.qv-brand').right),
        slotRight: Math.round(rect('.qv-header-switch').right),
        segmentsRight: Math.round(Math.max(...segments.map((segment) => segment.getBoundingClientRect().right))),
        widestChipLeft: window.innerWidth / 2 - Math.min(460, window.innerWidth - 760) / 2,
      }
    })
    const fits = box.segmentsRight <= box.slotRight && box.slotRight + 8 <= box.widestChipLeft
    failed ||= !fits
    console.log(width, JSON.stringify(box), fits ? 'fits' : 'DOES NOT FIT')
  }
} catch (error) {
  failed = true
  console.error(error)
} finally {
  await browser.close()
  server.kill()
}
process.exit(failed ? 1 : 0)
```

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm run build && node ../build/measure-switch.mjs; rm -f ../build/measure-switch.mjs`
Expected: three lines ending `fits`, with `brandRight` 191, `slotRight` 335 and `widestChipLeft` 380 / 410 / 570 (the numbers measured with a stand-in switch; `segmentsRight` is Part C's). A `DOES NOT FIT` line: stop and report (contract question Q12) — do not widen the slot past what the geometry test allows.

- [ ] **Step 7: Full web gates, then commit.**

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm run test && npm run typecheck`
Expected: both exit 0.

```bash
cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d && git add web/src/components/Header.tsx web/src/components/Header.test.tsx web/src/components/ControlPanel.tsx web/src/components/ControlPanel.test.tsx web/src/components/ShellOverlay.tsx web/src/App.tsx web/src/App.test.tsx web/src/lab.css web/src/styleContract.test.ts && git commit -m "feat(web): workbench switch in the header on wide screens, in the panel head on narrow ones" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

### Task D15: Save the 1D stage as SVG from the header (and copy the 1D link)

Complexity: integration

**Files:**
- Create: `web/src/components/lab1dCapture.ts`
- Create (test): `web/src/components/lab1dCapture.test.ts`
- Modify: `web/src/components/Header.tsx`, `web/src/components/Header.test.tsx`
- Modify: `web/coverage-scope.json` (one entry in both lists)

**Interfaces:**
- Consumes: Part C `serializeStageSvg(svg: SVGSVGElement): string` (inlines computed styles, background rect, no `var(--`); D6 `useWorkbenchStore`, `useLab1dStore`; the stage hook `[data-lab1d-stage][data-scene-ready]` with an `<svg>` inside.
- Produces:
  - `lab1dCaptureFileName(experimentId, now = new Date()): string` → `quviz-1d-<exp>-<ISO time with ':' → '-'>.svg` (spec §4.4).
  - `captureLab1dStage(experimentId: string | null, root = document, now = new Date()): boolean` — saves nothing (false) without an experiment, a stage, an `<svg>`, a non-empty `data-scene-ready`, or when serialising throws; otherwise clicks a `data:image/svg+xml;charset=utf-8,…` download link.
  - `Header`: on the 1D workbench the save button's title is 「保存当前舞台为 SVG」 and it saves the stage (toast 「图像已保存」 or 「舞台尚未就绪，无法保存」); on 3D it is unchanged (「保存当前画布为 PNG」, 「画布尚未就绪，无法保存」). Copy-link keeps copying `window.location.href`, which D7's dispatcher keeps equal to the active workbench's link.

- [ ] **Step 1: Write the failing capture test** `web/src/components/lab1dCapture.test.ts`:

```ts
/** @vitest-environment jsdom */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const exporter = vi.hoisted(() => ({ fail: false }))
vi.mock('./lab1d/exportSvg', () => ({
  serializeStageSvg: (svg: SVGSVGElement) => {
    if (exporter.fail) throw new Error('no computed style')
    return `<svg xmlns="http://www.w3.org/2000/svg" data-from="${svg.getAttribute('data-id') ?? ''}"><rect fill="#0e0f11"/></svg>`
  },
}))

import { captureLab1dStage, lab1dCaptureFileName } from './lab1dCapture'

const NOW = new Date('2026-09-26T12:34:56.789Z')
let clicked: HTMLAnchorElement[] = []

function stage(ready: string, withSvg = true): HTMLElement {
  const root = document.createElement('div')
  root.setAttribute('data-lab1d-stage', '')
  root.setAttribute('data-scene-ready', ready)
  if (withSvg) {
    const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg')
    svg.setAttribute('data-id', 'stage')
    root.appendChild(svg)
  }
  document.body.appendChild(root)
  return root
}

beforeEach(() => {
  clicked = []
  exporter.fail = false
  vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(function (this: HTMLAnchorElement) {
    clicked.push(this)
  })
})

afterEach(() => {
  vi.restoreAllMocks()
  document.body.replaceChildren()
})

describe('captureLab1dStage', () => {
  it('names the file after the experiment and the time, without ":"', () => {
    expect(lab1dCaptureFileName('barrier', NOW)).toBe('quviz-1d-barrier-2026-09-26T12-34-56.789Z.svg')
  })

  it('saves the ready stage as an SVG data link', () => {
    stage('/api/one-d/evolution?exp=barrier&height=1&energy=0.5&width=2')
    expect(captureLab1dStage('barrier', document, NOW)).toBe(true)
    expect(clicked).toHaveLength(1)
    expect(clicked[0].download).toBe('quviz-1d-barrier-2026-09-26T12-34-56.789Z.svg')
    expect(clicked[0].href.startsWith('data:image/svg+xml;charset=utf-8,')).toBe(true)
    expect(decodeURIComponent(clicked[0].href.slice('data:image/svg+xml;charset=utf-8,'.length))).toContain(
      'data-from="stage"',
    )
  })

  it('saves nothing before the stage is ready, without an experiment, without a stage or when serialising fails', () => {
    stage('')
    expect(captureLab1dStage('barrier', document, NOW)).toBe(false)
    document.body.replaceChildren()
    stage('k', false)
    expect(captureLab1dStage('barrier', document, NOW)).toBe(false)
    document.body.replaceChildren()
    expect(captureLab1dStage('barrier', document, NOW)).toBe(false)
    stage('k')
    expect(captureLab1dStage(null, document, NOW)).toBe(false)
    exporter.fail = true
    expect(captureLab1dStage('barrier', document, NOW)).toBe(false)
    expect(clicked).toHaveLength(0)
  })

  it('uses the document and the current time by default', () => {
    stage('k')
    expect(captureLab1dStage('ring')).toBe(true)
    expect(clicked[0].download).toMatch(/^quviz-1d-ring-[^:]*\.svg$/)
  })
})
```

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm exec --no -- vitest run src/components/lab1dCapture.test.ts`
Expected: FAIL — `Failed to resolve import "./lab1dCapture"`.

- [ ] **Step 2: Write `web/src/components/lab1dCapture.ts`:**

```ts
import { serializeStageSvg } from './lab1d/exportSvg'

/** `quviz-1d-<exp>-<ISO time>.svg`, ':' replaced -- Windows refuses ':' in file names (spec §4.4). */
export function lab1dCaptureFileName(experimentId: string, now: Date = new Date()): string {
  return `quviz-1d-${experimentId}-${now.toISOString().replaceAll(':', '-')}.svg`
}

/**
 * Save the 1D stage as a standalone SVG file. Returns false, and saves
 * nothing, before the stage has drawn the state asked for
 * (`data-scene-ready` empty), without an experiment, or when the stage cannot
 * be serialised. Part C's `serializeStageSvg` inlines the computed styles, so
 * the file looks the same outside the lab.
 */
export function captureLab1dStage(
  experimentId: string | null,
  root: ParentNode = document,
  now: Date = new Date(),
): boolean {
  const stage = root.querySelector('[data-lab1d-stage]')
  const svg = stage?.querySelector('svg')
  if (experimentId === null || stage === null || stage === undefined || !(svg instanceof SVGSVGElement)) return false
  if ((stage.getAttribute('data-scene-ready') ?? '') === '') return false
  let text: string
  try {
    text = serializeStageSvg(svg)
  } catch {
    return false
  }
  const link = document.createElement('a')
  link.download = lab1dCaptureFileName(experimentId, now)
  link.href = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(text)}`
  link.click()
  return true
}
```

Run the same command. Expected: PASS — `Tests  4 passed (4)`.

- [ ] **Step 3: Write the failing header tests.** In `web/src/components/Header.test.tsx`, replace

```tsx
import { mount, type MountedTree } from '../test/mount'
import { Header, REPOSITORY_URL, TOAST_MS } from './Header'

const runtime = vi.hoisted(() => ({ current: 'live' as 'live' | 'static' }))
vi.mock('../api/runtimeMode', () => ({ runtimeMode: () => runtime.current }))
```

with

```tsx
import { LAB1D_INITIAL_SELECTION, useLab1dStore } from '../state/useLab1dStore'
import { useWorkbenchStore } from '../state/workbench'
import { mount, type MountedTree } from '../test/mount'
import { Header, REPOSITORY_URL, TOAST_MS } from './Header'

const runtime = vi.hoisted(() => ({ current: 'live' as 'live' | 'static' }))
vi.mock('../api/runtimeMode', () => ({ runtimeMode: () => runtime.current }))
// Part C's serializer is unit-tested there; here it only has to be called.
vi.mock('./lab1d/exportSvg', () => ({ serializeStageSvg: () => '<svg xmlns="http://www.w3.org/2000/svg"/>' }))
```

replace

```tsx
  document.querySelectorAll('canvas, #quviz-scene').forEach((node) => node.remove())
})
```

with

```tsx
  document.querySelectorAll('canvas, #quviz-scene, [data-lab1d-stage]').forEach((node) => node.remove())
  useWorkbenchStore.setState({ workbench: 'hydrogen' })
  useLab1dStore.setState(LAB1D_INITIAL_SELECTION)
})
```

and insert before the line `describe('Header links', () => {`:

```tsx
describe('Header capture on the 1D workbench', () => {
  function lab1dStage(ready: string): void {
    const stage = document.createElement('div')
    stage.setAttribute('data-lab1d-stage', '')
    stage.setAttribute('data-scene-ready', ready)
    stage.appendChild(document.createElementNS('http://www.w3.org/2000/svg', 'svg'))
    document.body.appendChild(stage)
  }

  it('saves the stage as an SVG named after the experiment, and says so on the button', async () => {
    useWorkbenchStore.setState({ workbench: 'lab1d' })
    useLab1dStore.setState({ experimentId: 'ring' })
    lab1dStage('/api/one-d/stationary?exp=ring&basis=real')
    const tree = await header()
    try {
      expect(action(tree, 'save-image').getAttribute('title')).toBe('保存当前舞台为 SVG')
      await interact(() => action(tree, 'save-image').click())
      expect(clicked).toHaveLength(1)
      expect(clicked[0].download).toMatch(/^quviz-1d-ring-[^:]*\.svg$/)
      expect(clicked[0].href.startsWith('data:image/svg+xml;charset=utf-8,')).toBe(true)
      expect(toast(tree)).toBe('图像已保存')
    } finally {
      await tree.unmount()
    }
  })

  it('says the stage is not ready instead of saving a half-drawn picture', async () => {
    useWorkbenchStore.setState({ workbench: 'lab1d' })
    useLab1dStore.setState({ experimentId: 'ring' })
    lab1dStage('')
    const tree = await header()
    try {
      await interact(() => action(tree, 'save-image').click())
      expect(clicked).toHaveLength(0)
      expect(toast(tree)).toBe('舞台尚未就绪，无法保存')
    } finally {
      await tree.unmount()
    }
  })

  it('copies the 1D link the URL writer keeps in the address bar', async () => {
    const writeText = vi.fn().mockResolvedValue(undefined)
    Object.defineProperty(navigator, 'clipboard', { value: { writeText }, configurable: true })
    useWorkbenchStore.setState({ workbench: 'lab1d' })
    window.history.replaceState(null, '', '#mode=lab1d&exp=ring&basis=real&level=2&view=state')
    const tree = await header()
    try {
      await interact(() => action(tree, 'copy-link').click())
      expect(String(writeText.mock.calls[0][0]).endsWith('#mode=lab1d&exp=ring&basis=real&level=2&view=state')).toBe(true)
    } finally {
      await tree.unmount()
      window.history.replaceState(null, '', window.location.pathname)
    }
  })

  it('keeps the PNG wording on the 3D workbench', async () => {
    const tree = await header()
    try {
      expect(action(tree, 'save-image').getAttribute('title')).toBe('保存当前画布为 PNG')
    } finally {
      await tree.unmount()
    }
  })
})

```

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm exec --no -- vitest run src/components/Header.test.tsx`
Expected: FAIL — the two 1D save tests fail (the button still says PNG and saves the canvas); the copy-link and PNG-wording tests and the 9 existing ones pass.

- [ ] **Step 4: Dispatch the save action.** In `web/src/components/Header.tsx`, replace

```tsx
import { runtimeMode } from '../api/runtimeMode'
import { captureSceneCanvas } from './sceneCapture'
```

with

```tsx
import { runtimeMode } from '../api/runtimeMode'
import { useLab1dStore } from '../state/useLab1dStore'
import { useWorkbenchStore } from '../state/workbench'
import { captureLab1dStage } from './lab1dCapture'
import { captureSceneCanvas } from './sceneCapture'
```

replace

```tsx
  const mode = runtimeMode()
  const [toast, setToast] = useState<string | null>(null)
```

with

```tsx
  const mode = runtimeMode()
  const [toast, setToast] = useState<string | null>(null)
  // The 1D workbench draws SVG, not a canvas: it saves its stage as an SVG file.
  const lab1d = useWorkbenchStore((state) => state.workbench) === 'lab1d'
```

replace

```tsx
  const saveImage = (): void => {
    setToast(captureSceneCanvas() ? '图像已保存' : '画布尚未就绪，无法保存')
  }
```

with

```tsx
  const saveImage = (): void => {
    if (lab1d) {
      setToast(captureLab1dStage(useLab1dStore.getState().experimentId) ? '图像已保存' : '舞台尚未就绪，无法保存')
      return
    }
    setToast(captureSceneCanvas() ? '图像已保存' : '画布尚未就绪，无法保存')
  }
```

and replace

```tsx
          title="保存当前画布为 PNG"
```

with

```tsx
          title={lab1d ? '保存当前舞台为 SVG' : '保存当前画布为 PNG'}
```

Run the Header command again. Expected: PASS — `Tests  13 passed (13)`.

- [ ] **Step 5: Register the module.** In `web/coverage-scope.json`, insert `"src/components/lab1dCapture.ts",` into both lists after the last `"src/components/lab1d/…"` entry and before `"src/components/lab1dLayout.ts",`. Run the sort check from D2 Step 7.

- [ ] **Step 6: Full web gates, then commit.**

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm run test && npm run typecheck`
Expected: both exit 0 (`Header.tsx` 100%, `lab1dCapture.ts` 100/92.9/100/100 on the prototype).

```bash
cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d && git add web/src/components/lab1dCapture.ts web/src/components/lab1dCapture.test.ts web/src/components/Header.tsx web/src/components/Header.test.tsx web/coverage-scope.json && git commit -m "feat(web): save the 1D stage as a standalone SVG from the header" -m "Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo"
```

### Task D16: Branch verification and handoff to Part F

Complexity: mechanical

**Files:** none changed (a report only; if a check fails, fix it in the task that owns the code and re-run this task).

**Interfaces:**
- Consumes: D1–D15.
- Produces: the verified branch `feat/m2-part-d`, and a handoff note (in the final report to the orchestrator, not a file) listing what was run, the results, the Part C differences recorded in D12–D14, and what is deferred to Part F.

- [ ] **Step 1: Every new module is gated, nothing out of scope moved.**

```bash
cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d && for m in src/api/lab1dAdapter.ts src/api/lab1dCapability.ts src/api/lab1dContract.ts src/components/Lab1dWorkbench.tsx src/components/ShellOverlay.tsx src/components/lab1dCapture.ts src/components/lab1dLayout.ts src/components/useLab1dAsset.ts src/components/useLab1dClock.ts src/state/lab1dCatalog.ts src/state/useLab1dStore.ts src/state/workbench.ts; do test "$(grep -c "\"$m\"" web/coverage-scope.json)" = 2 || echo "MISSING $m"; done; git diff --stat feat/m2-1d-lab...HEAD -- docs web/src/components/GuideDialog.tsx web/src/components/GuideDialog.test.tsx web/src/components/lab1d src/ tests/ scripts/ | tail -1; echo checked
```

Expected: only `checked` (no `MISSING`, and an empty diff stat for `docs/`, `GuideDialog`, Part C's `lab1d/` directory, Python and scripts).

- [ ] **Step 2: The web gates, the builds and the enumerator, once more on the whole branch.**

```bash
cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d/web && export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH" && npm run test && npm run typecheck && npm run build && npm run build:pages -- --outDir ../build/d16-pages --emptyOutDir && rm -rf ../build/d16-pages
```

Expected: every command exits 0 (the build prints only the existing "Some chunks are larger than 500 kB" advisory). Then repeat D5 Step 7 (the tool prints `写出 1292 个请求` and `50` one-d keys) and delete `build/d5-enumerate`.

- [ ] **Step 3: Python pins that read web sources still hold.** (D changed no Python, but `tests/test_textbook.py` reads `web/src/api/capability.ts` and `tests/test_check_script.py` pins the web gate scripts.)

Run: `cd /c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz-wt-d && uv run --locked --group docs pytest -q tests/test_textbook.py tests/test_check_script.py`
Expected: all pass (65 on the prototype; the count grows only if A/B/C added tests there).

- [ ] **Step 4: Report.** Summarise for the orchestrator: the commands of Steps 1–3 with their results; the Part C prop differences recorded in the D12–D14 commit messages (or "none"); and the "Deferred to Part F" list below, verbatim. No commit in this task.

---

## Deferred to Part F (not run in the D worktree)

Part F runs these in the main checkout after merging D and E (contracts "Shared commands", spec §7 "本地最终检查"):

1. `pwsh -NoProfile -File scripts/check.ps1`
2. `npm --prefix web run typecheck`
3. `uv run --locked --no-sync python scripts/build_pages.py` (full build: it runs the enumerator D extended; expect `写出 1292 个请求`)
4. `npm --prefix web run test:pages` — F adds the 1D titles to `web/pages-e2e/site.spec.ts` and both closed lists (`web/scripts/assert-pages-run.mjs`, `web/src/pagesGate.test.ts`); D provides the hooks it waits on (`[data-lab1d-stage][data-scene-ready]`, `span[data-status]`, `a.qv-embed-open`, 0 `<canvas>` in 1D, one `/api/one-d/catalog` per 1D page, no 3D catalogue on a 1D page).
5. `npm --prefix web run test:fullstack` — F adds the 1D step inside the existing title; D's `useLab1dAsset` measures the round trip shown as `本机往返耗时 … ms`.
6. `pwsh -NoProfile -File scripts/visual-docker.ps1 -Mode check` (Docker Desktop first) — F adds the 1D stationary title to `web/e2e/slice.spec.ts`, screenshotting `.qv-stage svg`; 3D baselines must stay unchanged (D changes no 3D pixel: the header slot appears only in the lead wrapper, and the visual suite hides `[data-chrome]`).

`npm ci` in any fresh checkout uses the portable Node 22.22.2 prefix above.

## Spec coverage (self-review)

| Spec / contract requirement | Task |
|---|---|
| D2 routes and `exp` first; one spelling for lab, enumerator, overlay | D1, D5 |
| Runtime validation reading the `tests/fixtures/visual` 1D fixtures (§7 "载荷运行时校验") | D2 |
| Payload → view model; headlines per view and scope (resolvability checked at the wire; `headlinesFor` is Part C's); contract rows incl. 耗时 (D26); walls; references | D2, D3 |
| D11 one payload per run, scrubbing never asks (frames come from the model) | D8, D10 |
| D12 49 static combinations; enumerator 1292; every 1D key matches `REQUEST_KEY` | D4, D5 |
| D15 separate store and component tree; `SceneMode` binary; workbench is store state | D6, D12, D13 |
| D16 no `WebGLGate`/`OrbitalCanvas`/3D `TimePill`/`Legend`/`SearchPill`/`useCatalogs` in 1D; 0 canvas; `sceneFailure` 3D-only; 「改看一维实验室」 | D13 |
| D17 no 1D request on a 3D page; no 3D catalogue on a 1D page | D7 (lazy 1D catalogue, the workbench set before first render), D13 (`useCatalogs` inside the 3D workbench) |
| D20 deep-link grammar; `LAB1D_FIXED_KEYS`; tolerant parse; deferral; frame only while paused; writer by workbench; 3D changes never rewrite a 1D hash | D7 |
| D23 live lattice; static index sliders; chips ≤ 3; `aria-valuetext` with N; not-precomputed reason with the nearest combination | D4, D12 (passes them to Part C's view) |
| §4.4 overlay composition and order; every overlay child `data-chrome`; 1D stage error boundary 「一维舞台无法显示」 | D11, D12 |
| §4.4 drawable area from the open chrome, recomputed on panel, media and resize changes; embed time pill compact | D9, D12 |
| §4.4 live 300 ms debounce, abort, old frame kept (dimmed by the stage); round trip measured | D8 |
| §4.4 `WorkbenchSwitch` placement, focus after switch, not in embed; styleContract geometry at 1181/1280/1600 | D14 |
| §4.4 save image as SVG, file name, copy | D15 |
| §4.4 keyboard: no new document-level shortcut | D12–D14 add none (only the existing Escape) |
| Embed 1D: stage, compact time pill, legend collapsed, status, open link with the 1D hash | D7 (`embedLabHref`), D12, D13 |
| Every new module in both coverage-scope lists | D2–D4, D6, D8–D12, D15; checked in D16 |
| `test:fullstack`/`test:pages`/visual deferred to F with exact commands | D16 |

Out of D's scope by instruction: `GuideDialog` (F), `docs/` and `quviz-figure.js` (E), the Pages/fullstack/visual specs (F).

## Contract questions

These are proposed amendments to `design/plans/2026-09-26-contracts.md`. The plan is written against the contract as it stands and against the proposals below where the contract is silent; nothing here invents a cross-part name the contract fixes.

1. **Q1 — Part C props the contract leaves open.** `Lab1dControlsView`'s `selection` and `on…`, the fields of `ExperimentOption` and `ParameterControl`, and the props of `Lab1dLegend`, `Lab1dInspectorView` and `WorkbenchSwitch` are unstated, and so is whether the controls and inspector views render their own `aside` frame. *Proposed amendment:* adopt the table "Part C props this plan assumes" verbatim under "C produces", including "the controls and inspector views render their groups/tabs only; D owns the `aside.qv-controls` and `aside#science-inspector` frames, heads, 调节 button and close button". D12–D14 each start with a reconciliation step and adapt only D's call sites if C chose otherwise.
2. **Q2 — `references`.** The 引用 tab lists `metadata.references`, but `CommonModel` has no `references`. D passes `references: readonly string[]` to `Lab1dInspectorView` from `lab1dReferences(payload)`. *Proposed amendment:* either add `references: readonly string[]` to `CommonModel` (then D fills it in `toLab1dModel`) or bless the separate prop.
3. **Q3 — who owns the clock state.** The contract puts `frame`, `playing` and `speed` in `useLab1dStore` (the URL needs them outside React) and also has `useFiniteClock` return them. D keeps the store as the truth and bridges (`useLab1dClock`), assuming: `seek(f)` clamps and leaves playback as it is; `play()` starts from the current frame; playback stops by itself on the last frame; `replay()` = frame 0 and play; `pause()` stops. *Proposed amendment:* state those five semantics under `useFiniteClock`, or make it controlled (`useFiniteClock(frameCount, fps, { frame, playing, speed, onChange })`).
4. **Q4 — `PotentialModel.asymptoteLabel` has no source.** No payload field carries the potential's asymptotes; D sets `null`. *Proposed amendment:* B adds `metadata.potential_asymptotes_hartree: [left, right]` (numbers, `null` for +∞) and C formats the label, or C drops the field.
5. **Q5 — warnings are in two places.** `OneDMetadata.warnings` and the payload's top-level `warnings` both exist; `deliberate_demo` is only in `metadata` (spec §5 also lists it at payload level). D reads the top-level `warnings` and `metadata.deliberate_demo`. *Proposed amendment:* state that the two `warnings` lists are identical, or drop one.
6. **Q6 — per-level arrays.** D's validator requires `levels[i].level == i` and every `convergence.*` / `box.*` per-level array to have `len(levels)` entries, index-aligned with `levels`. *Proposed amendment:* write "k = len(levels), index-aligned" into "Payload JSON".
7. **Q7 — `level_count`.** The infinite well exports `min(8, N)` states, which depends on Δx, so one catalogue number cannot be exact. D reads `level_count` as an upper bound when parsing links (`null` = unbounded) and brings a level beyond the payload's back to its highest after the payload arrives. *Proposed amendment:* define `level_count` as the maximum over the live lattice, or `null`.
8. **Q8 — the stage identity.** D uses the request key (`/api/one-d/<route>?exp=…&…`) as `Lab1dModel.identity`, so `[data-scene-ready]` holds it. *Proposed amendment:* name it in "C produces" (`identity` = `requestKey` of the payload's request) so F's waits can use fragments such as `exp=barrier`.
9. **Q9 — units in view models are display strings.** D's adapter turns `hartree` into `Ha`, `hbar/hartree` into `ħ/Eₕ`, `bohr^-1/2` into `bohr⁻¹ᐟ²`, `bohr^-1` into `bohr⁻¹` for `MetricModel.unit` and `SeriesModel.unit`. *Proposed amendment:* say so, so C does not convert twice.
10. **Q10 — two small additions to shared web modules.** D adds `hasStaticEntry(key)` to `web/src/api/capability.ts` and exports `REQUEST_KEY` from `web/src/api/staticCatalog.ts` (B edits that file for spec `/2`). *Proposed amendment:* list both under "D produces".
11. **Q11 — element types of the generated schema.** D derives element types by indexed access and assumes `static_values`/`live_choices` are `(number | string)[]` (pydantic `list[float | str]`). If B emits `list[float] | list[str]` (TypeScript `number[] | string[]`), D's code still compiles but D1 Step 1's reconnaissance should flag it. *Proposed amendment:* fix the element type as `float | str`.
12. **Q12 — the switch's width.** D reserves a 132 px `.qv-header-switch` slot at ≥ 1181 px (brand 192 + 12 + 132 + 8 = 344 ≤ 380 at 1181 px). *Proposed amendment:* add "`WorkbenchSwitch` is at most 132 px wide (a two-segment text switch with 32 px segments measured 121 px)" to "C produces". D14 Step 6 measures it in Chromium.
13. **Q13 — a static miss on the stage.** For a not-precomputed combination D passes `status: 'error'` with `model: null` (the reason is in the status chip and the controls notice). *Proposed amendment:* C's stage draws an empty plot for that case rather than a failure message, or the stage status gains a fourth value `'unavailable'`.

## Prototype provenance (what this plan's code was run against)

- Worktree `scratchpad/plan-wt-d` at `3e7524a`; web dependencies installed with the portable Node 22.22.2 (`npm ci`), Python with `uv sync --locked --all-groups`.
- **Stubbed inputs (not the real B/C work):** a pydantic stand-in for Part B's models (`quviz.lab1d.models`, written from "Payload JSON") and a router answering 501, used to regenerate `tests/fixtures/openapi.json` and `web/src/api/schema.gen.ts` with the project's own scripts; three hand-built fixtures (`catalog-one-d.json` with the contract's parameters, lattices, views, overlays and 49 static combinations; an infinite-well payload from a real `eigh_tridiagonal` solve at Δx = 0.25 — E₄ = 16.000000, E₇ = 30.782073 as in spec §6; a CN free-packet payload `k = 2, dx = 0.4`); Part B's `StaticSpec.one_d` parse and `spec.json` `one_d`; Part C stand-ins with the contract's exports and the proposed props.
- **Run:** every task's spec file and coverage (each new module ≥ 90/85/90/90); the whole `npm run test` (77 files, 1764 tests passed; the only failures were per-file coverage of the Part C stand-ins, which C's real modules and tests replace); `npm run typecheck`; `npm run build`; `npm run build:pages`; the enumerator tool through `vite-node` (1292 keys, 50 one-d); the intermediate states after D11, D12, D13 and D14 replayed separately (typecheck, test config and their specs); the header geometry in Chromium (brand 191 px, slot end 335 px, chip 380/410/570 px) and the stage-inset boxes at the six spec viewports with the real `lab.css`; `uv run --locked --group docs pytest -q tests/test_textbook.py tests/test_check_script.py` (65 passed).
- **Not verified:** Part B's real schema names, field optionality and fixtures (D1 Step 1 checks them; every numeric expectation in D's tests is either a spec §6 value, a value recomputed from the fixture itself, or a value of D's own formatting); Part C's real props and clock semantics (reconciliation steps in D10, D12, D13, D14); the Playwright suites (Part F); a full `build_pages.py` run (Part F).
