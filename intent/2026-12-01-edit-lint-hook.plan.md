status: verified # draft → planned → building → verified

# Plan: per-edit lint hook

Intent: `intent/2026-12-01-edit-lint-hook.md` (approved). Plane CPB-19. Rated HARD under the repo's CLAUDE.md: it is a hook the installer spreads to every machine, and it runs commands. The main session builds it, and hard-reviewer reviews.

## Files
1. `hooks/edit-lint/edit-lint.py` (new): the hook, the owner's `approve` command and `--self-test`.
2. `maint/install.py`: copy the hook; two session hook entries.
3. `maint/check.py`: run its self-test.
4. `CLAUDE.md` (repo): a "Where things live" row; the hook in the HARD list.
5. `docs/internals.md`: a section on the hook: how it works and its limits.
6. `README.md`: the file table row; how to add `.claude/lint.json` and approve it.
7. `skills/starter-kit/project-CLAUDE.md` and its `project-AGENTS.md` and `project-GEMINI.md`: one Verify line pointing at `.claude/lint.json`.
8. `docs/map/**`: the Architecture view cites the new hook (map coverage would otherwise fail).

## Design
```
Edit/Write/MultiEdit/NotebookEdit ok ──PostToolUse──► edit-lint.py post-tool
   │ repo top + common git dir (git rev-parse)        │
   │ .claude/lint.json → sha256 ─► ~/.claude/edit-lint/approvals.json
   │   approved? ──no──► once per session_id: "needs approval: run …" (additionalContext)
   │   yes ─► each glob that matches the relative path ─► run `<command> <path>` (shell, top, own process group)
   └─ failures ─► one additionalContext block, exit 0 always

Edit/Write/MultiEdit/NotebookEdit/Bash ──PreToolUse──► edit-lint.py pre-tool
   └─ the tool touches ~/.claude/edit-lint/ or runs `edit-lint.py approve` ─► deny

owner terminal: python3 ~/.claude/hooks/edit-lint/edit-lint.py approve [<repo>]
   └─ prints the repo, the file and its commands; asks to type `yes` on the terminal (stdin a TTY), then stores the hash
```
- **Lint file format** (`.claude/lint.json`): `{"lint": [{"glob": "*.py", "command": "ruff check --quiet"}, …]}`. Unknown keys, a missing `lint` list, an entry without both strings, or an empty glob or command each make the file unparsable.
- **Matching**: `fnmatch`-style on the path relative to the repo's top (POSIX separators). `**/` matches zero or more folders. A glob with no `/` matches the file name in any folder.
- **Run**: `<command> <shlex-quoted relative path>`, through `/bin/sh`, from the repo's top, with stdin closed and in its own process group. It is killed whole after 30 s, or after the time left of the 60 s for this edit. Commands past the 60 s are skipped and named. Exit 0: nothing shown. Exit 127 or "not found" on stderr: a one-line "linter not installed". The file's sha256 before and after: a change gets the line "the file changed under `<command>`".
- **Output to the agent**: PostToolUse JSON with `hookSpecificOutput.additionalContext`. Per failing command: `lint: <command> <path> (exit n)` and then its output, cut to 60 lines and 6,000 characters, with `… <k> more lines cut`. The hook always exits 0; any exception becomes one line, `edit-lint: <error>`.
- **Approvals**: `~/.claude/edit-lint/approvals.json`, `{"<common git dir>": ["<sha256>", …]}`. Writes are atomic (temporary file, then rename). Session notes go in `~/.claude/edit-lint/seen/<session_id>`, pruned after 7 days.
- **Owner-only approval** (intent Outcome 3), best effort like the owner-token guard: `approve` refuses unless stdin and stdout are a terminal and `yes` is typed. An agent's Bash tool has no terminal. The PreToolUse mode denies an agent tool call that writes under `~/.claude/edit-lint/` (Edit, Write, MultiEdit or NotebookEdit by path; Bash by the path text) or runs `edit-lint.py approve`. Limits, documented: a script file or encoded words are not seen, as with the owner-token guard.
- Review round 1 (hard-reviewer FAIL) changed these:
  - The lint file must be printable text, and it is parsed before the approval check.
  - Only exit 127 counts as "not installed".
  - Pre-tool works on shell words: a shell's `-c` argument is split again, and message-flag text is skipped.
  - A path starting with `-` is passed as `./…`.
  - `[…]` classes work in globs that contain `/`.
  - A signal to the hook kills the running linter group.
  - The approval message quotes its paths.
- Review round 2 (PASS; its realistic MINORs fixed):
  - Pre-tool is back on the raw command text, case-insensitive; only the plain text of a message flag is taken out. A grep or heredoc naming the store is refused, on purpose.
  - Edit-tool paths are compared case-folded.
  - A negated glob class never matches `/`, and an invalid glob makes the file unparsable.
  - The module docstring is updated, and no longer says the terminal check is a fence on its own.
