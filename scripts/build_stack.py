#!/usr/bin/env python3
"""Stack panel: the tech logos as balls that drop into a glass tank, in blue ASCII.

The scene is simulated and rendered in Blender (studio build github-stack-tank);
stack_tank.json holds what that produced: one ASCII sprite per ball (body + logo)
and each ball's track in panel pixels. This script only turns it into CSS
keyframes, so the build needs no Blender and no network.
Balls squash and stretch on impact (a damped spring kicked by the sim's contact forces).
Timeline: drop, each ball's name tag appears as it comes to rest, hold, trapdoor floor opens and drains, loop.
With no animation the settled pile is shown with its names.
Output: assets/stack-{dark,light}.svg
"""
import base64
import json
import math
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
BRAND = {lg["slug"]: lg["hex"] for lg in json.load(open(os.path.join(HERE, "logos.json")))}
W, H = 960, 460
HOLD = 9.0     # seconds the settled pile stays, names shown
FS, CW, FPS = D["fs"], D["cw"], D["fps"]
SETTLE, END = D["settle"], D["end"]
TOTAL = (END - 1) / FPS + HOLD + 1 / FPS

INK = {
    "dark": dict(body="#3b7dd0", logo="#dbeeff", tank="#4a78b0"),
    "light": dict(body="#b4cdea", logo="#0a3069", tank="#57606a"),
}


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def t_of(frame):
    """Seconds into the loop for a sim frame index (0-based); the hold sits after SETTLE."""
    t = frame / FPS
    return t + HOLD if frame >= SETTLE else t


def num(v, d=1):
    """Short number: no trailing zeros, no leading zero."""
    t = f"{v:.{d}f}".rstrip("0").rstrip(".") if d else f"{v:.0f}"
    t = t.replace("-0.", "-.") if t.startswith("-0.") else (t[1:] if t.startswith("0.") else t)
    return t if t not in ("", "-") else "0"


def pct(frame):
    return f"{num(t_of(frame) / TOTAL * 100, 2)}%"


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


FALL = "animation-timing-function:cubic-bezier(.333,0,.667,.333)"   # progress = t^2: free fall from rest


def keyframes(name, stops, fmt, first=""):
    """stops: [(frame, values...)]; the hold is a flat stretch between SETTLE-1 and SETTLE.
    first: extra declarations for the opening segment (the free-fall easing)."""
    body = []
    for k, s in enumerate(stops):
        extra = f";{first}" if k == 0 and first else ""
        body.append(f"{pct(s[0])}{{transform:{fmt(*s[1:])}{extra}}}")
    body.append(f"100%{{transform:{fmt(*stops[-1][1:])}}}")  # restart jumps back instantly
    return f"@keyframes {name}{{{''.join(body)}}}"


def settled(track):
    """Values at the settle frame (interpolated from the kept keyframes)."""
    n = len(track[0])
    for a, b in zip(track, track[1:]):
        if a[0] <= SETTLE - 1 <= b[0]:
            u = (SETTLE - 1 - a[0]) / (b[0] - a[0]) if b[0] != a[0] else 0
            return [a[k] + u * (b[k] - a[k]) for k in range(1, n)]
    return track[-1][1:]


def with_hold(track):
    """Insert the settle pose on both sides of the hold so nothing drifts during it."""
    pose = settled(track)
    pre = [p for p in track if p[0] < SETTLE - 1]
    post = [p for p in track if p[0] > SETTLE - 1]
    return pre + [[SETTLE - 1] + pose, [SETTLE] + pose] + post


