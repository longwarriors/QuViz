import { ChevronLeft, ChevronRight, Pause, Play, RotateCcw } from 'lucide-react'
import type { KeyboardEvent } from 'react'

import { formatFinite } from '../format'
import { ATTOSECONDS_PER_AU, clampFrame, type EvolutionModel, type Lab1dModel } from './model'
import { CLOCK_SPEEDS, type ClockSpeed } from './useFiniteClock'

export interface Lab1dTimePillProps {
  model: Lab1dModel | null
  frame: number
  playing: boolean
  speed: ClockSpeed
  compact: boolean
  onFrame(frame: number): void
  onPlay(): void
  onPause(): void
  onReplay(): void
  onSpeed(speed: ClockSpeed): void
}

/** The stationary headline (spec §4.4 时间胶囊). */
const STATIONARY_PREFIX = '定态：|ψ|² 不随时间变化；实部与虚部按 '
const PHASE_EXPONENT = '−iEt/ħ'
export const STATIONARY_1D_TEXT = `${STATIONARY_PREFIX}e^{${PHASE_EXPONENT}} 转动`

const FIXED1 = { kind: 'fixed', digits: 1 } as const
const FIXED2 = { kind: 'fixed', digits: 2 } as const
/** PageUp / PageDown move a fixed ten frames (a native range would move ~10 % of its span). */
const PAGE = 10

/** 「t = … ħ/Eₕ（≈ … as）· 帧 f / 120（共 121 帧）· 每帧 s 步」, f from 0 = the deep link's `frame`. */
export function timeReadout(model: EvolutionModel, frame: number): string {
  const shown = clampFrame(model, frame)
  const time = model.times[shown]
  const last = model.times.length - 1
  return `t = ${formatFinite(time, FIXED2)} ħ/Eₕ（≈ ${formatFinite(time * ATTOSECONDS_PER_AU, FIXED1)} as）· 帧 ${shown} / ${last}（共 ${model.times.length} 帧）· 每帧 ${model.stepsPerFrame} 步`
}

/** The scrubber's aria-valuetext, with the wall-contact frame when it has been reached. */
export function scrubberText(model: EvolutionModel, frame: number): string {
  const shown = clampFrame(model, frame)
  const base = `t = ${formatFinite(model.times[shown], FIXED2)} ħ/Eₕ，帧 ${shown} / ${model.times.length - 1}`
  const edge = model.firstEdgeFrame
  return edge !== null && shown >= edge ? `${base}；第 ${edge} 帧起波包触及盒壁` : base
}

/**
 * The 1D time pill (contract "C produces"): a finite clock for an evolution
 * — step, play / pause / 重播, speeds 0.5× 1× 2×, a native range scrubber
 * whose keys (and only its keys) move frames, the frame readout, and an amber
 * 「触墙」 tick at the first wall-contact frame — or the stationary sentence.
 * `compact` is the one-row embed form.
 */
