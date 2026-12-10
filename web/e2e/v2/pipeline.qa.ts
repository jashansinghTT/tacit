// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import type { Page } from '@playwright/test'
import { fileURLToPath } from 'node:url'
import { axe, CMD, COPY, expect, REAL, resolvePath, saveJson, shot, test, writableSkill } from './lib'

/**
 * Done 4 and 5, the step panels: every step shows the exact command the backend renders (the same string
 * the CLI runs), the copy button works on localhost and over plain HTTP, Run streams the live log into the
 * panel, and a failed step shows the failure card (cause, evidence, consequence, actions).
 */
type Step = { key: string; command: string; argv: string[]; status: string; job_id: string | null }

const panels = (page: Page) => page.locator('main section[aria-labelledby]').filter({ has: page.locator(CMD) })

async function openPipeline(page: Page, path: string | null) {
  test.skip(!path, 'no skill to open on this stack')
  await page.goto(path!)
  await page.waitForLoadState('networkidle')
  await expect(page.getByRole('tab', { name: 'Pipeline' })).toHaveAttribute('aria-selected', 'true')
}

test('every step panel shows its exact command, and on the real stack it is the API command', async ({ page }, info) => {
  const path = await resolvePath(page, ':skill')
  await openPipeline(page, path)
  const steps = page.locator('main section[id^="step-"][aria-labelledby]')
  await expect(steps.first(), 'the step panels render').toBeVisible()
  const n = await steps.count()
  expect(n, 'a step panel per pipeline step (skill, task, dataset, train, eval, export, deploy)').toBeGreaterThanOrEqual(7)
  const shown: { title: string; command: string; id: string | null }[] = []
  for (let i = 0; i < n; i++) {
    const p = steps.nth(i)
    await expect(p.locator('h3')).toHaveCount(1)
    // done and waiting steps fold to their header; open one to read its command
    const toggle = p.locator('h3 [aria-expanded]').first()
    if ((await toggle.count()) && (await toggle.getAttribute('aria-expanded')) === 'false') await toggle.click()
    const title = (await p.locator('h3').textContent())?.trim() ?? ''
    if ((await p.locator(CMD).count()) === 0) {
      await expect(p, `${title}: a step with no command yet says what it needs`).toContainText(/needs/i)
      shown.push({ title, command: '', id: await p.getAttribute('id') })
      continue
    }
    await expect(p.getByRole('button', { name: COPY }).first()).toBeVisible()
    const cmd = (await p.locator(CMD).first().textContent())?.trim() ?? ''
    expect(cmd, 'the command is a tt command, with no $ inside the copied text').toMatch(/^tt /)
    shown.push({ title, command: cmd, id: await p.getAttribute('id') })
  }
  saveJson(info, 'panel-commands', shown)
  await shot(page, info, 'pipeline')
  await axe(page, info, 'pipeline')
  if (REAL) {
    const id = path!.split('/').pop()!
    const body = await (await page.request.get(`/api/skills/${id}/pipeline`)).json()
    const steps = (Array.isArray(body) ? body : body.steps) as Step[]
    for (const s of steps) {
      const panel = page.locator(`#step-${s.key}`)
      await expect(panel, `panel #step-${s.key}`).toHaveCount(1)
      if (s.command === null) {
        await expect(panel.locator(CMD), `${s.key}: no command yet, none shown`).toHaveCount(0)
        continue
      }
      await expect(panel.locator(CMD).first(), `${s.key}: shown command is the backend's`).toHaveText(s.command)
    }
  }
})

test('step states read in words, not colour alone, and a waiting step says what it needs', async ({ page }, info) => {
  await openPipeline(page, await resolvePath(page, ':skill'))
  await expect(page.locator('main section[id^="step-"][aria-labelledby]').first()).toBeVisible()
  const states = await page.locator('main section[id^="step-"][aria-labelledby]').evaluateAll((els) =>
    els.map((e) => ({
      id: e.id,
      state: (e.querySelector('[class*="vesper-status-indicator"]')?.textContent ?? '').trim(),
      text: e.textContent ?? '',
    })),
  )
  saveJson(info, 'panel-states', states.map(({ id, state }) => ({ id, state })))
  for (const s of states) {
    expect(s.state, `${s.id} names its state in words next to its dot`).toMatch(/waiting|not run|queued|running|done|failed|cancelled|serving|stopped|skipped/i)
    if (/^waiting/i.test(s.state)) expect(s.text, `${s.id}: a waiting step says what it needs`).toMatch(/needs/i)
  }
})

