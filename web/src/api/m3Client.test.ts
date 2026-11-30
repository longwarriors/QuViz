import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { afterEach, describe, expect, it } from 'vitest'

import {
  defaultParamMap,
  fetchRadialCatalog,
  fetchRadialStationary,
  fetchTwoDCatalog,
  fetchTwoDEvolution,
  fetchTwoDField,
  fetchTwoDStationary,
  formatParamValue,
  parseRadialCatalog,
  parseTwoDCatalog,
  radialStationaryRequest,
  staticParamCombinations,
  twoDFieldRequest,
  twoDMetadataRequest,
} from './m3Client'
import { requestKey, resetTransport, setTransport } from './transport'
import type { RadialExperiment, TwoDExperiment } from './types'

const RADIAL_CAT = JSON.parse(
  readFileSync(
    fileURLToPath(new URL('../../../tests/fixtures/visual/catalog-radial.json', import.meta.url)),
    'utf-8',
  ),
) as RadialExperiment[]

const TWO_D_CAT = JSON.parse(
  readFileSync(
    fileURLToPath(new URL('../../../tests/fixtures/visual/catalog-two-d.json', import.meta.url)),
    'utf-8',
  ),
) as TwoDExperiment[]

const GOLDEN_BIN = (() => {
  const b = readFileSync(
    fileURLToPath(new URL('../../../tests/fixtures/qv2d_golden.bin', import.meta.url)),
  )
  return b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength) as ArrayBuffer
})()

afterEach(() => {
  resetTransport()
})

describe('m3Client request formation and fetchers', () => {
  it('builds canonical query strings and static combinations', () => {
    expect(formatParamValue('on')).toBe('on')
    expect(formatParamValue(400.0)).toBe('400')
    expect(formatParamValue(0.05)).toBe('0.05')

    const coulomb = RADIAL_CAT[0]
    expect(defaultParamMap(coulomb.parameters)).toEqual({ z: 1, ell: 0, rmax: 60, points: 400 })
    const rReq = radialStationaryRequest(coulomb, { z: 2 })
    expect(requestKey(rReq.route, rReq.query)).toBe(
      '/api/radial/stationary?exp=coulomb&z=2&ell=0&rmax=60&points=400',
    )
    expect(staticParamCombinations(coulomb.parameters)).toHaveLength(6)

    const ho = TWO_D_CAT[0]
    const ds = TWO_D_CAT[2]
    expect(requestKey(twoDMetadataRequest(ho, {}).route, twoDMetadataRequest(ho, {}).query)).toBe(
      '/api/two-d/stationary?exp=harmonic-oscillator&ratio=1&basis=angular-momentum&grid=48',
    )
    expect(requestKey(twoDMetadataRequest(ds, {}).route, twoDMetadataRequest(ds, {}).query)).toBe(
      '/api/two-d/evolution?exp=double-slit&sep=4&k=3.5&cap=on&grid=128',
    )
    expect(requestKey(twoDFieldRequest(ds, {}).route, twoDFieldRequest(ds, {}).query)).toBe(
      '/api/two-d/field?exp=double-slit&sep=4&k=3.5&cap=on&grid=128',
    )
  })

  it('rejects malformed catalog shapes', () => {
    expect(() => parseRadialCatalog([])).toThrow('径向实验目录')
    expect(() => parseTwoDCatalog({})).toThrow('二维实验目录')
  })

  it('fetches JSON payloads, QV2D binary streams, and surfaces 422/HTTP errors', async () => {
    setTransport({
      async request(route) {
        if (route === '/api/radial/catalog') {
          return new Response(JSON.stringify(RADIAL_CAT), { status: 200 })
        }
        if (route === '/api/two-d/catalog') {
          return new Response(JSON.stringify(TWO_D_CAT), { status: 200 })
        }
        if (route === '/api/radial/stationary') {
          return new Response(JSON.stringify({ experiment: 'coulomb' }), { status: 200 })
        }
        if (route === '/api/two-d/stationary') {
          return new Response(JSON.stringify({ experiment: 'harmonic-oscillator' }), { status: 200 })
        }
        if (route === '/api/two-d/evolution') {
          return new Response(JSON.stringify({ detail: '参数越界' }), { status: 422 })
        }
        if (route === '/api/two-d/field') {
          return new Response(GOLDEN_BIN, {
            status: 200,
            headers: { 'X-QuViz-Format': 'QV2D/1' },
          })
        }
        return new Response('broken', { status: 500 })
      },
    })

    expect(await fetchRadialCatalog()).toHaveLength(3)
    expect(await fetchTwoDCatalog()).toHaveLength(4)
    expect((await fetchRadialStationary(RADIAL_CAT[0], {})).experiment).toBe('coulomb')
    expect((await fetchTwoDStationary(TWO_D_CAT[0], {})).experiment).toBe('harmonic-oscillator')
    await expect(fetchTwoDEvolution(TWO_D_CAT[2], {})).rejects.toThrow('参数越界')
    const field = await fetchTwoDField(TWO_D_CAT[2], {})
    expect(field.frames).toBe(2)

    // Non-JSON error fallback on binary route
    setTransport({
      async request() {
        return new Response('internal error', { status: 500 })
      },
    })
    await expect(fetchTwoDField(TWO_D_CAT[2], {})).rejects.toThrow('HTTP 500')
  })
})
