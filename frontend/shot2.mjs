import { chromium } from 'playwright'
const browser = await chromium.launch({ channel: 'chrome', args: ['--no-sandbox','--disable-dev-shm-usage'] })
const page = await browser.newPage({ viewport: { width: 1400, height: 1000 } })
await page.goto('http://127.0.0.1:8000/sectors/BK0830', { waitUntil: 'networkidle' })
await page.waitForTimeout(2500)
await page.evaluate(() => {
  const els = [...document.querySelectorAll('.panel-title')]
  const t = els.find((e) => e.textContent.includes('板块资金趋势'))
  if (t) t.closest('.panel').scrollIntoView({ block: 'center' })
})
await page.waitForTimeout(1200)
await page.screenshot({ path: '/tmp/shots/sector_trend.png' })
await browser.close()
console.log('ok')
