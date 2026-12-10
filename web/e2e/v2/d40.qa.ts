// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { CMD, axe, expect, shot, test } from './lib'

/**
 * DECISIONS 40, step 01's panel: a skill written without the language model says so, with the step's own re-run,
 * until step 01 runs again with the model answering. Driven by `tests/e2e/v2/test_done3_written_without_llm.py`
 * (QA_D40_SKILL, QA_D40_EXPECT=note|cleared) against its own app instance.
 */
test.skip(!process.env.QA_D40_SKILL, 'driven by test_done3_written_without_llm.py (QA_D40_SKILL)')

const NOTE = 'Written without the language model'

test('DECISIONS 40: step 01 says the skill was written without the language model until it runs with it', async ({ page }, info) => {
  const id = process.env.QA_D40_SKILL!
  const note = process.env.QA_D40_EXPECT !== 'cleared'
  await page.goto(`/skills/${id}`)
  const step = page.locator('#step-skill')
  await expect(step).toBeVisible()
  if (note) {
    await expect(step, 'the note on step 01').toContainText(NOTE)
    await expect(step.locator(CMD).first(), 'the way out is the step’s own command').toHaveText(`tt robotics demo skill process ${id}`)
    await expect(step.getByRole('button', { name: /run/i }).first(), 'and its re-run button').toBeVisible()
  } else {
    await expect(step).not.toContainText(NOTE)
    await expect(step, 'the usual summary').toContainText(/\d+ steps · 3D check/)
  }
  await shot(page, info, note ? 'skill-written-without-llm' : 'skill-rewritten-with-llm')
  await axe(page, info, note ? 'skill-written-without-llm' : 'skill-rewritten-with-llm')
})
