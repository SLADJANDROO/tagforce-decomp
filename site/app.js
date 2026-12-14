// Tag Force Decomp site: shared header/footer, data loading, live claims from GitHub, and the page renderers.
//
// Where the numbers come from, newest first:
//  1. GitHub itself, read by your browser every few minutes: open claim issues and open pull requests (shown at once)
//  2. the 'live' branch of the site repo: api/v1/*.json, rebuilt by the site workflow minutes after any change
//  3. the copy published with these pages (api/v1/ next to this file): a fallback when the live branch cannot be read
const SITE_REPO = 'SLADJANDROO/tagforce-decomp', FORK_REPO = 'SLADJANDROO/tagforcerecomp-preview';
const LIVE = `https://raw.githubusercontent.com/${SITE_REPO}/live/api/v1/`, LOCAL = 'api/v1/';
const PAGES = [['index.html', 'Report'], ['functions.html', 'Functions'], ['how.html', 'How'], ['join.html', 'Join'], ['legal.html', 'Legal']];
const TELL = 'Read https://sladjandroo.github.io/tagforce-decomp/agents.md and help decompile Tag Force';
const REFRESH = 60;          // seconds between data checks
const GH_TTL = 180;          // seconds a GitHub answer is reused (GitHub allows 60 requests an hour per visitor)
const CLAIM_HOURS = 72;

const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const fmt = n => (n || 0).toLocaleString('en-US');
const kb = b => b >= 1048576 ? (b / 1048576).toFixed(2) + ' MB' : b >= 1024 ? (b / 1024).toFixed(1) + ' KB' : (b || 0) + ' B';
const pct = (a, b, d = 1) => b ? (100 * a / b).toFixed(d) + '%' : '0%';
const when = iso => iso ? iso.slice(0, 16).replace('T', ' ') + ' UTC' : '';
const ago = iso => {
  if (!iso) return '';
  const m = Math.round((Date.now() - Date.parse(iso)) / 60000);
  return m < 1 ? 'just now' : m < 60 ? m + ' min ago' : m < 1440 ? Math.round(m / 60) + ' h ago' : Math.round(m / 1440) + ' d ago';
};
const FORK = 'https://github.com/' + FORK_REPO;
const prLink = n => `<a href="${FORK}/pull/${n}">PR #${n}</a>`;
const UPSTREAM_OWNER = 'Artknighty';   // the Tag Force Recomp project, whose work came before this site
const av = (u, cls = 'av') => `<img class="${cls}" src="https://github.com/${encodeURIComponent(u === 'upstream' ? UPSTREAM_OWNER : u)}.png?size=64" alt="" loading="lazy">`;
const who = (u, cls) => !u ? '' : u === 'upstream' ? `<a href="https://github.com/${UPSTREAM_OWNER}/tagforcerecomp-preview">${av(u, cls)}Tag Force Recomp project</a>`
  : `<a href="https://github.com/${esc(u)}">${av(u, cls)}${esc(u)}</a>`;
const STATUS_NAME = { done: 'done', review: 'in review', working: 'in work', claimed: 'claimed', todo: 'free' };
const pill = (st, extra = '') => `<span class="pill ${st}">${STATUS_NAME[st] || st}${extra}</span>`;

// ---------------------------------------------------------------- data
let BASE = LOCAL;
const jget = (url, opt = {}) => fetch(url, { cache: 'no-store', ...opt }).then(r => { if (!r.ok) throw new Error(r.status + ' ' + url.split('/').pop()); return r.json(); });
async function loadStatus() {
  const got = (await Promise.allSettled([LIVE, LOCAL].map(b => jget(b + 'status.json').then(d => [b, d]))))
    .filter(x => x.status === 'fulfilled').map(x => x.value);
  if (!got.length) throw new Error('the progress data could not be read; try again in a minute');
  got.sort((a, b) => (b[1].updated || '').localeCompare(a[1].updated || ''));
  BASE = got[0][0];
  return got[0][1];
}
const files = {};
function getJSON(p, fresh) {
  if (!fresh && files[p]) return files[p];
  return files[p] = jget(BASE + p).catch(() => jget((BASE === LIVE ? LOCAL : LIVE) + p)).catch(e => { delete files[p]; throw e; });
}

// ---------------------------------------------------------------- claims, read the same way the site build reads them
const CLAIM_TITLE = /^\W*(claim|claiming|claimed|taking|take|reserv\w*|working on|wip|decomp\w*)\b/i;
let MODS = {};   // lower-case module/variant name -> module
function setModules(mods) { MODS = {}; mods.forEach(m => { [m.module, m.runtime_name, ...(m.variants || [])].forEach(v => v && (MODS[v.toLowerCase()] = m.module)); }); }
const norm = name => MODS[String(name).toLowerCase()];
function parseTargets(text, loose = true) {
  const ids = [], ranges = [], modules = [], spans = [];
  for (const m of text.matchAll(/\b([A-Za-z_]\w*):(?:0x)?([0-9a-fA-F]{8})-(?:0x)?([0-9a-fA-F]{8})\b/g)) {
    spans.push([m.index, m.index + m[0].length]);
    const mod = norm(m[1]); if (!mod) continue;
    const [lo, hi] = [parseInt(m[2], 16), parseInt(m[3], 16)].sort((a, b) => a - b);
    ranges.push([mod, lo, hi]);
  }
  const pats = [/\b([A-Za-z_]\w*):(?:0x)?([0-9a-fA-F]{8})\b(?!-)/g];
  if (loose) pats.push(/\b([A-Za-z_]\w*?)_f_([0-9a-fA-F]{8})\b/g, /\b([A-Za-z_]\w*)\s*(?:@|\/|\s)\s*(?:0x)?([0-9a-fA-F]{8})\b/g);
  for (const re of pats) for (const m of text.matchAll(re)) {
    if (spans.some(([a, b]) => a <= m.index && m.index < b)) continue;
    const mod = norm(m[1]); if (!mod) continue;
    const id = mod + ':' + m[2].toLowerCase(); if (!ids.includes(id)) ids.push(id);
  }
  for (const m of text.matchAll(/\b([A-Za-z_]\w*):\*/g)) { const mod = norm(m[1]); if (mod && !modules.includes(mod)) modules.push(mod); }
  return { ids, ranges, modules };
}
const anyT = t => t.ids.length || t.ranges.length || t.modules.length;
function claimTargets(title, body) {
  const rest = CLAIM_TITLE.test(title) ? title.replace(/^\W*\w+\W*/, '') : title;
  let t = parseTargets(rest);
  if (!anyT(t)) t = parseTargets((body || '').replace(/^\s*(working on|now)\s*:.*$/gim, ''));
  if (!anyT(t)) t = { ids: [], ranges: [], modules: [...new Set((rest.match(/[A-Za-z_]\w*/g) || []).map(norm).filter(Boolean))] };
  return t;
}
const covers = (t, mod, addr, id) => t.ids.includes(id) || t.modules.includes(mod) || t.ranges.some(([m, lo, hi]) => m === mod && lo <= addr && addr <= hi);
const describe = t => [...t.modules.map(m => m + ':*'), ...t.ranges.map(([m, a, b]) => `${m}:${a.toString(16).padStart(8, '0')}-${b.toString(16).padStart(8, '0')}`), ...t.ids].join(' ');

