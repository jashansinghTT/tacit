// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import AxeBuilder from '@axe-core/playwright'
import type { Page } from '@playwright/test'
import { test, expect, REAL } from './fixtures'

// The Train page (v3 card ui, step 2): who holds each chip, the tasks, starting a run, its live log, the runs with
// their reward curve and checkpoint, and playback. On the mock: train's tasks and the two runs it made on this box's
// CPU (their real curves); chips held by whatever the Models mock runs. On the real API (train's endpoints are on main
// since c0d0eaa) the same flow is the human pass, evidence/ui/680-ui-human.md.
test.skip(REAL, 'mock data: the seeded runs and the Models mock as chip holders')

async function axe(page: Page) {
  const results = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']).analyze()
  return results.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(' ')).join(', ')}`)
}

test('Train shows who holds each chip, the tasks, and the runs made on this box', async ({ page }) => {
  await page.goto('/')
  await page.getByTestId('nav-train').click()
  await expect(page.getByTestId('page-title')).toHaveText('Train')
  await expect(page.getByTestId('chip-0')).toContainText('Held by cohost-vision')
  await expect(page.getByTestId('chip-3')).toHaveAttribute('data-free', 'false')
  for (const t of ['cartpole', 'pendulum', 'tracking12', 'g1-walk', 'remote']) await expect(page.getByTestId(`task-${t}`)).toBeVisible()
  await expect(page.getByTestId('task-cartpole')).toContainText('return 500 (the maximum)')
  // every chip held: the form starts on the CPU, and the chips say why they cannot be ticked
  await expect(page.getByTestId('backend-cpu')).toBeChecked()
  await page.getByTestId('backend-tt').check()
  await expect(page.getByTestId('chips-note')).toContainText('No chip is free now')
  await expect(page.getByTestId('pick-chip-3').locator('input')).toBeDisabled()
  const runs = page.getByTestId('runs-table').locator('tbody tr')
  await expect(runs).toHaveCount(2)
  await expect(page.getByTestId('run-tr_20261210-181702-pendulum')).toHaveAttribute('data-state', 'stopped')
  await expect(page.getByTestId('run-tr_20261210-181611-cartpole')).toContainText('500.0')
})

test('a chip run with no free chip is refused, naming the holders and what frees one', async ({ page }) => {
  await page.goto('/train')
  await page.getByTestId('task-tracking12').click()
  await page.getByTestId('backend-tt').check()
  await page.getByTestId('train-start').click()
  const refusal = page.getByTestId('train-refusal')
  await expect(refusal).toHaveAttribute('data-code', 'chips_busy')
  await expect(refusal).toContainText('No free chip')
  await expect(refusal).toContainText('chip 3: changh95/GR00T-N1.7-3B-p150')
  await expect(refusal.getByTestId('command')).toHaveText('tt robotics stop gr00t')
  await expect(page.getByTestId('job-view')).toHaveCount(0)
})

test('train cart-pole on the CPU: the exact command, the live log, then the run with its curve and checkpoint', async ({ page }) => {
  test.setTimeout(90_000)
  await page.goto('/train')
  await page.getByTestId('task-cartpole').click()
  await page.getByTestId('backend-cpu').check()
  await page.getByTestId('train-start').click()
  const job = page.getByTestId('job-view')
  await expect(job.getByTestId('command').first()).toHaveText('tt robotics train cartpole --backend cpu')
  await expect(job.getByRole('log')).toContainText('(live) iteration')
  await expect(page.getByTestId('train-done')).toContainText('Done: cartpole, 100/100 iterations, reward 500.0', { timeout: 30_000 })
  // the new run is first, shown with its reward curve and its checkpoint
  const first = page.getByTestId('runs-table').locator('tbody tr').first()
  await expect(first).toHaveAttribute('data-state', 'done')
  await expect(page.getByTestId('run-detail').getByTestId('reward-chart')).toBeVisible()
  await expect(page.getByTestId('run-checkpoint').locator('input')).toHaveValue(/model_99\.pt$/)
})

test("a run's reward curve and checkpoint, and playing it in the simulator", async ({ page }) => {
  await page.goto('/train')
  await page.getByTestId('open-run-tr_20261210-181611-cartpole').click()
  const detail = page.getByTestId('run-detail')
  await expect(detail).toHaveAttribute('data-run', 'tr_20261210-181611-cartpole')
  await expect(detail.getByTestId('reward-chart').getByRole('img')).toHaveAccessibleName(/Reward from 22\.1 at iteration 1 to 500 at iteration 100/)
  await page.getByTestId('run-play').click()
  await expect(detail.getByTestId('job-view').getByTestId('command').first()).toHaveText('tt robotics sim --checkpoint tr_20261210-181611-cartpole')
  const result = detail.getByTestId('sim-result')
  await expect(result.getByTestId('sim-checked')).toHaveText('Task check: 64 of 64', { timeout: 20_000 })
  // the player reads video_url; the path on the box is there to copy
  await expect(result.getByTestId('sim-video')).toHaveAttribute('src', '/mock/sim/cartpole.mp4')
  await expect(result.getByTestId('sim-video-path').locator('input')).toHaveValue(/\/data\/sim\/sim_\d{8}-\d{6}-cartpole\/cartpole\.mp4$/)
})

test('take a chip a model holds: a plain warning of what stops and that it comes back; then it is served again', async ({ page }) => {
  test.setTimeout(90_000)
  await page.goto('/train')
  await page.getByTestId('backend-tt').check()
  await expect(page.getByTestId('pick-chip-3').locator('input')).toBeDisabled()
  await page.getByTestId('train-take').click()
  await expect(page.getByTestId('pick-chip-3').locator('input')).toBeEnabled()
  await page.getByTestId('task-cartpole').click()
  await page.getByTestId('pick-chip-3').click()
  const warning = page.getByTestId('take-warning')
  await expect(warning).toContainText('This run stops changh95/GR00T-N1.7-3B-p150 (chip 3) through tt')
  await expect(warning).toContainText('serves it again on the same chip and port when the run ends, however it ends')
  await expect(warning).toContainText('tt robotics train --restore')
  expect(await axe(page)).toEqual([])
  await page.getByTestId('train-start').click()
  const job = page.getByTestId('job-view').first()
  await expect(job.getByTestId('command').first()).toHaveText('tt robotics train cartpole --backend tt --chips 3 --take-chips')
  await expect(job.getByRole('log')).toContainText('Stopped gr00t on chip 3 through tt')
  await expect(page.getByTestId('train-done')).toBeVisible({ timeout: 30_000 })
  await expect(job.getByRole('log')).toContainText('Served gr00t again on chip 3, port 21030')
  const first = page.getByTestId('runs-table').locator('tbody tr').first()
  const id = (await first.getAttribute('data-testid'))!.replace(/^run-/, '')
  await page.getByTestId(`open-run-${id}`).click()
  await expect(page.getByTestId('taken-gr00t')).toHaveAttribute('data-state', 'restored')
  await expect(page.getByTestId('run-taken')).toContainText('gr00t (chip 3, port 21030): served again')
})

test('in a build whose POST /train cannot take chips yet, the page names the command instead of starting', async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem('tt-robotics.mock.take-chips', 'unbuilt'))
  await page.goto('/train')
  await page.getByTestId('backend-tt').check()
  await page.getByTestId('train-take').click()
  await page.getByTestId('pick-chip-3').click()
  await expect(page.getByTestId('take-warning')).toBeVisible()
  await expect(page.getByTestId('take-missing')).toContainText('tt robotics train TASK --chips N --take-chips')
  await expect(page.getByTestId('train-start')).toBeDisabled()
})

test("in a build without train's endpoints the page names the commands instead of failing", async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem('tt-robotics.mock.endpoints', 'models'))
  await page.goto('/train')
  await expect(page.getByTestId('chips-missing')).toContainText('tt robotics train --list')
  await expect(page.getByTestId('tasks-missing')).toContainText('tt robotics train TASK')
  await expect(page.getByTestId('runs-missing')).toContainText('tt robotics train TASK --json')
  await expect(page.getByTestId('failure-card')).toHaveCount(0)
})

for (const theme of ['light', 'dark'] as const) {
  test(`Train and a run's detail have no axe violations (${theme})`, async ({ page }) => {
    await page.addInitScript((t) => localStorage.setItem('tt-robotics-theme', t), theme)
    await page.goto('/train')
    await expect(page.getByTestId('run-detail').getByTestId('reward-chart')).toBeVisible()
    await page.waitForTimeout(400)
    expect(await axe(page)).toEqual([])
    // a run opened from the table (its button then reads "Shown below") and played
    await page.getByTestId('open-run-tr_20261210-181611-cartpole').click()
    await page.getByTestId('run-play').click()
    await expect(page.getByTestId('sim-result')).toBeVisible({ timeout: 20_000 })
    expect(await axe(page)).toEqual([])
    await page.getByTestId('task-tracking12').click()
    await page.getByTestId('backend-tt').check()
    await page.getByTestId('train-start').click()
    await expect(page.getByTestId('train-refusal')).toBeVisible()
    expect(await axe(page)).toEqual([])
  })
}
