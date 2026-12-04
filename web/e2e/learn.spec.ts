// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

// The training use case end to end on the real stack (SPEC F4, E2E 4): lesson narration plays,
// practice gives a score and a hint, the tutor answers by text and by voice, the quiz records a
// pass under the trainee's name, and Progress shows it. Writes go under a "QA " trainee name, so
// demo trainees are never touched.
import { expect, test, type Page } from '@playwright/test'
import { EVIDENCE_DIR, readFixture } from './learn.fixtures'

const fx = readFixture()
const lessonUrl = `/lessons/${fx.skillId}`
const TRAINEE = 'QA Trainee'

test.describe.configure({ mode: 'serial' })

let errors: string[] = []

test.beforeEach(async ({ page }) => {
  errors = []
  page.on('pageerror', (e) => errors.push(`pageerror: ${e.message}`))
  page.on('console', (m) => {
    const text = m.text()
    // A resource that fails to load is reported by the test that needs it, not here.
    if (m.type() !== 'error' || /Failed to load resource/.test(text)) return
    // Known issue in the shared TwinViewer: objects are keyed by label, so two parts with the same
    // label warn. Remove this once it is fixed.
    if (/two children with the same key/.test(text) && /TwinViewer/.test(text)) return
    errors.push(`console: ${text.slice(0, 400)}`)
  })
  await page.addInitScript((name) => localStorage.setItem('tt-robotics.trainee', name), TRAINEE)
})

test.afterEach(() => {
  expect(errors, 'no errors in the browser console').toEqual([])
})

/**
 * Evidence screenshot. Full-page captures of a scrolled page repeat the sticky header and rails,
 * so lesson screens are taken as viewport shots scrolled to the part that matters.
 */
async function shot(page: Page, name: string, opts: { fullPage?: boolean; at?: string } = {}) {
  if (opts.at) await page.getByTestId(opts.at).evaluate((el) => (el as unknown as { scrollIntoView: (o: object) => void }).scrollIntoView({ block: 'start' }))
  else await page.evaluate('window.scrollTo(0, 0)')
  if (opts.at) await page.evaluate('window.scrollBy(0, -72)')
  await page.waitForTimeout(400)
  await page.screenshot({ path: `${EVIDENCE_DIR}/${name}.png`, fullPage: opts.fullPage })
}

/** Wait for the tutor's answer text; on a transient model error, use "Try again" once. */
async function answered(page: Page) {
  const answer = page.getByTestId('tutor-answer').last()
  await expect(answer).toHaveAttribute('data-status', /done|error/, { timeout: 90_000 })
  if ((await answer.getAttribute('data-status')) === 'error') {
    await page.getByTestId('tutor-retry').click()
    await expect(page.getByTestId('tutor-answer').last()).toHaveAttribute('data-status', 'done', { timeout: 90_000 })
  }
  await expect(page.getByTestId('tutor-answer-text').last()).not.toBeEmpty()
}

async function openLesson(page: Page) {
  await page.goto(lessonUrl)
  await expect(page.getByTestId('lesson-title')).toHaveText(fx.title)
  await expect(page.getByTestId('rail-step-1')).toHaveAttribute('aria-current', 'step')
}

test('lessons: the trainee sees the lessons with their progress, and the old link still works', async ({ page }) => {
  await page.goto('/learn')
  await expect(page).toHaveURL(/\/lessons$/)
  await expect(page.getByTestId('page-learn')).toBeVisible()
  await expect(page.getByTestId('lesson-grid')).toBeVisible()
  await expect(page.getByTestId(`lesson-card-${fx.skillId}`)).toBeVisible()
  await expect(page.getByTestId('trainee-select')).toContainText(TRAINEE)
  await page.waitForTimeout(800)
  await shot(page, 'lessons', { fullPage: true })
  await page.getByTestId(`lesson-open-${fx.skillId}`).click()
  await expect(page).toHaveURL(new RegExp(`${lessonUrl}$`))
})

test('lesson: the step demo loops with narration, captions and the expert\'s why', async ({ page }) => {
  await openLesson(page)
  const time = () => page.getByTestId('step-video').locator('video').evaluate((v) => (v as unknown as { currentTime: number }).currentTime)
  const a = await time()
  await page.waitForTimeout(1500)
  expect(await time(), 'the step video plays').not.toBe(a)
  await expect(page.getByTestId('why-quote')).toBeVisible()
  await expect(page.getByTestId('why-source')).toHaveText(/words|Inferred/)
  await expect(page.getByTestId('step-instruction')).not.toBeEmpty()
  if (fx.narrated) {
    // The intro, then step 1's line, each with captions.
    await expect(page.getByTestId('captions').locator('p')).toBeVisible({ timeout: 30_000 })
  }
  await page.waitForTimeout(600)
  await shot(page, 'lesson-watch')

  await page.getByTestId('step-next').click()
  await expect(page.getByTestId('lesson-main')).toHaveAttribute('data-step', '2')
  await expect(page.getByTestId('rail-step-2')).toHaveAttribute('aria-current', 'step')

  await page.getByTestId('lesson-view').getByText('3D').click()
  await expect(page.getByTestId('twin-viewer').locator('canvas').or(page.getByTestId('twin-missing'))).toBeVisible({ timeout: 20_000 })
  await page.waitForTimeout(1500)
  await shot(page, 'lesson-3d')
})

