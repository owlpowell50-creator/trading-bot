/* Financial Brain · live data link (home page and performance view)
   Inside Obsidian the fb-home host hands the page the files the live updater keeps on this Mac
   (~/Library/Application Support/FinancialBrain/live). The page asks for a file with a message and gets it back with
   a message; it never reaches the disk itself. Outside the host (a plain note, a browser) nothing changes: the page
   reads GitHub directly, as before.

   FBLive.fetch(url, init)    fetch() for the repo and GitHub Actions addresses the pages use, served by the host
   FBLive.ready()             Promise<true|false>: is the host feeding live data? (decided within 2.5 s)
   FBLive.watch(srcs, fn)     fn() when any of those sources has new data (not on the first status)
   FBLive.judge(srcs)         { level: ok|warn|bad, text: 'Last updated HH:MM:SS (Chicago time)', why }
   FBLive.onStatus(fn)        fn() on every status (about every 5 s) */
(function (root) {
'use strict';
var L = { hosted: false, status: null, at: 0 };
var RAW = 'https://raw.githubusercontent.com/owlpowell50-creator/trading-bot/main/';
var API = 'https://api.github.com/repos/owlpowell50-creator/trading-bot/';
var pend = {}, seq = 0, watchers = [], listeners = [], readyFns = [], decided = false;
var W = typeof window !== 'undefined' ? window : null;

function host() { return W && W.parent && W.parent !== W ? W.parent : null; }
L.map = function (url) {
  if (typeof url !== 'string') return null;
  if (url.indexOf(RAW) === 0) return 'repo/' + decodeURIComponent(url.slice(RAW.length));
  if (url.indexOf(API) === 0) return 'gh/' + url.slice(API.length);
  return null;
};

/* ---------- the dot: the same rules as the host's status line ---------- */
var CT = 'America/Chicago';
function hms(ms) {
  try { return new Date(ms).toLocaleTimeString('en-GB', { timeZone: CT, hour12: false, hour: '2-digit', minute: '2-digit', second: '2-digit' }); }
  catch (e) { return new Date(ms).toISOString().slice(11, 19) + ' UTC'; }
}
L.hms = hms;
L.judgeStatus = function (st, srcs, now) {
  now = now || Date.now();
  if (!st || typeof st !== 'object') return { level: 'bad', updated: null, text: 'Updater not running', why: 'The live updater has never written a status on this Mac.' };
  if (st.state === 'stopped') return { level: 'bad', updated: null, text: 'Updater stopped at ' + hms(st.heartbeat_ms) + ' (Chicago time)', why: 'Updater stopped: ' + (st.reason || 'no reason given') + '. Showing the last good data.' };
  if (!st.heartbeat_ms || now - st.heartbeat_ms > 90000) return { level: 'bad', updated: null, text: 'Updater not running since ' + hms(st.heartbeat_ms || 0) + ' (Chicago time)', why: 'No heartbeat for ' + Math.round((now - (st.heartbeat_ms || 0)) / 60000) + ' min: the updater has crashed or was stopped, or the Mac was asleep. Showing the last good data.' };
  var S = st.sources || {}, names = srcs && srcs.length ? srcs : Object.keys(S), upd = null, probs = [], open = !!(st.market && st.market.open);
  names.forEach(function (n) {
    var s = S[n]; if (!s) return;
    if (s.last_ok_ms && (upd === null || s.last_ok_ms > upd)) upd = s.last_ok_ms;
    if (s.ok === false) probs.push(s.last_ok_ms ? n + ' stale since ' + hms(s.last_ok_ms) + ': ' + s.error : 'no data from ' + n + ': ' + s.error);
    else if (s.stale && s.error) probs.push(n + ': ' + s.error);
  });
  var age = upd === null ? Infinity : now - upd, limit = open ? 5 * 60000 : 11 * 60000;
  var text = upd === null ? 'Last updated: never (no data yet)' : 'Last updated ' + hms(upd) + ' (Chicago time)';
  if (age > limit) probs.unshift('data older than ' + Math.round(limit / 60000) + ' minutes' + (open ? ' in market hours' : ''));
  return { level: probs.length ? 'warn' : 'ok', updated: upd, text: text, why: probs.length ? probs.join(' · ') : 'Fresh. Market ' + (open ? 'open: accounts every 60 s' : 'closed: every 5 min') + '.' };
};
L.judge = function (srcs) { return L.hosted ? L.judgeStatus(L.status, srcs) : null; };

/* ---------- messages from the host ---------- */
function stamp(st, names) { var s = st && st.sources || {}; return names.map(function (n) { return s[n] && s[n].changed_ms || 0; }).join('|'); }
function onStatus(st) {
  var first = !L.hosted; L.hosted = true; L.status = st; L.at = Date.now();
  if (!decided) { decided = true; readyFns.splice(0).forEach(function (f) { f(true); }); }
  watchers.forEach(function (w) { var k = stamp(st, w.srcs); if (!first && w.last !== null && k !== w.last) { try { w.fn(); } catch (e) { /* page code */ } } w.last = k; });
  listeners.forEach(function (f) { try { f(st); } catch (e) { /* page code */ } });
}
if (W) W.addEventListener('message', function (e) {
  var d = e.data; if (!d || e.source !== host()) return;
  if (d.type === 'fb-live-status') onStatus(d.status || null);
  else if (d.type === 'fb-live-file' && pend[d.id]) { var p = pend[d.id]; delete pend[d.id]; clearTimeout(p.t); p.res(d); }
});

L.ready = function () {
  if (decided) return Promise.resolve(L.hosted);
  return new Promise(function (res) { readyFns.push(res); });
};
if (W) setTimeout(function () { if (!decided) { decided = true; readyFns.splice(0).forEach(function (f) { f(false); }); } }, 2500);

/* a Response-like answer, so the pages' own reading code stays as it was */
function answer(d) {
  var status = d.ok ? 200 : d.status || 500;
  return { ok: status >= 200 && status < 300, status: status, headers: { get: function () { return null; } }, text: function () { return Promise.resolve(d.text || ''); } };
}
L.fetch = function (url, init) {
  var path = L.map(url), h = host();
  if (!L.hosted || !path || !h) return fetch(url, init);
  return new Promise(function (res, rej) {
    var id = ++seq, t = setTimeout(function () { delete pend[id]; rej(new Error('timeout')); }, 30000);
    pend[id] = { res: function (d) { res(answer(d)); }, t: t };
    if (init && init.signal) init.signal.addEventListener('abort', function () { if (pend[id]) { delete pend[id]; clearTimeout(t); var e = new Error('aborted'); e.name = 'AbortError'; rej(e); } });
    try { h.postMessage({ type: 'fb-live-get', id: id, path: path }, '*'); } catch (e) { delete pend[id]; clearTimeout(t); rej(e); }
  });
};
L.watch = function (srcs, fn) { watchers.push({ srcs: srcs, fn: fn, last: L.status ? stamp(L.status, srcs) : null }); };
L.onStatus = function (fn) { listeners.push(fn); };

root.FBLive = L;
if (typeof module !== 'undefined' && module.exports) module.exports = L;
})(typeof window !== 'undefined' ? window : this);
