// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import AxeBuilder from '@axe-core/playwright'
import type { Page } from '@playwright/test'
import { test, expect, REAL } from './fixtures'

// Lessons and the Lesson player on Vesper (design brief checklist 11), against the mock backend.
// The real-stack lesson flow is e2e/learn.spec.ts (its own config).
test.skip(REAL, 'mock data only: the seeded lessons, trainees and quiz answers')

const LESSON = '/lessons/sk_sort'
// The seeded quiz for sk_sort (lib/mock/data.ts quizSort): the right choice of each question.
const RIGHT = ['The last two letters of the kit number on the work order', 'It is the wrong variant', 'Two']

async function asTrainee(page: Page, name: string | null, theme: 'light' | 'dark' = 'light') {
  // Once per test: a reload keeps whatever the page itself stored since.
  await page.addInitScript(
    ([n, t]) => {
      if (sessionStorage.getItem('e2e.seeded')) return
      sessionStorage.setItem('e2e.seeded', '1')
      localStorage.setItem('tt-robotics-theme', t!)
      if (n) localStorage.setItem('tt-robotics.trainee', n)
      else localStorage.removeItem('tt-robotics.trainee')
    },
    [name, theme],
  )
}

async function axe(page: Page) {
  const results = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']).analyze()
  return results.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(' ')).join(', ')}`)
}

test.describe('Lessons', () => {
  test('a trainee picks their name once; the cards show their progress and one primary action', async ({ page }) => {
    await asTrainee(page, null)
    await page.goto('/lessons')
    await expect(page.getByTestId('page-learn')).toBeVisible()
    await expect(page.getByTestId('page-title')).toHaveText('Lessons')
    const cards = page.getByTestId('lesson-grid').locator(':scope > li')
    await expect(cards).toHaveCount(3)
    // Nobody chosen: no progress, every lesson reads Start.
    await expect(page.getByTestId('lesson-card-sk_sort').getByTestId('lesson-card-state')).toHaveText('Not started')

    await page.getByTestId('trainee-select').click()
    await page.getByRole('option', { name: 'Sam Okafor' }).click()
    await expect(page.getByTestId('lesson-card-sk_sort').getByTestId('lesson-card-state')).toHaveText('4 of 6 steps practised')
    await expect(page.getByTestId('lesson-open-sk_sort')).toHaveText('Continue')
    await expect(page.getByTestId('lesson-open-sk_valve')).toHaveText('Start')
    // Exactly one primary action: the lesson to pick up next, and it says so in words.
    await expect(page.locator('[data-testid^="lesson-open-"].vesper-button-primary')).toHaveCount(1)
    await expect(page.getByTestId('lesson-up-next')).toHaveCount(1)
    await expect(page.locator('li:has([data-testid="lesson-up-next"]) [data-testid^="lesson-open-"]')).toHaveClass(/vesper-button-primary/)

    // A new name, remembered across a reload.
    await page.getByTestId('trainee-select').click()
    await page.getByRole('option', { name: 'Add a name…' }).click()
    await page.getByRole('textbox', { name: 'Who is learning?' }).fill('  Dana   Reyes ')
    await page.getByTestId('trainee-save').click()
    await expect(page.getByTestId('trainee-select')).toContainText('Dana Reyes')
    await page.reload()
    await expect(page.getByTestId('trainee-select')).toContainText('Dana Reyes')
    await expect(page.getByTestId('lesson-open-sk_sort')).toHaveText('Start')
  })

  test('Progress lists everyone, one line per person and lesson, and filters to the trainee', async ({ page }) => {
    await asTrainee(page, 'Ana Souza')
    await page.goto('/lessons?tab=progress')
    const table = page.getByTestId('progress-table')
    await expect(table).toBeVisible()
    await expect(table.locator('tbody tr')).toHaveCount(7)
    await expect(table.locator('tbody tr').filter({ hasText: 'Lena Vogel' })).toContainText('Passed')
    await page.getByTestId('progress-me').click()
    await expect(table.locator('tbody tr')).toHaveCount(2)
    await expect(table.locator('tbody tr').first()).toContainText('Ana Souza')
    // The tab is in the URL, so the old /team link lands here.
    await page.getByTestId('lessons-tab-lessons').click()
    await expect(page).toHaveURL(/\/lessons$/)
    await page.goto('/team')
    await expect(page).toHaveURL(/\/lessons\?tab=progress$/)
    await expect(page.getByTestId('progress-table')).toBeVisible()
  })
})

test.describe('Lesson player', () => {
  test('watch: the rail, narration with captions, the step text with its why, and the way through', async ({ page }) => {
    await asTrainee(page, 'Sam Okafor')
    await page.goto(LESSON)
    await expect(page.getByTestId('page-title')).toHaveText('Kit an M6 bracket set')
    await expect(page.getByRole('link', { name: 'Lessons' }).first()).toBeVisible()
    await expect(page.getByTestId('lesson-title')).toHaveText('Kit an M6 bracket set')
    await expect(page.getByTestId('trainee-current')).toHaveText('Sam Okafor')
    await expect(page.getByTestId('rail-step-1')).toHaveAttribute('aria-current', 'step')
    await expect(page.getByTestId('rail-practised')).toHaveText('4/6 practised')
    await expect(page.getByTestId('step-title')).toHaveText('Read the work order')
    await expect(page.getByTestId('why-quote')).toHaveAttribute('data-source', 'expert')
    await expect(page.getByTestId('lesson-safety')).toContainText('long edge')

    // Narration speaks the intro or the step, with captions under the video.
    await expect(page.getByTestId('captions')).not.toBeEmpty({ timeout: 10_000 })
    await expect(page.getByTestId('narration-state')).not.toBeEmpty()
    await page.getByTestId('narration-toggle').click()
    await expect(page.getByTestId('captions')).toHaveCount(0)

    // Speed and overlays are toggles with their state exposed.
    await page.getByTestId('speed-0.5').click()
    await expect(page.getByTestId('speed-0.5')).toHaveAttribute('aria-pressed', 'true')
    await expect(page.getByTestId('layer-gaze')).toHaveAttribute('aria-pressed', 'true')
    await page.getByTestId('layer-gaze').click()
    await expect(page.getByTestId('layer-gaze')).toHaveAttribute('aria-pressed', 'false')

    // Next, the keyboard and the rail all move through the steps; the last one leads to the quiz.
    await page.getByTestId('step-next').click()
    await expect(page.getByTestId('rail-step-2')).toHaveAttribute('aria-current', 'step')
    await page.getByTestId('step-title').click()
    await page.keyboard.press('ArrowRight')
    await expect(page.getByTestId('rail-step-3')).toHaveAttribute('aria-current', 'step')
    await page.getByTestId('rail-step-6').click()
    await expect(page.getByTestId('step-next')).toHaveText('Take the quiz')
    await page.getByTestId('step-next').click()
    await expect(page.getByTestId('quiz')).toBeVisible()
    await expect(page.getByTestId('rail-quiz')).toHaveAttribute('aria-current', 'step')
  })

  test('ask the expert: the answer streams in with its sources, and a source opens its step', async ({ page }) => {
    await asTrainee(page, 'Sam Okafor')
    await page.goto(LESSON)
    await expect(page.getByTestId('tutor-suggestion')).toHaveCount(3)
    await page.getByTestId('tutor-input').fill('Why does the bracket rock in slot A?')
    await page.getByTestId('tutor-send').click()
    await expect(page.getByTestId('tutor-question')).toContainText('Why does the bracket rock')
    const answer = page.getByTestId('tutor-answer').last()
    await expect(answer).toHaveAttribute('data-status', 'done', { timeout: 15_000 })
    await expect(page.getByTestId('tutor-answer-text').last()).toContainText('wrong variant')
    await page.getByTestId('tutor-source').filter({ hasText: 'Step 3' }).click()
    await expect(page.getByTestId('rail-step-3')).toHaveAttribute('aria-current', 'step')
  })

  test('practise: the name is asked once, then the camera scores the match with one hint at a time', async ({ page }) => {
    await asTrainee(page, null)
    await page.goto(LESSON)
    await expect(page.getByTestId('trainee-current')).toHaveText('Nobody chosen')
    await page.getByTestId('mode-practise').click()
    await expect(page.getByTestId('practice-stage')).toHaveAttribute('data-state', 'idle')
    await page.getByTestId('practice-start').click()
    // No name yet: the dialog asks, and the camera starts once a name is chosen.
    const modal = page.getByTestId('trainee-modal')
    await expect(modal).toBeVisible()
    await modal.getByTestId('trainee-select').click()
    await page.getByRole('option', { name: 'Ravi Iyer' }).click()
    await expect(modal).toBeHidden()
    await expect(page.getByTestId('trainee-current')).toHaveText('Ravi Iyer')
    await expect(page.getByTestId('practice-stage')).toHaveAttribute('data-state', 'live', { timeout: 15_000 })
    await expect(page.getByTestId('match-score')).toHaveText(/^\d+%$/, { timeout: 15_000 })
    await expect(page.getByTestId('practice-hint')).toBeVisible({ timeout: 15_000 })
    await page.getByTestId('practice-stop').click()
    await expect(page.getByTestId('practice-stage')).toHaveAttribute('data-state', 'idle')
  })

  test('quiz: a wrong answer is explained; a pass is saved under the trainee and shows in Progress', async ({ page }) => {
    await asTrainee(page, 'Dana Reyes')
    await page.goto(LESSON)
    await page.getByTestId('rail-quiz').click()
    const submit = page.getByTestId('quiz-submit')
    await expect(submit).toBeDisabled()
    // First try: one wrong.
    await page.getByTestId('quiz-q-0').getByText(RIGHT[0]).click()
    await page.getByTestId('quiz-q-1').getByText('Press harder').click()
    await page.getByTestId('quiz-q-2').getByText(RIGHT[2]).click()
    await expect(page.getByTestId('quiz-count')).toHaveText('3/3 answered')
    await submit.click()
    await expect(page.getByTestId('quiz-result')).toHaveAttribute('data-passed', 'true')
    await expect(page.getByTestId('quiz-q-1-mark')).toContainText('The answer is: It is the wrong variant')
    await expect(page.getByTestId('quiz-q-0-mark')).toHaveText(/^Right/)
    await expect(page.getByTestId('quiz-passed')).toContainText('2 of 3 right')
    await expect(page.getByTestId('quiz-passed')).toContainText('Saved for Dana Reyes')

    await page.getByRole('link', { name: 'Lessons' }).first().click()
    await page.getByTestId('lessons-tab-progress').click()
    const mine = page.getByTestId('progress-table').locator('tbody tr').filter({ hasText: 'Dana Reyes' })
    await expect(mine).toHaveCount(1)
    await expect(mine).toContainText('Kit an M6 bracket set')
    await expect(mine).toContainText('Passed')
  })

  test('a failed quiz says how many were right and offers another try', async ({ page }) => {
    await asTrainee(page, 'Kofi Mensah')
    await page.goto(LESSON)
    await page.getByTestId('rail-quiz').click()
    for (let i = 0; i < 3; i++) await page.getByTestId(`quiz-q-${i}-choices`).locator('label').first().click()
    await page.getByTestId('quiz-submit').click()
    await expect(page.getByTestId('quiz-result')).toHaveAttribute('data-passed', 'false')
    await expect(page.getByTestId('quiz-failed')).toContainText('0 of 3 right')
    await page.getByRole('button', { name: 'Try again' }).click()
    await expect(page.getByTestId('quiz-count')).toHaveText('0/3 answered')
  })

  test('narrower screens: Ask moves into a sheet below 1440px, the rail into a select below 1024px', async ({ page }) => {
    await asTrainee(page, 'Sam Okafor')
    await page.setViewportSize({ width: 1280, height: 800 })
    await page.goto(LESSON)
    await expect(page.getByTestId('step-rail')).toBeVisible()
    await expect(page.getByTestId('ask-expert')).toBeHidden()
    await page.getByTestId('open-ask').click()
    await expect(page.getByTestId('ask-sheet')).toBeVisible()
    await expect(page.getByTestId('ask-sheet').getByTestId('tutor-input')).toBeVisible()
    await page.keyboard.press('Escape')
    await expect(page.getByTestId('ask-sheet')).toBeHidden()

    await page.setViewportSize({ width: 900, height: 1000 })
    await expect(page.getByTestId('step-rail')).toHaveCount(0)
    await page.getByTestId('step-select').click()
    await page.getByRole('option', { name: '04 Pick two M6 bolts from the orange bin' }).click()
    await expect(page.getByTestId('step-title')).toHaveText('Pick two M6 bolts from the orange bin')
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)
    expect(overflow).toBeLessThanOrEqual(0)
  })

  test('an unknown lesson says so and points back', async ({ page }) => {
    await page.goto('/lessons/sk_nope')
    await expect(page.getByTestId('lesson-missing')).toContainText('Lesson not found')
    await page.getByRole('link', { name: 'Go to Lessons' }).click()
    await expect(page.getByTestId('page-learn')).toBeVisible()
  })

  test('old links land on the new pages', async ({ page }) => {
    await page.goto('/learn/sk_sort')
    await expect(page).toHaveURL(/\/lessons\/sk_sort$/)
    await expect(page.getByTestId('step-rail')).toBeVisible()
  })
})

for (const theme of ['light', 'dark'] as const) {
  test.describe(`axe (${theme})`, () => {
    for (const [name, path, ready] of [
      ['lessons', '/lessons', 'lesson-grid'],
      ['progress', '/lessons?tab=progress', 'progress-table'],
      ['player', LESSON, 'step-rail'],
    ] as const) {
      test(`${name} has no violations`, async ({ page }) => {
        await asTrainee(page, 'Sam Okafor', theme)
        await page.goto(path)
        await expect(page.getByTestId(ready)).toBeVisible()
        await page.waitForTimeout(600)
        expect(await axe(page)).toEqual([])
      })
    }

    test('player: practise, quiz with results and a tutor answer have no violations', async ({ page }) => {
      await asTrainee(page, 'Sam Okafor', theme)
      await page.goto(LESSON)
      await page.getByTestId('tutor-input').fill('How many bolts?')
      await page.getByTestId('tutor-send').click()
      await expect(page.getByTestId('tutor-answer').last()).toHaveAttribute('data-status', 'done', { timeout: 15_000 })
      await page.getByTestId('mode-practise').click()
      await expect(page.getByTestId('practice-stage')).toBeVisible()
      expect(await axe(page)).toEqual([])
      await page.getByTestId('rail-quiz').click()
      for (let i = 0; i < 3; i++) await page.getByTestId(`quiz-q-${i}`).getByText(RIGHT[i]).click()
      await page.getByTestId('quiz-submit').click()
      await expect(page.getByTestId('quiz-passed')).toBeVisible()
      expect(await axe(page)).toEqual([])
    })
  })
}
