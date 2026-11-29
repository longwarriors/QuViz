import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'

import { barrierModel, freePacketModel, ringPacketModel } from '../../test/lab1dFixtures'
import { diagnosticsPlot, observablePlot, SPLIT_ENERGY_NOTE } from '../lab1d/evolutionPlots'
import type { SeriesModel } from '../lab1d/model'
import { gappedPath, SeriesChart, SeriesPlot, seriesDomain, type SeriesPlotProps } from './SeriesChart'

const RECT = { x: 0, y: 0, width: 320, height: 200 }

const plot = (props: Omit<SeriesPlotProps, 'rect'>): string =>
  renderToStaticMarkup(createElement('svg', null, createElement(SeriesPlot, { rect: RECT, ...props })))

const flat = (id: string, values: number[], fields: Partial<SeriesModel> = {}): SeriesModel => ({
  id,
  label: id,
  unit: null,
  scale: 'log',
  values,
  reference: null,
  referenceKind: '无',
  threshold: null,
  ...fields,
})

describe('gappedPath / seriesDomain', () => {
  it('restarts the polyline after every missing point', () => {
    expect(gappedPath([[0, 1], [1, 2], null, [3, 4]])).toBe('M0.00,1.00L1.00,2.00M3.00,4.00')
    expect(gappedPath([])).toBe('')
  })

  it('fixes the log axis to [1e-16, max(1, 10 × largest threshold)]', () => {
    expect(seriesDomain([flat('a', [1e-3], { threshold: 1e-10 })], 'log', [])).toEqual([1e-16, 1])
    expect(seriesDomain([flat('a', [1e-3], { threshold: 0.5 })], 'log', [])).toEqual([1e-16, 5])
  })

  it('pads the linear axis around every value, reference and horizontal marker', () => {
    const [low, high] = seriesDomain(
      [flat('a', [0, 1], { scale: 'linear', reference: [0, 2] })],
      'linear',
      [{ id: 'm', label: 'm', value: -1, axis: 'y' }, { id: 't', label: 't', value: 99, axis: 'x' }],
    )
    expect(low).toBeCloseTo(-1.18, 12)
    expect(high).toBeCloseTo(2.18, 12)
    expect(seriesDomain([], 'linear', [])).toEqual([0, 1])
    expect(seriesDomain([flat('a', [2, 2], { scale: 'linear' })], 'linear', [])).toEqual([1.5, 2.5])
  })
})

describe('SeriesPlot on a log axis (diagnostics)', () => {
  it('draws 0 and 1e-39 on the floor as hollow markers, notes 「≤ 1e-16」, never NaN', () => {
    const times = [0, 1, 2]
    const markup = plot({
      times,
      frame: 1,
      scale: 'log',
      yTitle: '相对误差',
      series: [flat('energy_drift', [0, 1e-14, 2e-14]), flat('edge_probability', [1e-39, 1e-20, 1e-7])],
    })
    expect(markup.match(/data-floor="energy_drift"/g)).toHaveLength(1)
    expect(markup.match(/data-floor="edge_probability"/g)).toHaveLength(2)
    expect(markup).toContain('data-floor-note=""')
    expect(markup).toContain('≤ 1e-16')
    expect(markup).not.toMatch(/NaN|Infinity/)
    for (const tick of ['>1e-16<', '>1e-12<', '>1e-8<', '>1e-4<', '>1<']) expect(markup).toContain(tick)
  })

  it('rules each distinct threshold once and labels every curve with its maximum', () => {
    const packet = freePacketModel()
    const diagnostics = diagnosticsPlot(packet)
    const markup = plot({ times: packet.times, frame: 95, ...diagnostics, showMax: true })
    expect(markup.match(/data-threshold="1e-10"/g)).toHaveLength(1)
    expect(markup.match(/data-threshold="0.000001"/g)).toHaveLength(1)
    expect(markup).toContain('阈值 1e-10')
    expect(markup).toContain('|N − 1| 最大 4.300e-15')
    expect(markup).toContain('盒壁带概率 最大 0.5000')
    expect(markup).toContain('data-frame-cursor="95"')
    expect(markup).not.toContain(SPLIT_ENERGY_NOTE)
  })

  it('says the split-operator energy curve oscillates at O(Δt²) instead of drifting', () => {
    const packet = ringPacketModel()
    const markup = plot({ times: packet.times, frame: 0, ...diagnosticsPlot(packet), showMax: true })
    expect(markup).toContain('相对能量起伏 最大 2.100e-5')
    expect(markup).toMatch(/data-series-note="energy_drift"[^>]*>O\(Δt²\) 起伏，不是漂移<\/text>/)
    expect(markup).not.toContain('data-series="edge_probability"')
  })
})

