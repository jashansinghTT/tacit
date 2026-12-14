// The lead's fallback ask (19:13Z): on a backend without round 2's reads (main before core's preflight and onboard's
// /first), Models and the Serve dialog work as before: no preflight line, Serve enabled, no "try this" panel, no
// request that 404s and no console error. Read-only: the Serve dialog is opened and closed, nothing is posted.
// usage: node u6-ui-real-fallback.mjs http://127.0.0.1:8740
import { chromium } from '/home/jashan/tacit-wt/v3-ui/web/node_modules/playwright/index.mjs'
const BASE = process.argv[2] ?? 'http://127.0.0.1:8740'
const dir = '/home/jashan/tacit/.orchestration/v3/evidence/ui/r2'
const t = () => new Date().toISOString().replace(/\.\d+Z$/, 'Z')
const log = (...a) => console.log(t(), ...a)
const browser = await chromium.launch()
const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } })
const consoleLines = []
const failed = []
const asked = []
page.on('console', (m) => m.type() === 'error' && consoleLines.push(`${m.text()} @ ${m.location().url}`))
page.on('pageerror', (e) => consoleLines.push(`pageerror: ${e.message}`))
page.on('request', (r) => r.method() !== 'GET' && failed.push(`NOT A GET: ${r.method()} ${r.url()}`))
page.on('response', (r) => {
  const u = new URL(r.url())
  if (u.pathname.startsWith('/api/') || u.pathname === '/openapi.json') asked.push(`${r.status()} ${u.pathname}`)
  if (r.status() >= 400) failed.push(`${r.status()} ${r.request().method()} ${u.pathname}${u.search}`)
})
const doc = await (await page.request.get(BASE + '/openapi.json')).json()
const first = await (await page.request.get(BASE + '/api/robotics/first')).json().catch(() => null)
log(`GET /api/robotics/first: ${first ? `keys ${Object.keys(first).join(',')}; running ${JSON.stringify(first.running?.map((g) => [g.name, g.chips, g.role, g.stack]))}; try ${JSON.stringify(first.try?.map((x) => x.command))}; newcomer ${first.newcomer}` : 'not answered'}`)
log(`GET /openapi.json: ${Object.keys(doc.paths).length} paths; /api/robotics/serve/preflight listed: ${'/api/robotics/serve/preflight' in doc.paths}; /api/robotics/first listed: ${'/api/robotics/first' in doc.paths}`)
await page.goto(BASE + '/')
await page.getByTestId('catalog-table').waitFor({ timeout: 90000 })
await page.getByTestId('running-table').or(page.getByTestId('running-empty')).first().waitFor({ timeout: 90000 })
await page.waitForTimeout(1500)
log(`Models: "try this" panel shown: ${(await page.getByTestId('models-try').count()) > 0}; free-chips line: "${(await page.getByTestId('free-chips').innerText().catch(() => '(none)')).replace(/\s+/g, ' ')}"`)
// a verified bundle's Serve (no confirmation asked), opened and closed (nothing is posted)
const id = 'changh95/GR00T-N1.6-3B-p150'
await page.getByTestId(`serve-${id}`).click()
const dialog = page.getByTestId('serve-dialog')
await dialog.waitFor()
await page.waitForTimeout(1500)
log(`Serve ${id}: subtitle "${(await dialog.locator('p').first().innerText()).trim()}"; preflight line: ${await dialog.getByTestId('serve-preflight').count()}; checking line: ${await dialog.getByTestId('serve-preflight-checking').count()}; Serve enabled: ${await page.getByTestId('serve-start').isEnabled()}`)
await page.screenshot({ path: `${dir}/u6-real-fallback-serve-light.png` })
await page.getByRole('button', { name: 'Cancel' }).click()
await dialog.waitFor({ state: 'hidden' })
log('  cancelled; nothing was posted')
log(`API reads: ${[...new Set(asked)].join(', ')}`)
log('requests that failed or were not GETs:', failed.length ? '\n  ' + failed.join('\n  ') : 'none')
log('console errors seen:', consoleLines.length ? '\n  ' + consoleLines.join('\n  ') : 'none')
await browser.close()
