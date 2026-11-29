import { useEffect, useState } from 'react'

export type ClockSpeed = 0.5 | 1 | 2

export const CLOCK_SPEEDS: readonly ClockSpeed[] = [0.5, 1, 2]

export interface FiniteClock {
  frame: number
  playing: boolean
  speed: ClockSpeed
  play(): void
  pause(): void
  replay(): void
  step(delta: number): void
  seek(frame: number): void
  setSpeed(speed: ClockSpeed): void
}

/**
 * The 1D movie clock (spec §4.4 时间胶囊): a finite run of `frameCount`
 * frames at `fps` × speed frames per second (1× = 12 fps). It never starts by
 * itself, stops on the last frame instead of wrapping, and `play` from the
 * end starts over. Frames are whole indices, so there is no tweening between
 * them under any motion preference: reduced motion still plays, frame by
 * frame, exactly as spec §4.4 asks.
 */
export function useFiniteClock(frameCount: number, fps = 12): FiniteClock {
  const last = Math.max(0, Math.floor(Number.isFinite(frameCount) ? frameCount : 0) - 1)
  const [{ frame, playing }, setClock] = useState({ frame: 0, playing: false })
  const [speed, setSpeed] = useState<ClockSpeed>(1)
  const clamp = (value: number): number => Math.min(last, Math.max(0, Math.round(value)))

  useEffect(() => {
    if (frame > last || (playing && frame === last)) {
      setClock({ frame: last, playing: false })
      return
    }
    if (!playing) return undefined
    const timer = setTimeout(() => setClock((current) => {
      if (!current.playing) return current
      const next = Math.min(last, current.frame + 1)
      return { frame: next, playing: next < last }
    }), 1000 / (fps * speed))
    return () => clearTimeout(timer)
  }, [playing, frame, last, fps, speed])

  return {
    frame: Math.min(frame, last),
    playing: playing && frame < last,
    speed,
    play: () => setClock((current) => ({
      frame: current.frame >= last ? 0 : current.frame,
      playing: last > 0,
    })),
    pause: () => setClock((current) => ({ ...current, playing: false })),
    replay: () => setClock({ frame: 0, playing: last > 0 }),
    step: (delta) => setClock((current) => ({
      frame: clamp(Number.isFinite(delta) ? current.frame + delta : current.frame),
      playing: false,
    })),
    seek: (value) => {
      if (!Number.isFinite(value)) return
      const next = clamp(value)
      setClock((current) => ({ frame: next, playing: current.playing && next < last }))
    },
    setSpeed,
  }
}
