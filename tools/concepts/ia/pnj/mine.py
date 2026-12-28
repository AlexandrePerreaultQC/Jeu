"""Les gobelins des galeries : cristaux qui luisent, hotte d'osier, outils de mineur, chandelles à
réflecteur, rat apprivoisé, fourrures à queues. Formes, matières et armes de la bande."""
import math

import numpy as np

from atelier import *
import armures as R
import attirail as X
import base as B
import habits as H
import poils as W
import teintes as E

# Teintes de la lueur : (cœur, plein, bord)
VIOLET = ((214, 190, 236), (122, 66, 186), (38, 18, 78))


# --- Cristaux ---------------------------------------------------------------------------------------

def cristal(bag, mat, at, way, long, r, seed=1, sides=6, bout=0.26, biseau=0.35):
    """Prisme à six pans, sommet taillé de travers. S : 0 au pied, 1 à la pointe ; V : un pan par
    unité. À poser avec un angle de lissage faible (18) pour garder des arêtes vives."""
    rnd = np.random.default_rng(seed)
    w = L.unit(np.asarray(way, float))
    s = L.unit(np.cross(w, (0.31, 0.22, 0.93)))
    t = np.cross(w, s)
    a = np.arange(sides) / sides * math.tau + rnd.uniform(0, 6)
    q = 1 + rnd.uniform(-0.16, 0.16, sides)
    o = np.asarray(at, float)
    ring = lambda h, k, tilt=0.0: np.array([o + w * (h + tilt * long * math.cos(b - a[0])) + (s * math.cos(b) + t * math.sin(b)) * r * k * q[i] for i, b in enumerate(a)])
    tip = o + w * long + (s * rnd.uniform(-1, 1) + t * rnd.uniform(-1, 1)) * r * biseau
    top = np.array([tip + (p - tip) * 0.03 for p in ring(long * (1 - bout), 1.0)])
    P = np.array([ring(0, 0.80), ring(long * 0.30, 0.96), ring(long * (1 - bout), 1.0, 0.05), top])
    bag.grid(mat, P, np.array([0.0, 0.30, 1 - bout, 1.0]), np.arange(sides + 1, dtype=float), closed=True, caps=True)


def grappe(bag, mat, at, normal, count=7, long=0.090, r=0.015, seed=1, etale=0.034, ouvert=0.75, gangue=None):
    """Touffe de cristaux qui sortent d'un même pied ; gangue : matière de la roche au pied."""
    rnd = np.random.default_rng(seed)
    n = L.unit(np.asarray(normal, float))
    s = L.unit(np.cross(n, (0.31, 0.22, 0.93)))
    t = np.cross(n, s)
    o = np.asarray(at, float)
    for k in range(count):
        a, q = k * 2.4 + rnd.uniform(-0.3, 0.3), math.sqrt(k / max(count - 1, 1))
        d = s * math.cos(a) + t * math.sin(a)
        ln = long * (1.0 - 0.52 * q) * rnd.uniform(0.82, 1.18)
        cristal(bag, mat, o + d * etale * q * 0.8 - n * 0.010, L.unit(n + d * ouvert * q), ln, r * (1.0 - 0.38 * q) * rnd.uniform(0.85, 1.15), seed * 13 + k)
    if gangue:
        for k in range(6):
            a = k / 6 * math.tau + rnd.uniform(-0.3, 0.3)
            d = s * math.cos(a) + t * math.sin(a)
            caillou(bag, gangue, o + d * etale * 0.95, n, r * rnd.uniform(1.0, 1.5), seed + k)


def caillou(bag, mat, at, normal, r, seed=1):
    """Éclat de roche à facettes."""
    rnd = np.random.default_rng(seed)
    n = L.unit(np.asarray(normal, float))
    s = L.unit(np.cross(n, (0.31, 0.22, 0.93)))
    t = np.cross(n, s)
    a = np.arange(6) / 6 * math.tau
    P = []
    for h, k in ((0.75, 0.10), (0.62, 0.62), (0.10, 1.0), (-0.45, 0.80)):
        P.append([np.asarray(at, float) + n * r * h * rnd.uniform(0.85, 1.1) + (s * math.cos(b) + t * math.sin(b)) * r * k * rnd.uniform(0.78, 1.15) for b in a])
    bag.grid(mat, np.array(P), np.linspace(0, r * 2, 4), np.linspace(0, r * 6, 7), closed=True, caps=True)


# --- Outils et bagages ------------------------------------------------------------------------------

