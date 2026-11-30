import { X } from 'lucide-react'
import { useEffect, useId, useRef, useState, type KeyboardEvent } from 'react'

import { runtimeMode } from '../api/runtimeMode'
import { nextRovingIndex } from './rovingTabs'

export interface GuideChapter {
  title: string
  /** Relative to the Pages site root, where the lab lives; the textbook is at learn/. */
  path: string
}

/**
 * Chapters 0–18 and both appendices, in the reading order of mkdocs.yml's 教材 nav.
 * GuideDialog.test.tsx checks the titles, links and source pages against the textbook.
 */
export const TEXTBOOK_CHAPTERS: readonly GuideChapter[] = [
  { title: '0 如何使用本书与实验室', path: 'learn/textbook/00-how-to-use/' },
  { title: '1 波函数与 Born 规则', path: 'learn/textbook/01-wavefunction/' },
  { title: '2 氢原子：量子数与能级', path: 'learn/textbook/02-hydrogen-levels/' },
  { title: '3 径向分布与节点', path: 'learn/textbook/03-radial-nodes/' },
  { title: '4 实轨道与复轨道', path: 'learn/textbook/04-real-complex/' },
  { title: '5 电子云：从概率到采样', path: 'learn/textbook/05-electron-cloud/' },
  { title: '6 等值面：轨道的“形状”', path: 'learn/textbook/06-isosurface/' },
  { title: '7 相位与平面切片', path: 'learn/textbook/07-phase-slices/' },
  { title: '8 概率流', path: 'learn/textbook/08-probability-current/' },
  { title: '9 叠加态与时间演化', path: 'learn/textbook/09-superposition-time/' },
  { title: '10 从密度到实验图样', path: 'learn/textbook/10-experiment/' },
  { title: '11 对称性与杂化', path: 'learn/textbook/11-symmetry-hybridization/' },
  { title: '12 网格上的薛定谔方程：无限深势阱', path: 'learn/textbook/12-grid-infinite-well/' },
  { title: '13 谐振子：网格误差与盒子误差', path: 'learn/textbook/13-harmonic-oscillator/' },
  { title: '14 有限深势阱：禁区、盒态与跳变势', path: 'learn/textbook/14-finite-well/' },
  { title: '15 从定态到波包：拍频与 Crank–Nicolson', path: 'learn/textbook/15-wave-packets/' },
  { title: '16 双势阱：隧穿就是拍频', path: 'learn/textbook/16-double-well/' },
  { title: '17 势垒散射：隧穿与动量平均', path: 'learn/textbook/17-barrier-scattering/' },
  { title: '18 周期边界与分裂算符：怎样判断结果可信', path: 'learn/textbook/18-periodic-split-operator/' },
  { title: '19 二维波包与 Strang 分裂', path: 'learn/textbook/19-two-dimensional-wave-packets/' },
  { title: '20 球对称径向方程、核尖点与硬截断陷阱', path: 'learn/textbook/20-radial-coulomb-cusp/' },
  { title: '21 Yukawa 屏蔽势与球形有限深势阱', path: 'learn/textbook/21-yukawa-spherical-well/' },
  { title: '22 二维谐振子与简并子空间对称定标', path: 'learn/textbook/22-two-dimensional-oscillator-degeneracy/' },
  { title: '23 二维双缝干涉与复吸收边界（CAP）', path: 'learn/textbook/23-double-slit-and-cap/' },
  { title: '24 二维势垒散射、绕射与三维求解边界', path: 'learn/textbook/24-scattering-and-3d-boundary/' },
  { title: '附录 A 常见误区', path: 'learn/textbook/appendix-a-misconceptions/' },
  { title: '附录 B 符号与单位', path: 'learn/textbook/appendix-b-notation-units/' },
]

const FOCUSABLE = 'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), [tabindex]'

/** Tab stops inside `root`: focusable, not hidden, not a roving tabindex -1. */
export function focusableWithin(root: HTMLElement): HTMLElement[] {
  return Array.from(root.querySelectorAll<HTMLElement>(FOCUSABLE)).filter(
    (element) => element.tabIndex >= 0 && element.closest('[hidden]') === null,
  )
}

type GuideTab = 'overview' | 'reading' | 'chapters'

const GUIDE_TABS: readonly { id: GuideTab; label: string }[] = [
  { id: 'overview', label: '概览' },
  { id: 'reading', label: '读图指南' },
  { id: 'chapters', label: '教材章节' },
]

