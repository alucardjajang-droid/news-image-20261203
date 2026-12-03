#!/usr/bin/env python3
"""Sum up 3 December 2026 world news in one image.

Draws a 1024x1024 news poster with pure Python standard library only
(no network, no third-party packages) and writes it to
/output/entry.png (or MAKEFUN_OUTPUT_DIR when set). Running it twice
writes byte-identical output.

The day's stories (all verified against reporting of 3 Dec 2026):
  * KYIV — Russian drones struck Kyiv for a third straight day;
    at least 6 killed and 53 injured in Kyiv and the region, a
    shopping centre in Obolon hit; Germany summoned Russia's
    ambassador after its Kyiv embassy was damaged.
  * STRAIT OF HORMUZ — an oil tanker exploded and caught fire after
    hitting a sea mine while leaving the strait by an unauthorised
    route, Iran's Revolutionary Guard said.
  * NEPAL — 3,915 people missing since August's floods were
    declared legally dead.
  * ISRAEL — PM-elect Gadi Eisenkot is back on track to unseat
    Benjamin Netanyahu after allied lawmakers broke ranks.
  * DENMARK-FRANCE — a nuclear deterrence cooperation pact.
  * CLIMATE — November averaged about 2.05 C above pre-industrial
    levels, a monthly record (Copernicus, preliminary).
"""
import binascii
import math
import os
import struct
import sys
import zlib

W = 1024
H = 1024

# ---------------------------------------------------------------- PNG output

