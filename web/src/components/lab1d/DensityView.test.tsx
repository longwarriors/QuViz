import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'

import { barrierModel, freePacketModel, ringPacketModel } from '../../test/lab1dFixtures'
import { DensityView, energyDomain, spreadIntervals, type DensityViewProps } from './DensityView'
import type { EvolutionModel } from './model'

const RECT = { x: 0, y: 0, width: 860, height: 640 }

const render = (props: Partial<DensityViewProps> & { model: EvolutionModel }): string =>
  renderToStaticMarkup(createElement('svg', null, createElement(DensityView, { frame: 0, overlays: [], rect: RECT, ...props })))

/** The left axis block, whose ticks must not move while the movie plays. */
const leftAxis = (markup: string): string => markup.match(/<g class="qv-chart-axis" data-axis="y">[\s\S]*?<\/g>/)?.[0] ?? ''

describe('energyDomain', () => {
  it('runs from min(V, ⟨H⟩) to twice ⟨H⟩ above it, padded 8 %', () => {
    // V = 0, ⟨H⟩ = 8.03125: [0, 16.0625] padded by 8 % of its span.
    const [low, high] = energyDomain(freePacketModel())
    expect(low).toBeCloseTo(-1.285, 12)
    expect(high).toBeCloseTo(17.3475, 12)
  })

  it('stretches to show a barrier top that is at most four times ⟨H⟩ high', () => {
    // V₀ = 1 ≤ 4 × 0.505, so the barrier top is inside: [0, 1.01] padded.
    const [low, high] = energyDomain(barrierModel())
    expect(low).toBeCloseTo(-0.0808, 12)
    expect(high).toBeCloseTo(1.0908, 12)
  })
})

describe('DensityView', () => {
  it('fills |ψ|² on a y range fixed for the whole run and marks ⟨H⟩ on the energy axis', () => {
    const packet = freePacketModel()
    const early = render({ model: packet, frame: 0 })
    const late = render({ model: packet, frame: 120 })
    expect(leftAxis(early)).toBe(leftAxis(late))
    expect(early).not.toBe(late)
    expect(early).toContain('data-density="0"')
    const gradient = early.match(/<linearGradient id="([^"]+)"/)?.[1]
    expect(gradient).toBeTruthy()
    expect(early).toContain(`class="qv-lab1d-density-area" fill="url(#${gradient})"`)
    expect(early).toContain('stop-opacity="0.18"')
    expect(early).toContain('stop-opacity="0.02"')
    expect(late).toContain('data-density="120"')
    expect(early).toContain('⟨H⟩ = 8.0313 Ha')
    expect(early).toContain('data-energy-expectation=""')
    expect(early).toContain('data-axis="energy"')
    expect(early).toContain('V, ⟨H⟩ / Ha')
    expect(early).not.toMatch(/NaN|Infinity/)
  })

  it('clamps a frame outside the run', () => {
    expect(render({ model: freePacketModel(), frame: 500 })).toContain('data-frame="120"')
    expect(render({ model: freePacketModel(), frame: -4 })).toContain('data-frame="0"')
  })

  it('draws re, im, ref and mean only when asked', () => {
    const packet = freePacketModel()
    const plain = render({ model: packet, frame: 30 })
    expect(plain).not.toMatch(/data-psi-part|data-reference-density|qv-lab1d-mean/)
    const all = render({ model: packet, frame: 30, overlays: ['re', 'im', 'ref', 'mean'] })
    expect(all).toContain('data-psi-part="re"')
    expect(all).toContain('data-psi-part="im"')
    expect(all).toContain('data-reference-density="30"')
    expect(all).toContain('class="qv-lab1d-mean"')
    expect(all).toContain('Re ψ、Im ψ 按 √max|ψ|² 缩放')
    expect(all.replaceAll('&gt;', '>')).toContain(`符号约定：${packet.signConvention}`)
  })

  it('shows no reference density where the payload has none', () => {
    expect(render({ model: barrierModel(), overlays: ['ref'] })).not.toContain('data-reference-density')
  })

  it('explains undersampling and hides misleading real and imaginary curves even if selected by a link', () => {
    const base = freePacketModel()
    const model = {
      ...base, times: [0], x: [0, 1, 2], psiReal: [[1, 0, -1]], psiImag: [[0, 1, 0]],
    }
    const markup = render({ model, overlays: ['re', 'im'] })
    expect(markup).toContain('少于 6 个')
    expect(markup).not.toContain('data-psi-part')
  })

  it('labels the region probabilities at the frame, and draws V with its exact steps', () => {
    const markup = render({ model: barrierModel(), frame: 120 })
    expect(markup).toContain('data-region="p_left"')
    expect(markup).toContain('data-region="p_barrier"')
    expect(markup).toContain('data-region="p_right"')
    expect(markup).toContain('P_R = 0.0760')
    expect(markup).toContain('data-potential=""')
    expect(render({ model: freePacketModel() })).not.toContain('data-region')
  })

  it('draws the periodic seam for a ring packet and computational walls for a box', () => {
    expect(render({ model: ringPacketModel() })).toMatch(/data-wall="right" data-wall-kind="periodic"/)
    expect(render({ model: freePacketModel() })).toMatch(/data-wall="left" data-wall-kind="computational"/)
  })

  it('draws both halves of a packet spread that crosses the periodic seam', () => {
    expect(spreadIntervals(1, 2, [0, 10], true)).toEqual([[9, 10], [0, 3]])
    expect(spreadIntervals(9, 2, [0, 10], true)).toEqual([[7, 10], [0, 1]])
    expect(spreadIntervals(9, 5, [0, 10], true)).toEqual([[0, 10]])
    expect(spreadIntervals(9, 2, [0, 10], false)).toEqual([[7, 10]])
  })

  it('survives a run with no frames', () => {
    const packet = freePacketModel()
    const empty = { ...packet, times: [], psiReal: [], psiImag: [], series: [] }
    expect(render({ model: empty, overlays: ['mean', 're', 'im', 'ref'] })).not.toMatch(/NaN|Infinity/)
  })
})
