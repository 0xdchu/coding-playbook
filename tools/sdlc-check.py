#!/usr/bin/env python3
"""Checks the sdlc chain's artifacts (APS-51).

    python3 tools/sdlc-check.py clarify <intent.md>
    python3 tools/sdlc-check.py analyze <plan.md>
    python3 tools/sdlc-check.py converge <plan.md> [--base <ref>] [--checks]
    python3 tools/sdlc-check.py map <repo>
    python3 tools/sdlc-check.py redgreen <plan.md> [--base <ref>]
    python3 tools/sdlc-check.py oracle <plan.md> [--base <ref>]
    python3 tools/sdlc-check.py --self-test

`clarify` fails while the intent still has a `[NEEDS CLARIFICATION: …]` marker, or its `## Open questions` section
is missing or does not begin with `None`. Run it before the intent goes to `approved`, and again before the plan.
It also fails (APS-82):
  - when `## Coverage` lacks one of its nine bullets (`- Who:`, `- Trigger:`, `- Main path:`, `- Branches and
    failures:`, `- Business rules:`, `- Data and states:`, `- Security and privacy:`, `- UI states:`,
    `- Limits:`), gives one twice, or leaves one empty (blank, a bare `N/A`, `TBD`
    or `?`, with or without a full stop, also as sub-bullets; `N/A: <reason>` is content);
  - (CPB-4) when the `UI states` bullet is not `N/A: <reason>` and the intent has no `Usability:` line (or more than
    one), or the line is empty (blank, `TBD`, `?`) or says `not needed` with no reason; an `N/A` UI states bullet needs no line;
  - when the intent has no `Flow:` line or more than one; when `Flow: not needed:` gives no reason or names a flow
    file; when a named `*.flow.json` is not `<intent stem>.<name>.flow.json` beside the intent (no slash or backslash;
    a file belongs to the longest intent stem it extends, so `x.trial.a.flow.json` is `x.trial.md`'s, not `x.md`'s),
    is a link, or is missing; when a flow file of the intent is not named;
  - for each named flow: when its `.flow.html` is missing; when the flow tool (`ambysto-graph` on PATH, else
    `~/.claude/skills/graph/scripts/graph.py`) fails `validate`; when `render` with no flags gives other bytes than
    the `.flow.html` (CRLF read as LF); when a call takes over 60 s. With no flow tool, it says the flows were not
    checked and does not fail for that.
`converge` also traces (APS-82): when the plan's intent has `## Coverage`, every top-level numbered Outcome item must be
named by a Proof item, as `(O1, O3)` on the item's line, and a Proof item must not name an Outcome item that does not
exist. An intent without `## Coverage` (written before this) is reported and passes.

`analyze` checks a plan before its first dispatch (CPB-32); it reads the plan and its intent and runs nothing. Each
gap is one line: no intent beside the plan (`<stem>.md` for `<stem>.plan.md`); an intent whose frontmatter `status:`
is missing or `draft` (any case; frontmatter with no closing `---` counts as missing); no `## Tasks`; no numbered `## Proof`; the Outcome trace that `converge` runs (below); not
exactly one `Tests first:` line outside fenced code, or one that is neither `Tests first: T<n>` nor `Tests first: not
needed: <reason>`. When it names a task: the task is missing or marked `not needed`, or it is the plan's only live task; another task, not marked `not
needed`, lacks one of its `allow` globs, written the same, in its `forbid` (the lock agent-guard enforces on builders);
no Proof item's `(redgreen: …)` marker has a command and all its test paths inside that task's contract
(relative, no `..`).
`converge` compares a plan with its branch: the paths changed since the merge base with `--base` (default
`origin/main`, else `main`), the working tree and untracked files included. It also reports `floor:` notes when the
diff or an untracked file adds a linter or type-checker suppression (the kinds in `SUPPRESSION_KINDS`: `noqa`,
`type-ignore`, `pylint`, `no-cover`, `ts-ignore`, `eslint-disable`, `nolint`, `allow`), adds a test skip, deletes a
test file, or removes more `assert` lines than it adds, so the reviewer sees every bar-lowering change. Markdown files
and the plan's own files are not scanned. Each gap is one line:
  - a changed path that no task allows (agent-guard's own rule: inside `allow`, outside `forbid`), other than the
    plan and its intent;
  - a task, not marked `not needed`, whose `allow` matches no changed path;
  - a Proof item with no Result item, or a Result item that does not begin with PASS, FAIL or `not run: <reason>`;
  - (CPB-18) a file where one kind of suppression was added more often than removed (a move within the file nets to
    0; each line of an untracked file is added; a renamed file is a new file, so its suppressions count as added), unless a live task approves it with a bullet
    `- suppress: `<glob>` … <kind> …` whose glob matches the file, whose kinds include that kind, and whose own task
    contract covers the file; an approved one is the note `suppression approved: …`. Skips, deleted tests and removed
    assertions stay notes.
(CPB-25) `converge` also checks a plan's optional `## Guardrails` section: one numbered entry per reviewer issue, each
`<issue> -> `<path>`` (the path must exist) or `none: <reason>`; an empty entry, a missing path or a `none:` with no reason is a gap.
`oracle` compares a refactor with the old code (CPB-26): each Proof item with `(oracle: <command>[; ignore: <regex>])` is run on the merge base and on the branch, each in a scratch copy built the same way; exit code and output (lines matching the ignore pattern left out) must be equal, and a command that fails on the merge base compared nothing and is a gap.
`redgreen` proves a bug fix's test (CPB-25): each Proof item with `(redgreen: <test paths>; <command>)` is run in a
scratch copy of the merge base with the branch's named test files laid over it (it must fail, and a crash of the command
itself, exit 126 or 127, is no failure) and then in a second scratch copy of the branch's files, no `.git` and no ignored files (it must pass; a command that needs either fails on both sides); `SDLC_REDGREEN_TIMEOUT` seconds each
(default 300). Exit 0: every item red then green; 1: a gap; 2: no such item, or the plan cannot be read.
A plan with no `## Tasks` section has nothing to compare: it is reported and passes, so older plans stay valid.
With `--checks`, and only once nothing else is missing, it also runs each distinct `check:` command of the tasks that
are needed, through the shell at the work tree's top, in the plan's order (`SDLC_CHECK_TIMEOUT` seconds each, default
900; `SDLC_CHECKS_TOTAL` seconds for all of them, default 1500); a non-zero exit, a timeout (the check's whole process
group is killed) or no time left is the gap `check failed: …`. The one-prompt loop's Stop hook judges with it, so
"done" means the checks passed just now, not that someone wrote PASS. A heavy check carries its own memory cap.

`map` checks a repo's map in `docs/map/` (APS-88; the format is in the system-map skill) and lists each item:
  - `map.json`: missing, not JSON, an unknown key or view, `views.architecture` not a file, `views.docs` not a file and
    `views.runtime` not a non-empty list (or either not `{"not_needed": "<reason>"}` with a reason), a view name that is
    not `<name>.json` beside it or is named twice, `left_out` not an object or an entry with no reason;
  - each view: missing, not JSON, not an architecture IR (Architecture, Docs) or a `sequence` flow IR (runtime), no
    `.html`, `ambysto-graph validate --repo-root <repo>` failing, the `.html` not equal to a fresh `render --repo-root
    <repo>` (CRLF read as LF), a call over 60 s;
  - citations: a node, a non-external participant or an edge with no source, a source with no `label` (or a blank
    one), a source whose lines (`line` to `end_line`) no longer contain its label as text (a path outside the repo is
    never read); a runtime step between two participants that matches no edge (by its `edge` id, its two ends, or
    the reverse ends for a reply from an internal party; only a step to itself or between two external parties
    needs none); a view whose nodes, steps or sources have the wrong type; a Docs node without exactly one of the
    badges `source of truth`, `derived`, `internal`, `schema`;
  - coverage, from the index `ambysto-graph overview` is built on (`index --json`, 600 s): a parsed code file neither
    cited by the Architecture view nor in `left_out`; a `left_out` path that is not parsed code or is also cited; an
    entrypoint whose line no Architecture source on its file covers (not required in a left-out file); an index the
    tool cannot give, of a `schema_version` other than 1, or whose files marked parsed do not match its own count
    (fails closed).
  Exit 0: nothing listed; 1: an item, or no `docs/map/`; 2: no `ambysto-graph` on PATH, so nothing was checked.
`converge`, in a repo with `docs/map/` and a branch that changes a path other than the plan, its intent and the
intent's flows (paths under `docs/map/` count), runs the same check: each item is the gap `map: <item>`; with no
`ambysto-graph` it notes `map not checked: no ambysto-graph` and does not fail for that; a branch that deletes
`docs/map/` gets the note `map not checked: this branch deletes docs/map/`.

The formats are in the sdlc skill (`skills/sdlc/SKILL.md`). `dispatch.py --task` reads tasks with `parse_tasks`
here. Exit 0: pass; 1: a gap or a marker; 2: the file cannot be read as the format says (nothing is guessed).
It never edits a file; with `--checks` the plan's commands run as written. Standard library only.
"""
import importlib.util
import json
import contextlib
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HEADING = re.compile(r"^### (T\d+) \((builder|main)(, parallel)?\) (\S.*)$")
TICKED = re.compile(r"`([^`]+)`")
RESULT = re.compile(r"^(PASS|FAIL|not run: \S)")
# (kind, pattern): a line can match several kinds, and each is counted (CPB-18)
SUPPRESSION_KINDS = [
    ("noqa", re.compile(r"#\s*(?:(?:ruff|flake8):\s*)?noqa\b", re.I)),
    ("type-ignore", re.compile(r"#\s*(?:type|pyright):\s*ignore\b")),
    ("pylint", re.compile(r"#\s*pylint:\s*disable\b")),
    ("no-cover", re.compile(r"#\s*pragma[:\s]?\s*no\s*cover\b", re.I)),
    ("ts-ignore", re.compile(r"(?://|/\*|\*)\s*@ts-(?:ignore|expect-error|nocheck)\b")),
    # also -next-line and -line, and a block comment's later line (` * eslint-disable`, `eslint-disable` alone)
    ("eslint-disable", re.compile(r"(?:/\*|//|^\s*\*?)\s*eslint-disable\b")),
    ("nolint", re.compile(r"//\s*nolint\b")),
    ("allow", re.compile(r"#!?\[allow\(")),
]
KINDS = [k for k, _ in SUPPRESSION_KINDS]


def suppressions(line):
    """[(kind, matched text)] for each kind of suppression on a line."""
    found = []
    for kind, pattern in SUPPRESSION_KINDS:
        m = pattern.search(line)
        if m:
            found.append((kind, m[0].strip()))
    return found
HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")
TEST_SKIP = re.compile(r"(?:@(?:unittest\.|pytest\.mark\.)?skip(?:If|Unless|if)?\b|\b(?:it|test|describe)\.skip\s*\(|\bpytest\.skip\s*\()")
ASSERT_LINE = re.compile(r"^\s*(?:assert\b|self\.assert\w+\s*\(|expect\s*\()")
TEST_FILE = re.compile(r"(?:^|/)(?:test_[^/]+\.py|[^/]+_test\.(?:py|go)|[^/]+\.(?:test|spec)\.[jt]sx?)$")
COVERAGE = ("Who", "Trigger", "Main path", "Branches and failures", "Business rules", "Data and states",
            "Security and privacy", "UI states", "Limits")
EMPTY_ROW = {"", "n/a", "tbd", "?"}
FLOW_TIMEOUT = 60


class Malformed(Exception):
    pass


def sections(text):
    """`## ` heading line → its lines (up to the next `## `), in order; fenced code blocks are not headings."""
    out, name, fenced = [], None, False
    for line in text.splitlines():
        if line.startswith("```"):
            fenced = not fenced
        if not fenced and line.startswith("## "):
            name = line[3:].strip()
            out.append((name, []))
        elif name is not None:
            out[-1][1].append(line)
    return out


def section(text, name):
    """The lines of `## <name>`, also when the heading goes on (`## Result (2026-11-10)`); None if absent."""
    found = [lines for title, lines in sections(text) if title == name or title.startswith(name + " ")]
    if len(found) > 1:
        raise Malformed(f"more than one `## {name}` section")
    return found[0] if found else None


def ticked_only(value, what):
    globs = TICKED.findall(value)
    if not globs or TICKED.sub("", value).strip():
        raise Malformed(f"{what}: write each glob in backticks, separated by spaces, and nothing else: {value!r}")
    return globs


def parse_tasks(text):
    """The plan's tasks as dicts (id, who, parallel, title, allow, forbid, checks, not_needed, suppress), or None
    without a `## Tasks` section. A line the format does not know is refused, never skipped. `suppress` is a list of
    (globs, kinds), one per `- suppress:` bullet."""
    lines = section(text, "Tasks")
    if lines is None:
        return None
    tasks, task = [], None
    for line in lines:
        if not line.strip():
            continue
        if line.startswith("###"):
            m = HEADING.match(line)
            if not m:
                raise Malformed(f"task heading not in the form `### T<n> (builder|main[, parallel]) <title>`: {line!r}")
            task = {"id": m[1], "who": m[2], "parallel": bool(m[3]), "title": m[4].strip(), "allow": [],
                    "forbid": [], "checks": [], "not_needed": None, "suppress": []}
            tasks.append(task)
            continue
        if task is None:
            continue  # prose before the first task
        m = re.match(r"^- (allow|forbid|check|not needed|suppress): (.*\S)\s*$", line)
        if not m:
            raise Malformed(f"{task['id']}: a line the format does not know: {line!r}")
        key, value = m[1], m[2]
        if key == "suppress":
            s = re.fullmatch(r"((?:`[^`]+`\s*)+)(\S.*)", value)
            if not s:
                raise Malformed(f"{task['id']}: `suppress` takes globs in backticks, then kinds: {value!r}")
            kinds = s[2].split()
            bad = [k for k in kinds if k not in KINDS]
            if bad:
                raise Malformed(f"{task['id']}: unknown suppression kind {', '.join(bad)} (known: {', '.join(KINDS)})")
            task["suppress"].append((ticked_only(s[1].strip(), f"{task['id']} suppress"), kinds))
        elif key in ("allow", "forbid"):
            task[key] += ticked_only(value, f"{task['id']} {key}")
        elif key == "check":
            c = re.fullmatch(r"`(.+)`", value)
            if not c or not c[1].strip() or re.search(r"`\s+`", c[1]):
                raise Malformed(f"{task['id']}: one command per `check`, in backticks: {value!r}")
            task["checks"].append(c[1])
        else:
            task["not_needed"] = value
    ids = [t["id"] for t in tasks]
    for t in tasks:
        if ids.count(t["id"]) > 1:
            raise Malformed(f"task id {t['id']} is used twice")
        if not t["allow"]:
            raise Malformed(f"{t['id']} has no `allow`")
        if not t["checks"]:
            raise Malformed(f"{t['id']} has no `check`")
    if not tasks:
        raise Malformed("the `## Tasks` section has no task")
    return tasks


def numbered(lines, what):
    items = {}
    for m in (re.match(r"^(\d+)\. (.*)$", l) for l in lines or []):
        if m and int(m[1]) in items:
            raise Malformed(f"`## {what}` item {m[1]} is numbered twice")
        if m:
            items[int(m[1])] = m[2]
    return items


def clarify(text):
    """Markers outside code (a backticked span or a fenced block names the marker, it does not use it)."""
    gaps, fenced = [], False
    for n, line in enumerate(text.splitlines(), 1):
        if line.startswith("```"):
            fenced = not fenced
        elif not fenced and "[NEEDS CLARIFICATION" in re.sub(r"`[^`]*`", "", line):
            gaps.append(f"line {n}: {line.strip()}")
    lines = section(text, "Open questions")
    if lines is None:
        gaps.append("no `## Open questions` section")
    else:
        first = next((l.strip() for l in lines if l.strip()), "")
        if not re.match(r"None\b", first):
            gaps.append(f"`## Open questions` does not begin with `None`: {first[:80]!r}")
        elif any(re.match(r"\s*(?:[-*]|\d+\.) ", l) for l in lines):
            gaps.append("`## Open questions` begins with `None` but lists questions under it")
    return gaps


def coverage_rows(lines):
    """({label: its lines}, gaps for a label given twice) from the lines of `## Coverage`."""
    rows, gaps, current, fenced = {}, [], None, False
    for line in lines:
        if line.startswith("```"):
            fenced, current = not fenced, None
            continue
        m = None if fenced else re.match(r"^- ([^:`]+):(.*)$", line)
        if m:
            current = m[1].strip()
            if current in rows:
                gaps.append(f"`## Coverage` gives `{current}` twice")
            rows[current] = [m[2]]
        elif current and not fenced and line[:1] in (" ", "\t"):
            rows[current].append(line)
        elif line.strip():
            current = None
    return rows, gaps


def coverage(text):
    """Gaps in `## Coverage`: each of the nine labels once, as `- <Label>: <text>`, with text or `N/A: <reason>`."""
    lines = section(text, "Coverage")
    if lines is None:
        return ["no `## Coverage` section"]
    rows, gaps = coverage_rows(lines)
    for label in COVERAGE:
        if label not in rows:
            gaps.append(f"`## Coverage` has no `- {label}:` bullet")
        elif empty_row(rows[label]):
            gaps.append(f"`## Coverage` `{label}` is empty (write it, or `N/A: <reason>`)")
    return gaps


def usability_line(text):
    """Gaps in the `Usability:` line (CPB-4): an intent whose Coverage `UI states` bullet is not `N/A: <reason>` has one
    line, with tasks or `not needed: <reason>`. A missing or empty bullet is `coverage`'s gap, not this one's."""
    lines = section(text, "Coverage")
    rows = coverage_rows(lines)[0] if lines is not None else {}
    ui = rows.get("UI states")
    items = [re.sub(r"^\s*(?:[-*]|\d+\.)\s+", "", l).strip() for l in ui or [] if l.strip()]
    if ui is None or empty_row(ui) or all(re.match(r"N/A\s*:", i, re.I) for i in items):  # every item `N/A: …`
        return []
    found, fenced = [], False
    for line in text.splitlines():
        if line.startswith("```"):
            fenced = not fenced
        elif not fenced and re.match(r"Usability:(\s|$)", line):
            found.append(line[len("Usability:"):].strip())
    if not found:
        return ["no `Usability:` line (the UI states bullet is not `N/A`: list the 3-5 tasks, or write `Usability: not needed: <reason>`)"]
    if len(found) > 1:
        return [f"{len(found)} `Usability:` lines; write one"]
    value = found[0]
    if value.rstrip(".").strip().lower() in EMPTY_ROW:
        return ["`Usability:` is empty (list the 3-5 tasks, or write `not needed: <reason>`)"]
    if value.lower().startswith("not needed") and not re.match(r"not needed:\s*\S", value, re.I):
        return ["`Usability: not needed` gives no reason"]
    return []


def empty_row(lines):
    """True when a Coverage bullet says nothing: each of its lines (sub-bullets too) blank, `N/A`, `TBD` or `?`, with
    or without a full stop; `N/A: <reason>` is content."""
    items = [re.sub(r"^\s*(?:[-*]|\d+\.)\s+", "", l).strip() for l in lines]
    items = [re.sub(r"^N/A\s*:", "", i, flags=re.I).strip().rstrip(".").strip().lower() for i in items]
    return all(i in EMPTY_ROW for i in items)


def intent_stems(folder):
    """The stems of the intents in a folder (`x.md`, not `x.plan.md`), longest first."""
    try:
        names = [q.name[:-3] for q in folder.iterdir() if q.name.endswith(".md") and not q.name.endswith(".plan.md")]
    except OSError:
        names = []
    return sorted(names, key=len, reverse=True)


def flow_owner(name, stems):
    """The intent stem a `<stem>.<name>.flow.json|html` file belongs to: the longest stem it extends, or None."""
    return next((st for st in stems if name.startswith(st + ".") and re.fullmatch(
        re.escape(st) + r"\.[^/\\.][^/\\]*\.flow\.(?:json|html)", name)), None)


def flow_line(path, text):
    """(named flow files, gaps) from the intent's one `Flow:` line, checked against the flow files beside it."""
    found, fenced = [], False
    for line in text.splitlines():
        if line.startswith("```"):
            fenced = not fenced
        elif not fenced and line.startswith("Flow: "):
            found.append(line[len("Flow: "):].strip())
    if not found:
        return [], ["no `Flow:` line (name the flow files, or write `Flow: not needed: <reason>`)"]
    if len(found) > 1:
        return [], [f"{len(found)} `Flow:` lines; write one"]
    value, stem, gaps = found[0], path.name[:-3] if path.name.endswith(".md") else path.stem, []
    stems = intent_stems(path.parent)
    stems = stems if stem in stems else sorted(stems + [stem], key=len, reverse=True)
    listed = [n for n in TICKED.findall(value) if n.endswith(".flow.json")]
    if value.startswith("not needed"):
        named = []
        if not re.match(r"not needed:\s*\S", value):
            gaps.append("`Flow: not needed` gives no reason")
        for n in listed:
            gaps.append(f"`Flow: not needed` names `{n}`: name the flows without `not needed`, or delete the file")
    else:
        named = list(dict.fromkeys(listed))  # a name given twice is checked once
        if not named:
            gaps.append("the `Flow:` line names no `*.flow.json` file and does not say `not needed: <reason>`")
        for n in list(named):
            if flow_owner(n, stems) != stem:  # also refuses a slash or backslash: a name never leaves the folder
                gaps.append(f"flow `{n}`: name it `{stem}.<name>.flow.json`, beside the intent")
                named.remove(n)
            elif (path.parent / n).is_symlink() or (path.parent / (n[: -len(".json")] + ".html")).is_symlink():
                gaps.append(f"flow `{n}` or its `.flow.html` is a link; commit the file itself")
                named.remove(n)
            elif not (path.parent / n).is_file():
                gaps.append(f"flow `{n}` is named but missing")
                named.remove(n)
    for q in sorted(path.parent.iterdir()):
        if q.name.endswith(".flow.json") and flow_owner(q.name, stems) == stem and \
                (value.startswith("not needed") or q.name not in listed):
            gaps.append(f"flow `{q.name}` is not named on the `Flow:` line")
    return named, gaps