- The check of those fixes failed (three MINORs). The owner chose these fixes: no exemption for message text at all; `approve` also caught as an argument list; `[^…]` treated like `[!…]`.
- The next checks: a `[^…]` rewrite for globs with no `/` broke `[[^]`. The owner chose the root fix: every glob goes through one translator, and a glob with no `/` is matched against the file name. The deny reason names `-F`/`--body-file`.
- **Fast path** (≤ 1 s): when there is no `.claude/lint.json` at the top, the hook exits after one `git rev-parse` and one stat.
- **Installer**: copy to `~/.claude/hooks/edit-lint/edit-lint.py`. With `--settings`, register two entries:
  - `PostToolUse` (matcher `Edit|Write|MultiEdit|NotebookEdit`, timeout 90): `python3 "$HOME/.claude/hooks/edit-lint/edit-lint.py" post-tool || true`
  - `PreToolUse` (matcher `Bash|Edit|Write|MultiEdit|NotebookEdit`, timeout 10): `… pre-tool || true`

Design notes:
- The stack is standard-library Python 3, like the other hooks.
- No outside service, no environment variables, no network.
- The hook reads the repo's `.claude/lint.json` and writes only under `~/.claude/edit-lint/`.

## Risks
- **The hook slows every edit.** Proof 1 times the fast path on a repo without a lint file.
- **The hook breaks a session.** Every error must become exit 0 plus one line, never exit 2. The self-test feeds bad JSON, a missing git, an unreadable lint file, and a hook input with no session ID.
- **A command that hangs, or starts children.** The process-group kill gets a self-test with a command that starts a sleeping child.
- **An agent approves.** Proof 3 drives `approve` without a terminal, and the PreToolUse deny cases.
- **Feedback noise from old lint debt in a file.** Accepted by the owner (whole file); output is capped.
- **Map coverage fails on a new code file.** T3 updates the map.
- **The installer adds entries twice, or the session hook timeouts drift.** The installer self-test in `check.py` covers registration; Proof 5 runs it.

## Tasks

### T1 (main) The hook, its approve command and self-test
- allow: `hooks/edit-lint/**`
- check: `python3 hooks/edit-lint/edit-lint.py --self-test`

### T2 (main) Install, check and docs
- allow: `maint/install.py` `maint/check.py` `CLAUDE.md` `docs/internals.md` `README.md` `skills/starter-kit/project-CLAUDE.md` `skills/starter-kit/project-AGENTS.md` `skills/starter-kit/project-GEMINI.md`
- check: `python3 maint/check.py`

### T3 (main) Map
- allow: `docs/map/**`
- check: `python3 tools/sdlc-check.py map .`

## Proof
1. `edit-lint.py --self-test` passes. Its cases on a scratch repo with a fake linter: an approved lint file runs each matching command on the edited path (relative to the top, last argument), and a failure's output reaches `additionalContext`; exit 0 shows nothing; no lint file and no matching glob give empty output, timed at ≤ 1 s; several matching commands run in order; the glob rules (`**`, a name with no `/`). (O1, O2, O5)
2. Same self-test, trust: an unapproved or changed lint file runs nothing (a marker file the command would write stays absent); the approval message appears once per session ID; a linked worktree of the same clone uses the clone's approval. (O3)
3. Same self-test, owner-only: `approve` without a terminal is refused and writes nothing; with a fake terminal and `yes` it stores the hash; PreToolUse denies Edit/Write under `~/.claude/edit-lint/`, a Bash command naming that folder, and `edit-lint.py approve`, and allows ordinary edits and commands. (O3)
4. Same self-test, never breaks: bad hook JSON, no git, an unparsable lint file, a missing linter (exit 127), a 30 s timeout with a child process (killed; run with the time limit lowered by environment for the test), the 60 s budget skipping later commands, and a fixer that changes the file. Each exits 0 with at most the documented line. Output over 60 lines or 6,000 characters is cut, with the count. (O4)
5. `python3 maint/check.py` passes, and runs this self-test. `HOME=$(mktemp -d) python3 maint/install.py --settings`, then `--check`, both exit 0 and register both entries once; a second install adds nothing. (O6)
6. The README section and the starter-kit Verify line are read and quoted in the PR. (O7)
7. Live: in a new Claude Code session on a scratch repo with an approved `.claude/lint.json` (a fake linter that fails on `bad`), an Edit writing `bad` shows the lint output to the agent, and an Edit writing `good` shows nothing. Recorded in the PR. (O1, O4)
8. `python3 tools/sdlc-check.py map .`: 0 gaps.
9. `converge` on the build branch: no gap; hard-reviewer PASS.

