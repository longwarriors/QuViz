import { useCallback, useEffect, useRef, useState, useSyncExternalStore } from 'react'

import type { SceneStatus } from './api/types'
import { ControlPanel } from './components/ControlPanel'
import { ErrorBoundary, LabFailure } from './components/ErrorBoundary'
import { Inspector } from './components/Inspector'
import { Lab1dWorkbench } from './components/Lab1dWorkbench'
import { Lab2dWorkbench } from './components/Lab2dWorkbench'
import { Legend } from './components/Legend'
import { OrbitalCanvas } from './components/OrbitalCanvas'
import { RadialWorkbench } from './components/RadialWorkbench'
import { SearchPill } from './components/SearchPill'
import { ShellOverlay, type ShellProps } from './components/ShellOverlay'
import { TimePill } from './components/TimePill'
import { COMPACT_WORKSPACE_QUERY, MOBILE_QUERY, useMediaQuery } from './components/useMediaQuery'
import { WorkbenchSwitch } from './components/lab1d/WorkbenchSwitch'
import { WEBGL_UNAVAILABLE, WebGLGate } from './components/WebGLGate'
import { useCatalogs } from './state/catalogs'
import { isEmbedMode } from './state/urlState'
import { useSceneStore } from './state/useSceneStore'
import { useWorkbenchStore, type Workbench } from './state/workbench'

/**
 * Why the 3D workbench has no scene (no WebGL, or the scene crashed), held by
 * the shell so a trip to the 1D workbench neither reads nor clears it: back
 * in 3D, the reason is still there (spec §4.4).
 */
interface SceneFailure {
  reason: string
  /** The crash itself, shown again with its retry after a trip to 1D; null for no WebGL. */
  crash: Error | null
}

/**
 * The hydrogen workbench: one `<canvas>` in `.qv-stage` and the 3D chrome.
 * Every overlay child carries data-chrome, so hiding [data-chrome] leaves
 * exactly the one <canvas> (the visual suite relies on it).
 */
function HydrogenWorkbench({
  shell,
  failure,
  onFailure,
  onRecover,
  onSwitchToLab1d,
}: {
  shell: ShellProps
  failure: SceneFailure | null
  onFailure(failure: SceneFailure): void
  onRecover(): void
  onSwitchToLab1d(): void
}) {
  const [status, setStatus] = useState<SceneStatus>({ loading: true })
  const bloom = useSceneStore((state) => state.bloom)
  // The canvas is the only source of status, so without `failure` the shell
  // would wait for its first frame forever: a loading card over the notice,
  // and a time pill and colour key for a picture that does not exist.
  const handleStatus = useCallback((value: SceneStatus) => setStatus(value), [])
  const handleWebGLUnavailable = useCallback(() => onFailure({ reason: WEBGL_UNAVAILABLE, crash: null }), [onFailure])
  const handleSceneCrash = useCallback(
    (error: Error) => onFailure({ reason: `三维场景无法显示：${error.message}`, crash: error }),
    [onFailure],
  )
  const retry = (): void => {
    onRecover()
    setStatus({ loading: true })
  }
  const crashNotice = (error: Error) => <LabFailure title="三维场景无法显示" error={error} onRetry={retry} />
  const shownStatus: SceneStatus = failure === null ? status : { loading: false, error: failure.reason }

  // One 3D catalogue load per page, once this workbench is first shown: the
  // time pill needs the selected mixture's period and the planner its floors.
  // (The URL hash is bound once, before the first render, by main.tsx -- B11.)
  const { superpositions } = useCatalogs()
  const { embed } = shell

  return (
    <>
      <div className="qv-stage">
        {failure !== null && failure.crash !== null ? (
          crashNotice(failure.crash)
        ) : (
          <ErrorBoundary onError={handleSceneCrash} fallback={crashNotice}>
            <WebGLGate
              embed={embed}
              onUnavailable={handleWebGLUnavailable}
              onSwitchToLab1d={embed ? undefined : onSwitchToLab1d}
            >
              <OrbitalCanvas onStatus={handleStatus} />
            </WebGLGate>
          </ErrorBoundary>
        )}
      </div>
      <ShellOverlay
        shell={shell}
        status={shownStatus}
        controls={
          <ControlPanel
            open={shell.controlsOpen}
            onOpenChange={shell.onControlsChange}
            switcher={shell.compact ? shell.switcher : null}
          />
        }
        search={<SearchPill />}
        inspector={
          <Inspector status={shownStatus} open={shell.detailOpen} onClose={shell.onCloseDetail} mixtures={superpositions} />
        }
        timePill={failure === null ? <TimePill status={status} /> : null}
        legend={
          failure === null ? <Legend status={status} bloom={bloom} defaultExpanded={!embed && !shell.mobile} /> : null
        }
        loading={failure === null && status.loading}
      />
    </>
  )
}

function subscribeToHash(listener: () => void): () => void {
  window.addEventListener('hashchange', listener)
  return () => window.removeEventListener('hashchange', listener)
}

