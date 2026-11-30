#!/usr/bin/env python3
"""news-image-20261129 v2b -- "Big-hero visual" front page.

Sums up Sunday 29 November 2026 world news in one 1024x1024 PNG.
Pure Python 3 stdlib only (no PIL, no network at runtime). Deterministic:
same bytes on every run.

Layout (1024x1024):
  masthead  0..66    "THE WORLD IN ONE DAY" + date + story/region counts
  hero      66..380  split scene: Madrid/Spain (left) + Hormuz tanker (right)
                     with giant headline band across the bottom of the hero
  grid      388..972 42 story cards, 6 columns x 7 rows, each with a
                     code-drawn pictogram + headline, colour-coded by region
  footer    972..1024 region index + sourcing note
44 dated stories, 12 regions, 12+ drawn scenes.
"""

import os
import struct
import zlib

W = 1024
H = 1024

# ---------------------------------------------------------------- font -----
# Hand-built 5x7 bitmap font (uppercase + digits + punctuation).
# Each glyph is 7 rows of 5 bits, '1' = ink.
FONT = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    'D': ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    'J': ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    'K': ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'N': ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'P': ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    'Q': ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    'V': ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    'W': ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    'X': ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    'Y': ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    'Z': ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    '0': ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    '1': ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    '2': ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    '3': ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    '4': ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    '5': ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    '6': ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    '7': ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    '8': ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    '9': ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ',': ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '-': ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    ':': ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ';': ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    '!': ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    '?': ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    '(': ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ')': ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    '/': ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    '%': ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    '+': ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    '&': ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    '=': ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    '*': ("00000", "00100", "10101", "01110", "10101", "00100", "00000"),
    '$': ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    '>': ("10000", "01000", "00100", "00010", "00100", "01000", "10000"),
    '<': ("00001", "00010", "00100", "01000", "00100", "00010", "00001"),
    '[': ("01110", "01000", "01000", "01000", "01000", "01000", "01110"),
    ']': ("01110", "00010", "00010", "00010", "00010", "00010", "01110"),
    '_': ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    '#': ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    '@': ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
    '~': ("00000", "00000", "01001", "10110", "00000", "00000", "00000"),
    'X': ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
}


def text_width(text, scale):
    """Pixel width of text at a given scale (glyph 5 wide + 1 gap)."""
    return len(text) * 6 * scale - scale


def wrap_text(text, max_chars):
    """Greedy word wrap to lines of at most max_chars characters."""
    words = text.split(' ')
    lines, cur = [], ''
    for w in words:
        cand = w if not cur else cur + ' ' + w
        if len(cand) <= max_chars:
            cur = cand
        else:
            if cur:
                lines.append(cur)
            # long single word: hard-split it
            while len(w) > max_chars:
                lines.append(w[:max_chars])
                w = w[max_chars:]
            cur = w
    if cur:
        lines.append(cur)
    return lines


