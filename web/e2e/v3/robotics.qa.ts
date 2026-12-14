// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import AxeBuilder from '@axe-core/playwright'
import type { Page } from '@playwright/test'
import { execFileSync } from 'node:child_process'
import { test, expect, settle, shot } from '../v2/lib'

// v3 acceptance in a real browser on the real app (ACCEPTANCE.md, the .UI rows): the Robotics section reads the same
// rows as /api/robotics and shows the command behind each action. Read-only: Serve and Stop dialogs are opened and
// closed, never started; Check sends one request to the policy that serves. The CLI under test (QA_CLI, default
// `tt robotics`) is asked about commands the page names.

const CLI = (process.env.QA_CLI ?? 'tt robotics').split(' ')
const AXE_TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']

type Row = { name: string; group?: string | null; bundle?: string | null; role: string | null; health: string; chips: number[]; endpoint: string; commands: { logs: string; stop: string } }
type ModelRow = { id: string; verified: boolean; cached: boolean; runs_here: boolean; role: string }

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

/** The one robot policy that serves and answers, or null. */
async function policy(page: Page): Promise<Row | null> {
  const s = await api<{ models: Row[] }>(page, '/api/robotics/status')
  const rows = s.models.filter((m) => m.role === 'policy' && (m.health === 'ready' || m.health === 'busy'))
  return rows.length === 1 ? rows[0] : null
}

test('675.UI 677.UI Models lists the API rows, marks verified, shows the commands', async ({ page }) => {
  const status = await api<{ models: Row[]; free_chips: number[] }>(page, '/api/robotics/status')
  const list = await api<{ models: ModelRow[]; catalog: { command: string } }>(page, '/api/robotics/models')
  await page.goto('/')
  await expect(page.getByTestId('page-models')).toBeVisible()
  await expect(page.getByTestId('catalog-rows')).toBeVisible()
  for (const m of status.models) await expect(page.getByTestId(`running-${m.name}`)).toBeVisible()
  for (const m of list.models) {
    const row = page.getByTestId(`model-${m.id}`)
    await expect(row).toBeVisible()
    await expect(row.getByTestId(m.verified ? 'tag-verified' : 'tag-unverified')).toBeVisible()
  }
  await expect(page.getByText('tt robotics status', { exact: true })).toBeVisible()
  await expect(page.getByText(list.catalog.command, { exact: true })).toBeVisible()
  await axe(page)
})

test('676.UI Serve asks before an unverified bundle and names the command (not started)', async ({ page }) => {
  const list = await api<{ models: ModelRow[] }>(page, '/api/robotics/models')
  const target = list.models.find((m) => !m.verified && !m.cached && m.runs_here)
  test.skip(!target, 'no unverified, uncached bundle to open Serve on')
  await page.goto('/')
  await page.getByTestId(`serve-${target!.id}`).click()
  const dialog = page.getByTestId('serve-dialog')
  await expect(dialog).toBeVisible()
  await expect(dialog.getByTestId('serve-confirm')).toBeVisible()
  await expect(dialog.getByTestId('serve-start')).toBeDisabled()
  await expect(dialog.getByText(`tt robotics serve ${target!.id}`, { exact: false }).first()).toBeVisible()
  await axe(page)
  await page.keyboard.press('Escape')
  await expect(dialog).toBeHidden()
})

test('677.UI Logs shows the container log and the follow command; Stop names what it stops (not started)', async ({ page }) => {
  const status = await api<{ models: Row[] }>(page, '/api/robotics/status')
  test.skip(status.models.length === 0, 'nothing serves')
  const m = status.models[0]
  await page.goto('/')
  await page.getByTestId(`logs-${m.name}`).click()
  const logs = page.getByTestId('logs-dialog')
  await expect(logs).toBeVisible()
  await expect(logs.getByText(`${m.commands.logs} --follow`)).toBeVisible()
  await page.keyboard.press('Escape')
  await page.getByTestId(`stop-${m.name}`).click()
  const stop = page.getByTestId('stop-dialog')
  await expect(stop).toBeVisible()
  await expect(stop.getByText(m.commands.stop).first()).toBeVisible()
  await axe(page)
  await page.keyboard.press('Escape')
  await expect(stop).toBeHidden()
})

