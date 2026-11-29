/**
 * The two spatial stationary views (spec §4.4 定态视图): `levels` — energy
 * lines between the classical turning points, faint outside, every ψ on its
 * own line at one arbitrary common scale — and `state` — the selected ψ (or
 * |ψ|² with Re/Im for a complex ring state) in real units.
 */
import { useId } from 'react'

import { linearScale, type Scale } from '../charts/axes'
import {
  formatMetricValue,
  headlineText,
  referenceEnergy,
  selectedLevel,
  type LevelModel,
  type Rect,
  type StationaryModel,
} from './model'
import { annotationLayout, axisFrame, gridSpacing, GRID_MIN_SPACING_PX, textWidth, truncateText } from './stageLayout'
import { boxExtent, paddedDomain, PlotAnnotations, potentialPath, spatialPath, StageAxes, StageDefs, svgId, Walls } from './StageFrame'

export interface StationaryViewProps {
  model: StationaryModel
  level: number
  overlays: readonly string[]
  rect: Rect
  onSelectLevel: (level: number) => void
}

/** Level lines closer than this on screen are "crowded": only the selected state keeps its ψ and hit band. */
export const CROWDED_GAP_PX = 24
/** Level metrics the `forbidden` overlay labels its shading with (see the plan's contract questions). */
export const FORBIDDEN_METRIC_IDS = ['forbidden_probability', 'decay_length'] as const

/**
 * The smallest screen gap between level lines, counting a degenerate pair
 * (the ring's ±m, drawn on one line) once; Infinity for fewer than two lines.
 */
export function distinctGap(ys: readonly number[]): number {
  const sorted = [...ys].sort((a, b) => a - b)
  const gaps = sorted.slice(1).map((value, index) => value - sorted[index]).filter((gap) => gap > 1e-6)
  return gaps.length === 0 ? Number.POSITIVE_INFINITY : Math.min(...gaps)
}

/**
 * The classically allowed x intervals of a level: its turning points read as
 * [a₀, b₀, a₁, b₁, …]. No (or an odd count of) turning points means allowed
 * everywhere, as in the infinite well and for a box state.
 */
export function allowedIntervals(level: LevelModel, extent: [number, number]): [number, number][] {
  const points = level.turningPoints
  if (points.length === 0 || points.length % 2 === 1) return [extent]
  const intervals: [number, number][] = []
  for (let index = 0; index < points.length; index += 2) intervals.push([points[index], points[index + 1]])
  return intervals
}

/** The complement of the allowed intervals inside the box: the classically forbidden x ranges. */
export function forbiddenIntervals(level: LevelModel, extent: [number, number]): [number, number][] {
  const forbidden: [number, number][] = []
  let from = extent[0]
  for (const [start, end] of allowedIntervals(level, extent)) {
    if (start > from) forbidden.push([from, start])
    from = Math.max(from, end)
  }
  if (from < extent[1]) forbidden.push([from, extent[1]])
  return forbidden
}

/** The `turning` and `forbidden` overlays of the selected level, shared by both views. */
function LevelOverlays({
  level,
  overlays,
  frame,
  x,
  extent,
}: {
  level: LevelModel
  overlays: readonly string[]
  frame: Rect
  x: Scale
  extent: [number, number]
}) {
  const bottom = frame.y + frame.height
  return (
    <g className="qv-lab1d-level-overlays">
      {overlays.includes('forbidden')
        ? forbiddenIntervals(level, extent).map(([start, end]) => (
            <rect
              key={start}
              className="qv-lab1d-forbidden"
              data-forbidden={`${start},${end}`}
              x={x(start)}
              y={frame.y}
              width={Math.max(0, x(end) - x(start))}
              height={frame.height}
            />
          ))
        : null}
      {overlays.includes('turning')
        ? level.turningPoints.map((point) => (
            <line key={point} className="qv-lab1d-turning" data-turning-point={point} x1={x(point)} x2={x(point)} y1={frame.y} y2={bottom} />
          ))
        : null}
    </g>
  )
}

