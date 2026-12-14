// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { fileURLToPath } from 'node:url'
import { CMD, expect, REAL, saveJson, shot, test } from './lib'

/**
 * Done 3 from the UI: New skill turns a video into a skill with the real models (steps, why, SOP,
 * verification), and its command preview is the command that does the same from the terminal.
 */
const VIDEO = process.env.QA_VIDEO ?? fileURLToPath(new URL('../../public/mock/samples/sort.mp4', import.meta.url))

test('New skill: visible labels, consent, and a command preview that follows the form', async ({ page }, info) => {
  await page.goto('/new')
  await expect(page.locator('header h1')).toContainText('New skill')
  const name = page.getByLabel(/^name/i)
  const expert = page.getByLabel(/^expert/i)
  const consent = page.getByRole('checkbox', { name: /agrees|consent/i })
  await expect(name).toBeVisible()
  await expect(expert).toBeVisible()
  await expect(consent).toBeVisible()
  await expect(consent, 'consent is opt-in').not.toBeChecked()
  // the command needs a video to name (DECISIONS 32); until then the page says so
  await page.locator('input[type="file"]').setInputFiles(VIDEO)
  const cmd = page.locator(CMD).first()
  await expect(cmd).toHaveText(/^tt robotics demo ingest /)   // the short form (v3 D41, D45)
  await name.fill('Kit bracket set')
  await expect(cmd, 'the preview quotes the title').toContainText(`--title 'Kit bracket set'`)
  await expert.fill('Maria Chen')
  await expect(cmd).toContainText(`--expert 'Maria Chen'`)
  await consent.check({ force: true }) // Vesper draws its box over the native input; a user clicks the box
  await expect(cmd).toContainText('--consent')
  await expect(page.getByText(/same as pressing start/i)).toBeVisible()
  saveJson(info, 'new-skill-command', { command: await cmd.textContent() })
  await shot(page, info, 'new-skill-filled')
})

test('New skill from an upload becomes a ready skill on the real models', async ({ page }, info) => {
  test.skip(!REAL, 'needs the real stack')
  test.skip(info.project.name !== 'light', 'one ingest per run is enough (it takes minutes on the chips)')
  test.setTimeout(30 * 60_000)
  const title = process.env.QA_INGEST_TITLE ?? 'Sort parts into trays'
  await page.goto('/new')
  await page.locator('input[type="file"]').setInputFiles(VIDEO) // upload is the default source
  await page.getByLabel(/^name/i).fill(title)
  await page.getByLabel(/^expert/i).fill('Dana Ruiz')
  await page.getByRole('checkbox', { name: /agrees|consent/i }).check({ force: true })
  const preview = ((await page.locator(CMD).first().textContent()) ?? '').trim()
  const t0 = Date.now()
  await page.getByRole('button', { name: /^start$/i }).click()
  await expect(page).toHaveURL(/\/skills\/sk_[0-9a-z]+/, { timeout: 120_000 })
  const id = page.url().match(/\/skills\/(sk_[0-9a-z]+)/)![1]
  const state = page.locator('#step-skill [class*="vesper-status-indicator"]').first()
  await expect(state).toHaveText(/queued|running|done/i)
  await expect(state, 'the skill step reaches Done').toHaveText(/done/i, { timeout: 25 * 60_000 })
  await expect.poll(async () => (await (await page.request.get(`/api/skills/${page.url().match(/(sk_[0-9a-z]+)/)![1]}`)).json()).status,
    { timeout: 120_000 }).toBe('ready')
  const seconds = Math.round((Date.now() - t0) / 1000)
  const sk = await (await page.request.get(`/api/skills/${id}`)).json()
  const pipe = await (await page.request.get(`/api/skills/${id}/pipeline`)).json()
  const step = ((Array.isArray(pipe) ? pipe : pipe.steps) as { key: string; job_id: string }[]).find((s) => s.key === 'skill')!
  const job = await (await page.request.get(`/api/jobs/${step.job_id}`)).json()
  saveJson(info, 'ui-ingest', { id, seconds, preview, job_cli: job.cli, status: sk.status, steps: sk.steps?.length })
  expect(sk.status).toBe('ready')
  expect(sk.steps.length, "repeats merge into one step, so at least one").toBeGreaterThanOrEqual(1)
  for (const s of sk.steps) expect(String(s.why ?? '').trim(), `step ${s.index} has a why`).not.toBe('')
  expect(String(sk.sop_markdown ?? '').length).toBeGreaterThan(200)
  expect(['verified', 'suspect']).toContain(sk.verification?.status)
  // The preview is the terminal equivalent (upload and process: `demo ingest <video> --title --expert --consent`);
  // the job the UI starts is the process half, `skill process <id>`. The flags live on the skill.
  for (const flag of [`--title '${title}'`, `--expert 'Dana Ruiz'`, '--consent']) expect(preview, 'the preview had the flag').toContain(flag)
  expect(job.cli).toBe(`tt robotics demo skill process ${id}`)
  expect(sk.title).toBe(title)
  expect(typeof sk.expert === 'string' ? sk.expert : sk.expert?.name).toBe('Dana Ruiz')
  expect(sk.consent?.motion_data, 'consent recorded').toBe(true)
  await page.getByRole('tab', { name: 'Lesson' }).click()
  await expect(page.getByText(sk.steps[0].title).first()).toBeVisible()
  await shot(page, info, 'ui-ingest-lesson')
  await page.request.delete(`/api/skills/${id}`)
})
