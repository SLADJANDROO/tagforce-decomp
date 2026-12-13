"""Compare US (include/*.h) and EU (decomp/**/*.h) structures field by field, and line up EU global data addresses with
US data symbols through a measured data-offset delta.

Only names, offsets, widths and sizes are read. Nothing is copied from either code base.
Usage: python compare_structures.py --us <us-reference> --eu-code <tagforcerecomp-preview> --out <research dir>
Writes: cache/structure_index.json (both sides), cache/global_data_map.json, 05_structure_comparison.md
"""
import argparse
import json
import os
import re

WIDTH = {'char': 1, 'signed char': 1, 'unsigned char': 1, 'u8': 1, 's8': 1, 'uint8_t': 1, 'int8_t': 1, 'bool': 1,
         'short': 2, 'unsigned short': 2, 'u16': 2, 's16': 2, 'uint16_t': 2, 'int16_t': 2,
         'int': 4, 'unsigned int': 4, 'unsigned': 4, 'long': 4, 'unsigned long': 4, 'u32': 4, 's32': 4, 'uint32_t': 4,
         'int32_t': 4, 'float': 4, 'DuelCard': 4}
US_BASE = 0x08804000
# which US headers describe the subsystem of each EU decomp folder (pairs are only searched there)
RELATED = {'libduel_eng': ('duel.h', 'card_db.h', 'duel_setup.h'), 'libduel_draw': ('libduel_draw.h', 'dd_'),
           'libduel_mgr': ('libduel_mgr.h',), 'boot': ('menu.h', 'font.h', 'ehsys.h', 'game.h', 'ehfile.h', 'ehfcmd.h', 'modmgr.h'),
           'libfield': ('libfield.h',), 'libtitle': ('libtitle.h', 'menu.h'), 'libstory': ('libstory.h',),
           'libcharalist': ('libcharalist.h',), 'libduelrecord': ('libduelrecord.h',), 'common': ('game.h', 'duel.h', 'ehsys.h')}


def strip_block_comments_keep_offsets(t):
    return t


def parse_structs(text, header, side):
    out = []
    for m in re.finditer(r'(?:typedef\s+)?struct\s+(\w*)\s*\{', text):
        depth, j = 0, m.end() - 1
        while j < len(text):
            if text[j] == '{':
                depth += 1
            elif text[j] == '}':
                depth -= 1
                if depth == 0:
                    break
            j += 1
        body = text[m.end():j]
        tail = re.match(r'\}\s*(\w+)\s*;', text[j:])
        name = (tail.group(1) if tail and side == 'us' else '') or m.group(1)
        if not name:
            continue
        head_comment = re.match(r'\s*/\*\s*(0x[0-9A-Fa-f]+|\d+)\b', text[m.end():m.end() + 80])
        size = int(head_comment.group(1), 0) if head_comment else None
        sa = re.search(r'static_assert\(\s*sizeof\(\s*%s\s*\)\s*==\s*([\w:]+|0x[0-9A-Fa-f]+|\d+)' % re.escape(name), text)
        if sa:
            v = sa.group(1)
            if re.match(r'^(0x[0-9A-Fa-f]+|\d+)$', v):
                size = int(v, 0)
            else:
                c = re.search(r'\b%s\s*=\s*(0x[0-9A-Fa-f]+|\d+)' % re.escape(v.split('::')[-1]), text)
                if c:
                    size = int(c.group(1), 0)
        fields = []
        if depth == 0 and body.count('{') == 0:   # flat structs only (nested unions are listed without fields)
            for fm in re.finditer(r'([A-Za-z_][\w \t\*]*?)\s+(\w+)\s*(\[[^\]]*\])?\s*(?::\s*(\d+))?\s*;[ \t]*(?:/\*\s*\+?(0x[0-9A-Fa-f]+)?([^*]*)\*/)?', body):
                typ, fname, arr, bits, off, note = fm.groups()
                typ = ' '.join(typ.replace('const ', '').split())
                w = WIDTH.get(typ) or (4 if '*' in typ else None)
                fields.append({'name': fname, 'type': typ, 'array': (arr or '').strip('[]'), 'bits': int(bits) if bits else None,
                               'offset': int(off, 16) if off else None, 'width': w, 'note': ' '.join((note or '').split())[:90]})
        out.append({'side': side, 'header': header, 'name': name, 'size': size, 'line': text[:m.start()].count('\n') + 1,
                    'fields': fields})
    return out


