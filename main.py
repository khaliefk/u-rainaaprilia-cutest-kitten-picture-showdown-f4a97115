#!/usr/bin/env python3
"""Cutest kitten: a cream tabby in a basket reaching for a butterfly.
Drawn entirely with Pillow at 2x supersample, downscaled to 1024x1024.
Deterministic: fixed seed, no network, no fonts needed.
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter

S = 2  # supersample factor
W = 1024 * S
H = 1024 * S
random.seed(20261202)


def sc(v):
    return v * S


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def ellipse(d, box, **kw):
    d.ellipse([sc(box[0]), sc(box[1]), sc(box[2]), sc(box[3])], **kw)


def circle(d, cx, cy, r, **kw):
    ellipse(d, (cx - r, cy - r, cx + r, cy + r), **kw)


# ---------------------------------------------------------------- background
def make_background():
    # vertical warm gradient: peach top -> cream mid -> soft rose bottom
    top = (255, 214, 170)
    mid = (255, 236, 205)
    bot = (250, 205, 190)
    img = Image.new("RGB", (W, H), mid)
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        if t < 0.55:
            c = lerp(top, mid, t / 0.55)
        else:
            c = lerp(mid, bot, (t - 0.55) / 0.45)
        d.line([(0, y), (W, y)], fill=c)

    # golden glow upper left
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    circle(gd, 300, 220, 420, fill=(255, 225, 150, 110))
    circle(gd, 760, 180, 300, fill=(255, 200, 170, 60))
    glow = glow.filter(ImageFilter.GaussianBlur(sc(60)))
    img = Image.alpha_composite(img.convert("RGBA"), glow)

    # bokeh
    bokeh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bokeh)
    for _ in range(46):
        x = random.uniform(20, 1004)
        y = random.uniform(20, 720)
        r = random.uniform(10, 54)
        a = random.randint(14, 48)
        warm = random.choice([(255, 255, 255), (255, 230, 180), (255, 205, 190)])
        circle(bd, x, y, r, fill=warm + (a,))
    bokeh = bokeh.filter(ImageFilter.GaussianBlur(sc(11)))
    img = Image.alpha_composite(img, bokeh)
    return img


# ---------------------------------------------------------------- helpers
def fluffy_blob(draw, cx, cy, rx, ry, color, n=72, jitter=4):
    """Ellipse with a gentle fluffy edge: small overlapping circles."""
    ellipse(draw, (cx - rx, cy - ry, cx + rx, cy + ry), fill=color)
    for i in range(n):
        ang = 2 * math.pi * i / n
        rr = random.uniform(0.97, 1.0)
        x = cx + math.cos(ang) * rx * rr
        y = cy + math.sin(ang) * ry * rr
        r = (rx + ry) / 2 * random.uniform(0.03, 0.055)
        x += random.uniform(-jitter, jitter) * 0.3
        y += random.uniform(-jitter, jitter) * 0.3
        circle(draw, x, y, r, fill=color)


def fur_strokes(base, cx, cy, rx, ry, color, count, length=16, arc=None):
    """Short soft strokes following the blob edge, for fur texture."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(count):
        ang = random.uniform(0, 2 * math.pi)
        if arc is not None:
            ang = random.uniform(arc[0], arc[1])
        rr = random.uniform(0.80, 0.99)
        x = cx + math.cos(ang) * rx * rr
        y = cy + math.sin(ang) * ry * rr
        dx = math.cos(ang) * length * random.uniform(0.6, 1.3)
        dy = math.sin(ang) * length * random.uniform(0.6, 1.3) + 3
        a = random.randint(16, 42)
        d.line([(sc(x), sc(y)), (sc(x + dx), sc(y + dy))],
               fill=color + (a,), width=max(1, sc(3)))
    layer = layer.filter(ImageFilter.GaussianBlur(sc(1)))
    return Image.alpha_composite(base, layer)


def heart(draw, cx, cy, s, color):
    # two lobes + triangle
    circle(draw, cx - s * 0.42, cy - s * 0.18, s * 0.46, fill=color)
    circle(draw, cx + s * 0.42, cy - s * 0.18, s * 0.46, fill=color)
    draw.polygon([(sc(cx - s * 0.86), sc(cy - s * 0.05)),
                  (sc(cx + s * 0.86), sc(cy - s * 0.05)),
                  (sc(cx), sc(cy + s * 0.95))], fill=color)


