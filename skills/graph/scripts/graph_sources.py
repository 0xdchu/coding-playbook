#!/usr/bin/env python3
"""Read-only, contained reading of the `path:line` sources a diagram cites.

A cited path must stay inside --repo-root (no absolute path, no `..`, no symlink that leaves the root), must not be a
secret-shaped file (refused before it is opened), must be a regular text file, and its line range must exist. A verified
source gets a snippet of at most SNIPPET_LINES lines. Nothing is ever written.
"""
import fnmatch
import hashlib
import os
import re

SNIPPET_LINES = 30
LINE_CHARS = 400          # a longer line is cut in the snippet
MAX_BYTES = 2 * 1024 * 1024
# File names refused anywhere in a path, and folders refused as any path part. Add-only.
SECRET_NAMES = (".env", ".env.*", ".env*", "*.env", "*.pem", "*.key", "*.p12", "*.pfx", "*.keystore", "*.jks", "id_rsa*",
                "id_ed25519*", "id_ecdsa*", "id_dsa*", ".npmrc", ".pypirc", ".netrc", ".git-credentials",
                "credentials", "credentials.json", "*.kdbx")
SECRET_DIRS = ("secrets", ".ssh", ".aws", ".gnupg", ".git")
# Lines hidden inside a cited snippet, so a key kept in an ordinary source file is never rendered (owner decision
# 2026-11-19: hide, do not refuse, so the scan can be strict). The citation stays and is still verified. Add-only.
HIDDEN = "[line hidden: may hold a secret]"
# 1. Known token shapes, wherever they appear.
SECRET_SHAPES = {name: re.compile(p) for name, p in (
    ("github token", r"gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}"),
    ("gitlab token", r"glpat-[A-Za-z0-9_-]{20,}"),
    ("npm token", r"\bnpm_[A-Za-z0-9]{30,}"),
    ("openai-style key", r"sk-[A-Za-z0-9_-]{20,}"),
    ("stripe-style key", r"\b(?:[sr]k|whsec)_(?:live_|test_)?[A-Za-z0-9]{16,}"),
    ("aws key id", r"\bA(?:KIA|SIA)[0-9A-Z]{16}\b"),
    ("google api key", r"AIza[0-9A-Za-z_-]{30,}"),
    ("slack token", r"xox[abeprs]-[A-Za-z0-9-]{10,}"),
    ("private key header", r"-----BEGIN [A-Z ]*PRIVATE KEY"),
    ("json web token", r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}"),
    ("key body line", r"^\s*[A-Za-z0-9+/]{40,}={0,2}\s*$"),
    ("long opaque literal", r"[\"'`][A-Za-z0-9+/_=-]{32,}[\"'`]"),
    ("url with a password", r"://[^/\s:@\"']*:[^/\s@\"']+@"),
    ("bearer or basic credential", r"(?i)\b(?:bearer|basic)\s+[A-Za-z0-9._~+/=-]{12,}"),
    ("sendgrid key", r"\bSG\.[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{16,}"),
    ("slack webhook", r"hooks\.slack\.com/services/[A-Za-z0-9/]+"),
    ("user and password option", r"(?:^|\s)-u\s*[^\s:]+:\S+"),
)}
# 2. A line that names a secret (any of these, any case, anywhere: `DB_PASS`, `client_secret`, `<password>`) and
#    holds anything that could be a value: a quote, or `=`, `:`, `=>` or `>` followed by more text. Strict on
#    purpose: hiding a harmless line (`self.password = password`) costs nothing but that line in the snippet.
SECRET_WORDS = ("pass", "pwd", "pw", "key", "otp", "secret", "token", "apikey", "api_key", "api-key", "accesskey", "access_key",
                "private_key", "privatekey", "credential", "auth", "bearer", "salt", "signing", "session_key", "dsn",
                "database_url", "conn_str", "connection_string", "cookie")