def logo_ink(hex_, theme):
    """Brand colour pushed away from the blue ball body: lighter on dark, deeper on light.
    Black or white marks take the theme's text colour."""
    r, g, b = (int(hex_[i:i + 2], 16) / 255 for i in (0, 2, 4))
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    spread = max(r, g, b) - min(r, g, b)
    if spread < 0.12:                                   # black, white, grey marks
        return "#e6edf3" if theme == "dark" else "#1f2328"
    import colorsys
    hue = colorsys.rgb_to_hsv(r, g, b)[0] * 360
    bluish = 185 <= hue <= 250                           # same family as the ball body
    if theme == "dark":
        k = 0.66 if bluish else (0.45 if lum < 0.45 else 0.2)   # mix toward white
        r, g, b = (c + (1 - c) * k for c in (r, g, b))
    else:
        k = 0.66 if lum > 0.55 else (0.55 if bluish else 0.45)   # mix toward black
        r, g, b = (c * (1 - k) for c in (r, g, b))
    return "#" + "".join(f"{round(c * 255):02x}" for c in (r, g, b))


def squash_matrix(amt, axis_deg):
    """Scale 1-amt along the impact axis and 1+0.6*amt across it, as one symmetric matrix."""
    c, s_ = math.cos(math.radians(axis_deg)), math.sin(math.radians(axis_deg))
    sx, sy = 1 - amt, 1 + 0.6 * amt
    a, d, b = sx * c * c + sy * s_ * s_, sx * s_ * s_ + sy * c * c, (sx - sy) * s_ * c
    return f"matrix({num(a, 3)},{num(b, 3)},{num(b, 3)},{num(d, 3)},0,0)"


