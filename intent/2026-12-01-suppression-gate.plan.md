status: building # draft → planned → building → verified

# Plan: converge fails on unapproved lint suppressions

Intent: `intent/2026-12-01-suppression-gate.md` (approved). Plane CPB-18. Rated HARD (a gate change, repo CLAUDE.md): the main session builds, hard-reviewer reviews.

## Files
1. `tools/sdlc-check.py` and a fixture in `tools/dispatch.py`'s self-test: the kinds table, the parser's new bullet, the per-kind counting in `floor_notes`, the gap in `converge`, the module docstring and the self-test.
2. `docs/map/**`: re-render, because the map cites `tools/sdlc-check.py` lines this edit moves.
3. `skills/sdlc/SKILL.md`: the `- suppress:` bullet in the Tasks format and the new failure in Phase 4.
4. `docs/internals.md`: the `sdlc-check.py` self-test line names the suppression gate.
5. `CLAUDE.md` (repo): the HARD line for the task parser says converge fails on an unapproved suppression.

## Design
Design: not needed: no new component, no stored data, no outside service. One script changes in place:

- `SUPPRESSION` becomes `SUPPRESSION_KINDS`, an ordered list of (kind, regex), one row per kind in intent Outcome 1. A line can match several kinds; each is counted.
  - `noqa`: `#\s*(?:ruff:\s*)?noqa\b`
  - `type-ignore`: `#\s*(?:type|pyright):\s*ignore\b`
  - `pylint`: `#\s*pylint:\s*disable\b`
  - `no-cover`: `#\s*pragma:\s*no\s*cover\b`
  - `ts-ignore`: `(?://|/\*|\*)\s*@ts-(?:ignore|expect-error|nocheck)\b`
  - `eslint-disable`: `(?:/\*|//)\s*eslint-disable(?:-next-line|-line)?\b`
  - `nolint`: `//\s*nolint\b`
  - `allow`: `#!?\[allow\(`
- Task bullet: `- suppress: `<glob>` [`<glob>` …] <kind> [<kind> …]`. The globs come first, in backticks; then one or more bare kind names from the table, separated by spaces. A task may have several `suppress` bullets. The parser refuses a bullet with no glob, no kind, or an unknown kind. Parsed tasks get `"suppress": [(globs, kinds), …]`, which defaults to `[]`, so `dispatch.py` and older plans are unchanged.
- "Added" (intent): for each file and kind, count matches on the diff's `+` lines and on its `-` lines (each line of an untracked file counts as added). The file has `added − removed` new suppressions of that kind when that number is above 0. A move within a file nets to 0. The existing `floor:` notes keep one line per suppression, so the reviewer still sees each one.
- In `converge`, for each (file, kind) with a net addition: it is approved when a live task has a `suppress` bullet whose glob matches the file and whose kinds include that kind, and that task's contract (`in_contract`, allow minus forbid) covers the file. An approved one adds the note `suppression approved: <path> <kind> by T<n>`. Anything else adds the gap `unapproved suppression: <path>: <kind> (+<n>): `<first matched text>``. Plans without `## Tasks` return before this step, as they do today.
- Skips, deleted tests and removed asserts: unchanged notes.

## Risks
- A regex that is too wide fails real plans. The fixtures include near-misses that must not match: `noqa_count = 1`, `"type: ignored"` with no `#`, `allowance(`, and `eslint-disabled-thing`.
- The new bullet breaks `dispatch.py --task`. `dispatch.py --self-test` runs in `maint/check.py`. A fixture plan that has a `suppress` bullet must still dispatch.
- Editing this script moves the line numbers `docs/map` cites. `sdlc-check.py map .` catches this; T1 re-renders the map.
- This plan quotes suppression text, but it is Markdown and one of the plan's own files, so it is never scanned.
- A builder does not learn which suppressions are approved from the `dispatch.py` hand-off text. This is accepted: the plan says it, and the hand-off does not change in this work.

