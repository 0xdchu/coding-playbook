---
status: building   # owner, 2026-12-03: "continue improving until the dark factory is ready" (one-prompt run)
---
# Dark factory batch 2: red-green proof, error to guardrail, boundary template, post-merge defect rate

Plane CPB-25. Follows CPB-24 (runtime verification, evidence, CI, comparison).

## Problem
A bug fix is accepted on the agent's word that its test "covers" the bug: nothing shows the test fails on the old code. A reviewer FAIL is fixed, but nothing makes the fix leave a rule behind, so the same class of mistake returns. A new repo gets no module-boundary check. And the one number the owner wants to hold the factory to (about 0.5 % of PRs reverted) is counted from commit subjects, not from what actually broke after each merge. Anthropic's account of its API migration (2026-11-25) and Lauren Tan's talk make the same four points: verification that can be fooled is the bottleneck, repeated corrections become lint rules and tests, structure is enforced by tools, and the signal that counts comes from what happens after the merge.

## Outcome
1. A plan can state that a Proof item is a red-green proof, and one command checks it: the named test files, taken from the branch, fail on the merge base and pass on the branch.
2. After a reviewer FAIL, the plan can carry a `## Guardrails` section with one entry per issue that names the test, lint rule or check that now stops it, or `none: <reason>`; `converge` fails when an entry names a path that does not exist or has neither.
3. The reviewer's checklist asks for the red-green proof on a bug fix and fails a change that makes a check pass by special-casing its input, a weakened assertion or a skipped test.
4. A repo started from the `starter-kit` gets a `## Boundaries` section in its `CLAUDE.md` and a recipe for a module-boundary check for its stack, run in its Verify.
5. `df-compare.py` reports, for the merged PRs of a period, the share followed within 7 days by a fix or revert that touches the same files, and the same share over the last 200 eligible PRs against the 0.5 % line.
6. The pinned `agent-guard.py` self-test no longer needs the workflow's `XDG_CONFIG_HOME` workaround: the fix is merged in `0xdchu/1prompt`, copied here, the pin updated and the workaround removed.

## Constraints
- Standard library only for Python tools; no change that makes an older plan fail `converge`.
- The reviewer body stays equal to the hard-reviewer body; no model, effort or pin change.
- Nothing outside this repo except the one `1prompt` test fix, which goes through that repo's own PR and review.
- Public repo: no private repo name, no private text from the owner log.

## Coverage
- Who: the main session writing plans and fixing; the reviewer reading the checklist; the owner reading `df-compare`; GitHub Actions.
- Trigger: a bug-fix plan; a reviewer FAIL; `starter-kit` on a new repo; the owner asking for the numbers.
- Main path: a bug-fix plan names a red-green Proof item, `sdlc-check.py redgreen` proves it, `converge` and the reviewer see it; a FAIL fix adds a guardrail entry; `df-compare` reports the post-merge rate.
- Branches and failures: the test also passes on the old code (gap), fails on the branch (gap), the old code cannot run it for a missing dependency (reported, not a pass); no marker (nothing to check, exit 2); a guardrail path missing (gap); a repo with no merged PRs in the period (no rate).
- Business rules: a missing check is never a pass; a guardrail entry is never waived silently (`none:` needs a reason); the 0.5 % line is a goal the report compares to, never a gate that blocks a merge.
- Data and states: the plan's Proof and Guardrails sections; the scratch copy of the merge base (removed after the run); the JSON report.
- Security and privacy: the red-green command runs in the repo's own commands only, in a scratch copy with no network or secret added; the report holds counts only.
- UI states: N/A: command-line tools and documents.
- Limits: a red-green command ends after 300 s; the scratch copy holds tracked files only (dependency folders are linked in); `df-compare` finishes in under 120 s.

Flow: not needed: linear tooling changes; each tool ends in exit 0 or 1.
Usability: not needed: command-line tools and documents for agent sessions.
## Out of scope
- Comparison against an oracle for refactors, canary and rollback, agent sandboxes, kill switches and budget alerts (batch 3).
- Time from first commit to merge (needs the GitHub API per repo).
- Turning on branch protection (the owner's step).
## Open questions
None.
