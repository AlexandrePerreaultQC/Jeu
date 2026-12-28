"""Le petit peuple des champignons : chapeaux à lamelles luisantes, racines, mousse, feuilles,
souche, bocaux de spores, écorce de bouleau. Matières et formes des gobelins du sous-bois."""
import math

import numpy as np

from atelier import *
import armures as R
import habits as H
import poils as W
import teintes as E

# Teintes de la lueur : (cœur, plein, bord)
LUEUR = ((176, 220, 192), (40, 146, 128), (8, 56, 64))


# --- Formes -----------------------------------------------------------------------------------------

DOME = ((0.0, 1.0), (0.20, 0.985), (0.42, 0.90), (0.62, 0.74), (0.79, 0.51), (0.91, 0.27), (0.985, 0.06), (1.0, -0.05), (0.975, -0.11))
DESSOUS = ((0.970, -0.085), (0.78, 0.075), (0.52, 0.130), (0.36, 0.110), (0.30, 0.010))


def chapeau(bag, dessus, lamelles, at, r, haut, seed=1, pente=0.0, roulis=0.0, sides=40, vague=0.045, onde=0.10, prof=DOME, dessous=DESSOUS, sz=1.0, entaille=()):
    """Grand chapeau de champignon : peau dessus, lamelles dessous, bord ondulé. entaille : (angle,
    largeur, profondeur) des morsures du bord. Rend sur(angle, part) -> (point, normale)."""
    rnd = np.random.default_rng(seed)
    ph = rnd.uniform(0, 6, 5)

    def warp(a, q, y):
        u = min(q / r, 1.05)
        bite = sum(d * math.exp(-((((a - b + math.pi) % math.tau) - math.pi) / w) ** 2) for b, w, d in entaille)
        dr = r * u ** 2 * (vague * math.sin(3 * a + ph[0]) + vague * 0.6 * math.sin(5 * a + ph[1])) - r * bite * L_step(0.70, 1.0, u)
        dy = haut * u ** 3 * (onde * math.sin(2 * a + ph[2]) + onde * 0.8 * math.sin(3 * a + ph[3]) + onde * 0.35 * math.sin(7 * a + ph[4]))
        return dr, dy
    M_ = L.turn(pente, 0, roulis)
    s = L.Kitbag()
    P, N = R.tourne(s, dessus, [(q * r, y * haut) for q, y in prof], sides, (0, 0, 0), 1.0, sz, 0.010, warp)
    R.tourne(s, lamelles, [(q * r, y * haut) for q, y in dessous], sides, (0, 0, 0), 1.0, sz, 0.004, warp)
    H.fusionne(bag, s, at, M_)
    o = np.asarray(at, float)

    def sur(a, u):
        j = int(round(a / math.tau * sides)) % sides
        x = np.interp(u, [q for q, _ in prof[:-1]], np.arange(len(prof) - 1))
        i = min(int(x), len(prof) - 2)
        q = P[i, j] * (1 - x + i) + P[i + 1, j] * (x - i)
        n = L.unit(np.array([math.sin(a) * u, 0.25 + 0.9 * (1 - u), -math.cos(a) * u]))
        return o + M_ @ q, M_ @ n
    return sur


