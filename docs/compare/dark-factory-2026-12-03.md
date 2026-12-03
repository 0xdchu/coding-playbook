# Work before and after the loop and gates, and against the target

Date: 2026-12-03. Ticket CPB-24. Numbers: `docs/compare/dark-factory-2026-12-03.json`, recomputed by `python3 tools/df-compare.py --json` (the first table is `--md`). Confidence: medium for throughput and owner effort, low for cost and quality. This is observation, not an experiment.

## The target
Two figures, at two levels, both from Lauren Tan on running Grok Bot with AI coding agents:
- **One person: about 3000 PRs a month.** Source: her own post on X before the talk, as told by the owner on 2026-12-03; we have not read the post, so how she counts a PR and over what period is not checked.
- **The whole team: 11,000 PRs in a month, 227 people with at least one PR in October, about 0.5 % reverted** ("steady at about half a percent"). Source: the talk (https://youtu.be/O_zcc6Xl12g, audio transcribed 2026-12-03, about 13:30). Whether the 0.5 % holds for her own 3000 is not stated.

She also says about 70 % of her daily tokens go to verification (a figure she attributes to another engineer and says matches her own use), and that agents fuzz the whole app after each build and open and merge their own fix PRs.

The team total is not divided by the number of contributors: she says a lot of the 227 are casual or drive-by contributors, so an average says nothing about one person. At the one-person level our merged PRs (about 780 a month in the after period, one owner across 45 repos) are about 3.8 times below 3000. Her PR size and repos are unknown, so the ratio is a bound on volume, not on work.

## What was compared
- **Before**: 2026-10-16 to 2026-11-09 (25 days, 21 with owner activity). **After**: 2026-11-12 to 2026-12-02 (21 days, 21 active). 2026-11-10 and 2026-11-11 are the switch: the one-prompt loop, the session gates, the cost report and merge on reviewer PASS. The "before" period is not free of the chain: the reviewer and builder roles date from 2026-10-16 and 90 of 186 dated intents are from on or before 2026-11-09. So this compares the work **before and after the loop and gates**, not with and without any chain.
- **Across repos, after period**: 9 repos with 5 or more intents against 4 repos with at most 1 intent (docs, skills and notes repos), each with 10 or more commits.
- **Sources**: owner time log (`~/.claude/hil/log.jsonl`), git history of 45 local repos of the owner's accounts (one repo's clone counted once; a commit with the same author date and subject in two repos counted once; merged PR = commit subject ending `(#N)` or `Merge pull request #N`; rework = subject with fix or revert; revert = subject starting `Revert`), `maint/cost-report.py` over Claude Code transcripts (they start 2026-11-02, so "before" has cost for 8 of its 21 active days). Repo names are not in the JSON: it holds counts only.

## Results

| Metric | Before | After | Source |
|---|---|---|---|
| Merged PRs per 30 days (all repos) | 457 | 783 | git: 381 and 548 PRs |
| Merged PRs per active repo-day | 2.51 | 3.34 | git |
| Revert rate (commits starting `Revert` per merged PR) | 0.52 % | 0.55 % | git: 2 and 3 reverts |
| Rework share (fix or revert commits) | 13 % | 14 % | git subjects |
| Owner messages per active day | 56.0 | 62.5 | owner log |
| Owner minutes per active day (estimated) | 162 | 234 | owner log |
| Owner minutes per merged PR (estimated; messages of scanned repos only) | 4.2 | 5.5 | owner log, git |
| Owner messages per merged PR (projects that are scanned repos only) | 1.28 | 1.42 | owner log, git |
| Messages that are setup, incident, unblock or status | 18 % | 11 % | owner log |
| Cost, USD per day with data | 66 (8 days) | 134 (21 days) | transcripts |
| Reviewer roles' share of spend (USD), lower bound on verification | blank (a role on an unpriced model) | 31.2 % | transcripts, `maint/cost-report.py --by role` |
| Reviewer roles' share of output tokens | 14.3 % | 25.7 % | same |
| Lead time, first commit authored to merge (newest 100 merged PRs, one point in time) | n/a | median 0.05 h, 90th percentile 1.59 h | GitHub through `gh`, read only; 100 of 100 read, 1 repo skipped |

| After period | Repos | Commits | PRs | PRs per active repo-day | Rework share | Revert rate | Owner messages per PR |
|---|---|---|---|---|---|---|---|
| 5 or more intents | 9 | 1049 | 339 | 5.22 | 13 % | 0.59 % | 1.9 |
| 1 intent or fewer | 4 | 179 | 65 | 2.17 | 13 % | 0 % | 0.8 |

