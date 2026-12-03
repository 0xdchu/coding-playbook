status: shipped (PR #61) # draft → planned → building → verified

# Plan: dark factory batch 4 (CPB-27)

Plane CPB-27. Intent: `2026-12-03-dark-factory-batch-4.md`. Approved with the owner's go-ahead ("tiếp tục batch 4", one-prompt run). Fresh reader run; its guesses are settled in the intent (which paths, `/tmp`, process namespace, probe each wake, command name, what counts as eligible).

## Files
`hooks/loop/loop-wake.py` (sandbox helpers, probe at each wake, the session wrapped, `sandbox-probe`, self-test), `tools/df-compare.py` (`--ready`, self-test), `CLAUDE.md`, `README.md`, `docs/internals.md`, `docs/map/**`.

## Risks
- Systemd sandbox properties (`ProtectSystem`, `ProtectHome`) were tried first and do nothing in a user unit on this machine (a write to the home folder succeeded); `bwrap` is used and a probe at each wake proves it works here, so a silent no-op cannot pass.
- A woken session needs a place the list does not allow: checked by running a real `claude -p` inside the sandbox (exit 0, it wrote its own session files); the plan's list is `~/.claude`, `~/.claude.json`, `~/.cache`, the work tree and the shared git folder. A repo whose session needs more (another tool's cache) fails with a write error, never silently; widen the list in `allowed_paths`.
- The CI runner may have no usable `bwrap`: the self-test uses a fake `bwrap` for the wake logic and runs the real probe only where `bwrap` works (a note says when it does not).
- A fake `bwrap` hides a real difference: the real probe and the real `claude -p` run by hand cover that.
- `--ready` read as approval: its line says it counts a `Revert` naming the PR only; a fix-forward or unnamed revert is not seen.

## Design
Not needed: one hook edited and one flag added.
- `allowed_paths(cwd)`: the work tree, `git rev-parse --git-common-dir`, `~/.claude`, `~/.claude.json`, `~/.cache`; missing ones left out.
- `sandbox_cmd(allowed, command)`: `bwrap --ro-bind / / --dev /dev --proc /proc --tmpfs /tmp --unshare-pid --die-with-parent` then `--bind p p` for each allowed path (after the tmpfs), `--`, the command. `LOOP_WAKE_BWRAP` names another program (tests).
- Probe: creates a folder inside `~/.claude` and one in `~/`, and a file in the real `/tmp`; inside the sandbox it writes to the first, tries the second, and looks for the third; ok only when the first write landed, the second did not and the third is invisible; scratch removed.
- `LOOP_WAKE_SANDBOX=off` skips both the probe and the wrapping; wake lines say `sandbox off`.

## Tasks

### T1 (main) sandbox for woken sessions
- allow: `hooks/loop/loop-wake.py`
- check: `python3 hooks/loop/loop-wake.py --self-test`

### T2 (main) readiness check
- allow: `tools/df-compare.py`
- check: `python3 tools/df-compare.py --self-test`

### T3 (main) wiring and docs
- allow: `CLAUDE.md` `README.md` `docs/internals.md` `docs/map/**`
- check: `python3 maint/check.py`

## Proof

1. `python3 hooks/loop/loop-wake.py --self-test`: a woken session runs through `bwrap` with `--ro-bind / /`, `--unshare-pid`, an empty `/tmp`, and binds for the work tree, its shared git folder and `~/.claude` only; a probe that fails (`bwrap` failing, or not installed) means no wake, no reservation and a line saying why; `LOOP_WAKE_SANDBOX=off` wakes without `bwrap` and every would-wake and woken line says `sandbox off`; two mutations (no wrapping, no probe gate) make it fail. (O1, O2)
2. `python3 hooks/loop/loop-wake.py sandbox-probe` on this machine runs the real `bwrap`: exit 0, writes outside the allowed places refused, scratch folders removed; the self-test runs the same where `bwrap` works. A real `claude -p` inside the sandbox exits 0. (O1, O3)
3. `python3 tools/df-compare.py --self-test`: 200 eligible PRs with 0 or 1 reverted is ready (exit 0), 2 reverted, 199 PRs and no merged PRs are not (exit 1), no repo scanned is exit 2; `--ready` on this machine's data prints the counts. (O4)
4. `python3 maint/check.py` passes; `python3 tools/sdlc-check.py map .` reports 0 gaps and the install proof `HOME=$(mktemp -d) python3 maint/install.py --settings` then `--check` exits 0. (O1, O2, O3, O4)

## Result
1. PASS (after review round 1: the work tree is the run's `top`, the unit gets the sandbox setting by `--setenv`, a tree holding the home folder fails the probe, the fake `systemd-run` now hides `LOOP_WAKE_*` as a real unit does, the bind list is asserted exactly), `loop-wake.py --self-test`: the session and the probe each ran through `bwrap` with `--ro-bind / /`, `--unshare-pid`, `--tmpfs /tmp` and binds for the work tree, its git folder and `~/.claude` only; a failing probe and no `bwrap` gave no wake and no reservation, with the reason; `LOOP_WAKE_SANDBOX=off` woke without `bwrap` and said `sandbox off` (also on a dry run). Mutations by hand: no wrapping, and no probe gate, each fail the self-test.
2. PASS, `sandbox-probe` on this machine: `PASS: sandbox-probe, writes inside work, writes outside are refused, /tmp is empty`; the self-test's real-bwrap case passes here and leaves no scratch folders; a real `claude -p` (haiku, $0.007) inside the sandbox exited 0.
3. PASS, `df-compare.py --self-test` (200 with 0 or 1 reverted ready; 2 reverted, 199 PRs, none merged not ready; no repo exit 2); `--ready` here: 200 eligible, 0 reverted, 0.00 %, READY.
4. PASS, `maint/check.py`, `sdlc-check.py map .` 0 gaps, scratch-HOME install then `--check` exit 0.

