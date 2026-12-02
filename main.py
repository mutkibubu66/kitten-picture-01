#!/usr/bin/env python3
"""Cutest Kitten Picture Showdown - entry program.

Draws one warm, endearing picture of a tiny orange tabby kitten sitting in
a woven basket at golden hour: big amber eyes, one paw raised in a wave,
a butterfly overhead, soft light. Pure Python stdlib only (no Pillow, no
network): a small software rasterizer writes a PNG to /output/entry.png.

Deterministic: the same input always produces the same bytes.
"""
import math
import os
import struct
import zlib

W = H = 768
OUT = "/output/entry.png"

# ---------------------------------------------------------------- palette
CREAM = (255, 238, 210)
PEACH = (255, 214, 168)
APRICOT = (246, 186, 138)
FUR = (244, 168, 96)        # orange tabby fur
FUR_DARK = (219, 128, 52)   # tabby stripes
FUR_LIGHT = (255, 222, 178) # cream belly / muzzle
PINK = (244, 150, 165)      # inner ears / nose
PINK_SOFT = (250, 190, 200)
BROWN = (176, 122, 72)      # basket
BROWN_DARK = (146, 96, 52)
BROWN_LIGHT = (206, 152, 92)
INK = (52, 38, 30)
EYE = (214, 138, 32)        # amber iris
PUPIL = (38, 26, 20)
WHITE = (255, 255, 255)
BUTTERFLY = (186, 140, 220)
LEAF = (140, 178, 110)

# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)

    def set(self, x, y, rgb):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = rgb

    def blend(self, x, y, rgb, a):
        """Blend rgb over the pixel at (x, y) with opacity a (0..1)."""
        if 0 <= x < self.w and 0 <= y < self.h and a > 0:
            i = (y * self.w + x) * 3
            if a >= 1:
                self.px[i], self.px[i + 1], self.px[i + 2] = rgb
            else:
                b = 1 - a
                self.px[i] = int(rgb[0] * a + self.px[i] * b)
                self.px[i + 1] = int(rgb[1] * a + self.px[i + 1] * b)
                self.px[i + 2] = int(rgb[2] * a + self.px[i + 2] * b)

    def vgrad(self, top, bottom):
        for y in range(self.h):
            t = y / (self.h - 1)
            c = tuple(int(top[k] + (bottom[k] - top[k]) * t) for k in range(3))
            base = y * self.w * 3
            for x in range(self.w):
                i = base + x * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = c

    def soft_circle(self, cx, cy, r, rgb, a):
        """A soft radial glow: full opacity at centre fading to 0 at r."""
        x0, x1 = max(0, int(cx - r)), min(self.w - 1, int(cx + r))
        y0, y1 = max(0, int(cy - r)), min(self.h - 1, int(cy + r))
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                d = math.hypot(x - cx, y - cy) / r
                if d < 1:
                    self.blend(x, y, rgb, a * (1 - d) * (1 - d))

    def circle(self, cx, cy, r, rgb, aa=1.5):
        x0, x1 = max(0, int(cx - r - 2)), min(self.w - 1, int(cx + r + 2))
        y0, y1 = max(0, int(cy - r - 2)), min(self.h - 1, int(cy + r + 2))
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                d = math.hypot(x - cx, y - cy)
                if d <= r - aa:
                    self.set(x, y, rgb)
                elif d < r + aa:
                    self.blend(x, y, rgb, (r + aa - d) / (2 * aa))

    def ellipse(self, cx, cy, rx, ry, rgb, aa=1.5):
        x0, x1 = max(0, int(cx - rx - 2)), min(self.w - 1, int(cx + rx + 2))
        y0, y1 = max(0, int(cy - ry - 2)), min(self.h - 1, int(cy + ry + 2))
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                d = math.hypot((x - cx) / rx, (y - cy) / ry)
                if d <= 1 - aa / rx:
                    self.set(x, y, rgb)
                elif d < 1 + aa / rx:
                    self.blend(x, y, rgb, (1 + aa / rx - d) / (2 * aa / rx))

    def polygon(self, pts, rgb):
        """Scanline fill of a simple polygon."""
        ys = [p[1] for p in pts]
        y0, y1 = max(0, int(min(ys))), min(self.h - 1, int(max(ys)))
        n = len(pts)
        for y in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                x1, y1p = pts[i]
                x2, y2p = pts[(i + 1) % n]
                if (y1p <= y < y2p) or (y2p <= y < y1p):
                    xs.append(x1 + (y - y1p) * (x2 - x1) / (y2p - y1p))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                xa, xb = int(math.ceil(xs[k])), int(math.floor(xs[k + 1]))
                for x in range(max(0, xa), min(self.w - 1, xb) + 1):
                    self.set(x, y, rgb)

    def thick_line(self, x1, y1, x2, y2, w, rgb):
        steps = int(math.hypot(x2 - x1, y2 - y1)) + 1
        for i in range(steps + 1):
            t = i / steps
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, rgb, aa=0.8)

    def arc(self, cx, cy, r, a0, a1, w, rgb):
        steps = max(8, int(r * abs(a1 - a0) / 4))
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            self.circle(cx + r * math.cos(a), cy + r * math.sin(a), w / 2, rgb, aa=0.8)

    def blur(self):
        """One gentle 3x3 box blur to soften hard vector edges."""
        src = bytes(self.px)
        w, h = self.w, self.h
        for y in range(h):
            for x in range(w):
                r = g = b = n = 0
                for dy in (-1, 0, 1):
                    yy = y + dy
                    if 0 <= yy < h:
                        for dx in (-1, 0, 1):
                            xx = x + dx
                            if 0 <= xx < w:
                                i = (yy * w + xx) * 3
                                r += src[i]; g += src[i + 1]; b += src[i + 2]
                                n += 1
                i = (y * w + x) * 3
                self.px[i] = r // n
                self.px[i + 1] = g // n
                self.px[i + 2] = b // n


