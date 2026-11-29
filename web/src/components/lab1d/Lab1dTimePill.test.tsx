/** @vitest-environment jsdom */
import { act, createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it, vi } from 'vitest'

import { barrierModel, freePacketModel, infiniteWellModel } from '../../test/lab1dFixtures'
import { mount } from '../../test/mount'
import { Lab1dTimePill, scrubberText, STATIONARY_1D_TEXT, timeReadout, type Lab1dTimePillProps } from './Lab1dTimePill'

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

function props(overrides: Partial<Lab1dTimePillProps> = {}): Lab1dTimePillProps {
  return {
    model: freePacketModel(),
    frame: 0,
    playing: false,
    speed: 1,
    compact: false,
    onFrame: vi.fn(),
    onPlay: vi.fn(),
    onPause: vi.fn(),
    onReplay: vi.fn(),
    onSpeed: vi.fn(),
    ...overrides,
  }
}

async function press(target: Element, key: string): Promise<KeyboardEvent> {
  const event = new KeyboardEvent('keydown', { key, bubbles: true, cancelable: true })
  await interact(() => {
    target.dispatchEvent(event)
  })
  return event
}

async function click(target: Element): Promise<void> {
  await interact(() => {
    target.dispatchEvent(new MouseEvent('click', { bubbles: true }))
  })
}

describe('readouts', () => {
  it('reads time in ħ/Eₕ and attoseconds, the 0-based frame of 120, the frame count and the steps per frame', () => {
    expect(timeReadout(freePacketModel(), 95)).toBe('t = 9.50 ħ/Eₕ（≈ 229.8 as）· 帧 95 / 120（共 121 帧）· 每帧 20 步')
    expect(timeReadout(freePacketModel(), 999)).toBe('t = 12.00 ħ/Eₕ（≈ 290.3 as）· 帧 120 / 120（共 121 帧）· 每帧 20 步')
  })

  it('tells the scrubber when the packet has reached the wall, and only from that frame on', () => {
    expect(scrubberText(freePacketModel(), 94)).toBe('t = 9.40 ħ/Eₕ，帧 94 / 120')
    expect(scrubberText(freePacketModel(), 95)).toBe('t = 9.50 ħ/Eₕ，帧 95 / 120；第 95 帧起波包触及盒壁')
    expect(scrubberText(barrierModel(), 120)).toBe('t = 55.00 ħ/Eₕ，帧 120 / 120')
  })
})

