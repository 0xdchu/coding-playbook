---
status: shipped (PR #69)
---
# Dark factory batch 8: each fix counted once

Plane CPB-31. Follows CPB-30.

## Problem
The fix-forward share credits one fix PR to every earlier PR that changed the same code file within 7 days. In a repo where many small PRs change the same few files, a handful of fix PRs is counted against dozens of PRs. That inflates the share (by construction, one fix can count many times); the 5.0 % to 14.3 % rise and the 56.5 % held by one repo may be partly this.

## Outcome
1. `df-compare.py` also counts, per eligible PR, whether it is the nearest earlier PR (within 7 days, sharing a code file, another PR number) of some fix-forward PR, so each fix PR is credited to one PR; it reports the count and share beside the existing one, for each period and for the last 200 eligible PRs.
2. The `--ready` line and the report give both numbers, the existing one labelled as the generous bound; the gate, exit codes and the existing figure's definition do not change.
3. The report and its JSON carry the new share for both periods with what it cannot see (a fix without a PR number, a title not starting with the word, a fix to a document, a fix to a PR older than 7 days).

## Constraints
- Standard library only; read-only git; counts only, no repo name.

## Coverage
- Who: the owner and the main session.
- Trigger: a session runs `--ready` or rebuilds the report.
- Main path: for each fix-forward PR the tool finds the latest earlier PR it shares a code file with inside the window and credits that one.
- Branches and failures: no earlier PR shares a file (the fix credits nobody); no eligible PR (blank, never zero); a fix credited to a PR that is not yet eligible is not counted in the share.
- Business rules: a measurement, never a gate.
- Data and states: nothing is stored.
- Security and privacy: counts only; N/A: no network.
- UI states: N/A: command-line tool; exit codes unchanged.
- Limits: same 7-day window and eligible PRs as the fix-forward share.

Flow: not needed: one function in an existing tool.
Usability: not needed: command-line tool.
## Out of scope
- Reading the content of a fix; any gate; naming a repo.
## Open questions
None.
