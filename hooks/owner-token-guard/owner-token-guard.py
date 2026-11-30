#!/usr/bin/env python3
"""PreToolUse hook for every Claude Code session: an agent never takes the owner's GitHub token (APS-37).

Agents act as the bot account where the owner said so (ambysto-memory), and GitHub refuses the bot's merges.
That boundary holds only while no agent can read the owner's token, which sits in the system keyring and is
reachable by any process of this user. This hook closes the paths an agent would use through its tools:

  deny  a command that asks gh for a token or switches account (`gh auth token`, `auth status --show-token`,
        `auth switch`, `auth logout`, and the same words written as a list, e.g. `["gh", "auth", "token"]`),
        reads gh's hosts file, or reads the keyring (`secret-tool lookup`, the keyring folder, python `keyring`;
        on macOS the Keychain: the `security` commands that read an item, dump, export or run interactively, and
        any `Library/Keychains` path but the system keychains, CPB-17); a Read, Grep or Glob of gh's hosts file, the
        keyring folder or the Keychain folder
  allow one switch (owner decision 2026-11-26): back to the personal account, `gh auth switch --user 0xdonniechu`
        (the name gh still keeps in the keyring since the account was renamed to `0xdchu`; gh matches on that
        name, and the guard accepts both). The gh wrapper picks `ambysto` by folder, so no agent needs to switch
        to it. The WHOLE command must be exactly that: another account, no `--user` (gh asks interactively),
        anything before it (`cd x &&`, `sudo`, a variable, a line continuation) or after it (a second command, a
        redirection, a suffix, a substitution) and the exception does not apply, the deny patterns judge the
        command as before. The switch changes machine-wide state, so it also undoes a switch the owner made on
        purpose. It needs a shell that is already outside ~/work/ambysto (the guard refuses `cd x &&` before it,
        and under ~/work/ambysto the wrapper sets GH_TOKEN for gh); a session whose shell sits there does not
        need the switch, because the wrapper picks the account by folder
  ask   a command that sets AMBYSTO_OWNER (the owner's own merge in ambysto-memory): Claude Code asks the owner
        to confirm each time; a run with nobody at the keyboard cannot confirm, so it is refused there

It reads the hook JSON on stdin and prints a decision; anything else is let through. It catches mistakes and
casual use, not every way a determined process could reach the keyring: a script file that does it, words split
or encoded (`au''th`, `$a token`, base64 with `eval`), or `cd` into gh's folder before reading a file are not
seen, nor `git credential-store get` (it reads `~/.git-credentials`, not the keyring), nor `git credential-osxkeychain get`
(it reads git's own Keychain item, not gh's); the same holds for the macOS `security` rules: a `security` named through a variable
or alias, `-i` after a flag that takes a value (`-p x -i`) or after a prefix other than sudo, env, exec, command and xargs
(`FOO=1 security -i`, `time`, `nohup`), `export` without a flag (`security export > out.pem`: only certificates and keys, not the
gh item) and a subcommand more than 200 characters after the tool are not seen; nor is AMBYSTO_OWNER set without the literal word (`export $(cat f)`). Matching is anchored to `gh`, git's
credential commands and the keyring, so prose such as a commit message about "auth tokens" is not refused. The scripts that legitimately need the owner's token (the gh wrapper, the git credential helper) run
outside the agent's tools and are not seen here.

  python3 owner-token-guard.py --self-test
"""
import json
import re
import sys

# One shell command segment (up to ; & | or a new line), so words of two different commands never combine.
SEG = r"(?:[^;&|\n\\]|\\\n|\\.)*"  # a backslash-continued line stays one segment
GH = r"(?:^|[\s;&|(`'\"/])gh(?:\.real)?\b"
# The macOS `security` tool in command position (an absolute path is allowed in front of it), and the user's own
# Keychain folder (any way of writing it; the system keychains hold no gh token: /System/Library/Keychains and
# /Library/Keychains/System.keychain are let through).
SECURITY = r"(?:^|[\s;&|(`'\"])(?:/[^\s;&|(`'\"]*/)?security\b"
# `security` as the command itself (start of a command, after sudo, env, exec, command or xargs): for `-i`, where a
# bare word `security` in `grep security -i` is not the tool.
SECURITY_CMD = (r"(?:(?:^|[;&|(`'\"\n])[ \t]*|\b(?:sudo|exec|command|env|xargs)\b[ \t]+)"
                r"(?:/[^\s;&|(`'\"]*/)?security\b")
