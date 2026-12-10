// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { fileURLToPath } from 'node:url'
import type { Page, TestInfo } from '@playwright/test'
import { CMD, REAL, axe, expect, saveJson, shot, test } from './lib'

/**
 * Design brief §9 for ui2's second slice: Skill → Lesson (the editor's view of what trainees get), Skill → Audit
 * (a worker's run as a step panel) and the Settings modal (General, Box, Data, About), with ui2's polish from the
 * 3bdf2bc review (sample credits, the notices link, the version's case, one Settings height, SOP lines ≤ 70ch).
 * Read-only: nothing here saves an answer, runs an audit or changes a setting. The one brief item the build leaves
 * out (tt-cli's version in Box) is a `deviation` annotation for the review, not a failure.
 */
const RUN_VIDEO = fileURLToPath(new URL('../../public/mock/samples/sort.mp4', import.meta.url))

function deviation(info: TestInfo, description: string) {
  info.annotations.push({ type: 'deviation', description })
}

/** A processed skill (its Lesson tab has content): QA_SKILL_ID on the real stack, else the first listed one that is. */
async function processedSkill(page: Page): Promise<string | null> {
  if (REAL && process.env.QA_SKILL_ID) return `/skills/${process.env.QA_SKILL_ID}`
  await page.goto('/skills')
  await page.waitForLoadState('networkidle')
  const re = /^\/skills\/[a-z]{2,5}_[0-9a-z]+/
  const hrefs = (await page.locator('a[href]').evaluateAll((as) => as.map((a) => a.getAttribute('href') ?? ''))).filter((h) => re.test(h))
  for (const h of [...new Set(hrefs.map((x) => x.match(re)![0]))].slice(0, 8)) {
    await page.goto(`${h}?tab=lesson`)
    if (await page.getByTestId('lesson-tab').waitFor({ timeout: 3000 }).then(() => true, () => false)) return h
  }
  return null
}

