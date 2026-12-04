---
status: approved   # the owner's go-ahead on the proposal, 2026-12-04 ("Approved")
---
# Locked tests first, and a plan check before the build

Plane CPB-32. From the owner's comparison of the sdlc chain with a nine-step spec flow (specify, clarify, plan, checklist, tasks, analyze, test, implement, converge), 2026-12-04.

## Problem
Two steps of that flow have no match in the chain. First, tests are written in the same task as the code, by the same agent, so an agent that cannot make a test pass can weaken the test instead; `converge` only notes a skipped or deleted test or a removed assertion, and a changed assertion not at all. Second, the plan is checked against its intent only after the build (`converge` traces Outcome items to Proof items then), so a plan that proves nothing for an Outcome item, or names a task that cannot be parsed, is found after the work is done.

## Outcome
1. A plan says on one line whether tests come first: `Tests first: T<n>` names the task that writes the tests, or `Tests first: not needed: <reason>`. When it names a task, every other task of the plan forbids each of that task's `allow` globs (so agent-guard refuses a builder's edit to a locked test), and a Proof item proves those tests red then green with the existing `redgreen` marker, its test paths inside that task's contract.
2. `sdlc-check.py analyze <plan>` checks a plan before the first dispatch and fails (exit 1) on each gap: no intent beside the plan, an intent still `draft`, no `## Tasks` or no numbered `## Proof`, an Outcome item no Proof item names or a Proof item naming one that does not exist (intent with `## Coverage`), a missing, doubled or empty `Tests first:` line, a named test task that does not exist, is marked `not needed` or is the plan's only live task, a task that does not forbid a test glob, and no `redgreen` Proof item with a command and all its test paths inside the test task's contract (review round 1 added "or is the plan's only live task" and "with a command"). A plan it cannot parse is exit 2, as for the other commands.
3. The sdlc skill says when to write the tests-first task and when not, that it is reviewed before the tasks that forbid its paths are dispatched, how a locked test may still change (the plan changes in the same commit, with the reason), and that `analyze` runs before the first dispatch and before a one-prompt run starts.
4. `converge`, `clarify`, `redgreen`, `oracle` and `map` behave as before, and plans already written stay valid (nobody is made to run `analyze` on them).

## Constraints
- Standard library only; `analyze` reads files and never runs a plan's command or git.
- No change to the task parser's format or to agent-guard; the lock uses the existing `- forbid:` bullet.

## Coverage
- Who: the main session that writes a plan; builders, whose edits agent-guard limits; the reviewer; the owner, who reads the plan.
- Trigger: a plan is written (Phase 2) and is about to be dispatched, or a one-prompt run is about to start.
- Main path: the main session writes the plan with its `Tests first:` line, runs `analyze`, fixes each gap, then dispatches the test task, has it reviewed, then dispatches the rest.
- Branches and failures: the plan has no intent or no `## Tasks` (gap); the plan cannot be parsed (exit 2, `refused:`); the work cannot be tested first (a screen, a doc change, a refactor proved by `oracle`): `Tests first: not needed: <reason>`; a locked test turns out wrong during the build: the plan changes in the same commit, with the reason, and the reviewer sees it.
- Business rules: a test task's paths are forbidden to every other task of the plan; `analyze` never edits a file; it is a gate on the plan, never on code.
- Data and states: nothing is stored; the plan and intent are read.
- Security and privacy: N/A: reads two local files, no network, no secrets.
- UI states: N/A: command-line tool; it prints notes, `gap:` lines and a `PASS`/`FAIL` line, exit 0, 1 or 2 like the other commands.
- Limits: reads two Markdown files; no time limit needed (no command is run).

Flow: not needed: one new check in an existing tool, and skill text.
Usability: not needed: command-line tool.
## Out of scope
- Enforcing the lock on the main session's own edits (agent-guard guards builders; the reviewer checks the rest).
- Making `converge` or the one-prompt loop require the `Tests first:` line or `analyze`.
- Checking the plan's free-form `## Files` section against the tasks.
- Role names (PO, tech lead, QA) from the nine-step flow: the owner holds them.
## Open questions
None.
