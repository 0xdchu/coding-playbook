---
status: planned   # owner, 2026-12-03: "tiếp tục batch 5" (one-prompt run)
---
# Dark factory batch 5: lead time and the verification share of spend

Plane CPB-28. Follows CPB-27.

## Problem
The report says how many PRs merge, not how long one takes from its first commit to the merge, so a faster factory and a bigger one look the same. And the talk's claim that most of a day's tokens go to verification cannot be compared with ours: nothing tells how much of the spend is review.

## Outcome
1. `df-compare.py --lead-time` takes the most recently merged PRs, 100 in all across the scanned repos that have a GitHub remote (newest merge first; `--n` changes the 100), and prints how many it measured, how many PRs it could not read, how many repos it skipped, and the median and 90th percentile (nearest rank) in hours from the authored date of a PR's first commit to its merge.
2. `df-compare.py` reports, for the after period, the share of spend (USD) and of output tokens that goes to the reviewer roles (`reviewer`, `hard-reviewer`) out of all roles including the main session, in the comparison's existing after period, labelled as a lower bound on verification because the main session also verifies.
3. The comparison report `docs/compare/dark-factory-2026-12-03.md` and its `.json` (rebuilt by running the tool) carry both numbers with their source and sample, and says what each cannot show.

## Constraints
- Standard library only; the GitHub API is reached only through the installed `gh` program, one read request per PR, never a write; a repo without a usable remote is counted as not measured.
- No repo name, PR title or person in any output or file: counts and hours only.
- Nothing outside this repo; public repo.

## Coverage
- Who: the owner and the main session.
- Trigger: the owner or a session runs `--lead-time`, or the comparison report is rebuilt.
- Main path: for each of the most recent merged PRs the tool reads its first commit time and merge time, then prints the summary; the spend shares come from the existing cost report with no new request.
- Branches and failures: `gh` missing or not signed in (exit 2, "not run"); a PR the API cannot return (counted as not read); a repo whose remote is not on GitHub or is another person's (counted as skipped); fewer measured PRs than asked (the summary states the count); no merged PRs (exit 1); the cost report finding no transcripts or a total of zero (the share is blank, never zero).
- Business rules: a number with no source is blank; the lead-time figure is a measurement, never a gate.
- Data and states: nothing is stored.
- Security and privacy: read-only requests with the account `gh` already uses for that repo; no token is printed or stored; counts only.
- UI states: N/A: command-line tool; exit 0 when at least one PR was measured, 1 when none could be, 2 when `gh` cannot run.
- Limits: at most 4 requests at a time, each cut off after 20 s, after 300 s no new request starts and the summary of what was read is printed (exit 0 when at least one PR was measured); a squash-merged PR's first commit is its branch's first commit, read from the PR's own commit list.

Flow: not needed: linear tooling change.
Usability: not needed: command-line tool for the owner and agent sessions.
## Out of scope
- Lead time before the first commit (the intent or the ticket).
- Dollar cost per merged PR.
- Any gate or alert on either number.
## Open questions
None.
