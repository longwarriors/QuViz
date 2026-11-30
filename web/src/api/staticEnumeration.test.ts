import { readFileSync } from 'node:fs'
import { afterEach, describe, expect, it } from 'vitest'

import { nextTimeAu, selectSceneRequestInputs, type SceneInputSource } from '../components/sceneRequest'
import { useSceneStore } from '../state/useSceneStore'
import { playbackFrameCount, planSceneRequest, setStaticCatalog, STATIC_A_MU, type SceneRequestInputs } from './capability'
import { parseSuperpositionCatalog } from './client'
import { lab1dAvailability, staticCombinations } from './lab1dCapability'
import { parseOneDCatalog } from './lab1dContract'
import { parseRadialCatalog, parseTwoDCatalog } from './m3Client'
import { parseStaticManifest, parseStaticSpec, REQUEST_KEY, type StaticManifest } from './staticCatalog'
import {
  buildStaticRequestsFile,
  enumerateStaticRequests,
  STATIC_REQUESTS_FORMAT,
  STATIC_SUPERPOSITION_BASIS,
} from './staticEnumeration'

const readJson = (relative: string): unknown =>
  JSON.parse(readFileSync(new URL(relative, import.meta.url), 'utf-8'))

const RAW_SPEC = readJson('../../tools/fixtures/spec.json')
const RAW_ORBITALS = readJson('../../../tests/fixtures/visual/catalog-orbitals.json')
const RAW_SUPERPOSITIONS = readJson('../../../tests/fixtures/visual/catalog-superposition.json')
const RAW_ONE_D = readJson('../../../tests/fixtures/visual/catalog-one-d.json')
const RAW_RADIAL = readJson('../../../tests/fixtures/visual/catalog-radial.json')
const RAW_TWO_D = readJson('../../../tests/fixtures/visual/catalog-two-d.json')
const SPEC = parseStaticSpec(RAW_SPEC)
const SUPERPOSITIONS = parseSuperpositionCatalog(RAW_SUPERPOSITIONS)
const ONE_D = parseOneDCatalog(RAW_ONE_D)
const RADIAL = parseRadialCatalog(RAW_RADIAL)
const TWO_D = parseTwoDCatalog(RAW_TWO_D)
const encoded = (terms: string): string => new URLSearchParams({ terms }).toString().slice('terms='.length)
const termsOf = (id: string): string => {
  const found = SUPERPOSITIONS.find((entry) => entry.id === id)
  if (found === undefined) throw new Error(`no preset ${id}`)
  return found.terms
}

const REQUESTS = enumerateStaticRequests(SPEC, SUPERPOSITIONS, ONE_D, RADIAL, TWO_D)

function manifestFor(keys: readonly string[]): StaticManifest {
  return {
    format: 'quviz-static/1',
    version: '0000000000000000',
    spec: SPEC,
    entries: Object.fromEntries(
      keys.map((key) => [
        key,
        { file: 'files/000000000000000000000000.json', status: 200, content_type: 'application/json', headers: {} },
      ]),
    ),
  }
}

/** What the running app would plan: the store's real defaults plus a patch. */
const STORE = useSceneStore.getInitialState()
const runtimeInputs = (patch: Partial<SceneInputSource>): SceneRequestInputs =>
  selectSceneRequestInputs({ ...STORE, ...patch })

afterEach(() => {
  setStaticCatalog(null)
})

