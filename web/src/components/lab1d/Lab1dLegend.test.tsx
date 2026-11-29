import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'

import { barrierModel, freePacketModel, infiniteWellModel, oscillatorModel, ringModel, ringPacketModel } from '../../test/lab1dFixtures'
import { Lab1dLegend, legendEntries } from './Lab1dLegend'

const ids = (entries: ReturnType<typeof legendEntries>): string[] => entries.map((entry) => entry.id)

function pointSampledModel() {
  const model = infiniteWellModel()
  model.convergence = {
    ...model.convergence!,
    pointSampling: [{ level: 0, errors: [0.1, 0.05, 0.025], order: 1 }],
  }
  return model
}

describe('legendEntries lists only what the current view draws', () => {
  it('levels: numeric ψ and V, reference and box-state styles only when present, the wall kind in words', () => {
    expect(ids(legendEntries(infiniteWellModel(), 'levels', []))).toEqual(['psi', 'potential', 'wall-physical'])
    const model = oscillatorModel()
    const boxed = { ...model, levels: model.levels.map((level) => ({ ...level, classification: 'box' as const })) }
    expect(ids(legendEntries(boxed, 'levels', ['ref', 'forbidden', 'turning']))).toEqual([
      'potential',
      'box-state',
      'ref',
      'forbidden',
      'turning',
      'wall-computational',
    ])
    expect(ids(legendEntries(boxed, 'state', []))).toEqual(['box-state', 'wall-computational'])
    const mixed = { ...model, levels: [model.levels[0], boxed.levels[1]] }
    expect(ids(legendEntries(mixed, 'state', []))).toEqual(['psi', 'box-state', 'wall-computational'])
  })

  it('state: ψ for a real state, |ψ|² and dashed Re/Im for a complex ring state', () => {
    expect(ids(legendEntries(oscillatorModel(), 'state', []))).toEqual(['psi', 'wall-computational'])
    expect(ids(legendEntries(ringModel(), 'state', []))).toEqual(['density', 'parts', 'wall-periodic'])
  })

  it('convergence and budget: markers, slope reference, point sampling on request, the three bars', () => {
    expect(ids(legendEntries(infiniteWellModel(), 'convergence', []))).toEqual(['true-error', 'estimate', 'slope'])
    expect(ids(legendEntries(infiniteWellModel(), 'convergence', ['point']))).not.toContain('point')
    expect(ids(legendEntries(pointSampledModel(), 'convergence', ['point']))).toEqual(['true-error', 'estimate', 'slope', 'point'])
    expect(ids(legendEntries(oscillatorModel(), 'budget', []))).toEqual(['grid', 'box', 'actual'])
  })

  it('omits absent ladders and bars and explains a zero-error floor marker', () => {
    const model = oscillatorModel()
    model.convergence = { dx: [0.4], levels: [{ level: 0, label: 'n = 0', trueErrors: [0], estimates: [null], order: null }], pointSampling: null }
    expect(ids(legendEntries(model, 'convergence', []))).toEqual(['floor'])
    model.budget = { levels: [{ level: 0, label: 'n = 0', grid: null, box: null, actual: null, boxBelowPrecision: true }] }
    expect(ids(legendEntries(model, 'budget', []))).toEqual(['box'])
    const ring = ringModel()
    expect(ids(legendEntries(ring, 'budget', []))).toEqual([])
    expect(ids(legendEntries(ring, 'convergence', []))).toEqual([])
    expect(ids(legendEntries(ring, 'state', ['grid']))).toContain('grid')
  })

  it('density: |ψ|², V, ⟨H⟩, overlays when on, the 「触墙」 tick only for a run that reaches the wall', () => {
    expect(ids(legendEntries(freePacketModel(), 'density', ['ref', 're', 'im', 'mean']))).toEqual([
      'density',
      'potential',
      'energy',
      'ref',
      're',
      'im',
      'mean',
      'edge',
      'wall-computational',
    ])
    expect(ids(legendEntries(barrierModel(), 'density', ['ref']))).toEqual(['density', 'potential', 'energy', 'wall-computational'])
    expect(ids(legendEntries(ringPacketModel(), 'nonsense', []))).toEqual(['density', 'potential', 'energy', 'wall-periodic'])
  })

  it('observable and diagnostics: references, thresholds, the floor marker and the frame cursor', () => {
    expect(ids(legendEntries(freePacketModel(), 'observable', []))).toEqual(['series', 'ref', 'cursor'])
    const ring = ringPacketModel()
    expect(ids(legendEntries(ring, 'observable', []))).toEqual(['series', 'ref', 'cursor'])
    const bare = { ...ring, runMetrics: [], series: ring.series.map((entry) => ({ ...entry, reference: null })) }
    expect(ids(legendEntries(bare, 'observable', []))).toEqual(['series', 'cursor'])
    expect(ids(legendEntries(freePacketModel(), 'diagnostics', []))).toEqual(['series', 'threshold', 'floor', 'cursor'])
    const clean = { ...barrierModel(), series: barrierModel().series.filter((series) => series.id === 'norm_error') }
    expect(ids(legendEntries(clean, 'diagnostics', []))).toEqual(['series', 'threshold', 'cursor'])
    expect(ids(legendEntries({ ...clean, series: clean.series.map((entry) => ({ ...entry, threshold: null })) }, 'diagnostics', []))).toEqual(['series', 'cursor'])
  })
})

describe('Lab1dLegend', () => {
  it('is the shared glass legend frame with the 1D height-cap class, titled by the view', () => {
    const markup = renderToStaticMarkup(createElement(Lab1dLegend, { model: freePacketModel(), view: 'density', overlays: [] }))
    expect(markup).toContain('class="legend qv-glass qv-lab1d-legend"')
    expect(markup).toContain('data-chrome=""')
    expect(markup).toContain('data-expanded="true"')
    expect(markup).toContain('图例 · 概率密度')
    expect(markup).toContain('data-legend-entry="edge"')
    expect(markup).toContain('▲ 触墙：波包触及盒壁的帧（时间胶囊）')
    expect(markup).toContain('qv-lab1d-swatch-energy')
  })

  it('starts collapsed when asked (embeds) and waits politely without a model', () => {
    const collapsed = renderToStaticMarkup(
      createElement(Lab1dLegend, { model: oscillatorModel(), view: 'budget', overlays: [], defaultExpanded: false }),
    )
    expect(collapsed).toContain('data-expanded="false"')
    expect(collapsed).toContain('qv-lab1d-swatch-bar-grid')
    const waiting = renderToStaticMarkup(createElement(Lab1dLegend, { model: null, view: 'levels', overlays: [] }))
    expect(waiting).toContain('等待一维数据。')
    expect(waiting).toContain('>图例<')
  })

  it('draws every swatch kind without NaN', () => {
    const markup = [
      renderToStaticMarkup(createElement(Lab1dLegend, { model: pointSampledModel(), view: 'convergence', overlays: ['point'] })),
      renderToStaticMarkup(createElement(Lab1dLegend, { model: oscillatorModel(), view: 'levels', overlays: ['forbidden', 'turning'] })),
      renderToStaticMarkup(createElement(Lab1dLegend, { model: ringModel(), view: 'levels', overlays: [] })),
    ].join('')
    for (const kind of ['dot', 'hollow', 'triangle', 'ref', 'forbidden', 'turning', 'wall-periodic']) {
      expect(markup).toContain(`qv-lab1d-swatch-${kind}`)
    }
    expect(markup).not.toMatch(/NaN|Infinity/)
  })
})