def flow_tool():
    """The flow tool as a command list: `ambysto-graph` on PATH, else the installed `graph` skill; None without one."""
    exe = shutil.which("ambysto-graph")
    if exe:
        return [exe]
    script = Path.home() / ".claude" / "skills" / "graph" / "scripts" / "graph.py"
    return [sys.executable, str(script)] if script.is_file() else None


def check_flows(folder, named, tool, timeout=FLOW_TIMEOUT):
    """(notes, gaps): each named flow validates, and its `.flow.html` equals a fresh render with no flags."""
    notes, gaps = [], []
    for name in named:
        html = folder / (name[: -len(".json")] + ".html")
        if not html.is_file():
            gaps.append(f"flow `{name}`: `{html.name}` is missing")
        if tool is None:
            continue
        shown = " ".join(shlex.quote(Path(tool[0]).name if len(tool) == 1 else t) for t in tool)
        again = f"render it again: `{shown} render {name} -o {html.name}`"
        try:
            v = subprocess.run([*tool, "validate", str(folder / name)], capture_output=True, text=True, timeout=timeout)
            if v.returncode != 0:
                said = " | ".join(l.strip() for l in (v.stdout + v.stderr).splitlines() if l.strip())[:300]
                gaps.append(f"flow `{name}`: validate failed (exit {v.returncode}): {said}")
                continue
            with tempfile.TemporaryDirectory() as tmp:
                out = Path(tmp) / "fresh.html"
                r = subprocess.run([*tool, "render", str(folder / name), "-o", str(out)], capture_output=True, text=True,
                                   timeout=timeout)
                if r.returncode != 0 or not out.is_file():
                    said = " | ".join(l.strip() for l in (r.stdout + r.stderr).splitlines() if l.strip())[:300]
                    gaps.append(f"flow `{name}`: render failed (exit {r.returncode}): {said}")
                elif html.is_file() and html.read_bytes().replace(b"\r\n", b"\n") != out.read_bytes().replace(b"\r\n", b"\n"):
                    gaps.append(f"flow `{name}`: `{html.name}` is not a fresh render of it; {again}")
                elif html.is_file():
                    notes.append(f"flow `{name}`: valid, and `{html.name}` is its fresh render")
        except subprocess.TimeoutExpired:
            gaps.append(f"flow `{name}`: the flow tool took over {timeout} s")
    if named and tool is None:
        notes.append("flows not checked: no flow tool installed (`ambysto-graph`, or the `graph` skill)")
    return notes, gaps


def clarify_intent(path, tool=None, timeout=FLOW_TIMEOUT):
    """(notes, gaps) for an intent file: the open points, `## Coverage`, the `Usability:` line, the `Flow:` line and its flows."""
    path = Path(path)
    text = path.read_text(encoding="utf-8")
    named, flow_gaps = flow_line(path.resolve(), text)
    notes, checked = check_flows(path.resolve().parent, named, tool, timeout)
    return notes, clarify(text) + coverage(text) + usability_line(text) + flow_gaps + checked


MAP_DIR = ("docs", "map")
MAP_VIEW_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*\.json$")
DOC_MARKS = ("source of truth", "derived", "internal", "schema")
MAP_INDEX_TIMEOUT = 600
MAP_INDEX_SCHEMA = 1  # the index format `map_index` reads; any other version fails closed


def map_tool():
    """`ambysto-graph` as a command list, or None: the map's views and checks need it (the `graph` skill draws flows only)."""
    exe = shutil.which("ambysto-graph")
    return [exe] if exe else None


def output_tail(proc):
    return " | ".join(l.strip() for l in (proc.stdout + proc.stderr).splitlines() if l.strip())[-300:]


def map_index(top, tool, timeout):
    """(parsed code files, entrypoints as (file, line, name)) from the index `overview` is built on.
    Raises ValueError with the item to list when the tool fails or its index cannot be read as expected."""
    r = subprocess.run([*tool, "index", "--json", str(top)], capture_output=True, text=True, timeout=timeout)
    if r.returncode != 0:
        raise ValueError(f"`ambysto-graph index` failed (exit {r.returncode}): {output_tail(r)}")
    try:
        entry = json.loads(r.stdout)[0]
        graph = json.loads(Path(entry["index_path"]).read_text(encoding="utf-8"))
        if graph.get("schema_version") != MAP_INDEX_SCHEMA:
            raise ValueError(f"schema_version {graph.get('schema_version')!r}, not {MAP_INDEX_SCHEMA}")
        files = {path for path, f in graph["files"].items()
                 if (((f.get("file_graph") or {}).get("code") or {}).get("parsed")) is True}
        count = graph["coverage"]["parsed_code_files"]
        entrypoints = [(e["file"], int(e["entrypoint"]["line"]), e["entrypoint"]["name"]) for e in graph["entrypoints"]]
    except (ValueError, KeyError, IndexError, TypeError, AttributeError, OSError) as e:
        raise ValueError(f"cannot list the parsed code files: the index is not in the expected format ({type(e).__name__}: {e})")
    if len(files) != count:
        raise ValueError(f"cannot list the parsed code files: the index marks {len(files)} file(s) parsed, "
                         f"but counts {count} parsed code file(s)")
    return files, entrypoints


def read_map_index(folder):
    """(views as [(kind, name)], left_out, notes, items) from `docs/map/map.json`."""
    items, notes, views, left = [], [], [], {}
    index = folder / "map.json"
    if not index.is_file():
        return views, left, notes, ["docs/map/map.json is missing"]
    try:
        m = json.loads(index.read_text(encoding="utf-8"))
    except (ValueError, UnicodeDecodeError, RecursionError) as e:
        return views, left, notes, [f"docs/map/map.json is not JSON: {e}"]
    if not isinstance(m, dict) or not isinstance(m.get("views"), dict):
        return views, left, notes, ["docs/map/map.json needs a `views` object"]
    items += [f"docs/map/map.json: unknown key `{k}`" for k in sorted(set(m) - {"views", "left_out"})]
    v = m["views"]
    items += [f"docs/map/map.json: unknown view `{k}`" for k in sorted(set(v) - {"architecture", "docs", "runtime"})]
    if isinstance(v.get("architecture"), str):
        views.append(("architecture", v["architecture"]))
    else:
        items.append("docs/map/map.json: `views.architecture` must name a file (the Architecture view is always drawn)")
    for kind in ("docs", "runtime"):
        x = v.get(kind)
        if isinstance(x, dict):
            reason = x.get("not_needed")
            if set(x) != {"not_needed"} or not isinstance(reason, str) or not reason.strip():
                items.append(f"docs/map/map.json: `views.{kind}` is `{{\"not_needed\": \"<reason>\"}}` with a reason, "
                             f"and nothing else")
            else:
                notes.append(f"map: {kind} view not needed: {reason.strip()}")
        elif kind == "docs" and isinstance(x, str):
            views.append((kind, x))
        elif kind == "runtime" and isinstance(x, list) and x and all(isinstance(n, str) for n in x):
            views += [(kind, n) for n in x]
        else:
            items.append(f"docs/map/map.json: `views.{kind}` must be " +
                         ("a file" if kind == "docs" else "a non-empty list of files") + ", or `{\"not_needed\": \"<reason>\"}`")
    names = [n for _, n in views]
    for kind, name in views:
        if not MAP_VIEW_NAME.match(name) or name == "map.json":
            items.append(f"docs/map/map.json: `{name}` ({kind}) is not a view file name beside map.json (`<name>.json`)")
    items += [f"docs/map/map.json: `{n}` is named twice" for n in sorted({n for n in names if names.count(n) > 1})]
    views = [(k, n) for k, n in views if MAP_VIEW_NAME.match(n) and n != "map.json"]
    raw_left = m.get("left_out", {})
    if not isinstance(raw_left, dict):
        items.append("docs/map/map.json: `left_out` must be an object of path to reason")
    else:
        for p, reason in raw_left.items():
            if not isinstance(reason, str) or not reason.strip():
                items.append(f"docs/map/map.json: left_out `{p}` has no reason")
            left[p] = reason
    return views, left, notes, items


def map_citations(top, name, kind, ir):
    """(items, architecture ranges as (path, first, last)) for one view's sources, labels and Docs marks."""
    items, ranges, owners = [], [], []
    if kind in ("architecture", "docs"):
        for node in ir.get("nodes") or []:
            owners.append((f"node `{node.get('id')}`", node.get("sources") or []))
            if kind == "docs":
                marks = [b for b in node.get("badges") or [] if b in DOC_MARKS]
                if len(marks) != 1:
                    items.append(f"{name}: node `{node.get('id')}` needs exactly one of the badges "
                                 f"{', '.join(repr(m) for m in DOC_MARKS)}; it has {len(marks)}")
    else:
        for part in ir.get("participants") or []:
            if not part.get("external"):
                owners.append((f"participant `{part.get('id')}`", part.get("sources") or []))
        external = {part.get("id") for part in ir.get("participants") or [] if part.get("external")}
        ids, forward, backward = set(), set(), set()
        for edge in ir.get("edges") or []:
            owners.append((f"edge `{edge.get('from')} -> {edge.get('to')}`", edge.get("sources") or []))
            ids.add(edge.get("id"))
            forward.add((edge.get("from"), edge.get("to")))
            backward.add((edge.get("to"), edge.get("from")))
        ids.discard(None)

        def walk(steps):
            for step in steps:
                if "fragment" in step:
                    walk(step.get("steps") or [])
                    for branch in step.get("branches") or []:
                        walk(branch.get("steps") or [])
                    continue
                frm, to = step.get("from"), step.get("to")
                if frm == to or step.get("kind") == "self" or {frm, to} <= external:
                    continue  # a step to itself, or between two outside parties: no code to cite
                reply = (frm, to) in backward and not step.get("external") and frm not in external
                if step.get("edge") in ids if step.get("edge") is not None else ((frm, to) in forward or reply):
                    continue
                items.append(f"{name}: step `{frm} -> {to}` matches no edge, so it cites nothing; "
                             f"declare that edge with sources")
        walk(ir.get("steps") or [])
    for owner, sources in owners:
        if not sources:
            items.append(f"{name}: {owner} cites nothing")
        for s in sources:
            path, line, end, label = s.get("path"), s.get("line"), s.get("end_line"), s.get("label")
            if not isinstance(path, str) or not isinstance(line, int):
                continue  # validate reports a malformed source
            if not isinstance(label, str) or not label.strip():
                items.append(f"{name}: {owner} cites {path}:{line} with no label (the name of what it cites)")
                continue
            last = end if isinstance(end, int) else line
            if kind == "architecture":
                ranges.append((path, line, last))
            try:
                target = (top / path).resolve()
                if not target.is_relative_to(top) or not target.is_file():
                    continue  # validate reports a missing file; a path outside the repo is never read
            except (ValueError, OSError):
                continue  # a path no file system holds (a NUL byte): validate reports it
            lines = target.read_text(encoding="utf-8", errors="replace").splitlines()
            if 1 <= line <= last <= len(lines) and label not in "\n".join(lines[line - 1:last]):
                items.append(f"{name}: {owner} cites `{label}` at {path}:{line}" + (f"-{last}" if last != line else "") +
                             ", but those lines no longer contain it (the code moved)")
    return items, ranges


def check_map(top, tool, timeout=FLOW_TIMEOUT, index_timeout=MAP_INDEX_TIMEOUT):
    """(notes, items) for the map in `<top>/docs/map/`: the index, each view's file, validation, fresh HTML,
    citations and Docs marks, and coverage of the parsed code files and entrypoints."""
    top = Path(top).resolve()
    folder = top.joinpath(*MAP_DIR)
    views, left, notes, items = read_map_index(folder)
    ranges, arch_loaded = [], False
    for kind, name in views:
        path, html = folder / name, folder / (name[: -len(".json")] + ".html")
        if not path.is_file() or path.is_symlink():
            items.append(f"{name}: missing ({kind} view named in map.json)")
            continue
        try:
            ir = json.loads(path.read_text(encoding="utf-8"))
        except (ValueError, UnicodeDecodeError, RecursionError) as e:
            items.append(f"{name}: not JSON: {e}")
            continue
        if not isinstance(ir, dict) or \
                ((ir.get("kind") != "sequence") if kind == "runtime" else (ir.get("mode") != "architecture")):
            items.append(f"{name}: a {kind} view must be " +
                         ("a flow IR with `\"kind\": \"sequence\"`" if kind == "runtime" else "an IR with `\"mode\": \"architecture\"`"))
            continue
        if not html.is_file():
            items.append(f"{name}: `{html.name}` is missing")
        try:
            more, got = map_citations(top, name, kind, ir)
        except (TypeError, AttributeError, RecursionError) as e:
            more, got = [f"{name}: cannot read its nodes, steps or sources ({type(e).__name__}: {e}); "
                         f"validate names the field"], None
        items += more
        if kind == "architecture" and got is not None:
            ranges, arch_loaded = got, True
        again = f"render it again: `ambysto-graph render docs/map/{name} --repo-root . -o docs/map/{html.name}`"
        try:
            v = subprocess.run([*tool, "validate", "--repo-root", str(top), str(path)], capture_output=True, text=True,
                               timeout=timeout)
            if v.returncode != 0:
                items.append(f"{name}: validate failed (exit {v.returncode}): {output_tail(v)}")
                continue
            with tempfile.TemporaryDirectory() as tmp:
                out = Path(tmp) / "fresh.html"
                r = subprocess.run([*tool, "render", str(path), "--repo-root", str(top), "-o", str(out)],
                                   capture_output=True, text=True, timeout=timeout)
                if r.returncode != 0 or not out.is_file():
                    items.append(f"{name}: render failed (exit {r.returncode}): {output_tail(r)}")
                elif html.is_file() and html.read_bytes().replace(b"\r\n", b"\n") != out.read_bytes().replace(b"\r\n", b"\n"):
                    items.append(f"{name}: `{html.name}` is not a fresh render of it; {again}")
        except subprocess.TimeoutExpired:
            items.append(f"{name}: ambysto-graph took over {timeout} s")
    if not arch_loaded:
        return notes, items
    try:
        files, entrypoints = map_index(top, tool, index_timeout)
    except subprocess.TimeoutExpired:
        return notes, items + [f"`ambysto-graph index` took over {index_timeout} s"]
    except ValueError as e:
        return notes, items + [str(e)]
    cited = {p for p, _, _ in ranges}
    items += [f"code file `{f}` is neither cited by the Architecture view nor in left_out" for f in sorted(files - cited - set(left))]
    for p in sorted(left):
        if p not in files:
            items.append(f"left_out `{p}` is not a parsed code file")
        elif p in cited:
            items.append(f"left_out `{p}` is also cited by the Architecture view")
    for f, line, ep in entrypoints:
        if f not in left and not any(p == f and a <= line <= b for p, a, b in ranges):
            items.append(f"entrypoint `{ep}` ({f}:{line}) is not cited by the Architecture view")
    notes.append(f"map: {len(views)} view(s); {len(files)} parsed code file(s), {len(left)} left out; "
                 f"{len(entrypoints)} entrypoint(s)")
    return notes, items


def trace(plan_path, proof):
    """(notes, gaps): with an intent that has `## Coverage`, every top-level Outcome item is named by a Proof item."""
    if not plan_path.name.endswith(".plan.md"):
        return [f"{plan_path.name}: no intent beside it; Outcome items not traced"], []
    intent = plan_path.with_name(plan_path.name[: -len(".plan.md")] + ".md")
    if not intent.is_file():
        return [f"{intent.name}: no such intent; Outcome items not traced"], []
    text = intent.read_text(encoding="utf-8")
    if section(text, "Coverage") is None:
        return [f"{intent.name}: no `## Coverage` (written before it); Outcome items not traced"], []
    outcome = numbered(section(text, "Outcome"), "Outcome")
    if not outcome:
        return [], [f"{intent.name} has `## Coverage` but no numbered `## Outcome` items"]
    named = {}
    for n in sorted(proof):
        for group in re.findall(r"\((O\d+(?:\s*,\s*O\d+)*)\)", proof[n]):
            for o in re.findall(r"O(\d+)", group):
                named.setdefault(int(o), n)
    gaps = [f"outcome {o} is named by no Proof item (write `(O{o})` on the Proof items that prove it)"
            for o in sorted(set(outcome) - set(named))]
    gaps += [f"proof {named[o]} names O{o}, which {intent.name} has no Outcome item for" for o in sorted(set(named) - set(outcome))]
    return [], gaps


def guard():
    spec = importlib.util.spec_from_file_location("agent_guard", ROOT / "hooks" / "1prompt" / "agent-guard.py")
    module = importlib.util.module_from_spec(spec)
    dont = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = dont
    return module


def git(top, *args):
    # bytes, decoded here: text mode would turn a lone CR into a line break (CPB-18)
    out = subprocess.run(["git", "-C", str(top), *args], capture_output=True)
    if out.returncode != 0:
        raise Malformed(f"git {' '.join(args)}: {out.stderr.decode('utf-8', 'replace').strip()}")
    return out.stdout.decode("utf-8", "replace")


def git_paths(top, *args):
    """Paths from a `-z` git listing: raw, never C-quoted, whatever characters they hold."""
    out = subprocess.run(["git", "-C", str(top), *args, "-z"], capture_output=True)
    if out.returncode != 0:
        raise Malformed(f"git {' '.join(args)}: {out.stderr.decode('utf-8', 'replace').strip()}")
    # a name that is not UTF-8 keeps its bytes (surrogateescape), so it can be passed back to git and opened
    return {p for p in os.fsdecode(out.stdout).split("\0") if p}


def changed_paths(top, base):
    if base is None:
        refs = [r for r in ("origin/main", "main")
                if subprocess.run(["git", "-C", str(top), "rev-parse", "-q", "--verify", r + "^{commit}"],
                                  capture_output=True).returncode == 0]
        if not refs:
            raise Malformed("no origin/main or main to compare with; pass --base")
        base = refs[0]
    mb = git(top, "merge-base", base, "HEAD").strip()
    paths = git_paths(top, "diff", "--no-color", "--no-ext-diff", "--name-only", "--no-renames", mb)
    paths |= git_paths(top, "ls-files", "--others", "--exclude-standard")
    return base, sorted(paths)


def floor_notes(top, base, paths, own):
    """(notes, net): floor notes for the reviewer (added suppressions, added test skips, deleted test files, and net
    removed assertions), and net[(path, kind)] = [added minus removed, first added text] for each suppression kind."""
    notes, added_asserts, removed_asserts, net = [], {}, {}, {}

    def count(path, line, step):
        for kind, text in suppressions(line):
            entry = net.setdefault((path, kind), [0, None])
            entry[0] += step
            if step > 0:
                entry[1] = entry[1] or text
                notes.append(f"floor: {path}: added suppression `{text}`")
    mb = git(top, "merge-base", base, "HEAD").strip()
    untracked = sorted(git_paths(top, "ls-files", "--others", "--exclude-standard"))
    for p in paths:
        if p in own:
            continue
        if TEST_FILE.search(p) and not (top / p).exists():
            notes.append(f"floor: {p}: test file deleted")
    for p in paths:
        if p in own or p.endswith(".md") or p in untracked:
            continue
        # one file at a time, the pathspec literal, colour, external diff, textconv, binary detection and blank-empty
        # context (`diff.suppressBlankEmpty`) off, and hunk
        # lines taken by the hunk header's counts: no header-shaped content line, user diff setting, attribute or odd
        # path name can hide a line or move it to the wrong file (CPB-18)
        diff = git(top, "--literal-pathspecs", "-c", "diff.suppressBlankEmpty=false", "diff", "--no-color", "--no-renames", "--no-ext-diff", "--no-textconv",
                   "--text", "--unified=0", mb, "--", p)
        old_left = new_left = 0
        for raw in diff.split("\n"):
            if old_left or new_left:
                if raw.startswith("-") and old_left:
                    old_left -= 1
                    count(p, raw[1:], -1)
                    if ASSERT_LINE.search(raw[1:]):
                        removed_asserts[p] = removed_asserts.get(p, 0) + 1
                elif raw.startswith("+") and new_left:
                    new_left -= 1
                    line = raw[1:]
                    count(p, line, 1)
                    if "floor:" not in line:
                        m = TEST_SKIP.search(line)
                        if m:
                            notes.append(f"floor: {p}: added test skip `{m[0].strip()}`")
                    if ASSERT_LINE.search(line):
                        added_asserts[p] = added_asserts.get(p, 0) + 1
                elif raw.startswith(" "):
                    old_left, new_left = max(0, old_left - 1), max(0, new_left - 1)
                # "\ No newline at end of file" takes no count
                continue
            h = HUNK.match(raw)
            if h:
                old_left = 1 if h[2] is None else int(h[2])
                new_left = 1 if h[4] is None else int(h[4])
    for p in untracked:
        if p in own or p.endswith(".md") or not (top / p).is_file():
            continue
        try:
            content = (top / p).read_bytes().decode("utf-8", "replace")
        except OSError as e:
            notes.append(f"floor: {p}: not read ({e.strerror or e})")
            continue
        for line in content.split("\n"):
            count(p, line, 1)
            if "floor:" in line:
                continue
            m = TEST_SKIP.search(line)
            if m:
                notes.append(f"floor: {p}: added test skip `{m[0].strip()}`")
            if ASSERT_LINE.search(line):
                added_asserts[p] = added_asserts.get(p, 0) + 1
    for p in sorted(removed_asserts):
        rem, add = removed_asserts[p], added_asserts.get(p, 0)
        if rem > add:
            notes.append(f"floor: {p}: removed {rem - add} assertion(s) ({rem} removed, {add} added)")
    return notes, {k: v for k, v in net.items() if v[0] > 0}