describe('enumerateStaticRequests', () => {
  it('lists the catalogues, every metadata request and every precomputed cell, sorted and unique', () => {
    expect(REQUESTS).toEqual([...new Set(REQUESTS)].sort())
    // 2 catalogues + 60 metadata (30 states x 2 bases) + 60 point clouds
    // + 56 isosurfaces (3s and 4s refused in both bases) + 720 slices
    // (60 states x 3 planes x 4 observables) + 20 streamline sets (complex, m != 0)
    // + 324 superposition requests ((28 + 1 + 24 + 1) frames x (1 isosurface + 4 xz slices + 1 streamline set))
    // + the 1D catalogue + 49 static 1D combinations (22 stationary + 27 evolution, spec §6)
    // + the radial catalogue + 16 radial combinations
    // + the 2D catalogue + 8 2D combinations x 2 (metadata + QV2D field).
    expect(REQUESTS).toHaveLength(1326)
  })

  it('spells the exact keys the static site will look up', () => {
    const iso3dz2 = encoded(termsOf('1s-3dz2'))
    const iso1s2pz = encoded(termsOf('1s-2pz'))
    for (const key of [
      '/api/orbitals/catalog',
      '/api/superposition/catalog',
      '/api/orbitals/point-cloud?n=2&l=1&m=0&z=1&basis=real&samples=28000&seed=7',
      '/api/orbitals/metadata?n=2&l=1&m=0&z=1&basis=real',
      '/api/orbitals/isosurface?n=4&l=3&m=0&z=1&basis=real&resolution=81&probability_mass=0.9',
      '/api/orbitals/slice?n=4&l=0&m=0&z=1&basis=complex&resolution=97&a_mu=1&plane=yz&observable=phase',
      `/api/superposition/slice?terms=${iso3dz2}&time=5.8&resolution=103&basis=complex&z=1&a_mu=1&plane=xz&observable=wavefunction_imag`,
      `/api/superposition/current-field?terms=${iso3dz2}&time=0&seed_count=24&basis=complex&z=1&a_mu=1`,
      `/api/superposition/isosurface?terms=${iso1s2pz}&time=16.2&resolution=65&basis=complex&z=1&a_mu=1&probability_mass=0.9`,
    ]) {
      expect(REQUESTS, key).toContain(key)
    }
  })

  it('skips what the physics refuses and what the spec leaves out', () => {
    expect(REQUESTS.filter((key) => key.startsWith('/api/orbitals/isosurface?n=3&l=0'))).toEqual([])
    expect(REQUESTS.filter((key) => key.startsWith('/api/orbitals/current-field?') && key.includes('basis=real'))).toEqual([])
    expect(REQUESTS.filter((key) => key.startsWith('/api/superposition/slice?') && !key.includes('plane=xz'))).toEqual([])
    const degenerate = REQUESTS.filter((key) => key.includes(encoded(termsOf('2s-2pz'))))
    expect(degenerate).toHaveLength(6)
    expect(degenerate.every((key) => key.includes('&time=0&'))).toBe(true)
  })

  it('refuses a spec preset the server catalogue does not list', () => {
    expect(() => enumerateStaticRequests(SPEC, SUPERPOSITIONS.slice(1), ONE_D, RADIAL, TWO_D)).toThrow(
      '静态目录规格引用了服务端目录中不存在的叠加态预设 1s-2pz。',
    )
  })

  it('uses the store defaults no control changes', () => {
    expect(STATIC_SUPERPOSITION_BASIS).toBe(STORE.superpositionBasis)
    expect(STATIC_A_MU).toBe(STORE.aMu)
  })
})

