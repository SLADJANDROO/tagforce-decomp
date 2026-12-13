#!/usr/bin/env python3
"""tfdecomp - the contributor client for the Tag Force Decomp project.

Turns generated game functions of Tag Force Recomp into readable C++ ("swaps"), one function at a time, and coordinates
who works on what. Your agent runs it on your own PC, next to your own copy of the game: no game code leaves your machine.

  python tfdecomp.py setup --source <your tagforcerecomp-preview clone>
  python tfdecomp.py status | next | info <id> | show <id> | claim <id>... | claims | keep <issue> | giveup <issue>
  python tfdecomp.py check [--session sessao_...] | submit
  python tfdecomp.py mcp            (an MCP server on stdin/stdout: claude mcp add tfdecomp -- python tfdecomp.py mcp)

A function id looks like  libdeck:08f01358  (module : address in the generated C, libdeck_f_08f01358).
Only the Python standard library is needed. Claims and pull requests use the GitHub CLI (gh).
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request

VERSION = '1.1.0'
SITE = os.environ.get('TFDECOMP_SITE', 'https://sladjandroo.github.io/tagforce-decomp')
# the newest data is published to the 'live' branch of the site repo (the website itself may lag a few minutes)
LIVE = os.environ.get('TFDECOMP_LIVE', 'https://raw.githubusercontent.com/SLADJANDROO/tagforce-decomp/live')
CLAIMS_REPO = os.environ.get('TFDECOMP_CLAIMS', 'SLADJANDROO/tagforce-decomp')
TARGET_REPO = os.environ.get('TFDECOMP_TARGET', 'SLADJANDROO/tagforcerecomp-preview')
CONFIG = os.path.join(os.path.expanduser('~'), '.tfdecomp.json')
ID_RE = re.compile(r'^([A-Za-z_]\w*):(?:0x)?([0-9a-fA-F]{8})$')
MSYS_BASH = r'C:\msys64\usr\bin\bash.exe'


class Fail(Exception):
    pass


# ---------------------------------------------------------------- helpers
def cfg():
    try:
        return json.load(open(CONFIG))
    except (OSError, ValueError):
        return {}


def save_cfg(c):
    json.dump(c, open(CONFIG, 'w'), indent=1)


def fetch(path):
    if not SITE.startswith(('http://', 'https://')):
        return json.load(open(os.path.join(SITE, 'api', 'v1', path)))   # a local site folder, for testing
    err = None
    for base in ([LIVE] if LIVE else []) + [SITE]:
        try:
            req = urllib.request.Request(base.rstrip('/') + '/api/v1/' + path, headers={'User-Agent': 'tfdecomp/' + VERSION})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except Exception as e:   # try the next copy
            err = e
    raise err


def parse_id(s):
    m = ID_RE.match(s.strip())
    if not m:
        raise Fail('not a function id: %r (expected module:address, e.g. libdeck:08f01358)' % s)
    return m.group(1), m.group(2).lower()


def module_rows(module):
    try:
        return fetch('functions/%s.json' % module)
    except Exception as e:
        raise Fail('unknown module %s (%s)' % (module, e))


def find_row(fid):
    mod, addr = parse_id(fid)
    data = module_rows(mod)
    for r in data['functions']:
        if r['address'] == addr:
            return data, r
    raise Fail('%s is not the start of a function in %s (see `next` or the Functions page)' % (fid, mod))


def gh(*args, check=True):
    if not shutil.which('gh'):
        raise Fail('the GitHub CLI (gh) is needed for claims and pull requests: https://cli.github.com, then `gh auth login`')
    p = subprocess.run(['gh', *args], capture_output=True, text=True, encoding='utf-8')
    if check and p.returncode:
        raise Fail('gh %s failed: %s' % (' '.join(args[:2]), (p.stderr or p.stdout).strip()))
    return p.stdout.strip()


def source():
    s = cfg().get('source')
    if not s or not os.path.isdir(os.path.join(s, 'decomp')):
        raise Fail('run `setup --source <path to your tagforcerecomp-preview clone>` first')
    return s


def gen_text(runtime_name):
    p = os.path.join(source(), 'gen', runtime_name + '.c')
    if not os.path.exists(p):
        raise Fail('%s is missing. Build once from your own copy of the game (see the Join page): it makes gen/*.c' % p)
    with open(p, encoding='utf-8', errors='replace') as f:
        return f.read()


def function_bodies(text, runtime_name, addr):
    """The generated C of one function: its _f_ body plus any secondary entries (_e_) inside it."""
    out = []
    m = re.search(r'^void %s_f_%s\(CPU \*c\)\s*\{' % (re.escape(runtime_name), addr), text, re.M)
    if not m:
        return None
    i, depth = m.end() - 1, 0
    for j in range(i, len(text)):
        if text[j] == '{':
            depth += 1
        elif text[j] == '}':
            depth -= 1
            if depth == 0:
                out.append(text[m.start():j + 1])
                break
    return '\n'.join(out)


def local_calls(text, runtime_name, body):
    me = re.search(r'_f_([0-9a-f]{8})', body).group(1)
    return sorted({a for a in re.findall(r'\b%s_[fe]_([0-9a-f]{8})\(c\)' % re.escape(runtime_name), body) if a != me})


# ---------------------------------------------------------------- commands
def cmd_setup(a):
    c = cfg()
    if a.source:
        c['source'] = os.path.abspath(a.source)
    lines = []
    ok = lambda good, text: lines.append(('  ok   ' if good else '  TODO ') + text)
    ok(sys.version_info >= (3, 8), 'Python %d.%d' % sys.version_info[:2])
    ok(bool(shutil.which('gh')), 'GitHub CLI (gh) installed')
    if shutil.which('gh'):
        ok(subprocess.run(['gh', 'auth', 'status'], capture_output=True).returncode == 0, 'gh signed in (`gh auth login`)')
    s = c.get('source')
    ok(bool(s) and os.path.isdir(os.path.join(s or '', 'decomp')), 'source tree with decomp/: %s' % (s or 'not set (--source)'))
    has_gen = bool(s) and os.path.exists(os.path.join(s, 'gen', 'BOOT.c'))
    ok(has_gen, 'generated C in gen/ (made by the build from YOUR copy of the game)')
    ok(os.path.exists(MSYS_BASH), 'MSYS2 at C:\\msys64 (needed by `check` to build the game)')
    try:
        st = fetch('status.json')
        ok(True, 'site reachable: %s (%d of %d functions done)' % (SITE, st['totals']['functions_done'], st['totals']['functions']))
    except Exception as e:
        ok(False, 'site reachable: %s (%s)' % (SITE, e))
    save_cfg(c)
    return 'tfdecomp %s setup (config in %s)\n%s' % (VERSION, CONFIG, '\n'.join(lines))


def cmd_status(a):
    st = fetch('status.json')
    t = st['totals']
    out = ['Tag Force Decomp - updated %s' % st['updated'],
           'functions %d / %d (%.1f%%)   bytes %d / %d (%.2f%%)   claimed now %d   claimable %d' % (
               t['functions_done'], t['functions'], 100 * t['functions_done'] / t['functions'], t['bytes_done'], t['bytes'],
               100 * t['bytes_done'] / t['bytes'], t['claimed'], st['claimable_now']), '', 'module               done / total   area']
    for m in st['modules']:
        out.append('%-20s %4d / %-5d  %s' % (m['module'], m['done'], m['functions'], m['area']))
    return '\n'.join(out)


def cmd_next(a):
    rows = fetch('claimable.json')['functions']
    if a.module:
        rows = [r for r in fetch('functions/%s.json' % a.module)['functions'] if r['status'] == 'todo']
        rows = [{'id': r['id'], 'size': r['size'], 'module': a.module, 'name': r.get('name', ''),
                 'us_name': (r.get('us') or {}).get('name', ''), 'rank': r.get('rank', 0)} for r in rows]
        rows.sort(key=lambda r: (r['rank'] == 0, r['rank'], r['size']))
    if a.max_size:
        rows = [r for r in rows if r['size'] <= a.max_size]
    leaf = {}
    if cfg().get('source') and os.path.exists(os.path.join(cfg()['source'], 'gen', 'BOOT.c')):
        # with a local build: prefer leaves (functions that call no other unfinished function of their module)
        for mod in sorted({r['module'] for r in rows[:200]}):
            data = module_rows(mod)
            todo = {x['address'] for x in data['functions'] if x['status'] != 'done'}
            text = gen_text(data['runtime_name'])
            for r in [r for r in rows[:200] if r['module'] == mod]:
                body = function_bodies(text, data['runtime_name'], r['id'].split(':')[1])
                if body:
                    leaf[r['id']] = len([c for c in local_calls(text, data['runtime_name'], body) if c in todo])
        rows = sorted(rows[:200], key=lambda r: (leaf.get(r['id'], 99) > 0, not r.get('rank'), r.get('rank') or 0, r['size'])) + rows[200:]
    out = ['id                      bytes  calls-todo  queue  US reference / name']
    for r in rows[:a.n]:
        out.append('%-22s %6d  %10s  %5s  %s' % (r['id'], r['size'], leaf.get(r['id'], '?'), r.get('rank') or '-',
                                                 ' / '.join(x for x in (r.get('us_name', ''), r.get('name', '')) if x)))
    out.append('\nclaim with: claim <id> [<id>...]   (leaf functions first, then the US/EU work queue order; finish what you claim)')
    return '\n'.join(out)


def cmd_info(a):
    data, r = find_row(a.id)
    out = ['%s  (%s, %s)' % (r['id'], data['file'], data['area']),
           'generated name: %s_f_%s   offset in module: 0x%s   size: %d bytes   status: %s' % (
               data['runtime_name'], r['address'], r['offset'], r['size'], r['status'])]
    for k in ('name', 'what', 'watch_out', 'swap', 'file', 'by'):
        if r.get(k):
            out.append('%-10s %s' % (k + ':', r[k]))
    if r.get('us'):
        u = r['us']
        out.append('US ref:    %s (%s match, %d%%) %s   [GPL-3.0: read to understand, never copy]' % (u['name'], u['match'], u['confidence'], u['src']))
    if r.get('rank'):
        out.append('queue:     #%d in the US/EU work queue' % r['rank'])
    if r.get('claim'):
        out.append('claimed by %s until %s (%s)' % (r['claim']['user'], r['claim']['expires'], r['claim']['url']))
    if cfg().get('source'):
        try:
            text = gen_text(data['runtime_name'])
            body = function_bodies(text, data['runtime_name'], r['address'])
            if body:
                st = {x['address']: x['status'] for x in data['functions']}
                calls = local_calls(text, data['runtime_name'], body)
                out.append('calls in this module: ' + (', '.join('%s(%s)' % (c, st.get(c, 'entry')) for c in calls) or 'none (a leaf)'))
                callers = sorted(set(re.findall(r'^void %s_f_([0-9a-f]{8})\(CPU \*c\)\s*\{(?:(?!^void ).)*?\b%s_f_%s\(c\)' % (
                    re.escape(data['runtime_name']), re.escape(data['runtime_name']), r['address']), text, re.M | re.S)))
                out.append('called from: ' + (', '.join(callers[:20]) or 'nowhere in this module (called from outside or through a table)'))
        except Fail:
            pass
    return '\n'.join(out)


def cmd_show(a):
    data, r = find_row(a.id)
    text = gen_text(data['runtime_name'])
    body = function_bodies(text, data['runtime_name'], r['address'])
    if not body:
        raise Fail('no generated body for %s in gen/%s.c (is your gen/ from the same build?)' % (a.id, data['runtime_name']))
    folder = 'decomp/%s/' % ('boot' if data['module'] == 'BOOT' else data['module'])
    head = ['// %s  %d bytes  status: %s' % (r['id'], r['size'], r['status']),
            '// Write the readable C++ in %s and register it with SwapReg (module "%s", offset 0x%s).' % (folder, data['runtime_name'], r['offset']),
            '// Rules: docs/DECOMP.md (no bare addresses or ids, named struct fields, English names). Read %sREADME.md if it exists.' % folder]
    if r.get('name'):
        head.append('// Known as: %s - %s' % (r['name'], r.get('what', '')))
    if r.get('us'):
        head.append('// US reference (GPL-3.0, read only, do not copy): %s, %s match %d%%, %s' % (
            r['us']['name'], r['us']['match'], r['us']['confidence'], r['us']['src']))
    return '\n'.join(head) + '\n' + body


def open_claims():
    out = gh('issue', 'list', '-R', CLAIMS_REPO, '--state', 'open', '--limit', '1000', '--json', 'number,title,body,author,updatedAt')
    return [c for c in json.loads(out or '[]') if re.match(r'\W*(claim|claiming|taking|reserv\w*|working on|wip)\b', c['title'], re.I)]


def claim_covers(text, fid):
    """Does a claim's text cover this function: its id, its generated C name, a range around it or its whole module?"""
    mod, addr = fid.split(':')
    a = int(addr, 16)
    if re.search(r'(?i)\b%s\s*[:@/ ]\s*(0x)?%s\b' % (re.escape(mod), addr), text) or re.search(r'(?i)_f_%s\b' % addr, text):
        return True
    if re.search(r'(?i)\b%s:\*' % re.escape(mod), text):
        return True
    for lo, hi in re.findall(r'(?i)\b%s:(?:0x)?([0-9a-f]{8})-(?:0x)?([0-9a-f]{8})\b' % re.escape(mod), text):
        lo, hi = sorted((int(lo, 16), int(hi, 16)))
        if lo <= a <= hi:
            return True
    return False