def suppression_verdicts(net, live, in_contract):
    """(notes, gaps): each net added suppression is approved by a live task's `suppress` bullet whose glob matches the
    path and whose kinds include it, when that task's own contract also covers the path; otherwise a gap."""
    notes, gaps = [], []
    for (path, kind), (n, text) in sorted(net.items()):
        by = next((t["id"] for t in live for globs, kinds in t["suppress"]
                   if kind in kinds and in_contract(path, {"allow": globs, "forbid": []})
                   and in_contract(path, {"allow": t["allow"], "forbid": t["forbid"]})), None)
        if by:
            notes.append(f"suppression approved: {path} {kind} by {by}")
        else:
            gaps.append(f"unapproved suppression: {path}: {kind} (+{n}): `{text}`")
    return notes, gaps


def run_checks(tasks, top):
    """(notes, gaps) from running each distinct check of the live tasks once, in the plan's order."""
    def seconds(name, default):
        try:
            return max(1, int(os.environ.get(name, default)))
        except ValueError:
            return default

    limit, total = seconds("SDLC_CHECK_TIMEOUT", 900), seconds("SDLC_CHECKS_TOTAL", 1500)
    started = time.monotonic()
    notes, gaps, seen = [], [], {}
    for t in tasks:
        if t["not_needed"]:
            continue
        for cmd in t["checks"]:
            if cmd in seen:
                continue
            seen[cmd] = t["id"]
            left = int(total - (time.monotonic() - started))
            if left < 1:
                gaps.append(f"check failed: {t['id']} `{cmd}` not run: the checks' total time ({total} s) is used up")
                continue
            mine = min(limit, left)
            # its own process group, so a timeout kills what the command started too, not only the shell
            proc = subprocess.Popen(cmd, shell=True, cwd=top, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                    errors="replace", stdin=subprocess.DEVNULL, start_new_session=True)
            try:
                output = proc.communicate(timeout=mine)[0]
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except OSError:
                    proc.kill()
                try:
                    proc.communicate(timeout=5)
                except subprocess.TimeoutExpired:  # something left the group and holds the output: do not wait for it
                    pass
                gaps.append(f"check failed: {t['id']} `{cmd}` took over {mine} s")
                continue
            if proc.returncode != 0:
                tail = " ".join(output.split())[-300:]
                gaps.append(f"check failed: {t['id']} `{cmd}` (exit {proc.returncode}): {tail}")
            else:
                notes.append(f"check passed: {t['id']} `{cmd}`")
    return notes, gaps


EVIDENCE_FROM = "2026-12-03"
EVIDENCE_MARK = re.compile(r"\(\s*evidence\s*:\s*([^)]*?)\s*\)", re.I)
EVIDENCE_WORD = re.compile(r"evidence\s*:", re.I)


def ui_states_active(intent_text):
    """True when the intent's Coverage `UI states` bullet is present and not `N/A` (the rule `usability_line` uses)."""
    lines = section(intent_text, "Coverage")
    ui = (coverage_rows(lines)[0] if lines is not None else {}).get("UI states")
    items = [re.sub(r"^\s*(?:[-*]|\d+\.)\s+", "", l).strip() for l in ui or [] if l.strip()]
    return not (ui is None or empty_row(ui) or all(re.match(r"N/A\s*:", i, re.I) for i in items))


def evidence_problem(top, raw):
    """Why `raw` is no usable evidence in the work tree `top`, or None: it must be a path under `evidence/` (no symlink
    out of the repo, not ignored by git) to a non-empty file or to a folder holding one, and every `report.md` in it
    must say `Verdict: PASS`."""
    rel = Path(raw)
    if not raw or rel.is_absolute() or ".." in rel.parts or rel.parts == () or raw.strip("./") == "":
        return "is not a path inside the repo"
    if rel.parts[0] != "evidence":
        return "is not under `evidence/` (the runtime-verify skill writes there)"
    target = (top / raw).resolve()
    try:
        target.relative_to(top)
    except ValueError:
        return "resolves outside the repo"
    if target.is_file():
        files = [target]
    elif target.is_dir():
        files = [f for f in target.rglob("*") if f.is_file() and not f.is_symlink()]
    else:
        return "is missing"
    if not any(f.stat().st_size > 0 for f in files):
        return "is empty"
    reports = [f for f in files if f.name == "report.md"]
    if target.is_file():  # naming one file of a run (a screenshot) still answers to the run's report.md, here and in each folder above it up to evidence/
        folder = target.parent
        while folder != top and folder.is_relative_to(top / "evidence"):
            reports += [folder / "report.md"] if (folder / "report.md").is_file() else []
            folder = folder.parent
    for report in reports:
        verdict = re.search(r"^Verdict:\s*(\S+)", report.read_text(encoding="utf-8", errors="replace"), re.M)
        if not verdict or verdict[1] != "PASS":
            return "has a report.md that does not say `Verdict: PASS`"
    ignored = subprocess.run(["git", "-C", str(top), "check-ignore", "-q", "--", raw], capture_output=True)
    if ignored.returncode == 0:
        return "is ignored by git, so it would not reach the PR"
    return None


def evidence(plan_path, proof, result, top):
    """Gaps (CPB-24): a PASS Proof item that names `(evidence: <path>)` needs usable evidence (`evidence_problem`); a Proof
    item that says `evidence:` outside that form is a gap; an intent dated EVIDENCE_FROM or later whose UI states bullet
    is not `N/A` needs at least one Proof item that names evidence. Limits: an undated intent name or a plan without
    `## Tasks` skips the UI rule, and a marker wrapped over two lines is not read."""
    gaps, named = [], 0
    for n in sorted(proof):
        found = EVIDENCE_MARK.findall(proof[n])
        if EVIDENCE_WORD.search(proof[n]) and not found:
            gaps.append(f"proof {n} mentions evidence but not as `(evidence: <path>)`")
        for raw in found:
            named += 1
            if result.get(n, "").startswith("PASS"):
                problem = evidence_problem(top, raw)
                if problem:
                    gaps.append(f"proof {n} is PASS but its evidence {raw!r} {problem}")
    dated = re.match(r"(\d{4}-\d\d-\d\d)-", plan_path.name)
    intent = plan_path.with_name(plan_path.name[: -len(".plan.md")] + ".md") if plan_path.name.endswith(".plan.md") else None
    if dated and dated[1] >= EVIDENCE_FROM and intent is not None and intent.is_file() and not named \
            and ui_states_active(intent.read_text(encoding="utf-8")):
        gaps.append("the intent's UI states bullet is not `N/A` but no Proof item names evidence "
                    "(run the app, see the runtime-verify skill, and write `(evidence: <path>)`)")
    return gaps


REDGREEN_MARK = re.compile(r"\(\s*redgreen\s*:\s*([^;)]*?)\s*;\s*([^)]*?)\s*\)", re.I)
CRASH_EXITS = (126, 127)


def guardrails(text, top):
    """Gaps in an optional `## Guardrails` section (CPB-25): each numbered entry names an existing path after `->` in
    backticks, or says `none: <reason>`."""
    lines = section(text, "Guardrails")
    if lines is None:
        return []
    entries = numbered(lines, "Guardrails")
    if not entries:
        return ["`## Guardrails` has no numbered entries"]
    gaps = []
    for n in sorted(entries):
        entry = entries[n]
        path = re.search(r"->\s*`([^`]+)`", entry)
        if path:
            raw = path[1].split("::")[0]  # a test id `tests/x.py::test_y` names its file
            if Path(raw).is_absolute() or ".." in Path(raw).parts or not (top / raw).exists():
                gaps.append(f"guardrail {n} names `{raw}`, which is not a path in the repo")
        elif re.search(r"(?:^|->)\s*none\s*:\s*\S", entry, re.I):
            continue
        elif re.search(r"(?:^|->)\s*none\b", entry, re.I):
            gaps.append(f"guardrail {n} says none with no reason (`none: <reason>`)")
        else:
            gaps.append(f"guardrail {n} names no rule, test or check (`-> `<path>``) and gives no `none: <reason>`")
    return gaps


def run_in(cmd, cwd, seconds):
    """(exit code or None on a timeout, output) of a shell command in its own process group."""
    proc = subprocess.Popen(cmd, shell=True, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                            errors="replace", stdin=subprocess.DEVNULL, start_new_session=True)
    try:
        output = proc.communicate(timeout=seconds)[0]
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except OSError:
            proc.kill()
        try:
            proc.communicate(timeout=5)
        except subprocess.TimeoutExpired:
            pass
        return None, ""
    return proc.returncode, output


@contextlib.contextmanager
def scratch_copies(top, mb, tests=()):
    """(old, new): scratch copies of the merge base `mb` (the `tests` paths laid over it from the work tree) and of the
    branch's files, built the same way (no `.git`, no ignored files); dependency folders are linked into both. Removed
    on exit. Raises RuntimeError when the merge base cannot be copied."""
    with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as tmp2:
        old, new = Path(tmp), Path(tmp2)
        idx = Path(tmp2) / ".idx"  # a temporary index: checkout-index ignores export-ignore, as the branch copy does
        env = {**os.environ, "GIT_INDEX_FILE": str(idx)}
        made = subprocess.run(["git", "-C", str(top), "read-tree", mb], env=env, capture_output=True)
        out = subprocess.run(["git", "-C", str(top), "checkout-index", "-a", f"--prefix={old}/"], env=env, capture_output=True) if made.returncode == 0 else made
        idx.unlink(missing_ok=True)
        if out.returncode != 0:
            raise RuntimeError(f"could not copy the merge base {mb[:10]}")
        listed = git(top, "ls-files", "-z", "--cached", "--others", "--exclude-standard").split("\0")
        for rel in filter(None, listed):
            src = top / rel
            if src.is_symlink():
                (new / rel).parent.mkdir(parents=True, exist_ok=True)
                os.symlink(os.readlink(src), new / rel)
            elif src.is_file():
                (new / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, new / rel)
        for x in tests:
            src, dst = top / x, old / x
            dst.parent.mkdir(parents=True, exist_ok=True)
            if src.is_dir():
                shutil.copytree(src, dst, dirs_exist_ok=True)
            else:
                shutil.copy2(src, dst)
        for name in ("node_modules", ".venv", "venv"):
            for tree in (old, new):
                if (top / name).is_dir():
                    if os.path.lexists(tree / name):  # a dangling copy of a relative symlink would block the link
                        (tree / name).unlink() if (tree / name).is_symlink() else None
                    if not os.path.lexists(tree / name):
                        (tree / name).symlink_to(top / name, target_is_directory=True)
        yield old, new


def redgreen(plan_path, base=None):
    """(notes, gaps, count): each `(redgreen: <test paths>; <command>)` Proof item fails on the merge base with the
    branch's test files laid over it and passes in a scratch copy of the branch."""
    plan_path = Path(plan_path).resolve()
    proof = numbered(section(plan_path.read_text(encoding="utf-8"), "Proof"), "Proof")
    items = [(n, m[1].split(), m[2]) for n in sorted(proof) for m in REDGREEN_MARK.finditer(proof[n])]
    if not items:
        return ["no red-green proof in the plan"], [], 0
    top = Path(git(plan_path.parent, "rev-parse", "--show-toplevel").strip()).resolve()
    base, _ = changed_paths(top, base)
    mb = git(top, "merge-base", base, "HEAD").strip()
    try:
        limit = max(1, int(os.environ.get("SDLC_REDGREEN_TIMEOUT", "300")))
    except ValueError:
        limit = 300
    notes, gaps = [], []
    for n, tests, cmd in items:
        bad = [x for x in tests if Path(x).is_absolute() or ".." in Path(x).parts or not (top / x).exists()]
        if not tests or not cmd or bad:
            gaps.append(f"redgreen proof {n}: needs test paths that exist in the repo and a command ({', '.join(bad) or 'none given'})")
            continue
        try:
            with scratch_copies(top, mb, tests) as (old, new):
                red, red_out = run_in(cmd, old, limit)
                green, green_out = (None, "") if red in (None, 0) or red in CRASH_EXITS else run_in(cmd, new, limit)
        except RuntimeError as e:
            gaps.append(f"redgreen proof {n}: {e}")
            continue
        tail = " ".join(red_out.split())[-160:]
        if red is None:
            gaps.append(f"redgreen proof {n}: `{cmd}` took over {limit} s on the merge base")
        elif red in CRASH_EXITS:
            gaps.append(f"redgreen proof {n}: `{cmd}` could not run on the merge base (exit {red}): {tail}")
        elif red == 0:
            gaps.append(f"redgreen proof {n}: `{cmd}` passes on the merge base with the branch's tests, so it does not show the bug")
        else:
            if green is None:
                gaps.append(f"redgreen proof {n}: `{cmd}` took over {limit} s on the branch")
            elif green != 0:
                gaps.append(f"redgreen proof {n}: `{cmd}` fails on the branch (exit {green}): {' '.join(green_out.split())[-160:]}")
            else:
                notes.append(f"redgreen proof {n}: red on the merge base (exit {red}), green on the branch")
    return notes, gaps, len(items)


ORACLE_OPEN = re.compile(r"\(\s*oracle\s*:", re.I)


def oracle_marks(item):
    """[(command, ignore pattern or None)] for each `(oracle: <command>[; ignore: <regex>])` in a Proof item, and the
    number of `oracle:` openings that could not be read (no closing parenthesis). The command may hold balanced
    parentheses, quotes and semicolons; the ignore part starts at the last `; ignore:`."""
    marks, unread = [], 0
    for m in ORACLE_OPEN.finditer(item):
        depth, quote, end = 1, None, None
        for i in range(m.end(), len(item)):
            c = item[i]
            if quote:
                quote = None if c == quote else quote
            elif c in "'\"":
                quote = c
            elif c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
                if depth == 0:
                    end = i
                    break
        if end is None:
            unread += 1
            continue
        body = item[m.end():end].strip()
        split = re.search(r";\s*ignore\s*:\s*(?!.*;\s*ignore\s*:)(.*)$", body, re.I | re.S)
        marks.append((body[:split.start()].strip(), split[1].strip()) if split else (body, None))
    return marks, unread


def oracle(plan_path, base=None):
    """(notes, gaps, count): each `(oracle: <command>[; ignore: <regex>])` Proof item gives the same exit code and the
    same output (lines matching the ignore pattern left out) on the merge base and on the branch; a command that
    fails on the merge base compared nothing and is a gap."""
    plan_path = Path(plan_path).resolve()
    proof = numbered(section(plan_path.read_text(encoding="utf-8"), "Proof"), "Proof")
    items, notes, gaps = [], [], []
    for n in sorted(proof):
        marks, unread = oracle_marks(proof[n])
        items += [(n, c, i) for c, i in marks]
        if unread:
            gaps.append(f"oracle proof {n}: an `oracle:` marker has no closing parenthesis")
    if not items and not gaps:
        return ["no oracle comparison in the plan"], [], 0
    top = Path(git(plan_path.parent, "rev-parse", "--show-toplevel").strip()).resolve()
    base, _ = changed_paths(top, base)
    mb = git(top, "merge-base", base, "HEAD").strip()
    try:
        limit = max(1, int(os.environ.get("SDLC_REDGREEN_TIMEOUT", "300")))
    except ValueError:
        limit = 300
    for n, cmd, ignore in items:
        try:
            skip = re.compile(ignore) if ignore else None
        except re.error as e:
            gaps.append(f"oracle proof {n}: the ignore pattern is not a regex ({e})")
            continue
        if not cmd:
            gaps.append(f"oracle proof {n}: needs a command")
            continue
        try:
            with scratch_copies(top, mb) as (old, new):
                a, a_out = run_in(cmd, old, limit)
                b, b_out = (None, "") if a is None else run_in(cmd, new, limit)
        except RuntimeError as e:
            gaps.append(f"oracle proof {n}: {e}")
            continue
        keep = lambda out: [x for x in out.splitlines() if not (skip and skip.search(x))]
        if a is None or b is None:
            gaps.append(f"oracle proof {n}: `{cmd}` took over {limit} s on the {'merge base' if a is None else 'branch'}")
        elif a != 0:
            gaps.append(f"oracle proof {n}: `{cmd}` fails on the merge base (exit {a}), so nothing was compared: {' '.join(a_out.split())[-120:]}")
        elif a != b:
            gaps.append(f"oracle proof {n}: `{cmd}` exits {a} on the merge base and {b} on the branch")
        elif keep(a_out) != keep(b_out):
            first = next((i for i, (x, y) in enumerate(zip(keep(a_out), keep(b_out))) if x != y), min(len(keep(a_out)), len(keep(b_out))))
            x, y = keep(a_out), keep(b_out)
            gaps.append(f"oracle proof {n}: output differs at line {first + 1}: base {(x[first] if first < len(x) else '<end>')[:80]!r}, branch {(y[first] if first < len(y) else '<end>')[:80]!r}")
        elif not keep(a_out):
            gaps.append(f"oracle proof {n}: `{cmd}` printed nothing to compare (or the ignore pattern hid every line)")
        else:
            notes.append(f"oracle proof {n}: same exit code and output on the merge base and the branch ({len(keep(a_out))} lines)")
    return notes, gaps, len(items) + len(gaps) * (not items)


def converge(plan_path, base=None, checks=False, find_map_tool=map_tool):
    """(notes, gaps) for a plan file in a git work tree."""
    plan_path = Path(plan_path).resolve()
    text = plan_path.read_text(encoding="utf-8")
    tasks = parse_tasks(text)
    if tasks is None:
        notes = [f"{plan_path.name}: no `## Tasks` section; nothing to compare"]
        try:  # the floor notes still help the reviewer; a repo with no base to compare with just has none
            top = Path(git(plan_path.parent, "rev-parse", "--show-toplevel").strip()).resolve()
            base, paths = changed_paths(top, base)
            own = {plan_path.relative_to(top).as_posix()}
            if plan_path.name.endswith(".plan.md"):
                own.add(plan_path.relative_to(top).as_posix()[: -len(".plan.md")] + ".md")
            notes += floor_notes(top, base, paths, own)[0]
        except (Malformed, ValueError, OSError):
            pass
        return notes, []
    top = Path(git(plan_path.parent, "rev-parse", "--show-toplevel").strip()).resolve()
    base, paths = changed_paths(top, base)
    own = {plan_path.relative_to(top).as_posix()}
    if plan_path.name.endswith(".plan.md"):
        own.add(plan_path.relative_to(top).as_posix()[: -len(".plan.md")] + ".md")
    stem = plan_path.name[: -len(".plan.md")] if plan_path.name.endswith(".plan.md") else None
    folder, stems = plan_path.parent.relative_to(top).as_posix(), intent_stems(plan_path.parent)
    stems = stems if stem is None or stem in stems else sorted(stems + [stem], key=len, reverse=True)
    flow_of_intent = lambda q: stem is not None and q.rpartition("/")[0] == ("" if folder == "." else folder) and \
        flow_owner(q.rpartition("/")[2], stems) == stem
    in_contract = guard().in_contract
    live = [t for t in tasks if not t["not_needed"]]
    contracts = {t["id"]: {"allow": t["allow"], "forbid": t["forbid"]} for t in live}
    notes, gaps = [f"{len(paths)} changed path(s) since the merge base with {base}"], []
    for p in paths:
        if p in own or flow_of_intent(p):
            continue
        if not any(in_contract(p, c) for c in contracts.values()):
            gaps.append(f"outside every task: {p}")
    for t in tasks:
        if t["not_needed"]:
            notes.append(f"{t['id']} not needed: {t['not_needed']}")
        elif not any(in_contract(p, contracts[t["id"]]) for p in paths):
            gaps.append(f"{t['id']} ({t['title']}) changed none of its files")
    more_notes, net = floor_notes(top, base, paths, own | {p for p in paths if flow_of_intent(p)})
    notes += more_notes
    more_notes, more_gaps = suppression_verdicts(net, live, in_contract)
    notes += more_notes
    gaps += more_gaps
    proof = numbered(section(text, "Proof"), "Proof")
    result = numbered(section(text, "Result"), "Result")
    if not proof:
        gaps.append("no numbered `## Proof` items")
    for n in sorted(proof):
        if n not in result:
            gaps.append(f"proof {n} has no result")
        elif not RESULT.match(result[n]):
            gaps.append(f"result {n} does not begin with PASS, FAIL or `not run: <reason>`: {result[n][:60]!r}")
        elif result[n].startswith("FAIL"):
            notes.append(f"proof {n} recorded FAIL")
    for n in sorted(set(result) - set(proof)):
        gaps.append(f"result {n} has no proof item")
    more_notes, more_gaps = trace(plan_path, proof)
    notes += more_notes
    gaps += more_gaps
    gaps += evidence(plan_path, proof, result, top)
    gaps += guardrails(text, top)
    if not top.joinpath(*MAP_DIR).is_dir() and any(p.startswith("/".join(MAP_DIR) + "/") for p in paths):
        notes.append("map not checked: this branch deletes docs/map/")
    elif top.joinpath(*MAP_DIR).is_dir() and any(not (p in own or flow_of_intent(p)) for p in paths):
        tool = find_map_tool()
        if tool is None:
            notes.append("map not checked: no ambysto-graph")
        else:
            more_notes, items = check_map(top, tool)
            notes += more_notes
            gaps += [f"map: {i}" for i in items]
    if checks and not gaps:  # only once nothing else is missing: the checks are the last, and the slow, step
        more_notes, gaps = run_checks(tasks, top)
        notes += more_notes
    return notes, gaps


