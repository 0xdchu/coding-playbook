status: shipped (PR #65)

# Plan: dark factory batch 6 (CPB-29)

Plane CPB-29. Intent: `2026-12-03-dark-factory-batch-6.md`. Approved with the owner's go-ahead ("tiếp tục batch 6").

## Files
`tools/df-compare.py`, `docs/compare/dark-factory-2026-12-03.md` and `.json`, `docs/internals.md`, `docs/map/**`.

## Risks
- Counting the PR's own review commits or document edits makes the share meaningless: only a later PR number counts, and documents are excluded; the self-test has one case for each.
- The share is read as a gate: the line says "shown, not gated" and the exit code is unchanged (self-test).

## Design
Design: not needed: one predicate in `repo_prs` and one more field in `follow_summary`.

## Tasks

### T1 (main) fix-forward in df-compare
- allow: `tools/df-compare.py` `docs/map/**`
- check: `python3 tools/df-compare.py --self-test`

### T2 (main) report and docs
- allow: `docs/compare/**` `docs/internals.md`
- check: `python3 maint/check.py`

## Proof

1. `python3 tools/df-compare.py --self-test`: a later PR fixing the same code file counts; a PR's own review-fix commit, a doc-only fix and a subject that does not start with fix do not; the READY line shows the share and says "shown, not gated"; the exit code is as before. (O1, O2)
2. `python3 tools/df-compare.py --ready` on this machine prints the share for the last 200 eligible PRs, and `--json` rebuilt the report's JSON; the report cites the share and its limits. (O2, O3)
3. `python3 maint/check.py` passes, `python3 tools/sdlc-check.py map .` reports 0 gaps. (O1, O2, O3)

## Result
1. PASS, `df-compare.py --self-test`: a later PR fixing the same code file counts; the PR's own unnumbered review fix, a title not starting with fix, a doc-only fix, the same PR number listed twice and a PR younger than 7 days (not eligible) do not; every ready line (READY, NOT READY, not enough) carries "shown, not gated". Mutations by hand, all fail the self-test: no number test, title test matching anywhere, no document test, share over all PRs, no same-number test.
2. PASS, real run: last 200 eligible PRs 15 fix-forwards (7.5 %), 0 reverted; before 19 of 381 (5.0 %), after 62 of 433 (14.3 %); the JSON is rebuilt and the report states the rise, the share's limits and that it does not mean the fixes were for defects the factory introduced.
3. PASS, `maint/check.py`, `sdlc-check.py map .` 0 gaps.
