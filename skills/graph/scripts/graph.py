#!/usr/bin/env python3
"""Flow diagrams: validate an IR file, render it as one standalone HTML page, import a call trace.

    graph.py validate <ir.json> [--repo-root DIR] [--json]
    graph.py render <ir.json> -o <out.html> [--repo-root DIR [--changed-since REV]] [--theme dark|light]
    graph.py repin <ir.json> --repo-root DIR -o <ir.json> [--accept-changed]
    graph.py from-trace <trace.json> -o <ir.json>
    graph.py --self-test

Exit 0: valid, or the file was written. Exit 1: the diagram has errors (render and repin then write nothing). Exit 2:
usage error, or a trace that cannot be converted. The repo root is only ever read (git is asked for a diff and the
untracked names, never to change anything); render and repin write only the `-o` file, through a temp file in the same
folder and an atomic replace.
"""
import argparse
import contextlib
import copy
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import graph_geometry as geo  # noqa: E402
import graph_ir as ir  # noqa: E402
import graph_sequence  # noqa: E402
import graph_sources  # noqa: E402
import graph_svg  # noqa: E402
import graph_trace  # noqa: E402
import graph_validate as val  # noqa: E402
import graph_workflow  # noqa: E402

TESTS = HERE.parent / "tests"
VIEWER = HERE / "graph_viewer.html"


WARNING_RULES = {"edge-without-source", "source-changed"}   # negative fixtures whose rule is a warning, not an error

def _line(d):
    return f"{d['severity']} {d['rule']} {d['path'] or '(root)'}: {d['message']}"


def _json_in_script(obj):
    """JSON safe inside a <script> element: every '<' (so '</script>' and '<!--' cannot occur) is escaped."""
    return json.dumps(obj, sort_keys=True, ensure_ascii=True).replace("<", "\\u003c")


def build_page(d, layout, theme, checked=False, dev=None, since=None):
    """The standalone HTML page for a validated diagram and its layout. dev: (diagram, layout) of the developer view,
    drawn as a second, hidden SVG. since: the --changed-since revision the touched marks come from."""
    items, _ = graph_svg.walkthrough(layout, d)
    stats = {"external": sum(1 for p in d.participants if p.external), "unproven": sum(1 for it in items if it["unproven"]),
             "checked": checked,   # checked: a repo root was given, so cited sources and missing sources were examined
             "planned": sum(1 for it in items if it["planned"]), "stale": sum(1 for it in items if it["stale"]),
             "touched": sum(1 for it in items if it["touched"]), "since": since, "dev": dev is not None}
    data = {"title": d.title, "subtitle": d.subtitle or "", "kind": d.kind, "items": items, "stats": stats}
    svg = graph_svg.to_svg(layout, d)
    if dev is not None:
        svg += graph_svg.to_svg(dev[1], dev[0], ref_k={it["ref"]: it["k"] for it in items}, view="dev")
    fields = {"THEME": theme, "TITLE": graph_svg.esc(d.title), "SUBTITLE": graph_svg.esc(d.subtitle or ""),
              "SVG": svg, "DATA": _json_in_script(data)}
    template = VIEWER.read_text(encoding="utf-8")
    return re.sub(r"\{\{(THEME|TITLE|SUBTITLE|SVG|DATA)\}\}", lambda m: fields[m.group(1)], template)


def dev_view(d):
    """A copy of the diagram with each dev_label in place of its label, or None when it has none."""
    things = list(d.participants) + list(d.nodes) + [s for s in ir.walk_steps(d.steps) if isinstance(s, ir.Step)]
    if not any(t.dev_label for t in things):
        return None
    dv = copy.deepcopy(d)
    for t in list(dv.participants) + list(dv.nodes) + [s for s in ir.walk_steps(dv.steps) if isinstance(s, ir.Step)]:
        t.label = t.dev_label or t.label
    return dv


REV = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/~^@{}-]{0,199}")


def _git(root, *argv):
    return subprocess.run(["git", "-C", root, "-c", "core.quotePath=false", *argv], capture_output=True, text=True,
                          errors="replace", timeout=60, stdin=subprocess.DEVNULL)


def _rel(path):
    """A cited path as git prints it relative to the repo root: forward slashes, no '.' or empty parts."""
    return "/".join(p for p in path.replace("\\", "/").split("/") if p not in ("", "."))


