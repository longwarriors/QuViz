/** @vitest-environment jsdom */
import { createElement } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import type { OneDExperiment } from '../api/types'
import { mount } from '../test/mount'

const client = vi.hoisted(() => ({ catalog: vi.fn<(signal?: AbortSignal) => Promise<OneDExperiment[]>>() }))
vi.mock('../api/client', () => ({ fetchOneDCatalog: client.catalog }))

import { ensureLab1dCatalog, lab1dCatalogNow, resetLab1dCatalog, useLab1dCatalog, useLab1dCatalogStore } from './lab1dCatalog'

const ENTRY = { id: 'infinite-well' } as OneDExperiment
const flush = (): Promise<void> => new Promise((resolve) => setTimeout(resolve, 0))

beforeEach(() => {
  resetLab1dCatalog()
  client.catalog.mockReset()
})

describe('ensureLab1dCatalog', () => {
  it('asks once however many callers ask, and remembers the answer', async () => {
    client.catalog.mockResolvedValue([ENTRY])
    const first = ensureLab1dCatalog()
    expect(ensureLab1dCatalog()).toBe(first)
    expect(useLab1dCatalogStore.getState().status).toBe('loading')
    await expect(first).resolves.toEqual([ENTRY])
    expect(client.catalog).toHaveBeenCalledTimes(1)
    expect(useLab1dCatalogStore.getState()).toEqual({ experiments: [ENTRY], status: 'ready', error: null })
    expect(lab1dCatalogNow()).toEqual([ENTRY])
  })

  it('resolves null and records why when the catalogue cannot load', async () => {
    client.catalog.mockRejectedValue(new Error('offline'))
    await expect(ensureLab1dCatalog()).resolves.toBeNull()
    expect(useLab1dCatalogStore.getState()).toEqual({ experiments: null, status: 'error', error: 'offline' })
    resetLab1dCatalog()
    client.catalog.mockRejectedValue('plain')
    await ensureLab1dCatalog()
    expect(useLab1dCatalogStore.getState().error).toBe('plain')
  })

  it('lets a reset win over an answer still in flight', async () => {
    let settle: (value: OneDExperiment[]) => void = () => undefined
    client.catalog.mockReturnValue(new Promise((resolve) => (settle = resolve)))
    const late = ensureLab1dCatalog()
    resetLab1dCatalog()
    settle([ENTRY])
    await late
    expect(useLab1dCatalogStore.getState()).toEqual({ experiments: null, status: 'idle', error: null })
    client.catalog.mockRejectedValue(new Error('gone'))
    const failing = ensureLab1dCatalog()
    resetLab1dCatalog()
    await failing
    expect(useLab1dCatalogStore.getState().status).toBe('idle')
  })
})

describe('useLab1dCatalog', () => {
  it('starts the load when first used and re-renders with the answer', async () => {
    client.catalog.mockResolvedValue([ENTRY])
    let seen: string[] = []
    function Probe() {
      const state = useLab1dCatalog()
      seen = [...seen, state.status]
      return null
    }
    const tree = await mount(createElement(Probe))
    try {
      await flush()
      await tree.update(createElement(Probe))
      expect(client.catalog).toHaveBeenCalledTimes(1)
      expect(seen.at(-1)).toBe('ready')
    } finally {
      await tree.unmount()
    }
  })
})
