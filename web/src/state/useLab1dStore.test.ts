import { readFileSync } from 'node:fs'
import { beforeEach, describe, expect, it } from 'vitest'

import { parseOneDCatalog } from '../api/lab1dContract'
import type { OneDExperiment } from '../api/types'
import {
  LAB1D_INITIAL_SELECTION,
  LAB1D_LAST_FRAME,
  LAB1D_SPEEDS,
  orderedOverlays,
  selectionFor,
  toggledOverlays,
  useLab1dStore,
} from './useLab1dStore'

const CATALOG = parseOneDCatalog(
  JSON.parse(readFileSync(new URL('../../../tests/fixtures/visual/catalog-one-d.json', import.meta.url), 'utf-8')),
)
const experiment = (id: string): OneDExperiment => CATALOG.find((entry) => entry.id === id) as OneDExperiment
const read = () => useLab1dStore.getState()

beforeEach(() => {
  useLab1dStore.setState(LAB1D_INITIAL_SELECTION)
})

describe('useLab1dStore', () => {
  it('holds no experiment until one is chosen', () => {
    expect(read()).toMatchObject({ experimentId: null, values: {}, level: 0, frame: 0, view: '', overlays: [], playing: false, speed: 1 })
    expect(LAB1D_SPEEDS).toEqual([0.5, 1, 2])
  })

  it('opens an experiment on its defaults, default view, no overlays, paused at frame 0', () => {
    const barrier = experiment('barrier')
    read().setFrame(40)
    read().setPlaying(true)
    read().selectExperiment(barrier)
    expect(read()).toMatchObject({
      experimentId: 'barrier',
      values: Object.fromEntries(barrier.parameters.map((each) => [each.id, each.default])),
      level: 0,
      frame: 0,
      view: barrier.default_view,
      overlays: [],
      playing: false,
      speed: 1,
    })
    expect(selectionFor(barrier)).toEqual({
      experimentId: 'barrier',
      values: read().values,
      level: 0,
      frame: 0,
      view: barrier.default_view,
      overlays: [],
      playing: false,
      speed: 1,
    })
  })

  it('changes one parameter at a time and keeps the frame, so runs compare at the same instant', () => {
    read().selectExperiment(experiment('free-packet'))
    read().setFrame(60)
    const before = read().values
    read().setValue('dx', before.dx)
    expect(read().values).toBe(before)
    read().setValue('dx', 0.05)
    expect(read().values).toEqual({ ...before, dx: 0.05 })
    expect(read().frame).toBe(60)
  })

  it('keeps level and frame whole, the frame inside 0...120', () => {
    read().setLevel(2.6)
    expect(read().level).toBe(3)
    read().setLevel(-4)
    expect(read().level).toBe(0)
    read().setFrame(500)
    expect(read().frame).toBe(LAB1D_LAST_FRAME)
    read().setFrame(Number.NaN)
    expect(read().frame).toBe(0)
  })

  it('stores view, overlays, playback and speed as given, and applies a whole selection at once', () => {
    read().setView('diagnostics')
    read().setOverlays(['re', 'mean'])
    read().setPlaying(true)
    read().setSpeed(2)
    expect(read()).toMatchObject({ view: 'diagnostics', overlays: ['re', 'mean'], playing: true, speed: 2 })
    const link = { ...selectionFor(experiment('ring')), level: 4, view: 'state' }
    read().applySelection(link)
    expect(read()).toMatchObject(link)
  })
})

describe('overlay order', () => {
  it('keeps only the experiment’s overlays, in catalogue order, once each', () => {
    const packet = experiment('free-packet')
    expect(orderedOverlays(packet, ['mean', 'nope', 're', 're'])).toEqual(
      packet.overlays.filter((id) => id === 're' || id === 'mean'),
    )
    const on = toggledOverlays(packet, ['mean'], 're', true)
    expect(on).toEqual(packet.overlays.filter((id) => id === 're' || id === 'mean'))
    expect(toggledOverlays(packet, on, 'mean', false)).toEqual(['re'])
  })
})
