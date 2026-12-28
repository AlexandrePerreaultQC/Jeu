"""PNJ 14, bandit : trois propositions d'Opus.
14.1 L'embusqué ; 14.2 Le pilleur de tombes ; 14.3 L'échappé du gibet."""
import math

import numpy as np

from atelier import *
import armures as R
import attirail as X
import base as B
import couture as J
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
    return E.drap(t, (44, 10, 11), (102, 27, 24), 5, dirt=0.55, worn=0.55, dirt_color=(40, 24, 20))


def sous(hem, r):
    """Poids d'allègement d'une jupe : le dessous, que personne ne voit, garde peu de triangles."""
    return lambda q: np.where((q[:, 1] < hem + 0.02) & (np.hypot(q[:, 0], q[:, 2]) < r * 0.84), 1.0, 0.45)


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
    B.haut_bas(p, robe, 'cotte', 'laine_cotte', (900, 1700), weight=sous(0.500, 0.244))
    arm = B.manche(p, gros=0.98, ampleur=0.013, amp=0.008, mat='laine_manche', room=0.05, tris=650)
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
    shade = lambda q: ((q[:, 1] - 1.190 - 0.06 * np.clip(q[:, 2] * -4, 0, 1) - 0.050 * L.step(0.15, 0.34, np.abs(q[:, 0])) - 0.020 * np.sin(9 * np.arctan2(np.abs(q[:, 0]), -q[:, 2]))) / 0.006).astype(F)
    mf = J.couche(p, p.tout, shade, 0.012, 'mantelet', ('laine_mante', 'laine_mante_bras'), (900, 260), lambda q, n: 0.006 * (H.plis(q, np.stack([q[:, 0], q[:, 0] * 0 - 0.10, q[:, 2]], 1), 9, 0.2, 4) - 0.35), lo=(-0.45, 1.12, -0.36), hi=(0.45, 1.56, 0.36), base=H.union(p.tout, vf))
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
    fore = B.avant_manche(p, gros=0.98, ampleur=0.007, amp=0.006, mat='laine_manche', tris=500)
    leaf = L.Kitbag()
    spots = []
    dessus = p.tout.epaule(mf)      # la manche et le mantelet qui la couvre
    for y, count in ((0.062, 5), (0.030, 9), (-0.005, 11), (-0.040, 11), (-0.076, 10), (-0.112, 9)):
        for j in range(count):
            a = math.pi / 2 + ((j + rnd.uniform(-0.3, 0.3)) - (count - 1) / 2) / count * 4.6
            q = dessus.cast(np.array([math.sin(a), 0, -math.cos(a)]) * 0.4 + (0, y + rnd.uniform(-0.01, 0.01) + 0.10 * (y > 0.05), 0), -np.array([math.sin(a), 0.25 * (y > 0.05), -math.cos(a)]))
            if q is not None and p.tout.anneau(np.asarray(q, float)[None] + SHOULDER)[0] > 0.006:
                spots.append(q)
    feuilles(leaf, FEUILLES, dessus, spots, lambda q: np.array([q[0] * 1.5, -0.6, q[2] * 1.5]), 0.080, 4, tilt=0.24)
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
    p.put('tete', Q.barbe(v, full=0.0055, chin=0.016, low=-0.130, tris=700, seed=6, frise=True)[0])
    p.put('tete', Q.moustache(v, thick=0.0085, wide=0.0085, droop=0.018, reach=0.036, tris=320, seed=4, frise=True)[0])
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
    p.paint(laine_cotte=lambda t: E.drap(t, (40, 34, 24), (94, 82, 58), 3, dirt=0.6, worn=0.5, mud=(0.74, 0.56)), laine_manche=lambda t: E.drap(t, (40, 34, 24), (94, 82, 58), 5, dirt=0.5), laine_mante=litiere, poil_barbe=E.poil((30, 22, 16), (74, 54, 38), (120, 94, 68), seed=2, frise=True),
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


# --- 14.2 : le pilleur de tombes --------------------------------------------------------------

def deuil(t, seed=3, mud=(0.72, 0.44), dust=0.55, low=(20, 19, 23), high=(66, 63, 68)):
    """Vieux drap de deuil, noir passé : poussière de caveau sur les dessus, terre grasse en bas."""
    c, h = E.drap(t, low, high, seed, dirt=0.30, worn=0.55, mud=mud, dirt_color=(62, 47, 34))
    n = L.pmap(lambda p: L.fbm(p, 8, 3, seed + 5), t.P)
    fine = L.pmap(lambda p: L.fbm(p, 70, 2, seed + 6), t.P)
    return L.mix(c, (118, 110, 98), L.step(0.15, 0.95, t.N[:, 1] + 0.55 * n + 0.20 * fine) * dust), h


def toile_de_sac(low, high, seed=3, thread=0.0052, mud=None, extra=None, center=(0.0, 0.0), radius=0.19):
    """Grosse toile de jute : fils apparents, trous d'usure, bourre."""
    def paint(t):
        c, h = E.drap(t, low, high, seed, weave=thread, nap=1.6, dirt=0.45, worn=0.4, mud=mud, dirt_color=(58, 44, 32))
        a, y = np.arctan2(t.P[:, 0] - center[0], center[1] - t.P[:, 2]) * radius, t.P[:, 1]
        near = t.fine(thread)
        u, w = np.abs(((a / thread) % 1) - 0.5) * 2, np.abs(((y / thread) % 1) - 0.5) * 2
        over = (np.floor(a / thread) + np.floor(y / thread)) % 2
        c = c * (1 + near * (0.20 * (np.where(over > 0.5, 1 - u, 1 - w) - 0.5) - 0.28 * L.step(0.70, 1.0, np.minimum(u, w))))[:, None]
        if extra is not None:
            c = extra(t, c)
        return c, h + near * 0.0006 * np.where(over > 0.5, 1 - u, 1 - w)
    return paint


def haut_de_forme(bag, mat, y0, r=(0.106, 0.122), high=0.205, brim=0.080, lean=0.10, crush=0.014, thick=0.007, seed=3, center=(0.0, 0.016)):
    """Tuyau de poêle cabossé : la coiffe se tasse en accordéon et penche vers l'arrière, le bord
    gondole. Rend center(t) et le rayon de la coiffe, pour y nouer un ruban."""
    ph = np.random.default_rng(seed).uniform(0, 6, 5)
    n = 25
    ang = np.linspace(0, math.tau, n)[:-1]

    def axis(t):
        return np.array([center[0] + 0.012 * math.sin(3.2 * t) * high / 0.2, y0 + high * t * (1 - 0.06 * t), center[1] + lean * high * t ** 1.7 * 2.0])

    def ring(t, k=1.0, out=0.0):
        flare = 1.0 - 0.10 * math.sin(math.pi * min(t, 1.0)) + 0.055 * max(t, 0) ** 2
        dent = crush * math.exp(-(((t - 0.56) / 0.26) ** 2))
        P = []
        for a in ang:
            w = np.array([math.sin(a), 0, -math.cos(a)])
            ripple = dent * math.sin(t * 21 + 2.7 * math.sin(a + ph[0]) + 0.8 * math.sin(2 * a + ph[3]) + ph[1]) - 0.75 * dent * (1 + math.cos(a - 0.7))
            slope = 0.10 * t * high * -w[2]
            P.append(axis(t) + w * np.array([r[0], 1, r[1]]) * flare * k + w * (ripple + out) + (0, -slope * k, 0))
        return P
    rows = [ring(t) for t in (0.0, 0.09, 0.20, 0.31, 0.40, 0.48, 0.56, 0.64, 0.73, 0.84, 0.95, 1.0)] + [ring(1.025, 0.90), ring(1.0, 0.55), ring(0.985, 0.04)]
    rows = np.array(rows)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(rows.mean(1) + (rows[:, 0] - rows.mean(1)), axis=0), axis=1))])
    v = np.linspace(0, math.tau * r[0], n)
    bag.grid(mat, rows[::-1], s, v, closed=True, grads=np.full(rows.shape[0] * (n - 1), 3.0))

    def edge(u, side):   # u : de la coiffe au bord
        P = []
        for a in ang:
            w = np.array([math.sin(a), 0, -math.cos(a)])
            wave = 0.016 * math.sin(2 * a + ph[2]) + 0.007 * math.sin(5 * a + ph[3]) + 0.020 * abs(math.sin(a)) - 0.012
            wide = brim * (1 + 0.10 * math.cos(2 * a) + 0.05 * math.sin(3 * a + ph[4]))
            P.append(axis(0) + w * np.array([r[0], 1, r[1]]) + w * wide * u + (0, wave * u ** 1.4 + side * thick / 2 * (1 - 0.5 * u), 0))
        return P
    disc = np.array([edge(0.0, 1), edge(0.35, 1), edge(0.72, 1), edge(0.97, 1), edge(1.0, 0), edge(0.97, -1), edge(0.72, -1), edge(0.35, -1), edge(-0.05, -1)])
    bag.grid(mat, disc, np.array([0, 0.35, 0.72, 0.97, 1.0, 1.03, 1.28, 1.65, 2.0]) * brim, v, closed=True, grads=1 + np.repeat(np.abs(1 - np.array([0, 0.35, 0.72, 0.97, 1.0, 1.03, 1.28, 1.65, 2.0]))[:, None], n - 1, 1).ravel() * brim)
    return axis, ring


