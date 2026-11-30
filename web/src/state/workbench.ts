import { create } from 'zustand'

/**
 * Which lab is on screen: hydrogen (3D), 1D, spherical radial, or 2D.
 * This store is the single discriminator; the URL only serialises it, and
 * the 3D `SceneMode` stays binary.
 */
export type Workbench = 'hydrogen' | 'lab1d' | 'radial' | 'lab2d'

export const WORKBENCHES: readonly Workbench[] = ['hydrogen', 'lab1d', 'radial', 'lab2d']

export interface WorkbenchState {
  workbench: Workbench
  setWorkbench(next: Workbench): void
}

export const useWorkbenchStore = create<WorkbenchState>()((set) => ({
  workbench: 'hydrogen',
  setWorkbench: (workbench) => set((state) => (state.workbench === workbench ? state : { workbench })),
}))