TESTS_FIRST = "Tests first:"


def tests_first_lines(text):
    """The text after `Tests first:` on each plan line that starts with it, outside fenced code blocks (CPB-32)."""
    out, fenced = [], False
    for line in text.splitlines():
        if line.startswith("```"):
            fenced = not fenced
        elif not fenced and line.startswith(TESTS_FIRST):
            out.append(line[len(TESTS_FIRST):].strip())
    return out


def intent_status(text):
    """The first word of the `status:` line in the intent's frontmatter, or None."""
    if not text.startswith("---") or "\n---" not in text[3:]:
        return None
    head = text[3:].split("\n---", 1)[0]
    m = re.search(r"^status:[ \t]*([^\s#]+)", head, re.M)
    word = m[1].strip("\"'.,;:").lower() if m else ""  # `"draft"`, `draft.` are still draft
    return word or None  # `""` is no status


def analyze(plan_path):
    """(notes, gaps) for a plan before its first dispatch (CPB-32): the plan against its intent, and its tests-first
    lock. It reads the two files only; it runs no command and no git."""
    plan_path = Path(plan_path).resolve()
    text = plan_path.read_text(encoding="utf-8")
    notes, gaps = [], []
    intent = plan_path.with_name(plan_path.name[: -len(".plan.md")] + ".md") if plan_path.name.endswith(".plan.md") else None
    if intent is None or not intent.is_file():
        gaps.append(f"no intent beside the plan (`{intent.name if intent else '<stem>.md'}` for `<stem>.plan.md`)")
    elif intent_status(intent.read_text(encoding="utf-8")) in (None, "draft"):
        gaps.append(f"{intent.name} is not approved (its frontmatter `status:` is missing or `draft`)")
    tasks = parse_tasks(text)
    if tasks is None:
        gaps.append("no `## Tasks` section")
    proof = numbered(section(text, "Proof"), "Proof")
    if not proof:
        gaps.append("no numbered `## Proof` items")
    elif intent is not None and intent.is_file():
        more_notes, more_gaps = trace(plan_path, proof)
        notes += more_notes
        gaps += more_gaps
    lines = tests_first_lines(text)
    if len(lines) != 1:
        gaps.append(f"{len(lines)} `Tests first:` lines; write one: `Tests first: T<n>` or `Tests first: not needed: <reason>`")
        return notes, gaps
    value = lines[0]
    if re.fullmatch(r"not needed:\s*\S.*", value):
        notes.append(f"tests first not needed: {value[len('not needed:'):].strip()}")
        return notes, gaps
    if not re.fullmatch(r"T\d+", value):
        gaps.append(f"`Tests first: {value}`: write `Tests first: T<n>` or `Tests first: not needed: <reason>`")
        return notes, gaps
    if tasks is None:
        return notes, gaps
    found = [t for t in tasks if t["id"] == value]
    if not found:
        gaps.append(f"`Tests first: {value}` names no task of the plan")
        return notes, gaps
    test = found[0]
    if test["not_needed"]:
        gaps.append(f"`Tests first: {value}` names a task marked `not needed`")
        return notes, gaps
    others = [t for t in tasks if t is not test and not t["not_needed"]]
    if not others:
        gaps.append(f"{value} is the plan's only live task: the code needs a task of its own, which forbids {value}'s paths")
    for t in others:
        missing = [g for g in test["allow"] if g not in t["forbid"]]
        if missing:
            gaps.append(f"{t['id']} does not forbid the locked test path(s) of {value}: "
                        + " ".join(f"`{g}`" for g in missing) + " (write each, as written there, in its `- forbid:`)")
    in_contract = guard().in_contract
    contract = {"allow": test["allow"], "forbid": test["forbid"]}
    items = [(m[1].split(), m[2]) for n in sorted(proof) for m in REDGREEN_MARK.finditer(proof[n])]
    safe = lambda x: not Path(x).is_absolute() and ".." not in Path(x).parts and in_contract(x, contract)
    if not any(tests and cmd.strip() and all(safe(x) for x in tests) for tests, cmd in items):
        gaps.append(f"no Proof item proves {value}'s tests red then green: write `(redgreen: <test paths>; <command>)` "
                    f"with test paths inside {value}'s `allow`")
    else:
        notes.append(f"tests first: {value}, locked for {len(others)} other task(s)")
    return notes, gaps


