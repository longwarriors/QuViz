import { useId } from 'react'

import { formatMetricValue, type Rect, type SeriesModel } from '../lab1d/model'
import { axisFrame, truncateText } from '../lab1d/stageLayout'
import {
  belowFloor,
  formatLogTick,
  formatTick,
  linearScale,
  LOG_FLOOR,
  logScale,
  logTicks,
  niceTicks,
  type Scale,
} from './axes'

/** A labelled rule across the plot: a y value (horizontal) or a time (vertical). */
export interface SeriesMarker {
  id: string
  label: string
  value: number
  axis: 'x' | 'y'
}

export interface SeriesPlotProps {
  /** The outer box; the plot keeps its ticks and titles inside it. */
  rect: Rect
  times: readonly number[]
  series: readonly SeriesModel[]
  frame: number
  scale: 'linear' | 'log'
  yTitle: string
  xTitle?: string
  markers?: readonly SeriesMarker[]
  /** Label every curve with its maximum (the diagnostics view). */
  showMax?: boolean
  /** Extra words after a series' key row, e.g. the split-operator energy note. */
  seriesNotes?: Readonly<Record<string, string>>
}

const KEY_FONT = 10
const KEY_ROW = 13
/** Four marker shapes, so the series are told apart by shape and not by hue alone. */
const GLYPHS = ['circle', 'square', 'triangle', 'diamond'] as const

function glyphPath(kind: (typeof GLYPHS)[number], x: number, y: number, r: number): string {
  switch (kind) {
    case 'circle':
      return `M${(x - r).toFixed(2)},${y.toFixed(2)}a${r},${r} 0 1,0 ${2 * r},0a${r},${r} 0 1,0 ${-2 * r},0`
    case 'square':
      return `M${(x - r).toFixed(2)},${(y - r).toFixed(2)}h${2 * r}v${2 * r}h${-2 * r}Z`
    case 'triangle':
      return `M${x.toFixed(2)},${(y - r).toFixed(2)}L${(x + r).toFixed(2)},${(y + r).toFixed(2)}L${(x - r).toFixed(2)},${(y + r).toFixed(2)}Z`
    case 'diamond':
      return `M${x.toFixed(2)},${(y - r).toFixed(2)}L${(x + r).toFixed(2)},${y.toFixed(2)}L${x.toFixed(2)},${(y + r).toFixed(2)}L${(x - r).toFixed(2)},${y.toFixed(2)}Z`
  }
}

/**
 * The diagnostics key: one row per curve, "label 最大 value", with the
 * curve's glyph at the row and at the curve's maximum; a series note (the
 * split-operator energy remark) gets its own row under its curve.
 */
function SeriesKey({
  box,
  times,
  series,
  x,
  y,
  notes,
  frame,
}: {
  box: Rect
  times: readonly number[]
  series: readonly SeriesModel[]
  x: Scale
  y: Scale
  notes: Readonly<Record<string, string>>
  /** Null lists diagnostic maxima. A frame lists the observable and its reference there. */
  frame: number | null
}) {
  let row = 0
  return (
    <g data-series-key="">
      {series.map((entry, index) => {
        const at = frame ?? entry.values.indexOf(Math.max(...entry.values.filter(Number.isFinite)))
        const value = entry.values[at]
        const reference = frame === null ? undefined : entry.reference?.[at]
        const valueLabel = `${entry.label}${frame === null ? ' 最大 ' : ' = '}${formatMetricValue(value)}`
        const glyph = GLYPHS[index % GLYPHS.length]
        const note = reference === undefined ? notes[entry.id] : `${entry.referenceKind} ${formatMetricValue(reference)}`
        row += 1
        const rowY = box.y + 2 + row * KEY_ROW
        if (note !== undefined) row += 1
        return (
          <g key={entry.id} className={`qv-lab1d-series-${index % GLYPHS.length}`}
            data-series-max={frame === null ? entry.id : undefined} data-series-frame={frame === null ? undefined : entry.id}>
            {Number.isFinite(value) && (entry.scale !== 'log' || !belowFloor(value)) ? (
              <path className="qv-lab1d-glyph" d={glyphPath(glyph, x(times[at]), y(value), 3.5)} />
            ) : null}
            <path className="qv-lab1d-glyph" d={glyphPath(glyph, box.x + box.width - 8, rowY - 3.5, 3.5)} />
            <text className="qv-lab1d-key" x={box.x + box.width - 16} y={rowY} textAnchor="end">
              {truncateText(valueLabel, Math.max(0, box.width - 16), KEY_FONT)}
            </text>
            {note === undefined ? null : (
              <text className="qv-lab1d-key" data-series-note={entry.id} x={box.x + box.width - 16} y={rowY + KEY_ROW} textAnchor="end">
                {truncateText(note, Math.max(0, box.width - 16), KEY_FONT)}
              </text>
            )}
          </g>
        )
      })}
    </g>
  )
}

