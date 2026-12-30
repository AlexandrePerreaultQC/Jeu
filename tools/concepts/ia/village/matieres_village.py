"""Matières du décor de village : elles s'ajoutent à celles des lieux (../lieux/matieres.py), même format, tout est calculé.

    python matieres_village.py <dossier> [nom nom …]        (sans nom : toutes, celles des lieux comprises)

frise1 à frise3 : huit bandes sculptées de 12 cm, l'une sous l'autre, qui se répètent en longueur (FRISES dit leur rang) ;
signe1 à signe4 : quatre emblèmes peints ou brûlés, sans fond (SIGNES ; signe4 : les hors-la-loi et les bêtes) ; bout : quatre bouts de rondins sciés ;
fetus et poils : des touffes sans fond, pour les bords de paille et de fourrure. 1 : fer des brumes, 2 : guilde, 3 : os et mer.
"""
import math
import multiprocessing
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '../lieux'), os.path.join(HERE, '../armes')]

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402
from scipy import ndimage  # noqa: E402

import dessin as De  # noqa: E402
import matieres as M  # noqa: E402
from matieres import N, fbm, grain, lichens, mix, noise, splits, step, times, worley  # noqa: E402

HAUT_FRISE = 0.12
FRISES = {1: ('tresse', 'runes', 'anneaux', 'spirales', 'torsade', 'entailles', 'corbeaux', 'cable'),
          2: ('merlons', 'quatrefeuilles', 'losanges', 'pampre', 'arcs', 'tours', 'rosettes', 'perles'),
          3: ('vagues', 'ecailles', 'cordage', 'baleines', 'coquilles', 'mailles', 'ronds', 'poissons')}
SIGNES = {1: ('corbeau', 'betes', 'noeud', 'serpent'), 2: ('tour', 'cles', 'balance', 'soleil'), 3: ('baleine', 'ancre', 'rose', 'poissons'), 4: ('crane', 'masque', 'arete', 'griffes')}

M.TILE.update(vitrail=(0.8, 0.8), chene=(2.4, 0.6), bout=(1.0, 1.0), paille=(1.0, 1.0), chaume=(1.2, 1.2), fetus=(1.0, 0.5), fourrure=(0.5, 0.5), poils=(1.0, 0.5),
              osier=(0.32, 0.32), laine=(0.5, 0.5), brocart=(0.6, 0.6), lisse=(0.5, 0.5), glacis=(0.5, 0.5), croute=(0.4, 0.4), laiton=(0.5, 0.5), dorure=(0.6, 0.6),
              grains=(0.16, 0.16), tuile=(0.8, 0.8), taille=(0.9, 0.9), crepi=(1.6, 1.6), moellon=(1.6, 1.6), appareil=(2.0, 2.0), bardage=(1.92, 2.4), ardoises=(1.6, 1.6), tuiles=(1.6, 1.6), forge=(0.5, 0.5), basane=(0.4, 0.4), **{'frise%d' % k: (0.96, 0.96) for k in (1, 2, 3)}, **{'signe%d' % k: (1.0, 1.0) for k in SIGNES})
M.PAINTS.update(vitrail=dict(rough=0.12, spec=0.7, glow=[0.72, 1.55], rim=0.12), chene=dict(rough=0.72, spec=0.35, bump=0.9), bout=dict(rough=0.86, spec=0.2, bump=0.8), paille=dict(rough=0.92, spec=0.2, bump=1.0),
                chaume=dict(rough=0.92, spec=0.2, bump=1.0), fetus=dict(rough=0.95, spec=0.15, cut=0.40), fourrure=dict(rough=0.95, spec=0.2, bump=0.9),
                poils=dict(rough=0.95, spec=0.2, cut=0.36), osier=dict(rough=0.80, spec=0.3, bump=1.0), laine=dict(rough=1.0, spec=0.08, bump=0.8, two=True),
                brocart=dict(rough=0.70, spec=0.35, bump=0.6, two=True), lisse=dict(rough=0.55, spec=0.35, bump=0.5), glacis=dict(rough=0.16, spec=0.6, bump=0.4),
                croute=dict(rough=0.85, spec=0.2, bump=1.0), laiton=dict(rough=0.36, metal=0.45, spec=0.6, bump=0.7), dorure=dict(rough=0.30, metal=0.45, spec=0.65, bump=0.5), grains=dict(rough=0.75, spec=0.3, bump=1.0),
                tuile=dict(rough=0.82, spec=0.25, bump=0.9), taille=dict(rough=0.86, spec=0.2, bump=0.8), crepi=dict(rough=0.95, spec=0.1, bump=0.9),
                moellon=dict(rough=0.90, spec=0.2, bump=1.2), appareil=dict(rough=0.88, spec=0.2, bump=1.1), bardage=dict(rough=0.78, spec=0.3, bump=1.0),
                ardoises=dict(rough=0.70, spec=0.35, bump=1.0), tuiles=dict(rough=0.84, spec=0.22, bump=1.0),
                forge=dict(rough=0.46, metal=0.40, spec=0.6, bump=0.9), basane=dict(rough=0.62, spec=0.4, bump=0.8, two=True),
                **{'frise%d' % k: dict(rough=0.74, spec=0.35, bump=1.0) for k in (1, 2, 3)}, **{'signe%d' % k: dict(rough=0.80, spec=0.2, blend=True) for k in SIGNES})


# --- Bois, paille, poil ---------------------------------------------------------------------------------

def chene():
    """Planche de chêne sciée puis passée à l'herminette : le fil chaud, des mailles claires, des facettes à peine creusées."""
    h, crack, knot, large = grain(31, 4)
    c = mix((0.44, 0.335, 0.235), (0.90, 0.745, 0.565), step(0.16, 0.90, h + 0.20 * large))
    ray = step(0.34, 0.52, noise(26, 70, 37)) * step(0.0, 0.3, fbm(4, 5, 39, 3))
    c = mix(c, (0.95, 0.84, 0.68), 0.45 * ray)
    c = mix(c, (0.34, 0.235, 0.15), 0.70 * knot)
    c = times(c, 1 - 0.72 * crack)
    facet = noise(7, 4, 41, warp=(0.0, 0.02 * noise(3, 5, 43)))
    return c, h - 0.7 * crack + 1.1 * np.abs(facet), 0.0021


def bout():
    """Quatre bouts sciés : résineux clair, chêne étoilé de gerces, vieux bois gris, bouleau. Le cœur est au milieu de chaque case."""
    half = N // 2
    y, x = np.meshgrid((np.arange(half) + 0.5) / half - 0.5, (np.arange(half) + 0.5) / half - 0.5, indexing='ij')
    out, high = np.zeros((N, N, 3)), np.zeros((N, N))
    looks = (((0.62, 0.44, 0.26), (0.93, 0.78, 0.55), (0.30, 0.20, 0.13), 15), ((0.44, 0.30, 0.18), (0.82, 0.63, 0.42), (0.20, 0.15, 0.11), 22),
             ((0.40, 0.36, 0.32), (0.74, 0.70, 0.64), (0.24, 0.21, 0.19), 19), ((0.66, 0.50, 0.34), (0.95, 0.85, 0.68), (0.86, 0.84, 0.80), 13))
    for q, (low, light, bark, rings) in enumerate(looks):
        rng = np.random.default_rng(301 + q)
        ox, oy = rng.uniform(-0.05, 0.05, 2)
        a = np.arctan2(y - oy, x - ox)
        lump = sum(rng.uniform(0.004, 0.014) / k * np.sin(k * a + rng.uniform(0, 6.3)) for k in (2, 3, 5, 8))
        rim = np.hypot(x, y)
        r = np.hypot(x - ox * (1 - rim / 0.5), y - oy * (1 - rim / 0.5)) * (1 + lump)
        f = (r / 0.47 * rings + 0.12 * noise(6, 6, 311 + q, half)) % 1
        ring = step(0.35, 0.95, f) * (1 - step(0.95, 1.0, f))                                       # le bois d'été, plus sombre au bord de chaque cerne
        c = mix(light, low, 0.62 * ring + 0.30 * (1 - step(0.10, 0.34, r)) + 0.16 * fbm(5, 5, 317 + q, 4, n=half))
        saw = noise(3, 46, 331 + q, half) + 0.6 * noise(4, 90, 337 + q, half)
        c = times(c, 1 + 0.07 * saw)
        crack = np.zeros((half, half))
        for _ in range((7, 13, 11, 6)[q]):
            b, long, wide = rng.uniform(-np.pi, np.pi), rng.uniform(0.12, 0.44), rng.uniform(0.0030, 0.0085)
            near = np.abs((a - b + np.pi) % (2 * np.pi) - np.pi) * np.maximum(r, 0.01)
            start = rng.choice((0.0, 0.0, 0.18))
            crack = np.maximum(crack, (1 - step(0.4, 1.0, near / (wide * np.clip(1 - np.abs(r - start) / long, 0, 1) + 1e-5))) * (r > start) * (r < start + long))
        c = times(c, 1 - 0.75 * crack)
        c = mix(c, bark, step(0.452, 0.466, rim * (1 + 0.6 * lump)))
        i, j = divmod(q, 2)
        out[i * half:(i + 1) * half, j * half:(j + 1) * half] = c
        high[i * half:(i + 1) * half, j * half:(j + 1) * half] = 0.5 + 0.10 * saw - 0.18 * ring - 0.9 * crack
    return out, high, 0.004


FOINS = [(0.90, 0.74, 0.43), (0.78, 0.62, 0.34), (0.96, 0.84, 0.56), (0.66, 0.51, 0.28), (0.84, 0.72, 0.46), (0.70, 0.62, 0.38)]