def hotte(bag, osier, bord, at, r=(0.098, 0.142), haut=0.300, profond=0.82, sides=28, pente=0.0):
    """Hotte d'osier évasée, plate du côté du dos (-z), bord torsadé ; at : milieu du fond."""
    s = L.Kitbag()
    plat = lambda a: 1 - 0.16 * math.exp(-((a if a < math.pi else a - math.tau) / 0.75) ** 2)

    def warp(a, q, y):
        return q * (plat(a) - 1), 0.0
    k = lambda y: r[0] + (r[1] - r[0]) * (y / haut) ** 0.85
    R.tourne(s, osier, [(k(haut), haut), (k(haut * 0.8), haut * 0.8), (k(haut * 0.55), haut * 0.55), (k(haut * 0.28), haut * 0.28), (k(0.012), 0.012), (r[0] * 0.90, 0.0), (0.0, 0.0)], sides, (0, 0, 0), 1.0, profond, 0.007, warp)
    ring = lambda y, e: [(k(y) * plat(a) * math.sin(a) * e, y, -k(y) * plat(a) * profond * math.cos(a) * e) for a in np.arange(36) / 36 * math.tau]
    base = np.array(ring(haut, 1.0))
    out = L.unit(base * (1, 0, 1))
    for e in (0, 1):   # bord torsadé
        b = np.arange(36) / 36 * math.tau * 12 + e * math.pi
        K.closed_tube(s, bord, base + out * (0.006 * np.cos(b))[:, None] + np.array([0, 1.0, 0]) * (0.006 * np.sin(b))[:, None], 0.0066, 5, out)
    for y in (0.03, haut * 0.52):
        K.closed_tube(s, bord, ring(y, 1.035), 0.0060, 5, (0, 1.0, 0))
    H.fusionne(bag, s, at, L.turn(pente, 0, 0))
    return lambda x, y, z: np.asarray(at, float) + L.turn(pente, 0, 0) @ np.array([x, y, z], float)


def pic(bag, fer, bois, at, way, normal, tete=0.20, manche=0.42, r=0.0125):
    """Pic de mineur : tête courbe à deux pointes, manche passé dans l'œil. way : du bas du manche
    vers la tête ; normal : perpendiculaire au plan du pic."""
    s = L.Kitbag()
    L.tube(s, bois, [(0, -manche, 0), (0.004, -manche * 0.5, 0), (0, 0.022, 0)], [r * 1.15, r * 0.92, r], 7, n=7)
    for e in (-1, 1):
        P = [(0, 0.0, 0), (e * tete * 0.30, 0.004, 0), (e * tete * 0.68, -0.018, 0), (e * tete, -0.060, 0)]
        L.tube(s, fer, P, [0.0185, 0.0150, 0.0105, 0.0010], 4, n=9, flat=0.85, up=(0, 1.0, 0))
    R.tourne(s, fer, [(0.0200, 0.024), (0.0225, 0.016), (0.0225, -0.020), (0.0195, -0.030)], 8, inner=0.004)
    n = L.unit(np.asarray(normal, float))
    u = np.asarray(way, float)
    u = L.unit(u - n * (u @ n))
    H.fusionne(bag, s, at, np.stack([np.cross(u, -n), u, -n], 1))


def maillet(bag, fer, bois, at, normal, up=(0, 1, 0), taille=1.0):
    """Massette de carrier pendue par le manche, tête en bas."""
    s = L.Kitbag()
    L.tube(s, bois, [(0, 0.030, 0), (0, -0.075, 0), (0, -0.150, 0)], [0.0092, 0.0080, 0.0092], 6, n=4)
    G = [[(x, -0.158 + 0.021 * math.cos(a) * k, 0.021 * math.sin(a) * k) for a in np.arange(8) / 8 * math.tau + math.pi / 8] for x, k in ((-0.046, 0.86), (-0.041, 1.0), (-0.012, 0.92), (0.012, 0.92), (0.041, 1.0), (0.046, 0.86))]
    s.grid(fer, np.array(G), np.array([0, 0.007, 0.036, 0.060, 0.089, 0.096]), np.linspace(0, 0.14, 9), closed=True, caps=True)
    H.fusionne(bag, s, at, X.repere(normal, up), taille)


def burin(bag, fer, at, normal, up=(0, 1, 0), long=0.150, r=0.0078):
    """Burin (ou fiche de mine) pendu, pointe en bas."""
    s = L.Kitbag()
    L.tube(s, fer, [(0, 0.004, 0), (0, -0.010, 0), (0, -long * 0.62, 0), (0, -long, 0)], [r * 1.30, r, r * 0.92, r * 0.25], 6, n=6)
    H.fusionne(bag, s, at, X.repere(normal, up))


