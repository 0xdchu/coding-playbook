#!/usr/bin/env python3
"""Compare work done with the chain (intent, plan, converge, review, loop) and without it, from local data only.

Sources: the owner time log (~/.claude/hil/log.jsonl), git history of the repos under --roots, and
maint/cost-report.py (Claude Code transcripts). Observational: the groups were not assigned at random.

  df-compare.py [--json | --md] [--roots DIR ...] [--hil FILE] [--before A B] [--after A B]
  df-compare.py --self-test

Standard library only. Prints counts and sources, never message text from the owner log.
"""
import argparse
import collections
import datetime as dt
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_ROOTS = ["~/work/0xdonniechu", "~/work/ambysto"]
BEFORE = ("2026-10-16", "2026-11-09")  # before the one-prompt loop (2026-11-10) and the session gates (2026-11-11)
AFTER = ("2026-11-12", "2026-12-02")
CHAIN_MIN_INTENTS = 5
PLAIN_MAX_INTENTS = 1
MIN_COMMITS = 10
PR_SUBJECT = re.compile(r"\(#\d+\)\s*$|^Merge pull request #\d+")
REVERT_SUBJECT = re.compile(r"^revert\b", re.I)
REWORK_SUBJECT = re.compile(r"^(revert\b|fix\b|fix[(:])|\bfix(es|ed)?\b|\brevert", re.I)
TO_REDUCE = {"setup", "incident", "unblock", "status"}


def day_range(span):
    return span[0], span[1]


def in_span(day, span):
    return span[0] <= day <= span[1]


def days_in(span):
    a, b = (dt.date.fromisoformat(x) for x in span)
    return (b - a).days + 1


def load_hil(path):
    rows = []
    for line in Path(path).expanduser().read_text(encoding="utf-8").splitlines() if Path(path).expanduser().is_file() else []:
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if isinstance(r, dict) and isinstance(r.get("ts"), str):
            rows.append(r)
    return rows


def stamp(ts):
    """A UTC time from `2026-11-13T04:16Z` or `2026-11-13T04:16:56Z`."""
    return dt.datetime.fromisoformat(ts.replace("Z", "+00:00"))


def hil_period(rows, span, projects=None):
    """Owner-log numbers for a span, for all messages or only those whose project is in `projects`."""
    rs = [r for r in rows if in_span(r["ts"][:10], span) and (projects is None or r.get("project") in projects)]
    stamps = sorted(stamp(r["ts"]) for r in rs)
    sittings, minutes = (1 if stamps else 0), 0.0
    for a, b in zip(stamps, stamps[1:]):
        gap = (b - a).total_seconds() / 60
        if gap > 20:
            sittings += 1
        else:
            minutes += gap
    kinds = collections.Counter(r.get("kind", "?") for r in rs)
    active = len({r["ts"][:10] for r in rs})
    return {
        "messages": len(rs), "active_days": active, "calendar_days": days_in(span),
        "messages_per_active_day": round(len(rs) / active, 1) if active else None,
        "sittings": sittings, "owner_minutes_estimated": round(minutes), "owner_minutes_per_active_day": round(minutes / active) if active else None,
        "to_reduce_share": round(sum(kinds[k] for k in TO_REDUCE) / len(rs), 2) if rs else None,
        "merge_messages": kinds["merge"], "status_messages": kinds["status"], "incident_messages": kinds["incident"],
    }


def git(repo, *args):
    p = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    return p.stdout if p.returncode == 0 else ""


OWNERS = ("0xdchu", "0xdonniechu", "ambysto")


def owned(repo):
    """True for a repo with no remote, or whose origin belongs to one of the owner's accounts."""
    url = git(repo, "remote", "get-url", "origin").strip().lower()
    return not url or any(re.search(rf"[:/]{o}/", url) for o in OWNERS)


def find_repos(roots):
    """Each repo once: a clone of a repo already listed (same first commit) is skipped; another person's repo is too."""
    seen, repos = set(), []
    for root in roots:
        for d in sorted(Path(root).expanduser().glob("*")):
            if not (d / ".git").exists() or not owned(d):
                continue
            key = tuple(sorted(git(d, "rev-list", "--max-parents=0", "HEAD").split())) or (str(d.resolve()),)
            if key not in seen:
                seen.add(key)
                repos.append(d)
    return repos