/** A polyline through the finite points, restarting after every gap. */
export function gappedPath(points: readonly ([number, number] | null)[]): string {
  let path = ''
  let open = false
  for (const point of points) {
    if (point === null) {
      open = false
      continue
    }
    path += `${open ? 'L' : 'M'}${point[0].toFixed(2)},${point[1].toFixed(2)}`
    open = true
  }
  return path
}

/** The y domain: the fixed log range of spec §4.4, or the padded span of everything drawn. */
export function seriesDomain(
  series: readonly SeriesModel[],
  scale: 'linear' | 'log',
  markers: readonly SeriesMarker[],
): [number, number] {
  if (scale === 'log') {
    const thresholds = series.map((entry) => entry.threshold ?? 0).filter((value) => value > 0)
    return [LOG_FLOOR, Math.max(1, 10 * Math.max(0, ...thresholds))]
  }
  const values = [
    ...series.flatMap((entry) => [...entry.values, ...(entry.reference ?? [])]),
    ...markers.filter((marker) => marker.axis === 'y').map((marker) => marker.value),
  ].filter(Number.isFinite)
  if (values.length === 0) return [0, 1]
  const low = Math.min(...values)
  const high = Math.max(...values)
  const pad = high > low ? (high - low) * 0.06 : Math.max(Math.abs(high) * 0.1, 0.5)
  return [low - pad, high + pad]
}

/**
 * Time series in a box: a linear or log y axis, dashed references, threshold
 * rules, a frame cursor, labelled markers, and on a log axis every value at
 * or below 1e-16 drawn ON the floor as a hollow marker with a 「≤ 1e-16」 note.
 */
