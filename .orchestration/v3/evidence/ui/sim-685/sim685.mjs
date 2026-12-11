// 685.UI on main's real API (:8740, main 65ff49a): X-VLA's Sim tab (its /info only: the scene cannot give it what it
// needs, exit 7) and a full closed loop on the CPU reference server by its URL (no chip): 2 episodes, then 2 with the
// task check.
import { chromium } from '/home/jashan/tacit-wt/v3-ui/web/node_modules/playwright/index.mjs'
const BASE = 'http://127.0.0.1:8740', REF = 'http://127.0.0.1:21053', EV = process.argv[2]
const now = () => new Date().toISOString().slice(11, 19)
const log = (...a) => console.log(`[${now()}]`, ...a)
const browser = await chromium.launch()
for (const theme of ['light', 'dark']) {
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 1000 } })
  const page = await ctx.newPage()
  const errors = []
  page.on('console', (m) => m.type() === 'error' && errors.push(`${now()} ${m.text()}`))
  page.on('pageerror', (e) => errors.push(`${now()} ${e.message}`))
  await page.addInitScript((t) => localStorage.setItem('tt-robotics-theme', t), theme)
  const settle = () => page.waitForFunction(() => document.getAnimations().every((a) => a.playState !== 'running' || a.effect?.getComputedTiming().iterations === Infinity))
  const shot = async (name, sel) => { await settle(); if (sel) await page.evaluate((s) => document.querySelector(s)?.scrollIntoView({ block: 'start' }), sel); await page.waitForTimeout(300); await page.screenshot({ path: `${EV}/${name}-${theme}.png` }); log('screenshot', `${name}-${theme}`) }
  const final = () => page.waitForFunction(() => ['done', 'failed', 'cancelled'].includes(document.querySelector('[data-testid="job-view"]')?.getAttribute('data-status') ?? ''), null, { timeout: 10 * 60000 })

  if (theme === 'light') {
    // X-VLA: the scene cannot give it what it needs (exit 7): said, nothing ran
    await page.goto(`${BASE}/models/xvla-base-p150?tab=sim`)
    await page.getByTestId('sim-episodes').fill('1')
    await page.getByTestId('sim-run').click()
    const jv = page.getByTestId('job-view').first()
    await jv.waitFor({ timeout: 60000 })
    log('xvla command:', await jv.getByTestId('command').first().innerText())
    await final()
    log('xvla job:', await jv.getAttribute('data-status'), '| status:', (await page.getByTestId('job-status').innerText()).trim())
    if (await jv.getByTestId('failure-card').count()) log('xvla card:', (await jv.getByTestId('failure-card').innerText()).replace(/\s+/g, ' ').slice(0, 400))
    if (await page.getByTestId('sim-problems').count()) log('xvla problems:', (await page.getByTestId('sim-problems').innerText()).replace(/\n+/g, ' | ').slice(0, 400))
    log('xvla sim-result shown:', await page.getByTestId('sim-result').count())
    await shot('685-ui-real-xvla-cannot', '[data-testid="job-view"]')
  }

  // the CPU reference server by its URL, from Models
  await page.goto(`${BASE}/`)
  await page.getByTestId('policy-url').fill(REF)
  await page.getByTestId('policy-url-open').click()
  await page.getByTestId('model-url-note').waitFor({ timeout: 30000 })
  log(theme, 'url page:', page.url().replace(BASE, ''), '|', await page.getByTestId('model-url-note').innerText())
  const specCmd = page.getByTestId('page-model').getByTestId('command').first()
  await specCmd.waitFor({ timeout: 60000 })
  log(theme, 'spec:', await specCmd.innerText(), '|', (await page.getByTestId('page-model').innerText()).replace(/\s+/g, ' ').slice(0, 260))
  await page.getByTestId('model-tab-sim').click()
  await page.getByTestId('sim-episodes').fill('2')
  await page.getByTestId('sim-run').click()
  await page.getByTestId('job-view').first().waitFor({ timeout: 60000 })
  log(theme, 'sim command:', await page.getByTestId('job-view').first().getByTestId('command').first().innerText())
  await final()
  log(theme, 'sim job:', await page.getByTestId('job-view').first().getAttribute('data-status'))
  const r = page.getByTestId('sim-result')
  if (await r.count()) {
    log(theme, 'result:', (await r.innerText()).replace(/\s+/g, ' ').slice(0, 500))
    for (const row of await r.getByTestId('sim-runs').locator('tbody tr').all()) log('   episode:', (await row.innerText()).replace(/\s+/g, ' '))
    const v = r.getByTestId('sim-video')
    if (await v.count()) {
      const vi = await v.evaluate(async (el) => { await new Promise((res) => (el.readyState >= 1 ? res() : el.addEventListener('loadedmetadata', res, { once: true }))); return { src: el.currentSrc, w: el.videoWidth, h: el.videoHeight, d: el.duration } })
      log('   video:', JSON.stringify(vi))
    }
    await shot('685-ui-real-loop-smoke', '[data-testid="sim-result"]')
  }
  if (await page.getByTestId('job-view').first().getByTestId('failure-card').count()) log(theme, 'sim card:', (await page.getByTestId('job-view').first().getByTestId('failure-card').innerText()).replace(/\s+/g, ' ').slice(0, 400))

  if (theme === 'light') {
    // with the task check
    await page.getByTestId('sim-task-check').click()
    await page.getByTestId('sim-run').click()
    await page.waitForTimeout(1500)
    log('check command:', await page.getByTestId('job-view').first().getByTestId('command').first().innerText())
    await final()
    log('check job:', await page.getByTestId('job-view').first().getAttribute('data-status'))
    if (await r.count()) {
      if (await r.getByTestId('sim-checked').count()) log('checked:', await r.getByTestId('sim-checked').innerText())
      for (const row of await r.getByTestId('sim-runs').locator('tbody tr').all()) log('   episode:', (await row.innerText()).replace(/\s+/g, ' '))
      await shot('685-ui-real-loop-task-check', '[data-testid="sim-result"]')
    }
  }
  log(theme, 'console errors:', JSON.stringify(errors))
  await ctx.close()
}
await browser.close()
