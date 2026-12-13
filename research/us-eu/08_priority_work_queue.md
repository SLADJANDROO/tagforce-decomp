# 08 Priority EU work queue

Sources: US `thiago-cipitelli/tagforce-decomp@c619873d0972` (GPL-3.0) · EU `SLADJANDROO/tagforcerecomp-preview@9d784f9d2291` (MIT) · EU index `SLADJANDROO/tagforce-decomp@bc225ef1f914` · generated 2026-12-13 by `scripts/write_reports.py`.

Ranking = confidence × module weight (libduel_eng 3, libduel_draw 2, libduel_mgr 1.2, others 0.6) × helper bonus (predicate/getter/count names) × leaf bonus (all its calls already done in EU) × size factor × 0.7 for card-specific files. Full list: `08_priority_work_queue.csv` (6717 candidates).

For every task the EU verification is the same: write the swap from the **EU generated code** (`tfdecomp.py show <id>`), using the US function only as a reference for meaning and names (GPL: no copying), then `tfdecomp.py check --session <a recorded duel>` (TF_DECOMP_VERIFY on the swap; mark it `pure` when it has no side effects). A function is not done because the US one is.

## Top 40

| # | EU function | US reference | Match | Effort | Calls pending | Callers | Saves | Regional risk |
|---|---|---|---|---|---|---|---|---|
| 1 | `libduel_eng:09f622c4` | [`duel_get`](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/src/libduel_eng/duel_net.c) | exact layout 95 | XS (12 B) | 0/0 | 0 + export | HIGH | low |
| 2 | `libduel_eng:09f622d0` | [`duel_get_14a30`](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/src/libduel_eng/duel_net.c) | exact layout 95 | XS (12 B) | 0/0 | 0 + export | HIGH | low |
| 3 | `libduel_eng:09f622dc` | [`duel_deck_get`](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/src/libduel_eng/duel_net.c) | exact layout 95 | XS (32 B) | 0/0 | 0 + export | HIGH | low |
| 4 | `libduel_eng:09f623f4` | [`duel_unk3830_get`](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/src/libduel_eng/duel_api.c) | exact layout 95 | XS (24 B) | 0/0 | 0 + export | HIGH | low |
| 5 | `libduel_eng:09f6240c` | [`duel_setup_228_get`](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/src/libduel_eng/duel_api.c) | exact layout 95 | XS (12 B) | 0/0 | 0 + export | HIGH | low |
| 6 | `libduel_eng:09f62774` | [`duel_setup_10_get`](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/src/libduel_eng/duel_api.c) | exact layout 95 | XS (12 B) | 0/0 | 1 + export | HIGH | low |
| 7 | `libduel_eng:09f6278c` | [`duel_setup_224_get`](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/src/libduel_eng/duel_api.c) | exact layout 95 | XS (12 B) | 0/0 | 1 + export | HIGH | low |
| 8 | `libduel_eng:09f627a4` | [`duel_setup_228_get2`](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/src/libduel_eng/duel_api.c) | exact layout 95 | XS (12 B) | 0/0 | 1 + export | HIGH | low |
| 9 | `libduel_eng:09f62b8c` | [`duel_w624_get`](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/src/libduel_eng/duel_api.c) | exact layout 95 | XS (12 B) | 0/0 | 0 + export | HIGH | low |
| 10 | `libduel_eng:09f62bd0` | [`duel_list2_get`](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/src/libduel_eng/duel_api.c) | exact layout 95 | XS (12 B) | 0/0 | 0 + export | HIGH | low |
| 11 | `libduel_eng:09f62be4` | [`duel_player_flag`](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/src/libduel_eng/duel_api.c) | exact layout 95 | XS (44 B) | 0/0 | 0 + export | HIGH | low |
| 12 | `libduel_eng:09f62c10` | [`duel_special_get`](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/src/libduel_eng/duel_api.c) | exact layout 95 | XS (12 B) | 0/0 | 0 + export | HIGH | low |
| 13 | `libduel_eng:09f62c1c` | [`duel_47dc_get`](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/src/libduel_eng/duel_api.c) | exact layout 95 | XS (28 B) | 0/0 | 0 + export | HIGH | low |
| 14 | `libduel_eng:09f62e10` | [`duel_host_args_get`](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/src/libduel_eng/duel_api.c) | exact layout 95 | XS (52 B) | 0/0 | 0 + export | HIGH | low |
| 15 | `libduel_eng:09f45878` | [`duel_slot_has_src10`](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/src/libduel_eng/effect_scan.c) | strong equivalent 90 | S (156 B) | 0/0 | 6 + export | HIGH | low |
| 16 | `libduel_eng:09f4a6b8` | [`duel_d_find_uid`](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/src/libduel_eng/card_find.c) | strong equivalent 90 | S (132 B) | 0/0 | 3 + export | HIGH | low |
| 17 | `libduel_eng:09f4a72c` | [`duel_c_find_uid`](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/src/libduel_eng/card_find.c) | strong equivalent 90 | S (132 B) | 0/0 | 2 + export | HIGH | low |
| 18 | `libduel_eng:09f4a7a0` | [`duel_grave_find_uid`](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/src/libduel_eng/card_find.c) | strong equivalent 90 | S (132 B) | 0/0 | 51 + export | HIGH | low |
| 19 | `libduel_eng:09f4a814` | [`duel_f_find_uid`](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/src/libduel_eng/card_find.c) | strong equivalent 90 | S (132 B) | 0/0 | 9 + export | HIGH | low |
| 20 | `libduel_eng:09f4a888` | [`duel_hand_find_uid`](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/src/libduel_eng/card_find.c) | strong equivalent 90 | S (132 B) | 0/0 | 27 + export | HIGH | low |
| 21 | `libduel_eng:09f438d8` | [`duel_can_pay`](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/src/libduel_eng/rules_check.c) | exact layout 85 | S (124 B) | 0/2 | 4 | MEDIUM | low |
| 22 | `libduel_eng:09f4e468` | [`duel_count_free_zones`](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/src/libduel_eng/tribute.c) | exact layout 75 | S (100 B) | 0/1 | 5 | HIGH | low |
| 23 | `libduel_eng:09f62dd0` | [`duel_req_flag`](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/src/libduel_eng/duel_api.c) | exact layout 75 | XS (52 B) | 0/1 | 63 | HIGH | low |
| 24 | `libduel_eng:09f43664` | [`duel_zone_count`](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/src/libduel_eng/rules_check.c) | exact layout 95 | M (288 B) | 0/0 | 2 + export | HIGH | low |
| 25 | `libduel_draw:09a2d8dc` | [`dd_heap_get`](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/src/libduel_draw/dd_scene_mode.c) | exact layout 95 | XS (12 B) | 0/0 | 7 + export | HIGH | low |
| 26 | `libduel_eng:09eb2a80` | [`duel_0884C718`](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/src/libduel_eng/duel_pick.c) | exact layout 95 | S (160 B) | 0/0 | 1 + export | HIGH | low |
| 27 | `libduel_eng:09eb2b28` | [`duel_0884C7C0`](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/src/libduel_eng/duel_pick.c) | exact layout 95 | XS (12 B) | 0/0 | 5 + export | HIGH | low |
| 28 | `libduel_eng:09eb2b34` | [`duel_0884C7CC`](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/src/libduel_eng/duel_pick.c) | exact layout 95 | XS (32 B) | 0/0 | 54 + export | HIGH | low |
| 29 | `libduel_eng:09eb2b54` | [`duel_0884C7EC`](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/src/libduel_eng/duel_pick.c) | exact layout 95 | XS (24 B) | 0/0 | 4 + export | HIGH | low |
| 30 | `libduel_eng:09eb2b6c` | [`duel_0884C804`](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/src/libduel_eng/duel_pick.c) | exact layout 95 | XS (32 B) | 0/0 | 8 + export | HIGH | low |
| 31 | `libduel_eng:09eb2b8c` | [`duel_0884C824`](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/src/libduel_eng/duel_pick.c) | exact layout 95 | XS (12 B) | 0/0 | 3 + export | HIGH | low |
| 32 | `libduel_eng:09eb2c34` | [`duel_0884C8CC`](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/src/libduel_eng/duel_pick.c) | exact layout 95 | XS (24 B) | 0/0 | 0 + export | HIGH | low |
| 33 | `libduel_eng:09eb2ef4` | [`duel_0884CB8C`](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/src/libduel_eng/duel_pick.c) | exact layout 95 | XS (56 B) | 0/0 | 4 + export | HIGH | low |
| 34 | `libduel_eng:09eb2f2c` | [`duel_0884CBC4`](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/src/libduel_eng/duel_pick.c) | exact layout 95 | XS (28 B) | 0/0 | 2 + export | HIGH | low |
| 35 | `libduel_eng:09eb30e8` | [`duel_0884CD88`](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/src/libduel_eng/duel_pick.c) | exact layout 95 | S (188 B) | 0/0 | 1 + export | HIGH | low |
| 36 | `libduel_eng:09f42de8` | [`duel_slot_ptr`](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/src/libduel_eng/req_step.c) | exact layout 95 | XS (52 B) | 0/0 | 0 + export | HIGH | low |
| 37 | `libduel_eng:09f4aaf8` | [`duel_slot_e68a0`](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/src/libduel_eng/card_find.c) | exact layout 95 | S (112 B) | 0/2 | 18 + export | HIGH | low |
| 38 | `libduel_eng:09f4ab68` | [`duel_slot_link_1a0c`](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/src/libduel_eng/card_find.c) | exact layout 95 | S (112 B) | 0/2 | 2 + export | HIGH | low |
| 39 | `libduel_eng:09f62418` | [`duel_player_protected`](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/src/libduel_eng/duel_api.c) | exact layout 95 | S (136 B) | 0/1 | 0 + export | HIGH | low |
| 40 | `libduel_eng:09f625ec` | [`duel_mode_bit`](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/src/libduel_eng/duel_api.c) | exact layout 95 | XS (20 B) | 0/0 | 0 + export | HIGH | low |

