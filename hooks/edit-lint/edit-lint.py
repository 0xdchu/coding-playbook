#!/usr/bin/env python3
"""Per-edit lint hook (CPB-19): lint each file an agent edits with the repo's own commands, and give the failures
back to the agent at once. Feedback, never a gate: `converge`, the builder's checks and the reviewer stay the gates.

  PostToolUse (Edit|Write|MultiEdit|NotebookEdit):  edit-lint.py post-tool
  PreToolUse  (Bash|Edit|Write|MultiEdit|NotebookEdit):  edit-lint.py pre-tool
  The owner, in a terminal:  edit-lint.py approve [<repo>]
  edit-lint.py --self-test

The repo's lint file is `.claude/lint.json` at its top:
  {"lint": [{"glob": "*.py", "command": "ruff check --quiet"}, {"glob": "src/**/*.ts", "command": "npx eslint"}]}
Printable text only, and every glob must be valid, or the file is refused. Each command whose glob matches the edited
path (relative to the top, `/` separators; `**/` matches zero or more folders; `*`, `?` and `[…]`/`[!…]` never match
a `/`; a glob with no `/` matches the file name in any folder) runs through /bin/sh from the top, as `<command> <path>`
(`./<path>` when the path starts with `-`), in the file's order; a signal to the hook kills the running command. Exit 0 passes and shows nothing; any other exit gives the agent the command,
the path and the output (60 lines, 6,000 characters at most). 30 s per command, 60 s for all commands of one edit
(EDIT_LINT_TIMEOUT and EDIT_LINT_BUDGET override them, for the self-test).

Trust: a lint file runs only while its exact bytes match a content the owner approved for that clone (all work trees
of one clone share it). Approvals live in ~/.claude/edit-lint/approvals.json. `approve` asks for a typed `yes` on a
terminal, which stops a plain call from an agent's shell but not one wrapped in a pseudo-terminal (`script`), so the
fence is pre-tool: it denies an edit-tool path in the store (case-folded) and a Bash command whose raw text names
`.claude/edit-lint`, `edit-lint/approvals` or `edit-lint/seen`, or `edit-lint.py approve` (pipes, eval, `sh -c`,
`script --command`, `$( )` and argument lists included). Messages are not exempt: a commit message, PR body, heredoc
or grep that names them is refused too (the price of reading raw text; write such text with the editor and pass the
file with `-F`/`--body-file`). Like the owner-token guard, it catches mistakes and casual use, not a script file, a variable or
words split or encoded to hide them.

The hook never blocks: post-tool and pre-tool always exit 0, and any error becomes at most one line to the agent.
Edits made through shell commands are not seen.
"""
import hashlib
import json
import os
import re
import shlex
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

LINT_FILE = Path(".claude") / "lint.json"
EDIT_TOOLS = ("Edit", "Write", "MultiEdit", "NotebookEdit")
MAX_LINES, MAX_CHARS = 60, 6000
SEEN_DAYS = 7
RUNNING = [None]  # the process group of the lint command running now, killed if the hook itself is stopped


def on_signal(signum, frame):
    if RUNNING[0]:
        try:
            os.killpg(RUNNING[0], signal.SIGKILL)
        except OSError:
            pass
    os._exit(0)


def store():
    return Path(os.path.expanduser("~")) / ".claude" / "edit-lint"


def seconds(name, default):
    try:
        return max(0.1, float(os.environ.get(name, default)))
    except ValueError:
        return default


class Unparsable(Exception):
    pass


def parse_lint(data):
    """[(glob, command)] from the lint file's bytes, or Unparsable."""
    try:
        doc = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as e:
        raise Unparsable(f"not JSON: {e}")
    if not isinstance(doc, dict) or set(doc) != {"lint"} or not isinstance(doc["lint"], list):
        raise Unparsable('the file must be {"lint": [{"glob": …, "command": …}, …]} and nothing else')
    rules = []
    for i, entry in enumerate(doc["lint"], 1):
        if not isinstance(entry, dict) or set(entry) != {"glob", "command"} \
                or not all(isinstance(entry[k], str) and entry[k].strip() for k in ("glob", "command")):
            raise Unparsable(f"entry {i} needs exactly a non-empty `glob` and `command`")
        g, c = entry["glob"].strip(), entry["command"].strip()
        try:
            glob_match(g, "x")
        except re.error as e:
            raise Unparsable(f"entry {i}: the glob {g!r} is not valid ({e})")
        if not (g.isprintable() and c.isprintable()):
            raise Unparsable(f"entry {i} holds a control or invisible character; write plain text so the owner sees "
                             "exactly what runs")
        rules.append((g, c))
    if not rules:
        raise Unparsable("the `lint` list is empty")
    return rules


