// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { mkdirSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { test, expect, REAL, studioUrl } from './fixtures'

// Screenshots of every route in light and dark, for design review. They go to TT_ROBOTICS_SHOTS_DIR
// (default test-results/screenshots/<mock|real>/), never into tracked files.
const out = (process.env.TT_ROBOTICS_SHOTS_DIR ?? fileURLToPath(new URL(`../test-results/screenshots/${REAL ? 'real' : 'mock'}/`, import.meta.url))).replace(/\/?$/, '/')
mkdirSync(out, { recursive: true })

const ROUTES: [string, string, string][] = [
  ['models', '/', 'page-models'],
  ['train', '/train', 'page-train'],
  ['datasets', '/datasets', 'page-datasets'],
  ['skills', '/skills', 'page-skills'],
  ['new-skill', '/new', 'page-studio'],
  ['skill', '/skills/sk_sort', 'page-skill'],
  ['lessons', '/lessons', 'page-learn'],
  ['lesson', '/lessons/sk_sort', 'page-lesson'],
  ['runs', '/runs', 'page-runs'],
  ['box', '/box', 'page-box'],
  ['notfound', '/no-such-page', 'page-notfound'],
  // mock builds only: every step panel state
  ['primitives', '/_primitives', 'page-primitives'],
]

/** The shell is fixed to the viewport and <main> scrolls, so grow the viewport to fit the page. */
async function fullHeight(page: import('@playwright/test').Page) {
  const h = await page.evaluate(() => {
    const main = document.getElementById('main')
    return main ? main.scrollHeight + (window.innerHeight - main.clientHeight) : document.body.scrollHeight
  })
  await page.setViewportSize({ width: 1440, height: Math.min(Math.max(h, 900), 4000) })
  await page.waitForTimeout(400)
}

for (const theme of ['light', 'dark'] as const) {
  for (const [name, path, testId] of ROUTES) {
    test(`screenshot ${name} (${theme})`, async ({ page }) => {
      test.skip(REAL && (path.includes('sk_sort') || path === '/_primitives'), 'mock only')
      await page.addInitScript((t) => localStorage.setItem('tt-robotics-theme', t), theme)
      await page.goto(path)
      await expect(page.getByTestId(testId)).toBeVisible()
      await page.waitForTimeout(2000)
      await fullHeight(page)
      await page.screenshot({ path: `${out}${name}-${theme}.png` })
    })
  }
}

test('screenshot a live capture', async ({ page }) => {
  test.setTimeout(REAL ? 180_000 : 60_000)
  await page.goto(studioUrl('screenshot capture'))
  await page.getByTestId('capture-start').click()
  // On the real stack a question needs the backend to close a step; screenshot either way.
  if (REAL) await page.getByTestId('coach-question').first().waitFor({ timeout: 90_000 }).catch(() => undefined)
  else await expect(page.getByTestId('coach-question').first()).toBeVisible({ timeout: 30_000 })
  await page.waitForTimeout(2000)
  await page.screenshot({ path: `${out}studio-live.png` })
  await page.getByTestId('capture-stop').click()
  // Stop opens the skill's pipeline with step 01 at work
  await expect(page.getByTestId('page-skill')).toBeVisible({ timeout: 60_000 })
  await expect(page.getByTestId('step-skill')).toHaveAttribute('data-status', /queued|running|done/)
  await page.waitForTimeout(3000)
  await page.screenshot({ path: `${out}studio-processing.png` })
})
