#!/usr/bin/env python3
"""
Draws the "Project Explorer" for the profile README in the same Terminal
Amber style as the header and the projects watchlist.

It makes three kinds of pieces (assets/explorer/*.svg):
  * the explorer board: a title bar, column headings and one row per file,
    each row a link that jumps to that file's tab;
  * one tab bar per file, shown as the clickable <summary> of its
    <details> block, so the open/close tabs match the rest of the page;
  * one code panel per file, the file's code drawn in amber syntax
    colours (GitHub cannot restyle a README code block). Clicking a
    panel opens the real file, where the code can be copied.

The code lives in src/main/java/com/rajan/, one file per tab: edit the
code there, not in the README. After editing the TABS list or a file,
run:

    python3 .github/scripts/explorer_board.py

It rewrites the README block between <!-- EXPLORER:START --> and
<!-- EXPLORER:END -->, and each <!-- TAB:key:... --> and
<!-- CODE:key:... --> block.
"""
import hashlib
import os
import re
from xml.sax.saxutils import escape

# ── TABS (edit these) ─────────────────────────────────────────────────────
# key (the README anchor the row jumps to), file name, language, contents.
# status: "ACTIVE" marks the tab that opens by default.
FOLDER = "src/main/java/com/rajan/"
REPO = "https://github.com/Rajan3103/Rajan3103/blob/main/"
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


# ── Syntax colours (amber palette) ────────────────────────────────────────
INK, ORANGE = "#e8d9b0", "#ff8c00"
KEYWORDS = {
    "JAVA": "package import public private protected class interface enum implements extends static final "
            "return new void double int long boolean String List this null true false",
    "PYTHON": "from import class def return self None True False if else for in with as",
}
RULES = {   # (regex, colour, bold) — first match wins at each position
    "JAVA": [(r"/\*\*?|\*/|^\s*\*.*|//.*", MUTED, False), (r'"[^"]*"', GREEN, False),
             (r"@\w+", ORANGE, False), (r"\b\d+(\.\d+)?\b", ORANGE, False),
             (r"\b[A-Z][A-Z_]{2,}\b", SOFT, True), (r"\b\w+(?=\()", SOFT, False)],
    "PYTHON": [(r'"""|#.*', MUTED, False), (r"r?'[^']*'|\"[^\"]*\"", GREEN, False),
               (r"\b\d+(\.\d+)?\b", ORANGE, False), (r"\b\w+(?=\()", SOFT, False)],
    "XML": [(r"<!--.*?-->", MUTED, False), (r"</?[\w.:-]+|/?>", AMBER, False),
            (r'\w+(?==)', ORANGE, False), (r'"[^"]*"', GREEN, False), (r"\b\d+(\.\d+)*\b", ORANGE, False)],
    "BASH": [(r"^\$ .*", GREEN, True), (r"BUILD SUCCESS", GREEN, True), (r"\[BENCHMARK\].*", GREEN, False),
             (r"\[INFO\]", AMBER, True), (r"-{8,}.*", MUTED, False),
             (r"\b\d+(\.\d+)*( s|%)?\b", ORANGE, False)],
}


def read_code(t):
    with open(FOLDER + t["file"], encoding="utf-8") as f:
        return f.read().rstrip("\n").split("\n")


def highlight(line, lang):
    """Split one line into (text, colour, bold) runs."""
    rules = [(re.compile(rx), c, b) for rx, c, b in RULES.get(lang, [])]
    words = set(KEYWORDS.get(lang, "").split())
    if words:
        rules.append((re.compile(r"\b(" + "|".join(sorted(words)) + r")\b"), AMBER, True))
    runs, i, plain = [], 0, ""
    while i < len(line):
        for rx, colour, bold in rules:
            m = rx.match(line, i)
            if m and m.end() > i and (rx.pattern.startswith("^") is False or i == 0):
                if plain:
                    runs.append((plain, INK, False))
                    plain = ""
                runs.append((m.group(0), colour, bold))
                i = m.end()
                break
        else:
            plain += line[i]
            i += 1
    if plain:
        runs.append((plain, INK, False))
    return runs


