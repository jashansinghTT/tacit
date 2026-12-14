// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { test as base, expect, type Page, type TestInfo } from '@playwright/test'
import { existsSync, mkdirSync, writeFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import { homedir } from 'node:os'
import { dirname } from 'node:path'

/** A command block's code: labelled "Command", or "<step title> command" inside a step panel. */
export const CMD = 'code[aria-label$="command" i]'
/** Its copy button: "Copy command" or "Copy <step title> command". */
export const COPY = /^copy (.+ )?command$/i

/** True when the suite runs against the real app (anything but the in-app mock). */
export const REAL = !process.env.QA_MOCK
export const RUN_DIR = process.env.QA_RUN_DIR ?? '/tmp/tt-robotics-qa'

/** The routes (design brief 8.1, and v3's Models at `/`); `:skill` and `:lesson` are filled from the app's own links. */
export const ROUTES = [
  { path: '/', title: 'Models' },
  { path: '/skills', title: 'Skills' },
  { path: '/new', title: 'New skill' },
  { path: ':skill', title: '' }, // "Skills › <name>": the name varies
  { path: '/lessons', title: 'Lessons' },
  { path: ':lesson', title: '' },
  { path: '/runs', title: 'Runs' },
  { path: '/box', title: 'Box' },
] as const

/** Redirects that keep v1 links working (design brief 8.3). */
export const REDIRECTS: [string, RegExp][] = [
  ['/studio', /\/new$/],
  ['/models', /\/$/],
  ['/learn', /\/lessons$/],
  ['/team', /\/lessons\?tab=progress$/],
  ['/robot', /\/skills$/],
  ['/exchange', /\/skills$/],
  ['/library', /\/skills$/],
  ['/earnings', /\/skills$/],
  ['/home', /\/$/],
]

// Console noise that is not an app error (headless GPU and media quirks).
const IGNORED = [/GPU stall due to ReadPixels/i, /WebGL: INVALID_/i, /Automatic fallback to software WebGL/i, /AudioContext was not allowed to start/i]

export function themeOf(info: TestInfo): 'light' | 'dark' {
  return (info.project.metadata?.theme as 'light' | 'dark') ?? 'light'
}

/**
 * `test` with two automatic guards: no console errors or uncaught exceptions, and no request leaves the
 * app's origin (a plant box may be offline; fonts are self-hosted). The theme is set before first paint
 * through the same localStorage key the app's own theme script reads.
 */
export const test = base.extend<{ guard: { errors: string[]; foreign: string[] } }>({
  guard: [
    async ({ page, baseURL }, use, info) => {
      const theme = themeOf(info)
      await page.addInitScript((t) => {
        try {
          // once per tab, so a test can change the theme and see it survive a reload
          if (!sessionStorage.getItem('qa-theme-set')) {
            localStorage.setItem('tt-robotics-theme', t)
            sessionStorage.setItem('qa-theme-set', '1')
          }
        } catch {
          /* storage disabled: the system scheme decides */
        }
      }, theme)
      const origin = new URL(baseURL ?? 'http://127.0.0.1').origin
      const errors: string[] = []
      const foreign: string[] = []
      page.on('console', (m) => {
        if (m.type() === 'error' && !IGNORED.some((re) => re.test(m.text()))) errors.push(`${page.url()}: ${m.text()}`)
      })
      page.on('pageerror', (e) => errors.push(`pageerror on ${page.url()}: ${e.message}`))
      page.on('request', (r) => {
        const u = r.url()
        if (/^(data|blob):/.test(u)) return
        const o = new URL(u)
        const local = o.origin === origin || ((o.hostname === '127.0.0.1' || o.hostname === 'localhost') && o.port === new URL(origin).port)
        if (!local && !u.startsWith('ws')) foreign.push(u)
      })
      const g = { errors, foreign }
      await use(g)
      expect(g.foreign, 'requests that leave the box (fonts and assets must be self-hosted)').toEqual([])
      expect(g.errors, 'console errors').toEqual([])
    },
    { auto: true },
  ],
})

export { expect }

/** Fill `:skill` / `:lesson` from the first link the app shows; null when there is none. */
export async function resolvePath(page: Page, path: string): Promise<string | null> {
  if (!path.startsWith(':')) return path
  // on the real stack, a named skill: the newest one may be a test's own, deleted while another test opens it
  if (path === ':skill' && REAL && process.env.QA_SKILL_ID) return `/skills/${process.env.QA_SKILL_ID}`
  const from = path === ':skill' ? '/skills' : '/lessons'
  const re = path === ':skill' ? /^\/skills\/[a-z]{2,5}_[0-9a-z]+/ : /^\/lessons\/[a-z]{2,5}_[0-9a-z]+/
  await page.goto(from)
  await page.waitForLoadState('networkidle')
  const hrefs = await page.locator('a[href]').evaluateAll((as) => as.map((a) => a.getAttribute('href') ?? ''))
  const hit = hrefs.find((h) => re.test(h))
  return hit ? hit.match(re)![0] : null
}

/** A skill a test may write to: on the mock the first skill; on the real stack only the one QA names (QA_SKILL_ID). */
export async function writableSkill(page: Page): Promise<string | null> {
  if (!REAL) return resolvePath(page, ':skill')
  if (process.env.QA_SKILL_ID) return `/skills/${process.env.QA_SKILL_ID}`
  return null
}

/** Wait for every running animation and transition on the page to finish (fades, sheets, menus). */
export async function settle(page: Page) {
  // only finite ones: status dots pulse forever
  await page.evaluate(() =>
    Promise.all(
      document
        .getAnimations()
        .filter((a) => Number.isFinite(Number(a.effect?.getComputedTiming().endTime ?? Infinity)))
        .map((a) => a.finished.catch(() => undefined)),
    ),
  )
}

/** Full-page screenshot into the run's evidence folder: shots/<theme>/<name>-<width>.png. */
export async function shot(page: Page, info: TestInfo, name: string): Promise<string> {
  const w = page.viewportSize()?.width ?? 0
  const file = `${RUN_DIR}/shots/${themeOf(info)}/${name}-${w}.png`
  mkdirSync(dirname(file), { recursive: true })
  await settle(page) // never photograph a fade halfway (a review once reported a see-through drawer that way)
  // The shell is fixed and <main> scrolls inside it, so fullPage alone stops at the viewport: grow the viewport
  // to fit main's content for the picture (capped), then put it back.
  const size = page.viewportSize()
  const extra = await page.evaluate(() => {
    const m = document.querySelector('main#main') as HTMLElement | null
    return m ? Math.max(0, m.scrollHeight - m.clientHeight) : 0
  })
  if (size && extra > 0) await page.setViewportSize({ width: size.width, height: Math.min(size.height + extra, 8000) })
  await page.screenshot({ path: file, fullPage: true })
  if (size && extra > 0) await page.setViewportSize(size)
  return file
}

export function saveJson(info: TestInfo, name: string, data: unknown): string {
  const file = `${RUN_DIR}/data/${themeOf(info)}/${name}.json`
  mkdirSync(dirname(file), { recursive: true })
  writeFileSync(file, JSON.stringify(data, null, 2))
  return file
}

function axePath(): string {
  const candidates: string[] = []
  if (process.env.QA_AXE_JS) candidates.push(process.env.QA_AXE_JS)
  try {
    candidates.push(createRequire(import.meta.url).resolve('axe-core/axe.min.js'))
  } catch {
    /* not a dependency of this web app */
  }
  candidates.push(`${homedir()}/.cache/tt-robotics-qa/node_modules/axe-core/axe.min.js`)
  const hit = candidates.find((p) => existsSync(p))
  if (!hit) throw new Error('axe-core not found: npm install --prefix ~/.cache/tt-robotics-qa axe-core@4, or set QA_AXE_JS')
  return hit
}

type AxeResult = { violations: { id: string; impact: string | null; help: string; tags: string[]; nodes: { target: string[] }[] }[] }

/**
 * axe-core on the current page. WCAG 2.2 A/AA rules fail the test; best-practice findings are returned
 * for the rubric but do not fail it.
 */
export async function axe(page: Page, info: TestInfo, name: string) {
  await page.addScriptTag({ path: axePath() })
  const res = await page.evaluate(async () => {
    const w = window as unknown as { axe: { run: (ctx: Document, opts: object) => Promise<AxeResult> } }
    return w.axe.run(document, {
      runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa', 'best-practice'] },
      resultTypes: ['violations'],
    })
  })
  const summary = res.violations.map((v) => ({ id: v.id, impact: v.impact, help: v.help, wcag: v.tags.some((t) => /^wcag2/.test(t)), nodes: v.nodes.map((n) => n.target.join(' ')).slice(0, 8) }))
  saveJson(info, `axe-${name}`, summary)
  const wcag = summary.filter((v) => v.wcag)
  expect.soft(wcag, `axe WCAG violations on ${name}`).toEqual([])
  return summary.filter((v) => !v.wcag)
}

export async function noHorizontalOverflow(page: Page, where: string) {
  const o = await page.evaluate(() => {
    const el = document.scrollingElement ?? document.documentElement
    return { scroll: el.scrollWidth, client: el.clientWidth }
  })
  expect.soft(o.scroll, `horizontal page scroll on ${where} (${o.scroll} > ${o.client})`).toBeLessThanOrEqual(o.client + 1)
}

/** Every visible colour in a computed value with several layers (box-shadow lists, outlines). */
export function parseColors(s: string): [number, number, number, number][] {
  const out: [number, number, number, number][] = []
  for (const m of s.matchAll(/rgba?\([^)]*\)|color\(srgb[^)]*\)/g)) {
    const c = parseColor(m[0])
    if (c && c[3] > 0) out.push(c)
  }
  return out
}

