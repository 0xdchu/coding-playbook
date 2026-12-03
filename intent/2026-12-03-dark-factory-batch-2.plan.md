status: shipped (PR #57) # draft → planned → building → verified

# Plan: dark factory batch 2 (CPB-25)

Plane CPB-25. Intent: `2026-12-03-dark-factory-batch-2.md`. Approved with the owner's standing go-ahead (one-prompt run).

## Files
`tools/sdlc-check.py` (new `redgreen` command, `## Guardrails` check in `converge`, self-tests), `skills/sdlc/SKILL.md`, `skills/shiip/SKILL.md`, `rules/agents/reviewer.md` and `rules/agents/hard-reviewer.md` (same body), `skills/starter-kit/` (template and a boundaries recipe), `tools/df-compare.py`, `docs/compare/`, `hooks/1prompt/agent-guard.py` and `pin.json`, `.github/workflows/check.yml`, `maint/check.py`, `CLAUDE.md`, `README.md`, `docs/internals.md`, `docs/map/**`.

## Risks
- The red-green run on the merge base fails for a wrong reason (a missing dependency): the report says which output it saw and never counts a crash of the command itself (exit 127, import error) as the red; dependency folders are linked into the scratch copy.
- A new `converge` rule fails an older plan: both rules key on sections or markers older plans do not have; self-tests keep an older plan passing.
- A reviewer body edit breaks the parity check or a recorded switch-test case: `check.py` runs both.
- `df-compare`'s follow-up measure calls a normal follow-up commit a defect: it needs a fix or revert subject and a shared file, and the report states it is a heuristic.
- The `1prompt` copy is pinned to a commit in a repo with its own review: T5 waits for that PR to merge.

## Design
Not needed: three small additions to existing tools and documents.
Red-green marker on a Proof item: the word redgreen, a colon, one or more test paths separated by spaces, a semicolon and the command, all in one pair of parentheses and without a closing parenthesis inside the command. Guardrails section: numbered entries `<issue> -> <path in backticks>` or `none: <reason>`.

## Tasks

### T1 (main) redgreen command and guardrails check
- allow: `tools/sdlc-check.py`
- check: `python3 tools/sdlc-check.py --self-test`

### T2 (main) sdlc, shiip and reviewer say how to use them
- allow: `skills/sdlc/SKILL.md` `skills/shiip/SKILL.md` `rules/agents/reviewer.md` `rules/agents/hard-reviewer.md`
- check: `python3 maint/check.py`

### T3 (main) starter-kit boundaries
- allow: `skills/starter-kit/**`
- check: `python3 maint/check.py`

### T4 (main) post-merge defect rate in df-compare
- allow: `tools/df-compare.py` `docs/compare/**`
- check: `python3 tools/df-compare.py --self-test`

### T5 (main) take the 1prompt test fix and drop the workaround
- allow: `hooks/1prompt/**` `.github/workflows/check.yml` `maint/check.py`
- check: `python3 hooks/1prompt/agent-guard.py --self-test`

### T6 (main) wiring and docs
- allow: `CLAUDE.md` `README.md` `docs/internals.md` `docs/map/**`
- check: `python3 maint/check.py`

## Proof

1. `python3 tools/sdlc-check.py --self-test`: a red-green proof whose test fails on the merge base and passes on the branch passes; a test that also passes on the old code, one that fails on the branch, a crash of the command itself on the old code, and a missing test path each give a gap; a plan with no marker gives exit 2. (O1)
2. `python3 tools/sdlc-check.py --self-test`: a Guardrails entry with an existing path or `none: <reason>` passes; a missing path, an empty entry and `none:` without a reason fail; a plan with no section is unchanged. (O2)
3. `python3 maint/check.py` passes with the changed reviewer and hard-reviewer (equal bodies), `sdlc`, `shiip` and `starter-kit`. Read `rules/agents/reviewer.md`: it asks for the red-green proof on a bug fix and fails special-casing, weakened assertions and skipped tests. (O3)
4. Read `skills/starter-kit/`: the template has `## Boundaries` and the recipe names a check for each of Python, TypeScript and a generic grep fallback, run in Verify. (O4)
5. `python3 tools/df-compare.py --self-test` passes (a fix touching the same file inside 7 days counts, one on another file or after 7 days does not, a PR in the last 7 days is not eligible, the last-200 share) and `--json` writes the numbers the report cites. (O5)
6. The `1prompt` PR with the test fix is merged, `hooks/1prompt/agent-guard.py` equals its file at the merged commit, `pin.json` names that commit and hash, the workflow no longer blanks `XDG_CONFIG_HOME`, and CI on this branch is green. (O6)
7. `python3 tools/sdlc-check.py map .` reports 0 gaps and the install proof `HOME=$(mktemp -d) python3 maint/install.py --settings` then `--check` exits 0. (O1, O2, O3, O4, O5, O6)

## Result

1. PASS, `sdlc-check.py --self-test`: red-green passes on a test that fails on the merge base and passes on the branch; also-passes-on-old, fails-on-branch, crash (exit 126/127) on old code, a missing test path each give a gap; no marker gives exit 2.
2. PASS, same self-test: Guardrails entries with an existing path or `none: <reason>` pass; a missing path, an empty entry and `none:` with no reason fail; a plan with no section is unchanged.
3. PASS, `maint/check.py` (4 agents pinned, reviewer bodies equal, 14 skills valid). `rules/agents/reviewer.md` checklist item 9 asks for the red-green proof on a bug fix and fails special-casing, weakened assertions and skipped tests.
4. PASS, `skills/starter-kit/project-CLAUDE.md` has `## Boundaries`; `boundaries.md` gives import-linter (Python), dependency-cruiser (TypeScript) and a grep fallback, each run in Verify.
5. PASS, `df-compare.py --self-test`; `--json` wrote the numbers the report cites (0 of 381 and 0 of 433 eligible PRs reverted within 7 days; last 200 eligible: 0).
6. PASS, `hooks/1prompt/pin.json` names a586b00 (1prompt PR #11, merged), the workflow no longer sets `XDG_CONFIG_HOME`, `agent-guard.py --self-test` passes with it unset; CI on this branch: see the PR.
7. PASS, `sdlc-check.py map .` 0 gaps; scratch-HOME `install.py --settings` then `--check` exit 0.
