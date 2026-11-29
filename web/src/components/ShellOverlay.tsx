import { PanelRightOpen } from 'lucide-react'
import type { ReactNode, Ref, RefObject } from 'react'

import type { SceneStatus } from '../api/types'
import { EmbedBar } from './EmbedBar'
import { GuideDialog } from './GuideDialog'
import { Header } from './Header'
import { LoadingOverlay } from './LoadingOverlay'
import { StatusChip } from './StatusChip'

/**
 * What both workbenches share: the layout flags, which panel is open, the
 * guide, and the workbench switch (null in embed). LabShell owns it, so an
 * open panel stays open across a switch of workbench.
 */
export interface ShellProps {
  embed: boolean
  compact: boolean
  mobile: boolean
  controlsOpen: boolean
  onControlsChange(open: boolean): void
  detailOpen: boolean
  onOpenDetail(): void
  onCloseDetail(): void
  detailOpenerRef: RefObject<HTMLButtonElement | null>
  guideOpen: boolean
  onOpenGuide(): void
  onCloseGuide(): void
  /**
   * The workbench switch, or null (embed). It sits in the header at >= 1181 px
   * and in the head of the control panel at <= 1180 px (spec §4.4).
   */
  switcher: ReactNode
}

export interface ShellOverlayProps {
  shell: ShellProps
  /** What the status chip reads. */
  status: SceneStatus
  /** The workbench's control panel (or its round button). */
  controls: ReactNode
  /** The 3D search pill; the 1D workbench has none. */
  search?: ReactNode
  /** The workbench's detail panel. */
  inspector: ReactNode
  timePill: ReactNode
  legend: ReactNode
  /** The loading card: only while there is no frame to keep. */
  loading: boolean
  loadingDetail?: string
  overlayRef?: Ref<HTMLDivElement>
}

/**
 * The glass chrome over the stage, in the order the shell always had:
 * header, status, controls, search, detail opener, detail panel, time pill,
 * legend, embed link, loading card, guide. Every direct child carries
 * `data-chrome` (App.test.tsx), and embed mode keeps only the status, the
 * time pill, the legend and the open-in-lab link.
 */
export function ShellOverlay({
  shell,
  status,
  controls,
  search = null,
  inspector,
  timePill,
  legend,
  loading,
  loadingDetail,
  overlayRef,
}: ShellOverlayProps) {
  const { embed } = shell
  return (
    <div className="qv-overlay" ref={overlayRef}>
      {embed ? null : <Header onOpenGuide={shell.onOpenGuide} switcher={shell.compact ? null : shell.switcher} />}
      <StatusChip status={status} />
      {embed ? null : controls}
      {embed ? null : search}
      {embed || shell.detailOpen ? null : (
        <button
          type="button"
          className="qv-detail-toggle qv-glass"
          data-chrome=""
          ref={shell.detailOpenerRef}
          aria-controls="science-inspector"
          aria-expanded={false}
          aria-label="打开科学详情"
          title="打开科学详情"
          onClick={shell.onOpenDetail}
        >
          <PanelRightOpen size={18} aria-hidden="true" />
          <span>科学详情</span>
        </button>
      )}
      {embed ? null : inspector}
      {timePill}
      {legend}
      {embed ? <EmbedBar /> : null}
      {/*
        Keyed to `loading` alone, deliberately: `refreshing` means a frame is
        still on screen and still true, and the status chip already says a
        newer one is on its way.
      */}
      <LoadingOverlay visible={loading} detail={loadingDetail} />
      {embed ? null : <GuideDialog open={shell.guideOpen} onClose={shell.onCloseGuide} />}
    </div>
  )
}