def chandelle_reflecteur(bag, laiton, cire, meche, flamme, at, normal, up=(0, 1, 0), taille=1.0, seed=3, miroir='lueur_miroir'):
    """Lampe de mineur : petite coupelle, chandelle coulée, miroir poli derrière la flamme.
    Rend le milieu du miroir, pour poli()."""
    s = L.Kitbag()
    R.tourne(s, laiton, [(0.030, 0.012), (0.031, 0.004), (0.024, -0.004), (0.0, -0.006)], 14, (0, 0, -0.026), inner=0.0022)
    X.bougie(s, cire, meche, flamme, (0, 0.002, -0.026), 0.0135, 0.040, seed, size=1.55)
    m = L.Kitbag()
    R.tourne(m, laiton, [(0.0, -0.010), (0.022, -0.008), (0.040, 0.000), (0.052, 0.010), (0.056, 0.012), (0.057, 0.008)], 20, inner=0.0025)
    R.tourne(m, miroir, [(0.0, -0.0150), (0.022, -0.0126), (0.040, -0.0046), (0.0508, 0.0060)], 20, inner=0.0008)      # devant le laiton : l'axe du miroir va vers l'arrière
    M_ = np.stack([(1.0, 0, 0), (0, 0, 1.0), (0, -1.0, 0)], 1)       # l'axe du miroir vers l'avant
    H.fusionne(s, m, (0, 0.060, 0.004), M_)
    L.tube(s, laiton, [(0, -0.004, -0.004), (0, 0.016, 0.006), (0, 0.050, 0.010)], 0.0050, 5, n=4)
    turn_ = X.repere(normal, up)
    H.fusionne(bag, s, at, turn_, taille)
    return np.asarray(at, float) + turn_ @ np.array([0, 0.060, 0.004]) * taille


def poli(center, r=0.062, clair=(196, 140, 62), bord=(70, 44, 18)):
    """Miroir de laiton qui renvoie la flamme : clair au milieu, rayé en rond."""
    o = np.asarray(center, F)

    def paint(t):
        q = np.linalg.norm(t.P - o, axis=1) / F(r)
        n = L.pmap(lambda p: L.fbm(p, 60, 3, 4), t.P)
        ring = np.sin(q * 60 + 3 * n)
        c = L.mix(clair, bord, np.clip(q * 0.95 + 0.22 * n, 0, 1))
        return c * (0.94 + 0.07 * ring)[:, None], np.zeros(len(t), F)
    return paint


def rat(name='rat', mat='poil_rat', tris=620):
    """Rat assis, modelé face à -z, l'origine sous le ventre (à poser). Rend (objet, volume, repères)."""
    f = L.Field(*[L.ticks(a, b, 0.0026 * STEP) for a, b in ((-0.052, 0.052), (-0.022, 0.120), (-0.128, 0.078))])
    f.ell((0, 0.034, 0.022), (0.036, 0.034, 0.044), 0.02)
    f.ell((0, 0.046, -0.022), (0.028, 0.030, 0.036), 0.024)
    f.ell((0, 0.064, -0.056), (0.0205, 0.0205, 0.027), 0.018)
    f.path([(0, 0.063, -0.070), (0, 0.058, -0.092), (0, 0.054, -0.108)], [0.0150, 0.0090, 0.0042], 0.010, 8)
    f.ell((0.017, 0.086, -0.046), (0.0115, 0.0125, 0.0035), 0.004, (0.2, 0.5, 0.2), both=True)
    f.ell((0.0175, 0.087, -0.049), (0.0080, 0.0090, 0.0030), 0.002, (0.2, 0.5, 0.2), 'cut', both=True)
    f.ell((0.029, 0.018, 0.030), (0.014, 0.018, 0.024), 0.010, both=True)
    f.path([(0.018, 0.034, -0.040), (0.020, 0.012, -0.052), (0.019, 0.000, -0.064)], [0.0095, 0.0062, 0.0050], 0.008, 6, both=True)
    f.path([(0.030, 0.004, 0.022), (0.029, -0.002, 0.000), (0.028, -0.002, -0.014)], [0.0080, 0.0068, 0.0040], 0.008, 6, both=True)
    f.push(lambda p, n: 0.0016 * L.fbm(p * np.array([1, 1, 0.35], F), 110, 2, 3), None, None, 0.012)
    ob = f.object(name, mat, tris)
    return ob, f, dict(oeil=((0.0145, 0.070, -0.071), (0.75, 0.35, -0.6)), museau=(0, 0.0545, -0.1105), queue=(0, 0.018, 0.062))


