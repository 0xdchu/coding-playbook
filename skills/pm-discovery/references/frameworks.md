# Customer Discovery & Validation Reference

## 1. Six-Tier Evidence Hierarchy (Strongest -> Weakest)
1. **Tier 1 — Observed Behavior / Pre-payment:** Signed LOI with deposit, paid pilot, live workflow usage log.
2. **Tier 2 — Money Already Spent on Alternatives:** Invoices/subscriptions currently paid to solve the problem.
3. **Tier 3 — Ugly Homegrown Workarounds:** Custom spreadsheets, Python/Zapier glue, hired interns doing manual copy-paste.
4. **Tier 4 — Mom Test Past-Episode Stories:** Specific walkthrough of the last time the problem occurred, with dates and consequences.
5. **Tier 5 — Unprompted Public Complaints:** Specific Reddit, G2, forum, or support-ticket threads naming the exact failure.
6. **Tier 6 — Surveys & Future Promises (Weakest):** *"Sounds great, let me know when you launch!"* -> Treat as `0` WTP evidence.

## 2. Scoring Anchor Guide for the Multiplicative Gate (`1–5`)
- **Frequency:** `1` = yearly/rare | `3` = monthly | `5` = daily or multiple times/week.
- **Intensity:** `1` = mild annoyance | `3` = wastes hours | `5` = loses revenue, compliance penalty, or job risk.
- **Existing Workarounds:** `1` = does nothing / shrugs | `3` = uses generic tool poorly | `5` = maintains complex scripts, multi-tool hacks, or pays agencies.
- **Willingness to Pay:** `1` = expects free | `3` = existing budget line exists | `5` = already spending `>= 3x` your planned price on inferior alternatives.

## 3. Peeling Language Layers in Synthesis
- **Layer 1 — Pablum:** *"We care a lot about team alignment."* -> Discard; probe *"When did alignment break last week?"*
- **Layer 2 — Exaggeration ("Always / Never"):** *"I always waste my whole Monday on reports."* -> Ask *"Open last Monday's calendar/file — when did you start and finish?"*
- **Layer 3 — Dated Reality:** *"Started 8:30 AM pulling 4 CSVs, finished 11:40 AM, CFO found a formula bug at 2 PM."* -> Gold `[V]` signal.

## 4. Pretotype & Lean Experiment Menu (Savoia / Torres)
Match test cost to uncertainty before writing production code:
- **Concierge / Wizard of Oz (1–3 days):** Deliver the outcome manually behind a simple intake form to test real usage & repeat pull (`Value` risk).
- **Painted / Fake Door + Pricing Cliff (1–2 days):** Live CTA or checkout step measuring click-to-intent on real traffic (`Value` + `Viability` risk).
- **5-Task Interactive Prototype (2 days):** Unmoderated/moderated completion test without hints (`Usability` risk).
- **1-Day Spike on Real Customer Data:** Run core pipeline/prompt on 20 messy real inputs (`Feasibility` risk).