/** Node ticks along the bottom when they are ≥ 4 px apart, else a note saying why they are absent. */
function GridTicks({ positions, frame, x }: { positions: readonly number[]; frame: Rect; x: Scale }) {
  const spacing = gridSpacing(positions, x)
  const bottom = frame.y + frame.height
  if (spacing < GRID_MIN_SPACING_PX) {
    return (
      <text className="qv-lab1d-note" data-grid-note="" x={frame.x + frame.width / 2} y={bottom - 20} textAnchor="middle">
        网格点过密（间距小于 4 px），未画出
      </text>
    )
  }
  return (
    <g className="qv-lab1d-grid-ticks" data-grid-ticks={positions.length}>
      {positions.map((position) => (
        <line key={position} x1={x(position)} x2={x(position)} y1={bottom - 5} y2={bottom} />
      ))}
    </g>
  )
}

/** The shading caption travels with the other annotations above the curves. */
function forbiddenCaption(level: LevelModel | null, overlays: readonly string[]): string[] {
  if (level === null || !overlays.includes('forbidden')) return []
  const details = FORBIDDEN_METRIC_IDS.map((id) => level.metrics.find((metric) => metric.id === id))
    .filter((metric) => metric !== undefined)
    .map((metric) => headlineText(metric))
    .join(' · ')
  return [details === '' ? '阴影：经典禁区' : `阴影：经典禁区 · ${details}`]
}

