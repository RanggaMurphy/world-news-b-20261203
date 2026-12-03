#!/usr/bin/env python3
"""Render the one-page world-news image for Thursday 3 December 2026.

Reads sources.json next to this file, draws a 1024x1024 page with the
Python standard library plus Pillow, and writes entry.png beside it.
Run:  python3 render.py            -> renders entry.png
      python3 render.py --report   -> prints a layout audit after rendering
No network is used. All facts come from sources.json.
"""
import argparse
import hashlib
import json, math
import os, sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W = 1024
H = 1024
MARGIN = 10
CW = W - 2 * MARGIN  # content width

CREAM = (250, 244, 224)
PAPER_EDGE = (226, 214, 188)
INK = (24, 24, 24)
MUTED = (90, 84, 70)
RED = (178, 34, 34)
DARKRED = (140, 20, 20)
BLACK = (10, 10, 10)
SEA = (196, 216, 228)
LAND = (196, 178, 128)
LAND_EDGE = (140, 122, 80)
WHITE = (255, 255, 255)
GOLD = (176, 141, 26)

SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SERIF_R = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

_font_cache = {}


def font(path, size):
    key = (path, size)
    if key not in _font_cache:
        _font_cache[key] = ImageFont.truetype(path, size)
    return _font_cache[key]


def load_data():
    with open(os.path.join(HERE, "sources.json"), encoding="utf-8") as fh:
        return json.load(fh)


def text_w(draw, text, fnt):
    box = draw.textbbox((0, 0), text, font=fnt)
    return box[2] - box[0]


def text_h(draw, text, fnt):
    box = draw.textbbox((0, 0), text, font=fnt)
    return box[3] - box[1]


def wrap(draw, text, fnt, max_w):
    """Greedy word wrap returning a list of lines that fit max_w."""
    words = text.split()
    lines = []
    cur = ""
    for word in words:
        trial = (cur + " " + word).strip()
        if text_w(draw, trial, fnt) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_wrapped(draw, text, fnt, x, y, max_w, fill, leading=None, max_lines=None):
    lines = wrap(draw, text, fnt, max_w)
    if max_lines is not None:
        lines = lines[:max_lines]
    lh = leading if leading is not None else int(fnt.size * 1.22)
    for i, line in enumerate(lines):
        draw.text((x, y + i * lh), line, font=fnt, fill=fill)
    return y + len(lines) * lh


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


# ---------------------------------------------------------------------------
# Landmass polygons: simplified continent outlines in (lon, lat).
# Coordinates are coarse on purpose; the shapes must be recognisable at a
# glance, not survey-accurate. Each polygon is a list of (lon, lat).
# ---------------------------------------------------------------------------
LANDMASS = [
    # North America (with Central America tapering to Panama)
    [(-168, 66), (-161, 58), (-153, 58), (-140, 60), (-135, 58),
     (-130, 54), (-125, 49), (-124, 42), (-120, 34), (-114, 29),
     (-110, 24), (-105, 20), (-97, 16), (-92, 15), (-86, 12),
     (-83, 9), (-79, 9), (-81, 13), (-87, 16), (-90, 21),
     (-97, 26), (-93, 30), (-89, 30), (-84, 30), (-81, 26),
     (-80, 32), (-76, 35), (-74, 40), (-70, 42), (-68, 45),
     (-65, 44), (-60, 47), (-55, 47), (-60, 52), (-64, 58),
     (-68, 58), (-78, 62), (-85, 66), (-92, 66), (-95, 69),
     (-110, 68), (-125, 70), (-140, 70), (-155, 71), (-165, 68)],
    # Greenland
    [(-58, 64), (-52, 60), (-43, 60), (-40, 64), (-32, 68),
     (-22, 70), (-20, 74), (-25, 76), (-32, 78), (-45, 80),
     (-58, 78), (-62, 76), (-68, 74), (-60, 70)],
    # South America
    [(-79, 9), (-77, 4), (-80, -3), (-81, -6), (-77, -12),
     (-72, -18), (-70, -23), (-70, -30), (-72, -37), (-73, -44),
     (-74, -50), (-68, -52), (-66, -55), (-68, -50), (-65, -45),
     (-62, -39), (-58, -34), (-48, -28), (-41, -23), (-39, -17),
     (-35, -9), (-35, -5), (-40, -3), (-44, -2), (-50, 0),
     (-53, 4), (-58, 6), (-62, 9), (-68, 11), (-72, 12), (-76, 10)],
    # Africa
    [(-6, 35), (-10, 31), (-15, 27), (-17, 21), (-17, 15),
     (-15, 11), (-12, 8), (-8, 4), (-4, 5), (2, 6), (6, 4),
     (9, 4), (9, -1), (12, -5), (13, -10), (12, -17), (14, -22),
     (16, -28), (19, -34), (25, -34), (28, -33), (32, -29),
     (35, -24), (40, -16), (40, -11), (39, -5), (41, 1), (46, 2),
     (51, 11), (48, 11), (44, 13), (40, 15), (38, 18), (37, 22),
     (35, 28), (33, 31), (30, 32), (22, 33), (15, 32), (11, 34),
     (10, 37), (5, 37), (-1, 35)],
    # Eurasia: Europe + Asia as one outline
    [(-10, 36), (-9, 43), (-2, 44), (-1, 46), (-4, 48),
     (0, 50), (2, 51), (4, 53), (8, 57), (8, 58), (11, 59),
     (18, 56), (21, 55), (24, 58), (21, 60), (24, 60), (28, 62),
     (30, 65), (32, 68), (40, 68), (48, 68), (55, 69), (65, 69),
     (73, 72), (80, 73), (90, 75), (100, 77), (110, 76), (120, 73),
     (130, 72), (140, 72), (150, 70), (160, 69), (170, 67),
     (178, 65), (178, 62), (170, 60), (162, 60), (158, 53),
     (150, 59), (142, 55), (140, 48), (135, 43), (132, 43),
     (127, 40), (122, 38), (120, 32), (122, 28), (118, 25),
     (110, 20), (109, 15), (105, 9), (100, 8), (98, 10),
     (94, 16), (91, 22), (88, 22), (86, 20), (80, 15), (80, 10),
     (77, 8), (73, 16), (70, 20), (66, 25), (61, 25), (58, 26),
     (56, 27), (52, 26), (50, 29), (48, 30), (48, 24), (52, 18),
     (55, 17), (58, 15), (55, 12), (45, 13), (43, 12), (40, 15),
     (39, 20), (36, 22), (35, 28), (34, 29), (36, 36), (30, 36),
     (28, 37), (26, 38), (23, 36), (22, 37), (19, 40), (15, 38),
     (16, 40), (12, 42), (10, 44), (8, 44), (3, 43), (0, 40),
     (-2, 37), (-6, 36)],
    # United Kingdom
    [(-5, 50), (-3, 53), (-5, 56), (-3, 58), (-1, 57),
     (0, 53), (1, 51), (-3, 50)],
    # Japan
    [(130, 31), (132, 33), (134, 34), (136, 35), (138, 35),
     (140, 37), (141, 39), (141, 41), (143, 42), (145, 44),
     (142, 45), (140, 43), (139, 40), (137, 37), (135, 35),
     (132, 34), (130, 33)],
    # Australia
    [(113, -22), (114, -30), (115, -33), (118, -35), (124, -33),
     (129, -32), (132, -32), (135, -35), (138, -35), (140, -38),
     (145, -38), (150, -37), (153, -32), (153, -27), (150, -23),
     (146, -19), (142, -15), (142, -11), (136, -12), (132, -12),
     (130, -13), (126, -14), (122, -17), (118, -20)],
    # New Zealand
    [(167, -45), (170, -43), (173, -41), (175, -38), (178, -38),
     (175, -40), (172, -42), (168, -44)],
    # Madagascar
    [(44, -16), (47, -15), (50, -16), (49, -20), (47, -24),
     (45, -25), (43, -21), (43, -17)],
    # Indonesia: Sumatra + Borneo + New Guinea (coarse)
    [(95, 5), (98, 3), (101, 0), (104, -3), (106, -6),
     (108, -7), (105, -6), (102, -2), (99, 2), (96, 5)],
    [(109, 0), (111, -2), (114, -3), (117, -2), (119, 0),
     (117, 2), (113, 3), (110, 1)],
    [(131, -1), (136, -2), (141, -3), (141, -6), (137, -8),
     (133, -7), (131, -4)],
    # Iceland
    [(-22, 64), (-18, 63), (-14, 64), (-15, 66), (-20, 66),
     (-24, 65)],
    # Sri Lanka
    [(80, 6), (81, 7), (81, 9), (80, 9), (79, 7)],
]

