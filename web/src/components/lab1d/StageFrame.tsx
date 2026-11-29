/**
 * The stage furniture every spatial view shares (spec §4.4 舞台): the x axis
 * over the whole computational box, the left and optional right axes, the
 * three wall kinds (physical hatched band 「无限高墙」, computational thin bar
 * 「计算盒壁」, periodic double line 「两端相接」) and V(x) with exact vertical
 * steps from the knots.
 */
import { formatTick, linearScale, linePath, niceTicks, type Scale } from '../charts/axes'
import type { Lab1dModel, PotentialModel, Rect, WallKind } from './model'
import type { annotationLayout } from './stageLayout'

const WALL_LABELS: Readonly<Record<WallKind, string>> = {
  physical: '无限高墙',
  computational: '计算盒壁',
  periodic: '两端相接',
}

/** The x extent drawn: both boundary nodes for Dirichlet, [x₀, x₀ + L) for a periodic grid. */
export function boxExtent(model: Lab1dModel): [number, number] {
  const x = model.x
  const first = x[0] ?? 0
  const last = x[x.length - 1] ?? 1
  if (model.walls.right !== 'periodic' || x.length < 2) return last > first ? [first, last] : [first, first + 1]
  return [first, last + (last - x[x.length - 2])]
}

/** A padded span over the finite `values`; [0, 1] when there are none. */
export function paddedDomain(values: readonly number[], lowPad: number, highPad: number): [number, number] {
  const finite = values.filter(Number.isFinite)
  if (finite.length === 0) return [0, 1]
  const low = Math.min(...finite)
  const high = Math.max(...finite)
  const span = high > low ? high - low : Math.max(Math.abs(high), 1)
  return [low - lowPad * span, high + highPad * span]
}

/** Close a half-open periodic sample with its first value at the right seam. */
export function spatialPath(
  positions: readonly number[], values: readonly number[], extent: [number, number], x: Scale, y: Scale,
): string {
  const points = values.map((value, index): [number, number] => [x(positions[index]), y(value)])
  if (values.length > 0 && positions[positions.length - 1] < extent[1]) points.push([x(extent[1]), y(values[0])])
  return linePath(points)
}

/**
 * V(x) as drawn: through the knots with their duplicated edges (a vertical
 * step at every jump) extended to both box ends, or through the display
 * points for a smooth potential. Values are clamped into the axis range so a
 * steep parabola leaves the frame at its edge instead of flying off.
 */
export function potentialPath(potential: PotentialModel, extent: [number, number], x: Scale, y: Scale, clamp: [number, number]): string {
  const bounded = (value: number): number => Math.min(clamp[1], Math.max(clamp[0], value))
  const knots = potential.knots
  const toY = (v: number) => y(bounded(v))
  if (knots === null) return spatialPath(potential.x, potential.v, extent, x, toY)
  return linePath([
    [x(extent[0]), toY(knots.v[0])],
    ...knots.x.map((position, index): [number, number] => [x(position), toY(knots.v[index])]),
    [x(extent[1]), toY(knots.v[knots.v.length - 1])],
  ])
}

export interface AxisSpec {
  domain: [number, number]
  title: string
}

/** Specification notes occupy their own header above the data rectangle. */
export function PlotAnnotations({ layout }: { layout: ReturnType<typeof annotationLayout> }) {
  return (
    <g className="qv-lab1d-annotations">
      <title>{layout.captions.join('\n')}</title>
      {layout.labels.map(({ text, x, y }, index) => (
        <text key={index} className="qv-lab1d-key" x={x} y={y}>{text}</text>
      ))}
    </g>
  )
}

