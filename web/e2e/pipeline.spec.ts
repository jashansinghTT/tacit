// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import type { Page } from '@playwright/test'
import AxeBuilder from '@axe-core/playwright'
import { test, expect, REAL } from './fixtures'

// Skill → Pipeline (design brief 9 and 10): every step a CLI step panel, with the robot results.
test.skip(REAL, 'runs and writes mock data; the real-stack flows live in qa')

const panel = (page: import('@playwright/test').Page, key: string) => page.getByTestId(`step-${key}`)
const command = (page: import('@playwright/test').Page, key: string) => page.getByTestId(`step-${key}-command`).getByTestId('command')

test('every step shows the exact command the backend gives', async ({ page }) => {
  await page.goto('/skills/sk_sort')
  await expect(page.getByTestId('skill-pipeline')).toBeVisible()
  await expect(page.getByTestId('page-title')).toHaveText('Kit an M6 bracket set')
  for (const key of ['skill', 'task', 'dataset', 'train', 'eval', 'export', 'deploy']) await expect(panel(page, key)).toBeVisible()
  await expect(command(page, 'skill')).toHaveText('tt robotics demo skill process sk_sort')
  await expect(command(page, 'task')).toHaveText('tt robotics demo task check sk_sort')
  await expect(command(page, 'dataset')).toHaveText('tt robotics demo dataset build sk_sort --preset realistic')
  await expect(command(page, 'train')).toHaveText('tt robotics demo train ds_8k2m --steps 20000 --seeds 3')
  await expect(command(page, 'eval')).toHaveText('tt robotics demo eval tr_5q1x --skill sk_sort --split test-id --episodes 100 --baseline scripted')
  await expect(command(page, 'export')).toHaveText('tt robotics demo export ds_8k2m --format lerobot')
  // done steps are folded to their one-line result; the next one is open with the primary Run
  await expect(panel(page, 'train')).toHaveAttribute('data-status', 'done')
  await expect(page.getByTestId('step-train-result-line')).toContainText('best seed')
  await expect(page.getByTestId('step-export-run')).toHaveClass(/vesper-button-primary/)
})

test('a step waiting on an earlier one says what it needs and has no command yet', async ({ page }) => {
  await page.goto('/skills/sk_valve')
  await expect(panel(page, 'train')).toHaveAttribute('data-status', 'waiting')
  await expect(page.getByTestId('step-train-needs')).toHaveText('Needs: 03 Build a dataset')
  await expect(page.getByTestId('step-train-command')).toHaveCount(0)
  await expect(page.getByTestId('step-train-run')).toBeDisabled()
})

test('the results: task splits, dataset, training curves, evaluation with intervals', async ({ page }) => {
  await page.goto('/skills/sk_sort')
  await page.getByTestId('step-task-toggle').click()
  await expect(page.getByTestId('result-task').getByTestId('rate-bar')).toHaveCount(3)
  await page.getByTestId('step-dataset-toggle').click()
  await expect(page.getByTestId('result-dataset')).toContainText('LeRobot v3.0 validated')
  await expect(page.getByTestId('result-dataset')).toContainText('869 of 1,000')
  await page.getByTestId('step-train-toggle').click()
  await expect(page.getByTestId('loss-chart')).toBeVisible()
  await expect(page.getByTestId('simval-chart')).toBeVisible()
  await expect(page.getByTestId('seeds-table').locator('tbody tr')).toHaveCount(3)
  // the loss chart reads out a step on hover
  const svg = page.getByTestId('loss-chart').locator('svg')
  await svg.scrollIntoViewIfNeeded()
  const box = (await svg.boundingBox())!
  await page.mouse.move(box.x + box.width * 0.6, box.y + box.height / 2)
  await expect(page.getByTestId('loss-chart')).toContainText('training')
  await page.getByTestId('step-eval-toggle').click()
  const row = page.getByTestId('eval-test_id')
  await expect(row).toContainText('97/100 = 97%')
  await expect(row).toContainText('95% CI 91.5-99.0')
  await expect(row).toContainText('99/100')
  await expect(row.getByTestId('diff-bar')).toHaveAccessibleName(/−2\.0 points/)
  await expect(page.getByTestId('robot-ready')).toHaveText('Robot-ready')
  await expect(page.getByTestId('failures-test_id')).toContainText('dropped the part')
  // every episode from the eval's CSV: a cell per seed, the failures listed
  const grid = page.getByTestId('trial-grid')
  await expect(grid.getByTestId('episodes-test_id-target').getByTestId('episode-cell')).toHaveCount(100)
  await expect(grid.getByTestId('episodes-test_id-target').locator('[data-state="failed"]')).toHaveCount(3)
  await expect(grid.getByTestId('episodes-test_id-baseline').locator('[data-state="failed"]')).toHaveCount(1)
  await expect(grid.getByTestId('failed-episodes').locator('tbody tr')).toHaveCount(4)
  await expect(grid.getByTestId('failed-episodes')).toContainText('3000006')
  // hover and the arrow keys read an episode out
  await grid.getByTestId('episodes-test_id-target').locator('[data-state="failed"]').first().hover()
  await expect(grid.getByTestId('episode-tip')).toContainText('Seed 3000006: failed (dropped the part')
  await grid.getByTestId('episodes-test_id-target').getByRole('group').focus()
  await page.keyboard.press('End')
  await expect(grid.getByTestId('episode-tip')).toContainText('Seed 3000099: succeeded')
})

