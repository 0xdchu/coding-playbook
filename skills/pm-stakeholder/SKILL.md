---
name: pm-stakeholder
description: "Write the short status update or decision request a stakeholder or owner reads without the chat history: what is done and proven, what is waiting on them, what needs their decision, with options, a recommendation, and the cost of waiting. Use when saying 'status update', 'báo cáo tình hình', 'what do I need to decide', 'summarise where we are', 'ask the owner', or when work is blocked on an owner gate. Routine end-of-task summaries keep the short global format; use this for updates that carry an ask. Do not use for meeting prep or 1-pagers before a call (use pm-memory) or for logging a decision record (use pm-decide)."
---

# /pm-stakeholder — Done, Waiting, Decide

_A stakeholder update is a decision tool, not a diary. One screen, no history needed._

The reader has minutes. Lead with what changed and what you need from them. Put proof next to every "done". Ask each question once, with a default, so a one-word answer is enough.

## Pre-Read & Mode Check
1. Read `INDEX.md`, `stakeholders/<slug>.md` for the reader (how they work, what they dislike), the active `intent/*.plan.md` (its Results and Proof), open tickets, and any `decisions/` the question touches.
2. If grading an existing update, jump to `## Grade Existing Work`. Otherwise run Step 1.

## Step 1: Decide the Kind (≤2 questions, or label assumptions `[I]`)
| Situation | Kind | Shape |
|---|---|---|
| Work finished or paused at a gate | **Status** | Done, waiting, next |
| A choice only the owner can make | **Decision request** | Options, recommendation, cost of waiting |
| Something broke or a promise slipped | **Incident note** | What happened, impact, fix, what stops a repeat |

Ask only: *Who reads this and what can they do in one reply?* and *What deadline matters, if any?*

## Step 2: Build It
1. **Done:** each item = what changed + where to see it (PR, live URL, file) + the check that proves it. Unrun checks are written "not run: <reason>", never skipped.
2. **Waiting:** each item = what is blocked, on whom, since when, and what unblocks it.
3. **Decide:** per question: the question in one sentence, 2–3 options (each with its cost and what it rules out), your **recommendation**, the **default if no answer** (and its date), and the cost of waiting. If the action needs the owner's approval (merge, publish, spend, change a term), the default is always **no action**, never "I will proceed". Do not bundle two decisions in one question.
4. **When the owner answers a decision request,** record it with `/pm-decide` (a `decisions/` record), so the answer does not live only in chat.
5. **Known gaps:** things found on the way that nobody asked for (inconsistent numbers elsewhere, wording that conflicts with a decision). List them as questions, not silent fixes.
6. **Numbers:** every figure carries its tag (`[V]`, `[I]`, `[?]`) and source; unknowns stay `[?]`.

Load [references/update-patterns.md](references/update-patterns.md) for wording patterns and a worked example.

## Hard Guardrails
- **NEVER** call something done without a proof line, or hide a failing check; say what failed and what it means.
- **NEVER** change a decision, price, term, or public claim inside a status note; raise it as a decision request.
- **NEVER** treat silence or an automated message as approval.
- **ALWAYS** match the reader's language, keep it to one screen, and name what you will do next without waiting.

## Deliverable Schema (Do Not Reorder)

```markdown
## <Status | Decision request | Incident>: <topic> (<YYYY-MM-DD>)
**Bottom line:** <one sentence: state of play + what you need>
### Done (with proof)
### Waiting
### Decide (question → options → recommendation → default and date → cost of waiting)
### Known gaps
### Next (what happens without further input)
```

## Grade Existing Work (`1 / 3 / 5` Rubric)

| Criterion | 1 | 3 | 5 |
|---|---|---|---|
| Bottom line | Story told in order | Summary at the end | First line gives state and the ask |
| Proof | Claims only | Some links | Every done item has link and check, unrun checks named |
| Asks | Open-ended questions | Questions with options | One decision each, recommendation, default, date, cost of waiting |
| Honesty | Failures buried | Failures mentioned | Failures, gaps, and unknowns first-class and tagged |
| Length | Needs the chat to follow | Long | One screen, readable cold |

Return the table, total `/25`, and **Top 3 Fixes**.