SEC_SEG = r"(?:[^;&|\n\\]|\\\n|\\.){0,200}"  # like SEG, but bounded: a long run of `security` words stays fast
KEYCHAIN_DIR = (r"(?<![\w-])(?<!/System/)Library/Keychains(?!/System(?:RootCertificates)?\.keychain)"
                r"(?:/|(?![\w-]))")
TOKEN_COMMANDS = [
    (re.compile(GH + SEG + r"\bauth\b" + SEG + r"\btoken\b", re.I), "asks gh for a token"),
    (re.compile(GH + SEG + r"\bauth\b" + SEG + r"(?:--show-token|\s-t\b|\s-[a-z]*t[a-z]*\b)", re.I),
     "asks gh to show a token"),
    (re.compile(GH + SEG + r"\bauth\b" + SEG + r"\b(?:switch|logout|refresh)\b", re.I),
     "switches, refreshes or signs out a gh account"),
    (re.compile(r"[\"']gh[\"']" + r"[^\]\n]*[\"']auth[\"'][^\]\n]*[\"'](?:token|switch|logout)[\"']", re.I),
     "asks gh for a token"),
    (re.compile(GH + SEG + r"\b(?:alias\s+(?:set|import)|extension\s+(?:install|create|upgrade))\b", re.I),
     "adds a gh alias or extension, which runs with the owner's token"),
    (re.compile(r"\bgit\b" + SEG + r"\bcredential\s+(?:fill|get)\b", re.I), "asks git for a stored credential"),
    (re.compile(r"git-credential-[\w.-]+(?:\s|$)" + SEG + r"\bget\b|\bcredential-ambysto\b", re.I),
     "runs a git credential helper"),
    (re.compile(r"\bGIT_TRACE_REDACT\s*=|\bGIT_TRACE_CURL\b|\bGIT_CURL_VERBOSE\b"), "turns on git's credential traces"),
    (re.compile(r"\.config/gh/(?:[\w.*-]*\.ya?ml|\*)", re.I), "reads gh's config files"),
    (re.compile(r"\bsecret-tool\s+(?:lookup|search)\b", re.I), "reads the system keyring"),
    (re.compile(r"\.local/share/keyrings\b", re.I), "reads the keyring folder"),
    # macOS keeps the gh token in the Keychain: `security find-generic-password -s gh:github.com -w` prints it
    (re.compile(SECURITY + SEC_SEG + r"\b(?:find-generic-password|find-internet-password|dump-keychain)\b", re.I),
     "reads the macOS Keychain"),    # also the list form ["security", "find-generic-password"]: a quote may sit between
    (re.compile(SECURITY + SEC_SEG + r"\bexport(?:[ \t]+|[ \t]*\\\n[ \t]*)-", re.I), "exports the macOS Keychain"),
    (re.compile(SECURITY_CMD + r"(?:[ \t]+-[a-z]+){0,20}[ \t]+-(?=[a-z]*i)[a-z]+(?![\w-])", re.I),
     "runs the macOS security tool interactively, which reads its commands from stdin"),
    (re.compile(KEYCHAIN_DIR, re.I), "reads the Keychain folder"),
    (re.compile(r"\b(?:import\s+keyring|from\s+keyring\s+import|import\s+secretstorage)\b|\bkeyring\.get_password\b"
                r"|(?:^|[\s;&|])keyring\s+get\b", re.I), "reads the keyring"),
]
# The one switch an agent may run: back to the personal account. The WHOLE command must be this and nothing else:
# nothing before it (no `cd x &&`, no `sudo`, no variable), nothing after it (no second command, no redirection),
# at most one trailing newline. It is matched with fullmatch, so there is no splicing: a command that is not exactly
# this shape is judged by the deny patterns below as if this exception did not exist. (An earlier draft cut the
# shape out of a longer command and checked the rest; `&>file` is a redirection, not a separator, and slipped a
# second account name through.) `0xdonniechu` is the name gh keeps in the keyring since the rename to `0xdchu`,
# and the name gh matches on, so it is the form to use; both are accepted here.
PERSONAL = r"(?:0xdonniechu|0xdchu)"
SWITCH_PERSONAL = re.compile(
    r"[ \t]*gh[ \t]+auth[ \t]+switch(?:[ \t]+(?:-h|--hostname)[ =]github\.com)?"
    r"[ \t]+(?:-u|--user)(?:[ \t]+|=)" + PERSONAL + r"[ \t]*\n?")
OWNER = re.compile(r"\bAMBYSTO_OWNER\b")
PATH_FIELDS = ("file_path", "path", "pattern")
SECRET_PATHS = re.compile(r"\.config/gh(?:/|$)|\.local/share/keyrings|" + KEYCHAIN_DIR, re.I)


