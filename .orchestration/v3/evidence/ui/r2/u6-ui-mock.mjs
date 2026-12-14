// U6 on the mock, as a person: the Serve dialog's preflight (refused, then after a stop the chip and port), Models with
// no free chip (served models, then a process tt did not start), the newcomer's three commands. Light and dark.
// usage: node u6-ui-mock.mjs http://127.0.0.1:5729   (a mock dev server of this worktree: VITE_TT_ROBOTICS_MOCK=1)
import { chromium } from '/home/jashan/tacit-wt/v3-ui/web/node_modules/playwright/index.mjs'
const BASE = process.argv[2] ?? 'http://127.0.0.1:5729'
const dir = '/home/jashan/tacit/.orchestration/v3/evidence/ui/r2'
const N16 = 'changh95/GR00T-N1.6-3B-p150'
const t = () => new Date().toISOString().replace(/\.\d+Z$/, 'Z')
const log = (...a) => console.log(t(), ...a)
const text = async (l) => (await l.innerText()).replace(/\s+/g, ' ').trim()
const browser = await chromium.launch()
const consoleLines = []

async function open(theme, switches = {}) {
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 1000 } })
  await ctx.addInitScript(([th, sw]) => {
    localStorage.setItem('tt-robotics-theme', th)
    for (const [k, v] of Object.entries(sw)) localStorage.setItem(k, v)
  }, [theme, switches])
  const page = await ctx.newPage()
  page.on('console', (m) => m.type() === 'error' && consoleLines.push(`${theme}: ${m.text()} @ ${m.location().url}`))
  page.on('pageerror', (e) => consoleLines.push(`${theme} pageerror: ${e.message}`))
  await page.goto(BASE + '/')
  await page.getByTestId('running-table').or(page.getByTestId('running-empty')).first().waitFor()
  await page.waitForTimeout(400)
  return { ctx, page }
}

async function stopFromDialog(page) {
  await page.getByTestId('stop-start').click()
  await page.getByTestId('stop-done').waitFor({ timeout: 20000 })
  log(`  Stop dialog: "${await text(page.getByTestId('stop-done'))}"`)
  await page.getByTestId('stop-close').click()
}

for (const theme of ['light', 'dark']) {
  log(`=== ${theme}`)
  // 1. every chip held by served models
  let { ctx, page } = await open(theme)
  log(`Models, no free chip: "${await text(page.getByTestId('free-chips'))}"`)
  log(`  "try this" panel shown: ${await page.getByTestId('models-try').count() > 0} (a model the user served through TT-Robotics runs)`)
  await page.getByTestId('free-chips').screenshot({ path: `${dir}/u6-mock-held-${theme}.png` })
  // 2. Serve with no free chip: the preflight refuses and names each holder
  await page.getByTestId(`serve-${N16}`).click()
  const dialog = page.getByTestId('serve-dialog')
  await dialog.getByTestId('serve-preflight').waitFor()
  await page.waitForTimeout(300)
  log(`Serve ${N16}: preflight "${await text(dialog.getByTestId('serve-preflight'))}"`)
  log(`  Serve button disabled: ${await page.getByTestId('serve-start').isDisabled()}`)
  await page.screenshot({ path: `${dir}/u6-mock-refused-${theme}.png` })
  // 3. Stop gr00t from the preflight; asked again: the chip and port
  await dialog.getByTestId('preflight-stop-gr00t').click()
  log(`  Stop from the preflight opens: "${await text(page.getByTestId('stop-dialog').locator('h2').first())}"`)
  await stopFromDialog(page)
  await dialog.locator('[data-testid="serve-preflight"][data-ok="true"]').waitFor()
  await page.waitForTimeout(300)
  log(`  preflight again: "${await text(dialog.getByTestId('serve-preflight'))}"; Serve disabled: ${await page.getByTestId('serve-start').isDisabled()}`)
  await page.screenshot({ path: `${dir}/u6-mock-ok-${theme}.png` })
  await page.getByTestId('serve-start').click()
  await page.getByTestId('serve-ready').waitFor({ timeout: 40000 })
  log(`  Serve: "${await text(page.getByTestId('serve-ready'))}"`)
  await ctx.close()

  // 4. a process tt did not start takes chip 3 when gr00t stops (tt-lab, v3 D42)
  ;({ ctx, page } = await open(theme, { 'tt-robotics.mock.foreign': '3' }))
  await page.getByTestId('chip-held-stop-3').click()
  await stopFromDialog(page)
  await page.getByTestId('chip-held-3').filter({ hasText: 'tt-lab' }).waitFor()
  log(`Models after gr00t stopped, tt-lab on chip 3: "${await text(page.getByTestId('free-chips'))}"; Stop on chip 3: ${await page.getByTestId('chip-held-stop-3').count()}`)
  await page.getByTestId('free-chips').screenshot({ path: `${dir}/u6-mock-held-foreign-${theme}.png` })
  await page.getByTestId(`serve-${N16}`).click()
  await page.getByTestId('serve-dialog').getByTestId('preflight-holder-tt-lab').waitFor()
  await page.waitForTimeout(300)
  log(`  Serve: "${await text(page.getByTestId('preflight-holder-tt-lab'))}"; Serve disabled: ${await page.getByTestId('serve-start').isDisabled()}`)
  await page.screenshot({ path: `${dir}/u6-mock-refused-foreign-${theme}.png` })
  await ctx.close()

  // 5. a newcomer's box: nothing of theirs runs
  ;({ ctx, page } = await open(theme, { 'tt-robotics.mock.robotics': 'empty' }))
  log(`Empty box: "${await text(page.getByTestId('models-try'))}"`)
  await page.screenshot({ path: `${dir}/u6-mock-try-${theme}.png` })
  await ctx.close()
}
log('console errors seen:', consoleLines.length ? '\n  ' + consoleLines.join('\n  ') : 'none')
await browser.close()