test('editing a param previews the backend command; Run starts the job with that command', async ({ page }) => {
  await page.goto('/skills/sk_valve')
  const p = panel(page, 'dataset')
  await page.getByTestId('step-dataset-toggle').click()
  await p.getByRole('spinbutton').first().fill('200')
  await expect(command(page, 'dataset')).toHaveText('tt robotics demo dataset build sk_valve --preset realistic --episodes 200')
  await expect(page.getByTestId('step-dataset-command')).toContainText('With your settings')
  await page.getByTestId('step-dataset-run').click()
  await expect(p).toHaveAttribute('data-status', /queued|running/)
  await expect(p.getByTestId('checklist')).toBeVisible()
  await expect(p.getByTestId('log-tail')).toBeVisible()
  // the command the job runs is the one that was shown
  await p.getByTestId('log-full').click()
  const modal = page.getByTestId('job-log-modal')
  await expect(modal).toContainText('tt robotics demo dataset build sk_valve --preset realistic --episodes 200')
  await page.keyboard.press('Escape')
  await expect(p).toHaveAttribute('data-status', 'done', { timeout: 20_000 })
  await expect(page.getByTestId('step-dataset-result-line')).toContainText('episodes kept')
})

test('Cancel stops a running step', async ({ page }) => {
  await page.goto('/skills/sk_valve')
  await page.getByTestId('step-task-run').click()
  await expect(panel(page, 'task')).toHaveAttribute('data-status', /queued|running/)
  await page.getByTestId('step-task-cancel').click()
  await expect(panel(page, 'task')).toHaveAttribute('data-status', 'cancelled', { timeout: 10_000 })
})

test('a step that fails shows a failure card with what to try', async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem('tt-robotics.mock.fault', 'export'))
  await page.goto('/skills/sk_sort')
  await page.getByTestId('step-export-run').click()
  const card = panel(page, 'export').getByTestId('failure-card')
  await expect(card).toBeVisible({ timeout: 10_000 })
  // it happened while the page was open, so it is announced
  await expect(card).toHaveAttribute('role', 'alert')
  await expect(card.getByTestId('failure-cause')).toHaveText('injected fault (TT_ROBOTICS_FAULT)')
  await expect(card.getByTestId('failure-consequence')).toContainText('did not run')
  await expect(card.getByTestId('failure-retry')).toBeVisible()
  await expect(card.getByTestId('failure-command').getByTestId('command')).toHaveText('unset TT_ROBOTICS_FAULT')
  await expect(page.getByTestId('step-export-run')).toHaveText('Retry')
  // a Retry that fails again at once is announced too (qa H9: it failed before the panel saw it run)
  const first = await panel(page, 'export').getAttribute('data-job')
  await card.getByTestId('failure-retry').click()
  await expect(panel(page, 'export')).not.toHaveAttribute('data-job', first ?? '')
  await expect(panel(page, 'export').getByTestId('failure-card')).toHaveAttribute('role', 'alert')
})

test('Run remaining steps is one job with its own command, and each step shows its part', async ({ page }) => {
  test.setTimeout(120_000)
  await page.goto('/skills/sk_sort')
  // DECISIONS 29: the skill step carries run_all; the panel shows its command
  await expect(command(page, 'run')).toHaveText(/^tt robotics demo run sk_sort --preset realistic( --from \w+)?$/)
  const shown = (await command(page, 'run').textContent()) ?? ''
  await page.getByTestId('step-run-run').click()
  const run = panel(page, 'run')
  await expect(run).toHaveAttribute('data-status', /queued|running/)
  // the job runs the command that was shown
  await run.getByTestId('log-full').click()
  await expect(page.getByTestId('job-log-modal').filter({ visible: true })).toContainText(shown)
  await page.keyboard.press('Escape')
  // as the app's run job: skill to evaluation, the processed skill skipped
  const checklist = run.getByTestId('checklist')
  await expect(checklist).toContainText('Evaluate')
  await expect(checklist).not.toContainText('Export')
  await expect(panel(page, 'eval')).toHaveAttribute('data-status', /queued|running/)
  // leaving and coming back mid-run still shows the run going: the panel finds the skill's newest run
  // job (the mock backend lives in the page, so this navigates in the app instead of reloading)
  await page.getByRole('link', { name: 'Skills', exact: true }).first().click()
  await page.getByTestId('skill-link-sk_sort').click()
  await expect(panel(page, 'run')).toHaveAttribute('data-status', /queued|running/)
  // the run re-runs task to evaluation, as the app does (about 40 s in the mock)
  await expect(panel(page, 'eval')).toHaveAttribute('data-status', 'done', { timeout: 75_000 })
  await expect(panel(page, 'run')).toHaveAttribute('data-status', 'done', { timeout: 20_000 })
  await expect(page.getByTestId('step-eval-toggle')).toHaveAttribute('aria-expanded', 'true')
  await expect(page.getByTestId('eval-table')).toBeVisible()
})