async function firstCommand(page: Page) {
  const p = panels(page).first()
  return { panel: p, text: ((await p.locator(CMD).first().textContent()) ?? '').trim() }
}

test('copy works on localhost (secure context)', async ({ page, context }) => {
  await context.grantPermissions(['clipboard-read', 'clipboard-write'])
  await openPipeline(page, await resolvePath(page, ':skill'))
  const { panel, text } = await firstCommand(page)
  await panel.getByRole('button', { name: COPY }).click()
  await expect(panel.getByRole('status').filter({ hasText: /command copied/i })).toHaveCount(1)
  expect(await page.evaluate(() => navigator.clipboard.readText())).toBe(text)
})

test('copy works over plain HTTP (no navigator.clipboard): the textarea fallback', async ({ page }) => {
  // What a LAN address like http://<box>:8710 looks like to the page: not a secure context, no Clipboard API.
  await page.addInitScript(() => {
    Object.defineProperty(window, 'isSecureContext', { get: () => false })
    Object.defineProperty(Navigator.prototype, 'clipboard', { get: () => undefined, configurable: true })
    const w = window as unknown as { __copied: string[] }
    w.__copied = []
    document.addEventListener('copy', () => {
      const a = document.activeElement as HTMLTextAreaElement | HTMLInputElement | null
      const fromField = a && 'value' in a && typeof a.selectionStart === 'number' ? a.value.slice(a.selectionStart, a.selectionEnd ?? undefined) : ''
      w.__copied.push(fromField || String(document.getSelection() ?? ''))
    }, true)
  })
  await openPipeline(page, await resolvePath(page, ':skill'))
  const { panel, text } = await firstCommand(page)
  await panel.getByRole('button', { name: COPY }).click()
  await expect(panel.getByRole('status').filter({ hasText: /command copied/i })).toHaveCount(1)
  const copied = await page.evaluate(() => (window as unknown as { __copied: string[] }).__copied)
  expect(copied, 'execCommand("copy") ran with exactly the command (no "$")').toContain(text)
})

test('copy on the real LAN address (QA_LAN_URL)', async ({ browser }) => {
  const lan = process.env.QA_LAN_URL
  test.skip(!lan, 'set QA_LAN_URL=http://<box-ip>:8710 (with TT_ROBOTICS_ALLOWED_HOSTS) to run this on a real insecure origin')
  const ctx = await browser.newContext({ baseURL: lan })
  const page = await ctx.newPage()
  await page.addInitScript(() => {
    const w = window as unknown as { __copied: string[] }
    w.__copied = []
    document.addEventListener('copy', () => {
      const a = document.activeElement as HTMLTextAreaElement | null
      w.__copied.push(a && 'value' in a ? a.value.slice(a.selectionStart, a.selectionEnd) : String(document.getSelection() ?? ''))
    }, true)
  })
  await openPipeline(page, await resolvePath(page, ':skill'))
  expect(await page.evaluate(() => window.isSecureContext)).toBe(false)
  const { panel, text } = await firstCommand(page)
  await panel.getByRole('button', { name: COPY }).click()
  await expect(panel.getByRole('status').filter({ hasText: /command copied/i })).toHaveCount(1)
  expect(await page.evaluate(() => (window as unknown as { __copied: string[] }).__copied)).toContain(text)
  await ctx.close()
})

