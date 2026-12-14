// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import AxeBuilder from '@axe-core/playwright'
import { test, expect, REAL } from './fixtures'

// Runs (design brief 9): every job with its command, filters, and its log in a modal (?job=<id>).

test('runs list every job, newest first, with its exact command', async ({ page }) => {
  await page.goto('/runs')
  const rows = page.getByTestId('runs-table').locator('tbody tr[data-testid^="run-row-"]')
  await expect(rows.first()).toBeVisible()
  if (REAL) return
  // the job that is processing started last
  await expect(rows.first()).toContainText('Process')
  await expect(rows.first()).toContainText('tt robotics demo skill process sk_flange')
  await expect(page.getByTestId('runs-table').locator('tr[data-status="failed"]')).toHaveCount(1)
})

test("a running job's time ticks", async ({ page }) => {
  test.skip(REAL, 'mock data')
  await page.goto('/runs')
  const running = page.getByTestId('runs-table').locator('tr[data-status="running"]').first()
  await expect(running).toBeVisible()
  const took = running.locator('td').nth(5)
  const first = await took.textContent()
  await page.waitForTimeout(2200)
  expect(await took.textContent()).not.toBe(first)
})

test('filters by step and by status', async ({ page }) => {
  test.skip(REAL, 'mock data')
  await page.goto('/runs')
  const rows = page.getByTestId('runs-table').locator('tbody tr[data-testid^="run-row-"]')
  await expect(rows.first()).toBeVisible()
  await page.getByTestId('runs-kind-train').click()
  await expect(rows).toHaveCount(2)
  await page.getByTestId('runs-status-failed').click()
  await expect(page.getByTestId('runs-table')).toContainText('No runs match')
  await page.getByTestId('runs-kind-train').click()
  await expect(rows).toHaveCount(1)
  await expect(rows.first()).toHaveAttribute('data-status', 'failed')
})

test('a run opens its log in a modal, by link too, and opening a failure clears the red dot', async ({ page }) => {
  test.skip(REAL, 'mock data')
  await page.goto('/runs')
  // the dot describes the Runs link; the link's name stays "Runs" (qa H9)
  const runsLink = page.getByTestId('nav-runs')
  await expect(runsLink).toHaveAccessibleName('Runs')
  await expect(runsLink).toHaveAccessibleDescription('A run failed: open it in Runs')
  const failed = page.getByTestId('runs-table').locator('tr[data-status="failed"]')
  const id = ((await failed.getAttribute('data-testid')) ?? '').replace('run-row-', '')
  await failed.getByRole('button', { name: /View log for Evaluate/ }).click()
  await expect(page).toHaveURL(new RegExp(`/runs\\?job=${id}$`))
  const modal = page.getByTestId('job-log-modal')
  await expect(modal).toBeVisible()
  await expect(modal).toContainText('tt robotics demo eval tr_9b2d --skill sk_bearing --split test-id --episodes 100 --baseline scripted')
  await expect(modal.getByTestId('log-viewer')).toContainText('The app stopped while this job ran')
  await expect(runsLink).not.toHaveAccessibleDescription('A run failed: open it in Runs')
  await page.keyboard.press('Escape')
  await expect(page).toHaveURL(/\/runs$/)
  // a link straight to a run's log (client-side: the mock's job ids live as long as the page)
  await page.evaluate((j) => {
    history.pushState({}, '', `/runs?job=${j}`)
    dispatchEvent(new PopStateEvent('popstate'))
  }, id)
  await expect(page.getByTestId('job-log-modal')).toBeVisible()
  // and a link to a run that does not exist says so
  await page.goto('/runs?job=job_nosuchrun')
  await expect(page.getByText('There is no run job_nosuchrun on this box.').filter({ visible: true })).toBeVisible()
  await expect(page).toHaveURL(/\/runs$/)
})

test('a box with no runs gets the empty state with an action and the command', async ({ page }) => {
  test.skip(REAL, 'mock switch')
  await page.addInitScript(() => localStorage.setItem('tt-robotics.mock.nojobs', '1'))
  await page.goto('/runs')
  await expect(page.getByTestId('page-runs')).toContainText('No runs yet')
  await expect(page.getByRole('link', { name: 'New skill' }).last()).toBeVisible()
  await expect(page.getByTestId('page-runs').getByTestId('command')).toHaveText('tt robotics demo jobs')
})

for (const theme of ['light', 'dark'] as const) {
  test(`runs and the log modal have no axe violations (${theme})`, async ({ page }) => {
    test.skip(REAL, 'mock data')
    await page.addInitScript((t) => localStorage.setItem('tt-robotics-theme', t), theme)
    await page.goto('/runs')
    await expect(page.getByTestId('runs-table').locator('tbody tr').first()).toBeVisible()
    let results = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']).analyze()
    expect(results.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(' ')).join(', ')}`)).toEqual([])
    await page.getByTestId('runs-table').locator('tr[data-status="failed"]').getByRole('button').last().click()
    await expect(page.getByTestId('job-log-modal')).toBeVisible()
    await page.waitForTimeout(500) // past the modal's 0.2s fade, or axe measures half-transparent text
    results = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']).analyze()
    expect(results.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(' ')).join(', ')}`)).toEqual([])
  })
}
