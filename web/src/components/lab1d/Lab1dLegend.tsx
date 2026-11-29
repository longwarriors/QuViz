import { belowFloor } from '../charts/axes'
import { LegendFrame } from '../Legend'
import { diagnosticsPlot, observablePlot } from './evolutionPlots'
import { referenceEnergy, resolveView, VIEW_LABELS, type Lab1dModel, type WallKind } from './model'

/** How a legend row's swatch is drawn; each maps to the class the stage uses for that mark. */
export type LegendSwatch =
  | 'num'
  | 'ref'
  | 'box-state'
  | 'energy'
  | 'area'
  | 'potential'
  | 'dot'
  | 'hollow'
  | 'triangle'
  | 'threshold'
  | 'cursor'
  | 'edge'
  | 'forbidden'
  | 'turning'
  | 'part-re'
  | 'part-im'
  | 'bar-grid'
  | 'bar-box'
  | 'bar-actual'
  | 'wall-physical'
  | 'wall-computational'
  | 'wall-periodic'

export interface LegendEntry {
  id: string
  swatch: LegendSwatch
  text: string
}

const WALL_ENTRIES: Readonly<Record<WallKind, LegendEntry>> = {
  physical: { id: 'wall-physical', swatch: 'wall-physical', text: '无限高墙（斜线带）' },
  computational: { id: 'wall-computational', swatch: 'wall-computational', text: '计算盒壁（细竖条）' },
  periodic: { id: 'wall-periodic', swatch: 'wall-periodic', text: '两端相接（双竖线）' },
}

function wallEntries(model: Lab1dModel): LegendEntry[] {
  return [...new Set([model.walls.left, model.walls.right])].map((kind) => WALL_ENTRIES[kind])
}

/**
 * Only the line styles the current view actually draws (spec §4.4 线型):
 * numeric solid, reference dashed 6 4, box state dotted 1 3, ⟨H⟩ dash-dot,
 * the three wall kinds, the amber 「触墙」 tick, hollow floor markers.
 */
export function legendEntries(model: Lab1dModel, view: string, overlays: readonly string[]): LegendEntry[] {
  const on = (id: string): boolean => overlays.includes(id)
  const shown = resolveView(model, view)
  if (model.kind === 'stationary') {
    if (shown === 'convergence') {
      const ladder = model.convergence
      if (!ladder?.dx.length) return []
      const errors = ladder.levels.flatMap((level) => level.trueErrors)
      const estimates = ladder.levels.flatMap((level) => level.estimates)
      const samples = on('point') ? (ladder.pointSampling ?? []).flatMap((level) => level.errors) : []
      const entries: LegendEntry[] = []
      if (errors.some((v) => v !== null && !belowFloor(Math.abs(v)))) {
        entries.push({ id: 'true-error', swatch: 'dot', text: '真实误差（实心点）' })
      }
      if (estimates.some((v) => v !== null)) entries.push({ id: 'estimate', swatch: 'hollow', text: 'Richardson 估计（空心点）' })
      if (errors.some((v) => v !== null && v !== 0)) entries.push({ id: 'slope', swatch: 'ref', text: '斜率 2（虚线）' })
      if (samples.some((v) => v !== null)) entries.push({ id: 'point', swatch: 'triangle', text: '单侧逐点取样（三角）' })
      if ([...errors, ...estimates, ...samples].some((v) => v !== null && belowFloor(Math.abs(v)))) {
        entries.push({ id: 'floor', swatch: 'hollow', text: '≤ 1e-16：画在下限的空心点' })
      }
      return entries
    }
    if (shown === 'budget') {
      const entries: LegendEntry[] = []
      const levels = model.budget?.levels ?? []
      if (levels.some((level) => level.grid !== null)) entries.push({ id: 'grid', swatch: 'bar-grid', text: '网格估计' })
      if (levels.some((level) => level.box !== null || level.boxBelowPrecision)) entries.push({ id: 'box', swatch: 'bar-box', text: '盒子估计' })
      if (levels.some((level) => level.actual !== null)) entries.push({ id: 'actual', swatch: 'bar-actual', text: '实际误差（空心柱）' })
      return entries
    }
    const complex = shown === 'state' && model.levels.some((level) => level.psiImag !== null)
    const hasBound = model.levels.some((level) => level.classification === 'bound')
    const hasBox = model.levels.some((level) => level.classification === 'box')
    const boxEntry: LegendEntry[] = hasBox ? [{ id: 'box-state', swatch: 'box-state', text: '盒态（点线）' }] : []
    const entries: LegendEntry[] =
      shown === 'state'
        ? complex
          ? [
              { id: 'density', swatch: 'num', text: '|ψ|²（实线，右轴）' },
              { id: 'parts', swatch: 'ref', text: 'Re ψ、Im ψ（虚线）' },
            ]
          : [
              ...(hasBound ? [{ id: 'psi', swatch: 'num' as const, text: 'ψ（实线，数值）' }] : []),
              ...boxEntry,
            ]
        : [
            ...(hasBound ? [{ id: 'psi', swatch: 'num' as const, text: '能级与 ψ（实线，数值；ψ 纵向比例任意）' }] : []),
            { id: 'potential', swatch: 'potential', text: 'V(x)' },
            ...boxEntry,
            ...(on('ref') && model.levels.some((level) => referenceEnergy(level) !== null) ? [{ id: 'ref', swatch: 'ref' as const, text: '参照能级（虚线）' }] : []),
          ]
    return [
      ...entries,
      ...(on('forbidden') && model.levels.some((level) => level.turningPoints.length >= 2) ? [{ id: 'forbidden', swatch: 'forbidden' as const, text: '经典禁区（阴影）' }] : []),
      ...(on('turning') && model.levels.some((level) => level.turningPoints.length > 0) ? [{ id: 'turning', swatch: 'turning' as const, text: '经典转折点' }] : []),
      ...(on('grid') ? [{ id: 'grid', swatch: 'cursor' as const, text: '网格点（短刻度）' }] : []),
      ...wallEntries(model),
    ]
  }
  if (shown === 'observable') {
    const { series, markers } = observablePlot(model)
    return [
      { id: 'series', swatch: 'num', text: '数值（实线）' },
      ...(series.some((entry) => entry.reference !== null) || markers.length > 0
        ? [{ id: 'ref', swatch: 'ref' as const, text: '参照（虚线）' }]
        : []),
      { id: 'cursor', swatch: 'cursor', text: '当前帧' },
    ]
  }
  if (shown === 'diagnostics') {
    const { series } = diagnosticsPlot(model)
    const floor = series.some((entry) => entry.values.some((value) => belowFloor(value)))
    return [
      { id: 'series', swatch: 'num', text: '数值（实线，标注最大值）' },
      ...(series.some((entry) => entry.threshold !== null && entry.threshold > 0) ? [{ id: 'threshold', swatch: 'threshold' as const, text: '阈值' }] : []),
      ...(floor ? [{ id: 'floor', swatch: 'hollow' as const, text: '≤ 1e-16：画在下限的空心点' }] : []),
      { id: 'cursor', swatch: 'cursor', text: '当前帧' },
    ]
  }
  return [
    { id: 'density', swatch: 'area', text: '|ψ|²（实线填充，数值）' },
    { id: 'potential', swatch: 'potential', text: 'V(x)（右轴）' },
    { id: 'energy', swatch: 'energy', text: '⟨H⟩（点划线，右轴）' },
    ...(on('ref') && model.referenceDensity !== null ? [{ id: 'ref', swatch: 'ref' as const, text: '参照 |ψ|²（虚线）' }] : []),
    ...(on('re') ? [{ id: 're', swatch: 'part-re' as const, text: 'Re ψ' }] : []),
    ...(on('im') ? [{ id: 'im', swatch: 'part-im' as const, text: 'Im ψ' }] : []),
    ...(on('mean') ? [{ id: 'mean', swatch: 'turning' as const, text: '⟨x⟩ ± σₓ' }] : []),
    ...(model.firstEdgeFrame === null ? [] : [{ id: 'edge', swatch: 'edge' as const, text: '▲ 触墙：波包触及盒壁的帧（时间胶囊）' }]),
    ...wallEntries(model),
  ]
}

