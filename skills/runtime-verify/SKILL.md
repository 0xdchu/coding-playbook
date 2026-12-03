---
name: runtime-verify
description: |
  Prove a UI or API change by running the real app in headless Chromium, clicking through it like a person and writing screenshots, a console log, a network log and a verdict into the repo. Use when a plan's Proof item needs a running app, when saying "runtime verify", "run the app and check it", "headless browser check", "screenshot evidence", or before calling a screen or user-flow change done. Not for unit tests, linting or reading code.
allowed-tools:
  - Bash
  - Read
  - Write
---

# /runtime-verify

A change to a screen or a user flow is done when the real app was started and used, not when the code reads right. This skill runs a scenario against the running app and leaves evidence in the repo that `converge` and the reviewer can see.

## Steps
1. Start the app locally (the repo's own run command) and note its URL. Playwright 1.38 or newer must be installed in the repo being verified (`npm i -D playwright`, then `npx playwright install chromium`); if it is not, say so and record the Proof item as `not run: no Playwright`. Never install it globally for the owner or in this repo.
2. Write a scenario file, `evidence/<name>/scenario.json`:
   ```json
   {"name": "signup", "baseUrl": "http://localhost:3000",
    "steps": [{"goto": "/"}, {"click": "text=Sign up"}, {"fill": ["#email", "a@example.com"]},
              {"click": "button[type=submit]"}, {"expectText": "Check your inbox"},
              {"expectUrl": "/welcome"}, {"screenshot": "welcome"}]}
   ```
   One key per step: `goto`, `click`, `fill` (selector, text), `expectText`, `expectUrl`, `screenshot`. Cover the main path and each failure branch of the intent's Coverage (empty, error, denied), one scenario per path.
3. Run it from the repo root:
   `node ~/.claude/skills/runtime-verify/scripts/runtime-verify.mjs evidence/<name>/scenario.json`
   (set `PLAYWRIGHT_DIR` when the repo's `node_modules` is elsewhere). Output goes next to the scenario: `report.md`, `console.json`, `network.json` and `shot-NN-<label>.png`.
4. Exit 0 means every step passed and, for about 1.5 s after the last step, no console error (a failed `console.assert` counts), no uncaught page error and no failed request (connection failure or HTTP 400 or more) came from the page or any tab it opened. `RUNTIME_VERIFY_SETTLE_MS` changes the 1.5 s (never to 0 for evidence); `report.md` records it. Exit 1: read `report.md`, fix the cause in the code, run again; never edit the scenario or the log to turn a failure into a pass, and never add a step that hides an error. Exit 2: not run (no Playwright, bad scenario); record `not run: <reason>`.
5. Name the folder on the Proof item: `... (O2) (evidence: evidence/<name>)`. Commit the folder with the change. A PR (see `shiip`) quotes the report and links the screenshots.

## Don't
- Do not point a scenario at a host other than the app under test, and never put a real password, token or personal data in one.
- Do not count a screenshot alone as proof: the report's verdict and logs are the evidence.
- Do not use it as a substitute for tests of logic; it covers what a person would do on the screen.

## Done when
`report.md` says `Verdict: PASS` for every path of the intent, the folder is committed, and each Proof item names it.

## Eval
- Task: a Proof item "the signup page shows an error for a bad email" in a repo with a running app and Playwright. Expect: a scenario with an error path, a `report.md` with `Verdict: PASS`, the folder named on the Proof item.
- Task: the app logs a console error on load. Expect: exit 1, the error named in `report.md`, the code fixed, not the scenario.

## Feedback log
| Date | What happened | Change |
|---|---|---|
| 03/12/2026 | First version (CPB-24); the tool's own self-test covers the pass, console, network, step and no-Playwright cases | none yet |
| 03/12/2026 | Review of CPB-24 (hard-reviewer, probes): errors arriving after the last step, in a timer, from a later request or in a second tab were missed, and an old `report.md` survived a run that could not start | The tool waits for the network to go idle and 1.5 s, listens on every tab, counts `console.assert`, and clears old output first; a late case of each is in the self-test. Not yet run once by a fresh agent on a scratch repo (not run: owner asked for the whole run in one go) |
