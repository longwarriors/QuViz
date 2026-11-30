/** @vitest-environment jsdom */
import { act, createElement } from 'react'
import { describe, expect, it, vi } from 'vitest'

import { mount } from '../../test/mount'
import { WorkbenchSwitch } from './WorkbenchSwitch'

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

describe('WorkbenchSwitch', () => {
  it('is a 工作台 radiogroup of 氢原子、一维、径向 and 二维 with one tab stop on the checked segment', async () => {
    const tree = await mount(createElement(WorkbenchSwitch, { value: 'lab1d', onChange: () => {} }))
    const group = tree.container.querySelector('[role="radiogroup"]')!
    expect(group.getAttribute('aria-label')).toBe('工作台')
    const radios = [...group.querySelectorAll('[role="radio"]')]
    expect(radios.map((radio) => [radio.getAttribute('data-workbench'), radio.textContent, radio.getAttribute('aria-checked'), radio.getAttribute('tabindex')])).toEqual([
      ['hydrogen', '氢原子', 'false', '-1'],
      ['lab1d', '一维', 'true', '0'],
      ['radial', '径向', 'false', '-1'],
      ['lab2d', '二维', 'false', '-1'],
    ])
    expect(radios.every((radio) => radio.tagName === 'BUTTON')).toBe(true)
    await tree.unmount()
  })

  it('selects and focuses the other segment with the arrow keys, and ignores other keys', async () => {
    const onChange = vi.fn()
    const tree = await mount(createElement(WorkbenchSwitch, { value: 'hydrogen', onChange }))
    const hydrogen = tree.container.querySelector('[data-workbench="hydrogen"]')!
    const lab1d = tree.container.querySelector('[data-workbench="lab1d"]')!
    expect((await press(hydrogen, 'ArrowRight')).defaultPrevented).toBe(true)
    expect(onChange).toHaveBeenLastCalledWith('lab1d')
    expect(document.activeElement).toBe(lab1d)
    await press(hydrogen, 'ArrowLeft')
    expect(onChange).toHaveBeenLastCalledWith('lab2d')
    await press(hydrogen, 'ArrowDown')
    await press(hydrogen, 'ArrowUp')
    expect(onChange).toHaveBeenCalledTimes(4)
    expect((await press(hydrogen, 'Tab')).defaultPrevented).toBe(false)
    expect(onChange).toHaveBeenCalledTimes(4)
    await tree.unmount()
  })

  it('reports a click on the other segment and not on the checked one', async () => {
    const onChange = vi.fn()
    const tree = await mount(createElement(WorkbenchSwitch, { value: 'hydrogen', onChange }))
    await interact(() => {
      tree.container.querySelector('[data-workbench="hydrogen"]')!.dispatchEvent(new MouseEvent('click', { bubbles: true }))
      tree.container.querySelector('[data-workbench="lab1d"]')!.dispatchEvent(new MouseEvent('click', { bubbles: true }))
    })
    expect(onChange).toHaveBeenCalledTimes(1)
    expect(onChange).toHaveBeenCalledWith('lab1d')
    expect(document.activeElement).toBe(tree.container.querySelector('[data-workbench="lab1d"]'))
    await tree.unmount()
  })

  it('puts focus on the checked segment when remounted after a switch', async () => {
    const tree = await mount(createElement(WorkbenchSwitch, { value: 'lab1d', onChange: () => {}, focusOnMount: true }))
    expect(document.activeElement).toBe(tree.container.querySelector('[data-workbench="lab1d"]'))
    await tree.unmount()
    const quiet = await mount(createElement(WorkbenchSwitch, { value: 'lab1d', onChange: () => {} }))
    await quiet.update(createElement(WorkbenchSwitch, { value: 'hydrogen', onChange: () => {}, focusOnMount: true }))
    expect(document.activeElement).toBe(document.body)
    await quiet.unmount()
  })
})
