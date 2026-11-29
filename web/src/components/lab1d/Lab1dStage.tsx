import { useEffect, useId, useLayoutEffect, useRef, useState } from 'react'

import '../../lab.css'
import { SeriesPlot } from '../charts/SeriesChart'
import { BudgetPlot } from './BudgetChart'
import { ConvergencePlot } from './ConvergenceChart'
import { DensityView } from './DensityView'
import { diagnosticsPlot, observablePlot } from './evolutionPlots'
import {
  clampFrame,
  headlineText,
  headlinesFor,
  plotRect,
  resolveView,
  selectedLevel,
  VIEW_LABELS,
  type Insets,
  type Lab1dModel,
  type Rect,
} from './model'
import { layoutStage, LINE_HEIGHT, PAD, STAGE_FONT_SIZE, truncateText, type HeadlineLayout } from './stageLayout'
import { LevelsView, StateView } from './StationaryViews'
import { WarningStrip } from './WarningStrip'

export interface Lab1dStageProps {
  model: Lab1dModel | null
  view: string
  overlays: readonly string[]
  level: number
  frame: number
  insets: Insets
  onSelectLevel(level: number): void
  status: 'loading' | 'ready' | 'error'
  describedBy?: string
}

/** The accessible description. Frame-independent on purpose: it is not re-announced 12 times a second. */
export function stageDescription(model: Lab1dModel, view: string, describedBy?: string): string {
  const shape =
    model.kind === 'stationary'
      ? `${model.levels.length} 个能级`
      : `${model.times.length} 帧，每帧 ${model.stepsPerFrame} 步`
  return `一维 · ${model.title} · ${VIEW_LABELS[view] ?? view} · ${shape}。${describedBy ? '各数值与参照见科学详情“图表”页的数据表。' : ''}`
}

/** A continuous run advances every 42–167 ms. Refresh the description when its selected frame settles. */
function StageDescription({ id, model, view, frame, level, describedBy }: {
  id: string
  model: Lab1dModel
  view: string
  frame: number
  level: number
  describedBy?: string
}) {
  const shown = model.kind === 'evolution' ? clampFrame(model, frame) : 0
  const [settledFrame, setSettledFrame] = useState(shown)
  useEffect(() => {
    if (shown === settledFrame) return
    const timer = window.setTimeout(() => setSettledFrame(shown), 250)
    return () => window.clearTimeout(timer)
  }, [shown, settledFrame])
  const selection = model.kind === 'evolution' ? `当前帧 ${settledFrame}。` : selectedLevel(model, level)?.label
  return <desc id={id}>{stageDescription(model, view, describedBy)}{selection}</desc>
}

function HeadlineChips({ chips }: { chips: readonly HeadlineLayout[] }) {
  return (
    <g className="qv-lab1d-headlines">
      {chips.map((chip) => {
        const valueStart = chip.metric.label.length + ' = '.length
        const valueEnd = headlineText({ ...chip.metric, reference: null }).length
        let offset = 0
        return (
          <g
            key={chip.metric.id}
            className="qv-lab1d-headline"
            data-headline={chip.metric.id}
            data-value={String(chip.metric.value)}
            data-box="headline"
          >
            <rect x={chip.box.x} y={chip.box.y} width={chip.box.width} height={chip.box.height} rx={5} />
            {chip.lines.map((line, index) => {
              const start = Math.max(0, valueStart - offset)
              const end = Math.max(0, valueEnd - offset)
              offset += line.length
              return (
                <text key={index} x={chip.box.x + PAD} y={chip.box.y + STAGE_FONT_SIZE + 3 + index * LINE_HEIGHT}>
                  {line.slice(0, start)}
                  <tspan className="qv-lab1d-headline-value">{line.slice(start, end)}</tspan>
                  <tspan className="qv-lab1d-headline-reference">{line.slice(end)}</tspan>
                </text>
              )
            })}
          </g>
        )
      })}
    </g>
  )
}

/** Below this the body cannot hold a view with its axes: the stage says so instead. */
export const MIN_BODY = { width: 120, height: 60 } as const

function Unavailable({ rect, text }: { rect: Rect; text: string }) {
  return rect.height < 14 ? null : (
    <text className="qv-lab1d-note" data-box="body" data-view-unavailable="" x={rect.x + 8} y={rect.y + 12}>
      {truncateText(text, Math.max(0, rect.width - 16), 10)}
    </text>
  )
}

