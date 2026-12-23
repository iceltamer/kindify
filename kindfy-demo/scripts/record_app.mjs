// Records the real Kindify app (isolated history) with Chrome's screencast. Usage: node scripts/record_app.mjs
import {chromium} from 'playwright-core';
import {spawn, execSync} from 'node:child_process';
import fs from 'node:fs'; import path from 'node:path'; import {fileURLToPath} from 'node:url';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const INPUTS = ['إنت غبي ولا بتستعبط؟', 'إنت غ.ب.ي', 'الفيديو محتاج تحسين شوية'];
const raw = path.join(root, 'assets/recording/raw'); fs.rmSync(raw, {recursive: true, force: true}); fs.mkdirSync(raw, {recursive: true});
const srv = spawn('python', [path.join(root, 'scripts/app_isolated.py')], {env: {...process.env, HF_HUB_OFFLINE: '1', PYTHONIOENCODING: 'utf-8', GRADIO_ANALYTICS_ENABLED: 'False'}, stdio: ['ignore', fs.openSync(path.join(root, 'output/app.log'), 'w'), fs.openSync(path.join(root, 'output/app.err.log'), 'w')]});
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let browser;
try {
  for (let i = 0; ; i++) { try { if ((await fetch('http://127.0.0.1:7861/')).ok) break; } catch {} if (i > 150) throw new Error('app did not start'); await sleep(1000); }
  browser = await chromium.launch({channel: 'chrome', headless: true, args: ['--force-device-scale-factor=1.5', '--window-size=1280,720', '--hide-scrollbars']});
  const page = await (await browser.newContext({viewport: {width: 1280, height: 720}, deviceScaleFactor: 1.5, colorScheme: 'dark'})).newPage();
  await page.goto('http://127.0.0.1:7861/'); await page.getByRole('tab', {name: 'Classify'}).click(); await sleep(1500);
  // Headless Chrome draws no pointer, so mirror the real mouse position.
  await page.evaluate(() => { const c = document.createElement('div'); c.id = 'cur'; c.style.cssText = 'position:fixed;z-index:99999;left:0;top:0;pointer-events:none;filter:drop-shadow(0 2px 3px #000a)';
    c.innerHTML = '<svg width="26" height="30" viewBox="0 0 26 30"><path d="M3 2 L3 24 L9 18.5 L13 28 L17 26.3 L13 17 L21 17 Z" fill="#fff" stroke="#1c1730" stroke-width="1.6" stroke-linejoin="round"/></svg>';
    document.body.append(c); addEventListener('mousemove', (e) => { c.style.transform = `translate(${e.clientX - 3}px,${e.clientY - 2}px)`; }, true); });
  const events = [], frames = []; let t0 = null;
  const cdp = await page.context().newCDPSession(page);
  cdp.on('Page.screencastFrame', async (f) => { const t = f.metadata.timestamp; t0 ??= t; const n = `${String(frames.length).padStart(5, '0')}.jpg`; frames.push({t: t - t0, n}); fs.writeFileSync(path.join(raw, n), Buffer.from(f.data, 'base64')); await cdp.send('Page.screencastFrameAck', {sessionId: f.sessionId}).catch(() => {}); });
  let mx = 1000, my = 640; await page.mouse.move(mx, my);
  const glide = async (x, y, n = 22) => { const a = mx, b = my; for (let i = 1; i <= n; i++) { const p = i / n, e = p * p * (3 - 2 * p); await page.mouse.move(a + (x - a) * e, b + (y - b) * e); await sleep(16); } mx = x; my = y; };
  const mark = (k, i) => events.push({k, i, t: Date.now() / 1000 - t0});
  await cdp.send('Page.startScreencast', {format: 'jpeg', quality: 93, maxWidth: 1920, maxHeight: 1080, everyNthFrame: 1});
  await sleep(600);
  const box = page.locator('#kf-input textarea'), btn = page.getByRole('button', {name: 'Classify', exact: true}).last();
  const bb = await box.boundingBox(), cb = await btn.boundingBox();
  const results = [];
  for (let i = 0; i < INPUTS.length; i++) {
    await glide(bb.x + bb.width * 0.72, bb.y + 45); mark('focus', i); await page.mouse.click(mx, my, {clickCount: 3});
    const prev = i ? await page.locator('.kf-banner').innerText() : '';
    await page.keyboard.press('Control+A'); await page.keyboard.type(INPUTS[i], {delay: 45}); mark('typed', i); await sleep(350);
    await glide(cb.x + cb.width * 0.55, cb.y + cb.height / 2); await sleep(120); mark('click', i); await page.mouse.click(mx, my);
    await page.waitForFunction((p) => { const b = document.querySelector('.kf-banner'); return b && (!p || b.innerText !== p); }, prev, {timeout: 60000});
    await page.waitForFunction(() => !document.querySelector('.generating,.pending'), null, {timeout: 60000}).catch(() => {});
    mark('result', i); results.push({text: INPUTS[i], banner: (await page.locator('.kf-banner').innerText()).replace(/\s+/g, ' ')});
    await sleep(1900); mark('end', i);
  }
  await cdp.send('Page.stopScreencast');
  await page.screenshot({path: path.join(root, 'assets/recording/last_state.png')});
  fs.writeFileSync(path.join(root, 'assets/recording/recording.json'), JSON.stringify({frames, events, results}, null, 1));
  console.log(frames.length, 'frames', frames.at(-1).t.toFixed(1), 's'); console.log(events.map((e) => `${e.k}${e.i}@${e.t.toFixed(2)}`).join(' ')); console.log(results);
} finally { await browser?.close(); try { execSync(`taskkill /PID ${srv.pid} /T /F`, {stdio: 'ignore'}); } catch {} }
