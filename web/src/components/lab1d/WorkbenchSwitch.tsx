import { useEffect, useRef, type KeyboardEvent } from 'react'

import '../../lab.css'

/** The four workbenches (same union as state/workbench.ts). */
export type WorkbenchId = 'hydrogen' | 'lab1d' | 'radial' | 'lab2d'

const SEGMENTS: readonly { id: WorkbenchId; label: string }[] = [
  { id: 'hydrogen', label: '氢原子' },
  { id: 'lab1d', label: '一维' },
  { id: 'radial', label: '径向' },
  { id: 'lab2d', label: '二维' },
]

export interface WorkbenchSwitchProps {
  value: WorkbenchId
  onChange(next: WorkbenchId): void
  /**
   * Focus the selected segment on mount. The shell remounts the switch in the
   * other workbench's header or panel after a change; this puts focus back on
   * it instead of letting it fall to <body> (spec §4.4 工作台切换).
   */
  focusOnMount?: boolean
}

/**
 * 「工作台」 radiogroup with two radio segments, 「氢原子」 and 「一维」: one tab
 * stop (the checked segment), and the arrow keys move to and select the other
 * segment, as the WAI-ARIA radio pattern does.
 */
export function WorkbenchSwitch({ value, onChange, focusOnMount = false }: WorkbenchSwitchProps) {
  const buttons = useRef<Partial<Record<WorkbenchId, HTMLButtonElement | null>>>({})
  const initialFocus = useRef(focusOnMount ? value : null)

  useEffect(() => {
    if (initialFocus.current !== null) buttons.current[initialFocus.current]?.focus()
  }, [])

  const select = (id: WorkbenchId): void => {
    buttons.current[id]?.focus()
    if (id !== value) onChange(id)
  }

  const onKeyDown = (event: KeyboardEvent<HTMLButtonElement>, index: number): void => {
    const step =
      event.key === 'ArrowRight' || event.key === 'ArrowDown' ? 1 : event.key === 'ArrowLeft' || event.key === 'ArrowUp' ? -1 : 0
    if (step === 0) return
    event.preventDefault()
    const next = SEGMENTS[(index + step + SEGMENTS.length) % SEGMENTS.length].id
    select(next)
  }

  return (
    <div className="qv-workbench-switch" role="radiogroup" aria-label="工作台">
      {SEGMENTS.map((segment, index) => (
        <button
          type="button"
          key={segment.id}
          role="radio"
          data-workbench={segment.id}
          aria-checked={segment.id === value}
          tabIndex={segment.id === value ? 0 : -1}
          ref={(node) => {
            buttons.current[segment.id] = node
          }}
          onClick={() => select(segment.id)}
          onKeyDown={(event) => onKeyDown(event, index)}
        >
          {segment.label}
        </button>
      ))}
    </div>
  )
}
