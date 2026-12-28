"""Matières des lieux : images qui se répètent sans couture, calculées ici (aucune image extérieure).

    python matieres.py <dossier> [nom nom …]

Chaque matière donne <nom>_a.png (couleur, avec ses trous s'il y en a) et <nom>_n.png (relief). Les
couleurs sont claires : la couleur des sommets les teinte. TILE dit combien de mètres couvre une image
(en longueur, en travers) : chantier.py s'en sert pour les coordonnées, PAINTS règle la matière dans le jeu.
"""
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

N = 1024

TILE = dict(bois=(2.4, 0.6), goudron=(2.4, 0.6), rouge=(2.4, 0.6), ocre=(2.4, 0.6), blanc=(2.4, 0.6), bleu=(2.4, 0.6),
            roc=(1.6, 1.6), ardoise=(1.0, 1.0), gazon=(1.6, 1.6), herbe=(1.0, 0.5), toile=(1.5, 1.5), corde=(0.16, 1.0),
            filet=(0.64, 0.64), os=(1.6, 0.8), fer=(0.8, 0.8), cuir=(1.2, 1.2), poisson=(1.0, 1.0), vitre=(1.0, 1.0),
            lueur=(1.0, 1.0), verre=(0.8, 0.8), terre=(1.6, 1.6),
            acier=(0.6, 0.6), fossile=(6.0, 3.0), ecorce=(2.4, 1.2), falaise=(9.0, 9.0), neige=(4.0, 4.0), glace=(5.0, 5.0), givre=(4.0, 6.0), voile=(9.0, 12.0), basalte=(3.0, 1.5), cristal=(1.5, 1.5))

PAINTS = dict(bois=dict(rough=0.86, bump=0.9), goudron=dict(rough=0.58, spec=0.5, bump=0.8), rouge=dict(rough=0.80, bump=0.8),
              ocre=dict(rough=0.80, bump=0.8), blanc=dict(rough=0.78, bump=0.8), bleu=dict(rough=0.80, bump=0.8),
              roc=dict(rough=0.93, spec=0.25, bump=1.1), ardoise=dict(rough=0.62, spec=0.5, bump=1.0),
              gazon=dict(rough=1.0, spec=0.1, bump=0.8), herbe=dict(rough=1.0, spec=0.1, cut=0.38),
              toile=dict(rough=0.95, spec=0.15, two=True, bump=0.7, through=0.55), corde=dict(rough=0.95, spec=0.15, bump=1.0),
              filet=dict(rough=0.95, spec=0.1, two=True, blend=True), os=dict(rough=0.72, spec=0.4, bump=0.9),
              fer=dict(rough=0.55, metal=0.55, spec=0.5, bump=0.9), cuir=dict(rough=0.80, spec=0.3, bump=0.9, two=True),
              poisson=dict(rough=0.5, spec=0.5, bump=0.6, two=True), vitre=dict(rough=0.3, spec=0.5, glow=[0.36, 1.15], cold=0.55),
              lueur=dict(rough=0.4, spec=0.3, glow=[0.9, 2.6]), verre=dict(rough=0.10, spec=0.8, glow=[0.30, 2.1], rim=0.35), terre=dict(rough=1.0, spec=0.1, bump=1.0),
              acier=dict(rough=0.42, metal=0.25, spec=0.6, bump=0.6), fossile=dict(rough=0.78, spec=0.35, bump=1.0), ecorce=dict(rough=0.95, spec=0.15, bump=1.3), falaise=dict(rough=0.92, spec=0.25, bump=1.2), neige=dict(rough=0.88, spec=0.3, bump=0.5),
              glace=dict(rough=0.16, spec=0.7, bump=0.6, glow=[0.20, 0.50]), givre=dict(rough=0.42, spec=0.5, bump=0.8, glow=[0.30, 0.42]), voile=dict(rough=0.34, spec=0.5, bump=0.7, glow=[0.36, 0.66]), basalte=dict(rough=0.66, spec=0.45, bump=1.0),
              cristal=dict(rough=0.12, spec=0.8, bump=0.4, glow=[0.52, 1.45]))


# --- Bruits qui se referment sur eux-mêmes ---------------------------------------------------------

def _axes(n, fx, fy, warp=None):
    y, x = np.meshgrid((np.arange(n) + 0.5) / n, (np.arange(n) + 0.5) / n, indexing='ij')
    if warp is not None:
        x, y = x + warp[0], y + warp[1]
    return x * fx, y * fy


