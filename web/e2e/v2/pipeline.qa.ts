import type { Page } from '@playwright/test'
import { fileURLToPath } from 'node:url'
import { REAL, axe, expect, resolvePath, saveJson, shot, test, writableSkill } from './lib'

/**
 * Done 4 and 5, the step panels: every step shows the exact command the backend renders (the same string
 * the CLI runs), the copy button works on localhost and over plain HTTP, Run streams the live log into the
 * panel, and a failed step shows the failure card (cause, evidence, consequence, actions).
 */
type Step = { key: string; command: string; argv: string[]; status: string; job_id: string | null }

const panels = (page: Page) => page.locator('main section[aria-labelledby]').filter({ has: page.locator('code[aria-label="Command"]') })

async function openPipeline(page: Page, path: string | null) {
  test.skip(!path, 'no skill to open on this stack')
  await page.goto(path!)
  await page.waitForLoadState('networkidle')
  await expect(page.getByRole('tab', { name: 'Pipeline' })).toHaveAttribute('aria-selected', 'true')
}

test('every step panel shows its exact command, and on the real stack it is the API command', async ({ page }, info) => {
  const path = await resolvePath(page, ':skill')
  await openPipeline(page, path)
  const n = await panels(page).count()
  expect(n, 'a step panel per pipeline step (skill, task, dataset, train, eval, export, deploy)').toBeGreaterThanOrEqual(7)
  const shown: { title: string; command: string; id: string | null }[] = []
  for (let i = 0; i < n; i++) {
    const p = panels(page).nth(i)
    await expect(p.locator('h3')).toHaveCount(1)
    await expect(p.getByRole('button', { name: 'Copy command' })).toBeVisible()
    const cmd = (await p.locator('code[aria-label="Command"]').first().textContent())?.trim() ?? ''
    expect(cmd, 'the command is a tt command, with no $ inside the copied text').toMatch(/^tt /)
    shown.push({ title: (await p.locator('h3').textContent())?.trim() ?? '', command: cmd, id: await p.getAttribute('id') })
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
      await expect(panel.locator('code[aria-label="Command"]').first(), `${s.key}: shown command is the backend's`).toHaveText(s.command)
    }
  }
})

test('step states read in words, not colour alone, and a waiting step says what it needs', async ({ page }, info) => {
  await openPipeline(page, await resolvePath(page, ':skill'))
  const states = await panels(page).evaluateAll((els) =>
    els.map((e) => ({ id: e.id, text: (e.querySelector('header, [data-part="header"]') ?? e).textContent ?? '' })),
  )
  saveJson(info, 'panel-states', states)
  for (const s of states) {
    expect(s.text, `${s.id} names its state`).toMatch(/waiting|not run|queued|running|done|failed|cancelled|serving|stopped|out of date/i)
    if (/waiting/i.test(s.text)) expect(s.text, `${s.id}: a waiting step says what it needs`).toMatch(/needs/i)
  }
})

async function firstCommand(page: Page) {
  const p = panels(page).first()
  return { panel: p, text: ((await p.locator('code[aria-label="Command"]').first().textContent()) ?? '').trim() }
}

test('copy works on localhost (secure context)', async ({ page, context }) => {
  await context.grantPermissions(['clipboard-read', 'clipboard-write'])
  await openPipeline(page, await resolvePath(page, ':skill'))
  const { panel, text } = await firstCommand(page)
  await panel.getByRole('button', { name: 'Copy command' }).click()
  await expect(panel.getByRole('status')).toHaveText(/command copied/i)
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
  await panel.getByRole('button', { name: 'Copy command' }).click()
  await expect(panel.getByRole('status')).toHaveText(/command copied/i)
  const copied = await page.evaluate(() => (window as unknown as { __copied: string[] }).__copied)
  expect(copied, 'execCommand("copy") ran with exactly the command (no "$")').toContain(text)
})

test('copy on the real LAN address (QA_LAN_URL)', async ({ browser }) => {
  const lan = process.env.QA_LAN_URL
  test.skip(!lan, 'set QA_LAN_URL=http://<box-ip>:8710 (with TACIT_ALLOWED_HOSTS) to run this on a real insecure origin')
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
  await panel.getByRole('button', { name: 'Copy command' }).click()
  await expect(panel.getByRole('status')).toHaveText(/command copied/i)
  expect(await page.evaluate(() => (window as unknown as { __copied: string[] }).__copied)).toContain(text)
  await ctx.close()
})

