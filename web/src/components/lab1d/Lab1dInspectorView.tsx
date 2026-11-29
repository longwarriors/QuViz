import { AlertTriangle, X } from 'lucide-react'
import { memo, useId, useRef, useState, type KeyboardEvent } from 'react'

import { SeriesChart } from '../charts/SeriesChart'
import { formatFinite, formatFiniteUnit } from '../format'
import { nextRovingIndex } from '../rovingTabs'
import { BudgetChart } from './BudgetChart'
import { ConvergenceChart } from './ConvergenceChart'
import { diagnosticsPlot, observablePlot } from './evolutionPlots'
import {
  clampFrame,
  formatMetricValue,
  frameMetric,
  selectedLevel,
  unitLabel,
  type EvolutionModel,
  type Lab1dModel,
  type MetricModel,
  type StationaryModel,
} from './model'
import { TrustCard } from './TrustCard'

export interface Lab1dInspectorViewProps {
  model: Lab1dModel | null
  status: 'loading' | 'ready' | 'error'
  /** The request failure to show when status is 'error'. */
  errorText?: string | null
  level: number
  frame: number
  overlays: readonly string[]
  /** The id the stage svg's aria-describedby names: the summary table's id. */
  describedBy: string
  /** `metadata.references`: bib keys, shown in 引用. */
  references: readonly string[]
  staticMode: boolean
  /** Live mode: the measured round trip of the request on screen, or null. */
  roundTripMs: number | null
  open?: boolean
  mobileOpen?: boolean
  onClose?(): void
}

type Tab = 'overview' | 'charts' | 'contract' | 'references'

const TABS: readonly { id: Tab; label: string }[] = [
  { id: 'overview', label: '概览' },
  { id: 'charts', label: '图表' },
  { id: 'contract', label: '场景契约' },
  { id: 'references', label: '引用' },
]

const FIXED2 = { kind: 'fixed', digits: 2 } as const
const FIXED6 = { kind: 'fixed', digits: 6 } as const

const withUnit = (value: number, unit: string | null): string => {
  const text = formatMetricValue(value)
  const label = unitLabel(unit)
  return label === '' || text === '—' ? text : `${text} ${label}`
}

