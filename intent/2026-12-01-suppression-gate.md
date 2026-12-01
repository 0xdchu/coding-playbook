---
status: shipped (PR #46) # draft → approved → planned → building → verified → shipped (PR #n)
---
# converge fails on unapproved lint suppressions

Plane CPB-18.

## Problem
A builder can silence a linter or type checker instead of fixing the code. `sdlc-check.py converge` notes an added suppression as a `floor:` line but still passes, so the only barrier is a reviewer reading the note. Its pattern also misses common forms (`# pragma: no cover`, `@ts-nocheck`, `eslint-disable-next-line` in a block comment, file-level `# ruff: noqa`, `# pylint: disable`, `//nolint`, Rust `#[allow(...)]`), so those get through with no note at all.

## Outcome
1. `converge` recognises each of these kinds of added suppression, in a tracked diff and in an untracked file, and reports each with its path and the matched text:
   - `noqa`: `# noqa`, with or without codes, and `# ruff: noqa`
   - `type-ignore`: `# type: ignore`, `# pyright: ignore`
   - `pylint`: `# pylint: disable`
   - `no-cover`: `# pragma: no cover`
   - `ts-ignore`: `@ts-ignore`, `@ts-expect-error`, `@ts-nocheck`
   - `eslint-disable`: every `eslint-disable` variant, in `//` and `/* */`
   - `nolint`: `//nolint`
   - `allow`: Rust `#[allow(` and `#![allow(`
2. For a plan with `## Tasks`, `converge` fails on an added suppression that no task approves, and names it as a gap.
3. A task approves suppressions with a bullet naming a path glob and one or more kinds from Outcome 1. It covers every suppression of those kinds in the paths that match, but only paths that task's `allow` also covers. An approved suppression is still reported, as a note, and does not fail.
4. A plan without `## Tasks` behaves as today: added suppressions are noted, and the run passes.
5. Added test skips, deleted test files and net removed assertions stay notes and never fail `converge`.
6. The sdlc skill and `docs/internals.md` describe the approval bullet and the new failure; the reviewer checklist still flags every suppression.

## Constraints
- Standard library Python only; no new dependency.
- Every kind in Outcome 1 is covered by an automated test, with an approved case, an unapproved case and a plan without `## Tasks`; `maint/check.py` passes.

## Coverage
- Who: the main session and the one-prompt Stop hook, which both run `converge`; the owner, who approves the plan and so its approval bullets.
- Trigger: `converge <plan>`, run by hand or by the Stop hook.
- Main path: the diff adds a suppression that a task approves → a note, pass; the diff adds none → pass as today.
- Branches and failures:
  - an unapproved suppression → a gap, exit 1;
  - an approval bullet whose paths the diff never touches → no effect;
  - an approval bullet with no path, or a kind not in Outcome 1 → the plan is refused as malformed;
  - "added" means the count of one kind in one file went up; a suppression removed, or moved within the file, is not an addition;
  - Markdown files and the plan's own files (the plan, its intent, their flows) are not scanned, so a doc that quotes a suppression never fails.
- Business rules: only the plan approves a suppression; nothing in the code diff itself (an inline reason, a comment) approves one. Test skips, deleted tests and removed asserts never fail.
- Data and states: read only; `converge` writes nothing.
- Security and privacy: N/A: local text read only, no hosts, no secrets.
- UI states: command line. An unapproved suppression prints as a gap line with path and matched text, and converge exits 1; an approved one prints as a note; the exit code is otherwise unchanged.
- Limits: N/A: the scan reads only the diff text `converge` already reads, so it adds no outside call or large input.

Flow: not needed: a single check with one decision (approved or not), no parties acting on each other.
Usability: not needed: a command-line check, no screen.

## Out of scope
- Running linters during an edit (a per-edit hook): a separate intent.
- Failing on test skips, deleted tests or removed asserts.
- Suppression forms for other languages (Java `@SuppressWarnings`, C# `#pragma warning`, shellcheck `disable=`).
- A starter-kit default lint rule set.

## Open questions
None.
