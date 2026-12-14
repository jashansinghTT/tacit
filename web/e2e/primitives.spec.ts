// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import AxeBuilder from '@axe-core/playwright'
import { test, expect, REAL } from './fixtures'

// The step panel and its parts (design brief 10), on the mock-only primitives gallery.
test.skip(REAL, 'the gallery exists in mock builds only')

test.beforeEach(async ({ page }) => {
  await page.goto('/_primitives')
  await expect(page.getByTestId('page-primitives')).toBeVisible()
})

test('each step state shows its status, action and body', async ({ page }) => {
  const expectations: [string, string, RegExp | null][] = [
    ['skill', 'running', /^Cancel$/],
    ['train', 'idle', /^Run$/],
    ['eval', 'failed', /^Retry$/],
    ['export', 'waiting', /^Run$/],
    ['task', 'done', /^Re-run$/],
    ['deploy', 'cancelled', /^Re-run$/],
  ]
  for (const [key, status, action] of expectations) {
    const panel = page.getByTestId(`step-${key}`)
    await expect(panel).toHaveAttribute('data-status', status)
    if (action) await expect(panel.getByTestId(new RegExp(`step-${key}-(run|cancel)`))).toHaveText(action)
  }
  // waiting: Run is disabled and says what it needs
  await expect(page.getByTestId('step-export-run')).toBeDisabled()
  await expect(page.getByTestId('step-export-needs')).toHaveText('Needs: 05 Evaluate')
  // the next step's Run is the primary button
  await expect(page.getByTestId('step-train-run')).toHaveClass(/vesper-button-primary/)
  // done steps fold to header, command and one-line result
  await expect(page.getByTestId('step-task-toggle')).toHaveAttribute('aria-expanded', 'false')
  await expect(page.getByTestId('step-task-result-line')).toContainText('Expert feasible')
  // stale: out of date, and Re-run is primary because it is next
  await expect(page.getByTestId('step-stale')).toContainText('Out of date')
  await expect(page.getByTestId('step-stale-run')).toHaveClass(/vesper-button-primary/)
})

test('a running step shows its checklist, a real counter and the live tail', async ({ page }) => {
  const panel = page.getByTestId('step-dataset')
  await expect(panel.getByTestId('checklist').locator('li')).toHaveCount(3)
  await expect(panel.getByTestId('step-dataset-progress')).toContainText('120/200 episodes')
  await expect(panel.getByTestId('log-tail').locator('tr')).toHaveCount(6)
  await expect(panel.getByTestId('log-toolbar')).toContainText('Live')
  // a skipped row says why
  await expect(page.getByTestId('step-skill').getByTestId('checklist')).toContainText('skipped: no narration language chosen')
})

test('the failure card diagnoses, and the log opens at the first error', async ({ page }) => {
  const panel = page.getByTestId('step-eval')
  const card = panel.getByTestId('failure-card')
  await expect(card.getByTestId('failure-cause')).toHaveText('GR00T N1.7 on chip 3 is not answering')
  await expect(card.getByTestId('failure-evidence')).toContainText('connection refused')
  await expect(card.getByTestId('failure-evidence')).toContainText('(log line 6)')
  await expect(card.getByTestId('failure-consequence')).toContainText('Train is unaffected')
  await expect(card.getByTestId('failure-command').getByTestId('command')).toHaveText('tt model logs changh95/GR00T-N1.7-3B-p150 --tail 50')
  // loaded with the page, so it is plain content, not an alert
  await expect(card).not.toHaveAttribute('role', 'alert')
  const viewer = panel.getByTestId('log-viewer')
  await expect(viewer.locator('tr[data-n="6"]')).toHaveClass(/outline/)
  await expect(panel.getByTestId('log-toolbar')).toContainText('2 errors')
})