def noise(fx, fy, seed, n=N, warp=None):
    """Bruit de gradient, fx motifs en long et fy en travers, entre -1 et 1 environ."""
    rng = np.random.default_rng(seed)
    a = rng.uniform(0, 2 * np.pi, (fy, fx))
    gx, gy = np.cos(a), np.sin(a)
    x, y = _axes(n, fx, fy, warp)
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    dx, dy = x - x0, y - y0
    u, v = dx * dx * dx * (dx * (dx * 6 - 15) + 10), dy * dy * dy * (dy * (dy * 6 - 15) + 10)
    out = 0.0
    for i in (0, 1):
        for j in (0, 1):
            ix, iy = (x0 + i) % fx, (y0 + j) % fy
            w = (u if i else 1 - u) * (v if j else 1 - v)
            out = out + w * (gx[iy, ix] * (dx - i) + gy[iy, ix] * (dy - j))
    return out * 1.5


def fbm(fx, fy, seed, octaves=4, gain=0.5, n=N, warp=None):
    out, amp, total = 0.0, 1.0, 0.0
    for o in range(octaves):
        if max(fx, fy) << o > n // 2:
            break
        out = out + amp * noise(fx << o, fy << o, seed + 17 * o, n, warp)
        total += amp
        amp *= gain
    return out / total


def worley(cx, cy, seed, jitter=0.9, aspect=1.0, n=N, warp=None):
    """Cellules : distance à la bordure, distance au centre, tirage de la cellule, écart au centre."""
    rng = np.random.default_rng(seed)
    px, py = rng.uniform(0.5 - jitter / 2, 0.5 + jitter / 2, (2, cy, cx))
    tag = rng.random((cy, cx))
    x, y = _axes(n, cx, cy, warp)
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    f1 = np.full(x.shape, 9.0)
    f2 = np.full(x.shape, 9.0)
    who = np.zeros(x.shape)
    ox, oy = np.zeros(x.shape), np.zeros(x.shape)
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            ix, iy = (x0 + i) % cx, (y0 + j) % cy
            dx, dy = x - (x0 + i + px[iy, ix]), (y - (y0 + j + py[iy, ix])) * aspect
            d = np.hypot(dx, dy)
            near = d < f1
            f2 = np.where(near, f1, np.minimum(f2, d))
            f1 = np.where(near, d, f1)
            who = np.where(near, tag[iy, ix], who)
            ox, oy = np.where(near, dx, ox), np.where(near, dy, oy)
    return f2 - f1, f1, who, (ox, oy)


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    a, b = np.asarray(a, float), np.asarray(b, float)
    t = np.asarray(t, float)
    return a + (b - a) * (t[..., None] if t.ndim == 2 else t)


def flat(color):
    return np.broadcast_to(np.asarray(color, float), (N, N, 3)).copy()


def times(img, k):
    return img * np.asarray(k)[..., None]


def bumps(height, tile, metres):
    """Relief (hauteur en mètres) -> image de normales, y vers le haut de l'image."""
    n = height.shape[0]
    px, py = tile[0] / n, tile[1] / n
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * metres / (2 * px)
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * metres / (2 * py)
    k = 1 / np.sqrt(dx * dx + dy * dy + 1)
    return np.stack([-dx * k, dy * k, k], -1) * 0.5 + 0.5


def splits(count, long, width, seed, bend=None, n=N):
    """Fentes effilées le long de x : count fentes, longueur et largeur en parts de l'image."""
    rng = np.random.default_rng(seed)
    y, x = np.meshgrid((np.arange(n) + 0.5) / n, (np.arange(n) + 0.5) / n, indexing='ij')
    y = y if bend is None else y + bend
    out = np.zeros((n, n))
    for _ in range(count):
        cx, cy, m, w = rng.random(), rng.random(), rng.uniform(*long), rng.uniform(*width)
        slant, wave = rng.uniform(-0.02, 0.02), rng.uniform(0, 6.3)
        dx = (x - cx + 0.5) % 1 - 0.5
        t = np.clip(1 - (dx / (m / 2)) ** 2, 0, 1)
        dy = (y - cy - slant * dx - 0.35 * w * np.sin(dx * 40 / m * 0.2 + wave) + 0.5) % 1 - 0.5
        out = np.maximum(out, (1 - step(0.35, 1.0, np.abs(dy) / np.maximum(w * t, 1e-6))) * (t > 0))
    return out


# --- Les matières ------------------------------------------------------------------------------------