def deux():
    fresh()
    regime(0.72)
    p = Perso('corps')
    rnd = random.Random(22)
    body = C.tronc(carrure=0.97, poitrine=0.95, taille=0.94, voute=0.42, low=0.36)
    _, coat = H.couche(B.jupe(body.copy(), 0.95, 0.425, (0.186, 0.150), (0.280, 0.252), 10, 0.019, 5, slit=0.42, jag=0.030, back=0.12), None, 0.013, 'x', 'x', 1, B.froisse((0.12, -1, 0.1), 0.006, 7, 6), mesh=False)
    B.haut_bas(p, coat, 'manteau', 'laine_deuil', (1000, 2300), weight=sous(0.425, 0.266))
    # Devant croisé, deux rangs de boutons
    side = lambda q: (np.minimum(np.minimum(q[:, 0] + 0.215, 0.074 + 0.05 * np.clip(q[:, 1] - 1.10, 0, 1) - q[:, 0]), np.minimum(q[:, 1] - 0.945, -0.02 - q[:, 2])) / 0.0045).astype(F)
    flap, ff = H.couche(coat, side, 0.0065, 'croise', 'laine_deuil', 520, lambda q, n: 0.0016 * L.fbm(q, 12, 3, 4), lo=(-0.30, 0.92, -0.32), hi=(0.20, 1.50, 0.02), cadre=True)
    p.put('torse', flap)
    top = H.union(coat, ff)
    bag = L.Kitbag()
    for k in range(4):
        y = 1.130 - 0.052 * k
        for s in (-1, 1):
            q = top.front(s * 0.048 + 0.004, y)
            K.dome(bag, 'laiton_bouton', q + (0, 0, -0.001), (0, 0.06, -1), 0.0115, 0.34, 10, 2, 0.05, 1.12)
    # Deux collets de cocher et haut col dressé, doublé de rouge
    ragged = lambda seed: (lambda u: 0.030 * math.sin(31 * u + seed) * math.sin(13 * u + 2 * seed))
    H.mantelet(bag, 'laine_deuil', top, lambda a: 1.180 - 0.020 * math.cos(a), 0.34, 0.46, 1.470, 8, 31, 0.010, 0.008, folds=13, fold=0.012, flare=0.014, jag=ragged(1), seed=4)
    G, N = H.mantelet(bag, 'laine_deuil', top, lambda a: 1.292 - 0.012 * math.cos(a), 0.30, 0.42, 1.476, 7, 31, 0.026, 0.008, folds=11, fold=0.011, flare=0.014, jag=ragged(3), seed=8)
    ang = np.linspace(0.62, math.tau - 0.62, 23)
    C_ = np.zeros((6, len(ang), 3))
    for i, t in enumerate(np.linspace(0, 1, 6)):
        for j, a in enumerate(ang):
            back = (1 - math.cos(a)) / 2
            y = 1.462 + (0.098 + 0.062 * back + 0.007 * math.sin(6 * a + 1)) * t
            r = 0.104 + 0.018 * back + (0.052 - 0.014 * back) * t ** 1.5 + 0.006 * t * math.sin(5 * a)
            C_[i, j] = (r * 1.04 * math.sin(a), y, 0.020 - r * math.cos(a))
    N_ = L.unit((C_ - np.array([0, 0, 0.020])) * (1, 0, 1))
    H.coque(bag, 'laine_col', C_, 0.009, N_)
    # Butin des morts : chaîne d'or et médaillon, rang de perles
    P = [top.front(0.150 * math.sin(a) * 0.95, 1.415 - 0.185 * math.cos(a / 1.45 * math.pi / 2) ** 1.3) for a in np.linspace(-1.45, 1.45, 11)]
    P = [np.asarray(q, float) + (0, 0, -0.018 - 0.040 * float(L.step(0.055, 0.080, abs(q[0])))) for q in P if q is not None]
    line = L.spline([(-0.112, 1.482, -0.030), *P[1:-1], (0.112, 1.482, -0.030)], 36)
    K.chain(bag, 'metal_dore', line, 0.021, 0.0030, None, 8, 4)
    X.medaille(bag, 'metal_medaillon', (line[17] + line[18]) / 2 + (0, -0.004, -0.004), (0, 0.10, -1), 0.030, sides=16)
    P = [top.front(0.118 * math.sin(a), 1.418 - 0.105 * math.cos(a / 1.45 * math.pi / 2) ** 1.2) for a in np.linspace(-1.45, 1.45, 9)]
    P = [np.asarray(q, float) + (0, 0, -0.020 - 0.040 * float(L.step(0.055, 0.080, abs(q[0])))) for q in P if q is not None]
    for q in L.spline([(-0.108, 1.486, -0.042), *P[1:-1], (0.108, 1.486, -0.042)], 25):
        K.ball(bag, 'perle', q, 0.0078, rows=4, sides=7)
    p.bag('torse', bag, 45)
    # Sac de jute plein d'argenterie, pelle de fossoyeur en travers du dos
    hump = L.Field(L.ticks(-0.20, 0.17, 0.0042 * STEP), L.ticks(0.88, 1.42, 0.0042 * STEP), L.ticks(0.10, 0.44, 0.0042 * STEP))
    hump.ell((-0.030, 1.055, 0.275), (0.128, 0.118, 0.098), 0.02)
    hump.ell((-0.020, 1.165, 0.262), (0.098, 0.090, 0.078), 0.06)
    hump.path([(-0.015, 1.220, 0.258), (-0.012, 1.268, 0.258)], [0.052, 0.036], 0.03, 6)
    for c, r in (((-0.100, 1.075, 0.345), 0.034), ((0.055, 1.030, 0.350), 0.030), ((-0.020, 1.140, 0.350), 0.026)):   # ce qui bosselle la toile
        hump.ell(c, (r, r * 1.3, r), 0.035)

    def fronces(q, n):   # plis en éventail sous le lien, qui s'effacent vers le fond
        a = np.arctan2(q[:, 0] + 0.012, q[:, 2] - 0.258)
        fan = 0.5 + 0.5 * np.sin(12 * a + 1.6 * np.sin(3 * a + 1) + 0.9 * np.sin(5 * a) + 14 * (q[:, 1] - 1.1) * np.sin(2 * a))
        return 0.0085 * (fan ** 1.4 - 0.4) * L.step(1.00, 1.20, q[:, 1]) + 0.0022 * L.fbm(q, 9, 2, 7)
    hump.push(fronces, None, None, 0.03)
    p.put('torse', hump.object('sac_butin', 'toile_jute', 1150))
    b = L.Kitbag()
    for k in range(3):
        K.closed_tube(b, 'corde', [(-0.012 + 0.043 * math.sin(a), 1.268 + 0.008 * k + 0.003 * math.sin(2 * a + k), 0.258 - 0.043 * math.cos(a)) for a in np.arange(12) / 12 * math.tau], 0.0052, 5)
    ruche = np.zeros((5, 23, 3))   # le goulot froncé s'ouvre au-dessus de la corde
    for i, (y, r) in enumerate(((1.262, 0.036), (1.280, 0.042), (1.300, 0.056), (1.320, 0.070), (1.332, 0.078))):
        for j, a in enumerate(np.linspace(0, math.tau, 23)):
            k = r * (1 + (0.05 + 0.13 * i / 4) * math.sin(7 * a + 0.6))
            ruche[i, j] = (-0.012 + k * math.sin(a), y + 0.010 * i / 4 * math.sin(3 * a + 1), 0.258 - k * math.cos(a))
    H.coque(b, 'toile_jute', ruche, 0.0055, L.unit((ruche - (-0.012, 0, 0.258)) * (1, 0, 1)))
    c = np.array([0.030, 1.330, 0.262])   # chandelier d'argent qui dépasse
    way = L.unit(np.array([0.34, 0.92, 0.12]))
    f1 = L.unit(np.cross(way, (0, 0, 1.0)))
    f2 = np.cross(way, f1)
    prof = [(0.0, 0.196), (0.017, 0.194), (0.019, 0.186), (0.010, 0.172), (0.008, 0.150), (0.017, 0.136), (0.017, 0.128), (0.007, 0.112), (0.006, 0.080), (0.013, 0.066), (0.006, 0.050), (0.006, 0.0)]
    rows = np.array([[c + way * (y - 0.03) + (f1 * math.cos(a) + f2 * math.sin(a)) * r for a in np.arange(10) / 10 * math.tau] for r, y in prof])
    s = np.array([0.196 - y for _, y in prof])
    b.grid('metal_dore', rows, s, np.linspace(0, 0.06, 11), closed=True)
    X.bougie(b, 'cire', 'meche', 'cire', c + way * 0.160, r=0.0085, high=0.036, seed=4, up=way)
    c = np.array([-0.062, 1.330, 0.268])   # col d'une urne
    R.tourne(b, 'metal_urne', [(0.0, 0.066), (0.012, 0.064), (0.014, 0.054), (0.036, 0.046), (0.041, 0.036), (0.030, 0.022), (0.026, 0.010), (0.044, -0.020), (0.046, -0.050)], 14, c, 1, 1, 0.004)
    A0, A1 = np.array([0.185, 0.660, 0.232]), np.array([-0.268, 1.560, 0.196])
    d = L.unit(A1 - A0)
    L.tube(b, 'bois_pelle', [A0, (A0 + A1) / 2 + (0, 0, 0.004), A1], [0.0165, 0.0160, 0.0170], 8, n=9)
    u = L.unit(np.cross(d, (0, 0, 1.0)))   # travers de la pelle
    w = np.cross(u, d)
    grip = A0 - d * 0.004
    L.tube(b, 'bois_pelle', [grip + u * 0.052, grip + u * 0.030 - d * 0.004, grip - u * 0.030 - d * 0.004, grip - u * 0.052], [0.0135, 0.0155, 0.0155, 0.0135], 8, n=6)
    half = [(0.0, 0.020), (0.035, 0.066), (0.060, 0.088), (0.120, 0.094), (0.180, 0.090), (0.225, 0.070), (0.262, 0.030), (0.274, 0.006)]
    P = np.array([[A1 - d * 0.012 + d * y + u * wide * v - w * (0.026 * v * v * min(y / 0.06, 1) - 0.010) for v in np.linspace(-1, 1, 7)] for y, wide in half])
    H.coque(b, 'metal_pelle', P, 0.0065)
    L.tube(b, 'metal_pelle', [A1 - d * 0.115, A1 - d * 0.02, A1 + d * 0.105], [0.0215, 0.0225, 0.0060], 8, n=7)
    K.strap(b, 'cuir_sangle', H.union(coat, ff), H.baudrier(top, (0.120, 1.40), (-0.165, 1.010)), 0.036, 0.007, lift=0.003, n=44, closed=True, smooth=4)
    p.bag('torse', b, 45)
    # Ceinture : crâne-lanterne au feu follet, pied-de-biche, écharpe rouge
    low = L.Kitbag()
    belt = B.ceinture(p, coat, 0.945, 0.050, boucle=(0.060, 0.056), bag=low, lift=0.008, metal='metal_vieux')
    pick = lambda a: int(np.argmin(np.abs(np.arctan2(belt[0][:, 0], -belt[0][:, 2]) - a)))
    k = pick(-0.74)
    n = L.unit(belt[1][k] * (1, 0, 1))
    c = belt[0][k] + n * 0.062 - (0, 0.140, 0)
    face = L.unit(n * (1, 0, 1) + (0.10, -0.10, -0.35))
    turn_ = X.repere(face)
    p.put('bassin', X.crane('crane', 'os_crane', 1250, c, turn_, 0.86))
    for x in (-1, 1):   # follets au fond des orbites
        K.ball(low, 'lueur_follet', c + turn_ @ (np.array([x * 0.0275, -0.010, -0.050]) * 0.86), 0.0118, rows=5, sides=9)
    K.ball(low, 'lueur_follet', c + turn_ @ (np.array([0, -0.036, -0.060]) * 0.86), 0.0070, rows=4, sides=6)
    K.dome(low, 'metal_vieux', c + turn_ @ (np.array([0, 0.068, 0.010]) * 0.86), turn_ @ np.array([0, 1.0, 0.05]), 0.016, 0.5, 9, 2)
    K.chain(low, 'metal_vieux', [c + turn_ @ np.array([0, 0.066, 0.008]), belt[0][k] + n * 0.030 - (0, 0.030, 0), belt[0][k] + n * 0.012 + (0, 0.004, 0)], 0.021, 0.0032, None, 8, 4)
    for x, long, seed in ((0.30, 0.330, 4), (0.44, 0.235, 9)):
        H.pan(low, 'drap_rouge', coat, x, 0.930, 0.930 - long, 0.070, 0.020, 0.024, 8, 4, 0.005, 0.010, 0.85, 0.050, seed)
    q = [H._around(coat, y, a, (0, 0), 0.024) for y, a in ((1.035, 1.22), (0.985, 1.26), (0.880, 1.34), (0.760, 1.40), (0.655, 1.44))]   # pied-de-biche
    L.tube(low, 'metal_vieux', [q[0] + (0.034, 0.012, -0.012), q[0] + (0.022, 0.030, -0.004), *q, q[-1] + (0.010, -0.040, -0.010)], [0.0045, 0.0100, 0.0115, 0.0115, 0.0115, 0.0112, 0.0105, 0.0040], 6, n=18, up=(1.0, 0, 0))
    p.bag('bassin', low, 45)
    # Bras : manches de deuil, volants des collets, grands revers rouges, mains nues terreuses
    arm = B.manche(p, gros=0.97, ampleur=0.013, amp=0.008, mat='laine_manche', room=0.05, tris=560)
    b = L.Kitbag()
    H.volant(b, 'laine_volant', arm, 0.052, -0.172, 0.010, 0.030, 9, 0.011, 2.15, 7, 19, 0.007, 0.012, 3)
    H.volant(b, 'laine_volant', arm, 0.082, -0.066, 0.022, 0.024, 8, 0.010, 2.10, 7, 17, 0.007, 0.010, 7)
    p.bag('bras_d', b, 45)
    fore = B.avant_manche(p, gros=0.97, ampleur=0.010, amp=0.006, mat='laine_manche', tris=480)
    b = L.Kitbag()
    H.fut(b, 'laine_revers', fore, (-0.088, -0.118, -0.150, -0.180), 18, 0.012, (0, -0.012), 0.008, rim=0.0)
    for a in (1.15, 1.95):
        q = np.asarray(H._around(fore, -0.134, a, (0, -0.012), 0.020), float)
        K.dome(b, 'laiton_bouton', q, (math.sin(a), 0, -math.cos(a)), 0.0085, 0.4, 8, 1, 0.05)
    p.bag('avant_bras_d', b, 45)
    B.main(p, gros=1.0, gant=None, tris=1150)
    thigh, boot, foot = B.jambes(p, 0.96, 'laine_rayee', haut=-0.085, revers=0.030, sangles=1, ampleur=0.012, amp=0.009, metal='metal_vieux', tris=(650, 700, 700))
    # Tête : visage rusé sous un haut-de-forme écrasé, foulard rouge sur le nez
    v = V.Visage(largeur=0.94, longueur=1.06, machoire=0.90, menton=1.00, pommettes=1.20, joues=-0.65, nez=1.14, nez_large=0.92, bosse=0.45, crochu=0.30, arcade=1.12, rides=0.70, froncement=0.45, ouvert=0.36, pente=0.10, tombe=0.22, poches=0.75, levres=0.75, oreilles=1.05, regard=(0.30, -0.02))
    p.put('tete', v.skin(tris=2900))
    eyes = L.Kitbag()
    v.eyes(eyes)
    v.lashes(eyes)
    p.bag('tete', eyes, 80)
    loc = Q.local(v)
    lo, hi = v.at(-0.115, -0.200, 0.150), v.at(0.115, 0.030, -0.140)
    lo, hi = np.minimum(lo, hi), np.maximum(lo, hi)
    shape = H.reprise(v.f, lo, hi, 0.0030 * STEP, 0.002)
    tip = v.f.front(0.0, v.at(0, -0.026, 0)[1])
    chin = v.f.front(0.0, v.at(0, -0.100, 0)[1])
    drop = tip * (1, 0, 1) + (0, chin[1], 0.012)
    for x, back, r in ((0.0, 0.0165, 0.0150), (0.017, 0.026, 0.0170), (0.034, 0.044, 0.0190), (0.050, 0.068, 0.0190)):   # la toile tendue du nez au menton
        shape.path([tip + (x, 0.004 - 0.30 * x, back), (tip + drop) / 2 + (x * 0.92, -0.10 * x, back), drop + (x * 0.80, 0.0, back + 0.002)], [r, r, r], 0.022, 12, both=x > 0)
    shape.path([v.at(0, -0.128, 0.030), v.at(0, -0.160, 0.020)], [0.066, 0.078], 0.03, 6)

    def scarf(q):   # du milieu du nez au cou
        x, y, f = loc(q)
        edge = -0.003 - 0.10 * np.clip(np.abs(x) - 0.006, 0, 0.030) + 0.30 * np.clip(np.abs(x) - 0.046, 0, 1)
        return (np.minimum(edge - y + 0.0015 * np.sin(x * 130), y + 0.165) / 0.0032).astype(F)

    def pli(q, n):
        x, y, f = loc(q)
        fan = L.step(0.012, 0.050, np.abs(x))   # droit devant, tiré vers la nuque sur les joues
        way = np.stack([np.sign(x) * fan, -1.0 + 1.35 * fan, fan * 0.9], 1)
        return 0.0052 * (H.plis(q, way.astype(F), 17, 0.16, 6) - 0.35) + 0.0008 * L.fbm(q, 60, 2, 4)
    rag, rf = H.couche(shape, scarf, 0.0052, 'foulard', 'drap_foulard', 1500, pli, band=0.02)
    p.put('tete', rag)
    b = L.Kitbag()
    P = np.zeros((6, 9, 3))   # la pointe du foulard sur la poitrine
    for i, t in enumerate(np.linspace(0, 1, 6)):
        for j, u in enumerate(np.linspace(-1, 1, 9)):
            half = 0.088 * (1 - t) ** 0.85 + 0.003
            x = u * half
            q = v.at(0, -0.128, 0.0)
            P[i, j] = (x, q[1] - 0.118 * t - 0.010 * (1 - u * u) * (1 - t), -0.098 - 0.050 * t ** 0.7 + 0.42 * abs(x) ** 1.35 * 2.0 - 0.006 * math.sin(3 * u * math.pi + 0.6) * (1 - 0.5 * t))
    H.coque(b, 'drap_foulard', P, 0.0050, L.unit(P * (1, 0, 1) - (0, 0, 0.05)))
    for s in (-1, 1):   # nœud et bouts dans la nuque
        q = v.at(0.0, -0.052, -0.118)
        L.tube(b, 'drap_foulard', [q, q + (s * 0.030, -0.030, 0.030), q + (s * 0.046, -0.085, 0.034), q + (s * 0.040, -0.128, 0.030)], [0.011, 0.016, 0.018, 0.004], 6, n=8, flat=0.35, up=(0, 0.2, 1.0))
    K.ball(b, 'drap_foulard', v.at(0.0, -0.052, -0.116), 0.017, rows=5, sides=8)
    hat = v.at(0, 0.066, 0.0)[1]
    axis, ring = haut_de_forme(b, 'feutre_noir', hat, seed=5)
    R1, R2 = np.array(ring(0.055, 1.0, 0.0045)), np.array(ring(0.225, 1.0, 0.0045))   # crêpe de deuil
    mid = (R1 + R2) / 2 + L.unit((R1 + R2) / 2 - axis(0.14)) * 0.0030
    band = np.stack([R2, mid, R1])
    H.coque(b, 'crepe', np.concatenate([band, band[:, :1]], 1), 0.0050, L.unit(np.concatenate([band, band[:, :1]], 1) - np.array([axis(0.225), axis(0.14), axis(0.055)])[:, None]))
    for x, long, seed in ((-0.030, 0.235, 2), (0.034, 0.290, 5)):   # ses deux pans dans le dos
        P = np.zeros((7, 4, 3))
        o = axis(0.10)
        for i, t in enumerate(np.linspace(0, 1, 7)):
            for j, u in enumerate(np.linspace(-1, 1, 4)):
                out = 0.128 + 0.080 * min(t / 0.30, 1) + 0.020 * t + 0.008 * math.sin(6 * t + seed)
                P[i, j] = (x + u * 0.020 * (1 + 0.5 * t) + 0.010 * math.sin(4 * t + seed), o[1] + 0.010 + 0.020 * math.sin(min(t / 0.30, 1) * math.pi) - long * max(t - 0.18, 0) / 0.82 - 0.014 * (t > 0.99) * (1 - abs(u)), o[2] + out)
        H.coque(b, 'crepe', P, 0.0040, np.tile([0, 0.25, 1.0], (7, 4, 1)))
    p.bag('tete', b, 45)
    f = L.Kitbag()
    for a, up, r, seed in ((0.95, 0.10, 0.031, 3), (1.42, 0.16, 0.024, 5), (0.62, 0.20, 0.021, 8)):   # roses fanées
        w = np.array([math.sin(a), 0.22, -math.cos(a)])
        o = axis(up)
        q = o + L.unit(w * (1, 0, 1)) * (0.112 if a > 0.8 else 0.116)
        X.rose(f, 'petale', q, w, r, seed)
        for s in (-1, 1):
            K.leaf(f, 'feuille_seche', q, L.unit(np.array([math.cos(a) * s, -0.35 * s, math.sin(a) * s])), w, 0.048, 0.024, 0.25, rnd, 0.1)
    p.bag('tete', f, 40, False)
    hair = L.Kitbag()
    for s in (-1, 1):   # mèches grasses, longues, sorties du chapeau
        for k in range(6):
            fz = 0.050 - 0.030 * k
            x = 0.070 + 0.010 * min(k, 3) - 0.004 * max(k - 3, 0) * 3
            long = rnd.uniform(0.150, 0.205) if k > 0 else 0.115
            line = [v.at(s * x, 0.074, fz), v.at(s * (x + 0.012), 0.030, fz - 0.002), v.at(s * (x + 0.013 + rnd.uniform(-0.004, 0.006)), 0.030 - long * 0.5, fz - 0.004), v.at(s * (x + 0.006 + rnd.uniform(-0.010, 0.010)), 0.030 - long, fz + rnd.uniform(-0.008, 0.008))]
            W.locks(hair, 'poil_meche', [line], 0.034 if k else 0.018, (s, 0, -0.3), sides=5, n=8)
    for k in range(5):   # la nuque
        x = -0.056 + 0.028 * k
        line = [v.at(x, 0.060, -0.112), v.at(x * 1.05, 0.000, -0.128), v.at(x * 1.1, -0.070, -0.124), v.at(x * 1.1 + rnd.uniform(-0.01, 0.01), -0.130, -0.118)]
        W.locks(hair, 'poil_meche', [line], 0.034, (0, 0, 1), sides=5, n=8)
    p.bag('tete', hair, 70, False)
    p.cache('peau_tete', lambda q: (q[:, 1] > hat + 0.012) & (np.hypot(q[:, 0] / 0.104, (q[:, 2] - 0.014) / 0.122) < 1.0))
    p.cache('peau_tete', lambda q: (rf.value(q) < -0.0034) & (loc(q)[1] < -0.020))
    # --- Peinture

    def terreux(t, q, c, h):
        """Terre de tombe étalée au front et sous les yeux."""
        n = L.pmap(lambda p_: L.fbm(p_, 26, 4, 3), t.P)
        return L.mix(c, (58, 44, 33), L.step(0.02, 0.42, n + 0.25 * L.step(0.02, 0.06, q[:, 1])) * 0.62), h

    def crasse(t, c):   # mains qui creusent
        n = L.pmap(lambda p_: L.fbm(p_, 34, 4, 9), t.P)
        return L.mix(c, L.mix((44, 33, 25), (84, 65, 48), np.clip(0.5 + n, 0, 1)), L.step(-0.30, 0.25, n) * 0.72)

    def rayures(t, c):
        a = np.arctan2(t.P[:, 0], -t.P[:, 2]) * 0.085
        return L.mix(c, c * 1.75 + 6, L.step(0.30, 0.20, np.abs(((a / 0.0155) % 1) - 0.5)) * 0.75)

    def col(t):   # envers du col : le rouge des bandits
        c, h = deuil(t, 5, mud=None)
        r, hr = ROUGE(t)
        on = H.envers(t)
        return L.mix(c, r, on), h * (1 - on) + hr * on

    def urne(t):
        return E.laiton(t, (46, 40, 30), (124, 104, 68), seed=4, verdigris=0.7)
    p.paint(laine_deuil=deuil, laine_volant=lambda t: deuil(t, 4, mud=None), laine_manche=lambda t: deuil(t, 7, mud=None, dust=0.35), laine_col=col, laine_revers=ROUGE, laine_rayee=lambda t: E.drap(t, (30, 29, 32), (74, 72, 76), 6, dirt=0.35, stripes=rayures, mud=(-0.25, -0.46)),
            drap_rouge=ROUGE, drap_foulard=lambda t: E.drap(t, (42, 10, 11), (98, 26, 23), 7, dirt=0.45, worn=0.6, dirt_color=(40, 25, 21)), feutre_noir=lambda t: deuil(t, 9, mud=None, dust=0.70),
            crepe=lambda t: E.drap(t, (16, 15, 18), (48, 45, 50), 8, dirt=0.3, weave=0.0034), toile_jute=toile_de_sac((62, 48, 32), (136, 112, 78), 5, center=(-0.02, 0.262), radius=0.105), cuir_ceinture=E.cuir((36, 25, 19), (84, 58, 41), width=0.050), cuir_sangle=E.cuir((34, 24, 19), (80, 56, 40), width=0.036, seed=4),
            cuir_botte=B.cuir_botte((30, 24, 21), (76, 60, 48), mud=(74, 56, 40), amount=1.0), cuir_semelle=E.cuir((24, 19, 17), (54, 40, 31)), corde=lambda t: M.cord(t, (76, 60, 40), (150, 126, 88), 0.0052), os_crane=lambda t: M.ossuary(t, (112, 96, 68), (190, 176, 142), 4, stain=(78, 60, 36)),
            metal_vieux=acier(0.55, 0.7, 7), metal_pelle=acier(0.55, 0.8, 9), metal_dore=lambda t: E.laiton(t, (76, 52, 22), (186, 140, 66), seed=3, verdigris=0.15), metal_medaillon=X.harnais('trefle', (76, 52, 24), (176, 132, 66), r=0.030, seed=2), metal_urne=urne, laiton_bouton=lambda t: E.laiton(t, (62, 44, 22), (150, 114, 60), seed=5, verdigris=0.5),
            perle=lambda t: (L.mix((120, 112, 104), (206, 200, 188), np.clip(0.5 + 0.6 * t.N[:, 1], 0, 1)), np.zeros(len(t), F)), bois_pelle=lambda t: M.bark(t, (56, 40, 26), (122, 90, 58), (34, 24, 17), 3, 60.0, 6.0, 0.25), cire=E.uni((176, 164, 134)), meche=E.uni((24, 20, 18)),
            lueur_follet=lambda t: (L.mix((26, 122, 40), (120, 226, 84), L.step(0.1, 0.95, -t.N[:, 2])), np.zeros(len(t), F)), main_nue=V.main_nue('pale', 5, dirt=1.0, dirt_color=(46, 34, 26), tattoo=crasse), chair_main=V.main_nue('pale', 5, dirt=1.0, dirt_color=(46, 34, 26), tattoo=crasse))
    p.tile(poil_meche=W.strands((18, 16, 16), (48, 43, 40), (92, 84, 78), 4, 14, wide=0.05, long=0.16), petale=T.Swatch(X.petale_tile((92, 76, 54), (176, 164, 138), (204, 194, 170), 3), 0.030, 0.026, 1.6, unit=True),
           feuille_seche=T.Swatch(M.leaf_tile((40, 34, 20), (88, 78, 46), (112, 100, 64), 5), 0.05, 0.025, 1.4, unit=True))
    B.peindre_tete(p, v, 'pale', (150, 158, 96), 0.75, seed=6, stubble=0.7, stubble_color=(60, 56, 56), brow=(30, 26, 26), brow_thick=1.25, dirt=0.75, eye_shadow=0.7, ruddy=0.7, extra=terreux)
    return p, pioche_fossoyeur()


