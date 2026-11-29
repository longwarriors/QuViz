/** @vitest-environment jsdom */
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { act, createElement } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { setStaticCatalog } from '../api/capability'
import { parseOneDCatalog, parseOneDEvolutionPayload, parseOneDStationaryPayload } from '../api/lab1dContract'
import type { OneDValues } from '../api/requests'
import { parseStaticSpec } from '../api/staticCatalog'
import type { OneDExperiment, OneDEvolutionPayload, OneDStationaryPayload } from '../api/types'
import { mount, type MountedTree } from '../test/mount'

const client = vi.hoisted(() => ({
  stationary: vi.fn<(entry: unknown, values: unknown, signal?: AbortSignal) => Promise<OneDStationaryPayload>>(),
  evolution: vi.fn<(entry: unknown, values: unknown, signal?: AbortSignal) => Promise<OneDEvolutionPayload>>(),
}))
vi.mock('../api/client', () => ({ fetchOneDStationary: client.stationary, fetchOneDEvolution: client.evolution }))

import {
  LAB1D_DEBOUNCE_MS,
  lab1dSceneStatus,
  lab1dStageStatus,
  useLab1dAsset,
  type Lab1dAssetState,
} from './useLab1dAsset'

// jsdom specs resolve fixtures from the working directory (web/), as urlState.test.ts does:
// Vite rewrites `new URL(<template>, import.meta.url)` into an asset glob under jsdom.
const visual = (name: string): unknown =>
  JSON.parse(readFileSync(resolve(process.cwd(), '..', 'tests', 'fixtures', 'visual', name), 'utf-8'))
const CATALOG = parseOneDCatalog(visual('catalog-one-d.json'))
const STATIONARY = parseOneDStationaryPayload(visual('one-d-infinite-well-dx0.25.json'))
const EVOLUTION = parseOneDEvolutionPayload(visual('one-d-free-packet-small.json'))
const SPEC = parseStaticSpec(JSON.parse(readFileSync(resolve(process.cwd(), 'tools', 'fixtures', 'spec.json'), 'utf-8')))
const experiment = (id: string): OneDExperiment => CATALOG.find((entry) => entry.id === id) as OneDExperiment
const WELL = experiment('infinite-well')
const PACKET = experiment('free-packet')

let seen: Lab1dAssetState[] = []
function Probe({ entry, values, live }: { entry: OneDExperiment | null; values: OneDValues; live: boolean }) {
  seen.push(useLab1dAsset(entry, values, live))
  return null
}
const last = (): Lab1dAssetState => seen[seen.length - 1]
const probe = (entry: OneDExperiment | null, values: OneDValues, live: boolean) =>
  createElement(Probe, { entry, values, live })

async function settle(): Promise<void> {
  const scope = globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }
  scope.IS_REACT_ACT_ENVIRONMENT = true
  try {
    await act(async () => {
      await Promise.resolve()
    })
  } finally {
    delete scope.IS_REACT_ACT_ENVIRONMENT
  }
}

async function advance(ms: number): Promise<void> {
  const scope = globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }
  scope.IS_REACT_ACT_ENVIRONMENT = true
  try {
    await act(async () => {
      vi.advanceTimersByTime(ms)
      await Promise.resolve()
    })
  } finally {
    delete scope.IS_REACT_ACT_ENVIRONMENT
  }
}

let tree: MountedTree | null = null

beforeEach(() => {
  seen = []
  client.stationary.mockReset()
  client.evolution.mockReset()
})

afterEach(async () => {
  await tree?.unmount()
  tree = null
  setStaticCatalog(null)
  vi.useRealTimers()
  vi.restoreAllMocks()
})

