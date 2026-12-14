import { chromium } from '/home/jashan/tacit-wt/v3-ui/web/node_modules/playwright/index.mjs'
import { execSync } from 'node:child_process'
/** Press Serve only on a model whose container runs: core then refuses it (already_running) before starting anything. */
const runs = (name) => execSync(`docker ps --filter name=^${name}$ --format '{{.Names}}'`).toString().trim() === name
const BASE = 'http://127.0.0.1:8740'
const dir = '/home/jashan/tacit/.orchestration/v3/evidence/ui'
const t = () => new Date().toISOString().replace(/\.\d+Z$/, 'Z')
const log = (...a) => console.log(t(), ...a)
const browser = await chromium.launch()
const ctx = await browser.newContext({ viewport: { width: 1440, height: 1000 } })
await ctx.grantPermissions(['clipboard-read', 'clipboard-write'], { origin: BASE })
const page = await ctx.newPage()
const consoleLines = []
page.on('console', (m) => m.type() === 'error' && consoleLines.push(`${m.text()} @ ${m.location().url}`))
page.on('pageerror', (e) => consoleLines.push(`pageerror: ${e.message}`))
const t0 = Date.now()
await page.goto(BASE + '/')
const rows = page.getByTestId('catalog-table').locator('tbody tr')
await rows.first().waitFor({ timeout: 60000 })
log(`opened / : title "${await page.getByTestId('page-title').textContent()}", catalog rows ${await rows.count()} after ${((Date.now() - t0) / 1000).toFixed(1)} s`)
for (const r of await rows.all()) {
  const id = (await r.getAttribute('data-testid')).replace('model-', '')
  const tag = (await r.getByTestId('tag-verified').count()) ? 'Verified' : 'Unverified'
  const action = (await r.locator('td').last().innerText()).trim()
  log(`  row ${id} | ${tag} | ${action.replace(/\s+/g, ' ')}`)
}
log(`  source: "${(await page.getByTestId('catalog-command').innerText()).replace(/\s+/g, ' ')}"`)
log(`running section: "${(await page.getByTestId('running-missing').innerText()).trim()}"`)
log(`stacks section: "${(await page.getByTestId('stacks-missing').innerText()).trim()}"`)
await page.screenshot({ path: `${dir}/675-ui-real-light.png` })
// filters
for (const [id, label] of [['catalog-role-policy', 'Policies'], ['catalog-role-perception', 'Perception'], ['catalog-role-all', 'All']]) {
  await page.getByTestId(id).click(); await page.waitForTimeout(300)
  log(`filter ${label}: ${await rows.count()} rows`)
}
await page.getByTestId('catalog-cached').click()
const tCached = Date.now()
const kept = await rows.count()
await page.waitForFunction(() => document.querySelectorAll('[data-testid="catalog-table"] tbody tr').length !== 11 && !document.querySelector('[data-testid="catalog-rows"][aria-busy="true"]'), null, { timeout: 60000 })
log(`On disk only: rows on screen while it loaded: ${kept}; loaded after ${((Date.now() - tCached) / 1000).toFixed(1)} s`)
log(`On disk only: ${await rows.count()} rows; command "${await page.getByTestId('catalog-command').getByTestId('command').innerText()}"`)
await page.getByTestId('catalog-cached').click()
const tAll = Date.now()
await page.getByTestId('catalog-all').click()
await page.waitForFunction(() => document.querySelector('[data-testid="catalog-command"] [data-testid="command"]')?.textContent?.includes('--all'), null, { timeout: 120000 })
log(`Other boards too: ${await rows.count()} rows after ${((Date.now() - tAll) / 1000).toFixed(1)} s; command "${await page.getByTestId('catalog-command').getByTestId('command').innerText()}"`)
await page.getByTestId('catalog-all').click()
// copy the source command
await page.getByTestId('catalog-command').getByRole('button', { name: /copy/i }).click()
log(`copied: "${await page.evaluate(() => navigator.clipboard.readText())}"`)
// serve a verified bundle: the command, no question; Serve -> this build cannot yet
await page.getByTestId('serve-changh95/GR00T-N1.6-3B-p150').click()
const dlg = page.getByTestId('serve-dialog')
await dlg.waitFor()
log(`Serve GR00T N1.6: command "${await dlg.getByTestId('command').innerText()}", confirmation shown: ${await page.getByTestId('serve-confirm').count() > 0}`)
// not pressed: POST /serve is on main now and would start GR00T N1.6 on a chip this card does not own
await page.screenshot({ path: `${dir}/675-ui-real-serve-light.png` })
await page.keyboard.press('Escape')
await page.getByTestId('serve-dialog').waitFor({ state: 'hidden' })
// the unverified bundle asks first; it already serves on chip 1, so core refuses before anything starts
if (!runs('tt-model-cohost-speech-blackhole-p150')) throw new Error('the speech co-host is not running: Serve would start it')
await page.getByTestId('serve-jashansinghTT/cohost-speech-blackhole').click()
await page.getByTestId('serve-confirm').waitFor()
log(`Serve the unverified speech co-host: Serve disabled until ticked: ${await page.getByTestId('serve-start').isDisabled()}`)
await page.getByTestId('serve-confirm').click()
await page.getByTestId('serve-start').click()
await page.getByTestId('serve-error').waitFor({ timeout: 60000 })
log(`  after ticking and Serve: "${(await page.getByTestId('serve-error').innerText()).replace(/\s+/g, ' ').trim()}"; job started: ${await page.getByTestId('job-view').count() > 0}`)
await page.screenshot({ path: `${dir}/676-ui-real-refusal-light.png` })
await page.keyboard.press('Escape')
await page.getByTestId('serve-dialog').waitFor({ state: 'hidden' })
// a verified bundle that already serves (X-VLA on chip 3): no question, the same refusal
if (!runs('tt-model-xvla-base-p150-default')) log('Serve X-VLA: skipped, its container is not running now, so Serve would start it on chip 3 (policy\'s)')
else {
await page.getByTestId('serve-changh95/xvla-base-p150').click()
log(`Serve X-VLA: command "${await page.getByTestId('serve-dialog').getByTestId('command').innerText()}", confirmation shown: ${await page.getByTestId('serve-confirm').count() > 0}`)
await page.getByTestId('serve-start').click()
await page.getByTestId('serve-error').waitFor({ timeout: 60000 })
log(`  after Serve: "${(await page.getByTestId('serve-error').innerText()).replace(/\s+/g, ' ').trim()}"; job started: ${await page.getByTestId('job-view').count() > 0}`)
await page.keyboard.press('Escape')
await page.getByTestId('serve-dialog').waitFor({ state: 'hidden' })
}
// keyboard: tab to the first Serve button, open with Enter, close with Escape
await page.goto(BASE + '/')
await rows.first().waitFor({ timeout: 60000 })
let reached = false
for (let i = 0; i < 60; i++) {
  await page.keyboard.press('Tab')
  const id = await page.evaluate(() => document.activeElement?.getAttribute('data-testid') ?? '')
  if (id.startsWith('serve-')) { reached = id; break }
}
await page.keyboard.press('Enter')
const opened = await page.getByTestId('serve-dialog').waitFor({ timeout: 3000 }).then(() => true, () => false)
await page.waitForTimeout(400) // a person reads before closing; Escape inside the opening fade is not taken
await page.keyboard.press('Escape')
const closed = await page.getByTestId('serve-dialog').waitFor({ state: 'hidden', timeout: 3000 }).then(() => true, () => false)
log(`keyboard: Tab reached ${reached}, Enter opened the dialog: ${opened}, Escape closed it: ${closed}, focus back on ${await page.evaluate(() => document.activeElement?.getAttribute('data-testid'))}`)
// dark
await page.evaluate(() => localStorage.setItem('tt-robotics-theme', 'dark'))
await page.reload()
await rows.first().waitFor({ timeout: 60000 })
await page.waitForTimeout(500)
await page.screenshot({ path: `${dir}/675-ui-real-dark.png` })
log(`dark: html data-vesper-theme=${await page.evaluate(() => document.documentElement.getAttribute('data-vesper-theme'))}`)
// a model page on this build
await page.goto(BASE + '/models/gr00t')
await page.getByTestId('model-status-missing').waitFor({ timeout: 15000 })
log(`/models/gr00t: "${(await page.getByTestId('model-status-missing').innerText()).trim()}"`)
// the reference app still where it moved
await page.goto(BASE + '/skills')
await page.getByTestId('page-skills').waitFor()
log(`/skills: title "${await page.getByTestId('page-title').textContent()}"`)
log('console errors seen:', consoleLines.length ? '\n  ' + consoleLines.join('\n  ') : 'none')
await browser.close()
