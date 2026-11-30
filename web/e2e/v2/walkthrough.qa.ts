import type { Page } from '@playwright/test'
import { mkdirSync } from 'node:fs'
import { CMD, COPY, RUN_DIR, expect, test } from './lib'

/**
 * The walkthrough video for the user (card step 5): the UI's main path with captions, recorded by
 * Playwright. Runs only with QA_WALKTHROUGH=1 (light project), so regressions never record:
 *
 *   QA_WALKTHROUGH=1 TACIT_E2E_BASE=http://127.0.0.1:8710 npx playwright test -c e2e/v2/qa.config.ts walkthrough --project=light
 *
 * The video lands in $QA_RUN_DIR/walkthrough-<project>.webm (rehearse with QA_EVIDENCE pointing at a scratch dir:
 * a video is megabytes and only the final one belongs in the evidence). Scenes skip pages not built yet.
 */
test.skip(!process.env.QA_WALKTHROUGH, 'records only with QA_WALKTHROUGH=1')
test.use({ video: { mode: 'on', size: { width: 1440, height: 900 } }, viewport: { width: 1440, height: 900 } })
test.setTimeout(10 * 60_000)

const PACE = Number(process.env.QA_WALKTHROUGH_PACE ?? 1)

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
  }, text)
  await page.waitForTimeout(ms * PACE)
}

async function point(page: Page, selector: ReturnType<Page['locator']>) {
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

test('walkthrough: from the skills list to a robot-ready policy, with the command behind every step', async ({ page, context }, info) => {
  await context.grantPermissions(['clipboard-read', 'clipboard-write'])

  await page.goto('/')
  await expect(page.getByRole('table').first().getByRole('row').nth(1)).toBeVisible()
  await caption(page, 'Tacit: watch an expert once, turn it into a lesson and a robot skill. Every model runs on this box’s four Blackhole chips.', 4500)
  await caption(page, 'Skills: each skill with its expert, its pipeline, the 3D check and how well a robot does it.')

  await page.goto('/box')
  await page.waitForLoadState('networkidle')
  await caption(page, 'Box: four chips, the models each one serves, and their health, power and temperature.')
  const serve = page.locator('main section[aria-labelledby]').filter({ hasText: /tt serve/ }).first()
  if (await serve.count()) {
    await point(page, serve)
    await caption(page, 'Every model group serves through tt. This is the exact command; run it yourself to bring a group back.')
  }

  await page.goto('/')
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
  await caption(page, 'Each step shows the exact `tt tacit …` command it runs, so the terminal and the screen always agree.')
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

  await page.goto('/runs')
  await page.waitForLoadState('networkidle')
  await caption(page, 'Runs: every job, from the screen or the terminal, with its command and its log.')
  const view = page.getByRole('table').first().getByRole('button', { name: /view log/i }).first()
  if (await view.count()) {
    await view.click()
    await expect(page.getByRole('dialog')).toBeVisible()
    await caption(page, 'The log is the same one `tt tacit logs <job> --follow` prints, live while the job runs.')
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

  const dark = page.locator('header').first().getByRole('button', { name: /dark/i }).first()
  if (await dark.count()) {
    await dark.click()
    await caption(page, 'Light, dark or the system’s theme, in Tenstorrent’s Vesper design.', 2600)
  }
  await caption(page, 'Start it with `tt launch tacit`; stop it with `tt launch stop tacit`.', 3500)

  const video = page.video()
  await page.close()
  if (video) {
    mkdirSync(RUN_DIR, { recursive: true })
    await video.saveAs(`${RUN_DIR}/walkthrough-${info.project.name}.webm`)
  }
})