def changed_lines(root, rev, paths):
    """{cited path: set of new-side line numbers, or None for a whole new (untracked) file} for the cited paths that
    differ between rev and the work tree (staged, unstaged and untracked), or raises ValueError. git only reads:
    rev-parse, diff and ls-files. Names come NUL-separated and each file is diffed alone through a literal pathspec,
    so no name is ever parsed out of a patch header; only hunk headers (the one patch line that starts with '@@') are
    read."""
    if not REV.fullmatch(rev or ""):
        raise ValueError(f"--changed-since {rev!r} is not a revision name")
    diff_opts = ("diff", "--no-color", "--no-ext-diff", "--no-textconv", "--no-renames", "--relative")
    try:
        got = _git(root, "rev-parse", "--verify", "--quiet", "--end-of-options", rev + "^{commit}")
        if got.returncode != 0:
            raise ValueError(f"--changed-since {rev!r} is not a commit in {root}")
        sha = got.stdout.strip()
        names = _git(root, *diff_opts, "--name-only", "-z", sha, "--")
        new = _git(root, "ls-files", "--others", "--exclude-standard", "-z")
        if names.returncode != 0 or new.returncode != 0:
            raise ValueError(f"git diff failed: {(names.stderr or new.stderr).strip()[:200]}")
        out = {}
        untracked = set(new.stdout.split("\0"))
        differ = set(names.stdout.split("\0"))
        for path in sorted(paths):
            if path in untracked:
                out[path] = None
            elif path in differ:
                one = _git(root, *diff_opts, "--unified=0", sha, "--", ":(literal)" + path)
                if one.returncode != 0:
                    raise ValueError(f"git diff of {path!r} failed: {one.stderr.strip()[:200]}")
                lines = out.setdefault(path, set())
                for m in re.finditer(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@", one.stdout, re.M):
                    start, count = int(m.group(1)), int(m.group(2) or 1)
                    # a pure deletion after line `start`: the lines on both sides of the gap count as touched
                    lines.update(range(start, start + count) if count else (start, start + 1))
        return out
    except (OSError, subprocess.TimeoutExpired) as e:
        raise ValueError(f"cannot run git: {e}")


def mark_touched(d, changed):
    """Set .touched on every source whose cited lines are in the changed map; the number of sources touched."""
    n = 0
    for s in val.all_sources(d):
        rel = _rel(s.path)
        if rel in changed:
            lines = changed[rel]
            s.touched = lines is None or any(x in lines for x in range(s.line, (s.end_line or s.line) + 1))
            n += s.touched
    return n


def make_layout(d, strict):
    if d.kind == "sequence":
        return graph_sequence.layout(d, strict_sources=strict)
    return graph_workflow.layout(d)


def _umask():
    mask = os.umask(0)
    os.umask(mask)
    return mask


def write_atomic(path, text):
    """Write text to path through a temp file in the same folder; the file gets the mode a plain open() would give it
    (0o666 minus the umask), not the temp file's 0o600. Raises OSError (no temp file is left) when it cannot."""
    folder = os.path.dirname(os.path.abspath(path))
    fd, tmp = tempfile.mkstemp(dir=folder, prefix=".graph-", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(text.encode("utf-8"))
        os.chmod(tmp, 0o666 & ~_umask())   # by path: os.fchmod is missing on Windows before Python 3.13
        os.replace(tmp, path)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(tmp)
        raise


def _usage(msg):
    print(f"graph.py: {msg}", file=sys.stderr)
    return 2


def _root(args):
    if args.repo_root is None:
        return None, 0
    if not os.path.isdir(args.repo_root):
        return None, _usage(f"--repo-root {args.repo_root!r} is not a folder")
    return args.repo_root, 0


def cmd_validate(args):
    root, bad = _root(args)
    if bad:
        return bad
    _, diags = val.load(args.ir, root)
    errors = [x for x in diags if x["severity"] == "error"]
    if args.json:
        print(json.dumps({"ok": not errors, "errors": len(errors),
                          "warnings": sum(x["severity"] == "warning" for x in diags), "diagnostics": diags},
                         indent=2, sort_keys=True))
    else:
        for x in diags:
            print(_line(x))
        if not diags:
            print("ok: no errors, no warnings")
    return 1 if errors else 0


def cmd_render(args):
    if not args.output.endswith(".html"):
        return _usage("-o must end in .html")
    if not os.path.isdir(os.path.dirname(os.path.abspath(args.output))):
        return _usage(f"the folder of {args.output!r} does not exist")
    root, bad = _root(args)
    if bad:
        return bad
    if args.changed_since is not None and root is None:
        return _usage("--changed-since needs --repo-root (the git repo the sources are in)")
    d, diags = val.load(args.ir, root)
    errors = [x for x in diags if x["severity"] == "error"]
    for x in diags:
        print(_line(x), file=sys.stdout if x["severity"] == "error" else sys.stderr)
    if errors or d is None:
        return 1
    if args.changed_since is not None:
        try:
            mark_touched(d, changed_lines(root, args.changed_since, {_rel(s.path) for s in val.all_sources(d)}))
        except ValueError as e:
            return _usage(str(e))
    layout = make_layout(d, strict=root is not None)
    dv = dev_view(d)
    views = [("", layout)] + ([("developer view: ", make_layout(dv, strict=root is not None))] if dv else [])
    geom = []
    for name, lay in views:
        found = geo.check(lay)
        gerr = [x for x in found if x["severity"] == "error"]
        if gerr:
            for x in gerr:
                print(name + _line(x))
            return 1
        geom = geom or found
    page = build_page(d, layout, args.theme or d.theme, checked=root is not None,
                      dev=(dv, views[1][1]) if dv else None, since=args.changed_since)
    try:
        write_atomic(args.output, page)
    except OSError as e:
        return _usage(f"cannot write {args.output}: {e.strerror or e}")
    crossings = next((x["message"] for x in geom if x["rule"] == "crossings"), "")
    print(f"wrote {args.output} ({crossings})")
    return 0


_SEG = re.compile(r"(\w+)\[(\d+)\]")


def _at(data, path):
    """The raw JSON object at a diagnostic path such as 'edges[0].sources[1]'."""
    cur = data
    for name, i in _SEG.findall(path):
        cur = cur[name][int(i)]
    return cur


def cmd_repin(args):
    if not args.output.endswith(".json"):
        return _usage("-o must end in .json")
    if not os.path.isdir(os.path.dirname(os.path.abspath(args.output))):
        return _usage(f"the folder of {args.output!r} does not exist")
    root, bad = _root(args)
    if bad:
        return bad
    d, diags = val.load(args.ir, root)
    blocking = [x for x in diags if x["severity"] == "error" and x["rule"] != "source-moved"]
    if blocking or d is None:
        for x in blocking or diags:
            print(_line(x))
        return 1
    data = json.loads(Path(args.ir).read_text(encoding="utf-8"))
    counts = {"pinned": 0, "same": 0, "moved": 0, "accepted": 0}
    left = []
    for s in val.all_sources(d):
        real, problem = graph_sources.resolve(root, s.path)
        lines, why = graph_sources.read_lines(real) if real else (None, None)
        if lines is None:       # it was readable a moment ago in validate: say so, write nothing
            return _usage(f"{s.path} cannot be read now ({problem[1] if problem else why}); nothing written")
        state, where, now = graph_sources.locate(lines, s)
        raw = _at(data, s.at)
        if state == "unpinned":
            raw["pin"] = now
            counts["pinned"] += 1
        elif state == "moved":
            if s.end_line is not None:
                raw["end_line"] = s.end_line + where - s.line
            raw["line"] = where
            counts["moved"] += 1
        elif state in ("changed", "unsure") and args.accept_changed:
            raw["pin"] = now
            counts["accepted"] += 1
        elif state in ("changed", "ambiguous", "unsure"):
            at = ", ".join(map(str, where)) if isinstance(where, list) else ""
            left.append(f"{s.at}: {s.path}:{s.line} " + {
                "changed": "changed since pinned (check it, then --accept-changed)",
                "ambiguous": f"found at lines {at}: cite one by hand",
                "unsure": f"no longer here; {where}: fix the line by hand"}[state])
        else:
            counts["same"] += 1
    try:
        write_atomic(args.output, json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    except OSError as e:
        return _usage(f"cannot write {args.output}: {e.strerror or e}")
    for x in left:
        print("left " + x, file=sys.stderr)
    print(f"wrote {args.output} ({', '.join(f'{v} {k}' for k, v in counts.items())}, {len(left)} left)")
    return 0


def cmd_from_trace(args):
    if not args.output.endswith(".json"):
        return _usage("-o must end in .json")
    if not os.path.isdir(os.path.dirname(os.path.abspath(args.output))):
        return _usage(f"the folder of {args.output!r} does not exist")
    if os.path.realpath(args.output) == os.path.realpath(args.trace):
        return _usage(f"-o {args.output!r} is the trace file itself; it would be overwritten")
    try:
        trace = json.loads(Path(args.trace).read_text(encoding="utf-8"))
        data = graph_trace.convert(trace)
    except (OSError, ValueError) as e:      # graph_trace.TraceError is a ValueError
        return _usage(f"cannot convert {args.trace}: {e}")
    try:
        write_atomic(args.output, json.dumps(data, indent=2) + "\n")
    except OSError as e:
        return _usage(f"cannot write {args.output}: {e.strerror or e}")
    print(f"wrote {args.output} ({len(data['steps'])} step(s))")
    return 0


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        print(f"graph.py: {message}", file=sys.stderr)
        raise SystemExit(2)


def parser():
    p = _Parser(prog="graph.py", description="Flow diagrams: validate, render, pin sources, import a trace.")
    sub = p.add_subparsers(dest="cmd", required=True, parser_class=_Parser)
    v = sub.add_parser("validate", help="check an IR file")
    v.add_argument("ir")
    v.add_argument("--repo-root")
    v.add_argument("--json", action="store_true")
    rd = sub.add_parser("render", help="write one standalone HTML page")
    rd.add_argument("ir")
    rd.add_argument("-o", "--output", required=True)
    rd.add_argument("--repo-root")
    rd.add_argument("--theme", choices=("dark", "light"))
    rd.add_argument("--changed-since", metavar="REV")
    rp = sub.add_parser("repin", help="pin each cited source, move citations whose lines moved")
    rp.add_argument("ir")
    rp.add_argument("--repo-root", required=True)
    rp.add_argument("-o", "--output", required=True)
    rp.add_argument("--accept-changed", action="store_true")
    t = sub.add_parser("from-trace", help="convert a call trace to an IR file")
    t.add_argument("trace")
    t.add_argument("-o", "--output", required=True)
    return p


def main(argv):
    if argv == ["--self-test"]:
        found = self_test()
        print("FAIL\n" + "\n".join(found) if found else "PASS: graph self-test")
        return 1 if found else 0
    args = parser().parse_args(argv)
    return {"validate": cmd_validate, "render": cmd_render, "repin": cmd_repin,
            "from-trace": cmd_from_trace}[args.cmd](args)


# ---------------------------------------------------------------------------------------------------------------------
# self-test

FORBIDDEN = [("http://", re.compile(r"http://", re.I)), ("https://", re.compile(r"https://", re.I)),
             ("<link", re.compile(r"<link", re.I)), ("src= other than data:", re.compile(r"src\s*=(?!\s*[\"']?data:)", re.I)),
             ("url( other than #/data:", re.compile(r"url\((?!\s*[\"']?(#|data:))", re.I))]


def forbidden(text):
    return [name for name, rx in FORBIDDEN if rx.search(text)]


def tree_checksum(root):
    h = hashlib.sha256()
    for base, dirs, files in os.walk(root, followlinks=False):
        dirs.sort()
        for name in sorted(dirs + files):
            p = os.path.join(base, name)
            h.update(os.path.relpath(p, root).encode() + b"\0")
            if os.path.islink(p):
                h.update(b"L" + os.readlink(p).encode())
            elif os.path.isfile(p):
                h.update(Path(p).read_bytes())
    return h.hexdigest()


def run(argv):
    """(exit code, stdout, stderr) of main(argv) in this process."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = main(argv)
        except SystemExit as e:
            code = e.code if isinstance(e.code, int) else 2
    return code, out.getvalue(), err.getvalue()


def _panel_data(html_text):
    m = re.search(r'<script type="application/json" id="flow-data">(.*?)</script>', html_text, re.S)
    return json.loads(m.group(1)) if m else None


def _trace_repo(tmp):
    root = tmp / "trace-repo"
    (root / "src").mkdir(parents=True)
    for name in ("api", "orders", "db"):
        (root / "src" / f"{name}.py").write_text("".join(f"# {name} line {i}\n" for i in range(1, 13)))
    return root


def _fixtures():
    groups = [("valid", TESTS / "valid"), ("sequence", TESTS / "sequence"), ("workflow", TESTS / "workflow")]
    return [(f"{g}/{f.name}", f) for g, folder in groups for f in sorted(folder.glob("*.json"))]


def self_test():
    problems = []
    for name, mod in (("graph_validate", val), ("graph_geometry", geo), ("graph_sequence", graph_sequence),
                      ("graph_workflow", graph_workflow)):
        try:
            problems += [f"{name}: {p}" for p in mod.self_test()]
        except Exception as e:      # a crashing module self-test is a failure, not a traceback
            problems.append(f"{name}: self-test crashed: {type(e).__name__}: {e}")
    tmp = Path(tempfile.mkdtemp(prefix="graph-cli-"))
    try:
        root = val.scratch_repo(tmp)
        before = tree_checksum(root)
        out = tmp / "out"
        out.mkdir()
        fixtures = _fixtures()
        if len(fixtures) < 10:
            problems.append(f"only {len(fixtures)} fixtures found under {TESTS}")
        expected_files = set()
        for tag, f in fixtures:
            args = [str(f), "-o"]
            extra = ["--repo-root", str(root)] if f.name.startswith("source-") else []
            a, b = out / f"{f.parent.name}-{f.stem}-a.html", out / f"{f.parent.name}-{f.stem}-b.html"
            expected_files |= {a.name, b.name}
            ca, oa, ea = run(["render", args[0], "-o", str(a)] + extra)
            cb, _, _ = run(["render", args[0], "-o", str(b)] + extra)
            if ca != 0 or cb != 0 or not a.exists() or not b.exists():
                problems.append(f"{tag}: render failed ({ca}/{cb}): {oa.strip()} {ea.strip()}")
                continue
            if a.read_bytes() != b.read_bytes():
                problems.append(f"{tag}: two renders differ")
            text = a.read_text(encoding="utf-8")
            hits = forbidden(text)
            if hits:
                problems.append(f"{tag}: output contains {hits}")
            if "<svg" not in text or "data-k=" not in text or "data-ref=" not in text:
                problems.append(f"{tag}: output lacks the svg, data-k or data-ref")
            data = _panel_data(text)
            if data is None or not data["items"]:
                problems.append(f"{tag}: no panel data")
            elif {it["k"] for it in data["items"]} != set(range(len(data["items"]))):
                problems.append(f"{tag}: walkthrough indexes are not 0..n-1")
            else:
                n = len(data["items"])
                svg_text = text[text.index("<svg"):text.index("</svg>")]
                drawn = {int(k) for k in re.findall(r'\bdata-k="(\d+)"', svg_text)}
                if drawn != set(range(n)):
                    problems.append(f"{tag}: data-k in the svg {sorted(drawn)} is not 0..{n - 1}")
                for rid in re.findall(r'<g class="route[^"]* return"([^>]*)>', svg_text):
                    if "data-k=" not in rid:
                        problems.append(f"{tag}: a return arrow has no data-k, so the walkthrough would not highlight it")
                if sorted(data.get("stats", {})) != ["checked", "dev", "external", "planned", "since", "stale", "touched",
                                                     "unproven"]:
                    problems.append(f"{tag}: panel data lacks the legend counts")
                if "paint-order:stroke" not in svg_text:
                    problems.append(f"{tag}: svg text has no background halo")
        extra_files = sorted(p.name for p in out.iterdir() if p.name not in expected_files)
        if extra_files:
            problems.append(f"render left other files in the output folder: {extra_files}")

        # theme, and the page of a diagram with a repo root has the cited snippets in its panel data
        light = out / "light.html"
        c, _, _ = run(["render", str(TESTS / "valid" / "source-cited.json"), "-o", str(light), "--repo-root", str(root),
                       "--theme", "light"])
        text = light.read_text(encoding="utf-8") if light.exists() else ""
        if c != 0 or 'data-theme="light"' not in text.split("<body", 1)[0]:
            problems.append("--theme light did not set the page theme")
        data = _panel_data(text) or {"items": []}
        snippets = [s["snippet"] for it in data["items"] for s in it["sources"]]
        if "line 3\nline 4\nline 5" not in snippets:
            problems.append(f"panel data lacks the cited snippet: {snippets}")
        # a cited line that may hold a secret reaches the page only as the placeholder
        for name in ("source-hidden", "source-hidden-continued"):
            page = out / f"{name}.html"
            c, _, _ = run(["render", str(TESTS / "valid" / f"{name}.json"), "-o", str(page), "--repo-root", str(root)])
            html = page.read_text(encoding="utf-8") if page.exists() else ""
            if c != 0 or "line hidden: may hold a secret" not in html or any(
                    k in html for k in ("abcd1234efgh5678", "hunter2hunter2")):
                problems.append(f"{name}: the rendered page shows a secret line or lacks the placeholder")
        plain = out / "plain.html"
        run(["render", str(TESTS / "valid" / "source-cited.json"), "-o", str(plain)])
        data = _panel_data(plain.read_text(encoding="utf-8")) or {"items": []}
        if any(s["snippet"] is not None for it in data["items"] for s in it["sources"]):
            problems.append("a snippet is shown without a repo root")

        # invalid fixtures: exit 1 and nothing written
        for f in sorted((TESTS / "invalid").glob("*.json")):
            rule = f.stem.split("--")[0]
            extra = ["--repo-root", str(root)] if rule.startswith("source-") or rule in val.ROOT_RULES else []
            target = out / f"invalid-{f.stem}.html"
            code, text_out, text_err = run(["render", str(f), "-o", str(target)] + extra)
            if rule in WARNING_RULES:
                # a warning does not stop the render; it must still be printed
                if code != 0 or not target.exists() or rule not in text_out + text_err:
                    problems.append(f"invalid/{f.name}: a warning fixture gave exit {code}, file written "
                                    f"{target.exists()}, rule shown {rule in text_out + text_err}")
                continue
            if code != 1 or target.exists() or rule not in text_out + text_err:
                problems.append(f"invalid/{f.name}: exit {code}, file written {target.exists()}, "
                                f"rule shown {rule in text_out + text_err}")
        probe = subprocess.run([sys.executable, str(Path(__file__).resolve()), "render", str(TESTS / "invalid" / "unknown-field.json"),
                                "-o", str(out / "sub.html")], capture_output=True, text=True)
        if probe.returncode != 1 or (out / "sub.html").exists() or "unknown-field" not in probe.stdout:
            problems.append(f"subprocess render of an invalid fixture: exit {probe.returncode}")

        # render refuses geometry errors, through the same code path (a hand-built layout stands in for the layout)
        bad = json.loads((TESTS / "cli" / "bad-layout.json").read_text())
        target = out / "geometry.html"
        saved = graph_sequence.layout
        graph_sequence.layout = lambda d, strict_sources=False: bad
        try:
            code, text_out, _ = run(["render", str(TESTS / "valid" / "sequence-basic.json"), "-o", str(target)])
        finally:
            graph_sequence.layout = saved
        if code != 1 or target.exists() or "route-through-node" not in text_out:
            problems.append(f"geometry error not refused: exit {code}, written {target.exists()}, output {text_out.strip()!r}")

        # usage errors
        for argv, why in ((["render", str(TESTS / "valid" / "sequence-basic.json"), "-o", str(out / "x.txt")], "-o not .html"),
                          (["render", str(TESTS / "valid" / "sequence-basic.json")], "no -o"),
                          (["bogus"], "unknown command"), ([], "no command"),
                          (["render", str(TESTS / "valid" / "sequence-basic.json"), "-o", str(out / "x.html"), "--theme", "pink"], "bad theme"),
                          (["validate", str(TESTS / "valid" / "sequence-basic.json"), "--repo-root", str(tmp / "nope")], "bad root"),
                          (["from-trace", str(TESTS / "cli" / "trace.json"), "-o", str(out / "x.txt")], "trace -o not .json")):
            code, _, _ = run(argv)
            if code != 2:
                problems.append(f"usage error ({why}) exited {code}, not 2")
        if (out / "x.txt").exists() or (out / "x.html").exists():
            problems.append("a usage error wrote a file")

        # validate: human lines and JSON
        code, text_out, _ = run(["validate", str(TESTS / "invalid" / "unknown-field.json")])
        if code != 1 or not re.search(r"^error unknown-field \S+: ", text_out, re.M):
            problems.append(f"validate human output wrong: exit {code}: {text_out!r}")
        code, text_out, _ = run(["validate", str(TESTS / "invalid" / "unknown-field.json"), "--json"])
        try:
            parsed = json.loads(text_out)
            if code != 1 or parsed["ok"] or not parsed["diagnostics"] or parsed["diagnostics"][0]["rule"] != "unknown-field":
                problems.append("validate --json content wrong")
        except ValueError:
            problems.append("validate --json output does not parse")
        code, text_out, _ = run(["validate", str(TESTS / "valid" / "sequence-basic.json"), "--json"])
        if code != 0 or not json.loads(text_out)["ok"]:
            problems.append("validate --json on a valid fixture failed")

        # markup in text is escaped, everywhere
        evil = json.loads((TESTS / "valid" / "sequence-basic.json").read_text())
        evil["title"] = "T</script><img src=x onerror=alert(1)>"
        evil["participants"][0]["label"] = "B<b>&\"'"
        evil["steps"][0]["note"] = "</script><script>alert(1)</script>"
        evil_path, evil_out = tmp / "evil.json", out / "evil.html"
        evil_path.write_text(json.dumps(evil))
        code, _, _ = run(["render", str(evil_path), "-o", str(evil_out)])
        text = evil_out.read_text(encoding="utf-8") if evil_out.exists() else ""
        if code != 0 or "<img" in text or "<b>" in text or text.count("</script>") != 2 or text.count("<script") != 2:
            problems.append("markup in diagram text was not escaped")
        elif _panel_data(text)["title"] != evil["title"]:
            problems.append("title did not survive the JSON block")

        # trace import
        troot = _trace_repo(tmp)
        tbefore = tree_checksum(troot)
        ir_out, page = out / "trace-ir.json", out / "trace.html"
        code, so, se = run(["from-trace", str(TESTS / "cli" / "trace.json"), "-o", str(ir_out)])
        if code != 0 or not ir_out.exists():
            problems.append(f"from-trace failed: {code} {so} {se}")
        else:
            ir_data = json.loads(ir_out.read_text())
            if [p["label"] for p in ir_data["participants"]] != ["api.py", "orders.py", "db.py"]:
                problems.append(f"trace participants wrong: {ir_data['participants']}")
            if [s["label"] for s in ir_data["steps"]] != ["place_order", "save"] or len(ir_data["edges"]) != 2:
                problems.append("trace steps or edges wrong")
            code, so, _ = run(["validate", str(ir_out), "--repo-root", str(troot)])
            if code != 0 or not so.startswith("ok:"):
                problems.append(f"trace IR does not validate cleanly with a repo root: {so}")
            code, so, se = run(["render", str(ir_out), "-o", str(page), "--repo-root", str(troot)])
            text = page.read_text(encoding="utf-8") if page.exists() else ""
            if code != 0:
                problems.append(f"trace render failed: {so} {se}")
            elif not re.search(r'class="route unproven"[^>]*data-ref="steps\[1\]"', text) \
                    or re.search(r'class="route unproven"[^>]*data-ref="steps\[0\]"', text):
                problems.append("only the heuristic hop should be drawn unproven")
            else:
                items = _panel_data(text)["items"]
                if not (items[1]["unproven"] and not items[0]["unproven"]):
                    problems.append("panel does not mark the heuristic hop unproven")
                if not any(s["snippet"] for s in items[0]["sources"]):
                    problems.append("trace call site has no snippet with a repo root")
        if tree_checksum(troot) != tbefore:
            problems.append("the trace repo root changed")
        # -o problems: an existing folder, an unwritable folder, the trace file itself; the file mode follows the umask
        seq_ok = str(TESTS / "valid" / "sequence-basic.json")
        folder_out, folder_json, linked = tmp / "folder.html", tmp / "dir.json", tmp / "sub"
        for d in (folder_out, folder_json, linked):
            d.mkdir()
        locked = tmp / "locked"
        locked.mkdir()
        locked.chmod(0o555)
        trace_in = str(TESTS / "cli" / "trace.json")
        trace_copy = tmp / "t.json"
        trace_copy.write_text(Path(trace_in).read_text())
        try:
            cases = [(["render", seq_ok, "-o", str(folder_out)], "render -o an existing folder"),
                     (["from-trace", trace_in, "-o", str(folder_json)], "from-trace -o an existing folder"),
                     (["from-trace", str(trace_copy), "-o", str(trace_copy)], "from-trace -o its own input"),
                     (["from-trace", str(trace_copy), "-o", str(linked / ".." / "t.json")],
                      "from-trace -o its own input by another path")]
            if os.access(locked, os.W_OK):       # running as root: a folder cannot be made unwritable
                print("note: unwritable-folder case not run (the folder stays writable)", file=sys.stderr)
            else:
                cases += [(["render", seq_ok, "-o", str(locked / "x.html")], "render -o an unwritable folder"),
                          (["from-trace", trace_in, "-o", str(locked / "x.json")], "from-trace -o an unwritable folder")]
            for argv, why in cases:
                code, _, se = run(argv)
                if code != 2 or not se.strip() or "Traceback" in se:
                    problems.append(f"{why}: exit {code}, stderr {se.strip()!r}")
            if trace_copy.read_text() != Path(trace_in).read_text():
                problems.append("from-trace overwrote its own input")
            if any(p.name.startswith(".graph-") for d in (tmp, locked) for p in d.iterdir()):
                problems.append("a refused write left a temp file")
            if any(folder_out.iterdir()) or any(folder_json.iterdir()):
                problems.append("a refused write left files in the output folder")
        finally:
            locked.chmod(0o755)
        mode_out = out / "mode.html"
        code, _, _ = run(["render", seq_ok, "-o", str(mode_out)])
        if code != 0 or (mode_out.stat().st_mode & 0o777) != (0o666 & ~_umask()):
            problems.append(f"output file mode {oct(mode_out.stat().st_mode & 0o777) if mode_out.exists() else None}, "
                            f"want {oct(0o666 & ~_umask())}")

        # a trace with a repeated pair, a self hop and a return hop: every hop keeps its own edge, provenance and call site
        rep_ir, rep_page = out / "trace-repeat-ir.json", out / "trace-repeat.html"
        code, so, se = run(["from-trace", str(TESTS / "cli" / "trace-repeat.json"), "-o", str(rep_ir)])
        if code != 0 or not rep_ir.exists():
            problems.append(f"from-trace (repeat) failed: {code} {so} {se}")
        else:
            rep = json.loads(rep_ir.read_text())
            if [s.get("edge") for s in rep["steps"]] != [e.get("id") for e in rep["edges"]] \
                    or len({e.get("id") for e in rep["edges"]}) != 4:
                problems.append("trace steps do not each name their own edge id")
            code, so, se = run(["render", str(rep_ir), "-o", str(rep_page), "--repo-root", str(troot)])
            text = rep_page.read_text(encoding="utf-8") if rep_page.exists() else ""
            if code != 0:
                problems.append(f"trace (repeat) render failed: {so} {se}")
            else:
                svg_text = text[text.index("<svg"):text.index("</svg>")]
                styles = {int(i): st for st, i in re.findall(r'<g class="route (\w+)[^"]*"[^>]*data-ref="steps\[(\d+)\]"', svg_text)}
                if styles != {0: "solid", 1: "unproven", 2: "unproven", 3: "unproven"}:
                    problems.append(f"trace (repeat) route styles wrong: {styles}")
                items = _panel_data(text)["items"]
                want = [("src/api.py", 3, "api line 3"), ("src/orders.py", 5, "orders line 5"),
                        ("src/orders.py", 7, "orders line 7"), ("src/api.py", 11, "api line 11")]
                if [it["unproven"] for it in items] != [False, True, True, True]:
                    problems.append("trace (repeat) panel provenance wrong")
                for i, (path, line, snip) in enumerate(want):
                    srcs = items[i]["sources"] if i < len(items) else []
                    if len(srcs) != 1 or (srcs[0]["path"], srcs[0]["line"]) != (path, line) or snip not in (srcs[0]["snippet"] or ""):
                        problems.append(f"trace (repeat) step {i} shows {[(s['path'], s['line']) for s in srcs]}, not {path}:{line}")
        if tree_checksum(troot) != tbefore:
            problems.append("the trace repo root changed (repeat)")
        for bad_trace, why in (({"paths": []}, "empty paths"), ({}, "no paths"), ({"paths": [{"steps": []}]}, "no steps"),
                               ({"paths": [{"steps": [{"from_file": "a.py"}]}]}, "missing fields")):
            tp, tout = tmp / "bad-trace.json", out / "bad-trace-ir.json"
            tp.write_text(json.dumps(bad_trace))
            code, _, se = run(["from-trace", str(tp), "-o", str(tout)])
            if code != 2 or tout.exists() or not se.strip():
                problems.append(f"from-trace on {why}: exit {code}, written {tout.exists()}")

        problems += _feature_tests(tmp, out)

        # nothing was written under the scratch repo root, and nothing else is left behind
        if tree_checksum(root) != before:
            problems.append("the repo root changed during validate and render")
        leftovers = [p.name for p in out.iterdir() if p.name.startswith(".graph-")]
        if leftovers:
            problems.append(f"temp files left behind: {leftovers}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return problems


def _svgs(text):
    return re.findall(r"<svg class=\"flow\"[^>]*>.*?</svg>", text, re.S)


def _feature_tests(tmp, out):
    """Pins and repin, --changed-since on a scratch git repo, the developer view and planned items."""
    problems = []
    # the developer view: a second, hidden drawing with the same walkthrough indexes and its own marker ids
    page = out / "dev.html"
    code, so, se = run(["render", str(TESTS / "valid" / "sequence-dev-labels.json"), "-o", str(page)])
    text = page.read_text(encoding="utf-8") if page.exists() else ""
    svgs = _svgs(text)
    if code != 0 or len(svgs) != 2 or " hidden " not in svgs[1].split(">", 1)[0] + " ":
        problems.append(f"dev view: want two drawings, the second hidden ({code}, {len(svgs)}) {so} {se}")
    else:
        ks = [sorted(set(re.findall(r'data-k="(\d+)"', x))) for x in svgs]
        ids = re.findall(r'\bid="([^"]+)"', text)
        if ks[0] != ks[1]:
            problems.append(f"dev view: walkthrough indexes differ between drawings: {ks}")
        if len(ids) != len(set(ids)):
            problems.append("dev view: an id is used twice in the page")
        if "INSERT INTO orders" not in svgs[1] or "INSERT INTO orders" in svgs[0]:
            problems.append("dev view: the developer label is not in the second drawing only")
        data = _panel_data(text)
        if not data["stats"]["dev"] or not any(it.get("dev_label") for it in data["items"]):
            problems.append("dev view: panel data lacks the developer labels")
        pairs = [sorted(set(re.findall(r'<g class="route[^"]*" data-ref="([^"]+)" data-k="(\d+)"', x))) for x in svgs]
        if not pairs[0] or pairs[0] != pairs[1]:
            problems.append(f"dev view: a step has another walkthrough index in the developer drawing: {pairs}")
    # ref_k numbers a drawing by another order: reversed indexes come out reversed, ref by ref
    d, _ = val.load(TESTS / "valid" / "workflow-planned.json")
    lay = make_layout(d, False)
    items, _ = graph_svg.walkthrough(lay, d)
    flip = {it["ref"]: len(items) - 1 - it["k"] for it in items}
    drawn = re.findall(r'<g class="node[^"]*" data-ref="([^"]+)" data-k="(\d+)"', graph_svg.to_svg(lay, d, ref_k=flip))
    at = {n.id: n.at for n in d.nodes}
    if not drawn or any(int(k) != flip[at[ref]] for ref, k in drawn):
        problems.append(f"to_svg ref_k does not renumber the drawing by ref: {drawn}")
    one = out / "one.html"
    run(["render", str(TESTS / "valid" / "sequence-basic.json"), "-o", str(one)])
    if len(_svgs(one.read_text(encoding="utf-8"))) != 1:
        problems.append("a diagram without developer labels has more than one drawing")
    # a layout error in the developer view alone refuses the render
    saved, calls = geo.check, []
    def second_bad(layout):
        calls.append(1)
        return [ir.diag("error", "route-through-node", "x", "test")] if len(calls) == 2 else saved(layout)
    geo.check = second_bad
    try:
        bad_dev = out / "bad-dev.html"
        code, so, _ = run(["render", str(TESTS / "valid" / "sequence-dev-labels.json"), "-o", str(bad_dev)])
    finally:
        geo.check = saved
    if code != 1 or bad_dev.exists() or "developer view: " not in so:
        problems.append(f"a layout error in the developer view is not refused: {code} {so!r}")

    # planned items: their own style, never unproven, counted, no source warning
    (tmp / "planned").mkdir()
    root = val.scratch_repo(tmp / "planned")
    page = out / "planned.html"
    code, so, se = run(["render", str(TESTS / "valid" / "sequence-planned.json"), "-o", str(page), "--repo-root", str(root)])
    text = page.read_text(encoding="utf-8") if page.exists() else ""
    if code != 0 or "edge-without-source" in so + se:
        problems.append(f"planned render: {code} {so} {se}")
    else:
        svg = _svgs(text)[0]
        styles = re.findall(r'<g class="route (\w+)[^"]*"[^>]*data-ref="steps\[(\d+)\]"', svg)
        if {st for st, i in styles if i in ("1", "2")} != {"planned"} or "unproven" in {st for st, _ in styles}:
            problems.append(f"planned steps are not drawn planned: {styles}")
        if 'class="actor planned"' not in svg or _panel_data(text)["stats"]["planned"] != 3:
            problems.append(f"planned participant or count wrong: {_panel_data(text)['stats']}")
    page = out / "wplanned.html"
    run(["render", str(TESTS / "valid" / "workflow-planned.json"), "-o", str(page)])
    text = page.read_text(encoding="utf-8") if page.exists() else ""
    if 'class="node box planned"' not in text or len(_svgs(text)) != 2:
        problems.append("a planned workflow node is not drawn planned, or its developer view is missing")

    # pins: repin pins, a move fails validate until repin moves it, a change warns until accepted
    if shutil.which("git") is None:
        print("note: pin and --changed-since cases not run (no git)", file=sys.stderr)
        return problems
    repo = tmp / "pins"
    (repo / "src").mkdir(parents=True)
    body = ["def place_order(request):", "    return save_order(request)", "", "API_KEY = 'abcd1234efgh5678'", "",
            "def save_order(db, order):", "    db.write_order(order)", "", "def mail_receipt(order):",
            "    send_receipt(order)"]
    (repo / "src" / "app.py").write_text("\n".join(body) + "\n")
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.invalid", GIT_COMMITTER_NAME="t",
               GIT_COMMITTER_EMAIL="t@example.invalid", GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
    git = lambda *a: subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, env=env)
    git("init", "-q")
    git("add", "-A")
    git("commit", "-q", "-m", "one")
    ir_path = tmp / "pins.json"
    ir_path.write_text(json.dumps({"kind": "sequence", "title": "Pins", "participants": [
        {"id": "api", "label": "API"}, {"id": "db", "label": "DB"}, {"id": "mail", "label": "Mail", "external": True}],
        "edges": [{"from": "api", "to": "db", "sources": [{"path": "src/app.py", "line": 6, "end_line": 7},
                                                            {"path": "src/app.py", "line": 4}]},
                  {"from": "api", "to": "mail", "sources": [{"path": "src/app.py", "line": 9}]}],
        "steps": [{"from": "api", "to": "db", "label": "save"}, {"from": "api", "to": "mail", "label": "mail"}]}))
    before = ir_path.read_text()
    code, so, se = run(["repin", str(ir_path), "--repo-root", str(repo), "-o", str(ir_path)])
    pinned = json.loads(ir_path.read_text())
    pins = [s.get("pin") for e in pinned["edges"] for s in e["sources"]]
    if code != 0 or not all(pins) or "abcd1234" in ir_path.read_text() or "3 pinned" not in so:
        problems.append(f"repin did not pin every source: {code} {so} {se} {pins}")
    code, so, _ = run(["validate", str(ir_path), "--repo-root", str(repo)])
    if code != 0 or re.search(r"^(error|warning) ", so, re.M):
        problems.append(f"a freshly pinned diagram does not validate cleanly: {so}")
    # a new secret value on the pinned line changes nothing
    (repo / "src" / "app.py").write_text("\n".join(body[:3] + ["API_KEY = 'zzzz9999yyyy8888'"] + body[4:]) + "\n")
    code, so, _ = run(["validate", str(ir_path), "--repo-root", str(repo)])
    if code != 0 or re.search(r"^(error|warning) ", so, re.M):
        problems.append(f"a new secret value on a pinned line is reported: {so}")
    # two lines added on top move the distinctive citations; the hidden one is never followed, so it reads as changed
    (repo / "src" / "app.py").write_text("\n".join(["import os", ""] + body[:3] + ["API_KEY = 'zzzz9999yyyy8888'"]
                                                   + body[4:]) + "\n")
    code, so, se = run(["validate", str(ir_path), "--repo-root", str(repo)])
    if code != 1 or so.count("error source-moved") != 2 or "now at line 8" not in so \
            or "warning source-changed edges[0].sources[1]" not in so + se:
        problems.append(f"moved citations not reported: {code} {so!r}")
    page = out / "moved.html"
    code, _, _ = run(["render", str(ir_path), "-o", str(page), "--repo-root", str(repo)])
    if code != 1 or page.exists():
        problems.append("render does not refuse a moved citation")
    code, so, se = run(["repin", str(ir_path), "--repo-root", str(repo), "-o", str(ir_path)])
    fixed = json.loads(ir_path.read_text())
    moved = fixed["edges"][0]["sources"][0]
    if code != 0 or (moved["line"], moved["end_line"]) != (8, 9) or "2 moved" not in so or "1 left" not in so \
            or fixed["edges"][0]["sources"][1]["line"] != 4:
        problems.append(f"repin did not move the citations: {so} {se} {moved}")
    fixed["edges"][0]["sources"][1]["line"] = 6        # the hidden line is moved by hand, as SKILL.md says
    ir_path.write_text(json.dumps(fixed))
    # an edit inside a pinned range warns, shows on the page, and stays until accepted
    lines = (repo / "src" / "app.py").read_text().splitlines()
    lines[8] = "    db.write_order(order, fast=True)"
    (repo / "src" / "app.py").write_text("\n".join(lines) + "\n")
    code, so, se = run(["render", str(ir_path), "-o", str(page), "--repo-root", str(repo)])
    data = _panel_data(page.read_text(encoding="utf-8")) if page.exists() else None
    if code != 0 or "source-changed" not in so + se or not data or data["stats"]["stale"] != 1 \
            or not data["items"][0]["stale"]:
        problems.append(f"a changed citation is not warned about and marked: {code} {so} {se}")
    code, _, se = run(["repin", str(ir_path), "--repo-root", str(repo), "-o", str(ir_path)])
    code2, so2, _ = run(["validate", str(ir_path), "--repo-root", str(repo)])
    if "changed since pinned" not in se or "source-changed" not in so2:
        problems.append("repin without --accept-changed took the change")
    run(["repin", str(ir_path), "--repo-root", str(repo), "-o", str(ir_path), "--accept-changed"])
    code, so, _ = run(["validate", str(ir_path), "--repo-root", str(repo)])
    if code != 0 or re.search(r"^(error|warning) ", so, re.M):
        problems.append(f"repin --accept-changed did not take the change: {so}")
    # repin refuses a diagram with other errors and writes nothing; it needs a repo root
    bad = tmp / "bad-pins.json"
    bad.write_text(before.replace('"title"', '"bogus": 1, "title"'))
    target = tmp / "bad-out.json"
    code, so, _ = run(["repin", str(bad), "--repo-root", str(repo), "-o", str(target)])
    if code != 1 or target.exists() or "unknown-field" not in so:
        problems.append(f"repin of an invalid diagram: exit {code}, written {target.exists()}")
    if run(["repin", str(ir_path), "-o", str(target)])[0] != 2 or target.exists():
        problems.append("repin without --repo-root is not a usage error")
    # a cited file that becomes unreadable between the check and the loop: a plain message, nothing written
    n_src = ir_path.read_text(encoding="utf-8").count('"path"')
    calls, real_read = [0], graph_sources.read_lines
    def flaky(real):
        calls[0] += 1
        return (None, "unreadable (refused by the test)") if calls[0] > n_src else real_read(real)
    target.unlink(missing_ok=True)
    try:
        graph_sources.read_lines = flaky
        code, _, se = run(["repin", str(ir_path), "--repo-root", str(repo), "-o", str(target)])
    finally:
        graph_sources.read_lines = real_read
    if code != 2 or target.exists() or "cannot be read now" not in se or "Traceback" in se:
        problems.append(f"repin of a file that became unreadable: exit {code}, written {target.exists()}, {se!r}")

    # --changed-since: only the steps whose cited lines changed are marked; untracked files count as new
    git("add", "-A")
    git("commit", "-q", "-m", "two")
    lines = (repo / "src" / "app.py").read_text().splitlines()
    lines[10] = "def mail_receipt(order, to):"
    (repo / "src" / "app.py").write_text("\n".join(lines) + "\n")
    page = out / "since.html"
    code, so, se = run(["render", str(ir_path), "-o", str(page), "--repo-root", str(repo), "--changed-since", "HEAD"])
    text = page.read_text(encoding="utf-8") if page.exists() else ""
    data = _panel_data(text) if text else None
    if code != 0 or not data or [it["touched"] for it in data["items"]] != [False, True] \
            or data["stats"]["since"] != "HEAD" or data["stats"]["touched"] != 1:
        problems.append(f"--changed-since marks the wrong steps: {code} {so} {se} "
                        f"{[it['touched'] for it in data['items']] if data else None}")
    elif not re.search(r'class="route solid changed"[^>]*data-ref="steps\[1\]"', text) \
            or re.search(r'class="route [^"]*changed[^"]*"[^>]*data-ref="steps\[0\]"', text):
        problems.append("--changed-since draws the wrong route green")
    (repo / "src" / "new.py").write_text("x = 1\n")
    keep = tree_checksum(repo / "src"), git("status", "--porcelain").stdout
    nir = tmp / "new.json"
    nir.write_text(json.dumps({"kind": "workflow", "title": "n", "nodes": [
        {"id": "a", "label": "A", "shape": "start", "sources": [{"path": "src/new.py", "line": 1}]},
        {"id": "b", "label": "B", "sources": [{"path": "src/app.py", "line": 1}]}], "links": [{"from": "a", "to": "b"}]}))
    page = out / "since-new.html"
    code, so, se = run(["render", str(nir), "-o", str(page), "--repo-root", str(repo), "--changed-since", "HEAD"])
    text = page.read_text(encoding="utf-8") if page.exists() else ""
    if code != 0 or 'class="node start changed"' not in text or 'class="node box changed"' in text:
        problems.append(f"an untracked cited file is not marked changed: {code} {so} {se}")
    for argv, why in ((["--changed-since", "HEAD"], "no repo root"), (["--repo-root", str(repo), "--changed-since", "-x"], "option-shaped rev"),
                      (["--repo-root", str(repo), "--changed-since", "nope"], "unknown rev"),
                      (["--repo-root", str(tmp / "planned" / "repo"), "--changed-since", "HEAD"], "not a git repo")):
        target = out / "since-bad.html"
        diagram = ir_path if why != "not a git repo" else TESTS / "valid" / "source-cited.json"
        code, _, se = run(["render", str(diagram), "-o", str(target)] + argv)
        if code != 2 or target.exists() or "Traceback" in se:
            problems.append(f"--changed-since with {why}: exit {code}, written {target.exists()}")
    if (tree_checksum(repo / "src"), git("status", "--porcelain").stdout) != keep:
        problems.append("--changed-since changed the work tree or the git state")
    return problems + _since_names(tmp, out, env)


def _since_names(tmp, out, env):
    """--changed-since with awkward names and patches: a space and a tab in a file name, an added line that looks like
    a patch header, a pure deletion, an external diff tool in the repo config, and a root below the repo top."""
    problems = []
    repo = tmp / "names"
    (repo / "src").mkdir(parents=True)
    git = lambda *a: subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, env=env)
    tab = os.name != "nt"     # Windows refuses a tab in a file name
    files = {"src/my file.py": 6, "src/del.py": 6, "src/far.py": 6, "src/[ab].py": 6, "src/a.py": 6}
    if tab:
        files["src/tab\tname.py"] = 6
    for name in files:
        (repo / name).write_text("".join(f"{Path(name).stem} {i}\n" for i in range(1, 9)))
    git("init", "-q")
    git("config", "diff.external", "false")     # --no-ext-diff must keep git's own patch
    git("add", "-A")
    git("commit", "-q", "-m", "one")
    spaced = (repo / "src/my file.py").read_text().splitlines()
    spaced[0:0] = ["++ b/src/far.py", "+++ b/src/far.py"]   # added lines that read like a header
    spaced[7] = "changed"                                     # was line 6, now line 8
    (repo / "src/my file.py").write_text("\n".join(spaced) + "\n")
    if tab:
        tabbed = (repo / "src/tab\tname.py").read_text().splitlines()
        tabbed[5] = "changed"
        (repo / "src/tab\tname.py").write_text("\n".join(tabbed) + "\n")
    dl = (repo / "src/del.py").read_text().splitlines()
    del dl[6]                                                 # removes line 7: lines 6 and 7 count as touched
    (repo / "src/del.py").write_text("\n".join(dl) + "\n")
    far = (repo / "src/far.py").read_text().splitlines()
    far[0] = "@@ -1 +6 @@"                    # far from the cited line 6, and only a hunk header if read unanchored
    (repo / "src/far.py").write_text("\n".join(far) + "\n")
    for name, i in (("src/a.py", 5), ("src/[ab].py", 0)):   # as a glob, "[ab].py" would also bring a.py's line 6
        text = (repo / name).read_text().splitlines()
        text[i] = "changed"
        (repo / name).write_text("\n".join(text) + "\n")
    cites = [("src/my file.py", 8), ("src/del.py", 6), ("src/far.py", 6), ("src/[ab].py", 6)]
    want = [True, True, False, False]
    if tab:
        cites.append(("src/tab\tname.py", 6))
        want.append(True)
    nodes = [{"id": f"n{i}", "label": f"N{i}", "sources": [{"path": p, "line": ln}]} for i, (p, ln) in enumerate(cites)]
    nodes[0]["shape"] = "start"
    diagram = {"kind": "workflow", "title": "names", "nodes": nodes,
               "links": [{"from": f"n{i}", "to": f"n{i + 1}"} for i in range(len(nodes) - 1)]}
    for label, root, prefix in (("top", repo, ""), ("subfolder", repo / "src", "src/")):
        for n, (p, ln) in zip(diagram["nodes"], cites):
            n["sources"][0]["path"] = p[len(prefix):]
        ir_file, page = tmp / f"names-{label}.json", out / f"names-{label}.html"
        ir_file.write_text(json.dumps(diagram))
        code, so, se = run(["render", str(ir_file), "-o", str(page), "--repo-root", str(root), "--changed-since", "HEAD"])
        data = _panel_data(page.read_text(encoding="utf-8")) if page.exists() else None
        got = [it["touched"] for it in sorted(data["items"], key=lambda it: it["ref"])] if data else None
        if code != 0 or got != want:
            problems.append(f"--changed-since ({label} root) with awkward names: {code} {got}, want {want} {so} {se}")
    return problems


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
