// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { axe, expect, REAL, saveJson, shot, test, writableSkill } from './lib'

/**
 * Watch (DECISIONS 38, brief 8.2) on a real evaluation: an evaluated episode re-runs as it was evaluated (same split,
 * seed, variation, noise and policy) and the backend says whether the replay matches the counted trial. QA watches a
 * failed episode of the policy, the one most worth seeing. Real stack only, on QA_SKILL_ID (a skill whose eval step
 * has finished).
 */
test('Watch: a failed evaluated episode replays and the backend says it is the one that was counted', async ({ page }, info) => {
  test.skip(!REAL, 'replays through the real simulator')
  const where = await writableSkill(page)
  test.skip(!where, 'set QA_SKILL_ID to a skill whose evaluation has finished')
  test.setTimeout(6 * 60_000)
  await page.goto(where!)
  const step = page.locator('#step-eval')
  await expect(step).toBeVisible()
  const toggle = step.locator('h3 [aria-expanded]').first()
  if ((await toggle.count()) && (await toggle.getAttribute('aria-expanded')) === 'false') await toggle.click()
  const watch = step.locator('[data-testid^="watch-target-"]').first()
  await expect(watch, 'a failed policy episode has Watch').toBeVisible({ timeout: 30_000 })
  const label = await watch.getAttribute('aria-label')
  await watch.click()
  const dialog = page.getByTestId('watch-episode')
  await expect(dialog).toBeVisible()
  await expect(dialog.getByRole('heading', { name: /^watch seed \d+/i }).or(dialog.getByText(/^watch seed \d+/i)).first()).toBeVisible()
  const evaluated = (await dialog.getByTestId('watch-evaluated').textContent())?.trim()
  const verdict = dialog.getByTestId('watch-verdict')
  await expect(verdict, 'the backend compares the replay with the evaluated row').toBeVisible({ timeout: 5 * 60_000 })
  const line = (await dialog.getByTestId('watch-line').textContent())?.trim()
  const said = (await verdict.textContent())?.trim()
  saveJson(info, 'watch', { label, evaluated, line, verdict: said })
  await shot(page, info, 'watch-episode')
  await axe(page, info, 'watch-episode')
  expect(said, 'the replay is the episode that was counted').toMatch(/this is the episode that was counted/i)
  expect(line, 'and it failed again, as evaluated').toMatch(/^The replay failed/)
})
