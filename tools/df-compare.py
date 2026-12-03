#!/usr/bin/env python3
"""Compare work done with the chain (intent, plan, converge, review, loop) and without it, from local data only.

Sources: the owner time log (~/.claude/hil/log.jsonl), git history of the repos under --roots, and
maint/cost-report.py (Claude Code transcripts). Observational: the groups were not assigned at random.

  df-compare.py [--json | --md] [--roots DIR ...] [--hil FILE] [--before A B] [--after A B]
  df-compare.py --lead-time [--n 100]   hours from a PR's first commit to its merge for the newest merged PRs (gh, read only)
  df-compare.py --ready          exit 0 only when the last 200 eligible PRs have a revert share of 0.5 % or less
  df-compare.py --self-test

Standard library only. Prints counts and sources, never message text from the owner log.
"""
import argparse
import collections
import concurrent.futures
import datetime as dt
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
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
FIX_FORWARD_SUBJECT = re.compile(r"^(revert\b|fix\b|fix[(:])", re.I)  # the subject starts with it, so "review fixes" does not count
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


FOLLOW_DAYS = 7
LAST_N = 200
REVERT_LINE = 0.005


RECORD = re.compile(r"^(\w+)\t([^\t]+)\t([^\t]*)\t\x01(.*?)\x01\n?(.*)$", re.S)


def pr_identity(subject, body):
    """(number, title) of a merged PR from its commit: a squash subject `Title (#N)` or a merge `Merge pull request #N`
    whose title is the first line of the body; (None, None) when the commit is no PR."""
    m = re.search(r"\(#(\d+)\)\s*$", subject)
    if m:
        return m[1], subject[: m.start()].strip()
    m = re.match(r"Merge pull request #(\d+)", subject)
    if m:
        first = next((x.strip() for x in body.splitlines() if x.strip()), "")
        return m[1], first
    return None, None


def reverts_pr(subject, number, title):
    """A `Revert ...` subject names the PR by `#N` (not `#N` followed by more digits) or by its exact title."""
    if not REVERT_SUBJECT.search(subject):
        return False
    return bool(re.search(rf"#{number}(?!\d)", subject) or (title and re.search(rf'^revert\s+"{re.escape(title)}(?: \(#\d+\))?"', subject, re.I)))


def is_document(path):
    return path.endswith((".md", ".txt", ".html")) or path.startswith("docs/")


def fixes_forward(later, pr):
    """`later` is a fix-forward of `pr`: another PR number (a PR's own commits, or the same PR listed twice, are not a later PR),
    a title that starts with fix or revert, and a code file both changed (a document is changed by nearly every PR)."""
    return (later["number"] is not None and later["number"] != pr["number"] and bool(FIX_FORWARD_SUBJECT.search(later["title"] or later["subject"]))
            and any(not is_document(f) for f in later["files"] & pr["files"]))


def nearest_fixed(commits):
    """Indexes of the PRs that are the nearest earlier PR (within FOLLOW_DAYS, sharing a code file) of some fix-forward PR: each
    fix PR is attributed to one PR, the latest before it, so a hub file that every PR changes does not make one fix count for all."""
    hit = set()
    for j, fix in enumerate(commits):
        for i in range(j - 1, -1, -1):
            if commits[i]["when"] < fix["when"] - dt.timedelta(days=FOLLOW_DAYS):
                break
            if commits[i]["number"] is not None and fixes_forward(fix, commits[i]):
                hit.add(i)
                break
    return hit


def repo_prs(repo, span, today, seen):
    """One dict per merged PR of `span` (date, followed_fix, followed_revert, eligible). followed_revert: within
    FOLLOW_DAYS a commit `Revert ...` names the PR (`#N`, or its title). followed_fix is a heuristic and noisy: a
    commit whose subject says fix or revert changes a file the PR changed. A PR younger than FOLLOW_DAYS at `today` is
    not eligible. A commit in `seen` is not read again."""
    until = f"--until={(dt.date.fromisoformat(span[1]) + dt.timedelta(days=FOLLOW_DAYS)).isoformat()}T23:59:59Z"
    since, fmt = f"--since={span[0]}T00:00:00Z", "--format=%x02%H%x09%aI%x09%s%x09%x01%b%x01"
    commits = []
    for args in (("--all", "--no-merges"), ("--first-parent", "-m", "--merges")):  # commits, and the PRs merged by a merge commit
        for record in git(repo, "log", *args, since, until, "--name-only", fmt).split("\x02"):
            m = RECORD.match(record)
            if not m:
                continue
            _, when, subject, body, files = m.groups()
            if (when, subject) in seen:
                continue
            seen.add((when, subject))
            number, title = pr_identity(subject, body)
            commits.append({"when": dt.datetime.fromisoformat(when), "subject": subject, "number": number, "title": title,
                            "files": {f.strip() for f in files.splitlines() if f.strip()}})
    commits.sort(key=lambda c: c["when"])
    prs, nearest = [], nearest_fixed(commits)
    for i, pr in enumerate(commits):
        day = pr["when"].date().isoformat()
        if pr["number"] is None or not in_span(day, span):
            continue
        horizon = pr["when"] + dt.timedelta(days=FOLLOW_DAYS)
        fix = revert = fix_pr = False
        fix_hours = None
        for later in commits[i + 1:]:
            if later["when"] > horizon:
                break
            if later["files"] & pr["files"]:
                fix = fix or bool(REWORK_SUBJECT.search(later["subject"]))
            # a fix-forward: a later PR (another number: a PR's own commits, or the same PR listed twice, are not a later PR) whose title starts with fix
            # or revert and that changes a code file this PR changed (a document is changed by nearly every PR)
            if fixes_forward(later, pr):
                if not fix_pr:
                    fix_hours = round((later["when"] - pr["when"]).total_seconds() / 3600, 2)
                fix_pr = True
            if reverts_pr(later["subject"], pr["number"], pr["title"]):
                revert = True
        prs.append({"date": day, "followed_fix": fix, "followed_fix_pr": fix_pr, "followed_fix_nearest": i in nearest, "fix_hours": fix_hours, "followed_revert": revert, "eligible": horizon.date() <= today,
                    "number": pr["number"], "merged": pr["when"]})
    return prs


