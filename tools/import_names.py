"""Copy the plain-English names from the Reverse Engineering Library into data/names.json (maintainer-only).

Each library row has an absolute address. Many modules load at the same address at different times, so a row is matched to
the module that has a function starting exactly there; BOOT wins, then the module the row's Area points to.

Usage:  python import_names.py <ReverseEngineeringLibrary/TagForce1_EU/functions.csv>
"""
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
AREA_HINT = {
    'Duel screen': 'libduel_draw', 'Deck Edit': 'libdeck', 'Deck Edit / duel': 'libdeck', 'Duel engine': 'libduel_eng',
    'CPU AI': 'libduel_eng', 'Card shop': 'libshop', 'Title': 'libtitle', 'Title menu': 'libtitle', 'Duel manager': 'libduel_mgr',
    'Duel end': 'libduel_mgr', 'Card panel': 'libdeck', 'Camera': 'libduel_draw',
}


def main():
    idx = json.load(open(os.path.join(HERE, '..', 'data', 'functions_index.json')))
    starts = {}
    for m in idx['modules']:
        base = int(m['variants'][m['runtime_name']], 16)
        for off, size, _ in m['functions']:
            starts.setdefault(base + off, []).append(m['module'])
    out = {}
    for r in csv.DictReader(open(sys.argv[1], encoding='utf-8-sig')):
        try:
            a = int(r['Address'], 16)
        except ValueError:
            continue
        mods = starts.get(a, [])
        if not mods:
            continue
        hint = AREA_HINT.get(r['Area'])
        mod = 'BOOT' if 'BOOT' in mods else (hint if hint in mods else (mods[0] if len(mods) == 1 else None))
        if not mod:
            continue
        out['%s:%08x' % (mod, a)] = {'name': r['Name'], 'what': r['What it does (plain English)'], 'watch_out': r['Watch out']}
    with open(os.path.join(HERE, '..', 'data', 'names.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, indent=0, ensure_ascii=False)
    print('%d names matched' % len(out))


if __name__ == '__main__':
    main()
