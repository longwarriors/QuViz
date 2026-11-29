/** @vitest-environment jsdom */
import { act, createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it, vi } from 'vitest'

import { barrierModel, infiniteWellModel, oscillatorModel, ringModel } from '../../test/lab1dFixtures'
import { mount } from '../../test/mount'
import { linearScale } from '../charts/axes'
import type { StationaryModel } from './model'
import { boxExtent, paddedDomain, potentialPath, spatialPath, svgId } from './StageFrame'
import { allowedIntervals, distinctGap, forbiddenIntervals, LevelsView, StateView, type StationaryViewProps } from './StationaryViews'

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

const RECT = { x: 0, y: 0, width: 860, height: 640 }

function render(view: typeof LevelsView, props: Partial<StationaryViewProps> & { model: StationaryModel }): string {
  const markup = renderToStaticMarkup(
    createElement('svg', null, createElement(view, { level: 0, overlays: [], rect: RECT, onSelectLevel: () => {}, ...props })),
  )
  return markup.replaceAll('&gt;', '>').replaceAll('&lt;', '<')
}

describe('stage frame helpers', () => {
  it('spans the whole box: both boundary nodes, or one period for a ring', () => {
    expect(boxExtent(infiniteWellModel())).toEqual([-1, 1])
    const [start, end] = boxExtent(ringModel())
    expect(start).toBe(0)
    expect(end).toBeCloseTo(2 * Math.PI, 12)
    expect(boxExtent({ ...infiniteWellModel(), x: [] })).toEqual([0, 1])
  })

  it('pads a domain and survives a flat or empty one', () => {
    expect(paddedDomain([0, 10], 0.1, 0.2)).toEqual([-1, 12])
    expect(paddedDomain([2, 2], 0.5, 0.5)).toEqual([1, 3])
    expect(paddedDomain([Number.NaN], 0.1, 0.1)).toEqual([0, 1])
  })

  it('draws a periodic curve through the seam with the first value and leaves Dirichlet endpoints intact', () => {
    const identity = (value: number) => value
    const values = [0.5, 0.75, 0.25]
    const samples = spatialPath([0, 1, 2], values, [0, 2], identity, identity)
    expect(samples).toBe('M0.00,0.50L1.00,0.75L2.00,0.25')
    expect(spatialPath([0, 1, 2], values, [0, 3], identity, identity)).toBe(`${samples}L3.00,0.50`)
  })

  it('draws V with exact vertical steps from the knots, extended to the box ends, clamped to the axis', () => {
    const model = barrierModel()
    const identity = linearScale([0, 1], [0, 1])
    expect(potentialPath(model.potential, [-90, 90], identity, identity, [0, 0.5])).toBe(
      'M-90.00,0.00L-1.00,0.00L-1.00,0.50L1.00,0.50L1.00,0.00L90.00,0.00',
    )
    const smooth = oscillatorModel().potential
    expect(potentialPath(smooth, [-3, 3], identity, identity, [0, 1]).startsWith('M-3.00,1.00L-2.60,1.00')).toBe(true)
  })

  it('makes useId output safe inside url(#…)', () => {
    expect(svgId(':r1:', 'clip')).toBe('qvr1-clip')
    expect(svgId('_R_2_', 'hatch')).toBe('qv_R_2_-hatch')
  })
})

describe('allowed and forbidden intervals', () => {
  it('reads turning points as allowed [a, b] pairs and the rest of the box as forbidden', () => {
    const level = oscillatorModel().levels[0]
    const [a, b] = level.turningPoints
    expect(allowedIntervals(level, [-3, 3])).toEqual([[a, b]])
    expect(forbiddenIntervals(level, [-3, 3])).toEqual([[-3, a], [b, 3]])
  })

  it('treats no (or an odd count of) turning points as allowed everywhere', () => {
    const level = infiniteWellModel().levels[0]
    expect(allowedIntervals(level, [-1, 1])).toEqual([[-1, 1]])
    expect(forbiddenIntervals(level, [-1, 1])).toEqual([])
    expect(allowedIntervals({ ...level, turningPoints: [0.2] }, [-1, 1])).toEqual([[-1, 1]])
    expect(allowedIntervals({ ...level, turningPoints: [-2, -1, 1, 2] }, [-3, 3])).toEqual([[-2, -1], [1, 2]])
  })
})

