import { chromium } from '/home/jashan/tacit-wt/v3-ui/web/node_modules/playwright/index.mjs';
const B = 'http://127.0.0.1:8795', out = '/tmp/lead-ui4';
const browser = await chromium.launch();
for (const scheme of ['light', 'dark']) {
  const page = await browser.newPage({ viewport: { width: 1440, height: 1200 }, colorScheme: scheme });
  const errors = [];
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text().slice(0, 160)); });
  page.on('pageerror', e => errors.push('PAGEERROR ' + String(e).slice(0, 160)));
  await page.goto(B + '/models/' + encodeURIComponent('http://127.0.0.1:21095'), { waitUntil: 'networkidle' });
  await page.getByRole('tab', { name: /Sim/ }).click().catch(async () => { await page.getByText('Sim', { exact: true }).first().click(); });
  await page.getByTestId('sim-episodes').fill('1');
  if (scheme === 'dark') await page.getByTestId('sim-task-check').click();
  await page.getByTestId('sim-run').click();
  await page.getByTestId('sim-result').waitFor({ timeout: 90000 });
  await page.waitForTimeout(1500);
  await page.screenshot({ path: `${out}/sim-${scheme}.png`, fullPage: true });
  const cmd = await page.getByTestId('job-view').getByTestId('command').first().innerText().catch(() => '-');
  const r = (await page.getByTestId('sim-result').innerText()).replace(/\s+/g, ' ');
  console.log(scheme, '| command:', cmd, '\n  result:', r.slice(0, 400), '\n  console errors:', errors.length, errors.slice(0, 2).join(' || '));
  await page.close();
}
await browser.close();