test('682.UI Spec tab shows what /api/robotics/spec reads from /info', async ({ page }) => {
  const p = await policy(page)
  test.skip(!p, 'no single robot policy serves')
  const spec = await api<{ cameras: { name: string }[]; actions: { name: string }[]; horizon: number; contract: string }>(page, `/api/robotics/spec?model=${p!.name}`)
  await page.goto(`/models/${p!.name}?tab=spec`)
  const view = page.getByTestId('spec')
  await expect(view).toBeVisible()
  for (const c of spec.cameras) await expect(view.getByText(c.name, { exact: true }).first()).toBeVisible()
  for (const a of spec.actions) await expect(view.getByText(a.name, { exact: true }).first()).toBeVisible()
  await expect(view.getByTestId(`contract-${spec.contract}`)).toBeVisible()
  await expect(page.getByText(`tt robotics spec ${p!.name}`)).toBeVisible()
  await axe(page)
})

test('683.UI Check runs the shown command and passes, with timings and a curl', async ({ page }) => {
  const p = await policy(page)
  test.skip(!p, 'no single robot policy serves')
  await page.goto(`/models/${p!.name}?tab=check`)
  await page.getByTestId('check-run-demo').click()
  await expect(page.getByTestId('job-view').getByText(`tt robotics check ${p!.name}`)).toBeVisible()
  const result = page.getByTestId('check-result')
  await expect(result).toBeVisible({ timeout: 120_000 })
  await expect(result).toHaveAttribute('data-ok', 'true')
  await expect(page.getByText(/^curl -sS -X POST /)).toBeVisible()
  await axe(page)
})

test('683.UI a wrong observation names each field and sends nothing (F2)', async ({ page }) => {
  const p = await policy(page)
  test.skip(!p, 'no single robot policy serves')
  const spec = await api<{ cameras: { name: string }[]; state: { name: string; width: number }[] }>(page, `/api/robotics/spec?model=${p!.name}`)
  test.skip(spec.cameras.length < 2, 'the policy takes one camera')
  const grey = 'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAAAAAA6mKC9AAAAEklEQVR4nGNoaGhgGAWjYBQgAAAQAAFnnZf3AAAAAElFTkSuQmCC'
  const missing = spec.cameras.slice(1).map((c) => c.name)
  const group = spec.state[0].name
  const body = { images: { [spec.cameras[0].name]: grey }, state: { [group]: Array(spec.state[0].width + 17).fill(0) }, instruction: 'pick up the cup' }
  await page.goto(`/models/${p!.name}?tab=check`)
  await page.getByTestId('check-observation').fill(JSON.stringify(body))
  await page.getByTestId('check-run-observation').click()
  await expect(page.getByTestId('page-model')).toBeVisible()
  for (const field of [...missing.map((c) => `images.${c}`), `state.${group}`]) {
    await expect(page.getByText(field).first()).toBeVisible({ timeout: 60_000 })
  }
  await expect(page.getByText(/not sent|nothing (was )?sent/i).first()).toBeVisible()
})

