/**
 * Which series the evolution's `observable` and `diagnostics` views draw,
 * decided from contract series ids only (contract "Series ids, evolution").
 * The stage and the detail panel's 图表 cards both read these, so the two
 * pictures of one run cannot disagree.
 */
import type { SeriesMarker } from '../charts/SeriesChart'
import { formatFinite } from '../format'
import {
  formatMetricValue,
  isSplitOperator,
  seriesById,
  type EvolutionModel,
  type SeriesModel,
} from './model'

export interface SeriesPlotModel {
  series: readonly SeriesModel[]
  scale: 'linear' | 'log'
  yTitle: string
  markers: readonly SeriesMarker[]
  seriesNotes: Readonly<Record<string, string>>
}

/** The split-operator energy curve's label (spec §4.4 diagnostics). */
export const SPLIT_ENERGY_NOTE = 'O(Δt²) 起伏，不是漂移'

/**
 * The key observable (spec §4.4): P_R and Φ for the barrier, P_R (with its
 * two-level reference) for the double well, ⟨x⟩ otherwise. The run-scope
 * headline metrics of the `observable` view become rules: a time-valued one
 * (a predicted period) is a vertical rule; one in the series' unit is a
 * dashed horizontal rule at its reference, or at its value when it has none
 * (so T̄ and T(E₀) are two rules with two labels).
 */
export function observablePlot(model: EvolutionModel): SeriesPlotModel {
  const ids = seriesById(model, 'flux_right') !== null
    ? ['p_right', 'flux_right']
    : seriesById(model, 'p_right') !== null
      ? ['p_right']
      : ['mean_x']
  const series = ids.map((id) => seriesById(model, id)).filter((entry): entry is SeriesModel => entry !== null)
  const unit = series[0]?.unit ?? null
  const yTitle =
    unit === null ? series.map((entry) => entry.label).join('、') : `${series[0].label} / ${unit}`
  const markers: SeriesMarker[] = []
  for (const id of model.headlineIds.observable ?? []) {
    const metric = model.runMetrics.find((entry) => entry.id === id)
    if (metric === undefined) continue
    if (metric.unit === 'ħ/Eₕ') {
      markers.push({ id, axis: 'x', value: metric.value, label: `${metric.label} = ${formatMetricValue(metric.value)}` })
    } else if (metric.unit === unit) {
      const value = metric.reference ?? metric.value
      if (id === 'transmission_mean' || id === 'transmission_plane_wave' ||
          (id === 'p_right_final' && metric.referenceKind === '动量平均透射率')) {
        // T̄ references T(E₀), which is also a headline in its own right.
        // Coalesce by quantity so equal numeric results can still have two distinct meanings.
        const mean = id === 'p_right_final' || (id === 'transmission_mean' && metric.reference === null)
        const quantity = mean ? 'transmission_mean' : 'transmission_plane_wave'
        if (markers.some((marker) => marker.id === quantity)) continue
        const label = `${mean ? 'T̄' : 'T(E₀)'} = ${formatFinite(value, { kind: 'magnitude', digits: 5 })}`
        markers.push({ id: quantity, axis: 'y', value, label })
      } else {
        const label = metric.reference === null ? `${metric.label} =` : metric.referenceKind
        markers.push({ id, axis: 'y', value, label: `${label} ${formatMetricValue(value)}` })
      }
    }
  }
  return { series, scale: 'linear', yTitle, markers, seriesNotes: {} }
}

/** Every log-scale series (the conservation ledger and the edge band), on the fixed [1e-16, …] axis. */
export function diagnosticsPlot(model: EvolutionModel): SeriesPlotModel {
  return {
    series: model.series.filter((entry) => entry.scale === 'log'),
    scale: 'log',
    yTitle: '相对误差与概率',
    markers: [],
    seriesNotes: isSplitOperator(model) ? { energy_drift: SPLIT_ENERGY_NOTE } : {},
  }
}
