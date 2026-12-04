#!/usr/bin/env python3
"""
Draws the "Projects" market-watchlist board for the profile README.

Each project is a row like a stock in a watchlist (ticker, sector,
stack, last push, status). Every row is its own small SVG wrapped in a
link to the repo, because GitHub cannot click links inside one image.

Run daily by .github/workflows/profile-cards.yml, so the dates and the
ACTIVE / STABLE status stay current on their own.

    GITHUB_TOKEN=... python3 .github/scripts/projects_board.py
    python3 .github/scripts/projects_board.py --sample   # fake dates, no token

It writes assets/projects/*.svg and rewrites the README block between
<!-- PROJECTS:START --> and <!-- PROJECTS:END -->.
"""
import datetime as dt
import hashlib
import json
import math
import os
import re
import sys
import urllib.request
from xml.sax.saxutils import escape

# ── PROJECTS (edit these) ─────────────────────────────────────────────────
# repo, ticker, sector, one-line description (≤ 58 chars), stack.
# status: "" = automatic (ACTIVE if pushed in the last 14 days, else
# STABLE), or set it yourself, e.g. "IN DEV".
OWNER = "Rajan3103"
PROJECTS = [
    dict(repo="MarketLens", name="MarketLens", ticker="MKTL", sector="FINTECH",
         desc="NSE algo-trading desk · 12 modules · Dhan paper trading",
         stack=["Python 3.13", "FastAPI", "Next.js 16", "PostgreSQL 18"]),
    dict(repo="ShadowBase", name="ShadowBase", ticker="SHDB", sector="DATABASES", status="IN DEV",
         desc="Zero-downtime schema migrations tested on live traffic",
         stack=["Java 25", "Spring Boot 4.1", "Kafka", "Testcontainers"]),
    dict(repo="NeuroMIMO", name="NeuroMIMO", ticker="NMIM", sector="WIRELESS AI",
         desc="Residual DNN channel estimation for 2×2 MIMO-OFDM",
         stack=["PyTorch", "FastAPI", "React 19"]),
    dict(repo="asr-studio", name="asr-studio", ticker="ASRS", sector="SPEECH AI",
         desc="Speech-to-text studio powered by faster-whisper",
         stack=["FastAPI", "React", "Whisper"]),
    dict(repo="NetraChat", name="NetraChat", ticker="NTRC", sector="VISION AI",
         desc="Chat about any image you upload · BEL PS 1604",
         stack=["Python", "Vision models"]),
    dict(repo="Log_Sentinel", name="Log_Sentinel", ticker="LGSN", sector="DEVOPS AI",
         desc="Real-time log incident ops, triaged by Gemini 1.5",
         stack=["FastAPI", "WebSockets", "PostgreSQL", "React"]),
    dict(repo="Doc_Drift", name="DocDrift", ticker="DDRF", sector="DEV TOOLS",
         desc="Catches docs drifting from code and drafts the fix",
         stack=["Java 21", "Spring Boot", "PostgreSQL", "React"]),
    dict(repo="Echo", name="Echo AI", ticker="ECHO", sector="AI PLATFORM",
         desc="Personal AI operating system with memory and tools",
         stack=["Next.js 15", "FastAPI", "Redis", "ChromaDB"]),
]
ACTIVE_DAYS = 14

# ── Terminal Amber colours ────────────────────────────────────────────────
BG, BAND, LINE = "#000000", "#1a1400", "#3a2c00"
AMBER, SOFT, GREEN, MUTED = "#ffb000", "#ffcc66", "#00ff9c", "#7a6a3a"
FONT = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"
W, CH = 860, 7.3
COLS = dict(symbol=14, project=80, sector=488, stack=600, last=716, status=W - 14)
OUT = "assets/projects"
SAMPLE = {"MarketLens": "2026-11-21", "ShadowBase": "2026-11-22", "NeuroMIMO": "2026-11-17",
          "asr-studio": "2026-11-05", "NetraChat": "2026-10-27", "Log_Sentinel": "2026-10-21",
          "Doc_Drift": "2026-10-20", "Echo": "2026-07-18"}


def last_push(repo, token):
    """Ask GitHub when the repo was last pushed to."""
    req = urllib.request.Request(f"https://api.github.com/repos/{OWNER}/{repo}",
                                 headers={"Authorization": f"Bearer {token}",
                                          "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        pushed = json.load(resp)["pushed_at"]
    return dt.datetime.fromisoformat(pushed.replace("Z", "+00:00")).date()


def text(x, y, s, fill, size=12, weight="normal", anchor="start"):
    return (f'<text x="{x}" y="{y}" fill="{fill}" font-size="{size}" font-weight="{weight}" '
            f'text-anchor="{anchor}">{escape(s)}</text>')


def svg(h, body, title, bg=BG):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}" '
            f'font-family="{FONT}"><title>{escape(title)}</title>'
            f'<rect width="{W}" height="{h}" fill="{bg}"/>{body}</svg>\n')


