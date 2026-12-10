// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import AxeBuilder from '@axe-core/playwright'
import type { Page } from '@playwright/test'
import { fileURLToPath } from 'node:url'
import { test, expect, settle } from '../v2/lib'

// v3 acceptance for ui step 2's pages on the real app: Train (680.UI), Datasets (686.UI) and a model's Bench tab
// (684.UI). Train and Datasets are read and device-free (specs from tests/fixtures/policy); playing a run in the
// simulator runs on the CPU and only with QA_LOAD=1; Bench sends 5 requests to the policy that serves.

const AXE_TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']
const FIX = fileURLToPath(new URL('../../../tests/fixtures/', import.meta.url))
const N17 = `${FIX}policy/GR00T-N1.7-3B-p150`

async function api<T>(page: Page, path: string): Promise<T> {
  const r = await page.request.get(path)
  expect(r.status(), `GET ${path}`).toBe(200)
  return (await r.json()) as T
}

async function axe(page: Page) {
  await settle(page) // dialogs fade in: measure contrast once they are opaque
  const r = await new AxeBuilder({ page }).withTags(AXE_TAGS).analyze()
  expect(r.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(' ')).join(', ')}`)).toEqual([])
}

type Chip = { id: number; free: boolean; holder: { name: string } | null }
type Run = { id: string; state: string; checkpoint: string | null; backend: string }

test('680.UI Train shows each chip as /chips does, the tasks, and the runs with a checkpoint', async ({ page }) => {
  const chips = (await api<{ chips: Chip[] }>(page, '/api/robotics/chips')).chips
  const tasks = (await api<{ tasks: { name: string }[] }>(page, '/api/robotics/train/tasks')).tasks
  const runs = (await api<{ runs: Run[] }>(page, '/api/robotics/train/runs')).runs
  await page.goto('/train')
  await expect(page.getByTestId('page-train')).toBeVisible()
  for (const c of chips) await expect(page.getByTestId(`chip-${c.id}`)).toHaveAttribute('data-free', String(c.free))
  for (const t of tasks) await expect(page.getByTestId(`task-${t.name}`)).toBeVisible()
  if (chips.every((c) => !c.free)) {
    await page.getByTestId('backend-tt').check()
    await expect(page.getByTestId('chips-note')).toContainText(/no chip is free/i)
  }
  const done = runs.find((r) => r.state === 'done' && r.checkpoint)
  test.skip(!done, 'no finished run in this home (train one with QA_LOAD=1 tests/e2e/v3 first)')
  await expect(page.getByTestId(`run-${done!.id}`)).toBeVisible()
  await page.getByTestId(`open-run-${done!.id}`).click()
  const detail = page.getByTestId('run-detail')
  await expect(detail).toHaveAttribute('data-run', done!.id)
  await expect(page.getByTestId('run-checkpoint').locator('input')).toHaveValue(done!.checkpoint!)
  await axe(page)
  if (process.env.QA_LOAD !== '1') return
  await page.getByTestId('run-play').click()
  await expect(detail.getByTestId('job-view').getByTestId('command').first()).toHaveText(`tt robotics sim --checkpoint ${done!.id}`)
  await expect(detail.getByTestId('sim-result')).toBeVisible({ timeout: 120_000 })
})

test('686.UI Datasets names every field a dataset misses against a spec on disk, and passes one that fits', async ({ page }) => {
  await page.goto('/datasets')
  await expect(page.getByTestId('page-datasets')).toBeVisible()
  await page.getByTestId('validate-on-disk').check()
  await page.getByTestId('validate-spec').fill(N17)
  await page.getByTestId('validate-path').fill(`${FIX}datasets/lerobot-v21-mismatch`)
  await page.getByTestId('validate-run').click()
  await expect(page.getByTestId('job-view').getByTestId('command').first()).toHaveText(
    `tt robotics dataset validate ${FIX}datasets/lerobot-v21-mismatch --spec ${N17}`,
  )
  // a dataset that does not fit is an answer, not a broken job (core 23e769f, ui f697b1b): the report, field by field
  const v = page.getByTestId('validation')
  await expect(v).toHaveAttribute('data-ok', 'false', { timeout: 60_000 })
  await expect(v).toContainText('Does not fit GR00T-N1.7-3B-p150')
  await expect(page.getByTestId('failure-card')).toHaveCount(0)
  for (const f of ['images.wrist_image_left', 'images.exterior_image_1_left', 'state.joint_position', 'actions.eef_9d']) {
    await expect(v.getByTestId('validation-errors').locator(`tr[data-field="${f}"]`)).toBeVisible()
  }
  await axe(page)
  await page.getByTestId('validate-path').fill(`${FIX}datasets/lerobot-v3-droid`)
  await page.getByTestId('validate-run').click()
  await expect(page.getByTestId('validation')).toHaveAttribute('data-ok', 'true', { timeout: 60_000 })
})

test('686.UI Finetune says why not and what a job would need', async ({ page }) => {
  await page.goto('/datasets')
  await expect(page.getByTestId('finetune-why-not')).toContainText(/no framework/i)
  await expect(page.getByTestId('finetune')).toContainText(/estimate/i)
})

test('684.UI Bench splits the latencies and gives the control rate (5 requests)', async ({ page }) => {
  const status = await api<{ models: { name: string; role: string | null; health: string }[] }>(page, '/api/robotics/status')
  const p = status.models.filter((m) => m.role === 'policy' && (m.health === 'ready' || m.health === 'busy'))
  test.skip(p.length !== 1, 'needs exactly one robot policy serving')
  await page.goto(`/models/${p[0].name}?tab=bench`)
  await page.getByTestId('bench-n').locator('input').fill('5')
  await page.getByTestId('bench-run').click()
  await expect(page.getByTestId('job-view').getByTestId('command').first()).toHaveText(`tt robotics bench ${p[0].name} --requests 5`)
  const quiet = page.getByTestId('bench-quiet')
  await expect(quiet).toBeVisible({ timeout: 120_000 })
  await expect(page.getByTestId('bench-quiet-latency')).toContainText(/client/i)
  await expect(page.getByTestId('bench-quiet-latency')).toContainText(/server/i)
  await expect(page.getByTestId('bench-quiet-supported')).toContainText('Hz')
  await axe(page)
})
