/**
 * The evolution `density` view (spec §4.4 演化视图): |ψ|² filled on a y range
 * fixed for the whole run, V(x) and the dash-dot ⟨H⟩ on the right energy
 * axis, the region probabilities, and the overlays re / im / ref / mean.
 * Path strings are memoised per frame; nothing here depends on playback.
 */
import { useId, useMemo } from 'react'

import { linearScale } from '../charts/axes'
import {
  clampFrame,
  formatMetricValue,
  seriesById,
  type EvolutionModel,
  type Rect,
} from './model'
import { axisFrame, overlayReason, truncateText } from './stageLayout'
import { boxExtent, paddedDomain, potentialPath, spatialPath, StageAxes, StageDefs, svgId, Walls } from './StageFrame'

export interface DensityViewProps {
  model: EvolutionModel
  frame: number
  overlays: readonly string[]
  rect: Rect
}

/** Region series and where their labels sit across the frame. */
const REGION_LABELS = [
  { id: 'p_left', at: 1 / 6 },
  { id: 'p_barrier', at: 1 / 2 },
  { id: 'p_right', at: 5 / 6 },
] as const

/**
 * The right energy axis: from min(V, ⟨H⟩) to twice ⟨H⟩'s height above it,
 * stretched to include a barrier top up to four times that height, padded 8 %.
 */
export function energyDomain(model: EvolutionModel): [number, number] {
  const potential = model.potential.v.filter(Number.isFinite)
  const low = Math.min(model.energy0, ...potential)
  const rise = Math.max(model.energy0 - low, 1e-9)
  const top = Math.max(...potential, low)
  const high = top <= low + 4 * rise ? Math.max(low + 2 * rise, top) : low + 2 * rise
  return paddedDomain([low, high], 0.08, 0.08)
}

/** Split a circular spread at the periodic seam, drawing both ends on the same x axis. */
export function spreadIntervals(mean: number, sigma: number, [left, right]: [number, number], periodic: boolean): [number, number][] {
  const start = mean - sigma
  const end = mean + sigma
  const period = right - left
  if (periodic) {
    if (2 * sigma >= period) return [[left, right]]
    if (start < left) return [[start + period, right], [left, end]]
    if (end > right) return [[start, right], [left, end - period]]
  }
  return [[Math.max(left, start), Math.min(right, end)]]
}