test('Skill → Lesson: video with overlay chips, steps with their why, work instruction, quiz, open as a trainee', async ({ page }, info) => {
  const where = await processedSkill(page)
  test.skip(!where, 'no processed skill to open')
  await page.goto(`${where}?tab=lesson`)
  await expect(page.getByRole('tab', { name: /lesson/i })).toHaveAttribute('aria-selected', 'true')
  const tab = page.getByTestId('lesson-tab')
  await expect(tab).toBeVisible()
  await expect.soft(tab.locator('video').first(), 'the video').toBeVisible()
  const layers: Record<string, string | null> = {}
  for (const key of ['hands', 'gaze', 'objects', 'pose']) {
    const chip = page.getByTestId(`skill-layer-${key}`)
    await expect.soft(chip, `${key} overlay chip`).toBeVisible()
    const control = chip.locator('xpath=self::*[@aria-pressed or @aria-checked or @role="checkbox" or @type="checkbox"] | .//*[@aria-pressed or @aria-checked or @role="checkbox" or @type="checkbox"]').first()
    layers[key] = (await control.count()) ? ((await control.getAttribute('aria-pressed')) ?? (await control.getAttribute('aria-checked')) ?? 'checkbox') : null
    expect.soft(layers[key], `${key} chip exposes its on/off state`).not.toBeNull()
  }
  const steps = tab.locator('[data-testid^="lesson-step-"]')
  await expect.soft(steps.first(), 'the steps').toBeVisible()
  const n = await steps.count()
  const whys = await tab.locator('[data-testid^="lesson-why-"]').count()
  expect.soft(whys, 'every step has a why block').toBe(n)
  await expect.soft(page.getByTestId('lesson-why-1'), 'step 1 has its why').not.toBeEmpty()
  const why = page.getByTestId('lesson-why-1')
  const border = await why.evaluate((e) => ({ left: getComputedStyle(e).borderLeftWidth, style: getComputedStyle(e).borderLeftStyle }))
  expect.soft(border.left, 'why block: border-l-2 accent (brief §9)').toBe('2px')
  const inferred = await tab.getByText(/^inferred$/i).count()
  const answers = await tab.locator('[data-testid^="answer-open-"]').count()
  expect.soft(answers, 'every inferred why has an Answer').toBeGreaterThanOrEqual(inferred)
  if (answers) await expect.soft(tab.locator('[data-testid^="answer-open-"]').first(), 'Answer is labelled by its step').toHaveAccessibleName(/answer why for step \d+/i)
  await expect.soft(page.getByTestId('lesson-sop'), 'the work instruction').toBeVisible()
  await expect.soft(page.getByTestId('lesson-sop').getByRole('heading').first(), 'the SOP renders as headings, not raw markdown').toBeVisible()
  const sopLine = await page.getByTestId('lesson-sop').locator('p').first().evaluate((e) => ({ max: getComputedStyle(e).maxWidth, width: e.getBoundingClientRect().width, font: parseFloat(getComputedStyle(e).fontSize) }))
  expect.soft(sopLine.width, `SOP lines about 70 characters at most (${JSON.stringify(sopLine)})`).toBeLessThanOrEqual(sopLine.font * 0.62 * 70 + 1)
  await expect.soft(page.getByTestId('lesson-quiz-preview'), 'a quiz preview').toBeVisible()
  await expect.soft(page.getByTestId('open-as-trainee'), 'Open as a trainee').toHaveAttribute('href', /\/lessons\//)
  saveJson(info, 'lesson-tab', { steps: n, whys, inferred, answers, layers, border })
  await shot(page, info, 'skill-lesson')
  await axe(page, info, 'skill-lesson')
})

test('Skill → Audit: a step panel with the upload, the worker’s name and the exact command; past audits below', async ({ page }, info) => {
  const where = await processedSkill(page)
  test.skip(!where, 'no processed skill to open')
  const id = where!.split('/').pop()
  await page.goto(`${where}?tab=audit`)
  await expect(page.getByRole('tab', { name: /audit/i })).toHaveAttribute('aria-selected', 'true')
  const tab = page.getByTestId('audit-tab')
  await expect(tab).toBeVisible()
  const panel = tab.locator('section').filter({ has: page.getByRole('heading', { name: /audit a worker/i }) }).first()
  await expect.soft(panel, 'the step panel "Audit a worker’s run"').toBeVisible()
  const worker = panel.getByRole('textbox', { name: /worker/i })
  await expect.soft(worker, 'the worker’s name, labelled').toBeVisible()
  await expect.soft(page.getByTestId('audit-drop'), 'the upload is a button a keyboard reaches').toBeVisible()
  await expect.soft(tab.getByTestId('audit-empty').or(tab.getByTestId('audit-report')).first(), 'the last audit, or an empty state saying what an audit gives').toBeVisible()
  await shot(page, info, 'skill-audit')
  await axe(page, info, 'skill-audit')
  // Choosing a video (no upload happens until Run) shows the command Run would execute.
  await page.getByTestId('audit-file').setInputFiles(RUN_VIDEO)
  await worker.fill('Sam Okafor')
  const cmd = panel.locator(CMD).first()
  await expect.soft(cmd, 'the exact command once a video is chosen').toHaveText(new RegExp(`^tt robotics demo audit run ${id} \\S*sort\\.mp4\\b.*--worker`))
  await expect.soft(panel.getByText(/same as pressing run/i), 'the command note').toBeVisible()
  saveJson(info, 'audit-tab', { command: (await cmd.count()) ? await cmd.textContent() : null })
  await shot(page, info, 'skill-audit-command')
})

test('Settings: General, Box, Data and About as the brief lists them', async ({ page }, info) => {
  await page.goto('/')
  await page.getByRole('navigation', { name: 'Main' }).getByRole('button', { name: /settings/i }).click()
  const dialog = page.getByRole('dialog', { name: /settings/i })
  await expect(dialog).toBeVisible()
  const width = (await dialog.boundingBox())?.width ?? 0
  expect.soft(Math.round(width), 'modal width 640 (brief §9)').toBe(640)
  await expect.soft(dialog.getByRole('button', { name: /dark/i }).or(dialog.getByRole('radio', { name: /dark/i })).first(), 'General: the theme').toBeVisible()
  await expect.soft(dialog.getByTestId('settings-lang'), 'General: default lesson language').toBeVisible()
  await shot(page, info, 'settings-general')
  const heights: Record<string, number> = { general: (await dialog.boundingBox())?.height ?? 0 }

  await dialog.getByRole('tab', { name: 'Box' }).click()
  await expect.soft(dialog.getByRole('textbox', { name: /backend url/i }), 'Box: the backend URL').toHaveValue(new URL(page.url()).origin)
  const groups = await dialog.getByTestId('settings-endpoints').locator('tbody tr').count()
  expect.soft(groups, 'Box: one endpoint row per group').toBeGreaterThanOrEqual(3)
  await expect.soft(dialog.locator('code').filter({ hasText: /^tt model ps$/ }).first(), 'Box: tt model ps as a command').toBeVisible()
  await expect.soft(dialog.getByRole('button', { name: /^copy list the running models$/i }), 'Box: tt model ps can be copied').toBeVisible()
  const version = (await dialog.getByTestId('settings-version').textContent()) ?? ''
  if (!/\btt\b/i.test(version)) deviation(info, `Settings → Box shows "${version.trim()}"; the brief also lists the tt-cli version`)
  heights.box = (await dialog.boundingBox())?.height ?? 0
  await shot(page, info, 'settings-box')

  await dialog.getByRole('tab', { name: 'Data' }).click()
  await expect.soft(dialog.getByText(/data directory/i).first(), 'Data: the data directory').toBeVisible()
  await expect.soft(dialog.getByText(/robot\/exports/).first(), 'Data: where exports go').toBeVisible()
  await expect.soft(dialog.getByTestId('settings-consent'), 'Data: the consent text').not.toBeEmpty()
  heights.data = (await dialog.boundingBox())?.height ?? 0
  await shot(page, info, 'settings-data')

  await dialog.getByRole('tab', { name: 'About' }).click()
  await expect.soft(dialog.getByText(/^TT-Robotics \d/).first(), 'About: the version and what it does').toBeVisible()
  const aboutVersion = ((await dialog.getByText(/^TT-Robotics \d/).first().textContent()) ?? '').match(/^TT-Robotics (\S+)/)?.[1]
  await expect.soft(dialog.getByText(/tt device status/).first(), 'About: chip numbering').toBeVisible()
  await expect.soft(dialog.getByText(/non-commercial/i).first(), 'About: model licences').toBeVisible()
  await expect.soft(dialog.getByTestId('settings-sample-credits').locator('li').first(), 'About: the sample footage credits').toBeVisible()
  const credits = await dialog.getByTestId('settings-sample-credits').locator('li').allTextContents()
  const notices = dialog.getByRole('link', { name: /third-party notices/i })
  await expect.soft(notices, 'About: a link to the third-party notices').toHaveAttribute('href', '/notices.txt')
  const served = await page.request.get('/notices.txt')
  expect.soft(served.status(), '/notices.txt is served by the app').toBe(200)
  expect.soft(await served.text(), 'and holds the notices').toContain('Third-party notices')
  heights.about = (await dialog.boundingBox())?.height ?? 0
  await shot(page, info, 'settings-about')
  await axe(page, info, 'settings')
  const spread = Math.max(...Object.values(heights)) - Math.min(...Object.values(heights))
  expect.soft(spread, `Settings keeps one height across its tabs (${JSON.stringify(heights)})`).toBeLessThanOrEqual(2)
  await page.keyboard.press('Escape')
  // The footer's button is uppercase by CSS; the version inside keeps the backend's case (2.0.0b1, not 2.0.0B1).
  // the backend's version on the real stack; on the mock (no backend) the one About prints
  const reported = REAL ? (await (await page.request.get('/api/health')).json()).version : aboutVersion
  const footerVersion = await page.getByTestId('footer-version').evaluate((b) => {
    const span = Array.from(b.querySelectorAll('span')).filter((x) => !x.querySelector('span')).find((x) => /\d+\.\d+/.test(x.textContent ?? ''))
    return span ? { text: span.textContent, transform: getComputedStyle(span).textTransform } : null
  })
  expect.soft(footerVersion?.text, 'the footer shows the version as reported').toBe(reported)
  expect.soft(footerVersion?.transform, 'the version is not uppercased by the button').toBe('none')
  saveJson(info, 'settings', { width, heights, version, credits, groups, footerVersion })
})
