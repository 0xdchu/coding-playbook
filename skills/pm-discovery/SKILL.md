---
name: pm-discovery
description: "Plan Mom Test customer interviews, synthesize behavioral switching forces (Push, Pull, Anxiety, Habit), score problem severity with a multiplicative validation gate, and design lean assumption tests. Use when preparing user research, synthesizing interview transcripts, validating a startup or feature problem, mapping leap-of-faith assumptions, or saying 'validate this problem', 'Mom Test', or 'run discovery'. Do not use when sizing TAM/SAM/SOM or scanning competitors (use pm-market-intel). For tracking a sample and coding many interview notes into a log, use pm-research-ops first."
---

# /pm-discovery — Customer Discovery, Four Forces & Problem Validation

_Adapted from `menkesu/awesome-pm-skills` (`customer-interviews`, MIT), `assimovt/productskills` (`problem-validation`, MIT), and `phuryn/pm-skills` (`discover`, MIT)._

Move from opinions and polite compliments to behavioral evidence. Past actions, money spent, and ugly workarounds count; hypothetical enthusiasm ("I would totally buy that!") equals zero signal.

## Pre-Read & Mode Check
1. Read `INDEX.md`, `knowledge/segments.md`, `knowledge/insights.md`, and `hypotheses/<slug>.md` if present.
2. If the user pastes existing interview guides, transcripts, or validation notes to critique, jump to `## Grade Existing Work`. Otherwise diagnose missing context (`<=3` routing questions).

## Step 1: Diagnose & Route the Play
Ask at most 3 questions (skip any already answered):
1. **Stage:** Preparing interviews, synthesizing raw notes, or deciding whether a problem is worth solving? *(Routes Play A / B / C)*
2. **Existing vs. New Product:** Do we have active users/analytics, or zero-to-one prospects? *(Routes experiment types)*
3. **Target Segment & Decision Deadline:** Who is the specific buyer/user and how fast must we call Go/Kill?

| Situation | Play | Core Mechanics |
|---|---|---|
| Planning customer/prospect conversations | **Play A: Mom Test Story Guide** | Past-episode timeline + workaround & budget probes; zero pitch/hypotheticals |
| Analyzing interview notes or call transcripts | **Play B: Four Forces & Pathway Synthesis** | Moesta `Push + Pull > Anxiety + Habit`, peel language layers, cluster causal pathways |
| Deciding Go / Pivot / Kill on a problem or idea | **Play C: Multiplicative Validation & Assumption Sprint** | `Freq x Intensity x Workarounds x WTP` gate + Impact x Uncertainty experiment plan |

Load [references/frameworks.md](references/frameworks.md) for the 6-Tier Evidence Hierarchy, Four Forces extraction table, and Pretotype/XYZ experiment menu.

## Step 2: Execute the Selected Play

### Play A — Mom Test Story Interview Guide
1. Anchor every core prompt on **a specific past episode** (*"Tell me about the last time you had to [do X] — walk me through what happened step by step"*).
2. Probe **Workarounds & Spend:** *"What tool/spreadsheet/hack did you cobble together? What did that cost in hours or budget?"*
3. Probe **Advancement** at close (time for follow-up with real data, intro to peer/boss, or paid pilot deposit — never *"Would you use X?"*).
- **Done when:** Guide contains `6–8` past-behavior questions, zero leading/future-tense questions, and an advancement ask.

### Play B — Four Forces & Behavioral Pathway Synthesis
1. Strip **pablum and hypotheticals**; extract dated events, exact workarounds, and emotional/financial triggers.
2. Map **Bob Moesta's Four Forces** per interviewee: **Push** (pain of status quo), **Pull** (outcome magnet), **Anxiety** (fear of new solution failing/migrating), **Habit** (inertia/switching cost). Switch occurs ONLY when `Push + Pull > Anxiety + Habit`.
3. Cluster interviewees into **2–4 causal switching pathways** (not demographic personas); preserve counter-examples where pain was absent.
4. If inside a PM Brain, log raw notes via `pm-memory` (`source/interviews/` -> `hypotheses/` + `knowledge/insights.md`).
- **Done when:** Every insight cites verbatim/dated behavior and quantifies `N` out of total interviewed.