## Tasks

### T1 (main) Suppression kinds, approval bullet and gate in sdlc-check
- allow: `tools/sdlc-check.py` `tools/dispatch.py` `docs/map/**`
- check: `python3 tools/sdlc-check.py --self-test`
- check: `python3 tools/dispatch.py --self-test`

### T2 (main) Document the bullet and the gate
- allow: `skills/sdlc/SKILL.md` `docs/internals.md` `CLAUDE.md`
- check: `python3 maint/check.py`

## Proof
1. `python3 tools/sdlc-check.py --self-test` passes, and its new cases show three things. Each of the 8 kinds is found in a tracked diff and in an untracked file, and the 4 near-misses are not. An unapproved suppression is a gap, and converge exits 1 through `main()`. A suppression moved within a file is not counted. (O1, O2)
2. In the same self-test: a suppression approved by a matching `suppress` bullet is a note, not a gap. A bullet whose glob is outside the task's `allow` does not approve. A bullet with an unknown kind, or with no glob, is refused as malformed. (O3)
3. In the same self-test: a plan without `## Tasks` still passes when its branch adds a suppression. Added skips, deleted tests and removed asserts in a plan with `## Tasks` are notes and not gaps. (O4, O5)
4. `python3 tools/dispatch.py --self-test` passes, with a fixture plan that has a `suppress` bullet.
5. `skills/sdlc/SKILL.md` (the Tasks format and Phase 4) and `docs/internals.md` (the `sdlc-check.py` line) describe the bullet and the failure. `rules/agents/reviewer.md` check 2 still flags suppressions. Read and quoted in the PR. (O6)
6. The whole Verify: `python3 maint/check.py`; `HOME=$(mktemp -d)` install `--settings` then `--check`; `python3 tools/sdlc-check.py map .` with 0 gaps.
7. `python3 tools/sdlc-check.py converge intent/2026-12-01-suppression-gate.plan.md` on this branch: no gaps.
8. hard-reviewer PASS on the diff, with converge's output.

## Result
1. PASS, `sdlc-check.py --self-test`: 21 suppression lines across the 8 kinds each match only their kind, and 5 near-misses match nothing. Each kind is a gap in a tracked diff and in an untracked file (16 gaps). A move within a file, a removed suppression and a Markdown file are not gaps. `converge` exits 1. Mutation check in a scratch copy: removing the per-kind net count, the kind match, the contract check, the untracked scan, the gap or the parser's kind check, or narrowing the `noqa`, `ts-ignore` or `allow` patterns, each fails the self-test.
2. PASS, same self-test: approved suppressions become `suppression approved: … by T1` notes and are not gaps. A bullet approves only the kinds it names. A `suppress` glob outside its task's `allow`, or on a path the task forbids, does not approve. A bullet with no glob, no kind or an unknown kind is refused.
3. PASS, same self-test: a plan without `## Tasks` passes with 16 added suppressions. An added skip, a deleted test and 3 removed asserts are notes, not gaps.
4. PASS, `dispatch.py --self-test`: the fixture T1 has a `- suppress:` bullet, and `--task` gives the same contract as the flags.
5. PASS, read: `skills/sdlc/SKILL.md` (the Tasks format bullet for `- suppress:`, and the Phase 4 converge paragraph); `docs/internals.md` line 7 (the `sdlc-check.py` self-test names the CPB-18 gate); `rules/agents/reviewer.md` check 2 still says "Flag any unrequested linter or type-checker suppression".
6. PASS, `maint/check.py` passes. Install `--settings` then `--check` under a scratch HOME both exit 0. `sdlc-check.py map .` reports 0 gaps, after the map's citations of `parse_tasks`, `converge` and `main` were moved to their new lines and the 4 views re-rendered.
7. PASS, `converge` on this branch: 13 changed paths, no gap except the Results this commit fills, and no unapproved suppression.
