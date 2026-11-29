/**
 * Where the stage puts its furniture inside the drawable rectangle: the
 * warning strip on top, the ≤ 3 headline chips under it, and the body (the
 * view with its own axes) below. Pure arithmetic over an upper-bound text
 * width, so the geometry tests can prove every box stays inside plotRect at
 * every spec §7 viewport without a layout engine.
 */
import { headlineQualifier, headlineText, pointsPerWavelength, type Lab1dModel, type MetricModel, type Rect } from './model'

export const STAGE_FONT_SIZE = 12
export const LINE_HEIGHT = 16
export const CHIP_HEIGHT = 22
export const CHIP_GAP = 6
export const PAD = 8
const ANNOTATION_ROW = 15
const ANNOTATION_FONT = 10
/** Room the body's own axes take inside it: tick labels, titles, the right energy axis. */
export const AXIS_MARGIN = { top: 16, right: 46, bottom: 34, left: 46, rightBare: 12 } as const

/** Below this the stage draws the view alone: no strip, no chips. */
const MIN_FURNISHED = { width: 40, height: 24 } as const

/** CJK, full-width forms and symbols such as ⚠ take a full em; everything else ≤ 0.62 em. */
function isWide(codePoint: number): boolean {
  return (
    (codePoint >= 0x1100 && codePoint <= 0x115f) ||
    (codePoint >= 0x2600 && codePoint <= 0x27bf) ||
    (codePoint >= 0x2e80 && codePoint <= 0xa4cf) ||
    (codePoint >= 0xac00 && codePoint <= 0xd7a3) ||
    (codePoint >= 0xf900 && codePoint <= 0xfaff) ||
    (codePoint >= 0xfe30 && codePoint <= 0xfe4f) ||
    (codePoint >= 0xff00 && codePoint <= 0xff60) ||
    (codePoint >= 0xffe0 && codePoint <= 0xffe6)
  )
}

/** An upper bound on the rendered width of `text` at `fontSize` px. */
export function textWidth(text: string, fontSize: number): number {
  let ems = 0
  for (const character of text) ems += isWide(character.codePointAt(0)!) ? 1 : 0.62
  return ems * fontSize
}

/** `text` cut to fit `maxWidth`, ending in "…" when anything was cut. */
export function truncateText(text: string, maxWidth: number, fontSize: number): string {
  if (textWidth(text, fontSize) <= maxWidth) return text
  const characters = Array.from(text)
  while (characters.length > 0 && textWidth(`${characters.join('')}…`, fontSize) > maxWidth) characters.pop()
  return characters.length === 0 ? '' : `${characters.join('')}…`
}

/**
 * Greedy wrap at any character (the lab's text is mostly CJK) into at most
 * `maxLines` lines; the last line ends in "…" when text was left over.
 */
export function wrapText(text: string, maxWidth: number, fontSize: number, maxLines: number): string[] {
  if (maxLines <= 0 || maxWidth <= 0 || text === '') return []
  const lines: string[] = []
  let current = ''
  for (const character of text) {
    if (current !== '' && textWidth(current + character, fontSize) > maxWidth) {
      lines.push(current)
      current = ''
    }
    current += character
  }
  lines.push(current)
  if (lines.length <= maxLines) return lines
  const kept = lines.slice(0, maxLines)
  kept[maxLines - 1] = truncateText(`${kept[maxLines - 1]}${lines[maxLines]}`, maxWidth, fontSize)
  return kept
}

export interface WarningContent {
  /** The first warning verbatim, or null. */
  first: string | null
  /** The deliberate-demo note verbatim, or null. */
  note: string | null
  /** How many further warnings the trust card lists. */
  more: number
  /** Every warning and the note, verbatim, for the strip's <title>. */
  full: string
}

/** What the warning strip says (spec §4.4): ⚠ + the first warning, the demo note, "另有 n 条". */
export function warningContent(model: Lab1dModel): WarningContent | null {
  const first = model.warnings[0]?.text ?? null
  const note = model.deliberateDemo?.note ?? null
  if (first === null && note === null) return null
  const full = [...model.warnings.map((warning) => warning.text), ...(note === null ? [] : [note])].join('\n')
  return { first, note, more: Math.max(0, model.warnings.length - 1), full }
}

