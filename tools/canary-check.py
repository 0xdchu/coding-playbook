#!/usr/bin/env python3
"""Checks that a deployed address is healthy (CPB-26). Run it after a deploy.

    python3 tools/canary-check.py <url> [--expect-text TEXT] [--tries N] [--wait SECONDS] [--timeout SECONDS] [--limit SECONDS]
    python3 tools/canary-check.py --self-test

Healthy: the address answers 200 to 299 and, when --expect-text is given, the text is in the page. It tries up to
--tries times (default 10), --wait seconds apart (default 6), each read cut off after --timeout seconds (default 10), and the whole check, waits included, ended after --limit seconds (default 60).
Exit 0 healthy, 1 not healthy after the last try, 2 cannot run (bad arguments). It prints the status and whether
the text was found, never the page. A failure means: stop, tell the owner, and roll back with the repo's own rollback
command (the Deploy section of its CLAUDE.md); this tool never rolls back.

Standard library only.
"""
import http.client
import math
import re
import socket
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer


def probe_once(url, text, timeout, deadline):
    """(healthy, one-line report) for one try; the whole read ends at `deadline` (time.monotonic())."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "canary-check"}), timeout=timeout) as r:
            status, chunks, size = r.status, [], 0
            while size < 2_000_000:
                if time.monotonic() > deadline:
                    return False, "no complete answer before the time limit"
                chunk = r.read(8192)
                if not chunk:
                    break
                chunks.append(chunk)
                size += len(chunk)
            body = b"".join(chunks).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return False, f"status {e.code}"
    except (urllib.error.URLError, http.client.HTTPException, OSError, ValueError) as e:
        return False, f"no answer ({type(e).__name__})"  # the class only: a server's own words are never echoed
    if not 200 <= status < 300:
        return False, f"status {status}"
    if text is not None and text not in body:
        return False, f"status {status}, text not found"
    return True, f"status {status}" + (", text found" if text is not None else "")


def probe(url, text, timeout, deadline):
    """probe_once in a thread that is given up on at the deadline, so a drip-fed answer cannot outlast the limit."""
    box = []
    worker = threading.Thread(target=lambda: box.append(probe_once(url, text, timeout, deadline)), daemon=True)
    worker.start()
    worker.join(max(0.05, deadline - time.monotonic()))
    return box[0] if box else (False, "no complete answer before the time limit")


def valid_url(url):
    try:
        parts = urllib.parse.urlsplit(url)
        parts.port  # raises ValueError for a port that is not a number
        return parts.scheme.lower() in ("http", "https") and bool(parts.hostname) and re.fullmatch(r"[A-Za-z0-9._\-]+|[0-9A-Fa-f:.]+", parts.hostname) is not None
    except ValueError:
        return False


def check(url, text=None, tries=10, wait=6.0, timeout=10.0, limit=60.0, sleep=time.sleep):
    """(exit code, lines). The whole check, waits included, ends after `limit` seconds."""
    if not valid_url(url) or tries < 1 or not all(math.isfinite(x) for x in (wait, timeout, limit)) or wait < 0 or timeout <= 0 or limit <= 0:
        return 2, ["usage: canary-check.py <http(s) url> [--expect-text TEXT] [--tries N>=1] [--wait S>=0] [--timeout S>0] [--limit S>0]"]
    end = time.monotonic() + limit
    lines = []
    for n in range(1, tries + 1):
        ok, report = probe(url, text, min(timeout, max(0.1, end - time.monotonic())), end)
        lines.append(f"try {n} of {tries}: {report}")
        if ok:
            return 0, lines + ["PASS: canary-check, healthy"]
        if n < tries:
            if time.monotonic() + wait >= end:
                lines.append(f"time limit of {limit:g} s reached")
                return 1, lines + [f"FAIL: canary-check, not healthy after {n} tries in {limit:g} s: stop and ask the owner to roll back"]
            sleep(wait)
    return 1, lines + [f"FAIL: canary-check, not healthy after {tries} tries: stop and ask the owner to roll back"]


def main(argv):
    if argv == ["--self-test"]:
        return self_test()
    if not argv or argv[0].startswith("--"):
        print(__doc__.strip(), file=sys.stderr)
        return 2
    url, opts, rest = argv[0], {"text": None, "tries": 10, "wait": 6.0, "timeout": 10.0, "limit": 60.0}, argv[1:]
    names = {"--expect-text": ("text", str), "--tries": ("tries", int), "--wait": ("wait", float), "--timeout": ("timeout", float), "--limit": ("limit", float)}
    try:
        while rest:
            key, conv = names[rest[0]]
            opts[key], rest = conv(rest[1]), rest[2:]
    except (KeyError, IndexError, ValueError):
        print(__doc__.strip(), file=sys.stderr)
        return 2
    code, lines = check(url, **opts)
    print("\n".join(lines))
    return code


def self_test():
    calls = {"n": 0}

    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/ok":
                body, code = b"hello SECRETPAGE world", 200
            elif self.path == "/500":
                body, code = b"boom", 500
            elif self.path == "/flaky":
                calls["n"] += 1
                body, code = (b"hello", 200) if calls["n"] >= 3 else (b"down", 503)
            elif self.path == "/drip":
                self.send_response(200)
                self.end_headers()
                try:
                    for _ in range(100):
                        self.wfile.write(b"x" * 40)
                        self.wfile.flush()
                        time.sleep(0.2)
                except OSError:
                    pass
                return
            elif self.path == "/slow":
                time.sleep(2)
                body, code = b"hello", 200
            else:
                body, code = b"nope", 404
            try:
                self.send_response(code)
                self.end_headers()
                self.wfile.write(body)
            except OSError:  # the client gave up (the late-answer case)
                pass

        def log_message(self, *a):
            pass

    server = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}"
    failures = []

    def expect(name, got, want):
        if got != want:
            failures.append(f"{name}: got {got!r}, want {want!r}")

    fast = dict(wait=0, sleep=lambda s: None)
    code, lines = check(base + "/ok", "hello", tries=3, **fast)
    expect("healthy with text", (code, len(lines)), (0, 2))
    expect("the page is never printed", any("SECRETPAGE" in x for x in lines), False)
    expect("a 500 fails after the tries", check(base + "/500", None, tries=3, **fast)[0], 1)
    expect("a missing text fails", check(base + "/ok", "absent", tries=2, **fast)[0], 1)
    expect("a 404 fails", check(base + "/gone", None, tries=1, **fast)[0], 1)
    code, lines = check(base + "/flaky", "hello", tries=5, **fast)
    expect("recovers on the third try", (code, sum(x.startswith("try") for x in lines)), (0, 3))
    expect("a late answer fails", check(base + "/slow", None, tries=2, timeout=0.3, **fast)[0], 1)
    raw = socket.socket()
    raw.bind(("127.0.0.1", 0))
    raw.listen(5)
    stop = threading.Event()

    def junk():  # a server that answers with something that is not HTTP, and one that drips its answer
        while not stop.is_set():
            raw.settimeout(0.2)
            try:
                c, _ = raw.accept()
            except OSError:
                continue
            try:
                c.recv(1024)
                c.sendall(b"SECRETWORDS not http\r\n\r\n")
            except OSError:
                pass
            c.close()

    threading.Thread(target=junk, daemon=True).start()
    code, lines = check(f"http://127.0.0.1:{raw.getsockname()[1]}/", None, tries=2, **fast)
    expect("a non-HTTP answer is a retry, then exit 1, never a traceback or an echo", (code, any("SECRETWORDS" in x for x in lines)), (1, False))
    stop.set()
    raw.close()
    started = time.monotonic()
    expect("the whole check ends at its limit", (check(base + "/500", None, tries=50, wait=0.3, limit=1.0)[0], time.monotonic() - started < 3), (1, True))
    started = time.monotonic()
    expect("a drip-fed answer ends at the limit", (check(base + "/drip", None, tries=1, timeout=1, limit=1.5)[0], time.monotonic() - started < 4), (1, True))
    expect("an address with no host is exit 2", (check("https://")[0], check("http://[::1")[0]), (2, 2))
    expect("a space in the host and a bad port are exit 2", (check("http://exa mple.com/")[0], check("http://127.0.0.1:8a/")[0]), (2, 2))
    expect("nan is exit 2", (check(base, wait=float("nan"))[0], check(base, limit=float("nan"))[0]), (2, 2))
    server.shutdown()
    server.server_close()
    expect("a refused connection fails", check(base + "/ok", None, tries=2, timeout=1, **fast)[0], 1)
    expect("a non-http address is exit 2", check("file:///etc/passwd")[0], 2)
    expect("zero tries is exit 2", check(base, tries=0)[0], 2)
    expect("the command line: bad option is exit 2", main(["http://x", "--tries", "many"]), 2)
    expect("the command line: no address is exit 2", main([]), 2)
    if failures:
        print("FAIL: canary-check self-test\n  " + "\n  ".join(failures))
        return 1
    print("PASS: canary-check self-test (a local server: healthy, 500, missing text, 404, recovery, late answer, refused, bad arguments, no page content printed)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
