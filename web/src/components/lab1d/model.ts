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

/** Attoseconds per atomic unit of time ħ/Eₕ (CODATA 2018: 2.4188843265857e-17 s). */
export const ATTOSECONDS_PER_AU = 24.188843265857

/** Preserve display units and typeset compound atomic units arriving in wire notation. */
export function unitLabel(unit: string | null): string {
  if (unit === 'bohr/(hbar/hartree)') return 'bohr·Eₕ/ħ'
  if (unit === '(hbar/hartree)^-1') return 'Eₕ/ħ'
  return unit ?? ''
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
  const ids = model.headlineIds[view] ?? []
  const levelMetrics = model.kind === 'stationary' ? (selectedLevel(model, level)?.metrics ?? []) : []
  const found: MetricModel[] = []
  for (const id of ids) {
    const metric = levelMetrics.find((item) => item.id === id) ?? model.runMetrics.find((item) => item.id === id)
    if (metric !== undefined) {
      found.push(metric)
    } else if (model.kind === 'evolution') {
      const series = seriesById(model, id)
      if (series) found.push(frameMetric(series, clampFrame(model, frame)))
    }
    if (found.length === 3) break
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

/** Only the energy metric carries the selected level's energy reference. */
export function referenceEnergy(level: LevelModel): number | null {
  return level.metrics.find((metric) => metric.id === 'energy')?.reference ?? null
}

/**
 * Snap a slider value onto a live lattice and return it as a plain decimal:
 * 0.30000000000000004 → 0.3, and out-of-range values clamp. Request keys spell
 * numbers with String(value), so a float-dusted value would miss its key.
 */
export function snapToLattice(value: number, min: number, max: number, step: number): number {
  if (!(step > 0) || !Number.isFinite(value)) return min
  const index = Math.round((Math.min(max, Math.max(min, value)) - min) / step)
  return Math.min(max, Number((min + index * step).toPrecision(15)))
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
