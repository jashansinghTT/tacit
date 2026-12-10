// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { test, expect, REAL, studioUrl } from './fixtures'

// SPEC section 9, test 3 (UI half): live capture with the fake camera, coach question, answer,
// then processing. The mic is Chromium's fake audio file (a tone, then silence).

test('live capture with the fake camera reaches the coach and processing', async ({ page }) => {
  test.setTimeout(REAL ? 240_000 : 90_000)
  await page.goto(studioUrl('live capture'))
  await expect(page.getByTestId('page-studio')).toBeVisible()
  await page.getByTestId('capture-start').click()
  await expect(page.getByTestId('capture-stop')).toBeVisible({ timeout: 20_000 })
  // analysis arrives: the folded Telemetry shows a MediaPipe time
  await page.getByTestId('capture-telemetry').getByRole('button').first().click()
  await expect(page.getByTestId('latency-mediapipe')).toContainText('ms', { timeout: 30_000 })
  // the coach asks a why question with a caption. On the real stack a question only comes after
  // the backend closes a step, which depends on motion and load; record it rather than fail.
  if (REAL) {
    const asked = await page
      .getByTestId('coach-question')
      .first()
      .waitFor({ timeout: 90_000 })
      .then(() => true)
      .catch(() => false)
    test.info().annotations.push({ type: 'coach', description: asked ? 'coach asked a question' : 'no step closed within 90 s, so no coach question' })
    if (asked) await expect(page.getByTestId('coach-caption')).toBeVisible()
  } else {
    await expect(page.getByTestId('coach-question').first()).toBeVisible({ timeout: 30_000 })
    await expect(page.getByTestId('coach-caption')).toBeVisible()
  }
  // type an answer; it comes back as a transcript line
  await page.getByLabel('Type an answer').fill('Because the blue ones are pre-drilled.')
  await page.getByLabel('Send answer').click()
  await expect(page.getByTestId('expert-answer').filter({ hasText: 'pre-drilled' })).toBeVisible({ timeout: 20_000 })
  await page.getByTestId('capture-stop').click()
  // Stop opens the skill's pipeline with step 01 at work
  await expect(page.getByTestId('page-skill')).toBeVisible({ timeout: 60_000 })
  await expect(page.getByTestId('step-skill')).toHaveAttribute('data-status', /queued|running|done/)
  await expect(page.getByTestId('step-skill-command').getByTestId('command')).toHaveText(/^tt robotics demo skill process sk_/)
})

test('the source picker offers upload, webcam and sample', async ({ page }) => {
  await page.goto('/new')
  await page.getByText('Use a sample', { exact: true }).click()
  await expect(page.locator('[data-testid^="sample-smp_"]').first().or(page.getByTestId('samples-empty'))).toBeVisible()
  await page.getByText('Upload a video', { exact: true }).click()
  await expect(page.getByTestId('upload-drop')).toBeVisible()
  // no file yet: no command, and the page says when one appears
  await expect(page.getByTestId('new-command')).toHaveCount(0)
  await expect(page.getByTestId('new-command-note')).toHaveText('The equivalent command shows once a video is chosen.')
  await page.getByText('Record with the webcam', { exact: true }).click()
  // a live capture has no CLI equivalent, and the page says so instead of making one up
  if (!REAL) await expect(page.getByTestId('new-command-note')).toContainText('live capture runs in the browser')
  await page.getByTestId('camera-preview').click()
  await expect(page.getByTestId('live-stage')).toBeVisible()
})

test('Start with a sample records the expert and consent and opens the pipeline', async ({ page }) => {
  test.skip(REAL, 'writes a skill')
  await page.goto('/new?source=sample')
  await page.getByTestId('new-title').locator('input').fill('Kit a bracket set')
  await page.getByTestId('new-expert').locator('input').fill('Ana Ruiz')
  await page.getByTestId('new-consent').click()
  // the command it is the same as, from the backend's preview
  await expect(page.getByTestId('new-command').getByTestId('command')).toHaveText(/^tt robotics demo skill ingest .+ --title 'Kit a bracket set' --expert 'Ana Ruiz' --consent$/)
  await page.getByTestId('new-start').click()
  await expect(page.getByTestId('page-skill')).toBeVisible()
  await expect(page.getByTestId('page-title')).toHaveText('Kit a bracket set')
  await expect(page.getByTestId('skill-meta')).toContainText('Ana Ruiz')
  await expect(page.getByTestId('skill-meta')).toContainText('consent given')
  await expect(page.getByTestId('step-skill')).toHaveAttribute('data-status', /queued|running/)
})

