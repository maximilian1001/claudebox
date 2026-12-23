// Runs inside a claudebox container, see run.sh. Fills it with made-up projects and chats and writes the README pictures to /tmp/shots.
const { chromium } = require('playwright');
const { execSync } = require('child_process');
const fs = require('fs');
const URL_ = 'http://127.0.0.1:8080/', OUT = '/tmp/shots/';
const api = async (path, body) => {
  const r = await fetch(URL_ + 'api/' + path, { method: 'POST', headers: { 'X-Claudebox': '1' }, body: JSON.stringify(body) });
  if (!r.ok) throw new Error(path + ' ' + r.status + ' ' + await r.text());
  return r.json();
};
const wait = ms => new Promise(r => setTimeout(r, ms));

async function fill() {
  for (const name of ['webshop', 'weather-api', 'notes']) {
    await api('projects', { name });
    execSync('git -c user.name=demo -c user.email=demo@example.com commit -q --allow-empty -m start', { cwd: '/home/dev/projects/' + name });
  }
  const chat = (project, name, more = {}) => api('chats', { kind: 'chat', project, name, mode: 'auto', ...more }).then(r => r.id);
  const ids = {};
  ids.notes = await chat('notes', 'Update dependencies'); await wait(1100);
  ids.csv = await chat('weather-api', 'Speed up CSV import'); await wait(1100);
  ids.login = await chat('webshop', 'Fix flaky login test', { worktree: true }); await wait(1100);
  ids.dark = await chat('webshop', 'Add dark mode', { worktree: true, remote: true });
  await api('chats', { kind: 'server', project: 'webshop' });
  await api(`chats/${ids.notes}/stop`, {});
  return ids;
}

const img = f => 'data:image/png;base64,' + fs.readFileSync(OUT + f).toString('base64');
const CSS = `* { box-sizing: border-box } body { margin: 0; background: transparent; font: 15px Roboto } img { display: block; width: 100% }
.win { border-radius: 16px; overflow: hidden; border: 1px solid var(--edge); box-shadow: 0 24px 60px rgb(0 0 0 / .28) }
.bar { display: flex; align-items: center; gap: 9px; height: 44px; padding: 0 18px; background: var(--bar); color: var(--dim) }
.bar i { width: 13px; height: 13px; border-radius: 50%; background: var(--dot) } .bar span { margin: 0 auto; padding: 5px 90px; border-radius: 8px; background: var(--field); font-size: 14px }
.phone { padding: 11px; border-radius: 50px; background: #0d0c0c; border: 2px solid #55504c; box-shadow: 0 20px 50px rgb(0 0 0 / .38) } .phone img { border-radius: 38px }`;
const VARS = { light: '--edge:#d8d4d1;--bar:#eceae8;--dim:#6d6762;--dot:#cfcac6;--field:#fff', dark: '--edge:#4a4541;--bar:#2b2826;--dim:#b5aea8;--dot:#57514c;--field:#1b1a19' };

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const ids = await fill();
  const browser = await chromium.launch();
  for (const scheme of ['light', 'dark']) {
    const open = async (opts, hash) => {
      const ctx = await browser.newContext({ bypassCSP: true, colorScheme: scheme, locale: 'en-US', deviceScaleFactor: 2, ...opts });
      const page = await ctx.newPage();
      // Emulated pixel ratios are missing in this measurement, the terminal would draw at the wrong size. It has a fallback.
      await page.addInitScript(() => {
        const observe = ResizeObserver.prototype.observe;
        ResizeObserver.prototype.observe = function (el, o) { if (String(o?.box).includes('device-pixel')) throw new Error('off'); return observe.call(this, el, o); };
      });
      await page.goto(URL_ + (hash ? '#' + hash : ''));
      await page.addStyleTag({ content: 'body, button, input, select, textarea { font-family: Roboto !important }' });
      if (hash) await page.waitForSelector('#frame.ready');
      await wait(1500);
      return page;
    };
    const shot = (page, name) => page.screenshot({ path: `${OUT}raw-${name}-${scheme}.png` });
    const phone = { viewport: { width: 390, height: 800 }, isMobile: true, hasTouch: true, deviceScaleFactor: 2.5 };

    const desk = await open({ viewport: { width: 1280, height: 780 } }, ids.dark);
    await shot(desk, 'desktop'); await desk.context().close();

    const p = await open(phone);
    await shot(p, 'home');
    await p.tap('#new'); await wait(600);
    await p.fill('#nName', 'Write release notes'); await p.evaluate(() => document.activeElement.blur()); await wait(200);
    await shot(p, 'new'); await p.context().close();

    const c = await open(phone, ids.dark);
    await shot(c, 'chat');
    await c.tap('#copy'); await wait(900);
    await shot(c, 'copy'); await c.context().close();

    const ctx = await browser.newContext({ deviceScaleFactor: 1.5, viewport: { width: 1480, height: 980 } });
    const page = await ctx.newPage();
    const compose = async (html, name) => {
      await page.setContent(`<style>${CSS} :root{${VARS[scheme]}}</style><div id="all" style="display:inline-block">${html}</div>`);
      await wait(200);
      await page.locator('#all').screenshot({ path: `${OUT}${name}-${scheme}.png`, omitBackground: true });
    };
    await compose(`<div style="position:relative;width:1460px;height:950px"><div class="win" style="position:absolute;left:40px;top:24px;width:1240px"><div class="bar"><i></i><i></i><i></i><span>claudebox.example.com</span><i style="opacity:0"></i></div><img src="${img(`raw-desktop-${scheme}.png`)}"></div>
      <div class="phone" style="position:absolute;right:34px;bottom:36px;width:330px"><img src="${img(`raw-home-${scheme}.png`)}"></div></div>`, 'hero');
    for (const n of ['chat', 'new', 'copy']) await compose(`<div style="padding:14px 34px 58px"><div class="phone" style="width:350px"><img src="${img(`raw-${n}-${scheme}.png`)}"></div></div>`, n);
    await ctx.close();
  }
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