def pioche_fossoyeur():
    """Outil de cimetière aiguisé en arme : fer de hache d'un côté, long bec de pioche de l'autre."""
    w = Perso('arme')
    b = L.Kitbag()
    way = [(0.0, -0.225, 0.010), (0.0, -0.120, 0.002), (0.0, 0.0, 0.0), (0.0, 0.200, 0.0), (0.0, 0.450, 0.003), (0.0, 0.700, 0.0), (0.0, 0.885, 0.0)]
    L.tube(b, 'bois_manche', way, [0.0215, 0.0180, 0.0165, 0.0165, 0.0175, 0.0190, 0.0200], 9, n=20)
    R.poignee(b, 'cuir_prise', -0.140, 0.125, 0.0180, 13, 8, 0.0016)
    fer_hache(b, 'metal_hache', [(-0.034, 0.700, 0.818), (0.024, 0.700, 0.818), (0.055, 0.712, 0.806), (0.110, 0.704, 0.812), (0.170, 0.672, 0.842), (0.225, 0.628, 0.878), (0.268, 0.592, 0.906), (0.290, 0.578, 0.916)], (0.050, 0.046, 0.024, 0.016, 0.012, 0.008, 0.0012), 0.024, cols=13, nicks=((4, 0.007), (9, 0.004)))
    L.tube(b, 'metal_bec', [(0, 0.760, 0.020), (0, 0.772, 0.090), (0, 0.766, 0.180), (0, 0.732, 0.262), (0, 0.690, 0.318)], [0.0260, 0.0205, 0.0165, 0.0110, 0.0012], 6, n=14, up=(0, 1, 0))
    for y in (0.688, 0.828):
        K.closed_tube(b, 'metal_bec', [(0.0245 * math.sin(a), y, 0.0245 * math.cos(a)) for a in np.arange(10) / 10 * math.tau], 0.0060, 5)
    for s in (-1, 1):   # attelles de fer rivetées le long du manche
        L.tube(b, 'metal_bec', [(s * 0.0185, 0.690, 0), (s * 0.0185, 0.560, 0), (s * 0.0180, 0.470, 0)], [0.0075, 0.0070, 0.0030], 4, n=5, flat=0.42, up=(1, 0, 0))
        for y in (0.530, 0.620):
            K.dome(b, 'metal_bec', (s * 0.0205, y, 0), (s, 0, 0), 0.0055, 0.6, 6, 1)
    # Petite croix de grille de cimetière au bout du manche
    L.tube(b, 'metal_bec', [(0, 0.880, 0), (0, 0.950, 0), (0, 1.000, 0)], [0.0130, 0.0075, 0.0070], 6, n=5)
    L.tube(b, 'metal_bec', [(0, 0.956, -0.036), (0, 0.956, 0.036)], [0.0070, 0.0070], 6, n=3)
    for q in ((0, 1.006, 0), (0, 0.956, -0.042), (0, 0.956, 0.042)):
        K.ball(b, 'metal_bec', q, 0.0098, rows=5, sides=7)
    for k, y in enumerate((0.640, 0.648, 0.656)):   # lambeau de linceul noué
        K.closed_tube(b, 'linceul', [(0.0225 * math.sin(a), y + 0.004 * math.sin(a + 2 * k), 0.0225 * math.cos(a)) for a in np.arange(10) / 10 * math.tau], 0.0058, 5)
    for x, long, seed in ((-0.014, 0.215, 1), (0.016, 0.155, 4)):
        P = np.array([[(x + u * 0.017 * (1 + 0.4 * t) + 0.012 * math.sin(5 * t + seed), 0.648 - 0.030 * t + 0.010 * math.sin(7 * t + seed), -0.020 - long * t - 0.016 * (t > 0.99) * (1 - abs(u) * 2)) for u in np.linspace(-1, 1, 4)] for t in np.linspace(0, 1, 7)])
        H.coque(b, 'linceul', P, 0.0036, np.tile([0, 1.0, 0], (7, 4, 1)))
    w.bag('arme', b, 42)
    w.paint(cuir_prise=E.cuir((34, 26, 22), (82, 62, 48), seed=3), metal_hache=hache(rust=0.40, seed=4, dark=(28, 28, 31)), metal_bec=acier(0.45, 0.85, 6), bois_manche=lambda t: M.bark(t, (44, 32, 23), (106, 78, 52), (28, 20, 15), 5, 62.0, 6.0, 0.25),
            linceul=lambda t: E.drap(t, (92, 84, 70), (172, 162, 140), 4, dirt=0.6, worn=0.4, dirt_color=(70, 54, 40)))
    return w