_VALUE = re.compile(r"[\"'`]|(?:=>|:=|[:=>])\s*\S")
# a secret word, the rest of its name, then a space and more text: `requirepass x`, `--password x`, `ENV API_TOKEN x`
_WORD = re.compile(r"(?i)" + "|".join(re.escape(w) for w in SECRET_WORDS))
_SPACED_AFTER = re.compile(r"[A-Za-z0-9_.-]{0,64}[ \t]+\S")   # bounded, so the scan stays linear
# 3. A line continuing an assignment to a secret name opened on the line above (`password = \`, `KEY = (`,
#    `"password":`), also when that line is just before the cited range.
SECRET_LOOKBACK = 20   # lines read above a cited range to know whether it starts inside a hidden continuation
_OPENS = re.compile(r"(?:=>|:=|[:=(\[{,\\|+]|>-?|\|-|\"\"\"|\'\'\')\s*$")


def _names_secret(text):
    low = text.lower()
    return any(w in low for w in SECRET_WORDS)


def _spaced(text):
    """A secret word, the rest of its name, then a space and more text."""
    return any(_SPACED_AFTER.match(text, m.end()) for m in _WORD.finditer(text))


def secret_line(text, above="", above_hidden=False):
    """Why one line of a cited file is hidden, or None. above is the line before it, above_hidden whether that line
    was hidden (so a list or string continued over several lines stays hidden). Linear in the line's length."""
    for name, pat in SECRET_SHAPES.items():
        if pat.search(text):
            return name
    if _names_secret(text) and (_VALUE.search(text) or _spaced(text)):
        return "a secret name next to a value"
    if above and (above_hidden or _names_secret(above)):
        indent = lambda s: len(s) - len(s.lstrip())
        if _OPENS.search(above) or (text.strip() and (indent(text) > indent(above) or text.lstrip()[:1] in "\"'`")):
            return "continues a secret assignment from the line above"
    return None


def secret_reason(rel):
    """Why rel is refused as secret-shaped, or None."""
    parts = rel.replace("\\", "/").split("/")
    for part in parts[:-1]:
        if part.lower() in SECRET_DIRS:
            return f"inside a secret folder '{part}'"
    name = parts[-1].lower()
    for pat in SECRET_NAMES:
        if fnmatch.fnmatchcase(name, pat):
            return f"secret-shaped file name (matches '{pat}')"
    return None


def resolve(root, rel):
    """(absolute real path, None) or (None, (rule, message))."""
    if not isinstance(rel, str) or not rel or "\x00" in rel:
        return None, ("source-bad-path", "empty or invalid path")
    norm = rel.replace("\\", "/")
    if norm.startswith("/") or (len(norm) > 1 and norm[1] == ":"):
        return None, ("source-outside-root", f"'{rel}' is absolute; cite a path relative to the repo root")
    if any(p == ".." for p in norm.split("/")):
        return None, ("source-outside-root", f"'{rel}' leaves the repo root with '..'")
    why = secret_reason(norm)
    if why:
        return None, ("source-secret", f"'{rel}' is refused: {why}")
    try:
        real_root = os.path.realpath(root)
        real = os.path.realpath(os.path.join(real_root, *[p for p in norm.split("/") if p not in ("", ".")]))
        inside = os.path.commonpath([real_root, real]) == real_root
        is_file = inside and os.path.isfile(real)
    except (OSError, ValueError) as e:     # e.g. Windows refuses to follow an untrusted link (WinError 448)
        return None, ("source-outside-root", f"'{rel}' cannot be resolved ({getattr(e, 'strerror', None) or e}); "
                                             "a path that cannot be resolved is not read")
    if not inside:
        return None, ("source-outside-root", f"'{rel}' resolves outside the repo root (a symlink leaves it)")
    why = secret_reason(os.path.relpath(real, real_root).replace(os.sep, "/"))
    if why:
        return None, ("source-secret", f"'{rel}' points at a refused file: {why}")
    if not is_file:
        return None, ("source-missing", f"'{rel}' is not a file in the repo root")
    return real, None


