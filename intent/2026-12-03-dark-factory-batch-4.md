---
status: planned   # owner, 2026-12-03: "tiếp tục batch 4" (one-prompt run)
---
# Dark factory batch 4: sandbox for woken sessions, readiness check

Plane CPB-27. Follows CPB-26.

## Problem
A session the wake timer starts runs with no owner watching, as the owner's own user: it can write to every repo, every file in the home folder and every system path the user owns, and the only limits are a money cap and a memory cap. One mistaken command can damage work that has nothing to do with the run. And "the dark factory is ready" has no single yes or no: the target (about 0.5 % of PRs reverted, over at least 200) is read by hand from a report.

## Outcome
1. A session the wake timer starts has the whole file system read-only except the work tree the run started in and that repo's shared git folder, `~/.claude`, `~/.claude.json`, `~/.cache` and an empty in-memory `/tmp`, and sees only its own processes; a write anywhere else (another repo, the rest of the home folder, a system path) fails.
2. When the sandbox tool is missing or its probe fails, the wake does not start and the tick line says why; setting `LOOP_WAKE_SANDBOX=off` in the timer's environment turns the sandbox off, and every tick line that would wake says `sandbox off`. The sandbox is checked at each wake, not cached.
3. `loop-wake.py sandbox-probe` shows what a woken session can and cannot write, by a real run with the same sandbox arguments the wake uses and a harmless command: it exits 0 only when a write outside the allowed places is refused and a write inside works.
4. `df-compare.py --ready` takes the last 200 eligible PRs (merged at least 7 days ago, across the scanned repos, as the report already counts them) and prints how many there are, how many were reverted within 7 days by a `Revert` naming them, and the share of eligible PRs, and exits 0 only when there are at least 200 eligible PRs and the share is 0.5 % or less, 1 otherwise with the reason, and 2 when no repo can be scanned.

## Constraints
- Standard library only; the sandbox tool is the `bwrap` program (bubblewrap), already on this machine; no change that makes an older plan fail `converge`.
- Network and credentials are not isolated: the session needs the model API and the git remote, so the sandbox limits writes and processes, not what the session can read or reach.
- Nothing outside this repo; no change to a pinned `1prompt` file.
- Public repo: no private repo name, no private text from the owner log.

## Coverage
- Who: the wake timer and the session it starts; the owner running the probe; the owner reading `--ready`.
- Trigger: each wake; the owner typing the probe or `--ready`.
- Main path: the wake builds the allowed-paths list from the run (repo, git folder), starts the session inside the sandbox, and the session works and records its cost as before; the probe and `--ready` print their lines.
- Branches and failures: no `bwrap` on the machine, or user namespaces refused (the probe fails: no wake, a line saying why); the git folder is a linked worktree whose main git folder lies elsewhere (both are allowed); a path in the list that does not exist (left out, not an error); the session needs a place that is not allowed (the write fails and the session reports it; the owner widens the list in the plan, never silently); `--ready` with fewer than 200 eligible PRs (exit 1, "not enough PRs"); no merged PRs at all (exit 1, "not enough PRs").
- Business rules: a sandbox that cannot be proven fails closed; turning it off is explicit and visible on every wake line; `--ready` is a report, never a gate that blocks a merge.
- Data and states: the allowed-paths list per wake (not stored); the probe's scratch folder (removed after); no new state for `--ready`.
- Security and privacy: the sandbox adds no network or secret; the probe writes only to a scratch folder it creates and removes; `--ready` prints counts only.
- UI states: N/A: command-line tools; each ends in exit 0 (ready, probe proved), 1 (not ready, probe failed) or 2 (cannot run).
- Limits: the probe finishes in under 30 s; the sandbox adds no more than 1 s to a wake start; `--ready` finishes in under 120 s.

Flow: not needed: linear tooling changes.
Usability: not needed: command-line tools for the owner and agent sessions.
## Out of scope
- Hiding credentials or cutting the network of a woken session.
- Sandboxing interactive sessions, hooks or subagents.
## Open questions
None.