def couches(count, length, width, tones, seed, ground, mean=0.0, spread=6.3, curl=0.5):
    """Brins posés un à un, du plus bas au plus haut, tournés de mean ± spread : couleur et hauteur, sans couture."""
    rng = np.random.default_rng(seed)
    img = Image.fromarray((np.clip(ground, 0, 1) * 255).astype(np.uint8))
    tall = Image.new('L', (N, N), 0)
    di, dt = ImageDraw.Draw(img), ImageDraw.Draw(tall)
    for k in range(count):
        t = k / count
        x, y, a = rng.random() * N, rng.random() * N, mean + (rng.normal(0, spread) if spread < 3 else rng.uniform(0, spread))
        m, w = rng.uniform(*length) * N, rng.uniform(*width)
        tone = np.asarray(tones[rng.integers(len(tones))]) * (0.40 + 0.62 * t) * rng.uniform(0.86, 1.10)
        rgb, light = tuple(int(v) for v in np.clip(tone, 0, 1) * 255), tuple(int(v) for v in np.clip(tone * 1.22, 0, 1) * 255)
        bend = rng.uniform(-curl, curl)
        pts = np.array([(x + np.cos(a + bend * s) * m * s, y + np.sin(a + bend * s) * m * s) for s in (0, 0.5, 1)])
        for ox in (-N, 0, N):
            for oy in (-N, 0, N):
                q = pts + (ox, oy)
                if q[:, 0].max() < -4 or q[:, 0].min() > N + 4 or q[:, 1].max() < -4 or q[:, 1].min() > N + 4:
                    continue
                q = [tuple(p) for p in q]
                di.line(q, fill=rgb, width=int(round(w)))
                if w > 2.6:
                    di.line([(px - 0.6, py - 0.8) for px, py in q], fill=light, width=1)
                dt.line(q, fill=int(50 + 205 * t), width=int(round(w)))
    return np.asarray(img, float) / 255, ndimage.gaussian_filter(np.asarray(tall, float) / 255, 0.8, mode='wrap')


def paille():
    ground = mix((0.30, 0.22, 0.12), (0.46, 0.35, 0.20), step(-0.3, 0.4, fbm(6, 6, 401, 4)))
    c, h = couches(9500, (0.05, 0.17), (2.0, 4.6), FOINS, 403, ground)
    return times(c, 1 + 0.16 * fbm(3, 3, 405, 3)), h, 0.020


def chaume():
    """Tiges couchées dans le même sens (le long de l'image) : gerbes, bottes, toits."""
    ground = mix((0.32, 0.24, 0.13), (0.50, 0.39, 0.22), step(-0.3, 0.4, fbm(3, 12, 411, 4)))
    c, h = couches(8000, (0.10, 0.34), (2.2, 5.0), FOINS, 413, ground, 0.0, 0.10, 0.12)
    return times(c, 1 + 0.14 * fbm(3, 7, 415, 3)), h, 0.018


