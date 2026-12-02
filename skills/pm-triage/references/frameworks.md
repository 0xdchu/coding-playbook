# Comprehension & Request Triage Reference

## 1. The 4 Layered Jobs of Any Product Brief
Read every substantial request at four altitudes before writing a single requirement:
1. **Explicit Task:** What concrete artifact is requested (1-pager, `intent/` spec, roadmap)?
2. **Evaluation Job:** What judgment is the owner or stakeholder actually testing (scope discipline, commercial math, technical realism)?
3. **Operator Altitude:** Answer as the accountable PM making trade-offs with scarce engineering weeks — never as a neutral summarizer listing pros and cons without a call.
4. **Defence Job:** Whose sharpest objection must this survive ( skeptical tech lead on latency/complexity, founder on ROI/speed, legal/ops on risk)?

## 2. Seven Function Tests (Anti-Literalism Checks)
Run silently before outputting any scoping digest or spec:
- **Function Test:** If asked to *"weigh cost, migration effort, and UX"*, did we identify the **decisive criterion** that breaks the tie, rather than writing three disconnected paragraphs or averaging arbitrary `1–5` numbers?
- **Label Test:** Could a generic template pass this section by swapping product nouns? If yes, rewrite with domain-specific mechanics.
- **So-What Test:** Every cited fact `[V]` must connect to a concrete product or scope consequence.
- **No-Faking Test:** Admitted `[?]` unknowns beat invented numbers every time.
- **De-Bias Test:** Read the user's or requester's evidence on its own terms before mapping it onto a pet feature already on the roadmap.
- **Scope-Drift Test:** Verify deep work still answers the central question asked, not an adjacent tangent.
- **Sticky-Note Brevity:** Keep Must-Have scope items to `4–8` concrete words each; bloat hides ambiguity.

## 3. Supporting-Context Quarantine Rules
When a folder or prompt mixes a primary brief with Slack threads, meeting notes, or old PRDs:
1. Declare the **single Primary Document**.
2. Use secondary notes only to inform stakeholder concerns (`Defence Job`) and constraint checks, tagging them `(context: <file/person>)`.
3. Never let a casual verbal comment silently override an explicit goal or non-goal; surface the conflict in **Surfaced Contradictions** for the owner's call.

## 4. Good vs. Bad Triage Examples
- **Bad (Specification Literalism):**
  > *"Sales asked for a custom enterprise dashboard with 12 chart types by Friday. Here is a 12-widget PRD."*
- **Good (Operator Triage):**
  > *"Literal ask: 12-chart custom dashboard. Underlying JTBD: Prospect Acme's VP Ops needs weekly seat-utilization proof to renew on Friday (`[V: sales call note]`). Building dashboards violates our Q4 Non-Goal (`knowledge/strategy.md`). Fastest slice: ship a 1-click CSV + summary email digest in 1 day, validate which 2 metrics Acme actually opens, then revisit UI."*
