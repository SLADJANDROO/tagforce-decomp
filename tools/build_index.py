"""Make data/functions_index.json: the list of every game function (module, offset, size). Maintainer-only, run locally.

It reads the generated C of a Tag Force Recomp build (gen/*.c, made from your own copy of the game). Only addresses and
sizes go into the output: no game code. The website and agents use this list as "what exists".

Usage:  python build_index.py <folder with gen/*.c> [data/functions_index.json]
"""
import json
import os
import re
import sys

# The same .prx is sometimes loaded at two bases (e.g. libcharalist and libcharalist_08eeb400). The decomp names one of them;
# the site lists each .prx once, under the variant the decomp uses.
PREFERRED = {'libcharalist': 'libcharalist_08eeb400', 'libduelrecord': 'libduelrecord_08eeb400'}

AREA = {
    'BOOT': 'Resident engine (ehsys): text, graphics, windows, files, sound',
    'libtitle': 'Logo, opening, title screen and main menus',
    'libstory': 'Story mode flow: calendar, partners, places',
    'libfield': 'Story map and 3D field',
    'libduel_eng': 'Duel rules and card effects',
    'libduel_draw': 'Duel presentation: field, cards, animations',
    'libduel_mgr': 'Duel result screen',
    'libshop': 'Card shop',
    'libdeck': 'Deck Edit',
    'libdeck_swap': 'Partner deck swap',
    'libdeck_tutorial': 'Deck building tutorial',
    'libcardalbum': 'Card album (collection)',
    'libcharalist': 'Story character selection',
    'libconv_machine': 'Conversion machine',
    'libduelrecord': 'Duel ranking',
    'libhtml_view': 'Help pages viewer',
    'liblabo': 'Labo',
    'liblimitlist': 'Forbidden/limited list',
    'libpassword': 'Card password entry',
    'librecipe_viewer': 'Deck recipe viewer',
    'libselect_card': 'Card selection screens',
    'libtutorial': 'Duel tutorial',
    'libtutoriallist': 'Tutorial list',
}


def parse_module(path, name):
    with open(path, encoding='utf-8', errors='replace') as f:
        text = f.read()
    m = re.search(r'const FnEntry %s_fns\[\] = \{(.*?)\};' % re.escape(name), text, re.S)
    entries = re.findall(r'\{0x([0-9a-f]{8}), %s_([fe])_[0-9a-f]{8}\}' % re.escape(name), m.group(1))
    val = lambda k: int(re.search(r'\b%s_%s = (0x[0-9a-fA-F]+|\d+)' % (re.escape(name), k), text).group(1), 0)
    base, textsz = val('base'), val('textsz')
    fns = sorted(int(a, 16) for a, kind in entries if kind == 'f')
    secondary = sorted(int(a, 16) for a, kind in entries if kind == 'e')
    end = base + textsz
    out = []
    j = 0
    for i, a in enumerate(fns):
        nxt = fns[i + 1] if i + 1 < len(fns) else end
        n = 0
        while j < len(secondary) and secondary[j] < nxt:
            if secondary[j] >= a:
                n += 1
            j += 1
        out.append([a - base, max(nxt - a, 4), n])
    return base, textsz, out


def main():
    gen = sys.argv[1]
    dest = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(__file__), '..', 'data', 'functions_index.json')
    rows = [l.rstrip('\n').split('\t') for l in open(os.path.join(gen, 'modulos.tsv')) if l.strip()]
    by_prx = {}
    for name, prx in rows:
        by_prx.setdefault(prx, []).append(name)
    modules = []
    for prx, names in by_prx.items():
        plain = min(names, key=len)
        chosen = PREFERRED.get(plain, plain)
        base, textsz, fns = parse_module(os.path.join(gen, chosen + '.c'), chosen)
        variants = {}
        for n in names:
            b, _, _ = parse_module(os.path.join(gen, n + '.c'), n) if n != chosen else (base, 0, 0)
            variants[n] = '%08x' % b
        modules.append({
            'module': plain, 'runtime_name': chosen, 'file': prx, 'area': AREA.get(plain, ''),
            'base': '%08x' % base, 'text_bytes': textsz, 'variants': variants,
            'functions': fns,   # [offset, size in bytes, secondary entry points]
        })
        print('%-20s %5d functions  %8d bytes' % (plain, len(fns), sum(f[1] for f in fns)))
    modules.sort(key=lambda m: (m['module'] != 'BOOT', m['module']))
    os.makedirs(os.path.dirname(os.path.abspath(dest)), exist_ok=True)
    with open(dest, 'w') as f:
        json.dump({'game': 'Yu-Gi-Oh! GX Tag Force (PSP, EU, ULES-00600 v1.01)', 'cpu': 'MIPS Allegrex',
                   'note': 'Function start offsets and sizes only. No game code.', 'modules': modules}, f, separators=(',', ':'))
    print('total %d functions' % sum(len(m['functions']) for m in modules))


if __name__ == '__main__':
    main()
