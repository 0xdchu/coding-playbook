# Vertical Slicing, Metrics, Experiments & AI Evals Reference

## 1. The 9 Vertical Story-Slicing Patterns (Walk in Order)
Apply only after confirming the epic passes **INVEST** (especially **Valuable** to a user/operator):
1. **Workflow Steps (Thin End-to-End First):** Build the simplest start-to-finish path skipping optional review/export steps, then add middle steps one slice at a time. *Never build Step 1 in full isolation with nowhere to go.*
2. **Operations (CRUD):** Split *"Manage templates"* into *Read/Use default* -> *Create* -> *Delete* -> *Edit*.
3. **Business Rule Variations:** Ship standard domestic tax/pricing rule first; slice edge exemptions separately.
4. **Data Variations:** Ship UTF-8 CSV first; slice XLSX/JSON or multi-currency later.
5. **Data Entry / UI Complexity:** Ship plain text/paste input first; slice drag-and-drop visual picker later.
6. **Major Effort:** Build the 1st provider/channel end-to-end; slice the 2nd–5th providers once plumbing is proven.
7. **Simple / Complex:** Ship fixed batch size before auto-scaling concurrency.
8. **Defer Performance Optimization:** *"Make it work (<5s)"* -> *"Make it fast (<300ms)"*.
9. **Break Out a Time-Boxed Spike:** Only when technical uncertainty prevents slicing via 1–8. Define the exact question the spike answers and time-box to `<= 1` day.

**Post-Split Waste Check:** After slicing into 5–8 vertical stories, ask: *"Which 2–3 slices represent the low-value 20% we can park right now and still ship a great v1?"*

## 2. North Star Business Games (Amplitude / Huryn)
| Business Game | Customer Value Mechanism | Canonical North Star Examples | Mandatory Counter-Metric |
|---|---|---|---|
| **Attention** | Time & engaged sessions spent | Weekly active engaged minutes / readers | Notification opt-out / churn / low-quality clickbait rate |
| **Transaction** | Completed commercial exchanges | Weekly completed orders / GTV with repeat | Refund / dispute / take-rate margin erosion |
| **Productivity** | High-value work completed faster | Weekly workflows/posts/reports completed successfully | Error/rework rate, p95 latency, heavy-user COGS |

## 3. A/B Experiment Decision Matrix
1. **Sample Ratio Mismatch (SRM) Check:** Expected 50/50 split (`5,000 / 5,000`), observed `5,250 / 4,750` ($\chi^2$ $p < 0.01$) -> **STOP / INVALID** (instrumentation, bot, or redirect bug; ignore lift!).
2. **Primary Up + Guardrail Healthy:** **SHIP** -> log outcome in `knowledge/metrics.md`.
3. **Primary Flat + Guardrail Healthy (Powered):** **KILL / DO NOT SHIP** (avoid complexity tax from zero-value code) unless simplifying tech debt.
4. **Primary Up + Counter-Metric Degraded:** **HOLD / ESCALATE** -> run trade-off memo via `pm-decide`.

## 4. AI Evals Confusion Matrix Calibration
Never trust *"Judge agrees with human 90% of the time"* when failures occur on only 10% of traces (a dummy judge saying `PASS` 100% of the time scores 90%!).
Always measure both:
- **True Negative Rate (Failure Recall):** Out of 30 human-labeled `FAIL` traces, how many did the binary judge catch (`>= 85%`)?
- **True Positive Rate (Pass Precision):** Out of 30 human-labeled `PASS` traces, how many passed without false alarms (`>= 90%`)?
