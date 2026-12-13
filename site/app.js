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
    No game code, assets or downloads are published here: only progress numbers and function addresses. <a href="legal.html">Legal</a> ·
    <a href="agents.md">agents.md</a> · <a href="llms.txt">llms.txt</a> · <a href="https://github.com/SLADJANDROO/tagforcerecomp-preview">Source code (fork)</a> · <a href="https://github.com/SLADJANDROO/tagforce-decomp">Site repo</a></div></footer>`);
  document.querySelectorAll('[data-tell]').forEach(el => {
    el.innerHTML = `<span class="label">Tell your agent</span><code>${esc(TELL)}</code><button class="copy">Copy</button>`;
    $('.copy', el).onclick = e => { navigator.clipboard.writeText(TELL); e.target.textContent = 'Copied'; setTimeout(() => e.target.textContent = 'Copy', 1500); };
  });
}

function bar(done, claimed, total, cls = 'bar') {
  return `<div class="${cls}"><i class="d" style="width:${100 * done / total}%"></i><i class="c" style="width:${100 * claimed / total}%"></i></div>`;
}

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
    ${bar(t.functions_done, t.claimed, t.functions)}
    <div class="legend"><span class="ld">done ${fmt(t.functions_done)}</span><span class="lc">claimed ${fmt(t.claimed)}</span><span>to do ${fmt(t.functions - t.functions_done - t.claimed)}</span></div>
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
  $('#claimed').textContent = fmt(t.claimed);

  $('#modules').innerHTML = `<table><tr><th>Module</th><th>What it is</th><th class="n">Done</th><th class="n">Functions</th><th class="n">Bytes</th></tr>
    ${s.modules.slice().sort((a, b) => b.done / b.functions - a.done / a.functions || b.bytes - a.bytes).map(m => `<tr>
      <td><a class="mono" href="functions.html#${m.module}">${m.module}</a>${bar(m.done, m.claimed, m.functions, 'mbar')}</td>
      <td class="area">${esc(m.area)}</td><td class="n">${pct(m.done, m.functions)}</td>
      <td class="n">${fmt(m.done)} / ${fmt(m.functions)}</td><td class="n">${kb(m.bytes_done)} / ${kb(m.bytes)}</td></tr>`).join('')}</table>`;

  $('#leaders').innerHTML = s.leaderboard.length ? `<table><tr><th>#</th><th>Contributor</th><th class="n">Functions</th><th class="n">Bytes</th></tr>
    ${s.leaderboard.map((r, i) => `<tr><td class="mono">${i + 1}</td><td>${r.user === 'upstream' ? 'Tag Force Recomp project <span class="area">(before this site)</span>' :
      `<a href="https://github.com/${esc(r.user)}">${esc(r.user)}</a>`}</td><td class="n">${fmt(r.functions)}</td><td class="n">${kb(r.bytes)}</td></tr>`).join('')}</table>` : '<div class="empty">No one yet.</div>';
  $('#models').innerHTML = s.models.length ? `<table><tr><th>Model</th><th class="n">Functions</th><th class="n">Share</th></tr>
    ${s.models.map(r => `<tr><td>${esc(r.model)}</td><td class="n">${fmt(r.functions)}</td><td class="n">${pct(r.functions, s.models.reduce((a, b) => a + b.functions, 0), 0)}</td></tr>`).join('')}</table>`
    : '<div class="empty">Shown once agents land claimed work (the claim says which model did it).</div>';
  $('#bands').innerHTML = `<table><tr><th>Size</th><th class="n">Open</th><th class="n">Total</th><th></th></tr>
    ${s.bands.map(b => `<tr><td class="mono">${b.band}</td><td class="n">${fmt(b.open)}</td><td class="n">${fmt(b.total)}</td>
      <td style="width:40%">${bar(b.total - b.open, 0, b.total || 1, 'mbar')}</td></tr>`).join('')}</table>`;
  $('#claims').innerHTML = s.active_claims.length ? `<table><tr><th>Function</th><th>By</th><th>Until</th></tr>
    ${s.active_claims.slice(0, 30).map(c => `<tr><td class="mono">${esc(c.id)}</td><td><a href="${esc(c.url)}">${esc(c.user)}</a></td><td class="area">${c.expires.slice(0, 16).replace('T', ' ')}</td></tr>`).join('')}</table>`
    : '<div class="empty">No open claims right now.</div>';
  trend(s.history, $('#trend'));
  const next = await getJSON('claimable.json').catch(() => null);
  if (next && $('#next')) $('#next').innerHTML = `<table><tr><th>#</th><th>Function</th><th class="n">Bytes</th><th>US reference</th></tr>
    ${next.functions.slice(0, 15).map(r => `<tr><td class="mono">${r.rank ? fmt(r.rank) : '-'}</td>
      <td><a class="mono" href="functions.html#${esc(r.module)}">${esc(r.id)}</a>${r.name ? ` <span class="area">${esc(r.name)}</span>` : ''}</td>
      <td class="n">${fmt(r.size)}</td><td class="mono">${esc(r.us_name || '')}</td></tr>`).join('')}</table>
    <div class="sub">Ranked by the <a href="https://github.com/SLADJANDROO/tagforce-decomp/blob/main/research/us-eu/08_priority_work_queue.md">US to EU work queue</a>: confirmed US match, small, many callers first.</div>`;
}

async function functions() {
  const s = await getJSON('status.json');
  const sel = $('#module'), q = $('#q'), st = $('#status'), out = $('#list'), cnt = $('#count');
  sel.innerHTML = s.modules.map(m => `<option value="${m.module}">${m.module} (${m.done}/${m.functions}) - ${esc(m.area)}</option>`).join('');
  const cache = {};
  async function show() {
    const mod = sel.value; location.hash = mod;
    const data = cache[mod] ||= await getJSON('functions/' + mod + '.json');
    const needle = q.value.trim().toLowerCase();
    const rows = data.functions.filter(r => (st.value === 'all' || r.status === st.value) &&
      (!needle || [r.id, r.address, r.name, r.what, r.swap, r.us && r.us.name].some(v => v && String(v).toLowerCase().includes(needle))));
    cnt.textContent = `${fmt(rows.length)} of ${fmt(data.functions.length)} functions · ${data.file} · loaded at ${data.base}`;
    out.innerHTML = `<table><tr><th>Function id</th><th class="n">Bytes</th><th>Status</th><th>Name / what it does</th></tr>
      ${rows.slice(0, 1500).map(r => `<tr><td class="mono">${r.id}</td><td class="n">${fmt(r.size)}</td>
        <td><span class="pill ${r.status}">${r.status}</span></td>
        <td>${r.swap ? `<span class="mono">${esc(r.swap.split('.').slice(1).join('.'))}</span> <span class="area">${esc(r.file || '')}${r.by && r.by !== 'upstream' ? ' · by ' + esc(r.by) : ''}</span><br>` : ''}
        ${r.name ? `<b>${esc(r.name)}</b> <span class="area">${esc(r.what || '')}</span>` : ''}
        ${r.us ? `<div class="area">US: <a class="mono" href="${esc(r.us.src)}">${esc(r.us.name)}</a> · ${esc(r.us.match)} match ${r.us.confidence}%${r.rank ? ` · <b>#${fmt(r.rank)}</b> in the to-do queue` : ''}</div>` : ''}
        ${r.claim ? `<span class="area">claimed by <a href="${esc(r.claim.url)}">${esc(r.claim.user)}</a></span>` : ''}</td></tr>`).join('')}</table>
      ${rows.length > 1500 ? '<div class="empty">Showing the first 1,500. Narrow the search.</div>' : ''}`;
  }
  const want = location.hash.slice(1);
  if (want && s.modules.some(m => m.module === want)) sel.value = want;
  [sel, st].forEach(e => e.onchange = show); q.oninput = show;
  window.onhashchange = () => { const h = location.hash.slice(1); if (h !== sel.value && s.modules.some(m => m.module === h)) { sel.value = h; show(); } };
  show();
}

chrome();
const page = document.body.dataset.page;
if (page === 'report') report().catch(e => $('#updated').textContent = 'Could not load progress: ' + e.message);
if (page === 'functions') functions().catch(e => $('#count').textContent = 'Could not load: ' + e.message);
