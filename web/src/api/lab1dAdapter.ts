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
  'bohr/(hbar/hartree)': 'bohr·Eₕ/ħ',
  '(hbar/hartree)^-1': 'Eₕ/ħ',
  hartree: 'Ha',
  'hbar/hartree': 'ħ/Eₕ',
  'bohr^-1/2': 'bohr⁻¹ᐟ²',
  'bohr^-1': 'bohr⁻¹',
}

export function displayUnit(unit: string | null | undefined): string | null {
  if (unit === null || unit === undefined) return null
  return Object.hasOwn(DISPLAY_UNITS, unit) ? DISPLAY_UNITS[unit] : unit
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

export function isEvolutionPayload(payload: OneDPayload): payload is OneDEvolutionPayload {
  return 'times_au' in payload
}

function metricModel(metric: OneDMetric): MetricModel {
  return {
    id: metric.id,
    label: metric.label,
    unit: displayUnit(metric.unit),
    value: metric.value,
    reference: metric.reference,
    referenceKind: metric.reference_kind,
    error: metric.error,
    threshold: metric.threshold,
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
    reference: series.reference_values,
    referenceKind: series.reference_kind,
    threshold: series.threshold,
  }
}

function levelModel(level: OneDLevel): LevelModel {
  return {
    level: level.level,
    label: level.label,
    energy: level.energy_hartree,
    psiReal: level.psi_real,
    psiImag: level.psi_imag,
    nodes: level.nodes,
    turningPoints: level.turning_points_bohr,
    classification: level.classification,
    boxFlag: level.box_flag,
    metrics: level.metrics.map(metricModel),
  }
}

/** The signed error is unavailable on levels without a reference. */
const difference = (a: number, b: number | null): number | null =>
  b === null ? null : a - b

function convergenceModel(payload: OneDStationaryPayload): ConvergenceModel | null {
  const convergence = payload.convergence
  if (convergence === null) return null
  const reference = convergence.reference_hartree
  const point = convergence.point_sampling
  return {
    dx: convergence.dx_bohr,
    levels: payload.levels.map((level, k) => ({
      level: level.level,
      label: level.label,
      // True error: against the continuum reference (analytic, root, ...).
      trueErrors: convergence.energies_hartree.map((row) => difference(row[k], reference[k])),
      // Richardson estimate: against the extrapolated value.
      estimates: convergence.energies_hartree.map((row) => difference(row[k], convergence.richardson_hartree[k])),
      order: convergence.observed_order[k],
    })),
    pointSampling:
      point === null
        ? null
        : payload.levels.map((level, k) => ({
            level: level.level,
            errors: point.energies_hartree.map((row) => difference(row[k], reference[k])),
            order: point.observed_order[k],
          })),
  }
}

/** Only where a computational box was doubled (spec §4.4 budget view). */
function budgetModel(payload: OneDStationaryPayload): BudgetModel | null {
  const convergence = payload.convergence
  const box = payload.box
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
export function contractRows(payload: OneDPayload): { label: string; value: string }[] {
  const meta = payload.metadata
  const length = meta.x_max_bohr - meta.x_min_bohr
  const rightBracket = meta.boundary === 'periodic' ? ')' : ']'
  const rows: { label: string; value: string }[] = [
    { label: '边界', value: `${BOUNDARY_TEXT[meta.boundary]}；左：${WALL_TEXT[meta.walls.left]}，右：${WALL_TEXT[meta.walls.right]}` },
    { label: '计算盒', value: `[${formatFinite(meta.x_min_bohr, { kind: 'magnitude', digits: 4 })}, ${bohr(meta.x_max_bohr)}${rightBracket}，盒长 ${bohr(length)}` },
    { label: '格点数 N', value: String(meta.points) },
    { label: 'Δx', value: bohr(meta.dx_bohr) },
    { label: '显示步长', value: `每 ${meta.display_stride} 个节点取 1 个显示点` },
    { label: '取势规则', value: SAMPLING_TEXT[meta.potential_sampling] },
    {
      label: '跳变在格点上',
      value: payload.potential_knots === null ? '无跳变' : meta.jumps_on_nodes ? '是' : '否',
    },
  ]
  if (isEvolutionPayload(payload)) {
    const run = payload.metadata
    rows.push(
      { label: '格式', value: SCHEME_TEXT[run.scheme!] },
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
  rows.push({ label: '参照种类', value: referenceKinds(payload) })
  return rows
}

/** The bibliography keys the 引用 tab lists (contracts: `metadata.references`). */
export function lab1dReferences(payload: OneDPayload): readonly string[] {
  return payload.metadata.references
}

/**
 * The view model C's stage, inspector, legend and time pill draw.
 * `identity` is the request key the payload answers.
 */
export function toLab1dModel(payload: OneDPayload, identity: string): Lab1dModel {
  const meta = payload.metadata
  const knots = payload.potential_knots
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
      meta.deliberate_demo === null
        ? null
        : { warningIds: meta.deliberate_demo.warning_ids, note: meta.deliberate_demo.note },
    signConvention: meta.sign_convention,
    contract: contractRows(payload),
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
      firstEdgeFrame: payload.first_edge_frame,
      stepsPerFrame: payload.metadata.substeps_per_frame,
      dt: payload.metadata.dt_au,
      referenceDensity: payload.reference_density,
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
