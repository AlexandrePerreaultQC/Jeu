"""Petites textures à gros grain, peintes par code et sans raccord. python textures.py <dossier>
Celles des sols et des murs sont en gris autour du milieu : le jeu garde ses couleurs."""
import math, sys
import numpy as np
from PIL import Image, ImageDraw
OUT = sys.argv[1]
N = 128
rng = np.random.default_rng(7)


def noise(cells, seed, n=N):
    r = np.random.default_rng(seed)
    cx, cy = cells if isinstance(cells, tuple) else (cells, cells)
    g = r.random((cy, cx))
    x, y = np.arange(n) / n * cx, np.arange(n) / n * cy
    x0, y0 = x.astype(int), y.astype(int)
    fx, fy = x - x0, y - y0
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a = g[np.ix_(y0 % cy, x0 % cx)]; b = g[np.ix_(y0 % cy, (x0 + 1) % cx)]
    c = g[np.ix_((y0 + 1) % cy, x0 % cx)]; d = g[np.ix_((y0 + 1) % cy, (x0 + 1) % cx)]
    return (a * (1 - fx) + b * fx) * (1 - fy)[:, None] + (c * (1 - fx) + d * fx) * fy[:, None]


def cloud(cells, seed, n=N):
    return sum(noise(cells * 2 ** k, seed + k, n) * 0.5 ** (k + 1) for k in range(4)) / 0.9375


def save(name, a):
    Image.fromarray((np.clip(a, 0, 1) * 255).astype('uint8')).save(f'{OUT}/{name}.png')


