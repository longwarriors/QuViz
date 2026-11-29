/** @vitest-environment jsdom */
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { act, createElement } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { toLab1dModel } from '../api/lab1dAdapter'
import { parseOneDCatalog, parseOneDEvolutionPayload, parseOneDStationaryPayload } from '../api/lab1dContract'
import type { OneDExperiment } from '../api/types'
import { LAB1D_INITIAL_SELECTION, selectionFor, useLab1dStore } from '../state/useLab1dStore'
import { mount, type MountedTree } from '../test/mount'
import type { Lab1dModel } from './lab1d/model'
import type { ShellProps } from './ShellOverlay'
import type { Lab1dAssetState } from './useLab1dAsset'
import type { Lab1dClockControls } from './useLab1dClock'

/**
 * The workbench wires Part C's components; what is under test is the wiring,
 * so each C component is a probe that records the props it was given.
 */
const probe = vi.hoisted(() => ({
  props: {} as Record<string, Record<string, unknown>>,
  crash: false,
  asset: null as unknown as Lab1dAssetState,
  catalog: { experiments: null, status: 'loading', error: null } as {
    experiments: readonly unknown[] | null
    status: string
    error: string | null
  },
  pending: false,
  clock: null as unknown as Lab1dClockControls,
}))

vi.mock('./lab1d/Lab1dInspectorView', async (importOriginal) => {
  const original = await importOriginal<typeof import('./lab1d/Lab1dInspectorView')>()
  return {
    Lab1dInspectorView(props: Parameters<typeof original.Lab1dInspectorView>[0]) {
      probe.props.inspector = { ...props }
      return createElement(original.Lab1dInspectorView, props)
    },
  }
})
vi.mock('./lab1d/Lab1dControlsView', async (importOriginal) => {
  const original = await importOriginal<typeof import('./lab1d/Lab1dControlsView')>()
  return {
    Lab1dControlsView(props: Parameters<typeof original.Lab1dControlsView>[0]) {
      probe.props.controls = { ...props }
      return createElement(original.Lab1dControlsView, props)
    },
  }
})
vi.mock('./lab1d/Lab1dLegend', async (importOriginal) => {
  const original = await importOriginal<typeof import('./lab1d/Lab1dLegend')>()
  return {
    Lab1dLegend(props: Parameters<typeof original.Lab1dLegend>[0]) {
      probe.props.legend = { ...props }
      return createElement(original.Lab1dLegend, props)
    },
  }
})
vi.mock('./lab1d/Lab1dTimePill', async (importOriginal) => {
  const original = await importOriginal<typeof import('./lab1d/Lab1dTimePill')>()
  return {
    Lab1dTimePill(props: Parameters<typeof original.Lab1dTimePill>[0]) {
      probe.props.timePill = { ...props }
      return createElement(original.Lab1dTimePill, props)
    },
  }
})
vi.mock('./lab1d/Lab1dStage', async (importOriginal) => {
  const original = await importOriginal<typeof import('./lab1d/Lab1dStage')>()
  return {
    Lab1dStage(props: Parameters<typeof original.Lab1dStage>[0]) {
      probe.props.stage = { ...props }
      if (probe.crash) throw new Error('path exploded')
      return createElement(original.Lab1dStage, props)
    },
  }
})
vi.mock('./useLab1dAsset', async (importOriginal) => ({
  ...(await importOriginal<typeof import('./useLab1dAsset')>()),
  useLab1dAsset: () => probe.asset,
}))
vi.mock('./useLab1dClock', () => ({ useLab1dClock: () => probe.clock }))
vi.mock('../state/lab1dCatalog', () => ({ useLab1dCatalog: () => probe.catalog }))
vi.mock('../state/urlState', async (importOriginal) => ({
  ...(await importOriginal<typeof import('../state/urlState')>()),
  isLab1dLinkPending: () => probe.pending,
}))

import { LAB1D_LOADING_DETAIL, LAB1D_SUMMARY_TABLE_ID, Lab1dWorkbench } from './Lab1dWorkbench'

const visual = (name: string): unknown =>
  JSON.parse(readFileSync(resolve(process.cwd(), '..', 'tests', 'fixtures', 'visual', name), 'utf-8'))
