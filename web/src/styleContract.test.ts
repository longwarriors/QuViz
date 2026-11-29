import { createHash } from 'node:crypto'
import { existsSync, readFileSync } from 'node:fs'

import { describe, expect, it } from 'vitest'

const read = (relative: string): string =>
  readFileSync(new URL(relative, import.meta.url), 'utf-8')

/**
 * lab.css with comments stripped, so prose (e.g. the file-level header
 * comment) can never satisfy or defeat a regex assertion below. Every
 * lab.css-matching assertion in this file reads through this helper.
 */
const labCss = (): string => read('./lab.css').replace(/\/\*[\s\S]*?\*\//g, '')

/**
 * Spec §4.4's token table, transcribed once. lab.css is the only place these
 * values are written; this list is the review copy the design is held to.
 */
const SPEC_TOKENS: Readonly<Record<string, string>> = {
  '--qv-bg': '#0e0f11',
  '--qv-glass': 'rgba(16, 18, 22, 0.78)',
  '--qv-glass-strong': 'rgba(20, 22, 27, 0.92)',
  '--qv-border': 'rgba(255, 255, 255, 0.11)',
  '--qv-border-strong': 'rgba(255, 255, 255, 0.24)',
  '--qv-glow': '0 10px 30px rgba(0, 0, 0, 0.36)',
  '--qv-blur': 'blur(18px)',
  '--qv-radius-panel': '16px',
  '--qv-radius-pill': '100px',
  '--qv-radius-tag': '4px',
  '--qv-text': '#f5f5f7',
  '--qv-text-2': 'rgba(245, 245, 247, 0.68)',
  '--qv-text-3': 'rgba(245, 245, 247, 0.44)',
  '--qv-band': 'rgba(255, 255, 255, 0.045)',
  '--qv-accent': '#7aa7e8',
  '--qv-accent-strong': '#1e4b82',
  '--qv-ok': '#7ec495',
  '--qv-warn': '#e8bc5e',
  '--qv-danger': '#e57c73',
  '--qv-font': '"Google Sans Flex", system-ui, "PingFang SC", "Microsoft YaHei", "Noto Sans CJK SC", sans-serif',
  '--qv-paper-bg': '#faf8f4',
  '--qv-paper-surface': 'rgba(255, 254, 251, 0.94)',
  '--qv-paper-surface-solid': '#fffefb',
  '--qv-paper-band': '#f2eee6',
  '--qv-paper-border': 'rgba(26, 28, 34, 0.12)',
  '--qv-paper-border-strong': 'rgba(26, 28, 34, 0.24)',
  '--qv-paper-shadow': '0 6px 24px rgba(24, 22, 18, 0.07), 0 1px 2px rgba(24, 22, 18, 0.04)',
  '--qv-paper-ink': '#1a1c22',
  '--qv-paper-ink-2': '#525763',
  '--qv-paper-ink-3': '#838996',
  '--qv-paper-accent': '#1d4e89',
  '--qv-paper-accent-soft': 'rgba(29, 78, 137, 0.10)',
  '--qv-paper-ok': '#2d6a4f',
  '--qv-paper-warn': '#9a5b13',
  '--qv-paper-danger': '#a63a3a',
  '--qv-font-editorial': '"Iowan Old Style", "Palatino Linotype", "Book Antiqua", "Songti SC", "Noto Serif CJK SC", "Source Han Serif SC", Georgia, serif',
}

/** The declarations of the FIRST `:root` block (media-query overrides come later). */
export function declaredTokens(css: string): Map<string, string> {
  const root = /:root\s*\{([^}]*)\}/.exec(css)
  if (root === null) throw new Error('lab.css has no :root block')
  return new Map(
    [...root[1].matchAll(/(--qv-[a-z0-9-]+)\s*:\s*([^;]+);/g)].map((match) => [
      match[1],
      match[2].trim(),
    ]),
  )
}

