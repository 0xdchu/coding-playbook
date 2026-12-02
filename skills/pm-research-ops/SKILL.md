---
name: pm-research-ops
description: "Run the mechanics of a research batch: track who was interviewed against the sample plan, code each transcript or note into tagged, quoted evidence (behavior vs opinion, forces, jobs, objections), keep an evidence log with provenance, check saturation, and protect private data. Use when saying 'code these interviews', 'tag the transcripts', 'evidence log', 'how many interviews do we still need', 'research tracker', or when several interview notes must become comparable evidence. Do not use for writing the interview guide or deciding if a problem is real (use pm-discovery; it takes this skill's coded log as input) or for filing a single note (use pm-memory)."
---

# /pm-research-ops — Sample, Code, Log, Saturate

_Turns a pile of notes into evidence that can be counted and cited. Synthesis and the go/no-go on the problem stay in `/pm-discovery`._

## Pre-Read & Mode Check
1. Read `INDEX.md`, the relevant `hypotheses/*.md`, and the sample plan if one exists. List existing notes under `ingestion/interviews/` and `source/interviews/`.
2. If auditing an existing evidence log, jump to `## Grade Existing Work`. Otherwise run Step 1.

## Step 1: Set the Batch (≤3 questions, or label assumptions `[I]`)
1. **Question:** What must this batch settle (a hypothesis id)? Every code below ties back to it.
2. **Sample plan:** Who counts (segment, trigger, recency) and how many per segment before judging? Write it down; recruit to the plan, not to convenience.
3. **Data handling:** Where do raw recordings, names, and contact details live? Anything identifying goes only in `private/` (gitignored); shared notes use a participant id (`P01`).

## Step 2: Track the Sample
Keep one table, updated as notes arrive:

| Id | Segment | Date | Source file | Coded? | Behavior quotes | Notes (bias, gaps) |
|---|---|---|---|---|---|---|

Flag skews at once: all from one channel, all friends, all in the same week, all already customers.

## Step 3: Code Each Note
Load [references/coding-scheme.md](references/coding-scheme.md). Per note:
1. Pull **verbatim quotes** with a line or timestamp reference; never paraphrase into a quote.
2. Tag each quote **Behavior** (what they did, with when and how often) or **Opinion/Intent** (what they say they would do). Behavior outranks opinion.
3. Add one theme tag from the batch's code list (Push, Pull, Anxiety, Habit, job, workaround, objection, price signal). Add new tags only when two notes need them; merge near-duplicates.
4. Mark each logged line `[Observation]` (the quote) or `[Interpretation]` (your reading), as `ingestion/README.md` requires, and record the tag with the provenance marker CLAUDE.md requires, for example `[ingestion/interviews/<file>](../../ingestion/interviews/<file>)` (the log sits two folders deep, so the link starts with `../../`).

## Step 4: Evidence Log and Saturation
1. Count per theme: notes mentioning it, behavior quotes, opinion quotes, and counter-examples. **Keep dissent** as its own row.
2. **Saturation:** after each new note, did it add a new theme or only repeat? Two notes in a row with no new theme in a segment = saturated for that segment; say so, do not claim saturation across segments.
3. Hand the coded log to `/pm-discovery` for Forces synthesis and the validation gate; update `hypotheses/*.md` evidence bullets via `/pm-memory`.

## Hard Guardrails
- **NEVER** invent or merge quotes, and never attribute an opinion as behavior.
- **NEVER** put names, emails, recordings, or raw exports in shared files; they live in `private/`.
- **NEVER** declare a hypothesis proven from the count alone; counts feed discovery's gate.
- **ALWAYS** list the sample's skew and the segments with too few notes.

## Deliverable Schema (Do Not Reorder)

```markdown
## Research Log: <hypothesis id / question> (<YYYY-MM-DD>)
### Sample vs plan (table + skew flags)
### Coded evidence (theme → quotes with source links → behavior / opinion)
### Counts and dissent
### Saturation by segment
### Gaps and next interviews
### Hand-off to /pm-discovery
```
Save as `ingestion/interviews/<YYYY-MM-DD>-<slug>-research-log.md`, then `python3 scripts/pm_workspace.py sync-index && python3 scripts/pm_workspace.py validate-brain`.

## Grade Existing Work (`1 / 3 / 5` Rubric)

| Criterion | 1 | 3 | 5 |
|---|---|---|---|
| Sample | Convenience, unlisted | Listed, no plan | Plan, tracker, skew flags |
| Quotes | Paraphrases | Quotes without sources | Verbatim with source and line |
| Behavior vs opinion | Mixed | Sometimes tagged | Every quote tagged, behavior weighted higher |
| Dissent | Dropped | Mentioned | Own rows with counts |
| Privacy | Names in shared files | Partial | Ids only, raw data in `private/` |

Return the table, total `/25`, and **Top 3 Fixes**.
