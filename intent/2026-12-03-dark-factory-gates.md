---
status: shipped (PR #55)   # owner prompt 2026-12-03: "write the intent, then do it until done" (one-prompt run)
---
# Dark factory gates: runtime verification, evidence in PRs, CI gate, measured comparison

Plane CPB-24.

## Problem
The playbook runs work to done without the owner between steps, but a change is judged by what the agent says it ran. Nothing makes an agent start the real app and use it like a person, a Proof result is a word (`PASS`) with no file behind it, the only checks are the ones inside the agent's own session, and nobody has measured whether the chain made work faster, cheaper or safer than work without it.

## Outcome
1. A change to a screen or an API can be proven by running the real app in a headless browser: a scenario file lists the steps and the checks, and one command runs it and writes screenshots, a console log, a network log and a verdict into the repo.
2. The run fails (exit 1) on any console error, uncaught page error, failed network request (a connection failure or an HTTP status of 400 or more) or failed step check, and the log names which.
3. A Proof item can name its evidence file (`evidence: <path>`); `converge` fails when a PASS result's evidence file is missing, and, for an intent dated 2026-12-03 or later whose UI states bullet is not `N/A`, fails when no Proof item names evidence (one is enough; the intent's date is the one in its file name, and "not `N/A`" means the bullet does not begin with `N/A`).
4. `shiip` puts the evidence (the Result lines and the evidence files' paths, with the screenshots linked) in the PR body, and stops when the intent's UI states bullet is not `N/A` and no Proof item names evidence.
5. A repo that follows this playbook can have a CI workflow that reruns its checks on every PR and every push, so a merge does not depend on the agent's own report; this repo has one.
6. A report compares work before and after the loop and gates (2026-11-10 and 2026-11-11) and across repos with many and few intents, by owner time (owner messages and sittings from the owner time log), cost (from Claude Code transcripts), speed (merged PRs per active repo-day and per 30 days) and rework and reverts (per commit and per merged PR), against the owner's target (Lauren Tan: about 3000 PRs a month by one person, from her X post, not read; and in her Grok Bot talk 11,000 PRs in a month from 227 contributors at about 0.5 % reverted), with each number sourced, each limit stated and repo names left out; a tool recomputes the numbers.

## Constraints
- Standard library only for Python tools; the browser driver is Playwright, found in the repo being verified, never added to this repo's dependencies.
- No change to an existing rule's meaning: older plans and intents still pass `converge`.
- Nothing outside this repo is changed (no branch protection, no other repo's files); the CI workflow is added here only.
- The comparison reads local data only (git history, the owner time log, Claude Code transcripts, Plane); no secret or personal text is copied into the report.

## Coverage
- Who: the main session and builders that prove a UI or API change; the reviewer that reads the evidence; the owner who reads the PR; GitHub Actions as the independent runner.
- Trigger: a plan's Proof item that needs a running app; opening a PR; a push to any branch of this repo; the owner asking for the comparison again.
- Main path: write a scenario, start the app, run the tool, the evidence lands in `evidence/<slug>/`, the Proof item names it, `converge` finds it, `shiip` quotes it in the PR, CI reruns `maint/check.py`.
- Branches and failures: Playwright or a browser not installed (the tool says so and exits 2, never a pass); the app not answering (exit 1 with the URL); a step times out; a console error (exit 1); an evidence glob that matches nothing; no git history for a project (skipped in the report and named); a repo with no CI (the report says so).
- Business rules: a missing check is never a pass; evidence lives in the repo and is never edited by hand to flip a verdict; comparison rows show their source and sample size, and an unreadable number stays blank, never a guess.
- Data and states: `evidence/<slug>/` (screenshots, `console.json`, `network.json`, `report.md`); the plan's Result lines; the comparison report and its JSON.
- Security and privacy: the tool only visits the URLs of the scenario (default localhost) and never stores cookies, headers or request bodies; the report holds counts and ticket codes, not message text from the owner log; CI uses no secrets.
- UI states: N/A: command-line tools and Markdown; the verified app's own screens are the repo owner's.
- Limits: a scenario ends by itself after 120 s; each step 15 s; the self-test runs in under 60 s; the comparison runs in under 120 s.

Flow: not needed: a linear tooling change; each tool is one command ending in exit 0 or 1.
Usability: not needed: command-line tools and documents for the agent sessions; the owner reads the report.
## Out of scope
- Mutation, property-based and fuzz testing, coverage gates, and module-boundary linting (later intents).
- Canary and rollback after deploy, agent sandboxes, kill switches.
- Turning on branch protection or required status checks in GitHub (outward-facing; the owner does it).
- A controlled experiment: the comparison is observational and says so.
- Time from first commit to merge and defects after a merge: not measured in this version; the report lists them as next.
## Open questions
None.
