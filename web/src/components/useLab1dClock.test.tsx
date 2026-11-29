/** @vitest-environment jsdom */
import { act, createElement } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { mount, type MountedTree } from '../test/mount'
import { LAB1D_INITIAL_SELECTION, useLab1dStore } from '../state/useLab1dStore'

import { useLab1dClock, type Lab1dClockControls } from './useLab1dClock'

let controls: Lab1dClockControls | null = null
function Probe({ frames }: { frames: number }) {
  controls = useLab1dClock(frames)
  return null
}
const current = (): Lab1dClockControls => {
  if (controls === null) throw new Error('not mounted')
  return controls
}

async function interact(body: () => void): Promise<void> {
  const scope = globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }
  scope.IS_REACT_ACT_ENVIRONMENT = true
  try {
    await act(async () => body())
  } finally {
    delete scope.IS_REACT_ACT_ENVIRONMENT
  }
}

let tree: MountedTree | null = null
const read = () => useLab1dStore.getState()

beforeEach(async () => {
  vi.useFakeTimers()
  useLab1dStore.setState(LAB1D_INITIAL_SELECTION)
  tree = await mount(createElement(Probe, { frames: 121 }))
})

afterEach(async () => {
  await tree?.unmount()
  tree = null
  controls = null
  vi.useRealTimers()
})

describe('useLab1dClock', () => {
  it('reads frame, playback and speed from the store', async () => {
    await interact(() => read().setFrame(30))
    expect(current()).toMatchObject({ frame: 30, playing: false, speed: 1 })
  })

  it('plays from the store frame and streams the clock into the store', async () => {
    await interact(() => read().setFrame(30))
    await interact(() => current().onPlay())
    expect(read()).toMatchObject({ frame: 30, playing: true })
    await interact(() => vi.advanceTimersByTime(84))
    await interact(() => vi.advanceTimersByTime(84))
    expect(read()).toMatchObject({ frame: 32, playing: true })
    expect(current().frame).toBe(32)
  })

  it('restarts from the last frame, then runs at the selected speed', async () => {
    await interact(() => current().onFrame(120))
    await interact(() => current().onSpeed(2))
    await interact(() => current().onPlay())
    expect(read()).toMatchObject({ frame: 0, playing: true, speed: 2 })
    await interact(() => vi.advanceTimersByTime(42))
    expect(read().frame).toBe(1)
  })

  it('keeps a new link when its update coincides with the last tick', async () => {
    await interact(() => current().onFrame(119))
    await interact(() => current().onPlay())
    await interact(() => {
      vi.advanceTimersByTime(84)
      useLab1dStore.setState({ frame: 13, playing: false })
    })
    expect(read()).toMatchObject({ frame: 13, playing: false })
  })

  it('ignores non-finite seeks and cannot play with only one frame', async () => {
    await tree?.update(createElement(Probe, { frames: 1 }))
    await interact(() => current().onFrame(NaN))
    await interact(() => current().onPlay())
    expect(read()).toMatchObject({ frame: 0, playing: false })
    await interact(() => current().onReplay())
    expect(read()).toMatchObject({ frame: 0, playing: false })
  })

  it('pauses the store on leaving the workbench', async () => {
    await interact(() => current().onPlay())
    await tree?.unmount()
    expect(read().playing).toBe(false)
  })

  it('pauses on request and keeps the last frame shown', async () => {
    await interact(() => current().onPlay())
    await interact(() => vi.advanceTimersByTime(84))
    await interact(() => current().onPause())
    expect(read()).toMatchObject({ frame: 1, playing: false })
  })

  it('stops by itself on the last frame', async () => {
    await interact(() => read().setFrame(119))
    await interact(() => current().onPlay())
    await interact(() => vi.advanceTimersByTime(84))
    expect(read()).toMatchObject({ frame: 120, playing: false })
  })

  it('scrubs, changes speed and replays through the store', async () => {
    await interact(() => current().onFrame(64))
    expect(read().frame).toBe(64)
    await interact(() => current().onSpeed(2))
    expect(read().speed).toBe(2)
    await interact(() => current().onReplay())
    expect(read()).toMatchObject({ frame: 0, playing: true })
  })

  it('stops the clock when a link or a new experiment pauses the store, keeping the store frame', async () => {
    await interact(() => current().onPlay())
    await interact(() => vi.advanceTimersByTime(84))
    await interact(() => useLab1dStore.setState({ frame: 7, playing: false }))
    expect(read()).toMatchObject({ frame: 7, playing: false })
    expect(current()).toMatchObject({ frame: 7, playing: false })
  })
})
