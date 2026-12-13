# 10 Unresolved questions

Sources: US `tagforce-decomp@c619873d0972` · EU `tagforcerecomp-preview@9d784f9d2291` · EU index `tagforce-decomp@bc225ef1f914`. 2026-12-13.

| # | Question | Why it matters | How to settle it (later, approved task) |
|---|---|---|---|
| 1 | Are EXACT_LAYOUT pairs byte-identical in machine code? | Would raise confidence from layout/call evidence to instruction evidence. | Compare normalized MIPS of US functions (from a US ISO the user owns) with EU gen. Needs the US disc: **NOT_CHECKED**. |
| 2 | What changed in the unmatched `libduel_eng` card-effect/AI files (`effects_088B4560`, `effects_088BC9E0`, `ai_08840B5C`, …)? | 396 US duel-engine functions have no EU partner; 315 EU ones have no US partner. | Inspect the gaps between aligned anchors in EU gen; list card ids each EU function tests; compare with US constants. |
| 3 | Does the EU card database order match US (ids 4007–6957)? | Card-specific code is only reusable if ids match. | Compare `cardinfo_eng.ehp` indexes of both discs (file metadata only). |
| 4 | Why is EU libfield 4,288 bytes and libtitle 1,552 bytes larger? | Probably language handling; may hide EU-only functions. | Look at the 12 (libfield) and 5 (libtitle) EU functions without a US partner. |
| 5 | 2,290 PROBABLE pairs (mostly tiny leaf functions with no calls) | Size+position only: tiny equal-size functions can swap places. | A constants/field-access fingerprint of the EU gen code vs the field names used in the US function. |
| 6 | 312 US functions whose bodies the inventory could not parse (BOOT VFPU/FPU/libm helpers written through includes/macros) | Their call graphs are NOT_CHECKED. | Extend the parser to follow `#include "x.c"`; low priority (library code). |
| 7 | EU `kCursorCounter` / `kCursorList` land on US `duel_log_n` / `duel_log_buf` | The EU name may be wrong (a duel log, not a cursor). | Read the EU functions that write them. |
| 8 | Three EU libduel_eng globals did not land on a US symbol (`kFieldCardSlots` = US `duel`+0x30, `kTargetOverrideCardA/B`) | They are inside a US record: offsets into `DuelPlayer`/special records. | Map them as fields of the US struct; confirm in EU code. |
| 9 | Licence path if direct reuse of US code is wanted | Blocks any code reuse. | User decision (see 11). |
| 10 | The EU index repo has no licence file | Contributors' data has no stated licence. | Add a LICENSE (user decision). |