def badge(status, y):
    """Status pill, right-aligned in the STATUS column."""
    label = {"ACTIVE": "▲ ACTIVE", "IN DEV": "▲ IN DEV"}.get(status, "■ " + status)
    fill, ink, stroke = {"ACTIVE": (GREEN, BG, GREEN), "IN DEV": (AMBER, BG, AMBER)}.get(
        status, (BAND, SOFT, LINE))
    w = len(label) * 6.6 + 14
    x = COLS["status"] - w
    return (f'<rect x="{x:.1f}" y="{y - 12}" width="{w:.1f}" height="17" rx="3" fill="{fill}" stroke="{stroke}"/>'
            + text(f"{x + w / 2:.1f}", y + 1, label, ink, size=11, weight="bold", anchor="middle"))


def build(dates):
    today = dt.date.today()
    rows = []
    for p in PROJECTS:
        d = dates[p["repo"]]
        status = p.get("status") or ("ACTIVE" if (today - d).days <= ACTIVE_DAYS else "STABLE")
        rows.append({**p, "date": d, "status": status})
    rows.sort(key=lambda r: r["date"], reverse=True)   # most recently pushed first

    pieces = []
    # Title bar
    active = sum(r["status"] == "ACTIVE" for r in rows)
    indev = sum(r["status"] == "IN DEV" for r in rows)
    summary = f"{len(rows)} HOLDINGS · {active} ACTIVE" + (f" · {indev} IN DEV" if indev else "")
    body = (f'<rect width="{W}" height="28" fill="{AMBER}"/><rect width="92" height="28" fill="{BG}"/>'
            + text(46, 19, "PRJ <GO>", AMBER, weight="bold", anchor="middle")
            + text(108, 19, "WATCHLIST · KARTHIG RAJAN S", BG, weight="bold")
            + text(W - 14, 19, summary, BG, weight="bold", anchor="end"))
    pieces.append(("bar", svg(28, body, "Projects watchlist", AMBER), f"https://github.com/{OWNER}?tab=repositories", "All repositories"))

    # Column headings
    body = "".join(text(COLS[k], 18, label, MUTED, size=11, anchor="end" if k == "status" else "start")
                   for k, label in [("symbol", "SYMBOL"), ("project", "PROJECT"), ("sector", "SECTOR"),
                                    ("stack", "CORE STACK"), ("last", "LAST PUSH"), ("status", "STATUS")])
    pieces.append(("cols", svg(28, body, "Columns", BAND), f"https://github.com/{OWNER}?tab=repositories", "Columns"))

    # One row per project
    for r in rows:
        more = len(r["stack"]) - 1
        body = (f'<line x1="0" x2="{W}" y1="0.5" y2="0.5" stroke="{LINE}"/>'
                + text(COLS["symbol"], 21, r["ticker"], AMBER, weight="bold")
                + text(COLS["project"], 21, r["name"], SOFT, size=13, weight="bold")
                + text(COLS["project"], 38, r["desc"], MUTED, size=11)
                + text(COLS["sector"], 21, r["sector"], MUTED, size=11)
                + text(COLS["stack"], 21, r["stack"][0], GREEN)
                + (text(COLS["stack"], 38, f"+{more} more", MUTED, size=11) if more else "")
                + text(COLS["last"], 21, r["date"].strftime("%b %d"), SOFT)
                + badge(r["status"], 21))
        title = f'{r["name"]} — {r["desc"]} ({", ".join(r["stack"])})'
        pieces.append((r["ticker"].lower(), svg(48, body, title),
                       f"https://github.com/{OWNER}/{r['repo']}", f'{r["name"]}: {r["desc"]}'))
    return pieces


def main():
    if "--sample" in sys.argv:
        dates = {k: dt.date.fromisoformat(v) for k, v in SAMPLE.items()}
    else:
        token = os.environ["GITHUB_TOKEN"]
        dates = {p["repo"]: last_push(p["repo"], token) for p in PROJECTS}

    pieces = build(dates)
    # Content fingerprint in each file name, so browsers never show a stale copy.
    pieces = [(f"{n}-{hashlib.sha1(c.encode()).hexdigest()[:6]}.svg", c, link, alt) for n, c, link, alt in pieces]
    os.makedirs(OUT, exist_ok=True)
    for old in os.listdir(OUT):
        if old.endswith(".svg"):
            os.remove(os.path.join(OUT, old))
    for name, content, _, _ in pieces:
        with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
            f.write(content)

    # Each piece is a full-width row; <br/> joins them on one line so
    # GitHub adds no extra spacing between rows.
    block = "<br/>".join(f'<a href="{link}"><img src="./{OUT}/{name}" width="100%" alt="{escape(alt)}" /></a>'
                         for name, _, link, alt in pieces)
    with open("README.md", encoding="utf-8") as f:
        readme = f.read()
    readme, n = re.subn(r"<!-- PROJECTS:START -->.*?<!-- PROJECTS:END -->",
                        lambda m: f"<!-- PROJECTS:START -->\n{block}\n<!-- PROJECTS:END -->", readme, flags=re.S)
    if n != 1:
        raise SystemExit("README.md needs one <!-- PROJECTS:START --> ... <!-- PROJECTS:END --> block")
    with open("README.md", "w", encoding="utf-8") as f:
        f.write(readme)
    print(f"wrote {len(pieces)} pieces to {OUT}/ and updated README.md")


if __name__ == "__main__":
    main()
