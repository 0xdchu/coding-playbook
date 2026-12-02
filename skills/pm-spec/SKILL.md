---
name: pm-spec
description: "Write crisp Shape Up pitches, Lean PRDs (<=1,200 words), Working Backwards PR/FAQs, or sdlc intent specs (intent/YYYY-MM-DD-slug.md), with scope hammering and Red-Team assumption attacks. Use when writing a PRD, shaping a feature, drafting an intent file before planning/coding, cutting scope for MVP, or saying 'write spec', 'write intent', 'shape this feature', 'PR/FAQ', or 'red-team this PRD'. Do not use when writing implementation plans or user story slices (use pm-execution after intent approval)."
---

# /pm-spec — Shaped Specs, Lean PRDs, `sdlc` Intents & Red-Team

_Adapted from `menkesu/awesome-pm-skills` (`spec`, MIT), `assimovt/productskills` (`prd-writing` & `scope-cutting`, MIT), `phuryn/pm-skills` (`create-prd` & `red-team`, MIT), and `/sdlc`._

Fixed time, variable scope; **cut breadth, never quality**. If a spec exceeds `1,200` words or `5` P0 requirements, the thinking isn't sharp enough yet. Every repo-bound build outputs an `intent/YYYY-MM-DD-<slug>.md` (`status: draft`) and **stops for owner approval** before `pm-execution` creates `.plan.md`.

## Pre-Read & Conflict Check
1. Read `INDEX.md`, `knowledge/strategy.md` (Non-Goals), `knowledge/segments.md`, `knowledge/metrics.md`, `decisions/INDEX.md`, and `hypotheses/<slug>.md` if present.
2. Check active `decisions/` for `CONFLICT` or `CONSTRAINT` before drafting.
3. If the user supplies an existing PRD/spec to critique or red-team, jump to `## Grade Existing Work` (plus Play C Red-Team). Otherwise run Step 1.

## Step 1: Diagnose & Route the Spec Format
Ask at most 3 short questions (skip anything already in brain/chat; if told *"just draft it"*, proceed and tag gaps `[?]`):
1. **Appetite (Time Budget):** How many days/weeks is solving this problem *worth* (`1–3 days`, `1–2 weeks`, or `<=6 weeks`)?
2. **Problem & Success Metric:** What observed user pain `[V]` triggers this, and what metric + counter-metric proves it worked?
3. **Target Format:** Repo handoff (`intent/YYYY-MM-DD-<slug>.md` — **default**), Vision alignment (`PR/FAQ`), or Standalone Lean PRD?

| Job | Play | Output Artifact |
|---|---|---|
| Repo feature / product build (`sdlc` Phase 1) | **Play A: Shaped `intent/` Spec (`<=1,200` words)** | `intent/YYYY-MM-DD-<slug>.md` (`status: draft`) |
| Clarifying zero-to-one product value before building | **Play B: Amazon Working Backwards PR/FAQ** | 1-page Press Release + Internal/Customer FAQ |
| Stress-testing a draft spec's weakest assumptions | **Play C: Steelman -> Attack Red-Team** | Ranked leap-of-faith attack table + cheapest test this week |

Load [references/frameworks.md](references/frameworks.md) for Ryan Singer Breadboarding (`<10` moving pieces), the 4-Step Scope Hammering sequence, and AI Feature Spec additions.

## Step 2: Execute the Selected Play

### Play A — Shaped `intent/YYYY-MM-DD-<slug>.md` (Default)
1. **Evidence-First Problem:** Lead with observed behavior, quotes, funnel drop-off, or support volume `[V]`. If zero user evidence exists, explicitly label the header `Opinion-Driven Bet (Confidence <= 0.3)`.
2. **For New Products — Mandatory Money Path:** Explicitly state *who pays, paying for what, and Before -> After value*.
3. **Shape the Solution (`< 10` Moving Pieces):** Breadboard places, affordances, and connection lines at fat-marker altitude — concrete enough that a senior engineer knows what to build, abstract enough to leave UI/schema layout to implementation.
4. **4-Step Scope Hammering:** (a) Must-have vs. nice-to-have? (b) Shippable without it? (c) `<20%` edge case -> handle manually/defer? (d) Compare to **baseline (no feature today)**, NEVER to an imaginary ideal suite. Enforce **`<= 5` single-sentence P0s**.
5. **Name Rabbit Holes & Explicit Out-of-Scope (`No-Gos`):** Call out technical/UX traps up front and cap them (e.g., *"CSV up to 1,000 rows synchronous; no background queue in v1"*).
6. **Auto-Link Brain & Stop Gate:** Open/update `candidate` risks in `hypotheses/<slug>.md` if in a PM Brain, run `sync-index`, and **STOP** — no `.plan.md` until owner sets `status: approved`.
- **Done when:** `intent/YYYY-MM-DD-<slug>.md` is `<=1,200` words, has `<=5` P0s, Counter-Metric, Out-of-Scope, and zero implementation schema bloat.