# ---------------------------------------------------------------- png out
def write_png(path, cv):
    def chunk(kind, data):
        c = struct.pack(">I", len(data)) + kind + data
        return c + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)  # filter: none
        raw += cv.px[y * cv.w * 3:(y + 1) * cv.w * 3]
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ---------------------------------------------------------------- scene
def heart(cv, cx, cy, s, rgb):
    cv.circle(cx - s * 0.45, cy - s * 0.25, s * 0.5, rgb)
    cv.circle(cx + s * 0.45, cy - s * 0.25, s * 0.5, rgb)
    cv.polygon([(cx - s * 0.9, cy - s * 0.1), (cx + s * 0.9, cy - s * 0.1),
                (cx, cy + s * 0.95)], rgb)


def sparkle(cv, cx, cy, s, rgb):
    cv.polygon([(cx, cy - s), (cx + s * 0.28, cy - s * 0.28), (cx + s, cy),
                (cx + s * 0.28, cy + s * 0.28), (cx, cy + s),
                (cx - s * 0.28, cy + s * 0.28), (cx - s, cy),
                (cx - s * 0.28, cy - s * 0.28)], rgb)


def draw(cv):
    # --- golden-hour sky
    cv.vgrad((255, 240, 214), (247, 190, 140))
    cv.soft_circle(150, 130, 260, (255, 250, 220), 0.55)   # sun glow
    cv.circle(150, 130, 52, (255, 244, 200))               # sun
    for (bx, by, br, a) in [(640, 120, 34, 0.35), (690, 210, 22, 0.3),
                            (90, 300, 26, 0.3), (700, 330, 16, 0.28)]:
        cv.soft_circle(bx, by, br, (255, 255, 255), a)      # bokeh

    # --- soft rug under the basket
    cv.ellipse(384, 690, 300, 52, (238, 178, 150))
    cv.ellipse(384, 690, 258, 40, (244, 196, 168))

    # --- tail curling up beside the basket (behind body)
    cv.thick_line(512, 640, 566, 560, 34, FUR)
    cv.thick_line(566, 560, 566, 470, 34, FUR)
    cv.thick_line(566, 470, 532, 428, 30, FUR)
    cv.circle(530, 426, 15, FUR)
    cv.thick_line(540, 600, 570, 545, 8, FUR_DARK)
    cv.thick_line(570, 545, 568, 490, 8, FUR_DARK)

    # --- basket
    cv.polygon([(228, 512), (540, 512), (500, 700), (268, 700)], BROWN)
    for wy in (548, 586, 624, 662):
        cv.thick_line(240, wy, 528, wy, 7, BROWN_DARK)
    for vx in (290, 350, 410, 470):
        cv.thick_line(vx, 516, vx - 14, 696, 6, BROWN_DARK)
    cv.ellipse(384, 512, 168, 30, BROWN_LIGHT)   # rim
    cv.ellipse(384, 510, 150, 22, BROWN)

    # --- kitten body (sitting in the basket, chest up over the rim)
    cv.ellipse(384, 585, 96, 82, FUR)
    cv.ellipse(384, 600, 62, 58, FUR_LIGHT)      # cream chest
    cv.ellipse(384, 540, 88, 40, FUR)           # shoulders

    # --- ears (behind head)
    cv.polygon([(292, 312), (322, 196), (392, 282)], FUR)
    cv.polygon([(476, 312), (446, 196), (376, 282)], FUR)
    cv.polygon([(312, 296), (330, 224), (372, 276)], PINK)
    cv.polygon([(456, 296), (438, 224), (396, 276)], PINK)

    # --- head
    cv.circle(384, 384, 132, FUR)
    # forehead stripes
    cv.thick_line(352, 268, 348, 300, 10, FUR_DARK)
    cv.thick_line(384, 262, 384, 296, 10, FUR_DARK)
    cv.thick_line(416, 268, 420, 300, 10, FUR_DARK)
    # cream muzzle + cheeks
    cv.ellipse(384, 448, 78, 46, FUR_LIGHT)
    cv.ellipse(322, 430, 34, 26, FUR_LIGHT)
    cv.ellipse(446, 430, 34, 26, FUR_LIGHT)

    # --- eyes: big amber, looking up at the viewer
    for ex in (330, 438):
        cv.circle(ex, 378, 36, WHITE)
        cv.circle(ex, 380, 30, EYE)
        cv.circle(ex, 381, 17, PUPIL)
        cv.circle(ex - 9, 368, 9, WHITE)         # sparkle highlight
        cv.circle(ex + 8, 392, 4, WHITE)
        cv.arc(ex, 372, 38, math.pi * 1.08, math.pi * 1.92, 6, FUR_DARK)

    # --- nose, mouth, whiskers
    cv.polygon([(372, 424), (396, 424), (384, 440)], PINK)
    cv.arc(384, 438, 14, 0.15 * math.pi, 0.85 * math.pi, 4, INK)
    for (sx, sy, ex, ey) in [(316, 436, 236, 420), (316, 448, 240, 452),
                             (316, 460, 244, 482), (452, 436, 532, 420),
                             (452, 448, 528, 452), (452, 460, 524, 482)]:
        cv.thick_line(sx, sy, ex, ey, 3, (120, 100, 88))

    # --- front paws resting on the basket rim
    cv.ellipse(318, 540, 34, 26, FUR_LIGHT)
    cv.ellipse(450, 540, 34, 26, FUR_LIGHT)
    for px in (306, 318, 330):
        cv.thick_line(px, 528, px, 552, 3, FUR_DARK)
    for px in (438, 450, 462):
        cv.thick_line(px, 528, px, 552, 3, FUR_DARK)

    # --- one paw raised in a happy wave, clear of the face
    cv.thick_line(470, 500, 545, 420, 30, FUR)   # raised arm
    cv.ellipse(560, 398, 30, 38, FUR)
    cv.ellipse(560, 416, 22, 24, FUR_LIGHT)
    for px in (548, 560, 572):
        cv.thick_line(px, 382, px, 404, 3, FUR_DARK)

    # --- butterfly overhead
    cv.ellipse(566, 216, 26, 16, BUTTERFLY)
    cv.ellipse(606, 216, 26, 16, BUTTERFLY)
    cv.ellipse(570, 238, 18, 12, (206, 168, 232))
    cv.ellipse(602, 238, 18, 12, (206, 168, 232))
    cv.thick_line(586, 224, 586, 248, 5, INK)
    cv.thick_line(584, 224, 576, 206, 3, INK)
    cv.thick_line(588, 224, 596, 206, 3, INK)

    # --- floating hearts + sparkles
    heart(cv, 168, 224, 20, PINK_SOFT)
    heart(cv, 620, 340, 14, PINK_SOFT)
    sparkle(cv, 210, 150, 12, (255, 250, 220))
    sparkle(cv, 648, 130, 10, (255, 250, 220))
    sparkle(cv, 120, 420, 9, (255, 250, 220))

    # --- soften the vector edges, then re-crisp the fine details
    cv.blur()
    for ex in (330, 438):
        cv.circle(ex - 9, 368, 9, WHITE)
        cv.circle(ex + 8, 392, 4, WHITE)
    for (sx, sy, ex, ey) in [(316, 436, 236, 420), (316, 448, 240, 452),
                             (316, 460, 244, 482), (452, 436, 532, 420),
                             (452, 448, 528, 452), (452, 460, 524, 482)]:
        cv.thick_line(sx, sy, ex, ey, 3, (120, 100, 88))
    cv.polygon([(372, 424), (396, 424), (384, 440)], PINK)
    cv.arc(384, 438, 14, 0.15 * math.pi, 0.85 * math.pi, 4, INK)


def main():
    cv = Canvas(W, H)
    draw(cv)
    os.makedirs("/output", exist_ok=True)
    size = write_png(OUT, cv)
    print(f"wrote {OUT}: {W}x{H}, {size} bytes")
    assert size <= 1_048_576, "over the 1 MiB gate"
    print("gate OK: PNG, <=1024x1024, <=1 MiB")


if __name__ == "__main__":
    main()
