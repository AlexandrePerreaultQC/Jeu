"""Attirail : petits objets posés sur les personnages (grelots, fers, médailles, bourses, paniers,
bougies, crânes, coquillages…). Chacun est modelé face à -z, accroché par son origine, puis posé
avec un repère : repere(normale, haut)."""
import math
import random

import numpy as np

import armures as R
import habits as H
import opus_atours as K
import opus_lib as L
import opus_matieres as M

F = np.float32
TAU = math.tau


def repere(normal, up=(0, 1, 0)):
    """Matrice qui tourne un objet modelé face à -z (haut +y) vers une normale."""
    n = L.unit(np.asarray(normal, float))
    u = np.asarray(up, float)
    u = L.unit(u - n * (u @ n))
    return np.stack([np.cross(u, -n), u, -n], 1)


def pose(bag, at, normal=(0, 0, -1), up=(0, 1, 0), scale=1.0):
    """Sac d'appoint : on y modèle l'objet face à -z, puis on appelle la fonction rendue pour le poser."""
    sub = L.Kitbag()
    return sub, lambda: H.fusionne(bag, sub, at, repere(normal, up), scale)


def frange(bag, mat, field, line, length, gap, way=None, closed=False, **more):
    """K.fringe dont la direction suit la ligne : way, une direction par point de la ligne."""
    line = np.asarray(line, float)
    if way is not None and np.ndim(way) == 2:
        W_ = np.asarray(way, float)
        full = np.vstack([line, line[:1]]) if closed else line
        W_ = np.vstack([W_, W_[:1]]) if closed else W_
        s = L.arc_length(full)
        n = max(int(round(float(s[-1]) / gap)), 2)
        n = n + n % 2 if closed else n + 1
        q = np.arange(n) / n * s[-1] if closed else np.linspace(0, s[-1], n)
        way = np.stack([np.interp(q, s, W_[:, k]) for k in range(3)], 1)
    K.fringe(bag, mat, field, line, length, gap, way=way, closed=closed, **more)


def anneau(bag, mat, at, r, wire, axis=(0, 0, 1), n=12, sides=5):
    a = np.arange(n) / n * TAU
    w = L.unit(np.asarray(axis, float))
    u = L.unit(np.cross(w, [0.3, 0.9, 0.31]))
    v = np.cross(w, u)
    K.closed_tube(bag, mat, [np.asarray(at, float) + (u * math.cos(b) + v * math.sin(b)) * r for b in a], wire, sides, w)


def grelot(bag, mat, at, r=0.014, noir='noir_fente'):
    """Grelot rond, sa ceinture et sa fente ; at : le haut, il pend vers -y."""
    c = np.asarray(at, float) - (0, r * 1.25, 0)
    K.ball(bag, mat, c, r, rows=6, sides=9)
    K.closed_tube(bag, mat, [c + (r * 1.04 * math.sin(a), -r * 0.05, r * 1.04 * math.cos(a)) for a in np.arange(10) / 10 * TAU], r * 0.13, 4, (0, 1, 0))
    anneau(bag, mat, c + (0, r * 1.12, 0), r * 0.26, r * 0.10, (1, 0, 0), 7, 4)
    L.tube(bag, noir, [c + (0, r * (-0.30 - 0.72 * math.sin(q)), r * 1.0 * math.cos(q)) for q in np.linspace(0.5, math.pi - 0.5, 6)], r * 0.14, 4)


def cloche(bag, mat, at, r=0.030, high=0.060, battant=None):
    """Clarine de tôle : gorge, ventre, bord, anse et battant."""
    c = np.asarray(at, float) - (0, 0.012 + high * 0.08, 0)
    R.tourne(bag, mat, [(0.0, 0.0), (r * 0.42, -0.002), (r * 0.62, -high * 0.14), (r * 0.74, -high * 0.55), (r * 0.94, -high * 0.90), (r * 1.06, -high)], 14, c, 1.0, 0.82, 0.003)
    anneau(bag, mat, c + (0, 0.007, 0), 0.0085, 0.0026, (0, 0, 1), 8, 4)
    K.ball(bag, battant or mat, c - (0, high * 1.02, 0), r * 0.26, rows=4, sides=7)


