import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'

import { infiniteWellModel, oscillatorModel } from '../../test/lab1dFixtures'
import { ConvergenceChart, convergenceDomain, ConvergencePlot } from './ConvergenceChart'
import type { ConvergenceModel } from './model'

const RECT = { x: 0, y: 0, width: 320, height: 200 }

const inSvg = (element: ReturnType<typeof createElement>): string =>
  renderToStaticMarkup(createElement('svg', null, element))

describe('ConvergencePlot', () => {
  it('draws true errors filled, Richardson estimates hollow, the slope-2 reference and p', () => {
    const model = infiniteWellModel().convergence!
    const markup = inSvg(createElement(ConvergencePlot, { rect: RECT, model, level: 0, showPoint: false }))
    expect(markup.match(/data-point="true"/g)).toHaveLength(3)
    expect(markup.match(/data-point="estimate"/g)).toHaveLength(2)
    expect(markup).toContain('data-slope-reference=""')
    expect(markup).toContain('>n = 1 · p = 1.99</text>')
    expect(markup).toContain('>实心：真实误差 · 空心：Richardson 估计</text>')
    expect(markup).toContain('虚线：斜率 2')
    for (const tick of ['>0.25<', '>0.125<', '>0.0625<']) expect(markup).toContain(tick)
    expect(markup).not.toContain('data-point="point"')
    expect(markup).not.toMatch(/NaN|Infinity/)
  })

  it('falls back to the lowest level and says when p was not computed', () => {
    const model = oscillatorModel().convergence!
    expect(inSvg(createElement(ConvergencePlot, { rect: RECT, model, level: 3, showPoint: false }))).toContain(
      '>n = 3 · p = 未计算</text>',
    )
    expect(inSvg(createElement(ConvergencePlot, { rect: RECT, model, level: 99, showPoint: false }))).toContain(
      'data-level-shown="0"',
    )
  })

  it('adds the point-sampling ladder only with the point overlay', () => {
    const base = infiniteWellModel().convergence!
    const model: ConvergenceModel = {
      ...base,
      pointSampling: [{ level: 0, errors: [3.3e-3, 1.7e-3, null], order: 1.0 }],
    }
    const markup = inSvg(createElement(ConvergencePlot, { rect: RECT, model, level: 0, showPoint: true }))
    expect(markup.match(/data-point="point"/g)).toHaveLength(2)
    expect(markup).toContain('三角：单侧逐点取样 p = 1.00')
    expect(markup).toContain('逐点取样误差（Δx = 0.25）0.0033 Ha')
    expect(inSvg(createElement(ConvergencePlot, { rect: RECT, model, level: 0, showPoint: false }))).not.toContain(
      'data-point="point"',
    )
    // The overlay on an experiment without the ladder draws nothing extra.
    expect(inSvg(createElement(ConvergencePlot, { rect: RECT, model: base, level: 0, showPoint: true }))).not.toContain(
      'data-point="point"',
    )
  })

  it('skips missing errors and draws no slope line without a non-zero true error', () => {
    const base = infiniteWellModel().convergence!
    const model: ConvergenceModel = {
      ...base,
      levels: [{ ...base.levels[0], trueErrors: [null, null, null], estimates: [1e-3, null, null] }],
    }
    const markup = inSvg(createElement(ConvergencePlot, { rect: RECT, model, level: 0, showPoint: false }))
    expect(markup).not.toContain('data-point="true"')
    expect(markup).not.toContain('data-slope-reference')
    expect(markup.match(/data-point="estimate"/g)).toHaveLength(1)
  })

  it('puts an exact-zero error on the 1e-16 floor as a hollow marker with the note', () => {
    const base = infiniteWellModel().convergence!
    const model: ConvergenceModel = {
      ...base,
      levels: [{ ...base.levels[0], trueErrors: [1e-3, 2.5e-4, 0], estimates: [null, null, null] }],
    }
    const markup = inSvg(createElement(ConvergencePlot, { rect: RECT, model, level: 0, showPoint: false }))
    expect(markup.match(/data-floor="true"/g)).toHaveLength(1)
    expect(markup).toContain('data-floor-note=""')
    expect(markup).not.toMatch(/NaN|Infinity/)
  })

  it('says so when there is no ladder at all', () => {
    const markup = inSvg(
      createElement(ConvergencePlot, { rect: RECT, model: { dx: [], levels: [], pointSampling: null }, level: 0, showPoint: false }),
    )
    expect(markup).toContain('没有收敛阶梯')
  })

  it('pads the |error| domain by ×3 and keeps it at or above the floor', () => {
    expect(convergenceDomain([1e-3, -1e-5, null])).toEqual([1e-5 / 3, 3e-3])
    expect(convergenceDomain([0])).toEqual([1e-16, 1e-15])
    expect(convergenceDomain([null, Number.NaN])).toEqual([1e-16, 1])
  })

  it('is a detail-panel card titled with the level', () => {
    const markup = renderToStaticMarkup(
      createElement(ConvergenceChart, { model: infiniteWellModel().convergence!, level: 2, showPoint: false }),
    )
    expect(markup).toContain('data-chart="convergence"')
    expect(markup).toContain('网格收敛 · n = 3')
    const fallback = renderToStaticMarkup(
      createElement(ConvergenceChart, { model: infiniteWellModel().convergence!, level: 99, showPoint: false }),
    )
    expect(fallback).toContain('网格收敛 · n = 1')
    const empty = renderToStaticMarkup(
      createElement(ConvergenceChart, { model: { dx: [], levels: [], pointSampling: null }, level: 0, showPoint: false }),
    )
    expect(empty).toContain('>网格收敛 · </figcaption>')
  })
})
