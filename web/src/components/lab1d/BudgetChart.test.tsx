import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'

import { oscillatorModel } from '../../test/lab1dFixtures'
import { BUDGET_NOTE, BudgetChart, budgetExtent, BudgetPlot } from './BudgetChart'
import type { BudgetModel } from './model'

const RECT = { x: 0, y: 0, width: 320, height: 200 }

const inSvg = (element: ReturnType<typeof createElement>): string =>
  renderToStaticMarkup(createElement('svg', null, element))

describe('BudgetPlot', () => {
  it('draws grid, box and actual bars for every level on one symmetric log axis', () => {
    const model = oscillatorModel().budget!
    const markup = inSvg(createElement(BudgetPlot, { rect: RECT, model, level: 3 }))
    expect(markup.match(/data-bar="grid" data-value/g)).toHaveLength(4)
    expect(markup.match(/data-bar="box" data-value/g)).toHaveLength(4)
    expect(markup.match(/data-bar="actual" data-value/g)).toHaveLength(4)
    expect(markup).toContain('data-bar="grid" data-value="-0.1663"')
    expect(markup).toContain('data-bar="box" data-value="0.1638"')
    expect(markup).toContain('data-bar="actual" data-value="-0.0012302"')
    expect(markup).toContain('data-budget-level="3" data-selected="true"')
    expect(markup).toContain(BUDGET_NOTE)
    expect(markup).toContain('n = 3 · 估计和 -0.0025 Ha')
    for (const tick of ['>−0.1<', '>0<', '>0.1<']) expect(markup).toContain(tick)
    expect(markup).not.toMatch(/NaN|Infinity/)
  })

  it('draws a box estimate below solver precision as zero and says so; no reference, no actual bar', () => {
    const model: BudgetModel = {
      levels: [{ level: 0, label: 'n = 0', grid: -0.005, box: 3e-15, boxBelowPrecision: true, actual: null }],
    }
    const markup = inSvg(createElement(BudgetPlot, { rect: RECT, model, level: 0 }))
    expect(markup).toContain('data-bar="box" data-value="0"')
    expect(markup).not.toContain('data-bar="actual" data-value')
    expect(markup).toContain('盒子估计低于求解精度者按 0 画')
  })

  it('shortens level labels to their index when the bars are narrow', () => {
    const base = oscillatorModel().budget!.levels[0]
    const model: BudgetModel = { levels: Array.from({ length: 12 }, (_, level) => ({ ...base, level, label: `n = ${level}` })) }
    const markup = inSvg(createElement(BudgetPlot, { rect: RECT, model, level: 0 }))
    expect(markup).toContain('>11</text>')
    expect(markup).not.toContain('>n = 11</text>')
  })

  it('keeps an axis for an all-zero or empty budget', () => {
    expect(budgetExtent({ levels: [] })).toBe(1e-12)
    expect(budgetExtent(oscillatorModel().budget!)).toBe(0.1663)
    expect(inSvg(createElement(BudgetPlot, { rect: RECT, model: { levels: [] }, level: 0 }))).not.toMatch(/NaN|Infinity/)
  })

  it('is a detail-panel card with the ledger sentence', () => {
    const markup = renderToStaticMarkup(createElement(BudgetChart, { model: oscillatorModel().budget!, level: 0 }))
    expect(markup).toContain('data-chart="budget"')
    expect(markup).toContain(`<p class="qv-chart-note">${BUDGET_NOTE}</p>`)
  })
})
