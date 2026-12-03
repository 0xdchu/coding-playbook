status: verified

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
1. PASS, `df-compare.py --self-test`: a later PR fixing the same code file counts; the PR's own review-fix commit, a doc-only fix and a subject not starting with fix do not; the READY line shows the share and "shown, not gated". Mutations by hand: dropping the document test and the leading-word test each fail the self-test; dropping the own-number test does not (hypothetical: a commit with the PR's own number after the PR).
2. PASS, real run: last 200 eligible PRs, 5 fix-forwards (2.5 %), 0 reverted; before 9 of 381 (2.4 %), after 15 of 433 (3.5 %); the JSON is rebuilt and the report cites the share with its limits.
3. PASS, `maint/check.py`, `sdlc-check.py map .` 0 gaps.
