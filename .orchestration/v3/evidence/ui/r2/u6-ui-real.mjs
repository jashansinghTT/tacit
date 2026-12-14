// U6 on the real API, as a person, read-only: Models with no free chip (each chip's holder), the Serve dialog's
// preflight from core (the refusal, each holder, its stop command, Serve disabled), a holder's Stop opened then
// cancelled, the "try this" panel's rule against /first. Light and dark, axe on each state. Nothing is posted: any
// request that is not a GET fails the run.
// usage: node u6-ui-real.mjs http://127.0.0.1:8740
import { chromium } from '/home/jashan/tacit-wt/v3-ui/web/node_modules/playwright/index.mjs'
import AxeBuilder from '/home/jashan/tacit-wt/v3-ui/web/node_modules/@axe-core/playwright/dist/index.mjs'
const BASE = process.argv[2] ?? 'http://127.0.0.1:8740'
const dir = '/home/jashan/tacit/.orchestration/v3/evidence/ui/r2'
const MODEL = 'changh95/GR00T-N1.6-3B-p150'
const tags = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']
const t = () => new Date().toISOString().replace(/\.\d+Z$/, 'Z')
const log = (...a) => console.log(t(), ...a)
const text = async (l) => (await l.innerText()).replace(/\s+/g, ' ').trim()
const browser = await chromium.launch()
const problems = []
const axe = async (page, what) => {
  const r = await new AxeBuilder({ page }).withTags(tags).analyze()
  log(`  axe (${what}): ${r.violations.length ? JSON.stringify(r.violations.map((v) => ({ id: v.id, nodes: v.nodes.map((n) => n.target.join(' ')) }))) : 'no violations'}`)
}

// what the API says, as the page will read it
const api = await (await browser.newContext()).request
const pf = await (await api.get(`${BASE}/api/robotics/serve/preflight?model=${encodeURIComponent(MODEL)}`)).json()
log(`GET /api/robotics/serve/preflight?model=${MODEL}: ${JSON.stringify(pf)}`)
const first = await (await api.get(`${BASE}/api/robotics/first`)).json()
log(`GET /api/robotics/first: newcomer ${first.newcomer}; running ${JSON.stringify(first.running.map((g) => [g.name, g.chips, g.role, g.stack]))}; try ${JSON.stringify(first.try.map((x) => x.command))}; free_chips ${JSON.stringify(first.free_chips)}`)

for (const theme of ['light', 'dark']) {
  log(`=== ${theme}`)
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 1000 } })
  await ctx.addInitScript((th) => localStorage.setItem('tt-robotics-theme', th), theme)
  const page = await ctx.newPage()
  page.on('console', (m) => m.type() === 'error' && problems.push(`${theme} console: ${m.text()} @ ${m.location().url}`))
  page.on('pageerror', (e) => problems.push(`${theme} pageerror: ${e.message}`))
  page.on('request', (r) => r.method() !== 'GET' && problems.push(`${theme} NOT A GET: ${r.method()} ${r.url()}`))
  page.on('response', (r) => r.status() >= 400 && problems.push(`${theme} ${r.status()} ${r.request().method()} ${new URL(r.url()).pathname}`))
  await page.goto(BASE + '/')
  await page.getByTestId('catalog-table').waitFor({ timeout: 90000 })
  await page.getByTestId('running-table').waitFor({ timeout: 90000 })
  await page.getByTestId('free-chips').waitFor({ timeout: 30000 })
  await page.waitForTimeout(800)
  log(`Models: "${await text(page.getByTestId('free-chips'))}"; "try this" panel shown: ${(await page.getByTestId('models-try').count()) > 0} (first screen's newcomer: ${first.newcomer})`)
  await page.getByTestId('free-chips').scrollIntoViewIfNeeded()
  await page.screenshot({ path: `${dir}/u6-real-held-${theme}.png` })
  await axe(page, 'Models')

  await page.getByTestId(`serve-${MODEL}`).click()
  const dialog = page.getByTestId('serve-dialog')
  await dialog.getByTestId('serve-preflight').waitFor({ timeout: 30000 })
  await page.waitForTimeout(500)
  const box = dialog.getByTestId('serve-preflight')
  log(`Serve ${MODEL}: subtitle "${(await dialog.locator('p').first().innerText()).trim()}"`)
  log(`  preflight data-ok=${await box.getAttribute('data-ok')} data-reason=${await box.getAttribute('data-reason')}: "${await text(box)}"`)
  log(`  Serve enabled: ${await page.getByTestId('serve-start').isEnabled()}; Stop buttons: ${await dialog.locator('[data-testid^="preflight-stop-"]:not([data-testid^="preflight-stop-command-"])').count()}`)
  await page.screenshot({ path: `${dir}/u6-real-refused-${theme}.png` })
  await axe(page, 'Serve dialog, refused')
  // a holder's Stop opens the Stop dialog over it: read, then Cancel (chip 3 is core's: nothing is stopped)
  const holder = pf.holders.find((h) => h.stop)
  if (holder && (await dialog.getByTestId(`preflight-stop-${holder.name}`).count())) {
    await dialog.getByTestId(`preflight-stop-${holder.name}`).click()
    const stop = page.getByTestId('stop-dialog')
    await stop.waitFor()
    await page.waitForTimeout(400)
    log(`  Stop ${holder.name} from the preflight opens: "${(await text(stop)).slice(0, 300)}"`)
    if (theme === 'light') await page.screenshot({ path: `${dir}/u6-real-stop-from-preflight-${theme}.png` })
    await stop.getByRole('button', { name: 'Cancel' }).click()
    await stop.waitFor({ state: 'detached' })
    log('  cancelled; nothing was stopped')
  }
  await dialog.getByRole('button', { name: 'Cancel' }).click()
  await dialog.waitFor({ state: 'hidden' })
  await ctx.close()
}
log('problems (console errors, failed requests, non-GET requests):', problems.length ? '\n  ' + problems.join('\n  ') : 'none')
await browser.close()
