#!/usr/bin/env python3
"""One Image: The Cat Is Innocent -- make.fun entry.

Draws a single 1024x1024 PNG with Python's standard library only
(zlib + struct for the PNG encoder, no Pillow, no network, no
randomness). Every run writes byte-identical output.

The gag: a cat sits perfectly prim and composed, wide blameless eyes,
beside a tipped-over plant pot. A trail of soil pawprints runs from
the spilled soil straight to the cat's paws -- and one soil smudge
sits on its whisker.
"""

import os
import struct
import zlib

W = 1024
H = 1024
OUT = "/output/entry.png"

# --- palette (flat, bold, high contrast) -------------------------------
CREAM = (247, 232, 200)   # wall
FLOOR = (222, 164, 96)    # wooden floor
FLOOR_DARK = (203, 143, 74)
SKIRT = (255, 250, 235)   # baseboard
INK = (58, 34, 20)        # dark outline brown
CAT = (255, 246, 229)     # white-cream cat
GINGER = (232, 134, 46)   # ginger patches
GINGER_DARK = (205, 108, 32)
PINK = (244, 164, 164)    # inner ear / nose
EYE_WHITE = (255, 255, 255)
PUPIL = (30, 22, 16)
TERRA = (198, 96, 52)     # terracotta pot
TERRA_DARK = (163, 70, 34)
SOIL = (74, 48, 28)       # spilled soil
SOIL_LIGHT = (96, 64, 38)
LEAF = (74, 140, 74)      # plant leaves
LEAF_DARK = (52, 110, 58)
SUN = (255, 214, 120)


