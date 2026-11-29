import { AlertTriangle, Info } from 'lucide-react'

import { formatMetricValue, unitLabel, type MetricModel, type MetricState, type WarningModel } from './model'

const STATE_LABELS: Readonly<Record<MetricState, string>> = {
  ok: '通过',
  warn: '警告',
  error: '错误',
  info: '信息',
}

export interface TrustCardProps {
  trust: readonly MetricModel[]
  warnings: readonly WarningModel[]
  deliberateDemo: { warningIds: readonly string[]; note: string } | null
}

/**
 * The 可信度 card (spec §4.4 详情面板): one row per server check with its
 * value, threshold and verdict word — the verdicts are the server's (D14),
 * shown verbatim — then every warning and the deliberate-demo note in full,
 * which is where the stage's 「另有 n 条」 points.
 */
export function TrustCard({ trust, warnings, deliberateDemo }: TrustCardProps) {
  return (
    <section className="qv-trust" data-trust="" aria-label="可信度">
      <h3 className="qv-trust-title">可信度</h3>
      {trust.length === 0 ? (
        <p className="inspector-empty">没有可信度检查。</p>
      ) : (
        <ul className="qv-trust-list">
          {trust.map((metric) => {
            return (
              <li key={metric.id} className="qv-trust-row" data-metric={metric.id} data-state={metric.state}>
                <span className="qv-trust-label">{metric.label}</span>
                <span className="qv-trust-value">{formatMetricValue(metric.value)}{metric.unit && ` ${unitLabel(metric.unit)}`}</span>
                <span className="qv-trust-threshold">
                  {metric.threshold === null ? '—' : `阈值 ${formatMetricValue(metric.threshold)}`}
                </span>
                <span className="qv-trust-state">{STATE_LABELS[metric.state]}</span>
              </li>
            )
          })}
        </ul>
      )}
      {warnings.map((warning) => (
        <div key={warning.id} className="warning-card" data-warning={warning.id}>
          <AlertTriangle size={16} aria-hidden="true" />
          <span>{warning.text}</span>
        </div>
      ))}
      {deliberateDemo === null ? null : (
        <div className="warning-card" data-deliberate-demo="">
          <Info size={16} aria-hidden="true" />
          <span>
            <strong>故意演示</strong> {deliberateDemo.note}
          </span>
        </div>
      )}
    </section>
  )
}