/** Metrics as a four-column table: quantity, value, reference, error. */
function MetricTable({ metrics, caption }: { metrics: readonly MetricModel[]; caption: string }) {
  if (metrics.length === 0) return null
  return (
    <div className="qv-lab1d-table-scroll">
      <table className="qv-lab1d-metrics">
        <caption>{caption}</caption>
        <thead>
          <tr>
            <th scope="col">量</th>
            <th scope="col">数值</th>
            <th scope="col">参照</th>
            <th scope="col">误差</th>
          </tr>
        </thead>
        <tbody>
          {metrics.map((metric) => (
            <tr key={metric.id} data-metric-row={metric.id}>
              <th scope="row">{metric.label}</th>
              <td>{withUnit(metric.value, metric.unit)}</td>
              <td>{metric.reference === null ? '—' : `${metric.referenceKind} ${formatMetricValue(metric.reference)}`}</td>
              <td>{metric.error === null ? '—' : formatMetricValue(metric.error)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function StationarySummary({ model, id }: { model: StationaryModel; id: string }) {
  const orders = new Map((model.convergence?.levels ?? []).map((entry) => [entry.level, entry.order]))
  return (
    <table className="qv-lab1d-summary" id={id} data-summary="stationary">
      <caption>各能级摘要</caption>
      <thead>
        <tr>
          <th scope="col">能级</th>
          <th scope="col">E / Ha</th>
          <th scope="col">参照</th>
          <th scope="col">误差</th>
          <th scope="col">节点</th>
          <th scope="col">p</th>
          <th scope="col">分类</th>
        </tr>
      </thead>
      <tbody>
        {model.levels.map((level) => {
          const energy = level.metrics.find((metric) => metric.id === 'energy')
          const order = orders.get(level.level) ?? null
          return (
            <tr key={level.level} data-summary-level={level.level}>
              <th scope="row">{level.label}</th>
              <td>{formatMetricValue(level.energy)}</td>
              <td>{energy === undefined || energy.reference === null ? '—' : formatMetricValue(energy.reference)}</td>
              <td>{energy === undefined || energy.error === null ? '—' : formatMetricValue(energy.error)}</td>
              <td>{level.nodes === null ? '—' : String(level.nodes)}</td>
              <td>{order === null ? '—' : formatFinite(order, FIXED2)}</td>
              <td>{`${level.classification === 'box' ? '盒态' : '束缚态'}${level.boxFlag ? ' · 盒' : ''}`}</td>
            </tr>
          )
        })}
      </tbody>
    </table>
  )
}

const EvolutionSummary = memo(function EvolutionSummary({ model, id }: { model: EvolutionModel; id: string }) {
  const columns = [...observablePlot(model).series, ...diagnosticsPlot(model).series]
  const frames = model.times.map((_, frame) => frame).filter((frame) => frame % 10 === 0)
  return (
    <table className="qv-lab1d-summary" id={id} data-summary="evolution">
      <caption>每 10 帧摘要</caption>
      <thead>
        <tr>
          <th scope="col">帧</th>
          <th scope="col">t / (ħ/Eₕ)</th>
          {columns.map((series) => (
            <th scope="col" key={series.id}>
              {series.label}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {frames.map((frame) => (
          <tr key={frame} data-summary-frame={frame}>
            <th scope="row">{String(frame)}</th>
            <td>{formatFinite(model.times[frame], FIXED2)}</td>
            {columns.map((series) => (
              <td key={series.id}>{formatMetricValue(series.values[frame])}</td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  )
})

/**
 * The 1D detail panel (contract "C produces"): the Inspector's glass, head
 * and roving tabs 概览 / 图表 / 场景契约 / 引用. 概览 holds the selected level's
 * or the current frame's numbers and the trust card; 图表 mounts its chart
 * cards only while active and always holds the summary table the stage svg
 * is described by (a hidden panel keeps it in the DOM for that reference).
 */
export function Lab1dInspectorView({
  model,
  status,
  errorText = null,
  level,
  frame,
  overlays,
  describedBy,
  references,
  staticMode,
  roundTripMs,
  open = true,
  mobileOpen = false,
  onClose,
}: Lab1dInspectorViewProps) {
  const [active, setActive] = useState<Tab>('overview')
  const baseId = useId()
  const tabRefs = useRef<Array<HTMLButtonElement | null>>([])
  const visible = open || mobileOpen
  const tabId = (tab: Tab): string => `${baseId}-${tab}-tab`
  const panelId = (tab: Tab): string => `${baseId}-${tab}-panel`
  const onTabKey = (event: KeyboardEvent<HTMLButtonElement>, index: number): void => {
    const next = nextRovingIndex(event.key, index, TABS.length)
    if (next === undefined) return
    event.preventDefault()
    setActive(TABS[next].id)
    tabRefs.current[next]?.focus()
  }
  const selected = model?.kind === 'stationary' ? selectedLevel(model, level) : null
  const shownFrame = model?.kind === 'evolution' ? clampFrame(model, frame) : 0
  const title = model?.title ?? (status === 'loading' ? '计算中…' : '暂无数据')
  const failed = status === 'error' && errorText !== null
  const subtitle =
    model === null
      ? failed
        ? '请求失败，没有数据可显示'
        : status === 'loading' ? '等待一维数据' : '暂无一维数据'
      : model.kind === 'stationary'
        ? (selected?.label ?? '没有能级')
        : `帧 ${shownFrame} / ${model.times.length - 1} · t = ${formatFinite(model.times[shownFrame], FIXED2)} ħ/Eₕ`
  const energy = model === null ? undefined : model.kind === 'stationary' ? selected?.energy : model.energy0
  const timing = staticMode ? '预计算' : roundTripMs === null ? '—' : `本机往返耗时 ${formatFinite(roundTripMs, { kind: 'fixed', digits: 0 })} ms`

  return (
    <aside
      id="science-inspector"
      className={`inspector-panel qv-glass${visible ? ' is-open' : ''}${mobileOpen ? ' mobile-open' : ''}`}
      aria-label="科学详情"
      aria-hidden={!visible}
      inert={!visible}
      data-chrome=""
      data-lab1d-inspector=""
      onKeyDown={(event) => {
        if (event.key !== 'Escape' || onClose === undefined) return
        event.preventDefault()
        event.stopPropagation()
        onClose()
      }}
    >
      <div className="qv-detail-head">
        <div className="qv-detail-title">
          <h2>{title}</h2>
          <p className="qv-detail-sub">{subtitle}</p>
        </div>
        <span className="energy-pill">{formatFiniteUnit(energy, FIXED6, 'Ha')}</span>
        {onClose === undefined ? null : (
          <button type="button" className="inspector-close qv-icon-button" onClick={onClose} aria-label="关闭科学详情" title="关闭科学详情">
            <X size={17} aria-hidden="true" />
          </button>
        )}
      </div>
      <div className="inspector-tabs" role="tablist" aria-label="科学详情视图">
        {TABS.map((tab, index) => (
          <button
            type="button"
            role="tab"
            key={tab.id}
            id={tabId(tab.id)}
            ref={(node) => {
              tabRefs.current[index] = node
            }}
            aria-selected={active === tab.id}
            aria-controls={panelId(tab.id)}
            tabIndex={active === tab.id ? 0 : -1}
            className={active === tab.id ? 'active' : ''}
            onClick={() => setActive(tab.id)}
            onKeyDown={(event) => onTabKey(event, index)}
          >
            {tab.label}
          </button>
        ))}
      </div>
      <div className="inspector-body">
        <section id={panelId('overview')} className="inspector-tab-panel" role="tabpanel" aria-labelledby={tabId('overview')} hidden={active !== 'overview'}>
          {model === null ? null : model.kind === 'stationary' ? (
            <MetricTable metrics={[...(selected?.metrics ?? []), ...model.runMetrics]} caption={`${selected?.label ?? ''} 的指标`} />
          ) : (
            <>
              <MetricTable metrics={model.series.map((series) => frameMetric(series, shownFrame))} caption={`第 ${shownFrame} 帧`} />
              <MetricTable metrics={model.runMetrics} caption="整次运行" />
            </>
          )}
          {model === null ? null : <TrustCard trust={model.trust} warnings={model.warnings} deliberateDemo={model.deliberateDemo} />}
          {failed ? (
            <div className="warning-card error" data-lab1d-error="">
              <AlertTriangle size={16} aria-hidden="true" />
              <span>{`请求失败 · ${errorText}`}</span>
            </div>
          ) : null}
        </section>
        <section id={panelId('charts')} className="inspector-tab-panel charts-panel" role="tabpanel" aria-labelledby={tabId('charts')} hidden={active !== 'charts'}>
          {/* Chart cards mount only while this tab is open; the summary table below stays for aria-describedby. */}
          {active === 'charts' && visible && model !== null ? (
            <div className="qv-charts" data-lab1d-charts="">
              {model.kind === 'stationary' ? (
                <>
                  {model.convergence === null ? null : (
                    <ConvergenceChart model={model.convergence} level={level} showPoint={overlays.includes('point')} />
                  )}
                  {model.budget === null ? null : <BudgetChart model={model.budget} level={level} />}
                </>
              ) : (
                <>
                  <SeriesChart chart="observable" title="可观测量" times={model.times} frame={shownFrame} {...observablePlot(model)} />
                  <SeriesChart chart="diagnostics" title="守恒诊断" times={model.times} frame={shownFrame} showMax {...diagnosticsPlot(model)} />
                </>
              )}
            </div>
          ) : null}
          <div className="qv-lab1d-table-scroll">
            {model === null ? (
              <p className="inspector-empty" id={describedBy}>
                暂无数据表。
              </p>
            ) : model.kind === 'stationary' ? (
              <StationarySummary model={model} id={describedBy} />
            ) : (
              <EvolutionSummary model={model} id={describedBy} />
            )}
          </div>
        </section>
        <section id={panelId('contract')} className="inspector-tab-panel contract-panel" role="tabpanel" aria-labelledby={tabId('contract')} hidden={active !== 'contract'}>
          <dl className="contract-list">
            {model?.contract.filter(({ label }) => label !== '符号约定' && label !== '耗时').map((row) => (
              <div key={row.label}>
                <dt>{row.label}</dt>
                <dd>{row.value}</dd>
              </div>
            ))}
            {model === null ? null : (
              <div>
                <dt>符号约定</dt>
                <dd>{model.signConvention}</dd>
              </div>
            )}
            <div data-timing="">
              <dt>耗时</dt>
              <dd>{timing}</dd>
            </div>
          </dl>
        </section>
        <section id={panelId('references')} className="inspector-tab-panel references-panel" role="tabpanel" aria-labelledby={tabId('references')} hidden={active !== 'references'}>
          {references.length > 0 ? (
            <div className="reference-block">
              <span>参考文献 key</span>
              {references.map((reference) => (
                <code key={reference}>{reference}</code>
              ))}
            </div>
          ) : (
            <p className="inspector-empty">当前实验尚未报告参考文献 key。</p>
          )}
        </section>
      </div>
    </aside>
  )
}
