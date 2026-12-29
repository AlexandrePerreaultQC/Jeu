"""Parures communes aux bêtes : fers, runes qui luisent, cristaux, colliers. Tout s'appuie sur le
volume du corps ; ce qui luit porte une matière « lueur_… », que le jeu fait briller dans le noir."""
import math
import random

import numpy as np

import atelier as At
from atelier import F, L, T
import opus_atours as K
import opus_matieres as M


# --- Échantillons -------------------------------------------------------------------------

def fer(low=(46, 43, 42), high=(98, 92, 86), rust=(108, 58, 32), amount=0.5, seed=4, long=0.30, wide=0.08):
    """Fer forgé qui se répète (bandes, maillons)."""
    return T.Swatch(lambda t: M.iron(t, low, high, rust, amount, seed), long, wide, 1.2, wrap=True, lie='across')


def corde(low=(66, 52, 34), high=(150, 126, 88), seed=3):
    return T.Swatch(lambda t: M.cord(t, low, high, K.CORD, seed=seed), 0.1634, math.tau * K.CORD, 1.5, wrap=True, lie='across')


def braise(deep=(150, 38, 8), core=(255, 196, 96), seed=2):
    """Trait de rune : cœur clair, bords plus rouges (S le long, V autour, 0 à 1)."""
    deep, core = np.asarray(deep, F), np.asarray(core, F)

    def tile(u, v):
        a = L.fbm(np.stack([u * 3, v * 5, v * 0], 1).astype(F), 2.0, 3, seed)
        k = np.clip(1 - np.abs(u - 0.5) * 2.6 + 0.45 * a, 0, 1)
        return L.mix(deep, core, k)
    return T.Swatch(tile, 0.05, 0.02, 1.0, unit=True, shade=1.0)


def glace(deep=(22, 74, 104), mid=(70, 138, 164), pale=(176, 214, 222), seed=5, variants=3):
    """Cristal : cœur profond au pied, arêtes et pointe claires, fêlures et bulles (S pied à pointe,
    V le tour : un sixième par face)."""
    deep, mid, pale = (np.asarray(k, F) for k in (deep, mid, pale))

    def tile(u, v):
        p = np.stack([u * 6, v * 3.2, u * 0], 1).astype(F)
        a = L.fbm(p, 1.3, 4, seed)
        crack = L.ridges(p + 0.25 * a[:, None], 1.5, 2, seed + 3)
        face = np.abs((u * 6) % 1 - 0.5) * 2
        tone = np.take(np.array([0.0, 0.35, -0.2, 0.25, -0.1, 0.15], F), np.minimum((u * 6).astype(int), 5))
        c = L.mix(deep, mid, np.clip(0.15 + 0.75 * v + 0.40 * a + tone * 0.5, 0, 1))
        c = L.mix(c, pale, L.step(0.55, 1.0, v + 0.20 * a))
        c = L.mix(c, pale, L.step(0.90, 1.0, face) * 0.85)
        c = L.mix(c, pale, L.step(0.88, 0.99, crack) * 0.55)
        return L.mix(c, deep * 0.6, L.step(0.12, 0.0, v) * 0.7)
    return T.Swatch(tile, 0.14, 0.12, 1.3, unit=True, shade=1.0)


# --- Formes --------------------------------------------------------------------------------

# Ni flèche dressée, ni fourche à trois dents, ni éclair, ni losange à deux pieds : des groupes haineux se sont emparés
# de ces runes-là (de même dans golem/coulee.py). Ne pas les remettre.
GLYPHS = [  # bâtons à la manière des runes : segments (x0, y0, x1, y1), hauteur 1
    [(0, 0, 0, 1), (0, .95, .42, .62), (.42, .62, 0, .34)],
    [(0, 0, 0, 1), (0, .55, .45, .98), (0, .55, .45, .10)],
    [(0, 0, 0, 1), (.5, 0, .5, 1), (0, .72, .5, .36)],
    [(0, 0, .25, 1), (.25, 1, .5, 0), (.12, .48, .50, .74)],
    [(0, 0, 0, 1), (0, 1, .4, .80), (0, .66, .4, .46)],
    [(.22, 0, .22, 1), (0, .28, .44, .72)],
    [(0, .5, .25, 1), (.25, 1, .5, .5), (.5, .5, .25, 0), (.25, 0, 0, .5)],
    [(0, 0, 0, 1), (0, .30, .42, .56), (.42, .56, .42, 0)],
    [(0, 0, .5, 1), (0, 1, .5, 0)],
    [(.25, .5, .25, 1), (.25, .5, 0, 0), (.25, .5, .5, 0)],
]


def rune(bag, mat, at, normal, up, high, glyph, r=0.0016, wide=1.0, lift=0.0):
    """Une rune en relief léger : at, son milieu sur la surface."""
    n = L.unit(normal)
    v = np.asarray(up, float)
    v = L.unit(v - n * (v @ n))
    u = np.cross(v, n)
    strokes = GLYPHS[glyph % len(GLYPHS)]
    mid = 0.5 * (min(min(s[0], s[2]) for s in strokes) + max(max(s[0], s[2]) for s in strokes))
    for x0, y0, x1, y1 in strokes:
        a, b = (np.asarray(at, float) + (u * (x - mid) * wide + v * (y - 0.5)) * high + n * lift for x, y in ((x0, y0), (x1, y1)))
        d = L.unit(b - a)
        L.tube(bag, mat, [a - d * r * 0.6, (a + b) / 2, b + d * r * 0.6], [r * 0.8, r * 1.15, r * 0.8], 4, flat=1.0, up=n, unit=True)


def cristal(bag, mat, foot, way, r, length, seed=1, sides=6, taper=0.86, waist=0.62):
    """Cristal à six pans, un peu tordu, pointe décentrée. Tuile : S du pied à la pointe, V le tour."""
    rnd = random.Random(seed)
    d = L.unit(way)
    u = L.unit(np.cross(d, [0.31, 0.2, 0.93]))
    w = np.cross(d, u)
    a0 = rnd.uniform(0, 6)
    a = a0 + np.arange(sides) / sides * math.tau
    k = np.array([rnd.uniform(0.82, 1.18) for _ in range(sides)])
    ring = np.cos(a)[:, None] * u + np.sin(a)[:, None] * w
    foot = np.asarray(foot, float)
    cut = np.array([rnd.uniform(-0.07, 0.07) for _ in range(sides)])
    tip = u * rnd.uniform(-0.3, 0.3) * r + w * rnd.uniform(-0.3, 0.3) * r
    P = [foot - d * length * 0.12 + ring * r * 0.9 * k[:, None],
         foot + d * (length * (waist + cut))[:, None] + ring * r * taper * k[:, None],
         np.repeat((foot + d * length + tip)[None], sides, 0) + ring * r * 0.03]
    bag.grid(mat, np.array(P), np.array([0.0, waist, 1.0]), np.linspace(0, 1, sides + 1), closed=True)