def follow_summary(prs):
    eligible = [p for p in prs if p["eligible"]]
    fixed, reverted = sum(p["followed_fix"] for p in eligible), sum(p["followed_revert"] for p in eligible)
    fix_prs = sum(p["followed_fix_pr"] for p in eligible)
    return {"merged_prs": len(prs), "reverted_before_eligible": sum(p["followed_revert"] for p in prs if not p["eligible"]), "eligible_prs": len(eligible), "followed_by_possible_fix": fixed, "followed_by_fix_pr": fix_prs, "followed_by_nearest_fix": sum(p["followed_fix_nearest"] for p in eligible), "followed_by_revert": reverted,
            "possible_fix_share": round(fixed / len(eligible), 4) if eligible else None,
            "fix_pr_share": round(fix_prs / len(eligible), 4) if eligible else None,
            "nearest_fix_share": round(sum(p["followed_fix_nearest"] for p in eligible) / len(eligible), 4) if eligible else None,
            "revert_share": round(reverted / len(eligible), 4) if eligible else None}


def fix_forward_spread(per_repo):
    """Where the fix-forwards come from (counts only, no repo name): `per_repo` is one list of PRs per repo. The share of all
    fix-forwards held by the repo with most of them, the share of eligible PRs followed by a fix-forward without that repo,
    and how fast the fixes came (share within 24 hours, median hours; nearest rank, as the lead time)."""
    counted = [[p for p in prs if p["eligible"]] for prs in per_repo]
    fixes = [sum(p["followed_fix_pr"] for p in prs) for prs in counted]
    total, eligible = sum(fixes), sum(len(prs) for prs in counted)
    hours = sorted(p["fix_hours"] for prs in counted for p in prs if p["followed_fix_pr"] and p["fix_hours"] is not None)
    if not total:
        return {"repos_with_fix_forward": 0, "top_repo_share_of_fix_forwards": None, "share_without_top_repo": None, "within_24h_share": None, "median_hours": None}
    top = max(range(len(counted)), key=lambda i: (fixes[i], len(counted[i])))  # a tie goes to the repo with more eligible PRs
    rest = eligible - len(counted[top])
    return {"repos_with_fix_forward": sum(1 for f in fixes if f), "top_repo_share_of_fix_forwards": round(fixes[top] / total, 4),
            "share_without_top_repo": round((total - fixes[top]) / rest, 4) if rest else None,
            "within_24h_share": round(sum(h <= 24 for h in hours) / len(hours), 4) if hours else None,
            "median_hours": percentile(hours, 0.5) if hours else None}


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


REVIEW_ROLES = ("reviewer", "hard-reviewer")


def reviewer_share(span, cost_tool):
    """Share of spend and of output tokens that goes to the reviewer roles, out of every role including the main session
    (a lower bound on verification: the main session verifies too). Blank when there is no data or the total is zero."""
    p = subprocess.run([sys.executable, str(cost_tool), "--by", "role", "--json", "--since", span[0], "--until", span[1]],
                       capture_output=True, text=True)
    try:
        groups = json.loads(p.stdout)["groups"]
        rev = [g for g in groups if g["keys"]["role"] in REVIEW_ROLES]
        out, rev_out = sum(g["output"] for g in groups), sum(g["output"] for g in rev)
    except (ValueError, KeyError, TypeError):
        return {"reviewer_roles": list(REVIEW_ROLES), "usd_share": None, "output_token_share": None}
    usd_values = [g.get("usd") for g in groups]
    priced = all(isinstance(v, (int, float)) for v in usd_values)  # a role on a model with no price makes the USD share unknown
    usd = sum(usd_values) if priced else 0
    rev_usd = sum(g["usd"] for g in rev) if priced else 0
    return {"reviewer_roles": list(REVIEW_ROLES), "usd_share": round(rev_usd / usd, 3) if usd else None,
            "output_token_share": round(rev_out / out, 3) if out else None}


GITHUB_REMOTE = re.compile(r"github\.com[:/]([\w.-]+)/([\w.-]+?)(?:\.git)?/?$")


def percentile(values, q):
    """Nearest rank: the smallest value with at least q of the values at or below it."""
    ordered = sorted(values)
    return ordered[max(0, math.ceil(len(ordered) * q) - 1)] if ordered else None


def gh_json(gh, repo, endpoint, jq, timeout=20):
    p = subprocess.run([gh, "api", endpoint, "--jq", jq], cwd=repo, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL)
    return p.stdout.strip() if p.returncode == 0 else None


