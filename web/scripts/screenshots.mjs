// Real-browser screenshots for ClawHunt 1807 criterion 5.
// Takes viewport screenshots of the H5 at 375 / 390 / 414 px widths
// (entry + chat screens) and at 150% font (root font-size 24px, 375px),
// and asserts no horizontal overflow + AI banner visible on each shot.
// Run:  node scripts/screenshots.mjs   (from web/; mock API + vite preview
// must already be running on 127.0.0.1:8000 / 127.0.0.1:4173, e.g. via
// `bash e2e-servers.sh` in another terminal)
// Output: ../../docs/screenshots/1807-*.png  + a JSON summary on stdout.
import { chromium } from 'playwright'
import { mkdirSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const BASE = 'http://127.0.0.1:4173'
const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..', '..')
const OUT = resolve(ROOT, 'docs', 'screenshots')
mkdirSync(OUT, { recursive: true })

const AI_BANNER = '本服务由 AI 提供 · 可随时转人工'
const ANSWERS = ['王小明', '13800138000', '1998-05', '朝阳区']
const VIEWPORTS = [
  { w: 375, h: 812 },
  { w: 390, h: 844 },
  { w: 414, h: 896 },
]

async function sendChat(page, text) {
  await page.getByTestId('chat-input').fill(text)
  await page.locator('.send-btn').click()
}

async function toChat(page) {
  await page.goto(`${BASE}/?source_channel=douyin`)
  await page.getByTestId('ai-banner').waitFor()
  await page.getByTestId('entry-start').click()
  await page.getByTestId('consent-card').waitFor()
  await page.getByTestId('consent-checkbox').check()
  await page.getByTestId('consent-agree').click()
  await page.getByTestId('progress').waitFor()
  for (const a of ANSWERS) await sendChat(page, a)
  await page.getByTestId('progress').getByText('4/7').waitFor()
}

async function measure(page) {
  return page.evaluate(() => {
    const banner = document.querySelector('[data-testid="ai-banner"]')
    const r = banner ? banner.getBoundingClientRect() : null
    return {
      scrollWidthDoc: document.documentElement.scrollWidth,
      scrollWidthBody: document.body.scrollWidth,
      innerWidth: window.innerWidth,
      overflow:
        document.documentElement.scrollWidth > window.innerWidth ||
        document.body.scrollWidth > window.innerWidth,
      bannerVisible: !!r && r.width > 0 && r.height > 0 && r.top >= 0 && r.bottom <= window.innerHeight,
      bannerText: banner ? banner.textContent : null,
      rootFontSize: getComputedStyle(document.documentElement).fontSize,
    }
  })
}

const results = []
const browser = await chromium.launch()

async function shot(name, { w, h, font150 = false, screen = 'entry' }) {
  const context = await browser.newContext({
    viewport: { width: w, height: h },
    deviceScaleFactor: 2,
    isMobile: true,
    hasTouch: true,
  })
  const page = await context.newPage()
  if (screen === 'entry') {
    await page.goto(`${BASE}/?source_channel=douyin`)
    await page.getByTestId('ai-banner').waitFor()
  } else {
    await toChat(page)
  }
  if (font150) {
    // 150% system font = root font-size 24px (base 16px). Applied as an
    // !important stylesheet after load so it beats the app's
    // `html { font-size: 16px }`; rem layout then reflows like a real
    // 150% system-font setting would.
    await page.addStyleTag({ content: 'html { font-size: 24px !important; }' })
    await page.waitForTimeout(300)
  }
  const m = await measure(page)
  const file = resolve(OUT, `${name}.png`)
  await page.screenshot({ path: file })
  results.push({ file: `docs/screenshots/${name}.png`, width: w, height: h, font150, screen, ...m })
  await context.close()
}

for (const { w, h } of VIEWPORTS) {
  await shot(`1807-entry-${w}px`, { w, h, screen: 'entry' })
  await shot(`1807-chat-${w}px`, { w, h, screen: 'chat' })
}
// 150% font at 375px (the narrowest width = hardest case).
await shot('1807-entry-375px-150pct-font', { w: 375, h: 812, font150: true, screen: 'entry' })
await shot('1807-chat-375px-150pct-font', { w: 375, h: 812, font150: true, screen: 'chat' })

await browser.close()
console.log(JSON.stringify(results, null, 2))
const bad = results.filter((r) => r.overflow || !r.bannerVisible || !(r.bannerText || '').includes(AI_BANNER))
if (bad.length) {
  console.error(`FAIL: ${bad.length} shot(s) with overflow or missing banner`)
  process.exit(1)
}
console.log('OK: 8 shots, no horizontal overflow, AI banner visible on every screen')