export function SeriesPlot({
  rect,
  times,
  series,
  frame,
  scale,
  yTitle,
  xTitle = 't / (ħ/Eₕ)',
  markers = [],
  showMax = false,
  seriesNotes = {},
}: SeriesPlotProps) {
  // In a shallow drawer or embed, the key fits beside the traces with room for every check.
  const sideWidth = rect.height < 115 ? Math.min(185, rect.width * 0.5) : 0
  const plot = axisFrame({ ...rect, width: rect.width - sideWidth }, false)
  const keyBox = sideWidth > 0 ? { ...rect, x: rect.x + rect.width - sideWidth, width: sideWidth } : plot
  const t0 = times[0] ?? 0
  const t1 = times[times.length - 1] ?? 1
  const x = linearScale([t0, t1 > t0 ? t1 : t0 + 1], [plot.x, plot.x + plot.width])
  const [low, high] = seriesDomain(series, scale, markers)
  const range: [number, number] = [plot.y + plot.height, plot.y]
  const y: Scale = scale === 'log' ? logScale([low, high], range) : linearScale([low, high], range)
  const yTicks = scale === 'log' ? logTicks(low, high, 5) : niceTicks(low, high, 4)
  const xTicks = niceTicks(t0, t1, 4)
  const shown = Math.min(Math.max(0, Math.round(frame)), Math.max(0, times.length - 1))
  const point = (value: number, index: number): [number, number] | null =>
    Number.isFinite(value) && Number.isFinite(times[index]) ? [x(times[index]), y(value)] : null
  const thresholds = [...new Set(series.map((entry) => entry.threshold).filter((value): value is number => value !== null && value > 0))]
  const floorHits = scale === 'log' && series.some((entry) => entry.values.some((value) => belowFloor(value)))
  const tickText = scale === 'log' ? formatLogTick : formatTick

  return (
    <g className="qv-lab1d-series-plot" data-series-plot={scale} data-box="series">
      <g className="qv-chart-grid">
        {yTicks.map((tick) => (
          <line key={tick} x1={plot.x} x2={plot.x + plot.width} y1={y(tick)} y2={y(tick)} />
        ))}
      </g>
      <g className="qv-chart-axis" data-axis="y">
        {yTicks.map((tick) => (
          <text key={tick} x={plot.x - 5} y={y(tick) + 3} textAnchor="end">
            {tickText(tick)}
          </text>
        ))}
        <text className="qv-chart-axis-title" x={plot.x} y={rect.y + 11}>
          {truncateText(yTitle, Math.max(0, plot.width), KEY_FONT)}
        </text>
      </g>
      <g className="qv-chart-axis" data-axis="x">
        <line x1={plot.x} x2={plot.x + plot.width} y1={plot.y + plot.height} y2={plot.y + plot.height} />
        {xTicks.map((tick) => (
          <text key={tick} x={x(tick)} y={plot.y + plot.height + 14} textAnchor="middle">
            {formatTick(tick)}
          </text>
        ))}
        <text className="qv-chart-axis-title" x={plot.x + plot.width} y={rect.y + rect.height - 3} textAnchor="end">
          {xTitle}
        </text>
      </g>
      {times.length === 0 ? null : (
        <line
          className="qv-chart-crosshair"
          data-frame-cursor={shown}
          x1={x(times[shown])}
          x2={x(times[shown])}
          y1={plot.y}
          y2={plot.y + plot.height}
        />
      )}
      {series.map((entry, index) => (
        <g key={entry.id} className={`qv-lab1d-series-${index % GLYPHS.length}`}>
          {entry.reference === null ? null : (
            <path
              className="qv-lab1d-ref"
              data-series-reference={entry.id}
              d={gappedPath(entry.reference.map(point))}
            />
          )}
          <path className="qv-lab1d-num" data-series={entry.id} d={gappedPath(entry.values.map(point))} />
          {scale === 'log'
            ? entry.values.map((value, frameIndex) =>
                belowFloor(value) ? (
                  <circle
                    key={frameIndex}
                    className="qv-lab1d-hollow"
                    data-floor={entry.id}
                    cx={x(times[frameIndex] ?? t0)}
                    cy={y(LOG_FLOOR)}
                    r={2.5}
                  />
                ) : null,
              )
            : null}
        </g>
      ))}
      {thresholds.map((threshold) =>
        threshold <= high ? (
          <g key={threshold} data-threshold={threshold}>
            <line className="qv-lab1d-threshold" x1={plot.x} x2={plot.x + plot.width} y1={y(threshold)} y2={y(threshold)} />
            <text className="qv-lab1d-note" x={plot.x + 4} y={y(threshold) - 3}>
              {`阈值 ${formatTick(threshold)}`}
            </text>
          </g>
        ) : null,
      )}
      {markers.map((marker, index) =>
        !Number.isFinite(marker.value) ? null : marker.axis === 'y' ? (
          <g key={marker.id} data-marker={marker.id}>
            <line className="qv-lab1d-ref" x1={plot.x} x2={plot.x + plot.width} y1={y(marker.value)} y2={y(marker.value)} />
            <text className="qv-lab1d-note" x={index % 2 === 0 ? plot.x + 4 : plot.x + plot.width - 4}
              y={y(marker.value) - 3} textAnchor={index % 2 === 0 ? 'start' : 'end'}>
              {truncateText(marker.label, plot.width - 8, KEY_FONT)}
            </text>
          </g>
        ) : marker.value >= t0 && marker.value <= t1 ? (
          <g key={marker.id} data-marker={marker.id}>
            <line className="qv-lab1d-ref" x1={x(marker.value)} x2={x(marker.value)} y1={plot.y} y2={plot.y + plot.height} />
            <text className="qv-lab1d-note" x={x(marker.value)} y={plot.y + plot.height - 4}
              textAnchor={marker.value <= (t0 + t1) / 2 ? 'start' : 'end'}>
              {truncateText(marker.label, plot.width / 2, KEY_FONT)}
            </text>
          </g>
        ) : null,
      )}
      {floorHits ? (
        <text className="qv-lab1d-note" data-floor-note="" x={plot.x + 4} y={y(LOG_FLOOR) - 4}>
          ≤ 1e-16
        </text>
      ) : null}
      {times.length > 0 ? (
        <SeriesKey box={keyBox} times={times} series={series} x={x} y={y} notes={seriesNotes} frame={showMax ? null : shown} />
      ) : null}
    </g>
  )
}

/** A detail-panel card holding one SeriesPlot, same frame as the stage. */
export function SeriesChart({
  chart,
  title,
  ...plot
}: Omit<SeriesPlotProps, 'rect'> & { chart: string; title: string }) {
  const titleId = useId()
  const width = 320
  const height = 200
  return (
    <figure className="qv-chart" data-chart={chart}>
      <figcaption className="qv-chart-title" id={titleId}>
        {title}
      </figcaption>
      <svg viewBox={`0 0 ${width} ${height}`} role="img" aria-labelledby={titleId}>
        <SeriesPlot rect={{ x: 0, y: 0, width, height }} {...plot} />
      </svg>
    </figure>
  )
}
