import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'

import { parseField2D, QV2D_HEADER_BYTES, renderField2DToRgba } from './qv2d'

interface GoldenMeta {
  byteLength: number
  frames: number
  nx: number
  ny: number
  currentNx: number
  currentNy: number
  densityScales: number[]
  frame0Density: number[][]
  frame0PhaseRad: number[][]
  frame0CurrentX: number[][]
  frame0CurrentY: number[][]
}

function loadGolden(): { buffer: ArrayBuffer; meta: GoldenMeta } {
  const bytes = readFileSync(
    fileURLToPath(new URL('../../../tests/fixtures/qv2d_golden.bin', import.meta.url)),
  )
  const meta = JSON.parse(
    readFileSync(
      fileURLToPath(new URL('../../../tests/fixtures/qv2d_golden.json', import.meta.url)),
      'utf-8',
    ),
  ) as GoldenMeta
  const buffer = bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength) as ArrayBuffer
  return { buffer, meta }
}

describe('parseField2D', () => {
  it('decodes the Python-generated QV2D/1 golden vector byte-for-byte', () => {
    const { buffer, meta } = loadGolden()
    expect(buffer.byteLength).toBe(meta.byteLength)
    const headers = new Headers({ 'X-QuViz-Format': 'QV2D/1' })
    const decoded = parseField2D(buffer, headers)

    expect(decoded.frames).toBe(meta.frames)
    expect(decoded.nx).toBe(meta.nx)
    expect(decoded.ny).toBe(meta.ny)
    expect(decoded.currentNx).toBe(meta.currentNx)
    expect(decoded.currentNy).toBe(meta.currentNy)
    expect(decoded.frameData[0].densityScale).toBeCloseTo(meta.densityScales[0], 5)
    expect(decoded.frameData[1].densityScale).toBe(0)

    for (let ix = 0; ix < decoded.nx; ix += 1) {
      for (let iy = 0; iy < decoded.ny; iy += 1) {
        const idx = ix * decoded.ny + iy
        expect(decoded.frameData[0].density[idx]).toBeCloseTo(meta.frame0Density[ix][iy], 5)
        expect(decoded.frameData[0].phaseRad[idx]).toBeCloseTo(meta.frame0PhaseRad[ix][iy], 5)
      }
    }
    for (let ix = 0; ix < decoded.currentNx; ix += 1) {
      for (let iy = 0; iy < decoded.currentNy; iy += 1) {
        const idx = ix * decoded.currentNy + iy
        expect(decoded.frameData[0].currentX[idx]).toBeCloseTo(meta.frame0CurrentX[ix][iy], 5)
        expect(decoded.frameData[0].currentY[idx]).toBeCloseTo(meta.frame0CurrentY[ix][iy], 5)
      }
    }
  })

  it('rejects bad headers, corrupt metadata, and non-finite payload entries', () => {
    const { buffer } = loadGolden()
    expect(() => parseField2D(buffer, new Headers({ 'X-QuViz-Format': 'QV2D/9' }))).toThrow(
      'X-QuViz-Format',
    )
    expect(() => parseField2D(new ArrayBuffer(8))).toThrow('shorter than')

    const clone = () => buffer.slice(0)
    const badMagic = clone()
    new Uint8Array(badMagic, 0, 4).set([0x4e, 0x4f, 0x50, 0x45])
    expect(() => parseField2D(badMagic)).toThrow('magic')

    const badVersion = clone()
    new DataView(badVersion).setUint16(4, 2, true)
    expect(() => parseField2D(badVersion)).toThrow('version')

    const badFlags = clone()
    new DataView(badFlags).setUint16(6, 1, true)
    expect(() => parseField2D(badFlags)).toThrow('flags')

    const badReserved = clone()
    new DataView(badReserved).setUint8(22, 1)
    expect(() => parseField2D(badReserved)).toThrow('reserved')

    const badDims = clone()
    new DataView(badDims).setUint16(8, 0, true)
    expect(() => parseField2D(badDims)).toThrow('dimensions')

    const badCurDims = clone()
    new DataView(badCurDims).setUint16(14, 0, true)
    expect(() => parseField2D(badCurDims)).toThrow('current dimensions')

    expect(() => parseField2D(buffer.slice(0, buffer.byteLength - 1))).toThrow('size mismatch')

    const badScale = clone()
    new DataView(badScale).setFloat32(QV2D_HEADER_BYTES, Number.NaN, true)
    expect(() => parseField2D(badScale)).toThrow('density scale')

    const badCurrent = clone()
    const currentOffset = QV2D_HEADER_BYTES + 4 + 6 * 2 + 6
    new DataView(badCurrent).setFloat32(currentOffset, Number.POSITIVE_INFINITY, true)
    expect(() => parseField2D(badCurrent)).toThrow('current vector')
  })

  it('rasterizes density and phase modes into opaque RGBA buffers', () => {
    const { buffer } = loadGolden()
    const decoded = parseField2D(buffer)
    const densityRgba = renderField2DToRgba(decoded, 0, 'density')
    const phaseRgba = renderField2DToRgba(decoded, 0, 'phase')
    const zeroRgba = renderField2DToRgba(decoded, 1, 'phase')

    expect(densityRgba).toHaveLength(decoded.nx * decoded.ny * 4)
    expect(phaseRgba).toHaveLength(decoded.nx * decoded.ny * 4)
    expect(densityRgba[3]).toBe(255)
    expect(phaseRgba[3]).toBe(255)
    // Zero-density frame paints neutral grey across all pixels.
    expect(zeroRgba[0]).toBe(zeroRgba[1])
    expect(zeroRgba[1]).toBe(zeroRgba[2])
    expect(zeroRgba[3]).toBe(255)
  })
})