def write_png(path, w, h, rgb):
    """Write RGB bytes (w*h*3) as a PNG file, deterministically."""
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(ctype, data):
        c = ctype + data
        return struct.pack(">I", len(data)) + c + struct.pack(
            ">I", binascii.crc32(c) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    data = b"\x89PNG\r\n\x1a\n"
    data += chunk(b"IHDR", ihdr)
    data += chunk(b"IDAT", comp)
    data += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(data)


# ---------------------------------------------------------------- canvas

class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = c

    def rect(self, x0, y0, x1, y1, c):
        x0 = max(0, int(x0))
        y0 = max(0, int(y0))
        x1 = min(self.w, int(x1))
        y1 = min(self.h, int(y1))
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(c) * (x1 - x0)
        for y in range(y0, y1):
            i = (y * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def circle(self, cx, cy, r, c):
        r = int(r)
        if r <= 0:
            return
        for y in range(cy - r, cy + r + 1):
            dy = y - cy
            dx = int(math.sqrt(max(0, r * r - dy * dy)))
            x0 = max(0, cx - dx)
            x1 = min(self.w - 1, cx + dx)
            if 0 <= y < self.h and x1 >= x0:
                row = bytes(c) * (x1 - x0 + 1)
                i = (y * self.w + x0) * 3
                self.px[i:i + len(row)] = row

    def line(self, x1, y1, x2, y2, c, width=1):
        """Thick line by stamping circles along the segment."""
        x1 = float(x1)
        y1 = float(y1)
        x2 = float(x2)
        y2 = float(y2)
        dist = math.hypot(x2 - x1, y2 - y1)
        steps = max(1, int(dist * 2) + 1)
        r = max(1.0, width / 2.0)
        for i in range(steps + 1):
            t = i / steps
            x = int(round(x1 + (x2 - x1) * t))
            y = int(round(y1 + (y2 - y1) * t))
            self.circle(x, y, r, c)

    def poly(self, pts, c):
        """Fill a polygon (list of (x, y)) with a scanline fill."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        y0 = max(0, int(math.floor(min(ys))))
        y1 = min(self.h - 1, int(math.ceil(max(ys))))
        n = len(pts)
        for y in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                x1, yy1 = pts[i]
                x2, yy2 = pts[(i + 1) % n]
                if yy1 == yy2:
                    continue
                if (yy1 <= y < yy2) or (yy2 <= y < yy1):
                    t = (y - yy1) / (yy2 - yy1)
                    xs.append(x1 + t * (x2 - x1))
            if len(xs) < 2:
                continue
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                xa = max(0, int(math.ceil(xs[k])))
                xb = min(self.w - 1, int(math.floor(xs[k + 1])))
                if xb >= xa:
                    row = bytes(c) * (xb - xa + 1)
                    i = (y * self.w + xa) * 3
                    self.px[i:i + len(row)] = row

# ---------------------------------------------------------------- stroke font
# Clean sans-serif capitals drawn as polylines on a 12 x 16 grid
# (x 0..12, y 0..16, y = 0 at the top, 16 at the baseline).
# One advance unit = 14 grid units; space = 6.

GLYPHS = {
    "A": [[(1, 16), (6, 0), (11, 16)], [(3.5, 11), (8.5, 11)]],
    "B": [[(1, 0), (1, 16)], [(1, 0), (8, 0), (10.5, 2.5), (10.5, 6), (8, 8), (1, 8)],
          [(1, 8), (8, 8), (10.5, 10.5), (10.5, 13.5), (8, 16), (1, 16)]],
    "C": [[(10.5, 3.5), (8, 0), (3, 0), (1, 3), (1, 13), (3, 16), (8, 16), (10.5, 12.5)]],
    "D": [[(1, 0), (1, 16)], [(1, 0), (8, 0), (11, 3.5), (11, 12.5), (8, 16), (1, 16)]],
    "E": [[(10, 0), (1, 0), (1, 16), (10, 16)], [(1, 8), (7.5, 8)]],
    "F": [[(10, 0), (1, 0), (1, 16)], [(1, 8), (7.5, 8)]],
    "G": [[(10.5, 3.5), (8, 0), (3, 0), (1, 3), (1, 13), (3, 16), (8, 16),
           (10.5, 12.5), (10.5, 9), (6, 9)]],
    "H": [[(1, 0), (1, 16)], [(11, 0), (11, 16)], [(1, 8), (11, 8)]],
    "I": [[(1, 0), (11, 0)], [(6, 0), (6, 16)], [(1, 16), (11, 16)]],
    "J": [[(2, 0), (10, 0)], [(6, 0), (6, 13), (3.5, 16), (1, 13.5)]],
    "K": [[(1, 0), (1, 16)], [(10, 0), (1, 8), (10, 16)]],
    "L": [[(1, 0), (1, 16), (10, 16)]],
    "M": [[(1, 16), (1, 0), (6, 11), (11, 0), (11, 16)]],
    "N": [[(1, 16), (1, 0), (11, 16), (11, 0)]],
    "O": [[(4, 0), (8, 0), (11, 3), (11, 13), (8, 16), (4, 16), (1, 13), (1, 3), (4, 0)]],
    "P": [[(1, 16), (1, 0), (8, 0), (11, 3), (11, 6), (8, 8), (1, 8)]],
    "Q": [[(4, 0), (8, 0), (11, 3), (11, 13), (8, 16), (4, 16), (1, 13), (1, 3), (4, 0)],
          [(8, 11), (12, 17)]],
    "R": [[(1, 16), (1, 0), (8, 0), (11, 3), (11, 6), (8, 8), (1, 8)], [(7, 8), (11, 16)]],
    "S": [[(10, 3.5), (8, 0), (3, 0), (1, 3), (1, 6), (3, 8), (8, 8),
           (10, 10), (10, 13), (8, 16), (3, 16), (1, 13)]],
    "T": [[(1, 0), (11, 0)], [(6, 0), (6, 16)]],
    "U": [[(1, 0), (1, 13), (3, 16), (8, 16), (10, 13), (10, 0)]],
    "V": [[(1, 0), (6, 16), (11, 0)]],
    "W": [[(1, 0), (3, 16), (6, 9), (9, 16), (11, 0)]],
    "X": [[(1, 0), (11, 16)], [(11, 0), (1, 16)]],
    "Y": [[(1, 0), (6, 8), (11, 0)], [(6, 8), (6, 16)]],
    "Z": [[(1, 0), (11, 0), (1, 16), (11, 16)]],
    "0": [[(4, 0), (8, 0), (11, 3), (11, 13), (8, 16), (4, 16), (1, 13), (1, 3), (4, 0)]],
    "1": [[(4, 2.5), (6, 0), (6, 16)], [(3, 16), (9, 16)]],
    "2": [[(2, 3.5), (3, 0), (8, 0), (10, 3), (10, 6.5), (2, 16), (10, 16)]],
    "3": [[(2, 2.5), (4, 0), (8, 0), (10, 3), (10, 6), (8, 8)],
          [(8, 8), (10, 10), (10, 13), (8, 16), (4, 16), (2, 13.5)]],
    "4": [[(8, 0), (8, 16)], [(1, 11), (9, 11)], [(8, 0), (1, 11)]],
    "5": [[(10, 0), (1, 0), (1, 8), (8, 8), (10, 10), (10, 13), (8, 16), (3, 16), (1, 13.5)]],
    "6": [[(10, 2.5), (8, 0), (3, 0), (1, 3), (1, 13), (3, 16), (8, 16),
           (10, 13), (10, 10), (8, 8), (3, 8), (1, 10.5)]],
    "7": [[(1, 0), (11, 0), (5, 16)]],
    "8": [[(4, 0), (8, 0), (10, 2.5), (10, 6), (8, 8), (4, 8), (2, 6), (2, 2.5), (4, 0)],
          [(4, 8), (8, 8), (10, 10.5), (10, 13.5), (8, 16), (4, 16),
           (2, 13.5), (2, 10.5), (4, 8)]],
    "9": [[(4, 0), (8, 0), (10, 2.5), (10, 6), (8, 8), (4, 8), (2, 6), (2, 2.5), (4, 0)],
          [(10, 8), (10, 13), (8, 16), (3, 16), (1, 13.5)]],
    ".": [[(5, 14.5), (6.5, 14.5)]],
    ",": [[(6, 14), (5, 17.5)]],
    ":": [[(5, 5), (6.5, 5)], [(5, 12), (6.5, 12)]],
    ";": [[(5, 5), (6.5, 5)], [(6, 11), (5, 14.5)]],
    "'": [[(6, 0), (5, 4)]],
    '"': [[(3.5, 0), (3, 4)], [(8.5, 0), (8, 4)]],
    "(": [[(8, 0), (4, 3), (4, 13), (8, 16)]],
    ")": [[(4, 0), (8, 3), (8, 13), (4, 16)]],
    "-": [[(2, 8), (10, 8)]],
    "/": [[(9, 0), (3, 16)]],
    "%": [[(9, 0), (3, 16)], [(3, 2.5), (5, 2.5), (5, 5), (3, 5), (3, 2.5)],
          [(7, 11), (9, 11), (9, 13.5), (7, 13.5), (7, 11)]],
    "+": [[(6, 3), (6, 13)], [(2, 8), (10, 8)]],
    "=": [[(2, 6), (10, 6)], [(2, 11), (10, 11)]],
    "?": [[(2.5, 3), (4, 0), (8, 0), (10, 3), (10, 6), (8, 8), (6, 8), (6, 11)],
          [(5.5, 14.5), (6.5, 14.5)]],
    "!": [[(6, 0), (6, 11)], [(5.5, 14.5), (6.5, 14.5)]],
    "°": [[(4, 1), (7, 1), (8.5, 3), (8.5, 6), (7, 8), (4, 8), (2.5, 6), (2.5, 3), (4, 1)]],
    "·": [[(5.5, 7), (6.5, 7)]],
    "—": [[(0.5, 8), (11.5, 8)]],
}

ADV = 14.0   # advance per glyph, in grid units
SPACE_ADV = 6.0


def text_width(s, scale):
    w = 0.0
    for ch in s:
        if ch == " ":
            w += SPACE_ADV
        elif ch in GLYPHS:
            w += ADV
        else:
            w += ADV
    return w * scale


def draw_text(cv, s, x, y, scale, color, weight=None):
    """Draw text with top-left of the cap box at (x, y). Returns width."""
    if weight is None:
        weight = max(2.0, scale * 2.0)
    cx = float(x)
    for ch in s:
        if ch == " ":
            cx += SPACE_ADV * scale
            continue
        glyph = GLYPHS.get(ch)
        if glyph is None:
            cx += ADV * scale
            continue
        for stroke in glyph:
            pts = [(cx + px * scale, y + py * scale) for (px, py) in stroke]
            for i in range(len(pts) - 1):
                cv.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                        color, weight)
        cx += ADV * scale
    return cx - x


def draw_centered(cv, s, cx, y, scale, color, weight=None):
    w = text_width(s, scale)
    draw_text(cv, s, cx - w / 2.0, y, scale, color, weight)
    return w


def wrap_lines(s, scale, max_w):
    """Greedy word wrap; returns a list of lines fitting max_w."""
    words = s.split(" ")
    lines = []
    cur = ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if text_width(trial, scale) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_para(cv, s, x, y, scale, color, max_w, leading, weight=None):
    lines = wrap_lines(s, scale, max_w)
    for ln in lines:
        draw_text(cv, ln, x, y, scale, color, weight)
        y += leading
    return y

# ---------------------------------------------------------------- scenes

def starburst(cv, cx, cy, r_out, r_in, n, c):
    pts = []
    for i in range(n * 2):
        ang = math.pi * i / n - math.pi / 2
        r = r_out if i % 2 == 0 else r_in
        pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    cv.poly(pts, c)


def draw_kyiv(cv, x, y, w, h):
    """Night skyline under drone attack: buildings, drones, explosions."""
    sky = (30, 42, 69)
    cv.rect(x, y, x + w, y + h, sky)
    # distant skyline
    for bx, bw, bh in [(0, 70, 60), (80, 50, 90), (140, 90, 55), (240, 60, 100),
                       (310, 80, 70), (400, 60, 110), (470, 26, 60)]:
        cv.rect(x + bx, y + h - bh - 46, x + bx + bw, y + h - 46, (22, 32, 54))
    # foreground buildings with lit windows
    for bx, bw, bh in [(20, 90, 120), (130, 70, 150), (220, 100, 110),
                       (340, 80, 140), (440, 56, 100)]:
        cv.rect(x + bx, y + h - bh, x + bx + bw, y + h, (13, 20, 36))
        for wy in range(y + h - bh + 12, y + h - 10, 18):
            for wx in range(x + bx + 10, x + bx + bw - 8, 20):
                if (wx * 7 + wy * 13) % 5 < 2:
                    cv.rect(wx, wy, wx + 6, wy + 8, (245, 197, 66))
    # explosion bursts
    starburst(cv, x + 150, y + 78, 46, 18, 8, (255, 140, 40))
    starburst(cv, x + 150, y + 78, 26, 10, 8, (255, 210, 90))
    cv.circle(x + 150, y + 78, 12, (255, 240, 180))
    starburst(cv, x + 400, y + 52, 30, 12, 8, (255, 140, 40))
    starburst(cv, x + 400, y + 52, 16, 7, 8, (255, 210, 90))
    # smoke
    cv.circle(x + 130, y + 40, 16, (90, 96, 110))
    cv.circle(x + 168, y + 34, 20, (90, 96, 110))
    cv.circle(x + 386, y + 26, 12, (90, 96, 110))
    # drones: small dark crosses with a red light
    for dx, dy in [(300, 90), (90, 130), (460, 150)]:
        cv.line(x + dx - 10, y + dy, x + dx + 10, y + dy, (10, 14, 24), 4)
        cv.line(x + dx, y + dy - 8, x + dx, y + dy + 8, (10, 14, 24), 4)
        cv.circle(x + dx, y + dy, 3, (255, 60, 60))
    # ground glow
    cv.rect(x, y + h - 6, x + w, y + h, (255, 140, 40))


def draw_tanker(cv, x, y, w, h):
    """Oil tanker on fire after hitting a mine in the strait."""
    cv.rect(x, y, x + w, y + h, (191, 217, 232))
    cv.rect(x, y + int(h * 0.62), x + w, y + h, (27, 79, 114))
    # waves
    for wy in [0.66, 0.74, 0.82, 0.92]:
        yy = y + int(h * wy)
        for wx in range(0, w, 26):
            cv.line(x + wx, yy, x + wx + 14, yy - 4, (255, 255, 255), 3)
    # mine: spiky circle
    mx, my = x + w - 52, y + int(h * 0.72)
    cv.circle(mx, my, 12, (30, 30, 30))
    for ang in range(0, 360, 45):
        a = math.radians(ang)
        cv.line(mx + 10 * math.cos(a), my + 10 * math.sin(a),
                mx + 20 * math.cos(a), my + 20 * math.sin(a), (30, 30, 30), 3)
    # tanker hull
    hx0, hx1 = x + 30, x + w - 90
    hy = y + int(h * 0.58)
    cv.poly([(hx0, hy), (hx1, hy), (hx1 - 14, hy + 26), (hx0 + 16, hy + 26)],
            (26, 26, 26))
    cv.rect(hx0, hy + 18, hx1 - 8, hy + 26, (176, 58, 32))
    # superstructure
    cv.rect(hx1 - 66, hy - 34, hx1 - 14, hy, (240, 240, 240))
    cv.rect(hx1 - 60, hy - 46, hx1 - 26, hy - 34, (240, 240, 240))
    # fire + smoke at midship
    fx, fy = x + int(w * 0.45), hy - 6
    starburst(cv, fx, fy, 26, 10, 8, (255, 140, 40))
    starburst(cv, fx, fy, 14, 6, 8, (255, 210, 90))
    cv.circle(fx - 8, fy - 22, 10, (70, 70, 70))
    cv.circle(fx + 4, fy - 34, 13, (70, 70, 70))
    cv.circle(fx + 16, fy - 48, 10, (90, 90, 90))


def draw_nepal(cv, x, y, w, h):
    """Himalayan peaks in rain above flood water."""
    cv.rect(x, y, x + w, y + h, (214, 230, 238))
    # mountains
    cv.poly([(x, y + h), (x + 90, y + 30), (x + 180, y + h)], (90, 110, 130))
    cv.poly([(x + 70, y + 52), (x + 90, y + 30), (x + 110, y + 52)], (255, 255, 255))
    cv.poly([(x + 120, y + h), (x + 230, y + 12), (x + w, y + h)], (70, 90, 112))
    cv.poly([(x + 208, y + 40), (x + 230, y + 12), (x + 252, y + 40)], (255, 255, 255))
    # rain
    for i in range(14):
        rx = x + 12 + i * 22
        ry = y + 8 + (i % 4) * 14
        cv.line(rx, ry, rx - 6, ry + 16, (70, 120, 170), 2)
    # flood water
    fy = y + int(h * 0.74)
    cv.rect(x, fy, x + w, y + h, (46, 110, 160))
    for wy in [0.80, 0.88, 0.96]:
        yy = y + int(h * wy)
        for wx in range(6, w, 30):
            cv.line(x + wx, yy, x + wx + 16, yy - 3, (190, 220, 240), 3)
    # half-submerged house
    hx0, hy0 = x + 40, fy - 26
    cv.rect(hx0, hy0, hx0 + 56, fy + 8, (150, 100, 60))
    cv.poly([(hx0 - 6, hy0), (hx0 + 28, hy0 - 22), (hx0 + 62, hy0)], (120, 60, 30))
    cv.rect(hx0 + 22, hy0 + 12, hx0 + 34, fy + 8, (60, 40, 20))


def draw_israel(cv, x, y, w, h):
    """Parliament building with a ballot box."""
    cv.rect(x, y, x + w, y + h, (232, 238, 244))
    # building
    bx0, bx1 = x + 24, x + 150
    by = y + h - 18
    cv.rect(bx0, by - 66, bx1, by, (250, 250, 250))
    cv.poly([(bx0 - 8, by - 66), ((bx0 + bx1) // 2, by - 92), (bx1 + 8, by - 66)],
            (26, 82, 150))
    for cx in range(bx0 + 14, bx1 - 8, 20):
        cv.rect(cx, by - 58, cx + 8, by, (26, 82, 150))
    # dome
    cv.circle((bx0 + bx1) // 2, by - 92, 14, (26, 82, 150))
    # ballot box
    qx0, qy0 = x + 176, y + h - 62
    cv.rect(qx0, qy0, qx0 + 64, qy0 + 44, (26, 82, 150))
    cv.rect(qx0 + 8, qy0 - 22, qx0 + 56, qy0, (255, 255, 255))
    cv.line(qx0 + 14, qy0 - 11, qx0 + 50, qy0 - 11, (26, 82, 150), 4)
    # small white check on the ballot box front
    cv.line(qx0 + 14, qy0 + 22, qx0 + 26, qy0 + 34, (255, 255, 255), 5)
    cv.line(qx0 + 26, qy0 + 34, qx0 + 48, qy0 + 10, (255, 255, 255), 5)

# ---------------------------------------------------------------- layout

PAPER = (246, 241, 231)
NAVY = (22, 35, 63)
NAVY2 = (30, 42, 69)
RED = (200, 16, 46)
GOLD = (217, 164, 65)
INK = (30, 30, 30)
GREY = (90, 90, 90)
WHITE = (255, 255, 255)
BODY_LT = (201, 210, 224)


def compose():
    cv = Canvas(W, H, PAPER)

    # ---- header band
    cv.rect(0, 0, W, 104, NAVY)
    draw_centered(cv, "WORLD NEWS", W / 2, 10, 1.5, RED, 3.0)
    draw_centered(cv, "THURSDAY 3 DECEMBER 2026", W / 2, 44, 2.6, WHITE, 5.0)
    cv.rect(0, 100, W, 104, GOLD)

    # ---- lead story: Kyiv
    cv.rect(24, 120, 1000, 448, NAVY2)
    draw_kyiv(cv, 24, 120, 496, 328)
    draw_text(cv, "UKRAINE — WAR IN EUROPE", 544, 140, 1.3, (255, 107, 94), 2.4)
    y = 168
    for ln in wrap_lines("RUSSIAN DRONES HIT KYIV FOR A THIRD DAY", 2.2, 432):
        draw_text(cv, ln, 544, y, 2.2, WHITE, 4.0)
        y += 42
    y = 302
    y = draw_para(cv, "6 KILLED, 53 INJURED. GERMANY SUMMONS RUSSIA'S "
                   "ENVOY AFTER ITS EMBASSY IS DAMAGED.",
                  544, y, 1.35, BODY_LT, 432, 26, 2.2)

    # ---- second row: Hormuz + Nepal
    for px, strip, kicker, headline, draw_fn in [
            (24, (176, 58, 32), "MIDDLE EAST — IRAN",
             "TANKER HITS MINE IN THE STRAIT OF HORMUZ", draw_tanker),
            (526, (31, 97, 141), "ASIA — NEPAL",
             "NEPAL DECLARES 3,915 FLOOD MISSING DEAD", draw_nepal)]:
        cv.rect(px, 464, px + 474, 740, WHITE)
        cv.rect(px, 464, px + 474, 472, strip)
        cv.rect(px, 464, px + 474, 465, strip)
        draw_text(cv, kicker, px + 16, 482, 1.25, strip, 2.2)
        draw_fn(cv, px + 16, 510, 442, 96)
        y = 618
        for ln in wrap_lines(headline, 1.8, 442):
            draw_text(cv, ln, px + 16, y, 1.8, INK, 3.2)
            y += 33

    # ---- Israel strip
    cv.rect(24, 756, 1000, 884, WHITE)
    cv.rect(24, 756, 1000, 764, (26, 82, 150))
    draw_israel(cv, 40, 772, 260, 104)
    draw_text(cv, "ISRAEL — POLITICS", 320, 768, 1.3, (26, 82, 150), 2.4)
    y = 796
    for ln in wrap_lines("EISENKOT CLOSER TO OUSTING NETANYAHU", 2.0, 656):
        draw_text(cv, ln, 320, y, 2.0, INK, 3.6)
        y += 38

    # ---- footer briefs
    cv.rect(0, 900, W, 1000, NAVY)
    cv.rect(24, 922, 34, 932, RED)
    y = 918
    for ln in wrap_lines("DENMARK + FRANCE SIGN NUCLEAR DETERRENCE PACT",
                         1.2, 440):
        draw_text(cv, ln, 44, y, 1.2, WHITE, 2.0)
        y += 23
    cv.rect(508, 922, 518, 932, RED)
    y = 918
    for ln in wrap_lines("NOVEMBER: 2.05°C ABOVE PRE-INDUSTRIAL — A RECORD",
                         1.2, 440):
        draw_text(cv, ln, 528, y, 1.2, WHITE, 2.0)
        y += 23

    return cv


def resolve_out_dir():
    d = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    try:
        os.makedirs(d, exist_ok=True)
        probe = os.path.join(d, ".wtest")
        with open(probe, "w") as f:
            f.write("x")
        os.remove(probe)
        return d
    except OSError:
        here = os.path.dirname(os.path.abspath(__file__))
        os.makedirs(here, exist_ok=True)
        return here


def main():
    cv = compose()
    out_dir = resolve_out_dir()
    out = os.path.join(out_dir, "entry.png")
    write_png(out, W, H, bytes(cv.px))
    print("wrote %s (%d bytes)" % (out, os.path.getsize(out)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
