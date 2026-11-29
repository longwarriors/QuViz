/** @vitest-environment jsdom */
import { act, createElement, useState } from 'react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import type { Insets } from './lab1d/model'
import { insetsFromChrome, STAGE_CHROME, useStageInsets, type Box, type ChromeRole } from './lab1dLayout'
import { mount } from '../test/mount'

const box = ([left, top, right, bottom]: readonly [number, number, number, number]): Box => ({
  left,
  top,
  right,
  bottom,
  width: right - left,
  height: bottom - top,
})

/**
 * Chrome boxes measured in Chromium with web/src/lab.css at the spec §7
 * viewports (header, status chip, a 96 px time pill, collapsed legend, the
 * 320 px control rail or its 48 px button, the 360 px detail panel or its
 * pill, the embed link and a 60 px compact time pill).
 */
const MEASURED: Readonly<Record<string, { viewport: [number, number]; edge: number; boxes: [ChromeRole, [number, number, number, number]][] }>> = {
  '1600x900, both panels open': {
    viewport: [1600, 900],
    edge: 16,
    boxes: [
      ['top', [0, 0, 1600, 56]],
      ['top', [735, 12, 865, 44]],
      ['bottom', [550, 780, 1050, 876]],
      ['legend', [1304, 816, 1584, 876]],
      ['controls', [16, 72, 336, 672]],
      ['detail', [1224, 128, 1584, 628]],
    ],
  },
  '1280x800, details closed': {
    viewport: [1280, 800],
    edge: 16,
    boxes: [
      ['top', [0, 0, 1280, 56]],
      ['top', [575, 12, 705, 44]],
      ['bottom', [390, 680, 890, 776]],
      ['legend', [984, 716, 1264, 776]],
      ['controls', [16, 72, 336, 672]],
      ['detail', [1178, 128, 1264, 168]],
    ],
  },
  '1180x800, controls folded': {
    viewport: [1180, 800],
    edge: 16,
    boxes: [
      ['top', [0, 0, 1180, 56]],
      ['top', [525, 12, 655, 44]],
      ['bottom', [340, 680, 840, 776]],
      ['legend', [884, 716, 1164, 776]],
      ['controls', [16, 72, 64, 120]],
      ['detail', [1078, 128, 1164, 168]],
    ],
  },
  '390x844, drawers closed': {
    viewport: [390, 844],
    edge: 12,
    boxes: [
      ['top', [0, 0, 390, 52]],
      ['top', [12, 60, 142, 90]],
      ['bottom', [68, 736, 322, 832]],
      ['legend', [252, 60, 326, 98]],
      ['controls', [12, 784, 60, 832]],
      ['detail', [330, 784, 378, 832]],
    ],
  },
  '390x844, control drawer open': {
    viewport: [390, 844],
    edge: 12,
    boxes: [
      ['top', [0, 0, 390, 52]],
      ['top', [12, 60, 142, 90]],
      ['bottom', [12, 267, 378, 363]],
      ['legend', [252, 60, 326, 98]],
      ['controls', [0, 371, 390, 844]],
    ],
  },
  'embed 686x429': {
    viewport: [686, 429],
    edge: 12,
    boxes: [
      ['top', [12, 60, 142, 90]],
      ['top', [553, 12, 674, 48]],
      ['bottom', [12, 357, 674, 417]],
      ['legend', [548, 60, 622, 98]],
    ],
  },
  'embed 360x450': {
    viewport: [360, 450],
    edge: 12,
    boxes: [
      ['top', [12, 60, 142, 90]],
      ['top', [227, 12, 348, 48]],
      ['bottom', [12, 378, 348, 438]],
      ['legend', [222, 60, 296, 98]],
    ],
  },
}

const EXPECTED: Readonly<Record<string, Insets>> = {
  // Spec §4.4: 16 + 320 + 16 on the left, 16 + 360 + 16 on the right.
  '1600x900, both panels open': { top: 64, right: 392, bottom: 128, left: 352 },
  '1280x800, details closed': { top: 64, right: 118, bottom: 128, left: 352 },
  // Spec §4.4: folded controls leave 16 + 48 + 16.
  '1180x800, controls folded': { top: 64, right: 118, bottom: 128, left: 80 },
  '390x844, drawers closed': { top: 106, right: 12, bottom: 116, left: 12 },
  '390x844, control drawer open': { top: 106, right: 12, bottom: 585, left: 12 },
  'embed 686x429': { top: 106, right: 12, bottom: 80, left: 12 },
  'embed 360x450': { top: 106, right: 12, bottom: 80, left: 12 },
}

describe('insetsFromChrome', () => {
  it.each(Object.keys(MEASURED))('%s', (name) => {
    const { viewport, edge, boxes } = MEASURED[name]
    const insets = insetsFromChrome(
      boxes.map(([role, edges]) => ({ role, box: box(edges) })),
      { width: viewport[0], height: viewport[1] },
      edge,
    )
    expect(insets).toEqual(EXPECTED[name])
    // A drawable area remains at every spec viewport.
    expect(viewport[0] - insets.left - insets.right).toBeGreaterThan(200)
    expect(viewport[1] - insets.top - insets.bottom).toBeGreaterThan(150)
  })

  it('ignores a box that is not displayed, and keeps the edge with no chrome at all', () => {
    expect(insetsFromChrome([{ role: 'top', box: box([0, 0, 0, 0]) }], { width: 800, height: 600 }, 16)).toEqual({
      top: 16,
      right: 16,
      bottom: 16,
      left: 16,
    })
  })

  it('names the chrome it measures by the selectors lab.css styles', () => {
    expect(STAGE_CHROME.map(([selector]) => selector)).toEqual([
      'header.qv-header',
      '.qv-status-chip',
      'a.qv-embed-open',
      '.qv-time-pill',
      '.legend',
      '.qv-controls',
      '.qv-controls-fab',
      '.inspector-panel.is-open',
      '.qv-detail-toggle',
    ])
  })
})

