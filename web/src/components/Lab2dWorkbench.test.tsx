/** @vitest-environment jsdom */
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { act, createElement, createRef } from 'react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { resetTransport, setTransport } from '../api/transport'
import type {
  TwoDEvolutionPayload,
  TwoDExperiment,
  TwoDStationaryPayload,
} from '../api/types'
import { mount } from '../test/mount'
import { Lab2dWorkbench } from './Lab2dWorkbench'
import type { ShellProps } from './ShellOverlay'

const TWO_D_CAT = JSON.parse(
  readFileSync(resolve(process.cwd(), '../tests/fixtures/visual/catalog-two-d.json'), 'utf-8'),
) as TwoDExperiment[]

const GOLDEN_BIN = (() => {
  const b = readFileSync(resolve(process.cwd(), '../tests/fixtures/qv2d_golden.bin'))
  return b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength) as ArrayBuffer
})()

const STATIONARY_PAYLOAD: TwoDStationaryPayload = {
  experiment: 'harmonic-oscillator',
  title: '二维谐振子与简并对称基',
  parameters: [
    { id: 'ratio', value: 1 },
    { id: 'basis', value: 'angular-momentum' },
    { id: 'grid', value: 48 },
  ],
  units: { length: 'bohr', energy: 'hartree', time: 'hbar/hartree', density: 'bohr^-2', particle: 'electron' },
  symmetry_basis: 'angular_momentum',
  grid: {
    x_min_bohr: -6,
    x_max_bohr: 6,
    y_min_bohr: -6,
    y_max_bohr: 6,
    nx: 2,
    ny: 3,
    dx_bohr: 0.25,
    dy_bohr: 0.25,
    cap_width_bohr: null,
    current_nx: 2,
    current_ny: 2,
  },
  states: [
    { index: 0, energy_hartree: 1.0, reference_energy_hartree: 1.0, label: 'm = +0', lz_expectation: 0, parity_x: null, parity_y: null },
    { index: 1, energy_hartree: 2.0, reference_energy_hartree: 2.0, label: 'm = -1', lz_expectation: -1, parity_x: null, parity_y: null },
  ],
  orthonormality_error: 1e-15,
  field_request: '/api/two-d/field?exp=harmonic-oscillator',
  warnings: [],
}

const DOUBLE_SLIT_PAYLOAD: TwoDEvolutionPayload = {
  experiment: 'double-slit',
  title: '二维双缝干涉与复吸收边界',
  parameters: [
    { id: 'sep', value: 4 },
    { id: 'k', value: 3.5 },
    { id: 'cap', value: 'on' },
    { id: 'grid', value: 128 },
  ],
  units: { length: 'bohr', energy: 'hartree', time: 'hbar/hartree', density: 'bohr^-2', particle: 'electron' },
  grid: {
    x_min_bohr: -20,
    x_max_bohr: 20,
    y_min_bohr: -16,
    y_max_bohr: 16,
    nx: 2,
    ny: 3,
    dx_bohr: 0.3125,
    dy_bohr: 0.25,
    cap_width_bohr: 4,
    current_nx: 2,
    current_ny: 2,
  },
  overlay: {
    kind: 'double-slit',
    wall_x_bohr: 0,
    wall_thickness_bohr: 0.8,
    slit_centers_y_bohr: [-2, 2],
    slit_half_width_bohr: 0.65,
    screen_x_bohr: 11,
    disk_center_xy_bohr: null,
    disk_radius_bohr: null,
  },
  dt_au: 0.025,
  steps: 300,
  times_au: [0, 3.75],
  norm_series: [1, 0.6],
  absorbed_series: [0, 0.4],
  mean_x_bohr: [-8, 2],
  mean_y_bohr: [0, 0],
  sigma_x_bohr: [1.6, 2.2],
  sigma_y_bohr: [3.0, 3.4],
  max_balance_error: 1e-14,
  energy0_hartree: 6.2,
  energy_drift: 1e-6,
  backflow_ratio: 1e-4,
  screen: {
    screen_x_bohr: 11,
    y_bohr: [-4, 0, 4],
    double_slit_flux: [0.05, 0.25, 0.05],
    single_slit_sum_flux: [0.1, 0.14, 0.1],
    interference_contrast: 0.62,
    fringe_spacing_bohr: 4.9,
    fraunhofer_spacing_bohr: 4.94,
    visibility: 0.91,
  },
  field_request: '/api/two-d/field?exp=double-slit',
  warnings: [{ id: 'cap_disabled', text: '测试告警' }],
}

