status: verified # draft → planned → building → verified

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

1. `node skills/runtime-verify/scripts/self-test.mjs`: a passing scenario writes screenshot, console and network logs and exits 0; a page with a console error, a failing request and a failed `expectText` each exit 1 and are named in the log; no Playwright exits 2. (O1, O2) (evidence: evidence/dark-factory-gates)
2. `python3 tools/sdlc-check.py --self-test`: evidence present passes; missing evidence fails; an intent dated 2026-12-03 or later with UI states and no evidence fails; an older plan still passes. (O3)
3. `python3 maint/check.py` passes, including the new skill, its triggers and the CI workflow check. (O4, O5)
4. Read `skills/shiip/SKILL.md` step 4 and `skills/sdlc/SKILL.md` Phase 4: both say where evidence goes and when to stop. (O4)
5. `.github/workflows/check.yml` runs on `pull_request` and `push` and calls `maint/check.py`; the first run on this PR's branch is green. (O5)
6. `python3 tools/df-compare.py --self-test` passes and `python3 tools/df-compare.py --json` writes the numbers the report cites; each row has a source and sample size. (O6)
7. `docs/compare/dark-factory-2026-12-03.md` states the method, both groups, every number's source and the limits. (O6)
8. `python3 tools/sdlc-check.py map .` reports 0 gaps (or "not run: no ambysto-graph"), and the install proof `HOME=$(mktemp -d) python3 maint/install.py --settings` then `--check` exits 0. (O4)

## Result
1. PASS, 7 cases (no Playwright exit 2, bad scenario exit 2, pass exit 0 with screenshot and logs, console error, HTTP 404 asset, failed text check, wrong URL each exit 1 and named in `report.md`); a real run against a local page: `Verdict: PASS`, 5 of 5 steps, `evidence/dark-factory-gates/`.
2. PASS, `sdlc-check.py --self-test`: evidence missing, not-run item, path outside the repo, evidence present, dated UI intent without evidence, dated intent with UI states N/A, older UI intent still passes.
3. PASS, `maint/check.py`: 14 skills valid, table complete, `runtime-verify` self-test run (browser cases skipped on a machine with no Playwright, run here with `PLAYWRIGHT_DIR`).
4. PASS, `skills/shiip/SKILL.md` step 4 "Evidence (CPB-24)" and `skills/sdlc/SKILL.md` Phase 4 first paragraph.
5. not run: pending the first CI run on the pushed branch (filled after push).
6. PASS, `df-compare.py --self-test`; `--json` wrote `docs/compare/dark-factory-2026-12-03.json` (46 repos); every table row in the report names its source.
7. PASS, `docs/compare/dark-factory-2026-12-03.md`: method, both groups, sources per row, five limits.
8. PASS, `sdlc-check.py map .` 0 gaps; install into a scratch HOME then `--check` exit 0.
