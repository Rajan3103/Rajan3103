#!/usr/bin/env python3
"""
Draws the "Project Explorer" for the profile README in the same Terminal
Amber style as the header and the projects watchlist.

It makes two kinds of pieces (assets/explorer/*.svg):
  * the explorer board: a title bar, column headings and one row per file,
    each row a link that jumps to that file's tab;
  * one tab bar per file, shown as the clickable <summary> of its
    <details> block, so the open/close tabs match the rest of the page.

Line counts are read from the code block under each tab, so they stay
right when you edit the code. After editing the TABS list or the code
in a tab, run:

    python3 .github/scripts/explorer_board.py

It rewrites the README block between <!-- EXPLORER:START --> and
<!-- EXPLORER:END -->, and each <!-- TAB:key:START --> ... END block.
"""
import hashlib
import os
import re
from xml.sax.saxutils import escape

# ── TABS (edit these) ─────────────────────────────────────────────────────
# key (the README anchor the row jumps to), file name, language, contents.
# status: "ACTIVE" marks the tab that opens by default.
FOLDER = "src/main/java/com/rajan/"
TABS = [
    dict(key="profile", file="KarthigProfile.java", lang="JAVA", status="ACTIVE",
         desc="Personal bio, academics & leadership"),
    dict(key="triage", file="nlp_bug_triage.py", lang="PYTHON",
         desc="NLP log processor & bug prioritiser"),
    dict(key="experience", file="WorkExperience.java", lang="JAVA",
         desc="3rd Ain Smart & Zilogic internships"),
    dict(key="stack", file="pom.xml", lang="XML",
         desc="Tech stack & production dependencies"),
    dict(key="build", file="terminal.sh", lang="BASH",
         desc="Build output & test benchmarks"),
]

# ── Terminal Amber colours ────────────────────────────────────────────────
BG, BAND, LINE = "#000000", "#1a1400", "#3a2c00"
AMBER, SOFT, GREEN, MUTED = "#ffb000", "#ffcc66", "#00ff9c", "#7a6a3a"
FONT = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"
W = 860
COLS = dict(idx=14, file=56, contents=262, lang=598, lines=690, status=W - 14)
OUT = "assets/explorer"


def text(x, y, s, fill, size=12, weight="normal", anchor="start"):
    return (f'<text x="{x}" y="{y}" fill="{fill}" font-size="{size}" font-weight="{weight}" '
            f'text-anchor="{anchor}">{escape(s)}</text>')


def svg(h, body, title, bg=BG, w=W):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'font-family="{FONT}"><title>{escape(title)}</title>'
            f'<rect width="{w}" height="{h}" fill="{bg}"/>{body}</svg>\n')


def pill(label, right, y, fill, ink, stroke):
    w = len(label) * 6.6 + 14
    x = right - w
    return (f'<rect x="{x:.1f}" y="{y - 12}" width="{w:.1f}" height="17" rx="3" fill="{fill}" stroke="{stroke}"/>'
            + text(f"{x + w / 2:.1f}", y + 1, label, ink, size=11, weight="bold", anchor="middle"))


def count_lines(readme, key):
    """Lines in the first code block after the tab's summary."""
    m = re.search(rf"<!-- TAB:{key}:END -->.*?^```[^\n]*\n(.*?)^```", readme, flags=re.S | re.M)
    if not m:
        raise SystemExit(f"no code block found under tab '{key}'")
    return len(m.group(1).rstrip("\n").split("\n"))