def sparkle(draw, cx, cy, s, color):
    draw.polygon([(sc(cx), sc(cy - s)), (sc(cx + s * 0.22), sc(cy - s * 0.22)),
                  (sc(cx + s), sc(cy)), (sc(cx + s * 0.22), sc(cy + s * 0.22)),
                  (sc(cx), sc(cy + s)), (sc(cx - s * 0.22), sc(cy + s * 0.22)),
                  (sc(cx - s), sc(cy)), (sc(cx - s * 0.22), sc(cy - s * 0.22))],
                 fill=color)


# ---------------------------------------------------------------- scene
def draw():
    img = make_background()
    d = ImageDraw.Draw(img)

    cream = (255, 243, 222)
    cream_shadow = (246, 214, 180)
    ginger = (244, 165, 92)
    ginger_dark = (222, 128, 62)
    pink = (255, 158, 170)
    pink_deep = (244, 114, 140)
    brown = (92, 58, 40)

    # ---- cushion / blanket base
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    ellipse(sd, (190, 800, 840, 920), fill=(160, 90, 70, 90))
    shadow = shadow.filter(ImageFilter.GaussianBlur(sc(18)))
    img = Image.alpha_composite(img, shadow)
    d = ImageDraw.Draw(img)

    basket = (201, 136, 90)
    basket_dark = (170, 108, 68)
    basket_light = (226, 168, 116)

    # ---- tail curling up behind the basket, right side
    tail = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    td = ImageDraw.Draw(tail)
    pts = []
    for i in range(41):
        t = i / 40
        x = 745 + math.sin(t * 2.4) * 55 + t * 95
        y = 800 - t * 190
        pts.append((x, y))
    for (x, y) in pts:
        circle(td, x, y, 27, fill=ginger + (255,))
    for (x, y) in pts[8::9]:
        circle(td, x, y, 27, outline=ginger_dark + (150,), width=sc(8))
    circle(td, pts[-1][0], pts[-1][1], 26, fill=cream + (255,))
    circle(td, pts[-3][0], pts[-3][1], 26, fill=cream + (255,))
    img = Image.alpha_composite(img, tail)
    d = ImageDraw.Draw(img)

    # ---- body (small chest above the basket rim)
    fluffy_blob(d, 512, 640, 165, 125, cream)
    ellipse(d, (440, 600, 585, 720), fill=(255, 250, 238))  # chest bib

    # ---- head
    hx, hy = 500, 425
    # ears: triangles with a softly cut tip, well above the head line
    d.polygon([(sc(300), sc(350)), (sc(322), sc(205)), (sc(338), sc(182)),
               (sc(356), sc(188)), (sc(460), sc(282))], fill=ginger)
    d.polygon([(sc(700), sc(350)), (sc(678), sc(205)), (sc(662), sc(182)),
               (sc(644), sc(188)), (sc(540), sc(282))], fill=ginger)
    d.polygon([(sc(338), sc(326)), (sc(352), sc(232)), (sc(362), sc(220)),
               (sc(372), sc(226)), (sc(428), sc(292))], fill=pink)
    d.polygon([(sc(662), sc(326)), (sc(648), sc(232)), (sc(638), sc(220)),
               (sc(628), sc(226)), (sc(572), sc(292))], fill=pink)
    # inner-ear white tufts
    for (tx, flip) in [(368, -1), (632, 1)]:
        for k in range(3):
            d.line([(sc(tx), sc(300 - k * 8)), (sc(tx + flip * (16 + k * 6)), sc(262 - k * 14))],
                   fill=(255, 240, 235), width=sc(4))
    # ear tip tufts (short)
    d.line([(sc(330), sc(182)), (sc(322), sc(160))], fill=ginger_dark, width=sc(4))
    d.line([(sc(670), sc(182)), (sc(678), sc(160))], fill=ginger_dark, width=sc(4))

    fluffy_blob(d, hx, hy, 212, 182, cream, n=48)
    # ginger patches, softened then clipped to the head
    patch = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pd = ImageDraw.Draw(patch)
    ellipse(pd, (hx - 212, hy - 188, hx + 26, hy - 36), fill=ginger + (255,))
    ellipse(pd, (hx + 118, hy - 184, hx + 212, hy - 78), fill=ginger + (255,))
    patch = patch.filter(ImageFilter.GaussianBlur(sc(5)))
    mask = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(mask)
    ellipse(md, (hx - 212, hy - 182, hx + 212, hy + 182), fill=255)
    img.paste(Image.alpha_composite(img, patch), (0, 0), mask)
    d = ImageDraw.Draw(img)
    # soft shading: warm shadow lower right, light upper left
    shade = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    shd = ImageDraw.Draw(shade)
    ellipse(shd, (hx + 60, hy + 40, hx + 230, hy + 200), fill=(240, 190, 150, 70))
    ellipse(shd, (hx - 220, hy - 200, hx - 40, hy - 40), fill=(255, 255, 255, 60))
    shade = shade.filter(ImageFilter.GaussianBlur(sc(24)))
    clipped = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    clipped.paste(shade, (0, 0), mask)
    img = Image.alpha_composite(img, clipped)
    d = ImageDraw.Draw(img)
    # cheeks stay smooth: no extra bumps

    # ---- basket front (over the lower body)
    d.polygon([(sc(252), sc(708)), (sc(778), sc(708)),
               (sc(738), sc(888)), (sc(292), sc(888))], fill=basket)
    ellipse(d, (292, 828, 738, 908), fill=basket)
    # soft weave: staggered short ribs between horizontal bands
    weave = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    wd2 = ImageDraw.Draw(weave)
    for row, y in enumerate(range(736, 884, 34)):
        wd2.line([(sc(264), sc(y)), (sc(766), sc(y))],
                 fill=basket_dark + (120,), width=sc(6))
        offset = 22 if row % 2 else 0
        for x in range(292 + offset, 750, 52):
            wd2.line([(sc(x), sc(y - 14)), (sc(x - 4), sc(y + 16))],
                     fill=basket_light + (110,), width=sc(7))
    basket_mask = Image.new("L", (W, H), 0)
    bmd = ImageDraw.Draw(basket_mask)
    bmd.polygon([(sc(252), sc(708)), (sc(778), sc(708)),
                 (sc(738), sc(888)), (sc(292), sc(888))], fill=255)
    ellipse(bmd, (292, 828, 738, 908), fill=255)
    weave_clipped = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    weave_clipped.paste(weave, (0, 0), basket_mask)
    img = Image.alpha_composite(img, weave_clipped)
    d = ImageDraw.Draw(img)
    # rim
    ellipse(d, (240, 680, 790, 740), fill=basket_light)
    ellipse(d, (262, 690, 768, 730), fill=(246, 214, 178))
    # pink blanket draped over the front-left rim
    d.polygon([(sc(268), sc(706)), (sc(430), sc(706)), (sc(420), sc(812)),
               (sc(280), sc(812))], fill=(250, 183, 195))
    for x in range(292, 420, 26):
        circle(d, x, 812, 13, fill=(250, 183, 195))
    d.line([(sc(280), sc(736)), (sc(424), sc(736))], fill=(238, 150, 168), width=sc(5))
    d.line([(sc(282), sc(778)), (sc(422), sc(778))], fill=(238, 150, 168), width=sc(5))
    heart(d, 350, 758, 13, (255, 240, 244))

    # resting paw hanging over the front rim, pads facing the viewer
    ellipse(d, (462, 706, 546, 806), fill=cream_shadow)
    ellipse(d, (458, 698, 542, 800), fill=cream, outline=cream_shadow, width=sc(3))
    ellipse(d, (480, 744, 520, 778), fill=pink)
    for dx in (-22, 0, 22):
        circle(d, 500 + dx, 736, 9, fill=pink)

    # forehead stripes (short, soft, only on the ginger cap)
    for dx, ln in [(-120, 34), (-78, 42), (-36, 46)]:
        d.line([(sc(hx + dx), sc(hy - 160)), (sc(hx + dx * 0.94), sc(hy - 160 + ln))],
               fill=ginger_dark, width=sc(8))

    # blush
    blush = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd2 = ImageDraw.Draw(blush)
    ellipse(bd2, (hx - 195, hy + 55, hx - 105, hy + 105), fill=(255, 150, 160, 110))
    ellipse(bd2, (hx + 105, hy + 55, hx + 195, hy + 105), fill=(255, 150, 160, 110))
    blush = blush.filter(ImageFilter.GaussianBlur(sc(10)))
    img = Image.alpha_composite(img, blush)
    d = ImageDraw.Draw(img)

    # ---- eyes: huge, glossy, looking up-right toward butterfly
    for ex in (hx - 88, hx + 88):
        ey = hy - 8
        # eye white glow rim
        ellipse(d, (ex - 46, ey - 56, ex + 46, ey + 56), fill=(70, 44, 34))
        ellipse(d, (ex - 42, ey - 52, ex + 42, ey + 52), fill=(38, 26, 24))
        # iris gradient feel: teal-brown lower glow
        ellipse(d, (ex - 34, ey - 6, ex + 34, ey + 48), fill=(96, 140, 120))
        ellipse(d, (ex - 34, ey - 6, ex + 34, ey + 48), outline=(38, 26, 24), width=sc(3))
        circle(d, ex + 9, ey + 6, 17, fill=(20, 14, 12))  # pupil gazes up-right
        # highlights
        circle(d, ex - 12, ey - 26, 15, fill=(255, 255, 255))
        circle(d, ex + 16, ey + 20, 7, fill=(255, 255, 255))
        circle(d, ex - 22, ey + 8, 5, fill=(255, 240, 210))
        # upper lash line + flick
        d.arc([sc(ex - 48), sc(ey - 60), sc(ex + 48), sc(ey + 40)],
              start=180, end=360, fill=brown, width=sc(7))
        side = -1 if ex < hx else 1
        d.line([(sc(ex + side * 44), sc(ey - 28)), (sc(ex + side * 60), sc(ey - 40))],
               fill=brown, width=sc(6))

    # brows: tiny soft arcs raised in wonder
    for ex in (hx - 88, hx + 88):
        d.arc([sc(ex - 34), sc(hy - 105), sc(ex + 34), sc(hy - 62)],
              start=200, end=340, fill=ginger_dark, width=sc(5))

    # ---- nose + mouth (small open wonder)
    ellipse(d, (hx - 20, hy + 58, hx + 20, hy + 82), fill=pink_deep)
    d.line([(sc(hx - 18), sc(hy + 68)), (sc(hx + 18), sc(hy + 68))],
           fill=(255, 205, 215), width=sc(4))
    # mouth: tiny o with tongue
    ellipse(d, (hx - 17, hy + 88, hx + 17, hy + 122), fill=(140, 70, 70))
    ellipse(d, (hx - 12, hy + 104, hx + 12, hy + 122), fill=pink)
    # chin fluff
    circle(d, hx, hy + 150, 34, fill=cream)

    # whiskers
    for side in (-1, 1):
        for i, dy in enumerate((-6, 10, 26)):
            x0 = hx + side * 120
            y0 = hy + 66 + dy
            x1 = hx + side * 250
            y1 = y0 + (i - 1) * 14 - 6
            d.line([(sc(x0), sc(y0)), (sc((x0 + x1) / 2), sc(y0 - 4)), (sc(x1), sc(y1))],
                   fill=(255, 255, 255), width=sc(4))
            d.line([(sc(x0), sc(y0 + 2)), (sc(x1), sc(y1 + 2))],
                   fill=(220, 190, 170), width=sc(2))

    # fur texture: edge only, faint
    img = fur_strokes(img, hx, hy, 212, 182, cream_shadow, 80, length=12)
    img = fur_strokes(img, hx, hy - 60, 200, 120, ginger_dark, 36, length=10,
                      arc=(math.pi * 1.05, math.pi * 1.95))
    d = ImageDraw.Draw(img)

    # ---- raised paw reaching for the butterfly (drawn last, in front)
    # tapered arm: overlapping circles along a gentle curve
    for i in range(21):
        t = i / 20
        ax = 648 + t * 92 + math.sin(t * math.pi) * 14
        ay = 645 - t * 225
        ar = 34 - t * 6
        circle(d, ax, ay, ar, fill=cream)
    # arm stays clean cream
    # paw with pads facing the viewer
    circle(d, 744, 398, 37, fill=cream)
    ellipse(d, (724, 384, 764, 416), fill=pink)
    for dx in (-24, 0, 24):
        circle(d, 744 + dx, 372, 10, fill=pink)
    # toe separations
    for dx in (-12, 12):
        d.line([(sc(744 + dx), sc(366)), (sc(744 + dx), sc(382))],
               fill=cream_shadow, width=sc(3))

    # ---- pink bow on the right ear
    bowx, bowy = 655, 235
    d.polygon([(sc(bowx), sc(bowy)), (sc(bowx - 44), sc(bowy - 24)),
               (sc(bowx - 44), sc(bowy + 24))], fill=pink_deep)
    d.polygon([(sc(bowx), sc(bowy)), (sc(bowx + 44), sc(bowy - 24)),
               (sc(bowx + 44), sc(bowy + 24))], fill=pink_deep)
    circle(d, bowx, bowy, 13, fill=(255, 130, 155))
    circle(d, bowx - 26, bowy - 6, 5, fill=(255, 200, 212))
    circle(d, bowx + 26, bowy - 6, 5, fill=(255, 200, 212))

    # ---- butterfly above the raised paw
    bx, by = 805, 295
    wing = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    wd = ImageDraw.Draw(wing)
    ellipse(wd, (bx - 58, by - 42, bx - 4, by + 6), fill=(255, 170, 200, 235))
    ellipse(wd, (bx + 4, by - 42, bx + 58, by + 6), fill=(255, 170, 200, 235))
    ellipse(wd, (bx - 44, by + 2, bx - 4, by + 38), fill=(255, 205, 225, 235))
    ellipse(wd, (bx + 4, by + 2, bx + 44, by + 38), fill=(255, 205, 225, 235))
    circle(wd, bx - 30, by - 18, 8, fill=(255, 255, 255, 220))
    circle(wd, bx + 30, by - 18, 8, fill=(255, 255, 255, 220))
    img = Image.alpha_composite(img, wing)
    d = ImageDraw.Draw(img)
    ellipse(d, (bx - 7, by - 26, bx + 7, by + 30), fill=brown)
    circle(d, bx, by - 30, 9, fill=brown)
    d.line([(sc(bx - 3), sc(by - 36)), (sc(bx - 20), sc(by - 56))], fill=brown, width=sc(3))
    d.line([(sc(bx + 3), sc(by - 36)), (sc(bx + 20), sc(by - 56))], fill=brown, width=sc(3))
    circle(d, bx - 21, by - 57, 4, fill=pink_deep)
    circle(d, bx + 21, by - 57, 4, fill=pink_deep)
    # dotted flight trail from paw to butterfly
    for i in range(6):
        t = i / 6
        x = 765 + t * 28
        y = 375 - t * 55 + math.sin(t * 9) * 8
        circle(d, x, y, 4 - t * 1.5, fill=(255, 190, 170))

    # ---- yarn ball bottom-left
    yx, yy = 210, 830
    circle(d, yx, yy, 62, fill=(240, 130, 150))
    for k in range(7):
        off = -42 + k * 14
        d.arc([sc(yx - 60), sc(yy - 60 + abs(off) * 0.4), sc(yx + 60), sc(yy + 60 - abs(off) * 0.4)],
              start=200 + k * 8, end=340 - k * 8, fill=(200, 82, 108), width=sc(5))
        d.arc([sc(yx - 58), sc(yy - 58), sc(yx + 58), sc(yy + 58)],
              start=20 + k * 22, end=140 + k * 22, fill=(210, 95, 120), width=sc(4))
    ellipse(d, (yx - 30, yy - 42, yx - 4, yy - 22), fill=(252, 175, 188))
    # loose string curling toward basket
    pts = [(yx + 40 + i * 9, yy + 34 + math.sin(i * 0.9) * 12) for i in range(14)]
    d.line([(sc(x), sc(y)) for x, y in pts], fill=(240, 130, 150), width=sc(5))

    # ---- floating hearts + sparkles
    deco = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dd = ImageDraw.Draw(deco)
    heart(dd, 180, 300, 26, (255, 140, 165, 200))
    heart(dd, 845, 520, 20, (255, 140, 165, 180))
    heart(dd, 140, 520, 16, (255, 170, 185, 170))
    sparkle(dd, 250, 170, 18, (255, 215, 120, 220))
    sparkle(dd, 880, 240, 15, (255, 215, 120, 210))
    sparkle(dd, 800, 620, 13, (255, 230, 160, 200))
    img = Image.alpha_composite(img, deco)

    # warm vignette
    vig = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    vd = ImageDraw.Draw(vig)
    ellipse(vd, (-220, -220, 1244, 1244), outline=(180, 100, 70, 70), width=sc(160))
    vig = vig.filter(ImageFilter.GaussianBlur(sc(80)))
    img = Image.alpha_composite(img, vig)

    img = img.convert("RGB").resize((1024, 1024), Image.LANCZOS)
    return img


def main():
    img = draw()
    out = "/output/entry.png"
    try:
        os.makedirs("/output", exist_ok=True)
        img.save(out, "PNG", optimize=True)
    except OSError:
        out = "entry.png"
        img.save(out, "PNG", optimize=True)
    # also keep a copy next to the script for local judging
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "entry.png")
    img.save(here, "PNG", optimize=True)
    print(f"wrote {out} and {here}: {img.size[0]}x{img.size[1]}")


if __name__ == "__main__":
    main()
