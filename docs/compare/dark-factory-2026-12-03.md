# Work with the chain and without it: what the owner's own projects show

Date: 2026-12-03. Ticket CPB-24. Numbers: `docs/compare/dark-factory-2026-12-03.json`, recomputed by `python3 tools/df-compare.py --json` (the table below is `--md`). Confidence: medium for throughput and owner effort, low for cost and rework. This is observation, not an experiment.

## What was compared
- **The chain**: intent, plan, `converge`, an independent reviewer, the one-prompt loop and the session gates. Its parts arrived between 2026-10-22 (first autonomous-run intent) and 2026-11-11 (loop, gates, cost report, merge on PASS).
- **Before**: 2026-10-16 to 2026-11-09 (25 days, 21 with owner activity). **After**: 2026-11-12 to 2026-12-02 (21 days, 21 active). 2026-11-10 and 2026-11-11 are left out as the switch.
- **Across projects, in the after period**: repos with 5 or more intents (8 repos, 981 commits) against repos with at most 1 intent (5 repos, 192 commits, among them docs, skills and memory repos). Repos with fewer than 10 commits are left out; a clone of a listed repo counts once.
- **Sources**: owner time log (`~/.claude/hil/log.jsonl`), git history of 46 local repos (commit subjects `(#N)` or `Merge pull request #N` count as a merged PR; subjects with fix or revert count as rework), `maint/cost-report.py` over Claude Code transcripts (they start 2026-11-02, so the before period has cost for 8 of its 21 active days).

## Results

| Metric | Before | After | Source |
|---|---|---|---|
| Merged PRs per active repo-day | 2.41 | 3.32 | git, 350 and 528 PRs |
| Owner messages per active day | 56.0 | 62.5 | owner log, 1176 and 1312 messages |
| Owner messages per merged PR | 3.36 | 2.48 | owner log, git |
| Owner minutes per merged PR (estimated) | 9.7 | 9.3 | owner log: gaps of 20 minutes or less between messages |
| Owner minutes per active day (estimated) | 162 | 234 | owner log |
| Messages that are setup, incident, unblock or status | 18 % | 11 % | owner log |
| "Merge" messages | 200 | 175 | owner log; the owner stopped being the merger on 2026-11-11 |
| Cost, USD per day with data | 67 (8 days) | 134 (21 days) | transcripts |
| Rework share of commits | 13 % | 14 % | git subjects |

| After period | Repos | Commits | PRs | PRs per active repo-day | Rework share | Owner messages per PR |
|---|---|---|---|---|---|---|
| Chain (5 or more intents) | 8 | 981 | 314 | 5.41 | 13 % | 1.4 |
| No chain (1 intent or fewer) | 5 | 192 | 64 | 1.94 | 12 % | 1.0 |

## What it says
1. **Speed: yes.** About 38 % more merged PRs per active repo-day after the chain (2.41 to 3.32), and repos that use it merge about 2.8 times as many per active day as repos that do not (5.41 against 1.94). The second figure is inflated by what the repos are (product code against documents and notes).
2. **Owner workload per unit of work: a little lower, not near zero.** The owner spends about the same minutes per merged PR (9.7 to 9.3), asks fewer questions per PR (3.36 to 2.48) and spends a smaller share of messages on setup, incidents, unblocking and "where are we" (18 % to 11 %). The owner's day got longer (162 to 234 minutes) because there is much more work in it: the chain turned owner time into more output, not into free time.
3. **Cost: up, and not comparable.** USD per day doubled, but the before figure rests on 8 days. Per merged PR the numbers cannot be put side by side until both periods have full cost data.
4. **Quality: no measured gain.** Rework share is 13 % before and 14 % after, and 13 % against 12 % across groups. Nothing here shows fewer defects reaching `main`. The rework measure is crude (commit subjects), so read it as "no big change", not as proof of equal quality.
5. **Chain repos need more of the owner per PR than plain ones (1.4 against 1.0).** Plain repos are mostly notes and docs, where a PR needs less discussion; the comparison does not separate that.

## Limits
- Not a controlled trial: the two periods differ in what was built, in the tools around the chain (models, hooks, skills changed in the same weeks) and in the owner's own habits; the project groups differ in kind.
- "Owner time" is estimated from message gaps: reading, thinking and tests away from the keyboard are not seen.
- A PR counted from a commit subject misses PRs merged with another subject and counts a squash as one PR whatever its size; PR size is not normalised.
- Cost data covers part of the before period; prices follow `maint/model-prices.json`.
- No data on defects found after a merge, on lead time from first commit to merge, or on lines changed.

## What to do with it
The chain bought speed and fewer owner questions per PR, and no measurable quality gain. That points where the dark-factory gaps are:
- Runtime verification and evidence (`skills/runtime-verify`, the `evidence:` rule of `converge`) target the part of "done" that is still the agent's word.
- A CI workflow (`.github/workflows/check.yml`) gives a check the agent's session cannot skip.
- Next measurements to add, so the next report can speak to quality: defects after merge (reverts and hotfixes within 7 days of a merge, matched to the PR), time from first commit to merge from `gh`, and cost per merged PR on full cost data.
