import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'

import {
  contractRows,
  displayUnit,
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
  const model = toLab1dModel(STATIONARY, STATIONARY_KEY)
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
    const edit = toLab1dModel(noReference, STATIONARY_KEY)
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
    const edit = toLab1dModel(withBox, STATIONARY_KEY)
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

  it('writes the scene-contract rows in the spec §4.4 order', () => {
    expect(model.contract.map((row) => row.label)).toEqual([
      '边界',
      '计算盒',
      '格点数 N',
      'Δx',
      '显示步长',
      '取势规则',
      '跳变在格点上',
      '本征求解器',
      '参照种类',
    ])
    const row = (label: string): string => model.contract.find((entry) => entry.label === label)?.value ?? ''
    expect(row('边界')).toBe('Dirichlet（ψ = 0）；左：无限高墙，右：无限高墙')
    expect(row('计算盒')).toBe('[-1.0000, 1.0000 bohr]，盒长 2.0000 bohr')
    expect(row('格点数 N')).toBe(String(STATIONARY.metadata.points))
    expect(row('Δx')).toBe('0.2500 bohr')
    expect(row('跳变在格点上')).toBe('无跳变')
    expect(row('本征求解器')).toBe('三对角本征求解（eigh_tridiagonal）')
    expect(row('参照种类')).toContain('解析解')
  })
})

describe('toLab1dModel: an evolution payload', () => {
  const model = toLab1dModel(EVOLUTION, EVOLUTION_KEY)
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

  it('adds the time-stepping rows', () => {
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
      '参照种类',
    ])
    const row = (label: string): string => model.contract.find((entry) => entry.label === label)?.value ?? ''
    expect(row('边界')).toBe('Dirichlet（ψ = 0）；左：计算盒壁，右：计算盒壁')
    expect(row('格式')).toBe('Crank–Nicolson（推进 H − E_ref）')
    expect(row('帧数')).toBe('121（f = 0…120）')
  })
})

describe('the small helpers', () => {
  it('prints the wire units the way the lab does, and passes unknown ones through', () => {
    expect(['bohr', 'hartree', 'hbar/hartree', 'bohr^-1/2', 'bohr^-1', 'bohr/(hbar/hartree)', '(hbar/hartree)^-1', 'rad', null, undefined].map(displayUnit)).toEqual([
      'bohr',
      'Ha',
      'ħ/Eₕ',
      'bohr⁻¹ᐟ²',
      'bohr⁻¹',
      'bohr·Eₕ/ħ',
      'Eₕ/ħ',
      'rad',
      null,
      null,
    ])
  })

  it('names a periodic grid, a stepped potential and the references', () => {
    const ring: OneDStationaryPayload = edited(STATIONARY, (copy) => {
      copy.convergence = null
      copy.metadata.boundary = 'periodic'
      copy.metadata.walls = { left: 'periodic', right: 'periodic' }
      copy.potential_knots = { x_bohr: [-0.5, -0.5], v_hartree: [0, -10] }
      copy.metadata.jumps_on_nodes = false
      copy.trust = []
      copy.metrics = []
      copy.levels = copy.levels.map((level) => ({ ...level, metrics: [] }))
    })
    const rows = contractRows(ring)
    const row = (label: string): string => rows.find((entry) => entry.label === label)?.value ?? ''
    expect(row('边界')).toBe('周期（两端相接）；左：两端相接，右：两端相接')
    expect(row('计算盒')).toContain('bohr)')
    expect(row('本征求解器')).toBe('循环矩阵本征求解，简并对内按对称性定标')
    expect(row('跳变在格点上')).toBe('否')
    expect(row('参照种类')).toBe('无')
    expect(lab1dReferences(STATIONARY)).toBe(STATIONARY.metadata.references)
    const stepped = toLab1dModel(ring, STATIONARY_KEY)
    expect(stepped.potential.knots).toEqual({ x: [-0.5, -0.5], v: [0, -10] })
    expect(stepped).toMatchObject({ convergence: null, budget: null })
  })

  it('reads the reference kinds of an evolution run from its series too', () => {
    const quiet: OneDEvolutionPayload = edited(EVOLUTION, (copy) => {
      copy.metrics = []
      copy.trust = []
      copy.series = copy.series.map((series) => ({ ...series, reference_kind: '无' as const }))
    })
    expect(contractRows(quiet).find((row) => row.label === '参照种类')?.value).toBe('无')
  })
})
