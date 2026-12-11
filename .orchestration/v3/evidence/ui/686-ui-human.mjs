// 686.UI human pass on the real API: main's backend on :8740 (data's slice), the Datasets page as a person uses it.
// Read-only toward the box: validation reads the served policy's /info; the conversion writes only under /tmp/ui-686.
import { chromium } from '/home/jashan/tacit-wt/v3-ui/web/node_modules/playwright/index.mjs'
const BASE = 'http://127.0.0.1:8740'
const EV = process.argv[2] ?? '/tmp/v3-ui-look'
const D = '/tmp/ui-686'
const now = () => new Date().toISOString().slice(11, 19)
const log = (...a) => console.log(`[${now()}]`, ...a)
const browser = await chromium.launch()
const ctx = await browser.newContext({ viewport: { width: 1440, height: 1000 } })
const page = await ctx.newPage()
const errors = []
page.on('console', (m) => m.type() === 'error' && errors.push(m.text()))
page.on('pageerror', (e) => errors.push(e.message))
await page.addInitScript(() => localStorage.setItem('tt-robotics-theme', 'light'))
const settle = () => page.waitForFunction(() => document.getAnimations().every((a) => a.playState !== 'running' || a.effect?.getComputedTiming().iterations === Infinity))
const shot = async (name, sel) => { await settle(); if (sel) await page.evaluate((s) => document.querySelector(s)?.scrollIntoView({ block: 'start' }), sel); await page.waitForTimeout(300); await page.screenshot({ path: `${EV}/${name}.png` }); log('screenshot', name) }

await page.goto(`${BASE}/datasets`)
await page.getByTestId('page-datasets').waitFor()
// the policies status lists (X-VLA, re-served on chip 3 by the lead) and the spec-on-disk choice
await page.getByTestId('validate-on-disk').waitFor({ timeout: 60000 })
await page.waitForTimeout(1500)
for (const r of await page.locator('input[name="validate-model"]').all()) log('choice:', await r.getAttribute('data-testid'), 'checked', await r.isChecked())
const servedXvla = (await page.getByTestId('validate-model-xvla-base-p150').count()) > 0
if (!servedXvla) {
  await page.getByTestId('validate-on-disk').check()
  await page.getByTestId('validate-spec').fill(`${D}/specs/xvla-base-p150`)
}
log('against:', servedXvla ? 'the served X-VLA (its /info)' : 'the X-VLA recording on disk')
// 1. a LeRobot dataset made for X-VLA
await page.getByTestId('validate-path').fill(`${D}/lerobot-v3-xvla`)
await page.getByTestId('validate-run').click()
log('command:', await page.getByTestId('job-view').getByTestId('command').first().innerText())
const v = page.getByTestId('validation')
await v.waitFor({ timeout: 90000 })
log('verdict:', await v.getAttribute('data-ok'), '|', (await v.locator('.vesper-status-indicator').first().innerText()).trim())
log('dataset:', (await v.getByTestId('validation-dataset').innerText()).replace(/\s+/g, ' ').slice(0, 300))
for (const row of await v.getByTestId('validation-fields').locator('tbody tr').all()) log('  field:', (await row.innerText()).replace(/\s+/g, ' '))
await shot('686-ui-real-validate-fits-light', '[data-testid="validation"]')

// 2. a ROS 2 bag that does not fit
await page.getByTestId('validate-path').fill(`${D}/ros2-mismatch.mcap`)
await page.getByTestId('validate-run').click()
const card = page.getByTestId('section-validate').getByTestId('failure-card')
await card.waitFor({ timeout: 90000 })
log('card:', (await card.getByTestId('failure-cause').innerText()).trim())
log('problems:', (await page.getByTestId('validate-problems').innerText()).replace(/\n+/g, ' | '))
log('a report table shown on failure?', await page.getByTestId('validation').count())
await shot('686-ui-real-validate-mismatch-light', '[data-testid="validate-problems"]')

// 3. convert the ROS 2 bag to LeRobot (output next to it, under /tmp/ui-686), then validate the copy
await page.getByTestId('convert-src').fill(`${D}/ros2-droid`)
await page.getByTestId('convert-to-lerobot').check()
await page.getByTestId('convert-run').click()
log('convert command:', await page.getByTestId('section-convert').getByTestId('job-view').getByTestId('command').first().innerText())
const done = page.getByTestId('convert-done')
await done.waitFor({ timeout: 120000 })
log('convert:', (await done.innerText()).replace(/\s+/g, ' ').slice(0, 600))
await shot('686-ui-real-convert-light', '[data-testid="convert-done"]')
await page.getByTestId('convert-validate').click()
log('validate path now:', await page.getByTestId('validate-path').inputValue())
await page.getByTestId('validate-on-disk').check()
await page.getByTestId('validate-spec').fill(`${D}/specs/GR00T-N1.7-3B-p150`)
await page.getByTestId('validate-run').click()
await page.waitForFunction(() => document.querySelector('[data-testid="validation"]') || document.querySelector('[data-testid="validate-problems"]'), null, { timeout: 90000 })
log('copy against GR00T N1.7 (recording):', (await page.getByTestId('section-validate').innerText()).match(/(Fits|Does not fit) [^\n]*|\d+ fields? of the dataset do(es)? not fit [^\n]*/)?.[0])

// 4. converting again: the output exists
await page.getByTestId('convert-run').click()
await page.getByTestId('convert-error').waitFor({ timeout: 30000 })
log('convert again:', (await page.getByTestId('convert-error').innerText()).replace(/\s+/g, ' '))

// 5. fine-tuning
const ft = page.getByTestId('finetune')
await ft.waitFor({ timeout: 30000 })
log('finetune:', (await page.getByTestId('finetune-why-not').innerText()).slice(0, 160))
for (const f of await ft.locator('li').all()) log('  family:', (await f.innerText()).replace(/\s+/g, ' ').slice(0, 160))
await shot('686-ui-real-finetune-light', '[data-testid="section-finetune"]')
log('console errors:', JSON.stringify(errors))
await browser.close()