# --- 14.3 : l'échappé du gibet ----------------------------------------------------------------

def graffiti(t, c):
    """Sur son sac : un gibet au charbon, le pendu biffé de rouge ; dans le dos, les jours comptés."""
    x, y, z = t.P.T
    wob = 0.0022 * L.pmap(lambda p: L.fbm(p, 40, 2, 7), t.P)
    q = np.stack([x + wob + 0.046 * (z < 0), y + 0.8 * wob, x * 0], 1).astype(F)
    rub = L.step(-0.35, 0.10, L.pmap(lambda p: L.fbm(p, 150, 2, 3), t.P))
    line = lambda pts, w: E.trait(q, [(a, b, 0) for a, b in pts], w * 1.3, 0.0016)
    draw = np.max([line([(-0.120, 1.000), (-0.034, 1.003)], 0.0085), line([(-0.092, 1.000), (-0.095, 1.196)], 0.0085), line([(-0.100, 1.192), (0.046, 1.186)], 0.0080), line([(-0.093, 1.150), (-0.052, 1.189)], 0.0060),
                   line([(0.036, 1.187), (0.037, 1.158)], 0.0040), line([(0.037, 1.126), (0.038, 1.078)], 0.0062), line([(0.038, 1.080), (0.022, 1.044)], 0.0056), line([(0.038, 1.080), (0.056, 1.046)], 0.0056), line([(0.037, 1.112), (0.016, 1.090)], 0.0050), line([(0.037, 1.112), (0.060, 1.092)], 0.0050),
                   np.exp(-(((np.hypot(q[:, 0] - 0.037, q[:, 1] - 1.142) - 0.0135) / 0.0030) ** 2))], 0)
    c = L.mix(c, (24, 21, 20), draw * rub * 0.88 * (z < -0.03))
    cross = np.maximum(line([(-0.010, 1.176), (0.088, 1.040)], 0.0125), line([(0.086, 1.170), (-0.006, 1.034)], 0.0120))
    c = L.mix(c, (116, 24, 20), cross * L.step(-0.45, 0.0, L.pmap(lambda p: L.fbm(p, 110, 2, 5), t.P)) * 0.90 * (z < -0.03))
    marks = np.zeros(len(t), F)
    for r in range(3):
        for g in range(3):
            x0, y0 = -0.118 + 0.088 * g, 1.215 - 0.066 * r
            for k in range(4):
                marks = np.maximum(marks, line([(x0 + 0.014 * k, y0), (x0 + 0.014 * k + 0.002, y0 - 0.040)], 0.0048))
            if r * 3 + g < 7:
                marks = np.maximum(marks, line([(x0 - 0.008, y0 - 0.032), (x0 + 0.050, y0 - 0.008)], 0.0048))
    return L.mix(c, (28, 24, 22), marks * rub * 0.85 * (z > 0.03))


