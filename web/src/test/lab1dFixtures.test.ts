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
    const barrier = barrierModel()
    expect(barrier.headlineIds.observable.map((id) => barrier.runMetrics.find((m) => m.id === id)?.value))
      .toEqual([0.07597, 0.07597, 0.07065])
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
