/**
 * Realistic 1D view models for the lab1d specs, built in code from the
 * numbers of spec §6 (no network, no Python, no payload files). Each builder
 * returns a fresh object, so a spec may mutate its copy.
 *
 * Like src/test/mount.tsx this is a helper compiled with the app, not a spec:
 * it imports nothing from vitest, and what it promises (121 frames, arrays of
 * equal length, finite numbers, the spec §6 values) is pinned by
 * src/test/lab1dFixtures.test.ts.
 */
import type {
  EvolutionModel,
  Insets,
  LevelModel,
  MetricModel,
  SeriesModel,
  StationaryModel,
} from '../components/lab1d/model'

const SIGN_CONVENTION = '自左第一个显著值（|ψ| > 1e-9·max）为正'

const range = <T>(count: number, at: (index: number) => T): T[] => Array.from({ length: count }, (_, index) => at(index))

function metric(fields: Partial<MetricModel> & Pick<MetricModel, 'id' | 'label' | 'value'>): MetricModel {
  const reference = fields.reference ?? null
  return {
    unit: null,
    reference,
    referenceKind: '无',
    error: reference === null ? null : fields.value - reference,
    threshold: null,
    state: 'info',
    scope: 'level',
    ...fields,
  }
}

function trustRow(id: string, label: string, value: number, threshold: number | null, state: MetricModel['state']): MetricModel {
  return metric({ id, label, value, threshold, state, scope: 'run' })
}

function halfWavePoints(energy: number, dx: number): MetricModel {
  return metric({ id: 'half_wave_points', label: '每半波长格点数', value: Math.PI / (dx * Math.sqrt(2 * energy)) })
}

/** `infinite-well`, width 2, Δx = 0.25: 7 interior points, 7 levels (spec §6). */
export function infiniteWellModel(): StationaryModel {
  const dx = 0.25
  const width = 2
  const x = range(9, (index) => -1 + index * dx)
  const discrete = (n: number, step: number): number => (2 / step ** 2) * Math.sin((n * Math.PI * step) / (2 * width)) ** 2
  const exact = (n: number): number => (n * n * Math.PI * Math.PI) / (2 * width * width)
  const ladder = [dx, dx / 2, dx / 4]
  const refinement = range(7, (index) => {
    const n = index + 1
    const energies = ladder.map((step) => discrete(n, step))
    const first = energies[0] - energies[1]
    const second = energies[1] - energies[2]
    return {
      level: index,
      label: `n = ${n}`,
      trueErrors: energies.map((energy) => energy - exact(n)),
      estimates: [4 * first / 3, 4 * second / 3, null],
      order: Math.log2(first / second),
    }
  })
  const levels: LevelModel[] = range(7, (index) => {
    const n = index + 1
    const energy = discrete(n, dx)
    return {
      level: index,
      label: `n = ${n}`,
      energy,
      psiReal: x.map((position) => Math.sin((n * Math.PI * (position + 1)) / width)).map((value, at) =>
        at === 0 || at === 8 ? 0 : value,
      ),
      psiImag: null,
      nodes: index,
      turningPoints: [],
      classification: 'bound',
      boxFlag: false,
      metrics: [
        metric({ id: 'energy', label: 'E', unit: 'Ha', value: energy, reference: exact(n), referenceKind: '解析解' }),
        halfWavePoints(energy, dx),
        metric({ id: 'observed_order', label: '收敛阶 p', value: refinement[index].order }),
        metric({ id: 'grid_estimate', label: '网格估计', unit: 'Ha', value: refinement[index].estimates[0]! }),
        metric({ id: 'actual_error', label: '实际误差', unit: 'Ha', value: energy - exact(n) }),
      ],
    }
  })
  return {
    kind: 'stationary',
    identity: '/api/one-d/stationary?exp=infinite-well&width=2&dx=0.25',
    title: '无限深势阱',
    x,
    potential: { x, v: x.map(() => 0), knots: null, asymptoteLabel: null },
    walls: { left: 'physical', right: 'physical' },
    headlineIds: {
      levels: ['energy', 'half_wave_points'], state: ['energy'],
      convergence: ['observed_order', 'grid_estimate', 'actual_error'],
    },
    runMetrics: [metric({ id: 'spectrum_ceiling', label: '离散谱上限', value: 2 / dx ** 2, unit: 'Ha', scope: 'run' })],
    trust: [
      trustRow('orthonormality', '正交归一', 1.1e-15, 1e-12, 'ok'),
      trustRow('nodes', '节点数 = 序号', 0, 0, 'ok'),
      trustRow('discrete_spectrum', '离散精确谱', 3.6e-15, 1e-12, 'ok'),
      trustRow('order', '收敛阶 p', 2.0, null, 'ok'),
      trustRow('resolution', '每半波长格点数', 2.3, 5, 'warn'),
    ],
    warnings: [{ id: 'resolution', text: 'Δx = 0.25 bohr 时 n ≥ 4 的能级每半波长不足 5 个格点，能量明显偏低。' }],
    deliberateDemo: { warningIds: ['resolution'], note: '第 12 章的粗网格教学点：7 个态全部低于连续值。' },
    signConvention: SIGN_CONVENTION,
    contract: [
      { label: '边界', value: 'Dirichlet（物理墙）' },
      { label: 'Δx', value: '0.25 bohr' },
      { label: 'N', value: '7' },
    ],
    levels,
    convergence: {
      dx: ladder,
      levels: refinement,
      pointSampling: null,
    },
    budget: null,
  }
}