def noeud_coulant(bag, mat, field, r=0.0118):
    """Corde de pendu encore au cou : la boucle posée sur les épaules, le nœud à sept tours, le bout
    tranché qui s'effiloche."""
    P = []
    for a in np.linspace(0.66, math.tau + 0.34, 26):   # part du nœud, fait le tour du cou, y revient
        front = max(math.cos(a), 0) ** 1.5
        x, z = (0.122 + 0.006 * math.sin(3 * a)) * math.sin(a), 0.014 - (0.112 + 0.026 * front) * math.cos(a)
        q = field.top(x, z)
        n = L.unit(field.normal(np.array([q]), 0.02)[0].astype(float))
        P.append(np.asarray(q, float) + n * r * 0.9)
    P = K.smooth_line(np.array(P), 2, False)
    a = np.asarray(field.front(0.070, 1.378), float) + (0, 0, -0.026)
    b = np.asarray(field.front(0.086, 1.246), float) + (0, 0, -0.030)
    K.rope(bag, mat, [a + (0.004, -0.02, 0), *P, a + (-0.004, -0.02, 0)], r, 70, sides=6)
    d = L.unit(b - a)
    u = L.unit(np.cross(d, (0, 0, 1.0)))
    w = np.cross(u, d)
    turns = 7
    ang = np.linspace(0, turns * math.tau, turns * 11)
    s = np.linspace(0.02, 0.98, len(ang))
    K.rope(bag, mat, a + (b - a) * s[:, None] + (u * np.cos(ang)[:, None] + w * np.sin(ang)[:, None]) * r * 1.62, r * 0.90, len(ang), sides=6)
    e = b + np.array([0.004, -0.085, 0.004])
    K.rope(bag, mat, [a, b, (b + e) / 2 + (0.006, 0, -0.004), e], r, 14, sides=6)
    rnd = random.Random(4)
    for k in range(7):
        t = L.unit(np.array([rnd.uniform(-0.6, 0.6), -1.0, rnd.uniform(-0.5, 0.3)]))
        o = e + np.array([rnd.uniform(-1, 1), 0, rnd.uniform(-1, 1)]) * r * 0.5
        L.tube(bag, mat, [o + (0, 0.010, 0), o + t * 0.022, o + t * rnd.uniform(0.036, 0.054)], [0.0042, 0.0034, 0.0006], 4, n=4)


