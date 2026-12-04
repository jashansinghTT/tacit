// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import AxeBuilder from '@axe-core/playwright'
import { test, expect, REAL } from './fixtures'

// The Box page (design brief 9): two cards of chips, every model, and the steps that serve them.

test('the box shows its cards, chips, models and serve steps', async ({ page }) => {
  await page.goto('/box')
  await expect(page.getByTestId('page-box')).toBeVisible()
  await expect(page.getByTestId('page-title')).toHaveText('Box')
  await expect(page.getByTestId('board').locator('section')).toHaveCount(2)
  for (const id of [0, 1, 2, 3]) await expect(page.getByTestId(`device-${id}`)).toBeVisible()
  await expect(page.getByTestId('device-0')).toContainText('chip 0')
  await expect(page.getByTestId('device-0')).toContainText('TEMP')
  await expect(page.getByTestId('models-table').locator('tbody tr')).toHaveCount(9)
  await expect(page.getByTestId('model-HaMeR')).toContainText('chip 0')
  await expect(page.getByTestId('model-gpt-oss-20b')).toContainText('21020')
  // setup, then one serve step per group, each with the backend's exact tt serve command
  const steps = page.getByTestId('serve-steps').locator('section[data-status]')
  await expect(steps).toHaveCount(5)
  if (REAL) {
    // the command shown is the backend's, verbatim (on the mock the API lives in the page)
    const pipeline = (await (await page.request.get('/api/pipeline')).json()) as { command: string }[]
    for (const [i, s] of pipeline.entries()) await expect(steps.nth(i).getByTestId('command').first()).toHaveText(s.command)
  }
  await expect(steps.nth(1).getByTestId('command')).toContainText('tt serve')
  await expect(steps.nth(1).getByTestId('command')).toContainText('--device-id 0')
})

test('a model row tells how to follow its log', async ({ page }) => {
  await page.goto('/box')
  await page.getByRole('button', { name: 'Logs for HaMeR, chip 0' }).click()
  const dialog = page.getByRole('dialog', { name: 'HaMeR logs' })
  await expect(dialog).toBeVisible()
  await expect(dialog.getByTestId('command')).toHaveText(/^tt model logs .+ --follow$/)
  await page.keyboard.press('Escape')
  await expect(dialog).toBeHidden()
})

test('a required group that is down is called out everywhere', async ({ page }) => {
  test.skip(REAL, 'mock switch')
  await page.addInitScript(() => localStorage.setItem('tt-robotics.mock.down', 'cohost-speech'))
  await page.goto('/box')
  await expect(page.getByTestId('box-alert')).toContainText('Speech on chip 1 is not serving')
  await expect(page.getByTestId('device-1')).toHaveAttribute('data-state', 'down')
  await expect(page.getByTestId('model-Whisper large-v3')).toContainText('Down')
  await expect(page.getByTestId('serve-steps').locator('section[data-status]').nth(2)).toContainText('Down')
  await expect(page.getByTestId('box-menu')).toContainText('6/9 models')
  await expect(page.getByTestId('nav-box')).toHaveAccessibleName('Box')
  await expect(page.getByTestId('nav-box')).toHaveAccessibleDescription('A model is down')
})

test('an optional group that is off is a note, not an alarm', async ({ page }) => {
  test.skip(REAL, 'mock switch')
  await page.addInitScript(() => localStorage.setItem('tt-robotics.mock.gr00t', 'down'))
  await page.goto('/box')
  await expect(page.getByTestId('box-optional')).toContainText('GR00T on chip 3 is not serving')
  await expect(page.getByTestId('box-alert')).toHaveCount(0)
  await expect(page.getByTestId('model-GR00T N1.7')).toContainText('Off')
  await expect(page.getByTestId('serve-steps').locator('section[data-status]').nth(4)).toContainText('Off')
})

test('an optional group that is booting reads as degraded, not as an error (DECISIONS 22)', async ({ page }) => {
  test.skip(REAL, 'mock switch')
  await page.addInitScript(() => localStorage.setItem('tt-robotics.mock.gr00t', 'booting'))
  await page.goto('/box')
  await expect(page.getByTestId('box-optional')).toContainText('GR00T on chip 3 is booting')
  await expect(page.getByTestId('box-optional')).toContainText('only the GR00T baseline waits')
  await expect(page.getByTestId('box-alert')).toHaveCount(0)
  await expect(page.getByTestId('device-3')).toHaveAttribute('data-state', 'booting')
  await expect(page.getByTestId('device-3')).toContainText('Optional')
  await expect(page.getByTestId('model-GR00T N1.7')).toContainText('Booting')
  await expect(page.getByTestId('serve-steps').locator('section[data-status]').nth(4)).toContainText('Booting')
  const menu = page.getByTestId('box-menu')
  await expect(menu).toContainText('8/9 models')
  await expect(menu).toHaveAccessibleName(/GR00T booting \(optional\)/)
  await menu.click()
  await expect(page.getByRole('menuitem', { name: /GR00T · chip 3 · booting \(optional\)/ })).toBeVisible()
  await page.keyboard.press('Escape')
  // amber, not red, on the sidebar
  await expect(page.getByTestId('nav-box')).toHaveAccessibleDescription('GR00T booting (optional)')
})

for (const theme of ['light', 'dark'] as const) {
  test(`the box page has no axe violations (${theme})`, async ({ page }) => {
    await page.addInitScript((t) => localStorage.setItem('tt-robotics-theme', t), theme)
    await page.goto('/box')
    await expect(page.getByTestId('models-table')).toBeVisible()
    await expect(page.getByTestId('serve-steps').locator('section[data-status]').first()).toBeVisible()
    const results = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']).analyze()
    expect(results.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(' ')).join(', ')}`)).toEqual([])
  })
}
