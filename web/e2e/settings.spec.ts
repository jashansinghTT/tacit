// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import AxeBuilder from '@axe-core/playwright'
import type { Page } from '@playwright/test'
import { test, expect, REAL } from './fixtures'

// The Settings modal (design brief 9, checklist 12): General, Box, Data, About, against the mock backend.
test.skip(REAL, 'mock data: the seeded box and paths')

async function openSettings(page: Page, theme: 'light' | 'dark' = 'light') {
  await page.addInitScript((t) => {
    if (sessionStorage.getItem('e2e.seeded')) return
    sessionStorage.setItem('e2e.seeded', '1')
    localStorage.setItem('tt-robotics-theme', t)
    localStorage.removeItem('tt-robotics.lang')
  }, theme)
  await page.goto('/lessons')
  await page.getByRole('button', { name: 'Settings' }).click()
  const dialog = page.getByRole('dialog', { name: 'Settings' })
  await expect(dialog).toBeVisible()
  return dialog
}

test('General: the lesson language is remembered and lessons open in it', async ({ page }) => {
  const dialog = await openSettings(page)
  await expect(dialog.getByRole('tab', { name: 'General' })).toHaveAttribute('aria-selected', 'true')
  await dialog.getByTestId('settings-lang').click()
  await page.getByRole('option', { name: 'Español' }).click()
  await expect(dialog.getByTestId('settings-lang')).toContainText('Español')
  await page.keyboard.press('Escape')
  await page.reload()
  await page.goto('/lessons/sk_sort')
  await expect(page.getByTestId('lesson-lang')).toContainText('Español')
  // The player's own switch is the same setting.
  await page.getByTestId('lesson-lang').click()
  await page.getByRole('option', { name: 'English' }).click()
  expect(await page.evaluate(() => localStorage.getItem('tt-robotics.lang'))).toBe('en')
})

test('Box: where the app answers, each group on its chip and ports, and the backend command', async ({ page }) => {
  const dialog = await openSettings(page)
  await dialog.getByRole('tab', { name: 'Box' }).click()
  await expect(dialog.getByTestId('settings-url').locator('input')).toHaveValue(new URL(page.url()).origin)
  await expect(dialog.getByTestId('settings-home').locator('input')).toHaveValue('/home/tt-robotics/.tt-robotics')
  await expect(dialog.getByTestId('settings-version')).toContainText('TT-Robotics 2.0.0b1 · recipe default')
  await expect(dialog.getByTestId('settings-endpoint-0')).toContainText('Vision')
  await expect(dialog.getByTestId('settings-endpoint-0')).toContainText('21000, 21001, 21002, 21003')
  await expect(dialog.getByTestId('settings-endpoint-2')).toContainText('chip 2')
  await expect(dialog.getByTestId('settings-ps').getByTestId('command')).toHaveText('tt model ps')
})

test('Data: the data directory, where exports go, and the consent text New skill asks for', async ({ page }) => {
  const dialog = await openSettings(page)
  await dialog.getByRole('tab', { name: 'Data' }).click()
  await expect(dialog.getByTestId('settings-data').locator('input')).toHaveValue('/home/tt-robotics/.tt-robotics/data')
  await expect(dialog).toContainText('skills/<skill>/robot/exports/')
  const consent = (await dialog.getByTestId('settings-consent').textContent())?.trim()
  await page.keyboard.press('Escape')
  await page.goto('/new')
  await expect(page.getByTestId('new-consent')).toContainText(consent!)
})

test('About credits the sample footage, links the third-party notices, and the version keeps its case', async ({ page }) => {
  await page.goto('/lessons')
  // The footer button uppercases its label; the version stays as the backend reports it.
  const footerVersion = page.getByTestId('footer-version').locator('span.normal-case')
  await expect(footerVersion).toHaveText('2.0.0b1')
  expect(await footerVersion.evaluate((el) => getComputedStyle(el).textTransform)).toBe('none')
  await page.getByTestId('footer-version').click()
  const dialog = page.getByRole('dialog', { name: 'Settings' })
  const credits = dialog.getByTestId('settings-sample-credits')
  await expect(credits.locator('li')).toHaveCount(2)
  await expect(credits).toContainText('Kitting an M6 bracket set')
  await expect(credits).toContainText('Video: TT-Robotics mock renderer')
  const notices = dialog.getByTestId('settings-notices')
  await expect(notices).toHaveAttribute('href', '/notices.txt')
  const res = await page.request.get('/notices.txt')
  expect(res.status()).toBe(200)
  expect(await res.text()).toContain('Third-party notices')
})

test('the dialog keeps one height across its tabs', async ({ page }) => {
  const dialog = await openSettings(page)
  const heights: number[] = []
  for (const tab of ['General', 'Box', 'Data', 'About']) {
    await dialog.getByRole('tab', { name: tab }).click()
    await expect(dialog.getByRole('tab', { name: tab })).toHaveAttribute('aria-selected', 'true')
    await page.waitForTimeout(300)
    heights.push(Math.round((await page.getByTestId('settings-modal').boundingBox())!.height))
  }
  expect(new Set(heights).size, `heights ${heights.join(', ')}`).toBe(1)
})

test('About opens from the footer; the tab is kept while the dialog is open', async ({ page }) => {
  await page.goto('/lessons')
  await page.getByTestId('footer-version').click()
  const dialog = page.getByRole('dialog', { name: 'Settings' })
  await expect(dialog.getByRole('tab', { name: 'About' })).toHaveAttribute('aria-selected', 'true')
  await expect(dialog).toContainText('Chips are numbered from 0')
  await dialog.getByRole('tab', { name: 'Data' }).click()
  await expect(dialog.getByRole('tab', { name: 'Data' })).toHaveAttribute('aria-selected', 'true')
})

for (const theme of ['light', 'dark'] as const) {
  test(`every tab has no axe violations (${theme})`, async ({ page }) => {
    const dialog = await openSettings(page, theme)
    for (const tab of ['General', 'Box', 'Data', 'About']) {
      await dialog.getByRole('tab', { name: tab }).click()
      await expect(dialog.getByRole('tab', { name: tab })).toHaveAttribute('aria-selected', 'true')
      await page.waitForTimeout(400)
      const results = await new AxeBuilder({ page }).include('[data-testid="settings-modal"]').withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']).analyze()
      expect(results.violations.map((v) => `${tab} ${v.id}: ${v.nodes.map((n) => n.target.join(' ')).join(', ')}`)).toEqual([])
    }
  })
}