const BARRIER_PAYLOAD: TwoDEvolutionPayload = {
  ...DOUBLE_SLIT_PAYLOAD,
  experiment: 'barrier-scattering',
  title: '二维圆盘势垒散射与绕射',
  overlay: {
    kind: 'disk-barrier',
    wall_x_bohr: null,
    wall_thickness_bohr: null,
    slit_centers_y_bohr: null,
    slit_half_width_bohr: null,
    screen_x_bohr: 8,
    disk_center_xy_bohr: [0, 0],
    disk_radius_bohr: 2,
  },
  energy_drift: null,
  screen: null,
  warnings: [],
}

function makeShell(patch: Partial<ShellProps> = {}): ShellProps {
  return {
    embed: false,
    compact: false,
    mobile: false,
    controlsOpen: true,
    onControlsChange: vi.fn(),
    detailOpen: true,
    onOpenDetail: vi.fn(),
    onCloseDetail: vi.fn(),
    detailOpenerRef: createRef<HTMLButtonElement>(),
    guideOpen: false,
    onOpenGuide: vi.fn(),
    onCloseGuide: vi.fn(),
    switcher: createElement('div', { 'data-testid': 'switcher' }),
    ...patch,
  }
}

async function flush(): Promise<void> {
  const scope = globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }
  scope.IS_REACT_ACT_ENVIRONMENT = true
  await act(async () => {
    await Promise.resolve()
    await Promise.resolve()
    await Promise.resolve()
  })
}