def pr_hours(gh, repo, slug, number, deadline=None):
    """Hours from the authored date of a PR's first commit to its merge, None when the API cannot say, "late" when the
    deadline (time.monotonic()) passed before a request could start."""
    try:
        merged = gh_json(gh, repo, f"repos/{slug}/pulls/{number}", ".merged_at // empty")
        if deadline is not None and time.monotonic() > deadline:
            return "late"
        first = gh_json(gh, repo, f"repos/{slug}/pulls/{number}/commits?per_page=100", "[.[].commit.author.date] | min // empty")
        if not merged or not first:
            return None
        hours = (dt.datetime.fromisoformat(merged.replace("Z", "+00:00")) - dt.datetime.fromisoformat(first.replace("Z", "+00:00"))).total_seconds() / 3600
        return hours if hours >= 0 else None
    except (ValueError, OSError, subprocess.TimeoutExpired):
        return None


def lead_time(repos, n=100, today=None, gh=None, budget=300, workers=4, days=120):
    """Lead time of the `n` most recently merged PRs, across the repos with a GitHub remote. (exit code, result dict)"""
    gh = gh or shutil.which("gh")
    if not gh:
        return 2, {"error": "gh is not installed"}
    today = today or dt.datetime.now(dt.timezone.utc).date()
    span = ((today - dt.timedelta(days=days)).isoformat(), today.isoformat())
    first_repo = next(iter(repos), None)
    if first_repo is not None:
        try:
            signed_in = subprocess.run([gh, "auth", "status"], cwd=first_repo, capture_output=True, stdin=subprocess.DEVNULL, timeout=20).returncode == 0
        except (subprocess.TimeoutExpired, OSError):
            signed_in = False
        if not signed_in:
            return 2, {"error": "gh is not signed in"}
    candidates, skipped, seen, listed = [], 0, set(), set()
    for repo in repos:
        m = GITHUB_REMOTE.search(git(repo, "remote", "get-url", "origin").strip())
        if not m:
            skipped += 1
            continue
        for pr in repo_prs(repo, span, today, seen):
            if (m[1].lower(), m[2].lower(), pr["number"]) in listed:  # a PR seen through two commits or two clones counts once
                continue
            listed.add((m[1].lower(), m[2].lower(), pr["number"]))
            candidates.append((pr["merged"], repo, f"{m[1]}/{m[2]}", pr["number"]))
    candidates.sort(key=lambda c: c[0], reverse=True)
    chosen = candidates[:n]
    started = time.monotonic()

    def one(c):
        if time.monotonic() - started > budget:
            return "late"
        return pr_hours(gh, c[1], c[2], c[3], started + budget)

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(one, chosen))
    hours = [h for h in results if isinstance(h, float)]
    out = {"asked": n, "candidates": len(candidates), "measured": len(hours), "not_read": sum(1 for h in results if h is None),
           "not_started_in_time": sum(1 for h in results if h == "late"), "repos_skipped": skipped,
           "median_hours": round(percentile(hours, 0.5), 2) if hours else None,
           "p90_hours": round(percentile(hours, 0.9), 2) if hours else None}
    return (0 if hours else 1), out


def lead_time_line(code, r):
    if code == 2:
        return f"not run: {r['error']}"
    return (f"lead time (first commit authored to merge), {r['measured']} of {r['asked']} asked PRs measured, {r['not_read']} not read, "
            f"{r['not_started_in_time']} not started in time, {r['repos_skipped']} repos skipped: median "
            f"{r['median_hours']} h, 90th percentile {r['p90_hours']} h" if code == 0 else f"no PR could be measured ({r['not_read']} not read, {r['repos_skipped']} repos skipped)")


