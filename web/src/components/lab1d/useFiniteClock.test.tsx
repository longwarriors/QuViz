/** @vitest-environment jsdom */
import { act, createElement } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { mount, type MountedTree } from '../../test/mount'
import { useFiniteClock, type FiniteClock } from './useFiniteClock'

let clock: FiniteClock

function Harness({ count, fps }: { count: number; fps?: number }) {
  clock = useFiniteClock(count, fps)
  return null
}

/** Run `body` inside act with React's act flag on (as src/test/mount.tsx does for its own calls). */
async function inAct(body: () => void | Promise<void>): Promise<void> {
  const scope = globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }
  const had = 'IS_REACT_ACT_ENVIRONMENT' in scope
  const previous = scope.IS_REACT_ACT_ENVIRONMENT
  scope.IS_REACT_ACT_ENVIRONMENT = true
  try {
    await act(async () => {
      await body()
    })
  } finally {
    if (had) scope.IS_REACT_ACT_ENVIRONMENT = previous
    else delete scope.IS_REACT_ACT_ENVIRONMENT
  }
}

const run = (body: () => void): Promise<void> => inAct(body)

/**
 * Advance the fake clock `ticks` times by `ms` each, one act per tick: every
 * frame's timer is scheduled by the effect that the previous frame's render
 * runs, and act flushes that effect only when its scope ends.
 */
async function advance(ms: number, ticks = 1): Promise<void> {
  for (let tick = 0; tick < ticks; tick += 1) await inAct(() => vi.advanceTimersByTimeAsync(ms).then(() => undefined))
}

describe('useFiniteClock', () => {
  let tree: MountedTree

  beforeEach(() => {
    vi.useFakeTimers()
  })

  afterEach(async () => {
    await tree.unmount()
    vi.useRealTimers()
    vi.unstubAllGlobals()
  })

  it('never starts by itself', async () => {
    tree = await mount(createElement(Harness, { count: 121 }))
    await advance(2000)
    expect(clock).toMatchObject({ frame: 0, playing: false, speed: 1 })
  })

  it('plays 12 frames a second at 1×, 6 at 0.5× and 24 at 2×', async () => {
    tree = await mount(createElement(Harness, { count: 121 }))
    await run(() => clock.play())
    await advance(1000 / 12 + 0.01, 12)
    expect(clock.frame).toBe(12)
    await run(() => clock.setSpeed(0.5))
    await advance(1000 / 6 + 0.01, 6)
    expect(clock.frame).toBe(18)
    await run(() => clock.setSpeed(2))
    await advance(1000 / 24 + 0.01, 24)
    expect(clock.frame).toBe(42)
    // A tick shorter than the 1× period moves nothing.
    await run(() => clock.setSpeed(1))
    await advance(80)
    expect(clock.frame).toBe(42)
  })

  it('stops on the last frame instead of wrapping, and play or replay from there starts over', async () => {
    tree = await mount(createElement(Harness, { count: 5 }))
    await run(() => clock.play())
    await advance(100, 6)
    expect(clock).toMatchObject({ frame: 4, playing: false })
    await run(() => clock.play())
    expect(clock).toMatchObject({ frame: 0, playing: true })
    await run(() => clock.seek(4))
    expect(clock).toMatchObject({ frame: 4, playing: false })
    await advance(100, 2)
    await run(() => clock.replay())
    expect(clock).toMatchObject({ frame: 0, playing: true })
    await run(() => clock.pause())
    await advance(1000)
    expect(clock).toMatchObject({ frame: 0, playing: false })
  })

  it('uses the newly sought frame when the shell starts playback in the same event', async () => {
    tree = await mount(createElement(Harness, { count: 5 }))
    await run(() => {
      clock.seek(4)
      clock.play()
    })
    expect(clock).toMatchObject({ frame: 0, playing: true })
    await run(() => clock.seek(2.4))
    expect(clock).toMatchObject({ frame: 2, playing: true })
    await run(() => clock.step(Number.NaN))
    expect(clock).toMatchObject({ frame: 2, playing: false })
    await run(() => clock.seek(4))
    await run(() => {
      clock.seek(1)
      clock.play()
    })
    await advance(100)
    expect(clock).toMatchObject({ frame: 2, playing: true })
  })

  it('steps (pausing) and seeks, clamped to the run, ignoring a non-finite seek', async () => {
    tree = await mount(createElement(Harness, { count: 121 }))
    await run(() => clock.play())
    await run(() => clock.step(10))
    expect(clock).toMatchObject({ frame: 10, playing: false })
    await run(() => clock.step(-50))
    expect(clock.frame).toBe(0)
    await run(() => clock.seek(500))
    expect(clock.frame).toBe(120)
    await run(() => clock.seek(Number.NaN))
    expect(clock.frame).toBe(120)
    await run(() => clock.seek(60.4))
    expect(clock.frame).toBe(60)
  })

  it('still plays under reduced motion, one whole frame per tick (there is no tweening to drop)', async () => {
    vi.stubGlobal('matchMedia', (query: string) => ({
      matches: query === '(prefers-reduced-motion: reduce)',
      addEventListener: () => {},
      removeEventListener: () => {},
    }))
    tree = await mount(createElement(Harness, { count: 121 }))
    await run(() => clock.play())
    await advance(1000 / 12 + 0.01)
    expect(clock.frame).toBe(1)
    await advance(1000 / 12 + 0.01)
    expect(clock.frame).toBe(2)
  })

  it('has nothing to play for a single frame, and clamps when the run gets shorter', async () => {
    tree = await mount(createElement(Harness, { count: 1 }))
    await run(() => clock.play())
    expect(clock.playing).toBe(false)
    await run(() => clock.replay())
    expect(clock.playing).toBe(false)
    await tree.update(createElement(Harness, { count: 121 }))
    await run(() => clock.seek(100))
    await tree.update(createElement(Harness, { count: 50 }))
    expect(clock.frame).toBe(49)
    await tree.update(createElement(Harness, { count: Number.NaN }))
    expect(clock.frame).toBe(0)
  })
})