def cmd_claim(a):
    ids = []
    for fid in a.ids:
        data, r = find_row(fid)
        if r['status'] == 'done':
            raise Fail('%s is already done (%s)' % (fid, r.get('swap')))
        ids.append(r['id'])
    if len(ids) > 10:
        raise Fail('claim at most 10 functions at a time')
    taken = {}
    for fid in ids:   # 1) what the site knows (claims, work in progress, open pull requests)
        data, r = find_row(fid)
        if r['status'] in ('claimed', 'working', 'review'):
            who = (r.get('review') or r.get('working') or r.get('claim') or {})
            taken[fid] = '%s%s' % ({'review': 'in an open pull request', 'working': 'being written', 'claimed': 'claimed'}[r['status']],
                                    ' by %s' % who['user'] if who.get('user') else '')
    for c in open_claims():   # 2) the claim issues right now, in case the site has not caught up
        for fid in ids:
            if fid not in taken and claim_covers('%s\n%s' % (c['title'], c.get('body') or ''), fid):
                taken[fid] = '#%d by %s' % (c['number'], c['author']['login'])
    if taken:
        raise Fail('already claimed: ' + ', '.join('%s (%s)' % kv for kv in taken.items()))
    model = a.model or os.environ.get('TFDECOMP_MODEL', '')
    body = 'Model: %s\n\nClaimed with tfdecomp %s. Expires after %d hours without activity (`tfdecomp.py keep <issue>`).\n\n%s' % (
        model or 'unknown', VERSION, 72, '\n'.join('- `%s`' % i for i in ids))
    url = gh('issue', 'create', '-R', CLAIMS_REPO, '--title', 'claim: ' + ' '.join(ids), '--body', body)
    return 'claimed %s\n%s\nNext: `show <id>` for the generated C, write the swap, then `check` and `submit`.' % (' '.join(ids), url)


