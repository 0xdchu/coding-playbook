---
name: pm-market-intel
description: "Map market landscapes from the buyer's view (including non-consumption), stress-test whitespace for dead zones, calculate bottom-up TAM/SAM/SOM with sourced math, and track competitor deltas. Use when researching competitors, sizing a market, preparing battlecards, auditing whitespace claims, or saying 'market landscape', 'competitor analysis', 'TAM SAM SOM', or 'competitive watch'. Do not use when running user interviews (use pm-discovery) or when counting what a competitor's public pages contain (use pm-teardown)."
---

# /pm-market-intel — Buyer-View Landscape, Bottom-Up Sizing & Delta Watch

_Clean-room methodology combined with sourced-evidence discipline (`[V]`/`[I]`/`[?]`)._

Map competition from the buyer's budget and workflow — never vendor buzzwords. Always treat manual workarounds/spreadsheets as a top rival, test every "unclaimed gap" for startup graveyards, and cite URL + read date for every number.

## Pre-Read & Mode Check
1. Read `INDEX.md`, `knowledge/market.md`, and `knowledge/strategy.md` if present.
2. If auditing an existing market deck, battlecard, or TAM calculation, jump to `## Grade Existing Work`. Otherwise run Step 1.

## Step 1: Diagnose & Show Search Plan
Ask at most 3 questions (or proceed with labeled `[I]`/`[?]` assumptions in autonomous mode):
1. **Job:** Full landscape scan, deep competitor profile (pricing, wedge, weakness; for a count of their public pages use `/pm-teardown`), bottom-up TAM/SAM/SOM, or delta watch since last snapshot? *(Routes Play A / B / C)*
2. **Buyer & Workflow:** Who signs the check and what workflow/budget line does this come out of?
3. **Geography & Segment Scope:** Global, US/EU, or specific regional market (e.g., Vietnam SMBs)?

Before running broad web research, state a **3-bullet Search Plan** (target categories, primary pricing/filing sources, non-consumption baseline).

| Situation | Play | Output Target |
|---|---|---|
| Counting a rival's public pages (platform, feature, docs, compare, affiliate pages) | **Hand off to `/pm-teardown`** | `ingestion/market/<date>-<slug>-teardown.md` |
| Entering a space or mapping rivals | **Play A: Buyer-View Landscape + Dead-Zone Audit** | `knowledge/market.md` matrix (lowest/highest tier prices + URLs) |
| Sizing market opportunity for thesis/investors | **Play B: Bottom-Up Cohort TAM / SAM / SOM** | Formula-transparent unit x spend table + sensitivity check |
| Updating prior competitor research | **Play C: Materiality-Filtered Delta Watch** | Delta-only changelog + downstream `Update Flags` |

Load [references/frameworks.md](references/frameworks.md) for Confidence Stacking rules, Dead-Zone counter-reading, and Bottom-Up sizing formulas.

## Step 2: Execute the Selected Play

### Play A — Buyer-View Landscape & Dead-Zone Audit
1. **Include Non-Consumption First:** Row 1 is always what buyers do without software (Excel, interns, agencies, doing nothing).
2. **Pricing & Tier Bounds Required:** Record **Lowest Paid Tier** and **Highest Public Tier** with `[V: <URL>, YYYY-MM-DD]`. Unlisted enterprise pricing is recorded as `Custom [V: <URL>, YYYY-MM-DD]`, never guessed.
3. **Evidence Quality Tagging:** Distinguish vendor marketing claims (`Vendor-claimed`) from verified user/review/filing proof (`Independent`).
4. **Mandatory Dead-Zone Counter-Reading:** For every claimed "whitespace gap," answer: *Why haven't funded incumbents built this, or which startups died trying?* (Bad unit economics, low frequency, distribution trap, or genuine timing unlock?).
- **Done when:** Matrix includes non-consumption, verified price bounds + dates, and dead-zone check.

