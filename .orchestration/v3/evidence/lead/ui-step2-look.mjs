import { chromium } from '/home/jashan/tacit-wt/v3-ui/web/node_modules/playwright/index.mjs';
const B = 'http://127.0.0.1:8795', out = '/tmp/lead-ui2';
const browser = await chromium.launch();
const fill = async (page, id, v) => { const el = page.getByTestId(id); const inp = (await el.evaluate(e => e.tagName)) === 'INPUT' ? el : el.locator('input'); await inp.fill(v); };
for (const scheme of ['light', 'dark']) {
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 }, colorScheme: scheme });
  const errors = [], failed = [];
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text().slice(0, 160)); });
  page.on('pageerror', e => errors.push('PAGEERROR ' + String(e).slice(0, 160)));
  page.on('response', r => { if (r.url().includes('/api/') && r.status() >= 400) failed.push(`${r.status()} ${r.url().replace(B, '')}`); });
  for (const path of ['/', '/train', '/datasets', '/models/xvla-base-p150']) {
    await page.goto(B + path, { waitUntil: 'networkidle' }); await page.waitForTimeout(2000);
    await page.screenshot({ path: `${out}/${scheme}${path.replace(/\//g, '_') || '_home'}.png`, fullPage: true });
    const t = (await page.locator('main').innerText()).replace(/\s+/g, ' ');
    console.log(`${scheme} ${path} | h1: ${await page.locator('h1').first().innerText().catch(() => '-')} | ${t.slice(0, 260)}`);
  }
  if (scheme === 'light') {
    await page.goto(B + '/datasets', { waitUntil: 'networkidle' });
    await fill(page, 'validate-path', '/tmp/claude-1002/hub/droid_sample');
    await page.getByTestId('validate-on-disk').check();
    await fill(page, 'validate-spec', '/home/jashan/tacit-wt/v3-ui/tests/fixtures/policy/GR00T-N1.7-3B-p150');
    await page.getByTestId('validate-run').click();
    await page.waitForTimeout(12000);
    await page.screenshot({ path: `${out}/light_datasets_validate.png`, fullPage: true });
    const t = (await page.locator('main').innerText()).replace(/\s+/g, ' ');
    const i = t.indexOf('Validate'); console.log('validate result:', t.slice(i, i + 900));
  }
  console.log(scheme, '| api>=400:', failed.join(', ') || 'none', '| console errors:', errors.length, errors.slice(0, 3).join(' || '));
  await page.close();
}
await browser.close();
