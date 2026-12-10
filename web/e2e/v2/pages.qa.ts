// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { CMD, expect, REAL, saveJson, shot, test } from './lib'

/**
 * Done 5 on Runs and Box: every job with its command and a live log modal; the box's four chips and one
 * serve panel per model group with its exact `tt serve` command; nothing that resets hardware.
 */
test('Runs: one row per job with its command, and ?job= opens the log modal', async ({ page }, info) => {
  await page.goto('/runs')
  await page.waitForLoadState('networkidle')
  const table = page.getByRole('table').first()
  await expect(table).toBeVisible()
  // brief §9 names Duration and Chips; Runs says Took and Where (same content, plainer words; accepted)
  for (const col of ['Step', 'Skill', 'Status', 'Command', 'Started', 'Duration|Took']) {
    await expect(table.getByRole('columnheader', { name: new RegExp(`^(${col})$`, 'i') })).toBeVisible()
  }
  const rows = table.locator('tbody tr').filter({ has: page.locator('code, [class*="mono"]') })
  const n = await rows.count()
  test.skip(n === 0, 'no jobs on this stack yet')
  const first = rows.first()
  await expect(first.getByText(/^tt /).first(), 'the command column shows the tt command').toBeVisible()
  const view = first.getByRole('button', { name: /view log/i }).or(first.getByRole('link', { name: /view log/i })).first()
  const accName = (await view.getAttribute('aria-label')) ?? (await view.textContent()) ?? ''
  expect(accName, 'the row action names its row ("View log for Train, Kit bracket set")').toMatch(/view log .+/i)
  await view.click()
  await expect(page).toHaveURL(/[?&]job=[a-z]{2,5}_[0-9a-z]+/)
  const dialog = page.getByRole('dialog')
  await expect(dialog).toBeVisible()
  await expect(dialog.getByRole('log')).toBeVisible()
  for (const level of ['INFO', 'ERROR']) await expect(dialog.getByRole('button', { name: new RegExp(level, 'i') }).or(dialog.getByRole('checkbox', { name: new RegExp(level, 'i') })).first()).toBeVisible()
  await shot(page, info, 'runs-log-modal')
  if (REAL) {
    const job = page.url().match(/job=([a-z]{2,5}_[0-9a-z]+)/)![1]
    const lines = (await (await page.request.get(`/api/jobs/${job}/log?after=0`)).json()).lines as { text: string }[]
    saveJson(info, 'runs-modal-job', { job, lines: lines.length })
    if (lines.length) await expect(dialog.getByRole('log')).toContainText(lines[lines.length - 1].text.slice(0, 60))
  }
  await page.keyboard.press('Escape')
  await expect(dialog).toBeHidden()
})

test('Box: four chips, one serve panel per group with its tt serve command, no reset', async ({ page }, info) => {
  await page.goto('/box')
  await page.waitForLoadState('networkidle')
  for (const chip of [0, 1, 2, 3]) await expect(page.getByText(new RegExp(`^chip ${chip}$`, 'i')).first(), `chip ${chip} tag`).toBeVisible()
  const panels = page.locator('main section[aria-labelledby]').filter({ has: page.locator(CMD) })
  await expect(panels.first()).toBeVisible()
  const all = (await panels.locator(CMD).allTextContents()).map((c) => c.trim())
  const cmds = all.filter((c) => c.startsWith('tt serve '))
  expect(cmds, `one serve panel per model group (all panels: ${all.join(' | ')})`).toHaveLength(4)
  saveJson(info, 'box-serve-commands', cmds)
  const chips = cmds.map((c) => Number(c.match(/--device-id (\d)/)?.[1] ?? -1)).sort()
  expect(chips, 'one tt serve per chip, 0-3').toEqual([0, 1, 2, 3])
  for (const c of cmds) expect(c).toMatch(/^tt serve \S+ .*--port \d+/)
  if (REAL) {
    const body = await (await page.request.get('/api/pipeline')).json()
    const steps = (Array.isArray(body) ? body : body.steps) as { key: string; command: string }[]
    const want = steps.filter((s) => s.key.startsWith('serve')).map((s) => s.command).sort()
    expect([...cmds].map((c) => c.trim()).sort(), 'the panels show the backend’s serve commands').toEqual(want)
  }
  await expect(page.getByRole('button', { name: /reset/i }), 'TT-Robotics has no chip reset (brief 9, Box)').toHaveCount(0)
  for (const k of ['TEMP', 'POWER']) await expect(page.getByText(new RegExp(k, 'i')).first()).toBeVisible()
  await shot(page, info, 'box')
})

test('Skills: table with pipeline dots that have text, and an empty state that names the command', async ({ page }, info) => {
  await page.goto('/skills')
  await page.waitForLoadState('networkidle')
  const table = page.getByRole('table').first()
  if (await table.count()) {
    for (const col of ['Skill', 'Expert', 'Pipeline']) await expect(table.getByRole('columnheader', { name: new RegExp(col, 'i') })).toBeVisible()
    const dots = table.locator('[aria-label^="Pipeline"]').first()
    if (await dots.count()) await expect(dots).toHaveAttribute('aria-label', /pipeline: \d+ of \d+ done/i)
  } else {
    await expect(page.getByText(/no skills yet/i)).toBeVisible()
    await expect(page.locator(CMD).first()).toHaveText(/^tt robotics demo /)
  }
  await shot(page, info, 'skills')
})
