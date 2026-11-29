import { useEffect } from 'react'

import { useLab1dStore, type Lab1dSpeed } from '../state/useLab1dStore'
import { useFiniteClock } from './lab1d/useFiniteClock'

export interface Lab1dClockControls {
  frame: number
  playing: boolean
  speed: Lab1dSpeed
  onFrame(frame: number): void
  onPlay(): void
  onPause(): void
  onReplay(): void
  onSpeed(speed: Lab1dSpeed): void
}

/** Bridge the SVG movie clock to the frame that links and controls share. */
export function useLab1dClock(frameCount: number): Lab1dClockControls {
  const clock = useFiniteClock(frameCount)
  const frame = useLab1dStore((state) => state.frame)
  const playing = useLab1dStore((state) => state.playing)
  const speed = useLab1dStore((state) => state.speed)

  useEffect(() => {
    const state = useLab1dStore.getState()
    // Applying a link or changing experiments pauses the store atomically.
    // Discard any clock tick from the previous selection in the same render.
    if (!state.playing) {
      if (clock.playing) clock.pause()
    } else if (state.frame !== clock.frame || !clock.playing) {
      useLab1dStore.setState({ frame: clock.frame, playing: clock.playing })
    }
  }, [clock.frame, clock.playing, playing])

  useEffect(() => () => {
    const state = useLab1dStore.getState()
    if (state.playing) state.setPlaying(false)
  }, [])

  return {
    frame,
    playing,
    speed,
    onFrame(next) {
      if (!Number.isFinite(next)) return
      clock.seek(next)
      useLab1dStore.getState().setFrame(Math.min(frameCount - 1, next))
    },
    onPlay() {
      clock.seek(frame)
      clock.setSpeed(speed)
      clock.play()
      useLab1dStore.getState().setPlaying(frameCount > 1)
    },
    onPause() {
      clock.pause()
      useLab1dStore.getState().setPlaying(false)
    },
    onReplay() {
      clock.setSpeed(speed)
      clock.replay()
      useLab1dStore.setState({ frame: 0, playing: frameCount > 1 })
    },
    onSpeed(next) {
      clock.setSpeed(next)
      useLab1dStore.getState().setSpeed(next)
    },
  }
}
