---
name: pm-execution
description: "Turn approved intent specs into vertical story slices and sdlc execution plans (intent/YYYY-MM-DD-slug.plan.md), design North Star & Counter-Metric trees, analyze A/B experiments, and build AI eval suites. Use when breaking down an epic into user stories, writing an execution plan from an approved intent, defining product metrics, checking A/B test results, designing LLM evals, or saying 'slice this epic', 'write plan.md', 'North Star metric', 'analyze experiment', or 'AI eval plan'. Do not use before an intent/spec is approved (use pm-spec first)."
---

# /pm-execution — Vertical Story Slicing, `plan.md`, Metrics & AI Evals

_Clean-room INVEST + 9 vertical slicing patterns, combined with `phuryn/pm-skills` & `assimovt/productskills` metrics/experiments (MIT) and `menkesu/awesome-pm-skills` (`eval-plan`, MIT)._

Bridge product intent to verified shipping: slice work into thin end-to-end user-valuable increments (never horizontal DB/API/UI layers), lock `intent/<slug>.plan.md` contracts with runnable Proof gates, protect metrics against Goodhart's Law, and ground AI quality in error-driven binary judges.

## Pre-Read & Gate Check
1. Read `INDEX.md`, `knowledge/metrics.md`, and the target `intent/YYYY-MM-DD-<slug>.md` (plus actual repo files if inside a codebase).
2. **`sdlc` Gate:** If asked to write `intent/<slug>.plan.md` while `intent/<slug>.md` is missing or still `status: draft` (unapproved), **flag the gate** and ask the owner to approve the intent first.
3. If grading existing stories, metrics, or eval plans, jump to `## Grade Existing Work`. Otherwise run Step 1.

## Step 1: Route the Execution Play

| Job | Play | Primary Output |
|---|---|---|
| Approved `intent/*.md` -> engineering handoff & stories | **Play A: Vertical Slicing + `intent/<slug>.plan.md`** | Thin end-to-end slices + Files, Risks, Proof + single-When/Then AC |
| Defining KPIs, North Star tree, or analyzing A/B test data | **Play B: North Star Tree & Experiment Readout** | `knowledge/metrics.md` + SRM / guardrail `Ship/Stop/Revert` call |
| Designing or fixing quality checks for an LLM / AI feature | **Play C: Trace Error Analysis -> Binary Eval Suite** | Failure taxonomy + deterministic checks + `4–7` binary judges |

Load [references/frameworks.md](references/frameworks.md) for the Sequential 9 Slicing Patterns, North Star Business Games, A/B SRM checks, and Confusion-Matrix judge validation.

## Step 2: Execute the Selected Play

### Play A — Vertical Story Slicing & `sdlc` Plan (`intent/<slug>.plan.md`)
1. **Pre-Split INVEST `Valuable` Gate:** Refuse horizontal technical layers (*"Story 1: Build DB table; Story 2: Build API; Story 3: Build UI"*). Every slice MUST deliver an observable end-to-end behavior a user or operator can verify.
2. **Walk the 9 Vertical Slicing Patterns in Sequence:**
   (1) *Thin End-to-End Workflow Slice* (skip middle bells/whistles first) -> (2) *Operations (Create/Read before Update/Delete)* -> (3) *Business Rule Variations* -> (4) *Data Variations* (1 format first) -> (5) *Input Simplicity* (plain text before rich picker) -> (6) *Major Effort (1st integration vs. Nth)* -> (7) *Simple before Complex* -> (8) *Make It Work before Make It Fast* -> (9) *Time-Boxed Spike* (ONLY if high technical uncertainty blocks 1–8).
3. **Single-When / Single-Then Gherkin Discipline:** Each slice's acceptance criteria may have multiple `Given` preconditions, **strictly ONE `When` trigger and ONE `Then` outcome** per criterion (multiple When/Then = hidden scope -> split further).
4. **Write `intent/YYYY-MM-DD-<slug>.plan.md`:** List ordered slices, exact **Files** to touch, **Risks** (what breaks + which check catches it), and runnable **Proof** commands/checks defining "Done" before code is typed.
- **Done when:** Slice 1 proves end-to-end value in `1–3` days, discardable `20%` low-value slices are exposed, and every slice has a runnable Proof check.

