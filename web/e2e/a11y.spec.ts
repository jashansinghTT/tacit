// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import AxeBuilder from '@axe-core/playwright'
import type { Locator, Page } from '@playwright/test'
import { test, expect } from './fixtures'

// axe (WCAG 2.2 AA) on every rebuilt route, light and dark (checklist 14). v1 legacy pages join as they
// are rebuilt; Box and the primitives gallery have their own runs in box.spec and primitives.spec.
const ROUTES: [string, string][] = [
  ['/', 'page-models'],
  ['/train', 'page-train'],
  ['/datasets', 'page-datasets'],
  ['/skills', 'page-skills'],
  ['/new', 'page-studio'],
  ['/new?source=sample', 'sample-list'],
  ['/new?source=webcam', 'live-capture'],
  ['/runs', 'page-runs'],
  ['/no-such-page', 'page-notfound'],
]

for (const theme of ['light', 'dark'] as const) {
  for (const [path, testId] of ROUTES) {
    test(`${path} has no axe violations (${theme})`, async ({ page }) => {
      await page.addInitScript((t) => localStorage.setItem('tt-robotics-theme', t), theme)
      await page.goto(path)
      await expect(page.getByTestId(testId)).toBeVisible()
      await page.waitForTimeout(500)
      const results = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']).analyze()
      expect(results.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(' ')).join(', ')}`)).toEqual([])
    })
  }
}

/** Presses Tab until `target` (or something inside it) has focus: it is in the tab order. */
async function tabTo(page: Page, target: Locator, max = 80) {
  for (let i = 0; i < max; i++) {
    if (await target.evaluate((el) => el === document.activeElement || el.contains(document.activeElement))) return
    await page.keyboard.press('Tab')
  }
  throw new Error(`${target} is not reachable with Tab`)
}

// design brief 11: a keyboard-only walk through New skill, its pipeline, Run, Copy and the log
test('keyboard only: New skill, its pipeline, run a step, copy a command, read its log', async ({ page, context }) => {
  test.setTimeout(90_000)
  await context.grantPermissions(['clipboard-read', 'clipboard-write'])
  await page.goto('/new?source=sample')
  await expect(page.getByTestId('sample-list')).toBeVisible()
  // pick the second sample with the arrow keys
  await tabTo(page, page.getByTestId('sample-list'))
  await page.keyboard.press('ArrowDown')
  await expect(page.getByTestId('sample-list').locator('input[type="radio"]').nth(1)).toBeChecked()
  await tabTo(page, page.getByTestId('new-title'))
  await page.keyboard.type('Keyboard walk')
  await tabTo(page, page.getByTestId('new-consent'))
  await page.keyboard.press('Space')
  await expect(page.getByTestId('new-consent').locator('input')).toBeChecked()
  await tabTo(page, page.getByTestId('new-start'))
  await page.keyboard.press('Enter')

  // the new skill's pipeline: step 01 at work, its command copied, its log opened and closed
  await expect(page.getByTestId('page-skill')).toBeVisible()
  await expect(page.getByTestId('page-title')).toHaveText('Keyboard walk')
  const skillStep = page.getByTestId('step-skill')
  await expect(skillStep).toHaveAttribute('data-status', /queued|running/)
  await tabTo(page, skillStep.getByTestId('command-copy'))
  await page.keyboard.press('Enter')
  await expect(skillStep.getByTestId('step-skill-command').getByRole('status')).toHaveText(/copied/)
  expect(await page.evaluate(() => navigator.clipboard.readText())).toMatch(/^tt robotics demo skill process sk_/)
  await tabTo(page, skillStep.getByTestId('log-full'))
  await page.keyboard.press('Enter')
  const modal = page.getByTestId('job-log-modal')
  await expect(modal).toBeVisible()
  await expect(modal.getByTestId('log-viewer')).toBeVisible()
  await page.keyboard.press('Escape')
  await expect(modal).toBeHidden()

  // Run on a processed skill's next step, from the keyboard
  await page.goto('/skills/sk_sort')
  const run = page.getByTestId('step-export-run')
  await tabTo(page, run, 120)
  await page.keyboard.press('Enter')
  await expect(page.getByTestId('step-export')).toHaveAttribute('data-status', /queued|running/)
})