describe('LevelsView', () => {
  it('draws every level between its turning points, faint outside, with its ψ on it and a pointer hit band', () => {
    const markup = render(LevelsView, { model: oscillatorModel(), level: 1 })
    expect(markup.match(/data-level-line=/g)).toHaveLength(4)
    expect(markup.match(/qv-lab1d-level-faint/g)).toHaveLength(4)
    expect(markup.match(/data-psi=/g)).toHaveLength(4)
    expect(markup.match(/data-level="/g)).toHaveLength(4)
    expect(markup).toContain('data-level-line="1" data-selected="true"')
    expect(markup).toContain('E = 1.4788 Ha')
    expect(markup).toContain('纵向比例任意')
    expect(markup).toContain(`符号约定：${oscillatorModel().signConvention}`)
    expect(markup).toContain('data-export-omit=""')
    expect(markup).not.toMatch(/NaN|Infinity/)
  })

  it('labels a box-flagged level 「盒」 and draws a box state dotted with 「盒态」', () => {
    const model = oscillatorModel()
    const withBoxState: StationaryModel = {
      ...model,
      levels: model.levels.map((level) => (level.level === 3 ? { ...level, classification: 'box' as const } : level)),
    }
    const markup = render(LevelsView, { model: withBoxState })
    expect(markup).toContain('n = 2 · 盒<')
    expect(markup).toContain('n = 3 · 盒 · 盒态')
    expect(markup).toContain('class="qv-lab1d-box-state"')
    expect(markup).toContain('data-classification="box"')
    expect(markup).toContain('class="qv-lab1d-box-state" data-psi="3"')
    const state = render(StateView, { model: withBoxState, level: 3 })
    expect(state).toContain('n = 3 · 盒态 · E =')
    expect(state).toContain('class="qv-lab1d-box-state" data-psi="3"')
  })

  it('draws each wall kind with its words', () => {
    expect(render(LevelsView, { model: infiniteWellModel() })).toMatch(/data-wall="left" data-wall-kind="physical">[\s\S]*?无限高墙/)
    expect(render(LevelsView, { model: oscillatorModel() })).toMatch(/data-wall="right" data-wall-kind="computational">[\s\S]*?计算盒壁/)
    expect(render(LevelsView, { model: ringModel() })).toMatch(/data-wall="left" data-wall-kind="periodic">[\s\S]*?两端相接/)
  })

  it('draws ref, turning, forbidden and grid overlays only when asked', () => {
    const model = oscillatorModel()
    const plain = render(LevelsView, { model, level: 1 })
    expect(plain).not.toMatch(/data-reference-level|data-turning-point|data-forbidden|data-grid/)
    const markup = render(LevelsView, { model, level: 1, overlays: ['ref', 'turning', 'forbidden', 'grid'] })
    expect(markup.match(/data-reference-level=/g)).toHaveLength(4)
    expect(markup.match(/data-turning-point=/g)).toHaveLength(2)
    expect(markup.match(/data-forbidden="/g)).toHaveLength(2)
    expect(markup).toContain('阴影：经典禁区')
    expect(markup).toContain('data-grid-ticks="16"')
    expect(markup).toContain('虚线：参照能级')
  })

  it('labels the forbidden shading with the level forbidden-region metrics when the payload has them', () => {
    const model = oscillatorModel()
    const level = {
      ...model.levels[0],
      metrics: [
        ...model.levels[0].metrics.filter((metric) => metric.id !== 'forbidden_probability'),
        { ...model.levels[0].metrics[0], id: 'forbidden_probability', label: '禁区概率', unit: null, value: 0.1573, reference: 0.157299, referenceKind: '解析解' },
      ],
    }
    const markup = render(LevelsView, { model: { ...model, levels: [level] }, overlays: ['forbidden'] })
    expect(markup).toContain('阴影：经典禁区 · 禁区概率 = 0.1573（解析解 0.1573）')
  })

  it('says why the grid ticks are absent when the nodes are closer than 4 px', () => {
    const markup = render(LevelsView, { model: infiniteWellModel(), overlays: ['grid'], rect: { x: 0, y: 0, width: 80, height: 640 } })
    expect(markup).toContain('网格点过密（间距小于 4 px），未画出')
  })

  it('draws only the selected ψ and hit band when the levels crowd', () => {
    const crowded = render(LevelsView, { model: infiniteWellModel(), level: 2, rect: { x: 0, y: 0, width: 400, height: 300 } })
    expect(crowded.match(/data-level="/g)).toHaveLength(1)
    expect(crowded).toContain('data-level="2"')
    expect(crowded.match(/data-psi=/g)).toHaveLength(1)
    expect(crowded).toContain('能级拥挤：只画选中态')
  })

  it('selects a level from a pointer click on its hit band', async () => {
    const onSelectLevel = vi.fn()
    const tree = await mount(
      createElement('svg', null, createElement(LevelsView, { model: infiniteWellModel(), level: 0, overlays: [], rect: RECT, onSelectLevel })),
    )
    await interact(() => {
      tree.container.querySelector('[data-level="4"]')!.dispatchEvent(new MouseEvent('click', { bubbles: true }))
    })
    expect(onSelectLevel).toHaveBeenCalledWith(4)
    await tree.unmount()
  })

  it('counts a degenerate pair as one line, so the ring is not crowded by its ±m pairs', () => {
    expect(distinctGap([10, 40, 40, 90])).toBe(30)
    expect(distinctGap([5])).toBe(Number.POSITIVE_INFINITY)
    expect(distinctGap([5, 5])).toBe(Number.POSITIVE_INFINITY)
    const markup = render(LevelsView, { model: ringModel(), level: 1 })
    expect(markup.match(/data-psi=/g)).toHaveLength(7)
    expect(markup).not.toContain('能级拥挤')
    const svg = new DOMParser().parseFromString(markup, 'text/html')
    const positive = svg.querySelector('[data-level="1"]')!
    const negative = svg.querySelector('[data-level="2"]')!
    expect(negative.getAttribute('y')).toBe(positive.getAttribute('y'))
    expect(Number(positive.getAttribute('x')) + Number(positive.getAttribute('width'))).toBe(Number(negative.getAttribute('x')))
    expect(Number(positive.getAttribute('height'))).toBeGreaterThanOrEqual(24)
  })

  it('draws nothing selected for a model without levels', () => {
    const markup = render(LevelsView, { model: { ...infiniteWellModel(), levels: [] } })
    expect(markup).not.toContain('data-level=')
    expect(markup).not.toMatch(/NaN|Infinity/)
  })
})

describe('StateView', () => {
  it('draws the selected real ψ in bohr⁻¹ᐟ² with the sign convention', () => {
    const markup = render(StateView, { model: oscillatorModel(), level: 2 })
    expect(markup).toContain('data-psi="2"')
    expect(markup).toContain('ψ / bohr⁻¹ᐟ²')
    expect(markup).toContain('n = 2 · E = 2.4738 Ha')
    expect(markup).not.toContain('data-axis="energy"')
  })

  it('draws a complex ring state as |ψ|² solid on the right axis and Re/Im dashed', () => {
    const markup = render(StateView, { model: ringModel(), level: 1 })
    expect(markup).toContain('data-psi-density=""')
    expect(markup).toContain('class="qv-lab1d-ref qv-lab1d-part-re" data-psi-part="re"')
    expect(markup).toContain('class="qv-lab1d-ref qv-lab1d-part-im" data-psi-part="im"')
    expect(markup).toContain('|ψ|² / bohr⁻¹')
    expect(markup).toContain('实线：|ψ|²（右轴）· 虚线：Re ψ、Im ψ')
  })

  it('keeps the turning and forbidden overlays and says when there is no level', () => {
    expect(render(StateView, { model: oscillatorModel(), overlays: ['turning', 'forbidden', 'grid'] })).toContain('data-turning-point')
    const empty = render(StateView, { model: { ...oscillatorModel(), levels: [] } })
    expect(empty).toContain('没有能级')
    expect(empty).not.toMatch(/NaN|Infinity/)
  })
})
