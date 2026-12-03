---
status: planned   # owner, 2026-12-03: "tiếp tục batch 3" (one-prompt run)
---
# Dark factory batch 3: oracle comparison, canary check, kill switch

Plane CPB-26. Follows CPB-25 (red-green proof, guardrails, boundaries, post-merge defect rate).

## Problem
A refactor is accepted when its tests pass, but tests can miss a changed behaviour; nothing compares the new code with the old one. A deploy is declared done at the merge, and nothing checks the live site afterwards or says how to go back. And an unattended run (the wake timer) has a money cap but no one-step way for the owner to stop all of them, and no warning before the day's cap is gone.

## Outcome
1. A plan can state that a Proof item is an oracle comparison, and one command checks it: the same command run on the merge base and on the branch gives the same exit code and the same output, apart from lines matching an ignore pattern written on the same Proof item.
2. A repo that deploys can run one command after the deploy that checks the live address (status, expected text, a retry limit; all given on its command line) and exits non-zero when it is not healthy; the `shiip` skill says to run it, and to roll back with the repo's own rollback command, stating it as a stop for the owner, when the check fails; the rollback command is the one the repo's `CLAUDE.md` names under Deploy.
3. One file, created and removed by two subcommands of the wake timer's own script, stops every unattended wake: while it exists the wake timer starts nothing and says why. A second command removes it.
4. When the day's wake spend reaches 80 % of its dollar cap (the day's USD limit, not the wake count), the wake timer says so once that day: in its log, in `tick` output, and as the first line of the first ticket comment it writes after crossing the line that day.

## Constraints
- Standard library only; no change that makes an older plan fail `converge`.
- Oracle command runs in the same scratch copies as the red-green proof (no network or secret added; 300 s limit).
- Nothing outside this repo; no change to a pinned `1prompt` file.
- Public repo: no private repo name, no private text from the owner log.

## Coverage
- Who: the main session writing plans; the reviewer; the owner stopping or watching unattended runs; the wake timer; GitHub Actions.
- Trigger: a refactor plan; the step after a deploy; the owner typing the stop command; each timer tick.
- Main path: a refactor plan names an oracle Proof item, `sdlc-check.py oracle` shows equal output, `converge` and the reviewer see it; after a deploy `canary-check.py` passes and the run ends; the stop file blocks wakes, and the 80 % notice is written once.
- Branches and failures: outputs differ (gap, shows the first differing lines); the command fails on both sides with the same output (a gap: nothing was compared, the command must succeed on the old code); the command times out; the live address answers late, with the wrong text, or not at all (non-zero exit after the retry limit); no stop file (timer unchanged); the stop file is removed mid-day (wakes resume next tick); the ticket comment cannot be written (the log line stays, a wake is never blocked).
- Business rules: a missing comparison is never a pass; a rollback is never run without the owner (a stop); the stop file overrides the budget; the 80 % line is a notice, never a gate.
- Data and states: the plan's Proof section; two scratch copies removed after the run; the stop file (path under the owner's home config folder, empty content); the day's spend ledger the timer already keeps and one "notified" mark per day.
- Security and privacy: commands run in the repo's own commands only; the canary check reads one address the repo names and prints status and a text match, never page content; no key or cookie in any output.
- UI states: N/A: command-line tools and documents; each tool ends in exit 0 (healthy, equal, stopped as asked) or 1 (a gap or unhealthy) or 2 (cannot run).
- Limits: oracle command 300 s per side; canary check at most 10 tries over 60 s by default; the notice at most once per day.

Flow: not needed: linear tooling changes.
Usability: not needed: command-line tools and documents for agent sessions.
## Out of scope
- A sandbox for unattended agents (network and file isolation): batch 4.
- Automatic rollback without the owner; a stop that also ends running sessions.
- A notice channel the timer does not already have (chat, e-mail, desktop).
## Open questions
None.