def grappe(bag, mat, field, at, way, size, count=6, seed=1, spread=0.55, r=0.16):
    """Grappe de cristaux plantée dans une surface ; size : longueur du plus grand."""
    rnd = np.random.default_rng(seed)
    d = L.unit(way)
    for k in range(count):
        out = rnd.normal(0, 1, 3)
        out = L.unit(out - d * (out @ d))
        far = 0.0 if k == 0 else rnd.uniform(0.25, 1.0)
        ln = size * (1.0 if k == 0 else rnd.uniform(0.35, 0.85) * (1 - 0.35 * far))
        p = field.settle(np.asarray(at, float) + out * far * size * 0.36)[0]
        cristal(bag, mat, p - d * ln * 0.06, L.unit(d + out * spread * far * rnd.uniform(0.6, 1.3)), ln * r * rnd.uniform(0.8, 1.2), ln, seed * 31 + k)


def tour(fields, centre, axis, front, n=48, lift=0.0, reach=0.6, smooth=6):
    """Tour d'un cou : points de la peau autour de centre, dans le plan de normale axis ; le premier
    est du côté de front. Rend (points, sens vers le dehors)."""
    ax = L.unit(axis)
    f = np.asarray(front, float)
    f = L.unit(f - ax * (f @ ax))
    s = np.cross(ax, f)
    P, out = [], []
    for k in range(n):
        a = math.tau * k / n
        d = f * math.cos(a) + s * math.sin(a)
        t = np.arange(0.02, reach, 0.002)
        q = np.asarray(centre, float) + d * t[:, None]
        v = np.min([fd.value(q) for fd in fields], axis=0)
        i = np.nonzero(v > 0)[0]
        far = t[i[0]] if len(i) else reach
        P.append(far)
        out.append(d)
    far = np.array(P)
    for _ in range(smooth):
        far = np.maximum((np.roll(far, 1) + 2 * far + np.roll(far, -1)) / 4, far * 0.92)
    out = np.array(out)
    return np.asarray(centre, float) + out * (far + lift)[:, None], out


def cercle(bag, mat, P, out, axis, wide, thick, bevel=0.25, seed=1, nicks=0.0):
    """Bande de fer fermée (collier, entrave) : P ligne médiane de la face interne, out vers dehors.
    S le long (m), V en travers (m)."""
    n = len(P)
    ax = L.unit(axis)
    rnd = np.random.default_rng(seed)
    h = wide / 2
    prof = [(-h, 0), (-h, thick * (1 - bevel)), (-h * (1 - bevel * 0.6), thick), (h * (1 - bevel * 0.6), thick), (h, thick * (1 - bevel)), (h, 0)]
    rows = []
    for a, b in prof:
        w = rnd.uniform(-1, 1, n) * nicks if b > 0 else 0
        rows.append(P + ax * (a + w)[:, None] if np.ndim(w) else P + ax * a)
        rows[-1] = rows[-1] + out * b
    G = np.stack(rows, 1)
    G = np.concatenate([G, G[:1]])
    S = np.append(L.arc_length(P), L.arc_length(np.vstack([P, P[:1]]))[-1])
    V = np.concatenate([[0], np.cumsum([math.hypot(prof[k + 1][0] - prof[k][0], prof[k + 1][1] - prof[k][1]) for k in range(len(prof) - 1)])])
    bag.grid(mat, G, S, V)


def chaine(bag, mat, points, size=0.05, r=0.008, normals=None, seg=10, sides=5, broken=True):
    """Chaîne posée le long des points ; broken : le dernier maillon est ouvert et tordu. Rend le bout."""
    K.chain(bag, mat, points, size, r, normals, seg, sides)
    P = L.spline(points, 60)
    end, t = P[-1], L.unit(P[-1] - P[-4])
    if broken:
        n = np.asarray(normals[-1] if normals is not None else [0, 0, -1], float)
        n = L.unit(n - t * (n @ t))
        b = np.cross(n, t)
        a = np.linspace(-1.2, 3.5, 11)
        ring = [end + t * size * 0.45 - t * math.cos(q) * size * 0.55 + b * math.sin(q) * size * 0.36 + n * r * 0.8 * (q - 1.2) * 0.4 for q in a]
        L.tube(bag, mat, ring, [r] * 10 + [r * 0.75], sides)
    return end


# --- Flèches et plumes ----------------------------------------------------------------------

def plume(low=(96, 88, 78), high=(150, 140, 124), bar=None, bars=4, quill=(166, 150, 118), seed=1, tip=None):
    """Tuile d'une plume : S du pied à la pointe, V en travers (0,5 : le bord, 0 et 1 : le tuyau)
    pour une palme de flèche ; la même, tuyau au milieu, avec quill au centre : voir penne."""
    low, high, quill = (np.asarray(k, F) for k in (low, high, quill))

    def tile(u, v):
        x = 1 - np.abs(u - 0.5) * 2
        barb = L.gnoise(np.stack([v * 30 - x * 6, x * 1.2, v * 0], 1).astype(F), seed)
        c = L.mix(low, high, np.clip(0.5 + 0.9 * barb + 0.15 * x, 0, 1))
        if bar is not None:
            c = L.mix(c, bar, L.step(0.15, 0.45, np.sin((v * bars - x * 0.35) * math.tau)) * 0.85)
        if tip is not None:
            c = L.mix(c, tip, L.step(0.72, 0.90, v + 0.10 * barb))
        return L.mix(c, quill, L.step(0.12, 0.04, x))
    return tile


def penne(low, high, bar=None, bars=5, quill=(120, 104, 80), seed=1, tip=None):
    """Tuile d'une grande plume (aile, queue) : tuyau au milieu, barbes obliques de chaque côté."""
    side = plume(low, high, bar, bars, quill, seed, tip)
    return lambda u, v: side((u + 0.5) % 1.0, v)


