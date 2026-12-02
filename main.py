#!/usr/bin/env python3
"""Cutest kitten in a basket, drawn with a hand-rolled stdlib rasterizer.

No third-party packages: pixels live in a bytearray, shapes are scanline
filled, the scene is rendered at 2x and box-downscaled to 1024x1024, and
the PNG is encoded manually with zlib + struct. Deterministic output.
"""

import binascii
import math
import os
import random
import struct
import zlib

S = 2                      # supersample factor
W = 1024 * S
H = 1024 * S
buf = bytearray(W * H * 3)
rng = random.Random(20261202)


# ---------------------------------------------------------------- helpers

def _clamp255(v):
    return 0 if v < 0 else 255 if v > 255 else int(v)


def mix(c1, c2, t):
    return (c1[0] + (c2[0] - c1[0]) * t,
            c1[1] + (c2[1] - c1[1]) * t,
            c1[2] + (c2[2] - c1[2]) * t)


def hspan(y, x0, x1, color, alpha=255):
    """Fill one horizontal run on row y (supersampled coords)."""
    if y < 0 or y >= H:
        return
    if x0 < 0:
        x0 = 0
    if x1 >= W:
        x1 = W - 1
    if x1 < x0:
        return
    r, g, b = _clamp255(color[0]), _clamp255(color[1]), _clamp255(color[2])
    i = (y * W + x0) * 3
    n = x1 - x0 + 1
    if alpha >= 255:
        buf[i:i + n * 3] = bytes((r, g, b)) * n
    elif alpha > 0:
        a = alpha / 255.0
        ia = 1.0 - a
        for k in range(i, i + n * 3, 3):
            buf[k] = int(buf[k] * ia + r * a)
            buf[k + 1] = int(buf[k + 1] * ia + g * a)
            buf[k + 2] = int(buf[k + 2] * ia + b * a)


def _row_span(cx, cy, rx, ry, y):
    """x-range of ellipse (cx,cy,rx,ry) on row y, or None."""
    dy = (y - cy) / ry
    if dy < -1.0 or dy > 1.0:
        return None
    dx = rx * math.sqrt(1.0 - dy * dy)
    return int(math.ceil(cx - dx)), int(math.floor(cx + dx))


def ellipse(cx, cy, rx, ry, color, alpha=255, clip=None, grad=None):
    """Filled ellipse in 1024-space. grad=(top_color, bottom_color)."""
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    y0 = int(math.floor(cy - ry))
    y1 = int(math.ceil(cy + ry))
    for y in range(y0, y1 + 1):
        span = _row_span(cx, cy, rx, ry, y)
        if span is None:
            continue
        x0, x1 = span
        if clip is not None:
            cs = _row_span(clip[0] * S, clip[1] * S, clip[2] * S, clip[3] * S, y)
            if cs is None:
                continue
            x0 = max(x0, cs[0])
            x1 = min(x1, cs[1])
            if x1 < x0:
                continue
        col = color
        if grad is not None:
            t = (y - (cy - ry)) / (2.0 * ry)
            col = mix(grad[0], grad[1], t)
        hspan(y, x0, x1, col, alpha)


def soft_ellipse(cx, cy, rx, ry, color, amax, power=1.6):
    """Ellipse whose alpha falls off toward the rim (glows, shadows)."""
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    y0 = max(0, int(math.floor(cy - ry)))
    y1 = min(H - 1, int(math.ceil(cy + ry)))
    r, g, b = color
    for y in range(y0, y1 + 1):
        span = _row_span(cx, cy, rx, ry, y)
        if span is None:
            continue
        dy2 = ((y - cy) / ry) ** 2
        base = y * W * 3
        for x in range(span[0], span[1] + 1):
            if x < 0 or x >= W:
                continue
            d2 = ((x - cx) / rx) ** 2 + dy2
            if d2 >= 1.0:
                continue
            a = amax * (1.0 - d2) ** power
            if a < 1.0:
                continue
            af = a / 255.0
            ia = 1.0 - af
            i = base + x * 3
            buf[i] = int(buf[i] * ia + r * af)
            buf[i + 1] = int(buf[i + 1] * ia + g * af)
            buf[i + 2] = int(buf[i + 2] * ia + b * af)


