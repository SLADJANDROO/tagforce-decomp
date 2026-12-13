# 00 Sources and scope

Retrieved 2026-12-13. Research and tooling only: no EU code, build, ISO or repository was changed, and nothing was published.

| Role | Repository | Branch | Commit | Commit date | Licence | Local path (read-only use) | Scope checked out |
|---|---|---|---|---|---|---|---|
| US reference (ULUS-10136) | [thiago-cipitelli/tagforce-decomp](https://github.com/thiago-cipitelli/tagforce-decomp) | main | `c619873d097296f0891df6c5ae84c1c59be34eaa` | 2026-11-19 | **GPL-3.0** (LICENSE) | `research/refs/us-reference` | full shallow clone (docs, symbols, config, include, src, platform, tools) |
| EU code (ULES-00600 v1.01) | [SLADJANDROO/tagforcerecomp-preview](https://github.com/SLADJANDROO/tagforcerecomp-preview) | master | `9d784f9d229143f079553bb07927778c842df56e` (upstream Artknighty master + PR #1, the 32 duel getters) | 2026-12-13 | **MIT** | `src/tagforcerecomp-preview` | full clone |
| EU index / progress site | [SLADJANDROO/tagforce-decomp](https://github.com/SLADJANDROO/tagforce-decomp) | main | `bc225ef1f91455856fb58a2fce91b5bb5c52e4f6` | 2026-12-12 | none declared yet (see 11) | `DecompSite/` (existing clone, unmodified) | `data/`, `tools/`, `site/api/v1/` |
| EU live status | https://sladjandroo.github.io/tagforce-decomp/api/v1/status.json | — | updated 2026-12-12T21:12 UTC | — | — | `cache/eu_status_live.json` | 723 / 10,851 functions done |
| EU generated C (local only) | your own build, `TagForceRecomp/gen/*.c` | — | gen dated 2026-11-03, translator 0.6.0 | — | derived from your ISO; never copied | `../gen` | read for function tables, imports/exports and call lists only |

Baseline: there was **no local git checkout of the EU code** (the game folder is an install, not a repo), so the EU code was cloned
sparsely into a new folder. The EU index clone `DecompSite` was clean (`git status` empty) before and after. The output folder
`research/us-eu` is outside every git working tree. Environment variables `TF_EU_REPO`, `TF_EU_INDEX_REPO`, `TF_US_REFERENCE`,
`TF_RESEARCH_OUT` were not set.

## Not done in this task (by design)
- No ISO/asset access, no game build, no replay. Instruction-level comparison is **NOT_CHECKED**: the US repository has no machine code
  (its asm is generated from the user's ISO), so US↔EU evidence is layout (sizes, order), NIDs and call graphs.
- No GitHub issues, claims, PRs, commits or pushes.

## How to rerun (incremental: each step rewrites only its own outputs; hashes in `cache/file_hashes.json`)
```
cd research
git -C refs/us-reference pull --depth 1 ; git -C refs/eu-code pull --depth 1
python us-eu/scripts/inventory_reference.py --us refs/us-reference --out us-eu
python us-eu/scripts/build_function_crosswalk.py --out us-eu --eu-index ../DecompSite --eu-code refs/eu-code --eu-gen ../gen --status-json <status.json> --us-sha <sha>
python us-eu/scripts/compare_structures.py --us refs/us-reference --eu-code refs/eu-code --out us-eu --us-sha <sha> --eu-sha <sha>
python us-eu/scripts/write_reports.py --out us-eu --us-sha <sha> --eu-sha <sha> --index-sha <sha>
```
