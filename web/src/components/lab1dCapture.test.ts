/** @vitest-environment jsdom */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const exporter = vi.hoisted(() => ({ fail: false }))
vi.mock('./lab1d/exportSvg', async (original) => ({
  ...(await original<typeof import('./lab1d/exportSvg')>()),
  serializeStageSvg: (svg: SVGSVGElement) => {
    if (exporter.fail) throw new Error('no computed style')
    return `<svg xmlns="http://www.w3.org/2000/svg" data-from="${svg.getAttribute('data-id') ?? ''}"><rect fill="#faf8f4"/></svg>`
  },
}))

import { captureLab1dStage } from './lab1dCapture'

const NOW = new Date('2026-09-26T12:34:56.789Z')
let clicked: HTMLAnchorElement[] = []

function stage(ready: string, withSvg = true): HTMLElement {
  const root = document.createElement('div')
  root.setAttribute('data-lab1d-stage', '')
  root.setAttribute('data-scene-ready', ready)
  if (withSvg) {
    const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg')
    svg.setAttribute('data-id', 'stage')
    root.appendChild(svg)
  }
  document.body.appendChild(root)
  return root
}

beforeEach(() => {
  clicked = []
  exporter.fail = false
  vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(function (this: HTMLAnchorElement) {
    clicked.push(this)
  })
})

afterEach(() => {
  vi.restoreAllMocks()
  document.body.replaceChildren()
})

describe('captureLab1dStage', () => {
  it('saves the ready stage as an SVG data link', () => {
    stage('/api/one-d/evolution?exp=barrier&height=1&energy=0.5&width=2')
    expect(captureLab1dStage('barrier', document, NOW)).toBe(true)
    expect(clicked).toHaveLength(1)
    expect(clicked[0].download).toBe('quviz-1d-barrier-2026-09-26T12-34-56.789Z.svg')
    expect(clicked[0].href.startsWith('data:image/svg+xml;charset=utf-8,')).toBe(true)
    expect(decodeURIComponent(clicked[0].href.slice('data:image/svg+xml;charset=utf-8,'.length))).toContain(
      'data-from="stage"',
    )
  })

  it('saves nothing before the stage is ready, without an experiment, without a stage or when serialising fails', () => {
    stage('')
    expect(captureLab1dStage('barrier', document, NOW)).toBe(false)
    document.body.replaceChildren()
    stage('k', false)
    expect(captureLab1dStage('barrier', document, NOW)).toBe(false)
    document.body.replaceChildren()
    expect(captureLab1dStage('barrier', document, NOW)).toBe(false)
    stage('k')
    expect(captureLab1dStage(null, document, NOW)).toBe(false)
    exporter.fail = true
    expect(captureLab1dStage('barrier', document, NOW)).toBe(false)
    expect(clicked).toHaveLength(0)
  })

  it('uses the document and the current time by default', () => {
    stage('k')
    expect(captureLab1dStage('ring')).toBe(true)
    expect(clicked[0].download).toMatch(/^quviz-1d-ring-[^:]*\.svg$/)
  })
})
