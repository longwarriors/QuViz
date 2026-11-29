import { useId } from 'react'

import { formatLogTick, symlogScale, symlogTicks } from '../charts/axes'
import { formatMetricValue, type BudgetModel, type Rect } from './model'
import { axisFrame, textWidth, truncateText } from './stageLayout'

export interface BudgetPlotProps {
  rect: Rect
  model: BudgetModel
  level: number
}

/** The sentence under every budget (spec §4.4). */
export const BUDGET_NOTE = '两项估计之和 ≈ 实际误差，差为外推残差'

const KEY_FONT = 10
const BARS = ['grid', 'box', 'actual'] as const
type BarKind = (typeof BARS)[number]
const BAR_LABELS: Readonly<Record<BarKind, string>> = { grid: '网格估计', box: '盒子估计', actual: '实际误差' }

/** A symmetric-log tick: 0, or a signed power of ten. */
const tickText = (value: number): string => (value === 0 ? '0' : `${value < 0 ? '−' : ''}${formatLogTick(Math.abs(value))}`)

/** The largest magnitude drawn, never 0 (an all-zero budget still gets an axis). */
export function budgetExtent(model: BudgetModel): number {
  const values = model.levels
    .flatMap((level) => [level.grid, level.box, level.actual])
    .filter((value): value is number => value !== null && Number.isFinite(value))
    .map(Math.abs)
  return Math.max(1e-12, ...values)
}

/**
 * The additive error ledger per level (spec D22): grid estimate, box
 * estimate and actual error as three bars on a symmetric log axis, so a
 * −0.166 grid estimate, a +0.164 box estimate and a −0.0012 actual error all
 * read off one picture. A box estimate below solver precision is drawn as
 * zero and says so.
 */
export function BudgetPlot({ rect, model, level }: BudgetPlotProps) {
  const available = axisFrame(rect, false)
  const selected = model.levels.find((entry) => entry.level === level)
  const belowPrecision = model.levels.some((entry) => entry.boxBelowPrecision)
  const sum = selected && selected.grid !== null && selected.box !== null
    ? `${selected.label} · 估计和 ${formatMetricValue(selected.grid + selected.box)} Ha` : null
  const headerRows = Math.min(1 + Number(sum !== null) + Number(belowPrecision), Math.floor(available.height / 30))
  const headerHeight = headerRows * 15
  const plot = { ...available, y: available.y + headerHeight, height: available.height - headerHeight }
  const extent = budgetExtent(model) * 1.1
  const linthresh = Math.max(1e-15, extent * 1e-4)
  const y = symlogScale([-extent, extent], [plot.y + plot.height, plot.y], linthresh)
  const count = Math.max(1, model.levels.length)
  const band = plot.width / count
  const barWidth = Math.max(1, band * 0.22)
  const zero = y(0)
  const keySlot = Math.min(70, plot.width / 3)
  return (
    <g className="qv-lab1d-budget" data-box="budget">
      <g className="qv-chart-grid">
        {symlogTicks(extent, linthresh, 2).map((tick) => (
          <line key={tick} x1={plot.x} x2={plot.x + plot.width} y1={y(tick)} y2={y(tick)} />
        ))}
      </g>
      <g className="qv-chart-axis" data-axis="y">
        <line x1={plot.x} x2={plot.x} y1={plot.y} y2={plot.y + plot.height} />
        {symlogTicks(extent, linthresh, 2).map((tick) => (
          <text key={tick} x={plot.x - 5} y={y(tick) + 3} textAnchor="end">
            {tickText(tick)}
          </text>
        ))}
        <text className="qv-chart-axis-title" x={plot.x} y={rect.y + 11}>
          误差 / Ha（对称对数）
        </text>
        <line x1={plot.x} x2={plot.x + plot.width} y1={zero} y2={zero} />
      </g>
      {model.levels.map((entry, index) => {
        const left = plot.x + index * band
        const label = textWidth(entry.label, KEY_FONT) + 4 <= band ? entry.label : String(entry.level)
        return (
          <g key={entry.level} data-budget-level={entry.level} data-selected={entry.level === level ? 'true' : 'false'}>
            {entry.level === level ? (
              <rect className="qv-lab1d-budget-selected" x={left} y={plot.y} width={band} height={plot.height} />
            ) : null}
            {BARS.map((kind, slot) => {
              const raw = entry[kind]
              const value = kind === 'box' && entry.boxBelowPrecision ? 0 : raw
              if (value === null || !Number.isFinite(value)) return null
              const top = Math.min(y(value), zero)
              return (
                <rect
                  key={kind}
                  className="qv-lab1d-bar"
                  data-bar={kind}
                  data-value={String(value)}
                  x={left + band * 0.14 + slot * (barWidth + band * 0.03)}
                  y={top}
                  width={barWidth}
                  height={Math.max(value === 0 ? 1 : 0.5, Math.abs(y(value) - zero))}
                />
              )
            })}
            <text className="qv-chart-label" x={left + band / 2} y={plot.y + plot.height + 14} textAnchor="middle">
              {label}
            </text>
          </g>
        )
      })}
      {headerRows >= 1 ? <g className="qv-lab1d-key-block">
        {BARS.map((kind, slot) => (
          <g key={kind} data-bar-key={kind}>
            <rect className="qv-lab1d-bar" data-bar={kind} x={plot.x + 4 + slot * keySlot} y={available.y + 2} width={8} height={8} />
            <text className="qv-lab1d-key" x={plot.x + 16 + slot * keySlot} y={available.y + 10}>
              {truncateText(BAR_LABELS[kind], keySlot - 16, KEY_FONT)}
            </text>
          </g>
        ))}
      </g> : null}
      {sum !== null && headerRows >= 2 ? (
        <text className="qv-lab1d-key" data-budget-sum="" x={plot.x + 4} y={available.y + 25}>
          {truncateText(sum, plot.width - 8, KEY_FONT)}
        </text>
      ) : null}
      <text className="qv-chart-axis-title" data-budget-note="" x={plot.x + plot.width} y={rect.y + rect.height - 3} textAnchor="end">
        {truncateText(BUDGET_NOTE, Math.max(0, rect.width - 4), KEY_FONT)}
      </text>
      {belowPrecision && headerRows >= 2 + Number(sum !== null) ? (
        <text className="qv-lab1d-key" data-below-precision-note="" x={plot.x + 4} y={available.y + headerHeight - 5}>
          {truncateText('盒子估计低于求解精度者按 0 画', Math.max(0, plot.width - 8), KEY_FONT)}
        </text>
      ) : null}
    </g>
  )
}

/** The detail-panel card for the ledger. */
export function BudgetChart({ model, level }: Omit<BudgetPlotProps, 'rect'>) {
  const titleId = useId()
  return (
    <figure className="qv-chart" data-chart="budget">
      <figcaption className="qv-chart-title" id={titleId}>
        误差账本
      </figcaption>
      <svg viewBox="0 0 320 200" role="img" aria-labelledby={titleId}>
        <BudgetPlot rect={{ x: 0, y: 0, width: 320, height: 200 }} model={model} level={level} />
      </svg>
      <p className="qv-chart-note">{BUDGET_NOTE}</p>
    </figure>
  )
}
