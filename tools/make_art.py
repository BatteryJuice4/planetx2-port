#!/usr/bin/env python3
"""Generate the game pack artwork (icon.png, banner.png) for this repo.

The images are original, procedurally drawn art: a starfield over a cratered alien
planet with a small moon. They contain nothing from the original game (no units,
buildings, logo or screens). Output is deterministic.

usage: python3 tools/make_art.py [output_dir]   (default: gamepacks/planet-x2)
"""
import math
import os
import struct
import sys
import zlib

SS = 2  # supersampling factor for smooth edges


def write_png(path, w, h, rgba):
    rows = b"".join(b"\0" + bytes(rgba[y * w * 4:(y + 1) * w * 4]) for y in range(h))

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")
        f.write(chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)))
        f.write(chunk(b"IDAT", zlib.compress(rows, 9)))
        f.write(chunk(b"IEND", b""))


def blend(dst, src):
    """src-over blend of RGBA floats (0..1)."""
    a = src[3] + dst[3] * (1 - src[3])
    if a <= 0:
        return (0.0, 0.0, 0.0, 0.0)
    return tuple((src[i] * src[3] + dst[i] * dst[3] * (1 - src[3])) / a for i in range(3)) + (a,)


def lerp(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(len(a)))


def rng(seed):
    x = seed & 0xFFFFFFFF or 1
    while True:
        x ^= (x << 13) & 0xFFFFFFFF
        x ^= x >> 17
        x ^= (x << 5) & 0xFFFFFFFF
        yield x / 4294967296.0


def make_stars(n, w, h, seed):
    r = rng(seed)
    return [(next(r) * w, next(r) * h, 0.4 + next(r) * 1.1, 0.3 + next(r) * 0.7) for _ in range(n)]


def make_craters(n, seed):
    r = rng(seed)
    return [(next(r) * 2 - 1, next(r) * 2 - 1, 0.05 + next(r) * 0.16) for _ in range(n)]


SKY_TOP = (0.02, 0.01, 0.08)
SKY_BOT = (0.10, 0.03, 0.22)
LAND_LIT = (0.95, 0.52, 0.22)
LAND_DARK = (0.30, 0.08, 0.10)
MOON = (0.62, 0.78, 0.86)


def sphere(x, y, cx, cy, rad, lit, dark, craters, light=(-0.6, -0.5)):
    """Colour of a shaded sphere with craters at (x, y), or None outside it."""
    dx, dy = (x - cx) / rad, (y - cy) / rad
    d2 = dx * dx + dy * dy
    if d2 > 1.0:
        return None
    dz = math.sqrt(1.0 - d2)
    lx, ly = light
    lz = math.sqrt(max(0.0, 1 - lx * lx - ly * ly))
    shade = max(0.0, dx * lx + dy * ly + dz * lz)
    c = lerp(dark, lit, shade ** 0.8)
    for (kx, ky, kr) in craters:
        e = math.hypot(dx - kx, dy - ky) / kr
        if e < 1.0:
            rim = math.exp(-((e - 0.85) / 0.12) ** 2)
            c = lerp(c, lerp(dark, lit, min(1.0, shade * 1.25)), 0.5 * rim)
            if e < 0.75:
                c = lerp(c, dark, 0.35 * (1 - e / 0.75) * (1 - shade * 0.5))
    edge = max(0.0, min(1.0, (1.0 - math.sqrt(d2)) * rad * 0.9))   # antialiased limb
    return c + (min(1.0, edge),)


def scene_pixel(x, y, h, stars, planet, moon):
    c = lerp(SKY_TOP, SKY_BOT, max(0.0, min(1.0, y / h))) + (1.0,)
    for (sx, sy, sr, sb) in stars:
        d = math.hypot(x - sx, y - sy)
        if d < sr * 3:
            c = blend(c, (1.0, 0.95, 0.9, sb * math.exp(-(d / sr) ** 2)))
    cx, cy, rad, craters = planet
    d = math.hypot(x - cx, y - cy)
    if rad < d < rad * 1.12:   # thin atmosphere glow
        c = blend(c, (1.0, 0.45, 0.35, 0.45 * (1 - (d - rad) / (rad * 0.12)) ** 2))
    p = sphere(x, y, cx, cy, rad, LAND_LIT, LAND_DARK, craters)
    if p:
        c = blend(c, p)
    mx, my, mr, mcraters = moon
    m = sphere(x, y, mx, my, mr, MOON, (0.10, 0.12, 0.22), mcraters)
    if m:
        c = blend(c, m)
    return c


def banner(w, h):
    W, H = w * SS, h * SS
    stars = make_stars(220, W, H, 1234)
    planet = (W * 0.70, H * 1.55, H * 1.15, make_craters(40, 99))
    moon = (W * 0.17, H * 0.38, H * 0.15, make_craters(8, 7))
    px = [scene_pixel(X, Y, H, stars, planet, moon) for Y in range(H) for X in range(W)]
    return downsample(px, W, H, w, h)


def icon(size):
    W = size * SS
    stars = make_stars(60, W, W, 4321)
    planet = (W * 0.56, W * 0.60, W * 0.36, make_craters(18, 99))
    moon = (W * 0.22, W * 0.24, W * 0.09, make_craters(4, 7))
    px = []
    for Y in range(W):
        for X in range(W):
            qx = max(0.0, abs(X - W / 2) - W * 0.38)
            qy = max(0.0, abs(Y - W / 2) - W * 0.38)
            if math.hypot(qx, qy) > W * 0.10:
                px.append((0.0, 0.0, 0.0, 0.0))
            else:
                px.append(scene_pixel(X, Y, W, stars, planet, moon))
    return downsample(px, W, W, size, size)


def downsample(px, W, H, w, h):
    out = bytearray(w * h * 4)
    n = SS * SS
    for y in range(h):
        for x in range(w):
            acc = [0.0, 0.0, 0.0, 0.0]
            for dy in range(SS):
                for dx in range(SS):
                    c = px[(y * SS + dy) * W + x * SS + dx]
                    acc[0] += c[0] * c[3]
                    acc[1] += c[1] * c[3]
                    acc[2] += c[2] * c[3]
                    acc[3] += c[3]
            a = acc[3] / n
            i = (y * w + x) * 4
            if acc[3] > 0:
                out[i:i + 3] = bytes(min(255, int(acc[k] / acc[3] * 255 + 0.5)) for k in range(3))
            out[i + 3] = min(255, int(a * 255 + 0.5))
    return out


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "gamepacks", "planet-x2")
    os.makedirs(out, exist_ok=True)
    write_png(os.path.join(out, "icon.png"), 256, 256, icon(256))
    write_png(os.path.join(out, "banner.png"), 600, 150, banner(600, 150))
    print("wrote", os.path.join(out, "icon.png"), "and banner.png")


if __name__ == "__main__":
    main()