def grande_plume(bag, mat, foot, way, up, length, width, bow=0.25, side=0.0, fold=0.12, n=6, blunt=0.75, bare=0.10):
    """Plume entière, peinte des deux côtés (tuile penne : S du pied à la pointe, V en travers).
    way : sens du tuyau ; up : le dessus ; bow : courbure vers le dessous ; side : courbure de
    côté ; blunt : largeur près de la pointe ; bare : part nue du tuyau. Rend la pointe."""
    d = L.unit(way)
    u = np.asarray(up, float)
    u = L.unit(u - d * (u @ d))
    s = np.cross(d, u)
    t = np.linspace(0, 1, n)
    c = np.asarray(foot, float) + d * (length * t)[:, None] - u * (bow * length * t ** 2)[:, None] + s * (side * length * t ** 2)[:, None]
    w = width / 2 * np.interp(t, [0, bare, bare + 0.14, 0.55, 0.86, 1], [0.05, 0.08, 0.72, 1.0, blunt, 0.10])
    T_ = L.unit(np.gradient(c, axis=0))
    B = L.unit(np.cross(T_, u))
    N = np.cross(B, T_)
    drop = N * (fold * w)[:, None]
    q = N * (0.035 * width)
    bag.grid(mat, np.stack([c - B * w[:, None] - drop, c + q, c + B * w[:, None] - drop, c - q * 0.4], 1), t, np.array([0, 0.5, 1.0, 0.5, 0.0]), closed=True)
    return c[-1]


def etoile(bag, mat, at, normal, up, size, lift=0.0015, turn=0.0):
    """Étoile à quatre branches, posée sur la surface."""
    n = L.unit(normal)
    v = np.asarray(up, float)
    v = L.unit(v - n * (v @ n))
    u = np.cross(v, n)
    c = np.asarray(at, float) + n * lift
    for k, (a, w) in enumerate(((turn, 1.0), (turn + math.pi / 2, 0.68))):
        d = u * math.sin(a) + v * math.cos(a)
        L.tube(bag, mat, [c - d * size * w, c, c + d * size * w], [size * 0.02, size * 0.17, size * 0.02], 4, up=n, unit=True)


# --- Laine, sacoche, clés, vaisselle -----------------------------------------------------------

def tricot(stripes, long, wide, size=0.0070, seed=1, res=1.2):
    """Laine tricotée, mailles en V. stripes : [(couleur, longueur le long)] ; le motif doit tenir un
    nombre entier de fois dans long."""
    ends = np.cumsum([q for _, q in stripes])
    colors = np.array([c for c, _ in stripes], F)

    def paint(t):
        v = t.V / size
        col = np.floor(v)
        x = v - col - 0.5
        y = t.S / size + np.abs(x) * 1.25
        row = np.floor(y)
        yarn = np.sqrt(np.clip(1 - (2 * (y - row) - 1) ** 2, 0, 1)) * L.step(0.50, 0.40, np.abs(x)) * L.step(0.02, 0.10, np.abs(x))
        fuzz = L.gnoise(np.stack([t.S * 900, t.V * 500, t.V * 0], 1).astype(F), seed)
        c = colors[np.minimum(np.searchsorted(ends, np.mod(row * size, ends[-1]) + 1e-6), len(ends) - 1)]
        worn = L.fbm(np.stack([t.S, t.V, t.V * 0], 1).astype(F), 22, 3, seed + 3)
        return c * (0.60 + 0.46 * yarn + 0.16 * fuzz + 0.14 * worn)[:, None], (0.0012 * yarn).astype(F)
    return T.Swatch(paint, long, wide, res, wrap=True, lie='across', v0=-wide / 2)


def echarpe(bag, mat, P, out, axis, wide, thick, folds=2.4, seed=1, m=9):
    """Tour d'écharpe épais, à plis (P, out : voir tour). S le long (m), V en travers (m, 0 au milieu)."""
    n = len(P)
    ax = L.unit(axis)
    rnd = np.random.default_rng(seed)
    a = np.linspace(-1, 1, m)
    turn = np.arange(n) / n * math.tau
    w = wide / 2 * (1 + 0.16 * np.sin(turn * 2 + rnd.uniform(0, 6)) + 0.08 * np.sin(turn * 5 + rnd.uniform(0, 6)))
    rows = np.empty((n, m, 3))
    for j, q in enumerate(a):
        high = thick * np.sqrt(max(1 - q * q, 0.0)) * (1 + 0.24 * np.sin(q * math.pi * folds + 0.8 * np.sin(turn * 2 + seed) + turn * 1.0))
        rows[:, j] = P + ax * (q * w)[:, None] + out * (high - 0.001)[:, None]
    rows = np.concatenate([rows, rows[:1]])
    S = np.append(L.arc_length(P), L.arc_length(np.vstack([P, P[:1]]))[-1])
    bag.grid(mat, rows, S, a * wide * 0.5)


def pan(bag, mat, fields, start, way, long, wide, thick=0.008, lift=0.006, flare=1.15, folds=1.0, n=9, m=7, seed=1, fringe=None, pull=0.75):
    """Pan de tissu qui pend de start le long du corps, à plis, avec franges. Rend le milieu du bas."""
    rnd = np.random.default_rng(seed)
    p, g = np.asarray(start, float), L.unit(way)
    mid, nor = [], []
    val = lambda q: np.min([f.value(q) for f in fields], axis=0)
    for k in range(n):
        d = [(val(p[None] + e * 0.006) - val(p[None] - e * 0.006))[0] for e in np.eye(3)]
        q = L.unit(np.array(d))
        v = float(val(p[None])[0])
        p = p + q * (lift - v if v < lift else -(v - lift) * pull * 0.6)
        mid.append(p)
        nor.append(q)
        g = L.unit(g * 0.55 + np.array([0, -0.45, 0]) + rnd.uniform(-0.05, 0.05, 3))
        p = p + L.unit(g - q * (g @ q)) * long / (n - 1)
    C, N = L.spline(np.array(mid), n), L.unit(np.stack([np.convolve(np.pad(np.array(nor)[:, i], 1, mode='edge'), [0.25, 0.5, 0.25], 'valid') for i in range(3)], 1))
    T_ = L.unit(np.gradient(C, axis=0))
    B = L.unit(np.cross(N, T_))
    t = np.linspace(0, 1, n)
    a = np.linspace(-1, 1, m)
    w = wide / 2 * (0.78 + (flare - 0.78) * t)
    P = C[:, None] + B[:, None] * (a[None] * w[:, None])[..., None] + N[:, None] * (thick * 0.9 * folds * (0.35 + 0.65 * t[:, None]) * (0.5 + 0.5 * np.sin(a[None] * 5.2 + t[:, None] * 2.0 + seed)))[..., None]
    M_ = L.unit(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)))
    if (M_ * N[:, None]).sum(2).mean() < 0:
        M_ = -M_
    ring = np.concatenate([P + M_ * thick, P[:, ::-1]], 1)
    v_ = np.concatenate([a, a[::-1]]) * wide / 2
    bag.grid(mat, ring, L.arc_length(C), np.append(v_, v_[0]), closed=True, caps=True)
    if fringe:
        for j in np.linspace(0, m - 1, int(wide * flare / 0.0075)):
            i = int(min(j, m - 2))
            q = P[-1, i] * (1 - j + i) + P[-1, i + 1] * (j - i) + N[-1] * thick * 0.5
            e = L.unit(T_[-1] + rnd.uniform(-0.25, 0.25, 3) + np.array([0, -0.3, 0]))
            L.tube(bag, fringe, [q - T_[-1] * 0.004, q + e * wide * 0.16, q + (e + np.array([0, -0.2, 0])) * wide * rnd.uniform(0.26, 0.38)], [0.0030, 0.0034, 0.0012], 4, ref=K.CORD)
    return C[-1]


