---
name: pm-memory
description: "Ingest product artifacts (interviews, meeting notes, market signals, ad-hoc notes) into the durable Markdown product brain, prepare stakeholder 1-pagers before meetings, or run weekly drift sweeps. Use when saying 'ingest this', 'save to product brain', 'prep for meeting with X', 'run weekly PM review', or '/pm-memory'. Do not use when writing a status update or decision request for the owner (use pm-stakeholder) or when writing a feature PRD from scratch (use pm-spec) or scoring a roadmap (use pm-prioritize)."
---

# /pm-memory — Product Brain Ingestion, Prep & Weekly Sweep

_Adapted from `phuryn/pm-brain` (MIT), hardened with flattened paths and deterministic `sync-index`._

Maintain one plain-Markdown source of truth across sessions: raw immutable artifacts land in `source/`, tagged 1-to-1 syntheses land in `ingestion/`, and recurring/load-bearing signals propagate into `knowledge/`, `hypotheses/`, `decisions/`, and `stakeholders/` with strict provenance.

## Pre-Read & Context Budget
1. Read `INDEX.md` first, then open only the 1–3 target files relevant to the artifact or person.
2. Never recursively read all historical `source/` or `ingestion/` files.
3. Load [references/schemas-and-sweep.md](references/schemas-and-sweep.md) when propagating across entities or running a `/review` sweep.

## Step 1: Route the Memory Operation

| User Intent | Play | Writes Files? | Chat Output Shape |
|---|---|---|---|
| Feed transcript, meeting note, Slack paste, competitor signal, or ad-hoc note | **Play A: Ingest & Propagate** | Yes (`source/` -> `ingestion/` -> durable layer + `sync-index`) | Type A: 3–5 bullet routing receipt |
| Prepare for a 1:1, customer call, or exec review | **Play B: Stakeholder / Meeting Prep** | **No** (strictly read-only) | Type B: 1-page prep brief in chat |
| Check brain health, stale evidence, or drift before a big call / Friday sweep | **Play C: 6-Check Drift Review** | Yes (`maintenance/YYYY-MM-DD-review.md`) | Type A/B: concise drift report + decisions needing owner call |

## Step 2: Execute the Selected Play

### Play A — Ingest & Propagate (`source -> ingestion -> durable`)
1. **Classify shape:** `interviews` | `meetings` | `market` | `adhoc` (route `adhoc` in the same session; never leave unrouted dumps).
2. **Immutable raw copy:** Save verbatim input to `source/<shape>/YYYY-MM-DD-<slug>.md` **before** summarizing. Never edit existing `source/` files.
3. **1-to-1 tagged synthesis:** Write `ingestion/<shape>/YYYY-MM-DD-<slug>.md` linking to `../../source/<shape>/YYYY-MM-DD-<slug>.md`. Label every extracted point `[Observation]`, `[Interpretation]`, `[Hypothesis]`, `[Decision-Candidate]`, or `[Assumption]` with speaker + date.
4. **Propagate with Promotion Bar:**
   - Update `hypotheses/<slug>.md` (`### Evidence for` or `### Evidence against`) with `[ingestion/<shape>/YYYY-MM-DD-<slug>.md](../ingestion/<shape>/YYYY-MM-DD-<slug>.md)`. Remember: external counter-signals go in `Evidence against`, while resulting "why?" questions go in `Open questions / caveats`.
   - Promote to `knowledge/insights.md` (`## Active themes` or `## Contradictions`) when supported by `2+` independent sources; preserve minority dissent!
   - Log new commitments in `decisions/YYYY-MM-DD-<slug>.md` as `Status: pending` unless explicitly decided by the owner.
   - Update `stakeholders/<slug>.md` (`Last-Touched`, concerns, open asks) if people were involved.
5. **Sync & Validate:** Run `python3 scripts/pm_workspace.py sync-index && python3 scripts/pm_workspace.py validate-brain`.
- **Done when:** Both commands exit `0` and chat displays a tight routing receipt.

