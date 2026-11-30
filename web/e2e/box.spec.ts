import AxeBuilder from '@axe-core/playwright'
import { test, expect, REAL } from './fixtures'

// The Box page (design brief 9): two cards of chips, every model, and the steps that serve them.

test('the box shows its cards, chips, models and serve steps', async ({ page }) => {
  await page.goto('/box')
  await expect(page.getByTestId('page-box')).toBeVisible()
  await expect(page.getByTestId('page-title')).toHaveText('Box')
  await expect(page.getByTestId('board').locator('section')).toHaveCount(2)
  for (const id of [0, 1, 2, 3]) await expect(page.getByTestId(`device-${id}`)).toBeVisible()
  await expect(page.getByTestId('device-0')).toContainText('chip 0')
  await expect(page.getByTestId('device-0')).toContainText('TEMP')
  await expect(page.getByTestId('models-table').locator('tbody tr')).toHaveCount(9)
  await expect(page.getByTestId('model-HaMeR')).toContainText('chip 0')
  await expect(page.getByTestId('model-gpt-oss-20b')).toContainText('21020')
  // setup, then one serve step per group, each with the backend's exact tt serve command
  const steps = page.getByTestId('serve-steps').locator('section[data-status]')
  await expect(steps).toHaveCount(5)
  if (REAL) {
    // the command shown is the backend's, verbatim (on the mock the API lives in the page)
    const pipeline = (await (await page.request.get('/api/pipeline')).json()) as { command: string }[]
    for (const [i, s] of pipeline.entries()) await expect(steps.nth(i).getByTestId('command').first()).toHaveText(s.command)
  }
  await expect(steps.nth(1).getByTestId('command')).toContainText('tt serve')
  await expect(steps.nth(1).getByTestId('command')).toContainText('--device-id 0')
})

test('a model row tells how to follow its log', async ({ page }) => {
  await page.goto('/box')
  await page.getByRole('button', { name: 'Logs for HaMeR, chip 0' }).click()
  const dialog = page.getByRole('dialog', { name: 'HaMeR logs' })
  await expect(dialog).toBeVisible()
  await expect(dialog.getByTestId('command')).toHaveText(/^tt model logs .+ --follow$/)
  await page.keyboard.press('Escape')
  await expect(dialog).toBeHidden()
})

test('a group that is down is called out everywhere', async ({ page }) => {
  test.skip(REAL, 'mock switch')
  await page.addInitScript(() => localStorage.setItem('tacit.mock.gr00t', 'down'))
  await page.goto('/box')
  await expect(page.getByTestId('box-alert')).toContainText('GR00T on chip 3 is not serving')
  await expect(page.getByTestId('device-3')).toHaveAttribute('data-state', 'down')
  await expect(page.getByTestId('model-GR00T N1.7')).toContainText('Down')
  await expect(page.getByTestId('serve-steps').locator('section[data-status]').nth(4)).toContainText('Down')
  await expect(page.getByTestId('box-menu')).toContainText('8/9 models')
  await expect(page.getByRole('img', { name: 'A model is down' })).toBeVisible()
})

for (const theme of ['light', 'dark'] as const) {
  test(`the box page has no axe violations (${theme})`, async ({ page }) => {
    await page.addInitScript((t) => localStorage.setItem('tacit-theme', t), theme)
    await page.goto('/box')
    await expect(page.getByTestId('models-table')).toBeVisible()
    await expect(page.getByTestId('serve-steps').locator('section[data-status]').first()).toBeVisible()
    const results = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']).analyze()
    expect(results.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(' ')).join(', ')}`)).toEqual([])
  })
}