export interface WarningLayout {
  box: Rect
  lines: readonly string[]
  full: string
}

export interface HeadlineLayout {
  metric: MetricModel
  lines: readonly string[]
  box: Rect
}

export interface StageLayout {
  plot: Rect
  warning: WarningLayout | null
  headlines: readonly HeadlineLayout[]
  /** Where the view draws, its own axes included. */
  body: Rect
}

function layoutWarning(content: WarningContent, plot: Rect): WarningLayout | null {
  const width = plot.width - 2 * PAD
  const budget = Math.min(2, Math.floor((plot.height / 2 - 6) / LINE_HEIGHT))
  const summary = [content.first, content.note, content.more > 0 ? `另有 ${content.more} 条（见可信度卡片）` : null]
    .filter(Boolean).join(' · ')
  const lines = wrapText(`⚠ ${summary}`, width, STAGE_FONT_SIZE, budget)
  if (lines.length === 0) return null
  return {
    box: { x: plot.x, y: plot.y, width: Math.min(plot.width, Math.max(...lines.map(line => textWidth(line, STAGE_FONT_SIZE))) + 2 * PAD), height: lines.length * LINE_HEIGHT + 6 },
    lines,
    full: content.full,
  }
}

/** The chip label: headline text, plus the run qualifier when there is one. */
export function chipLabel(model: Lab1dModel, metric: MetricModel): string {
  const qualifier = headlineQualifier(model, metric)
  const text = headlineText(metric)
  return qualifier === null ? text : `${text} · ${qualifier}`
}

/** Allow breaks in Chinese prose while keeping a printed number and its exponent together. */
function headlineLines(label: string, width: number): string[] {
  if (textWidth(label, STAGE_FONT_SIZE) <= width) return [label]
  const lines: string[] = []
  let current = ''
  for (const token of label.match(/[+−-]?\d+(?:\.\d+)?(?:e[+-]?\d+)?|[^\d]/giu) ?? []) {
    if (current && textWidth(current + token, STAGE_FONT_SIZE) > width) {
      lines.push(current)
      current = ''
    }
    current += token
  }
  lines.push(current)
  return lines
}

/**
 * Lay out the strip, the chips and the body inside `plot`. The strip takes
 * at most half the height; chips flow left to right and wrap; a chip that
 * would push the body below the plot is dropped (only in a transient, tiny
 * plot such as a phone with a drawer open).
 */
export function layoutStage(model: Lab1dModel, plot: Rect, headlines: readonly MetricModel[]): StageLayout {
  if (plot.width < MIN_FURNISHED.width || plot.height < MIN_FURNISHED.height) {
    return { plot, warning: null, headlines: [], body: plot }
  }
  const bottom = plot.y + plot.height
  // Embeds have to fit the strip, three chips and a full set of axes in a single card.
  const gap = plot.height <= 280 ? 2 : CHIP_GAP
  const content = warningContent(model)
  const warning = content === null ? null : layoutWarning(content, plot)
  let top = warning === null ? plot.y : warning.box.y + warning.box.height + gap
  const chips: HeadlineLayout[] = []
  let x = plot.x
  let rowTop = top
  let rowHeight = 0
  for (const metric of headlines) {
    const full = chipLabel(model, metric)
    const width = Math.min(textWidth(full, STAGE_FONT_SIZE) + 2 * PAD, plot.width)
    if (x > plot.x && x + width > plot.x + plot.width) {
      x = plot.x
      rowTop += rowHeight + gap
      rowHeight = 0
    }
    const lines = headlineLines(full, plot.width - 2 * PAD)
    const height = CHIP_HEIGHT + (lines.length - 1) * LINE_HEIGHT
    if (rowTop + height > bottom) break
    chips.push({
      metric,
      lines,
      box: { x, y: rowTop, width, height },
    })
    x += width + gap
    rowHeight = Math.max(rowHeight, height)
  }
  if (chips.length > 0) top = rowTop + rowHeight + gap
  return {
    plot,
    warning,
    headlines: chips,
    body: { x: plot.x, y: Math.min(top, bottom), width: plot.width, height: Math.max(0, bottom - top) },
  }
}

