"""Inventory the US Tag Force decomp (thiago-cipitelli/tagforce-decomp, ULUS-10136) into JSON caches.

Reads only metadata: symbol tables (symbols/*.txt), splat configs (config/*.yaml), source-file headers and function
names (src/**/*.c), header struct names, docs list. Writes nothing outside --out. No source code is copied: only
names, addresses, sizes, statuses, file paths and call relationships (names of called functions).

Usage:  python inventory_reference.py --us <us-reference checkout> --out <research dir>
Outputs: cache/us_symbols_index.json, cache/us_function_ranges.json, cache/us_calls.json, cache/structure_index.json (US side),
         cache/file_hashes.json (US part)
"""
import argparse
import hashlib
import json
import os
import re
import sys

US_BASE = 0x08804000      # every US module is linked at this address (docs/gmodules.md, config/*.yaml vram)
SYM_RE = re.compile(r'^\s*(\w+)\s*=\s*0x([0-9A-Fa-f]+)\s*;\s*//\s*(.*)$')


def sha1(path):
    h = hashlib.sha1()
    with open(path, 'rb') as f:
        h.update(f.read())
    return h.hexdigest()


def text_end(config_path):
    """vram end of .text = start of sceStub_text (or first data segment)."""
    start, vram, end_off = None, None, None
    for line in open(config_path, encoding='utf-8'):
        m = re.match(r'\s*start:\s*(0x[0-9A-Fa-f]+)', line)
        if m and start is None:
            start = int(m.group(1), 16)
        m = re.match(r'\s*vram:\s*(0x[0-9A-Fa-f]+)', line)
        if m and vram is None:
            vram = int(m.group(1), 16)
        m = re.match(r'\s*-\s*\[(0x[0-9A-Fa-f]+),\s*([.\w]+),\s*(\w+)', line)
        if m and end_off is None and (m.group(3) == 'sceStub_text' or m.group(2) in ('.data', 'data', '.rodata', 'rodata', 'bss', '.bss')):
            end_off = int(m.group(1), 16)
    return vram + end_off - start


def strip_comments(t):
    t = re.sub(r'/\*.*?\*/', lambda m: '\n' * m.group(0).count('\n'), t, flags=re.S)
    t = re.sub(r'//[^\n]*', '', t)
    # keep only the first branch of every #if/#ifdef (the #else/#elif branches repeat code and unbalance braces)
    out, stack = [], []          # stack of "currently skipping" flags
    for line in t.split('\n'):
        s = line.strip()
        if re.match(r'#\s*if', s):
            stack.append(bool(stack and stack[-1]) or False)
            out.append('')
            continue
        if re.match(r'#\s*(else|elif)', s) and stack:
            stack[-1] = True
            out.append('')
            continue
        if re.match(r'#\s*endif', s) and stack:
            stack.pop()
            out.append('')
            continue
        out.append('' if (stack and stack[-1]) else line)
    return '\n'.join(out)


def function_body(text, brace):
    """text[brace] == '{': return the body up to the matching brace (preprocessor lines ignored)."""
    depth, i, n = 0, brace, len(text)
    while i < n:
        ch = text[i]
        if ch == '\n' and text[i + 1:i + 2] == '#':
            j = text.find('\n', i + 1)
            i = j if j > 0 else n
            continue
        if ch == '"' or ch == "'":
            j = i + 1
            while j < n and text[j] != ch:
                j += 2 if text[j] == '\\' else 1
            i = j + 1
            continue
        if ch == '{':
            depth += 1
        elif ch == '}':
            depth -= 1
            if depth == 0:
                return text[brace:i + 1]
        i += 1
    return text[brace:]