test('editing a param previews the command; Run queues and locks the params', async ({ page }) => {
  const panel = page.getByTestId('step-train')
  const command = panel.getByTestId('step-train-command').getByTestId('command')
  await expect(command).toHaveText('tt robotics demo train ds_8k2m --steps 20000 --seeds 3')
  const steps = panel.getByRole('spinbutton').first()
  await steps.fill('5000')
  await steps.press('Enter') // Enter in a field never runs the step
  await expect(panel).toHaveAttribute('data-status', 'idle')
  // the backend renders the edited command (POST /api/pipeline/preview, DECISIONS 25)
  await expect(command).toHaveText('tt robotics demo train ds_8k2m --steps 5000 --seeds 3')
  await panel.getByText('DAgger', { exact: true }).click()
  await expect(command).toHaveText('tt robotics demo train ds_8k2m --steps 5000 --seeds 3 --dagger')
  await expect(panel.getByTestId('step-train-command')).toContainText('With your settings')
  await page.getByTestId('step-train-run').click()
  await expect(panel).toHaveAttribute('data-status', 'queued')
  await expect(panel.getByRole('spinbutton').first()).toBeDisabled()
  await expect(panel.getByTestId('step-train-params')).toContainText('Locked while queued')
  await expect(panel.getByRole('status').first()).toHaveText(/Train a policy: queued/)
  await page.getByTestId('step-train-cancel').click()
  await expect(panel).toHaveAttribute('data-status', 'idle')
})

test('the step title toggles the body', async ({ page }) => {
  const toggle = page.getByTestId('step-task-toggle')
  await toggle.click()
  await expect(toggle).toHaveAttribute('aria-expanded', 'true')
  await page.getByTestId('step-task-show-log').click()
  await expect(page.getByTestId('step-task').getByTestId('log-viewer')).toBeVisible()
  await toggle.press('Enter')
  await expect(toggle).toHaveAttribute('aria-expanded', 'false')
})

test('copy uses the Clipboard API where it can', async ({ page, context }) => {
  await context.grantPermissions(['clipboard-read', 'clipboard-write'])
  const block = page.getByTestId('demo-command')
  await block.getByTestId('command-copy').click()
  await expect(block.getByRole('status')).toHaveText('Command copied')
  expect(await page.evaluate(() => navigator.clipboard.readText())).toBe(
    "tt robotics demo skill ingest ~/videos/checking-candle-jars.mp4 --title 'Check candle jars' --expert 'Maria Chen' --consent",
  )
})

test('copy falls back on plain HTTP, where there is no Clipboard API', async ({ page }) => {
  // what http://<box-ip>:8710 looks like to the page: not a secure context, no navigator.clipboard
  await page.addInitScript(() => {
    Object.defineProperty(window, 'isSecureContext', { value: false })
    Object.defineProperty(navigator, 'clipboard', { value: undefined })
    const w = window as unknown as { __copied: string[] }
    w.__copied = []
    document.execCommand = (cmd: string) => {
      const ta = document.activeElement as HTMLTextAreaElement | null
      if (cmd === 'copy' && ta?.tagName === 'TEXTAREA') w.__copied.push(ta.value.slice(ta.selectionStart, ta.selectionEnd))
      return cmd === 'copy'
    }
  })
  await page.goto('/_primitives')
  const block = page.getByTestId('step-train-command')
  await block.getByTestId('command-copy').click()
  await expect(block.getByRole('status')).toHaveText('Train a policy command copied')
  expect(await page.evaluate(() => (window as unknown as { __copied: string[] }).__copied)).toEqual(['tt robotics demo train ds_8k2m --steps 20000 --seeds 3'])
})

test('when nothing can copy, the command is selected and a toast says so', async ({ page }) => {
  await page.addInitScript(() => {
    Object.defineProperty(window, 'isSecureContext', { value: false })
    Object.defineProperty(navigator, 'clipboard', { value: undefined })
    document.execCommand = () => false
  })
  await page.goto('/_primitives')
  await page.getByTestId('demo-command').getByTestId('command-copy').click()
  // (Vesper toasts repeat their text in a hidden live region)
  await expect(page.getByText("Couldn't copy. The command is selected: press Ctrl+C.").filter({ visible: true })).toBeVisible()
  expect(await page.evaluate(() => window.getSelection()?.toString())).toContain('tt robotics demo skill ingest')
})