const CATALOG = parseOneDCatalog(visual('catalog-one-d.json'))
const experiment = (id: string): OneDExperiment => CATALOG.find((entry) => entry.id === id) as OneDExperiment
const WELL_KEY = '/api/one-d/stationary?exp=infinite-well&width=2&dx=0.25'
const WELL_MODEL: Lab1dModel = toLab1dModel(parseOneDStationaryPayload(visual('one-d-infinite-well-dx0.25.json')), WELL_KEY)
const WELL_LEVELS = WELL_MODEL.kind === 'stationary' ? WELL_MODEL.levels : []
const PACKET_MODEL: Lab1dModel = toLab1dModel(
  parseOneDEvolutionPayload(visual('one-d-free-packet-small.json')),
  '/api/one-d/evolution?exp=free-packet&k=2&dx=0.4',
)

function shellProps(patch: Partial<ShellProps> = {}): ShellProps {
  return {
    embed: false,
    compact: false,
    mobile: false,
    controlsOpen: true,
    onControlsChange: vi.fn(),
    detailOpen: true,
    onOpenDetail: vi.fn(),
    onCloseDetail: vi.fn(),
    detailOpenerRef: { current: null },
    guideOpen: false,
    onOpenGuide: vi.fn(),
    onCloseGuide: vi.fn(),
    switcher: null,
    ...patch,
  }
}

const q = <T extends Element = HTMLElement>(tree: MountedTree, selector: string): T | null =>
  tree.container.querySelector<T>(selector)

async function interact(body: () => void): Promise<void> {
  const scope = globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }
  scope.IS_REACT_ACT_ENVIRONMENT = true
  try {
    await act(async () => body())
  } finally {
    delete scope.IS_REACT_ACT_ENVIRONMENT
  }
}

const ready = (model: Lab1dModel): Lab1dAssetState => ({
  model,
  references: ['griffiths2018qm'],
  roundTripMs: 42,
  status: 'ready',
  error: null,
  identity: model.identity,
})

let tree: MountedTree | null = null
const render = async (shell: ShellProps = shellProps()): Promise<MountedTree> => {
  tree = await mount(createElement(Lab1dWorkbench, { shell }))
  return tree
}

beforeEach(() => {
  vi.spyOn(HTMLElement.prototype, 'getBoundingClientRect').mockImplementation(function (this: HTMLElement) {
    return this.matches('[data-lab1d-stage]') ? new DOMRect(0, 0, 1440, 900) : new DOMRect()
  })
  probe.props = {}
  probe.crash = false
  probe.pending = false
  probe.catalog = { experiments: CATALOG, status: 'ready', error: null }
  probe.asset = ready(WELL_MODEL)
  probe.clock = {
    frame: 0,
    playing: false,
    speed: 1,
    onFrame: vi.fn(),
    onPlay: vi.fn(),
    onPause: vi.fn(),
    onReplay: vi.fn(),
    onSpeed: vi.fn(),
  }
  useLab1dStore.setState({ ...LAB1D_INITIAL_SELECTION, ...selectionFor(experiment('infinite-well')) })
})

afterEach(async () => {
  await tree?.unmount()
  tree = null
  vi.restoreAllMocks()
})

