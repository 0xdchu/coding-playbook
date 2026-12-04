# coding-playbook

Which model does which job in a Claude Code setup, how work is handed from one role to another, and the skills that go with it. Everything here installs into `~/.claude`.

## Roles and rules (`rules/`)

Which model does which job and the rules every session follows. Only `rules/` holds these; everything else here is tooling around them or a skill.

| File | Installs to | What it is |
|---|---|---|
| `rules/agents/builder.md` | `~/.claude/agents/` | Sonnet 5.5: implements an approved plan step; edits the working tree only |
| `rules/agents/reviewer.md` | `~/.claude/agents/` | Opus 5.5: independent review of a MEDIUM change; never edits |
| `rules/agents/hard-reviewer.md` | `~/.claude/agents/` | Fable 5.2: the same review for HARD changes, by a different model from the one that wrote them |
| `rules/agents/transcriber.md` | `~/.claude/agents/` | Haiku 5.5: mechanical copying and conversion only |
| `rules/global/CLAUDE.md` | `~/.claude/CLAUDE.md`, between markers | Model economy, task rating (EASY / MEDIUM / HARD), the review loop, working practice, switching models, honesty |
| `rules/global/settings-defaults.json` | `~/.claude/settings.json`, with `--settings` | The `enabledPlugins` and `skillOverrides` every machine shares |

## Skills (`skills/`)

Skills are separate from the roles: each folder is one skill, invoked by name or by hand, and installs on its own.

| File | Installs to | What it is |
|---|---|---|
| `skills/runtime-verify/` | `~/.claude/skills/` | `/runtime-verify`: run the real app in headless Chromium from a scenario file and write screenshots, console and network logs and a verdict into `evidence/<name>/`; a Proof item names it with `(evidence: <path>)` and `converge` checks it |
| `skills/starter-kit/` | `~/.claude/skills/` | `/starter-kit`, run once per repo: `CLAUDE.md` from the template (with a `## Boundaries` section and `boundaries.md`, the module-boundary check recipes), git identity, only the plugins, MCP servers and skills the repo needs. Invoked by hand only |
| `skills/handoff/` | `~/.claude/skills/` | `/handoff`: `save` writes where the work stands to `HANDOFF.md` before `/clear`; `resume` reads it in the new session |
| `skills/agent-team/` | `~/.claude/skills/` | A one-approval run-to-done playbook: build, independent review, fix, merge, verify, with role agents across waves (hand-invoked in the defaults) |
| `skills/create-skill/` | `~/.claude/skills/` | Turn a recurring job into a skill from a one-page template, trial it, with an eval and a feedback log (hand-invoked in the defaults) |
| `skills/secrets/` | `~/.claude/skills/` | Keep API keys and passwords safe when delegating work to an agent, and push code to GitHub without leaking anything |
| `skills/whats-next/` | `~/.claude/skills/` | Triage the session: sweep for unfinished work, propose next steps and the dependencies of large changes; read and propose only |
| `skills/system-map/` | `~/.claude/skills/` | `/system-map`: a repo's committed map in `docs/map/`: an Architecture view grouped by domain, a Docs view (source of truth, derived, internal, schema) and runtime paths, every part citing its code; `sdlc-check.py map` checks citations, coverage and fresh renders, and `converge` fails on a stale map |
| `skills/shiip/` | `~/.claude/skills/` | `/shiip`: carries a built and tested change to done in one run: gate, commit, review by rating, push, PR, wait for CI and read PR comments, merge, deploy, clean up the branch and worktree, close the ticket, summary; stops where the repo keeps a step with the owner. Claude Code's built-in `/ship` reviews in the same session and never merges |
| `skills/graph/` | `~/.claude/skills/` | Draw how a system works as one offline HTML page: numbered sequence diagrams (frames, webhooks, replies) and flowcharts (decisions, loops), each step checked against declared links and cited code lines; pinned citations that report moved or changed code, a `--changed-since` view of what a change touched, planned (not built) parts, and a developer-label view |
| `skills/teardown/` | `~/.claude/skills/` | Decompose an existing product, write a clean-room spec, then build from the spec only |
| `skills/orca-worktree-setup/` | `~/.claude/skills/` | Setup scripts so every new Orca worktree gets the gitignored local files it needs |
| `skills/sdlc/` | `~/.claude/skills/` | The artifact chain intent, plan, build, verify, ship; an intent has a Coverage list and, when the work branches, flows drawn with the `graph` skill and checked by `clarify`; a fresh-reader agent reads the intent before approval; a plan's `## Tasks` section feeds the builder's contract and its Proof items name the Outcome items they prove |
| `skills/static-mockup-visuals/` | `~/.claude/skills/` | Make a scoped visual change to a single-screen static mockup in code, then render and inspect the requested desktop and mobile frames |