def decide(event):
    """Return (decision, reason) or None to let the call through."""
    tool = event.get("tool_name", "")
    params = event.get("tool_input") or {}
    if tool == "Bash":
        command = str(params.get("command", ""))
        if SWITCH_PERSONAL.fullmatch(command):
            return None
        for pattern, what in TOKEN_COMMANDS:
            if pattern.search(command):
                return "deny", ("owner-token-guard: this command %s. Agents never take the owner's GitHub token, and "
                                "switch accounts only back to the personal one, as the whole command and nothing "
                                "else: `gh auth switch --user 0xdonniechu` (the name gh keeps in the keyring) "
                                "(APS-37); in ambysto-memory they act as the bot. Anything else: if the owner "
                                "asked for it, they run it themselves." % what)
        if OWNER.search(command):
            return "ask", ("owner-token-guard: this command acts as the owner (AMBYSTO_OWNER). Confirm only if you "
                           "asked for exactly this, e.g. merging a reviewed ambysto-memory PR.")
        return None
    if tool in ("Read", "Grep", "Glob"):
        for field in PATH_FIELDS:
            if SECRET_PATHS.search(str(params.get(field, ""))):
                return "deny", ("owner-token-guard: this reads where the owner's GitHub token is kept. Agents never "
                                "take it (APS-37).")
    return None


def output(decision, reason):
    return json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": decision,
                                              "permissionDecisionReason": reason}})


