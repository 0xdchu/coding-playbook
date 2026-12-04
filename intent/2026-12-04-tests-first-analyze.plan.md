status: building # draft → planned → building → verified

# Plan: locked tests first and a plan check before the build (CPB-32)

Plane CPB-32. Intent: `2026-12-04-tests-first-analyze.md`. Approved with the owner's go-ahead on the proposal ("Approved", 2026-12-04). Rated HARD (a skill's steps change): the main session does it, hard-reviewer reviews.

## Files
`tools/sdlc-check.py` (new `analyze` command, docstring, self-tests), `skills/sdlc/SKILL.md`, `CLAUDE.md` (the "Where things live" row), `README.md` (the `sdlc-check.py` row), `docs/internals.md`, `docs/map/**` (only if `map` says stale).

## Risks
- `analyze` reads the `Tests first:` line inside a code fence or the skill's own example: lines in fenced blocks are skipped (self-test).
- The lock compares glob strings, so `tests/**` forbidden as `tests/*` would pass a looser lock: the check asks for each glob verbatim (self-test), and the skill says so.
- A `redgreen` marker outside the test task's contract would prove some other test: each of its test paths must be inside the test task's `allow` and outside its `forbid` (self-test).
- Moving `sdlc-check.py` lines leaves the map stale: `sdlc-check.py map .` before the PR.
- Old plans break: `analyze` is a new command; `converge` and the loop are untouched (existing self-tests still pass).

Design: not needed: one function beside `converge` reusing `parse_tasks`, `numbered`, `trace`, `REDGREEN_MARK` and agent-guard's `in_contract`.

Tests first: not needed: the tool's self-tests live in its own file, so a test task could not be locked apart from the code.

## Tasks

### T1 (main) analyze in sdlc-check
- allow: `tools/sdlc-check.py` `docs/map/**`
- check: `python3 tools/sdlc-check.py --self-test`

### T2 (main) skill and docs
- allow: `skills/sdlc/SKILL.md` `CLAUDE.md` `README.md` `docs/internals.md`
- check: `python3 maint/check.py`

## Proof

1. `python3 tools/sdlc-check.py --self-test`: `analyze` passes a complete plan with a locked test task, and gives one gap each for no intent, a draft intent, no Tasks, no Proof, an untraced Outcome, a Proof naming a missing Outcome, no / two / empty `Tests first:` lines, a test task that is missing or `not needed`, a task not forbidding a test glob, no `redgreen` item, a `redgreen` path outside the test task; a `Tests first:` inside a fence is not read; an unparsable task is exit 2. (O1, O2)
2. `analyze` on this plan passes; on `2026-12-03-dark-factory-batch-8.plan.md` it fails only for the missing `Tests first:` line; `converge` on that older plan gives the same result as on `main`. (O2, O4)
3. A fresh agent given only `skills/sdlc/SKILL.md` writes a plan for a small feature on a scratch repo and runs `analyze`; record where it had to guess. (O3)
4. `python3 maint/check.py` passes; `sdlc-check.py map .` 0 gaps; `HOME=$(mktemp -d)` install `--settings` then `--check` exit 0. (O4)
5. `sdlc-check.py converge` on this plan: 0 gaps.

## Result
1. PASS, `sdlc-check.py --self-test`: 27 `analyze` cases (a complete locked plan and `not needed` pass; one gap each for no intent, draft or no frontmatter, no Tasks, no Proof, untraced Outcome, Proof naming O7, 0 / 2 / fenced / empty `Tests first:`, `not needed:` with no reason, T9, a test task marked `not needed`, a task not forbidding `tests/**`, a looser `tests/*`, no redgreen item, a redgreen path in `src/`, one path of two outside); a dropped task need not forbid; after review round 1 also: every glob of a two-glob test task forbidden, a redgreen path the test task forbids, no path, `..`, no command, the test task alone, `Draft`, an empty status before another key, no closing frontmatter (the reviewer's three surviving mutations and two more now fail the self-test); after round 2 also a quoted or punctuated `draft` (four forms) and a quoted `approved`; after round 3 (owner-allowed) `""` and `''` as no status; command line exit 0, 1 and 2 (`refused:` for a task with no check); the rest of the self-test unchanged and passing.
2. PASS, `analyze` on this plan: 0 gaps (note: tests first not needed); on `2026-12-03-dark-factory-batch-8.plan.md`: exit 1, one gap, the missing `Tests first:` line. `converge` on that plan with `--base dfe8f2f`, this branch's tool against `main`'s: the same 6 gaps and notes (the old copy, run from inside the tree, also saw itself as a changed path).
3. PASS, a fresh Sonnet agent given only `skills/sdlc/SKILL.md` wrote an intent and plan for `subtract()` on a scratch repo: `clarify` and `analyze` passed first time (`Tests first: T1`, T2 forbids the test path, a redgreen item). Guesses: (a) T1's `check:` `make test` cannot pass before the code, and the Phase 3 review step read as contradicting it: fixed, the skill now says a tests-first task's check collects or lints the tests and the main session hands the reviewer their failing output; (b) whether redgreen paths are files or globs: fixed ("files, not globs"); the check wording was changed again after this run (review round 1: a test collection or type check also fails on a missing import), and that wording was not re-run by a fresh agent; (c) the plan's status line format and the intent's status after the plan is written: not this change's rules, left as they are.
4. PASS, `maint/check.py` (memory cap 6G): PASS; `sdlc-check.py map .`: 0 gaps after moving 8 line citations of `tools/sdlc-check.py` in four views and re-rendering; `HOME=$(mktemp -d)` `install.py --settings` exit 0, `--check` exit 0.
5. PASS, `sdlc-check.py converge` on this plan: 0 gaps (14 changed paths, all inside T1 or T2; the plan and intent are its own).
