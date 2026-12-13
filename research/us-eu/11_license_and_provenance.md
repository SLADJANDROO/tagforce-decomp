# 11 Licence and provenance

Retrieved 2026-12-13. US `tagforce-decomp@c619873d0972` · EU `tagforcerecomp-preview@9d784f9d2291` · EU index `tagforce-decomp@bc225ef1f914`.

## Licences (CONFIRMED from the files)

| Project | Licence | Consequence |
|---|---|---|
| US reference, thiago-cipitelli/tagforce-decomp | **GPL-3.0** (`LICENSE`, "GNU GENERAL PUBLIC LICENSE Version 3") | Code copied, translated or adapted from it makes the result a GPL-3.0 derivative. |
| EU code, SLADJANDROO/tagforcerecomp-preview (fork of Artknighty/tagforcerecomp-preview) | **MIT** | Cannot take GPL code and stay MIT-only. |
| EU index, SLADJANDROO/tagforce-decomp | **no licence file yet** | Add one (MIT would match the EU code) before others contribute data. |

## What this research contains

- Facts: function names, addresses, sizes, statuses, source-file paths, NIDs, which function calls which (as names/addresses), struct
  names, field offsets and widths. Names and addresses are facts about the game, not creative code.
- Links to the exact US file for each fact (`provenance` column in `04_function_crosswalk.csv`, links in 05/06/08).
- No US source code, no EU generated code, no disassembly, no game bytes or assets. `cache/` holds only metadata of the same kind.
  `cache/us_calls.json` lists call relationships as addresses/names only.

## Rules for using it in the EU (MIT) repository

1. Status of every crosswalk row: **REFERENCE_ONLY / PERMISSION_REQUIRED**.
2. Allowed without asking: reading the US code to *understand* a function, then writing the EU swap from the **EU generated code** in your own
   words; using facts (what a field at +0x11C is for, that a function is "turn player getter").
3. Not allowed under this task: pasting, translating line by line or closely paraphrasing US functions or headers into `decomp/`.
4. Names: short descriptive identifiers taken from US names (`duel_phase_get` → `DuelPhase`) are low-risk facts, but credit the US project
   in the EU docs when a large set of names comes from it.
5. If you want to reuse US code directly, you must choose (this research does not decide):
   - ask the US author (thiago-cipitelli) for permission to use their code under MIT, or a dual licence; or
   - release the combined EU work under GPL-3.0 (needs agreement of the EU code's copyright holders, Artknighty and contributors).

## Provenance of numbers
- US function list and statuses: `symbols/*.txt` (splat) and `docs/progress.md` (ByteMatch report 2026-11-18, round 43: 10,999 / 11,036 functions byte-matched).
- EU function list: `DecompSite/data/functions_index.json` (built from the local gen/*.c of translator 0.6.0); EU status: live `status.json`.
- Call graphs: US from each function's C body (names), EU from the local generated C (direct calls and `psp_call` targets, import stubs by NID).