def trois():
    fresh()
    regime(0.75)
    p = Perso('corps')
    rnd = random.Random(31)
    body = C.tronc(carrure=1.12, poitrine=1.10, taille=1.08, ventre=0.25, voute=0.42)
    flesh = C.muscles_torse(body.copy())
    flesh.push(lambda q, n: 0.0010 * L.fbm(q, 26, 3, 2))
    arm = C.muscles_bras(C.bras(1.18, room=0.03), 1.18)
    arm.push(lambda q, n: 0.0010 * L.fbm(q, 24, 3, 4))
    p.tout = J.coudre(flesh, arm)
    J.buste(p, p.tout, 'poitrine', 'chair_torse', 1900, lambda q: np.where(q[:, 1] > 1.20, 0.4, 1.0), cut=1.205)
    J.manche(p, p.tout, 'bras_nu_d', 'chair_bras', 1100)
    # Sac de condamné sans manches, déchiré
    gown = B.jupe(p.tout.corps(), 0.95, 0.570, (0.212, 0.182), (0.272, 0.246), 8, 0.015, 3, slit=0.0, jag=0.055)
    robe_ = B.jupe(flesh.copy(), 0.95, 0.570, (0.212, 0.182), (0.272, 0.246), 8, 0.015, 3, slit=0.0, jag=0.055)

    def cloth(q):
        neck = np.where(q[:, 1] > 1.28, (np.hypot(q[:, 0] / 0.172, (q[:, 2] - 0.012) / 0.142) - 1) * 0.15, 1.0)
        tear = np.where(q[:, 2] < 0, np.abs(q[:, 0] - 0.030) - 0.075 * np.clip((q[:, 1] - 1.215) / 0.17, 0, 1), 1.0)
        edge = np.minimum(np.minimum(neck, tear), np.minimum(0.246 - np.abs(q[:, 0]), q[:, 1] - 0.906))
        return ((edge + 0.011 * L.fbm(q, 26, 2, 4) * (q[:, 1] > 1.0)) / 0.0050).astype(F)
    crease = B.froisse((0.15, -1, 0.1), 0.0065, 7, 3)
    sf = J.couche(p, p.tout, cloth, 0.011, 'sac_haut', ('toile_sac', 'toile_sac_bras'), (1500, 260), crease, lo=(-0.34, 0.88, -0.34), hi=(0.34, 1.56, 0.34), base=gown, flanc=True)
    _, robe = H.couche(robe_, None, 0.011, 'x', 'x', 1, crease, mesh=False)
    B.haut_bas(p, robe, 'sac', 'toile_sac', (10, 1300), weight=sous(0.570, 0.256), haut=False)
    top = H.union(flesh, sf)
    bag = L.Kitbag()
    noeud_coulant(bag, 'corde_gibet', top)
    # Le carcan : une moitié de la planche, brisée, encore sur la nuque
    f = L.Field(L.ticks(-0.350, 0.350, 0.0040 * STEP), L.ticks(-0.040, 0.040, 0.0030 * STEP), L.ticks(-0.130, 0.130, 0.0040 * STEP))
    f.box((0.010, 0, 0), (0.315, 0.0205, 0.104), 0.006)
    f.path([(0, -0.06, -0.106), (0, 0.06, -0.106)], [0.094, 0.094], 0.004, 4, 'cut')
    for s in (-1, 1):
        f.path([(s * 0.222, -0.06, -0.110), (s * 0.222, 0.06, -0.110)], [0.038, 0.038], 0.004, 4, 'cut')
    f.shape(lambda X, Y, Z: X + 0.262 + 0.020 * np.sin(Z * 150 + Y * 60) + 0.012 * np.sin(Z * 420 + 2 + Y * 130), (-0.36, -0.05, -0.14), (-0.18, 0.05, 0.14), 0.002, 'keep')
    for k, (z, w) in enumerate(((-0.030, 0.0022), (0.044, 0.0030), (0.071, 0.0018))):   # fentes du bois
        f.stroke([(-0.33, 0.021, z), (-0.12, 0.021, z + 0.008), (0.05 + 0.05 * k, 0.021, z + 0.003)], 0.007, 0.010 + w, 0.0, 0.2, 20, 0.002, k)
    f.push(lambda q, n: 0.0016 * L.fbm(q * F([0.25, 1, 1]), 60, 3, 5))
    plank = f.object('planche_carcan', 'bois_carcan', 800, tidy=False)
    turn_, at = L.turn(0.20, 0.0, -0.05), np.array([0.0, 1.507, 0.112])
    L.place(plank, at, matrix=turn_)
    p.put('torse', plank)
    put = lambda q: at + np.asarray(q, float) @ turn_.T
    for x, w in ((0.128, 0.032), (0.290, 0.036)):
        loop = [(x, y, z) for y, z in ((-0.0225, -0.106), (0.0, -0.107), (0.0225, -0.106), (0.0228, -0.035), (0.0228, 0.035), (0.0225, 0.106), (0.0, 0.107), (-0.0225, 0.106), (-0.0228, 0.035), (-0.0228, -0.035))]
        R.cercle(bag, 'metal_fers', [put(q) for q in loop], w, 0.0050, turn_ @ np.array([1.0, 0, 0]))
        for z in (-0.075, 0.075):
            K.dome(bag, 'metal_fers', put((x, 0.0275, z)), turn_ @ np.array([0, 1.0, 0]), 0.0085, 0.55, 8, 2)
    ring_ = put((0.128, 0.004, -0.122))
    X.anneau(bag, 'metal_fers', ring_, 0.017, 0.0052, (1.0, 0, 0), 10, 5)
    P = [ring_ + (0, -0.012, -0.006)] + [np.asarray(top.front(x, y), float) + (0, 0, -0.016) for x, y in ((0.140, 1.420), (0.150, 1.360), (0.146, 1.300), (0.152, 1.232))]
    K.chain(bag, 'metal_fers', P, 0.036, 0.0056, None, 9, 5)
    p.bag('torse', bag, 48)
    # Corde en ceinture, chiffon rouge, boulet et fer à marquer encore rouge
    low = L.Kitbag()
    for k, y in enumerate((0.956, 0.934)):
        q = K.ring(robe, y, 40, tilt=0.004 * (-1) ** k)
        n = L.unit((q - np.array([0, 0, 0.004])) * (1, 0, 1))
        K.rope(low, 'corde', np.concatenate([q + n * 0.008, q[:1] + n[:1] * 0.008]), 0.0112, 84, sides=6)
    c = np.asarray(robe.front(-0.045, 0.945), float) + (0, 0, -0.018)
    K.ball(low, 'corde', c, 0.021, rows=5, sides=8, squash=0.85)
    for s, long in ((-1, 0.155), (1, 0.205)):
        e = [c, c + (s * 0.016, -0.050, -0.010)] + [np.asarray(robe.front(-0.045 + s * (0.020 + 0.05 * t), 0.945 - long * t), float) + (0, 0, -0.012) for t in (0.6, 1.0)]
        K.rope(low, 'corde', e, 0.0092, 16, sides=5)
        K.ball(low, 'corde', e[-1], 0.0135, rows=4, sides=7)
    for x, long, seed in ((0.18, 0.250, 4), (0.36, 0.335, 9)):
        H.pan(low, 'drap_rouge', robe, x, 0.930, 0.930 - long, 0.075, 0.018, 0.022, 8, 4, 0.005, 0.010, 0.85, 0.050, seed)
    a = -1.22   # le boulet, décroché de sa cheville, pend à la hanche gauche
    n = np.array([math.sin(a), 0, -math.cos(a)])
    hip = np.asarray(robe.around(0.930, a), float)
    ball = np.asarray(robe.around(0.775, a), float) * (1, 0, 1) + (0, 0.775, 0) + n * 0.056
    K.ball(low, 'metal_boulet', ball, 0.063, rows=9, sides=14)
    X.anneau(low, 'metal_fers', ball + (0, 0.074, 0), 0.0165, 0.0050, L.unit(np.array([n[2], 0, -n[0]])), 10, 5)
    K.chain(low, 'metal_fers', [ball + (0, 0.084, 0), hip + n * 0.034 - (0, 0.020, 0), hip + n * 0.022 + (0, 0.018, 0)], 0.036, 0.0056, None, 9, 5)
    a = 0.80
    n = np.array([math.sin(a), 0, -math.cos(a)])
    t0, t1 = np.asarray(robe.around(1.000, a), float) + n * 0.022, np.asarray(robe.around(0.600, a * 1.05), float) + n * 0.040
    way = L.unit(t1 - t0)
    L.tube(low, 'metal_tige', [t0 - way * 0.075, t0, (t0 + t1) / 2, t1], [0.0070, 0.0070, 0.0070, 0.0075], 6, n=9)
    L.tube(low, 'bois_carcan', [t0 - way * 0.150, t0 - way * 0.110, t0 - way * 0.060], [0.0125, 0.0145, 0.0120], 7, n=5)
    u = L.unit(np.cross(way, n))
    L.tube(low, 'lueur_tige', [t1 - way * 0.004, t1 + way * 0.030], [0.0080, 0.0085], 6)
    L.tube(low, 'lueur_fer', [t1 + way * 0.026 - u * 0.034, t1 + way * 0.092, t1 + way * 0.026 + u * 0.034], [0.0092, 0.0098, 0.0092], 5, n=9)
    L.tube(low, 'lueur_fer', [t1 + way * 0.028 - u * 0.036, t1 + way * 0.028 + u * 0.036], [0.0075, 0.0075], 5, n=3)
    p.bag('bassin', low, 48)
    # Bras nus, brassards rouges (noués sous l'aisselle, d'un seul tenant : ils montent avec le bras), fers
    # aux poignets et leurs maillons rompus
    b = L.Kitbag()
    H.fut(b, 'boucle_brassard', arm, (-0.138, -0.154, -0.172, -0.188), 18, 0.0055, (0, 0), 0.006, rim=0.0)
    q = np.asarray(H._around(arm, -0.163, 1.35, (0, 0), 0.014), float)
    K.ball(b, 'boucle_brassard', q, 0.0135, rows=4, sides=7)
    for k, (dz, long) in enumerate(((-0.014, 0.085), (0.012, 0.110))):
        P = np.array([[q + np.array([0.006 + 0.010 * t, -long * t, dz * (1 + 1.6 * t) + v * 0.012 * (0.6 + 0.6 * t)]) for v in (-1, 0, 1)] for t in (0.0, 0.35, 0.7, 1.0)])
        H.coque(b, 'boucle_brassard', P, 0.0045, np.tile([1.0, 0, 0], (4, 3, 1)))
    p.bag('bras_d', b, 48)
    fore = B.avant_bras_nu(p, gros=1.12, tris=620, mat='chair_avant')
    b = L.Kitbag()
    H.fut(b, 'metal_fers', fore, (-0.128, -0.142, -0.160, -0.174), 18, 0.0085, (0, -0.014), 0.0075, rim=0.0036)
    e = np.asarray(H._around(fore, -0.151, 1.75, (0, -0.014), 0.018), float)
    X.anneau(b, 'metal_fers', e + (0.008, 0, 0), 0.0135, 0.0046, (0, 1.0, 0), 9, 5)
    K.chain(b, 'metal_fers', [e + (0.018, -0.002, 0.004), e + (0.026, -0.042, 0.026), e + (0.022, -0.082, 0.044)], 0.031, 0.0048, None, 9, 4)
    p.bag('avant_bras_d', b, 48)
    B.main(p, gros=1.10, gant=None, tris=1100, mat='chair_main')
    # Jambes : braies rayées, pieds bandés de chiffons, fers aux chevilles
    thigh, boot, foot = B.jambes(p, 1.08, 'toile_rayee', botte='bande_pied', haut=-0.165, revers=0.0, sangles=0, ampleur=0.014, amp=0.011, tris=(700, 620, 700))
    b = L.Kitbag()
    H.fut(b, 'metal_fers', boot, (-0.262, -0.276, -0.294, -0.306), 18, 0.0070, (0, 0.010), 0.0075, rim=0.0036)
    e = np.asarray(H._around(boot, -0.284, 2.2, (0, 0.010), 0.018), float)
    K.chain(b, 'metal_fers', [e, e + (0.012, -0.030, 0.012), e + (0.018, -0.062, 0.020), e + (0.030, -0.092, 0.028)], 0.031, 0.0048, None, 9, 4)
    p.bag('tibia_d', b, 48)
    # Tête : brute au crâne rasé, nez cassé, marquée au fer sur le front
    v = V.Visage(largeur=1.07, longueur=0.99, machoire=1.20, menton=1.14, galoche=0.25, pommettes=1.08, joues=-0.05, arcade=1.45, front=0.25, nez=1.02, nez_large=1.16, bosse=0.60, casse=0.70, rides=0.85, froncement=1.0, oeil=0.93, ouvert=0.38, tombe=0.18, levres=0.92, sourire=-0.45, oreilles=1.12, cou=1.26, poches=0.65)
    p.put('tete', v.skin(tris=5200))
    eyes = L.Kitbag()
    v.eyes(eyes)
    v.lashes(eyes)
    p.bag('tete', eyes, 80)
    # --- Peinture

    def marque(t, q, c, h):
        """V de voleur au fer rouge sur le front, œil au beurre noir."""
        x, y = q[:, 0], q[:, 1]
        front = L.step(-0.01, 0.02, q[:, 2])
        w = 0.0012 * L.pmap(lambda p_: L.fbm(p_, 60, 2, 3), t.P)
        k = np.stack([x + w, y + w, x * 0], 1).astype(F)
        shape = lambda wide, soft: np.maximum(E.trait(k, [(-0.026, 0.088, 0), (-0.005, 0.044, 0)], wide, soft), E.trait(k, [(0.016, 0.088, 0), (-0.005, 0.044, 0)], wide, soft)) * front
        letter, halo = shape(0.0072, 0.0014), shape(0.019, 0.006)
        c = L.mix(c, (150, 62, 50), halo * 0.40)
        c = L.mix(c, (92, 26, 24), letter * 0.85)
        bruise = np.exp(-(((x + 0.032) / 0.024) ** 2 + ((y + 0.004) / 0.020) ** 2)) * front
        c = L.mix(c, (72, 38, 62), bruise * 0.55)
        return c, h - 0.0011 * letter + 0.0008 * halo * (1 - letter)

    def tatouage(t, c):   # bâtons comptés à l'encre
        q = np.stack([t.P[:, 2], t.P[:, 1], t.P[:, 0] * 0], 1).astype(F)
        on = np.zeros(len(t), F)
        for k in range(4):
            on = np.maximum(on, E.trait(q, [(-0.024 + 0.013 * k, -0.048, 0), (-0.023 + 0.013 * k, -0.086, 0)], 0.0044, 0.0014))
        on = np.maximum(on, E.trait(q, [(-0.034, -0.080, 0), (0.026, -0.054, 0)], 0.0044, 0.0014))
        return L.mix(c, (38, 46, 62), on * (t.P[:, 0] > 0.02) * 0.75)

    def clair(paint, least=0.62):   # l'ombre cuite sous le bras baissé ferait une tache noire quand il le lève
        def lit(t):
            c, h = paint(t)
            return c * np.maximum(least / (1 - 0.72 * (1 - np.clip(t.O, 0, 1) ** 1.2)), 1)[:, None], h
        return lit

    def bandes(t, c):   # rayures de bagnard délavées
        y = t.P[:, 1] + 0.004 * L.pmap(lambda p_: L.fbm(p_, 14, 2, 4), t.P)
        return L.mix(c, (52, 50, 54), L.step(0.20, 0.27, np.abs(((y / 0.058) % 1) - 0.5)) * 0.72)
    skin = dict(dirt=0.7, dirt_color=(56, 42, 32))
    sac = toile_de_sac((84, 67, 53), (154, 131, 106), 5, mud=(0.78, 0.60), extra=graffiti)
    p.paint(chair_torse=V.main_nue('halee', 4, hairy=0.5, **skin), chair_bras=clair(V.main_nue('halee', 5, hairy=0.2, tattoo=tatouage, **skin)), chair_avant=V.main_nue('halee', 6, hairy=0.6, **skin), chair_main=V.main_nue('halee', 7, **skin),
            toile_sac=sac, drap_rouge=ROUGE, boucle_brassard=ROUGE, corde=lambda t: M.cord(t, (76, 60, 40), (150, 126, 88), 0.0105), corde_gibet=lambda t: M.cord(t, (100, 74, 50), (184, 148, 106), 0.0118),
            toile_rayee=lambda t: E.drap(t, (92, 84, 70), (156, 146, 124), 6, dirt=0.55, stripes=bandes, mud=(-0.26, -0.44), dirt_color=(60, 47, 36)), bande_pied=bandelettes((62, 50, 36), (134, 116, 88), 0.030, 5, mud=(-0.24, -0.42)), cuir_semelle=E.cuir((26, 20, 17), (58, 42, 32)),
            metal_fers=acier(0.60, 0.70, 7), metal_boulet=acier(0.45, 0.75, 4, dark=(18, 18, 20), light=(72, 72, 78)), metal_tige=acier(0.30, 0.7, 9), bois_carcan=lambda t: M.timber(t, (66, 51, 39), (118, 96, 74), 5, axis=0, rings=46.0, crack=0.7),
            lueur_fer=lambda t: (L.mix((186, 40, 6), (244, 116, 30), L.step(-0.2, 0.9, np.abs(t.N[:, 2]))), np.zeros(len(t), F)), lueur_tige=lambda t: (np.zeros((len(t), 3), F) + F([150, 30, 8]), np.zeros(len(t), F)))
    B.peindre_tete(p, v, 'halee', (140, 158, 168), 0.7, seed=8, stubble=0.95, stubble_color=(62, 54, 50), brow=(52, 38, 28), brow_thick=1.5, dirt=0.60, ruddy=0.95, extra=marque,
                   scars=[([(-0.030, 0.052, 0.09), (-0.036, 0.024, 0.09), (-0.034, -0.004, 0.085), (-0.040, -0.024, 0.082)], 0.0030), ([(0.010, 0.098, 0.07), (0.030, 0.090, 0.07), (0.052, 0.094, 0.05)], 0.0028), ([(0.012, -0.060, 0.10), (0.018, -0.078, 0.10)], 0.0024)])
    return p, hache_bourreau()