def cle(bag, mat, at, way, up, long=0.10, r=0.0034, seed=1):
    """Grosse clé de fer : anneau au pied, tige, panneton au bout."""
    d = L.unit(way)
    u = np.asarray(up, float)
    u = L.unit(u - d * (u @ d))
    s = np.cross(d, u)
    at = np.asarray(at, float)
    R_ = long * 0.155
    c = at + d * R_
    K.closed_tube(bag, mat, [c + (d * math.cos(b) + u * math.sin(b) * 1.12) * R_ for b in np.arange(12) / 12 * math.tau], r * 0.95, 5, s)
    a = at + d * R_ * 2
    L.tube(bag, mat, [a - d * r, a + d * long * 0.05, a + d * long * 0.09, a + d * long * 0.13, a + d * (long - 2 * R_), a + d * (long - 2 * R_ + r)], np.array([1.0, 1.0, 1.9, 1.0, 1.0, 0.3]) * r, 6)
    for k, (q, h) in enumerate(((0.62, 0.19), (0.70, 0.13), (0.78, 0.20), (0.86, 0.16))):
        e = a + d * (long - 2 * R_) * q / 0.90
        L.tube(bag, mat, [e, e - u * long * h], [r * 0.95, r * 0.85], 4, flat=0.55, up=d)
    return c


def tourne(bag, mat, foot, axis, profile, sides=12):
    """Objet tourné (coupe, chandelier) : profile [(hauteur, rayon)...], mètres. S : 0 à 1."""
    d = L.unit(axis)
    P = [np.asarray(foot, float) + d * h for h, _ in profile]
    u = L.unit(np.cross(d, [0.31, 0.2, 0.93]))
    w = np.cross(d, u)
    a = np.arange(sides) / sides * math.tau
    ring = np.cos(a)[:, None] * u + np.sin(a)[:, None] * w
    G = np.array([p + ring * max(r, 1e-4) for p, (_, r) in zip(P, profile)])
    S = L.arc_length(np.array([(h, r) for h, r in profile], float))
    bag.grid(mat, G, S, np.linspace(0, math.tau * max(r for _, r in profile), sides + 1), closed=True)


def sacoche(b, name, mat, centre, out, up, wide=0.11, high=0.085, deep=0.040, tris=260, seed=1):
    """Sacoche de cuir pansue à rabat (volume sculpté) ; out : vers l'extérieur du corps. Rend
    (objet, fonction (x, y, z) de son repère vers la bête : x travers, y haut, z dehors)."""
    s = max(wide, high)
    f = At.vol((-s, s), (-s, s), (-s * 0.8, s * 0.8), max(s / 55, 0.0016))
    w, h, d = wide / 2, high / 2, deep / 2
    f.box((0, 0, 0), (w * 0.86, h * 0.80, d * 0.62), 0.012, 0.01)
    f.ell((0, -h * 0.25, d * 0.15), (w * 0.95, h * 0.80, d * 1.10), 0.02)
    f.box((0, h * 0.42, d * 0.55), (w * 0.98, h * 0.50, d * 0.42), 0.006, 0.004)                 # rabat
    f.stroke([(-w * 0.98, -h * 0.10, d * 1.02), (0, -h * 0.20, d * 1.30), (w * 0.98, -h * 0.10, d * 1.02)], 0.004, 0.004, 0.0, 0.2)
    f.push(lambda p, n: 0.0014 * L.fbm(p, 45, 3, seed))
    ob = f.object(name, mat, tris)
    z = L.unit(out)
    y = np.asarray(up, float)
    y = L.unit(y - z * (y @ z))
    R_ = np.stack([np.cross(y, z), y, z], 1)
    L.place(ob, np.asarray(centre, float), matrix=R_)
    return ob, lambda x, q, k: np.asarray(centre, float) + R_ @ np.array([x, q, k], float)


def trousse(b, feather=((92, 84, 74), (150, 140, 122)), bar=(48, 42, 38)):
    """Échantillons des flèches."""
    b.swatches['bois_fleche'] = T.Swatch(lambda t: M.timber(t, (84, 60, 38), (146, 112, 74), 3, axis=0), 0.30, 0.04, 1.2, wrap=True, lie='across')
    b.swatches['plume_fleche'] = T.Swatch(plume(*feather, bar=bar, bars=3), 0.10, 0.05, 1.2, unit=True)
    b.swatches['corde_fil'] = corde((70, 36, 26), (150, 84, 58), 6)