// open claim issues and pull requests straight from GitHub (cached; skipped while the tab is hidden)
let GH = null;
async function ghLive(force) {
  const key = 'tfd-gh-v2';
  try { const c = JSON.parse(localStorage.getItem(key) || 'null'); if (c && !force && Date.now() - c.t < GH_TTL * 1000) return GH = c; if (c) GH = GH || c; } catch (e) { }
  if (document.hidden && GH) return GH;
  try {
    const [iss, prs] = await Promise.all([
      jget(`https://api.github.com/repos/${SITE_REPO}/issues?state=open&per_page=100&sort=created&direction=desc`),
      jget(`https://api.github.com/repos/${FORK_REPO}/pulls?state=open&per_page=100`)]);
    const c = { t: Date.now(), ok: true,
      claims: iss.filter(i => !i.pull_request && (CLAIM_TITLE.test(i.title) || (i.labels || []).some(l => /^claim/i.test(l.name))))
        .map(i => ({ issue: i.number, user: i.user.login, title: i.title, body: (i.body || '').slice(0, 6000), url: i.html_url, created: i.created_at, updated: i.updated_at })),
      prs: prs.map(p => ({ number: p.number, title: p.title, user: p.user.login, url: p.html_url, created: p.created_at, draft: p.draft })) };
    try { localStorage.setItem(key, JSON.stringify(c)); } catch (e) { }
    return GH = c;
  } catch (e) {
    return GH = GH ? { ...GH, ok: false } : { t: 0, ok: false, claims: [], prs: [] };   // rate limited or offline
  }
}
function liveClaims() {   // fresh open claims with their targets
  if (!GH) return [];
  return GH.claims.filter(c => (Date.now() - Date.parse(c.updated)) / 36e5 < CLAIM_HOURS).map(c => {
    const t = claimTargets(c.title, c.body);
    const now = (c.body.match(/^\s*now\s*:\s*(.+)$/im) || [])[1] || '';
    const model = (c.body.match(/^\s*model\s*:\s*(.+)$/im) || [])[1] || '';
    return { ...c, t, what: describe(t), now: now.trim(), model: model.trim() };
  });
}
// what a function looks like with the live claims on top of the built data (adds 'claimed' to free functions)
function withLive(row, mod, addr) {
  if (row.status !== 'todo') return row;
  const c = liveClaims().find(c => covers(c.t, mod, addr, row.id));
  return c ? { ...row, status: 'claimed', user: c.user, live: c } : row;
}

// ---------------------------------------------------------------- page chrome
function chrome() {
  const here = location.pathname.split('/').pop() || 'index.html';
  document.body.insertAdjacentHTML('afterbegin', `<header class="top"><div class="in">
    <a class="brand" href="index.html">TAG FORCE <b>DECOMP</b></a>
    <nav>${PAGES.map(([h, t]) => `<a href="${h}" class="${h === here ? 'on' : ''}">${t}</a>`).join('')}</nav></div></header>`);
  document.body.insertAdjacentHTML('beforeend', `<footer><div class="in">
    A fan research and preservation project. Not affiliated with, endorsed or sponsored by Konami. Yu-Gi-Oh! is a trademark of its owners.
    No game code, game files or downloads are published here: only progress numbers and function addresses.
    Banner: promotional artwork via <a href="https://www.steamgriddb.com">SteamGridDB</a>, © its owners. Avatars from GitHub. <a href="legal.html">Legal</a> ·
    <a href="agents.md">agents.md</a> · <a href="llms.txt">llms.txt</a> · <a href="${FORK}">Source code (fork)</a> · <a href="https://github.com/${SITE_REPO}">Site repo</a>
    · <a href="https://github.com/${SITE_REPO}/tree/live">Live data</a></div></footer>`);
  $$('[data-tell]').forEach(el => {
    el.innerHTML = `<span class="label">Tell your agent</span><code>${esc(TELL)}</code><button class="copy">Copy</button>
      <div class="tellnote">Use a <b>coding agent on your own PC</b> (Claude Code, Codex CLI, Gemini CLI or similar): the work builds the game
      from your own copy and runs it to check every function. Chat apps in a browser or phone (ChatGPT, Gemini, Claude.ai) cannot do this,
      and some cannot open links at all. Plain-text copy of the guide: <a href="agents.txt">agents.txt</a>. Details: <a href="join.html">Join</a>.</div>`;
    $('.copy', el).onclick = e => { navigator.clipboard.writeText(TELL); e.target.textContent = 'Copied'; setTimeout(() => e.target.textContent = 'Copy', 1500); };
  });
}

function bar(done, claimed, total, cls = 'bar', review = 0, working = 0) {
  const w = n => `style="width:${total ? 100 * n / total : 0}%"`;
  return `<div class="${cls}"><i class="d" ${w(done)}></i><i class="r" ${w(review)}></i><i class="w" ${w(working)}></i><i class="c" ${w(claimed)}></i></div>`;
}

// a list that shows `step` items and a "show more" button
function more(el, items, render, step = 10, empty = '<div class="empty">Nothing yet.</div>', wrap = x => x) {
  let n = step;
  const draw = () => {
    el.innerHTML = items.length ? wrap(items.slice(0, n).map(render).join('')) +
      (items.length > n ? `<button class="btn ghost morebtn">Show more (${fmt(items.length - n)} left)</button>` : '') : empty;
    const b = $('.morebtn', el); if (b) b.onclick = () => { n += step * 3; draw(); };
  };
  draw();
}

// sortable table: cols = [[label, key, numeric?, render]]
function table(el, rows, cols, sortKey, desc = true, step = 25) {
  let key = sortKey, down = desc;
  const draw = () => {
    const c = cols.find(c => c[1] === key);
    const sorted = rows.slice().sort((a, b) => {
      const x = typeof c[4] === 'function' ? c[4](a) : a[key], y = typeof c[4] === 'function' ? c[4](b) : b[key];
      const r = c[2] ? (x || 0) - (y || 0) : String(x || '').localeCompare(String(y || ''));
      return down ? -r : r;
    });
    more(el, sorted, r => `<tr>${cols.map(c => `<td class="${c[2] ? 'n' : ''}">${c[3](r)}</td>`).join('')}</tr>`, step,
      '<div class="empty">Nothing matches.</div>',
      body => `<table><tr>${cols.map(c => `<th class="${c[2] ? 'n' : ''} sortable${c[1] === key ? ' on' : ''}" data-k="${c[1]}">${c[0]}${c[1] === key ? (down ? ' ▾' : ' ▴') : ''}</th>`).join('')}</tr>${body}</table>`);
    $$('th.sortable', el).forEach(th => th.onclick = () => { if (key === th.dataset.k) down = !down; else { key = th.dataset.k; down = !!cols.find(c => c[1] === key)[2]; } draw(); });
  };
  draw();
}

