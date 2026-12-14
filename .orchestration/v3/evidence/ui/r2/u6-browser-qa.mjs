// browser-qa (the skill's four phases) for U6 on the real API, read-only: Models (the held-chips line, the newcomer rule)
// and the Serve dialog's preflight. Any request that is not a GET fails the run.
// usage: node u6-browser-qa.mjs http://127.0.0.1:8740
import { chromium } from '/home/jashan/tacit-wt/v3-ui/web/node_modules/playwright/index.mjs'
import AxeBuilder from '/home/jashan/tacit-wt/v3-ui/web/node_modules/@axe-core/playwright/dist/index.mjs'
const BASE = process.argv[2] ?? 'http://127.0.0.1:8740'
const dir = '/home/jashan/tacit/.orchestration/v3/evidence/ui/r2/qa'
const MODEL = 'changh95/GR00T-N1.6-3B-p150'
const tags = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']
const t = () => new Date().toISOString().replace(/\.\d+Z$/, 'Z')
const log = (...a) => console.log(t(), ...a)
const browser = await chromium.launch()
const problems = []
const watch = (page, tag) => {
  page.on('console', (m) => m.type() === 'error' && problems.push(`${tag} console: ${m.text()}`))
  page.on('pageerror', (e) => problems.push(`${tag} pageerror: ${e.message}`))
  page.on('request', (r) => r.method() !== 'GET' && problems.push(`${tag} NOT A GET: ${r.method()} ${r.url()}`))
  page.on('response', (r) => r.status() >= 400 && problems.push(`${tag} ${r.status()} ${new URL(r.url()).pathname}`))
}
const ready = async (page) => {
  await page.getByTestId('catalog-table').waitFor({ timeout: 90000 })
  await page.getByTestId('running-table').waitFor({ timeout: 90000 })
  await page.getByTestId('free-chips').waitFor({ timeout: 30000 })
}

// ---- Phase 1: smoke, with Core Web Vitals (LCP, CLS from PerformanceObserver; INP from the Serve click's event timing)
{
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 1000 } })
  await ctx.addInitScript(() => {
    window.__cwv = { lcp: 0, cls: 0, inp: 0 }
    new PerformanceObserver((l) => l.getEntries().forEach((e) => (window.__cwv.lcp = e.startTime))).observe({ type: 'largest-contentful-paint', buffered: true })
    new PerformanceObserver((l) => l.getEntries().forEach((e) => !e.hadRecentInput && (window.__cwv.cls += e.value))).observe({ type: 'layout-shift', buffered: true })
    new PerformanceObserver((l) => l.getEntries().forEach((e) => e.interactionId && (window.__cwv.inp = Math.max(window.__cwv.inp, e.duration)))).observe({ type: 'event', buffered: true, durationThreshold: 16 })
  })
  const page = await ctx.newPage()
  watch(page, 'smoke')
  const t0 = Date.now()
  await page.goto(BASE + '/')
  await ready(page)
  log(`smoke: Models ready (catalog, running, held-chips line) in ${Date.now() - t0} ms`)
  await page.getByTestId(`serve-${MODEL}`).click()
  await page.getByTestId('serve-dialog').getByTestId('serve-preflight').waitFor()
  await page.waitForTimeout(800)
  log(`smoke: Core Web Vitals ${JSON.stringify(await page.evaluate(() => window.__cwv))} (ms, ms, score)`)
  await page.keyboard.press('Escape')
  await ctx.close()
}

