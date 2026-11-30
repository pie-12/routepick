// Drive the user's Brave session over CDP (the MCP extension relay is not
// connecting, so we attach to the same profile directly).
//
// Usage:
//   node scripts/ai_chat.cjs tabs
//   node scripts/ai_chat.cjs read claude
//   node scripts/ai_chat.cjs send gemini "noi dung"
//
// Requires Brave started with --remote-debugging-port=9222 on the Default
// profile (the one holding the Gemini/Claude logins).

const PW = 'C:/Users/Admin/AppData/Roaming/npm/node_modules/@playwright/mcp/node_modules/playwright-core'
const { chromium } = require(PW)
const fs = require('node:fs')

const URLS = {
  gemini: 'https://gemini.google.com/app/6e1eca569e177c97',
  claude: 'https://claude.ai/chat/a3d58be2-1f91-4893-8a82-e0be6c8ac4c1',
}

const INPUT = {
  gemini: (p) => p.getByRole('textbox', { name: /Nhập câu lệnh/i }),
  claude: (p) => p.locator('[data-testid="chat-input"], div[contenteditable="true"]').first(),
}

async function open(browser, which) {
  const ctx = browser.contexts()[0]
  const match = (u) => (which === 'gemini' ? u.includes('gemini.google.com') : u.includes('claude.ai'))
  let page = ctx.pages().find((p) => match(p.url()))
  if (!page) {
    page = await ctx.newPage()
    await page.goto(URLS[which], { waitUntil: 'domcontentloaded', timeout: 60000 })
    await page.waitForTimeout(4000)
  }
  return page
}

async function main() {
  const [cmd, which, ...rest] = process.argv.slice(2)
  const browser = await chromium.connectOverCDP('http://127.0.0.1:9222')

  if (cmd === 'tabs') {
    for (const p of browser.contexts()[0].pages()) console.log(p.url())
    await browser.close()
    return
  }

  const page = await open(browser, which)
  await page.bringToFront()

  if (cmd === 'read') {
    const text = await page.evaluate(() => document.querySelector('main')?.innerText || document.body.innerText)
    const slice = text.slice(-Number(process.env.CHARS || 4000))
    if (rest[0] === '--out') {
      fs.writeFileSync(rest[1], slice, 'utf8')
      console.log('wrote', rest[1], slice.length, 'chars')
    } else {
      console.log(slice)
    }
  } else if (cmd === 'send') {
    const text = rest[0] === '--file' ? fs.readFileSync(rest[1], 'utf8') : rest.join(' ')
    const box = INPUT[which](page)
    await box.click()
    await box.fill(text)
    await page.waitForTimeout(500)
    await page.keyboard.press('Enter')
    console.log('sent to', which)
  } else {
    console.log('unknown command')
  }
  await browser.close()
}

main().catch((e) => {
  console.error('ERR', e.message)
  process.exit(1)
})
