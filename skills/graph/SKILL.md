---
name: graph
description: Draw how a system works as one offline HTML diagram - numbered sequence diagrams (who calls whom, in order, with alt, loop, par frames, webhooks and replies) and flowcharts with decisions and loops - where every step is checked against declared links and cited code lines. Use when asked for a sequence diagram, a user flow, a request flow, a flowchart, or "draw how X works".
---

# /graph

Turn a description or a codebase into a diagram a person can trust: each arrow either matches a link you declared (with the code lines that make it) or is marked external. The script checks the diagram before it draws it and refuses one that breaks a rule.

Scripts: `python3 ~/.claude/skills/graph/scripts/graph.py` (below: `graph.py`). Standard library only, no network; the HTML it writes loads nothing from outside.

## 1. Pick the kind
- **sequence**: several parties exchange messages in order (a purchase, a login, a webhook, a job run). Use fragments for conditions and repeats.
- **workflow**: one actor moves through steps and decisions (onboarding, a pipeline, a review loop).
If the request covers both, draw two files.

If the job is to design or review a product user flow to ISO/WCAG, use `userflow` first; use this skill to render the checked flow as an offline HTML diagram.

## 2. Gather the facts before drawing
- In a repo: find each interaction in the code and note `path` and `line` for it. Do not draw a call you cannot point to unless an external party (a person, a third-party service) makes it.
- From a description only: draw what was said; mark people and outside services `external: true`; cite nothing.
- Something not built yet (a PRD, a spec, the next sprint): mark each new participant, edge or node `planned: true`. A planned item cites nothing (one with `sources` is an error), an edge touching a planned participant must be planned too, and the page draws them purple dotted and counts them. Drop `planned` once the code exists and cite it.
- From a code-graph tool that prints a call trace as JSON (`paths[0].steps[]` with `from_name`, `from_file`, `from_line`, `to_name`, `to_file`, `to_line`, `provenance`, `site_file`, `site_line`): `graph.py from-trace trace.json -o diagram.json` gives a starting sequence; edit labels so a person can read them.

## 3. Write the IR (JSON)
Sequence:
```json
{"kind": "sequence", "title": "User flow",
 "participants": [{"id": "buyer", "label": "Buyer", "external": true},
                  {"id": "pay", "label": "Payments", "external": true},
                  {"id": "api", "label": "API"},
                  {"id": "db", "label": "Database"}],
 "edges": [{"from": "api", "to": "db", "label": "write", "sources": [{"path": "src/orders.py", "line": 42}]}],
 "steps": [{"from": "buyer", "to": "api", "label": "click buy"},
           {"from": "pay", "to": "api", "label": "webhook: paid", "kind": "async", "emphasis": true},
           {"fragment": "alt", "branches": [
              {"label": "new buyer", "steps": [{"from": "api", "to": "db", "label": "write user + ticket"}]},
              {"label": "known buyer", "steps": [{"from": "api", "to": "db", "label": "add ticket"}]}]}]}
```
- `edges` is the model: declare each link your code makes once, with `sources`, including calls to outside services. A step must match an edge (either direction; the reverse is drawn as a reply) unless it starts at an `external` party (a click, a webhook arriving: nothing more to mark, even toward another external party) or is `kind: "self"`. A step an external party starts never matches an edge the other way: a webhook is not the reply to your call. Mark a step `external: true` only when your side makes it but no code of yours does (a person clicking in an admin page, a hosted form).
- When two parties have several links (two different calls), give each edge an `id` and pick it on the step with `"edge": "<id>"`; otherwise a step takes the first matching edge.
- Step `kind`: `call` (default), `call-return` (return drawn for you, with no label), `async` (dashed: events, webhooks, queues), `reply`, `self` (a party working on its own: from = to). To give a return a label, write it as its own `reply` step (callee to caller, over the declared edge); it takes its own number.
- Fragments: `opt`, `loop`, `break` take `label` and `steps`; `alt` and `par` take `branches` (two or more, each `label` and `steps`). Nest freely, but not `par` directly in `par`.
- Numbers are given for you: `1, 2, 3`; inside fragment 3: `3.1, 3.2`. `number` overrides a shown number (no duplicates).
- `note` (shown in the walkthrough panel) and `emphasis` (accent colour) on any step. Emphasise one or two steps at most.
- `label` is for the person who owns the system, in everyday words ("save the order"); `dev_label` on a participant, step or node is the technical name (`POST /api/orders`, `db.insert`). When any `dev_label` is given the page holds a second drawing, laid out and checked on its own, and `D` switches between them.

Drawing well (a full example: `examples/connect-exchange.json`):
- Draw only what your system takes part in. A step between two external parties (a person acting on an exchange) is a long arrow across every lifeline between them; say it in `subtitle` as a precondition instead.
- Order `participants` so the parties that talk most sit next to each other. An arrow crosses every lifeline between its ends, and the layout check only refuses routes through a box, not across lifelines.
- Put a short failure exit in a `break` (not an `alt` that holds the whole happy path): the happy path then keeps flat numbers (5.1, 5.2, then 6, 7), where inside an `alt` it would be 5.3, 5.4.
- Draw a background job (a timer, a poll) as a `loop` after the user's path, or in a file of its own.

