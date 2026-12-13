// Shared header/footer and the page renderers. Data comes from api/v1/*.json, rebuilt by tools/build_site.py.
const API = 'api/v1/';
const PAGES = [['index.html', 'Report'], ['functions.html', 'Functions'], ['how.html', 'How'], ['join.html', 'Join'], ['legal.html', 'Legal']];
const TELL = 'Read https://sladjandroo.github.io/tagforce-decomp/agents.md and help decompile Tag Force';

const $ = (s, el = document) => el.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const fmt = n => n.toLocaleString('en-US');
const kb = b => b >= 1048576 ? (b / 1048576).toFixed(2) + ' MB' : b >= 1024 ? (b / 1024).toFixed(1) + ' KB' : b + ' B';
const pct = (a, b, d = 1) => b ? (100 * a / b).toFixed(d) + '%' : '0%';
const getJSON = p => fetch(API + p, { cache: 'no-cache' }).then(r => { if (!r.ok) throw new Error(p + ': ' + r.status); return r.json(); });

function chrome() {
  const here = location.pathname.split('/').pop() || 'index.html';
  document.body.insertAdjacentHTML('afterbegin', `<header class="top"><div class="in">
    <a class="brand" href="index.html">TAG FORCE <b>DECOMP</b></a>
    <nav>${PAGES.map(([h, t]) => `<a href="${h}" class="${h === here ? 'on' : ''}">${t}</a>`).join('')}</nav></div></header>`);
  document.body.insertAdjacentHTML('beforeend', `<footer><div class="in">
    A fan research and preservation project. Not affiliated with, endorsed or sponsored by Konami. Yu-Gi-Oh! is a trademark of its owners.
    No game code, game files or downloads are published here: only progress numbers and function addresses.
    Banner: promotional artwork via <a href="https://www.steamgriddb.com">SteamGridDB</a>, © its owners. Avatars from GitHub. <a href="legal.html">Legal</a> ·
    <a href="agents.md">agents.md</a> · <a href="llms.txt">llms.txt</a> · <a href="https://github.com/SLADJANDROO/tagforcerecomp-preview">Source code (fork)</a> · <a href="https://github.com/SLADJANDROO/tagforce-decomp">Site repo</a></div></footer>`);
  document.querySelectorAll('[data-tell]').forEach(el => {
    el.innerHTML = `<span class="label">Tell your agent</span><code>${esc(TELL)}</code><button class="copy">Copy</button>
      <div class="tellnote">Use a <b>coding agent on your own PC</b> (Claude Code, Codex CLI, Gemini CLI or similar): the work builds the game
      from your own copy and runs it to check every function. Chat apps in a browser or phone (ChatGPT, Gemini, Claude.ai) cannot do this,
      and some cannot open links at all. Plain-text copy of the guide: <a href="agents.txt">agents.txt</a>. Details: <a href="join.html">Join</a>.</div>`;
    $('.copy', el).onclick = e => { navigator.clipboard.writeText(TELL); e.target.textContent = 'Copied'; setTimeout(() => e.target.textContent = 'Copy', 1500); };
  });
}

function bar(done, claimed, total, cls = 'bar', review = 0, working = 0) {
  const w = n => `style="width:${100 * n / total}%"`;
  return `<div class="${cls}"><i class="d" ${w(done)}></i><i class="r" ${w(review)}></i><i class="w" ${w(working)}></i><i class="c" ${w(claimed)}></i></div>`;
}
const REFRESH = 60;   // seconds: pages re-read the data so new work shows without reloading
const FORK = 'https://github.com/SLADJANDROO/tagforcerecomp-preview';
const prLink = n => `<a href="${FORK}/pull/${n}">PR #${n}</a>`;
const ago = iso => { const m = Math.round((Date.now() - Date.parse(iso)) / 60000);
  return m < 1 ? 'just now' : m < 60 ? m + ' min ago' : m < 1440 ? Math.round(m / 60) + ' h ago' : Math.round(m / 1440) + ' d ago'; };
const UPSTREAM_OWNER = 'Artknighty';   // the Tag Force Recomp project, whose work came before this site
const av = (u, cls = 'av') => `<img class="${cls}" src="https://github.com/${encodeURIComponent(u === 'upstream' ? UPSTREAM_OWNER : u)}.png?size=64" alt="" loading="lazy">`;
const who = (u, cls) => u === 'upstream' ? `<a href="https://github.com/${UPSTREAM_OWNER}/tagforcerecomp-preview">${av(u, cls)}Tag Force Recomp project</a>`
  : `<a href="https://github.com/${esc(u)}">${av(u, cls)}${esc(u)}</a>`;

