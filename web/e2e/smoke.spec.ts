// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { test, expect, REAL } from './fixtures'

// The shell (design brief 6): sidebar, header, footer, theme, redirects, drawer. No console errors.

test('the sidebar reaches every page and marks the current one', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByTestId('page-models')).toBeVisible()
  await expect(page.getByTestId('page-title')).toHaveText('Models')
  const pages: [string, string, string][] = [
    ['nav-train', 'page-train', 'Train'],
    ['nav-datasets', 'page-datasets', 'Datasets'],
    ['nav-skills', 'page-skills', 'Skills'],
    ['nav-new', 'page-studio', 'New skill'],
    ['nav-lessons', 'page-learn', 'Lessons'],
    ['nav-runs', 'page-runs', 'Runs'],
    ['nav-box', 'page-box', 'Box'],
    ['nav-models', 'page-models', 'Models'],
  ]
  for (const [nav, testId, title] of pages) {
    await page.getByTestId(nav).click()
    await expect(page.getByTestId(testId)).toBeVisible()
    await expect(page.getByTestId('page-title')).toHaveText(title)
    await expect(page).toHaveTitle(`${title} · TT-Robotics`)
  }
  await expect(page.getByTestId('nav-models')).toHaveAttribute('aria-current', 'page')
  await expect(page.getByTestId('nav-box')).not.toHaveAttribute('aria-current', 'page')
  // the sidebar names its two parts: the product and the reference app
  await expect(page.getByRole('group', { name: 'Robotics' })).toContainText('Models')
  await expect(page.getByRole('group', { name: 'Robotics' })).toContainText('Train')
  await expect(page.getByRole('group', { name: 'Robotics' })).toContainText('Datasets')
  await expect(page.getByRole('group', { name: 'Reference app' })).toContainText('Skills')
})

test('the skip link is the first stop and lands on the page', async ({ page }) => {
  await page.goto('/runs')
  await page.keyboard.press('Tab')
  const skip = page.getByRole('link', { name: 'Skip to content' })
  await expect(skip).toBeFocused()
  await skip.press('Enter')
  await expect(page.locator('main#main')).toBeFocused()
})

test('recent skills sit in the sidebar of the reference app and open the skill', async ({ page }) => {
  test.skip(REAL, 'mock data')
  // the Robotics section keeps its sidebar to the product
  await page.goto('/')
  await expect(page.getByTestId('page-models')).toBeVisible()
  await expect(page.getByTestId('sidebar-recent')).toHaveCount(0)
  await page.goto('/skills')
  const recent = page.getByTestId('recent-sk_sort')
  await expect(recent).toBeVisible()
  await recent.click()
  await expect(page.getByTestId('page-skill')).toBeVisible()
  await expect(page.getByTestId('recent-sk_sort')).toHaveAttribute('aria-current', 'page')
})

test('the box menu counts the models and lists each group with its chip', async ({ page }) => {
  await page.goto('/runs')
  const menu = page.getByTestId('box-menu')
  await expect(menu).toContainText(/\d\/\d models/i)
  await menu.click()
  await expect(page.getByRole('menuitem', { name: /Vision · chip 0/ })).toBeVisible()
  await expect(page.getByRole('menuitem', { name: /GR00T · chip 3/ })).toBeVisible()
  await page.getByRole('menuitem', { name: 'Open Box' }).click()
  await expect(page.getByTestId('page-box')).toBeVisible()
})

test('the footer shows the hardware and the box figures', async ({ page }) => {
  test.skip(REAL, 'mock data')
  await page.goto('/runs')
  await expect(page.getByTestId('footer-hardware')).toHaveText('P300C×2')
  await expect(page.getByTestId('footer-stats')).toContainText('9/9')
  await expect(page.getByTestId('footer-stats')).toContainText('CPU4.7%')
  await page.getByTestId('footer-version').click()
  await expect(page.getByRole('dialog', { name: 'Settings' })).toBeVisible()
  await expect(page.getByRole('tab', { name: 'About' })).toHaveAttribute('aria-selected', 'true')
  await expect(page.getByRole('dialog')).toContainText('Chips are numbered from 0')
  await page.keyboard.press('Escape')
  await expect(page.getByRole('dialog')).toBeHidden()
})

test('the theme switcher sets and remembers the theme', async ({ page }) => {
  await page.goto('/runs')
  const root = page.locator('html')
  await page.getByTestId('theme-switcher').getByRole('button', { name: /dark/i }).click()
  await expect(root).toHaveAttribute('data-vesper-theme', 'dark')
  expect(await page.evaluate(() => localStorage.getItem('tt-robotics-theme'))).toBe('dark')
  await page.reload()
  await expect(root).toHaveAttribute('data-vesper-theme', 'dark')
  await page.getByTestId('theme-switcher').getByRole('button', { name: /light/i }).click()
  await expect(root).toHaveAttribute('data-vesper-theme', 'light')
})