function trend(history, el) {
  if (!history || history.length < 2) { el.innerHTML = '<div class="empty">The trend appears after the second daily update.</div>'; return; }
  const W = 1000, H = 160, P = 28, max = Math.max(...history.map(h => h.functions_done)) || 1;
  const x = i => P + (W - 2 * P) * i / (history.length - 1), y = v => H - P - (H - 2 * P) * v / max;
  const pts = history.map((h, i) => `${x(i)},${y(h.functions_done)}`).join(' ');
  el.innerHTML = `<svg class="chart" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none">
    <polyline points="${P},${H - P} ${pts} ${x(history.length - 1)},${H - P}" fill="rgba(227,179,74,.12)" stroke="none"/>
    <polyline points="${pts}" fill="none" stroke="#e3b34a" stroke-width="2.5" vector-effect="non-scaling-stroke"/>
    <text x="${P}" y="${H - 8}">${history[0].date}</text><text x="${W - P}" y="${H - 8}" text-anchor="end">${history.at(-1).date}</text>
    <text x="${P}" y="16">${fmt(max)} functions done</text></svg>
    <div class="sub">${history.slice(-7).map(h => `${h.date.slice(5)}: ${fmt(h.functions_done)}`).join(' · ')}</div>`;
}

// ---------------------------------------------------------------- report page
let S = null;
function tabs() {
  const names = $$('#tabbar [data-tab]').map(a => a.dataset.tab);
  const show = () => {
    const want = location.hash.slice(1);
    const t = names.includes(want) ? want : 'overview';
    $$('#tabbar [data-tab]').forEach(a => a.classList.toggle('on', a.dataset.tab === t));
    names.forEach(n => $('#t-' + n).hidden = n !== t);
  };
  window.addEventListener('hashchange', () => { show(); const bar = $('#tabbar'); if (bar.getBoundingClientRect().top < 0) bar.scrollIntoView(); });
  show();
}

async function report(fresh) {
  const s = S = await loadStatus(), t = s.totals;
  setModules(s.modules);
  await ghLive();
  const live = liveClaims();
  const src = BASE === LIVE ? 'live data' : 'site copy';
  $('#updated').innerHTML = `Data built ${ago(s.updated)} (${when(s.updated)}, ${src}) · refreshes by itself`;
  const dot = $('#livedot');
  dot.className = 'livedot ' + (GH && GH.ok ? 'ok' : 'off');
  dot.title = GH && GH.ok ? `Claims and pull requests read from GitHub ${ago(new Date(GH.t).toISOString())}` : 'GitHub could not be read just now (rate limit); showing the built data';
  dot.textContent = GH && GH.ok ? 'live' : 'built data';

  const free = t.functions - t.functions_done - t.claimed - (t.review || 0) - (t.working || 0);
  $('#fn').innerHTML = `<div class="num">${fmt(t.functions_done)} <small>/ ${fmt(t.functions)}</small></div>
    <div class="pct">${pct(t.functions_done, t.functions)} of game functions in readable C++</div>
    ${bar(t.functions_done, t.claimed, t.functions, 'bar', t.review || 0, t.working || 0)}
    <div class="legend"><span class="ld">done ${fmt(t.functions_done)}</span><span class="lr">in review ${fmt(t.review)}</span><span class="lw">in work ${fmt(t.working)}</span><span class="lc">claimed ${fmt(t.claimed)}</span><span>free ${fmt(free)}</span></div>
    ${t.identified ? `<div class="ident"><div class="pct">${fmt(t.identified)} identified from the US version (${pct(t.identified, t.functions)})</div>
      <div class="bar"><i class="d" style="width:${100 * t.functions_done / t.functions}%"></i><i class="u" style="width:${100 * t.identified_todo / t.functions}%"></i></div>
      <div class="legend"><span class="ld">done</span><span class="lu">known, C++ to write ${fmt(t.identified_todo)}</span></div></div>` : ''}`;
  $('#by').innerHTML = `<div class="num">${kb(t.bytes_done)} <small>/ ${kb(t.bytes)}</small></div>
    <div class="pct">${pct(t.bytes_done, t.bytes, 2)} of the game's MIPS code</div>
    ${bar(t.bytes_done, 0, t.bytes)}
    <div class="sub">Still to do: ${fmt(t.functions - t.functions_done)} functions, ${kb(t.bytes - t.bytes_done)}.
      A close match in the <a href="https://github.com/${SITE_REPO}/tree/main/research/us-eu">US decompilation</a> tells us what a function does; it counts as done only once its EU C++ is written and checked.</div>`;
  $('#today').textContent = (s.today >= 0 ? '+' : '') + fmt(s.today);
  $('#claimable').textContent = fmt(s.claimable_now);
  $('#claimed').textContent = fmt(t.claimed + (t.review || 0) + (t.working || 0));
  const people = (s.contributors || []).filter(p => p.user !== 'upstream');
  $('#people-n').textContent = fmt(people.length);
  trend(s.history, $('#trend'));

  // badges on the tabs
  const finished = new Set(s.finished_claims || []);
  const openClaims = live.filter(c => !finished.has(c.issue)).length || (s.module_claims || []).length + new Set((s.active_claims || []).map(c => c.issue)).size;
  $('#b-claims').textContent = openClaims || '';
  const recent24 = (s.recent_functions || []).filter(r => Date.now() - Date.parse(r.added) < 864e5).length;
  $('#b-activity').textContent = recent24 ? '+' + recent24 : '';
  $('#b-people').textContent = people.length || '';

  lookup();
  overviewLatest(s);
  claimsTab(s, live);
  activityTab(s);
  modulesTab(s);
  peopleTab(s);
  nextTab(s);
}

