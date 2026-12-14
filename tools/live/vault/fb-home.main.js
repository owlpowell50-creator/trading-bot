/* Financial Brain Home · host for Home/dashboard.html (the home page) and Home/performance.html (the performance view)
   An Obsidian note cannot run scripts, so this small plugin shows each page in a tab of its own.

   What it does
   - Opens the home page as the front tab every time Obsidian starts.
   - Opens the performance view in its own tab when the home page's link, the ribbon icon or the command asks for it.
   - Reads the page and the files it names (scripts, fonts) and builds ONE self-contained document,
     so nothing depends on how Obsidian serves local files.
   - Shows that document in a sandboxed frame (scripts allowed, nothing else): the page cannot reach Obsidian,
     Node or the vault. If the frame does not start, it falls back to two other ways of loading the same page.
   - Sends the page the coordination files it shows (Company/_coordination, a fixed list) and sends them again
     when one of them changes.
   - Live data (since 14 Dec 2026, on the Founder's instruction): reads the files the live updater keeps on this Mac
     (~/Library/Application Support/FinancialBrain/live, see tools/live in the repo) and hands the pages the ones they
     ask for; shows "Last updated HH:MM:SS (Chicago time)" and a green / amber / red dot in the status bar, on top of
     every HTML tab and in every note with an `fb-live` block; opens .html files in the vault as live tabs.
   - Copies the notes the updater prepares (Live/ and the dashboard folders of Bot/) into the vault, in place.
   What it never does: write any other file, read anything outside the fixed list and the updater's folder, hold a
   token, or touch the bots. */
'use strict';
const obsidian = require('obsidian');
const nodeFs = require('fs'), nodePath = require('path'), nodeOs = require('os');

const HOME = 'Home/';
const PAGES = {
  home: { view: 'fb-home-view', page: HOME + 'dashboard.html', title: 'Financial Brain', icon: 'landmark', bg: '#05070d', name: 'home page' },
  performance: { view: 'fb-performance-view', page: HOME + 'performance.html', title: 'Performance', icon: 'line-chart', bg: '#000000', name: 'performance view' }
};
const VIEW = PAGES.home.view, PAGE = PAGES.home.page;
const COORD = 'Company/_coordination/';
const COORD_FILES = [
  'TASK_OWNERSHIP.json', 'INTEGRATION_QUEUE.json', 'MESSAGES.jsonl', 'claude-code-log.md', 'SYSTEM_CHANGELOG.md',
  'sessions/claude-1.json', 'sessions/claude-2.json', 'sessions/claude-3.json', 'sessions/claude-code.json', 'sessions/claude-home.json'
];
const START_WAIT = 7000; /* ms to wait for the page to say it started before trying the next way */

/* ---------------------------------------------------------------- live data (tools/live updater) */
const LIVE_ROOT = nodePath.join(nodeOs.homedir(), 'Library', 'Application Support', 'FinancialBrain', 'live');
const LIVE_POLL = 5000;
const CT = 'America/Chicago';
function hms(ms) {
  try { return new Date(ms).toLocaleTimeString('en-GB', { timeZone: CT, hour12: false, hour: '2-digit', minute: '2-digit', second: '2-digit' }); }
  catch (e) { return new Date(ms).toISOString().slice(11, 19) + ' UTC'; }
}
/* The same rules as Home/src/js/live.js: red = stopped or no heartbeat for 90 s; amber = older than 5 min in market
   hours (11 min outside), or a source failed and its last good copy is shown; green otherwise. */
