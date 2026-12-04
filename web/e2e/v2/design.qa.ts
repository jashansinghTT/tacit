// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { REAL, contrast, expect, hex, parseColor, parseColors, saveJson, test, themeOf } from './lib'

/**
 * The mechanical half of the design rubric (`evidence/qa/design-rubric.md`): what can be measured in the
 * browser. Each test name starts with the rubric id it backs. Values come from design brief sections 3-6.
 */
const CANVAS = { light: [248, 252, 251], dark: [5, 15, 14] } // stone-0: #f8fcfb / #050f0e

test('R-TOK-1 canvas colour, dot grid and color-scheme follow the theme', async ({ page }, info) => {
  const theme = themeOf(info)
  await page.goto('/')
  await expect(page.locator('html')).toHaveAttribute('data-vesper-theme', theme)
  const got = await page.evaluate(() => {
    const cs = getComputedStyle(document.documentElement)
    const body = getComputedStyle(document.body)
    let el: HTMLElement | null = document.querySelector('main#main')
    let dots = ''
    while (el && !dots) {
      const bi = getComputedStyle(el).backgroundImage
      if (bi && bi !== 'none') dots = bi
      el = el.parentElement
    }
    return { scheme: cs.colorScheme, bg: body.backgroundColor, htmlBg: cs.backgroundColor, dots }
  })
  saveJson(info, 'R-TOK-1', got)
  expect(got.scheme, 'color-scheme set, so scrollbars and video controls follow the theme').toContain(theme)
  const bg = parseColor(got.bg) ?? parseColor(got.htmlBg)
  expect(hex(bg)).toBe(hex(CANVAS[theme]))
  expect(got.dots, 'the dot-grid canvas behind the content').toMatch(/url\(/)
})

test('R-TYP-1 Inter Tight and IBM Plex Mono, self-hosted; no Geist or Instrument Serif', async ({ page }, info) => {
  await page.goto('/')
  await page.evaluate(() => document.fonts.ready)
  const got = await page.evaluate(() => {
    const families = new Set<string>()
    const loaded: string[] = []
    document.fonts.forEach((f) => {
      families.add(f.family.replace(/["']/g, ''))
      if (f.status === 'loaded') loaded.push(f.family.replace(/["']/g, ''))
    })
    const code = document.querySelector('code, .font-vesper-mono, [class*="mono"]')
    return {
      body: getComputedStyle(document.body).fontFamily,
      mono: code ? getComputedStyle(code).fontFamily : null,
      families: Array.from(families),
      loaded: loaded,
    }
  })
  saveJson(info, 'R-TYP-1', got)
  expect(got.body).toMatch(/Inter Tight/)
  expect(got.families.join(','), 'IBM Plex Mono is registered').toMatch(/IBM Plex Mono/)
  expect(got.families.join(','), 'old fonts are gone').not.toMatch(/Geist|Instrument Serif/)
  expect(got.loaded.join(','), 'Inter Tight actually loads').toMatch(/Inter Tight/)
})

test('R-SHL-1 shell metrics: sidebar 240 / rail 76 / drawer, header 64, footer 48', async ({ page }, info) => {
  const out: Record<string, unknown> = {}
  for (const [width, expectNav] of [[1440, 240], [1100, 76], [800, 0]] as const) {
    await page.setViewportSize({ width, height: 900 })
    await page.goto('/')
    await page.waitForLoadState('networkidle')
    const nav = page.getByRole('navigation', { name: 'Main' })
    const box = (await nav.isVisible()) ? await nav.boundingBox() : null
    const header = await page.locator('header').first().boundingBox()
    const footer = await page.locator('footer').first().boundingBox()
    out[width] = { nav: box?.width ?? 0, header: header?.height, footer: footer?.height }
    if (expectNav) expect(Math.round(box?.width ?? 0), `sidebar width at ${width}px`).toBe(expectNav)
    else expect(box === null || box.width === 0 || box.x < 0, `below 1024px the sidebar is a drawer, hidden until opened`).toBeTruthy()
    expect(Math.round(header!.height), 'header height').toBe(64)
    expect(Math.round(footer!.height), 'footer height').toBe(48)
  }
  saveJson(info, 'R-SHL-1', out)
})

test('R-SHL-2 one box-status control and the theme switcher in the header; Mock tag only on the mock', async ({ page }) => {
  await page.goto('/')
  const header = page.locator('header').first()
  await expect(header.getByRole('button', { name: /models|box offline/i }).first(), 'the box menu sits where Open WebUI puts its model selector').toBeVisible()
  await expect(header.getByRole('button', { name: /dark/i }).or(header.getByRole('radio', { name: /dark/i })).first(), 'ThemeSwitcher').toBeVisible()
  if (REAL) await expect(header.getByText(/mock data/i)).toHaveCount(0)
  else await expect(header.getByText(/mock data/i)).toBeVisible()
  await expect(header.getByRole('button', { name: /reset/i }), 'no hardware reset in TT-Robotics (brief 6)').toHaveCount(0)
})

test('R-TYP-2 buttons are uppercase mono by CSS, sentence case in the DOM', async ({ page }, info) => {
  const rows: { text: string; transform: string; font: string }[] = []
  for (const path of ['/', '/new', '/box', '/runs']) {
    await page.goto(path)
    await page.waitForLoadState('networkidle')
    rows.push(
      ...(await page.locator('button:visible, a.vesper-button:visible').evaluateAll((els) =>
        els
          .filter((e) => (e.textContent ?? '').trim().length > 2 && e.className.toString().includes('vesper-button'))
          .map((e) => ({ text: (e.textContent ?? '').trim(), transform: getComputedStyle(e).textTransform, font: getComputedStyle(e).fontFamily })),
      )),
    )
  }
  saveJson(info, 'R-TYP-2', rows)
  expect(rows.length, 'Vesper buttons are in use').toBeGreaterThan(0)
  for (const r of rows) {
    expect(r.transform, `"${r.text}" is uppercased by CSS`).toBe('uppercase')
    expect(r.font, `"${r.text}" is mono`).toMatch(/Plex Mono|monospace/)
    if (/[a-z]/i.test(r.text) && r.text.length > 4) expect(r.text, `"${r.text}" is sentence case in the DOM (screen readers read it)`).not.toBe(r.text.toUpperCase())
  }
})

test('R-A11Y-1 the focus ring has at least 3:1 contrast on the page', async ({ page }, info) => {
  const theme = themeOf(info)
  await page.goto('/')
  const samples: { el: string; ring: string; ratio: number }[] = []
  for (let i = 0; i < 12; i++) {
    await page.keyboard.press('Tab')
    const s = await page.evaluate(() => {
      const el = document.activeElement as HTMLElement | null
      if (!el || el === document.body) return null
      const cs = getComputedStyle(el)
      const shadow = cs.boxShadow !== 'none' ? cs.boxShadow : ''
      const outline = cs.outlineStyle !== 'none' && parseFloat(cs.outlineWidth) > 0 ? cs.outlineColor : ''
      return { el: `${el.tagName.toLowerCase()} ${(el.textContent ?? el.getAttribute('aria-label') ?? '').trim().slice(0, 30)}`, shadow, outline }
    })
    if (!s) continue
    const ring = [s.outline, s.shadow].filter(Boolean).join(', ')
    const best = Math.max(0, ...parseColors(ring).map((c) => contrast(c, CANVAS[theme])))
    samples.push({ el: s.el, ring, ratio: Math.round(best * 100) / 100 })
  }
  saveJson(info, 'R-A11Y-1', samples)
  expect(samples.length).toBeGreaterThan(3)
  for (const s of samples) expect(s.ratio, `focus indicator on ${s.el} (${s.ring || 'none'})`).toBeGreaterThanOrEqual(3)
})

test('R-THM-1 the theme choice persists across a reload', async ({ page }, info) => {
  const other = themeOf(info) === 'light' ? 'dark' : 'light'
  await page.goto('/')
  const sw = page.locator('header').first().getByRole('button', { name: new RegExp(other, 'i') }).or(page.locator('header').first().getByRole('radio', { name: new RegExp(other, 'i') })).first()
  await expect(sw, 'ThemeSwitcher in the header').toBeVisible()
  await sw.click()
  await expect(page.locator('html')).toHaveAttribute('data-vesper-theme', other)
  expect(await page.evaluate(() => localStorage.getItem('tt-robotics-theme'))).toBe(other)
  await page.reload()
  await expect(page.locator('html'), 'set before first paint by the theme script').toHaveAttribute('data-vesper-theme', other)
})

test('R-MOT-1 reduced motion stops pulses and spinners', async ({ page }, info) => {
  await page.emulateMedia({ reducedMotion: 'reduce' })
  const found: { cls: string; duration: string }[] = []
  for (const path of ['/', '/runs', '/box']) {
    await page.goto(path)
    await page.waitForLoadState('networkidle')
    found.push(
      ...(await page.locator('.animate-pulse, .animate-spin, [class*="vesper-status-indicator"]').evaluateAll((els) =>
        els.map((e) => ({ cls: e.className.toString().slice(0, 80), duration: getComputedStyle(e).animationDuration })),
      )),
    )
  }
  saveJson(info, 'R-MOT-1', found)
  for (const f of found) {
    const secs = Math.max(...f.duration.split(',').map((d) => parseFloat(d) * (d.trim().endsWith('ms') ? 0.001 : 1)))
    expect(secs, `${f.cls} animates under reduced motion (${f.duration})`).toBeLessThanOrEqual(0.001)
  }
})

test('R-LAY-1 content is one centred column no wider than 60rem on pipeline and forms', async ({ page }, info) => {
  await page.goto('/new')
  await page.waitForLoadState('networkidle')
  const got = await page.evaluate(() => {
    const main = document.querySelector('main#main') as HTMLElement
    const r = main.getBoundingClientRect()
    // walk down full-width wrappers to the first block narrower than main: that is the content column
    let el: HTMLElement | null = main
    for (let depth = 0; el && depth < 6; depth++) {
      const kids = Array.from(el.children) as HTMLElement[]
      const narrower = kids.find((k) => k.getBoundingClientRect().width > 0 && k.getBoundingClientRect().width < r.width - 2)
      if (narrower) {
        el = narrower
        break
      }
      el = kids.find((k) => k.getBoundingClientRect().width > 0) ?? null
    }
    const c = el?.getBoundingClientRect()
    return { widest: c?.width ?? 0, mainLeft: r.left, mainRight: r.right, colLeft: c?.left ?? 0, colRight: c?.right ?? 0 }
  })
  saveJson(info, 'R-LAY-1', got)
  expect(got.widest, 'a content column was found').toBeGreaterThan(0)
  expect(got.widest, 'column max 60rem (960px)').toBeLessThanOrEqual(961)
  const leftGap = got.colLeft - got.mainLeft
  const rightGap = got.mainRight - got.colRight
  expect(Math.abs(leftGap - rightGap), 'the column is centred').toBeLessThan(40)
})