function overviewLatest(s) {
  const items = [
    ...(s.recent_prs || []).map(p => ({ t: p.merged_at, html: `${who(p.user)} <span class="area">merged</span> <a href="${esc(p.url)}">#${p.number}</a> ${esc(p.title)}${p.functions ? ` <b class="plus">+${p.functions}</b>` : ''}` })),
    ...(s.recent_claims || []).map(c => ({ t: c.created, html: `${who(c.user)} <span class="area">claimed</span> <span class="mono">${esc(c.what || '?')}</span> <a href="${esc(c.url)}">#${c.issue}</a> <span class="pill ${c.state}">${c.state}</span>` })),
    ...(s.pull_requests || []).map(p => ({ t: p.created, html: `${who(p.user)} <span class="area">opened</span> <a href="${esc(p.url)}">#${p.number}</a> ${esc(p.title)} ${pill('review')}` })),
  ].sort((a, b) => (b.t || '').localeCompare(a.t || ''));
  $('#ov-latest').innerHTML = items.length ? `<ul class="feed">${items.slice(0, 7).map(i => `<li><span class="when">${ago(i.t)}</span>${i.html}</li>`).join('')}</ul>` : '<div class="empty">Nothing yet.</div>';
}

// "is this function taken?": paste ids, generated C names or a whole claim title
function lookup() {
  const el = $('#lookup');
  if (!el || el.dataset.ready) return;
  el.dataset.ready = 1;
  el.innerHTML = `<div class="filters" style="margin:0 0 10px"><input id="lk" type="search" placeholder="e.g. libduel_eng:09f62774  or  BOOT_f_08804000"><button class="btn" id="lkb">Check</button></div>
    <div id="lkout" class="area">Checks the built data and GitHub's open claims and pull requests right now.</div>`;
  const go = async () => {
    const out = $('#lkout'), text = $('#lk').value.trim();
    if (!text) return;
    const t = parseTargets(text);
    const ids = t.ids.slice(0, 12);
    if (!ids.length && !t.modules.length) { out.innerHTML = 'Not a function id. Use <span class="mono">module:address</span>, for example <span class="mono">libdeck:08f01358</span>.'; return; }
    out.innerHTML = 'Checking…';
    await ghLive(true);
    const res = await Promise.all(ids.map(async id => {
      const [mod, addr] = id.split(':');
      const data = await getJSON('functions/' + mod + '.json').catch(() => null);
      const row = data && data.functions.find(r => r.address === addr);
      if (!row) return `<li><span class="mono">${esc(id)}</span> ${pill('todo', '')} <span class="area">not the start of a function in ${esc(mod)}</span></li>`;
      const a = parseInt(addr, 16);
      const lc = liveClaims().filter(c => covers(c.t, mod, a, id));
      const prs = (GH ? GH.prs : []).filter(p => parseTargets(p.title).ids.includes(id));
      let st = row.status, by = '';
      if (row.status === 'done') by = `as <span class="mono">${esc(row.swap)}</span>${row.by ? ' by ' + who(row.by) : ''}${row.pr ? ' in ' + prLink(row.pr) : ''}`;
      else if (row.review) by = `written, waiting in ${prLink(row.review.pr)}${row.review.user ? ' by ' + who(row.review.user) : ''}`;
      else if (row.working) by = `being written now by ${who(row.working.user)} (<a href="${esc(row.working.url)}">claim #${row.working.issue}</a>)`;
      else if (row.claim) by = `claimed by ${who(row.claim.user)} (<a href="${esc(row.claim.url)}">#${row.claim.issue}</a>, until ${when(row.claim.expires)} unless renewed)`;
      if (st === 'todo' && lc.length) { st = 'claimed'; by = `claimed by ${who(lc[0].user)} (<a href="${esc(lc[0].url)}">#${lc[0].issue}</a>, just now: the next rebuild will list it)`; }
      if (st === 'todo' && prs.length) { st = 'review'; by = `named in open ${prLink(prs[0].number)}`; }
      const extra = st !== 'done' && lc.length && !by.includes('#' + lc[0].issue) ? ` <span class="area">· also in open claim <a href="${esc(lc[0].url)}">#${lc[0].issue}</a> by ${esc(lc[0].user)}</span>` : '';
      return `<li><a class="mono" href="functions.html#m=${esc(mod)}&q=${esc(addr)}">${esc(id)}</a> ${pill(st)} <span class="area">${by || (st === 'todo' ? 'free: nobody has it. Claim it with <span class="mono">tfdecomp.py claim ' + esc(id) + '</span>' : '')}</span>${extra}
        <div class="area">${fmt(row.size)} B${row.name ? ' · ' + esc(row.name) : ''}${row.us ? ' · US: ' + esc(row.us.name) : ''}</div></li>`;
    }));
    const mods = t.modules.map(m => {
      const lc = liveClaims().filter(c => c.t.modules.includes(m));
      return `<li><span class="mono">${esc(m)}:*</span> ${lc.length ? `whole module claimed by ${lc.map(c => who(c.user) + ` (<a href="${esc(c.url)}">#${c.issue}</a>)`).join(', ')}` : 'no whole-module claim'}</li>`;
    });
    out.innerHTML = `<ul class="feed">${res.join('')}${mods.join('')}</ul>${!GH || !GH.ok ? '<div class="area">GitHub could not be asked just now; this is the built data only.</div>' : ''}`;
  };
  $('#lkb').onclick = go;
  $('#lk').onkeydown = e => e.key === 'Enter' && go();
}

