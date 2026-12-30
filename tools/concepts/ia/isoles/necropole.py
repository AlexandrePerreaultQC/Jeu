"""La nécropole des chevaliers (132.2) : une rotonde gothique écroulée, ses gardiens de pierre aux heaumes couronnés, et au milieu la tombe ouverte du chevalier maudit.
Chaque morceau se dessine seul, de face vers +z, le pied à y = 0 ; la nécropole les reprend."""
from chasse import *  # noqa: F401,F403
from chasse import Ch  # noqa: F401
from anciens import cage_d_os
from arbres import autour, lierre_haut, plantes, poser_rocher, rocher, squelette
from batir import Ogive, pave, trace_arc
from camp import os_long
from colosses import HEAUMES, fente_
from e92_lanternes import braises, feu
from e99_camp import terre_battue
from grottes import nuage, surface
from pierres import ribbon
from ruine import Ruine, eboulis, lambeau

PIERRE = np.array((0.80, 0.79, 0.765))                                                       # le calcaire de la guilde, sombre quand il est au sol
SOMBRE_ = np.array((0.40, 0.41, 0.49))
STATUE = np.array((0.80, 0.80, 0.80))
MAUDIT = (0.84, 0.60, 1.0)                                                                   # la lueur du chevalier maudit
ETOFFE, OR_ = (0.44, 0.30, 0.55), (0.90, 0.80, 0.58)
OS_ = np.array((0.88, 0.87, 0.82))
RAYON = 13.4                                                                                 # du tombeau aux piliers
BRANCHES = 3.35                                                                              # la demi-portée d'un arc entre deux piliers


# --- Les piliers et leurs arcs -----------------------------------------------------------------------------------------------------------

def coupe_en_faisceau(R=0.44, d=0.49, r=0.165, n=8, m=81):
    """Le contour d'un pilier : un cœur rond et ses colonnettes. Rend les angles et les rayons."""
    t = np.linspace(0, 2 * np.pi, m)
    q = np.full(m, R)
    for k in range(n):
        e = t - 2 * np.pi * k / n
        dedans_ = r * r - (d * np.sin(e)) ** 2
        q = np.maximum(q, np.where((dedans_ > 0) & (np.cos(e) > 0), d * np.cos(e) + np.sqrt(np.maximum(dedans_, 0)), 0))
    return t, q


def plan_brise(y1, casse, graine):
    """Le dessus d'une pierre rompue : un plan penché et ses éclats, en marches."""
    a = graine * 2.4
    def dessus(x, z):
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
        n = nuage(np.stack([x, 0 * x, z], -1).reshape(-1, 3), 0.34, 1.0, 0.34, graine, 2).reshape(x.shape)
        return y1 - casse * (0.5 + 0.62 * (x * math.sin(a) + z * math.cos(a)) + 0.16 * np.floor(n * 3) / 3 + 0.06 * n)
    return dessus


def fut(b, rng, y0, y1, casse=0.0, rang=0.62, tint=PIERRE, base=True):
    """Le fût en faisceau, une assise après l'autre ; casse : de combien son bout est brisé. Rend de quoi y faire grimper du lierre."""
    t, q = coupe_en_faisceau()
    rangs, coul, y = [], [], y0
    if base:
        for h, k in ((0.0, 1.42), (0.05, 1.46), (0.11, 1.30), (0.16, 1.26), (0.22, 1.32), (0.28, 1.14), (0.34, 1.02), (0.36, 1.0)):
            rangs.append((y0 + h, k))
            coul.append(0.98)
        y = y0 + 0.36
    c = 1.0
    while y < y1 - 0.05:
        haut = min(y1, y + rang * rng.uniform(0.85, 1.15))
        c = rng.uniform(0.88, 1.06)
        for h, k in ((y + 0.004, 0.965), (y + 0.020, 1.0), (haut - 0.020, 1.0), (haut - 0.004, 0.965)):
            rangs.append((h, k))
            coul.append(c * (0.72 if k < 1 else 1.0))
        y = haut
    H, K = np.array(rangs).T
    A, Y_ = np.meshgrid(t, H, indexing='ij')
    if casse:
        dessus = plan_brise(y1, casse, int(rng.integers(99)))
        Y_ = np.minimum(Y_, dessus(np.sin(A) * q[:, None], np.cos(A) * q[:, None]))
    R = q[:, None] * K[None]
    P = np.stack([np.sin(A) * R, Y_, np.cos(A) * R], -1)
    s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(np.sin(t) * q), np.diff(np.cos(t) * q)))])
    C = tint * (np.array(coul) * np.ones(len(H)))[None, :, None] * np.ones(P.shape)
    C = C * (0.72 + 0.28 * np.clip((q[:, None, None] - 0.44) / 0.2, 0, 1))                       # le creux entre deux colonnettes
    C = C * (0.80 + 0.20 * np.clip(Y_ / 0.9, 0, 1))[..., None]
    uv = np.stack([s[:, None] * np.ones(len(H)), -Y_], -1) / np.asarray(TILE['taille'])
    surface(b, 'taille', P, uv, np.clip(C, 0, 1), (0, 3, 0, 1))
    if casse:                                                                                    # la chair de la cassure : des éclats, du bord vers le cœur
        bord = P[:-1, -1]
        n = len(bord)
        rangs_ = [bord]
        for w in (0.80, 0.58, 0.36, 0.16):
            x, z = bord[:, 0] * w, bord[:, 2] * w
            rangs_.append(np.stack([x, dessus(x, z), z], 1))
        v = np.vstack(rangs_ + [[(0.0, float(dessus(0.0, 0.0)), 0.0)]])
        i, k = np.arange(n), (np.arange(n) + 1) % n
        f = [np.stack([j * n + i, j * n + k, (j + 1) * n + k], 1) for j in range(4)] + [np.stack([j * n + i, (j + 1) * n + k, (j + 1) * n + i], 1) for j in range(4)] + [np.stack([4 * n + i, 4 * n + k, np.full(n, 5 * n)], 1)]
        b.boxed('roc', v, np.concatenate(f), tint * 1.12, 0.15, rng)
    N = unit(np.stack([np.sin(A), 0 * A, np.cos(A)], -1))
    ligne = np.array([(0, y0, 0), (0, (y0 + y1) / 2, 0), (0, y1, 0)])
    return ligne, np.full(3, 0.5), np.swapaxes(P, 0, 1), np.swapaxes(N, 0, 1)


def chapiteau(b, rng, y, tint=PIERRE):
    """La corbeille à crochets, puis le tailloir où naissent les arcs."""
    tournage(b, 'taille', [(0.64, y), (0.72, y + 0.05), (0.66, y + 0.10), (0.66, y + 0.18), (0.76, y + 0.40), (0.92, y + 0.52), (0.92, y + 0.56)], (0, 0, 0), UP, 24, tint * 0.94)
    for i in range(12):
        a = 2 * math.pi * (i + 0.5) / 12
        d = np.array((math.sin(a), 0, math.cos(a)))
        tube(b, 'taille', spline(np.array([d * 0.66 + UP * (y + 0.14), d * 0.80 + UP * (y + 0.36), d * 0.99 + UP * (y + 0.47), d * 1.03 + UP * (y + 0.39), d * 0.96 + UP * (y + 0.36)]), 9),
             np.array((0.060, 0.056, 0.052, 0.050, 0.050, 0.055, 0.058, 0.050, 0.02)), 6, tint=tints(rng, tint * 1.02, 0.05))
    block(b, 'taille', (0, y + 0.64, 0), (1.66, 0.17, 1.66), tint, turn(22.5), 0.045, 0.004, rng, 0.2)
    block(b, 'taille', (0, y + 0.64, 0), (1.66, 0.165, 1.66), tint, turn(67.5), 0.045, 0.004, rng, 0.2)
    return y + 0.72