export function DensityView({ model, frame, overlays, rect }: DensityViewProps) {
  const ids = useId()
  const hatchId = svgId(ids, 'hatch')
  const clipId = svgId(ids, 'clip')
  const gradientId = svgId(ids, 'density')
  const shown = clampFrame(model, frame)
  const box = axisFrame(rect, true)
  const extent = useMemo(() => boxExtent(model), [model])
  const bottom = box.y + box.height
  const x = useMemo(() => linearScale(extent, [box.x, box.x + box.width]), [extent, box.x, box.width])
  const densityTop = Math.max(model.densityMax, 1e-300) * 1.08
  const energy = useMemo(() => energyDomain(model), [model])
  const yEnergy = linearScale(energy, [bottom, box.y])
  const paths = useMemo(() => {
    const y = linearScale([0, densityTop], [bottom, box.y])
    const amplitude = Math.sqrt(densityTop)
    const yPart = linearScale([-amplitude, amplitude], [bottom, box.y])
    const real = model.psiReal[shown] ?? []
    const imag = model.psiImag[shown] ?? []
    const density = real.map((value, index) => value * value + imag[index] * imag[index])
    const line = spatialPath(model.x, density, extent, x, y)
    const reference = model.referenceDensity?.[shown] ?? null
    return {
      area: line && `${line}L${x(extent[1]).toFixed(2)},${bottom.toFixed(2)}L${x(extent[0]).toFixed(2)},${bottom.toFixed(2)}Z`,
      line,
      real: spatialPath(model.x, real, extent, x, yPart),
      imag: spatialPath(model.x, imag, extent, x, yPart),
      reference: reference === null ? null : spatialPath(model.x, reference, extent, x, y),
    }
  }, [model, shown, x, extent, densityTop, bottom, box.y])
  const showParts = overlays.includes('re') || overlays.includes('im')
  const partsReason = showParts ? overlayReason(model, 're', shown, rect.width) : null
  const mean = seriesById(model, 'mean_x')?.values[shown]
  const sigma = seriesById(model, 'sigma_x')?.values[shown]
  const energyY = yEnergy(model.energy0)
  const spreadY = Math.min(bottom, box.y + 34)
  return (
    <g className="qv-lab1d-view" data-stage-view="density" data-box="body" data-frame={shown}>
      <StageDefs hatchId={hatchId} clipId={clipId} frame={box} />
      <defs>
        <linearGradient id={gradientId} x1="0" x2="0" y1="0" y2="1">
          <stop offset="0%" stopColor="var(--qv-paper-accent)" stopOpacity={0.18} />
          <stop offset="100%" stopColor="var(--qv-paper-accent)" stopOpacity={0.02} />
        </linearGradient>
      </defs>
      <StageAxes
        rect={rect}
        frame={box}
        x={x}
        xDomain={extent}
        left={{ domain: [0, densityTop], title: '|ψ|² / bohr⁻¹' }}
        right={{ domain: energy, title: 'V, ⟨H⟩ / Ha' }}
      />
      <g clipPath={`url(#${clipId})`}>
        <path className="qv-lab1d-potential" data-potential="" d={potentialPath(model.potential, extent, x, yEnergy, energy)} />
        <path className="qv-lab1d-density-area" fill={`url(#${gradientId})`} d={paths.area} />
        <path className="qv-lab1d-num" data-density={shown} d={paths.line} />
        {overlays.includes('ref') && paths.reference !== null ? (
          <path className="qv-lab1d-ref" data-reference-density={shown} d={paths.reference} />
        ) : null}
        {partsReason === null && overlays.includes('re') ? <path className="qv-lab1d-part-re" data-psi-part="re" d={paths.real} /> : null}
        {partsReason === null && overlays.includes('im') ? <path className="qv-lab1d-part-im" data-psi-part="im" d={paths.imag} /> : null}
        <line className="qv-lab1d-energy" data-energy-expectation="" x1={box.x} x2={box.x + box.width} y1={energyY} y2={energyY} />
        {overlays.includes('mean') && mean !== undefined && sigma !== undefined && Number.isFinite(mean) && Number.isFinite(sigma) ? (
          <g className="qv-lab1d-mean" data-mean={mean}>
            <line x1={x(mean)} x2={x(mean)} y1={box.y} y2={bottom} />
            {spreadIntervals(mean, sigma, extent, model.walls.left === 'periodic').map(([a, b]) => (
              <line key={a} x1={x(a)} x2={x(b)} y1={spreadY} y2={spreadY} />
            ))}
            <text className="qv-lab1d-note" x={Math.max(box.x, Math.min(box.x + box.width - 48, x(mean) + 4))} y={spreadY - 4}>
              ⟨x⟩ ± σₓ
            </text>
          </g>
        ) : null}
      </g>
      <text className="qv-lab1d-energy-label" x={box.x + box.width - 14} y={Math.max(box.y + 10, Math.min(bottom - 4, energyY - 4))} textAnchor="end">
        {`⟨H⟩ = ${formatMetricValue(model.energy0)} Ha`}
      </text>
      {REGION_LABELS.map(({ id, at }) => {
        const series = seriesById(model, id)
        const value = series?.values[shown]
        return series === null || value === undefined ? null : (
          <text key={id} className="qv-lab1d-region" data-region={id} x={box.x + box.width * at} y={box.y + 12} textAnchor="middle">
            {truncateText(`${series.label} = ${formatMetricValue(value)}`, box.width / 3 - 4, 11)}
          </text>
        )
      })}
      {showParts ? (
        <text className="qv-lab1d-note" x={box.x + 14} y={Math.max(box.y + 10, bottom - 20)}>
          {truncateText(partsReason ?? `符号约定：${model.signConvention} · Re ψ、Im ψ 按 √max|ψ|² 缩放`, Math.max(0, box.width - 28), 10)}
        </text>
      ) : null}
      <Walls frame={box} walls={model.walls} hatchId={hatchId} />
    </g>
  )
}