// ---- Phase 2: interactions (read-only): every sidebar link loads its page; the keyboard through the Serve dialog
{
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 1000 } })
  const page = await ctx.newPage()
  watch(page, 'nav')
  await page.goto(BASE + '/')
  await ready(page)
  const links = await page.locator('nav a[href^="/"]').evaluateAll((as) => [...new Set(as.map((a) => a.getAttribute('href')))])
  const seen = []
  for (const href of links) {
    await page.goto(BASE + href)
    await page.waitForLoadState('networkidle', { timeout: 20000 }).catch(() => {})
    const h = await page.locator('h1').first().innerText().catch(() => '(no h1)')
    const notFound = await page.getByText(/not found|404/i).count()
    seen.push(`${href} → "${h.trim()}"${notFound ? ' (NOT FOUND?)' : ''}`)
  }
  log(`nav: ${links.length} links: ${seen.join('; ')}`)
  // keyboard: focus the Serve button, open with Enter, focus stays in the dialog, Escape closes and focus returns
  await page.goto(BASE + '/')
  await ready(page)
  const btn = page.getByTestId(`serve-${MODEL}`)
  await btn.focus()
  await page.keyboard.press('Enter')
  const dialog = page.getByTestId('serve-dialog')
  await dialog.getByTestId('serve-preflight').waitFor()
  const inDialog = []
  for (let i = 0; i < 14; i++) {
    await page.keyboard.press('Tab')
    inDialog.push(await page.evaluate(() => {
      const a = document.activeElement
      return `${a?.closest('[data-testid="serve-dialog"]') ? 'in' : 'OUT'}:${a?.getAttribute('data-testid') ?? a?.getAttribute('aria-label') ?? a?.textContent?.trim().slice(0, 20)}`
    }))
  }
  log(`keyboard: Enter on Serve opens the dialog; 14 Tabs: ${inDialog.join(' | ')}`)
  await page.keyboard.press('Escape')
  await dialog.waitFor({ state: 'hidden' })
  log(`keyboard: Escape closes it; focus back on: ${await page.evaluate(() => document.activeElement?.getAttribute('data-testid'))}`)
  await ctx.close()
}

// ---- Phase 3: three breakpoints, light and dark: Models (held-chips line) and the refused Serve dialog; overflow checks
for (const theme of ['light', 'dark']) {
  for (const [w, h] of [[375, 812], [768, 1024], [1440, 1000]]) {
    const ctx = await browser.newContext({ viewport: { width: w, height: h } })
    await ctx.addInitScript((th) => localStorage.setItem('tt-robotics-theme', th), theme)
    const page = await ctx.newPage()
    watch(page, `${theme}@${w}`)
    await page.goto(BASE + '/')
    await ready(page)
    await page.getByTestId('free-chips').scrollIntoViewIfNeeded()
    await page.waitForTimeout(400)
    const over = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)
    const line = await page.getByTestId('free-chips').evaluate((el) => ({ w: Math.round(el.getBoundingClientRect().width), right: Math.round(el.getBoundingClientRect().right), vw: window.innerWidth, overflow: el.scrollWidth > el.clientWidth + 1 }))
    await page.screenshot({ path: `${dir}/models-${theme}-${w}.png` })
    await page.getByTestId(`serve-${MODEL}`).scrollIntoViewIfNeeded()
    await page.getByTestId(`serve-${MODEL}`).click()
    const dialog = page.getByTestId('serve-dialog')
    await dialog.getByTestId('serve-preflight').waitFor()
    await page.waitForTimeout(400)
    const d = await page.evaluate(() => {
      const el = document.querySelector('[data-testid="serve-dialog"]')
      const r = el.getBoundingClientRect()
      const wide = [...el.querySelectorAll('*')].filter((x) => x.scrollWidth > x.clientWidth + 1 && getComputedStyle(x).overflowX === 'visible').length
      return { left: Math.round(r.left), right: Math.round(r.right), vw: window.innerWidth, scrollable: el.scrollHeight > el.clientHeight, overflowingChildren: wide }
    })
    await page.screenshot({ path: `${dir}/serve-refused-${theme}-${w}.png` })
    const a = await new AxeBuilder({ page }).withTags(tags).analyze()
    log(`${theme}@${w}: page overflow ${over}px; held-chips line ${JSON.stringify(line)}; dialog ${JSON.stringify(d)}; axe (dialog open) ${a.violations.length ? JSON.stringify(a.violations.map((v) => [v.id, v.nodes.length])) : 'clean'}`)
    await ctx.close()
  }
}

// ---- Phase 4: landmarks
{
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 1000 } })
  const page = await ctx.newPage()
  watch(page, 'landmarks')
  await page.goto(BASE + '/')
  await ready(page)
  const marks = await page.evaluate(() => [...document.querySelectorAll('main, nav, header, footer, aside, [role="main"], [role="navigation"], [role="banner"], [role="contentinfo"]')].map((e) => e.getAttribute('role') ?? e.tagName.toLowerCase()))
  const heads = await page.evaluate(() => [...document.querySelectorAll('h1, h2')].map((e) => `${e.tagName}:${e.textContent.trim().slice(0, 40)}`))
  log(`landmarks: ${marks.join(', ')}; headings: ${heads.join(' | ')}`)
  await ctx.close()
}
log('problems (console errors, 4xx/5xx, non-GET requests):', problems.length ? '\n  ' + problems.join('\n  ') : 'none')
await browser.close()
