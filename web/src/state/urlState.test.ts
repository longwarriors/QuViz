/** @vitest-environment jsdom */
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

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

const CATALOG_RAW: unknown = JSON.parse(
  readFileSync(resolve(process.cwd(), '..', 'tests', 'fixtures', 'visual', 'catalog-superposition.json'), 'utf-8'),
)
const CATALOG = CATALOG_RAW as SuperpositionPreset[]
const preset = (id: string): SuperpositionPreset => {
  const found = CATALOG.find((entry) => entry.id === id)
  if (found === undefined) throw new Error(`no preset ${id}`)
  return found
}

const INITIAL = useSceneStore.getState()
const read = () => useSceneStore.getState()
const setHash = (hash: string): void => {
  window.history.replaceState(null, '', hash === '' ? '/' : `/${hash}`)
}
const hashChanged = (): void => {
  window.dispatchEvent(new HashChangeEvent('hashchange'))
}
const hashOf = (): URLSearchParams => new URLSearchParams(window.location.hash.slice(1))
const flush = (): Promise<void> => new Promise((done) => setTimeout(done, 0))

interface Pending {
  resolve: (value: unknown) => void
  reject: (error: unknown) => void
}
let pending: Pending[] = []

/** Every catalogue fetch waits until the spec settles it by hand. */
function deferFetches() {
  pending = []
  const fetchMock = vi.fn(
    (_input: RequestInfo | URL, _init?: RequestInit) =>
      new Promise<unknown>((resolveFetch, rejectFetch) => {
        pending.push({ resolve: resolveFetch, reject: rejectFetch })
      }),
  )
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}
const catalogResponse = () => ({ ok: true, status: 200, json: async () => CATALOG_RAW })

let unbind: (() => void) | null = null

beforeEach(() => {
  useSceneStore.setState(INITIAL, true)
  rememberSuperpositionCatalog(null)
  useWorkbenchStore.setState({ workbench: 'hydrogen' })
  useLab1dStore.setState(LAB1D_INITIAL_SELECTION)
  resetLab1dCatalog()
  setHash('')
})