Workflow:
```json
{"kind": "workflow", "title": "Onboarding",
 "nodes": [{"id": "a", "label": "1. Sign up", "detail": "name + website", "shape": "start"},
           {"id": "q", "label": "Can it connect?", "shape": "decision"},
           {"id": "y", "label": "Write via API"}, {"id": "n", "label": "Paste JSON"},
           {"id": "r", "label": "Review", "sources": [{"path": "app/review.py", "line": 10}]}],
 "links": [{"from": "a", "to": "q"}, {"from": "q", "to": "y", "label": "Yes"},
           {"from": "q", "to": "n", "label": "No"}, {"from": "y", "to": "r"}, {"from": "n", "to": "r"}]}
```
- `shape`: `start`, `step` (default), `decision`, `end`. Every link out of a decision has a label; a decision has two or more. Every node is reachable from a start node. A link back to an earlier node is a loop and is routed outside. `"direction": "right"` lays it out left to right.

Every field (`?` = optional). Any other field, a `null` value or a key given twice is an error, reported with its JSON path:
- top level: `kind`, `title`, `subtitle?`, `theme?` (`dark` | `light`), `direction?` (`down` | `right`, workflow only).
- participant: `id`, `label`, `external?`, `sources?`, `planned?`, `dev_label?`.
- edge: `from`, `to`, `id?`, `label?`, `provenance?` (`proven` | `heuristic`: a link guessed rather than read in the code; drawn grey dashed as unproven), `sources?`, `planned?`.
- step: `from`, `to`, `label`, `kind?`, `note?`, `emphasis?`, `external?`, `number?`, `edge?`, `dev_label?`. Fragment: `fragment`, `label`, `steps` or `branches` (as above); at most 32 levels deep.
- node: `id`, `label`, `detail?`, `shape?`, `note?`, `sources?`, `planned?`, `dev_label?`. Link: `from`, `to`, `label?`.
- source: `path` (relative to the repo root), `line`, `end_line?`, `label?`, `pin?` (written by `graph.py repin`; never by hand).

## 4. Check, then draw
```
graph.py validate diagram.json [--repo-root <repo>] [--json]
graph.py render diagram.json -o diagram.html [--repo-root <repo> [--changed-since <rev>]] [--theme dark|light]
graph.py repin diagram.json --repo-root <repo> -o diagram.json [--accept-changed]
```
- With `--repo-root`, every cited `path:line` must exist inside that repo; secret-shaped files (`.env*`, keys, `secrets/`) are refused. In the code snippets, a line that may hold a secret (a token or key shape, or a line naming a password, token, secret, key or auth next to any value) is shown as `[line hidden: may hold a secret]`; the citation stays and is still checked. Harmless lines are hidden this way too; that is intended. A secret with neither a secret-like name nor a known shape (a password passed as a plain argument, `login("admin", "…")`) can still show: do not cite such a line. An edge from an internal party without sources is drawn grey dashed as unproven and warned about. Without `--repo-root` nothing is checked against code: there is no such warning, so say in the hand-over that nothing was verified.
- `render` validates first and refuses a diagram with errors, including layout errors (a route through a box, labels on top of each other).
- Fix every error. Fix warnings unless you can say why one stays, and say it.
- The panel's count line reads "N unproven edges" only when a repo root was given. Without `--repo-root` it reads "not checked against code" and no step is drawn unproven: nothing was compared with the code.
- Pins keep citations honest when the code moves on. Once a diagram validates with a repo root, run `repin` (it may write over its input): each source gets a `pin`, a hash of every cited line in its range, stripped of surrounding spaces (a line that may hold a secret is hashed as the placeholder, so no code and no secret goes into the JSON). Later, with `--repo-root`: lines that only moved are an error, `source-moved` ("now at line N"); `repin` moves the citation. A move is followed only for a range of at most 50 lines with one shown line of 16 or more non-space characters: a hidden line or a short one (`return None`, `}`) has twins elsewhere, so when it no longer matches it is a `source-changed` warning: for a short line it names up to three nearest lines holding the same text, for a hidden line none (where it went cannot be told). Fix the line by hand (do not `--accept-changed` a citation you have not checked). Lines that changed are a warning, `source-changed`, and the page marks the step "cited code changed since pinned": read the code, fix the step if it no longer holds, then `repin --accept-changed`. A range found at two places is an error to fix by hand. `repin` refuses a diagram with any other error and writes nothing.
- `--changed-since <rev>` (needs `--repo-root`, a git repo) draws green every step or node whose cited lines are in `git diff <rev>` (staged, unstaged, and untracked files as wholly new), and counts them: "what this change touched". Use it after a piece of work, with the branch's base (`main`) or the commit before it. Steps whose code changed but that cite nothing stay uncoloured, so say which steps cite nothing.

## 5. Hand it over
Give the path of the HTML file. In it: `←`/`→` walk the steps one by one with notes and code snippets, `T` switches dark/light, `E` exports the SVG, `D` switches to the developer labels when there are any. Say which steps are external, unproven or planned, so the reader knows what was not checked against code, and with `--changed-since` which steps changed.