def poser_rat(p, piece, bag, at, regard, up=(0, 1, 0), taille=1.0, queue=None, nom='rat', oeil='lueur_rat'):
    """Un rat vivant posé quelque part : corps, yeux qui luisent, moustaches, longue queue nue."""
    ob, f, m = rat(nom)
    M_ = X.repere(regard, up)
    L.place(ob, np.asarray(at, float), scale=taille, matrix=M_)
    p.put(piece, ob)
    s = L.Kitbag()
    (x, y, z), n = m['oeil']
    for e in (-1, 1):
        K.ball(s, oeil, (e * x, y, z), 0.0052, rows=4, sides=7)
        for k in range(3):
            q = np.array([e * 0.006, 0.055 + 0.002 * k, -0.100])
            L.tube(s, 'griffe', [q, q + np.array([e * 0.020, 0.004 * (k - 1), -0.004]), q + np.array([e * 0.034, 0.008 * (k - 1) - 0.004, 0.004])], [0.0009, 0.0007, 0.0003], 3, n=3)
        L.tube(s, 'griffe', [(e * 0.0022, 0.0500, -0.1055), (e * 0.0020, 0.0420, -0.1050)], [0.0016, 0.0008], 4, n=2)
    K.ball(s, 'queue_rat', m['museau'], 0.0046, rows=4, sides=6)
    tail = queue or [(0, 0.012, 0.085), (0.020, 0.002, 0.120), (0.052, 0.000, 0.120), (0.070, 0.004, 0.090)]
    P = np.array([m['queue']] + list(tail), float)
    L.tube(s, 'queue_rat', P, [0.0078, 0.0062, 0.0050, 0.0038, 0.0012], 6, n=16)
    H.fusionne(bag, s, at, M_, taille)
    return f


def queues(bag, mat, points, normals, long=0.150, r=0.0078, seed=1):
    """Queues de rat qui pendent d'un col : tubes nus, annelés, au bout pointu."""
    rnd = np.random.default_rng(seed)
    for k, (q, n) in enumerate(zip(points, normals)):
        ln, s = long * rnd.uniform(0.75, 1.2), rnd.uniform(-0.03, 0.03)
        q, n = np.asarray(q, float), np.asarray(n, float)
        P = [q, q + n * 0.018 + (0, -ln * 0.25, 0), q + n * 0.022 + (s, -ln * 0.62, 0), q + n * 0.012 + (s * 2.2, -ln, 0)]
        L.tube(bag, mat, P, [r, r * 0.80, r * 0.52, r * 0.12], 5, n=9)


# --- Peinture ---------------------------------------------------------------------------------------

def quartz(lueur=VIOLET, seed=4, force=1.0):
    """Cristal éclairé du dedans : pied sombre, voiles laiteux, arêtes et pointe presque blanches."""
    core, mid, edge = (np.asarray(k, F) for k in lueur)

    def paint(t):
        s = np.clip(t.S, 0, 1)
        v = t.V % 1
        rib = np.minimum(v, 1 - v)
        n = L.pmap(lambda p: L.fbm(p * np.array([1, 0.5, 1], F), 46, 4, seed), t.P)
        d1, d2, k = L.pmap(lambda p: L.cells(p, 60, seed + 1), t.P)
        face = L.gnoise(np.stack([np.floor(t.V) * 5.3, t.P[:, 1] * 3, t.P[:, 0] * 3], 1).astype(F), seed + 2)
        c = L.mix(edge, mid, np.clip(0.18 + 0.95 * s + 0.40 * n + 0.30 * face, 0, 1))
        c = L.mix(c, core, np.clip(L.step(0.62, 1.05, s + 0.25 * n) * 0.75, 0, 1))
        c = L.mix(c, core, L.step(0.055, 0.012, d2 - d1) * 0.32)
        c = L.mix(c, core * 1.04, L.step(0.085, 0.020, rib) * (0.35 + 0.45 * s))
        return np.minimum(c, 250) * F(force), np.zeros(len(t), F)
    return paint


def osier(center, r=0.125, brin=0.0125, montant=0.030, low=(52, 36, 22), high=(146, 112, 68), seed=3):
    """Vannerie : brins horizontaux qui passent devant puis derrière des montants."""
    low, high = np.asarray(low, F), np.asarray(high, F)
    o = np.asarray(center, F)

    def paint(t):
        a = np.arctan2(t.P[:, 0] - o[0], -(t.P[:, 2] - o[2])) * F(r)
        y = t.P[:, 1] - o[1]
        k = np.floor(y / brin)
        u = a / montant
        over = np.sin((u + (k % 2)) * math.pi)
        f = np.abs((y / brin) % 1 - 0.5) * 2
        fib = L.gnoise(np.stack([a * 60, y * 520, k * 1.7], 1).astype(F), seed)
        tone = L.gnoise(np.stack([k * 3.1, a * 6, k * 0], 1).astype(F), seed + 1)
        c = L.mix(low, high, np.clip(0.44 + 0.34 * over + 0.22 * tone + 0.18 * fib, 0, 1))
        c = c * (1 - 0.68 * L.step(0.72, 1.0, f) - 0.34 * L.step(-0.35, -0.95, over))[:, None]
        n = L.pmap(lambda p: L.fbm(p, 9, 3, seed + 2), t.P)
        c = L.mix(c, (40, 32, 26), L.step(0.10, 0.45, n) * 0.40)
        h = 0.0024 * (1 - f * f) * (0.55 + 0.45 * over)
        return np.where((t.G > 2.5)[:, None], c * 0.40, c), h
    return paint


