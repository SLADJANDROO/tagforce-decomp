"""Build the website's data (site/api/v1/*.json) from:
  - data/functions_index.json   every game function (offset + size), made once by build_index.py
  - data/names.json             plain-English names from the Reverse Engineering Library
  - one or more source trees    their decomp/ folders say which functions are done (scan_swaps.py)
  - GitHub issues               open "claim" issues say who is working on what (single functions, ranges or a whole module,
                                plus a 'Working on:' line in the body for the functions being written right now)
  - open pull requests          --pr <number>=<path> trees: their new swaps show as "in review"

Usage:  python build_site.py --tree upstream=<path> --tree fork=<path> [--repo owner/name] [--no-history]
Runs in GitHub Actions every few hours (see .github/workflows/site.yml); it also works offline (no claims).
"""
import argparse
import csv
import datetime as dt
import json
import os
import re
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
import scan_swaps  # noqa: E402

CLAIM_HOURS = 72
BANDS = [(0, 32, 'under 32 B'), (32, 200, '32-200 B'), (200, 600, '200-600 B'), (600, 2048, '600 B-2 KB'), (2048, 1 << 30, '2 KB and up')]
ID_RE = re.compile(r'\b([A-Za-z_]\w*):(?:0x)?([0-9a-fA-F]{8})\b(?!-)')
RANGE_RE = re.compile(r'\b([A-Za-z_]\w*):(?:0x)?([0-9a-fA-F]{8})-(?:0x)?([0-9a-fA-F]{8})\b')
MODULE_RE = re.compile(r'\b([A-Za-z_]\w*):\*')


def parse_targets(text):
    """'BOOT:08804000' (one function), 'BOOT:08804000-0880a000' (a range, both ends included) or 'BOOT:*' (a whole module)."""
    ids = ['%s:%s' % (m.group(1), m.group(2).lower()) for m in ID_RE.finditer(text)]
    ranges = [(m.group(1), int(m.group(2), 16), int(m.group(3), 16)) for m in RANGE_RE.finditer(text)]
    modules = [m.group(1) for m in MODULE_RE.finditer(text)]
    return ids, ranges, modules


def matches(targets, module, addr, fid):
    ids, ranges, modules = targets
    return fid in ids or module in modules or any(module == m and lo <= addr <= hi for m, lo, hi in ranges)


def github(path, token):
    url = 'https://api.github.com' + path
    out = []
    while url:
        req = urllib.request.Request(url, headers={'Accept': 'application/vnd.github+json', 'User-Agent': 'tagforce-decomp-site'})
        if token:
            req.add_header('Authorization', 'Bearer ' + token)
        with urllib.request.urlopen(req, timeout=30) as r:
            out += json.load(r)
            m = re.search(r'<([^>]+)>;\s*rel="next"', r.headers.get('Link', ''))
            url = m.group(1) if m else None
    return out


def load_claims(repo, token):
    """Every issue whose title starts with 'claim:', e.g. 'claim: libdeck:08f01358 libdeck:08f013d4'. Body may say 'Model: <name>'.
    (Titles, not labels: people outside the repo cannot set labels on their issues.)"""
    if not repo:
        return []
    try:
        issues = github('/repos/%s/issues?state=all&per_page=100' % repo, token)
    except Exception as e:  # offline or rate limited: the site still builds
        print('claims not loaded:', e, file=sys.stderr)
        return []
    out = []
    for i in issues:
        if 'pull_request' in i or not re.match(r'\s*claim:', i['title'], re.I):
            continue
        body = i.get('body') or ''
        targets = parse_targets(i['title'])
        ids = targets[0]
        model = re.search(r'(?im)^\s*model:\s*(.+)$', body)
        working = re.search(r'(?im)^\s*working on:\s*(.+)$', body)
        now_line = re.search(r'(?im)^\s*now:\s*(.+)$', body)
        out.append({'number': i['number'], 'user': i['user']['login'], 'state': i['state'], 'ids': ids, 'targets': targets,
                    'working': parse_targets(working.group(1)) if working else ([], [], []),
                    'now': now_line.group(1).strip()[:200] if now_line else '', 'wide': bool(targets[1] or targets[2]),
                    'updated': i['updated_at'], 'created': i['created_at'], 'url': i['html_url'],
                    'labels': [l['name'] for l in i['labels']], 'model': model.group(1).strip()[:60] if model else ''})
    return out


