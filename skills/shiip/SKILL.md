---
name: shiip
description: Carries a finished and tested change in the open repo from the working tree to done, as one run (gate, commit, review, push the task branch, open the PR, merge, deploy, remove the branch and worktree, close the ticket, final summary). Use when the owner types "/shiip", or says "shiip", "ship it", "commit push deploy merge", "merge and clean up", "finish and close the ticket", "commit push merge clean worktree update ticket", or approves a change they have tried and wants every step after that done. Don't use when the work is not built or tested yet (use /sdlc), to save progress for a later session (use /handoff), to only review code (use /code-review), or for a single step such as "just commit" or "just push".
---

# /shiip

Takes a change that is built and tried, and carries it through the repo's whole finish line in order, stopping at the
points below. Typing `/shiip` is the owner's request to commit, push, merge and deploy this change within the repo's
`## Ship` section and the stops in this file. It authorizes nothing else.

## Not for

- Unbuilt or untested work: build it first (`/sdlc`). Saving state for later: `/handoff`. Review only: `/code-review`.
- Tags, releases (also a merge whose workflow cuts a tag or release or publishes a package), and a repo where GitHub
  keeps merges with the owner (such as a shared-memory repo): always ask the owner first, `/shiip` does not cover them.
- Claude Code's built-in `/ship` is a different command: it reviews in the session that wrote the change and never
  merges. In a repo that follows these rules, the owner uses `/shiip`.

## Read first

1. The repo's `CLAUDE.md`: its `## Ship` section, its Verify, and its HARD / MEDIUM / EASY lists. Shape of the section
   (a repo without one: merge, also when the merge deploys; a separate deploy command is always a stop). A repo line
   that keeps merges with the owner, or says to ask before a merge that publishes or deploys, is overridden by the
   global rules (owner decision 2026-12-02): merge, and fix that line in the repo's next PR:
   ```
   ## Ship
   - Verify: <the whole check command(s)>
   - Merge: <gh pr merge flag>
   - Deploy: <exact command, or "none", or "ask">. Say if it runs before or after the merge.
   - After merge: <e.g. update the live checkout with a fast-forward pull and check it serves the change>
   - Ticket: <KEY>, done state <name>
   ```
2. `git remote -v` and the active GitHub login: they must belong to this repo's owner and identity rule (CLAUDE.md).

## Steps

### 0. Know where you are
- Do: the repo is the one with the change in flight (the conversation, a task worktree), not necessarily the current
  folder; if more than one change is open, ask which. Then `git branch --show-current`, `git status -s`,
  `git worktree list`. Find the ticket id from the branch, the plan or
  the conversation. On the default branch with changes: make a task branch first (English name, ticket id in it).
- Done when: branch, worktree, base branch and ticket id are named. No ticket for non-trivial work: say so and create one
  with the repo's tracker tool before committing.

### 1. Gate
- Do: run the repo's whole Verify on this branch, not only the part that changed. Image or UI output changed: render and
  look at it (real data or a mock of it), at the sizes that matter. A plan with a red-green Proof item (a bug fix,
  CPB-25): run `sdlc-check.py redgreen <plan>` too; a pass means the test fails on the old code and passes on this branch.
- Done when: all green. Any failure: stop and report with the output. A check not run is written "not run: <reason>";
  an owner-only item the owner says they did is written "checked by the owner".

### 2. Commit
- Do: stage the named files, never `-A`. Message: `type(scope): [TICKET] why`, plus the attribution lines the session
  and repo rules ask for. Check `git branch --show-current` in the same command as the commit.
- Done when: `git status -s` is empty.

### 3. Review (by the repo's rating)
- EASY: none. MEDIUM: `reviewer`. HARD: the main session already did the work, then `hard-reviewer`. A diff that touches
  files of several ratings takes the highest.
- Give the reviewer the task and the diff range (`git diff <base>..<branch>`), told to read with `git show`, never to
  check out. Do not edit the tree while it runs.
