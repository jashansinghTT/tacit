// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { axe, CMD, COPY, expect, REAL, shot, test } from './lib'

/**
 * Design brief §10 on the mock's primitives gallery (`/_primitives`, mock builds only): the CLI step panel
 * in every state, its command block, checklist, progress, live log and failure card. Soft assertions, so
 * one run lists every gap. The same anatomy is checked on real pages by pipeline.qa.ts.
 */
test.skip(REAL, 'the gallery exists only in mock builds')

const panel = (page: import('@playwright/test').Page, key: string) => page.locator(`section#step-${key}`)

test('step panel anatomy, states and actions (§10.3, §10.4)', async ({ page }, info) => {
  await page.goto('/_primitives')
  await page.waitForLoadState('networkidle')
  await shot(page, info, 'primitives')
  await axe(page, info, 'primitives')

  const sections = page.locator('main section[aria-labelledby]')
  expect.soft(await sections.count(), 'every step is a <section aria-labelledby>').toBeGreaterThanOrEqual(8)
  for (const key of ['skill', 'dataset', 'train', 'eval', 'export', 'task', 'deploy', 'stale']) {
    const p = panel(page, key)
    await expect.soft(p, `#step-${key}`).toHaveCount(1)
    await expect.soft(p.locator('h3'), `${key}: one h3 title`).toHaveCount(1)
    const toggle = p.locator('h3 [aria-expanded]')
    await expect.soft(toggle, `${key}: the title is the expand toggle (aria-expanded + aria-controls)`).toHaveCount(1)
    if (await toggle.count()) await expect.soft(toggle).toHaveAttribute('aria-controls', /.+/)
    const cmd = p.locator(CMD).first()
    await expect.soft(cmd, `${key}: command block`).toBeVisible()
    await expect.soft(cmd, `${key}: the code itself holds no "$"`).not.toContainText('$')
    await expect.soft(cmd, `${key}: focusable so the keyboard can scroll it`).toHaveAttribute('tabindex', '0')
    await expect.soft(p.getByRole('button', { name: COPY }), `${key}: copy button`).toBeVisible()
  }

  // §10.4: the primary action and words per state
  await expect.soft(panel(page, 'export').getByText(/waiting/i).first()).toBeVisible()
  await expect.soft(panel(page, 'export').getByText(/needs: 05 evaluate/i)).toBeVisible()
  await expect.soft(panel(page, 'export').getByRole('button', { name: /^run\b/i }), 'waiting: Run is disabled').toBeDisabled()
  await expect.soft(panel(page, 'train').getByRole('button', { name: /^run\b/i }), 'ready and next: Run').toBeEnabled()
  for (const key of ['skill', 'dataset']) {
    await expect.soft(panel(page, key).getByText(/running/i).first(), `${key}: Running`).toBeVisible()
    await expect.soft(panel(page, key).getByRole('button', { name: /^cancel\b/i }), `${key}: Cancel while running`).toBeVisible()
  }
  await expect.soft(panel(page, 'task').getByRole('button', { name: /^re-run\b/i }), 'done: Re-run').toBeVisible()
  await expect.soft(panel(page, 'task').getByText(/1m 12s/).first(), 'done: duration in tt-cli format').toBeVisible()
  await expect.soft(panel(page, 'eval').getByRole('button', { name: /^retry\b/i }).first(), 'failed: Retry').toBeVisible()
  await expect.soft(panel(page, 'deploy').getByText(/cancelled at 12 of 30 minutes\. nothing was saved\./i)).toBeVisible()
  await expect.soft(panel(page, 'deploy').getByRole('button', { name: /^re-run\b/i }), 'cancelled: Re-run').toBeVisible()
  await expect.soft(panel(page, 'stale').getByText(/out of date/i).first(), 'stale: Out of date tag').toBeVisible()
  await expect.soft(panel(page, 'stale').getByText(/the dataset changed after this policy was trained/i)).toBeVisible()
  for (const key of ['skill', 'dataset', 'train', 'eval', 'export', 'task', 'deploy', 'stale']) {
    await expect.soft(panel(page, key).getByRole('status').first(), `${key}: a polite status region (§11)`).toBeAttached()
  }
})

