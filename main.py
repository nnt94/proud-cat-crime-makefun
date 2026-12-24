#!/usr/bin/env python3
"""Still Steaming, Still Innocent.

A wordless picture drawn entirely with the Python standard library:
a proud tuxedo cat sits beside a toppled coral mug while the spilled
coffee is still steaming.  One raised paw is tipped with coffee.
No text appears anywhere in the image.

The scene is rasterised at twice the final size with a tiny scanline
renderer (ellipses, polygons and thick polylines), box-downsampled
for clean edges, and written as a 1024x1024 PNG with zlib.
"""

import math
import os
import struct
import sys
import zlib

SIZE = 1024
SS = 2  # supersampling factor

# Palette -----------------------------------------------------------------
CREAM = (246, 231, 200)
FLOOR = (232, 199, 154)
FLOOR_LINE = (219, 182, 128)
ARCH = (127, 181, 168)
ARCH_IN = (168, 208, 196)
SHADOW = (214, 176, 124)
INK = (38, 38, 48)        # tuxedo charcoal
INK_SOFT = (58, 58, 74)   # stripes / shading on the cat
WHITE = (253, 250, 242)
PINK = (244, 164, 164)
NOSE = (226, 110, 124)
EYE = (183, 215, 122)
CORAL = (228, 87, 46)
CORAL_DARK = (196, 66, 34)
COFFEE = (74, 36, 16)
COFFEE_LITE = (122, 72, 38)
STEAM = (146, 186, 176)   # deep enough to read against the cream wall
GOLD = (240, 184, 64)
BLUSH = (92, 66, 78)


class Canvas:
    """Minimal RGB rasteriser working in 1024-space coordinates."""

    def __init__(self):
        self.w = SIZE * SS
        self.h = SIZE * SS
        self.buf = bytearray(self.w * self.h * 3)

    def fill(self, color):
        self.buf[:] = bytes(color) * (self.w * self.h)

    def _span(self, y, x0, x1, color):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(round(x0 * SS)))
        x1 = min(self.w - 1, int(round(x1 * SS)))
        if x1 < x0:
            return
        start = (y * self.w + x0) * 3
        self.buf[start:start + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    def rect(self, x0, y0, x1, y1, color):
        for y in range(int(y0 * SS), int(y1 * SS)):
            self._span(y, x0, x1, color)

    def ellipse(self, cx, cy, rx, ry, color):
        for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
            dy = (yy / SS - cy) / ry
            if abs(dy) >= 1:
                continue
            dx = rx * math.sqrt(1 - dy * dy)
            self._span(yy, cx - dx, cx + dx, color)

    def poly(self, points, color):
        ys = [p[1] for p in points]
        for yy in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
            y = yy / SS
            nodes = []
            n = len(points)
            for i in range(n):
                x1, y1 = points[i]
                x2, y2 = points[(i + 1) % n]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._span(yy, nodes[i], nodes[i + 1], color)

    def thick_line(self, points, width, color):
        r = width / 2
        for (x1, y1), (x2, y2) in zip(points, points[1:]):
            steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * SS / 3))
            for s in range(steps + 1):
                t = s / steps
                self.ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, r, color)

    def arc(self, cx, cy, rx, ry, a0, a1, width, color):
        pts = []
        steps = 48
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        self.thick_line(pts, width, color)

    def bezier(self, p0, p1, p2, p3, width, color):
        pts = []
        for i in range(41):
            t = i / 40
            mt = 1 - t
            x = mt**3 * p0[0] + 3 * mt * mt * t * p1[0] + 3 * mt * t * t * p2[0] + t**3 * p3[0]
            y = mt**3 * p0[1] + 3 * mt * mt * t * p1[1] + 3 * mt * t * t * p2[1] + t**3 * p3[1]
            pts.append((x, y))
        self.thick_line(pts, width, color)

    def rotated_ellipse(self, cx, cy, rx, ry, deg, color):
        a = math.radians(deg)
        pts = []
        for i in range(64):
            t = 2 * math.pi * i / 64
            x, y = rx * math.cos(t), ry * math.sin(t)
            pts.append((cx + x * math.cos(a) - y * math.sin(a),
                        cy + x * math.sin(a) + y * math.cos(a)))
        self.poly(pts, color)

    def downsample(self):
        """Box-average SSxSS blocks down to SIZE x SIZE RGB bytes."""
        out = bytearray(SIZE * SIZE * 3)
        w = self.w
        for y in range(SIZE):
            for x in range(SIZE):
                r = g = b = 0
                for dy in range(SS):
                    base = ((y * SS + dy) * w + x * SS) * 3
                    for dx in range(SS):
                        i = base + dx * 3
                        r += self.buf[i]
                        g += self.buf[i + 1]
                        b += self.buf[i + 2]
                o = (y * SIZE + x) * 3
                n = SS * SS
                out[o] = r // n
                out[o + 1] = g // n
                out[o + 2] = b // n
        return bytes(out)


