import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'

import {
  barrierModel,
  freePacketModel,
  infiniteWellModel,
  oscillatorModel,
  ringModel,
  ringPacketModel,
  STAGE_VIEWPORTS,
} from '../../test/lab1dFixtures'
import { headlinesFor, plotRect, type Lab1dModel, type Rect } from './model'
import {
  axisFrame,
  chipLabel,
  insideRect,
  layoutStage,
  overlayReason,
  textWidth,
  truncateText,
  warningContent,
  wrapText,
} from './stageLayout'
import { WarningStrip } from './WarningStrip'

const MODELS: readonly (() => Lab1dModel)[] = [
  infiniteWellModel,
  oscillatorModel,
  ringModel,
  freePacketModel,
  barrierModel,
  ringPacketModel,
]

/** Markup with the three entities React escapes turned back into characters. */
const unescape = (markup: string): string =>
  markup.replaceAll('&gt;', '>').replaceAll('&lt;', '<').replaceAll('&amp;', '&')

const overlap = (a: Rect, b: Rect): boolean =>
  Math.min(a.x + a.width, b.x + b.width) > Math.max(a.x, b.x) + 0.01 &&
  Math.min(a.y + a.height, b.y + b.height) > Math.max(a.y, b.y) + 0.01

describe('text measurement', () => {
  it('counts CJK and ⚠ as a full em and everything else as 0.62 em', () => {
    expect(textWidth('盒壁', 12)).toBe(24)
    expect(textWidth('⚠', 10)).toBe(10)
    expect(textWidth('ab', 10)).toBeCloseTo(12.4, 12)
    expect(textWidth('', 12)).toBe(0)
  })

  it('cuts with an ellipsis only when the text does not fit', () => {
    expect(truncateText('盒壁带概率', 60, 12)).toBe('盒壁带概率')
    expect(truncateText('盒壁带概率', 40, 12)).toBe('盒壁…')
    expect(truncateText('盒壁带概率', 5, 12)).toBe('')
  })

  it('wraps at any character and marks left-over text on the last line', () => {
    expect(wrapText('一二三四五六', 36, 12, 3)).toEqual(['一二三', '四五六'])
    expect(wrapText('一二三四五六七', 36, 12, 2)).toEqual(['一二三', '四五…'])
    expect(wrapText('一二三', 36, 12, 0)).toEqual([])
    expect(wrapText('', 36, 12, 2)).toEqual([])
  })
})

describe('warningContent', () => {
  it('takes the first warning and the deliberate-demo note verbatim and counts the rest', () => {
    const packet = freePacketModel()
    expect(warningContent(packet)).toEqual({
      first: packet.warnings[0].text,
      note: '故意演示：粗网格让波包走慢，盒子太小让波包撞墙。',
      more: 1,
      full: [...packet.warnings.map((warning) => warning.text), packet.deliberateDemo!.note].join('\n'),
    })
    expect(warningContent(barrierModel())).toBeNull()
    expect(warningContent({ ...barrierModel(), deliberateDemo: { warningIds: [], note: '只有说明' } })).toMatchObject({
      first: null,
      note: '只有说明',
      more: 0,
    })
  })
})

