import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'

import { LoadingOverlay } from './LoadingOverlay'

const render = (visible: boolean): string =>
  renderToStaticMarkup(createElement(LoadingOverlay, { visible }))

describe('LoadingOverlay covers the viewport only when there is nothing in it', () => {
  it('renders nothing at all when it is not visible', () => {
    // Not "renders an invisible div": App keeps the last frame on screen while
    // a refetch runs, and anything painted over the viewport at that moment
    // hides a picture that is still true.
    expect(render(false)).toBe('')
  })

  it('names what it is waiting for when it is visible', () => {
    const markup = render(true)
    expect(markup).toContain('loading-overlay')
    expect(markup).toContain('正在构建量子场')
    expect(markup).toContain('采样 · 网格构建 · GPU 上传')
    expect(markup).toContain('data-chrome=""')
  })

  it('says what the 1D workbench is doing when told, instead of the GPU upload it does not do', () => {
    const markup = renderToStaticMarkup(createElement(LoadingOverlay, { visible: true, detail: '求解或读取载荷 · 校验 · SVG 绘制' }))
    expect(markup).toContain('求解或读取载荷 · 校验 · SVG 绘制')
    expect(markup).not.toContain('GPU')
  })
})