def read_lines(real):
    """The file's lines, or (None, message) when it is too large, not text or cannot be read."""
    try:
        if os.path.getsize(real) > MAX_BYTES:
            return None, f"larger than {MAX_BYTES} bytes"
        with open(real, "rb") as f:
            data = f.read(MAX_BYTES + 1)
    except OSError as e:                   # permission denied, a file that vanished, a link the system refuses
        return None, f"unreadable ({e.strerror or type(e).__name__})"
    if b"\x00" in data:
        return None, "a binary file"
    return data.decode("utf-8", errors="replace").splitlines(), None


MOVE_SPAN = 50   # a pinned range longer than this is not searched for elsewhere in the file when it changed
MOVE_CHARS = 16  # a range is searched for only when one of its shown lines has this many non-space characters


def _normal(lines):
    """Each line stripped, a line that may hold a secret replaced by HIDDEN (flags chained from line 1), so a pin is
    a hash of what a reader may see and never of a secret value."""
    out, flag = [], False
    for n, text in enumerate(lines):
        flag = bool(secret_line(text, lines[n - 1] if n else "", flag))
        out.append(HIDDEN if flag else text.strip())
    return out


def _hash(parts):
    return "sha256:" + hashlib.sha256("\n".join(parts).encode("utf-8")).hexdigest()[:16]


def locate(lines, src):
    """Where src's pinned lines are now: (state, line, pin of the cited lines as they are).
    state: 'unpinned', 'same', 'moved' (line = the one new start), 'ambiguous' (line = list of starts), 'unsure' (line =
    a hint, from unsure_hint, for a range too short or hidden to follow) or 'changed'."""
    norm = _normal(lines)
    last = src.end_line or src.line
    now = _hash(norm[src.line - 1:last])
    if src.pin is None:
        return "unpinned", src.line, now
    if src.pin == now:
        return "same", src.line, now
    span = last - src.line + 1
    if span > MOVE_SPAN:
        return "changed", src.line, now
    # A range of hidden or short lines (a secret, `return None`, `}`) has twins all over a codebase: finding its hash
    # once elsewhere does not mean it moved there, so only a range with a distinctive line is followed.
    distinctive = lambda w: any(x != HIDDEN and len("".join(x.split())) >= MOVE_CHARS for x in w)
    found = [s for s in range(1, len(norm) - span + 2) if _hash(norm[s - 1:s - 1 + span]) == src.pin]
    starts = [s for s in found if distinctive(norm[s - 1:s - 1 + span])]
    if len(starts) == 1:
        return "moved", starts[0], now
    if starts:
        return "ambiguous", starts, now
    if found:   # same hash elsewhere, but too short or hidden to say it moved there
        return "unsure", unsure_hint(found, src.line, all(x == HIDDEN for x in norm[found[0] - 1:found[0] - 1 + span])), now
    return "changed", src.line, now


def unsure_hint(found, line, hidden):
    """What a reader is told about a short or hidden pinned range that is no longer at its line: never every line of
    the file that happens to share its hash (a hidden line shares it with every other hidden line)."""
    if hidden:
        return "they were hidden as a possible secret, so where they went cannot be told"
    near = sorted(found, key=lambda s: (abs(s - line), s))[:3]
    more = f" ({len(found)} places in all)" if len(found) > len(near) else ""
    return f"the same short text is at line(s) {', '.join(map(str, sorted(near)))}{more}, too short to follow"


