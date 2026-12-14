// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import AxeBuilder from '@axe-core/playwright'
import type { Page } from '@playwright/test'
import { fileURLToPath } from 'node:url'
import { test, expect, REAL } from './fixtures'

// Skill → Lesson and Skill → Audit (design brief 9, checklist 11), against the mock backend.
test.skip(REAL, 'mock data: the seeded kitting skill and its audit')

const RUN_VIDEO = fileURLToPath(new URL('../public/mock/samples/sort.mp4', import.meta.url))

async function theme(page: Page, t: 'light' | 'dark') {
  await page.addInitScript((v) => localStorage.setItem('tt-robotics-theme', v), t)
}

async function axe(page: Page) {
  const r = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']).analyze()
  return r.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(' ')).join(', ')}`)
}

test.describe('Skill → Lesson', () => {
  test('what trainees get, with an inline answer that replaces an inferred why', async ({ page }) => {
    await page.goto('/skills/sk_sort?tab=lesson')
    const tab = page.getByTestId('skill-tab-lesson')
    // Two steps (04 and 05) have whys drafted from the video.
    await expect(tab).toHaveText('Lesson (2)')
    await expect(page.getByTestId('lesson-tab')).toBeVisible()
    await expect(page.getByTestId('skill-video')).toBeVisible()
    await expect(page.getByTestId('skill-layer-gaze')).toHaveAttribute('aria-pressed', 'true')
    await page.getByTestId('skill-layer-gaze').click()
    await expect(page.getByTestId('skill-layer-gaze')).toHaveAttribute('aria-pressed', 'false')
    await expect(page.getByTestId('lesson-why-1')).toHaveAttribute('data-source', 'expert')
    await expect(page.getByTestId('lesson-why-4')).toHaveAttribute('data-source', 'inferred')
    await expect(page.getByTestId('lesson-why-4')).toContainText('Inferred')
    await expect(page.getByTestId('lesson-tab-safety')).toContainText('long edge')
    await expect(page.getByTestId('lesson-sop')).toBeVisible()
    await expect(page.getByTestId('sop-download')).toBeVisible()
    // The work instruction keeps lines to about 70 characters.
    const line = page.getByTestId('sop-article').locator('p').first()
    const ch = await line.evaluate((el) => {
      const probe = document.createElement('span')
      probe.textContent = '0'
      el.appendChild(probe)
      const w = probe.getBoundingClientRect().width
      probe.remove()
      return el.getBoundingClientRect().width / w
    })
    expect(ch).toBeLessThanOrEqual(71)
    await expect(page.getByTestId('lesson-quiz-preview')).toContainText('Right answer')

    // Playing a step loops the video over it.
    await page.getByRole('button', { name: 'Play step 3: Seat the bracket in slot A' }).click()
    await expect(page.getByTestId('lesson-step-3')).toHaveAttribute('aria-current', 'step', { timeout: 5000 })

    // Answer step 4 by typing; the why becomes the expert's own and the tab count drops.
    await page.getByTestId('answer-open-4').click()
    await page.getByTestId('answer-text-4').fill('I roll them between thumb and finger; two feels different from three, so I never look down.')
    await page.getByTestId('answer-save-4').click()
    await expect(page.getByTestId('lesson-why-4')).toHaveAttribute('data-source', 'expert')
    await expect(page.getByTestId('lesson-why-4')).toContainText("In Maria's words")
    await expect(page.getByTestId('lesson-why-4')).toContainText('two feels different from three')
    await expect(tab).toHaveText('Lesson (1)')

    await page.getByTestId('open-as-trainee').click()
    await expect(page).toHaveURL(/\/lessons\/sk_sort$/)
    // The trainee's lesson reads the new why.
    await page.getByTestId('rail-step-4').click()
    await expect(page.getByTestId('why-quote')).toHaveAttribute('data-source', 'expert')
  })

  test('old tab links land on the part they named', async ({ page }) => {
    await page.goto('/skills/sk_sort?tab=answer')
    await expect(page.getByTestId('skill-tab-lesson')).toHaveAttribute('aria-selected', 'true')
    await expect(page.getByTestId('lesson-step-4')).toBeInViewport()
    await page.goto('/skills/sk_sort?tab=sop')
    await expect(page.getByTestId('lesson-sop')).toBeInViewport()
    await page.goto('/skills/sk_sort?tab=twin')
    await expect(page.getByTestId('skill-video-view')).toBeVisible()
  })
})

test.describe('Skill → Audit', () => {
  test("a worker's run audited as a job: the backend's command, the stages, the report and the past audits", async ({ page }) => {
    await page.goto('/skills/sk_sort?tab=audit')
    const panel = page.getByTestId('step-audit')
    await expect(panel).toHaveAttribute('data-status', 'idle')
    // The seeded audit shows until a new one is made.
    await expect(page.getByTestId('audit-report')).toContainText("Sam Okafor's run")
    await expect(page.getByTestId('step-audit-run')).toHaveCount(0)

    await page.getByTestId('audit-file').setInputFiles(RUN_VIDEO)
    await expect(page.getByTestId('audit-drop')).toContainText('sort.mp4')
    await panel.getByRole('textbox', { name: "Worker's name" }).fill('Ravi Iyer')
    const command = page.getByTestId('step-audit-command').getByTestId('command')
    await expect(command).toHaveText("tt robotics demo audit run sk_sort sort.mp4 --worker 'Ravi Iyer'")
    await expect(page.getByTestId('step-audit-command')).toContainText('Same as pressing Run.')

    await page.getByTestId('step-audit-run').click()
    await expect(panel).toHaveAttribute('data-status', /queued|running/)
    // The job runs the command the panel showed.
    await expect(command).toHaveText("tt robotics demo audit run sk_sort sort.mp4 --worker 'Ravi Iyer'")
    await expect(panel).toContainText('Decode the video')
    await expect(panel).toHaveAttribute('data-status', 'done', { timeout: 30_000 })
    await expect(page.getByTestId('audit-report')).toContainText("Ravi Iyer's run")
    await expect(page.getByTestId('audit-steps').locator('tbody tr')).toHaveCount(6)
    await expect(page.getByTestId('audit-step-4')).toHaveAttribute('data-status', 'missing')
    await expect(page.getByTestId('audit-narrative')).not.toBeEmpty()

    const past = page.getByTestId('audit-list').locator('tbody tr')
    await expect(past).toHaveCount(2)
    await page.getByRole('button', { name: /^Open the audit of Sam Okafor/ }).click()
    await expect(page.getByTestId('audit-report')).toContainText("Sam Okafor's run")
  })

  test('a step row plays that step in both videos', async ({ page }) => {
    await page.goto('/skills/sk_sort?tab=audit')
    await page.getByRole('button', { name: 'Play step 3 in both videos' }).click()
    const t = () => page.getByTestId('audit-video-expert').evaluate((v) => (v as unknown as { currentTime: number }).currentTime)
    await expect.poll(t).toBeGreaterThan(10)
  })
})

for (const t of ['light', 'dark'] as const) {
  test(`Lesson and Audit tabs have no axe violations (${t})`, async ({ page }) => {
    await theme(page, t)
    await page.goto('/skills/sk_sort?tab=lesson')
    await expect(page.getByTestId('lesson-tab')).toBeVisible()
    await page.getByTestId('answer-open-5').click()
    await page.waitForTimeout(500)
    expect(await axe(page)).toEqual([])
    await page.getByTestId('skill-tab-audit').click()
    await expect(page.getByTestId('audit-report')).toBeVisible()
    await page.getByTestId('audit-file').setInputFiles(RUN_VIDEO)
    await page.waitForTimeout(500)
    expect(await axe(page)).toEqual([])
  })
}
