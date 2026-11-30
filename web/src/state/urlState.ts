import { CAPABILITY_ROUTE_CONSTRAINTS, Z_CONSTRAINT } from '../api/capability'
import { fetchSuperpositionCatalog, lastSuperpositionCatalog } from '../api/client'
import { liveOptions, matchOption } from '../api/lab1dCapability'
import { PRINCIPAL_PLANES, SLICE_OBSERVABLES } from '../api/sliceContract'
import { BASES, MAX_N, PRESET_ID, REPRESENTATIONS } from '../api/staticCatalog'
import type {
  BasisKind,
  OneDExperiment,
  OrbitalParameters,
  PrincipalPlane,
  RepresentationKind,
  SliceObservable,
  SuperpositionPreset,
} from '../api/types'
import { ensureLab1dCatalog, lab1dCatalogNow } from './lab1dCatalog'
import { LAB1D_INITIAL_SELECTION, LAB1D_LAST_FRAME, orderedOverlays, useLab1dStore, type Lab1dSelection } from './useLab1dStore'
import { useSceneStore, type SceneMode } from './useSceneStore'
import { useWorkbenchStore, type Workbench } from './workbench'

/**
 * The scene as a URL fragment: `#mode=eigenstate&n=2&l=1&m=0&basis=real&rep=point_cloud`
 * or `#mode=superposition&preset=1s-2pz&t=3.6&rep=isosurface`, plus `embed=1`
 * for textbook figures. The fragment is a convenience, never the source of
 * truth: the store is. Invalid values are dropped, never thrown on, and the
 * store's own actions re-validate whatever survives.
 */
export interface DeepLinkState {
  mode?: 'eigenstate' | 'superposition'
  n?: number
  l?: number
  m?: number
  z?: number
  basis?: BasisKind
  preset?: string
  t?: number
  rep?: RepresentationKind
  plane?: PrincipalPlane
  obs?: SliceObservable
  embed?: boolean
}

type SceneState = ReturnType<typeof useSceneStore.getState>

const KEY_ORDER = [
  'embed',
  'mode',
  'n',
  'l',
  'm',
  'z',
  'basis',
  'preset',
  't',
  'rep',
  'plane',
  'obs',
] as const satisfies readonly (keyof DeepLinkState)[]

const MODES: readonly SceneMode[] = ['eigenstate', 'superposition']
const INTEGER = /^-?\d+$/
const DECIMAL = /^-?\d+(?:\.\d+)?$/
const TIME_BOUND = CAPABILITY_ROUTE_CONSTRAINTS.superpositionIsosurface.parameters.timeAu.uiBound

function member<T extends string>(value: string | null, allowed: readonly T[]): T | undefined {
  return allowed.find((candidate) => candidate === value)
}

function numberIn(value: string | null, pattern: RegExp, min: number, max: number): number | undefined {
  if (value === null || !pattern.test(value)) return undefined
  const parsed = Number(value)
  return parsed >= min && parsed <= max ? parsed : undefined
}

