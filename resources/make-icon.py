"""Minimal bold sneaker icon. Usage: python minimal.py preview <screenshot> <out> | apply <variant> <res_dir>"""
import math, sys, os
from PIL import Image, ImageDraw

def catmull(pts, n=16):
    out = []
    L = len(pts)
    for i in range(L):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % L], pts[(i + 2) % L]
        for k in range(n):
            t = k / n; t2 = t * t; t3 = t2 * t
            out.append(tuple(0.5 * (2 * p1[j] + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in range(2)))
    return out

SS = 4
VIOLET, TEAL, NAVY = (124, 77, 255), (24, 212, 196), (20, 24, 44)

UPPER = [(2, -7), (0, -15), (1, -23), (4, -28), (9, -28.5), (13, -24.5), (18, -25), (21, -30.5), (25, -31.5),
         (27.5, -28.5), (33, -22), (41, -17), (50, -14), (57, -12.5), (61, -10), (62, -7.5), (58, -6.8),
         (45, -6.8), (25, -6.8), (8, -6.8)]
SOLE = [(-1, -6), (40, -6), (62, -6), (64.5, -5), (64.5, -2.5), (61.5, 0), (32, 0), (3, 0), (-0.5, -2)]

def T(pts, s=0.72, ang=10, piv=(62, 0), ox=33.5, oy=66.5):
    a = math.radians(ang); ca, sa = math.cos(a), math.sin(a)
    return [(ox + s * ((x - piv[0]) * ca - (y - piv[1]) * sa + piv[0]),
             oy + s * ((x - piv[0]) * sa + (y - piv[1]) * ca + piv[1])) for x, y in pts]

def layers(size):
    """Return (shape_mask, cutout_mask) at size px for 108-unit canvas."""
    b = size * SS; k = b / 108
    sh = Image.new("L", (b, b), 0); cu = Image.new("L", (b, b), 0)
    ds, dc = ImageDraw.Draw(sh), ImageDraw.Draw(cu)
    P = lambda pts: [(x * k, y * k) for x, y in pts]
    def line(d, pts, w):
        pts = P(pts); d.line(pts, fill=255, width=round(w * k), joint="curve")
        for p in (pts[0], pts[-1]):
            r = w * k / 2; d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=255)
    ds.polygon(P(T(catmull(UPPER))), fill=255)
    ds.polygon(P(T(catmull(SOLE, 8))), fill=255)
    for y, x0, x1 in [(42, 26, 33), (48.5, 23, 32), (55, 26, 32)]:   # speed lines
        line(ds, [(x0, y), (x1, y)], 3.0)
    line(dc, T([(3, -6.6), (60, -6.6)]), 1.8)                          # sole gap
    for cx, cy in [(27, -25), (33, -20.5)]:                            # 2 laces only
        line(dc, T([(cx - 2.4, cy - 3.4), (cx + 1.8, cy + 2.6)]), 2.4)
    down = lambda m: m.resize((size, size), Image.LANCZOS)
    return down(sh), down(cu)

def grad(size, c0, c1):
    g = Image.new("RGB", (size, size)); px = g.load()
    for y in range(size):
        for x in range(size):
            t = (x + y) / (2 * (size - 1))
            px[x, y] = tuple(round(c0[i] + (c1[i] - c0[i]) * t) for i in range(3))
    return g

def full(variant, size):
    """Opaque 108-unit adaptive canvas."""
    sh, cu = layers(size)
    if variant == "A":   # white shoe on violet->teal
        bg = grad(size, VIOLET, TEAL); fg = Image.new("RGB", (size, size), (255, 255, 255))
    else:                # neon gradient shoe on navy
        bg = Image.new("RGB", (size, size), NAVY); fg = grad(size, TEAL, VIOLET)
    m = Image.composite(Image.new("L", (size, size), 0), sh, cu)
    return Image.composite(fg, bg, m)

def masked(variant, size, kind):
    big = round(size * 108 / 72); c = full(variant, big).convert("RGBA")
    o = (big - size) // 2; c = c.crop((o, o, o + size, o + size))
    b = size * SS; m = Image.new("L", (b, b), 0); d = ImageDraw.Draw(m)
    if kind == "circle": d.ellipse([0, 0, b - 1, b - 1], fill=255)
    else: d.rounded_rectangle([0, 0, b - 1, b - 1], radius=b * 0.2, fill=255)
    c.putalpha(m.resize((size, size), Image.LANCZOS)); return c

def preview(shot, out):
    sc = Image.open(shot).convert("RGBA")
    row = sc.crop((0, 1130, sc.width, 1340))          # row with My Steps icon
    cx, cy, d = 629, 1218 - 1130, 134
    tiles = []
    for v in ("A", "B"):
        r = row.copy(); r.alpha_composite(masked(v, d, "circle"), (cx - d // 2, cy - d // 2)); tiles.append(r)
    W = sc.width; img = Image.new("RGBA", (W, 2 * row.height + 300), (236, 240, 245, 255))
    dr = ImageDraw.Draw(img)
    for i, (v, t) in enumerate(zip("AB", tiles)):
        img.alpha_composite(t, (0, i * row.height))
        dr.text((10, i * row.height + 8), f"Variante {v}", fill=(255, 255, 255))
    y = 2 * row.height + 30
    for i, v in enumerate("AB"):
        x = 40 + i * 450
        dr.text((x, y - 22), f"Variante {v}", fill=(30, 30, 30))
        img.alpha_composite(masked(v, 220, "circle"), (x, y))
        img.alpha_composite(masked(v, 48, "circle"), (x + 240, y + 86))
        img.alpha_composite(masked(v, 32, "circle"), (x + 300, y + 94))
    img.convert("RGB").save(out)

def apply(variant, res):
    for dname, f in {"mdpi": 1, "hdpi": 1.5, "xhdpi": 2, "xxhdpi": 3, "xxxhdpi": 4}.items():
        dd = os.path.join(res, f"mipmap-{dname}")
        full(variant, round(108 * f)).save(os.path.join(dd, "ic_launcher_foreground.png"))
        n = round(48 * f)
        masked(variant, n, "rounded").save(os.path.join(dd, "ic_launcher.png"))
        masked(variant, n, "circle").save(os.path.join(dd, "ic_launcher_round.png"))

if __name__ == "__main__":
    {"preview": preview, "apply": apply}[sys.argv[1]](sys.argv[2], sys.argv[3])