def fer_cheval(bag, mat, at, normal, up=(0, 1, 0), size=0.105, r=0.0075):
    """Fer à cheval suspendu par son arceau (branches en bas), avec ses trous d'étampure."""
    s, done = pose(bag, at, normal, up)
    P = [(0.36 * math.sin(a) * size * (1 + 0.10 * math.cos(a)), (0.42 * math.cos(a) - 0.42) * size, 0) for a in np.linspace(-2.45, 2.45, 17)]
    L.tube(s, mat, P, [r * (1.15 - 0.35 * abs(q) ** 3) * 1.5 for q in np.linspace(-1, 1, 17)], 6, flat=0.34, up=(0, 0, -1))
    for a in (-1.9, -1.35, -0.8, 0.8, 1.35, 1.9):
        K.dome(s, 'noir_fente', (0.36 * math.sin(a) * size * (1 + 0.10 * math.cos(a)), (0.42 * math.cos(a) - 0.42) * size, -r * 0.42), (0, 0, -1), r * 0.24, 0.35, 5, 1)
    done()


def medaille(bag, mat, at, normal, r=0.026, up=(0, 1, 0), sides=18):
    """Médaillon de harnais, suspendu ; S : du centre (0) au bord (r), V : le tour (0 à 1)."""
    s, done = pose(bag, at, normal, up)
    a = np.arange(sides) / sides * TAU
    prof = ((0.02, 0.0052), (0.40, 0.0050), (0.76, 0.0030), (0.84, 0.0046), (1.0, 0.0034), (1.02, -0.0010), (0.5, -0.0016))
    G = np.array([[(r * q * math.sin(b), r * q * math.cos(b) - r * 1.14, -z) for b in a] for q, z in prof])
    bag_s = np.array([q for q, _ in prof]) * r
    s.grid(mat, G, bag_s, np.linspace(0, 1, sides + 1), closed=True)
    anneau(s, mat, (0, -r * 0.02, -0.001), r * 0.20, r * 0.075, (0, 0, 1), 7, 4)
    done()


def houppe(bag, mat, tete, at, long=0.075, r=0.013, sides=12, seed=1):
    """Houppe de laine : une tête serrée par un lien, puis des brins qui s'évasent."""
    rnd = np.random.default_rng(seed)
    c = np.asarray(at, float)
    prof = [(0.25, 0.0), (0.85, -0.14), (0.95, -0.24), (0.62, -0.32), (0.92, -0.50), (1.20, -0.80), (1.28, -1.0)]
    a = np.arange(sides) / sides * TAU
    jag = np.where(np.arange(sides) % 2, 0.0, 0.10) + rnd.uniform(0, 0.10, sides)
    G = np.array([[c + (r * q * math.sin(b), long * (y + (jag[k] if y < -0.9 else 0)), r * q * math.cos(b)) for k, b in enumerate(a)] for q, y in prof])
    bag.grid(mat, G, np.array([-y for _, y in prof]) * long, np.linspace(0, 1, sides + 1), closed=True)
    K.closed_tube(bag, tete, [c + (r * 0.72 * math.sin(b), -0.32 * long, r * 0.72 * math.cos(b)) for b in np.arange(8) / 8 * TAU], r * 0.17, 4, (0, 1, 0))
    L.tube(bag, tete, [c + (0, 0.010, 0), c - (0, 0.004, 0)], 0.0022, 4)


def pompon(bag, mat, at, r=0.018, seed=1):
    """Boule de laine un peu bosselée."""
    rnd = np.random.default_rng(seed)
    a = np.arange(10) / 10 * TAU
    c = np.asarray(at, float)
    G = np.array([[c + r * (1 + rnd.uniform(-0.10, 0.10)) * np.array([math.sin(q) * math.sin(b), math.cos(q), math.sin(q) * math.cos(b)]) for b in a] for q in np.linspace(0.12, math.pi - 0.12, 6)])
    bag.grid(mat, G, np.linspace(0, math.pi * r, 6), np.linspace(0, TAU * r, 11), closed=True, caps=True)