def strokes(count, length, seed, lean=0.35):
    """Brins : traits courts, clairs au bout, qui se répètent aux bords."""
    r = np.random.default_rng(seed)
    a = np.full((N, N), 0.42)
    for _ in range(count):
        x, y = r.integers(0, N, 2)
        l, d, tone = r.integers(length // 2, length + 1), r.uniform(-lean, lean), r.uniform(0.35, 0.68)
        for k in range(l):
            a[(y - k) % N, int(x + d * k) % N] = tone * (0.72 + 0.42 * k / l)
    return a


save('herbe_sol', strokes(2600, 9, 1) * 0.72 + cloud(4, 2) * 0.42 - 0.06)
earth = cloud(6, 11) * 0.55 + 0.22 + rng.normal(0, 0.035, (N, N))
for _ in range(120):
    x, y, r = rng.integers(0, N), rng.integers(0, N), rng.integers(1, 4)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r:
                earth[(y + dy) % N, (x + dx) % N] = 0.62 - 0.10 * dy / r
save('terre', earth)
gy, gx = np.mgrid[0:N, 0:N]
pts = rng.random((26, 2)) * N


def cells(points):
    d = [np.hypot((gx - p[0] + N / 2) % N - N / 2, (gy - p[1] + N / 2) % N - N / 2) for p in points]
    d = np.sort(np.array(d), 0)
    return d[1] - d[0]


save('roche', cloud(5, 21) * 0.5 + 0.28 - 0.20 * (cells(pts) < 1.6) + rng.normal(0, 0.025, (N, N)))
wood = np.zeros((N, N))
for k in range(4): # quatre planches, fil dans la longueur (vertical)
    x = slice(k * 32, k * 32 + 32)
    fil = noise((64, 3), 40 + k)[:, :32] * 0.30 + noise((32, 5), 50 + k)[:, :32] * 0.22 + 0.24 + rng.uniform(-0.06, 0.06)
    wood[:, x] = fil
    wood[:, k * 32] = 0.12
    wood[:, k * 32 + 1] *= 0.75
save('bois', wood)
save('enduit', cloud(5, 61) * 0.34 + 0.33 + rng.normal(0, 0.028, (N, N)) - 0.13 * (cells(rng.random((7, 2)) * N) < 0.8))
tiles = np.zeros((N, N))
for row in range(8):
    for col in range(8):
        tone = rng.uniform(0.40, 0.62)
        for y in range(16):
            for x in range(16):
                px = (col * 16 + x + (row % 2) * 8) % N
                edge = 0.62 if x in (0, 15) else 1.0
                tiles[(row * 16 + y) % N, px] = tone * edge * (0.60 if y < 3 else 0.86 + 0.018 * y)
save('tuiles', tiles + rng.normal(0, 0.03, (N, N)))
stone = np.zeros((N, N))
for row in range(8):
    x, off = 0, rng.integers(0, N)
    while x < N:
        w = min(int(rng.integers(18, 34)), N - x)
        w = N - x if N - x - w < 10 else w
        tone = rng.uniform(0.40, 0.62)
        for y in range(16):
            for k in range(w):
                e = min(k, w - 1 - k, y, 15 - y)
                stone[row * 16 + y, (x + k + off) % N] = 0.22 if e == 0 else tone * (1.12 if y == 14 else 0.86 if y == 1 else 1.0)
        x += w
save('pierre', stone * 0.8 + cloud(8, 71) * 0.2)
bark = noise((26, 3), 81) * 0.5 + noise((52, 7), 82) * 0.3
a = np.clip(0.18 + bark * 0.85, 0, 1)
a[noise((26, 3), 81) < 0.30] *= 0.55
rgb = np.stack([a * 0.50, a * 0.40, a * 0.31], -1) * 1.25
moss = (cloud(5, 90) > 0.60)[..., None]
save('ecorce', np.where(moss, rgb * np.array([0.72, 1.02, 0.55]), rgb))


def leaves():
    n = 64
    im = Image.new('RGBA', (n, n), (58, 84, 34, 0))
    d = ImageDraw.Draw(im)
    r = np.random.default_rng(5)
    for a in np.linspace(0, math.tau, 6, endpoint=False):
        d.line([(32, 32), (32 + math.cos(a) * 24, 32 + math.sin(a) * 24)], fill=(74, 56, 36, 255))
    for k in range(95):
        a, q = r.uniform(0, math.tau), 29 * math.sqrt(r.random()) * 0.96
        x, y, t = 32 + math.cos(a) * q, 32 + math.sin(a) * q, r.uniform(0.62, 1.12) * (0.72 + 0.4 * k / 95)
        turn, l, w = r.uniform(0, math.tau), r.uniform(3.6, 5.6), r.uniform(1.7, 2.6)
        c, s = math.cos(turn), math.sin(turn)
        pts = [(x + c * l, y + s * l), (x - s * w, y + c * w), (x - c * l, y - s * l), (x + s * w, y - c * w)]
        d.polygon(pts, fill=(int(150 * t), int(168 * t), int(92 * t), 255))
        d.line([pts[0], pts[2]], fill=(int(112 * t), int(134 * t), int(66 * t), 255))
    im.save(f'{OUT}/feuilles.png')


def needles():
    n = 64
    im = Image.new('RGBA', (n, n), (36, 58, 40, 0))
    d = ImageDraw.Draw(im)
    r = np.random.default_rng(6)

    def twig(x0, y0, x1, y1, size):
        steps = int(max(abs(x1 - x0), abs(y1 - y0)) * 1.3)
        dx, dy = x1 - x0, y1 - y0
        l = math.hypot(dx, dy); dx, dy = dx / l, dy / l
        for k in range(steps):
            f = k / steps
            x, y = x0 + (x1 - x0) * f, y0 + (y1 - y0) * f
            for s in (-1, 1):
                t = r.uniform(0.62, 1.15)
                q = size * r.uniform(0.7, 1.1) * (1.0 - 0.45 * f)
                d.line([(x, y), (x + (dx * 0.75 - dy * s) * q, y + (dy * 0.75 + dx * s) * q)], fill=(int(74 * t), int(124 * t), int(92 * t), 255))
        d.line([(x0, y0), (x1, y1)], fill=(78, 60, 40, 255))
    for k in range(7): # rameaux de chaque côté de la branche, pied en bas de l'image
        y = 60 - k * 8
        l = 27 - k * 2.6
        for s in (-1, 1):
            twig(32, y, 32 + s * l, y - l * 0.62, 5)
    twig(32, 63, 32, 2, 6)
    im.save(f'{OUT}/aiguilles.png')


def blades():
    n = 32
    im = Image.new('RGBA', (n, n), (120, 128, 70, 0))
    d = ImageDraw.Draw(im)
    r = np.random.default_rng(9)
    for k in range(17):
        x, h, lean = r.uniform(2, 30), r.uniform(13, 30), r.uniform(-6, 6)
        for y in range(int(h)):
            f = y / h
            t = 0.60 + 0.62 * f
            px = int(x + lean * f * f)
            for w in range(2 if f < 0.55 else 1):
                if 0 <= px + w < n:
                    im.putpixel((px + w, n - 1 - y), tuple(int(min(v * t, 255)) for v in (172, 178, 128)) + (255,))
    im.save(f'{OUT}/herbe.png')


leaves(); needles(); blades()
