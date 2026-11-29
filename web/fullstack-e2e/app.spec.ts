/**
 * One deliberately linear product smoke over the production HTTP boundary.
 *
 * A linear test is useful here: every transition starts from a frame the user
 * can really reach, and each request is allowed to finish before the next one
 * begins. Splitting the representations into isolated pages would be faster
 * only by hiding state-transition and stale-frame bugs, which are exactly what
 * the browser layer needs to catch after unit tests have proved each function.
 */
import {
  expect,
  test,
  type APIResponse,
  type FrameLocator,
  type Page,
  type Request,
  type Response,
} from '@playwright/test'
import type { OneDEvolutionPayload, OneDStationaryPayload } from '../src/api/types'

type SceneMode = 'eigenstate' | 'superposition'
type Representation = 'point_cloud' | 'isosurface' | 'slice' | 'streamlines'

const STATUS = 'span[data-status]'
const API_TIMEOUT = 90_000
const QUIET_WINDOW_MS = 500
const DOCS_ORIGIN = 'http://127.0.0.1:8766'
const LAB1D_REQUEST_BUDGET_MS = 2_000
const STATIONARY = '/api/one-d/stationary'
const EVOLUTION = '/api/one-d/evolution'
const DEFAULT_ORBITAL = {
  n: '2',
  l: '1',
  m: '0',
  z: '1',
  basis: 'real',
} as const
const FLOW_ORBITAL = {
  n: '3',
  l: '2',
  m: '2',
  z: '1',
  basis: 'complex',
} as const
const DEFAULT_SUPERPOSITION_TERMS =
  '1,0,0,0.7071067811865476;2,1,0,0.7071067811865476'

function responsePath(response: Response): string {
  return new URL(response.url()).pathname
}

function waitForApi(page: Page, path: string): Promise<Response> {
  return page.waitForResponse(
    (response) => response.request().method() === 'GET' && responsePath(response) === path,
    { timeout: API_TIMEOUT },
  )
}

async function expectSuccessful(response: APIResponse | Response): Promise<void> {
  const method = 'request' in response ? response.request().method() : 'GET'
  expect(
    response.status(),
    `${method} ${response.url()} returned ${response.status()} ${response.statusText()}`,
  ).toBeGreaterThanOrEqual(200)
  expect(response.status()).toBeLessThan(300)
}

async function expectApiSuccessful(
  response: Response,
  expectedQuery: Readonly<Record<string, string>>,
): Promise<void> {
  await expectSuccessful(response)
  const byKey = ([left]: readonly [string, string], [right]: readonly [string, string]) =>
    left.localeCompare(right)
  expect(
    [...new URL(response.url()).searchParams.entries()].toSorted(byKey),
    `the browser did not send the complete query for ${responsePath(response)}`,
  ).toEqual(Object.entries(expectedQuery).toSorted(byKey))
}

async function expectSettled(
  page: Page,
  mode: SceneMode,
  representation: Representation,
  visibleLabel: string,
): Promise<void> {
  const identity = `[data-scene-ready*="mode=${mode}"][data-scene-ready*="representation=${representation}"]`
  await expect(page.locator(identity)).toBeAttached({ timeout: API_TIMEOUT })
  await expect(page.locator(STATUS)).toHaveAttribute('data-status', 'ready', {
    timeout: API_TIMEOUT,
  })
  await expect(page.locator(`button[data-representation="${representation}"]`)).toHaveAttribute(
    'aria-pressed',
    'true',
  )
  await expect(page.locator('#science-inspector')).toContainText(visibleLabel)
}

async function chooseRepresentation(
  page: Page,
  representation: Representation,
  endpoint: string,
  visibleLabel: string,
  expectedQuery: Readonly<Record<string, string>>,
): Promise<void> {
  const response = waitForApi(page, endpoint)
  await page.locator(`button[data-representation="${representation}"]`).click()
  await expectApiSuccessful(await response, expectedQuery)
  await expectSettled(page, 'eigenstate', representation, visibleLabel)
}