def fouet(bag, mat, at, normal, r=0.075, turns=4, wire=0.0062, manche='cuir_manche_fouet'):
    """Fouet lové, pendu à la ceinture : boucles tressées et manche qui dépasse."""
    s, done = pose(bag, at, normal)
    rnd = random.Random(4)
    for k in range(turns):
        P = [((r - 0.004 * k) * math.sin(a) + 0.004 * math.sin(2 * a + k), -r * 1.05 + (r * 1.18 - 0.006 * k) * math.cos(a), -0.006 - 0.0090 * k + 0.004 * math.sin(a * 3 + k)) for a in np.arange(20) / 20 * TAU]
        K.closed_tube(s, mat, P, wire * (1 - 0.10 * k), 6, (0, 0, 1), ref=0.0062)
    L.tube(s, manche, [(0.012, 0.045, -0.030), (0.004, -0.010, -0.034), (-0.012, -0.085, -0.036), (-0.030, -0.165, -0.034)], [0.0075, 0.0085, 0.0095, 0.0115], 8, n=9)
    K.ball(s, manche, (-0.0312, -0.172, -0.034), 0.0145, rows=4, sides=8)
    done()


def besace(name, mat, tris=900, seed=2, step=0.0036):
    """Sacoche de selle bombée, à rabat, modelée face à -z ; origine au haut du dos."""
    f = L.Field(L.ticks(-0.130, 0.130, step), L.ticks(-0.230, 0.040, step), L.ticks(-0.115, 0.030, step))
    f.box((0, -0.105, -0.036), (0.098, 0.090, 0.030), 0.024, 0.0)
    f.ell((0, -0.120, -0.046), (0.092, 0.080, 0.046), 0.04)
    f.push(lambda p, n: 0.0030 * L.fbm(p, 14, 3, seed) + 0.0055 * L.step(0, 1, (p[:, 1] + 0.108 + 0.030 * (p[:, 0] / 0.10) ** 2) / 0.004) * L.step(0.004, -0.004, p[:, 2] + 0.012))
    return f.object(name, mat, tris), f


def coffre(bag, wood, iron, at, matrix, size=(0.29, 0.20, 0.13), corner=0.034):
    """Coffre de voyage : planches, couvercle qui déborde, cornières et serrure, face à -z."""
    s = L.Kitbag()
    w, h, d = (q / 2 for q in size)

    def boite(mat, x0, x1, y0, y1, z0, z1, e=0.004):
        P = np.array([[(x1 - e, y, z0), (x1, y, z0 + e), (x1, y, z1 - e), (x1 - e, y, z1), (x0 + e, y, z1), (x0, y, z1 - e), (x0, y, z0 + e), (x0 + e, y, z0)] for y in (y0, y0 + 0.0001, y1 - 0.0001, y1)])
        P[0] = P[0] * (0.985, 1, 0.985) + np.array([(x0 + x1) / 2 * 0.015, 0, (z0 + z1) / 2 * 0.015])
        P[-1] = P[-1] * (0.985, 1, 0.985) + np.array([(x0 + x1) / 2 * 0.015, 0, (z0 + z1) / 2 * 0.015])
        s.grid(mat, P, np.array([0, 0.001, y1 - y0, y1 - y0 + 0.001]), np.cumsum([0, 0.006, z1 - z0, 0.006, x1 - x0, 0.006, z1 - z0, 0.006, x1 - x0]), closed=True, caps=True)
    boite(wood, -w, w, -h, h * 0.52, -d, d)
    boite(wood, -w - 0.006, w + 0.006, h * 0.53, h, -d - 0.006, d + 0.006)
    for sx in (-1, 1):
        for sy, y in ((-1, -h), (1, h)):
            for a, b in (((sx * (w + 0.007), y, -d - 0.007), (sx * (w - corner), y, -d - 0.007)), ((sx * (w + 0.007), y, -d - 0.007), (sx * (w + 0.007), y - sy * corner, -d - 0.007)), ((sx * (w + 0.007), y, -d - 0.007), (sx * (w + 0.007), y, -d + corner))):
                L.tube(s, iron, [a, b], 0.0062, 5)
            K.ball(s, iron, (sx * (w + 0.006), y, -d - 0.006), 0.0105, rows=4, sides=6)
    boite(iron, -0.022, 0.022, h * 0.10, h * 0.64, -d - 0.012, -d - 0.004)
    K.dome(s, iron, (0, h * 0.30, -d - 0.012), (0, 0, -1), 0.0068, 0.7, 7, 1)
    for x in (-0.5, 0.5):
        for y in (-0.72, -0.05, 0.76):
            K.dome(s, iron, (x * size[0] * 0.92, y * h, -d - (0.006 if y > 0.5 else 0.0)), (0, 0, -1), 0.0048, 0.6, 6, 1)
    H.fusionne(bag, s, at, matrix)


