// lead's (1) on main's real API (2edb86c: core keeps a failed command's --json result): a dataset that does not fit reads
// "does not fit" with its fields; a failed check shows its CheckResult. Specs on disk (no chip) and X-VLA's /info only.
import { chromium } from '/home/jashan/tacit-wt/v3-ui/web/node_modules/playwright/index.mjs'
const BASE = 'http://127.0.0.1:8740', D = '/tmp/ui-686', EV = process.argv[2] ?? '/tmp/v3-ui-look'
const now = () => new Date().toISOString().slice(11, 19)
const log = (...a) => console.log(`[${now()}]`, ...a)
const browser = await chromium.launch()
for (const theme of ['light', 'dark']) {
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 1000 } })
  const page = await ctx.newPage()
  const errors = []
  page.on('console', (m) => m.type() === 'error' && errors.push(m.text()))
  page.on('pageerror', (e) => errors.push(e.message))
  await page.addInitScript((t) => localStorage.setItem('tt-robotics-theme', t), theme)
  const settle = () => page.waitForFunction(() => document.getAnimations().every((a) => a.playState !== 'running' || a.effect?.getComputedTiming().iterations === Infinity))
  await page.goto(`${BASE}/datasets`)
  await page.getByTestId('validate-on-disk').waitFor({ timeout: 60000 })
  await page.getByTestId('validate-on-disk').check()
  for (const [ds, spec] of [['ros2-mismatch.mcap', 'GR00T-N1.7-3B-p150'], ['lerobot-v21-mismatch', 'GR00T-N1.7-3B-p150']]) {
    await page.getByTestId('validate-path').fill(`${D}/${ds}`)
    await page.getByTestId('validate-spec').fill(`${D}/specs/${spec}`)
    await page.getByTestId('validate-run').click()
    const jv = page.getByTestId('section-validate').getByTestId('job-view')
    await page.waitForFunction(() => ['done', 'failed'].includes(document.querySelector('[data-testid="section-validate"] [data-testid="job-view"]')?.getAttribute('data-status') ?? ''), null, { timeout: 90000 })
    log(theme, ds, '| job', await jv.getAttribute('data-status'), '| status line:', (await page.getByTestId('job-status').innerText()).trim(), '| failure cards:', await page.getByTestId('section-validate').getByTestId('failure-card').count())
    const v = page.getByTestId('validation')
    if (await v.count()) {
      log('   verdict:', await v.getAttribute('data-ok'), '|', (await v.locator('.vesper-status-indicator').first().innerText()).trim())
      for (const r of await v.getByTestId('validation-errors').locator('tbody tr').all()) log('   not fit:', (await r.innerText()).replace(/\s+/g, ' ').slice(0, 200))
      if (await v.getByTestId('validation-tries').count()) log('   to try:', (await v.getByTestId('validation-tries').innerText()).replace(/\n+/g, ' | ').slice(0, 300))
    } else log('   no report shown; problems:', await page.getByTestId('validate-problems').count())
    if (ds === 'ros2-mismatch.mcap') { await settle(); await page.evaluate(() => document.querySelector('[data-testid="section-validate"] [data-testid="job-status"]')?.scrollIntoView({ block: 'start' })); await page.waitForTimeout(300); await page.screenshot({ path: `${EV}/686-ui-real-does-not-fit-${theme}.png` }) }
  }
  if (theme === 'light') {
    // a failed check now keeps its CheckResult: the wrong fields in the table, nothing sent
    await page.goto(`${BASE}/models/xvla-base-p150?tab=check`)
    await page.getByTestId('check-observation').waitFor()
    await page.getByTestId('check-observation').fill(JSON.stringify({ images: {}, state: { state: Array(25).fill(0) }, instruction: 'pick up the cup' }))
    await page.getByTestId('check-run-observation').click()
    const r = page.getByTestId('check-result')
    await r.waitFor({ timeout: 60000 })
    log('check: result ok =', await r.getAttribute('data-ok'), '|', (await r.innerText()).replace(/\s+/g, ' ').slice(0, 260))
    log('check: rows', (await r.getByTestId('check-errors').locator('tbody tr').allInnerTexts()).map((t) => t.replace(/\s+/g, ' ')).join(' || ').slice(0, 400))
    await settle(); await r.scrollIntoViewIfNeeded(); await page.waitForTimeout(300)
    await page.screenshot({ path: `${EV}/683-ui-real-check-result-kept-light.png` })
  }
  log(theme, 'console errors:', JSON.stringify(errors))
  await ctx.close()
}
await browser.close()