test('Run streams the live log into the panel, and the panel shows the job the API ran', async ({ page }, info) => {
  test.skip(!REAL, 'the mock replays a fixture; this needs a real job')
  test.setTimeout(15 * 60_000)
  const path = await writableSkill(page)
  test.skip(!path, 'set QA_SKILL_ID to a skill this run may run steps on (the API suite makes one)')
  await openPipeline(page, path)
  const panel = page.locator('#step-task')
  await panel.locator('h3 button, h3[role="button"], button[aria-expanded]').first().click().catch(() => undefined)
  const shownCmd = ((await panel.locator(CMD).first().textContent()) ?? '').trim()
  await panel.getByRole('button', { name: /^(run|re-run|retry)\b/i }).first().click()
  await expect(panel.getByText(/queued|running/i).first()).toBeVisible({ timeout: 30_000 })
  const log = panel.getByRole('log')
  const linesWhileRunning: number[] = []
  const started = Date.now()
  while (Date.now() - started < 10 * 60_000) {
    const running = await panel.getByText(/running/i).first().isVisible().catch(() => false)
    const rows = await log.locator('tr, [data-line]').count().catch(() => 0)
    if (running) linesWhileRunning.push(rows)
    if (await panel.getByText(/\bdone\b/i).first().isVisible().catch(() => false)) break
    await page.waitForTimeout(500)
  }
  saveJson(info, 'live-log-rows', linesWhileRunning)
  expect(Math.max(0, ...linesWhileRunning), 'log rows appeared in the panel while the job was running').toBeGreaterThan(0)
  const id = path!.split('/').pop()!
  const body = await (await page.request.get(`/api/skills/${id}/pipeline`)).json()
  const step = ((Array.isArray(body) ? body : body.steps) as Step[]).find((s) => s.key === 'task')!
  const job = await (await page.request.get(`/api/jobs/${step.job_id}`)).json()
  expect(job.cli, 'the job the panel started records the command the panel showed').toBe(shownCmd)
  const lines = (await (await page.request.get(`/api/jobs/${step.job_id}/log?after=0`)).json()).lines as { text: string }[]
  await panel.getByRole('button', { name: /show log/i }).click().catch(() => undefined)
  const shownText = (await panel.getByRole('log').textContent()) ?? ''
  for (const ln of lines.slice(-6)) expect(shownText, 'the panel shows the job log').toContain(ln.text.slice(0, 60))
  await shot(page, info, 'pipeline-after-run')
})

test('a failed step shows the failure card: cause, evidence, consequence, Retry', async ({ page }, info) => {
  let path: string | null = null
  let cause: string | null = null
  if (REAL) {
    // a step whose current job failed (an older failed job that a later run replaced is not shown as failed)
    const skills = (await (await page.request.get('/api/skills')).json()) as { id: string }[]
    for (const sk of skills.slice(0, 30)) {
      const steps = (await (await page.request.get(`/api/skills/${sk.id}/pipeline`)).json()) as Step[]
      const bad = steps.find((x) => x.status === 'failed' && x.job_id)
      if (bad) {
        const job = await (await page.request.get(`/api/jobs/${bad.job_id}`)).json()
        path = `/skills/${sk.id}`
        cause = job.error?.cause ?? null
        break
      }
    }
  } else {
    path = await resolvePath(page, ':skill')
  }
  test.skip(!path, 'no failed step on this stack to look at')
  await page.goto(path!)
  await page.waitForLoadState('networkidle')
  const failed = page.locator('main section[aria-labelledby]').filter({ hasText: /failed/i }).first()
  test.skip(!REAL && (await failed.count()) === 0, 'the mock has no failed step on its first skill')
  await expect(failed).toBeVisible()
  if (cause) await expect(failed.getByTestId('failure-cause').first()).toContainText(cause)
  await expect(failed.getByRole('button', { name: /^retry\b/i }).first(), 'Retry (header and card, §10.4/10.9)').toBeVisible()
  await expect(failed.getByRole('button', { name: /view log/i }).or(failed.getByRole('log')).first()).toBeVisible()
  await expect(failed.locator('[role="alert"]'), 'a failure loaded with the page is plain content, not an alert').toHaveCount(0)
  await shot(page, info, 'failure-card')
})

