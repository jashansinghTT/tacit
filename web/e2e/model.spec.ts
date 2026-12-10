// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import AxeBuilder from '@axe-core/playwright'
import type { Page } from '@playwright/test'
import { test, expect, REAL } from './fixtures'

// A running model's page (v3 card ui, step 2): Overview, and for a policy Spec, Check, Bench and Sim, on the mock
// backend's copy of this box. On this box the policy that answers is the CPU reference server (GR00T N1.6 and N1.7
// stall at load on chip 3), so the tabs are exercised on it and gr00t shows the "still starting" answer.
test.skip(REAL, 'mock data: policy and train endpoints are not merged yet')

async function axe(page: Page) {
  const results = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']).analyze()
  return results.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(' ')).join(', ')}`)
}

test('a running policy opens from Models with its overview: where it runs, its endpoint and log', async ({ page }) => {
  await page.goto('/')
  await page.getByTestId('open-reference-policy').click()
  await expect(page).toHaveURL(/\/models\/reference-policy$/)
  await expect(page.getByTestId('page-title')).toHaveText('reference-policy')
  await expect(page.getByRole('link', { name: 'Models' }).first()).toBeVisible()
  const facts = page.getByTestId('model-facts')
  await expect(facts).toContainText('the host CPU')
  await expect(facts.getByTestId('model-endpoint').getByTestId('command')).toHaveText('http://127.0.0.1:21040')
  await expect(page.getByRole('log')).toContainText('POST /predict')
  await expect(page.getByTestId('page-model').getByTestId('command').last()).toHaveText('tt robotics logs reference-policy --follow')
  for (const t of ['overview', 'spec', 'check', 'bench', 'sim']) await expect(page.getByTestId(`model-tab-${t}`)).toBeVisible()
})

test('Spec shows what the policy expects and returns, read from its /info', async ({ page }) => {
  await page.goto('/models/reference-policy?tab=spec')
  const spec = page.getByTestId('spec')
  await expect(spec.getByTestId('contract-full')).toBeVisible()
  await expect(spec.getByTestId('spec-no-cameras')).toBeVisible()
  await expect(spec.getByTestId('spec-state')).toContainText('obs')
  await expect(spec.getByTestId('spec-state')).toContainText('25')
  await expect(spec.getByTestId('spec-actions')).toContainText('tcp_delta')
  await expect(spec).toContainText('10 actions per request at 30 Hz')
  await expect(spec).toContainText('not a Tenstorrent bundle')
  await expect(spec.getByTestId('command')).toHaveText('tt robotics spec reference-policy')
})

test('a policy still starting says so on Spec; a perception model has only its overview', async ({ page }) => {
  await page.goto('/models/gr00t?tab=spec')
  await expect(page.getByTestId('spec-starting')).toContainText('gr00t is still starting')
  await page.goto('/models/hamer?tab=spec')
  await expect(page.getByTestId('page-model')).toHaveAttribute('data-role', 'perception')
  await expect(page.getByTestId('model-tab-spec')).toHaveCount(0)
  await expect(page.getByTestId('model-facts')).toContainText('vision')
  await page.goto('/models/nothing-here')
  await expect(page.getByTestId('model-not-running')).toContainText('nothing-here is not running')
})

test('Check runs the demo request, and names the wrong field of a pasted observation', async ({ page }) => {
  await page.goto('/models/reference-policy?tab=check')
  await page.getByTestId('check-run-demo').click()
  await expect(page.getByTestId('job-view').getByTestId('command').first()).toHaveText('tt robotics check reference-policy')
  const result = page.getByTestId('check-result')
  await expect(result).toHaveAttribute('data-ok', 'true', { timeout: 20_000 })
  await expect(result.getByTestId('check-match')).toContainText('pcc 0.99999')
  await expect(result.getByTestId('check-actions')).toContainText('tcp_delta [10×3]')
  await expect(result.getByTestId('check-curl').getByTestId('command')).toHaveText(/^curl -sS -X POST http:\/\/127\.0\.0\.1:21040\/predict/)

  // not JSON: said at once, nothing sent
  await page.getByTestId('check-observation').fill('{"state": ')
  await page.getByTestId('check-run-observation').click()
  await expect(page.getByTestId('check-parse-error')).toContainText('Not JSON')
  // a wrong state width: the field is named, and nothing reached the server
  await page.getByTestId('check-observation').fill(JSON.stringify({ images: {}, state: { obs: [0, 0, 0] }, instruction: 'pick the bracket' }))
  await page.getByTestId('check-run-observation').click()
  // the job fails with policy's card and keeps its CheckResult (core 23e769f): the wrong field in a table
  const card = page.getByTestId('job-view').getByTestId('failure-card')
  await expect(card).toContainText('Check failed: 1 problem(s) with reference-policy', { timeout: 20_000 })
  await expect(card).toContainText('The observation was not sent.')
  const failed = page.getByTestId('check-result')
  await expect(failed).toHaveAttribute('data-ok', 'false')
  await expect(failed.getByTestId('check-errors').locator('tr[data-field="state.obs"]')).toContainText('wrong state width')
  await expect(failed).toContainText('your observation, not sent')
})

test('a failed check in a build that keeps no result names the fields from its card and does not crash (qa F2)', async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem('tt-robotics.mock.failed-result', 'empty'))
  await page.goto('/models/reference-policy?tab=check')
  await page.getByTestId('check-observation').fill(JSON.stringify({ images: {}, state: { obs: [0, 0, 0] }, instruction: 'pick the bracket' }))
  await page.getByTestId('check-run-observation').click()
  await expect(page.getByTestId('job-view').getByTestId('failure-card')).toContainText('Check failed: 1 problem(s) with reference-policy', { timeout: 20_000 })
  await expect(page.getByTestId('check-problems')).toContainText('state.obs: wrong state width; expected 25; got 3')
  await expect(page.getByTestId('check-result')).toHaveCount(0)
  await expect(page.getByTestId('page-model')).toBeVisible()
})

test('Bench measures quiet and under load side by side, with the control rate a robot loop gets', async ({ page }) => {
  await page.goto('/models/reference-policy?tab=bench')
  await page.getByTestId('bench-n').fill('20')
  await page.getByTestId('bench-control-hz').fill('30')
  await page.getByTestId('bench-load').click()
  await page.getByTestId('bench-run').click()
  await expect(page.getByTestId('job-view').getByTestId('command').first()).toHaveText('tt robotics bench reference-policy --requests 20 --control-hz 30 --load')
  const result = page.getByTestId('bench-result')
  await expect(result).toBeVisible({ timeout: 30_000 })
  for (const id of ['bench-quiet', 'bench-loaded']) {
    await expect(result.getByTestId(id).locator('tr[data-row="client"]')).toBeVisible()
    await expect(result.getByTestId(id).locator('tr[data-row="device"]')).toBeVisible()
    await expect(result.getByTestId(`${id}-supported`)).toContainText('Hz')
    await expect(result.getByTestId(`${id}-at-hz`)).toContainText('At 30 Hz')
  }
  await expect(result.getByTestId('bench-loaded')).toContainText('busy CPU processes')
  await expect(result.getByTestId('bench-note')).toContainText('CPU numbers, not a Blackhole result')
})

test('Sim runs the closed loop and labels it a smoke test, with its video', async ({ page }) => {
  await page.goto('/models/reference-policy?tab=sim')
  await page.getByTestId('sim-episodes').fill('2')
  await page.getByTestId('sim-run').click()
  const result = page.getByTestId('sim-result')
  await expect(result).toBeVisible({ timeout: 30_000 })
  await expect(result.getByTestId('sim-smoke')).toHaveText('Smoke test')
  // train's own note says what a smoke test shows and does not
  await expect(result.getByTestId('sim-notes')).toContainText('It says nothing about whether the task was done')
  await expect(result.getByTestId('sim-video')).toHaveAttribute('src', '/mock/sim/policy-loop.mp4')
  // each episode: how far it ran, its queries, the round trip
  const runs = result.getByTestId('sim-runs')
  await expect(runs.locator('tbody tr')).toHaveCount(2)
  await expect(runs.locator('tr[data-seed="1"]')).toContainText('600 of 600')

  // with a task check: the check and, per episode, whether the tasks were done
  await page.getByTestId('sim-episodes').fill('3')
  await page.getByTestId('sim-seconds').fill('10')
  await page.getByTestId('sim-task-check').click()
  await page.getByTestId('sim-run').click()
  await expect(page.getByTestId('job-view').getByTestId('command').first()).toHaveText('tt robotics sim reference-policy --episodes 3 --seconds 10 --task-check')
  await expect(result.getByTestId('sim-checked')).toHaveText('Task check: 2 of 3', { timeout: 30_000 })
  await expect(result.getByTestId('sim-runs').locator('tr[data-seed="2"]')).toContainText('not done (1 of 2)')
})

test('in a build without the status endpoint, the page names the command instead of failing', async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem('tt-robotics.mock.endpoints', 'models'))
  await page.goto('/models/reference-policy')
  await expect(page.getByTestId('model-status-missing')).toContainText('tt robotics status')
})

test('a policy server tt did not start opens by its URL: its spec, and a closed loop on the Sim tab', async ({ page }) => {
  await page.goto('/')
  await page.getByTestId('policy-url').fill('http://127.0.0.1:21053')
  await page.getByTestId('policy-url-open').click()
  const model = page.getByTestId('page-model')
  await expect(model).toHaveAttribute('data-url', 'http://127.0.0.1:21053')
  await expect(page.getByTestId('model-url-note')).toContainText('status does not list it')
  await expect(page.getByTestId('model-tab-overview')).toHaveCount(0)
  await expect(model.getByTestId('command').first()).toHaveText('tt robotics spec http://127.0.0.1:21053')
  await page.getByTestId('model-tab-sim').click()
  await page.getByTestId('sim-episodes').fill('1')
  await page.getByTestId('sim-run').click()
  await expect(page.getByTestId('job-view').getByTestId('command').first()).toHaveText('tt robotics sim http://127.0.0.1:21053 --episodes 1')
  await expect(page.getByTestId('sim-runs').locator('tbody tr')).toHaveCount(1, { timeout: 30_000 })
  expect(await axe(page)).toEqual([])
})

test("Sim in a build whose sim takes no model yet names no command that fails, only what runs today", async ({ page }) => {
  // as main answers POST /sim with a model (501 unsupported); its `tt robotics sim` takes no MODEL (qa F3)
  await page.addInitScript(() => localStorage.setItem('tt-robotics.mock.sim', 'unbuilt'))
  await page.goto('/models/reference-policy?tab=sim')
  await page.getByTestId('sim-run').click()
  const line = page.getByTestId('sim-missing')
  await expect(line).toContainText('A closed loop with a served policy is not in this build yet.')
  await expect(line).toContainText('tt robotics sim --checkpoint RUN')
  await expect(line).not.toContainText('tt robotics sim reference-policy')
})

for (const theme of ['light', 'dark'] as const) {
  test(`the model page and its results have no axe violations (${theme})`, async ({ page }) => {
    test.setTimeout(90_000)
    await page.addInitScript((t) => localStorage.setItem('tt-robotics-theme', t), theme)
    await page.goto('/models/reference-policy')
    await expect(page.getByRole('log')).toContainText('POST /predict')
    expect(await axe(page)).toEqual([])
    await page.getByTestId('model-tab-spec').click()
    await expect(page.getByTestId('spec')).toBeVisible()
    expect(await axe(page)).toEqual([])
    await page.getByTestId('model-tab-check').click()
    await page.getByTestId('check-run-demo').click()
    await expect(page.getByTestId('check-result')).toBeVisible({ timeout: 20_000 })
    expect(await axe(page)).toEqual([])
    await page.getByTestId('model-tab-bench').click()
    await page.getByTestId('bench-load').click()
    await page.getByTestId('bench-run').click()
    await expect(page.getByTestId('bench-result')).toBeVisible({ timeout: 30_000 })
    expect(await axe(page)).toEqual([])
    await page.getByTestId('model-tab-sim').click()
    await page.getByTestId('sim-run').click()
    await expect(page.getByTestId('sim-result')).toBeVisible({ timeout: 30_000 })
    expect(await axe(page)).toEqual([])
  })
}