## What it says
1. **Speed: up about a third.** Merged PRs per active repo-day 2.51 to 3.34, and 457 to 783 a month. Repos with many intents merge about 2.5 times as many PRs per active day as notes and docs repos; that gap is mostly what the repos are.
2. **The owner's effort per PR did not fall; it rose a little.** In scanned repos, messages per merged PR 1.28 to 1.42 (+11 %) and estimated minutes per merged PR 4.2 to 5.5 (+31 %), with the caution that minutes come from message gaps. The owner's whole day got longer (162 to 234 minutes) because there is more work in it. What did fall: messages that are setup, incidents or "where are we" (18 % to 11 %), and merge messages (200 to 175 although there were more PRs).
3. **Reverts: none found within 7 days; fix-ups on the same files rose.** By commit subject alone the revert rate is about the target's 0.5 % (0.52 % before, 0.55 % after, on 2 and 3 commits: too few to say more). Counted by name (CPB-25), no eligible PR (merged 7 or more days ago) of either period was reverted within 7 days, and the last 200 eligible PRs show 0 reverted against the 0.5 % line; one after-period PR, merged on 2026-11-27, was reverted minutes later but is not eligible yet, so it is not in the share (1 of 548). Over those 200 PRs a fix or revert on the same files followed 55.5 % (noisy). A narrower fix-forward count (CPB-29: a later PR whose title starts with fix or revert and that changes a code file the PR changed within 7 days; documents and the PR's own review commits do not count) found 5.0 % of the 381 eligible before-period PRs (19) and 14.3 % of the 433 eligible after-period PRs (62), 7.5 % of the last 200 (15); it is shown beside the revert gate, not part of it. So by this count more PRs were followed by a fix in the after period, not fewer; it does not say the fixes were for defects the factory introduced. It does not see a fix without a PR number, a fix whose title does not start with the word, or a fix to a document. CPB-30 splits that rise: one repo holds 56.5 % of the after-period fix-forwards (47.4 % of the before period's); why it has so many was not checked. Without that repo the share goes from 2.8 % before to 6.9 % after, so a rise remains: 4.1 of the 9.3 points of the headline (44 %). CPB-31 counts each fix once: the count above credits one fix PR to every earlier PR that changed the same code file within 7 days, so a file many PRs change (and a run of PRs with one fix at the end) inflates it. The first count (the generous bound) credits each fix PR to every earlier PR that changed the same code file. Attributing each fix PR to the nearest earlier PR only gives 2.1 % of the 381 before-period PRs (8) and 4.4 % of the 433 after-period PRs (19), 3.5 % of the last 200 (7). By that count the share still doubled (2.1 % to 4.4 %, 2.3 points), at about a third of the size the wide count showed (14.3 %); it is shown, not gated. The nearest count has its own limits: the credited PR is the nearest earlier one that shares a code file, not necessarily the one that broke it, and a fix to a PR older than 7 days, a fix without a PR number, a title not starting with the word and a fix to a document are not seen. The fixes are fast: 94.7 % came within 24 hours before and 80.7 % after (median 1.83 h and 4.3 h), spread over 4 and 7 repos. Counts only; no repo is named. The wide count below is what remains of the old heuristic. The heuristic that counts any fix or revert commit on the same files within 7 days went from 33 % to 51 %: it is noisy (any fix on a busy file counts), but it gives no support for "fewer defects". The share of commits that are fixes or reverts is 13 % to 14 % and did not fall.
4. **Volume: about 3.8 times below one person's 3000 a month.** 783 a month is one owner across many repos; the 11,000 is a 227-person team and is not comparable. Nothing here shows why the gap exists (PR size, repo kind and how PRs are counted are unknown); what the talk describes and we lack is below.
5. **Cost: up, and not comparable.** The before figure rests on 8 days.

## Two measures added in CPB-28
- **Verification share: 31 % of spend and 26 % of output tokens go to the reviewer roles** in the after period (14 % of output tokens before; the USD share before is blank because a role ran on a model with no price). It is a lower bound: the main session also verifies (it reruns checks and reads results), and the talk's figure (about 70 % of tokens, attributed to another engineer) counts verification work of every kind, so the two are not comparable. What it does show: review is a large, growing part of our spend, not a rounding error.
- **Lead time: the newest 100 merged PRs took a median 0.05 hours (about 3 minutes) and a 90th percentile of 1.59 hours from the authored date of their first commit to the merge.** The figure says our PRs merge quickly after their first commit, not that the work takes three minutes (a PR with one commit has its first commit minutes before the merge; how many have one was counted by hand once and is not part of the tool's output), and it does not measure PR size. It is one point in time (taken 2026-12-03), no earlier period is measured, so it cannot show a change; and a force-push that rewrites commits with a new author date (`--reset-author`, `--ignore-date`) would shorten it; an ordinary rebase or amend keeps the authored date.

## What the talk does that this playbook lacked, and where it stands after CPB-24
| Talk | Playbook |
|---|---|
| About 70 % of tokens go to verification | Partly (CPB-28): the reviewer roles take 31 % of spend, a lower bound; verification by the main session is not separated |
| Agent runs the app through DevTools and reviews by video, screenshots and state charts | `runtime-verify` and the `evidence:` rule added here (screenshots, logs, verdict); no video, no state chart, no feature map |
| A repeated mistake becomes a lint rule with a fix message | Suppression gate and edit-lint exist; no step that turns a reviewer FAIL into a rule |
| Fuzzing agents on every build open and merge fix PRs | None |
| Formal verification, property-based UI tests | None |
| Architecture that forbids bad APIs and wrong imports | Per-repo rules only; no boundary linter |
| Required independent checks | `.github/workflows/check.yml` added here; branch protection not turned on |

## Limits
- Not a controlled trial. The periods differ in what was built and in the tools around the chain (models, hooks and skills changed in the same weeks); the project groups differ in kind.
- Owner minutes are estimated from message gaps of 20 minutes or less; thinking and work away from the keyboard are not seen.
- A PR is counted from a commit subject and a squash counts as one PR whatever its size; PR size is not normalised, so PRs a month is not comparable across teams. Rework is per commit, not per merged change.
- Owner messages and minutes per merged PR use only messages tagged with a scanned repo's name (776 of 1312 after-period messages); the rest belong to projects that are not repos here. Minutes are summed over gaps inside that subset only.
- Cost covers part of the before period.
- Not measured: lines changed; lead time before the first commit (the intent or the ticket); lead time in the before period. Defects after a merge are measured only by the two follow-up checks above (CPB-25): a revert that names the PR, and a fix or revert on the same files, both within 7 days.