/** Normalised Hermite function h_n (n ≤ 3), times (−1)ⁿ: the project's sign convention. */
function hermite(n: number, position: number): number {
  const ground = Math.PI ** -0.25 * Math.exp(-(position ** 2) / 2)
  const shapes = [1, Math.SQRT2 * position, (2 * position ** 2 - 1) / Math.SQRT2, (2 * position ** 3 - 3 * position) / Math.sqrt(3)]
  return (-1) ** n * shapes[n] * ground
}

/** `harmonic-oscillator`, ω = 1, box ±3, Δx = 0.4: the ch 13 "false accuracy" ledger (spec §6). */
export function oscillatorModel(): StationaryModel {
  const dx = 0.4
  const x = range(16, (index) => Number((-3 + index * dx).toFixed(10)))
  const grid = [-0.005, -0.0253, -0.0671, -0.1663]
  const box = [0.0002, 0.0042, 0.0412, 0.1638]
  const actual = [-0.0049, -0.0212, -0.0262, -0.0012302]
  const levels: LevelModel[] = range(4, (n) => {
    const energy = n + 0.5 + actual[n]
    const raw = x.map((position, at) => (at === 0 || at === 15 ? 0 : hermite(n, position)))
    const norm = Math.sqrt(dx * raw.reduce((sum, value) => sum + value * value, 0))
    const turning = Math.sqrt(2 * energy)
    const psiReal = raw.map((value) => value / norm)
    const outside = psiReal.reduce((sum, psi, i) => sum + (Math.abs(x[i]) > turning ? psi * psi * dx : 0), 0)
    return {
      level: n,
      label: `n = ${n}`,
      energy,
      psiReal,
      psiImag: null,
      nodes: n,
      turningPoints: [-turning, turning],
      classification: 'bound',
      boxFlag: n >= 2,
      metrics: [
        metric({ id: 'energy', label: 'E', unit: 'Ha', value: energy, reference: n + 0.5, referenceKind: '解析解' }),
        metric({ id: 'grid_estimate', label: '网格估计', unit: 'Ha', value: grid[n], referenceKind: 'Richardson 外推' }),
        metric({ id: 'box_estimate', label: '盒子估计', unit: 'Ha', value: box[n], referenceKind: 'Richardson 外推' }),
        halfWavePoints(energy, dx),
        metric({ id: 'forbidden_probability', label: '禁区概率', value: outside,
          reference: [0.157299, 0.11161, 0.09507, 0.08548][n], referenceKind: '解析解' }),
        metric({ id: 'actual_error', label: '实际误差', unit: 'Ha', value: actual[n] }),
        ...(n === 3 ? [] : [metric({ id: 'observed_order', label: '收敛阶 p', value: [2, 2, 1.99][n] })]),
      ],
    }
  })
  return {
    kind: 'stationary',
    identity: '/api/one-d/stationary?exp=harmonic-oscillator&omega=1&box=3&dx=0.4',
    title: '谐振子',
    x,
    potential: { x, v: x.map((position) => position ** 2 / 2), knots: null, asymptoteLabel: null },
    walls: { left: 'computational', right: 'computational' },
    headlineIds: {
      levels: ['energy', 'forbidden_probability'],
      state: ['energy', 'forbidden_probability'],
      convergence: ['observed_order', 'grid_estimate', 'actual_error'],
      budget: ['grid_estimate', 'box_estimate', 'actual_error'],
    },
    runMetrics: [],
    trust: [
      trustRow('orthonormality', '正交归一', 8.9e-16, 1e-12, 'ok'),
      trustRow('nodes', '节点数 = 序号', 0, 0, 'ok'),
      trustRow('order', '收敛阶 p', 1.99, null, 'ok'),
      trustRow('box', '盒子估计', 0.1638, 1e-6, 'warn'),
      trustRow('resolution', '每半波长格点数', 3.1, 5, 'warn'),
    ],
    warnings: [
      { id: 'box', text: '盒长 ±3 bohr 使 n ≥ 2 的能级被盒壁抬高：盒子估计超过网格估计的 10%。' },
      { id: 'resolution', text: 'Δx = 0.4 bohr 对 n ≥ 1 的能级每半波长不足 5 个格点。' },
    ],
    deliberateDemo: {
      warningIds: ['box', 'resolution'],
      note: '第 13 章的“假精确”：网格误差与盒子误差几乎抵消。',
    },
    signConvention: SIGN_CONVENTION,
    contract: [
      { label: '边界', value: 'Dirichlet（计算盒壁 ±3 bohr）' },
      { label: 'Δx', value: '0.4 bohr' },
    ],
    levels,
    convergence: {
      dx: [0.4, 0.2, 0.1],
      levels: levels.map((level, n) => ({
        level: level.level,
        label: level.label,
        trueErrors: [actual[n], box[n] + grid[n] / 4, box[n] + grid[n] / 16],
        estimates: [grid[n], grid[n] / 4, null],
        order: n === 3 ? null : [2.0, 2.0, 1.99][n],
      })),
      pointSampling: null,
    },
    budget: {
      levels: levels.map((level, n) => ({
        level: level.level,
        label: level.label,
        grid: grid[n],
        box: box[n],
        boxBelowPrecision: false,
        actual: actual[n],
      })),
    },
  }
}

