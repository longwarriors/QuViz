/** @vitest-environment jsdom */
import { act, createElement } from 'react'
import { describe, expect, it, vi } from 'vitest'

import { infiniteWellModel, oscillatorModel, ringModel } from '../../test/lab1dFixtures'
import { mount } from '../../test/mount'
import { LevelList, levelOrder, revealListSelection } from './LevelList'

/** Run `body` in act with React's act flag on (the pattern of Inspector.test.tsx and rows.test.tsx). */
async function interact(body: () => void | Promise<void>): Promise<void> {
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

async function press(target: Element, key: string): Promise<KeyboardEvent> {
  const event = new KeyboardEvent('keydown', { key, bubbles: true, cancelable: true })
  await interact(() => {
    target.dispatchEvent(event)
  })
  return event
}

describe('levelOrder', () => {
  it('puts the highest energy on top and keeps a degenerate pair in catalogue order', () => {
    expect(levelOrder(infiniteWellModel().levels).map((level) => level.level)).toEqual([6, 5, 4, 3, 2, 1, 0])
    expect(levelOrder(ringModel().levels).map((level) => level.level)).toEqual([5, 6, 3, 4, 1, 2, 0])
  })
})

describe('LevelList', () => {
  it('reveals a selected row in its own scrollport without scrolling the panel', () => {
    const panel = document.createElement('aside')
    const list = panel.appendChild(document.createElement('ul'))
    const row = list.appendChild(document.createElement('li'))
    panel.scrollTop = 80
    list.scrollTop = 40
    Object.defineProperty(list, 'clientHeight', { value: 100 })
    vi.spyOn(list, 'getBoundingClientRect').mockReturnValue(new DOMRect(0, 200, 140, 100))
    const bounds = vi.spyOn(row, 'getBoundingClientRect')
    for (const [y, scrollTop] of [[180, 20], [210, 20], [294, 34]]) {
      bounds.mockReturnValue(new DOMRect(0, y, 140, 20))
      revealListSelection(list, 'li')
      expect(list.scrollTop).toBe(scrollTop)
      expect(panel.scrollTop).toBe(80)
    }
  })

  it('is a focusable listbox whose options name the level, its energy and its box tags', async () => {
    const tree = await mount(createElement(LevelList, { levels: oscillatorModel().levels, selected: 2, onSelect: () => {} }))
    const list = tree.container.querySelector('[role="listbox"]')!
    expect(list.getAttribute('aria-label')).toBe('能级')
    expect(list.getAttribute('tabindex')).toBe('0')
    const options = [...list.querySelectorAll('[role="option"]')]
    expect(options.map((option) => option.getAttribute('data-level-option'))).toEqual(['3', '2', '1', '0'])
    const chosen = list.querySelector('[data-level-option="2"]')!
    expect(chosen.getAttribute('aria-selected')).toBe('true')
    expect(list.getAttribute('aria-activedescendant')).toBe(chosen.id)
    expect(chosen.textContent).toBe('n = 2' + '2.4738 Ha' + '盒')
    await tree.unmount()
  })

  it('moves up to a higher level with ↑, down with ↓, and to the ends with Home / End', async () => {
    const onSelect = vi.fn()
    const levels = infiniteWellModel().levels
    const tree = await mount(createElement(LevelList, { levels, selected: 3, onSelect }))
    const list = tree.container.querySelector('[role="listbox"]')!
    expect((await press(list, 'ArrowUp')).defaultPrevented).toBe(true)
    expect(onSelect).toHaveBeenLastCalledWith(4)
    await press(list, 'ArrowDown')
    expect(onSelect).toHaveBeenLastCalledWith(2)
    await press(list, 'Home')
    expect(onSelect).toHaveBeenLastCalledWith(6)
    await press(list, 'End')
    expect(onSelect).toHaveBeenLastCalledWith(0)
    expect((await press(list, 'Tab')).defaultPrevented).toBe(false)
    expect(onSelect).toHaveBeenCalledTimes(4)
    await tree.unmount()
  })

  it('stays put at the ends and starts from the lowest level when nothing is selected', async () => {
    const onSelect = vi.fn()
    const levels = infiniteWellModel().levels
    const tree = await mount(createElement(LevelList, { levels, selected: 6, onSelect }))
    const list = tree.container.querySelector('[role="listbox"]')!
    await press(list, 'ArrowUp')
    expect(onSelect).not.toHaveBeenCalled()
    await tree.update(createElement(LevelList, { levels, selected: 42, onSelect }))
    expect(list.hasAttribute('aria-activedescendant')).toBe(false)
    await press(list, 'ArrowUp')
    expect(onSelect).toHaveBeenLastCalledWith(1)
    await tree.update(createElement(LevelList, { levels: [], selected: 0, onSelect }))
    await press(list, 'ArrowUp')
    expect(onSelect).toHaveBeenCalledTimes(1)
    await tree.unmount()
  })

  it('selects a level on click and marks a box state', async () => {
    const onSelect = vi.fn()
    const model = oscillatorModel()
    const levels = model.levels.map((level) => (level.level === 0 ? { ...level, classification: 'box' as const } : level))
    const tree = await mount(createElement(LevelList, { levels, selected: 0, onSelect }))
    const option = tree.container.querySelector('[data-level-option="1"]')!
    await interact(() => {
      option.dispatchEvent(new MouseEvent('click', { bubbles: true }))
    })
    expect(onSelect).toHaveBeenCalledWith(1)
    expect(tree.container.querySelector('[data-level-option="0"]')!.textContent).toContain('盒态')
    await tree.unmount()
  })
})