def c_functions(text):
    """Yield (name, body) for top-level function definitions in C text (comments already removed)."""
    i, n = 0, len(text)
    depth = 0
    last_stmt_end = 0
    while i < n:
        ch = text[i]
        if ch == '{':
            if depth == 0:
                head = text[last_stmt_end:i]
                m = re.search(r'(\w+)\s*\(([^;{}]*)\)\s*$', head)
                start = i
            depth += 1
        elif ch == '}':
            depth -= 1
            if depth == 0:
                if m and not re.search(r'\b(struct|union|enum)\b[^;{}]*$', head.split(')')[0] if ')' in head else head):
                    yield m.group(1), text[start:i + 1]
                last_stmt_end = i + 1
                m = None
        elif ch == ';' and depth == 0:
            last_stmt_end = i + 1
        elif ch == '"':
            j = i + 1
            while j < n and text[j] != '"':
                j += 2 if text[j] == '\\' else 1
            i = j
        i += 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--us', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    us = os.path.abspath(a.us)
    cache = os.path.join(os.path.abspath(a.out), 'cache')
    os.makedirs(cache, exist_ok=True)
    if not os.path.isdir(os.path.join(us, 'symbols')):
        sys.exit('not a US reference checkout (no symbols/): %s' % us)

    modules = {}
    for fn in sorted(os.listdir(os.path.join(us, 'symbols'))):
        if not fn.endswith('.txt'):
            continue
        mod = fn[:-4]
        cfg = os.path.join(us, 'config', mod + '.yaml')
        tend = text_end(cfg) if os.path.exists(cfg) else None
        funcs, data, imports, exports = [], 0, [], 0
        for line in open(os.path.join(us, 'symbols', fn), encoding='utf-8'):
            m = SYM_RE.match(line)
            if not m:
                continue
            name, addr, note = m.group(1), int(m.group(2), 16), m.group(3)
            if 'type:data' in note:
                data += 1
                continue
            if 'type:func' not in note:
                continue
            imp = re.search(r'import:(\w+)\s+nid:([0-9A-Fa-f]{8})', note)
            if imp or (tend and addr >= tend):
                imports.append({'name': name, 'address': '%08x' % addr, 'from': imp.group(1) if imp else '', 'nid': imp.group(2).upper() if imp else ''})
                continue
            src = re.search(r'(src/\S+\.c)', note)
            status = 'matched' if re.search(r'\bmatched\b', note) else ('asm' if re.search(r'\basm\b', note) else 'unknown')
            nid = re.search(r'nid:([0-9A-Fa-f]{8})', note)
            ex = bool(re.search(r'\bexport\b', note))
            exports += ex
            funcs.append({'name': name, 'address': '%08x' % addr, 'status': status, 'src': src.group(1) if src else '',
                          'export': ex, 'nid': nid.group(1).upper() if nid else ''})
        funcs.sort(key=lambda f: f['address'])
        # dedupe aliases at the same address (keep the first, list the others)
        uniq = []
        for f in funcs:
            if uniq and uniq[-1]['address'] == f['address']:
                uniq[-1].setdefault('aliases', []).append(f['name'])
            else:
                uniq.append(f)
        for i, f in enumerate(uniq):
            a0 = int(f['address'], 16)
            a1 = int(uniq[i + 1]['address'], 16) if i + 1 < len(uniq) else (tend or a0 + 4)
            f['size'] = a1 - a0
            f['offset'] = '%x' % (a0 - US_BASE)
        modules[mod] = {'module': mod, 'base': '%08x' % US_BASE, 'text_end': '%08x' % tend if tend else '',
                        'text_bytes': (tend - US_BASE) if tend else None, 'functions': uniq, 'imports': imports,
                        'data_symbols': data, 'exports': exports}

    # call graph from the C source: which module functions each function calls (names only)
    calls, file_info, hashes = {}, [], {}
    for mod in modules:
        names = {f['name']: f['address'] for f in modules[mod]['functions']}
        for al in [f for f in modules[mod]['functions'] if f.get('aliases')]:
            for n in al['aliases']:
                names[n] = al['address']
        imp_names = {i['name'] for i in modules[mod]['imports']}
        d = os.path.join(us, 'src', mod)
        if not os.path.isdir(d):
            continue
        texts = {}
        for root, _, fns in os.walk(d):
            for fn in sorted(fns):
                if not fn.endswith('.c'):
                    continue
                p = os.path.join(root, fn)
                rel = os.path.relpath(p, us).replace('\\', '/')
                hashes[rel] = sha1(p)
                raw = open(p, encoding='utf-8', errors='replace').read()
                rng = re.findall(r'@range\s+0x([0-9A-Fa-f]+)-0x([0-9A-Fa-f]+)', raw)
                asm = len(re.findall(r'@asm\b', raw))
                texts[rel] = strip_comments(raw)
                file_info.append({'file': rel, 'module': mod, 'ranges': ['%s-%s' % r for r in rng], 'asm_marks': asm})
        # find each function's definition by name (first one wins: MWERKS/port variants repeat it), read only its body
        by_file = {}
        for f in modules[mod]['functions']:
            by_file.setdefault(f['src'], []).append(f)
        order = sorted(texts)
        for f in modules[mod]['functions']:
            for nm in [f['name']] + f.get('aliases', []):
                pat = re.compile(r'^[A-Za-z_][\w \t\*]*?\b' + re.escape(nm) + r'\s*\(([^;{}]*)\)\s*\{', re.M)
                files = ([f['src']] if f['src'] in texts else []) + [x for x in order if x != f['src']]
                body = None
                for rel in files:
                    mm = pat.search(texts[rel])
                    if mm:
                        body = function_body(texts[rel], mm.end() - 1)
                        break
                if body is None:
                    continue
                called = []
                for c in re.findall(r'\b([A-Za-z_]\w*)\s*\(', body):
                    if c in names and names[c] != f['address'] and names[c] not in called:
                        called.append(names[c])
                    elif c in imp_names and ('imp:' + c) not in called:
                        called.append('imp:' + c)
                calls.setdefault(mod, {})[f['address']] = called
                break
        for fi in file_info:
            if fi['module'] == mod:
                fi['functions_defined'] = len(by_file.get(fi['file'], []))

    # header structs (US side): name, documented size if a static assert or size comment exists
    structs = []
    inc = os.path.join(us, 'include')
    for fn in sorted(os.listdir(inc)):
        if not fn.endswith('.h'):
            continue
        p = os.path.join(inc, fn)
        hashes['include/' + fn] = sha1(p)
        raw = open(p, encoding='utf-8', errors='replace').read()
        for m in re.finditer(r'typedef\s+struct\s*(\w*)\s*\{', raw):
            end = raw.find('}', m.end())
            # find the closing of this struct properly (nested braces)
            depth, j = 0, m.end() - 1
            while j < len(raw):
                if raw[j] == '{':
                    depth += 1
                elif raw[j] == '}':
                    depth -= 1
                    if depth == 0:
                        break
                j += 1
            tail = re.match(r'\}\s*(\w+)\s*;', raw[j:])
            name = tail.group(1) if tail else m.group(1)
            size = re.search(r'(?:sizeof\(\s*%s\s*\)\s*==\s*(0x[0-9A-Fa-f]+|\d+))' % re.escape(name or 'X'), raw)
            size_c = re.search(r'/\*[^*]*?\b(0x[0-9A-Fa-f]+|\d+)\s*bytes?\b', raw[max(0, m.start() - 300):m.start()])
            structs.append({'header': 'include/' + fn, 'name': name, 'line': raw[:m.start()].count('\n') + 1,
                            'fields': len(re.findall(r';', raw[m.end():j])),
                            'size': int(size.group(1), 0) if size else None})
    for d in ('README.md', 'LICENSE', 'CONTRIBUTING.md', 'AGENTS.md'):
        if os.path.exists(os.path.join(us, d)):
            hashes[d] = sha1(os.path.join(us, d))
    for fn in sorted(os.listdir(os.path.join(us, 'docs'))):
        hashes['docs/' + fn] = sha1(os.path.join(us, 'docs', fn))

    dump = lambda name, obj: json.dump(obj, open(os.path.join(cache, name), 'w', encoding='utf-8'), indent=0, sort_keys=True)
    dump('us_symbols_index.json', {m: {k: v for k, v in d.items() if k != 'functions'} for m, d in modules.items()})
    dump('us_function_ranges.json', {m: d['functions'] for m, d in modules.items()})
    dump('us_calls.json', calls)
    dump('us_files.json', file_info)
    old = {}
    hp = os.path.join(cache, 'file_hashes.json')
    if os.path.exists(hp):
        old = json.load(open(hp))
    old['us'] = hashes
    dump('file_hashes.json', old)
    si = os.path.join(cache, 'structure_index.json')
    st = json.load(open(si)) if os.path.exists(si) else {}
    st['us'] = structs
    dump('structure_index.json', st)
    tot = sum(len(d['functions']) for d in modules.values())
    print('US modules %d, functions %d, files %d, call lists %d, structs %d' % (
        len(modules), tot, len(file_info), sum(len(v) for v in calls.values()), len(structs)))
    for m, d in sorted(modules.items()):
        st_ = {}
        for f in d['functions']:
            st_[f['status']] = st_.get(f['status'], 0) + 1
        print('  %-18s %5d funcs  text %7s B  imports %4d  exports %3d  %s' % (m, len(d['functions']), d['text_bytes'], len(d['imports']), d['exports'], st_))


if __name__ == '__main__':
    main()
