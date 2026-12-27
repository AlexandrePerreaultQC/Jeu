"""PNJ 14, bandit : trois propositions d'Opus.
14.1 L'embusqué ; 14.2 Le pilleur de tombes ; 14.3 L'échappé du gibet."""
import math

import numpy as np

from atelier import *
import armures as R
import attirail as X
import base as B
import coiffes as Q
import habits as H
import membres as C
import poils as W
import teintes as E
import visage as V

IRON = dict(dark=(26, 26, 30), light=(108, 108, 114))


def acier(rust=0.3, polish=0.9, seed=5, **more):
    base = dict(IRON)
    base.update(more)
    return lambda t: E.acier(t, rust=rust, polish=polish, seed=seed, **base)


def ROUGE(t):
    """Le rouge des bandits, porté par les trois : ceinture, foulard ou brassard, passé et sali."""
    return E.drap(t, (50, 11, 12), (116, 30, 26), 5, dirt=0.55, worn=0.6, dirt_color=(44, 26, 22))


# --- Haches ---------------------------------------------------------------------------

def fer_hache(bag, mat, outline, thick=(0.036, 0.034, 0.016, 0.010, 0.0012), bulge=0.018, cols=11, nicks=(), way=-1.0):
    """Fer de hache debout, tranchant vers -z (way : +1, l'autre côté). outline : (écart, bas, haut) du
    talon au tranchant ; thick : épaisseurs réparties ; bulge : arrondi du tranchant ; nicks : brèches
    (colonne, profondeur). La peinture lit dans t.G 1 + la distance au tranchant."""
    O = np.asarray(outline, float)
    n = len(O)
    u = np.linspace(0, 1, n)
    half = np.interp(u, np.linspace(0, 1, len(thick)), thick) / 2
    w = np.linspace(0, 1, cols)
    bow = bulge * (1 - (2 * w - 1) ** 2)
    bite = np.zeros(cols)
    for k, d in nicks:
        bite[k] = d
    edge = O[-1][0] + bow - bite
    rows, grads = [], []
    for k in range(n):
        x, lo, hi = O[k]
        z = x + (bow * u[k] ** 3 - bite * (u[k] > 0.99))
        flat = np.where((w < 0.01) | (w > 0.99), 0.45, 1.0) * half[k]
        y = lo + (hi - lo) * w
        rows.append(np.concatenate([np.stack([flat, y, way * z], 1), np.stack([-flat, y, way * z], 1)[::-1]]))
        d = 1 + np.maximum(edge - z, 0)
        grads.append(np.concatenate([d, d[::-1]]))
    P = np.array(rows)
    around = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[n // 2], axis=0), axis=1))])
    bag.grid(mat, P, O[:, 0] - O[0, 0], np.append(around, around[-1] + 0.02), closed=True, caps=True, grads=np.array(grads).ravel())


def hache(dark=(26, 26, 30), light=(104, 104, 110), rust=0.45, bevel=0.026, seed=3, edge=(178, 180, 184), **more):
    """Peinture de fer_hache : fer noir martelé, biseau affûté à la pierre, bord vif."""
    def paint(t):
        c, h = E.acier(t, dark, light, rust=rust, seed=seed, polish=0.85, rim=False, **more)
        d = t.G - 1
        n = L.pmap(lambda p: L.fbm(p, 30, 3, seed + 2), t.P)
        rub = L.pmap(lambda p: L.gnoise(p, seed + 4), np.stack([t.P[:, 1] * 620, t.P[:, 2] * 26, t.P[:, 0] * 20], 1).astype(F))
        on = L.step(0.0014, -0.0014, d - bevel - 0.0055 * n)
        bright = L.mix((84, 86, 92), edge, np.clip(0.40 + 0.42 * (1 - d / bevel) + 0.20 * rub + 0.25 * n, 0, 1))
        line = np.exp(-(((d - bevel - 0.0055 * n - 0.0016) / 0.0014) ** 2))
        c = L.mix(L.mix(c, bright, on), (16, 15, 17), line * 0.7)
        stain = L.step(0.18, 0.42, L.pmap(lambda p: L.fbm(p, 17, 3, seed + 8), t.P)) * on
        return L.mix(c, (108, 66, 44), stain * rust * 0.75), h - 0.0009 * on
    return paint


def branche(bag, mat, base, way, long, r, seed=1, forks=2, sides=5, bend=0.12):
    """Rameau mort, tordu, avec quelques fourches."""
    rnd = random.Random(seed)
    w = L.unit(np.asarray(way, float))
    side = L.unit(np.cross(w, [0.3, 0.2, 0.9]))
    other = np.cross(w, side)
    b = np.asarray(base, float)
    P = [b + w * long * k / 4 + (side * rnd.uniform(-1, 1) + other * rnd.uniform(-1, 1)) * bend * long * (k > 0) for k in range(5)]
    L.tube(bag, mat, P, [r, r * 0.86, r * 0.70, r * 0.48, r * 0.16], sides, n=8)
    for k in range(forks):
        i = 1 + k % 3
        out = L.unit(w * 0.7 + side * rnd.choice((-1, 1)) * 0.8 + other * rnd.uniform(-0.6, 0.6))
        m = long * rnd.uniform(0.22, 0.40)
        L.tube(bag, mat, [P[i], P[i] + out * m * 0.55 + w * m * 0.10, P[i] + out * m + w * m * 0.30], [r * 0.55, r * 0.42, r * 0.10], 4, n=4)


def baies(bag, at, way, count=6, r=0.0085, seed=1, mat='baie', stem='tige'):
    """Grappe de sorbier : baies rouges au bout de tiges."""
    rnd = random.Random(seed)
    a, w = np.asarray(at, float), L.unit(np.asarray(way, float))
    side = L.unit(np.cross(w, [0.2, 0.1, 0.95]))
    other = np.cross(w, side)
    for k in range(count):
        b = k * 2.4
        q = a + w * (0.012 + 0.0045 * k) + (side * math.cos(b) + other * math.sin(b)) * r * (0.75 + 0.09 * k)
        K.ball(bag, mat, q, r * rnd.uniform(0.85, 1.1), rows=4, sides=6)
    L.tube(bag, stem, [a - w * 0.004, a + w * 0.020], [0.0022, 0.0016], 4)


# --- 14.1 : l'embusqué ------------------------------------------------------------------------

def capuche(name, mat, tris, top=1.795, half=0.124, back=0.160, tip=((0, 1.735, 0.120), (0, 1.742, 0.195), (0, 1.700, 0.262)), tip_r=(0.070, 0.042, 0.012), rim=((1.36, -0.120), (1.47, -0.116), (1.56, -0.104), (1.65, -0.122), (1.72, -0.158), (1.82, -0.176)), amp=0.008, wall=0.012, seed=1, low=1.405):
    """Grande capuche creuse : le visage reste au fond, dans l'ombre. rim : avancée du bord (hauteur, z)."""
    f = L.Field(L.ticks(-0.250, 0.250, 0.0040 * STEP), L.ticks(1.340, 1.880, 0.0040 * STEP), L.ticks(-0.235, 0.300, 0.0040 * STEP))
    yc = 1.612
    f.ell((0, yc, 0.018), (half, top - yc, back - 0.018), 0.01)
    f.ell((0, yc + 0.010, -0.080), (half * 0.86, (top - yc) * 0.94, 0.130), 0.05)
    f.path(tip, tip_r, 0.06, 16)
    f.path([(0, 1.520, 0.020), (0, 1.440, 0.022), (0, 1.350, 0.022)], [0.108, 0.138, 0.190], 0.05, 12)
    way = lambda q: np.stack([q[:, 0] * 0.5, -0.45 - 0.7 * L.step(1.62, 1.50, q[:, 1]), 0.75 * L.step(1.48, 1.60, q[:, 1])], 1)
    f.push(lambda q, n: amp * (H.plis(q, way(q), 11, 0.20, seed) - 0.4) + 0.0016 * L.fbm(q, 30, 2, seed + 3), None, None, 0.03)
    f.ell((0, yc - 0.004, 0.010), (half - wall, top - yc - wall - 0.004, back - 0.018 - wall), 0.006, op='cut')
    f.ell((0, yc - 0.004, -0.100), (half * 0.86 - wall, (top - yc) * 0.94 - wall - 0.012, 0.160), 0.02, op='cut')
    f.path([(0, 1.540, 0.012), (0, 1.440, 0.014), (0, 1.340, 0.014)], [0.092, 0.100, 0.120], 0.03, 12, op='cut')
    y_, z_ = np.array(rim).T
    f.shape(lambda A, B_, C_: C_ - np.interp(B_, y_, z_), (-0.26, 1.33, -0.24), (0.26, 1.89, 0.10), 0.006, op='cut')
    f.shape(lambda A, B_, C_: B_ - low - 0.10 * np.maximum(np.abs(A) - 0.10, 0) - 0.020 * np.abs(((np.arctan2(A, -C_) * 11 / math.tau) % 1) - 0.5) * 2, (-0.26, 1.33, -0.24), (0.26, 1.50, 0.31), 0.004, op='cut')
    return f.object(name, mat, tris, lambda q: np.where((q[:, 2] < -0.06) & (q[:, 1] > 1.45), 0.45, 1.0)), f


def feuille(bag, mat, base, way, normal, long, wide, rnd, both=False, curl=0.20, fold=0.16):
    """Feuille morte : trois tronçons autour de la nervure, bords relevés, pointe qui se recourbe."""
    b, d = np.asarray(base, float), L.unit(np.asarray(way, float))
    n = np.asarray(normal, float)
    n = L.unit(n - d * (n @ d))
    s = np.cross(d, n)
    t = np.array([0.0, 0.30, 0.66, 1.0])
    half = np.array([0.10, 0.96, 0.74, 0.03]) * wide / 2
    sway = rnd.uniform(-0.10, 0.10) * long
    mid = b + d * (t * long)[:, None] + s * (sway * t ** 2)[:, None] - n * (curl * long * t ** 2)[:, None]
    up = n * (fold * wide) * np.array([0.3, 1.0, 0.9, 0.0])[:, None]
    P = np.stack([mid - s * half[:, None] * rnd.uniform(0.85, 1.1) + up, mid, mid + s * half[:, None] * rnd.uniform(0.85, 1.1) + up], 1)
    S, V = np.repeat(t[:, None], 3, 1), np.array([0.0, 0.5, 1.0])
    if np.cross(P[1, 1] - P[0, 1], P[1, 2] - P[1, 1]) @ n < 0:
        P, V = P[:, ::-1], V[::-1]
    bag.nappe(mat, P, S, V)
    if both:
        bag.nappe(mat, P[:, ::-1] - n * 0.0008, S, V[::-1])


def feuilles(bag, mats, field, spots, way, size=0.078, seed=1, lift=0.004, tilt=0.16, wide=0.56, both=False, spin=0.55):
    """Feuilles mortes couchées sur un volume, la pointe dans le sens way(point)."""
    rnd = random.Random(seed)
    P = np.asarray(field.settle(np.asarray(spots, float), 0.0), float)
    N_ = field.normal(P, 0.02).astype(float)
    for q, n in zip(P, N_):
        n = L.unit(n)
        d = np.asarray(way(q), float)
        d = L.unit(d - n * (d @ n))
        d = L.unit(d + np.cross(n, d) * rnd.uniform(-spin, spin) + n * tilt * rnd.uniform(0.2, 1.6))
        long = size * rnd.uniform(0.72, 1.25)
        feuille(bag, rnd.choice(mats), q + n * lift, d, n, long, long * wide * rnd.uniform(0.85, 1.15), rnd, both, rnd.uniform(0.0, 0.32), rnd.uniform(0.06, 0.24))


FEUILLES = ('feuille_rousse', 'feuille_brune', 'feuille_brune', 'feuille_ocre', 'feuille_verte')


def feuillage(p):
    """Les échantillons de feuilles, de fougère et de baies."""
    tile = lambda low, high, vein, seed: T.Swatch(M.leaf_tile(low, high, vein, seed), 0.085, 0.045, 1.5, unit=True)
    p.tile(feuille_rousse=tile((58, 24, 12), (134, 66, 28), (168, 104, 54), 3), feuille_brune=tile((38, 26, 17), (92, 66, 40), (128, 98, 62), 5), feuille_ocre=tile((82, 56, 20), (156, 114, 48), (182, 146, 84), 7),
           feuille_verte=tile((26, 32, 16), (70, 78, 38), (108, 112, 66), 9), fougere=T.Swatch(M.leaf_tile((26, 38, 16), (76, 90, 38), (112, 122, 66), 4), 0.060, 0.022, 1.5, unit=True),
           nervure=T.Swatch(M.flat_tile((44, 36, 22), (84, 72, 42), 3), 0.10, 0.02, 0.8, unit=True))
    p.paint(baie=lambda t: (L.mix((74, 6, 6), (176, 26, 20), np.clip(0.45 + 0.6 * t.N[:, 1], 0, 1)), np.zeros(len(t), F)), tige=E.uni((54, 42, 26)), ecorce=lambda t: M.bark(t, (46, 36, 27), (106, 88, 66), (24, 19, 15), 3, 70.0, 7.0, 0.6, lichen=(118, 126, 88)))


def litiere(t, seed=3, size=34.0):
    """Tapis de feuilles peint sous les vraies : ce qu'on voit entre elles, dans l'ombre."""
    q = t.P + 0.010 * np.stack([L.pmap(lambda p: L.fbm(p, 22, 2, seed + k), t.P) for k in range(3)], 1)
    c = np.zeros((len(t), 3), F) + np.array([22, 18, 13], F)
    h = np.zeros(len(t), F)
    tones = np.array([[96, 48, 24], [70, 50, 32], [58, 42, 28], [112, 82, 38], [52, 58, 30], [84, 60, 38]], F)
    for k, grow in enumerate((0.8, 1.0)):   # deux couches décalées
        f1, f2, key = L.pmap(lambda p: L.cells(p, np.array([1.25, 0.72, 1.25], F) * size * grow, seed + 7 * k), q)
        on = L.step(0.02, 0.09, f2 - f1) * ((key * 7.3) % 1 > 0.25 * k)
        tone = tones[(key * 997).astype(int) % len(tones)] * (0.32 + 0.24 * ((key * 31.7) % 1))[:, None]
        vein = np.exp(-(((f1 * 9) % 1 - 0.5) / 0.10) ** 2) * 0.16
        c = L.mix(c, tone * (1.05 - 0.55 * f1 + vein)[:, None], on)
        h = h * (1 - on) + on * (0.0012 + 0.0016 * (1 - f1))
    return c, h


def bandelettes(low, high, step=0.034, seed=3, center=(0.0, 0.0), dirt=(54, 42, 32), mud=None, lean=1.0):
    """Bandes de toile enroulées en spirale autour d'un membre, chaque tour couvrant le précédent."""
    def paint(t):
        a = np.arctan2(t.P[:, 0] - center[0], -(t.P[:, 2] - center[1])) / math.tau
        n = L.pmap(lambda p: L.fbm(p, 14, 3, seed), t.P)
        k = t.P[:, 1] / step + lean * a + 0.22 * n
        f = k % 1
        c, h = E.drap(t, low, high, seed, weave=0.0021, dirt=0.45, worn=0.5, mud=mud, dirt_color=dirt)
        tone = L.gnoise(np.stack([np.floor(k) * 3.7, a * 0 + 0.5, a * 0], 1).astype(F), seed + 4)
        c = c * (1 + 0.16 * tone)[:, None]
        c = c * (1 - 0.62 * L.step(0.14, 0.0, f) - 0.10 * L.step(0.55, 1.0, f))[:, None]
        fray = L.pmap(lambda p: L.gnoise(p, seed + 6), t.P * 420) * t.fine(0.003)
        return L.mix(c, np.asarray(high, F) * 1.12, L.step(0.90, 0.97, f + 0.05 * fray) * 0.45), h + 0.0022 * f
    return paint


def un():
    fresh()
    regime(0.75)
    p = Perso('corps')
    rnd = random.Random(14)
    body = C.tronc(carrure=0.99, poitrine=0.95, taille=0.94, voute=0.30)
    _, robe = H.couche(B.jupe(body.copy(), 0.95, 0.500, (0.188, 0.150), (0.258, 0.230), 9, 0.016, 4, slit=0.0, jag=0.050), None, 0.012, 'x', 'x', 1, B.froisse((0.15, -1, 0.1), 0.006, 7, 3), mesh=False)
    B.haut_bas(p, robe, 'cotte', 'laine_cotte', (900, 2000))
    # Pourpoint de cuir sans manches, lacé devant
    vest = lambda q: np.minimum(np.minimum(q[:, 1] - 0.945, 0.225 - np.abs(q[:, 0])), np.where(q[:, 2] < 0, np.abs(q[:, 0]) - 0.010 - 0.16 * np.clip(q[:, 1] - 1.16, 0, 1), 1.0)) / 0.0045
    hide, vf = H.couche(robe, lambda q: vest(q).astype(F), 0.0065, 'pourpoint', 'cuir_pourpoint', 1200, lambda q, n: 0.0022 * L.fbm(q, 13, 3, 4), lo=(-0.30, 0.92, -0.30), hi=(0.30, 1.50, 0.30), cadre=True)
    p.put('torse', hide)
    top = H.union(robe, vf)
    bag = L.Kitbag()
    for k in range(5):
        y = 1.150 - 0.036 * k
        for s in (-1, 1):
            a, b_ = top.front(s * 0.024, y), top.front(-s * 0.024, y - 0.032)
            L.tube(bag, 'corde', [a, (a + b_) / 2 + (0, 0, -0.005), b_], 0.0026, 4)
    # Mantelet et cape courte, couverts de feuilles
    shade = lambda q: (np.minimum(q[:, 1] - 1.190 - 0.06 * np.clip(q[:, 2] * -4, 0, 1) - 0.020 * np.sin(9 * np.arctan2(q[:, 0], -q[:, 2])), 0.245 - np.abs(q[:, 0])) / 0.006).astype(F)
    cloth, mf = H.couche(top, shade, 0.012, 'mantelet', 'laine_mante', 900, lambda q, n: 0.006 * (H.plis(q, np.stack([q[:, 0], q[:, 0] * 0 - 0.10, q[:, 2]], 1), 9, 0.2, 4) - 0.35), lo=(-0.34, 1.12, -0.32), hi=(0.34, 1.56, 0.32), cadre=True)
    p.put('torse', cloth)
    G, N = H.cape(bag, 'laine_mante', 1.430, 0.640, 1.46, None, 0.250, 0.085, (0.158, 0.265), 9, 21, 6, 0.022, 0.007, 0.090, 5, (0.0, 0.030), 0.0, 0.0)
    leaf = L.Kitbag()
    mantle = H.union(top, mf)
    for i in range(8, 0, -1):
        for j in range(G.shape[1] - 1):
            for turn_ in range(2):
                u, v_ = rnd.random(), rnd.random()
                j1 = min(j + 1, G.shape[1] - 1)
                q = (G[i, j] * (1 - u) + G[i, j1] * u) * (1 - v_) + (G[i - 1, j] * (1 - u) + G[i - 1, j1] * u) * v_
                m = L.unit(N[i, j] * (1 - u) + N[i, j1] * u)
                low = L.unit(G[i, j] - G[i - 1, j])
                w = L.unit(low + m * rnd.uniform(0.02, 0.26) + np.cross(m, low) * rnd.uniform(-0.6, 0.6))
                long = 0.086 * rnd.uniform(0.72, 1.25)
                feuille(leaf, rnd.choice(FEUILLES), q + m * 0.006, w, m, long, long * 0.56, rnd, i == 8 or j in (0, G.shape[1] - 2), rnd.uniform(0.0, 0.3), rnd.uniform(0.06, 0.24))
    spots = []
    for r, count in ((0.262, 40), (0.232, 38), (0.200, 34), (0.168, 28), (0.136, 20)):
        for j in range(count):
            a = (j + 0.5 * (int(r * 1000) % 2) + rnd.uniform(-0.3, 0.3)) / count * math.tau
            q = mantle.top(r * 1.05 * math.sin(a), 0.012 - r * 0.78 * math.cos(a))
            if q is not None and q[1] > 1.16:
                spots.append(q)
    for y, count in ((1.330, 13), (1.290, 13), (1.250, 11)):   # la poitrine
        for j in range(count):
            q = mantle.front((j - (count - 1) / 2 + rnd.uniform(-0.3, 0.3)) / count * 0.40, y + rnd.uniform(-0.012, 0.012))
            if q is not None:
                spots.append(q)
    away = lambda q: np.array([q[0], -0.10 - 0.90 * np.clip((1.42 - q[1]) * 7, 0, 1), q[2] - 0.012])
    feuilles(leaf, FEUILLES, mantle, spots, away, 0.082, 6)
    for x, y, z, w, long, seed in ((0.150, 1.432, 0.060, (0.75, 0.55, 0.50), 0.200, 3), (-0.120, 1.440, 0.090, (-0.45, 0.62, 0.70), 0.185, 5), (0.205, 1.400, -0.020, (0.95, 0.30, -0.25), 0.165, 7)):
        q = mantle.top(x, z)
        K.fern(leaf, 'fougere', 'nervure', q if q is not None else (x, y, z), w, long, 0.050, 7, 0.42, seed)
    twig = L.Kitbag()
    for x, z, w, long, seed in ((0.165, 0.040, (0.55, 0.85, 0.35), 0.170, 2), (-0.170, 0.030, (-0.75, 0.60, 0.30), 0.150, 4), (-0.060, 0.120, (-0.25, 0.70, 0.75), 0.140, 9)):
        q = mantle.top(x, z)
        branche(twig, 'ecorce', q - np.array(L.unit(w)) * 0.012, w, long, 0.0075, seed)
    q = mantle.top(-0.135, -0.060)
    baies(bag, q + (0, 0.004, -0.004), (-0.45, 0.10, -1.0), 7, 0.0092, 3)
    baies(bag, mantle.top(0.190, 0.020) + (0, 0.010, 0), (0.7, 0.5, -0.6), 5, 0.0085, 5)
    # Bandoulière à collets, couteau de chasse
    info = K.strap(bag, 'cuir_sangle', mantle, H.baudrier(top, (-0.120, 1.38), (0.160, 1.000)), 0.034, 0.006, lift=0.002, n=44, closed=True, smooth=4)
    p.bag('torse', bag, 50)
    p.bag('torse', twig, 60)
    p.bag('torse', leaf, 40, False)
    # Ceinture : pot de braises, corde, couteau
    low = L.Kitbag()
    belt = B.ceinture(p, robe, 0.940, 0.046, boucle=(0.054, 0.052), bag=low, lift=0.004, metal='metal_vieux')
    pick = lambda a: int(np.argmin(np.abs(np.arctan2(belt[0][:, 0], -belt[0][:, 2]) - a)))
    k = pick(0.80)
    c = belt[0][k] + belt[1][k] * 0.052 - (0, 0.105, 0)
    R.tourne(low, 'terre_pot', [(0.030, 0.050), (0.038, 0.049), (0.037, 0.040), (0.030, 0.032), (0.046, 0.012), (0.053, -0.012), (0.045, -0.040), (0.026, -0.054), (0.0, -0.057)], 14, c, 1, 1, 0.005)
    K.dome(low, 'lueur_braise', c + (0, 0.036, 0), (0, 1, 0), 0.030, 0.42, 10, 2)
    for a in (-1.25, -0.42, 0.42, 1.25):   # trous d'air où l'on voit rougeoyer
        n = L.unit(np.array([math.sin(a + 0.8), 0.10, -math.cos(a + 0.8)]))
        K.dome(low, 'lueur_braise', c + (0, -0.012, 0) + n * 0.0505, n, 0.0085, 0.30, 7, 1)
    for a in (0.0, 2.1, 4.2):
        w = np.array([math.sin(a), 0, -math.cos(a)])
        L.tube(low, 'corde', [c + (0, 0.044, 0) + w * 0.036, c + (0, 0.075, 0) + w * 0.018, belt[0][k] + belt[1][k] * 0.012 - (0, 0.012, 0)], 0.0028, 4, n=5)
    coil = belt[0][pick(-1.05)] + belt[1][pick(-1.05)] * 0.018
    n = belt[1][pick(-1.05)] * (1, 0, 1)
    t1 = np.cross((0, 1.0, 0), L.unit(n))
    for j in range(4):
        K.rope(low, 'corde', [coil + L.unit(n) * (0.006 * j) + t1 * (0.050 - 0.002 * j) * math.sin(a) + (0, -0.078 + (0.076 + 0.003 * j) * math.cos(a), 0) for a in np.linspace(0, math.tau, 13)], 0.0058, sides=5)
    H.pan(low, 'drap_rouge', robe, -0.42, 0.925, 0.660, 0.075, 0.016, 0.020, 8, 4, 0.005, 0.010, 0.85, 0.055, 4)
    H.pan(low, 'drap_rouge', robe, -0.30, 0.925, 0.735, 0.060, 0.022, 0.024, 6, 4, 0.005, 0.010, 0.85, 0.045, 9)
    p.bag('bassin', low, 45)
    spots = [H._around(robe, 0.875 - 0.075 * (j % 2), 1.9 + j * 0.30, (0, 0.004), 0.004) for j in range(9)]
    skirt = L.Kitbag()
    feuilles(skirt, FEUILLES, robe, spots, lambda q: np.array([0, -1.0, 0]), 0.076, 8)
    p.bag('bassin', skirt, 40, False)
    # Bras : manches, feuilles à l'épaule, brassards d'écorce, mitaines
    arm = B.manche(p, gros=0.98, ampleur=0.013, amp=0.008, mat='laine_manche', room=0.05, tris=650)
    fore = B.avant_manche(p, gros=0.98, ampleur=0.007, amp=0.006, mat='laine_manche', tris=500)
    leaf = L.Kitbag()
    spots = []
    for y, count in ((0.062, 5), (0.030, 9), (-0.005, 11), (-0.040, 11), (-0.076, 10), (-0.112, 9)):
        for j in range(count):
            a = math.pi / 2 + ((j + rnd.uniform(-0.3, 0.3)) - (count - 1) / 2) / count * 4.6
            q = arm.cast(np.array([math.sin(a), 0, -math.cos(a)]) * 0.4 + (0, y + rnd.uniform(-0.01, 0.01) + 0.10 * (y > 0.05), 0), -np.array([math.sin(a), 0.25 * (y > 0.05), -math.cos(a)]))
            if q is not None:
                spots.append(q)
    feuilles(leaf, FEUILLES, arm, spots, lambda q: np.array([q[0] * 1.5, -0.6, q[2] * 1.5]), 0.080, 4, tilt=0.24)
    p.bag('bras_d', leaf, 40, False)
    b = L.Kitbag()
    H.fut(b, 'ecorce', fore, (-0.055, -0.100, -0.145, -0.185), 14, 0.0065, (0, -0.012), rim=0.0)
    for y in (-0.075, -0.082, -0.160, -0.167):
        K.closed_tube(b, 'corde', K.smooth_line(np.array([H._around(fore, y + 0.002 * math.sin(2 * a), a, (0, -0.012), 0.0120) for a in np.arange(12) / 12 * math.tau]), 1, True), 0.0034, 4)
    p.bag('avant_bras_d', b, 45)
    B.main(p, gros=1.0, gant=True, tris=1000)
    thigh, boot, foot = B.jambes(p, 0.98, 'laine_braies', botte='bande_jambe', haut=-0.030, revers=0.0, sangles=0, ampleur=0.012, amp=0.008, tris=(700, 700, 750))
    b = L.Kitbag()
    for y, s in ((-0.045, 1), (-0.052, -1)):
        K.closed_tube(b, 'corde', K.smooth_line(np.array([H._around(boot, y + 0.004 * s * math.sin(a), a, (0, 0.006), 0.0040) for a in np.arange(12) / 12 * math.tau]), 1, True), 0.0038, 4)
    p.bag('tibia_d', b, 45)
    # Tête : masque de boue, yeux clairs, grande capuche de feuilles
    v = V.Visage(largeur=0.97, longueur=1.03, machoire=0.96, menton=1.02, pommettes=1.16, joues=-0.45, nez=1.10, nez_large=0.98, bosse=0.40, casse=0.35, arcade=1.18, rides=0.35, froncement=0.70, ouvert=0.46, levres=0.72, sourire=-0.20, oreilles=0.9, poches=0.45)
    p.put('tete', v.skin(tris=3300))
    eyes = L.Kitbag()
    v.eyes(eyes)
    v.lashes(eyes)
    p.bag('tete', eyes, 80)
    hood, hf = capuche('capuche', 'laine_mante', 1500, seed=5)
    p.put('tete', hood)
    p.cache('peau_tete', lambda q: (q[:, 2] > 0.030) | (q[:, 1] > 1.745))
    hair = L.Kitbag()
    for k in range(9):   # mèches sales sur le front
        x = -0.050 + 0.0125 * k
        dx = rnd.uniform(-0.016, 0.016)
        W.locks(hair, 'poil_meche', [np.asarray(v.f.settle(np.array([v.at(x, 0.106, 0.070), v.at(x + dx * 0.4, 0.074, 0.090), v.at(x + dx, 0.046 + rnd.uniform(-0.014, 0.010), 0.098)]), 0.004), float)], 0.017, (0, 0, -1), sides=5, n=6)
    p.bag('tete', hair, 70, False)
    p.put('tete', Q.barbe(v, full=0.0055, chin=0.016, low=-0.130, tris=700, seed=6)[0])
    p.put('tete', Q.moustache(v, thick=0.0085, wide=0.0085, droop=0.018, reach=0.036, tris=320, seed=4)[0])
    leaf = L.Kitbag()
    spots = []
    for z, count, r in ((-0.140, 15, 1.0), (-0.100, 17, 1.0), (-0.060, 18, 1.0), (-0.015, 18, 1.0), (0.030, 18, 1.0), (0.075, 16, 0.9), (0.115, 14, 0.9), (0.150, 9, 0.7)):
        for j in range(count):
            a = (j - (count - 1) / 2 + rnd.uniform(-0.25, 0.25)) / count * 4.5
            o = np.array([0, 1.620, z])
            w = np.array([math.sin(a), math.cos(a), 0])
            q = hf.cast(o + w * 0.40, -w)
            if q is not None:
                spots.append(q)
    feuilles(leaf, FEUILLES, hf, spots, lambda q: np.array([q[0] * 2.0, -0.25 - 0.8 * np.clip((1.70 - q[1]) * 8, 0, 1), 0.55]), 0.074, 11, tilt=0.16)
    hem = [hf.cast(np.array([math.sin(a) * 0.5, 1.452 + 0.012 * math.sin(3 * a), 0.02 - math.cos(a) * 0.5]), np.array([-math.sin(a), 0, math.cos(a)])) for a in np.arange(26) / 26 * math.tau]
    feuilles(leaf, FEUILLES, hf, [q for q in hem if q is not None], lambda q: np.array([q[0] * 0.6, -1.0, q[2] * 0.6]), 0.082, 13, both=True)
    K.fern(leaf, 'fougere', 'nervure', (0.062, 1.768, 0.020), (0.55, 0.62, 0.60), 0.165, 0.044, 7, 0.40, 9)
    p.bag('tete', leaf, 40, False)
    b = L.Kitbag()
    branche(b, 'ecorce', (-0.066, 1.765, 0.030), (-0.62, 0.68, 0.50), 0.130, 0.0062, 6)
    baies(b, hf.cast(np.array([-0.30, 1.735, -0.105]), np.array([1.0, 0, 0])) + (0.002, 0, 0), (-1.0, 0.25, -0.35), 6, 0.0088, 7)
    p.bag('tete', b, 50)
    # --- Peinture

    def boue(t, q, c, h):
        """Boue séchée étalée sur le visage, trois doigts l'ont essuyée en travers."""
        x, y = q[:, 0], q[:, 1]
        front = L.step(-0.03, 0.02, q[:, 2])
        n = L.pmap(lambda p_: L.fbm(p_, 24, 4, 3), t.P)
        m = L.pmap(lambda p_: L.fbm(p_, 90, 3, 6), t.P)
        cover = L.step(-0.20, 0.06, n + 0.42 * np.exp(-(((y - 0.012) / 0.034) ** 2)) - 0.02)
        u, w = x * 0.88 + y * 0.47, -x * 0.47 + y * 0.88
        wiped = np.max([L.step(0.0082, 0.0052, np.abs(w - k - 0.0035 * np.sin(u * 46 + j) + 0.0020 * m) / (1 + 0.5 * np.abs(u) / 0.08)) for j, k in enumerate((-0.050, -0.026, -0.002))], 0) * L.step(-0.052, -0.038, u) * L.step(0.066, 0.050, u)
        cover = cover * (1 - 0.94 * wiped) * front
        f1, f2, _ = L.pmap(lambda p_: L.cells(p_ + 0.006 * L.fbm(p_, 40, 2, 9)[:, None], 58, 4), t.P)
        crack = L.step(0.055, 0.010, f2 - f1) * cover * L.step(-0.05, 0.20, L.pmap(lambda p_: L.fbm(p_, 17, 2, 12), t.P))
        mud = L.mix((34, 25, 18), (82, 63, 44), np.clip(0.5 + 0.9 * m + 0.3 * n, 0, 1))
        ridge = np.clip(wiped * (1 - wiped) * 4, 0, 1) * front
        c = L.mix(c, mud, cover * 0.93)
        c = L.mix(c, (18, 13, 10), crack * 0.42)
        return L.mix(c, (98, 78, 56), ridge * 0.5), h + 0.0009 * cover + 0.0007 * ridge - 0.0006 * crack
    p.paint(laine_cotte=lambda t: E.drap(t, (40, 34, 24), (94, 82, 58), 3, dirt=0.6, worn=0.5, mud=(0.74, 0.56)), laine_manche=lambda t: E.drap(t, (40, 34, 24), (94, 82, 58), 5, dirt=0.5), laine_mante=litiere, poil_barbe=E.poil((30, 22, 16), (74, 54, 38), (120, 94, 68), seed=2),
            laine_braies=lambda t: E.drap(t, (34, 30, 26), (80, 70, 58), 7, dirt=0.5, mud=(-0.30, -0.44)), bande_jambe=bandelettes((58, 46, 32), (128, 108, 78), 0.036, 3, mud=(-0.20, -0.40)),
            cuir_pourpoint=E.cuir((40, 27, 20), (96, 66, 45), seed=8), cuir_sangle=E.cuir((36, 25, 19), (84, 58, 40), width=0.034), cuir_ceinture=E.cuir((34, 24, 19), (80, 55, 39), width=0.046), cuir_gant=E.cuir((40, 28, 21), (92, 64, 45), seed=6), cuir_semelle=E.cuir((26, 20, 17), (58, 42, 32)),
            drap_rouge=ROUGE, corde=lambda t: M.cord(t, (76, 60, 40), (150, 126, 88), 0.0058), metal_vieux=acier(0.45, 0.8, 7), terre_pot=lambda t: M.rock(t, (74, 40, 26), (138, 82, 54), 4, speck=0.3, deep=0.3), lueur_braise=lambda t: E.braises(t, 3, size=150))
    feuillage(p)
    p.tile(poil_meche=W.strands((26, 19, 14), (66, 47, 33), (112, 86, 60), 4, 14, wide=0.05, long=0.10))
    B.peindre_tete(p, v, 'halee', (156, 150, 84), 0.55, seed=4, stubble=0.85, stubble_color=(58, 46, 38), brow=(48, 34, 24), brow_thick=1.5, dirt=0.5, extra=boue)
    return p, hache_branche()


def hache_branche():
    w = Perso('arme')
    b, leaf = L.Kitbag(), L.Kitbag()
    way = [(0.004, -0.215, 0.006), (0.0, -0.120, 0.0), (0.0, 0.0, 0.0), (0.0, 0.110, 0.0), (0.020, 0.250, -0.008), (-0.018, 0.410, 0.016), (0.014, 0.570, 0.004), (0.0, 0.725, 0.0), (0.004, 0.860, 0.004), (0.030, 0.935, 0.026)]
    L.tube(b, 'ecorce', way, [0.0205, 0.0175, 0.0165, 0.0170, 0.0200, 0.0205, 0.0215, 0.0230, 0.0215, 0.0130], 9, n=26, ridge=0.10)
    for at, d, long in (((0.016, 0.330, 0.0), (0.80, 0.55, 0.20), 0.060), ((-0.012, 0.500, 0.012), (-0.55, 0.60, 0.65), 0.046), ((0.012, 0.850, 0.010), (0.45, 0.80, 0.55), 0.085)):
        L.tube(b, 'ecorce', [at, np.array(at) + np.array(d) * long], [0.0105, 0.0070], 6)
    R.poignee(b, 'cuir_prise', -0.130, 0.120, 0.0185, 12, 8, 0.0016)
    fer_hache(b, 'metal_hache', [(-0.056, 0.690, 0.790), (-0.034, 0.676, 0.802), (0.030, 0.676, 0.802), (0.062, 0.692, 0.798), (0.105, 0.690, 0.808), (0.160, 0.650, 0.832), (0.215, 0.588, 0.864), (0.262, 0.540, 0.892), (0.300, 0.512, 0.914), (0.316, 0.506, 0.918)], (0.052, 0.050, 0.044, 0.022, 0.015, 0.012, 0.009, 0.005, 0.0012), 0.036, cols=13)
    for k, y in enumerate((0.655, 0.667, 0.800, 0.812, 0.824)):   # ligature de cuir cru
        K.closed_tube(b, 'corde', [(0.0245 * math.sin(a), y + 0.004 * math.sin(a + k), 0.0245 * math.cos(a)) for a in np.arange(10) / 10 * math.tau], 0.0046, 4)
    for s in (-1, 1):
        for d in (-1, 1):
            K.rope(b, 'corde', [(s * 0.012, 0.660, d * 0.024), (s * 0.0225, 0.735, 0.0), (s * 0.012, 0.812, -d * 0.024)], 0.0046, 7, sides=5)
    rnd = random.Random(5)
    for k in range(7):
        a = rnd.uniform(0, math.tau)
        o = np.array([math.sin(a), 0, math.cos(a)])
        K.leaf(leaf, rnd.choice(FEUILLES), np.array([0, 0.645 - 0.004 * k, 0]) + o * 0.024, o * 0.55 + (0, -0.8, 0), o, 0.072, 0.040, 0.25, rnd, 0.1)
    baies(b, (0.0, 0.640, 0.026), (0.2, -0.8, 0.5), 5, 0.0085, 4)
    w.bag('arme', b, 42)
    w.bag('arme', leaf, 40, False)
    w.paint(cuir_prise=E.cuir((40, 28, 21), (94, 66, 46), seed=3), metal_hache=hache(rust=0.55, seed=3), corde=lambda t: M.cord(t, (92, 74, 50), (164, 140, 100), 0.0046))
    feuillage(w)
    return w


if __name__ == '__main__':
    B.finir(*{1: un, 2: un, 3: un}[CHOICE]())