def fleche(bag, at, way, seen=0.40, r=0.0060, broken=False, seed=1, deep=0.06):
    """Flèche plantée en at ; way : du fer vers l'empennage ; seen : longueur qui dépasse."""
    rnd = random.Random(seed)
    d = L.unit(way)
    u = L.unit(np.cross(d, [0.3, 1, 0.2]))
    w = np.cross(d, u)
    at = np.asarray(at, float)
    end = at + d * seen
    bow = u * seen * 0.012
    L.tube(bag, 'bois_fleche', [at - d * deep, at + d * seen * 0.5 + bow, end], [r, r, r * 0.95], 7)
    if broken:                                                                                   # éclats de bois au bout
        for k in range(4):
            a = k * 1.7 + rnd.uniform(-0.4, 0.4)
            o = (u * math.cos(a) + w * math.sin(a)) * r * 0.55
            L.tube(bag, 'bois_fleche', [end - d * 0.02 + o, end + d * rnd.uniform(0.010, 0.035) + o * rnd.uniform(0.6, 2.2)], [r * 0.5, r * 0.08], 4)
        return end
    K.rope(bag, 'corde_fil', [end - d * 0.148, end - d * 0.138], r * 1.22, sides=7)
    K.rope(bag, 'corde_fil', [end - d * 0.030, end - d * 0.020], r * 1.22, sides=7)
    turn = rnd.uniform(0, 2)
    t = np.linspace(0, 1, 6)
    tall = np.interp(t, [0, 0.35, 0.8, 1], [0.05, 0.85, 1.0, 0.35]) * 0.026
    for k in range(3):
        a = turn + math.tau * k / 3
        s = u * math.cos(a) + w * math.sin(a)
        b_ = np.cross(d, s)
        c = end - d * 0.138 + d * 0.108 * t[:, None]
        base, top = c + s * r * 0.5, c + s * (r + tall)[:, None] + b_ * (0.004 * np.sin(t * 3))[:, None]
        bag.grid('plume_fleche', np.stack([base + b_ * 0.0011, top, base - b_ * 0.0011], 1), t, np.array([0, 0.5, 1.0, 1.0]), closed=True)
    return end


# --- Abeilles, miel, ruche -------------------------------------------------------------------

def rucher(b):
    """Échantillons : paille, rayons, miel, abeilles."""
    def straw(t):
        s = L.fbm(np.stack([t.S * 16, t.V * 330, t.V * 0], 1).astype(F), 1.0, 3, 4)
        fine = L.gnoise(np.stack([t.S * 40, t.V * 900, t.V * 0], 1).astype(F), 5)
        c = L.mix((112, 84, 44), (186, 150, 92), np.clip(0.5 + 0.9 * s + 0.3 * fine, 0, 1))
        k = np.abs((t.S / 0.040 + 0.4 * t.V / 0.1) % 1 - 0.5)
        tie = L.step(0.40, 0.44, k)
        c = L.mix(c, L.mix((66, 42, 24), (104, 70, 40), 0.5 + fine), tie)
        c = L.mix(c, c * 0.55, L.step(0.33, 0.40, k) * (1 - tie))
        return c, (0.0010 * s + 0.0016 * tie).astype(F)
    b.swatches['paille'] = T.Swatch(straw, 0.40, 0.11, 1.2, wrap=True, lie='across')

    def bee(u, v):
        c = np.full((len(u), 3), (30, 22, 16), F)
        c = L.mix(c, (176, 122, 44), L.step(0.26, 0.30, v) * L.step(0.52, 0.48, v) * (0.75 + 0.5 * L.gnoise(np.stack([u * 40, v * 60, u * 0], 1).astype(F), 3)))
        stripe = np.sin((v - 0.56) / 0.44 * math.tau * 2.5)
        return L.mix(c, (214, 144, 30), L.step(0.0, 0.25, stripe) * L.step(0.56, 0.60, v) * L.step(0.96, 0.90, v))
    b.swatches['abeille'] = T.Swatch(bee, 0.05, 0.04, 1.0, unit=True, shade=1.0)
    b.swatches['abeille_aile'] = T.Swatch(M.leaf_tile((112, 110, 104), (176, 176, 168), (84, 76, 64), 2), 0.03, 0.02, 1.0, unit=True, shade=1.0)

    def honey(u, v):
        n = L.fbm(np.stack([u * 2, v * 7, u * 0], 1).astype(F), 1.0, 3, 6)
        x = np.abs(u - 0.25 - np.round(u - 0.25)) * 2                                           # 0 sur le dessus, 1 contre le poil
        c = L.mix((118, 56, 7), (42, 16, 2), L.step(0.10, 0.90, x + 0.25 * n))
        c = L.mix(c, (206, 142, 62), L.step(0.13, 0.03, np.abs(x - 0.10 + 0.10 * n)) * L.step(0.05, 0.2, v) * 0.75)
        return L.mix(c, (152, 84, 14), L.step(0.80, 0.93, v) * L.step(0.9, 0.2, x) * 0.6)
    b.swatches['lueur_miel'] = T.Swatch(honey, 0.20, 0.06, 1.0, unit=True, shade=1.0)


def abeille(bag, at, normal, way, size=0.034, seed=1, fly=0.0):
    """Abeille ; fly : hauteur au-dessus de la surface (0 : posée)."""
    rnd = random.Random(seed)
    n = L.unit(normal)
    d = np.asarray(way, float)
    d = L.unit(d - n * (d @ n))
    s = np.cross(n, d)
    c = np.asarray(at, float) + n * (size * 0.16 + fly)
    x = np.array([0.50, 0.40, 0.30, 0.10, -0.02, -0.18, -0.38, -0.52])
    r = np.array([0.03, 0.12, 0.07, 0.17, 0.07, 0.165, 0.14, 0.02]) * size
    L.tube(bag, 'abeille', c + d * (x * size)[:, None] - n * (np.maximum(-x, 0) ** 2 * size * 0.35)[:, None], r, 6, flat=0.95, up=n, unit=True)
    for k in (1, -1):
        out = L.unit(s * k * rnd.uniform(0.8, 1.2) - d * 0.75 + n * rnd.uniform(0.35, 0.8))
        K.leaf(bag, 'abeille_aile', c + d * size * 0.10 + n * size * 0.13 + s * k * size * 0.05, out, L.unit(n - out * (n @ out)), size * 0.72, size * 0.30, 0.05, rnd, 0.0)