test('checklist, progress and log follow tt-cli (§10.7, §10.8)', async ({ page }) => {
  await page.goto('/_primitives')
  const ds = panel(page, 'dataset')
  const rows = ds.locator('ol > li')
  await expect.soft(rows, 'checklist rows').toHaveCount(3)
  await expect.soft(rows.first(), 'glyph plus sr-only state').toContainText(/✓/)
  await expect.soft(rows.first().locator('.sr-only'), 'the state in words for screen readers').toContainText(/done/i)
  await expect.soft(rows.nth(1).locator('.sr-only')).toContainText(/active|running|in progress/i)
  await expect.soft(rows.first().locator('[aria-hidden="true"]').first(), 'the glyph is hidden from screen readers').toBeAttached()
  await expect.soft(ds.getByText('120/200 episodes').first(), 'a counter, not an invented percentage').toBeVisible()
  const bar = ds.getByRole('progressbar')
  await expect.soft(bar, 'a progress bar only when the total is known').toHaveCount(1)
  const log = ds.getByRole('log').first()
  await expect.soft(log).toHaveAttribute('aria-live', 'off')
  await expect.soft(log).toHaveAttribute('aria-label', /log/i)
  await expect.soft(log, 'the log tail shows lines as [HH:MM:SS] LEVEL text').toContainText(/\[\d\d:\d\d:\d\d\]\s+(INFO|WARN|ERROR)/)
  await expect.soft(ds.getByText(/^log$/i).first(), 'log toolbar label').toBeVisible()
  await expect.soft(ds.getByText(/\d+ lines/).first(), 'line count in the toolbar').toBeVisible()
  await expect.soft(ds.getByText(/live/i).first(), 'LIVE while running').toBeVisible()
  const bars = await page.getByRole('progressbar').evaluateAll((els) => els.map((e) => ({ now: e.getAttribute('aria-valuenow'), max: e.getAttribute('aria-valuemax') })))
  for (const b of bars) expect.soft(b.now !== null && b.max !== null, `progress bars carry their value (${JSON.stringify(b)})`).toBeTruthy()
})

test('failure card: cause, evidence, consequence, at most two buttons, no alert on load (§10.9)', async ({ page }, info) => {
  await page.goto('/_primitives')
  const ev = panel(page, 'eval')
  await expect.soft(ev.getByTestId('failure-cause')).toBeVisible()
  await expect.soft(ev.getByTestId('failure-evidence')).toBeVisible()
  await expect.soft(ev.getByTestId('failure-consequence')).toBeVisible()
  await expect.soft(ev.getByTestId('failure-evidence'), 'evidence cites its log line').toContainText(/line \d+/i)
  const buttons = ev.locator('[data-testid^="failure-"]').filter({ has: page.locator('xpath=self::button') })
  expect.soft(await ev.locator('[role="alert"]').count(), 'a failure present at load is plain content').toBe(0)
  expect.soft(await buttons.count(), 'at most two buttons').toBeLessThanOrEqual(2)
  await shot(page, info, 'primitives-failure')
})

test('editing a parameter previews the command and says the job shows the exact one (§10.2, DECISIONS 25)', async ({ page }) => {
  await page.goto('/_primitives')
  const tr = panel(page, 'train')
  const cmd = tr.locator(CMD).first()
  const before = (await cmd.textContent()) ?? ''
  const steps = tr.getByLabel(/^steps$/i)
  await expect.soft(steps, 'params have visible labels').toBeVisible()
  await steps.fill('5000')
  await expect.soft(cmd, 'the preview follows the edit').toContainText('5000')
  await expect.soft(tr.getByText(/preview|exact command/i).first(), 'the edited command is marked as a preview').toBeVisible()
  await steps.press('Enter')
  await expect.soft(tr.getByText(/queued/i), 'Enter in a param field does not run (§10.6)').toHaveCount(0)
  await tr.getByRole('button', { name: /^run\b/i }).click()
  await expect.soft(tr.getByText(/queued/i).first(), 'Run goes to Queued at once (optimistic)').toBeVisible()
  await expect.soft(steps, 'params lock while queued').toBeDisabled()
  expect.soft(before).not.toBe('')
})

test('gallery command block copies on localhost and over plain HTTP', async ({ page, context }) => {
  await context.grantPermissions(['clipboard-read', 'clipboard-write'])
  await page.goto('/_primitives')
  const p = panel(page, 'task')
  const text = ((await p.locator(CMD).first().textContent()) ?? '').trim()
  await p.getByRole('button', { name: COPY }).click()
  await expect(p.getByRole('status').filter({ hasText: /command copied/i }).first()).toBeAttached()
  expect(await page.evaluate(() => navigator.clipboard.readText())).toBe(text)

  const insecure = await context.newPage()
  await insecure.addInitScript(() => {
    Object.defineProperty(window, 'isSecureContext', { get: () => false })
    Object.defineProperty(Navigator.prototype, 'clipboard', { get: () => undefined, configurable: true })
    const w = window as unknown as { __copied: string[] }
    w.__copied = []
    document.addEventListener('copy', () => {
      const a = document.activeElement as HTMLTextAreaElement | null
      w.__copied.push(a && 'value' in a ? a.value.slice(a.selectionStart, a.selectionEnd) : String(document.getSelection() ?? ''))
    }, true)
  })
  await insecure.goto('/_primitives')
  const q = insecure.locator('section#step-task')
  await q.getByRole('button', { name: COPY }).click()
  await expect(q.getByRole('status').filter({ hasText: /command copied/i }).first()).toBeAttached()
  expect(await insecure.evaluate(() => (window as unknown as { __copied: string[] }).__copied)).toContain(text)
})