def build(theme_name):
    fr, ink = FRAME[theme_name], INK[theme_name]
    css, layers, tags = [], [], []
    # name tags: each one appears the moment its ball comes to rest, all leave before the drain
    t_o = t_of(SETTLE) - 0.6
    t_out, t_out2 = t_o / TOTAL * 100, (t_o + 0.3) / TOTAL * 100
    for i, (name, b) in enumerate(D["balls"].items()):
        x, y = settled(b["track"])
        a, = settled(b["rot"])
        css.append(keyframes(f"stm{i}", with_hold(b["track"]),
                             lambda px, py: f"translate({num(px)}px,{num(py)}px)", FALL))
        css.append(keyframes(f"str{i}", with_hold(b["rot"]), lambda deg: f"rotate({num(deg, 0)}deg)"))
        # jelly: squash along the impact axis, volume roughly kept; flat through the hold
        sq = b["squash"]
        sq = ([p for p in sq if p[0] < SETTLE - 1] + [[SETTLE - 1, 0, sq[0][2]], [SETTLE, 0, sq[0][2]]]
              + [p for p in sq if p[0] > SETTLE])
        css.append(keyframes(f"sts{i}", sq, squash_matrix))
        # resting sag under the balls above, pivoting on the contact at the bottom;
        # it springs back (stretch, then settle) when the trapdoor drops the pile
        g, R = b["sag"], D["r_px"]
        S0 = SETTLE - 1
        sag = [(0, 0), (S0 - 30, 0), (S0, g), (S0 + 1, g), (S0 + 4, -0.4 * g), (S0 + 7, 0.15 * g),
               (S0 + 11, 0), (END - 1, 0)]
        sag_fmt = lambda a: f"matrix({num(1 + 0.6 * a, 3)},0,0,{num(1 - a, 3)},0,{num(R * a)})"
        css.append(keyframes(f"stg{i}", sag, sag_fmt))
        layers.append(
            f'<g class="stm" style="animation-name:stm{i}" transform="translate({x:.1f},{y:.1f})">'
            f'<g class="stm" style="animation-name:stg{i}" transform="{sag_fmt(g)}">'
            f'<g class="stm" style="animation-name:sts{i}">'
            # body and logo roll as one piece: the body's logo-shaped gaps must turn with the logo
            f'<g class="stm" style="animation-name:str{i}" transform="rotate({a:.1f})">'
            f'{sprite(b["body"], "stb")}'
            f'<g fill="{logo_ink(BRAND[name], theme_name)}">{sprite(b["logo"], "stl")}</g>'
            f'</g></g></g></g>')
        # name tag over the settled ball; fades in left to right once the pile is still
        label = D["labels"][name]
        lw = len(label) * 0.6 * 11 + 10
        ly = y + D["r_px"] * 0.86          # below the logo, on the ball's lower edge
        t_in = t_of(b["rest"]) / TOTAL * 100
        css.append(f"@keyframes stn{i}{{0%{{opacity:0}}{num(t_in, 2)}%{{opacity:0}}"
                   f"{num(t_in + 0.12 / TOTAL * 100, 2)}%{{opacity:1}}{num(t_out, 2)}%{{opacity:1}}"
                   f"{num(t_out2, 2)}%{{opacity:0}}100%{{opacity:0}}}}")
        tags.append(
            f'<g class="stn" style="animation-name:stn{i}">'
            f'<rect x="{x - lw / 2:.1f}" y="{ly - 8.5:.1f}" width="{lw:.1f}" height="16" rx="4" '
            f'fill="{fr["bg"]}" fill-opacity=".88" stroke="{fr["border"]}"/>'
            f'<text class="stt" x="{x:.1f}" y="{ly + 3.8:.1f}" text-anchor="middle">{esc(label)}</text></g>')

    # tank: two wall columns and a two-leaf trapdoor floor
    fx, fy = D["floor"]
    iw, tp = D["inner_w_px"], D["t_px"]
    rows = int(H // FS)
    wall = "".join(f'<text class="stw" x="{{x:.1f}}" y="{(r + 1) * FS - 1:.1f}">|</text>' for r in range(rows))
    walls = wall.format(x=fx - tp - CW) + wall.format(x=fx + iw + tp)
    leaf = "=" * int(iw / 2 / CW)
    door_stops = [(f, a) for f, a in D["doors"]]
    css.append(keyframes("stdl", door_stops, lambda deg: f"rotate({num(deg, 0)}deg)"))
    css.append(keyframes("stdr", door_stops, lambda deg: f"rotate({num(-deg, 0)}deg)"))
    doors = (f'<g transform="translate({fx:.1f},{fy:.1f})"><g class="stm" style="animation-name:stdl">'
             f'<text class="stw" x="0" y="{FS / 2:.1f}">{leaf}</text></g></g>'
             f'<g transform="translate({fx + iw:.1f},{fy:.1f})"><g class="stm" style="animation-name:stdr">'
             f'<text class="stw" x="{-len(leaf) * CW:.1f}" y="{FS / 2:.1f}">{leaf}</text></g></g>')

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">
  <style>
    {FONT_FACE}
    .stk text {{ font-family:{MONO}; font-size:{FS}px; white-space:pre; }}
    .stb {{ fill:{ink['body']}; }}
    .stw {{ fill:{ink['tank']}; }}
    .stl {{ font-weight:{700 if theme_name == "light" else 400}; }}
    .stk .stt {{ font-size:11px; fill:{fr['cmd']}; }}
    .stn {{ animation-duration:{TOTAL:.3f}s; animation-timing-function:linear; animation-iteration-count:infinite; }}
    .stm {{ animation-duration:{TOTAL:.3f}s; animation-timing-function:linear; animation-iteration-count:infinite; }}
    {chr(10).join(css)}
  </style>
  <defs><clipPath id="stclip"><rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="{RADIUS}"/></clipPath></defs>
  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="{RADIUS}" fill="{fr['bg']}" stroke="{fr['border']}"/>
  <g class="stk" clip-path="url(#stclip)" xml:space="preserve">
  {walls}
  {doors}
  {chr(10).join(layers)}
  {chr(10).join(tags)}
  </g>
</svg>
"""


os.makedirs(ASSETS, exist_ok=True)
for name in ("dark", "light"):
    with open(os.path.join(ASSETS, f"stack-{name}.svg"), "w") as f:
        f.write(build(name))
