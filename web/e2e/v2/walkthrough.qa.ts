// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import type { Page } from '@playwright/test'
import { mkdirSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { CMD, COPY, RUN_DIR, expect, test } from './lib'

/**
 * The walkthrough video for the user (card step 5): the UI's main path with captions, recorded by
 * Playwright. Runs only with QA_WALKTHROUGH=1 (light project), so regressions never record:
 *
 *   QA_WALKTHROUGH=1 TT_ROBOTICS_E2E_BASE=http://127.0.0.1:8710 npx playwright test -c e2e/v2/qa.config.ts walkthrough --project=light
 *
 * The video lands in $QA_RUN_DIR/walkthrough-<project>.webm (rehearse with QA_EVIDENCE pointing at a scratch dir:
 * a video is megabytes and only the final one belongs in the evidence). Scenes skip pages not built yet.
 */
test.skip(!process.env.QA_WALKTHROUGH, 'records only with QA_WALKTHROUGH=1')
test.use({ video: { mode: 'on', size: { width: 1440, height: 900 } }, viewport: { width: 1440, height: 900 } })
test.setTimeout(10 * 60_000)

const PACE = Number(process.env.QA_WALKTHROUGH_PACE ?? 1)
const RUN_VIDEO = fileURLToPath(new URL('../../public/mock/samples/sort.mp4', import.meta.url))

async function caption(page: Page, text: string, ms = 3200) {
  await page.evaluate((t) => {
    let el = document.getElementById('qa-caption')
    if (!el) {
      el = document.createElement('div')
      el.id = 'qa-caption'
      el.setAttribute('aria-hidden', 'true')
      el.style.cssText =
        'position:fixed;left:50%;bottom:72px;transform:translateX(-50%);z-index:2147483647;max-width:920px;' +
        'padding:10px 18px;border-radius:8px;background:rgba(5,15,14,.86);color:#f1f8f8;font:500 16px/1.4 "Inter Tight Variable",system-ui,sans-serif;' +
        'box-shadow:0 12px 32px rgba(0,0,0,.25);pointer-events:none;text-align:center'
      document.body.appendChild(el)
    }
    el.textContent = t
    el.style.visibility = 'visible'
  }, text)
  await page.waitForTimeout(ms * PACE)
}

async function point(page: Page, selector: ReturnType<Page['locator']>) {
  // the last caption belongs to the last scene: hide it until this one's caption comes
  await page.evaluate(() => document.getElementById('qa-caption')?.style.setProperty('visibility', 'hidden'))
  await selector.scrollIntoViewIfNeeded()
  await selector.evaluate((el) => {
    const h = el as HTMLElement
    const prev = h.style.outline
    h.style.outline = '3px solid #1b8eb1'
    h.style.outlineOffset = '3px'
    setTimeout(() => {
      h.style.outline = prev
    }, 1600)
  })
  await page.waitForTimeout(700 * PACE)
}

test('walkthrough: from the skills list to a lesson and a robot-ready policy, with the command behind every step', async ({ page, context }, info) => {
  await context.grantPermissions(['clipboard-read', 'clipboard-write'])

  await page.goto('/skills')
  await expect(page.getByRole('table').first().getByRole('row').nth(1)).toBeVisible()
  await caption(page, 'TT-Robotics: watch an expert once, turn it into a lesson and a robot skill. Every model runs on this box’s four Blackhole chips.', 4500)
  await caption(page, 'Skills: each skill with its expert, its pipeline, the 3D check and how well a robot does it.')

  await page.goto('/box')
  await page.waitForLoadState('networkidle')
  await caption(page, 'Box: four chips, the models each one serves, and their health, power and temperature.')
  const serve = page.locator('main section[aria-labelledby]').filter({ hasText: /tt serve/ }).first()
  if (await serve.count()) {
    await point(page, serve)
    await caption(page, 'Every model group serves through tt. This is the exact command; run it yourself to bring a group back.')
  }

  await page.goto('/skills')
  const rows = page.getByRole('table').first().getByRole('row')
  const scored = rows.filter({ hasText: /\d+\/\d+/ }).first()
  const target = (await scored.waitFor({ timeout: 15_000 }).then(() => true, () => false)) ? scored : rows.nth(1)
  await point(page, target)
  await target.getByRole('link').first().click()
  await expect(page.getByRole('tab', { name: 'Pipeline' })).toHaveAttribute('aria-selected', 'true')
  await expect(page.locator('main section[id^="step-"]').first()).toBeVisible()
  await caption(page, 'A skill is a pipeline: the video becomes steps, then a simulated task, a dataset, a trained policy, an evaluation, an export.', 4500)

  const first = page.locator('main section[id^="step-"]').first()
  await point(page, first.locator(CMD).first())
  await caption(page, 'Each step shows the exact `tt robotics …` command it runs, so the terminal and the screen always agree.')
  await first.getByRole('button', { name: COPY }).first().click()
  await caption(page, 'Copy works on the box’s LAN address too, not only on localhost.', 2600)

  for (const key of ['train', 'eval']) {
    const t = page.locator(`#step-${key} h3 [aria-expanded]`).first()
    if (!(await t.count())) continue
    if ((await t.getAttribute('aria-expanded')) === 'false') await t.click()
    await point(page, page.locator(`#step-${key}`))
    await caption(
      page,
      key === 'train'
        ? 'Training on the CPU: three seeds, validated in simulation on held-out episodes, with the kept checkpoint marked.'
        : 'Evaluation with honest numbers: k of n with a 95% interval, paired against the scripted expert. Robot-ready means the lower bound is at least 80%.',
      5000,
    )
  }

  // ui2: the editor's Lesson and Audit tabs, then the trainee's player (read-only: nothing is answered or run)
  const lessonTab = page.getByRole('tab', { name: /^lesson/i })
  if (await lessonTab.count()) {
    await lessonTab.click()
    await expect(page.getByTestId('lesson-tab')).toBeVisible()
    await caption(page, 'Lesson: what trainees get. The video with hands, gaze, parts and body overlays, then each step with the expert’s why.', 4500)
    const answer = page.locator('[data-testid^="answer-open-"]').first()
    if (await answer.count()) {
      await point(page, answer.locator('xpath=ancestor::*[starts-with(@data-testid,"lesson-why-")]').first())
      await caption(page, 'A why the models inferred is marked, and the expert answers it in their own words, by voice or text.')
    }
    await point(page, page.getByTestId('lesson-sop'))
    await caption(page, 'The work instruction, written from the video with the checks an inspector makes.')
    await page.getByRole('tab', { name: /^audit/i }).click()
    await expect(page.getByTestId('audit-tab')).toBeVisible()
    await caption(page, 'Audit: a worker’s run against the expert’s steps: done, out of order or missing, and whether they looked where the expert did.', 4500)
    await page.getByTestId('audit-file').setInputFiles(RUN_VIDEO)
    const worker = page.getByRole('textbox', { name: /worker/i })
    if (await worker.count()) await worker.fill('Sam Okafor')
    const auditCmd = page.getByTestId('audit-tab').locator(CMD).first()
    if (await auditCmd.waitFor({ timeout: 5000 }).then(() => true, () => false)) {
      await point(page, auditCmd)
      await caption(page, 'It is a job like any other, with the command it will run.')
    }
    await lessonTab.click()
    const trainee = page.getByTestId('open-as-trainee')
    if (await trainee.count()) {
      await point(page, trainee)
      await trainee.click()
      await page.locator('main video').first().waitFor({ timeout: 20_000 })
      await page.waitForTimeout(1200 * PACE)
      await caption(page, 'The trainee’s view: the steps on the left, the why under the video, narration in their language.', 4500)
      const ask = page.getByText(/ask the expert/i).first()
      if (await ask.count()) {
        await point(page, ask)
        await caption(page, 'Ask the expert: questions answered from this skill by the model on chip 2, spoken on chip 1.')
      }
    }
    await page.goto('/lessons')
    await page.waitForLoadState('networkidle')
    await caption(page, 'Lessons: choose who is learning, then a lesson; Progress shows each trainee’s quiz results.')
  }

  await page.goto('/runs')
  await page.waitForLoadState('networkidle')
  await caption(page, 'Runs: every job, from the screen or the terminal, with its command and its log.')
  const view = page.getByRole('table').first().getByRole('button', { name: /view log/i }).first()
  if (await view.count()) {
    await view.click()
    await expect(page.getByRole('dialog')).toBeVisible()
    await caption(page, 'The log is the same one `tt robotics logs <job> --follow` prints, live while the job runs.')
    await page.keyboard.press('Escape')
  }

  await page.goto('/new')
  await page.waitForLoadState('networkidle')
  const name = page.getByLabel(/^name/i)
  if (await name.count()) {
    await name.fill('Kit bracket set')
    await caption(page, 'New skill: upload a video, name the expert, record their consent; the command updates as you type.')
  } else {
    await caption(page, 'New skill: record or upload an expert’s video.')
  }

  const opener = page.getByRole('navigation', { name: 'Main' }).getByRole('button', { name: /settings/i })
  if (await opener.count()) {
    await opener.click()
    const dialog = page.getByRole('dialog', { name: /settings/i })
    await dialog.getByRole('tab', { name: 'Box' }).click()
    await caption(page, 'Settings: the backend, each model group with its chip and ports, and `tt model ps` for everything served on the box.', 4000)
    await dialog.getByRole('tab', { name: 'Data' }).click()
    await caption(page, 'Data stays on this box; exporting a skill’s data needs the expert’s consent.')
    await page.keyboard.press('Escape')
  }

  const dark = page.locator('header').first().getByRole('button', { name: /dark/i }).first()
  if (await dark.count()) {
    await dark.click()
    await caption(page, 'Light, dark or the system’s theme, in Tenstorrent’s Vesper design.', 2600)
  }
  await caption(page, 'Start it with `tt robotics demo up`; stop it with `tt robotics demo down`.', 3500)

  const video = page.video()
  await page.close()
  if (video) {
    mkdirSync(RUN_DIR, { recursive: true })
    await video.saveAs(`${RUN_DIR}/walkthrough-${info.project.name}.webm`)
  }
})
