status: verified # draft → planned → building → verified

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
- In `converge`, for each (file, kind) with a net addition: it is approved when a live task has a `suppress` bullet whose glob matches the file and whose kinds include that kind, and that task's contract (`in_contract`, allow minus forbid) covers the file. An approved one adds the note `suppression approved: <path> <kind> by T<n>`. Anything else adds the gap `unapproved suppression: <path>: <kind> (+<n>): `<first matched text>``. Plans without `## Tasks` get no gap, but their `floor:` notes are now printed (intent Outcome 4).
- Review round 1 (hard-reviewer FAIL): the diff is read one changed file at a time, with `--literal-pathspecs`, `--no-ext-diff` and `--no-textconv`, and hunk lines taken by the counts in each `@@` header; diff headers are never parsed. This means no header-shaped content line or path with a space can hide a line. A `floor:` word no longer hides a suppression. The patterns also take `# NOQA`, `# flake8: noqa`, `# pragma no cover`, and an `eslint-disable` on a later line of a block comment. A renamed file is a new file, so its suppressions count as added.
- Review round 2 (hard-reviewer FAIL, a third round on the owner's decision): the diff also takes `--no-color` and `--text`. Paths are listed with `-z`. Git output is decoded from bytes, so a lone CR stays inside its line. The intent's own flows are not scanned. An unreadable untracked file becomes a note, not a crash.
- Review round 3 (PASS; its realistic MINORs fixed): `diff.suppressBlankEmpty` is forced off, so a blank context line can't throw off the hunk counts. Path names that aren't UTF-8 keep their bytes (`os.fsdecode`), and output escapes them. A plan without `## Tasks` still passes when git is missing. PASS check (FAIL; a fourth fix on the owner's decision): the test files with non-UTF-8 names are created only where the file system allows them (macOS refuses such names), and the self-test checks that the printed report holds every gap line under a strict stdout. T2's `allow` was widened after approval to `README.md` and `rules/global/{CLAUDE,AGENTS,GEMINI}.md`, which only describe the new gap and change no rule.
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
- allow: `skills/sdlc/SKILL.md` `docs/internals.md` `CLAUDE.md` `README.md` `rules/global/CLAUDE.md` `rules/global/AGENTS.md` `rules/global/GEMINI.md`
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
9. The changed sdlc skill run once in a fresh agent on a scratch repo, given only the skill: it writes a plan task that approves one suppression, and `converge` passes on it. Where it had to guess is recorded in the PR. (O6)

## Result
1. PASS, `sdlc-check.py --self-test`: 23 suppression lines across the 8 kinds each match only their kind, and 5 near-misses match nothing. Each kind is a gap in a tracked diff and in an untracked file, and so is each of these edge cases:
   - lines shaped like diff headers (`++ b/README.md`, `++n;`)
   - a line containing a `floor:` word
   - a path with a space
   - (round 2) a path holding `"` or `\`, a lone CR inside an added line, a `-diff` attribute, a glob-shaped path name, forced colour (`color.ui`/`color.diff=always`), and a `floor:` word in an untracked file
   - (round 3) merged hunks around a blank line under `diff.interHunkContext=1` and `diff.suppressBlankEmpty=true`, and a path name that is not UTF-8, tracked and untracked

   A suppression moved within a file, a removed one, and tracked or untracked Markdown are not gaps. `converge` exits 1. Mutation check in a scratch copy: 15 weakening mutants, each caught. Round 2 added 9 more, one per fix: `--no-color`, `--text`, `-z`, bytes decoding, the flows exemption, the untracked `floor:` order, `--literal-pathspecs`, the unreadable-file guard, and splitting untracked files on `\n` only. 8 are caught. The last is equivalent: every piece of an untracked line is scanned anyway, so splitting at a CR hides nothing. The intent's own flow file quoting a suppression is not a gap. An unreadable untracked file becomes a `floor: … not read` note. They removed the net decrement, the kind match, the glob match, the contract check, the `not needed` exclusion, the tracked Markdown skip, the `floor:` exemption fix, the hunk counts and the untracked scan; turned off the parser's kind check; dropped the no-Tasks notes; and narrowed the `noqa`, `no-cover`, `ts-ignore`, `eslint-disable` and `allow` patterns.
2. PASS, same self-test: approved suppressions become `suppression approved: … by T1` notes and are not gaps. A bullet approves only the kinds it names. None of these approve:
   - a `suppress` glob that does not match the path
   - a glob outside its task's `allow`
   - a path the task forbids
   - a task marked `not needed`

   A bullet with no glob, no kind or an unknown kind is refused.
3. PASS, same self-test: a plan without `## Tasks` passes with the added suppressions and prints their `floor:` notes. In a plan with `## Tasks`, an added skip, a deleted test and 3 removed asserts are notes, not gaps.
4. PASS, `dispatch.py --self-test`: the fixture T1 has a `- suppress:` bullet, and `--task` gives the same contract as the flags.
5. PASS, read: `skills/sdlc/SKILL.md` (the Tasks format bullet for `- suppress:`, and the Phase 4 converge paragraph, with the rename rule). `docs/internals.md` line 7. `README.md` (the `sdlc-check.py` row). `rules/global/CLAUDE.md`, `AGENTS.md` and `GEMINI.md` (the converge line in "The loop"). `rules/agents/reviewer.md` check 2 still says "Flag any unrequested linter or type-checker suppression".
6. PASS, `maint/check.py` passes. Install `--settings` then `--check` under a scratch HOME both exit 0. `sdlc-check.py map .` reports 0 gaps, after the map's citations of `parse_tasks`, `converge` and `main` were moved to their new lines and 4 views re-rendered.
7. PASS, `converge` on this branch: 17 changed paths, no gap except Results, and no unapproved suppression.
9. PASS, a fresh Sonnet agent given only the changed `SKILL.md` and a scratch repo wrote ``- suppress: `src/legacy.py` noqa`` for a `# noqa: F401`. With the line, `converge` exits 0 and prints `suppression approved: src/legacy.py noqa by T1`. Without it, `converge` exits 1 with `unapproved suppression: src/legacy.py: noqa (+1)`. Its guesses: whether a plan may exist without an intent, front matter at the plan's top, Proof for a plan with no Outcome items, and `noqa` vs `noqa: F401` as the kind (the example settled it). None of the guesses concern the new bullet beyond the kind name.
8. PASS, hard-reviewer (Fable 5.2) over five reviews:
   - Round 1: FAIL, 3 MAJOR and 7 MINOR, all fixed in c620804.
   - Round 2: FAIL, 1 MAJOR and 7 MINOR, all fixed in f200fa1. The owner approved this third round.
   - Round 3: PASS, with 3 realistic MINORs, fixed in c3526bb.
   - The check of those fixes: FAIL, 1 MAJOR (macOS) and 1 MINOR, fixed in 11f84f6. The owner approved this fix.
   - Re-check: PASS, with no open issue.

   Not run anywhere: macOS.