## Result
1. PASS, `edit-lint.py --self-test` on a scratch repo with a fake linter:
   - An approved file runs both matching commands in order, each with the path relative to the top as its last argument (`src/deep/er/b.py`). The failing output reaches the text for the agent. A pass shows nothing.
   - No lint file, and no matching glob, give nothing within 1 s.
   - The globs `src/**/*.py` (which also matches a file right in `src/`), `docs/*.md` (one folder only), `*.py` and `a*.py` (matched against the file name in any folder) behave as specified.
   - A notebook edit works. Other tools, a deleted file and a file outside any repo give nothing.
2. PASS, same self-test: an unapproved lint file runs nothing and gives the approval message once per session ID, and again for a new one. A changed file (now `touch PWNED`) is not approved, and `PWNED` stays absent. A linked worktree uses its clone's approval.
3. PASS, same self-test: `approve` without a terminal exits 3 and stores nothing. Under a pty, `no` stores nothing (exit 1), and `yes` shows the commands and stores the hash (exit 0). `approve` refuses an unparsable file and a folder outside git (exit 2). pre-tool denies a Write into the store, an Edit by a `~` path, a Bash command naming the store, and `… | edit-lint.py approve`. It allows an ordinary edit, `git status`, the hook's own folder and the self-test. The hook process prints a PreToolUse deny.
4. PASS, same self-test, never breaks:
   - Unparsable lint files give one line, and 4 bad shapes are refused.
   - A missing linter gives one line (exit 127).
   - With the limit lowered to 1 s, `slowlint` is stopped and its sleeping child killed. With the 1.5 s budget, the later command is skipped and named.
   - A fixer that changes the file is named.
   - 100 lines of output are cut to 60, with `… 40 more line(s) cut`, and the character cap holds.
   - Bad hook JSON, odd input and no git on PATH: exit 0, at most one line.

   Mutation check: 18 weakening mutants, all caught. They are the approval check, the once-per-session mark, the terminal and `yes` checks, the process-group kill, the budget, the changed-file note, the line cap, the name-only and `**/` glob rules, `*` staying in one folder, the clone ID, the three pre-tool checks, and the catch-all.
5. PASS: `maint/check.py` passes, and runs this self-test; its installer test now expects the PostToolUse entry and the edit-lint PreToolUse entry. In a scratch HOME, `install.py --settings` exits 0 and registers `… edit-lint.py post-tool || true` and `… pre-tool || true`. A second install exits 0 and leaves `settings.json` unchanged. `--check` exits 0.
6. PASS, read:
   - README, the `hooks/edit-lint/edit-lint.py` row: "Per-edit lint: after each file edit, runs the commands of the repo's `.claude/lint.json` on that file and gives failures to the agent (never blocks). A lint file runs only once the owner approved its exact content in their own terminal: `python3 ~/.claude/hooks/edit-lint/edit-lint.py approve <repo>` …"
   - The starter-kit Verify line in its CLAUDE, AGENTS and GEMINI templates: "Per-edit lint (optional): `.claude/lint.json` maps globs to per-file lint commands that the edit-lint hook runs after each edit, once the owner approved it".
7. PASS, live: a headless Claude Code session (`claude -p`, Haiku 5.5) on a scratch repo, with only this hook in its settings and an approval in a scratch HOME:
   - Writing `a.txt` with `bad` gave the agent: "lint: `…/livelint a.txt` (exit 1) a.txt:1: found the word bad (LIVE-LINT)".
   - Writing `b.txt` with `good` gave "no hook message".
   Round 1 added these cases:
   - A lint file with `\r`, an escape character or a bidi override is refused, and `approve` with it exits 2.
   - A failure whose output says "file not found" shows its output.
   - Unparsable and unreadable lint files give their line with no approval needed.
   - An edit with no session ID gets the message once.
   - `--fix.py` reaches the linter as `./--fix.py`.
   - `src/*.[ch]` and `[!…]` match.
   - The message quotes a repo path with a space.
   - A SIGTERM to the hook kills its running linter, and the hook exits 0.
   - pre-tool denies `cd ~/.claude && cp … edit-lint/approvals.json`, `script -qec "… edit-lint.py 'approve' ."` and `bash -c '… approve .'`. It allows a commit message and a PR body that name them, and a grep for the words.

   11 more mutants, one per fix, are all caught.
8. PASS, `sdlc-check.py map .`: 0 gaps. The Architecture view gained an `edit_lint` node (Guards) with the edge `claude_code → edit_lint` (PostToolUse), and the moved install and check citations were re-pointed.
9. PASS: `converge` has no gap except this item. hard-reviewer (Fable 5.2) gave PASS at 0120640, after fix rounds on control characters, pre-tool false negatives and positives, case-insensitive paths, and glob classes (one translator for every glob). Its last comparison, about 2 million glob and name pairs against an independent matcher, found no wrong answers; the only refusals are reversed ranges, as documented. One known gap remains, listed in `docs/internals.md`: a class range with `/` as an endpoint (`[/-9]`) loses the range.