def polygon(points, color, alpha=255):
    """Scanline even-odd polygon fill (1024-space points)."""
    pts = [(x * S, y * S) for x, y in points]
    ys = [p[1] for p in pts]
    y0 = int(math.floor(min(ys)))
    y1 = int(math.ceil(max(ys)))
    n = len(pts)
    for y in range(y0, y1 + 1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            x1, yy1 = pts[i]
            x2, yy2 = pts[(i + 1) % n]
            if (yy1 <= yc < yy2) or (yy2 <= yc < yy1):
                xs.append(x1 + (yc - yy1) * (x2 - x1) / (yy2 - yy1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            hspan(y, int(math.ceil(xs[i])), int(math.floor(xs[i + 1])), color, alpha)


def capsule(x1, y1, x2, y2, r, color, alpha=255):
    """Thick line segment: stamp circles along it."""
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(1, int(dist / max(1.0, r * 0.35)))
    for i in range(steps + 1):
        t = i / steps
        ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, r, color, alpha)


def polyline(points, r, color, alpha=255):
    for i in range(len(points) - 1):
        capsule(points[i][0], points[i][1], points[i + 1][0], points[i + 1][1],
                r, color, alpha)


def arc(cx, cy, rx, ry, a0, a1, r, color, alpha=255):
    steps = max(4, int(abs(a1 - a0) * max(rx, ry) / 3.0))
    pts = []
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    polyline(pts, r, color, alpha)


def heart(cx, cy, size, color, alpha=255):
    pts = []
    for i in range(40):
        t = 2.0 * math.pi * i / 40.0
        x = 16.0 * math.sin(t) ** 3
        y = (13.0 * math.cos(t) - 5.0 * math.cos(2 * t)
             - 2.0 * math.cos(3 * t) - math.cos(4 * t))
        pts.append((cx + x * size / 16.0, cy - y * size / 16.0))
    polygon(pts, color, alpha)


def sparkle(cx, cy, r, color, alpha=255):
    pts = []
    for i in range(8):
        ang = math.pi * i / 4.0
        rad = r if i % 2 == 0 else r * 0.20
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    polygon(pts, color, alpha)


def box_blur_region(x0, y0, x1, y1, radius):
    """Separable sliding-window box blur over a region (1024-space)."""
    x0, y0, x1, y1 = x0 * S, y0 * S, x1 * S, y1 * S
    x0 = max(0, x0)
    y0 = max(0, y0)
    x1 = min(W - 1, x1)
    y1 = min(H - 1, y1)
    rad = max(1, radius * S)
    win = 2 * rad + 1
    tmp = bytearray(buf)
    # horizontal pass
    for y in range(y0, y1 + 1):
        base = y * W * 3
        sr = sg = sb = 0
        for x in range(x0 - rad, x0 + rad + 1):
            xx = min(x1, max(x0, x))
            i = base + xx * 3
            sr += buf[i]
            sg += buf[i + 1]
            sb += buf[i + 2]
        for x in range(x0, x1 + 1):
            i = base + x * 3
            tmp[i] = sr // win
            tmp[i + 1] = sg // win
            tmp[i + 2] = sb // win
            xo = min(x1, max(x0, x - rad))
            xn = min(x1, max(x0, x + rad + 1))
            io = base + xo * 3
            inew = base + xn * 3
            sr += buf[inew] - buf[io]
            sg += buf[inew + 1] - buf[io + 1]
            sb += buf[inew + 2] - buf[io + 2]
    # vertical pass
    for x in range(x0, x1 + 1):
        sr = sg = sb = 0
        for y in range(y0 - rad, y0 + rad + 1):
            yy = min(y1, max(y0, y))
            i = (yy * W + x) * 3
            sr += tmp[i]
            sg += tmp[i + 1]
            sb += tmp[i + 2]
        for y in range(y0, y1 + 1):
            i = (y * W + x) * 3
            buf[i] = sr // win
            buf[i + 1] = sg // win
            buf[i + 2] = sb // win
            yo = min(y1, max(y0, y - rad))
            yn = min(y1, max(y0, y + rad + 1))
            io = (yo * W + x) * 3
            inew = (yn * W + x) * 3
            sr += tmp[inew] - tmp[io]
            sg += tmp[inew + 1] - tmp[io + 1]
            sb += tmp[inew + 2] - tmp[io + 2]


def vgradient(top, mid, bottom):
    """Three-stop vertical gradient over the whole canvas."""
    for y in range(H):
        t = y / (H - 1)
        col = mix(top, mid, t * 2.0) if t < 0.5 else mix(mid, bottom, (t - 0.5) * 2.0)
        hspan(y, 0, W - 1, col)


# ---------------------------------------------------------------- palette

CREAM_HI = (253, 246, 231)
CREAM = (247, 236, 217)
CREAM_LO = (238, 216, 182)
GINGER = (237, 165, 92)
GINGER_DK = (201, 122, 54)
PINK = (242, 125, 155)
PINK_SOFT = (246, 168, 189)
PINK_DEEP = (233, 122, 151)
BASKET = (176, 122, 69)
BASKET_DK = (140, 92, 47)
BASKET_LT = (205, 155, 96)
INK = (42, 26, 18)
TEAL_IRIS = (63, 125, 107)


# ---------------------------------------------------------------- scene

def background():
    vgradient((111, 143, 140), (84, 117, 120), (36, 52, 62))
    # warm glow behind the kitten
    soft_ellipse(505, 430, 430, 400, (240, 224, 178), 120, power=1.4)
    soft_ellipse(505, 430, 250, 230, (250, 238, 200), 90, power=1.4)
    # bokeh
    spots = [(120, 180, 55), (210, 420, 70), (90, 640, 48), (880, 150, 60),
             (930, 430, 75), (860, 700, 52), (640, 90, 40), (330, 80, 36),
             (150, 830, 42), (920, 830, 46)]
    for x, y, r in spots:
        soft_ellipse(x, y, r, r, (215, 232, 222), 42, power=1.2)
    # ground shadow, softened with a real box blur
    ellipse(515, 892, 335, 52, (16, 26, 32), alpha=150)
    box_blur_region(150, 820, 880, 960, 7)


def tail():
    # curving up behind the basket on the right
    pts = []
    for i in range(21):
        t = i / 20.0
        x = (1 - t) ** 2 * 745 + 2 * (1 - t) * t * 905 + t * t * 880
        y = (1 - t) ** 2 * 815 + 2 * (1 - t) * t * 745 + t * t * 598
        pts.append((x, y))
    polyline(pts, 25, (60, 74, 76), alpha=90)          # soft edge shade
    polyline(pts, 23, GINGER)
    # stripes across the tail
    for t in (0.22, 0.42, 0.62, 0.80):
        i = int(t * 20)
        x, y = pts[i]
        capsule(x - 16, y + 8, x + 14, y - 10, 5, GINGER_DK, alpha=170)
    ellipse(880, 598, 24, 24, CREAM_HI)               # cream tip
    ellipse(872, 590, 10, 10, (255, 252, 244))


def ears():
    # left ear
    polygon([(312, 318), (352, 168), (438, 278)], GINGER)
    polygon([(338, 292), (358, 205), (408, 272)], PINK_SOFT)
    polygon([(350, 282), (362, 228), (392, 268)], (255, 255, 255), alpha=200)
    # right ear
    polygon([(580, 278), (662, 162), (702, 312)], GINGER)
    polygon([(606, 272), (656, 200), (678, 290)], PINK_SOFT)
    polygon([(624, 266), (654, 222), (664, 278)], (255, 255, 255), alpha=200)


def head():
    cx, cy, rx, ry = 502, 432, 238, 198
    # drop shadow onto the body
    soft_ellipse(cx + 10, cy + 26, rx, ry, (70, 60, 40), 70, power=1.8)
    # fluffy scalloped rim, kept subtle
    for i in range(44):
        a = 2.0 * math.pi * i / 44.0
        fx = cx + rx * 0.975 * math.cos(a)
        fy = cy + ry * 0.975 * math.sin(a)
        ellipse(fx, fy, 10, 10, CREAM)
    ellipse(cx, cy, rx, ry, CREAM, grad=(CREAM_HI, CREAM_LO))
    # ginger patches, clipped to the head; two overlapping blobs
    # so the lower edge of the big patch curves instead of ruling straight
    clip = (cx, cy, rx, ry)
    ellipse(415, 288, 128, 80, GINGER, clip=clip,
            grad=((245, 180, 110), (232, 152, 78)))
    ellipse(355, 322, 58, 44, GINGER, clip=clip)
    ellipse(656, 322, 48, 36, GINGER, clip=clip)
    # feather the patch's lower edge into the cream fur
    soft_ellipse(410, 362, 115, 24, CREAM, 55, power=1.5)
    # forehead stripes
    for sx in (392, 420, 448):
        capsule(sx, 268, sx + 2, 296, 3.5, GINGER_DK, alpha=180)
    # chin shadow
    soft_ellipse(cx, cy + 150, 150, 55, (214, 186, 145), 90, power=1.6)
    fur_texture(cx, cy, rx, ry, 260)


def fur_texture(cx, cy, rx, ry, count):
    for _ in range(count):
        a = rng.uniform(0, 2.0 * math.pi)
        d = math.sqrt(rng.uniform(0.05, 0.92))
        x = cx + rx * d * math.cos(a)
        y = cy + ry * d * math.sin(a)
        ln = rng.uniform(5, 11)
        ang = rng.uniform(-0.5, 0.5) + math.pi / 2.0
        col = (226, 205, 168) if rng.random() < 0.6 else (214, 190, 150)
        capsule(x, y, x + ln * math.cos(ang), y + ln * math.sin(ang),
                1.1, col, alpha=rng.randint(28, 60))


def face():
    # brows
    arc(415, 352, 34, 20, math.pi * 1.12, math.pi * 1.88, 3, GINGER_DK, alpha=200)
    arc(602, 352, 34, 20, math.pi * 1.12, math.pi * 1.88, 3, GINGER_DK, alpha=200)
    for cx in (415, 602):
        cy = 422
        ellipse(cx, cy, 54, 64, INK)
        ellipse(cx, cy + 20, 40, 36, TEAL_IRIS)
        ellipse(cx, cy + 12, 25, 31, (12, 10, 10))
        ellipse(cx - 15, cy - 24, 15, 15, (255, 255, 255))
        ellipse(cx + 13, cy + 18, 6, 6, (255, 255, 255))
        ellipse(cx + 18, cy - 6, 4, 4, (255, 255, 255), alpha=220)
        # eyelash flick on the outer corner
        side = -1 if cx < 512 else 1
        capsule(cx + side * 50, cy - 32, cx + side * 62, cy - 40, 3, INK)
    # nose and open "o" mouth
    ellipse(508, 498, 18, 10, PINK)
    capsule(497, 498, 519, 498, 1.6, (255, 255, 255), alpha=200)
    ellipse(508, 534, 16, 18, (122, 59, 59))
    ellipse(508, 544, 10, 8, PINK)
    # blush
    soft_ellipse(342, 502, 44, 20, PINK, 110, power=1.3)
    soft_ellipse(676, 502, 44, 20, PINK, 110, power=1.3)


def whiskers():
    # drawn after the raised arm so the right set stays visible over it
    for dy in (-8, 4, 16):
        capsule(372, 488 + dy, 250, 478 + dy * 2, 1.8, (255, 255, 255), alpha=230)
        capsule(648, 488 + dy, 768, 478 + dy * 2, 1.8, (255, 255, 255), alpha=230)


def bow():
    bx, by = 652, 228
    polygon([(bx, by), (bx - 52, by - 26), (bx - 50, by + 28)], PINK_DEEP)
    polygon([(bx, by), (bx + 52, by - 26), (bx + 50, by + 28)], PINK_DEEP)
    ellipse(bx, by, 15, 15, (240, 110, 145))
    for dx, dy in ((-32, -6), (-26, 10), (32, -6), (26, 10)):
        ellipse(bx + dx, by + dy, 4, 4, (255, 255, 255), alpha=230)


def raised_arm():
    # shade pass, then the arm, then paw with toe beans;
    # the arm runs down behind the basket rim so no cap shows
    capsule(642, 705, 752, 402, 33, (196, 168, 130), alpha=120)
    capsule(636, 700, 746, 396, 30, CREAM)
    capsule(652, 660, 748, 410, 12, CREAM_HI, alpha=160)
    ellipse(754, 378, 44, 44, CREAM_HI)
    ellipse(754, 390, 17, 14, PINK)
    for dx in (-24, -8, 8, 24):
        ellipse(754 + dx, 362, 7, 7, PINK)


def torso():
    ellipse(505, 648, 195, 155, CREAM, grad=(CREAM, CREAM_LO))
    ellipse(405, 640, 70, 95, GINGER, clip=(505, 648, 195, 155), alpha=200)
    soft_ellipse(505, 720, 150, 60, (210, 180, 140), 80, power=1.6)
    fur_texture(505, 640, 170, 130, 120)


def basket():
    # body: trapezoid with a woven pattern
    polygon([(252, 706), (772, 706), (742, 888), (288, 888)], BASKET)
    # vertical shading bands
    for i in range(14):
        x = 285 + i * 34
        capsule(x, 712, x - 6, 884, 7, BASKET_LT, alpha=70)
    # horizontal weave rows, clipped to the trapezoid's slanted sides
    def side_x(y):
        t = (y - 706) / 182.0
        return 252 + 36 * t + 4, 772 - 30 * t - 4
    for row in range(6):
        y = 736 + row * 27
        xl, xr = side_x(y)
        capsule(xl, y, xr, y, 3, BASKET_DK, alpha=150)
        off = 17 if row % 2 else 0
        for i in range(13):
            x = 292 + off + i * 36
            if xl + 6 < x < xr - 6:
                capsule(x, y - 9, x, y + 9, 3.5, BASKET_DK, alpha=130)
    # bottom shade
    soft_ellipse(512, 890, 240, 40, (90, 58, 28), 110, power=1.5)
    # rim
    ellipse(512, 706, 268, 40, (222, 178, 118))
    ellipse(512, 700, 252, 32, (236, 196, 140))
    ellipse(512, 698, 230, 24, (214, 168, 108))


def front_paws():
    for cx in (488, 562):
        ellipse(cx, 702, 42, 26, CREAM_HI)
        ellipse(cx, 692, 30, 14, (255, 252, 244))
        for dx in (-14, 0, 14):
            capsule(cx + dx, 706, cx + dx, 720, 2, (190, 165, 130))
    # paw dangling over the front of the basket, with its leg stub
    capsule(640, 700, 644, 726, 20, CREAM_HI)
    ellipse(644, 750, 36, 50, CREAM_HI)
    ellipse(644, 762, 14, 12, PINK)
    for dx in (-14, 0, 14):
        ellipse(644 + dx, 742, 6, 6, PINK)


def blanket():
    polygon([(268, 706), (436, 706), (430, 812), (274, 812)], PINK_SOFT)
    for i in range(7):  # scalloped hem
        ellipse(286 + i * 22, 812, 12, 12, PINK_SOFT)
    capsule(274, 748, 432, 748, 2.5, PINK_DEEP, alpha=140)
    capsule(276, 778, 430, 778, 2.5, PINK_DEEP, alpha=140)
    heart(352, 762, 13, (255, 255, 255))


def yarn():
    cx, cy = 205, 838
    ellipse(cx + 6, cy + 10, 62, 62, (120, 60, 70), alpha=90)
    ellipse(cx, cy, 62, 62, PINK_DEEP, grad=((244, 150, 168), (222, 104, 132)))
    for a0, a1 in ((0.3, 2.4), (2.8, 4.6), (5.0, 6.6)):
        arc(cx, cy, 52, 52, a0, a1, 3, (196, 84, 110), alpha=150)
    for a0, a1 in ((1.2, 3.4), (4.0, 5.8), (6.0, 7.6)):
        arc(cx, cy, 36, 36, a0, a1, 3, (196, 84, 110), alpha=140)
    arc(cx - 6, cy + 4, 20, 20, 0.4, 3.2, 2.5, (196, 84, 110), alpha=130)
    arc(cx + 4, cy - 2, 58, 44, 3.4, 5.2, 2.5, (250, 175, 190), alpha=150)
    ellipse(cx - 22, cy - 26, 12, 9, (255, 255, 255), alpha=170)
    # loose string wiggling toward the basket
    pts = [(262, 872), (288, 858), (306, 876), (326, 856), (348, 870), (368, 860)]
    polyline(pts, 3, PINK_DEEP)


def butterfly():
    bx, by = 822, 278
    ellipse(bx - 30, by - 16, 30, 24, PINK_SOFT)
    ellipse(bx + 30, by - 16, 30, 24, PINK_SOFT)
    ellipse(bx - 24, by + 18, 22, 18, PINK_SOFT)
    ellipse(bx + 24, by + 18, 22, 18, PINK_SOFT)
    ellipse(bx - 30, by - 16, 8, 8, (255, 255, 255), alpha=220)
    ellipse(bx + 30, by - 16, 8, 8, (255, 255, 255), alpha=220)
    ellipse(bx, by + 2, 8, 26, (74, 48, 34))
    ellipse(bx, by - 24, 9, 9, (74, 48, 34))
    capsule(bx - 4, by - 30, bx - 20, by - 48, 2, (74, 48, 34))
    capsule(bx + 4, by - 30, bx + 20, by - 48, 2, (74, 48, 34))
    ellipse(bx - 21, by - 50, 4, 4, PINK_DEEP)
    ellipse(bx + 21, by - 50, 4, 4, PINK_DEEP)
    # dotted trail toward the paw
    for i, (dx, dy) in enumerate(((-38, 52), (-52, 72), (-64, 94))):
        ellipse(bx + dx, by + dy, 3.5 - i * 0.5, 3.5 - i * 0.5, PINK_SOFT, alpha=200)


def decorations():
    heart(176, 298, 26, PINK_SOFT, alpha=235)
    heart(140, 520, 15, PINK_SOFT, alpha=220)
    heart(842, 520, 17, PINK_SOFT, alpha=220)
    sparkle(256, 164, 17, (250, 214, 120))
    sparkle(888, 232, 15, (250, 214, 120))
    sparkle(802, 618, 13, (250, 214, 120))


def vignette():
    for cx, cy in ((0, 0), (1024, 0), (0, 1024), (1024, 1024)):
        soft_ellipse(cx, cy, 560, 560, (18, 30, 38), 120, power=1.3)


# ---------------------------------------------------------------- output

def downscale():
    out = bytearray(1024 * 1024 * 3)
    src = buf
    for y in range(1024):
        r0 = (2 * y) * W * 3
        r1 = (2 * y + 1) * W * 3
        o = y * 1024 * 3
        for x in range(1024):
            i0 = r0 + x * 6
            i1 = r1 + x * 6
            out[o] = (src[i0] + src[i0 + 3] + src[i1] + src[i1 + 3] + 2) // 4
            out[o + 1] = (src[i0 + 1] + src[i0 + 4] + src[i1 + 1] + src[i1 + 4] + 2) // 4
            out[o + 2] = (src[i0 + 2] + src[i0 + 5] + src[i1 + 2] + src[i1 + 5] + 2) // 4
            o += 3
    return out


def _chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data
            + struct.pack(">I", binascii.crc32(tag + data) & 0xFFFFFFFF))


def write_png(path, w, h, pixels):
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    background()
    tail()
    torso()
    ears()
    head()
    face()
    raised_arm()
    whiskers()
    bow()
    basket()
    blanket()
    front_paws()
    yarn()
    butterfly()
    decorations()
    vignette()

    pixels = downscale()
    out_path = "/output/entry.png"
    try:
        os.makedirs("/output", exist_ok=True)
        size = write_png(out_path, 1024, 1024, pixels)
    except OSError:
        out_path = "./entry.png"
        size = write_png(out_path, 1024, 1024, pixels)
    print("wrote %s (%d bytes)" % (out_path, size))


if __name__ == "__main__":
    main()
