#!/usr/bin/env python3
"""Compose the whole profile into ONE svg per theme (assets/profile-{d,l}.svg).

Each section is one card: a terminal title bar inside the same frame as its panel
(banner, projects, stack, snake, wall), stacked top to bottom. Everything is one <img>
tag in the README; clickable links live in a compact markdown row below it.

Run after build_banner / build_work / build_stack / build_snake / build_wall.
"""
import base64
import os
import re

from theme import DOTS, FRAME, RADIUS

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "..", "assets")

with open(os.path.join(HERE, "plexmono-sub.ttf"), "rb") as f:
    FONT_B64 = base64.b64encode(f.read()).decode()
FONT_FACE = ("@font-face{font-family:'Plex';"
             f"src:url(data:font/truetype;base64,{FONT_B64}) format('truetype');}}")
MONO = "'Plex',ui-monospace,'SF Mono',Menlo,Consolas,monospace"

GAP = 14          # vertical gap between panels
WIDTH = 960

def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def piece(name):
    """Return (inner_svg, W, H) for a built panel, stripped of its <svg> wrapper."""
    s = open(os.path.join(ASSETS, name)).read()
    m = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', s)
    W, H = float(m.group(1)), float(m.group(2))
    inner = s[s.index(">", s.index("<svg")) + 1: s.rindex("</svg>")]
    return inner, W, H


def nest(name, y):
    inner, W, H = piece(name)
    h = WIDTH * H / W
    return f'<svg x="0" y="{y:.1f}" width="{WIDTH}" height="{h:.1f}" viewBox="0 0 {W:g} {H:g}">{inner}</svg>', h


BAR = 40


def card(theme, key, cmd, right, panel, y):
    """One card: the terminal title bar sits inside the frame, the panel fills the rest.
    The panel's own frame border is dropped so there is a single outline."""
    t = FRAME[theme]
    inner, W, H = piece(panel)
    inner = re.sub(r'(<rect x="1" y="1" width="[\d.]+" height="[\d.]+" rx="\d+" fill="[^"]+") stroke="[^"]+"',
                   r"\1", inner)
    inner = re.sub(r'<rect x="1" y="1" width="[\d.]+" height="[\d.]+" rx="\d+" fill="none" stroke="[^"]+"/>', "", inner)
    ph = WIDTH * H / W
    h = BAR + ph
    dots = "".join(f'<circle cx="{22 + i * 18}" cy="{BAR / 2}" r="6" fill="{c}"/>' for i, c in enumerate(DOTS))
    ty = BAR / 2 + 15 * 0.35
    svg = f"""<svg x="0" y="{y:.1f}" width="{WIDTH}" height="{h:.1f}" viewBox="0 0 {WIDTH} {h:.1f}">
  <defs><clipPath id="card-{key}"><rect x="1" y="1" width="{WIDTH - 2}" height="{h - 2:.1f}" rx="{RADIUS}"/></clipPath></defs>
  <g clip-path="url(#card-{key})">
    <rect x="0" y="0" width="{WIDTH}" height="{h:.1f}" fill="{t['bg']}"/>
    <svg x="0" y="{BAR}" width="{WIDTH}" height="{ph:.1f}" viewBox="0 0 {W:g} {H:g}">{inner}</svg>
    <rect x="0" y="0" width="{WIDTH}" height="{BAR}" fill="{t['bar']}"/>
    <line x1="0" y1="{BAR}" x2="{WIDTH}" y2="{BAR}" stroke="{t['border']}"/>
  </g>
  {dots}
  <line x1="90" y1="9" x2="90" y2="{BAR - 9}" stroke="{t['border']}"/>
  <text x="106" y="{ty:.1f}" font-family="{MONO}" font-size="15"><tspan fill="{t['user']}" font-weight="700">david@tethos</tspan><tspan fill="{t['dim']}"> ~ % </tspan><tspan fill="{t['cmd']}">{esc(cmd)}</tspan></text>
  <text x="{WIDTH - 22}" y="{ty:.1f}" font-family="{MONO}" font-size="15" text-anchor="end" fill="{t['dim']}">{esc(right)}</text>
  <rect x="1" y="1" width="{WIDTH - 2}" height="{h - 2:.1f}" rx="{RADIUS}" fill="none" stroke="{t['border']}"/>
</svg>"""
    return svg, h


def compose(theme):
    parts, y = [], 0

    def add(svg_h):
        nonlocal y
        svg, h = svg_h
        parts.append(svg)
        y += h + GAP

    add(card(theme, "intro", "whoami", "who i am", f"banner-{theme}.svg", y))
    add(nest(f"work-{theme}.svg", y))      # already a card: title bar + project table
    add(card(theme, "stack", "cat stack", "what i build with", f"stack-{theme}.svg", y))
    add(card(theme, "commits", "git log", "davids commits this year", f"snake-{theme}.svg", y))
    add(card(theme, "wall", "wall", "leave a message", f"wall-{theme}.svg", y))
    total_h = y - GAP + 6

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {total_h:.0f}" width="{WIDTH}">
  <style>{FONT_FACE}</style>
  {''.join(parts)}
</svg>
"""


for name in ("dark", "light"):
    with open(os.path.join(ASSETS, f"profile-{name}.svg"), "w") as f:
        f.write(compose(name))
size = os.path.getsize(os.path.join(ASSETS, "profile-dark.svg"))
print(f"built profile-dark.svg profile-light.svg ({size//1024}KB each)")
