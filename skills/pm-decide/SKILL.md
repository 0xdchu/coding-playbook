---
name: pm-decide
description: "Frame high-stakes product decisions via Eigenquestions, Pre-Mortems with pre-committed kill criteria, append-only Decision Records (decisions/), and conflict audits against past commitments. Use when facing a hard trade-off, writing a decision memo, logging a product decision, checking a proposal for conflicts with past decisions, or saying 'help me decide', 'pre-mortem', 'log decision', or 'query decisions'. Do not use when ranking a 20-item backlog (use pm-prioritize)."
---

# /pm-decide — High-Stakes Trade-Offs, Pre-Mortems & Decision Memory

_Adapted from `menkesu/awesome-pm-skills` (`decide`, MIT) and `ertlgit/pm-skills-lab` (`decision-log` & `decision-query`, MIT)._

Match rigor to reversibility, isolate the single **Eigenquestion** that unlocks downstream choices, pre-commit to observable **Kill Criteria** before launch, and persist every significant commitment in `decisions/YYYY-MM-DD-<slug>.md` so future sessions never re-litigate settled calls blindly.

## Pre-Read & Mode Check
1. Read `INDEX.md`, `decisions/INDEX.md`, and `knowledge/strategy.md`.
2. If auditing an existing memo/log, jump to `## Grade Existing Work`. Otherwise run Step 1.

## Step 1: Classify Rigor & Route the Play

| User Intent / Situation | Play | Rigor Budget |
|---|---|---|
| Choosing between 2+ strategic/product paths | **Play A: Eigenquestion + Pre-Mortem Memo** | **Low** (reversible UX): decide now. **Med/High** (pricing, positioning, core surface): full memo + kill criteria. |
| Recording a decision from chat/notes into `decisions/` | **Play B: Append-Only Decision Log** | Check significance gate -> write `decisions/YYYY-MM-DD-<slug>.md` + `sync-index`. |
| Checking a draft PRD/spec/OKR against past decisions | **Play C: Read-Only Decision Conflict Audit** | Classify matches into `CONFLICT`, `CONSTRAINT`, `DEPENDENCY`, or `CLEAR`. |

*Shreyas Doshi PM Correction:* Features look like "two-way doors" in code, but create **one-way maintenance, positioning, and customer-support commitments** once users adopt them. Treat public surface/pricing additions as Medium/High rigor.

Load [references/frameworks.md](references/frameworks.md) for Eigenquestion framing, Tiger / Paper Tiger / Elephant pre-mortems, and Significance Gate rules.

## Step 2: Execute the Selected Play

### Play A — Eigenquestion & Pre-Mortem Decision Memo
1. **Isolate the Eigenquestion (Shishir Mehrotra):** Name the *single* question whose answer automatically settles most subordinate questions.
2. **Develop `>= 2` Genuine Options:** Steelman each option on the **decisive criterion** (never compare 1 real plan against 2 strawmen).
3. **Run Annie Duke's Pre-Mortem with Pre-Commitments:**
   - *"Imagine 6 months from today this bet failed badly — what killed it?"*
   - Separate **Tigers** (real threats) from **Paper Tigers** (loud worries with low impact) and **Elephants** (unspoken team doubts).
   - Bind every Tiger to an **Early Warning Signal**, numeric **Kill / Reversal Criterion**, and **Pre-Committed Action + Owner**.
- **Done when:** Recommendation is clear, dissent is preserved, and reversal threshold is measurable.

### Play B — Append-Only Decision Record (`decisions/`)
1. **Significance Gate:** Log only trade-offs that are hard to reverse, cross-functional, scope-excluding, or likely to be re-litigated.
2. Write `decisions/YYYY-MM-DD-<slug>.md` matching `decisions/_SCHEMA.md`:
   - Verb-first H1 title, `Status: pending` (or `decided` if explicitly confirmed by owner), single `Owner`, `Review-Date`.
   - Every bullet in `## Evidence` and `## Explicitly NOT doing` MUST carry a canonical provenance tag.
   - Uncertain inferred context MUST be flagged `[NEEDS REVIEW - <specific reason>]`, never invented.
   - `Status: decided` MUST include a concrete, observable `## What would reverse this` threshold.