describe('Lab1dTimePill', () => {
  it('says why a stationary state has no clock, and waits without controls while loading', () => {
    const stationary = renderToStaticMarkup(createElement(Lab1dTimePill, props({ model: infiniteWellModel() })))
    expect(stationary).toContain('data-time-kind="stationary-1d"')
    expect(stationary).toContain('data-chrome=""')
    const headline = new DOMParser().parseFromString(stationary, 'text/html').querySelector('.qv-time-headline')!
    expect(headline.querySelector('sup')!.textContent).toBe('−iEt/ħ')
    expect(headline.textContent).toBe(STATIONARY_1D_TEXT.replace('^{', '').replace('}', ''))
    expect(stationary).not.toContain('data-time-scrubber')
    expect(STATIONARY_1D_TEXT).toBe('定态：|ψ|² 不随时间变化；实部与虚部按 e^{−iEt/ħ} 转动')
    const loading = renderToStaticMarkup(createElement(Lab1dTimePill, props({ model: null, compact: true })))
    expect(loading).toContain('正在载入一维数据')
    expect(loading).toContain('data-time-kind="stationary-1d"')
    expect(loading).not.toMatch(/<button|<input|<output/)
    expect(loading).toContain('data-compact="true"')
  })

  it('is a finite clock: readout, native range 0…120, three speeds, and the amber 「触墙」 tick', () => {
    const markup = renderToStaticMarkup(createElement(Lab1dTimePill, props({ frame: 95 })))
    expect(markup).toContain('data-time-kind="finite"')
    const readout = new DOMParser().parseFromString(markup, 'text/html').querySelector('output[data-time-readout]')!
    expect(readout.textContent).toBe(timeReadout(freePacketModel(), 95))
    expect([...readout.children].map((part) => part.textContent)).toEqual([
      't = 9.50 ħ/Eₕ（≈ 229.8 as）', '· 帧 95 / 120（共 121 帧）', '· 每帧 20 步',
    ])
    expect(markup).toMatch(/<input type="range"[^>]*data-time-scrubber=""[^>]*min="0" max="120" step="1" value="95"/)
    expect(markup).toContain('aria-valuetext="t = 9.50 ħ/Eₕ，帧 95 / 120；第 95 帧起波包触及盒壁"')
    expect(markup).toContain('data-edge-frame="95" style="left:79.16666666666666%"')
    expect(markup).toContain('▲ 触墙')
    for (const speed of ['0.5', '1', '2']) expect(markup).toContain(`data-speed="${speed}"`)
    expect(markup).toContain('data-speed="1" class="active" aria-pressed="true"')
    expect(renderToStaticMarkup(createElement(Lab1dTimePill, props({ model: barrierModel() })))).not.toContain('data-edge-frame')
  })

  it('offers play, pause while playing, and 重播 on the last frame', async () => {
    const onPlay = vi.fn()
    const onPause = vi.fn()
    const onReplay = vi.fn()
    const tree = await mount(createElement(Lab1dTimePill, props({ onPlay, onPause, onReplay })))
    const button = (): Element => tree.container.querySelector('[data-control="playback"]')!
    expect(button().getAttribute('aria-label')).toBe('播放')
    await click(button())
    expect(onPlay).toHaveBeenCalledTimes(1)
    await tree.update(createElement(Lab1dTimePill, props({ onPlay, onPause, onReplay, playing: true, frame: 40 })))
    expect(button().getAttribute('data-playback-state')).toBe('playing')
    await click(button())
    expect(onPause).toHaveBeenCalledTimes(1)
    await tree.update(createElement(Lab1dTimePill, props({ onPlay, onPause, onReplay, frame: 120 })))
    expect(button().getAttribute('aria-label')).toBe('重播')
    await click(button())
    expect(onReplay).toHaveBeenCalledTimes(1)
    await tree.unmount()
  })

  it('moves frames only from its own scrubber keys: ←/→ ±1, PageUp/PageDown ±10, Home/End, Space toggles', async () => {
    const onFrame = vi.fn()
    const onPlay = vi.fn()
    const tree = await mount(createElement(Lab1dTimePill, props({ frame: 50, onFrame, onPlay })))
    const scrubber = tree.container.querySelector('[data-time-scrubber]')!
    for (const [key, expected] of [
      ['ArrowRight', 51],
      ['ArrowUp', 51],
      ['ArrowLeft', 49],
      ['ArrowDown', 49],
      ['PageUp', 60],
      ['PageDown', 40],
      ['Home', 0],
      ['End', 120],
    ] as const) {
      expect((await press(scrubber, key)).defaultPrevented).toBe(true)
      expect(onFrame).toHaveBeenLastCalledWith(expected)
    }
    expect((await press(scrubber, ' ')).defaultPrevented).toBe(true)
    expect((await press(scrubber, 'Enter')).defaultPrevented).toBe(true)
    expect(onPlay).toHaveBeenCalledTimes(2)
    expect((await press(scrubber, 'Tab')).defaultPrevented).toBe(false)
    // Nothing is registered on the document: the same keys there do nothing.
    const calls = onFrame.mock.calls.length
    await press(document.body, 'ArrowRight')
    await press(document.body, ' ')
    expect(onFrame).toHaveBeenCalledTimes(calls)
    expect(onPlay).toHaveBeenCalledTimes(2)
    await tree.unmount()
  })

  it('clamps the page keys at the ends of the run', async () => {
    const onFrame = vi.fn()
    const tree = await mount(createElement(Lab1dTimePill, props({ frame: 115, onFrame })))
    const scrubber = tree.container.querySelector('[data-time-scrubber]')!
    await press(scrubber, 'PageUp')
    expect(onFrame).toHaveBeenLastCalledWith(120)
    await tree.update(createElement(Lab1dTimePill, props({ frame: 3, onFrame })))
    await press(scrubber, 'PageDown')
    expect(onFrame).toHaveBeenLastCalledWith(0)
    await tree.unmount()
  })

  it('reports a dragged scrubber, the step buttons and the speed chips', async () => {
    const onFrame = vi.fn()
    const onSpeed = vi.fn()
    const tree = await mount(createElement(Lab1dTimePill, props({ frame: 10, onFrame, onSpeed })))
    const scrubber = tree.container.querySelector<HTMLInputElement>('[data-time-scrubber]')!
    await interact(() => {
      const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value')!.set!
      setter.call(scrubber, '33')
      scrubber.dispatchEvent(new Event('input', { bubbles: true }))
    })
    expect(onFrame).toHaveBeenLastCalledWith(33)
    await click(tree.container.querySelector('[data-time-step="1"]')!)
    expect(onFrame).toHaveBeenLastCalledWith(11)
    await click(tree.container.querySelector('[data-time-step="-1"]')!)
    expect(onFrame).toHaveBeenLastCalledWith(9)
    await click(tree.container.querySelector('[data-speed="2"]')!)
    expect(onSpeed).toHaveBeenCalledWith(2)
    const onPause = vi.fn()
    await tree.update(createElement(Lab1dTimePill, props({ frame: 10, playing: true, onFrame, onPause })))
    await click(tree.container.querySelector('[data-time-step="1"]')!)
    expect(onPause).toHaveBeenCalledOnce()
    expect(onFrame).toHaveBeenLastCalledWith(11)
    await tree.update(createElement(Lab1dTimePill, props({ frame: 0, onFrame })))
    expect(tree.container.querySelector<HTMLButtonElement>('[data-time-step="-1"]')!.disabled).toBe(true)
    await tree.unmount()
  })

  it('has a one-row compact form for embeds: step, play, scrubber, step, short readout', () => {
    const markup = renderToStaticMarkup(createElement(Lab1dTimePill, props({ compact: true, frame: 95 })))
    expect(markup).toContain('data-compact="true"')
    expect(markup.match(/class="qv-time-row"/g)).toHaveLength(1)
    expect(markup).toContain('t = 9.50 · 帧 95/120')
    expect(markup).not.toContain('data-speed')
  })
})