describe('Lab1dWorkbench: the stage', () => {
  it('draws an SVG stage on the stage layer: no canvas, no chrome, ready for the model it was asked for', async () => {
    const view = await render()
    const stage = q(view, '.qv-stage [data-lab1d-stage]')
    expect(stage?.getAttribute('data-scene-ready')).toBe(WELL_KEY)
    expect(view.container.querySelectorAll('canvas')).toHaveLength(0)
    expect(q(view, '.qv-stage')?.hasAttribute('data-chrome')).toBe(false)
    expect(q(view, '.qv-stage [data-chrome]')).toBeNull()
    for (const child of Array.from(q(view, '.qv-overlay')?.children ?? [])) {
      expect(child.hasAttribute('data-chrome'), child.outerHTML.slice(0, 60)).toBe(true)
    }
    expect(probe.props.stage).toMatchObject({
      model: WELL_MODEL,
      view: 'levels',
      overlays: [],
      level: 0,
      frame: 0,
      status: 'ready',
      describedBy: LAB1D_SUMMARY_TABLE_ID,
    })
    expect(q(view, '.qv-stage svg')?.getAttribute('aria-describedby')).toBe(LAB1D_SUMMARY_TABLE_ID)
    expect(q(view, '#lab1d-summary-table')).not.toBeNull()
    expect(probe.props.stage.insets).toEqual({ top: 16, right: 16, bottom: 16, left: 16 })
  })

  it('selects a level from the stage through the store', async () => {
    await render()
    await interact(() => (probe.props.stage.onSelectLevel as (level: number) => void)(4))
    expect(useLab1dStore.getState().level).toBe(4)
  })

  it('brings a level the payload lacks back to its highest one', async () => {
    useLab1dStore.setState({ level: 11 })
    await render()
    expect(useLab1dStore.getState().level).toBe(WELL_LEVELS.length - 1)
  })

  it('contains a crashed stage, says so in the status, and retries only the stage', async () => {
    vi.spyOn(console, 'error').mockImplementation(() => undefined)
    probe.crash = true
    const view = await render()
    expect(q(view, '.qv-stage [role="alert"]')?.textContent).toContain('一维舞台无法显示')
    expect(q(view, '[data-status]')?.getAttribute('data-status')).toBe('error')
    expect(q(view, '[data-status]')?.textContent).toContain('path exploded')
    probe.crash = false
    await interact(() => q<HTMLButtonElement>(view, '.qv-stage [role="alert"] button')?.click())
    expect(q(view, '.qv-stage [data-lab1d-stage]')).not.toBeNull()
    expect(q(view, '[data-status]')?.getAttribute('data-status')).toBe('ready')
  })
})