/** sRGB colour from a computed CSS colour string (rgb/rgba/color(srgb …)), or null. */
export function parseColor(s: string): [number, number, number, number] | null {
  let m = s.match(/rgba?\(\s*([\d.]+)[ ,]+([\d.]+)[ ,]+([\d.]+)(?:\s*[,/]\s*([\d.]+%?))?\s*\)/)
  if (m) return [Number(m[1]), Number(m[2]), Number(m[3]), m[4] ? (m[4].endsWith('%') ? Number(m[4].slice(0, -1)) / 100 : Number(m[4])) : 1]
  m = s.match(/color\(srgb\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)(?:\s*\/\s*([\d.]+))?\)/)
  if (m) return [Number(m[1]) * 255, Number(m[2]) * 255, Number(m[3]) * 255, m[4] ? Number(m[4]) : 1]
  return null
}

function lum([r, g, b]: number[]): number {
  const f = (c: number) => {
    const x = c / 255
    return x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4
  }
  return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)
}

/** WCAG contrast ratio of a (possibly translucent) foreground over an opaque background. */
export function contrast(fg: number[], bg: number[]): number {
  const a = fg[3] ?? 1
  const mixed = [0, 1, 2].map((i) => fg[i] * a + bg[i] * (1 - a))
  const [l1, l2] = [lum(mixed), lum(bg)].sort((x, y) => y - x)
  return (l1 + 0.05) / (l2 + 0.05)
}

export function hex(c: number[] | null): string {
  return c ? '#' + c.slice(0, 3).map((x) => Math.round(x).toString(16).padStart(2, '0')).join('') : 'none'
}
