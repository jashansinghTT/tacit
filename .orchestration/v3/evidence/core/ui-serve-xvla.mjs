// 676.UI human pass (core): stop X-VLA and serve it again from the Models page, watching the serve job's live log
// and its ready state. Run with node from anywhere:
//   BASE=http://127.0.0.1:8712 OUT=<dir> node ui-serve-xvla.mjs
// Uses the web app's own Playwright (web/node_modules) and the browsers in ~/.cache/ms-playwright.
import { createRequire } from 'node:module'
import { mkdirSync, writeFileSync, appendFileSync } from 'node:fs'

const require = createRequire('/home/jashan/tacit-wt/v3-core/web/package.json')
const { chromium } = require('playwright')
const BASE = process.env.BASE
const OUT = process.env.OUT
const MODEL = 'changh95/xvla-base-p150'
const ROW = 'xvla-base-p150'
mkdirSync(OUT, { recursive: true })
const LOG = `${OUT}/steps.txt`
const t = () => new Date().toISOString().replace(/\.\d+Z$/, 'Z')
const say = (s) => { const line = `${t()} ${s}`; console.log(line); appendFileSync(LOG, line + '\n') }
const tid = (id) => `[data-testid="${id}"]`

const browser = await chromium.launch()
const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } })
let n = 0
const shot = async (name) => { n += 1; const f = `${OUT}/${String(n).padStart(2, '0')}-${name}.png`; await page.screenshot({ path: f, fullPage: true }); say(`screenshot ${f}`) }

try {
  say(`open ${BASE}/`)
  await page.goto(`${BASE}/`)
  await page.waitForSelector(tid('page-models'))
  await page.waitForSelector(tid(`running-${ROW}`), { timeout: 60000 })
  say(`running row: ${(await page.locator(tid(`running-${ROW}`)).innerText()).replace(/\s+/g, ' ')}`)
  await shot('models-before')

  // Stop it from the Running table
  await page.click(tid(`stop-${ROW}`))
  await page.waitForSelector(tid('stop-dialog'))
  await shot('stop-dialog')
  say('press Stop')
  await page.click(tid('stop-start'))
  await page.waitForSelector(`${tid('stop-done')}, ${tid('stop-error')}`, { timeout: 300000 })
  say(`stop job: ${(await page.locator(tid('job-view')).first().innerText()).replace(/\s+/g, ' ').slice(0, 600)}`)
  await shot('stop-finished')
  if (await page.locator(tid('stop-error')).count()) throw new Error('the stop failed: see the screenshot')
  await page.click(tid('stop-close'))
  await page.waitForSelector(tid(`running-${ROW}`), { state: 'detached', timeout: 120000 })
  say('X-VLA is no longer in Running')

  // Serve it from the catalog
  await page.waitForSelector(tid(`serve-${MODEL}`), { timeout: 120000 })
  await page.click(tid(`serve-${MODEL}`))
  await page.waitForSelector(tid('serve-dialog'))
  if (await page.locator(tid('serve-confirm')).count()) {
    say('unverified bundle: tick "Serve this unverified bundle"')
    await page.check(tid('serve-confirm'))
  }
  await shot('serve-dialog')
  say('press Serve')
  await page.click(tid('serve-start'))
  const started = Date.now()
  let lastLines = -1
  let lastShot = 0
  while (Date.now() - started < 15 * 60 * 1000) {
    if (await page.locator(`${tid('serve-ready')}, ${tid('serve-error')}`).count()) break
    const view = page.locator(tid('job-view')).first()
    if (await view.count()) {
      const text = await view.innerText()
      const lines = text.split('\n').filter((l) => l.trim())
      if (lines.length !== lastLines) {
        say(`job log: ${lines.length} lines; last: ${lines.slice(-2).join(' | ').slice(0, 300)}`)
        lastLines = lines.length
      }
    }
    if (Date.now() - lastShot > 30000) { await shot('serve-running'); lastShot = Date.now() }
    await page.waitForTimeout(3000)
  }
  await shot('serve-finished')
  const ready = page.locator(tid('serve-ready'))
  if (await ready.count()) say(`ready: ${(await ready.innerText()).replace(/\s+/g, ' ')}`)
  else say(`not ready: ${(await page.locator(tid('serve-dialog')).innerText()).replace(/\s+/g, ' ').slice(0, 800)}`)
  writeFileSync(`${OUT}/serve-job.txt`, await page.locator(tid('job-view')).first().innerText())
  await page.click(tid('serve-close'))
  await page.waitForSelector(tid(`running-${ROW}`), { timeout: 120000 })
  say(`running row again: ${(await page.locator(tid(`running-${ROW}`)).innerText()).replace(/\s+/g, ' ')}`)
  await shot('models-after')
} catch (e) {
  say(`ERROR ${e.message}`)
  await shot('error')
  process.exitCode = 1
} finally {
  await browser.close()
}