function judge(st, srcs, now) {
  now = now || Date.now();
  if (!st || typeof st !== 'object') return { level: 'bad', updated: null, text: 'Updater not running', why: 'The live updater has never written a status on this Mac (' + LIVE_ROOT + ').' };
  if (st.state === 'stopped') return { level: 'bad', updated: null, text: 'Updater stopped at ' + hms(st.heartbeat_ms) + ' (Chicago time)', why: 'Updater stopped: ' + (st.reason || 'no reason given') + '. Showing the last good data.' };
  if (!st.heartbeat_ms || now - st.heartbeat_ms > 90000) return { level: 'bad', updated: null, text: 'Updater not running since ' + hms(st.heartbeat_ms || 0) + ' (Chicago time)', why: 'No heartbeat for ' + Math.round((now - (st.heartbeat_ms || 0)) / 60000) + ' min: the updater has crashed or was stopped, or the Mac was asleep. Showing the last good data.' };
  const S = st.sources || {}, names = srcs && srcs.length ? srcs : Object.keys(S), probs = [], open = !!(st.market && st.market.open);
  let upd = null;
  names.forEach((n) => {
    const s = S[n]; if (!s) return;
    if (s.last_ok_ms && (upd === null || s.last_ok_ms > upd)) upd = s.last_ok_ms;
    if (s.ok === false) probs.push(s.last_ok_ms ? n + ' stale since ' + hms(s.last_ok_ms) + ': ' + s.error : 'no data from ' + n + ': ' + s.error);
    else if (s.stale && s.error) probs.push(n + ': ' + s.error);
  });
  const age = upd === null ? Infinity : now - upd, limit = open ? 5 * 60000 : 11 * 60000;
  const text = upd === null ? 'Last updated: never (no data yet)' : 'Last updated ' + hms(upd) + ' (Chicago time)';
  if (age > limit) probs.unshift('data older than ' + Math.round(limit / 60000) + ' minutes' + (open ? ' in market hours' : ''));
  return { level: probs.length ? 'warn' : 'ok', updated: upd, text: text, why: probs.length ? probs.join(' · ') : 'Fresh. Market ' + (open ? 'open: accounts every 60 s' : 'closed: every 5 min') + '.' };
}
const COLORS = { ok: '#3fbf6f', warn: '#e0a33a', bad: '#e5484d' };
/* a small pill: dot + text; the reason is the tooltip */
function paintPill(el, j) {
  el.empty ? el.empty() : (el.textContent = '');
  const dot = document.createElement('span');
  dot.style.cssText = 'display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:6px;vertical-align:0;background:' + COLORS[j.level];
  el.appendChild(dot); el.appendChild(document.createTextNode(j.text));
  el.setAttribute('aria-label', j.why || ''); el.title = j.why || '';
  el.dataset.level = j.level;
}
/* Files the pages may ask for: repo/<path> (the updater's copy of the repo), gh/<endpoint> (GitHub Actions answers),
   data/<status|alpaca|risk>.json. Nothing outside the updater's folder, nothing in .git. */
let ghCache = { mtime: 0, data: null };
async function liveFile(path) {
  try {
    if (typeof path !== 'string' || path.indexOf('..') >= 0 || path.indexOf('\0') >= 0) return { ok: false, status: 400 };
    if (path.indexOf('gh/') === 0) {
      const f = nodePath.join(LIVE_ROOT, 'data', 'gh.json'), st = await nodeFs.promises.stat(f);
      if (st.mtimeMs !== ghCache.mtime) ghCache = { mtime: st.mtimeMs, data: JSON.parse(await nodeFs.promises.readFile(f, 'utf8')) };
      const rec = ghCache.data && ghCache.data[path.slice(3)];
      return rec && typeof rec.body === 'string' ? { ok: true, status: 200, text: rec.body } : { ok: false, status: 503 };
    }
    let f = null;
    if (path.indexOf('repo/') === 0) {
      const rel = path.slice(5);
      if (!rel || /(^|\/)\.git(\/|$)/.test(rel)) return { ok: false, status: 403 };
      f = nodePath.join(LIVE_ROOT, 'repo', rel);
      if (f.indexOf(nodePath.join(LIVE_ROOT, 'repo') + nodePath.sep) !== 0) return { ok: false, status: 403 };
    } else if (/^data\/(status|alpaca|risk)\.json$/.test(path)) f = nodePath.join(LIVE_ROOT, path);
    else return { ok: false, status: 403 };
    return { ok: true, status: 200, text: await nodeFs.promises.readFile(f, 'utf8') };
  } catch (e) { return { ok: false, status: e && e.code === 'ENOENT' ? 404 : 500 }; }
}
/* One reader for the whole app: polls status.json every 5 s and tells every listener. */
class LiveHub {
  constructor() { this.status = null; this.raw = null; this.fns = new Set(); this.timer = null; }
  start() { if (!this.timer) { this.poll(); this.timer = window.setInterval(() => this.poll(), LIVE_POLL); } }
  stop() { if (this.timer) { window.clearInterval(this.timer); this.timer = null; } }
  async poll() {
    let raw = null;
    try { raw = await nodeFs.promises.readFile(nodePath.join(LIVE_ROOT, 'data', 'status.json'), 'utf8'); } catch (e) { raw = null; }
    if (raw !== this.raw) { this.raw = raw; try { this.status = raw ? JSON.parse(raw) : null; } catch (e) { /* half-written: keep the last one */ } }
    this.fns.forEach((fn) => { try { fn(this.status); } catch (e) { console.log('[fb-home] live listener', e); } });
  }
  on(fn) { this.fns.add(fn); if (this.timer) fn(this.status); return () => this.fns.delete(fn); }
}
const hub = new LiveHub();