def grain(seed=1, knots=5):
    """Le fil du bois : hauteur (0 à 1), fentes, nœuds, larges taches."""
    rng = np.random.default_rng(seed)
    y, x = np.meshgrid((np.arange(N) + 0.5) / N, (np.arange(N) + 0.5) / N, indexing='ij')
    bend = 0.018 * noise(2, 3, seed + 3) + 0.006 * noise(5, 8, seed + 4)
    knot = np.zeros((N, N))
    ring = np.zeros((N, N))
    for _ in range(knots):
        cx, cy, r = rng.random(), rng.random(), rng.uniform(0.018, 0.034)
        dx, dy = (x - cx + 0.5) % 1 - 0.5, (y - cy + 0.5) % 1 - 0.5
        dx, dy = dx * TILE['bois'][0], dy * TILE['bois'][1]
        d = np.hypot(dx * 0.62, dy) / r
        bend = bend + 0.030 * np.sign(dy) * np.exp(-(dx / (3.4 * r)) ** 2 - (dy / (2.2 * r)) ** 2) * (1 - np.exp(-(dy / (0.5 * r)) ** 2))
        knot = np.maximum(knot, 1 - step(0.55, 0.85, d))
        ring = np.maximum(ring, (1 - step(0.8, 1.9, d)) * (0.5 + 0.5 * np.cos(d * 16)))
    w = (np.zeros((N, N)), bend)
    lines = 0.5 + 0.5 * np.sin(2 * np.pi * (22 * (y + bend) + 0.8 * noise(2, 9, seed + 5)))
    fibre = fbm(6, 110, seed + 6, 3, 0.6, warp=w)
    fine = noise(14, 380, seed + 8, warp=w)
    crack = splits(46, (0.05, 0.34), (0.0014, 0.0042), seed + 9, bend)
    h = 0.52 + 0.16 * (lines - 0.5) + 0.42 * fibre + 0.10 * fine
    h = h * (1 - 0.8 * crack) + 0.20 * knot + 0.12 * ring
    return np.clip(h, 0, 1), crack, np.maximum(knot, 0.55 * ring), fbm(3, 5, seed + 12, 4)


def bois():
    h, crack, knot, large = grain(11)
    c = mix((0.50, 0.44, 0.38), (0.86, 0.80, 0.71), step(0.2, 0.85, h + 0.18 * large))
    c = mix(c, (0.77, 0.78, 0.76), 0.42 * step(0.0, 0.5, large + 0.2 * h))             # gris du vent
    c = mix(c, (0.42, 0.31, 0.22), 0.72 * knot)
    c = times(c, 1 - 0.78 * crack)
    return c, h - 0.7 * crack, 0.0030


def goudron():
    h, crack, knot, large = grain(23, 4)
    drip = step(0.10, 0.42, fbm(26, 3, 41, 3))                                          # coulures, en travers du fil
    c = mix((0.235, 0.200, 0.175), (0.42, 0.355, 0.30), step(0.25, 0.9, h + 0.22 * large))
    c = mix(c, (0.58, 0.54, 0.49), 0.55 * step(0.62, 0.95, h + 0.30 * large))           # usé jusqu'au bois
    c = mix(c, (0.17, 0.145, 0.135), 0.55 * drip)
    c = times(c, 1 - 0.7 * crack)
    return c, (h - 0.7 * crack) * (1 - 0.5 * drip) + 0.35 * drip, 0.0026


def painted(color, seed, worn=0.30):
    h, crack, knot, large = grain(seed, 4)
    bare, _, _ = bois()
    bite = fbm(7, 60, seed + 50, 4, 0.6) + 0.55 * large + 0.35 * (0.5 - h)
    gone = step(worn, worn + 0.07, bite)
    tone = np.asarray(color)
    c = times(np.broadcast_to(tone, (N, N, 3)), 0.86 + 0.22 * h + 0.10 * large)
    c = mix(c, np.minimum(1, tone * 1.25 + 0.06), 0.30 * step(0.0, 0.5, fbm(5, 4, seed + 70, 4)))   # délavé
    c = mix(c, tone * 0.55, 0.5 * step(0.15, 0.5, fbm(30, 3, seed + 80, 3)))            # coulures
    c = mix(c, times(bare, 0.80), gone)
    c = times(c, 1 - 0.65 * crack)
    return c, 0.6 * h + 0.45 * (1 - gone) - 0.6 * crack, 0.0022


def rouge():
    return painted((0.50, 0.165, 0.125), 61)


def ocre():
    return painted((0.72, 0.535, 0.275), 67)


def blanc():
    return painted((0.90, 0.885, 0.835), 71, 0.24)


def bleu():
    return painted((0.33, 0.435, 0.49), 79)


def lichens(c, seed, share=1.0, fine=1):
    """Lichens : des plaques rongées, groupées, plus claires au bord ; fine : plus petites."""
    where = step(-0.05, 0.35, fbm(3, 3, seed + 31, 3))
    for k, (tone, cells, r) in enumerate((((0.71, 0.74, 0.65), 13, 0.40), ((0.66, 0.58, 0.36), 21, 0.30), ((0.80, 0.82, 0.79), 27, 0.30))):
        cells *= fine
        w = tuple(0.10 / cells * fbm(cells * 2, cells * 2, seed + j + k, 3, 0.7) for j in (7, 9))
        _, d, who, _ = worley(cells, cells, seed + k, warp=w)
        d = d + 0.20 * noise(min(cells * 6, 200), min(cells * 6, 200), seed + 11 + k)
        spot = (1 - step(r * 0.60, r, d)) * (who < 0.42 * share) * where
        c = mix(c, tone, 0.50 * spot * (0.45 + 0.55 * step(0.0, 0.7, d / r)))
    return c