## Design systems (`design-systems/`)

Six design snapshots the `mockup` skill (BYFA-skills, `0xdchu/BYFA-skills`) can copy in one step: **shadcn/ui** for modern SaaS, **Radix Colors** for
app UI, **Open Props** for playful products, **Microsoft Fluent 2** for productivity apps and **IBM Carbon 11** for
enterprise consoles, plus **Flex-style** for luxury private-banking editorial (an original interpretation
of flex.one, no site code or assets copied). Each folder is five files — a manifest, tokens, components, a reference page and the upstream
LICENSE — and `maint/check.py` fails when a file is missing or a manifest class is not shown in the reference.

## Tooling, hooks and history

Run from the repo, or installed as hooks. None of it assigns a role.

| File | Installs to | What it is |
|---|---|---|
| `tools/dispatch.py` | run from the repo | Writes a builder's worktree and task contract (`new`, `contract`, `show`, `done`) |
| `tools/sdlc-check.py` | run from the repo | `analyze <plan>` checks a plan before the first dispatch: its intent approved, Tasks and Proof present, every Outcome item traced, one `Tests first:` line, and a named tests-first task, not the only live task, locked (every other task forbids its globs) and proved by a `redgreen` item with a command and test paths inside it; `redgreen <plan>` proves a bug fix's test fails on the merge base and passes on the branch; `converge` also checks a `## Guardrails` section and `(evidence: <path>)` Proof items; `clarify` fails while an intent has an open point, a missing or empty Coverage bullet (nine: who, trigger, main path, branches, business rules, data, security, UI states, limits), a wrong `Flow:` line, or a flow that fails validation or whose `.flow.html` is not a fresh render; `converge` lists changed files outside the plan's tasks, tasks left untouched, Proof items without a result, Outcome items no Proof item names `(On)` (intents with Coverage), added linter or type-checker suppressions no task's `- suppress:` bullet approves (CPB-18), and `floor:` notes for added suppressions, skipped/deleted tests or removed assertions, and in a repo with `docs/map/` the map's items as `map:` gaps; `map <repo>` checks a repo's map (exit 2: no `ambysto-graph`, not checked); `converge --checks` also runs each task's `check:` commands once nothing else is missing (the one-prompt loop's judge) |
| `hooks/1prompt/agent-guard.py`, `hooks/1prompt/autonomous-settings.json`, `hooks/1prompt/pin.json` | `~/.claude/hooks/1prompt/` | The hooks the builder and the reviewers run: a builder edits only inside its contract, the reviewers cannot change a tree. Copied from `0xdchu/1prompt` at the commit `pin.json` names; never edited here |
| `hooks/owner-token-guard/owner-token-guard.py` | `~/.claude/hooks/owner-token-guard/` | A PreToolUse hook for every session: denies a command that would take the owner's GitHub token or switch an account |
| `hooks/saveit/saveit-hook.py` | `~/.claude/hooks/saveit/`, registered with `--settings` | Save-it hooks for every session: at SessionStart the `ambysto-saveit resume` brief when the repo root has a `HANDOFF.md`; at PreCompact `ambysto-saveit tail --write` into an existing, git-ignored `HANDOFF.md`. Never blocks a session |
| `tools/plane.py` | run from the repo | Plane tickets over REST (`projects`, `show`, `create`, `state`, `comment`, `link`); the key is read at run time, sent only over https and never printed |
| `tools/progress-diagram.py` | run from the repo | Draws a repo with `ambysto-graph` into its git folder: architecture, what the branch changed and, with `--plan`, the plan's tasks and proof items with their state |
| `hooks/graph/graph-hook.py` | `~/.claude/hooks/graph/`, registered with `--settings` | The session graph: when a session ends in a git work tree, refreshes `<git dir>/progress-diagram/overview.md` and `architecture.html` with `ambysto-graph` in the background (once, skipped when nothing changed, a failing tool keeps the old graph); when the next session starts, names them with the commit they were drawn at |
| `tools/loop.py`, `hooks/loop/loop-stop.py` | `loop.py` runs from the repo; `loop-stop.py` to `~/.claude/hooks/loop/`, registered with `--settings` | The one-prompt run: `loop.py start <plan>` opens a run for this session, `pass`/`fail` record review verdicts (the second FAIL of a task ends it), `ask`/`stop`/`resume`/`status`. The Stop hook keeps the session going until `sdlc-check.py converge --checks` finds nothing left, the tasks' checks pass and no proof is a FAIL; a SubagentStop hook records each reviewer's verdict for the task its prompt names (`loop task: T<n>`), which `pass` and done need; three failing check rounds or the time limit (`start --hours`, default 12) close the run, and a close that needs the owner is commented on the plan's Plane ticket; it never traps a session on an error, never reads a judge crash as done, and closes after 3 stops with no change or 40 stops held |
| `hooks/loop/loop-wake.py` | `~/.claude/hooks/loop/`; its timer with `python3 ~/.claude/hooks/loop/loop-wake.py install` | Wakes a one-prompt run whose session died (crash, quota, closed window): every 10 min a run quiet for 30 min is forked headless with `claude -p --resume … --fork-session` under 1prompt's boundary settings, in the mode the Stop hook recorded; at most 4 wakes per run, $20 reserved per wake and $50 a day, each wake and cap commented on the plan's Plane ticket; `tick --dry-run` shows what it would do; `loop-wake.py pause` creates `~/.claude/1prompt-runs/.paused` and every tick then wakes and closes nothing until `resume`; a woken session runs inside `bwrap` (every file read-only except its work tree, the repo's shared git folder, `~/.claude`, `~/.claude.json` and `~/.cache`; an empty `/tmp`; its own processes), proved at each wake or no wake (it limits writes and processes, not the network, credentials or `~/.claude`; `LOOP_WAKE_SANDBOX=off` turns it off and every wake line says so; `loop-wake.py sandbox-probe` shows it for real); when the day's spend reaches 80 % of the cap it says so once (tick output, and the first line of the next ticket comment) |
| `maint/switch-test/switch-test.py`, `maint/switch-test/` | run from the repo | The model switch kit: recorded review cases, the blind runner, the runs and results, and the release-day checklist |
| `hooks/edit-lint/edit-lint.py` | `~/.claude/hooks/edit-lint/`, registered with `--settings` | Per-edit lint: after each file edit, runs the commands of the repo's `.claude/lint.json` on that file and gives failures to the agent (never blocks). A lint file runs only once the owner approved its exact content in their own terminal: `python3 ~/.claude/hooks/edit-lint/edit-lint.py approve <repo>`. Format: `{"lint": [{"glob": "*.py", "command": "ruff check --quiet"}]}`; the edited path is the command's last argument |
| `hooks/gates/session-gates.py` | `~/.claude/hooks/gates/`, registered with `--settings` | Session gates for rules that slipped as text: refuses a branch name a repo's `.claude/branch-name.json` does not allow and a push to a branch it lists in `no_push`, refuses an edit or a changing git command in a tree a still-running subagent has read, and names a shared-memory lesson once when a command matches it |
| `tools/canary-check.py` | run from the repo | After a deploy: `canary-check.py <url> --expect-text <text>` tries the address up to 10 times and exits 0 when it answers 200-299 with the text, 1 when it does not (stop, tell the owner, roll back with the repo's own command), 2 on bad arguments; it never prints the page or rolls back |
| `tools/df-compare.py` | run from the repo | `--lead-time` reads the newest 100 merged PRs through `gh` (read only) and prints the median and 90th percentile hours from first commit to merge (counts and hours only); the report also carries the reviewer roles' share of spend; `--ready` exits 0 only when the last 200 eligible PRs have a revert share of 0.5 % or less (a `Revert` naming the PR); compares work with the chain and without it from the owner log, git history and the cost report: before and after, and chain repos against plain ones (`--json`, `--md`); the 2026-12-03 result is `docs/compare/` |
| `.github/workflows/check.yml` | GitHub Actions | Reruns `maint/check.py` and the installer drift check on every pull request and push |
| `tools/hil-report.py` | run from the repo | Reports the owner time log (`~/.claude/hil/log.jsonl`) |
| `maint/cost-report.py`, `maint/model-prices.json` | run from the repo | What each agent role, ticket, model, day or project costs, from Claude Code's own transcripts in `~/.claude/projects` (`--by role\|ticket\|model\|day\|project`, several for a nested grouping; `--since`, `--until`, `--project`, `--ticket`, `--json`). Each API response counted once; USD from the price table beside it (a model not in the table shows `?`, never a guess); the share with no ticket is always shown. `--self-test` builds its own scratch transcripts |
| `maint/leak-patterns.json` | read by `maint/check.py` | Secret shapes and internal names no tracked file may contain; this repo is public and the only copy (since 2026-11-25) |
| `intent/`, `docs/` | read | The intents and plans behind these files, review records and brand assets |
| `maint/switch-model.py` | run from the repo | Moves one role to another model in one edit |
| `maint/check.py`, `maint/install.py` | run from the repo | The checks and the installer |

## Models

Every model is pinned to a full model ID, never an alias, so an upgrade is always a decision (`rules/global/CLAUDE.md`, "Switching models"). The main session's model and effort live in `~/.claude/settings.json` (`"model": "claude-opus-5-5"`, and `high` effort under `modelSettings`). The installer only reports them; the owner sets them.

## Install

This repo is the only copy (since 2026-11-25): the private internal copy it was synced from is archived, and its rules, agents, hooks, tools, `docs/map/` and intents came in here, with the skills that used to be public-only (`graph`, `static-mockup-visuals`) now required like the others; `mockup` and `userflow` moved to BYFA-skills (`0xdchu/BYFA-skills`) on 2026-11-25. Clone it to `~/work/0xdonniechu/coding-playbook` (the path the global block names) and the guard source `1prompt` beside it, then:

```sh
python3 maint/install.py --global --settings   # agents, skills, hooks, the global block and the session hooks
python3 maint/install.py --check               # exit 0 = the installed copy matches this clone
```

A skill folder in `~/.claude/skills` that is a symlink into another repo is skipped, never written through.

Platforms: Linux and macOS. `python3 maint/check.py` passes on Linux (Python 3.9 and 3.14) and on macOS with Xcode's `python3` (owner's Mac, 2026-11-30). The wake timer (`hooks/loop/loop-wake.py`) is a systemd user timer, so on macOS it does not run: `install` refuses and nothing wakes a dead run. `owner-token-guard` covers the Linux keyring and the macOS Keychain (its `security` commands and folder; tested by its self-test, not on a Mac). Windows is not supported for the hooks and `maint/check.py` (they fail on `fcntl`, `~/.claude` and `$HOME` paths, symlinks). The skills are plain Python and ran everywhere tried: `python3 skills/graph/scripts/graph.py --self-test` passes on Linux, macOS and Windows 11 (2026-11-30).

## Use

```sh
python3 maint/check.py                 # exit 0 = PASS
python3 maint/install.py               # copy agents and skills into ~/.claude (a differing file is backed up first)
python3 maint/install.py --global      # also put rules/global/CLAUDE.md into ~/.claude/CLAUDE.md, between markers
python3 maint/install.py --settings    # also merge rules/global/settings-defaults.json and register the session hooks in settings.json
python3 maint/install.py --check       # change nothing; exit 1 if the installed copy differs
```

The builder's task contract is enforced by `agent-guard`: an edit outside it is refused and a change outside it by any means locks the run. The main session also checks the diff with `sdlc-check.py converge` and reruns the contract's checks before review.

## Sources

`teardown`, `sdlc`, `agent-team`, `create-skill`, `secrets` and `whats-next` started from skills by Son Piaz (MIT, (c) 2026 Son Piaz; licence in `skills/LICENSE-adapted-skills`), then changed from real use.
