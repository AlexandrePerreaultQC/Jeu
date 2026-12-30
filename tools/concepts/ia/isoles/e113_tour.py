"""113. La tour en ruine (« ruin_tower ») : 9 x 9 m, murs de 0.8 m, à ciel ouvert, l'entrée (2.6 m) devant au milieu. Les pans debout sont les
blocs du jeu (home_catalog.gd), hauteur par hauteur ; au-dessus, seulement ce que les flèches traversent. python e113_tour.py <dossier> [choix] [brouillon]"""
import sys

from ruine import *  # noqa: F401,F403
from ruine import boite
from e89_scierie import ancre
from e92_lanternes import braises
from e98_autel import cierges
from e104_taverne import os_courbe
from sacre import remplage

W, E = 9.0, 0.8
A = Z0 = W / 2
I = A - E                                                                                   # le nu des murs, dedans
MURS = [(-4.5, 3.7, -1.3, 4.5, 0, 3.2), (1.3, 3.7, 4.5, 4.5, 0, 2.2), (-4.5, -4.5, 0.0, -3.7, 0, 6.2), (0.0, -4.5, 4.5, -3.7, 0, 4.4),
        (-4.5, -3.7, -3.7, 0.0, 0, 5.2), (-4.5, 0.0, -3.7, 1.5, 0, 1.2), (-4.5, 1.5, -3.7, 3.7, 0, 3.4), (3.7, -3.7, 4.5, -1.0, 0, 3.0), (3.7, 1.2, 4.5, 3.7, 0, 1.6),
        # les chicots
        (-4.5, -4.5, -3.0, -3.7, 6.2, 7.3), (-1.9, -4.5, -0.9, -3.7, 6.2, 6.7), (1.2, -4.5, 2.1, -3.7, 4.4, 5.3), (-4.5, -2.6, -3.7, -1.7, 5.2, 6.1),
        (-4.5, 3.7, -3.4, 4.5, 3.2, 4.3), (-2.4, 3.7, -1.3, 4.5, 3.2, 3.7), (3.6, 3.7, 4.5, 4.5, 2.2, 2.9), (3.7, -3.7, 4.5, -2.5, 3.0, 3.6)]
TAS = (2.0, 3.7, -3.7, -2.4, 0.9)                                                           # x0, x1, z0, z1, haut : le bloc « rubble »
PORTE = 1.3


def elever(b, rng, rang, inegal, pierre, embrasure, avant=None, **k):
    """Les quatre murs, leurs deux faces, leur blocage. pierre(face, dedans) rend la fonction qui choisit chaque pierre ; embrasure : celle des bords de
    l'entrée ; avant(r) : ce qu'il faut bâtir avant les pierres (les niches)."""
    coeur = k.pop('coeur', {})
    jambe = k.pop('jambe', {})
    r = Ruine(W, W, MURS, E, rang, rng, inegal)
    av = r.dehors[0]
    for x, vers_ in ((-PORTE, -1), (PORTE, 1)):
        r.jambage(b, av, av.s(x, 0), vers_, embrasure, **jambe)
    if avant:
        avant(r)
    for i in range(4):
        r.parer(b, r.dehors[i], pierre(i, False), coins=(0, 1), **k)
        r.parer(b, r.dedans[i], pierre(i, True), **k)
    r.blocage(b, **coeur)
    return r


def humide(y, s, g, fort=1.0):
    """La pierre verdit près du sol, par plaques : un facteur de teinte, à peine marqué."""
    k = fort * np.clip(1.15 - y / 1.5, 0, 1) * np.clip(0.45 + 0.75 * math.sin(1.3 * s + 0.6) * math.sin(0.8 * s + 2.1), 0, 1)
    return 1 - k * g.uniform(0.5, 1.0) * np.array((0.20, 0.11, 0.27))


# --- 1. Le guet brûlé ------------------------------------------------------------------------------------------------------------

NOIRCI = (0.17, 0.17, 0.19)


def poutre_brulee(b, a, z, large, rng, brule=(0.0, 1.0), tint=FUME, pointe=0.35, n=9):
    """Une grosse poutre mangée par le feu : noire et creusée de brule[0] à brule[1] (parts de sa longueur), en pointe à son bout."""
    a, z = np.asarray(a, float), np.asarray(z, float)
    t = np.linspace(0, 1, n)
    d = unit(z - a)
    q = np.clip(np.minimum((t - brule[0]) / 0.22 + 0.5, (brule[1] - t) / 0.22 + 0.5), 0, 1) if brule else 0 * t
    k = 1 - 0.20 * q * (0.6 + 0.4 * np.sin(17 * t + rng.uniform(0, 6)))
    k = k * np.where(t > 1 - pointe * 0.5, np.clip((1 - t) / (pointe * 0.5), 0, 1) ** 0.6 * 0.86 + 0.14, 1) if pointe else k
    s = np.array([(-1, -0.86), (-0.86, -1), (0.86, -1), (1, -0.86), (1, 0.86), (0.86, 1), (-0.86, 1), (-1, 0.86)]) * large / 2
    clair, noir = np.asarray(teinte(tint)), np.asarray(NOIRCI)
    for i in range(n - 1):                                                                 # un tronçon par teinte
        m = (q[i] + q[i + 1]) / 2
        c = clair * (1 - m) + noir * m * rng.uniform(0.8, 1.25)
        prisme(b, 'chene', [a + (z - a) * t[i], a + (z - a) * t[i + 1]], s, UP if abs(d[1]) < 0.9 else X, c, None, rng, [(k[i], k[i]), (k[i + 1], k[i + 1])], None, i in (0, n - 2))
    return b


def panier_a_feu(b, at, rng, r=0.36, h=0.46, pied=0.55):
    """Un panier de fer sur son trépied, ses braises."""
    at = np.asarray(at, float)
    y = pied
    for k in range(9):
        a = 2 * math.pi * k / 9
        d = np.array((math.sin(a), 0, math.cos(a)))
        bande(b, 'forge', [at + d * r * 0.40 + UP * y, at + d * r * 0.86 + UP * (y + h * 0.16), at + d * r + UP * (y + h * 0.55), at + d * r * 1.10 + UP * (y + h * 1.12)], [d] * 4, 0.034, 0.010, FER)
    for q, w in ((0.94, 0.30), (1.03, 0.74)):
        a = np.linspace(0, 2 * np.pi, 25)
        p = np.stack([np.sin(a) * r * q, 0 * a + y + h * w, np.cos(a) * r * q], 1)
        bande(b, 'forge', at + p, unit(p * (1, 0, 1)), 0.030, 0.010, FER, caps=False)
    tournage(b, 'forge', [(0.0, y - 0.01), (r * 0.44, y), (r * 0.46, y + 0.02), (0.0, y + 0.015)], at, UP, 14, FER)
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.5
        d = np.array((math.sin(a), 0, math.cos(a)))
        tube(b, 'forge', [at + d * r * 0.95, at + d * r * 0.42 + UP * y * 0.55, at + d * r * 0.36 + UP * (y + 0.01)], 0.018, 7, tint=FER)
    braises(b, at + UP * (y + h * 0.34), r * 0.90, rng, 34, 0.16)
    return b


