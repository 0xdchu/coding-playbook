---
name: pm-triage
description: "Decode ambiguous product requests, stakeholder pings, RFPs, or briefs to expose underlying intent, hidden trade-offs, and shallow literalism traps before starting work. Use when receiving a vague feature request, executive escalation, board/client brief, or saying 'triage this request', 'comprehend first', 'what are they really asking', or 'decode this brief'. Do not use when ingesting raw interview transcripts into memory (use pm-memory) or slicing an already-approved spec (use pm-execution)."
---

# /pm-triage — Intent Comprehension & Request Decoder

_Adapted from `ertlgit/pm-skills-lab` (`comprehend-first`, MIT) and clean-room stakeholder request triage._

Stop specification literalism (satisfying the surface words of a prompt while missing its actual business job). Read existing context first, separate the literal ask from the underlying Job-to-be-Done, surface shallow traps, and confirm reading on high-stakes briefs before drafting long deliverables.

## Mode & Memory Pre-Read
1. If working inside a PM Brain, read `INDEX.md`, `knowledge/strategy.md` (especially **Explicit Non-Goals**), `decisions/INDEX.md`, and `stakeholders/<sender>.md` if the requester is known.
2. Read any attached brief, Slack thread, ticket, or doc completely; never re-ask facts already stated.
3. **Mode check:** If the user asks to critique an existing intake/scoping response, jump to `## Grade Existing Work`. Otherwise run Step 1.

## Step 1: Classify the Input & Route the Play

| Input Signal | Play | Gate Behavior |
|---|---|---|
| 1-line Slack ping, sales escalation, or "build X feature" | **Play A: Incoming Request Decoder** | Output decoded brief + recommended reply immediately; ask `<=2` questions only if blocked. |
| Multi-part strategy prompt, PRD brief, RFP, or board ask | **Play B: Full Comprehension Gate** | Output `<=15`-line Terminal Digest + `<=3` work-changing questions, then **STOP** for confirmation. |
| Conflicting stakeholder notes attached to a primary brief | **Play C: Quarantined Context Audit** | Keep primary brief authoritative; isolate external notes to `Defence` & `Contradictions`. |

Load [references/frameworks.md](references/frameworks.md) for the 4 Layered Jobs, 7 Function Tests, and Supporting-Context Quarantine rules.

## Step 2: Execute the Selected Play

### Play A — Incoming Request Decoder (Fast Triage)
1. **Literal Ask vs. Underlying JTBD:** State what they asked for ("add PDF export") vs. the outcome they actually need ("share weekly metrics with non-logged-in CFO").
2. **Sender & Strategy Check:** Check sender stakes/incentives and test against `knowledge/strategy.md` Non-Goals and `decisions/INDEX.md` (`CONFLICT` / `CONSTRAINT` / `CLEAR`).
3. **Must-Haves vs. Success Criteria:** Separate *what goes in the box* (scope) from *the ruler they judge it by* (latency, adoption, deal size).
4. **Recommended Reply:** Draft a calm, operator-altitude 3–5 sentence response accepting the problem while keeping solution space open.
- **Done when:** Underlying JTBD, strategy fit, and draft reply are explicit.

### Play B — Full Comprehension Gate (Anti-Literalism Hard Stop)
1. Analyze each major prompt/brief requirement across **4 Layered Jobs**: *Explicit task*, *Evaluator test*, *Operator altitude*, and *Skeptical defence*.
2. Flag **Shallow Literalism Traps** (`Says X — actually asks Y`, e.g., *"weigh cost, speed, and quality"* asks for a decisive criterion, not three equal bullet lists).
3. Tag baseline facts `[V]`, inferences `[I]`, and decision-changing unknowns `[?]`.
4. Emit the **Comprehension Digest (`<=15` lines)** and **halt** until the owner confirms or edits the reading.
- **Done when:** Digest exposes every hidden trade-off and asks `<=3` high-leverage questions.

### Play C — Quarantined Context Audit
1. Name the single **Primary Document**; treat Slack threads/side notes strictly as supporting context `(context: <source>)`.
2. Never let side notes silently rewrite the Primary Document's core goal; list every clash explicitly under **Surfaced Contradictions**.
- **Done when:** Contradictions are surfaced rather than smoothed over.

## Key Tradeoffs
- **Hard-Stop Gate vs. Immediate Draft:** Stopping on every small prompt creates friction; drafting immediately on a 5-page ambiguous brief wastes hours on hollow prose. *Use Hard-Stop on multi-hour specs/strategy; decode + draft directly on small pings.* **Default:** Hard-stop whenever `>=2` plausible readings lead to different architectures or bets.

## Hard Guardrails
- **NEVER** narrate options from the sidelines like a consultant ("One might consider..."); write from the **operator seat** making the call.
- **NEVER** invent fake specificity to hide missing facts — mark `[?]` and state what closes the gap.
- **ALWAYS** check `decisions/INDEX.md` and `knowledge/strategy.md` Non-Goals before agreeing to scope.

## Deliverable Schema (Do Not Reorder)

```markdown
## Comprehension & Triage Digest
- **Primary Source & Requester:** <doc/sender + role/stakes>
- **Literal Ask vs. Real JTBD:** Says "<X>" -> Actually needs "<Y>"
- **Strategy & Decision Check:** `CLEAR` | `CONSTRAINT (<link>)` | `CONFLICT (<link>)`

### Shallow Traps to Avoid
- <Trap 1: surface reading vs. required analytical function>

### Must-Haves vs. Success Ruler
- **In the box (Scope):** < concise 4-8 word bullets >
- **Ruler (Success criteria):** < measurable check >

### Blocking Unknowns (`<=3`)
1. `[?]` <Question> — *Changes:* <how the answer alters the build/plan>

### Next Step
<Either Draft Stakeholder Reply (Play A) OR "Confirm or correct this reading before I draft the deliverable" (Play B)>
```

## Grade Existing Work (`1 / 3 / 5` Rubric)

| Criterion | 1 (Hollow / Literal) | 3 (Partial) | 5 (Operator Bar) |
|---|---|---|---|
| Problem vs. Solution Separation | Accepts feature order verbatim | Notes user goal vaguely | Cleanly separates literal feature ask from causal JTBD |
| Shallow Trap Detection | Mirrors prompt headings mechanically | Spots 1 obvious ambiguity | Exposes `Says X -> Asks Y` traps and names decisive criteria |
| Epistemic Honesty | Invents numbers/assumptions silently | Mixes facts and guesses | Tags `[V]`/`[I]`/`[?]` cleanly; zero fabricated premises |
| Strategy & Decision Alignment | Ignores Non-Goals and past decisions | Mentions strategy generically | Explicitly checks `strategy.md` Non-Goals and `decisions/` |
| Altitude & Actionability | Passive analyst summary; 10+ questions | Acceptable tone, too many questions | Operator-in-seat stance; `<=3` decision-changing questions |

Return the table, total `/25`, and **Top 3 Fixes**.
