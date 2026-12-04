import { chromium } from '@playwright/test'
const [out, base, ...pages] = process.argv.slice(2)
const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--autoplay-policy=no-user-gesture-required'] })
const p = await (await b.newContext({ viewport: { width: 1440, height: 900 } })).newPage()
for (const spec of pages) {
  const [name, url, wait, full] = spec.split('|')
  await p.goto(base + url, { waitUntil: 'networkidle', timeout: 60000 }).catch(() => {})
  await p.waitForTimeout(Number(wait || 3000))
  await p.screenshot({ path: `${out}/${name}.png`, fullPage: full === 'full' })
  console.log('ok', name)
}
await b.close()