def escalier_en_console(b, m, s0, s1, y0, y1, n, rng, pierre, saillie=0.58, manque=()):
    """Les marches qui sortent du mur : une dalle chacune, son bout dans la maçonnerie. manque : celles qui sont tombées."""
    axes = np.stack([m.d, UP, m.n], 1)
    for i in range(n):
        if i in manque:
            continue
        t = (i + 0.5) / n
        s, y = s0 + (s1 - s0) * t, y0 + (y1 - y0) * t
        w = abs(s1 - s0) / n
        d = saillie * rng.uniform(0.90, 1.04)
        mat, c, _ = pierre(s, y, rng)
        block(b, mat, m.at(s, y - 0.075, d / 2 - 0.05), (w * 1.16, 0.15, d + 0.10), np.clip(np.asarray(c) * 1.12, 0, 1), axes @ turn(rng.uniform(-1.5, 1.5), 0, 0), 0.028, 0.008, rng)
        block(b, mat, m.at(s, y - 0.215, d * 0.22), (w * 0.80, 0.15, d * 0.50), np.asarray(c) * 0.9, axes, 0.045, 0.012, rng)
    return b


def fleche_plantee(b, at, sens, rng, long=0.62, plume=(0.62, 0.105, 0.085)):
    """Une flèche fichée ; at : où elle entre ; sens : vers son empennage."""
    at, d = np.asarray(at, float), unit(sens)
    tube(b, 'chene', [at - d * 0.03, at + d * long], 0.0075, 5, tint=(0.74, 0.66, 0.54))
    u = unit(np.cross(d, UP + 0.2 * X))
    for k in range(3):
        w = u * math.cos(2.09 * k) + np.cross(d, u) * math.sin(2.09 * k)
        p = [at + d * (long - 0.17), at + d * (long - 0.15) + w * 0.034, at + d * (long - 0.02) + w * 0.038, at + d * (long - 0.03)]
        quad(b, 'laine', *p, plume, two=True)
    return b


