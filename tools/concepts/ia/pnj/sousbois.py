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
LUEUR = ((206, 236, 214), (58, 178, 156), (12, 74, 78))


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


def champi_tile(lueur=LUEUR, pointe=(232, 246, 226), seed=2):
    """Petit chapeau luisant : cœur clair, bord profond, points plus vifs ; dessous en lamelles."""
    return M.cap_tile(lueur[1], lueur[2], pointe, lueur[0], seed, 0.40)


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