test('practice: the camera gets a live score, a hint and saved progress', async ({ page }) => {
  await openLesson(page)
  await page.getByTestId('mode-practise').click()
  await page.getByTestId('practice-start').click()
  await expect(page.getByTestId('practice-stage')).toHaveAttribute('data-state', 'live', { timeout: 20_000 })
  // Wait for a real match, then one hint at a time.
  await expect(page.getByTestId('match-score')).toHaveText(/^[1-9]\d*%$/, { timeout: 60_000 })
  await expect(page.getByTestId('practice-hint')).toBeVisible({ timeout: 30_000 })
  await expect(page.getByTestId('trainee-overlay')).toBeVisible()
  await page.waitForTimeout(1500)
  await shot(page, 'lesson-practice', { at: 'lesson-toolbar' })
  await page.getByTestId('practice-stop').click()
  await expect(page.getByTestId('practice-saving').or(page.getByTestId('practice-saved'))).toBeVisible()
  await expect(page.getByTestId('practice-saved')).toContainText('Saved:', { timeout: 25_000 })
  const rows = (await (await page.request.get('/api/learn/progress')).json()) as { trainee: { name: string }; skill_id: string; best_score: number }[]
  const mine = rows.find((r) => r.trainee.name === TRAINEE && r.skill_id === fx.skillId)
  expect(mine, 'practice progress is saved under the trainee name').toBeTruthy()
  expect(mine!.best_score).toBeGreaterThan(0)
})

test('tutor: answers a typed question and speaks the answer', async ({ page }) => {
  await openLesson(page)
  await page.getByTestId('tutor-input').fill('What should I watch out for in this step?')
  await page.getByTestId('tutor-send').click()
  await expect(page.getByTestId('tutor-question').first()).toContainText('watch out for')
  await answered(page)
  // Each sentence is voiced by S2 Pro and played as soon as it arrives.
  await expect(page.getByTestId('tutor-speaking').or(page.getByTestId('tutor-replay')).first()).toBeVisible({ timeout: 120_000 })
  await shot(page, 'lesson-tutor')
})

test('tutor: answers a spoken question with its transcript', async ({ page }) => {
  test.skip(!fx.voice, 'no voiced question on this box to use as the fake microphone')
  await openLesson(page)
  await page.getByTestId('tutor-mic').click()
  await expect(page.getByTestId('tutor-recording')).toBeVisible()
  // The voice-activity cut-off ends the question; Whisper transcribes it on chip 1.
  const q = page.getByTestId('tutor-question').first()
  // Speech shares chip 1 with narration; a busy chip queues the request.
  await expect(q).toContainText(/you said/i, { timeout: 150_000 })
  const firstWords = fx.question!.split(/\s+/).slice(0, 3).join(' ').replace(/[^\w\s]/g, '')
  await expect(q).toContainText(new RegExp(firstWords, 'i'), { timeout: 60_000 })
  await answered(page)
  await shot(page, 'lesson-tutor-voice')
})

test('quiz: a passing quiz is recorded under the trainee and shows in Progress', async ({ page }) => {
  await openLesson(page)
  await page.getByTestId('rail-quiz').click()
  await expect(page.getByTestId('quiz')).toBeVisible()
  for (const [i, a] of fx.quizAnswers.entries()) await page.locator(`label[for="quiz-q-${i}-c-${a}"]`).click()
  await page.getByTestId('quiz-submit').click()
  await expect(page.getByTestId('quiz-result')).toHaveAttribute('data-passed', 'true')
  await expect(page.getByTestId('quiz-passed')).toContainText(`Saved for ${TRAINEE}`)
  await shot(page, 'lesson-quiz', { at: 'quiz' })

  // The old Team link opens Progress, where the pass is recorded.
  await page.goto('/team')
  await expect(page).toHaveURL(/\/lessons\?tab=progress$/)
  const row = page.getByTestId('progress-table').locator('tbody tr').filter({ hasText: TRAINEE }).filter({ hasText: fx.title })
  await expect(row).toHaveCount(1)
  await expect(row).toContainText('Passed')
  await page.waitForTimeout(600)
  await shot(page, 'progress', { fullPage: true })
})