/** `ring`, complex basis: N = 64 on [0, 2π), m = 0, +1, −1, +2, −2, +3, −3 (spec D7, §6). */
export function ringModel(): StationaryModel {
  const points = 64
  const dx = (2 * Math.PI) / points
  const x = range(points, (index) => index * dx)
  const ms = [0, 1, -1, 2, -2, 3, -3]
  const levels: LevelModel[] = ms.map((m, index) => {
    const energy = (2 * Math.sin((m * dx) / 2) ** 2) / dx ** 2
    const current = Math.sin(m * dx) / (2 * Math.PI * dx)
    return {
      level: index,
      label: m === 0 ? 'm = 0' : `m = ${m > 0 ? '+' : '−'}${Math.abs(m)}`,
      energy,
      psiReal: x.map((position) => Math.cos(m * position) / Math.sqrt(2 * Math.PI)),
      psiImag: x.map((position) => Math.sin(m * position) / Math.sqrt(2 * Math.PI)),
      nodes: null,
      turningPoints: [],
      classification: 'bound',
      boxFlag: false,
      metrics: [
        metric({ id: 'energy', label: 'E', unit: 'Ha', value: energy, reference: (m * m) / 2, referenceKind: '解析解' }),
        metric({ id: 'current', label: 'j', unit: null, value: current, reference: m / (2 * Math.PI), referenceKind: '解析解' }),
        ...(m === 0 ? [] : [halfWavePoints(energy, dx)]),
      ],
    }
  })
  return {
    kind: 'stationary',
    identity: '/api/one-d/stationary?exp=ring&basis=complex',
    title: '环上的粒子',
    x,
    potential: { x, v: x.map(() => 0), knots: null, asymptoteLabel: null },
    walls: { left: 'periodic', right: 'periodic' },
    headlineIds: { levels: ['energy', 'current'], state: ['energy', 'current'] },
    runMetrics: [],
    trust: [
      trustRow('orthonormality', '正交归一', 6.7e-16, 1e-12, 'ok'),
      trustRow('discrete_spectrum', '离散精确谱', 2.2e-15, 1e-12, 'ok'),
      trustRow('resolution', '每半波长格点数', 10.7, 5, 'ok'),
    ],
    warnings: [],
    deliberateDemo: null,
    signConvention: '复基：ψ_m 在 x = 0 处为正实数',
    contract: [{ label: '边界', value: '周期（两端相接）' }],
    levels,
    convergence: null,
    budget: null,
  }
}