def verify(root, src):
    """Check one graph_ir.Source against root; fill src.snippet. Returns a list of diagnostics."""
    real, problem = resolve(root, src.path)
    if problem:
        return [{"severity": "error", "rule": problem[0], "path": src.at, "message": problem[1]}]
    lines, why = read_lines(real)
    if lines is None:
        return [{"severity": "error", "rule": "source-not-text", "path": src.at, "message": f"'{src.path}' is {why}"}]
    last = src.end_line or src.line
    if src.line > len(lines) or last > len(lines):
        return [{"severity": "error", "rule": "source-line-past-end", "path": src.at,
                 "message": f"'{src.path}' has {len(lines)} lines; cited {src.line}" + (f"-{last}" if last != src.line else "")}]
    shown, hidden = [], []
    end = min(last, src.line + SNIPPET_LINES - 1)
    flags = {}
    for n in range(max(1, src.line - SECRET_LOOKBACK), end + 1):   # a continuation can start above the range
        flags[n] = bool(secret_line(lines[n - 1], lines[n - 2] if n > 1 else "", flags.get(n - 1, False)))
    for n in range(src.line, end + 1):
        text = lines[n - 1]
        if flags[n]:
            hidden.append(n)
            text = HIDDEN
        shown.append(text if len(text) <= LINE_CHARS else text[:LINE_CHARS] + " …")
    src.snippet = "\n".join(shown)
    out = []
    if hidden:
        out.append({"severity": "info", "rule": "source-lines-hidden", "path": src.at,
                    "message": f"'{src.path}' line(s) {', '.join(map(str, hidden))} hidden in the snippet: they may hold a "
                               "secret"})
    if getattr(src, "pin", None) is not None:
        state, where, _ = locate(lines, src)
        cited = f"{src.line}" + (f"-{last}" if last != src.line else "")
        if state == "moved":
            out.append({"severity": "error", "rule": "source-moved", "path": src.at,
                        "message": f"'{src.path}' {cited} no longer holds the pinned lines; they are now at line {where} "
                                   "(graph.py repin moves the citation)"})
        elif state == "ambiguous":
            out.append({"severity": "error", "rule": "source-moved", "path": src.at,
                        "message": f"'{src.path}' {cited} no longer holds the pinned lines; they appear at lines "
                                   f"{', '.join(map(str, where))}: cite the right one by hand"})
        elif state == "unsure":
            src.changed = True
            out.append({"severity": "warning", "rule": "source-changed", "path": src.at,
                        "message": f"'{src.path}' {cited} no longer holds the pinned lines; {where}: find where the "
                                   "cited code is now and fix the line by hand, then graph.py repin"})
        elif state == "changed":
            src.changed = True
            out.append({"severity": "warning", "rule": "source-changed", "path": src.at,
                        "message": f"'{src.path}' {cited} changed since it was pinned; check the step still holds, then "
                                   "graph.py repin --accept-changed"})
    return out


# One line per shape (the reason it must give), lines that must be hidden, and lines that must be shown.
_SHAPE_CASES = {
    "github token": "t = 'ghp_" + "A" * 36 + "'",
    "gitlab token": "GL = glpat-" + "x" * 20,
    "npm token": "//registry/:_authToken npm_" + "a1" * 18,
    "openai-style key": "client = Client(sk-" + "a1" * 12 + ")",
    "stripe-style key": "hook = whsec_" + "4eC39HqLyjWDarjtT1zdp7dc",
    "aws key id": "aws_id = AKIA" + "IOSFODNN7EXAMPLE",
    "google api key": "maps = AIza" + "SyA" + "1" * 32,
    "slack token": "hook = xoxb-" + "1234567890-abcdefghij",
    "private key header": "-----BEGIN RSA PRIVATE" + " KEY-----",
    "json web token": "jwt = eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0",
    "key body line": "MIIEvQIBADANBgkqhkiG9w0BAQEFAASCBKcwggSjAgEAAoIBAQC7",
    "long opaque literal": "digest = '" + "0123456789abcdef" * 3 + "'",
    "url with a password": "CACHE = redis://:hunter2hunter2@cache",
    "bearer or basic credential": "curl -H Authorization: Bearer abcdefghijklmnop",
    "sendgrid key": "SG.abcdefghijklmnopq.rstuvwxyz0123456789",
    "slack webhook": "url = https://hooks.slack.com/services/T000/B000/XXXX",
    "user and password option": "curl -u admin:hunter2 https://x",
}
_HIDE = ['API_KEY = "ABCD1234EFGH5678"', 'TOTP_SECRET = "JBSWY3DPEHPK3PXP"', "POSTGRES_PASSWORD: rootpassword1",
         "JWT_SECRET: supersecretjwtkey2024", "SENDGRID_API_KEY: SG.abc.def", "ADMIN_PASSWORD: 12345678",
         "spring.datasource.password=Passw0rd.2024", 'SMTP_PASSWORD = """hunter2hunter2"""', "DB_PASS=hunter2",
         "<password>hunter2</password>", 'password = "my dog spot runs"', "TOKEN=abcdef123456", "password: changeme",
         'conn = connect(password="s3cr3tpass")', "self.password = password", 'token_type = "Bearer"',
         "auth_cookie => abc", "client_secret: x", 'ENCRYPTION_KEY = "abcd1234efgh5678"',
         "ALGOLIA_KEY: 0123456789abcdef0123456789abcdef", "--password hunter2hunter2", "pw = 'hunter2'",
         "curl -u admin:hunter2 https://x", "SG.abcdefghijklmnop.qrstuvwxyz012345"]