def cmd_claims(a):
    me = gh('api', 'user', '--jq', '.login')
    mine = [c for c in open_claims() if c['author']['login'] == me]
    return '\n'.join('#%d  %s  (last activity %s)' % (c['number'], c['title'], c['updatedAt']) for c in mine) or 'no open claims'


def cmd_keep(a):
    gh('issue', 'comment', str(a.issue), '-R', CLAIMS_REPO, '--body', 'Still working on this.')
    return 'claim #%s renewed for another 72 hours' % a.issue


def cmd_giveup(a):
    gh('issue', 'close', str(a.issue), '-R', CLAIMS_REPO, '--comment', a.reason or 'Giving this up; it is free to claim again.')
    return 'claim #%s released' % a.issue


def scan_local():
    """Swaps in the local tree, checked against the published function list (static check, no build)."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    try:
        import scan_swaps
    except ImportError:
        here = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'scan_swaps.py')
        urllib.request.urlretrieve(SITE.rstrip('/') + '/scan_swaps.py', here)
        import scan_swaps
    return scan_swaps.scan(source())


def cmd_check(a):
    out = []
    swaps, problems = scan_local()
    st = fetch('status.json')
    names = {m['runtime_name']: m['module'] for m in st['modules']}
    new, bad = [], []
    cache = {}
    for s in swaps:
        mod = names.get(s['module'])
        if not mod:
            for m in st['modules']:
                if s['module'].startswith(m['module']):
                    mod = m['module']
        if not mod:
            bad.append('%s: unknown module %s' % (s['name'], s['module']))
            continue
        if mod not in cache:
            cache[mod] = {int(r['offset'], 16): r for r in module_rows(mod)['functions']}
        r = cache[mod].get(s['offset'])
        if not r:
            bad.append('%s: offset 0x%x is not the start of a function in %s' % (s['name'], s['offset'], mod))
        elif r['status'] != 'done':
            new.append('%s  %s  (%d bytes)' % (r['id'], s['name'], r['size']))
    out.append('static check: %d swaps in your tree, %d new compared with the site' % (len(swaps), len(new)))
    out += ['  new  ' + n for n in new]
    out += ['  ERROR ' + b for b in bad] + ['  ERROR could not read offset of %s in %s' % (p['name'], p['file']) for p in problems]
    if a.static:
        return '\n'.join(out)
    if not os.path.exists(MSYS_BASH):
        raise Fail('\n'.join(out) + '\nMSYS2 not found at C:\\msys64: install it (see Join) to build and verify')
    src = source().replace('\\', '/')
    exe = 'gen/pkg/TagForceRecomp/tfdecomp_check.exe'
    steps = ['cd "$(cygpath -u "%s")"' % src, 'OUT=%s sh tools/build.sh > gen/tfdecomp_build.log 2>&1 || { echo BUILD FAILED; grep -n "error" gen/tfdecomp_build.log | head -20; exit 1; }' % exe]
    if a.session:
        only = ','.join(sorted({n.split('  ')[1] for n in new})) if new else ''
        env = 'TF_DECOMP_VERIFY=1 ' + ('TF_DECOMP_VERIFY_ONLY=%s ' % only if only else '')
        steps.append('%s RUN_EXE=%s ENDF=%d TAG=_tfdecomp sh tools/test/replay.sh %s > gen/tfdecomp_replay.txt 2>&1' % (env, exe, a.end_frame or 0, a.session) if a.end_frame else
                     '%s RUN_EXE=%s TAG=_tfdecomp sh tools/test/replay.sh %s > gen/tfdecomp_replay.txt 2>&1' % (env, exe, a.session))
        steps.append('cat gen/tfdecomp_replay.txt gen/replay/%s_tfdecomp/logs/*.log 2>/dev/null | grep -E "\\[decomp\\] (MISMATCH|first call|.*swapped)|CRASH" | sort -u | head -200' % a.session)
    p = subprocess.run([MSYS_BASH, '-lc', ' && '.join(steps)], capture_output=True, text=True, encoding='utf-8', errors='replace')
    log = (p.stdout + p.stderr).strip()
    out.append('build: ' + ('FAILED' if 'BUILD FAILED' in log else 'ok'))
    if a.session:
        mism = [l for l in log.splitlines() if 'MISMATCH' in l or 'CRASH' in l]
        calls = [l for l in log.splitlines() if 'first call of' in l]
        hit = [n for n in new if any(n.split('  ')[1] in l for l in calls)]
        out.append('replay %s: %d of %d new swaps exercised, %d mismatches' % (a.session, len(hit), len(new), len(mism)))
        out += ['  not exercised: ' + n for n in new if n not in hit]
        out += ['  ' + m for m in mism[:40]]
        out.append('RESULT: ' + ('PASS' if not mism and 'BUILD FAILED' not in log and len(hit) == len(new) else 'NOT YET'))
    else:
        out.append('(no --session: built only. Record a session that reaches your functions and pass --session to verify them.)')
    if p.returncode and 'BUILD FAILED' in log:
        out.append(log[-3000:])
    return '\n'.join(out)


def cmd_submit(a):
    src = source()
    git = lambda *x: subprocess.run(['git', '-C', src, *x], capture_output=True, text=True).stdout.strip()
    branch = git('rev-parse', '--abbrev-ref', 'HEAD')
    if branch in ('master', 'main', 'HEAD', ''):
        raise Fail('make a branch for your work first: git -C "%s" checkout -b decomp-<module>-<topic>' % src)
    if git('status', '--porcelain'):
        raise Fail('commit your changes first (git add decomp && git commit)')
    me = gh('api', 'user', '--jq', '.login')
    issues = [c for c in open_claims() if c['author']['login'] == me]
    git('push', '-u', 'origin', branch)
    body = ['Readable C++ swaps for Tag Force Decomp.', '', 'Claims:'] + ['- %s#%d %s' % (CLAIMS_REPO, c['number'], c['title']) for c in issues]
    body += ['', 'Checked with `tfdecomp.py check`:', '```', a.check_output or '(paste the check result)', '```']
    url = gh('pr', 'create', '-R', TARGET_REPO, '--head', '%s:%s' % (me, branch), '--title', a.title or 'decomp: %s' % branch, '--body', '\n'.join(body))
    for c in issues:
        gh('issue', 'comment', str(c['number']), '-R', CLAIMS_REPO, '--body', 'Submitted: ' + url, check=False)
    return 'pull request: ' + url


def cmd_guide(a):
    url = SITE.rstrip('/') + '/agents.md'
    if SITE.startswith('http'):
        return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'tfdecomp'}), timeout=30).read().decode('utf-8')
    return open(os.path.join(SITE, 'agents.md'), encoding='utf-8').read()


# ---------------------------------------------------------------- MCP server (JSON-RPC 2.0 over stdio, no dependencies)
S = lambda **p: {'type': 'object', 'properties': p, 'required': [k for k, v in p.items() if not v.pop('optional', False)]}
STR = lambda d, optional=False: {'type': 'string', 'description': d, 'optional': optional}
INT = lambda d, optional=True: {'type': 'integer', 'description': d, 'optional': optional}
TOOLS = [
    ('tf_guide', 'Read the contributor guide (agents.md): rules, workflow, how swaps are written. Read this first.', S(), lambda p: cmd_guide(None)),
    ('tf_setup', 'Check this PC is ready (Python, gh, source tree with gen/, MSYS2) and optionally set the source tree path.',
     S(source=STR('path of the tagforcerecomp-preview clone', True)), lambda p: cmd_setup(argparse.Namespace(source=p.get('source')))),
    ('tf_status', 'Project progress: functions and bytes done, per module.', S(), lambda p: cmd_status(None)),
    ('tf_next', 'Suggest unclaimed functions to work on (small leaf functions first).',
     S(module=STR('only this module, e.g. libdeck', True), max_size=INT('largest size in bytes'), n=INT('how many (default 15)')),
     lambda p: cmd_next(argparse.Namespace(module=p.get('module'), max_size=p.get('max_size'), n=p.get('n') or 15))),
    ('tf_info', 'Everything known about one function: size, status, name, claim, callers and callees.', S(id=STR('function id, e.g. libdeck:08f01358')),
     lambda p: cmd_info(argparse.Namespace(id=p['id']))),
    ('tf_show', 'The generated C of one function from YOUR local build (the work packet).', S(id=STR('function id')),
     lambda p: cmd_show(argparse.Namespace(id=p['id']))),
    ('tf_claim', 'Claim up to 10 functions (a GitHub issue) before working on them.',
     S(ids={'type': 'array', 'items': {'type': 'string'}, 'description': 'function ids'}, model=STR('the model doing the work, e.g. claude-opus-5-5', True)),
     lambda p: cmd_claim(argparse.Namespace(ids=p['ids'], model=p.get('model')))),
    ('tf_claims', 'Your open claims.', S(), lambda p: cmd_claims(None)),
    ('tf_keep', 'Renew a claim for another 72 hours.', S(issue=INT('claim issue number', False)), lambda p: cmd_keep(argparse.Namespace(issue=p['issue']))),
    ('tf_giveup', 'Release a claim you will not finish.', S(issue=INT('claim issue number', False), reason=STR('why', True)),
     lambda p: cmd_giveup(argparse.Namespace(issue=p['issue'], reason=p.get('reason')))),
    ('tf_check', 'Check your swaps: static check, build, and (with a recorded session) a TF_DECOMP_VERIFY replay comparing your C++ with the original.',
     S(session=STR('recorded session name, e.g. sessao_20261212_204633', True), end_frame=INT('last frame to replay'), static=STR('"yes" = static check only, no build', True)),
     lambda p: cmd_check(argparse.Namespace(session=p.get('session'), end_frame=p.get('end_frame'), static=p.get('static') == 'yes'))),
    ('tf_submit', 'Push your branch and open a pull request with your swaps (after check passes).',
     S(title=STR('pull request title', True), check_output=STR('the output of tf_check to include', True)),
     lambda p: cmd_submit(argparse.Namespace(title=p.get('title'), check_output=p.get('check_output')))),
]


def mcp():
    def send(obj):
        sys.stdout.write(json.dumps(obj) + '\n')
        sys.stdout.flush()
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            continue
        mid, method, params = msg.get('id'), msg.get('method'), msg.get('params') or {}
        if mid is None:
            continue   # notifications
        if method == 'initialize':
            res = {'protocolVersion': params.get('protocolVersion', '2025-06-18'), 'capabilities': {'tools': {}},
                   'serverInfo': {'name': 'tfdecomp', 'version': VERSION},
                   'instructions': 'Tag Force Decomp contributor tools. Call tf_guide first, then tf_setup. Function ids look like libdeck:08f01358.'}
        elif method == 'tools/list':
            res = {'tools': [{'name': n, 'description': d, 'inputSchema': json.loads(json.dumps(s))} for n, d, s, _ in TOOLS]}
        elif method == 'tools/call':
            fn = {n: f for n, _, _, f in TOOLS}.get(params.get('name'))
            try:
                if not fn:
                    raise Fail('unknown tool')
                res = {'content': [{'type': 'text', 'text': fn(params.get('arguments') or {})}]}
            except Fail as e:
                res = {'content': [{'type': 'text', 'text': str(e)}], 'isError': True}
            except Exception as e:
                res = {'content': [{'type': 'text', 'text': '%s: %s' % (type(e).__name__, e)}], 'isError': True}
        elif method == 'ping':
            res = {}
        else:
            send({'jsonrpc': '2.0', 'id': mid, 'error': {'code': -32601, 'message': 'method not found'}})
            continue
        send({'jsonrpc': '2.0', 'id': mid, 'result': res})


def main():
    for _, _, s, _ in TOOLS:   # drop the helper key from schemas
        for v in s['properties'].values():
            v.pop('optional', None)
    ap = argparse.ArgumentParser(prog='tfdecomp', description='Tag Force Decomp contributor client')
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('setup'); p.add_argument('--source'); p.set_defaults(f=cmd_setup)
    sub.add_parser('status').set_defaults(f=cmd_status)
    p = sub.add_parser('next'); p.add_argument('--module'); p.add_argument('--max-size', type=int); p.add_argument('-n', type=int, default=15); p.set_defaults(f=cmd_next)
    p = sub.add_parser('info'); p.add_argument('id'); p.set_defaults(f=cmd_info)
    p = sub.add_parser('show'); p.add_argument('id'); p.set_defaults(f=cmd_show)
    p = sub.add_parser('claim'); p.add_argument('ids', nargs='+'); p.add_argument('--model'); p.set_defaults(f=cmd_claim)
    sub.add_parser('claims').set_defaults(f=cmd_claims)
    p = sub.add_parser('keep'); p.add_argument('issue', type=int); p.set_defaults(f=cmd_keep)
    p = sub.add_parser('giveup'); p.add_argument('issue', type=int); p.add_argument('--reason'); p.set_defaults(f=cmd_giveup)
    p = sub.add_parser('check'); p.add_argument('--session'); p.add_argument('--end-frame', type=int); p.add_argument('--static', action='store_true'); p.set_defaults(f=cmd_check)
    p = sub.add_parser('submit'); p.add_argument('--title'); p.add_argument('--check-output'); p.set_defaults(f=cmd_submit)
    sub.add_parser('guide').set_defaults(f=cmd_guide)
    sub.add_parser('mcp').set_defaults(f=None)
    a = ap.parse_args()
    if a.cmd == 'mcp':
        return mcp()
    try:
        print(a.f(a))
    except Fail as e:
        print('error: %s' % e, file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