/** Tolerant: an invalid key is dropped and the rest is kept. Never throws. */
export function parseDeepLink(hash: string): DeepLinkState {
  const params = new URLSearchParams(hash.replace(/^#/, ''))
  const n = numberIn(params.get('n'), INTEGER, 1, MAX_N)
  const lMax = (n ?? MAX_N) - 1
  const l = numberIn(params.get('l'), INTEGER, 0, lMax)
  const mMax = l ?? lMax
  const presetId = params.get('preset') ?? ''
  const embed = params.get('embed')
  const candidate: DeepLinkState = {
    embed: embed === '1' ? true : embed === '0' ? false : undefined,
    mode: member(params.get('mode'), MODES),
    n,
    l,
    m: numberIn(params.get('m'), INTEGER, -mMax, mMax),
    z: numberIn(params.get('z'), DECIMAL, Z_CONSTRAINT.uiBound.min, Z_CONSTRAINT.uiBound.max),
    basis: member(params.get('basis'), BASES),
    preset: PRESET_ID.test(presetId) ? presetId : undefined,
    t: numberIn(params.get('t'), DECIMAL, TIME_BOUND.min, TIME_BOUND.max),
    rep: member(params.get('rep'), REPRESENTATIONS),
    plane: member(params.get('plane'), PRINCIPAL_PLANES),
    obs: member(params.get('obs'), SLICE_OBSERVABLES),
  }
  return Object.fromEntries(
    Object.entries(candidate).filter(([, value]) => value !== undefined),
  ) as DeepLinkState
}

/** Stable key order (embed, mode, n, l, m, z, basis, preset, t, rep, plane, obs); no leading '#'. */
export function serializeDeepLink(state: DeepLinkState): string {
  const params = new URLSearchParams()
  for (const key of KEY_ORDER) {
    const value = state[key]
    if (value === undefined || value === false) continue
    params.set(key, value === true ? '1' : String(value))
  }
  return params.toString()
}

/** The link that reproduces the scene on screen. */
export function deepLinkFromStore(
  state: SceneState,
  presetId: string | undefined,
  embed: boolean,
): DeepLinkState {
  const link: DeepLinkState = { mode: state.mode, rep: state.representation }
  if (embed) link.embed = true
  if (state.mode === 'eigenstate') {
    link.n = state.orbital.n
    link.l = state.orbital.l
    link.m = state.orbital.m
    if (state.orbital.z !== 1) link.z = state.orbital.z
    link.basis = state.orbital.basis
  } else {
    link.preset = presetId
    // A running clock is not a place to link to, and rewriting the URL on
    // every 420 ms tick would trip browsers' replaceState rate limits.
    if (!state.playing && state.timeAu !== 0) link.t = state.timeAu
  }
  if (state.representation === 'slice') {
    link.plane = state.plane
    link.obs = state.sliceObservable
  }
  return link
}

/** Apply a link through the store's own actions, which clamp and resolve availability. */
export function applyDeepLink(
  link: DeepLinkState,
  catalog: readonly SuperpositionPreset[] | null,
): void {
  const store = useSceneStore.getState()
  const orbital: Partial<OrbitalParameters> = {}
  if (link.n !== undefined) orbital.n = link.n
  if (link.l !== undefined) orbital.l = link.l
  if (link.m !== undefined) orbital.m = link.m
  if (link.z !== undefined) orbital.z = link.z
  if (link.basis !== undefined) orbital.basis = link.basis
  if (Object.keys(orbital).length > 0) store.setOrbital(orbital)
  const preset = catalog?.find((entry) => entry.id === link.preset)
  if (preset !== undefined) {
    // The fifth argument is what the preset OPENS on: the server probes each
    // preset's route-default isosurface and publishes 'slice' where that
    // request is refused (2s + 2p_z). A link applies a preset exactly as a
    // click in the panel does, so it opens there too; an explicit `rep` in the
    // link is applied afterwards and still wins.
    store.setSuperposition(
      preset.terms,
      preset.label,
      preset.slice_resolution_floor,
      preset.streamline_seed_count_max,
      preset.default_representation,
    )
  }
  if (link.mode !== undefined) store.setMode(link.mode)
  if (link.plane !== undefined) store.setPlane(link.plane)
  if (link.obs !== undefined) store.setSliceObservable(link.obs)
  if (link.rep !== undefined) store.setRepresentation(link.rep)
  // After setSuperposition, which rewinds the clock to 0.
  if (link.t !== undefined && useSceneStore.getState().mode === 'superposition') {
    store.setTimeAu(link.t)
  }
}

/* ------------------------------------------------------------ one-dimensional lab */

/**
 * The 1D grammar (contracts "Deep-link grammar for 1D"): the keys in this
 * order, with every parameter of the experiment, in catalogue order, slotted
 * in after `exp`. tests/test_textbook.py reads this literal.
 */
export const LAB1D_FIXED_KEYS = ['embed', 'mode', 'exp', 'level', 'frame', 'view', 'ov'] as const

/** The `mode` value of a 1D link. The 3D `SceneMode` never takes it. */
export const LAB1D_MODE = 'lab1d'

const hashParams = (hash: string): URLSearchParams => new URLSearchParams(hash.replace(/^#/, ''))

/** True for a `mode=lab1d` link: it belongs to the 1D workbench, whatever else it says. */
export function isLab1dLink(hash: string): boolean {
  return hashParams(hash).get('mode') === LAB1D_MODE
}

/** A whole number in [0, max], or undefined. */
const wholeIn = (value: string | null, max: number): number | undefined => numberIn(value, /^\d+$/, 0, max)

/**
 * The selection a 1D link names, validated against the catalogue. Tolerant:
 * an unknown key is dropped, an invalid value takes its default, a missing
 * parameter its catalogue default, an unknown `exp` the first experiment.
 * Never throws. Values must lie on the live lattice (lab1dCapability.ts); a
 * live-only value survives on the static site, which then says "未预计算".
 */
export function parseLab1dLink(hash: string, catalog: readonly OneDExperiment[]): Lab1dSelection {
  const params = hashParams(hash)
  const entry = catalog.find((candidate) => candidate.id === params.get('exp')) ?? catalog[0]
  if (!entry) return LAB1D_INITIAL_SELECTION
  const values = Object.fromEntries(
    entry.parameters.map((parameter) => {
      const raw = params.get(parameter.id)
      const value = raw === null ? undefined : matchOption(liveOptions(parameter), raw)
      return [parameter.id, value ?? parameter.default]
    }),
  )
  const levelCount = entry.level_count ?? null
  const view = params.get('view')
  return {
    experimentId: entry.id,
    values,
    level:
      entry.kind === 'stationary'
        ? (wholeIn(params.get('level'), levelCount === null ? Number.MAX_SAFE_INTEGER : levelCount - 1) ?? 0)
        : 0,
    frame: entry.kind === 'evolution' ? (wholeIn(params.get('frame'), LAB1D_LAST_FRAME) ?? 0) : 0,
    view: view !== null && entry.views.includes(view) ? view : entry.default_view,
    overlays: orderedOverlays(entry, (params.get('ov') ?? '').split(',')),
    playing: false,
    speed: 1,
  }
}

/**
 * The canonical 1D link, no leading '#': `embed, mode, exp, <parameters>,
 * level, frame, view, ov`. `level` always for a stationary experiment; `frame`
 * only while paused and only when not 0; `view` always; `ov` only when not
 * empty, comma-joined in catalogue order (URLSearchParams writes `%2C`).
 */
export function serializeLab1dLink(selection: Lab1dSelection, entry: OneDExperiment, embed: boolean): string {
  const params = new URLSearchParams()
  if (embed) params.set('embed', '1')
  params.set('mode', LAB1D_MODE)
  params.set('exp', entry.id)
  for (const parameter of entry.parameters) {
    params.set(parameter.id, String(selection.values[parameter.id] ?? parameter.default))
  }
  if (entry.kind === 'stationary') params.set('level', String(selection.level))
  else if (!selection.playing && selection.frame !== 0) params.set('frame', String(selection.frame))
  params.set('view', selection.view)
  const overlays = orderedOverlays(entry, selection.overlays)
  if (overlays.length > 0) params.set('ov', overlays.join(','))
  return params.toString()
}

/** The 1D hash for the store as it is now, or the bare workbench while no experiment is chosen. */
function lab1dHash(embed: boolean): string {
  const state = useLab1dStore.getState()
  const entry = lab1dCatalogNow()?.find((candidate) => candidate.id === state.experimentId)
  if (entry === undefined) return `#${embed ? 'embed=1&' : ''}mode=${LAB1D_MODE}`
  return `#${serializeLab1dLink(state, entry, embed)}`
}

let lab1dLinkWaiting = false

/**
 * True while a 1D link waits for the catalogue. The 1D workbench must not
 * open its default experiment meanwhile: the link is about to choose one.
 */
export function isLab1dLinkPending(): boolean {
  return lab1dLinkWaiting
}

/** True when this page is a textbook figure (`#embed=1`). Read at call time. */
export function isEmbedMode(): boolean {
  return hashParams(window.location.hash).get('embed') === '1'
}

/**
 * Hash -> store at start and on every hashchange; store -> hash through
 * `history.replaceState`, which adds no history entry. Returns the unbinder.
 *
 * Writing is dispatched by the workbench (contracts "D produces"): only the
 * store of the workbench on screen is serialised, so a 3D store change can
 * never rewrite a 1D hash, and the reverse.
 */
export function bindUrlState(): () => void {
  const controller = new AbortController()
  let applying = false
  let pendingPreset = false
  let generation = 0
  const workbench = (): Workbench => useWorkbenchStore.getState().workbench

  const hydrogenHash = (): string => {
    const state = useSceneStore.getState()
    const presetId = lastSuperpositionCatalog()?.find(
      (entry) => entry.terms === state.superpositionTerms,
    )?.id
    return `#${serializeDeepLink(deepLinkFromStore(state, presetId, isEmbedMode()))}`
  }

  const write = (): void => {
    if (applying || pendingPreset || lab1dLinkWaiting) return
    const active = workbench()
    const embed = isEmbedMode()
    const next =
      active === 'lab1d'
        ? lab1dHash(embed)
        : active === 'radial' || active === 'lab2d'
          ? `#${embed ? 'embed=1&' : ''}mode=${active}`
          : hydrogenHash()
    if (next === window.location.hash) return
    try {
      window.history.replaceState(window.history.state, '', next)
    } catch {
      // Safari throws a SecurityError past ~100 replaceState calls in 30 s. The
      // hash is a convenience; the next store change writes it again.
    }
  }

  const apply = (link: DeepLinkState): void => {
    applying = true
    try {
      applyDeepLink(link, lastSuperpositionCatalog())
    } finally {
      applying = false
    }
    write()
  }

  /** Switch workbench without writing the hash in between: the link decides what it says. */
  const showWorkbench = (next: Workbench): void => {
    applying = true
    try {
      useWorkbenchStore.getState().setWorkbench(next)
    } finally {
      applying = false
    }
  }

  const followLab1d = (hash: string, current: number): void => {
    pendingPreset = false
    lab1dLinkWaiting = true
    showWorkbench('lab1d')
    const resume = (catalog: readonly OneDExperiment[] | null): void => {
      if (controller.signal.aborted || current !== generation) return
      lab1dLinkWaiting = false
      // No catalogue: leave the link in the address bar for a reload to retry.
      if (catalog === null) return
      applying = true
      try {
        useLab1dStore.getState().applySelection(parseLab1dLink(hash, catalog))
      } finally {
        applying = false
      }
      write()
    }
    const known = lab1dCatalogNow()
    if (known !== null) {
      resume(known)
      return
    }
    void ensureLab1dCatalog().then(resume)
  }

  const follow = (): void => {
    const current = (generation += 1)
    if (isLab1dLink(window.location.hash)) {
      followLab1d(window.location.hash, current)
      return
    }
    const rawMode = hashParams(window.location.hash).get('mode')
    if (rawMode === 'radial' || rawMode === 'lab2d') {
      pendingPreset = false
      lab1dLinkWaiting = false
      showWorkbench(rawMode)
      return
    }
    lab1dLinkWaiting = false
    showWorkbench('hydrogen')
    if (window.location.hash === '') {
      pendingPreset = false
      return
    }
    const link = parseDeepLink(window.location.hash)
    // Only a preset link needs the catalogue, and only when none is known yet:
    // an ordinary page load adds no request.
    pendingPreset =
      link.mode === 'superposition' && link.preset !== undefined && lastSuperpositionCatalog() === null
    apply(link)
    if (!pendingPreset) return
    const resume = (): void => {
      if (controller.signal.aborted || current !== generation) return
      pendingPreset = false
      // Resolved: the preset applies. Failed: it stays unresolvable, is dropped,
      // and the default superposition is what the hash then says.
      apply(link)
    }
    fetchSuperpositionCatalog(controller.signal).then(resume, resume)
  }

  follow()
  const unsubscribers = [
    useSceneStore.subscribe(() => {
      if (workbench() === 'hydrogen') write()
    }),
    useLab1dStore.subscribe(() => {
      if (workbench() === 'lab1d') write()
    }),
    useWorkbenchStore.subscribe(() => {
      if (applying) return
      // A user switch supersedes a link still waiting for either catalogue.
      generation += 1
      pendingPreset = false
      lab1dLinkWaiting = false
      write()
    }),
  ]
  window.addEventListener('hashchange', follow)
  return () => {
    controller.abort()
    lab1dLinkWaiting = false
    for (const unsubscribe of unsubscribers) unsubscribe()
    window.removeEventListener('hashchange', follow)
  }
}
