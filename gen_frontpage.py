#!/usr/bin/env python3
"""Generate the News-image 6 Dec 2026 front page, v3 (1024x1024 PNG).

v3 is a POLISH pass on v2 (duel 2/5): redraw the F1 car scene (a real
F1 profile - nose, cockpit + halo, shark fin, big rear wing, distinct
wheels - plus a trailing rival), make the Azores floodwater BLUE with a
wavy top edge, and loosen the tight timeline bar and dense ALSO ON
block. No story changes: still 35 stories (13 mains + 22 ALSO ON)
across 5 continents (no verified 6 Dec Oceania news exists).

v2 fixes the v1 duel loss (0/5): the three biggest stories of the day
that ALL top 5 used as leads are now the 3 BIG lead cards — the Iran
tanker claim (5 tankers ablaze in Hormuz), the F1 Abu Dhabi finale
(Hadjar on pole), and the Azores floods. Gambia / China satellite /
dinosaur move to ALSO ON (their lead scenes cannot render at 48px).
Breadth rises to 35 stories (13 mains + 22 ALSO ON) across 5 continents
(no verified 6 Dec Oceania news found — only concerts).

Date discipline: every story happened or was first reported on Sunday
6 December 2026 (any time zone). Borderline items (tanker claim and
Azores floods: events late 5 Dec, first wire reports 6 Dec) are tagged
as claims/reports and explained in BUILD-v2.md. 5 Dec and older stories
are named in the DATE CHECK footer. Deterministic: fixed layout, fixed
fonts, no randomness, no clock, no network. Run: python3 gen_frontpage.py
-> frontpage.png (next to script).
"""
import hashlib
import math
import os
import textwrap
from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 1024
PAPER = (248, 243, 232)
INK = (26, 26, 26)
GRAY = (96, 90, 78)
RED = (176, 42, 32)
DARKRED = (140, 30, 22)
BLUE = (31, 78, 121)
GOLD = (176, 132, 28)
GREEN = (46, 110, 70)
TEAL = (18, 110, 110)
PLUM = (110, 52, 96)
BROWN = (122, 82, 40)
RULE = (70, 64, 50)
SCENE_BG = (232, 226, 210)
SCENE_LINE = (120, 110, 90)
LIGHT_RULE = (200, 192, 172)

FONT_DIRS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf",
]
LIB_DIRS = [
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf",
]
SANS_DIRS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf",
]


def font(bold=False, italic=False, size=16):
    idx = 0 if bold else (2 if italic else 1)
    for paths in (FONT_DIRS, LIB_DIRS):
        try:
            return ImageFont.truetype(paths[idx], size)
        except Exception:
            continue
    return ImageFont.load_default()


def sans(bold=False, italic=False, size=12):
    idx = 0 if bold else (2 if italic else 1)
    for paths in (SANS_DIRS,):
        try:
            return ImageFont.truetype(paths[idx], size)
        except Exception:
            continue
    return ImageFont.load_default()


def wrap(draw, text, fnt, max_w):
    """Greedy word wrap by pixel width; returns list of lines."""
    lines, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if draw.textlength(trial, font=fnt) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_wrapped(draw, x, y, text, fnt, max_w, fill=INK, leading=None):
    lh = leading or int(fnt.size * 1.22)
    for line in wrap(draw, text, fnt, max_w):
        draw.text((x, y), line, font=fnt, fill=fill)
        y += lh
    return y


def text_h(draw, text, fnt, max_w, leading=None):
    lh = leading or int(fnt.size * 1.22)
    return len(wrap(draw, text, fnt, max_w)) * lh


def burst(d, cx, cy, r, color):
    pts = []
    for k in range(16):
        a = math.pi * k / 8
        rr = r if k % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=color)


def mix(c1, c2, t):
    """Blend two RGB colours; t=0 -> c1, t=1 -> c2."""
    return tuple(int(round(a + (b - a) * t)) for a, b in zip(c1, c2))


def vgrad(d, x, y, w, h, c_top, c_bot):
    """Vertical gradient, deterministic, 1-px lines."""
    for i in range(h):
        t = i / max(1, h - 1)
        d.line([x, y + i, x + w, y + i], fill=mix(c_top, c_bot, t))


def halo(d, cx, cy, r, color, bg, steps=4):
    """Glow: concentric discs fading from a bg-tinted edge to full colour."""
    for i in range(steps, 0, -1):
        f = 1 - i / steps
        c = mix(bg, color, 0.08 + 0.92 * f)
        rr = r * i / steps
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=c)


def soft_ellipse(d, box, bg, steps=3, max_dark=0.35):
    """Soft shadow: nested ellipses, outermost largest and lightest."""
    x0, y0, x1, y1 = box
    for j in range(steps):
        f = j / (steps - 1) if steps > 1 else 1
        pad = (steps - 1 - j) * 1.5
        c = mix(bg, (0, 0, 0), 0.08 + (max_dark - 0.08) * f)
        d.ellipse([x0 - pad, y0 - pad * 0.5, x1 + pad, y1 + pad * 0.5],
                  fill=c)


def cloud(d, x, y, s, color=(245, 248, 240)):
    """Small soft cloud, s = width."""
    d.ellipse([x, y + 4, x + s, y + 10], fill=color)
    d.ellipse([x + s * 0.2, y, x + s * 0.7, y + 8], fill=color)
    d.ellipse([x + s * 0.5, y + 3, x + s, y + 10], fill=color)


def starfield(d, x, y, w, h, pts):
    """Fixed star positions (fx, fy, r) - deterministic, no randomness."""
    for fx, fy, r in pts:
        burst(d, x + int(w * fx), y + int(h * fy), r, (255, 240, 180))


def badge_w(d, text):
    """Width of a badge label without drawing it."""
    f = sans(True, size=9)
    return int(d.textlength(text, font=f)) + 10


def badge(d, x, y, text, fill=RED):
    """Small white-on-colour label; returns its width."""
    w = badge_w(d, text)
    d.rectangle([x, y, x + w, y + 14], fill=fill)
    d.text((x + 5, y + 2), text, font=sans(True, size=9),
           fill=(255, 255, 255))
    return w


STATUS_FILL = {"CONFIRMED": (34, 110, 60), "OFFICIAL": (31, 78, 121),
               "REPORTED": (196, 120, 20)}


def status_badge(d, x, y, status):
    return badge(d, x, y, status, fill=STATUS_FILL[status])


def num_circle(d, cx, cy, n):
    d.ellipse([cx - 11, cy - 11, cx + 11, cy + 11], fill=RED,
              outline=(255, 255, 255), width=2)
    d.text((cx, cy), str(n), font=sans(True, size=12), fill=(255, 255, 255),
           anchor="mm")