describe('lab.css design tokens', () => {
  it('declares every spec token with the spec value', () => {
    const tokens = declaredTokens(labCss())
    for (const [name, value] of Object.entries(SPEC_TOKENS)) {
      expect(tokens.get(name), name).toBe(value)
    }
  })

  it('sets tabular numerals on the root, so readouts do not jitter', () => {
    expect(labCss()).toMatch(/:root\s*\{[^}]*font-variant-numeric:\s*tabular-nums/)
  })

  it('draws one visible focus ring in the accent colour', () => {
    expect(labCss()).toMatch(/:focus-visible\s*\{[^}]*outline:\s*2px solid var\(--qv-accent\)/)
  })

  it('honours prefers-reduced-motion for every transition and animation', () => {
    expect(labCss()).toMatch(
      /@media \(prefers-reduced-motion: reduce\)\s*\{[^@]*animation-duration:\s*0\.01ms !important/,
    )
  })

  it('lets clicks through the loading card, over the rule that makes chrome clickable', () => {
    // `.qv-overlay [data-chrome]` (0,2,0) outranks a bare `.loading-overlay`
    // (0,1,0), so without an equally specific, later rule the card swallowed
    // clicks -- including on the WebGL notice's only way out.
    const css = labCss()
    const chrome = css.indexOf('.qv-overlay [data-chrome] { pointer-events: auto; }')
    const card = /\.qv-overlay \.loading-overlay\s*\{\s*pointer-events:\s*none;\s*\}/.exec(css)
    expect(chrome).toBeGreaterThanOrEqual(0)
    expect(card).not.toBeNull()
    expect(card!.index).toBeGreaterThan(chrome)
  })

  it('never re-shows a descendant of hidden chrome', () => {
    // e2e/slice.spec.ts hides [data-chrome] with inline visibility:hidden;
    // an explicit visibility:visible below it would leak into a screenshot.
    // Comments are stripped first so the file's own prose warning about this
    // rule (which necessarily contains the phrase) cannot trip the check.
    expect(labCss()).not.toMatch(/visibility:\s*visible/)
  })

  it('keeps the hidden attribute hiding elements that carry a display rule', () => {
    // The user-agent `[hidden] { display: none }` loses to any author display
    // rule, so a folded `.qv-group-body` (display: grid) stayed on screen while
    // its header announced aria-expanded="false". jsdom computes no stylesheet,
    // so the component specs that assert `hidden` cannot see this; the global
    // override is what makes every `hidden={...}` in the lab actually hide.
    expect(labCss()).toMatch(/(?:^|\})\s*\[hidden\]\s*\{\s*display:\s*none\s*!important;?\s*\}/)
  })

  it('writes the glass blur once, unprefixed, so the production CSS keeps it', () => {
    // Vite's CSS minifier folds a hand-written `backdrop-filter` +
    // `-webkit-backdrop-filter` pair into the prefixed declaration alone, and
    // Chromium ignores that one: the built lab computed `backdrop-filter: none`
    // on every glass panel while the dev server (unminified) blurred them.
    // Written once, unprefixed, the minifier emits the prefix itself and keeps
    // the standard property (as it already did for the phone status chip).
    const css = labCss()
    expect(css).not.toMatch(/-webkit-backdrop-filter/)
    const blurRules = [...css.matchAll(/([^{}]+)\{[^{}]*?backdrop-filter:\s*var\(--qv-blur\)/g)]
    expect(blurRules).toHaveLength(1)
    const selectors = blurRules[0][1].split(',').map((selector) => selector.trim())
    expect(selectors).toEqual(expect.arrayContaining(['.qv-glass', '.qv-glass-strong', '.qv-header', '.qv-status-chip']))
    expect(mediaBlocks(css, '@media (width > 820px)')).toMatch(/\.qv-status-chip\s*\{\s*backdrop-filter:\s*none;/)
  })

  it('paints the page with the scene background, so the canvas has no seam', async () => {
    const { SCENE_BACKGROUND } = await import('./scene/fog')
    expect(declaredTokens(read('./lab.css')).get('--qv-bg')).toBe(SCENE_BACKGROUND)
  })

  it('keeps styles.css to the byte-checked data colours, with the old visual system gone', () => {
    const data = read('./styles.css')
    expect(data).not.toMatch(/:root|\.app-shell|\.workspace|\.topbar|\.viewport-copy|font-family/)
    for (const selector of ['.phase-wheel', '.phase-dot.red', '.phase-dot.cyan', '.diverging-ramp', '.density-ramp', '.speed-ramp']) {
      expect(data).toContain(selector)
    }
    expect(existsSync(new URL('./quantum-observatory.css', import.meta.url))).toBe(false)
    expect(read('./main.tsx')).not.toContain('quantum-observatory')
  })
})

describe('legend placement does not collide with other chrome', () => {
  it('gates the compact embed legend to >=821px, so it cannot stretch full-height at mobile widths', () => {
    // Unconditional, the embed rule's higher specificity beat the <=820px
    // mobile rule's `bottom: auto` on `right`/`bottom`/`width` but left `top`
    // untouched, so the mobile rule's `top: calc(...)` still applied: a
    // fixed-position box with both `top` and `bottom` set and `height: auto`
    // stretches to fill the gap between them. Gating this rule to >=821px
    // means <=820px has no embed-specific override at all, and the plain
    // (top-anchored) mobile `.legend` rule applies uniformly.
    expect(labCss()).toMatch(
      /@media \(min-width: 821px\)\s*\{\s*\.qv-app\[data-embed="true"\] \.legend \{ right: 12px; bottom: 12px; width: 240px; \}\s*\}/,
    )
  })

  it('narrows the time pill and the legend so they cannot overlap from 821 to 1091px', () => {
    // Both are `position: fixed; bottom: ...px; z-index: 10`. The pill is
    // centred at width min(500px, 100vw-32px) and the legend is right-anchored
    // at 280px (240px embed): they overlap horizontally whenever the
    // viewport is narrower than 1092px, down to 821px where the mobile
    // block below takes over. This band must narrow both so neither reaches
    // into the other's column.
    const css = labCss()
    const start = css.indexOf('@media (min-width: 821px) and (max-width: 1091px)')
    expect(start, 'the 821-1091px band must exist').toBeGreaterThan(-1)
    const nextMedia = css.indexOf('@media', start + 1)
    const band = css.slice(start, nextMedia === -1 ? undefined : nextMedia)
    expect(band).toContain('.qv-time-pill { width: min(320px, calc(100vw - 2 * var(--qv-edge))); }')
    expect(band).toContain('.legend { width: 200px; }')
    expect(band).toContain('.qv-app[data-embed="true"] .legend { width: 180px; }')
  })
})

/** The bodies of every `@media <query> { ... }` block, braces matched. */
function mediaBlocks(css: string, query: string): string {
  const bodies: string[] = []
  let from = css.indexOf(query)
  while (from !== -1) {
    const open = css.indexOf('{', from)
    let depth = 0
    let index = open
    for (; index < css.length; index += 1) {
      if (css[index] === '{') depth += 1
      if (css[index] === '}') depth -= 1
      if (depth === 0) break
    }
    bodies.push(css.slice(open + 1, index))
    from = css.indexOf(query, index)
  }
  return bodies.join('\n')
}

/**
 * The pixel value of `property` in the first rule of `css` whose whole
 * selector is `selector` (not a descendant or grouped selector ending in it).
 */
function pixels(css: string, selector: string, property: string): number {
  const escaped = selector.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
  const body = new RegExp(`(?:^|[{}])\\s*${escaped}\\s*\\{([^}]*)\\}`).exec(css)?.[1] ?? ''
  const value = new RegExp(`(?:^|[;\\s])${property}:\\s*(\\d+)px`).exec(body)?.[1]
  if (value === undefined) throw new Error(`${selector} sets no ${property} in px`)
  return Number(value)
}

describe('the phone bottom row does not collide', () => {
  it('keeps the detail opener a round button inside the time pill\'s side inset', () => {
    // <=820px the time pill is inset from both sides so that one round 48px
    // button fits at each bottom corner: 调节 on the left, 科学详情 on the
    // right. The labelled 科学详情 pill (~112px wide) reached 56px under the
    // time pill and covered the frame counter and the scrubber's end; like
    // 调节 it is an icon button there, named by its aria-label.
    const css = labCss()
    const phone = mediaBlocks(css, '@media (max-width: 820px)')
    const edge = pixels(phone, ':root', '--qv-edge')
    const inset = { left: pixels(phone, '.qv-time-pill', 'left'), right: pixels(phone, '.qv-time-pill', 'right') }
    const gap = 8

    expect(edge + pixels(css, '.qv-controls-fab', 'width') + gap).toBeLessThanOrEqual(inset.left)
    expect(edge + pixels(phone, '.qv-detail-toggle', 'width') + gap).toBeLessThanOrEqual(inset.right)
    expect(phone).toMatch(/\.qv-detail-toggle > span \{ display: none; \}/)
  })
})

/** The raw value of `property` in the rules of `css` whose whole selector is `selector`, first one that sets it. */
function declaration(css: string, selector: string, property: string): string {
  const escaped = selector.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
  for (const rule of css.matchAll(new RegExp(`(?:^|[{}])\\s*${escaped}\\s*\\{([^}]*)\\}`, 'g'))) {
    const value = new RegExp(`(?:^|[;\\s])${property}:\\s*([^;]+);`).exec(rule[1])?.[1]
    if (value !== undefined) return value.trim()
  }
  throw new Error(`${selector} sets no ${property}`)
}

/**
 * A length as the browser would compute it at a viewport height: `Npx`,
 * `Ndvh`, a `var(--qv-*)` token from :root, or a `calc()` of those joined by
 * `+` and `-` -- the only shapes lab.css uses for the rules pinned below.
 */
function lengthAt(value: string, viewportHeight: number, tokens: Map<string, string>): number {
  const text = value.trim()
  const calc = /^calc\((.*)\)$/.exec(text)
  if (calc !== null) {
    const parts = calc[1].trim().split(/\s+([+-])\s+/)
    let total = lengthAt(parts[0], viewportHeight, tokens)
    for (let index = 1; index < parts.length; index += 2) {
      const term = lengthAt(parts[index + 1], viewportHeight, tokens)
      total += parts[index] === '+' ? term : -term
    }
    return total
  }
  const token = /^var\((--qv-[a-z0-9-]+)\)$/.exec(text)
  if (token !== null) {
    const resolved = tokens.get(token[1])
    if (resolved === undefined) throw new Error(`${token[1]} is not declared on :root`)
    return lengthAt(resolved, viewportHeight, tokens)
  }
  const unit = /^(\d+(?:\.\d+)?)(px|dvh)$/.exec(text)
  if (unit === null) throw new Error(`cannot evaluate ${text}`)
  return unit[2] === 'px' ? Number(unit[1]) : (Number(unit[1]) / 100) * viewportHeight
}

describe('the detail panel leaves room for the legend pill', () => {
  // Measured in the built lab at 1600x900 and 1280x800 (280px-wide pill): the
  // tallest expanded legends are the streamline key (194px) and the slice keys
  // (191px). The detail panel at its max-height reached 771px (900) and 672px
  // (800), 10-90px into them.
  const TALLEST_MEASURED_LEGEND = 194
  const GAP = 12

  it.each([
    [1600, 900],
    [1280, 800],
  ])('at %ix%i the panel ends above the tallest the legend can grow, and scrolls instead', (_width, height) => {
    const css = labCss()
    const tokens = declaredTokens(css)
    const desktop = mediaBlocks(css, '@media (min-width: 821px)')

    const panelTop = lengthAt(declaration(css, '.inspector-panel', 'top'), height, tokens)
    const panelMax = lengthAt(declaration(css, '.inspector-panel', 'max-height'), height, tokens)
    const legendBottom = lengthAt(declaration(css, '.legend', 'bottom'), height, tokens)
    const legendMax = lengthAt(declaration(desktop, '.legend', 'max-height'), height, tokens)

    // The legend cannot grow past its cap: it scrolls inside the pill instead.
    expect(declaration(desktop, '.legend', 'overflow-y')).toBe('auto')
    expect(legendMax).toBeGreaterThanOrEqual(TALLEST_MEASURED_LEGEND)
    // The panel's bottom stays a gap above the highest the legend's top can reach.
    expect(panelTop + panelMax + GAP).toBeLessThanOrEqual(height - legendBottom - legendMax)
    // And its top stays below the search pill it hangs under.
    const searchBottom =
      lengthAt(declaration(css, '.qv-search', 'top'), height, tokens) +
      lengthAt(declaration(css, '.qv-search-pill', 'height'), height, tokens)
    expect(panelTop).toBeGreaterThanOrEqual(searchBottom + 8)
    // What does not fit scrolls inside the panel rather than spilling out.
    expect(declaration(css, '.inspector-panel', 'overflow')).toBe('hidden')
    expect(declaration(css, '.inspector-body', 'overflow-y')).toBe('auto')
    // Still a usable panel at the smaller size.
    expect(panelMax).toBeGreaterThanOrEqual(400)
  })

  it.each([[1440, 900], [1280, 800]])('keeps a 12px gutter between the paper inspector and its expanded legend at %ix%i', (_width, height) => {
    const css = labCss()
    const desktop = mediaBlocks(css, '@media (min-width: 821px)')
    const tokens = declaredTokens(css)
    const inspector = '[data-lab1d-inspector]'
    const top = lengthAt(declaration(desktop, inspector, 'top'), height, tokens)
    const maxHeight = lengthAt(declaration(desktop, inspector, 'max-height'), height, tokens)
    const legendTop = height - lengthAt(declaration(css, '.legend', 'bottom'), height, tokens)
      - pixels(css, '.qv-lab1d-legend', 'max-height')

    expect(declaration(css, '.qv-lab1d-legend', 'overflow-y')).toBe('auto')
    expect(top + maxHeight + GAP).toBeLessThanOrEqual(legendTop)
  })
})

describe('workbench switch geometry', () => {
  // The measured Chromium right edge of the brand in the 1181px+ header.
  const brandRight = 191

  it.each([1181, 1280, 1600])('leaves the status chip clear at %ipx', (width) => {
    const css = labCss()
    const segment = pixels(css, '.qv-workbench-switch button', 'width')
    const frame = '.qv-workbench-switch'
    const switchWidth = 2 * segment + pixels(css, frame, 'gap') + 2 * pixels(css, frame, 'padding') + 2
    const chipMax = /^min\((\d+)px, calc\(100vw - (\d+)px\)\)$/.exec(declaration(css, '.qv-status-chip', 'max-width'))
    expect(chipMax).not.toBeNull()
    const chipLeft = (width - Math.min(Number(chipMax![1]), width - Number(chipMax![2]))) / 2
    const slot = pixels(css, '.qv-header-switch', 'width')
    expect(brandRight + pixels(css, '.qv-header-lead', 'gap') + slot + 8).toBeLessThanOrEqual(chipLeft)
    expect(switchWidth).toBeLessThanOrEqual(slot)
    expect(slot).toBeLessThanOrEqual(132)
    expect(segment).toBeGreaterThanOrEqual(24)
    expect(pixels(css, '.qv-workbench-switch button', 'height')).toBeGreaterThanOrEqual(24)
  })
})

describe('self-hosted Google Sans Flex', () => {
  const FONT_DIRECTORY = new URL('../public/fonts/', import.meta.url)

  /** @fontsource-variable/google-sans-flex@5.3.1, SHA-256 of the files as published. */
  const PINNED_SHA256: Readonly<Record<string, string>> = {
    'google-sans-flex-latin-wght-normal.woff2':
      '4f2ce47af77a0bb9ec3dbd2e81bab7eb97fbcfcd94e47fa63510bb4271b09113',
    'google-sans-flex-math-wght-normal.woff2':
      'f266d6cc9d343ae3da3de6ee68a772a76a27277ba864a1a07f8bc7ec4bcfd68d',
    'OFL.txt': '7168a081fbcea8dbe975e3a015c4e340761b3b4ddf8de0c8a818543f773a29e0',
  }

  it('ships the pinned OFL font bytes and their licence', () => {
    for (const [name, digest] of Object.entries(PINNED_SHA256)) {
      const bytes = readFileSync(new URL(name, FONT_DIRECTORY))
      expect(createHash('sha256').update(bytes).digest('hex'), name).toBe(digest)
    }
    expect(readFileSync(new URL('OFL.txt', FONT_DIRECTORY), 'utf-8')).toContain(
      'SIL OPEN FONT LICENSE Version 1.1',
    )
  })

  it('references only the two shipped files, relative to its own location', () => {
    const css = readFileSync(new URL('google-sans-flex.css', FONT_DIRECTORY), 'utf-8')
    const files = [...css.matchAll(/url\('\.\/([^']+)'\)/g)].map((match) => match[1])
    expect(new Set(files)).toEqual(
      new Set([
        'google-sans-flex-latin-wght-normal.woff2',
        'google-sans-flex-math-wght-normal.woff2',
      ]),
    )
    for (const file of files) {
      expect(existsSync(new URL(file, FONT_DIRECTORY)), file).toBe(true)
    }
    expect(css).toContain("font-family: 'Google Sans Flex'")
  })

  it('is linked from index.html, imported by main.tsx, and nothing loads from a font CDN', () => {
    const html = read('../index.html')
    expect(html).toContain('<link rel="stylesheet" href="/fonts/google-sans-flex.css" />')
    expect(html).not.toMatch(/fonts\.googleapis|fonts\.gstatic/)
    expect(read('./main.tsx')).toContain("import './lab.css'")
  })
})
