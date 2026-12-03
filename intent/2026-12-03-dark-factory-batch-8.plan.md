status: shipped (PR #69)

# Plan: dark factory batch 8 (CPB-31)

Plane CPB-31. Intent: `2026-12-03-dark-factory-batch-8.md`. Approved with the owner's go-ahead ("Batch 8").

## Files
`tools/df-compare.py`, `docs/compare/dark-factory-2026-12-03.md` and `.json`, `docs/internals.md`.

## Risks
- Crediting an unnumbered branch commit instead of a PR: only numbered earlier commits are credited (self-test mutant).
- Reading the nearest count as the truth: the report keeps both and says which is the generous bound.

## Design
Design: not needed: two small functions beside `repo_prs`.

## Tasks

### T1 (main) nearest attribution in df-compare
- allow: `tools/df-compare.py` `docs/map/**`
- check: `python3 tools/df-compare.py --self-test`

### T2 (main) report and docs
- allow: `docs/compare/**` `docs/internals.md`
- check: `python3 maint/check.py`

## Proof

1. `python3 tools/df-compare.py --self-test`: one fix PR after two earlier PRs on one file is credited to the later one only (both still count in the generous share); the count and share of nearest-credited PRs; the ready line shows both. (O1, O2)
2. `df-compare.py --json` rebuilt the JSON; the report cites both periods, the last 200 and the limits. (O3)
3. `python3 maint/check.py` passes, `sdlc-check.py map .` 0 gaps. (O1, O2, O3)

## Result
1. PASS, self-test: fixture PRs #30 and #31 on one file then fix #32: both counted generously, only #31 credited; 4 of 15 credited (0.2667); mutants fail: earliest instead of latest, no numbered-commit test, share zeroed.
2. PASS, real run: nearest-credited 8 of 381 before (2.1 %), 19 of 433 after (4.4 %), 7 of 200 last (3.5 %), against 5.0 %, 14.3 %, 7.5 % generous; the report says the share still doubled.
3. PASS, `maint/check.py`, `sdlc-check.py map .` 0 gaps.