def guet(e):
    b, bois, p, rng = e.partie('murs'), e.partie('bois'), e.partie('plantes'), e.rng
    GR = np.array((0.87, 0.88, 0.89))

    def pierre(i, dedans):
        def choisir(s, y, g):
            c = np.asarray(tints(g, GR, 0.10, 0.012))
            t = g.random()
            c = c * ((1.05, 0.985, 0.91) if t < 0.18 else (0.82, 0.83, 0.85) if t < 0.32 else (1, 1, 1)) * humide(y, s + 3 * i, g)
            if dedans:                                                                      # la suie, où le plancher a brûlé
                c = c * (1 - 0.42 * np.clip(0.75 + 0.55 * math.sin(1.7 * s + i) - abs(y - 3.3) / 1.7, 0, 1))
            return 'roc', c, 0.0
        return choisir
    coin = lambda s, y, g: ('roc', tints(g, GR * 1.06, 0.06), 0.015)
    r = elever(b, rng, 0.37, 0.34, pierre, coin, long=(0.40, 1.15), profond=(0.24, 0.36), chanfrein=0.046, joint=0.020, jeu=0.030, sors=(0.0, 0.060), harpe=0.18, penche=4.0, rond=0.72, mortier=(0.52, 0.54, 0.57),
               coeur=dict(tint=(0.80, 0.82, 0.84), mortier=(0.52, 0.53, 0.55)), jambe=dict(longs=(0.36, 0.66), chanfrein=0.050, joint=0.018, jeu=0.020, sors=0.03))
    av, dr, ar, ga = r.dehors
    iav, idr, iar, iga = r.dedans
    r.pierres_perdues(b, pierre(0, False), 0.30)
    r.mousse(p, 0.55)
    # --- l'escalier qui montait au guet, le long du mur du fond
    escalier_en_console(b, iar, iar.s(-0.15, 0), iar.s(-3.62, 0), 2.36, 4.80, 11, rng, lambda s, y, g: ('roc', tints(g, GR, 0.06), 0), 0.60, (3,))
    # --- le plancher brûlé : des bouts de poutres dans le mur de gauche, trois tombées sur les pierres
    F = np.asarray(FUME) * 1.25
    for z, long, tombe in ((-2.55, 0.62, 0.02), (-1.62, 1.75, -0.20), (-0.62, 0.95, 0.0)):
        poutre_brulee(bois, (-I - 0.25, 3.02, z), (-I + long, 3.02 + tombe, z + 0.04), 0.27, rng, (0.45, 1.1), F, 0.55)
    monceau(b, *TAS, rng, GR * 0.95, terre=(0.42, 0.41, 0.40), n=64)
    poutre_brulee(bois, (2.95, 0.35, -2.55), (1.25, 5.02, -3.92), 0.29, rng, (0.10, 0.62), F, 0.0, 12)
    poutre_brulee(bois, (2.35, 0.45, -2.85), (3.98, 3.95, -3.20), 0.26, rng, (0.35, 1.1), F, 0.40, 12)
    poutre_brulee(bois, (2.02, 0.80, -2.60), (3.62, 1.12, -3.30), 0.25, rng, (0.55, 1.1), F, 0.60)
    champignons(bois, (2.70, 1.35, -2.70), (0.2, 0, 1), rng, 0.09, 4)
    # --- le feu de guet couve encore, tout en haut, et dans les cendres du plancher
    panier_a_feu(b, (-3.98, 7.26, -4.08), rng)
    b.halos.append([-3.98, 8.05, -4.08, 'ff8a3a', 1.7])
    b.lights.append([-3.70, 8.35, -3.70, 'ff8f3c', 8.0, 2.6, 0.5])
    b.smokes.append([-3.98, 8.15, -4.08, 0.7, 5.0])
    FEU = np.array((0.35, 0.05, -1.15))
    braises(b, FEU, 0.62, rng, 52, 0.10)
    for k in range(9):
        a = 2 * math.pi * k / 9 + rng.uniform(-0.25, 0.25)
        q = np.array((math.sin(a), 0, math.cos(a)))
        poutre_brulee(bois, FEU + q * rng.uniform(0.95, 1.35) + UP * 0.03, FEU + q * rng.uniform(0.12, 0.3) + UP * 0.12, rng.uniform(0.10, 0.17), rng, (0.35, 1.2), F * 0.9, 0.45, 7)
    b.halos.append([*(FEU + UP * 0.25), 'ff7a30', 1.3])
    b.lights.append([*(FEU + UP * 1.0), 'ff8a3a', 8.5, 3.4, 0.35])
    b.smokes.append([*(FEU + UP * 0.3), 0.55, 4.0])
    # --- la bannière au corbeau, que le feu a mangée ; les boucliers ; les flèches
    s, y1, w, h = av.s(-2.95, 0), 3.02, 1.20, 2.45
    poutre(bois, 'chene', av.at(s - 0.76, y1 + 0.03, 0.17), av.at(s + 0.76, y1 + 0.03, 0.17), 0.075, 0.075, UP, F, 0.014, rng)
    for q in (-0.62, 0.62):
        bande(b, 'forge', [av.at(s + q, y1 + 0.06, 0.0), av.at(s + q, y1 + 0.085, 0.21), av.at(s + q, y1 - 0.03, 0.22)], [UP, av.n + UP, av.n], 0.035, 0.010, FER)
    ph = rng.uniform(0, 6.28, 2)
    pli = lambda u, v: 0.185 + 0.022 * np.sin(17 * u + ph[0]) * (0.35 + v) + 0.030 * v * np.sin(5 * u + ph[1])
    S = lambda u, v: av.at(s - w / 2 + u * w, y1 - v * h, pli(u, v))
    lambeau(b, S, rng, w, h, (0.27, 0.45, 0.54), 'laine', 0.30, trous=((0.80, 0.60, 0.10), (0.12, 0.72, 0.07)), brule=(0.10, 0.08, 0.08))
    U, V_ = np.meshgrid(np.linspace(0.10, 0.90, 15), np.linspace(0.07, 0.07 + 0.80 * w / h, 15), indexing='ij')
    signe_sur(b, 1, 'corbeau', S(U, V_) + av.n * 0.012, (0.95, 0.88, 0.74))
    for x, y, q, k in ((2.12, 1.36, 0.42, 4), (3.18, 1.30, 0.40, 2)):
        bouclier_rond(b, av.at(av.s(x, 0), y, 0.085), av.n, q, rng, (0.74, 0.20, 0.16) if k == 4 else (0.42, 0.50, 0.58), (0.36, 0.37, 0.40) if k == 4 else (0.84, 0.80, 0.70), quartiers=k)
    bouclier_rond(b, (3.92, 0.40, Z0 + 0.22), unit((0.12, 0.34, 1)), 0.41, rng, (0.42, 0.50, 0.58), (0.74, 0.20, 0.16), quartiers=8)
    for at, d in (((2.28, 1.52, Z0 + 0.10), (0.3, 0.45, 1)), ((3.30, 1.08, Z0 + 0.10), (-0.2, 0.35, 1)), ((-3.9, 2.2, Z0 + 0.03), (0.4, 0.5, 1)), ((-1.62, 2.5, Z0 + 0.04), (-0.3, 0.6, 1))):
        fleche_plantee(b, at, np.asarray(d) + rng.normal(0, 0.06, 3), rng)
    # --- le battant abattu devant l'entrée, noir de feu
    leaf = vantail(rng, 1.22, 2.35, F * 0.62, 'chene', 'planches', None, (FER, 'crosses'), 0.07)
    bois.merge(leaf, (0.55, 0.055, 5.00), matrix=turn(163) @ np.array(((1, 0, 0), (0, 0, 1), (0, -1, 0)), float).T)
    # --- le sol, noirci au milieu
    def dalle(x, z, g):
        k = 1 - 0.50 * math.exp(-((x - FEU[0]) ** 2 + (z - FEU[2]) ** 2) / 2.6)
        return np.asarray(tints(g, GR * 0.96, 0.10, 0.01)) * k * humide(0.9, x + 2 * z, g, 0.5)
    libre = lambda x, z: abs(x) < I and abs(z) < I or (abs(x) < PORTE and z > 0)
    dallage(b, -I, I, -I, I, rng, 0.66, (0.55, 1.15), 'roc', GR, 0.045, 0.10, libre, 0.030, 0.045, 0.022, dalle, terre=(0.42, 0.40, 0.38))
    dallage(b, -PORTE, PORTE, I, Z0 + 0.35, rng, 0.58, (0.6, 1.0), 'roc', GR, 0.045, 0.0, None, 0.030, 0.045, 0.022, dalle, terre=(0.42, 0.40, 0.38))
    for _ in range(22):                                                                     # des charbons, des bouts de planches
        x, z = rng.normal(0.4, 1.3), rng.normal(-0.9, 1.2)
        if abs(x) < 3.3 and abs(z) < 3.3 and math.hypot(x - FEU[0], z - FEU[2]) > 0.7:
            a = rng.uniform(0, 6.28)
            q, l = np.array((math.sin(a), 0, math.cos(a))), rng.uniform(0.08, 0.34)
            planche(bois, 'chene', (x, 0.085, z) - q * l, (x, 0.085, z) + q * l, rng.uniform(0.05, 0.12), 0.030, UP, np.asarray(NOIRCI) * rng.uniform(0.8, 1.5), 0.006, rng)
    eboulis(b, rng, ((-5.1, 0.8, 0.75, 16), (5.0, 0.2, 0.9, 18), (5.0, -3.2, 0.5, 6), (-1.9, 4.9, 0.5, 6), (3.3, 5.0, 0.6, 5), (-3.35, 0.7, 0.35, 5), (0.6, -5.0, 0.8, 8)), GR * 0.95, 'roc')
    # --- ce qui y vit : deux corbeaux, un nid, des fougères et des digitales, du lierre
    for at, d in (((-3.05, 6.30, -4.05), (0.7, 0, 0.8)), ((4.02, 2.93, 4.05), (-0.8, 0, 0.55))):
        sculpture(b, 'corbeau', 'ardoise', at, unit(d), UP, 0.62, (0.40, 0.41, 0.46), 2600)
    nid(b, (-4.10, 5.24, -0.70), 0.26, rng)
    r.herbes(p, 0.22, ((0, 0.24, 0.40), (1, 0.18, 0.28), (0, 0.18, 0.30)), (0.80, 0.92, 0.72), lambda q: q[1] > 6.9)
    r.lierre(p, ga, 0.2, 4.6, lambda s: 4.4 - 0.75 * abs(s - 1.7), 210)
    r.lierre(p, ar, 0.1, 3.2, lambda s: 3.9 - 0.9 * abs(s - 0.9), 130, tiges=4)
    for x, z, case, n in ((-3.3, 2.9, 0, 5), (-3.2, 1.9, 2, 4), (3.2, 3.1, 0, 5), (3.35, 2.0, 2, 3), (1.6, -3.3, 0, 4), (3.2, -1.9, 0, 3), (-4.95, 2.6, 0, 5), (4.95, 2.6, 2, 4), (-4.9, -1.5, 0, 5), (5.0, -1.9, 0, 5), (-2.2, 4.85, 1, 5), (2.5, 4.85, 1, 4)):
        plantes(p, rng, [(x + rng.normal(0, 0.22), 0.0, z + rng.normal(0, 0.22)) for _ in range(n)], case, (0.30, 0.58), (0.86, 0.95, 0.80), 3, 0.8)
    jeune_arbre(p, (-4.10, 1.10, 0.95), 2.1, rng, penche=(-0.10, 0.10))