const FRAMES = 121

/** A normalised Gaussian density with mean `mean` and standard deviation `sigma`. */
const gaussian = (position: number, mean: number, sigma: number): number =>
  Math.exp(-((position - mean) ** 2) / (2 * sigma * sigma)) / (Math.sqrt(2 * Math.PI) * sigma)

function series(fields: Partial<SeriesModel> & Pick<SeriesModel, 'id' | 'label' | 'values'>): SeriesModel {
  return { unit: null, scale: 'linear', reference: null, referenceKind: '无', threshold: null, ...fields }
}

function logSeries(id: string, label: string, values: number[], threshold: number): SeriesModel {
  return series({ id, label, values, scale: 'log', threshold })
}

function maxima(diagnostics: readonly SeriesModel[]): MetricModel[] {
  return diagnostics.map(({ id, label, values, threshold }) => metric({
    id: `${id}_max`, label: `最大${label}`, value: Math.max(...values), threshold, scope: 'run',
  }))
}

/** The conservation ledger every Crank–Nicolson run carries (frame 0 is the initial state). */
function ledger(): SeriesModel[] {
  return [
    logSeries('norm_error', '|N − 1|', range(FRAMES, (f) => (f === 0 ? 2.2e-16 : 3.1e-15 + f * 1e-17)), 1e-10),
    logSeries('energy_drift', '相对能量漂移', range(FRAMES, (f) => (f === 0 ? 0 : 1.2e-14 + f * 2e-16)), 1e-10),
    logSeries('continuity_residual', '相对连续性残差', range(FRAMES, (f) => (f === 0 ? 0 : 2.5e-13 + f * 1e-15)), 1e-10),
  ]
}