def self_test():
    failures = []

    def expect(name, got, want):
        if got != want:
            failures.append(f"{name}: got {got!r}, want {want!r}")

    def refused(name, fn):
        try:
            fn()
            failures.append(f"{name}: not refused")
        except Malformed:
            pass

    expect("clarify clean", clarify("# I\n\n## Open questions\n\nNone.\n"), [])
    expect("clarify marker", len(clarify("Do [NEEDS CLARIFICATION: which?]\n## Open questions\nNone.\n")), 1)
    expect("clarify open", len(clarify("## Open questions\n\n1. Which account?\n")), 1)
    expect("clarify missing", clarify("# I\n"), ["no `## Open questions` section"])
    expect("clarify None then a list", len(clarify("## Open questions\nNone, but:\n- which account?\n")), 1)
    expect("clarify Nonetheless", len(clarify("## Open questions\nNonetheless, one thing.\n")), 1)
    expect("clarify None with a reason", clarify("## Open questions\nNone. Decided by the owner on 2026-11-10.\n"), [])
    expect("clarify fenced heading", len(clarify("```\n## Open questions\nNone\n```\n")), 1)
    expect("clarify named in code", clarify("Mark it as `[NEEDS CLARIFICATION: q]`.\n```\n[NEEDS CLARIFICATION: x]\n```\n"
                                            "## Open questions\nNone.\n"), [])

    task = "### T1 (builder, parallel) Build a\n- allow: `src/**` `README.md`\n- forbid: `src/x.py`\n- check: `make test`\n"
    expect("parse", parse_tasks(f"## Tasks\n\n{task}\n## Steps\n"),
           [{"id": "T1", "who": "builder", "parallel": True, "title": "Build a", "allow": ["src/**", "README.md"],
             "forbid": ["src/x.py"], "checks": ["make test"], "not_needed": None, "suppress": []}])
    expect("no tasks", parse_tasks("## Steps\n1. x\n"), None)
    expect("check keeps inner text", parse_tasks("## Tasks\n### T2 (main) M\n- allow: `a`\n- check: `sh -c 'x | y'`\n")[0]["checks"],
           ["sh -c 'x | y'"])
    refused("unknown bullet", lambda: parse_tasks(f"## Tasks\n{task}- files: `x`\n"))
    refused("bad heading", lambda: parse_tasks("## Tasks\n### Task one\n- allow: `a`\n- check: `x`\n"))
    refused("untick glob", lambda: parse_tasks("## Tasks\n### T1 (main) M\n- allow: src/**\n- check: `x`\n"))
    refused("text beside globs", lambda: parse_tasks("## Tasks\n### T1 (main) M\n- allow: `a` and `b`\n- check: `x`\n"))
    refused("no allow", lambda: parse_tasks("## Tasks\n### T1 (main) M\n- check: `x`\n"))
    refused("no check", lambda: parse_tasks("## Tasks\n### T1 (main) M\n- allow: `a`\n"))
    refused("duplicate id", lambda: parse_tasks(f"## Tasks\n{task}{task}"))
    refused("empty section", lambda: parse_tasks("## Tasks\nprose only\n"))
    refused("two sections", lambda: parse_tasks(f"## Tasks\n{task}## Tasks\n{task}"))
    refused("two commands in one check", lambda: parse_tasks("## Tasks\n### T1 (main) M\n- allow: `a`\n- check: `make test` `make lint`\n"))
    expect("suppress bullets", parse_tasks("## Tasks\n### T1 (main) M\n- allow: `a`\n- suppress: `a/**` `b.py` noqa type-ignore\n"
                                           "- suppress: `c.ts` ts-ignore\n- check: `x`\n")[0]["suppress"],
           [(["a/**", "b.py"], ["noqa", "type-ignore"]), (["c.ts"], ["ts-ignore"])])
    refused("suppress with no glob", lambda: parse_tasks("## Tasks\n### T1 (main) M\n- allow: `a`\n- suppress: noqa\n- check: `x`\n"))
    refused("suppress with no kind", lambda: parse_tasks("## Tasks\n### T1 (main) M\n- allow: `a`\n- suppress: `a`\n- check: `x`\n"))
    refused("suppress with an unknown kind",
            lambda: parse_tasks("## Tasks\n### T1 (main) M\n- allow: `a`\n- suppress: `a` noqa whatever\n- check: `x`\n"))
    expect("Tasks heading that goes on", parse_tasks(f"## Tasks (dispatch)\n{task}")[0]["id"], "T1")
    refused("a proof number twice", lambda: numbered(["1. a", "1. b"], "Proof"))

    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        fake = d / "fake-flow-tool.py"
        fake.write_text("import sys, time\n"
                        "text = open(sys.argv[2]).read()\n"
                        "if 'SLOW' in text: time.sleep(5)\n"
                        "if sys.argv[1] == 'validate':\n"
                        "    if 'BAD' in text: print('error decision-one-branch nodes[1]: one exit'); sys.exit(1)\n"
                        "    print('ok'); sys.exit(0)\n"
                        "if 'NORENDER' in text: print('render: layout error'); sys.exit(2)\n"
                        "open(sys.argv[4], 'w').write('HTML ' + text)\n")
        tool = [sys.executable, str(fake)]
        cov = ("## Coverage\n- Who: me\n- Trigger: a click\n- Main path: a, b\n- Branches and failures:\n  - none found: a note\n"
               "- Business rules: N/A: none\n- Data and states: N/A: no data\n- Security and privacy: N/A: none\n"
               "- UI states: N/A: no screen\n- Limits: 1 s\n")
        head = "# I\n## Outcome\n1. x\n" + cov + "## Open questions\nNone.\n"
        intent = d / "2026-01-01-x.md"

        def run_clarify(flow, files=None, timeout=FLOW_TIMEOUT, tool=tool, text=None):
            for f in d.glob("2026-01-01-x.*"):
                f.unlink()
            for name, body in (files or {}).items():
                (d / name).write_text(body)
            intent.write_text((head if text is None else text) + flow)
            return clarify_intent(intent, tool, timeout)

        expect("intent clean, no flow needed", run_clarify("Flow: not needed: one linear step\n"), ([], []))
        expect("coverage missing", run_clarify("Flow: not needed: x\n", text="## Open questions\nNone.\n")[1],
               ["no `## Coverage` section"])
        for new in ("Business rules", "Security and privacy", "UI states"):
            cut = "\n".join(l for l in head.split("\n") if not l.startswith(f"- {new}:"))
            expect(f"coverage {new} missing", run_clarify("Flow: not needed: x\n", text=cut)[1],
                   [f"`## Coverage` has no `- {new}:` bullet"])
        expect("coverage label missing", run_clarify("Flow: not needed: x\n", text=head.replace("- Limits: 1 s\n", ""))[1],
               ["`## Coverage` has no `- Limits:` bullet"])
        expect("coverage label twice", run_clarify("Flow: not needed: x\n", text=head.replace("- Limits: 1 s\n", "- Limits: 1 s\n- Who: you\n"))[1],
               ["`## Coverage` gives `Who` twice"])
        for empty in ("", " N/A", " TBD", " ?", " N/A:", " n/a: tbd"):
            expect(f"coverage empty {empty!r}", run_clarify("Flow: not needed: x\n", text=head.replace("- Trigger: a click", "- Trigger:" + empty))[1],
                   ["`## Coverage` `Trigger` is empty (write it, or `N/A: <reason>`)"])
        for empty in (" N/A.", " TBD.", "\n  - TBD", "\n  - ?\n  - N/A"):
            expect(f"coverage empty {empty!r}", run_clarify("Flow: not needed: x\n", text=head.replace("- Limits: 1 s", "- Limits:" + empty))[1],
                   ["`## Coverage` `Limits` is empty (write it, or `N/A: <reason>`)"])
        expect("coverage: a sub-bullet is content", run_clarify("Flow: not needed: x\n", text=head.replace("- Limits: 1 s", "- Limits:\n  - 1 s"))[1], [])
        expect("coverage: a bullet in a fence does not count",
               run_clarify("Flow: not needed: x\n", text=head.replace("- Limits: 1 s\n", "```\n- Limits: 1 s\n```\n"))[1],
               ["`## Coverage` has no `- Limits:` bullet"])
        expect("coverage: an unindented line ends a bullet",
               run_clarify("Flow: not needed: x\n", text=head.replace("- Limits: 1 s\n", "- Limits:\nsome prose\n"))[1],
               ["`## Coverage` `Limits` is empty (write it, or `N/A: <reason>`)"])
        expect("an approved intent without Coverage fails too", run_clarify("Flow: not needed: x\n",
               text="---\nstatus: shipped (PR #1)\n---\n## Open questions\nNone.\n")[1], ["no `## Coverage` section"])
        ui_head = head.replace("- UI states: N/A: no screen", "- UI states: a form, then a thanks page")
        nu = "no `Usability:` line (the UI states bullet is not `N/A`: list the 3-5 tasks, or write `Usability: not needed: <reason>`)"
        expect("UI states with text, no Usability line", run_clarify("Flow: not needed: x\n", text=ui_head)[1], [nu])
        expect("Usability not needed with a reason", run_clarify("Flow: not needed: x\nUsability: not needed: no screen change\n", text=ui_head)[1], [])
        expect("Usability with tasks", run_clarify("Flow: not needed: x\nUsability: 1 sign up, 2 find the invoice; tested by 3 customers\n", text=ui_head)[1], [])
        for bare in ("Usability:", "Usability: ", "Usability: TBD", "Usability: ?", "Usability: tbd."):
            expect(f"Usability empty {bare!r}", run_clarify(f"Flow: not needed: x\n{bare}\n", text=ui_head)[1],
                   ["`Usability:` is empty (list the 3-5 tasks, or write `not needed: <reason>`)"])
        expect("Usability not needed without a reason", run_clarify("Flow: not needed: x\nUsability: not needed\n", text=ui_head)[1],
               ["`Usability: not needed` gives no reason"])
        expect("Usability Not needed (capitalised) without a reason", run_clarify("Flow: not needed: x\nUsability: Not needed\n", text=ui_head)[1],
               ["`Usability: not needed` gives no reason"])
        expect("Usability Not needed: with a reason", run_clarify("Flow: not needed: x\nUsability: Not needed: admin only\n", text=ui_head)[1], [])
        expect("UI states N/A as the first sub-bullet, no Usability line",
               run_clarify("Flow: not needed: x\n", text=head.replace("- UI states: N/A: no screen", "- UI states:\n  - N/A: no screen"))[1], [])
        expect("UI states: one sub-bullet N/A, another a screen, no Usability line",
               run_clarify("Flow: not needed: x\n", text=head.replace("- UI states: N/A: no screen", "- UI states:\n  - N/A: admin page unchanged\n  - signup form: loading, error"))[1], [nu])
        expect("two Usability lines", run_clarify("Flow: not needed: x\nUsability: a\nUsability: b\n", text=ui_head)[1], ["2 `Usability:` lines; write one"])
        expect("Usability in a fence is not the line", run_clarify("Flow: not needed: x\n```\nUsability: a\n```\n", text=ui_head)[1], [nu])
        expect("UI states N/A: CLI, no Usability line", run_clarify("Flow: not needed: x\n", text=head.replace("N/A: no screen", "N/A: CLI"))[1], [])
        expect("UI states with sub-bullets, no Usability line", run_clarify("Flow: not needed: x\n", text=head.replace("- UI states: N/A: no screen", "- UI states:\n  - loading"))[1], [nu])
        expect("no Flow line", run_clarify("")[1], ["no `Flow:` line (name the flow files, or write `Flow: not needed: <reason>`)"])
        expect("two Flow lines", run_clarify("Flow: not needed: a\nFlow: not needed: b\n")[1], ["2 `Flow:` lines; write one"])
        expect("Flow in a fence is not the line", run_clarify("```\nFlow: not needed: a\n```\n")[1][0][:15], "no `Flow:` line")
        expect("not needed without a reason", run_clarify("Flow: not needed\n")[1], ["`Flow: not needed` gives no reason"])
        expect("no flow named", run_clarify("Flow: see below\n")[1],
               ["the `Flow:` line names no `*.flow.json` file and does not say `not needed: <reason>`"])
        expect("a name outside the folder", run_clarify("Flow: `../2026-01-01-x.a.flow.json`\n")[1][0],
               "flow `../2026-01-01-x.a.flow.json`: name it `2026-01-01-x.<name>.flow.json`, beside the intent")
        expect("a name with a slash under the stem", run_clarify("Flow: `2026-01-01-x.sub/a.flow.json`\n")[1],
               ["flow `2026-01-01-x.sub/a.flow.json`: name it `2026-01-01-x.<name>.flow.json`, beside the intent"])
        expect("a name with a backslash", run_clarify("Flow: `2026-01-01-x.sub\\a.flow.json`\n")[1],
               ["flow `2026-01-01-x.sub\\a.flow.json`: name it `2026-01-01-x.<name>.flow.json`, beside the intent"])
        for bad in ("2026-01-01-x..flow.json", "2026-01-01-x..a.flow.json", "2026-01-01-xyz.a.flow.json", "2026-01-01-y.long.a.flow.json"):
            expect(f"a name not `<stem>.<name>`: {bad}", run_clarify(f"Flow: `{bad}`\n", {bad: "{}"})[1],
                   [f"flow `{bad}`: name it `2026-01-01-x.<name>.flow.json`, beside the intent"])
        expect("not needed that names a flow", run_clarify("Flow: not needed: `2026-01-01-x.a.flow.json` is a sketch\n",
                                                           {"2026-01-01-x.a.flow.json": "BAD"})[1],
               ["`Flow: not needed` names `2026-01-01-x.a.flow.json`: name the flows without `not needed`, or delete the file",
                "flow `2026-01-01-x.a.flow.json` is not named on the `Flow:` line"])
        expect("another intent's name", run_clarify("Flow: `other.a.flow.json`\n")[1][0][:26], "flow `other.a.flow.json`: ")
        expect("a named flow missing", run_clarify("Flow: `2026-01-01-x.a.flow.json`\n")[1],
               ["flow `2026-01-01-x.a.flow.json` is named but missing"])
        good = {"2026-01-01-x.a.flow.json": "{}", "2026-01-01-x.a.flow.html": "HTML {}"}
        notes, gaps = run_clarify("Flow: `2026-01-01-x.a.flow.json` (a user flow)\n", good)
        expect("a flow checked", (notes, gaps), (["flow `2026-01-01-x.a.flow.json`: valid, and `2026-01-01-x.a.flow.html` is its fresh render"], []))
        expect("a flow not named", run_clarify("Flow: not needed: x\n", good)[1],
               ["flow `2026-01-01-x.a.flow.json` is not named on the `Flow:` line"])
        expect("a validate error", run_clarify("Flow: `2026-01-01-x.a.flow.json`\n", {**good, "2026-01-01-x.a.flow.json": "BAD"})[1],
               ["flow `2026-01-01-x.a.flow.json`: validate failed (exit 1): error decision-one-branch nodes[1]: one exit"])
        expect("the HTML missing", run_clarify("Flow: `2026-01-01-x.a.flow.json`\n", {"2026-01-01-x.a.flow.json": "{}"})[1],
               ["flow `2026-01-01-x.a.flow.json`: `2026-01-01-x.a.flow.html` is missing"])
        stale = run_clarify("Flow: `2026-01-01-x.a.flow.json`\n", {**good, "2026-01-01-x.a.flow.html": "HTML old"})[1]
        expect("the HTML stale", [g.split(";")[0] for g in stale],
               ["flow `2026-01-01-x.a.flow.json`: `2026-01-01-x.a.flow.html` is not a fresh render of it"])
        expect("a render failure", run_clarify("Flow: `2026-01-01-x.a.flow.json`\n", {**good, "2026-01-01-x.a.flow.json": "NORENDER"})[1],
               ["flow `2026-01-01-x.a.flow.json`: render failed (exit 2): render: layout error"])
        expect("CRLF in the checked-out HTML is not stale",
               run_clarify("Flow: `2026-01-01-x.a.flow.json`\n", {"2026-01-01-x.a.flow.json": "{\n}", "2026-01-01-x.a.flow.html": "HTML {\r\n}"})[1], [])
        run_clarify("Flow: `2026-01-01-x.a.flow.json`\n", {"2026-01-01-x.real.json": "{}", "2026-01-01-x.a.flow.html": "HTML {}"})
        (d / "2026-01-01-x.a.flow.json").symlink_to(d / "2026-01-01-x.real.json")
        expect("a flow that is a link", clarify_intent(intent, tool, FLOW_TIMEOUT)[1],
               ["flow `2026-01-01-x.a.flow.json` or its `.flow.html` is a link; commit the file itself"])
        run_clarify("Flow: `2026-01-01-x.a.flow.json`\n", {"2026-01-01-x.a.flow.json": "{}", "2026-01-01-x.real.html": "HTML {}"})
        (d / "2026-01-01-x.a.flow.html").symlink_to(d / "2026-01-01-x.real.html")
        expect("a flow whose HTML is a link", clarify_intent(intent, tool, FLOW_TIMEOUT)[1],
               ["flow `2026-01-01-x.a.flow.json` or its `.flow.html` is a link; commit the file itself"])
        run_clarify("Flow: `2026-01-01-x.a.flow.json`\n", {**good, "2026-01-01-x.real.html": "x"})
        (d / "2026-01-01-x.a.html").symlink_to(d / "2026-01-01-x.real.html")
        expect("an unrelated .html link is not the flow's", clarify_intent(intent, tool, FLOW_TIMEOUT)[1], [])
        expect("a flow named twice is checked once",
               run_clarify("Flow: `2026-01-01-x.a.flow.json` and again `2026-01-01-x.a.flow.json`\n", good),
               (["flow `2026-01-01-x.a.flow.json`: valid, and `2026-01-01-x.a.flow.html` is its fresh render"], []))
        expect("a plan file is not an intent that owns flows",
               run_clarify("Flow: `2026-01-01-x.plan.a.flow.json`\n", {"2026-01-01-x.plan.md": "p\n",
                           "2026-01-01-x.plan.a.flow.json": "{}", "2026-01-01-x.plan.a.flow.html": "HTML {}"})[1], [])
        run_clarify("Flow: not needed: x\n", {"2026-01-01-x.trial.b.flow.json": "{}", "2026-01-01-x.trial.b.flow.html": "HTML {}"})
        longer = d / "2026-01-01-x.trial.md"
        longer.write_text(head + "Flow: `2026-01-01-x.trial.b.flow.json`\n")
        expect("a longer intent's flows belong to it, not to the shorter one", clarify_intent(intent, tool, FLOW_TIMEOUT), ([], []))
        expect("and the longer intent names them", clarify_intent(longer, tool, FLOW_TIMEOUT)[1], [])
        longer.unlink()
        expect("a slow tool", run_clarify("Flow: `2026-01-01-x.a.flow.json`\n", {**good, "2026-01-01-x.a.flow.json": "SLOW"}, timeout=1)[1],
               ["flow `2026-01-01-x.a.flow.json`: the flow tool took over 1 s"])
        expect("no tool: a note, never a check", run_clarify("Flow: `2026-01-01-x.a.flow.json`\n", good, tool=None),
               (["flows not checked: no flow tool installed (`ambysto-graph`, or the `graph` skill)"], []))
        saved = {k: os.environ.get(k) for k in ("HOME", "USERPROFILE", "PATH")}
        os.environ.update(HOME=tmp, USERPROFILE=tmp, PATH=tmp)
        try:
            expect("no tool found on an empty PATH and HOME", flow_tool(), None)
        finally:
            for k, v in saved.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
        run_clarify("Flow: not needed: one step\n")
        out = subprocess.run([sys.executable, __file__, "clarify", str(intent)], capture_output=True, text=True)
        expect("cli clarify", (out.returncode, out.stdout.splitlines()[-1][:13]), (0, "PASS: clarify"))
        # the CLI finds the flow tool: `ambysto-graph` on PATH first, else the graph skill under HOME, else none
        run_clarify("Flow: `2026-01-01-x.a.flow.json`\n", good)
        empty, bin_dir, home = d / "empty", d / "bin", d / "home"
        empty.mkdir()
        bin_dir.mkdir()
        exe = bin_dir / ("ambysto-graph.bat" if os.name == "nt" else "ambysto-graph")
        exe.write_text(f'@"{sys.executable}" "{fake}" %*\n' if os.name == "nt" else f'#!/bin/sh\nexec "{sys.executable}" "{fake}" "$@"\n')
        exe.chmod(0o755)
        skill = home / ".claude" / "skills" / "graph" / "scripts"
        skill.mkdir(parents=True)
        shutil.copy(fake, skill / "graph.py")
        for case, path_dir, home_dir, want in (("ambysto-graph on PATH", bin_dir, empty, "flow `2026-01-01-x.a.flow.json`: valid"),
                                               ("the graph skill under HOME", empty, home, "flow `2026-01-01-x.a.flow.json`: valid"),
                                               ("neither", empty, empty, "flows not checked: no flow tool installed")):
            env = {**os.environ, "PATH": str(path_dir), "HOME": str(home_dir), "USERPROFILE": str(home_dir)}
            out = subprocess.run([sys.executable, __file__, "clarify", str(intent)], capture_output=True, text=True, env=env)
            expect(f"cli clarify finds the flow tool: {case}", (out.returncode, out.stdout.splitlines()[0][:len(want)]), (0, want))

    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        run = lambda *a: subprocess.run(["git", "-C", tmp, *a], check=True, capture_output=True)
        run("init", "-q", "-b", "main")
        run("config", "user.email", "t@example.com")
        run("config", "user.name", "t")
        (repo / "intent").mkdir()
        (repo / "README.md").write_text("r\n")
        run("add", ".")
        run("commit", "-qm", "base")
        run("checkout", "-qb", "work")
        plan = repo / "intent" / "x.plan.md"
        tasks = ("## Tasks\n### T1 (builder) A\n- allow: `src/**`\n- forbid: `src/secret.py`\n- check: `t`\n"
                 "### T2 (main) B\n- allow: `docs/*.md`\n- check: `t`\n")
        proof = "## Proof\n1. tests\n2. build\n"
        plan.write_text(tasks + proof + "## Result\n1. PASS 3 tests\n2. not run: no build here\n")
        (repo / "intent" / "x.md").write_text("i\n")
        (repo / "src" / "deep").mkdir(parents=True)
        (repo / "src" / "deep" / "a.py").write_text("a\n")
        (repo / "docs").mkdir()
        (repo / "docs" / "n.md").write_text("n\n")
        run("add", ".")
        run("commit", "-qm", "work")
        notes, gaps = converge(plan)
        expect("converge clean", gaps, [])
        # tracing: an intent with `## Coverage` has every top-level Outcome item named by a Proof item
        intent_x = repo / "intent" / "x.md"
        intent_x.write_text("## Outcome\n1. one\n   1. a sub-item is not an Outcome item\n2. two\n## Coverage\n- Who: me\n")
        plan.write_text(tasks + "## Proof\n1. tests (O1)\n2. build (O2, O1)\n## Result\n1. PASS\n2. PASS\n")
        expect("trace clean", converge(plan)[1], [])
        plan.write_text(tasks + "## Proof\n1. tests (O1)\n2. build\n## Result\n1. PASS\n2. PASS\n")
        expect("trace an untraced outcome", converge(plan)[1],
               ["outcome 2 is named by no Proof item (write `(O2)` on the Proof items that prove it)"])
        plan.write_text(tasks + "## Proof\n1. tests (O1, O3)\n2. build (O2)\n## Result\n1. PASS\n2. PASS\n")
        expect("trace an unknown outcome", converge(plan)[1], ["proof 1 names O3, which x.md has no Outcome item for"])
        intent_x.write_text("## Outcome\nprose only\n## Coverage\n- Who: me\n")
        expect("trace an intent without numbered outcomes", converge(plan)[1],
               ["x.md has `## Coverage` but no numbered `## Outcome` items"])
        # evidence (CPB-24): a named evidence file must exist for a PASS item; a dated UI intent needs one
        intent_x.write_text("i\n")
        plan.write_text(tasks + "## Proof\n1. run (evidence: evidence/x)\n2. build\n## Result\n1. PASS\n2. PASS\n")
        expect("evidence missing for a PASS item", converge(plan)[1], ["proof 1 is PASS but its evidence 'evidence/x' is missing"])
        plan.write_text(tasks + "## Proof\n1. run (evidence: evidence/x)\n2. build\n## Result\n1. not run: no browser\n2. PASS\n")
        expect("evidence not needed for a not-run item", converge(plan)[1], [])
        plan.write_text(tasks + "## Proof\n1. run (evidence: ../x)\n2. build\n## Result\n1. PASS\n2. PASS\n")
        expect("evidence outside the repo", converge(plan)[1], ["proof 1 is PASS but its evidence '../x' is not a path inside the repo"])
        (repo / "evidence" / "x").mkdir(parents=True)
        (repo / "evidence" / "x" / "report.md").write_text("Verdict: PASS\n")
        plan.write_text(tasks + "## Proof\n1. run (evidence: evidence/x)\n2. build\n## Result\n1. PASS\n2. PASS\n")
        run("add", "-A")
        expect("evidence present", [g for g in converge(plan)[1] if "evidence" not in g.split(":")[0] and not g.startswith("outside")], [])
        ev = lambda path, mark="(evidence: {})": tasks + "## Proof\n1. run " + mark.format(path) + "\n2. build\n## Result\n1. PASS\n2. PASS\n"
        only = lambda: [g for g in converge(plan)[1] if g.startswith("proof ")]
        plan.write_text(ev("evidence/x", "(Evidence : {})"))
        expect("evidence marker is read in any case", only(), [])
        plan.write_text(tasks + "## Proof\n1. run evidence: evidence/x\n2. build\n## Result\n1. PASS\n2. PASS\n")
        expect("evidence outside the marker form", only(), ["proof 1 mentions evidence but not as `(evidence: <path>)`"])
        for path, want in ((".", "is not a path inside the repo"), ("evidence/none", "is missing")):
            plan.write_text(ev(path))
            expect(f"evidence {path}", only(), [f"proof 1 is PASS but its evidence {path!r} {want}"])
        (repo / "evidence" / "empty").mkdir()
        (repo / "evidence" / "empty" / "blank.txt").write_text("")
        plan.write_text(ev("evidence/empty"))
        expect("evidence folder with only an empty file", only(), ["proof 1 is PASS but its evidence 'evidence/empty' is empty"])
        (repo / "evidence" / "bad").mkdir()
        (repo / "evidence" / "bad" / "report.md").write_text("Verdict: FAIL\n")
        plan.write_text(ev("evidence/bad"))
        expect("evidence whose report says FAIL", only(), ["proof 1 is PASS but its evidence 'evidence/bad' has a report.md that does not say `Verdict: PASS`"])
        (repo / "evidence" / "multi" / "b").mkdir(parents=True)
        (repo / "evidence" / "multi" / "a.txt").write_text("x")
        (repo / "evidence" / "multi" / "b" / "report.md").write_text("Verdict: FAIL\n")
        plan.write_text(ev("evidence/multi"))
        expect("a nested report that says FAIL", only(), ["proof 1 is PASS but its evidence 'evidence/multi' has a report.md that does not say `Verdict: PASS`"])
        for path in ("README.md", ".git"):
            plan.write_text(ev(path))
            expect(f"evidence outside evidence/: {path}", only(), [f"proof 1 is PASS but its evidence {path!r} is not under `evidence/` (the runtime-verify skill writes there)"])
        (repo / "evidence" / "multi" / "b" / "shot.png").write_text("x")
        plan.write_text(ev("evidence/multi/b/shot.png"))
        expect("a screenshot named alone answers to its folder's report", only(), ["proof 1 is PASS but its evidence 'evidence/multi/b/shot.png' has a report.md that does not say `Verdict: PASS`"])
        (repo / "evidence" / "lnk").symlink_to("/usr")
        plan.write_text(ev("evidence/lnk"))
        expect("evidence symlinked out of the repo", only(), ["proof 1 is PASS but its evidence 'evidence/lnk' resolves outside the repo"])
        (repo / "evidence" / "ign").mkdir()
        (repo / "evidence" / "ign" / "a.png").write_text("x")
        (repo / ".gitignore").write_text("evidence/ign/\n")
        plan.write_text(ev("evidence/ign"))
        expect("evidence ignored by git", only(), ["proof 1 is PASS but its evidence 'evidence/ign' is ignored by git, so it would not reach the PR"])
        (repo / ".gitignore").unlink()
        plan.write_text(tasks + "## Proof\n1. run (evidence: evidence/x)\n2. build\n## Result\n1. PASS\n2. PASS\n")
        ui = repo / "intent" / "2026-12-04-ui.md"
        uiplan = repo / "intent" / "2026-12-04-ui.plan.md"
        ui.write_text("## Outcome\n1. one\n## Coverage\n- UI states: loading, empty, error\n")
        uiplan.write_text(tasks + "## Proof\n1. tests (O1)\n## Result\n1. PASS\n")
        expect("a dated UI intent without evidence", [g for g in converge(uiplan)[1] if g.startswith("the intent's UI")],
               ["the intent's UI states bullet is not `N/A` but no Proof item names evidence (run the app, see the runtime-verify skill, and write `(evidence: <path>)`)"])
        ui.write_text("## Outcome\n1. one\n## Coverage\n- UI states: N/A: command line\n")
        expect("a dated intent with UI states N/A", [g for g in converge(uiplan)[1] if g.startswith("the intent's UI")], [])
        old = repo / "intent" / "2026-11-01-ui.md"
        old.write_text("## Outcome\n1. one\n## Coverage\n- UI states: loading, empty, error\n")
        oldplan = repo / "intent" / "2026-11-01-ui.plan.md"
        oldplan.write_text(tasks + "## Proof\n1. tests (O1)\n## Result\n1. PASS\n")
        expect("an older UI intent still passes", [g for g in converge(oldplan)[1] if g.startswith("the intent's UI")], [])
        for f in (ui, uiplan, old, oldplan):
            f.unlink()
        run("reset", "-q")
        shutil.rmtree(repo / "evidence")
        intent_x.write_text("i\n")
        plan.write_text(tasks + proof + "## Result\n1. PASS 3 tests\n2. not run: no build here\n")
        (repo / "intent" / "x.user.flow.json").write_text("{}\n")
        (repo / "intent" / "x.user.flow.html").write_text("h\n")
        (repo / "intent" / "y.user.flow.json").write_text("{}\n")
        (repo / "docs" / "x.user.flow.json").write_text("{}\n")
        (repo / "intent" / "x.trial.md").write_text("i\n")
        (repo / "intent" / "x.trial.b.flow.json").write_text("{}\n")
        expect("the intent's flows count as the plan's own, another intent's do not", sorted(converge(plan)[1]),
               ["outside every task: docs/x.user.flow.json", "outside every task: intent/x.trial.b.flow.json", "outside every task: intent/x.trial.md",
                "outside every task: intent/y.user.flow.json"])
        for f in ("x.user.flow.json", "x.user.flow.html", "y.user.flow.json", "x.trial.md", "x.trial.b.flow.json"):
            (repo / "intent" / f).unlink()
        (repo / "docs" / "x.user.flow.json").unlink()
        (repo / "src" / "secret.py").write_text("s\n")  # untracked, inside allow but forbidden
        (repo / "README.md").write_text("changed\n")    # uncommitted, outside every task
        expect("converge outside", sorted(converge(plan)[1]),
               ["outside every task: README.md", "outside every task: src/secret.py"])
        run("checkout", "-q", "--", "README.md")
        (repo / "src" / "secret.py").unlink()
        plan.write_text(tasks + "### T3 (main) C\n- allow: `web/**`\n- check: `t`\n" + proof + "## Result\n1. PASS\n")
        expect("converge untouched task and missing result", sorted(converge(plan)[1]),
               ["T3 (C) changed none of its files", "proof 2 has no result"])
        plan.write_text(tasks + "### T3 (main) C\n- allow: `web/**`\n- check: `t`\n- not needed: merged into T2\n"
                        + proof + "## Result (2026-11-10)\n1. FAIL 1 test\n2. done\n3. PASS\n")
        notes, gaps = converge(plan)
        expect("converge result words", sorted(gaps),
               ["result 2 does not begin with PASS, FAIL or `not run: <reason>`: 'done'", "result 3 has no proof item"])
        expect("converge notes", [n for n in notes if not n[0].isdigit()],
               ["T3 not needed: merged into T2", "proof 1 recorded FAIL",
                "x.md: no `## Coverage` (written before it); Outcome items not traced"])
        # --checks: the commands run only when nothing else is missing, once per distinct command, at the top
        ran = repo / "ran.log"
        ok = f"echo x >> {ran.name}"
        checked = (f"## Tasks\n### T1 (builder) A\n- allow: `src/**`\n- forbid: `src/secret.py`\n- check: `{ok}`\n"
                   f"### T2 (main) B\n- allow: `docs/*.md` `ran.log`\n- check: `{ok}`\n- check: `%s`\n")
        done = proof + "## Result\n1. PASS\n2. PASS\n"
        plan.write_text(checked % "true" + done)
        expect("no --checks runs nothing", (converge(plan)[1], ran.exists()), ([], False))
        notes, gaps = converge(plan, checks=True)
        expect("checks pass, each distinct command once", (gaps, ran.read_text(), sum(n.startswith("check passed") for n in notes)),
               ([], "x\n", 2))
        plan.write_text(checked % "echo broken; exit 3" + done)
        expect("a failing check is a gap", converge(plan, checks=True)[1], ["check failed: T2 `echo broken; exit 3` (exit 3): broken"])
        os.environ["SDLC_CHECK_TIMEOUT"] = "1"
        plan.write_text(checked % "sleep 5" + done)
        expect("a check over its time is a gap", converge(plan, checks=True)[1], ["check failed: T2 `sleep 5` took over 1 s"])
        left = repo / "left.log"
        plan.write_text(checked % f"(sleep 3; echo late > {left.name}) & sleep 5" + done)
        converge(plan, checks=True)
        time.sleep(3.5)
        expect("a timeout kills what the check started, not only the shell", left.exists(), False)
        del os.environ["SDLC_CHECK_TIMEOUT"]
        os.environ["SDLC_CHECKS_TOTAL"] = "2"
        plan.write_text(checked % "true" + f"### T3 (main) C\n- allow: `ran.log`\n- check: `sleep 2; true`\n### T4 (main) D\n- allow: `ran.log`\n- check: `echo never`\n" + done)
        gaps = converge(plan, checks=True)[1]
        expect("the checks share one total time", [g.split("`")[2].strip()[:22] for g in gaps], ["took over 1 s", "not run: the checks' t"])
        del os.environ["SDLC_CHECKS_TOTAL"]
        before = ran.read_text()
        plan.write_text(checked % "true" + proof + "## Result\n1. PASS\n")
        expect("another gap: the checks do not run", (converge(plan, checks=True)[1], ran.read_text()), (["proof 2 has no result"], before))
        plan.write_text(checked % "true" + f"### T3 (main) C\n- allow: `web/**`\n- check: `echo y >> {ran.name}`\n"
                        "- not needed: dropped\n" + done)
        ran.unlink()
        converge(plan, checks=True)
        expect("a task that is not needed runs no check", ran.read_text(), "x\n")
        ran.unlink()
        cli = lambda *a: subprocess.run([sys.executable, __file__, *a], capture_output=True, text=True, cwd=tmp)
        out = cli("converge", str(plan), "--checks", "--base", "main")
        expect("cli --checks with --base in either order", (out.returncode, out.stdout.splitlines()[-1][:14], ran.exists()), (0, "PASS: converge", True))
        expect("cli unknown option", cli("converge", str(plan), "--check").returncode, 2)
        expect("cli --base without a value", cli("converge", str(plan), "--base").returncode, 2)
        ran.unlink()
        old = repo / "intent" / "old.plan.md"
        old.write_text("## Steps\n1. x\n## Proof\n1. y\n")
        expect("converge old plan", converge(old)[1], [])
        old.unlink()
        # floor notes: added suppressions, added test skips, deleted test files, and net removed assertions
        run("checkout", "-q", "--", ".")
        run("checkout", "-qb", "floor-base", "main")
        (repo / "intent").mkdir(exist_ok=True)
        (repo / "src").mkdir(exist_ok=True)
        (repo / "src" / "test_mod.py").write_text("def test_one():\n    assert 1 == 1\n    assert 2 == 2\n")
        (repo / "src" / "test_gone.py").write_text("def test_two():\n    assert True\n")
        run("add", ".")
        run("commit", "-qm", "tests")
        run("checkout", "-qb", "floor-work")
        (repo / "src" / "test_gone.py").unlink()
        (repo / "src" / "test_mod.py").write_text("@pytest.mark." + "skip\ndef test_one():\n    x = 1  # " + "noqa\n")
        (repo / "src" / "untracked.ts").write_text("// @ts-" + "ignore\nit." + "skip('later', () => {})\n")
        plan.write_text("## Tasks\n### T1 (builder) A\n- allow: `src/**`\n- check: `true`\n## Proof\n1. ok\n## Result\n1. PASS\n")
        f_notes, f_gaps = converge(plan, base="floor-base")
        expect("unapproved suppressions are gaps; skips, deleted tests and removed asserts are not", f_gaps,
               ["unapproved suppression: src/test_mod.py: noqa (+1): `# " + "noqa`",
                "unapproved suppression: src/untracked.ts: ts-ignore (+1): `// @ts-" + "ignore`"])
        plan.write_text("## Tasks\n### T1 (builder) A\n- allow: `src/**`\n- suppress: `src/*.py` noqa\n"
                        "- suppress: `src/*.ts` ts-ignore eslint-disable\n- check: `true`\n## Proof\n1. ok\n## Result\n1. PASS\n")
        f_notes, f_gaps = converge(plan, base="floor-base")
        expect("approved suppressions do not create gaps", f_gaps, [])
        expect("approved suppressions are notes", sorted(n for n in f_notes if n.startswith("suppression approved")),
               ["suppression approved: src/test_mod.py noqa by T1", "suppression approved: src/untracked.ts ts-ignore by T1"])
        expect("floor notes catch deleted test, suppression, skip, and removed assertions",
               sorted(n for n in f_notes if n.startswith("floor: ")),
               ["floor: src/test_gone.py: removed 1 assertion(s) (1 removed, 0 added)",
                "floor: src/test_gone.py: test file deleted",
                "floor: src/test_mod.py: added suppression `# " + "noqa`",
                "floor: src/test_mod.py: added test skip `@pytest.mark." + "skip`",
                "floor: src/test_mod.py: removed 2 assertion(s) (2 removed, 0 added)",
                "floor: src/untracked.ts: added suppression `// @ts-" + "ignore`",
                "floor: src/untracked.ts: added test skip `it." + "skip(`"])
        (repo / "src" / "untracked.ts").unlink()
        (repo / "src" / "test_gone.py").write_text("def test_two():\n    assert True\n")
        (repo / "src" / "test_mod.py").write_text("def test_one():\n    assert 1 == 1\n    assert 2 == 2\n    assert 3 == 3\n")
        expect("floor notes silent when assertions increase and test restored",
               [n for n in converge(plan, base="floor-base")[0] if n.startswith("floor: ")], [])
        # CPB-18: every suppression kind, near-misses, moves, approval scope, old plans
        S = {"noqa": ["x = 1  # " + "noqa", "x = 1  # " + "noqa: E501", "# " + "ruff: noqa", "x = 1  # " + "NOQA",
                      "# " + "flake8: noqa"],
             "type-ignore": ["x = f()  # " + "type: ignore[arg]", "x = f()  # " + "pyright: ignore"],
             "pylint": ["# " + "pylint: disable=too-many-lines"],
             "no-cover": ["if x:  # " + "pragma: no cover", "if x:  # " + "pragma no cover"],
             "ts-ignore": ["// @ts-" + "ignore", "// @ts-" + "expect-error", "// @ts-" + "nocheck", "/* @ts-" + "ignore */",
                           " * @ts-" + "ignore"],
             "eslint-disable": ["// eslint-" + "disable-next-line no-console", "/* eslint-" + "disable */",
                                "x(); // eslint-" + "disable-line", " * eslint-" + "disable no-console",
                                "eslint-" + "disable no-alert"],
             "nolint": ["x := f() //" + "nolint:errcheck"],
             "allow": ["#[" + "allow(dead_code)]", "#![" + "allow(unused)]"]}
        expect("every suppression kind has a case", sorted(S), sorted(KINDS))
        for kind, lines in S.items():
            for line in lines:
                expect(f"kind {kind}: {line}", [k for k, _ in suppressions(line)], [kind])
        for near in ["noqa_count = 1", 'msg = "type: ignored"', "allowance(x)", "// eslint-" + "disabled-thing",
                     "# pragma: once"]:
            expect(f"near-miss {near!r}", suppressions(near), [])
        run("checkout", "-q", "--", ".")
        run("clean", "-qfd", "src")
        run("checkout", "-qb", "kinds-base", "floor-base")
        (repo / "src" / "moved.py").write_text("b = 2  # " + "noqa\n1\n2\n3\n4\n")
        (repo / "src" / "gone.py").write_text("c = 3  # " + "type: ignore\n")
        (repo / "src" / "blank.py").write_text("a = 1\n\nb = 2\n" + "x\n" * 6 + "c = 3\n")
        run("add", ".")
        run("commit", "-qm", "kinds base")
        run("checkout", "-qb", "kinds-work")
        (repo / "src" / "moved.py").write_text("1\n2\n3\n4\nb = 2  # " + "noqa\n")
        (repo / "src" / "gone.py").write_text("c = 3\n")
        ext = {"noqa": "py", "type-ignore": "py", "pylint": "py", "no-cover": "py", "ts-ignore": "ts",
               "eslint-disable": "js", "nolint": "go", "allow": "rs"}
        for kind, lines in S.items():
            (repo / "src" / f"tracked_{kind}.{ext[kind]}").write_text("\n".join(lines) + "\n")
        # lines shaped like diff headers, a `floor:` word, a path with a space, tracked Markdown
        (repo / "src" / "edge.js").write_text("++ b/README.md\nx(); // eslint-" + "disable-line\n++n; // eslint-" + "disable-line\n")
        (repo / "src" / "edge.py").write_text("def f(floor: float = g()):  # " + "type: ignore\n")
        (repo / "src" / "my mod.py").write_text("x = 1  # " + "noqa\n")
        (repo / "src" / "tracked.md").write_text("Never write `# " + "noqa`.\n")
        # review round 2: a quoted path, a lone CR, a -diff attribute, a glob-shaped path, the intent's own flow
        (repo / "src" / 'we"ird.py').write_text("x = 1  # " + "noqa\n")
        (repo / "src" / "cr.py").write_bytes(b"x = 1\rimport os  # " + b"noqa\n")
        (repo / "src" / ".gitattributes").write_text("nodiff.py -diff\n")
        (repo / "src" / "nodiff.py").write_text("x = 1  # " + "noqa\n")
        (repo / "src" / "star*.py").write_text("a = 1\n")
        (repo / "src" / "starfoo.py").write_text("x = 1  # " + "noqa\n")
        (repo / "src" / "blank.py").write_text("a = 10\n\nb = 20\n" + "x\n" * 6 + "c = 30\nd = 4  # " + "noqa\n")
        try:  # macOS refuses a name that is not UTF-8: test it only where the file system takes one
            (repo / "src" / os.fsdecode(b"caf\xe9.py")).write_text("x = 1  # " + "noqa\n")
            raw_names = True
        except OSError:
            raw_names = False
        (repo / "intent" / "x.main.flow.json").write_text('{"note": "# ' + 'noqa"}\n')
        run("add", "src")
        (repo / "src" / "back\\slash.py").write_text("x = 1  # " + "noqa\n")
        if raw_names:
            (repo / "src" / os.fsdecode(b"caf\xe9_u.py")).write_text("x = 1  # " + "noqa\n")
        (repo / "src" / "cr_u.py").write_bytes(b"x = 1\rimport os  # " + b"noqa\n")
        (repo / "src" / "edge_u.py").write_text("def f(floor: float = g()):  # " + "type: ignore\n")
        for kind, lines in S.items():
            (repo / "src" / f"untracked_{kind}.{ext[kind]}").write_text("\n".join(lines) + "\n")
        (repo / "src" / "notes.md").write_text("Write `# " + "noqa` only with approval.\n")
        plan.write_text("## Tasks\n### T1 (builder) A\n- allow: `src/**`\n- check: `true`\n## Proof\n1. ok\n## Result\n1. PASS\n")
        k_gaps = converge(plan, base="kinds-base")[1]
        want = sorted(f"unapproved suppression: src/{w}_{kind}.{ext[kind]}: {kind} (+{len(lines)}): `{suppressions(lines[0])[0][1]}`"
                      for kind, lines in S.items() for w in ("tracked", "untracked"))
        edge = ["unapproved suppression: src/edge.js: eslint-disable (+2): `// eslint-" + "disable`",
                "unapproved suppression: src/edge.py: type-ignore (+1): `# " + "type: ignore`",
                "unapproved suppression: src/my mod.py: noqa (+1): `# " + "noqa`",
                'unapproved suppression: src/we"ird.py: noqa (+1): `# ' + 'noqa`',
                "unapproved suppression: src/back\\slash.py: noqa (+1): `# " + "noqa`",
                "unapproved suppression: src/cr.py: noqa (+1): `# " + "noqa`",
                "unapproved suppression: src/cr_u.py: noqa (+1): `# " + "noqa`",
                "unapproved suppression: src/nodiff.py: noqa (+1): `# " + "noqa`",
                "unapproved suppression: src/starfoo.py: noqa (+1): `# " + "noqa`",
                "unapproved suppression: src/edge_u.py: type-ignore (+1): `# " + "type: ignore`",
                "unapproved suppression: src/blank.py: noqa (+1): `# " + "noqa`"]
        if raw_names:
            edge += ["unapproved suppression: " + os.fsdecode(b"src/caf\xe9.py") + ": noqa (+1): `# " + "noqa`",
                     "unapproved suppression: " + os.fsdecode(b"src/caf\xe9_u.py") + ": noqa (+1): `# " + "noqa`"]
        want = sorted(want + edge)
        expect("each kind is a gap, tracked and untracked, past header-shaped lines, a `floor:` word and a space in the "
               "path; a move, a removal and Markdown are not", sorted(k_gaps), want)
        lines_total = sum(len(v) for v in S.values())
        expect("the kind cases add up", lines_total, 23)
        run("config", "color.ui", "always")
        run("config", "color.diff", "always")
        run("config", "diff.interHunkContext", "1")
        run("config", "diff.suppressBlankEmpty", "true")
        expect("forced colour, merged hunks and blank-empty context hide no line",
               sorted(converge(plan, base="kinds-base")[1]), want)
        for key in ("color.ui", "color.diff", "diff.interHunkContext", "diff.suppressBlankEmpty"):
            run("config", "--unset", key)
        strict = subprocess.run([sys.executable, __file__, "converge", str(plan), "--base", "kinds-base"], capture_output=True,
                                text=True, cwd=tmp, env={**os.environ, "PYTHONIOENCODING": "utf-8:strict", "PYTHONUTF8": "0"})
        expect("converge exits 1 on an unapproved suppression", strict.returncode, 1)
        expect("the report prints every gap, a name that is not UTF-8 escaped",
               ("Traceback" in strict.stderr, "unapproved suppression: src/blank.py: noqa" in strict.stdout,
                not raw_names or "unapproved suppression: src/caf\\udce9.py: noqa" in strict.stdout), (False, True, True))
        plan.write_text("## Tasks\n### T1 (builder) A\n- allow: `src/tracked_*`\n- suppress: `src/**` " + " ".join(KINDS) + "\n"
                        "- check: `true`\n### T2 (main) B\n- allow: `src/**`\n- forbid: `src/tracked_*`\n"
                        "- check: `true`\n## Proof\n1. ok\n## Result\n1. PASS\n")
        expect("a suppress glob outside its task's allow does not approve",
               sorted(g for g in converge(plan, base="kinds-base")[1]), [w for w in want if "untracked_" in w or w in edge])
        plan.write_text("## Tasks\n### T1 (builder) A\n- allow: `src/**`\n- suppress: `src/other/**` " + " ".join(KINDS) + "\n"
                        "- check: `true`\n## Proof\n1. ok\n## Result\n1. PASS\n")
        expect("a suppress glob that does not match the path does not approve", sorted(converge(plan, base="kinds-base")[1]), want)
        plan.write_text("## Tasks\n### T1 (builder) A\n- allow: `src/**`\n- check: `true`\n### T2 (builder) B\n- allow: `src/**`\n"
                        "- suppress: `src/**` " + " ".join(KINDS) + "\n- check: `true`\n- not needed: dropped\n"
                        "## Proof\n1. ok\n## Result\n1. PASS\n")
        expect("a task marked not needed approves nothing", sorted(converge(plan, base="kinds-base")[1]), want)
        plan.write_text("## Tasks\n### T1 (builder) A\n- allow: `src/**`\n- forbid: `src/tracked_noqa.py`\n"
                        "- suppress: `src/**` " + " ".join(KINDS) + "\n- check: `true`\n### T2 (main) B\n"
                        "- allow: `src/tracked_noqa.py`\n- check: `true`\n## Proof\n1. ok\n## Result\n1. PASS\n")
        expect("a forbidden path is not approved by that task",
               converge(plan, base="kinds-base")[1], [w for w in want if "src/tracked_noqa" in w])
        plan.write_text("## Tasks\n### T1 (builder) A\n- allow: `src/**`\n- suppress: `src/**` " + " ".join(KINDS) + "\n"
                        "- check: `true`\n## Proof\n1. ok\n## Result\n1. PASS\n")
        expect("every kind approved: no gap", converge(plan, base="kinds-base")[1], [])
        plan.write_text("## Tasks\n### T1 (builder) A\n- allow: `src/**`\n- suppress: `src/**` noqa\n"
                        "- check: `true`\n## Proof\n1. ok\n## Result\n1. PASS\n")
        expect("a bullet approves only the kinds it names",
               sorted(converge(plan, base="kinds-base")[1]), [w for w in want if ": noqa (" not in w])
        plan.write_text("## Steps\n1. x\n## Proof\n1. y\n")
        (repo / "src" / "locked.py").write_text("x = 1\n")
        (repo / "src" / "locked.py").chmod(0)
        nt_notes, nt_gaps = converge(plan, base="kinds-base")
        (repo / "src" / "locked.py").chmod(0o644)
        saved_path = os.environ.get("PATH", "")
        os.environ["PATH"] = ""
        try:
            no_git = converge(plan, base="kinds-base")
        except OSError as e:
            no_git = ([], [f"raised {e}"])
        finally:
            os.environ["PATH"] = saved_path
        expect("a plan without Tasks passes when git is missing", no_git[1], [])
        expect("an unreadable untracked file is noted, not fatal",
               any(n.startswith("floor: src/locked.py: not read") for n in nt_notes) or os.geteuid() == 0, True)
        expect("a plan without Tasks passes with suppressions", nt_gaps, [])
        expect("a plan without Tasks still notes them", "floor: src/edge.py: added suppression `# " + "type: ignore`" in nt_notes, True)
        run("checkout", "-q", "--", ".")
        run("reset", "-q", "--hard")
        run("clean", "-qfd", "src")
        (repo / "intent" / "x.main.flow.json").unlink()

    failures += map_self_test()
    # red-green proofs and guardrails (CPB-25), on a scratch repo: a buggy function on main, its fix and tests on a branch
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        run = lambda *a: subprocess.run(["git", "-C", tmp, *a], check=True, capture_output=True)
        run("init", "-q", "-b", "main")
        run("config", "user.email", "t@example.com")
        run("config", "user.name", "t")
        (repo / "intent").mkdir()
        (repo / "calc.py").write_text("def add(a, b):\n    return a - b\n")
        (repo / "README.md").write_text("r\n")
        (repo / "fixture").mkdir()
        (repo / "fixture" / "data.txt").write_text("d\n")
        (repo / ".gitattributes").write_text("fixture export-ignore\n")
        (repo / "link").symlink_to("README.md")
        run("add", ".")
        run("commit", "-qm", "base")
        run("checkout", "-qb", "fix")
        (repo / "calc.py").write_text("def add(a, b):\n    return a + b\n")
        (repo / "test_add.py").write_text("from calc import add\nassert add(2, 3) == 5\n")
        (repo / "test_noop.py").write_text("from calc import add\nassert add(0, 0) == 0\n")
        (repo / "test_fail.py").write_text("from calc import add\nassert add(2, 3) == 6\n")
        run("add", ".")
        run("commit", "-qm", "fix")
        plan = repo / "intent" / "x.plan.md"
        tasks = "## Tasks\n### T1 (main) A\n- allow: `calc.py` `test_*.py`\n- check: `t`\n"

        def proof(*items):
            plan.write_text(tasks + "## Proof\n" + "".join(f"{i}. {s}\n" for i, s in enumerate(items, 1)) + "## Result\n")
            return redgreen(plan, "main")

        notes, gaps, count = proof("the fix (redgreen: test_add.py; python3 test_add.py)")
        expect("redgreen: red on the base, green on the branch", (gaps, count, [n.split(":")[0] for n in notes]), ([], 1, ["redgreen proof 1"]))
        gaps = proof("a (redgreen: test_noop.py; python3 test_noop.py)")[1]
        expect("redgreen: a test that passes on the old code", [g.startswith("redgreen proof 1: `python3 test_noop.py` passes on the merge base w") for g in gaps], [True])
        gaps = proof("a (redgreen: test_fail.py; python3 test_fail.py)")[1]
        expect("redgreen: a test that fails on the branch", [g.startswith("redgreen proof 1: `python3 test_fail.py` fails on the branch (exit") for g in gaps], [True])
        gaps = proof("a (redgreen: test_add.py; no-such-command-xyz test_add.py)")[1]
        expect("redgreen: a crash of the command is no red", [g.startswith("redgreen proof 1: `no-such-command-xyz test_add.py` could no") for g in gaps], [True])
        gaps = proof("a (redgreen: test_add.py; test -e .git)")[1]
        expect("redgreen: a failure of the environment alone is no proof", [g.startswith("redgreen proof 1: `test -e .git` fails on the branch") for g in gaps], [True])
        gaps = proof("a (redgreen: test_noop.py; test -e fixture/data.txt && python3 test_noop.py)")[1]
        expect("redgreen: the base copy keeps an export-ignore path", [g.startswith("redgreen proof 1: `test -e fixture/data.txt && python3 test_noop.py` passes on the merge base w") for g in gaps], [True])
        gaps = proof("a (redgreen: test_add.py; test -L link && python3 test_add.py)")[1]
        expect("redgreen: the branch copy keeps a tracked symlink", gaps, [])
        def oracle_gaps(*items):
            plan.write_text(tasks + "## Proof\n" + "".join(f"{i}. {s}\n" for i, s in enumerate(items, 1)) + "## Result\n")
            return oracle(plan, "main")
        notes, gaps, count = oracle_gaps("a refactor (oracle: python3 -c 'print(1)') (O1)")
        expect("oracle: the same output on both sides", (gaps, count, len(notes)), ([], 1, 1))
        gaps = oracle_gaps("a (oracle: python3 -c 'import calc; print(calc.add(2, 3))')")[1]
        expect("oracle: a different output", [g.startswith("oracle proof 1: output differs at line 1: base '-1', branch '5'") for g in gaps], [True])
        gaps = oracle_gaps("a (oracle: python3 -c 'import calc; print(calc.add(2, 3)); print(chr(115))'; ignore: ^-?\\d+$)")[1]
        expect("oracle: an ignore pattern hides the line", gaps, [])
        gaps = oracle_gaps("a (oracle: python3 -c 'import sys; sys.exit(3)')")[1]
        expect("oracle: a command that fails on both sides compared nothing", [g.startswith("oracle proof 1: `python3 -c 'import sys; sys.exit(3)'` fails on the merge b") for g in gaps], [True])
        gaps = oracle_gaps("a (oracle: python3 test_add.py)")[1]
        expect("oracle: the test passes on the branch only", [g.startswith("oracle proof 1: `python3 test_add.py` fails on the merge base (exit") for g in gaps], [True])
        gaps = oracle_gaps("a (oracle: python3 -c 'import calc; sys=calc.add(0, 0); print(sys)'; ignore: [)")[1]
        expect("oracle: a bad ignore pattern", [g.startswith("oracle proof 1: the ignore pattern is not a regex (unterminated") for g in gaps], [True])
        gaps = oracle_gaps("a (oracle: cd . ; python3 -c 'print(2)')", "b (oracle: cd .; python3 -c 'print(3)')")
        expect("oracle: a semicolon and parentheses in a command, two items read", (gaps[1], gaps[2], len(gaps[0])), ([], 2, 2))
        notes, gaps, count = oracle_gaps("a (oracle: echo $(echo 1))")
        expect("oracle: a parenthesis outside quotes is balanced", (gaps, len(notes)), ([], 1))
        gaps = oracle_gaps("a (oracle: python3 -c 'print(1)'")[1]
        expect("oracle: an unclosed marker is a gap", [g.startswith("oracle proof 1: an `oracle:` marker has no closing") for g in gaps], [True])
        gaps = oracle_gaps("a (oracle: true)")[1]
        expect("oracle: a command with no output compared nothing", [g.startswith("oracle proof 1: `true` printed nothing") for g in gaps], [True])
        scratch_tmp = Path(tmp) / "scratch-tmp"
        scratch_tmp.mkdir()
        old_tempdir, old_limit = tempfile.tempdir, os.environ.get("SDLC_REDGREEN_TIMEOUT")
        tempfile.tempdir, os.environ["SDLC_REDGREEN_TIMEOUT"] = str(scratch_tmp), "1"
        try:
            gaps = oracle_gaps("a (oracle: sleep 5; echo x)")[1]
        finally:
            tempfile.tempdir = old_tempdir
            os.environ.pop("SDLC_REDGREEN_TIMEOUT") if old_limit is None else os.environ.__setitem__("SDLC_REDGREEN_TIMEOUT", old_limit)
        expect("oracle: a command over the limit is a gap", [g.startswith("oracle proof 1: `sleep 5; echo x` took over 1 s on the merge base") for g in gaps], [True])
        expect("oracle: the scratch copies are removed", list(scratch_tmp.iterdir()), [])
        gaps = oracle_gaps("no marker")
        expect("oracle: no marker", (gaps[1], gaps[2]), ([], 0))
        out = subprocess.run([sys.executable, __file__, "oracle", str(plan), "--base", "main"], capture_output=True, text=True)
        expect("oracle: the command line, no marker is exit 2", out.returncode, 2)
        gaps = proof("a (redgreen: test_missing.py; python3 test_missing.py)")[1]
        expect("redgreen: a missing test path", [g.startswith("redgreen proof 1: needs test paths that exist in the repo and") for g in gaps], [True])
        notes, gaps, count = proof("no marker here")
        expect("redgreen: no marker", (count, gaps), (0, []))
        out = subprocess.run([sys.executable, __file__, "redgreen", str(plan), "--base", "main"], capture_output=True, text=True)
        expect("redgreen: the command line, no marker is exit 2", out.returncode, 2)
        proof("the fix (redgreen: test_add.py; python3 test_add.py)")
        out = subprocess.run([sys.executable, __file__, "redgreen", str(plan), "--base", "main"], capture_output=True, text=True)
        expect("redgreen: the command line, a pass is exit 0", (out.returncode, out.stdout.splitlines()[-1][:26]), (0, "PASS: redgreen " + str(plan)[:11]))
        # guardrails
        g = lambda body: (plan.write_text(tasks + "## Proof\n1. tests\n## Guardrails\n" + body + "## Result\n1. PASS\n"),
                          [x for x in converge(plan, "main")[1] if x.startswith("guardrail") or "Guardrails" in x])[1]
        expect("guardrails: a path that exists, and none with a reason", g("1. an issue -> `calc.py`\n2. none: a one-off typo\n"), [])
        expect("guardrails: a missing path", g("1. an issue -> `nope.py`\n"), ["guardrail 1 names `nope.py`, which is not a path in the repo"])
        expect("guardrails: a none inside the issue text is no waiver", g("1. parse returns None: the caller crashes\n"),
               ["guardrail 1 names no rule, test or check (`-> `<path>``) and gives no `none: <reason>`"])
        expect("guardrails: a test id names its file", g("1. an issue -> `calc.py::test_add`\n"), [])
        expect("guardrails: none with no reason", g("1. none\n"), ["guardrail 1 says none with no reason (`none: <reason>`)"])
        expect("guardrails: an entry with neither", g("1. we will be careful\n"),
               ["guardrail 1 names no rule, test or check (`-> `<path>``) and gives no `none: <reason>`"])
        expect("guardrails: a section with no entries", g("nothing\n"), ["`## Guardrails` has no numbered entries"])
        plan.write_text(tasks + "## Proof\n1. tests\n## Result\n1. PASS\n")
        expect("guardrails: no section, no gap", [x for x in converge(plan, "main")[1] if "uardrail" in x], [])
    with tempfile.TemporaryDirectory() as tmp:  # analyze (CPB-32): the plan against its intent, before the build
        d = Path(tmp)
        intent, plan = d / "2026-12-04-x.md", d / "2026-12-04-x.plan.md"
        cov = "## Coverage\n" + "".join(f"- {k}: N/A: test.\n" for k in ("Who", "Trigger"))
        good_intent = "---\nstatus: approved  # ok\n---\n# X\n## Outcome\n1. a\n2. b\n" + cov + "## Open questions\nNone.\n"
        t1 = "### T1 (builder) tests\n- allow: `tests/**`\n- check: `make test`\n"
        t2 = "### T2 (builder, parallel) code\n- allow: `src/**`\n- forbid: `tests/**`\n- check: `make test`\n"
        t3 = "### T3 (main) docs\n- allow: `README.md`\n- forbid: `tests/**` `src/x.py`\n- check: `make lint`\n"
        good_proof = "## Proof\n1. the tests (redgreen: tests/test_a.py; make test) (O1)\n2. the docs (O2)\n## Result\n"

        def an(plan_text, intent_text=good_intent):
            intent.write_text(intent_text) if intent_text is not None else intent.unlink(missing_ok=True)
            plan.write_text(plan_text)
            return analyze(plan)[1]

        def heads(*a):  # the first gap, or "" (no IndexError when a check is broken and gives none)
            return (an(*a) or [""])[0]

        good = "status: draft\n\nTests first: T1\n\n## Tasks\n" + t1 + t2 + t3 + good_proof
        expect("analyze: a complete plan with a locked test task", an(good), [])
        expect("analyze: the pass note", analyze(plan)[0][-1], "tests first: T1, locked for 2 other task(s)")
        nn = "Tests first: not needed: a screen.\n## Tasks\n" + t2 + good_proof.replace("(redgreen: tests/test_a.py; make test) ", "")
        expect("analyze: tests first not needed", an(nn), [])
        expect("analyze: no intent", [g[:26] for g in an(good, None)], ["no intent beside the plan "])
        expect("analyze: a draft intent", heads(good, good_intent.replace("approved  # ok", "draft"))[:40],
               "2026-12-04-x.md is not approved (its fro")
        expect("analyze: no frontmatter", heads(good, good_intent.split("---\n", 2)[2])[:40], "2026-12-04-x.md is not approved (its fro")
        expect("analyze: no Tasks", an("Tests first: not needed: x.\n" + good_proof), ["no `## Tasks` section"])
        expect("analyze: no Proof", [g[:24] for g in an("Tests first: T1\n## Tasks\n" + t1 + t2 + t3)],
               ["no numbered `## Proof` i", "no Proof item proves T1'"])
        expect("analyze: an Outcome nobody proves", an(good.replace(" (O2)", "")),
               ["outcome 2 is named by no Proof item (write `(O2)` on the Proof items that prove it)"])
        expect("analyze: a Proof naming no Outcome", heads(good.replace("(O2)", "(O2, O7)"))[:20], "proof 2 names O7, wh")
        expect("analyze: no Tests first line", heads(good.replace("Tests first: T1\n", ""))[:36], "0 `Tests first:` lines; write one: `")
        expect("analyze: two Tests first lines", heads("Tests first: T1\n" + good)[:8], "2 `Tests")
        expect("analyze: a Tests first line in a fence is not read",
               heads(good.replace("Tests first: T1\n", "```\nTests first: T1\n```\n"))[:8], "0 `Tests")
        expect("analyze: an empty Tests first", an(good.replace("Tests first: T1", "Tests first:")),
               ["`Tests first: `: write `Tests first: T<n>` or `Tests first: not needed: <reason>`"])
        expect("analyze: not needed with no reason", len(an(good.replace("Tests first: T1", "Tests first: not needed:"))), 1)
        expect("analyze: a missing test task", an(good.replace("Tests first: T1", "Tests first: T9")),
               ["`Tests first: T9` names no task of the plan"])
        expect("analyze: a test task marked not needed",
               an(good.replace("- check: `make test`\n### T2", "- not needed: x\n- check: `make test`\n### T2")),
               ["`Tests first: T1` names a task marked `not needed`"])
        expect("analyze: a task that does not forbid the tests", an(good.replace("- forbid: `tests/**`\n", "")),
               ["T2 does not forbid the locked test path(s) of T1: `tests/**` (write each, as written there, in its `- forbid:`)"])
        expect("analyze: a looser forbid is not the lock", len(an(good.replace("- forbid: `tests/**`\n", "- forbid: `tests/*`\n"))), 1)
        expect("analyze: a task marked not needed need not forbid",
               an(good.replace("- forbid: `tests/**`\n- check", "- not needed: dropped\n- check")), [])
        expect("analyze: no redgreen item", [g[:39] for g in an(good.replace("(redgreen: tests/test_a.py; make test) ", ""))],
               ["no Proof item proves T1's tests red the"])
        expect("analyze: a redgreen path outside the test task", len(an(good.replace("tests/test_a.py;", "src/test_a.py;"))), 1)
        two = good.replace("- allow: `tests/**`\n- check", "- allow: `tests/**` `fixtures/**`\n- check", 1)
        expect("analyze: every glob of the test task is forbidden, not any one",
               [(g[:2], "locked test path(s) of T1: `fixtures/**` (" in g) for g in an(two)], [("T2", True), ("T3", True)])
        own = good.replace("- allow: `tests/**`\n- check", "- allow: `tests/**`\n- forbid: `tests/data/**`\n- check", 1)
        expect("analyze: a redgreen path the test task itself forbids",
               [g[:30] for g in an(own.replace("tests/test_a.py;", "tests/data/x.py;"))], ["no Proof item proves T1's test"])
        expect("analyze: a redgreen with no path", len(an(good.replace("tests/test_a.py;", ";"))), 1)
        expect("analyze: a redgreen path with ..", len(an(good.replace("tests/test_a.py;", "tests/../src/b.py;"))), 1)
        expect("analyze: a redgreen with no command", len(an(good.replace("; make test)", "; )"))), 1)
        expect("analyze: the test task alone", an("Tests first: T1\n## Tasks\n" + t1 + good_proof),
               ["T1 is the plan's only live task: the code needs a task of its own, which forbids T1's paths"])
        expect("analyze: Draft in another case", heads(good, good_intent.replace("approved  # ok", "Draft"))[:28],
               "2026-12-04-x.md is not appro")
        expect("analyze: an empty status before another key",
               heads(good, good_intent.replace("approved  # ok", "\nowner: x"))[:28], "2026-12-04-x.md is not appro")
        for quoted in ('"draft"', "'draft'", "draft.", "draft,"):
            expect(f"analyze: a status {quoted} is still draft",
                   heads(good, good_intent.replace("approved  # ok", quoted))[:28], "2026-12-04-x.md is not appro")
        for empty in ('""', "''"):
            expect(f"analyze: a status {empty} is no status",
                   heads(good, good_intent.replace("approved  # ok", empty))[:28], "2026-12-04-x.md is not appro")
        expect("analyze: a quoted approved is approved", an(good, good_intent.replace("approved  # ok", '"approved"')), [])
        expect("analyze: no closing frontmatter", heads(good, "---\n# X\nstatus: approved\n## Outcome\n1. a\n2. b\n")[:28],
               "2026-12-04-x.md is not appro")
        expect("analyze: one redgreen path outside is no proof", len(an(good.replace("tests/test_a.py;", "tests/test_a.py src/b.py;"))), 1)
        an(good)
        out = subprocess.run([sys.executable, __file__, "analyze", str(plan)], capture_output=True, text=True)
        expect("analyze: the command line, a pass is exit 0", (out.returncode, out.stdout.splitlines()[-1][:13]), (0, "PASS: analyze"))
        an(good.replace(" (O2)", ""))
        out = subprocess.run([sys.executable, __file__, "analyze", str(plan)], capture_output=True, text=True)
        expect("analyze: the command line, a gap is exit 1", out.returncode, 1)
        plan.write_text(good.replace("- check: `make lint`\n", ""))
        out = subprocess.run([sys.executable, __file__, "analyze", str(plan)], capture_output=True, text=True)
        expect("analyze: an unparsable task is exit 2", (out.returncode, out.stderr[:8]), (2, "refused:"))
    if failures:  # after the last block: an expectation made anywhere above counts
        print("FAIL: sdlc-check self-test\n  " + "\n  ".join(failures))
        return 1
    print("PASS: sdlc-check self-test (clarify with Coverage and flows, the task parser and its refusals, converge with tracing "
          "and --checks on a scratch repo, analyze and its tests-first lock, the map check and converge on a repo with docs/map/)")
    return 0


