// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { axe, expect, resolvePath, saveJson, shot, test } from './lib'

/**
 * Design brief §9 for the trainee side (ui2): the Lessons page (who is learning, lesson cards, the Progress
 * tab) and the lesson player (steps rail, Watch/Practise, language, video with captions, the why, controls,
 * Ask the expert). Soft assertions: one run lists every gap.
 */
test('Lessons: who is learning first, lesson cards with progress, and a Progress tab', async ({ page }, info) => {
  await page.goto('/lessons')
  await page.waitForLoadState('networkidle')
  await expect(page.locator('header h1')).toContainText('Lessons')
  await expect.soft(page.getByRole('tab', { name: 'Lessons' }), 'tabs Lessons · Progress').toBeVisible()
  await expect.soft(page.getByRole('tab', { name: 'Progress' })).toBeVisible()
  await expect.soft(page.getByText(/who is learning/i).first(), 'the trainee is chosen first').toBeVisible()
  await expect.soft(page.locator('main').getByText(/\d+ steps? · \d+:\d\d/).first(), 'cards show steps · length in mono').toBeVisible()
  await expect.soft(page.getByRole('button', { name: /^(start|continue)\b/i }).or(page.getByRole('link', { name: /^(start|continue)\b/i })).first(), 'Start or Continue').toBeVisible()
  await shot(page, info, 'lessons')
  await page.getByRole('tab', { name: 'Progress' }).click()
  await expect.soft(page).toHaveURL(/tab=progress/)
  const table = page.getByRole('table').first()
  if (await table.count()) {
    for (const col of ['Trainee', 'Lesson', 'Quiz']) await expect.soft(table.getByRole('columnheader', { name: new RegExp(col, 'i') })).toBeVisible()
  } else {
    await expect.soft(page.getByText(/no progress|nobody|not started|no one/i).first(), 'an empty Progress says so').toBeVisible()
  }
  await shot(page, info, 'lessons-progress')
  await axe(page, info, 'lessons-progress')
})

test('lesson player: steps rail, Watch/Practise, language, video, why, controls, Ask the expert', async ({ page }, info) => {
  const path = await resolvePath(page, ':lesson')
  test.skip(!path, 'no lesson to open')
  await page.goto(path!)
  await page.waitForLoadState('networkidle')
  await expect(page.locator('header h1')).not.toBeEmpty()
  await expect.soft(page.getByRole('tab', { name: /watch/i }), 'Watch | Practise').toBeVisible()
  await expect.soft(page.getByRole('tab', { name: /practi[sc]e/i })).toBeVisible()
  await expect.soft(page.getByRole('combobox', { name: /language/i }).or(page.getByLabel(/language/i)).first(), 'a language choice').toBeVisible()
  await expect.soft(page.locator('video').first(), 'the video').toBeVisible()
  const rail = page.getByRole('navigation', { name: /steps/i }).or(page.getByRole('list', { name: /steps/i })).first()
  await expect.soft(rail, 'the steps rail').toBeVisible()
  await expect.soft(rail, 'steps numbered 01, 02 … in mono').toContainText(/0?1/)
  await expect.soft(page.getByText(/^why/i).first(), 'the expert’s why').toBeVisible()
  await expect.soft(page.getByRole('button', { name: /play|pause/i }).first(), 'play/pause is a labelled button').toBeVisible()
  const pressed = await page.locator('[aria-pressed]').count()
  expect.soft(pressed, 'overlay and speed toggles expose aria-pressed').toBeGreaterThan(0)
  await expect.soft(page.getByText(/ask the expert/i).first(), 'Ask the expert').toBeVisible()
  const langs = await page.locator('[lang]').evaluateAll((els) => els.map((e) => e.getAttribute('lang')))
  saveJson(info, 'lesson-player', { pressed, langs })
  await shot(page, info, 'lesson-player')
  await axe(page, info, 'lesson-player')
  await page.setViewportSize({ width: 1100, height: 900 })
  await expect.soft(page.getByRole('button', { name: /^ask\b/i }).first(), 'below 1440 Ask opens from the toolbar').toBeVisible()
  await shot(page, info, 'lesson-player')
})
