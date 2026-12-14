// (2) in the lead's one-chip slot, as a person on the Robotics pages: stop what holds the chip, a chip run from Train,
// serve the policy back from Models, then Bench quiet and loaded. Args: BASE CHIP HOLDER BUNDLE SERVED EVDIR [TASK]
import { chromium } from '/home/jashan/tacit-wt/v3-ui/web/node_modules/playwright/index.mjs'
const [BASE, CHIP, HOLDER, BUNDLE, SERVED, EV, TASK = 'cartpole'] = process.argv.slice(2)
const now = () => new Date().toISOString().slice(11, 19)
const log = (...a) => console.log(`[${now()}]`, ...a)
const browser = await chromium.launch()
const ctx = await browser.newContext({ viewport: { width: 1440, height: 1000 } })
const page = await ctx.newPage()
const errors = []
page.on('console', (m) => m.type() === 'error' && errors.push(`${now()} ${m.text()}`))
page.on('pageerror', (e) => errors.push(`${now()} ${e.message}`))
await page.addInitScript(() => localStorage.setItem('tt-robotics-theme', 'light'))
const settle = () => page.waitForFunction(() => document.getAnimations().every((a) => a.playState !== 'running' || a.effect?.getComputedTiming().iterations === Infinity))
const shot = async (name, sel) => {
  await settle()
  if (sel) await page.evaluate((s) => document.querySelector(s)?.scrollIntoView({ block: 'start' }), sel)
  await page.waitForTimeout(300)
  await page.screenshot({ path: `${EV}/${name}.png` })
  log('screenshot', name)
}
// navigate inside the app after the first load, as a person clicking through it (the mock keeps its state in the page)
let loaded = false
const go = async (path) => {
  if (!loaded) {
    await page.goto(`${BASE}${path}`)
    loaded = true
    return
  }
  await page.evaluate((p) => {
    history.pushState({}, '', p)
    dispatchEvent(new PopStateEvent('popstate'))
  }, path)
  await page.waitForTimeout(500)
}
const stage = process.env.STAGE ?? 'all'
const want = (s) => stage === 'all' || stage.split(',').includes(s)

if (want('stop')) {
  // 1. stop what holds the chip, from Models
  await go(`/`)
  await page.getByTestId(`stop-${HOLDER}`).click()
  const dlg = page.getByTestId('stop-dialog')
  log('stop dialog:', (await dlg.innerText()).replace(/\s+/g, ' ').slice(0, 240))
  await page.getByTestId('stop-start').click()
  await page.getByTestId('stop-done').waitFor({ timeout: 180000 })
  log('stopped:', await page.getByTestId('stop-done').innerText())
  await page.getByTestId('stop-close').click()
}

if (want('train')) {
  // 2. a chip run from Train on the freed chip
  await go(`/train`)
  await page.getByTestId(`chip-${CHIP}`).waitFor()
  log(`chip ${CHIP}:`, (await page.getByTestId(`chip-${CHIP}`).innerText()).replace(/\s+/g, ' '), '| free', await page.getByTestId(`chip-${CHIP}`).getAttribute('data-free'))
  await page.getByTestId(`task-${TASK}`).click()
  await page.getByTestId('backend-tt').check()
  const pick = page.getByTestId(`pick-chip-${CHIP}`).locator('input')
  if (!(await pick.isChecked())) await page.getByTestId(`pick-chip-${CHIP}`).click()
  log('chip picked:', await pick.isChecked())
  if (process.env.ITER) await page.getByTestId('train-iterations').fill(process.env.ITER)
  const note = await page.getByTestId('page-train').innerText()
  log('install note:', note.match(/The first run installs[^\n]*/)?.[0] ?? '(none)')
  await shot('680-ui-real-chip-form-light', '[data-testid="train-start"]')
  await page.getByTestId('train-start').click()
  const job = page.getByTestId('job-view').first()
  await job.waitFor({ timeout: 60000 })
  log('command:', await job.getByTestId('command').first().innerText())
  await page.waitForTimeout(15000)
  await shot('680-ui-real-chip-live-light', '[data-testid="job-view"]')
  await page.waitForFunction(() => ['done', 'failed', 'cancelled'].includes(document.querySelector('[data-testid="job-view"]')?.getAttribute('data-status') ?? ''), null, { timeout: 25 * 60000 })
  log('train job:', await job.getAttribute('data-status'))
  if (await page.getByTestId('train-done').count()) log('done:', await page.getByTestId('train-done').innerText())
  if (await job.getByTestId('failure-card').count()) log('card:', (await job.getByTestId('failure-card').innerText()).replace(/\s+/g, ' ').slice(0, 500))
  const lines = (await job.getByRole('log').innerText()).split('\n').filter((l) => /Install|Build|Fetch|chip|iteration|Trained|checkpoint|claim/i.test(l))
  log('log:', lines.slice(0, 6).join(' | '), ' ... ', lines.slice(-4).join(' | '))
  const first = page.getByTestId('runs-table').locator('tbody tr').first()
  log('run row:', (await first.innerText()).replace(/\s+/g, ' '))
  const runId = (await first.getAttribute('data-testid')).replace(/^run-/, '')
  await page.getByTestId(`open-run-${runId}`).click()
  const chart = page.getByTestId('run-detail').getByTestId('reward-chart').getByRole('img')
  if (await chart.count()) log('chart:', await chart.getAttribute('aria-label'))
  if (await page.getByTestId('run-checkpoint').count()) log('checkpoint:', await page.getByTestId('run-checkpoint').locator('input').inputValue())
  await shot('680-ui-real-chip-run-light', '[data-testid="run-detail"]')
  // playback of the checkpoint (the CPU simulator)
  await page.getByTestId('run-play').click()
  const pv = page.getByTestId('run-detail').getByTestId('job-view')
  await pv.waitFor({ timeout: 60000 })
  log('play command:', await pv.getByTestId('command').first().innerText())
  await page.waitForFunction(() => ['done', 'failed', 'cancelled'].includes(document.querySelector('[data-testid="run-detail"] [data-testid="job-view"]')?.getAttribute('data-status') ?? ''), null, { timeout: 10 * 60000 })
  log('play job:', await pv.getAttribute('data-status'))
  const sr = page.getByTestId('sim-result')
  if (await sr.count()) {
    log('playback:', (await sr.innerText()).replace(/\s+/g, ' ').slice(0, 300))
    const v = sr.getByTestId('sim-video')
    if (await v.count()) log('video src:', await v.getAttribute('src'))
    await shot('685-ui-real-chip-playback-light', '[data-testid="sim-result"]')
  }
  if (await pv.getByTestId('failure-card').count()) log('play card:', (await pv.getByTestId('failure-card').innerText()).replace(/\s+/g, ' ').slice(0, 400))
  // the chip is free again once the run ends (its claim released)
  await go(`/train`)
  await page.getByTestId(`chip-${CHIP}`).waitFor()
  log(`chip ${CHIP} after:`, (await page.getByTestId(`chip-${CHIP}`).innerText()).replace(/\s+/g, ' '))
}

