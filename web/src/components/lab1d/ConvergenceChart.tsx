import { useId } from 'react'

import { belowFloor, formatLogTick, LOG_FLOOR, logScale, logTicks } from '../charts/axes'
import { gappedPath } from '../charts/SeriesChart'
import { formatFinite } from '../format'
import { formatMetricValue, type ConvergenceModel, type Rect } from './model'
import { axisFrame, truncateText } from './stageLayout'

export interface ConvergencePlotProps {
  rect: Rect
  model: ConvergenceModel
  level: number
  /** The `point` overlay: add the one-sided point-sampling ladder (finite well). */
  showPoint: boolean
}

const FIXED2 = { kind: 'fixed', digits: 2 } as const
const KEY_FONT = 10

/** An error whose magnitude sits below the 1e-16 floor (an exact 0 included). */
const atFloor = (error: number | null): boolean => error !== null && belowFloor(Math.abs(error))

const orderText = (order: number | null): string => (order === null ? '未计算' : formatFinite(order, FIXED2))

/** The |error| domain of one level: every finite magnitude, floored at 1e-16, padded by ×3. */
export function convergenceDomain(values: readonly (number | null)[]): [number, number] {
  const magnitudes = values
    .filter((value): value is number => value !== null && Number.isFinite(value))
    .map((value) => Math.max(Math.abs(value), LOG_FLOOR))
  if (magnitudes.length === 0) return [LOG_FLOOR, 1]
  const low = Math.max(LOG_FLOOR, Math.min(...magnitudes) / 3)
  return [low, Math.max(Math.max(...magnitudes) * 3, low * 10)]
}

/**
 * |error| against Δx on log–log axes for the selected level (spec §4.4
 * convergence): the true error against the continuous reference as filled
 * dots, the Richardson estimates as hollow dots, a dashed slope-2 reference
 * through the coarsest true error, the observed order p, and with the
 * `point` overlay the point-sampling ladder as triangles.
 */
