import { readFileSync } from 'node:fs'
import { afterEach, describe, expect, it } from 'vitest'

import { hasStaticEntry, NOT_PRECOMPUTED_DETAIL, setStaticCatalog } from './capability'
import {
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
    expect(width).toHaveLength(39)
    expect([width[0], width[1], width.at(-1)]).toEqual([1, 1.5, 20])
    expect(liveOptions(parameter('harmonic-oscillator', 'box'))).toEqual(Array.from({ length: 18 }, (_, i) => i + 3))
    expect(liveOptions(parameter('finite-well', 'box'))).toEqual(Array.from({ length: 44 }, (_, i) => i + 4))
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
    expect(width).toMatchObject({ id: 'width', domain: { kind: 'lattice', min: 1, max: 20, step: 0.5 }, value: 2, unit: 'bohr' })
    expect(dx).toMatchObject({ id: 'dx', domain: { kind: 'values', values: parameter('infinite-well', 'dx').live_choices }, value: 0.0625 })
    expect(dx.valueTexts?.[2]).toBe(`${parameter('infinite-well', 'dx').label} = 0.0625 bohr（N = 31）`)
  })

  it('offers the static values by index on the static site, as chips when there are 3 or fewer', () => {
    const entry = experiment('harmonic-oscillator')
    const controls = parameterControls(entry, { omega: 1, box: 10, dx: 0.02 }, true)
    expect(controls.map((control) => [control.id, control.domain, control.value])).toEqual([
      ['omega', { kind: 'values', values: [1] }, 1],
      ['box', { kind: 'values', values: [3, 10] }, 10],
      ['dx', { kind: 'values', values: [0.4, 0.1, 0.02] }, 0.02],
    ])
    // N = 2X / Δx - 1 for a ±X box.
    expect(controls[2].valueTexts?.[2]).toBe(`${parameter('harmonic-oscillator', 'dx').label} = 0.02 bohr（N = 999）`)
  })

  it('keeps an unstored value selected and leaves N out where no box length is a parameter', () => {
    const [width] = parameterControls(experiment('infinite-well'), { width: 3, dx: 0.25 }, true)
    expect(width).toMatchObject({ value: 3, domain: { kind: 'values', values: [2] } })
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
    expect(basis.value).toBe(parameter('ring', 'basis').default)
    expect(basis.unit).toBeNull()
  })

  it('lists the experiments in catalogue order', () => {
    const { title, summary } = experiment('barrier')
    expect(experimentOptions(CATALOG)[9]).toEqual({ id: 'barrier', title, summary, chapter: 17, kind: 'evolution' })
  })
})

describe('lab1dAvailability', () => {
  it('always answers "available" live: the server is the judge there', () => {
    expect(hasStaticEntry('/api/one-d/catalog')).toBe(false)
    expect(lab1dAvailability(experiment('infinite-well'), { width: 3.5, dx: 0.0078125 })).toEqual({ status: 'available' })
  })

  it('only suggests combinations that are actually installed', () => {
    const entry = experiment('infinite-well')
    const site = staticSite()
    const key = keyOf(entry, { width: 2, dx: 0.25 })
    setStaticCatalog({ ...site, entries: { [key]: site.entries[key] } })
    expect(lab1dAvailability(entry, { width: 2, dx: 0.125 })).toEqual({
      status: 'not_precomputed',
      reason: `${NOT_PRECOMPUTED_DETAIL}最近的预计算组合：阱宽 L = 2 bohr，网格间距 Δx = 0.25 bohr。`,
    })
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