def code_panel(t, code):
    size, lh, gutter, top = 12, 18, 46, 34
    h = top + len(code) * lh + 14
    body = (f'<rect width="{W}" height="24" fill="{BAND}"/>'
            + f'<line x1="0" x2="{W}" y1="24.5" y2="24.5" stroke="{LINE}"/>'
            + "".join(f'<circle cx="{16 + i * 14}" cy="12" r="4" fill="{c}"/>'
                      for i, c in enumerate([AMBER, SOFT, GREEN]))
            + text(70, 16, FOLDER + t["file"], SOFT, size=11)
            + text(W - 14, 16, "VIEW RAW ↗", AMBER, size=11, weight="bold", anchor="end")
            + f'<rect x="0" y="25" width="{gutter - 10}" height="{h - 25}" fill="#0a0800"/>'
            + f'<rect x="0.5" y="0.5" width="{W - 1}" height="{h - 1}" fill="none" stroke="{LINE}"/>')
    in_doc = False   # inside a multi-line Python docstring: whole line is a comment
    for n, line in enumerate(code, 1):
        y = top + n * lh - 4
        body += text(gutter - 18, y, str(n), MUTED, size=11, anchor="end")
        quotes = t["lang"] == "PYTHON" and line.count('"""') % 2 == 1
        runs = [(line, MUTED, False)] if in_doc or quotes else highlight(line, t["lang"])
        in_doc ^= quotes
        spans = "".join(f'<tspan fill="{c}"{" font-weight=\"bold\"" if b else ""}>{escape(s)}</tspan>'
                        for s, c, b in runs)
        if spans:
            body += f'<text x="{gutter}" y="{y}" font-size="{size}" xml:space="preserve">{spans}</text>'
    return svg(h, body, f'{t["file"]} — {len(code)} lines')


def build(readme):
    tabs = [{**t, "n": i + 1, "code": read_code(t)} for i, t in enumerate(TABS)]
    for t in tabs:
        t["lines"] = len(t["code"])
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
    # Code panels (the body of each tab)
    codes = {t["key"]: (f'code-{t["key"]}', code_panel(t, t["code"]), REPO + FOLDER + t["file"],
                        f'{t["file"]} source') for t in tabs}
    return board, bars, codes


def fingerprint(name, content):
    return f"{name}-{hashlib.sha1(content.encode()).hexdigest()[:6]}.svg"


def main():
    with open("README.md", encoding="utf-8") as f:
        readme = f.read()
    board, bars, codes = build(readme)

    files = {}
    board = [(fingerprint(n, c), c, link, alt) for n, c, link, alt in board]
    for name, content, _, _ in board:
        files[name] = content
    bars = {k: (fingerprint(n, c), c, alt) for k, (n, c, alt) in bars.items()}
    for name, content, _ in bars.values():
        files[name] = content
    codes = {k: (fingerprint(n, c), c, link, alt) for k, (n, c, link, alt) in codes.items()}
    for name, content, _, _ in codes.values():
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
    for key, (name, _, link, alt) in codes.items():
        img = f'<a href="{link}"><img src="./{OUT}/{name}" width="100%" alt="{escape(alt)}" /></a>'
        readme, n = re.subn(rf"<!-- CODE:{key}:START -->.*?<!-- CODE:{key}:END -->",
                            lambda m: f"<!-- CODE:{key}:START -->\n{img}\n<!-- CODE:{key}:END -->",
                            readme, flags=re.S)
        if n != 1:
            raise SystemExit(f"README.md needs one <!-- CODE:{key}:START --> ... END block")
    with open("README.md", "w", encoding="utf-8") as f:
        f.write(readme)
    print(f"wrote {len(files)} pieces to {OUT}/ and updated README.md")


if __name__ == "__main__":
    main()
