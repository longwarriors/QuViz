import { useEffect, useMemo, useRef, useState } from 'react'

import { staticCatalogSpec } from '../api/capability'
import {
  defaultParamMap,
  fetchTwoDCatalog,
  fetchTwoDEvolution,
  fetchTwoDField,
  fetchTwoDStationary,
  formatParamValue,
  type ParamMap,
} from '../api/m3Client'
import { renderField2DToRgba, type Field2DColorMode } from '../api/qv2d'
import type {
  Field2DData,
  SceneStatus,
  TwoDEvolutionPayload,
  TwoDExperiment,
  TwoDStationaryPayload,
} from '../api/types'
import { ShellOverlay, type ShellProps } from './ShellOverlay'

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

/**
 * Two-dimensional quantum laboratory (`/api/two-d/*`):
 * HTML5 Canvas ImageData heatmap (density / phase wheel) + synchronized SVG overlay
 * (slits, circular barrier, CAP boundary, coarse probability current arrows) +
 * double-slit time-integrated detector screen comparison. Zero WebGL required.
 */
export function Lab2dWorkbench({ shell }: { shell: ShellProps }) {
  const [catalog, setCatalog] = useState<TwoDExperiment[] | null>(null)
  const [catalogError, setCatalogError] = useState<string | null>(null)
  const [expId, setExpId] = useState<string | null>(null)
  const [values, setValues] = useState<ParamMap>({})
  const [stationary, setStationary] = useState<TwoDStationaryPayload | null>(null)
  const [evolution, setEvolution] = useState<TwoDEvolutionPayload | null>(null)
  const [field, setField] = useState<Field2DData | null>(null)
  const [frameIndex, setFrameIndex] = useState(0)
  const [playing, setPlaying] = useState(false)
  const [colorMode, setColorMode] = useState<Field2DColorMode>('phase')
  const [showCurrent, setShowCurrent] = useState(true)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const canvasRef = useRef<HTMLCanvasElement | null>(null)
  const staticMode = staticCatalogSpec() !== null

  useEffect(() => {
    const controller = new AbortController()
    setLoading(true)
    fetchTwoDCatalog(controller.signal)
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
    setPlaying(false)
    const metaPromise =
      currentExp.kind === 'stationary'
        ? fetchTwoDStationary(currentExp, values, controller.signal)
        : fetchTwoDEvolution(currentExp, values, controller.signal)
    Promise.all([metaPromise, fetchTwoDField(currentExp, values, controller.signal)])
      .then(([meta, fieldData]) => {
        if (controller.signal.aborted) return
        if (currentExp.kind === 'stationary') {
          setStationary(meta as TwoDStationaryPayload)
          setEvolution(null)
          setFrameIndex(0)
        } else {
          setEvolution(meta as TwoDEvolutionPayload)
          setStationary(null)
          setFrameIndex(Math.min(Math.floor(fieldData.frames * 0.65), fieldData.frames - 1))
        }
        setField(fieldData)
        setLoading(false)
      })
      .catch((err: unknown) => {
        if (controller.signal.aborted) return
        setError(err instanceof Error ? err.message : String(err))
        setLoading(false)
      })
    return () => controller.abort()
  }, [currentExp, values])

  useEffect(() => {
    if (!playing || field === null || evolution === null) return undefined
    const timer = window.setInterval(() => {
      setFrameIndex((prev) => (prev + 1) % field.frames)
    }, 90)
    return () => window.clearInterval(timer)
  }, [playing, field, evolution])

  useEffect(() => {
    const canvas = canvasRef.current
    if (canvas === null || field === null) return
    canvas.width = field.nx
    canvas.height = field.ny
    const ctx = canvas.getContext('2d')
    if (ctx === null) return
    const rgba = renderField2DToRgba(field, frameIndex, colorMode)
    const image = ctx.createImageData(field.nx, field.ny)
    image.data.set(rgba)
    ctx.putImageData(image, 0, 0)
  }, [field, frameIndex, colorMode])

  const selectExperiment = (next: TwoDExperiment): void => {
    setExpId(next.id)
    setValues(defaultParamMap(next.parameters))
    setFrameIndex(0)
    setPlaying(false)
  }

  const activeMeta = stationary ?? evolution
  const grid = activeMeta?.grid ?? null

  const status: SceneStatus =
    catalogError !== null
      ? { loading: false, error: `二维目录加载失败：${catalogError}` }
      : error !== null
        ? { loading: false, error }
        : { loading }

  // Map physical (x, y) in grid bounds into normalized 0..100 SVG overlay coords.
  const toSvgX = (x: number): number =>
    grid === null ? 50 : ((x - grid.x_min_bohr) / (grid.x_max_bohr - grid.x_min_bohr)) * 100
  const toSvgY = (y: number): number =>
    grid === null ? 50 : (1 - (y - grid.y_min_bohr) / (grid.y_max_bohr - grid.y_min_bohr)) * 100

  const currentArrows = useMemo(() => {
    if (!showCurrent || field === null || field.currentNx === 0 || field.currentNy === 0) return []
    const frame = field.frameData[Math.min(frameIndex, field.frames - 1)]
    let maxMag = 0
    for (let i = 0; i < frame.currentX.length; i += 1) {
      const m = Math.hypot(frame.currentX[i], frame.currentY[i])
      if (m > maxMag) maxMag = m
    }
    if (maxMag <= 1e-12) return []
    const arrows: { key: string; x1: number; y1: number; x2: number; y2: number }[] = []
    for (let ix = 0; ix < field.currentNx; ix += 1) {
      for (let iy = 0; iy < field.currentNy; iy += 1) {
        const idx = ix * field.currentNy + iy
        const jx = frame.currentX[idx]
        const jy = frame.currentY[idx]
        const mag = Math.hypot(jx, jy)
        if (mag < 0.08 * maxMag) continue
        const x1 = ((ix + 0.5) / field.currentNx) * 100
        const y1 = (1 - (iy + 0.5) / field.currentNy) * 100
        const scale = 3.6 / maxMag
        arrows.push({ key: `${ix}-${iy}`, x1, y1, x2: x1 + jx * scale, y2: y1 - jy * scale })
      }
    }
    return arrows
  }, [showCurrent, field, frameIndex])

  const screenChart = useMemo(() => {
    const scr = evolution?.screen
    if (!scr || scr.y_bohr.length < 2) return null
    const maxF = Math.max(
      1e-9,
      ...scr.double_slit_flux,
      ...(scr.single_slit_sum_flux ?? []),
    )
    const n = scr.y_bohr.length
    const toPts = (vals: readonly number[]): string =>
      vals
        .map((v, i) => {
          const x = (i / (n - 1)) * 240
          const y = 100 - (Math.max(0, v) / maxF) * 90
          return `${x.toFixed(1)},${y.toFixed(1)}`
        })
        .join(' ')
    return {
      doublePts: toPts(scr.double_slit_flux),
      singlePts: scr.single_slit_sum_flux ? toPts(scr.single_slit_sum_flux) : null,
      scr,
    }
  }, [evolution])

  const controls = (
    <aside className="qv-panel qv-glass" data-chrome="" aria-label="二维实验控制">
      {shell.compact ? shell.switcher : null}
      <div className="qv-panel-section">
        <div className="qv-section-title">二维波动力学实验</div>
        <div className="qv-chip-row" role="group" aria-label="二维实验选择">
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
        <div className="qv-section-title">场渲染</div>
        <div className="qv-chip-row">
          <button
            type="button"
            className={`qv-chip ${colorMode === 'phase' ? 'is-active' : ''}`}
            aria-pressed={colorMode === 'phase'}
            onClick={() => setColorMode('phase')}
          >
            相位 + 密度
          </button>
          <button
            type="button"
            className={`qv-chip ${colorMode === 'density' ? 'is-active' : ''}`}
            aria-pressed={colorMode === 'density'}
            onClick={() => setColorMode('density')}
          >
            纯概率密度
          </button>
          <button
            type="button"
            className={`qv-chip ${showCurrent ? 'is-active' : ''}`}
            aria-pressed={showCurrent}
            onClick={() => setShowCurrent((prev) => !prev)}
          >
            概率流箭头
          </button>
        </div>
      </div>
    </aside>
  )

  const inspector = shell.detailOpen ? (
    <aside id="science-inspector" className="qv-inspector qv-glass" data-chrome="" aria-label="二维科学详情">
      <div className="qv-inspector-head">
        <strong>{activeMeta?.title ?? '二维科学详情'}</strong>
        <button type="button" onClick={shell.onCloseDetail} aria-label="关闭科学详情">
          关闭
        </button>
      </div>
      {activeMeta !== null ? (
        <div className="qv-inspector-body">
          <p className="qv-muted">
            网格：{activeMeta.grid.nx}×{activeMeta.grid.ny} · Δx={activeMeta.grid.dx_bohr.toFixed(3)} bohr
            {activeMeta.grid.cap_width_bohr !== null ? ` · CAP ${activeMeta.grid.cap_width_bohr} bohr` : ' · 无 CAP'}
          </p>
          {activeMeta.warnings.map((w) => (
            <div key={w.id} className="qv-warning" role="status">
              {w.text}
            </div>
          ))}

          {stationary !== null ? (
            <>
              <div className="qv-section-title">本征态（{stationary.symmetry_basis}）</div>
              <div className="qv-chip-row">
                {stationary.states.map((st) => (
                  <button
                    key={st.index}
                    type="button"
                    className={`qv-chip ${st.index === frameIndex ? 'is-active' : ''}`}
                    aria-pressed={st.index === frameIndex}
                    onClick={() => setFrameIndex(st.index)}
                  >
                    #{st.index} {st.label} · E={st.energy_hartree.toFixed(4)} Ha (⟨Lz⟩={st.lz_expectation.toFixed(2)})
                  </button>
                ))}
              </div>
            </>
          ) : null}

          {evolution !== null ? (
            <dl className="qv-kv">
              <dt>当前时刻 / 帧</dt>
              <dd>
                t = {evolution.times_au[Math.min(frameIndex, evolution.times_au.length - 1)].toFixed(3)} a.u. (
                {frameIndex + 1}/{evolution.times_au.length})
              </dd>
              <dt>内域范数 / 已吸收</dt>
              <dd>
                {evolution.norm_series[Math.min(frameIndex, evolution.norm_series.length - 1)].toFixed(4)} /{' '}
                {evolution.absorbed_series[Math.min(frameIndex, evolution.absorbed_series.length - 1)].toFixed(4)}
              </dd>
              <dt>最大吸收平衡残差</dt>
              <dd>{evolution.max_balance_error.toExponential(2)}</dd>
              <dt>出射监测面回流比</dt>
              <dd>{evolution.backflow_ratio.toExponential(2)}</dd>
              {evolution.energy_drift !== null ? (
                <>
                  <dt>能量相对漂移</dt>
                  <dd>{evolution.energy_drift.toExponential(2)}</dd>
                </>
              ) : null}
            </dl>
          ) : null}

          {screenChart !== null ? (
            <div className="qv-screen-box">
              <div className="qv-section-title">探测屏积分通量 Φ(y)（青：双缝 / 灰虚：单缝经典和）</div>
              <svg viewBox="0 0 240 105" style={{ width: '100%', height: '110px', background: '#12151a' }}>
                {screenChart.singlePts !== null ? (
                  <polyline fill="none" stroke="#94a3b8" strokeDasharray="4 3" strokeWidth={1.3} points={screenChart.singlePts} />
                ) : null}
                <polyline fill="none" stroke="#46fafa" strokeWidth={2} points={screenChart.doublePts} />
              </svg>
              <p className="qv-muted">
                可见度 V={screenChart.scr.visibility?.toFixed(3) ?? '—'} · 干涉对比度=
                {screenChart.scr.interference_contrast?.toFixed(3) ?? '—'} · 条纹间距=
                {screenChart.scr.fringe_spacing_bohr?.toFixed(2) ?? '—'} vs Fraunhofer{' '}
                {screenChart.scr.fraunhofer_spacing_bohr?.toFixed(2) ?? '—'} bohr
              </p>
            </div>
          ) : null}
        </div>
      ) : null}
    </aside>
  ) : null

  const timePill =
    evolution !== null && field !== null ? (
      <div className="qv-time-pill qv-glass" data-chrome="">
        <button type="button" onClick={() => setPlaying((p) => !p)}>
          {playing ? '暂停' : '播放'}
        </button>
        <input
          type="range"
          aria-label="二维演化帧"
          min={0}
          max={field.frames - 1}
          value={frameIndex}
          onChange={(e) => {
            setPlaying(false)
            setFrameIndex(Number(e.target.value))
          }}
        />
        <span>t = {evolution.times_au[Math.min(frameIndex, evolution.times_au.length - 1)].toFixed(2)}</span>
      </div>
    ) : null

  return (
    <>
      <div className="qv-stage" data-testid="lab2d-stage" style={{ display: 'grid', placeItems: 'center' }}>
        {field !== null && grid !== null ? (
          <div style={{ position: 'relative', width: 'min(74vh, 74vw)', aspectRatio: `${grid.x_max_bohr - grid.x_min_bohr} / ${grid.y_max_bohr - grid.y_min_bohr}` }}>
            <canvas
              ref={canvasRef}
              aria-label={`${activeMeta?.title ?? '二维场'} 概率密度热图`}
              style={{ width: '100%', height: '100%', display: 'block', imageRendering: 'pixelated', borderRadius: '6px' }}
            />
            <svg
              viewBox="0 0 100 100"
              preserveAspectRatio="none"
              aria-hidden="true"
              style={{ position: 'absolute', inset: 0, width: '100%', height: '100%', pointerEvents: 'none' }}
            >
              {grid.cap_width_bohr !== null ? (
                <rect
                  x={toSvgX(grid.x_min_bohr + grid.cap_width_bohr)}
                  y={toSvgY(grid.y_max_bohr - grid.cap_width_bohr)}
                  width={
                    toSvgX(grid.x_max_bohr - grid.cap_width_bohr) -
                    toSvgX(grid.x_min_bohr + grid.cap_width_bohr)
                  }
                  height={
                    toSvgY(grid.y_min_bohr + grid.cap_width_bohr) -
                    toSvgY(grid.y_max_bohr - grid.cap_width_bohr)
                  }
                  fill="none"
                  stroke="rgba(248, 250, 252, 0.35)"
                  strokeDasharray="2 2"
                  strokeWidth={0.4}
                />
              ) : null}
              {evolution?.overlay.kind === 'double-slit' && evolution.overlay.wall_x_bohr !== null ? (
                <>
                  <line
                    x1={toSvgX(evolution.overlay.wall_x_bohr)}
                    x2={toSvgX(evolution.overlay.wall_x_bohr)}
                    y1={0}
                    y2={100}
                    stroke="rgba(255,255,255,0.55)"
                    strokeWidth={0.8}
                  />
                  {evolution.overlay.screen_x_bohr !== null ? (
                    <line
                      x1={toSvgX(evolution.overlay.screen_x_bohr)}
                      x2={toSvgX(evolution.overlay.screen_x_bohr)}
                      y1={0}
                      y2={100}
                      stroke="#46fafa"
                      strokeDasharray="2 1.5"
                      strokeWidth={0.5}
                    />
                  ) : null}
                </>
              ) : null}
              {evolution?.overlay.kind === 'disk-barrier' &&
              evolution.overlay.disk_center_xy_bohr !== null &&
              evolution.overlay.disk_radius_bohr !== null ? (
                <ellipse
                  cx={toSvgX(evolution.overlay.disk_center_xy_bohr[0])}
                  cy={toSvgY(evolution.overlay.disk_center_xy_bohr[1])}
                  rx={
                    (evolution.overlay.disk_radius_bohr / (grid.x_max_bohr - grid.x_min_bohr)) * 100
                  }
                  ry={
                    (evolution.overlay.disk_radius_bohr / (grid.y_max_bohr - grid.y_min_bohr)) * 100
                  }
                  fill="rgba(248, 250, 252, 0.14)"
                  stroke="rgba(248, 250, 252, 0.7)"
                  strokeWidth={0.5}
                />
              ) : null}
              {currentArrows.map((a) => (
                <line
                  key={a.key}
                  x1={a.x1}
                  y1={a.y1}
                  x2={a.x2}
                  y2={a.y2}
                  stroke="rgba(255, 255, 255, 0.72)"
                  strokeWidth={0.35}
                />
              ))}
            </svg>
          </div>
        ) : null}
      </div>
      <ShellOverlay
        shell={shell}
        status={status}
        controls={controls}
        inspector={inspector}
        timePill={timePill}
        legend={null}
        loading={loading && field === null}
        loadingDetail="二维波函数求解 · QV2D/1 解码与 Canvas 渲染"
      />
    </>
  )
}