describe('useStageInsets', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
  })

  function rect(edges: [number, number, number, number]): DOMRect {
    return { ...box(edges), x: edges[0], y: edges[1], toJSON: () => ({}) } as DOMRect
  }

  it('measures the overlay chrome, and again on resize and when a chrome element resizes', async () => {
    const observed: Element[] = []
    let notify: () => void = () => undefined
    const disconnect = vi.fn()
    vi.stubGlobal(
      'ResizeObserver',
      class {
        constructor(callback: () => void) {
          notify = callback
        }
        observe(element: Element): void {
          observed.push(element)
        }
        disconnect(): void {
          disconnect()
        }
      },
    )
    vi.stubGlobal('innerWidth', 1600)
    vi.stubGlobal('innerHeight', 900)
    let pillTop = 780
    vi.spyOn(HTMLElement.prototype, 'getBoundingClientRect').mockImplementation(function (this: HTMLElement) {
      if (this.matches('header.qv-header')) return rect([0, 0, 1600, 56])
      if (this.matches('.qv-time-pill')) return rect([550, pillTop, 1050, 876])
      return rect([0, 0, 0, 0])
    })

    let seen: Insets[] = []
    function Probe({ layoutKey }: { layoutKey: string }) {
      const [overlay, setOverlay] = useState<HTMLElement | null>(null)
      seen = [...seen, useStageInsets(overlay, 16, layoutKey)]
      return createElement(
        'div',
        { className: 'qv-overlay', ref: setOverlay },
        createElement('header', { className: 'qv-header' }),
        createElement('section', { className: 'qv-time-pill' }),
      )
    }
    const tree = await mount(createElement(Probe, { layoutKey: 'a' }))
    try {
      expect(seen[0]).toEqual({ top: 16, right: 16, bottom: 16, left: 16 })
      expect(seen.at(-1)).toEqual({ top: 64, right: 16, bottom: 128, left: 16 })
      expect(observed).toHaveLength(2)

      pillTop = 700
      const scope = globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }
      scope.IS_REACT_ACT_ENVIRONMENT = true
      await act(async () => notify())
      expect(seen.at(-1)).toEqual({ top: 64, right: 16, bottom: 208, left: 16 })

      pillTop = 760
      await act(async () => window.dispatchEvent(new Event('resize')))
      delete scope.IS_REACT_ACT_ENVIRONMENT
      expect(seen.at(-1)).toEqual({ top: 64, right: 16, bottom: 148, left: 16 })

      const renders = seen.length
      await tree.update(createElement(Probe, { layoutKey: 'a' }))
      expect(seen.at(-1)).toBe(seen[renders - 1])
      await tree.update(createElement(Probe, { layoutKey: 'b' }))
      expect(disconnect).toHaveBeenCalledTimes(1)
    } finally {
      await tree.unmount()
    }
    expect(disconnect).toHaveBeenCalledTimes(2)
  })

  it('still measures once without ResizeObserver', async () => {
    vi.stubGlobal('ResizeObserver', undefined)
    let seen: Insets | null = null
    function Probe() {
      const [overlay, setOverlay] = useState<HTMLElement | null>(null)
      seen = useStageInsets(overlay, 12, 'x')
      return createElement('div', { ref: setOverlay })
    }
    const tree = await mount(createElement(Probe))
    try {
      expect(seen).toEqual({ top: 12, right: 12, bottom: 12, left: 12 })
    } finally {
      await tree.unmount()
    }
  })

  it('reserves the CSS edge and follows a replaced legend as it expands within the embed', async () => {
    const observe = vi.fn()
    const unobserve = vi.fn()
    vi.stubGlobal('ResizeObserver', class {
      observe = observe
      unobserve = unobserve
      disconnect = vi.fn()
    })
    vi.stubGlobal('innerWidth', 720)
    vi.stubGlobal('innerHeight', 540)
    vi.spyOn(HTMLElement.prototype, 'getBoundingClientRect').mockImplementation(function (this: HTMLElement) {
      return rect([408, 60, 708, this.dataset.expanded === 'true' ? 221 : 98])
    })
    let latest: Insets | undefined
    function Probe({ label, expanded }: { label: string; expanded: boolean }) {
      const [overlay, setOverlay] = useState<HTMLElement | null>(null)
      latest = useStageInsets(overlay, 16, 'embed')
      return createElement('div', { ref: setOverlay, style: { '--qv-edge': '12px' } },
        createElement('div', { className: 'legend', key: label, 'data-expanded': expanded }, label))
    }
    const tree = await mount(createElement(Probe, { label: '等待', expanded: false }))
    try {
      expect(latest).toEqual({ left: 12, right: 12, bottom: 12, top: 106 })
      const oldLegend = tree.container.querySelector('.legend')
      await tree.update(createElement(Probe, { label: '图例', expanded: false }))
      expect(unobserve).toHaveBeenCalledWith(oldLegend)
      expect(observe).toHaveBeenCalledWith(tree.container.querySelector('.legend'))
      await tree.update(createElement(Probe, { label: '图例', expanded: true }))
      expect(latest?.top).toBe(229)
      await tree.update(createElement(Probe, { label: '图例', expanded: false }))
      expect(latest?.top).toBe(106)
    } finally {
      await tree.unmount()
    }
  })
})
