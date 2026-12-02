---
name: pm-prioritize
description: "Prioritize backlogs with evidence-capped confidence scoring (Itamar Gilad), Opportunity Solution Trees, big-bet carve-outs, outcome-based Now/Next/Later roadmaps, and triangulated OKRs. Use when overwhelmed by competing feature requests, building a quarterly roadmap, setting OKRs, or saying 'prioritize this backlog', 'score confidence', 'build roadmap', or 'grade our OKRs'. Do not use when slicing a single epic into user stories (use pm-execution)."
---

# /pm-prioritize — Evidence-Capped Prioritization, Roadmaps & OKRs

_Adapted from `menkesu/awesome-pm-skills` (`prioritize`, MIT) and `phuryn/pm-skills` (`prioritization-frameworks` & `opportunity-solution-tree`, MIT)._

Standard RICE/ICE fails because teams invent `80%` confidence for pet ideas backed only by gut feel. Cap confidence strictly by **actual evidence tier**, prioritize **opportunities (problems) before solutions**, reserve an explicit capacity slice for bold asymmetric bets, and commit roadmaps to outcomes (`Now / Next / Later`), not 12-month Gantt fiction.

## Pre-Read & Mode Check
1. Read `INDEX.md`, `knowledge/strategy.md` (North Star & Non-Goals), `knowledge/roadmap.md`, `knowledge/metrics.md`, and `hypotheses/INDEX.md`.
2. **First filter:** Immediately disqualify or flag any candidate item that violates `knowledge/strategy.md` **Explicit Non-Goals**.
3. If critiquing an existing roadmap or OKR sheet, jump to `## Grade Existing Work`. Otherwise run Step 1.

## Step 1: Diagnose & Route the Play
Ask at most 3 questions (skip if answered):
1. **Artifact Needed:** Ranked backlog, `Now / Next / Later` roadmap, or quarterly OKRs? *(Routes Play A / B / C)*
2. **Goal Metric & Horizon:** Which single North Star or input metric moves this cycle, and how many engineering weeks exist?
3. **Portfolio Mix:** Pure optimization, or balancing core improvements + zero-to-one big bets + tech health?

| Situation | Play | Core Mechanics |
|---|---|---|
| Ranking too many candidate ideas/requests | **Play A: Evidence-Capped ICE/RICE + Big-Bet Carve-Out** | Itamar Gilad Confidence Meter (`0.0–10.0`) + Iyengar Big-Bet lane |
| Turning strategy & problems into a roadmap | **Play B: Opportunity Score -> Now / Next / Later** | Olsen `Importance x (1 - Satisfaction)` -> outcome horizons |
| Setting team goals & capacity allocation | **Play C: Triangulated OKRs + Portfolio Buckets** | Input-metric Key Results + Counter-Metrics + `Core / Bets / Keep-Lights-On` split |

Load [references/frameworks.md](references/frameworks.md) for the exact Gilad Confidence Meter table, Opportunity Score math, and OKR anti-patterns.

## Step 2: Execute the Selected Play

### Play A — Evidence-Capped Scoring & Big-Bet Exception
1. Express **Impact** in units of the target metric (not vague `High/Med/Low`).
2. Assign **Confidence (`0.0 – 10.0`)** strictly via **Itamar Gilad's Evidence Cap** (never override with seniority/conviction):
   - Self-conviction, exec request, or competitor copied it: **`0.0 – 0.3`**
   - Anecdotal support tickets / sales pings / rough calc: **`0.5 – 1.0`**
   - Mom Test interviews (`>=5`) + historical funnel data: **`2.0 – 3.0`**
   - Concierge / fake-door / prototype test on real users: **`5.0 – 7.0`**
   - Clean A/B experiment or paid pilot cohort: **`8.0 – 10.0`**
3. **Big-Bet Exception (Vijay Iyengar):** High-upside zero-to-one bets naturally start at low confidence (`<=1.0`) and high effort, so naive RICE buries them. Carve out **10–20% capacity** (or a **1-week shaping/validation spike** ignoring Effort) for top strategic big bets so they earn evidence to compete fairly.
- **Done when:** Every item shows explicit evidence justification for its Confidence number, and low-confidence winners route to `pm-discovery` tests rather than full builds.

