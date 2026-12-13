# 02 US project inventory

Sources: US `thiago-cipitelli/tagforce-decomp@c619873d0972` (GPL-3.0) · EU `SLADJANDROO/tagforcerecomp-preview@9d784f9d2291` (MIT) · EU index `SLADJANDROO/tagforce-decomp@bc225ef1f914` · generated 2026-12-13 by `scripts/write_reports.py`.

| Module | Functions | matched / asm | .text bytes | Source files | Imports | Exports |
|---|---|---|---|---|---|---|
| BOOT | 2195 | 2153 / 17 | 437548 | 209 | 274 | 1111 |
| libcardalbum | 68 | 68 / 0 | 23344 | 7 | 1245 | 0 |
| libcharalist | 50 | 50 / 0 | 25420 | 4 | 1245 | 0 |
| libconv_machine | 47 | 47 / 0 | 19000 | 4 | 1249 | 0 |
| libdeck | 328 | 328 / 0 | 108656 | 21 | 1252 | 0 |
| libdeck_swap | 204 | 204 / 0 | 73428 | 20 | 1283 | 0 |
| libdeck_tutorial | 293 | 293 / 0 | 103192 | 17 | 1245 | 3 |
| libduel_draw | 1609 | 1605 / 4 | 422492 | 125 | 1388 | 38 |
| libduel_eng | 3429 | 3422 / 6 | 1039264 | 196 | 1245 | 2 |
| libduel_mgr | 158 | 158 / 0 | 71816 | 5 | 1436 | 0 |
| libduelrecord | 27 | 27 / 0 | 10796 | 3 | 1245 | 0 |
| libfield | 652 | 652 / 0 | 163456 | 44 | 1245 | 0 |
| libhtml_view | 16 | 16 / 0 | 2036 | 5 | 1268 | 0 |
| liblabo | 13 | 12 / 0 | 5368 | 2 | 1275 | 0 |
| liblimitlist | 62 | 62 / 0 | 21816 | 8 | 1245 | 0 |
| libpassword | 33 | 33 / 0 | 14544 | 4 | 1245 | 0 |
| librecipe_viewer | 69 | 69 / 0 | 27036 | 7 | 1245 | 0 |
| libselect_card | 207 | 207 / 0 | 77268 | 15 | 1245 | 0 |
| libshop | 223 | 223 / 0 | 83284 | 17 | 1245 | 0 |
| libstory | 676 | 675 / 1 | 81508 | 27 | 1292 | 0 |
| libtitle | 434 | 434 / 0 | 142220 | 30 | 1275 | 0 |
| libtutorial | 207 | 207 / 0 | 29316 | 9 | 1426 | 0 |
| libtutoriallist | 26 | 26 / 0 | 9648 | 4 | 1245 | 0 |

Totals: 11026 functions, 783 source files, 10714 US functions with a parsed call list, 597 structs in include/.

## Documentation in the US repository

| File | Topic |
|---|---|
| [README.md](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/README.md) | Goals, PC port on Linux, build, mods. Verification = byte matching with Metrowerks `mwccpsp`. |
| [docs/progress.md](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/docs/progress.md) | Per-module matching %, remaining `@asm` functions (Portuguese). |
| [docs/architecture.md](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/docs/architecture.md) | Boot, ehfile VFS, ehscript scene thread, modmgr, graphics, threads, MSL libc, imports, EHP format, gmodules, engine subsystems, NIDs. |
| [docs/gmodules.md](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/docs/gmodules.md) | Three module kinds (scene / sub-screen library / imported library), scene id table, import graph, main state machines. |
| [docs/formats.md](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/docs/formats.md) | EHP, GIM textures, card database (`duelsys/cardinfo_<lang>.ehp`) and other file formats. |
| [docs/build.md](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/docs/build.md), [docs/matching.md](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/docs/matching.md) | Toolchain and matching notes (very large). |
| [docs/port_survey.md](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/docs/port_survey.md) | What the PC port needs from the platform layer. |
| [symbols/*.txt](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/symbols) | splat symbol tables: name, address, status, source file, export/import + NID. |
| [config/*.yaml](https://github.com/thiago-cipitelli/tagforce-decomp/blob/c619873d097296f0891df6c5ae84c1c59be34eaa/config) | splat segment layout: every module linked at 0x08804000. |

## Key layout facts (CONFIRMED from the US files)

- Every US module (BOOT and each .prx) is linked at **0x08804000**; EU Recomp loads overlay modules at their runtime bases (e.g. 0x08EFCA00, 0x09E6B800 for libduel_eng). Compare by module-relative offset only.
- libduel_eng exports 143 functions by NID, imported by libduel_draw, libduel_mgr and libtutorial; libduel_draw exports 38.
- BOOT (libehsys) is imported by NID by every module; the US symbol tables name 1,245 of these imports.
