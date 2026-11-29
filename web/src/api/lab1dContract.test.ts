import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'

import {
  checkOneDSelection,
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
    ['a missing evolution frame', (copy) => (copy[5].frame_count = 120), 'catalog[5].frame_count'],
    ['levels on an evolution', (copy) => (copy[5].level_count = 3), 'catalog[5].level_count'],
    ['frames on a stationary experiment', (copy) => (copy[0].frame_count = 121), 'catalog[0].frame_count'],
    ['a default view it does not offer', (copy) => (copy[0].default_view = 'budget'), 'catalog[0].default_view'],
    ['half a live lattice', (copy) => (copy[0].parameters[0].live_step = null), 'catalog[0].parameters[0]'],
    ['a lattice and choices at once', (copy) => (copy[0].parameters[0].live_choices = [1, 2]), 'catalog[0].parameters[0]'],
    ['a missing live domain', (copy) => Object.assign(copy[0].parameters[0], { live_min: null, live_max: null, live_step: null }), 'catalog[0].parameters[0]'],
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
    ['an unknown demonstration warning', (copy) => (copy.metadata.deliberate_demo.warning_ids = ['unknown']), 'metadata.deliberate_demo.warning_ids[0]'],
    ['a different warning echoed in metadata', (copy) => (copy.metadata.warnings[0].text += '？'), 'warnings'],
    ['a missing warning', (copy) => copy.warnings.pop(), 'warnings'],
    ['an incompatible energy unit', (copy) => (copy.metadata.units.energy = 'eV'), 'metadata.units.energy'],
    ['a display grid that is not increasing', (copy) => (copy.x_bohr[1] = copy.x_bohr[0]), 'x_bohr[1]'],
    ['a potential of the wrong length', (copy) => copy.potential_hartree.pop(), 'potential_hartree'],
    ['a wavefunction one node short', (copy) => copy.levels[0].psi_real.pop(), 'levels[0].psi_real'],
    ['a non-finite energy', (copy) => (copy.levels[1].energy_hartree = Number.NaN), 'levels[1].energy_hartree'],
    ['levels out of order', (copy) => (copy.levels[1].level = 2), 'levels[1].level'],
    ['an unknown reference kind', (copy) => (copy.levels[0].metrics[0].reference_kind = '猜测'), 'levels[0].metrics[0].reference_kind'],
    ['a run metric in a level', (copy) => (copy.levels[0].metrics[0].scope = 'run'), 'levels[0].metrics[0].scope'],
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

  it('accepts nullable measurements while requiring measured headlines on every applicable level', () => {
    const missingOrder = (copy: Json) => {
      copy.levels[0].metrics = copy.levels[0].metrics.filter((metric: Json) => metric.id !== 'observed_order')
    }
    expect(rejection(parseOneDStationaryPayload, mutated(STATIONARY, missingOrder)).path).toBe('headline_metric_ids.convergence')
    expect(() => parseOneDStationaryPayload(mutated(STATIONARY, (copy) => {
      missingOrder(copy)
      copy.convergence.observed_order[0] = null
      copy.convergence.point_sampling = {
        observed_order: copy.convergence.observed_order,
        energies_hartree: copy.convergence.energies_hartree,
      }
    }))).not.toThrow()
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
    ['a wrong total step count', (copy) => (copy.metadata.steps++), 'metadata.steps'],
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

  it('allows a missing beat_period only for the single-eigenstate evolution', () => {
    const oneState = mutated(EVOLUTION, (copy) => {
      copy.metadata.experiment = 'well-superposition'
      copy.metadata.parameters = [{ id: 'states', value: '1' }]
      copy.headline_metric_ids.observable = ['beat_period']
    })
    expect(() => parseOneDEvolutionPayload(oneState)).not.toThrow()
    const twoStates = mutated(oneState, (copy) => { copy.metadata.parameters[0].value = '1-2' })
    expect(rejection(parseOneDEvolutionPayload, twoStates).path).toBe('headline_metric_ids.observable')
  })
})

describe('selection and catalogue provenance', () => {
  const experiment = parseOneDCatalog(CATALOG)[0]
  const stationary = parseOneDStationaryPayload(STATIONARY)
  const values = { width: 2, dx: 0.25 }

  it.each<[string, (copy: typeof stationary) => void, string]>([
    ['another experiment', (copy) => { copy.metadata.experiment = 'ring' }, 'metadata.experiment'],
    ['different parameters', (copy) => { copy.metadata.parameters[0].value = 4 }, 'metadata.parameters'],
    ['incomplete parameters', (copy) => { copy.metadata.parameters.pop() }, 'metadata.parameters'],
    ['reordered parameters', (copy) => { copy.metadata.parameters.reverse() }, 'metadata.parameters'],
    ['reordered headlines', (copy) => { copy.headline_metric_ids.levels.reverse() }, 'headline_metric_ids'],
    ['missing headlines', (copy) => { copy.headline_metric_ids.levels.pop() }, 'headline_metric_ids'],
    ['a missing view', (copy) => { delete copy.headline_metric_ids.levels }, 'headline_metric_ids'],
  ])('rejects %s', (_name, change, path) => {
    const copy = structuredClone(stationary)
    change(copy)
    expect(() => checkOneDSelection(copy, experiment, values)).toThrow(`一维载荷 ${path}`)
  })
})