def compute(roots, hil_path, before, after, cost_tool, today=None):
    today = today or dt.datetime.now(dt.timezone.utc).date()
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
        seen_follow = set()
        per_repo = [repo_prs(r, span, today, seen_follow) for r in repos]
        follow = follow_summary([p for prs in per_repo for p in prs])
        follow["fix_forward_spread"] = fix_forward_spread(per_repo)
        result[name] = {"owner_log": log, "cost": {**cost_by_day(span, cost_tool), "verification_lower_bound": reviewer_share(span, cost_tool)},
                        "git": rates(t, max(1, sum(p["active_days"] for p in per)), days_in(span)), "after_merge_7_days": follow}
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
    seen_all = set()
    every = sorted((p for r in repos for p in repo_prs(r, (before[0], today.isoformat()), today, seen_all) if p["eligible"]), key=lambda p: p["date"])
    last = follow_summary(every[-LAST_N:])
    last.pop("reverted_before_eligible")  # every PR here is eligible
    last["line"] = REVERT_LINE
    last["within_line"] = None if last["revert_share"] is None or len(every) < LAST_N else last["revert_share"] <= REVERT_LINE
    last["enough_prs"] = len(every) >= LAST_N
    result["last_200_eligible_prs"] = last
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
             row("Merged PRs per 30 days", lambda x: x["git"]["prs_per_30_days"]),
             row("PRs followed within 7 days by a fix or revert on the same files (noisy heuristic)", lambda x: x["after_merge_7_days"]["possible_fix_share"]),
             row("PRs reverted within 7 days (a `Revert` commit names the PR)", lambda x: x["after_merge_7_days"]["revert_share"]), "",
             "| After period: group | Repos | Commits | PRs | PRs per active repo-day | Rework share | Owner messages per PR |", "|---|---|---|---|---|---|---|"]
    for g, label in (("chain", f"chain (>= {CHAIN_MIN_INTENTS} intents)"), ("plain", f"no chain (<= {PLAIN_MAX_INTENTS} intents)")):
        c = r["cross_project_after"][g]
        lines.append(f"| {label} | {c['repos']} | {c.get('commits', 0)} | {c.get('prs', 0)} | {c['prs_per_active_day']} | {c['rework_share']} | {c['owner_messages_per_pr']} |")
    vb = r["after"]["cost"].get("verification_lower_bound") or {}
    lines += ["", f"Reviewer roles ({', '.join(vb.get('reviewer_roles', []))}) in the after period: {vb.get('usd_share')} of spend (USD) and {vb.get('output_token_share')} of output tokens, out of every role including the main session. A lower bound on verification: the main session verifies too, and the talk's 70 % is not comparable."]
    if r.get("lead_time"):
        lt = r["lead_time"]
        lines += [lead_time_line(lt["exit"], lt) + " (source: GitHub through gh, read only; the first commit's authored date)."]
    for name in ("before", "after"):
        sp = r[name]["after_merge_7_days"].get("fix_forward_spread")
        if sp and sp["top_repo_share_of_fix_forwards"] is not None:
            rest = "blank (one repo)" if sp["share_without_top_repo"] is None else f"{sp['share_without_top_repo']:.1%}"
            lines += ["", f"Fix-forwards, {name} period: {sp['repos_with_fix_forward']} repos have one; the repo with most holds {sp['top_repo_share_of_fix_forwards']:.1%} of them; "
                          f"without it the share of PRs followed by one is {rest}; {sp['within_24h_share']:.1%} came within 24 hours (median {sp['median_hours']} h). Counts only; no repo is named."]
    last = r["last_200_eligible_prs"]
    lines += ["", f"Last {LAST_N} eligible PRs (merged at least {FOLLOW_DAYS} days ago): {last['eligible_prs']} counted, "
                  f"{last['followed_by_revert']} followed by a revert (share {last['revert_share']}) against the {REVERT_LINE:.1%} line; "
                  f"a later PR that fixes or reverts the same files followed {last['followed_by_fix_pr']} (share {last['fix_pr_share']}); "
                  f"any commit saying fix or revert on the same files, the PR's own review fixes included, followed {last['followed_by_possible_fix']} (share {last['possible_fix_share']}, noisy); "
                  f"PRs younger than {FOLLOW_DAYS} days are not counted"
                  + ("" if last["enough_prs"] else f"; fewer than {LAST_N} exist, so the line is not judged")]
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
        r = compute([tmp / "roots"], hil, BEFORE, AFTER, fake_cost, today=dt.date(2026, 12, 3))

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
        # post-merge follow-ups: a fix on the same file within 7 days counts, another file or a later one does not
        repo = tmp / "roots" / "follow"
        repo.mkdir()
        run = lambda *a, env=None: subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True, env=env)
        run("init", "-q", "-b", "main")
        run("config", "user.email", "t@example.com")
        run("config", "user.name", "t")
        for n, (day, subject, name) in enumerate([("2026-11-20", "Add A (#1)", "a.txt"), ("2026-11-22", "fix A", "a.txt"),
                                                  ("2026-11-20", "Add B (#2)", "b.txt"), ("2026-11-21", "fix other", "c.txt"),
                                                  ("2026-11-20", "Add C (#3)", "d.txt"), ("2026-11-29", "fix D", "d.txt"),
                                                  ("2026-11-20", "Add E (#4)", "e.txt"), ("2026-11-23", "Revert \"Add E\"", "e.txt"),
                                                  ("2026-11-24", "Revert \"Zed (#12)\"", "g.txt"),
                                                  ("2026-11-30", "Add F (#5)", "f.txt")]):
            (repo / name).write_text(f"{n}")
            run("add", ".")
            env = {"GIT_AUTHOR_DATE": f"{day}T10:00:{n:02d}Z", "GIT_COMMITTER_DATE": f"{day}T10:00:{n:02d}Z", "PATH": "/usr/bin:/bin"}
            run("commit", "-qm", subject, env=env)
        prs = repo_prs(repo, AFTER, dt.date(2026, 12, 3), set())
        expect("follow-ups: the PRs found", [p["eligible"] for p in prs], [True, True, True, True, False])
        expect("follow-ups: a fix on the same file", [p["followed_fix"] for p in prs], [True, False, False, True, False])
        expect("follow-ups: a revert on the same file", [p["followed_revert"] for p in prs], [False, False, False, True, False])
        sm = follow_summary(prs)
        expect("follow-ups: a longer title is not the same PR", (reverts_pr('Revert "Add Export (#9)"', "1", "Add E"), reverts_pr('Revert "Add E (#9)"', "1", "Add E"), reverts_pr("Revert x (#12)", "1", "T")), (False, True, False))
        expect("follow-ups: #12 in a revert is not #1", prs[0]["followed_revert"], False)
        expect("PR identity: a squash subject", pr_identity("Add A (#12)", ""), ("12", "Add A"))
        expect("PR identity: a merge commit takes its title from the body", pr_identity("Merge pull request #7 from x/y", "\nFix the thing\n"), ("7", "Fix the thing"))
        expect("PR identity: a plain commit is no PR", pr_identity("Revert \"x\"", ""), (None, None))
        expect("follow-up summary", (sm["eligible_prs"], sm["followed_by_possible_fix"], sm["followed_by_revert"], sm["revert_share"]), (4, 2, 1, 0.25))
        # lead time (CPB-28): a fake gh, one repo with a GitHub remote and one without
        lt = tmp / "lt-root" / "lt"
        lt.mkdir(parents=True)
        lrun = lambda *x, env=None: subprocess.run(["git", "-C", str(lt), *x], check=True, capture_output=True, env=env)
        lrun("init", "-q", "-b", "main")
        lrun("config", "user.email", "t@example.com")
        lrun("config", "user.name", "t")
        lrun("remote", "add", "origin", "https://github.com/0xdchu/widgets.git")
        for n, (day, subject) in enumerate([("2026-11-28", "A (#1)"), ("2026-11-29", "B (#2)"), ("2026-11-30", "C (#3)"), ("2026-12-01", "D (#4)")]):
            (lt / f"f{n}.txt").write_text(str(n))
            lrun("add", ".")
            lrun("commit", "-qm", subject, env={"GIT_AUTHOR_DATE": f"{day}T10:00:00Z", "GIT_COMMITTER_DATE": f"{day}T10:00:00Z", "PATH": "/usr/bin:/bin"})
        (lt / "f9.txt").write_text("9")  # the same PR on a second commit, authored 7 s later: it must be listed once
        lrun("add", ".")
        lrun("commit", "-qm", "D again (#4)", env={"GIT_AUTHOR_DATE": "2026-12-01T10:00:07Z", "GIT_COMMITTER_DATE": "2026-12-01T10:00:07Z", "PATH": "/usr/bin:/bin"})
        norem = tmp / "lt-root" / "norem"
        norem.mkdir()
        subprocess.run(["git", "-C", str(norem), "init", "-q", "-b", "main"], check=True, capture_output=True)
        fakebin = tmp / "fakebin"
        fakebin.mkdir()
        (fakebin / "gh").write_text("""#!%s
import sys
a = sys.argv[1:]
ep = a[1]
data = {"repos/0xdchu/widgets/pulls/1": "2026-12-01T10:00:00Z", "repos/0xdchu/widgets/pulls/1/commits?per_page=100": "2026-12-01T04:00:00Z",
        "repos/0xdchu/widgets/pulls/2": "2026-12-01T12:00:00Z", "repos/0xdchu/widgets/pulls/2/commits?per_page=100": "2026-11-30T12:00:00Z",
        "repos/0xdchu/widgets/pulls/4": "", "repos/0xdchu/widgets/pulls/4/commits?per_page=100": "2026-11-30T12:00:00Z"}
if a[:2] == ["auth", "status"]:
    import os
    sys.exit(1 if os.environ.get("FAKE_GH_SIGNED_OUT") else 0)
if ep not in data:
    sys.exit(1)
print(data[ep])
""" % sys.executable)
        (fakebin / "gh").chmod(0o755)
        day3 = dt.date(2026, 12, 3)
        code, res = lead_time([lt, norem], n=100, today=day3, gh=str(fakebin / "gh"))
        expect("lead time: two measured, two not read, one repo skipped", (code, res["measured"], res["not_read"], res["repos_skipped"]), (0, 2, 2, 1))
        expect("lead time: median and 90th percentile (nearest rank)", (res["median_hours"], res["p90_hours"]), (6.0, 24.0))
        expect("lead time: no repo or remote name in the output", ("0xdchu" in json.dumps(res) + lead_time_line(code, res)) or ("widgets" in json.dumps(res)), False)
        code, res = lead_time([lt], n=2, today=day3, gh=str(fakebin / "gh"))
        expect("lead time: only the newest N are asked", (code, res["asked"], res["measured"]), (1, 2, 0))
        os.environ["FAKE_GH_SIGNED_OUT"] = "1"
        try:
            code, res = lead_time([lt], today=day3, gh=str(fakebin / "gh"))
        finally:
            del os.environ["FAKE_GH_SIGNED_OUT"]
        expect("lead time: a gh that is not signed in is exit 2, not 100 PRs not read", (code, "not signed in" in lead_time_line(code, res)), (2, True))
        code, res = lead_time([lt], today=day3, gh=str(fakebin / "gh"), budget=-1)
        expect("lead time: past the budget no request starts and the summary says so", (code, res["measured"], res["not_started_in_time"] + res["not_read"]), (1, 0, 4))
        expect("lead time: a PR on two commits is listed once", lead_time([lt, lt], today=day3, gh=str(fakebin / "gh"))[1]["candidates"], 4)
        bad = subprocess.run([sys.executable, __file__, "--lead-time", "--n", "-1", "--roots", str(tmp / "lt-root")], capture_output=True, text=True)
        expect("lead time: --n below 1 is refused", bad.returncode != 0, True)
        old_path = os.environ.get("PATH", "")
        os.environ["PATH"] = str(tmp / "nowhere")
        try:
            code, res = lead_time([lt], today=day3)
        finally:
            os.environ["PATH"] = old_path
        expect("lead time: no gh is exit 2", (code, "not run" in lead_time_line(code, res)), (2, True))
        expect("percentile: nearest rank", (percentile([1, 2, 3, 4], 0.5), percentile([1, 2, 3, 4], 0.9), percentile([], 0.5)), (2, 4, None))
        cli = subprocess.run([sys.executable, __file__, "--lead-time", "--roots", str(tmp / "lt-root")], capture_output=True, text=True,
                             env={**os.environ, "PATH": f"{fakebin}:{os.environ.get('PATH', '')}"})
        expect("lead time: the command line prints the line", (cli.returncode, "lead time (first commit authored to merge), 2 of 100" in cli.stdout), (0, True))
        # reviewer share of spend
        costbin = tmp / "cost.py"
        costbin.write_text("import json\nprint(json.dumps({'groups': [{'keys': {'role': 'main'}, 'usd': 70.0, 'output': 700}, {'keys': {'role': 'reviewer'}, 'usd': 20.0, 'output': 200}, {'keys': {'role': 'hard-reviewer'}, 'usd': 10.0, 'output': 100}]}))\n")
        expect("reviewer share: usd and output tokens", (lambda s: (s["usd_share"], s["output_token_share"]))(reviewer_share(("a", "b"), costbin)), (0.3, 0.3))
        costbin.write_text("print('not json')\n")
        expect("reviewer share: no data is blank, never zero", (lambda s: (s["usd_share"], s["output_token_share"]))(reviewer_share(("a", "b"), costbin)), (None, None))
        costbin.write_text("import json\nprint(json.dumps({'groups': []}))\n")
        costbin.write_text("import json\nprint(json.dumps({'groups': [{'keys': {'role': 'main'}, 'usd': None, 'output': 800}, {'keys': {'role': 'reviewer'}, 'usd': 5.0, 'output': 200}]}))\n")
        expect("reviewer share: an unpriced role blanks the USD share only", (lambda s: (s["usd_share"], s["output_token_share"]))(reviewer_share(("a", "b"), costbin)), (None, 0.2))
        costbin.write_text("import json\nprint(json.dumps({'groups': []}))\n")
        expect("reviewer share: a zero total is blank", reviewer_share(("a", "b"), costbin)["usd_share"], None)
        ff = tmp / "roots" / "fixfwd"
        ff.mkdir()
        frun = lambda *a, env=None: subprocess.run(["git", "-C", str(ff), *a], check=True, capture_output=True, env=env)
        frun("init", "-q", "-b", "main")
        frun("config", "user.email", "t@example.com")
        frun("config", "user.name", "t")
        for n, (day, subject, name) in enumerate([("2026-11-20", "Add H (#1)", "h.py"), ("2026-11-20", "fix H review", "h.py"), ("2026-11-21", "fix(h): H again (#2)", "h.py"),
                                                  ("2026-11-20", "Add A (#3)", "a.py"), ("2026-11-21", "fix A review", "a.py"),
                                                  ("2026-11-20", "Add J (#5)", "j.py"), ("2026-11-21", "Apply fix to J (#6)", "j.py"),
                                                  ("2026-11-20", "Add K (#7)", "k.md"), ("2026-11-21", "fix K (#8)", "k.md"),
                                                  ("2026-11-30", "Add Y (#9)", "y.py"), ("2026-12-01", "fix Y (#10)", "y.py"),
                                                  ("2026-11-20", "fix: Z (#11)", "z.py"), ("2026-11-21", "fix: Z again (#11)", "z.py"),
                                                  ("2026-11-23", "fix: H third (#14)", "h.py"),
                                                  ("2026-11-20", "Add W1 (#30)", "w.py"), ("2026-11-21", "Add W2 (#31)", "w.py"), ("2026-11-22", "fix: W (#32)", "w.py"),
                                                  ("2026-11-13", "Add V (#40)", "v.py"), ("2026-11-22", "fix: V nine days later (#41)", "v.py"),
                                                  ("2026-11-13", "Add U (#42)", "u.py"), ("2026-11-19", "fix: U six days later (#43)", "u.py"),
                                                  ("2026-11-13", "Add T (#44)", "t.py"), ("2026-11-20", "fix: T seven days and a second later (#45)", "t.py"),
                                                  ("2026-11-20", "fix: S one second inside seven days (#47)", "s.py"), ("2026-11-13", "Add S (#46)", "s.py")]):
            (ff / name).write_text(f"{n}")
            frun("add", ".")
            frun("commit", "-qm", subject, env={"GIT_AUTHOR_DATE": f"{day}T10:00:{n:02d}Z", "GIT_COMMITTER_DATE": f"{day}T10:00:{n:02d}Z", "PATH": "/usr/bin:/bin"})
        mdate = lambda n: {"GIT_AUTHOR_DATE": f"2026-11-22T10:00:{n:02d}Z", "GIT_COMMITTER_DATE": f"2026-11-22T10:00:{n:02d}Z", "PATH": "/usr/bin:/bin"}
        (ff / "m.py").write_text("m0")
        frun("add", ".")
        frun("commit", "-qm", "Add M (#20)", env=mdate(40))
        frun("checkout", "-q", "-b", "mfix")
        (ff / "m.py").write_text("m1")
        frun("commit", "-qam", "wip", env=mdate(41))
        frun("checkout", "-q", "main")
        frun("merge", "--no-ff", "-q", "mfix", "-m", "Merge pull request #21 from x/mfix", "-m", "fix M", env=mdate(42))
        for subject, day in (("Add R (#48)", "2026-11-13"), ("fix: R exactly seven days later (#49)", "2026-11-20")):
            (ff / "r.py").write_text(subject)
            frun("add", ".")
            frun("commit", "-qm", subject, env={"GIT_AUTHOR_DATE": f"{day}T11:00:00Z", "GIT_COMMITTER_DATE": f"{day}T11:00:00Z", "PATH": "/usr/bin:/bin"})
        fall = repo_prs(ff, AFTER, dt.date(2026, 12, 3), set())
        fprs = {p["number"]: p["followed_fix_pr"] for p in fall}
        expect("fix-forward: the same PR number twice is not a later PR", [p["followed_fix_pr"] for p in fall if p["number"] == "11"], [False, False])
        expect("fix-forward: a later PR fixing the same code file counts", fprs["1"], True)
        expect("fix-forward: a PR merged by a merge commit counts by its title (the first line of the body)", fprs["20"], True)
        expect("fix-forward: the PR's own unnumbered review fix does not", fprs["3"], False)
        nearest = {p["number"]: p["followed_fix_nearest"] for p in fall}
        expect("fix-forward: one fix PR follows both earlier PRs on its file, but is attributed to the nearest one only", (fprs["30"], fprs["31"], nearest["30"], nearest["31"]), (True, True, False, True))
        expect("fix-forward: the nearest-attributed count is the PRs that are the nearest of some fix", (follow_summary(fall)["followed_by_nearest_fix"], follow_summary(fall)["nearest_fix_share"]), (7, round(7 / 25, 4)))
        expect("fix-forward: a fix nine days later credits nobody, one six days later does", (nearest["40"], fprs["40"], nearest["42"], fprs["42"]), (False, False, True, True))
        expect("fix-forward: a fix exactly seven days later still counts, in both counts", (nearest["48"], fprs["48"]), (True, True))
        expect("fix-forward: the window is seven days, a second outside credits nobody and a second inside does", (nearest["44"], fprs["44"], nearest["46"], fprs["46"]), (False, False, True, True))
        expect("fix-forward: no eligible PR gives a blank nearest share, never zero", follow_summary([])["nearest_fix_share"], None)
        expect("fix-forward: hours to the first fix-forward, blank when none", ({p["number"]: p["fix_hours"] for p in fall}["1"], {p["number"]: p["fix_hours"] for p in fall}["3"]), (24.0, None))
        expect("fix-forward: a title that does not start with fix does not", fprs["5"], False)
        expect("fix-forward: a fix to a document does not", fprs["7"], False)
        expect("fix-forward: the share counts eligible PRs only (a young PR is out)", (follow_summary(fall)["followed_by_fix_pr"], follow_summary(fall)["eligible_prs"]), (8, 25))
        mk = lambda fix, hours=None, eligible=True: {"eligible": eligible, "followed_fix_pr": fix, "fix_hours": hours}
        spread = fix_forward_spread([[mk(True, 1), mk(True, 2), mk(True, 24), mk(True, 30), mk(False)], [mk(True, 5), mk(False), mk(False), mk(False)],
                                     [mk(False), mk(False)], [mk(True, 1, eligible=False)]])
        expect("fix-forward spread: counts, top repo, rest and speed", (spread["repos_with_fix_forward"], spread["top_repo_share_of_fix_forwards"], spread["share_without_top_repo"], spread["within_24h_share"], spread["median_hours"]), (2, 0.8, 0.1667, 0.8, 5))
        expect("fix-forward spread: none gives blanks, never zero (the repo count is 0)", fix_forward_spread([[mk(False)]]), {"repos_with_fix_forward": 0, "top_repo_share_of_fix_forwards": None, "share_without_top_repo": None, "within_24h_share": None, "median_hours": None})
        expect("fix-forward spread: the median is the nearest rank, not the upper middle", fix_forward_spread([[mk(True, 1), mk(True, 2), mk(True, 3), mk(True, 4)]])["median_hours"], 2)
        expect("fix-forward spread: a tie goes to the repo with more eligible PRs, whatever the order", (fix_forward_spread([[mk(True, 1), mk(False)], [mk(True, 1), mk(False), mk(False), mk(False)]])["share_without_top_repo"], fix_forward_spread([[mk(True, 1), mk(False), mk(False), mk(False)], [mk(True, 1), mk(False)]])["share_without_top_repo"]), (0.5, 0.5))
        expect("fix-forward spread: the report line shows percentages and a blank for one repo", ("without it the share of PRs followed by one is blank (one repo)" in markdown({**r, "after": {**r["after"], "after_merge_7_days": {**r["after"]["after_merge_7_days"], "fix_forward_spread": fix_forward_spread([[mk(True, 1)]])}}}), "6.9%" in markdown({**r, "after": {**r["after"], "after_merge_7_days": {**r["after"]["after_merge_7_days"], "fix_forward_spread": {**spread, "share_without_top_repo": 0.0691}}}})), (True, True))
        expect("fix-forward spread: only the top repo leaves the rest blank", fix_forward_spread([[mk(True, 1)]])["share_without_top_repo"], None)
        expect("fix-forward spread: reaches the report without a repo name", "fix_forward_spread" in json.dumps(r["after"]["after_merge_7_days"]), True)
        def fake(n, reverted, repos=1):
            return {"repos_scanned": repos, "last_200_eligible_prs": {"eligible_prs": n, "followed_by_revert": reverted, "followed_by_fix_pr": 3, "fix_pr_share": 0.015, "followed_by_nearest_fix": 2, "nearest_fix_share": 0.01,
                    "revert_share": (reverted / n if n else None), "enough_prs": n >= LAST_N}}
        expect("fix-forward: the READY line shows the count and says it is not a gate", ("shown, not gated" in ready(fake(200, 0))[1], "1.5%" in ready(fake(200, 0))[1]), (True, True))
        expect("fix-forward: the ready line shows the nearest count and calls the first one the generous bound", ("the generous bound; attributed to the nearest earlier PR only 2, share 1.0%" in ready(fake(200, 0))[1]), True)
        expect("ready: 200 PRs, none reverted", ready(fake(200, 0))[0], 0)
        expect("ready: 200 PRs, 1 reverted is exactly 0.5 %", ready(fake(200, 1))[0], 0)
        expect("ready: 200 PRs, 2 reverted is above the line", ready(fake(200, 2))[0], 1)
        expect("fix-forward: every ready line carries the share", all("shown, not gated" in ready(fake(n, r))[1] for n, r in ((200, 0), (200, 5), (199, 0))), True)
        expect("ready: 199 PRs is not enough", (ready(fake(199, 0))[0], "not enough PRs" in ready(fake(199, 0))[1]), (1, True))
        expect("ready: no merged PRs", ready(fake(0, 0))[0], 1)
        empty = tmp / "empty-root"
        empty.mkdir()
        cli = subprocess.run([sys.executable, __file__, "--ready", "--roots", str(empty), "--hil", str(tmp / "none.jsonl")], capture_output=True, text=True)
        expect("ready: the command line with no repo is exit 2", (cli.returncode, "no repo" in cli.stdout), (2, True))
        expect("ready: no repo scanned", ready(fake(200, 0, repos=0))[0], 2)
        expect("last 200: too few PRs to judge", (r["last_200_eligible_prs"]["enough_prs"], r["last_200_eligible_prs"]["within_line"]), (False, None))
        expect("last 200: the markdown says so", "fewer than 200 exist" in markdown(r), True)
        expect("a missing log is empty", load_hil(tmp / "none.jsonl"), [])
    print("PASS: df-compare self-test (scratch repos, a log with a bad line, a fake cost tool)")
    return 0