def repo_period(repo, span, seen_commits=None):
    """Counts for one repo; a commit already in `seen_commits` (same author date and subject, as in a repo that copied
    another's history) is not counted again."""
    seen_commits = set() if seen_commits is None else seen_commits
    out = git(repo, "log", "--all", f"--since={span[0]}T00:00:00Z", f"--until={span[1]}T23:59:59Z", "--no-merges",
              "--format=%H%x09%aI%x09%s")
    seen, commits = set(), []
    for line in out.splitlines():
        h, _, rest = line.partition("\t")
        when, _, subject = rest.partition("\t")
        if h not in seen and (when, subject) not in seen_commits:
            seen.add(h)
            seen_commits.add((when, subject))
            commits.append((when[:10], subject))
    prs = sum(1 for _, s in commits if PR_SUBJECT.search(s))
    merges = git(repo, "log", "--first-parent", f"--since={span[0]}T00:00:00Z", f"--until={span[1]}T23:59:59Z", "--merges", "--format=%s")
    prs += sum(1 for s in merges.splitlines() if PR_SUBJECT.search(s))
    rework = sum(1 for _, s in commits if REWORK_SUBJECT.search(s))
    reverts = sum(1 for _, s in commits if REVERT_SUBJECT.search(s))
    return {"commits": len(commits), "prs": prs, "rework": rework, "reverts": reverts,
            "active_days": len({d for d, _ in commits})}


def intent_count(repo):
    folder = Path(repo) / "intent"
    return len([p for p in folder.glob("*.md") if not p.name.endswith(".plan.md")]) if folder.is_dir() else 0


def summed(rows):
    total = collections.Counter()
    for r in rows:
        total.update({k: v for k, v in r.items() if isinstance(v, int)})
    return dict(total)


def rates(t, days_active, calendar_days=None):
    prs = t.get("prs", 0)
    out = {**t, "prs_per_active_day": round(prs / days_active, 2) if days_active else None,
           "rework_share": round(t.get("rework", 0) / t["commits"], 2) if t.get("commits") else None,
           "revert_rate": round(t.get("reverts", 0) / prs, 4) if prs else None}
    if calendar_days:
        out["prs_per_30_days"] = round(prs * 30 / calendar_days)
    return out


def cost_by_day(span, cost_tool):
    p = subprocess.run([sys.executable, str(cost_tool), "--by", "day", "--json", "--since", span[0], "--until", span[1]],
                       capture_output=True, text=True)
    try:
        groups = json.loads(p.stdout)["groups"]
    except (ValueError, KeyError):
        return {"days_with_data": 0, "usd_total": None, "usd_per_day": None}
    usd = [g["usd"] for g in groups]
    return {"days_with_data": len(usd), "usd_total": round(sum(usd)), "usd_per_day": round(sum(usd) / len(usd)) if usd else None}


def compute(roots, hil_path, before, after, cost_tool):
    rows = load_hil(hil_path)
    repos = find_repos(roots)
    result = {"periods": {"before": before, "after": after}, "repos_scanned": len(repos)}
    names = {r.name for r in repos}
    for name, span in (("before", before), ("after", after)):
        seen = set()
        per = [repo_period(r, span, seen) for r in repos]
        t = summed(per)
        log = hil_period(rows, span)
        in_repos = hil_period(rows, span, names)
        prs = t.get("prs", 0)
        log["messages_in_scanned_repos"] = in_repos["messages"]
        log["owner_minutes_in_scanned_repos"] = in_repos["owner_minutes_estimated"]
        log["messages_per_merged_pr"] = round(in_repos["messages"] / prs, 2) if prs else None
        log["owner_minutes_per_merged_pr"] = round(in_repos["owner_minutes_estimated"] / prs, 2) if prs else None
        result[name] = {"owner_log": log, "cost": cost_by_day(span, cost_tool),
                        "git": rates(t, max(1, sum(p["active_days"] for p in per)), days_in(span))}
    groups = {"chain": [], "plain": []}
    seen_after = set()
    for r in repos:
        n, p = intent_count(r), repo_period(r, after, seen_after)
        if p["commits"] < MIN_COMMITS:
            continue
        if n >= CHAIN_MIN_INTENTS:
            groups["chain"].append((r, p))
        elif n <= PLAIN_MAX_INTENTS:
            groups["plain"].append((r, p))
    hil_after = [x for x in rows if in_span(x["ts"][:10], after)]
    by_project = collections.Counter(x.get("project") for x in hil_after)
    cross = {}
    for g, items in groups.items():
        t = summed(p for _, p in items)
        owner = sum(by_project[r.name] for r, _ in items)
        t2 = rates(t, max(1, sum(p["active_days"] for _, p in items)))
        t2.update({"repos": len(items), "owner_messages": owner,
                   "owner_messages_per_pr": round(owner / t["prs"], 1) if t.get("prs") else None})
        cross[g] = t2
    result["cross_project_after"] = cross
    return result