test('the full log follows new lines, stops when scrolled up, and jumps back', async ({ page }) => {
  await page.getByTestId('step-dataset').getByTestId('log-full').click()
  const modal = page.getByTestId('job-log-modal')
  await expect(modal).toBeVisible()
  const viewer = modal.getByTestId('log-viewer')
  const atBottom = () => viewer.evaluate((el) => el.scrollHeight - el.scrollTop - el.clientHeight <= 32)
  // following while lines stream in
  await expect.poll(async () => viewer.locator('tr').count()).toBeGreaterThan(80)
  await expect.poll(atBottom).toBe(true)
  // scroll up: following stops and the jump button appears
  await viewer.evaluate((el) => el.scrollTo({ top: 0 }))
  await expect(modal.getByTestId('log-jump')).toBeVisible()
  const top = await viewer.evaluate((el) => el.scrollTop)
  await page.waitForTimeout(800) // more lines arrive
  expect(await viewer.evaluate((el) => el.scrollTop)).toBe(top)
  // jump back: following again
  await modal.getByTestId('log-jump').click()
  await expect(modal.getByTestId('log-jump')).toBeHidden()
  await expect.poll(atBottom).toBe(true)
  // the level filter
  await modal.getByRole('button', { name: 'ERROR' }).click()
  await expect(viewer).toContainText('Waiting for output')
  await page.keyboard.press('Escape')
  await expect(modal).toBeHidden()
})

for (const theme of ['light', 'dark'] as const) {
  test(`the gallery has no axe violations (${theme})`, async ({ page }) => {
    await page.addInitScript((t) => localStorage.setItem('tt-robotics-theme', t), theme)
    await page.goto('/_primitives')
    await expect(page.getByTestId('page-primitives')).toBeVisible()
    const results = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']).analyze()
    expect(results.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(' ')).join(', ')}`)).toEqual([])
  })
}

/** Every command on the page shows all of its text and none of it sits under its copy button. */
async function expectCommandsWhole(page: import('@playwright/test').Page) {
  const problems = await page.evaluate(() => {
    const out: string[] = []
    for (const code of Array.from(document.querySelectorAll('[data-testid="command"]')) as HTMLElement[]) {
      if (!code.offsetParent) continue // hidden (a folded panel)
      if (code.scrollWidth > code.clientWidth + 1) out.push(`overflows: ${code.textContent}`)
      const button = code.parentElement?.querySelector('[data-testid="command-copy"]') as HTMLElement | null | undefined
      if (button) {
        const a = code.getBoundingClientRect()
        const b = button.getBoundingClientRect()
        if (a.right > b.left && a.left < b.right && a.bottom > b.top && a.top < b.bottom) out.push(`under the copy button: ${code.textContent}`)
      }
    }
    return out
  })
  expect(problems).toEqual([])
}

test('a command is always whole on screen, also on a phone (Done means 5)', async ({ page }) => {
  await expectCommandsWhole(page)
  // a long one wraps at spaces instead of hiding its end
  const long = page.getByTestId('demo-command').getByTestId('command')
  expect((await long.boundingBox())!.height).toBeGreaterThan(20)
  await page.setViewportSize({ width: 390, height: 844 })
  await expectCommandsWhole(page)
  // no line starts inside a word: every line break falls between words (no "--device-" / "id")
  const words = await long.evaluate((el) => {
    const out: { text: string; top: number }[] = []
    for (const span of Array.from(el.querySelectorAll('span'))) {
      const rects = span.getClientRects()
      if (rects.length > 1) out.push({ text: span.textContent ?? '', top: -1 })
    }
    return out
  })
  expect(words).toEqual([])
  // selecting the wrapped text by hand still gives the one command
  const selected = await long.evaluate((el) => {
    const r = document.createRange()
    r.selectNodeContents(el)
    const sel = window.getSelection()!
    sel.removeAllRanges()
    sel.addRange(r)
    return sel.toString()
  })
  expect(selected).toBe("tt robotics demo skill ingest ~/videos/checking-candle-jars.mp4 --title 'Check candle jars' --expert 'Maria Chen' --consent")
  await page.goto('/box')
  await expect(page.getByTestId('serve-steps').locator('section[data-status]').first()).toBeVisible()
  await expectCommandsWhole(page)
})
