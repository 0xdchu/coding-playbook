---
status: shipped (PR #49) # draft → approved → planned → building → verified → shipped (PR #n)
---
# Per-edit lint hook

Plane CPB-19.

## Problem
An agent learns that its code breaks the project's linter only when the builder runs its checks at the end, or when the reviewer reruns them. By then the same mistake may be repeated across many files, and the agent fixes it in one late batch or silences it. Feedback right after each edit would let the agent fix each problem while it still has the code in view.

## Outcome
1. In a repo with a lint file the owner has approved, each successful file edit by an agent (main session or any subagent) is followed by the matching lint commands run on that file. A command that exits non-zero has failed, and the agent gets its output before its next step. A command that exits 0 has passed, and its output is not shown.
2. A repo declares its lint commands in one checked-in file, `.claude/lint.json` at the repo's top. It maps file globs to commands, and each command gets the edited file's path, relative to the repo's top, as its last argument.
   - A glob is matched against that relative path. `**` crosses folders, and a glob with no `/` matches the file name in any folder.
   - One edited file can match several commands, and each one runs, in the file's order.
3. The hook runs a repo's lint file only while its exact content matches a content the owner approved for that repo. All work trees of one clone count as one repo, so a builder's worktree needs no new approval. Approvals are stored outside the repo, and only the owner gives one, with a command the installer puts on the machine; an agent never approves. A changed or never-approved file runs nothing, and the agent is told, once per session ID the hook receives, that the owner must approve it and with which command.
4. The hook never blocks an edit, never stops a session and never fails a tool call. Every error inside it, of whatever kind, becomes at most one line to the agent.
5. When lint passes, there is no lint file, or the edited path matches no glob, the agent sees nothing.
6. The installer registers the hook for every session with `--settings`, once, beside other hooks. `--check` reports it when it is missing.
7. The sdlc skill or the starter-kit template tells a project how to add its lint file. The README lists the hook.

## Constraints
- Standard library Python only; no new dependency.

## Coverage
- Who: the owner, who writes or accepts a repo's lint file and approves it; the main session and every subagent, whose edits trigger it; the linters a repo names.
- Trigger: a file-editing tool call that succeeded (create, overwrite or edit a file, or a notebook edit), in a git work tree.
- Main path: the edited path matches globs in the approved lint file → each matching command runs on that file from the repo's top → a non-zero exit or any output on failure is given to the agent, with the command and the path.
- Branches and failures:
  - no lint file in the repo, or no glob matches → nothing happens;
  - a lint file not approved, or changed since approval → nothing runs; the agent is told once per session that it needs the owner's approval, with the command the owner runs;
  - a lint file that cannot be parsed → nothing runs; one line to the agent naming the file and the error;
  - the linter is not installed (command not found) → one line to the agent, the edit is kept;
  - a command runs past its time limit → it is stopped, and the agent is told that it timed out;
  - the time for all commands after one edit runs out → the commands not yet run are skipped, and the agent is told which ones;
  - the edited file was deleted or is outside the repo → nothing happens;
  - a command changes the content of the file it checks (an auto-fixer) → the agent is told that the file changed under it, along with any output;
  - edits made through a shell command, not an edit tool → not linted (out of scope);
  - the same file edited many times quickly → each edit is linted; no queue or merging.
- Business rules:
  - Approval is per repo and per exact file content. Any change needs a new approval.
  - Lint output is feedback, never a gate. `converge`, the builder's checks and the reviewer stay the gates.
- Data and states: the repo's lint file (checked in); the approvals (outside every repo, per user: repo and approved content); a per-session note that the "needs approval" message was already shown.
- Security and privacy: the hook runs commands that a repo file names. Only owner-approved content runs, so a cloned or edited repo cannot run new commands. No network, and no secrets read.
- UI states: the agent sees, after an edit:
  - nothing when all is well;
  - otherwise one block per failing command: the command, the path and the output (trimmed);
  - one line for a missing linter, an unparsable file, a timeout or a file changed by its linter;
  - once per session, the approval message.

  The owner's approve command prints what it approved (repo, file and the commands it will run) and exits 0, and exits non-zero on a missing or unparsable file.
- Limits:
  - 30 s per command; 60 s for all commands run after one edit.
  - At most 60 lines and 6,000 characters of output per command given to the agent; the rest is cut, with a line saying how much was cut.
  - At most 1 second of hook time, all checks included, when there is no lint file or the path matches no glob.

Flow: not needed: one hook with a short chain of checks on a single party's action; the branches are listed above.
Usability: not needed: no screen; agent-facing text and one owner command.

## Out of scope
- Edits made through shell commands (`sed`, a heredoc, a formatter run by hand).
- Blocking a stop or an edit on lint failures (the gate is `converge` and review).
- Filtering output to the changed lines only.
- Detecting linters by their config files; a repo that wants the hook writes its lint file.
- Type checkers that need the whole project (`tsc`, `mypy` on a package) beyond what a per-file command can do; a repo may still name them, within the time limit.

## Open questions
None.