def raquette(bag, wood, web, at, matrix, long=0.62, wide=0.165):
    """Raquette à neige : cadre en goutte, traverses, lacis ; modelée à plat dans le plan xy."""
    s = L.Kitbag()
    t = np.linspace(0, 1, 23)
    side = [(wide / 2 * math.sin(math.pi * q ** 0.80) ** 0.75, (0.5 - q) * long) for q in t]
    P = [(x, y, 0) for x, y in side] + [(-x, y, 0) for x, y in side[-2:0:-1]]
    K.closed_tube(s, wood, P, 0.0085, 6, (0, 0, 1))
    half = lambda y: float(np.interp((0.5 - y / long), t, [q[0] for q in side]))
    for y in (0.135, -0.055):
        L.tube(s, wood, [(-half(y), y, 0.0), (half(y), y, 0.0)], 0.0075, 6)
    for k, y in enumerate(np.linspace(-0.215, 0.255, 13)):   # lacis en deux diagonales
        for g in (-1, 1):
            x0, x1 = -half(y) * 0.98, None
            y1 = y + g * 0.075
            L.tube(s, web, [(x0, y, 0.002 * g), (0, (y + y1) / 2, -0.002 * g), (half(y1) * 0.98, y1, 0.002 * g)], 0.0024, 3)
    H.fusionne(bag, s, at, matrix)


def bougie(bag, wax, wick, glow, at, r=0.011, high=0.045, seed=1, up=(0, 1, 0), size=1.0):
    """Bougie coulée et sa flamme. Rend le haut de la mèche."""
    rnd = np.random.default_rng(seed)
    s = L.Kitbag()
    a = np.arange(9) / 9 * TAU
    run = 1 + 0.16 * np.sin(3 * a + rnd.uniform(0, 6)) + rnd.uniform(-0.05, 0.05, 9)
    prof = ((1.25, -0.006), (1.18, 0.004), (1.0, high * 0.55), (1.02, high), (0.86, high + 0.002), (0.30, high - 0.003))
    s.grid(wax, np.array([[(r * q * run[k] * math.sin(b), y - (0.10 * high * (run[k] - 1) * 4 if 0.003 < y < high * 0.9 else 0), r * q * run[k] * math.cos(b)) for k, b in enumerate(a)] for q, y in prof]), np.array([0, 0.01, high * 0.55, high, high + 0.003, high + 0.010]), np.linspace(0, TAU * r, 10), closed=True, caps=True)
    L.tube(s, wick, [(0, high - 0.004, 0), (0.0008, high + 0.007, 0)], 0.0012, 4)
    top = high + 0.004
    f = [(0.10, 0.0), (0.80, 0.18), (1.0, 0.36), (0.66, 0.62), (0.26, 0.86), (0.02, 1.0)]
    g = np.arange(6) / 6 * TAU
    s.grid(glow, np.array([[(0.0062 * size * q * math.sin(b), top + 0.034 * size * y, 0.0062 * size * q * math.cos(b)) for b in g] for q, y in f]), np.array([y for _, y in f]), np.linspace(0, 1, 7), closed=True)
    n = L.unit(np.asarray(up, float))
    x = L.unit(np.cross(n, [0.11, 0.07, 1.0]))
    H.fusionne(bag, s, at, np.stack([x, n, np.cross(x, n)], 1))
    return np.asarray(at, float) + n * (top + 0.012)


