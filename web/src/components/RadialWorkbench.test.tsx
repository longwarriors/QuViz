/** @vitest-environment jsdom */
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { act, createElement, createRef } from 'react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { resetTransport, setTransport } from '../api/transport'
import type { RadialExperiment, RadialStationaryPayload } from '../api/types'
import { mount } from '../test/mount'
import { RadialWorkbench } from './RadialWorkbench'
import type { ShellProps } from './ShellOverlay'

const RADIAL_CAT = JSON.parse(
  readFileSync(resolve(process.cwd(), '../tests/fixtures/visual/catalog-radial.json'), 'utf-8'),
) as RadialExperiment[]

const SAMPLE_PAYLOAD: RadialStationaryPayload = {
  experiment: 'coulomb',
  title: '裸库仑势与氢样径向态',
  parameters: [
    { id: 'z', value: 1 },
    { id: 'ell', value: 0 },
    { id: 'rmax', value: 60 },
    { id: 'points', value: 400 },
  ],
  units: {
    length: 'bohr',
    energy: 'hartree',
    reduced_wavefunction: 'bohr^-1/2',
    radial_density: 'bohr^-1',
    particle: 'electron',
  },
  mapping: 'exponential',
  r_max_bohr: 60,
  points: 400,
  ell: 0,
  r_bohr: [0.05, 0.5, 1.5, 4.0, 10.0],
  potential_hartree: [-20, -2, -0.67, -0.25, -0.1],
  effective_potential_hartree: [-20, -2, -0.67, -0.25, -0.1],
  levels: [
    {
      k: 0,
      n_effective: 1,
      ell: 0,
      label: '1s',
      energy_hartree: -0.5,
      reference_energy_hartree: -0.5,
      reference_kind: '解析解',
      energy_error_hartree: 1e-5,
      classification: 'bound',
      node_count: 0,
      kato_cusp_ratio: -1.0,
      kato_cusp_error: 2e-4,
      mean_r_bohr: 1.5,
      mean_r2_bohr2: 3.0,
      u_values: [0.1, 0.5, 0.7, 0.2, 0.01],
      radial_density: [0.01, 0.25, 0.49, 0.04, 0.0001],
    },
    {
      k: 1,
      n_effective: 2,
      ell: 0,
      label: '2s',
      energy_hartree: -0.125,
      reference_energy_hartree: -0.125,
      reference_kind: '解析解',
      energy_error_hartree: 2e-5,
      classification: 'box',
      node_count: 1,
      kato_cusp_ratio: null,
      kato_cusp_error: null,
      mean_r_bohr: 6.0,
      mean_r2_bohr2: 42.0,
      u_values: [0.05, 0.3, -0.2, -0.4, -0.1],
      radial_density: [0.0025, 0.09, 0.04, 0.16, 0.01],
    },
  ],
  convergence: [
    { points: 200, energy_hartree: -0.5001, error_hartree: 1e-4, observed_order: null },
    { points: 400, energy_hartree: -0.50002, error_hartree: 2e-5, observed_order: null },
    { points: 800, energy_hartree: -0.500005, error_hartree: 5e-6, observed_order: 2.0 },
  ],
  richardson_energy_hartree: -0.5,
  observed_order: 2.0,
  box_error_hartree: 1e-9,
  orthonormality_error: 1e-15,
  bound_count: 1,
  warnings: [{ id: 'unbound_state', text: '仅前 1 个能级为束缚态。' }],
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
  })
}

afterEach(() => {
  resetTransport()
  window.location.hash = ''
  delete (globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT
})

describe('RadialWorkbench', () => {
  it('loads catalog and stationary payload, switches modes, parameters, levels, and experiments', async () => {
    window.location.hash = '#mode=radial&exp=yukawa&mu=0.05'
    setTransport({
      async request(route) {
        if (route === '/api/radial/catalog') {
          return new Response(JSON.stringify(RADIAL_CAT), { status: 200 })
        }
        return new Response(JSON.stringify(SAMPLE_PAYLOAD), { status: 200 })
      },
    })

    const mounted = await mount(createElement(RadialWorkbench, { shell: makeShell({ compact: true }) }))
    await flush()

    expect(mounted.container.querySelector('[data-testid="radial-stage"] svg')).not.toBeNull()
    expect(mounted.container.textContent).toContain('Kato 尖点')
    expect(mounted.container.textContent).toContain('仅前 1 个能级为束缚态')

    // Switch plot mode to u(r) and back to |u(r)|^2
    const wfBtn = [...mounted.container.querySelectorAll('button')].find((b) =>
      b.textContent?.includes('约化波函数'),
    )
    const densBtn = [...mounted.container.querySelectorAll('button')].find((b) =>
      b.textContent?.includes('径向概率密度'),
    )
    expect(wfBtn).toBeDefined()
    act(() => {
      wfBtn?.click()
    })
    act(() => {
      densBtn?.click()
    })

    // Select level 2s (which has null kato_cusp_ratio and 'box' classification)
    const lvl2Btn = [...mounted.container.querySelectorAll('button')].find((b) =>
      b.textContent?.includes('2s:'),
    )
    act(() => {
      lvl2Btn?.click()
    })
    expect(mounted.container.textContent).toContain('2s · E = -0.125000')

    // Switch experiment to coulomb and click a parameter value
    const coulombBtn = [...mounted.container.querySelectorAll('button')].find((b) =>
      b.textContent?.includes('裸库仑势'),
    )
    act(() => {
      coulombBtn?.click()
    })
    await flush()

    const z2Btn = [...mounted.container.querySelectorAll('button')].find((b) => b.textContent === '2')
    act(() => {
      z2Btn?.click()
    })
    await flush()
    await mounted.unmount()
  })

  it('surfaces catalog and payload errors cleanly', async () => {
    setTransport({
      async request() {
        return new Response(JSON.stringify({ detail: '目录失败' }), { status: 500 })
      },
    })
    const m1 = await mount(createElement(RadialWorkbench, { shell: makeShell({ detailOpen: false }) }))
    await flush()
    expect(m1.container.textContent).toContain('目录失败')
    await m1.unmount()

    setTransport({
      async request(route) {
        if (route === '/api/radial/catalog') {
          return new Response(JSON.stringify(RADIAL_CAT), { status: 200 })
        }
        return new Response(JSON.stringify({ detail: '径向越界' }), { status: 422 })
      },
    })
    const m2 = await mount(createElement(RadialWorkbench, { shell: makeShell() }))
    await flush()
    expect(m2.container.textContent).toContain('径向越界')
    await m2.unmount()
  })
})
