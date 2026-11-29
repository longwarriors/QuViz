/** @vitest-environment jsdom */
import { act, createElement } from 'react'
import { describe, expect, it, vi } from 'vitest'

import { infiniteWellModel } from '../../test/lab1dFixtures'
import { mount } from '../../test/mount'
import { Lab1dControlsView, type Lab1dControlsViewProps } from './Lab1dControlsView'
import type { ExperimentOption, ParameterControl } from './model'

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

const EXPERIMENTS: readonly ExperimentOption[] = [
  { id: 'infinite-well', kind: 'stationary', chapter: 12, title: '无限深势阱', summary: '网格上的能级' },
  { id: 'harmonic-oscillator', kind: 'stationary', chapter: 13, title: '谐振子', summary: '网格误差与盒子误差' },
  { id: 'free-packet', kind: 'evolution', chapter: 15, title: '自由波包', summary: 'Crank–Nicolson' },
]

/** infinite-well in the static build: width {2}, dx five static values. */
const STATIC_PARAMETERS: readonly ParameterControl[] = [
  { id: 'width', label: '阱宽 L', unit: 'bohr', value: 2, domain: { kind: 'values', values: [2] } },
  {
    id: 'dx',
    label: 'Δx',
    unit: 'bohr',
    value: 0.0625,
    domain: { kind: 'values', values: [0.25, 0.125, 0.0625, 0.03125, 0.015625] },
    valueTexts: ['Δx = 0.25 bohr（N = 7）', 'Δx = 0.125 bohr（N = 15）', 'Δx = 0.0625 bohr（N = 31）', 'Δx = 0.03125 bohr（N = 63）', 'Δx = 0.015625 bohr（N = 127）'],
  },
]

function props(overrides: Partial<Lab1dControlsViewProps> = {}): Lab1dControlsViewProps {
  return {
    experiments: EXPERIMENTS,
    selection: { experimentId: 'infinite-well', view: 'levels', level: 2 },
    parameters: STATIC_PARAMETERS,
    views: ['levels', 'state', 'convergence'],
    overlays: [
      { id: 'ref', active: true, reason: null },
      { id: 'grid', active: false, reason: '网格点过密（间距小于 4 px）' },
    ],
    levels: infiniteWellModel().levels,
    staticMode: true,
    onExperiment: vi.fn(),
    onParameter: vi.fn(),
    onView: vi.fn(),
    onOverlay: vi.fn(),
    onLevel: vi.fn(),
    ...overrides,
  }
}

async function click(target: Element): Promise<void> {
  await interact(() => {
    target.dispatchEvent(new MouseEvent('click', { bubbles: true }))
  })
}

async function slide(input: HTMLInputElement, value: string): Promise<void> {
  await interact(() => {
    Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value')!.set!.call(input, value)
    input.dispatchEvent(new Event('input', { bubbles: true }))
  })
}