function OverviewGuide() {
  const staticBuild = runtimeMode() === 'static'
  return (
    <>
      <p>
        QuViz 把氢样原子的量子态画成可以旋转、切片和播放的三维场景。<strong>说的 = 画的</strong>：
        每一种颜色、每一个数字都来自 Python 计算核心（或它预先导出的目录），浏览器只负责绘制。
      </p>
      <h3>当前模式</h3>
      <p>
        {staticBuild
          ? '教学预览：所有场景来自预计算目录；未预计算的组合会如实标注“未预计算”。本地运行 quviz serve 可实时计算任意参数。'
          : '实时计算：每个场景都由本地 FastAPI 服务按需计算。'}
      </p>
      <h3>怎么用</h3>
      <ul>
        <li><strong>左侧“控制”</strong>：选择本征态或叠加态、表示法与显示选项；可收起为“调节”按钮。</li>
        <li><strong>底部时间胶囊</strong>：叠加态可播放、逐帧步进，或拖动一个周期内的帧。</li>
        <li><strong>右侧“科学详情”</strong>：概览、图表（径向分布、能级、叠加系数）、场景契约与引用。</li>
        <li><strong>右上“查找量子态”</strong>：输入 2p、3d 或“叠加”即可跳转。</li>
        <li><strong>复制链接</strong>会把当前状态写进网址，发给别人就能打开同一幅图。</li>
      </ul>
      <p className="qv-dialog-meta">QuViz 0.1.0 · 坐标约定：z 轴朝上，左下角为坐标指示。</p>
    </>
  )
}

function ReadingGuide() {
  return (
    <>
      <h3>电子云</h3>
      <p>每个点按 |ψ|² d³r 独立采样，视觉权重相同；点的颜色是波函数的相位 arg ψ，不是电荷。</p>
      <h3>等值面</h3>
      <p>曲面包围指定的概率质量（默认 90%），是 |ψ|² 的一个等值面，不是“电子的边界”；颜色同样表示相位。</p>
      <h3>平面切片</h3>
      <p>
        在过原子核的主平面上采样一个标量场：|ψ|²（亮度 ∝ |ψ|/max|ψ|）、Re ψ / Im ψ（青—灰—红，按平面最大值归一化）
        或 arg ψ（色轮）。相位切片中的透明像素是振幅太小、相位无定义的区域，不是节点。
      </p>
      <h3>概率流线</h3>
      <p>j/ρ 的流线，颜色表示速率（色带按 √(速率 ÷ 最大值) 排布）。它们是概率流，不是电子轨迹。</p>
      <h3>时间演化</h3>
      <p>本征态的 |ψ|² 不随时间变化；能量不同的本征态叠加会以拍周期 T = 2π/ΔE 振荡，能量相同则不动。</p>
      <h3>图例与 Bloom</h3>
      <p>右下角图例与渲染器逐字节核对；把 Bloom 调到大于 0 后，屏幕颜色不再与图例完全一致。</p>
    </>
  )
}

function ChaptersGuide() {
  if (runtimeMode() !== 'static') {
    return (
      <>
        <p>
          教材随 GitHub Pages 版本发布。在本地阅读：运行{' '}
          <code>uv run --group docs mkdocs serve -a 127.0.0.1:8001</code>，然后打开 http://127.0.0.1:8001/。
        </p>
        <ol className="qv-chapter-list">
          {TEXTBOOK_CHAPTERS.map((chapter) => (
            <li key={chapter.path}>{chapter.title}</li>
          ))}
        </ol>
      </>
    )
  }
  return (
    <>
      <p>按学习顺序排列；每章都有可交互的嵌入图，并能一键在实验室中打开。</p>
      <ol className="qv-chapter-list">
        {TEXTBOOK_CHAPTERS.map((chapter) => (
          <li key={chapter.path}>
            <a href={`./${chapter.path}`}>{chapter.title}</a>
          </li>
        ))}
      </ol>
    </>
  )
}

/**
 * The in-app guide: the lab's "About" modal, with its textbook entry points.
 * The first role=dialog in the app: aria-modal, focus moved in and trapped,
 * Escape closes (and does not reach the page's own Escape handler), focus
 * returns to where it was.
 */