def rayon(name, slabs, step=0.0056, size=0.017, seed=1, tris=900):
    """Rayons de cire : lames bombées, alvéoles des deux côtés, certaines pleines de miel qui luit.
    slabs : [(centre, demi-largeur, demi-hauteur, épaisseur, sens de l'épaisseur)]. Rend (objet,
    recette) ; la matière est une « lueur »."""
    P = np.array([s[0] for s in slabs], float)
    m = max(max(s[1], s[2]) for s in slabs) + 0.02
    lo, hi = P.min(0) - m, P.max(0) + m
    f = At.vol((lo[0], hi[0]), (lo[1], hi[1]), (lo[2], hi[2]), step)
    rnd = np.random.default_rng(seed)
    axis = L.unit(slabs[0][4])
    e1 = L.unit(np.cross([0, 1.0, 0], axis))
    e2 = np.cross(axis, e1)
    for c, a, h, thick, n in slabs:
        n = L.unit(n)
        R_ = np.stack([L.unit(np.cross([0, 1.0, 0], n)), np.cross(n, L.unit(np.cross([0, 1.0, 0], n))), n], 1)
        for k in range(4):                                                                       # lobes
            o = R_ @ np.array([rnd.uniform(-0.45, 0.45) * a, -rnd.uniform(0.0, 0.50) * h, 0]) if k else np.zeros(3)
            q = 1.0 if k == 0 else rnd.uniform(0.45, 0.62)

            def slab(X, Y, Z, o=np.asarray(c, float) + o, R_=R_, a=a * q, h=h * q, w=thick / 2):
                x, y, z = X - o[0], Y - o[1], Z - o[2]
                u, v, t = (x * R_[0, i] + y * R_[1, i] + z * R_[2, i] for i in range(3))
                g = np.sqrt((u / a) ** 2 + (v / h) ** 2)
                flat = (g - 1) * min(a, h)
                return np.maximum(flat, np.abs(t) - w * np.sqrt(np.clip(1.15 - g * g * 0.55, 0.05, 1)))
            r = max(a, h) + 0.02
            f.shape(slab, np.asarray(c) + o - r, np.asarray(c) + o + r, 0.012)

    def paint(t):
        u, v = t.P @ e1.astype(F), t.P @ e2.astype(F)
        q = np.stack([u / F(size), v / F(size * 0.866)], 1)
        row = np.floor(q[:, 1])
        best, ident = np.full(len(u), 9, F), np.zeros(len(u), F)
        for dr in (0, 1):                                                                        # nid d'abeilles : centres en quinconce
            y = row + dr
            sh = np.mod(y, 2) * 0.5
            x = np.floor(q[:, 0] - sh + 0.5) + sh
            d = np.hypot((q[:, 0] - x), (q[:, 1] - y) * 0.866)
            near_ = d < best
            best = np.where(near_, d, best)
            ident = np.where(near_, np.mod(np.sin(x * 12.9898 + y * 78.233) * 43758.5453, 1.0), ident)
        zone = L.fbm(t.P, 9, 3, seed + 2)
        full = L.step(0.36, 0.44, ident * 0.5 + 0.45 * zone + 0.30)
        side = np.abs(t.N @ axis.astype(F))
        cell = L.step(0.44, 0.36, best) * L.step(0.35, 0.6, side)
        deep = L.mix((16, 8, 3), L.mix((92, 42, 4), (176, 98, 16), L.step(0.40, 0.05, best) * 0.8 + 0.3 * ident), full)
        lid = ident > 0.80
        deep = np.where(lid[:, None], L.mix((84, 56, 26), (118, 82, 42), ident), deep)
        wax = L.mix((60, 36, 13), (104, 70, 30), 0.5 + zone)
        c = L.mix(wax, deep, cell)
        return c, (-0.0016 * cell * (1 - 0.6 * full) * ~lid).astype(F)
    return f.object(name, 'lueur_rayon', tris, keep_largest=False), paint, f


def coulee(bag, mat, field, start, length, r, seed=1, lift=0.012, drop=1.5, steps=14):
    """Coulée épaisse qui descend la surface en suivant la pente, finit en goutte."""
    rnd = np.random.default_rng(seed)
    p = field.settle(np.asarray(start, float), lift)[0]
    pts, nor = [], []
    drift = rnd.uniform(-0.25, 0.25, 3)
    for k in range(steps):
        n = field.normal(p, 0.02)[0]
        pts.append(p)
        nor.append(n)
        g = np.array([0, -1.0, 0]) + drift * 0.6 + rnd.uniform(-0.25, 0.25, 3)
        g = g - n * (g @ n)
        q = p + L.unit(g) * length / steps
        s = field.settle(q, lift)[0]
        p = s if np.linalg.norm(s - q) < 0.05 and n[1] > -0.35 else p + np.array([0, -length / steps, 0])
    line = L.spline(np.array(pts), steps * 2)
    t = np.linspace(0, 1, len(line))
    end = min(2.2 * r * drop / max(length, 1e-3), 0.5)                                           # la goutte : une demi-boule au bout
    k = np.clip((t - (1 - end)) / end, 0, 1)
    w = r * np.interp(t, [0, 0.10, 0.40, 1 - end, 1], [0.7, 1.35, 0.85, 0.62, 0.62])
    w = np.where(k > 0, r * (0.62 + (drop - 0.62) * np.sin(np.clip(k * 1.55, 0, 1) * math.pi / 2)) * np.sqrt(np.clip(1 - np.clip((k - 0.62) / 0.38, 0, 1) ** 2, 0.01, 1)), w)
    ups = np.stack([np.interp(t, np.linspace(0, 1, steps), np.array(nor)[:, i]) for i in range(3)], 1)
    L.tube(bag, mat, line, w, 8, flat=1.0, up=ups, unit=True)
    return pts[-1]


def ruche(bag, base, up, r=0.21, high=0.34, coils=12, gap=(0.6, 2.2), seed=1, open_=0.55):
    """Ruche de paille en rouleaux empilés, éventrée entre les angles gap (rad) sur la hauteur
    open_ (part du bas). Rend le repère (u, v, w)."""
    rnd = random.Random(seed)
    w = L.unit(up)
    u = L.unit(np.cross([0, 0, 1.0], w)) if abs(w[2]) < 0.9 else np.array([1.0, 0, 0])
    v = np.cross(w, u)
    base = np.asarray(base, float)
    q = np.linspace(0, 1, 80)
    prof = np.stack([r * np.where(q < 0.30, 0.94 + 0.06 * q / 0.30, np.sqrt(np.clip(1 - ((q - 0.30) / 0.70) ** 2, 0, 1))), q * high], 1)
    way = L.arc_length(prof)
    coils = max(coils, int(way[-1] / (high / coils) / 1.0))
    size = way[-1] / coils
    for k in range(coils):
        g = (k + 0.5) * size
        rad, t = np.interp(g, way, prof[:, 0]), np.interp(g, way, prof[:, 1]) / high
        rad = max(rad, size * 0.55)
        n = 26 if rad > r * 0.5 else 14
        torn = t < open_ + rnd.uniform(-0.10, 0.10)
        a0, a1 = (gap[1] + rnd.uniform(-0.25, 0.25), gap[0] + math.tau + rnd.uniform(-0.25, 0.25)) if torn else (0, math.tau)
        a = np.linspace(a0, a1, n)
        c = base + w * (t * high)
        pts = c + rad * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * v) + w * (rnd.uniform(-1, 1) * 0.004)
        if torn:                                                                                 # bouts qui s'effilochent
            pts[0] += (pts[0] - c) * rnd.uniform(0.05, 0.25) - w * rnd.uniform(0, 0.03)
            pts[-1] += (pts[-1] - c) * rnd.uniform(0.05, 0.25) - w * rnd.uniform(0, 0.03)
            L.tube(bag, 'paille', pts, np.concatenate([[size * 0.30, size * 0.52], np.full(n - 4, size * 0.60), [size * 0.52, size * 0.30]]), 6, ref=0.0175)
        else:
            K.closed_tube(bag, 'paille', pts[:-1], size * 0.60, 6, ref=0.0175)
    return u, v, w