def glob_match(glob, rel):
    """One translator for every glob; a glob with no `/` outside its classes is matched against the file name alone."""
    # `**/` matches zero or more folders; a plain `*` stays inside one folder
    rx, i, has_slash = "", 0, False
    while i < len(glob):
        if glob.startswith("**/", i):
            rx, i, has_slash = rx + "(?:[^/]+/)*", i + 3, True
        elif glob.startswith("**", i):
            rx, i = rx + ".*", i + 2
        elif glob[i] == "*":
            rx, i = rx + "[^/]*", i + 1
        elif glob[i] == "?":
            rx, i = rx + "[^/]", i + 1
        elif glob[i] == "[" and "]" in glob[i + 2 + (glob[i + 1:i + 2] in ("!", "^")):]:
            neg = glob[i + 1] in ("!", "^")
            start = i + 1 + neg  # the first member may be `]`
            end = glob.index("]", start + 1)
            raw = glob[start:end]  # `/` stays, so a range that ends at it keeps its other members
            # `\`, `[` and `]` are members; a `-` at either edge is a member, not a range
            body = "".join("\\" + c if c in "\\[]" or (c == "-" and k in (0, len(raw) - 1)) else c
                           for k, c in enumerate(raw))
            # a class never matches a folder separator
            rx, i = rx + ("[^" + body + "/]" if neg else "(?!/)[" + body + "]"), end + 1
        else:
            has_slash = has_slash or glob[i] == "/"
            rx, i = rx + re.escape(glob[i]), i + 1
    if not has_slash:
        rel = rel.rpartition("/")[2]
    return re.fullmatch(rx, rel) is not None


def git(cwd, *args):
    out = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, timeout=10)
    return out.stdout.decode("utf-8", "replace").strip() if out.returncode == 0 else None


def repo_of(path):
    """(top, clone id) of the work tree holding path, or None."""
    folder = path.parent
    if not folder.is_dir():
        return None
    top = git(folder, "rev-parse", "--show-toplevel")
    common = git(folder, "rev-parse", "--path-format=absolute", "--git-common-dir")
    if not top or not common:
        return None
    return Path(top).resolve(), str(Path(common).resolve())


