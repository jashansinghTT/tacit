// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import AxeBuilder from '@axe-core/playwright'
import type { Page } from '@playwright/test'
import { test, expect, REAL } from './fixtures'

// The Robotics section's Models page (v3 card ui, step 1): `tt robotics list`, `status`, `serve`, `stop`,
// `logs` and the stacks, on the mock backend's copy of this box (CONTRACT 2-3). Against the real app
// (TT_ROBOTICS_E2E_BASE) only the first test runs: the catalog as the API lists it, and the sections whose endpoint
// is not on main yet naming their command (v3 D21).

const N16 = 'changh95/GR00T-N1.6-3B-p150'
// the mock's one invented row (tt verifies every real robotics bundle here): it exercises tt's confirmation
const UNVERIFIED = 'mock-only/unverified-example-p150'

/** GET an API path as the page sees it: the real backend, or on the mock the app's own client (its in-page backend). */
async function apiGet(page: Page, path: string): Promise<{ status: number; body: unknown }> {
  if (REAL) {
    const r = await page.request.get(path)
    return { status: r.status(), body: await r.json() }
  }
  return page.evaluate(async (p) => {
    // the dev server's copy of the module the app itself uses (a path the test's TypeScript does not resolve)
    const url = '/src/lib/api/client.ts'
    const { request } = (await import(/* @vite-ignore */ url)) as { request: (path: string) => Promise<unknown> }
    try {
      return { status: 200, body: await request(p) }
    } catch (e) {
      return { status: (e as { status?: number }).status ?? 0, body: null }
    }
  }, path)
}