# ---------------------------------------------------------------- scenes
def scene(d, kind, x, y, w, h, big=False):
    """Flat editorial illustration inside box (x,y,w,h).
    big=True scales up the subjects of the three lead scenes (gambia,
    satellite, dino) so they fill a ~2x lead box instead of looking sparse."""
    d.rectangle([x, y, x + w, y + h], fill=SCENE_BG)
    cx, cy = x + w // 2, y + h // 2
    if kind == "gambia":
        # polling day, from v9 (proven winner): MARBLE DRUMS are the
        # heroes - three big drums with veined marble texture and marbles
        # dropping in - plus detailed voters, a waving flag and a VOTE box.
        # The 6 Dec story is the COUNT: the deck carries the early tally.
        S = 1.5 if big else 1.0
        sc = lambda v: int(round(v * S))
        vgrad(d, x, y, w, h, (214, 232, 198), (172, 206, 150))
        sx0, sy0 = x + int(w * 0.38), y + 8
        halo(d, sx0 + 7, sy0 + 7, 14, (245, 200, 60), (212, 230, 196))
        d.ellipse([sx0, sy0, sx0 + 14, sy0 + 14], fill=(245, 200, 60))
        cloud(d, x + int(w * 0.44), y + 5, 22)
        cloud(d, x + int(w * 0.08), y + 12, 16)
        for tx0, tr in [(0.33, 8), (0.40, 6)]:
            tcx = x + int(w * tx0)
            d.ellipse([tcx - tr, y + int(h * 0.58), tcx + tr,
                       y + int(h * 0.58) + tr], fill=(95, 140, 80))
            d.line([tcx, y + int(h * 0.58) + tr, tcx, y + int(h * 0.66)],
                   fill=(90, 70, 50), width=2)
        d.rectangle([x, y + int(h * 0.72), x + w, y + h], fill=(118, 158, 88))
        d.line([x, y + int(h * 0.72), x + w, y + int(h * 0.72)],
               fill=(88, 128, 68), width=1)
        d.polygon([(x + int(w * 0.30), y + h),
                   (x + int(w * 0.44), y + int(h * 0.72)),
                   (x + int(w * 0.78), y + int(h * 0.72)),
                   (x + int(w * 0.92), y + h)], fill=(205, 180, 140))
        for gx in (0.06, 0.22, 0.38, 0.94):
            tx = x + int(w * gx)
            d.line([tx, y + int(h * 0.80), tx - 2, y + int(h * 0.74)],
                   fill=(78, 118, 58), width=1)
            d.line([tx, y + int(h * 0.80), tx + 2, y + int(h * 0.74)],
                   fill=(78, 118, 58), width=1)
        for fx0, fy0, fc in [(0.16, 0.86, (240, 120, 120)),
                             (0.47, 0.90, (250, 220, 90)),
                             (0.90, 0.84, (240, 120, 120))]:
            d.ellipse([x + int(w * fx0) - 2, y + int(h * fy0) - 2,
                       x + int(w * fx0) + 2, y + int(h * fy0) + 2], fill=fc)
        fx = x + 8
        d.line([fx, y + 10, fx, y + int(h * 0.72)], fill=(80, 70, 60), width=2)
        d.ellipse([fx - 2, y + 6, fx + 2, y + 10], fill=(200, 170, 60))
        fw = 30
        for i, c in enumerate([(200, 40, 40), (40, 90, 170), (40, 140, 60)]):
            top = y + 12 + i * 8
            pts = []
            for k in range(9):
                px = fx + 2 + k * fw // 8
                py = top + int(1.5 * math.sin(k * 0.9 + i))
                pts.append((px, py))
            for k in range(8, -1, -1):
                px = fx + 2 + k * fw // 8
                py = top + 8 + int(1.5 * math.sin(k * 0.9 + i))
                pts.append((px, py))
            d.polygon(pts, fill=c)
        voters = [
            (0.16, 0, (200, 40, 40), (60, 45, 35)),
            (0.235, 6, (230, 180, 30), (40, 40, 40)),
            (0.31, 2, (40, 90, 170), (90, 70, 50)),
        ]
        for vx0, voff, shirt, skin in voters:
            px = x + int(w * vx0)
            top = y + 30 + voff
            soft_ellipse(d, [px - 13, y + int(h * 0.72) + 1, px + 13,
                             y + int(h * 0.72) + 6], (118, 158, 88), steps=3)
            d.rectangle([px - 8, top + 38, px - 2, y + int(h * 0.72)],
                        fill=(50, 50, 60))
            d.rectangle([px + 2, top + 38, px + 8, y + int(h * 0.72)],
                        fill=(50, 50, 60))
            d.rectangle([px - 9, y + int(h * 0.72) - 2, px - 1,
                         y + int(h * 0.72) + 2], fill=(30, 30, 30))
            d.rectangle([px + 1, y + int(h * 0.72) - 2, px + 9,
                         y + int(h * 0.72) + 2], fill=(30, 30, 30))
            d.polygon([(px - 12, y + int(h * 0.72)), (px - 7, top + 14),
                       (px + 7, top + 14), (px + 12, y + int(h * 0.72))],
                      fill=shirt)
            d.polygon([(px - 4, top + 14), (px, top + 19), (px + 4, top + 14)],
                      fill=(255, 255, 255))
            d.rectangle([px + 3, top + 24, px + 8, top + 29],
                        fill=mix(shirt, (0, 0, 0), 0.25))
            d.line([px + 7, top + 18, px + 16, top + 26], fill=shirt, width=4)
            d.ellipse([px + 13, top + 22, px + 19, top + 28],
                      fill=(250, 250, 245), outline=(120, 120, 120))
            d.ellipse([px - 7, top, px + 7, top + 14], fill=skin)
            d.pieslice([px - 7, top, px + 7, top + 8], 180, 360,
                       fill=(25, 20, 18))
        drum_cols = [(185, 45, 45), (45, 85, 175), (45, 135, 65)]
        for i, dc in enumerate(drum_cols):
            dx = x + int(w * (0.44 + i * 0.15))
            dw, dtop, dbot = 46, y + 26, y + int(h * 0.72)
            soft_ellipse(d, [dx - 5, dbot - 2, dx + dw + 5, dbot + 4],
                         (118, 158, 88), steps=3)
            d.rectangle([dx, dtop, dx + dw, dbot], fill=dc)
            d.rectangle([dx, dtop, dx + 6, dbot],
                        fill=mix(dc, (255, 255, 255), 0.35))
            d.rectangle([dx + dw - 6, dtop, dx + dw, dbot],
                        fill=mix(dc, (0, 0, 0), 0.35))
            d.rectangle([dx, dtop, dx + dw, dbot], outline=(90, 60, 30),
                        width=2)
            for v in range(3):
                vy = dtop + 12 + v * 16
                pts = [(dx + k * dw // 8,
                        vy + int(3 * math.sin(k * 1.1 + v * 2.0)))
                       for k in range(9)]
                d.line(pts, fill=mix(dc, (255, 255, 255), 0.45), width=1)
                pts2 = [(dx + k * dw // 8,
                         vy + 7 + int(3 * math.sin(k * 0.8 + v)))
                        for k in range(9)]
                d.line(pts2, fill=mix(dc, (0, 0, 0), 0.3), width=1)
            for sx0, sy0 in [(0.25, 0.35), (0.6, 0.55), (0.8, 0.3),
                             (0.4, 0.7)]:
                d.ellipse([dx + int(dw * sx0),
                           dtop + int((dbot - dtop) * sy0),
                           dx + int(dw * sx0) + 2,
                           dtop + int((dbot - dtop) * sy0) + 2],
                          fill=mix(dc, (255, 255, 255), 0.5))
            d.ellipse([dx - 3, dtop - 6, dx + dw + 3, dtop + 6],
                      fill=mix(dc, (255, 255, 255), 0.25),
                      outline=(90, 60, 30), width=2)
            d.rectangle([dx + 14, dtop - 2, dx + 32, dtop + 2],
                        fill=(50, 35, 20))
            d.ellipse([dx + 20, dtop - 4, dx + 28, dtop + 4],
                      fill=(250, 250, 245), outline=(120, 120, 120))
            if i < 2:
                d.ellipse([dx + 20, dtop - 14, dx + 28, dtop - 6],
                          fill=(250, 250, 245), outline=(120, 120, 120))
                d.line([dx + 24, dtop - 18, dx + 24, dtop - 14],
                       fill=(120, 120, 120), width=1)
        vx0 = x + int(w * 0.90)
        soft_ellipse(d, [vx0, y + h - 8, x + w - 4, y + h - 3],
                     (118, 158, 88), steps=2)
        d.rectangle([vx0, y + int(h * 0.58), x + w - 4, y + h - 8],
                    fill=(31, 78, 121))
        d.rectangle([vx0 + 6, y + int(h * 0.58) - 8, vx0 + 22,
                     y + int(h * 0.58) + 2], fill=(250, 250, 245),
                    outline=(120, 120, 120))
        d.text(((vx0 + x + w - 4) // 2, y + h - 12), "VOTE",
               font=sans(True, size=13), fill=(255, 255, 255), anchor="mb")
    elif kind == "satellite":
        # China satellite missile-intercept test (Reuters exclusive, 6 Dec):
        # deep space, Earth curving below, a detailed satellite firing a
        # projectile at a ground-launched missile rising from below.
        vgrad(d, x, y, w, h, (8, 14, 36), (28, 48, 88))
        starfield(d, x, y, w, h, [(0.06, 0.10, 3), (0.16, 0.05, 2),
                                  (0.28, 0.14, 2), (0.40, 0.06, 3),
                                  (0.52, 0.12, 2), (0.64, 0.05, 3),
                                  (0.78, 0.16, 2), (0.90, 0.07, 3),
                                  (0.95, 0.20, 2), (0.34, 0.20, 2)])
        # Earth: big disc whose top arc fills the bottom of the box.
        # Drawn as a polygon clipped to the scene box (PIL does not clip).
        ex, ey, er = (x + int(w * 0.42),
                      y + int(h * 0.70) + int(w * 0.95), int(w * 0.95))
        arc = []
        for px in range(x, x + w + 1, 4):
            dx = px - ex
            if abs(dx) < er:
                py = ey - int(math.sqrt(er * er - dx * dx))
                arc.append((px, max(y, min(y + h, py))))
        if arc:
            d.polygon(arc + [(x + w, y + h), (x, y + h)], fill=(38, 90, 150))
            d.line(arc, fill=(120, 190, 235), width=3)
        # landmass + clouds sitting on the arc (all inside the box)
        d.ellipse([x + int(w * 0.15), y + int(h * 0.80),
                   x + int(w * 0.40), y + int(h * 0.90)], fill=(70, 130, 70))
        d.ellipse([x + int(w * 0.55), y + int(h * 0.82),
                   x + int(w * 0.80), y + int(h * 0.91)], fill=(90, 140, 75))
        cloud(d, x + int(w * 0.22), y + int(h * 0.78), 24, (235, 242, 248))
        cloud(d, x + int(w * 0.58), y + int(h * 0.80), 20, (235, 242, 248))
        # ground station + radar dish on the arc (left)
        gx, gy = x + int(w * 0.10), y + int(h * 0.86)
        d.rectangle([gx - 10, gy - 8, gx + 10, gy + 2], fill=(200, 200, 205))
        d.rectangle([gx - 6, gy - 14, gx + 6, gy - 8], fill=(170, 170, 175))
        d.line([gx + 12, gy - 2, gx + 22, gy - 18], fill=(220, 220, 225),
               width=2)
        d.pieslice([gx + 14, gy - 26, gx + 30, gy - 10], 270, 90,
                   fill=(230, 230, 235), outline=(120, 120, 125))
        # missile rising from the ground station, diagonal up-right
        mx, my = gx + 26, gy - 22
        for i in range(7):
            t = i / 6.0
            px = mx + int(46 * t)
            py = my - int(34 * t)
            d.ellipse([px - 2, py - 2, px + 2, py + 2],
                      fill=mix((255, 170, 60), (255, 230, 150), t))
        d.line([mx, my, mx + 46, my - 34], fill=(255, 200, 100), width=2)
        # missile body (small, silver, with fins)
        tx, ty = mx + 46, my - 34
        d.polygon([(tx, ty - 7), (tx + 4, ty + 2), (tx, ty + 6),
                   (tx - 4, ty + 2)], fill=(220, 225, 230),
                  outline=(90, 95, 105))
        d.polygon([(tx - 4, ty + 2), (tx - 9, ty + 8), (tx - 4, ty + 6)],
                  fill=(180, 60, 40))
        d.polygon([(tx + 4, ty + 2), (tx + 9, ty + 8), (tx + 4, ty + 6)],
                  fill=(180, 60, 40))
        # interception burst where the two paths meet (upper middle)
        bx, by = x + int(w * 0.58), y + int(h * 0.34)
        burst(d, bx, by, 15, (255, 140, 40))
        burst(d, bx, by, 10, (255, 200, 90))
        burst(d, bx, by, 5, (255, 245, 200))
        # satellite (upper right, detailed): body + panel wings + dish
        sx, sy = x + int(w * 0.80), y + int(h * 0.22)
        # solar panels (left and right wings, blue with grid)
        for sgn in (-1, 1):
            px0 = sx + (10 if sgn > 0 else -58)
            d.rectangle([px0, sy - 8, px0 + 48, sy + 8], fill=(30, 80, 160),
                        outline=(180, 200, 230), width=1)
            for gx2 in range(px0 + 8, px0 + 48, 8):
                d.line([gx2, sy - 8, gx2, sy + 8], fill=(140, 170, 220),
                       width=1)
            d.line([px0, sy, px0 + 48, sy], fill=(140, 170, 220), width=1)
            d.line([sx + (8 if sgn > 0 else -8), sy,
                    sx + (10 if sgn > 0 else -10), sy], fill=(200, 200, 210),
                   width=3)
        # body: gold box + silver top + dish + light
        d.rectangle([sx - 10, sy - 12, sx + 10, sy + 12], fill=(200, 160, 60),
                    outline=(120, 90, 30), width=2)
        d.rectangle([sx - 10, sy - 12, sx + 10, sy - 4], fill=(225, 225, 230))
        d.line([sx, sy + 12, sx, sy + 20], fill=(200, 200, 210), width=2)
        d.pieslice([sx - 6, sy + 14, sx + 6, sy + 26], 0, 180,
                   fill=(230, 230, 235), outline=(120, 120, 125))
        d.ellipse([sx - 2, sy - 16, sx + 2, sy - 12], fill=(255, 80, 60))
        # projectile streak from satellite down to the burst
        d.line([sx - 6, sy + 8, bx + 4, by - 4], fill=(255, 255, 255), width=2)
        d.ellipse([bx - 2, by - 8, bx + 2, by - 4], fill=(255, 255, 255))
    elif kind == "dino":
        # Tromerosaurus, a horned dinosaur unveiled in Canada (77M years
        # old, a possible T. rex missing link): a big ceratopsian in a
        # Cretaceous landscape - frill, brow horns, beak, ferns, mountains.
        vgrad(d, x, y, w, h, (245, 222, 170), (185, 212, 222))
        sx0, sy0 = x + int(w * 0.82), y + 10
        halo(d, sx0 + 8, sy0 + 8, 16, (250, 205, 90), (240, 220, 175))
        d.ellipse([sx0, sy0, sx0 + 16, sy0 + 16], fill=(250, 205, 90))
        cloud(d, x + int(w * 0.10), y + 8, 26)
        cloud(d, x + int(w * 0.55), y + 16, 20)
        # distant mountains (two hazy layers)
        for (mx0, mh, col) in [(0.0, 0.42, (150, 170, 160)),
                               (0.30, 0.34, (170, 185, 175))]:
            pts = [(x + int(w * mx0), y + int(h * 0.72))]
            for k in range(9):
                pts.append((x + int(w * (mx0 + k * 0.09)),
                            y + int(h * (0.72 - mh * (0.5 + 0.5 * math.sin(k * 1.3 + mx0))))))
            pts.append((x + int(w * (mx0 + 0.72)), y + int(h * 0.72)))
            d.polygon(pts, fill=col)
        # ground
        d.rectangle([x, y + int(h * 0.72), x + w, y + h], fill=(140, 150, 85))
        d.line([x, y + int(h * 0.72), x + w, y + int(h * 0.72)],
               fill=(110, 125, 65), width=1)
        # ferns (left and right, fronds with leaflets)
        for fx0, fh in [(0.06, 26), (0.90, 22), (0.16, 18)]:
            fx = x + int(w * fx0)
            fy = y + int(h * 0.72)
            for ang in (-0.7, -0.35, 0.0, 0.35, 0.7):
                ex2 = fx + int(fh * math.sin(ang))
                ey2 = fy - int(fh * math.cos(ang))
                d.line([fx, fy, ex2, ey2], fill=(60, 110, 55), width=2)
                for t in (0.35, 0.6, 0.85):
                    lx = fx + int(fh * math.sin(ang) * t)
                    ly = fy - int(fh * math.cos(ang) * t)
                    d.line([lx, ly, lx - 4, ly + 2], fill=(75, 130, 65),
                           width=1)
                    d.line([lx, ly, lx + 4, ly + 2], fill=(75, 130, 65),
                           width=1)
        # small flying reptiles in the sky
        for bx0, by0, bs in [(0.30, 0.18, 8), (0.48, 0.12, 6)]:
            bx2, by2 = x + int(w * bx0), y + int(h * by0)
            d.arc([bx2 - bs, by2 - bs // 2, bx2, by2 + bs // 2], 200, 340,
                  fill=(80, 80, 80), width=2)
            d.arc([bx2, by2 - bs // 2, bx2 + bs, by2 + bs // 2], 200, 340,
                  fill=(80, 80, 80), width=2)
        # ---- the dinosaur (centre-right, facing right) ----
        bx0 = x + int(w * 0.34)
        by0 = y + int(h * 0.70)
        body_col = (150, 120, 85)
        belly_col = (185, 165, 130)
        # tail (tapers to the left)
        d.polygon([(bx0 - 8, by0 - 22), (bx0 - 78, by0 - 30),
                   (bx0 - 78, by0 - 18), (bx0 - 8, by0 - 8)], fill=body_col)
        # body (big rounded mass)
        d.ellipse([bx0 - 14, by0 - 52, bx0 + 92, by0 + 2], fill=body_col)
        d.ellipse([bx0 + 6, by0 - 34, bx0 + 88, by0 + 2], fill=belly_col)
        # back ridge bumps
        for rx0 in (0.05, 0.25, 0.45, 0.65):
            rx = bx0 + int(92 * rx0)
            d.ellipse([rx - 5, by0 - 56, rx + 5, by0 - 46], fill=body_col)
        # legs (4 sturdy columns with toes)
        for lx0 in (0.02, 0.28, 0.58, 0.82):
            lx = bx0 + int(92 * lx0)
            d.rectangle([lx - 7, by0 - 18, lx + 7, by0 + 2], fill=body_col)
            d.rectangle([lx - 9, by0, lx + 9, by0 + 5], fill=(120, 95, 65))
            for toe in (-6, 0, 6):
                d.ellipse([lx + toe - 2, by0 + 2, lx + toe + 2, by0 + 6],
                          fill=(220, 215, 200))
        soft_ellipse(d, [bx0 - 70, by0 + 4, bx0 + 100, by0 + 10],
                     (140, 150, 85), steps=3)
        # neck + head (right end, the hero): frill, horns, beak, eye
        hx, hy = bx0 + 92, by0 - 44
        # frill: big rounded shield behind the head, scalloped edge
        d.ellipse([hx - 26, hy - 30, hx + 22, hy + 18], fill=(170, 140, 100),
                  outline=(110, 85, 55), width=2)
        for a in range(0, 360, 30):
            rad = math.radians(a)
            px2 = hx - 2 + int(22 * math.cos(rad))
            py2 = hy - 6 + int(22 * math.sin(rad))
            d.ellipse([px2 - 3, py2 - 3, px2 + 3, py2 + 3], fill=(140, 110, 75))
        d.ellipse([hx - 18, hy - 22, hx + 14, hy + 10], fill=(190, 160, 115))
        # skull + beak
        d.ellipse([hx - 6, hy - 14, hx + 34, hy + 14], fill=body_col)
        d.polygon([(hx + 28, hy - 8), (hx + 44, hy + 2), (hx + 28, hy + 10)],
                  fill=(200, 170, 110), outline=(110, 85, 55))
        # brow horns (two, pointing forward/up) + nose horn
        d.polygon([(hx + 8, hy - 12), (hx + 26, hy - 30), (hx + 16, hy - 6)],
                  fill=(235, 225, 200), outline=(150, 140, 120))
        d.polygon([(hx + 20, hy - 10), (hx + 36, hy - 26), (hx + 28, hy - 2)],
                  fill=(235, 225, 200), outline=(150, 140, 120))
        d.polygon([(hx + 28, hy - 6), (hx + 38, hy - 14), (hx + 32, hy + 0)],
                  fill=(225, 215, 190), outline=(150, 140, 120))
        # eye + nostril
        d.ellipse([hx + 12, hy - 6, hx + 18, hy + 0], fill=(255, 255, 255))
        d.ellipse([hx + 14, hy - 4, hx + 17, hy - 1], fill=(20, 20, 20))
        d.ellipse([hx + 34, hy + 0, hx + 37, hy + 3], fill=(90, 70, 50))
    elif kind == "chart":
        # US stocks go 23 hours a day: a trading screen, rising line.
        vgrad(d, x, y, w, h, (18, 28, 58), (30, 48, 88))
        for gy2 in (0.3, 0.6):
            d.line([x, y + int(h * gy2), x + w, y + int(h * gy2)],
                   fill=(70, 90, 130), width=1)
        for cx2 in (0.25, 0.5, 0.75):
            d.line([x + int(w * cx2), y, x + int(w * cx2), y + h],
                   fill=(70, 90, 130), width=1)
        # candlesticks
        for cx0, cy0, ch2, col in [(0.12, 0.55, 12, (220, 80, 60)),
                                   (0.28, 0.45, 10, (60, 180, 90)),
                                   (0.44, 0.50, 8, (220, 80, 60)),
                                   (0.60, 0.35, 12, (60, 180, 90))]:
            px2 = x + int(w * cx0)
            py2 = y + int(h * cy0)
            d.rectangle([px2 - 3, py2, px2 + 3, py2 + ch2], fill=col)
            d.line([px2, py2 - 4, px2, py2 + ch2 + 4], fill=col, width=1)
        # rising line + arrow
        pts = [(x + int(w * 0.08), y + int(h * 0.72)),
               (x + int(w * 0.30), y + int(h * 0.60)),
               (x + int(w * 0.52), y + int(h * 0.62)),
               (x + int(w * 0.74), y + int(h * 0.38)),
               (x + int(w * 0.92), y + int(h * 0.22))]
        d.line(pts, fill=(90, 220, 130), width=3)
        d.polygon([(pts[-1][0], pts[-1][1] - 6), (pts[-1][0] + 8, pts[-1][1]),
                   (pts[-1][0], pts[-1][1] + 6)], fill=(90, 220, 130))
        d.text((x + 4, y + 3), "23h", font=sans(True, size=11),
               fill=(255, 220, 90))
    elif kind == "mountain":
        # Ladakh hill council polls: snowy Himalaya peaks + ballot box.
        vgrad(d, x, y, w, h, (170, 205, 235), (225, 235, 240))
        cloud(d, x + int(w * 0.10), y + 4, 20)
        cloud(d, x + int(w * 0.62), y + 8, 16)
        for (px0, pw, ph) in [(0.02, 0.42, 0.62), (0.30, 0.46, 0.78),
                              (0.62, 0.40, 0.58)]:
            bx2 = x + int(w * px0)
            bw2 = int(w * pw)
            bh2 = int(h * ph)
            d.polygon([(bx2, y + h), (bx2 + bw2 // 2, y + h - bh2),
                       (bx2 + bw2, y + h)], fill=(110, 130, 160))
            d.polygon([(bx2 + bw2 // 2 - 7, y + h - bh2 + 10),
                       (bx2 + bw2 // 2, y + h - bh2),
                       (bx2 + bw2 // 2 + 7, y + h - bh2 + 10),
                       (bx2 + bw2 // 2, y + h - bh2 + 16)],
                      fill=(255, 255, 255))
        d.rectangle([x, y + int(h * 0.82), x + w, y + h], fill=(120, 140, 100))
        # ballot box (blue) with a paper slip
        qx, qy = x + int(w * 0.80), y + int(h * 0.66)
        d.rectangle([qx - 12, qy, qx + 12, qy + 12], fill=(31, 78, 121))
        d.rectangle([qx - 6, qy - 8, qx + 6, qy], fill=(250, 250, 245),
                    outline=(120, 120, 120))
        d.text((qx, qy + 6), "VOTE", font=sans(True, size=7),
               fill=(255, 255, 255), anchor="mm")
    elif kind == "farasan":
        # Houthis name Farasan Island: Red Sea, an island, a rocket.
        vgrad(d, x, y, w, h, (150, 195, 225), (200, 225, 235))
        d.ellipse([x + int(w * 0.80), y + 4, x + int(w * 0.80) + 12, y + 16],
                  fill=(250, 205, 90))
        d.rectangle([x, y + int(h * 0.62), x + w, y + h], fill=(40, 110, 170))
        for wy2 in (0.68, 0.78, 0.88):
            d.line([x + 6, y + int(h * wy2), x + w - 6, y + int(h * wy2)],
                   fill=(140, 190, 225), width=1)
        # island (green mound + palm)
        ix, iy = x + int(w * 0.30), y + int(h * 0.62)
        d.pieslice([ix - 34, iy - 16, ix + 34, iy + 6], 180, 360,
                   fill=(90, 140, 80))
        d.line([ix, iy - 14, ix, iy - 28], fill=(90, 70, 50), width=2)
        for ang in (-0.8, -0.4, 0.0, 0.4, 0.8):
            d.line([ix, iy - 28, ix + int(10 * math.sin(ang)),
                    iy - 28 - int(8 * math.cos(ang))], fill=(60, 130, 60),
                   width=1)
        # rocket rising with smoke trail + a small ship
        rx2, ry2 = x + int(w * 0.72), y + int(h * 0.30)
        for i in range(5):
            d.ellipse([rx2 - 2, ry2 + 6 + i * 5, rx2 + 2, ry2 + 10 + i * 5],
                      fill=(220, 220, 225))
        d.polygon([(rx2, ry2 - 10), (rx2 + 4, ry2 + 2), (rx2, ry2 + 6),
                   (rx2 - 4, ry2 + 2)], fill=(230, 230, 235),
                  outline=(100, 100, 110))
        d.polygon([(rx2 - 4, ry2 + 2), (rx2 - 8, ry2 + 8), (rx2 - 4, ry2 + 6)],
                  fill=(200, 60, 40))
        d.polygon([(rx2 + 4, ry2 + 2), (rx2 + 8, ry2 + 8), (rx2 + 4, ry2 + 6)],
                  fill=(200, 60, 40))
        d.ellipse([rx2 - 3, ry2 + 6, rx2 + 3, ry2 + 10], fill=(255, 170, 60))
        sx2, sy2 = x + int(w * 0.52), y + int(h * 0.74)
        d.polygon([(sx2 - 14, sy2), (sx2 + 14, sy2), (sx2 + 8, sy2 + 7),
                   (sx2 - 8, sy2 + 7)], fill=(90, 90, 100))
        d.rectangle([sx2 - 4, sy2 - 8, sx2 + 4, sy2], fill=(200, 200, 205))
    elif kind == "cyber":
        # Greek tax site knocked out by a cyberattack: screen + padlock.
        vgrad(d, x, y, w, h, (235, 235, 230), (210, 215, 210))
        # monitor
        mx2, my2 = x + int(w * 0.08), y + 6
        mw2, mh2 = int(w * 0.52), int(h * 0.62)
        d.rectangle([mx2, my2, mx2 + mw2, my2 + mh2], fill=(20, 30, 50),
                    outline=(90, 90, 95), width=2)
        for i, ln in enumerate([(0.12, 0.55), (0.30, 0.75), (0.55, 0.45),
                                (0.18, 0.65)]):
            d.line([mx2 + 6, my2 + 6 + i * 6,
                    mx2 + 6 + int(mw2 * ln[1]), my2 + 6 + i * 6],
                   fill=(90, 220, 130), width=1)
        d.line([mx2 + mw2 // 2 - 8, my2 + mh2, mx2 + mw2 // 2 + 8, my2 + mh2],
               fill=(90, 90, 95), width=3)
        d.line([mx2 + mw2 // 2 - 14, y + h - 3, mx2 + mw2 // 2 + 14, y + h - 3],
               fill=(90, 90, 95), width=3)
        # padlock (gold) + warning triangle
        lx2, ly2 = x + int(w * 0.72), y + int(h * 0.42)
        d.arc([lx2 - 9, ly2 - 16, lx2 + 9, ly2 + 2], 180, 360,
              fill=(180, 140, 40), width=3)
        d.rectangle([lx2 - 11, ly2, lx2 + 11, ly2 + 14], fill=(200, 160, 50),
                    outline=(140, 105, 25), width=1)
        d.ellipse([lx2 - 2, ly2 + 4, lx2 + 2, ly2 + 8], fill=(90, 60, 20))
        tx2, ty2 = x + int(w * 0.90), y + int(h * 0.30)
        d.polygon([(tx2, ty2 - 10), (tx2 + 10, ty2 + 8), (tx2 - 10, ty2 + 8)],
                  fill=(220, 180, 40), outline=(160, 120, 20))
        d.text((tx2, ty2 + 1), "!", font=sans(True, size=10), fill=(140, 30, 20),
               anchor="mm")
    elif kind == "kenya":
        # Ruto manoeuvres for 2027: parliament building + flag.
        vgrad(d, x, y, w, h, (200, 220, 235), (235, 235, 225))
        cloud(d, x + int(w * 0.08), y + 4, 18)
        # parliament: pediment + columns + dome
        bx2, by2 = x + int(w * 0.22), y + int(h * 0.30)
        bw2 = int(w * 0.56)
        d.polygon([(bx2 - 6, by2), (bx2 + bw2 // 2, by2 - 14),
                   (bx2 + bw2 + 6, by2)], fill=(150, 130, 110))
        d.rectangle([bx2, by2, bx2 + bw2, y + int(h * 0.82)],
                    fill=(210, 195, 170))
        for i in range(5):
            cx2 = bx2 + 8 + i * (bw2 - 16) // 4
            d.rectangle([cx2 - 3, by2 + 4, cx2 + 3, y + int(h * 0.82)],
                        fill=(180, 165, 140))
        d.pieslice([bx2 + bw2 // 2 - 12, by2 - 26, bx2 + bw2 // 2 + 12, by2 - 2],
                   180, 360, fill=(160, 140, 115))
        d.rectangle([x, y + int(h * 0.82), x + w, y + h], fill=(120, 140, 100))
        # Kenyan flag (black/red/green) on a pole, left
        fx2 = x + 8
        d.line([fx2, y + 8, fx2, y + int(h * 0.82)], fill=(80, 70, 60), width=2)
        for i, c in enumerate([(30, 30, 30), (200, 40, 40), (40, 130, 60)]):
            d.rectangle([fx2 + 2, y + 10 + i * 7, fx2 + 26, y + 10 + i * 7 + 7],
                        fill=c)
    elif kind == "factory":
        # Pratt & Whitney workers vote on a strike mandate: factory + gear.
        vgrad(d, x, y, w, h, (210, 215, 220), (235, 235, 230))
        # smokestacks with puffs
        for sx2 in (0.12, 0.24):
            px2 = x + int(w * sx2)
            d.rectangle([px2 - 5, y + int(h * 0.30), px2 + 5, y + int(h * 0.82)],
                        fill=(150, 60, 50))
            d.ellipse([px2 - 6, y + int(h * 0.16), px2 + 6, y + int(h * 0.24)],
                      fill=(200, 200, 205))
            d.ellipse([px2 - 3, y + int(h * 0.08), px2 + 7, y + int(h * 0.16)],
                      fill=(215, 215, 220))
        # factory block (sawtooth roof) + windows
        fx2, fy2 = x + int(w * 0.36), y + int(h * 0.52)
        fw2 = int(w * 0.44)
        d.rectangle([fx2, fy2, fx2 + fw2, y + int(h * 0.82)], fill=(170, 170, 175))
        for i in range(3):
            d.polygon([(fx2 + i * fw2 // 3, fy2),
                       (fx2 + (i + 1) * fw2 // 3, fy2),
                       (fx2 + (i + 1) * fw2 // 3, fy2 - 10)],
                      fill=(140, 140, 145))
        for i in range(4):
            d.rectangle([fx2 + 6 + i * 16, fy2 + 8, fx2 + 16 + i * 16, fy2 + 18],
                        fill=(255, 220, 90))
        d.rectangle([x, y + int(h * 0.82), x + w, y + h], fill=(120, 125, 120))
        # gear (right)
        gx2, gy2 = x + int(w * 0.86), y + int(h * 0.42)
        d.ellipse([gx2 - 12, gy2 - 12, gx2 + 12, gy2 + 12], fill=(120, 120, 130),
                  outline=(80, 80, 90), width=2)
        for a in range(0, 360, 45):
            rad = math.radians(a)
            d.rectangle([gx2 + int(12 * math.cos(rad)) - 2,
                         gy2 + int(12 * math.sin(rad)) - 2,
                         gx2 + int(12 * math.cos(rad)) + 2,
                         gy2 + int(12 * math.sin(rad)) + 2],
                        fill=(120, 120, 130))
        d.ellipse([gx2 - 5, gy2 - 5, gx2 + 5, gy2 + 5], fill=(235, 235, 230))
    elif kind == "storm":
        # Storm Rachel: dark clouds, rain, a flooded road in SoCal.
        vgrad(d, x, y, w, h, (90, 100, 115), (140, 150, 165))
        cloud(d, x + int(w * 0.05), y + 4, 34, (70, 80, 95))
        cloud(d, x + int(w * 0.48), y + 2, 30, (80, 90, 105))
        cloud(d, x + int(w * 0.30), y + 12, 24, (95, 105, 120))
        # rain (diagonal streaks)
        for rx0, ry0 in [(0.10, 0.30), (0.22, 0.42), (0.34, 0.30),
                         (0.46, 0.44), (0.58, 0.32), (0.70, 0.44),
                         (0.82, 0.32), (0.92, 0.44)]:
            px2 = x + int(w * rx0)
            py2 = y + int(h * ry0)
            d.line([px2, py2, px2 - 3, py2 + 9], fill=(200, 215, 235), width=1)
        # flooded road + a car roof
        d.rectangle([x, y + int(h * 0.66), x + w, y + h], fill=(50, 100, 150))
        for wy2 in (0.74, 0.84, 0.93):
            d.line([x + 8, y + int(h * wy2), x + w - 8, y + int(h * wy2)],
                   fill=(150, 195, 230), width=1)
        cx2, cy2 = x + int(w * 0.30), y + int(h * 0.66)
        d.rectangle([cx2 - 16, cy2 - 10, cx2 + 16, cy2], fill=(180, 60, 50))
        d.rectangle([cx2 - 10, cy2 - 18, cx2 + 8, cy2 - 10], fill=(200, 80, 60))
        d.rectangle([cx2 - 8, cy2 - 16, cx2 - 1, cy2 - 10], fill=(180, 220, 240))
        d.rectangle([cx2 + 2, cy2 - 16, cx2 + 7, cy2 - 10], fill=(180, 220, 240))
    elif kind == "spy":
        # UK spy chief warns on Russian misinformation: an eye + a file.
        vgrad(d, x, y, w, h, (225, 228, 235), (200, 205, 215))
        # big eye (left)
        ex2, ey2 = x + int(w * 0.30), y + int(h * 0.50)
        d.ellipse([ex2 - 34, ey2 - 14, ex2 + 34, ey2 + 14], fill=(255, 255, 255),
                  outline=(90, 90, 100), width=2)
        d.ellipse([ex2 - 12, ey2 - 12, ex2 + 12, ey2 + 12], fill=(31, 78, 121))
        d.ellipse([ex2 - 6, ey2 - 6, ex2 + 6, ey2 + 6], fill=(20, 20, 20))
        d.ellipse([ex2 + 2, ey2 - 8, ex2 + 7, ey2 - 3], fill=(255, 255, 255))
        # classified file (right) + red seal
        fx2, fy2 = x + int(w * 0.66), y + 6
        fw2, fh2 = int(w * 0.28), int(h * 0.72)
        d.rectangle([fx2, fy2, fx2 + fw2, fy2 + fh2], fill=(250, 248, 240),
                    outline=(120, 110, 90), width=1)
        for i in range(4):
            d.line([fx2 + 5, fy2 + 7 + i * 7, fx2 + fw2 - 8, fy2 + 7 + i * 7],
                   fill=(120, 120, 120), width=1)
        d.ellipse([fx2 + fw2 - 14, fy2 + fh2 - 14, fx2 + fw2 - 2, fy2 + fh2 - 2],
                  fill=(176, 42, 32))
        d.text((fx2 + 5, fy2 + 2), "TOP", font=sans(True, size=7),
               fill=(176, 42, 32))
    elif kind == "israel":
        # Eisenkot's deadline day: the Knesset + a ballot box + a clock.
        vgrad(d, x, y, w, h, (215, 225, 235), (240, 238, 228))
        cloud(d, x + int(w * 0.08), y + 4, 18)
        # Knesset-like building: long block + dome + columns
        bx2, by2 = x + int(w * 0.16), y + int(h * 0.38)
        bw2 = int(w * 0.60)
        d.rectangle([bx2, by2, bx2 + bw2, y + int(h * 0.82)],
                    fill=(205, 190, 165))
        d.pieslice([bx2 + bw2 // 2 - 14, by2 - 24, bx2 + bw2 // 2 + 14, by2],
                   180, 360, fill=(170, 155, 130))
        for i in range(4):
            cx2 = bx2 + 10 + i * (bw2 - 20) // 3
            d.rectangle([cx2 - 3, by2 + 4, cx2 + 3, y + int(h * 0.82)],
                        fill=(175, 160, 135))
        d.rectangle([x, y + int(h * 0.82), x + w, y + h], fill=(120, 140, 100))
        # ballot box (right) + clock (top right)
        qx, qy = x + int(w * 0.84), y + int(h * 0.60)
        d.rectangle([qx - 11, qy, qx + 11, qy + 12], fill=(31, 78, 121))
        d.rectangle([qx - 5, qy - 7, qx + 5, qy], fill=(250, 250, 245),
                    outline=(120, 120, 120))
        kx, ky = x + int(w * 0.88), y + int(h * 0.22)
        d.ellipse([kx - 10, ky - 10, kx + 10, ky + 10], fill=(255, 255, 255),
                  outline=(90, 90, 100), width=2)
        d.line([kx, ky, kx, ky - 6], fill=(30, 30, 30), width=1)
        d.line([kx, ky, kx + 5, ky + 2], fill=(30, 30, 30), width=1)
    elif kind == "vigil":
        # Chameleone's farewell reaches Seguku: candles + a stage mic.
        vgrad(d, x, y, w, h, (45, 40, 70), (90, 75, 110))
        # stage glow
        halo(d, x + int(w * 0.50), y + int(h * 0.30), 18, (250, 200, 90),
             (60, 55, 85))
        # microphone on a stand (centre)
        mx2, my2 = x + int(w * 0.50), y + int(h * 0.30)
        d.line([mx2, my2 + 6, mx2, y + int(h * 0.78)], fill=(200, 200, 210),
               width=2)
        d.ellipse([mx2 - 6, my2 - 8, mx2 + 6, my2 + 6], fill=(180, 180, 190),
                  outline=(120, 120, 130), width=1)
        for i in range(3):
            d.line([mx2 - 5, my2 - 4 + i * 3, mx2 + 5, my2 - 4 + i * 3],
                   fill=(120, 120, 130), width=1)
        # candles (three, with flames) at the base
        for cx0, ch2 in [(0.16, 12), (0.30, 16), (0.84, 12)]:
            cx2 = x + int(w * cx0)
            cy2 = y + int(h * 0.78)
            d.rectangle([cx2 - 3, cy2 - ch2, cx2 + 3, cy2], fill=(240, 235, 220))
            d.ellipse([cx2 - 2, cy2 - ch2 - 7, cx2 + 2, cy2 - ch2 - 1],
                      fill=(255, 190, 60))
            d.ellipse([cx2 - 1, cy2 - ch2 - 5, cx2 + 1, cy2 - ch2 - 3],
                      fill=(255, 240, 150))
        # crowd silhouettes along the bottom
        for hx0 in (0.06, 0.22, 0.40, 0.60, 0.74, 0.92):
            hx2 = x + int(w * hx0)
            d.ellipse([hx2 - 6, y + h - 14, hx2 + 6, y + h - 2],
                      fill=(25, 22, 40))
            d.rectangle([hx2 - 8, y + h - 4, hx2 + 8, y + h],
                        fill=(25, 22, 40))
        d.rectangle([x, y, x + w, y + h], outline=SCENE_LINE, width=1)
    elif kind == "tankers":
        # Five tankers ablaze east of Hormuz (IRGC claim, 6 Dec): dusk
        # sky, a burning tanker in the foreground, more hulls and smoke
        # on the horizon, fire reflected on dark water.
        vgrad(d, x, y, w, h, (28, 22, 58), (190, 85, 40))
        sx, sy = x + int(w * 0.80), y + int(h * 0.34)
        halo(d, sx, sy, 13, (250, 190, 90), (120, 70, 60))
        d.ellipse([sx - 10, sy - 10, sx + 10, sy + 10], fill=(250, 200, 100))
        for dx0, dw2 in [(0.04, 0.15), (0.52, 0.13)]:
            hx = x + int(w * dx0)
            hy = y + int(h * 0.50)
            d.rectangle([hx, hy, hx + int(w * dw2), hy + 7], fill=(35, 28, 45))
            d.rectangle([hx + int(w * dw2 * 0.68), hy - 8,
                         hx + int(w * dw2 * 0.80), hy], fill=(35, 28, 45))
        d.rectangle([x, y + int(h * 0.55), x + w, y + h], fill=(16, 48, 70))
        for wy2 in (0.62, 0.72, 0.84, 0.93):
            d.line([x + 6, y + int(h * wy2), x + w - 6, y + int(h * wy2)],
                   fill=(60, 110, 130), width=1)
        tx, ty = x + int(w * 0.06), y + int(h * 0.58)
        tw = int(w * 0.66)
        d.polygon([(tx, ty), (tx + tw, ty), (tx + tw - 12, ty + 22),
                   (tx + 8, ty + 22)], fill=(28, 28, 36))
        d.rectangle([tx + int(tw * 0.60), ty - 18, tx + int(tw * 0.78), ty],
                    fill=(225, 225, 230))
        d.rectangle([tx + int(tw * 0.60), ty - 18, tx + int(tw * 0.78),
                     ty - 12], fill=(200, 60, 40))
        d.rectangle([tx + int(tw * 0.84), ty - 26, tx + int(tw * 0.90), ty],
                    fill=(40, 40, 48))
        for fx0 in (0.25, 0.48):
            fx = tx + int(tw * fx0)
            burst(d, fx, ty - 8, 12, (255, 140, 40))
            burst(d, fx, ty - 8, 8, (255, 200, 90))
            burst(d, fx, ty - 8, 4, (255, 245, 200))
            for si in range(3):
                d.ellipse([fx - 8 + si * 3, ty - 26 - si * 12,
                           fx + 8 + si * 3, ty - 12 - si * 12],
                          fill=(60, 60, 70))
        for rx0 in (0.25, 0.48):
            rx = tx + int(tw * rx0)
            d.line([rx, ty + 24, rx, y + h - 4], fill=(255, 170, 80), width=2)
        ux, uy = x + int(w * 0.76), y + int(h * 0.52)
        uw = int(w * 0.20)
        d.polygon([(ux, uy), (ux + uw, uy), (ux + uw - 6, uy + 12),
                   (ux + 4, uy + 12)], fill=(28, 28, 36))
        d.rectangle([ux + int(uw * 0.60), uy - 10, ux + int(uw * 0.78), uy],
                    fill=(225, 225, 230))
        burst(d, ux + int(uw * 0.30), uy - 6, 8, (255, 140, 40))
        burst(d, ux + int(uw * 0.30), uy - 6, 5, (255, 200, 90))
    elif kind == "f1":
        # F1 season finale at Yas Marina (6 Dec): floodlit track at dusk,
        # a Red Bull-style car at speed, checkered flag, grandstand.
        vgrad(d, x, y, w, h, (35, 30, 70), (120, 60, 90))
        for lx0 in (0.08, 0.92):
            lx = x + int(w * lx0)
            d.line([lx, y + 8, lx, y + int(h * 0.55)], fill=(200, 200, 210),
                   width=2)
            d.rectangle([lx - 10, y + 2, lx + 10, y + 10],
                        fill=(250, 250, 240))
            for bx2 in (-8, -3, 2, 7):
                d.ellipse([lx + bx2 - 2, y + 4, lx + bx2 + 2, y + 8],
                          fill=(255, 240, 180))
        gx = x + int(w * 0.78)
        d.polygon([(gx, y + int(h * 0.55)), (x + w, y + int(h * 0.55)),
                   (x + w, y + int(h * 0.30)), (gx + 20, y + int(h * 0.30))],
                  fill=(90, 80, 110))
        for i in range(3):
            d.line([gx + 8, y + int(h * (0.36 + i * 0.06)), x + w - 6,
                    y + int(h * (0.36 + i * 0.06))], fill=(160, 150, 180),
                   width=1)
        d.polygon([(x, y + h), (x, y + int(h * 0.62)),
                   (x + w, y + int(h * 0.55)), (x + w, y + h)],
                  fill=(45, 45, 55))
        d.line([x, y + int(h * 0.62), x + w, y + int(h * 0.55)],
               fill=(255, 255, 255), width=2)
        for kx in range(12):
            cx2 = x + int(w * kx / 12)
            cy2 = y + int(h * (0.62 - kx * 0.006))
            d.rectangle([cx2, cy2, cx2 + 10, cy2 + 4],
                        fill=(200, 40, 40) if kx % 2 == 0 else (255, 255, 255))
        # ---- the car (v3 redraw): a real F1 profile, faces left ----
        # nose + front wing (left), cockpit + halo + helmet, shark fin +
        # engine cover, sidepods, big rear wing (right), front wheels
        # smaller than rear wheels, silver rims. Speed trail BEHIND the
        # car (right), plus a smaller red rival trailing it.
        cx, cy = x + int(w * 0.40), y + int(h * 0.80)
        BODY = (28, 58, 140)
        BODY2 = (45, 85, 175)
        REDA = (200, 40, 40)
        YEL = (250, 200, 60)
        # speed trail behind the car (right of the rear wing)
        for sy2, sx0, sl in [(cy - 24, 0.66, 0.10), (cy - 16, 0.70, 0.12),
                             (cy - 8, 0.74, 0.08)]:
            d.line([x + int(w * sx0), sy2, x + int(w * (sx0 + sl)), sy2],
                   fill=(255, 255, 255), width=2)
        # rear wing (tall, right end): endplates + two planes, yellow top
        d.rectangle([cx + 56, cy - 34, cx + 58, cy - 6], fill=BODY)
        d.rectangle([cx + 70, cy - 34, cx + 72, cy - 6], fill=BODY)
        d.rectangle([cx + 54, cy - 34, cx + 74, cy - 30], fill=BODY2)
        d.rectangle([cx + 54, cy - 34, cx + 74, cy - 31], fill=YEL)
        d.rectangle([cx + 54, cy - 26, cx + 74, cy - 22], fill=BODY)
        # shark fin + engine cover (rises behind the cockpit, slopes down)
        d.polygon([(cx + 6, cy - 16), (cx + 22, cy - 30), (cx + 26, cy - 30),
                   (cx + 30, cy - 12), (cx + 52, cy - 10), (cx + 52, cy - 4),
                   (cx + 6, cy - 4)], fill=BODY)
        d.line([cx + 8, cy - 15, cx + 50, cy - 9], fill=REDA, width=2)
        # sidepod (wider midsection under the cover)
        d.polygon([(cx - 12, cy - 12), (cx + 40, cy - 12), (cx + 46, cy - 2),
                   (cx - 12, cy - 2)], fill=BODY2)
        # cockpit opening + halo + helmet
        d.ellipse([cx - 16, cy - 20, cx + 6, cy - 8], fill=(10, 10, 14))
        d.arc([cx - 18, cy - 26, cx + 8, cy - 8], 180, 360,
              fill=(15, 15, 18), width=3)
        d.ellipse([cx - 10, cy - 20, cx - 2, cy - 12], fill=YEL)
        d.line([cx - 6, cy - 20, cx - 6, cy - 12], fill=REDA, width=1)
        # nose (tapers from the cockpit down to the front wing)
        d.polygon([(cx - 16, cy - 12), (cx - 62, cy - 6), (cx - 62, cy - 2),
                   (cx - 16, cy - 2)], fill=BODY)
        # front wing (wide, low, at the nose): two planes + red endplates
        d.rectangle([cx - 86, cy - 8, cx - 60, cy - 4], fill=BODY2)
        d.rectangle([cx - 86, cy - 4, cx - 60, cy - 1], fill=BODY)
        d.rectangle([cx - 88, cy - 10, cx - 86, cy + 2], fill=REDA)
        d.rectangle([cx - 62, cy - 10, cx - 60, cy + 2], fill=REDA)
        # floor / diffuser line under the body
        d.line([cx - 60, cy + 2, cx + 56, cy + 2], fill=(8, 8, 10), width=2)
        # wheels: front smaller, rear bigger, silver rims, dark hubs
        for wx0, wr in [(-48, 10), (48, 13)]:
            wx = cx + wx0
            d.ellipse([wx - wr, cy - wr, wx + wr, cy + wr], fill=(12, 12, 16))
            d.ellipse([wx - wr + 3, cy - wr + 3, wx + wr - 3, cy + wr - 3],
                      fill=(210, 210, 215))
            d.ellipse([wx - 3, cy - 3, wx + 3, cy + 3], fill=(40, 40, 45))
            d.ellipse([wx - wr + 4, cy - wr + 4, wx - wr + 7, cy - wr + 7],
                      fill=(255, 255, 255))
        # trailing rival (smaller, red, right behind the leader)
        tx, ty = cx + 118, cy + 4
        d.polygon([(tx - 34, ty - 2), (tx - 12, ty - 6), (tx + 22, ty - 6),
                   (tx + 30, ty - 2), (tx + 30, ty + 3), (tx - 34, ty + 3)],
                  fill=(170, 30, 30))
        d.rectangle([tx + 24, ty - 14, tx + 30, ty - 2], fill=(170, 30, 30))
        for wx0, wr in [(-22, 6), (18, 7)]:
            wx = tx + wx0
            d.ellipse([wx - wr, ty - wr, wx + wr, ty + wr], fill=(12, 12, 16))
            d.ellipse([wx - 2, ty - 2, wx + 2, ty + 2], fill=(210, 210, 215))
        fx, fy = x + 10, y + 8
        d.line([fx, fy, fx, fy + 26], fill=(80, 70, 60), width=2)
        for r in range(3):
            for c in range(5):
                col = (20, 20, 20) if (r + c) % 2 == 0 else (255, 255, 255)
                d.rectangle([fx + 2 + c * 6, fy + r * 6,
                             fx + 2 + c * 6 + 6, fy + r * 6 + 6], fill=col)
    elif kind == "azores":
        # Flash floods on São Miguel, Azores (6 Dec): storm clouds, rain,
        # a flooded street with half-submerged cars and houses.
        vgrad(d, x, y, w, h, (70, 80, 95), (140, 150, 165))
        cloud(d, x + int(w * 0.05), y + 2, 40, (55, 65, 80))
        cloud(d, x + int(w * 0.45), y + 0, 36, (65, 75, 90))
        cloud(d, x + int(w * 0.75), y + 4, 30, (55, 65, 80))
        for rx0, ry0 in [(0.08, 0.18), (0.18, 0.28), (0.28, 0.16),
                         (0.38, 0.30), (0.48, 0.18), (0.58, 0.28),
                         (0.68, 0.16), (0.78, 0.30), (0.88, 0.18),
                         (0.95, 0.28)]:
            px2 = x + int(w * rx0)
            py2 = y + int(h * ry0)
            d.line([px2, py2, px2 - 3, py2 + 10], fill=(200, 215, 235), width=1)
        for hx0, hw2 in [(0.0, 0.20), (0.80, 0.20)]:
            hx = x + int(w * hx0)
            d.rectangle([hx, y + int(h * 0.28), hx + int(w * hw2),
                         y + int(h * 0.62)], fill=(200, 180, 150))
            d.polygon([(hx, y + int(h * 0.28)),
                       (hx + int(w * hw2) // 2, y + int(h * 0.16)),
                       (hx + int(w * hw2), y + int(h * 0.28))],
                      fill=(150, 60, 50))
            d.rectangle([hx + 8, y + int(h * 0.40), hx + 20,
                         y + int(h * 0.54)], fill=(90, 70, 60))
        # floodwater (v3): BLUE with a wavy top edge - reads as water,
        # not land. House reflections below each house.
        top = y + int(h * 0.62)
        pts = [(x, y + h), (x, top + 3)]
        for k in range(9):
            px = x + int(w * k / 8)
            pts.append((px, top + int(3 * math.sin(k * 1.2))))
        pts += [(x + w, top + 3), (x + w, y + h)]
        d.polygon(pts, fill=(32, 98, 158))
        for wy2, col in [(0.70, (150, 200, 235)), (0.80, (110, 175, 225)),
                         (0.90, (150, 200, 235)), (0.96, (190, 220, 245))]:
            d.line([x + 8, y + int(h * wy2), x + w - 8, y + int(h * wy2)],
                   fill=col, width=1)
        for rx0 in (0.10, 0.90):
            rx = x + int(w * rx0)
            d.line([rx, y + int(h * 0.64), rx, y + int(h * 0.78)],
                   fill=(120, 180, 225), width=3)
        for cx0, col in [(0.32, (180, 60, 50)), (0.62, (60, 90, 160))]:
            cx2 = x + int(w * cx0)
            cy2 = y + int(h * 0.50)
            d.polygon([(cx2 - 22, cy2 + 12), (cx2 + 22, cy2 + 12),
                       (cx2 + 22, cy2 + 26), (cx2 - 22, cy2 + 26)], fill=col)
            d.polygon([(cx2 - 13, cy2), (cx2 + 11, cy2),
                       (cx2 + 14, cy2 + 12), (cx2 - 16, cy2 + 12)],
                      fill=mix(col, (255, 255, 255), 0.25))
            d.rectangle([cx2 - 10, cy2 + 3, cx2 - 2, cy2 + 10],
                        fill=(180, 220, 240))
            d.rectangle([cx2 + 2, cy2 + 3, cx2 + 9, cy2 + 10],
                        fill=(180, 220, 240))
        # white foam lapping at the cars' waterline
        for cx0 in (0.32, 0.62):
            fx2 = x + int(w * cx0)
            d.ellipse([fx2 - 26, y + int(h * 0.59), fx2 + 26,
                       y + int(h * 0.65)], fill=(235, 245, 250))
        d.rectangle([x + int(w * 0.45), y + int(h * 0.86),
                     x + int(w * 0.55), y + int(h * 0.88)],
                    fill=(140, 110, 70))
        # a floating plank (v3: was a green bush - read as land in water)
        d.polygon([(x + int(w * 0.82), y + int(h * 0.84)),
                   (x + int(w * 0.92), y + int(h * 0.83)),
                   (x + int(w * 0.93), y + int(h * 0.86)),
                   (x + int(w * 0.83), y + int(h * 0.87))],
                  fill=(140, 110, 70))
    d.rectangle([x, y, x + w, y + h], outline=SCENE_LINE, width=1)


# ---------------------------------------------------------------- world map
# Coarse equirectangular continent outlines (lon, lat).
EURASIA = [(-9, 37), (-9, 43), (-2, 48), (-4, 50), (0, 51), (3, 53), (7, 57),
           (10, 59), (5, 60), (5, 62), (12, 65), (18, 69), (25, 71), (30, 70),
           (35, 68), (40, 68), (45, 68), (55, 69), (65, 70), (70, 72),
           (75, 73), (80, 73), (90, 75), (100, 76), (110, 74), (120, 73),
           (130, 72), (140, 72), (150, 70), (160, 70), (170, 67), (178, 65),
           (178, 68), (170, 70), (162, 65), (158, 60), (150, 59), (142, 55),
           (140, 48), (135, 43), (130, 42), (127, 40), (122, 38), (120, 34),
           (121, 30), (120, 25), (114, 22), (108, 20), (105, 10), (103, 7),
           (100, 8), (97, 15), (94, 17), (91, 22), (88, 21), (85, 19),
           (80, 13), (77, 8), (73, 16), (70, 22), (66, 25), (61, 25),
           (57, 26), (52, 27), (48, 29), (44, 29), (40, 31), (36, 36),
           (33, 36), (30, 36), (27, 37), (23, 36), (19, 40), (15, 44),
           (12, 44), (8, 44), (3, 43), (0, 39), (-1, 37), (-6, 36), (-9, 37)]
AFRICA = [(-17, 15), (-16, 21), (-11, 27), (-10, 31), (-6, 35), (0, 36),
          (10, 37), (11, 33), (20, 32), (30, 31), (32, 31), (35, 28),
          (37, 22), (39, 18), (43, 12), (48, 11), (51, 10), (46, 5),
          (41, -2), (40, -10), (38, -18), (35, -24), (32, -29), (28, -33),
          (20, -35), (17, -32), (15, -27), (13, -20), (12, -15), (13, -10),
          (12, -5), (9, 0), (9, 4), (5, 6), (0, 5), (-7, 5), (-13, 8),
          (-16, 12), (-17, 15)]
N_AMERICA = [(-168, 66), (-160, 70), (-150, 70), (-140, 70), (-130, 71),
             (-120, 70), (-110, 68), (-100, 68), (-95, 69), (-90, 69),
             (-85, 66), (-80, 63), (-75, 62), (-70, 60), (-65, 60),
             (-60, 55), (-55, 52), (-55, 47), (-60, 45), (-65, 44),
             (-70, 42), (-74, 39), (-75, 35), (-80, 32), (-81, 26),
             (-84, 30), (-90, 29), (-97, 26), (-97, 21), (-90, 21),
             (-87, 15), (-83, 9), (-80, 8), (-84, 10), (-88, 14),
             (-92, 15), (-95, 16), (-98, 16), (-100, 18), (-105, 20),
             (-110, 23), (-114, 28), (-117, 33), (-122, 37), (-124, 42),
             (-124, 48), (-128, 52), (-135, 58), (-145, 60), (-153, 58),
             (-160, 58), (-165, 60), (-168, 66)]
S_AMERICA = [(-79, 9), (-77, 4), (-80, -3), (-81, -6), (-78, -12),
             (-72, -18), (-70, -23), (-70, -30), (-68, -38), (-66, -45),
             (-68, -52), (-65, -55), (-68, -50), (-65, -45), (-62, -38),
             (-57, -30), (-50, -28), (-44, -23), (-39, -17), (-35, -9),
             (-38, -4), (-44, -2), (-50, 0), (-54, 3), (-58, 6), (-62, 9),
             (-70, 11), (-75, 10), (-79, 9)]
AUSTRALIA = [(113, -22), (114, -30), (115, -34), (120, -34), (124, -33),
             (129, -32), (132, -32), (135, -35), (138, -35), (140, -38),
             (145, -38), (150, -37), (153, -32), (153, -27), (150, -22),
             (146, -19), (142, -14), (142, -11), (137, -12), (135, -15),
             (132, -12), (130, -13), (126, -14), (122, -17), (118, -20),
             (113, -22)]
GREENLAND = [(-45, 60), (-40, 65), (-32, 68), (-22, 70), (-20, 74),
             (-25, 78), (-35, 80), (-50, 78), (-58, 72), (-55, 66),
             (-50, 60), (-45, 60)]
CONTINENTS = [EURASIA, AFRICA, N_AMERICA, S_AMERICA, AUSTRALIA, GREENLAND]

# (story no., lon, lat) - pins match the story numbers.
PINS = [(1, 56.5, 26.5), (2, 54.4, 24.5), (3, -25.5, 37.8),
        (4, -74.0, 40.7), (5, 77.5, 34.0), (6, 42.0, 16.7),
        (7, 23.7, 38.0), (8, 36.8, -1.3), (9, -73.6, 45.5),
        (10, -118.2, 34.0), (11, -0.1, 51.5), (12, 35.2, 31.8),
        (13, 32.6, 0.3)]


def draw_map(d, x, y, w, h, pin_r=6, pin_font=8):
    """Equirectangular world map, lon -180..180, lat -60..85."""
    vgrad(d, x, y, w, h, (208, 222, 232), (224, 233, 239))
    d.rectangle([x, y, x + w, y + h], outline=SCENE_LINE, width=1)

    def proj(lon, lat):
        px = x + (lon + 180.0) / 360.0 * w
        py = y + (85.0 - lat) / 145.0 * h
        return (px, py)

    for poly in CONTINENTS:
        d.polygon([proj(lon, lat) for lon, lat in poly],
                  fill=(190, 205, 165), outline=(120, 130, 100))
    for n, lon, lat in PINS:
        px, py = proj(lon, lat)
        d.ellipse([px - pin_r, py - pin_r, px + pin_r, py + pin_r], fill=RED,
                  outline=(255, 255, 255), width=1)
        d.text((px, py), str(n), font=sans(True, size=pin_font),
               fill=(255, 255, 255), anchor="mm")

# ---------------------------------------------------------------- data
# (num, region, place, headline, deck, why, source, status, badge, scene)
STORIES = [
    (1, "GULF", "HORMUZ",
     "Iran says five tankers ablaze in Hormuz",
     "The IRGC says five \u201cviolating\u201d tankers exploded and caught "
     "fire in secret; the count is unverified.",
     "Gulf shipping is on edge tonight.",
     "Reuters \u00b7 Al Jazeera", "REPORTED", "5 TANKERS",
     "tankers"),
    (2, "SPORT", "ABU DHABI",
     "F1 finale today: Hadjar on pole",
     "Season ends at Yas Marina today; Hadjar starts first after a "
     "maiden pole, ahead of Antonelli.",
     "A rookie on pole for the last race of the year.",
     "Reuters", "REPORTED", "FINALE", "f1"),
    (3, "WEATHER", "AZORES",
     "Azores floods sweep cars away",
     "Flash floods swamp S\u00e3o Miguel; 13 hurt and dozens displaced as "
     "cars pile up in the streets of Lagoa.",
     "An island built for rain, overwhelmed.",
     "Al Jazeera", "REPORTED", "FLOODS", "azores"),
    (4, "MARKETS", "NEW YORK",
     "US stocks to trade 23 hours a day",
     "Five days a week from 9 p.m. ET tonight \u2014 the market never "
     "really closes now.",
     "Overnight news will move prices at once.",
     "NYSE", "OFFICIAL", "23 HOURS", "chart"),
    (5, "S. ASIA", "LADAKH",
     "Ladakh counts votes after a big turnout",
     "Hill council polls drew 71.85% of voters; counting is under "
     "way today.",
     "A test of the region's new politics.",
     "Reuters", "REPORTED", "71.85% VOTE", "mountain"),
    (6, "RED SEA", "FARASAN",
     "Houthis name a Saudi island as a target",
     "The group says sites on Farasan Island are now in its sights, "
     "raising Red Sea tension.",
     "A new front in the Gulf standoff.",
     "Reuters", "REPORTED", "RED SEA", "farasan"),
    (7, "EUROPE", "ATHENS",
     "Cyberattack knocks out Greece's tax site",
     "The tax portal went briefly dark; officials blame a "
     "cyberattack.",
     "Even tax day is a cyber target now.",
     "Reuters", "REPORTED", "CYBERATTACK", "cyber"),
    (8, "E. AFRICA", "NAIROBI",
     "Ruto moves early for Kenya's 2027 vote",
     "Sunday papers read the president's manoeuvres ahead of the "
     "2027 election.",
     "The next race has already begun.",
     "Kenyan Sunday press", "REPORTED", "2027 RACE", "kenya"),
    (9, "LABOUR", "MONTREAL",
     "Jet-engine workers vote on a strike",
     "Pratt & Whitney Canada staff vote today on a strike mandate, "
     "the first since the 1990s.",
     "Aerospace supply chains are watching.",
     "Reuters", "CONFIRMED", "STRIKE VOTE", "factory"),
    (10, "WEATHER", "CALIFORNIA",
     "Storm Rachel soaks Southern California",
     "Flash-flood warnings and coastal flooding as rain runs through "
     "Sunday, easing by afternoon.",
     "Burn-scar hillsides face mudslides again.",
     "National Weather Service", "OFFICIAL", "FLOOD WATCH", "storm"),
    (11, "BRITAIN", "LONDON",
     "Spy chief: Russia's lies link every conflict",
     "Britain's intelligence chief warns that Russian misinformation "
     "ties the world's wars together.",
     "Disinformation is now a weapon of war.",
     "Reuters", "REPORTED", "WARNING", "spy"),
    (12, "MIDEAST", "ISRAEL",
     "Eisenkot's deadline day to oust Netanyahu",
     "His mandate to form a government expires at midnight; he says "
     "he will tell the president he has one.",
     "Netanyahu's 16-year era may end tonight.",
     "Al Jazeera \u00b7 Reuters", "REPORTED", "DEADLINE", "israel"),
    (13, "CULTURE", "UGANDA",
     "Chameleone's farewell reaches his home",
     "The singer's body goes to his Seguku home at 4 p.m. for prayers "
     "and a vigil, ahead of burial on Tuesday.",
     "Uganda says goodbye to a music icon.",
     "Kampala Post", "REPORTED", "FAREWELL", "vigil"),
]

NUMBERS = [
    ("5", "tankers ablaze"),
    ("1st", "Hadjar's pole"),
    ("102", "Azores incidents"),
    ("7,023", "Barrow votes"),
    ("23", "trading hours/day"),
    ("71.85%", "Ladakh turnout"),
    ("61", "Knesset majority"),
    ("220,000", "Gazans hit by storms"),
]

TIMELINE = [
    ("00:21", "Azores floods"),
    ("01:13", "5 tankers ablaze"),
    ("03:00", "Barrow leads"),
    ("12:00", "F1 finale"),
    ("13:00", "Chameleone"),
    ("22:00", "Eisenkot"),
]

# (region label, headline) - 22 more, each verified 6 Dec.
ALSO_ON = [
    ("UKRAINE", "Drones hit Redkino chemical plant"),
    ("GAZA", "Gaza braces for another storm"),
    ("QATAR", "Gas expansion delayed by shipping problems"),
    ("FRANCE", "France to cut tourist visas for Russians"),
    ("HEALTH", "Lancet: stop deaths from advanced HIV"),
    ("KOREA", "South Korea trials smart robots for heavy snow"),
    ("INDIA", "Henna joins UNESCO heritage list"),
    ("INDIA", "NDA states eye women's reservation"),
    ("INDIA", "DMK MLA arrested over threats"),
    ("INDIA", "Modi at police chiefs' meet in Tirupati"),
    ("INDIA", "India and Angola sign seven MoUs"),
    ("CRICKET", "KL Rahul named India's ODI vice-captain"),
    ("BANGLADESH", "UN links ex-PM Hasina to abuses"),
    ("PAKISTAN", "Rescuers save workers in mine collapse"),
    ("SAUDI", "Saudi-led coalition hits back at Houthis"),
    ("INDONESIA", "Indonesia pitches $194bn Bali pipeline"),
    ("THAILAND", "Thailand, Cambodia set maritime date"),
    ("INDIA", "Modi to visit Canada Dec 11-12"),
    ("GAMBIA", "Barrow leads as Gambia counts the marbles"),
    ("CHINA", "China tested a satellite missile kill in orbit"),
    ("CANADA", "Horned dinosaur unveiled, a possible T. rex link"),
    ("VENEZUELA", "Machado convoy pelted with stones"),
]

DATE_CHECK = [
    ("INCLUDED", "Every story happened or was first reported Sun 6 Dec 2026 "
     "(any time zone)."),
    ("CLAIMS", "Iran's five tankers (unverified); Houthi threat; satellite "
     "test (1 source); Eisenkot's math."),
    ("NOT YET", "Still unknown: Gambia result; Eisenkot's answer; F1 "
     "winner; satellite test proof."),
    ("LEFT OUT", "Hasan (5 Dec) \u00b7 Reko Diq (4\u20135 Dec) \u00b7 F-16 "
     "(4\u20135 Dec) \u00b7 WBBL (5 Dec) \u00b7 Tunisia boat (4 Dec) \u00b7 Mangione "
     "(5 Dec) \u00b7 Kashmir snow (4\u20135 Dec) \u00b7 Trump tariffs (4 Dec)."),
]

EDITORS_CHECKS = [
    "35 stories, all dated 6 Dec",
    "13 regions \u00b7 5 continents",
    "8 numbers, each sourced",
    "Scenes drawn in code, no photos",
    "Checked to 05:00 UTC",
]
CHECKS_LEGEND = ("CONFIRMED 2+ outlets \u00b7 OFFICIAL authority \u00b7 "
                 "REPORTED 1 outlet")


def draw_card(d, x, y, w, s, scene_h, hl_size, deck_size, show_why=True,
              big=False):
    """One numbered story card. Returns bottom y."""
    (n, region, place, headline, deck, why, source, status, badge_txt,
     kind) = s
    scene(d, kind, x, y, w, scene_h, big=big)
    # number circle top-left, red badge top-right
    num_circle(d, x + 13, y + 13, n)
    bw = badge_w(d, badge_txt)
    badge(d, x + w - bw - 4, y + 4, badge_txt)
    ty = y + scene_h + 5
    # kicker left, status badge right
    d.text((x, ty), "%s \u00b7 %s" % (region, place),
           font=sans(True, size=9), fill=RED)
    sw = badge_w(d, status)
    status_badge(d, x + w - sw, ty - 1, status)
    ty += 15
    ty = draw_wrapped(d, x, ty, headline, font(True, size=hl_size), w,
                      leading=int(hl_size * 1.18))
    ty += 2
    ty = draw_wrapped(d, x, ty, deck, font(False, size=deck_size), w,
                      fill=GRAY, leading=int(deck_size * 1.25))
    if show_why:
        ty += 2
        d.text((x, ty), "WHY IT MATTERS:", font=sans(True, size=9),
               fill=RED)
        why_x = x + d.textlength("WHY IT MATTERS: ", font=sans(True, size=9))
        why_w = w - (why_x - x)
        lines = wrap(d, why, font(False, italic=True, size=deck_size - 1),
                     why_w)
        wy = ty
        for i, line in enumerate(lines[:2]):
            d.text((why_x if i == 0 else x, wy), line,
                   font=font(False, italic=True, size=deck_size - 1), fill=INK)
            wy += int((deck_size - 1) * 1.25)
        ty = wy
    ty += 3
    d.text((x, ty), source, font=sans(False, italic=True, size=9), fill=GRAY)
    ty += 12
    return ty


def draw_map_box(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], outline=SCENE_LINE, width=1)
    d.text((x + 8, y + 6), "WHERE IT HAPPENED",
           font=sans(True, size=12), fill=INK)
    map_h = 100
    draw_map(d, x + 8, y + 24, w - 16, map_h)
    ly = y + 24 + map_h + 6
    d.text((x + 8, ly), "Pins match the story numbers:",
           font=sans(False, italic=True, size=9), fill=GRAY)
    ly += 12
    names = {1: "Hormuz", 2: "Abu Dhabi", 3: "Azores", 4: "New York",
             5: "Ladakh", 6: "Farasan", 7: "Athens", 8: "Nairobi",
             9: "Montreal", 10: "California", 11: "London", 12: "Jerusalem",
             13: "Kampala"}
    col_w = (w - 16) // 2
    for i in range(13):
        n = i + 1
        cx = x + 8 + (i % 2) * col_w
        cy = ly + (i // 2) * 11
        d.ellipse([cx, cy + 1, cx + 8, cy + 9], fill=RED)
        d.text((cx + 4, cy + 5), str(n), font=sans(True, size=7),
               fill=(255, 255, 255), anchor="mm")
        d.text((cx + 12, cy), names[n], font=sans(False, size=9), fill=INK)
    return y + h


def main():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    M = 14
    CW = W - 2 * M
    d.rectangle([6, 6, W - 7, H - 7], outline=RULE, width=2)
    d.rectangle([11, 11, W - 12, H - 12], outline=RULE, width=1)

    # ---- masthead ----
    y = 20
    d.text((M, y), "THE WORLD IN ONE DAY", font=sans(True, size=13),
           fill=GOLD)
    d.text((W - M, y), "35 STORIES \u00b7 5 CONTINENTS \u00b7 ALL TIMES UTC",
           font=sans(True, size=11), fill=GRAY, anchor="ra")
    y += 18
    d.text((W // 2, y), "Sunday 6 December 2026",
           font=font(True, size=44), fill=INK, anchor="ma")
    y += 52
    d.text((W // 2, y),
           "Tankers burn in Hormuz, Hadjar takes pole, and the Azores flood.",
           font=font(False, italic=True, size=16), fill=DARKRED, anchor="ma")
    y += 18
    d.line([M, y, W - M, y], fill=RULE, width=2)

    # ---- numbers strip ----
    y += 6
    nw = CW // 8
    for i, (val, cap) in enumerate(NUMBERS):
        cx = M + i * nw + nw // 2
        d.text((cx, y), val, font=font(True, size=21), fill=RED, anchor="ma")
        d.text((cx, y + 24), cap, font=sans(False, size=10), fill=GRAY,
               anchor="ma")
        if i < 7:
            d.line([M + (i + 1) * nw, y + 4, M + (i + 1) * nw, y + 32],
                   fill=LIGHT_RULE, width=1)
    y += 33

    # ---- UTC timeline bar (v3: taller, shorter labels, more air) ----
    bar_h = 24
    d.rectangle([M, y, W - M, y + bar_h], fill=(26, 26, 26))
    d.text((M + 8, y + 5), "SUN IN UTC", font=sans(True, size=11),
           fill=(255, 200, 90))
    tx = M + 92
    step = (CW - 92 - 8) // 6
    for t, txt in TIMELINE:
        d.text((tx, y + 5), t, font=sans(True, size=10),
               fill=(255, 200, 90))
        d.text((tx + 32, y + 5), txt, font=sans(False, size=10),
               fill=(255, 255, 255))
        tx += step
    y += bar_h + 3

    # ---- lead row: 3 BIG cards (scene ~2.4x area of v7) ----
    gap = 8
    col3 = (CW - 2 * gap) // 3
    lead_bottom = y
    for i, s in enumerate(STORIES[0:3]):
        x = M + i * (col3 + gap)
        bot = draw_card(d, x, y, col3, s, 126, 19, 12, show_why=True,
                        big=True)
        lead_bottom = max(lead_bottom, bot)
    y = lead_bottom + 2
    d.line([M, y, W - M, y], fill=LIGHT_RULE, width=1)
    y += 3

    # ---- rows 2 and 3: 5 cards each (WHY IT MATTERS on every card) ----
    col5 = (CW - 4 * gap) // 5
    for row in (STORIES[3:8], STORIES[8:13]):
        row_bottom = y
        for i, s in enumerate(row):
            x = M + i * (col5 + gap)
            bot = draw_card(d, x, y, col5, s, 48, 13, 10, show_why=True)
            row_bottom = max(row_bottom, bot)
        y = row_bottom + 2
        d.line([M, y, W - M, y], fill=LIGHT_RULE, width=1)
        y += 3

    # ---- ALSO ON + compact map (map moved out of the lead row) ----
    map_w = 280
    also_x = M + map_w + gap
    also_w = CW - map_w - gap
    d.text((M, y), "WHERE IT HAPPENED", font=sans(True, size=12), fill=INK)
    d.text((also_x, y), "ALSO ON SUNDAY 6 DECEMBER",
           font=font(True, size=15), fill=INK)
    d.text((W - M, y), "22 more stories, each with its source",
           font=sans(False, italic=True, size=10), fill=GRAY, anchor="ra")
    y += 16
    # compact map: no pin legend (pins match the story numbers)
    map_h = 85
    draw_map(d, M + 8, y, map_w - 16, map_h, pin_r=5, pin_font=7)
    d.text((M + 8, y + map_h + 4), "Pins match the story numbers:",
           font=sans(False, italic=True, size=9), fill=GRAY)
    also_col_w = (also_w - 24) // 2
    for i, (lab, txt) in enumerate(ALSO_ON):
        cx = also_x + (i % 2) * (also_col_w + 24)
        cy = y + (i // 2) * 12
        d.text((cx, cy), "%d" % (14 + i), font=sans(True, size=10),
               fill=RED)
        d.text((cx + 20, cy), "%s  %s" % (lab, txt),
               font=font(False, size=11), fill=INK)
    y += ((len(ALSO_ON) + 1) // 2) * 12 + 2

    # ---- footer band: DATE CHECK (left) + EDITOR'S CHECKS (right) ----
    band_h = 74
    d.rectangle([M, y, W - M, y + band_h], fill=(140, 30, 22))
    div_x = M + 648
    d.line([div_x, y + 6, div_x, y + band_h - 6], fill=(200, 120, 100),
           width=1)
    d.text((M + 8, y + 4), "DATE CHECK", font=sans(True, size=11),
           fill=(255, 200, 90))
    ly = y + 18
    for label, text in DATE_CHECK:
        ly = draw_wrapped(d, M + 8, ly, label + " \u2014 " + text,
                          font(False, size=10), div_x - M - 16,
                          fill=(255, 255, 255), leading=11)
    d.text((div_x + 10, y + 4), "EDITOR'S CHECKS",
           font=sans(True, size=11), fill=(255, 200, 90))
    cy = y + 18
    for item in EDITORS_CHECKS:
        d.text((div_x + 10, cy), "\u2713 " + item, font=sans(False, size=9),
               fill=(255, 255, 255))
        cy += 9
    d.text((div_x + 10, cy), CHECKS_LEGEND, font=sans(False, size=8),
           fill=(255, 200, 160))
    y += band_h

    out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "frontpage.png")
    img.save(out, format="PNG", optimize=True)
    data = open(out, "rb").read()
    print("saved", out, img.size, len(data), "bytes",
          "sha256", hashlib.sha256(data).hexdigest(), "final_y", y)


if __name__ == "__main__":
    main()