def cuir_mineur(low=(38, 29, 23), high=(96, 74, 54), seed=4, poussiere=(118, 112, 116), part=0.35, **more):
    """Cuir usé par la roche : éraflures claires, poussière de galerie sur les dessus."""
    base = E.cuir(low, high, seed=seed, **more)

    def paint(t):
        c, h = base(t)
        n = L.pmap(lambda p: L.fbm(p, 16, 4, seed + 7), t.P)
        s = L.pmap(lambda p: L.gnoise(p, seed + 8), t.P * np.array([260, 40, 260], F))
        c = L.mix(c, poussiere, np.clip(L.step(-0.10, 0.50, n + 0.55 * t.U) * part, 0, 1))
        return L.mix(c, np.asarray(high, F) * 1.35, L.step(0.50, 0.68, s) * 0.35), h
    return paint


def fourrure_rat(low=(26, 25, 27), mid=(70, 66, 66), high=(126, 118, 112), along=(0, 0, 1.0), seed=5):
    return lambda t: X.fourrure(t, low, mid, high, along, seed, 170.0)


def queue_rat(t):
    """Peau rose et grise, annelée tous les deux millimètres."""
    n = L.pmap(lambda p: L.fbm(p, 60, 3, 3), t.P)
    c = L.mix((78, 50, 50), (150, 108, 100), np.clip(0.5 + 0.8 * n, 0, 1))
    ring = 0.5 + 0.5 * np.sin(t.S * math.tau / 0.0042)
    return c * (0.80 + 0.24 * ring)[:, None], 0.0003 * ring


def matieres(p, lueur=VIOLET):
    """Matières communes de la bande : cristaux, roche, fers, chandelles, osier, fourrure."""
    p.paint(lueur_cristal=quartz(lueur), roche=lambda t: M.rock(t, (38, 38, 44), (104, 102, 106), 4, cell=16.0), queue_rat=queue_rat, lueur_rat=lambda t: (L.mix((132, 16, 10), (226, 96, 60), L.step(0.20, 0.06, np.abs(t.S - 0.3))), np.zeros(len(t), F)),
            poil_rat=fourrure_rat(), cire=lambda t: E.drap(t, (150, 136, 100), (206, 194, 156), 3, dirt=0.35), meche_noire=E.uni((26, 22, 20)), corde=lambda t: M.cord(t, (62, 52, 38), (138, 118, 86), 0.0075), bois_manche=lambda t: M.timber(t, (58, 40, 26), (128, 94, 60), 4, rings=90.0))
    p.tile(lueur_chandelle=T.Swatch(E.flamme_tile(), 0.06, 0.05, 1.0, unit=True), poil_col=T.Swatch(M.strand_tile((28, 26, 28), (78, 72, 72), (142, 132, 124), 5, 28, wave=0.04, gap=0.5), 0.075, 0.12, 1.0, unit=True))


# --- Armes ------------------------------------------------------------------------------------------

def eclat(lueur=VIOLET):
    """Dague : un long éclat de cristal serré par du fil de fer sur un manche d'os et de cuir."""
    regime(1.0)
    w = Perso('arme')
    b = L.Kitbag()
    for (x, z), way, long, r, seed in (((0.0, 0.0), (0.03, 1.0, 0.0), 0.460, 0.0290, 3), ((-0.022, 0.006), (-0.16, 1.0, 0.06), 0.215, 0.0160, 5), ((0.024, -0.006), (0.20, 1.0, -0.05), 0.170, 0.0145, 7), ((0.004, 0.018), (0.02, 1.0, 0.24), 0.125, 0.0120, 9), ((-0.004, -0.018), (-0.05, 1.0, -0.26), 0.110, 0.0115, 11)):
        cristal(b, 'lueur_cristal', (x, 0.088, z), way, long, r, seed, 6, 0.40 if long > 0.3 else 0.30, 0.55)
    w.bag('arme', b, 18)
    b = L.Kitbag()
    R.tourne(b, 'metal_fers', [(0.026, 0.128), (0.034, 0.122), (0.036, 0.100), (0.030, 0.080), (0.018, 0.070)], 12, inner=0.0040)
    for k in range(4):   # griffes de fer qui tiennent la pierre
        a = k / 4 * math.tau + 0.4
        d = np.array([math.cos(a), 0, math.sin(a)])
        L.tube(b, 'metal_fers', [d * 0.033 + (0, 0.108, 0), d * 0.040 + (0, 0.150, 0), d * 0.030 + (0, 0.196, 0)], [0.0088, 0.0066, 0.0014], 5, n=6)
    a = np.linspace(0, 5 * math.tau, 44)
    L.tube(b, 'metal_fil', [(0.0300 * math.cos(q) * (1 - 0.10 * k / 43), 0.128 + 0.052 * k / 43, 0.0300 * math.sin(q) * (1 - 0.10 * k / 43)) for k, q in enumerate(a)], 0.0021, 4)
    L.tube(b, 'os_manche', [(0, 0.078, 0), (0.002, 0.030, 0), (0, -0.045, 0), (0.001, -0.110, 0), (0, -0.140, 0)], [0.0165, 0.0135, 0.0130, 0.0165, 0.0225], 9, n=13)
    for s in (-1, 1):
        K.ball(b, 'os_manche', (s * 0.0125, -0.146, 0), 0.0165, rows=5, sides=8)
    a = np.linspace(0, 8 * math.tau, 66)
    K.rope(b, 'cuir_lacet', [(0.0158 * math.cos(q), 0.050 - 0.108 * k / 65, 0.0158 * math.sin(q)) for k, q in enumerate(a)], 0.0050, 66, sides=5)
    w.bag('arme', b, 46)
    matieres(w, lueur)
    w.paint(metal_fers=lambda t: M.iron(t, (40, 38, 38), (104, 100, 98), amount=0.6, seed=4), metal_fil=E.uni((150, 138, 112)), os_manche=lambda t: M.ossuary(t, (112, 100, 76), (190, 178, 148), 4, crack=0.8), cuir_lacet=E.cuir((34, 25, 20), (88, 64, 46), seed=3))
    return w


