import { useEffect, useMemo, useState } from 'react'

import { fetchOneDEvolution, fetchOneDStationary } from '../api/client'
import { lab1dReferences, toLab1dModel } from '../api/lab1dAdapter'
import { lab1dAvailability } from '../api/lab1dCapability'
import { oneDRequest, type OneDValues } from '../api/requests'
import { runtimeMode } from '../api/runtimeMode'
import { requestKey } from '../api/transport'
import type { OneDExperiment, SceneStatus } from '../api/types'
import type { Lab1dModel } from './lab1d/model'

/** Spec §4.4: live requests wait this long after the last control change. */
export const LAB1D_DEBOUNCE_MS = 300

export type Lab1dAssetStatus = 'idle' | 'loading' | 'ready' | 'error' | 'unavailable'

export interface Lab1dAssetState {
  /** The last payload drawn, as a view model; kept (and dimmed by the stage) while a newer one loads. */
  model: Lab1dModel | null
  /** `metadata.references` of that payload. */
  references: readonly string[]
  roundTripMs: number | null
  status: Lab1dAssetStatus
  /** The error message (`error`) or the static site's reason (`unavailable`). */
  error: string | null
  /** The request key being shown or fetched, or null. */
  identity: string | null
}

const IDLE: Lab1dAssetState = { model: null, references: [], roundTripMs: null, status: 'idle', error: null, identity: null }

const messageOf = (error: unknown): string => (error instanceof Error ? error.message : String(error))

/**
 * The 1D payload for one experiment and parameter combination.
 *
 * - Live: waits `LAB1D_DEBOUNCE_MS` after the last change, then fetches;
 *   a newer combination aborts the older request. The round trip is measured
 *   here, because payloads carry no timing (spec D26).
 * - Static: asks the manifest first; a combination it lacks is `unavailable`
 *   with the contract sentence and the nearest exported combination, and no
 *   request is made.
 */
export function useLab1dAsset(
  entry: OneDExperiment | null,
  values: OneDValues,
  live: boolean = runtimeMode() === 'live',
): Lab1dAssetState {
  const availability = useMemo(() => entry === null ? null : lab1dAvailability(entry, values), [entry, values])
  const reason = availability?.status === 'not_precomputed' ? availability.reason : null
  const request = entry === null || reason !== null ? null : oneDRequest(entry, values)
  const key = request === null ? null : requestKey(request.route, request.query)
  const [state, setState] = useState<Lab1dAssetState>(IDLE)

  useEffect(() => {
    if (key === null || entry === null) {
      setState(IDLE)
      return undefined
    }
    const controller = new AbortController()
    setState((previous) => ({ ...previous, status: 'loading', error: null, identity: key }))
    const run = async (): Promise<void> => {
      const started = performance.now()
      try {
        const answer = entry.kind === 'stationary'
          ? await fetchOneDStationary(entry, values, controller.signal)
          : await fetchOneDEvolution(entry, values, controller.signal)
        if (controller.signal.aborted) return
        setState({
          model: toLab1dModel(answer, key),
          references: lab1dReferences(answer),
          roundTripMs: live ? performance.now() - started : null,
          status: 'ready',
          error: null,
          identity: key,
        })
      } catch (error) {
        if (controller.signal.aborted) return
        setState((previous) => ({ ...previous, status: 'error', error: messageOf(error), identity: key }))
      }
    }
    const timer = live ? window.setTimeout(run, LAB1D_DEBOUNCE_MS) : null
    if (timer === null) void run()
    return () => {
      controller.abort()
      if (timer !== null) window.clearTimeout(timer)
    }
    // The canonical key includes the route, experiment and every parameter.
    // Reapplying a link with the same payload must not restart its request.
  }, [key, live])

  if (reason !== null) return { ...IDLE, status: 'unavailable', error: reason }
  if (key === null) return IDLE
  if (state.identity !== key) return { ...state, status: 'loading', identity: key, error: null }
  return state
}

/** The status chip's reading of a 1D asset: the same five cases, the same precedence. */
export function lab1dSceneStatus(asset: Lab1dAssetState): SceneStatus {
  switch (asset.status) {
    case 'error':
      return { loading: false, error: asset.error ?? '未知错误' }
    case 'unavailable':
      return {
        loading: false,
        unavailable: { kind: '一维实验', reason: asset.error ?? '', refusal: 'not_precomputed' },
      }
    case 'ready':
      return { loading: false }
    default:
      return asset.model === null ? { loading: true } : { loading: false, refreshing: true }
  }
}

/** What the stage is told: ready only once the model on screen answers the request asked. */
export function lab1dStageStatus(asset: Lab1dAssetState): 'loading' | 'ready' | 'error' {
  if (asset.status === 'error' || asset.status === 'unavailable') return 'error'
  return asset.status === 'ready' && asset.model !== null && asset.model.identity === asset.identity
    ? 'ready'
    : 'loading'
}