/** `free-packet`, k = 4, Δx = 0.2 on ±40: numerically slow and hits the wall at frame 95 (spec §6). */
export function freePacketModel(): EvolutionModel {
  const dx = 0.2
  const k = 4
  const x = range(401, (index) => Number((-40 + index * dx).toFixed(10)))
  const times = range(FRAMES, (f) => (f * 12) / 120)
  const sigma = (t: number): number => 2 * Math.sqrt(1 + (t / 8) ** 2)
  const velocity = Math.sin(k * dx) / dx
  const densities = times.map((t) =>
    x.map((position, at) => (at === 0 || at === 400 ? 0 : gaussian(position, -10 + velocity * t, sigma(t)))),
  )
  const phase = (position: number, t: number): number => k * (position + 10) - (k * k * t) / 2
  const edge = range(FRAMES, (f) => Math.min(0.5, 10 ** (-38.2 + (f * 32.21) / 95)))
  const diagnostics = [...ledger(), logSeries('edge_probability', '盒壁带概率', edge, 1e-6)]
  const referenceDensity = times.map((t) => x.map((position) => gaussian(position, -10 + k * t, sigma(t))))
  const densityError = Math.max(...densities.map((row, f) =>
    Math.sqrt(dx * row.reduce((sum, rho, i) => sum + (rho - referenceDensity[f][i]) ** 2, 0)),
  ))
  return {
    kind: 'evolution',
    identity: '/api/one-d/evolution?exp=free-packet&k=4&dx=0.2',
    title: '自由波包',
    x,
    potential: { x, v: x.map(() => 0), knots: null, asymptoteLabel: null },
    walls: { left: 'computational', right: 'computational' },
    headlineIds: {
      density: ['mean_x', 'sigma_x'],
      observable: ['mean_x', 'mean_x_final', 'group_velocity'],
      diagnostics: ['norm_error_max', 'energy_drift_max', 'edge_probability_max'],
    },
    runMetrics: [
      metric({
        id: 'mean_x_final',
        label: '末帧 ⟨x⟩',
        unit: 'bohr',
        value: -10 + velocity * 12,
        reference: 38,
        referenceKind: '解析解',
        state: 'warn',
        scope: 'run',
      }),
      metric({ id: 'group_velocity', label: '群速度', value: velocity, unit: 'bohr/(hbar/hartree)',
        reference: k, referenceKind: '解析解', scope: 'run' }),
      metric({ id: 'density_error_max', label: '最大密度偏差', value: densityError, unit: 'bohr⁻¹ᐟ²', scope: 'run' }),
      ...maxima(diagnostics),
    ],
    trust: [
      trustRow('norm', '|N − 1|', 4.3e-15, 1e-10, 'ok'),
      trustRow('energy', '相对能量漂移', 3.6e-14, 1e-10, 'ok'),
      trustRow('continuity', '相对连续性残差', 3.7e-13, 1e-10, 'ok'),
      trustRow('edge', '盒壁带概率', 0.5, 1e-6, 'warn'),
      trustRow('resolution', 'k_max·Δx', 1.175, 0.5, 'warn'),
      trustRow('time_step', '3ΔH·Δt/2', 0.0087, 0.15, 'ok'),
    ],
    warnings: [
      { id: 'wall', text: '波包在第 95 帧（t = 9.5 ħ/Eₕ）触及计算盒壁：盒壁带概率超过 1e-6，此后的结果受盒子影响。' },
      { id: 'resolution', text: 'k·Δx = 0.8 > 0.5：每个波长只有约 8 个格点，数值色散使波包走慢。' },
    ],
    deliberateDemo: { warningIds: ['resolution', 'wall'], note: '故意演示：粗网格让波包走慢，盒子太小让波包撞墙。' },
    signConvention: SIGN_CONVENTION,
    contract: [
      { label: '格式', value: 'Crank–Nicolson' },
      { label: 'Δx', value: '0.2 bohr' },
      { label: 'Δt', value: '0.005 ħ/Eₕ' },
    ],
    times,
    psiReal: densities.map((row, f) => row.map((rho, at) => Math.sqrt(rho) * Math.cos(phase(x[at], times[f])))),
    psiImag: densities.map((row, f) => row.map((rho, at) => Math.sqrt(rho) * Math.sin(phase(x[at], times[f])))),
    densityMax: gaussian(0, 0, 2),
    energy0: k * k / 2 + 1 / (8 * 4),
    series: [
      ...diagnostics,
      series({
        id: 'mean_x',
        label: '⟨x⟩',
        unit: 'bohr',
        values: times.map((t) => -10 + velocity * t),
        reference: times.map((t) => -10 + k * t),
        referenceKind: '解析解',
      }),
      series({
        id: 'sigma_x',
        label: 'σₓ',
        unit: 'bohr',
        values: times.map(sigma),
        reference: times.map(sigma),
        referenceKind: '解析解',
      }),
    ],
    firstEdgeFrame: 95,
    stepsPerFrame: 20,
    dt: 0.005,
    referenceDensity,
  }
}