describe('the running static site asks for exactly what was enumerated', () => {
  it('finds every eigenstate cell of the spec precomputed, or refused by the physics', () => {
    setStaticCatalog(manifestFor(REQUESTS))
    let precomputed = 0
    for (let n = 1; n <= SPEC.eigenstates.n_max; n += 1) {
      for (let l = 0; l < n; l += 1) {
        for (let m = -l; m <= l; m += 1) {
          for (const basis of SPEC.eigenstates.bases) {
            for (const representation of SPEC.eigenstates.representations) {
              const sections =
                representation === 'slice'
                  ? SPEC.eigenstates.planes.flatMap((plane) =>
                      SPEC.eigenstates.observables.map((sliceObservable) => ({ plane, sliceObservable })),
                    )
                  : [{ plane: STORE.plane, sliceObservable: STORE.sliceObservable }]
              for (const section of sections) {
                const plan = planSceneRequest(
                  runtimeInputs({ orbital: { n, l, m, z: 1, basis }, representation, ...section }),
                )
                expect(plan.status, JSON.stringify({ n, l, m, basis, representation, ...section })).not.toBe(
                  'not_precomputed',
                )
                if (plan.status === 'available') precomputed += 1
              }
            }
          }
        }
      }
    }
    // 60 point clouds + 56 isosurfaces + 720 slices + 20 streamline sets.
    expect(precomputed).toBe(856)
  })

  it('finds every playback frame of every precomputed superposition', () => {
    setStaticCatalog(manifestFor(REQUESTS))
    for (const id of SPEC.superpositions.presets) {
      const preset = SUPERPOSITIONS.find((entry) => entry.id === id)
      if (preset === undefined) throw new Error(`no preset ${id}`)
      for (const representation of SPEC.superpositions.representations) {
        const sections =
          representation === 'slice'
            ? SPEC.superpositions.planes.flatMap((plane) =>
                SPEC.superpositions.observables.map((sliceObservable) => ({ plane, sliceObservable })),
              )
            : [{ plane: STORE.plane, sliceObservable: STORE.sliceObservable }]
        for (const section of sections) {
          let time = 0
          const lap = Math.max(1, playbackFrameCount(preset.period_au))
          for (let frame = 0; frame < lap; frame += 1) {
            const plan = planSceneRequest(
              runtimeInputs({
                mode: 'superposition',
                representation,
                superpositionTerms: preset.terms,
                superpositionSliceResolutionFloor: preset.slice_resolution_floor,
                superpositionStreamlineSeedCountMax: preset.streamline_seed_count_max,
                timeAu: time,
                ...section,
              }),
            )
            expect(plan.status, `${id} ${representation} t=${time}`).toBe('available')
            time = nextTimeAu(time, preset.period_au)
          }
        }
      }
    }
  })

  it('refuses the opening scene when its metadata is missing (negative control)', () => {
    const metadata = '/api/orbitals/metadata?n=2&l=1&m=0&z=1&basis=real'
    setStaticCatalog(manifestFor(REQUESTS.filter((key) => key !== metadata)))
    expect(planSceneRequest(runtimeInputs({})).status).toBe('not_precomputed')
  })
})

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
    expect(() => enumerateStaticRequests(SPEC, SUPERPOSITIONS, ONE_D.slice(1), RADIAL, TWO_D)).toThrow(
      '静态目录规格引用了服务端目录中不存在的一维实验 infinite-well。',
    )
    expect(() => enumerateStaticRequests(SPEC, SUPERPOSITIONS, ONE_D, RADIAL.slice(1), TWO_D)).toThrow(
      '静态目录规格引用了服务端目录中不存在的径向实验 coulomb。',
    )
    expect(() => enumerateStaticRequests(SPEC, SUPERPOSITIONS, ONE_D, RADIAL, TWO_D.slice(1))).toThrow(
      '静态目录规格引用了服务端目录中不存在的二维实验 harmonic-oscillator。',
    )
  })
})

describe('buildStaticRequestsFile', () => {
  it('parses the exporter files and writes the contract envelope', () => {
    const file = buildStaticRequestsFile(RAW_SPEC, RAW_ORBITALS, RAW_SUPERPOSITIONS, RAW_ONE_D, RAW_RADIAL, RAW_TWO_D)
    expect(file.format).toBe(STATIC_REQUESTS_FORMAT)
    expect(file.format).toBe('quviz-static-requests/1')
    expect(file.requests).toEqual(REQUESTS)
  })

  it('fails on a malformed spec or catalogue before enumerating anything', () => {
    expect(() =>
      buildStaticRequestsFile({ format: 'x' }, RAW_ORBITALS, RAW_SUPERPOSITIONS, RAW_ONE_D, RAW_RADIAL, RAW_TWO_D),
    ).toThrow('spec.json.format')
    expect(() =>
      buildStaticRequestsFile(RAW_SPEC, { presets: [] }, RAW_SUPERPOSITIONS, RAW_ONE_D, RAW_RADIAL, RAW_TWO_D),
    ).toThrow('orbital catalog must be an array')
    expect(() =>
      buildStaticRequestsFile(RAW_SPEC, RAW_ORBITALS, null, RAW_ONE_D, RAW_RADIAL, RAW_TWO_D),
    ).toThrow('superposition catalog must be an array')
    expect(() =>
      buildStaticRequestsFile(RAW_SPEC, RAW_ORBITALS, RAW_SUPERPOSITIONS, { experiments: [] }, RAW_RADIAL, RAW_TWO_D),
    ).toThrow('一维载荷 catalog 必须是数组。')
  })
})
