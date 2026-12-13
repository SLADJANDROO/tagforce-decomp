# 07 Regional differences (US ULUS-10136 vs EU ULES-00600 v1.01)

Sources: US `tagforce-decomp@c619873d0972`, EU `tagforcerecomp-preview@9d784f9d2291`, EU index `tagforce-decomp@bc225ef1f914`, local EU gen (2026-11-03). Retrieved 2026-12-13.
Labels: **CONFIRMED** (both sides measured), **STRONG INFERENCE**, **WEAK INFERENCE**, **UNVERIFIED_REGIONALLY** (not checked against both builds).

## Module code sizes (.text bytes) — CONFIRMED

| Module | US | EU | EU − US | Reading |
|---|---|---|---|---|
| libcharalist, libhtml_view, liblabo, libpassword, libtutorial, libtutoriallist | equal | equal | 0 | identical size; layouts align 97–100% (`03_module_compatibility.csv`) |
| libduel_eng | 1,039,264 | 1,024,536 | **−14,728** | largest difference; unmatched US functions cluster in a few card-effect and AI files (below) |
| BOOT | 437,548 | 428,364 | −9,184 | unmatched US functions sit in `*_gcc.c` runtime/library files (fpu, crt0, ccc, libwave, libsas) |
| libduel_draw | 422,492 | 416,336 | −6,156 | 85% of the size sequence aligns |
| libfield | 163,456 | 167,744 | **+4,288** | EU larger; WEAK INFERENCE: per-language text/layout handling (libfield calls `cfg_get_language` 42× in US) |
| libtitle | 142,220 | 143,772 | +1,552 | EU larger; WEAK INFERENCE: EU language-selection screen (EU Recomp `decomp/libtitle/language_screen.cpp` exists) |
| libdeck_swap | 73,428 | 72,420 | −1,008 | only 67% aligns: treat as partially shared |
| others | | | +24 … +372 | small shifts; 92–99% aligned |

Consequence: **no US address equals the EU address**, and module-relative offsets drift after the first changed function.
Only use the crosswalk pairs, never "same offset".

## Where the code differs (unmatched US functions by file) — CONFIRMED as "no layout/call-graph match"

Top files with `NO_MATCH_FOUND`: `libduel_eng/effects_088B4560.c` (59), `effects_088BC9E0.c` (36), `effects_088B7D94.c` (29), `ai_08840B5C.c` (27),
`effects_088B9CC8.c` (23), `ai_08844024.c` (22), `effects_088B3360.c` (21), `effects_088BB8C0.c` (18), `BOOT/fpu_gcc.c` (31), `BOOT/libwave_gcc.c` (17),
`libdeck_swap/ds_parts.c` (17). STRONG INFERENCE: the duel-engine differences are in **per-card effect scripts and CPU AI**, i.e. card pool or card
behaviour fixes between releases; BOOT differences are in linked runtime/SDK library code. WEAK INFERENCE until each is inspected in EU code.

## Data layout — STRONG INFERENCE

- libduel_eng data moved by **0x3970** bytes (US module offset − EU module offset), anchored on the player-record table (US `duel` @ 0x08915E5C ↔ EU
  `kDuelPlayerRecords` @ 0x09F79CEC). 24 of 27 EU globals then land exactly on a named US data symbol (`05_structure_comparison.md`).
- Player record stride 0xFAC, zone record 0x14, effect entry 8 bytes: CONFIRMED equal in both projects' headers.

## Card IDs and database

| Item | Status | Evidence |
|---|---|---|
| Card-id constant `0x16DF` (EU `kMonsterZoneLimitCardId`) | STRONG INFERENCE same id in US | literal appears in US `libduel_eng/ai_08815E90.c`, `ai_0882FF4C.c`, `ai_08830E94.c` |
| Card image id range 4007–6957 (US `card/cardh_<l>.cip` header) | UNVERIFIED_REGIONALLY | US docs/formats.md; EU range not measured (EU mods use 6960 as a new id, consistent with ≤ 6959) |
| Card database files | CONFIRMED different language sets need checking | US: `duelsys/cardinfo_<lang>.ehp`, language suffix from `cfg_get_language`. EU disc: `cardinfo_eng/fra/ger/ita/jpn/spa.ehp` |
| Card ordering / pool / ban list | UNVERIFIED_REGIONALLY | not compared; differences in `effects_*` files suggest some cards differ |
| Card text, names | UNVERIFIED_REGIONALLY | language-dependent files; never assume equal |

## Resources, scripts, paths
- Resource path patterns in US docs (`script/st01_t01_*`, `field/bustup/bu_%s.ehp.gz`, `database/<name>.ehp`, language order strings `gfisb` / `jegfis`):
  **UNVERIFIED_REGIONALLY**. EU has extra languages (German, French, Italian, Spanish), so file names built from language letters may differ.
- `libhtml_view` download URLs include `dleu/` and `dlus/` folders in the US build (US docs/gmodules.md): region chosen inside one shared code path.

## Rules / configuration
- No rule-level difference found. Not checked: forbidden/limited list contents, AI deck recipes.
