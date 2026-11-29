/** @vitest-environment jsdom */
import { act, createElement } from 'react'
import { describe, expect, it, vi } from 'vitest'

import { freePacketModel, infiniteWellModel, oscillatorModel, ringModel } from '../../test/lab1dFixtures'
import { mount } from '../../test/mount'
import { Lab1dInspectorView, type Lab1dInspectorViewProps } from './Lab1dInspectorView'

/** Run `body` in act with React's act flag on (the pattern of Inspector.test.tsx and rows.test.tsx). */
async function interact(body: () => void | Promise<void>): Promise<void> {
  const scope = globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }
  const had = 'IS_REACT_ACT_ENVIRONMENT' in scope
  const previous = scope.IS_REACT_ACT_ENVIRONMENT
  scope.IS_REACT_ACT_ENVIRONMENT = true
  try {
    await act(async () => {
      await body()
    })
  } finally {
    if (had) scope.IS_REACT_ACT_ENVIRONMENT = previous
    else delete scope.IS_REACT_ACT_ENVIRONMENT
  }
}

function props(overrides: Partial<Lab1dInspectorViewProps> = {}): Lab1dInspectorViewProps {
  return {
    model: oscillatorModel(),
    status: 'ready',
    level: 3,
    frame: 0,
    overlays: [],
    describedBy: 'lab1d-summary',
    references: ['griffiths2018qm', 'crank1947'],
    staticMode: true,
    roundTripMs: null,
    ...overrides,
  }
}

async function click(target: Element): Promise<void> {
  await interact(() => {
    target.dispatchEvent(new MouseEvent('click', { bubbles: true }))
  })
}

async function press(target: Element, key: string): Promise<void> {
  await interact(() => {
    target.dispatchEvent(new KeyboardEvent('keydown', { key, bubbles: true, cancelable: true }))
  })
}

const tabs = (root: ParentNode): HTMLButtonElement[] => [...root.querySelectorAll<HTMLButtonElement>('[role="tab"]')]