describe('Lab1dControlsView', () => {
  it('is chrome with the three groups 实验 / 参数 / 显示 and experiments grouped by chapter', async () => {
    const tree = await mount(createElement(Lab1dControlsView, props()))
    const panel = tree.container.querySelector('aside.qv-controls')!
    expect(panel.getAttribute('data-chrome')).toBe('')
    expect([...panel.querySelectorAll('nav[aria-label="控制上下文"] button')].map((button) => button.textContent)).toEqual([
      '实验',
      '参数',
      '显示',
    ])
    expect([...panel.querySelectorAll('[data-chapter] > .qv-subhead')].map((node) => node.textContent)).toEqual([
      '第 12 章',
      '第 13 章',
      '第 15 章',
    ])
    const chosen = panel.querySelector('[data-experiment="infinite-well"]')!
    expect(chosen.getAttribute('aria-pressed')).toBe('true')
    expect(chosen.textContent).toContain('定态')
    expect(panel.querySelector('[data-experiment="free-packet"]')!.textContent).toContain('演化')
    await tree.unmount()
  })

  it('reports an experiment choice', async () => {
    const onExperiment = vi.fn()
    const tree = await mount(createElement(Lab1dControlsView, props({ onExperiment })))
    await click(tree.container.querySelector('[data-experiment="free-packet"]')!)
    expect(onExperiment).toHaveBeenCalledWith('free-packet')
    await tree.unmount()
  })

  it('shows a single static value read-only and five static values as an index slider named in physical units', async () => {
    const onParameter = vi.fn()
    const tree = await mount(createElement(Lab1dControlsView, props({ onParameter })))
    const width = tree.container.querySelector<HTMLButtonElement>('[data-lab1d-parameter="width"] .qv-chips button')!
    expect(width.textContent).toBe('2')
    expect(width.disabled).toBe(true)
    expect(width.getAttribute('title')).toBe('静态教材版固定此参数')
    const slider = tree.container.querySelector<HTMLInputElement>('[data-lab1d-parameter="dx"] input[type="range"]')!
    expect(slider.getAttribute('data-index-slider')).toBe('true')
    expect([slider.min, slider.max, slider.step, slider.value]).toEqual(['0', '4', '1', '2'])
    expect(slider.getAttribute('aria-valuetext')).toBe('Δx = 0.0625 bohr（N = 31）')
    expect(tree.container.querySelector('[data-lab1d-parameter="dx"] .qv-param-label')!.textContent).toBe('Δx / bohr')
    await slide(slider, '4')
    expect(onParameter).toHaveBeenCalledWith('dx', 0.015625)
    await tree.unmount()
  })

  it('renders three or fewer values as chips, string choices included', async () => {
    const onParameter = vi.fn()
    const parameters: ParameterControl[] = [
      { id: 'depth', label: 'V₀', unit: 'Ha', value: 10, domain: { kind: 'values', values: [0.5, 10, 20] } },
      {
        id: 'scheme',
        label: '格式',
        unit: null,
        value: 'crank-nicolson',
        domain: { kind: 'values', values: ['crank-nicolson', 'split-operator'], labels: ['Crank–Nicolson', '分裂算符'] },
      },
    ]
    const tree = await mount(createElement(Lab1dControlsView, props({ parameters, onParameter })))
    const chips = [...tree.container.querySelectorAll('[data-lab1d-parameter="depth"] [data-choice-value]')]
    expect(chips.map((chip) => chip.getAttribute('data-choice-value'))).toEqual(['0.5', '10', '20'])
    expect(chips[1].getAttribute('aria-pressed')).toBe('true')
    expect(chips[0].getAttribute('title')).toBe('V₀ = 0.5 Ha')
    await click(chips[2])
    expect(onParameter).toHaveBeenLastCalledWith('depth', 20)
    const split = tree.container.querySelector('[data-lab1d-parameter="scheme"] [data-choice-value="split-operator"]')!
    expect(split.textContent).toBe('分裂算符')
    await click(split)
    expect(onParameter).toHaveBeenLastCalledWith('scheme', 'split-operator')
    await tree.unmount()
  })

  it('snaps a live lattice slider to plain lattice decimals', async () => {
    const onParameter = vi.fn()
    const parameters: ParameterControl[] = [
      { id: 'omega', label: 'ω', unit: null, value: 1, domain: { kind: 'lattice', min: 0.2, max: 5, step: 0.1 } },
    ]
    const tree = await mount(createElement(Lab1dControlsView, props({ parameters, staticMode: false, onParameter })))
    const slider = tree.container.querySelector<HTMLInputElement>('[data-lab1d-parameter="omega"] input')!
    expect([slider.min, slider.max, slider.step]).toEqual(['0.2', '5', '0.1'])
    expect(slider.getAttribute('aria-valuetext')).toBe('ω = 1')
    await slide(slider, '0.30000000000000004')
    expect(onParameter).toHaveBeenLastCalledWith('omega', 0.3)
    await tree.unmount()
  })

  it('shows the not-precomputed reason verbatim and says when there is nothing to adjust', async () => {
    const reason = '静态教材版未预计算这一组合。本地运行 quviz serve 可实时计算任意参数。最近的预计算组合：Δx = 0.0625'
    const tree = await mount(createElement(Lab1dControlsView, props({ parameters: [], notPrecomputed: reason, levels: [] })))
    expect(tree.container.querySelector('[data-not-precomputed]')!.textContent).toBe(reason)
    expect(tree.container.textContent).toContain('此实验没有可调参数。')
    expect(tree.container.querySelector('[role="listbox"]')).toBeNull()
    await tree.unmount()
  })

  it('offers the level list for a stationary experiment and reports its choice', async () => {
    const onLevel = vi.fn()
    const tree = await mount(createElement(Lab1dControlsView, props({ onLevel })))
    const list = tree.container.querySelector('[role="listbox"]')!
    expect(list.querySelector('[data-level-option="2"]')!.getAttribute('aria-selected')).toBe('true')
    await click(list.querySelector('[data-level-option="5"]')!)
    expect(onLevel).toHaveBeenCalledWith(5)
    await tree.unmount()
  })

  it('offers view chips and overlay switches; an unavailable overlay says why and cannot be switched', async () => {
    const onView = vi.fn()
    const onOverlay = vi.fn()
    const tree = await mount(createElement(Lab1dControlsView, props({ onView, onOverlay })))
    const views = [...tree.container.querySelectorAll('[data-view-choice]')]
    expect(views.map((view) => view.textContent)).toEqual(['能级', '波函数', '网格收敛'])
    expect(views[0].getAttribute('aria-pressed')).toBe('true')
    await click(views[2])
    expect(onView).toHaveBeenCalledWith('convergence')
    const ref = tree.container.querySelector('[data-overlay="ref"]')!
    expect(ref.getAttribute('role')).toBe('switch')
    expect(ref.getAttribute('aria-checked')).toBe('true')
    await click(ref)
    expect(onOverlay).toHaveBeenCalledWith('ref', false)
    const grid = tree.container.querySelector('[data-overlay="grid"]')!
    expect(grid.getAttribute('aria-disabled')).toBe('true')
    expect(grid.getAttribute('aria-checked')).toBe('false')
    expect(tree.container.querySelector(`#${grid.getAttribute('aria-describedby')}`)!.textContent).toBe('网格点过密（间距小于 4 px）')
    await click(grid)
    expect(onOverlay).toHaveBeenCalledTimes(1)
    await tree.unmount()
  })

  it('folds to the 调节 button and back, puts the head slot first, and folds groups', async () => {
    const tree = await mount(
      createElement(Lab1dControlsView, props({ headSlot: createElement('span', { 'data-slot': '' }, '切换') })),
    )
    const head = tree.container.querySelector('.qv-controls-head')!
    expect(head.firstElementChild!.getAttribute('data-slot')).toBe('')
    const displayHead = tree.container.querySelector('[data-group="lab1d-display"] .qv-group-head')!
    await click(displayHead)
    expect(displayHead.getAttribute('aria-expanded')).toBe('false')
    await click(tree.container.querySelector('nav[aria-label="控制上下文"] button:nth-child(3)')!)
    expect(displayHead.getAttribute('aria-expanded')).toBe('true')
    await click(tree.container.querySelector('[data-action="collapse-controls"]')!)
    expect(tree.container.querySelector('aside')).toBeNull()
    const fab = tree.container.querySelector('[data-action="open-controls"]')!
    expect(fab.getAttribute('aria-label')).toBe('调节')
    await click(fab)
    expect(tree.container.querySelector('aside')).not.toBeNull()
    await tree.unmount()
  })

  it('follows a controlled open state', async () => {
    const onOpenChange = vi.fn()
    const tree = await mount(createElement(Lab1dControlsView, props({ open: false, onOpenChange })))
    await click(tree.container.querySelector('[data-action="open-controls"]')!)
    expect(onOpenChange).toHaveBeenCalledWith(true)
    expect(tree.container.querySelector('aside')).toBeNull()
    await tree.unmount()
  })

  it('shows an unlisted deep-link value until the reader chooses a static stop', async () => {
    const parameters = STATIC_PARAMETERS.map((control) => ({ ...control, value: control.id === 'width' ? 8 : 0.1 }))
    const onParameter = vi.fn()
    const tree = await mount(createElement(Lab1dControlsView, props({ parameters, onParameter })))
    const width = tree.container.querySelector('[data-lab1d-parameter="width"]')!
    expect(width.textContent).toContain('阱宽 L = 8 bohr')
    await click(width.querySelector('[data-choice-value="2"]')!)
    expect(onParameter).toHaveBeenLastCalledWith('width', 2)
    const dx = tree.container.querySelector<HTMLInputElement>('[data-lab1d-parameter="dx"] input')!
    expect(dx.getAttribute('aria-valuetext')).toBe('Δx = 0.1 bohr')
    await slide(dx, '0')
    expect(onParameter).toHaveBeenLastCalledWith('dx', 0.25)
    await tree.unmount()
  })

  it('names a single live choice as the only legal value', async () => {
    const parameters: ParameterControl[] = [
      { id: 'halfwidth', label: 'a', unit: 'bohr', value: 1, domain: { kind: 'values', values: [1] } },
      { id: 'empty', label: '空', unit: null, value: 0, domain: { kind: 'values', values: [] } },
    ]
    const tree = await mount(createElement(Lab1dControlsView, props({ parameters, staticMode: false })))
    expect(tree.container.querySelector('[data-lab1d-parameter="halfwidth"] .qv-chips button')!.getAttribute('title')).toBe(
      '此实验的合法取值只有这一个',
    )
    expect(tree.container.querySelector('[data-lab1d-parameter="empty"] output')!.textContent).toBe('—')
    await tree.unmount()
  })
})
