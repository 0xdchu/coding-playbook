# Product Brain Schemas, Provenance & Weekly Sweep Reference

## 1. Canonical Provenance Vocabulary
Every bullet under `### Evidence for`, `### Evidence against` (`hypotheses/*.md`), `## Evidence`, `## Explicitly NOT doing` (`decisions/*.md`), and `## Active themes`, `## Contradictions` (`knowledge/insights.md`) MUST include one of:

| Provenance Form | Trust Tier | When to Use |
|---|---|---|
| `[ingestion/<shape>/<file>](../ingestion/<shape>/<file>)` | Highest | Synthesized interview, meeting, or market artifact with raw `source/` anchor |
| `[source/<shape>/<file>](../source/<shape>/<file>)` | High | Direct quote/metric from raw artifact |
| `[V: <URL or dataset>, YYYY-MM-DD]` | High | Verified web page, SQL/CSV export, or codebase check |
| `(stakeholder-verbal, <name>, YYYY-MM-DD)` | Medium | Spoken hallway/Slack input with no raw transcript |
| `(chat, YYYY-MM-DD)` | Low | Live working-session reasoning in chat |
| `(intuition, PM, YYYY-MM-DD)` | Low | Honest PM hunch — never disguise a hunch as a fake ingestion file! |
| `(industry-knowledge)` | Low | Accepted domain baseline; replace with product-specific data when critical |

**Boundary Rule (`Evidence against` vs. `Open questions / caveats`):**
- If a user, metric, or stakeholder **stated or showed** something that cuts against a hypothesis, it MUST go under `### Evidence against` with its provenance tag.
- Put resulting questions (*"Why did cohort B drop?"*) and sample-size caveats (*"N=2 interviews so far"*) under `### Open questions / caveats` (where provenance tags are not required).

## 2. Relative Path Cheat Sheet (Flattened Layout)
- From `INDEX.md` (root) -> `knowledge/strategy.md`, `hypotheses/foo.md`, `decisions/2026-11-10-bar.md`, `intent/2026-11-10-baz.md`
- From `hypotheses/*.md`, `decisions/*.md`, `stakeholders/*.md`, or `knowledge/*.md` (depth 1) -> `../source/<shape>/<file>.md`, `../ingestion/<shape>/<file>.md`, `../intent/<file>.md`
- From `ingestion/<shape>/*.md` or `knowledge/features/*.md` (depth 2) -> `../../source/<shape>/<file>.md`, `../../hypotheses/<slug>.md`

## 3. The 6-Check Weekly `/review` Protocol
Write findings to `maintenance/YYYY-MM-DD-review.md`:
1. **Stale Knowledge (`> 42 days`):** Files in `knowledge/` untouched while related `ingestion/` or `intent/` files moved.
2. **Stale Evidence:** Market/competitor claims `> 45 days`, user interviews `> 90 days` in fast-moving segments.
3. **Hypothesis & Decision Hygiene:**
   - Active hypotheses with `0` new evidence in `30+` days ("hypothesis theater" -> test this week or park).
   - `Status: decided` records in `decisions/` whose `Review-Date` passed OR whose `What would reverse this` threshold has been hit by recent metrics/interviews (quote contradicting evidence verbatim; ask owner whether to supersede).
   - `Status: pending` decisions open `> 14 days`.
4. **Stakeholder Cadence:** `Influence: high` stakeholders untouched `> 21 days`, or unresolved `Open Asks`.
5. **Additive Synthesis Compression:** Merge duplicate observations in `knowledge/insights.md` with updated `N=` source counts while keeping `## Contradictions` intact.
6. **Shipped Feature Archival:** Features in `knowledge/features/` with `Status: shipped` for `> 90 days` -> extract durable lessons into `knowledge/insights.md` and mark `archived`.