SECTION = np.array([(-0.21, -0.20), (-0.21, 0.06), (-0.12, 0.15), (-0.05, 0.27), (0.05, 0.27), (0.12, 0.15), (0.21, 0.06), (0.21, -0.20)])


def nervure(b, rng, a, sens, portee, t1=1.0, t0=0.0, tint=PIERRE, manque=(), k=1.0):
    """La moitié d'un arc brisé : il part de a, monte droit, et se penche vers « sens » jusqu'à sa pointe, à « portee » de là. t0, t1 : ce qu'il en reste."""
    a, d = np.asarray(a, float), unit(np.asarray(sens, float))
    rho = portee * 1.28                                                                            # le rayon du cercle
    fin = math.acos(1 - portee / rho)
    n = max(2, int(rho * fin / 0.56))
    point = lambda f: a + d * rho * (1 - np.cos(f))[..., None] + UP * (rho * np.sin(f))[..., None]
    for i in range(int(round(t0 * n)), int(round(t1 * n))):
        if i in manque:
            continue
        f = np.linspace(fin * i / n + 0.0016, fin * (i + 1) / n - 0.0016, 4)
        p = point(f)
        prisme(b, 'taille', p, SECTION * k, unit(d * -math.cos(f[1]) + UP * math.sin(f[1])) * -1, tints(rng, tint, 0.09, 0.01), None, rng, caps=True)
    return point(np.array(fin)), rho * math.sin(fin)


def pilier(rng, haut=4.55, casse=0.0, arcs=(), lierre=0.0, souche=None, graine=0):
    """Un pilier en faisceau. casse : brisé avant son chapiteau ; arcs : [(cap, portée, jusqu'où)…] : ce qui reste de ses arcs ; lierre : sa hauteur ;
    souche : (cap, hauteur) d'un reste de mur aux pierres d'attente."""
    b = Bag()
    for y0, y1, w in ((-0.25, 0.16, 1.98), (0.16, 0.34, 1.72)):
        block(b, 'taille', (0, (y0 + y1) / 2, 0), (w, y1 - y0, w * 0.86), tints(rng, PIERRE * 0.92, 0.05), None, 0.035, 0.006, rng, 0.2)
    peau_ = fut(b, rng, 0.34, haut, casse)
    if not casse:
        y = chapiteau(b, rng, haut - 0.02)
        for cap, portee, reste in arcs:
            d = np.array((math.sin(math.radians(cap)), 0, math.cos(math.radians(cap))))
            nervure(b, rng, d * 0.34 + UP * y, d, portee, reste)
    if souche:
        cap, h = souche
        m = turn(cap)
        y, i = 0.0, 0
        while y < h:
            r = rng.uniform(0.34, 0.46)
            l = (0.62, 1.05)[i % 2] * (1 - 0.45 * y / h) * rng.uniform(0.85, 1.1)
            block(b, 'taille', m @ np.array((0, y + r / 2, 0.52 + l / 2)), (0.62, r - 0.012, l), tints(rng, PIERRE * 0.95, 0.08, 0.01), m, 0.024, 0.012, rng, 0.25)
            y += r
            i += 1
    if lierre:
        g = np.random.default_rng(graine + 3)
        for cap in (-28, 22, 70, 165, 215):
            lierre_haut(b, peau_, g, lierre * g.uniform(0.6, 1.0), (math.sin(math.radians(cap)), 0, math.cos(math.radians(cap))), (0.72, 0.84, 0.66), demi=1.5)
    plantes(b, rng, autour(rng, 7, 1.05, 1.35), 0, (0.32, 0.55), (0.80, 0.90, 0.78))
    return b


def arche(rng, portee=BRANCHES, y=5.25, manque=((), ())):
    """L'arc brisé entier entre deux piliers, au-dessus de l'origine, dans le plan (x, y)."""
    b = Bag()
    for w, trous in zip((-1, 1), manque):
        nervure(b, rng, (-w * (portee), y, 0), (w, 0, 0), portee - 0.02, manque=trous)
    haut = y + portee * 1.28 * math.sin(math.acos(1 - 1 / 1.28))
    if not manque[0] and not manque[1]:                                                             # la clé, pendante, un soleil couché dessus
        block(b, 'taille', (0, haut + 0.02, 0), (0.42, 0.62, 0.50), PIERRE * 1.02, None, 0.05, 0.004, rng, 0.2)
        tournage(b, 'taille', [(0.0, -0.62), (0.10, -0.56), (0.17, -0.42), (0.13, -0.30), (0.20, -0.24), (0.20, -0.16)], (0, haut, 0), UP, 14, PIERRE)
    return b


# --- Les gardiens -------------------------------------------------------------------------------------------------------------------------

