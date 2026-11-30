/**
 * QV2D/1 compact little-endian binary decoder and RGBA rasterizer for 2D fields.
 *
 * Mirrors `src/quviz/lab2d/binary.py` byte-for-byte and reuses the shared color
 * wheel (`phaseRgb`, `sequentialRgb`, `SLICE_NEUTRAL_RGB`) from `scene/sliceColor.ts`
 * so 2D wavefunctions carry the exact same phase and magnitude conventions as 3D slices.
 */
import { phaseRgb, sequentialRgb, SLICE_NEUTRAL_RGB } from '../scene/sliceColor'
import type { Field2DData, Field2DFrame } from './types'

export const QV2D_HEADER_BYTES = 32
export const QV2D_EXPECTED_MAGIC = 'QV2D'
export const QV2D_SUPPORTED_VERSION = 1
export const QV2D_FORMAT_HEADER = 'QV2D/1'

const U16_MAX = 65535
const U8_MAX = 255
const TWO_PI = 2 * Math.PI

export type Field2DColorMode = 'density' | 'phase'

export function parseField2D(buffer: ArrayBuffer, headers?: Headers): Field2DData {
  if (headers !== undefined) {
    const format = headers.get('X-QuViz-Format')
    if (format !== null && format !== QV2D_FORMAT_HEADER) {
      throw new Error(`Unexpected QV2D header X-QuViz-Format: ${format}`)
    }
  }
  if (buffer.byteLength < QV2D_HEADER_BYTES) {
    throw new Error(`QV2D payload is shorter than the ${QV2D_HEADER_BYTES}-byte header.`)
  }
  const magic = new TextDecoder().decode(new Uint8Array(buffer, 0, 4))
  if (magic !== QV2D_EXPECTED_MAGIC) {
    throw new Error(`Unexpected QV2D magic: ${magic}`)
  }
  const view = new DataView(buffer)
  const version = view.getUint16(4, true)
  const flags = view.getUint16(6, true)
  const frames = view.getUint16(8, true)
  const nx = view.getUint16(10, true)
  const ny = view.getUint16(12, true)
  const currentNx = view.getUint16(14, true)
  const currentNy = view.getUint16(16, true)
  if (version !== QV2D_SUPPORTED_VERSION) {
    throw new Error(`Unsupported QV2D version: ${version}`)
  }
  if (flags !== 0) {
    throw new Error(`Unsupported non-zero QV2D flags: ${flags}`)
  }
  for (let offset = 18; offset < QV2D_HEADER_BYTES; offset += 1) {
    if (view.getUint8(offset) !== 0) {
      throw new Error(`Non-zero reserved byte at QV2D header offset ${offset}.`)
    }
  }
  if (frames < 1 || nx < 1 || ny < 1) {
    throw new Error(`Invalid QV2D dimensions: frames=${frames}, nx=${nx}, ny=${ny}`)
  }
  if ((currentNx === 0) !== (currentNy === 0)) {
    throw new Error(`Invalid QV2D current dimensions: ${currentNx}x${currentNy}`)
  }

  const cells = nx * ny
  const curCells = currentNx * currentNy
  const frameBytes = 4 + cells * 2 + cells + curCells * 2 * 4
  const expectedBytes = QV2D_HEADER_BYTES + frames * frameBytes
  if (buffer.byteLength !== expectedBytes) {
    throw new Error(`QV2D size mismatch: expected ${expectedBytes}, got ${buffer.byteLength}`)
  }

  const frameData: Field2DFrame[] = []
  let offset = QV2D_HEADER_BYTES
  for (let frameIdx = 0; frameIdx < frames; frameIdx += 1) {
    const densityScale = view.getFloat32(offset, true)
    offset += 4
    if (!Number.isFinite(densityScale) || densityScale < 0) {
      throw new Error(`Invalid QV2D density scale at frame ${frameIdx}: ${densityScale}`)
    }
    const density = new Float32Array(cells)
    for (let i = 0; i < cells; i += 1) {
      const q = view.getUint16(offset, true)
      offset += 2
      density[i] = (q / U16_MAX) * densityScale
    }
    const phaseRad = new Float32Array(cells)
    for (let i = 0; i < cells; i += 1) {
      const q = view.getUint8(offset)
      offset += 1
      phaseRad[i] = (q / U8_MAX) * TWO_PI - Math.PI
    }
    const currentX = new Float32Array(curCells)
    const currentY = new Float32Array(curCells)
    for (let i = 0; i < curCells; i += 1) {
      const jx = view.getFloat32(offset, true)
      const jy = view.getFloat32(offset + 4, true)
      offset += 8
      if (!Number.isFinite(jx) || !Number.isFinite(jy)) {
        throw new Error(`Non-finite QV2D current vector at frame ${frameIdx}, cell ${i}.`)
      }
      currentX[i] = jx
      currentY[i] = jy
    }
    frameData.push({ densityScale, density, phaseRad, currentX, currentY })
  }

  return { frames, nx, ny, currentNx, currentNy, frameData }
}

/**
 * Rasterize one frame `(nx, ny)` into an RGBA buffer of width `nx` and height `ny`
 * (canvas origin top-left, so physical +y is at the top row `row = ny - 1 - iy`).
 */
export function renderField2DToRgba(
  field: Field2DData,
  frameIndex: number,
  mode: Field2DColorMode,
): Uint8ClampedArray {
  const clampedFrame = Math.min(Math.max(0, Math.trunc(frameIndex)), field.frames - 1)
  const frame = field.frameData[clampedFrame]
  const { nx, ny } = field
  const rgba = new Uint8ClampedArray(nx * ny * 4)
  const scale = frame.densityScale

  for (let ix = 0; ix < nx; ix += 1) {
    for (let iy = 0; iy < ny; iy += 1) {
      const src = ix * ny + iy
      const row = ny - 1 - iy
      const dst = (row * nx + ix) * 4
      const rel = scale > 0 ? Math.sqrt(Math.max(0, frame.density[src] / scale)) : 0
      let r: number
      let g: number
      let b: number
      if (mode === 'density') {
        ;[r, g, b] = sequentialRgb(rel)
      } else if (rel <= 0.01) {
        ;[r, g, b] = SLICE_NEUTRAL_RGB
      } else {
        const [pr, pg, pb] = phaseRgb(frame.phaseRad[src])
        r = SLICE_NEUTRAL_RGB[0] + rel * (pr - SLICE_NEUTRAL_RGB[0])
        g = SLICE_NEUTRAL_RGB[1] + rel * (pg - SLICE_NEUTRAL_RGB[1])
        b = SLICE_NEUTRAL_RGB[2] + rel * (pb - SLICE_NEUTRAL_RGB[2])
      }
      rgba[dst] = Math.round(r * 255)
      rgba[dst + 1] = Math.round(g * 255)
      rgba[dst + 2] = Math.round(b * 255)
      rgba[dst + 3] = 255
    }
  }
  return rgba
}
