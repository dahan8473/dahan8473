#!/usr/bin/env python3
"""Projects panel: one card holding its own title bar and an `ls`-style table in the
banner's BIOS palette. Rows boot in one after another; with no animation all show.
Output: assets/work-{dark,light}.svg
"""
import base64
import os

from theme import DOTS, FRAME, RADIUS

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "..", "assets")

with open(os.path.join(HERE, "plexmono-sub.ttf"), "rb") as f:
    FONT_B64 = base64.b64encode(f.read()).decode()
FONT_FACE = ("@font-face{font-family:'Plex';"
             f"src:url(data:font/truetype;base64,{FONT_B64}) format('truetype');}}")
MONO = "'Plex',ui-monospace,'SF Mono',Menlo,Consolas,monospace"

# (name, what · stack, status)
PROJECTS = [
    ("tethos island", "cozy multiplayer island game, solo · three.js · colyseus", "building"),
    ("wren", "run a whole nonprofit from one place · next.js · postgres", "my startup"),
    ("among us irl", "real-life among us on conference badges · c++ · esp32", "1st hack the north"),
    ("tethos.ca", "org platform for 100+ devs, solo · next.js · supabase", "canadian npo"),
    ("tsi brain", "rag engine with cited answers · pgvector · fastapi", "private"),
    ("davidliu.work", "site + a floating head that talks like me · three.js", "live"),
    ("tethotchi", "pet keychain shaped like a tiny crt tv · nrf52 · zephyr", "tethos merch"),
    ("biopilot", "drone footage to crop-health maps · yolov8 · deck.gl", "2nd telus ai"),
    ("bumbot", "auto-applies to jobs for you · playwright · llm", "working"),
    ("kunlun", "clothing brand built on chinese myth · next.js · stripe", "pre-launch"),
    ("snake-and-commits", "contribution graph as a game of snake · svg", "open source"),
]

# banner palette (build_banner.py THEMES) so the card reads as the same machine
INK = {
    "dark": dict(name="#a5d6ff", what="#79c0ff", stack="#3f7fb8", tag="#58a6ff",
                 head="#3f6f9f", rule="#1b3a5c", stripe="#0d1520"),
    "light": dict(name="#0550ae", what="#0969da", stack="#57606a", tag="#218bff",
                  head="#8c959f", rule="#d0d7de", stripe="#f6f8fa"),
}

W = 960
BAR = 40
FS = 13.5
ROW = 26
X_NAME, X_WHAT, X_STACK, X_TAG = 36, 220, 570, W - 36


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def build(theme):
    t, k = FRAME[theme], INK[theme]
    top = BAR + 34                      # column heads sit under the bar
    first = top + 30
    h = first + (len(PROJECTS) - 1) * ROW + 24
    dots = "".join(f'<circle cx="{22 + i * 18}" cy="{BAR / 2}" r="6" fill="{c}"/>' for i, c in enumerate(DOTS))
    ty = BAR / 2 + 15 * 0.35

    rows = []
    for i, (nm, desc, tag) in enumerate(PROJECTS):
        what, _, stack = desc.partition(" · ")
        y = first + i * ROW
        stripe = (f'<rect x="14" y="{y - ROW / 2 - 4.5:.1f}" width="{W - 28}" height="{ROW}" rx="4" fill="{k["stripe"]}"/>'
                  if i % 2 == 0 else "")
        rows.append(
            f'<g class="wr" style="animation-delay:{0.25 + i * 0.09:.2f}s">{stripe}'
            f'<text x="{X_NAME}" y="{y}" class="wn">{esc(nm)}</text>'
            f'<text x="{X_WHAT}" y="{y}" class="ww">{esc(what)}</text>'
            f'<text x="{X_STACK}" y="{y}" class="ws">{esc(stack)}</text>'
            f'<text x="{X_TAG}" y="{y}" class="wt" text-anchor="end">[ {esc(tag)} ]</text></g>')

    heads = "".join(
        f'<text x="{x}" y="{top}" class="wh"{a}>{lbl}</text>'
        for x, lbl, a in ((X_NAME, "NAME", ""), (X_WHAT, "WHAT", ""), (X_STACK, "STACK", ""),
                          (X_TAG, "STATUS", ' text-anchor="end"')))

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" width="{W}" height="{h}">
  <style>
    {FONT_FACE}
    .wk text {{ font-family:{MONO}; font-size:{FS}px; }}
    .wk .wb {{ font-size:15px; }}
    .wn {{ fill:{k['name']}; font-weight:700; }}
    .ww {{ fill:{k['what']}; }}
    .ws {{ fill:{k['stack']}; }}
    .wt {{ fill:{k['tag']}; }}
    .wk .wh {{ fill:{k['head']}; font-size:11.5px; letter-spacing:2px; }}
    .wr {{ animation:wboot .35s steps(3) both; }}
    @keyframes wboot {{ from {{ opacity:0; transform:translateX(-6px); }} to {{ opacity:1; transform:none; }} }}
  </style>
  <defs><clipPath id="wkclip"><rect x="1" y="1" width="{W - 2}" height="{h - 2}" rx="{RADIUS}"/></clipPath></defs>
  <g class="wk">
  <rect x="1" y="1" width="{W - 2}" height="{h - 2}" rx="{RADIUS}" fill="{t['bg']}"/>
  <g clip-path="url(#wkclip)">
    <rect x="0" y="0" width="{W}" height="{BAR}" fill="{t['bar']}"/>
    <line x1="0" y1="{BAR}" x2="{W}" y2="{BAR}" stroke="{t['border']}"/>
  </g>
  {dots}
  <line x1="90" y1="9" x2="90" y2="{BAR - 9}" stroke="{t['border']}"/>
  <text class="wb" x="106" y="{ty:.1f}"><tspan fill="{t['user']}" font-weight="700">david@tethos</tspan><tspan fill="{t['dim']}"> ~ % </tspan><tspan fill="{t['cmd']}">ls -t ~/projects</tspan></text>
  <text class="wb" x="{W - 22}" y="{ty:.1f}" text-anchor="end" fill="{t['dim']}">what i'm building</text>
  {heads}
  <line x1="{X_NAME}" y1="{top + 10}" x2="{X_TAG}" y2="{top + 10}" stroke="{k['rule']}"/>
  {''.join(rows)}
  <rect x="1" y="1" width="{W - 2}" height="{h - 2}" rx="{RADIUS}" fill="none" stroke="{t['border']}"/>
  </g>
</svg>
"""


os.makedirs(ASSETS, exist_ok=True)
for name in ("dark", "light"):
    with open(os.path.join(ASSETS, f"work-{name}.svg"), "w") as f:
        f.write(build(name))