FAKE_GRAPH = r'''
import json, os, sys, time
from pathlib import Path
cmd, args = sys.argv[1], sys.argv[2:]
if cmd == "index":
    spec = json.loads(Path(os.environ["SDLC_FAKE_INDEX"]).read_text())
    if spec.get("slow"): time.sleep(5)
    if spec.get("fail"): print("index: cannot walk"); sys.exit(3)
    graph = Path(os.environ["SDLC_FAKE_INDEX"]).with_name("graph.json")
    if spec.get("garbled"):
        graph.write_text(json.dumps({"schema_version": 1, "files": spec["files"]}))
    else:
        files = {f: {"file_graph": {"code": {"parsed": True, "symbols": []}}} for f in spec["files"]}
        files.update({f: {"file_graph": None} for f in spec.get("text", [])})
        files.update({f: {"file_graph": {"code": {"parsed": False}}} for f in spec.get("unparsed", [])})
        graph.write_text(json.dumps({"schema_version": spec.get("schema", 1), "files": files,
                                     "coverage": {"parsed_code_files": spec.get("count", len(spec["files"]))},
                                     "entrypoints": [{"file": f, "entrypoint": {"name": n, "line": l}} for f, l, n in spec["entrypoints"]]}))
    print(json.dumps([{"index_path": str(graph)}]))
    sys.exit(0)
view = args[-1] if cmd == "validate" else args[0]
text = Path(view).read_text()
if "SLOW" in text: time.sleep(5)
if "--repo-root" not in args: print("no --repo-root: sources not checked"); sys.exit(4)
if cmd == "validate":
    if "BAD" in text: print("error: source citation out of range"); sys.exit(1)
    print("Validation VALID"); sys.exit(0)
if "NORENDER" in text: print("render: layout error"); sys.exit(2)
Path(args[args.index("-o") + 1]).write_text("HTML " + text)
'''


