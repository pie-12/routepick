// Deterministic demo screenshots through the Chrome DevTools Protocol.
//
// Chrome's --virtual-time-budget advances timers without waiting for MapLibre's
// GeoJSON workers, so plain --screenshot sometimes captures an empty map. This
// script waits for the page to report window.__MAP_IDLE__ before capturing.
//
// Usage:
//   node scripts/screenshot.mjs --url "http://127.0.0.1:5173/?demo=1" --out docs/figures/demo.png

import { spawn } from 'node:child_process'
import { writeFileSync } from 'node:fs'
import { setTimeout as sleep } from 'node:timers/promises'

const args = Object.fromEntries(
  process.argv.slice(2).reduce((acc, cur, i, arr) => {
    if (cur.startsWith('--')) acc.push([cur.slice(2), arr[i + 1]])
    return acc
  }, []),
)

const url = args.url || 'http://127.0.0.1:5173/'
const out = args.out || 'docs/figures/demo.png'
const width = Number(args.width || 1680)
const height = Number(args.height || 1000)
const waitMs = Number(args.wait || 20000)
const port = Number(args.port || 9333)

const CHROME =
  args.chrome || 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe'

const chrome = spawn(
  CHROME,
  [
    '--headless=new',
    '--disable-gpu',
    '--enable-unsafe-swiftshader',
    '--use-gl=angle',
    '--use-angle=swiftshader',
    '--hide-scrollbars',
    `--window-size=${width},${height}`,
    `--remote-debugging-port=${port}`,
    `--user-data-dir=${process.env.TEMP}\\rp_shot_profile_${Date.now()}`,
    'about:blank',
  ],
  { stdio: 'ignore' },
)

let ws
let msgId = 0
const pending = new Map()

function send(method, params = {}) {
  return new Promise((resolve, reject) => {
    const id = ++msgId
    pending.set(id, { resolve, reject })
    ws.send(JSON.stringify({ id, method, params }))
  })
}

async function targetUrl() {
  for (let i = 0; i < 100; i++) {
    try {
      const res = await fetch(`http://127.0.0.1:${port}/json/list`)
      const list = await res.json()
      const page = list.find((t) => t.type === 'page')
      if (page?.webSocketDebuggerUrl) return page.webSocketDebuggerUrl
    } catch {
      /* chrome not up yet */
    }
    await sleep(150)
  }
  throw new Error('no debuggable page')
}

try {
  const wsUrl = await targetUrl()
  ws = new WebSocket(wsUrl)
  await new Promise((resolve, reject) => {
    ws.onopen = resolve
    ws.onerror = reject
  })
  ws.onmessage = (event) => {
    const msg = JSON.parse(event.data)
    if (msg.id && pending.has(msg.id)) {
      const { resolve, reject } = pending.get(msg.id)
      pending.delete(msg.id)
      msg.error ? reject(new Error(msg.error.message)) : resolve(msg.result)
    }
  }

  await send('Page.enable')
  await send('Runtime.enable')
  await send('Emulation.setDeviceMetricsOverride', {
    width, height, deviceScaleFactor: 1, mobile: false,
  })
  await send('Page.navigate', { url })

  const deadline = Date.now() + waitMs
  let ready = false
  while (Date.now() < deadline) {
    const res = await send('Runtime.evaluate', {
      expression: 'window.__MAP_IDLE__ === true',
      returnByValue: true,
    })
    if (res.result?.value) {
      ready = true
      break
    }
    await sleep(300)
  }
  // Let a route animation / final paint settle.
  await sleep(1200)
  const shot = await send('Page.captureScreenshot', { format: 'png' })
  writeFileSync(out, Buffer.from(shot.data, 'base64'))
  console.log(`${ready ? 'ready' : 'TIMEOUT'} -> ${out}`)
} finally {
  try {
    ws?.close()
  } catch {}
  chrome.kill()
}
