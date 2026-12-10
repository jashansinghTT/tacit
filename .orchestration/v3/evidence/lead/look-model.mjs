import { chromium } from '/home/jashan/tacit-wt/v3-ui/web/node_modules/playwright/index.mjs';
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1400, height: 1000 } });
const failed = [];
page.on('response', r => { if (r.url().includes('/api/') && r.status() >= 400) failed.push(`${r.status()} ${r.url().replace('http://127.0.0.1:8740','')}`); });
await page.goto('http://127.0.0.1:8740/models/xvla-base-p150', { waitUntil: 'networkidle' });
await page.waitForTimeout(2000);
await page.screenshot({ path: '/tmp/lead-ui/real-model.png', fullPage: true });
console.log('api>=400:', failed.join(', ') || 'none');
console.log((await page.locator('main').innerText()).replace(/\s+/g,' ').slice(0, 700));
for (const tab of ['Spec','Check','Bench','Sim']) {
  const t = page.getByRole('tab', { name: tab });
  if (await t.count()) { await t.first().click(); await page.waitForTimeout(800); console.log(`[${tab}]`, (await page.locator('[role=tabpanel]').first().innerText()).replace(/\s+/g,' ').slice(0, 220)); }
}
await browser.close();
