---
status: shipped (PR #67)
---
# Dark factory batch 7: where the fix-forwards come from

Plane CPB-30. Follows CPB-29.

## Problem
The fix-forward share rose from 5.0 % to 14.3 % between the periods, and the report cannot say whether the factory produced more defects or one repo's habit moved the number: it shows one share over all repos and not how fast the fixes came.

## Outcome
1. For each period, `df-compare.py` reports counts only: how many repos have a fix-forward, the share of all fix-forwards held by the repo with most of them, the share of eligible PRs followed by a fix-forward when that repo is left out, the share of fix-forwards that came within 24 hours of the PR, and the median hours (nearest rank).
2. The JSON and the report carry these for the before and after period, and the report says what they change in reading the 5.0 % to 14.3 % rise.
3. No repo name, title or person appears in any output or file.

## Constraints
- Standard library only; read-only git; counts only.
- The 0.5 % revert gate, the `--ready` exit codes and the fix-forward definition do not change.

## Coverage
- Who: the owner and the main session.
- Trigger: a session runs the comparison or rebuilds the report.
- Main path: each repo's eligible PRs are summarised separately, then the spread is computed over the repos.
- Branches and failures: no fix-forward in a period (the count of repos is 0, every other figure is blank, never zero); a single repo (the share without it is blank); a tie for the most fix-forwards goes to the repo with more eligible PRs; a fix-forward with no hours (left out of the speed figures).
- Business rules: a measurement, never a gate; a number with no sample is blank.
- Data and states: nothing is stored.
- Security and privacy: counts only; N/A: no network.
- UI states: N/A: command-line tool; exit codes unchanged.
- Limits: the same 7-day window and eligible PRs as the fix-forward share.

Flow: not needed: one summary function in an existing tool.
Usability: not needed: command-line tool.
## Out of scope
- Naming the repo that holds most; reading each fix's content; a gate.
## Open questions
None.