async function expectLiveLab1d(
  lab: Page | FrameLocator,
  response: Response,
  query: Readonly<Record<string, string>>,
  view: string,
  { reportTiming = false } = {},
): Promise<void> {
  await expectApiSuccessful(response, query)
  expect(response.headers()['content-type']).toContain('application/json')
  await response.finished()
  const elapsed = response.request().timing().responseEnd
  const endpoint = responsePath(response)
  if (reportTiming) {
    console.log(`fullstack 1D: GET ${endpoint} (${query.exp}) answered in ${elapsed.toFixed(0)} ms`)
  }
  expect(elapsed, 'Chromium recorded no response-end time').toBeGreaterThan(0)
  expect(elapsed, `${endpoint} for ${query.exp}`).toBeLessThanOrEqual(LAB1D_REQUEST_BUDGET_MS)

  const stage = lab.locator('[data-lab1d-stage]')
  await expect(stage).toHaveAttribute('data-scene-ready', `${endpoint}?${new URLSearchParams(query)}`)
  await expect(stage).toHaveAttribute('data-view', view)
  await expect(stage.locator(`[data-stage-view="${view}"]`)).toBeVisible()
  await expect(lab.locator('canvas')).toHaveCount(0)
  // Tie the displayed headline to the bytes delivered for this query.
  if (endpoint === STATIONARY) {
    const payload: OneDStationaryPayload = await response.json()
    expect(payload.metadata.experiment).toBe(query.exp)
    await expect(stage.locator('[data-headline="energy"]')).toHaveAttribute(
      'data-value', String(payload.levels[0].energy_hartree),
    )
  } else {
    const payload: OneDEvolutionPayload = await response.json()
    expect(payload.metadata.experiment).toBe(query.exp)
    expect(payload.times_au).toHaveLength(121)
    const right = payload.series.find((series) => series.id === 'p_right')
    expect(right, 'the barrier response lacks its transmission probability series').toBeDefined()
    await expect(stage.locator('[data-headline="p_right"]')).toHaveAttribute(
      'data-value', String(right!.values[0]),
    )
  }
}

async function revealLab1dControls(page: Page, group: '参数' | '显示'): Promise<void> {
  const adjust = page.getByRole('button', { name: '调节', exact: true })
  if (await adjust.isVisible()) await adjust.click()
  await page.getByRole('navigation', { name: '控制上下文' }).getByRole('button', { name: group }).click()
}