def roc():
    big = fbm(3, 3, 101, 5, 0.55)
    fine = fbm(24, 24, 103, 4, 0.6)
    edge, _, who, _ = worley(5, 5, 107, warp=(0.05 * fbm(6, 6, 108, 3), 0.05 * fbm(6, 6, 109, 3)))
    crack = (1 - step(0.0, 0.05, edge)) * step(-0.05, 0.25, noise(4, 4, 111))
    h = 0.5 + 0.55 * big + 0.22 * fine + 0.10 * (who - 0.5) - 0.5 * crack
    c = mix((0.46, 0.475, 0.49), (0.80, 0.80, 0.78), step(0.15, 0.95, h + 0.1 * fine))
    c = mix(c, (0.66, 0.60, 0.53), 0.40 * step(0.0, 0.5, fbm(4, 4, 113, 3)))
    speck = noise(180, 180, 117)
    c = times(c, 1 + 0.16 * speck - 0.62 * crack)
    return lichens(c, 121), h, 0.020


def ardoise():
    big = fbm(3, 4, 131, 4)
    terr = np.floor((big * 0.5 + 0.5) * 9 + 0.35 * noise(9, 14, 133)) / 9
    fine = fbm(10, 60, 137, 3)
    h = terr + 0.10 * fine
    c = mix((0.47, 0.52, 0.57), (0.78, 0.82, 0.85), step(0.2, 0.8, h))
    c = mix(c, (0.62, 0.58, 0.55), 0.35 * step(0.1, 0.5, fbm(5, 5, 139, 3)))
    c = times(c, 1 + 0.10 * noise(150, 150, 141))
    return lichens(c, 143, 0.7), h, 0.010


def strokes(count, length, width, tones, seed, ground, lean=6.3, size=N):
    """Brins peints un à un, du plus bas au plus haut ; rend la couleur et la hauteur."""
    rng = np.random.default_rng(seed)
    img = Image.fromarray((np.clip(ground, 0, 1) * 255).astype(np.uint8))
    tall = Image.new('L', (size, size), 0)
    di, dt = ImageDraw.Draw(img), ImageDraw.Draw(tall)
    for k in range(count):
        t = k / count
        x, y, a = rng.random() * size, rng.random() * size, rng.uniform(0, lean)
        m = rng.uniform(*length) * size
        w = rng.uniform(*width)
        tone = np.asarray(tones[rng.integers(len(tones))]) * (0.45 + 0.60 * t) * rng.uniform(0.85, 1.12)
        rgb = tuple(int(v) for v in np.clip(tone, 0, 1) * 255)
        bend = rng.uniform(-0.5, 0.5)
        pts = [(x + np.cos(a + bend * s) * m * s, y + np.sin(a + bend * s) * m * s) for s in (0, 0.5, 1)]
        for ox in (-size, 0, size):
            for oy in (-size, 0, size):
                q = [(px + ox, py + oy) for px, py in pts]
                if max(p[0] for p in q) < 0 or min(p[0] for p in q) > size or max(p[1] for p in q) < 0 or min(p[1] for p in q) > size:
                    continue
                di.line(q, fill=rgb, width=int(w))
                dt.line(q, fill=int(60 + 195 * t), width=int(w))
    return np.asarray(img, float) / 255, np.asarray(tall, float) / 255


GREENS = [(0.50, 0.60, 0.34), (0.40, 0.52, 0.30), (0.62, 0.66, 0.38), (0.74, 0.70, 0.44), (0.46, 0.56, 0.40), (0.34, 0.46, 0.27)]


def gazon():
    earth = mix((0.20, 0.17, 0.12), (0.30, 0.28, 0.18), step(-0.3, 0.4, fbm(6, 6, 151, 4)))
    c, h = strokes(15000, (0.022, 0.060), (2, 4), GREENS, 153, earth)
    patch = fbm(3, 3, 157, 4)
    c = mix(c, c * np.array((1.22, 1.10, 0.80)), step(0.0, 0.5, patch))
    return np.clip(c * 1.12, 0, 1), ndimage.gaussian_filter(h, 0.8, mode='wrap'), 0.022