/** The data rectangle inside a body once its axes have their margins. */
export function axisFrame(body: Rect, rightAxis: boolean): Rect {
  const left = Math.min(body.width, AXIS_MARGIN.left)
  const right = rightAxis ? AXIS_MARGIN.right : AXIS_MARGIN.rightBare
  return {
    x: body.x + left,
    y: body.y + Math.min(body.height, AXIS_MARGIN.top),
    width: Math.max(0, body.width - left - right),
    height: Math.max(0, body.height - AXIS_MARGIN.top - AXIS_MARGIN.bottom),
  }
}

/** Flow short captions across the margin above the traces. In a shallow embed
 * the caption budget is at most half the data area; the title retains every line. */
export function annotationLayout(frame: Rect, captions: readonly string[]) {
  const labels: { text: string; x: number; y: number }[] = []
  const rows = Math.floor(frame.height / (2 * ANNOTATION_ROW))
  let row = 0
  let offset = 0
  for (const caption of captions) {
    const text = truncateText(caption, frame.width, ANNOTATION_FONT)
    const width = textWidth(text, ANNOTATION_FONT)
    if (offset > 0 && offset + width > frame.width) {
      row++
      offset = 0
    }
    if (row >= rows) break
    labels.push({ text, x: frame.x + offset, y: frame.y + ANNOTATION_FONT + row * ANNOTATION_ROW })
    offset += width + 16
  }
  const height = Math.min(rows, row + 1) * ANNOTATION_ROW
  return { labels, captions, plot: { ...frame, y: frame.y + height, height: frame.height - height } }
}

/** True when `inner` lies inside `outer` (to a hundredth of a pixel). */
export function insideRect(inner: Rect, outer: Rect): boolean {
  const slack = 0.01
  return (
    inner.x >= outer.x - slack &&
    inner.y >= outer.y - slack &&
    inner.x + inner.width <= outer.x + outer.width + slack &&
    inner.y + inner.height <= outer.y + outer.height + slack
  )
}

/** The `grid` overlay needs this many pixels between neighbouring display nodes (spec §4.4). */
export const GRID_MIN_SPACING_PX = 4
/** Re ψ / Im ψ need this many display points per wavelength (spec §4.4). */
export const MIN_POINTS_PER_WAVELENGTH = 6

/** The shortest gap includes the last, possibly shortened display stride at a box wall. */
export function gridSpacing(positions: readonly number[], toPixel: (x: number) => number): number {
  let closest = Infinity
  for (let i = 1; i < positions.length; i++) {
    closest = Math.min(closest, Math.abs(toPixel(positions[i]) - toPixel(positions[i - 1])))
  }
  return positions.length < 2 ? 0 : closest
}

/**
 * Why an overlay cannot be offered on a plot `plotWidth` px wide, or null
 * when it can. The shell passes this as OverlayOption.reason, so the control
 * says the same thing the stage would otherwise have to hide.
 */
export function overlayReason(model: Lab1dModel, overlay: string, frame: number, plotWidth: number): string | null {
  if (overlay === 'grid') {
    const rightAxis = model.kind === 'evolution' || model.levels.some((entry) => entry.psiImag !== null)
    const width = Math.max(0, plotWidth - AXIS_MARGIN.left - (rightAxis ? AXIS_MARGIN.right : AXIS_MARGIN.rightBare))
    const positions = model.x
    const span = positions[positions.length - 1] - positions[0]
      + (model.walls.right === 'periodic' ? positions[1] - positions[0] : 0)
    const spacing = gridSpacing(positions, (position) => width * (position - positions[0]) / span)
    return spacing < GRID_MIN_SPACING_PX
      ? `网格点过密：屏幕上相邻格点约 ${spacing.toFixed(1)} px，不足 ${GRID_MIN_SPACING_PX} px`
      : null
  }
  if ((overlay === 're' || overlay === 'im') && model.kind === 'evolution') {
    const points = pointsPerWavelength(model, frame)
    return points < MIN_POINTS_PER_WAVELENGTH
      ? `每个波长只有约 ${points.toFixed(1)} 个显示点（少于 ${MIN_POINTS_PER_WAVELENGTH} 个），实部与虚部画出来会失真`
      : null
  }
  return null
}