export function Lab1dTimePill({ model, frame, playing, speed, compact, onFrame, onPlay, onPause, onReplay, onSpeed }: Lab1dTimePillProps) {
  if (model === null || model.kind === 'stationary' || model.times.length === 0) {
    return (
      <section className="qv-time-pill qv-glass qv-lab1d-time" data-chrome="" data-time-kind="stationary-1d" data-compact={compact ? 'true' : undefined} aria-label="时间演化">
        <div className="qv-time-row">
          <span className="qv-time-glyph" aria-hidden="true">
            <Play size={18} />
          </span>
          <p className="qv-time-headline">
            {model === null ? '正在载入一维数据' : <>{STATIONARY_PREFIX}<span className="qv-lab1d-phase">e<sup>{PHASE_EXPONENT}</sup></span> 转动</>}
          </p>
        </div>
      </section>
    )
  }
  const last = model.times.length - 1
  const shown = clampFrame(model, frame)
  const ended = shown >= last
  const toggle = (): void => {
    if (playing) onPause()
    else if (ended) onReplay()
    else onPlay()
  }
  const onScrubberKey = (event: KeyboardEvent<HTMLInputElement>): void => {
    const targets: Readonly<Record<string, number>> = {
      ArrowLeft: shown - 1, ArrowDown: shown - 1, ArrowRight: shown + 1, ArrowUp: shown + 1,
      PageUp: shown + PAGE, PageDown: shown - PAGE, Home: 0, End: last,
    }
    if (Object.hasOwn(targets, event.key)) {
      event.preventDefault()
      onFrame(Math.min(last, Math.max(0, targets[event.key])))
    } else if (event.key === ' ' || event.key === 'Enter') {
      event.preventDefault()
      toggle()
    }
  }
  const stepButton = (delta: -1 | 1) => (
    <button
      type="button"
      className="qv-time-step"
      data-time-step={String(delta)}
      aria-label={delta < 0 ? '上一帧' : '下一帧'}
      disabled={delta < 0 ? shown === 0 : ended}
      onClick={() => {
        if (playing) onPause()
        onFrame(shown + delta)
      }}
    >
      {delta < 0 ? <ChevronLeft size={18} aria-hidden="true" /> : <ChevronRight size={18} aria-hidden="true" />}
    </button>
  )
  const playbackLabel = playing ? '暂停' : ended ? '重播' : '播放'
  const PlaybackIcon = playing ? Pause : ended ? RotateCcw : Play
  const playButton = (
    <button
      type="button"
      className="qv-play"
      data-control="playback"
      data-playback-state={playing ? 'playing' : ended ? 'ended' : 'paused'}
      aria-pressed={playing}
      aria-label={playbackLabel}
      title={playbackLabel}
      onClick={toggle}
    >
      <PlaybackIcon size={18} aria-hidden="true" />
    </button>
  )
  const edge = model.firstEdgeFrame
  const scrubber = (
    <div className="qv-lab1d-scrub">
      <input
        type="range"
        className="qv-time-scrubber"
        data-time-scrubber=""
        aria-label="帧"
        aria-valuetext={scrubberText(model, shown)}
        min={0}
        max={last}
        step={1}
        value={shown}
        onChange={(event) => onFrame(Number(event.target.value))}
        onKeyDown={onScrubberKey}
      />
      {edge === null || edge > last ? null : (
        <span
          className="qv-lab1d-edge-tick"
          data-edge-frame={edge}
          style={{ left: `${(edge / Math.max(1, last)) * 100}%` }}
          title={`第 ${edge} 帧起波包触及盒壁`}
        >
          ▲ 触墙
        </span>
      )}
    </div>
  )
  const readout = (
    <output className="qv-lab1d-readout" data-time-readout="">
      {compact
        ? `t = ${formatFinite(model.times[shown], FIXED2)} · 帧 ${shown}/${last}`
        : timeReadout(model, shown).split(/(?=· )/u).map((clause, index) => <span key={index}>{clause}</span>)}
    </output>
  )
  return (
    <section
      className="qv-time-pill qv-glass qv-lab1d-time"
      data-chrome=""
      data-time-kind="finite"
      data-compact={compact ? 'true' : undefined}
      aria-label="时间演化"
    >
      {compact ? (
        <div className="qv-time-row">
          {stepButton(-1)}
          {playButton}
          {scrubber}
          {stepButton(1)}
          {readout}
        </div>
      ) : (
        <>
          <div className="qv-time-row">
            {stepButton(-1)}
            {readout}
            {stepButton(1)}
          </div>
          <div className="qv-time-row">
            {playButton}
            {scrubber}
            <div className="qv-chips qv-lab1d-speeds" role="group" aria-label="播放速度">
              {CLOCK_SPEEDS.map((option) => (
                <button
                  type="button"
                  key={option}
                  data-speed={String(option)}
                  className={option === speed ? 'active' : ''}
                  aria-pressed={option === speed}
                  onClick={() => onSpeed(option)}
                >
                  {`${option}×`}
                </button>
              ))}
            </div>
          </div>
        </>
      )}
    </section>
  )
}