## Candidates per module

| Module | Candidates (conf ≥ 75, named, EU todo) |
|---|---|
| libduel_eng | 1979 |
| BOOT | 1479 |
| libduel_draw | 963 |
| libstory | 325 |
| libfield | 309 |
| libdeck | 252 |
| libdeck_tutorial | 232 |
| libtitle | 195 |
| libshop | 185 |
| libselect_card | 166 |
| libtutorial | 143 |
| libdeck_swap | 97 |
| libduel_mgr | 79 |
| libcardalbum | 60 |
| librecipe_viewer | 54 |
| liblimitlist | 49 |
| libconv_machine | 40 |
| libcharalist | 35 |
| libpassword | 28 |
| libtutoriallist | 23 |
| libhtml_view | 14 |
| liblabo | 10 |

## Suggested batches

1. **libduel_eng field queries and predicates** (`field_*`, `card_find`, `rules_check`): small, pure, heavily called; unblock most legality code.
2. **libduel_eng effect-list helpers** (`effect_list`, `effect_live`, `immunity`, `protect`): EU already has `CardEffectEntry`; extend from there.
3. **libduel_draw thin wrappers over libduel_eng exports**: EU started these (9 swaps); the US names identify the rest.
4. **BOOT helpers by export NID** (1,158 identity matches): names for every engine call EU swaps make through `nid::`.
5. Leave card-specific effect scripts (`effects_*`) and AI (`ai_*`) for last: most regional differences sit there.