afterEach(() => {
  unbind?.()
  unbind = null
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

describe('parseDeepLink', () => {
  it('reads the spec eigenstate example', () => {
    expect(
      parseDeepLink('#mode=eigenstate&n=2&l=1&m=0&basis=real&rep=point_cloud&plane=xz&obs=probability_density'),
    ).toEqual({
      mode: 'eigenstate',
      n: 2,
      l: 1,
      m: 0,
      basis: 'real',
      rep: 'point_cloud',
      plane: 'xz',
      obs: 'probability_density',
    })
  })

  it('reads the spec superposition example, with or without "#"', () => {
    const expected = { mode: 'superposition', preset: '1s-2pz', t: 3.6, rep: 'isosurface' }
    expect(parseDeepLink('#mode=superposition&preset=1s-2pz&t=3.6&rep=isosurface')).toEqual(expected)
    expect(parseDeepLink('mode=superposition&preset=1s-2pz&t=3.6&rep=isosurface')).toEqual(expected)
  })

  it('reads the embed flag both ways', () => {
    expect(parseDeepLink('#embed=1&z=2.5')).toEqual({ embed: true, z: 2.5 })
    expect(parseDeepLink('#embed=0')).toEqual({ embed: false })
  })

  it.each([
    ['mode=hologram', 'mode'],
    ['n=0', 'n'],
    ['n=9', 'n'],
    ['n=2.5', 'n'],
    ['n=2&l=2', 'l'],
    ['l=1&m=2', 'm'],
    ['z=0', 'z'],
    ['z=abc', 'z'],
    ['z=1e1', 'z'],
    ['basis=quaternion', 'basis'],
    ['preset=../etc', 'preset'],
    ['preset=1S-2pz', 'preset'],
    ['t=2000', 't'],
    ['t=.5', 't'],
    ['rep=hologram', 'rep'],
    ['plane=xw', 'plane'],
    ['obs=charge', 'obs'],
    ['embed=yes', 'embed'],
  ])('drops an invalid value: %s', (hash, dropped) => {
    expect(parseDeepLink(hash)).not.toHaveProperty(dropped)
  })

  it.each(['%E0%A4%A', '&&&', '=1', '#', 'n=%ZZ'])('never throws on %s', (hash) => {
    expect(parseDeepLink(hash)).toEqual({})
  })
})

describe('serializeDeepLink', () => {
  it('writes keys in the contract order whatever order the object has', () => {
    const state: DeepLinkState = {
      obs: 'phase',
      plane: 'xy',
      rep: 'slice',
      basis: 'complex',
      z: 2,
      m: -1,
      l: 2,
      n: 3,
      mode: 'eigenstate',
      embed: true,
    }
    expect(serializeDeepLink(state)).toBe('embed=1&mode=eigenstate&n=3&l=2&m=-1&z=2&basis=complex&rep=slice&plane=xy&obs=phase')
  })

  it('omits absent keys and a false embed flag', () => {
    expect(serializeDeepLink({ embed: false, mode: 'superposition', preset: undefined, t: 0.6 })).toBe('mode=superposition&t=0.6')
  })

  it.each([
    'mode=eigenstate&n=2&l=1&m=0&basis=real&rep=point_cloud&plane=xz&obs=probability_density',
    'mode=superposition&preset=1s-2pz&t=3.6&rep=isosurface',
    'embed=1&mode=superposition&preset=1s-3dz2&t=5.8&rep=slice&plane=xz&obs=phase',
  ])('round-trips %s', (link) => {
    expect(serializeDeepLink(parseDeepLink(link))).toBe(link)
    expect(parseDeepLink(serializeDeepLink(parseDeepLink(link)))).toEqual(parseDeepLink(link))
  })
})

describe('deepLinkFromStore', () => {
  it('writes the default eigenstate without z, plane or observable', () => {
    expect(serializeDeepLink(deepLinkFromStore(read(), undefined, false))).toBe(
      'mode=eigenstate&n=2&l=1&m=0&basis=real&rep=point_cloud',
    )
  })

  it('writes a charge other than 1 and the plane of a slice', () => {
    useSceneStore.setState({
      orbital: { n: 3, l: 2, m: -1, z: 2, basis: 'complex' },
      representation: 'slice',
      plane: 'xy',
      sliceObservable: 'phase',
    })
    expect(serializeDeepLink(deepLinkFromStore(read(), undefined, true))).toBe(
      'embed=1&mode=eigenstate&n=3&l=2&m=-1&z=2&basis=complex&rep=slice&plane=xy&obs=phase',
    )
  })

  it('writes a superposition by preset id, with its time only while paused and non-zero', () => {
    useSceneStore.setState({ mode: 'superposition', representation: 'isosurface', timeAu: 3.6, playing: false })
    expect(serializeDeepLink(deepLinkFromStore(read(), '1s-2pz', false))).toBe(
      'mode=superposition&preset=1s-2pz&t=3.6&rep=isosurface',
    )
    useSceneStore.setState({ playing: true })
    expect(serializeDeepLink(deepLinkFromStore(read(), '1s-2pz', false))).toBe('mode=superposition&preset=1s-2pz&rep=isosurface')
    useSceneStore.setState({ playing: false, timeAu: 0 })
    expect(serializeDeepLink(deepLinkFromStore(read(), undefined, false))).toBe('mode=superposition&rep=isosurface')
  })
})

describe('applyDeepLink', () => {
  it('applies an eigenstate link through the store actions', () => {
    applyDeepLink(parseDeepLink('mode=eigenstate&n=3&l=2&m=-1&basis=complex&rep=slice&plane=xy&obs=phase'), null)
    expect(read()).toMatchObject({
      mode: 'eigenstate',
      orbital: { n: 3, l: 2, m: -1, z: 1, basis: 'complex' },
      representation: 'slice',
      plane: 'xy',
      sliceObservable: 'phase',
    })
  })

  it('resolves a superposition preset through the catalogue, then its time', () => {
    applyDeepLink(parseDeepLink('mode=superposition&preset=1s-3dz2&t=5.8&rep=streamlines'), CATALOG)
    expect(read()).toMatchObject({
      mode: 'superposition',
      superpositionTerms: preset('1s-3dz2').terms,
      superpositionLabel: preset('1s-3dz2').label,
      superpositionSliceResolutionFloor: 103,
      superpositionStreamlineSeedCountMax: 24,
      representation: 'streamlines',
      timeAu: 5.8,
    })
  })

  it('opens a preset on the representation its catalogue entry publishes (2s-2pz regression)', () => {
    expect(preset('2s-2pz').default_representation).toBe('slice')
    expect(preset('1s-2pz').default_representation).toBe('isosurface')

    applyDeepLink(parseDeepLink('mode=superposition&preset=2s-2pz'), CATALOG)
    expect(read()).toMatchObject({
      mode: 'superposition',
      superpositionTerms: preset('2s-2pz').terms,
      superpositionDefaultRepresentation: 'slice',
      representation: 'slice',
    })

    // An explicit representation in the link is honoured, as a click would be.
    useSceneStore.setState(INITIAL, true)
    applyDeepLink(parseDeepLink('mode=superposition&preset=2s-2pz&rep=isosurface'), CATALOG)
    expect(read().representation).toBe('isosurface')

    // A preset that publishes the isosurface opens on it.
    useSceneStore.setState(INITIAL, true)
    applyDeepLink(parseDeepLink('mode=superposition&preset=1s-2pz'), CATALOG)
    expect(read()).toMatchObject({ superpositionDefaultRepresentation: 'isosurface', representation: 'isosurface' })
  })

  it('ignores an unknown preset, a missing catalogue and an eigenstate time', () => {
    applyDeepLink({ mode: 'superposition', preset: 'nope' }, CATALOG)
    expect(read().superpositionTerms).toBe(INITIAL.superpositionTerms)
    applyDeepLink({ preset: '1s-3dz2' }, null)
    expect(read().superpositionTerms).toBe(INITIAL.superpositionTerms)
    useSceneStore.setState(INITIAL, true)
    applyDeepLink({ t: 3 }, null)
    expect(read().timeAu).toBe(0)
  })

  it('changes nothing for an empty link', () => {
    applyDeepLink({}, CATALOG)
    expect(read()).toBe(INITIAL)
  })
})

describe('bindUrlState', () => {
  it('applies an eigenstate link at start, canonicalises it, and fetches nothing', () => {
    const fetchMock = vi.fn()
    vi.stubGlobal('fetch', fetchMock)
    setHash('#n=3&l=2&m=-1&basis=complex')

    unbind = bindUrlState()

    expect(read().orbital).toEqual({ n: 3, l: 2, m: -1, z: 1, basis: 'complex' })
    expect(window.location.hash).toBe('#mode=eigenstate&n=3&l=2&m=-1&basis=complex&rep=point_cloud')
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('leaves an empty hash alone until the store changes', () => {
    const replace = vi.spyOn(window.history, 'replaceState')
    unbind = bindUrlState()
    expect(replace).not.toHaveBeenCalled()
    expect(window.location.hash).toBe('')

    read().setOrbital({ n: 3 })
    expect(window.location.hash).toBe('#mode=eigenstate&n=3&l=1&m=0&basis=real&rep=point_cloud')
  })

  it('rewrites the hash with replaceState, never adding a history entry', () => {
    const push = vi.spyOn(window.history, 'pushState')
    const length = window.history.length
    unbind = bindUrlState()

    read().setRepresentation('slice')
    read().setPlane('xy')

    expect(push).not.toHaveBeenCalled()
    expect(window.history.length).toBe(length)
    expect(window.location.hash).toBe('#mode=eigenstate&n=2&l=1&m=0&basis=real&rep=slice&plane=xy&obs=probability_density')
  })

  it('does not rewrite the hash on playback ticks, and records the time on pause', () => {
    unbind = bindUrlState()
    read().setMode('superposition')
    read().setPlaying(true)
    const replace = vi.spyOn(window.history, 'replaceState')

    read().setTimeAu(0.6)
    read().setTimeAu(1.2)
    expect(replace).not.toHaveBeenCalled()

    read().setPlaying(false)
    expect(window.location.hash).toBe('#mode=superposition&t=1.2&rep=isosurface')
  })

  it('writes no preset id for a superposition the catalogue does not list', () => {
    rememberSuperpositionCatalog(CATALOG)
    unbind = bindUrlState()
    useSceneStore.setState({ mode: 'superposition', superpositionTerms: '3,0,0,1', representation: 'isosurface' })
    expect(window.location.hash).toBe('#mode=superposition&rep=isosurface')
    useSceneStore.setState({ superpositionTerms: preset('2s-2pz').terms })
    expect(window.location.hash).toBe('#mode=superposition&preset=2s-2pz&rep=isosurface')
  })

  it('follows a hashchange', () => {
    unbind = bindUrlState()
    setHash('#mode=eigenstate&n=4&l=3&m=2&basis=complex')
    hashChanged()
    expect(read().orbital).toEqual({ n: 4, l: 3, m: 2, z: 1, basis: 'complex' })
  })

  it('keeps the embed flag in every rewrite', () => {
    setHash('#embed=1&n=3')
    unbind = bindUrlState()
    expect(isEmbedMode()).toBe(true)
    read().setRepresentation('isosurface')
    expect(window.location.hash.startsWith('#embed=1&mode=eigenstate&n=3')).toBe(true)
  })

  it('resolves a preset link once the catalogue arrives, and writes the hash only then', async () => {
    const fetchMock = deferFetches()
    setHash('#mode=superposition&preset=1s-3dz2&t=5.8&rep=slice&plane=xz&obs=phase')
    const replace = vi.spyOn(window.history, 'replaceState')

    unbind = bindUrlState()
    expect(read().mode).toBe('superposition')
    expect(read().superpositionTerms).toBe(INITIAL.superpositionTerms)
    expect(replace).not.toHaveBeenCalled()
    expect(String(fetchMock.mock.calls[0][0])).toBe('/api/superposition/catalog')

    pending[0].resolve(catalogResponse())
    await flush()

    expect(read()).toMatchObject({
      superpositionTerms: preset('1s-3dz2').terms,
      superpositionSliceResolutionFloor: 103,
      superpositionStreamlineSeedCountMax: 24,
      representation: 'slice',
      plane: 'xz',
      sliceObservable: 'phase',
      timeAu: 5.8,
    })
    expect(window.location.hash).toBe('#mode=superposition&preset=1s-3dz2&t=5.8&rep=slice&plane=xz&obs=phase')
  })

  it('uses a catalogue it already has without fetching', () => {
    rememberSuperpositionCatalog(CATALOG)
    const fetchMock = vi.fn()
    vi.stubGlobal('fetch', fetchMock)
    setHash('#mode=superposition&preset=2s-2pz')

    unbind = bindUrlState()

    expect(fetchMock).not.toHaveBeenCalled()
    expect(read().superpositionTerms).toBe(preset('2s-2pz').terms)
    // 2s-2pz publishes 'slice' (its route-default isosurface is refused), so
    // the link opens the slice and says so, with the slice's plane and field.
    expect(read().superpositionDefaultRepresentation).toBe('slice')
    expect(window.location.hash).toBe('#mode=superposition&preset=2s-2pz&rep=slice&plane=xz&obs=probability_density')
  })

  it('falls back to the default superposition when the catalogue cannot load', async () => {
    deferFetches()
    setHash('#mode=superposition&preset=1s-3dz2')
    unbind = bindUrlState()

    pending[0].reject(new TypeError('offline'))
    await flush()

    expect(read().mode).toBe('superposition')
    expect(read().superpositionTerms).toBe(INITIAL.superpositionTerms)
    expect(window.location.hash).toBe('#mode=superposition&rep=isosurface')
  })

  it('lets a newer hash win over a stale catalogue answer', async () => {
    deferFetches()
    setHash('#mode=superposition&preset=1s-3dz2')
    unbind = bindUrlState()

    setHash('#mode=eigenstate&n=3&l=0&m=0')
    hashChanged()
    pending[0].resolve(catalogResponse())
    await flush()

    expect(read().mode).toBe('eigenstate')
    expect(read().orbital.n).toBe(3)
    expect(window.location.hash).toBe('#mode=eigenstate&n=3&l=0&m=0&basis=real&rep=point_cloud')
  })

  it('stops following, writing and applying after unbind', async () => {
    deferFetches()
    setHash('#mode=superposition&preset=1s-3dz2')
    const stop = bindUrlState()
    stop()

    pending[0].resolve(catalogResponse())
    await flush()
    expect(read().superpositionTerms).toBe(INITIAL.superpositionTerms)

    const before = window.location.hash
    read().setOrbital({ n: 4 })
    expect(window.location.hash).toBe(before)
    setHash('#n=1')
    hashChanged()
    expect(read().orbital.n).toBe(4)
  })

  describe('on the static site, where superposition slices exist on xz only', () => {
    beforeEach(() => {
      setStaticCatalog({
        format: 'quviz-static/1',
        version: '0000000000000000',
        spec: parseStaticSpec(
          JSON.parse(readFileSync(resolve(process.cwd(), 'tools', 'fixtures', 'spec.json'), 'utf-8')),
        ),
        entries: {},
      })
      rememberSuperpositionCatalog(CATALOG)
      vi.stubGlobal('fetch', vi.fn())
    })

    afterEach(() => {
      setStaticCatalog(null)
    })

    it('links the plane that is drawn when the learner switches to a superposition from an xy slice', () => {
      unbind = bindUrlState()
      read().setRepresentation('slice')
      read().setPlane('xy')
      expect(hashOf().get('plane')).toBe('xy')

      read().setMode('superposition')

      expect(hashOf().get('mode')).toBe('superposition')
      expect(hashOf().get('rep')).toBe('slice')
      expect(hashOf().get('plane')).toBe('xz')
    })

    it('rewrites a link that asks for another plane to the one drawn', () => {
      setHash('#mode=superposition&preset=1s-3dz2&rep=slice&plane=yz&obs=phase')

      unbind = bindUrlState()

      expect(read().plane).toBe('xz')
      expect(window.location.hash).toBe('#mode=superposition&preset=1s-3dz2&rep=slice&plane=xz&obs=phase')
    })
  })

  it('swallows a replaceState rate-limit error', () => {
    unbind = bindUrlState()
    vi.spyOn(window.history, 'replaceState').mockImplementation(() => {
      throw new DOMException('rate limited', 'SecurityError')
    })
    expect(() => read().setOrbital({ n: 3 })).not.toThrow()
    expect(read().orbital.n).toBe(3)
  })
})

describe('isEmbedMode', () => {
  it('reads the flag from the current hash', () => {
    setHash('#embed=1&n=2')
    expect(isEmbedMode()).toBe(true)
    setHash('#n=2')
    expect(isEmbedMode()).toBe(false)
    setHash('')
    expect(isEmbedMode()).toBe(false)
  })
})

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
  it('preserves an empty selection when the catalogue is empty', () => {
    expect(parseLab1dLink('#mode=lab1d&exp=ring', [])).toEqual(LAB1D_INITIAL_SELECTION)
  })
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

  it.each(['switch', 'empty fragment'])('discards the waiting link after a %s', async (action) => {
    deferFetches()
    setHash('#mode=lab1d&exp=ring&basis=real&level=1&view=levels')
    unbind = bindUrlState()
    if (action === 'switch') {
      useWorkbenchStore.getState().setWorkbench('hydrogen')
    } else {
      setHash('')
      hashChanged()
    }
    const hash = window.location.hash
    expect(useWorkbenchStore.getState().workbench).toBe('hydrogen')
    expect(isLab1dLinkPending()).toBe(false)
    expect(hash).not.toContain('lab1d')
    pending[0].resolve(oneDCatalogResponse())
    await flush()
    expect(useLab1dStore.getState().experimentId).toBeNull()
    expect(window.location.hash).toBe(hash)
  })

  it('chooses the newest 1D hash with a single pending catalogue request', async () => {
    const fetchMock = deferFetches()
    setHash('#mode=lab1d&exp=ring')
    unbind = bindUrlState()
    setHash('#mode=lab1d&exp=free-packet&frame=48')
    hashChanged()
    pending[0].resolve(oneDCatalogResponse())
    await flush()
    expect(fetchMock).toHaveBeenCalledTimes(1)
    expect(useLab1dStore.getState()).toMatchObject({ experimentId: 'free-packet', frame: 48 })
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