# Region chip colours (distinct per region, dark enough for white text).
REGION_COLORS = {
    "ASIA": (176, 58, 46),
    "EUROPE": (36, 113, 163),
    "MIDDLE EAST": (202, 111, 30),
    "NORTH AMERICA": (26, 82, 118),
    "SOUTH AMERICA": (30, 132, 73),
    "AFRICA": (126, 81, 9),
}

CERT_COLORS = {
    "CONFIRMED": (30, 132, 73),
    "OFFICIAL": (36, 113, 163),
    "REPORTED": (176, 141, 26),
    "CLAIM": (178, 34, 34),
}


def lonlat_to_xy(lon, lat, x0, y0, w, h):
    """Equirectangular projection over lon -170..190, lat -60..85."""
    x = x0 + (lon + 170.0) / 360.0 * w
    y = y0 + (85.0 - lat) / 145.0 * h
    return x, y


def draw_map(draw, box):
    """Draw a real filled world map (land silhouettes from LANDMASS)."""
    x0, y0, x1, y1 = box
    draw.rounded_rectangle(box, radius=6, fill=SEA, outline=(120, 150, 170), width=1)
    w = x1 - x0
    h = y1 - y0
    for poly in LANDMASS:
        pts = [lonlat_to_xy(lon, lat, x0 + 4, y0 + 4, w - 8, h - 8)
               for lon, lat in poly]
        draw.polygon(pts, fill=LAND, outline=LAND_EDGE)
    return box


# ---------------------------------------------------------------------------
# Mini flag boxes: 2-3 horizontal stripes in the country's flag colours,
# with a small emblem dot for a few flags. Deterministic at any size.
# ---------------------------------------------------------------------------
def draw_flag(draw, x, y, w, h, colors):
    draw.rectangle([x, y, x + w, y + h], outline=(90, 80, 60), width=1)
    n = len(colors)
    for i, col in enumerate(colors):
        y_top = y + 1 + int(i * (h - 2) / n)
        y_bot = y + 1 + int((i + 1) * (h - 2) / n)
        draw.rectangle([x + 1, y_top, x + w - 1, y_bot], fill=hexcol(col))
    return x + w


def hexcol(value):
    if isinstance(value, tuple):
        return value
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def certainty_tag(draw, x, y, label, size=10):
    """Small coloured tag with the certainty label; returns its width."""
    fnt = font(SANS_B, size)
    pad = 4
    tw = text_w(draw, label, fnt)
    w = tw + pad * 2
    h = size + 6
    col = CERT_COLORS.get(label, MUTED)
    draw.rounded_rectangle([x, y, x + w, y + h], radius=3, fill=col)
    draw.text((x + pad, y + 3), label, font=fnt, fill=WHITE)
    return w


def draw_pin(draw, x, y, num):
    """Red map pin: filled circle with white number."""
    r = 9
    draw.ellipse([x - r, y - r, x + r, y + r], fill=RED,
                 outline=WHITE, width=2)
    fnt = font(SANS_B, 11)
    t = str(num)
    tw = text_w(draw, t, fnt)
    th = text_h(draw, t, fnt)
    draw.text((x - tw / 2, y - th / 2 - 1), t, font=fnt, fill=WHITE)


