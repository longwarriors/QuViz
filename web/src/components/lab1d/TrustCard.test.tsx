import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'

import { barrierModel, freePacketModel } from '../../test/lab1dFixtures'
import { TrustCard } from './TrustCard'

const render = (model: ReturnType<typeof freePacketModel>): string =>
  renderToStaticMarkup(
    createElement(TrustCard, { trust: model.trust, warnings: model.warnings, deliberateDemo: model.deliberateDemo }),
  ).replaceAll('&gt;', '>')

describe('TrustCard', () => {
  it('has one row per check with its value, threshold and the server verdict word', () => {
    const markup = render(freePacketModel())
    expect(markup.match(/data-metric="/g)).toHaveLength(6)
    expect(markup).toContain(
      '<li class="qv-trust-row" data-metric="norm" data-state="ok"><span class="qv-trust-label">|N − 1|</span><span class="qv-trust-value">4.300e-15</span><span class="qv-trust-threshold">阈值 1.000e-10</span><span class="qv-trust-state">通过</span></li>',
    )
    expect(markup).toContain('data-metric="edge" data-state="warn"')
    expect(markup).toContain('<span class="qv-trust-state">警告</span>')
  })

  it('lists every warning and the deliberate-demo note verbatim', () => {
    const model = freePacketModel()
    const markup = render(model)
    for (const warning of model.warnings) expect(markup).toContain(`data-warning="${warning.id}"`)
    for (const warning of model.warnings) expect(markup).toContain(`<span>${warning.text}</span>`)
    expect(markup).toContain(`<strong>故意演示</strong> ${model.deliberateDemo!.note}`)
  })

  it('shows no warning cards for a clean run, the error and info words, and a dash for no threshold', () => {
    const model = barrierModel()
    const trust = [
      { ...model.trust[0], state: 'error' as const },
      { ...model.trust[1], state: 'info' as const, threshold: null, unit: 'Ha' },
    ]
    const markup = renderToStaticMarkup(createElement(TrustCard, { trust, warnings: [], deliberateDemo: null }))
    expect(markup).not.toContain('warning-card')
    expect(markup).toContain('<span class="qv-trust-state">错误</span>')
    expect(markup).toContain('<span class="qv-trust-state">信息</span>')
    expect(markup).toContain('<span class="qv-trust-value">2.200e-14 Ha</span><span class="qv-trust-threshold">—</span>')
  })

  it('says so when there are no checks', () => {
    expect(renderToStaticMarkup(createElement(TrustCard, { trust: [], warnings: [], deliberateDemo: null }))).toContain(
      '没有可信度检查。',
    )
  })
})