# -------------------------------------------------------------- canvas -----
class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)
        self.fill_rect(0, 0, w, h, bg)

    def _idx(self, x, y):
        return (y * self.w + x) * 3

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = self._idx(x, y)
            self.px[i] = c[0]
            self.px[i + 1] = c[1]
            self.px[i + 2] = c[2]

    def fill_rect(self, x, y, w, h, c):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(c) * (x1 - x0)
        for yy in range(y0, y1):
            i = self._idx(x0, yy)
            self.px[i:i + len(row)] = row

    def rect(self, x, y, w, h, c, t=1):
        self.fill_rect(x, y, w, t, c)
        self.fill_rect(x, y + h - t, w, t, c)
        self.fill_rect(x, y, t, h, c)
        self.fill_rect(x + w - t, y, t, h, c)

    def line(self, x0, y0, x1, y1, c, t=1):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            if t <= 1:
                self.set(x0, y0, c)
            else:
                self.fill_rect(x0 - t // 2, y0 - t // 2, t, t, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def disc(self, cx, cy, r, c):
        """Filled circle."""
        for dy in range(-r, r + 1):
            dx = int((r * r - dy * dy) ** 0.5)
            self.fill_rect(cx - dx, cy + dy, 2 * dx + 1, 1, c)

    def ellipse(self, cx, cy, rx, ry, c):
        for dy in range(-ry, ry + 1):
            t = 1.0 - (dy * dy) / float(ry * ry)
            dx = int(rx * (t ** 0.5)) if t > 0 else 0
            self.fill_rect(cx - dx, cy + dy, 2 * dx + 1, 1, c)

    def triangle(self, p1, p2, p3, c):
        self.polygon([p1, p2, p3], c)

    def polygon(self, pts, c):
        """Scanline fill of a simple polygon."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        y0, y1 = max(0, min(ys)), min(self.h - 1, max(ys))
        n = len(pts)
        for y in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                x1, y1p = pts[i]
                x2, y2p = pts[(i + 1) % n]
                if y1p == y2p:
                    continue
                if (y >= min(y1p, y2p)) and (y < max(y1p, y2p)):
                    x = x1 + (y - y1p) * (x2 - x1) / (y2p - y1p)
                    xs.append(x)
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                xa = int(xs[i] + 0.5)
                xb = int(xs[i + 1] + 0.5)
                if xb >= xa:
                    self.fill_rect(xa, y, xb - xa + 1, 1, c)

    def vgrad(self, x, y, w, h, top, bottom):
        """Vertical gradient in flat bands (deterministic)."""
        for i in range(h):
            t = i / max(1, h - 1)
            c = tuple(int(top[k] + (bottom[k] - top[k]) * t) for k in range(3))
            self.fill_rect(x, y + i, w, 1, c)

    def text(self, x, y, s, scale, c, align='l'):
        """Draw uppercase bitmap text; returns width drawn."""
        s = s.upper()
        if align == 'c':
            x -= text_width(s, scale) // 2
        elif align == 'r':
            x -= text_width(s, scale)
        cx = x
        for ch in s:
            g = FONT.get(ch, FONT['?'])
            for gy in range(7):
                row = g[gy]
                for gx in range(5):
                    if row[gx] == '1':
                        self.fill_rect(cx + gx * scale, y + gy * scale,
                                       scale, scale, c)
            cx += 6 * scale
        return text_width(s, scale)

    def text_lines(self, x, y, lines, scale, c, lh=None):
        if lh is None:
            lh = 7 * scale + 2
        for ln in lines:
            self.text(x, y, ln, scale, c)
            y += lh
        return y


# ----------------------------------------------------------------- png -----
def _chunk(typ, data):
    out = struct.pack('>I', len(data)) + typ + data
    out += struct.pack('>I', zlib.crc32(typ + data) & 0xFFFFFFFF)
    return out


def write_png(cv, path):
    ihdr = struct.pack('>IIBBBBB', cv.w, cv.h, 8, 2, 0, 0, 0)
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)  # filter: none
        raw += cv.px[y * stride:(y + 1) * stride]
    idat = zlib.compress(bytes(raw), 9)
    png = b'\x89PNG\r\n\x1a\n'
    png += _chunk(b'IHDR', ihdr)
    png += _chunk(b'IDAT', idat)
    png += _chunk(b'IEND', b'')
    with open(path, 'wb') as f:
        f.write(png)
    return len(png)


# -------------------------------------------------------------- palette ----
PAPER = (247, 242, 231)   # newsprint cream
INK = (24, 24, 28)
INK_SOFT = (58, 58, 64)
RED = (178, 34, 34)       # masthead red
NAVY = (16, 28, 52)       # headline band / night sky
GOLD = (212, 160, 32)
WHITE = (255, 255, 255)
CARD = (255, 255, 255)
RULE = (190, 182, 168)

# One colour per region (also the card's top band).
REGION_COLORS = {
    'WESTERN EUROPE': (178, 34, 34),
    'EASTERN EUROPE': (36, 84, 160),
    'MIDDLE EAST': (196, 110, 16),
    'EAST ASIA': (178, 34, 90),
    'SOUTH ASIA': (34, 139, 92),
    'SOUTHEAST ASIA': (90, 120, 30),
    'NORTH AMERICA': (24, 96, 140),
    'LATIN AMERICA': (140, 90, 170),
    'SOUTH AMERICA': (20, 130, 120),
    'AFRICA': (170, 110, 20),
    'OCEANIA': (30, 120, 150),
    'GLOBAL MARKETS': (90, 90, 100),
}
REGION_ORDER = list(REGION_COLORS.keys())

# -------------------------------------------------------------- icons ------
# Small pictograms drawn inside a 24x24 box at (x, y), in colour c.
# Each icon is a tiny code-drawn scene; 10+ distinct types are used.


def ic_ballot(cv, x, y, c):
    cv.fill_rect(x + 3, y + 8, 18, 13, c)
    cv.fill_rect(x + 3, y + 8, 18, 3, WHITE)
    cv.fill_rect(x + 10, y + 9, 4, 1, c)
    cv.fill_rect(x + 12, y + 2, 3, 7, WHITE)
    cv.line(x + 13, y + 3, x + 16, y + 6, c, 2)
    cv.fill_rect(x + 1, y + 21, 22, 2, c)


def ic_tanker(cv, x, y, c):
    cv.polygon([(x + 1, y + 14), (x + 23, y + 14), (x + 20, y + 20),
                (x + 4, y + 20)], c)
    cv.fill_rect(x + 6, y + 8, 5, 6, c)
    cv.fill_rect(x + 14, y + 5, 4, 9, c)
    cv.fill_rect(x + 2, y + 21, 20, 1, (90, 140, 190))
    cv.triangle((x + 15, y + 1), (x + 12, y + 7), (x + 18, y + 7),
                (230, 120, 20))


def ic_dove(cv, x, y, c):
    # olive branch: stem + leaves + berries
    cv.line(x + 3, y + 21, x + 20, y + 4, c, 2)
    for lx, ly in [(6, 17), (10, 13), (14, 9), (17, 6)]:
        cv.ellipse(lx, ly, 4, 2, c)
    cv.disc(x + 19, y + 12, 2, c)
    cv.disc(x + 16, y + 16, 2, c)
    cv.disc(x + 11, y + 20, 2, c)


def ic_drone(cv, x, y, c):
    cv.line(x + 5, y + 5, x + 19, y + 19, c, 2)
    cv.line(x + 19, y + 5, x + 5, y + 19, c, 2)
    for cx, cy in [(4, 4), (20, 4), (4, 20), (20, 20)]:
        cv.disc(cx, cy, 3, c)
    cv.disc(x + 12, y + 12, 3, c)


def ic_factory(cv, x, y, c):
    cv.fill_rect(x + 3, y + 12, 18, 9, c)
    cv.fill_rect(x + 4, y + 5, 3, 8, c)
    cv.fill_rect(x + 10, y + 8, 3, 5, c)
    cv.disc(x + 5, y + 3, 2, (150, 150, 150))
    cv.disc(x + 9, y + 1, 2, (150, 150, 150))
    cv.fill_rect(x + 2, y + 21, 20, 2, c)


def ic_flag(cv, x, y, c):
    cv.fill_rect(x + 3, y + 2, 2, 20, c)
    cv.polygon([(x + 5, y + 2), (x + 21, y + 5), (x + 5, y + 11)], c)
    cv.fill_rect(x + 2, y + 21, 22, 2, c)


def ic_gavel(cv, x, y, c):
    cv.fill_rect(x + 4, y + 4, 12, 5, c)
    cv.line(x + 12, y + 9, x + 19, y + 20, c, 3)
    cv.fill_rect(x + 2, y + 20, 20, 2, c)


def ic_quake(cv, x, y, c):
    cv.line(x + 2, y + 6, x + 7, y + 12, c, 2)
    cv.line(x + 7, y + 12, x + 11, y + 5, c, 2)
    cv.line(x + 11, y + 5, x + 16, y + 14, c, 2)
    cv.line(x + 16, y + 14, x + 22, y + 8, c, 2)
    cv.fill_rect(x + 4, y + 16, 6, 5, c)
    cv.fill_rect(x + 14, y + 17, 6, 4, c)


def ic_capitol(cv, x, y, c):
    cv.polygon([(x + 5, y + 10), (x + 19, y + 10), (x + 12, y + 3)], c)
    cv.fill_rect(x + 11, y + 1, 2, 3, c)
    cv.fill_rect(x + 4, y + 10, 16, 2, c)
    for cx in (6, 10, 14, 18):
        cv.fill_rect(cx, y + 12, 2, 7, c)
    cv.fill_rect(x + 3, y + 19, 18, 2, c)


def ic_chart_down(cv, x, y, c):
    cv.line(x + 3, y + 21, x + 3, y + 4, c, 2)
    cv.line(x + 3, y + 21, x + 21, y + 21, c, 2)
    cv.line(x + 4, y + 7, x + 10, y + 11, c, 2)
    cv.line(x + 10, y + 11, x + 15, y + 9, c, 2)
    cv.line(x + 15, y + 9, x + 20, y + 17, c, 2)
    cv.triangle((x + 20, y + 14), (x + 17, y + 17), (x + 21, y + 19), c)


def ic_chart_up(cv, x, y, c):
    cv.line(x + 3, y + 21, x + 3, y + 4, c, 2)
    cv.line(x + 3, y + 21, x + 21, y + 21, c, 2)
    cv.line(x + 4, y + 16, x + 10, y + 11, c, 2)
    cv.line(x + 10, y + 11, x + 15, y + 13, c, 2)
    cv.line(x + 15, y + 13, x + 20, y + 5, c, 2)
    cv.triangle((x + 20, y + 8), (x + 17, y + 5), (x + 21, y + 3), c)


def ic_bag(cv, x, y, c):
    cv.polygon([(x + 5, y + 9), (x + 19, y + 9), (x + 21, y + 21),
                (x + 3, y + 21)], c)
    cv.line(x + 9, y + 9, x + 9, y + 5, c, 2)
    cv.line(x + 15, y + 9, x + 15, y + 5, c, 2)
    cv.line(x + 9, y + 5, x + 15, y + 5, c, 2)
    cv.fill_rect(x + 10, y + 13, 4, 2, WHITE)


def ic_flood(cv, x, y, c):
    cv.fill_rect(x + 8, y + 3, 8, 6, c)
    cv.polygon([(x + 6, y + 9), (x + 18, y + 9), (x + 12, y + 3)], c)
    for wy in (13, 17, 21):
        cv.line(x + 2, wy, x + 7, wy - 2, (60, 120, 190), 2)
        cv.line(x + 7, wy - 2, x + 12, wy, (60, 120, 190), 2)
        cv.line(x + 12, wy, x + 17, wy - 2, (60, 120, 190), 2)
        cv.line(x + 17, wy - 2, x + 22, wy, (60, 120, 190), 2)


def ic_bus(cv, x, y, c):
    cv.fill_rect(x + 2, y + 5, 20, 11, c)
    cv.fill_rect(x + 4, y + 7, 4, 4, WHITE)
    cv.fill_rect(x + 10, y + 7, 4, 4, WHITE)
    cv.fill_rect(x + 16, y + 7, 4, 4, WHITE)
    cv.disc(x + 7, y + 18, 3, INK)
    cv.disc(x + 17, y + 18, 3, INK)


def ic_virus(cv, x, y, c):
    cv.disc(x + 12, y + 12, 7, c)
    for dx, dy in [(0, -10), (0, 10), (-10, 0), (10, 0),
                   (-7, -7), (7, -7), (-7, 7), (7, 7)]:
        cv.line(x + 12, y + 12, x + 12 + dx, y + 12 + dy, c, 2)
    cv.disc(x + 10, y + 10, 2, WHITE)
    cv.disc(x + 14, y + 14, 2, WHITE)


def ic_music(cv, x, y, c):
    cv.line(x + 15, y + 3, x + 15, y + 17, c, 2)
    cv.line(x + 15, y + 3, x + 21, y + 6, c, 2)
    cv.ellipse(x + 11, y + 18, 5, 4, c)
    cv.ellipse(x + 6, y + 14, 4, 3, c)
    cv.line(x + 9, y + 5, x + 9, y + 14, c, 2)


def ic_rally(cv, x, y, c):
    for cx in (6, 12, 18):
        cv.disc(cx, y + 8, 3, c)
        cv.polygon([(cx - 4, y + 20), (cx + 4, y + 20), (cx, y + 11)], c)
    cv.fill_rect(x + 8, y + 1, 9, 6, (178, 34, 34))
    cv.fill_rect(x + 11, y + 7, 2, 5, c)


def ic_rocket(cv, x, y, c):
    cv.polygon([(x + 12, y + 1), (x + 17, y + 12), (x + 12, y + 16),
                (x + 7, y + 12)], c)
    cv.polygon([(x + 7, y + 12), (x + 4, y + 18), (x + 9, y + 15)], c)
    cv.polygon([(x + 17, y + 12), (x + 20, y + 18), (x + 15, y + 15)], c)
    cv.triangle((x + 10, y + 17), (x + 14, y + 17), (x + 12, y + 22),
                (230, 120, 20))


def ic_percent(cv, x, y, c):
    cv.line(x + 19, y + 3, x + 5, y + 21, c, 3)
    cv.disc(x + 7, y + 7, 4, c)
    cv.disc(x + 7, y + 7, 2, WHITE)
    cv.disc(x + 17, y + 17, 4, c)
    cv.disc(x + 17, y + 17, 2, WHITE)


def ic_cricket(cv, x, y, c):
    cv.line(x + 5, y + 20, x + 15, y + 6, c, 3)
    cv.line(x + 15, y + 6, x + 19, y + 3, c, 2)
    cv.disc(x + 19, y + 16, 3, (178, 34, 34))
    cv.fill_rect(x + 3, y + 21, 18, 2, c)


def ic_soccer(cv, x, y, c):
    cv.disc(x + 12, y + 12, 9, c)
    cv.disc(x + 12, y + 12, 3, WHITE)
    for dx, dy in [(-6, -4), (6, -4), (-7, 4), (7, 4), (0, 8)]:
        cv.disc(x + 12 + dx, y + 12 + dy, 2, WHITE)


def ic_plane(cv, x, y, c):
    cv.polygon([(x + 2, y + 12), (x + 20, y + 8), (x + 22, y + 11),
                (x + 6, y + 15)], c)
    cv.polygon([(x + 10, y + 9), (x + 14, y + 5), (x + 16, y + 9)], c)
    cv.polygon([(x + 8, y + 14), (x + 11, y + 17), (x + 13, y + 14)], c)


def ic_oil(cv, x, y, c):
    cv.polygon([(x + 12, y + 2), (x + 19, y + 12), (x + 5, y + 12)], c)
    cv.disc(x + 12, y + 14, 7, c)
    cv.disc(x + 9, y + 12, 2, WHITE)


def ic_coin(cv, x, y, c):
    cv.disc(x + 12, y + 12, 10, c)
    cv.disc(x + 12, y + 12, 8, (212, 160, 32))
    cv.fill_rect(x + 10, y + 6, 2, 12, c)
    cv.fill_rect(x + 10, y + 6, 5, 3, c)
    cv.fill_rect(x + 10, y + 11, 5, 3, c)
    cv.fill_rect(x + 10, y + 16, 5, 2, c)


def ic_star(cv, x, y, c):
    cv.polygon([(x + 12, y + 2), (x + 15, y + 9), (x + 22, y + 9),
                (x + 17, y + 13), (x + 19, y + 20), (x + 12, y + 16),
                (x + 5, y + 20), (x + 7, y + 13), (x + 2, y + 9),
                (x + 9, y + 9)], c)


def ic_shield(cv, x, y, c):
    cv.polygon([(x + 4, y + 3), (x + 20, y + 3), (x + 20, y + 12),
                (x + 12, y + 21), (x + 4, y + 12)], c)
    cv.line(x + 8, y + 11, x + 11, y + 14, WHITE, 2)
    cv.line(x + 11, y + 14, x + 17, y + 7, WHITE, 2)


def ic_x(cv, x, y, c):
    cv.disc(x + 12, y + 12, 10, c)
    cv.line(x + 7, y + 7, x + 17, y + 17, WHITE, 3)
    cv.line(x + 17, y + 7, x + 7, y + 17, WHITE, 3)


def ic_bolt(cv, x, y, c):
    cv.polygon([(x + 14, y + 1), (x + 7, y + 13), (x + 11, y + 13),
                (x + 9, y + 22), (x + 18, y + 10), (x + 13, y + 10)], c)


def ic_ship(cv, x, y, c):
    cv.polygon([(x + 2, y + 14), (x + 22, y + 14), (x + 19, y + 20),
                (x + 5, y + 20)], c)
    cv.fill_rect(x + 5, y + 9, 5, 5, c)
    cv.fill_rect(x + 11, y + 9, 5, 5, c)
    cv.fill_rect(x + 17, y + 9, 4, 5, c)
    cv.fill_rect(x + 2, y + 21, 20, 1, (90, 140, 190))


ICONS = {
    'ballot': ic_ballot, 'tanker': ic_tanker, 'dove': ic_dove,
    'drone': ic_drone, 'factory': ic_factory, 'flag': ic_flag,
    'gavel': ic_gavel, 'quake': ic_quake, 'capitol': ic_capitol,
    'chart_down': ic_chart_down, 'chart_up': ic_chart_up, 'bag': ic_bag,
    'flood': ic_flood, 'bus': ic_bus, 'virus': ic_virus,
    'music': ic_music, 'rally': ic_rally, 'rocket': ic_rocket,
    'percent': ic_percent, 'cricket': ic_cricket, 'soccer': ic_soccer,
    'plane': ic_plane, 'oil': ic_oil, 'coin': ic_coin, 'star': ic_star,
    'shield': ic_shield, 'x': ic_x, 'bolt': ic_bolt, 'ship': ic_ship,
}


# --------------------------------------------------------- hero scenes -----
def draw_spain_hero(cv, x0, y0, w, h):
    """Left hero: Madrid at dusk, Spanish flag, ballot box, cheering crowd.
    Scene occupies y0..y0+h (h = hero height above the headline band)."""
    # dusk sky
    cv.vgrad(x0, y0, w, h, (246, 196, 110), (214, 120, 70))
    # sun
    cv.disc(x0 + w - 90, y0 + 52, 30, (255, 214, 110))
    cv.disc(x0 + w - 90, y0 + 52, 22, (255, 230, 150))
    # ground line: skyline sits on it, street below it
    base = y0 + h - 96
    # Madrid skyline silhouette, buildings standing on the ground line
    sky = (120, 60, 50)
    for bx, bw, bh in [(0, 70, 60), (70, 46, 88), (116, 60, 52),
                       (176, 40, 96), (216, 66, 58), (282, 50, 80),
                       (332, 60, 48), (392, 44, 92), (436, 76, 56)]:
        cv.fill_rect(x0 + bx, base - bh, bw, bh, sky)
        for wy in range(base - bh + 8, base - 8, 16):
            for wx in range(x0 + bx + 8, x0 + bx + bw - 6, 18):
                cv.fill_rect(wx, wy, 5, 7, (255, 220, 130))
    # tower with spire
    cv.fill_rect(x0 + 226, base - 130, 20, 130, sky)
    cv.triangle((x0 + 224, base - 130), (x0 + 248, base - 130),
                (x0 + 236, base - 154), sky)
    # street
    cv.fill_rect(x0, base, w, h - (base - y0), (70, 44, 40))
    # big Spanish flag, waving (three horizontal bands, wavy edge)
    fx, fy, fw, fh = x0 + 56, y0 + 20, 200, 78
    cv.fill_rect(fx, fy, 6, base - fy, (90, 50, 40))  # pole to the ground
    cv.disc(fx + 3, fy - 4, 5, GOLD)
    cv.polygon([(fx + 6, fy), (fx + fw, fy + 8), (fx + fw, fy + fh // 4 + 4),
                (fx + 6, fy + fh // 4)], (200, 30, 30))
    cv.polygon([(fx + 6, fy + fh // 4), (fx + fw, fy + fh // 4 + 4),
                (fx + fw, fy + 3 * fh // 4 + 4),
                (fx + 6, fy + 3 * fh // 4)], (245, 200, 40))
    cv.polygon([(fx + 6, fy + 3 * fh // 4), (fx + fw, fy + 3 * fh // 4 + 4),
                (fx + fw, fy + fh + 8), (fx + 6, fy + fh)],
               (200, 30, 30))
    # ballot box standing on the ground
    bx, by = x0 + 312, base - 70
    cv.fill_rect(bx, by, 120, 70, (250, 248, 240))
    cv.rect(bx, by, 120, 70, INK, 3)
    cv.fill_rect(bx, by, 120, 12, (200, 30, 30))
    cv.fill_rect(bx, by + 34, 120, 12, (245, 200, 40))
    cv.fill_rect(bx, by + 58, 120, 12, (200, 30, 30))
    cv.fill_rect(bx + 42, by - 4, 36, 8, INK)  # slot
    # ballot paper going in
    cv.polygon([(bx + 48, by - 30), (bx + 74, by - 30), (bx + 71, by - 4),
                (bx + 51, by - 4)], WHITE)
    cv.rect(bx + 48, by - 30, 26, 26, INK, 2)
    cv.line(bx + 53, by - 21, bx + 59, by - 14, (30, 140, 60), 3)
    cv.line(bx + 59, by - 14, bx + 69, by - 24, (30, 140, 60), 3)
    # cheering crowd along the street
    for i in range(26):
        cx = x0 + 14 + i * 19
        cy = base + 14 + (i % 3) * 10
        cv.disc(cx, cy, 8, (40 + (i * 37) % 120, 50 + (i * 53) % 90, 60))
        cv.polygon([(cx - 12, y0 + h), (cx + 12, y0 + h),
                    (cx + 8, cy + 8), (cx - 8, cy + 8)],
                   (60 + (i * 41) % 100, 60, 90 + (i * 29) % 80))
        # raised arm
        cv.line(cx + 6, cy + 6, cx + 14, cy - 10, (250, 240, 220), 3)
    # confetti
    for i in range(60):
        cx = x0 + 8 + (i * 97) % (w - 16)
        cy = y0 + 8 + (i * 61) % 100
        cc = [(200, 30, 30), (245, 200, 40), (36, 84, 160), WHITE][i % 4]
        cv.fill_rect(cx, cy, 5, 3, cc)
    # place label, top-left corner
    cv.fill_rect(x0 + 10, y0 + 8, 96, 22, NAVY)
    cv.text(x0 + 18, y0 + 12, "MADRID", 1, WHITE)


def draw_hormuz_hero(cv, x0, y0, w, h):
    """Right hero: burning tanker in the Strait of Hormuz at night.
    Scene occupies y0..y0+h (h = hero height above the headline band)."""
    # night sky
    cv.vgrad(x0, y0, w, h, (10, 16, 36), (40, 30, 52))
    # stars
    for i in range(48):
        sx = x0 + 10 + (i * 89) % (w - 20)
        sy = y0 + 8 + (i * 47) % 80
        cv.fill_rect(sx, sy, 2, 2, (220, 220, 240))
    # moon
    cv.disc(x0 + w - 80, y0 + 46, 26, (235, 230, 210))
    cv.disc(x0 + w - 88, y0 + 40, 22, (10, 16, 36))
    # distant coastline silhouette
    cv.polygon([(x0, y0 + 138), (x0 + 90, y0 + 112), (x0 + 170, y0 + 134),
                (x0 + 260, y0 + 116), (x0 + 340, y0 + 136),
                (x0 + w, y0 + 124), (x0 + w, y0 + 150), (x0, y0 + 150)],
               (24, 22, 40))
    # sea
    sea_y = y0 + 150
    cv.vgrad(x0, sea_y, w, h - (sea_y - y0), (18, 44, 78), (8, 22, 48))
    for wy in range(sea_y + 12, y0 + h - 6, 14):
        for wx in range(x0 + 8, x0 + w - 30, 64):
            cv.line(wx, wy, wx + 22, wy, (70, 120, 180), 2)
    # tanker: hull, deck, bridge, funnel
    tx, ty = x0 + 96, sea_y + 10
    cv.polygon([(tx, ty + 34), (tx + 320, ty + 34), (tx + 296, ty + 58),
                (tx + 24, ty + 58)], (12, 12, 16))
    cv.fill_rect(tx + 8, ty + 26, 304, 8, (30, 30, 36))
    # red waterline stripe + portholes so the hull reads as a tanker
    cv.fill_rect(tx + 14, ty + 38, 292, 4, (178, 34, 34))
    for px in range(tx + 30, tx + 300, 24):
        cv.fill_rect(px, ty + 46, 5, 5, (255, 220, 130))
    cv.fill_rect(tx + 250, ty - 6, 34, 32, (200, 200, 205))
    cv.fill_rect(tx + 254, ty - 2, 8, 6, (255, 220, 130))
    cv.fill_rect(tx + 268, ty - 2, 8, 6, (255, 220, 130))
    cv.fill_rect(tx + 40, ty + 2, 16, 24, (178, 34, 34))
    cv.fill_rect(tx + 40, ty + 2, 16, 6, (245, 200, 40))
    # deck cargo tanks
    for cx in range(tx + 70, tx + 240, 34):
        cv.ellipse(cx + 12, ty + 16, 13, 10, (150, 155, 165))
    # flames over the midship (layered)
    for fx, fh, fc in [(tx + 120, 70, (200, 60, 10)),
                       (tx + 150, 88, (235, 120, 20)),
                       (tx + 180, 62, (200, 60, 10)),
                       (tx + 165, 54, (255, 200, 60))]:
        cv.triangle((fx, ty + 26 - fh), (fx - 26, ty + 26),
                    (fx + 26, ty + 26), fc)
    cv.disc(tx + 165, ty - 30, 18, (255, 200, 60))
    cv.disc(tx + 150, ty - 16, 14, (235, 120, 20))
    # smoke
    for sx, sy, sr in [(tx + 130, ty - 62, 16),
                       (tx + 160, ty - 84, 20),
                       (tx + 195, ty - 70, 15),
                       (tx + 150, ty - 104, 18)]:
        cv.disc(sx, sy, sr, (70, 70, 80))
    # naval mines floating in the water
    for mx, my in [(x0 + 30, sea_y + 66), (x0 + 430, sea_y + 58),
                   (x0 + 470, sea_y + 76)]:
        cv.disc(mx, my, 6, (20, 20, 24))
        for dx, dy in [(-7, 0), (7, 0), (0, -7), (0, 7)]:
            cv.line(mx, my, mx + dx, my + dy, (20, 20, 24), 2)
    # small drone silhouette in the sky
    cv.fill_rect(x0 + 120, y0 + 72, 26, 4, (200, 200, 210))
    cv.fill_rect(x0 + 130, y0 + 68, 6, 12, (200, 200, 210))
    # place label, bottom-left over the sea
    cv.fill_rect(x0 + 10, y0 + h - 32, 206, 22, NAVY)
    cv.text(x0 + 18, y0 + h - 28, "STRAIT OF HORMUZ", 1, WHITE)


# -------------------------------------------------------------- stories -----
# (headline, icon key, region) -- every story dated / first reported 29 Nov 2026.
STORIES = [
    ("ZELENSKY OFFERS CEASEFIRE", 'dove', 'EASTERN EUROPE'),
    ("MOSCOW GIVES NO ANSWER", 'flag', 'EASTERN EUROPE'),
    ("RUSSIA DOWNS 1,017 DRONES", 'drone', 'EASTERN EUROPE'),
    ("UKRAINE HITS FUEL PLANT IN TOLYATTI", 'factory', 'EASTERN EUROPE'),
    ("TAIWAN: DPP WINS 10 OF 22 AREAS", 'ballot', 'EAST ASIA'),
    ("KMT HOLDS TAIPEI IN TAIWAN VOTE", 'ballot', 'EAST ASIA'),
    ("TAIWAN BACKS NUCLEAR RETURN", 'bolt', 'EAST ASIA'),
    ("NETANYAHU OFFERS UNITY ROTATION", 'star', 'MIDDLE EAST'),
    ("UNITY TALKS FAIL IN 2 HOURS", 'x', 'MIDDLE EAST'),
    ("ISRAEL OKs FORCE ENTRY TO RAFAH", 'shield', 'MIDDLE EAST'),
    ("PAKISTAN TO SEND TROOPS TO SAUDI", 'flag', 'SOUTH ASIA'),
    ("QUAKE 5.0 OFF LOS ANGELES", 'quake', 'NORTH AMERICA'),
    ("LAX PIPES BURST, 90+ QUAKES", 'plane', 'NORTH AMERICA'),
    ("CONGRESS BACK: DEC 11 SHUTDOWN", 'capitol', 'NORTH AMERICA'),
    ("DUTERTE ICC TRIAL OPENS", 'gavel', 'SOUTHEAST ASIA'),
    ("MYANMAR STRIKES KILL 50-70", 'plane', 'SOUTHEAST ASIA'),
    ("OPEC+ KEEPS OUTPUT FLAT", 'oil', 'MIDDLE EAST'),
    ("BITCOIN NEARS $60,000, -23% NOV", 'coin', 'GLOBAL MARKETS'),
    ("RECORD ETF OUTFLOWS HIT BITCOIN", 'chart_down', 'GLOBAL MARKETS'),
    ("BLACK FRIDAY ONLINE: $13.1B", 'bag', 'NORTH AMERICA'),
    ("CYBER MONDAY FORECAST $15.1B", 'bag', 'NORTH AMERICA'),
    ("AI TRAFFIC UP 88%", 'chart_up', 'GLOBAL MARKETS'),
    ("SWISS EASE ARMS EXPORT RULES", 'flag', 'WESTERN EUROPE'),
    ("FALKLANDS: ARGENTINA OIL BID FAILS", 'oil', 'SOUTH AMERICA'),
    ("EL NINO FLOODS HIT 47,000", 'flood', 'SOUTH AMERICA'),
    ("HONDURAS BUS CRASH: 9 DEAD", 'bus', 'LATIN AMERICA'),
    ("EBOLA DEATHS PASS 6,000 IN CONGO", 'virus', 'AFRICA'),
    ("BEACH BOYS' MIKE LOVE DIES AT 85", 'music', 'WESTERN EUROPE'),
    ("GEORGIA RALLY DEMANDS EU PATH", 'rally', 'WESTERN EUROPE'),
    ("KIM JONG UN TO VISIT CHINA", 'flag', 'EAST ASIA'),
    ("TESLA, SPACEX MERGER TALKS", 'rocket', 'GLOBAL MARKETS'),
    ("TRUMP PLANS NEW 20% TARIFFS", 'percent', 'NORTH AMERICA'),
    ("NZ LEADS INDIA BY 243 RUNS", 'cricket', 'OCEANIA'),
    ("CITY V ARSENAL: VAR ROW", 'soccer', 'WESTERN EUROPE'),
    ("DRONES OVER RAF LAKENHEATH DOWN", 'drone', 'WESTERN EUROPE'),
    ("US DESTROYS IRGC SEA DRONE", 'ship', 'MIDDLE EAST'),
    ("IRAN: 48-HOUR PLAN TO REOPEN", 'ship', 'MIDDLE EAST'),
    ("RIAL AT RECORD LOW: 3M PER $1", 'chart_down', 'MIDDLE EAST'),
    ("SANCHEZ CONCEDES AFTER 8 YEARS", 'ballot', 'WESTERN EUROPE'),
    ("UPN LIFTS RIGHT BLOC TO 186", 'ballot', 'WESTERN EUROPE'),
    ("SOCIALISTS FALL TO 116 SEATS", 'chart_down', 'WESTERN EUROPE'),
    ("VOX DOUBLES TO 52, KINGMAKER", 'star', 'WESTERN EUROPE'),
]
assert len(STORIES) == 42, len(STORIES)

HERO_STORIES = 2  # Spain election + Hormuz tankers, drawn in the hero
TOTAL_STORIES = HERO_STORIES + len(STORIES)  # 44
REGIONS_USED = sorted({r for _, _, r in STORIES} |
                      {'WESTERN EUROPE', 'MIDDLE EAST'})
assert len(REGIONS_USED) == 12, REGIONS_USED


# -------------------------------------------------------------- layout -----
def draw_masthead(cv):
    cv.fill_rect(0, 0, W, 66, PAPER)
    cv.text(16, 12, "THE WORLD IN ONE DAY", 4, INK)
    cv.text(W - 16, 16, "SUNDAY 29 NOVEMBER 2026", 3, RED, align='r')
    cv.text(W - 16, 40, "44 STORIES - 12 REGIONS", 2, INK_SOFT, align='r')
    cv.fill_rect(0, 62, W, 4, RED)


def draw_hero(cv):
    y0, h = 66, 314
    scene_h = h - 68  # headline band occupies the bottom 68px
    draw_spain_hero(cv, 0, y0, 512, scene_h)
    draw_hormuz_hero(cv, 512, y0, 512, scene_h)
    cv.fill_rect(510, y0, 4, scene_h, PAPER)  # centre divider
    # headline band across the bottom of the hero
    by = y0 + scene_h
    cv.fill_rect(0, by, W, 68, NAVY)
    cv.fill_rect(0, by, W, 3, GOLD)
    cv.text(W // 2, by + 8, "SPAIN TURNS RIGHT", 5, WHITE, align='c')
    cv.text(W // 2, by + 47, "PP 132, VOX 52 - RIGHT BLOC 184 OF 350",
            2, (255, 214, 110), align='c')


def draw_grid(cv):
    gx, gy = 14, 388
    cols, rows = 6, 7
    gap = 6
    cw = (W - 2 * gx - (cols - 1) * gap) // cols   # 161
    ch = (972 - gy - (rows - 1) * gap) // rows     # 79
    for i, (headline, icon, region) in enumerate(STORIES):
        r, c = divmod(i, cols)
        x = gx + c * (cw + gap)
        y = gy + r * (ch + gap)
        col = REGION_COLORS[region]
        cv.fill_rect(x, y, cw, ch, CARD)
        cv.fill_rect(x, y, cw, 5, col)
        cv.rect(x, y, cw, ch, RULE, 1)
        # pictogram in a tinted square on the left
        cv.fill_rect(x + 5, y + 11, 28, 28, (242, 238, 228))
        ICONS[icon](cv, x + 7, y + 13, col)
        # headline, up to 4 lines of 10 chars at 14px
        # (region is coded by the top band + named in the footer index;
        #  a 7px region tag would be unreadable at 510px, so it is omitted)
        lines = wrap_text(headline, 10)[:4]
        cv.text_lines(x + 38, y + 11, lines, 2, INK, lh=16)


def draw_footer(cv):
    cv.fill_rect(0, 972, W, 2, RED)
    cv.text(16, 977, "REGIONS: WESTERN EUROPE - EASTERN EUROPE - MIDDLE EAST - "
                     "EAST ASIA - SOUTH ASIA", 2, INK_SOFT)
    cv.text(16, 993, "SOUTHEAST ASIA - NORTH AMERICA - LATIN AMERICA - "
                     "SOUTH AMERICA - AFRICA - OCEANIA", 2, INK_SOFT)
    cv.text(16, 1009, "GLOBAL MARKETS", 2, INK_SOFT)
    cv.text(W - 16, 1009, "ALL STORIES DATED 29 NOV 2026 - CLAIMS LABELLED AS CLAIMS",
            2, RED, align='r')


def build():
    cv = Canvas(W, H, PAPER)
    draw_masthead(cv)
    draw_hero(cv)
    draw_grid(cv)
    draw_footer(cv)
    return cv


def main():
    out_dir = os.environ.get('MAKEFUN_OUTPUT_DIR', 'out')
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, 'entry.png')
    cv = build()
    n = write_png(cv, path)
    print(f"wrote {path}: {n} bytes, {W}x{H}, "
          f"{TOTAL_STORIES} stories, {len(REGIONS_USED)} regions")


if __name__ == '__main__':
    main()
