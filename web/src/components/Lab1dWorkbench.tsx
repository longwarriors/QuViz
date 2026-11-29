import { useEffect, useMemo, useState } from 'react'

import { staticCatalogSpec } from '../api/capability'
import { experimentOptions, parameterControls } from '../api/lab1dCapability'
import type { SceneStatus } from '../api/types'
import { useLab1dCatalog } from '../state/lab1dCatalog'
import { isLab1dLinkPending } from '../state/urlState'
import { toggledOverlays, useLab1dStore } from '../state/useLab1dStore'
import { ErrorBoundary, LabFailure } from './ErrorBoundary'
import { Lab1dControlsView } from './lab1d/Lab1dControlsView'
import { Lab1dInspectorView } from './lab1d/Lab1dInspectorView'
import { Lab1dLegend } from './lab1d/Lab1dLegend'
import { Lab1dStage } from './lab1d/Lab1dStage'
import { Lab1dTimePill } from './lab1d/Lab1dTimePill'
import { overlayReason } from './lab1d/stageLayout'
import { useStageInsets } from './lab1dLayout'
import { ShellOverlay, type ShellProps } from './ShellOverlay'
import { lab1dSceneStatus, lab1dStageStatus, useLab1dAsset } from './useLab1dAsset'
import { useLab1dClock } from './useLab1dClock'

/** The id of the 图表 tab's summary table, which the stage svg is described by (spec §4.4). */
export const LAB1D_SUMMARY_TABLE_ID = 'lab1d-summary-table'
/** The loading card's second line on this workbench: nothing here is uploaded to a GPU. */
export const LAB1D_LOADING_DETAIL = '求解或读取载荷 · 校验 · SVG 绘制'

/**
 * The one-dimensional workbench (spec §4.4, D15–D17): an SVG stage in
 * `.qv-stage` -- no WebGL, no `<canvas>` -- and its glass chrome. None of the
 * 3D stage, time pill, legend, search or catalogues is mounted here; the only
 * requests are the 1D catalogue and the payload on screen.
 */
export function Lab1dWorkbench({ shell }: { shell: ShellProps }) {
  const catalog = useLab1dCatalog()
  const selection = useLab1dStore()
  const experiments = catalog.experiments
  const entry = experiments?.find((candidate) => candidate.id === selection.experimentId) ?? null
  const staticMode = staticCatalogSpec() !== null
  const asset = useLab1dAsset(entry, selection.values)
  const model = asset.model
  const clock = useLab1dClock(model?.kind === 'evolution' ? model.times.length : 1)
  const [overlay, setOverlay] = useState<HTMLDivElement | null>(null)
  const [stageCrash, setStageCrash] = useState<string | null>(null)
  const insets = useStageInsets(
    overlay,
    shell.mobile ? 12 : 16,
    `${shell.controlsOpen}|${shell.detailOpen}|${shell.embed}|${shell.compact}|${shell.mobile}|${model?.kind ?? ''}`,
  )
  const plotWidth = window.innerWidth - insets.left - insets.right
  const options = useMemo(() => experimentOptions(experiments ?? []), [experiments])
  const parameters = useMemo(() => entry === null ? [] : parameterControls(entry, selection.values, staticMode),
    [entry, selection.values, staticMode])
  const levels = asset.status === 'ready' && model?.kind === 'stationary' ? model.levels : undefined
  const overlays = (entry?.overlays ?? []).map((id) => ({
    id,
    active: selection.overlays.includes(id),
    reason: model === null ? null : overlayReason(model, id, clock.frame, plotWidth),
  }))

  // No link is choosing an experiment: open the first one of the catalogue.
  useEffect(() => {
    if (experiments === null || experiments.length === 0) return
    if (selection.experimentId !== null || isLab1dLinkPending()) return
    useLab1dStore.getState().selectExperiment(experiments[0])
  }, [experiments, selection.experimentId])

  // A level the payload does not have (a coarser grid has fewer states) becomes its highest.
  useEffect(() => {
    if (levels && selection.level >= levels.length) selection.setLevel(levels.length - 1)
  }, [levels, selection.level, selection.setLevel])

  const catalogError = catalog.status === 'error' ? `一维实验目录无法加载：${catalog.error}` : null
  const failure = stageCrash ?? catalogError
  const status: SceneStatus = failure === null ? lab1dSceneStatus(asset) : { loading: false, error: failure }
  const stageStatus = failure === null ? lab1dStageStatus(asset) : 'error'

  return (
    <>
      <div className="qv-stage">
        <ErrorBoundary
          onError={(error) => setStageCrash(`一维舞台无法显示：${error.message}`)}
          fallback={(error, reset) => (
            <LabFailure
              title="一维舞台无法显示"
              error={error}
              onRetry={() => {
                setStageCrash(null)
                reset()
              }}
            />
          )}
        >
          <Lab1dStage
            model={model}
            view={selection.view}
            overlays={selection.overlays}
            level={selection.level}
            frame={clock.frame}
            insets={insets}
            onSelectLevel={selection.setLevel}
            status={stageStatus}
            describedBy={shell.embed ? undefined : LAB1D_SUMMARY_TABLE_ID}
          />
        </ErrorBoundary>
      </div>
      <ShellOverlay
        shell={shell}
        overlayRef={setOverlay}
        status={status}
        controls={
          <Lab1dControlsView
            experiments={options}
            selection={{ experimentId: entry?.id ?? '', level: selection.level, view: selection.view }}
            parameters={parameters}
            views={entry?.views ?? []}
            overlays={overlays}
            staticMode={staticMode}
            levels={levels}
            notPrecomputed={asset.status === 'unavailable' ? asset.error : null}
            open={shell.controlsOpen}
            onOpenChange={shell.onControlsChange}
            headSlot={shell.compact ? shell.switcher : null}
            onExperiment={(id) => {
              const next = experiments?.find((candidate) => candidate.id === id)
              if (next) selection.selectExperiment(next)
            }}
            onView={selection.setView}
            onParameter={selection.setValue}
            onLevel={selection.setLevel}
            onOverlay={(id, active) => {
              if (entry) selection.setOverlays(toggledOverlays(entry, selection.overlays, id, active))
            }}
          />
        }
        inspector={
          <Lab1dInspectorView
            model={model}
            status={stageStatus}
            errorText={failure ?? (asset.status === 'error' ? asset.error : null)}
            level={selection.level}
            frame={clock.frame}
            overlays={selection.overlays}
            describedBy={LAB1D_SUMMARY_TABLE_ID}
            references={asset.references}
            staticMode={staticMode}
            roundTripMs={asset.roundTripMs}
            open={shell.detailOpen}
            mobileOpen={shell.mobile && shell.detailOpen}
            onClose={shell.onCloseDetail}
          />
        }
        timePill={
          <Lab1dTimePill model={model} {...clock} compact={shell.embed} />
        }
        legend={
          <Lab1dLegend
            model={model}
            view={selection.view}
            overlays={selection.overlays}
            defaultExpanded={!shell.embed && !shell.mobile}
          />
        }
        loading={status.loading}
        loadingDetail={entry === null ? '正在载入一维实验目录…' : LAB1D_LOADING_DETAIL}
      />
    </>
  )
}
