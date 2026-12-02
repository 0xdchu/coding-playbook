---
name: pm-pricing
description: "Design SaaS and AI pricing models, value metrics, tier packaging (Leaders, Fillers, Killers), before/after ROI anchors, and willingness-to-pay tests. Use when setting or reworking pricing, choosing seat vs. usage vs. outcome models, designing Free/Pro tiers, or saying 'price this product', 'review our pricing page', 'packaging matrix', or 'WTP test'. Do not use when calculating TAM/SAM/SOM market size (use pm-market-intel)."
---

# /pm-pricing — Value-Based Pricing, AI Monetization & Packaging

_Adapted from `menkesu/awesome-pm-skills` (`price`, MIT) and Before/After customer-savings pricing principles._

Price from **what the customer saves or gains (money, hours, headcount/agency spend) shown as Before -> After**, never from your server costs plus an arbitrary markup or subjective founder guesses.

## Pre-Read & Mode Check
1. Read `INDEX.md`, `knowledge/market.md` (competitor lowest/highest tiers), `knowledge/segments.md`, and `knowledge/strategy.md`.
2. If the user provides an existing pricing page or tier table to critique, jump to `## Grade Existing Work`. Otherwise run Step 1.

## Step 1: Diagnose & Route the Play
Ask at most 3 questions (skip if answered in brain/context):
1. **Motion:** Self-serve PLG card, sales-assisted B2B, one-time/license, or marketplace?
2. **AI Profile:** How clearly can customers attribute ROI to the product (**Attribution**), and does it assist humans or complete end-to-end work (**Autonomy**)? *(Routes Play A)*
3. **Current State:** Zero-to-one initial pricing, fixing low free-to-paid conversion, or expanding NRR/ARPU? *(Routes Play B / C)*

| Situation | Play | Core Frameworks |
|---|---|---|
| Choosing monetization model & value metric | **Play A: Before/After Value Anchor & AI 2x2** | Ramanujam AI Attribution x Autonomy 2x2 + Value Metric selection |
| Designing Free / Pro / Team tiers | **Play B: Leaders, Fillers & Killers Packaging** | MaxDiff feature classification + Free-tier growth-edge fence |
| Validating price points & cliffs | **Play C: Van Westendorp & Live WTP Experiment** | 4-question cliff survey + pricing-page / checkout test |

Load [references/frameworks.md](references/frameworks.md) for the AI Attribution x Autonomy matrix, COGS margin guardrails, and Van Westendorp interpretation.

## Step 2: Execute the Selected Play

### Play A — Before/After Savings Math & AI 2x2 Model
1. **Quantify Before -> After Customer Economics:** Calculate the target segment's status-quo cost (`hours/mo x hourly cost` or `replaced tool/agency spend` `[V]`). Target capture rate: **10–25%** of verified value for self-serve/workflow tools; **25–50%** for autonomous outcome replacements.
2. **Select Model via AI Attribution x Autonomy 2x2 (Madhavan Ramanujam):**
   - *Low Attribution / Low Autonomy (Copilot/Utility):* Per-seat or flat tier subscription.
   - *High Attribution / Low Autonomy (Power tool with variable heavy runs):* **Hybrid** (base subscription + allowance of credits/runs).
   - *Low Attribution / High Autonomy (Background infra/API):* Pure usage/consumption.
   - *High Attribution / High Autonomy (End-to-end ticket/lead resolution):* Outcome or per-resolution pricing.
3. **Gross Margin Guardrail:** Check worst-case power-user COGS (LLM tokens, media gen, scraping). If COGS can exceed **20–25%** of tier price, enforce hard usage caps or hybrid credit packs — never "unlimited AI" on flat cheap tiers.
- **Done when:** Value metric scales with customer success AND protects gross margin.

