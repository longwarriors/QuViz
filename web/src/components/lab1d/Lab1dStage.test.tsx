/** @vitest-environment jsdom */
import { act, createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { afterEach, describe, expect, it, vi } from 'vitest'

import {
  barrierModel,
  freePacketModel,
  infiniteWellModel,
  oscillatorModel,
  ringModel,
  ringPacketModel,
  STAGE_VIEWPORTS,
} from '../../test/lab1dFixtures'
import { mount } from '../../test/mount'
import { Lab1dStage, stageDescription, StageSvg, type StageSvgProps } from './Lab1dStage'
import { plotRect, type Insets, type Lab1dModel, type Rect } from './model'
import { textWidth } from './stageLayout'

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

const NO_INSETS: Insets = { top: 0, right: 0, bottom: 0, left: 0 }

const MODELS: readonly (() => Lab1dModel)[] = [
  infiniteWellModel,
  oscillatorModel,
  ringModel,
  freePacketModel,
  barrierModel,
  ringPacketModel,
]

const VIEWS: Readonly<Record<Lab1dModel['kind'], readonly string[]>> = {
  stationary: ['levels', 'state', 'convergence', 'budget'],
  evolution: ['density', 'observable', 'diagnostics'],
}

function svgMarkup(props: Partial<StageSvgProps> & Pick<StageSvgProps, 'model' | 'width' | 'height'>): string {
  return renderToStaticMarkup(
    createElement(StageSvg, {
      view: props.model.kind === 'stationary' ? 'levels' : 'density',
      overlays: [],
      level: 0,
      frame: 0,
      insets: NO_INSETS,
      onSelectLevel: () => {},
      ...props,
    }),
  )
}

function parse(markup: string): SVGSVGElement {
  return new DOMParser().parseFromString(markup, 'image/svg+xml').documentElement as unknown as SVGSVGElement
}

const numberAttribute = (element: Element, name: string): number => Number(element.getAttribute(name) ?? 'NaN')

/** The font size the stylesheet gives a text, as an upper bound for its width. */
function fontSize(element: Element): number {
  if (element.closest('.qv-lab1d-warning, .qv-lab1d-headline') !== null) return 12
  const text = element.closest('text')
  const named = ['qv-lab1d-region', 'qv-lab1d-level-label', 'qv-lab1d-level-value', 'qv-lab1d-energy-label']
  return named.some((name) => text?.classList.contains(name)) ? 11 : 10
}

/**
 * Everything drawn outside a clip group must sit inside `plot`: rect corners,
 * line ends, circle centres, path M/L points, and each text's anchored extent
 * (its baseline minus a 9 px ascent at the top).
 */
function strays(svg: Element, plot: Rect): string[] {
  const inside = (x: number, y: number): boolean =>
    x >= plot.x - 0.5 && x <= plot.x + plot.width + 0.5 && y >= plot.y - 0.5 && y <= plot.y + plot.height + 0.5
  const problems: string[] = []
  const check = (element: Element, points: readonly [number, number][]): void => {
    for (const [x, y] of points) {
      if (!inside(x, y)) problems.push(`${element.tagName} ${element.outerHTML.slice(0, 120)} at ${x},${y}`)
    }
  }
  for (const element of svg.querySelectorAll('rect, line, circle, path, text, tspan')) {
    if (element.closest('defs, [clip-path], title, desc') !== null) continue
    const tag = element.tagName
    if (tag === 'rect') {
      const [x, y] = [numberAttribute(element, 'x'), numberAttribute(element, 'y')]
      check(element, [[x, y], [x + numberAttribute(element, 'width'), y + numberAttribute(element, 'height')]])
    } else if (tag === 'line') {
      check(element, [
        [numberAttribute(element, 'x1'), numberAttribute(element, 'y1')],
        [numberAttribute(element, 'x2'), numberAttribute(element, 'y2')],
      ])
    } else if (tag === 'circle') {
      check(element, [[numberAttribute(element, 'cx'), numberAttribute(element, 'cy')]])
    } else if (tag === 'path') {
      const d = element.getAttribute('d') ?? ''
      const points = [...d.matchAll(/[ML](-?[\d.]+),(-?[\d.]+)/g)].map((match): [number, number] => [Number(match[1]), Number(match[2])])
      check(element, points)
    } else if (element.hasAttribute('x') && !element.querySelector('tspan[x]')) {
      const x = numberAttribute(element, 'x')
      const y = numberAttribute(element, 'y')
      const width = textWidth(element.textContent ?? '', fontSize(element))
      const anchor = element.getAttribute('text-anchor') ?? element.closest('text')?.getAttribute('text-anchor') ?? 'start'
      const left = anchor === 'end' ? x - width : anchor === 'middle' ? x - width / 2 : x
      check(element, [[left, y - 9], [left + width, y]])
    }
  }
  return problems
}

describe('StageSvg geometry: everything lands inside plotRect at every spec §7 viewport', () => {
  for (const viewport of STAGE_VIEWPORTS) {
    it(`at ${viewport.name}`, () => {
      const plot = plotRect(viewport.width, viewport.height, viewport.insets)
      for (const build of MODELS) {
        const model = build()
        for (const view of VIEWS[model.kind]) {
          const markup = svgMarkup({
            model,
            view,
            width: viewport.width,
            height: viewport.height,
            insets: viewport.insets,
            level: 1,
            frame: 60,
            overlays: ['ref', 'grid', 'turning', 'forbidden', 'point', 're', 'im', 'mean'],
          })
          expect(markup, `${model.title} ${view}`).not.toMatch(/NaN|Infinity/)
          const svg = parse(markup)
          expect(strays(svg, plot), `${model.title} ${view} @ ${viewport.name}`).toEqual([])
          for (const caption of svg.querySelectorAll('.qv-lab1d-annotations text')) {
            const axis = svg.querySelector('[data-axis="y"] line')!
            expect(numberAttribute(caption, 'y') + 2).toBeLessThanOrEqual(numberAttribute(axis, 'y1'))
          }
        }
      }
    })
  }
})

describe('StageSvg content', () => {
  const size = { width: 1600, height: 900, insets: { top: 64, right: 392, bottom: 160, left: 352 } }

  it('uses the measured box as viewBox and is a non-focusable img described by the summary table', () => {
    const markup = svgMarkup({ model: infiniteWellModel(), ...size, describedBy: 'lab1d-summary' })
    expect(markup).toContain('viewBox="0 0 1600 900"')
    expect(markup).toContain('role="img"')
    expect(markup).toContain('focusable="false"')
    expect(markup).not.toContain('tabindex')
    expect(markup).toContain('aria-describedby="lab1d-summary"')
    expect(markup).toContain('一维 · 无限深势阱 · 能级 · 7 个能级。')
    expect(stageDescription(infiniteWellModel(), 'levels')).not.toContain('图表')
    expect(parse(markup).querySelector('desc')?.textContent).toContain('图表')
  })

  it('draws the headline chips with their ids and raw values', () => {
    const well = infiniteWellModel()
    const markup = svgMarkup({ model: well, ...size, level: 6 })
    expect(markup).toContain(`data-headline="energy" data-value="${String(well.levels[6].energy)}"`)
    const energy = parse(markup).querySelector('[data-headline="energy"]')!
    expect(energy.textContent).toBe('E = 30.7821 Ha（解析解 60.4513）')
    expect(energy.querySelector('.qv-lab1d-headline-value')?.textContent).toBe('30.7821 Ha')
    expect(energy.querySelector('.qv-lab1d-headline-reference')?.textContent).toBe('（解析解 60.4513）')
    const packet = freePacketModel()
    const observable = svgMarkup({ model: packet, ...size, view: 'observable' })
    expect(parse(observable).querySelector('.qv-lab1d-headlines')?.textContent)
      .toContain('⟨x⟩ = 33.0414 bohr（解析解 38.0000） · 截至 t = 12.00 ħ/Eₕ')
  })

  it('shows the warning strip on the stage, verbatim, only when there is something to say', () => {
    const packet = freePacketModel()
    const markup = svgMarkup({ model: packet, ...size })
    expect(markup).toContain('data-lab1d-warning=""')
    expect(markup.replaceAll('&gt;', '>')).toContain(packet.warnings[1].text)
    expect(svgMarkup({ model: barrierModel(), ...size })).not.toContain('data-lab1d-warning')
  })

  it('draws the convergence, budget, observable and diagnostics views on the stage', () => {
    expect(svgMarkup({ model: infiniteWellModel(), ...size, view: 'convergence' })).toContain('data-slope-reference')
    expect(svgMarkup({ model: oscillatorModel(), ...size, view: 'budget' })).toContain('data-bar="box"')
    expect(svgMarkup({ model: infiniteWellModel(), ...size, view: 'budget' })).toContain('此实验没有计算盒壁，没有误差账本')
    expect(svgMarkup({ model: ringModel(), ...size, view: 'convergence' })).toContain('此实验没有收敛阶梯')
    expect(svgMarkup({ model: barrierModel(), ...size, view: 'observable' })).toContain('data-series="flux_right"')
    expect(svgMarkup({ model: freePacketModel(), ...size, view: 'diagnostics', frame: 99 })).toContain('data-frame-cursor="99"')
  })

  it('says so instead of squeezing a view into a body too small for its axes', () => {
    const markup = svgMarkup({ model: freePacketModel(), width: 400, height: 125, insets: NO_INSETS })
    expect(markup).toContain('可绘区太小')
    expect(markup).not.toContain('data-stage-view')
  })

  it('falls back to the default view for a view the model kind does not have', () => {
    expect(svgMarkup({ model: infiniteWellModel(), ...size, view: 'density' })).toContain('data-stage-view="levels"')
    expect(svgMarkup({ model: freePacketModel(), ...size, view: 'budget' })).toContain('data-stage-view="density"')
    expect(stageDescription(freePacketModel(), 'mystery')).toContain('mystery · 121 帧，每帧 20 步')
  })
})

/** A ResizeObserver stand-in the spec can fire by hand. */
class FakeResizeObserver {
  static instances: FakeResizeObserver[] = []
  observed: Element[] = []
  disconnected = false
  constructor(private readonly callback: ResizeObserverCallback) {
    FakeResizeObserver.instances.push(this)
  }
  observe(element: Element): void {
    this.observed.push(element)
  }
  unobserve(): void {}
  disconnect(): void {
    this.disconnected = true
  }
  resize(width: number, height: number): void {
    this.callback([{ contentRect: { width, height } } as ResizeObserverEntry], this as unknown as ResizeObserver)
  }
}

describe('Lab1dStage (measuring shell)', () => {
  afterEach(() => {
    vi.useRealTimers()
    vi.unstubAllGlobals()
    FakeResizeObserver.instances = []
  })

  const props = {
    view: 'levels',
    overlays: [] as readonly string[],
    level: 0,
    frame: 0,
    insets: NO_INSETS,
    onSelectLevel: () => {},
  }

  it('keeps desc stable during playback and refreshes it after pausing or seeking', async () => {
    vi.useFakeTimers()
    const model = freePacketModel()
    const draw = (frame: number) => createElement(StageSvg, { ...props, model, view: 'density', frame, width: 700, height: 400 })
    const tree = await mount(draw(0))
    const desc = tree.container.querySelector('desc')!
    await tree.update(draw(1))
    await interact(() => { vi.advanceTimersByTime(167) })
    await tree.update(draw(2))
    await interact(() => { vi.advanceTimersByTime(167) })
    expect(desc.textContent).toContain('当前帧 0。')
    await interact(() => { vi.advanceTimersByTime(250) })
    expect(desc.textContent).toContain('当前帧 2。')
    await tree.unmount()
  })

  it('draws nothing and is not ready until it has a size; then marks the identity ready', async () => {
    vi.stubGlobal('ResizeObserver', FakeResizeObserver)
    const model = infiniteWellModel()
    const tree = await mount(createElement(Lab1dStage, { ...props, model, status: 'ready' }))
    const root = tree.container.querySelector('[data-lab1d-stage]')!
    expect(root.getAttribute('data-scene-ready')).toBe('')
    expect(root.querySelector('svg')).toBeNull()
    expect(root.hasAttribute('data-chrome')).toBe(false)
    await interact(() => FakeResizeObserver.instances[0].resize(800, 600))
    expect(root.getAttribute('data-scene-ready')).toBe(model.identity)
    expect(root.getAttribute('data-view')).toBe('levels')
    expect(root.querySelector('svg')?.getAttribute('viewBox')).toBe('0 0 800 600')
    await tree.unmount()
    expect(FakeResizeObserver.instances[0].disconnected).toBe(true)
  })

  it('dims a stale model while loading and clears the plot on a static miss', async () => {
    vi.stubGlobal('ResizeObserver', FakeResizeObserver)
    const model = freePacketModel()
    const tree = await mount(createElement(Lab1dStage, { ...props, view: 'density', model, status: 'loading' }))
    await interact(() => FakeResizeObserver.instances[0].resize(800, 600))
    const root = tree.container.querySelector('[data-lab1d-stage]')!
    expect(root.getAttribute('data-scene-ready')).toBe('')
    expect(root.getAttribute('data-stale')).toBe('true')
    await tree.update(createElement(Lab1dStage, { ...props, view: 'density', model: null, status: 'error' }))
    expect(root.textContent).toBe('')
    expect(root.getAttribute('data-scene-ready')).toBe('')
    expect(root.querySelector('svg[role="img"]')?.childElementCount).toBe(0)
    expect(root.getAttribute('data-view')).toBe('density')
    await tree.unmount()
  })

  it('selects a level from a pointer click on its hit band', async () => {
    vi.stubGlobal('ResizeObserver', FakeResizeObserver)
    const onSelectLevel = vi.fn()
    const tree = await mount(createElement(Lab1dStage, { ...props, model: infiniteWellModel(), status: 'ready', onSelectLevel }))
    await interact(() => FakeResizeObserver.instances[0].resize(1200, 800))
    await interact(() => {
      tree.container.querySelector<SVGRectElement>('[data-level="4"]')!.dispatchEvent(new MouseEvent('click', { bubbles: true }))
    })
    expect(onSelectLevel).toHaveBeenCalledWith(4)
    await tree.unmount()
  })

  it('works without ResizeObserver (a one-off measurement), leaving the stage undrawn in a zero box', async () => {
    const tree = await mount(createElement(Lab1dStage, { ...props, model: infiniteWellModel(), status: 'ready' }))
    expect(tree.container.querySelector('svg')).toBeNull()
    await tree.unmount()
  })
})