describe('Lab1dWorkbench: choosing what to show', () => {
  it('opens the first experiment once the catalogue is here, unless a link is choosing one', async () => {
    useLab1dStore.setState(LAB1D_INITIAL_SELECTION)
    probe.pending = true
    probe.asset = { model: null, references: [], roundTripMs: null, status: 'idle', error: null, identity: null }
    const waiting = await render()
    expect(useLab1dStore.getState().experimentId).toBeNull()
    expect(q(waiting, '.loading-overlay span')?.textContent).toBe('正在载入一维实验目录…')
    await waiting.unmount()
    tree = null

    probe.pending = false
    await render()
    expect(useLab1dStore.getState().experimentId).toBe(CATALOG[0].id)
  })

  it('hands the controls view the catalogue, the parameter stops and the selection, and applies its choices', async () => {
    const view = await render()
    const controls = probe.props.controls
    expect(controls.experiments).toHaveLength(CATALOG.length)
    expect(controls.selection).toEqual({ experimentId: 'infinite-well', view: 'levels', level: 0 })
    expect((controls.parameters as { id: string }[]).map((control) => control.id)).toEqual(['width', 'dx'])
    expect(controls.views).toEqual(experiment('infinite-well').views)
    expect((controls.overlays as { id: string }[]).map((overlay) => overlay.id)).toEqual(experiment('infinite-well').overlays)
    expect(controls.levels).toBe(WELL_LEVELS)
    expect(controls.staticMode).toBe(false)
    expect(controls.notPrecomputed).toBeNull()
    expect(q(view, '.qv-controls .qv-panel-switch')).toBeNull()

    const call = (name: string, ...args: unknown[]): void => (probe.props.controls[name] as (...values: unknown[]) => void)(...args)
    await interact(() => call('onParameter', 'dx', 0.125))
    expect(useLab1dStore.getState().values.dx).toBe(0.125)
    await interact(() => call('onView', 'state'))
    expect(useLab1dStore.getState().view).toBe('state')
    await interact(() => call('onOverlay', 'grid', true))
    await interact(() => call('onOverlay', 'ref', true))
    expect(useLab1dStore.getState().overlays).toEqual(experiment('infinite-well').overlays.filter((id) => id === 'ref' || id === 'grid'))
    await interact(() => call('onLevel', 2))
    expect(useLab1dStore.getState().level).toBe(2)
    await interact(() => call('onExperiment', 'nope'))
    expect(useLab1dStore.getState().experimentId).toBe('infinite-well')
    await interact(() => call('onExperiment', 'barrier'))
    expect(useLab1dStore.getState()).toMatchObject({ experimentId: 'barrier', view: experiment('barrier').default_view })
  })

  it('says why a static combination is missing, in the status chip and to the controls', async () => {
    const reason = '静态教材版未预计算这一组合。本地运行 quviz serve 可实时计算任意参数。最近的预计算组合：阱宽 L = 2 bohr。'
    probe.asset = { model: null, references: [], roundTripMs: null, status: 'unavailable', error: reason, identity: null }
    const view = await render()
    expect(probe.props.controls.notPrecomputed).toBe(reason)
    expect(q(view, '[data-status]')?.getAttribute('data-status')).toBe('unavailable')
    expect(q(view, '[data-status]')?.textContent).toContain(`一维实验暂不可用 · ${reason}`)
    expect(probe.props.stage.status).toBe('error')
    expect(probe.props.inspector.errorText).toBeNull()
    expect(q(view, '[data-lab1d-error]')).toBeNull()
    expect(q(view, '[data-scene-ready]')?.getAttribute('data-scene-ready')).toBe('')
    expect(q(view, '.loading-overlay')).toBeNull()
  })

  it('reports a catalogue that cannot load, and draws no loading card over it', async () => {
    probe.catalog = { experiments: null, status: 'error', error: 'offline' }
    probe.asset = { model: null, references: [], roundTripMs: null, status: 'idle', error: null, identity: null }
    const view = await render()
    expect(q(view, '[data-status]')?.textContent).toContain('一维实验目录无法加载：offline')
    expect(q(view, '[data-lab1d-error]')?.textContent).toContain('一维实验目录无法加载：offline')
    expect(q(view, '.loading-overlay')).toBeNull()
  })

  it('shows the loading card only while there is nothing to draw, with its own words', async () => {
    probe.asset = { model: null, references: [], roundTripMs: null, status: 'loading', error: null, identity: WELL_KEY }
    const first = await render()
    expect(q(first, '.loading-overlay')?.textContent).toContain(LAB1D_LOADING_DETAIL)
    expect(q(first, '[data-status]')?.getAttribute('data-status')).toBe('loading')
    await first.unmount()
    tree = null
    probe.asset = { ...ready(WELL_MODEL), status: 'loading', identity: 'another' }
    const kept = await render()
    expect(q(kept, '.loading-overlay')).toBeNull()
    expect(q(kept, '[data-status]')?.getAttribute('data-status')).toBe('refreshing')
    expect(probe.props.stage.status).toBe('loading')
  })
})

