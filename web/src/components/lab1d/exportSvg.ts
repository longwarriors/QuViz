/**
 * 「保存图像」 for the 1D stage (spec §4.4): the stage is styled by lab.css
 * classes over var(--qv-*) tokens, so a bare copy of its svg would lose every
 * colour, render filled black blobs for lines and sit on no background. This
 * writes the computed paint of every element onto the element itself.
 */

/** Presentation properties copied from the computed style onto each element. */
const PAINT = [
  'fill',
  'fill-opacity',
  'stroke',
  'stroke-width',
  'stroke-dasharray',
  'stroke-opacity',
  'stroke-linecap',
  'stroke-linejoin',
  'paint-order',
  'filter',
  'opacity',
  'color',
  'font-family',
  'font-size',
  'font-weight',
  'font-style',
  'font-variant-numeric',
  'stop-color',
  'stop-opacity',
] as const

const SVG_NS = 'http://www.w3.org/2000/svg'

/** The stage background in the standalone document. */
const PAPER_BACKGROUND = '#faf8f4'

/**
 * `value` with every var(--name[, fallback]) replaced by the root's custom
 * property (recursively, for tokens defined through other tokens), or by the
 * fallback; null when some variable resolves to nothing.
 */
export function resolveVariables(value: string, root: CSSStyleDeclaration, depth = 0): string | null {
  if (!value.includes('var(')) return value
  if (depth > 8) return null
  const match = /var\(\s*(--[\w-]+)\s*(?:,\s*([^()]*(?:\([^()]*\))?[^()]*))?\)/.exec(value)
  if (match === null) return null
  const declared = root.getPropertyValue(match[1]).trim()
  const replacement = declared !== '' ? declared : (match[2]?.trim() ?? '')
  if (replacement === '') return null
  return resolveVariables(value.replace(match[0], replacement), root, depth + 1)
}

/** `quviz-1d-<exp>-<ISO time>.svg`, with ':' replaced (Windows refuses it in file names). */
export function stageSvgFileName(experimentId: string, now: Date = new Date()): string {
  return `quviz-1d-${experimentId}-${now.toISOString().replaceAll(':', '-')}.svg`
}

/**
 * A standalone SVG document of the stage: every visible element carries its
 * computed paint and font as attributes (no var(--…) survives), pointer-only
 * layers (`[data-export-omit]`) are dropped, the paper background rect is
 * the first child, and the root has xmlns and pixel width / height.
 */
export function serializeStageSvg(svg: SVGSVGElement): string {
  const clone = svg.cloneNode(true) as SVGSVGElement
  const view = svg.ownerDocument.defaultView
  const originals = [svg, ...svg.querySelectorAll('*')]
  const copies = [clone, ...clone.querySelectorAll('*')]
  const root = view?.getComputedStyle(svg.ownerDocument.documentElement)
  originals.forEach((element, index) => {
    const copy = copies[index]
    if (view && root) {
      const style = view.getComputedStyle(element)
      for (const property of PAINT) {
        // Keep fragment references to paint servers (the stage's physical-wall hatching)
        // local to the saved document, even when computed style absolutizes the URL.
        if (element.getAttribute(property)?.startsWith('url(#')) continue
        const raw = style.getPropertyValue(property).trim()
        if (!raw) continue
        const value = resolveVariables(raw, style) ?? resolveVariables(raw, root)
        if (value) copy.setAttribute(property, value)
      }
      if (style.getPropertyValue('display') === 'none') copy.setAttribute('display', 'none')
      if (style.getPropertyValue('visibility') === 'hidden') copy.setAttribute('visibility', 'hidden')
    }
    // Presentation attributes may themselves contain tokens, even in a detached document.
    for (const attr of Array.from(copy.attributes)) {
      if (!attr.value.includes('var(')) continue
      const resolved = root && resolveVariables(attr.value, root)
      if (resolved && attr.name !== 'style') copy.setAttribute(attr.name, resolved)
      else copy.removeAttribute(attr.name)
    }
  })
  for (const element of clone.querySelectorAll('[data-export-omit], style')) element.remove()
  const viewBox = svg.viewBox.baseVal
  const width = viewBox !== null && viewBox.width > 0 ? viewBox.width : Number(svg.getAttribute('width') ?? 0)
  const height = viewBox !== null && viewBox.height > 0 ? viewBox.height : Number(svg.getAttribute('height') ?? 0)
  // React sets xmlns as an ordinary attribute. Replace it with a namespace declaration
  // so XMLSerializer emits exactly one xmlns on the standalone SVG.
  clone.removeAttribute('xmlns')
  clone.setAttributeNS('http://www.w3.org/2000/xmlns/', 'xmlns', SVG_NS)
  clone.setAttribute('width', String(width))
  clone.setAttribute('height', String(height))
  const background = svg.ownerDocument.createElementNS(SVG_NS, 'rect')
  background.setAttribute('width', '100%')
  background.setAttribute('height', '100%')
  const stage = svg.closest('.qv-lab1d-stage') ?? svg
  const paper = view?.getComputedStyle(stage).backgroundColor
  const fallback = root?.getPropertyValue('--qv-paper-bg').trim() || PAPER_BACKGROUND
  background.setAttribute('fill', paper && paper !== 'transparent' && paper !== 'rgba(0, 0, 0, 0)' ? paper : fallback)
  clone.insertBefore(background, clone.firstChild)
  return new XMLSerializer().serializeToString(clone)
}
