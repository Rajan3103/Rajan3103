#!/usr/bin/env python3
"""
Draws the "Live Telemetry" cards for the profile README.

It asks the GitHub GraphQL API for your public profile data (stats,
languages, latest commits, contribution calendar) and writes two amber
terminal-style SVGs: the terminal card, and a contribution-streak card
(streak.svg, next to the terminal card).

Run by .github/workflows/profile-cards.yml every day.

    GITHUB_TOKEN=... USERNAME=Rajan3103 python3 terminal_card.py profile/terminal.svg
    python3 terminal_card.py --sample out.svg      # draw with fake data (no token)
"""
import datetime as dt
import json
import os
import sys
import urllib.request
from xml.sax.saxutils import escape

# ── Terminal Amber colours ────────────────────────────────────────────────
BG, BAR_BG, BORDER = "#000000", "#1a1400", "#3a2c00"
AMBER, SOFT, GREEN, MUTED = "#ffb000", "#ffcc66", "#00ff9c", "#7a6a3a"
FONT = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"

QUERY = """
query($login: String!) {
  user(login: $login) {
    name login createdAt
    followers { totalCount }
    pullRequests { totalCount }
    merged: pullRequests(states: MERGED) { totalCount }
    issues { totalCount }
    contributionsCollection {
      totalCommitContributions totalPullRequestReviewContributions
      contributionCalendar { totalContributions
        weeks { contributionDays { date contributionCount } } }
    }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false,
                 privacy: PUBLIC, orderBy: {field: PUSHED_AT, direction: DESC}) {
      totalCount
      nodes {
        name nameWithOwner stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name } }
        }
        defaultBranchRef { target { ... on Commit {
          history(first: 10) { nodes { messageHeadline committedDate } }
        } } }
      }
    }
  }
}
"""


