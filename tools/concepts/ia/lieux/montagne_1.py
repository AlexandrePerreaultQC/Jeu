"""47.1 L'Escalier des géants : une montagne taillée par des géants, dont trois portent encore le sommet.

    python montagne_1.py <terrain-47.json.gz> <images> <sortie> <mailles>
Un escalier de pierre monte en spirale, bordé de vasques de feu. La porte est gardée par deux colosses aux épées
croisées, soudées par la glace. En haut, sur l'anneau de pierre que portent les géants, un cercle de pierres dressées.
"""
import sys

import numpy as np

from chantier import TILE, UP, Bag, beam, block, boulder, mix, shield, spline, step, sweep, tints, tube, turn, unit
from colonnes import giant_stone, stand
from gardiens import beast
from glacier import cascade, egg, fringe, icicle, shard
from montagne import COURT, PLATEAU, RAMP_HALF, Mountain
from pierres import BRONZE, EMBER, FIRE, beam_stone, bowl, chain, courses, menhir, ribbon, rune, runes, slabs, spiral, wedges
from roche import SNOW, Cliffs, wave

STONE = np.array((0.88, 0.86, 0.84))
ROCK = np.array((0.94, 0.90, 0.86))
RISE = 0.36                                            # hauteur d'une marche
GIANTS = (-58.0, -20.0, 17.0)                          # directions des trois porteurs (degrés, depuis la placette)
SIZE, FEET, LEAN = 7.6, 36.6, 0.23                     # taille, distance des pieds au milieu, recul par mètre de haut
THICK, BRIM = 2.0, 8.6                                 # l'anneau de pierre du sommet : épaisseur, largeur
SOLE = 151.1 - THICK - 3.105 * SIZE                    # sous leurs pieds
DUG = 0.9


def polar(r, phi, y=0.0):
    return np.array((np.sin(phi) * r, y, np.cos(phi) * r))