export function ConvergencePlot({ rect, model, level, showPoint }: ConvergencePlotProps) {
  const plot = axisFrame(rect, false)
  const entry = model.levels.find((candidate) => candidate.level === level) ?? model.levels[0]
  const point = showPoint ? (model.pointSampling?.find((candidate) => candidate.level === entry?.level) ?? null) : null
  if (entry === undefined || model.dx.length === 0) {
    return (
      <text className="qv-lab1d-note" data-box="convergence" x={rect.x + 4} y={rect.y + 14}>
        没有收敛阶梯
      </text>
    )
  }
  const dxLow = Math.min(...model.dx) / 1.5
  const dxHigh = Math.max(...model.dx) * 1.5
  const x = logScale([dxLow, dxHigh], [plot.x, plot.x + plot.width])
  const errors = [...entry.trueErrors, ...entry.estimates, ...(point?.errors ?? [])]
  const [low, high] = convergenceDomain(errors)
  const y = logScale([low, high], [plot.y + plot.height, plot.y])
  const at = (errors: readonly (number | null)[]): ([number, number] | null)[] =>
    errors.map((error, index) =>
      error === null || !Number.isFinite(error) ? null : [x(model.dx[index]), y(Math.abs(error))],
    )
  const trueAt = at(entry.trueErrors)
  // The slope-2 reference runs through the coarsest non-zero true error.
  const slopeIndex = entry.trueErrors.findIndex((error) => error !== null && Number.isFinite(error) && error !== 0)
  const slopeFrom =
    slopeIndex < 0 ? null : { dx: model.dx[slopeIndex], error: Math.abs(entry.trueErrors[slopeIndex] as number) }
  const floorHit = errors.some(atFloor)
  const keyWidth = Math.max(0, plot.width - 8)

  return (
    <g className="qv-lab1d-convergence" data-box="convergence" data-level-shown={entry.level}>
      <g className="qv-chart-grid">
        {logTicks(low, high, 5).map((tick) => (
          <line key={tick} x1={plot.x} x2={plot.x + plot.width} y1={y(tick)} y2={y(tick)} />
        ))}
      </g>
      <g className="qv-chart-axis" data-axis="y">
        {logTicks(low, high, 5).map((tick) => (
          <text key={tick} x={plot.x - 5} y={y(tick) + 3} textAnchor="end">
            {formatLogTick(tick)}
          </text>
        ))}
        <text className="qv-chart-axis-title" x={plot.x} y={rect.y + 11}>
          |误差| / Ha
        </text>
      </g>
      <g className="qv-chart-axis" data-axis="x">
        <line x1={plot.x} x2={plot.x + plot.width} y1={plot.y + plot.height} y2={plot.y + plot.height} />
        {model.dx.map((step) => (
          <text key={step} x={x(step)} y={plot.y + plot.height + 14} textAnchor="middle">
            {String(step)}
          </text>
        ))}
        <text className="qv-chart-axis-title" x={plot.x + plot.width} y={rect.y + rect.height - 3} textAnchor="end">
          Δx / bohr
        </text>
      </g>
      {slopeFrom === null ? null : (
        <path
          className="qv-lab1d-ref"
          data-slope-reference=""
          d={gappedPath([
            [x(dxHigh), y(slopeFrom.error * (dxHigh / slopeFrom.dx) ** 2)],
            [x(dxLow), y(slopeFrom.error * (dxLow / slopeFrom.dx) ** 2)],
          ])}
        />
      )}
      <path className="qv-lab1d-num" data-convergence-line="true" d={gappedPath(trueAt)} />
      {trueAt.map((position, index) =>
        position === null ? null : (
          <circle
            key={index}
            className={atFloor(entry.trueErrors[index]) ? 'qv-lab1d-hollow' : 'qv-lab1d-dot'}
            data-point="true"
            data-floor={atFloor(entry.trueErrors[index]) ? 'true' : undefined}
            cx={position[0]}
            cy={position[1]}
            r={4}
          />
        ),
      )}
      {at(entry.estimates).map((position, index) =>
        position === null ? null : (
          <circle
            key={index}
            className="qv-lab1d-hollow"
            data-point="estimate"
            data-floor={atFloor(entry.estimates[index]) ? 'true' : undefined}
            cx={position[0]}
            cy={position[1]}
            r={4}
          />
        ),
      )}
      {point === null ? null : (
        <g data-point-sampling="">
          <path className="qv-lab1d-num qv-lab1d-series-3" d={gappedPath(at(point.errors))} />
          {at(point.errors).map((position, index) =>
            position === null ? null : (
              <path
                key={index}
                className={atFloor(point.errors[index]) ? 'qv-lab1d-hollow qv-lab1d-series-3' : 'qv-lab1d-glyph qv-lab1d-series-3'}
                data-point="point"
                data-floor={atFloor(point.errors[index]) ? 'true' : undefined}
                d={`M${position[0].toFixed(2)},${(position[1] - 4).toFixed(2)}l4,8h-8Z`}
              />
            ),
          )}
        </g>
      )}
      {floorHit ? (
        <text className="qv-lab1d-note" data-floor-note="" x={plot.x + 4} y={y(LOG_FLOOR) - 4}>
          ≤ 1e-16
        </text>
      ) : null}
      <g className="qv-lab1d-key-block">
        {[
          `${entry.label} · p = ${orderText(entry.order)}`,
          '实心：真实误差 · 空心：Richardson 估计',
          '虚线：斜率 2',
          ...(point === null ? [] : [`三角：单侧逐点取样 p = ${orderText(point.order)}`]),
          ...(point?.errors[0] == null ? [] : [`逐点取样误差（Δx = ${model.dx[0]}）${formatMetricValue(point.errors[0])} Ha`]),
        ].map((line, row) => (
          <text key={line} className="qv-lab1d-key" x={plot.x + 4} y={plot.y + 12 + row * 13}>
            {truncateText(line, keyWidth, KEY_FONT)}
          </text>
        ))}
      </g>
    </g>
  )
}

/** The detail-panel card: the same plot for the selected level. */
export function ConvergenceChart({ model, level, showPoint }: Omit<ConvergencePlotProps, 'rect'>) {
  const titleId = useId()
  const label = (model.levels.find((entry) => entry.level === level) ?? model.levels[0])?.label ?? ''
  return (
    <figure className="qv-chart" data-chart="convergence">
      <figcaption className="qv-chart-title" id={titleId}>
        {`网格收敛 · ${label}`}
      </figcaption>
      <svg viewBox="0 0 320 200" role="img" aria-labelledby={titleId}>
        <ConvergencePlot rect={{ x: 0, y: 0, width: 320, height: 200 }} model={model} level={level} showPoint={showPoint} />
      </svg>
    </figure>
  )
}
