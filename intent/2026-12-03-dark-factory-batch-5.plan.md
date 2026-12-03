status: verified # draft → planned → building → verified

# Plan: dark factory batch 5 (CPB-28)

Plane CPB-28. Intent: `2026-12-03-dark-factory-batch-5.md`. Approved with the owner's go-ahead ("tiếp tục batch 5", one-prompt run). Fresh reader run; its guesses are settled in the intent (the 100 are in all, authored date, the after period, exit codes, nearest rank, which report).

## Files
`tools/df-compare.py` (`--lead-time`, `--n`, the reviewer share, self-tests), `docs/compare/dark-factory-2026-12-03.md` and `.json`, `CLAUDE.md`, `README.md`, `docs/internals.md`.

## Risks
- Rate limits or a signed-out `gh`: one read request per call, 4 at a time, a PR it cannot read is counted, never guessed; no `gh` is exit 2.
- A private repo name leaks into the public report: the result holds counts and hours only; the self-test checks the output for the fake remote's owner and repo names.
- The lead-time figure is read as speed of work: the report says the PRs are small and one point in time.
- Another account's repo: only owned repos are scanned, and `gh` runs inside each repo's folder so its wrapper picks the account.

## Design
Not needed: two small functions in an existing tool.
`lead_time(repos, n, today, gh)` collects `repo_prs` of the last 120 days for each repo with a GitHub `origin`, sorts by merge time, takes `n`, reads `merged_at` and the earliest commit author date per PR with `gh api`; `reviewer_share(span, cost_tool)` runs the cost tool by role.

## Tasks

### T1 (main) lead time and the reviewer share in df-compare
- allow: `tools/df-compare.py`
- check: `python3 tools/df-compare.py --self-test`

### T2 (main) report, wiring and docs
- allow: `docs/compare/**` `CLAUDE.md` `README.md` `docs/internals.md`
- check: `python3 maint/check.py`

## Proof

1. `python3 tools/df-compare.py --self-test`: with a fake `gh`, two PRs are measured (median and 90th percentile by nearest rank), a PR the API cannot return and an unmerged one are not read, a repo with no remote is skipped, only the newest N are asked, no `gh` is exit 2, the command line prints the line, and the output holds neither the owner nor the repo name. (O1)
2. The same self-test: reviewer share of spend and of output tokens from a fake cost tool; no data, a zero total and an unpriced role give blanks, never zero. (O2)
3. `python3 tools/df-compare.py --lead-time` on this machine measures the newest 100 PRs through the real `gh`, and `--json --lead-time` wrote `docs/compare/dark-factory-2026-12-03.json`; the report cites both numbers, their source, sample and what they cannot show. (O1, O2, O3)
4. `python3 maint/check.py` passes; `python3 tools/sdlc-check.py map .` reports 0 gaps and the install proof `HOME=$(mktemp -d) python3 maint/install.py --settings` then `--check` exits 0. (O1, O2, O3)

## Result
1. PASS, `df-compare.py --self-test`: with a fake `gh`, 2 measured (median 6.0 h, 90th percentile 24.0 h, nearest rank), 2 not read (an API failure, an unmerged PR), 1 repo skipped (no remote), only the newest 2 asked with n=2, no `gh` exit 2, the command line printed the line, and neither the owner nor the repo name appears in the output. Mutation check by hand: not run.
2. PASS, same self-test: reviewer share 0.3 / 0.3 from a fake cost tool; no data and a zero total blank; an unpriced role blanks the USD share only (0.2 of output tokens).
3. PASS, real `gh`: 100 of 100 newest merged PRs measured, 0 not read, 1 repo skipped, median 0.04 h, 90th percentile 1.59 h (47 s); reviewer roles 31.2 % of spend and 25.7 % of output tokens in the after period; the JSON and the report carry them with source and limits.
4. PASS, `maint/check.py`, `sdlc-check.py map .` 0 gaps, scratch-HOME install then `--check` exit 0.