test('685.UI Sim runs the shown command, or names only a command the CLI has (F3)', async ({ page, guard }) => {
  const p = await policy(page)
  test.skip(!p, 'no single robot policy serves')
  // a closed loop sends hundreds of queries: by default only against a policy the scene refuses before any /predict
  // (X-VLA's reduced contract, exit 7); any other policy needs QA_LOAD=1
  const spec = await api<{ contract: string }>(page, `/api/robotics/spec?model=${p!.name}`)
  test.skip(spec.contract !== 'reduced' && process.env.QA_LOAD !== '1', 'a closed loop on this policy loads it: QA_LOAD=1')
  await page.goto(`/models/${p!.name}?tab=sim`)
  await page.getByTestId('sim-run').click()
  const missing = page.getByTestId('not-in-this-build').or(page.getByTestId('sim-missing'))
  const job = page.getByTestId('job-view')
  await expect(missing.or(job).first()).toBeVisible()
  if (await missing.first().isVisible()) {
    // a build without the loop: a 501 is the endpoint saying "not here yet"; the line must not name a dead command
    guard.errors.splice(0, guard.errors.length, ...guard.errors.filter((e) => !/status of 501/.test(e)))
    const named = (await missing.first().locator('code').innerText()).trim()
    const words = named.split(/\s+/)
    expect(words.slice(0, 3)).toEqual(['tt', 'robotics', 'sim'])
    const help = execFileSync(CLI[0], [...CLI.slice(1), 'sim', '--help'], { encoding: 'utf8', env: { ...process.env, COLUMNS: '200' } })
    if (words.length > 3 && !words[3].startsWith('-')) {
      expect(help, `the page names \`${named}\` but \`sim\` takes no MODEL argument`).toMatch(/Arguments/)
    }
  } else {
    await expect(job.getByTestId('command').first()).toContainText(`tt robotics sim ${p!.name}`)
    if (spec.contract === 'reduced') {
      // honest scope (v3 D10): the scene cannot drive raw model-space actions, so nothing runs and the page says why
      await expect(page.getByTestId('sim-problems')).toContainText(/the scene (supplies|applies)/i, { timeout: 60_000 })
      await expect(page.getByTestId('sim-result')).toHaveCount(0)
    } else {
      await expect(page.getByTestId('sim-result').or(page.getByTestId('sim-problems')).first()).toBeVisible({ timeout: 300_000 })
    }
  }
  await axe(page)
})

test('Runs lists the robotics jobs with their command', async ({ page }) => {
  const jobs = await api<{ jobs?: { kind: string; cli: string | null }[] } | { kind: string; cli: string | null }[]>(page, '/api/jobs?limit=20')
  const list = Array.isArray(jobs) ? jobs : (jobs.jobs ?? [])
  const robotics = list.find((j) => j.cli?.startsWith('tt robotics '))
  test.skip(!robotics, 'no robotics job yet')
  await page.goto('/runs')
  await expect(page.getByTestId('page-runs')).toBeVisible()
  await expect(page.getByText(robotics!.cli!).first()).toBeVisible()
  await axe(page)
})

// ---- Round 2 (v3 D39, D40; ACCEPTANCE U6): what a serve would use, what holds the chips, where a newcomer starts ----

type Holder = { chip: number | null; port: number | null; name: string; kind: string; stop: string | null }
type Preflight = { model: string; ok: boolean; picked: boolean; reason: string | null; chips: number[] | null; port: number | null; holders: Holder[] }
type First = { newcomer: boolean; try: { command: string; argv: string[]; why: string }[] }

test('U6 Serve says before Start which chip and port it would use, or what holds them (not started)', async ({ page }, info) => {
  const status = await api<{ models: Row[] }>(page, '/api/robotics/status')
  const list = await api<{ models: ModelRow[] }>(page, '/api/robotics/models')
  const serving = new Set(status.models.map((m) => m.bundle))
  const target = list.models.find((m) => m.verified && m.runs_here && !serving.has(m.id))
  test.skip(!target, 'no verified bundle that runs here and is not serving')
  const pf = await api<Preflight>(page, `/api/robotics/serve/preflight?model=${encodeURIComponent(target!.id)}`)
  await page.goto('/')
  await page.getByTestId(`serve-${target!.id}`).click()
  const dialog = page.getByTestId('serve-dialog')
  const view = dialog.getByTestId('serve-preflight')
  await expect(view).toBeVisible()
  await expect(view).toHaveAttribute('data-ok', String(pf.ok))
  if (pf.ok) {
    await expect(view).toContainText(`port ${pf.port}`)
    for (const c of pf.chips ?? []) await expect(view).toContainText(String(c))
  } else {
    // nothing starts while the chip or port is held: each holder by chip (or port), and its stop command or why not
    await expect(view).toHaveAttribute('data-reason', pf.reason!)
    await expect(dialog.getByTestId('serve-start')).toBeDisabled()
    for (const h of pf.holders) {
      const where = h.chip != null ? `Chip ${h.chip}` : `Port ${h.port}`
      const item = view.getByTestId(`preflight-holder-${h.name}`).filter({ hasText: where })
      await expect(item).toBeVisible()
      if (h.stop) await expect(item.getByText(h.stop, { exact: true })).toBeVisible()
      else await expect(item.getByTestId(`preflight-holder-note-${h.name}`)).toBeVisible()
    }
  }
  await expect(dialog.getByTestId('serve-command')).toContainText(`tt robotics serve ${target!.id}`)
  await axe(page)
  await shot(page, info, `u6-serve-preflight-${pf.ok ? 'ok' : pf.reason}`)
  // a model holder's Stop opens the Stop dialog on it; Escape closes that one and leaves Serve open (nothing stops)
  const h = pf.holders.find((x) => x.kind === 'model' && x.stop && status.models.some((m) => (m.group ?? m.name) === x.name))
  if (h) {
    await view.getByTestId(`preflight-stop-${h.name}`).first().click()
    const stop = page.getByTestId('stop-dialog')
    await expect(stop.getByText(h.stop!).first()).toBeVisible()
    await axe(page)
    await page.keyboard.press('Escape')
    await expect(stop).toBeHidden()
    await expect(dialog).toBeVisible()
  }
  await page.keyboard.press('Escape')
  await expect(dialog).toBeHidden()
})

