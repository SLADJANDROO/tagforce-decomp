"""Build the US (ULUS-10136) -> EU (ULES-00600) function crosswalk.

Evidence used, strongest first:
  1. NID identity: an EU export (e.g. a BOOT/ehsys or libduel_eng export) whose NID is imported by name in the US symbols.
  2. Layout alignment: per module, the US and EU function-size sequences are aligned (difflib); runs of equal sizes in the
     same order are layout matches.
  3. Call-graph agreement: the functions a US function calls (from its C source), mapped through the alignment and NIDs,
     compared with the functions the EU generated code calls (local build only).
  Names are never used as proof.

Inputs: research cache from inventory_reference.py, the EU index repo (data/functions_index.json, data/names.json),
the EU code checkout (decomp/ for swaps), and optionally the local EU generated C (gen/*.c, never copied anywhere).
Usage: python build_function_crosswalk.py --out <research dir> --eu-index <tagforce-decomp> --eu-code <tagforcerecomp-preview>
                                          [--eu-gen <gen dir>] [--status-json <file or URL>]
Writes: cache/eu_function_index.json, cache/eu_names_index.json, cache/module_map.json, 03_module_compatibility.csv,
        04_function_crosswalk.csv
"""
import argparse
import csv
import difflib
import json
import os
import re
import sys
import urllib.request

US_BASE = 0x08804000
REPO_US = 'https://github.com/thiago-cipitelli/tagforce-decomp/blob/%s/%s'


def load_json(p):
    if p.startswith('http'):
        with urllib.request.urlopen(urllib.request.Request(p, headers={'User-Agent': 'tf-research'}), timeout=30) as r:
            return json.load(r)
    return json.load(open(p, encoding='utf-8'))