def draw():
    c = Canvas()
    c.fill(CREAM)

    # Backdrop arch and floor -------------------------------------------
    c.rect(96, 300, 700, 786, ARCH)
    c.ellipse(398, 300, 302, 252, ARCH)
    c.rect(140, 330, 656, 786, ARCH_IN)
    c.ellipse(398, 330, 258, 218, ARCH_IN)
    c.rect(0, 786, SIZE, SIZE, FLOOR)
    for y in (846, 918, 982):
        c.rect(0, y, SIZE, y + 5, FLOOR_LINE)
    # A few quiet dots in the empty corner.
    for x, y, r in ((858, 150, 13), (930, 232, 9), (812, 268, 8), (952, 118, 7)):
        c.ellipse(x, y, r, r, ARCH)

    # Ground shadow ------------------------------------------------------
    c.ellipse(500, 896, 420, 52, SHADOW)

    # Coffee puddle and the river running from the mug -------------------
    c.ellipse(792, 900, 218, 62, COFFEE)
    c.ellipse(648, 878, 128, 44, COFFEE)
    c.thick_line([(706, 806), (660, 842), (606, 866), (566, 884)], 44, COFFEE)
    c.ellipse(560, 888, 34, 17, COFFEE)
    for x, y, r in ((966, 846, 13), (922, 956, 16), (700, 954, 11),
                    (1002, 912, 9), (596, 936, 9), (852, 812, 8)):
        c.ellipse(x, y, r, r * 0.62, COFFEE)
    # Glossy highlights on the spill: short curved streaks, not sticks.
    c.bezier((700, 890), (770, 876), (846, 876), (902, 890), 12, COFFEE_LITE)
    c.bezier((742, 924), (800, 916), (852, 918), (892, 926), 9, COFFEE_LITE)
    c.bezier((618, 872), (652, 864), (684, 866), (706, 874), 8, COFFEE_LITE)
    # Splash droplets still in the air beside the mug mouth.
    for x, y, r in ((648, 792, 10), (622, 826, 8), (668, 756, 7)):
        c.ellipse(x, y, r, r * 1.25, COFFEE)

    # Steam: the coffee is still hot, so this just happened --------------
    c.bezier((756, 796), (716, 706), (796, 650), (750, 548), 19, STEAM)
    c.bezier((862, 812), (906, 722), (828, 668), (878, 566), 17, STEAM)
    c.bezier((668, 780), (640, 706), (696, 660), (664, 584), 14, STEAM)

    # Cat body ------------------------------------------------------------
    c.ellipse(398, 788, 222, 152, INK)          # haunches
    c.ellipse(398, 612, 172, 238, INK)          # torso, chest out
    c.ellipse(398, 656, 96, 172, WHITE)         # white bib
    c.poly([(330, 500), (466, 500), (398, 612)], WHITE)
    # Two coffee spots on the bib: evidence the cat is ignoring.
    c.ellipse(438, 706, 15, 11, COFFEE)
    c.ellipse(466, 742, 9, 7, COFFEE)

    # Planted front leg (viewer left)
    c.thick_line([(330, 680), (326, 856)], 64, INK)
    c.ellipse(326, 878, 52, 30, WHITE)
    for dx in (-18, 2, 22):
        c.bezier((326 + dx, 860), (324 + dx, 872), (324 + dx, 880),
                 (326 + dx, 888), 6, INK_SOFT)
    # Raised front leg reaching out past the body silhouette, toward the
    # spill, so the coffee-dipped paw reads against the floor.  A pale
    # underlay separates the dark leg from the dark haunch behind it.
    c.bezier((468, 664), (540, 684), (582, 722), (588, 774), 76, ARCH_IN)
    c.bezier((468, 664), (540, 684), (582, 722), (588, 774), 62, INK)
    c.rotated_ellipse(590, 796, 56, 38, 28, WHITE)
    # Coffee-dipped toes: a brown cap on the front edge of the paw,
    # kept clear of the puddle so it reads as evidence on the cat.
    c.rotated_ellipse(620, 816, 27, 18, 28, COFFEE)
    for dx in (-16, 4, 24):
        c.bezier((584 + dx, 772), (590 + dx, 786), (594 + dx, 796),
                 (600 + dx, 806), 6, INK_SOFT)

    # Tail swept across the front of the haunches in a lighter charcoal
    # so it stays visible against the body, white tip tucked at the left.
    c.bezier((548, 878), (500, 940), (330, 962), (228, 928), 62, INK)
    c.bezier((548, 878), (500, 940), (330, 962), (228, 928), 48, INK_SOFT)
    c.bezier((228, 928), (192, 916), (176, 892), (184, 864), 46, INK_SOFT)
    c.rotated_ellipse(190, 872, 34, 27, -32, WHITE)

    # Ears ----------------------------------------------------------------
    c.poly([(238, 262), (258, 96), (372, 196)], INK)
    c.poly([(558, 262), (538, 96), (424, 196)], INK)
    c.poly([(268, 232), (280, 142), (338, 198)], PINK)
    c.poly([(528, 232), (516, 142), (458, 198)], PINK)

    # Head, chin high ------------------------------------------------------
    c.ellipse(398, 348, 192, 166, INK)
    c.ellipse(398, 408, 178, 122, INK)
    # Cheek fluff
    c.poly([(222, 392), (168, 452), (238, 470)], INK)
    c.poly([(574, 392), (628, 452), (558, 470)], INK)
    # Forehead stripes
    for x in (356, 398, 440):
        c.thick_line([(x, 206), (x, 252)], 13, INK_SOFT)
    c.ellipse(252, 462, 30, 17, BLUSH)
    c.ellipse(544, 462, 30, 17, BLUSH)

    # Muzzle, nose and the smirk ------------------------------------------
    c.ellipse(398, 446, 112, 76, WHITE)
    c.ellipse(398, 486, 62, 40, WHITE)
    c.poly([(376, 402), (420, 402), (398, 428)], NOSE)
    c.thick_line([(398, 428), (398, 444)], 7, INK)
    # Asymmetric smirk curling up on one side.
    c.bezier((398, 444), (372, 466), (344, 462), (332, 444), 8, INK)
    c.bezier((398, 444), (430, 470), (466, 462), (478, 432), 9, INK)

    # Half-closed eyes glancing away from the mug -------------------------
    for cx in (308, 488):
        c.ellipse(cx, 338, 56, 34, EYE)
        c.ellipse(cx - 28, 342, 13, 23, INK)       # pupil looks left, away
        c.ellipse(cx - 33, 332, 5, 7, WHITE)
        # Heavy lid covering the top half sells the smugness.
        c.poly([(cx - 60, 338), (cx - 40, 302), (cx + 40, 302),
                (cx + 60, 338), (cx + 30, 326), (cx - 30, 326)], INK)
        c.arc(cx, 340, 58, 34, 185, 355, 10, INK)  # lid line
        c.arc(cx, 300, 52, 26, 200, 340, 9, INK_SOFT)  # raised brow

    # Whiskers -------------------------------------------------------------
    for sx, sign in ((322, -1), (474, 1)):
        for dy, lift in ((-16, -26), (4, 0), (24, 28)):
            c.bezier((sx, 440 + dy),
                     (sx + sign * 80, 436 + dy + lift // 2),
                     (sx + sign * 150, 440 + dy + lift),
                     (sx + sign * 196, 446 + dy + lift), 7, WHITE)

    # Collar and bell -------------------------------------------------------
    c.arc(398, 492, 112, 64, 14, 166, 26, CORAL)
    c.ellipse(398, 566, 27, 27, GOLD)
    c.thick_line([(380, 578), (416, 578)], 7, CORAL_DARK)
    c.ellipse(398, 588, 6, 6, CORAL_DARK)

    # Toppled mug, mouth toward the cat, big in the foreground and
    # resting in its own puddle -------------------------------------------
    # Handle loop above the body.
    c.arc(896, 706, 66, 80, -96, 128, 32, CORAL_DARK)
    c.arc(896, 706, 66, 80, -96, 128, 19, CORAL)
    # Body: a tilted cylinder.
    c.poly([(694, 706), (924, 646), (968, 822), (738, 882)], CORAL)
    c.poly([(694, 706), (752, 692), (796, 868), (738, 882)], CORAL_DARK)
    # Cream polka dots, clipped by eye to the body.
    for x, y in ((832, 718), (892, 700), (860, 782), (918, 764), (806, 812)):
        c.ellipse(x, y, 18, 18, CREAM)
    # Open mouth with coffee still inside.
    c.rotated_ellipse(714, 794, 56, 92, 14, CREAM)
    c.rotated_ellipse(718, 794, 41, 75, 14, COFFEE)
    c.rotated_ellipse(707, 762, 15, 33, 14, COFFEE_LITE)
    # Drip leaving the rim.
    c.poly([(682, 856), (696, 884), (668, 884)], COFFEE)
    c.ellipse(682, 884, 15, 13, COFFEE)

    return c


def write_png(path, rgb):
    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    raw = bytearray()
    stride = SIZE * 3
    for y in range(SIZE):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    if len(sys.argv) > 1:
        out = sys.argv[1]
    elif os.path.isdir("/output"):
        out = "/output/entry.png"
    else:
        out = "entry.png"
    parent = os.path.dirname(out)
    if parent:
        os.makedirs(parent, exist_ok=True)
    size = write_png(out, draw().downsample())
    print(f"wrote {out} ({SIZE}x{SIZE}, {size} bytes)")


if __name__ == "__main__":
    main()
