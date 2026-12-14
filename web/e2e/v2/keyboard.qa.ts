// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import type { Locator, Page } from '@playwright/test'
import { COPY, expect, resolvePath, saveJson, test } from './lib'

/**
 * The keyboard-only walk of design brief 11: New skill → Pipeline → expand a step → Copy → Log, with a
 * visible focus indicator on every stop.
 */
async function tabTo(page: Page, target: Locator, max = 60): Promise<string[]> {
  await expect(target, 'the element this walk tabs to is on the page').toBeAttached()
  const path: string[] = []
  for (let i = 0; i < max; i++) {
    if (await target.evaluate((el) => el === document.activeElement).catch(() => false)) return path
    await page.keyboard.press('Tab')
    const d = await page.evaluate(() => {
      const el = document.activeElement as HTMLElement | null
      if (!el || el === document.body) return null
      const cs = getComputedStyle(el)
      const visible = (cs.outlineStyle !== 'none' && parseFloat(cs.outlineWidth) > 0) || cs.boxShadow !== 'none'
      return { label: `${el.tagName.toLowerCase()}:${(el.getAttribute('aria-label') ?? el.textContent ?? '').trim().slice(0, 40)}`, visible }
    })
    if (d) {
      path.push(d.label)
      expect(d.visible, `focus is visible on ${d.label}`).toBeTruthy()
    }
  }
  throw new Error(`could not reach the target with Tab in ${max} presses: ${path.join(' → ')}`)
}

test('keyboard only: New skill, then a skill pipeline: expand, copy, log', async ({ page }, info) => {
  const skill = await resolvePath(page, ':skill')
  test.skip(!skill, 'no skill to open')
  await page.goto('/')
  const walk: Record<string, string[]> = {}
  const newSkill = page.getByRole('navigation', { name: 'Main' }).getByRole('link', { name: /new skill/i })
    .or(page.getByRole('navigation', { name: 'Main' }).getByRole('button', { name: /new skill/i })).first()
  walk.newSkill = await tabTo(page, newSkill)
  await page.keyboard.press('Enter')
  await expect(page).toHaveURL(/\/new$/)

  await page.goto(skill!)
  await page.waitForLoadState('networkidle')
  const toggle = page.locator('main section[aria-labelledby] [aria-expanded]').first()
  walk.toggle = await tabTo(page, toggle, 80)
  const before = await toggle.getAttribute('aria-expanded')
  await page.keyboard.press('Enter')
  await expect(toggle).toHaveAttribute('aria-expanded', before === 'true' ? 'false' : 'true')

  const copy = page.getByRole('button', { name: COPY }).first()
  await page.context().grantPermissions(['clipboard-read', 'clipboard-write'])
  walk.copy = await tabTo(page, copy, 80)
  await page.keyboard.press('Enter')
  await expect(page.getByRole('status').filter({ hasText: /command copied/i }).first()).toBeAttached()

  const log = page.getByRole('log').first()
  if (await log.count()) {
    walk.log = await tabTo(page, log, 80)
    await expect(log, 'the log scroll box takes focus so the keyboard can scroll it').toBeFocused()
  }
  saveJson(info, 'keyboard-walk', walk)
})

test('menus and modals: Escape closes and focus returns', async ({ page }) => {
  await page.goto('/')
  const boxMenu = page.locator('header').first().getByRole('button', { name: /models|box offline/i }).first()
  await boxMenu.focus()
  await page.keyboard.press('Enter')
  const menu = page.getByRole('menu')
  await expect(menu).toBeVisible()
  await expect(menu.getByRole('menuitem', { name: /open (box|models)/i })).toBeVisible()   // Robotics pages: the models menu (ui cded7e3)
  await page.keyboard.press('Escape')
  await expect(menu).toBeHidden()
  await expect(boxMenu).toBeFocused()
})