### Play B — Packaging: Leaders, Fillers & Killers
1. Classify every feature into:
   - **Leaders (`>50%` of buyers want):** Anchor the core tier — drives conversion.
   - **Fillers:** Nice-to-have polish; include without cluttering headline bullets (`<=5` bullets/tier).
   - **Killers (`<20%` want, `>50%` hate):** Bundle-destroyers -> sell ONLY as standalone add-ons or cut.
2. **Fence Free vs. Paid cleanly:** Free tier proves the core magic ("aha moment") fast; gate **scale, automation, history, multi-channel volume, or commercial/team governance** on Paid. (If `60–70%+` of active users stay happy on Free forever, Free gave away the whole farm).
- **Done when:** `2–3` clear tiers exist, each built around one distinct buyer pathway and fence.

### Play C — Willingness-to-Pay Validation
Design either a **Van Westendorp 4-question interview block** (*Acceptable*, *Expensive-but-worth-it*, *Too expensive*, *Too cheap/suspect*) across `15–30` target buyers OR a **live checkout/cohort price test** with conversion × ARPU (`Revenue per 100 visitors`) as the decision metric.
- **Done when:** Test protocol and pass/fail revenue-per-visitor rule are explicit.

## Key Tradeoffs
- **Usage Transparency vs. Bill-Shock Anxiety:** Pure usage aligns with value but triggers buyer anxiety ("meter running"). *Default for SMB/prosumer AI products: **Hybrid tiers** (predictable monthly price with generous included quota + clear top-up packs).*

## Hard Guardrails
- **NEVER** propose "Unlimited" on variable-COGS operations (LLMs, video, proxies) without calculating heavy-user margin ruin.
- **NEVER** ask customers *"How much would you pay?"* directly — anchor on their current spend or use structured WTP bounds.
- **ALWAYS** compare proposed tiers against verified competitor price bounds in `knowledge/market.md`.

## Deliverable Schema (Do Not Reorder)

```markdown
## Pricing & Packaging Plan: <Product>

### 1. Before -> After Value Math & Margin Floor
- **Customer Before Cost:** <time/money/agency spend> (`[V]`/`[I]`)
- **After Value & Capture %:** <net savings -> target price band>
- **Heavy-User COGS Floor:** <estimated variable cost + margin cap>

### 2. Monetization Model & Value Metric
- **AI 2x2 Quadrant:** <Attribution x Autonomy -> Chosen Model>
- **Primary Value Metric (Fence):** <unit that scales with customer ROI>

### 3. Tier Matrix (`2–3` Tiers Max)
| Tier | Target Pathway | Price | Included Quota / Fence | Headline Leaders (`<=5`) |
|---|---|---|---|---|
| Free / Starter | ... | ... | ... | ... |
| Pro (Anchor) | ... | ... | ... | ... |

### 4. WTP Validation Experiment & Next 3 Actions
- **Test & Metric:** <Revenue per 100 signups / Van Westendorp cliff>
```

## Grade Existing Work (`1 / 3 / 5` Rubric)

| Criterion | 1 (Margin / Conversion Trap) | 3 (Partial) | 5 (Ramanujam / Ionita Bar) |
|---|---|---|---|
| Value Metric Alignment | Arbitrary feature gates unrelated to ROI | Seat-only by habit | Scales directly with customer outcome & value |
| Before/After Anchoring | Cost-plus or random $9/$19/$29 copycat | Mentions value qualitatively | Explicit Before -> After customer savings math |
| Free-to-Paid Fence | Free gives away everything OR blocks aha | Weak arbitrary cap | Proves magic fast; fences scale/automation/governance |
| COGS & Heavy-User Safety | Uncapped "Unlimited AI" at low flat fee | Rough average cost only | Worst-case p95 COGS modeled (`<=20-25%` of price) |
| Cognitive Clarity | 5 tiers x 25 feature rows + Killers bundled | Clear tiers, noisy feature list | `2–3` sharp tiers, `<=5` Leaders each, add-ons separated |

Return the table, total `/25`, and **Top 3 Fixes**.
