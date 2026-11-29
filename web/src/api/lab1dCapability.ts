/**
 * What the 1D controls may offer, and what the static site can answer.
 *
 * The catalogue (`/api/one-d/catalog`, contracts "Catalogue") is the single
 * source: a numeric parameter lives on `live_min + i * live_step` or on its
 * `live_choices`; the static site exported the cartesian product of every
 * parameter's `static_values` (spec D12). Nothing here knows an experiment's
 * physics -- only the lattice the server promised to accept.
 */
import type { ExperimentOption, ParameterControl } from '../components/lab1d/model'
import { hasStaticEntry, NOT_PRECOMPUTED_DETAIL, staticCatalogSpec } from './capability'
import { displayUnit } from './lab1dAdapter'
import { oneDRequest, type OneDValue, type OneDValues } from './requests'
import { requestKey } from './transport'
import type { OneDExperiment, OneDParameter } from './types'

/** Relative tolerance for "this number is that lattice point" (contracts: Python parses with float()). */
const LATTICE_TOLERANCE = 1e-9
/** A plain decimal as `String(number)` spells a lattice value: no exponent, no leading '+'. */
const DECIMAL = /^-?\d+(?:\.\d+)?$/

/** `min + index * step`, with float dust removed (0.1 + 2 * 0.1 is 0.3, not 0.30000000000000004). */
function latticeValue(min: number, step: number, index: number): number {
  return Number((min + index * step).toPrecision(12))
}

/** The values the live server accepts for a parameter, in order. */
export function liveOptions(parameter: OneDParameter): readonly OneDValue[] {
  const choices = parameter.live_choices ?? null
  if (choices !== null) return choices
  const min = parameter.live_min ?? null
  const max = parameter.live_max ?? null
  const step = parameter.live_step ?? null
  if (min === null || max === null || step === null) return parameter.static_values
  const count = Math.round((max - min) / step)
  return Array.from({ length: count + 1 }, (_, index) => latticeValue(min, step, index))
}

/** The stops a control moves over: the static values on the static site, the live lattice otherwise. */
export function controlOptions(parameter: OneDParameter, staticMode: boolean): readonly OneDValue[] {
  return staticMode ? parameter.static_values : liveOptions(parameter)
}

/**
 * The option `raw` names -- the catalogue's own value, so the canonical
 * spelling wins -- or undefined. `raw` is a link's string or a stored value.
 */
export function matchOption(options: readonly OneDValue[], raw: OneDValue): OneDValue | undefined {
  const text = String(raw)
  const number = typeof raw === 'number' ? raw : DECIMAL.test(raw) ? Number(raw) : Number.NaN
  return options.find((option) =>
    typeof option === 'string'
      ? option === text
      : Math.abs(option - number) <= LATTICE_TOLERANCE * Math.max(1, Math.abs(option)),
  )
}

/** Every parameter at its catalogue default. */
export function defaultValues(entry: OneDExperiment): Record<string, OneDValue> {
  return Object.fromEntries(entry.parameters.map((parameter) => [parameter.id, parameter.default]))
}

/** The static site's combinations for one experiment: the cartesian product, catalogue order (spec D12). */
export function staticCombinations(entry: OneDExperiment): Record<string, OneDValue>[] {
  return entry.parameters.reduce<Record<string, OneDValue>[]>(
    (combinations, parameter) =>
      combinations.flatMap((combination) =>
        parameter.static_values.map((value) => ({ ...combination, [parameter.id]: value })),
      ),
    [{}],
  )
}

/** Compare numeric stops in units of their own range, so unlike units do not dominate a suggestion. */
function stopDistance(parameter: OneDParameter, current: OneDValue, candidate: OneDValue): number {
  const stops = parameter.static_values
  if (typeof current === 'number' && typeof candidate === 'number') {
    const numeric = stops.filter((stop): stop is number => typeof stop === 'number')
    const range = Math.max(...numeric) - Math.min(...numeric)
    return Math.abs(current - candidate) / (range || 1)
  }
  const choice = matchOption(stops, current) ?? parameter.default
  return choice === candidate ? 0 : 1
}