def herbe():
    """Quatre touffes côte à côte, vues de face (transparentes) : les brins partent d'un même pied et s'ouvrent."""
    rng = np.random.default_rng(161)
    big = 2
    img = Image.new('RGBA', (N * big, N * big // 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    W, H = img.size
    for tuft in range(4):
        base, count = W * (tuft + 0.5) / 4, (26, 34, 22, 30)[tuft]
        for k in range(count):
            t = k / count
            side = rng.uniform(-1, 1)
            tall = H * rng.uniform(0.45, 0.96) * (1 - 0.30 * abs(side)) * (1.0 - 0.28 * t)
            x, w = base + side * W * 0.030, rng.uniform(7, 13) * big / 2
            lean = side * W * 0.075 * (tall / H) ** 0.6 + rng.normal(0, W * 0.010)
            tone = np.asarray(GREENS[rng.integers(len(GREENS))]) * (0.90, 0.84, 0.90) * (0.95 + 0.46 * t) * rng.uniform(0.9, 1.15)
            rows = np.linspace(0, 1, 9)
            left = [(x + lean * s * s - w * (1 - s) ** 0.7, H - tall * s) for s in rows]
            right = [(x + lean * s * s + w * (1 - s) ** 0.7, H - tall * s) for s in rows[::-1]]
            for a in range(8):
                shade = tone * (0.72 + 0.50 * rows[a + 1])
                d.polygon([left[a], left[a + 1], right[7 - a], right[8 - a]], fill=tuple(int(v) for v in np.clip(shade, 0, 1) * 255) + (255,))
    img = img.resize((N, N // 2), Image.LANCZOS)
    a = np.asarray(img, float) / 255
    solid = a[..., 3:] > 0.02                                                     # la couleur déborde dans les trous
    rgb = np.where(solid, a[..., :3], 0)
    near = ndimage.distance_transform_edt(~solid[..., 0], return_distances=False, return_indices=True)
    rgb = rgb[near[0], near[1]]
    return np.concatenate([rgb, a[..., 3:]], -1), None, 0


def toile():
    y, x = np.meshgrid(np.arange(N), np.arange(N), indexing='ij')
    weave = 0.5 + 0.25 * np.sin(x * 2 * np.pi * 128 / N) + 0.25 * np.sin(y * 2 * np.pi * 128 / N)
    fold = fbm(3, 5, 171, 4)
    stain = step(0.12, 0.42, fbm(4, 4, 173, 5, 0.6))
    c = mix((0.80, 0.78, 0.73), (0.95, 0.94, 0.90), step(-0.4, 0.5, fold))
    c = mix(c, (0.62, 0.58, 0.50), 0.22 * stain)
    c = times(c, 0.90 + 0.14 * weave)
    seam = 1 - step(0.004, 0.009, np.abs(((x / N * 2) % 1) - 0.5) / 2)
    c = times(c, 1 - 0.35 * seam)
    return c, 0.6 * fold + 0.05 * weave + 0.25 * seam, 0.012


def corde():
    y, x = np.meshgrid((np.arange(N) + 0.5) / N, (np.arange(N) + 0.5) / N, indexing='ij')
    phase = (x * 3 + y * 3) % 1                                                        # trois torons qui tournent
    strand = np.sin(np.pi * phase) ** 0.6
    yarn = 0.5 + 0.5 * np.sin(2 * np.pi * (x * 40 - y * 24))
    c = mix((0.34, 0.27, 0.18), (0.86, 0.75, 0.56), strand * (0.72 + 0.28 * yarn))
    return times(c, 0.92 + 0.25 * noise(30, 30, 181)), strand + 0.12 * yarn, 0.010


def filet():
    y, x = np.meshgrid((np.arange(N) + 0.5) / N, (np.arange(N) + 0.5) / N, indexing='ij')
    k = 8
    wob = 0.006 * noise(9, 9, 191)
    a, b = ((x + y + wob) * k) % 1, ((x - y + wob) * k) % 1
    da, db = np.minimum(a, 1 - a), np.minimum(b, 1 - b)
    line = np.minimum(da, db)
    knot = np.hypot(da, db)
    alpha = np.maximum(1 - step(0.040, 0.075, line), 1 - step(0.10, 0.15, knot))
    c = mix((0.50, 0.47, 0.40), (0.80, 0.77, 0.68), 1 - step(0.0, 0.05, line))
    return np.concatenate([c, alpha[..., None]], -1), None, 0


def os_():
    long = fbm(4, 22, 201, 4, 0.55)
    pore = noise(70, 120, 203)
    crack = splits(34, (0.06, 0.40), (0.0016, 0.0046), 205, 0.02 * long)
    stain = fbm(3, 3, 209, 4)
    h = 0.55 + 0.35 * long - 0.6 * crack - 0.18 * step(0.35, 0.6, pore)
    c = mix((0.74, 0.70, 0.60), (0.97, 0.95, 0.88), step(0.2, 0.8, h))
    c = mix(c, (0.62, 0.60, 0.42), 0.40 * step(0.10, 0.5, stain))                       # vert et ocre des embruns
    c = mix(c, (0.70, 0.52, 0.34), 0.30 * step(0.15, 0.5, -stain))
    return times(c, 1 - 0.55 * crack), h, 0.006


def fossile():
    """Os géant, vieux de mille ans : ivoire patiné, fil discret, pores groupés, fentes fines, givre dans les creux."""
    broad, long = fbm(2, 3, 251, 5, 0.55), fbm(2, 26, 252, 3, 0.5)
    pore = step(0.28, 0.55, noise(110, 80, 253)) * step(0.05, 0.40, fbm(4, 4, 255, 3))
    bend = 0.05 * fbm(3, 2, 256, 3)
    crack = np.maximum(splits(6, (0.30, 0.80), (0.0014, 0.0032), 257, bend), 0.7 * splits(18, (0.04, 0.16), (0.0008, 0.0017), 259, 1.4 * bend))
    h = 0.55 + 0.30 * broad + 0.10 * long - 0.50 * crack - 0.20 * pore
    c = mix((0.78, 0.74, 0.67), (0.99, 0.97, 0.93), step(0.20, 0.75, h))
    c = mix(c, (0.72, 0.64, 0.54), 0.30 * step(0.12, 0.5, fbm(3, 3, 261, 4)))
    c = mix(c, (0.70, 0.80, 0.86), 0.45 * step(0.12, 0.5, -fbm(3, 3, 263, 4)))
    return times(c, 1 - 0.42 * crack - 0.20 * pore), h, 0.03


def voile():
    """Peau d'aile changée en glace : nappe pâle, veines qui se ramifient, plaques craquelées, neige soufflée."""
    warp = (0.05 * fbm(4, 4, 381, 3), 0.05 * fbm(4, 4, 383, 3))
    deep = fbm(3, 2, 385, 5, 0.55)
    line = lambda fx, fy, seed, w: 1 - step(0.0, w, np.abs(fbm(fx, fy, seed, 2, 0.4, warp=warp)))
    vein = np.maximum(line(6, 2, 387, 0.030), 0.55 * line(13, 6, 389, 0.040))
    edge, _, who, _ = worley(7, 5, 391, warp=warp)
    crack = 1 - step(0.0, 0.020, edge)
    c = mix((0.47, 0.75, 0.90), (0.84, 0.96, 1.0), step(-0.35, 0.45, deep + 0.35 * (who - 0.5)))
    c = mix(c, (0.96, 1.0, 1.0), np.clip(0.80 * vein + 0.45 * crack, 0, 1))
    c = mix(c, (0.97, 0.99, 1.0), 0.55 * step(0.15, 0.5, fbm(3, 3, 393, 4)))
    return c, 0.45 * deep + 0.55 * vein - 0.25 * crack, 0.06


def fer():
    big, fine = fbm(5, 5, 211, 5, 0.6), fbm(30, 30, 213, 3)
    rust = step(0.02, 0.30, big + 0.3 * fine)
    c = mix((0.34, 0.35, 0.37), (0.55, 0.56, 0.58), step(-0.3, 0.4, fine))
    c = mix(c, mix((0.42, 0.22, 0.12), (0.66, 0.40, 0.22), step(-0.3, 0.4, fine)), 0.75 * rust)
    return c, 0.5 + 0.3 * fine + 0.3 * rust, 0.004


def ecorce():
    """Écorce : plaques fendues dans le sens de la longueur, lichens sur les bosses."""
    warp = (0.03 * fbm(4, 4, 231, 3), 0.05 * fbm(4, 4, 233, 3))
    edge, _, who, _ = worley(5, 9, 235, warp=warp)
    edge2, _, _, _ = worley(12, 22, 237, warp=warp)
    plate = step(0.02, 0.22, edge) * (0.65 + 0.35 * step(0.0, 0.12, edge2))
    fine = fbm(10, 60, 239, 3)
    c = mix((0.20, 0.16, 0.13), (0.62, 0.52, 0.43), np.clip(plate * (0.75 + 0.4 * fine + 0.3 * (who - 0.5)), 0, 1))
    c = lichens(c, 241, 0.6)
    return c, 0.8 * plate + 0.3 * fine, 0.05


def acier():
    """Métal clair, brossé et rayé : lames, vasques de bronze (teintées)."""
    big, fine = fbm(4, 4, 221, 4, 0.6), fbm(3, 90, 223, 3)
    c = mix((0.60, 0.62, 0.65), (0.88, 0.90, 0.92), step(-0.4, 0.4, fine + 0.5 * big))
    c = mix(c, (0.40, 0.34, 0.30), 0.55 * step(0.12, 0.42, big))
    return c, 0.5 + 0.35 * fine + 0.2 * big, 0.002


def cuir():
    edge, _, who, _ = worley(26, 26, 221, warp=(0.02 * noise(9, 9, 222), 0.02 * noise(9, 9, 223)))
    big = fbm(3, 3, 225, 4)
    h = 0.5 * step(0.0, 0.25, edge) + 0.4 * big
    c = mix((0.44, 0.33, 0.24), (0.78, 0.66, 0.52), step(-0.2, 0.7, h + 0.25 * (who - 0.5)))
    return mix(c, (0.86, 0.80, 0.70), 0.35 * step(0.1, 0.5, big)), h, 0.004


def poisson():
    edge, d, who, _ = worley(34, 34, 231, 0.35)
    big = fbm(3, 6, 233, 4)
    c = mix((0.56, 0.52, 0.44), (0.88, 0.85, 0.76), step(-0.4, 0.4, big + 0.4 * (0.4 - d)))
    return times(c, 0.80 + 0.30 * step(0.0, 0.2, edge)), step(0.0, 0.3, edge) + 0.4 * big, 0.003


def vitre():
    """Petits carreaux dépolis, éclairés du dedans : plus chauds en bas, où est le feu."""
    y, x = np.meshgrid((np.arange(N) + 0.5) / N, (np.arange(N) + 0.5) / N, indexing='ij')
    swirl = fbm(5, 5, 241, 4)
    warm = np.exp(-((x - 0.5) / 0.42) ** 2 - ((y - 0.62) / 0.46) ** 2)
    c = mix((0.62, 0.27, 0.07), (1.0, 0.74, 0.36), np.clip(warm + 0.22 * swirl, 0, 1))
    _, d, who, _ = worley(9, 9, 243)
    c = times(c, 0.90 + 0.14 * step(0.1, 0.5, d))
    return c, swirl, 0.004


def lueur():
    y, x = np.meshgrid((np.arange(N) + 0.5) / N, (np.arange(N) + 0.5) / N, indexing='ij')
    c = mix((0.86, 0.86, 0.86), (1.0, 1.0, 1.0), 0.5 + 0.5 * noise(6, 6, 251))
    return c, None, 0


def verre():
    """Verre soufflé à la bouche : traînées et bulles."""
    swirl = fbm(3, 7, 255, 3, warp=(0.10 * noise(3, 3, 257), 0.10 * noise(3, 3, 259)))
    edge, _, who, _ = worley(9, 9, 271)
    bubble = (who > 0.72) * step(0.62, 0.86, edge / max(edge.max(), 1e-6))
    c = mix((0.62, 0.66, 0.66), (0.98, 1.0, 1.0), step(-0.5, 0.6, swirl))
    return mix(c, (1, 1, 1), 0.8 * bubble), None, 0


def terre():
    big, fine = fbm(4, 4, 261, 5, 0.6), fbm(26, 26, 263, 3)
    edge, _, who, _ = worley(20, 20, 265)
    stone = step(0.10, 0.3, edge) * (who > 0.80)
    c = mix((0.34, 0.27, 0.20), (0.62, 0.52, 0.40), step(-0.4, 0.5, big + 0.4 * fine))
    c = mix(c, (0.70, 0.68, 0.64), 0.8 * stone)
    return c, 0.4 * big + 0.3 * fine + 0.6 * stone, 0.020


def falaise():
    y, x = np.meshgrid((np.arange(N) + 0.5) / N, (np.arange(N) + 0.5) / N, indexing='ij')
    bend = 0.05 * fbm(2, 3, 301, 4)
    band = 0.5 + 0.5 * np.sin(2 * np.pi * (7 * (y + bend) + 0.6 * noise(3, 9, 303)))
    ledge = np.floor((y + bend) * 13 + 0.8 * fbm(4, 4, 305, 3)) % 13
    big = fbm(3, 3, 307, 6, 0.58)
    edge, _, who, _ = worley(7, 11, 309, warp=(0.05 * fbm(5, 5, 311, 3), 0.04 * fbm(5, 5, 313, 3)))
    joints = splits(26, (0.06, 0.26), (0.0012, 0.0036), 317).T                            # fentes debout, courtes
    crack = np.maximum(0.55 * (1 - step(0.0, 0.040, edge)) * step(0.05, 0.35, noise(3, 3, 315)), 0.8 * joints)
    h = 0.45 + 0.26 * band + 0.55 * big + 0.14 * (who - 0.5) - 0.32 * crack + 0.02 * ledge + 0.10 * fbm(20, 34, 316, 3)
    c = mix((0.36, 0.38, 0.41), (0.78, 0.79, 0.80), step(0.1, 1.05, h))
    c = mix(c, (0.62, 0.56, 0.50), 0.35 * step(0.05, 0.5, fbm(3, 5, 317, 3)))
    c = times(c, (1 + 0.14 * noise(120, 120, 319)) * (1 - 0.42 * crack))
    return lichens(c, 321, 0.5, 3), h, 0.16


def neige():
    big, fine = fbm(3, 4, 331, 5, 0.5), noise(150, 150, 333)
    drift = fbm(3, 14, 335, 3)
    h = 0.6 * big + 0.35 * drift
    c = mix((0.80, 0.86, 0.93), (0.985, 0.99, 1.0), step(-0.5, 0.35, h))
    return times(c, 1 + 0.03 * fine), h + 0.02 * fine, 0.07


def glace():
    warp = (0.06 * fbm(4, 4, 341, 3), 0.06 * fbm(4, 4, 343, 3))
    edge, _, who, _ = worley(5, 5, 345, warp=warp)
    edge2, _, _, _ = worley(13, 13, 347, warp=warp)
    deep = fbm(3, 3, 349, 5, 0.55)
    vein = np.maximum(1 - step(0.0, 0.045, edge), 0.6 * (1 - step(0.0, 0.05, edge2)) * step(0.0, 0.3, deep))
    c = mix((0.26, 0.55, 0.70), (0.70, 0.90, 0.97), step(-0.35, 0.5, deep + 0.4 * (who - 0.5)))
    c = mix(c, (0.90, 0.97, 1.0), 0.80 * vein)
    bubble = step(0.35, 0.5, noise(60, 60, 351)) * step(0.1, 0.4, fbm(4, 4, 353, 3))
    c = mix(c, (0.86, 0.95, 1.0), 0.5 * bubble)
    return c, 0.6 * deep + 0.35 * (who - 0.5) - 0.3 * vein, 0.06


def givre():
    """Glace blanchie des chutes gelées et des glaçons : coulées debout, givre au creux."""
    run, fine, big = fbm(14, 2, 361, 4, 0.55), fbm(60, 6, 363, 3), fbm(3, 3, 365, 4)
    c = mix((0.58, 0.80, 0.90), (0.93, 0.98, 1.0), step(-0.35, 0.40, run + 0.35 * fine))
    c = mix(c, (0.98, 1.0, 1.0), 0.65 * step(0.05, 0.45, big))
    return c, 0.6 * run + 0.25 * fine, 0.05


def basalte():
    """Une colonne : son fil suit x ; roche grenue, piquée de bulles, coupée de deux joints et de quelques fentes."""
    y, x = np.meshgrid((np.arange(N) + 0.5) / N, (np.arange(N) + 0.5) / N, indexing='ij')
    big = fbm(5, 3, 361, 6, 0.58)
    long = fbm(2, 9, 363, 3, 0.5)
    bend = 0.010 * noise(3, 3, 362)
    chisel = fbm(26, 3, 364, 2, 0.5)
    joint = np.max([1 - step(0.0015, 0.0045, np.abs((x + bend + 0.004 * noise(4, 7, 366 + k) - at + 0.5) % 1 - 0.5)) for k, at in enumerate((0.21, 0.68))], 0)
    crack = np.maximum(splits(8, (0.10, 0.34), (0.0010, 0.0028), 363), 0.9 * joint)
    pit = step(0.30, 0.55, noise(120, 60, 367)) * step(-0.2, 0.3, fbm(4, 2, 368, 2))
    h = 0.5 + 0.44 * big + 0.16 * long + 0.05 * chisel - 0.50 * crack - 0.22 * pit
    c = mix((0.32, 0.32, 0.335), (0.72, 0.715, 0.715), step(0.12, 0.92, h))
    c = mix(c, (0.52, 0.47, 0.44), 0.22 * step(0.1, 0.5, fbm(4, 2, 369, 3)))
    c = times(c, 1 + 0.12 * noise(200, 100, 370))
    return lichens(times(c, 1 - 0.55 * crack), 371, 0.6), h, 0.022


def cristal():
    warp = (0.05 * noise(5, 5, 381), 0.05 * noise(5, 5, 383))
    edge, _, who, _ = worley(6, 6, 385, warp=warp)
    vein = 1 - step(0.0, 0.05, edge)
    c = mix((0.70, 0.70, 0.70), (0.94, 0.94, 0.94), np.clip(who + 0.3 * noise(4, 4, 387), 0, 1))
    return mix(c, (1, 1, 1), 0.7 * vein), 0.5 * who - 0.3 * vein, 0.02


MAKERS = {k: globals()['os_' if k == 'os' else k] for k in TILE}


def make(folder, names=None):
    os.makedirs(folder, exist_ok=True)
    for name in names or MAKERS:
        t0 = time.time()
        color, height, metres = MAKERS[name]()
        img = Image.fromarray((np.clip(color, 0, 1) * 255 + 0.5).astype(np.uint8))
        img.save(os.path.join(folder, name + '_a.png'), compress_level=1)
        if height is not None:
            n = bumps(np.asarray(height, float), TILE[name], metres)
            Image.fromarray((np.clip(n, 0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(folder, name + '_n.png'), compress_level=1)
        print('%-9s %.1f s  moyenne %.2f' % (name, time.time() - t0, np.asarray(color)[..., :3].mean()), flush=True)


if __name__ == '__main__':
    make(sys.argv[1], sys.argv[2:])