def L_step(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def champignon(bag, at, way, haut, r, seed=1, peau='lueur_champi', pied='pied_champi', sides=12, jupe=False):
    """Petit champignon luisant, chapeau et pied courbe."""
    return K.cap(bag, peau, pied, at, way, haut, r, seed, sides, 0.66, r < 0.022, jupe)


def bouquet(bag, at, way, count=5, taille=0.030, seed=1, etale=0.034, **more):
    """Touffe de petits champignons serrés, les plus grands au milieu."""
    rnd = random.Random(seed)
    w = L.unit(np.asarray(way, float))
    s = L.unit(np.cross(w, (0.31, 0.2, 0.93)))
    t = np.cross(w, s)
    for k in range(count):
        a, q = k * 2.4 + rnd.uniform(-0.4, 0.4), etale * math.sqrt(k / max(count - 1, 1))
        o = s * math.cos(a) + t * math.sin(a)
        size = taille * (1.0 - 0.55 * q / max(etale, 1e-6)) * rnd.uniform(0.85, 1.15)
        champignon(bag, np.asarray(at, float) + o * q, L.unit(w + o * 0.55 * q / max(etale, 1e-6)), size * rnd.uniform(1.6, 2.3), size, seed * 7 + k, **more)


def racine(bag, mat, points, r0, r1, sides=6, n=0, seed=1, noueux=0.16, radicelles=0):
    """Racine : tube noueux qui s'amincit, avec quelques radicelles."""
    rnd = np.random.default_rng(seed)
    n = n or max(len(points) * 3, 7)
    P = L.spline(np.asarray(points, float), n)
    r = np.linspace(r0, r1, n) * (1 + noueux * np.sin(np.arange(n) * 1.9 + rnd.uniform(0, 6)))
    L.tube(bag, mat, P, r, sides)
    for k in range(radicelles):
        i = int(rnd.integers(2, n - 1))
        t = L.unit(P[i] - P[i - 1])
        o = L.unit(np.cross(t, rnd.normal(0, 1, 3)))
        long = rnd.uniform(0.030, 0.060)
        L.tube(bag, mat, [P[i], P[i] + (o * 0.7 + t * 0.6) * long * 0.5, P[i] + (o + t * 0.9 + np.array([0, -0.3, 0])) * long], [r[i] * 0.45, r[i] * 0.30, 0.0008], 4, n=4)
    return P


def racines_bras(bag, mat, field, y0, y1, r=0.0095, tours=2.2, center=(0.0, 0.0), n=26, seed=1, lift=0.004):
    """Deux racines qui s'enroulent en sens contraire autour d'un membre et se croisent."""
    rnd = np.random.default_rng(seed)
    for k, sens in enumerate((1, -1)):
        P = []
        for t in np.linspace(0, 1, n):
            a = sens * math.tau * tours * t + k * 1.7
            q = H._around(field, y0 + (y1 - y0) * t + 0.006 * math.sin(a * 1.3 + seed), a, center, lift + r * 0.5 * (1 + 0.5 * k))
            P.append(np.asarray(q, float))
        racine(bag, mat, P, r, r * 0.42, 5, n, seed + k, 0.14, 0)


def tresse(bag, mat, ring, normals, r=0.0125, tours=9, sides=5, n=0):
    """Deux racines torsadées l'une sur l'autre le long d'un tour (ceinture)."""
    P, N = np.asarray(ring, float), np.asarray(normals, float)
    n = n or len(P) * 2
    P, N = K.resample(P, n, True), L.unit(K.resample(N, n, True))
    T_ = L.unit(np.roll(P, -1, 0) - np.roll(P, 1, 0))
    B_ = np.cross(T_, N)
    a = np.arange(n) / n * math.tau * tours
    for k in (0, 1):
        q = P + N * (r * 0.9 + r * 0.95 * np.cos(a + k * math.pi))[:, None] + B_ * (r * 0.95 * np.sin(a + k * math.pi))[:, None]
        K.closed_tube(bag, mat, q, r * (1 + 0.12 * np.sin(np.arange(n) * 1.1 + k)), sides, N)


def feuille(bag, mat, base, way, normal, long, large, courbe=0.18, creux=0.16, rnd=random, rows=5):
    """Feuille épaisse : limbe en ogive, plié sur sa nervure, bout relevé. Tuile S pied-pointe."""
    b, d = np.asarray(base, float), L.unit(np.asarray(way, float))
    n = np.asarray(normal, float)
    n = L.unit(n - d * (n @ d))
    s = np.cross(d, n)
    G = []
    for t in np.linspace(0, 1, rows):
        w = large / 2 * np.interp(t, [0, 0.12, 0.42, 0.72, 1.0], [0.16, 0.66, 1.0, 0.74, 0.04])
        c = b + d * long * t + n * long * courbe * (t ** 2 - 0.35 * t)
        G.append([c - s * w + n * w * creux * 2, c, c + s * w + n * w * creux * 2])
    H.coque(bag, mat, np.array(G), 0.0022, n, tiled=True)


def jupe_feuilles(bag, mats, field, ys, count, long, large, center=(0.0, 0.0), lift=0.010, ecart=0.020, seed=1, skip=None):
    """Rangs de grandes feuilles qui se recouvrent, du bas vers le haut (ys : hauteurs des pieds)."""
    rnd = random.Random(seed)
    for k, y in enumerate(ys):
        for j in range(count):
            a = math.tau * (j + 0.5 * (k % 2) + rnd.uniform(-0.12, 0.12)) / count
            h = y(a) if callable(y) else y
            if skip is not None and skip(h, a):
                continue
            ln = long * rnd.uniform(0.86, 1.14)
            p0 = np.asarray(H._around(field, h, a, center, lift + 0.004 * k), float)
            p1 = np.asarray(H._around(field, h - ln * 0.9, a, center, lift + 0.004 * k + ecart), float)
            w = np.array([math.sin(a), 0, -math.cos(a)])
            side = np.array([math.cos(a), 0, math.sin(a)])
            feuille(bag, mats[(j * 5 + k * 3) % len(mats)], p0, p1 - p0 + side * ln * rnd.uniform(-0.14, 0.14), w, ln, large * rnd.uniform(0.88, 1.12), rnd.uniform(0.06, 0.20), rnd.uniform(0.10, 0.20), rnd)


def souche(bag, ecorce, coeur, at, r=0.110, haut=0.250, seed=1, pente=0.0, sides=26, racines=5):
    """Bout de souche pourrie, creusée dessus, écorce à côtes. Rend sur(angle, part de hauteur)."""
    ph = np.random.default_rng(seed).uniform(0, 6, 4)

    def warp(a, q, y):
        k = min(q / r, 1.2)
        return r * 0.075 * k * (math.sin(9 * a + ph[0]) + 0.6 * math.sin(16 * a + ph[1])) + r * 0.10 * k * math.sin(2 * a + ph[2]), 0.028 * math.sin(3 * a + ph[3]) * (1 if y > haut * 0.9 else 0)
    s = L.Kitbag()
    R.tourne(s, ecorce, [(r * 0.90, haut), (r * 1.0, haut - 0.010), (r * 0.97, haut * 0.66), (r * 1.02, haut * 0.34), (r * 1.12, 0.035), (r * 0.80, 0.0), (0.0, -0.010)], sides, inner=0.0, warp=warp)
    R.tourne(s, coeur, [(0.0, haut - 0.045), (r * 0.45, haut - 0.040), (r * 0.74, haut - 0.014), (r * 0.91, haut + 0.001)], sides, inner=0.0, warp=warp)
    for k in range(racines):
        a = k / racines * math.tau + ph[0]
        w = np.array([math.sin(a), 0, -math.cos(a)])
        racine(s, ecorce, [w * r * 0.92 + (0, 0.050, 0), w * r * 1.22 + (0, 0.006, 0), w * r * 1.30 + (0, -0.045, 0)], 0.024, 0.007, 6, 6, k + seed)
    M_ = L.turn(pente, 0, 0)
    H.fusionne(bag, s, at, M_)

    def sur(a, t, lift=0.0):
        w = np.array([math.sin(a), 0, -math.cos(a)])
        q = r * (1.0 + 0.10 * math.sin(2 * a + ph[2])) + lift
        return np.asarray(at, float) + M_ @ (w * q + np.array([0, haut * t, 0])), M_ @ w
    return sur


def bocal(bag, at, r=0.034, haut=0.076, verre='lueur_spores', bouchon='liege', corde='corde', up=(0, 1, 0)):
    """Bocal de verre plein de spores, bouchon de liège, pendu par une corde ; at : l'attache."""
    s = L.Kitbag()
    y = -0.030
    R.tourne(s, verre, [(r * 0.62, y - 0.004), (r * 0.60, y - 0.012), (r * 0.94, y - 0.024), (r, y - 0.036), (r, y - haut + 0.012), (r * 0.86, y - haut), (0.0, y - haut)], 14, inner=0.0)
    R.tourne(s, bouchon, [(0.0, y + 0.016), (r * 0.62, y + 0.015), (r * 0.56, y - 0.006)], 10, inner=0.0)
    for q in (y - 0.006, y - 0.011):
        K.closed_tube(s, corde, [(r * 0.68 * math.sin(a), q, -r * 0.68 * math.cos(a)) for a in np.arange(10) / 10 * math.tau], 0.0030, 4)
    K.rope(s, corde, [(-r * 0.66, y - 0.008, 0), (-r * 0.40, y + 0.024, 0), (0, 0.002, 0), (r * 0.40, y + 0.024, 0), (r * 0.66, y - 0.008, 0)], 0.0028, 9, sides=4)
    n = L.unit(np.asarray(up, float))
    x = L.unit(np.cross(n, (0.11, 0.07, 1.0)))
    H.fusionne(bag, s, at, np.stack([x, n, np.cross(x, n)], 1))


def frange_mousse(bag, field, line, long, seed=1, mat='brins_mousse', gap=0.020, puff=0.010, closed=False, **more):
    K.fringe(bag, mat, field, line, long, gap, 3, 0.004, puff, 0.55, 0.34, 0.55, 0.12, seed=seed, closed=closed, **more)


# --- Peinture ---------------------------------------------------------------------------------------

def peau_chapeau(at, r, coeur, bord, tache, seed=3, taches=0.5, cote=0.35, lisere=None, taille=1.0, fond=None):
    """Peau d'un grand chapeau : dégradé du centre au bord, fibres rayonnantes, verrues claires."""
    o = np.asarray(at, F)
    coeur, bord, tache = (np.asarray(k, F) for k in (coeur, bord, tache))

    def paint(t):
        q = t.P - o
        rad = np.hypot(q[:, 0], q[:, 2]) / F(r)
        a = np.arctan2(q[:, 0], -q[:, 2])
        n = L.pmap(lambda p: L.fbm(p, 9, 4, seed), t.P)
        m = L.pmap(lambda p: L.fbm(p, 46, 3, seed + 1), t.P)
        ray = L.gnoise(np.stack([np.cos(a) * 26, np.sin(a) * 26, rad * 3.0], 1).astype(F), seed + 2)
        c = L.mix(coeur, bord, np.clip(L.step(0.10, 0.98, rad + 0.22 * n), 0, 1))
        c = c * (1 + 0.18 * n + 0.10 * m + cote * 0.34 * ray * L.step(0.25, 0.9, rad))[:, None]
        h = 0.0004 * m
        if cote:   # bord côtelé
            rib = np.abs(np.sin(a * 46)) * L.step(0.80, 0.97, rad)
            c = c * (1 - 0.30 * cote * (1 - rib) * L.step(0.80, 0.97, rad))[:, None]
        if taches:
            d1, _, key = L.pmap(lambda p: L.cells(p + 0.008 * np.stack([L.gnoise(p * 60, k) for k in range(3)], 1), 17.0 / taille, seed + 5), t.P)
            big = 0.17 + 0.20 * key
            on = key > 1 - taches
            c = c * (1 - 0.30 * L.step(big + 0.09, big, d1) * on)[:, None]
            s = L.step(big, big - 0.055, d1) * on
            c = L.mix(c, tache * (0.92 + 0.20 * m)[:, None], s)
            h = h + 0.0014 * s
        if lisere is not None:
            c = L.mix(c, lisere, L.step(0.945, 1.0, rad + 0.02 * m) * 0.75)
        c = L.mix(c, (34, 26, 22), L.step(0.16, 0.44, L.pmap(lambda p: L.fbm(p, 6, 3, seed + 8), t.P)) * 0.30)
        inside = t.G > 2.5
        return np.where(inside[:, None], c * 0.45, c), h
    return paint


def lamelles(at, r, lueur=LUEUR, nombre=64, seed=4, force=1.0):
    """Dessous luisant d'un chapeau : lamelles rayonnantes, plus claires près du pied."""
    o = np.asarray(at, F)
    core, mid, edge = (np.asarray(k, F) for k in lueur)

    def paint(t):
        q = t.P - o
        rad = np.hypot(q[:, 0], q[:, 2]) / F(r)
        a = np.arctan2(q[:, 0], -q[:, 2])
        n = L.pmap(lambda p: L.fbm(p, 22, 3, seed), t.P)
        k = 0.5 + 0.5 * np.sin(a * nombre + 0.9 * n)
        k2 = 0.5 + 0.5 * np.sin(a * nombre * 2 + 0.9 * n) * L.step(0.55, 0.80, rad)
        fin = np.clip(0.25 + 0.55 * k + 0.30 * k2, 0, 1)
        c = L.mix(core, mid, L.step(0.35, 0.72, rad + 0.10 * n))
        c = L.mix(c, edge, L.step(0.74, 1.0, rad + 0.06 * n) * 0.85)
        return c * (0.34 + 0.66 * fin)[:, None] * F(force), np.zeros(len(t), F)
    return paint


def champi_tile(lueur=LUEUR, pointe=(204, 236, 212), seed=2):
    """Petit chapeau luisant : la chair est épaisse et sombre au milieu, le bord mince laisse
    passer la lueur ; points plus vifs, dessous en lamelles."""
    core, mid, edge = (np.asarray(k, float) for k in lueur)
    return M.cap_tile(tuple(np.minimum(edge * 1.25, 255)), tuple(np.minimum(mid * 1.20, 255)), pointe, tuple(core), seed, 0.40)


def spores(lueur=LUEUR, seed=3):
    """Verre trouble où flottent des spores : nuage pâle, grains vifs, reflet de fenêtre."""
    core, mid, edge = (np.asarray(k, F) for k in lueur)

    def paint(t):
        n = L.pmap(lambda p: L.fbm(p, 34, 3, seed), t.P)
        c = L.mix(edge, mid, np.clip(0.50 + 1.1 * n, 0, 1))
        d1, _, k = L.pmap(lambda p: L.cells(p, 150, seed + 1), t.P)
        c = L.mix(c, core, L.step(0.30, 0.14, d1) * (k > 0.45))
        side = np.clip(-t.N[:, 2] * 0.6 + t.N[:, 0] * 0.6 + 0.25 * t.N[:, 1], 0, 1)
        return L.mix(c, (240, 248, 240), L.step(0.80, 0.93, side) * 0.55), np.zeros(len(t), F)
    return paint


def ecorce(low=(38, 28, 22), high=(104, 82, 60), seed=3, mousse=(62, 76, 34), part=0.35):
    """Écorce crevassée en 3D : longues plaques verticales, mousse sur les dessus."""
    low, high, mousse = (np.asarray(k, F) for k in (low, high, mousse))

    def paint(t):
        P = t.P * np.array([1.0, 0.24, 1.0], F)
        warp = 0.010 * np.stack([L.pmap(lambda p, k=k: L.gnoise(p * 34, seed + k), t.P) for k in range(3)], 1)
        d1, d2, k = L.pmap(lambda p: L.cells(p, 48, seed + 4), P + warp)
        crack = L.step(0.16, 0.02, d2 - d1)
        n = L.pmap(lambda p: L.fbm(p, 60, 3, seed + 5), P)
        c = L.mix(low, high, np.clip(0.42 + 0.35 * (k - 0.5) + 0.7 * n, 0, 1))
        c = L.mix(c, low * 0.42, crack * 0.9)
        m = L.step(0.02, 0.36, L.pmap(lambda p: L.fbm(p, 11, 3, seed + 6), t.P) + 0.40 * t.U - 0.10) * part * 2
        grain = L.pmap(lambda p: L.gnoise(p * 190, seed + 7), t.P)
        c = L.mix(c, mousse * (1.0 + 0.45 * grain)[:, None], np.clip(m, 0, 1) * 0.85)
        return c, 0.0022 * (1 - crack) + 0.0008 * n
    return paint


def bouleau(seed=4, clair=(176, 166, 146), sombre=(38, 32, 30)):
    """Écorce de bouleau d'une plaque (S vers le bas, V en travers) : lenticelles, pelures, lichens."""
    clair, sombre = np.asarray(clair, F), np.asarray(sombre, F)

    def paint(t):
        q = np.stack([t.V, t.S, t.P[:, 1]], 1).astype(F)
        n = L.pmap(lambda p: L.fbm(p, 14, 4, seed), q)
        c = clair * (0.86 + 0.32 * n)[:, None]
        c = L.mix(c, (150, 104, 74), L.step(0.10, 0.45, L.pmap(lambda p: L.fbm(p, 9, 3, seed + 1), q * np.array([0.5, 2.0, 1.0], F))) * 0.55)
        a = L.pmap(lambda p: L.gnoise(p, seed + 2), q * np.array([34, 300, 60], F))
        b = L.pmap(lambda p: L.gnoise(p, seed + 3), q * np.array([15, 120, 60], F))
        dash = np.maximum(L.step(0.36, 0.52, a), L.step(0.42, 0.56, b))
        c = L.mix(c, sombre, dash * 0.88)
        eye1, _, key = L.pmap(lambda p: L.cells(p * np.array([1, 1.9, 1], F), 9, seed + 4), q)
        c = L.mix(c, sombre * 0.9, L.step(0.24, 0.10, eye1) * (key > 0.62) * 0.9)
        edge = np.where(t.G < 2.5, np.exp(-(((t.G - 1.0) / 0.006) ** 2)), 1.0)
        c = L.mix(c, (132, 84, 56), edge * 0.75)
        return c, 0.0008 * n - 0.0006 * dash
    return paint


def silex(seed=6, low=(26, 28, 34), high=(120, 122, 126)):
    """Pierre taillée : éclats en coquille, arêtes translucides."""
    def paint(t):
        w = 0.010 * np.stack([L.gnoise(t.P * F(50), seed + k) for k in range(3)], 1)
        d1, d2, k = L.pmap(lambda p: L.cells(p, 44, seed), t.P + w)
        n = L.pmap(lambda p: L.fbm(p, 30, 3, seed + 1), t.P)
        ring = 0.5 + 0.5 * np.sin(d1 * 46)
        c = L.mix(low, high, np.clip(0.20 + 0.55 * k + 0.45 * n + 0.10 * ring, 0, 1))
        c = L.mix(c, (188, 186, 180), L.step(0.10, 0.02, d2 - d1) * 0.65)
        c = L.mix(c, (172, 160, 140), L.step(0.80, 0.99, t.G) * 0.7)
        return c, 0.0016 * d1 + 0.0005 * ring
    return paint


def matieres(p, lueur=LUEUR, vert=((16, 24, 12), (60, 78, 34), (122, 134, 66)), feuilles=(((34, 44, 20), (86, 100, 44)), ((58, 46, 20), (134, 104, 44)), ((56, 28, 16), (132, 70, 34)))):
    """Matières communes de la bande : mousse, racines, petits champignons, feuilles, bocaux."""
    p.paint(mousse_masse=lambda t: M.carpet(t, *vert, seed=3), ecorce_souche=ecorce(), racine_brune=ecorce((36, 26, 20), (102, 78, 54), 7, part=0.15), ecorce_bouleau=bouleau(), lueur_spores=spores(lueur), liege=lambda t: M.timber(t, (84, 60, 38), (156, 122, 82), 5, rings=40.0),
            coeur_bois=lambda t: M.timber(t, (58, 40, 26), (138, 104, 66), 6, rings=120.0), corde=lambda t: M.cord(t, (62, 54, 34), (136, 122, 82), 0.0075), escargot_corps=lambda t: E.drap(t, (70, 62, 46), (134, 122, 92), 3))
    p.tile(brins_mousse=T.Swatch(M.strand_tile(vert[0], vert[1], vert[2], 4, 30, wave=0.05, gap=0.55), 0.075, 0.15, 1.0, unit=True),
           lueur_champi=T.Swatch(champi_tile(lueur), 0.075, 0.13, 1.0, unit=True), pied_champi=T.Swatch(M.flat_tile((120, 112, 92), (182, 176, 152), 3, 7.0, 0.5), 0.050, 0.045, 1.0, unit=True),
           escargot_coquille=T.Swatch(M.flat_tile((58, 34, 22), (156, 116, 66), 5, 12.0, 0.6), 0.09, 0.03, 1.0, unit=True))
    for k, (dark, light) in enumerate(feuilles):
        p.tile(**{'feuille_%d' % k: T.Swatch(M.leaf_tile(dark, light, tuple(min(q * 1.5, 220) for q in light), 3 + k), 0.12, 0.070, 1.0, unit=True)})
    return ['feuille_%d' % k for k in range(len(feuilles))]


def verrue(bag, mat, at, normal, r, seed=0, haut=0.42):
    """Écaille d'amanite : une croûte au contour irrégulier, bombée, posée de travers sur le chapeau."""
    rnd = np.random.default_rng(seed)
    n = L.unit(np.asarray(normal, float))
    s = L.unit(np.cross(n, (0.31, 0.20, 0.93)))
    u = np.cross(n, s)
    m = 11
    a = np.arange(m + 1) / m * math.tau
    rr = 1 + 0.17 * np.sin(2 * a + rnd.uniform(0, 6)) + 0.12 * np.sin(3 * a + rnd.uniform(0, 6)) + np.append(rnd.uniform(-0.13, 0.13, m), 0) * 1.0
    rr[-1] = rr[0]
    tilt = rnd.uniform(-0.28, 0.28, 2)
    rows = []
    for t, h in ((1.0, -0.16), (0.90, 0.42), (0.58, 0.90), (0.0, 1.0)):
        ring = np.cos(a)[:, None] * s * t + np.sin(a)[:, None] * u * t
        rise = h + (tilt[0] * np.cos(a) + tilt[1] * np.sin(a)) * t * (h > 0)
        rows.append(np.asarray(at, float) + ring * (rr * (0.6 + 0.4 * t) + 1 - (0.6 + 0.4 * t))[:, None] * r + n * (rise * haut * r)[:, None])
    P = np.array(rows)[:, ::-1]
    S = np.repeat(np.array([0.0, 0.3, 0.7, 1.0])[:, None], m + 1, 1) * r
    bag.nappe(mat, P, S, np.arange(m + 1) / m * r * 5)


# --- Armes ------------------------------------------------------------------------------------------

def dague_silex(lueur=LUEUR):
    """Dague de silex prise dans une racine ; des champignons luisants poussent à la garde."""
    regime(1.0)
    w = Perso('arme')
    rnd = np.random.default_rng(5)
    jag = {round(float(y), 3): 1 + 0.13 * float(rnd.uniform(-1, 1)) for y in np.linspace(0.085, 0.55, 26)}
    ys = np.array(list(jag))
    w.put('arme', R.lame_epee('lame', 'silex', 0.040, 0.085, 0.550, tip=0.240, thick=0.0150, fuller=0.0, tris=700, edge=lambda y: float(np.interp(y, ys, list(jag.values()))) * float(np.interp((y - 0.085) / 0.465, [0, 0.10, 0.35, 0.75, 1.0], [0.62, 0.95, 1.08, 0.94, 1.0]))))
    b = L.Kitbag()
    for k in range(4):   # quatre racines tressées en manche, qui serrent la pierre
        a0 = k / 4 * math.tau
        P = [(0.0125 * math.cos(a0 + t * 5.6) * (1 + 1.6 * max(t - 0.72, 0) / 0.28), -0.135 + 0.285 * t, 0.0110 * math.sin(a0 + t * 5.6)) for t in np.linspace(0, 1, 9)]
        racine(b, 'racine_brune', P, 0.0100, 0.0062, 6, 20, k, 0.12)
    for k in range(3):   # nœud du bas et radicelles
        a = k / 3 * math.tau
        racine(b, 'racine_brune', [(0, -0.128, 0), (0.022 * math.cos(a), -0.150, 0.018 * math.sin(a)), (0.012 * math.cos(a + 1), -0.182 - 0.012 * k, 0.012 * math.sin(a + 1))], 0.0130, 0.0024, 6, 8, 20 + k)
    K.ball(b, 'racine_brune', (0, -0.138, 0), 0.021, rows=5, sides=9)
    for s, n in ((-1, 3), (1, 4)):
        bouquet(b, (s * 0.026, 0.104, -0.004), (s * 0.9, 0.55, -0.35), n, 0.019, 3 + s, 0.018)
        feuille(b, 'feuille_0', (s * 0.012, 0.088, 0.010), (s * 0.8, 0.30, 0.45), (0, 0.6, 0.8), 0.062, 0.030)
    w.bag('arme', b, 46)
    matieres(w, lueur)
    w.paint(silex=silex())
    return w


# --- Le coprin : chapeau en cloche qui fond en encre ------------------------------------------------

CLOCHE = ((0.0, 1.0), (0.20, 0.985), (0.42, 0.93), (0.60, 0.80), (0.72, 0.62), (0.81, 0.42), (0.90, 0.20), (0.985, 0.03), (1.0, -0.03), (0.980, -0.06))
SOUS_CLOCHE = ((0.970, -0.045), (0.84, 0.16), (0.78, 0.26), (0.70, 0.24), (0.66, 0.12))


def normale(sur, a, u, e=0.03):
    """Vraie normale d'une surface sur(angle, part) : celle rendue par chapeau() est approchée."""
    p = sur(a, u)[0]
    d = sur(a, min(u + e, 1.0))[0] - sur(a, max(u - e, 0.0))[0]
    s = sur(a + 0.10, u)[0] - sur(a - 0.10, u)[0]
    n = L.unit(np.cross(d, s))
    w = sur(a, u)[1]
    return p, n if n @ w > 0 else -n, L.unit(d), L.unit(s)


def meches_coprin(bag, mat, sur, rangs=((0.30, 7), (0.46, 11), (0.60, 14), (0.74, 16), (0.86, 17)), long=0.060, large=0.034, seed=2):
    """Écailles hirsutes du coprin : elles descendent puis rebiquent."""
    rnd = random.Random(seed)
    for k, (u, count) in enumerate(rangs):
        for j in range(count):
            a = math.tau * (j + 0.5 * (k % 2) + rnd.uniform(-0.22, 0.22)) / count
            q, n, d, s = normale(sur, a, u + rnd.uniform(-0.03, 0.03))
            ln, wd = long * rnd.uniform(0.75, 1.25) * (0.75 + 0.35 * u), large * rnd.uniform(0.8, 1.2) / 2
            P = [q - d * 0.004 - n * 0.002, q + d * ln * 0.45 + n * 0.007, q + d * ln * 0.82 + n * 0.018, q + d * ln * 0.90 + n * 0.036]
            K.lame(bag, mat, np.array(P) + s * rnd.uniform(-0.004, 0.004), np.array([wd * 0.7, wd, wd * 0.62, wd * 0.08]), np.repeat(n[None], 4, 0), 0.22, rnd, True)


def coulures(bag, encre, goutte, sur, count=26, seed=3, long=(0.018, 0.085), yeux=None):
    """Le bord fond : filets d'encre, chacun avec sa goutte ; une goutte sur quatre luit.
    yeux : (angle, écart) où les filets restent courts, pour laisser voir le regard."""
    rnd = random.Random(seed)
    for k in range(count):
        a = math.tau * (k + rnd.uniform(-0.3, 0.3)) / count
        q = sur(a, 1.0)[0]
        w = np.array([math.sin(a), 0, -math.cos(a)])
        ln = rnd.uniform(*long) * (0.7 + 0.6 * (rnd.random() > 0.6))
        r = rnd.uniform(0.0060, 0.0105)
        if yeux and abs(abs((a + math.pi) % math.tau - math.pi) - yeux[0]) < yeux[1]:
            ln = min(ln, 0.010)
        P = [q + (0, 0.022, 0) - w * 0.006, q + (0, 0.002, 0) - w * 0.003, q + (0, -ln * 0.40, 0) - w * 0.002, q + (0, -ln, 0) - w * 0.002]
        L.tube(bag, encre, P, [r * 1.3, r * 2.0, r * 0.62, r * 0.40], 6, n=8, flat=0.72, up=np.cross(w, (0, 1.0, 0)))
        K.ball(bag, goutte if k % 4 == 1 else encre, P[-1] + np.array([0, -r * 0.7, 0]), r * 0.95, rows=4, sides=6, squash=1.25)


def fleche_spore(bag, at, way, long=0.60, r=0.0185, seed=1, lueur='lueur_spores', tige='racine_brune', plume='feuille_1'):
    """Flèche du sous-bois : hampe de racine, vesse-de-loup luisante au bout dans ses trois griffes."""
    rnd = random.Random(seed)
    w = L.unit(np.asarray(way, float))
    o = np.asarray(at, float)
    s = L.unit(np.cross(w, (0.31, 0.22, 0.93)))
    t = np.cross(w, s)
    L.tube(bag, tige, [o, o + w * long * 0.35 + s * 0.004, o + w * long * 0.7 - s * 0.003, o + w * long], [0.0060, 0.0052, 0.0050, 0.0068], 5, n=7)
    c = o + w * (long + r * 0.85)
    K.ball(bag, lueur, c, r, tuple(w), 6, 9, 1.12)
    for k in range(3):
        a = k / 3 * math.tau + rnd.uniform(0, 1)
        d = s * math.cos(a) + t * math.sin(a)
        L.tube(bag, tige, [o + w * (long - 0.012), c - w * r * 0.5 + d * r * 1.04, c + w * r * 0.55 + d * r * 0.98], [0.0048, 0.0036, 0.0010], 4, n=5)
    if plume:
        for k in range(3):
            a = k / 3 * math.tau
            d = s * math.cos(a) + t * math.sin(a)
            feuille(bag, plume, o + w * 0.012, w + d * 0.22, np.cross(w, d), 0.085, 0.030, 0.05, 0.10, rnd, 4)


def coprin_peau(at, haut, seed=4, clair=(150, 142, 124), roux=(106, 80, 54), encre=(15, 13, 18)):
    """Peau du coprin : roussie au sommet, blanche et fibreuse, puis grise, rose et noire au bord."""
    clair, roux, encre = (np.asarray(k, F) for k in (clair, roux, encre))
    o = np.asarray(at, F)

    def paint(t):
        q = t.P - o
        a = np.arctan2(q[:, 0], -q[:, 2])
        y = q[:, 1] / F(haut)
        n = L.pmap(lambda p: L.fbm(p * np.array([1, 0.35, 1], F), 34, 4, seed), t.P)
        fib = L.gnoise(np.stack([np.cos(a) * 42, np.sin(a) * 42, y * 5], 1).astype(F), seed + 1)
        c = clair * (0.88 + 0.20 * n + 0.14 * fib)[:, None]
        c = L.mix(c, roux * (1 + 0.3 * fib)[:, None], L.step(0.72, 0.98, y + 0.10 * n))
        c = L.mix(c, (142, 104, 96), np.exp(-(((y - 0.27 - 0.06 * n) / 0.09) ** 2)) * 0.55)
        run = L.gnoise(np.stack([np.cos(a) * 15, np.sin(a) * 15, y * 1.2], 1).astype(F), seed + 2)
        c = L.mix(c, encre, L.step(0.24, 0.04, y - 0.13 * run))
        inside = t.G > 2.5
        return np.where(inside[:, None], c * 0.35, c), 0.0006 * fib + 0.0004 * n
    return paint


def encre_noire(t):
    """Encre grasse, reflet bleu-vert."""
    n = L.pmap(lambda p: L.fbm(p, 40, 3, 3), t.P)
    return L.mix((10, 10, 14), (34, 44, 50), np.clip(L.step(0.0, 0.5, n) + 0.35 * L.step(0.2, 0.9, t.U), 0, 1)), 0.0003 * n


def plisse(center, haut, bas, plis=30, seed=5, clair=(170, 146, 122), encre=(14, 13, 18), radius=0.24):
    """Jupe plissée comme les lamelles du coprin : chair rose en haut, encre noire à l'ourlet."""
    clair, encre = np.asarray(clair, F), np.asarray(encre, F)

    def paint(t):
        a = np.arctan2(t.P[:, 0] - F(center[0]), -(t.P[:, 2] - F(center[1])))
        y = (t.P[:, 1] - F(bas)) / F(haut - bas)
        n = L.pmap(lambda p: L.fbm(p, 22, 3, seed), t.P)
        fib = L.gnoise(np.stack([np.cos(a) * 60, np.sin(a) * 60, y * 3], 1).astype(F), seed + 1)
        c = clair * (0.90 + 0.16 * n + 0.16 * fib)[:, None]
        c = L.mix(c, (122, 74, 72), np.exp(-(((y - 0.50 - 0.10 * n) / 0.17) ** 2)) * 0.60)
        run = L.gnoise(np.stack([np.cos(a) * 11, np.sin(a) * 11, y * 1.0], 1).astype(F), seed + 2)
        c = L.mix(c, encre, L.step(0.50, 0.16, y - 0.24 * run))
        c = c * (1 - 0.45 * L.step(-6, -60, t.C1))[:, None]
        return c, 0.0005 * fib
    return paint


def amadou(seed=6, low=(48, 35, 27), high=(104, 78, 56)):
    """Cuir d'amadou : feutre roux tiré d'un champignon, à cernes de croissance, velouté."""
    low, high = np.asarray(low, F), np.asarray(high, F)

    def paint(t):
        n = L.pmap(lambda p: L.fbm(p, 9, 4, seed), t.P)
        m = L.pmap(lambda p: L.fbm(p, 60, 3, seed + 1), t.P)
        ring = 0.5 + 0.5 * np.sin(t.P[:, 1] * 95 + 5.5 * n + 1.2 * np.sin(t.P[:, 0] * 30))
        c = L.mix(low, high, np.clip(0.42 + 0.60 * n + 0.22 * m + 0.26 * (ring - 0.5), 0, 1))
        c = L.mix(c, high * 1.18, L.step(0.70, 1.0, ring) * 0.18)
        c = L.mix(c, low * 0.55, L.step(-10, -90, t.C1) * 0.7)
        return c, 0.0007 * m + 0.0003 * ring
    return paint


def arc_racine(lueur=LUEUR):
    """Arc vivant : deux racines torsadées qui bourgeonnent, champignons luisants aux nœuds."""
    regime(1.0)
    w = Perso('arme')
    b = L.Kitbag()
    dos = lambda y: 0.30 * (abs(y) / 0.75) ** 1.7
    n = 34
    for s in (-1, 1):
        ys = np.linspace(-0.03, 0.75, n)
        for k in (0, 1):
            tw = ys / 0.75 * 7.6 + k * math.pi
            r = 0.0175 * (1 - 0.55 * (np.abs(ys) / 0.75) ** 1.3)
            off = r * 0.78 * np.clip((0.76 - ys) / 0.10, 0.0, 1.0)
            P = np.stack([off * np.cos(tw), s * ys, np.array([dos(y) for y in ys]) - 0.004 + off * np.sin(tw)], 1)
            L.tube(b, 'racine_brune', P, r * (1 + 0.14 * np.sin(np.arange(n) * 1.7 + k)), 6)
        for k, (y, lean, ln) in enumerate(((0.20, 0.9, 0.075), (0.36, -0.8, 0.090), (0.52, 0.7, 0.070), (0.63, -0.7, 0.055))):      # rameaux
            q = np.array([0.012 * (1 if lean > 0 else -1), s * y, dos(y) - 0.006])
            d = L.unit(np.array([lean, s * 0.9, -0.35]))
            racine(b, 'racine_brune', [q, q + d * ln * 0.55 + (0, 0, -0.006), q + d * ln + (0, s * 0.012, 0.004)], 0.0070, 0.0016, 5, 7, 11 * k + s + 3, 0.15)
            if k % 2 == 0:
                feuille(b, 'feuille_0', q + d * ln * 0.70, d + np.array([0.2 * lean, 0.3 * s, 0]), (0, 0.2, -1.0), 0.062, 0.032, 0.15, 0.14)
            else:
                champignon(b, q + d * ln * 0.60, L.unit(d + np.array([0, 0.5, -0.4])), 0.030, 0.0165, 40 + k + s, sides=10)
        for k, (y, side) in enumerate(((0.135, 1), (0.285, -1), (0.445, 1), (0.575, -1))):
            q = np.array([side * 0.014, s * y, dos(y) - 0.012])
            champignon(b, q, L.unit(np.array([side * 0.9, 0.55, -0.55])), 0.034 - 0.003 * k, 0.0215 - 0.0022 * k, 60 + k + 5 * s, sides=12)
        racine(b, 'racine_brune', [(0, s * 0.735, dos(0.735) - 0.004), (0, s * 0.752, 0.300), (0, s * 0.762, 0.284), (0, s * 0.748, 0.272)], 0.0080, 0.0030, 5, 9, 90 + s, 0.05)      # crochet de corde
    a = np.linspace(0, 9 * math.tau, 80)
    K.rope(b, 'corde', [(0.0285 * math.cos(q), 0.062 - 0.124 * k / 79, -0.004 + 0.0285 * math.sin(q)) for k, q in enumerate(a)], 0.0060, 80, sides=5)
    w.bag('arme', b, 50)
    b = L.Kitbag()
    fleche_spore(b, (0, -0.45, 0), (0, 1, 0), 0.86, 0.0260, 4)
    w.bag('fleche', b, 50)
    matieres(w, lueur)
    return w


# --- La vieille Amanite -----------------------------------------------------------------------------

TRAMETE = ((44, 28, 30), (104, 60, 40), (58, 62, 74), (146, 102, 60), (80, 44, 38), (96, 98, 100), (166, 128, 82), (66, 46, 44), (190, 176, 146))


def eventail(bag, mat, at, dehors, r, ouvert=2.6, seed=1, cols=9, rows=4, ecart=0.34, onde=0.10, epais=0.0036, roulis=0.0):
    """Chapeau de tramète en éventail, pendu par son pied : il s'écarte du corps et gondole.
    Tuile : S du pied au bord, V d'un côté à l'autre."""
    rnd = random.Random(seed)
    w = L.unit(np.asarray(dehors, float) * (1, 0, 1))
    s = np.cross((0, 1.0, 0), w)
    o = np.asarray(at, float)
    ph = rnd.uniform(0, 6)
    A_, T_ = np.linspace(-ouvert / 2, ouvert / 2, cols), np.linspace(0.05, 1, rows)
    G = np.zeros((rows, cols, 3))
    for i, t in enumerate(T_):
        for j, a in enumerate(A_):
            q = r * t * (1 + 0.07 * math.sin(3 * a + ph) * t) * (1 - 0.12 * abs(2 * a / ouvert) ** 3)
            out = 0.004 + ecart * q * math.cos(a * 0.55) + onde * r * t * t * math.sin(4.6 * a + ph)
            G[i, j] = o + s * math.sin(a + roulis) * q - (0, math.cos(a + roulis) * q, 0) + w * out
    n = np.cross(np.gradient(G, axis=0), np.gradient(G, axis=1))
    n = L.unit(n if (n * w).sum() > 0 else -n)
    S_, V_ = np.repeat(T_[:, None], cols, 1), np.linspace(0, 1, cols)
    for face in (1, -1):
        Q = G + n * epais * 0.5 * face
        way = np.cross(Q[1, 0] - Q[0, 0], Q[0, 1] - Q[0, 0]) @ n[0, 0] * face
        if way > 0:
            bag.nappe(mat, Q, S_, V_)
        else:
            bag.nappe(mat, Q[:, ::-1], S_[:, ::-1], V_[::-1])


def tramete_tile(seed=3, zones=TRAMETE):
    """Tramète versicolore : zones veloutées brunes, bleues, rousses, liseré crème."""
    zones = np.asarray(zones, F)

    def paint(u, v):
        q = np.stack([u * 5.0, v * 5.0, u * 0], 1).astype(F)
        n = L.fbm(q, 1.3, 3, seed)
        m = L.gnoise(np.stack([u * 60, v * 9, u * 0], 1).astype(F), seed + 1)
        w = np.clip(v + 0.05 * n + 0.010 * m, 0, 0.999) * len(zones)
        k = w.astype(int)
        f = w - k
        c = L.mix(zones[k], zones[np.minimum(k + 1, len(zones) - 1)], L.step(0.55, 1.0, f))
        c = c * (1 + 0.12 * m - 0.38 * np.exp(-(((f - 0.52) / 0.10) ** 2)))[:, None]
        return c * (0.72 + 0.28 * L.step(0.0, 0.3, v))[:, None]
    return paint


def _alveoles(p, seed=7):
    d1, d2, _ = L.cells(p * np.array([1.0, 0.68, 1.0], F), 18.5, seed, 0.70)
    return d2 - d1


def morille(name, at, r=0.118, haut=0.140, mat='lueur_morille', tris=3200, seed=7):
    """Tête de morille : cône creusé d'alvéoles profondes, crêtes serrées. Rend l'objet."""
    c = np.asarray(at, float)
    f = L.Field(L.ticks(c[0] - r * 1.25, c[0] + r * 1.25, 0.0036 * STEP), L.ticks(c[1] - haut * 1.15, c[1] + haut * 1.55, 0.0036 * STEP), L.ticks(c[2] - r * 1.25, c[2] + r * 1.25, 0.0036 * STEP))
    f.ell(c + (0, -0.18 * haut, 0), (r, haut * 0.80, r * 0.94), 0.02)
    f.ell(c + (0, 0.45 * haut, 0), (r * 0.66, haut * 0.86, r * 0.62), 0.06)
    f.ell(c + (0, -1.05 * haut, 0), (r * 0.62, haut * 0.32, r * 0.60), 0.015, None, 'cut')
    f.push(lambda q, n: -0.0230 * L.step(0.06, 0.34, _alveoles(q, seed)) + 0.0018 * L.fbm(q, 60, 2, 3), None, None, 0.040)
    return f.object(name, mat, tris, tidy=False)


def morille_peau(lueur=LUEUR, seed=7, crete=((64, 46, 32), (150, 126, 88))):
    """Crêtes brunes, fond des alvéoles qui luit."""
    clair, milieu, creux = (np.asarray(k, F) for k in lueur)

    def paint(t):
        w = L.pmap(lambda q: _alveoles(q, seed), t.P)
        n = L.pmap(lambda q: L.fbm(q, 50, 3, 4), t.P)
        m = L.pmap(lambda q: L.gnoise(q * F(260), 5), t.P)
        c = L.mix(crete[0], crete[1], np.clip(0.55 + 0.7 * n + 0.25 * m, 0, 1))
        c = L.mix(c, creux, L.step(0.07, 0.17, w))
        c = L.mix(c, milieu, L.step(0.15, 0.32, w + 0.05 * n))
        return L.mix(c, clair, L.step(0.34, 0.66, w + 0.12 * n) * 0.9), 0.0004 * m
    return paint


def petit(bag, at, way, haut, r, regard=(0, 0, 1.0), seed=1, peau='chapeau_petit', chair='chair_petit', yeux='lueur_petit'):
    """Un des petits de l'Amanite : un champignon dodu à deux yeux ronds et sa bouche en o."""
    rnd = random.Random(seed)
    o, w = np.asarray(at, float), L.unit(np.asarray(way, float))
    g = np.asarray(regard, float)
    g = L.unit(g - w * (g @ w))
    s = np.cross(w, g)
    q = r * 0.52
    L.tube(bag, chair, [o - w * 0.02, o + w * haut * 0.35, o + w * haut * 0.72, o + w * haut], [q * 1.10, q * 1.16, q * 0.96, q * 0.80], 10, n=7)
    M_ = np.stack([np.cross(w, -g) * -1, w, -g], 1)
    c = L.Kitbag()
    R.tourne(c, peau, [(0.0, r * 0.80), (r * 0.42, r * 0.72), (r * 0.80, r * 0.42), (r, r * 0.04), (r * 0.96, -r * 0.08), (r * 0.60, 0.0), (0.0, r * 0.04)], 14, inner=0.0, warp=lambda a, d, y: (0.03 * d * math.sin(3 * a + seed), 0.0))
    H.fusionne(bag, c, o + w * haut, M_)
    e = o + w * haut * 0.60
    for k in (-1, 1):
        K.ball(bag, yeux, e + g * q * 0.93 + s * k * q * 0.42, q * rnd.uniform(0.17, 0.23), tuple(g), 4, 7, 0.7)
    K.ball(bag, 'noir_petit', e + g * q * 0.98 - w * q * 0.42, q * 0.13, tuple(g), 4, 6, 0.5)


def berceau(bag, ecorce_, mousse, at, axe, r=0.112, long=0.225, seed=3):
    """Écorce roulée en berceau, ouverte vers l'extérieur, au bord déchiré."""
    s = L.Kitbag()
    A_ = np.linspace(math.pi - 2.15, math.pi + 2.15, 15)
    rnd = np.random.default_rng(seed)
    haut_ = rnd.uniform(-0.030, 0.022, 15)
    G = np.array([[(r * (1 + 0.10 * t) * math.sin(a), long * t + haut_[j] * (t > 0.99), r * 0.92 * (1 + 0.10 * t) * math.cos(a) * -1) for j, a in enumerate(A_)] for t in (0.0, 0.33, 0.66, 1.0)])
    n = L.unit(G * (1, 0, 1))
    H.coque(s, ecorce_, G[::-1], 0.013, n[::-1])
    fond_ = np.array([[(r * q * math.sin(a), 0.006, -r * 0.92 * q * math.cos(a)) for a in np.linspace(-math.pi, math.pi, 13)] for q in (0.02, 1.0)])
    H.coque(s, ecorce_, fond_, 0.012, np.broadcast_to(np.array([0, -1.0, 0]), fond_.shape))
    K.closed_tube(s, mousse, [(r * 0.86 * math.sin(a), long * 0.40 + 0.006 * math.sin(5 * a), -r * 0.78 * math.cos(a)) for a in np.arange(18) / 18 * math.tau], [0.026 + 0.005 * math.sin(4 * a) for a in np.arange(18) / 18 * math.tau], 6, (0, 1.0, 0))
    M_ = np.asarray(axe, float)
    H.fusionne(bag, s, at, M_)
    return lambda x, y, z: np.asarray(at, float) + M_ @ np.array([x, y, z], float)


def masse_morille(lueur=LUEUR):
    """Masse de l'Amanite : une morille grosse comme une tête, serrée dans trois racines griffues."""
    regime(1.0)
    w = Perso('arme')
    c = np.array([0.0, 0.850, 0.0])
    w.put('arme', morille('morille', c, 0.122, 0.142))
    b = L.Kitbag()
    for k in range(3):                                                    # racines torsadées, puis griffes
        ph = k * math.tau / 3
        P = [(0.0125 * math.cos(ph + y * 11), y, 0.0125 * math.sin(ph + y * 11)) for y in np.linspace(-0.165, 0.660, 12)]
        d = np.array([math.cos(ph + 0.4), 0, math.sin(ph + 0.4)])
        P += [d * 0.052 + (0, 0.712, 0), d * 0.118 + (0, 0.752, 0), d * 0.150 + (0, 0.835, 0), d * 0.152 + (0, 0.915, 0), d * 0.186 + (0, 0.985, 0)]
        n = 44
        Q = L.spline(np.array(P, float), n)
        rr = np.interp(np.linspace(0, 1, n), [0, 0.62, 0.74, 0.90, 1.0], [0.0125, 0.0135, 0.0160, 0.0125, 0.0010]) * (1 + 0.12 * np.sin(np.arange(n) * 1.7 + k))
        L.tube(b, 'racine_brune', Q, rr, 6)
        for f, side in ((0.80, 1), (0.90, -1)):                             # épines des griffes
            i = int(f * (n - 1))
            L.tube(b, 'racine_brune', [Q[i], Q[i] + d * 0.026 + (0, 0.012 * side, 0), Q[i] + d * 0.050 + (0, 0.030 * side, 0)], [0.0100, 0.0062, 0.0008], 5, n=4)
    a = np.linspace(0, 9 * math.tau, 72)
    K.rope(b, 'corde', [(0.0275 * math.cos(q), 0.075 - 0.150 * k / 71, 0.0275 * math.sin(q)) for k, q in enumerate(a)], 0.0066, 72, sides=5)
    bouquet(b, (0.020, 0.668, -0.018), (0.55, 0.75, -0.55), 4, 0.026, 8, 0.026)
    bouquet(b, (-0.022, 0.560, 0.012), (-0.8, 0.6, 0.3), 3, 0.019, 12, 0.018)
    bouquet(b, (0.016, 0.300, -0.018), (0.5, 0.5, -0.8), 2, 0.016, 15, 0.014)
    for at, way, ln in (((0.018, 0.610, 0.010), (0.8, 0.5, 0.5), 0.085), ((-0.018, 0.640, -0.012), (-0.8, 0.4, -0.6), 0.075), ((0.0, 0.200, 0.022), (0.2, 0.6, 1.0), 0.060)):
        feuille(b, 'feuille_0', at, way, np.array([-way[2], 0.6, way[0]]), ln, ln * 0.52)
    K.snail(b, 'escargot_coquille', 'escargot_corps', (-0.024, 0.430, -0.010), (-0.8, 0.0, -0.5), (0.1, 1.0, 0.0), 0.020)
    w.bag('arme', b, 50)
    matieres(w, lueur)
    w.paint(lueur_morille=morille_peau(lueur))
    w.finesse('arme_lueur_morille', 1.2)
    return w


def dessin_oeil(x, y):
    """Distance (m) au dessin gravé sur le bouclier : un œil qui voit tout, trois champignons."""
    d = np.full(len(x), 1.0, F)

    def trait(pts, w):
        nonlocal d
        P = np.asarray(pts, F)
        for a, b in zip(P, P[1:]):
            ab = b - a
            k = np.clip(((x - a[0]) * ab[0] + (y - a[1]) * ab[1]) / F(ab @ ab + 1e-9), 0, 1)
            d = np.minimum(d, np.hypot(x - a[0] - k * ab[0], y - a[1] - k * ab[1]) - F(w))
    s = np.linspace(-1, 1, 17)
    for e in (-1, 1):                                                     # paupières
        trait([(0.188 * q, 0.020 + e * 0.098 * (1 - q * q) ** 0.8) for q in s], 0.0040)
    trait([(0.205 * q, 0.026 + 0.128 * (1 - q * q) ** 0.8) for q in s[2:-2]], 0.0026)
    for k in range(11):                                                   # cils en racines
        a = -1.15 + 2.30 * k / 10
        r0, r1 = 0.150, 0.198 + 0.020 * (k % 2)
        trait([(1.05 * r0 * math.sin(a), 0.026 + r0 * math.cos(a)), (1.05 * r1 * math.sin(a + 0.05), 0.026 + r1 * math.cos(a + 0.05))], 0.0030)
    for cx, cy, g in ((0.0, -0.212, 0.066), (-0.128, -0.150, 0.046), (0.130, -0.152, 0.048)):    # champignons
        a = np.linspace(-math.pi / 2, math.pi / 2, 11)
        trait([(cx + g * math.sin(q), cy + g * 0.80 * math.cos(q)) for q in a] + [(cx - g, cy)], 0.0032)
        trait([(cx - g * 0.20, cy), (cx - g * 0.26, cy - g * 0.95), (cx + g * 0.26, cy - g * 0.95), (cx + g * 0.20, cy)], 0.0028)
        for q in (-0.45, 0.05, 0.50):
            trait([(cx + g * q, cy + g * 0.36), (cx + g * (q + 0.02), cy + g * 0.37)], g * 0.075)
    return d


def bouclier_grave(lueur=LUEUR):
    """Bouclier de l'Amanite : un polypore plus large qu'elle. Sur sa face pâle, elle a gravé un œil
    qui voit tout ; une vesse-de-loup luisante en fait la prunelle."""
    regime(1.0)
    w = Perso('bouclier')
    tour = lambda a: 0.336 * (1 + 0.030 * np.sin(3 * a + 0.6) + 0.022 * np.sin(5 * a + 2.0) + 0.012 * np.sin(9 * a))
    bord = lambda X_, Y: tour(np.arctan2(X_, Y + F(0.030))) * F(1.0) - np.hypot(X_, (Y + F(0.030)) * F(0.93))
    creux = lambda X_, Y: -0.044 * (1 - np.clip((X_ / 0.35) ** 2 + ((Y + 0.03) / 0.38) ** 2, 0, 1))
    f = L.Field(L.ticks(-0.385, 0.385, 0.0046 * STEP), L.ticks(-0.440, 0.395, 0.0046 * STEP), L.ticks(-0.104, 0.052, 0.0040 * STEP))

    def dalle(X_, Y, Z):
        e = bord(X_, Y)
        gros = F(0.0085) + F(0.0155) * np.exp(-((e - F(0.016)) / F(0.022)) ** 2).astype(F)     # lèvre épaisse du bord
        return np.maximum(-e, np.abs(Z - creux(X_, Y)) - gros).astype(F)
    f.shape(dalle, [a[0] for a in f.ax], [a[-1] for a in f.ax], 0.004)
    f.push(lambda q, n: 0.0016 * L.fbm(q, 16, 3, 5) + 0.0030 * np.sin(bord(q[:, 0], q[:, 1]) * 210 + 1.5 * L.gnoise(q * F(14), 3)) * L.step(0.075, 0.030, bord(q[:, 0], q[:, 1])), None, None, 0.03)
    w.put('bouclier', f.object('conque', 'chair_polypore', 2700, tidy=False))
    b = L.Kitbag()
    z = lambda x, y: float(creux(F(x), F(y)))
    centre = np.array([0.0, 0.018, z(0, 0.018) - 0.006])
    s_ = L.Kitbag()
    R.tourne(s_, 'lueur_prunelle', [(0.0, 0.038), (0.022, 0.034), (0.042, 0.022), (0.054, 0.006), (0.058, -0.004)], 22, inner=0.0)
    H.fusionne(b, s_, centre, X_vers((0, 0, -1.0)))
    K.closed_tube(b, 'racine_brune', [centre + (0.060 * math.sin(a), 0.060 * math.cos(a), 0.001) for a in np.arange(22) / 22 * math.tau], [0.0085 + 0.0018 * math.sin(5 * a) for a in np.arange(22) / 22 * math.tau], 6, (0, 0, 1.0))
    au_bord = lambda a, k=0.97, out=0.0: np.array([tour(a) * k * math.sin(a), tour(a) * k * math.cos(a) / 0.93 - 0.030, z(tour(a) * k * math.sin(a), tour(a) * k * math.cos(a) / 0.93 - 0.030) - out])
    for a, n_, size, seed in ((2.35, 5, 0.034, 3), (-2.75, 3, 0.027, 6), (-0.95, 4, 0.030, 9), (0.62, 3, 0.024, 12)):   # champignons du bord
        q = au_bord(a, 0.95, 0.018)
        bouquet(b, q, L.unit(np.array([math.sin(a) * 0.7, math.cos(a) * 0.5 + 0.5, -0.75])), n_, size, seed, 0.034)
    K.snail(b, 'escargot_coquille', 'escargot_corps', au_bord(1.45, 0.86, 0.014), (0.1, 0.1, -1.0), (0.2, 1.0, 0.0), 0.034)
    for s in (-1, 1):                                                     # les racines qui le portent débordent en haut
        racine(b, 'racine_brune', [(s * 0.050, 0.10, 0.030), (s * 0.085, 0.27, 0.030), (s * 0.102, 0.348, 0.012), (s * 0.128, 0.346, -0.036), (s * 0.158, 0.285, -0.056), (s * 0.176, 0.225, -0.052)], 0.020, 0.005, 6, 24, 5 + s, 0.14, 2)
        racine(b, 'racine_brune', [(s * 0.070, -0.12, 0.030), (s * 0.150, -0.28, 0.030), (s * 0.215, -0.335, 0.000), (s * 0.240, -0.285, -0.048)], 0.017, 0.005, 6, 18, 9 + s, 0.14, 2)
    for y in (0.12, -0.12):                                               # énarmes
        L.tube(b, 'racine_brune', [(-0.090, y, 0.012), (-0.062, y, 0.050), (0.0, y, 0.060), (0.062, y, 0.050), (0.090, y, 0.012)], [0.016] * 5, 6, n=9)
    w.bag('bouclier', b, 50)

    def chair(t):
        x, y = t.P[:, 0], t.P[:, 1]
        devant = (t.N[:, 2] < 0.15)
        e = bord(x, y)
        n = L.pmap(lambda q: L.fbm(q, 11, 4, 4), t.P)
        m = L.pmap(lambda q: L.fbm(q, 48, 3, 5), t.P)
        pores = L.pmap(lambda q: L.gnoise(q, 6), t.P * F(520)) * t.fine(0.0022)
        c = L.mix((112, 98, 76), (172, 156, 126), np.clip(0.58 + 0.75 * n + 0.18 * m + 0.10 * pores, 0, 1))
        c = L.mix(c, (96, 58, 40), np.clip(L.step(0.10, 0.55, n - 0.5 * m) * 0.45, 0, 1))
        k = e + 0.006 * m                                                  # croûte brune zonée au bord
        zone = 0.5 + 0.5 * np.sin(k * 420)
        crust = L.mix((46, 29, 24), (126, 78, 46), np.clip(zone * 0.8 + 0.5 * m, 0, 1))
        c = L.mix(c, crust, L.step(0.066, 0.052, k))
        c = L.mix(c, (186, 168, 130), np.exp(-(((e - 0.004) / 0.006) ** 2)) * 0.6)
        g = dessin_oeil(x, y) + 0.0010 * m
        iris = np.abs(np.hypot(x, y - F(0.018)) - F(0.074)) - F(0.0022)
        ligne = L.step(0.0009, -0.0009, np.minimum(g, iris)) * devant * L.step(0.062, 0.072, e)
        c = L.mix(c, (118, 78, 52), np.exp(-((np.maximum(np.minimum(g, iris), 0) / 0.0042) ** 2)) * devant * L.step(0.062, 0.072, e) * 0.35)
        c = L.mix(c, (42, 25, 20), ligne * (0.92 + 0.3 * m))
        dos_ = L.mix((40, 27, 22), (92, 62, 42), np.clip(0.5 + 0.9 * n + 0.3 * np.sin(e * 260), 0, 1))
        c = np.where(devant[:, None], c, dos_)
        return c, 0.0006 * m - 0.0016 * ligne + 0.0003 * pores
    matieres(w, lueur)

    def prunelle(t):
        x, y = t.P[:, 0], t.P[:, 1] - F(0.018)
        q = np.hypot(x, y)
        a = np.arctan2(x, y)
        n = L.gnoise(np.stack([np.cos(a) * 9, np.sin(a) * 9, q * 30], 1).astype(F), 4)
        c = L.mix(lueur[0], lueur[1], np.clip(L.step(0.010, 0.040, q) + 0.25 * n, 0, 1))
        c = L.mix(c, lueur[2], L.step(0.038, 0.056, q))
        fente = np.abs(x) - F(0.0100) * np.sqrt(np.maximum(1 - (y / F(0.044)) ** 2, 0))
        return L.mix(c, (6, 10, 12), L.step(0.0012, -0.0008, fente)), np.zeros(len(t), F)
    w.paint(chair_polypore=chair, lueur_prunelle=prunelle)
    w.finesse('bouclier_lueur_prunelle', 1.5)
    return w


def X_vers(axe, haut=(0, 1, 0)):
    """Comme cuisine.vers : l'axe y d'un objet tourné vers axe, son devant (-z) vers haut."""
    n = L.unit(np.asarray(axe, float))
    u = np.asarray(haut, float)
    u = L.unit(u - n * (u @ n))
    return np.stack([np.cross(n, -u), n, -u], 1)
