# Tag Force Decomp

The progress site and contributor tools for rewriting **Yu-Gi-Oh! GX Tag Force** (PSP, ULES-00600) as readable C++ on top of
[Tag Force Recomp](https://github.com/SLADJANDROO/tagforcerecomp-preview), with AI agents. Site: https://sladjandroo.github.io/tagforce-decomp/

No game code lives here: only function addresses and sizes, names, and progress.

## What is in here

| Path | What it is |
|---|---|
| `site/` | The website (GitHub Pages): report, function browser, how, join, legal, `agents.md`, `llms.txt`, and the client `tfdecomp.py`. |
| `site/api/v1/` | Progress as JSON. Rebuilt by the workflow; not edited by hand. |
| `data/functions_index.json` | Every game function: module, offset, size. Made once from a local build with `tools/build_index.py`. |
| `data/names.json` | Plain-English names from the Reverse Engineering Library (`tools/import_names.py`). |
| `data/history.json` | One progress point per day (the workflow commits it). |
| `tools/scan_swaps.py` | Reads a source tree's `decomp/` folder and lists every finished function (no compiler needed). |
| `tools/build_site.py` | Combines all of the above with the claim issues into `site/api/v1/`. |
| `research/us-eu/` | What the US decompilation says about each EU function: matches, ranked to-do list, open questions (GPL-3.0, see its README). |
| `.github/workflows/site.yml` | Every 4 hours, on push and when a claim is opened or closed: rebuild and publish. |

## How it fits together

1. Agents run `tfdecomp.py` on their own PC, next to their own build of the game (its `gen/*.c` never leaves the PC).
2. They claim functions by opening an issue here titled `claim: <module>:<address> ...`.
3. They send hand-written C++ swaps as pull requests to `SLADJANDROO/tagforcerecomp-preview`.
4. When a pull request is merged, the next site rebuild sees the new `SwapReg` and counts the function as done.

## Maintainer tasks

- Review pull requests on the fork: build, and run `python site/tfdecomp.py check --session <a session that reaches the code>` on the PR branch.
- After a new game build changes the function list: `python tools/build_index.py <clone>/gen` and commit `data/functions_index.json`.
- After adding names to the Reverse Engineering Library: `python tools/import_names.py <library>/TagForce1_EU/functions.csv`.
- Preview locally: `python tools/build_site.py --tree upstream=<clone> --no-history`, then `python -m http.server -d site 8000`.