describe('layoutStage keeps the strip, the chips and the body inside plotRect', () => {
  for (const viewport of STAGE_VIEWPORTS) {
    it(`at ${viewport.name}`, () => {
      const plot = plotRect(viewport.width, viewport.height, viewport.insets)
      for (const build of MODELS) {
        const model = build()
        for (const view of Object.keys(model.headlineIds)) {
          const headlines = headlinesFor(model, view, 3, 60)
          const layout = layoutStage(model, plot, headlines)
          const boxes = [
            ...(layout.warning === null ? [] : [layout.warning.box]),
            ...layout.headlines.map((chip) => chip.box),
            layout.body,
            axisFrame(layout.body, true),
          ]
          for (const box of boxes) expect(insideRect(box, plot), `${model.title} ${view}`).toBe(true)
          for (const [index, chip] of layout.headlines.entries()) {
            if (layout.warning !== null) expect(overlap(chip.box, layout.warning.box)).toBe(false)
            for (const other of layout.headlines.slice(index + 1)) expect(overlap(chip.box, other.box)).toBe(false)
            expect(chip.box.y + chip.box.height).toBeLessThanOrEqual(layout.body.y)
          }
          if (viewport.roomy) {
            expect(layout.headlines).toHaveLength(headlines.length)
            expect(layout.body.height).toBeGreaterThanOrEqual(80)
          }
          if (warningContent(model) !== null && viewport.roomy) expect(layout.warning).not.toBeNull()
        }
      }
    })
  }

  it('draws the view alone in a plot too small to furnish', () => {
    const model = freePacketModel()
    const plot = { x: 10, y: 10, width: 30, height: 200 }
    expect(layoutStage(model, plot, headlinesFor(model, 'density', 0, 0))).toEqual({
      plot,
      warning: null,
      headlines: [],
      body: plot,
    })
  })

  it('wraps a narrow chip without losing or splitting its value, reference, units or run qualifier', () => {
    const model = freePacketModel()
    const plot = { x: 0, y: 0, width: 120, height: 400 }
    const end = { ...model.runMetrics[0], label: '⟨x⟩', value: 33.0414, unit: 'bohr', referenceKind: '解析解', reference: 38 }
    const [chip] = layoutStage(model, plot, [end]).headlines
    expect(chip.box.width).toBe(120)
    expect(chip.lines.join('')).toBe(chipLabel(model, end))
    expect(chip.lines.join('|')).toMatch(/33\.0414.*38\.0000.*12\.00/)
    expect(chip.lines.length).toBeGreaterThan(1)
  })

  it('gives the axes their margins and never a negative frame', () => {
    expect(axisFrame({ x: 0, y: 0, width: 400, height: 300 }, true)).toEqual({ x: 46, y: 16, width: 308, height: 250 })
    expect(axisFrame({ x: 0, y: 0, width: 400, height: 300 }, false)).toEqual({ x: 46, y: 16, width: 342, height: 250 })
    expect(axisFrame({ x: 0, y: 0, width: 20, height: 20 }, true)).toEqual({ x: 20, y: 16, width: 0, height: 0 })
  })
})

describe('WarningStrip', () => {
  it('shows the first warning and the demo note, and keeps every text whole in its title', () => {
    const model = freePacketModel()
    const plot = plotRect(686, 429, { top: 106, right: 12, bottom: 80, left: 12 })
    const layout = layoutStage(model, plot, [])
    expect(layout.warning!.lines.length).toBeLessThanOrEqual(2)
    // Inside an <svg>, as on the stage: outside one, React 19 hoists <title> to the document head.
    const markup = unescape(
      renderToStaticMarkup(createElement('svg', null, createElement(WarningStrip, { layout: layout.warning }))),
    )
    expect(markup).toContain(
      `<g class="qv-lab1d-warning" data-lab1d-warning="" data-box="warning"><title>${model.warnings[0].text}\n${model.warnings[1].text}\n${model.deliberateDemo!.note}</title>`,
    )
    const shown = markup.replace(/<title>[\s\S]*?<\/title>/, '').replace(/<[^>]+>/g, '')
    expect(shown).toContain(`⚠ ${model.warnings[0].text}`)
    expect(shown).toContain(model.deliberateDemo!.note)
    expect(shown).toContain('另有 1 条（见可信度卡片）')
    expect(markup).not.toMatch(/NaN|Infinity/)
  })

  it('renders nothing without warnings', () => {
    expect(renderToStaticMarkup(createElement(WarningStrip, { layout: null }))).toBe('')
  })
})

describe('overlayReason', () => {
  it('refuses the grid overlay when display nodes would be closer than 4 px on screen', () => {
    // 401 display nodes across a 662 − 92 = 570 px frame: 1.4 px apart.
    expect(overlayReason(freePacketModel(), 'grid', 0, 662)).toBe('网格点过密：屏幕上相邻格点约 1.4 px，不足 4 px')
    expect(overlayReason(infiniteWellModel(), 'grid', 0, 662)).toBeNull()
  })

  it('refuses Re/Im when a wavelength has fewer than 6 display points, and allows them otherwise', () => {
    // k = 4 on Δx = 0.2: 2π / 0.8 = 7.85 points per wavelength.
    expect(overlayReason(freePacketModel(), 're', 0, 800)).toBeNull()
    const coarse = freePacketModel()
    const x = coarse.x
    const fast = {
      ...coarse,
      psiReal: coarse.psiReal.map((row) => row.map((value, at) => Math.hypot(value, coarse.psiImag[0][at]) * Math.cos(8 * x[at]))),
      psiImag: coarse.psiImag.map((row) => row.map((value, at) => Math.hypot(coarse.psiReal[0][at], value) * Math.sin(8 * x[at]))),
    }
    expect(overlayReason(fast, 'im', 0, 800)).toBe('每个波长只有约 3.9 个显示点（少于 6 个），实部与虚部画出来会失真')
    expect(overlayReason(infiniteWellModel(), 're', 0, 800)).toBeNull()
    expect(overlayReason(freePacketModel(), 'ref', 0, 800)).toBeNull()
  })
})