# --- Pierres levées ----------------------------------------------------------------------------

def menhir(f, foot, up, face, high, wide, thick, seed=1, sink=0.06):
    """Pierre levée brute, plus étroite en haut, un pan cassé. face : côté gravé. Rend une fonction
    (travers, hauteur) -> point de la face gravée."""
    u = L.unit(up)
    n = np.asarray(face, float)
    n = L.unit(n - u * (n @ u))
    s = np.cross(u, n)
    foot = np.asarray(foot, float)
    rnd = random.Random(seed)
    tilt, taper, chip = rnd.uniform(-0.35, 0.35), rnd.uniform(0.18, 0.40), rnd.uniform(0.25, 0.6) * rnd.choice((1, -1))

    def fn(X, Y, Z):
        x, y, z = X - foot[0], Y - foot[1], Z - foot[2]
        a, b_, c = (x * k[0] + y * k[1] + z * k[2] for k in (s, u, n))
        p = np.stack([a.ravel(), b_.ravel(), c.ravel()], 1).astype(F)
        rough = L.fbm(p, 9, 3, seed).reshape(a.shape) * 0.016 + L.fbm(p, 30, 2, seed + 5).reshape(a.shape) * 0.005
        t = np.clip(b_ / high, 0, 1)
        w = wide / 2 * (1 - taper * t ** 1.5) * (1 + 0.10 * np.sin(t * 5 + seed))
        d = np.maximum(np.maximum(np.abs(a) - w, np.abs(c) - thick / 2 * (1 - 0.35 * t)), np.maximum(-sink - b_, b_ - high * (1 + tilt * a / wide * 0.5)))
        d = np.maximum(d, (a * chip * 1.6 + b_ - high * 0.93) * 0.8)                              # pan cassé
        return d + rough
    r = np.array([1, 1, 1]) * (wide * 0.75)
    ends = np.array([foot - u * sink, foot + u * high * 1.05])
    f.shape(fn, ends.min(0) - r, ends.max(0) + r, 0.008)
    return lambda x, h: foot + s * x + u * h + n * (thick / 2 * (1 - 0.35 * min(max(h / high, 0), 1)))


# --- Plaques et coques --------------------------------------------------------------------------

def tendre(fields, centre, normal, up, wide, high, n=7, m=7, lift=0.006, smooth=4, reach=0.6):
    """Grille (n, m) de points posés sur la surface, vue le long de normal : lignes de bas en haut,
    colonnes en travers. wide(t), high : largeur (t de 0 à 1 en hauteur) et hauteur. Rend (P, N)."""
    nn = L.unit(normal)
    v = np.asarray(up, float)
    v = L.unit(v - nn * (v @ nn))
    u = np.cross(v, nn)
    wide = wide if callable(wide) else (lambda t, w=wide: w)
    P = np.zeros((n, m, 3))
    for i in range(n):
        t = i / (n - 1)
        for j in range(m):
            a = (j / (m - 1) - 0.5) * wide(t)
            o = np.asarray(centre, float) + v * (t - 0.5) * high + u * a + nn * reach * 0.5
            q = o - nn * np.arange(0, reach, 0.002)[:, None]
            d = np.min([f.value(q) for f in fields], axis=0)
            i0 = np.nonzero(d < 0)[0]
            P[i, j] = q[i0[0]] if len(i0) else o - nn * reach * 0.5
    for _ in range(smooth):                                                                       # la plaque ne suit pas chaque poil
        h = (P - np.asarray(centre)) @ nn
        g = np.pad(h, 1, mode='edge')
        s = np.maximum((g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:]) / 4, h)
        P = P + (s - h)[..., None] * nn
    N = L.unit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)))
    if (N.reshape(-1, 3) @ nn).mean() < 0:
        N = -N
    return P + N * lift, N