def load_approvals():
    try:
        data = json.loads((store() / "approvals.json").read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def approved(clone, digest):
    hashes = load_approvals().get(clone)
    return isinstance(hashes, list) and digest in hashes


def first_time(session):
    """True once per session ID: the approval message is shown on the first edit only."""
    seen = store() / "seen"
    seen.mkdir(parents=True, exist_ok=True)
    now = time.time()
    for old in seen.iterdir():
        try:
            if now - old.stat().st_mtime > SEEN_DAYS * 86400:
                old.unlink()
        except OSError:
            pass
    mark = seen / hashlib.sha256(str(session).encode()).hexdigest()[:32]
    if mark.exists():
        return False
    mark.touch()
    return True


def trimmed(text):
    lines = text.rstrip("\n").split("\n")
    cut = max(0, len(lines) - MAX_LINES)
    body = "\n".join(lines[:MAX_LINES])
    if len(body) > MAX_CHARS:
        cut += body[MAX_CHARS:].count("\n") + 1
        body = body[:MAX_CHARS]
    return body + (f"\n… {cut} more line(s) cut" if cut else "")


def run_one(command, rel, top, limit):
    """(exit code or None on timeout, output)."""
    arg = "./" + rel if rel.startswith("-") else rel  # never read as an option
    proc = subprocess.Popen(f"{command} {shlex.quote(arg)}", shell=True, cwd=top, stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True)
    RUNNING[0] = proc.pid
    try:
        out = proc.communicate(timeout=limit)[0]
        return proc.returncode, out.decode("utf-8", "replace")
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
    finally:
        RUNNING[0] = None


def file_hash(path):
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return None


def post_tool(event):
    """The text for the agent after an edit, or ''."""
    if event.get("tool_name") not in EDIT_TOOLS:
        return ""
    params = event.get("tool_input") or {}
    raw = params.get("file_path") or params.get("notebook_path")
    if not isinstance(raw, str) or not raw:
        return ""
    path = Path(raw) if os.path.isabs(raw) else Path(event.get("cwd") or os.getcwd()) / raw
    if not path.is_file():
        return ""
    found = repo_of(path)
    if not found:
        return ""
    top, clone = found
    lint = top / LINT_FILE
    try:
        rel = path.resolve().relative_to(top).as_posix()
    except ValueError:
        return ""  # outside the repo
    if not lint.is_file():
        return ""
    try:
        data = lint.read_bytes()
    except OSError as e:
        return f"edit-lint: {top / LINT_FILE} cannot be read: {e.strerror or e}"
    try:
        rules = parse_lint(data)
    except Unparsable as e:
        return f"edit-lint: {top / LINT_FILE} cannot be read: {e}"
    if not approved(clone, hashlib.sha256(data).hexdigest()):
        if first_time(event.get("session_id") or "no-session"):
            me = Path(os.path.expanduser("~")) / ".claude" / "hooks" / "edit-lint" / "edit-lint.py"
            return (f"edit-lint: {top / LINT_FILE} is not approved (or changed since it was), so no lint ran. "
                    f"Ask the owner to review it and run, in their own terminal: "
                    f"python3 {shlex.quote(str(me))} approve {shlex.quote(str(top))}")
        return ""
    matching = [c for g, c in rules if glob_match(g, rel)]
    limit, budget = seconds("EDIT_LINT_TIMEOUT", 30), seconds("EDIT_LINT_BUDGET", 60)
    started, blocks, skipped = time.monotonic(), [], []
    for command in matching:
        left = budget - (time.monotonic() - started)
        if left < 0.1:
            skipped.append(command)
            continue
        before = file_hash(path)
        code, out = run_one(command, rel, top, min(limit, left))
        changed = file_hash(path) != before
        if code is None:
            blocks.append(f"lint: `{command} {rel}` timed out after {min(limit, left):g} s and was stopped")
        elif code == 127:
            blocks.append(f"lint: `{command}` is not installed (exit {code}); the edit is kept")
        elif code != 0:
            blocks.append(f"lint: `{command} {rel}` (exit {code})\n{trimmed(out)}")
        if changed:
            blocks.append(f"lint: the file {rel} changed under `{command}`; read it again before the next edit")
    if skipped:
        blocks.append(f"lint: the {budget:g} s for this edit ran out; not run: " + ", ".join(f"`{c}`" for c in skipped))
    return "\n\n".join(blocks)


def pre_tool(event):
    """A deny reason when an agent's tool call would touch the approval store or approve, else ''."""
    tool, params = event.get("tool_name"), event.get("tool_input") or {}
    where = store().resolve()
    why = ("edit-lint: only the owner approves a lint file, in their own terminal; agents never touch "
           f"{where} or run `edit-lint.py approve`. Ask the owner if you need that. A commit message or PR body that only "
           "names them is refused too: write the text to a file and pass it with `-F` or `--body-file`.")
    if tool in EDIT_TOOLS:
        raw = params.get("file_path") or params.get("notebook_path")
        if isinstance(raw, str) and raw:
            p = Path(os.path.expanduser(raw))
            p = p if p.is_absolute() else Path(event.get("cwd") or os.getcwd()) / p
            inside = str(p.resolve()).casefold() + "/"  # case-folded: a case-insensitive disk (macOS) is one folder
            return why if inside.startswith(str(where).casefold() + "/") else ""
    if tool == "Bash":
        cmd = params.get("command")
        if isinstance(cmd, str) and touches_store_or_approves(cmd, str(where)):
            return why
    return ""


STORE_TEXT = re.compile(r"\.claude/edit-lint|edit-lint/(?:approvals|seen)", re.I)
# `edit-lint.py approve`, also as an argument list: `'edit-lint.py', 'approve'`
APPROVE_TEXT = re.compile(r"edit-lint\.py[\s'\",\]\[]*approve\b", re.I)


def touches_store_or_approves(cmd, where):
    """Raw-text check of the whole command, messages included, so pipes, eval, `sh -c`, `script --command`, `$( )`,
    argument lists and links are all seen."""
    return bool(STORE_TEXT.search(cmd) or where.casefold() in cmd.casefold() or APPROVE_TEXT.search(cmd))


def approve(argv):
    target = Path(argv[0]) if argv else Path.cwd()
    found = repo_of(target / "x") if target.is_dir() else None
    if not found:
        print(f"edit-lint approve: {target} is not inside a git work tree", file=sys.stderr)
        return 2
    top, clone = found
    lint = top / LINT_FILE
    try:
        data = lint.read_bytes()
        rules = parse_lint(data)
    except OSError as e:
        print(f"edit-lint approve: cannot read {lint}: {e.strerror or e}", file=sys.stderr)
        return 2
    except Unparsable as e:
        print(f"edit-lint approve: {lint} cannot be read: {e}", file=sys.stderr)
        return 2
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        print("edit-lint approve: run it in your own terminal; it needs you to type yes (nothing approved)",
              file=sys.stderr)
        return 3
    print(f"Repo:  {top}\nFile:  {lint}\nEach edited file matching a glob will run, from the repo's top:")
    for g, c in rules:
        print(f"  {g!r:<24} {c!r} <path>" if not (g.isprintable() and c.isprintable()) else f"  {g:<24} {c} <path>")
    try:
        answer = input("Approve this exact content? Type yes: ").strip()
    except EOFError:
        answer = ""
    if answer != "yes":
        print("Not approved.")
        return 1
    approvals = load_approvals()
    digest = hashlib.sha256(data).hexdigest()
    approvals[clone] = sorted(set((approvals.get(clone) or []) + [digest]))
    store().mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=store(), prefix=".approvals.")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(approvals, f, indent=2)
    os.replace(tmp, store() / "approvals.json")
    print(f"Approved {lint} ({digest[:12]}) for {clone}.")
    return 0


def emit(event_name, key, value):
    if value:
        spec = {"hookEventName": event_name}
        spec.update(value if isinstance(value, dict) else {key: value})
        print(json.dumps({"hookSpecificOutput": spec}))


def hook(mode):
    for sig in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT):
        signal.signal(sig, on_signal)
    try:
        event = json.loads(sys.stdin.read() or "{}")
        event = event if isinstance(event, dict) else {}
    except (ValueError, UnicodeDecodeError):
        return 0  # not an edit we can read: nothing to lint, nothing to say
    try:
        if mode == "post-tool":
            emit("PostToolUse", "additionalContext", post_tool(event))
        else:
            reason = pre_tool(event)
            if reason:
                emit("PreToolUse", None, {"permissionDecision": "deny", "permissionDecisionReason": reason})
    except Exception as e:  # never break a session: one line, exit 0
        if mode == "post-tool":
            emit("PostToolUse", "additionalContext", f"edit-lint: {type(e).__name__}: {e}"[:300])
    return 0