# --- Le tireur aveugle et ses chauves-souris --------------------------------------------------------

def corps_souris(name='souris', mat='poil_souris', tris=420):
    """Chauve-souris pendue par les pieds (l'origine), tête en bas, face à -z. Corps et tête."""
    f = L.Field(*[L.ticks(a, b, 0.0027 * STEP) for a, b in ((-0.052, 0.052), (-0.246, 0.012), (-0.068, 0.044))])
    f.ell((0, -0.078, 0.002), (0.0280, 0.052, 0.0250), 0.02)
    f.ell((0, -0.118, -0.002), (0.0265, 0.030, 0.0245), 0.02)
    f.ell((0, -0.152, -0.012), (0.0250, 0.0225, 0.0250), 0.014)
    f.ell((0, -0.150, -0.036), (0.0125, 0.0100, 0.0125), 0.010)
    f.path([(0.014, -0.160, -0.006), (0.022, -0.190, -0.006), (0.030, -0.224, 0.002)], [0.0120, 0.0155, 0.0030], 0.008, 8, flat=((0.2, 0, 1.0), 0.32), both=True)
    f.path([(0.0160, -0.168, -0.0125), (0.0220, -0.190, -0.0130), (0.0275, -0.210, -0.0060)], [0.0060, 0.0105, 0.0015], 0.003, 8, 'cut', flat=((0.2, 0, 1.0), 0.40), both=True)
    f.path([(0.010, -0.034, 0.0), (0.008, -0.012, 0.0), (0.007, 0.002, 0.0)], [0.0070, 0.0040, 0.0032], 0.008, 6, both=True)
    f.push(lambda p, n: 0.0015 * L.fbm(p * np.array([1, 0.35, 1], F), 110, 2, 3) * (p[:, 1] > -0.165), None, None, 0.010)
    return f.object(name, mat, tris)


def chauve_souris(p, piece, bag, at, regard, taille=1.0, seed=1, eveillee=False):
    """Bête complète pendue à un perchoir : ailes serrées comme une cape, griffes, yeux."""
    rnd = random.Random(seed)
    M_ = X.repere(regard, (0, 1.0, 0)) @ L.turn(rnd.uniform(-0.06, 0.06), 0, rnd.uniform(-0.09, 0.09))
    ob = corps_souris('souris_%d' % seed)
    L.place(ob, np.asarray(at, float), scale=taille, matrix=M_)
    p.put(piece, ob)
    s = L.Kitbag()
    ouvre = 0.55 if eveillee else 0.0
    for e in (-1, 1):
        ys = np.array([-0.010, -0.040, -0.074, -0.106, -0.132])
        rr = np.array([0.020, 0.036, 0.042, 0.041, 0.036])
        ang = np.linspace(0.12 + ouvre, math.pi * 0.98, 6)
        G = []
        for y, r in zip(ys, rr):
            row = []
            for j, a in enumerate(ang):
                k = 1 + 0.10 * math.cos(j * math.pi)                     # doigts en saillie, membrane en creux
                row.append((e * r * k * math.sin(a), y + (0.012 * math.cos(j * math.pi) - 0.004) * (y < -0.12), -r * k * 0.86 * math.cos(a)))
            G.append(row)
        G = np.array(G)
        N_ = L.unit(G * (1, 0, 1))
        for face in (1, -1):
            q = G + N_ * 0.0012 * face
            q = q if face * e > 0 else q[:, ::-1]
            s.nappe('membrane', q, np.repeat(np.linspace(0, 1, 5)[:, None], 6, 1), np.linspace(0, 1, 6))
        for j in (0, 2, 4):
            L.tube(s, 'os_aile', G[:, j] + N_[:, j] * 0.001, [0.0014, 0.0020, 0.0022, 0.0024, 0.0030], 4, n=0)
        w = G[-1, 0]                                                       # le pouce griffu
        L.tube(s, 'griffe', [w, w + (e * 0.004, -0.010, -0.006), w + (0, -0.018, -0.004)], [0.0028, 0.0020, 0.0004], 4, n=4)
        K.ball(s, 'lueur_rat', (e * 0.0135, -0.1530, -0.0330), 0.0046 if eveillee else 0.0036, rows=4, sides=6)
        for k in range(3):                                                 # orteils refermés sur la barre
            x = e * 0.0075 + (k - 1) * 0.0032
            L.tube(s, 'griffe', [(x, 0.000, -0.004), (x, 0.009, -0.009), (x, 0.017, -0.004), (x, 0.015, 0.005)], [0.0022, 0.0021, 0.0017, 0.0005], 4, n=6)
    H.fusionne(bag, s, at, M_, taille)


