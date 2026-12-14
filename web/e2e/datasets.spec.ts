// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import AxeBuilder from '@axe-core/playwright'
import type { Page } from '@playwright/test'
import { test, expect, REAL } from './fixtures'

// The Datasets page (v3 card ui): validate a dataset against a running policy's spec, field by field, convert between
// ROS 2 bags and LeRobot, and whether fine-tuning is available here, on the data card's endpoints (CONTRACT 2-3). The
// mock answers as data's build does, with two example datasets; a dataset that does not fit fails the job and the
// page names each field from its card.
test.skip(REAL, 'mock data: the two example datasets')

const HOME = '/home/tt-robotics'
const BAG = '~/datasets/example-droid-rosbag'
const LEROBOT = '~/datasets/example-pick-bracket-lerobot'

async function axe(page: Page) {
  // once what fades in has finished (a status pulse never ends)
  await page.waitForFunction(() => document.getAnimations().every((a) => a.playState !== 'running' || a.effect?.getComputedTiming().iterations === Infinity))
  const results = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']).analyze()
  return results.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(' ')).join(', ')}`)
}

test('a ROS 2 bag that does not fit the running policy: "does not fit", its fields, and what to try', async ({ page }) => {
  await page.goto('/')
  await page.getByTestId('nav-datasets').click()
  await expect(page.getByTestId('page-title')).toHaveText('Datasets')
  // the running policies to check against; the one that answers is chosen
  await expect(page.getByTestId('validate-model-reference-policy')).toBeChecked()
  await page.getByTestId('validate-path').fill(BAG)
  await page.getByTestId('validate-run').click()
  await expect(page.getByTestId('job-view').getByTestId('command').first()).toHaveText(`tt robotics dataset validate ${HOME}/datasets/example-droid-rosbag --model reference-policy`)
  // the command exits 1 with its report (core 23e769f): an answer, not a broken job
  const v = page.getByTestId('validation')
  await expect(v).toHaveAttribute('data-ok', 'false', { timeout: 20_000 })
  await expect(page.getByTestId('job-status')).toHaveText(/does not fit reference-policy/i)
  await expect(page.getByTestId('failure-card')).toHaveCount(0)
  await expect(v).toContainText('Does not fit reference-policy')
  await expect(v.getByTestId('validation-errors').locator('tr[data-field="state.obs"]')).toContainText('missing state group')
  await expect(v.getByTestId('validation-fields').locator('tr[data-field="actions.gripper"]')).toHaveAttribute('data-ok', 'false')
  await expect(v.getByTestId('validation-tries')).toContainText('--map state.obs=KEY')
  // the card's own Retry and log actions stay the job view's
  await expect(v.getByTestId('validation-tries')).not.toContainText('Run it again')
  await expect(v.getByTestId('validation-unused')).toContainText('/exterior_image_1_left/image_raw/compressed')
})

test('in a build that keeps no result for a failed command, the card names each field', async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem('tt-robotics.mock.failed-result', 'empty'))
  await page.goto('/datasets')
  await page.getByTestId('validate-path').fill(BAG)
  await page.getByTestId('validate-run').click()
  await expect(page.getByTestId('failure-card')).toContainText('4 fields of the dataset do not fit reference-policy', { timeout: 20_000 })
  const problems = page.getByTestId('validate-problems')
  await expect(problems).toContainText('state.obs: missing state group; expected 25 values')
  await expect(problems).toContainText('actions.gripper: missing action group')
  await expect(page.getByTestId('validation')).toHaveCount(0)
})

test('a LeRobot dataset recorded for the policy fits it, field by field', async ({ page }) => {
  await page.goto('/datasets')
  await page.getByTestId('validate-path').fill(LEROBOT)
  await page.getByTestId('validate-run').click()
  const v = page.getByTestId('validation')
  await expect(v).toHaveAttribute('data-ok', 'true', { timeout: 20_000 })
  await expect(v).toContainText('Fits reference-policy')
  await expect(v.getByTestId('validation-dataset')).toContainText('LeRobot v3.0: 50 episodes, 15,000 frames, 30 fps')
  const row = v.getByTestId('validation-fields').locator('tr[data-field="actions.tcp_delta"]')
  await expect(row).toContainText('action.tcp_delta: 3 values')
  await expect(row).toContainText('by name')
  await expect(row).toHaveAttribute('data-ok', 'true')
})

test('with no policy running, a dataset is checked against a spec on disk (a recording)', async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem('tt-robotics.mock.robotics', 'empty'))
  await page.goto('/datasets')
  await expect(page.getByTestId('validate-no-policy')).toContainText('No policy runs')
  // the only choice left is chosen
  await expect(page.getByTestId('validate-on-disk')).toBeChecked()
  await page.getByTestId('validate-path').fill(BAG)
  await page.getByTestId('validate-spec').fill('~/specs/GR00T-N1.7-3B-p150')
  await page.getByTestId('validate-run').click()
  await expect(page.getByTestId('job-view').getByTestId('command').first()).toHaveText(`tt robotics dataset validate ${HOME}/datasets/example-droid-rosbag --spec ${HOME}/specs/GR00T-N1.7-3B-p150`)
  const v = page.getByTestId('validation')
  await expect(v).toContainText('Does not fit GR00T-N1.7-3B-p150', { timeout: 20_000 })
  await expect(v.getByTestId('validation-errors').locator('tr[data-field="state.eef_9d"]')).toContainText('missing state group')
})

test('convert the bag to LeRobot, see each stream renamed, then validate the copy from the same page', async ({ page }) => {
  await page.goto('/datasets')
  await page.getByTestId('convert-src').fill(BAG)
  await page.getByTestId('convert-to-lerobot').check()
  await page.getByTestId('convert-run').click()
  const dst = `${HOME}/datasets/example-droid-rosbag-lerobot`
  await expect(page.getByTestId('section-convert').getByTestId('job-view').getByTestId('command').first()).toHaveText(`tt robotics dataset convert ${HOME}/datasets/example-droid-rosbag ${dst} --to lerobot`)
  const done = page.getByTestId('convert-done')
  await expect(done).toContainText(`Wrote 12 episodes (4,320 frames) to ${dst}: LeRobot v3.0`, { timeout: 20_000 })
  await expect(done.getByTestId('convert-names')).toContainText('observation.images.wrist_image_left')
  await expect(done.getByTestId('convert-next').getByTestId('command')).toHaveText(`tt robotics dataset validate ${dst} --model MODEL`)
  await page.getByTestId('convert-validate').click()
  await expect(page.getByTestId('validate-path')).toHaveValue(dst)
  // converting it again: the output exists, refused before a job, with what to do
  await page.getByTestId('convert-run').click()
  await expect(page.getByTestId('convert-error')).toContainText(`${dst} exists and is not empty.`)
  await expect(page.getByTestId('convert-error')).toContainText('Name a new directory as dst.')
})

test('a path with no dataset is refused at once; fine-tuning says why not and what a job would need', async ({ page }) => {
  await page.goto('/datasets')
  await page.getByTestId('validate-path').fill('~/datasets/nothing-here')
  await page.getByTestId('validate-run').click()
  await expect(page.getByTestId('validate-error')).toContainText(`No dataset at ${HOME}/datasets/nothing-here.`)
  await expect(page.getByTestId('job-view')).toHaveCount(0)
  await expect(page.getByTestId('finetune-why-not')).toContainText('Not available on this box.')
  await expect(page.getByTestId('finetune-X-VLA')).toContainText('within one Blackhole chip')
  await expect(page.getByTestId('section-finetune').getByTestId('command')).toHaveText('tt robotics finetune --list')
})

test("in a build without the data card's endpoints the actions name their command", async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem('tt-robotics.mock.endpoints', 'models'))
  await page.goto('/datasets')
  // without core's status, there is no running policy to pick; the line names the command that lists them
  await expect(page.getByTestId('validate-policies-missing')).toContainText('tt robotics status')
  await expect(page.getByTestId('finetune-missing')).toContainText('tt robotics finetune --list')
  await page.getByTestId('convert-src').fill(BAG)
  await page.getByTestId('convert-run').click()
  await expect(page.getByTestId('convert-missing')).toContainText('tt robotics dataset convert SRC DST --to FORMAT')
  await expect(page.getByTestId('failure-card')).toHaveCount(0)
})

for (const theme of ['light', 'dark'] as const) {
  test(`Datasets, a validation and a conversion have no axe violations (${theme})`, async ({ page }) => {
    test.setTimeout(90_000)
    await page.addInitScript((t) => localStorage.setItem('tt-robotics-theme', t), theme)
    await page.goto('/datasets')
    await expect(page.getByTestId('validate-model-reference-policy')).toBeChecked()
    await expect(page.getByTestId('finetune')).toBeVisible()
    expect(await axe(page)).toEqual([])
    await page.getByTestId('validate-path').fill(LEROBOT)
    await page.getByTestId('validate-run').click()
    await expect(page.getByTestId('validation')).toBeVisible({ timeout: 20_000 })
    expect(await axe(page)).toEqual([])
    await page.getByTestId('validate-path').fill(BAG)
    await page.getByTestId('validate-run').click()
    await expect(page.getByTestId('validation')).toHaveAttribute('data-ok', 'false', { timeout: 20_000 })
    expect(await axe(page)).toEqual([])
    await page.getByTestId('convert-src').fill(BAG)
    await page.getByTestId('convert-run').click()
    await expect(page.getByTestId('convert-done')).toBeVisible({ timeout: 20_000 })
    expect(await axe(page)).toEqual([])
  })
}