def lueur_du_heaume(b, nom, at, avant, haut, taille, tint=MAUDIT):
    """La lueur violette au fond de la fente d'un heaume sculpté."""
    f = unit(avant)
    u = unit(np.asarray(haut, float) - f * np.dot(haut, f))
    M = np.stack([f, u, np.cross(f, u)])
    P = np.asarray(at, float) + fente_(*HEAUMES[nom]) @ M * taille
    P = np.stack([P[:, 0], P.mean(1), P[:, 1]], 1)
    n = len(P)
    c = np.asarray(tint, float) * (0.35 + 0.65 * np.exp(-((np.abs(np.linspace(-1, 1, n)) - 0.42) / 0.20) ** 2))[:, None, None]    # deux foyers, comme deux yeux
    surface(b, 'cristal', P, np.stack([np.arange(n)[:, None] * 0.03 * np.ones(3), np.arange(3)[None] * 0.05 * np.ones((n, 1))], -1), np.broadcast_to(c, P.shape), f)
    return P[n // 2, 1]


def gardien(rng, taille=36.0, socle=1.05, allume=True, lierre=False):
    """Un chevalier de pierre sur son socle, 6 m en tout ; il veille la tombe, une lueur dans son heaume."""
    b = Bag()
    for y0, y1, w, d in ((-0.25, 0.20, 2.45, 1.90), (0.20, 0.32, 2.25, 1.72), (0.32, socle - 0.18, 2.02, 1.52), (socle - 0.18, socle - 0.06, 2.22, 1.70), (socle - 0.06, socle, 2.34, 1.80)):
        block(b, 'taille', (0, (y0 + y1) / 2, 0), (w, y1 - y0, d), tints(rng, PIERRE * 0.95, 0.04), None, 0.03, 0.004, rng, 0.2)
    frise(b, 2, 'arcs', (-0.92, (0.32 + socle - 0.18) / 2 - 0.0, 0.762), (0.92, (0.32 + socle - 0.18) / 2, 0.762), Z, 0.44, PIERRE * 1.08)
    at = np.array((0, socle, -0.05))
    sculpture(b, 'chevalier', 'roc', at, Z, UP, 1.0, STATUE, 12000, taille=taille, creux=0.36, grain=1.0)
    if allume:
        q = lueur_du_heaume(b, 'chevalier', at, Z, UP, taille)
        b.halos.append([*(q + Z * 0.08), '9a62ff', 0.42])
    if lierre:
        plantes(b, rng, [(x, socle, 0.72) for x in (-0.8, -0.5, 0.75)], 0, (0.24, 0.40), (0.80, 0.90, 0.78))
    plantes(b, rng, [(x, 0, z) for x, z in ((-1.3, 0.5), (-1.1, 1.0), (1.25, 0.8), (1.35, 0.1), (0.4, 1.08))], 0, (0.30, 0.52), (0.80, 0.90, 0.78))
    return b


# --- Le milieu ------------------------------------------------------------------------------------------------------------------------------

def parvis(rng, R=7.9):
    """Le dallage rond, en damier de deux pierres ; l'herbe a repris des dalles. Rien ne dépasse 6 cm."""
    b = Bag()
    at = lambda s, q, k: np.stack([np.asarray(s, float), np.broadcast_to(np.asarray(k, float), np.shape(s)), -np.asarray(q, float)], -1)
    pt = lambda r, a: np.stack([np.sin(a) * r, np.cos(a) * r], -1)
    terre_battue(b, 0, 0, R + 0.35, R + 0.35, rng, (0.52, 0.56, 0.58), 0.022)
    bords = np.array((0.0, 0.92, 1.95, 3.0, 4.1, 5.2, 6.3, 7.15, 7.9)) * R / 7.9
    for j, (r0, r1) in enumerate(zip(bords[:-1], bords[1:])):
        n = 1 if j == 0 else 24
        for i in range(n):
            if j > 1 and rng.random() < 0.05 + 0.030 * j:                                               # une dalle partie, l'herbe à sa place
                q = pt((r0 + r1) / 2, 2 * np.pi * (i + 0.5) / n)
                plantes(b, rng, [(q[0] + rng.normal(0, 0.18), 0, -q[1] + rng.normal(0, 0.18)) for _ in range(3)], (6, 0, 6, 4)[int(rng.integers(4))], (0.14, 0.32), (0.86, 0.95, 0.80))
                continue
            a0, a1 = 2 * np.pi * i / n, 2 * np.pi * (i + 1) / n
            arc_ = np.linspace(a0, a1, 33 if n == 1 else 4)
            poly = pt(r1, arc_)[:-1] if n == 1 else np.vstack([pt(r0, arc_), pt(r1, arc_)[::-1]])
            if np.sum(poly[:, 0] * np.roll(poly[:, 1], -1) - poly[:, 1] * np.roll(poly[:, 0], -1)) < 0:
                poly = poly[::-1]
            clair = (i + j) % 2 if j < 7 else 1
            pave(b, at, poly, 0.048 + rng.uniform(-0.010, 0.008), 0.016, 'taille', tints(rng, PIERRE * 0.90 if clair else SOMBRE_, 0.09, 0.01), rng, 0.022, 0.0)
    return b


def fissure(b, points, normale, large, tint):
    """Une fêlure qui luit : un ruban en pointe aux deux bouts, un trait sombre de chaque côté."""
    p = np.asarray(points, float)
    n = unit(np.asarray(normale, float))
    m = len(p)
    k = np.interp(np.linspace(0, 1, m), (0, 0.15, 0.7, 1), (0.8, 1.0, 0.8, 0.12))[:, None]
    cote = unit(np.cross(n, np.gradient(p, axis=0)))
    for w, mat, c, h in ((1.0, 'roc', (0.10, 0.09, 0.13), 0.0), (0.52, 'cristal', tint, 0.0025)):
        P = np.stack([p - cote * large * w * k, p, p + cote * large * w * k], 1) + n * h
        surface(b, mat, P, np.stack([P[..., 0] + P[..., 1], P[..., 2]], -1), c, n)


def cierge(b, at, h, r=0.030):
    at = np.asarray(at, float)
    tournage(b, 'croute', [(r * 1.5, 0.0), (r * 1.7, 0.010), (r * 1.05, 0.022), (r, h * 0.6), (r * 1.06, h * 0.9), (r * 0.8, h), (0, h * 0.985)], at, UP, 9, (0.94, 0.88, 0.76))
    b.flames.append([*(at + UP * (h + 0.01)), 0.13])


def gisant(rng, allume=True):
    """La tombe du chevalier : sa dalle à ras de terre, son image couchée, fendue ; ce qui luit dessous pousse le couvercle (1.8 x 0.35 x 2.8 m)."""
    b = Bag()
    block(b, 'taille', (0, 0.0, 0), (1.80, 0.12, 2.80), PIERRE * 0.86, None, 0.030, 0.004, rng, 0.2)
    for x in (-0.79, 0.79):
        frise(b, 2, 'pampre', (x, 0.0605, 1.36), (x, 0.0605, -1.36), UP, 0.15, PIERRE * 1.02)
    L = np.stack([np.stack([np.array((-0.565, -0.50, 0.50, 0.565)), np.full(4, 0.064), np.full(4, z)], 1) for z in np.linspace(-1.245, 1.245, 9)])         # la lueur qui déborde du couvercle
    surface(b, 'cristal', L, L[..., [0, 2]] / 0.6, np.broadcast_to(np.array(MAUDIT) * 0.92, L.shape), UP)
    o = Bag()
    block(o, 'taille', (0, 0.045, 0), (1.06, 0.07, 2.42), PIERRE * 0.95, None, 0.020, 0.003, rng, 0.2)
    s = Bag()
    sculpture(s, 'gisant', 'roc', (0, 0, 0), Z, UP, 1.0, STATUE * 1.02, 9000, taille=9.7, creux=0.40, grain=1.2)
    o.merge(s, (0, 0.070, 0.06), matrix=np.diag((1.0, 0.72, 1.0)))
    for ligne in ([(-0.53, 0.44), (-0.42, 0.52), (-0.36, 0.40), (-0.25, 0.47), (-0.17, 0.36)], [(0.53, 0.18), (0.44, 0.24), (0.37, 0.12), (0.28, 0.20), (0.20, 0.10)], [(-0.53, -0.62), (-0.40, -0.55), (-0.30, -0.66), (-0.17, -0.60)], [(-0.36, 0.40), (-0.33, 0.24), (-0.40, 0.10)]):
        fissure(o, [(x, 0.0815, z) for x, z in ligne], UP, 0.020, MAUDIT)
    b.merge(o, (0.035, 0.060, 0.02), 4.5)
    for x, z, h in ((-0.76, 1.18, 0.16), (-0.70, 1.02, 0.09), (0.78, 1.22, 0.12), (-0.78, -1.10, 0.13), (0.80, -1.20, 0.18), (0.72, -1.05, 0.08)):
        cierge(b, (x, 0.06, z), h)
    if allume:
        b.lights.append([0, 0.8, 0.5, 'a070ff', 8.5, 1.35, 0.0])
        b.pools.append([0, 0.07, 0, '9a62ff', 4.4, 0.30])
        b.halos.append([0, 0.35, 0, '9a62ff', 2.2])
    return b


def chaine_rompue(b, a, z, rng, maillon=0.17):
    """Une lourde chaîne tombée au sol, de son anneau scellé jusqu'à son maillon ouvert."""
    a, z = np.asarray(a, float), np.asarray(z, float)
    s = unit(np.cross(UP, z - a))
    t = np.linspace(0, 1, 20)[:, None]
    p = a + (z - a) * t + s * (0.16 * np.sin(t * 7.0) * t) + UP * 0.030
    q = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    for k, u in enumerate(np.arange(0, q[-1], maillon * 0.74)):
        c = np.array([np.interp(u, q, p[:, i]) for i in range(3)])
        d = unit(np.array([np.interp(u + 0.02, q, p[:, i]) - np.interp(u - 0.02, q, p[:, i]) for i in range(3)]) + 1e-9)
        w = unit(np.cross(UP, d))
        n = UP if k % 2 else unit(UP * 0.5 + w)
        e = np.cross(n, d)
        g = np.linspace(0, 2 * np.pi, 13)
        tube(b, 'forge', c + np.outer(np.cos(g), d) * maillon * 0.5 + np.outer(np.sin(g), e) * maillon * 0.28, 0.018, 5, tint=(0.40, 0.38, 0.40), caps=False)


# --- Ce qu'on trouve autour -----------------------------------------------------------------------------------------------------------------

def dalle_dressee(b, q, e, tint, rng, mat='taille', chanfrein=0.03):
    """Une pierre debout d'après son contour (de gauche à droite par le haut), sa face vers +z."""
    q = np.asarray(q, float)
    n, c = len(q), tints(rng, tint, 0.04, 0.008)
    mid = np.array((0.0, q[:, 1].max() * 0.45))
    d = unit(mid - q) * chanfrein
    g = q + d
    i, j = np.arange(n), (np.arange(n) + 1) % n
    for s in (1, -1):
        v = np.vstack([np.column_stack([g, np.full(n, s * e / 2)]), np.column_stack([q, np.full(n, s * (e / 2 - chanfrein))]), [(*mid, s * e / 2)]])
        f = np.concatenate([np.stack([np.full(n, 2 * n), j, i], 1), np.stack([i, j, n + j], 1), np.stack([i, n + j, n + i], 1)])
        b.boxed(mat, v, f if s > 0 else f[:, ::-1], c, 0.2, rng)
    v = np.vstack([np.column_stack([q, np.full(n, e / 2 - chanfrein)]), np.column_stack([q, np.full(n, chanfrein - e / 2)])])
    b.boxed(mat, v, np.concatenate([np.stack([i, j, n + j], 1), np.stack([i, n + j, n + i], 1)]), c * 0.94, 0.3, rng)


def stele(rng, sorte=0):
    """Une tombe : une pierre en ogive et l'écu du mort pendu dessus ; 0 : entière, 1 : penchée et brisée, 2 : son heaume posé sur elle (1.4 x 2.2 x 0.6 m)."""
    b, o = Bag(), Bag()
    block(b, 'taille', (0, 0.05, 0), (1.34, 0.30, 0.58), PIERRE * 0.90, None, 0.035, 0.006, rng, 0.25)
    w, h, e = 0.98, (1.92, 1.92, 1.30)[sorte], 0.24
    if sorte == 2:                                                                                          # un dessus plat, pour le heaume
        q = np.array([(-w / 2, 0), (-w / 2, h - 0.34), (-w / 2 + 0.05, h - 0.16), (-w / 2 + 0.17, h - 0.03), (-w / 2 + 0.24, h), (w / 2 - 0.24, h), (w / 2 - 0.17, h - 0.03), (w / 2 - 0.05, h - 0.16), (w / 2, h - 0.34), (w / 2, 0)])
    else:
        q = np.vstack([[(-w / 2, 0)], np.stack(trace_arc(w, h, Ogive(0.78), np.linspace(-1, 1, 17)), 1), [(w / 2, 0)]])
    if sorte == 1:                                                                                          # la pointe est partie
        q = q[q[:, 1] < 1.42]
        q = np.vstack([q[q[:, 0] < 0], [(-0.30, 1.46), (-0.12, 1.24), (0.10, 1.38), (0.20, 1.14)], q[q[:, 0] > 0]])
    dalle_dressee(o, q, e, PIERRE * 0.95, rng)
    ecu(o, (0, (0.96, 0.74, 0.76)[sorte], e / 2 - 0.004), Z, 0.54, 0.70, 2, ('tour', 'soleil', 'cles')[sorte], (ETOFFE, (0.34, 0.45, 0.56), ETOFFE)[sorte], OR_, ('forge', FER_CLAIR), unit(np.array((0.10, 1.0, 0)) if sorte == 1 else UP), None, 0.06)
    frise(o, 2, 'arcs', (-0.40, 0.29, e / 2 + 0.002), (0.40, 0.29, e / 2 + 0.002), Z, 0.20, PIERRE * 1.10)
    M = dict(yaw=(3, -4, 5)[sorte], pitch=(-3, -7, 2)[sorte], roll=(2, 6, -2)[sorte])
    if sorte == 2:
        sculpture(o, 'heaume', 'acier', (0.0, h - 0.070, 0.03), turn(14) @ Z, UP, 1.0, (0.56, 0.57, 0.63), 3600, taille=3.7, creux=0.30, grain=1.0)
    b.merge(o, (0, 0.18, 0), **M)
    if sorte == 1:
        block(b, 'taille', (0.46, 0.10, 0.52), (0.46, 0.24, 0.40), PIERRE * 0.93, turn(38, 12, 8), 0.05, 0.03, rng, 0.3)
    for x in (-0.53, 0.52):
        cierge(b, (x, 0.20, 0.19), rng.uniform(0.07, 0.15), 0.026)
    plantes(b, rng, [(-0.72, 0, 0.30), (0.74, 0, 0.26), (0.20, 0, 0.42), (-0.4, 0, 0.44)], 6, (0.18, 0.34), (0.82, 0.92, 0.78))
    return b


def grande_epee(b, at, sens, plat, rng, long=1.55, acier=(0.60, 0.62, 0.70), or_=('laiton', (0.72, 0.68, 0.62)), poignee=(0.36, 0.28, 0.40)):
    """Une épée à deux mains, sa garde en croissant tournée vers la main, un créneau rond au pommeau ; at : où elle entre en terre ; sens : vers la poignée."""
    at, d = np.asarray(at, float), unit(np.asarray(sens, float))
    n = unit(np.asarray(plat, float) - d * np.dot(plat, d))
    s = np.cross(n, d)
    g = at + d * long * 0.70
    w = 0.046
    lam = np.array([(-1.0, 0), (-0.30, 0.20), (0.30, 0.20), (1.0, 0), (0.30, -0.20), (-0.30, -0.20)]) * w
    prisme(b, 'acier', np.array([at - d * 0.10, at + d * long * 0.25, g]), lam, n, acier, (1.25, 0.72, 1.25, 1.25, 0.72, 1.25), None, [(0.78, 0.8), (0.90, 0.9), (1.05, 1.1)])
    a = np.linspace(-1, 1, 15)
    tube(b, or_[0], g + np.outer(a, s) * 0.215 + np.outer(0.115 * a ** 2 - 0.012, d), 0.012 + 0.012 * (1 - a ** 2) + 0.006 * (np.abs(a) > 0.95), 7, tint=or_[1])
    tube(b, 'basane', [g + d * 0.02, g + d * 0.16, g + d * 0.30], (0.018, 0.021, 0.016), 8, tint=poignee)
    for q in np.linspace(0.05, 0.27, 7):
        anneau(b, or_[0], g + d * q, d, 0.0205, 0.0022, or_[1], 9, 4)
    tournage(b, or_[0], [(0.016, 0.0), (0.030, 0.012), (0.036, 0.030), (0.036, 0.052), (0.0, 0.054)], g + d * 0.30, d, 12, or_[1])
    for k in range(6):
        q = 2 * math.pi * k / 6
        block(b, or_[0], g + d * 0.362 + (s * math.cos(q) + n * math.sin(q)) * 0.029, (0.016, 0.020, 0.012), or_[1], np.stack([s * -math.sin(q) + n * math.cos(q), d, s * math.cos(q) + n * math.sin(q)], 1), 0.002)
    return g


def relique(rng):
    """L'épée d'un vaincu, plantée de biais ; son heaume et son écu fendu à son pied (0.6 x 1.5 x 0.6 m)."""
    b = Bag()
    g = grande_epee(b, (0.02, 0.0, -0.10), (-0.30, 1.0, -0.05), (0.25, 0, 1.0), rng)
    S = lambda u, v: g + np.array((0.02, 0.03, 0.03)) + np.stack([(u - 0.5) * 0.10 + 0.05 * v + 0.05 * np.sin(v * 5), -0.52 * v, 0.03 + 0.03 * np.cos(u * 6 + v * 3)], -1)       # un ruban de l'ordre
    lambeau(b, S, rng, 0.12, 0.55, ETOFFE, 'laine', 0.35, (0.0, 0.0, 0.0), (), (9, 21), None, 0.04, 0.004)
    sculpture(b, 'heaume', 'acier', (0.21, 0.045, 0.14), turn(35) @ Z, turn(0, 0, -22) @ UP, 1.0, (0.54, 0.55, 0.61), 3600, taille=3.3, creux=0.30)
    ecu(b, (-0.14, 0.26, 0.10), (-0.15, 0.45, 1.0), 0.40, 0.54, 2, 'tour', ETOFFE, OR_, ('forge', FER_CLAIR), unit(np.array((0.20, 1.0, 0))))
    plantes(b, rng, [(0.26, 0, -0.14), (-0.26, 0, 0.24)], 6, (0.14, 0.26), (0.82, 0.92, 0.78))
    return b


def plastron(b, at, rot, rng, k=1.0, tint=(0.56, 0.57, 0.62)):
    """Une cuirasse vide."""
    u, v = np.radians(np.linspace(-104, 104, 25)), np.linspace(0, 1, 13)
    U, V_ = np.meshgrid(u, v, indexing='ij')
    larg = np.interp(V_, (0, 0.18, 0.62, 0.86, 1.0), (0.185, 0.160, 0.205, 0.185, 0.120))
    prof = np.interp(V_, (0, 0.18, 0.60, 0.86, 1.0), (0.120, 0.105, 0.150, 0.110, 0.075)) * (1 + 0.10 * np.exp(-(U / 0.12) ** 2))
    creux = 0.10 * np.clip((np.abs(U) - 1.15) / 0.6, 0, 1) * (V_ > 0.7) * V_
    P = np.stack([np.sin(U) * larg, V_ * 0.46 - creux, np.cos(U) * prof], -1) * k
    o = Bag()
    uv = np.stack([U * 0.2, V_ * 0.46], -1) / 0.5
    surface(o, 'acier', P, uv, tint, (0, 0.2, 0, 1))
    surface(o, 'acier', P * (0.97, 1, 0.97), uv, np.asarray(tint) * 0.45, (0, 0, -1))
    for V0, w in ((0, 0.016), (12, 0.014)):
        tube(o, 'laiton', P[:, V0], w * k, 6, tint=(0.70, 0.62, 0.50))
    for q in (0.16, 0.30):
        j = int(q * 12)
        tube(o, 'laiton', P[:, j] * (1.015, 1, 1.015), 0.006 * k, 5, tint=(0.70, 0.62, 0.50))
    b.merge(o, at, matrix=rot)


def barde(b, rng, a, z, k0, k1, haut, ouvre, w, t0=0.04, t1=0.86, tint=(0.66, 0.67, 0.72), n=9, embleme=None, tissu=False):
    """Une plaque d'acier encore posée sur les côtes d'une cage_d_os (mêmes a, z, haut, ouvre) : de la côte k0 à la côte k1, du côté w."""
    a, z = np.asarray(a, float), np.asarray(z, float)
    s = np.cross(UP, unit((z - a) * (1, 0, 1)))
    ligne = spline(np.array([a, (a + z) / 2 + UP * 0.06, z]), 40)
    rangs = []
    for k in np.linspace(k0, k1, 5):
        i = 4 + 30 * k / (n - 1)
        q = np.array([np.interp(i, np.arange(40), ligne[:, j]) for j in range(3)])
        l = math.sin(math.pi * (0.22 + 0.62 * k / (n - 1)))
        o = ouvre * 1.12
        p = spline(np.array([q + UP * 0.03, q + s * w * o * 0.62 * l + UP * (haut * 0.10 + 0.03), q + s * w * o * l - UP * haut * 0.35 * l, q + s * w * o * 0.80 * l - UP * (q[1] - 0.015)]), 24)
        rangs.append(p[int(t0 * 23):int(t1 * 23) + 1])
    P = np.array(rangs)
    fuite = np.append(ligne[20] - UP * 0.25, 1)
    uv = np.stack([np.linspace(0, 0.5, P.shape[1])[None] * np.ones((5, 1)), np.linspace(0, 0.25, 5)[:, None] * np.ones(P.shape[1])], -1) / 0.8
    surface(b, 'acier', P, uv, tints(rng, tint, 0.05), fuite)
    surface(b, 'acier', P - unit(P - fuite[:3]) * 0.010, uv, np.asarray(tint) * 0.45, (*(P.mean((0, 1)) * 2 - fuite[:3]), 1))
    bord = np.vstack([P[0], P[1:, -1], P[-1, ::-1][1:], P[::-1, 0][1:]])
    tube(b, 'acier', bord, 0.0085, 5, tint=(0.74, 0.75, 0.80), caps=False)
    for i in range(2, P.shape[1] - 1, 4):
        for j in (0, -1):
            d = unit(P[j, i] - fuite[:3])
            rivet(b, P[j, i] + (P[2, i] - P[j, i]) * 0.16 + d * 0.004, d, 0.010, 'laiton', (0.78, 0.70, 0.56))
    if embleme:                                                                                                # repoussé et doré, au milieu de la plaque
        i0, i1 = P.shape[1] // 5, P.shape[1] * 4 // 5
        g = np.stack([[np.interp(v, np.arange(P.shape[1]), P[:, :, c][u]) for v in np.linspace(i0, i1, 9)] for c in range(3) for u in range(5)], -1).reshape(9, 3, 5).transpose(2, 0, 1)
        g = np.stack([[np.interp(x, np.arange(5), g[:, j, c]) for x in np.linspace(0.6, 3.4, 9)] for c in range(3) for j in range(9)], -1).reshape(9, 3, 9).transpose(0, 2, 1)
        n = unit(g - fuite[:3])
        signe_sur(b, 2, embleme, (g + n * 0.006) if w < 0 else (g + n * 0.006)[::-1], OR_)
    if tissu:                                                                                                  # ce qui reste du caparaçon
        q0, q1 = P[0, -1], P[-1, -1]
        dehors_ = unit((P[2, -1] - fuite[:3]) * (1, 0, 1))
        q0, q1 = (q0, q1) if np.dot(np.cross(q1 - q0, -UP), dehors_) < 0 else (q1, q0)
        h = max(q0[1], q1[1]) - 0.01
        S = lambda u, v: q0 + (q1 - q0) * u[..., None] + dehors_ * (0.01 + 0.10 * v ** 2 + 0.02 * np.sin(u * 9))[..., None] - UP * (h * v)[..., None]
        lambeau(b, S, rng, float(np.linalg.norm(q1 - q0)), h * 1.1, ETOFFE, 'laine', 0.45, (0.0, 0.0, 0.0), ((0.6, 0.7, 0.2),), (13, 9), None, 0.04, 0.004)


def ossements(rng):
    """Un destrier tombé avec son cavalier : la cage de ses côtes, ce qui reste de sa barde, une cuirasse vide, une lance rompue (1.6 x 0.5 x 1.6 m)."""
    b = Bag()
    cage = ((-0.40, 0.34, -0.34), (0.46, 0.28, 0.02))
    cage_d_os(b, rng, *cage, 9, 0.36, 0.29, OS_, 0.021, ((1, 1), (7, -1)))
    for k0, k1, t1, signe_, tissu in ((0.1, 2.2, 0.62, None, True), (2.3, 5.2, 0.66, 'soleil', True)):           # deux plaques tiennent encore de ce côté, une de l'autre
        barde(b, rng, *cage, k0, k1, 0.36, 0.29, -1, 0.10, t1, embleme=signe_, tissu=tissu)
    barde(b, rng, *cage, 4.6, 7.0, 0.36, 0.29, 1, 0.10, 0.62, tissu=True)
    plastron(b, (0.40, 0.06, 0.54), turn(50) @ turn(0, 74, 0), rng, 1.0)
    sculpture(b, 'heaume', 'acier', (0.72, 0.05, 0.34), turn(70) @ Z, turn(0, 0, 40) @ UP, 1.0, (0.54, 0.55, 0.61), 3600, taille=3.2, creux=0.30)
    lance(b, (-0.74, 0.03, 0.56), (0.02, 0.05, 0.66), rng, 0.30, 0.07, UP, (0.62, 0.40, 0.42))
    hampe(b, (-0.72, 0.03, 0.10), (-0.30, 0.03, 0.44), rng, 0.016, 'chene', (0.62, 0.40, 0.42), None)
    for a, z in (((-0.66, 0.025, -0.30), (-0.70, 0.03, 0.02)), ((0.62, 0.025, -0.34), (0.30, 0.03, -0.50)), ((-0.20, 0.025, 0.46), (0.12, 0.03, 0.36))):
        os_long(b, a, z, 0.026, tints(rng, OS_, 0.05))
    plantes(b, rng, autour(rng, 7, 0.60, 0.88), 6, (0.14, 0.30), (0.82, 0.92, 0.78))
    return b


def mur_gothique(rng, L=6.4, E=1.15):
    """Un pan de la rotonde, écroulé en escalier : son soubassement, ses arcades aveugles, du lierre. Plein d'un bout à l'autre."""
    b = Bag()
    r = Ruine(L, E, [(x0, -E / 2, x1, E / 2, 0, h) for x0, x1, h in ((-3.2, -1.95, 3.05), (-1.95, -0.05, 2.70), (-0.05, 1.10, 2.0), (1.10, 2.25, 1.35), (2.25, 3.2, 0.70))], E / 2, 0.34, rng, 0.10)
    ton = PIERRE * 0.93
    for m in (r.dehors[0], r.dehors[2]):
        for x in (-2.35, -0.80):
            s = m.s(x if m is r.dehors[0] else x, m.a[2])
            r.niche(b, m, s, 0.62, 1.02, 1.62, Ogive(0.80), 0.17, rng, 'taille', PIERRE, 0.06, 10, 0.24, PIERRE * 0.55, PIERRE * 0.70)
    pierre = lambda s, y, g: ('taille', tints(g, ton * (0.86 if y < 0.5 else 1.0), 0.08, 0.012), 0.07 if y < 0.5 else 0.0)
    for i, m in enumerate(r.dehors):
        r.parer(b, m, pierre, (0.42, 0.86), (0.28, 0.42), 0.022, 0.012, 0.004, (0.004, 0.020), 0.20, (i % 2, 1 - i % 2), 0.34, (0.42, 0.42, 0.44), 2.0)
    r.blocage(b, PIERRE * 0.80, (0.46, 0.46, 0.48))
    r.mousse(b, 0.35, (0.62, 0.70, 0.48), (0.12, 0.24))
    r.pierres_perdues(b, pierre, 0.4, (0.20, 0.36))
    m = r.dehors[0]
    r.lierre(b, m, 0.0, 2.6, lambda s: 2.6 - 0.9 * np.abs(np.asarray(s) - 0.6), 260, tint=(0.70, 0.82, 0.64))
    for x in (-2.35, -0.80):                                                                                 # une veilleuse dans chaque niche
        cierge(b, (x, 0.62, E / 2 - 0.12), 0.14)
        cierge(b, (x + 0.16, 0.62, E / 2 - 0.10), 0.08)
    eboulis(b, rng, [(1.5, E / 2 + 0.4, 0.8, 12), (2.8, E / 2 + 0.3, 0.5, 8)], PIERRE * 0.9, 'taille', (0.14, 0.34))
    plantes(b, rng, [(x + rng.normal(0, 0.1), 0, E / 2 + rng.uniform(0.15, 0.45)) for x in (-3.0, -1.5, 0.3, 0.6, 2.4, 3.2)], 0, (0.32, 0.55), (0.80, 0.90, 0.78))
    return b


def couronne_de_feu(rng, haut=1.25, allumee=True):
    """Un feu dans une couronne de fer crénelée, sur trois pieds en volute."""
    b = Bag()
    fer = (0.40, 0.40, 0.43)
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.3
        d = np.array((math.sin(a), 0, math.cos(a)))
        p = spline(np.array([d * 0.44 + UP * 0.10, d * 0.50 + UP * 0.03, d * 0.40 + UP * 0.02, d * 0.22 + UP * 0.34, d * 0.07 + UP * 0.62, d * 0.10 + UP * 0.86, d * 0.34 + UP * (haut - 0.24)]), 26)
        tube(b, 'forge', p, np.interp(np.linspace(0, 1, 26), (0, 0.2, 0.6, 1), (0.014, 0.026, 0.026, 0.020)), 7, tint=fer)
    tournage(b, 'forge', [(0.0, 0.56), (0.10, 0.58), (0.12, 0.64), (0.10, 0.70), (0.0, 0.72)], (0, 0, 0), UP, 14, fer)
    a = np.linspace(0, 2 * np.pi, 41)
    for y, r, l in ((haut - 0.20, 0.36, 0.05), (haut - 0.02, 0.43, 0.10)):
        p = np.stack([np.sin(a) * r, 0 * a + y, np.cos(a) * r], 1)
        bande(b, 'forge', p, unit(p * (1, 0, 1)), l, 0.014, fer, caps=False)
    for k in range(12):
        w = 2 * math.pi * k / 12
        d = np.array((math.sin(w), 0, math.cos(w)))
        bande(b, 'forge', [d * 0.16 + UP * (haut - 0.30), d * 0.36 + UP * (haut - 0.20), d * 0.43 + UP * (haut - 0.02)], [d] * 3, 0.045, 0.010, fer)
        block(b, 'forge', d * 0.445 + UP * (haut + 0.085), (0.125, 0.13, 0.020), fer, turn(math.degrees(w)), 0.006)                       # ses créneaux
        rivet(b, d * 0.452 + UP * (haut - 0.02), d, 0.016, 'laiton', (0.78, 0.68, 0.52))
    braises(b, (0, haut - 0.20, 0), 0.34, rng, 26, 0.14)
    if allumee:
        feu(b, (0, haut - 0.06, 0), 0.60, 8.5, 2.3)
    else:
        b.flames.append([0, haut - 0.06, 0, 0.60])
    return b


def if_aux_ecus(rng, k=1.0, lampes=True):
    """Un if mort, tors, où pendent les écus des vaincus et des lanternes."""
    o = Bag()
    t = spline(np.array([(0, 0, 0), (-0.10, 0.8, 0.06), (0.14, 1.7, -0.04), (-0.06, 2.6, 0.10), (0.16, 3.4, 0.0), (0.04, 4.1, 0.10)]), 24)
    c = (0.50, 0.47, 0.50)
    pose = squelette(o, 'ecorce1', rng, t, np.interp(np.linspace(0, 1, 24), (0, 0.3, 0.7, 0.9, 1), (0.42, 0.33, 0.20, 0.08, 0.02)), c,
                     [(9, (-1.0, 0.30, 0.30), 2.0, 0.150), (11, (1.0, 0.34, 0.20), 2.15, 0.155), (14, (-0.7, 0.5, -0.7), 1.6, 0.110), (16, (0.9, 0.5, -0.35), 1.6, 0.110), (18, (-0.8, 0.7, 0.4), 1.3, 0.085), (20, (0.4, 0.8, 0.7), 1.1, 0.060)],
                     fut=dict(cannelures=((3, 0.22, 0.12), (7, 0.12, 0.09)), tour=4.6, bosses=0.10, evase=(0.75, 0.8)), tordu=0.46, tombe=0.05)
    from arbres import racines
    racines(o, 'ecorce1', rng, 8, 0.42, c, 1.05, 0.55, jeu=0.3)
    bouts = [(q[0], q[1]) for q in pose[1:] if q[1].max() > 0.07]
    n = 0
    for p, r in bouts[:5]:
        i = int(len(p) * 0.62)
        q = p[i] - UP * float(r[min(i, len(r) - 1)])
        if n % 2:
            tube(o, 'forge', [q + UP * 0.04, q - UP * 0.14], 0.006, 5, tint=FER)
            o.merge(lanterne(2, 1.5, rng, lampes), q - UP * 0.13)
        else:
            tube(o, 'cuir', [q + UP * 0.03, q - UP * 0.20], 0.010, 5, tint=(0.4, 0.3, 0.3))
            ecu(o, q - UP * 0.44 + Z * 0.03, (0.25 - 0.2 * n, 0.06, 1.0), 0.42, 0.56, 2, ('tour', 'soleil', 'cles')[n % 3], (ETOFFE, (0.30, 0.40, 0.52), (0.60, 0.20, 0.18))[n % 3], OR_, ('forge', FER_CLAIR))
        n += 1
    grande_epee(o, (0.10, 1.02, 0.20), (0.55, 0.30, 1.0), (0.2, 1, 0), rng, 1.35)
    return Bag().merge(o, scale=k)


def tete_tombee(rng, allume=True):
    """La tête d'un gardien colossal, à demi enterrée sur le côté : on s'abrite derrière (2.6 x 3 x 2.6 m)."""
    b = Bag()
    T = 27.0
    avant, haut = turn(-16) @ unit(np.array((0.0, -0.16, 1.0))), turn(-16) @ unit(np.array((0.46, 1.0, 0.10)))
    at = np.array((-0.52, -0.42, -0.05))
    sculpture(b, 'tete', 'roc', at, avant, haut, 1.0, STATUE * 0.97, 16000, taille=T, creux=0.34, grain=1.0)
    if allume:
        q = lueur_du_heaume(b, 'tete', at, avant, haut, T)
        b.halos.append([*(q + avant * 0.12), '9a62ff', 0.8])
    for x, z, s in ((1.45, 0.75, 0.55), (-1.35, 0.95, 0.42), (1.25, 1.25, 0.32), (-1.55, -0.45, 0.48), (0.65, 1.55, 0.26)):
        p, f = rocher(rng, (s * 1.3, s * 0.9, s), 12, 2, 0.03, None, ((0.8, 0.04),), 0.8, 0.40)
        poser_rocher(b, rng, p, f, (x, 0, z), 'roc', STATUE * rng.uniform(0.86, 1.0), 0.25, rng.uniform(0, 360), 0.05)
    a, q = np.linspace(0, 2 * np.pi, 41), np.linspace(0, 1, 6)                                               # la terre qu'elle a soulevée
    A, Q = np.meshgrid(a, q, indexing='ij')
    P = np.stack([np.sin(A) * (1.0 + 0.85 * Q) * 1.05 - 0.05, 0.24 * (1 - Q) ** 1.5 * (1 + 0.3 * np.sin(3 * A)) + 0.004, np.cos(A) * (1.0 + 0.85 * Q) * 1.0], -1)
    surface(b, 'terre', P, P[..., [0, 2]] / 1.2, (0.56, 0.60, 0.62), UP)
    plantes(b, rng, autour(rng, 12, 1.45, 1.85), 0, (0.30, 0.55), (0.80, 0.90, 0.78))
    plantes(b, rng, autour(rng, 9, 1.35, 1.75), 6, (0.18, 0.34), (0.82, 0.92, 0.78))
    return b


def gonfanon(rng, large=1.25, long=3.2, ton=ETOFFE):
    """Une longue bannière en loques, pendue à sa barre (l'origine)."""
    b = Bag()
    tube(b, 'chene', [(-large * 0.56, 0, 0), (large * 0.56, 0, 0)], 0.035, 8, tint=(0.5, 0.45, 0.45))
    for w in (-1, 1):
        tube(b, 'corde', [(w * large * 0.5, 0, 0), (0, 0.55, 0)], 0.012, 5, tint=0.7)
        boule(b, 'laiton', (w * large * 0.58, 0, 0), 0.06, OR_, 9, 6)
    S = lambda u, v: np.stack([(u - 0.5) * large * (1 - 0.10 * v), -0.05 - v * long, 0.10 * np.sin(u * 6 + v * 2) * (0.3 + v) + 0.22 * v * v * np.sin(v * 3.1)], -1)
    lambeau(b, S, rng, large, long, ton, 'laine', 0.40, (0.0, 0.04, 0.08), ((0.70, 0.62, 0.16), (0.25, 0.80, 0.12)), (21, 43), None, 0.10, 0.012, lambda u, v: 1.05 - 0.35 * v)
    u, v = np.meshgrid(np.linspace(0.22, 0.78, 9), np.linspace(0.12, 0.12 + 0.56 * large / long, 9), indexing='ij')
    signe_sur(b, 2, 'tour', S(u, v) + Z * 0.012, OR_)
    return b


# --- La nécropole -----------------------------------------------------------------------------------------------------------------------------

def arene(e):
    """Toute la rotonde : la tombe à l'origine, l'entrée vers +z."""
    rng = e.rng
    rond = lambda a, r: (math.sin(math.radians(a)) * r, 0.0, math.cos(math.radians(a)) * r)
    poser = lambda b, m, a, r, t=0.0, k=1.0, p=0.0, l=0.0: b.merge(m, rond(a, r), a + 180 + t, p, l, scale=k)
    sol = e.partie('sol')
    sol.merge(parvis(rng))
    milieu = e.partie('tombeau')
    milieu.merge(gisant(rng), (0, 0.05, 0.4))
    for a, r in ((35, 3.1), (145, 3.0), (215, 3.2), (325, 3.0)):
        p = np.array(rond(a, r))
        block(milieu, 'taille', p + UP * 0.12, (0.46, 0.30, 0.46), PIERRE * 0.88, turn(a), 0.04, 0.006, rng, 0.25)
        anneau(milieu, 'forge', p + UP * 0.30, unit(np.cross(UP, p)), 0.10, 0.020, (0.40, 0.38, 0.40), 14, 6)
        chaine_rompue(milieu, p * 0.90 + UP * 0.05, p * rng.uniform(0.42, 0.52) + UP * 0.05, rng)
    fond, gauche, droite = e.partie('fond'), e.partie('gauche'), e.partie('droite')
    ou = lambda a: fond if 140 < a % 360 < 220 else (droite if a % 360 <= 140 else gauche)
    # les piliers, tous les 30 degrés ; les arcs entre eux
    pas = 2 * RAYON * math.sin(math.radians(15))
    demi = pas / 2
    y = 4.55 - 0.02 + 0.72
    entier, casse_ = pilier(rng, lierre=3.2), pilier(rng, 3.1, 0.7, lierre=2.0, souche=(90, 1.8))
    bas = pilier(rng, 1.9, 0.5, lierre=1.2)
    for a in (165, 195, 225, 135, 255, 105):
        poser(ou(a), entier, a, RAYON)
    for a, m in ((285, casse_), (75, casse_), (315, bas), (45, bas)):
        poser(ou(a), m, a, RAYON, 0 if a > 180 else 180)
    r_ = RAYON * math.cos(math.radians(15))
    for a, trous in ((180, ((), ())), (210, ((), ())), (240, ((), (4, 5, 6, 7, 8, 9))), (150, ((5, 6, 7, 8, 9), (7, 8, 9))), (120, ((), ()))):
        poser(ou(a), arche(rng, demi, y, trous), a, r_)
    for a, cote, reste in ((255, -1, 0.45), (105, 1, 0.55)):                                                              # deux départs d'arcs dans le vide
        o = Bag()
        nervure(o, rng, (0, y, 0), (cote, 0, 0), demi, reste)
        poser(ou(a), o, a, RAYON, -15 * cote)
    garde, garde_l = gardien(rng), gardien(rng, lierre=True)
    for a, m in ((180, garde), (210, garde_l), (150, garde_l), (240, garde), (120, garde), (270, garde_l), (90, garde)):
        poser(ou(a), m, a, r_ - 0.15, rng.uniform(-3, 3))
    for a, ton in ((210, ETOFFE), (120, ETOFFE)):
        poser(ou(a), Bag().merge(gonfanon(rng, 1.15, 3.0, ton), (2.0, y + 1.75, 0.05)), a, r_)
    # ce qui jonche le parvis
    feux = e.partie('feux')
    f = couronne_de_feu(rng)
    for a in (40, 140, 220, 320):
        feux.merge(f, rond(a, 6.9), a)
    autour_ = e.partie('autour')
    S = [stele(rng, k) for k in range(3)]
    for a, r, k, t in ((196, 9.6, 0, 6), (164, 9.4, 1, -4), (232, 9.0, 2, 10), (252, 10.3, 0, -8), (128, 9.2, 0, 5), (108, 10.0, 2, -10), (92, 9.0, 1, 6), (276, 8.9, 1, 0), (296, 10.6, 0, 8), (66, 10.4, 0, -12)):
        poser(autour_, S[k], a, r, t)
    q = relique(rng)
    for a, r in ((203, 5.6), (228, 6.0), (254, 5.7), (280, 6.1), (306, 5.6), (157, 5.8), (132, 5.6), (104, 6.1), (78, 5.7)):          # neuf épées
        autour_.merge(q, rond(a, r), a + rng.uniform(-40, 40))
    o = ossements(rng)
    for a, r, c in ((300, 8.2, 40), (212, 7.9, 200), (62, 8.0, 100)):
        autour_.merge(o, rond(a, r), c)
    autour_.merge(tete_tombee(rng), rond(64, 11.0), -118)
    a_ = if_aux_ecus(rng, 1.15, False)
    arbres = e.partie('arbres')
    arbres.merge(a_, rond(264, 11.4), 80)
    arbres.merge(a_, rond(141, 16.2), 200)
    for a in range(0, 360, 10):
        d = RAYON + rng.uniform(-2.6, 1.6)
        x, _, z = rond(a + rng.uniform(-4, 4), d)
        plantes(sol, rng, [(x + rng.normal(0, 0.5), 0, z + rng.normal(0, 0.5)) for _ in range(5)], (6, 0, 0, 2)[int(rng.integers(4))], (0.24, 0.50), (0.80, 0.90, 0.78))


PIECES = {'menhir': (lambda rng: pilier(rng, arcs=((62, BRANCHES, 0.20), (-90, BRANCHES, 0.10)), lierre=3.0, souche=(-90, 2.4)), 3.4), 'mur': (mur_gothique, 6.6), 'gardien': (gardien, 2.5), 'tombe': (stele, 1.6),
          'tertre': (lambda rng: gisant(rng, False), 2.0), 'relique': (relique, 1.2), 'os': (ossements, 1.9), 'vasque': (lambda rng: couronne_de_feu(rng, allumee=False), 1.3), 'arbre': (lambda rng: if_aux_ecus(rng, 1.0, False), 4.4),
          'rocher': (tete_tombee, 4.2)}
