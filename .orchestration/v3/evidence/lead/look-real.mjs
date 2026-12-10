import { chromium } from '/home/jashan/tacit-wt/v3-ui/web/node_modules/playwright/index.mjs';
const out = '/tmp/lead-ui';
const browser = await chromium.launch();
for (const scheme of ['light','dark']) {
  const page = await browser.newPage({ viewport: { width: 1400, height: 1000 }, colorScheme: scheme });
  const errors = []; const failed = [];
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text().slice(0,150)); });
  page.on('response', r => { if (r.url().includes('/api/') && r.status() >= 400) failed.push(`${r.status()} ${r.url().replace('http://127.0.0.1:8740','')}`); });
  await page.goto('http://127.0.0.1:8740/', { waitUntil: 'networkidle' });
  await page.waitForTimeout(2500);
  await page.screenshot({ path: `${out}/real-home-${scheme}.png`, fullPage: true });
  const text = (await page.locator('main').innerText()).replace(/\s+/g,' ');
  console.log(scheme, '| title', await page.title(), '| api>=400:', failed.join(', ') || 'none', '| console errors:', errors.length, errors.slice(0,2).join(' || '));
  if (scheme==='light') {
    for (const k of ['Running','Models','Stacks','Mock data']) console.log('  has', k, text.includes(k));
    const i = text.indexOf('Stacks'); console.log('  stacks text:', text.slice(i, i+220));
    const r = text.indexOf('Running'); console.log('  running text:', text.slice(r, r+300));
  }
  await page.close();
}
await browser.close();