def _touffes(draw, big=2):
    """Quatre cases de N/4 par N/2, sans fond ; la couleur déborde dans les trous."""
    img = Image.new('RGBA', (N * big, N * big // 2), (0, 0, 0, 0))
    draw(ImageDraw.Draw(img), *img.size)
    a = np.asarray(img.resize((N, N // 2), Image.LANCZOS), float) / 255
    solid = a[..., 3] > 0.35
    near = ndimage.distance_transform_edt(~solid, return_distances=False, return_indices=True)
    rgb = a[..., :3][near[0], near[1]]
    return np.concatenate([rgb, a[..., 3:]], -1), None, 0


def fetus():
    """Deux touffes de brins fous, deux bouquets d'épis."""
    rng = np.random.default_rng(421)

    def draw(d, W, H):
        for q in range(4):
            base = W * (q + 0.5) / 4
            for k in range((24, 30, 15, 19)[q]):
                t = k / 24
                side = rng.uniform(-1, 1)
                tall = H * rng.uniform(0.40, 0.95) * (1 - 0.25 * abs(side))
                x, w = base + side * W * 0.040, rng.uniform(3.0, 6.0) * (1.0 if q < 2 else 0.8)
                lean = side * W * 0.080 + rng.normal(0, W * 0.012)
                tone = np.asarray(FOINS[rng.integers(len(FOINS))]) * (0.72 + 0.40 * t) * rng.uniform(0.9, 1.12)
                kink = rng.uniform(0.5, 0.9) if q < 2 and rng.random() < 0.4 else 2.0
                pts = []
                for s in np.linspace(0, 1, 7):
                    over = max(s - kink, 0) * W * 0.16 * np.sign(lean)
                    pts.append((np.clip(x + lean * s ** 1.6 + over, W * q / 4 + 4, W * (q + 1) / 4 - 4), H - tall * (s - 0.55 * max(s - kink, 0))))
                rgb = lambda k_: tuple(int(v) for v in np.clip(tone * k_, 0, 1) * 255) + (255,)
                for a, b, s in zip(pts[:-1], pts[1:], np.linspace(0.66, 1.08, 6)):
                    d.line((a, b), fill=rgb(s), width=int(round(w * (1.2 - 0.4 * s))))
                if q >= 2:                                                                            # l'épi : des grains en chevrons, de longues barbes
                    p, r = np.array(pts[-1]), np.array(pts[-1]) - np.array(pts[-2])
                    r = r / max(np.hypot(*r), 1e-6)
                    n = np.array((-r[1], r[0]))
                    for g in range(9):
                        c = p + r * (g * 9.5 - 34)
                        for s in (-1, 1):
                            e = c + n * s * 7.5 * (1 - 0.04 * g)
                            d.line((tuple(e), tuple(e + r * 52 + n * s * 12)), fill=rgb(0.92), width=2)
                    for g in range(9):
                        c = p + r * (g * 9.5 - 34)
                        for s in (-1, 1):
                            e = c + n * s * 6.5 * (1 - 0.05 * g)
                            d.polygon([tuple(e - r * 9), tuple(e + n * s * 6), tuple(e + r * 11), tuple(e - n * s * 5)], fill=rgb(0.86 + 0.05 * (g % 3) + 0.12 * (s > 0)))
    return _touffes(draw)


GRIS = [(0.60, 0.57, 0.54), (0.48, 0.45, 0.42), (0.72, 0.69, 0.65), (0.38, 0.35, 0.33), (0.80, 0.78, 0.74)]


def fourrure():
    """Poil couché le long de l'image, racines sombres, jarres claires : à teinter."""
    clump = fbm(5, 9, 431, 4)
    ground = mix((0.18, 0.16, 0.15), (0.34, 0.31, 0.29), step(-0.3, 0.4, clump))
    c, h = couches(15000, (0.05, 0.13), (1.2, 2.6), GRIS, 433, ground, 0.0, 0.20, 0.35)
    return times(c, 1.04 + 0.42 * clump), 0.7 * h + 0.5 * clump, 0.016


def poils():
    """Quatre mèches pour les bords d'une peau : le pied en bas de l'image."""
    rng = np.random.default_rng(441)

    def draw(d, W, H):
        for q in range(4):
            base = W * (q + 0.5) / 4
            for k in range(120):
                t, side = k / 120, rng.uniform(-1, 1)
                tall = H * rng.uniform(0.45, 0.96) * (1 - 0.38 * abs(side) ** 2) * (1 - 0.22 * t)
                x, lean = base + side * W * 0.085, side * W * 0.022 + rng.normal(0, W * 0.010) + W * 0.010 * math.sin(6 * side + q)
                tone = np.asarray(GRIS[rng.integers(len(GRIS))]) * (0.66 + 0.52 * t)
                for a, b in zip(np.linspace(0, 1, 7)[:-1], np.linspace(0, 1, 7)[1:]):
                    at = lambda s: (np.clip(x + lean * s * s, W * q / 4 + 2, W * (q + 1) / 4 - 2), H - tall * s)
                    d.line((at(a), at(b)), fill=tuple(int(v) for v in np.clip(tone * (0.62 + 0.52 * b), 0, 1) * 255) + (255,), width=max(1, int(round(7.0 * (1 - b) ** 0.8 + 1))))
    return _touffes(draw)


def osier():
    """Vannerie serrée : huit montants, vingt-quatre rangs de brins qui passent devant, derrière."""
    y, x = np.meshgrid((np.arange(N) + 0.5) / N, (np.arange(N) + 0.5) / N, indexing='ij')
    x, y = x + 0.004 * noise(8, 8, 451), y + 0.0025 * noise(8, 12, 453)
    posts, rows = 8, 24
    r = np.floor(y * rows)
    over = np.cos(2 * np.pi * x * posts / 2 + np.pi * (r % 2))                                       # +1 : le brin est devant le montant
    fy = (y * rows) % 1 - 0.5
    strand = np.sqrt(np.clip(1 - (fy / 0.48) ** 2, 0, 1)) * (1 - 0.26 * (1 - step(0.02, 0.10, np.abs(fy))))    # deux brins jumeaux par rang
    fx = np.abs((x * posts) % 1 - 0.5) if posts % 2 else np.minimum((x * posts) % 1, 1 - (x * posts) % 1)
    post = np.sqrt(np.clip(1 - (fx / 0.15) ** 2, 0, 1)) * step(-0.2, -0.6, over)
    high = strand * (0.66 + 0.34 * over)
    h = np.maximum(high, 0.72 * post)
    rng = np.random.default_rng(455)
    tone = rng.uniform(0.80, 1.12, rows)[(r % rows).astype(int)]
    fibre = 1 + 0.12 * noise(10, 200, 457)
    c = times(mix((0.24, 0.155, 0.08), (0.88, 0.69, 0.43), step(0.02, 0.88, h)), tone * fibre)
    c = np.where((0.72 * post > high)[..., None], times(mix((0.24, 0.155, 0.08), (0.74, 0.55, 0.33), post), fibre), c)
    return c, h, 0.0055


# --- Étoffes, terre cuite, métal, vivres ------------------------------------------------------------------

def laine():
    y, x = np.meshgrid((np.arange(N) + 0.5) / N, (np.arange(N) + 0.5) / N, indexing='ij')
    x, y = x + 0.0012 * noise(20, 20, 461), y + 0.0012 * noise(20, 20, 463)
    k = 112
    twill = 0.5 + 0.5 * np.cos(2 * np.pi * (x * k + y * k * 0.5))
    weft = 0.5 + 0.5 * np.cos(2 * np.pi * y * k)
    fuzz, slub = noise(170, 170, 465), fbm(6, 60, 467, 3)
    h = 0.55 * twill + 0.35 * weft + 0.25 * fuzz + 0.35 * slub
    c = mix((0.66, 0.64, 0.61), (0.97, 0.96, 0.93), step(-0.1, 1.0, h))
    return times(c, 1 + 0.10 * fbm(4, 4, 469, 4)), h, 0.0016


def brocart():
    """Damas : des tours et des rosettes dans un treillis d'ogives, mates sur fond satiné."""
    k = 4
    side = 0.60 / k                                                                                    # quatre motifs en travers
    d = De.Dessin(0.60, 0.60, 0, 0, 0.60 / (2 * N))
    tour = np.array(TOUR) / TOUR_HAUT
    for i in range(-1, k + 1):
        for j in range(-1, 2 * k + 1):
            cx, cy = (i + 0.5 * (j % 2) + 0.5) * side, j * side / 2 + side / 4
            s = np.linspace(0, 1, 26)
            for m in (-1, 1):                                                                          # l'ogive : deux courbes en S par case
                d.stroke(np.stack([cx + m * side * 0.5 * np.sin(np.pi * s / 1.0) ** 0.85, cy - side * 0.5 + side * s], 1), 0.0042)
            if j % 2 == 0:
                d.area(tour * side * 0.40 + (cx, cy - side * 0.20))
            else:
                for p in De.petals(6, side * 0.19, side * 0.10, 0.18):
                    d.area(p + (cx, cy))
                d.disk(cx, cy, side * 0.030)
    m = np.asarray(d.img.resize((N, N), Image.LANCZOS), float) / 255
    y, x = np.meshgrid(np.arange(N), np.arange(N), indexing='ij')
    thread = 0.5 + 0.5 * np.where(m > 0.5, np.sin(y * 2 * np.pi * 256 / N), np.sin(x * 2 * np.pi * 256 / N))
    c = mix((0.60, 0.59, 0.58), (0.98, 0.95, 0.88), m)
    c = times(c, 0.90 + 0.12 * thread + 0.10 * fbm(4, 4, 473, 4))
    return c, 0.6 * m + 0.2 * thread + 1.2 * fbm(3, 3, 475, 3), 0.0024


def lisse():
    big, fine = fbm(4, 4, 481, 5, 0.55), noise(150, 150, 483)
    speck = step(0.45, 0.62, noise(90, 90, 485))
    c = mix((0.86, 0.85, 0.83), (1.0, 1.0, 0.99), step(-0.5, 0.5, big))
    return times(c, 1 + 0.025 * fine - 0.10 * speck), 0.6 * big + 0.12 * fine, 0.0030


def glacis():
    c, h, m = lisse()
    run = step(0.0, 0.5, fbm(22, 3, 487, 3))
    return times(c, 1 - 0.12 * run), h + 0.2 * run, m


def croute():
    """Croûte de pain ou de fromage : bosses, farine dans les creux, bords plus cuits."""
    big, fine = fbm(5, 5, 491, 5, 0.58), noise(130, 130, 493)
    crack, _, who, _ = worley(9, 9, 495, warp=(0.05 * fbm(6, 6, 497, 3), 0.05 * fbm(6, 6, 499, 3)))
    split = (1 - step(0.0, 0.06, crack)) * step(-0.1, 0.3, noise(4, 4, 501))
    c = mix((0.52, 0.29, 0.13), (0.90, 0.66, 0.36), step(-0.45, 0.5, big + 0.2 * fine))
    c = mix(c, (0.96, 0.90, 0.78), 0.55 * step(0.12, 0.45, fbm(8, 8, 503, 4)) + 0.4 * split)
    return times(c, 1 + 0.10 * fine), 0.7 * big + 0.15 * fine - 0.5 * split, 0.008


def laiton():
    """Laiton martelé : de larges facettes douces, brillant sur les bosses, terni par endroits."""
    warp = (0.03 * noise(9, 9, 513), 0.03 * noise(9, 9, 515))
    _, d, who, (ox, oy) = worley(13, 13, 511, warp=warp)
    lean = ndimage.gaussian_filter(ox * np.cos(who * 6.3) + oy * np.sin(who * 6.3), 9, mode='wrap')
    big, fine = fbm(4, 4, 517, 4, 0.55), fbm(8, 120, 519, 3)
    h = 0.5 + 0.55 * lean + 0.25 * big
    c = mix((0.70, 0.50, 0.24), (1.0, 0.84, 0.50), step(0.15, 0.85, h + 0.05 * fine))
    c = mix(c, (0.44, 0.35, 0.21), 0.55 * step(0.10, 0.50, fbm(5, 5, 521, 5)))
    return times(c, 1 + 0.05 * fine), h, 0.0045


def dorure():
    """Bronze doré, poli par les mains : des ondulations très douces, de fines rayures, un peu de patine dans de rares piqûres."""
    big, broad = fbm(3, 3, 1031, 4, 0.5), noise(9, 9, 1033)
    brush, fine = fbm(5, 170, 1035, 3), noise(120, 120, 1037)
    pit = step(0.52, 0.72, noise(46, 46, 1039)) * step(0.1, 0.5, fbm(5, 5, 1041, 3))
    h = 0.5 + 0.35 * big + 0.12 * broad + 0.05 * brush - 0.25 * pit
    c = mix((0.80, 0.56, 0.24), (1.0, 0.79, 0.40), step(-0.55, 0.55, big + 0.25 * broad))
    c = mix(c, (0.50, 0.37, 0.20), 0.55 * pit)
    return times(c, 1 + 0.035 * brush + 0.015 * fine), h, 0.0030


def forge():
    """Fer noirci à la forge : coups de marteau en facettes, calamine bleutée, à peine de rouille dans les creux."""
    warp = (0.03 * noise(9, 9, 541), 0.03 * noise(9, 9, 543))
    _, d, who, (ox, oy) = worley(15, 15, 545, warp=warp)
    lean = ndimage.gaussian_filter(ox * np.cos(who * 6.3) + oy * np.sin(who * 6.3), 6, mode='wrap')
    big, fine = fbm(4, 4, 547, 5, 0.6), fbm(40, 40, 549, 3, 0.6)
    h = 0.5 + 0.60 * lean + 0.22 * big + 0.10 * fine
    c = mix((0.40, 0.41, 0.44), (0.88, 0.89, 0.92), step(0.10, 0.95, h))
    c = mix(c, (0.50, 0.56, 0.66), 0.35 * step(0.0, 0.5, big))
    c = mix(c, (0.62, 0.40, 0.27), 0.55 * step(0.30, 0.60, fbm(6, 6, 551, 5, 0.6) + 0.3 * fine))
    return times(c, 1 + 0.06 * fine), h, 0.0048


def basane():
    """Cuir de sellier : grain serré, plis souples, dessus lustré."""
    edge, _, who, _ = worley(90, 90, 561, warp=(0.006 * noise(20, 20, 563), 0.006 * noise(20, 20, 565)))
    fold = 0.45 * (1 - step(0.0, 0.05, np.abs(fbm(5, 9, 567, 3, 0.55))))
    big = fbm(4, 4, 569, 4)
    h = 0.35 * step(0.0, 0.30, edge) + 0.35 * big - 0.40 * fold
    c = mix((0.52, 0.46, 0.41), (0.96, 0.92, 0.87), step(-0.45, 0.60, h))
    return times(c, 1 + 0.06 * noise(120, 120, 571)), h, 0.0022


def grains():
    edge, d, who, (ox, oy) = worley(30, 30, 531, 0.7, warp=(0.006 * noise(9, 9, 533), 0.006 * noise(9, 9, 535)))
    dome = np.sqrt(np.clip(1 - (d / 0.66) ** 2, 0, 1)) * step(0.0, 0.22, edge)
    c = times(mix((0.42, 0.36, 0.30), (1.0, 0.98, 0.94), dome), 0.78 + 0.34 * who)
    return c, dome + 0.35 * who, 0.0042


# --- Bandes sculptées ----------------------------------------------------------------------------------------

def _relief(m, rayon, bois, creux=0.55, bord=0.45):
    """D'un tracé (1 : en réserve, 0 : creusé) à du bois taillé : bourrelets arrondis, creux noircis, arêtes polies. rayon : en points ;
    bois : (fil, fentes, taches) de la planche, à la taille du tracé."""
    pad = 64
    q = np.pad(m, ((pad, pad), (0, 0)), mode='edge')
    q = np.concatenate([q[:, -pad:], q, q[:, :pad]], 1)
    inside = ndimage.distance_transform_edt(q > 0.5)
    h = np.sqrt(np.clip(1 - (1 - np.minimum(inside / rayon, 1)) ** 2, 0, 1))
    h = ndimage.gaussian_filter(h, 0.8)[pad:-pad, pad:-pad]
    ao = np.clip(ndimage.gaussian_filter(h, rayon * 0.9, mode='wrap') - h, 0, 1)
    wood, crack, large = bois
    tone = mix((0.60, 0.565, 0.52), (0.98, 0.94, 0.88), step(0.12, 0.92, wood + 0.16 * large))
    lap = np.clip(h - ndimage.gaussian_filter(h, 2.2, mode='wrap'), 0, 1)
    c = times(tone, np.clip(1 - creux * (1 - h) - 1.1 * ao + bord * lap, 0.12, 1.25))
    return np.clip(times(c, 1 - 0.55 * crack * h), 0, 1), h + 0.10 * wood


class Bande:
    """Une feuille de 0,96 par 0,12 m où tout ce qu'on trace se répète tous les 0,96 m."""
    LONG, S = 0.96, 4

    def __init__(self):
        self.d = De.Dessin(self.LONG * 1.5, HAUT_FRISE, -self.LONG * 0.25, -HAUT_FRISE / 2, self.LONG / (N * self.S))

    def every(self, pace, fn, shift=0.0):
        """fn(dessin, x, k) à chaque pas, marges comprises."""
        k0 = -int(math.ceil(self.LONG * 0.25 / pace)) - 1
        for k in range(k0, int(math.ceil(self.LONG * 1.25 / pace)) + 1):
            fn(self.d, (k + 0.5) * pace + shift, k)
        return self

    def rails(self, y=0.052, wide=0.0050):
        for s in (-1, 1):
            self.d.stroke([(-1.0, s * y), (2.0, s * y)], wide)
        return self

    def image(self):
        w = N * self.S
        big = np.asarray(self.d.img, float)
        x0 = int(round(self.LONG * 0.25 / self.d.step))
        big = big[-(N // 8) * self.S:, x0:x0 + w]
        return big.reshape(N // 8, self.S, N, self.S).mean((1, 3)) / 255


def _tresse(brins, ample, pas, large, jeu=0.0042, k=2.0):
    """Brins sans fin qui passent dessus, dessous (N x N/8) : 1 où un brin se voit, 0 dans les creux et entre deux brins."""
    s = 3
    y, x = np.meshgrid((np.arange(N // 8 * s) + 0.5) / s * 0.96 / N - HAUT_FRISE / 2, (np.arange(N * s) + 0.5) / s * 0.96 / N, indexing='ij')
    ph = [2 * np.pi * (x / pas + b / brins) for b in range(brins)]
    path = [ample * np.sin(p) for p in ph]
    slope = [np.hypot(1, ample * 2 * np.pi / pas * np.cos(p)) for p in ph]
    far = np.stack([np.abs(y - q) / g for q, g in zip(path, slope)])
    level = np.stack([np.sin(k * p + 0.4) for p in ph])
    order = np.argsort(level, 0)
    m = np.zeros(x.shape)
    for r in range(brins):
        d = np.take_along_axis(far, order[r:r + 1], 0)[0]
        m = np.where(d < large / 2 + jeu, 0.0, m)
        m = np.where(d < large / 2, 1.0, m)
    return m.reshape(N // 8, s, N, s).mean((1, 3))


def _rails(m, y=0.052, wide=0.0050):
    v = np.abs((np.arange(N // 8) + 0.5) * 0.96 / N - HAUT_FRISE / 2)[:, None]
    return np.maximum(m, np.broadcast_to(1 - step(wide / 2 - 0.0006, wide / 2 + 0.0006, np.abs(v - y)), m.shape))


# Une tour à créneaux, sa porte ; le pied en (0, 0), hauteur 0,0275.
TOUR = [(-0.0100, 0.0), (0.0100, 0.0), (0.0100, 0.0190), (0.0122, 0.0190), (0.0122, 0.0275), (0.0072, 0.0275), (0.0072, 0.0235), (0.0026, 0.0235), (0.0026, 0.0275), (-0.0026, 0.0275),
        (-0.0026, 0.0235), (-0.0072, 0.0235), (-0.0072, 0.0275), (-0.0122, 0.0275), (-0.0122, 0.0190), (-0.0100, 0.0190)]
TOUR_HAUT = 0.0275


def tour(d, x, y, high, value=1.0):
    """Une tour crénelée, porte et meurtrière ouvertes, le pied en (x, y)."""
    k = high / TOUR_HAUT
    d.area(np.array(TOUR) * k + (x, y), value)
    porte = np.vstack([[(-0.0036, 0), (0.0036, 0)], De.arc(0, 0.0078, 0.0036, 0, 180, 10)])
    d.area(porte * k + (x, y), 0.0)
    d.area(np.array([(-0.0009, 0.0145), (0.0009, 0.0145), (0.0009, 0.0195), (-0.0009, 0.0195)]) * k + (x, y), 0.0)
    return d


def cable():
    """Un câble rond : des torons en biais."""
    y, x = np.meshgrid((np.arange(N // 8) + 0.5) * 0.96 / N - HAUT_FRISE / 2, (np.arange(N) + 0.5) * 0.96 / N, indexing='ij')
    r = 0.046
    round_ = np.sqrt(np.clip(1 - (y / r) ** 2, 0, 1))
    phase = (x / 0.04 + np.arcsin(np.clip(y / r, -1, 1)) / np.pi * 1.6) % 1
    return round_ * np.sin(np.pi * phase) ** 0.55


def _frises1():
    a = _rails(_tresse(3, 0.031, 0.24, 0.0205))
    b = Bande().rails()
    words = ['garde.le.feu', 'la.brume.se.leve', 'reviens.par.ici']
    x = 0.0
    for w, wide in zip(words, (0.26, 0.36, 0.34)):
        for off in (-0.96, 0, 0.96):
            for q in De.runes(w, 0.058, x + wide / 2 + off, 0, 0.42):
                b.d.stroke(q, 0.0064)
        x += wide
    c = Bande().rails()

    def ring(d, x, k):
        d.knot([De.arc(x, 0, 0.027, 0, 360, 60)[:-1], De.smooth([(x - 0.046, 0.036), (x, 0.008), (x + 0.046, -0.036), (x + 0.038, -0.040), (x, -0.008), (x - 0.038, 0.040)], 3)], 0.0110, 0.0032)
    c.every(0.12, ring)
    s = Bande().rails()

    def scroll(d, x, k):
        up = 1 if k % 2 else -1
        d.stroke(De.spiral(x, 0, 0.034, 2.1, math.pi if up > 0 else 0.0, 1)[::1], np.linspace(0.0095, 0.0050, 70))
        q = np.linspace(0, 1, 14)
        d.stroke(np.stack([x + 0.034 + 0.012 * q, 0.030 * up * np.sin(np.pi * q)], 1), 0.0075)
        d.disk(x + 0.040, -0.034 * up, 0.0068)
        d.disk(x + 0.040, 0.036 * up, 0.0052)
    s.every(0.08, scroll)
    t = _rails(_tresse(2, 0.024, 0.16, 0.0230))
    e = Bande()

    def notch(d, x, k):
        for w in (-1, 1):
            d.area([(x - 0.027, w * 0.050), (x + 0.027, w * 0.050), (x, w * 0.006)])
            d.area([(x - 0.012, w * 0.044), (x + 0.012, w * 0.044), (x, w * 0.024)], 0.0)
        d.disk(x + 0.030, 0, 0.0085)
        d.disk(x + 0.030, 0, 0.0036, 0.0)
    e.every(0.06, notch)
    v = Bande().rails(0.054, 0.004)

    def raven(d, x, k):
        De.corbeau(d, lambda P: np.asarray(P, float) * (0.115, 0.115) + (x - 0.052, -0.004), 0.62)
    v.every(0.16, raven)
    return [a, b.image(), c.image(), s.image(), t, e.image(), v.image(), cable()]


def _frises2():
    m = Bande().rails(0.054, 0.004)

    def merlon(d, x, k):
        d.area([(x - 0.021, -0.050), (x + 0.021, -0.050), (x + 0.021, 0.036), (x - 0.021, 0.036)])
        d.area([(x - 0.026, 0.024), (x + 0.026, 0.024), (x + 0.026, 0.036), (x - 0.026, 0.036)])
        d.stroke([(x, -0.026), (x, 0.012)], 0.0052, 0.0)
        d.area([(x + 0.021, -0.050), (x + 0.039, -0.050), (x + 0.039, -0.008), (x + 0.021, -0.008)])
    m.every(0.06, merlon)
    q = Bande().rails()

    def four(d, x, k):
        d.ring(x, 0, 0.040, 0.0052)
        d.area(De.foil(4, 0.035, 45) + (x, 0))
        d.area(De.foil(4, 0.024, 45) + (x, 0), 0.0)
        d.disk(x, 0, 0.0080)
        for w in (-1, 1):
            d.area([(x + 0.048, w * 0.030), (x + 0.055, w * 0.040), (x + 0.041, w * 0.040)])
    q.every(0.096, four)
    z = Bande().rails()

    def loz(d, x, k):
        P = np.array([(-0.036, 0), (0, 0.042), (0.036, 0), (0, -0.042)])
        d.area(P + (x, 0)).area(P * 0.74 + (x, 0), 0.0).area(P * 0.46 + (x, 0))
        for w in (-1, 1):
            d.disk(x + 0.040, w * 0.032, 0.0058)
    z.every(0.08, loz)
    p = Bande().rails(0.054, 0.004)
    xs = np.linspace(-0.3, 1.3, 900)
    p.d.stroke(np.stack([xs, 0.024 * np.sin(2 * np.pi * xs / 0.24)], 1), 0.0062)

    def leaf(d, x, k):
        up = 1 if k % 2 == 0 else -1
        c = np.array((x, up * -0.012))
        for a, r in ((90, 0.030), (35, 0.026), (145, 0.026), (-10, 0.019), (190, 0.019)):
            w = math.radians(a)
            P = De.petals(1, r, r * 0.62, 0.0, 0.0)[0]
            P = P @ np.array([(math.cos(w), math.sin(w)), (-math.sin(w), math.cos(w))])
            d.area(P * (1, -up) + c)
        d.stroke([c, c + (0, up * 0.032)], 0.0042)
        g = np.array((x + 0.060, up * 0.030))
        for i, j in ((0, 0), (-1, 0), (1, 0), (-0.5, -0.85), (0.5, -0.85), (0, -1.7)):
            d.disk(g[0] + i * 0.0105, g[1] + up * j * 0.0105, 0.0054)
    p.every(0.12, leaf)
    a = Bande().rails(0.055, 0.004)

    def arch(d, x, k):
        w = 0.028
        for s in (-1, 1):
            d.stroke([(x + s * w, -0.052), (x + s * w, 0.006)], 0.0058)
            d.area([(x + s * w - 0.007, 0.002), (x + s * w + 0.007, 0.002), (x + s * w + 0.007, 0.009), (x + s * w - 0.007, 0.009)])
            d.stroke(De.arc(x - s * w * 0.55, 0.006, w * 1.55, 90 - s * 90, 90 - s * 21, 14), 0.0058)
        d.area(De.foil(3, 0.012, 90) + (x, 0.014))
        d.area(De.foil(3, 0.0060, 90) + (x, 0.014), 0.0)
    a.every(0.056 * 0.96 / 0.952, arch)
    t = Bande().rails(0.054, 0.004)

    def towers(d, x, k):
        tour(d, x, -0.046, 0.090)
        d.ring(x + 0.048, -0.004, 0.0155, 0.0046)
        d.disk(x + 0.048, -0.004, 0.0060)
    t.every(0.096, towers)
    r = Bande().rails()

    def rose(d, x, k):
        for P in De.petals(8, 0.036, 0.018, 0.22):
            d.area(P + (x, 0))
        d.disk(x, 0, 0.0100, 0.0).disk(x, 0, 0.0075)
        d.stroke([(x + 0.048, -0.034), (x + 0.048, 0.034)], 0.0052)
        d.disk(x + 0.048, 0, 0.0090)
    r.every(0.096, rose)
    b = Bande().rails(0.040, 0.012)

    def bead(d, x, k):
        d.disk(x, 0, 0.0195)
        for w in (-1, 1):
            d.stroke([(x + 0.030 + w * 0.0045, -0.017), (x + 0.030 + w * 0.0045, 0.017)], 0.0060)
    b.every(0.06, bead)
    return [o.image() for o in (m, q, z, p, a, t, r, b)]


def _poisson(d, x, y, k, way=1, value=1.0):
    """Un poisson de profil, long de 0,10 k, la tête vers way."""
    at = lambda P: np.asarray(P, float) * (way * k, k) + (x, y)
    top = [(0.050, 0.000), (0.036, 0.012), (0.012, 0.0175), (-0.016, 0.011), (-0.032, 0.0042), (-0.052, 0.017), (-0.047, 0.0), (-0.052, -0.017), (-0.032, -0.0042), (-0.016, -0.012), (0.012, -0.0165), (0.036, -0.011)]
    d.area(at(De.smooth(top, 2)), value)
    d.area(at([(0.012, 0.015), (-0.004, 0.028), (-0.018, 0.010)]), value)
    d.stroke(at(De.arc(0.022, 0, 0.015, 110, 250, 12)), 0.0016 * k, 1 - value)
    d.disk(*at([(0.037, 0.0035)])[0], 0.0022 * k, 1 - value)
    for u in (0.006, -0.006, -0.018):
        d.stroke(at(De.arc(u + 0.006, 0, 0.009, 120, 240, 8)), 0.0013 * k, 1 - value)
    return d


def baleine(d, x, y, k, way=1, value=1.0):
    """Une baleine de profil, longue de 0,30 k, qui souffle."""
    at = lambda P: np.asarray(P, float) * (way * k, k) + (x, y)
    corps = De.curve([(0.150, 0.004), (0.146, 0.030), (0.118, 0.050), (0.060, 0.054), (0.000, 0.040), (-0.055, 0.016), (-0.095, 0.010), (-0.124, 0.034), (-0.152, 0.052), (-0.150, 0.030), (-0.138, 0.012),
                      (-0.156, 0.000), (-0.150, -0.014), (-0.122, -0.006), (-0.098, -0.010), (-0.050, -0.034), (0.010, -0.050), (0.080, -0.048), (0.130, -0.030)], 160, True)
    d.area(at(corps), value)
    d.stroke(at(De.curve([(0.150, 0.000), (0.110, -0.010), (0.072, -0.004), (0.060, 0.006)], 30)), 0.0030 * k, 1 - value)
    d.disk(*at([(0.070, 0.018)])[0], 0.0040 * k, 1 - value)
    d.area(at(De.smooth([(0.050, -0.020), (0.022, -0.030), (-0.004, -0.056), (0.016, -0.054), (0.054, -0.036)], 2)), 1 - value)
    d.area(at(De.smooth([(0.047, -0.023), (0.024, -0.033), (0.004, -0.053), (0.018, -0.050), (0.050, -0.036)], 2)), value)
    for q in range(5):
        d.stroke(at([(0.118 - 0.016 * q, -0.018 - 0.0015 * q), (0.104 - 0.022 * q, -0.046 + 0.0006 * q)]), 0.0020 * k, 1 - value)
    for s in (-1, 1):
        d.stroke(at(De.curve([(0.084, 0.058), (0.084 + 0.006 * s, 0.078), (0.084 + 0.020 * s, 0.090), (0.084 + 0.032 * s, 0.080)], 20)), 0.0040 * k, value)
    return d


def _frises3():
    v = Bande()

    def wave(d, x, k):
        d.stroke(De.spiral(x, 0.006, 0.031, 1.7, -0.6, 1), np.linspace(0.0105, 0.0055, 70))
        d.stroke(De.curve([(x + 0.026, -0.012), (x + 0.046, -0.034), (x + 0.074, -0.038), (x + 0.092, -0.020)], 20), 0.0105)
        d.area(De.curve([(x + 0.030, -0.052), (x + 0.056, -0.047), (x + 0.082, -0.052)], 10))
    v.every(0.096, wave)
    v.d.stroke([(-1, -0.054), (2, -0.054)], 0.006)
    v.d.stroke([(-1, 0.054), (2, 0.054)], 0.004)
    e = Bande()
    for row in range(5):                                                                                   # du haut vers le bas : l'écaille du dessus couvre
        y = -0.060 + 0.027 * row

        def scale(d, x, k, y=y):
            d.disk(x, y + 0.014, 0.0225, 0.0).disk(x, y + 0.014, 0.0205)
            d.stroke(De.arc(x, y + 0.014, 0.0125, 200, 340, 12), 0.0022, 0.0)
        e.every(0.04, scale, 0.02 * (row % 2))
    c = _rails(_tresse(2, 0.017, 0.10, 0.0290, 0.0026), 0.052, 0.005)
    b = Bande().rails(0.055, 0.003)

    def sea(d, x, k):
        baleine(d, x, 0.004, 0.62, 1)
        bx = x + 0.150
        d.area([(bx - 0.030, -0.022), (bx + 0.030, -0.022), (bx + 0.042, -0.006), (bx - 0.042, -0.006)])
        d.stroke([(bx, -0.008), (bx, 0.044)], 0.0032)
        d.area(De.smooth([(bx + 0.004, 0.042), (bx + 0.032, 0.012), (bx + 0.004, 0.004)], 1))
        d.area([(bx - 0.005, 0.036), (bx - 0.022, 0.004), (bx - 0.005, 0.004)])
        for s in range(6):
            d.stroke(De.arc(x - 0.10 + 0.055 * s, -0.047, 0.015, 20, 160, 9), 0.0034)
    b.every(0.32, sea)
    q = Bande().rails(0.054, 0.004)

    def shell(d, x, k):
        for a in range(-3, 4):
            w = math.radians(90 + a * 20)
            tip = np.array((math.cos(w), math.sin(w))) * (0.070 - 0.0016 * a * a)
            d.stroke([(x, -0.036), (x + tip[0], -0.036 + tip[1])], [0.003, 0.0155])
        for a in np.arange(-2.5, 3):
            w = math.radians(90 + a * 20)
            d.stroke([(x + 0.012 * math.cos(w), -0.036 + 0.012 * math.sin(w)), (x + 0.080 * math.cos(w), -0.036 + 0.080 * math.sin(w))], 0.0030, 0.0)
        d.area([(x - 0.014, -0.044), (x + 0.014, -0.044), (x + 0.009, -0.030), (x - 0.009, -0.030)])
    q.every(0.08, shell)
    n = Bande()

    def mesh(d, x, k):
        for s in (-1, 1):
            d.stroke([(x - 0.032, -0.064 * s), (x + 0.032, 0.064 * s)], 0.0052)
        for w in (-0.064, 0, 0.064):
            d.disk(x, w, 0.0080)
    n.every(0.064, mesh)
    r = Bande().rails()

    def eye(d, x, k):
        d.ring(x, 0, 0.026, 0.0052).ring(x, 0, 0.0145, 0.0044).disk(x, 0, 0.0052)
        for w in (-1, 1):
            d.disk(x + 0.040, w * 0.022, 0.0052)
    r.every(0.08, eye)
    f = Bande().rails(0.054, 0.004)
    f.every(0.12, lambda d, x, k: _poisson(d, x, 0.018 if k % 2 else -0.018, 1.06, 1 if k % 2 else -1))
    return [v.image(), e.image(), c, b.image(), q.image(), n.image(), r.image(), f.image()]


def _frise(k):
    """Les huit bandes d'une famille, l'une sous l'autre, chacune taillée à part."""
    rows, t = (_frises1, _frises2, _frises3)[k - 1](), N // 8
    out, high = np.zeros((N, N, 3)), np.zeros((N, N))
    wood, crack, _, large = grain(61 + 7 * k, 2)
    for r, part in enumerate(rows):
        here = slice(r * t, (r + 1) * t)
        if FRISES[k][r] == 'cable':                                                                        # déjà en relief
            c, h = times(np.broadcast_to(np.array((0.92, 0.88, 0.82)), (t, N, 3)), 0.18 + 0.82 * part), part
        else:
            c, h = _relief(part, 7.0, (wood[here], crack[here], large[here]))
        out[here], high[here] = c, h
    if k == 3:                                                                                             # os gravé : l'encre reste dans les creux
        ink = 1 - ndimage.gaussian_filter(np.concatenate(rows, 0), 0.7)
        bone, _, _ = M.os_()
        out = mix(times(bone, 0.80 + 0.24 * high), (0.20, 0.19, 0.20), 0.70 * ink)
    return out, high, 0.0060


def frise1():
    return _frise(1)


def frise2():
    return _frise(2)


def frise3():
    return _frise(3)


# --- Emblèmes sans fond ----------------------------------------------------------------------------------------

def _signe(draws, seed):
    """Quatre emblèmes de 0,5 m, deux par deux : peints à la brosse, un peu écaillés."""
    half, cells = N // 2, []
    for fn in draws:
        d = De.Dessin(0.5, 0.5, -0.25, -0.25, 0.5 / (half * 3))
        fn(d)
        cells.append(np.asarray(d.img.resize((half, half), Image.LANCZOS), float) / 255)
    m = np.concatenate([np.concatenate(cells[:2], 1), np.concatenate(cells[2:], 1)], 0)
    gone = step(0.20, 0.30, fbm(16, 60, seed, 4, 0.6) + 0.35 * fbm(5, 5, seed + 3, 3))
    c = times(np.full((N, N, 3), 0.93), 1 + 0.10 * noise(6, 120, seed + 5) + 0.10 * fbm(6, 6, seed + 7, 3))
    return np.concatenate([np.clip(c, 0, 1), (m * (1 - 0.80 * gone))[..., None]], -1), None, 0


def _bete(d, s, k=1.0, off=(0.0, 0.0)):
    m = lambda P: (np.asarray(P, float) - (0.18, 0.22)) * (s * k, k) + (off[0] + s * 0.105 * k, off[1])
    corps = De.curve([(0.128, 0.292), (0.170, 0.318), (0.222, 0.316), (0.246, 0.276), (0.222, 0.236), (0.170, 0.218), (0.122, 0.196), (0.112, 0.152), (0.146, 0.120), (0.202, 0.118), (0.244, 0.146), (0.240, 0.192), (0.190, 0.214), (0.136, 0.226), (0.104, 0.250)], 110)
    patte = De.curve([(0.234, 0.292), (0.260, 0.246), (0.252, 0.196), (0.206, 0.166), (0.166, 0.150), (0.152, 0.106)], 60)
    queue = De.curve([(0.104, 0.250), (0.090, 0.226), (0.096, 0.196), (0.140, 0.168), (0.196, 0.160)], 40)
    d.knot([m(corps), m(patte), m(queue)], 0.0150 * k, 0.0040 * k, 0.0, vein=0.0)
    d.area(m(De.smooth([(0.142, 0.318), (0.150, 0.346), (0.132, 0.358), (0.108, 0.350), (0.088, 0.330), (0.090, 0.318), (0.112, 0.324), (0.090, 0.306), (0.096, 0.296), (0.128, 0.296), (0.150, 0.300)], 2)))
    d.disk(*m([(0.126, 0.338)])[0], 0.0050 * k, 0.0)
    d.stroke(m(De.curve([(0.140, 0.348), (0.166, 0.362), (0.190, 0.350), (0.184, 0.336)], 24)), 0.0070 * k)


def _runes_en_rond(d, words, r, high, wide, start=90.0):
    marks = De.runes(words, high, 0, 0, 0.5)
    lo, hi = min(q[:, 0].min() for q in marks), max(q[:, 0].max() for q in marks)
    for q in marks:
        a = math.radians(start) - (q[:, 0] - lo) / (hi - lo + 0.5 * high) * math.tau
        d.stroke(np.stack([np.cos(a) * (r + q[:, 1]), np.sin(a) * (r + q[:, 1])], 1), wide)


def signe1():
    def raven(d):
        d.ring(0, 0, 0.236, 0.008).ring(0, 0, 0.180, 0.005)
        _runes_en_rond(d, 'les.ailes.sur.la.brume.et.nul.ne.se.perd.', 0.208, 0.036, 0.0042)
        De.corbeau_eploye(d, lambda P: np.asarray(P, float) * 0.158 + (0, 0.004), 2.6)

    def beasts(d):
        for s in (-1, 1):
            _bete(d, s, 1.25, (s * 0.010, 0.0))
        d.stroke([(0, -0.17), (0, 0.17)], 0.0085)

    def knot(d):                                                          # cinq boucles d'un seul brin, inventé : pas de nœud d'une religion ou d'un groupe
        a = np.linspace(0, 2 * math.tau, 320, endpoint=False)
        r = 0.128 + 0.062 * np.cos(2.5 * a)
        P = np.stack([r * np.sin(a), r * np.cos(a)], 1)
        d.knot([P, De.arc(0, 0, 0.128, 0, 360, 140)[:-1]], 0.022, 0.007)

    def serpent(d):
        a = np.linspace(0, math.tau * 1.0, 160)
        r = 0.150 + 0.040 * np.cos(6 * a)
        ring = np.stack([r * np.cos(a), r * np.sin(a)], 1)[:-1]
        r2 = 0.150 - 0.040 * np.cos(6 * a)
        d.knot([ring, np.stack([r2 * np.cos(a), r2 * np.sin(a)], 1)[:-1]], 0.022, 0.006, vein=0.0)
        for P in De.petals(5, 0.080, 0.032, 0.10, 90):                          # cinq pétales : quatre, dans un cercle, feraient penser à une croix
            d.area(P)
        d.ring(0, 0, 0.228, 0.007)
    return _signe((raven, beasts, knot, serpent), 541)


def signe2():
    def tower(d):
        d.area(De.foil(4, 0.242, 45)).area(De.foil(4, 0.222, 45), 0.0)
        d.stroke(De.foil(4, 0.208, 45), 0.0050, closed=True)
        tour(d, 0, -0.140, 0.285)

    def keys(d):
        for s in (-1, 1):
            q = math.radians(90 - 45 * s)
            u, v = np.array((math.cos(q), math.sin(q))), np.array((-math.sin(q), math.cos(q))) * s
            at = lambda a, b: u * a + v * b
            if s > 0:
                d.stroke([at(-0.20, 0), at(0.10, 0)], 0.040, 0.0)
            d.stroke([at(-0.215, 0), at(0.10, 0)], 0.022)
            for k_ in range(3):
                b = math.radians(120 * k_)
                c = at(0.150 + 0.040 * math.cos(b), 0.040 * math.sin(b))
                d.ring(c[0], c[1], 0.030, 0.015)
            for a0, long in ((-0.205, 0.062), (-0.170, 0.046), (-0.140, 0.058)):
                d.stroke([at(a0, 0), at(a0, long)], 0.018)

    def scales(d):
        d.stroke([(0, -0.20), (0, 0.17)], [0.018, 0.012])
        d.area([(-0.075, -0.205), (0.075, -0.205), (0.045, -0.180), (-0.045, -0.180)])
        d.stroke(De.curve([(-0.185, 0.115), (-0.09, 0.150), (0, 0.140), (0.09, 0.150), (0.185, 0.115)], 50), 0.014)
        d.disk(0, 0.186, 0.020)
        for s in (-1, 1):
            for w in (-1, 1):
                d.stroke([(s * 0.180, 0.112), (s * 0.180 + w * 0.056, -0.030)], 0.0044)
            d.area(np.vstack([De.arc(s * 0.180, -0.030, 0.064, 180, 360, 22), [(s * 0.180 + 0.064, -0.030)]]))
            for j, (a, b) in enumerate(((-0.022, 0), (0.022, 0), (0, 0.016))):
                d.disk(s * 0.180 + a, -0.020 + b, 0.0150)

    def sun(d):
        for k_ in range(16):
            q = math.radians(k_ * 22.5)
            r = 0.232 if k_ % 2 == 0 else 0.180
            P = np.array([(0.098, -0.020), (r * 0.72, -0.017 * (1 if k_ % 2 else 0.8)), (r, 0), (r * 0.72, 0.017 * (1 if k_ % 2 else 0.8)), (0.098, 0.020)])
            d.area(P @ np.array([(math.cos(q), math.sin(q)), (-math.sin(q), math.cos(q))]))
        d.disk(0, 0, 0.096, 0.0).ring(0, 0, 0.088, 0.012)
        for P in De.petals(6, 0.068, 0.030, 0.14):
            d.area(P)
    return _signe((tower, keys, scales, sun), 551)


def signe3():
    def whale(d):
        baleine(d, 0.0, 0.040, 1.42, 1)
        for r in range(3):
            for k_ in range(6):
                d.stroke(De.arc(-0.215 + 0.086 * k_ + 0.043 * (r % 2), -0.110 - 0.040 * r, 0.040, 25, 155, 12), 0.0085 - 0.0012 * r)

    def anchor(d):
        d.stroke([(0, -0.175), (0, 0.130)], 0.024)
        d.ring(0, 0.162, 0.032, 0.015)
        d.stroke([(-0.090, 0.092), (0.090, 0.092)], 0.021)
        for s in (-1, 1):
            d.disk(s * 0.094, 0.092, 0.015)
            d.stroke(De.arc(0, -0.020, 0.155, 270, 270 + s * 72, 24), np.linspace(0.028, 0.017, 24))
            t = De.arc(0, -0.020, 0.155, 270, 270 + s * 76, 24)[-1]
            d.area(np.array([(0.0, 0.055), (0.036, -0.012), (-0.030, -0.014)]) * (s, 1) + t)
        rope = De.curve([(0.020, 0.176), (0.080, 0.150), (0.060, 0.050), (-0.050, 0.020), (-0.060, -0.060), (0.050, -0.090), (0.070, -0.160), (0.150, -0.190)], 90)
        d.stroke(rope, 0.022, 0.0).stroke(rope, 0.0115)

    def rose(d):
        d.ring(0, 0, 0.165, 0.007).ring(0, 0, 0.150, 0.003)
        for k_ in range(8):
            q = math.radians(90 + k_ * 45 + 22.5)
            d.stroke([(0.150 * math.cos(q), 0.150 * math.sin(q)), (0.172 * math.cos(q), 0.172 * math.sin(q))], 0.008)
        for turn, r, w in ((45, 0.150, 0.036), (0, 0.236, 0.046)):
            for k_ in range(4):
                q = math.radians(turn + 90 * k_)
                R = np.array([(math.cos(q), math.sin(q)), (-math.sin(q), math.cos(q))])
                d.area(np.array([(0, 0), (w, w), (r, 0), (w, -w)]) @ R, 0.0)
                d.area(np.array([(0.004, 0), (w, w - 0.004), (r, 0)]) @ R)
                d.stroke(np.array([(0.006, -0.002), (w, -w + 0.004), (r, 0)]) @ R, 0.0045)
        d.disk(0, 0, 0.016, 0.0).disk(0, 0, 0.009)

    def three(d):
        for k_ in range(3):
            q = math.radians(90 + 120 * k_)
            x, y = 0.118 * math.cos(q), 0.118 * math.sin(q)
            e = De.Dessin(0.5, 0.5, -0.25, -0.25, d.step)
            _poisson(e, 0, 0, 2.15, 1)
            im = e.img.rotate(math.degrees(q) + 74, resample=Image.BICUBIC)
            big = Image.new('L', d.size, 0)
            big.paste(im, (int(round(x / d.step)), int(round(-y / d.step))))
            d.img = Image.fromarray(np.maximum(np.asarray(d.img), np.asarray(big)))
        d.pen = ImageDraw.Draw(d.img)
        d.ring(0, 0, 0.236, 0.0075)
        d.disk(0, 0, 0.017)
    return _signe((whale, anchor, rose, three), 561)


def signe4():
    """Ceux des hors-la-loi et des bêtes : un crâne de bélier, un loup de velours sur deux dagues, une arête, quatre coups de griffe."""
    def ram(d):
        for s in (-1, 1):
            P = De.curve([(s * x, y) for x, y in ((0.030, 0.105), (0.080, 0.178), (0.162, 0.176), (0.214, 0.100), (0.196, 0.012), (0.132, -0.020), (0.092, 0.026), (0.120, 0.068))], 90)
            d.stroke(P, np.linspace(0.062, 0.012, len(P)))
            for t in np.linspace(0.10, 0.86, 13):                                           # les anneaux des cornes
                i = int(t * (len(P) - 2))
                q = P[i + 1] - P[i]
                q = np.array((-q[1], q[0])) / np.hypot(*q) * (0.028 - 0.020 * t)
                d.stroke([P[i] - q, P[i] + q], 0.0048, 0.0)
        half = [(0.0, 0.142), (0.040, 0.134), (0.066, 0.092), (0.074, 0.038), (0.052, -0.012), (0.040, -0.080), (0.045, -0.140), (0.030, -0.186), (0.0, -0.196)]
        d.area(De.smooth(half + [(-x, y) for x, y in half[-2:0:-1]], 2))
        for s in (-1, 1):
            d.area(De.smooth([(s * x, y) for x, y in ((0.018, 0.028), (0.040, 0.056), (0.062, 0.044), (0.056, 0.014), (0.032, 0.006))], 2), 0.0)
            d.area(De.smooth([(s * x, y) for x, y in ((0.004, -0.106), (0.020, -0.120), (0.021, -0.152), (0.007, -0.160))], 2), 0.0)
        d.stroke([(0, 0.135), (0.006, 0.098), (-0.005, 0.072), (0.003, 0.046)], 0.0050, 0.0)
        for x in (-0.018, 0.0, 0.018):
            d.stroke([(x, -0.176), (x, -0.200)], 0.0042, 0.0)

    def mask(d):
        for s in (-1, 1):                                                                   # deux dagues croisées, pointes en bas
            q = math.radians(90 + 40 * s)
            u, v = np.array((math.cos(q), -math.sin(q))), np.array((math.sin(q), math.cos(q)))
            at = lambda a, b: u * a + v * b + np.array((0, 0.010))
            if s > 0:
                d.stroke([at(-0.12, 0), at(0.23, 0)], 0.052, 0.0)
            d.area([at(-0.100, -0.017), at(0.135, -0.015), at(0.238, 0), at(0.135, 0.015), at(-0.100, 0.017)])
            d.stroke([at(-0.085, 0), at(0.165, 0)], 0.0042, 0.0)
            d.stroke([at(-0.108, -0.052), at(-0.100, 0), at(-0.108, 0.052)], 0.017)
            d.stroke([at(-0.115, 0), at(-0.200, 0)], 0.017)
            d.disk(*at(-0.212, 0), 0.017)
        top = [(0.0, 0.050), (0.045, 0.076), (0.110, 0.092), (0.186, 0.108), (0.168, 0.050), (0.140, 0.002), (0.092, -0.026), (0.042, -0.020), (0.018, 0.004), (0.0, 0.014)]
        P = np.array(top + [(-x, y) for x, y in top[-2:0:-1]])
        d.area(De.smooth(P * (1.10, 1.22) + (0, -0.006), 2), 0.0).area(De.smooth(P, 2))
        for s in (-1, 1):
            d.area(De.smooth([(s * x, y) for x, y in ((0.036, 0.030), (0.066, 0.056), (0.116, 0.056), (0.124, 0.034), (0.088, 0.016), (0.052, 0.016))], 2), 0.0)

    def bones(d):
        d.stroke(De.curve([(-0.120, 0.012), (-0.02, 0.020), (0.080, 0.006), (0.150, -0.006)], 40), np.linspace(0.021, 0.011, 40))
        for k_ in range(7):
            x, h = -0.084 + 0.036 * k_, 0.100 * (1 - 0.105 * k_)
            y = 0.018 - 0.0025 * k_
            for s in (-1, 1):
                d.stroke(De.curve([(x, y), (x + 0.020, y + s * h * 0.55), (x + 0.052, y + s * h)], 14), np.linspace(0.0135, 0.005, 14))
        head = [(-0.244, 0.004), (-0.196, 0.060), (-0.140, 0.078), (-0.110, 0.056), (-0.120, 0.012), (-0.108, -0.036), (-0.140, -0.056), (-0.190, -0.046), (-0.222, -0.022), (-0.186, -0.006)]
        d.area(De.smooth(head, 2)).disk(-0.168, 0.034, 0.0135, 0.0)
        d.stroke(De.curve([(-0.136, 0.060), (-0.146, 0.010), (-0.136, -0.040)], 14), 0.0045, 0.0)
        d.area(De.smooth([(0.138, -0.004), (0.196, 0.070), (0.242, 0.092), (0.222, 0.030), (0.214, -0.004), (0.226, -0.044), (0.240, -0.100), (0.192, -0.074)], 2))
        for y in (0.056, 0.030, -0.034, -0.062):
            d.stroke([(0.168, y * 0.45 - 0.002), (0.234, y * 1.15)], 0.0042, 0.0)

    def claws(d):
        for k_ in range(4):
            x, h = -0.126 + 0.084 * k_, (0.176, 0.226, 0.216, 0.160)[k_]
            P = De.curve([(x + 0.055, h), (x + 0.018, h * 0.35), (x - 0.006, -h * 0.35), (x - 0.050, -h)], 40)
            d.stroke(P, 0.046 * np.sin(np.pi * np.linspace(0.02, 0.98, 40)) ** 0.75 + 0.002)
    return _signe((ram, mask, bones, claws), 571)


# --- Terre cuite, pierre et enduit ---------------------------------------------------------------------

def tuile():
    """Terre cuite, presque sans couleur (la teinte vient des sommets) : stries du moule, trous, suie, lichens."""
    big, fine = fbm(4, 5, 901, 5, 0.55), noise(170, 170, 903)
    pits = step(0.30, 0.62, fbm(44, 44, 905, 2))
    h = 0.5 + 0.40 * big + 0.12 * noise(70, 7, 907) + 0.08 * fine - 0.30 * pits
    c = mix((0.68, 0.66, 0.64), (1.0, 0.97, 0.93), step(0.1, 0.9, h))
    c = mix(c, (0.40, 0.38, 0.38), 0.55 * step(0.06, 0.50, fbm(3, 3, 909, 4)))
    return lichens(times(c, 1 + 0.11 * fine - 0.25 * pits), 911, 0.6), h, 0.006


def taille():
    """Pierre de taille : coups de ciseau courts, grain fin, quelques trous, coulures pâles. Presque blanche."""
    big, fine = fbm(3, 3, 921, 4, 0.5), noise(200, 200, 923)
    marks = noise(20, 120, 925) * 0.6 + noise(34, 150, 927) * 0.4
    pits = step(0.42, 0.75, fbm(30, 30, 929, 3))
    h = 0.5 + 0.28 * big + 0.22 * marks + 0.07 * fine - 0.35 * pits
    c = mix((0.74, 0.73, 0.71), (1.0, 0.985, 0.95), step(0.1, 0.9, h))
    c = mix(c, (0.66, 0.62, 0.56), 0.42 * step(0.05, 0.55, fbm(3, 5, 931, 4)))
    return times(c, 1 + 0.08 * fine - 0.22 * pits), h, 0.006


def crepi():
    """Torchis à la chaux : coups de truelle, brins de paille, fines fentes, taches d'humidité. Presque blanc."""
    warp = (0.05 * fbm(5, 5, 941, 3), 0.05 * fbm(5, 5, 943, 3))
    big, fine = fbm(4, 4, 945, 5, 0.52), noise(190, 190, 947)
    _, d, who, (ox, oy) = worley(8, 8, 949, warp=warp)
    trowel = ndimage.gaussian_filter(ox * np.cos(who * 6.3) + oy * np.sin(who * 6.3), 9, mode='wrap')
    edge, _, _, _ = worley(4, 4, 951, warp=(0.06 * fbm(8, 8, 953, 3), 0.06 * fbm(8, 8, 955, 3)))
    crack = (1 - step(0.0, 0.014, edge)) * step(0.02, 0.30, noise(3, 3, 957))
    h = 0.5 + 0.30 * big + 0.30 * trowel + 0.05 * fine - 0.5 * crack
    c = mix((0.80, 0.785, 0.75), (1.0, 0.99, 0.965), step(0.15, 0.85, h))
    c = mix(c, (0.70, 0.64, 0.55), 0.45 * step(0.08, 0.55, fbm(3, 3, 959, 5)))
    brin = step(0.52, 0.62, noise(26, 120, 961)) * step(0.1, 0.4, noise(7, 7, 963))
    c = mix(c, (0.84, 0.74, 0.50), 0.55 * brin)
    return times(c, 1 + 0.05 * fine - 0.45 * crack), h + 0.12 * brin, 0.012


def moellon():
    """Mur de moellons : pierres brutes de toutes tailles, mortier de sable en retrait."""
    warp = (0.045 * fbm(7, 7, 971, 3), 0.045 * fbm(7, 7, 973, 3))
    edge, d, who, (ox, oy) = worley(8, 11, 975, 0.80, warp=warp)
    big, fine = fbm(12, 12, 977, 4, 0.55), noise(180, 180, 979)
    stone = step(0.030, 0.095, edge)
    dome = np.clip(edge / 0.42, 0, 1) ** 0.5
    tilt = ox * np.cos(who * 25) + oy * np.sin(who * 25)
    h = stone * (0.45 + 0.35 * dome + 0.18 * big + 0.22 * tilt + 0.12 * (who - 0.5)) + 0.04 * fine
    tone = mix((0.56, 0.575, 0.60), (0.92, 0.90, 0.86), np.clip(0.15 + 0.7 * who + 0.30 * big, 0, 1))
    tone = mix(tone, (0.76, 0.68, 0.58), 0.45 * step(0.80, 0.86, (who * 7.3) % 1.0))
    c = mix(mix((0.62, 0.58, 0.51), (0.78, 0.74, 0.66), step(-0.4, 0.4, big)), tone, stone)
    ring = np.clip(1 - np.abs(edge - 0.045) / 0.045, 0, 1)
    return lichens(times(c, 1 + 0.10 * fine - 0.42 * ring), 981, 0.5), h, 0.030


def appareil():
    """Mur de pierres taillées en assises : dix rangs de 20 cm, joints croisés, une pierre plus claire ici et là."""
    rows = 10
    y, x = np.mgrid[0:N, 0:N] / N
    x = x + 0.0025 * fbm(9, 9, 991, 3)
    y = y + 0.0025 * fbm(9, 9, 993, 3)
    r = np.floor(y * rows).astype(int) % rows
    rng = np.random.default_rng(995)
    near, who = np.zeros((N, N)), np.zeros((N, N))
    for k in range(rows):
        n = 5 if k % 2 else 4
        cut = np.sort((np.arange(n) + rng.uniform(-0.17, 0.17, n) + 0.5 * (k % 2)) / n % 1.0)
        here = r == k
        q = x[here] % 1.0
        i = np.searchsorted(cut, q) % n
        a, b = cut[i - 1], cut[i]
        near[here] = np.minimum((q - a) % 1.0, (b - q) % 1.0) * 2.0
        who[here] = rng.random(n)[i]
    fy = y * rows - np.floor(y * rows)
    edge = np.minimum(near, np.minimum(fy, 1 - fy) / rows * 2.0)                                       # en mètres
    big, fine = fbm(10, 10, 997, 4, 0.55), noise(190, 190, 999)
    marks = noise(40, 220, 1001)
    stone = step(0.004, 0.016, edge)
    h = stone * (0.62 + 0.14 * big + 0.10 * marks + 0.16 * (who - 0.5) + 0.14 * step(0.0, 0.05, edge)) + 0.03 * fine
    c = mix((0.72, 0.72, 0.72), (1.0, 0.985, 0.95), np.clip(0.10 + 0.75 * who + 0.30 * big, 0, 1))
    c = mix(c, (0.70, 0.63, 0.55), 0.35 * step(0.05, 0.55, fbm(4, 3, 1003, 4)))
    c = mix((0.56, 0.53, 0.48), c, stone)
    return lichens(times(c, 1 + 0.08 * fine + 0.05 * marks - 0.30 * np.clip(1 - np.abs(edge - 0.012) / 0.012, 0, 1)), 1005, 0.35), h, 0.022


# --- De loin : tout un ouvrage en une image (../batiments/de_loin.py). Presque sans couleur, la teinte vient des sommets. ----

def bardage():
    """Huit planches debout, du sol au toit, un joint noir entre elles."""
    boards = 8
    y, x = np.mgrid[0:N, 0:N] / N
    x = x * boards + 0.05 * noise(4, 3, 1011)
    k = np.floor(x).astype(int) % boards
    rng = np.random.default_rng(1013)
    who = rng.random(boards)[k]
    f = x - np.floor(x)
    edge = np.minimum(f, 1 - f)
    fil = noise(boards * 9, 5, 1015) * 0.6 + noise(boards * 22, 9, 1017) * 0.4
    joint = step(0.018, 0.050, edge)
    h = joint * (0.72 + 0.10 * fil + 0.14 * (who - 0.5) + 0.10 * step(0.0, 0.18, edge))
    c = mix((0.70, 0.685, 0.665), (1.0, 0.985, 0.965), np.clip(0.10 + 0.55 * who + 0.45 * (0.5 + 0.5 * fil), 0, 1))
    return mix((0.13, 0.125, 0.12), c, joint), h, 0.020


def _couverture(rows, cols, rond, seed, dark, light):
    """Des rangs de pièces qui se recouvrent, à joints croisés : chacune s'épaissit vers son bord du bas, où tombe son ombre. rond : son bout arrondi."""
    y, x = np.mgrid[0:N, 0:N] / N
    rng = np.random.default_rng(seed)
    cut = [np.sort((np.arange(cols) + 0.5 * (r % 2) + rng.uniform(-0.12, 0.12, cols)) / cols % 1.0) for r in range(rows)]
    tags = rng.random((rows, cols))

    def rang(r):
        """Pour chaque point, sa place dans la pièce de ce rang : en travers (-1 à 1), et son tirage."""
        c = cut[r]
        i = np.searchsorted(c, x[0]) % cols
        a, b = c[i - 1], c[i]
        wide = (b - a) % 1.0
        return ((x[0] - a) % 1.0) / wide * 2 - 1, tags[r][i], wide
    h, who, side, drop = np.zeros((N, N)), np.zeros((N, N)), np.zeros((N, N)), np.ones((N, N))
    f = y * rows
    row = np.floor(f).astype(int) % rows
    f = f - np.floor(f)                                                                                    # 0 : sous le rang du dessus ; 1 : le bord du bas
    for r in range(rows):
        here = row == r
        (u, w, _), (u1, w1, _) = rang(r), rang((r - 1) % rows)
        end = 1.0 - rond * (1 - np.sqrt(np.maximum(1 - u ** 2, 0)))                                        # le bord du bas de la pièce, arrondi
        under = f > end[None]                                                                              # entre deux bouts ronds : la pièce du rang d'après
        u2, w2, _ = rang((r + 1) % rows)
        pick = lambda a, b: np.where(under, np.broadcast_to(b[None], f.shape), np.broadcast_to(a[None], f.shape))
        su, sw = pick(u, u2), pick(w, w2)
        hh = np.where(under, 0.10, 0.25 + 0.65 * f / np.maximum(end[None], 1e-3))
        dd = np.where(under, 0.55, np.clip(0.50 + f / 0.16, 0, 1))                                         # l'ombre du rang du dessus
        h[here], who[here], side[here], drop[here] = hh[here], sw[here], su[here], dd[here]
        del u1, w1
    joint = step(0.0, 0.10, 1 - np.abs(side))
    big, fine = fbm(6, 6, seed + 2, 4, 0.55), noise(170, 170, seed + 4)
    c = mix(dark, light, np.clip(0.10 + 0.75 * who + 0.25 * big, 0, 1))
    c = times(c, (0.45 + 0.55 * joint) * drop * (1 + 0.08 * fine))
    return lichens(c, seed + 6, 0.35), h * (0.35 + 0.65 * joint) + 0.02 * fine, 0.030


def ardoises():
    """Un toit d'ardoises : huit rangs de 20 cm."""
    return _couverture(8, 7, 0.0, 1021, (0.66, 0.67, 0.69), (1.0, 1.0, 1.0))


def tuiles():
    """Un toit de tuiles plates au bout arrondi : sept rangs."""
    return _couverture(7, 8, 0.45, 1031, (0.68, 0.655, 0.64), (1.0, 0.98, 0.95))


def vitrail():
    """Verre d'église : clair, brossé par le peintre, piqué de bulles. Sa couleur vient du sommet ; il s'éclaire du dedans, un peu le jour, fort la nuit."""
    swirl = fbm(3, 5, 1011, 4, warp=(0.12 * noise(3, 3, 1013), 0.12 * noise(3, 3, 1015)))
    brush = noise(9, 70, 1017)
    c = mix((0.70, 0.72, 0.74), (1.0, 1.0, 1.0), np.clip(0.55 + 0.42 * swirl + 0.16 * brush, 0, 1))
    return c, None, 0


NOUVELLES = ('tuile', 'taille', 'crepi', 'moellon', 'appareil', 'bardage', 'ardoises', 'tuiles', 'chene', 'bout', 'paille', 'chaume', 'fetus', 'fourrure', 'poils', 'osier', 'laine', 'brocart', 'lisse', 'glacis', 'croute', 'laiton', 'dorure', 'grains', 'forge', 'basane', 'vitrail',
             'frise1', 'frise2', 'frise3', 'signe1', 'signe2', 'signe3', 'signe4')
M.MAKERS.update({k: globals()[k] for k in NOUVELLES})


def _une(job):
    M.make(job[0], [job[1]])


def make(folder, names=None, processes=3):
    """Calcule les images qui manquent, plusieurs à la fois."""
    names = list(names or M.MAKERS)
    if processes < 2 or len(names) < 2:
        return M.make(folder, names)
    with multiprocessing.Pool(processes) as pool:
        pool.map(_une, [(folder, n) for n in names], chunksize=1)


if __name__ == '__main__':
    os.makedirs(sys.argv[1], exist_ok=True)
    make(sys.argv[1], sys.argv[2:] or None)