function trend(history, el) {
  if (!history || history.length < 2) { el.innerHTML = '<div class="empty">The trend appears after the second daily update.</div>'; return; }
  const W = 1000, H = 180, P = 28, max = Math.max(...history.map(h => h.bytes_done)) || 1;
  const x = i => P + (W - 2 * P) * i / (history.length - 1), y = v => H - P - (H - 2 * P) * v / max;
  const pts = history.map((h, i) => `${x(i)},${y(h.bytes_done)}`).join(' ');
  el.innerHTML = `<svg class="chart" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none">
    <polyline points="${P},${H - P} ${pts} ${x(history.length - 1)},${H - P}" fill="rgba(227,179,74,.12)" stroke="none"/>
    <polyline points="${pts}" fill="none" stroke="#e3b34a" stroke-width="2.5" vector-effect="non-scaling-stroke"/>
    <text x="${P}" y="${H - 8}">${history[0].date}</text><text x="${W - P}" y="${H - 8}" text-anchor="end">${history.at(-1).date}</text>
    <text x="${P}" y="16">${kb(max)} matched</text></svg>`;
}

async function report() {
  const s = await getJSON('status.json'), t = s.totals;
  $('#updated').textContent = 'Updated ' + s.updated.replace('T', ' ').replace('+00:00', ' UTC');
  $('#fn').innerHTML = `<div class="num">${fmt(t.functions_done)} <small>/ ${fmt(t.functions)}</small></div>
    <div class="pct">${pct(t.functions_done, t.functions)} of game functions in readable C++</div>
    ${bar(t.functions_done, t.claimed, t.functions, 'bar', t.review || 0, t.working || 0)}
    <div class="legend"><span class="ld">done ${fmt(t.functions_done)}</span><span class="lr">in review ${fmt(t.review || 0)}</span><span class="lw">in work now ${fmt(t.working || 0)}</span><span class="lc">claimed ${fmt(t.claimed)}</span><span>free ${fmt(t.functions - t.functions_done - t.claimed - (t.review || 0) - (t.working || 0))}</span></div>
    ${t.identified ? `<div class="ident"><div class="pct">${fmt(t.identified)} identified from the US version (${pct(t.identified, t.functions)})</div>
      <div class="bar"><i class="d" style="width:${100 * t.functions_done / t.functions}%"></i><i class="u" style="width:${100 * t.identified_todo / t.functions}%"></i></div>
      <div class="legend"><span class="ld">done ${fmt(t.functions_done)}</span><span class="lu">known, C++ to write ${fmt(t.identified_todo)}</span></div>
      <div class="sub">A close match in the <a href="https://github.com/SLADJANDROO/tagforce-decomp/tree/main/research/us-eu">US decompilation</a> tells us what the function does. It counts as done only once its EU C++ is written and checked.</div></div>` : ''}`;
  $('#by').innerHTML = `<div class="num">${kb(t.bytes_done)} <small>/ ${kb(t.bytes)}</small></div>
    <div class="pct">${pct(t.bytes_done, t.bytes, 2)} of the game's MIPS code</div>
    ${bar(t.bytes_done, 0, t.bytes)}
    <div class="sub">Still to do: ${fmt(t.functions - t.functions_done)} functions, ${kb(t.bytes - t.bytes_done)}.</div>`;
  $('#today').textContent = (s.today >= 0 ? '+' : '') + fmt(s.today);
  $('#claimable').textContent = fmt(s.claimable_now);
  $('#claimed').textContent = fmt(t.claimed + (t.review || 0) + (t.working || 0));

  $('#modules').innerHTML = `<table><tr><th>Module</th><th>What it is</th><th class="n">Done</th><th class="n">Functions</th><th class="n">Bytes</th></tr>
    ${s.modules.slice().sort((a, b) => b.done / b.functions - a.done / a.functions || b.bytes - a.bytes).map(m => `<tr>
      <td><a class="mono" href="functions.html#${m.module}">${m.module}</a>${bar(m.done, m.claimed, m.functions, 'mbar', m.review || 0, m.working || 0)}</td>
      <td class="area">${esc(m.area)}</td><td class="n">${pct(m.done, m.functions)}</td>
      <td class="n">${fmt(m.done)} / ${fmt(m.functions)}</td><td class="n">${kb(m.bytes_done)} / ${kb(m.bytes)}</td></tr>`).join('')}</table>`;

  $('#leaders').innerHTML = s.leaderboard.length ? `<table><tr><th>#</th><th>Contributor</th><th class="n">Functions</th><th class="n">Bytes</th></tr>
    ${s.leaderboard.map((r, i) => `<tr><td class="mono">${i + 1}</td><td>${r.user === 'upstream' ? who('upstream', 'av big') + ' <span class="area">(before this site)</span>' : who(r.user, 'av big')}</td><td class="n">${fmt(r.functions)}</td><td class="n">${kb(r.bytes)}</td></tr>`).join('')}</table>` : '<div class="empty">No one yet.</div>';
  $('#models').innerHTML = s.models.length ? `<table><tr><th>Model</th><th class="n">Functions</th><th class="n">Share</th></tr>
    ${s.models.map(r => `<tr><td>${esc(r.model)}</td><td class="n">${fmt(r.functions)}</td><td class="n">${pct(r.functions, s.models.reduce((a, b) => a + b.functions, 0), 0)}</td></tr>`).join('')}</table>`
    : '<div class="empty">Shown once agents land claimed work (the claim says which model did it).</div>';
  $('#bands').innerHTML = `<table><tr><th>Size</th><th class="n">Open</th><th class="n">Total</th><th></th></tr>
    ${s.bands.map(b => `<tr><td class="mono">${b.band}</td><td class="n">${fmt(b.open)}</td><td class="n">${fmt(b.total)}</td>
      <td style="width:40%">${bar(b.total - b.open, 0, b.total || 1, 'mbar')}</td></tr>`).join('')}</table>`;
  const wide = s.module_claims || [], prs = s.open_prs || [];
  $('#claims').innerHTML = (wide.length || s.active_claims.length || prs.length) ? `<table><tr><th>What</th><th>By</th><th>Now</th></tr>
    ${wide.map(c => `<tr><td class="mono"><a href="functions.html#${esc(c.what.split(':')[0])}">${esc(c.what)}</a></td><td>${who(c.user)} <a class="area" href="${esc(c.url)}">claim</a>${c.model ? `<div class="area">${esc(c.model)}</div>` : ''}</td>
      <td>${esc(c.now || 'claimed')}<div class="area">until ${c.expires.slice(0, 16).replace('T', ' ')} unless renewed</div></td></tr>`).join('')}
    ${s.active_claims.slice(0, 30).map(c => `<tr><td class="mono">${esc(c.id)}</td><td>${who(c.user)} <a class="area" href="${esc(c.url)}">claim</a></td><td class="area">until ${c.expires.slice(0, 16).replace('T', ' ')}</td></tr>`).join('')}
    </table>${prs.length ? `<div class="sub">Waiting for review: ${prs.map(prLink).join(', ')}</div>` : ''}`
    : '<div class="empty">No open claims right now.</div>';
  trend(s.history, $('#trend'));
  board(s).catch(() => {});
  const week = Object.entries(s.week || {}).sort((a, b) => b[1] - a[1]);
  $('#latest').innerHTML = (s.recent_prs || []).length ? `<table><tr><th>Merged</th><th>What</th><th>By</th><th class="n">Functions</th></tr>
    ${s.recent_prs.slice(0, 10).map(p => `<tr><td class="area" title="${esc(p.merged_at)}">${ago(p.merged_at)}</td>
      <td><a href="${esc(p.url)}">#${p.number}</a> ${esc(p.title)}</td><td>${who(p.user)}</td><td class="n">${p.functions ? '+' + fmt(p.functions) : '-'}</td></tr>`).join('')}</table>
    ${week.length ? `<div class="sub">This week: ${week.map(([u, n]) => `${who(u)} +${fmt(n)}`).join(' · ')}</div>` : ''}`
    : '<div class="empty">No merged work yet.</div>';
  $('#fresh').innerHTML = (s.recent_functions || []).length ? `<table><tr><th>Function</th><th>Added</th></tr>
    ${s.recent_functions.slice(0, 14).map(r => `<tr><td><a class="mono" href="functions.html#${esc(r.module)}">${esc(r.swap)}</a>
      <div class="area mono">${esc(r.id)} · ${fmt(r.size)} B${r.name ? ' · ' + esc(r.name) : ''}</div></td>
      <td class="area">${ago(r.added)}${r.pr ? ' · ' + prLink(r.pr) : ''}<br>${who(r.by)}</td></tr>`).join('')}</table>`
    : '<div class="empty">Nothing yet.</div>';
  const next = await getJSON('claimable.json').catch(() => null);
  if (next && $('#next')) $('#next').innerHTML = `<table><tr><th>#</th><th>Function</th><th class="n">Bytes</th><th>US reference</th></tr>
    ${next.functions.slice(0, 15).map(r => `<tr><td class="mono">${r.rank ? fmt(r.rank) : '-'}</td>
      <td><a class="mono" href="functions.html#${esc(r.module)}">${esc(r.id)}</a>${r.name ? ` <span class="area">${esc(r.name)}</span>` : ''}</td>
      <td class="n">${fmt(r.size)}</td><td class="mono">${esc(r.us_name || '')}</td></tr>`).join('')}</table>
    <div class="sub">Ranked by the <a href="https://github.com/SLADJANDROO/tagforce-decomp/blob/main/research/us-eu/08_priority_work_queue.md">US to EU work queue</a>: confirmed US match, small, many callers first.</div>`;
}

// claim board: one card per open big claim (with a map of every function in it) and the latest claims
async function board(s) {
  const el = $('#board'); if (!el) return;
  const wide = s.module_claims || [], recent = s.recent_claims || [];
  const cards = await Promise.all(wide.map(async c => {
    const mod = c.what.split(':')[0];
    const data = await getJSON('functions/' + mod + '.json').catch(() => null);
    const rows = (data ? data.functions : []).filter(r => r.status !== 'todo' || r.claim);
    const n = k => rows.filter(r => r.status === k).length;
    const total = data ? data.functions.length : 0;
    return `<div class="ccard me"><div class="chead">${av(c.user)}<div><div class="t">${who(c.user, 'av hidden')}<span class="meta"> claimed </span><a class="mono" href="functions.html#${esc(mod)}">${esc(c.what)}</a></div>
        <div class="meta">${c.model ? esc(c.model) + ' · ' : ''}since ${ago(c.since)} · <a href="${esc(c.url)}">claim #${c.issue}</a></div></div>
        <div class="right"><div class="mono" style="font-size:20px;color:var(--text)">${fmt(n('done'))} <small style="color:var(--dim)">/ ${fmt(total)}</small></div>${pct(n('done'), total)} done · renews by ${c.expires.slice(0, 16).replace('T', ' ')}</div></div>
      ${c.now ? `<div class="cnow"><b>NOW</b>${esc(c.now)}</div>` : ''}
      <div class="cnums"><span class="d">done ${fmt(n('done'))}</span><span class="r">in review ${fmt(n('review'))}</span><span class="w">being written ${fmt(n('working'))}</span><span class="c">still to do ${fmt(n('claimed'))}</span></div>
      <div class="fmap">${(data ? data.functions : []).map(r => `<i class="${r.status}" title="${esc(r.id)} · ${r.status}${r.swap ? ' · ' + esc(r.swap) : r.name ? ' · ' + esc(r.name) : ''}"></i>`).join('')}</div></div>`;
  }));
  const single = (s.active_claims || []).length ? `<div class="ccard"><div class="meta" style="margin-bottom:8px">Single-function claims</div>
    ${s.active_claims.map(c => `<span class="pill claimed" style="margin:0 6px 6px 0;display:inline-block">${esc(c.id)}</span> ${who(c.user)}`).join('<br>')}</div>` : '';
  const tl = recent.length ? `<div class="ccard"><div class="meta" style="margin-bottom:4px">Latest claims</div><ul class="timeline">
    ${recent.slice(0, 10).map(c => `<li>${av(c.user)}<div><b>${who(c.user, 'av hidden')}</b> <span class="area">claimed</span> <span class="mono">${esc(c.what || '(nothing listed)')}</span>
      <div class="area">${c.now ? esc(c.now) : ''}${c.model ? (c.now ? ' · ' : '') + esc(c.model) : ''}</div></div>
      <div class="when"><span class="pill ${c.state}">${c.state}</span><br>${ago(c.created)} · <a href="${esc(c.url)}">#${c.issue}</a></div></li>`).join('')}</ul></div>` : '';
  el.innerHTML = `<div class="board">${cards.join('') || '<div class="panel"><div class="empty">No big claims open right now.</div></div>'}${single}${tl}</div>`;
}

async function functions() {
  const s = await getJSON('status.json');
  const sel = $('#module'), q = $('#q'), st = $('#status'), out = $('#list'), cnt = $('#count'), so = $('#sort');
  sel.innerHTML = s.modules.map(m => `<option value="${m.module}">${m.module} (${m.done}/${m.functions}) - ${esc(m.area)}</option>`).join('');
  let cache = {};
  async function show() {
    const mod = sel.value; location.hash = mod;
    const data = cache[mod] ||= await getJSON('functions/' + mod + '.json');
    const by = {}; data.functions.forEach(r => by[r.status] = (by[r.status] || 0) + 1);
    const needle = q.value.trim().toLowerCase();
    const rows = data.functions.filter(r => (st.value === 'all' || r.status === st.value) &&
      (!needle || [r.id, r.address, r.name, r.what, r.swap, r.us && r.us.name].some(v => v && String(v).toLowerCase().includes(needle))));
    if (so && so.value === 'new') rows.sort((a, b) => (b.added || '').localeCompare(a.added || ''));
    if (so && so.value === 'big') rows.sort((a, b) => b.size - a.size);
    cnt.innerHTML = `${fmt(rows.length)} of ${fmt(data.functions.length)} functions · ${esc(data.file)} · loaded at ${data.base}<br>
      <span class="pill done">done ${fmt(by.done || 0)}</span> <span class="pill review">in review ${fmt(by.review || 0)}</span>
      <span class="pill working">in work now ${fmt(by.working || 0)}</span> <span class="pill claimed">claimed ${fmt(by.claimed || 0)}</span>
      <span class="pill todo">free ${fmt(by.todo || 0)}</span> <span class="live">· updated ${esc(s.updated.slice(0, 16).replace('T', ' '))} UTC, refreshes every minute</span>`;
    out.innerHTML = `<table><tr><th>Function id</th><th class="n">Bytes</th><th>Status</th><th>Name / what it does</th></tr>
      ${rows.slice(0, 1500).map(r => `<tr><td class="mono">${r.id}</td><td class="n">${fmt(r.size)}</td>
        <td><span class="pill ${r.status}">${{ review: 'in review', working: 'in work' }[r.status] || r.status}</span></td>
        <td>${r.swap ? `<span class="mono">${esc(r.swap.split('.').slice(1).join('.'))}</span> <span class="area">${esc(r.file || '')}${r.by && r.by !== 'upstream' ? ' · by ' + who(r.by) : ''}${r.added ? ' · added ' + esc(r.added.slice(0, 10)) : ''}${r.pr ? ' in ' + prLink(r.pr) : ''}</span><br>` : ''}
        ${r.name ? `<b>${esc(r.name)}</b> <span class="area">${esc(r.what || '')}</span>` : ''}
        ${r.us ? `<div class="area">US: <a class="mono" href="${esc(r.us.src)}">${esc(r.us.name)}</a> · ${esc(r.us.match)} match ${r.us.confidence}%${r.rank ? ` · <b>#${fmt(r.rank)}</b> in the to-do queue` : ''}</div>` : ''}
        ${r.review ? `<span class="mono">${esc(r.review.swap.split('.').slice(1).join('.'))}</span> <span class="area">${esc(r.review.file)} · written, waiting in ${prLink(r.review.pr)}</span>` : ''}
        ${r.working ? `<span class="area">being written now by ${who(r.working.user)}${r.working.now ? ' · ' + esc(r.working.now) : ''}</span>` : ''}
        ${r.claim && !r.working && !r.review ? `<span class="area">claimed by ${who(r.claim.user)}</span>` : ''}</td></tr>`).join('')}</table>
      ${rows.length > 1500 ? '<div class="empty">Showing the first 1,500. Narrow the search.</div>' : ''}`;
  }
  const want = location.hash.slice(1);
  if (want && s.modules.some(m => m.module === want)) sel.value = want;
  [sel, st, so].forEach(e => e && (e.onchange = show)); q.oninput = show;
  setInterval(async () => {   // live: pick up new builds of the data
    const n = await getJSON('status.json').catch(() => null);
    if (n && n.updated !== s.updated) { s.updated = n.updated; cache = {}; show(); }
  }, REFRESH * 1000);
  window.onhashchange = () => { const h = location.hash.slice(1); if (h !== sel.value && s.modules.some(m => m.module === h)) { sel.value = h; show(); } };
  show();
}

chrome();
const page = document.body.dataset.page;
if (page === 'report') {
  report().catch(e => $('#updated').textContent = 'Could not load progress: ' + e.message);
  let seen = null;
  setInterval(async () => {
    const n = await getJSON('status.json').catch(() => null);
    if (n && seen && n.updated !== seen) report();
    if (n) seen = n.updated;
  }, REFRESH * 1000);
}
if (page === 'functions') functions().catch(e => $('#count').textContent = 'Could not load: ' + e.message);