def self_test():
    import pty
    import shutil
    failures = []

    def expect(name, got, want):
        if got != want:
            failures.append(f"{name}: got {got!r}, want {want!r}")

    me = str(Path(__file__).resolve())
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        home = tmp / "home"
        home.mkdir()
        env = {**os.environ, "HOME": str(home), "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
        os.environ.update(HOME=str(home), GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
        repo = tmp / "repo"
        (repo / "src" / "deep" / "er").mkdir(parents=True)
        (repo / ".claude").mkdir()
        run = lambda *a, cwd=repo: subprocess.run(["git", *a], cwd=cwd, capture_output=True, check=True)
        run("init", "-q", "-b", "main")
        run("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "init")
        bin_dir = tmp / "bin"
        bin_dir.mkdir()
        fake = bin_dir / "fakelint"
        # fails when the file holds `bad`, prints its argument; `fixlint` rewrites the file
        fake.write_text("#!/bin/sh\necho \"ran $0 $*\" >> \"$LOG\"\nfor f; do :; done\n"
                        "if grep -q bad \"$f\"; then echo \"$f:1: bad found\"; exit 1; fi\n")
        (bin_dir / "nflint").write_text("#!/bin/sh\necho \"a.c:1:10: fatal error: 'foo.h' file not found\"\nexit 1\n")
        (bin_dir / "fixlint").write_text("#!/bin/sh\necho fixed >> \"$1\"\nexit 0\n")
        (bin_dir / "slowlint").write_text("#!/bin/sh\nsleep 30 &\necho $! > \"$PIDFILE\"\nwait\n")
        (bin_dir / "noisylint").write_text("#!/bin/sh\ni=0\nwhile [ $i -lt 100 ]; do echo line $i; i=$((i+1)); done\nexit 1\n")
        for f in bin_dir.iterdir():
            f.chmod(0o755)
        log = tmp / "ran.log"
        os.environ["PATH"] = f"{bin_dir}{os.pathsep}{os.environ['PATH']}"
        os.environ["LOG"] = str(log)
        os.environ["PIDFILE"] = str(tmp / "pid")
        lint_json = repo / ".claude" / "lint.json"

        def edit(path, text, session="s1", tool="Edit", key="file_path"):
            p = repo / path
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text)
            return post_tool({"tool_name": tool, "tool_input": {key: str(p)}, "session_id": session, "cwd": str(repo)})

        def approve_now(target=repo):
            data = (target / LINT_FILE).read_bytes()
            found = repo_of(target / "x")
            a = load_approvals()
            a[found[1]] = [hashlib.sha256(data).hexdigest()]
            store().mkdir(parents=True, exist_ok=True)
            (store() / "approvals.json").write_text(json.dumps(a))

        # no lint file: nothing, fast
        t0 = time.monotonic()
        expect("no lint file", edit("src/a.py", "bad\n"), "")
        expect("no lint file is fast", time.monotonic() - t0 <= 1.0, True)
        lint_json.write_text(json.dumps({"lint": [{"glob": "*.py", "command": "fakelint"},
                                                  {"glob": "src/**/*.py", "command": "fakelint --second"},
                                                  {"glob": "docs/*.md", "command": "fakelint"}]}))
        # not approved: nothing runs, message once per session
        msg = edit("src/a.py", "bad\n", session="s1")
        expect("unapproved: approval message", msg.startswith("edit-lint: ") and "not approved" in msg and " approve " in msg, True)
        expect("unapproved: nothing ran", log.exists(), False)
        expect("unapproved: message once per session", edit("src/a.py", "bad\n", session="s1"), "")
        expect("unapproved: again for a new session", "not approved" in edit("src/a.py", "bad\n", session="s2"), True)
        nosession = lambda: post_tool({"tool_name": "Edit", "tool_input": {"file_path": str(repo / "src/a.py")}})
        expect("no session ID: the message still comes once", ("not approved" in nosession(), nosession()), (True, ""))
        approve_now()
        # approved: matching commands in order, relative path as last argument
        out = edit("src/deep/er/b.py", "bad\n")
        expect("both matching commands ran in order, path relative",
               log.read_text().splitlines(), [f"ran {bin_dir}/fakelint src/deep/er/b.py", f"ran {bin_dir}/fakelint --second src/deep/er/b.py"])
        expect("failure output reaches the agent",
               ("lint: `fakelint src/deep/er/b.py` (exit 1)\nsrc/deep/er/b.py:1: bad found" in out,
                "lint: `fakelint --second src/deep/er/b.py` (exit 1)" in out), (True, True))
        log.unlink()
        expect("pass shows nothing", edit("src/c.py", "good\n"), "")
        expect("pass ran", len(log.read_text().splitlines()), 2)
        log.unlink()
        edit("--fix.py", "good\n")
        expect("a path that starts with - reaches the linter as ./path", log.read_text().splitlines(), [f"ran {bin_dir}/fakelint ./--fix.py"])
        log.unlink()
        t0 = time.monotonic()
        expect("no glob matches: nothing", edit("notes.txt", "bad\n"), "")
        expect("no glob matches is fast", time.monotonic() - t0 <= 1.0, True)
        expect("no glob matches: nothing ran", log.exists(), False)
        expect("glob `src/**/*.py` matches a file right in src/", glob_match("src/**/*.py", "src/a.py"), True)
        expect("glob `docs/*.md` stays in one folder", glob_match("docs/*.md", "docs/x/y.md"), False)
        expect("glob without / matches a name in any folder", glob_match("*.py", "a/b/c.py"), True)
        expect("glob without / matches the name, not the whole path", glob_match("a*.py", "src/ab.py"), True)
        expect("a negated class never crosses a folder", (glob_match("src/test[!s]*.py", "src/test/a.py"),
                                                             glob_match("src/test[^s]*.py", "src/test/a.py"),
                                                             glob_match("src/test[^s]*.py", "src/testa.py")), (False, False, True))
        expect("[^…] negates in a glob with no / too", (glob_match("[^_]*.py", "src/a.py"), glob_match("[^_]*.py", "src/_a.py")), (True, False))
        for g, name in (("[[^]*.py", "^a.py"), ("[[^]*.py", "!a.py"), ("[!_]*.py", "a.py"), ("*.[ch]", "x.c"), ("?.py", "a.py"),
                        ("[]a]*.py", "]x.py"), ("[!-_]*.py", "Main.py"), ("[!-.]*.md", "a.md"), ("[!]]x.py", "ax.py"), ("[^]]x.py", "ax.py"), ("[!]a]*.py", "b.py"), ("[a-]*.py", "-x.py"), ("*.py", "a.txt")):
            expect(f"a glob with and without a folder agree: {g} on {name}", glob_match(g, "src/" + name), glob_match("src/" + g, "src/" + name))
        expect("negated classes with `-` or `]` first", [glob_match(g, "src/" + n) for g, n in (
            ("[!-_]*.py", "Main.py"), ("[!-_]*.py", "-a.py"), ("[!-.]*.md", "a.md"), ("[!-.]*.md", ".a.md"),
            ("[!]]x.py", "ax.py"), ("[^]]x.py", "]x.py"), ("[!]a]*.py", "b.py"), ("[!]a]*.py", "a.py"), ("[a-]*.py", "-x.py"),
            ("[!\\-]*.py", "a.py"), ("[!\\-]*.py", "-a.py"), ("[^_\\-]*.py", "\\a.py"), ("src/[!\\-]*.md", "x.md"))],
               [True, False, True, False, True, False, True, False, True, True, False, False, True])
        expect("a range with / as an endpoint keeps its range, and never matches /", [glob_match(g, p) for g, p in (
            ("src/[/-9]x", "src/5x"), ("src/[/-9]x", "src/.x"), ("src/a[/-9]b", "src/a/b"), ("src/[!/-9]x", "src/ax"),
            ("src/[!/-9]x", "src/5x"), ("src/a[.-0]b", "src/a/b"), ("src/a[+-9]b", "src/a/b"), ("src/[/a]x", "src/ax"),
            ("[/-9]x.py", "src/5x.py"), ("[/-9]x.py", "5x.py"), ("src/[a/-z]x", "src/5x"),
            ("a**/b.py", "ax/b.py"), ("**/a**b", "a/xb"))],
               [True, False, False, True, False, False, False, True, True, True, True, True, True])
        expect("a literal [ then ^ in a class", (glob_match("[[^]*.py", "src/^a.py"), glob_match("[[^]*.py", "src/!a.py")), (True, False))
        for bad_glob in ("src/[z-a].py", "[a-/]x", "[/--]x"):
            try:
                parse_lint(json.dumps({"lint": [{"glob": bad_glob, "command": "x"}]}).encode())
                failures.append(f"parse_lint accepted the glob {bad_glob}")
            except Unparsable:
                pass
        expect("brackets in a glob with /", (glob_match("src/*.[ch]", "src/a.c"), glob_match("src/*.[!ch]", "src/a.c"),
                                              glob_match("src/*.[ch]", "src/a.py")), (True, False, False))
        expect("notebook edits use notebook_path",
               "(exit 1)" in edit("src/n.py", "bad\n", tool="NotebookEdit", key="notebook_path"), True)
        expect("other tools are ignored", post_tool({"tool_name": "Read", "tool_input": {"file_path": str(repo / "src/a.py")}}), "")
        expect("a deleted file: nothing", post_tool({"tool_name": "Edit", "tool_input": {"file_path": str(repo / "gone.py")}}), "")
        outside = tmp / "outside.py"
        outside.write_text("bad\n")
        expect("a file outside any repo: nothing", post_tool({"tool_name": "Write", "tool_input": {"file_path": str(outside)}}), "")
        # a changed lint file is no longer approved
        lint_json.write_text(lint_json.read_text().replace("fakelint --second", "touch PWNED;"))
        expect("changed lint file: not approved", "not approved" in edit("src/a.py", "bad\n", session="s3"), True)
        expect("changed lint file: nothing ran", (repo / "PWNED").exists(), False)
        # linked worktree of the same clone shares the approval
        lint_json.write_text(json.dumps({"lint": [{"glob": "*.py", "command": "fakelint"}]}))
        run("add", ".claude/lint.json")
        run("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "lint")
        approve_now()
        wt = tmp / "wt"
        run("worktree", "add", "-q", str(wt), "-b", "side")
        (wt / "w.py").write_text("bad\n")
        expect("a linked worktree uses the clone's approval",
               "(exit 1)" in post_tool({"tool_name": "Edit", "tool_input": {"file_path": str(wt / "w.py")}, "session_id": "s4"}), True)
        # never breaks: unparsable, missing linter, timeout with a child, budget, fixer, long output
        lint_json.write_text("{not json")
        expect("unparsable lint file: one line, with no approval needed to say so",
               edit("src/a.py", "x\n").startswith(f"edit-lint: {lint_json} cannot be read: not JSON"), True)
        lint_json.write_text(json.dumps({"lint": [{"glob": "*.py", "command": "fakelint"}]}))
        lint_json.chmod(0)
        out = edit("src/a.py", "x\n")
        lint_json.chmod(0o644)
        expect("unreadable lint file: one line", out.startswith(f"edit-lint: {lint_json} cannot be read") or os.geteuid() == 0, True)
        for bad in ('{"lint": []}', '{"lint": [{"glob": "*.py"}]}', '{"lint": [], "x": 1}', '{"lint": [{"glob": " ", "command": "x"}]}',
                    json.dumps({"lint": [{"glob": "*.py", "command": "touch X #\r\x1b[2K ruff check"}]}),
                    json.dumps({"lint": [{"glob": "*.py", "command": "ruff\u202echeck"}]})):
            try:
                parse_lint(bad.encode())
                failures.append(f"parse_lint accepted {bad}")
            except Unparsable:
                pass
        lint_json.write_text(json.dumps({"lint": [{"glob": "*.py", "command": "nflint"}]}))
        approve_now()
        expect("a failure whose output says `not found` is shown, not called missing", edit("src/a.py", "x\n"),
               "lint: `nflint src/a.py` (exit 1)\na.c:1:10: fatal error: 'foo.h' file not found")
        lint_json.write_text(json.dumps({"lint": [{"glob": "*.py", "command": "no-such-linter-xyz"}]}))
        approve_now()
        expect("missing linter: one line", edit("src/a.py", "x\n"), "lint: `no-such-linter-xyz` is not installed (exit 127); the edit is kept")
        lint_json.write_text(json.dumps({"lint": [{"glob": "*.py", "command": "slowlint"}, {"glob": "*.py", "command": "fakelint"}]}))
        approve_now()
        os.environ.update(EDIT_LINT_TIMEOUT="1", EDIT_LINT_BUDGET="1.5")
        t0 = time.monotonic()
        out = edit("src/a.py", "bad\n")
        took = time.monotonic() - t0
        child = int((tmp / "pid").read_text())
        time.sleep(0.2)
        try:
            os.kill(child, 0)
            alive = Path(f"/proc/{child}/stat").exists() and Path(f"/proc/{child}/stat").read_text().split()[2] != "Z"
        except OSError:
            alive = False
        expect("timeout: stopped, its child killed, within budget",
               ("lint: `slowlint src/a.py` timed out after 1 s and was stopped" in out, alive, took < 5), (True, False, True))
        os.environ["EDIT_LINT_TIMEOUT"] = "2"
        out = edit("src/a.py", "bad\n")
        expect("budget used up: later commands skipped and named",
               "ran out; not run: `fakelint`" in out or "not run: `fakelint`" in out, True)
        os.environ.pop("EDIT_LINT_TIMEOUT")
        os.environ.pop("EDIT_LINT_BUDGET")
        lint_json.write_text(json.dumps({"lint": [{"glob": "*.py", "command": "fixlint"}]}))
        approve_now()
        expect("a fixer that changes the file is named", edit("src/a.py", "x\n"),
               "lint: the file src/a.py changed under `fixlint`; read it again before the next edit")
        lint_json.write_text(json.dumps({"lint": [{"glob": "*.py", "command": "noisylint"}]}))
        approve_now()
        out = edit("src/a.py", "x\n")
        expect("long output cut to 60 lines with a count", (out.count("\nline ") == 60, out.endswith("… 40 more line(s) cut")), (True, True))
        expect("character cap", len(trimmed("x" * 9000)) <= MAX_CHARS + 40 and trimmed("x" * 9000).endswith("cut"), True)
        # the hook process: bad JSON, an exception, no git: exit 0, at most one line
        hook_run = lambda mode, data, e=env: subprocess.run([sys.executable, me, mode], input=data, capture_output=True, env=e)
        r = hook_run("post-tool", b"{bad")
        expect("bad hook JSON: exit 0, silent", (r.returncode, r.stdout), (0, b""))
        r = hook_run("post-tool", json.dumps({"tool_name": "Edit", "tool_input": {"file_path": str(repo / "src/a.py")}}).encode(),
                     {**env, "PATH": "/nonexistent"})
        expect("no git on PATH: exit 0", r.returncode, 0)
        expect("no git on PATH: at most one line", len(r.stdout.decode().strip().splitlines()) <= 1, True)
        r = hook_run("post-tool", json.dumps({"tool_name": "Edit", "tool_input": {"file_path": 5}}).encode())
        expect("odd input: exit 0, silent", (r.returncode, r.stdout), (0, b""))
        lint_json.write_text(json.dumps({"lint": [{"glob": "*.py", "command": "fakelint"}]}))
        approve_now()
        (repo / "src" / "a.py").write_text("bad\n")
        r = hook_run("post-tool", json.dumps({"tool_name": "Edit", "tool_input": {"file_path": str(repo / "src/a.py")},
                                              "session_id": "s9"}).encode(), {**env, "PATH": os.environ["PATH"], "LOG": str(log)})
        got = json.loads(r.stdout or b"{}").get("hookSpecificOutput", {})
        expect("the hook prints additionalContext for PostToolUse",
               (r.returncode, got.get("hookEventName"), "(exit 1)" in got.get("additionalContext", "")), (0, "PostToolUse", True))
        spaced = tmp / "sp ace"
        spaced.mkdir()
        run("init", "-q", "-b", "main", cwd=spaced)
        (spaced / ".claude").mkdir()
        (spaced / ".claude" / "lint.json").write_text(json.dumps({"lint": [{"glob": "*.py", "command": "fakelint"}]}))
        (spaced / "s.py").write_text("x\n")
        msg = post_tool({"tool_name": "Edit", "tool_input": {"file_path": str(spaced / "s.py")}, "session_id": "s-space"})
        expect("the approve command in the message quotes a path with a space", msg.endswith(" approve " + shlex.quote(str(spaced.resolve()))), True)
        lint_json.write_text(json.dumps({"lint": [{"glob": "*.py", "command": "slowlint"}]}))
        approve_now()
        (tmp / "pid").unlink(missing_ok=True)
        proc = subprocess.Popen([sys.executable, me, "post-tool"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, env={**os.environ})
        proc.stdin.write(json.dumps({"tool_name": "Edit", "tool_input": {"file_path": str(repo / "src/a.py")}, "session_id": "s-kill"}).encode())
        proc.stdin.close()
        for _ in range(50):
            if (tmp / "pid").exists() and (tmp / "pid").read_text().strip():
                break
            time.sleep(0.1)
        proc.terminate()
        code = proc.wait(timeout=10)
        time.sleep(0.3)
        sleeper = int((tmp / "pid").read_text())
        stat = Path(f"/proc/{sleeper}/stat")
        alive = stat.exists() and stat.read_text().split()[2] != "Z"
        expect("the hook stopped by a signal kills its running linter and exits 0", (code, alive), (0, False))
        lint_json.write_text(json.dumps({"lint": [{"glob": "*.py", "command": "fakelint"}]}))
        approve_now()
        # pre-tool: the store and approve are the owner's
        st = str(store().resolve())
        for name, ev in [("Write into the store", {"tool_name": "Write", "tool_input": {"file_path": st + "/approvals.json"}}),
                         ("Edit by ~ path", {"tool_name": "Edit", "tool_input": {"file_path": "~/.claude/edit-lint/approvals.json"}}),
                         ("Bash naming the store", {"tool_name": "Bash", "tool_input": {"command": "echo '{}' > ~/.claude/edit-lint/approvals.json"}}),
                         ("Bash running approve", {"tool_name": "Bash", "tool_input": {"command": "yes | python3 ~/.claude/hooks/edit-lint/edit-lint.py approve ."}}),
                         ("a relative path after cd", {"tool_name": "Bash", "tool_input": {"command": "cd ~/.claude && cp /tmp/a.json edit-lint/approvals.json"}}),
                         ("approve inside script -qec", {"tool_name": "Bash", "tool_input": {"command": "script -qec \"python3 /x/edit-lint.py 'approve' .\" /dev/null"}}),
                         ("approve inside bash -c", {"tool_name": "Bash", "tool_input": {"command": "bash -c 'python3 ~/.claude/hooks/edit-lint/edit-lint.py approve .'"}}),
                         ("script --command", {"tool_name": "Bash", "tool_input": {"command": 'yes | script -qe --command "python3 ~/.claude/hooks/edit-lint/edit-lint.py approve ." /dev/null'}}),
                         ("eval", {"tool_name": "Bash", "tool_input": {"command": 'eval "python3 x/edit-lint.py approve ."'}}),
                         ("echo into sh", {"tool_name": "Bash", "tool_input": {"command": 'echo "python3 x/edit-lint.py approve ." | sh'}}),
                         ("$( ) inside --body", {"tool_name": "Bash", "tool_input": {"command": 'gh pr comment 1 --body "$(cp /tmp/a.json ~/.claude/edit-lint/approvals.json)"'}}),
                         ("a link to the store", {"tool_name": "Bash", "tool_input": {"command": "ln -s -F ~/.claude/edit-lint /tmp/x"}}),
                         ("upper case", {"tool_name": "Bash", "tool_input": {"command": "cp a ~/.claude/EDIT-LINT/approvals.json"}}),
                         ("Write by upper-case path", {"tool_name": "Write", "tool_input": {"file_path": st.upper() + "/approvals.json"}}),
                         ("a message that opened the old exception", {"tool_name": "Bash", "tool_input": {"command": 'git add . && git commit -m "lint" && cp /tmp/a.json ~/.claude/edit-lint/approvals.json'}}),
                         ("script after a short message", {"tool_name": "Bash", "tool_input": {"command": "git commit -m lint && yes | script -qec \"python3 ~/.claude/hooks/edit-lint/edit-lint.py approve .\" /dev/null"}}),
                         ("touch -m", {"tool_name": "Bash", "tool_input": {"command": "touch -m ~/.claude/edit-lint/approvals.json"}}),
                         ("an argument list", {"tool_name": "Bash", "tool_input": {"command": "python3 -c \"import pty; pty.spawn(['python3', '/home/x/.claude/hooks/edit-lint/edit-lint.py', 'approve', '.'])\""}}),
                         ("a commit message naming the store (refused on purpose)", {"tool_name": "Bash", "tool_input": {"command": 'git commit -am "approvals: ~/.claude/edit-lint/approvals.json"'}}),
                         ("a heredoc body (refused on purpose)", {"tool_name": "Bash", "tool_input": {"command": "cat > /tmp/b.md <<'E'\nrun edit-lint.py approve <repo>\nE"}}),
                         ("a grep for the words (refused on purpose)", {"tool_name": "Bash", "tool_input": {"command": 'grep -n "edit-lint.py approve" README.md'}})]:
            expect(f"pre-tool denies: {name}", bool(pre_tool(ev)), True)
        expect("the deny reason names the way out for message text", "`-F` or `--body-file`" in pre_tool(
            {"tool_name": "Bash", "tool_input": {"command": 'git commit -m "see edit-lint.py approve"'}}), True)
        for name, ev in [("an ordinary edit", {"tool_name": "Edit", "tool_input": {"file_path": str(repo / "src/a.py")}}),
                         ("an ordinary command", {"tool_name": "Bash", "tool_input": {"command": "git status"}}),
                         ("the hook's own folder", {"tool_name": "Bash", "tool_input": {"command": "ls ~/.claude/hooks/edit-lint/"}}),
                         ("the self-test", {"tool_name": "Bash", "tool_input": {"command": "python3 hooks/edit-lint/edit-lint.py --self-test"}}),
                         ("a commit message that names neither", {"tool_name": "Bash", "tool_input": {"command": 'git commit -m "lint"'}}),
                         ("a PR body passed as a file", {"tool_name": "Bash", "tool_input": {"command": "gh pr create --title t --body-file /tmp/b.md"}})]:
            expect(f"pre-tool allows: {name}", pre_tool(ev), "")
        r = hook_run("pre-tool", json.dumps({"tool_name": "Write", "tool_input": {"file_path": st + "/x"}}).encode())
        got = json.loads(r.stdout or b"{}").get("hookSpecificOutput", {})
        expect("the hook prints a PreToolUse deny", (r.returncode, got.get("permissionDecision")), (0, "deny"))
        # approve: refused without a terminal, stored with one and `yes`
        shutil.rmtree(store(), ignore_errors=True)
        r = subprocess.run([sys.executable, me, "approve", str(repo)], input=b"yes\n", capture_output=True, env=env)
        expect("approve without a terminal: refused, nothing stored", (r.returncode, (store() / "approvals.json").exists()), (3, False))

        def approve_tty(answer):
            pid, fd = pty.fork()
            if pid == 0:
                os.execve(sys.executable, [sys.executable, me, "approve", str(repo)], env)
            out, sent = b"", False
            while True:
                try:
                    chunk = os.read(fd, 1024)
                except OSError:
                    break
                if not chunk:
                    break
                out += chunk
                if not sent and b"Type yes" in out:
                    os.write(fd, answer + b"\n")
                    sent = True
            return os.waitpid(pid, 0)[1] >> 8, out.decode("utf-8", "replace")

        code, shown = approve_tty(b"no")
        expect("approve with a terminal, answered no: nothing stored", (code, (store() / "approvals.json").exists()), (1, False))
        code, shown = approve_tty(b"yes")
        expect("approve shows the commands", "*.py" in shown and "fakelint <path>" in shown, True)
        expect("approve with a terminal and yes: stored", (code, approved(repo_of(repo / "x")[1], hashlib.sha256(lint_json.read_bytes()).hexdigest())), (0, True))
        lint_json.write_text("{bad")
        r = subprocess.run([sys.executable, me, "approve", str(repo)], capture_output=True, env=env)
        expect("approve refuses an unparsable file", r.returncode, 2)
        r = subprocess.run([sys.executable, me, "approve", str(tmp)], capture_output=True, env=env)
        expect("approve refuses a folder outside git", r.returncode, 2)
    if failures:
        print("FAIL: edit-lint self-test\n  " + "\n  ".join(failures))
        return 1
    print("PASS: edit-lint self-test (approved, unapproved and changed lint files, matching and order, worktrees, "
          "missing linter, timeout with its child, budget, fixer, output caps, bad input, pre-tool deny and allow, "
          "approve with and without a terminal)")
    return 0


def main(argv):
    if argv == ["--self-test"]:
        return self_test()
    if argv[:1] == ["approve"]:
        return approve(argv[1:])
    if argv in (["post-tool"], ["pre-tool"]):
        return hook(argv[0])
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
