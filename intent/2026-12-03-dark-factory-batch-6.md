---
status: shipped (PR #65)
---
# Dark factory batch 6: the fix-forward share beside the revert gate

Plane CPB-29. Follows CPB-28.

## Problem
`--ready` counts only a `Revert` that names the PR, so a bad PR repaired by a follow-up fix instead of a revert looks clean. The existing "fix on the same files" share (55 % on the last 200) cannot be read: it counts a PR's own review-fix commits and fixes to documents every PR touches.

## Outcome
1. `df-compare.py` counts, per eligible PR, a fix-forward: within 7 days a later PR (another PR number, not the PR's own commits) whose title starts with `fix` or `revert` changes a code file the PR changed (a `.md`, `.txt`, `.html` file or a path under `docs/` is not code).
2. Every `--ready` line (READY and NOT READY) and the report give the count and share of the last 200 eligible PRs with a fix-forward, labelled as shown and not gated; the exit code still depends on the named-revert share only.
3. `docs/compare/dark-factory-2026-12-03.md` and `.json` carry the new share with its limits (a fix without a PR number, a fix whose title does not start with the word, and a fix to a document are not seen).

## Constraints
- Standard library only; read-only git; counts only, no repo name, title or person in any output.
- The 0.5 % revert gate does not change.

## Coverage
- Who: the owner and the main session.
- Trigger: a session runs `--ready` or rebuilds the report.
- Main path: the tool reads each repo's log, finds a later PR with the fix-forward shape for each eligible PR, and prints the share.
- Branches and failures: no eligible PR (blank share, never zero); fewer than 200 (not judged, as now); a commit without a PR number is not a later PR.
- Business rules: shown, never a gate; a number with no sample is blank.
- Data and states: nothing is stored.
- Security and privacy: counts only; N/A: no network.
- UI states: N/A: command-line tool; exit codes unchanged.
- Limits: same 7-day window and 200-PR sample as the revert gate.

Flow: not needed: one small change in an existing tool.
Usability: not needed: command-line tool.
## Out of scope
- A gate on the fix-forward share; a trend over time.
## Open questions
None.
