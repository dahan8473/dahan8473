#!/usr/bin/env python3
"""Stack panel: the tech logos as balls that drop into a glass tank, in blue ASCII.

The scene is simulated and rendered in Blender (studio build github-stack-tank);
stack_tank.json holds what that produced: one ASCII sprite per ball (body + logo)
and each ball's track in panel pixels. This script only turns it into CSS
keyframes, so the build needs no Blender and no network.
Timeline: drop, hold the settled pile, trapdoor floor opens and drains, loop.
With no animation the settled pile is shown.
Output: assets/stack-{dark,light}.svg
"""
import base64
import json
import os

from theme import FRAME, RADIUS

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "..", "assets")

with open(os.path.join(HERE, "plexmono-sub.ttf"), "rb") as f:
    FONT_B64 = base64.b64encode(f.read()).decode()
FONT_FACE = ("@font-face{font-family:'Plex';"
             f"src:url(data:font/truetype;base64,{FONT_B64}) format('truetype');}}")
MONO = "'Plex',ui-monospace,'SF Mono',Menlo,Consolas,monospace"

D = json.load(open(os.path.join(HERE, "stack_tank.json")))
W, H = 960, 380
HOLD = 7.0     # seconds the settled pile stays
FS, CW, FPS = D["fs"], D["cw"], D["fps"]
SETTLE, END = D["settle"], D["end"]
TOTAL = (END - 1) / FPS + HOLD + 1 / FPS

INK = {
    "dark": dict(body="#3b7dd0", logo="#dbeeff", tank="#4a78b0"),
    "light": dict(body="#7aa9e0", logo="#0a3069", tank="#57606a"),
}


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def t_of(frame):
    """Seconds into the loop for a sim frame index (0-based); the hold sits after SETTLE."""
    t = frame / FPS
    return t + HOLD if frame >= SETTLE else t


def pct(frame):
    return f"{t_of(frame) / TOTAL * 100:.3f}%"


def sprite(rows, cls):
    ch, rh = D["half"]
    out = []
    for r, line in enumerate(rows):
        st = line.rstrip()
        if not st.strip():
            continue
        lead = len(st) - len(st.lstrip())
        out.append(f'<text class="{cls}" x="{(lead - ch) * CW:.1f}" y="{(r + 1 - rh) * FS - 1:.1f}">'
                   f'{esc(st.lstrip())}</text>')
    return "".join(out)


def keyframes(name, stops, fmt):
    """stops: [(frame, values...)]; the hold is a flat stretch between SETTLE-1 and SETTLE."""
    body = []
    for s in stops:
        body.append(f"{pct(s[0])}{{transform:{fmt(*s[1:])}}}")
    body.append(f"100%{{transform:{fmt(*stops[-1][1:])}}}")  # restart jumps back instantly
    return f"@keyframes {name}{{{''.join(body)}}}"


def settled(track):
    """Pose at the settle frame (interpolated from the kept keyframes)."""
    for a, b in zip(track, track[1:]):
        if a[0] <= SETTLE - 1 <= b[0]:
            u = (SETTLE - 1 - a[0]) / (b[0] - a[0]) if b[0] != a[0] else 0
            return [a[k] + u * (b[k] - a[k]) for k in (1, 2, 3)]
    return track[-1][1:]


def with_hold(track):
    """Insert the settle pose on both sides of the hold so nothing drifts during it."""
    pose = settled(track)
    pre = [p for p in track if p[0] < SETTLE - 1]
    post = [p for p in track if p[0] > SETTLE - 1]
    return pre + [[SETTLE - 1] + pose, [SETTLE] + pose] + post


def build(theme_name):
    fr, ink = FRAME[theme_name], INK[theme_name]
    css, layers = [], []
    for i, (name, b) in enumerate(D["balls"].items()):
        tr = with_hold(b["track"])
        x, y, a = settled(b["track"])
        css.append(keyframes(f"stm{i}", [(p[0], p[1], p[2]) for p in tr],
                             lambda px, py: f"translate({px:.1f}px,{py:.1f}px)"))
        css.append(keyframes(f"str{i}", [(p[0], p[3]) for p in tr],
                             lambda deg: f"rotate({deg:.1f}deg)"))
        layers.append(
            f'<g class="stm" style="animation-name:stm{i}" transform="translate({x:.1f},{y:.1f})">'
            f'{sprite(b["body"], "stb")}'
            f'<g class="stm" style="animation-name:str{i}" transform="rotate({a:.1f})">{sprite(b["logo"], "stl")}</g>'
            f'</g>')

    # tank: two wall columns and a two-leaf trapdoor floor
    fx, fy = D["floor"]
    iw, tp = D["inner_w_px"], D["t_px"]
    rows = int(H // FS)
    wall = "".join(f'<text class="stw" x="{{x:.1f}}" y="{(r + 1) * FS - 1:.1f}">|</text>' for r in range(rows))
    walls = wall.format(x=fx - tp - CW) + wall.format(x=fx + iw + tp)
    leaf = "=" * int(iw / 2 / CW)
    door_stops = [(f, a) for f, a in D["doors"]]
    css.append(keyframes("stdl", door_stops, lambda deg: f"rotate({deg:.1f}deg)"))
    css.append(keyframes("stdr", door_stops, lambda deg: f"rotate({-deg:.1f}deg)"))
    doors = (f'<g transform="translate({fx:.1f},{fy:.1f})"><g class="stm" style="animation-name:stdl">'
             f'<text class="stw" x="0" y="{FS / 2:.1f}">{leaf}</text></g></g>'
             f'<g transform="translate({fx + iw:.1f},{fy:.1f})"><g class="stm" style="animation-name:stdr">'
             f'<text class="stw" x="{-len(leaf) * CW:.1f}" y="{FS / 2:.1f}">{leaf}</text></g></g>')

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">
  <style>
    {FONT_FACE}
    .stk text {{ font-family:{MONO}; font-size:{FS}px; white-space:pre; }}
    .stb {{ fill:{ink['body']}; }}
    .stl {{ fill:{ink['logo']}; }}
    .stw {{ fill:{ink['tank']}; }}
    .stm {{ animation-duration:{TOTAL:.3f}s; animation-timing-function:linear; animation-iteration-count:infinite; }}
    {chr(10).join(css)}
  </style>
  <defs><clipPath id="stclip"><rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="{RADIUS}"/></clipPath></defs>
  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="{RADIUS}" fill="{fr['bg']}" stroke="{fr['border']}"/>
  <g class="stk" clip-path="url(#stclip)" xml:space="preserve">
  {walls}
  {doors}
  {chr(10).join(layers)}
  </g>
</svg>
"""


os.makedirs(ASSETS, exist_ok=True)
for name in ("dark", "light"):
    with open(os.path.join(ASSETS, f"stack-{name}.svg"), "w") as f:
        f.write(build(name))
