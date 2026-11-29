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
import type { OneDValues } from './requests'
import type { OneDEvolutionPayload, OneDExperiment, OneDLevel, OneDPayload, OneDStationaryPayload, OneDWarning } from './types'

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

function warningIdsAt(value: unknown, path: string): void {
  array(value, path).forEach((id, i) => member(id, `${path}[${i}]`, ONE_D_WARNING_IDS))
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
  if (latticeCount === 0 && !choices?.length) fail(path, '必须给出实时格点或非空的 live_choices。')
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
  if (raw.kind === 'evolution') {
    integer(raw.frame_count, `${path}.frame_count`, ONE_D_FRAME_COUNT, ONE_D_FRAME_COUNT)
    if (raw.level_count !== null) fail(`${path}.level_count`, '演化实验必须为 null。')
  } else {
    if (raw.frame_count !== null) fail(`${path}.frame_count`, '定态实验必须为 null。')
    if (raw.level_count !== null) integer(raw.level_count, `${path}.level_count`, 1)
  }
  array(raw.deliberate_demos, `${path}.deliberate_demos`).forEach((item, index) => {
    const demo = record(item, `${path}.deliberate_demos[${index}]`)
    array(demo.combination, `${path}.deliberate_demos[${index}].combination`).forEach((pair, at) => {
      const entry = record(pair, `${path}.deliberate_demos[${index}].combination[${at}]`)
      text(entry.id, `${path}.deliberate_demos[${index}].combination[${at}].id`)
      scalarValue(entry.value, `${path}.deliberate_demos[${index}].combination[${at}].value`)
    })
    warningIdsAt(demo.warning_ids, `${path}.deliberate_demos[${index}].warning_ids`)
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

function metricAt(value: unknown, path: string, scope: 'level' | 'run'): string {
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
  member(raw.scope, `${path}.scope`, [scope])
  return id
}

function metricsAt(value: unknown, path: string, scope: 'level' | 'run' = 'run'): string[] {
  return array(value, path).map((item, index) => metricAt(item, `${path}[${index}]`, scope))
}

function warningsAt(value: unknown, path: string): OneDWarning[] {
  return array(value, path).map((item, index) => {
    const raw = record(item, `${path}[${index}]`)
    return {
      id: member(raw.id, `${path}[${index}].id`, ONE_D_WARNING_IDS),
      text: text(raw.text, `${path}[${index}].text`),
    }
  })
}

function checkWarnings(payload: RawRecord, metadata: RawRecord): void {
  const warnings = warningsAt(payload.warnings, 'warnings')
  const echoed = warningsAt(metadata.warnings, 'metadata.warnings')
  if (warnings.length !== echoed.length || warnings.some((item, i) => item.id !== echoed[i].id || item.text !== echoed[i].text)) {
    fail('warnings', '必须与 metadata.warnings 的顺序和内容一致。')
  }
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
  for (const [field, literal] of Object.entries({
    length: 'bohr', energy: 'hartree', time: 'hbar/hartree', wavefunction: 'bohr^-1/2', particle: 'electron',
  })) member(units[field], `${path}.units.${field}`, [literal])
  member(raw.boundary, `${path}.boundary`, ['dirichlet', 'periodic'] as const)
  if (raw.scheme !== null) member(raw.scheme, `${path}.scheme`, ['crank-nicolson', 'split-operator'] as const)
  const xMin = finite(raw.x_min_bohr, `${path}.x_min_bohr`)
  if (!(finite(raw.x_max_bohr, `${path}.x_max_bohr`) > xMin)) fail(`${path}.x_max_bohr`, '必须大于 x_min_bohr。')
  integer(raw.points, `${path}.points`, 3)
  if (!(finite(raw.dx_bohr, `${path}.dx_bohr`) > 0)) fail(`${path}.dx_bohr`, '必须为正。')
  integer(raw.display_stride, `${path}.display_stride`, 1)
  member(raw.potential_sampling, `${path}.potential_sampling`, ['point', 'cell-average'] as const)
  flag(raw.jumps_on_nodes, `${path}.jumps_on_nodes`)
  text(raw.sign_convention, `${path}.sign_convention`)
  const walls = record(raw.walls, `${path}.walls`)
  member(walls.left, `${path}.walls.left`, WALL_KINDS)
  member(walls.right, `${path}.walls.right`, WALL_KINDS)
  textList(raw.references, `${path}.references`)
  if (raw.deliberate_demo !== null) {
    const demo = record(raw.deliberate_demo, `${path}.deliberate_demo`)
    warningIdsAt(demo.warning_ids, `${path}.deliberate_demo.warning_ids`)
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

/** Require each declared id in the metrics/series available for this selection. */
function headlinesResolve(headlines: Record<string, string[]>, known: ReadonlySet<string>): void {
  for (const [view, ids] of Object.entries(headlines)) {
    for (const id of ids) {
      if (!known.has(id)) fail(`headline_metric_ids.${view}`, `的 ${id} 不对应任何指标或序列。`)
    }
  }
}

/** A nullable measurement has no chip for that level, but retains its catalogue headline id. */
function optionalLevelHeadlines(level: OneDLevel, payload: OneDStationaryPayload, minPotential: number): string[] {
  const ladder = payload.convergence
  const index = level.level
  const missing: string[] = []
  if (level.energy_hartree - minPotential <= 1e-12) missing.push('half_wave_points')
  if (ladder?.observed_order[index] == null) missing.push('observed_order')
  if (ladder?.point_sampling?.observed_order[index] == null) missing.push('point_order')
  if (ladder?.reference_hartree[index] == null) missing.push('actual_error', 'decay_length')
  if (level.classification === 'box') missing.push('forbidden_probability', 'decay_length')
  return missing
}

/** Ensure a valid response answers this exact request before publishing its identity to the stage. */
export function checkOneDSelection<T extends OneDPayload>(payload: T, entry: OneDExperiment, values: OneDValues): T {
  if (payload.metadata.experiment !== entry.id) fail('metadata.experiment', '必须与请求的实验一致。')
  const echo = payload.metadata.parameters
  if (echo.length !== entry.parameters.length || entry.parameters.some(({ id }, i) => echo[i].id !== id || echo[i].value !== values[id])) {
    fail('metadata.parameters', '必须与请求参数的顺序和值一致。')
  }
  const headlines = payload.headline_metric_ids
  const declared = Object.entries(entry.headline_metric_ids)
  if (Object.keys(headlines).length !== declared.length || declared.some(([view, ids]) =>
    !Object.hasOwn(headlines, view) || ids.length !== headlines[view].length || ids.some((id, i) => id !== headlines[view][i])
  )) {
    fail('headline_metric_ids', '必须与实验目录的视图和题注数一致。')
  }
  return payload
}

/** `/api/one-d/stationary`. */
export function parseOneDStationaryPayload(raw: unknown): OneDStationaryPayload {
  const payload = record(raw, 'stationary')
  const metadata = metadataAt(payload.metadata, 'metadata')
  if (metadata.scheme !== null) fail('metadata.scheme', '定态载荷必须为 null。')
  const points = gridAt(payload)
  const levels = array(payload.levels, 'levels')
  if (levels.length === 0) fail('levels', '必须至少有一个能级。')
  const levelMetrics: string[][] = []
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
    levelMetrics.push(metricsAt(level.metrics, `${path}.metrics`, 'level'))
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
  const runMetrics = metricsAt(payload.metrics, 'metrics')
  metricsAt(payload.trust, 'trust')
  checkWarnings(payload, metadata)
  const headlines = headlinesAt(payload.headline_metric_ids, 'headline_metric_ids')
  const stationary = payload as unknown as OneDStationaryPayload
  const minPotential = Math.min(...stationary.potential_hartree)
  for (const level of stationary.levels) {
    const optional = optionalLevelHeadlines(level, stationary, minPotential)
    headlinesResolve(headlines, new Set([...runMetrics, ...levelMetrics[level.level], ...optional]))
  }
  return stationary
}

/** `/api/one-d/evolution`. */
export function parseOneDEvolutionPayload(raw: unknown): OneDEvolutionPayload {
  const payload = record(raw, 'evolution')
  const metadata = metadataAt(payload.metadata, 'metadata')
  if (metadata.scheme === null) fail('metadata.scheme', '演化载荷必须给出格式。')
  if (!(finite(metadata.dt_au, 'metadata.dt_au') > 0)) fail('metadata.dt_au', '必须为正。')
  const substeps = integer(metadata.substeps_per_frame, 'metadata.substeps_per_frame', 1)
  const steps = (ONE_D_FRAME_COUNT - 1) * substeps
  integer(metadata.steps, 'metadata.steps', steps, steps)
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
  checkWarnings(payload, metadata)
  // A single stationary eigenstate has no beating period.
  if (metadata.experiment === 'well-superposition' &&
      (metadata.parameters as OneDEvolutionPayload['metadata']['parameters']).some(({ id, value }) => id === 'states' && value === '1')) {
    known.add('beat_period')
  }
  headlinesResolve(headlinesAt(payload.headline_metric_ids, 'headline_metric_ids'), known)
  if (payload.reference_density !== null) rows(payload.reference_density, 'reference_density', ONE_D_FRAME_COUNT, points)
  return payload as unknown as OneDEvolutionPayload
}