/* The updater may not write inside the vault (macOS guards the Desktop from background jobs), so it prepares its notes
   in <live>/vault-out with a manifest (data/vault.json: {path: sha1}) and this host copies them in. Only these folders,
   only files whose text changed (written in place, so open tabs reload), and a Bot/ file edited by hand is kept. */
const SYNC_PREFIXES = ['Live/', 'Bot/Research Loop/', 'Bot/Go-Live/', 'Bot/Desk/', 'Bot/Risk Lock/', 'Bot/Trade Lessons/'];
const TEXT_EXT = /\.(md|base|html|svg|json|csv|txt)$/i;
function sha1(buf) { return require('crypto').createHash('sha1').update(buf).digest('hex'); }
class VaultSync {
  constructor(plugin) { this.p = plugin; this.last = null; this.busy = false; }
  async maybe(st) {
    if (!st || this.busy) return;
    const k = String(st.vault_ms || 'none');
    if (k === this.last) return;
    this.busy = true;
    try { await this.apply(); this.last = k; } catch (e) { console.log('[fb-home] live notes could not be copied: ' + (e && e.message || e)); }
    finally { this.busy = false; }
  }
  async apply() {
    const ad = this.p.app.vault.adapter, man = JSON.parse(await nodeFs.promises.readFile(nodePath.join(LIVE_ROOT, 'data', 'vault.json'), 'utf8'));
    const want = man && man.files || {}, rec = this.p.liveRec, out = nodePath.join(LIVE_ROOT, 'vault-out');
    const ok = (rel) => safeRel(rel) && SYNC_PREFIXES.some((p) => rel.indexOf(p) === 0);
    const mkdirs = async (rel) => { const parts = rel.split('/').slice(0, -1); for (let i = 1; i <= parts.length; i++) { const d = parts.slice(0, i).join('/'); if (!(await ad.exists(d))) await ad.mkdir(d); } };
    let wrote = 0, kept = 0, removed = 0;
    for (const rel of Object.keys(want)) {
      if (!ok(rel)) continue;
      const sha = want[rel];
      if (rec[rel] === sha && await ad.exists(rel)) continue;
      const buf = await nodeFs.promises.readFile(nodePath.join(out, rel));
      if (sha1(buf) !== sha) continue;   /* the updater is rewriting it right now: next turn */
      if (await ad.exists(rel)) {
        const cur = sha1(Buffer.from(await ad.readBinary(rel)));
        if (cur === sha) { rec[rel] = sha; continue; }
        if (rel.indexOf('Bot/') === 0 && rec[rel] && cur !== rec[rel]) { kept++; continue; }   /* edited in Obsidian: keep it */
      } else await mkdirs(rel);
      if (TEXT_EXT.test(rel)) await ad.write(rel, buf.toString('utf8'));
      else await ad.writeBinary(rel, buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength));
      rec[rel] = sha; wrote++;
    }
    for (const rel of Object.keys(rec)) {
      if (Object.prototype.hasOwnProperty.call(want, rel)) continue;
      if (ok(rel) && await ad.exists(rel) && sha1(Buffer.from(await ad.readBinary(rel))) === rec[rel]) { await ad.remove(rel); removed++; }
      delete rec[rel];
    }
    await this.p.saveLiveRec();
    if (wrote || removed || kept) console.log('[fb-home] live notes: ' + wrote + ' written, ' + removed + ' removed, ' + kept + ' kept (edited by hand)');
  }
}