/** Prefer the first catalogue-ordered combination on a tie. */
export function nearestStaticValues(entry: OneDExperiment, values: OneDValues, candidates = staticCombinations(entry)) {
  let nearest = candidates[0]
  let bestDistance = Infinity
  for (const candidate of candidates) {
    const distance = entry.parameters.reduce((total, p) =>
      total + stopDistance(p, values[p.id] ?? p.default, candidate[p.id]), 0)
    if (distance < bestDistance) {
      bestDistance = distance
      nearest = candidate
    }
  }
  return nearest
}

/**
 * The box length the resolution parameter divides, where the catalogue
 * exposes it as a parameter: `width` for the infinite well, and the half-width
 * `box` = X of a ±X box. Elsewhere N is not shown.
 */
const BOX_LENGTH: Readonly<Record<string, (values: OneDValues) => number>> = {
  'infinite-well': (values) => Number(values.width),
  'harmonic-oscillator': (values) => 2 * Number(values.box),
  'finite-well': (values) => 2 * Number(values.box),
}

/** 「label = value unit」, plus 「（N = …）」 for a grid spacing whose box is known. */
export function parameterValueText(
  entry: OneDExperiment,
  parameter: OneDParameter,
  value: OneDValue,
  values: OneDValues,
): string {
  const unit = displayUnit(parameter.unit ?? null)
  const base = `${parameter.label} = ${String(value)}${unit === null ? '' : ` ${unit}`}`
  const length = BOX_LENGTH[entry.id]?.(values)
  if (parameter.id !== 'dx' || length === undefined || typeof value !== 'number' || !Number.isFinite(length)) {
    return base
  }
  return `${base}（N = ${Math.round(length / value) - 1}）`
}

/** What the 参数 group draws for each parameter (Part C's `ParameterControl`). */
export function parameterControls(
  entry: OneDExperiment,
  values: OneDValues,
  staticMode: boolean,
): ParameterControl[] {
  return entry.parameters.map((parameter) => {
    const common = {
      id: parameter.id,
      label: parameter.label,
      unit: displayUnit(parameter.unit ?? null),
      value: values[parameter.id] ?? parameter.default,
    }
    const { live_min: min, live_max: max, live_step: step } = parameter
    if (!staticMode && min != null && max != null && step != null) {
      return { ...common, domain: { kind: 'lattice', min, max, step } }
    }
    const options = controlOptions(parameter, staticMode)
    return {
      ...common,
      domain: { kind: 'values', values: options },
      valueTexts: options.map((option) => parameterValueText(entry, parameter, option, values)),
    }
  })
}

/** The 实验 group's rows, in catalogue order. */
export function experimentOptions(catalog: readonly OneDExperiment[]): ExperimentOption[] {
  return catalog.map(({ id, kind, chapter, title, summary }) => ({ id, kind, chapter, title, summary }))
}

export type Lab1dAvailability =
  | { status: 'available' }
  | { status: 'not_precomputed'; reason: string }

/**
 * Whether this combination can be shown. Live: always (the server judges).
 * Static: only if the manifest holds its exact key; otherwise the contract
 * sentence verbatim, then the nearest exported combination (contracts "D
 * produces": 「最近的预计算组合：…」).
 */
export function lab1dAvailability(entry: OneDExperiment, values: OneDValues): Lab1dAvailability {
  const spec = staticCatalogSpec()
  if (spec === null) return { status: 'available' }
  const request = oneDRequest(entry, values)
  if (hasStaticEntry(requestKey(request.route, request.query))) return { status: 'available' }
  const candidates = staticCombinations(entry).filter((combination) => {
    const { route, query } = oneDRequest(entry, combination)
    return hasStaticEntry(requestKey(route, query))
  })
  if (!spec.one_d.experiments.includes(entry.id) || candidates.length === 0) {
    return { status: 'not_precomputed', reason: `${NOT_PRECOMPUTED_DETAIL}目录没有收录这个一维实验。` }
  }
  const nearest = nearestStaticValues(entry, values, candidates)
  const described = entry.parameters
    .map((parameter) => {
      const unit = displayUnit(parameter.unit ?? null)
      return `${parameter.label} = ${String(nearest[parameter.id])}${unit === null ? '' : ` ${unit}`}`
    })
    .join('，')
  return { status: 'not_precomputed', reason: `${NOT_PRECOMPUTED_DETAIL}最近的预计算组合：${described}。` }
}