def coque(bag, mat, P, N, thick=0.008, bulge=0.0, jag=0.0, seed=1):
    """Plaque épaisse à partir d'une grille de points et de normales ; bulge : bombé au milieu.
    S : le long des lignes (m), V : en travers (m). Rend la face du dehors."""
    n, m = P.shape[:2]
    rnd = np.random.default_rng(seed)
    a, b = np.linspace(-1, 1, n)[:, None], np.linspace(-1, 1, m)[None]
    out = P + N * (thick + bulge * (1 - a * a) * (1 - b * b))[..., None]
    if jag:
        e = np.zeros((n, m))
        e[0], e[-1], e[:, 0], e[:, -1] = 1, 1, 1, 1
        w = rnd.uniform(-jag, jag, (n, m, 1)) * e[..., None]
        shift = np.gradient(P, axis=0) + np.gradient(P, axis=1)
        out, P = out + L.unit(shift) * w, P + L.unit(shift) * w
    ring = np.concatenate([out, P[:, ::-1]], 1)
    S = np.append(0, np.cumsum(np.linalg.norm(np.diff(P[:, m // 2], axis=0), axis=1)))
    w = np.append(0, np.cumsum(np.linalg.norm(np.diff(P[n // 2], axis=0), axis=1)))
    V = np.concatenate([w, [w[-1] + thick], w[-1] + thick + (w[-1] - w[::-1])[1:], [2 * w[-1] + 2 * thick]])
    bag.grid(mat, ring, S, V, closed=True, caps=True)
    return out


def rivets(bag, mat, out, N, r=0.007, every=1, inset=0.16, high=0.55, sides=7):
    """Rivets le long du bord d'une coque (out : sa face du dehors)."""
    n, m = out.shape[:2]
    c = out[n // 2, m // 2]
    edge = [(0, j) for j in range(0, m, every)] + [(n - 1, j) for j in range(0, m, every)] + [(i, 0) for i in range(every, n - 1, every)] + [(i, m - 1) for i in range(every, n - 1, every)]
    for i, j in edge:
        i1 = min(max(i, 1), n - 2)
        j1 = min(max(j, 1), m - 2)
        q = out[i, j] * (1 - inset) + (out[i1, j1] if (i1, j1) != (i, j) else c) * inset
        K.dome(bag, mat, q, N[i, j], r, high, sides)


# --- Armes et trésors ---------------------------------------------------------------------------

def epee(bag, at, way, flat, seen=0.46, wide=0.046, buried=0.05, blade='metal_lame', gold='metal_or', grip='cuir_poignee'):
    """Épée plantée : at, où elle entre ; way, de la pointe vers le pommeau ; flat, le plat de la lame ;
    seen, lame visible. Rend (milieu de la garde, pommeau)."""
    d = L.unit(way)
    n = np.asarray(flat, float)
    n = L.unit(n - d * (n @ d))
    s = np.cross(d, n)
    at = np.asarray(at, float)
    t = np.linspace(-buried, seen, 7)
    rows = []
    for q in t:
        w = wide / 2 * (0.80 + 0.20 * (q + buried) / (seen + buried))
        rows.append([at + d * q + s * x * w + n * z * 0.0052 for x, z in ((-1, 0), (-0.45, 0.8), (-0.25, 0.35), (0.25, 0.35), (0.45, 0.8), (1, 0), (0.45, -0.8), (0.25, -0.35), (-0.25, -0.35), (-0.45, -0.8))])
    bag.grid(blade, np.array(rows), t + buried, np.array([0, .28, .38, .62, .72, 1, .72, .62, .38, .28, 0]) * wide, closed=True)
    g = at + d * seen
    L.tube(bag, gold, [g - s * 0.082 + d * 0.014, g - s * 0.045 + d * 0.002, g, g + s * 0.045 + d * 0.002, g + s * 0.082 + d * 0.014], [0.0095, 0.0085, 0.0125, 0.0085, 0.0095], 7)
    L.tube(bag, grip, [g + d * 0.004, g + d * 0.055, g + d * 0.108], [0.0125, 0.0145, 0.0115], 8)
    e = g + d * 0.122
    for x, r in ((0, 0.019), (-0.016, 0.0125), (0.016, 0.0125)):                                   # pommeau à lobes
        K.ball(bag, gold, e + s * x, r, d, 5, 8, 0.85)
    return g, e


def casque(name, mat, tris=760, seed=4, step=0.0030):
    """Casque à nasal cabossé (volume), ouverture vers -y, devant -z, centre au milieu du bandeau."""
    f = At.vol((-.16, .16), (-.12, .19), (-.18, .17), step)
    f.ell((0, 0, 0), (.106, .150, .122), .01)
    f.box((0, -.10, 0), (.20, .10, .20), .002, .002, None, 'cut')
    ring = [(math.cos(a) * .108, .012, math.sin(a) * .124) for a in np.linspace(0, math.tau, 25)]
    f.path(ring, .0115, .003, 60, flat=((0, 1, 0), 1.0))                                            # bandeau
    f.path([(0, .010, -.124), (0, .085, -.106), (0, .148, -.020), (0, .140, .055), (0, .080, .102), (0, .010, .124)], .0085, .004, 50)       # arête
    f.path([(-.107, .010, 0), (-.090, .080, 0), (0, .149, 0), (.090, .080, 0), (.107, .010, 0)], .0070, .004, 50)
    f.path([(0, .020, -.128), (0, -.040, -.137), (0, -.092, -.136)], [.0125, .0150, .0170], .004, 24, flat=((0, 0, 1), .45))              # nasal
    f.ell((0, -.030, 0), (.094, .165, .108), .003, None, 'cut')                                       # creux
    f.ell((.085, .085, -.055), (.045, .030, .040), .020, None, 'cut')                                 # bosse
    f.push(lambda p, n: 0.0014 * L.fbm(p, 26, 3, seed))
    return f.object(name, mat, tris)


def poser(ob, at, up, front, scale=1.0):
    """Pose un objet sculpté debout : up, son +y ; front, son -z."""
    y = L.unit(up)
    z = -np.asarray(front, float)
    z = L.unit(z - y * (z @ y))
    return L.place(ob, np.asarray(at, float), matrix=np.stack([np.cross(y, z), y, z], 1), scale=scale)


def pieces(bag, mat, field, spots, r=0.017, seed=1):
    """Pièces de monnaie collées à une surface, chacune un peu de travers."""
    rnd = np.random.default_rng(seed)
    for q in spots:
        c = field.settle(np.asarray(q, float), 0.002)[0]
        n = L.unit(field.normal(c, 0.01)[0] + rnd.normal(0, .28, 3))
        u = L.unit(np.cross(n, [0.3, 0.2, 0.9]))
        w = np.cross(n, u)
        s = r * rnd.uniform(0.85, 1.12)
        a = np.arange(10) / 10 * math.tau
        ring = lambda q_, h: c + n * h + s * q_ * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w)
        bag.grid(mat, np.array([ring(.04, .0052), ring(.72, .0050), ring(.80, .0062), ring(1.0, .0058), ring(1.0, .0), ring(.6, -.001)]), np.array([0, .60, .72, .90, 1, 1]), np.linspace(0, 1, 11), closed=True)


def monnaie(low=(92, 66, 22), high=(190, 148, 62), seed=2):
    """Tuile d'une pièce : tête à peine lisible, grènetis au bord (S du centre au bord, V le tour)."""
    low, high = np.asarray(low, F), np.asarray(high, F)

    def tile(u, v):
        a = u * math.tau
        x, y = v * np.cos(a), v * np.sin(a)
        q = np.stack([x * 5, y * 5, x * 0], 1).astype(F)
        head = L.step(.06, .0, np.hypot(x * 1.25, y - .10) - .30) + L.step(.05, .0, np.hypot(x * .9, y + .46) - .26)
        c = L.mix(low, high, np.clip(.42 + .35 * L.fbm(q, 1.2, 3, seed) + .30 * head + .25 * L.step(.72, .80, v), 0, 1))
        c = c * (1 - .35 * (np.sin(a * 26) > .1) * L.step(.76, .82, v) * L.step(.97, .92, v))[:, None]
        return c * (1 - .40 * np.exp(-((v - .70) / .05) ** 2))[:, None]
    return tile