3. If replacing an older decision, mark the old file `Status: superseded` (never delete it) and run `python3 scripts/pm_workspace.py sync-index && python3 scripts/pm_workspace.py validate-brain`.
- **Done when:** `validate-brain` exits `0`.

### Play C — Decision Conflict Query (Read-Only)
Scan all `decisions/*.md` against the proposed spec/plan and classify every hit:
- **`CONFLICT`:** Directly contradicts an active `decided` record (must change spec or explicitly supersede the decision).
- **`CONSTRAINT`:** Bounds allowed scope, pricing, or non-goals.
- **`DEPENDENCY`:** Relies on an assumption or pending decision (`Status: pending`).
- **`CLEAR`:** Zero clashes (+ flag any overdue `Review-Date` encountered).
- **Done when:** Audit table cites exact `decisions/*.md` files and quotes the binding clauses.

## Key Tradeoffs
- **Group Consensus Meetings vs. Independent Async Input (Annie Duke):** Live brainstorming anchors on the first senior voice. *Collect forced-rank inputs asynchronously first; meet ONLY to debate high-variance disagreements; commit with a single decider ("disagree and commit").*

## Hard Guardrails
- **NEVER** delete historical files in `decisions/` — append and supersede only.
- **NEVER** mark a decision `Status: decided` without an observable `What would reverse this` condition and owner confirmation.
- **NEVER** judge past decisions by lucky/unlucky outcomes alone (*Resulting* fallacy); check whether a reversal condition actually fired.

## Deliverable Schema (Memo / Log)

```markdown
# <Verb-First 1-Sentence Decision Statement>

## Meta
- **Status:** pending | decided | superseded
- **Owner:** <single person>
- **Decided:** YYYY-MM-DD
- **Review-Date:** YYYY-MM-DD

## Context & Eigenquestion
- **Eigenquestion:** <the single question that unlocks everything downstream>

## Options Considered (`>=2` Steelmanned)
1. **Option A:** ...
2. **Option B:** ...

## Chosen Option & Decisive Criterion
<Clear operator call + why the decisive criterion favored this option>

## Evidence
- <Fact / signal + provenance tag>

## Explicitly NOT doing
- <Rejected scope/option + provenance tag>

## Pre-Mortem Tigers & What Would Reverse This
- **Tiger 1:** <failure mode> -> **Early Signal:** <metric> -> **Reversal / Kill Threshold:** <exact condition>

## Remaining ambiguities
- _(none yet, or `[NEEDS REVIEW - ...]` items)_
```

## Grade Existing Work (`1 / 3 / 5` Rubric)

| Criterion | 1 (Rubber-Stamp Theater) | 3 (Partial) | 5 (Duke / Mehrotra Bar) |
|---|---|---|---|
| Eigenquestion Framing | Drowns in 10 minor sub-debates | Clear problem, diffuse focus | Isolates the 1 root question governing downstream choices |
| Genuine Alternatives | Strawman options ("Do X vs. Do nothing") | 2 options, weak steelman | `>=2` viable options weighed on a named decisive criterion |
| Pre-Mortem & Kill Criteria | Optimism only; zero failure triggers | Generic risks without numbers | Tigers mapped to observable Kill Criteria & pre-commitments |
| Provenance & Honesty | Fabricated rationale; untagged claims | Informal references | 100% provenance-tagged Evidence & NOT-doing + `[NEEDS REVIEW]` |
| Institutional Memory | Overwrites/forgets prior commitments | Ad-hoc notes | Append-only `decisions/` + `CONFLICT/CONSTRAINT` audit |

Return the table, total `/25`, and **Top 3 Fixes**.
