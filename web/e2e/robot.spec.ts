// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import type { Page } from '@playwright/test'
import AxeBuilder from '@axe-core/playwright'
import { test, expect, REAL } from './fixtures'

// The robot in the skill's pipeline (design brief 8.2). The Robot Lab is gone: its links open the step
// that now has each of its parts, and the task step previews the program in simulation (the lab's
// replay). The robot v2 steps and their results are in pipeline.spec.ts.
//
// Mock mode (default) uses the in-app mock. On the real stack (TT_ROBOTICS_E2E_BASE=http://127.0.0.1:8710)
// it picks the first ready skill, or TT_ROBOTICS_E2E_ROBOT_SKILL, and streams real simulator runs.

let skillId = 'sk_sort'

test.beforeAll(async ({ request }) => {
  if (!REAL) return
  if (process.env.TT_ROBOTICS_E2E_ROBOT_SKILL) {
    skillId = process.env.TT_ROBOTICS_E2E_ROBOT_SKILL
    return
  }
  const res = await request.get('/api/skills?status=ready')
  const skills = (await res.json()) as { id: string }[]
  expect(skills.length, 'a ready skill on the box').toBeGreaterThan(0)
  skillId = skills[0].id
})

test('old Robot Lab links open the pipeline step that has their part', async ({ page }) => {
  for (const [mode, step] of [
    [null, 'train'],
    ['replay', 'task'],
    ['train', 'train'],
    ['evaluate', 'eval'],
    ['gr00t', 'eval'],
  ] as const) {
    await page.goto(`/robot/${skillId}${mode ? `?mode=${mode}` : ''}`)
    await expect(page).toHaveURL(new RegExp(`/skills/${skillId}#step-${step}$`))
    await expect(page.getByTestId(`step-${step}-toggle`)).toHaveAttribute('aria-expanded', 'true')
    await expect(page.getByTestId(`step-${step}`)).toBeInViewport()
  }
  // a hash change on the same page opens that step too
  await page.goto(`/skills/${skillId}#step-dataset`)
  await expect(page.getByTestId('step-dataset-toggle')).toHaveAttribute('aria-expanded', 'true')
  await expect(page.getByTestId('step-dataset')).toBeInViewport()
})

test('the task step shows the robot program and the scene it becomes', async ({ page }) => {
  await page.goto(`/skills/${skillId}#step-task`)
  const overview = page.getByTestId('task-overview')
  await expect(overview.getByTestId('robot-program').locator('li').first()).toContainText(/Pick|Place/)
  if (!REAL) {
    await expect(overview.getByTestId('robot-program')).toContainText('Pick bracket')
    await expect(overview).toContainText('Parts start')
    // before the first check too: it is what the check will run
    await page.goto('/skills/sk_valve#step-task')
    await expect(page.getByTestId('step-task')).toHaveAttribute('data-status', 'idle')
    await expect(page.getByTestId('task-overview').getByTestId('task-preview')).toBeVisible()
  }
})

/**
 * Records every text an element shows, in order: the state sequence the component goes through, so the
 * test checks the sequence and its end rather than catching a state inside a time window.
 */
async function recordTexts(page: Page, testId: string) {
  await page.evaluate((id) => {
    const el = document.querySelector(`[data-testid="${id}"]`)!
    const seen = [(el.textContent ?? '').trim()]
    ;(window as unknown as Record<string, string[]>)[`__seq_${id}`] = seen
    new MutationObserver(() => {
      const t = (el.textContent ?? '').trim()
      if (t !== seen[seen.length - 1]) seen.push(t)
    }).observe(el, { subtree: true, childList: true, characterData: true })
  }, testId)
  return () => page.evaluate((id) => (window as unknown as Record<string, string[]>)[`__seq_${id}`], testId)
}

/** The labels of `seq` that are in `labels`, in the order they first appeared. */
const firstSeen = (seq: string[], labels: string[]) => labels.filter((l) => seq.includes(l)).sort((a, b) => seq.indexOf(a) - seq.indexOf(b))

