status: shipped (PR #59) # draft → planned → building → verified

# Plan: dark factory batch 3 (CPB-26)

Plane CPB-26. Intent: `2026-12-03-dark-factory-batch-3.md`. Approved with the owner's go-ahead ("tiếp tục batch 3", one-prompt run). Fresh reader run; its guesses were settled in the intent (command names, cap kind, comment timing) or are HOW below.

## Files
`tools/sdlc-check.py` (new `oracle` command, shared scratch-copy helper, self-tests), `tools/canary-check.py` (new), `skills/sdlc/SKILL.md`, `skills/shiip/SKILL.md`, `rules/agents/reviewer.md` and `rules/agents/hard-reviewer.md` (same body), `hooks/loop/loop-wake.py` (pause, resume, 80 % notice, self-test), `maint/check.py`, `CLAUDE.md`, `README.md`, `docs/internals.md`, `docs/map/**`.

## Risks
- The oracle command differs between runs for a reason that is not behaviour (time, temp paths, random order): the comparison shows the first differing lines and the plan carries an ignore pattern; a command that fails on both sides is a gap, never "equal".
- The scratch-copy helper change breaks `redgreen`: its self-tests run unchanged.
- The pause file is checked too late and a wake starts: the check is the first thing `tick` does after reading the runs, before any ledger write; the self-test shows a quiet run is not woken and the ledger is unchanged.
- The 80 % notice repeats or blocks a wake: a per-day mark file written before the comment; a comment failure is swallowed.
- The canary check hits a slow site and hangs a run: each try has its own timeout and the whole check a 60 s default limit.
- `loop-wake.py` is an installed copy (`~/.claude/hooks/loop/`): `maint/check.py` runs its self-test; the install proof runs in a scratch HOME.

## Design
Not needed: three small standard tools and edits to one existing hook.
- Oracle marker on a Proof item: the word oracle, a colon, the command, and optionally `; ignore: <regex>`, all in one pair of parentheses and without a closing parenthesis inside. `sdlc-check.py oracle <plan> [--base ref]` runs the command in a scratch copy of the merge base and in a scratch copy of the branch (both built from tracked and untracked-not-ignored files, no `.git`), 300 s each (`SDLC_REDGREEN_TIMEOUT`).
- `canary-check.py <url> [--expect-text <text>] [--tries N] [--wait S] [--timeout S]`: http(s) only; exit 0 healthy (status 200-299 and the text found, when given), 1 not healthy after the tries, 2 cannot run (bad arguments). Prints the status and whether the text was found, never page content.
- Pause: `loop-wake.py pause` creates `~/.claude/1prompt-runs/.paused` (the folder the ledger already uses); `loop-wake.py resume` removes it; while it exists every `tick` line says `paused` and nothing is woken, closed or written, and the run's own caps are untouched.
- 80 % notice: `~/.claude/1prompt-runs/.wake-notice` holds the day last noticed; when the day's spend is at or above 0.8 times the cap and the mark is not today, `tick` prints the notice, the mark is written, and the next ticket comment it writes starts with the notice.

## Tasks

### T1 (main) oracle command
- allow: `tools/sdlc-check.py`
- check: `python3 tools/sdlc-check.py --self-test`

### T2 (main) canary check and the shiip step
- allow: `tools/canary-check.py` `skills/shiip/SKILL.md`
- check: `python3 tools/canary-check.py --self-test`

### T3 (main) pause and the 80 % notice in the wake timer
- allow: `hooks/loop/loop-wake.py`
- check: `python3 hooks/loop/loop-wake.py --self-test`

### T4 (main) sdlc and reviewer say how to use them
- allow: `skills/sdlc/SKILL.md` `rules/agents/reviewer.md` `rules/agents/hard-reviewer.md`
- check: `python3 maint/check.py`

### T5 (main) wiring and docs
- allow: `maint/check.py` `CLAUDE.md` `README.md` `docs/internals.md` `docs/map/**`
- check: `python3 maint/check.py`

## Proof

1. `python3 tools/sdlc-check.py --self-test`: an oracle command with the same exit code and output on both sides passes; a different output, a different exit code, a command that fails the same way on both sides, a timeout, and a missing marker each give a gap or exit 2; an ignore pattern hides a differing line; the scratch copies are removed. `redgreen` cases still pass. (O1)
2. `python3 tools/canary-check.py --self-test`: against a local test server, healthy with text passes; a 500, a missing text, a refused connection and a late answer fail after the retry limit; a server that recovers on the third try passes; a non-http address is exit 2; the output holds no page content. (O2)
3. Read `skills/shiip/SKILL.md`: after a deploy it runs the canary check, and on failure stops and asks the owner to roll back with the repo's Deploy-section rollback command. (O2)
4. `python3 hooks/loop/loop-wake.py --self-test`: with the pause file a quiet run is not woken, the ledger is unchanged and the line says paused; after `resume` it is woken; at 80 % the notice prints once per day and leads the next ticket comment; a failing comment does not block a wake. (O3, O4)
5. `python3 maint/check.py` passes with the changed reviewer and hard-reviewer (equal bodies), `sdlc` and `shiip`. Read `rules/agents/reviewer.md`: a refactor is asked for an oracle comparison. (O1)
6. `python3 tools/sdlc-check.py map .` reports 0 gaps and the install proof `HOME=$(mktemp -d) python3 maint/install.py --settings` then `--check` exits 0. (O1, O2, O3, O4)

## Result
1. PASS (after review round 1: the self-test's failure check now runs after the red-green and oracle blocks, so these cases count), `sdlc-check.py --self-test`: oracle equal output passes; a different output (first differing line shown), an ignore pattern hiding it, a command failing the same way on both sides (nothing compared), a test that passes only on the branch (fails on the merge base), a bad ignore regex, no marker (exit 2); `redgreen` cases unchanged. Mutation check by hand: not run.
2. PASS, `canary-check.py --self-test` against a local server: healthy with text, 500, missing text, 404, recovery on the third try, a late answer, a refused connection, a non-http address and zero tries (exit 2); the page text never printed.
3. PASS, `skills/shiip/SKILL.md` step 6 "Canary (CPB-26)": runs the check after the deploy, stops on exit 1 and names the repo's rollback, never rolls back unasked.
4. PASS, `loop-wake.py --self-test`: a paused tick wakes nothing and leaves the ledger alone; resume wakes; at 82 % the notice prints once, leads the ticket comment and writes its mark; a second tick the same day stays silent; a plane.py that fails does not block the wake.
5. PASS, `maint/check.py` (reviewer bodies equal, 14 skills valid, canary self-test added). `rules/agents/reviewer.md` item 9 asks a refactor for an oracle comparison.
6. PASS, `sdlc-check.py map .` 0 gaps; scratch-HOME `install.py --settings` then `--check` exit 0.
