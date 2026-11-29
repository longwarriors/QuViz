/** Plain SVG chart arithmetic. No chart library (spec D10). */
export type Scale = (value: number) => number

export function linearScale(
  domain: readonly [number, number],
  range: readonly [number, number],
): Scale {
  const [d0, d1] = domain
  const [r0, r1] = range
  const span = d1 - d0
  return (value) => (span === 0 ? (r0 + r1) / 2 : r0 + ((value - d0) / span) * (r1 - r0))
}

/** A 1 / 2 / 2.5 / 5 / 10 × 10^k step giving about `count` intervals over `span`. */
export function niceStep(span: number, count: number): number {
  if (!(span > 0) || !Number.isFinite(span)) return 1
  const raw = span / Math.max(1, count)
  const power = 10 ** Math.floor(Math.log10(raw))
  const fraction = raw / power
  const nice =
    fraction <= 1 ? 1 : fraction <= 2 ? 2 : fraction <= 2.5 ? 2.5 : fraction <= 5 ? 5 : 10
  return nice * power
}

/** Round ticks from `min` to `max` inclusive; none for an empty or non-finite domain. */
export function niceTicks(min: number, max: number, count = 5): number[] {
  if (!Number.isFinite(min) || !Number.isFinite(max) || max <= min) return []
  const step = niceStep(max - min, count)
  const ticks: number[] = []
  for (let index = Math.ceil(min / step - 1e-9); index * step <= max + step * 1e-9; index += 1) {
    ticks.push(Number((index * step).toPrecision(12)))
  }
  return ticks
}

export function formatTick(value: number): string {
  return Number.isFinite(value) ? String(Number(value.toPrecision(6))) : '—'
}

export function linePath(points: readonly (readonly [number, number])[]): string {
  return points
    .map(([x, y], index) => `${index === 0 ? 'M' : 'L'}${x.toFixed(2)},${y.toFixed(2)}`)
    .join('')
}

/** Index of the sample nearest `target` in an ascending list; -1 when there is none. */
export function nearestSortedIndex(sorted: readonly number[], target: number): number {
  if (sorted.length === 0 || !Number.isFinite(target)) return -1
  let low = 0
  let high = sorted.length - 1
  while (high - low > 1) {
    const middle = (low + high) >> 1
    if (sorted[middle] <= target) low = middle
    else high = middle
  }
  return Math.abs(sorted[high] - target) < Math.abs(sorted[low] - target) ? high : low
}

/**
 * The lowest value a log axis in the lab shows. A value below it -- an exact
 * 0 at frame 0, or an edge-band probability of 6e-39 -- is drawn ON the floor
 * with a hollow marker and the axis says "≤ 1e-16"; it is never dropped and
 * never allowed to stretch the axis over forty decades.
 */
export const LOG_FLOOR = 1e-16

/** True for a finite value strictly below `floor` (0 and negatives included). */
export function belowFloor(value: number, floor: number = LOG_FLOOR): boolean {
  return Number.isFinite(value) && value < floor
}

/**
 * A base-10 scale over a positive domain. Values at or below the domain
 * minimum (0 included) map to the minimum and values above the maximum to the
 * maximum, so a caller can never produce an off-axis or NaN coordinate from a
 * finite value. Non-finite values are the caller's to skip.
 */
export function logScale(
  domain: readonly [number, number],
  range: readonly [number, number],
): Scale {
  const [d0, d1] = domain
  const [r0, r1] = range
  const low = Math.log10(d0)
  const span = Math.log10(d1) - low
  return (value) => {
    if (!(span > 0) || !Number.isFinite(span)) return (r0 + r1) / 2
    const clamped = value > d0 ? Math.min(value, d1) : d0
    return r0 + ((Math.log10(clamped) - low) / span) * (r1 - r0)
  }
}

/**
 * Powers of ten inside [min, max], thinned to at most `maxCount` ticks and
 * always keeping the top decade. Empty for a domain that is not positive.
 */
export function logTicks(min: number, max: number, maxCount = 6): number[] {
  if (!(min > 0) || !(max > min) || !Number.isFinite(max)) return []
  const low = Math.ceil(Math.log10(min) - 1e-9)
  const high = Math.floor(Math.log10(max) + 1e-9)
  if (high < low) return []
  if (maxCount <= 0) return []
  if (maxCount === 1) return [Number(`1e${high}`)]
  const stride = Math.max(1, Math.ceil((high - low) / (maxCount - 1)))
  const ticks: number[] = []
  for (let exponent = high; exponent >= low; exponent -= stride) ticks.unshift(Number(`1e${exponent}`))
  return ticks
}

/** A log tick label: plain between 1e-3 and 1e3, `1e-16` style outside. */
export function formatLogTick(value: number): string {
  if (!(value > 0) || !Number.isFinite(value)) return '—'
  if (value >= 1e-3 && value <= 1e3) return String(value)
  return `1e${Math.round(Math.log10(value))}`
}

/**
 * A symmetric log scale: nearly linear close to zero, logarithmic outside ±`linthresh`,
 * sign preserved, so a -0.166 grid estimate and a -0.0012 actual error sit on
 * one axis without the small one collapsing onto zero.
 */
export function symlogScale(
  domain: readonly [number, number],
  range: readonly [number, number],
  linthresh: number,
): Scale {
  const threshold = linthresh > 0 && Number.isFinite(linthresh) ? linthresh : 1
  const transform = (value: number): number =>
    Math.sign(value) * Math.log10(1 + Math.abs(value) / threshold)
  const inner = linearScale([transform(domain[0]), transform(domain[1])], range)
  return (value) => inner(transform(Number.isFinite(value) ? value : 0))
}

/**
 * Ticks for a symmetric log axis over [-maxAbs, maxAbs]: 0 plus at most
 * `perSide` powers of ten above `linthresh` on each side.
 */
export function symlogTicks(maxAbs: number, linthresh: number, perSide = 3): number[] {
  if (!(maxAbs > 0) || !Number.isFinite(maxAbs) || !(linthresh > 0)) return [0]
  const positive = logTicks(Math.min(linthresh * 10, maxAbs), maxAbs, perSide)
  return [...positive.map((tick) => -tick).reverse(), 0, ...positive]
}