def cage(bag, fer, lueur, at, r=0.038, haut=0.105, barreaux=8, seed=3):
    """Petite cage de fil de fer pendue, un cristal qui luit dedans ; at : l'anneau du haut."""
    o = np.asarray(at, float)
    X.anneau(bag, fer, o, 0.0105, 0.0024, (0, 0, 1.0), 10, 4)
    top, low = o + (0, -0.016, 0), o + (0, -0.030 - haut, 0)
    for k in range(barreaux):
        a = k / barreaux * math.tau
        w = np.array([math.sin(a), 0, -math.cos(a)])
        L.tube(bag, fer, [top + w * 0.004, top + w * r * 0.72 + (0, -0.018, 0), top + w * r + (0, -0.052, 0), low + w * r * 0.86 + (0, 0.006, 0)], 0.0021, 4, n=9)
    for y, q in ((-0.054, r * 1.02), (-0.014 - haut, r * 0.90)):
        K.closed_tube(bag, fer, [o + (q * math.sin(a), y, -q * math.cos(a)) for a in np.arange(14) / 14 * math.tau], 0.0030, 4, (0, 1.0, 0))
    grappe(bag, lueur, low + (0, 0.010, 0), (0, 1.0, 0), 5, haut * 0.80, 0.0125, seed, 0.012, 0.35)
    R_ = [low + (r * 0.88 * math.sin(a), 0.004, -r * 0.88 * math.cos(a)) for a in np.arange(14) / 14 * math.tau]
    bag.grid(fer, np.array([R_, [low + (0, 0.006, 0) + (np.asarray(q) - low) * 0.05 for q in R_]]), np.array([0, r]), np.linspace(0, r * 6, 15), closed=True)
    bag.grid(fer, np.array([[low + (0, -0.002, 0) + (np.asarray(q) - low) * 0.05 for q in R_], [np.asarray(q) + (0, -0.006, 0) for q in R_]]), np.array([0, r]), np.linspace(0, r * 6, 15), closed=True)


def fleche_cristal(bag, at, way, long=0.60, pointe=0.075, r=0.0115, seed=1, tige='bois_manche', lueur='lueur_cristal', plume='membrane'):
    """Flèche des galeries : éclat de cristal lié au bout de la hampe, empennage de peau d'aile."""
    w = L.unit(np.asarray(way, float))
    o = np.asarray(at, float)
    s = L.unit(np.cross(w, (0.31, 0.22, 0.93)))
    t = np.cross(w, s)
    L.tube(bag, tige, [o, o + w * long * 0.5, o + w * long], [0.0058, 0.0052, 0.0060], 5, n=4)
    top = o + w * (long - 0.014)
    cristal(bag, lueur, top, w, pointe + 0.014, r, seed, 6, 0.55, 0.3)
    for k in range(3):
        c = top + w * (0.004 + 0.009 * k)
        K.closed_tube(bag, 'corde', [c + (s * math.cos(a) + t * math.sin(a)) * r * 1.02 for a in np.arange(8) / 8 * math.tau], 0.0030, 4, w)
    if plume:
        for k in range(3):
            a = k / 3 * math.tau + 0.3
            d = s * math.cos(a) + t * math.sin(a)
            K.leaf(bag, plume, o + w * 0.012, w + d * 0.20, np.cross(w, d), 0.090, 0.028, 0.05, random.Random(k), 0.02)