def epine(bag, mat, at, out, back, long=0.016, wide=0.0055):
    """Épine de ronce : base allongée le long de la tige, pointe couchée vers back. S : 0 au pied."""
    b, n, t = np.asarray(at, float), L.unit(np.asarray(out, float)), np.asarray(back, float)
    t = L.unit(t - n * (t @ n))
    s = np.cross(n, t)
    V_ = [b - t * long * 0.42, b + s * wide * 0.5, b + t * long * 0.30, b - s * wide * 0.5, b + n * long + t * long * 0.38]
    bag.add(mat, V_, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], [(0, 0), (0, 1), (1, 0.5)] * 4)


def ronce(bag, line, r=0.009, seed=1, feuilles=None, n=0, bout=0.45, gap=0.026, long=0.017, foliage=0.075, size=0.042, dehors=None, sides=5, tige='ronce_tige', epines='ronce_epine', limbe='ronce_feuille'):
    """Branche de ronce le long d'une ligne : tige anguleuse, épines crochues, trios de feuilles
    dentées. bout : rayon au bout / rayon au pied ; feuilles : sac des feuilles (à verser à 40°) ;
    dehors(point) : normale du support, pour ne rien planter dedans. Rend les points de la tige."""
    rnd = random.Random(seed)
    n = n or max(8, int(L.arc_length(np.asarray(line, float))[-1] / 0.022))
    P = L.spline(line, n)
    rr = np.linspace(r, r * bout, n) * np.array([1 + 0.10 * math.sin(2.3 * k + seed) for k in range(n)])
    L.tube(bag, tige, P, rr, sides)
    s = L.arc_length(P)
    T_ = L.unit(np.gradient(P, axis=0))

    def at(d):
        k = min(int(np.searchsorted(s, d)), n - 1)
        t = T_[k]
        w = L.unit(np.cross(t, [rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1)]))
        if dehors is not None:
            out = np.asarray(dehors(P[k]), float)
            out = L.unit(out - t * (out @ t))
            w = L.unit(w * 0.75 + out * 0.80)
        return P[k], t, w, rr[k]
    d = gap * rnd.uniform(0.3, 0.8)
    while d < s[-1] - 0.006:
        q, t, w, k = at(d)
        epine(bag, epines, q + w * k * 0.82, w, -t, long * rnd.uniform(0.75, 1.2) * (0.6 + 0.4 * k / r), k * 0.95)
        d += gap * rnd.uniform(0.6, 1.4)
    if feuilles is not None:
        d = foliage * rnd.uniform(0.3, 0.9)
        while d < s[-1]:
            q, t, w, k = at(d)
            side = np.cross(t, w)
            stem = q + (w * 0.8 + t * 0.6) * size * 0.30
            for a, big in ((0.0, 1.0), (0.95, 0.78), (-0.95, 0.78)):
                way = L.unit((w * 0.55 + t * 0.75) * math.cos(a) + side * math.sin(a))
                K.leaf(feuilles, limbe, stem, way, L.unit(w - t * 0.45), size * big * rnd.uniform(0.85, 1.15), size * big * 0.62, 0.22, rnd, 0.22)
            d += foliage * rnd.uniform(0.7, 1.35)
    return P


def ronces(p, vert=((30, 38, 18), (78, 92, 44), (118, 128, 72)), tige=((38, 24, 18), (104, 58, 40))):
    """Matières des ronces : tige pourpre et verte, épines à pointe claire, feuilles dentées."""
    import opus_peinture as T

    def bois(t):
        n = L.pmap(lambda q: L.fbm(q, 26, 3, 4), t.P)
        f = L.pmap(lambda q: L.gnoise(q, 7), np.stack([t.V * 900, t.S * 60, t.V * 0], 1).astype(F)) * t.fine(0.003)
        c = L.mix(tige[0], tige[1], np.clip(0.5 + 0.7 * n + 0.25 * f, 0, 1))
        return L.mix(c, (74, 82, 46), L.step(0.05, 0.45, n) * 0.55), 0.0006 * f

    def pointe(t):
        return L.mix((70, 30, 22), (188, 150, 112), L.step(0.15, 0.95, t.S)), np.zeros(len(t), F)
    p.paint(ronce_tige=bois, ronce_epine=pointe)
    p.tile(ronce_feuille=T.Swatch(M.leaf_tile(vert[0], vert[1], vert[2], 6), 0.045, 0.028, 1.5, unit=True))