### Play B — North Star Metric Tree & Experiment Readout
1. **North Star Setup:** Classify the **Business Game** (*Attention*, *Transaction*, or *Productivity*), define 1 North Star measuring realized customer value (never vanity signups/pageviews), decompose into `3–4` team-actionable **Input Metrics**, and attach a mandatory **Counter-Metric** to each.
2. **Experiment / A/B Readout:** Before celebrating lift, verify (a) **Sample Ratio Mismatch (SRM)** (`p < 0.01` split skew invalidates the test), (b) statistical power / full weekly cycle coverage, and (c) zero Counter-Metric degradation. Output a crisp verdict: `Ship` | `Investigate SRM` | `Extend` | `Kill` | `Revert`.
- **Done when:** Every metric has an exact formula/denominator and experiment calls pass SRM + guardrail checks.

### Play C — AI / LLM Eval Plan (Husain & Shankar Loop)
1. **Open & Axial Error Coding First:** Inspect `50–100` real (or realistic synthetic) traces; human-label the **first upstream failure** in each trace, then cluster into `4–7` failure modes (never invent abstract rubrics like *"Helpfulness 1–5"* before reading real errors!).
2. **Code Checks Before LLM Judges:** Use deterministic assertions (JSON schema, regex, length, link validity, latency) wherever possible.
3. **Narrow Binary Judges (`PASS / FAIL` Only):** Ban Likert `1–5` scales. Write `1` narrow binary LLM judge per subjective failure mode, and validate each judge against human labels via a **2x2 Confusion Matrix** (TPR & TNR `>= 85–90%`, not raw `% agreement` on skewed data).
- **Done when:** Error taxonomy, deterministic checks, and confusion-matrix-validated binary judges are specified.

## Key Tradeoffs
- **Evals-First vs. Prototype-First (Husain/Shankar vs. Fast Exploration):** Writing 500 evals before knowing if users care about the UX wastes time; shipping an unmeasured prompt to production rots silently. **Default:** Ship a thin internal prototype + `20` golden I/O rows on Day 1; run full trace error analysis the moment real user traces exist.

## Hard Guardrails
- **NEVER** create "Frontend story / Backend story" horizontal splits or use story-point theater; size slices to `1–3` days of real end-to-end proof.
- **NEVER** use `1–5` Likert LLM-as-judge scores or raw `% agreement` without checking false-positive / false-negative rates.
- **ALWAYS** pair every primary metric or A/B primary KPI with a Counter-Metric.

## Deliverable Schema (`intent/YYYY-MM-DD-<slug>.plan.md` for Play A)

```markdown
# Execution Plan: <Title>

- **Intent Contract:** [YYYY-MM-DD-<slug>.md](YYYY-MM-DD-<slug>.md) (`status: approved`)

## Vertical Slices (In Build Order)
### Slice 1 (Thin End-to-End Walking Skeleton): <Name>
- **User-Observable Behavior:** ...
- **Acceptance Criterion:** `Given <context>, When <single action>, Then <single verifiable outcome>.`
- **Deferred Variations (Cut / Later Slices):** ...

## Files (In Work Order)
1. `<path/to/file>` — <exact responsibility>

## Risks & Catching Checks
| What Could Break | Catching Check / Guardrail |
|---|---|

## Proof (Definition of Done)
- [ ] `<exact test / build / CLI / HTTP / eval command and expected output>`
```

## Grade Existing Work (`1 / 3 / 5` Rubric)

| Criterion | 1 (Horizontal / Gameable) | 3 (Partial) | 5 (Vertical & Verified Bar) |
|---|---|---|---|
| Vertical Story Slicing | Split by DB / API / UI layers | End-to-end, but giant 3-week blobs | `1–3` day vertical slices via 9 patterns; Slice 1 works E2E |
| Acceptance Criteria | Vague prose ("Works smoothly") | Compound `When A and B Then C and D` | Atomic `Given / single When / single Then` + Proof command |
| Metric & Counter-Metric | Vanity totals; zero guardrails | Good NSM, missing counter-metric | Exact formula + Business Game fit + Goodhart Counter-Metric |
| Experiment Hygiene | Calls winner on Day 2 without SRM check | Checks p-value only | Verifies SRM, MDE/cycle length, and guardrail floor |
| AI Eval Rigor | Generic `1-5` "quality/politeness" prompt | Custom rubric without human calibration | Trace error taxonomy -> code checks + binary judges + TPR/TNR |

Return the table, total `/25`, and **Top 3 Fixes**.
