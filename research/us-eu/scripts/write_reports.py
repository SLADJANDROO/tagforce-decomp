"""Write the data-driven reports from the research caches and the crosswalk:
02_us_project_inventory.md, 06_duel_behavior_catalogue.md, 08_priority_work_queue.md (+ .csv), cache/manifest.json.
Only names, addresses, counts and file paths are written (no source code).
Usage: python write_reports.py --out <research dir> --us-sha <sha> --eu-sha <sha> --index-sha <sha>
"""
import argparse
import collections
import csv
import datetime as dt
import json
import os
import re

TOPICS = [
    ('Duel initialization and reset', 'libduel_eng', r'^(duel_start|deck_setup|duel_api|duel_net)$'),
    ('Turn, phase and command flow', 'libduel_eng', r'^(duel_cmds|control|req_step|req_088D28F8|duel_event|duel_counters)$'),
    ('Drawing cards and piles', 'libduel_eng', r'^(duel_draws|piles|duel_hand)$'),
    ('Summoning, tribute and placement', 'libduel_eng', r'^(tribute|card_place)$'),
    ('Activation legality and conditions', 'libduel_eng', r'^(act_cond2?|rules_check|duel_checks|duel_reqs2?|req_effect)$'),
    ('Chain building and resolution', 'libduel_eng', r'^(chain_prompt|chain_resolve)$'),
    ('Target selection and restrictions', 'libduel_eng', r'^(act_target|attack_target|duel_pick)$'),
    ('Card movement between zones', 'libduel_eng', r'^(duel_moves|hand|hand_add|grave|leave_field)$'),
    ('Card effects (per-card scripts)', 'libduel_eng', r'^(effects_.*|act_apply)$'),
    ('Effect lists, modifiers, immunity', 'libduel_eng', r'^(effect_list|effect_live|effect_mod|effect_scan|immunity|protect|stat_reason)$'),
    ('Field queries (counts, finds, stats)', 'libduel_eng', r'^(field_.*|card_find|card_desc)$'),
    ('Battle, damage and LP', 'libduel_eng', r'^(attack|attack_check|battle_.*|direct_attack|duel_lp)$'),
    ('CPU AI and legal-move generation', 'libduel_eng', r'^(ai_.*)$'),
    ('Duel end and result hand-off', 'libduel_eng', r'^(duel_end|duel_finish|duel_result)$'),
    ('Duel messages and dialog', 'libduel_eng', r'^(duel_text|msg|duel_dialog)$'),
    ('Duel UI: board, zones, cursor, field', 'libduel_draw', r'^dd_(board|field.*|zone_cmd|slot|cursor_model|arrow|view|duel_view|scene.*|fieldcam|cam)$'),
    ('Duel UI: cards, hand, movement', 'libduel_draw', r'^dd_(card_.*|hand|cmove|cobj2?|pick|select_anim|mon_anim)$'),
    ('Duel UI: effect visuals', 'libduel_draw', r'^dd_(fx.*|cutin|ryusen|dice|roll|counter)$'),
    ('Duel UI: LP and HUD', 'libduel_draw', r'^dd_(lp.*|ui_.*|info|wline|pad_guide|wait_dots)$'),
    ('Duel UI: menus, prompts, help', 'libduel_draw', r'^dd_(action_menu|chain_menu|prompt_win|msg_win|list_input|menu_hooks|help_.*|caption_box|duel_options|debug_menu)$'),
    ('Duel UI: characters, faces, voice', 'libduel_draw', r'^dd_(chara.*|chr.*|face|voice|cutin)$'),
    ('Duel UI: tasks, events, resources', 'libduel_draw', r'^dd_(task.*|event.*|res|rstate|tex|cache|api|sfx|disc_hook|ease)$'),
    ('Result screen, rewards, story outcome', 'libduel_mgr', r'^dmgr_.*$'),
]
STRUCTS = {
    'libduel_eng': 'DuelPlayer (0xFAC), DuelSlot (0x14), DuelCard (4), DuelEffect (8); globals duel, duel_effects, duel_turn_player, duel_phase',
    'libduel_draw': 'libduel_draw.h scene/draw records; dd_*.h; reads libduel_eng state through its 143 exports',
    'libduel_mgr': 'libduel_mgr.h result/event records; imports libduel_eng (143) and libduel_draw (38)',
}
CARD_SPECIFIC = re.compile(r'(effects_|ai_|act_apply|card_desc)')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--out', required=True)
    ap.add_argument('--us-sha', required=True)
    ap.add_argument('--eu-sha', required=True)
    ap.add_argument('--index-sha', required=True)
    ap.add_argument('--eu-code', help='EU code checkout, for the nid:: name comparison (12)')
    a = ap.parse_args()
    out, cache = a.out, os.path.join(a.out, 'cache')
    today = dt.date.today().isoformat()
    head = ('Sources: US `thiago-cipitelli/tagforce-decomp@%s` (GPL-3.0) · EU `SLADJANDROO/tagforcerecomp-preview@%s` (MIT) · '
            'EU index `SLADJANDROO/tagforce-decomp@%s` · generated %s by `scripts/write_reports.py`.' % (a.us_sha[:12], a.eu_sha[:12], a.index_sha[:12], today))
    rows = list(csv.DictReader(open(os.path.join(out, '04_function_crosswalk.csv'), encoding='utf-8')))
    mods = list(csv.DictReader(open(os.path.join(out, '03_module_compatibility.csv'), encoding='utf-8')))
    syms = json.load(open(os.path.join(cache, 'us_symbols_index.json')))
    files = json.load(open(os.path.join(cache, 'us_files.json')))
    calls = json.load(open(os.path.join(cache, 'us_calls.json')))
    st = json.load(open(os.path.join(cache, 'structure_index.json')))
    US = 'https://github.com/thiago-cipitelli/tagforce-decomp/blob/%s/' % a.us_sha
    stem = lambda p: os.path.splitext(os.path.basename(p))[0]

    # ---------------- 02 inventory
    L = ['# 02 US project inventory', '', head, '',
         '| Module | Functions | matched / asm | .text bytes | Source files | Imports | Exports |', '|---|---|---|---|---|---|---|']
    fcount = collections.Counter(f['module'] for f in files)
    stat = collections.defaultdict(collections.Counter)
    for r in rows:
        stat[r['us_module']][r['us_status']] += 1
    for m in sorted(syms):
        d = syms[m]
        L.append('| %s | %d | %d / %d | %s | %d | %d | %d |' % (m, sum(stat[m].values()), stat[m]['matched'], stat[m]['asm'], d['text_bytes'],
                                                             fcount[m], len(d['imports']), d['exports']))
    L += ['', 'Totals: %d functions, %d source files, %d US functions with a parsed call list, %d structs in include/.' % (
        len(rows), len(files), sum(len(v) for v in calls.values()), len(st.get('us', []))), '',
        '## Documentation in the US repository', '',
        '| File | Topic |', '|---|---|',
        '| [README.md](%sREADME.md) | Goals, PC port on Linux, build, mods. Verification = byte matching with Metrowerks `mwccpsp`. |' % US,
        '| [docs/progress.md](%sdocs/progress.md) | Per-module matching %%, remaining `@asm` functions (Portuguese). |' % US,
        '| [docs/architecture.md](%sdocs/architecture.md) | Boot, ehfile VFS, ehscript scene thread, modmgr, graphics, threads, MSL libc, imports, EHP format, gmodules, engine subsystems, NIDs. |' % US,
        '| [docs/gmodules.md](%sdocs/gmodules.md) | Three module kinds (scene / sub-screen library / imported library), scene id table, import graph, main state machines. |' % US,
        '| [docs/formats.md](%sdocs/formats.md) | EHP, GIM textures, card database (`duelsys/cardinfo_<lang>.ehp`) and other file formats. |' % US,
        '| [docs/build.md](%sdocs/build.md), [docs/matching.md](%sdocs/matching.md) | Toolchain and matching notes (very large). |' % (US, US),
        '| [docs/port_survey.md](%sdocs/port_survey.md) | What the PC port needs from the platform layer. |' % US,
        '| [symbols/*.txt](%ssymbols) | splat symbol tables: name, address, status, source file, export/import + NID. |' % US,
        '| [config/*.yaml](%sconfig) | splat segment layout: every module linked at 0x08804000. |' % US, '',
        '## Key layout facts (CONFIRMED from the US files)', '',
        '- Every US module (BOOT and each .prx) is linked at **0x08804000**; EU Recomp loads overlay modules at their runtime bases (e.g. 0x08EFCA00, 0x09E6B800 for libduel_eng). Compare by module-relative offset only.',
        '- libduel_eng exports 143 functions by NID, imported by libduel_draw, libduel_mgr and libtutorial; libduel_draw exports 38.',
        '- BOOT (libehsys) is imported by NID by every module; the US symbol tables name 1,245 of these imports.']
    open(os.path.join(out, '02_us_project_inventory.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')

    # ---------------- 06 behaviour catalogue
    L = ['# 06 Duel behaviour catalogue', '', head, '',
         'Each topic lists the US source files that implement it (by file name; see the file for behaviour), how many of their functions '
         'have an EU counterpart, and how many of those are already done in EU. Function names are the US project\'s names, '
         'quoted as identifiers only. Behaviour descriptions here are short and factual; read the US file for detail. '
         '**Do not paste US code into the EU repository (GPL-3.0 → MIT).**', '',
         'Legend: exact = EXACT_LAYOUT, strong = STRONG_EQUIVALENT (see `04_function_crosswalk.csv`).', '']
    by_file = collections.defaultdict(list)
    for r in rows:
        by_file[(r['us_module'], stem(r['us_source_file']))].append(r)
    for title, mod, pat in TOPICS:
        fl = sorted({k[1] for k in by_file if k[0] == mod and re.match(pat, k[1])})
        rs = [r for f in fl for r in by_file[(mod, f)]]
        if not rs:
            continue
        ex = sum(r['match_class'] == 'EXACT_LAYOUT' for r in rs)
        sg = sum(r['match_class'] == 'STRONG_EQUIVALENT' for r in rs)
        done = sum(r['eu_status'] == 'done' for r in rs)
        named = [r for r in rs if not re.match(r'(func|FUN)_', r['us_name'])]
        sample = sorted(named, key=lambda r: -int(r['dependencies']))[:6]
        risk = 'card IDs / card pool: UNVERIFIED_REGIONALLY' if CARD_SPECIFIC.search(' '.join(fl)) else 'low (engine logic)'
        L += ['## %s' % title, '',
              '- **US files** (%d): %s' % (len(fl), ', '.join('[%s](%ssrc/%s/%s.c)' % (f, US, mod, f) for f in fl[:14]) + (' … +%d more' % (len(fl) - 14) if len(fl) > 14 else '')),
              '- **Functions:** %d US · EU counterpart exact %d, strong %d · EU already done %d' % (len(rs), ex, sg, done),
              '- **Central functions (most calls):** %s' % ', '.join('`%s` → %s' % (r['us_name'], r['eu_function_id'] or 'no EU match') for r in sample),
              '- **Structures:** %s' % STRUCTS.get(mod, ''),
              '- **Regional risk:** %s' % risk, '']
    open(os.path.join(out, '06_duel_behavior_catalogue.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')

    # ---------------- 08 priority work queue
    done_ids = {r['eu_function_id'] for r in rows if r['eu_status'] == 'done'}
    us2eu = {(r['us_module'], r['us_address']): r['eu_function_id'] for r in rows if r['eu_function_id']}
    weight = {'libduel_eng': 3.0, 'libduel_draw': 2.0, 'libduel_mgr': 1.2}
    cand = []
    for r in rows:
        if r['eu_status'] != 'todo' or r['match_class'] not in ('EXACT_LAYOUT', 'STRONG_EQUIVALENT') or int(r['confidence']) < 75:
            continue
        if re.match(r'(func|FUN)_', r['us_name']):
            continue
        size = int(r['us_range'].split('-')[1], 16) - int(r['us_address'], 16)
        cl = calls.get(r['us_module'], {}).get(r['us_address'], [])
        local = [c for c in cl if not c.startswith('imp:')]
        pending = [c for c in local if us2eu.get((r['us_module'], c)) not in done_ids]
        helper = bool(re.search(r'(_is_|_has_|_get|_count|_find|_check|_can|_num|^is_|^get_|^count_|_flag|_type|_level|_attr)', r['us_name']))
        card = bool(CARD_SPECIFIC.search(stem(r['us_source_file'])))
        score = int(r['confidence']) * weight.get(r['us_module'], 0.6) * (1.5 if helper else 1) * (1.4 if not pending else 1 / (1 + len(pending))) \
            * (1.0 if size <= 200 else 0.7 if size <= 600 else 0.4) * (0.7 if card else 1)
        effort = 'XS' if size < 64 else 'S' if size < 200 else 'M' if size < 600 else 'L' if size < 2000 else 'XL'
        callers = sum(1 for m, d in calls.items() if m == r['us_module'] for v in d.values() if r['us_address'] in v)
        exported = 'export NID' in r['evidence']
        saved = 'HIGH' if exported or (helper and callers >= 5) or callers >= 15 else 'MEDIUM' if callers >= 2 or helper else 'LOW'
        cand.append({'score': round(score, 1), 'eu_function_id': r['eu_function_id'], 'eu_name': r['eu_name'], 'us_name': r['us_name'],
                     'us_file': r['us_source_file'], 'us_address': r['us_address'], 'match': r['match_class'], 'confidence': r['confidence'],
                     'size': size, 'effort': effort, 'callers_in_module': callers, 'exported': exported, 'calls_pending': len(pending), 'calls_total': len(cl),
                     'regional_risk': 'card-specific: UNVERIFIED_REGIONALLY' if card else 'low',
                     'time_saved': saved, 'evidence': r['evidence']})
    cand.sort(key=lambda c: (-c['score'], c['eu_function_id']))
    with open(os.path.join(out, '08_priority_work_queue.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(cand[0]))
        w.writeheader()
        w.writerows(cand)
    L = ['# 08 Priority EU work queue', '', head, '',
         'Ranking = confidence × module weight (libduel_eng 3, libduel_draw 2, libduel_mgr 1.2, others 0.6) × helper bonus (predicate/getter/count names) '
         '× leaf bonus (all its calls already done in EU) × size factor × 0.7 for card-specific files. Full list: `08_priority_work_queue.csv` (%d candidates).' % len(cand), '',
         'For every task the EU verification is the same: write the swap from the **EU generated code** (`tfdecomp.py show <id>`), using the US '
         'function only as a reference for meaning and names (GPL: no copying), then `tfdecomp.py check --session <a recorded duel>` '
         '(TF_DECOMP_VERIFY on the swap; mark it `pure` when it has no side effects). A function is not done because the US one is.', '',
         '## Top 40', '',
         '| # | EU function | US reference | Match | Effort | Calls pending | Callers | Saves | Regional risk |', '|---|---|---|---|---|---|---|---|---|']
    for i, c in enumerate(cand[:40], 1):
        L.append('| %d | `%s` | [`%s`](%s%s) | %s %s | %s (%d B) | %d/%d | %s | %s | %s |' % (
            i, c['eu_function_id'], c['us_name'], US, c['us_file'], c['match'].replace('_', ' ').lower(), c['confidence'], c['effort'], c['size'],
            c['calls_pending'], c['calls_total'], ('%d + export' % c['callers_in_module']) if c['exported'] else c['callers_in_module'], c['time_saved'], c['regional_risk']))
    by_mod = collections.Counter(c['eu_function_id'].split(':')[0] for c in cand)
    L += ['', '## Candidates per module', '', '| Module | Candidates (conf ≥ 75, named, EU todo) |', '|---|---|']
    L += ['| %s | %d |' % kv for kv in by_mod.most_common()]
    L += ['', '## Suggested batches', '',
          '1. **libduel_eng field queries and predicates** (`field_*`, `card_find`, `rules_check`): small, pure, heavily called; unblock most legality code.',
          '2. **libduel_eng effect-list helpers** (`effect_list`, `effect_live`, `immunity`, `protect`): EU already has `CardEffectEntry`; extend from there.',
          '3. **libduel_draw thin wrappers over libduel_eng exports**: EU started these (9 swaps); the US names identify the rest.',
          '4. **BOOT helpers by export NID** (1,158 identity matches): names for every engine call EU swaps make through `nid::`.',
          '5. Leave card-specific effect scripts (`effects_*`) and AI (`ai_*`) for last: most regional differences sit there.']
    open(os.path.join(out, '08_priority_work_queue.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')

    # ---------------- 12 EU nid:: names vs US names
    if a.eu_code:
        t = open(os.path.join(a.eu_code, 'decomp', 'common', 'ehsys.h'), encoding='utf-8').read()
        ent = re.findall(r'(\w+)\s*=\s*0x([0-9A-Fa-f]{8})[^;]*;([^\n]*)', t)
        usn = {i['nid']: i['name'] for d in syms.values() for i in d['imports'] if i['nid']}
        L = ['# 12 EU engine-call names (`nid::`) vs US names', '', head, '',
             'The EU table `decomp/common/ehsys.h` names %d engine (BOOT/ehsys) functions by NID; %d are marked as guesses. '
             'The US symbol tables name **%d of %d** of these NIDs (all guesses included). The NID is the same identity on both sides, so the US name '
             'describes the same function (CONFIRMED identity; the name itself is the US project\'s reading). Review the guesses where the two names disagree.' % (
                 len(ent), sum('guess' in e[2].lower() for e in ent), sum(e[1].upper() in usn for e in ent), len(ent)), '',
             '| EU name | NID | EU says guess | US name |', '|---|---|---|---|']
        for nm, nid, note in sorted(ent, key=lambda e: ('guess' not in e[2].lower(), e[0])):
            L.append('| `%s` | %s | %s | `%s` |' % (nm, nid.upper(), 'yes' if 'guess' in note.lower() else '', usn.get(nid.upper(), '?')))
        open(os.path.join(out, '12_eu_nid_names.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')

    # ---------------- manifest
    hashes = json.load(open(os.path.join(cache, 'file_hashes.json')))
    json.dump({'generated': today, 'us_sha': a.us_sha, 'eu_sha': a.eu_sha, 'index_sha': a.index_sha,
               'us_files_hashed': len(hashes.get('us', {})), 'crosswalk_rows': len(rows), 'work_queue': len(cand),
               'scripts': ['inventory_reference.py', 'build_function_crosswalk.py', 'compare_structures.py', 'write_reports.py']},
              open(os.path.join(cache, 'manifest.json'), 'w'), indent=1)
    print('reports written; work queue %d' % len(cand))


if __name__ == '__main__':
    main()
