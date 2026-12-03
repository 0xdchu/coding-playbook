status: shipped (PR #67)

# Plan: dark factory batch 7 (CPB-30)

Plane CPB-30. Intent: `2026-12-03-dark-factory-batch-7.md`. Approved with the owner's go-ahead ("tiếp tục batch 7").

## Files
`tools/df-compare.py`, `docs/compare/dark-factory-2026-12-03.md` and `.json`, `docs/internals.md`.

## Risks
- A repo name leaks: the summary holds counts only; the self-test checks the JSON of the fake repos for names.
- A blank read as zero: no fix-forward gives blanks (self-test).

## Design
Design: not needed: one function over per-repo lists.

## Tasks

### T1 (main) spread of fix-forwards in df-compare
- allow: `tools/df-compare.py` `docs/map/**`
- check: `python3 tools/df-compare.py --self-test`

### T2 (main) report and docs
- allow: `docs/compare/**` `docs/internals.md`
- check: `python3 maint/check.py`

## Proof

1. `python3 tools/df-compare.py --self-test`: the spread of a fixture (repos with a fix-forward, top share, share without it, within 24 hours, median), blanks with none or one repo, an ineligible PR left out, hours to the first fix-forward on a real fixture repo. (O1, O3)
2. `df-compare.py --json` rebuilt `docs/compare/dark-factory-2026-12-03.json`; the report cites both periods and what the split changes. (O2)
3. `python3 maint/check.py` passes, `sdlc-check.py map .` 0 gaps. (O1, O2, O3)

## Result
1. PASS, self-test: spread 2 repos, top share 0.8, share without top 0.1667, within 24 h 0.8 (a fix at exactly 24 h counts), median 5 h; blanks for none and for one repo, nearest-rank median, the first fix-forward's hours, a tie by eligible PRs, percentages and the blank in the report line; the ineligible PR is out; hours 24.0 on the fixture and blank when none.
2. PASS, real run: before 4 repos, top 47.4 %, without it 2.8 %, 94.7 % within 24 h, median 1.83 h; after 7 repos, top 56.5 %, without it 6.9 %, 80.7 % within 24 h, median 4.3 h; the report says a rise remains without the top repo (2.8 % to 6.9 %, 44 % of the headline rise) and that why that repo has so many was not checked.
3. PASS, `maint/check.py`, `sdlc-check.py map .` 0 gaps.