### Play B — Meeting / Stakeholder Prep (Read-Only)
1. Read `stakeholders/<slug>.md`, `decisions/INDEX.md` (decisions since `Last-Touched`), and relevant `hypotheses/`.
2. Flag if a high-influence stakeholder has `Last-Touched` older than `21` days.
3. Output a 1-page brief: *Incentives*, *Unresolved Concerns*, *Open Asks*, *Decisions Since Last Touch*, and *3–5 Sharp Questions*.
- **Done when:** Read-only brief delivered with cited links and zero file mutations.

### Play C — 6-Check Drift & Hygiene Sweep
Run the 6 checks in [references/schemas-and-sweep.md](references/schemas-and-sweep.md): (1) Stale knowledge (`>42d`), (2) Stale evidence (`market >45d`, `interviews >90d`), (3) Hypothesis & decision hygiene (triggered reversal conditions, `pending` decisions `>14d`, zero-evidence active bets `>30d`), (4) Stakeholder cadence (`high` influence `>21d`), (5) Synthesis compression (preserving dissent), and (6) Post-launch archival (`shipped >90d`).
- Write `maintenance/YYYY-MM-DD-review.md`; quote contradicting signals verbatim with links; **never** auto-flip `decided` status without owner approval.
- **Done when:** Review log saved and `validate-brain` passes.

## Key Tradeoffs
- **Immediate Promotion vs. Noise Filtering:** Promoting every single comment into `knowledge/` creates bloat; dropping single anomalies loses early warning signals. *Record 1-off signals in `hypotheses/` (`Evidence for/against`), and promote to `knowledge/insights.md` only at `>=2` independent sources.*
- **Correlational Analytics vs. Causal Validation:** A single dashboard dip or survey is correlational. *File single snapshots as watch items; require causal triangulation before bumping hypothesis confidence.*

## Hard Guardrails
- **NEVER** modify or overwrite an existing file in `source/`.
- **NEVER** write an evidence bullet in `hypotheses/`, `decisions/`, or `knowledge/insights.md` without one of the 7 canonical provenance patterns enforced by `scripts/pm_workspace.py`.
- **NEVER** overwrite `knowledge/strategy.md` or mark a `decided` record `superseded` without asking the owner first.

## Deliverable Schema (Chat Receipt for Play A)

```markdown
### Brain Ingestion Receipt (`YYYY-MM-DD`)
- **Raw Anchor:** `source/<shape>/YYYY-MM-DD-<slug>.md`
- **Synthesis:** `ingestion/<shape>/YYYY-MM-DD-<slug>.md`
- **Propagated Updates:** <list updated hypotheses, insights, stakeholders, or pending decisions>
- **Surfaced Tensions / Contradictions:** <any conflict with existing strategy or decisions, or "None">
- **Index & Validation:** `sync-index` OK | `validate-brain` OK
```

## Grade Existing Work (`1 / 3 / 5` Rubric)

| Criterion | 1 (Broken Memory) | 3 (Partial) | 5 (Durable Audit Trail) |
|---|---|---|---|
| Raw Source Preservation | Summarizes in place; loses raw quotes | Saves notes inconsistently | Verbatim immutable file in `source/` before synthesis |
| Provenance Completeness | Untagged claims in hypotheses/decisions | Informal citations | 100% provenance tags passing `validate-brain` |
| Dissent & Counter-Evidence | Deletes/ignores contradicting user data | Hides counter-data in caveats | Logs counter-signals in `Evidence against` & `Contradictions` |
| Promotion Discipline | Dumps every 1-off chat into `knowledge/` | Occasional noise in `insights.md` | Strict `>=2` independent-source bar for durable `knowledge/` |
| Index & Link Integrity | Broken `../` links; stale `INDEX.md` | Manual index edits with drift | Clean flattened links + `sync-index` exit `0` |

Return the table, total `/25`, and **Top 3 Fixes**.