test('the export result reads the LeRobot validator report', async ({ page }) => {
  await page.goto('/skills/sk_sort')
  await page.getByTestId('step-export-run').click()
  // a run started now would trip over the export: it waits, and says for what
  await expect(panel(page, 'run')).toHaveAttribute('data-status', 'waiting')
  await expect(page.getByTestId('step-run-needs')).toHaveText('Needs: 06 Export to finish')
  await expect(panel(page, 'export')).toHaveAttribute('data-status', 'done', { timeout: 20_000 })
  await expect(panel(page, 'run')).not.toHaveAttribute('data-status', 'waiting')
  const result = page.getByTestId('result-export')
  await expect(result).toContainText('Valid')
  await expect(result).toContainText('LeRobot v3.0: 869 episodes, 412,775 frames')
  await expect(page.getByTestId('export-files').locator('tbody tr')).toHaveCount(5)
})

test('robot steps wait for the processed skill (DECISIONS 34)', async ({ page }) => {
  await page.goto('/skills/sk_flange')
  for (const key of ['task', 'dataset', 'train']) {
    await expect(panel(page, key)).toHaveAttribute('data-status', 'waiting')
    await expect(page.getByTestId(`step-${key}-needs`)).toHaveText('Needs: 01 process the video')
  }
  await expect(panel(page, 'run')).toHaveCount(0)
})

test('old tab links land on the new tabs; consent is edited from the menu', async ({ page }) => {
  await page.goto('/skills/sk_sort?tab=verify')
  await expect(page.getByTestId('skill-tab-pipeline')).toHaveAttribute('aria-selected', 'true')
  await page.goto('/skills/sk_sort?tab=sop')
  await expect(page.getByTestId('skill-tab-lesson')).toHaveAttribute('aria-selected', 'true')
  await expect(page.getByTestId('lesson-sop')).toBeVisible()
  await page.goto('/skills/sk_sort')
  await page.getByTestId('skill-actions').click()
  await page.getByRole('menuitem', { name: 'Edit consent' }).click()
  const box = page.getByTestId('consent-checkbox')
  const was = await box.locator('input').isChecked()
  await box.click()
  await page.getByTestId('consent-save').click()
  await expect(page.getByTestId('skill-meta')).toContainText(was ? 'no consent yet' : 'consent given')
})