afterEach(() => {
  vi.useRealTimers()
  vi.restoreAllMocks()
  resetTransport()
  window.location.hash = ''
  delete (globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT
})

describe('Lab2dWorkbench', () => {
  it('renders stationary, double-slit, and disk-barrier experiments with canvas, overlays, and playback', async () => {
    const putImageData = vi.fn()
    vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue({
      createImageData: (w: number, h: number) => ({ data: new Uint8ClampedArray(w * h * 4) }),
      putImageData,
    } as unknown as CanvasRenderingContext2D)

    window.location.hash = '#mode=lab2d&exp=double-slit&cap=on'
    setTransport({
      async request(route, query) {
        if (route === '/api/two-d/catalog') {
          return new Response(JSON.stringify(TWO_D_CAT), { status: 200 })
        }
        if (route === '/api/two-d/stationary') {
          return new Response(JSON.stringify(STATIONARY_PAYLOAD), { status: 200 })
        }
        if (route === '/api/two-d/evolution') {
          const payload = query?.get('exp') === 'barrier-scattering' ? BARRIER_PAYLOAD : DOUBLE_SLIT_PAYLOAD
          return new Response(JSON.stringify(payload), { status: 200 })
        }
        return new Response(GOLDEN_BIN, {
          status: 200,
          headers: { 'X-QuViz-Format': 'QV2D/1' },
        })
      },
    })

    const mounted = await mount(createElement(Lab2dWorkbench, { shell: makeShell({ compact: true }) }))
    await flush()

    expect(putImageData).toHaveBeenCalled()
    expect(mounted.container.textContent).toContain('探测屏积分通量')
    expect(mounted.container.textContent).toContain('0.910')

    // Toggle color mode (density -> phase) & current arrows, scrub frame, start & pause playback
    const densityBtn = [...mounted.container.querySelectorAll('button')].find((b) =>
      b.textContent?.includes('纯概率密度'),
    )
    const phaseBtn = [...mounted.container.querySelectorAll('button')].find((b) =>
      b.textContent?.includes('相位 + 密度'),
    )
    const curBtn = [...mounted.container.querySelectorAll('button')].find((b) =>
      b.textContent?.includes('概率流箭头'),
    )
    act(() => {
      densityBtn?.click()
      phaseBtn?.click()
      curBtn?.click()
      curBtn?.click()
    })

    const playBtn = [...mounted.container.querySelectorAll('button')].find((b) => b.textContent === '播放')
    vi.useFakeTimers()
    act(() => {
      playBtn?.click()
    })
    act(() => {
      vi.advanceTimersByTime(100)
    })
    act(() => {
      playBtn?.click()
    })
    vi.useRealTimers()

    const range = mounted.container.querySelector('input[type="range"]') as HTMLInputElement | null
    expect(range).not.toBeNull()
    act(() => {
      if (range) {
        const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value')?.set
        setter?.call(range, '0')
        range.dispatchEvent(new Event('change', { bubbles: true }))
        range.dispatchEvent(new Event('input', { bubbles: true }))
      }
    })

    // Switch to disk-barrier experiment
    const barrierBtn = [...mounted.container.querySelectorAll('button')].find((b) =>
      b.textContent?.includes('圆盘势垒'),
    )
    act(() => {
      barrierBtn?.click()
    })
    await flush()
    expect(mounted.container.querySelector('ellipse')).not.toBeNull()

    // Switch to stationary harmonic-oscillator and pick state #1
    const hoBtn = [...mounted.container.querySelectorAll('button')].find((b) =>
      b.textContent?.includes('二维谐振子'),
    )
    act(() => {
      hoBtn?.click()
    })
    await flush()
    const st1 = [...mounted.container.querySelectorAll('button')].find((b) => b.textContent?.includes('#1'))
    act(() => {
      st1?.click()
    })

    // Click a parameter button
    const parityBtn = [...mounted.container.querySelectorAll('button')].find((b) => b.textContent === 'parity')
    act(() => {
      parityBtn?.click()
    })
    await flush()

    await mounted.unmount()
  })

  it('surfaces catalog and payload errors cleanly', async () => {
    setTransport({
      async request() {
        return new Response(JSON.stringify({ detail: '二维目录挂了' }), { status: 500 })
      },
    })
    const m1 = await mount(createElement(Lab2dWorkbench, { shell: makeShell({ detailOpen: false }) }))
    await flush()
    expect(m1.container.textContent).toContain('二维目录挂了')
    await m1.unmount()

    setTransport({
      async request(route) {
        if (route === '/api/two-d/catalog') {
          return new Response(JSON.stringify(TWO_D_CAT), { status: 200 })
        }
        return new Response(JSON.stringify({ detail: '二维超限' }), { status: 422 })
      },
    })
    const m2 = await mount(createElement(Lab2dWorkbench, { shell: makeShell() }))
    await flush()
    expect(m2.container.textContent).toContain('二维超限')
    await m2.unmount()
  })

  it('handles cap-off double-slit without single-slit curve and missing 2d canvas context', async () => {
    vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue(null)
    const capOffPayload: TwoDEvolutionPayload = {
      ...DOUBLE_SLIT_PAYLOAD,
      grid: { ...DOUBLE_SLIT_PAYLOAD.grid, cap_width_bohr: null },
      screen: {
        screen_x_bohr: 11,
        y_bohr: [-4, 0, 4],
        double_slit_flux: [0.05, 0.25, 0.05],
        single_slit_sum_flux: null,
        interference_contrast: null,
        fringe_spacing_bohr: null,
        fraunhofer_spacing_bohr: null,
        visibility: null,
      },
    }
    setTransport({
      async request(route) {
        if (route === '/api/two-d/catalog') {
          return new Response(JSON.stringify(TWO_D_CAT), { status: 200 })
        }
        if (route === '/api/two-d/evolution') {
          return new Response(JSON.stringify(capOffPayload), { status: 200 })
        }
        return new Response(GOLDEN_BIN, {
          status: 200,
          headers: { 'X-QuViz-Format': 'QV2D/1' },
        })
      },
    })
    window.location.hash = '#mode=lab2d&exp=double-slit&cap=off'
    const mounted = await mount(createElement(Lab2dWorkbench, { shell: makeShell() }))
    await flush()
    expect(mounted.container.textContent).toContain('无 CAP')
    expect(mounted.container.textContent).toContain('可见度 V=—')
    await mounted.unmount()
  })
})
