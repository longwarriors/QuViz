import { useEffect, useMemo, useState } from 'react'

import { staticCatalogSpec } from '../api/capability'
import {
  defaultParamMap,
  fetchRadialCatalog,
  fetchRadialStationary,
  formatParamValue,
  type ParamMap,
} from '../api/m3Client'
import type {
  RadialExperiment,
  RadialStationaryPayload,
  SceneStatus,
} from '../api/types'
import { ShellOverlay, type ShellProps } from './ShellOverlay'

export type RadialPlotMode = 'density' | 'wavefunction'

function readInitialHashParams(): { exp: string | null; params: ParamMap } {
  const sp = new URLSearchParams(window.location.hash.replace(/^#/, ''))
  const exp = sp.get('exp')
  const params: ParamMap = {}
  for (const [k, v] of sp.entries()) {
    if (k === 'mode' || k === 'exp' || k === 'embed') continue
    const num = Number(v)
    params[k] = Number.isFinite(num) && v.trim() !== '' ? num : v
  }
  return { exp, params }
}

function polylinePoints(
  xs: readonly number[],
  ys: readonly number[],
  xMax: number,
  yMin: number,
  yMax: number,
  width: number,
  height: number,
  pad: number,
): string {
  const spanX = Math.max(xMax, 1e-6)
  const spanY = Math.max(yMax - yMin, 1e-6)
  const plotW = width - 2 * pad
  const plotH = height - 2 * pad
  return xs
    .map((x, idx) => {
      const px = pad + (Math.min(x, spanX) / spanX) * plotW
      const py = height - pad - ((Math.min(Math.max(ys[idx], yMin), yMax) - yMin) / spanY) * plotH
      return `${px.toFixed(1)},${py.toFixed(1)}`
    })
    .join(' ')
}

/**
 * Spherical radial laboratory workbench (`/api/radial/*`): pure SVG stage (no WebGL)
 * showing radial probability density |u(r)|^2 or reduced wavefunction u(r),
 * effective potential V_eff(r), Kato cusp ratio, node count, and Richardson ladder.
 */
export function RadialWorkbench({ shell }: { shell: ShellProps }) {
  const [catalog, setCatalog] = useState<RadialExperiment[] | null>(null)
  const [catalogError, setCatalogError] = useState<string | null>(null)
  const [expId, setExpId] = useState<string | null>(null)
  const [values, setValues] = useState<ParamMap>({})
  const [payload, setPayload] = useState<RadialStationaryPayload | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [selectedLevel, setSelectedLevel] = useState(0)
  const [plotMode, setPlotMode] = useState<RadialPlotMode>('density')
  const staticMode = staticCatalogSpec() !== null

  useEffect(() => {
    const controller = new AbortController()
    setLoading(true)
    fetchRadialCatalog(controller.signal)
      .then((items) => {
        if (controller.signal.aborted) return
        setCatalog(items)
        setCatalogError(null)
        const initial = readInitialHashParams()
        const picked = items.find((item) => item.id === initial.exp) ?? items[0]
        setExpId(picked.id)
        setValues({ ...defaultParamMap(picked.parameters), ...initial.params })
      })
      .catch((err: unknown) => {
        if (controller.signal.aborted) return
        setCatalogError(err instanceof Error ? err.message : String(err))
        setLoading(false)
      })
    return () => controller.abort()
  }, [])

  const currentExp = useMemo(
    () => catalog?.find((item) => item.id === expId) ?? null,
    [catalog, expId],
  )

  useEffect(() => {
    if (currentExp === null) return undefined
    const controller = new AbortController()
    setLoading(true)
    setError(null)
    fetchRadialStationary(currentExp, values, controller.signal)
      .then((data) => {
        if (controller.signal.aborted) return
        setPayload(data)
        setSelectedLevel((prev) => (prev < data.levels.length ? prev : 0))
        setLoading(false)
      })
      .catch((err: unknown) => {
        if (controller.signal.aborted) return
        setError(err instanceof Error ? err.message : String(err))
        setLoading(false)
      })
    return () => controller.abort()
  }, [currentExp, values])

  const selectExperiment = (next: RadialExperiment): void => {
    setExpId(next.id)
    setValues(defaultParamMap(next.parameters))
    setSelectedLevel(0)
  }

  const activeLevel = payload?.levels[selectedLevel] ?? null
  const rWindow = useMemo(() => {
    if (payload === null || activeLevel === null) return 20
    return Math.min(payload.r_max_bohr, Math.max(8, activeLevel.mean_r_bohr * 3.5))
  }, [payload, activeLevel])

  const status: SceneStatus =
    catalogError !== null
      ? { loading: false, error: `径向目录加载失败：${catalogError}` }
      : error !== null
        ? { loading: false, error }
        : { loading }

  const svgWidth = 760
  const svgHeight = 420
  const pad = 44

  const curveValues = activeLevel === null ? [] : plotMode === 'density' ? activeLevel.radial_density : activeLevel.u_values
  const curveMin = curveValues.length > 0 ? Math.min(0, ...curveValues) : 0
  const curveMax = curveValues.length > 0 ? Math.max(0.05, ...curveValues) : 1
  const curvePath =
    payload !== null && activeLevel !== null
      ? polylinePoints(payload.r_bohr, curveValues, rWindow, curveMin * 1.1, curveMax * 1.1, svgWidth, svgHeight, pad)
      : ''

  const vMin = payload ? Math.max(-5, Math.min(...payload.effective_potential_hartree, -1)) : -2
  const vMax = 2
  const vPath =
    payload !== null
      ? polylinePoints(
          payload.r_bohr,
          payload.effective_potential_hartree,
          rWindow,
          vMin,
          vMax,
          svgWidth,
          svgHeight,
          pad,
        )
      : ''

  const controls = (
    <aside className="qv-panel qv-glass" data-chrome="" aria-label="径向实验控制">
      {shell.compact ? shell.switcher : null}
      <div className="qv-panel-section">
        <div className="qv-section-title">径向势场实验</div>
        <div className="qv-chip-row" role="group" aria-label="径向实验选择">
          {(catalog ?? []).map((item) => (
            <button
              key={item.id}
              type="button"
              className={`qv-chip ${item.id === expId ? 'is-active' : ''}`}
              aria-pressed={item.id === expId}
              onClick={() => selectExperiment(item)}
            >
              {item.title}
            </button>
          ))}
        </div>
      </div>

      {currentExp !== null ? (
        <div className="qv-panel-section">
          <div className="qv-section-title">参数</div>
          {currentExp.parameters.map((param) => {
            const choices = staticMode ? param.static_values : param.live_choices
            const current = values[param.id] ?? param.default
            return (
              <div key={param.id} className="qv-param-block">
                <span className="qv-param-label">
                  {param.label}
                  {param.unit ? ` (${param.unit})` : ''}
                </span>
                <div className="qv-chip-row">
                  {choices.map((choice) => {
                    const active = formatParamValue(choice) === formatParamValue(current)
                    return (
                      <button
                        key={String(choice)}
                        type="button"
                        className={`qv-chip ${active ? 'is-active' : ''}`}
                        aria-pressed={active}
                        onClick={() => setValues((prev) => ({ ...prev, [param.id]: choice }))}
                      >
                        {formatParamValue(choice)}
                      </button>
                    )
                  })}
                </div>
              </div>
            )
          })}
        </div>
      ) : null}

      <div className="qv-panel-section">
        <div className="qv-section-title">显示量</div>
        <div className="qv-chip-row">
          <button
            type="button"
            className={`qv-chip ${plotMode === 'density' ? 'is-active' : ''}`}
            aria-pressed={plotMode === 'density'}
            onClick={() => setPlotMode('density')}
          >
            径向概率密度 |u(r)|²
          </button>
          <button
            type="button"
            className={`qv-chip ${plotMode === 'wavefunction' ? 'is-active' : ''}`}
            aria-pressed={plotMode === 'wavefunction'}
            onClick={() => setPlotMode('wavefunction')}
          >
            约化波函数 u(r)
          </button>
        </div>
      </div>
    </aside>
  )

  const inspector = shell.detailOpen ? (
    <aside id="science-inspector" className="qv-inspector qv-glass" data-chrome="" aria-label="径向科学详情">
      <div className="qv-inspector-head">
        <strong>{payload?.title ?? '径向科学详情'}</strong>
        <button type="button" onClick={shell.onCloseDetail} aria-label="关闭科学详情">
          关闭
        </button>
      </div>
      {payload !== null ? (
        <div className="qv-inspector-body">
          <p className="qv-muted">
            映射：{payload.mapping} · N={payload.points} · r_max={payload.r_max_bohr} bohr · 束缚态 {payload.bound_count} 个
          </p>
          {payload.warnings.map((w) => (
            <div key={w.id} className="qv-warning" role="status">
              {w.text}
            </div>
          ))}
          <div className="qv-section-title">本征能级</div>
          <div className="qv-chip-row">
            {payload.levels.map((lvl) => (
              <button
                key={lvl.k}
                type="button"
                className={`qv-chip ${lvl.k === selectedLevel ? 'is-active' : ''}`}
                aria-pressed={lvl.k === selectedLevel}
                onClick={() => setSelectedLevel(lvl.k)}
              >
                {lvl.label}: {lvl.energy_hartree.toFixed(5)} Ha ({lvl.classification === 'bound' ? '束缚' : '箱态'})
              </button>
            ))}
          </div>
          {activeLevel !== null ? (
            <dl className="qv-kv">
              <dt>径向节点数</dt>
              <dd>{activeLevel.node_count}</dd>
              <dt>⟨r⟩ / ⟨r²⟩</dt>
              <dd>
                {activeLevel.mean_r_bohr.toFixed(4)} bohr / {activeLevel.mean_r2_bohr2.toFixed(4)} bohr²
              </dd>
              <dt>能量误差 ({activeLevel.reference_kind})</dt>
              <dd>
                {activeLevel.energy_error_hartree !== null ? activeLevel.energy_error_hartree.toExponential(2) : '—'} Ha
              </dd>
              {activeLevel.kato_cusp_ratio !== null ? (
                <>
                  <dt>Kato 尖点 R′(0)/R(0)</dt>
                  <dd>
                    {activeLevel.kato_cusp_ratio.toFixed(5)}
                    {activeLevel.kato_cusp_error !== null
                      ? ` (误差 ${activeLevel.kato_cusp_error.toExponential(2)})`
                      : ''}
                  </dd>
                </>
              ) : null}
              <dt>观测收敛阶 / 盒长误差</dt>
              <dd>
                {payload.observed_order !== null ? payload.observed_order.toFixed(2) : '—'} /{' '}
                {payload.box_error_hartree.toExponential(2)} Ha
              </dd>
            </dl>
          ) : null}
        </div>
      ) : null}
    </aside>
  ) : null

  return (
    <>
      <div className="qv-stage" data-testid="radial-stage">
        {payload !== null && activeLevel !== null ? (
          <svg
            viewBox={`0 0 ${svgWidth} ${svgHeight}`}
            className="qv-radial-svg"
            role="img"
            aria-label={`${payload.title} ${activeLevel.label} 径向分布图`}
            style={{ width: '100%', height: '100%', maxWidth: '920px', maxHeight: '78vh', margin: 'auto', display: 'block' }}
          >
            <rect x={pad} y={pad} width={svgWidth - 2 * pad} height={svgHeight - 2 * pad} fill="#14161a" stroke="#2f3542" />
            <polyline fill="none" stroke="#64748b" strokeDasharray="5 4" strokeWidth={1.5} points={vPath} />
            <polyline fill="none" stroke="#46fafa" strokeWidth={2.4} points={curvePath} />
            <text x={pad + 8} y={pad + 20} fill="#e2e8f0" fontSize={14}>
              {activeLevel.label} · E = {activeLevel.energy_hartree.toFixed(6)} Ha · 节点 = {activeLevel.node_count}
            </text>
            <text x={svgWidth - pad} y={svgHeight - 14} textAnchor="end" fill="#94a3b8" fontSize={12}>
              r ∈ [0, {rWindow.toFixed(1)}] bohr（虚线 V_eff(r)）
            </text>
          </svg>
        ) : null}
      </div>
      <ShellOverlay
        shell={shell}
        status={status}
        controls={controls}
        inspector={inspector}
        timePill={null}
        legend={null}
        loading={loading && payload === null}
        loadingDetail="径向方程求解 · Kato 尖点与收敛校验"
      />
    </>
  )
}