def arc_aile(lueur=VIOLET):
    """Arc fait des os d'une aile géante : bras, poignet, doigt ; la membrane sèche tient encore
    devant, et un éclat de cristal brille à chaque articulation."""
    regime(1.0)
    w = Perso('arme')
    b, voile = L.Kitbag(), L.Kitbag()
    dos = lambda y: 0.30 * (abs(y) / 0.75) ** 1.7
    for s in (-1, 1):
        bras = [(0, s * y, dos(y)) for y in (0.02, 0.10, 0.20, 0.30, 0.375)]
        L.tube(b, 'os_arc', bras, [0.0185, 0.0165, 0.0150, 0.0160, 0.0215], 7, n=16)
        doigt = [(0, s * y, dos(y)) for y in (0.365, 0.45, 0.56, 0.66, 0.75)]
        L.tube(b, 'os_arc', doigt, [0.0205, 0.0130, 0.0112, 0.0098, 0.0082], 7, n=16)
        q = np.array([0, s * 0.370, dos(0.370)])
        for x in (-1, 1):
            K.ball(b, 'os_arc', q + (x * 0.0125, 0, -0.004), 0.0165, rows=5, sides=8)
        K.ball(b, 'os_arc', (0, s * 0.752, 0.300), 0.0125, rows=5, sides=8)
        L.tube(b, 'os_arc', [(0, s * 0.748, 0.302), (0, s * 0.766, 0.290), (0, s * 0.772, 0.268)], [0.0075, 0.0062, 0.0012], 6, n=6)       # crochet
        # le doigt libre, vers l'avant, et la membrane tendue du bras au bout
        pointe = q + np.array([0, s * 0.120, -0.150])
        bases = [(0, s * y, dos(y) - 0.012) for y in (0.120, 0.250, 0.370, 0.480, 0.600)]
        tips = [(0, s * 0.150, dos(0.12) - 0.060), q + (0, -s * 0.040, -0.105), pointe, (0, s * 0.565, dos(0.56) - 0.090), (0, s * 0.650, dos(0.65) - 0.030)]
        H.fusionne(b, K.fin(voile, 'membrane', 'os_arc', bases, tips, (1.0, 0, 0), 0.30, 0.003, 0.10, 0.0048, 4, 0.03, 5, 0.4, 4 + s))
        for k, (y, side, ln, r) in enumerate(((0.372, 1, 0.105, 0.0165), (0.372, -1, 0.080, 0.0140), (0.135, 1, 0.056, 0.0110), (0.560, -1, 0.050, 0.0100))):
            o = np.array([side * 0.010, s * y, dos(y)])
            cristal(b, 'lueur_cristal', o, (side * 0.9, s * 0.55, -0.45), ln, r, 20 + k + 5 * (s > 0), 6, 0.34, 0.5)
        a = np.linspace(0, 4 * math.tau, 34)
        c = np.array([0, s * 0.330, dos(0.33)])
        K.rope(b, 'corde', [c + (0.0215 * math.cos(z), s * 0.030 * k / 33, 0.0215 * math.sin(z)) for k, z in enumerate(a)], 0.0044, 34, sides=4)
    a = np.linspace(0, 9 * math.tau, 80)
    L.tube(b, 'os_arc', [(0, -0.06, 0), (0, 0.06, 0)], [0.0185, 0.0185], 7, n=3)
    K.rope(b, 'cuir_lacet', [(0.0215 * math.cos(q), 0.064 - 0.128 * k / 79, 0.0215 * math.sin(q)) for k, q in enumerate(a)], 0.0062, 80, sides=5)
    w.bag('arme', b, 40)
    w.bag('arme', voile, 70, False)
    b = L.Kitbag()
    fleche_cristal(b, (0, -0.45, 0), (0, 1, 0), 0.82, 0.095, 0.0150, 6)
    w.bag('fleche', b, 34)
    matieres(w, lueur)
    ailes(w)
    w.paint(os_arc=lambda t: M.ossuary(t, (104, 92, 70), (186, 174, 146), 4, crack=0.7), cuir_lacet=E.cuir((34, 25, 20), (88, 64, 46), seed=3))
    return w


def ailes(p, root=(28, 20, 24), web=(70, 44, 48), edge=(122, 74, 66), spot=(40, 28, 34)):
    """Peau d'aile, poil et os fins des chauves-souris."""
    p.tile(membrane=T.Swatch(M.fin_tile(root, web, edge, spot, 5, 5), 0.13, 0.16, 1.2, unit=True))
    p.paint(poil_souris=fourrure_rat((22, 18, 18), (64, 50, 44), (120, 96, 78), (0, 1.0, 0), 7), os_aile=E.uni((74, 56, 50)))


def bandeau_uses(low=(30, 24, 26), high=(86, 72, 70), seed=5):
    """Bande de toile noircie, tachée, à fibres en long."""
    return lambda t: E.drap(t, low, high, seed, weave=0.0034, dirt=0.6, worn=0.4)