describe('SeriesPlot on a linear axis (observable)', () => {
  it('draws ⟨x⟩ with its dashed analytic reference and the end-of-run rule', () => {
    const packet = freePacketModel()
    const observable = observablePlot(packet)
    expect(observable.series.map((series) => series.id)).toEqual(['mean_x'])
    expect(observable.yTitle).toBe('⟨x⟩ / bohr')
    expect(observable.markers).toEqual([{ id: 'mean_x_final', axis: 'y', value: 38, label: '解析解 38.0000' }])
    const markup = plot({ times: packet.times, frame: 120, ...observable })
    expect(markup).toContain('data-series="mean_x"')
    expect(markup).toContain('data-series-reference="mean_x"')
    expect(markup).toContain('data-marker="mean_x_final"')
    expect(markup).toContain('data-series-frame="mean_x"')
    expect(markup).toMatch(/data-series-note="mean_x"[^>]*>解析解 38.0000<\/text>/)
    expect(markup).not.toContain('data-floor')
  })

  it('draws P_R and Φ for the barrier, with T̄ and T(E₀) as two differently labelled rules', () => {
    const observable = observablePlot(barrierModel())
    expect(observable.series.map((series) => series.id)).toEqual(['p_right', 'flux_right'])
    expect(observable.yTitle).toBe('P_R、Φ')
    expect(observable.markers.map((marker) => marker.label)).toEqual(['T̄ = 0.07597', 'T(E₀) = 0.07065'])
  })

  it('draws a time-valued headline (a predicted period) as a vertical rule, and skips one it cannot place', () => {
    const packet = freePacketModel()
    const model = {
      ...packet,
      headlineIds: { observable: ['period', 'nothing', 'other_unit'] },
      runMetrics: [
        { ...packet.runMetrics[0], id: 'period', label: '预测周期', unit: 'ħ/Eₕ', value: 6, reference: 2 },
        { ...packet.runMetrics[0], id: 'other_unit', unit: 'Ha' },
      ],
    }
    const observable = observablePlot(model)
    expect(observable.markers).toEqual([{ id: 'period', axis: 'x', value: 6, label: '预测周期 = 6.0000' }])
    const markup = plot({ times: packet.times, frame: 0, ...observable })
    expect(markup).toContain('data-marker="period"')
    const outside = plot({ times: packet.times, frame: 0, ...observable, markers: [{ ...observable.markers[0], value: 99 }] })
    expect(outside).not.toContain('data-marker="period"')
  })

  it('uses the double-well P_R when there is no flux series', () => {
    const barrier = barrierModel()
    const model = { ...barrier, series: barrier.series.filter((series) => series.id !== 'flux_right') }
    expect(observablePlot(model).series.map((series) => series.id)).toEqual(['p_right'])
  })
})

describe('SeriesChart', () => {
  it('is a labelled detail-panel card around one plot', () => {
    const packet = freePacketModel()
    const markup = renderToStaticMarkup(
      createElement(SeriesChart, { chart: 'observable', title: '可观测量', times: packet.times, frame: 3, ...observablePlot(packet) }),
    )
    expect(markup).toContain('data-chart="observable"')
    expect(markup).toContain('viewBox="0 0 320 200"')
    expect(markup).toContain('>可观测量</figcaption>')
    expect(markup).toContain('data-frame-cursor="3"')
  })

  it('draws nothing time-bound for an empty run', () => {
    const markup = plot({ times: [], frame: 0, scale: 'linear', yTitle: 'y', series: [] })
    expect(markup).not.toContain('data-frame-cursor')
    expect(markup).not.toMatch(/NaN|Infinity/)
  })
})
