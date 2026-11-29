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
      ['actual_error', -0.0012302],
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
    const [, end] = headlinesFor(packet, 'observable', 0, 0)
    expect(end).toMatchObject({ id: 'mean_x_final', scope: 'run', reference: 38 })
  })

  it('skips ids that nothing carries and caps a view at three', () => {
    const model = { ...infiniteWellModel(), headlineIds: { levels: ['nope', 'energy', 'energy', 'energy', 'energy'] } }
    expect(headlinesFor(model, 'levels', 0, 0)).toHaveLength(3)
    expect(headlinesFor(model, 'unknown-view', 0, 0)).toEqual([])
    const packet = { ...freePacketModel(), headlineIds: { density: ['missing'] } }
    expect(headlinesFor(packet, 'density', 0, 0)).toEqual([])
    expect(headlinesFor({ ...infiniteWellModel(), levels: [] }, 'levels', 0, 0)).toEqual([])
  })

  it('prefers a selected-level measurement over a run metric, and a run metric over a series', () => {
    const well = infiniteWellModel()
    const energy = well.levels[1].metrics[0]
    const runEnergy = { ...energy, scope: 'run' as const, value: -1 }
    expect(headlinesFor({ ...well, runMetrics: [runEnergy] }, 'levels', 1, 0)[0]).toBe(energy)
    const packet = freePacketModel()
    const runMean = { ...packet.runMetrics[0], id: 'mean_x' }
    expect(headlinesFor({ ...packet, runMetrics: [runMean] }, 'density', 0, 5)[0]).toBe(runMean)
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
    expect([0, 0.001, 1000].map(formatMetricValue)).toEqual(['0.0000', '0.0010', '1.000e+3'])
    expect(formatMetricValue(5.02e-5)).toBe('5.020e-5')
    expect(formatMetricValue(Number.NaN)).toBe('—')
    expect(headlineText({ ...energy, value: Number.NaN, reference: null })).toBe('E = —')
    const [transmission] = headlinesFor(barrierModel(), 'observable', 0, 0)
    expect(headlineText(transmission)).toBe('P_T = 0.0760（动量平均透射率 0.0760）')
  })

  it('qualifies run values of an evolution with the end of the run, and nothing else', () => {
    const packet = freePacketModel()
    const [, end] = headlinesFor(packet, 'observable', 0, 0)
    expect(headlineQualifier(packet, end)).toBe('截至 t = 12.00 ħ/Eₕ')
    const [mean] = headlinesFor(packet, 'density', 0, 0)
    expect(headlineQualifier(packet, mean)).toBeNull()
    const well = infiniteWellModel()
    expect(headlineQualifier(well, { ...well.levels[0].metrics[0], scope: 'run' })).toBeNull()
  })

  it('names units the way the lab prints them', () => {
    expect(['bohr', 'Ha', 'ħ/Eₕ', 'bohr⁻¹ᐟ²', 'bohr⁻¹', 'furlong', null].map(unitLabel)).toEqual([
      'bohr',
      'Ha',
      'ħ/Eₕ',
      'bohr⁻¹ᐟ²',
      'bohr⁻¹',
      'furlong',
      '',
    ])
    expect(VIEW_LABELS.diagnostics).toBe('守恒诊断')
    for (const [wire, display] of [['bohr/(hbar/hartree)', 'bohr·Eₕ/ħ'], ['(hbar/hartree)^-1', 'Eₕ/ħ']]) {
      expect(unitLabel(wire)).toBe(display)
      expect(unitLabel(display)).toBe(display)
    }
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
    const level = ringModel().levels[0]
    const current = { ...level.metrics[1], reference: 123 }
    expect(referenceEnergy({ ...level, metrics: [current, ...level.metrics] })).toBe(0)
  })

  it('snaps slider values onto the live lattice as plain decimals', () => {
    expect(snapToLattice(0.30000000000000004, 0.2, 5, 0.1)).toBe(0.3)
    expect(snapToLattice(0.26, 0.25, 3, 0.25)).toBe(0.25)
    expect(snapToLattice(99, -6, 6, 0.5)).toBe(6)
    expect(snapToLattice(-7, -6, 6, 0.5)).toBe(-6)
    expect(snapToLattice(1.2345, 0, 3, 0.05)).toBe(1.25)
    expect(snapToLattice(0.06, 0, 1, 0.0625)).toBe(0.0625)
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