# --- 2. La cloche tombée ---------------------------------------------------------------------------------------------------------

BRUN_ = (0.60, 0.53, 0.50)                                                                  # le chêne des charpentes de la guilde


def coucher(gueule, haut=UP):
    """La matrice qui tourne une pièce dont le bas (-y) doit regarder vers « gueule »."""
    y = -unit(gueule)
    x = unit(np.cross(haut, y))
    return np.stack([x, y, np.cross(x, y)], 1)


def carrefour(e):
    b, bois, p, rng = e.partie('murs'), e.partie('bois'), e.partie('plantes'), e.rng
    CR, VERT = np.array((0.855, 0.830, 0.785)), (0.66, 0.79, 0.72)
    CLAIR_ = CR * 1.07

    def pierre(i, dedans):
        def choisir(s, y, g):
            c = np.asarray(tints(g, CR, 0.055, 0.010)) * humide(y, s + 3 * i, g)
            haut = 7.0
            for x0, z0, x1, z1, lo, hi in MURS:                                             # la pluie noircit le haut des pans
                q = (r_[i].at(s, y, -0.3))
                if x0 < q[0] < x1 and z0 < q[2] < z1:
                    haut = max(hi, 0) if haut == 7.0 else max(haut, hi)
            c = c * (1 - 0.16 * np.clip(1 - (haut - y) / 0.9, 0, 1))
            if not dedans and y < 0.46:
                return 'taille', c * 0.90, 0.075
            if not dedans and 2.88 < y < 3.17:
                return 'taille', c * 1.05, 0.070
            return 'taille', c, 0.0
        return choisir
    r_ = Corps(W, W, 9.0, 0.0).murs
    coin = lambda s, y, g: ('taille', tints(g, CLAIR_, 0.04), 0.022)
    SN = r_[0].s(-2.92, 0)                                                                  # la niche de devant
    SF = r_[2].s(-2.35, 0)                                                                  # la baie aveugle de derrière

    def avant(r):
        r.niche(b, r.dehors[0], SN, 0.78, 0.96, 2.06, Ogive(0.86), 0.24, rng, 'taille', CLAIR_, 0.055, 10, 0.30, fond=(0.62, 0.76, 0.90), dedans=CR * 1.35)
        r.niche(b, r.dehors[2], SF, 2.42, 1.70, 2.75, Ogive(1.30), 0.26, rng, 'taille', CLAIR_, 0.060, 14, 0.24, fond=(0.98, 0.95, 0.90), dedans=CR * 1.35)
    r = elever(b, rng, 0.30, 0.05, pierre, coin, avant, long=(0.44, 0.86), profond=(0.22, 0.30), chanfrein=0.016, joint=0.011, jeu=0.003, sors=(0.0, 0.014), harpe=0.20, penche=1.6, rond=0.35, mortier=(0.70, 0.66, 0.60),
               coeur=dict(tint=(0.80, 0.77, 0.70), mortier=(0.66, 0.63, 0.57), pas=0.30, large=0.34), jambe=dict(longs=(0.34, 0.58), chanfrein=0.030, joint=0.011, jeu=0.004, sors=0.03, y1=2.3))
    av, dr, ar, ga = r.dehors
    iav, idr, iar, iga = r.dedans
    r.pierres_perdues(b, pierre(0, True), 0.16, (0.16, 0.30))
    r.mousse(p, 0.40, (0.66, 0.74, 0.50))
    # --- la niche de devant et son gardien ; la baie aveugle, son remplage cassé
    q = av.at(SN, 0.78, -0.06)
    block(b, 'taille', av.at(SN, 0.70, 0.02), (1.16, 0.16, 0.36), CLAIR_, None, 0.03, 0.004, rng)
    sculpture(b, 'garde', 'taille', q + UP * 0.02, av.n, UP, tint=(0.86, 0.84, 0.80), triangles=5200, taille=11.4, creux=0.62)
    remplage(b, ar, SF, 2.42, 1.70, 2.75, Ogive(1.30), -0.15, 'taille', CLAIR_ * 0.96, 0.085)
    # --- l'arc de l'entrée : ses premières pierres
    s0, w = av.s(0, 0), 2 * PORTE
    og = Ogive(1.95)
    for sg, nb in ((-1, 4), (1, 1)):
        A_ = np.linspace(-1, 0, 9) if sg < 0 else np.linspace(1, 0, 9)
        for i in range(nb):
            t = np.linspace(A_[i], A_[i + 1], 4)
            (xi, yi), (xe, ye) = trace_arc(w, 3.95, og, t), trace_arc(w, 3.95, og, t, 0.34)
            poly = np.vstack([np.stack([s0 + xi, yi], 1), np.stack([s0 + xe, ye], 1)[::-1]])
            for face, n in ((av, 0.05), (Mur(av.b - av.n * E, av.a - av.n * E, 9.0), 0.04)):
                P_ = poly if face is av else np.stack([av.long - poly[:, 0], poly[:, 1]], 1)
                pave(b, face.at, P_[::-1] if (sg > 0) == (face is av) else P_, n, 0.018, 'taille', tints(rng, CLAIR_, 0.04), rng, 0.008, -E / 2)
    # --- la fresque : un soleil et ses bandes, sur ce qui reste d'enduit
    x0, x1, ya, yb = -3.45, 0.55, 1.05, 3.95
    s0, wf, hf = iar.s(x0, 0), x1 - x0, yb - ya
    mur = lambda u, v, n=0.040: iar.at(s0 - (0 if iar.d[0] > 0 else wf) + (u if iar.d[0] > 0 else u) * wf, yb - v * hf, np.full(np.shape(u), n))
    lambeau(b, mur, rng, wf, hf, (0.87, 0.84, 0.77), 'crepi', 0.16, (0.12, 0.05, 0.10), ((0.13, 0.80, 0.22), (0.86, 0.22, 0.26), (0.93, 0.70, 0.18)), (55, 41), brule=(0.72, 0.68, 0.60), fin=0.05, dos=None)
    cx, cy = 0.46, 0.50
    R_ = 0.92
    U, V_ = np.meshgrid(np.linspace(cx - R_ / wf, cx + R_ / wf, 17), np.linspace(cy - R_ / hf, cy + R_ / hf, 17), indexing='ij')
    signe_sur(b, 2, 'soleil', mur(U, V_, 0.050), (0.88, 0.52, 0.28))
    for v0, v1, nom, t in ((0.905, 0.815, 'rosettes', (1.0, 0.66, 0.54)), (0.115, 0.185, 'losanges', (0.70, 0.92, 1.0))):
        v0, v1 = min(v0, v1), max(v0, v1)
        U, V_ = np.meshgrid(np.linspace(0.17, 0.80, 21), np.linspace(v0, v1, 3), indexing='ij')
        frise_sur(b, 2, nom, mur(U, V_, 0.050), t)
    # --- la cloche, tombée sur les pierres, son mouton encore sur elle
    monceau(b, *TAS, rng, CR * 0.92, 'taille', (0.60, 0.56, 0.50), 58, (0.16, 0.36))
    k = Bag()
    cloche(k, 0.0, 1.12, 0.66, 'laiton', VERT, (2, 'rosettes', (0.92, 0.86, 0.60)), ('chene', np.asarray(BRUN_) * 1.0, 1.55), ('forge', (0.40, 0.38, 0.38)), 34, 0.40)
    M = coucher((-0.42, -0.30, 0.86)) @ turn(14)
    bois.merge(k, (3.02, 1.38, -3.32), matrix=M)
    # --- ce qui portait la cloche : deux poutres en travers de l'angle, une corde
    B_ = np.asarray(BRUN_)
    for a, z, y, g_ in (((-0.55, -I - 0.10), (-I - 0.10, -0.75), 4.62, 0.27), ((-1.95, -I - 0.10), (-I - 0.10, -2.05), 5.02, 0.25)):
        poutre(bois, 'chene', (a[0], y, a[1]), (z[0], y + 0.03, z[1]), g_, g_ + 0.04, UP, B_, 0.022, rng)
    poutre(bois, 'chene', (-1.52, 4.90, -2.90), (-2.95, 4.83, -1.42), 0.17, 0.17, UP, B_ * 1.1, 0.016, rng)
    c0 = np.array((-2.15, 4.70, -2.18))
    pts = c0 + np.stack([0.05 * np.sin(np.linspace(0, 4, 13)), -np.linspace(0, 2.15, 13), 0.04 * np.cos(np.linspace(0, 3, 13))], 1)
    cord(bois, pts, 0.019, 7, 0.95)
    for i in range(7):
        a = 0.9 * i
        cord(bois, [pts[-1], pts[-1] + (0.03 * math.cos(a), -0.08, 0.03 * math.sin(a)), pts[-1] + (0.07 * math.cos(a), -0.17, 0.07 * math.sin(a))], 0.006, 4, 1.0)
    # --- le coq, tordu, au sommet
    g_ = Bag()
    girouette(g_, (0, 0, 0), rng, 'coq', 1.28, 0, 1.0)
    b.merge(g_, (-3.95, 7.32, -4.10), matrix=turn(38) @ turn(0, 0, -17))
    # --- un battant posé contre le mur de droite, l'autre à terre
    leaf = vantail(rng, 1.24, 2.12, (0.62, 0.42, 0.37), 'blanc', 'panneaux', None, (FER, 'crosses'), 0.07)
    bois.merge(leaf, (2.38, 0.02, Z0 + 0.36), matrix=turn(0, -9, 0) @ turn(0, 0, 2.5))
    # --- le sol en damier
    PAS_ = 2 * I / 15
    T1, T2 = np.array((0.74, 0.55, 0.48)), np.array((0.88, 0.85, 0.79))

    def carreau(x, z, g):
        i, j = int((x + I) / PAS_), int((z + I) / PAS_)
        return np.asarray(tints(g, T1 if (i + j) % 2 else T2, 0.08, 0.01)) * (0.90 + 0.10 * math.sin(2.1 * x) * math.sin(1.7 * z)) * humide(0.95, x + z, g, 0.45)
    dallage(b, -I, I, -I, I, rng, PAS_, (PAS_, PAS_), 'taille', T2, 0.040, 0.09, None, 0.012, 0.012, 0.002, carreau, terre=(0.56, 0.50, 0.43))
    dallage(b, -PORTE, PORTE, I, Z0 + 0.40, rng, 0.60, (0.8, 1.3), 'taille', CLAIR_, 0.050, 0.0, None, 0.026, 0.014, 0.006, None, terre=(0.56, 0.50, 0.43))
    # --- quelqu'un vient encore : des cierges devant la cloche, une guirlande de roses
    for at, n, q in (((1.62, 0.045, -2.30), 7, 0.17), ((2.50, 0.045, -2.02), 5, 0.14), ((1.52, 0.045, -3.05), 4, 0.12)):
        cierges(b, at, rng, n, q, ('laiton', OR), (0.10, 0.34), 0)
    b.lights.append([1.95, 0.85, -1.75, 'ffb060', 7.0, 2.8, 0.25])
    b.lights.append([1.10, 0.60, -2.90, 'ffb060', 3.5, 1.0, 0.0])
    tuiles_tombees(b, [(-2.6, 1.6), (2.9, 1.2), (-0.4, 3.0)], rng, TERRE_CUITE, n=6)
    eboulis(b, rng, ((-5.0, 0.8, 0.7, 12), (5.0, 0.2, 0.8, 14), (-3.35, 0.7, 0.35, 4), (0.6, -5.0, 0.7, 6), (3.9, 4.95, 0.4, 3)), CR * 0.95, 'taille')
    # --- des rosiers, des digitales, des marguerites
    ROSE = (0.86, 0.34, 0.36)
    r.lierre(p, av, av.s(-4.45, 0), av.s(-3.45, 0), lambda s: 3.9 - 0.8 * s, 70, fleurs=(ROSE, 30), tiges=3, vide=0.20)
    r.lierre(p, ga, 0.2, 5.0, lambda s: 4.7 - 0.80 * abs(s - 1.5), 220, fleurs=(ROSE, 60))
    r.lierre(p, dr, 0.0, 2.6, lambda s: 1.62, 90, fleurs=((0.95, 0.90, 0.84), 40), tiges=3, vide=0.24)
    r.herbes(p, 0.20, ((4, 0.18, 0.30), (0, 0.20, 0.34), (2, 0.24, 0.40)), (0.86, 0.95, 0.80), lambda q: q[1] > 6.9)
    for x, z, case, n in ((-3.3, 2.9, 2, 5), (-3.2, 1.9, 4, 6), (3.2, 3.1, 2, 4), (3.35, 2.0, 0, 4), (-4.95, 2.6, 4, 6), (4.95, 2.6, 2, 4), (-4.9, -1.5, 0, 5), (5.0, -1.9, 0, 5), (-2.2, 4.90, 4, 6), (3.5, 4.95, 2, 5), (-3.7, 4.95, 2, 5)):
        plantes(p, rng, [(x + rng.normal(0, 0.22), 0.0, z + rng.normal(0, 0.20)) for _ in range(n)], case, (0.30, 0.60), (0.90, 0.96, 0.84), 3, 0.8)