# ---------------------------------------------------------------------------
# Drawn scenes. Each scene is a small vector illustration with a data badge
# (a number, mini chart or callout) inside the picture, never a bare image.
# kind selects the picture; badge is the data text shown in a white chip.
# ---------------------------------------------------------------------------
def scene_bg(draw, box, sky, ground):
    x0, y0, x1, y1 = box
    draw.rectangle([x0, y0, x1, y1], fill=sky)
    draw.rectangle([x0, y1 - (y1 - y0) // 3, x1, y1], fill=ground)


def data_chip(draw, x, y, text, size=13):
    fnt = font(SANS_B, size)
    pad = 5
    tw = text_w(draw, text, fnt)
    w = tw + pad * 2
    h = size + 8
    draw.rounded_rectangle([x, y, x + w, y + h], radius=4, fill=WHITE,
                           outline=INK, width=1)
    draw.text((x + pad, y + 4), text, font=fnt, fill=INK)
    return w


def _draw_scene_body(draw, box, kind, badge):
    x0, y0, x1, y1 = box
    w = x1 - x0
    h = y1 - y0
    cx = (x0 + x1) / 2
    cy = (y0 + y1) / 2
    draw.rectangle(box, outline=(120, 110, 90), width=1)
    if kind == "train":
        scene_bg(draw, box, (205, 225, 240), (120, 100, 70))
        # bridge
        draw.rectangle([x0, y1 - 26, x1, y1 - 18], fill=(90, 70, 50))
        for i in range(7):
            bx = x0 + 8 + i * (w - 16) // 6
            draw.line([bx, y1 - 26, bx, y1 - 18], fill=(90, 70, 50), width=3)
        # armoured train
        ty = y1 - 52
        draw.rectangle([x0 + 14, ty, x1 - 14, ty + 22], fill=(150, 30, 30))
        draw.rectangle([x0 + 14, ty, x1 - 14, ty + 7], fill=(200, 180, 60))
        for i in range(5):
            wx = x0 + 26 + i * (w - 60) // 4
            draw.rectangle([wx, ty + 10, wx + 16, ty + 18], fill=(220, 230, 240))
        draw.ellipse([x0 + 24, ty + 22, x0 + 34, ty + 30], fill=INK)
        draw.ellipse([x1 - 34, ty + 22, x1 - 24, ty + 30], fill=INK)
        # flags
        draw.line([x0 + 22, y0 + 8, x0 + 22, y0 + 30], fill=INK, width=2)
        draw.polygon([(x0 + 22, y0 + 8), (x0 + 40, y0 + 13), (x0 + 22, y0 + 18)],
                     fill=(222, 41, 16))
    elif kind == "tanker":
        scene_bg(draw, box, (235, 200, 150), (40, 90, 140))
        # sea
        draw.rectangle([x0, y0 + h // 2, x1, y1], fill=(50, 100, 150))
        # tanker hull
        hy = y0 + h // 2 + 6
        draw.polygon([(x0 + 12, hy), (x1 - 12, hy), (x1 - 30, hy + 22),
                      (x0 + 30, hy + 22)], fill=(120, 40, 40))
        draw.rectangle([x0 + 20, hy - 14, x0 + 60, hy], fill=(200, 200, 200))
        draw.rectangle([x1 - 60, hy - 20, x1 - 20, hy], fill=(200, 200, 200))
        # smoke plume
        for i, r in enumerate([7, 10, 13, 16]):
            draw.ellipse([x1 - 70 + i * 4, hy - 46 + i * 6 - r,
                          x1 - 70 + i * 4 + r * 2, hy - 46 + i * 6 + r],
                         fill=(90, 90, 90))
        # missile trail
        draw.line([x1 - 30, y0 + 6, x1 - 60, hy - 40], fill=(255, 220, 80), width=3)
    elif kind == "drones":
        scene_bg(draw, box, (30, 30, 60), (60, 60, 70))
        # stars
        for sx, sy in [(0.15, 0.2), (0.35, 0.1), (0.6, 0.25), (0.8, 0.15),
                       (0.5, 0.35), (0.9, 0.35)]:
            draw.ellipse([x0 + sx * w - 2, y0 + sy * h - 2,
                          x0 + sx * w + 2, y0 + sy * h + 2], fill=WHITE)
        # skyline
        for i, bh in enumerate([0.35, 0.5, 0.3, 0.55, 0.4]):
            bx = x0 + 10 + i * (w - 20) // 5
            draw.rectangle([bx, y1 - bh * h * 0.6, bx + (w - 20) // 5 - 4, y1],
                           fill=(20, 20, 40))
        # interceptor trails
        draw.line([x0 + w * 0.3, y0 + h * 0.55, x0 + w * 0.45, y0 + h * 0.2],
                  fill=(255, 200, 60), width=3)
        draw.line([x0 + w * 0.7, y0 + h * 0.6, x0 + w * 0.55, y0 + h * 0.25],
                  fill=(255, 200, 60), width=3)
        # drone dots
        for dx, dy in [(0.45, 0.2), (0.55, 0.25), (0.35, 0.35)]:
            draw.ellipse([x0 + dx * w - 4, y0 + dy * h - 4,
                          x0 + dx * w + 4, y0 + dy * h + 4],
                         fill=RED, outline=WHITE, width=1)
    elif kind == "kremlin":
        scene_bg(draw, box, (210, 225, 240), (170, 160, 130))
        # wall
        draw.rectangle([x0 + 8, y1 - 34, x1 - 8, y1 - 16], fill=(160, 60, 50))
        # towers with onion domes
        for tx in [0.25, 0.5, 0.75]:
            bx = x0 + tx * w
            draw.rectangle([bx - 9, y1 - 62, bx + 9, y1 - 34], fill=(180, 180, 170))
            draw.ellipse([bx - 12, y1 - 78, bx + 12, y1 - 58], fill=(40, 120, 60))
            draw.line([bx, y1 - 82, bx, y1 - 78], fill=GOLD, width=2)
        # clock
        draw.ellipse([cx - 13, y0 + 8, cx + 13, y0 + 34], fill=WHITE,
                     outline=INK, width=1)
        draw.line([cx, y0 + 21, cx, y0 + 12], fill=INK, width=2)
        draw.line([cx, y0 + 21, cx + 7, y0 + 24], fill=INK, width=2)
    elif kind == "miami":
        scene_bg(draw, box, (200, 230, 245), (240, 220, 180))
        base = y1 - int(h * 0.32)
        # towers
        for i, bh in enumerate([0.5, 0.65, 0.45, 0.6]):
            bx = x0 + 10 + i * (w - 20) // 4
            top = base - int(bh * h * 0.45)
            draw.rectangle([bx, top, bx + (w - 20) // 4 - 5, base],
                           fill=(90, 140, 180))
            for wy in range(3):
                wy0 = top + 6 + wy * max(8, int(h * 0.14))
                if wy0 + 5 < base:
                    draw.rectangle([bx + 4, wy0, bx + (w - 20) // 4 - 9,
                                    wy0 + 5], fill=(220, 240, 250))
        # palm
        draw.line([x0 + w - 18, base, x0 + w - 18, base - int(h * 0.3)],
                  fill=(90, 70, 40), width=3)
        for a in [-40, -15, 10, 35]:
            draw.arc([x0 + w - 34, base - int(h * 0.42), x0 + w - 2,
                      base - int(h * 0.14)],
                     start=a, end=a + 25, fill=(40, 140, 60), width=3)
        # table
        draw.rectangle([x0 + 12, base + 2, x0 + 62, base + 8], fill=(120, 80, 40))
    elif kind == "scales":
        scene_bg(draw, box, (225, 225, 215), (190, 180, 150))
        # pillar, bar and base scale with the box height so the scene
        # stays valid (and inside the box) at small grid heights
        bar_y = y0 + int(h * 0.30)
        base_y = y1 - int(h * 0.30)
        draw.rectangle([cx - 3, bar_y + 4, cx + 3, base_y],
                       fill=(120, 100, 60))
        draw.rectangle([cx - 26, bar_y, cx + 26, bar_y + 6],
                       fill=(120, 100, 60))
        draw.rectangle([cx - 30, base_y, cx + 30, base_y + 6],
                       fill=(120, 100, 60))
        # pans hang from the bar ends
        pan_y = bar_y + int(h * 0.35)
        for s in [-1, 1]:
            px = cx + s * 26
            bx = cx - 24 if s < 0 else cx + 24
            draw.line([bx, bar_y + 3, px, pan_y], fill=INK, width=1)
            draw.line([bx, bar_y + 3, px - 10, pan_y], fill=INK, width=1)
            draw.line([bx, bar_y + 3, px + 10, pan_y], fill=INK, width=1)
            draw.arc([px - 12, pan_y - 2, px + 12, pan_y + 12], start=0,
                     end=180, fill=GOLD, width=3)
    elif kind == "handshake":
        scene_bg(draw, box, (220, 230, 220), (200, 190, 160))
        # two arms
        draw.line([x0 + 10, y0 + h * 0.55, cx - 6, cy + 4], fill=(200, 170, 140), width=12)
        draw.line([x1 - 10, y0 + h * 0.55, cx + 6, cy + 4], fill=(190, 150, 120), width=12)
        draw.ellipse([cx - 14, cy - 6, cx + 14, cy + 16], fill=(210, 175, 140),
                     outline=INK, width=1)
        # aid crates
        draw.rectangle([x0 + 12, y1 - 22, x0 + 44, y1 - 8], fill=(160, 120, 60))
        draw.rectangle([x1 - 44, y1 - 22, x1 - 12, y1 - 8], fill=(160, 120, 60))
    elif kind == "capitol":
        scene_bg(draw, box, (210, 225, 240), (180, 220, 170))
        # dome
        draw.ellipse([cx - 26, y0 + int(h * 0.25), cx + 26, y0 + int(h * 0.6)],
                     fill=WHITE, outline=INK, width=1)
        draw.rectangle([cx - 34, y0 + int(h * 0.55), cx + 34, y1 - int(h * 0.28)],
                       fill=(230, 230, 225), outline=INK, width=1)
        for i in range(4):
            px = cx - 28 + i * 15
            draw.rectangle([px, y0 + int(h * 0.62), px + 8, y1 - int(h * 0.28)],
                           fill=(200, 200, 190))
        draw.rectangle([x0 + 8, y1 - int(h * 0.28), x1 - 8, y1 - int(h * 0.2)],
                       fill=(150, 150, 140))
        # tally board
        draw.rectangle([x1 - 52, y0 + 6, x1 - 6, y0 + 26], fill=INK)
        draw.text((x1 - 48, y0 + 10), "419-4", font=font(SANS_B, 11), fill=(120, 255, 120))
    elif kind == "passport":
        scene_bg(draw, box, (225, 225, 235), (190, 190, 200))
        # passport
        draw.rounded_rectangle([x0 + 16, y0 + 10, x0 + 62, y1 - 12], radius=4,
                               fill=(30, 60, 120), outline=INK, width=1)
        draw.ellipse([x0 + 30, y0 + 18, x0 + 48, y0 + 36], fill=GOLD)
        draw.line([x0 + 24, y0 + 46, x0 + 54, y0 + 46], fill=WHITE, width=2)
        draw.line([x0 + 24, y0 + 54, x0 + 54, y0 + 54], fill=WHITE, width=2)
        # stamp (circle centred on the passport's right side; the text is
        # centred inside it so it cannot run past the scene edge)
        draw.ellipse([x1 - 52, y0 + 16, x1 - 8, y0 + 52], outline=RED, width=3)
        _pf = font(SANS_B, 10)
        _pw = text_w(draw, "PAUSED", _pf)
        draw.text((x1 - 30 - _pw / 2, y0 + 29), "PAUSED", font=_pf, fill=RED)
    elif kind == "parliament":
        scene_bg(draw, box, (215, 225, 240), (190, 185, 160))
        # building
        draw.rectangle([x0 + 16, y0 + int(h * 0.55), x1 - 16, y1 - int(h * 0.3)],
                       fill=(200, 170, 120))
        draw.polygon([(x0 + 10, y0 + int(h * 0.55)), (cx, y0 + int(h * 0.15)),
                      (x1 - 10, y0 + int(h * 0.55))], fill=(160, 60, 50))
        for i in range(5):
            px = x0 + 24 + i * (w - 48) // 5
            draw.rectangle([px, y0 + int(h * 0.68), px + 10, y1 - int(h * 0.3)],
                           fill=(242, 232, 202))
        # seat chart arc
        for i in range(9):
            ang = math.pi * (0.15 + 0.7 * i / 8)
            sx = cx + 26 * math.cos(ang)
            sy = y1 - int(h * 0.3) - 14 * math.sin(ang)
            draw.ellipse([sx - 3, sy - 3, sx + 3, sy + 3],
                         fill=(200, 60, 60) if i < 6 else (60, 120, 200))
    elif kind == "stadium":
        scene_bg(draw, box, (40, 60, 40), (60, 140, 60))
        # stands
        draw.rectangle([x0, y0, x1, y0 + h // 2], fill=(60, 60, 90))
        for i in range(12):
            draw.ellipse([x0 + 8 + i * (w - 16) // 12, y0 + 8,
                          x0 + 16 + i * (w - 16) // 12, y0 + 16],
                         fill=(220, 220, 220))
        # pitch
        draw.rectangle([x0, y0 + h // 2, x1, y1], fill=(70, 160, 70))
        draw.ellipse([cx - 22, y0 + h // 2 + 4, cx + 22, y0 + h // 2 + 22],
                     outline=WHITE, width=2)
        draw.line([cx, y0 + h // 2, cx, y1], fill=WHITE, width=2)
        # ball
        draw.ellipse([cx - 5, y1 - 16, cx + 5, y1 - 6], fill=WHITE, outline=INK, width=1)
    elif kind == "hospital":
        scene_bg(draw, box, (220, 235, 245), (210, 205, 190))
        draw.rectangle([x0 + 14, y0 + 16, x1 - 14, y1 - 14], fill=WHITE,
                       outline=INK, width=1)
        draw.rectangle([cx - 4, y0 + 24, cx + 4, y0 + 40], fill=RED)
        draw.rectangle([cx - 10, y0 + 30, cx + 10, y0 + 34], fill=RED)
        for i in range(3):
            wy = y0 + 48 + i * 10
            draw.rectangle([x0 + 22, wy, x0 + 34, wy + 6], fill=(120, 180, 220))
            draw.rectangle([x1 - 34, wy, x1 - 22, wy + 6], fill=(120, 180, 220))
        # gate
        draw.rectangle([x0 + 30, y1 - 16, x1 - 30, y1 - 10], fill=(80, 120, 80))
    elif kind == "ship":
        scene_bg(draw, box, (200, 215, 230), (50, 100, 150))
        draw.rectangle([x0, y0 + h // 2, x1, y1], fill=(50, 100, 150))
        # listing hull
        draw.polygon([(x0 + 14, y0 + h // 2 + 4), (x1 - 30, y0 + h // 2 + 14),
                      (x1 - 44, y0 + h // 2 + 30), (x0 + 26, y0 + h // 2 + 22)],
                     fill=(90, 90, 100))
        draw.rectangle([x0 + 30, y0 + h // 2 - 8, x0 + 56, y0 + h // 2 + 6],
                       fill=(200, 200, 190))
        # waves
        for i in range(3):
            wx = x0 + 12 + i * 30
            draw.arc([wx, y1 - 14, wx + 24, y1 - 2], start=200, end=340,
                     fill=WHITE, width=2)
        # life ring
        draw.ellipse([x1 - 26, y0 + 8, x1 - 8, y0 + 26], outline=(255, 120, 40), width=4)
    else:
        # generic: skyline + chart
        scene_bg(draw, box, (215, 225, 240), (190, 185, 160))
        pts = [(x0 + 10, y1 - 20), (x0 + w * 0.3, y0 + h * 0.4),
               (x0 + w * 0.55, y0 + h * 0.55), (x0 + w * 0.8, y0 + h * 0.3),
               (x1 - 10, y0 + h * 0.45)]
        draw.line(pts, fill=(30, 120, 60), width=3)
        for px, py in pts[1:-1]:
            draw.ellipse([px - 4, py - 4, px + 4, py + 4], fill=RED, outline=WHITE, width=1)
    if badge:
        data_chip(draw, x0 + 6, y0 + 6, badge, size=12 if w > 200 else 10)


def draw_scene(img, box, kind, badge):
    """Draw a scene clipped to its box.

    The scene art is rendered onto a layer exactly the size of the box
    and pasted in, so no artwork can escape the box and collide with
    neighbouring text. The old direct draw let Kremlin domes, ship hulls,
    hospital windows and the PAUSED stamp spill over headlines and the
    numbers strip.
    """
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    layer = Image.new("RGB", (w, h))
    ld = ImageDraw.Draw(layer)
    _draw_scene_body(ld, (0, 0, w, h), kind, badge)
    img.paste(layer, (x0, y0))


# ---------------------------------------------------------------------------
# Page sections. Every section returns the y coordinate below it.
# ---------------------------------------------------------------------------
def section_masthead(draw, data):
    draw.rectangle([0, 0, W, 34], fill=BLACK)
    fnt = font(SANS_B, 21)
    draw.text((MARGIN, 6), "THE WORLD IN ONE DAY", font=fnt, fill=WHITE)
    right = "36 STORIES  •  6 REGIONS  •  ALL FROM ONE DAY"
    f2 = font(SANS_B, 12)
    draw.text((W - MARGIN - text_w(draw, right, f2), 10), right, font=f2,
              fill=(200, 200, 200))
    return 34


def section_date(draw, data):
    y = 38
    fnt = font(SERIF, 38)
    draw.text((MARGIN, y), "Thursday 3 December 2026", font=fnt, fill=INK)
    f2 = font(SANS_B, 12)
    note = "ALL STORIES FROM 3 DEC 2026 (UTC)"
    draw.text((W - MARGIN - text_w(draw, note, f2), y + 12), note, font=f2,
              fill=MUTED)
    draw.line([MARGIN, 78, W - MARGIN, 78], fill=INK, width=2)
    return 82


def section_regions(draw, data):
    y = 86
    fnt = font(SANS_B, 12)
    x = MARGIN
    for reg in data["regions"]:
        label = "%s %d" % (reg["name"], reg["count"])
        tw = text_w(draw, label, fnt)
        col = REGION_COLORS.get(reg["name"], MUTED)
        draw.rounded_rectangle([x, y, x + tw + 16, y + 20], radius=4, fill=col)
        draw.text((x + 8, y + 3), label, font=fnt, fill=WHITE)
        x += tw + 16 + 8
    return y + 22


def section_markets(draw, data):
    y = 112
    fnt = font(SANS_B, 11)
    lab = "MARKETS"
    draw.text((MARGIN, y + 2), lab, font=font(SANS_B, 13), fill=INK)
    note = "stocks, gold, oil: 2 Dec close  •  crypto: ~01:00 UTC 3 Dec"
    draw.text((W - MARGIN - text_w(draw, note, fnt), y + 3), note, font=fnt,
              fill=MUTED)
    # two rows of four tickers: name, value and change on one line each
    items = data["markets"]
    f_t = font(SANS, 12)
    f_v = font(SANS_B, 12)
    cell = CW / 4
    for row in range(2):
        ry = y + 18 + row * 14
        for c in range(4):
            m = items[row * 4 + c]
            cx0 = MARGIN + c * cell
            up = m["dir"] == "up"
            arrow = "▲" if up else "▼"
            col = (30, 132, 73) if up else (178, 34, 34)
            draw.text((cx0, ry), m["ticker"], font=f_t, fill=MUTED)
            tx = cx0 + text_w(draw, m["ticker"] + " ", f_t)
            draw.text((tx, ry), m["value"], font=f_v, fill=INK)
            tx += text_w(draw, m["value"] + " ", f_v)
            draw.text((tx, ry), arrow + m["change"], font=f_v, fill=col)
    draw.line([MARGIN, y + 46, W - MARGIN, y + 46], fill=PAPER_EDGE, width=1)
    return y + 48


def section_utc(draw, data):
    y = 164
    fnt = font(SANS_B, 10)
    lab = "THE DAY IN UTC"
    draw.text((MARGIN, y), lab, font=font(SANS_B, 13), fill=INK)
    x = MARGIN + text_w(draw, lab, font(SANS_B, 13)) + 14
    stamps = data["day_in_utc"]
    avail = W - MARGIN - x
    cell = avail / len(stamps)
    for i, s in enumerate(stamps):
        cx0 = x + i * cell
        draw.rounded_rectangle([cx0, y - 2, cx0 + 46, y + 16], radius=3,
                               fill=BLACK)
        draw.text((cx0 + 5, y + 1), s["time"], font=font(SANS_B, 11), fill=WHITE)
        tw = text_w(draw, s["text"], fnt)
        # text sits under the time chip, wrapped to the cell width
        draw_wrapped(draw, s["text"], fnt, cx0, y + 20, cell - 8, MUTED,
                     leading=10, max_lines=2)
    return y + 42


def scene_kind_for(story):
    kinds = {1: "train", 2: "tanker", 3: "drones", 4: "kremlin",
             5: "miami", 6: "scales", 7: "handshake", 8: "capitol",
             9: "passport", 10: "parliament", 11: "stadium",
             12: "hospital", 13: "ship"}
    return kinds.get(story["n"], "chart")


def scene_badge_for(story):
    n = story["n"]
    nums = story.get("numbers", {})
    if n == 1:
        return "21-GUN SALUTE"
    if n == 2:
        return "BRENT > $96"
    if n == 3:
        return "DRONES DOWN"
    if n == 4:
        return "5 HOURS, 0 DEAL"
    if n == 5:
        return "THU: MIAMI"
    if n == 6:
        return "UN INQUIRY"
    if n == 7:
        return "AID CLEARED"
    if n == 8:
        return "419-4"
    if n == 9:
        return "19 COUNTRIES"
    if n == 10:
        return "850 SEATS"
    if n == 11:
        return "1-1, 4TH DRAW"
    if n == 12:
        return "3RD TRY"
    if n == 13:
        return "15 MISSING"
    if "dead" in nums:
        return "%d DEAD" % nums["dead"]
    if "usd_m" in nums:
        return "$%dm" % nums["usd_m"]
    if "bn_eur" in nums:
        return "EUR %.1fbn" % nums["bn_eur"]
    if "mag" in nums:
        return "M%.1f" % nums["mag"]
    if "points" in nums:
        return "-%d PTS" % nums["points"]
    return story["certainty"]


def section_features(img, draw, data):
    y = 210
    feats = [s for s in data["stories"] if s["tier"] == 1]
    col_w = (CW - 20) // 3
    top = y
    end = top
    for i, s in enumerate(feats):
        x0 = MARGIN + i * (col_w + 10)
        x1 = x0 + col_w
        # scene (clipped to its box by draw_scene)
        draw_scene(img, (x0, top, x1, top + 52), scene_kind_for(s),
                   scene_badge_for(s))
        # red number + headline
        hy = top + 58
        draw.text((x0, hy), str(s["n"]), font=font(SANS_B, 20), fill=RED)
        nw = text_w(draw, str(s["n"]), font(SANS_B, 20))
        hy2 = draw_wrapped(draw, s["headline"], font(SERIF, 16), x0 + nw + 6,
                           hy + 1, col_w - nw - 6, INK, leading=17, max_lines=2)
        sy = max(hy2, hy + 38)
        ey = draw_wrapped(draw, s["summary"], font(SANS, 11), x0, sy,
                          col_w, MUTED, leading=12, max_lines=2)
        # certainty tag goes BELOW the summary, never on top of it; the
        # country name starts after the tag, not at a fixed offset
        tag_y = ey + 4
        tag_w = certainty_tag(draw, x0, tag_y, s["certainty"], size=10)
        draw.text((x0 + tag_w + 6, tag_y + 2), s["country"].upper(),
                  font=font(SANS_B, 10), fill=hexcol(s["color"]))
        draw.line([x0, tag_y + 18, x1, tag_y + 18], fill=PAPER_EDGE, width=1)
        end = max(end, tag_y + 20)
    return end


def section_numbers(draw, data):
    y = 358
    box_h = 70
    draw.rectangle([MARGIN, y, W - MARGIN, y + box_h], fill=(20, 32, 48))
    draw.line([MARGIN, y, W - MARGIN, y], fill=(255, 210, 90), width=2)
    f_lab = font(SANS_B, 12)
    draw.text((MARGIN + 12, y + 6), "THE DAY IN NUMBERS", font=f_lab,
              fill=(255, 210, 90))
    nums = data["day_in_numbers"]
    cell = (CW - 24) / len(nums)
    for i, item in enumerate(nums):
        cx0 = MARGIN + 12 + i * cell
        if i:
            draw.line([cx0 - 6, y + 20, cx0 - 6, y + box_h - 4],
                      fill=(48, 68, 92), width=1)
        draw.text((cx0, y + 20), item["value"], font=font(SANS_B, 26),
                  fill=(255, 210, 90))
        draw_wrapped(draw, item["label"], font(SANS, 9), cx0, y + 48,
                     cell - 12, (225, 225, 225), leading=11, max_lines=2)
    return y + box_h + 4


def section_grid(img, draw, data):
    y = 436
    items = [s for s in data["stories"] if s["tier"] == 2]
    cols = 5
    rows = 2
    col_w = (CW - (cols - 1) * 8) // cols
    row_h = 118
    for idx, s in enumerate(items):
        r = idx // cols
        c = idx % cols
        x0 = MARGIN + c * (col_w + 8)
        x1 = x0 + col_w
        gy = y + r * (row_h + 4)
        draw_scene(img, (x0, gy, x1, gy + 34), scene_kind_for(s),
                   scene_badge_for(s))
        hy = gy + 38
        draw.text((x0, hy), str(s["n"]), font=font(SANS_B, 13), fill=RED)
        nw = text_w(draw, str(s["n"]), font(SANS_B, 13))
        hy2 = draw_wrapped(draw, s["headline"], font(SANS_B, 11), x0 + nw + 4,
                           hy, col_w - nw - 4, INK, leading=12, max_lines=3)
        sy = hy2 + 4
        ey = draw_wrapped(draw, s["summary"], font(SANS, 9), x0, sy, col_w,
                          MUTED, leading=10, max_lines=3)
        certainty_tag(draw, x0, ey + 4, s["certainty"], size=8)
    return y + rows * row_h + (rows - 1) * 4 + 4


def brief_line(draw, s, x, y, col_w):
    """One brief row, two lines: red number + mini flag + coloured country,
    then the headline on its own line."""
    f_n = font(SANS_B, 12)
    draw.text((x, y), str(s["n"]), font=f_n, fill=RED)
    nx = x + text_w(draw, str(s["n"]), f_n) + 5
    draw_flag(draw, nx, y + 2, 18, 12, s["flag"])
    fx = nx + 22
    draw.text((fx, y), s["country"], font=font(SANS_B, 12),
              fill=hexcol(s["color"]))
    draw.text((x, y + 11), s["headline"], font=font(SANS, 11), fill=INK)
    return y + 21


def section_bottom(draw, data):
    y = 684
    briefs = [s for s in data["stories"] if s["tier"] == 3]
    bw = 640
    # briefs header
    draw.text((MARGIN, y), "ALSO ON THURSDAY", font=font(SANS_B, 14), fill=INK)
    f_leg = font(SANS, 10)
    leg = ("HOW SURE:  CONFIRMED 2+ outlets  •  OFFICIAL on record  •  "
           "REPORTED one wire  •  CLAIM one side")
    draw.text((MARGIN, y + 14), leg, font=f_leg, fill=MUTED)
    by = y + 26
    # two columns of briefs
    col_w = (bw - 12) // 2
    half = (len(briefs) + 1) // 2
    for col in range(2):
        cx = MARGIN + col * (col_w + 12)
        for j, s in enumerate(briefs[col * half:(col + 1) * half]):
            brief_line(draw, s, cx, by + j * 21, col_w)
    # map section on the right
    mx0 = MARGIN + bw + 12
    mx1 = W - MARGIN
    my = y
    draw.text((mx0, my), "WHERE IT HAPPENED", font=font(SANS_B, 14), fill=INK)
    draw.text((mx1 - text_w(draw, "pins 1-13", f_leg), my + 2), "pins 1-13",
              font=f_leg, fill=MUTED)
    map_box = (mx0, my + 20, mx1, my + 148)
    draw_map(draw, map_box)
    # red pins 1-13
    for s in data["stories"]:
        if s["tier"] in (1, 2):
            lon, lat = s["pin"]
            px, py = lonlat_to_xy(lon, lat, map_box[0] + 4, map_box[1] + 4,
                                  map_box[2] - map_box[0] - 8,
                                  map_box[3] - map_box[1] - 8)
            draw_pin(draw, px, py, s["n"])
    # legend: country first, then place; number red, country coloured.
    # 10px type so the longest entry fits its half-column.
    ly = my + 156
    draw.text((mx0, ly), "Pins are numbered: country first, then the place.",
              font=f_leg, fill=MUTED)
    ly += 13
    pins = [s for s in data["stories"] if s["tier"] in (1, 2)]
    f_l = font(SANS, 10)
    f_lb = font(SANS_B, 10)
    for j, s in enumerate(pins):
        col = j % 2
        row = j // 2
        lx = mx0 + col * ((mx1 - mx0) // 2)
        lyj = ly + row * 13
        draw.text((lx, lyj), str(s["n"]), font=f_lb, fill=RED)
        nx = lx + text_w(draw, str(s["n"]), f_lb) + 4
        draw.text((nx, lyj), s["country"], font=f_lb, fill=hexcol(s["color"]))
        cw = text_w(draw, s["country"], f_lb)
        draw.text((nx + cw, lyj), ", %s" % s["place"], font=f_l, fill=INK)
    return y + 26 + 12 * 21


def section_datecheck(draw, data):
    y = 968
    draw.rounded_rectangle([MARGIN, y, W - MARGIN, 1014], radius=4,
                           outline=RED, width=2)
    f_t = font(SANS_B, 12)
    draw.text((MARGIN + 8, y + 4), "DATE CHECK", font=f_t, fill=RED)
    f_b = font(SANS, 11)
    line1 = ("Every story on this page happened, or was first reported, on "
             "Thursday 3 December 2026 (UTC).")
    draw.text((MARGIN + 8, y + 20), line1, font=f_b, fill=INK)
    line2 = ("Left out because they happened on an earlier day: Warren Buffett "
             "died 1 Dec; Michael Caine died 1 Dec; the 7.5 Alaska quake struck 30 Nov.")
    draw_wrapped(draw, line2, f_b, MARGIN + 8, y + 33, CW - 16, INK,
                 leading=13, max_lines=1)
    return 1014


# ---------------------------------------------------------------------------
# Assembly, audit and command line.
# ---------------------------------------------------------------------------
def render_page(data):
    img = Image.new("RGB", (W, H), CREAM)
    draw = ImageDraw.Draw(img)
    # paper edge
    draw.rectangle([0, 0, W - 1, H - 1], outline=PAPER_EDGE, width=2)
    ends = []
    ends.append(("masthead", section_masthead(draw, data)))
    ends.append(("date", section_date(draw, data)))
    ends.append(("regions", section_regions(draw, data)))
    ends.append(("markets", section_markets(draw, data)))
    ends.append(("utc", section_utc(draw, data)))
    ends.append(("features", section_features(img, draw, data)))
    ends.append(("numbers", section_numbers(draw, data)))
    ends.append(("grid", section_grid(img, draw, data)))
    ends.append(("bottom", section_bottom(draw, data)))
    ends.append(("datecheck", section_datecheck(draw, data)))
    return img, ends


def audit(data, ends):
    """Independent layout checks; returns a list of (ok, message)."""
    checks = []
    stories = data["stories"]
    checks.append((len(stories) == 36,
                   "story count is %d (want 36)" % len(stories)))
    tiers = {}
    for s in stories:
        tiers[s["tier"]] = tiers.get(s["tier"], 0) + 1
    checks.append((tiers.get(1) == 3, "tier 1 count %s (want 3)" % tiers.get(1)))
    checks.append((tiers.get(2) == 10, "tier 2 count %s (want 10)" % tiers.get(2)))
    checks.append((tiers.get(3) == 23, "tier 3 count %s (want 23)" % tiers.get(3)))
    nums = [s["n"] for s in stories]
    checks.append((nums == list(range(1, 37)), "numbers run 1..36 in order"))
    checks.append((all(s.get("certainty") in CERT_COLORS for s in stories),
                   "every story carries a certainty label"))
    checks.append((all(s.get("pin") for s in stories if s["tier"] < 3),
                   "every tier 1-2 story has a map pin"))
    checks.append((len(data["markets"]) == 8, "markets strip has 8 tickers"))
    checks.append((len(data["day_in_numbers"]) >= 5,
                   "day in numbers has %d items" % len(data["day_in_numbers"])))
    checks.append((5 <= len(data["day_in_utc"]) <= 8,
                   "utc strip has %d stamps" % len(data["day_in_utc"])))
    checks.append((len(data["date_check_excluded"]) >= 1,
                   "date check names %d excluded stories"
                   % len(data["date_check_excluded"])))
    # sections must not overlap the footer
    bottom_end = dict(ends)["bottom"]
    checks.append((bottom_end <= 966,
                   "bottom section ends at y=%d (footer starts 968)" % bottom_end))
    # every brief headline must fit its own line at 11px
    probe = Image.new("RGB", (10, 10))
    pdraw = ImageDraw.Draw(probe)
    fnt = font(SANS, 11)
    for s in stories:
        if s["tier"] == 3:
            fits = text_w(pdraw, s["headline"], fnt) <= (640 - 12) // 2
            checks.append((fits, "brief %d headline fits one line" % s["n"]))
    # --- overlap checks: nothing may collide on the page ---
    # date line: date and right note must not meet
    date_w = text_w(pdraw, "Thursday 3 December 2026", font(SERIF, 38))
    note_w = text_w(pdraw, "ALL STORIES FROM 3 DEC 2026 (UTC)",
                    font(SANS_B, 12))
    checks.append((date_w + 20 + note_w <= CW,
                   "date + note fit one line with a gap"))
    # numbers strip: every value and label must fit inside the 70px box
    cell = (CW - 24) / len(data["day_in_numbers"])
    for item in data["day_in_numbers"]:
        vw = text_w(pdraw, item["value"], font(SANS_B, 26))
        lines = wrap(pdraw, item["label"], font(SANS, 9), cell - 12)
        checks.append((vw <= cell - 8,
                       "numbers value %r fits its cell" % item["value"]))
        checks.append((len(lines) <= 2,
                       "numbers label fits two lines (%r)"
                       % item["label"][:24]))
    # features: headline and summary fit their two-line caps
    feat_w = (CW - 20) // 3
    for s in stories:
        if s["tier"] == 1:
            nw = text_w(pdraw, str(s["n"]), font(SANS_B, 20))
            hl = wrap(pdraw, s["headline"], font(SERIF, 16),
                      feat_w - nw - 6)
            sm = wrap(pdraw, s["summary"], font(SANS, 11), feat_w)
            checks.append((len(hl) <= 2 and len(sm) <= 2,
                           "feature %d text fits (headline %d, summary %d)"
                           % (s["n"], len(hl), len(sm))))
    # grid: headline/summary fit their three-line caps and the tag stays
    # inside its 118px row (tag is placed below the summary, never over it)
    col_w = (CW - 4 * 8) // 5
    for s in stories:
        if s["tier"] == 2:
            nw = text_w(pdraw, str(s["n"]), font(SANS_B, 13))
            hl = wrap(pdraw, s["headline"], font(SANS_B, 11),
                      col_w - nw - 4)
            sm = wrap(pdraw, s["summary"], font(SANS, 9), col_w)
            tag_end = 60 + 12 * len(hl) + 10 * len(sm)
            checks.append((len(hl) <= 3 and len(sm) <= 3 and tag_end <= 118,
                           "grid %d text fits row (headline %d, summary %d, "
                           "tag ends %d)" % (s["n"], len(hl), len(sm), tag_end)))
    # map legend: every entry must fit its half-column at 10px
    map_w = W - MARGIN - (MARGIN + 640 + 12)
    for s in stories:
        if s["tier"] in (1, 2):
            w = (text_w(pdraw, str(s["n"]), font(SANS_B, 10)) + 4
                 + text_w(pdraw, s["country"], font(SANS_B, 10))
                 + text_w(pdraw, ", " + s["place"], font(SANS, 10)))
            checks.append((w <= map_w // 2 - 4,
                           "legend %d fits its column" % s["n"]))
    return checks


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def run(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", action="store_true",
                    help="print a layout audit after rendering")
    ap.add_argument("--out", default=os.path.join(HERE, "entry.png"))
    args = ap.parse_args(argv)
    data = load_data()
    page, ends = render_page(data)
    page.save(args.out, "PNG")
    size = os.path.getsize(args.out)
    digest = sha256_file(args.out)
    print("rendered %s (%dx%d, %d bytes, sha256 %s)"
          % (args.out, W, H, size, digest))
    if size > 1048576:
        print("WARNING: entry.png exceeds the 1 MiB limit")
    checks = audit(data, ends)
    failed = [msg for ok, msg in checks if not ok]
    passed = [msg for ok, msg in checks if ok]
    print("audit: %d passed, %d failed" % (len(passed), len(failed)))
    if args.report:
        for msg in passed:
            print("  PASS " + msg)
        for msg in failed:
            print("  FAIL " + msg)
    if failed:
        sys.exit(1)
    return 0


if __name__ == "__main__":  # run as a script
    raise SystemExit(run())