/** `barrier`, E₀ = 0.5, w = 2: P_T = T̄ = 0.07597 against T(E₀) = 0.07065 (spec §6). */
export function barrierModel(): EvolutionModel {
  const x = range(901, (index) => Number((-90 + index * 0.2).toFixed(10)))
  const times = range(FRAMES, (f) => (f * 55) / 120)
  const transmitted = 0.07597
  const sigma = (t: number): number => 5 * Math.sqrt(1 + (t / 50) ** 2)
  const logistic = (t: number): number => 1 / (1 + Math.exp(-(t - 25) / 3))
  const densities = times.map((t) =>
    x.map((position, at) => {
      if (at === 0 || at === 900) return 0
      if (t <= 25) return gaussian(position, -25 + t, sigma(t))
      return (1 - transmitted) * gaussian(position, 25 - t, sigma(t)) + transmitted * gaussian(position, t - 25, sigma(t))
    }),
  )
  const right = times.map((t) => transmitted * logistic(t) / logistic(55))
  const inside = times.map((t) => 0.02 * Math.exp(-(((t - 25) / 3) ** 2)))
  const diagnostics = [...ledger(), logSeries('edge_probability', '盒壁带概率', range(FRAMES, (f) => 10 ** (-28.7 + f * 0.15)), 1e-6)]
  return {
    kind: 'evolution',
    identity: '/api/one-d/evolution?exp=barrier&height=1&energy=0.5&width=2',
    title: '方势垒散射',
    x,
    potential: {
      x,
      v: x.map((position) => (Math.abs(position) < 1 ? 1 : Math.abs(position) === 1 ? 0.5 : 0)),
      knots: { x: [-1, -1, 1, 1], v: [0, 1, 1, 0] },
      asymptoteLabel: null,
    },
    walls: { left: 'computational', right: 'computational' },
    headlineIds: {
      density: ['p_right', 'p_left'],
      observable: ['p_right_final', 'transmission_mean', 'transmission_plane_wave'],
      diagnostics: ['norm_error_max', 'continuity_residual_max', 'flux_identity'],
    },
    runMetrics: [
      metric({
        id: 'p_right_final',
        label: 'P_T',
        value: transmitted,
        reference: 0.07597,
        referenceKind: '动量平均透射率',
        scope: 'run',
        state: 'ok',
      }),
      metric({ id: 'transmission_mean', label: 'T̄', value: transmitted, reference: 0.07065, referenceKind: '解析解', scope: 'run' }),
      metric({ id: 'transmission_plane_wave', label: 'T(E₀)', value: 0.07065, scope: 'run' }),
      metric({ id: 'flux_identity', label: '通量恒等式残差', value: 1e-13, threshold: 1e-11, state: 'ok', scope: 'run' }),
      ...maxima(diagnostics),
    ],
    trust: [
      trustRow('norm', '|N − 1|', 5.1e-15, 1e-10, 'ok'),
      trustRow('energy', '相对能量漂移', 2.2e-14, 1e-10, 'ok'),
      trustRow('continuity', '相对连续性残差', 4.4e-13, 1e-10, 'ok'),
      trustRow('edge', '盒壁带概率', 2.0e-11, 1e-6, 'ok'),
      trustRow('resolution', 'k_max·Δx', 0.08, 0.5, 'ok'),
      trustRow('time_step', '3ΔH·Δt/2', 0.0021, 0.15, 'ok'),
    ],
    warnings: [],
    deliberateDemo: null,
    signConvention: SIGN_CONVENTION,
    contract: [{ label: '格式', value: 'Crank–Nicolson' }],
    times,
    psiReal: densities.map((row) => row.map((rho, at) => Math.sqrt(rho) * Math.cos(x[at]))),
    psiImag: densities.map((row) => row.map((rho, at) => Math.sqrt(rho) * Math.sin(x[at]))),
    densityMax: gaussian(0, 0, 5),
    energy0: 0.505,
    series: [
      ...diagnostics,
      series({ id: 'mean_x', label: '⟨x⟩', unit: 'bohr', values: times.map((t) => (t <= 25 ? -25 + t : 25 - t)) }),
      series({ id: 'sigma_x', label: 'σₓ', unit: 'bohr', values: times.map(sigma) }),
      series({ id: 'p_left', label: 'P_L', values: right.map((value, f) => 1 - value - inside[f]) }),
      series({ id: 'p_barrier', label: 'P_势垒', values: inside }),
      series({ id: 'p_right', label: 'P_R', values: right }),
      series({ id: 'flux_right', label: 'Φ', values: right.map((value, f) => f === 0 ? 0 : value - right[0] - 1e-13) }),
    ],
    firstEdgeFrame: null,
    stepsPerFrame: 23,
    dt: 55 / 120 / 23,
    referenceDensity: null,
  }
}

