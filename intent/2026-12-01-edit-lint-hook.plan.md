status: planned # draft → planned → building → verified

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