### Play B — Working Backwards PR/FAQ
Write a 1-page customer-facing Press Release (Customer, Problem before, Outcome after, 1 real-sounding customer quote) + **External FAQ** (pricing, migration) + **Hard Internal FAQ** (unit economics, why incumbents won't crush it, riskiest technical dependency).
- **Done when:** Value proposition is crystal clear before a single screen is sketched.

### Play C — Adversarial Red-Team Attack
1. **What's Well-Reasoned:** Name `1–2` solid strengths first (no fake cynicism).
2. **Steelman -> Attack Top 3 Load-Bearing Claims:** Rank by `Impact x Likelihood Wrong x Cheapness to Test`. State exact `"Fails if ___"` condition and a **1–3 day validation test** to run before coding.
- **Done when:** Every fatal assumption has a pre-build test or scope cut.

## Key Tradeoffs
- **Shaped Concreteness (Ryan Singer) vs. 2-Page Brevity (Melissa Perri):** Long prose PRDs go unread; vague 5-line tickets cause mid-sprint scope blowups. **Default:** Cut prose ruthlessly (`<=1,200` words), maximize structural concreteness (`<10` breadboard steps, explicit Rabbit Holes, hard No-Gos).

## Hard Guardrails
- **NEVER** write `intent/<slug>.plan.md` in the same turn as a new unapproved `intent/<slug>.md` (`sdlc` hard gate).
- **NEVER** include weasel metrics (*"improve UX / boost engagement"*) or `> 5` P0 requirements.
- **ALWAYS** append a 1-line **Intentional Omissions Footer** in chat naming what was deliberately left out of v1.

## Deliverable Schema (`intent/YYYY-MM-DD-<slug>.md`)

```markdown
---
status: draft
---
# <Crisp Feature or Product Title>

- **Appetite:** <e.g., 1 week — circuit breaker: reshape if exceeded>
- **Brain Links:** Strategy (`../knowledge/strategy.md`) | Hypotheses (`../hypotheses/<slug>.md`) | Decisions (`../decisions/...`)

## Problem (`[V]` / `[I]` / `[?]`)
What hurts today, for which exact segment, backed by cited evidence (or labeled `Opinion-Driven Bet`).

## Outcome & Metrics
- **Target Metric:** `<formula>: <baseline> -> <target> within <timeframe>`
- **Counter-Metric (Guardrail):** `<formula>: must stay >= / <= <threshold>`
- **Money Path (Required if new product):** Who pays, how much, for what Before -> After savings.

## Shaped Solution (`<10` Moving Pieces)
Breadboard flow (`Place -> Affordance -> Outcome`) + **P0 Requirements (`<=5`, 1 sentence each)**:
1. **P0-1:** ...

## Constraints & Rabbit Holes
- **Constraints:** Tech, latency, cost/COGS, policy.
- **Rabbit Holes Patched:** Edge cases capped or simplified so engineering doesn't stall.

## Out of Scope (No-Gos)
- Explicit surfaces, segments, or variations deliberately excluded from v1.

## Open Questions (`[?]`)
- _(Empty = ready for `status: approved`)_
```

## Grade Existing Work (`1 / 3 / 5` Rubric)

| Criterion | 1 (Bloated / Hollow PRD) | 3 (Partial) | 5 (Singer / sdlc Bar) |
|---|---|---|---|
| Problem Evidence | Pure feature wishlist; zero user proof | Vague anecdotes | Cited `[V]` behavior/data (or honest low-confidence flag) |
| Appetite & Scope Hammering | 25 "must-haves"; open-ended timeline | Prioritized, still wide | Fixed appetite, `<=5` P0s, breadth hammered against baseline |
| Shaped Concreteness | 3,000 words of prose OR 1-line wish | High-level user flow | `<10` moving pieces + patched Rabbit Holes |
| Metrics & Guardrails | "Increase engagement" (no baseline) | Target metric, no guardrail | Exact formula, baseline, target + paired Counter-Metric |
| Out-of-Scope Teeth | Empty or "no bugs" | Lists distant Phase 3 wishes | Names tempting adjacent features explicitly cut from v1 |

Return the table, total `/25`, and **Top 3 Fixes**.
