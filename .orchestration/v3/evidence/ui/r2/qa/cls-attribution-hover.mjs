// Which elements shift while Models loads and while the Serve dialog fills (browser-qa's CLS 0.26), read-only.
// usage: node cls-attribution.mjs http://127.0.0.1:8740 LABEL
import { chromium } from '/home/jashan/tacit-wt/v3-ui/web/node_modules/playwright/index.mjs'
const BASE = process.argv[2] ?? 'http://127.0.0.1:8740'
const label = process.argv[3] ?? ''
const browser = await chromium.launch()
const ctx = await browser.newContext({ viewport: { width: 1440, height: 1000 } })
await ctx.addInitScript(() => {
  window.__shifts = []
  const name = (n) => (n ? `${n.tagName?.toLowerCase() ?? '#text'}${n.dataset?.testid ? `[${n.dataset.testid}]` : ''}${n.id ? `#${n.id}` : ''} "${(n.textContent ?? '').trim().slice(0, 40)}"` : '?')
  new PerformanceObserver((l) =>
    l.getEntries().forEach((e) => window.__shifts.push({ t: Math.round(e.startTime), v: +e.value.toFixed(4), input: e.hadRecentInput, src: e.sources.map((s) => name(s.node)).slice(0, 3) })),
  ).observe({ type: 'layout-shift', buffered: true })
})
const page = await ctx.newPage()
page.on('request', (r) => r.method() !== 'GET' && console.log('NOT A GET', r.method(), r.url()))
await page.goto(BASE + '/')
await page.getByTestId('catalog-table').waitFor({ timeout: 90000 })
await page.getByTestId('running-table').waitFor({ timeout: 90000 })
await page.waitForTimeout(2500)
const load = await page.evaluate(() => window.__shifts.splice(0))
console.log(`${label} load: CLS ${load.filter((s) => !s.input).reduce((a, s) => a + s.v, 0).toFixed(4)}`)
for (const s of load) console.log(`  ${s.t} ms +${s.v}${s.input ? ' (after input)' : ''}: ${s.src.join(' | ')}`)
await page.getByTestId('serve-changh95/GR00T-N1.6-3B-p150').hover()
await page.waitForTimeout(Number(process.argv[4] ?? 0))
await page.getByTestId('serve-changh95/GR00T-N1.6-3B-p150').click()
await page.waitForTimeout(2500)
const dlg = await page.evaluate(() => window.__shifts.splice(0))
console.log(`${label} Serve dialog: CLS ${dlg.filter((s) => !s.input).reduce((a, s) => a + s.v, 0).toFixed(4)}`)
for (const s of dlg) console.log(`  ${s.t} ms +${s.v}${s.input ? ' (after input)' : ''}: ${s.src.join(' | ')}`)
await page.keyboard.press('Escape')
// the Box page's "not found" match
await page.goto(BASE + '/box')
await page.waitForTimeout(2500)
const hits = await page.getByText(/not found|404/i).allInnerTexts()
console.log(`${label} /box text matching /not found|404/: ${JSON.stringify(hits.map((h) => h.slice(0, 160)))}`)
await browser.close()