### Play C — Multiplicative Validation Gate & Experiment Design
1. Score the problem on 4 axes (`1–5` each, backed by `[V]`/`[I]`/`[?]`):
   $$\text{Validation Score} = \text{Frequency} \times \text{Intensity} \times \text{Existing Workarounds} \times \text{WTP}$$
   - **`>= 250`:** Strong Go -> move to `pm-spec`.
   - **`100 – 249`:** Conditional -> run targeted experiments on the lowest-scoring axis.
   - **`< 100` (or `Workarounds = 1`):** **Kill or re-segment** (no existing workaround = vanity pain).
2. Map **5 Risk Areas** (`Value`, `Usability`, `Feasibility`, `Viability`, `Other`), rank by `Impact x Uncertainty`, and design **1–3 cheapest falsifiable tests** with Alberto Savoia **XYZ hypotheses** (*"At least X% of Y will do Z within T"*) and explicit **Go / Kill thresholds**.
- **Done when:** Score math, riskiest leap-of-faith assumption, and falsifiable XYZ experiment are defined.

## Key Tradeoffs
- **Continuous Weekly Discovery (Teresa Torres) vs. Deep Switch Interviews (Bob Moesta):** Weekly 20-min calls optimize an existing product's Opportunity Solution Tree; 45–60 min switch timelines uncover zero-to-one positioning and pricing cliffs. **Default:** Deep switch timelines for new bets/churn spikes; continuous weekly touchpoints post-PMF.

## Hard Guardrails
- **NEVER** count compliments, waitlist likes, or *"I'd pay $20/mo"* survey answers as WTP evidence (Tier 6 = weakest).
- **NEVER** build when `Existing Workarounds = 1` unless a brand-new regulatory/platform shift just created the pain today.
- **ALWAYS** separate what the user **did** `[V]` from why you think they did it `[I]`.

## Deliverable Schema (Do Not Reorder)

```markdown
## Discovery & Validation Brief: <Problem / Segment>

### 1. Evidence & Multiplicative Validation Score
| Dimension | Score (`1-5`) | Evidence Tier & Proof (`[V]`/`[I]`/`[?]`) |
|---|---|---|
| Frequency | <1-5> | <proof> |
| Intensity | <1-5> | <proof> |
| Existing Workarounds | <1-5> | <proof> |
| Willingness to Pay (WTP) | <1-5> | <proof> |
- **Total Score:** `<F x I x W x WTP> / 625` -> **Verdict:** `GO` | `PROBE WEAK AXIS` | `KILL / RE-SEGMENT`

### 2. Four Forces Balance (`Push + Pull` vs. `Anxiety + Habit`)
- **Push (Status quo pain):** ...
- **Pull (Desired outcome):** ...
- **Anxiety (New-tool fear):** ...
- **Habit (Switching friction):** ...

### 3. Leap-of-Faith Assumptions & XYZ Experiments
| Risk ID | Assumption | Impact x Uncertainty | Cheapest Test & XYZ Threshold | Kill Criterion |
|---|---|---|---|---|
| H-V1 | ... | High / High | At least X% of Y do Z in <days> | Kill if < X% |

### 4. Next 3 Actions (Owner | Action | Date)
```

## Grade Existing Work (`1 / 3 / 5` Rubric)

| Criterion | 1 (Happy Ears) | 3 (Partial) | 5 (Behavioral Rigor) |
|---|---|---|---|
| Question Quality | Hypotheticals ("Would you use X?"); pitches idea | Mostly open, some leading questions | 100% anchored on past episodes, spend, and workarounds |
| Evidence Hierarchy | Treats compliments/surveys as validation | Mixes opinions with anecdotes | Weighs observed behavior, spend, and hacks above words |
| Switching Dynamics | Lists wishes; ignores inertia/anxiety | Mentions pain only | Maps all Four Forces (`Push/Pull` vs `Anxiety/Habit`) |
| Segmentation | Demographic fiction ("Busy Brian, 34") | Broad job-title buckets | Causal pathways triggered by concrete events |
| Experiment Falsifiability | "Talk to more users and see feedback" | Has test, no numeric pass/fail bar | Explicit XYZ hypothesis + pre-committed Kill Criterion |

Return the table, total `/25`, and **Top 3 Fixes**.
