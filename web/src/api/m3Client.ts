/**
 * Request builders, static-combination enumerator, and transport-agnostic
 * fetchers for the M3 radial (`/api/radial/*`) and two-dimensional (`/api/two-d/*`)
 * laboratories. Works identically in Live and Static (GitHub Pages) modes.
 */
import { parseField2D } from './qv2d'
import type { ApiRequest } from './requests'
import { getTransport } from './transport'
import type {
  Field2DData,
  RadialExperiment,
  RadialStationaryPayload,
  TwoDEvolutionPayload,
  TwoDExperiment,
  TwoDStationaryPayload,
} from './types'

export const RADIAL_CATALOG_ROUTE = '/api/radial/catalog'
export const RADIAL_STATIONARY_ROUTE = '/api/radial/stationary'
export const TWO_D_CATALOG_ROUTE = '/api/two-d/catalog'
export const TWO_D_STATIONARY_ROUTE = '/api/two-d/stationary'
export const TWO_D_EVOLUTION_ROUTE = '/api/two-d/evolution'
export const TWO_D_FIELD_ROUTE = '/api/two-d/field'

export const RADIAL_CATALOG_REQUEST: ApiRequest = { route: RADIAL_CATALOG_ROUTE, query: null }
export const TWO_D_CATALOG_REQUEST: ApiRequest = { route: TWO_D_CATALOG_ROUTE, query: null }

export type ParamMap = Record<string, string | number>

export function formatParamValue(value: string | number): string {
  if (typeof value === 'string') return value
  if (Math.abs(value - Math.round(value)) <= 1e-12) return String(Math.round(value))
  return String(value)
}

function buildExpQuery(
  experimentId: string,
  parameters: readonly { id: string; default: string | number }[],
  values: ParamMap,
): URLSearchParams {
  const query = new URLSearchParams()
  query.set('exp', experimentId)
  for (const param of parameters) {
    const val = Object.hasOwn(values, param.id) ? values[param.id] : param.default
    query.set(param.id, formatParamValue(val))
  }
  return query
}

export function defaultParamMap(
  parameters: readonly { id: string; default: string | number }[],
): ParamMap {
  const out: ParamMap = {}
  for (const param of parameters) out[param.id] = param.default
  return out
}

export function staticParamCombinations(
  parameters: readonly { id: string; static_values: readonly (string | number)[] }[],
): ParamMap[] {
  let combos: ParamMap[] = [{}]
  for (const param of parameters) {
    const next: ParamMap[] = []
    for (const current of combos) {
      for (const value of param.static_values) {
        next.push({ ...current, [param.id]: value })
      }
    }
    combos = next
  }
  return combos
}

export function radialStationaryRequest(entry: RadialExperiment, values: ParamMap): ApiRequest {
  return {
    route: RADIAL_STATIONARY_ROUTE,
    query: buildExpQuery(entry.id, entry.parameters, values),
  }
}

export function twoDMetadataRequest(entry: TwoDExperiment, values: ParamMap): ApiRequest {
  return {
    route: entry.kind === 'stationary' ? TWO_D_STATIONARY_ROUTE : TWO_D_EVOLUTION_ROUTE,
    query: buildExpQuery(entry.id, entry.parameters, values),
  }
}

export function twoDFieldRequest(entry: TwoDExperiment, values: ParamMap): ApiRequest {
  return {
    route: TWO_D_FIELD_ROUTE,
    query: buildExpQuery(entry.id, entry.parameters, values),
  }
}

async function readErrorDetail(response: Response): Promise<string> {
  try {
    const body = (await response.json()) as { detail?: unknown }
    if (typeof body.detail === 'string' && body.detail.trim() !== '') return body.detail
  } catch {
    // Fall back to HTTP status text when response is not JSON.
  }
  return `请求失败（HTTP ${response.status}）`
}

async function fetchJson<T>(request: ApiRequest, signal?: AbortSignal): Promise<T> {
  const response = await getTransport().request(request.route, request.query, signal)
  if (!response.ok) throw new Error(await readErrorDetail(response))
  return (await response.json()) as T
}

export function parseRadialCatalog(raw: unknown): RadialExperiment[] {
  if (!Array.isArray(raw) || raw.length === 0) {
    throw new Error('径向实验目录必须是非空数组。')
  }
  return raw as RadialExperiment[]
}

export function parseTwoDCatalog(raw: unknown): TwoDExperiment[] {
  if (!Array.isArray(raw) || raw.length === 0) {
    throw new Error('二维实验目录必须是非空数组。')
  }
  return raw as TwoDExperiment[]
}

export async function fetchRadialCatalog(signal?: AbortSignal): Promise<RadialExperiment[]> {
  return parseRadialCatalog(await fetchJson<unknown>(RADIAL_CATALOG_REQUEST, signal))
}

export async function fetchRadialStationary(
  entry: RadialExperiment,
  values: ParamMap,
  signal?: AbortSignal,
): Promise<RadialStationaryPayload> {
  return fetchJson<RadialStationaryPayload>(radialStationaryRequest(entry, values), signal)
}

export async function fetchTwoDCatalog(signal?: AbortSignal): Promise<TwoDExperiment[]> {
  return parseTwoDCatalog(await fetchJson<unknown>(TWO_D_CATALOG_REQUEST, signal))
}

export async function fetchTwoDStationary(
  entry: TwoDExperiment,
  values: ParamMap,
  signal?: AbortSignal,
): Promise<TwoDStationaryPayload> {
  return fetchJson<TwoDStationaryPayload>(twoDMetadataRequest(entry, values), signal)
}

export async function fetchTwoDEvolution(
  entry: TwoDExperiment,
  values: ParamMap,
  signal?: AbortSignal,
): Promise<TwoDEvolutionPayload> {
  return fetchJson<TwoDEvolutionPayload>(twoDMetadataRequest(entry, values), signal)
}

export async function fetchTwoDField(
  entry: TwoDExperiment,
  values: ParamMap,
  signal?: AbortSignal,
): Promise<Field2DData> {
  const req = twoDFieldRequest(entry, values)
  const response = await getTransport().request(req.route, req.query, signal)
  if (!response.ok) throw new Error(await readErrorDetail(response))
  const buffer = await response.arrayBuffer()
  return parseField2D(buffer, response.headers)
}