describe('Lab1dWorkbench: the chrome', () => {
  it('folds the controls to the round button, which asks to open them', async () => {
    const shell = shellProps({ controlsOpen: false })
    const view = await render(shell)
    await interact(() => q<HTMLButtonElement>(view, 'button.qv-controls-fab')?.click())
    expect(shell.onControlsChange).toHaveBeenCalledWith(true)
  })

  it('keeps the workbench switch out of the panel head on a wide screen', async () => {
    const view = await render(shellProps({ switcher: createElement('span', { 'data-switch-probe': '' }) }))
    expect(q(view, '.qv-controls [data-switch-probe]')).toBeNull()
  })

  it('collapses the open controls, and puts the workbench switch in their head on a compact screen', async () => {
    const shell = shellProps({ compact: true, switcher: createElement('span', { 'data-switch-probe': '' }) })
    const view = await render(shell)
    expect(q(view, '.qv-controls-head [data-switch-probe]')).not.toBeNull()
    await interact(() => q<HTMLButtonElement>(view, '[data-action="collapse-controls"]')?.click())
    expect(shell.onControlsChange).toHaveBeenCalledWith(false)
  })

  it('frames the detail tabs in the shared panel, closed by its button and by Escape inside it', async () => {
    const shell = shellProps()
    const view = await render(shell)
    const panel = q(view, 'aside#science-inspector')
    expect(panel?.classList.contains('is-open')).toBe(true)
    expect(panel?.querySelector('h2')?.textContent).toBe(WELL_MODEL.title)
    expect(panel?.querySelector('.qv-detail-sub')?.textContent).toBe(WELL_LEVELS[0].label)
    expect(probe.props.inspector).toMatchObject({
      model: WELL_MODEL,
      overlays: [],
      staticMode: false,
      roundTripMs: 42,
      level: 0,
      frame: 0,
      references: ['griffiths2018qm'],
      describedBy: LAB1D_SUMMARY_TABLE_ID,
    })
    await interact(() => q<HTMLButtonElement>(view, '.inspector-close')?.click())
    await interact(() => {
      panel?.dispatchEvent(new KeyboardEvent('keydown', { key: 'Tab', bubbles: true }))
      panel?.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true, cancelable: true }))
    })
    expect(shell.onCloseDetail).toHaveBeenCalledTimes(2)
  })

  it('titles a closed panel by what it is waiting for', async () => {
    probe.asset = { model: null, references: [], roundTripMs: null, status: 'loading', error: null, identity: null }
    const view = await render(shellProps({ detailOpen: false }))
    expect(q(view, 'aside#science-inspector')?.classList.contains('is-open')).toBe(false)
    expect(q(view, 'aside#science-inspector h2')?.textContent).toBe('计算中…')
    expect(q(view, 'aside#science-inspector .qv-detail-sub')?.textContent).toBe('等待一维数据')
    expect(q(view, '.qv-detail-toggle')).not.toBeNull()
  })

  it('drives the finite time pill from the clock, and the legend from the view', async () => {
    probe.asset = ready(PACKET_MODEL)
    useLab1dStore.setState(selectionFor(experiment('free-packet')))
    const view = await render()
    expect(probe.props.timePill).toMatchObject({ model: PACKET_MODEL, frame: 0, playing: false, speed: 1, compact: false })
    for (const name of ['onFrame', 'onPlay', 'onPause', 'onReplay', 'onSpeed'] as const) {
      expect(probe.props.timePill[name]).toBe(probe.clock[name])
    }
    expect(probe.props.legend).toMatchObject({ model: PACKET_MODEL, view: 'density', overlays: [], defaultExpanded: true })
    expect(q(view, '.qv-detail-sub')?.textContent).toContain('帧 0 / 120')
    const empty = shellProps({ detailOpen: false })
    probe.asset = { model: null, references: [], roundTripMs: null, status: 'idle', error: null, identity: null }
    await view.update(createElement(Lab1dWorkbench, { shell: empty }))
    expect(q(view, 'aside#science-inspector h2')?.textContent).toBe('计算中…')
    probe.asset = { model: null, references: [], roundTripMs: null, status: 'error', error: 'boom', identity: null }
    await view.update(createElement(Lab1dWorkbench, { shell: empty }))
    expect(q(view, 'aside#science-inspector h2')?.textContent).toBe('暂无数据')
  })

  it('embeds only the stage, the status, a compact time pill, a folded legend and the open-in-lab link', async () => {
    const view = await render(shellProps({ embed: true }))
    expect(q(view, 'header.qv-header')).toBeNull()
    expect(q(view, '.qv-controls')).toBeNull()
    expect(q(view, '.qv-controls-fab')).toBeNull()
    expect(q(view, 'aside#science-inspector')).toBeNull()
    expect(q(view, '.qv-detail-toggle')).toBeNull()
    expect(q(view, '[role="dialog"]')).toBeNull()
    expect(q(view, '.qv-stage svg')).not.toBeNull()
    expect(q(view, '.qv-stage svg')?.hasAttribute('aria-describedby')).toBe(false)
    expect(q(view, '.qv-stage [data-lab1d-warning]')).not.toBeNull()
    expect(q(view, '[data-status]')).not.toBeNull()
    expect(q(view, '.qv-time-pill')?.getAttribute('data-compact')).toBe('true')
    expect(q(view, '.legend')?.getAttribute('data-expanded')).toBe('false')
    expect(q(view, 'a.qv-embed-open')?.textContent).toBe('在实验室中打开')
    expect(view.container.querySelectorAll('canvas')).toHaveLength(0)
  })

  it('folds the legend on a phone as well', async () => {
    await render(shellProps({ mobile: true }))
    expect(probe.props.legend.defaultExpanded).toBe(false)
  })
})
