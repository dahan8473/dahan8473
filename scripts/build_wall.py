#!/usr/bin/env python3
"""Wall panel: guestbook entries as ASCII sticky notes stuck at random on an ASCII
brick wall. Placement and tilt are seeded from the entries, so the nightly rebuild
keeps them where they are and a new note reshuffles the wall. The last note is a
ghost that points at the "leave a message" link under the image.
Output: assets/wall-{dark,light}.svg
"""
import base64
import hashlib
import json
import os
import random

from theme import FRAME

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "..", "assets")

with open(os.path.join(HERE, "plexmono-sub.ttf"), "rb") as f:
    FONT_B64 = base64.b64encode(f.read()).decode()
FONT_FACE = ("@font-face{font-family:'Plex';"
             f"src:url(data:font/truetype;base64,{FONT_B64}) format('truetype');}}")
MONO = "'Plex',ui-monospace,'SF Mono',Menlo,Consolas,monospace"

W = 960
FS, LH = 11, 13.5
CW = FS * 0.6
COLS, ROWS = 22, 8                      # note size in characters
INNER = COLS - 4

PAPER = {   # sticky-note inks: border/text colour, paper tint
    "dark": ["#f0d861", "#ff9bce", "#7ee2b8", "#79c0ff", "#c3a6ff"],
    "light": ["#9a6700", "#bf3989", "#1a7f37", "#0969da", "#8250df"],
}
INK = {
    "dark": dict(brick="#13263b", text="#e6edf3", tape="#6e7f95", ghost="#3f6f9f"),
    "light": dict(brick="#eaeef2", text="#1f2328", tape="#8c959f", ghost="#8c959f"),
}


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def wrap(msg, width, lines):
    words, out, cur = msg.split(), [], ""
    for w in words:
        while len(w) > width:                       # break very long words
            if cur:
                out.append(cur); cur = ""
            out.append(w[:width]); w = w[width:]
        if len(cur) + len(w) + (1 if cur else 0) <= width:
            cur = f"{cur} {w}" if cur else w
        else:
            out.append(cur); cur = w
    if cur:
        out.append(cur)
    if len(out) > lines:
        out = out[:lines]
        out[-1] = out[-1][:width - 1] + "~"
    return out


def note_rows(head, body, foot):
    """ASCII sticky note, COLS x ROWS, folded bottom-right corner."""
    tape = "[====]"
    top = "." + "-" * ((COLS - 2 - len(tape)) // 2) + tape
    top += "-" * (COLS - 1 - len(top)) + "."
    rows = [top]
    lines = [head, ""] + body
    while len(lines) < ROWS - 3:
        lines.append("")
    lines.append(foot.rjust(INNER - 2))         # clear of the folded corner
    for ln in lines[:ROWS - 3]:
        rows.append("| " + ln.ljust(INNER) + " |")
    rows.append("| " + lines[ROWS - 3].ljust(INNER)[:INNER - 1] + "  /")
    rows.append("'" + "-" * (COLS - 4) + "-'")
    return rows


def build(theme):
    t, k = FRAME[theme], INK[theme]
    entries = json.load(open(os.path.join(HERE, "wall.json")))
    seed = int(hashlib.sha1(json.dumps(entries, sort_keys=True).encode()).hexdigest(), 16)
    rng = random.Random(seed)

    notes = [(e, False) for e in reversed(entries)] + [(None, True)]       # newest first, ghost last
    nrows = 1 if len(notes) <= 5 else 2              # a short wall until it fills up
    H = 24 + nrows * 153
    # brick wall
    ncol = int(W / CW) + 2
    bricks = []
    for r in range(int(H / LH) + 1):
        row = ("|_______" * (ncol // 8 + 2))
        off = 4 if r % 2 else 0
        bricks.append(f'<text x="{-off * CW - 4:.1f}" y="{(r + 1) * LH:.1f}">{row[:ncol + 4]}</text>')

    slots = [(c, r) for r in range(nrows) for c in range(5)]
    rng.shuffle(slots)
    nw, nh = COLS * CW, ROWS * LH
    cell_w, cell_h = (W - 40) / 5, (H - 24) / nrows
    inks = PAPER[theme][:]
    rng.shuffle(inks)

    out = []
    for i, (e, ghost) in enumerate(notes[:10]):
        c, r = slots[i]
        cx = 20 + c * cell_w + cell_w / 2 + rng.uniform(-16, 16)
        cy = 12 + r * cell_h + cell_h / 2 + rng.uniform(-10, 10)
        rot = rng.uniform(-7, 7)
        if ghost:
            rows = note_rows("+ your note here", ["link under this", "image"], "")
            col, paper, txt, op = k["ghost"], "none", k["ghost"], ".9"
        else:
            user = "@" + e["user"]
            user = user if len(user) <= INNER else user[:INNER - 1] + "~"
            rows = note_rows(user, wrap(e["msg"], INNER, 3), e["date"].lower())
            col = inks[i % len(inks)]
            paper, txt, op = col, k["text"], "1"
        x0, y0 = -nw / 2, -nh / 2
        frame_txt = "".join(
            f'<text x="{x0:.1f}" y="{y0 + (j + 1) * LH - 3:.1f}">{esc(row)}</text>' for j, row in enumerate(rows))
        # the words sit over the ASCII frame in the brighter text colour
        words = []
        for j, row in enumerate(rows[1:-1], start=1):
            inner = row[2:2 + INNER]
            if inner.strip():
                words.append(f'<text x="{x0 + 2 * CW:.1f}" y="{y0 + (j + 1) * LH - 3:.1f}">{esc(inner)}</text>')
        tape_x = x0 + rows[0].index("[") * CW
        out.append(
            f'<g transform="translate({cx:.1f},{cy:.1f}) rotate({rot:.1f})" opacity="{op}">'
            f'<g class="wn" style="animation-delay:{0.2 + i * 0.12:.2f}s">'
            f'<rect x="{x0 + CW * 0.5:.1f}" y="{y0 + LH * 0.4:.1f}" width="{nw - CW:.1f}" height="{nh - LH * 0.6:.1f}" '
            f'rx="2" fill="{paper}" fill-opacity="{.10 if theme == "dark" else .08}"/>'
            f'<g fill="{col}" class="wf">{frame_txt.replace(esc(rows[0]), esc(rows[0]).replace("[====]", "      "))}</g>'
            f'<text x="{tape_x:.1f}" y="{y0 + LH - 3:.1f}" fill="{k["tape"]}">[====]</text>'
            f'<g fill="{txt}" class="ww">{"".join(words)}</g>'
            f'</g></g>')

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">
  <style>
    {FONT_FACE}
    .wl text {{ font-family:{MONO}; font-size:{FS}px; white-space:pre; }}
    .wl .wb text {{ fill:{k['brick']}; }}
    .wl .wf text {{ fill:inherit; }}
    .wn {{ transform-box:fill-box; transform-origin:center; animation:wslap .4s cubic-bezier(.2,1.6,.4,1) both; }}
    @keyframes wslap {{ from {{ opacity:0; transform:scale(1.25); }} to {{ opacity:1; transform:none; }} }}
  </style>
  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="12" fill="{t['bg']}" stroke="{t['border']}"/>
  <g class="wl" xml:space="preserve">
  <g class="wb">{''.join(bricks)}</g>
  {''.join(out)}
  </g>
</svg>
"""


os.makedirs(ASSETS, exist_ok=True)
for name in ("dark", "light"):
    with open(os.path.join(ASSETS, f"wall-{name}.svg"), "w") as f:
        f.write(build(name))