def parse_gen(path, rt):
    """From one generated module: entry addresses (f/e), import stubs addr->nid, exports nid->addr, callees per entry."""
    text = open(path, encoding='utf-8', errors='replace').read()
    m = re.search(r'const FnEntry %s_fns\[\] = \{(.*?)\};' % re.escape(rt), text, re.S)
    entries = [(int(a, 16), k) for a, k in re.findall(r'\{0x([0-9a-f]{8}), %s_([fe])_[0-9a-f]{8}\}' % re.escape(rt), m.group(1))]
    imports = {}
    m = re.search(r'const ImportEntry %s_imports\[\] = \{(.*?)\};' % re.escape(rt), text, re.S)
    if m:
        for a, nid, lib in re.findall(r'\{0x([0-9a-f]{8}), 0x([0-9a-f]{8}), "(\w*)"', m.group(1)):
            imports[int(a, 16)] = (nid.upper(), lib)
    exports = {}
    m = re.search(r'const ExportEntry %s_exports\[\] = \{(.*?)\};' % re.escape(rt), text, re.S)
    if m:
        for nid, a in re.findall(r'\{0x([0-9a-f]{8}), 0x([0-9a-f]{8})', m.group(1)):
            exports[nid.upper()] = int(a, 16)
    calls = {}
    for fm in re.finditer(r'^void %s_([fe])_([0-9a-f]{8})\(CPU \*c\)\s*\{' % re.escape(rt), text, re.M):
        start = fm.end()
        end = text.find('\nvoid %s_' % rt, start)
        body = text[start:end if end > 0 else len(text)]
        loc = [int(x, 16) for x in re.findall(r'\b%s_[fe]_([0-9a-f]{8})\(c\)' % re.escape(rt), body)]
        far = [int(x, 16) for x in re.findall(r'psp_call\(c,\s*0x([0-9a-f]{8})\)', body)]
        calls[int(fm.group(2), 16)] = (loc, far)
    return entries, imports, exports, calls


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--out', required=True)
    ap.add_argument('--eu-index', required=True)
    ap.add_argument('--eu-code', required=True)
    ap.add_argument('--eu-gen')
    ap.add_argument('--status-json', help='EU site status.json (file or URL); default: the index repo site/api/v1')
    ap.add_argument('--us-sha', default='main')
    a = ap.parse_args()
    out = os.path.abspath(a.out)
    cache = os.path.join(out, 'cache')
    us_funcs = json.load(open(os.path.join(cache, 'us_function_ranges.json')))
    us_syms = json.load(open(os.path.join(cache, 'us_symbols_index.json')))
    us_calls = json.load(open(os.path.join(cache, 'us_calls.json')))
    idx = json.load(open(os.path.join(a.eu_index, 'data', 'functions_index.json')))
    names = json.load(open(os.path.join(a.eu_index, 'data', 'names.json'), encoding='utf-8'))
    sys.path.insert(0, os.path.join(a.eu_index, 'tools'))
    import scan_swaps
    swaps, _ = scan_swaps.scan(a.eu_code)
    variant = {}
    for m in idx['modules']:
        for v in m['variants']:
            variant[v] = m['module']
    eu_swap = {(variant.get(s['module']), s['offset']): s['name'] for s in swaps}
    status = load_json(a.status_json or os.path.join(a.eu_index, 'site', 'api', 'v1', 'status.json'))

    # US name -> nid, from every module's import list (the same function is imported by many modules)
    us_name_nid, us_nid_name = {}, {}
    for mod, d in us_syms.items():
        for i in d['imports']:
            if i['nid']:
                us_name_nid[i['name']] = i['nid']
                us_nid_name.setdefault(i['nid'], (i['from'], i['name']))
    us_addr_by_name = {}
    for mod, fl in us_funcs.items():
        for f in fl:
            for n in [f['name']] + f.get('aliases', []):
                us_addr_by_name.setdefault(n, (mod, int(f['address'], 16)))

    module_rows, rows, eu_cache, module_map = [], [], {}, {}
    for m in idx['modules']:
        mod, rt = m['module'], m['runtime_name']
        base = int(m['variants'][rt], 16)
        eu_f = [(base + off, size) for off, size, _ in m['functions']]
        us = us_funcs.get(mod, [])
        gen_path = os.path.join(a.eu_gen, rt + '.c') if a.eu_gen else None
        have_gen = bool(gen_path and os.path.exists(gen_path))
        entries, imports, exports, calls = (parse_gen(gen_path, rt) if have_gen else ([], {}, {}, {}))
        f_starts = [x for x, _ in eu_f]
        # parent function of any EU entry address
        import bisect

        def parent(addr):
            i = bisect.bisect_right(f_starts, addr) - 1
            return f_starts[i] if i >= 0 and addr < f_starts[i] + eu_f[i][1] else None

        # alignment on size sequences: EU functions (f only) vs US functions
        sm = difflib.SequenceMatcher(None, [s for _, s in eu_f], [f['size'] for f in us], autojunk=False)
        pair = {}       # us index -> (eu index, kind)
        opcodes = sm.get_opcodes()
        for tag, i1, i2, j1, j2 in opcodes:
            if tag == 'equal':
                for k in range(i2 - i1):
                    pair[j1 + k] = (i1 + k, 'equal', i2 - i1)
            elif tag == 'replace' and (i2 - i1) == (j2 - j1):
                for k in range(i2 - i1):
                    pair[j1 + k] = (i1 + k, 'replace', i2 - i1)
        # NID identity (exports)
        nid_pair = {}
        for nid, eaddr in exports.items():
            if nid in us_nid_name:
                lib, uname = us_nid_name[nid]
                ua = us_addr_by_name.get(uname)
                if ua and ua[0] == mod:
                    nid_pair[ua[1]] = (eaddr, nid, uname)
        us_to_eu = {int(us[j]['address'], 16): eu_f[i][0] for j, (i, _, _) in pair.items()}
        for ua, (ea, _, _) in nid_pair.items():
            us_to_eu[ua] = ea

        def eu_callees(ea):
            if not have_gen:
                return None
            out = set()
            for e_addr, kind in [(ea, 'f')] + [(x, k) for x, k in entries if k == 'e' and parent(x) == ea]:
                loc, far = calls.get(e_addr, ([], []))
                for t in loc + far:
                    if t in imports:
                        out.add('nid:' + imports[t][0])
                    else:
                        p = parent(t)
                        if p is not None and p != ea:
                            out.add('%08x' % p)
            return out

        def us_callees_mapped(ua_hex):
            got, unmapped = set(), 0
            for c in us_calls.get(mod, {}).get(ua_hex, []):
                if c.startswith('imp:'):
                    nid = us_name_nid.get(c[4:])
                    if nid:
                        got.add('nid:' + nid)
                    else:
                        unmapped += 1
                else:
                    e = us_to_eu.get(int(c, 16))
                    if e is None:
                        unmapped += 1
                    else:
                        got.add('%08x' % e)
            return got, unmapped

        # second pass: inside changed regions (no equal-size pairing), pair the leftovers by call-graph similarity
        if have_gen:
            taken_eu = {i for i, _, _ in pair.values()}
            for tag, i1, i2, j1, j2 in opcodes:
                if tag == 'equal' or (tag == 'replace' and (i2 - i1) == (j2 - j1)):
                    continue
                cands = []
                eu_sets = {i: eu_callees(eu_f[i][0]) for i in range(i1, i2) if i not in taken_eu}
                for j in range(j1, j2):
                    if j in pair or us[j]['address'] not in us_calls.get(mod, {}):
                        continue
                    uc, un = us_callees_mapped(us[j]['address'])
                    if len(uc) < 2:
                        continue
                    for i, ec in eu_sets.items():
                        if not ec:
                            continue
                        ratio = eu_f[i][1] / us[j]['size']
                        if not 0.5 <= ratio <= 2:
                            continue
                        inter = len(uc & ec)
                        score = inter / len(uc | ec)
                        if inter >= 2 and score >= 0.5:
                            cands.append((score, inter, j, i))
                used_j, used_i = set(), set()
                for score, inter, j, i in sorted(cands, reverse=True):
                    if j in used_j or i in used_i:
                        continue
                    used_j.add(j)
                    used_i.add(i)
                    pair[j] = (i, 'gap', round(score, 2))
                    us_to_eu[int(us[j]['address'], 16)] = eu_f[i][0]

        counts = {}
        eu_paired = set()
        for j, f in enumerate(us):
            ua = int(f['address'], 16)
            ev, cls, conf, eid, eaddr, esize = [], 'NO_MATCH_FOUND', 0, '', '', ''
            if ua in nid_pair:
                ea, nid, _ = nid_pair[ua]
                i = f_starts.index(ea) if ea in f_starts else None
                ev.append('export NID %s identical' % nid)
                cls, conf = 'STRONG_EQUIVALENT', 90
                if i is not None:
                    esize = eu_f[i][1]
                    if esize == f['size']:
                        cls, conf = 'EXACT_LAYOUT', 95
                        ev.append('same size %d' % esize)
                    else:
                        ev.append('size US %d / EU %d' % (f['size'], esize))
                eaddr = ea
            elif j in pair:
                i, kind, run = pair[j]
                ea, esize = eu_f[i]
                eaddr = ea
                if kind == 'gap':
                    ev.append('paired inside a changed region by call-graph similarity %.2f (size US %d / EU %d)' % (run, f['size'], esize))
                    cls, conf = 'PROBABLE', 45
                elif kind == 'equal':
                    ev.append('size-sequence alignment: equal run of %d (size %d)' % (run, esize))
                    cls, conf = 'PROBABLE', 55 if run >= 3 else 40
                else:
                    ev.append('positional pair inside a changed run of %d (size US %d / EU %d)' % (run, f['size'], esize))
                    cls, conf = 'PROBABLE', 30
            if eaddr != '':
                ec = eu_callees(eaddr)
                uc, un = us_callees_mapped(f['address'])
                n_us = len(us_calls.get(mod, {}).get(f['address'], []))
                if ec is None:
                    ev.append('call graph NOT_CHECKED (no local EU build)')
                elif f['address'] not in us_calls.get(mod, {}):
                    ev.append('call graph NOT_CHECKED (US function body not parsed)')
                else:
                    inter, union = uc & ec, uc | ec
                    if union:
                        agree = len(inter) / len(union)
                        ev.append('call-graph agreement %d/%d (US unmapped %d)' % (len(inter), len(union), un))
                        if agree == 1 and un == 0:
                            if esize == f['size'] and cls in ('PROBABLE', 'STRONG_EQUIVALENT'):
                                cls, conf = 'EXACT_LAYOUT', max(conf, 85 if len(union) >= 2 else 75)
                            elif cls == 'PROBABLE':
                                cls, conf = 'STRONG_EQUIVALENT', 70
                        elif agree >= 0.6:
                            conf = min(conf + 10, 80)
                        elif agree < 0.3 and len(union) >= 3:
                            cls, conf = ('RELATED_ONLY', 20) if cls == 'PROBABLE' else (cls, conf - 20)
                            ev.append('call graphs disagree')
                    elif n_us == 0:
                        ev.append('leaf on both sides (no calls)')
                        if esize == f['size'] and cls == 'PROBABLE' and pair[j][1] == 'equal' and pair[j][2] >= 3:
                            conf = 60
                eid = '%s:%08x' % (mod, eaddr)
                eu_paired.add(eaddr)
            counts[cls] = counts.get(cls, 0) + 1
            off = int(eaddr) - base if eaddr != '' else None
            nm = names.get(eid, {})
            rows.append({
                'us_module': mod, 'us_address': f['address'], 'us_name': f['name'], 'us_source_file': f['src'],
                'us_range': '%s-%08x' % (f['address'], ua + f['size']), 'us_status': f['status'],
                'eu_module': mod if eid else '', 'eu_function_id': eid, 'eu_address': '%08x' % eaddr if eid else '',
                'eu_name': eu_swap.get((mod, off), '') or nm.get('name', ''),
                'eu_status': 'done' if (mod, off) in eu_swap else ('todo' if eid else ''),
                'match_class': cls, 'confidence': conf, 'evidence': '; '.join(ev),
                'behavior_summary': '', 'dependencies': len(us_calls.get(mod, {}).get(f['address'], [])),
                'regional_risks': '', 'review_status': 'auto (unreviewed)',
                'license_status': 'REFERENCE_ONLY / PERMISSION_REQUIRED (US source is GPL-3.0)',
                'provenance': REPO_US % (a.us_sha, f['src'] if f['src'] else 'symbols/%s.txt' % mod),
            })
        sm_ratio = len([1 for j in pair if pair[j][1] == 'equal']) / max(len(us), len(eu_f), 1)
        st = next((x for x in status['modules'] if x['module'] == mod), {})
        usd = us_syms.get(mod, {})
        shared = 'structurally shared' if sm_ratio > 0.9 else ('partially shared' if sm_ratio > 0.5 else 'unknown')
        module_rows.append({
            'module': mod, 'us_file': 'USRDIR/gmodule/%s.prx' % mod if mod != 'BOOT' else 'SYSDIR/BOOT.BIN', 'us_functions': len(us),
            'us_text_bytes': usd.get('text_bytes'), 'us_matched': sum(1 for f in us if f['status'] == 'matched'),
            'eu_file': m['file'], 'eu_runtime_name': rt, 'eu_base': '%08x' % base, 'eu_functions': len(eu_f),
            'eu_text_bytes': m['text_bytes'], 'eu_done': st.get('done', ''), 'text_bytes_equal': usd.get('text_bytes') == m['text_bytes'],
            'size_sequence_equal_ratio': round(sm_ratio, 3), 'export_nid_matches': len(nid_pair),
            'exact_layout': counts.get('EXACT_LAYOUT', 0), 'strong': counts.get('STRONG_EQUIVALENT', 0), 'probable': counts.get('PROBABLE', 0),
            'related': counts.get('RELATED_ONLY', 0), 'no_match': counts.get('NO_MATCH_FOUND', 0), 'eu_unpaired': len(eu_f) - len(eu_paired),
            'classification': shared, 'call_graph_checked': have_gen,
        })
        module_map[mod] = {'us_base': '%08x' % US_BASE, 'eu_base': '%08x' % base, 'eu_runtime_name': rt}
        eu_cache[mod] = {'base': '%08x' % base, 'runtime_name': rt, 'functions': [[('%08x' % x), s] for x, s in eu_f]}
        print('%-18s US %5d EU %5d  equal-run %5.1f%%  exact %5d strong %4d probable %5d related %3d none %4d  nid %4d' % (
            mod, len(us), len(eu_f), 100 * sm_ratio, counts.get('EXACT_LAYOUT', 0), counts.get('STRONG_EQUIVALENT', 0),
            counts.get('PROBABLE', 0), counts.get('RELATED_ONLY', 0), counts.get('NO_MATCH_FOUND', 0), len(nid_pair)))

    dump = lambda n, o: json.dump(o, open(os.path.join(cache, n), 'w', encoding='utf-8'), indent=0, sort_keys=True)
    dump('eu_function_index.json', eu_cache)
    dump('eu_names_index.json', names)
    dump('module_map.json', module_map)
    with open(os.path.join(out, '03_module_compatibility.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(module_rows[0]))
        w.writeheader()
        w.writerows(module_rows)
    with open(os.path.join(out, '04_function_crosswalk.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: (r['us_module'], r['us_address'])))
    tot = {}
    for r in rows:
        tot[r['match_class']] = tot.get(r['match_class'], 0) + 1
    print('TOTAL', len(rows), tot)


if __name__ == '__main__':
    main()
