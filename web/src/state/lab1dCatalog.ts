import { useEffect } from 'react'
import { create } from 'zustand'

import { fetchOneDCatalog } from '../api/client'
import type { OneDExperiment } from '../api/types'

export type Lab1dCatalogStatus = 'idle' | 'loading' | 'ready' | 'error'

export interface Lab1dCatalogState {
  experiments: readonly OneDExperiment[] | null
  status: Lab1dCatalogStatus
  error: string | null
}

const INITIAL: Lab1dCatalogState = { experiments: null, status: 'idle', error: null }

/** The 1D experiment catalogue: loaded once per page, and only when the 1D workbench (or a 1D link) needs it. */
export const useLab1dCatalogStore = create<Lab1dCatalogState>()(() => INITIAL)

let inFlight: Promise<readonly OneDExperiment[] | null> | null = null
let generation = 0

/**
 * Start the catalogue load unless it has started. Idempotent: the Pages
 * suite asserts one `/api/one-d/catalog` request per page (spec §7). Resolves
 * to the catalogue, or null when it could not be loaded.
 */
export function ensureLab1dCatalog(): Promise<readonly OneDExperiment[] | null> {
  if (inFlight !== null) return inFlight
  const current = (generation += 1)
  useLab1dCatalogStore.setState({ status: 'loading', error: null })
  inFlight = fetchOneDCatalog().then(
    (experiments) => {
      if (current === generation) useLab1dCatalogStore.setState({ experiments, status: 'ready', error: null })
      return experiments
    },
    (error: unknown) => {
      if (current === generation) {
        useLab1dCatalogStore.setState({
          experiments: null,
          status: 'error',
          error: error instanceof Error ? error.message : String(error),
        })
      }
      return null
    },
  )
  return inFlight
}

/** The catalogue already on hand, without a request. */
export function lab1dCatalogNow(): readonly OneDExperiment[] | null {
  return useLab1dCatalogStore.getState().experiments
}

/** Forget the catalogue (a test, or a fresh page). A load still in flight can no longer write. */
export function resetLab1dCatalog(): void {
  generation += 1
  inFlight = null
  useLab1dCatalogStore.setState(INITIAL, true)
}

/** The catalogue, with the load started on first use. */
export function useLab1dCatalog(): Lab1dCatalogState {
  useEffect(() => {
    void ensureLab1dCatalog()
  }, [])
  return useLab1dCatalogStore()
}