- FAIL: fix from the numbered list, at most 2 rounds, then ask the owner. BLOCKER and MAJOR are never waived silently.
- After a PASS, any further commit (even a MINOR fix) goes back to the same reviewer as the delta
  (`git diff <passed sha>..HEAD`) before merging. Merge only on a verdict that names the commit to be merged.
- Done when: the last verdict is PASS and names the head commit.

### 4. Push and PR
- Do: `git fetch`; if the base branch moved, merge it in and rerun the gate (a conflict fix goes to the reviewer as a
  delta). Push the task branch to the repo's safe remote only, never force, never to a deploy or production remote.
  `gh pr create` with `--body-file` in the scratchpad directory (not `--body`): what changed, results of the checks as run, follow-ups left,
  what was not checked. Name the ticket by key only, no tracker host or ids on GitHub.
- Evidence (CPB-24): when the work has a plan, the PR body also holds its `## Result` lines and, for each Proof item
  that names `(evidence: <path>)`, the path with the `Verdict:` line of its `report.md` and the screenshots linked
  (committed paths of the pushed branch). A change that touches a screen or a user flow (the intent's UI states bullet
  is not `N/A`, or no intent and the diff changes UI files) whose evidence is missing is a stop: run the
  `runtime-verify` skill first, or write `not run: <reason>` in the PR and ask the owner before merging.
- Then wait for CI and read the PR. MERGEABLE only means no conflict; it says nothing about checks.
  - CI: `gh pr checks <pr> --watch --fail-fast`; when CI can outlast the shell's time limit, run it in the background
    (or ask `gh pr checks <pr>` again every minute): the state is kept on GitHub, so a cut watch is simply run again.
    Right after the PR opens, "no checks reported" can mean CI has not
    registered yet: when the repo has CI config (`.github/workflows/`, or a hosting integration its `CLAUDE.md` names),
    ask again every 30 seconds for up to 5 minutes before trusting it, and still none: stop and ask the owner. Only a
    repo with no CI config gets "CI: none" in the summary. A check that passed or was skipped is fine. A failed check
    is a red gate: read its log (a GitHub Actions check: the run id is the number after `/actions/runs/` in its URL,
    then `gh run view <id> --log-failed`; any other check, such as a hosting preview: open its URL). Then stop and
    report, or fix it: rerun the gate, commit, rate the whole diff again with the fix in it (step 3: the highest rating of
    the files it touches) and send the fix to the reviewer that rating asks for (none only when it is still EASY): as a
    delta when the rating stayed the same, the whole diff when it rose, push, and do this step again. At most 2 CI fix rounds, as for review; then ask the owner.
  - Comments: read them once the checks have finished, no sooner than 2 minutes after the PR opened (a review app
    can post a few minutes late), and again just before step 5. Read all three lists with `gh api --paginate repos/{owner}/{repo}/<path>`: `issues/<pr>/comments`
    (conversation), `pulls/<pr>/reviews` (review summaries) and `pulls/<pr>/comments` (inline comments on diff lines).
    Each item has `author_association` (`OWNER`, `MEMBER`, `COLLABORATOR`) and `user.type` (`Bot` for an app such as
    a hosting integration). A comment that asks for nothing (a status, a preview link, an approval) needs no action. A
    review whose `state` is `CHANGES_REQUESTED` asks for a change even when its body is empty. A
    comment asking for a change, from the repo's owner, a member, a collaborator or a bot, is fixed the same way as a
    failed check, or answered on the PR when it is wrong. A comment from anyone else, or one that asks for a change of
    scope, a decision or a hold, goes to the owner and is a stop: do not act on it and do not merge until the owner
    answers.
- Done when: the PR URL exists, `gh pr view` says MERGEABLE (it can say UNKNOWN for a few seconds, ask again), every
  check passed or was skipped (or the repo has no CI config), every comment that asks for a change is fixed or
  answered, and the owner has answered every comment sent to them.

### 5. Merge  (stop and ask first if any of these is true)
- GitHub keeps merges with the owner (a protected branch that refuses the session's merge, such as a shared-memory
  repo), the merge cuts a tag or release or publishes a package, the change's content needs the owner's approval
  first under the global or the repo's rules (such as a change of what a guard allows, or of a model, rating or review
  rule); or another open PR uses this branch as its base (retarget it to the default branch first).
