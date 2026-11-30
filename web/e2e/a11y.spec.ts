import AxeBuilder from '@axe-core/playwright'
import { test, expect } from './fixtures'

// axe (WCAG 2.2 AA) on every rebuilt route, light and dark (checklist 14). v1 legacy pages join as they
// are rebuilt; Box and the primitives gallery have their own runs in box.spec and primitives.spec.
const ROUTES: [string, string][] = [
  ['/', 'page-skills'],
  ['/new', 'page-studio'],
  ['/new?source=sample', 'sample-list'],
  ['/runs', 'page-runs'],
  ['/no-such-page', 'page-notfound'],
]

for (const theme of ['light', 'dark'] as const) {
  for (const [path, testId] of ROUTES) {
    test(`${path} has no axe violations (${theme})`, async ({ page }) => {
      await page.addInitScript((t) => localStorage.setItem('tacit-theme', t), theme)
      await page.goto(path)
      await expect(page.getByTestId(testId)).toBeVisible()
      await page.waitForTimeout(500)
      const results = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']).analyze()
      expect(results.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(' ')).join(', ')}`)).toEqual([])
    })
  }
}
