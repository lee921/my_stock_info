import { chromium } from 'playwright'
const browser = await chromium.launch({ channel: 'chrome', args: ['--no-sandbox','--disable-dev-shm-usage'] })
const page = await browser.newPage({ viewport: { width: 1400, height: 1000 }, deviceScaleFactor: 1 })
const errors = []
page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()) })
page.on('pageerror', (e) => errors.push('pageerror: ' + e.message))
const pages = [
  ['overview', 'http://127.0.0.1:8000/overview'],
  ['rankings', 'http://127.0.0.1:8000/rankings'],
  ['sector', 'http://127.0.0.1:8000/sectors/BK0830'],
  ['relation', 'http://127.0.0.1:8000/relation']
]
for (const [name, url] of pages) {
  await page.goto(url, { waitUntil: 'networkidle', timeout: 30000 })
  await page.waitForTimeout(2500)
  await page.screenshot({ path: `/tmp/shots/${name}.png`, fullPage: true })
  console.log(name, 'ok')
}
console.log('CONSOLE_ERRORS:', JSON.stringify(errors.slice(0, 10)))
await browser.close()
