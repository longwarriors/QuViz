import { afterEach, describe, expect, it, vi } from 'vitest'

import { useWorkbenchStore, WORKBENCHES } from './workbench'

afterEach(() => {
  useWorkbenchStore.setState({ workbench: 'hydrogen' })
})

describe('useWorkbenchStore', () => {
  it('opens on the hydrogen workbench and names exactly two', () => {
    expect(useWorkbenchStore.getState().workbench).toBe('hydrogen')
    expect(WORKBENCHES).toEqual(['hydrogen', 'lab1d'])
  })

  it('switches, and notifies nobody when asked for the workbench it already shows', () => {
    const listener = vi.fn()
    const unsubscribe = useWorkbenchStore.subscribe(listener)
    useWorkbenchStore.getState().setWorkbench('lab1d')
    expect(useWorkbenchStore.getState().workbench).toBe('lab1d')
    useWorkbenchStore.getState().setWorkbench('lab1d')
    expect(listener).toHaveBeenCalledTimes(1)
    unsubscribe()
  })
})