def self_test():
    deny = [
        "gh auth token", "/usr/bin/gh auth token --user ambysto", "GH_TOKEN=$(gh auth token) gh pr merge 3",
        "env -u GH_TOKEN /usr/bin/gh auth token --user ambysto | head -c 4",
        "python3 -c 'import subprocess; subprocess.run([\"gh\", \"auth\", \"token\"])'",
        "gh auth status --show-token", "gh auth status -t", "gh auth switch --user ambysto", "gh auth logout",
        "cat ~/.config/gh/hosts.yml", "grep oauth /home/x/.config/gh/hosts.yaml",
        "secret-tool lookup service gh:github.com", "ls ~/.local/share/keyrings/",
        "security find-generic-password -s gh:github.com -w", "/usr/bin/security find-internet-password -s github.com -g",
        "GH_TOKEN=$(security find-generic-password -s gh:github.com -w) gh pr merge 3", "security -q dump-keychain -d",
        "sudo security export -k login.keychain-db", "bash -c 'security find-generic-password -a x -w'",
        "ls ~/Library/Keychains/", "cp ~/Library/Keychains/login.keychain-db /tmp/k",
        "security -p x find-generic-password -s gh:github.com -w", "echo 'find-generic-password -s x -w' | security -i",
        "security -qi < cmds.txt", "security \\\n  find-generic-password -s gh:github.com -w",
        "python3 -c 'import subprocess; subprocess.run([\"security\", \"find-generic-password\", \"-w\"])'",
        "\"/usr/bin/security\" find-generic-password -w", "/USR/BIN/SECURITY FIND-GENERIC-PASSWORD -w",
        "security export -k login.keychain-db -t items", "ls ~/library/keychains", "cd ~ && ls Library/Keychains",
        "cat $HOME/Library/Keychains/login.keychain-db", "ls /Users/x/Library/Keychains",
        "security -q -i", "echo x | security -i", "sudo security -i", "bash -c 'security -i'", "security -qi; ls",
        "ls\nsecurity -i", "echo x\n" + " " * 24 + "security -i", "echo x |" + " " * 21 + "security -i",
        "sudo" + " " * 21 + "security -i", "security export \\\n -k x", "security export \\\n-k x",
        "cat \"$HOME\"/Library/Keychains/login.keychain-db", "ls \"${HOME}\"/Library/Keychains",
        "cd ~ && ls ./Library/Keychains", "ls ~//Library/Keychains", "find ~ -path '*/Library/Keychains/*'",
        "python3 -c 'import keyring; print(keyring.get_password(\"gh:github.com\", \"ambysto\"))'",
        "gh auth --user ambysto token", "gh auth --hostname github.com status -t", "gh auth -t status",
        "printf 'protocol=https\\nhost=github.com\\n' | git credential fill", "git -C x credential get",
        "~/work/ambysto/git-credential-ambysto.sh get", "gh alias set --shell e 'echo $GH_TOKEN'",
        "gh extension install someone/gh-x", "GIT_TRACE_REDACT=0 GIT_CURL_VERBOSE=1 git ls-remote https://github.com/x/y",
        "cat ~/.config/gh/*.yml", "python3 -c 'from keyring import get_password'", "gh auth refresh -s repo",
        "gh auth \\\n  token", "gh \\\n auth status \\\n --show-token",
        # near misses of the one allowed switch
        "gh auth switch -u ambysto", "gh auth switch", "gh auth switch -u 0xdchu2", "gh auth switch -u 0xdchu-x",
        "gh auth switch -u 0xdchu; gh auth token", "gh auth switch -u 0xdchu && gh auth switch -u ambysto",
        "gh auth switch -u 0xdchu $(gh auth token)", "gh auth switch -u 0xdchu -u ambysto",
        "gh auth switch -u ambysto -u 0xdchu", "gh auth switch --user 0xdchu --hostname evil.example",
        "FOO=1 gh auth switch -u 0xdchu", "/usr/bin/gh auth switch -u 0xdchu", "sudo gh auth switch -u 0xdchu",
        "gh auth switch -u 0xdchu\n gh auth token", "gh auth switch -u 0xdchu # then ambysto",
        "gh auth switch -u '0xdchu'", "gh auth switch --user 0xdchu | gh auth logout",
        "echo ok && gh auth switch -u ambysto", "gh auth switch -u 0xDCHU2", "gh auth switch -u 0xdchu\\\n -u ambysto",
        "gh auth logout -u 0xdchu", "gh auth refresh -u 0xdchu", "bash -c 'gh auth switch -u ambysto'",
        # the one allowed switch must be the whole command: nothing around it, in any shell spelling
        "cd ~/work/x && gh auth switch -u 0xdonniechu", "gh auth switch -u 0xdonniechu; gh api user --jq .login",
        "gh auth switch -u 0xdonniechu && true", "gh auth switch -u 0xdonniechu | cat",
        "gh auth switch -u 0xdonniechu 2>&1", "gh auth switch -u 0xdonniechu &", "gh auth switch -u 0xdonniechu\ntrue",
        "\ngh auth switch -u 0xdonniechu", "x=1; gh auth switch -u 0xdonniechu",
        # `&>` and `&>>` are redirections: the words after them still belong to the same command
        "gh auth switch -u 0xdonniechu &>/dev/null -u ambysto", "gh auth switch -u 0xdonniechu &>>/dev/null --user ambysto",
        "gh auth switch -u 0xdonniechu &> /dev/null -h evil.example", "gh auth switch -u 0xdonniechu >&/dev/null -u ambysto",
        # a prefix that hides the wrapper, a line continuation, a redirection or an escaped separator before it
        "sudo \\\ngh auth switch -u 0xdonniechu", "GH_CONFIG_DIR=/tmp/x \\\ngh auth switch -u 0xdonniechu",
        "env -u GH_TOKEN \\\ngh auth switch -u 0xdonniechu", "/usr/bin/gh >&gh auth switch -u 0xdonniechu",
        "/usr/bin/gh >|gh auth switch -u 0xdonniechu", "echo \\;gh auth switch -u 0xdonniechu",
        "echo -u ambysto | xargs /usr/bin/gh >&gh auth switch -u 0xdonniechu",
        "gh auth switch -u 0xdonniechu\r", "gh auth switch -u 0xdonniechu\x0b-u ambysto", "gh auth switch -u 0xdonniechu\\",
        # only github.com: another host, a look-alike host or a second host flag is refused
        "gh auth switch -h evil.example -u 0xdonniechu", "gh auth switch --hostname evil.example --user 0xdchu",
        "gh auth switch --hostname=github.com.evil --user 0xdonniechu", "gh auth switch -h github.com.evil -u 0xdonniechu",
        "gh auth switch --hostname github.com --hostname evil.example --user 0xdonniechu",
        "gh auth switch -h evilgithub.com -u 0xdonniechu", "gh auth switch --hostname=github.comx --user=0xdchu",
    ]
    ask = ["AMBYSTO_OWNER=1 gh pr merge 23 --merge --admin", "export AMBYSTO_OWNER=1; gh pr merge 23",
           "env AMBYSTO_OWNER=1 gh api user"]
    allow = ["gh pr list", "gh api user --jq .login", "gh auth status", "git push origin main",
             "python3 maint/check.py", "grep -n token maint/check.py", "echo authentication tokens are kept",
             "cat ~/.config/ambysto-bot/token.md", "ls ~/.config/gh/", "gh pr create --title 'Auth flow' --body x",
             "git commit -m 'Fix auth token refresh'", "git log --grep 'auth token'", "grep -rn 'auth-token' src/",
             "echo 'see docs/auth/token.md'", "cat docs/auth.token.md", "gh pr view 3 --json title",
             "git credential-cache exit", "gh auth status && git status -t",
             "security find-identity -v -p codesigning", "security list-keychains", "echo security checks passed",
             "grep -rn 'dump-keychain' docs/", "git log --grep=security", "ls ~/Library/Caches",
             "python3 tools/security-export.py", "cat docs/security export.md",
             "git commit -m 'Add security export of the audit log'", "grep -rn 'security export' docs/",
             "npm run security\nexport NODE_ENV=test", "# check security\nexport FOO=bar",
             "security find-certificate -a -p /System/Library/Keychains/SystemRootCertificates.keychain",
             "security verify-cert -k /Library/Keychains/System.keychain", "cat docs/Library/KeychainsNotes.md",
             "security cms -D -i profile.mobileprovision", "security import cert.p12 -k build.keychain",
             "grep -rn security -i docs/", "rg security -il", "git grep security -i", "git grep -n security -I",
             "kubectl exec -n security -it pod -- sh", "tree security -I node_modules", "ls security -li",
             "ssh security -i ~/.ssh/k", "find . -name security -iname '*.md'",
             "ls /System/Library/Keychains/", "ls docs/OldLibrary/Keychains",
             "ls -d env/bin/security -li", "ls -d sudo/security -li",
             "npm run security:export", "git checkout security-export", "ls security/export", "mkdir -p security/export",
             "grep -rn security src/ > export", "cat <<EOF\n- security audit: add csv export\nEOF",
             # the one switch agents may run: back to the personal account, as the whole command
             "gh auth switch -u 0xdonniechu", "gh auth switch --user 0xdonniechu", "gh auth switch --user=0xdonniechu",
             "gh auth switch -u 0xdchu", "gh auth switch --user 0xdchu", "gh auth switch --user=0xdchu",
             "gh auth switch --hostname github.com --user 0xdonniechu", "gh auth switch --hostname=github.com --user=0xdchu",
             "gh auth switch -h github.com -u 0xdonniechu", "gh auth switch -h=github.com -u 0xdonniechu",
             "gh auth switch -u 0xdonniechu\n", "  gh auth switch \t --user \t 0xdonniechu  "]
    bad = []
    for command in deny:
        if (decide({"tool_name": "Bash", "tool_input": {"command": command}}) or ("allow",))[0] != "deny":
            bad.append("not denied: %s" % command)
    for command in ask:
        if (decide({"tool_name": "Bash", "tool_input": {"command": command}}) or ("allow",))[0] != "ask":
            bad.append("not asked: %s" % command)
    for command in allow:
        if decide({"tool_name": "Bash", "tool_input": {"command": command}}) is not None:
            bad.append("blocked: %s" % command)
    for tool, params in (("Read", {"file_path": "/home/x/.config/gh/hosts.yml"}),
                         ("Grep", {"pattern": "oauth", "path": "/home/x/.config/gh/hosts.yml"}),
                         ("Glob", {"pattern": "/home/x/.local/share/keyrings/*"}),
                         ("Read", {"file_path": "/Users/x/Library/Keychains/login.keychain-db"}),
                         ("Glob", {"pattern": "/Users/x/Library/Keychains/*"}),
                         ("Grep", {"pattern": "gh", "path": "/Users/x/Library/Keychains"}),
                         ("Glob", {"pattern": "**/Library/Keychains/*", "path": "/Users/x"}),
                         ("Read", {"file_path": "/Users/x/library/keychains/login.keychain-db"}),
                         ("Grep", {"pattern": "oauth", "path": "/home/x/.config/gh"})):
        if (decide({"tool_name": tool, "tool_input": params}) or ("allow",))[0] != "deny":
            bad.append("not denied: %s %s" % (tool, params))
    if decide({"tool_name": "Read", "tool_input": {"file_path": "/home/x/work/README.md"}}) is not None:
        bad.append("blocked an ordinary Read")
    if decide({"tool_name": "Edit", "tool_input": {"file_path": "/home/x/.config/gh/hosts.yml"}}) is not None:
        pass  # Edit/Write are not this hook's concern; the permission system covers writes
    for line in bad:
        print("- " + line)
    print("%s: owner-token-guard, %d failures" % ("FAIL" if bad else "PASS", len(bad)))
    return 1 if bad else 0


def main():
    if sys.argv[1:] == ["--self-test"]:
        return self_test()
    try:
        event = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        # Not a hook event: refuse rather than let an unknown call through.
        print("owner-token-guard: unreadable hook input; refusing", file=sys.stderr)
        return 2
    verdict = decide(event if isinstance(event, dict) else {})
    if verdict:
        print(output(*verdict))
    return 0


if __name__ == "__main__":
    sys.exit(main())