test('serves the built product and completes every core scene path against FastAPI', async ({
  page,
  request,
}) => {
  const consoleErrors: string[] = []
  const pageErrors: string[] = []
  const failedApiRequests: string[] = []
  const failedApiResponses: string[] = []
  const failedLocalRequests: string[] = []
  const pendingApiRequests = new Set<Request>()
  const apiPaths: string[] = []
  let lastObservedActivityAt = Date.now()

  const markObservedActivity = () => {
    lastObservedActivityAt = Date.now()
  }
  const waitForQuiet = () => expect
    .poll(
      () => pendingApiRequests.size === 0 && Date.now() - lastObservedActivityAt >= QUIET_WINDOW_MS,
      { intervals: [100], timeout: API_TIMEOUT },
    )
    .toBe(true)

  page.on('console', (message) => {
    if (message.type() === 'error') {
      markObservedActivity()
      consoleErrors.push(message.text())
    }
  })
  page.on('pageerror', (error) => {
    markObservedActivity()
    pageErrors.push(error.stack ?? error.message)
  })
  page.on('request', (request) => {
    const path = new URL(request.url()).pathname
    if (path.startsWith('/api/')) {
      apiPaths.push(path)
      pendingApiRequests.add(request)
      markObservedActivity()
    }
  })
  page.on('requestfinished', (request) => {
    if (pendingApiRequests.delete(request)) markObservedActivity()
  })
  page.on('requestfailed', (failed) => {
    if (pendingApiRequests.delete(failed)) markObservedActivity()
    const url = new URL(failed.url())
    if (url.pathname.startsWith('/api/')) {
      failedApiRequests.push(`${failed.method()} ${url.pathname}: ${failed.failure()?.errorText ?? 'failed'}`)
    }
    if (url.hostname === '127.0.0.1') {
      failedLocalRequests.push(
        `${failed.method()} ${url.origin}${url.pathname}: ${failed.failure()?.errorText ?? 'failed'}`,
      )
    }
  })
  page.on('response', (response) => {
    const path = responsePath(response)
    if (path.startsWith('/api/')) {
      markObservedActivity()
      if (response.status() < 200 || response.status() >= 300) {
        failedApiResponses.push(`${response.request().method()} ${path}: ${response.status()}`)
      }
    }
  })

  const health = await request.get('/api/health')
  await expectSuccessful(health)
  await expect(health.json()).resolves.toMatchObject({ status: 'ok', version: '0.1.0' })

  const initialPointCloud = waitForApi(page, '/api/orbitals/point-cloud')
  const documentResponse = await page.goto('/')
  expect(documentResponse, 'FastAPI returned no main-document response').not.toBeNull()
  await expectSuccessful(documentResponse as Response)
  expect((documentResponse as Response).headers()['content-type']).toContain('text/html')
  const pointCloud = await initialPointCloud
  await expectApiSuccessful(pointCloud, { ...DEFAULT_ORBITAL, samples: '28000', seed: '7' })
  expect(pointCloud.headers()['x-quviz-format']).toBe('QVPC/1')
  await expectSettled(page, 'eigenstate', 'point_cloud', '电子云')
  await expect(page.getByRole('dialog')).toHaveCount(0)
  await expect(page.locator('#science-inspector')).toContainText('28,000 pts')
  await expect(page.locator('script[src*="/@vite/client"]')).toHaveCount(0)

  const docsLink = page.getByRole('link', { name: '查看 OpenAPI' })
  await expect(docsLink).toHaveAttribute('href', '/docs')
  const docsHref = await docsLink.getAttribute('href')
  expect(docsHref).not.toBeNull()
  expect(new URL(docsHref as string, page.url()).origin).toBe(new URL(page.url()).origin)
  const docsResponse = await request.get(docsHref as string)
  await expectSuccessful(docsResponse)
  expect(docsResponse.headers()['content-type']).toContain('text/html')
  expect(await docsResponse.text()).toContain('Swagger UI')
  const openApiResponse = await request.get('/openapi.json')
  await expectSuccessful(openApiResponse)
  expect(openApiResponse.headers()['content-type']).toContain('application/json')
  await expect(openApiResponse.json()).resolves.toMatchObject({
    info: { title: 'QuViz API', version: '0.1.0' },
  })

  await chooseRepresentation(
    page,
    'isosurface',
    '/api/orbitals/isosurface',
    '等密度面',
    { ...DEFAULT_ORBITAL, resolution: '65', probability_mass: '0.9' },
  )
  await chooseRepresentation(page, 'slice', '/api/orbitals/slice', '平面切片', {
    ...DEFAULT_ORBITAL,
    resolution: '65',
    a_mu: '1',
    plane: 'xz',
    observable: 'probability_density',
  })
  await expect(page.locator('.legend')).toContainText('概率密度 |ψ|²')

  const currentField = waitForApi(page, '/api/orbitals/current-field')
  const flowExample = page.locator('[data-flow-example]')
  await expect(flowExample).toBeVisible()
  await flowExample.click()
  await expectApiSuccessful(await currentField, { ...FLOW_ORBITAL, seed_count: '48' })
  await expectSettled(page, 'eigenstate', 'streamlines', '概率流线')
  await expect(page.locator('#science-inspector')).toContainText('48 lines')
  await expect(page.locator('.legend')).toContainText('概率流速率 |j|/ρ')

  await chooseRepresentation(
    page,
    'isosurface',
    '/api/orbitals/isosurface',
    '等密度面',
    { ...FLOW_ORBITAL, resolution: '65', probability_mass: '0.9' },
  )

  await page
    .getByRole('navigation', { name: '控制上下文' })
    .getByRole('button', { name: '量子态', exact: true })
    .click()
  const superposition = waitForApi(page, '/api/superposition/isosurface')
  await page
    .locator('[data-control-section="state-kind"]')
    .getByRole('button', { name: '叠加态', exact: true })
    .click()
  await expectApiSuccessful(await superposition, {
    terms: DEFAULT_SUPERPOSITION_TERMS,
    time: '0',
    resolution: '65',
    basis: 'complex',
    z: '1',
    a_mu: '1',
    probability_mass: '0.9',
  })
  // The server's ket is on screen whether or not the catalogue has matched the
  // state yet (title for a custom mixture, subtitle for a catalogue one), so it
  // is the race-free proof that this superposition arrived. The catalogue
  // title is then awaited on its own: before D23 this line waited for
  // '2 项叠加', which only exists until the catalogue loads and so passed or
  // failed depending on which request won.
  await expectSettled(page, 'superposition', 'isosurface', '0.707|1,0,0⟩ + 0.707|2,1,0⟩')
  await expect(page.locator('#science-inspector h2')).toHaveText('1s + 2p_z · Bohr 振荡')
  await expect(page.locator('button[data-mixture="1s-2pz"]')).toHaveAttribute('aria-pressed', 'true')
  await expect(page.locator('.energy-pill')).toHaveText('-0.312500 Ha')

  await waitForQuiet()
  expect(apiPaths.splice(0).filter((path) => path.startsWith('/api/one-d/'))).toEqual([])

  // Force a fresh document for each workbench load. Changing just the fragment
  // would reuse the previous lab's catalogue and its in-memory selection.
  const liveOrigin = new URL(page.url()).origin
  const well = { exp: 'finite-well', depth: '20', halfwidth: '1', box: '32', dx: '0.005' }
  await page.goto('about:blank')
  const stationary = waitForApi(page, STATIONARY)
  await page.goto(`/#mode=lab1d&${new URLSearchParams(well)}&level=0&view=levels`)
  await expectLiveLab1d(page, await stationary, well, 'levels', { reportTiming: true })
  await expect(page.locator(STATUS)).toHaveAttribute('data-status', 'ready')

  await revealLab1dControls(page, '参数')
  const coarser = waitForApi(page, STATIONARY)
  await page.locator('[data-lab1d-parameter="dx"] [data-choice-value="0.025"]').click()
  await expectLiveLab1d(page, await coarser, { ...well, dx: '0.025' }, 'levels')
  await revealLab1dControls(page, '显示')
  await page.locator('button[data-view-choice="state"]').click()
  await expect(page.locator('[data-lab1d-stage] [data-stage-view="state"]')).toBeVisible()
  await expect(page).toHaveURL(/&dx=0\.025&level=0&view=state(?:&|$)/)
  await waitForQuiet()
  expect(apiPaths.splice(0)).toEqual(['/api/one-d/catalog', STATIONARY, STATIONARY])

  const barrier = { exp: 'barrier', height: '1', energy: '0.5', width: '2' }
  await page.goto('about:blank')
  const evolution = waitForApi(page, EVOLUTION)
  await page.goto(`/#mode=lab1d&${new URLSearchParams(barrier)}&view=density`)
  await expectLiveLab1d(page, await evolution, barrier, 'density', { reportTiming: true })
  await expect(page.locator(STATUS)).toHaveAttribute('data-status', 'ready')
  await expect(page.locator('[data-time-kind="finite"]')).toBeVisible()
  await waitForQuiet()
  expect(apiPaths.splice(0)).toEqual(['/api/one-d/catalog', EVOLUTION])

  const docsHome = await page.goto(DOCS_ORIGIN)
  expect(docsHome, 'MkDocs returned no main-document response').not.toBeNull()
  await expectSuccessful(docsHome as Response)
  expect(await page.locator('.arithmatex').count()).toBeGreaterThan(0)
  await expect(page.locator('.arithmatex:not(:has(mjx-container))')).toHaveCount(0)

  await page.evaluate(() => {
    ;(window as Window & { __quvizInstantNavigation?: string }).__quvizInstantNavigation =
      'same-document-runtime'
  })
  const modelMapLink = page.locator('article a[href*="concepts/model-map/"]').first()
  await expect(modelMapLink).toBeVisible()
  await modelMapLink.click()
  await expect(page).toHaveURL(/\/concepts\/model-map\/$/)
  expect(
    await page.evaluate(
      () => (window as Window & { __quvizInstantNavigation?: string }).__quvizInstantNavigation,
    ),
    'navigation.instant did a full reload, so this did not exercise Material document swapping',
  ).toBe('same-document-runtime')
  expect(await page.locator('.arithmatex').count()).toBeGreaterThan(0)
  await expect(page.locator('.arithmatex:not(:has(mjx-container))')).toHaveCount(0)

  // The architecture entry lives in Material's responsive nav and may be in
  // the hidden drawer at the CI viewport. Dispatch its real bubbling click so
  // navigation.instant handles the link without forcing a full page load.
  const architectureLink = page.locator('a[href$="concepts/architecture/"]').first()
  await expect(architectureLink).toHaveCount(1)
  await architectureLink.dispatchEvent('click')
  await expect(page).toHaveURL(/\/concepts\/architecture\/$/)
  expect(
    await page.evaluate(
      () => (window as Window & { __quvizInstantNavigation?: string }).__quvizInstantNavigation,
    ),
    'navigation.instant reloaded the page before Mermaid rendering',
  ).toBe('same-document-runtime')
  await expect(page.locator('.mermaid svg')).toHaveCount(1)

  await page.goto(`${DOCS_ORIGIN}/reference/physics-api/`)
  for (const moduleId of [
    'quviz.physics.superposition',
    'quviz.physics.planes',
    'quviz.scene.models',
    'quviz.scene.slices',
    'quviz.scene.streamlines',
  ]) {
    await expect(page.locator(`[id="${moduleId}"]`), `missing Python API module ${moduleId}`).toHaveCount(1)
  }

  await page.goto(DOCS_ORIGIN)
  const citation = page.locator('.quviz-citation__link').first()
  await expect(citation).toBeVisible()
  await citation.click()
  await expect(page).toHaveURL(/\/references\/#[-a-z0-9]+$/)
  const citationTarget = new URL(page.url()).hash.slice(1)
  expect(citationTarget).not.toBe('')
  await expect(page.locator(`[id="${citationTarget}"]`)).toHaveCount(1)

  // Textbook figures are enhanced on every Material document swap, not only on
  // full loads. The lab URL comes from the theme's quviz-lab meta tag; nothing
  // may load before the reader asks (the live lab here is on 8765, not 8000).
  await page.evaluate(() => {
    ;(window as Window & { __quvizInstantNavigation?: string }).__quvizInstantNavigation =
      'textbook-document-swap'
  })
  const chapterLink = page.locator('a[href$="textbook/01-wavefunction/"]').first()
  await expect(chapterLink).toHaveCount(1)
  await chapterLink.dispatchEvent('click')
  await expect(page).toHaveURL(/\/textbook\/01-wavefunction\/$/)
  expect(
    await page.evaluate(
      () => (window as Window & { __quvizInstantNavigation?: string }).__quvizInstantNavigation,
    ),
    'navigation.instant reloaded the chapter, so document$ re-enhancement was not exercised',
  ).toBe('textbook-document-swap')
  await expect(page.locator('meta[name="quviz-lab"]')).toHaveAttribute('content', 'http://127.0.0.1:8000/')
  const figure = page.locator('figure.quviz-figure').first()
  await expect(figure.locator('.quviz-figure__load')).toBeVisible()
  await expect(figure.locator('.quviz-figure__open')).toHaveAttribute(
    'href',
    'http://127.0.0.1:8000/#mode=eigenstate&n=1&l=0&m=0&basis=real&rep=point_cloud',
  )
  await expect(page.locator('figure.quviz-figure iframe')).toHaveCount(0)

  // This MkDocs build advertises the development API on 8000 (asserted above).
  // Give the next chapter the suite's isolated FastAPI origin through the
  // figure enhancer's public meta setting before it reads the document.
  const textbookChapter = `${DOCS_ORIGIN}/textbook/12-grid-infinite-well/`
  await page.addInitScript(({ chapter, origin }) => {
    if (location.href !== chapter) return
    const observer = new MutationObserver(() => {
      const meta = document.querySelector<HTMLMetaElement>('meta[name="quviz-lab"]')
      if (meta !== null) {
        observer.disconnect()
        if (meta.content === 'http://127.0.0.1:8000/') meta.content = origin
      }
    })
    observer.observe(document, { childList: true, subtree: true })
  }, { chapter: textbookChapter, origin: liveOrigin })
  await page.goto(textbookChapter)
  const firstWell = page.locator('figure.quviz-figure[data-kind="1d"]').first()
  const wellFigureLink = 'mode=lab1d&exp=infinite-well&width=2&dx=0.015625&level=0&view=levels&ov=ref'
  await expect(firstWell.locator('.quviz-figure__open')).toHaveAttribute('href', `${liveOrigin}/#${wellFigureLink}`)
  await expect(firstWell.locator('iframe')).toHaveCount(0)
  const embeddedResponse = waitForApi(page, STATIONARY)
  await firstWell.locator('.quviz-figure__load').click()
  await expect(firstWell.locator('iframe')).toHaveAttribute('src', `${liveOrigin}/#embed=1&${wellFigureLink}`)
  await expectLiveLab1d(
    firstWell.frameLocator('iframe'), await embeddedResponse,
    { exp: 'infinite-well', width: '2', dx: '0.015625' }, 'levels',
  )
  await waitForQuiet()
  expect(apiPaths).toEqual(['/api/one-d/catalog', STATIONARY])

  expect(failedApiRequests, 'an API fetch failed before receiving an HTTP response').toEqual([])
  expect(failedApiResponses, 'an API endpoint returned a non-2xx response').toEqual([])
  expect(failedLocalRequests, 'a product or documentation request failed').toEqual([])
  expect(pageErrors, 'the page raised an uncaught browser exception').toEqual([])
  expect(consoleErrors, 'the product or documentation page wrote an error to the console').toEqual([])
})