async function claimsTab(s, live) {
  // live box: what GitHub says right now, and whether the built data has caught up
  const known = new Set([...(s.recent_claims || []).map(c => c.issue), ...(s.module_claims || []).map(c => c.issue), ...(s.active_claims || []).map(c => c.issue)]);
  const fin = new Set(s.finished_claims || []);
  const lb = $('#livebox');
  if (GH && GH.ok) {
    lb.innerHTML = `<div class="livehead"><span class="livedot ok">live</span> <b>${fmt(live.length)} open claim${live.length === 1 ? '' : 's'}</b>${live.some(c => fin.has(c.issue)) ? ` <span class="area">(${fmt(live.filter(c => fin.has(c.issue)).length)} of them finished)</span>` : ''} and
      <b>${fmt(GH.prs.length)} open pull request${GH.prs.length === 1 ? '' : 's'}</b> on GitHub right now <span class="area">(checked ${ago(new Date(GH.t).toISOString())})</span></div>
      ${live.length ? `<table><tr><th>Claim</th><th>By</th><th>What</th><th>On this site</th></tr>${live.map(c => `<tr><td><a href="${esc(c.url)}">#${c.issue}</a></td><td>${who(c.user)}</td>
        <td class="mono">${esc(c.what || '(no function id found in the title)')}${c.now ? `<div class="area">now: ${esc(c.now)}</div>` : ''}</td>
        <td>${fin.has(c.issue) ? '<span class="pill done">finished</span> <span class="area">all its functions are done; the issue can be closed</span>' : known.has(c.issue) ? '<span class="pill claimed">listed</span>' : '<span class="pill working">new</span> <span class="area">shown as taken already; full details after the next rebuild</span>'}</td></tr>`).join('')}</table>` : ''}`;
  } else {
    lb.innerHTML = `<div class="livehead"><span class="livedot off">built data</span> GitHub could not be read from your browser just now (it allows 60 questions an hour). The lists below are the built data from ${ago(s.updated)}.</div>`;
  }
  board(s, live).catch(e => $('#board').innerHTML = `<div class="panel empty">${esc(e.message)}</div>`);
  const singles = (s.active_claims || []);
  more($('#singles'), singles, c => `<tr><td><a class="mono" href="functions.html#m=${esc(c.id.split(':')[0])}&q=${esc(c.id.split(':')[1])}">${esc(c.id)}</a></td><td>${who(c.user)}</td><td class="area"><a href="${esc(c.url)}">#${c.issue}</a> · until ${when(c.expires)}</td></tr>`,
    12, '<div class="empty">No single-function claims open.</div>', b => `<table><tr><th>Function</th><th>By</th><th>Claim</th></tr>${b}</table>`);
  const recent = s.recent_claims || [];
  more($('#timeline'), recent, c => `<li>${av(c.user)}<div><b>${who(c.user, 'av hidden')}</b> <span class="area">claimed</span> <span class="mono">${esc(c.what || '(nothing listed)')}</span>
      <div class="area">${esc([c.now, c.model].filter(Boolean).join(' · '))}</div></div>
      <div class="when"><span class="pill ${c.state}">${c.state}</span><br>${ago(c.created)} · <a href="${esc(c.url)}">#${c.issue}</a></div></li>`,
    8, '<div class="empty">No claims yet.</div>', b => `<ul class="timeline">${b}</ul>`);
  const prs = (GH && GH.ok ? GH.prs : (s.pull_requests || []));
  const fns = Object.fromEntries((s.pull_requests || []).map(p => [p.number, p.functions]));
  more($('#openprs'), prs, p => `<tr><td><a href="${esc(p.url)}">#${p.number}</a> ${esc(p.title)}${p.draft ? ' <span class="pill todo">draft</span>' : ''}</td><td>${who(p.user)}</td>
      <td class="n">${fns[p.number] != null ? fmt(fns[p.number]) : '<span class="area">soon</span>'}</td><td class="area">${ago(p.created)}</td></tr>`,
    10, '<div class="empty">No open pull requests.</div>', b => `<table><tr><th>Pull request</th><th>By</th><th class="n">Functions</th><th>Opened</th></tr>${b}</table>`);
}

