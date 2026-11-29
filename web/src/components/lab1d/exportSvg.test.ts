/** @vitest-environment jsdom */
import { afterEach, describe, expect, it } from 'vitest'
import { createElement } from 'react'

import { mount } from '../../test/mount'
import { resolveVariables, serializeStageSvg, stageSvgFileName } from './exportSvg'

const STYLE = `
  :root { --qv-paper-bg: #faf8f4; --qv-paper-accent: #1d4e89; --qv-paper-ink: #1a1c22; --qv-alias: var(--qv-paper-accent);
    --qv-font: "Google Sans Flex", sans-serif; }
  svg { font-family: var(--qv-font); }
  .num { fill: none; stroke: var(--qv-paper-accent); stroke-width: 2; }
  .ref { fill: none; stroke: var(--qv-alias); stroke-dasharray: 6 4; }
  .label { fill: var(--qv-paper-ink); font-size: 11px; }
  .gone { stroke: var(--qv-missing); }
  .hidden { display: none; }
`

function stage(): SVGSVGElement {
  const style = document.createElement('style')
  style.textContent = STYLE
  document.head.appendChild(style)
  document.body.innerHTML = `
    <div class="qv-lab1d-stage">
      <svg viewBox="0 0 800 600" width="800" height="600" role="img">
        <path class="num" d="M0,0L10,10"/>
        <path class="ref" d="M0,5L10,5"/>
        <text class="label" x="4" y="12">E = 1.0000 Ha</text>
        <line class="gone" style="stroke: var(--qv-missing)" x1="0" x2="1" y1="0" y2="1"/>
        <g class="hidden"><circle r="2"/></g>
        <rect class="qv-lab1d-hit" data-export-omit="" x="0" y="0" width="10" height="10"/>
      </svg>
    </div>`
  return document.querySelector('svg')!
}

afterEach(() => {
  document.head.innerHTML = ''
  document.body.innerHTML = ''
})

describe('resolveVariables', () => {
  const root = (): CSSStyleDeclaration => {
    stage()
    return getComputedStyle(document.documentElement)
  }

  it('replaces tokens, tokens made of tokens, and falls back when a token is missing', () => {
    const declared = root()
    expect(resolveVariables('var(--qv-paper-accent)', declared)).toBe('#1d4e89')
    expect(resolveVariables('var(--qv-alias)', declared)).toBe('#1d4e89')
    expect(resolveVariables('var(--qv-missing, #123456)', declared)).toBe('#123456')
    expect(resolveVariables('rgb(1, 2, 3)', declared)).toBe('rgb(1, 2, 3)')
  })

  it('gives up (null) on a token nothing defines, a malformed var(, or runaway nesting', () => {
    const declared = root()
    expect(resolveVariables('var(--qv-missing)', declared)).toBeNull()
    expect(resolveVariables('var(oops', declared)).toBeNull()
    expect(resolveVariables('var(--qv-paper-accent)', declared, 9)).toBeNull()
  })
})