test('the sidebar collapses to a rail and stays collapsed', async ({ page }) => {
  await page.goto('/lessons')
  const sidebar = page.getByTestId('sidebar')
  await expect(page.getByTestId('sidebar-recent')).toBeVisible()
  await page.getByTestId('sidebar-toggle').click()
  await expect(sidebar).toHaveAttribute('data-collapsed', 'true')
  // the recent list leaves the DOM rather than turning transparent, so focus never lands on it
  await expect(page.getByTestId('sidebar-recent')).toHaveCount(0)
  await expect(page.getByTestId('nav-box')).toHaveAttribute('aria-label', 'Box')
  await page.reload()
  await expect(sidebar).toHaveAttribute('data-collapsed', 'true')
  await page.getByTestId('sidebar-toggle').click()
  await expect(sidebar).not.toHaveAttribute('data-collapsed', 'true')
})

test('below 1024px the sidebar is a drawer', async ({ page }) => {
  await page.setViewportSize({ width: 800, height: 900 })
  await page.goto('/runs')
  await expect(page.getByTestId('sidebar')).toBeHidden()
  await page.getByTestId('drawer-open').click()
  const drawer = page.getByRole('dialog', { name: 'TT-Robotics' })
  await expect(drawer).toBeVisible()
  // after its 0.2s fade the panel is opaque over a scrim: nothing behind it reads through
  const panel = drawer.locator('.vesper-sheet-content')
  await expect.poll(() => panel.evaluate((el) => getComputedStyle(el).opacity)).toBe('1')
  expect(await panel.evaluate((el) => getComputedStyle(el).backgroundColor)).toMatch(/^rgb\(/)
  await drawer.getByTestId('nav-box').click()
  await expect(page.getByTestId('page-box')).toBeVisible()
  await expect(drawer).toBeHidden()
})

test('old links redirect to their new homes', async ({ page }) => {
  const cases: [string, RegExp][] = [
    ['/studio?source=sample', /\/new\?source=sample$/],
    ['/models', /\/$/],
    ['/learn', /\/lessons$/],
    ['/learn/sk_sort', /\/lessons\/sk_sort$/],
    ['/team', /\/lessons\?tab=progress$/],
    ['/robot', /\/skills$/],
    ['/robot/sk_sort', /\/skills\/sk_sort#step-train$/],
    ['/robot/sk_sort?mode=replay', /\/skills\/sk_sort#step-task$/],
    ['/exchange', /\/skills$/],
    ['/exchange/lst_harness', /\/skills$/],
    ['/library', /\/skills$/],
    ['/earnings', /\/skills$/],
    ['/home', /\/$/],
  ]
  for (const [from, to] of cases) {
    await page.goto(from)
    await expect(page, `${from} redirects`).toHaveURL(to)
  }
})

test('unknown routes show the not-found page inside the shell', async ({ page }) => {
  await page.goto('/no-such-page')
  await expect(page.getByTestId('page-notfound')).toContainText('Page not found')
  await expect(page.getByTestId('page-title')).toHaveText('Page not found')
  await page.getByRole('link', { name: 'Go to Models' }).click()
  await expect(page.getByTestId('page-models')).toBeVisible()
})

test('on a phone the header keeps its title; the theme switcher moves into the drawer', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('/runs')
  const title = page.getByTestId('page-title')
  await expect(title).toHaveText('Runs')
  // the whole word fits, not one letter
  expect(await title.evaluate((el) => el.scrollWidth <= el.clientWidth)).toBe(true)
  await expect(page.getByTestId('theme-switcher')).toBeHidden()
  // the box menu shows its dot; its name still says the count
  await expect(page.getByTestId('box-menu')).toHaveAccessibleName(/9\/9 models/)
  await page.getByTestId('drawer-open').click()
  const drawer = page.getByRole('dialog', { name: 'TT-Robotics' })
  await drawer.getByTestId('drawer-theme-switcher').getByRole('button', { name: /dark/i }).click()
  await expect(page.locator('html')).toHaveAttribute('data-vesper-theme', 'dark')
})

test('the footer names the v2 app (CONTRACT 1)', async ({ page }) => {
  test.skip(REAL, 'mock data')
  await page.goto('/runs')
  await expect(page.getByTestId('footer-version')).toHaveText('TT-Robotics 2.0.0b1')
})

// design brief 12.16: three.js loads only on routes and actions that need 3D
test('three.js loads only when a 3D view opens', async ({ page }) => {
  const three: string[] = []
  // the dev server serves it as pre-bundled deps, the build as its own chunk
  page.on('request', (r) => {
    if (/\.vite\/deps\/(three|@react-three)|\/assets\/three-/.test(r.url())) three.push(r.url())
  })
  for (const [path, testId] of [
    ['/', 'page-models'],
    ['/skills', 'page-skills'],
    ['/new', 'page-studio'],
    ['/runs', 'page-runs'],
    ['/box', 'page-box'],
    ['/skills/sk_sort', 'skill-pipeline'],
  ]) {
    await page.goto(path)
    await expect(page.getByTestId(testId)).toBeVisible()
    await page.waitForTimeout(800)
  }
  expect(three, 'three.js requested before any 3D view').toEqual([])
  await page.getByTestId('step-skill-toggle').click()
  await page.getByTestId('show-rebuild').click()
  await expect(page.getByTestId('cloud-viewer')).toBeVisible()
  expect(three.length).toBeGreaterThan(0)
})