test('the task step previews the program in simulation, replay then the scripted expert', async ({ page }) => {
  test.setTimeout(REAL ? 300_000 : 60_000)
  // the mock streams the same frames 20 per tick, so the run's length does not depend on the machine's load
  if (!REAL) await page.addInitScript(() => localStorage.setItem('tt-robotics.mock.simspeed', '20'))
  await page.goto(`/skills/${skillId}#step-task`)
  await page.getByTestId('task-preview').click()
  const dlg = page.getByTestId('sim-preview')
  const status = dlg.getByTestId('sim-status')
  await expect(dlg.getByTestId('sim-viewer').locator('canvas')).toBeVisible({ timeout: 20_000 })
  await expect(status).toContainText('Not started')

  // the arm follows the expert's wrist: Starting, Playing (with the program's phases), Ended
  const statuses = await recordTexts(page, 'sim-status')
  const lines = await recordTexts(page, 'sim-line')
  await dlg.getByTestId('sim-play').click()
  await expect(status).toContainText('Ended', { timeout: REAL ? 200_000 : 30_000 })
  expect(firstSeen(await statuses(), ['Not started', 'Starting', 'Playing', 'Ended'])).toEqual(['Not started', 'Starting', 'Playing', 'Ended'])
  expect((await lines()).some((l) => l.startsWith('Now:'))).toBe(true)
  // a preview, never a trial or a result
  await expect(dlg.getByTestId('sim-line')).toContainText('The preview ended')
  await expect(dlg.getByTestId('sim-line')).not.toContainText(/success|passed|done/i)
  await expect(status).not.toContainText(/done|success/i)
  await dlg.getByTestId('sim-replay').click()

  // the scripted expert on a chosen seed, stopped: a real-time run, so Stop lands while it starts or
  // plays, and either way it is Stopped (a Stop while starting used to read "Not started")
  if (!REAL) await page.evaluate(() => localStorage.setItem('tt-robotics.mock.simspeed', '1'))
  await dlg.getByTestId('sim-mode-scripted').click()
  await expect(status).toContainText('Not started')
  await dlg.getByTestId('sim-seed').locator('input').fill('7')
  await dlg.getByTestId('sim-play').click()
  await expect(status).toContainText(/Starting|Playing/)
  await dlg.getByTestId('sim-stop').click()
  await expect(status).toContainText('Stopped')
  await expect(dlg.getByTestId('sim-play')).toHaveText('Play again')

  // closing ends the stream (the fixture fails the test on any console error)
  await page.keyboard.press('Escape')
  await expect(dlg).toBeHidden()
})

test('watch an evaluated episode: it replays as it was counted, and says it matches', async ({ page }) => {
  test.skip(REAL, 'needs a finished eval with a known failure; the mock has one')
  test.setTimeout(60_000)
  await page.addInitScript(() => localStorage.setItem('tt-robotics.mock.simspeed', '20'))
  await page.goto('/skills/sk_sort#step-eval')
  const grid = page.getByTestId('trial-grid')
  // from the failed episodes' table
  await grid.getByTestId('watch-target-3000006').click()
  const dlg = page.getByTestId('watch-episode')
  await expect(dlg).toContainText('Watch seed 3000006')
  await expect(dlg.getByTestId('watch-evaluated')).toContainText('Evaluated: failed (dropped the part: bracket slipped from the gripper on transfer)')
  await expect(dlg.getByTestId('sim-viewer').locator('canvas')).toBeVisible({ timeout: 20_000 })
  await expect(dlg.getByTestId('watch-status')).toContainText('Ended', { timeout: 30_000 })
  await expect(dlg.getByTestId('watch-line')).toContainText('The replay failed: bracket slipped from the gripper on transfer')
  await expect(dlg.getByTestId('watch-verdict')).toHaveText('The replay matches the evaluated trial: this is the episode that was counted.')
  await page.keyboard.press('Escape')
  await expect(dlg).toBeHidden()
  // from the grid, by keyboard: the first baseline episode
  await grid.getByTestId('episodes-test_id-baseline').getByRole('group').focus()
  await page.keyboard.press('Home')
  await page.keyboard.press('Enter')
  await expect(page.getByTestId('watch-episode')).toContainText('Watch seed 3000000')
  await expect(page.getByTestId('watch-episode')).toContainText('the scripted baseline')
  await expect(page.getByTestId('watch-verdict')).toContainText('matches the evaluated trial', { timeout: 30_000 })
})

for (const theme of ['light', 'dark'] as const) {
  test(`the simulation preview has no axe violations (${theme})`, async ({ page }) => {
    await page.addInitScript((t) => localStorage.setItem('tt-robotics-theme', t), theme)
    await page.goto(`/skills/${skillId}#step-task`)
    await page.getByTestId('task-preview').click()
    const dlg = page.getByTestId('sim-preview')
    await expect(dlg.getByTestId('sim-viewer').locator('canvas')).toBeVisible({ timeout: 20_000 })
    await dlg.getByTestId('sim-mode-scripted').click()
    await expect(dlg.getByTestId('sim-seed')).toBeVisible()
    await page.waitForTimeout(500)
    const results = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']).analyze()
    expect(results.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(' ')).join(', ')}`)).toEqual([])
  })
}