def map_self_test():
    """The map check (`check_map`, the `map` command) and `converge` on a repo with `docs/map/`, with a fake
    `ambysto-graph` whose index is described by a JSON file named in SDLC_FAKE_INDEX."""
    failures = []

    def expect(name, got, want):
        if got != want:
            failures.append(f"map {name}: got {got!r}, want {want!r}")

    saved = os.environ.get("SDLC_FAKE_INDEX")
    try:
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            fake = d / "fake-graph.py"
            fake.write_text(FAKE_GRAPH)
            tool = [sys.executable, str(fake)]
            spec_file = d / "index" / "spec.json"
            spec_file.parent.mkdir()
            os.environ["SDLC_FAKE_INDEX"] = str(spec_file)
            repo = d / "repo"
            (repo / "src").mkdir(parents=True)
            (repo / "docs" / "map").mkdir(parents=True)
            (repo / "src" / "a.py").write_text("def main():\n    helper()\n")
            (repo / "src" / "b.py").write_text("def helper():\n    pass\n")
            (repo / "docs" / "rules.md").write_text("# Rules\nOne gate.\n")
            (d / "outside.txt").write_text("nothing here\n")
            src = lambda path, line, label, end=None: {"path": path, "line": line, "label": label, **({"end_line": end} if end else {})}
            arch = {"mode": "architecture", "title": "A", "nodes": [
                {"id": "a", "sources": [src("src/a.py", 1, "main", 2)]},
                {"id": "b", "sources": [src("src/b.py", 1, "helper")]}]}
            docs = {"mode": "architecture", "title": "D", "nodes": [
                {"id": "rules", "badges": ["source of truth"], "sources": [src("docs/rules.md", 1, "Rules")]}]}
            run_view = {"kind": "sequence", "title": "R", "participants": [
                {"id": "user", "label": "User", "external": True},
                {"id": "a", "label": "A", "sources": [src("src/a.py", 1, "main")]},
                {"id": "b", "label": "B", "sources": [src("src/b.py", 1, "helper")]}],
                "edges": [{"from": "user", "to": "a", "sources": [src("src/a.py", 1, "main")]},
                          {"from": "a", "to": "b", "id": "call", "sources": [src("src/a.py", 2, "helper")]}],
                "steps": [{"from": "user", "to": "a", "label": "run"}, {"from": "a", "to": "b", "label": "call", "edge": "call"},
                          {"fragment": "alt", "branches": [{"label": "ok", "steps": [{"from": "b", "to": "a", "label": "done"}]},
                                                           {"label": "no", "steps": [{"from": "a", "to": "a", "label": "retry", "kind": "self"}]}]}]}
            clean_index = {"views": {"architecture": "arch.json", "docs": "docs.json", "runtime": ["run.json"]}, "left_out": {}}
            clean_spec = {"files": ["src/a.py", "src/b.py"], "entrypoints": [["src/a.py", 1, "main"]], "text": ["docs/rules.md"]}

            def check(index=None, views=None, spec=None, raw_index=None, html=None, timeout=FLOW_TIMEOUT, index_timeout=60, link=()):
                folder = repo / "docs" / "map"
                for f in folder.iterdir():
                    f.unlink()
                if raw_index is not None:
                    (folder / "map.json").write_text(raw_index)
                elif index is not False:
                    (folder / "map.json").write_text(json.dumps(clean_index if index is None else index))
                written = {"arch.json": arch, "docs.json": docs, "run.json": run_view} if views is None else views
                for name, body in written.items():
                    text = body if isinstance(body, str) else json.dumps(body, indent=1)
                    (folder / name).write_text(text)
                    (folder / (name[:-5] + ".html")).write_text("HTML " + text)
                for name, body in (html or {}).items():
                    if body is None:
                        (folder / name).unlink()
                    else:
                        (folder / name).write_text(body)
                for name in link:  # a view that is a symlink is refused, even when its target is fine
                    target = repo / "docs" / ("linked-" + name)
                    target.write_bytes((folder / name).read_bytes())
                    (folder / name).unlink()
                    (folder / name).symlink_to(target)
                spec_file.write_text(json.dumps(clean_spec if spec is None else spec))
                return check_map(repo, tool, timeout, index_timeout)

            notes, items = check()
            expect("clean", items, [])
            expect("clean note", notes[-1], "map: 3 view(s); 2 parsed code file(s), 0 left out; 1 entrypoint(s)")
            # the index
            expect("index missing", check(index=False)[1], ["docs/map/map.json is missing"])
            expect("index not JSON", check(raw_index="{")[1][0][:35], "docs/map/map.json is not JSON: Expe")
            expect("index without views", check(index={"left_out": {}})[1], ["docs/map/map.json needs a `views` object"])
            expect("index unknown key and view", check(index={**clean_index, "extra": 1, "views": {**clean_index["views"], "data": "x.json"}})[1],
                   ["docs/map/map.json: unknown key `extra`", "docs/map/map.json: unknown view `data`"])
            expect("architecture not a file", check(index={"views": {**clean_index["views"], "architecture": {"not_needed": "x"}}})[1][:1],
                   ["docs/map/map.json: `views.architecture` must name a file (the Architecture view is always drawn)"])
            expect("docs view missing", check(index={"views": {"architecture": "arch.json", "runtime": ["run.json"]}})[1],
                   ["docs/map/map.json: `views.docs` must be a file, or `{\"not_needed\": \"<reason>\"}`"])
            expect("runtime list empty", check(index={"views": {**clean_index["views"], "runtime": []}})[1],
                   ["docs/map/map.json: `views.runtime` must be a non-empty list of files, or `{\"not_needed\": \"<reason>\"}`"])
            for bad in ({"not_needed": " "}, {"not_needed": "x", "why": "y"}, {"not_needed": 3}):
                expect(f"not needed without a reason {bad}", check(index={"views": {**clean_index["views"], "docs": bad}})[1],
                       ["docs/map/map.json: `views.docs` is `{\"not_needed\": \"<reason>\"}` with a reason, and nothing else"])
            notes, items = check(index={"views": {**clean_index["views"], "runtime": {"not_needed": "a library"}}})
            expect("not needed with a reason", (items, "map: runtime view not needed: a library" in notes), ([], True))
            expect("view name outside the folder", check(index={"views": {**clean_index["views"], "docs": "../docs.json"}})[1],
                   ["docs/map/map.json: `../docs.json` (docs) is not a view file name beside map.json (`<name>.json`)"])
            expect("view named map.json", check(index={"views": {**clean_index["views"], "docs": "map.json"}})[1],
                   ["docs/map/map.json: `map.json` (docs) is not a view file name beside map.json (`<name>.json`)"])
            expect("view named twice", check(index={"views": {**clean_index["views"], "runtime": ["run.json", "run.json"]}})[1],
                   ["docs/map/map.json: `run.json` is named twice"])
            expect("left_out not an object", check(index={**clean_index, "left_out": ["src/b.py"]})[1][:1],
                   ["docs/map/map.json: `left_out` must be an object of path to reason"])
            # each view
            expect("view missing", check(views={"arch.json": arch, "run.json": run_view})[1], ["docs.json: missing (docs view named in map.json)"])
            expect("view not JSON", check(views={"arch.json": arch, "docs.json": "{", "run.json": run_view})[1][0][:20], "docs.json: not JSON:")
            expect("runtime view not a sequence", check(views={"arch.json": arch, "docs.json": docs, "run.json": {**run_view, "kind": "workflow"}})[1],
                   ["run.json: a runtime view must be a flow IR with `\"kind\": \"sequence\"`"])
            expect("architecture view not architecture", check(views={"arch.json": {**arch, "mode": "delta"}, "docs.json": docs, "run.json": run_view})[1],
                   ["arch.json: a architecture view must be an IR with `\"mode\": \"architecture\"`"])
            expect("view a list", check(views={"arch.json": arch, "docs.json": [], "run.json": run_view})[1],
                   ["docs.json: a docs view must be an IR with `\"mode\": \"architecture\"`"])
            expect("html missing", check(html={"docs.html": None})[1], ["docs.json: `docs.html` is missing"])
            expect("validate fails", check(views={"arch.json": arch, "docs.json": {**docs, "title": "BAD"}, "run.json": run_view})[1],
                   ["docs.json: validate failed (exit 1): error: source citation out of range"])
            expect("stale html", check(html={"docs.html": "HTML old"})[1],
                   ["docs.json: `docs.html` is not a fresh render of it; render it again: "
                    "`ambysto-graph render docs/map/docs.json --repo-root . -o docs/map/docs.html`"])
            expect("crlf html is fresh", check(html={"docs.html": ("HTML " + json.dumps(docs, indent=1)).replace("\n", "\r\n")})[1], [])
            expect("render fails", check(views={"arch.json": arch, "docs.json": {**docs, "title": "NORENDER"}, "run.json": run_view})[1],
                   ["docs.json: render failed (exit 2): render: layout error"])
            expect("a view over its time", check(views={"arch.json": arch, "docs.json": {**docs, "title": "SLOW"}, "run.json": run_view}, timeout=1)[1],
                   ["docs.json: ambysto-graph took over 1 s"])
            # citations and marks
            bare = {**docs, "nodes": [{"id": "rules", "badges": ["derived"]}]}
            expect("node cites nothing", check(views={"arch.json": arch, "docs.json": bare, "run.json": run_view})[1], ["docs.json: node `rules` cites nothing"])
            nolabel = {**docs, "nodes": [{"id": "rules", "badges": ["derived"], "sources": [{"path": "docs/rules.md", "line": 1}]}]}
            expect("source without a label", check(views={"arch.json": arch, "docs.json": nolabel, "run.json": run_view})[1],
                   ["docs.json: node `rules` cites docs/rules.md:1 with no label (the name of what it cites)"])
            moved = {**docs, "nodes": [{"id": "rules", "badges": ["derived"], "sources": [src("docs/rules.md", 2, "Rules")]}]}
            expect("moved", check(views={"arch.json": arch, "docs.json": moved, "run.json": run_view})[1],
                   ["docs.json: node `rules` cites `Rules` at docs/rules.md:2, but those lines no longer contain it (the code moved)"])
            moved_range = {**arch, "nodes": [{"id": "a", "sources": [src("src/a.py", 2, "main", 2)]}, arch["nodes"][1]]}
            items = check(views={"arch.json": moved_range, "docs.json": docs, "run.json": run_view})[1]
            expect("moved in a range", items[0], "arch.json: node `a` cites `main` at src/a.py:2, but those lines no longer contain it (the code moved)")
            ranged = {**arch, "nodes": [{"id": "a", "sources": [src("src/a.py", 1, "helper", 2)]}, arch["nodes"][1]]}
            expect("a label on the range's last line", check(views={"arch.json": ranged, "docs.json": docs, "run.json": run_view})[1], [])
            outside = {**docs, "nodes": [{"id": "rules", "badges": ["derived"], "sources": [src("../outside.txt", 1, "Rules")]}]}
            expect("a path outside the repo is not read", check(views={"arch.json": arch, "docs.json": outside, "run.json": run_view})[1], [])
            for marks, n in ((["canonical"], 0), (["derived", "internal"], 2)):
                body = {**docs, "nodes": [{**docs["nodes"][0], "badges": marks}]}
                expect(f"docs marks {marks}", check(views={"arch.json": arch, "docs.json": body, "run.json": run_view})[1],
                       [f"docs.json: node `rules` needs exactly one of the badges 'source of truth', 'derived', 'internal', 'schema'; it has {n}"])
            lone = {**run_view, "participants": run_view["participants"][:2] + [{"id": "b", "label": "B"}],
                    "edges": [{"from": "a", "to": "b"}], "steps": []}
            expect("runtime participant and edge cite nothing", check(views={"arch.json": arch, "docs.json": docs, "run.json": lone})[1],
                   ["run.json: participant `b` cites nothing", "run.json: edge `a -> b` cites nothing"])
            no_edges = {**run_view, "edges": [run_view["edges"][1]]}
            expect("a step an outside party starts still needs an edge", check(views={"arch.json": arch, "docs.json": docs, "run.json": no_edges})[1],
                   ["run.json: step `user -> a` matches no edge, so it cites nothing; declare that edge with sources"])
            flagged = {**no_edges, "steps": [{**run_view["steps"][0], "external": True}] + run_view["steps"][1:]}
            expect("an external step still needs an edge", check(views={"arch.json": arch, "docs.json": docs, "run.json": flagged})[1],
                   ["run.json: step `user -> a` matches no edge, so it cites nothing; declare that edge with sources"])
            wrong_id = {**run_view, "steps": [run_view["steps"][0], {**run_view["steps"][1], "edge": "nope"}]}
            expect("a step naming an unknown edge", check(views={"arch.json": arch, "docs.json": docs, "run.json": wrong_id})[1],
                   ["run.json: step `a -> b` matches no edge, so it cites nothing; declare that edge with sources"])
            in_branch = {**run_view, "steps": run_view["steps"][:2] + [{"fragment": "alt", "branches": [
                {"label": "ok", "steps": [{"from": "b", "to": "user", "label": "tell"}]}]}]}
            expect("a step inside a branch needs an edge too", check(views={"arch.json": arch, "docs.json": docs, "run.json": in_branch})[1],
                   ["run.json: step `b -> user` matches no edge, so it cites nothing; declare that edge with sources"])
            in_loop = {**run_view, "steps": run_view["steps"][:2] + [{"fragment": "loop", "label": "again", "steps": [
                {"from": "b", "to": "user", "label": "tell"}]}]}
            expect("a step inside a loop needs an edge too", check(views={"arch.json": arch, "docs.json": docs, "run.json": in_loop})[1],
                   ["run.json: step `b -> user` matches no edge, so it cites nothing; declare that edge with sources"])
            back_only = {**run_view, "edges": [{"from": "a", "to": "user", "sources": [src("src/a.py", 1, "main")]}, run_view["edges"][1]]}
            expect("an outside party's step does not borrow the edge the other way", check(views={"arch.json": arch, "docs.json": docs, "run.json": back_only})[1],
                   ["run.json: step `user -> a` matches no edge, so it cites nothing; declare that edge with sources"])
            marked = {**run_view, "edges": [{"from": "b", "to": "a", "sources": [src("src/b.py", 1, "helper")]}],
                      "steps": [{"from": "a", "to": "b", "label": "call", "external": True}]}
            expect("a step marked external does not borrow the edge the other way", check(views={"arch.json": arch, "docs.json": docs, "run.json": marked})[1],
                   ["run.json: step `a -> b` matches no edge, so it cites nothing; declare that edge with sources"])
            nul = {**docs, "nodes": [{"id": "rules", "badges": ["derived"], "sources": [src("docs/ru\x00les.md", 1, "Rules")]}]}
            expect("a path with a NUL byte does not crash", check(views={"arch.json": arch, "docs.json": nul, "run.json": run_view})[1], [])
            # written as text: building it with json.dumps would itself recurse too deep on some Pythons
            deep = ('{"fragment": "opt", "steps": [' * 3000 + '{"from": "a", "to": "b", "label": "x", "edge": "call"}' + ']}' * 3000)
            deep_view = json.dumps({**run_view, "steps": "@"}).replace('"steps": "@"', '"steps": [' + deep + ']')
            items = check(views={"arch.json": arch, "docs.json": docs, "run.json": deep_view})[1]
            expect("fragments nested too deep: one item, no crash", (len(items), bool(items) and items[0].startswith("run.json: ")
                   and ("RecursionError" in items[0] or "not JSON" in items[0])), (1, True))
            items = check(views={"arch.json": arch, "docs.json": docs, "run.json": "[" * 200000 + "]" * 200000})[1]
            expect("a view nested too deep to parse", (len(items), bool(items) and items[0].startswith("run.json: ")), (1, True))
            items = check(raw_index="[" * 200000 + "]" * 200000)[1]
            expect("a map.json nested too deep", (len(items), bool(items) and items[0].startswith("docs/map/map.json")), (1, True))
            items = check(views={"arch.json": {**arch, "nodes": 5}, "docs.json": docs, "run.json": run_view})[1]
            expect("a malformed Architecture view: one item, no coverage", (len(items), bool(items) and items[0].startswith("arch.json: cannot read its nodes, steps or sources")), (1, True))
            outsiders = {"kind": "sequence", "title": "O", "participants": [{"id": "x", "label": "X", "external": True},
                                                                             {"id": "y", "label": "Y", "external": True}],
                         "steps": [{"from": "x", "to": "y", "label": "talk"}]}
            expect("a step between two outside parties cites nothing, rightly", check(views={"arch.json": arch, "docs.json": docs, "run.json": outsiders})[1], [])
            blank = {**docs, "nodes": [{"id": "rules", "badges": ["derived"], "sources": [src("docs/rules.md", 1, " ")]}]}
            expect("a blank label", check(views={"arch.json": arch, "docs.json": blank, "run.json": run_view})[1],
                   ["docs.json: node `rules` cites docs/rules.md:1 with no label (the name of what it cites)"])
            for bad in ({**docs, "nodes": 5}, {**docs, "nodes": ["x"]}, {**docs, "nodes": [{"id": "r", "badges": ["derived"], "sources": "abc"}]}):
                items = check(views={"arch.json": arch, "docs.json": bad, "run.json": run_view})[1]
                expect(f"a malformed view {json.dumps(bad['nodes'])}", (len(items), items[0][:45] if items else ""),
                       (1, "docs.json: cannot read its nodes, steps or so"))
            if os.name == "posix":
                expect("a view that is a symlink", check(link=("docs.json",))[1], ["docs.json: missing (docs view named in map.json)"])
            # coverage
            only_a = {**arch, "nodes": arch["nodes"][:1]}
            expect("uncited code file", check(views={"arch.json": only_a, "docs.json": docs, "run.json": run_view})[1],
                   ["code file `src/b.py` is neither cited by the Architecture view nor in left_out"])
            expect("left out with a reason", check(index={**clean_index, "left_out": {"src/b.py": "a helper"}},
                                                   views={"arch.json": only_a, "docs.json": docs, "run.json": run_view})[1], [])
            expect("left out with no reason", check(index={**clean_index, "left_out": {"src/b.py": " "}},
                                                    views={"arch.json": only_a, "docs.json": docs, "run.json": run_view})[1],
                   ["docs/map/map.json: left_out `src/b.py` has no reason"])
            expect("left out but not parsed code", check(index={**clean_index, "left_out": {"docs/rules.md": "prose"}})[1],
                   ["left_out `docs/rules.md` is not a parsed code file"])
            expect("left out and cited", check(index={**clean_index, "left_out": {"src/b.py": "a helper"}})[1],
                   ["left_out `src/b.py` is also cited by the Architecture view"])
            ep_off = {**arch, "nodes": [{"id": "a", "sources": [src("src/a.py", 2, "helper")]}, arch["nodes"][1]]}
            expect("entrypoint not cited", check(views={"arch.json": ep_off, "docs.json": docs, "run.json": run_view})[1],
                   ["entrypoint `main` (src/a.py:1) is not cited by the Architecture view"])
            only_b = {**arch, "nodes": arch["nodes"][1:]}
            expect("entrypoint in a left-out file not required", check(index={**clean_index, "left_out": {"src/a.py": "a demo"}},
                                                                       views={"arch.json": only_b, "docs.json": docs, "run.json": run_view})[1], [])
            expect("index count differs", check(spec={**clean_spec, "count": 3})[1],
                   ["cannot list the parsed code files: the index marks 2 file(s) parsed, but counts 3 parsed code file(s)"])
            expect("an unparsed code file is not required", check(spec={**clean_spec, "unparsed": ["src/c.py"]})[1], [])
            expect("index of another schema", check(spec={**clean_spec, "schema": 2})[1],
                   ["cannot list the parsed code files: the index is not in the expected format (ValueError: schema_version 2, not 1)"])
            two_eps = {**clean_spec, "entrypoints": [["src/a.py", 1, "main"], ["src/a.py", 2, "inner"]]}
            line_one = {**arch, "nodes": [{"id": "a", "sources": [src("src/a.py", 1, "main")]}, arch["nodes"][1]]}
            expect("entrypoint after the cited range", check(views={"arch.json": line_one, "docs.json": docs, "run.json": run_view}, spec=two_eps)[1],
                   ["entrypoint `inner` (src/a.py:2) is not cited by the Architecture view"])
            expect("index fails", check(spec={**clean_spec, "fail": True})[1], ["`ambysto-graph index` failed (exit 3): index: cannot walk"])
            expect("index garbled", check(spec={**clean_spec, "garbled": True})[1][0][:90],
                   "cannot list the parsed code files: the index is not in the expected format (AttributeError")
            expect("index over its time", check(spec={**clean_spec, "slow": True}, index_timeout=1)[1], ["`ambysto-graph index` took over 1 s"])
            expect("no architecture view: no coverage", check(views={"docs.json": docs, "run.json": run_view})[1],
                   ["arch.json: missing (architecture view named in map.json)"])

            # the `map` command: exit 2 with no tool, 0 when clean, 1 with an item or no docs/map/
            check()
            bin_dir, empty_dir = d / "bin", d / "empty"
            bin_dir.mkdir()
            empty_dir.mkdir()
            wrapper = bin_dir / "ambysto-graph"
            wrapper.write_text(f"#!/bin/sh\nexec {shlex.quote(sys.executable)} {shlex.quote(str(fake))} \"$@\"\n")
            wrapper.chmod(0o755)
            cli = lambda path_dir, target: subprocess.run([sys.executable, __file__, "map", str(target)], capture_output=True,
                                                          text=True, env={**os.environ, "PATH": str(path_dir)})
            out = cli(empty_dir, repo)
            expect("cli no tool", (out.returncode, out.stdout.strip()), (2, "map not checked: no ambysto-graph"))
            if os.name == "posix":
                out = cli(bin_dir, repo)
                expect("cli clean", (out.returncode, out.stdout.splitlines()[-1]), (0, f"PASS: map {repo}, 0 gap(s)"))
                (repo / "src" / "b.py").write_text("def renamed():\n    pass\n")
                out = cli(bin_dir, repo)
                expect("cli moved", (out.returncode, out.stdout.splitlines()[-1]), (1, f"FAIL: map {repo}, 2 gap(s)"))
                (repo / "src" / "b.py").write_text("def helper():\n    pass\n")
                out = cli(bin_dir, d / "index")
                expect("cli no docs/map", (out.returncode, out.stdout.splitlines()[-2:]),
                       (1, [f"gap: no docs/map/ in {d / 'index'}", f"FAIL: map {d / 'index'}, 1 gap(s)"]))

            # converge: the map is checked only in a repo with docs/map/, and only when the branch changes more than the plan
            git = lambda *a: subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True)
            git("init", "-q", "-b", "main")
            git("config", "user.email", "t@example.com")
            git("config", "user.name", "t")
            git("add", ".")
            git("commit", "-qm", "base")
            git("checkout", "-qb", "work")
            (repo / "intent").mkdir()
            plan = repo / "intent" / "x.plan.md"
            plan.write_text("## Tasks\n### T1 (main) A\n- allow: `src/**` `docs/map/**`\n"
                            "- check: `true`\n## Proof\n1. ok\n## Result\n1. PASS\n")
            mapped = lambda gaps: [g for g in gaps if g.startswith("map:") or g.startswith("outside")]
            (repo / "intent" / "x.md").write_text("i\n")
            asked = []
            finder = lambda: asked.append(1) or tool
            (repo / "intent" / "x.demo.flow.json").write_text("{}\n")
            notes, gaps = converge(plan, find_map_tool=finder)
            expect("converge: plan, intent and its flow only, no map check", (mapped(gaps), asked), ([], []))
            (repo / "src" / "b.py").write_text("def renamed():\n    pass\n")
            notes, gaps = converge(plan, find_map_tool=finder)
            expect("converge: a code change runs the check", (mapped(gaps), asked),
                   (["map: arch.json: node `b` cites `helper` at src/b.py:1, but those lines no longer contain it (the code moved)",
                     "map: run.json: participant `b` cites `helper` at src/b.py:1, but those lines no longer contain it (the code moved)"], [1]))
            notes, gaps = converge(plan, find_map_tool=lambda: None)
            expect("converge: no tool is a note and no gap", (gaps, "map not checked: no ambysto-graph" in notes), ([], True))
            (repo / "src" / "b.py").write_text("def helper():\n    pass\n")
            (repo / "docs" / "map" / "arch.html").write_text("HTML old")
            expect("converge: a change under docs/map/ counts", mapped(converge(plan, find_map_tool=finder)[1]),
                   ["map: arch.json: `arch.html` is not a fresh render of it; render it again: "
                    "`ambysto-graph render docs/map/arch.json --repo-root . -o docs/map/arch.html`"])
            git("checkout", "-q", "--", ".")
            git("rm", "-rqf", "docs/map")
            asked.clear()
            notes, gaps = converge(plan, find_map_tool=finder)
            expect("converge: a branch that deletes docs/map/ gets a note", (mapped(gaps), asked, "map not checked: this branch deletes docs/map/" in notes),
                   ([], [], True))
            git("commit", "-qm", "no map")
            git("checkout", "-qb", "work2")
            (repo / "src" / "b.py").write_text("def renamed():\n    pass\n")
            asked.clear()
            expect("converge: no docs/map/, no map check", (mapped(converge(plan, base="work", find_map_tool=finder)[1]), asked), ([], []))
    finally:
        if saved is None:
            os.environ.pop("SDLC_FAKE_INDEX", None)
        else:
            os.environ["SDLC_FAKE_INDEX"] = saved
    return failures