def hache_bourreau():
    """Hache volée au bourreau : grand croissant ébréché, manche noirci, un bout de chaîne autour."""
    w = Perso('arme')
    b = L.Kitbag()
    way = [(0.0, -0.230, 0.004), (0.0, -0.120, 0.0), (0.0, 0.0, 0.0), (0.002, 0.250, -0.002), (0.0, 0.500, 0.002), (0.0, 0.720, 0.0), (0.0, 0.910, 0.0)]
    L.tube(b, 'bois_manche', way, [0.0230, 0.0190, 0.0180, 0.0185, 0.0190, 0.0200, 0.0205], 8, n=20)
    R.poignee(b, 'cuir_prise', -0.150, 0.130, 0.0195, 12, 8, 0.0020)
    fer_hache(b, 'metal_hache', [(-0.058, 0.690, 0.800), (-0.026, 0.682, 0.808), (0.028, 0.682, 0.808), (0.062, 0.678, 0.814), (0.110, 0.640, 0.838), (0.165, 0.574, 0.876), (0.222, 0.496, 0.914), (0.268, 0.436, 0.942), (0.288, 0.418, 0.952)], (0.060, 0.056, 0.030, 0.017, 0.012, 0.008, 0.0012), 0.032, cols=17, nicks=((4, 0.011), (9, 0.007), (12, 0.013)))
    for y in (0.668, 0.822):
        R.cercle(b, 'metal_fers', [(0.0215 * math.sin(a), y, 0.0215 * math.cos(a)) for a in np.arange(12) / 12 * math.tau], 0.018, 0.0050)
    K.spike(b, 'metal_fers', (0, 0.908, 0), (0, 1, 0), 0.0145, 0.070, 6)
    for s in (-1, 1):
        for y in (0.705, 0.745, 0.785):
            K.dome(b, 'metal_fers', (s * 0.0285, y, 0.004), (s, 0, 0), 0.0080, 0.55, 7, 1)
    turns = np.linspace(0, 2.6 * math.tau, 30)
    P = np.stack([0.0275 * np.cos(turns), 0.470 + 0.058 * turns / math.tau, 0.0275 * np.sin(turns)], 1)
    K.chain(b, 'metal_fers', np.concatenate([[P[0] + (0.010, -0.018, -0.090), P[0] + (0.008, -0.006, -0.045)], P]), 0.031, 0.0046, None, 8, 4)
    w.bag('arme', b, 42)
    w.paint(cuir_prise=E.cuir((36, 26, 20), (88, 62, 44), seed=3), metal_hache=hache(rust=0.50, seed=6, dark=(24, 24, 27), light=(92, 92, 98)), metal_fers=acier(0.55, 0.75, 7), bois_manche=lambda t: M.bark(t, (38, 28, 21), (92, 68, 46), (24, 18, 14), 7, 56.0, 5.0, 0.3))
    return w


if __name__ == '__main__':
    B.finir(*{1: un, 2: deux, 3: trois}[CHOICE]())