def markdown(r):
    b, a = r["before"], r["after"]

    def row(label, f):
        return f"| {label} | {f(b)} | {f(a)} |"

    lines = [f"Periods: before {r['periods']['before'][0]} to {r['periods']['before'][1]}, after {r['periods']['after'][0]} to {r['periods']['after'][1]}; {r['repos_scanned']} repos scanned.", "",
             "| Metric | Before | After |", "|---|---|---|",
             row("Owner messages per active day", lambda x: x["owner_log"]["messages_per_active_day"]),
             row("Owner minutes per active day (estimated)", lambda x: x["owner_log"]["owner_minutes_per_active_day"]),
             row("Share of messages that are setup/incident/unblock/status", lambda x: x["owner_log"]["to_reduce_share"]),
             row("Owner messages per merged PR (projects that are scanned repos)", lambda x: x["owner_log"]["messages_per_merged_pr"]),
             row("Owner minutes per merged PR (estimated; projects that are scanned repos)", lambda x: x["owner_log"]["owner_minutes_per_merged_pr"]),
             row("Cost, USD per day with data", lambda x: x["cost"]["usd_per_day"]),
             row("Days with cost data", lambda x: x["cost"]["days_with_data"]),
             row("Commits (all repos)", lambda x: x["git"]["commits"]),
             row("Merged PRs (all repos)", lambda x: x["git"]["prs"]),
             row("Merged PRs per active repo-day", lambda x: x["git"]["prs_per_active_day"]),
             row("Rework share (fix or revert commits)", lambda x: x["git"]["rework_share"]),
             row("Revert rate (commits starting `Revert` per merged PR)", lambda x: x["git"]["revert_rate"]),
             row("Merged PRs per 30 days", lambda x: x["git"]["prs_per_30_days"]), "",
             "| After period: group | Repos | Commits | PRs | PRs per active repo-day | Rework share | Owner messages per PR |", "|---|---|---|---|---|---|---|"]
    for g, label in (("chain", f"chain (>= {CHAIN_MIN_INTENTS} intents)"), ("plain", f"no chain (<= {PLAIN_MAX_INTENTS} intents)")):
        c = r["cross_project_after"][g]
        lines.append(f"| {label} | {c['repos']} | {c.get('commits', 0)} | {c.get('prs', 0)} | {c['prs_per_active_day']} | {c['rework_share']} | {c['owner_messages_per_pr']} |")
    return "\n".join(lines)