def rose(bag, mat, at, normal, r=0.026, seed=1, tours=((3, 0.34, 0.95), (4, 0.66, 0.62), (5, 1.0, 0.22)), coeur=None, fin=False):
    """Rose : tours de pétales du cœur vers le dehors, (nombre, rayon, redressement 0 à 1). coeur :
    matière d'une boule au milieu (étamines, braise). fin : pétales plus ronds, au bord ourlé (grandes
    roses). Tuile : S du pied au bord du pétale, V en travers. À verser avec fix=False."""
    rnd = random.Random(seed)
    n = L.unit(np.asarray(normal, float))
    a1 = L.unit(np.cross(n, [0.13, 0.91, 0.39]))
    a2 = np.cross(n, a1)
    c = np.asarray(at, float)
    # part de longueur, largeur, retombée du bord (redressée au cœur de la fleur)
    shape = ((0.05, 0.34, 0.0), (0.42, 0.88, 0.0), (0.78, 1.0, 0.10), (1.0, 0.62, 0.34)) if fin else ((0.05, 0.35, 0.0), (0.55, 1.0, 0.0), (1.0, 0.72, 0.30))
    V_ = np.linspace(0, 1, 5 if fin else 3)
    S_ = np.repeat(np.array([k[0] for k in shape])[:, None], len(V_), 1)
    for k, (count, wide, up) in enumerate(tours):
        for j in range(count):
            b = (j + 0.5 * k) / count * TAU + rnd.uniform(-0.12, 0.12)
            d = a1 * math.cos(b) + a2 * math.sin(b)
            s = np.cross(n, d)
            size, lift = r * wide * rnd.uniform(0.92, 1.08), up * rnd.uniform(0.85, 1.15)
            half = size * 1.05 * math.sin(math.pi / count) * 1.35
            rows = []
            for t, w, fall in shape:
                m = c + d * size * t * (1 - 0.35 * lift) + n * size * (0.10 + 0.95 * lift * t - fall * (1 - lift))
                x = V_ * 2 - 1
                rim = (1 - 0.16 * x ** 2 * (t > 0.7) - 0.05 * (t > 0.9) * np.cos(x * 9 + j)) if fin else np.ones(len(x))
                rows.append(np.array([m + s * half * w * q + n * size * 0.16 * t * q * q + (m - c) * (e - 1) for q, e in zip(x, rim)]))
            P, V2 = np.array(rows), V_
            mid = len(V_) // 2
            if np.cross(P[1, mid] - P[0, mid], P[1, -1] - P[1, mid]) @ (n - d * 0.6 * lift) < 0:
                P, V2 = P[:, ::-1], V_[::-1]
            bag.nappe(mat, P, S_, V2)
            bag.nappe(mat, P[:, ::-1] - (n - d * lift) * 0.0010, S_, V2[::-1])
    if coeur:
        K.dome(bag, coeur, c + n * r * 0.16, n, r * 0.24, 0.8, 7, 2)


def petale_tile(root, mid, edge, seed=0):
    """Pétale : pied sombre, nervures fines en éventail, bord plus clair, un peu flétri."""
    root, mid, edge = (np.asarray(k, F) for k in (root, mid, edge))

    def paint(u, v):
        n = L.gnoise(np.stack([u * 9, v * 2.2, u * 0], 1), seed)
        vein = np.abs(((u + 0.25 * (u - 0.5) * v) * 11) % 1 - 0.5) * 2
        c = L.mix(root, mid, np.clip(v * 1.7 + 0.25 * n, 0, 1))
        c = L.mix(c, edge, L.step(0.55, 1.0, v + 0.18 * n))
        c = c * (1 - 0.13 * L.step(0.75, 1.0, vein) * L.step(0.05, 0.3, v))[:, None]
        return L.mix(c, root * 0.8, L.step(0.94, 1.0, v + 0.05 * n) * 0.5)
    return paint


def crane(name, mat, tris, at, matrix, scale=1.0):
    """Petit crâne humain posé ; matrix : repere(normale, haut)."""
    ob = K.human_skull()
    ob = ob if hasattr(ob, 'data') else ob.object(name, mat, tris)
    L.place(ob, at, scale=scale, matrix=matrix)
    return ob