test('Run streams the live log into the panel, and the panel shows the job the API ran', async ({ page }, info) => {
  test.skip(!REAL, 'the mock replays a fixture; this needs a real job')
  test.setTimeout(15 * 60_000)
  const path = await writableSkill(page)
  test.skip(!path, 'no QA skill to run steps on (the API suite makes one: QA v2 …)')
  await openPipeline(page, path)
  const panel = page.locator('#step-task')
  await panel.locator('h3 button, h3[role="button"], button[aria-expanded]').first().click().catch(() => undefined)
  const shownCmd = ((await panel.locator('code[aria-label="Command"]').first().textContent()) ?? '').trim()
  await panel.getByRole('button', { name: /^(run|re-run|retry)$/i }).first().click()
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
    const jobs = await (await page.request.get('/api/jobs?status=failed&limit=50')).json()
    const rows = (Array.isArray(jobs) ? jobs : jobs.jobs) as { skill_id: string | null; error: { cause: string } | null }[]
    const hit = rows.find((j) => j.skill_id && j.error && typeof j.error === 'object')
    if (hit) {
      path = `/skills/${hit.skill_id}`
      cause = hit.error!.cause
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
  if (cause) await expect(failed.getByText(cause, { exact: false })).toBeVisible()
  await expect(failed.getByRole('button', { name: /retry/i })).toBeVisible()
  await expect(failed.getByRole('button', { name: /view log/i }).or(failed.getByRole('log')).first()).toBeVisible()
  await expect(failed.locator('[role="alert"]'), 'a failure loaded with the page is plain content, not an alert').toHaveCount(0)
  await shot(page, info, 'failure-card')
})

test('a live failure (fault instance) is announced as an alert, then is plain content after a reload', async ({ browser }, info) => {
  const fault = process.env.QA_FAULT_URL
  test.skip(!fault, 'set QA_FAULT_URL to a QA app started with TACIT_FAULT=process (DECISIONS 17)')
  test.skip(info.project.name !== 'light' && !process.env.QA_ALL_THEMES, 'one fault run per suite')
  test.setTimeout(5 * 60_000)
  const ctx = await browser.newContext({ baseURL: fault })
  const page = await ctx.newPage()
  await page.goto('/new')
  await page.getByRole('radio', { name: /upload/i }).or(page.getByText(/upload a video/i)).first().click()
  await page.locator('input[type="file"]').setInputFiles(process.env.QA_VIDEO ?? fileURLToPath(new URL('../../public/mock/samples/sort.mp4', import.meta.url)))
  await page.getByLabel(/^name/i).fill(`QA v2 fault ${Date.now().toString(36)}`)
  await page.getByRole('button', { name: /^start$/i }).click()
  await expect(page).toHaveURL(/\/skills\/sk_[0-9a-z]+/, { timeout: 60_000 })
  const id = page.url().match(/\/skills\/(sk_[0-9a-z]+)/)![1]
  const panel = page.locator('#step-skill')
  const alert = panel.getByRole('alert')
  await expect(alert, 'a failure that happens while the page is open is announced').toBeVisible({ timeout: 120_000 })
  const pipe = await (await page.request.get(`/api/skills/${id}/pipeline`)).json()
  const step = ((Array.isArray(pipe) ? pipe : pipe.steps) as { key: string; job_id: string }[]).find((s) => s.key === 'skill')!
  const job = await (await page.request.get(`/api/jobs/${step.job_id}`)).json()
  await expect(alert).toContainText(job.error.cause)
  await expect(alert).toContainText(job.error.consequence)
  await expect(panel.getByRole('button', { name: /retry/i })).toBeVisible()
  await shot(page, info, 'failure-live')
  await page.reload()
  await expect(panel.getByText(job.error.cause).first()).toBeVisible()
  await expect(panel.getByRole('alert'), 'after a reload the card is plain content').toHaveCount(0)
  await page.request.delete(`/api/skills/${id}`)
  await ctx.close()
})