export function GuideDialog({ open, onClose }: { open: boolean; onClose: () => void }) {
  const [tab, setTab] = useState<GuideTab>('overview')
  const dialogRef = useRef<HTMLDivElement | null>(null)
  const tabRefs = useRef<Array<HTMLButtonElement | null>>([])
  const titleId = useId()
  const baseId = useId()

  useEffect(() => {
    if (!open) return undefined
    const previous = document.activeElement instanceof HTMLElement ? document.activeElement : null
    dialogRef.current?.querySelector<HTMLElement>('[role="tab"][tabindex="0"]')?.focus()
    return () => previous?.focus()
  }, [open])

  // Escape and the Tab trap listen on the DOCUMENT, in the capture phase, not
  // on the dialog: a listener on the dialog hears only keys pressed while
  // focus is inside it, and focus can leave without the reader meaning to
  // (a click on the guide's own text used to send it to <body>). Capturing
  // also keeps an Escape meant for the guide from reaching the page's own
  // Escape handling.
  useEffect(() => {
    if (!open) return undefined
    const onKeyDown = (event: globalThis.KeyboardEvent): void => {
      const dialog = dialogRef.current
      if (dialog === null) return
      if (event.key === 'Escape') {
        event.preventDefault()
        event.stopPropagation()
        onClose()
        return
      }
      if (event.key !== 'Tab') return
      const items = focusableWithin(dialog)
      if (items.length === 0) return
      const first = items[0]
      const last = items[items.length - 1]
      const active = document.activeElement
      // The dialog element itself (tabIndex -1) counts as outside its tab
      // order: from there Shift+Tab would otherwise step back into the page.
      const inside = active !== dialog && dialog.contains(active)
      if (event.shiftKey && (active === first || !inside)) {
        event.preventDefault()
        last.focus()
      } else if (!event.shiftKey && (active === last || !inside)) {
        event.preventDefault()
        first.focus()
      }
    }
    document.addEventListener('keydown', onKeyDown, true)
    return () => document.removeEventListener('keydown', onKeyDown, true)
  }, [open, onClose])

  if (!open) return null

  const tabId = (id: GuideTab): string => `${baseId}-${id}-tab`
  const panelId = (id: GuideTab): string => `${baseId}-${id}-panel`

  const onTabKeyDown = (event: KeyboardEvent<HTMLButtonElement>, index: number): void => {
    const next = nextRovingIndex(event.key, index, GUIDE_TABS.length)
    if (next === undefined) return
    event.preventDefault()
    setTab(GUIDE_TABS[next].id)
    tabRefs.current[next]?.focus()
  }

  return (
    <div
      className="qv-dialog-backdrop"
      data-chrome=""
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) onClose()
      }}
    >
      <div
        className="qv-dialog"
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        ref={dialogRef}
        // Focusable, not tabbable: a click on the guide's text lands focus
        // here instead of on <body>, behind the backdrop.
        tabIndex={-1}
      >
        <div className="qv-dialog-head">
          <h2 id={titleId}>关于 QuViz 实验室</h2>
          <button type="button" className="qv-icon-button qv-dialog-close" aria-label="关闭指南" onClick={onClose}>
            <X size={18} aria-hidden="true" />
          </button>
        </div>
        <div className="qv-tabs" role="tablist" aria-label="指南视图">
          {GUIDE_TABS.map((entry, index) => (
            <button
              type="button"
              role="tab"
              key={entry.id}
              id={tabId(entry.id)}
              ref={(node) => {
                tabRefs.current[index] = node
              }}
              aria-selected={tab === entry.id}
              aria-controls={panelId(entry.id)}
              tabIndex={tab === entry.id ? 0 : -1}
              onClick={() => setTab(entry.id)}
              onKeyDown={(event) => onTabKeyDown(event, index)}
            >
              {entry.label}
            </button>
          ))}
        </div>
        <div className="qv-dialog-body">
          <section role="tabpanel" id={panelId('overview')} aria-labelledby={tabId('overview')} hidden={tab !== 'overview'}>
            <OverviewGuide />
          </section>
          <section role="tabpanel" id={panelId('reading')} aria-labelledby={tabId('reading')} hidden={tab !== 'reading'}>
            <ReadingGuide />
          </section>
          <section role="tabpanel" id={panelId('chapters')} aria-labelledby={tabId('chapters')} hidden={tab !== 'chapters'}>
            <ChaptersGuide />
          </section>
        </div>
      </div>
    </div>
  )
}