function safeRel(p) { return typeof p === 'string' && p.length > 0 && !/^[a-z][a-z0-9+.-]*:/i.test(p) && p.indexOf('..') < 0 && p[0] !== '/' && p[0] !== '\\'; }
function b64(buf) { let s = ''; const u = new Uint8Array(buf), n = 0x8000; for (let i = 0; i < u.length; i += n) s += String.fromCharCode.apply(null, u.subarray(i, i + n)); return btoa(s); }

/* A page with its scripts and fonts written into it. */
async function buildDocument(app, page) {
  const ad = app.vault.adapter;
  let html = await ad.read(page || PAGE);
  const scripts = []; html.replace(/<script\s+src="([^"]+)"\s*><\/script>/g, (m, src) => { scripts.push([m, src]); return m; });
  for (const [tag, src] of scripts) {
    if (!safeRel(src)) continue;
    const code = (await ad.read(HOME + src)).replace(/<\/script/gi, '<\\/script');
    html = html.split(tag).join('<script>/* ' + src + ' */\n' + code + '\n</script>');
  }
  const fonts = []; html.replace(/url\((assets\/fonts\/[A-Za-z0-9._-]+\.woff2)\)/g, (m, src) => { fonts.push([m, src]); return m; });
  for (const [tag, src] of fonts) {
    if (!safeRel(src)) continue;
    try { html = html.split(tag).join('url(data:font/woff2;base64,' + b64(await ad.readBinary(HOME + src)) + ')'); } catch (e) { /* the page falls back to a system font */ }
  }
  return html;
}

/* The coordination files the page shows, as text. A file that is not there is sent as null. */
async function collect(app) {
  const files = {};
  for (const name of COORD_FILES) {
    try { files[name] = await app.vault.adapter.read(COORD + name); } catch (e) { files[name] = null; }
  }
  return { type: 'fb-home-data', host: 'obsidian', at: Date.now(), files: files };
}

/* Show a page inside hostEl. Resolves with { mode, send(payload), destroy() }; rejects if no way worked.
   opt: { page, bg, title, onOpen(view) } - onOpen is called when the page asks for the other tab. */