function StageBody({
  model,
  view,
  overlays,
  level,
  frame,
  rect,
  onSelectLevel,
}: {
  model: Lab1dModel
  view: string
  overlays: readonly string[]
  level: number
  frame: number
  rect: Rect
  onSelectLevel: (level: number) => void
}) {
  if (model.kind === 'stationary') {
    if (view === 'state') return <StateView model={model} level={level} overlays={overlays} rect={rect} onSelectLevel={onSelectLevel} />
    if (view === 'convergence') {
      return model.convergence === null ? (
        <Unavailable rect={rect} text="此实验没有收敛阶梯" />
      ) : (
        <ConvergencePlot rect={rect} model={model.convergence} level={level} showPoint={overlays.includes('point')} />
      )
    }
    if (view === 'budget') {
      return model.budget === null ? (
        <Unavailable rect={rect} text="此实验没有计算盒壁，没有误差账本" />
      ) : (
        <BudgetPlot rect={rect} model={model.budget} level={level} />
      )
    }
    return <LevelsView model={model} level={level} overlays={overlays} rect={rect} onSelectLevel={onSelectLevel} />
  }
  const shown = clampFrame(model, frame)
  if (view === 'observable') {
    return <SeriesPlot rect={rect} times={model.times} frame={shown} {...observablePlot(model)} />
  }
  if (view === 'diagnostics') {
    return <SeriesPlot rect={rect} times={model.times} frame={shown} showMax {...diagnosticsPlot(model)} />
  }
  return <DensityView model={model} frame={shown} overlays={overlays} rect={rect} />
}

export interface StageSvgProps extends Omit<Lab1dStageProps, 'model' | 'status'> {
  model: Lab1dModel
  width: number
  height: number
}

/**
 * The drawing at a given pixel size: viewBox = the measured box, so nothing
 * is letterboxed, and everything lands inside plotRect (spec §4.4 可绘区).
 * Exported for the geometry tests, which render it at the spec §7 viewports.
 */
export function StageSvg({ model, view, overlays, level, frame, insets, onSelectLevel, describedBy, width, height }: StageSvgProps) {
  const ids = useId()
  const shownView = resolveView(model, view)
  const plot = plotRect(width, height, insets)
  const layout = layoutStage(model, plot, headlinesFor(model, shownView, level, frame))
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      viewBox={`0 0 ${width} ${height}`}
      width={width}
      height={height}
      role="img"
      focusable="false"
      aria-labelledby={`${ids}-title ${ids}-desc`}
      aria-describedby={describedBy}
    >
      <title id={`${ids}-title`}>{`${model.title} · ${VIEW_LABELS[shownView] ?? shownView}`}</title>
      <StageDescription key={model.identity} id={`${ids}-desc`} model={model} view={shownView} frame={frame} level={level} describedBy={describedBy} />
      {layout.body.width >= MIN_BODY.width && layout.body.height >= MIN_BODY.height ? (
        <StageBody
          model={model}
          view={shownView}
          overlays={overlays}
          level={level}
          frame={frame}
          rect={layout.body}
          onSelectLevel={onSelectLevel}
        />
      ) : (
        <Unavailable rect={layout.body} text="可绘区太小：放大窗口或收起面板后显示图" />
      )}
      <WarningStrip layout={layout.warning} />
      <HeadlineChips chips={layout.headlines} />
    </svg>
  )
}

/**
 * The 1D stage (contract "C produces"): measures its own pixel box with a
 * ResizeObserver and draws StageSvg in it. `data-scene-ready` holds the
 * model identity once a ready model is drawn at a real size, else ''. It is
 * never chrome: no data-chrome, no tab stop; levels are chosen by pointer
 * here and by keyboard in the level list.
 */
export function Lab1dStage({ model, view, overlays, level, frame, insets, onSelectLevel, status, describedBy }: Lab1dStageProps) {
  const root = useRef<HTMLDivElement | null>(null)
  const [size, setSize] = useState({ width: 0, height: 0 })
  useLayoutEffect(() => {
    const node = root.current
    if (node === null) return undefined
    const measure = (width: number, height: number): void => {
      const next = { width: Math.round(width), height: Math.round(height) }
      setSize((current) => (current.width === next.width && current.height === next.height ? current : next))
    }
    const box = node.getBoundingClientRect()
    measure(box.width, box.height)
    if (typeof ResizeObserver === 'undefined') return undefined
    const observer = new ResizeObserver((entries) => {
      const rect = entries[entries.length - 1]?.contentRect
      if (rect !== undefined) measure(rect.width, rect.height)
    })
    observer.observe(node)
    return () => observer.disconnect()
  }, [])
  const drawn = model !== null && size.width > 0 && size.height > 0
  return (
    <div
      ref={root}
      className="qv-lab1d-stage"
      data-lab1d-stage=""
      data-view={model === null ? view : resolveView(model, view)}
      data-scene-ready={drawn && status === 'ready' ? model.identity : ''}
      data-stale={model !== null && status === 'loading' ? 'true' : undefined}
    >
      {drawn ? (
        <StageSvg
          model={model}
          view={view}
          overlays={overlays}
          level={level}
          frame={frame}
          insets={insets}
          onSelectLevel={onSelectLevel}
          describedBy={describedBy}
          width={size.width}
          height={size.height}
        />
      ) : model === null && size.width > 0 && size.height > 0 ? (
        <svg
          viewBox={`0 0 ${size.width} ${size.height}`}
          role="img"
          focusable="false"
          aria-label="一维实验舞台"
          aria-describedby={describedBy}
        />
      ) : null}
    </div>
  )
}