# --- 3. Le phare abandonné ----------------------------------------------------------------------------------------------------------

BANDES = ((1.08, 2.22), (3.36, 4.50), (5.64, 7.40))                                         # les bandes rouges du phare


def lanterne_de_phare(b, vb, at, rng, r=0.70, h=1.35, n=8, casse=(0, 1, 2), rouille_=(0.62, 0.44, 0.36), dome=(0.50, 0.72, 0.66)):
    """La cage vitrée d'un phare, crevée : des montants de fer, quelques vitres, la moitié de son dôme. casse : les pans sans rien."""
    at = np.asarray(at, float)
    a = 2 * np.pi * (np.arange(n) + 0.5) / n
    D_ = np.stack([np.sin(a), 0 * a, np.cos(a)], 1)
    tournage(b, 'forge', [(0, 0.0), (r * 1.12, 0.0), (r * 1.14, 0.03), (r * 1.10, 0.07), (r * 0.96, 0.08), (0, 0.075)], at, UP, 24, rouille_)
    for k in range(n):
        q, z = D_[k], D_[(k + 1) % n]
        perdu = k in casse[1:]
        top = h * (0.42 if perdu else 1.0)
        poutre(b, 'forge', at + q * r + UP * 0.05, at + q * r * (0.97 if not perdu else 1.10) + UP * top, 0.045, 0.045, unit(q), rouille_, 0.008, rng)
        for y in (0.10, h * 0.52, h):
            if (k in casse and y > 0.2) or (perdu and y > 0.2):
                continue
            poutre(b, 'forge', at + q * r + UP * y, at + z * r + UP * y, 0.040, 0.040, UP, rouille_, 0.006, rng)
        if k in casse:
            continue
        for y0, y1 in ((0.12, h * 0.50), (h * 0.55, h - 0.03)):
            if rng.random() < 0.30:
                continue
            A_, Z_ = at + q * r * 0.985, at + z * r * 0.985
            quad(vb, 'verre', A_ + UP * y0, Z_ + UP * y0, Z_ + UP * y1, A_ + UP * y1, tints(rng, (0.62, 0.86, 0.84), 0.06), two=True)
    t = np.linspace(0, np.pi / 2, 8)
    for k in range(n):                                                                      # le dôme, par quartiers de cuivre vert
        if k in casse:
            continue
        q, z = a[k], a[k] + 2 * np.pi / n
        u = np.linspace(q, z, 5)
        R_ = r * 1.10 * np.cos(t * 0.93)
        P = np.stack([np.sin(u)[:, None] * R_, np.broadcast_to(h + 0.02 + r * 0.72 * np.sin(t), (5, 8)), np.cos(u)[:, None] * R_], -1) + at
        N = unit(P - (at + UP * (h - 0.1)))
        c = tints(rng, dome, 0.07)
        uv = np.stack(np.meshgrid(u * r, t * r, indexing='ij'), -1)
        f = np.dot(np.cross(P[0, 1] - P[0, 0], P[1, 0] - P[0, 0]), N[0, 0]) < 0
        grid(b, 'lisse', P, uv, np.broadcast_to(teinte(c), P.shape), N, f)
        grid(b, 'lisse', P - N * 0.012, uv, np.broadcast_to(teinte(c) * 0.55, P.shape), -N, not f)
        tube(b, 'forge', P[0] + N[0] * 0.006, 0.014, 5, tint=rouille_)
    boule(b, 'lisse', at + UP * (h + r * 0.76), 0.085, dome, 12, 7)
    tube(b, 'forge', [at + UP * (h + r * 0.8), at + (0.05, h + r * 0.8 + 0.42, 0.0)], (0.016, 0.006), 6, tint=rouille_)
    return b