/**
 * The lab shell: which workbench is on screen (the workbench store, which the
 * URL only serialises), and the panel, drawer, focus and guide state both
 * workbenches share.
 */
function LabShell() {
  const compact = useMediaQuery(COMPACT_WORKSPACE_QUERY)
  const mobile = useMediaQuery(MOBILE_QUERY)
  const embed = useSyncExternalStore(subscribeToHash, isEmbedMode)
  const workbench = useWorkbenchStore((state) => state.workbench)
  const [controlsOpen, setControlsOpen] = useState(() => !mobile)
  const [detailOpen, setDetailOpen] = useState(() => !compact)
  const [guideOpen, setGuideOpen] = useState(false)
  const [sceneFailure, setSceneFailure] = useState<SceneFailure | null>(null)
  const detailOpenerRef = useRef<HTMLButtonElement | null>(null)
  const restoreDetailFocus = useRef(false)
  const previousCompact = useRef(compact)
  const previousMobile = useRef(mobile)
  const recoverScene = useCallback(() => setSceneFailure(null), [])
  const focusAfterSwitch = useRef(false)
  const changeWorkbench = (next: Workbench): void => {
    focusAfterSwitch.current = true
    useWorkbenchStore.getState().setWorkbench(next)
  }
  const switchToLab1d = (): void => {
    if (compact) {
      setControlsOpen(true)
      setDetailOpen(false)
    }
    changeWorkbench('lab1d')
  }
  useEffect(() => {
    focusAfterSwitch.current = false
  }, [workbench])

  useEffect(() => {
    // A permanent rail must not silently become a canvas-covering overlay when
    // the window narrows; leave the visible opener and wait for intent.
    const entered = compact && !previousCompact.current
    previousCompact.current = compact
    if (!entered) return
    restoreDetailFocus.current = false
    setDetailOpen(false)
  }, [compact])

  useEffect(() => {
    const entered = mobile && !previousMobile.current
    previousMobile.current = mobile
    if (!entered) return
    restoreDetailFocus.current = false
    setControlsOpen(false)
    setDetailOpen(false)
  }, [mobile])

  const openDetail = (): void => {
    restoreDetailFocus.current = false
    setDetailOpen(true)
    // Weather-Lab: the controls fold to their round button when details open on a narrow screen.
    if (compact || mobile) setControlsOpen(false)
  }

  const closeDetail = useCallback((): void => {
    restoreDetailFocus.current = true
    setDetailOpen(false)
  }, [])

  const changeControls = (open: boolean): void => {
    setControlsOpen(open)
    if (open && mobile) setDetailOpen(false)
  }

  useEffect(() => {
    if (detailOpen || !restoreDetailFocus.current) return
    restoreDetailFocus.current = false
    detailOpenerRef.current?.focus()
  }, [detailOpen])

  useEffect(() => {
    if (!detailOpen || guideOpen) return undefined
    const onKeyDown = (event: KeyboardEvent): void => {
      // An Escape some chrome already consumed (the search pill's combobox
      // closing itself, say) was that control's, not a request to close details.
      if (event.key !== 'Escape' || event.defaultPrevented) return
      event.preventDefault()
      closeDetail()
    }
    document.addEventListener('keydown', onKeyDown)
    return () => document.removeEventListener('keydown', onKeyDown)
  }, [closeDetail, detailOpen, guideOpen])

  const drawerOpen = mobile && (controlsOpen || detailOpen)
  const shell: ShellProps = {
    embed,
    compact,
    mobile,
    controlsOpen,
    onControlsChange: changeControls,
    detailOpen,
    onOpenDetail: openDetail,
    onCloseDetail: closeDetail,
    detailOpenerRef,
    guideOpen,
    onOpenGuide: () => setGuideOpen(true),
    onCloseGuide: () => setGuideOpen(false),
    switcher: embed ? null : <WorkbenchSwitch value={workbench} onChange={changeWorkbench} focusOnMount={focusAfterSwitch.current} />,
  }

  return (
    <div
      className="qv-app"
      data-workbench={workbench}
      data-embed={embed ? 'true' : undefined}
      data-drawer-open={drawerOpen ? 'true' : 'false'}
    >
      {workbench === 'lab1d' ? (
        <Lab1dWorkbench shell={shell} />
      ) : workbench === 'radial' ? (
        <RadialWorkbench shell={shell} />
      ) : workbench === 'lab2d' ? (
        <Lab2dWorkbench shell={shell} />
      ) : (
        <HydrogenWorkbench
          shell={shell}
          failure={sceneFailure}
          onFailure={setSceneFailure}
          onRecover={recoverScene}
          onSwitchToLab1d={switchToLab1d}
        />
      )}
    </div>
  )
}

export default function App() {
  return (
    <ErrorBoundary fallback={(error) => <LabFailure title="实验室遇到错误" error={error} />}>
      <LabShell />
    </ErrorBoundary>
  )
}