/** The `levels` view. */
export function LevelsView({ model, level, overlays, rect, onSelectLevel }: StationaryViewProps) {
  const ids = useId()
  const hatchId = svgId(ids, 'hatch')
  const clipId = svgId(ids, 'clip')
  const available = axisFrame(rect, false)
  const extent = boxExtent(model)
  const energies = model.levels.map((entry) => entry.energy)
  const potentialMin = Math.min(...model.potential.v.filter(Number.isFinite))
  const references = overlays.includes('ref') ? model.levels.map(referenceEnergy).filter((ref) => ref !== null) : []
  const domain = paddedDomain([potentialMin, ...energies, ...references], 0.06, 0.14)
  const selected = selectedLevel(model, level)
  const boundCount = model.runMetrics.find((metric) => metric.id === 'bound_count')
  const captions = [
    `纵向比例任意 · ${boundCount ? `束缚态 ${boundCount.value} 个` : `${model.levels.length} 个能级`}`,
    `符号约定：${model.signConvention}`,
    ...(overlays.includes('ref') ? ['虚线：参照能级'] : []),
    ...forbiddenCaption(selected, overlays),
  ]
  const header = annotationLayout(available, captions)
  const gapScale = linearScale(domain, [header.plot.height, 0])
  const minGap = distinctGap(energies.map(gapScale))
  const crowded = minGap < CROWDED_GAP_PX
  const annotations = crowded ? annotationLayout(available, [...captions, '能级拥挤：只画选中态']) : header
  const frame = annotations.plot
  const x = linearScale(extent, [frame.x, frame.x + frame.width])
  const y = linearScale(domain, [frame.y + frame.height, frame.y])
  const shown = crowded ? (selected === null ? [] : [selected]) : model.levels
  const peak = Math.max(0, ...shown.flatMap((entry) => entry.psiReal.map(Math.abs))) || 1
  // One arbitrary scale for every ψ drawn: 42 % of the tightest gap, or 18 % of the frame when crowded.
  const amplitude = (crowded ? 0.18 * frame.height : 0.42 * Math.min(minGap, frame.height)) / peak
  const psiPath = (entry: LevelModel): string =>
    spatialPath(model.x, entry.psiReal, extent, x, (value) => y(entry.energy) - amplitude * value)
  const lines = model.levels.map((entry) => {
    const isSelected = entry.level === selected?.level
    const lineY = y(entry.energy)
    const kind = entry.classification === 'box' ? 'qv-lab1d-box-state' : 'qv-lab1d-level'
    return (
      <g key={entry.level} data-level-line={entry.level} data-selected={isSelected ? 'true' : 'false'} data-classification={entry.classification}>
        <line className={`${kind} qv-lab1d-level-faint`} x1={frame.x} x2={frame.x + frame.width} y1={lineY} y2={lineY} />
        {allowedIntervals(entry, extent).map(([start, end]) => (
          <line key={start} className={kind} x1={x(Math.max(start, extent[0]))} x2={x(Math.min(end, extent[1]))} y1={lineY} y2={lineY} />
        ))}
      </g>
    )
  })
  // Labels are painted after all the curves so their paper halos cover crossings.
  const labels = model.levels.map((entry) => {
    const lineY = y(entry.energy)
    const isSelected = entry.level === selected?.level
    const isolated = model.levels.every((other) => other === entry || Math.abs(y(other.energy) - lineY) >= 16)
    if (!isSelected && !isolated) return null
    const forbidden = overlays.includes('forbidden') && entry.metrics.find((metric) => metric.id === 'forbidden_probability')
    const energy = `E = ${formatMetricValue(entry.energy)} Ha`
    const details = `${entry.label}${entry.boxFlag ? ' · 盒' : ''}${entry.classification === 'box' ? ' · 盒态' : ''}${forbidden ? ` · ${forbidden.label} ${formatMetricValue(forbidden.value)}` : ''}`
    return (
      <g key={entry.level}>
        <text className="qv-lab1d-level-value" x={frame.x + 12} y={lineY - 4}>{energy}</text>
        <text className="qv-lab1d-level-label" x={frame.x + frame.width - 12} y={lineY - 4} textAnchor="end">
          {truncateText(details, frame.width - 32 - textWidth(energy, 11), 11)}
        </text>
      </g>
    )
  })
  const referenceLines = overlays.includes('ref')
    ? shown.flatMap((entry) => {
        const reference = referenceEnergy(entry)
        return reference === null
          ? []
          : [<line key={entry.level} className="qv-lab1d-ref" data-reference-level={entry.level} x1={frame.x} x2={frame.x + frame.width} y1={y(reference)} y2={y(reference)} />]
      })
    : []
  return (
    <g className="qv-lab1d-view" data-stage-view="levels" data-box="body">
      <StageDefs hatchId={hatchId} clipId={clipId} frame={frame} />
      <StageAxes rect={rect} frame={frame} x={x} xDomain={extent} left={{ domain, title: 'E, V / Ha' }} />
      <g clipPath={`url(#${clipId})`}>
        <path className="qv-lab1d-potential" d={potentialPath(model.potential, extent, x, y, domain)} />
        {selected === null ? null : (
          <LevelOverlays level={selected} overlays={overlays} frame={frame} x={x} extent={extent} />
        )}
        {referenceLines}
        {lines}
        {shown.map((entry) => (
          <path
            key={entry.level}
            className={entry.classification === 'box' ? 'qv-lab1d-box-state' : 'qv-lab1d-num'}
            data-psi={entry.level}
            data-selected={entry.level === selected?.level ? 'true' : 'false'}
            d={psiPath(entry)}
          />
        ))}
        {labels}
      </g>
      {overlays.includes('grid') ? <GridTicks positions={model.x} frame={frame} x={x} /> : null}
      <Walls frame={frame} walls={model.walls} hatchId={hatchId} />
      {shown.map((entry) => {
        // Degenerate ring states share an energy line; each owns a separate hit target along it.
        const peers = shown.filter((other) => Math.abs(y(other.energy) - y(entry.energy)) <= 1e-6)
        const width = frame.width / peers.length
        const height = Math.min(frame.height, CROWDED_GAP_PX)
        return (
          <rect
            key={entry.level}
            className="qv-lab1d-hit"
            data-level={entry.level}
            data-export-omit=""
            x={frame.x + peers.indexOf(entry) * width}
            y={Math.max(frame.y, Math.min(frame.y + frame.height - height, y(entry.energy) - height / 2))}
            width={width}
            height={height}
            onClick={() => onSelectLevel(entry.level)}
          />
        )
      })}
      <PlotAnnotations layout={annotations} />
    </g>
  )
}