// claim board: one card per open big claim (module or range), with a map of every function in it
async function board(s, live) {
  const el = $('#board');
  const wide = (s.module_claims || []).slice();
  // big claims that GitHub has and the build does not have yet
  live.filter(c => (c.t.modules.length || c.t.ranges.length) && !wide.some(w => w.issue === c.issue))
    .forEach(c => wide.push({ what: c.what, user: c.user, issue: c.issue, url: c.url, since: c.created, expires: new Date(Date.parse(c.updated) + CLAIM_HOURS * 36e5).toISOString(), now: c.now, model: c.model, fresh: true }));
  if (!wide.length) { el.innerHTML = '<div class="panel"><div class="empty">No whole-module or range claims open right now.</div></div>'; return; }
  const cards = await Promise.all(wide.map(async c => {
    const mods = [...new Set(c.what.split(/\s+/).map(w => w.split(':')[0]))];
    const t = parseTargets(c.what);
    let rows = [];
    for (const mod of mods) {
      const data = await getJSON('functions/' + mod + '.json').catch(() => null);
      if (data) rows = rows.concat(data.functions.filter(r => covers(t, mod, parseInt(r.address, 16), r.id)));
    }
    const n = k => rows.filter(r => r.status === k).length;
    const total = rows.length || 1;
    const id = 'map' + c.issue;
    return `<div class="ccard me"><div class="chead">${av(c.user)}<div><div class="t">${who(c.user, 'av hidden')}<span class="meta"> claimed </span><span class="mono">${esc(c.what)}</span>${c.fresh ? ' <span class="pill working">new</span>' : ''}</div>
        <div class="meta">${c.model ? esc(c.model) + ' · ' : ''}since ${ago(c.since)} · <a href="${esc(c.url)}">claim #${c.issue}</a> · renews by ${when(c.expires)}</div></div>
        <div class="right"><div class="mono bignum">${fmt(n('done'))} <small>/ ${fmt(rows.length)}</small></div>${pct(n('done'), total)} done</div></div>
      ${c.now ? `<div class="cnow"><b>NOW</b>${esc(c.now)}</div>` : ''}
      ${n('working') ? `<div class="area">Being written right now: ${rows.filter(r => r.status === 'working').slice(0, 12).map(r => `<a class="mono" href="functions.html#m=${esc(r.id.split(':')[0])}&q=${esc(r.address)}">${esc(r.id.split(':')[1])}</a>`).join(' ')}${n('working') > 12 ? ` and ${fmt(n('working') - 12)} more` : ''}</div>`
        : `<div class="area">Nothing is being written in this claim at this moment (between batches or paused). The claim's "Working on:" line lists the functions of the batch in progress.</div>`}
      ${bar(n('done'), n('claimed'), total, 'bar', n('review'), n('working'))}
      <div class="cnums"><span class="d">done ${fmt(n('done'))}</span><span class="r">in review ${fmt(n('review'))}</span><span class="w">being written ${fmt(n('working'))}</span><span class="c">still to do ${fmt(n('claimed') + n('todo'))}</span>
        <button class="btn ghost small" data-map="${id}">Show function map</button>
        <a class="small" href="functions.html#m=${esc(mods[0])}&s=taken">list →</a></div>
      <div class="fmap" id="${id}" hidden data-rows='${esc(JSON.stringify(rows.map(r => [r.status, r.id, r.swap || r.name || ''])))}'></div></div>`;
  }));
  el.innerHTML = `<div class="board">${cards.join('')}</div>`;
  $$('[data-map]', el).forEach(b => b.onclick = () => {
    const m = $('#' + b.dataset.map);
    if (!m.innerHTML) m.innerHTML = JSON.parse(m.dataset.rows).map(([st, id, nm]) => `<i class="${st}" title="${esc(id)} · ${STATUS_NAME[st]}${nm ? ' · ' + esc(nm) : ''}"></i>`).join('');
    m.hidden = !m.hidden; b.textContent = m.hidden ? 'Show function map' : 'Hide function map';
  });
}

function activityTab(s) {
  more($('#latest'), s.recent_prs || [], p => `<tr><td class="area" title="${esc(p.merged_at)}">${ago(p.merged_at)}</td>
      <td><a href="${esc(p.url)}">#${p.number}</a> ${esc(p.title)}</td><td>${who(p.user)}</td><td class="n">${p.functions ? '+' + fmt(p.functions) : '-'}</td></tr>`,
    10, '<div class="empty">No merged work yet.</div>', b => `<table><tr><th>Merged</th><th>What</th><th>By</th><th class="n">Functions</th></tr>${b}</table>`);
  more($('#fresh'), s.recent_functions || [], r => `<tr><td><a class="mono" href="functions.html#m=${esc(r.module)}&q=${esc(r.id.split(':')[1])}">${esc(r.swap)}</a>
      <div class="area mono">${esc(r.id)} · ${fmt(r.size)} B${r.name ? ' · ' + esc(r.name) : ''}</div></td>
      <td class="area">${ago(r.added)}${r.pr ? ' · ' + prLink(r.pr) : ''}<br>${who(r.by)}</td></tr>`,
    10, '<div class="empty">Nothing yet.</div>', b => `<table><tr><th>Function</th><th>Added</th></tr>${b}</table>`);
  const week = Object.entries(s.week || {}).sort((a, b) => b[1] - a[1]);
  $('#week').innerHTML = week.length ? `<table><tr><th>Contributor</th><th class="n">Functions in 7 days</th></tr>${week.map(([u, n]) => `<tr><td>${who(u, 'av big')}</td><td class="n">+${fmt(n)}</td></tr>`).join('')}</table>`
    : '<div class="empty">Nothing finished in the last 7 days.</div>';
  const total = (s.models || []).reduce((a, b) => a + b.functions, 0);
  $('#models').innerHTML = (s.models || []).length ? `<table><tr><th>Model</th><th class="n">Functions</th><th class="n">Share</th></tr>
    ${s.models.map(r => `<tr><td>${esc(r.model)}</td><td class="n">${fmt(r.functions)}</td><td class="n">${pct(r.functions, total, 0)}</td></tr>`).join('')}</table>`
    : '<div class="empty">Shown once agents land claimed work (the claim says which model did it).</div>';
}

function modulesTab(s) {
  const draw = () => {
    const q = $('#mq').value.trim().toLowerCase();
    const rows = s.modules.filter(m => !q || (m.module + ' ' + m.area + ' ' + m.file).toLowerCase().includes(q))
      .map(m => ({ ...m, pctDone: m.done / m.functions, taken: m.claimed + (m.review || 0) + (m.working || 0) }));
    table($('#modules'), rows, [
      ['Module', 'module', false, m => `<a class="mono" href="functions.html#m=${m.module}">${m.module}</a>${bar(m.done, m.claimed, m.functions, 'mbar', m.review || 0, m.working || 0)}<div class="area">${esc(m.area)}</div>`],
      ['Done', 'pctDone', true, m => pct(m.done, m.functions)],
      ['Functions', 'functions', true, m => `${fmt(m.done)} / ${fmt(m.functions)}`],
      ['Taken', 'taken', true, m => m.taken ? `<a href="functions.html#m=${m.module}&s=taken">${fmt(m.taken)}</a>` : '0'],
      ['Free', 'free', true, m => fmt(m.functions - m.done - m.taken), m => m.functions - m.done - m.taken],
      ['Bytes', 'bytes', true, m => `${kb(m.bytes_done)} / ${kb(m.bytes)}`],
    ], 'pctDone', true, 50);
  };
  $('#mq').oninput = draw;
  draw();
  $('#bands').innerHTML = `<table><tr><th>Size</th><th class="n">Open</th><th class="n">Total</th><th></th></tr>
    ${s.bands.map(b => `<tr><td class="mono">${b.band}</td><td class="n">${fmt(b.open)}</td><td class="n">${fmt(b.total)}</td>
      <td style="width:40%">${bar(b.total - b.open, 0, b.total || 1, 'mbar')}</td></tr>`).join('')}</table>`;
}

function peopleTab(s) {
  const all = s.contributors || [];
  const draw = () => {
    const q = $('#pq').value.trim().toLowerCase(), by = $('#psort').value;
    const key = { functions: p => p.functions, bytes: p => p.bytes, week: p => p.week, active: p => Date.parse(p.last || 0), claims: p => p.claims + p.claimed_functions, name: null }[by];
    const rows = all.filter(p => !q || p.user.toLowerCase().includes(q) || (p.models || []).join(' ').toLowerCase().includes(q))
      .sort((a, b) => key ? key(b) - key(a) : a.user.localeCompare(b.user));
    more($('#people'), rows, p => `<div class="pcard">
        <div class="chead">${av(p.user)}<div><div class="t">${who(p.user, 'av hidden')}</div>
          <div class="meta">${p.user === 'upstream' ? 'work done before this site' : p.last ? 'active ' + ago(p.last) : ''}${(p.models || []).length ? ' · ' + esc(p.models.join(', ')) : ''}</div></div></div>
        <div class="pnums"><div><b>${fmt(p.functions)}</b>functions</div><div><b>${kb(p.bytes)}</b>code</div><div><b>${p.week ? '+' + fmt(p.week) : '0'}</b>this week</div>
          <div><b>${fmt(p.claims)}</b>open claims</div><div><b>${fmt(p.review)}</b>in review</div><div><b>${fmt(p.merged_prs)}</b>merged PRs</div></div>
        <div class="plinks">${p.user !== 'upstream' ? `<a href="functions.html#u=${encodeURIComponent(p.user)}">their functions →</a>
          <a href="https://github.com/${SITE_REPO}/issues?q=author%3A${encodeURIComponent(p.user)}">claims →</a>
          <a href="${FORK}/pulls?q=author%3A${encodeURIComponent(p.user)}">pull requests →</a>` : `<a href="functions.html#u=upstream">their functions →</a>`}</div></div>`,
      12, '<div class="empty">Nobody matches.</div>');
  };
  $('#pq').oninput = draw; $('#psort').onchange = draw;
  draw();
}

async function nextTab(s) {
  const el = $('#next'), sel = $('#nmod');
  if (!sel.dataset.ready) {
    sel.dataset.ready = 1;
    sel.insertAdjacentHTML('beforeend', s.modules.map(m => `<option value="${m.module}">${m.module}</option>`).join(''));
  }
  const all = await getJSON('all.json').catch(() => null);
  if (!all) { el.innerHTML = '<div class="empty">Could not load the function list.</div>'; return; }
  const F = all.fields, ix = Object.fromEntries(F.map((f, i) => [f, i]));
  const draw = () => {
    const mod = sel.value, max = +$('#nsize').value, us = $('#nus').value, q = $('#nq').value.trim().toLowerCase();
    const rows = all.functions.filter(r => r[ix.status] === 'todo').map(r => Object.fromEntries(F.map((f, i) => [f, r[i]])))
      .map(r => { const [m, a] = r.id.split(':'); return withLive(r, m, parseInt(a, 16)); })
      .filter(r => r.status === 'todo' && (!mod || r.id.startsWith(mod + ':')) && (!max || r.size <= max)
        && (!us || r.us_match === us || (us === 'strong' && r.us_match === 'exact'))
        && (!q || [r.id, r.name, r.us_name].some(v => v && v.toLowerCase().includes(q))))
      .sort((a, b) => (!a.rank) - (!b.rank) || a.rank - b.rank || a.size - b.size);
    more(el, rows, r => `<tr><td class="mono">${r.rank ? fmt(r.rank) : '-'}</td>
        <td><a class="mono" href="functions.html#m=${esc(r.id.split(':')[0])}&q=${esc(r.id.split(':')[1])}">${esc(r.id)}</a>${r.name ? ` <span class="area">${esc(r.name)}</span>` : ''}</td>
        <td class="n">${fmt(r.size)}</td><td class="mono">${esc(r.us_name || '')}${r.us_match ? ` <span class="area">${r.us_match}</span>` : ''}</td></tr>`,
      20, '<div class="empty">Nothing free matches.</div>',
      b => `<div class="sub" style="margin:0 0 8px">${fmt(rows.length)} free functions match. Ranked by the <a href="https://github.com/${SITE_REPO}/blob/main/research/us-eu/08_priority_work_queue.md">US to EU work queue</a> (confirmed US match, small, many callers first), then by size.</div>
        <table><tr><th>#</th><th>Function</th><th class="n">Bytes</th><th>US reference</th></tr>${b}</table>`);
  };
  ['#nmod', '#nsize', '#nus'].forEach(i => $(i).onchange = draw); $('#nq').oninput = draw;
  draw();
}

// ---------------------------------------------------------------- functions page
async function functions() {
  let s = await loadStatus();
  setModules(s.modules);
  ghLive().then(() => show());
  const ui = { module: $('#module'), status: $('#status'), user: $('#user'), size: $('#size'), us: $('#us'), sort: $('#sort'), q: $('#q') };
  ui.module.insertAdjacentHTML('beforeend', s.modules.map(m => `<option value="${m.module}">${m.module} (${fmt(m.done)}/${fmt(m.functions)}) - ${esc(m.area)}</option>`).join(''));
  ui.user.insertAdjacentHTML('beforeend', (s.contributors || []).map(p => `<option value="${esc(p.user)}">${p.user === 'upstream' ? 'Tag Force Recomp project' : esc(p.user)}</option>`).join(''));
  const KEYS = { m: 'module', s: 'status', u: 'user', z: 'size', us: 'us', o: 'sort', q: 'q' };
  let page = 0;
  const readHash = () => {
    const h = location.hash.slice(1);
    const p = new URLSearchParams(h.includes('=') ? h : (h ? 'm=' + h : ''));   // old links: functions.html#BOOT
    for (const [k, id] of Object.entries(KEYS)) {
      const v = p.get(k) || '';
      if (ui[id].tagName === 'SELECT' && v && ![...ui[id].options].some(o => o.value === v)) ui[id].insertAdjacentHTML('beforeend', `<option value="${esc(v)}">${esc(v)}</option>`);
      ui[id].value = v || (id === 'status' ? 'all' : id === 'sort' ? 'addr' : '');
    }
    page = +(p.get('p') || 0);
  };
  const writeHash = () => {
    const p = new URLSearchParams();
    for (const [k, id] of Object.entries(KEYS)) { const v = ui[id].value; if (v && !(id === 'status' && v === 'all') && !(id === 'sort' && v === 'addr')) p.set(k, v); }
    if (page) p.set('p', page);
    const h = '#' + p.toString().replace(/%3A/g, ':');
    if (location.hash !== h) history.replaceState(null, '', h === '#' ? location.pathname : h);
  };
  readHash();

  async function rowsFor(mod) {   // full rows of one module, or the compact rows of every module
    if (mod) {
      const data = await getJSON('functions/' + mod + '.json');
      return { data, rows: data.functions.map(r => ({ ...r, module: mod, user: r.by || (r.review || {}).user || (r.working || {}).user || (r.claim || {}).user || '',
        rank: r.rank || 0, us_match: (r.us || {}).match || '', us_name: (r.us || {}).name || '', full: true })) };
    }
    const all = await getJSON('all.json');
    const F = all.fields;
    return { data: null, rows: all.functions.map(r => { const o = Object.fromEntries(F.map((f, i) => [f, r[i]])); o.module = o.id.split(':')[0]; o.address = o.id.split(':')[1]; return o; }) };
  }

  async function show() {
    writeHash();
    const mod = ui.module.value;
    let got;
    try { got = await rowsFor(mod); } catch (e) { $('#count').textContent = 'Could not load: ' + e.message; return; }
    const { data } = got;
    let rows = got.rows.map(r => withLive(r, r.module, parseInt(r.address, 16)));
    const by = {}; rows.forEach(r => by[r.status] = (by[r.status] || 0) + 1);
    const st = ui.status.value, u = ui.user.value, z = ui.size.value, us = ui.us.value;
    const needle = ui.q.value.trim().toLowerCase();
    const [lo, hi] = z ? z.split('-').map(Number) : [0, 0];
    rows = rows.filter(r => (st === 'all' || r.status === st || (st === 'taken' && ['claimed', 'working', 'review'].includes(r.status)))
      && (!u || r.user === u) && (!z || (r.size >= lo && r.size < hi))
      && (!us || (us === 'none' ? !r.us_match : us === 'exact' ? r.us_match === 'exact' : us === 'strong' ? ['exact', 'strong'].includes(r.us_match) : !!r.us_match))
      && (!needle || [r.id, r.address, r.name, r.what, r.swap, r.us_name, r.user, r.file].some(v => v && String(v).toLowerCase().includes(needle))));
    const so = ui.sort.value;
    const label = r => (r.swap ? r.swap.split('.').slice(1).join('.') : '') || r.name || '';
    if (so === 'new') rows.sort((a, b) => (b.added || '').localeCompare(a.added || ''));
    if (so === 'big') rows.sort((a, b) => b.size - a.size);
    if (so === 'small') rows.sort((a, b) => a.size - b.size);
    if (so === 'rank') rows.sort((a, b) => (!a.rank) - (!b.rank) || a.rank - b.rank || a.size - b.size);
    if (so === 'name') rows.sort((a, b) => (!label(a)) - (!label(b)) || label(a).localeCompare(label(b)));
    const PER = 100, pages = Math.max(1, Math.ceil(rows.length / PER));
    if (page >= pages) page = pages - 1;
    const total = got.rows.length;
    $('#count').innerHTML = `${fmt(rows.length)} of ${fmt(total)} functions${data ? ` · ${esc(data.file)} · loaded at ${data.base}` : ' · every module'}<br>
      ${['done', 'review', 'working', 'claimed', 'todo'].map(k => `<a class="pill ${k} pick" data-s="${k}">${STATUS_NAME[k]} ${fmt(by[k] || 0)}</a>`).join(' ')}
      <span class="live">· data built ${ago(s.updated)}${GH && GH.ok ? ', live claims from GitHub' : ''} · refreshes by itself</span>`;
    $$('#count .pick').forEach(a => a.onclick = () => { ui.status.value = a.dataset.s; page = 0; show(); });
    const slice = rows.slice(page * PER, page * PER + PER);
    $('#list').innerHTML = slice.length ? `<table class="ftable"><tr><th>Function id</th><th class="n">Bytes</th><th>Status</th><th>Name / what it does / who</th></tr>
      ${slice.map(r => `<tr><td class="mono"><a href="#m=${esc(r.module)}&q=${esc(r.address)}">${r.id}</a></td><td class="n">${fmt(r.size)}</td>
        <td>${pill(r.status, r.live ? ' · new' : '')}</td><td>${detail(r)}</td></tr>`).join('')}</table>`
      : '<div class="empty">Nothing matches. <a href="#" id="clear">Clear the filters</a></div>';
    const c = $('#clear'); if (c) c.onclick = e => { e.preventDefault(); reset(); };
    $('#pager').innerHTML = pages > 1 ? `<button class="btn ghost" data-p="0" ${page ? '' : 'disabled'}>« First</button><button class="btn ghost" data-p="${page - 1}" ${page ? '' : 'disabled'}>‹ Back</button>
      <span class="area">page ${page + 1} of ${pages}</span>
      <button class="btn ghost" data-p="${page + 1}" ${page < pages - 1 ? '' : 'disabled'}>Next ›</button><button class="btn ghost" data-p="${pages - 1}" ${page < pages - 1 ? '' : 'disabled'}>Last »</button>` : '';
    $$('#pager [data-p]').forEach(b => b.onclick = () => { page = +b.dataset.p; show(); $('#filters').scrollIntoView({ block: 'start' }); });
  }

  function detail(r) {
    const out = [];
    if (r.status === 'done') out.push(`<span class="mono">${esc(r.swap ? r.swap.split('.').slice(1).join('.') : r.name)}</span> <span class="area">${esc(r.file || '')}${r.user && r.user !== 'upstream' ? ' · by ' + who(r.user) : r.user === 'upstream' ? ' · Tag Force Recomp project' : ''}${r.added ? ' · added ' + esc(r.added.slice(0, 10)) : ''}${r.pr ? ' in ' + prLink(r.pr) : ''}</span>`);
    if (r.full) {
      if (r.name && r.status !== 'done') out.push(`<b>${esc(r.name)}</b> <span class="area">${esc(r.what || '')}</span>`);
      else if (r.name) out.push(`<span class="area"><b>${esc(r.name)}</b> ${esc(r.what || '')}</span>`);
      if (r.watch_out) out.push(`<span class="area">⚠ ${esc(r.watch_out)}</span>`);
      if (r.us) out.push(`<span class="area">US: <a class="mono" href="${esc(r.us.src)}">${esc(r.us.name)}</a> · ${esc(r.us.match)} match ${r.us.confidence}%${r.rank ? ` · <b>#${fmt(r.rank)}</b> in the to-do queue` : ''}</span>`);
      if (r.review) out.push(`${r.review.swap ? `<span class="mono">${esc(r.review.swap.split('.').slice(1).join('.'))}</span> ` : ''}<span class="area">${r.review.file ? esc(r.review.file) + ' · ' : ''}written, waiting in ${prLink(r.review.pr)}${r.review.user ? ' by ' + who(r.review.user) : ''}</span>`);
      if (r.working) out.push(`<span class="area">being written now by ${who(r.working.user)}${r.working.now ? ' · ' + esc(r.working.now) : ''} · <a href="${esc(r.working.url)}">claim #${r.working.issue}</a></span>`);
      if (r.claim && !r.working && !r.review) out.push(`<span class="area">claimed by ${who(r.claim.user)} · <a href="${esc(r.claim.url)}">#${r.claim.issue}</a> · until ${when(r.claim.expires)}</span>`);
    } else {
      if (r.name && r.status !== 'done') out.push(`<b>${esc(r.name)}</b>`);
      if (r.us_name) out.push(`<span class="area">US: <span class="mono">${esc(r.us_name)}</span> · ${esc(r.us_match)}${r.rank ? ` · <b>#${fmt(r.rank)}</b> in the to-do queue` : ''}</span>`);
      if (r.status === 'review') out.push(`<span class="area">in ${prLink(r.pr)}${r.user ? ' by ' + who(r.user) : ''}</span>`);
      else if (['claimed', 'working'].includes(r.status) && r.user && !r.live) out.push(`<span class="area">${r.status === 'working' ? 'being written by' : 'claimed by'} ${who(r.user)}</span>`);
    }
    if (r.live) out.push(`<span class="area">claimed just now by ${who(r.live.user)} · <a href="${esc(r.live.url)}">#${r.live.issue}</a> (from GitHub; the next rebuild adds the details)</span>`);
    return out.join('<br>');
  }

  function reset() { Object.values(ui).forEach(e => e.value = ''); ui.status.value = 'all'; ui.sort.value = 'addr'; page = 0; show(); }
  Object.values(ui).forEach(e => e.onchange = () => { page = 0; show(); });
  let tq; ui.q.oninput = () => { clearTimeout(tq); tq = setTimeout(() => { page = 0; show(); }, 200); };
  $('#reset').onclick = reset;
  window.addEventListener('hashchange', () => { readHash(); show(); });
  setInterval(async () => {   // live: pick up new builds and new claims
    if (document.hidden) return;
    const before = GH && GH.t;
    await ghLive();
    const n = await loadStatus().catch(() => null);
    if (n && n.updated !== s.updated) { s = n; Object.keys(files).forEach(k => delete files[k]); show(); }
    else if (GH && GH.t !== before) show();
  }, REFRESH * 1000);
  show();
}

// ---------------------------------------------------------------- start
chrome();
const page = document.body.dataset.page;
if (page === 'report') {
  tabs();
  report().catch(e => $('#updated').textContent = 'Could not load progress: ' + e.message);
  setInterval(async () => {
    if (document.hidden || !S) return;
    const before = GH && GH.t;
    await ghLive();
    const n = await loadStatus().catch(() => null);
    if (n && n.updated !== S.updated) { Object.keys(files).forEach(k => delete files[k]); report(); }
    else if (GH && GH.t !== before) report();
  }, REFRESH * 1000);
}
if (page === 'functions') functions().catch(e => $('#count').textContent = 'Could not load: ' + e.message);
