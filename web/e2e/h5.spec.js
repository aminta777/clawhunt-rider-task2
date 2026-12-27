// E2E tests for the ClawHunt 1807 task 2/5 H5 (Playwright).
// Covers acceptance criteria 1, 2, 3, 4, 6 (7 is this suite itself).
// All data is synthetic (placeholder name / reserved example number).
import { test, expect } from '@playwright/test'

const AI_BANNER = '本服务由 AI 提供 · 可随时转人工'
const ANSWERS = ['王小明', '13800138000', '1998-05', '朝阳区', '全职', '有', '明天']

async function startAndConsent(page) {
  await page.goto('/?source_channel=douyin')
  await expect(page.getByTestId('ai-banner')).toContainText(AI_BANNER)
  await page.getByTestId('entry-start').click()
  await expect(page.getByTestId('consent-card')).toBeVisible()
  await expect(page.getByTestId('ai-banner')).toContainText(AI_BANNER)
  return page
}

async function sendChat(page, text) {
  await page.getByTestId('chat-input').fill(text)
  await page.locator('.send-btn').click()
}

async function driveSlots(page, answers = ANSWERS) {
  for (const a of answers) {
    await sendChat(page, a)
  }
}

test('criterion 1: full flow entry -> consent -> 7 slots -> stations -> booking -> result', async ({ page }) => {
  await startAndConsent(page)
  // Criterion 2 (part 1): cannot start without ticking the box.
  await expect(page.getByTestId('consent-agree')).toBeDisabled()
  await page.getByTestId('consent-checkbox').check()
  await expect(page.getByTestId('consent-agree')).toBeEnabled()
  await page.getByTestId('consent-agree').click()

  await expect(page.getByTestId('progress')).toContainText('0/7')
  await expect(page.getByTestId('ai-banner')).toContainText(AI_BANNER)
  await driveSlots(page)
  await expect(page.getByTestId('progress')).toContainText('7/7')
  await expect(page.getByTestId('goto-stations')).toBeVisible()

  await page.getByTestId('goto-stations').click()
  await expect(page.getByTestId('ai-banner')).toContainText(AI_BANNER)
  await expect(page.locator('.station-card').first()).toBeVisible()
  await page.locator('.station-card .btn-secondary').first().click()
  await expect(page.getByTestId('slot-picker')).toBeVisible()
  await page.locator('.slot-btn').first().click()
  await page.getByTestId('confirm-booking').click()

  await expect(page.getByTestId('result-card')).toContainText('预约成功')
  await expect(page.getByTestId('result-card')).toContainText('拨打站长虚拟号')
  await expect(page.getByTestId('ai-banner')).toContainText(AI_BANNER)
})

test('criterion 2: declining consent shows the phone exit', async ({ page }) => {
  await startAndConsent(page)
  await page.getByTestId('consent-decline').click()
  await expect(page.locator('.card')).toContainText('400-000-0000')
  // The chat never starts: no progress bar, no chat input.
  await expect(page.getByTestId('chat-input')).toHaveCount(0)
})

test('criterion 3: AI banner visible on every screen incl. self-service', async ({ page }) => {
  await startAndConsent(page)
  await page.getByTestId('consent-checkbox').check()
  await page.getByTestId('consent-agree').click()
  await driveSlots(page)
  await page.getByTestId('goto-stations').click()
  await page.locator('.station-card .btn-secondary').first().click()
  await page.locator('.slot-btn').first().click()
  await page.getByTestId('confirm-booking').click()
  await page.getByTestId('open-me').click()
  await expect(page.getByTestId('me-card')).toBeVisible()
  await expect(page.getByTestId('ai-banner')).toContainText(AI_BANNER)
  await expect(page.getByTestId('me-card')).toContainText('王**')
  await expect(page.getByTestId('me-card')).toContainText('138****8000')
})

test('criterion 4: self-service correct + withdraw wipes local cache and session', async ({ page }) => {
  await startAndConsent(page)
  await page.getByTestId('consent-checkbox').check()
  await page.getByTestId('consent-agree').click()
  await driveSlots(page)
  await page.getByTestId('goto-stations').click()
  await page.locator('.station-card .btn-secondary').first().click()
  await page.locator('.slot-btn').first().click()
  await page.getByTestId('confirm-booking').click()
  await page.getByTestId('open-me').click()

  // Correct my info.
  await page.getByTestId('me-area').fill('海淀区')
  await page.getByTestId('me-save').click()
  await expect(page.getByTestId('me-card')).toContainText('海淀区')

  // Withdraw: confirm, then localStorage is empty and we are back at entry.
  await page.getByTestId('me-withdraw').click()
  await page.getByTestId('me-withdraw-confirm').click()
  await expect(page.getByTestId('entry-start')).toBeVisible()
  const stored = await page.evaluate(() => localStorage.length)
  expect(stored).toBe(0)
})

test('voice button falls back to text with a notice', async ({ page }) => {
  await startAndConsent(page)
  await page.getByTestId('consent-checkbox').check()
  await page.getByTestId('consent-agree').click()
  await page.getByTestId('voice-btn').click()
  await expect(page.getByTestId('notice')).toContainText('语音转文字暂不可用')
})

test('criterion 6: offline 10s, then reconnect — session and progress kept', async ({ page, context }) => {
  await startAndConsent(page)
  await page.getByTestId('consent-checkbox').check()
  await page.getByTestId('consent-agree').click()
  await driveSlots(page, ANSWERS.slice(0, 4))
  await expect(page.getByTestId('progress')).toContainText('4/7')

  await context.setOffline(true)
  await page.waitForTimeout(10000) // offline for 10 seconds (criterion 6)
  await expect(page.getByTestId('offline-banner')).toBeVisible()

  await context.setOffline(false)
  // The app re-syncs with the server within ~5s (retry interval).
  await expect(page.getByTestId('offline-banner')).toBeHidden({ timeout: 15000 })
  await expect(page.getByTestId('progress')).toContainText('4/7')
  // And the flow continues to completion.
  await driveSlots(page, ANSWERS.slice(4))
  await expect(page.getByTestId('progress')).toContainText('7/7')
})