test('a box without samples says how to fetch them', async ({ page }) => {
  test.skip(REAL, 'needs a box whose setup has not run')
  await page.addInitScript(() => localStorage.setItem('tt-robotics.mock.nosamples', '1'))
  await page.goto('/new?source=sample')
  const empty = page.getByTestId('samples-empty')
  await expect(empty).toContainText('No sample videos on this box yet.')
  await expect(empty.getByTestId('samples-setup-command').getByTestId('command')).toHaveText('tt robotics demo setup')
  await expect(page.getByTestId('new-start')).toBeDisabled()
  // nothing to preview without a sample (the backend 404s an unknown one)
  await expect(page.getByTestId('new-command')).toHaveCount(0)
  await empty.getByRole('link', { name: 'Box' }).click()
  await expect(page.getByTestId('page-box')).toBeVisible()
})

// QA-8: a backend restart fails the running job and re-runs it under a new id. The Studio must
// follow the re-run instead of showing "Failed" forever. Mock only (it simulates the restart).
test('processing follows a job the box re-ran after a restart', async ({ page }) => {
  test.skip(REAL, 'simulated restart exists only in the mock backend')
  await page.goto(`/new?source=webcam&title=${encodeURIComponent('Restart drill [restart]')}`)
  await page.getByTestId('capture-start').click()
  await expect(page.getByTestId('capture-stop')).toBeVisible()
  await page.waitForTimeout(1500)
  await page.getByTestId('capture-stop').click()
  // the pipeline follows the newest processing job: the re-run, through to done
  await expect(page.getByTestId('page-skill')).toBeVisible()
  await expect(page.getByTestId('step-skill')).toHaveAttribute('data-status', 'done', { timeout: 45_000 })
})

// QA-9: when the coach's voice lags (S2 Pro busy), hands-free must still listen as soon as the
// question text arrives, and the answer goes to that question. Mock only (it simulates slow TTS).
test('hands-free answers a question before its voice arrives', async ({ page }) => {
  test.skip(REAL, 'slow speech is simulated by the mock backend')
  await page.goto(`/new?source=webcam&title=${encodeURIComponent('Slow voice drill [slowtts]')}`)
  await page.getByTestId('capture-start').click()
  await expect(page.getByTestId('coach-question').first()).toBeVisible({ timeout: 30_000 })
  await expect(page.getByTestId('coach-question').first()).toContainText(/voice coming/i)
  // the fake microphone plays a tone: hands-free picks it up and sends it as the answer
  await expect(page.getByTestId('expert-answer').first()).toBeVisible({ timeout: 20_000 })
  await expect(page.getByTestId('coach-question').first()).toContainText(/voice coming/i)
})

// Stock footage is credited where it is picked and where it plays.
test('sample clips carry their footage credit', async ({ page }) => {
  await page.goto('/new?source=sample')
  const credit = page.locator('[data-testid^="sample-credit-"]').first()
  await expect(credit).toBeVisible()
  await expect(credit).toContainText(/^Video: .+ · .+/)
  const author = credit.getByRole('link').first()
  await expect(author).toHaveAttribute('target', '_blank')
  await expect(author).toHaveAttribute('rel', /noopener/)
  await expect(author).toHaveAttribute('href', /^https?:\/\//)
  // the name is shown without its "(https://…)" part
  await expect(credit).not.toContainText('(http')
  await author.focus()
  await expect(author).toBeFocused()
})

test('a sample-based skill credits its footage where the video plays', async ({ page }) => {
  test.skip(REAL, 'mock data')
  // the video plays in the Lesson tab, so the credit is there
  await page.goto('/skills/sk_sort?tab=lesson')
  await expect(page.getByTestId('footage-credit')).toContainText('Sample footage:')
})
