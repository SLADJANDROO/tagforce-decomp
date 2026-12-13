# 01 Executive summary

Sources: US `thiago-cipitelli/tagforce-decomp@c619873d0972` (GPL-3.0, 99.0% byte-matched) · EU `SLADJANDROO/tagforcerecomp-preview@9d784f9d2291` (MIT) ·
EU index `SLADJANDROO/tagforce-decomp@bc225ef1f914` · EU status 723 / 10,851 done · 2026-12-13.

## Headline
The US and EU builds of Tag Force are the **same program with small regional changes**. Of 11,026 US functions, **8,122** have an EU
counterpart at EXACT_LAYOUT or STRONG_EQUIVALENT level, and **7,618 EU functions that are still to do** (about 2.1 MB of code) now have a
well-understood US reference. All 683 EU functions already done that the crosswalk paired agree with their US partners.

| Class | US functions |
|---|---|
| EXACT_LAYOUT | 7,171 |
| STRONG_EQUIVALENT | 951 |
| PROBABLE | 2,290 |
| RELATED_ONLY | 43 |
| NO_MATCH_FOUND | 571 |

## 10 most valuable discoveries
1. **Every module has the same function count or nearly so** in both regions (e.g. libduel_mgr 158/158, libstory 676/676, libduel_eng 3,429/3,348); six modules have byte-identical code size. (CONFIRMED, `03`)
2. **NID identity**: 1,396 functions pair by export NID, including 1,158 BOOT engine functions and all 143 libduel_eng exports. All 191 engine NIDs in the EU `nid::` table have a US name, including the 41 the EU marks as guesses; several guesses look wrong (e.g. EU `BeginLoadWait` = US `snd_cmd_fefb_0`). (CONFIRMED identity, `12_eu_nid_names.md`)
3. **Call-graph agreement**: EXACT_LAYOUT pairs found by layout have the same size, the same place in the function order, and identical call lists (mapped through the crosswalk and NIDs) on both sides. (CONFIRMED by script)
4. **Data shift**: libduel_eng data sits 0x3970 bytes lower in EU; with that one number, 24 of 27 EU duel globals land exactly on named US symbols. (STRONG INFERENCE)
5. EU `kDuelGlobal7D460` / `kDuelGlobal7D46C` are the **turn player** and **phase**; checked by hand: EU functions `09f62600` / `09f6260c` read exactly those addresses and pair with US `duel_turn_player_get` / `duel_phase_get`. (CONFIRMED for these two)
6. EU `kCursorCounter` / `kCursorList` correspond to US `duel_log_n` / `duel_log_buf`: the EU name is probably wrong. (STRONG INFERENCE)
7. Record sizes agree: player record 0xFAC, zone record 0x14, effect entry 8, player flags at +0x11C. (CONFIRMED)
8. **Regional differences are concentrated** in libduel_eng card-effect and AI files (EU code 14.7 KB smaller) and BOOT runtime-library files; EU libfield/libtitle are larger (likely language handling). (STRONG / WEAK INFERENCE, `07`)
9. Card-id constant 0x16DF used by EU also appears in US AI code. (STRONG INFERENCE; card pool otherwise UNVERIFIED_REGIONALLY)
10. US docs explain module kinds, the scene table, import graph and main state machines (`docs/gmodules.md`), which matches the EU module set one to one.

## Done since the first report
- 2026-12-13: the 32 smallest libduel_eng exported getters/setters (turn player, phase, LP, counts, local player, controller types, zone fields) were swapped in EU (`decomp/libduel_eng/duel_api.cpp`, PR SLADJANDROO/tagforcerecomp-preview#1). Verified on a recorded duel; 19 of 32 reached.

## Next five concrete EU tasks
1. **Card lookup by unique id** (`duel_*_find_uid` at EU `09f4a6b8`…`09f4a888`): five sibling S functions, one pattern.
2. **Rules predicates** (`duel_can_pay`, `duel_count_free_zones`, other `rules_check`/`field_count` rows): small, pure, heavily called.
3. **The remaining libduel_eng exports** (`08`, exported = True): log, setup and network getters.
4. **Review the 41 guessed `nid::` names** in EU `decomp/common/ehsys.h` against `12_eu_nid_names.md`, then name more BOOT functions from the 1,158 NID pairs (facts only).
5. **Rename EU constants** with the data map (cursor list = duel log) after checking their writers in EU code.

## Single best next task
The five `duel_*_find_uid` card lookups: one pattern, called everywhere card effects pick a card.

Files: `04_function_crosswalk.csv` (all pairs), `08_priority_work_queue.csv` (6,749 ranked tasks), `05`/`06`/`07` for structures, topics, regional risks.
Licence: US is GPL-3.0; use it as a reference only (see `11`).