for (const theme of ['light', 'dark'] as const) {
  test(`the pipeline has no axe violations (${theme})`, async ({ page }) => {
    await page.addInitScript((t) => localStorage.setItem('tt-robotics-theme', t), theme)
    await page.goto('/skills/sk_sort')
    for (const key of ['skill', 'task', 'dataset', 'train', 'eval']) await page.getByTestId(`step-${key}-toggle`).click()
    await expect(page.getByTestId('eval-table')).toBeVisible()
    await expect(page.getByTestId('loss-chart')).toBeVisible()
    await expect(page.getByTestId('trial-grid')).toBeVisible()
    await expect(page.getByTestId('task-overview')).toBeVisible()
    await expect(page.getByTestId('show-rebuild')).toBeVisible()
    const results = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']).analyze()
    expect(results.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(' ')).join(', ')}`)).toEqual([])
  })
}

/** Opens a step's panel if it is folded (the next step starts open). */
async function openStep(page: Page, key: string) {
  const toggle = page.getByTestId(`step-${key}-toggle`)
  if ((await toggle.getAttribute('aria-expanded')) !== 'true') await toggle.click()
  await expect(toggle).toHaveAttribute('aria-expanded', 'true')
}

/** Picks an option of a step's enum param (a Vesper Select). */
async function pick(page: Page, key: string, label: string, option: string) {
  await panel(page, key).getByRole('combobox', { name: label }).click()
  await page.getByRole('option', { name: option, exact: true }).click()
}

test('exports: ROS 2 MCAP from the dataset, ONNX from the newest trained run', async ({ page }) => {
  test.setTimeout(90_000)
  await page.goto('/skills/sk_sort')
  await openStep(page, 'export')
  // MCAP: the dataset, one file per episode, its topics
  await pick(page, 'export', 'Format', 'ROS 2 MCAP')
  await expect(command(page, 'export')).toHaveText('tt robotics demo export ds_8k2m --format mcap')
  await page.getByTestId('step-export-run').click()
  await expect(panel(page, 'export')).toHaveAttribute('data-status', 'done', { timeout: 30_000 })
  const result = page.getByTestId('result-export')
  await expect(result).toContainText('ROS 2 MCAP: 869 episodes, 869 files decoded back')
  await expect(result.getByTestId('export-topics')).toContainText('/joint_states')
  await expect(result.getByTestId('export-files').locator('tbody tr')).toHaveCount(20)
  await expect(result).toContainText('849 more files are in the download.')
  // ONNX: the export's source becomes the newest trained run
  await pick(page, 'export', 'Format', 'ONNX (the policy)')
  await expect(command(page, 'export')).toHaveText('tt robotics demo export tr_5q1x --format onnx')
  await page.getByTestId('step-export-run').click()
  await expect(panel(page, 'export')).toHaveAttribute('data-status', /queued|running/)
  await expect(panel(page, 'export')).toHaveAttribute('data-status', 'done', { timeout: 30_000 })
  await expect(page.getByTestId('result-export')).toContainText('ONNX Runtime against torch on 8 samples')
})

test('a Run the box refuses says why and what to do instead', async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem('tt-robotics.mock.noextra', '1'))
  await page.goto('/skills/sk_sort')
  await openStep(page, 'export')
  await pick(page, 'export', 'Format', 'ROS 2 MCAP')
  await page.getByTestId('step-export-run').click()
  const refusal = page.getByTestId('step-export-refusal')
  await expect(refusal).toHaveAttribute('role', 'alert')
  await expect(refusal).toContainText('Export did not start: --format mcap needs the mcap_ros2 package, which is not installed here')
  await expect(page.getByTestId('step-export-next-step')).toHaveText("Instead: install TT-Robotics' robot extra, or export lerobot (v3.0), lerobot-v21 or npz.")
  await expect(panel(page, 'export')).not.toHaveAttribute('data-status', /queued|running/)
  // changing a setting clears it
  await pick(page, 'export', 'Format', 'LeRobot v3')
  await expect(refusal).toHaveCount(0)
})

test("a step's results name the command that produced them", async ({ page }) => {
  await page.goto('/skills/sk_sort#step-train')
  // the last run ran the command shown
  await expect(page.getByTestId('step-train-last-run')).toHaveText('The last run used this command.')
  // edit the settings: the command above is the next run's; the last run's own stays with its results
  await panel(page, 'train').getByLabel('Steps').fill('5000')
  await expect(command(page, 'train')).toHaveText('tt robotics demo train ds_8k2m --steps 5000 --seeds 3')
  await expect(page.getByTestId('step-train-last-run-command').getByTestId('command')).toHaveText('tt robotics demo train ds_8k2m --steps 20000 --seeds 3')
})

test('deploy serves the policy, says how it matches training, and stops', async ({ page }) => {
  test.setTimeout(60_000)
  await page.goto('/skills/sk_sort#step-deploy')
  await expect(command(page, 'deploy')).toHaveText('tt robotics demo deploy tr_5q1x')
  await page.getByTestId('step-deploy-run').click()
  await expect(panel(page, 'deploy')).toHaveAttribute('data-status', 'done', { timeout: 30_000 })
  const status = page.getByTestId('deploy-status')
  await expect(status).toContainText('Serving')
  await expect(status).toContainText('tr_5q1x at http://127.0.0.1:21031')
  await expect(status).toContainText('largest difference 2.1e-6 (allowed 1e-4)')
  await expect(status).toContainText('p50 1.80 ms, p99 4.60 ms')
  // a soak against the server: its command first, then the deploy step follows the soak job
  await page.getByTestId('soak-minutes').locator('input').fill('10')
  await expect(page.getByTestId('soak-command').getByTestId('command')).toHaveText('tt robotics demo deploy tr_5q1x --soak 10m')
  await page.getByTestId('soak-start').click()
  await expect(panel(page, 'deploy')).toHaveAttribute('data-status', /queued|running/)
  await expect(page.getByTestId('soak-start')).toBeDisabled()
  await expect(panel(page, 'deploy')).toHaveAttribute('data-status', 'done', { timeout: 20_000 })
  await expect(status).toContainText('30 episodes, 29/30 = 97%')
  await page.getByTestId('deploy-stop').click()
  await expect(status).toContainText('Stopped')
  await expect(page.getByTestId('deploy-stop')).toHaveCount(0)
})