# One line per secret word, written out (not generated from SECRET_WORDS, so dropping a word fails the test).
_WORD_CASES = ["requirepass hunter", "DB_PWD=x", "pw = 'x'", "ENCRYPTION_KEY = 'x'", "otp_seed: x", "JWT_SECRET: x",
               "API_TOKEN abc", "apikey=x", "api_key=x", "api-key: x", "accesskey=x", "access_key=x",
               "private_key: x", "privatekey: x", "credentials: x", "auth: x", "bearer: x", "salt = 'x'",
               "signing: x", "session_key: x", "dsn: x", "database_url: x", "conn_str: x", "connection_string: x",
               "cookie: x"]
_SHOW = ["def handle(request):", "def check_password(user, raw):", "if not secret:", "    return render(request)",
         "order = Order.objects.create(user=user, total=total)", "db.session.add(ticket)", "x = 1", "}",
         "for item in items:", 'url = f"{base}/v1/checkout/sessions"']


def self_test(tmp):
    """Problems with the secret scan and the reader, using the folder tmp for scratch files."""
    import time
    from types import SimpleNamespace
    problems = []
    for want, line in _SHAPE_CASES.items():
        if secret_line(line) != want:
            problems.append(f"secret shape '{want}' not found in {line!r} (got {secret_line(line)!r})")
    problems += [f"secret line not hidden: {x!r}" for x in _HIDE if not secret_line(x)]
    problems += [f"ordinary line hidden: {x!r} ({secret_line(x)})" for x in _SHOW if secret_line(x)]
    for line in _WORD_CASES:
        if not secret_line(line):
            problems.append(f"secret-word line not hidden: {line!r}")
    start = time.monotonic()
    for long in ("a" * 50000, "token" + "a" * 50000, "token = " + "b" * 50000, "# " + "pass" * 25000):
        secret_line(long)
    if time.monotonic() - start > 2:
        problems.append("the secret scan is slow on a long line")
    root = tmp / "scan"
    root.mkdir()
    (root / "cont.py").write_text("x = 1\nPASSWORD = (\n    'my dog spot runs'\n)\nAPI_KEY = \\\n  'abcdefgh'\ny = 2\n")
    (root / "list.py").write_text("API_KEYS = [\n    'abcd1234efgh5678',\n    'abcd1234efgh5679',\n]\nx = 1\n")
    (root / "long-list.py").write_text("API_KEYS = [\n" + "".join(f"    'abcd1234efgh56{i:02d}',\n" for i in range(8)) + "]\n")
    (root / "block.yml").write_text("db:\n  password: |\n    hunter2hunter2\n  host: x\n")
    (root / "late-nul.txt").write_bytes(b"a\n" * 10000 + b"\x00\n")
    (root / "wide.py").write_text("x = " + "y + " * 2000 + "1\n")
    def check(rel, line, end=None):
        src = SimpleNamespace(path=rel, line=line, end_line=end, at="t", snippet=None)
        return [d["rule"] for d in verify(root, src)], src
    for line in (2, 3, 6):
        rules, src = check("cont.py", line)
        if rules != ["source-lines-hidden"] or src.snippet != HIDDEN or "spot" in src.snippet:
            problems.append(f"secret line {line} of a continued assignment is not hidden: {rules} {src.snippet!r}")
    rules, src = check("list.py", 3)
    if src.snippet != HIDDEN:
        problems.append(f"the third line of a secret list is not hidden: {src.snippet!r}")
    rules, src = check("long-list.py", 9)   # needs the look-back to reach the opening line 8 lines up
    if src.snippet != HIDDEN:
        problems.append(f"a secret list's ninth line is not hidden: {src.snippet!r}")
    rules, src = check("list.py", 5)
    if rules:
        problems.append("a line after a closed secret list is hidden")
    rules, src = check("block.yml", 3)
    if src.snippet != HIDDEN:
        problems.append(f"a YAML block value under a secret key is not hidden: {src.snippet!r}")
    rules, src = check("cont.py", 1, 7)
    want = ["x = 1", HIDDEN, HIDDEN, ")", HIDDEN, HIDDEN, "y = 2"]
    if src.snippet != "\n".join(want) or rules != ["source-lines-hidden"]:
        problems.append(f"a range is not hidden line by line: {src.snippet!r}")
    if check("late-nul.txt", 1)[0] != ["source-not-text"]:
        problems.append("a NUL byte past the first 8 KB is not treated as binary")
    rules, src = check("wide.py", 1)
    if rules or not src.snippet or len(src.snippet) > LINE_CHARS + 2:
        problems.append("a very long line is not cut in the snippet")
    # pins: a hash of what a reader may see, found again after a move, never of a secret value
    lines = ["a", "b", "API_KEY = 'abcd1234efgh5678'", "c = combine(first, second)", "d", "x = compute_total(order)",
             "x = compute_total(order)"]
    pin = lambda line, end=None: locate(lines, SimpleNamespace(line=line, end_line=end, pin=None))[2]
    p3, p45 = pin(3), pin(4, 5)
    if p3 != _hash([HIDDEN]):
        problems.append("the pin of a secret line is not the pin of the placeholder")
    swapped = lines[:2] + ["API_KEY = 'zzzz9999yyyy8888'"] + lines[3:]
    if locate(swapped, SimpleNamespace(line=3, end_line=None, pin=p3))[0] != "same":
        problems.append("a new secret value on a pinned line counts as a change")
    moved = ["new", "new2"] + lines
    if locate(moved, SimpleNamespace(line=4, end_line=5, pin=p45))[:2] != ("moved", 6):
        problems.append(f"a moved range is not found: {locate(moved, SimpleNamespace(line=4, end_line=5, pin=p45))}")
    if locate(lines, SimpleNamespace(line=1, end_line=None, pin=pin(6)))[:2] != ("ambiguous", [6, 7]):
        problems.append("a pinned line found twice is not ambiguous")
    if locate(["  a  "] + lines[1:], SimpleNamespace(line=1, end_line=None, pin=pin(1)))[0] != "same":
        problems.append("a re-indented line counts as a change")
    if locate(["q"] + lines[1:], SimpleNamespace(line=1, end_line=None, pin=pin(1)))[0] != "changed":
        problems.append("an edited line is not changed")
    # a deleted secret line with another hidden line left, and an edited short line with a twin: changed, never moved
    gone = ["a", "b", "c", "d", "db_password = read()"]
    if locate(gone, SimpleNamespace(line=3, end_line=None, pin=p3))[0] != "unsure" \
            or "5" in locate(gone, SimpleNamespace(line=3, end_line=None, pin=p3))[1]:
        problems.append(f"a pinned secret line 'moves' to another hidden line: {locate(gone, SimpleNamespace(line=3, end_line=None, pin=p3))}")
    short = ["def f():", "    return None", "def g():", "    return None"]
    edited = short[:1] + ["    return 1"] + short[2:]
    if locate(edited, SimpleNamespace(line=2, end_line=None, pin=_hash(["return None"])))[:2] != \
            ("unsure", "the same short text is at line(s) 4, too short to follow"):
        problems.append("an edited short line 'moves' to its twin")
    many = ["    return None"] * 9 + ["def f():"]
    hint = locate(many, SimpleNamespace(line=10, end_line=None, pin=_hash(["return None"])))[1]
    if hint != "the same short text is at line(s) 7, 8, 9 (9 places in all), too short to follow":
        problems.append(f"an unsure hint does not name the nearest few lines: {hint!r}")
    # through verify: a hidden line pushed down warns, marks the source changed, and lists no line
    (root / "shifted.py").write_text("x = 1\ny = 2\nAPI_KEY = 'abcd1234efgh5678'\nTOKEN = 'abcd1234efgh5679'\n")
    src = SimpleNamespace(path="shifted.py", line=1, end_line=None, at="t", snippet=None, pin=_hash([HIDDEN]),
                          changed=False)
    found = verify(root, src)
    msgs = [d["message"] for d in found if d["rule"] == "source-changed"]
    if not src.changed or len(msgs) != 1 or "cannot be told" not in msgs[0] or re.search(r"line\(s\) \d", msgs[0]):
        problems.append(f"a hidden pinned line that moved is not warned about plainly: {src.changed} {msgs}")
    long_range = [f"line number {i} of a long range" for i in range(MOVE_SPAN + 1)]
    lr = SimpleNamespace(line=1, end_line=MOVE_SPAN + 1, pin=_hash([x.strip() for x in long_range]))
    if locate(["new"] + long_range, SimpleNamespace(line=1, end_line=MOVE_SPAN + 1, pin=lr.pin))[0] != "changed":
        problems.append("a range longer than MOVE_SPAN is searched for")
    # a system that refuses to follow a link or open a file (Windows WinError 448, permission denied) is a plain
    # diagnostic, never a crash: simulated here, since a test cannot rely on the privilege to make a link
    import errno
    (root / "plain.txt").write_text("one\ntwo\n")
    real_realpath, real_getsize, real_commonpath = os.path.realpath, os.path.getsize, os.path.commonpath
    def refuse(*_a, **_k):
        raise OSError(errno.EACCES, "refused by the test")
    def refuse_value(*_a, **_k):
        raise ValueError("Paths don't have the same drive")
    try:
        os.path.realpath = refuse
        got = resolve(root, "plain.txt")
        if got[0] is not None or got[1][0] != "source-outside-root":
            problems.append(f"a path the system refuses to resolve is not source-outside-root: {got}")
        os.path.realpath = real_realpath
        os.path.commonpath = refuse_value     # a root and a target on different drives (Windows)
        got = resolve(root, "plain.txt")
        if got[0] is not None or got[1][0] != "source-outside-root":
            problems.append(f"a path on another drive is not source-outside-root: {got}")
        os.path.commonpath = real_commonpath
        os.path.realpath = refuse             # the whole check: load reports the rule, not bad-json
        src = SimpleNamespace(path="plain.txt", line=1, end_line=None, at="t", snippet=None)
        if [d["rule"] for d in verify(root, src)] != ["source-outside-root"]:
            problems.append("verify does not report an unresolvable path as source-outside-root")
    finally:
        os.path.realpath, os.path.commonpath = real_realpath, real_commonpath
    try:
        os.path.getsize = refuse
        lines, why = read_lines(str(root / "plain.txt"))
        if lines is not None or "unreadable" not in (why or ""):
            problems.append(f"a file the system refuses to open is not reported as unreadable: {lines!r} {why!r}")
        if [d["rule"] for d in verify(root, SimpleNamespace(path="plain.txt", line=1, end_line=None, at="t",
                                                            snippet=None))] != ["source-not-text"]:
            problems.append("verify does not report an unreadable file as source-not-text")
    finally:
        os.path.getsize = real_getsize
    return problems