def build(readme):
    tabs = [{**t, "n": i + 1, "lines": count_lines(readme, t["key"])} for i, t in enumerate(TABS)]
    total = sum(t["lines"] for t in tabs)

    board = []
    # Title bar
    body = (f'<rect width="92" height="28" fill="{BG}"/>'
            + text(46, 19, "SRC <GO>", AMBER, weight="bold", anchor="middle")
            + text(108, 19, f"EXPLORER · {FOLDER}", BG, weight="bold")
            + text(W - 14, 19, f"{len(tabs)} FILES · {total} LINES", BG, weight="bold", anchor="end"))
    board.append(("bar", svg(28, body, "Project explorer", AMBER), "#profile", "Project explorer"))

    # Column headings
    body = "".join(text(COLS[k], 18, label, MUTED, size=11, anchor="end" if k == "status" else "start")
                   for k, label in [("idx", "#"), ("file", "FILE"), ("contents", "CONTENTS"),
                                    ("lang", "LANG"), ("lines", "LINES"), ("status", "TAB")])
    board.append(("cols", svg(28, body, "Columns", BAND), "#profile", "Columns"))

    # One row per file
    for t in tabs:
        active = t.get("status") == "ACTIVE"
        badge = (pill("● ACTIVE", COLS["status"], 21, GREEN, BG, GREEN) if active
                 else pill("▸ OPEN", COLS["status"], 21, BAND, SOFT, LINE))
        branch = "└─" if t["n"] == len(tabs) else "├─"
        body = (f'<line x1="0" x2="{W}" y1="0.5" y2="0.5" stroke="{LINE}"/>'
                + text(COLS["idx"], 21, f'{t["n"]:02d}', AMBER, weight="bold")
                + text(COLS["file"], 21, f'{branch} {t["file"]}', SOFT, size=13, weight="bold")
                + text(COLS["contents"], 21, t["desc"], MUTED, size=11)
                + text(COLS["lang"], 21, t["lang"], GREEN)
                + text(COLS["lines"], 21, f'{t["lines"]} LOC', SOFT)
                + badge)
        board.append((f'row-{t["key"]}', svg(34, body, f'{t["file"]} — {t["desc"]}'),
                      f'#{t["key"]}', f'{t["file"]}: {t["desc"]}'))

    # Tab bars (the <summary> of each <details> block)
    bars = {}
    for t in tabs:
        body = (f'<rect width="46" height="30" fill="{AMBER}"/>'
                + f'<line x1="0" x2="{W}" y1="29.5" y2="29.5" stroke="{LINE}"/>'
                + text(23, 20, f'{t["n"]:02d}', BG, size=13, weight="bold", anchor="middle")
                + text(60, 20, t["file"], SOFT, size=13, weight="bold")
                + text(60 + len(t["file"]) * 7.9 + 18, 20, f'[{t["desc"]}]', MUTED, size=11)
                + text(W - 14, 20, f'{t["lang"]} · {t["lines"]} LOC', GREEN, size=11, weight="bold",
                       anchor="end"))
        bars[t["key"]] = (f'tab-{t["key"]}', svg(30, body, f'{t["file"]} — click to open or close', BAND),
                          f'{t["n"]}. {t["file"]}')
    return board, bars


def fingerprint(name, content):
    return f"{name}-{hashlib.sha1(content.encode()).hexdigest()[:6]}.svg"


def main():
    with open("README.md", encoding="utf-8") as f:
        readme = f.read()
    board, bars = build(readme)

    files = {}
    board = [(fingerprint(n, c), c, link, alt) for n, c, link, alt in board]
    for name, content, _, _ in board:
        files[name] = content
    bars = {k: (fingerprint(n, c), c, alt) for k, (n, c, alt) in bars.items()}
    for name, content, _ in bars.values():
        files[name] = content

    os.makedirs(OUT, exist_ok=True)
    for old in os.listdir(OUT):
        if old.endswith(".svg"):
            os.remove(os.path.join(OUT, old))
    for name, content in files.items():
        with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
            f.write(content)

    block = "<br/>".join(f'<a href="{link}"><img src="./{OUT}/{name}" width="100%" alt="{escape(alt)}" /></a>'
                         for name, _, link, alt in board)
    readme, n = re.subn(r"<!-- EXPLORER:START -->.*?<!-- EXPLORER:END -->",
                        lambda m: f"<!-- EXPLORER:START -->\n{block}\n<!-- EXPLORER:END -->", readme, flags=re.S)
    if n != 1:
        raise SystemExit("README.md needs one <!-- EXPLORER:START --> ... <!-- EXPLORER:END --> block")
    for key, (name, _, alt) in bars.items():
        img = f'<img src="./{OUT}/{name}" width="94%" alt="{escape(alt)}" />'
        readme, n = re.subn(rf"<!-- TAB:{key}:START -->.*?<!-- TAB:{key}:END -->",
                            lambda m: f"<!-- TAB:{key}:START -->{img}<!-- TAB:{key}:END -->", readme, flags=re.S)
        if n != 1:
            raise SystemExit(f"README.md needs one <!-- TAB:{key}:START --> ... END block")
    with open("README.md", "w", encoding="utf-8") as f:
        f.write(readme)
    print(f"wrote {len(files)} pieces to {OUT}/ and updated README.md")


if __name__ == "__main__":
    main()