def stairs(M, rng):
    """Les marches : au milieu, celles des hommes, usées ; de chaque côté, celles des géants, deux fois plus hautes. La neige gagne en montant."""
    S = np.linspace(0, M.foot, 6000)
    drop = M.top - M.path_y(S)
    cuts = S[np.minimum(np.searchsorted(drop, np.arange(RISE, drop[-1], RISE)), len(S) - 1)]
    cuts = np.concatenate([[0.9], cuts[cuts > 1.1], [M.foot + 0.3]])
    small = []
    for a, b in zip(cuts[:-1], cuts[1:]):
        e = np.linspace(a, b, max(1, int(round((b - a) / 1.6))) + 1)
        small += list(zip(e[:-1], e[1:]))
    big, k = [], 0
    while k < len(small):                                                                    # deux petites marches en font une grande, sauf aux paliers
        two = k + 1 < len(small) and max(small[k][1] - small[k][0], small[k + 1][1] - small[k + 1][0]) < 0.9
        big.append((small[k][0], small[k + 1 if two else k][1]))
        k += 2 if two else 1
    edge, mid = RAMP_HALF + 0.55, 2.6
    polys, tops, tint, at, deep = [], [], [], [], []
    for rows, zones, wide in ((small, ((-mid, mid),), (1.25, 2.1)), (big, ((-edge, -mid), (mid, edge)), (1.5, 2.7))):
        for a, b in rows:
            for lo, hi in zones:
                w = [lo]
                while w[-1] < hi:
                    w.append(w[-1] + rng.uniform(*wide))
                w = lo + (np.array(w) - lo) * (hi - lo) / (w[-1] - lo)
                for c, d in zip(w[:-1], w[1:]):
                    polys.append(np.stack([M.path(a, c), M.path(a, d), M.path(b + 0.07, d), M.path(b + 0.07, c)]))
                    m = (c + d) / 2
                    worn = np.exp(-(m / 2.0) ** 2)
                    tops.append(float(M.path_y((a + b) / 2)) - 0.04 * worn + rng.normal(0, 0.018) - (0.08 if rng.random() < 0.05 else 0))
                    tint.append(tints(rng, STONE, 0.08, 0.012) * mix(0.92, 1.06, worn))
                    at.append(((a + b) / 2, m, b - a))
                    deep.append(0.66 if zones[0][1] == mid else 1.1)
    polys, tops, tint, at, deep = map(np.array, (polys, tops, tint, at, deep))
    cold = step(84, 140, tops) * 1.3 - 0.20
    xz = polys.mean(1)
    veil = 0.52 + 0.55 * wave(np.stack([xz[:, 0], 0 * tops, xz[:, 1]], 1), 6.0, 21) - 0.34 * (np.abs(at[:, 1]) < 2.6) + 0.25 * (np.abs(at[:, 1]) > 5.0)
    snowy = (veil < cold) & (cold > 0)
    for part in range(8):                                                                   # par tronçons : huit lampes au plus chacun
        here = (at[:, 0] // 19.2).astype(int) == part
        k = np.nonzero(here)[0]
        bag = M.objects.setdefault('marches_%d' % part, Bag())
        slabs(bag, polys[k], tops[k], deep[k], tint[k], rng, bevel=0.055, tilt=0.009)
        q = np.nonzero(here & snowy)[0]
        if len(q):
            back = polys[q].copy()
            back[:, 2:] -= unit(back[:, 2] - back[:, 1])[:, None] * (0.09 + 0.10 * rng.random(len(q)))[:, None, None]
            slabs(bag, back, tops[q] + rng.uniform(0.07, 0.17, len(q)), 0.24, SNOW, rng, 'neige', bevel=np.minimum(0.10, at[q, 2] * 0.25), gap=-0.02, tilt=0.02, soft=0.8, foot=0.9)


def parapet(M, rng):
    """Côté vide : des pierres dressées, et tous les neuf mètres un pilier qui porte un feu."""
    walls = lambda s: 74.5 < s < 98
    lit = 0
    for k, s in enumerate(np.arange(8.0, 146, 9.2)):
        if walls(s):
            continue
        p, y = M.path(s, 8.15), float(M.path_y(s))
        o = M.out(s)
        yaw = np.degrees(np.arctan2(o[0], o[1]))
        b = Bag()
        for q, (w, h0, h1) in enumerate(((1.35, -2.4, 0.35), (1.08, 0.35, 1.45), (1.02, 1.45, 2.35), (1.36, 2.35, 2.72))):
            block(b, 'roc', (rng.uniform(-0.03, 0.03), (h0 + h1) / 2, rng.uniform(-0.03, 0.03)), (w, h1 - h0, w), tints(rng, STONE, 0.05, 0.01), turn(rng.uniform(-2, 2)), 0.07, 0.03, rng)
        for face in range(4):                                                                # une rune par face
            m = turn(90 * face)
            runes(b, lambda u, v, m=m: m @ np.array((u, 1.58 + v, 0.525)), m @ np.array((0, 0, 1.0)), 1, 0.66, rng, EMBER * 0.85)
        lamp = k % 2 == 0
        bowl(b, (0, 2.70, 0), 0.66, rng, True, 15.0 if lamp else 0.0, 2.7, 6.0, DUG + 0.25)
        M.objects.setdefault('feux_%d' % (k // 3), Bag()).merge(b, (p[0], y, p[1]), yaw)
        lit += 1
    for s in np.arange(4.6, 148.5, 1.42):
        if walls(s) or abs((s - 8.0 + 4.6) % 9.2 - 4.6) < 1.05:
            continue
        p, y = M.path(s, 8.05 + rng.uniform(-0.12, 0.12)), float(M.path_y(s))
        o = M.out(s)
        r = rng.random()
        if r < 0.09:
            continue
        cold = np.clip((y - 84) / 40, 0, 1)
        menhir(M.objects.setdefault('garde_%d' % (s // 26), Bag()), (p[0], y - 0.25, p[1]), (rng.uniform(1.18, 1.5), rng.uniform(1.15, 1.85) if r > 0.2 else rng.uniform(0.5, 0.9), rng.uniform(0.44, 0.62)),
               np.degrees(np.arctan2(o[0], o[1])) + rng.uniform(-6, 6), rng, STONE, (rng.uniform(-5, 7), rng.uniform(-5, 5)), 0.16 if rng.random() < cold else 0.0, 0.16, rng.uniform(-0.12, 0.12))


def portal(M, rng, s, name, high=8.6, half=7.9, wide=1.7, lights=True):
    """Deux montants et un linteau de géants en travers du sentier."""
    b = Bag()
    o, d = M.out(s), M.down(s)
    O, D = np.array((o[0], 0, o[1])), np.array((d[0], 0, d[1]))
    y = float(M.path_y(s))
    yaw = np.degrees(np.arctan2(d[0], d[1]))
    c = M.path(s)
    base = np.array((c[0], y, c[1]))
    for t in (-1, 1):
        menhir(b, base + O * t * half - UP * 0.6, (wide, high + 0.6, 1.5), yaw, rng, STONE, (0, -t * 1.5), 0, 0.14)
        q = base + O * t * (half - wide * 0.56) + UP * (high * 0.40)
        runes(b, lambda u, v: q + D * u + UP * v - O * t * 0.10, -O * t, 1, 1.5, rng)
    L = half + wide * 0.75
    beam_stone(b, base - O * L + UP * high, base + O * L + UP * high, 1.8, 1.9, rng, STONE, 0.42 if y > 86 else 0.0, 0.14)
    runes(b, lambda u, v: base + O * u + UP * (high + 0.45 + v) + D * 0.96, D, 9, 1.05, rng, gap=1.25)
    if y > 84:
        fringe(b, base - O * (half - 1) + UP * (high + 0.05) + D * 0.55, base + O * (half - 1) + UP * (high + 0.05) + D * 0.55, 1.3, rng, 0.55)
    if lights:
        for t in (-1, 1):                                                                    # deux vasques pendues à des chaînes
            q = base + O * t * 3.4 + UP * (high - 3.1)
            bowl(b, q, 0.62, rng, True, 14.0 if t < 0 else 0.0, 2.6, 6.0, DUG + 0.25)
            for a in range(3):
                e = np.array((np.sin(a * 2.09), 0, np.cos(a * 2.09))) * 0.62
                chain(b, q + e + UP * 0.42, q + UP * 3.05 + e * 0.25, 0.0, 0.30, 0.030)
    M.objects[name] = b


def bearers(M, rng, folder):
    """Les trois porteurs, adossés à la falaise, sur leurs socles ; chaînes aux poignets, feux à leurs pieds."""
    for k, deg in enumerate(GIANTS):
        a = np.radians(deg)
        d, side = np.array((np.sin(a), 0, np.cos(a))), np.array((np.cos(a), 0, -np.sin(a)))
        lean = turn(deg) @ np.array(((1, 0, 0), (0, 1, 0), (0, -LEAN, 1.0)))
        at = d * FEET + UP * SOLE
        body = beast(folder, 'porteur', 'roc', (1.0, 0.985, 0.96), (1, 1, 1), (0.46, 0.46, 0.50), SNOW, 0.95, EMBER * 0.95, 'cristal', 1.0, k, 0.5)
        if k == 1:                                                                           # le même, en miroir : sa tresse et ses gravures changent de côté
            body = body.mirrored()
        b = Bag().merge(body, at, scale=SIZE, matrix=lean)
        put = lambda x, y, z: at + lean @ (np.array((x, y, z)) * SIZE)
        courses(b, lambda x, z: ((side * x + d * z)[0], (side * x + d * z)[2]), FEET + 4.7, 5.7, SOLE + 0.08, SOLE - 1.0, rng, 1.2, 2.3, 2.4, 0.16, (0.98, 0.96, 0.93))
        for s in (-1, 1):
            q = side * s * 4.7 + d * (FEET + 3.9) + UP * (SOLE + 0.05)
            block(b, 'roc', q + UP * 0.45, (1.5, 1.0, 1.5), STONE * 0.95, turn(deg), 0.10, 0.05, rng)
            bowl(b, q + UP * 0.92, 1.05, rng, True, 22.0, 3.6)
            wrist = put(s * 0.95, 2.62, 0.05)
            rock = side * s * 11.0 + d * 33.2 + UP * (SOLE + 12.5)
            chain(b, wrist, rock, 1.6, 1.25, 0.15)
        for q in range(9):                                                                   # la glace pend de la dalle et des coudes
            x = rng.uniform(-1.15, 1.15)
            icicle(b, put(x, 2.88, 0.47), rng.uniform(1.0, 2.8), 0.16, rng)
        for s in (-1, 1):
            for q in range(3):
                icicle(b, put(s * rng.uniform(0.70, 1.02), 2.06, 0.20), rng.uniform(0.8, 2.0), 0.13, rng)
        M.objects['porteur_%d' % k] = b


def brim(M, phi):
    """Largeur de l'anneau du sommet dans cette direction : étroit là où le sentier passe encore dessous."""
    q = (np.degrees(phi) - 178.0) % 360
    s, _ = M.locate(np.sin(phi) * 31, np.cos(phi) * 31)
    under = np.where((s >= 0) & (q < 180), (M.top - M.path_y(np.maximum(s, 0))) / 2.2 + 0.2, BRIM)
    return np.clip(np.minimum(np.minimum(under, BRIM), 1.2 + np.maximum(344 - q, 0) * 0.32), 1.0, BRIM)


def opened(phi):
    """Là où le sentier débouche sur le plateau."""
    q = (np.degrees(phi) - 178.0) % 360
    return (q > 349) | (q < 5)


def summit_ring(M, rng):
    """L'anneau de pierre et son cercle de pierres dressées."""
    n = 48
    top = M.top + 0.12
    edge = np.arange(n + 1) * 2 * np.pi / n + np.radians(178 + 5)
    ring, tones = [], []
    bags = [Bag() for _ in range(6)]
    for k in range(n):
        p0, p1 = edge[k], edge[k + 1]
        if opened((p0 + p1) / 2):
            continue
        b = bags[k * 6 // n]
        w0, w1 = float(brim(M, p0)), float(brim(M, p1))
        r = PLATEAU + 0.35
        cut = lambda t: [polar(r + w0 * t, p0)[[0, 2]], polar(r + w1 * t, p1)[[0, 2]]]
        rows = [(0, 0.45), (0.45, 1.0)] if min(w0, w1) > 3 else [(0, 1.0)]
        polys = np.array([[*cut(a), *cut(c)[::-1]] for a, c in rows])
        deep = [THICK * 0.8, THICK][-len(rows):]
        slabs(b, polys, top + rng.uniform(-0.05, 0.05, len(rows)), deep, tints(rng, STONE, 0.07, 0.012, len(rows)), rng, bevel=0.12, gap=0.03, tilt=0.002, under=True)
        A, B = polar(r + w0, p0, top), polar(r + w1, p1, top)
        n_ = unit(np.cross(B - A, UP))
        n_ = n_ * np.sign(n_ @ (A + B))
        t = unit(B - A)
        if min(w0, w1) > 2.2:
            runes(b, lambda u, v: (A + B) / 2 + t * u + UP * (v - 1.62) + n_ * 0.03, n_, 3, 1.15, rng, EMBER, gap=1.12)
            ribbon(b, 'cristal', [A - UP * 1.80 + n_ * 0.03 + t * 0.1, B - UP * 1.80 + n_ * 0.03 - t * 0.1], n_, 0.07, EMBER * 0.8)
            ribbon(b, 'cristal', [A - UP * 0.30 + n_ * 0.03 + t * 0.1, B - UP * 0.30 + n_ * 0.03 - t * 0.1], n_, 0.07, EMBER * 0.8)
            fringe(b, A - UP * (THICK - 0.1) - n_ * 0.3, B - UP * (THICK - 0.1) - n_ * 0.3, 2.0, rng, 0.75)
        for q, (a, c) in enumerate(rows):                                                      # neige soufflée contre les pierres
            if rng.random() < 0.72:
                e0, e1 = rng.uniform(0.02, 0.3), rng.uniform(0.6, 0.93)
                slabs(b, np.array([[*cut(a + (c - a) * e0), *cut(a + (c - a) * e1)[::-1]]]), top + rng.uniform(0.10, 0.24), 0.3, SNOW, rng, 'neige', bevel=0.24, gap=-0.05, soft=0.8, foot=0.9)
        if k % 2 and min(w0, w1) > 4 and min(abs((np.degrees((p0 + p1) / 2) - g + 180) % 360 - 180) for g in GIANTS) > 17:      # corbeaux
            m = (p0 + p1) / 2
            beam_stone(b, polar(PLATEAU - 1, m, top - THICK - 2.6), polar(r + (w0 + w1) / 2 - 0.9, m, top - THICK - 1.35), 1.5, 1.5, rng, STONE * 0.95, 0, 0.16)
    # Pierres dressées, de front ou par trois sous un linteau.
    spots = [np.radians(178 + q) for q in np.arange(38, 342, 15.2)]
    high = {}
    lintels = [(1, 2), (5, 6), (7, 8), (12, 13), (16, 17)]
    for a, c in lintels:
        high[a] = high[c] = 8.4
    foot = lambda phi: PLATEAU + 0.35 + float(brim(M, phi)) - 2.0
    for k, phi in enumerate(spots):
        b = bags[int(((np.degrees(phi) - 183) % 360) / 60)]
        r = foot(phi)
        h = high.get(k, rng.uniform(5.6, 9.2))
        if k == 10:                                                                            # une pierre tombée, brisée en deux
            menhir(b, polar(r, phi, top), (2.5, 2.3, 1.25), np.degrees(phi), rng, STONE, (4, 3), 0.18, 0.18, 0.5)
            beam_stone(b, polar(r - 1.0, phi + 0.05, top + 0.1), polar(r - 2.6, phi + 0.17, top + 0.15), 2.3, 1.1, rng, STONE, 0.22, 0.2)
            continue
        menhir(b, polar(r, phi, top), (rng.uniform(2.3, 2.9), h, rng.uniform(1.15, 1.45)), np.degrees(phi) + (0 if k in high else rng.uniform(-7, 7)), rng, STONE, (0 if k in high else rng.uniform(-3, 3), 0 if k in high else rng.uniform(-3, 3)), 0 if k in high else 0.34, 0.14, 0 if k in high else rng.uniform(-0.25, 0.25))
        d, side = polar(1, phi), polar(1, phi + np.pi / 2)
        for s in (-1, 1):                                                                      # une spirale dehors, une rune dedans
            face = polar(r, phi, top) + d * s * 0.70
            if s > 0 and k % 2 == 0:
                ribbon(b, 'cristal', [face + side * u * 0.72 + UP * (3.1 + v * 0.72) for u, v in spiral(1.9)], d, 0.13, EMBER)
            elif s < 0:
                runes(b, lambda u, v: face + side * u + UP * (2.0 + v), -d, 1, 1.9, rng, EMBER * 0.9)
    for a, c in lintels:
        P, Q = polar(foot(spots[a]), spots[a], top + 8.42), polar(foot(spots[c]), spots[c], top + 8.42)
        t = unit(Q - P)
        beam_stone(bags[int(((np.degrees(spots[a]) - 183) % 360) / 60)], P - t * 1.6, Q + t * 1.6, 1.7, 1.8, rng, STONE, 0.40, 0.14)
    for k in (0, 3, 9, 11, 14, 18):                                                             # feux entre les pierres
        phi = spots[k] + np.radians(7.6)
        b = bags[int(((np.degrees(phi) - 183) % 360) / 60)]
        q = polar(PLATEAU + 0.35 + float(brim(M, phi)) - 1.5, phi, top)
        block(b, 'roc', q + UP * 0.5, (1.4, 1.1, 1.4), STONE * 0.95, turn(np.degrees(phi)), 0.10, 0.05, rng)
        bowl(b, q + UP * 1.0, 0.95, rng, True, 18.0, 3.0, 8.0, 0.2)
    for k, b in enumerate(bags):
        M.objects['anneau_%d' % k] = b


def throne(rng, broken=False):
    """Trône de pierre, à la taille des géants."""
    b = Bag()
    c = lambda: tints(rng, STONE, 0.05, 0.01)
    block(b, 'roc', (0, 0.72, 0.15), (3.3, 1.9, 2.7), c(), None, 0.12, 0.06, rng)
    block(b, 'roc', (0, 0.10, 1.95), (2.7, 0.8, 1.2), c(), None, 0.12, 0.06, rng)
    for s in (-1, 1):
        block(b, 'roc', (s * 1.78, 1.10, 0.15), (0.80, 2.7, 2.8), c(), None, 0.14, 0.06, rng)
        ribbon(b, 'cristal', [(s * 1.78 + u * 0.27, 1.75 + v * 0.27, 1.62) for u, v in spiral(1.6, 22)], (0, 0, 1), 0.06, EMBER * 0.85)
        slabs(b, [[(s * 1.78 - 0.36, -1.1), (s * 1.78 + 0.36, -1.1), (s * 1.78 + 0.36, 1.2), (s * 1.78 - 0.36, 1.2)]], 2.62, 0.25, SNOW, rng, 'neige', bevel=0.14, soft=0.8, foot=0.9)
    slabs(b, [[(-1.35, -1.1), (1.35, -1.1), (1.35, 0.9), (-1.35, 0.9)]], 1.92, 0.3, SNOW, rng, 'neige', bevel=0.16, soft=0.8, foot=0.9)
    if broken:
        menhir(b, (0, 0, -1.55), (3.7, 2.9, 0.95), 0, rng, STONE, (0, 0), 0.22, 0.12, 0.7)
        beam_stone(b, (0.5, 0.05, -2.6), (1.6, 0.15, -5.1), 3.2, 0.95, rng, STONE, 0.24, 0.16)
    else:
        menhir(b, (0, 0, -1.55), (3.7, 5.9, 0.95), 0, rng, STONE, (-3, 0), 0.32, 0.10, 0.0)
        ribbon(b, 'cristal', [(u * 0.62, 4.15 + v * 0.62, -1.02 + 0.05 * (4.15 + v * 0.62 - 4.15)) for u, v in spiral(2.1)], (0, 0, 1), 0.12, EMBER)
        for s in (-1, 1):
            runes(b, lambda u, v: np.array((s * 1.05 + u, 3.0 + v, -1.02)), (0, 0, 1), 1, 1.0, rng, EMBER * 0.85)
    return b


def blade(bag, at, way, long, rng):
    """Épée plantée : sa pointe en at, way vers la poignée."""
    at, d = np.asarray(at, float), unit(way)
    side = unit(np.cross(d, (0.3, 0, 1.0)))
    beam(bag, 'acier', at, at + d * long * 0.74, 0.13, 0.03, np.cross(d, side), 0.95, 0.012, rng)
    beam(bag, 'acier', at + d * long * 0.76 - side * 0.24, at + d * long * 0.76 + side * 0.24, 0.07, 0.07, d, BRONZE, 0.012, rng)
    beam(bag, 'cuir', at + d * long * 0.78, at + d * long * 0.95, 0.055, 0.055, side, (0.5, 0.34, 0.24), 0.012, rng)
    boulder(bag, at + d * long * 0.97, (0.12, 0.12, 0.12), 3, 1, 'acier', BRONZE)


def nest(M, rng, top):
    """Le nid : des troncs entrelacés, les boucliers et les épées de ceux qui sont montés, l'œuf comme une braise."""
    b = Bag()
    for k in range(46):
        a = k * 2.39996
        lay = k / 46
        r = 4.5 + rng.uniform(-0.45, 0.45) - 0.4 * lay
        long = rng.uniform(0.9, 1.4)
        h = 0.12 + 1.75 * lay
        if M.arrival(a, 0.24 + 0.55 * long):
            continue
        p = [polar(r + 0.45, a - long * 0.55, h + rng.uniform(-0.1, 0.45)), polar(r - 0.2, a, h + 0.08), polar(r + 0.8, a + long * 0.5, h + rng.uniform(0.1, 0.85))]
        w = rng.uniform(0.17, 0.36)
        tube(b, 'ecorce', p, (w, w * 0.9, w * 0.55), 9, 8, tint=tints(rng, (1.0, 0.94, 0.86), 0.12, 0.03), rng=rng, bump=0.12, seed=k)
        for q in range(3):                                                                    # branches cassées
            t = rng.uniform(0.15, 0.95)
            q0 = p[0] + (p[1] - p[0]) * t * 2 if t < 0.5 else p[1] + (p[2] - p[1]) * (t * 2 - 1)
            way = unit(unit(q0 * (1, 0, 1)) * rng.uniform(0.3, 1.3) + UP * rng.uniform(0.2, 1.2) + polar(1, a + 1.57) * rng.uniform(-0.9, 0.9))
            q1 = q0 + way * rng.uniform(0.7, 1.7)
            tube(b, 'ecorce', [q0, (q0 + q1) / 2 + UP * 0.08, q1], (w * 0.34, w * 0.24, 0.02), 5, 4, tint=(0.94, 0.88, 0.80), rng=rng)
    for k in range(13):
        a = k * 0.483 + 0.25
        if M.arrival(a, 0.42):
            continue
        q = polar(5.45 + rng.uniform(-0.1, 0.25), a, rng.uniform(0.6, 1.5))
        shield(b, q, unit(polar(1, a) + UP * rng.uniform(0.25, 0.6)), rng.uniform(0.66, 0.86), rng, (((0.60, 0.20, 0.15), (0.86, 0.82, 0.72)), ((0.22, 0.34, 0.44), (0.86, 0.82, 0.72)), ((0.74, 0.54, 0.22), (0.24, 0.22, 0.22)))[k % 3], (4, 8, 6)[k % 3])
    for k in range(17):
        a = k * 0.37 + 0.5
        if M.arrival(a, 0.36):
            continue
        q = polar(rng.uniform(4.9, 6.9), a, -0.1 + 0.8 * (k % 3 == 0))
        blade(b, q, unit(UP * 2.2 + polar(1, a) * rng.uniform(-0.4, 0.9) + polar(1, a + 1.57) * rng.uniform(-0.6, 0.6)), rng.uniform(1.7, 2.3), rng)
    for k in range(40):                                                                         # lit de braises
        a, r = k * 2.4, 0.50 * np.sqrt(k)
        boulder(b, polar(r, a, 0.30 + 0.10 * r), rng.uniform(0.35, 0.6, 3) * (1, 0.6, 1), k, 1, 'lueur' if k % 3 == 0 else 'roc', tint=(1.0, 0.34, 0.09) if k % 3 == 0 else 0.34)
    settle(M, b, lambda bag: egg(bag, (0, 0.40, 0), 3.5, (1.0, 0.46, 0.14), rng, (0.62, 0.50, 0.46), 'roc', open_=0.20), top,
        [0, 2.4, 0, 'ff7a2c', 5.6], [0, 5.0, 0, 'ff8436', 17.0, 3.8], [0, 0.5, 0, 'ff7a2c', 10.0, 0.36])


def settle(M, nest_, egg_, top, halo, light, pool):
    """Pose le nid et l'œuf au milieu du plateau, avec la lueur de l'œuf. Dans le jeu, chacun est à part : l'œuf éclot."""
    shell = Bag() if M.game else nest_
    egg_(shell)
    shell.halos.append(halo)
    if M.game:
        shell.lights.append(light), shell.pools.append(pool)
        M.part('nid', nest_, (0, top, 0))
        M.part('oeuf', shell, (0, top, 0))
        return
    M.put(nest_, 0, 0, 0, y=top, name='nid')
    M.lights.append([light[0], top + light[1], *light[2:]])
    M.pools.append([pool[0], top + pool[1], *pool[2:]])


def summit(M, rng, g):
    P, which = wedges((5.4, 7.0, 8.8, 11.2, 13.8, 16.4, 19.0, 21.6, PLATEAU + 0.2), (14, 20, 26, 32, 38, 44, 50, 56), rng)
    mid = P.mean(1)
    w = wave(np.stack([mid[:, 0], 0 * mid[:, 0], mid[:, 1]], 1), 9.0, 5) + 0.35 * (which % 3 == 0)
    k = np.nonzero(w > 0.05)[0]                                                                   # la neige soufflée découvre le dallage
    slabs(M.objects.setdefault('dallage', Bag()), P[k], M.ground(mid[k, 0], mid[k, 1]) + rng.uniform(0.03, 0.11, len(k)), 0.4, tints(rng, STONE, 0.08, 0.012, len(k)), rng, bevel=0.07, gap=0.03)
    seats = Bag()
    for k, q in enumerate(M.rocks):
        yaw = np.degrees(np.arctan2(-q[0], -q[1]))
        seats.merge(throne(rng, k == 5), (q[0], g(*q) - 0.05, q[1]), yaw + rng.uniform(-4, 4))
    M.objects['trones'] = seats
    nest(M, rng, M.top + 0.02)


def court(M, rng, g):
    """Placette en anneaux, son cercle de runes, et trois rigoles qui mènent le feu des gardiens jusqu'à la porte."""
    P, which = wedges((1.5, 3.2, 5.0, 6.8, 8.6, 9.9, 11.8, COURT + 0.35), (8, 14, 20, 26, 28, 34, 40), rng, M.court)
    s, a = M.locate(P[..., 0], P[..., 1])
    keep = ~(((s >= 0) & (s < 151.5) & (np.abs(a) < RAMP_HALF + 0.2)).all(1))
    P, which = P[keep], which[keep]
    mid = P.mean(1)
    y = np.maximum(M.court_y, M.ground(mid[:, 0], mid[:, 1])) + rng.uniform(0.02, 0.08, len(P))
    tone = tints(rng, STONE * 0.96, 0.08, 0.014, len(P)) * np.where(which == 4, 0.72, 1.0)[:, None]
    bag = M.objects.setdefault('placette', Bag())
    slabs(bag, P, y, 0.6, tone, rng, bevel=0.055, gap=0.03)
    oct_ = np.array([[M.court + np.array((np.sin(t), np.cos(t))) * 1.5 for t in np.arange(10) * np.pi / 5]])
    slabs(bag, oct_, M.court_y + 0.10, 0.6, STONE * 0.8, rng, bevel=0.08, gap=0.03)
    ribbon(bag, 'cristal', [(M.court[0] + u * 1.05, M.court_y + 0.125, M.court[1] + v * 1.05) for u, v in spiral(2.4, 40)], UP, 0.13, EMBER)
    for k in np.nonzero(which == 4)[0]:                                                          # une rune par dalle, debout quand on regarde le centre
        q = np.array((mid[k, 0], y[k] + 0.016, mid[k, 1]))
        o = unit(np.array((q[0] - M.court[0], 0, q[2] - M.court[1])))
        side = np.cross(UP, o)
        runes(bag, lambda u, v: q + side * u + o * (v - 0.42), UP, 1, 0.84, rng, EMBER * 0.95, 0.12)
    kerbs = Bag()
    for t in np.arange(0.45, 2.75, 0.125):                                                         # bornes au sud et à l'est
        r = COURT + rng.uniform(0.7, 1.4)
        x, z = M.court + r * np.array((np.cos(t), np.sin(t)))
        if (x < -9 and z > 76) or rng.random() < 0.25 or M.game and M.way_out(x, z) > 0.05:
            continue
        menhir(kerbs, (x, g(x, z) - 0.1, z), (rng.uniform(1.0, 1.6), rng.uniform(0.7, 1.5) if rng.random() < 0.75 else rng.uniform(2.0, 3.4), rng.uniform(0.5, 0.8)), np.degrees(np.arctan2(np.cos(t), np.sin(t))) + rng.uniform(-9, 9), rng, STONE * (0.94, 0.97, 0.90), (rng.uniform(-6, 6), rng.uniform(-6, 6)), 0, 0.18, rng.uniform(-0.2, 0.2))
    M.objects['bornes'] = kerbs


def guardians(M, rng, g, folder):
    foot = [M.path(M.foot + 0.6, t) for t in (3.4, 0.0, -3.4)]
    for k, (name, q) in enumerate(zip(('renard', 'corbeau', 'loup'), M.statues)):
        yaw = float(np.degrees(np.arctan2(M.gate[0] - q[0], M.gate[1] - q[1])))
        on = k == 1 or M.game                                                                     # un écho a déjà répondu : son feu court vers la porte
        b = Bag()
        for r0, r1, n, h, deep in ((0.0, 2.35, 8, 0.48, 0.9), (0.0, 1.85, 8, 1.02, 0.8)):
            P, _ = wedges((0.25, r1), (n,), None, (0, 0), np.pi / 8)
            slabs(b, P, h + rng.uniform(-0.02, 0.02, n), deep, tints(rng, STONE, 0.07, 0.012, n), rng, bevel=0.07, gap=0.02)
        for t in range(8):
            c = np.pi / 4 * t
            n_ = np.array((np.sin(c), 0, np.cos(c)))
            side = np.cross(UP, n_)
            runes(b, lambda u, v: n_ * (1.85 * np.cos(np.pi / 8) - 0.01 + 0.02) + side * u + UP * (0.56 + v), n_, 2, 0.34, rng, EMBER * (1.0 if on else 0.55), 0.14)
        b.merge(beast(folder, name, 'roc', (0.90, 0.88, 0.86), (1, 1, 1), (0.42, 0.43, 0.48), None, 0, EMBER * (1.05 if on else 0.50), size=1.45, seed=k), (0, 1.0, 0.1))
        for s in (-1, 1):                                                                         # le porche de pierre derrière lui
            menhir(b, (s * 2.35, -0.1, -1.75), (1.05, 5.3, 0.95), 0, rng, STONE, (0, -s * 1.5), 0, 0.14)
        beam_stone(b, (-3.2, 5.2, -1.75), (3.2, 5.2, -1.75), 1.15, 1.0, rng, STONE * (0.94, 0.98, 0.90), 0, 0.14)
        runes(b, lambda u, v: np.array((u, 5.42 + v, -1.75 + 0.60)), (0, 0, 1), 5, 0.58, rng, EMBER * (1.0 if on else 0.6), 0.12, 1.3)
        block(b, 'roc', (0, 0.22, 3.05), (1.5, 0.75, 1.3), STONE * 0.92, None, 0.09, 0.04, rng)
        bowl(b, (0, 0.58, 3.05), 0.74, rng, on, 13.0 if on else 0.0, 2.8, 6.5)
        y = g(*q)
        M.put(b, q[0], q[1], yaw, y=y, name='gardien_%s' % name)
        m = np.radians(yaw)
        fwd = np.array((np.sin(m), np.cos(m)))
        start = q + fwd * 3.8
        gully(M, rng, [start, start + fwd * 1.6, (start + fwd * 3 + foot[k]) / 2, foot[k] - M.down(M.foot) * -1.5, foot[k]], on, name)
        if not on or M.game:
            M.lights.append([q[0] + fwd[0] * 3.0, y + 2.6, q[1] + fwd[1] * 3.0, 'ffb070', 8.0, 1.0])


def gully(M, rng, points, on, name):
    """Rigole de pierre : quand l'écho répond, le feu y court jusqu'à la porte."""
    p = spline([(x, 0, z) for x, z in points], 26)
    y = M.court_y + 0.09
    d = unit(np.gradient(p, axis=0))
    side = np.cross(UP, d)
    b = Bag()
    sect = np.array(((-0.09, -0.12), (-0.09, 0.05), (-0.05, 0.09), (0.05, 0.09), (0.09, 0.05), (0.09, -0.12)))
    for s in (-1, 1):
        sweep(b, 'roc', p + side * s * 0.27 + UP * y, sect, None, STONE * 0.86, rng, flat=True)
    if on and M.game:                                                                             # la rigole éteinte, et le feu à part
        ribbon(b, 'roc', p + UP * (y + 0.02), UP, 0.40, (0.16, 0.14, 0.14))
        M.objects['rigole_%s' % name] = b
        b, y = Bag(), y + 0.015
        M.objects['feu_%s' % name] = b
    ribbon(b, 'lueur' if on else 'roc', p + UP * (y + 0.02), UP, 0.40, (1.0, 0.38, 0.10) if on else (0.16, 0.14, 0.14))
    if on:
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        for t in np.arange(0.5, s[-1], 0.85):
            q = np.array([np.interp(t, s, p[:, i]) for i in range(3)])
            b.flames.append([q[0], y + 0.02, q[2], rng.uniform(0.55, 1.0)])
        for t in np.linspace(0.12, 0.92, 4):
            q = p[int(t * 25)]
            b.halos.append([q[0], y + 0.5, q[2], FIRE, 1.8])
            b.pools.append([q[0], y + 0.4, q[2], FIRE, 3.4, 0.30])
    M.objects.setdefault('rigole_%s' % name, b)


def gate(M, rng, g, folder):
    """Les deux gardiens de la porte ; leurs épées croisées sont prises dans la glace qui barre l'escalier."""
    s0 = M.foot - 4.5
    down, out = M.down(s0), M.out(s0)
    D, O = np.array((down[0], 0, down[1])), np.array((out[0], 0, out[1]))
    yaw = float(np.degrees(np.arctan2(down[0], down[1])))
    X = turn(yaw) @ np.array((1.0, 0, 0))                                                        # la droite du modèle
    c = M.path(s0)
    base = np.array((c[0], float(M.path_y(s0)), c[1]))
    size, half = 4.6, 9.3
    foot = M.court_y + 1.7
    for k, s in enumerate((-1, 1)):
        b = Bag()
        at = base * (1, 0, 1) + X * s * half + D * 0.9 + UP * foot
        body = beast(folder, 'gardien', 'roc', (0.90, 0.88, 0.86), (1, 1, 1), (0.40, 0.41, 0.46), (0.86, 0.90, 0.84), 0.55, EMBER * 0.95, 'cristal', 1.0, k, 0.5)
        b.merge(body if s < 0 else body.mirrored(), at, yaw, scale=size)
        frame = lambda x, z: ((at + X * x + D * z)[0], (at + X * x + D * z)[2])
        courses(b, frame, 3.5, 4.2, foot + 0.05, float(M.court_y) - 3.0, rng, 1.0, 2.0, 2.2, 0.30, STONE * 0.94)
        for q in range(16):
            u = rng.uniform(0.25, 1.7)
            tip = at + (X * -s * (1.02 + 0.812 * u) + UP * (2.72 + 0.583 * u - 0.10)) * size + D * (0.22 * size + rng.uniform(-0.12, 0.12))
            long = rng.uniform(0.5, 1.6) * (1 + 0.6 * (u > 1.1))
            icicle(b, tip, long, 0.05 + 0.045 * long, rng, tint=(0.94, 0.98, 1.0))
        fire = at + X * -s * 2.9 + D * 4.9
        fire[1] = g(fire[0], fire[2])
        block(b, 'roc', fire + UP * 0.6, (1.4, 1.5, 1.4), STONE * 0.95, turn(yaw), 0.10, 0.05, rng)
        bowl(b, fire + UP * 1.32, 0.95, rng, True, 18.0, 3.4, 8.0)
        M.objects['colosse_%d' % k] = b
    b = Bag()
    X2 = np.array((O[0], 0, O[2]))
    for row, (n, high, off) in enumerate(((9, 9.6, -1.4), (10, 7.0, -0.5), (11, 4.2, 0.5))):         # le mur de glace
        for k in range(n):
            t = (k + 0.5) / n * 2 - 1
            p = base + X2 * t * 6.6 + D * (off + rng.uniform(-0.3, 0.3)) - UP * (1.0 + 0.7 * max(off, 0))
            h = high * (0.72 + 0.34 * (1 - abs(t))) * rng.uniform(0.82, 1.14)
            shard(b, 'glace', p, unit(UP + X2 * (-t * 0.10 + rng.uniform(-0.08, 0.08)) + D * rng.uniform(-0.05, 0.08)) * h, h * 0.125 * rng.uniform(0.9, 1.2), rng, np.array((0.72, 0.90, 1.0)) * rng.uniform(0.85, 1.08), 7, 0.20)
    b.halos.append([*(base + UP * 3.6 + D * 0.8), '9cd8ff', 4.4])
    M.objects['mur_de_glace'] = b
    M.home(b).lights.append([*(base + UP * 4.6 - D * 2.6), '8cd0ff', 11.0, 1.8])


def stele(M, rng, g, folder):
    """La pierre à runes : le serpent rouge fait le tour, trois petites bêtes disent l'ordre (un, deux, trois feux)."""
    x, z = M.stele
    y = g(x, z)
    yaw = float(np.degrees(np.arctan2(M.court[0] - x, M.court[1] - z)))
    b = Bag()
    line = spline([(-1.45, -0.6, 0), (-1.62, 1.4, 0), (-1.55, 3.4, 0), (-1.05, 4.9, 0), (0.05, 5.55, 0), (1.10, 5.0, 0), (1.60, 3.5, 0), (1.66, 1.5, 0), (1.42, -0.6, 0)], 30)[:, :2]
    k = len(line)
    mid = np.array((0, 2.6))
    ring = lambda q, zz: np.concatenate([line + unit(mid - line) * q, np.full((k, 1), zz)], 1)
    v = np.vstack([ring(0.02, -0.80) + rng.normal(0, 0.02, (k, 3)), ring(-0.03, -0.35) + rng.normal(0, 0.025, (k, 3)), ring(0, -0.08), ring(0.10, 0.0), [[*mid, 0.0]]])
    j = np.arange(k)
    m = (j + 1) % k
    f = np.vstack([np.concatenate([np.stack([q * k + j, (q + 1) * k + j, q * k + m], 1), np.stack([q * k + m, (q + 1) * k + j, (q + 1) * k + m], 1)]) for q in range(3)] + [np.stack([3 * k + j, np.full(k, 4 * k), 3 * k + m], 1)])
    if np.cross(v[f[-1, 1]] - v[f[-1, 0]], v[f[-1, 2]] - v[f[-1, 0]])[2] < 0:
        f = f[:, ::-1]
    b.boxed('roc', v, f, STONE, 0.35, rng)
    RED, DARK = np.array((0.70, 0.17, 0.11)), np.array((0.22, 0.08, 0.07))
    inner = line[2:-2] + unit(mid - line[2:-2]) * 0.42                                                  # le corps du serpent
    body = spline([(*q, 0.012) for q in np.vstack([inner[1::3], [(0.98, 0.95), (0.40, 0.62), (-0.35, 0.80), (-0.62, 1.45), (-0.10, 1.95), (0.50, 1.80)]])], 90)
    ribbon(b, 'roc', body, (0, 0, 1), np.interp(np.arange(90), (0, 8, 62, 89), (0.08, 0.40, 0.40, 0.24)), RED)
    d = unit(np.gradient(body, axis=0))
    off = np.stack([-d[:, 1], d[:, 0], 0 * d[:, 0]], 1)
    w = np.interp(np.arange(90), (0, 8, 62, 89), (0.08, 0.40, 0.40, 0.24))[:, None] / 2
    for s in (-1, 1):
        ribbon(b, 'roc', body + off * w * s + (0, 0, 0.006), (0, 0, 1), 0.035, DARK)
    for q in range(8, 62, 4):                                                                          # les runes, le long du corps
        P, t, n = body[q], d[q], off[q]
        for stroke in rune(rng):
            ribbon(b, 'cristal', np.array([P + t * (u * 0.26) + n * ((v_ - 0.5) * 0.26) + (0, 0, 0.010) for u, v_ in stroke]), (0, 0, 1), 0.030, EMBER * 1.05)
    head = body[-1]
    b.boxed('roc', [head + q for q in ((0.05, 0.16, 0.012), (0.42, 0.04, 0.012), (0.05, -0.14, 0.012), (-0.12, 0.0, 0.03))], ((0, 2, 1), (0, 3, 2), ), RED)
    ribbon(b, 'cristal', [head + (0.06 + 0.035 * np.sin(t), 0.03 + 0.035 * np.cos(t), 0.03) for t in np.linspace(0, 2 * np.pi, 8)], (0, 0, 1), 0.03, EMBER * 1.2)
    for s in range(3):                                                                                    # trois spirales liées, au cœur de la pierre
        a = s * 2 * np.pi / 3
        c = np.array((np.sin(a) * 0.44, 3.45 + np.cos(a) * 0.44, 0.016))
        ribbon(b, 'cristal', [c + (np.sin(t + a) * r * 0.40, np.cos(t + a) * r * 0.40, 0) for t, r in zip(np.linspace(0, 2 * np.pi * 1.6, 26), np.linspace(0.08, 1, 26))], (0, 0, 1), 0.055, EMBER)
    block(b, 'roc', (0, 0.30, 1.35), (4.3, 1.2, 1.15), STONE * 0.94, None, 0.10, 0.05, rng)
    for q, name in enumerate(('corbeau', 'renard', 'loup')):
        px = (q - 1) * 1.36
        M.sign(b, q, name, beast(folder, name + '_petit', 'roc', (0.92, 0.90, 0.88), (1, 1, 1), (0.42, 0.43, 0.48), mark=EMBER * 0.85, size=0.44, seed=q), (px, 0.90, 1.30), x, y, z, yaw)
        for t in range(q + 1):
            p = np.array((px + (t - q / 2) * 0.30, 0.48, 1.94))
            ring_ = np.array([p + (np.sin(e) * 0.095, np.cos(e) * 0.095, 0) for e in np.arange(8) * np.pi / 4])
            b.boxed('lueur', np.vstack([ring_, [p + (0, 0, 0.04)]]), np.stack([np.arange(8), np.full(8, 8), (np.arange(8) + 1) % 8], 1)[:, ::1 if q >= 0 else 1], (1.0, 0.50, 0.16), 0, rng)
    b.halos.append([0, 2.9, 0.9, FIRE, 2.0])
    M.put(b, x, z, yaw, y=y, name='stele')
    f_ = unit((M.court[0] - x, 0, M.court[1] - z))
    M.lights.append([x + f_[0] * 3.0, y + 2.6, z + f_[2] * 3.0, 'ff9a50', 8.0, 1.8])


def frozen(M, cliffs, rng):
    """Trois cascades gelées : une au-dessus du sentier, deux entre les géants."""
    b = Bag()
    s = 66.0
    o = M.out(s)
    cascade(b, cliffs.surface, M.path(s, -14.0), o, 5.6, 7.9, rng, lobes=6, thick=0.8)
    M.objects['chute_sentier'] = b
    for k, (deg, wide, reach) in enumerate(((-39.0, 6.0, 17.0), (-1.5, 4.8, 15.0))):
        b = Bag()
        a = np.radians(deg)
        d = np.array((np.sin(a), np.cos(a)))
        cascade(b, cliffs.surface, d * 32.9, d, wide, reach, rng, M.top - THICK + 0.3, lobes=(7, 6)[k], thick=0.9)
        M.objects['chute_%d' % k] = b


def wild(M, rng, g):
    """Sapins et rochers autour de la placette, là où la montagne rejoint le relief."""
    for x, z, k in ((-19, 95, 1.0), (-24, 91, 1.25), (-15, 98, 0.85), (-28, 97, 1.1), (-22, 100, 1.3), (20, 92, 0.9), (17, 96, 1.15), (-31, 88, 0.9), (-9, 100, 1.05), (12, 99, 0.8)):
        M.tree('pine', x, z, k, rng.uniform(0, 360))
    b = Bag()
    for k in range(26):
        a = rng.uniform(0.35, 2.75)
        r = rng.uniform(16.5, 23)
        x, z = M.court + r * np.array((np.cos(a), np.sin(a)))
        if x < -13 and z < 91 or M.game and M.way_out(x, z) > 0.05:
            continue
        w = rng.uniform(0.8, 2.6)
        boulder(b, (x, g(x, z) + 0.2 * w, z), (w, w * rng.uniform(0.6, 0.9), w * rng.uniform(0.7, 1.1)), k, 2, tint=STONE * (0.92, 0.95, 0.88), rot=turn(rng.uniform(0, 360)), top=(0.52, 0.60, 0.38))
    M.objects['eboulis'] = b


def mountain(survey, folder, M=None):
    M = M or Mountain(survey, 'montagne-1')
    M.prepare(DUG)
    g = lambda x, z: float(M.floor(x, z))
    rng = np.random.default_rng(471)

    cliffs = Cliffs(M, 5.4, 1, uneven=0.62, follow=(0.08, 0.45))
    for deg in GIANTS:                                                                             # un replat taillé sous les pieds de chaque porteur
        a = np.radians(deg)
        lat, far = (q.ravel() for q in np.meshgrid(np.arange(-5.6, 5.7, 0.4), np.arange(34.4, FEET + 5.0, 0.4)))
        cliffs.shelf(np.stack([np.sin(a) * far + np.cos(a) * lat, np.cos(a) * far - np.sin(a) * lat], 1), SOLE - 0.6)

    def shadowed(tone, c, top, rng):                                                               # la roche derrière eux, plus sombre : ils s'en détachent
        deg = np.degrees(np.arctan2(c[0], c[1]))
        return tone * (0.66 if np.hypot(*c) < 35.5 and 124 < top < M.top - 0.2 and -88 < deg < 46 else 1.0)
    phi = np.arctan2(cliffs.p[:, 0], cliffs.p[:, 1])
    low = cliffs.crown & (brim(M, phi) > 2.0)
    cliffs.kerb[low] = -0.6                                                                       # sous l'anneau
    cliffs.build(lambda k: M.objects.setdefault('falaise_%d' % k, Bag()), base=ROCK, tile=1.4, paint=shadowed)
    stairs(M, rng)
    parapet(M, np.random.default_rng(61))
    stand(M, giant_stone(M), 6100)
    portal(M, np.random.default_rng(62), 3.6, 'dernier_portique', 8.2, 8.3)
    portal(M, np.random.default_rng(63), 75.0, 'portique_haut', 9.0)
    portal(M, np.random.default_rng(64), 97.0, 'portique_bas', 9.0)
    bearers(M, np.random.default_rng(65), folder)
    summit_ring(M, np.random.default_rng(66))
    summit(M, np.random.default_rng(67), g)
    court(M, np.random.default_rng(68), g)
    guardians(M, np.random.default_rng(69), g, folder)
    gate(M, np.random.default_rng(70), g, folder)
    stele(M, np.random.default_rng(71), g, folder)
    frozen(M, cliffs, np.random.default_rng(72))
    wild(M, np.random.default_rng(73), g)
    at = lambda s, a, up: (float(M.path(s, a)[0]), float(M.path_y(s)) + up, float(M.path(s, a)[1]))
    M.view('haut', (-50, 98, 98), (-8, 108, 14), 74, hour=8.3, cloud=0.25)
    M.view('profil', (-50, 84, 112), (-11, 104, 28), 74, hour=8.3, cloud=0.25)
    M.view('profil2', (-50, 84, 112), (-11, 104, 28), 74, hour=22.5, night=1.0)
    M.view('placette', (-1.5, 70.5, 99.0), (-2.2, 57.5, 72), 62, hour=8.3, cloud=0.25)
    M.view('porte', (2.6, 56.0, 78.8), (-12, 62.6, 71.8), 68, hour=8.3, cloud=0.25)
    M.view('gardiens', (-4.5, 55.9, 78.0), (6.4, 57.2, 76.4), 60, hour=14.5, cloud=0.25)
    M.view('stele', (-1.4, 55.9, 77.6), (-8.4, 56.8, 84.6), 58, hour=13.0, cloud=0.25)
    M.view('geants', (-46, 118, 62), (-16, 138, 26), 62, hour=7.0, cloud=0.25)
    M.view('montee', at(105, 1.5, 1.9), at(70, -1.5, 5.5), 68, hour=9.0, cloud=0.25)
    M.view('montee2', at(30, 2.2, 2.2), at(62, 1.5, 1.0), 66, hour=9.0, cloud=0.25)
    M.view('chute', at(72.5, 4.5, 2.0), at(64, -6.0, 5.5), 70, hour=9.0, cloud=0.25)
    M.view('sommet', (11.4, 153.9, 6.6), (-3.0, 153.6, -4.0), 62, hour=8.3, cloud=0.25)
    M.view('nuit', (-50, 98, 98), (-8, 108, 14), 74, hour=22.5, night=1.0)
    M.view('nuit2', (-1.5, 70.5, 99.0), (-2.2, 57.5, 72), 62, hour=22.5, night=1.0)
    M.view('nuit3', (11.4, 153.9, 6.6), (-3.0, 153.6, -4.0), 62, hour=22.5, night=1.0)
    M.view('nuit4', (-46, 118, 62), (-16, 138, 26), 62, hour=22.5, night=1.0)
    M.view('nuit5', at(105, 1.5, 1.9), at(70, -1.5, 5.5), 68, hour=22.5, night=1.0)
    M.view('abri', at(33.0, 0.5, 1.8), at(26.0, 2.6, 2.6), 66, hour=9.0, cloud=0.25)
    M.view('abri2', at(74.0, -0.5, 1.9), at(64.0, -2.4, 2.8), 70, hour=9.0, cloud=0.25)
    M.view('abri3', at(74.0, -0.5, 1.9), at(64.0, -2.4, 2.8), 70, hour=22.5, night=1.0)
    M.view('abri4', at(105.0, 0.5, 2.0), at(92.0, 0.5, 3.4), 72, hour=9.0, cloud=0.25)
    M.host('hill_dragon')
    M.person('militia', -7.5, 77.0, 234, 1)
    M.person('militia', *map(float, M.path(97.0, 1.0)), float(np.degrees(np.arctan2(*-np.asarray(M.down(97.0))))), 4, y=float(M.path_y(97.0)) + 0.05)
    return M


if __name__ == '__main__':
    M = mountain(sys.argv[1], sys.argv[4])
    fine = [k for k in M.objects if k.startswith(('placette', 'bornes', 'mur_de', 'colosse', 'gardien', 'stele', 'rigole'))]
    high = [k for k in M.objects if k in ('dallage', 'trones', 'nid')]
    M.shade(cell=0.6, strength=0.55, only=[k for k in M.objects if k not in fine + high])
    M.shade(cell=0.2, strength=0.62, only=fine)
    M.shade(cell=0.2, strength=0.62, only=high)
    M.write(sys.argv[3], sys.argv[2], dict(dragon=True, radius=100, spare=[[-50, 112, 38]]))
