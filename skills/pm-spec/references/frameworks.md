# Shaping, Scope Hammering & AI Spec Reference

## 1. Breadboarding (`< 10` Moving Pieces — Ryan Singer)
Sketch flows without visual wireframes using three elements:
1. **Places:** Screens, dialogs, CLI commands, emails, or webhooks the user visits.
2. **Affordances:** Buttons, fields, copy, or data readouts available at that Place.
3. **Connection Lines:** How acting on an Affordance moves the user or state to the next Place.
*Test:* Count the moving pieces. If `>= 10`, you have unshaped complexity — cut an entire surface or split the bet before handing to engineering.

## 2. The 4-Question Scope Hammering Checklist
Run every proposed requirement through four blades:
1. **Core Value Blade:** If we shipped tomorrow without this item, would the target user's core pain still be solved? *(Yes -> cut to Out of Scope).*
2. **Baseline Comparison Blade:** Is a simple v1 *worse than what users suffer through today* (spreadsheets / manual copy-paste)? Never compare v1 to a 10-year incumbent's full settings page.
3. **80/20 Edge-Case Cap:** Does this requirement exist for `<20%` of cases (e.g., bulk undo, custom roles, rare file formats)? Replace code with a hard cap or manual fallback in v1.
4. **Delete Whole Surfaces:** Prefer zero settings page (1 smart default) over 6 configurable toggles; prefer CSV export over building a custom analytics builder.

## 3. Extra Spec Requirements When Shaping AI / LLM Features
Whenever a spec invokes an LLM, classifier, or agent loop, add three mandatory items inside **Constraints & Rabbit Holes**:
1. **Expected I/O Dataset (`10–20` rows):** Concrete input + acceptable/unacceptable output examples before writing code.
2. **Accuracy Band -> UX Shape:**
   - `< 85%` reliable: Co-pilot draft / side-by-side suggestion with 1-click edit/reject.
   - `85% – 97%` reliable: Async queue with human approval gate before external action.
   - `> 98%` + bounded blast radius: Autonomous execution with audit log & undo.
3. **Latency & Token Cost Ceiling:** Max p95 latency (seconds) and max token/API spend per run.
