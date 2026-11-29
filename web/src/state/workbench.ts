import { create } from 'zustand'

/**
 * Which lab is on screen: the hydrogen (3D) workbench or the one-dimensional
 * one (spec D15). This store is the single discriminator; the URL only
 * serialises it (`mode=lab1d`), and the 3D `SceneMode` stays binary.
 */
export type Workbench = 'hydrogen' | 'lab1d'

export const WORKBENCHES: readonly Workbench[] = ['hydrogen', 'lab1d']

export interface WorkbenchState {
  workbench: Workbench
  setWorkbench(next: Workbench): void
}

export const useWorkbenchStore = create<WorkbenchState>()((set) => ({
  workbench: 'hydrogen',
  setWorkbench: (workbench) => set((state) => (state.workbench === workbench ? state : { workbench })),
}))
