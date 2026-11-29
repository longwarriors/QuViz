import { useEffect, useId, useRef, type KeyboardEvent } from 'react'

import { formatMetricValue, type LevelModel } from './model'

export interface LevelListProps {
  levels: readonly LevelModel[]
  selected: number
  onSelect(level: number): void
}

/** Highest energy on top, as on an energy diagram; a degenerate pair keeps catalogue order. */
export function levelOrder(levels: readonly LevelModel[]): LevelModel[] {
  return [...levels].sort((a, b) => b.energy - a.energy || a.level - b.level)
}

/** Keep a selection visible within its own list without moving the surrounding control panel. */
export function revealListSelection(list: HTMLElement | null | undefined, selector: string): void {
  const selected = list?.querySelector(selector)
  if (!list || !selected) return
  const row = selected.getBoundingClientRect()
  const top = list.getBoundingClientRect().top + list.clientTop
  const bottom = top + list.clientHeight
  if (row.top < top) list.scrollTop += row.top - top
  else if (row.bottom > bottom) list.scrollTop += row.bottom - bottom
}

/**
 * The keyboard and screen-reader way to choose a level (spec §4.4 键盘): a
 * listbox in the 参数 group, ↑ to the next higher level, ↓ to the next lower,
 * Home / End to the top / bottom. The stage's hit bands are only a pointer
 * convenience; both write the same `level`.
 */
export function LevelList({ levels, selected, onSelect }: LevelListProps) {
  const baseId = useId()
  const list = useRef<HTMLUListElement>(null)
  const ordered = levelOrder(levels)
  const index = ordered.findIndex((level) => level.level === selected)
  const selectedId = index < 0 ? undefined : `${baseId}-level-${selected}`

  useEffect(() => {
    revealListSelection(list.current, '[aria-selected="true"]')
  }, [selectedId])

  const onKeyDown = (event: KeyboardEvent<HTMLUListElement>): void => {
    if (ordered.length === 0) return
    const current = index < 0 ? ordered.length - 1 : index
    const next =
      event.key === 'ArrowUp'
        ? Math.max(0, current - 1)
        : event.key === 'ArrowDown'
          ? Math.min(ordered.length - 1, current + 1)
          : event.key === 'Home'
            ? 0
            : event.key === 'End'
              ? ordered.length - 1
              : undefined
    if (next === undefined) return
    event.preventDefault()
    if (ordered[next].level !== selected) onSelect(ordered[next].level)
  }

  return (
    <ul
      ref={list}
      className="qv-lab1d-levels"
      role="listbox"
      aria-label="能级"
      tabIndex={0}
      aria-activedescendant={selectedId}
      onKeyDown={onKeyDown}
    >
      {ordered.map((level) => (
        <li
          key={level.level}
          id={`${baseId}-level-${level.level}`}
          className="qv-lab1d-level-option"
          role="option"
          aria-selected={level.level === selected}
          data-level-option={level.level}
          onClick={() => onSelect(level.level)}
        >
          <span className="qv-lab1d-level-name">{level.label}</span>
          <span className="qv-lab1d-level-energy">{`${formatMetricValue(level.energy)} Ha`}</span>
          {level.boxFlag ? (
            <span className="qv-tag" data-tone="warn">
              盒
            </span>
          ) : null}
          {level.classification === 'box' ? <span className="qv-tag">盒态</span> : null}
        </li>
      ))}
    </ul>
  )
}