### Play B — Bottom-Up TAM / SAM / SOM
1. **Reject top-down analyst percentages** (*"1% of a $50B Gartner market"* = automatic fail).
2. Build strictly bottom-up:
   - $\text{TAM} = \text{Total countable target accounts/users} \times \text{Annualized ACV/ARPU}$
   - $\text{SAM} = \text{TAM filtered by product capability, language/geo, and ICP triggers}$
   - $\text{SOM (12–24m)} = \text{Reachable leads via named channels} \times \text{Conversion rate} \times \text{ACV}$
3. Expose every assumption on its own line (`[V]` census/platform count vs. `[I]` ACV estimate) so a skeptical operator can challenge any single multiplier.
- **Done when:** Bottom-up math reconciles with channel capacity and cites every count source.

### Play C — Competitive Delta Watch
1. Compare current competitor pages, changelogs, job postings, and pricing against `knowledge/market.md`.
2. Apply the **Materiality Bar:** Report ONLY pricing/packaging shifts, ICP pivots, major capability launches, or M&A/hiring commitments. *"No material shifts since YYYY-MM-DD"* is a valid, high-signal output.
3. Emit **Downstream Update Flags** naming exact sections in `knowledge/strategy.md`, `pricing`, or battlecards that need updating.
- **Done when:** Noise is filtered out and downstream impact is flagged.

## Key Tradeoffs
- **Competitor Obsession vs. Customer Obsession:** Copying competitor feature matrices leads to commodity parity; ignoring competitor pricing cliffs loses deals. *Use competitor intel for positioning, pricing anchors, and moat gaps — never as a feature backlog.*

## Hard Guardrails
- **NEVER** invent competitor prices, ARR, customer counts, or market totals. Unreadable = `[?]`, never a guess.
- **NEVER** rank unverified claims above `[V]` verified rows.
- **ALWAYS** separate *intent* (press releases, blog posts) from *commitment* (pricing changes, SEC/registry filings, engineering hiring).

## Deliverable Schema (Do Not Reorder)

```markdown
## Market & Competitive Intelligence: <Domain / Wedge>

### 1. Competitor & Non-Consumption Matrix
| Player | Buyer Category | Lowest Tier | Highest Tier | Core Wedge | Structural Weakness | Source & Date (`[V]`) |
|---|---|---|---|---|---|---|
| Status Quo / Manual | Non-consumption | ... | ... | ... | ... | ... |

### 2. Whitespace & Dead-Zone Audit
- **Claimed Gap:** ...
- **Dead-Zone Counter-Reading:** <why others avoided/failed here + why now is different (or why it is a trap)>

### 3. Bottom-Up Sizing (TAM / SAM / SOM)
- **TAM:** `<count> x <$ACV> = <$total>` (`[V]`/`[I]` sources)
- **SAM:** `<filtered count> x <$ACV> = <$total>`
- **SOM (12–24m):** `<channel math> = <$total>`

### 4. Delta Watch & Update Flags
- <Material shifts or "No material shifts"> -> **Update Flags:** <affected files>
```

## Grade Existing Work (`1 / 3 / 5` Rubric)

| Criterion | 1 (Analyst Slop) | 3 (Partial) | 5 (Decision-Grade Intel) |
|---|---|---|---|
| Non-Consumption Baseline | Compares SaaS logos only | Mentions manual work in passing | Quantifies status-quo workflow cost as primary rival |
| Pricing & Source Rigor | Undated guesses or missing prices | Prices listed without URLs/dates | Exact lowest/highest tiers with `[V: URL, date]` |
| Dead-Zone Skepticism | Celebrates empty quadrant naively | Notes 1 generic risk | Stress-tests why incumbents/startups avoided the quadrant |
| Sizing Methodology | Top-down "1% of $100B report" | Hybrid with hidden multipliers | Pure bottom-up `unit count x ACV` + channel-constrained SOM |
| Signal vs. Hype | Treats PR announcements as moats | Mixes blog claims with product reality | Applies Confidence Stacking (filings/pricing/reviews > PR) |

Return the table, total `/25`, and **Top 3 Fixes**.