test('U6 Models names what holds each chip when none is free, with Stop for a model (not stopped)', async ({ page }, info) => {
  const status = await api<{ models: Row[]; free_chips: number[] }>(page, '/api/robotics/status')
  const box = await api<{ chips: { id: number; holder: { name: string } | null }[] }>(page, '/api/robotics/chips')
  await page.goto('/')
  const line = page.getByTestId('free-chips')
  if (status.free_chips.length) {
    if (status.models.length) await expect(line).toContainText(`Free: ${status.free_chips.map((c) => `chip ${c}`).join(', ')}`)
    test.skip(true, `chips ${status.free_chips.join(', ')} are free: the no-free-chip line is checked when none is`)
  }
  await expect(line).toContainText('Every chip is in use')
  for (const c of box.chips) {
    const m = status.models.find((r) => r.chips.includes(c.id))
    const held = line.getByTestId(`chip-held-${c.id}`)
    if (m) {
      await expect(held).toContainText(m.group ?? m.name)
      await expect(held.getByTestId(`chip-held-stop-${c.id}`)).toBeVisible()
    } else if (c.holder) {
      await expect(held).toContainText(c.holder.name)
      await expect(held.getByRole('button')).toHaveCount(0) // what tt did not start, TT-Robotics does not stop
    }
  }
  await axe(page)
  await shot(page, info, 'u6-models-no-free-chip')
  const m = status.models.find((r) => r.chips.length > 0)
  test.skip(!m, 'no model holds a chip')
  await line.getByTestId(`chip-held-stop-${m!.chips[0]}`).click()
  const stop = page.getByTestId('stop-dialog')
  await expect(stop.getByText(m!.commands.stop).first()).toBeVisible()
  await page.keyboard.press('Escape')
  await expect(stop).toBeHidden()
})

test("U6 New here: Models shows the first screen's three commands to a newcomer, and only then", async ({ page }, info) => {
  const first = await api<First>(page, '/api/robotics/first')
  const read = page.waitForResponse((r) => r.url().endsWith('/api/robotics/first'))
  await page.goto('/')
  await read
  await expect(page.getByTestId('section-running')).toBeVisible()
  await settle(page)
  const panel = page.getByTestId('models-try')
  if (!first.newcomer) {
    info.annotations.push({ type: 'state', description: 'not a newcomer (something besides the reference stack runs): no panel' })
    await expect(panel).toHaveCount(0)
    return
  }
  await expect(panel).toBeVisible()
  expect(first.try).toHaveLength(3)
  for (const [i, t] of first.try.entries()) {
    await expect(panel.getByTestId(`models-try-${i}`).getByText(t.command, { exact: true })).toBeVisible()
    // every command it shows exists: the CLI under test knows it
    const words = t.argv.slice(2)
    execFileSync(CLI[0], [...CLI.slice(1), ...words, '--help'], { encoding: 'utf8', env: { ...process.env, COLUMNS: '200' } })
  }
  await axe(page)
  await shot(page, info, 'u6-models-new-here')
})
