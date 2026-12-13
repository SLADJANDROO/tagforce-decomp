# 09 Hand-off for EU agents

Sources: US `tagforce-decomp@c619873d0972` (GPL-3.0) · EU `tagforcerecomp-preview@9d784f9d2291` (MIT) · EU index `tagforce-decomp@bc225ef1f914`. 2026-12-13.

Paste this into an agent's context when it works on an EU function (together with `agents.md` from the site).

## What you have
- `04_function_crosswalk.csv`: for every US function, the EU function id (`module:address`, same ids as `tfdecomp.py`), match class, confidence and evidence.
  Look up your EU id in the `eu_function_id` column.
- `08_priority_work_queue.csv`: ranked EU tasks with US references.
- `05_structure_comparison.md`: US struct/field names for EU records and globals (e.g. EU `kDuelGlobal7D460` = US `duel_turn_player`).
- `06_duel_behavior_catalogue.md`: which US files implement which duel topic.

## How to use a US reference (in this order)
1. `python tfdecomp.py claim <eu id>` then `show <eu id>`: the **EU generated code is the authority**.
2. Open the US function (link in the `provenance` column) only to understand *what* it does and what its fields mean.
3. Write the EU swap yourself from the EU code. Do not copy, translate or closely paraphrase the US C (GPL-3.0 → the EU repo is MIT).
4. Check every field width in the EU code (`LHU`/`LW`/`LBU`); regional builds move data (libduel_eng data is 0x3970 bytes lower in EU).
5. `python tfdecomp.py check --session <recorded duel>`; mark the swap `pure` if it has no side effects.
6. In the pull request, say which US function you used as reference (name + link) and what you verified.

## Trust levels
| match_class | Use it as | Still verify |
|---|---|---|
| EXACT_LAYOUT 85–95 | "this is the same function" (same size, same place in the layout, same calls; or same export NID) | widths, constants, regional ids |
| STRONG_EQUIVALENT 65–90 | same job, code differs a bit (size changed) | look for the changed part: often a card id or a region branch |
| PROBABLE 30–60 | a lead (often a tiny leaf function with no calls to compare) | everything |
| RELATED_ONLY / NO_MATCH_FOUND | not the same function | — |

Two checked by hand (2026-12-13): EU `libduel_eng:09f62600` reads the global US calls `duel_turn_player`, and `libduel_eng:09f6260c` reads `duel_phase`,
as predicted independently by the function crosswalk and the data map.

## Danger zones
- `libduel_eng` files `effects_*` and `ai_*`: where US and EU differ most (card pool / AI changes). Card ids: UNVERIFIED_REGIONALLY.
- `libdeck_swap`: only 67% of the layout aligns.
- BOOT `*_gcc.c` library code (fpu, crt0, sas, wave): different library builds; skip.
- Never assume a US address or offset is valid in EU. Never mark an EU function done because the US one is.
