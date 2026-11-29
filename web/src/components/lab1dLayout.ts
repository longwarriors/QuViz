import { useLayoutEffect, useState } from 'react'
import { flushSync } from 'react-dom'

import type { Insets } from './lab1d/model'

/**
 * The 1D stage's drawable area (spec §4.4 "可绘区"): the viewport minus every
 * open chrome box. The stage is full-bleed under glass panels, so an axis
 * drawn at the viewport edge would sit under the control panel; these insets
 * are what the stage passes to `plotRect`.
 *
 * Measured, not assumed: the time pill, the legend and the drawers change
 * size with their content and with the media queries in lab.css, so the
 * boxes are read from the overlay whenever a panel opens or closes, the
 * window resizes, or a ResizeObserver reports a chrome element changed.
 */

/** The four edges and size of a box, as `getBoundingClientRect` reports them. */
export interface Box {
  top: number
  right: number
  bottom: number
  left: number
  width: number
  height: number
}

/**
 * How a chrome element takes room from the stage:
 * `top`/`bottom` take a band; `legend` takes the band of the half it sits in;
 * `controls`/`detail` take a side while they are a rail, the bottom band when
 * they are a full-width drawer or a round button in a bottom corner.
 */
export type ChromeRole = 'top' | 'bottom' | 'legend' | 'controls' | 'detail'

/** The overlay chrome the stage keeps clear of, by selector (the toast and the loading card float over it). */
export const STAGE_CHROME: readonly (readonly [string, ChromeRole])[] = [
  ['header.qv-header', 'top'],
  ['.qv-status-chip', 'top'],
  ['a.qv-embed-open', 'top'],
  ['.qv-time-pill', 'bottom'],
  ['.legend', 'legend'],
  ['.qv-controls', 'controls'],
  ['.qv-controls-fab', 'controls'],
  ['.inspector-panel.is-open', 'detail'],
  ['.qv-detail-toggle', 'detail'],
]

/** Clearance between the plot and a top or bottom band. */
export const BAND_GAP = 8
/** Clearance between the plot and a side rail (spec: 16 + 320 + 16). */
export const SIDE_GAP = 16

export function insetsFromChrome(
  boxes: readonly { role: ChromeRole; box: Box }[],
  viewport: { width: number; height: number },
  edge: number,
): Insets {
  const insets: Insets = { top: edge, right: edge, bottom: edge, left: edge }
  const toTop = (box: Box): void => {
    insets.top = Math.max(insets.top, box.bottom + BAND_GAP)
  }
  const toBottom = (box: Box): void => {
    insets.bottom = Math.max(insets.bottom, viewport.height - box.top + BAND_GAP)
  }
  for (const { role, box } of boxes) {
    if (box.width <= 0 || box.height <= 0) continue
    const lowerHalf = box.top + box.height / 2 >= viewport.height / 2
    const drawer = box.width >= viewport.width / 2 || box.top >= viewport.height / 2
    switch (role) {
      case 'top':
        toTop(box)
        break
      case 'bottom':
        toBottom(box)
        break
      case 'legend':
        if (lowerHalf) toBottom(box)
        else toTop(box)
        break
      case 'controls':
        if (drawer) toBottom(box)
        else insets.left = Math.max(insets.left, box.right + SIDE_GAP)
        break
      case 'detail':
        if (drawer) toBottom(box)
        else insets.right = Math.max(insets.right, viewport.width - box.left + SIDE_GAP)
        break
    }
  }
  return insets
}

const sameInsets = (a: Insets, b: Insets): boolean =>
  a.top === b.top && a.right === b.right && a.bottom === b.bottom && a.left === b.left

/**
 * The stage insets for the overlay element `overlay`, re-measured when
 * `layoutKey` changes (panels opened or closed, a view with another time
 * pill), on window resize, and when any chrome element resizes.
 */
export function useStageInsets(overlay: HTMLElement | null, edge: number, layoutKey: string): Insets {
  const [layout, setLayout] = useState(() => ({
    width: 0,
    insets: { top: edge, right: edge, bottom: edge, left: edge },
  }))
  useLayoutEffect(() => {
    if (overlay === null) return undefined
    const measure = (): void => {
      const boxes = STAGE_CHROME.flatMap(([selector, role]) =>
        Array.from(overlay.querySelectorAll<HTMLElement>(selector), (element) => ({
          role,
          box: element.getBoundingClientRect(),
        })),
      )
      const cssEdge = parseFloat(getComputedStyle(overlay).getPropertyValue('--qv-edge'))
      const width = window.innerWidth
      const next = insetsFromChrome(boxes, { width, height: window.innerHeight }, Number.isFinite(cssEdge) ? cssEdge : edge)
      // A width change can change the grid overlay's availability even if
      // the panel widths (and hence the four insets) are unchanged.
      setLayout((previous) => previous.width === width && sameInsets(previous.insets, next)
        ? previous
        : { width, insets: next })
    }
    measure()
    // Apply native layout notifications before the browser paints the new
    // chrome over the old SVG. This also covers a legend toggled within C,
    // which does not rerender the workbench itself.
    const measureBeforePaint = (): void => flushSync(measure)
    window.addEventListener('resize', measureBeforePaint)
    const observer = typeof ResizeObserver === 'function' ? new ResizeObserver(measureBeforePaint) : null
    const children = new MutationObserver((changes) => {
      for (const change of changes) {
        for (const node of change.removedNodes) if (node instanceof Element) observer?.unobserve(node)
        for (const node of change.addedNodes) if (node instanceof Element) observeChild(node)
      }
      measureBeforePaint()
    })
    function observeChild(element: Element): void {
      observer?.observe(element)
      if (element.matches('.legend')) children.observe(element, { attributes: true, attributeFilter: ['data-expanded'] })
    }
    for (const child of overlay.children) observeChild(child)
    children.observe(overlay, { childList: true })
    return () => {
      window.removeEventListener('resize', measureBeforePaint)
      observer?.disconnect()
      children.disconnect()
    }
  }, [overlay, edge, layoutKey])
  return layout.insets
}
