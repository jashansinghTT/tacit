// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import AxeBuilder from '@axe-core/playwright'
import type { Page } from '@playwright/test'
import { test, expect, REAL } from './fixtures'

// The Datasets page (v3 card ui, step 2): validate a dataset against a running policy's spec, field by field, and
// convert between ROS 2 bags and LeRobot. The data card's endpoints are not built; the mock answers on the shapes ui
// proposes (lib/datasets.ts) with two example datasets.
test.skip(REAL, "mock data: the data card's endpoints are not built yet")

const BAG = '~/datasets/example-droid-rosbag'
const LEROBOT = '~/datasets/example-pick-bracket-lerobot'

async function axe(page: Page) {
  const results = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']).analyze()
  return results.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(' ')).join(', ')}`)
}

test('a ROS 2 bag that does not fit the running policy: each wrong field, and what the bag has instead', async ({ page }) => {
  await page.goto('/')
  await page.getByTestId('nav-datasets').click()
  await expect(page.getByTestId('page-title')).toHaveText('Datasets')
  // the running policies to check against; the one that answers is chosen
  await expect(page.getByTestId('validate-model-reference-policy')).toBeChecked()
  await page.getByTestId('validate-path').fill(BAG)
  await page.getByTestId('validate-run').click()
  await expect(page.getByTestId('job-view').getByTestId('command').first()).toHaveText(`tt robotics dataset validate '${BAG}' --model reference-policy --json`)
  const v = page.getByTestId('validation')
  await expect(v).toHaveAttribute('data-ok', 'false', { timeout: 20_000 })
  await expect(v).toContainText('Does not fit reference-policy')
  const errors = v.getByTestId('validation-errors')
  await expect(errors.locator('tr[data-field="state.obs"]')).toContainText('missing state group')
  await expect(errors.locator('tr[data-field="actions.gripper"]')).toContainText('missing action group')
  // streams this policy does not read are listed as such
  await expect(v.getByTestId('validation-mapping').locator('tr[data-used="false"]', { hasText: '/camera/wrist/image_raw' })).toContainText('Not used')
})

test('a LeRobot dataset recorded for the policy fits it, field by field', async ({ page }) => {
  await page.goto('/datasets')
  await page.getByTestId('validate-path').fill(LEROBOT)
  await page.getByTestId('validate-run').click()
  const v = page.getByTestId('validation')
  await expect(v).toHaveAttribute('data-ok', 'true', { timeout: 20_000 })
  await expect(v).toContainText('Fits reference-policy')
  await expect(v.getByTestId('validation-errors')).toHaveCount(0)
  await expect(v.getByTestId('validation-mapping').locator('tr[data-spec="actions.tcp_delta"]')).toContainText('action[0:3]')
})

test('convert the bag to LeRobot, then validate the copy from the same page', async ({ page }) => {
  await page.goto('/datasets')
  await page.getByTestId('convert-src').fill(BAG)
  await page.getByTestId('convert-to-lerobot').check()
  await page.getByTestId('convert-run').click()
  await expect(page.getByTestId('section-convert').getByTestId('job-view').getByTestId('command').first()).toHaveText(`tt robotics dataset convert '${BAG}' --to lerobot --json`)
  await expect(page.getByTestId('convert-done')).toContainText(`Wrote 12 episodes (4,320 frames) to ${BAG}-lerobot`, { timeout: 20_000 })
  await page.getByTestId('convert-validate').click()
  await expect(page.getByTestId('validate-path')).toHaveValue(`${BAG}-lerobot`)
})

test('a path with no dataset says so; fine-tuning says it is not available here', async ({ page }) => {
  await page.goto('/datasets')
  await page.getByTestId('validate-path').fill('~/datasets/nothing-here')
  await page.getByTestId('validate-run').click()
  await expect(page.getByTestId('failure-card')).toContainText('No dataset at ~/datasets/nothing-here', { timeout: 20_000 })
  await expect(page.getByTestId('finetune-note')).toContainText('not available')
})

test("in a build without the data card's endpoints the actions name their command", async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem('tt-robotics.mock.endpoints', 'models'))
  await page.goto('/datasets')
  // without core's status, there is no running policy to pick; the line names the command that lists them
  await expect(page.getByTestId('validate-policies-missing')).toContainText('tt robotics status')
  await page.getByTestId('convert-src').fill(BAG)
  await page.getByTestId('convert-run').click()
  await expect(page.getByTestId('convert-missing')).toContainText('tt robotics dataset convert SRC --to FORMAT')
  await expect(page.getByTestId('failure-card')).toHaveCount(0)
})

for (const theme of ['light', 'dark'] as const) {
  test(`Datasets and a validation have no axe violations (${theme})`, async ({ page }) => {
    await page.addInitScript((t) => localStorage.setItem('tt-robotics-theme', t), theme)
    await page.goto('/datasets')
    await expect(page.getByTestId('validate-model-reference-policy')).toBeChecked()
    expect(await axe(page)).toEqual([])
    await page.getByTestId('validate-path').fill(BAG)
    await page.getByTestId('validate-run').click()
    await expect(page.getByTestId('validation')).toBeVisible({ timeout: 20_000 })
    expect(await axe(page)).toEqual([])
  })
}
