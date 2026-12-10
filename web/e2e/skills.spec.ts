// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { test, expect, openReadySkill, REAL, writableSkillId } from './fixtures'

test('the skills table searches, filters and opens a skill', async ({ page }) => {
  await page.goto('/skills')
  await expect(page.getByTestId('page-skills')).toBeVisible()
  const rows = page.getByTestId('skills-table').locator('tbody tr[data-testid^="skill-row-"]')
  await expect(rows.first()).toBeVisible()
  const all = await rows.count()
  await page.getByTestId('skills-filter-processing').click()
  await expect(page.getByTestId('skills-filter-processing')).toHaveAttribute('aria-pressed', 'true')
  expect(await rows.count()).toBeLessThan(all)
  await page.getByTestId('skills-filter-all').click()
  await expect(rows).toHaveCount(all)
  if (!REAL) {
    await page.getByTestId('skills-search').locator('input').fill('bracket')
    await expect(rows).toHaveCount(1)
    await expect(rows.first()).toContainText('Kit an M6 bracket set')
    // the pipeline dots say where it stands, and Robot is its newest evaluation
    await expect(page.getByTestId('skill-row-sk_sort').getByRole('img', { name: /Pipeline: \d of 7 done/ })).toBeVisible()
    await expect(page.getByTestId('skill-robot-sk_sort')).toHaveText('97/100')
    await page.getByTestId('skills-search').locator('input').fill('')
  }
  await openReadySkill(page)
})

test('a skill can be renamed and deleted from its menu', async ({ page }) => {
  test.skip(REAL, 'writes mock data')
  await page.goto('/skills')
  await page.getByTestId('skill-menu-sk_valve').click()
  await page.getByRole('menuitem', { name: 'Rename' }).click()
  await page.getByTestId('rename-input').locator('input').fill('Open the coolant valve safely')
  await page.getByTestId('rename-save').click()
  await expect(page.getByTestId('skill-row-sk_valve')).toContainText('Open the coolant valve safely')
  await page.getByTestId('skill-menu-sk_valve').click()
  await page.getByRole('menuitem', { name: 'Delete' }).click()
  await expect(page.getByRole('dialog', { name: /Delete “Open the coolant valve safely”/ })).toBeVisible()
  await page.getByTestId('delete-confirm').click()
  await expect(page.getByTestId('skill-row-sk_valve')).toHaveCount(0)
})

test('the Lesson tab shows what trainees get: video, steps with their whys, work instruction and quiz', async ({ page }) => {
  const id = await openReadySkill(page)
  await page.getByTestId('skill-tab-lesson').click()
  await expect(page).toHaveURL(new RegExp(`/skills/${id}\\?tab=lesson`))
  await expect(page.getByTestId('skill-video')).toBeVisible()
  await expect(page.locator('[data-testid^="lesson-step-"]').first()).toBeVisible()
  await expect(page.getByTestId('lesson-sop')).toBeVisible()
  await expect(page.getByTestId('lesson-quiz-preview')).toBeVisible()
  await page.getByTestId('skill-video-view').getByText('3D').click()
  await expect(page.getByTestId('twin-viewer').or(page.getByText('This skill has no 3D twin.'))).toBeVisible({ timeout: 30_000 })
})

test('an expert can answer a drafted why by typing', async ({ page }) => {
  if (REAL) {
    // never write into demo data on the real stack: use a test ("QA ") skill
    const id = await writableSkillId(page)
    test.skip(!id, 'no test skill to write to on this box')
    await page.goto(`/skills/${id}?tab=answer`)
  } else {
    await openReadySkill(page)
    await page.getByTestId('skill-tab-lesson').click()
  }
  const open = page.locator('[data-testid^="answer-open-"]').first()
  test.skip((await open.count()) === 0, 'no drafted whys on this skill')
  const n = ((await open.getAttribute('data-testid')) ?? '').replace('answer-open-', '')
  await open.click()
  await page.getByTestId(`answer-text-${n}`).fill('Two feels different from three when you roll them.')
  await page.getByTestId(`answer-save-${n}`).click()
  await expect(page.getByTestId(`lesson-why-${n}`)).toHaveAttribute('data-source', 'expert', { timeout: REAL ? 60_000 : 10_000 })
})

// Use case 5: a supervisor audits a worker's run against the skill.
test('a supervisor audits a worker run against the skill', async ({ page }) => {
  test.setTimeout(REAL ? 600_000 : 60_000)
  if (REAL) {
    const id = await writableSkillId(page)
    test.skip(!id, 'no test skill to audit on this box')
    await page.goto(`/skills/${id}?tab=audit`)
  } else {
    await openReadySkill(page)
    await page.getByTestId('skill-tab-audit').click()
  }
  await page.getByTestId('audit-file').setInputFiles(new URL('../public/mock/samples/sort.mp4', import.meta.url).pathname)
  await page.getByTestId('step-audit').getByRole('textbox', { name: "Worker's name" }).fill('QA e2e worker')
  await page.getByTestId('step-audit-run').click()
  await expect(page.getByTestId('step-audit')).toHaveAttribute('data-status', /queued|running/)
  await expect(page.getByTestId('step-audit')).toHaveAttribute('data-status', 'done', { timeout: REAL ? 540_000 : 30_000 })
  await expect(page.getByTestId('audit-report')).toContainText('QA e2e worker')
  await expect(page.getByTestId('audit-narrative')).not.toBeEmpty()
  await expect(page.locator('[data-testid^="audit-step-"]').first()).toBeVisible()
})