describe('Lab1dInspectorView', () => {
  it('is the detail panel: chrome, the four tabs in order, the level in the head', async () => {
    const tree = await mount(createElement(Lab1dInspectorView, props()))
    const panel = tree.container.querySelector('aside#science-inspector')!
    expect(panel.getAttribute('data-chrome')).toBe('')
    expect(panel.classList.contains('is-open')).toBe(true)
    expect(tabs(panel).map((tab) => tab.textContent)).toEqual(['概览', '图表', '场景契约', '引用'])
    expect(panel.querySelector('h2')!.textContent).toBe('谐振子')
    expect(panel.querySelector('.qv-detail-sub')!.textContent).toBe('n = 3')
    expect(panel.querySelector('.energy-pill')!.textContent).toBe('3.498770 Ha')
    await tree.unmount()
  })

  it('shows the selected level metrics and the trust card in 概览', async () => {
    const tree = await mount(createElement(Lab1dInspectorView, props()))
    const overview = tree.container.querySelector('[role="tabpanel"]')!
    expect(overview.querySelector('caption')!.textContent).toBe('n = 3 的指标')
    expect(overview.querySelector('[data-metric-row="grid_estimate"]')!.textContent).toBe('网格估计-0.1663 Ha—' + '—')
    expect(overview.querySelector('[data-metric-row="energy"]')!.textContent).toBe('E3.4988 Ha解析解 3.5000-0.0012')
    expect(overview.querySelectorAll('[data-metric][data-state]')).toHaveLength(5)
    await tree.unmount()
  })

  it('shows the current frame and the run for an evolution', async () => {
    const tree = await mount(createElement(Lab1dInspectorView, props({ model: freePacketModel(), frame: 95 })))
    const panel = tree.container.querySelector('aside')!
    expect(panel.querySelector('.qv-detail-sub')!.textContent).toBe('帧 95 / 120 · t = 9.50 ħ/Eₕ')
    expect(panel.querySelector('.energy-pill')!.textContent).toBe('8.031250 Ha')
    const captions = [...panel.querySelectorAll('caption')].map((caption) => caption.textContent)
    expect(captions).toContain('第 95 帧')
    expect(captions).toContain('整次运行')
    expect(panel.querySelector('[data-metric-row="mean_x_final"]')).not.toBeNull()
    expect(panel.querySelector('[data-metric-row="group_velocity"] td')!.textContent).toContain(' bohr·Eₕ/ħ')
    await tree.unmount()
  })

  it('mounts the chart cards only while 图表 is active, and always keeps the summary table with the describedBy id', async () => {
    const tree = await mount(createElement(Lab1dInspectorView, props()))
    const panel = tree.container.querySelector('aside')!
    expect(panel.querySelector('[data-lab1d-charts]')).toBeNull()
    const summary = panel.querySelector('#lab1d-summary')!
    expect(summary.getAttribute('data-summary')).toBe('stationary')
    expect(summary.closest('section')!.hidden).toBe(true)
    expect(summary.querySelector('[data-summary-level="3"]')!.textContent).toBe('n = 33.49883.5000-0.00123—束缚态 · 盒')
    await click(tabs(panel)[1])
    expect(panel.querySelector('[data-chart="convergence"]')).not.toBeNull()
    expect(panel.querySelector('[data-chart="budget"]')).not.toBeNull()
    await tree.update(createElement(Lab1dInspectorView, props({ open: false })))
    expect(panel.querySelector('[data-lab1d-charts]')).toBeNull()
    expect(panel.querySelector('#lab1d-summary')).toBe(summary)
    await tree.update(createElement(Lab1dInspectorView, props()))
    await click(tabs(panel)[0])
    expect(panel.querySelector('[data-lab1d-charts]')).toBeNull()
    expect(panel.querySelector('#lab1d-summary')).not.toBeNull()
    await tree.unmount()
  })

  it('charts an evolution as observable and diagnostics cards sharing the frame cursor, with a 10-frame summary', async () => {
    const tree = await mount(createElement(Lab1dInspectorView, props({ model: freePacketModel(), frame: 40 })))
    const panel = tree.container.querySelector('aside')!
    await click(tabs(panel)[1])
    expect(panel.querySelector('[data-chart="observable"] [data-frame-cursor="40"]')).not.toBeNull()
    expect(panel.querySelector('[data-chart="diagnostics"] [data-frame-cursor="40"]')).not.toBeNull()
    const summary = panel.querySelector('#lab1d-summary')!
    expect(summary.getAttribute('data-summary')).toBe('evolution')
    expect(summary.querySelectorAll('[data-summary-frame]')).toHaveLength(13)
    expect([...summary.querySelectorAll('thead th')].map((cell) => cell.textContent)).toEqual([
      '帧',
      't / (ħ/Eₕ)',
      '⟨x⟩',
      '|N − 1|',
      '相对能量漂移',
      '相对连续性残差',
      '盒壁带概率',
    ])
    await tree.unmount()
  })

  it('lists the scene contract with the sign convention and the timing, 预计算 in the static build', async () => {
    const tree = await mount(createElement(Lab1dInspectorView, props()))
    const panel = tree.container.querySelector('aside')!
    await click(tabs(panel)[2])
    const contract = panel.querySelector('.contract-list')!
    expect(contract.textContent).toContain('Δx0.4 bohr')
    expect(contract.textContent).toContain(`符号约定${oscillatorModel().signConvention}`)
    expect(contract.querySelector('[data-timing] dd')!.textContent).toBe('预计算')
    const model = oscillatorModel()
    model.contract = [...model.contract, { label: '符号约定', value: model.signConvention }, { label: '耗时', value: '预计算' }]
    await tree.update(createElement(Lab1dInspectorView, props({ model, staticMode: false, roundTripMs: 142.4 })))
    const labels = [...contract.querySelectorAll('dt')].map((dt) => dt.textContent)
    expect(labels.filter((label) => label === '符号约定')).toHaveLength(1)
    expect(labels.filter((label) => label === '耗时')).toHaveLength(1)
    expect(contract.querySelector('[data-timing] dd')!.textContent).toBe('本机往返耗时 142 ms')
    await tree.update(createElement(Lab1dInspectorView, props({ staticMode: false, roundTripMs: null })))
    expect(contract.querySelector('[data-timing] dd')!.textContent).toBe('—')
    await tree.unmount()
  })

  it('lists the reference keys, or says there are none', async () => {
    const tree = await mount(createElement(Lab1dInspectorView, props()))
    const panel = tree.container.querySelector('aside')!
    await click(tabs(panel)[3])
    expect([...panel.querySelectorAll('.reference-block code')].map((code) => code.textContent)).toEqual([
      'griffiths2018qm',
      'crank1947',
    ])
    await tree.update(createElement(Lab1dInspectorView, props({ references: [] })))
    expect(panel.textContent).toContain('当前实验尚未报告参考文献 key。')
    await tree.unmount()
  })

  it('moves between tabs with the shared roving keys', async () => {
    const tree = await mount(createElement(Lab1dInspectorView, props()))
    const panel = tree.container.querySelector('aside')!
    await press(tabs(panel)[0], 'ArrowLeft')
    expect(tabs(panel)[3].getAttribute('aria-selected')).toBe('true')
    expect(document.activeElement).toBe(tabs(panel)[3])
    await press(tabs(panel)[3], 'Enter')
    expect(tabs(panel)[3].getAttribute('aria-selected')).toBe('true')
    await tree.unmount()
  })

  it('closes on Escape and the close button, and hides itself when closed', async () => {
    const onClose = vi.fn()
    const tree = await mount(createElement(Lab1dInspectorView, props({ onClose })))
    const panel = tree.container.querySelector('aside')!
    await press(panel, 'Escape')
    await click(panel.querySelector('.inspector-close')!)
    expect(onClose).toHaveBeenCalledTimes(2)
    await tree.update(createElement(Lab1dInspectorView, props({ open: false })))
    expect(panel.classList.contains('is-open')).toBe(false)
    expect(panel.getAttribute('aria-hidden')).toBe('true')
    await press(panel, 'Escape')
    await tree.update(createElement(Lab1dInspectorView, props({ open: false, mobileOpen: true })))
    expect(panel.className).toContain('mobile-open')
    await tree.unmount()
  })

  it('waits, and reports a failed request, without a model', async () => {
    const tree = await mount(createElement(Lab1dInspectorView, props({ model: null, status: 'loading' })))
    const panel = tree.container.querySelector('aside')!
    expect(panel.querySelector('h2')!.textContent).toBe('计算中…')
    expect(panel.querySelector('.qv-detail-sub')!.textContent).toBe('等待一维数据')
    expect(panel.querySelector('.energy-pill')!.textContent).toBe('—')
    expect(panel.querySelector('#lab1d-summary')!.textContent).toBe('暂无数据表。')
    await tree.update(createElement(Lab1dInspectorView, props({ model: null, status: 'error', errorText: null })))
    expect(panel.querySelector('.qv-detail-sub')!.textContent).toBe('暂无一维数据')
    expect(panel.textContent).not.toContain('请求失败')
    expect(panel.querySelector('[data-lab1d-error]')).toBeNull()
    await tree.update(createElement(Lab1dInspectorView, props({ model: null, status: 'error', errorText: 'HTTP 422' })))
    expect(panel.querySelector('h2')!.textContent).toBe('暂无数据')
    expect(panel.querySelector('.qv-detail-sub')!.textContent).toBe('请求失败，没有数据可显示')
    expect(panel.querySelector('[data-lab1d-error]')!.textContent).toBe('请求失败 · HTTP 422')
    await tree.unmount()
  })

  it('handles a ring (no nodes, no ladder) and a model without levels', async () => {
    const tree = await mount(createElement(Lab1dInspectorView, props({ model: ringModel(), level: 1 })))
    const panel = tree.container.querySelector('aside')!
    expect(panel.querySelector('[data-summary-level="1"]')!.textContent).toBe('m = +10.49960.5000-4.015e-4——束缚态')
    await click(tabs(panel)[1])
    expect(panel.querySelector('[data-chart]')).toBeNull()
    await tree.update(createElement(Lab1dInspectorView, props({ model: { ...infiniteWellModel(), levels: [] } })))
    expect(panel.querySelector('.qv-detail-sub')!.textContent).toBe('没有能级')
    await tree.unmount()
  })
})