def lentille(b, vb, at, axe, rng, r=0.56, laiton=(0.92, 0.80, 0.56)):
    """La lentille d'un phare : ses anneaux de verre taillé dans leur monture, tombée sur le flanc ; un reste de lueur."""
    o, v = Bag(), Bag()
    for k, q in enumerate((0.24, 0.42, 0.60, 0.78, 0.96)):
        d = 0.075 * r / 0.56
        prof = [(r * q - d, 0.05), (r * q - d * 0.2, 0.135 - 0.014 * k), (r * q + d * 0.55, 0.05), (r * q + d * 0.55, -0.05), (r * q - d * 0.2, -0.135 + 0.014 * k), (r * q - d, -0.05), (r * q - d, 0.05)]
        tournage(v, 'verre', prof, (0, 0, 0), UP, 28, tints(rng, (0.56, 0.90, 0.88), 0.05))
    boule(v, 'verre', (0, 0, 0), r * 0.17, (0.70, 0.98, 0.95), 16, 9)
    boule(v, 'lueur', (0, 0, 0), r * 0.075, (0.45, 1.0, 0.92), 10, 6)
    for q, l in ((1.07, 0.075), (0.115 / 0.56, 0.05)):
        tournage(o, 'dorure', [(r * q - 0.02, -l), (r * q + 0.022, -l), (r * q + 0.030, 0), (r * q + 0.022, l), (r * q - 0.02, l), (r * q - 0.02, -l)], (0, 0, 0), UP, 32, laiton)
    for k in range(4):
        a = math.pi * k / 4 + 0.3
        d = np.array((math.sin(a), 0, math.cos(a)))
        for sg in (-1, 1):
            for y in (-0.10, 0.10):
                poutre(o, 'dorure', d * sg * r * 0.20 + UP * y, d * sg * r * 1.05 + UP * y * 0.7, 0.030, 0.014, UP, laiton, 0.004, rng)
    M = coucher(-np.asarray(axe, float))
    b.merge(o, at, matrix=M)
    vb.merge(v, at, matrix=M)
    return b