async function mount(app, hostEl, log, opt) {
  log = log || function () {}; opt = opt || {};
  const page = opt.page || PAGE, bg = opt.bg || '#05070d';
  const tried = [];
  const frameWay = (name, prepare) => () => new Promise((resolve, reject) => {
    const f = document.createElement('iframe');
    f.setAttribute('title', opt.title || 'Financial Brain home');
    f.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;border:0;background:' + bg + ';display:block';
    let done = false;
    const onMsg = (e) => {
      if (e.source !== f.contentWindow || !e.data) return;
      if (e.data.type === 'fb-live-get') { const id = e.data.id; liveFile(e.data.path).then((r) => { try { f.contentWindow.postMessage(Object.assign({ type: 'fb-live-file', id: id }, r), '*'); } catch (err) { /* frame gone */ } }); return; }
      if (e.data.type === 'fb-home-open' && done && typeof opt.onOpen === 'function' && Object.prototype.hasOwnProperty.call(PAGES, e.data.view)) { opt.onOpen(e.data.view); return; }
      if (e.data.type !== 'fb-home-ready' || done) return;
      done = true; clearTimeout(timer);
      resolve({ mode: name, el: f, send: (p) => { try { f.contentWindow.postMessage(p, '*'); } catch (err) { /* frame gone */ } }, destroy: () => { window.removeEventListener('message', onMsg); f.remove(); } });
    };
    const timer = setTimeout(() => { if (done) return; done = true; window.removeEventListener('message', onMsg); f.remove(); reject(new Error(name + ': the page did not start')); }, START_WAIT);
    window.addEventListener('message', onMsg);
    Promise.resolve().then(() => prepare(f)).then(() => hostEl.appendChild(f)).catch((err) => { if (done) return; done = true; clearTimeout(timer); window.removeEventListener('message', onMsg); reject(err); });
  });
  const ways = [
    /* 1 · one self-contained document in a sandboxed frame */
    frameWay('sandboxed frame', async (f) => { f.setAttribute('sandbox', 'allow-scripts allow-popups'); f.srcdoc = await buildDocument(app, page); }),
    /* 2 · the file itself through Obsidian's resource address */
    frameWay('resource frame', async (f) => { f.src = app.vault.adapter.getResourcePath(page); }),
    /* 3 · the file itself in a separate web view */
    () => new Promise((resolve, reject) => {
      if (typeof app.vault.adapter.getFullPath !== 'function') { reject(new Error('web view: no file path')); return; }
      const w = document.createElement('webview');
      w.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;border:0;background:' + bg + ';display:flex';
      let done = false;
      const fail = (why) => { if (done) return; done = true; clearTimeout(timer); w.remove(); reject(new Error('web view: ' + why)); };
      const timer = setTimeout(() => fail('the page did not start'), START_WAIT);
      w.addEventListener('dom-ready', () => {
        const check = (n) => { if (done) return; w.executeJavaScript('window.__fbHomeReady === true || window.__fbPerfReady === true').then((ok) => {
          if (ok) { done = true; clearTimeout(timer); resolve({ mode: 'web view', el: w, send: (p) => { try { w.executeJavaScript('window.__fbHostData && window.__fbHostData(' + JSON.stringify(p) + ')'); } catch (err) { /* gone */ } }, destroy: () => w.remove() }); }
          else if (n > 0) setTimeout(() => check(n - 1), 400);
        }).catch(() => fail('could not talk to the page')); };
        check(12);
      });
      w.addEventListener('did-fail-load', (e) => { if (e.isMainFrame) fail('load failed ' + e.errorCode); });
      w.setAttribute('src', 'file://' + encodeURI(app.vault.adapter.getFullPath(page)).replace(/#/g, '%23').replace(/\?/g, '%3F'));
      hostEl.appendChild(w);
    })
  ];
  for (const way of ways) {
    try { const h = await way(); log('started as: ' + h.mode); h.tried = tried; return h; }
    catch (e) { tried.push(String(e && e.message || e)); log(String(e && e.message || e)); }
  }
  const err = new Error('Financial Brain home could not start: ' + tried.join('; ')); err.tried = tried; throw err;
}

/* One view class per page. The page is fixed on the class, not on the instance: Obsidian asks a view for its type,
   title and icon while it is still being constructed, before any instance field exists. */
class PageView extends obsidian.ItemView {
  constructor(leaf, plugin) { super(leaf); this.plugin = plugin; this.key = this.constructor.pageKey; this.def = PAGES[this.key]; this.handle = null; this.timer = null; }
  getViewType() { return PAGES[this.constructor.pageKey].view; }
  getDisplayText() { return PAGES[this.constructor.pageKey].title; }
  getIcon() { return PAGES[this.constructor.pageKey].icon; }
  async onOpen() { await this.load_(); }
  async onClose() { this.unload_(); }
  unload_() { if (this.timer) { clearInterval(this.timer); this.timer = null; } if (this.off) { this.off(); this.off = null; } if (this.handle) { this.handle.destroy(); this.handle = null; } }
  async load_() {
    this.unload_();
    const el = this.contentEl; el.empty();
    el.style.cssText = 'position:relative;padding:0;overflow:hidden;background:' + this.def.bg;
    try {
      this.handle = await mount(this.app, el, (m) => console.log('[fb-home] ' + this.key + ': ' + m), { page: this.def.page, bg: this.def.bg, title: 'Financial Brain ' + this.def.name, onOpen: (view) => this.plugin.activate(view) });
      await this.push();
      this.timer = window.setInterval(() => this.push(), 120000);
      this.off = hub.on((st) => { if (this.handle) this.handle.send({ type: 'fb-live-status', status: st }); });
    } catch (e) {
      el.empty();
      const box = el.createDiv(); box.style.cssText = 'padding:24px;font-family:var(--font-monospace);font-size:12px;color:var(--text-muted);white-space:pre-wrap';
      box.setText('The Financial Brain ' + this.def.name + ' could not start.\n\n' + (e.tried || [String(e)]).join('\n') + '\n\nThe page is ' + this.def.page + '. It also opens in any browser.');
    }
  }
  async push() { if (this.handle) this.handle.send(await collect(this.app)); }
}

/* Any .html file in the vault (the dashboards the updater mirrors into Bot/) opens as a tab: shown in a sandboxed frame,
   redrawn when the file changes, with the live status pill on top. */
const HTML_VIEW = 'fb-live-html';
class LiveHtmlView extends obsidian.FileView {
  constructor(leaf) { super(leaf); this.frame = null; this.pill = null; this.off = null; }
  getViewType() { return HTML_VIEW; }
  getDisplayText() { return this.file ? this.file.basename : 'Dashboard'; }
  getIcon() { return 'layout-dashboard'; }
  canAcceptExtension(ext) { return ext === 'html'; }
  async onLoadFile(file) {
    const el = this.contentEl; el.empty();
    el.style.cssText = 'position:relative;padding:0;overflow:hidden';
    this.frame = el.createEl('iframe'); this.frame.setAttribute('sandbox', 'allow-scripts allow-popups');
    this.frame.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;border:0;background:#fff';
    this.pill = el.createDiv(); this.pill.style.cssText = 'position:absolute;top:8px;right:14px;z-index:5;padding:3px 10px;border-radius:999px;font:12px/1.5 var(--font-interface);background:rgba(15,18,25,.82);color:#e8ecf1;pointer-events:auto';
    await this.draw();
    if (this.off) this.off();
    this.off = hub.on((st) => { if (this.pill) paintPill(this.pill, judge(st, ['repo'])); });
  }
  async onUnloadFile() { if (this.off) { this.off(); this.off = null; } this.contentEl.empty(); this.frame = null; this.pill = null; }
  async draw() { if (this.file && this.frame) { try { this.frame.srcdoc = await this.app.vault.read(this.file); } catch (e) { this.frame.srcdoc = '<p>Could not read ' + this.file.path + '</p>'; } } }
}

class HomeView extends PageView {} HomeView.pageKey = 'home';
class PerformanceView extends PageView {} PerformanceView.pageKey = 'performance';
const VIEWS = { home: HomeView, performance: PerformanceView };

module.exports = class FBHome extends obsidian.Plugin {
  async onload() {
    Object.keys(PAGES).forEach((key) => this.registerView(PAGES[key].view, (leaf) => new VIEWS[key](leaf, this)));
    this.addRibbonIcon('landmark', 'Financial Brain home', () => this.activate('home'));
    this.addRibbonIcon('line-chart', 'Financial Brain performance', () => this.activate('performance'));
    this.addCommand({ id: 'open', name: 'Open the home page', callback: () => this.activate('home') });
    this.addCommand({ id: 'open-performance', name: 'Open the performance view', callback: () => this.activate('performance') });
    this.addCommand({ id: 'reload', name: 'Reload the home page and the performance view', callback: () => this.eachView((v) => v.load_()) });
    /* live data: status bar pill, `fb-live` blocks in notes, .html files as live tabs */
    this.registerView(HTML_VIEW, (leaf) => new LiveHtmlView(leaf));
    try { this.registerExtensions(['html'], HTML_VIEW); } catch (e) { console.log('[fb-home] .html already handled by another plugin'); }
    const bar = this.addStatusBarItem(); bar.style.cursor = 'pointer';
    bar.addEventListener('click', () => this.app.workspace.openLinkText('Live/Live Data', '', false));
    this.register(hub.on((st) => paintPill(bar, judge(st))));
    this.registerMarkdownCodeBlockProcessor('fb-live', (src, el, ctx) => {
      const m = /sources:\s*([a-z ,]+)/.exec(src || ''), srcs = m ? m[1].split(',').map((x) => x.trim()).filter(Boolean) : [];
      const pill = el.createDiv({ cls: 'fb-live-pill' });
      pill.style.cssText = 'display:inline-block;padding:2px 10px;border-radius:999px;font-size:var(--font-ui-small);background:var(--background-secondary);color:var(--text-normal)';
      const child = new obsidian.MarkdownRenderChild(el); ctx.addChild(child);
      child.register(hub.on((st) => paintPill(pill, judge(st, srcs))));
    });
    this.registerEvent(this.app.vault.on('modify', (f) => {
      if (!f || f.extension !== 'html') return;
      this.app.workspace.getLeavesOfType(HTML_VIEW).forEach((l) => { if (l.view instanceof LiveHtmlView && l.view.file === f) l.view.draw(); });
    }));
    /* a new commit: ask Vault Galaxy to refresh its Bot/ mirror now instead of at its next 15-minute turn (it stays the only writer) */
    let lastCommit = null;
    this.register(hub.on((st) => {
      const c = st && st.repo && st.repo.commit;
      if (c && lastCommit && c !== lastCommit) { const vg = this.app.plugins && this.app.plugins.plugins && this.app.plugins.plugins['vault-galaxy']; if (vg && typeof vg.mirror === 'function') vg.mirror(true).catch(() => {}); }
      if (c) lastCommit = c;
    }));
    /* the updater's notes into the vault */
    const saved = (await this.loadData()) || {};
    this.liveRec = saved.liveWritten || {};
    this.saveLiveRec = async () => { const d = (await this.loadData()) || {}; d.liveWritten = this.liveRec; await this.saveData(d); };
    const sync = new VaultSync(this);
    this.register(hub.on((st) => sync.maybe(st)));
    hub.start();
    this.register(() => hub.stop());
    /* send the coordination files again shortly after one of them changes */
    const changed = obsidian.debounce(() => this.eachView((v) => v.push()), 1500, true);
    this.registerEvent(this.app.vault.on('modify', (f) => { if (f && typeof f.path === 'string' && f.path.indexOf(COORD) === 0) changed(); }));
    /* the home page is the first thing shown: brought to the front once the workspace is ready, and again a few times
       in the first seconds in case another start-up tab takes the front. It stops the moment the owner clicks or types. */
    let touched = false; const touch = () => { touched = true; };
    this.registerDomEvent(document, 'pointerdown', touch, true); this.registerDomEvent(document, 'keydown', touch, true);
    this.app.workspace.onLayoutReady(() => [900, 2400, 4200, 7000].forEach((ms) => window.setTimeout(() => { if (!touched) this.activate('home'); }, ms)));
  }
  onunload() { /* Obsidian closes the views it registered */ }
  eachView(fn) { Object.keys(PAGES).forEach((key) => this.app.workspace.getLeavesOfType(PAGES[key].view).forEach((l) => { if (l.view instanceof PageView) fn(l.view); })); }
  async activate(key) {
    const def = PAGES[key] || PAGES.home, ws = this.app.workspace;
    let leaf = ws.getLeavesOfType(def.view)[0];
    if (!leaf) { leaf = ws.getLeaf('tab'); await leaf.setViewState({ type: def.view, active: true }); }
    else if (!(leaf.view instanceof PageView)) await leaf.setViewState({ type: def.view, active: true });   /* a tab left as a placeholder: build it again */
    ws.revealLeaf(leaf);
    if (typeof ws.setActiveLeaf === 'function') ws.setActiveLeaf(leaf, { focus: true });
  }
};
module.exports.mount = mount; module.exports.buildDocument = buildDocument; module.exports.collect = collect; module.exports.PAGES = PAGES; module.exports.VIEWS = VIEWS;