FORK = 'SLADJANDROO/tagforcerecomp-preview'


def load_merged_prs(token, with_files_since=None):
    """Merged pull requests of the fork, newest first; files listed for those merged after with_files_since (ISO time)."""
    try:
        pulls = github('/repos/%s/pulls?state=closed&sort=updated&direction=desc&per_page=100' % FORK, token)
    except Exception as e:
        print('pull requests not loaded:', e, file=sys.stderr)
        return []
    out = []
    for p in pulls:
        if not p.get('merged_at'):
            continue
        r = {'number': p['number'], 'title': p['title'], 'user': p['user']['login'], 'merged_at': p['merged_at'], 'url': p['html_url']}
        if with_files_since is not None and p['merged_at'] > with_files_since:
            try:
                r['files'] = [f['filename'] for f in github('/repos/%s/pulls/%d/files?per_page=100' % (FORK, p['number']), token)]
            except Exception:
                r['files'] = []
        out.append(r)
    return sorted(out, key=lambda r: r['merged_at'], reverse=True)


US_GOOD = {'EXACT_LAYOUT': 'exact', 'STRONG_EQUIVALENT': 'strong', 'PROBABLE': 'probable'}


def load_us_reference():
    """US decomp partner of each EU function and its place in the ranked work queue, from research/us-eu (GPL-3.0 facts)."""
    ref, rank = {}, {}
    base = os.path.join(ROOT, 'research', 'us-eu')
    cw = os.path.join(base, '04_function_crosswalk.csv')
    if os.path.exists(cw):
        for r in csv.DictReader(open(cw, encoding='utf-8')):
            fid, cls = r['eu_function_id'], r['match_class']
            if not fid or cls not in US_GOOD:
                continue
            conf = int(r['confidence'] or 0)
            if fid not in ref or conf > ref[fid]['confidence']:
                ref[fid] = {'name': r['us_name'], 'match': US_GOOD[cls], 'confidence': conf,
                            'src': r['provenance'], 'file': r['us_source_file']}
    q = os.path.join(base, '08_priority_work_queue.csv')
    if os.path.exists(q):
        for i, r in enumerate(csv.DictReader(open(q, encoding='utf-8'))):
            rank.setdefault(r['eu_function_id'], i + 1)
    return ref, rank


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tree', action='append', default=[], help='label=path of a source tree with decomp/')
    ap.add_argument('--repo', default=os.environ.get('GITHUB_REPOSITORY', ''), help='owner/name that holds the claim issues')
    ap.add_argument('--pr', action='append', default=[], help='number=path of an open pull request tree with decomp/')
    ap.add_argument('--no-history', action='store_true')
    ap.add_argument('--out', default=os.path.join(ROOT, 'site', 'api', 'v1'))
    a = ap.parse_args()
    now = dt.datetime.now(dt.timezone.utc)

    idx = json.load(open(os.path.join(ROOT, 'data', 'functions_index.json')))
    names = json.load(open(os.path.join(ROOT, 'data', 'names.json'), encoding='utf-8'))
    us_ref, rank = load_us_reference()
    variant_of = {}   # runtime/variant name -> module entry
    for m in idx['modules']:
        for v in m['variants']:
            variant_of[v] = m

    # done = registered swaps in any tree (first tree listed wins the credit "source")
    done = {}
    for spec in a.tree:
        label, path = spec.split('=', 1)
        swaps, problems = scan_swaps.scan(path)
        for p in problems:
            print('warning: could not read offset of %s in %s (%s)' % (p['name'], p['file'], p['offset_expr']), file=sys.stderr)
        for s in swaps:
            m = variant_of.get(s['module'])
            if not m:
                continue
            key = (m['module'], s['offset'])
            done.setdefault(key, {'swap': s['name'], 'file': s['file'], 'source': label})

    # in review = swaps in an open pull request that are not on master yet
    review = {}
    for spec in a.pr:
        num, path = spec.split('=', 1)
        try:
            swaps, _ = scan_swaps.scan(path)
        except Exception as e:
            print('warning: PR %s not scanned: %s' % (num, e), file=sys.stderr)
            continue
        for s in swaps:
            m = variant_of.get(s['module'])
            if m and (m['module'], s['offset']) not in done:
                review.setdefault((m['module'], s['offset']), {'pr': int(num), 'swap': s['name'], 'file': s['file']})

    claims = load_claims(a.repo, os.environ.get('GITHUB_TOKEN') or os.environ.get('GH_TOKEN'))
    active, credit = {}, {}
    for c in sorted(claims, key=lambda c: c['number']):
        age_h = (now - dt.datetime.fromisoformat(c['updated'].replace('Z', '+00:00'))).total_seconds() / 3600
        for fid in c['ids']:
            if c['state'] == 'open' and age_h < CLAIM_HOURS and fid not in active:
                active[fid] = {'user': c['user'], 'issue': c['number'], 'url': c['url'], 'since': c['created'],
                               'expires': (dt.datetime.fromisoformat(c['updated'].replace('Z', '+00:00')) + dt.timedelta(hours=CLAIM_HOURS)).isoformat()}
            credit.setdefault(fid, (c['user'], c['model']))
    # claims of ranges or whole modules, newest last; open and fresh only
    wide = [c for c in sorted(claims, key=lambda c: c['number']) if c['state'] == 'open' and (c['wide'] or any(c['working']))
            and (now - dt.datetime.fromisoformat(c['updated'].replace('Z', '+00:00'))).total_seconds() / 3600 < CLAIM_HOURS]
    def claim_info(c):
        return {'user': c['user'], 'issue': c['number'], 'url': c['url'], 'since': c['created'],
                'expires': (dt.datetime.fromisoformat(c['updated'].replace('Z', '+00:00')) + dt.timedelta(hours=CLAIM_HOURS)).isoformat()}
    module_claims = []
    for c in wide:
        what = [t + ':*' for t in c['targets'][2]] + ['%s:%08x-%08x' % r for r in c['targets'][1]] + c['targets'][0]
        module_claims.append({'what': ' '.join(what), **claim_info(c), 'now': c['now'], 'model': c['model']})
    # newest claim author gets the credit when a function is claimed more than once and then lands
    for c in sorted(claims, key=lambda c: c['number']):
        for fid in c['ids']:
            if c['state'] == 'closed':
                credit[fid] = (c['user'], c['model'])

    # when each function was first seen done, by which pull request and person (data/first_seen.json, kept in git)
    fs_path = os.path.join(ROOT, 'data', 'first_seen.json')
    first_seen = json.load(open(fs_path)) if os.path.exists(fs_path) else {}
    token = os.environ.get('GITHUB_TOKEN') or os.environ.get('GH_TOKEN')
    since = (now - dt.timedelta(days=3)).strftime('%Y-%m-%dT%H:%M:%SZ')
    merged = load_merged_prs(token, with_files_since=since)
    fresh = [r for r in merged if r['merged_at'] > since]
    for m in idx['modules']:
        base = int(m['variants'][m['runtime_name']], 16)
        for off, size, extra in m['functions']:
            d = done.get((m['module'], off))
            fid = '%s:%08x' % (m['module'], base + off)
            if not d or fid in first_seen:
                continue
            f = d['file'].replace('\\', '/')
            pr = next((r for r in fresh if f in r.get('files', [])), fresh[0] if fresh else None)
            first_seen[fid] = {'t': now.strftime('%Y-%m-%dT%H:%M:%SZ'), 'pr': pr['number'] if pr else None,
                               'by': pr['user'] if pr else d['source']}
    if not a.no_history:
        with open(fs_path, 'w') as f:
            json.dump(first_seen, f, indent=0, sort_keys=True)

    os.makedirs(os.path.join(a.out, 'functions'), exist_ok=True)
    totals = {'functions': 0, 'functions_done': 0, 'bytes': 0, 'bytes_done': 0, 'claimed': 0, 'identified': 0, 'identified_todo': 0,
              'review': 0, 'working': 0}
    bands = [{'band': b[2], 'total': 0, 'open': 0} for b in BANDS]
    modules_out, claimable, leaders, models = [], [], {}, {}
    for m in idx['modules']:
        base = int(m['variants'][m['runtime_name']], 16)
        rows = []
        mt = {'functions': 0, 'done': 0, 'bytes': 0, 'bytes_done': 0, 'claimed': 0, 'review': 0, 'working': 0}
        for off, size, extra in m['functions']:
            addr = base + off
            fid = '%s:%08x' % (m['module'], addr)
            d = done.get((m['module'], off))
            rv = review.get((m['module'], off)) if not d else None
            cl, wk = (active.get(fid) if not d else None), None
            if not d:
                for c in wide:
                    if not cl and matches(c['targets'], m['module'], addr, fid):
                        cl = claim_info(c)
                    if not rv and not wk and matches(c['working'], m['module'], addr, fid):
                        wk = claim_info(c)
                        wk['now'] = c['now']
            status = 'done' if d else 'review' if rv else 'working' if wk else 'claimed' if cl else 'todo'
            row = {'id': fid, 'address': '%08x' % addr, 'offset': '%x' % off, 'size': size, 'status': status}
            if rv:
                row['review'] = rv
            if wk:
                row['working'] = wk
            if extra:
                row['extra_entries'] = extra
            if d:
                row['swap'] = d['swap']
                row['file'] = d['file']
                fsn = first_seen.get(fid, {})
                user, model = credit.get(fid, (fsn.get('by') or ('upstream' if d['source'] == 'upstream' else d['source']), ''))
                if fsn.get('t'):
                    row['added'] = fsn['t']
                if fsn.get('pr'):
                    row['pr'] = fsn['pr']
                row['by'] = user
                leaders.setdefault(user, {'user': user, 'functions': 0, 'bytes': 0})
                leaders[user]['functions'] += 1
                leaders[user]['bytes'] += size
                if model:
                    models[model] = models.get(model, 0) + 1
            if cl:
                row['claim'] = cl
            if fid in names:
                row['name'] = names[fid]['name']
                row['what'] = names[fid]['what']
                if names[fid].get('watch_out'):
                    row['watch_out'] = names[fid]['watch_out']
            if fid in us_ref:
                row['us'] = us_ref[fid]
                if us_ref[fid]['match'] in ('exact', 'strong'):   # known from the US decomp (PROBABLE is only a lead)
                    totals['identified'] += 1
                    totals['identified_todo'] += 0 if d else 1
            if status == 'todo' and fid in rank:
                row['rank'] = rank[fid]
            rows.append(row)
            mt['functions'] += 1
            mt['bytes'] += size
            if d:
                mt['done'] += 1
                mt['bytes_done'] += size
            if cl and not rv and not wk:
                mt['claimed'] += 1
            if rv:
                mt['review'] += 1
            if wk:
                mt['working'] += 1
            for b, (lo, hi, _) in zip(bands, BANDS):
                if lo <= size < hi:
                    b['total'] += 1
                    b['open'] += 0 if d else 1
            if status == 'todo' and not cl:
                claimable.append({'id': fid, 'size': size, 'module': m['module'], 'name': row.get('name', ''),
                                  'us_name': us_ref.get(fid, {}).get('name', ''), 'rank': rank.get(fid, 0)})
        with open(os.path.join(a.out, 'functions', m['module'] + '.json'), 'w') as f:
            json.dump({'module': m['module'], 'file': m['file'], 'area': m['area'], 'runtime_name': m['runtime_name'],
                       'base': '%08x' % base, 'functions': rows}, f, separators=(',', ':'))
        modules_out.append({'module': m['module'], 'area': m['area'], 'file': m['file'], 'runtime_name': m['runtime_name'],
                            'base': '%08x' % base, **mt})
        for k, src in (('functions', 'functions'), ('functions_done', 'done'), ('bytes', 'bytes'), ('bytes_done', 'bytes_done'), ('claimed', 'claimed'),
                       ('review', 'review'), ('working', 'working')):
            totals[k] += mt[src]

    # history: one point per day
    hist_path = os.path.join(ROOT, 'data', 'history.json')
    history = json.load(open(hist_path)) if os.path.exists(hist_path) else []
    today = now.date().isoformat()
    point = {'date': today, 'functions_done': totals['functions_done'], 'bytes_done': totals['bytes_done']}
    if not a.no_history:
        history = [h for h in history if h['date'] != today] + [point]
        with open(hist_path, 'w') as f:
            json.dump(history, f, indent=0)
    prev = [h for h in history if h['date'] < today]
    today_gain = totals['functions_done'] - (prev[-1]['functions_done'] if prev else totals['functions_done'])

    # what an agent should pick: small first, modules that already have work first (their data views exist)
    started = {m['module'] for m in modules_out if m['done']}
    # ranked by the US/EU research work queue when a function is in it (most useful first), then the old rule
    claimable.sort(key=lambda r: (r['rank'] == 0, r['rank'], r['module'] not in started, r['size']))
    status = {
        'project': 'Tag Force Decomp', 'game': idx['game'], 'cpu': idx['cpu'],
        'updated': now.isoformat(timespec='seconds'), 'claim_hours': CLAIM_HOURS,
        'claims_repo': a.repo, 'totals': totals, 'today': today_gain,
        'claimable_now': sum(1 for r in claimable), 'modules': modules_out, 'bands': bands,
        'leaderboard': sorted(leaders.values(), key=lambda r: -r['bytes']),
        'models': [{'model': k, 'functions': v} for k, v in sorted(models.items(), key=lambda kv: -kv[1])],
        'active_claims': [{'id': k, **v} for k, v in sorted(active.items())],
        'module_claims': module_claims,
        'recent_claims': [{'issue': c['number'], 'url': c['url'], 'user': c['user'], 'model': c['model'], 'now': c['now'],
                           'what': ' '.join([t + ':*' for t in c['targets'][2]] + ['%s:%08x-%08x' % r for r in c['targets'][1]] + c['targets'][0]),
                           'created': c['created'], 'updated': c['updated'],
                           'state': c['state'] if c['state'] == 'closed' else ('open' if (now - dt.datetime.fromisoformat(c['updated'].replace('Z', '+00:00'))).total_seconds() / 3600 < CLAIM_HOURS else 'expired')}
                          for c in sorted(claims, key=lambda c: c['created'], reverse=True)[:20]],
        'open_prs': sorted({r['pr'] for r in review.values()}),
        'history': history,
    }
    # latest work: newest finished functions and merged pull requests
    names_of = {}
    for m in idx['modules']:
        base = int(m['variants'][m['runtime_name']], 16)
        for off, size, extra in m['functions']:
            d = done.get((m['module'], off))
            if d:
                names_of['%s:%08x' % (m['module'], base + off)] = (m['module'], d['swap'], size)
    recent = sorted(((v['t'], fid, v) for fid, v in first_seen.items() if v.get('t') and fid in names_of), reverse=True)[:60]
    status['recent_functions'] = [{'id': fid, 'module': names_of[fid][0], 'swap': names_of[fid][1], 'size': names_of[fid][2],
                                   'name': names.get(fid, {}).get('name', ''), 'added': t, 'pr': v.get('pr'), 'by': v.get('by')}
                                  for t, fid, v in recent]
    per_pr = {}
    for v in first_seen.values():
        if v.get('pr'):
            per_pr[v['pr']] = per_pr.get(v['pr'], 0) + 1
    status['recent_prs'] = [{**{k: r[k] for k in ('number', 'title', 'user', 'merged_at', 'url')}, 'functions': per_pr.get(r['number'], 0)}
                            for r in merged[:15]]
    week = (now - dt.timedelta(days=7)).strftime('%Y-%m-%dT%H:%M:%SZ')
    status['week'] = {}
    for v in first_seen.values():
        if v.get('t') and v['t'] > week:
            status['week'][v['by']] = status['week'].get(v['by'], 0) + 1
    with open(os.path.join(a.out, 'status.json'), 'w') as f:
        json.dump(status, f, indent=1)
    with open(os.path.join(a.out, 'claimable.json'), 'w') as f:
        json.dump({'updated': status['updated'], 'functions': claimable[:500]}, f, indent=0)
    print('functions %d/%d  bytes %d/%d  claimed %d  modules %d' % (
        totals['functions_done'], totals['functions'], totals['bytes_done'], totals['bytes'], totals['claimed'], len(modules_out)))


if __name__ == '__main__':
    main()