def phare(e):
    b, bois, p, vb, rng = e.partie('murs'), e.partie('bois'), e.partie('plantes'), e.partie('verre'), e.rng
    BL, RG, NU = np.array((0.95, 0.96, 0.95)), np.array((0.80, 0.46, 0.41)), np.array((0.76, 0.78, 0.79))
    f = rng.uniform(0, 6.28, 8)

    def ecaille(i, s, y):
        """Où la chaux est tombée : par plaques, surtout en bas et en haut des pans."""
        return math.sin(1.35 * s + f[i] + 0.9 * math.sin(1.1 * y + f[i + 4])) + 0.75 * math.sin(1.9 * y + f[i + 2] + math.sin(0.8 * s)) + 0.5 * np.clip(1 - y / 0.7, 0, 1)

    def pierre(i, dedans):
        def choisir(s, y, g):
            q = ecaille(i, s, y) + g.normal(0, 0.16)
            rouge = not dedans and any(a < y < z for a, z in BANDES)
            if q > (0.86 if dedans else 0.72):
                c = np.asarray(tints(g, NU, 0.10, 0.012))
            else:
                c = np.asarray(tints(g, RG if rouge else BL, 0.045, 0.008)) * (1 - 0.10 * np.clip((q + 0.2), 0, 1))
            return 'moellon', c * humide(y, s + 3 * i, g, 0.8), 0.0
        return choisir
    coin = lambda s, y, g: ('taille', np.asarray(tints(g, (0.80, 0.84, 0.86), 0.05)), 0.02)
    r = elever(b, rng, 0.285, 0.22, pierre, coin, long=(0.30, 0.66), profond=(0.22, 0.32), chanfrein=0.040, joint=0.010, jeu=0.016, sors=(0.0, 0.030), harpe=0.16, penche=3.0, rond=0.85, mortier=(0.86, 0.88, 0.87),
               coeur=dict(tint=(0.70, 0.76, 0.80), mortier=(0.60, 0.62, 0.62), pas=0.28, large=0.32), jambe=dict(longs=(0.34, 0.56), chanfrein=0.034, joint=0.012, jeu=0.012, sors=0.03))
    av, dr, ar, ga = r.dehors
    iav, idr, iar, iga = r.dedans
    r.pierres_perdues(b, lambda s, y, g: ('moellon', tints(g, NU, 0.10), 0.0), 0.26, (0.16, 0.30))
    r.mousse(p, 0.28, (0.74, 0.80, 0.50))
    # --- la lanterne crevée, au plus haut ; la lentille, tombée sur les pierres
    lanterne_de_phare(b, vb, (-3.80, 7.30, -4.10), rng)
    monceau(b, *TAS, rng, NU, 'moellon', (0.56, 0.54, 0.50), 66, (0.14, 0.32))
    L_ = np.array((2.72, 1.22, -2.86))
    lentille(b, vb, L_, unit((-0.40, 0.42, 0.82)), rng)
    b.halos.append([*L_, '66ffe6', 1.15])
    b.lights.append([*(L_ + (-0.55, 0.45, 0.95)), '5fe8d8', 8.5, 2.6, 0.12])
    # --- deux côtes de baleine au-dessus de l'entrée
    t = np.linspace(0, 1, 13)
    for sg in (-1, 1):
        x = sg * (1.76 - 2.08 * t ** 2.1 + 0.20 * np.sin(np.pi * t))
        y = 0.02 + 4.75 * np.sin(t * np.pi / 2 * 0.96) ** 0.94
        os_courbe(b, np.stack([x, y, np.full(13, Z0 + 0.17) - 0.10 * t + sg * 0.055 * t], 1), np.interp(t, (0, 0.05, 0.16, 0.55, 0.85, 1), (0.200, 0.185, 0.135, 0.130, 0.092, 0.036)), rng, 0.70, 11, 0, Z, (0.96, 0.935, 0.88))
        for q in (0.75, 2.2):
            xx = float(np.interp(q, y, x))
            for k in range(3):
                a = np.linspace(0, 2 * np.pi, 13)
                cord(b, np.stack([xx + 0.158 * np.cos(a), q + 0.028 * k + 0 * a, Z0 + 0.155 + 0.130 * np.sin(a)], 1), 0.014, 5, 0.95)
    b_ = Bag()
    for k in range(3):                                                                      # leur ligature, au sommet
        a = np.linspace(0, 2 * np.pi, 15)
        cord(b_, np.stack([0.17 * np.cos(a), 0.05 * k + 0.02 * np.sin(2 * a), 0.12 * np.sin(a)], 1), 0.016, 5, 0.95)
    b.merge(b_, (0.0, 4.40, Z0 + 0.075))
    bouee(b, (0.0, 4.32, Z0 + 0.08), 0.13, 0.34, ((0.70, 0.22, 0.18), (0.94, 0.92, 0.86)), -UP)
    # --- un filet sur le mur bas de gauche, ses flotteurs ; des bouées, une ancre, un aviron devant
    U, V_ = np.meshgrid(np.linspace(0, 1, 19), np.linspace(0, 1, 13), indexing='ij')
    x = -4.36 + 2.10 * U + 0.10 * (U - 0.5) * V_ * 3
    y = np.interp(U, (0, 0.30, 0.62, 1), (4.36, 3.30, 3.26, 2.92)) - V_ * np.interp(U, (0, 0.25, 0.6, 1), (2.9, 2.35, 2.1, 1.5)) + 0.07 * np.sin(9 * U + 1) * V_
    z = Z0 + 0.09 + 0.05 * np.sin(7 * U + 2 * V_) * np.minimum(V_ * 3, 1)
    P_ = np.stack([x, y, z], -1)
    filet_jete(b, P_, (0.40, 0.62, 0.62), 0.95, (), rng)
    for i in (1, 4, 7, 10, 13, 16):
        boule(b, 'bois', P_[i, -1] + (0, 0.004, 0.03), 0.070, tints(rng, (0.95, 0.72, 0.46), 0.1), 10, 6, 0.8, X)
    for x, y, k, c in ((1.92, 1.62, 0.135, 0), (2.36, 1.30, 0.120, 1), (3.98, 1.70, 0.130, 2)):
        ton = ((0.72, 0.22, 0.18), (0.26, 0.44, 0.54), (0.80, 0.62, 0.26))[c]
        cord(b, [(x, y + 0.42, Z0 + 0.03), (x, y + 0.12, Z0 + 0.13)], 0.010, 5, 0.95)
        bouee(b, (x, y + 0.10, Z0 + 0.15), k, k * 2.5, (ton, (0.94, 0.92, 0.86)), -UP + 0.10 * X)
    ancre(b, (3.10, 0.0, Z0 + 0.30), 1.72, rng, (0, -8, 5), (0.70, 0.58, 0.52))
    aviron(bois, (4.36, 0.02, Z0 + 0.34), (4.10, 2.45, Z0 + 0.10), rng, pale=(0.62, 0.26, 0.22))
    # --- l'échelle de corde qui montait à la lampe, le long du mur de gauche
    for sg in (-1, 1):
        y = np.linspace(5.1, 0.35, 15)
        cord(bois, np.stack([np.full(15, -I + 0.10) + 0.03 * np.sin(3 * y), y, -1.95 + sg * (0.21 + 0.02 * np.sin(2 * y))], 1), 0.016, 6, 0.95)
    for i, y in enumerate(np.arange(0.55, 5.0, 0.36)):
        if i in (4, 9):
            continue
        tube(bois, 'bois', [(-I + 0.10 + 0.03 * math.sin(3 * y), y + 0.01, -2.22), (-I + 0.10 + 0.03 * math.sin(3 * y), y - (0.10 if i == 7 else 0.0), -1.68)], 0.021, 7, tint=tints(rng, DERIVE, 0.06))
    # --- trois marches de bois flotté qui montaient en rond, prises dans le mur du fond
    for i in range(9):
        if i in (5,):
            continue
        s, y = iar.s(0.10 - 0.42 * i, 0), 2.40 + 0.29 * i
        poutre(bois, 'bois', iar.at(s, y, -0.12), iar.at(s, y + 0.01, 0.62), 0.33, 0.10, UP, tints(rng, (0.92, 0.95, 0.96), 0.07), 0.016, rng)
    # --- le sol : des dalles, et une rose des vents de galets au milieu
    libre = lambda x, z: math.hypot(x, z + 0.2) > 1.62
    dallage(b, -I, I, -I, I, rng, 0.60, (0.5, 1.0), 'taille', (0.78, 0.83, 0.86), 0.040, 0.08, libre, 0.024, 0.026, 0.014, None, 0.09, (0.66, 0.62, 0.54))
    dallage(b, -PORTE, PORTE, I, Z0 + 0.35, rng, 0.56, (0.6, 1.0), 'taille', (0.78, 0.83, 0.86), 0.045, 0.0, None, 0.026, 0.024, 0.012, None, 0.09, (0.66, 0.62, 0.54))
    galets(b, (0.0, -0.2), 1.56, rng)
    eboulis(b, rng, ((-5.1, 0.8, 0.75, 14), (5.0, 0.2, 0.9, 16), (5.0, -3.2, 0.5, 5), (0.6, -5.0, 0.8, 6), (-3.35, 0.7, 0.35, 4)), NU, 'moellon')
    for at, k, c in (((-1.95, 0.02, 4.98), 0.12, (0.74, 0.44, 0.34)), ((4.75, 0.30, 3.3), 0.10, (0.74, 0.44, 0.34)), ((-3.05, 0.055, 2.6), 0.11, (0.74, 0.44, 0.34))):
        etoile(b, at, k, rng.uniform(0, 70), UP if at[1] < 0.2 else X, c)
    r.herbes(p, 0.30, ((6, 0.26, 0.46), (7, 0.14, 0.22), (7, 0.14, 0.22)), (0.92, 0.96, 0.84), lambda q: q[1] > 6.9)
    for x, z, case, n in ((-3.3, 2.9, 6, 7), (3.2, 3.1, 6, 6), (3.35, 2.0, 7, 5), (-4.95, 2.9, 6, 8), (4.95, 2.6, 6, 7), (-4.9, -1.5, 6, 7), (5.0, -1.9, 7, 6), (-2.6, 4.90, 7, 7), (-3.9, 4.95, 6, 7), (2.2, 4.95, 7, 6), (-2.0, -4.95, 6, 8), (2.4, -4.95, 6, 7)):
        plantes(p, rng, [(x + rng.normal(0, 0.24), 0.0, z + rng.normal(0, 0.20)) for _ in range(n)], case, (0.34, 0.66) if case == 6 else (0.16, 0.26), (0.92, 0.96, 0.84), 3, 0.8)
    r.lierre(p, ar, 0.1, 2.6, lambda s: 2.9 - 0.8 * abs(s - 0.8), 70, cases=(0, 1), tint=(0.84, 0.90, 0.80), tiges=3)