if (want('serve')) {
  // 3. serve the policy back from Models
  await go(`/`)
  await page.getByTestId(`serve-${BUNDLE}`).click()
  log('serve dialog:', (await page.getByTestId('serve-dialog').innerText()).replace(/\s+/g, ' ').slice(0, 240))
  await page.getByTestId('serve-start').click()
  await page.getByTestId('serve-ready').waitFor({ timeout: 10 * 60000 })
  log('ready:', await page.getByTestId('serve-ready').innerText())
  await shot('676-ui-real-serve-back-light', '[data-testid="serve-ready"]')
  await page.getByTestId('serve-close').click()
}

if (want('bench')) {
  // 4. Bench, quiet and loaded side by side
  await go(`/models/${SERVED}?tab=bench`)
  await page.getByTestId('bench-n').waitFor()
  await page.getByTestId('bench-n').fill('50')
  // a Bench alone first, then one bounded Bench --load (quiet and loaded side by side)
  await page.getByTestId('bench-run').click()
  await page.waitForTimeout(1500)
  await page.waitForFunction(() => ['done', 'failed', 'cancelled'].includes(document.querySelector('[data-testid="job-view"]')?.getAttribute('data-status') ?? ''), null, { timeout: 5 * 60000 })
  log('bench alone:', await page.getByTestId('job-view').first().getAttribute('data-status'), '|', (await page.getByTestId('job-view').first().getByTestId('command').first().innerText()))
  if (await page.getByTestId('bench-quiet').count()) log('alone:', (await page.getByTestId('bench-quiet').innerText()).replace(/\s+/g, ' ').slice(0, 300))
  await shot('684-ui-real-bench-alone-light', '[data-testid="bench-result"]')
  await page.getByTestId('bench-load').click()
  await page.getByTestId('bench-run').click()
  await page.waitForTimeout(1500)
  const bj = page.getByTestId('job-view').first()
  await bj.waitFor({ timeout: 60000 })
  log('bench command:', await bj.getByTestId('command').first().innerText())
  await page.waitForFunction(() => ['done', 'failed', 'cancelled'].includes(document.querySelector('[data-testid="job-view"]')?.getAttribute('data-status') ?? ''), null, { timeout: 15 * 60000 })
  log('bench job:', await bj.getAttribute('data-status'))
  if (await page.getByTestId('bench-result').count()) {
    for (const id of ['bench-quiet', 'bench-loaded']) if (await page.getByTestId(id).count()) log(id, (await page.getByTestId(id).innerText()).replace(/\s+/g, ' ').slice(0, 400))
    for (const n of await page.getByTestId('bench-note').all()) log('note:', (await n.innerText()).slice(0, 200))
    await shot('684-ui-real-bench-loaded-light', '[data-testid="bench-result"]')
  }
  if (await bj.getByTestId('failure-card').count()) log('bench card:', (await bj.getByTestId('failure-card').innerText()).replace(/\s+/g, ' ').slice(0, 500))
}
log('console errors:', JSON.stringify(errors))
await browser.close()