/** `ring-packet`, k = 2: split-operator on the periodic [−40, 40) (spec §6). */
export function ringPacketModel(): EvolutionModel {
  const x = range(400, (index) => Number((-40 + index * 0.2).toFixed(10)))
  const times = range(FRAMES, (f) => (f * 12) / 120)
  const sigma = (t: number): number => 2 * Math.sqrt(1 + (t / 8) ** 2)
  const densities = times.map((t) => x.map((position) => gaussian(position, -10 + 2 * t, sigma(t))))
  const diagnostics = [
    logSeries('norm_error', '|N − 1|', range(FRAMES, (f) => (f === 0 ? 2.2e-16 : 1.3e-13)), 1e-10),
    logSeries('energy_drift', '相对能量起伏', range(FRAMES, (f) => (f === 0 ? 0 : 2.1e-5 * Math.abs(Math.sin(f / 7)))), 1e-3),
    logSeries('continuity_residual', '相对连续性残差', range(FRAMES, (f) => (f === 0 ? 0 : 4.0e-5)), 1e-3),
  ]
  const meanX = times.map((t) => -10 + 2 * t)
  const widths = times.map(sigma)
  return {
    kind: 'evolution',
    identity: '/api/one-d/evolution?exp=ring-packet&k=2',
    title: '环上的波包',
    x,
    potential: { x, v: x.map(() => 0), knots: null, asymptoteLabel: null },
    walls: { left: 'periodic', right: 'periodic' },
    headlineIds: {
      density: ['mean_x'], observable: ['mean_x', 'mean_x_final', 'density_error_max'],
      diagnostics: ['norm_error_max', 'energy_drift_max', 'continuity_residual_max'],
    },
    runMetrics: [
      metric({ id: 'mean_x_final', label: '末帧 ⟨x⟩', unit: 'bohr', value: 14, reference: 14, referenceKind: '周期化解析解', scope: 'run' }),
      metric({ id: 'density_error_max', label: '最大密度偏差', value: 0, unit: 'bohr⁻¹ᐟ²', scope: 'run' }),
      ...maxima(diagnostics),
    ],
    trust: [
      trustRow('norm', '|N − 1|', 1.3e-13, 1e-10, 'ok'),
      trustRow('energy', '相对能量起伏', 2.1e-5, 1e-3, 'ok'),
      trustRow('continuity', '相对连续性残差', 4.0e-5, 1e-3, 'ok'),
      trustRow('resolution', 'k_max/(π/Δx)', 0.15, 1, 'ok'),
    ],
    warnings: [],
    deliberateDemo: null,
    signConvention: SIGN_CONVENTION,
    contract: [{ label: '格式', value: '分裂算符（Strang）' }],
    times,
    psiReal: densities.map((row) => row.map((rho, at) => Math.sqrt(rho) * Math.cos(2 * x[at]))),
    psiImag: densities.map((row) => row.map((rho, at) => Math.sqrt(rho) * Math.sin(2 * x[at]))),
    densityMax: gaussian(0, 0, 2),
    energy0: 2.03125,
    series: [
      ...diagnostics,
      series({ id: 'mean_x', label: '⟨x⟩', unit: 'bohr', values: meanX, reference: meanX, referenceKind: '周期化解析解' }),
      series({ id: 'sigma_x', label: 'σₓ', unit: 'bohr', values: widths, reference: widths, referenceKind: '周期化解析解' }),
    ],
    firstEdgeFrame: null,
    stepsPerFrame: 2,
    dt: 0.05,
    referenceDensity: densities,
  }
}

/** A viewport and the chrome insets the shell reserves there (spec §4.4 可绘区). */
export interface StageViewport {
  name: string
  width: number
  height: number
  insets: Insets
  /** False where a transient drawer leaves too little room to promise every chip. */
  roomy: boolean
}

/**
 * The spec §7 geometry viewports. Insets: controls 16 + 320 + 16 = 352 open;
 * detail 16 + 360 + 16 = 392 open, or 16 + 120 + 16 for its closed opener;
 * header 56 + 8; desktop time pill ≈ 136 + 24; phone header, chip and
 * legend ≈ 100; embed link, chip and legend 12 + 36 + 8 … ≈ 106; embed
 * compact time pill ≈ 60 + 12 + 8 (spec-review UX-1 arithmetic).
 */
export const STAGE_VIEWPORTS: readonly StageViewport[] = [
  { name: '1600×900 panels open', width: 1600, height: 900, insets: { top: 64, right: 392, bottom: 160, left: 352 }, roomy: true },
  { name: '1280×800 panels open', width: 1280, height: 800, insets: { top: 64, right: 392, bottom: 160, left: 352 }, roomy: true },
  { name: '1180×800 detail closed', width: 1180, height: 800, insets: { top: 64, right: 152, bottom: 160, left: 352 }, roomy: true },
  { name: '390×844 drawers closed', width: 390, height: 844, insets: { top: 100, right: 12, bottom: 150, left: 12 }, roomy: true },
  { name: '390×844 drawer open', width: 390, height: 844, insets: { top: 100, right: 12, bottom: 591, left: 12 }, roomy: false },
  { name: 'embed 686×429', width: 686, height: 429, insets: { top: 106, right: 12, bottom: 80, left: 12 }, roomy: true },
  { name: 'embed 360×450', width: 360, height: 450, insets: { top: 106, right: 12, bottom: 80, left: 12 }, roomy: true },
]
