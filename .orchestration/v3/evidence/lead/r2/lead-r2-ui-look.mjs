import { chromium } from '/home/jashan/tacit-wt/v3-ui/web/node_modules/playwright/index.mjs';
const B = 'http://127.0.0.1:8797', out = '/tmp/lead-r2-ui-shots';
const browser = await chromium.launch();
for (const scheme of ['light', 'dark']) {
  const page = await browser.newPage({ viewport: { width: 1440, height: 1100 }, colorScheme: scheme });
  const errors = [], posts = [];
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text().slice(0, 160)); });
  page.on('pageerror', e => errors.push('PAGEERROR ' + String(e).slice(0, 160)));
  page.on('request', r => { if (r.method() !== 'GET') posts.push(r.method() + ' ' + r.url()); });
  await page.goto(B + '/models', { waitUntil: 'networkidle' });
  await page.waitForTimeout(2500);
  await page.screenshot({ path: `${out}/models-${scheme}.png`, fullPage: true });
  const body = (await page.locator('main').innerText()).replace(/\s+/g, ' ');
  const m = body.match(/Every chip is in use[^.]*\.[^]{0,200}/);
  console.log(scheme, '| no-free-chip line:', m ? m[0].slice(0, 220) : 'NOT FOUND', '| New here panel:', /New here/.test(body));
  await page.getByTestId('serve-changh95/GR00T-N1.6-3B-p150').click();
  const dlg = page.getByTestId('serve-dialog');
  await dlg.waitFor();
  await page.waitForTimeout(4000);
  await page.screenshot({ path: `${out}/serve-refused-${scheme}.png` });
  const dtext = (await dlg.innerText()).replace(/\s+/g, ' ');
  const serveBtn = dlg.getByTestId('serve-start');
  console.log('  dialog:', dtext.slice(0, 520));
  console.log('  Serve disabled:', await serveBtn.isDisabled().catch(() => 'n/a'));
  await page.keyboard.press('Escape');
  console.log('  console errors:', errors.length, errors.slice(0, 3).join(' || '), '| non-GET requests:', posts.length, posts.join(', '));
  await page.close();
}
await browser.close();