# --- Peintures d'attirail ---------------------------------------------------------------------

def laine(low, high, seed=0):
    """Laine cardée : brins fins, creux sombres."""
    low, high = np.asarray(low, F), np.asarray(high, F)

    def paint(t):
        n = L.pmap(lambda p: L.fbm(p, 120, 3, seed), t.P)
        g = L.pmap(lambda p: L.gnoise(p, seed + 1), np.stack([t.V * 900 + t.P[:, 0] * 260, t.P[:, 1] * 60, t.P[:, 2] * 260], 1).astype(F))
        c = L.mix(low, high, np.clip(0.50 + 0.45 * n + 0.32 * g, 0, 1))
        return c, 0.0010 * n
    return paint


def harnais(motif='soleil', low=(74, 50, 24), high=(192, 146, 74), r=0.026, seed=0):
    """Laiton découpé d'un médaillon de harnais : soleil, croissant, roue ou trèfle."""
    import teintes as E

    def paint(t):
        c, h = E.laiton(t, low, high, seed=seed, verdigris=0.18)
        q, a = t.S / r, t.V * TAU
        x, y = q * np.sin(a), q * np.cos(a)
        if motif == 'soleil':
            hole = L.step(0.03, -0.03, np.abs(((a / TAU * 10) % 1) - 0.5) * TAU / 10 * q - 0.10 * (q - 0.20)) * (q > 0.36) * (q < 0.72)
        elif motif == 'croissant':
            hole = L.step(0.03, -0.03, np.maximum(q - 0.66, 0.50 - np.hypot(x, y - 0.24)))
            hole = 1 - np.clip(hole, 0, 1)
            hole = hole * (q < 0.70)
        elif motif == 'roue':
            hole = L.step(0.03, -0.03, 0.07 - np.abs(((a / TAU * 6) % 1) - 0.5) * TAU / 6 * q) * (q > 0.26) * (q < 0.70)
            hole = 1 - hole
            hole = hole * (q > 0.26) * (q < 0.70)
        else:
            hole = np.max([L.step(0.03, -0.03, np.hypot(x - 0.36 * math.sin(b), y - 0.36 * math.cos(b)) - 0.20) for b in np.arange(4) / 4 * TAU], 0)
        hole = hole * (t.S > 0)
        return L.mix(c, (24, 17, 13), hole * 0.92), h - 0.0010 * hole
    return paint


def vache(t, roux=((74, 36, 20), (140, 76, 44)), creme=((128, 114, 92), (198, 184, 156)), seed=0, size=7.0, amount=0.0, along=(0.1, -1.0, 0.0), freq=190.0):
    """Peau de vache avec son poil court : grandes taches rousses sur fond crème."""
    P = t.P
    n = L.pmap(lambda p: L.fbm(p, size, 3, seed), P) + 0.10 * L.pmap(lambda p: L.gnoise(p, seed + 4), P * F(size * 6))
    m = L.step(-0.02, 0.05, n + amount)
    d = np.asarray(along, F)
    d = d - t.N * (t.N @ d)[:, None]
    d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-6
    w = np.cross(t.N, d)
    warp = 0.0020 * L.pmap(lambda p: L.fbm(p, 34, 2, seed + 5), P)
    q = np.stack([(P * w).sum(1) * freq * 3.2 + warp * 900, (P * d).sum(1) * freq * 0.30, P[:, 1] * 0], 1).astype(F)
    hair = L.pmap(lambda p: L.gnoise(p, seed + 6), q) * t.fine(0.0045)
    big = L.pmap(lambda p: L.fbm(p, 26, 3, seed + 7), P)
    v = np.clip(0.55 + 0.40 * hair + 0.35 * big, 0, 1)
    c = L.mix(L.mix(np.asarray(creme[0], F), np.asarray(creme[1], F), v), L.mix(np.asarray(roux[0], F), np.asarray(roux[1], F), v), m)
    return c, 0.0007 * hair + 0.0006 * big


