import { chromium } from '/home/jashan/tacit-wt/v3-ui/web/node_modules/playwright/index.mjs'
import AxeBuilder from '/home/jashan/tacit-wt/v3-ui/web/node_modules/@axe-core/playwright/dist/index.mjs'
const BASE = 'http://127.0.0.1:8740'
const EV = '/home/jashan/tacit/.orchestration/v3/evidence/ui'
const now = () => new Date().toISOString().slice(11, 19)
const log = (...a) => console.log(`[${now()}]`, ...a)
const browser = await chromium.launch()
const tags = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']
for (const theme of ['light', 'dark']) {
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 1000 } })
  const page = await ctx.newPage()
  const errors = []
  page.on('console', (m) => m.type() === 'error' && errors.push(m.text()))
  await page.addInitScript((t) => localStorage.setItem('tt-robotics-theme', t), theme)
  // a real run, opened, with a playback
  await page.goto(`${BASE}/train`)
  await page.getByTestId('open-run-tr_20261210-202106-cartpole').click()
  await page.getByTestId('run-detail').getByTestId('reward-chart').waitFor()
  await page.getByTestId('run-play').click()
  await page.getByTestId('sim-result').waitFor({ timeout: 120000 })
  await page.waitForTimeout(500)
  const a = await new AxeBuilder({ page }).withTags(tags).analyze()
  log(theme, 'run detail + playback axe violations:', JSON.stringify(a.violations.map((v) => ({ id: v.id, tags: v.tags, nodes: v.nodes.map((n) => [n.target.join(' '), n.html.slice(0, 300)]) }))))
  // the Sim tab of a served policy: POST /sim with a model is 501 on main
  await page.goto(`${BASE}/models/xvla-base-p150`)
  await page.getByRole('tab', { name: 'Sim' }).click()
  const run = page.getByRole('button', { name: /run/i }).first()
  log('sim button:', await run.innerText())
  await run.click()
  const missing = page.locator('[data-testid$="-missing"]')
  await missing.first().waitFor({ timeout: 20000 })
  log(theme, 'sim tab:', (await missing.first().innerText()).replace(/\s+/g, ' '))
  const b = await new AxeBuilder({ page }).withTags(tags).analyze()
  log(theme, 'sim tab axe violations:', JSON.stringify(b.violations.map((v) => v.id)))
  if (theme === 'light') await page.screenshot({ path: `${EV}/685-ui-real-sim-tab-501-light.png` })
  log(theme, 'console errors:', JSON.stringify(errors))
  await ctx.close()
}
await browser.close()
