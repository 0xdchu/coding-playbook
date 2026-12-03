status: shipped (PR #55) # draft → planned → building → verified

# Plan: dark factory gates (CPB-24)

Plane CPB-24. Intent: `2026-12-03-dark-factory-gates.md`. Approved with the owner's one prompt (one-prompt run).

## Files
`skills/runtime-verify/` (new skill: `SKILL.md`, `scripts/runtime-verify.mjs`, `scripts/self-test.mjs`), `tools/sdlc-check.py` (evidence rule + self-test), `skills/sdlc/SKILL.md`, `skills/shiip/SKILL.md`, `.github/workflows/check.yml`, `tools/df-compare.py` (new), `docs/compare/dark-factory-2026-12-03.md` and `.json`, `maint/check.py`, `CLAUDE.md`, `README.md`, `docs/internals.md`, `docs/map/**` (only if `map` says stale).

## Risks
- `converge` change fails an older plan: the evidence rule needs a Proof item that names evidence, or an intent dated 2026-12-03 or later with a UI states bullet; the self-test keeps an old plan passing.
- Playwright absent on a machine: the tool exits 2 ("not run"), the self-test skips with a message; `check.py` does not fail on a machine with no Playwright.
- The comparison reads local data that differs per machine: the tool prints its sources and counts and the report states the machine and the date.
- CI differs from the local run (Python versions, no `ambysto-graph`, no Playwright): the workflow runs `check.py` and the map check only when the tool exists, same as the local rule.

## Design
Not needed: three small standard tools and one Markdown report; no stored service data.
Scenario file (JSON): `{"name", "baseUrl", "steps":[{"goto":path}|{"click":sel}|{"fill":[sel,text]}|{"expectText":text}|{"expectUrl":substring}|{"screenshot":label}]}`. Output folder: `evidence/<name>/`.
Evidence marker: a Proof item ends with `(evidence: <path>)`, repo-relative; `converge` checks that the file or folder exists in the work tree for every Proof item whose Result begins with PASS.

## Tasks

### T1 (main) runtime-verify skill and tool
- allow: `skills/runtime-verify/**` `evidence/dark-factory-gates/**`
- check: `node skills/runtime-verify/scripts/self-test.mjs`

### T2 (main) converge checks evidence
- allow: `tools/sdlc-check.py`
- check: `python3 tools/sdlc-check.py --self-test`

### T3 (main) sdlc and shiip say how to use evidence
- allow: `skills/sdlc/SKILL.md` `skills/shiip/SKILL.md`
- check: `python3 maint/check.py`

### T4 (main) CI workflow
- allow: `.github/workflows/check.yml`
- check: `python3 -c "import re,sys;t=open('.github/workflows/check.yml').read();assert 'maint/check.py' in t and 'pull_request' in t"`

### T5 (main) comparison tool and report
- allow: `tools/df-compare.py` `docs/compare/**`
- check: `python3 tools/df-compare.py --self-test`

### T6 (main) wiring and docs
- allow: `maint/check.py` `CLAUDE.md` `README.md` `docs/internals.md` `docs/map/**`
- check: `python3 maint/check.py`

## Proof

1. `node skills/runtime-verify/scripts/self-test.mjs`: a passing scenario writes screenshot, console and network logs and exits 0; a console error, a failed `console.assert`, a failing request, a failed `expectText`, a wrong URL, an error that arrives after the last step (a late fetch, a timer), and an error in a second tab each exit 1 and are named in the log; no Playwright and a Chromium that cannot start exit 2 and leave no old `report.md`. Removing the settle step makes the late cases fail (mutation check, run once by hand). (O1, O2) (evidence: evidence/dark-factory-gates)
2. `python3 tools/sdlc-check.py --self-test`: evidence present passes; missing, empty, `.`, symlinked out of the repo, git-ignored, a report that says FAIL, and an evidence marker written without parentheses each fail; a marker in any letter case is read; an intent dated 2026-12-03 or later with UI states and no evidence fails; an older plan still passes. (O3)
3. `python3 maint/check.py` passes, including the new skill, its triggers, the `df-compare.py` self-test and the CI workflow check (triggers, `maint/check.py`, `XDG_CONFIG_HOME` blanked). (O4, O5)
4. Read `skills/shiip/SKILL.md` step 4 and `skills/sdlc/SKILL.md` Phase 4: both say where evidence goes and when to stop. (O4)
5. `.github/workflows/check.yml` runs on `pull_request` and `push` and calls `maint/check.py`; the first run on this PR's branch after the `XDG_CONFIG_HOME` fix is green. (O5)
6. `python3 tools/df-compare.py --self-test` passes (revert counting, copied history counted once, another person's repo skipped, no repo name in the output) and `--json` writes the numbers the report cites; each row has a source and sample size. (O6)
7. `docs/compare/dark-factory-2026-12-03.md` states the target with its source, the method, both groups, every number's source and the limits, and names no repo. (O6)
8. `python3 tools/sdlc-check.py map .` reports 0 gaps, and the install proof `HOME=$(mktemp -d) python3 maint/install.py --settings` then `--check` exits 0. (O4)

## Result

1. PASS, 17 cases of `self-test.mjs` (also a Playwright older than 1.38, a bad settle value, and an old report left by a run that exits early on either, all exit 2) (the 7 first ones, plus late fetch, timer error, `console.assert`, a second tab, a slow failing request in a second tab, and an old report left by a run that found no Playwright or could not start Chromium); mutation checks by hand: with the settle step removed the late-fetch and timer cases fail, and with only the first tab waited for the slow second-tab case fails; 5 consecutive runs green. Real run: `evidence/dark-factory-gates/report.md` says `Verdict: PASS`, 5 of 5 steps, screenshot `shot-01-clicked.png`.
2. PASS, `sdlc-check.py --self-test` with 16 evidence cases (a screenshot named alone answers to its folder's report) (missing, not-run item, outside the repo, present, any-case marker, outside the marker form, `.`, empty, report FAIL, a nested report FAIL, a path outside `evidence/` such as README.md or .git, symlink out, git-ignored) and the dated-UI cases.
3. PASS, `maint/check.py`: 14 skills, the table, `df-compare.py` self-test, the workflow check.
4. PASS, `skills/shiip/SKILL.md` step 4 "Evidence (CPB-24)" and `skills/sdlc/SKILL.md` Phase 4 first paragraph.
5. PASS, `check` green on both runs (push and pull_request) of the pushed branch after the `XDG_CONFIG_HOME` fix, about 1 minute each.
6. PASS, `df-compare.py --self-test`; `--json` wrote the JSON (45 repos, counts only).
7. PASS, `docs/compare/dark-factory-2026-12-03.md` (target and source, method, groups, limits; no repo name: `grep` for the three private repo names finds none).
8. PASS, `sdlc-check.py map .` 0 gaps; scratch-HOME install then `--check` exit 0.
