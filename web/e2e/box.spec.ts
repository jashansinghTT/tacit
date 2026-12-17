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

test("the reference app's models nobody started are not down: no alarm, the chips say not started and what runs on them (tacit#9)", async ({ page }) => {
  test.skip(REAL, 'mock switch')
  // only X-VLA, served with `tt robotics serve` on chip 0; `demo up` never ran
  await page.addInitScript(() => localStorage.setItem('tt-robotics.mock.robotics', 'xvla'))
  await page.goto('/box')
  const note = page.getByTestId('box-not-started')
  await expect(note).toContainText("The reference app's models are not started (tt robotics demo up has not run here): nothing is down.")
  await expect(note).toContainText('Chip 0 runs changh95/xvla-base-p150.')
  await expect(note).toContainText('tt robotics demo up serves them once chip 0 is free; the Robotics pages (Models, Train, Datasets) do not need them.')
  // the app itself runs (the Models page says so): only its models are not started
  await expect(note).not.toContainText('reference app is not started')
  await expect(page.getByTestId('box-alert')).toHaveCount(0)
  await expect(page.getByTestId('box-optional')).toHaveCount(0)
  for (const id of [0, 1, 2, 3]) await expect(page.getByTestId(`device-${id}`)).toHaveAttribute('data-state', 'not_started')
  await expect(page.getByTestId('device-0-held')).toHaveText('Runs changh95/xvla-base-p150')
  await expect(page.getByTestId('model-HaMeR')).toContainText('Not started')
  await expect(page.getByTestId('page-box')).toContainText("reference app's models not started")
  const steps = page.getByTestId('serve-steps').locator('section[data-status]')
  await expect(steps.nth(1)).toContainText('Not started · chip 0 runs changh95/xvla-base-p150')
  await expect(steps.nth(2)).toContainText('Not started')
  await expect(page.getByTestId('serve-steps').locator('section[data-status="failed"]')).toHaveCount(0)
  // nothing red or amber around it: no dot on Box, a grey "Not started" in the header, no model count in the footer
  await expect(page.getByTestId('nav-box')).not.toHaveAttribute('aria-describedby', /.+/)
  await expect(page.getByTestId('box-menu')).toContainText('Not started')
  await expect(page.getByTestId('box-menu')).toHaveAccessibleName(/Reference app's models not started/)
  await expect(page.getByTestId('footer-stats')).toContainText('---')
  // the Models page still shows the policy that runs, and the app that runs: the two pages do not contradict
  await page.goto('/')
  await expect(page.getByTestId('running-table')).toContainText('changh95/xvla-base-p150')
  await expect(page.getByTestId('app-line')).toContainText('Reference app: running at')
  await expect(page.getByTestId('nav-box')).not.toHaveAttribute('aria-describedby', /.+/)
})

test('a group someone asked for that stopped is down; the groups nobody asked for are only not started (tacit#9)', async ({ page }) => {
  test.skip(REAL, 'mock switch')
  // X-VLA on chip 0 (`tt robotics serve`), `serve --stack reference` started speech alone and it stopped; no `demo up`
  await page.addInitScript(() => {
    localStorage.setItem('tt-robotics.mock.robotics', 'xvla')
    localStorage.setItem('tt-robotics.mock.down', 'cohost-speech')
  })
  await page.goto('/box')
  await expect(page.getByTestId('box-alert')).toContainText('Speech on chip 1 is not serving')
  await expect(page.getByTestId('device-1')).toHaveAttribute('data-state', 'down')
  const note = page.getByTestId('box-not-started')
  await expect(note).toContainText('Vision on chip 0, LLM on chip 2, GR00T on chip 3 are not started (nobody asked for them), so they are not down.')
  await expect(note).toContainText('Chip 0 runs changh95/xvla-base-p150.')
  await expect(note).toContainText('tt robotics demo up serves them once chip 0 is free')
  // right under the red alert, the note must not say that nothing is down
  await expect(note).not.toContainText('nothing is down')
  await expect(page.getByTestId('page-box')).toContainText('0/3 models answering')
  await expect(page.getByTestId('box-menu')).toHaveAccessibleName(/Speech down, Vision, LLM, GR00T not started/)
  await expect(page.getByTestId('nav-box')).toHaveAccessibleDescription('A model is down')
})

for (const theme of ['light', 'dark'] as const) {
  test(`a box whose reference app's models were never started has no axe violations (${theme})`, async ({ page }) => {
    test.skip(REAL, 'mock switch')
    await page.addInitScript((t) => {
      localStorage.setItem('tt-robotics-theme', t)
      localStorage.setItem('tt-robotics.mock.robotics', 'xvla')
    }, theme)
    await page.goto('/box')
    await expect(page.getByTestId('box-not-started')).toBeVisible()
    await expect(page.getByTestId('serve-steps').locator('section[data-status]').first()).toBeVisible()
    const results = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']).analyze()
    expect(results.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(' ')).join(', ')}`)).toEqual([])
  })

  test(`the box page has no axe violations (${theme})`, async ({ page }) => {
    await page.addInitScript((t) => localStorage.setItem('tt-robotics-theme', t), theme)
    await page.goto('/box')
    await expect(page.getByTestId('models-table')).toBeVisible()
    await expect(page.getByTestId('serve-steps').locator('section[data-status]').first()).toBeVisible()
    const results = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']).analyze()
    expect(results.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(' ')).join(', ')}`)).toEqual([])
  })
}