### Play B — Outcome Roadmap (`Now / Next / Later`)
1. Score user problems first via **Opportunity Score** = $\text{Importance} \times (1 - \text{Satisfaction})$ where data exists.
2. Group into:
   - **Now (1–6 weeks):** High-confidence (`>=3.0`) shaped bets OR bounded 1-week validation spikes.
   - **Next (1–2 cycles out):** Named customer/business problems under active discovery (`hypotheses/`).
   - **Later:** Strategic options parked with zero engineering commitment.
   - **Killed / Out of Scope:** Explicitly rejected items tied to Non-Goals.
- **Done when:** `Now` fits actual team capacity (`<= 10%` planning overhead) and `Next` names problems, not unvalidated feature promises.

### Play C — Triangulated OKRs & Capacity Split
1. Set **1–2 Objectives max** per team, each with **2–3 outcome Key Results** (exact baseline -> target, zero "launch feature X" output KRs) + **1 Counter-Metric KR** (quality/margin/retention floor).
2. Declare explicit capacity buckets (e.g., `60% Core NSM`, `20% Big Bets`, `20% Reliability/Tech Debt`) so buckets don't fight in the same spreadsheet.
- **Done when:** Every KR is a measurable customer/business behavior shift with a guardrail.

## Key Tradeoffs
- **Spreadsheet Formulas vs. Strategic Narrative:** Pure RICE spreadsheets optimize tiny button tweaks ("toddler soccer" chasing easy points); pure narrative lets the loudest voice win. *Use explicit capacity buckets for strategic allocation first, then use evidence-capped scoring inside each bucket.*

## Hard Guardrails
- **NEVER** score an unvalidated gut idea above `Confidence = 0.5 / 10`, no matter who proposed it.
- **NEVER** put hard release dates on `Next` or `Later` items unless externally mandated (regulatory/event deadline).
- **ALWAYS** keep planning effort `<= 10%` of the execution cycle (1 day max for a 2-week sprint; `<= 1` week for a quarter).

## Deliverable Schema (Do Not Reorder)

```markdown
## Prioritized Portfolio & Roadmap: <Cycle / Goal>

### 1. Non-Goal Filter & Capacity Split
- **Capacity Allocation:** `Core <X%>` | `Big Bets <Y%>` | `Keep-Lights-On <Z%>`
- **Filtered Out by Non-Goals:** <items disqualified immediately>

### 2. Evidence-Scored Candidates
| Item / Opportunity | Bucket | Metric Impact | Effort (wks) | Evidence Cited | Confidence (`/10`) | Next Action (`Build` / `Spike` / `Kill`) |
|---|---|---|---|---|---|---|

### 3. Outcome Roadmap (`Now / Next / Later`)
- **Now (Committed):** ...
- **Next (Discovery / Shaping):** ...
- **Later (Parked):** ...

### 4. Key Results & Guardrails (If OKR Mode)
- **Objective:** ...
  - **KR1:** `<baseline> -> <target>` | **Counter-Metric:** `<floor>`
```

## Grade Existing Work (`1 / 3 / 5` Rubric)

| Criterion | 1 (Feature Factory / Theater) | 3 (Partial) | 5 (Gilad / Bastow Bar) |
|---|---|---|---|
| Confidence Honesty | Gut/exec opinions scored 70–90% | Arbitrary High/Med/Low tags | Strictly evidence-capped (`0.1` gut -> `7+` live test) |
| Outcomes vs. Outputs | 12-month Gantt chart of feature names | Outcomes in Now, features in Later | Problems/outcomes + measurable KRs + Counter-Metrics |
| Strategic Filtering | Every stakeholder ask stays in backlog | Soft "low priority" graveyard | Explicit `Killed / Non-Goal` list clearing clutter |
| Big-Bet Protection | Tiny tweaks starve bold bets (or vice versa) | Ad-hoc overrides | Explicit capacity buckets + 1-week validation spikes |
| Capacity Realism | Commits 200% of engineering weeks | Tight fit with zero buffer | Fits real capacity with `15–20%` maintenance/slack |

Return the table, total `/25`, and **Top 3 Fixes**.