class Canvas:
    """Row-based RGB canvas; shapes are filled with horizontal spans."""

    def __init__(self, w, h, color):
        r, g, b = color
        self.w = w
        self.h = h
        self.rows = [bytearray([r, g, b] * w) for _ in range(h)]

    def span(self, y, x0, x1, color):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(x0))
        x1 = min(self.w - 1, int(x1))
        if x1 < x0:
            return
        r, g, b = color
        row = self.rows[y]
        for x in range(x0, x1 + 1):
            i = x * 3
            row[i] = r
            row[i + 1] = g
            row[i + 2] = b

    def rect(self, x0, y0, x1, y1, color):
        for y in range(max(0, y0), min(self.h, y1 + 1)):
            self.span(y, x0, x1, color)

    def circle(self, cx, cy, r, color):
        cx = int(cx)
        cy = int(cy)
        r = int(r)
        for dy in range(-r, r + 1):
            dx = int((r * r - dy * dy) ** 0.5)
            self.span(cy + dy, cx - dx, cx + dx, color)

    def ellipse(self, cx, cy, rx, ry, color):
        cx = int(cx)
        cy = int(cy)
        rx = float(rx)
        ry = float(ry)
        for dy in range(-int(ry), int(ry) + 1):
            t = 1.0 - (dy * dy) / float(ry * ry)
            if t < 0:
                continue
            dx = int(rx * (t ** 0.5))
            self.span(cy + dy, cx - dx, cx + dx, color)

    def polygon(self, points, color):
        """Scanline fill of a simple polygon given as [(x, y), ...]."""
        if len(points) < 3:
            return
        ys = [p[1] for p in points]
        y0, y1 = int(min(ys)), int(max(ys))
        n = len(points)
        for y in range(max(0, y0), min(self.h, y1 + 1)):
            xs = []
            for i in range(n):
                x1, yy1 = points[i]
                x2, yy2 = points[(i + 1) % n]
                if (yy1 <= y < yy2) or (yy2 <= y < yy1):
                    t = (y - yy1) / float(yy2 - yy1)
                    xs.append(x1 + t * (x2 - x1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(y, xs[i], xs[i + 1], color)

    def thick_line(self, x0, y0, x1, y1, width, color):
        steps = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        r = width / 2.0
        for i in range(steps + 1):
            t = i / float(steps)
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, color)

    def ring(self, cx, cy, r, width, color):
        """Outline circle: draw filled circle then punch the middle out
        by re-drawing is not possible, so draw a thick arc of spans."""
        for dy in range(-int(r), int(r) + 1):
            outer = int((r * r - dy * dy) ** 0.5)
            inner2 = (r - width) * (r - width) - dy * dy
            inner = int(inner2 ** 0.5) if inner2 > 0 else 0
            self.span(cy + dy, cx - outer, cx - inner, color)
            self.span(cy + dy, cx + inner, cx + outer, color)


def write_png(path, canvas):
    raw = bytearray()
    for row in canvas.rows:
        raw.append(0)  # filter: none
        raw += row
    data = zlib.compress(bytes(raw), 9)

    def chunk(typ, payload):
        c = struct.pack(">I", len(payload)) + typ + payload
        return c + struct.pack(">I", zlib.crc32(typ + payload) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", data)
    png += chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def draw_pot_and_soil(cv):
    """Tipped terracotta pot on its side (left), soil spilling out,
    plant flopped over -- the unmistakable evidence."""
    # Pot body: lying on its side, opening facing right.
    # Outline first (slightly larger polygon), then the pot itself.
    body = [(120, 700), (330, 668), (352, 742), (330, 820), (120, 792)]
    rim = [(330, 668), (392, 656), (404, 830), (330, 820)]
    cv.polygon([(p[0] - 10, p[1]) for p in body], INK)
    cv.polygon(body, TERRA)
    cv.polygon(rim, TERRA_DARK)
    cv.polygon([(330, 668), (392, 656), (404, 830), (330, 820)], TERRA)
    # Pot rim band.
    cv.polygon([(336, 676), (388, 666), (396, 818), (338, 810)], TERRA_DARK)
    # Dark opening of the pot.
    cv.ellipse(372, 742, 26, 78, INK)
    cv.ellipse(372, 742, 16, 60, SOIL)
    # Spilled soil mound pouring out of the opening to the right.
    cv.ellipse(430, 800, 90, 42, SOIL)
    cv.ellipse(470, 830, 70, 30, SOIL)
    cv.ellipse(410, 780, 50, 26, SOIL_LIGHT)
    cv.ellipse(455, 815, 46, 20, SOIL_LIGHT)
    # Soil clumps.
    for (x, y, r) in [(520, 856, 12), (548, 838, 9), (500, 872, 8),
                      (392, 856, 10), (340, 850, 8)]:
        cv.circle(x, y, r, SOIL)
    # Flopped plant: leaves splayed out of the pot opening, drooping.
    cv.polygon([(380, 700), (300, 560), (330, 560), (392, 690)], LEAF_DARK)
    cv.polygon([(386, 720), (430, 580), (458, 590), (402, 730)], LEAF)
    cv.polygon([(378, 760), (300, 660), (318, 690), (372, 790)], LEAF)
    cv.polygon([(390, 780), (470, 700), (486, 726), (404, 800)], LEAF_DARK)
    cv.polygon([(382, 740), (330, 620), (360, 620), (396, 730)], LEAF)
    # A couple of leaves lying flat on the floor.
    cv.ellipse(540, 880, 46, 14, LEAF)
    cv.ellipse(560, 896, 34, 10, LEAF_DARK)


def draw_pawprint(cv, x, y, s, color, angle=0):
    """One pawprint: main pad ellipse + three toe dots, rotated a touch."""
    import math
    ca, sa = math.cos(angle), math.sin(angle)

    def rot(dx, dy):
        return (x + dx * ca - dy * sa, y + dx * sa + dy * ca)

    px, py = rot(0, 0)
    cv.ellipse(px, py, 11 * s, 8 * s, color)
    for (dx, dy) in [(-11, -12), (0, -15), (11, -12)]:
        tx, ty = rot(dx * s, dy * s)
        cv.circle(tx, ty, 4.5 * s, color)


def draw_trail(cv):
    """Soil pawprints leading from the spill straight to the cat."""
    prints = [
        (540, 872, 1.0, 0.5), (585, 888, 0.95, 0.3), (625, 868, 1.0, 0.6),
        (665, 884, 0.95, 0.35), (700, 862, 1.0, 0.55), (735, 878, 0.9, 0.3),
    ]
    for (x, y, s, a) in prints:
        draw_pawprint(cv, x, y, s, SOIL, a)


def draw_background(cv):
    # Warm cream wall, wooden floor, white baseboard.
    cv.rect(0, 0, W - 1, 639, CREAM)
    cv.rect(0, 640, W - 1, H - 1, FLOOR)
    cv.rect(0, 640, W - 1, 668, SKIRT)
    # Floor boards.
    for y in (760, 852, 944):
        cv.rect(0, y, W - 1, y + 5, FLOOR_DARK)
    # Soft sun glow, top left, for warm light.
    cv.circle(150, 150, 90, SUN)
    cv.circle(150, 150, 62, (255, 226, 150))


def draw_cat(cv):
    """The cat: sitting perfectly prim, calm, wide blameless eyes,
    tail curled neatly around its front paws. Nothing to see here."""
    # Tail curled around the base (drawn first, behind the body):
    # a thick curve hugging the floor from the body's left side round
    # to the front paws.
    for i in range(41):
        t = i / 40.0
        x = 640 + 200 * t
        y = 900 - 46 * (1 - t) ** 2 - 10 * t
        cv.circle(x, y, 26, INK)
    for i in range(41):
        t = i / 40.0
        x = 640 + 200 * t
        y = 900 - 46 * (1 - t) ** 2 - 10 * t
        cv.circle(x, y, 18, GINGER)
    # Tail tip, ginger, resting by the front paws.
    cv.circle(852, 892, 22, GINGER_DARK)
    cv.circle(852, 892, 15, GINGER)

    # Body: upright sitting loaf, outline then cream fill.
    cv.ellipse(790, 700, 150, 200, INK)
    cv.ellipse(790, 700, 140, 190, CAT)
    # Ginger patch on the body's left side.
    cv.ellipse(690, 760, 52, 90, GINGER)
    cv.ellipse(690, 760, 40, 70, GINGER)
    # Chest: lighter front.
    cv.ellipse(800, 740, 92, 140, (255, 252, 244))
    # Front paws, neatly together at the base.
    cv.ellipse(748, 878, 34, 26, INK)
    cv.ellipse(748, 878, 27, 19, CAT)
    cv.ellipse(828, 878, 34, 26, INK)
    cv.ellipse(828, 878, 27, 19, CAT)
    # Toe lines.
    cv.thick_line(748, 862, 748, 892, 4, INK)
    cv.thick_line(828, 862, 828, 892, 4, INK)

    # Ears (behind the head circle).
    cv.polygon([(700, 380), (672, 268), (762, 330)], INK)
    cv.polygon([(700, 380), (682, 288), (748, 334)], GINGER)
    cv.polygon([(700, 380), (692, 306), (732, 342)], PINK)
    cv.polygon([(880, 380), (908, 268), (818, 330)], INK)
    cv.polygon([(880, 380), (898, 288), (832, 334)], GINGER)
    cv.polygon([(880, 380), (888, 306), (848, 342)], PINK)

    # Head.
    cv.circle(790, 420, 122, INK)
    cv.circle(790, 420, 112, CAT)
    # Ginger patch over the right ear and eye.
    cv.circle(872, 356, 52, GINGER)
    cv.circle(862, 330, 30, GINGER)
    # Forehead stripes.
    cv.thick_line(760, 318, 752, 356, 10, GINGER)
    cv.thick_line(790, 312, 790, 352, 10, GINGER)
    cv.thick_line(820, 318, 828, 356, 10, GINGER)

    # Wide blameless eyes: big white, small pupils looking straight up
    # at the viewer, plus a tiny highlight -- pure innocence.
    cv.circle(742, 408, 36, INK)
    cv.circle(742, 408, 31, EYE_WHITE)
    cv.circle(742, 410, 13, PUPIL)
    cv.circle(737, 404, 5, EYE_WHITE)
    cv.circle(838, 408, 36, INK)
    cv.circle(838, 408, 31, EYE_WHITE)
    cv.circle(838, 410, 13, PUPIL)
    cv.circle(833, 404, 5, EYE_WHITE)
    # Raised innocent eyebrows.
    cv.thick_line(706, 362, 742, 352, 6, INK)
    cv.thick_line(874, 362, 838, 352, 6, INK)

    # Pink nose and small mouth.
    cv.polygon([(790, 452), (772, 468), (808, 468)], PINK)
    cv.thick_line(790, 468, 790, 486, 5, INK)
    cv.thick_line(790, 486, 770, 496, 5, INK)
    cv.thick_line(790, 486, 810, 496, 5, INK)

    # Whiskers.
    for (x0, y0, x1, y1) in [
        (700, 470, 620, 452), (700, 486, 622, 486), (702, 500, 628, 518),
        (880, 470, 960, 452), (880, 486, 958, 486), (878, 500, 952, 518),
    ]:
        cv.thick_line(x0, y0, x1, y1, 3, INK)

    # THE CLUE on the cat itself: one soil smudge on its left whisker
    # cheek, plus two tiny soil specks -- the alibi falls apart.
    cv.circle(706, 512, 12, SOIL)
    cv.circle(700, 506, 7, SOIL_LIGHT)
    cv.circle(724, 524, 5, SOIL)
    cv.circle(690, 528, 4, SOIL)


def main():
    cv = Canvas(W, H, CREAM)
    draw_background(cv)
    draw_pot_and_soil(cv)
    draw_trail(cv)
    draw_cat(cv)
    n = write_png(OUT, cv)
    print(f"wrote {OUT} ({n} bytes)")


if __name__ == "__main__":
    main()