def main(argv):
    try:  # a path that is not UTF-8 prints escaped instead of crashing the report
        sys.stdout.reconfigure(errors="backslashreplace")
    except (AttributeError, ValueError):
        pass
    if argv == ["--self-test"]:
        return self_test()
    if len(argv) == 2 and argv[0] in ("clarify", "map", "analyze"):
        cmd = argv[0]
    elif argv[:1] in (["redgreen"], ["oracle"]) and len(argv) in (2, 4) and not argv[1].startswith("--") and (len(argv) == 2 or argv[2] == "--base"):
        cmd, base = argv[0], argv[3] if len(argv) == 4 else None
    elif argv[:1] == ["converge"] and len(argv) >= 2 and not argv[1].startswith("--"):
        cmd, base, checks, rest = "converge", None, False, argv[2:]
        while rest:
            if rest[0] == "--checks" and not checks:
                checks, rest = True, rest[1:]
            elif rest[0] == "--base" and base is None and len(rest) >= 2:
                base, rest = rest[1], rest[2:]
            else:
                print(__doc__.strip(), file=sys.stderr)
                return 2
    else:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    try:
        if cmd == "clarify":
            notes, gaps = clarify_intent(argv[1], flow_tool())
        elif cmd == "map":
            tool = map_tool()
            if tool is None:
                print("map not checked: no ambysto-graph")
                return 2
            if not Path(argv[1]).joinpath(*MAP_DIR).is_dir():
                notes, gaps = [], [f"no docs/map/ in {argv[1]}"]
            else:
                notes, gaps = check_map(argv[1], tool)
        elif cmd == "analyze":
            notes, gaps = analyze(argv[1])
        elif cmd in ("redgreen", "oracle"):
            notes, gaps, count = (redgreen if cmd == "redgreen" else oracle)(argv[1], base)
            if not count:
                print(notes[0])
                return 2
        else:
            notes, gaps = converge(argv[1], base, checks)
    except (Malformed, OSError, UnicodeDecodeError) as e:
        print(f"refused: {e}", file=sys.stderr)
        return 2
    for line in notes:
        print(line)
    for line in gaps:
        print(f"gap: {line}")
    print(f"{'FAIL' if gaps else 'PASS'}: {cmd} {argv[1]}, {len(gaps)} gap(s)")
    return 1 if gaps else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
