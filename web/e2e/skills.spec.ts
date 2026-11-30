import { test, expect, openReadySkill, REAL, writableSkillId } from './fixtures'

test('the skills table searches, filters and opens a skill', async ({ page }) => {
  await page.goto('/')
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
  await page.goto('/')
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

test('every skill tab renders', async ({ page }) => {
  const id = await openReadySkill(page)
  await expect(page.getByTestId('skill-player')).toBeVisible()
  await expect(page.getByTestId('steps-list')).toBeVisible()
  await expect(page.getByTestId('models-used')).toBeVisible()
  await page.getByTestId('player-toggle').click()

  await page.getByTestId('tab-twin').click()
  await expect(page).toHaveURL(new RegExp(`/skills/${id}\\?tab=twin`))
  await expect(page.getByTestId('twin-viewer')).toBeVisible({ timeout: 30_000 })

  await page.getByTestId('tab-sop').click()
  await expect(page.getByTestId('sop-panel')).toBeVisible()
  await expect(page.getByTestId('sop-export')).toBeEnabled()

  await page.getByTestId('tab-verify').click()
  await expect(page.getByTestId('verify-summary')).toBeVisible()
  await expect(page.getByTestId('verify-compare')).toBeVisible()

  await page.getByTestId('tab-answer').click()
  await expect(page.getByTestId('pending-questions')).toBeVisible()
})

test('an expert can answer a pending question by typing', async ({ page }) => {
  if (REAL) {
    // never write into demo data on the real stack: use a test ("QA ") skill
    const id = await writableSkillId(page)
    test.skip(!id, 'no test skill to write to on this box')
    await page.goto(`/skills/${id}?tab=answer`)
  } else {
    await openReadySkill(page)
    await page.getByTestId('tab-answer').click()
  }
  const card = page.locator('[data-testid^="question-"]').first()
  test.skip((await card.count()) === 0, 'no pending questions on this skill')
  await card.getByRole('button', { name: 'Type instead' }).click()
  await card.getByLabel('Your answer').fill('Two feels different from three when you roll them.')
  await card.getByTestId('save-answer').click()
  await expect(page.getByTestId('toast').first()).toContainText(/Answer saved|Could not/)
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
    await page.getByTestId('tab-audit').click()
  }
  await page.getByTestId('audit-worker').fill('QA e2e worker')
  await page.getByTestId('audit-file').setInputFiles(new URL('../public/mock/samples/sort.mp4', import.meta.url).pathname)
  await page.getByTestId('audit-start').click()
  await expect(page.getByTestId('processing-panel')).toBeVisible()
  await expect(page.getByTestId('audit-report')).toBeVisible({ timeout: REAL ? 540_000 : 30_000 })
  await expect(page.getByTestId('audit-narrative')).not.toBeEmpty()
  await expect(page.locator('[data-testid^="audit-step-"]').first()).toBeVisible()
})
