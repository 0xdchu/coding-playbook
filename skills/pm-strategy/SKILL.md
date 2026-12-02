---
name: pm-strategy
description: "Craft a high-leverage product strategy one-pager using Rumelt's Diagnosis/Crux/Guiding Policy, Martin's Choice Cascade, and Helmer's 7 Powers & AI Moat stress tests, with explicit non-goals. Use when defining product vision, sharpening strategic focus, stress-testing defensibility/moats, or saying 'product strategy', 'what is our moat', 'define non-goals', or 'critique our strategy'. Do not use when scoring a feature backlog (use pm-prioritize)."
---

# /pm-strategy — Product Strategy, Crux & Moat Stress Test

_Adapted from `menkesu/awesome-pm-skills` (`strategy`, MIT), `phuryn/pm-skills` (`product-strategy`, MIT), and `assimovt/productskills` (non-goal discipline, MIT)._

A list of quarterly goals or features is not a strategy. Real strategy names the single hardest bottleneck (**The Crux**), commits to an asymmetric **Guiding Policy**, states **Explicit Non-Goals** (profitable-looking things you refuse to do), and explains how value compounds into a durable **Moat**.

## Pre-Read & Mode Check
1. Read `INDEX.md`, `knowledge/strategy.md`, `knowledge/market.md`, `knowledge/insights.md`, and `decisions/INDEX.md`.
2. If the user supplies a strategy deck/memo to critique, jump to `## Grade Existing Work`. Otherwise run Step 1.

## Step 1: Diagnose & Route the Play
Ask at most 3 questions (skip if answered in brain/prompt):
1. **Stage:** Pre-PMF (`0 -> 1` wedge search), Post-PMF scaling (`1 -> 10`), or defending/expanding a multi-product line? *(Routes Play A / B / C)*
2. **Core Constraint:** Engineering bandwidth, distribution/CAC, retention, or incumbent bundling?
3. **AI / Technical Lever:** Is AI a core value driver where model commoditization threatens margins/defensibility?

| Stage / Need | Play | Frameworks Applied |
|---|---|---|
| Finding or sharpening focus (`0 -> 1` or stalled growth) | **Play A: Rumelt Kernel & Crux** | Diagnosis -> The Crux -> Guiding Policy -> 1–3 Coherent Actions + Non-Goals |
| Aligning market, channel, and product choices (`1 -> 10`) | **Play B: Choice Cascade Alignment** | Roger Martin's 5 Cascading Choices + Opposite-Choice Test |
| Stress-testing long-term defensibility & AI durability | **Play C: 7 Powers & AI Moat Audit** | Hamilton Helmer's 7 Powers + 5 AI Moat Traps |

Load [references/frameworks.md](references/frameworks.md) for the Opposite-Choice Test, 7 Powers matrix, and AI Moat stress-test questions.

## Step 2: Execute the Selected Play

### Play A — Rumelt Strategy Kernel & The Crux
1. **Diagnosis:** Summarize market and user reality in `3–5` brutal, sourced `[V]` facts (strip slogans).
2. **The Crux:** Isolate the **one** addressable obstacle that unlocks everything else if solved.
3. **Guiding Policy:** State the asymmetric rule for how we attack the Crux (e.g., *"Win solo creators via zero-setup browser workflow before touching team permissions"*).
4. **Coherent Actions (`<= 3`) & Explicit Non-Goals (`>= 3`):** Actions must reinforce each other. Non-goals must pass the **Opposite Test** (a rational competitor could plausibly do them — *"we won't ship buggy code"* is fake).
- **Done when:** Kernel fits on 1 page and Non-Goals hurt enough to veto real backlog items.

### Play B — Martin's 5-Part Choice Cascade
Lock alignment across: (1) *Winning Aspiration*, (2) *Where to Play* (beachhead ICP, channel, geography — never swap channels with different audiences silently), (3) *How to Win* (cost vs. structural differentiation), (4) *Capabilities Required*, (5) *Management Systems / Metrics*.
- **Done when:** Every *Where to Play* choice has a matching *How to Win* mechanism.

### Play C — 7 Powers & AI Moat Stress Test
1. Test candidate power(s) across **Benefit** (pricing power / cost advantage) + **Barrier** (what stops an incumbent or funded clone from copying in 6 months?).
2. **AI Moat Stress Test:** Thin LLM wrappers have zero power. Ask: *As frontier models get 10x smarter and cheaper every year, does our product become **more** valuable (tailwind) or **obsolete** (headwind)?* Identify durable anchors: *Workflow System-of-Record*, *Proprietary Feedback Loop*, *Counter-Positioning*, *Network Economies*, or *Switching Costs*.
- **Done when:** Current wedge vs. 18-month compounding power are separated honestly.

## Key Tradeoffs
- **Premature Moat-Building vs. Wedge Speed (Helmer vs. Pre-PMF Reality):** Pre-PMF startups rarely possess true Power yet; obsessing over network effects before 10 users love the core utility kills speed. *Pre-PMF: win on acute wedge speed + counter-positioning. Post-PMF: deliberately wire switching costs / proprietary loops.*

## Hard Guardrails
- **NEVER** accept numbers-only ambitions (*"Reach $5M ARR"*) as strategy — goals are outcomes, not policies.
- **NEVER** edit `knowledge/strategy.md` directly without presenting the proposed diff and receiving owner confirmation (`CLAUDE.md` HARD gate).
- **ALWAYS** list `>= 3` **Explicit Non-Goals** that immediately disqualify real distractions.

## Deliverable Schema (Do Not Reorder)

```markdown
## Product Strategy One-Pager: <Product>

### 1. Diagnosis & The Crux
- **Sourced Reality (`[V]`/`[I]`):** <3-5 facts>
- **The Crux:** <single decisive bottleneck>

### 2. Where to Play & How to Win
- **Beachhead ICP & Trigger:** ...
- **Guiding Policy (Asymmetric Wedge):** ...
- **Business Game & North Star (+ Counter-Metric):** ...

### 3. Coherent Bets (`Max 3` for next 1–2 Quarters)
1. <Bet 1 + measurable outcome>

### 4. Explicit Non-Goals (What We Refuse Now)
- <Real opportunity we say NO to + why>

### 5. Moat & AI Tailwind Stress Test
- **18-Month Power:** <Helmer Power + Barrier>
- **Model-Scaling Test:** <Tailwind vs. Headwind as foundation models improve>

### 6. Strategic Tensions & Reversal Triggers
- <What market/user signal would force revisiting this strategy>
```

## Grade Existing Work (`1 / 3 / 5` Rubric)

| Criterion | 1 (Bad Strategy Fluff) | 3 (Partial) | 5 (Rumelt / Helmer Bar) |
|---|---|---|---|
| Diagnosis & Crux | Aspirational buzzwords; no bottleneck | Lists 8 problems equally | Isolates 1 sourced Crux that focuses all energy |
| Guiding Policy | "Build great UX and grow fast" | Broad direction, weak trade-offs | Asymmetric rule leveraging our edge vs. incumbents |
| Opposite-Choice Non-Goals | Zero non-goals or platitudes | Vague "later" bucket | `>=3` painful sacrifices a real competitor would pursue |
| Coherent Actions | 12 unconnected team wishlists | 4–5 loosely related themes | `<=3` mutually reinforcing bets aimed at the Crux |
| Moat & AI Durability | Claims "AI prompts / UX" as moat | Names switching costs vaguely | Clear Benefit + Barrier + passes AI model-scaling test |

Return the table, total `/25`, and **Top 3 Fixes**.
