# US → EU research: what the US decompilation tells us about the EU game

The US version of Tag Force (ULUS-10136) has an almost complete byte-matching decompilation:
[thiago-cipitelli/tagforce-decomp](https://github.com/thiago-cipitelli/tagforce-decomp) (GPL-3.0). This folder matches its
functions, data and engine calls to the EU version (ULES-00600) that this project rewrites, so contributors know what each EU
function probably does before they start.

**Start here:** [01_executive_summary.md](01_executive_summary.md), then the ranked to-do list [08_priority_work_queue.md](08_priority_work_queue.md).
Agents: [09_eu_agent_handoff.md](09_eu_agent_handoff.md).

| File | What it is |
|---|---|
| `00_sources_and_scope.md` | Exact repositories and commits used, how to rerun |
| `01_executive_summary.md` | Main findings and the next tasks |
| `02_us_project_inventory.md` | How the US project is laid out |
| `03_module_compatibility.csv` | Per module: function counts and code sizes in both regions |
| `04_function_crosswalk.csv` | Every US function and its EU partner (`eu_function_id`), with match class, confidence and evidence |
| `05_structure_comparison.md` | Shared records and the US names of EU duel globals |
| `06_duel_behavior_catalogue.md` | Which US files implement which part of the duel |
| `07_regional_differences.md` | Where US and EU differ |
| `08_priority_work_queue.*` | EU functions still to do, ranked, with their US reference |
| `09_eu_agent_handoff.md` | How an agent should use all this |
| `10_unresolved_questions.md` | What is still unknown |
| `11_license_and_provenance.md` | Licences and where every number comes from |
| `12_eu_nid_names.md` | EU engine-call names vs US names (41 EU guesses to review) |
| `cache/` | Machine-readable indexes the reports are built from |
| `scripts/` | The four scripts that rebuild everything (see 00) |

Match classes: **EXACT_LAYOUT** (same size, same place, same calls, or same export id), **STRONG_EQUIVALENT** (same job, code changed a
little), **PROBABLE** (a lead only), **RELATED_ONLY** / **NO_MATCH_FOUND**. Every row is machine-made and unreviewed: check the EU
code before trusting it.

## Licence

This folder contains facts (names, addresses, sizes, call relationships, file paths) taken from the GPL-3.0 US project, with a link
to the exact source file for each. To keep that simple it is released under **GPL-3.0** (see `LICENSE`), separately from the rest of
this repository. It contains no game code and no US source code.

For the EU Recomp project (MIT): read the US code to understand a function, then write the EU swap yourself from the EU generated
code. Do not copy, translate or closely paraphrase US code into it. Details in `11_license_and_provenance.md`.