async function axe(page: Page) {
  const results = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']).analyze()
  return results.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(' ')).join(', ')}`)
}

test('the catalog lists exactly what the API lists, with its verified marking and source command', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByTestId('page-title')).toHaveText('Models')
  const api = (await apiGet(page, '/api/robotics/models')).body as { models: { id: string; name: string; verified: boolean }[]; catalog: { command: string } }
  const rows = page.getByTestId('catalog-table').locator('tbody tr')
  await expect(rows).toHaveCount(api.models.length, { timeout: 30_000 })
  for (const m of api.models) {
    const row = page.getByTestId(`model-${m.id}`)
    await expect(row).toContainText(m.name)
    await expect(row.getByTestId(m.verified ? 'tag-verified' : 'tag-unverified')).toBeVisible()
  }
  await expect(page.getByTestId('catalog-command').getByTestId('command')).toHaveText(api.catalog.command)
  // what runs: the table, or (on a main without core's status endpoint) one line naming the command
  if ((await apiGet(page, '/api/robotics/status')).status === 404) {
    await expect(page.getByTestId('running-missing')).toContainText('tt robotics status')
    await expect(page.getByTestId('models-offline')).toHaveCount(0)
  } else {
    await expect(page.getByTestId('running-table').or(page.getByTestId('running-empty'))).toBeVisible()
  }
})

test('the home page is Models: what runs, what can run, and the stacks', async ({ page }) => {
  test.skip(REAL, 'mock data')
  await page.goto('/')
  await expect(page.getByTestId('page-title')).toHaveText('Models')
  await expect(page).toHaveTitle('Models · TT-Robotics')
  // running: one row per co-host member, with chip, endpoint and health
  const running = page.getByTestId('running-table')
  await expect(running.locator('tbody tr')).toHaveCount(10)
  await expect(page.getByTestId('running-hamer')).toContainText('chip 0')
  await expect(page.getByTestId('running-hamer')).toContainText('http://127.0.0.1:21000')
  await expect(page.getByTestId('running-gaze')).toHaveAttribute('data-health', 'busy')
  // what a health that is not "ready" rests on, in core's words; and whether a chip is free to serve on
  await expect(page.getByTestId('why-gaze')).toHaveText('a check timed out; it answered 40 s ago')
  await expect(page.getByTestId('free-chips')).toHaveText('Every chip is in use: stop a model to serve another.')
  await expect(page.getByTestId('running-gr00t')).toHaveAttribute('data-health', 'starting')
  await expect(page.getByTestId('models-starting')).toContainText('gr00t on chip 3')
  // the CPU reference server says it runs on the CPU, never on a chip
  await expect(page.getByTestId('running-reference-policy')).toContainText('CPU reference server')
  await expect(page.getByTestId('section-running').getByTestId('command')).toHaveText('tt robotics status')
  await expect(page.getByTestId('app-line')).toContainText('not the product')
  // the header and footer count what status runs here, not the reference app's nine (qa F5); busy still answers
  await expect(page.getByTestId('running-menu')).toContainText('9/10 running')
  await expect(page.getByTestId('footer-stats')).toContainText('Running9/10')
  // the stacks (core's stack files): reference is up, but tt started its groups, not the stack, so it has nothing to stop
  await expect(page.getByTestId('stack-reference')).toHaveAttribute('data-state', 'up')
  await expect(page.getByTestId('stack-reference-speech')).toHaveAttribute('data-state', 'running')
  await expect(page.getByTestId('stack-reference-speech')).toContainText('tt-model-cohost-speech-blackhole-p150 · already running')
  await expect(page.getByTestId('stack-nothing-to-stop-reference')).toBeVisible()
  await expect(page.getByTestId('stack-stop-reference')).toHaveCount(0)
  // policy-perception shares the vision co-host; GR00T, served on its own, holds its policy's chip
  await expect(page.getByTestId('stack-policy-perception')).toHaveAttribute('data-state', 'partial')
  await expect(page.getByTestId('stack-policy-perception-policy')).toHaveAttribute('data-state', 'blocked')
  await expect(page.getByTestId('stack-policy-perception-policy')).toContainText('chip 3 is held by tt-model-gr00t-n1.7-3b-p150-default')
  // a running co-host bundle is marked in the catalog (by status's bundle) instead of offered to Serve
  await expect(page.getByTestId('running-as-jashansinghTT/cohost-speech-blackhole')).toContainText('Running as speech')
  await expect(page.getByTestId('serve-jashansinghTT/cohost-speech-blackhole')).toHaveCount(0)
})

test('a stack: Serve refuses while a chip it needs is held, then starts only what is absent; Stop stops only that', async ({ page }) => {
  test.skip(REAL, 'mock data')
  // three jobs in a row (about 25 s alone): room for a box under load
  test.setTimeout(180_000)
  await page.goto('/')
  // before pressing Serve the dialog says what is reused and what is blocked
  await page.getByTestId('stack-serve-policy-perception').click()
  const serve = page.getByTestId('serve-dialog')
  await expect(serve.getByTestId('serve-instance-vision')).toContainText('already running')
  await expect(serve.getByTestId('serve-instance-policy')).toHaveAttribute('data-state', 'blocked')
  await expect(serve.getByTestId('command')).toHaveText('tt robotics serve --stack policy-perception')
  await page.getByTestId('serve-start').click()
  const card = serve.getByTestId('failure-card')
  await expect(card).toContainText('policy: chip 3 is held by tt-model-gr00t-n1.7-3b-p150-default', { timeout: 20_000 })
  await expect(card).toContainText('tt robotics stop gr00t')
  await page.getByTestId('serve-close').click()
  await expect(page.getByTestId('running-hamer')).toBeVisible()

  // free chip 3, then the stack starts its policy and reuses the vision co-host
  await page.getByTestId('stop-gr00t').click()
  await page.getByTestId('stop-start').click()
  await expect(page.getByTestId('stop-done')).toBeVisible({ timeout: 20_000 })
  await page.getByTestId('stop-close').click()
  await expect(page.getByTestId('stack-policy-perception-policy')).toHaveAttribute('data-state', 'absent')
  await page.getByTestId('stack-serve-policy-perception').click()
  await page.getByTestId('serve-start').click()
  await expect(page.getByTestId('serve-ready')).toBeVisible({ timeout: 40_000 })
  await page.getByTestId('serve-close').click()
  await expect(page.getByTestId('stack-policy-perception')).toHaveAttribute('data-state', 'up')
  await expect(page.getByTestId('stack-policy-perception-policy')).toContainText('started by this stack')
  await expect(page.getByTestId('running-policy')).toContainText('chip 3')

  // Stop the stack: it names what it stops and what it leaves
  await page.getByTestId('stack-stop-policy-perception').click()
  const stop = page.getByTestId('stop-dialog')
  await expect(stop.getByTestId('stop-stack-which')).toHaveText('It stops policy (chip 3). vision keeps running: this stack did not start it.')
  await expect(stop.getByTestId('command')).toHaveText('tt robotics stop --stack policy-perception')
  // scan once the dialog has finished fading in (a box under load runs it late); a status pulse never ends
  await page.waitForFunction(() => document.getAnimations().every((a) => a.playState !== 'running' || a.effect?.getComputedTiming().iterations === Infinity))
  expect(await axe(page)).toEqual([])
  await page.getByTestId('stop-start').click()
  await expect(page.getByTestId('stop-done')).toBeVisible({ timeout: 20_000 })
  await page.getByTestId('stop-close').click()
  await expect(page.getByTestId('running-policy')).toHaveCount(0)
  await expect(page.getByTestId('running-hamer')).toBeVisible()
  await expect(page.getByTestId('stack-policy-perception-policy')).toHaveAttribute('data-state', 'absent')
})

test('verified and unverified bundles differ at a glance, and the list command follows the filters', async ({ page }) => {
  test.skip(REAL, 'mock data')
  await page.goto('/')
  const catalog = page.getByTestId('catalog-table')
  await expect(page.getByTestId('model-changh95/GR00T-N1.7-3B-p150').getByTestId('tag-verified')).toBeVisible()
  await expect(page.getByTestId(`model-${N16}`).getByTestId('tag-verified')).toBeVisible()
  await expect(page.getByTestId('model-changh95/RLDX-1-PT-p150').getByTestId('tag-verified')).toBeVisible()
  await expect(page.getByTestId(`model-${UNVERIFIED}`).getByTestId('tag-unverified')).toBeVisible()
  // status names a co-host's members by their models, not by the bundle: the catalog offers Serve, and core refuses
  // it as already serving (shown in the dialog)
  await expect(page.getByTestId('model-jashansinghTT/cohost-speech-blackhole').getByTestId('tag-unverified')).toBeVisible()
  // a running bundle says so instead of offering Serve
  await expect(page.getByTestId('model-changh95/GR00T-N1.7-3B-p150')).toContainText(/running as gr00t/i)
  await expect(page.getByTestId('serve-changh95/GR00T-N1.7-3B-p150')).toHaveCount(0)
  // where the rows come from: tt's own catalog command, for this box's board
  await expect(page.getByTestId('catalog-command').getByTestId('command')).toHaveText('tt model list --include-unverified --json --hw p300x2')
  await expect(page.getByTestId('catalog-command')).toContainText("tt's catalog for p300x2, read 12 s ago")
  await expect(page.getByTestId('catalog-command')).toContainText('found by their ids')

  await page.getByTestId('catalog-role-policy').click()
  await expect(catalog.locator('tbody tr')).toHaveCount(7)
  await expect(catalog).not.toContainText('HaMeR')
  await page.getByTestId('catalog-role-all').click()

  await page.getByTestId('catalog-cached').click()
  await expect(catalog.locator('tbody tr')).toHaveCount(9)
  await expect(page.getByTestId('catalog-command').getByTestId('command')).toHaveText('tt model list --include-unverified --json --hw p300x2')
  await expect(page.getByTestId(`model-${UNVERIFIED}`)).toHaveCount(0)
  await expect(page.getByTestId('model-changh95/RLDX-1-PT-p150')).toHaveCount(0)
  await page.getByTestId('catalog-cached').click()
  await page.getByTestId('catalog-all').click()
  await expect(page.getByTestId('catalog-command').getByTestId('command')).toHaveText('tt model list --include-unverified --json --all')
  await expect(catalog.locator('tbody tr')).toHaveCount(12)
})

test('serving an unverified bundle asks first; with every chip held it fails naming the holder', async ({ page }) => {
  test.skip(REAL, 'mock data')
  await page.goto('/')
  await page.getByTestId(`serve-${UNVERIFIED}`).click()
  const dialog = page.getByTestId('serve-dialog')
  await expect(dialog).toBeVisible()
  await expect(dialog.getByTestId('command')).toHaveText(`tt robotics serve ${UNVERIFIED}`)
  await expect(page.getByTestId('serve-start')).toBeDisabled()
  await page.getByTestId('serve-confirm').click()
  await page.getByTestId('serve-start').click()
  // the job's own command answers tt's question with --yes
  const job = dialog.getByTestId('job-view')
  await expect(job.getByTestId('command').first()).toHaveText(`tt robotics serve ${UNVERIFIED} --yes`)
  await expect(job).toHaveAttribute('data-status', 'failed', { timeout: 20_000 })
  const card = dialog.getByTestId('failure-card')
  await expect(card).toContainText('No free chip')
  await expect(card).toContainText('Stop gr00t to free chip 3')
  await expect(card).toContainText('tt robotics stop gr00t')
  // nothing was pulled before the chip check
  await expect(job.getByTestId('checklist').locator('li', { hasText: 'Pull the bundle' })).toHaveAttribute('data-state', 'pending')
})

test('stop a model, then serve a policy on the freed chip until it is ready', async ({ page }) => {
  test.skip(REAL, 'mock data')
  test.setTimeout(90_000)
  await page.goto('/')
  await page.getByTestId('stop-gr00t').click()
  const stop = page.getByTestId('stop-dialog')
  await expect(stop).toContainText('frees chip 3')
  await expect(stop.getByTestId('command')).toHaveText('tt robotics stop gr00t')
  await page.getByTestId('stop-start').click()
  await expect(page.getByTestId('stop-done')).toContainText('chip 3 is free', { timeout: 20_000 })
  await page.getByTestId('stop-close').click()
  await expect(page.getByTestId('running-gr00t')).toHaveCount(0)

  await page.getByTestId(`serve-${N16}`).click()
  // a verified bundle serves without tt's question
  await expect(page.getByTestId('serve-confirm')).toHaveCount(0)
  await page.getByTestId('serve-start').click()
  const dialog = page.getByTestId('serve-dialog')
  await expect(dialog.getByTestId('job-view').getByTestId('command').first()).toHaveText(`tt robotics serve ${N16}`)
  // live: the checklist moves and the log fills while it runs
  await expect(dialog.getByTestId('job-view')).toHaveAttribute('data-status', 'running')
  await expect(dialog.getByRole('log').locator('tr').first()).toBeVisible()
  await expect(page.getByTestId('serve-ready')).toContainText('http://127.0.0.1:', { timeout: 40_000 })
  // on disk already: the pull is skipped and says why
  await expect(dialog.getByTestId('checklist').locator('li[data-state="done"]')).toHaveCount(4)
  await expect(dialog.getByTestId('checklist').locator('li[data-state="skipped"]')).toContainText('on disk')
  await page.getByTestId('serve-close').click()
  await expect(page.getByTestId(`model-${N16}`)).toContainText(/running as/i)
  await expect(page.getByTestId('running-table').locator('tbody tr', { hasText: N16 })).toContainText('chip 3')
})

test("stopping a co-host member says its whole group goes; a model's log opens with its command", async ({ page }) => {
  test.skip(REAL, 'mock data')
  await page.goto('/')
  await page.getByTestId('stop-hamer').click()
  // a member stops with its co-host, by the co-host's name (core refuses a member alone)
  await expect(page.getByTestId('stop-dialog')).toContainText('Stop the vision co-host?')
  await expect(page.getByTestId('stop-cohost')).toContainText('gaze, rfdetr, vggt')
  await expect(page.getByTestId('stop-dialog').getByTestId('command')).toHaveText('tt robotics stop vision')
  await page.getByRole('button', { name: 'Cancel' }).click()
  await expect(page.getByTestId('stop-dialog')).toBeHidden()

  await page.getByTestId('logs-gr00t').click()
  const logs = page.getByTestId('logs-dialog')
  await expect(logs.getByRole('log')).toContainText('Compiling the model for the device')
  await expect(logs.getByTestId('command')).toHaveText('tt robotics logs gr00t --follow')
})

test('rows from an older read say so and can be read again', async ({ page }) => {
  test.skip(REAL, 'mock data')
  await page.addInitScript(() => localStorage.setItem('tt-robotics.mock.catalog', 'stale'))
  await page.goto('/')
  const stale = page.getByTestId('catalog-stale')
  await expect(stale).toContainText('did not answer just now (tt model list timed out after 60 s)')
  await expect(stale).toContainText('read 3 h ago')
  await expect(page.getByTestId('catalog-table').locator('tbody tr')).toHaveCount(12)
  expect(await axe(page)).toEqual([])
  await stale.getByRole('button', { name: 'Try again' }).click()
  await expect(stale).toBeHidden()
  await expect(page.getByTestId('catalog-command')).toContainText('read 0 s ago')
})

test('a catalog tt cannot read says why and what to run', async ({ page }) => {
  test.skip(REAL, 'mock data')
  await page.addInitScript(() => localStorage.setItem('tt-robotics.mock.catalog', 'down'))
  await page.goto('/')
  const error = page.getByTestId('catalog-error')
  await expect(error).toContainText("tt's catalog could not be read")
  await expect(error.getByTestId('command')).toHaveText('tt model list --include-unverified --json --hw p300x2')
  await expect(page.getByTestId('catalog-table')).toHaveCount(0)
  expect(await axe(page)).toEqual([])
})

test('in a build with only the catalog, the other sections name their command instead of failing', async ({ page }) => {
  test.skip(REAL, 'mock data')
  // main before core's status, serve and stacks endpoints (v3 D21): they answer 404 (GET) and 405 (POST)
  await page.addInitScript(() => localStorage.setItem('tt-robotics.mock.endpoints', 'models'))
  await page.goto('/')
  await expect(page.getByTestId('catalog-table').locator('tbody tr')).toHaveCount(12)
  await expect(page.getByTestId('running-missing')).toHaveText(/^Not in this build of the app yet\. tt robotics status shows what runs/)
  await expect(page.getByTestId('stacks-missing')).toContainText('tt robotics serve --stack FILE')
  await expect(page.getByTestId('models-offline')).toHaveCount(0)
  await expect(page.getByTestId('failure-card')).toHaveCount(0)
  // serving from here names the terminal command, as one line, not a failure card
  await page.getByTestId(`serve-${N16}`).click()
  await page.getByTestId('serve-start').click()
  await expect(page.getByTestId('serve-missing')).toContainText(`tt robotics serve ${N16}`)
  await expect(page.getByTestId('serve-error')).toHaveCount(0)
  expect(await axe(page)).toEqual([])
})

test('a box where nothing runs says how to serve the first model', async ({ page }) => {
  test.skip(REAL, 'mock data')
  await page.addInitScript(() => localStorage.setItem('tt-robotics.mock.robotics', 'empty'))
  await page.goto('/')
  await expect(page.getByTestId('running-empty')).toContainText('Nothing runs yet')
  await expect(page.getByTestId('app-line')).toContainText('not running')
  await expect(page.getByTestId('stack-reference')).toHaveAttribute('data-state', 'down')
})

for (const theme of ['light', 'dark'] as const) {
  test(`Models and its dialogs have no axe violations (${theme})`, async ({ page }) => {
    test.skip(REAL, 'mock data')
    await page.addInitScript((t) => localStorage.setItem('tt-robotics-theme', t), theme)
    await page.goto('/')
    await expect(page.getByTestId('running-table')).toBeVisible()
    await expect(page.getByTestId('catalog-table')).toBeVisible()
    await page.waitForTimeout(500)
    expect(await axe(page)).toEqual([])

    await page.getByTestId(`serve-${UNVERIFIED}`).click()
    await expect(page.getByTestId('serve-confirm')).toBeVisible()
    await page.waitForTimeout(300)
    expect(await axe(page)).toEqual([])
    await page.keyboard.press('Escape')

    await page.getByTestId('stop-hamer').click()
    await expect(page.getByTestId('stop-cohost')).toBeVisible()
    await page.waitForTimeout(300)
    expect(await axe(page)).toEqual([])
    await page.keyboard.press('Escape')

    await page.getByTestId('logs-hamer').click()
    await expect(page.getByTestId('logs-dialog').getByRole('log')).toBeVisible()
    await page.waitForTimeout(300)
    expect(await axe(page)).toEqual([])
  })
}
