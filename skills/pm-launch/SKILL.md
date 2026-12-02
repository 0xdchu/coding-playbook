---
name: pm-launch
description: "Plan and run a launch or go-to-market push for a product that already exists: choose the public surfaces, order them, split owner-gated actions from agent work, set one metric with a counter-metric, and keep tickets and checks in step. Use when saying 'launch plan', 'go-to-market', 'ra mắt', 'what do we publish and in what order', 'launch checklist', or when several marketing, docs, review-site, video, or affiliate tasks need one sequence. Do not use for writing the spec of one feature (use pm-spec) or slicing stories (use pm-execution)."
---

# /pm-launch — Surfaces, Order, Owner Gates, One Metric

_A launch is a sequence of small, checkable publishes, not one big day._

Use it when work is spread over many tickets (docs, channel pages, compare pages, affiliate page, review-site listings, video) and nobody can say what goes first or what waits for the owner.

## Pre-Read & Mode Check
1. Read `INDEX.md`, `knowledge/strategy.md` (non-goals, North Star), `knowledge/roadmap.md`, and decisions on plans, pricing, and channels. These set what may be claimed.
2. Read the latest `ingestion/market/*teardown*` or `*audit*` note if one exists; it says which surfaces the industry has.
3. If grading an existing launch plan, jump to `## Grade Existing Work`. Otherwise run Step 1.

## Step 1: Frame in ≤3 Questions (or label assumptions `[I]`)
1. **What is ready to show today?** Only products and features that exist, or that appear in an approved mockup; nothing else gets a public page.
2. **Who must notice first?** One audience and one action (sign up, connect a channel, apply as a partner).
3. **Appetite:** days, not "when ready". Name the circuit breaker (what shrinks if time runs out).

## Step 2: List the Surfaces and Order Them
Load [references/surfaces.md](references/surfaces.md). For each surface write: purpose, owner of the work (agent or person), whether it publishes a claim about someone else or collects reviews (owner-gated), proof it is done, and the ticket.

Order by this rule:
1. **Trust surfaces first** (docs, channel and feature pages, plans and pricing that are accurate): they make every later visit convert.
2. **Acquisition surfaces next** (compare pages, affiliate page, content).
3. **Social-proof surfaces after real use** (review sites): only with real customers asking for them; never invent or seed reviews.
4. **Media last** (intro video) unless the audit shows the industry treats it as standard.

## Step 3: Split Agent Work and Owner Gates
| Kind | Rule |
|---|---|
| Pages on our own site | Agent builds on a branch with a ticket; review and checks pass; merge follows the target repo's merge rule and the owner's rules on releases (after a release, ask the owner first) |
| Claims about another company | Every figure sourced and dated; owner approves before merge; re-read the sources right before |
| Review-site listings, ads, spend | Owner only; agent prepares copy and the checklist |
| Pricing or commission terms | Never changed by a launch task; needs a decision record |
| Assets needing a person (screenshots, video) | Placeholders with codes now; real files delivered by the named person |

## Step 4: Metric and Counter-Metric
- **Target metric** with formula, baseline, target, and window (for example: first channel connected within 24 hours ÷ workspaces that opened a connect page).
- **Counter-metric** that must not get worse (support tickets per 100 new workspaces).
- If baseline is unknown write `[?]` and the event that closes it. Never invent one.

## Step 5: Run and Keep Honest
1. One ticket per surface; move it as each step happens, not in a batch.
2. One branch per surface; no surface waits on another's images.
3. After each merge, verify the live URL (status 200 and the expected heading) and record it.
4. Keep a list of known gaps found on the way (inconsistent numbers on other pages, wording that conflicts with a decision). Put them to the owner as questions; do not fix legal or pricing text silently.

## Hard Guardrails
- **NEVER** publish a claim about a feature, channel, or number that no decision, mockup, or shipped screen supports.
- **NEVER** seed or buy reviews, or post to review sites for the owner.
- **NEVER** describe our trade-secret mechanism on any public page.
- **ALWAYS** list what stays unfinished (image slots, owner actions) in the plan's results.

## Deliverable Schema (Do Not Reorder)

```markdown
# Launch Plan: <product / wedge> (<YYYY-MM-DD>)
- **Audience & first action:**  **Appetite & circuit breaker:**
## Surfaces (ordered)
| # | Surface | Purpose | Work by | Owner gate? | Proof | Ticket |
## Owner gates & open decisions
## Metric / Counter-metric (formula, baseline `[?]`, target, window)
## Known gaps
## Results (filled as surfaces ship: PR, live URL, checks)
```
Write it into the plan of an approved intent (`intent/<date>-<slug>.plan.md`). If there is no approved intent yet, write the intent first with `/pm-spec` and stop for approval. Then run `python3 scripts/pm_workspace.py sync-index && python3 scripts/pm_workspace.py validate-brain`.

## Grade Existing Work (`1 / 3 / 5` Rubric)

| Criterion | 1 | 3 | 5 |
|---|---|---|---|
| Order | Everything "at launch" | Order without reasons | Trust → acquisition → proof → media, each with reason |
| Owner gates | Mixed with agent work | Some flagged | Every gated action named with who approves |
| Claims | Unsupported promises | Mostly supported | Each claim traced to a decision, mockup, or dated source |
| Metric | Vanity counts | Metric without counter | Formula, baseline or `[?]`, target, window, counter-metric |
| Honesty | Silent leftovers | Leftovers noted | Unfinished items and known gaps listed with owners |

Return the table, total `/25`, and **Top 3 Fixes**.
