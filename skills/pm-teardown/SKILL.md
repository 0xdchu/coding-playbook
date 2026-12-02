---
name: pm-teardown
description: "Tear down a competitor's or reference product's public surface (marketing site, pricing, docs, integrations, affiliate, reviews, compare pages), count what the industry has, and decide what we need and where we can do better. Use when saying 'teardown <site>', 'what do competitors have on their outer pages', 'what pages do we need', 'compare us to <brand>', or before writing an intent for docs, pricing, or marketing pages. Do not use for market sizing or battlecard deltas (use pm-market-intel) or for decomposing product internals."
---

# /pm-teardown — Public-Surface Teardown: Count, Gap, Better

_Public pages only. Learn structure, never copy words, images, or names into our own pages._

A teardown turns "what do they have?" into a counted table and a short list of what we must build. Every cell is a fact someone can re-open: URL + read date. What could not be read is written down as unread, never as "none".

## Pre-Read & Mode Check
1. Read `INDEX.md`, `knowledge/strategy.md` (non-goals), and any `ingestion/market/*teardown*` or `*audit*` note on the same brands.
2. If grading an existing teardown, jump to `## Grade Existing Work`. Otherwise run Step 1.

## Step 1: Scope in ≤3 Questions (or label assumptions `[I]`)
1. **Subject:** One reference product (deep) or a set of brands (breadth)? Take the brand list from an existing report in `ingestion/` or `source/` before searching again.
2. **Surface:** Which pages matter for this decision (platform pages, feature pages, docs, pricing, compare, reviews, affiliate, video, changelog)?
3. **Decision it feeds:** Intent for pages, pricing change, launch plan? Name it; the teardown ends with that decision's input, not a general report.

## Step 2: Read the Surface
1. **Pick the fetch method per question.** A page summary is enough for "does the page exist, what is it called". Prices, limits, and plan names need the raw page text: fetch the page source and search it for the figure. Summaries of long pages cut off and can mislabel tabs (example with URL and date: the Metricool pricing note in `ingestion/market/2026-12-02-competitor-outer-pages-audit.md`, section "Method notes from the compare-page build").
2. **Open the sections, not only the home page:** home, pricing, one feature page, docs root, integrations, affiliate or partner page, review badges, compare or alternatives, intro video, changelog.
3. **Record blockers as findings:** redirect loop, empty page, 403 help center. Mark each affected cell `UNREAD` with the reason. "Not seen" in loaded text is not "does not exist".
4. **Ambiguity rule:** if a price set has two tabs (monthly/annual, currency), read which tab each figure sits under before using it. Every number used publicly is read twice, by you and again by the reviewer or right before merge (the T4 plan rule, 2026-12-02).

## Step 3: Count
Build one table: rows = surface items, columns = brands that have it, total `n/N` over **readable** brands only. Add counts of what is common (≥ half), in between (a quarter to under half), rare (< a quarter), and absent.

| Item | Has it | Examples `[V: URL, date]` | Notes (unread brands) |
|---|---|---|---|

Load [references/surface-checklist.md](references/surface-checklist.md) for the item list and what to record per item.

## Step 4: Gap and Better
1. **Gap:** for each common item we lack, and each in-between item our users need (state why), one line: "Industry has it (n/N); we have ___ [V: our URL, date]".
2. **Better:** for each, name the one place we can beat them, tied to a fact (their pages have no images; their help center is gated; their affiliate terms are unclear). A "better" without a cited weakness is a guess `[I]`.
3. **Not a standard:** list items that fewer than a quarter have (e.g. intro video); do not rank them before the common or in-between ones.
4. **Owner-gated:** anything that publishes claims about another company, or posts to a review site, is marked "needs owner" in the intent.

## Hard Guardrails
- **NEVER** invent a number, price, or count. Unknown = `[?]` or `UNREAD`.
- **NEVER** copy text, images, logos, or code from the subject; do not reuse their product name in public copy beyond naming it as the compared product.
- **NEVER** describe how our product performs its core work on any public page or compare it with how another tool does; read the project's CLAUDE.md for what that covers. In public comparisons use only what a pricing page states: price, limits, plan names, seats, free plan.
- **ALWAYS** date every source and keep the brand list and method in the note so it can be repeated.

## Deliverable Schema (Do Not Reorder)

```markdown
# Teardown: <subject / brand set> (<YYYY-MM-DD>)
- **Sources & method:** brand list origin, how pages were read, what could not be read.
## Count table
## Gap vs. us (what we need)
## Where we can do better (each tied to a cited weakness)
## Not a standard (deprioritised)
## Needs owner
## Next: <intent to write via /pm-spec>
```
Save as `ingestion/market/<YYYY-MM-DD>-<slug>-teardown.md`, then run `python3 scripts/pm_workspace.py sync-index`.

## Grade Existing Work (`1 / 3 / 5` Rubric)

| Criterion | 1 | 3 | 5 |
|---|---|---|---|
| Counts | Adjectives ("many have") | Counts without denominator | `n/N` on readable brands, unread listed |
| Sourcing | No dates | URLs without dates | URL + read date on every example |
| Gap | Feature wish list | Gap without evidence | Gap tied to industry count and our current URL |
| Better | "Make it better" | Generic strength | Each tied to a cited weakness of theirs |
| Safety | Copies wording or hints at our mechanism | Mixed | No copying, no mechanism, owner-gated items flagged |

Return the table, total `/25`, and **Top 3 Fixes**.