def self_test():
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)

        def make(name, intents, subjects, remote=None, first=None):
            repo = tmp / "roots" / name
            repo.mkdir(parents=True)
            run = lambda *a, env=None: subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True, env=env)
            run("init", "-q", "-b", "main")
            run("config", "user.email", "t@example.com")
            run("config", "user.name", "t")
            (repo / "intent").mkdir()
            if remote:
                run("remote", "add", "origin", remote)
            if first:
                (repo / "first.txt").write_text(first)
                run("add", ".")
                run("commit", "-qm", "first", env={"GIT_AUTHOR_DATE": "2026-01-01T00:00:00Z", "GIT_COMMITTER_DATE": "2026-01-01T00:00:00Z", "PATH": "/usr/bin:/bin"})
            for i in range(intents):
                (repo / "intent" / f"2026-11-1{i}-x{i}.md").write_text("status: draft\n")
            for n, (day, subject) in enumerate(subjects):
                (repo / f"f{n}.txt").write_text(str(n))
                run("add", ".")
                env = {"GIT_AUTHOR_DATE": f"{day}T10:00:00Z", "GIT_COMMITTER_DATE": f"{day}T10:00:00Z", "PATH": "/usr/bin:/bin"}
                run("commit", "-qm", subject, env=env)
            return repo

        subs_after = [("2026-11-20", f"Add thing {i} (#{i})") for i in range(8)] + [("2026-11-21", "fix bug"), ("2026-11-21", "Revert x")]
        make("chainrepo", 5, subs_after)
        make("plainrepo", 0, [("2026-11-20", f"change {i}") for i in range(10)])
        make("tinyrepo", 6, [("2026-11-20", "one")])
        make("copyrepo", 0, subs_after, first="another root")
        make("foreign", 5, [("2026-11-20", f"x{i}") for i in range(12)], remote="https://github.com/someone-else/foreign.git")
        make("mine", 0, [("2026-11-20", f"m{i}") for i in range(2)], remote="git@github.com:0xdchu/mine.git")
        hil = tmp / "hil.jsonl"
        hil.write_text("\n".join(json.dumps(x) for x in [
            {"ts": "2026-10-20T08:00Z", "project": "chainrepo", "kind": "decision"},
            {"ts": "2026-10-20T08:10Z", "project": "chainrepo", "kind": "status"},
            {"ts": "2026-11-20T08:00Z", "project": "chainrepo", "kind": "merge"},
            {"ts": "2026-11-20T09:00Z", "project": "plainrepo", "kind": "merge", "note": "secret text"},
            {"ts": "2026-11-20T09:05:30Z", "project": "plainrepo", "kind": "setup"}]) + "\nnot json\n")
        fake_cost = tmp / "cost.py"
        fake_cost.write_text("import json;print(json.dumps({'groups':[{'keys':{'day':'d'},'usd':10.0},{'keys':{'day':'e'},'usd':30.0}]}))\n")
        r = compute([tmp / "roots"], hil, BEFORE, AFTER, fake_cost)

        def expect(name, got, want):
            if got != want:
                raise SystemExit(f"FAIL df-compare {name}: got {got!r}, want {want!r}")

        expect("repos scanned: another person's repo is left out", r["repos_scanned"], 5)
        expect("owner messages per merged PR, before: no PRs in that span", r["before"]["owner_log"]["messages_per_merged_pr"], None)
        expect("owner messages per merged PR, after", r["after"]["owner_log"]["messages_per_merged_pr"], round(3 / 8, 2))
        expect("before owner messages", r["before"]["owner_log"]["messages"], 2)
        expect("before owner minutes (one 10-minute gap)", r["before"]["owner_log"]["owner_minutes_estimated"], 10)
        expect("before to-reduce share", r["before"]["owner_log"]["to_reduce_share"], 0.5)
        expect("after sittings (two sittings an hour apart)", r["after"]["owner_log"]["sittings"], 2)
        expect("cost per day", r["after"]["cost"]["usd_per_day"], 20)
        expect("after git commits: a copied history counts once", r["after"]["git"]["commits"], 8 + 2 + 10 + 1 + 2)
        expect("after merged PRs", r["after"]["git"]["prs"], 8)
        expect("rework counted", r["after"]["git"]["rework"], 2)
        chain, plain = r["cross_project_after"]["chain"], r["cross_project_after"]["plain"]
        expect("chain group", (chain["repos"], chain["prs"]), (1, 8))
        expect("plain group (the tiny and the foreign repos are out)", (plain["repos"], plain["prs"], plain["owner_messages"]), (1, 0, 2))
        expect("revert counted", (r["after"]["git"]["reverts"], r["after"]["git"]["revert_rate"]), (1, 0.125))
        expect("PRs per 30 days", r["after"]["git"]["prs_per_30_days"], round(8 * 30 / 21))
        expect("no repo name reaches the output", any(n in json.dumps(r) + markdown(r) for n in ("chainrepo", "plainrepo", "foreign")), False)
        expect("chain owner messages per PR", chain["owner_messages_per_pr"], 0.1)
        expect("no PRs gives no ratio", plain["owner_messages_per_pr"], None)
        expect("the log's text never reaches the output", "secret text" in json.dumps(r) + markdown(r), False)
        expect("markdown has the table", "| Owner messages per active day |" in markdown(r), True)
        expect("a missing log is empty", load_hil(tmp / "none.jsonl"), [])
    print("PASS: df-compare self-test (scratch repos, a log with a bad line, a fake cost tool)")
    return 0


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--md", action="store_true")
    ap.add_argument("--roots", nargs="+", default=DEFAULT_ROOTS)
    ap.add_argument("--hil", default="~/.claude/hil/log.jsonl")
    ap.add_argument("--before", nargs=2, default=BEFORE, metavar=("FROM", "TO"))
    ap.add_argument("--after", nargs=2, default=AFTER, metavar=("FROM", "TO"))
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    result = compute(a.roots, a.hil, tuple(a.before), tuple(a.after), HERE.parent / "maint" / "cost-report.py")
    print(markdown(result) if a.md else json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
