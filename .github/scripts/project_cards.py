#!/usr/bin/env python3
"""
Draws the "Featured Projects" cards for the profile README in the
Terminal Amber theme: a pixel-art scene per project, then its name,
stack, a short description and tag pills. Under each card sits a
"View repository" button. Cards come two to a row.

Each card shows a live status pill (ACTIVE if the repo was pushed in the
last 14 days, else STABLE, or a fixed status you set), so it is run daily
by .github/workflows/profile-cards.yml.

    GITHUB_TOKEN=... python3 .github/scripts/project_cards.py
    python3 .github/scripts/project_cards.py --sample   # fake dates, no token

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
# repo, name, kicker (the amber line under the name), two short lines of
# description (≤ 44 characters each), tags, and the pixel-art scene.
# status: "" = automatic (ACTIVE / STABLE), or fixed, e.g. "IN DEV".
OWNER = "Rajan3103"
PROJECTS = [
    dict(repo="MarketLens", name="MarketLens", kicker="PYTHON · ALGO-TRADING DESK", scene="market",
         desc=["NSE algo-trading desk with 12 modules,", "paper-trading live through Dhan."],
         tags=["FASTAPI", "NEXT.JS", "POSTGRESQL"]),
    dict(repo="ShadowBase", name="ShadowBase", kicker="JAVA · DATABASE MIGRATIONS", scene="shadow",
         status="IN DEV",
         desc=["Zero-downtime schema migrations,", "tested on mirrored live traffic."],
         tags=["SPRING BOOT", "KAFKA", "TESTCONTAINERS"]),
    dict(repo="Echo", name="Echo AI", kicker="NEXT.JS · PERSONAL AI OS", scene="echo",
         desc=["A personal AI operating system", "with long-term memory and tools."],
         tags=["FASTAPI", "REDIS", "CHROMADB"]),
    dict(repo="NeuroMIMO", name="NeuroMIMO", kicker="PYTORCH · WIRELESS AI", scene="mimo",
         desc=["Residual DNN channel estimation", "for 2×2 MIMO-OFDM links."],
         tags=["PYTORCH", "FASTAPI", "REACT 19"]),
    dict(repo="asr-studio", name="asr-studio", kicker="PYTHON · SPEECH AI", scene="asr",
         desc=["Speech-to-text studio powered", "by faster-whisper."],
         tags=["WHISPER", "FASTAPI", "REACT"]),
    dict(repo="NetraChat", name="NetraChat", kicker="PYTHON · VISION AI", scene="netra",
         desc=["Chat about any image you upload.", "Built for BEL problem statement 1604."],
         tags=["VISION MODELS", "PYTHON"]),
    dict(repo="Log_Sentinel", name="Log_Sentinel", kicker="FASTAPI · DEVOPS AI", scene="sentinel",
         desc=["Real-time log incident ops,", "triaged by Gemini 1.5."],
         tags=["WEBSOCKETS", "POSTGRESQL", "REACT"]),
    dict(repo="Doc_Drift", name="DocDrift", kicker="JAVA 21 · DEV TOOLS", scene="docdrift",
         desc=["Catches docs drifting away from", "the code and drafts the fix."],
         tags=["SPRING BOOT", "POSTGRESQL", "REACT"]),
    dict(repo="nlp-log-processor-and-bug-reporter", name="NLP Bug Triage", kicker="PYTHON · NLP PIPELINE",
         scene="bug",
         desc=["Parses .log, .csv and .pcap streams and", "ranks every bug from Low to Critical."],
         tags=["SCIKIT-LEARN", "FLASK", "MYSQL"]),
]
ACTIVE_DAYS = 14
SAMPLE = {"MarketLens": "2026-12-21", "ShadowBase": "2026-12-18", "Echo": "2026-11-25",
          "NeuroMIMO": "2026-11-17", "asr-studio": "2026-11-05", "NetraChat": "2026-10-27",
          "Log_Sentinel": "2026-10-21", "Doc_Drift": "2026-10-20",
          "nlp-log-processor-and-bug-reporter": "2026-10-29"}

# ── Terminal Amber colours ────────────────────────────────────────────────
BG, BAND, LINE = "#000000", "#1a1400", "#3a2c00"
AMBER, SOFT, GREEN, MUTED = "#ffb000", "#ffcc66", "#00ff9c", "#7a6a3a"
INK = "#e8d9b0"
FONT = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"
OUT = "assets/projects"

# Pixel-art palette (one letter per colour)
PAL = {"k": "#0a0700", "n": "#120d00", "b": "#1a1400", "c": "#2a2000", "l": "#3a2c00",
       "d": "#5a4200", "m": "#7a6a3a", "o": "#c08400", "a": "#ffb000", "s": "#ffcc66",
       "w": "#fff3d6", "g": "#00ff9c", "e": "#00a866", "r": "#ff6a3d"}
GW, GH, PX = 133, 72, 4                  # art grid and pixel size (532 × 288)


# ── Pixel canvas ──────────────────────────────────────────────────────────
class Canvas:
    def __init__(self):
        self.px = {}

    def dot(self, x, y, c):
        if 0 <= x < GW and 0 <= y < GH:
            self.px[(int(x), int(y))] = c

    def rect(self, x, y, w, h, c):
        for i in range(int(x), int(x + w)):
            for j in range(int(y), int(y + h)):
                self.dot(i, j, c)

    def box(self, x, y, w, h, c):
        self.rect(x, y, w, 1, c); self.rect(x, y + h - 1, w, 1, c)
        self.rect(x, y, 1, h, c); self.rect(x + w - 1, y, 1, h, c)

    def disc(self, cx, cy, r, c):
        for i in range(-r, r + 1):
            for j in range(-r, r + 1):
                if i * i + j * j <= r * r + r * 0.6:
                    self.dot(cx + i, cy + j, c)

    def ring(self, cx, cy, r, c, a0=0, a1=360):
        steps = int(r * 8) + 8
        for k in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * k / steps)
            self.dot(round(cx + r * math.cos(a)), round(cy - r * math.sin(a)), c)

    def line(self, x0, y0, x1, y1, c):
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for k in range(n + 1):
            self.dot(round(x0 + (x1 - x0) * k / n), round(y0 + (y1 - y0) * k / n), c)

    def svg(self, cls=None):
        """Encode the pixels as one <path> per colour, merging runs on a row."""
        by = {}
        for (x, y), c in self.px.items():
            by.setdefault(c, {}).setdefault(y, []).append(x)
        out = []
        for c, rows in by.items():
            d = []
            for y, xs in sorted(rows.items()):
                xs.sort()
                start = prev = xs[0]
                for x in xs[1:] + [None]:
                    if x is not None and x == prev + 1:
                        prev = x
                        continue
                    d.append(f"M{start} {y}h{prev - start + 1}v1h-{prev - start + 1}z")
                    if x is not None:
                        start = prev = x
            out.append(f'<path fill="{PAL[c]}" d="{"".join(d)}"/>')
        g = "".join(out)
        return f'<g class="{cls}">{g}</g>' if cls else g


def rng(seed):
    """Small deterministic random generator, so each card is stable."""
    state = int(hashlib.sha1(seed.encode()).hexdigest()[:8], 16)

    def nxt(n):
        nonlocal state
        state = (state * 1103515245 + 12345) & 0x7fffffff
        return state % n
    return nxt


def backdrop(base, blink, seed):
    """Night sky, stars, amber moon and a dim skyline with lit windows."""
    r = rng(seed)
    base.rect(0, 0, GW, GH, "k")
    base.rect(0, 30, GW, 42, "n")
    for _ in range(26):
        x, y = r(GW), r(28)
        (blink if r(3) == 0 else base).dot(x, y, "m" if r(2) else "d")
    base.disc(123, 19, 5, "s"); base.dot(121, 18, "o"); base.dot(125, 21, "o"); base.dot(124, 16, "o")
    for i in range(4):                       # faint fog bands
        y = 20 + i * 9 + r(4)
        base.rect(r(60), y, 18 + r(20), 1, "b")
    x = 0
    while x < GW:                            # skyline
        w, h = 5 + r(7), 8 + r(14)
        base.rect(x, GH - h, w, h, "b")
        for wy in range(GH - h + 2, GH - 2, 3):
            for wx in range(x + 1, x + w - 1, 2):
                if r(5) == 0:
                    (blink if r(4) == 0 else base).dot(wx, wy, "d")
        x += w + r(3)
    base.rect(0, GH - 2, GW, 2, "l")


# ── Scenes ────────────────────────────────────────────────────────────────
def scene_market(c, glow):
    c.rect(32, 10, 66, 44, "l"); c.rect(34, 12, 62, 40, "k")         # monitor
    c.rect(62, 54, 6, 6, "l"); c.rect(52, 60, 26, 2, "m")
    for gy in range(16, 50, 6):
        c.rect(35, gy, 60, 1, "b")
    candles = [(38, 38, 8, "r"), (43, 34, 7, "g"), (48, 36, 6, "r"), (53, 30, 8, "g"),
               (58, 28, 5, "g"), (63, 31, 7, "r"), (68, 24, 9, "g"), (73, 22, 6, "g"),
               (78, 25, 6, "r"), (83, 18, 9, "g"), (88, 15, 7, "g")]
    for x, y, h, col in candles:
        c.rect(x + 1, y - 2, 1, h + 4, "m"); c.rect(x, y, 3, h, col)
    pts = [(39, 44), (49, 41), (59, 35), (69, 31), (79, 27), (91, 19)]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        c.line(x0, y0, x1, y1, "a")
    glow.rect(90, 16, 3, 3, "w")
    c.rect(36, 13, 14, 2, "a"); c.rect(76, 13, 18, 2, "g")


def cylinder(c, x, y, w, h, body, rim):
    c.rect(x, y + 2, w, h - 4, body)
    for yy in (y, y + h // 3, y + 2 * h // 3, y + h - 3):
        c.rect(x + 2, yy, w - 4, 1, rim); c.rect(x, yy + 1, w, 1, rim); c.rect(x + 2, yy + 2, w - 4, 1, rim)


def scene_shadow(c, glow):
    cylinder(c, 28, 16, 26, 40, "o", "a")
    for yy in range(16, 56, 2):                                        # dashed shadow copy
        c.rect(80, yy, 1, 1, "m"); c.rect(105, yy, 1, 1, "m")
    cylinder(c, 80, 16, 26, 40, "b", "m")
    for i, y in enumerate((26, 36, 46)):
        c.rect(58, y, 16, 1, "s"); c.line(71, y - 2, 73, y, "s"); c.line(71, y + 2, 73, y, "s")
        glow.rect(60 + i * 4, y, 3, 1, "w")
    c.line(86, 40, 90, 44, "g"); c.line(90, 44, 99, 32, "g")
    c.line(86, 41, 90, 45, "g"); c.line(90, 45, 99, 33, "g")


def scene_echo(c, glow):
    c.rect(64, 6, 2, 6, "m"); c.disc(65, 5, 2, "a"); glow.disc(65, 5, 1, "w")
    c.rect(46, 12, 38, 30, "l"); c.rect(48, 14, 34, 26, "c")           # head
    c.rect(53, 20, 8, 6, "a"); c.rect(69, 20, 8, 6, "a")
    glow.rect(55, 22, 3, 2, "w"); glow.rect(71, 22, 3, 2, "w")
    c.rect(55, 31, 20, 2, "m"); c.rect(57, 31, 2, 2, "g"); c.rect(63, 31, 2, 2, "g"); c.rect(69, 31, 2, 2, "g")
    c.rect(43, 22, 3, 10, "m"); c.rect(84, 22, 3, 10, "m")
    c.rect(54, 42, 22, 4, "l"); c.rect(40, 46, 50, 14, "l"); c.rect(42, 48, 46, 10, "c")
    c.rect(61, 50, 8, 6, "a")
    for r_, col in ((10, "a"), (15, "o"), (20, "d")):
        c.ring(40, 27, r_, col, 120, 240); c.ring(90, 27, r_, col, -60, 60)


def tower(c, x, glow):
    c.line(x, 58, x + 5, 18, "m"); c.line(x + 10, 58, x + 5, 18, "m")
    for y in range(26, 58, 8):
        c.line(x + 1, y + 6, x + 9, y, "d")
    c.rect(x + 3, 14, 5, 4, "a"); glow.dot(x + 5, 15, "w")


def scene_mimo(c, glow):
    tower(c, 18, glow); tower(c, 104, glow)
    for r_ in (6, 10, 14):
        c.ring(23, 16, r_, "o", -40, 40); c.ring(109, 16, r_, "o", 140, 220)
    layers = [[22, 34, 46], [18, 28, 38, 48], [22, 34, 46]]
    xs = [50, 66, 82]
    for li in range(2):
        for y0 in layers[li]:
            for y1 in layers[li + 1]:
                c.line(xs[li], y0, xs[li + 1], y1, "l")
    for li, ys in enumerate(layers):
        for y in ys:
            c.disc(xs[li], y, 2, "a" if li != 1 else "g")
    glow.dot(66, 28, "w"); glow.dot(50, 34, "w"); glow.dot(82, 46, "w")


def scene_asr(c, glow):
    c.rect(28, 12, 16, 26, "l"); c.disc(36, 13, 8, "l")                 # microphone
    c.rect(30, 12, 12, 24, "o"); c.disc(36, 13, 6, "o")
    for y in range(10, 34, 3):
        c.rect(31, y, 10, 1, "a")
    c.ring(36, 30, 11, "m", 180, 360); c.rect(35, 41, 3, 12, "m"); c.rect(28, 53, 17, 3, "m")
    heights = [4, 9, 14, 7, 18, 24, 12, 20, 28, 16, 22, 10, 26, 14, 8, 18, 11, 6, 13, 5]
    for i, h in enumerate(heights):
        x = 54 + i * 3
        c.rect(x, 34 - h // 2, 2, h, "g" if i % 5 else "a")
    glow.rect(54 + 8 * 3, 34 - 14, 2, 28, "w")
    c.rect(54, 52, 60, 4, "l"); c.rect(54, 52, 34, 4, "a")


def scene_netra(c, glow):
    c.rect(24, 10, 52, 42, "a"); c.rect(26, 12, 48, 38, "b")           # photo frame
    c.disc(62, 20, 4, "s"); glow.dot(62, 20, "w")
    for i in range(18):
        c.rect(30 + i, 48 - i, 1, i + 1, "o")
    for i in range(14):
        c.rect(48 + i, 48 - i, 1, i + 1, "d")
    for i in range(10):
        c.rect(62 + i, 48 - (10 - i), 1, 10 - i + 1, "d")
    c.rect(26, 47, 48, 3, "o")
    c.rect(82, 12, 34, 14, "l"); c.rect(84, 14, 30, 10, "c")           # chat bubbles
    c.rect(86, 17, 20, 1, "s"); c.rect(86, 20, 14, 1, "m"); c.line(86, 26, 84, 29, "l")
    c.rect(80, 32, 34, 14, "g"); c.rect(82, 34, 30, 10, "e")
    c.rect(84, 37, 22, 1, "k"); c.rect(84, 40, 16, 1, "k"); c.line(110, 46, 112, 49, "g")
    glow.rect(106, 40, 2, 2, "w")


def scene_sentinel(c, glow):
    c.rect(20, 14, 52, 42, "l"); c.rect(22, 16, 48, 38, "k")           # log window
    rows = [("m", 30), ("m", 22), ("a", 36), ("m", 26), ("r", 34), ("m", 18), ("g", 28), ("m", 32)]
    for i, (col, w) in enumerate(rows):
        c.rect(25, 19 + i * 4, 4, 2, "d"); c.rect(31, 19 + i * 4, w, 2, col)
    glow.rect(25, 35, 40, 2, "w")
    sx, sy = 96, 14                                                      # shield
    for i in range(34):
        half = 15 if i < 16 else 15 - (i - 16) * 15 / 18
        inner = half - 3
        c.rect(round(sx - half), sy + i, round(half * 2), 1, "a")
        if 2 < i < 31 and inner > 0:
            c.rect(round(sx - inner), sy + i, round(inner * 2), 1, "c")
    c.rect(sx - 2, sy + 7, 4, 11, "a"); c.rect(sx - 2, sy + 21, 4, 4, "a")
    c.line(72, 34, 80, 30, "d"); c.line(72, 38, 80, 34, "d")
    glow.rect(sx - 2, sy + 7, 4, 2, "w")


def page(c, x, y, w, h, fill, ink, lines):
    c.rect(x, y, w, h, fill); c.rect(x + w - 5, y, 5, 5, "k")
    c.line(x + w - 5, y, x + w - 1, y + 4, ink)
    for i, lw in enumerate(lines):
        c.rect(x + 3, y + 7 + i * 4, lw, 1, ink)


def scene_docdrift(c, glow):
    page(c, 26, 12, 30, 40, "s", "d", [22, 18, 24, 14, 20, 23, 12, 18])
    c.rect(28, 19, 14, 1, "a")
    for i, (dx, dy) in enumerate(((64, 18), (78, 24), (92, 30))):       # drifting copies
        page(c, dx, dy, 22, 28, "d" if i else "o", "b", [14, 10, 16, 12, 8])
    for k in range(0, 40, 4):
        c.dot(56 + k, 46 + k // 8, "m")
    c.line(84, 60, 108, 36, "a"); c.line(85, 60, 109, 36, "a")          # pencil
    c.line(83, 61, 84, 60, "w"); c.rect(108, 34, 3, 3, "r")
    glow.rect(28, 19, 3, 1, "w")


def scene_bug(c, glow):
    cx, cy = 42, 34
    c.disc(cx, cy + 4, 11, "o"); c.disc(cx, cy - 9, 6, "a")             # beetle
    c.rect(cx, cy - 6, 1, 21, "d")
    for i, dy in enumerate((-2, 4, 10)):
        c.line(cx - 10, cy + dy, cx - 19, cy + dy - 5 + i * 3, "m")
        c.line(cx + 10, cy + dy, cx + 19, cy + dy - 5 + i * 3, "m")
    c.line(cx - 3, cy - 14, cx - 7, cy - 21, "m"); c.line(cx + 3, cy - 14, cx + 7, cy - 21, "m")
    c.disc(cx - 5, cy + 2, 2, "d"); c.disc(cx + 5, cy + 6, 2, "d")
    glow.dot(cx - 2, cy - 10, "w"); glow.dot(cx + 2, cy - 10, "w")
    bars = [("m", 10, "LOW"), ("a", 18, "MED"), ("o", 26, "HIGH"), ("r", 34, "CRIT")]
    for i, (col, w, _) in enumerate(bars):                               # priority bars
        y = 16 + i * 9
        c.rect(72, y, 4, 5, "l"); c.rect(78, y, w, 5, col)
    glow.rect(78 + 31, 16 + 27, 3, 5, "w")
    c.box(68, 11, 50, 42, "l")


SCENES = {"market": scene_market, "shadow": scene_shadow, "echo": scene_echo, "mimo": scene_mimo,
          "asr": scene_asr, "netra": scene_netra, "sentinel": scene_sentinel,
          "docdrift": scene_docdrift, "bug": scene_bug}


# ── Card ──────────────────────────────────────────────────────────────────
def text(x, y, s, fill, size=12, weight="normal", anchor="start", extra=""):
    return (f'<text x="{x}" y="{y}" fill="{fill}" font-size="{size}" font-weight="{weight}" '
            f'text-anchor="{anchor}"{extra}>{escape(s)}</text>')


def pill(x, y, label, fill, ink, stroke, size=11, anchor="start"):
    w = len(label) * size * 0.6 + 20
    if anchor == "end":
        x -= w
    return (f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="24" rx="12" fill="{fill}" stroke="{stroke}" '
            f'stroke-width="1.5"/>' + text(f"{x + w / 2:.1f}", y + 16, label, ink, size, "bold", "middle")), w


def card(n, p, status):
    W, H = 560, 520
    base, glow = Canvas(), Canvas()
    backdrop(base, glow, p["repo"])
    SCENES[p["scene"]](base, glow)
    art = (f'<g clip-path="url(#k)"><g transform="translate(14 14) scale({PX})" shape-rendering="crispEdges">'
           + base.svg() + glow.svg("s") + '</g>'
           + f'<rect class="scan" x="14" y="150" width="532" height="2" fill="{AMBER}" opacity="0.12"/></g>')
    body = [f'<rect x="2" y="2" width="{W - 4}" height="{H - 4}" rx="22" fill="{BG}" stroke="#5a4200" stroke-width="3"/>',
            art,
            f'<line x1="14" x2="{W - 14}" y1="303" y2="303" stroke="#5a4200" stroke-width="2"/>']
    s, _ = pill(30, 30, f"PROJECT / {n:02d}", "#000000cc", SOFT, "#5a4200")
    body.append(s)
    look = {"ACTIVE": ("● ACTIVE", GREEN, BG, GREEN), "IN DEV": ("▲ IN DEV", AMBER, BG, AMBER)}.get(
        status, ("■ " + status, "#000000cc", SOFT, "#5a4200"))
    s, _ = pill(W - 30, 30, look[0], look[1], look[2], look[3], anchor="end")
    body.append(s)
    body.append(text(30, 352, p["name"], SOFT, 28, "bold"))
    body.append(text(30, 378, p["kicker"], AMBER, 12, "bold", extra=' letter-spacing="0.6"'))
    for i, line in enumerate(p["desc"]):
        body.append(text(30, 410 + i * 22, line, INK, 15))
    x = 30
    for tag in p["tags"]:
        s, w = pill(x, 462, tag, BAND, SOFT, "#5a4200", 11)
        body.append(s)
        x += w + 8
    title = f'{p["name"]}: {" ".join(p["desc"])}'
    style = ('<style>.s{animation:t 3.5s ease-in-out infinite}@keyframes t{50%{opacity:.15}}'
             '.scan{animation:c 6s ease-in-out infinite}@keyframes c{0%,100%{transform:translateY(-130px)}'
             '50%{transform:translateY(140px)}}@media(prefers-reduced-motion:reduce){.s,.scan{animation:none}}</style>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
            f'font-family="{FONT}" role="img" aria-label="{escape(title)}"><title>{escape(title)}</title>{style}'
            f'<defs><clipPath id="k"><path d="M14 34a20 20 0 0 1 20-20h492a20 20 0 0 1 20 20v268H14z"/></clipPath></defs>'
            + "".join(body) + "</svg>\n")


def button():
    W, H = 560, 62
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
            f'font-family="{FONT}" role="img" aria-label="View repository"><title>View repository</title>'
            f'<rect x="2" y="2" width="{W - 4}" height="{H - 4}" rx="15" fill="{AMBER}" stroke="{SOFT}" stroke-width="2.5"/>'
            f'<path d="M172 24l-8 7 8 7m13-14l8 7-8 7m-4-17l-5 20" fill="none" stroke="{BG}" stroke-width="2.8" '
            f'stroke-linecap="round" stroke-linejoin="round"/>'
            + text(W / 2 + 18, 38, "View repository", BG, 20, "bold", "middle") + "</svg>\n")


def last_push(repo, token):
    req = urllib.request.Request(f"https://api.github.com/repos/{OWNER}/{repo}",
                                 headers={"Authorization": f"Bearer {token}",
                                          "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        pushed = json.load(resp)["pushed_at"]
    return dt.datetime.fromisoformat(pushed.replace("Z", "+00:00")).date()


def fingerprint(name, content):
    return f"{name}-{hashlib.sha1(content.encode()).hexdigest()[:6]}.svg"


def main():
    if "--sample" in sys.argv:
        dates = {k: dt.date.fromisoformat(v) for k, v in SAMPLE.items()}
    else:
        token = os.environ["GITHUB_TOKEN"]
        dates = {}
        for p in PROJECTS:
            try:
                dates[p["repo"]] = last_push(p["repo"], token)
            except Exception as err:          # a renamed or private repo: show it as STABLE
                print(f"could not read {p['repo']}: {err}")
                dates[p["repo"]] = dt.date.min
    today = dt.date.today()

    files, cards = {}, []
    btn = button()
    btn_name = fingerprint("btn-repo", btn)
    files[btn_name] = btn
    for n, p in enumerate(PROJECTS, 1):
        status = p.get("status") or ("ACTIVE" if (today - dates[p["repo"]]).days <= ACTIVE_DAYS else "STABLE")
        svg = card(n, p, status)
        name = fingerprint(f"card-{p['repo'].lower()}", svg)
        files[name] = svg
        cards.append((name, p))

    os.makedirs(OUT, exist_ok=True)
    for old in os.listdir(OUT):
        if old.endswith(".svg"):
            os.remove(os.path.join(OUT, old))
    for name, content in files.items():
        with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
            f.write(content)

    # Two cards per row, each with its button underneath.
    rows = []
    for i in range(0, len(cards), 2):
        pair = cards[i:i + 2]
        link = lambda p: f"https://github.com/{OWNER}/{p['repo']}"
        top = "\n".join(f'<a href="{link(p)}"><img width="49%" src="./{OUT}/{name}" '
                        f'alt="{escape(p["name"])}: {escape(" ".join(p["desc"]))}"/></a>' for name, p in pair)
        bottom = "\n".join(f'<a href="{link(p)}"><img width="49%" src="./{OUT}/{btn_name}" '
                           f'alt="{escape(p["name"])} repository"/></a>' for _, p in pair)
        rows.append(f"{top}\n<br/>\n{bottom}")
    block = "\n<br/><br/>\n".join(rows)

    with open("README.md", encoding="utf-8") as f:
        readme = f.read()
    readme, n = re.subn(r"<!-- PROJECTS:START -->.*?<!-- PROJECTS:END -->",
                        lambda m: f"<!-- PROJECTS:START -->\n{block}\n<!-- PROJECTS:END -->", readme, flags=re.S)
    if n != 1:
        raise SystemExit("README.md needs one <!-- PROJECTS:START --> ... <!-- PROJECTS:END --> block")
    with open("README.md", "w", encoding="utf-8") as f:
        f.write(readme)
    print(f"wrote {len(files)} pieces to {OUT}/ and updated README.md")


if __name__ == "__main__":
    main()