def walk_headers(root, sub, side, exts=('.h',)):
    res = []
    base = os.path.join(root, sub)
    for r, _, fns in os.walk(base):
        for fn in sorted(fns):
            if fn.endswith(exts) and 'newlib' not in r and 'gcc-3' not in r:
                p = os.path.join(r, fn)
                rel = os.path.relpath(p, root).replace('\\', '/')
                res += parse_structs(open(p, encoding='utf-8', errors='replace').read(), rel, side)
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--us', required=True)
    ap.add_argument('--eu-code', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--us-sha', default='main')
    ap.add_argument('--eu-sha', default='master')
    a = ap.parse_args()
    cache = os.path.join(a.out, 'cache')
    us = walk_headers(a.us, 'include', 'us')
    eu = walk_headers(a.eu_code, 'decomp', 'eu', ('.h', '.cpp'))
    eu = [s for s in eu if s['fields'] and any(f['offset'] is not None for f in s['fields'])]

    # pair EU structs with US structs: same size, best agreement of (offset, width)
    pairs = []
    for e in eu:
        eo = {(f['offset'], f['width']) for f in e['fields'] if f['offset'] is not None}
        best = None
        folder = e['header'].split('/')[1]
        allowed = RELATED.get(folder, ())
        for u in us:
            hdr = u['header'].split('/')[-1]
            if not any(hdr == x or (x.endswith('_') and hdr.startswith(x)) for x in allowed):
                continue
            if e['size'] is None or u['size'] != e['size']:
                continue
            uo = {(f['offset'], f['width']) for f in u['fields'] if f['offset'] is not None}
            if not uo:
                continue
            agree = len(eo & uo) / max(len(eo), 1)
            if not best or agree > best[0]:
                best = (agree, u)
        if best and best[0] > 0 and len({(f['offset'], f['width']) for f in e['fields'] if f['offset'] is not None} &
                                          {(f['offset'], f['width']) for f in best[1]['fields'] if f['offset'] is not None}) >= 2:
            pairs.append((e, best[1], best[0]))

    # global data: EU constants kX = 0x09.... in libduel_eng vs US libduel_eng data symbols, through a measured delta
    eu_dd = open(os.path.join(a.eu_code, 'decomp', 'libduel_eng', 'duel_data.h'), encoding='utf-8').read()
    eu_base = int(re.search(r'kModuleBase\s*=\s*(0x[0-9A-Fa-f]+)', eu_dd).group(1), 16)
    eu_consts = []
    for f in sorted(os.listdir(os.path.join(a.eu_code, 'decomp', 'libduel_eng'))):
        t = open(os.path.join(a.eu_code, 'decomp', 'libduel_eng', f), encoding='utf-8', errors='replace').read()
        for nm, v in re.findall(r'\b(k\w+)\s*=\s*(0x09[0-9A-Fa-f]{6})\b', t):
            eu_consts.append((nm, int(v, 16), 'decomp/libduel_eng/' + f))
    us_data = {}
    for line in open(os.path.join(a.us, 'symbols', 'libduel_eng.txt'), encoding='utf-8'):
        m = re.match(r'\s*(\w+)\s*=\s*0x([0-9A-Fa-f]+);\s*//\s*type:data', line)
        if m:
            us_data[int(m.group(2), 16)] = m.group(1)
    # anchor: US DuelPlayer table (0x08915E5C per include/duel.h) <-> EU kDuelPlayerRecords
    us_dp = int(re.search(r'DuelPlayer\s*\{\s*/\*\s*0x[0-9A-Fa-f]+,\s*two from (0x[0-9A-Fa-f]+)', open(os.path.join(a.us, 'include', 'duel.h')).read()).group(1), 16)
    eu_dp = dict((n, v) for n, v, _ in eu_consts)['kDuelPlayerRecords']
    delta = (us_dp - US_BASE) - (eu_dp - eu_base)
    gmap = []
    for nm, v, src in eu_consts:
        if v <= eu_base:
            continue
        ua = US_BASE + (v - eu_base) + delta
        hit = us_data.get(ua)
        near = None
        if not hit:
            below = [x for x in us_data if ua - 0x40 <= x < ua]
            if below:
                b = max(below)
                near = '%s+0x%x' % (us_data[b], ua - b)
        gmap.append({'eu_name': nm, 'eu_address': '%08x' % v, 'eu_file': src, 'us_predicted': '%08x' % ua,
                     'us_symbol': hit or '', 'us_nearby': near or ''})

    st = json.load(open(os.path.join(cache, 'structure_index.json'))) if os.path.exists(os.path.join(cache, 'structure_index.json')) else {}
    st['us_fields'] = us
    st['eu'] = eu
    json.dump(st, open(os.path.join(cache, 'structure_index.json'), 'w', encoding='utf-8'), indent=0, sort_keys=True)
    json.dump({'delta_us_minus_eu_module_offset': delta, 'anchor': 'DuelPlayer table', 'entries': gmap},
              open(os.path.join(cache, 'global_data_map.json'), 'w', encoding='utf-8'), indent=0)

    usl = lambda s: 'https://github.com/thiago-cipitelli/tagforce-decomp/blob/%s/%s#L%d' % (a.us_sha, s['header'], s['line'])
    eul = lambda s: 'https://github.com/SLADJANDROO/tagforcerecomp-preview/blob/%s/%s#L%d' % (a.eu_sha, s['header'], s['line'])
    L = ['# 05 Structure comparison', '',
         'Sources: US `thiago-cipitelli/tagforce-decomp@%s` include/*.h; EU `SLADJANDROO/tagforcerecomp-preview@%s` decomp/**. '
         'Generated by `scripts/compare_structures.py`. Offsets come from each project\'s own `+0x..` comments and static_asserts; '
         'none was re-measured against the EU generated code here (see "EU validation").' % (a.us_sha[:12], a.eu_sha[:12]), '',
         '## Summary', '',
         '- US structs parsed: %d (with field offsets: %d). EU structs with offsets: %d.' % (len(us), sum(1 for s in us if any(f['offset'] is not None for f in s['fields'])), len(eu)),
         '- EU structs with a same-size US struct from the same subsystem headers sharing 2+ field offsets: %d.' % len(pairs),
         '- Data-offset delta in libduel_eng (US module offset minus EU module offset), anchored on the player-record table: **0x%X** (%d bytes). '
         'The EU libduel_eng code is 14,728 bytes smaller than US (`03_module_compatibility.csv`), so the data after it moves by about that much. '
         'This is STRONG INFERENCE for nearby globals and must be re-checked per address.' % (delta, delta), '',
         '## Struct pairs (same size, matching offsets)', '']
    for e, u, agree in sorted(pairs, key=lambda p: -p[2]):
        label = 'STRONG INFERENCE' if agree >= 0.75 else 'WEAK INFERENCE'
        L += ['### EU `%s` (%s B) ↔ US `%s` — %s, %.0f%% of EU field offsets/widths also in US' % (e['name'], e['size'], u['name'], label, 100 * agree), '',
              'EU: [%s:%d](%s) · US: [%s:%d](%s)' % (e['header'], e['line'], eul(e), u['header'], u['line'], usl(u)), '',
              '| offset | EU field (width) | US field (width) | agree | EU validation |', '|---|---|---|---|---|']
        uf = {f['offset']: f for f in u['fields'] if f['offset'] is not None}
        ef = {f['offset']: f for f in e['fields'] if f['offset'] is not None}
        for off in sorted(set(uf) | set(ef)):
            x, y = ef.get(off), uf.get(off)
            ok = 'yes' if x and y and x['width'] == y['width'] else ('width differs' if x and y else '-')
            fmt = lambda f: '`%s`%s (%s)' % (f['name'], '[%s]' % f['array'] if f['array'] else '', f['width'] or '?') if f else ''
            L.append('| +0x%03X | %s | %s | %s | %s |' % (off, fmt(x), fmt(y), ok, 'EU comment' if x else 'NOT_CHECKED'))
        L.append('')
    L += ['## Known record anchors (CONFIRMED in both sources)', '',
          '| Record | US | EU | Status |', '|---|---|---|---|',
          '| Player record stride | `DuelPlayer` 0xFAC (include/duel.h) | `kPlayerRecordStride = 0xFAC` (duel_data.h) | CONFIRMED equal size |',
          '| Field zone record | `DuelSlot` 0x14 | `FieldCardSlot` 0x14 (static_assert) | CONFIRMED equal size; field meaning see table above |',
          '| Effect-list entry | `DuelEffect` 8 | `CardEffectEntry` 8 (static_assert) | CONFIRMED equal size |',
          '| Player flags word | `DuelPlayer.flags` +0x11C | `kPlayerStateFlagsOffset = 0x11C` | CONFIRMED same offset |', '',
          '## EU libduel_eng globals mapped to US data symbols', '',
          'Predicted US address = US base + (EU address - EU base) + delta. A hit on a named US data symbol is STRONG INFERENCE '
          '(an exact landing on a symbol boundary is unlikely by chance); a "nearby" hit is WEAK INFERENCE. Verify each in EU generated code before renaming anything.', '',
          '| EU constant | EU address | US predicted | US symbol | US nearby |', '|---|---|---|---|---|']
    for g in gmap:
        L.append('| `%s` | %s | %s | %s | %s |' % (g['eu_name'], g['eu_address'], g['us_predicted'], ('`%s`' % g['us_symbol']) if g['us_symbol'] else '', g['us_nearby']))
    hits = sum(1 for g in gmap if g['us_symbol'])
    L += ['', '%d of %d EU globals land exactly on a named US data symbol.' % (hits, len(gmap)), '',
          '## EU validation still needed', '',
          '- Every offset above is from comments. Before changing an EU struct: confirm each field\'s load/store width (`LHU`/`LW`/`LBU`) in the EU generated C of two or more functions that use it (local only).',
          '- Bitfield meanings (face-up, defense, card-id mask) must be checked against EU code paths that set them.',
          '- Do not copy US header text into the MIT EU repository (GPL-3.0). Write EU names from the verified behaviour.']
    open(os.path.join(a.out, '05_structure_comparison.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print('US structs %d, EU structs %d, pairs %d, delta 0x%X, globals %d (exact hits %d)' % (len(us), len(eu), len(pairs), delta, len(gmap), hits))


if __name__ == '__main__':
    main()