describe('serializeStageSvg', () => {
  it('inlines the computed paint of every element and leaves no var(--', () => {
    const out = serializeStageSvg(stage())
    expect(out).not.toContain('var(--')
    expect(out).toMatch(/<path class="num" d="M0,0L10,10" fill="[^"]+"[^>]* stroke="#1d4e89" stroke-width="2"/)
    expect(out).toMatch(/<path class="ref"[^>]*stroke="#1d4e89"[^>]*stroke-dasharray="6 4"/)
    expect(out).toMatch(/<text class="label"[^>]*fill="#1a1c22"[^>]*font-size="11px"/)
    expect(out).not.toMatch(/ style="/)
    for (const path of out.match(/<path [^>]*>/g) ?? []) {
      expect(path).toMatch(/ fill="/)
      expect(path).toMatch(/ stroke="/)
    }
  })

  it('puts a #faf8f4 background first, writes xmlns and the pixel size, keeps hidden things hidden, drops pointer layers', () => {
    const out = serializeStageSvg(stage())
    expect(out.match(/xmlns="http:\/\/www.w3.org\/2000\/svg"/g)).toHaveLength(1)
    expect(new DOMParser().parseFromString(out, 'image/svg+xml').querySelector('parsererror')).toBeNull()
    expect(out).toMatch(/<svg [^>]*width="800" height="600"/)
    expect(out).toMatch(/<svg [^>]*font-family="&quot;Google Sans Flex&quot;,\s?sans-serif"/)
    expect(out).toMatch(/<svg [^>]*><rect width="100%" height="100%" fill="#faf8f4"\/>/)
    expect(out).toMatch(/<g class="hidden"[^>]*display="none"/)
    expect(out).not.toContain('data-export-omit')
    expect(out).not.toContain('qv-lab1d-hit')
  })

  it('keeps the paper, label halo and density gradient when an embed is saved standalone', () => {
    const svg = stage()
    svg.parentElement!.style.backgroundColor = 'rgb(248, 247, 240)'
    const label = svg.querySelector('text')!
    label.style.setProperty('paint-order', 'stroke')
    svg.insertAdjacentHTML('beforeend', `
      <defs><linearGradient id="density">
        <stop offset="0%" stop-color="var(--qv-paper-accent)" stop-opacity="0.18"/>
        <stop offset="100%" stop-color="var(--qv-paper-accent)" stop-opacity="0.02"/>
      </linearGradient></defs>
      <path class="density" fill="url(#density)" d="M0,0L5,10L10,0Z"/>`)
    const saved = new DOMParser().parseFromString(serializeStageSvg(svg), 'image/svg+xml')
    expect(saved.documentElement.firstElementChild?.getAttribute('fill')).toBe('rgb(248, 247, 240)')
    expect(saved.querySelector('text')?.getAttribute('paint-order')).toBe('stroke')
    expect(saved.querySelector('.density')?.getAttribute('fill')).toBe('url(#density)')
    const stops = Array.from(saved.querySelectorAll('#density stop'))
    expect(stops.map(stop => stop.getAttribute('stop-color'))).toEqual(['#1d4e89', '#1d4e89'])
    expect(stops.map(stop => stop.getAttribute('stop-opacity'))).toEqual(['0.18', '0.02'])
  })

  it('replaces the ordinary xmlns attribute on a mounted React SVG with a single XML namespace declaration', async () => {
    const ns = 'http://www.w3.org/2000/svg'
    const tree = await mount(createElement('svg', { xmlns: ns, viewBox: '0 0 800 600' }))
    try {
      const svg = tree.container.querySelector('svg')!
      expect(svg.getAttributeNode('xmlns')?.namespaceURI).toBeNull()
      const output = serializeStageSvg(svg)
      const parsed = new DOMParser().parseFromString(output, 'image/svg+xml')
      expect(parsed.querySelector('parsererror')).toBeNull()
      expect(parsed.documentElement.namespaceURI).toBe(ns)
      expect(output.match(/\sxmlns=/g)).toHaveLength(1)
      expect(svg.getAttributeNode('xmlns')?.namespaceURI).toBeNull()
    } finally {
      await tree.unmount()
    }
  })

  it('keeps per-element fonts, hidden labels and same-document hatch fills in a standalone image', () => {
    const svg = stage()
    const style = document.createElement('style')
    style.textContent = '.label { font-family: serif; visibility: hidden; }'
    svg.appendChild(style)
    const painted = svg.querySelector('path')!
    painted.setAttribute('data-color', 'var(--qv-paper-accent)')
    painted.setAttribute('stroke', 'var(--qv-missing)')
    const hatch = document.createElementNS(svg.namespaceURI, 'rect')
    hatch.setAttribute('id', 'left-wall')
    hatch.setAttribute('fill', 'url(#hatch)')
    svg.appendChild(hatch)
    const saved = new DOMParser().parseFromString(serializeStageSvg(svg), 'image/svg+xml')
    expect(saved.querySelector('style')).toBeNull()
    expect(saved.querySelector('.label')?.getAttribute('font-family')).toBe('serif')
    expect(saved.querySelector('.label')?.getAttribute('visibility')).toBe('hidden')
    expect(saved.querySelector('path')?.getAttribute('data-color')).toBe('#1d4e89')
    expect(saved.getElementById('left-wall')?.getAttribute('fill')).toBe('url(#hatch)')
  })

  it('falls back to paper and the width attribute when neither a token nor a viewBox is there', () => {
    document.body.innerHTML = '<svg width="320" height="200"><path d="M0,0"/></svg>'
    const out = serializeStageSvg(document.querySelector('svg')!)
    expect(out).toMatch(/<svg [^>]*width="320" height="200"/)
    expect(out).toContain('<rect width="100%" height="100%" fill="#faf8f4"/>')
  })

  it('still writes a document without a window to compute styles in', () => {
    const doc = document.implementation.createDocument('http://www.w3.org/2000/svg', 'svg', null)
    const svg = doc.documentElement as unknown as SVGSVGElement
    svg.setAttribute('viewBox', '0 0 10 10')
    svg.setAttribute('stroke', 'var(--unknown)')
    const out = serializeStageSvg(svg)
    expect(out).not.toContain('var(--')
    expect(out).toContain('<rect width="100%" height="100%" fill="#faf8f4"/>')
    expect(out).toMatch(/width="10" height="10"/)
  })
})

describe('stageSvgFileName', () => {
  it('names the file after the experiment and a colon-free ISO time', () => {
    expect(stageSvgFileName('free-packet', new Date('2026-09-26T12:34:56.789Z'))).toBe(
      'quviz-1d-free-packet-2026-09-26T12-34-56.789Z.svg',
    )
  })
})