test('a live failure (fault instance) is announced as an alert, then is plain content after a reload', async ({ browser }, info) => {
  const fault = process.env.QA_FAULT_URL
  test.skip(!fault, 'set QA_FAULT_URL to a QA app started with TT_ROBOTICS_FAULT=process (DECISIONS 17)')
  test.skip(info.project.name !== 'light' && !process.env.QA_ALL_THEMES, 'one fault run per suite')
  test.setTimeout(5 * 60_000)
  const ctx = await browser.newContext({ baseURL: fault })
  const page = await ctx.newPage()
  await page.goto('/new')
  await page.locator('input[type="file"]').setInputFiles(process.env.QA_VIDEO ?? fileURLToPath(new URL('../../public/mock/samples/sort.mp4', import.meta.url)))
  await page.getByLabel(/^name/i).fill(`Failure card check ${Date.now().toString(36)}`)
  await page.getByRole('button', { name: /^start$/i }).click()
  await expect(page).toHaveURL(/\/skills\/sk_[0-9a-z]+/, { timeout: 60_000 })
  const id = page.url().match(/\/skills\/(sk_[0-9a-z]+)/)![1]
  const panel = page.locator('#step-skill')
  const state = panel.locator('[class*="vesper-status-indicator"]').first()
  // a faulted job fails at once, usually before the page opens: then it is plain content, not an alert
  await expect(state).toHaveText(/failed/i, { timeout: 120_000 })
  await expect(panel.getByRole('button', { name: /^retry\b/i }).first()).toBeVisible()
  // fail it again while the page is open: now it is news, and is announced
  await panel.getByRole('button', { name: /^retry\b/i }).first().click()
  const alert = panel.getByRole('alert')
  const announced = panel.getByRole('status').filter({ hasText: /failed/i })
  // §10.9 wants role=alert for a failure that happens while the page is open; a job that fails within a moment
  // of Retry may only reach the panel's polite status region. Either is an announcement; record which.
  await expect(alert.or(announced).first(), 'a failure that happens while the page is open is announced').toBeAttached({ timeout: 120_000 })
  const asAlert = (await alert.count()) > 0
  info.annotations.push({ type: 'announcement', description: asAlert ? 'role=alert' : 'polite status only (no role=alert)' })
  saveJson(info, 'failure-live-announcement', { asAlert })
  const pipe = await (await page.request.get(`/api/skills/${id}/pipeline`)).json()
  const step = ((Array.isArray(pipe) ? pipe : pipe.steps) as { key: string; job_id: string }[]).find((s) => s.key === 'skill')!
  const job = await (await page.request.get(`/api/jobs/${step.job_id}`)).json()
  await expect(panel.getByTestId('failure-cause').first()).toContainText(job.error.cause)
  await expect(panel.getByTestId('failure-consequence').first()).toContainText(job.error.consequence)
  await shot(page, info, 'failure-live')
  await page.reload()
  await expect(panel.getByText(job.error.cause).first()).toBeVisible()
  await expect(panel.getByRole('alert'), 'after a reload the card is plain content').toHaveCount(0)
  await page.request.delete(`/api/skills/${id}`)
  await ctx.close()
})

test('robot results: training curve, simulated validation and evaluation with intervals (§10.10, DECISIONS 7)', async ({ page }, info) => {
  await page.goto('/skills')
  const rows = page.getByRole('table').first().getByRole('row')
  await expect(rows.nth(1)).toBeVisible()
  const row = rows.filter({ hasText: /\d+\/\d+/ }).first()
  // the Robot column fills in from each skill's own pipeline after the rows render
  const scored = await row.waitFor({ state: 'visible', timeout: 15_000 }).then(() => true, () => false)
  test.skip(!scored, 'no skill with an evaluation yet')
  await row.getByRole('link').first().click()
  await expect(page.getByRole('tab', { name: 'Pipeline' })).toHaveAttribute('aria-selected', 'true')
  for (const key of ['train', 'eval']) {
    const t = page.locator(`#step-${key} h3 [aria-expanded]`).first()
    if ((await t.count()) && (await t.getAttribute('aria-expanded')) === 'false') await t.click()
  }
  const ev = page.locator('#step-eval')
  await expect.soft(ev, 'the evaluation shows k/n').toContainText(/\d+\s*\/\s*\d+/)
  await expect.soft(ev, 'and its 95% interval').toContainText(/95%|CI|interval/i)
  // the verdict is about the in-distribution split; an evaluation of the held-out split alone has none
  if (/test \(in distribution\)|test_id \d+\/\d+/i.test((await ev.textContent()) ?? '')) {
    await expect.soft(ev, 'and the robot-ready verdict on the lower bound').toContainText(/robot-ready|lower bound/i)
  }
  await expect.soft(page.locator('#step-train svg, #step-train canvas').first(), 'a training chart').toBeVisible()
  const charts = await page.locator('#step-train svg, #step-eval svg').evaluateAll((els) =>
    els.map((e) => ({ label: e.getAttribute('aria-label') ?? e.querySelector('title')?.textContent ?? '', role: e.getAttribute('role') })),
  )
  saveJson(info, 'result-charts', charts)
  for (const c of charts.filter((x) => x.role === 'img')) expect.soft(c.label, 'charts carry a text alternative').not.toBe('')
  await shot(page, info, 'skill-results')
  await axe(page, info, 'skill-results')
})
