import { create } from 'zustand'

import { defaultValues } from '../api/lab1dCapability'
import type { OneDValue } from '../api/requests'
import type { OneDExperiment } from '../api/types'

/** Spec §4.4: 0.5x, 1x (12 frames per second) and 2x. */
export type Lab1dSpeed = 0.5 | 1 | 2
export const LAB1D_SPEEDS: readonly Lab1dSpeed[] = [0.5, 1, 2]
/** contracts "Shared conventions": frames 0...120. */
export const LAB1D_LAST_FRAME = 120

/** Everything the 1D lab's URL grammar and its controls read (contracts "D produces"). */
export interface Lab1dSelection {
  /** null until the catalogue (or a deep link) chose an experiment. */
  experimentId: string | null
  /** Every parameter of the experiment, by id. */
  values: Readonly<Record<string, OneDValue>>
  level: number
  frame: number
  view: string
  /** Overlay ids, always in catalogue order. */
  overlays: readonly string[]
  playing: boolean
  speed: Lab1dSpeed
}

export interface Lab1dStore extends Lab1dSelection {
  /** A new experiment: every parameter at its default, level 0, frame 0, default view, no overlays, paused. */
  selectExperiment(entry: OneDExperiment): void
  setValue(id: string, value: OneDValue): void
  setLevel(level: number): void
  setFrame(frame: number): void
  setView(view: string): void
  setOverlays(overlays: readonly string[]): void
  setPlaying(playing: boolean): void
  setSpeed(speed: Lab1dSpeed): void
  /** A deep link, applied as one update. */
  applySelection(selection: Lab1dSelection): void
}

export const LAB1D_INITIAL_SELECTION: Lab1dSelection = {
  experimentId: null,
  values: {},
  level: 0,
  frame: 0,
  view: '',
  overlays: [],
  playing: false,
  speed: 1,
}

/** The opening selection of an experiment. */
export function selectionFor(entry: OneDExperiment): Lab1dSelection {
  return {
    experimentId: entry.id,
    values: defaultValues(entry),
    level: 0,
    frame: 0,
    view: entry.default_view,
    overlays: [],
    playing: false,
    speed: 1,
  }
}

/** `overlays` restricted to the experiment's own and put in catalogue order, duplicates dropped. */
export function orderedOverlays(entry: OneDExperiment, overlays: readonly string[]): string[] {
  return entry.overlays.filter((id) => overlays.includes(id))
}

/** The overlay list after switching `id` on or off. */
export function toggledOverlays(
  entry: OneDExperiment,
  current: readonly string[],
  id: string,
  on: boolean,
): string[] {
  return orderedOverlays(entry, on ? [...current, id] : current.filter((each) => each !== id))
}

const wholeNonNegative = (value: number): number => (Number.isFinite(value) ? Math.max(0, Math.round(value)) : 0)

export const useLab1dStore = create<Lab1dStore>()((set) => ({
  ...LAB1D_INITIAL_SELECTION,
  selectExperiment: (entry) => set(selectionFor(entry)),
  setValue: (id, value) =>
    set((state) => (state.values[id] === value ? state : { values: { ...state.values, [id]: value } })),
  setLevel: (level) => set({ level: wholeNonNegative(level) }),
  setFrame: (frame) => set({ frame: Math.min(LAB1D_LAST_FRAME, wholeNonNegative(frame)) }),
  setView: (view) => set({ view }),
  setOverlays: (overlays) => set({ overlays: [...overlays] }),
  setPlaying: (playing) => set({ playing }),
  setSpeed: (speed) => set({ speed }),
  applySelection: (selection) => set({ ...selection }),
}))
