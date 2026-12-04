// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { REDIRECTS, ROUTES, axe, expect, noHorizontalOverflow, resolvePath, saveJson, shot, test } from './lib'

/**
 * Done 5, the shell: the seven routes in light and dark (one project each), axe-clean, no console errors,
 * no foreign requests, landmarks and one header <h1>, no horizontal scroll at 1440, 1024 and 390, and the
 * redirects that keep old links working. Screenshots of every route and width go to the evidence folder.
 */
for (const route of ROUTES) {
  test(`route ${route.path}: landmarks, title, axe, no overflow`, async ({ page }, info) => {
    const path = await resolvePath(page, route.path)
    test.skip(!path, `no ${route.path.slice(1)} to open on this stack`)
    const name = route.path === '/' ? 'skills' : route.path.replace(/^[/:]/, '').replace(/\//g, '-')
    const bestPractice: Record<string, unknown> = {}
    for (const width of [1440, 1024, 390]) {
      await page.setViewportSize({ width, height: width === 390 ? 844 : 900 })
      await page.goto(path!)
      await page.waitForLoadState('networkidle')
      await shot(page, info, name) // evidence first, so a failing check still leaves the picture
      // soft: one run reports every problem on the route
      await expect.soft(page.locator('main#main')).toBeVisible()
      await expect.soft(page.locator('header h1'), 'the page title lives in the header (brief 4)').toHaveCount(1)
      if (route.title) await expect.soft(page.locator('header h1')).toContainText(route.title)
      else await expect.soft(page.locator('header h1')).not.toBeEmpty()
      await expect.soft(page.locator('main h1'), 'no in-page h1 under the header title').toHaveCount(0, { timeout: 1000 })
      await expect.soft(page.locator('footer')).toHaveCount(1)
      if (width >= 1024) {
        await expect.soft(page.getByRole('navigation', { name: 'Main' })).toBeVisible()
      } else {
        await expect.soft(page.getByRole('button', { name: /menu|sidebar|navigation/i }).first(), 'below 1024 the sidebar is a drawer behind a menu button').toBeVisible()
      }
      await noHorizontalOverflow(page, `${path} at ${width}`)
      if (width === 1440) bestPractice[name] = await axe(page, info, name)
    }
    saveJson(info, `best-practice-${name}`, bestPractice)
  })
}

test('skip link is the first focusable element and lands on main', async ({ page }) => {
  await page.goto('/')
  await page.keyboard.press('Tab')
  const first = page.locator(':focus')
  await expect(first).toHaveText(/skip to (main )?content/i)
  await page.keyboard.press('Enter')
  await expect.poll(() => page.evaluate(() => location.hash || document.activeElement?.id)).toMatch(/main/)
})

test('sidebar: New skill on top, workspace links with aria-current, Settings at the bottom', async ({ page }) => {
  await page.goto('/runs')
  const nav = page.getByRole('navigation', { name: 'Main' })
  // a status dot inside a link adds its label to the link's name ("A run failed: open it in Runs Runs")
  const link = (label: string) => nav.getByRole('link', { name: new RegExp(`(^|\\s)${label}$`) })
  for (const label of ['Skills', 'Lessons', 'Runs', 'Box']) {
    await expect(link(label)).toBeVisible()
  }
  await expect(link('Runs')).toHaveAttribute('aria-current', 'page')
  await expect(link('Skills')).not.toHaveAttribute('aria-current', 'page')
  await expect(nav.getByRole('link', { name: /new skill/i }).or(nav.getByRole('button', { name: /new skill/i })).first()).toBeVisible()
  await expect(nav.getByRole('button', { name: /settings/i })).toBeVisible()
  const cut = ['Exchange', 'Library', 'Earnings', 'Team', 'Robot Lab', 'Show me']
  for (const label of cut) await expect(page.getByRole('link', { name: label, exact: true }), `${label} is cut (DECISIONS 9)`).toHaveCount(0)
})

test('sidebar collapses, is persisted, and hides the recents from the DOM', async ({ page }) => {
  await page.goto('/')
  const nav = page.getByRole('navigation', { name: 'Main' })
  const toggle = nav.getByRole('button', { name: /collapse sidebar|expand sidebar/i })
  await expect(toggle).toBeVisible()
  const wide = (await nav.boundingBox())!.width
  await toggle.click()
  await expect.poll(async () => (await nav.boundingBox())!.width).toBeLessThan(wide)
  await page.reload()
  await expect.poll(async () => (await nav.boundingBox())!.width, 'collapsed state survives a reload').toBeLessThan(wide)
  await expect(nav.getByText(/^(today|previous 7 days|older)$/i), 'recents are removed when collapsed').toHaveCount(0)
  await nav.getByRole('button', { name: /expand sidebar|collapse sidebar/i }).click()
  await expect.poll(async () => (await nav.boundingBox())!.width).toBeGreaterThanOrEqual(wide - 1)
})

test('Settings is a modal with General, Box, Data and About; Escape closes it', async ({ page }, info) => {
  await page.goto('/')
  const opener = page.getByRole('navigation', { name: 'Main' }).getByRole('button', { name: /settings/i })
  await opener.click()
  const dialog = page.getByRole('dialog', { name: /settings/i })
  await expect(dialog).toBeVisible()
  for (const tab of ['General', 'Box', 'Data', 'About']) await expect(dialog.getByRole('tab', { name: tab })).toBeVisible()
  await shot(page, info, 'settings')
  await axe(page, info, 'settings')
  await page.keyboard.press('Escape')
  await expect(dialog).toBeHidden()
  await expect(opener, 'focus returns to the opener').toBeFocused()
})

for (const [from, to] of REDIRECTS) {
  test(`redirect ${from}`, async ({ page }) => {
    await page.goto(from)
    await expect(page).toHaveURL(to)
  })
}

test('an unknown route shows Page not found with a way back', async ({ page }) => {
  await page.goto('/no-such-page-qa')
  await expect(page.getByText(/page not found/i)).toBeVisible()
  await expect(page.getByRole('link', { name: /go to skills/i }).or(page.getByRole('button', { name: /go to skills/i })).first()).toBeVisible()
})

test('shell states for the review: drawer, box menu, Settings, collapsed rail', async ({ page }, info) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('/runs')
  await page.getByRole('button', { name: /menu|sidebar|navigation/i }).first().click()
  const drawer = page.getByRole('dialog').first()
  await expect(drawer).toBeVisible()
  await expect(drawer.getByRole('navigation', { name: 'Main' })).toBeVisible()
  await shot(page, info, 'state-drawer')
  await axe(page, info, 'drawer')
  await page.keyboard.press('Escape')
  await expect(drawer).toBeHidden()

  await page.setViewportSize({ width: 1440, height: 900 })
  await page.goto('/runs')
  const boxMenu = page.locator('header').first().getByRole('button', { name: /models|box/i }).first()
  await boxMenu.click()
  await expect(page.getByRole('menu')).toBeVisible()
  await shot(page, info, 'state-box-menu')
  await page.keyboard.press('Escape')

  await page.getByRole('navigation', { name: 'Main' }).getByRole('button', { name: /settings/i }).click()
  const settings = page.getByRole('dialog', { name: /settings/i })
  await expect(settings).toBeVisible()
  await shot(page, info, 'state-settings-general')
  await settings.getByRole('tab', { name: 'About' }).click()
  await shot(page, info, 'state-settings-about')
  await axe(page, info, 'settings')
  await page.keyboard.press('Escape')

  await page.getByRole('navigation', { name: 'Main' }).getByRole('button', { name: /collapse sidebar/i }).click()
  await shot(page, info, 'state-collapsed')
})