def galets(b, centre, R, rng, tons=((0.95, 0.95, 0.93), (0.42, 0.58, 0.66), (0.84, 0.48, 0.40)), pas=0.098):
    """Une rose des vents en galets couchés dans la terre : ses huit branches, deux cercles."""
    cx, cz = centre
    a = np.linspace(0, 2 * np.pi, 49)
    P = np.vstack([[(cx, 0.030, cz)], np.stack([cx + np.sin(a) * (R + 0.05), 0 * a + 0.030, cz + np.cos(a) * (R + 0.05)], 1)])
    b.add('terre', P, [(0, i, i + 1) for i in range(1, 49)], P[:, [0, 2]], (0.80, 0.77, 0.71), np.broadcast_to(UP, P.shape))
    n = int(R / pas)
    for i in range(n + 1):
        q = i * pas
        m = max(1, int(round(2 * np.pi * q / pas)))
        for j in range(m):
            t = 2 * np.pi * (j + 0.5 * (i % 2)) / m
            if q > R * 0.97 or rng.random() < 0.05:
                continue
            u = q / R
            branche = lambda k, w, l: u < l and abs(((t * 4 / (2 * np.pi) + k) + 0.5) % 1 - 0.5) < w * (1 - u / l) + 0.010
            c = tons[2] if branche(0.0, 0.150, 0.84) else tons[1] if branche(0.5, 0.120, 0.64) else tons[1] if abs(u - 0.90) < 0.035 else tons[0]
            k = pas * rng.uniform(0.94, 1.08)
            boule(b, 'lisse', (cx + math.sin(t) * q, 0.034, cz + math.cos(t) * q), k / 2, tints(rng, c, 0.10, 0.012), 6, 3, 0.55)
    return b


CHOIX = {
    'numero': 113, 'element': 'La tour en ruine', 'boite': (W, 7.4, W),
    'choix': {
        1: {'titre': 'Le guet brûlé', 'texte': "gros blocs gris, plancher calciné, escalier en porte-à-faux, bannière bleue au corbeau, braises qui couvent", 'fait': guet},
        2: {'titre': 'La cloche tombée', 'texte': "pierre claire du bourg, fresque au soleil, gardien dans sa niche, cloche de bronze sur les pierres, cierges, rosiers", 'fait': carrefour},
        3: {'titre': 'Le phare abandonné', 'texte': "chaux blanche et bandes rouges, lanterne crevée, lentille qui luit encore, côtes de baleine à l'entrée", 'fait': phare},
    },
}


def rang(scene=2, haut=3.1, demi=7.2, detail=((-2.6, 6.1, -4.0), 2.4, 20), entree=((0.2, 1.9, 4.5), 3.4, 12), cap=26, arriere=-140, nuit=1.0, gens=(('bandit', 1.6, 6.4, 30, 3, ''),), **k):
    vue = {'scene': scene, 'creux': [-A, A, -Z0, Z0 + 0.4], 'look': [0.0, haut, 0.0], 'lentille': 28, **k}
    gens = [list(q) for q in gens]
    return [(940, [{**vue, 'cap': cap, 'plongee': 15, 'half': demi, 'large': 1.22, 'gens': gens}, {**vue, 'cap': arriere, 'plongee': 14, 'half': demi, 'large': 1.04}]),
            (640, [{**vue, 'look': list(entree[0]), 'half': entree[1], 'cap': entree[2], 'plongee': 6, 'large': 1.0}, {**vue, 'look': list(detail[0]), 'half': detail[1], 'cap': detail[2], 'plongee': 10 if len(detail) < 4 else detail[3], 'large': 0.95},
                   {**vue, 'nuit': 1, 'cap': cap - 6, 'plongee': 12, 'half': demi - 0.2, 'large': 1.2, 'clarte': nuit, 'gens': gens}])]


CHOIX['choix'][2]['vues'] = {'rangs': rang(detail=((2.2, 1.1, -2.6), 2.0, 8, 22), entree=((-0.6, 2.1, 4.5), 3.2, 10))}
CHOIX['choix'][3]['vues'] = {'rangs': rang(scene=3, detail=((2.2, 1.1, -2.6), 2.0, 6, 24), entree=((0.3, 2.3, 4.5), 3.4, 14))}
VUES = {'groupe_haut': 0, 'jeu': {'decor': 'maison:ruin_tower', 'cap': 28, 'plongee': 16}, 'groupe': [('r0_0', 1.0)], 'rangs': rang()}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