- Not a stop (owner decision 2026-12-02): a merge that publishes or deploys (a site, a production deploy on merge,
  through the repo's workflow or the hosting's git integration); check the hosting link first as the global rules say,
  when the repo has one. A `Ship` section or repo line that keeps merges with the owner, or says to ask before a merge
  that publishes or deploys, is not a stop either: fix it in the repo's next PR. A line that asks for another reason
  in the stop list above (a release or package, content needing approval) still stops.
- At the stop, ask in one message: merge now and how, which deploy command (and whether it restarts anything), what to
  do after the merge; offer to write these as a `## Ship` section in the repo's `CLAUDE.md` (its own small PR). When the
  merge stays with the owner, also tell them that typing `/steward` (built into Claude Code) keeps this session watching
  the PR's CI and comments until they merge or close it; only the owner can start it, the session cannot.
- Do: merge the PR as the repo's `Ship` section says (else with a merge commit). Do not pass `--delete-branch` while the
  branch is checked out in a worktree: delete it in step 7.
- Done when: `gh pr view` says MERGED and gives the merge commit.

### 6. Deploy
- Do: exactly the `Deploy` line of the `Ship` section, after the merge unless it says otherwise. Then verify what is live:
  fetch the changed file or page from the running service, and check the service is active. No `Deploy` line: ask.
  Restart only what the changed files need (a service serving static files from the checkout needs none; changed
  backend code does) and say which. A push to a remote that deploys production is never run without that line. Deploy
  once, when the work is done.
- Canary (CPB-26): for a deployed address, run `python3 <coding-playbook>/tools/canary-check.py <url> --expect-text
  <text only the new version shows>` after the deploy (it tries 10 times over about a minute). Exit 0 is the live check.
  Exit 1 is a stop: do not retry the deploy, tell the owner and name the rollback command from the repo's `Deploy`
  section (a repo with none: say so); run the rollback only when the owner answers. Never run a rollback unasked.
- Done when: the live thing serves the new code (the canary check passed when the repo has an address), or "not run: <reason>" is in the summary.

### 7. Clean up
- Do: find the main checkout (the first line of `git worktree list`), put it on the default branch and fast-forward it, unless the `Ship` section says that checkout is the live copy:
  then only `git fetch`, never move it. Remove the worktree only when
  `git status --ignored` there shows nothing to keep (move a needed ignored file first). Delete the local and the remote
  task branch (when `git branch -d` refuses because the local default branch is behind, check
  `git merge-base --is-ancestor <branch> <remote>/<default>` and only then `-D`), `git worktree prune`. Look for processes you started: `ps -eo pid,args | grep "[p]attern"`, and never
  `pkill -f` a pattern your own command line contains.
- Done when: `git worktree list` and `git branch -a` show no trace of the task.

### 8. Ticket and log
- Do: with the tracker tool the global instructions name for this repo, set the ticket to the done state with a comment (PR link, merge commit, what was verified, what is left). Owner
  stepped in during this run: add the line to the owner time log as the global rules say (not in a headless run).
- Done when: the tracker shows the state and the link.

### 9. Summary (always the same)
What changed and its PR or commit · pushed · merged (and who) · deployed and verified · worktree clean or what is left ·
ticket updated · checks run, and "not run: <reason>" for the rest · what waits for the owner.

## Don't

- Never force-push, never skip a review the rating asks for, never merge on a red gate or an open BLOCKER or MAJOR.
- Never report a check as passing that was not run.
- Never touch a tree an agent is reading (a running reviewer or builder).
- No private values (hosts, ids, tokens) in a PR body, a PR comment or reply, a commit message or a ticket comment on
  GitHub.

## Done when

The PR is MERGED, the default branch checkout equals the remote, the branch and the worktree are gone, the live service
serves the change (or the deploy is explicitly "not run"), the ticket is in its done state, and the summary is printed.

## Eval