/** The x axis, the left y axis and (for the density view) the right energy axis, all inside `rect`. */
export function StageAxes({
  rect,
  frame,
  x,
  xDomain,
  left,
  right,
}: {
  rect: Rect
  frame: Rect
  x: Scale
  xDomain: [number, number]
  left: AxisSpec
  right?: AxisSpec
}) {
  const bottom = frame.y + frame.height
  const yLeft = linearScale(left.domain, [bottom, frame.y])
  const yRight = right === undefined ? null : linearScale(right.domain, [bottom, frame.y])
  const xTickCount = frame.width >= 480 ? 6 : 4
  return (
    <g className="qv-lab1d-axes">
      <g className="qv-chart-grid">
        {niceTicks(left.domain[0], left.domain[1], 4).map((tick) => (
          <line key={tick} x1={frame.x} x2={frame.x + frame.width} y1={yLeft(tick)} y2={yLeft(tick)} />
        ))}
      </g>
      <g className="qv-chart-axis" data-axis="x">
        <line x1={frame.x} x2={frame.x + frame.width} y1={bottom} y2={bottom} />
        {niceTicks(xDomain[0], xDomain[1], xTickCount).map((tick) => (
          <text key={tick} x={x(tick)} y={bottom + 14} textAnchor="middle">
            {formatTick(tick)}
          </text>
        ))}
        <text className="qv-chart-axis-title" x={frame.x + frame.width} y={rect.y + rect.height - 3} textAnchor="end">
          x / bohr
        </text>
      </g>
      <g className="qv-chart-axis" data-axis="y">
        <line x1={frame.x} x2={frame.x} y1={frame.y} y2={bottom} />
        {niceTicks(left.domain[0], left.domain[1], 4).map((tick) => (
          <text key={tick} x={frame.x - 5} y={yLeft(tick) + 3} textAnchor="end">
            {formatTick(tick)}
          </text>
        ))}
        <text className="qv-chart-axis-title" x={frame.x} y={rect.y + 11}>
          {left.title}
        </text>
      </g>
      {right === undefined || yRight === null ? null : (
        <g className="qv-chart-axis" data-axis="energy">
          <line x1={frame.x + frame.width} x2={frame.x + frame.width} y1={frame.y} y2={bottom} />
          {niceTicks(right.domain[0], right.domain[1], 4).map((tick) => (
            <text key={tick} x={frame.x + frame.width + 5} y={yRight(tick) + 3} textAnchor="start">
              {formatTick(tick)}
            </text>
          ))}
          <text className="qv-chart-axis-title" x={rect.x + rect.width - 2} y={rect.y + 11} textAnchor="end">
            {right.title}
          </text>
        </g>
      )}
    </g>
  )
}

/** The two box ends, drawn by kind and labelled in words, not by colour alone. */
export function Walls({ frame, walls, hatchId }: { frame: Rect; walls: Lab1dModel['walls']; hatchId: string }) {
  const bottom = frame.y + frame.height
  const side = (edge: 'left' | 'right', kind: WallKind) => {
    const at = edge === 'left' ? frame.x : frame.x + frame.width
    const inward = edge === 'left' ? 1 : -1
    const band =
      kind === 'physical' ? (
        <rect
          className="qv-lab1d-wall-physical"
          x={edge === 'left' ? at : at - 10}
          y={frame.y}
          width={10}
          height={frame.height}
          fill={`url(#${hatchId})`}
        />
      ) : kind === 'computational' ? (
        <rect className="qv-lab1d-wall-computational" x={edge === 'left' ? at : at - 3} y={frame.y} width={3} height={frame.height} />
      ) : (
        <g className="qv-lab1d-wall-periodic">
          <line x1={at} x2={at} y1={frame.y} y2={bottom} />
          <line x1={at + inward * 3} x2={at + inward * 3} y1={frame.y} y2={bottom} />
        </g>
      )
    return (
      <g key={edge} data-wall={edge} data-wall-kind={kind}>
        {band}
        <text
          className="qv-lab1d-wall-label"
          x={at + inward * 13}
          y={bottom - 6}
          textAnchor={edge === 'left' ? 'start' : 'end'}
        >
          {WALL_LABELS[kind]}
        </text>
      </g>
    )
  }
  return (
    <g className="qv-lab1d-walls">
      {side('left', walls.left)}
      {side('right', walls.right)}
    </g>
  )
}

/** The hatch the physical walls are filled with; ids come from the view's useId. */
export function StageDefs({ hatchId, clipId, frame }: { hatchId: string; clipId: string; frame: Rect }) {
  return (
    <defs>
      <pattern id={hatchId} width={6} height={6} patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
        <line className="qv-lab1d-hatch" x1={0} y1={0} x2={0} y2={6} />
      </pattern>
      <clipPath id={clipId}>
        <rect x={frame.x} y={frame.y} width={frame.width} height={frame.height} />
      </clipPath>
    </defs>
  )
}

/** An id React's useId can hand out, made safe inside url(#…). */
export function svgId(raw: string, suffix: string): string {
  return `qv${raw.replace(/[^A-Za-z0-9_-]/g, '')}-${suffix}`
}
