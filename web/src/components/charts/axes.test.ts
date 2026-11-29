import { describe, expect, it } from 'vitest'

import {
  belowFloor,
  formatLogTick,
  formatTick,
  linearScale,
  linePath,
  LOG_FLOOR,
  logScale,
  logTicks,
  nearestSortedIndex,
  niceStep,
  niceTicks,
  symlogScale,
  symlogTicks,
} from './axes'

describe('linearScale', () => {
  it('maps a domain onto a (possibly inverted) range', () => {
    const y = linearScale([0, 10], [180, 20])
    expect(y(0)).toBe(180)
    expect(y(10)).toBe(20)
    expect(y(5)).toBe(100)
  })

  it('puts everything at the middle of the range for an empty domain', () => {
    expect(linearScale([3, 3], [0, 100])(3)).toBe(50)
  })
})

describe('niceStep / niceTicks', () => {
  it('picks 1, 2, 2.5, 5 or 10 times a power of ten', () => {
    expect(niceStep(17.8, 5)).toBe(5)
    expect(niceStep(0.0019, 4)).toBeCloseTo(5e-4, 12)
    expect(niceStep(9, 9)).toBe(1)
    expect(niceStep(4, 2)).toBe(2)
    expect(niceStep(10, 4)).toBe(2.5)
    expect(niceStep(61, 6)).toBe(20)
    expect(niceStep(0, 5)).toBe(1)
    expect(niceStep(Number.NaN, 5)).toBe(1)
  })

  it('lists round ticks inside the domain, without float dust', () => {
    expect(niceTicks(0, 20, 5)).toEqual([0, 5, 10, 15, 20])
    expect(niceTicks(0, 0.2109, 4)).toEqual([0, 0.1, 0.2])
    expect(niceTicks(-0.5, 0, 5)).toEqual([-0.5, -0.4, -0.3, -0.2, -0.1, 0])
  })

  it('has no ticks for an empty or non-finite domain', () => {
    expect(niceTicks(5, 5)).toEqual([])
    expect(niceTicks(0, Number.NaN)).toEqual([])
  })
})

describe('formatTick / linePath / nearestSortedIndex', () => {
  it('prints short numbers and a dash for nothing', () => {
    expect(formatTick(0.30000000000000004)).toBe('0.3')
    expect(formatTick(-0)).toBe('0')
    expect(formatTick(Number.NaN)).toBe('—')
  })

  it('builds an SVG path with two decimals', () => {
    expect(linePath([[0, 1], [2.345, 3.456]])).toBe('M0.00,1.00L2.35,3.46')
    expect(linePath([])).toBe('')
  })

  it('finds the nearest sample in a sorted list', () => {
    expect(nearestSortedIndex([], 1)).toBe(-1)
    expect(nearestSortedIndex([0, 1, 2], Number.NaN)).toBe(-1)
    expect(nearestSortedIndex([0, 1, 2], 1.4)).toBe(1)
    expect(nearestSortedIndex([0, 1, 2], 1.6)).toBe(2)
    expect(nearestSortedIndex([0, 1, 2], -5)).toBe(0)
    expect(nearestSortedIndex([0, 1, 2], 9)).toBe(2)
    expect(nearestSortedIndex([4], 0)).toBe(0)
  })
})

describe('log and symmetric-log axes (1D lab)', () => {
  it('maps decades evenly and pins 0, sub-floor and over-range values to the ends', () => {
    const y = logScale([1e-16, 1], [200, 0])
    expect(y(1)).toBe(0)
    expect(y(1e-16)).toBe(200)
    expect(y(1e-8)).toBe(100)
    expect(y(1e-4)).toBe(50)
    expect(y(0)).toBe(200)
    expect(y(1e-39)).toBe(200)
    expect(y(10)).toBe(0)
    expect(logScale([1, 1], [0, 10])(1)).toBe(5)
  })

  it('marks exactly the finite values below the floor', () => {
    expect(LOG_FLOOR).toBe(1e-16)
    expect(belowFloor(0)).toBe(true)
    expect(belowFloor(1e-39)).toBe(true)
    expect(belowFloor(-1)).toBe(true)
    expect(belowFloor(1e-16)).toBe(false)
    expect(belowFloor(2e-16)).toBe(false)
    expect(belowFloor(Number.NaN)).toBe(false)
  })

  it('ticks powers of ten, thinned from the top decade down', () => {
    expect(logTicks(1e-16, 1)).toEqual([1e-16, 1e-12, 1e-8, 1e-4, 1])
    expect(logTicks(0.01, 0.4)).toEqual([0.01, 0.1])
    expect(logTicks(1e-7, 1e-6)).toEqual([1e-7, 1e-6])
    expect(logTicks(0, 1)).toEqual([])
    expect(logTicks(1e-3, 1e-3)).toEqual([])
    expect(logTicks(2, 3)).toEqual([])
    expect(logTicks(1e-3, 1e3, 0)).toEqual([])
    expect(logTicks(1e-3, 1e3, 1)).toEqual([1000])
  })

  it('labels log ticks plainly near unity and as 1eN far from it', () => {
    expect(formatLogTick(1e-16)).toBe('1e-16')
    expect(formatLogTick(1e-4)).toBe('1e-4')
    expect(formatLogTick(1e4)).toBe('1e4')
    expect(formatLogTick(0.001)).toBe('0.001')
    expect(formatLogTick(1)).toBe('1')
    expect(formatLogTick(0)).toBe('—')
  })

  it('keeps sign and order on a symmetric log axis, with zero in the middle', () => {
    const y = symlogScale([-0.2, 0.2], [100, 0], 2e-5)
    expect(y(0)).toBe(50)
    expect(y(0.2)).toBe(0)
    expect(y(-0.2)).toBe(100)
    expect(y(Number.NaN)).toBe(50)
    expect(y(0.1663)).toBeCloseTo(1.0016, 3)
    expect(y(-0.1663)).toBeCloseTo(98.9984, 3)
    // -0.0012 stays clearly off zero instead of collapsing onto it.
    expect(y(-0.0012302)).toBeCloseTo(72.4491, 3)
    expect(symlogTicks(0.1663, 1.663e-5)).toEqual([-0.1, -0.01, -0.001, 0, 0.001, 0.01, 0.1])
    expect(symlogTicks(0, 1)).toEqual([0])
  })
})