def ready(result):
    """(exit code, one line): ready only with at least LAST_N eligible PRs and a revert share (a `Revert` naming the PR
    within FOLLOW_DAYS) of REVERT_LINE or less over the last LAST_N of them. A report, never a gate."""
    last = result["last_200_eligible_prs"]
    if not result.get("repos_scanned"):
        return 2, "cannot run: no repo was scanned"
    counted = f"{last['eligible_prs']} eligible PRs counted, {last['followed_by_revert']} reverted within {FOLLOW_DAYS} days"
    fixfwd = f"a later PR fixing or reverting the same files followed {last['followed_by_fix_pr']} of them (share {last['fix_pr_share']:.1%}, the generous bound; attributed to the nearest earlier PR only {last['followed_by_nearest_fix']}, share {last['nearest_fix_share']:.1%}; shown, not gated)" if last.get("fix_pr_share") is not None else "fix-forward share blank"
    if not last["enough_prs"]:
        return 1, f"NOT READY: not enough PRs ({counted}; {LAST_N} needed); {fixfwd}"
    share = last["revert_share"]
    if share > REVERT_LINE:
        return 1, f"NOT READY: {counted}, share {share:.2%} is above {REVERT_LINE:.1%}; {fixfwd}"
    return 0, f"READY: {counted}, share {share:.2%} is at or below {REVERT_LINE:.1%} (the gate counts a Revert that names the PR); {fixfwd}"


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--md", action="store_true")
    ap.add_argument("--roots", nargs="+", default=DEFAULT_ROOTS)
    ap.add_argument("--hil", default="~/.claude/hil/log.jsonl")
    ap.add_argument("--before", nargs=2, default=BEFORE, metavar=("FROM", "TO"))
    ap.add_argument("--after", nargs=2, default=AFTER, metavar=("FROM", "TO"))
    ap.add_argument("--ready", action="store_true", help="exit 0 when the last 200 eligible PRs have a revert share of 0.5 %% or less")
    ap.add_argument("--lead-time", action="store_true", help="hours from a PR's first commit to its merge, for the newest merged PRs (reads GitHub through gh)")
    ap.add_argument("--n", type=lambda s: int(s) if int(s) >= 1 else sys.exit("--n must be 1 or more"), default=100, help="how many merged PRs --lead-time takes (default 100)")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    if a.lead_time and not (a.json or a.md or a.ready):
        code, lt = lead_time(find_repos(a.roots), a.n)
        print(lead_time_line(code, lt))
        return code
    result = compute(a.roots, a.hil, tuple(a.before), tuple(a.after), HERE.parent / "maint" / "cost-report.py")
    if a.lead_time:
        code, lt = lead_time(find_repos(a.roots), a.n)
        result["lead_time"] = {"exit": code, **lt}
    if a.ready:
        code, line = ready(result)
        print(line)
        return code
    print(markdown(result) if a.md else json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