function Swatch({ kind }: { kind: LegendSwatch }) {
  const className = `qv-lab1d-swatch qv-lab1d-swatch-${kind}`
  return (
    <svg className={className} width={28} height={12} viewBox="0 0 28 12" aria-hidden="true">
      {kind === 'dot' || kind === 'hollow' ? (
        <circle cx={14} cy={6} r={4} />
      ) : kind === 'triangle' || kind === 'edge' ? (
        <path d="M14,1L19,11H9Z" />
      ) : kind.startsWith('bar-') || kind === 'area' || kind === 'forbidden' || kind.startsWith('wall-') ? (
        <rect x={kind.startsWith('wall-') ? 11 : 4} y={1} width={kind.startsWith('wall-') ? 6 : 20} height={10} />
      ) : (
        <line x1={1} x2={27} y1={6} y2={6} />
      )}
    </svg>
  )
}

export interface Lab1dLegendProps {
  model: Lab1dModel | null
  view: string
  overlays: readonly string[]
  defaultExpanded?: boolean
}

/**
 * The 1D legend pill (contract "C produces"): the shared glass legend frame
 * (`.legend[data-chrome]`, collapsed in embeds by the shell), capped at 194 px
 * of height by `.qv-lab1d-legend`, listing only what the current view draws.
 */
export function Lab1dLegend({ model, view, overlays, defaultExpanded = true }: Lab1dLegendProps) {
  if (model === null) {
    return (
      <LegendFrame title="图例" defaultExpanded={defaultExpanded} className="qv-lab1d-legend">
        <p>等待一维数据。</p>
      </LegendFrame>
    )
  }
  const entries = legendEntries(model, view, overlays)
  return (
    <LegendFrame title={`图例 · ${VIEW_LABELS[resolveView(model, view)]}`} defaultExpanded={defaultExpanded} className="qv-lab1d-legend">
      <ul className="qv-lab1d-legend-list">
        {entries.map((entry) => (
          <li key={entry.id} data-legend-entry={entry.id}>
            <Swatch kind={entry.swatch} />
            <span>{entry.text}</span>
          </li>
        ))}
      </ul>
    </LegendFrame>
  )
}