/** The `state` view: the selected level alone, in real units. */
export function StateView({ model, level, overlays, rect }: StationaryViewProps) {
  const ids = useId()
  const hatchId = svgId(ids, 'hatch')
  const clipId = svgId(ids, 'clip')
  const selected = selectedLevel(model, level)
  const complex = selected !== null && selected.psiImag !== null
  const boxState = selected?.classification === 'box'
  const annotations = annotationLayout(axisFrame(rect, complex), [
    selected === null ? '没有能级' : `${selected.label}${boxState ? ' · 盒态' : ''} · E = ${formatMetricValue(selected.energy)} Ha`,
    `符号约定：${model.signConvention}`,
    ...(complex ? ['实线：|ψ|²（右轴）· 虚线：Re ψ、Im ψ'] : []),
    ...forbiddenCaption(selected, overlays),
  ])
  const frame = annotations.plot
  const extent = boxExtent(model)
  const x = linearScale(extent, [frame.x, frame.x + frame.width])
  const real = selected?.psiReal ?? []
  const imag = selected?.psiImag ?? []
  const peak = Math.max(0, ...real.map(Math.abs), ...imag.map(Math.abs))
  const amplitude = (peak > 0 ? peak : 1) * 1.1
  const y = linearScale([-amplitude, amplitude], [frame.y + frame.height, frame.y])
  const density = real.map((value, index) => value * value + (complex ? imag[index] * imag[index] : 0))
  const densityTop = Math.max(...density, 0) > 0 ? Math.max(...density) * 1.1 : 1
  const yDensity = linearScale([0, densityTop], [frame.y + frame.height, frame.y])
  const path = (values: readonly number[], scale: Scale): string =>
    spatialPath(model.x, values, extent, x, scale)
  return (
    <g className="qv-lab1d-view" data-stage-view="state" data-box="body">
      <StageDefs hatchId={hatchId} clipId={clipId} frame={frame} />
      <StageAxes
        rect={rect}
        frame={frame}
        x={x}
        xDomain={extent}
        left={{ domain: [-amplitude, amplitude], title: complex ? 'Re ψ, Im ψ / bohr⁻¹ᐟ²' : 'ψ / bohr⁻¹ᐟ²' }}
        right={complex ? { domain: [0, densityTop], title: '|ψ|² / bohr⁻¹' } : undefined}
      />
      <g clipPath={`url(#${clipId})`}>
        <line className="qv-chart-axis-zero" x1={frame.x} x2={frame.x + frame.width} y1={y(0)} y2={y(0)} />
        {selected === null ? null : (
          <LevelOverlays level={selected} overlays={overlays} frame={frame} x={x} extent={extent} />
        )}
        {complex ? (
          <>
            <path className="qv-lab1d-num" data-psi-density="" d={path(density, yDensity)} />
            <path className="qv-lab1d-ref qv-lab1d-part-re" data-psi-part="re" d={path(real, y)} />
            <path className="qv-lab1d-ref qv-lab1d-part-im" data-psi-part="im" d={path(imag, y)} />
          </>
        ) : (
          <path className={boxState ? 'qv-lab1d-box-state' : 'qv-lab1d-num'} data-psi={selected?.level ?? 0} d={path(real, y)} />
        )}
      </g>
      {overlays.includes('grid') ? <GridTicks positions={model.x} frame={frame} x={x} /> : null}
      <Walls frame={frame} walls={model.walls} hatchId={hatchId} />
      <PlotAnnotations layout={annotations} />
    </g>
  )
}