def fetch(login, token):
    """Ask GitHub for the profile data (one GraphQL request)."""
    body = json.dumps({"query": QUERY, "variables": {"login": login}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql", data=body,
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.load(resp)
    if data.get("errors"):
        raise SystemExit(f"GitHub API error: {data['errors']}")
    return data["data"]["user"]


def summarise(user):
    """Turn the raw API answer into the numbers the card shows."""
    profile_repo = f"{user['login']}/{user['login']}"  # skip the README repo itself
    repos = [r for r in user["repositories"]["nodes"] if r["nameWithOwner"].lower() != profile_repo.lower()]

    # Languages: add up code size per language across all public repos.
    sizes = {}
    for r in repos:
        for e in r["languages"]["edges"]:
            sizes[e["node"]["name"]] = sizes.get(e["node"]["name"], 0) + e["size"]
    total = sum(sizes.values()) or 1
    langs = sorted(sizes.items(), key=lambda kv: -kv[1])[:5]
    langs = [(name, size * 100 / total) for name, size in langs]

    # Recent activity: latest non-merge commit of the 3 most recently pushed repos.
    activity = []
    for r in repos:
        target = (r.get("defaultBranchRef") or {}).get("target") or {}
        nodes = (target.get("history") or {}).get("nodes") or []
        # Skip "Merge pull request ..." commits and show the real change instead.
        nodes = [n for n in nodes if not n["messageHeadline"].startswith("Merge ")]
        if nodes:
            when = dt.datetime.fromisoformat(nodes[0]["committedDate"].replace("Z", "+00:00"))
            activity.append((when, r["nameWithOwner"], nodes[0]["messageHeadline"]))
        if len(activity) == 3:
            break

    joined = dt.datetime.fromisoformat(user["createdAt"].replace("Z", "+00:00"))
    years = (dt.datetime.now(dt.timezone.utc) - joined).days // 365
    cc = user["contributionsCollection"]
    days = [(dt.date.fromisoformat(d["date"]), d["contributionCount"])
            for w in cc["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    return {"days": days,
        "name": user["name"] or user["login"], "login": user["login"],
        "joined": f"{years} year{'s' if years != 1 else ''} ago" if years else "this year",
        "repos": user["repositories"]["totalCount"],
        "commits": cc["totalCommitContributions"],
        "issues": user["issues"]["totalCount"],
        "followers": user["followers"]["totalCount"],
        "stars": sum(r["stargazerCount"] for r in user["repositories"]["nodes"]),
        "prs": user["pullRequests"]["totalCount"], "merged": user["merged"]["totalCount"],
        "reviews": cc["totalPullRequestReviewContributions"],
        "langs": langs, "activity": activity,
    }


SAMPLE = {
    "name": "Karthig Rajan S", "login": "Rajan3103", "joined": "2 years ago",
    "repos": 14, "commits": 175, "issues": 0, "followers": 18, "stars": 0,
    "prs": 10, "merged": 9, "reviews": 3,
    "langs": [("Python", 61.98), ("TypeScript", 17.43), ("Java", 10.23), ("JavaScript", 7.13), ("CSS", 2.71)],
    "activity": [
        (dt.datetime(2026, 11, 2), "Rajan3103/Doc_Drift", "Add Gemini retry back-off & a much longer message to test cutting"),
        (dt.datetime(2026, 10, 29), "Rajan3103/nlp-log-processor-and-bug-reporter", "Tune TF-IDF features"),
        (dt.datetime(2026, 10, 25), "Rajan3103/AI-BI-Bkups", "Add <indexes> & \"quotes\""),
    ],
}


def sample_days():
    """A year of made-up contributions, for drawing without a token."""
    end, state, days = dt.date(2026, 12, 21), 7, []
    start = end - dt.timedelta(days=end.weekday() + 1 + 52 * 7)
    d = start
    while d <= end:
        state = (state * 1103515245 + 12345) & 0x7fffffff
        n = 0 if state % 10 < 4 else state % 9
        if (end - d).days < 9:
            n = 1 + state % 5
        days.append((d, n))
        d += dt.timedelta(days=1)
    return days


SAMPLE["days"] = sample_days()


def streaks(days):
    """Current streak (today may still be empty) and longest streak."""
    longest = run = 0
    best = cur = (None, None)
    start = None
    for d, n in days:
        if n:
            start = start or d
            run += 1
            if run > longest:
                longest, best = run, (start, d)
        else:
            run, start = 0, None
    current, i = 0, len(days) - 1
    if i >= 0 and days[i][1] == 0:
        i -= 1                               # today not counted until it has a contribution
    end = days[i][0] if i >= 0 else None
    while i >= 0 and days[i][1]:
        current += 1
        i -= 1
    if current:
        cur = (days[i + 1][0], end)
    return current, cur, longest, best


def title_bar(W, key, title, right):
    """Amber title bar, the same as on the other boards."""
    return (f'<rect width="{W}" height="28" fill="{AMBER}"/><rect width="92" height="28" fill="{BG}"/>'
            f'<text x="46" y="19" fill="{AMBER}" font-size="12" font-weight="bold" text-anchor="middle">{escape(key)}</text>'
            f'<text x="108" y="19" fill="{BG}" font-size="12" font-weight="bold">{escape(title)}</text>'
            f'<text x="{W - 14}" y="19" fill="{BG}" font-size="12" font-weight="bold" text-anchor="end">{escape(right)}</text>')


def render_streak(s):
    """Contribution-streak card: three stat cells and a year heatmap."""
    W = 860
    days = s["days"]
    total = sum(n for _, n in days)
    current, cur, longest, best = streaks(days)
    span = lambda r: (f'{r[0]:%b %d} – {r[1]:%b %d}' if r[0] else "no streak yet")
    out = [title_bar(W, "STK <GO>", f'CONTRIBUTION STREAK · @{s["login"].upper()}', "LAST 12 MONTHS")]
    cells = [("TOTAL CONTRIBUTIONS", f"{total:,}", f'{days[0][0]:%b %Y} – {days[-1][0]:%b %Y}' if days else "", SOFT),
             ("CURRENT STREAK", f'{current} day{"s" if current != 1 else ""}', span(cur), AMBER),
             ("LONGEST STREAK", f'{longest} day{"s" if longest != 1 else ""}', span(best), GREEN)]
    cw = W / 3
    for i, (label, value, sub, colour) in enumerate(cells):
        x = i * cw
        out.append(f'<rect x="{x:.1f}" y="28" width="{cw:.1f}" height="92" fill="{BAR_BG if i == 1 else BG}"/>')
        if i:
            out.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="28" y2="120" stroke="{BORDER}"/>')
        out.append(f'<text x="{x + 20:.1f}" y="52" fill="{MUTED}" font-size="11">{label}</text>')
        out.append(f'<text x="{x + 20:.1f}" y="88" fill="{colour}" font-size="28" font-weight="bold">{escape(value)}</text>')
        out.append(f'<text x="{x + 20:.1f}" y="108" fill="{SOFT}" font-size="11">{escape(sub)}</text>')
    if current:
        out.append(f'<circle cx="{cw * 2 - 24:.1f}" cy="47" r="5" fill="{AMBER}">'
                   '<animate attributeName="opacity" values="1;0.2;1" dur="1.6s" repeatCount="indefinite"/></circle>')
    out.append(f'<line x1="0" x2="{W}" y1="120.5" y2="120.5" stroke="{BORDER}"/>')

    # Heatmap: one column per week, Sunday at the top
    levels = ["#1a1400", "#5a4200", "#906300", "#c08400", "#ffb000"]
    peak = max([n for _, n in days] + [1])
    size, gap, y0 = 11, 3, 160
    weeks, col = [], -1
    for d, n in days:
        if col < 0 or d.weekday() == 6:
            weeks.append([])
            col += 1
        weeks[-1].append((d, n))
    x0 = (W - len(weeks) * (size + gap) + gap) / 2 + 12
    last_month = None
    for wi, week in enumerate(weeks):
        x = x0 + wi * (size + gap)
        m = week[0][0].month
        if m != last_month and week[0][0].day <= 7:
            out.append(f'<text x="{x:.1f}" y="{y0 - 10}" fill="{MUTED}" font-size="10">{week[0][0]:%b}</text>')
            last_month = m
        for d, n in week:
            row = (d.weekday() + 1) % 7
            lvl = 0 if n == 0 else min(4, 1 + int(3 * n / peak))
            out.append(f'<rect x="{x:.1f}" y="{y0 + row * (size + gap)}" width="{size}" height="{size}" rx="2" '
                       f'fill="{levels[lvl]}"/>')
    for row, label in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        out.append(f'<text x="{x0 - 8:.1f}" y="{y0 + row * (size + gap) + 10}" fill="{MUTED}" font-size="10" '
                   f'text-anchor="end">{label}</text>')
    ly = y0 + 7 * (size + gap) + 14
    lx = W - 14 - 5 * (size + gap) - 34
    out.append(f'<text x="{lx - 8}" y="{ly + 10}" fill="{MUTED}" font-size="10" text-anchor="end">LESS</text>')
    for i, c in enumerate(levels):
        out.append(f'<rect x="{lx + i * (size + gap)}" y="{ly}" width="{size}" height="{size}" rx="2" fill="{c}"/>')
    out.append(f'<text x="{lx + 5 * (size + gap) + 4}" y="{ly + 10}" fill="{MUTED}" font-size="10">MORE</text>')
    H = ly + 28
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
            f'font-family="{FONT}"><title>{escape(s["name"])} — contribution streak</title>'
            f'<rect width="{W}" height="{H}" fill="{BG}"/>' + "".join(out)
            + f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" fill="none" stroke="{BORDER}"/></svg>\n')


def cut(text, n):
    """Shorten long text so it fits in its column."""
    return text if len(text) <= n else text[: n - 1] + "…"


def render(s):
    """Build the SVG text. Every text item gets an exact x position so the
    columns line up no matter which monospace font the viewer has."""
    W, LH, X = 860, 24, 22          # width, line height, left margin
    CH = 8.4                         # approx. width of one 14px monospace character
    out, y = [], 62

    def t(x, text, color=SOFT, extra=""):
        out.append(f'<text x="{x}" y="{y}" fill="{color}"{extra}>{escape(str(text))}</text>')

    def prompt(cmd):
        user = f"{s['login'].lower()}@github"
        t(X, user, GREEN)
        t(X + CH * len(user), ":~$", AMBER)
        t(X + CH * (len(user) + 4), cmd)

    # neofetch block
    prompt("neofetch --github"); y += LH
    t(X, s["name"], AMBER); t(X + CH * (len(s["name"]) + 2), "@" + s["login"], MUTED); y += 12
    out.append(f'<line x1="{X}" x2="{X + 520}" y1="{y}" y2="{y}" stroke="{MUTED}"/>'); y += LH
    rows = [("Joined", s["joined"], "Followers", s["followers"]),
            ("Repositories", f"{s['repos']} public", "Stars", s["stars"]),
            ("Commits", f"{s['commits']} last year", "PRs", f"{s['prs']} opened · {s['merged']} merged"),
            ("Issues", f"{s['issues']} opened", "Reviews", s["reviews"])]
    for k1, v1, k2, v2 in rows:
        t(X, k1, AMBER); t(X + 150, v1); t(X + 390, k2, AMBER); t(X + 500, v2); y += LH

    # languages block
    y += LH * 0.5
    prompt(f"languages --top {len(s['langs'])}"); y += LH
    for name, pct in s["langs"]:
        t(X, name, AMBER)
        out.append(f'<rect x="{X + 120}" y="{y - 13}" width="240" height="16" fill="{BAR_BG}"/>')
        out.append(f'<rect x="{X + 120}" y="{y - 13}" width="{max(2, 240 * pct / 100):.1f}" height="16" fill="{SOFT}"/>')
        t(X + 410, f"{pct:.1f}%", SOFT, ' text-anchor="end"'); y += LH

    # activity block
    y += LH * 0.5
    prompt("git log --recent"); y += LH
    for when, repo, msg in s["activity"]:
        t(X, when.strftime("[%b %d]"), MUTED); t(X + 80, "commit", GREEN)
        t(X + 150, cut(repo.split("/")[-1], 26), SOFT); t(X + 390, cut(msg, 48)); y += LH
    if not s["activity"]:
        t(X, "no public commits yet", MUTED); y += LH

    # final prompt with a blinking cursor
    prompt("")
    cx = X + CH * (len(s["login"]) + 12)
    out.append(f'<rect x="{cx}" y="{y - 14}" width="9" height="18" fill="{AMBER}">'
               '<animate attributeName="opacity" values="1;1;0;0" dur="1.1s" repeatCount="indefinite"/></rect>')
    H = int(y + 24)

    head = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
            f'font-family="{FONT}" font-size="14">'
            f'<title>{escape(s["name"])} — GitHub terminal</title>'
            f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" fill="{BG}" stroke="{BORDER}"/>'
            + title_bar(W, "TEL <GO>", f'LIVE TELEMETRY · {s["login"].lower()}@github: ~',
                        dt.date.today().strftime("UPDATED %d %b %Y").upper()))
    return head + "".join(out) + "</svg>\n"


def main():
    args = sys.argv[1:]
    if "--sample" in args:
        args.remove("--sample")
        stats = SAMPLE
    else:
        stats = summarise(fetch(os.environ["USERNAME"], os.environ["GITHUB_TOKEN"]))
    path = args[0] if args else "profile/terminal.svg"
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(render(stats))
    streak = os.path.join(os.path.dirname(path), "streak.svg")
    with open(streak, "w", encoding="utf-8") as f:
        f.write(render_streak(stats))
    print(f"wrote {path} and {streak}")


if __name__ == "__main__":
    main()