describe('useLab1dAsset', () => {
  it('is idle with no experiment, and fetches nothing', async () => {
    tree = await mount(probe(null, {}, true))
    expect(last()).toEqual({ model: null, references: [], roundTripMs: null, status: 'idle', error: null, identity: null })
    expect(client.stationary).not.toHaveBeenCalled()
  })

  it('fetches a static combination at once and says the time is precomputed', async () => {
    const key = '/api/one-d/stationary?exp=infinite-well&width=2&dx=0.25'
    setStaticCatalog({
      format: 'quviz-static/1',
      version: '0000000000000000',
      spec: SPEC,
      entries: { [key]: { file: 'files/000000000000000000000000.json', status: 200, content_type: 'application/json', headers: {} } },
    })
    client.stationary.mockResolvedValue(STATIONARY)
    tree = await mount(probe(WELL, { width: 2, dx: 0.25 }, false))
    await settle()

    expect(client.stationary).toHaveBeenCalledTimes(1)
    expect(client.stationary.mock.calls[0].slice(0, 2)).toEqual([WELL, { width: 2, dx: 0.25 }])
    expect(last()).toMatchObject({ status: 'ready', error: null, identity: key, references: STATIONARY.metadata.references })
    expect(last().model?.identity).toBe(key)
    expect(last().roundTripMs).toBeNull()
  })

  it('refuses, without a request, a combination the static site did not export', async () => {
    setStaticCatalog({
      format: 'quviz-static/1', version: '0000000000000000', spec: SPEC,
      entries: {
        '/api/one-d/stationary?exp=infinite-well&width=2&dx=0.25': {
          file: 'files/000000000000000000000000.json', status: 200, content_type: 'application/json', headers: {},
        },
      },
    })
    tree = await mount(probe(WELL, { width: 3, dx: 0.25 }, false))
    expect(client.stationary).not.toHaveBeenCalled()
    expect(last().status).toBe('unavailable')
    expect(last().error).toContain('最近的预计算组合：')
    expect(last().model).toBeNull()
  })

  it('waits 300 ms after the last live change, aborts the superseded request, and measures the round trip', async () => {
    vi.useFakeTimers()
    const clock = vi.spyOn(performance, 'now')
    clock.mockReturnValueOnce(100).mockReturnValueOnce(912.4)
    client.evolution.mockResolvedValue(EVOLUTION)

    tree = await mount(probe(PACKET, { k: 2, dx: 0.4 }, true))
    expect(last().status).toBe('loading')
    await advance(LAB1D_DEBOUNCE_MS - 1)
    expect(client.evolution).not.toHaveBeenCalled()
    await tree.update(probe(PACKET, { k: 2.5, dx: 0.4 }, true))
    await advance(LAB1D_DEBOUNCE_MS - 1)
    expect(client.evolution).not.toHaveBeenCalled()
    await advance(1)
    expect(client.evolution).toHaveBeenCalledTimes(1)
    expect(client.evolution.mock.calls[0][1]).toEqual({ k: 2.5, dx: 0.4 })
    await settle()
    expect(last().status).toBe('ready')
    expect(last().identity).toBe('/api/one-d/evolution?exp=free-packet&k=2.5&dx=0.4')
    expect(last().roundTripMs).toBeCloseTo(812.4)
  })

  it.each(['resolved', 'rejected'])('ignores an aborted %s response after a newer one is drawn', async (outcome) => {
    let finish!: () => void
    client.stationary.mockReturnValueOnce(new Promise((resolve, reject) => {
      finish = () => outcome === 'resolved' ? resolve(STATIONARY) : reject(new Error('old request'))
    }))
    tree = await mount(probe(WELL, { width: 2, dx: 0.25 }, false))
    const firstSignal = client.stationary.mock.calls[0][2]
    client.evolution.mockResolvedValueOnce(EVOLUTION)
    await tree.update(probe(PACKET, { k: 2, dx: 0.4 }, false))
    expect(firstSignal?.aborted).toBe(true)
    const showing = last()
    finish()
    await settle()
    expect(last()).toBe(showing)
    expect(last().model?.kind).toBe('evolution')
  })

  it('keeps the last picture while the next loads, and after a failure', async () => {
    vi.useFakeTimers()
    client.evolution.mockResolvedValueOnce(EVOLUTION)
    tree = await mount(probe(PACKET, { k: 2, dx: 0.4 }, true))
    await advance(LAB1D_DEBOUNCE_MS)
    await settle()
    const first = last().model

    let fail: (error: Error) => void = () => undefined
    client.evolution.mockReturnValueOnce(new Promise((_resolve, reject) => (fail = reject)))
    await tree.update(probe(PACKET, { k: 3, dx: 0.4 }, true))
    expect(last()).toMatchObject({ status: 'loading', model: first })
    expect(lab1dSceneStatus(last())).toEqual({ loading: false, refreshing: true })
    expect(lab1dStageStatus(last())).toBe('loading')

    await advance(LAB1D_DEBOUNCE_MS)
    fail(new Error('workload over budget'))
    await settle()
    expect(last()).toMatchObject({ status: 'error', error: 'workload over budget', model: first })
  })

  it('aborts the request in flight when unmounted, and reports nothing after', async () => {
    let resolve: (payload: OneDStationaryPayload) => void = () => undefined
    client.stationary.mockReturnValue(new Promise((done) => (resolve = done)))
    tree = await mount(probe(WELL, { width: 2, dx: 0.25 }, false))
    const signal = client.stationary.mock.calls[0][2] as AbortSignal
    const count = seen.length
    await tree.unmount()
    tree = null
    expect(signal.aborted).toBe(true)
    resolve(STATIONARY)
    await Promise.resolve()
    expect(seen.length).toBe(count)
  })

  it('reports a non-Error rejection as text', async () => {
    client.stationary.mockRejectedValue('plain failure')
    tree = await mount(probe(WELL, { width: 2, dx: 0.25 }, false))
    await settle()
    expect(last()).toMatchObject({ status: 'error', error: 'plain failure' })
  })
})

describe('what the chip and the stage are told', () => {
  const asset = (patch: Partial<Lab1dAssetState>): Lab1dAssetState => ({
    model: null,
    references: [],
    roundTripMs: null,
    status: 'idle',
    error: null,
    identity: null,
    ...patch,
  })
  const model = { identity: 'k' } as Lab1dAssetState['model']

  it.each<[Partial<Lab1dAssetState>, ReturnType<typeof lab1dSceneStatus>, ReturnType<typeof lab1dStageStatus>]>([
    [{ status: 'idle' }, { loading: true }, 'loading'],
    [{ status: 'loading' }, { loading: true }, 'loading'],
    [{ status: 'loading', model, identity: 'j' }, { loading: false, refreshing: true }, 'loading'],
    [{ status: 'ready', model, identity: 'k' }, { loading: false }, 'ready'],
    [{ status: 'ready', model, identity: 'j' }, { loading: false }, 'loading'],
    [{ status: 'error', error: 'boom' }, { loading: false, error: 'boom' }, 'error'],
    [{ status: 'error' }, { loading: false, error: '未知错误' }, 'error'],
    [
      { status: 'unavailable', error: '静态教材版未预计算这一组合。' },
      { loading: false, unavailable: { kind: '一维实验', reason: '静态教材版未预计算这一组合。', refusal: 'not_precomputed' } },
      'error',
    ],
    [
      { status: 'unavailable' },
      { loading: false, unavailable: { kind: '一维实验', reason: '', refusal: 'not_precomputed' } },
      'error',
    ],
  ])('%j', (patch, chip, stage) => {
    expect(lab1dSceneStatus(asset(patch))).toEqual(chip)
    expect(lab1dStageStatus(asset(patch))).toBe(stage)
  })
})