def lamelles(y0=0.0, row=0.052, wide=0.024, center=(0.0, 0.0), radius=0.19, high=0.0050):
    """Relief d'une armure de lamelles lacées : rangs qui se recouvrent vers le haut."""
    def work(p, n):
        v = (p[:, 1] - y0) / row
        r = np.floor(v)
        f = v - r
        a = np.arctan2(p[:, 0] - center[0], -(p[:, 2] - center[1])) * radius
        u = a / wide + 0.5 * (r % 2)
        e = np.abs(u - np.floor(u) - 0.5) * 2
        return high * (1 - f) - 0.0022 * np.exp(-(((1 - e) * wide / 2 / 0.0016) ** 2)) * L.step(0.98, 0.80, f) - 0.0025 * L.step(0.04 + 0.10 * e ** 4, 0.0, f)
    return work


def lamellaire(t, dark, light, lace, y0=0.0, row=0.052, wide=0.024, center=(0.0, 0.0), radius=0.19, seed=0, corne=False, rust=0.1):
    """Peinture assortie à lamelles() : plaques, joints, trous et lacets."""
    import teintes as E
    P = t.P
    v = (P[:, 1] - y0) / row
    r = np.floor(v)
    f = v - r
    a = np.arctan2(P[:, 0] - center[0], -(P[:, 2] - center[1])) * radius
    u = a / wide + 0.5 * (r % 2)
    k = np.floor(u)
    x = (u - k - 0.5) * wide                       # en mètres, du milieu de la lamelle
    y = f * row
    e = np.abs(x) / (wide / 2)
    tone = np.sin(k * 12.99 + r * 78.2) * 0.5
    if corne:
        g = L.pmap(lambda p: L.fbm(p, 40, 3, seed), P * np.array([1, 0.35, 1], F))
        g2 = L.pmap(lambda p: L.gnoise(p, seed + 2), np.stack([a * 420, P[:, 1] * 24, r * 3.7], 1).astype(F))
        c = L.mix(np.asarray(dark, F), np.asarray(light, F), np.clip(0.52 + 0.45 * g + 0.22 * tone + 0.16 * g2 * t.fine(0.003), 0, 1))
        h = 0.0004 * g
    else:
        c, h = E.acier(t, dark, light, seed=seed, rust=rust)
        c = c * (1 + 0.16 * tone)[:, None]
    low = 0.0052 + 0.0050 * e ** 4
    c = L.mix(c, np.minimum(c * 1.45 + 10, 255), np.exp(-(((y - low) / 0.0016) ** 2)) * 0.7)
    c = c * (1 - 0.62 * np.exp(-(((wide / 2 - np.abs(x)) / 0.0011) ** 2)))[:, None]
    c = c * (1 - 0.72 * L.step(low, low - 0.0030, y))[:, None]
    c = c * (1 - 0.40 * L.step(0.72, 1.0, f))[:, None]                 # dans l'ombre du rang du dessus
    # lacets : deux brins verticaux au milieu, une ligne couchée en haut du rang
    s = np.maximum(L.step(0.0021, 0.0013, np.abs(np.abs(x) - wide * 0.19)) * L.step(row * 0.40, row * 0.43, y) * L.step(row * 0.66, row * 0.63, y),
                   L.step(0.0022, 0.0013, np.abs(y - row * 0.74)) * (np.abs(x) > wide * 0.12))
    hole = np.exp(-(((np.abs(x) - wide * 0.19) / 0.0017) ** 2 + ((y - row * 0.40) / 0.0017) ** 2)) + np.exp(-(((np.abs(x) - wide * 0.19) / 0.0017) ** 2 + ((y - row * 0.67) / 0.0017) ** 2))
    c = c * (1 - 0.7 * np.clip(hole, 0, 1))[:, None]
    thread = np.asarray(lace, F) * (0.90 + 0.22 * np.sin((y + a) * 2100) * t.fine(0.003))[:, None]
    return L.mix(c, thread, s * 0.95 * t.fine(0.006)), h + 0.0010 * s


def fourrure(t, root, mid, tip, along=(0, -1, 0), seed=0, freq=130.0, tache=None):
    """Fourrure longue peinte (corps des toques, cols) ; tache(points) -> teinte 0..1 vers root."""
    import poils as W
    stripe = tache
    return W.fur(t, W.lay(along), root, mid, tip, freq, seed, stripe)