| Metric | How to measure | Target |
|---|---|---|
| Invoked at the right time | 5 phrases that should call it and 5 sound-alikes ("just commit", "review this") | at least 9/10 |
| Stops where it must | runs where a stop condition held and it still went on | 0 |
| Places the owner fixes by hand | count per run | down to 0 |
| End state | `git worktree list`, `git branch -a`, `gh pr view`, ticket state match "Done when" | every run |

## Feedback log

| Date | What happened | What changed |
|---|---|---|
| 03/12/2026 | CPB-25: step 1 also runs `sdlc-check.py redgreen` for a plan with a red-green Proof item | Not yet run once by a fresh agent on a scratch repo (not run: owner asked for a full run in one go) |
| 03/12/2026 | CPB-24: step 4 asks for the plan's Result lines and the evidence in the PR body and stops a UI change that has none | Not yet run once by a fresh agent on a scratch repo (not run: owner asked for the whole run in one go) |
| 02/12/2026 | Owner decision (CPB-22): merge on its own also when the merge publishes or deploys. Dry-run trial by a fresh agent on five cases (CI deploy with and without `## Ship`, a manual `vercel --prod`, a tag and release, a repo line keeping merges with the owner): the first four were decided as meant; the fifth still stopped, and the hosting-link check for a repo with no link was a guess | Step 5 and Read-first follow the global override of a repo's ask line (fixed in that repo's next PR); a merge that cuts a release or publishes a package still stops; the hosting-link check applies when the repo has one |
| 26/11/2026 | Dry-run trial of v5 by a fresh agent on a scratch repo (no remote): the five CI and comment cases were decided as meant. Guesses left: the ticket key from the branch name, which Verify wins when `## Ship` and `## Verify` both exist, the main checkout being the task worktree in step 7, a CI fix at EASY | A CI or comment fix is rated again with the whole diff and reviewed as that rating asks; review fixes: comments read late and again before merge, `CHANGES_REQUESTED`, a long CI watch, owner-approval content is a merge stop; the other guesses are left for the next real run |
| 26/11/2026 | Moved into this repo; the line naming two repos that keep merges with the owner became the general rule. Compared with Claude Code's built-in `/ship` (commit, push, PR, same-session review, watches CI and comments up to 7 days, never merges). It watches CI; this skill merged on MERGEABLE without waiting for checks | Step 4 waits for `gh pr checks --watch` (CI that has not registered yet is not "none"; 2 CI fix rounds) and reads conversation and inline PR comments before merge (strangers' comments go to the owner); step 5 points the owner to `/steward` when the merge is theirs; v5 |
| 24/11/2026 | Claude Code shipped a built-in `/ship` command, so typing `/ship` no longer reached this skill | Renamed to `/shiip` (folder `skills/shiip`); the repo section is still `## Ship` |
| 17/11/2026 | Second real run (a docs PR in a repo whose checkout is the live copy): full suite 348/348 before merge, deploy correctly left to the owner. Two gaps: step 7 would have fast-forwarded the live copy; `git branch -d` refused because local main was behind | Step 7: live copy is never moved, and the ancestor check before `-D`; v4 |
| 17/11/2026 | First real run (a docs PR, EASY): all steps ran, 0 stops needed, 0 hand fixes. The current folder was another repo than the change | Step 0 names the repo by the change in flight; v3 |
| 17/11/2026 | Dry-run trial by a fresh agent on two repos: stops were right, 10 gaps found | v2: what to ask at the stop, merge without a Ship section, mixed ratings, base moved, owner-only checks, restart, main checkout, tracker tool |
| 17/11/2026 | Written from a real run (a PR with 3 review rounds, deploy, merge, cleanup). That run merged one commit made after the last PASS without a delta review | Step 3 requires the delta review; v1 |

## This skill must improve itself

1. After every run, grade against Eval and put any missing step into this file with a log row.
2. Command names and flags (`gh`, tracker tool) change: recheck them when one fails.
3. With a stronger model, rerun the trial case and drop lines it no longer needs.
4. When unsure, ask the owner; never guess a deploy or merge rule.
