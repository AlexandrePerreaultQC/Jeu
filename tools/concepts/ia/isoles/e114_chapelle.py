"""114. La chapelle effondrée (« ruin_chapel ») : 9 x 13 m, murs de 0.7 m, à ciel ouvert, l'entrée (2.2 m, son linteau à 3 m) devant au milieu,
l'autel au fond. Les pans debout sont les blocs du jeu (home_catalog.gd), hauteur par hauteur ; ce qui monte plus haut laisse voir au travers et
n'arrête pas les flèches. python e114_chapelle.py <dossier> [choix] [brouillon]"""
import sys

from ruine import *  # noqa: F401,F403
from ruine import boite  # noqa: F401
from atelier import lengths
from e92_lanternes import braises
from e98_autel import benitier, cierges, corail, livre_ouvert
from e104_taverne import crane_de_baleine, os_courbe
from sacre import BLEUS, ORS, ROUGES, nef, remplage

W, D, E = 9.0, 13.0, 0.7
A, Z0 = W / 2, D / 2
I, J = A - E, Z0 - E                                                                        # le nu des murs, dedans
PORTE = 1.1
MURS = [(-4.5, 5.8, -1.1, 6.5, 0, 4.2), (1.1, 5.8, 4.5, 6.5, 0, 3.6), (-1.1, 5.8, 1.1, 6.5, 3.0, 3.6),
        (-4.5, -6.5, -1.2, -5.8, 0, 3.6), (1.2, -6.5, 4.5, -5.8, 0, 3.0), (-1.2, -6.5, 1.2, -5.8, 0, 1.6), (-1.2, -6.5, -0.7, -5.8, 1.6, 4.6),
        (0.7, -6.5, 1.2, -5.8, 1.6, 4.6), (-1.2, -6.5, 1.2, -5.8, 4.6, 5.4),
        (-4.5, -5.8, -3.8, -3.2, 0, 3.8), (-4.5, -3.2, -3.8, -1.8, 0, 1.1), (-4.5, -1.8, -3.8, 0.2, 0, 3.0), (-4.5, 2.0, -3.8, 5.8, 0, 2.0),
        (3.8, -5.8, 4.5, -4.0, 0, 2.4), (3.8, -4.0, 4.5, -2.6, 0, 1.1), (3.8, -2.6, 4.5, 0.0, 0, 4.6), (3.8, 0.0, 4.5, 1.6, 0, 1.1),
        (3.8, 1.6, 4.5, 3.2, 0, 3.4), (3.8, 4.2, 4.5, 5.8, 0, 1.4),
        # les restes du pignon et les pierres du haut
        (-4.5, 5.8, -3.0, 6.5, 4.2, 4.9), (-2.4, 5.8, -1.6, 6.5, 4.2, 4.5), (1.1, 5.8, 2.2, 6.5, 3.6, 4.3), (-4.5, -5.8, -3.8, -5.0, 3.8, 4.5), (3.8, -1.6, 4.5, -0.7, 4.6, 5.3)]
AUTEL = np.array((0.0, 0.0, -5.10))                                                         # 2.0 x 0.95 x 0.8 m
BANCS = [np.array(q) for q in ((-2.8, 0.0, -1.75), (-2.8, 0.0, 0.85), (2.9, 0.0, -0.55))]   # 1.8 x 0.45 x 0.5 m
# les baies : (mur, ses deux bords, de gauche à droite vus de dehors, bas, haut) ; mur : 0 devant, 1 à droite, 2 au fond, 3 à gauche
ENTREE, CHEVET = (0, -PORTE, PORTE, 0.0, 3.0), (2, 0.7, -0.7, 1.6, 4.6)
FENETRES = ((3, -3.2, -1.8, 1.1, 9.0), (1, -2.6, -4.0, 1.1, 9.0), (1, 1.6, 0.0, 1.1, 9.0))
ECOINCONS = [(-0.7, -6.5, -0.42, -5.8, 4.0, 4.6), (0.42, -6.5, 0.7, -5.8, 4.0, 4.6)]        # au-dessus d'un arc, dans la baie carrée du chevet (à ajouter aux blocs du jeu)


def ou(m, i, q):
    """L'abscisse, sur le mur i, du point de coordonnée q (x devant et au fond, z sur les côtés)."""
    return m.s(q, 0) if i % 2 == 0 else m.s(0, q)


def elever(b, rng, rang, inegal, pierre, coin, baies, avant=None, blocs=(), coeur=None, jambe=None, **k):
    """Les quatre murs : leurs deux faces, leur blocage, les pierres qui bordent leurs baies. pierre(mur, dedans) rend la fonction qui choisit chaque pierre ;
    coin : celle des bords ; avant(r) : ce qu'il faut bâtir avant les pierres."""
    r = Ruine(W, D, MURS + list(blocs), E, rang, rng, inegal)
    for i, q0, q1, lo, hi in baies:
        for q, vers_ in ((q0, -1), (q1, 1)):
            r.jambage(b, r.dehors[i], ou(r.dehors[i], i, q), vers_, coin, y0=lo, y1=hi, **(jambe or {}))
    if avant:
        avant(r)
    for i in range(4):
        r.parer(b, r.dehors[i], pierre(i, False), coins=(0, 1), **k)
        r.parer(b, r.dedans[i], pierre(i, True), **k)
    r.blocage(b, **(coeur or {}))
    return r


def linteau(b, r, mat, tint, sors, long, y0=3.0, y1=3.6, chanfrein=0.03, jeu=0.010):
    """La pierre (ou la poutre) couchée sur l'entrée ; rien d'autre ne se pose à sa place."""
    for m in (r.dehors[0], r.dedans[0]):
        r.niches.append((m, m.s(0, 0), lambda q: long / 2 if y0 < q < y1 else 0.0))
    return block(b, mat, (0, (y0 + y1) / 2, (Z0 + J) / 2), (long, y1 - y0 - 0.01, E + 2 * sors), tint, None, chanfrein, jeu, r.rng, 0.4)


def sur(b, at, rot=None):
    """Un sac à remplir autour de l'origine, posé en « at » à la sortie : with sur(b, at) as o."""
    class _Pose:
        def __enter__(self):
            self.o = Bag()
            return self.o

        def __exit__(self, *_):
            b.merge(self.o, at, matrix=np.eye(3) if rot is None else rot)
    return _Pose()


# --- 1. La flèche couchée --------------------------------------------------------------------------------------------------------

def fleche_de_charpente(rng, demi, L, bois, ardoise, garde, plomb=(0.46, 0.48, 0.53)):
    """Une flèche debout, sa base à l'origine : quatre arêtiers, leurs ceintures, leurs écharpes, son aiguille, des voliges, et les ardoises que
    garde(pan, x, y) laisse (pan 0 : celui de +z). Rend (charpente, couverture)."""
    o, t = Bag(), Bag()
    SX, SZ = (-1, 1, 1, -1), (1, 1, -1, -1)

    def coin(i, y, dehors=0.0):
        q = demi * (1 - y / L) + dehors
        return np.array((SX[i % 4] * q, y, SZ[i % 4] * q))
    bois = np.asarray(bois)
    for i in range(4):
        poutre(o, 'chene', coin(i, rng.uniform(-0.45, 0.20)), coin(i, L * 0.985), 0.17, 0.17, unit((SX[i], 0, SZ[i])), tints(rng, bois, 0.06), 0.014, rng, scale=(1.0, 0.42))
    etages = [L * q for q in (0.03, 0.20, 0.37, 0.53, 0.67, 0.79)]
    for n, y in enumerate(etages):
        for i in range(4):
            if n and rng.random() < 0.08:
                continue
            poutre(o, 'chene', coin(i, y, -0.03), coin(i + 1, y, -0.03), 0.13, 0.13, UP, tints(rng, bois, 0.07), 0.012, rng)
            if n + 1 < len(etages) and (n + i) % 2 == 0:
                poutre(o, 'chene', coin(i, y + 0.08, -0.05), coin(i + 1, etages[n + 1] - 0.08, -0.05), 0.085, 0.085, UP, tints(rng, bois, 0.08), 0.010, rng)
    for i in (0, 1):
        poutre(o, 'chene', coin(i, etages[0]), coin(i + 2, etages[0]), 0.13, 0.13, UP, tints(rng, bois, 0.06), 0.012, rng)
    poutre(o, 'chene', (0, etages[0] - 0.5, 0), (0, L + 0.10, 0), 0.17, 0.17, X, bois * 0.95, 0.016, rng, scale=(1.0, 0.55))
    for i in range(4):
        n_ = np.array(((0, 0, 1), (1, 0, 0), (0, 0, -1), (-1, 0, 0))[i], float)
        for y in np.arange(0.45, L * 0.80, 0.34):
            if rng.random() < 0.34:
                continue
            a, z = coin(i, y) + n_ * 0.10, coin(i + 1, y) + n_ * 0.10
            u0, u1 = rng.uniform(0, 0.30) * (rng.random() < 0.4), 1 - rng.uniform(0, 0.35) * (rng.random() < 0.4)
            planche(o, 'chene', a + (z - a) * u0, a + (z - a) * u1, 0.16, 0.018, n_, tints(rng, bois * 1.10, 0.10), 0.004, rng)
        d = n_ * 0.115
        tube(t, 'forge', [coin(i, L * 0.60, 0.10), coin(i, L * 0.985, 0.045)], 0.040, 6, tint=plomb)
        if i == 2:                                                                          # le pan du dessous a tout perdu
            continue
        bardeaux(t, (coin(i, L * 0.965) + d, coin(i + 1, L * 0.965) + d), (coin(i, 0.15) + d, coin(i + 1, 0.15) + d), int(L / 0.27), 'ardoise', ardoise, rng, 0.23, 0.017, 1.45, 'ecaille', 0.5, 0.09, 0.008, 0.07,
                 dessin=lambda x, y, c, i=i: c if garde(i, x, y) else None)
    tournage(t, 'forge', [(0.0, -0.12), (0.10, -0.10), (0.125, 0.0), (0.095, 0.10), (0.04, 0.14), (0.03, 0.34), (0.0, 0.35)], (0, L + 0.06, 0), UP, 14, plomb)
    return o, t


def roue_de_cierges(b, at, haut, rng, r=0.64, n=8, allumes=(0, 1, 3, 4, 6)):
    """Une roue de fer et ses cierges, pendue de travers ; haut : où sa chaîne s'accroche."""
    at, haut = np.asarray(at, float), np.asarray(haut, float)
    M = turn(20) @ turn(0, 5, 8)
    o = Bag()
    a = np.linspace(0, 2 * np.pi, 33)
    p = np.stack([np.sin(a), 0 * a, np.cos(a)], 1)
    bande(o, 'forge', p * r, p, 0.080, 0.012, FER, caps=False)
    for k in range(n):
        d = np.array((math.sin(2 * math.pi * k / n), 0, math.cos(2 * math.pi * k / n)))
        tube(o, 'forge', [d * 0.05, d * r], 0.014, 6, tint=FER)
        tournage(o, 'forge', [(0, 0), (0.060, 0.0), (0.066, 0.016), (0.022, 0.022), (0, 0.022)], d * r + UP * 0.038, UP, 10, FER_CLAIR)
        if k in allumes:
            bougie(o, d * r + UP * 0.055, rng.uniform(0.10, 0.20), 0.024, pied=False, lumiere=False)
            o.halos.append([*(d * r + UP * 0.26), 'ffb860', 0.42])
        elif k % 2:
            tournage(o, 'lisse', [(0.034, 0.0), (0.026, 0.05), (0.0, 0.052)], d * r + UP * 0.055, UP, 9, (0.94, 0.89, 0.76))
    tournage(o, 'forge', [(0, -0.12), (0.045, -0.08), (0.075, 0.0), (0.045, 0.07), (0, 0.09)], (0, 0, 0), UP, 10, FER)
    for k in range(4):
        d = np.array((math.sin(math.pi * k / 2 + 0.39), 0, math.cos(math.pi * k / 2 + 0.39)))
        chaine(o, [d * r * 0.98 + UP * 0.04, UP * 0.70], rng, 0.066, 0.0085, FER)
    b.merge(o, at, matrix=M)
    chaine(b, [at + M @ (UP * 0.70), haut], rng, 0.085, 0.011, FER)
    b.lights.append([*(at + UP * 0.45), 'ffb060', 9.5, 3.0, 0.25])
    return b


def couchee(e):
    b, bois, t, p, rng = e.partie('murs'), e.partie('bois'), e.partie('toit'), e.partie('plantes'), e.rng
    SC, GR, G, F = np.array((0.86, 0.88, 0.91)), np.array((0.93, 0.93, 0.92)), (0.88, 0.90, 0.98), np.asarray(FUME) * 1.30

    def pierre(i, dedans):
        def choisir(s, y, g):
            u = g.random()
            c = np.asarray(tints(g, SC, 0.07, 0.010)) * ((1.08, 1.03, 0.94) if u < 0.15 else (1.05, 0.93, 0.82) if u < 0.20 else (0.80, 0.81, 0.83) if u < 0.36 else (1, 1, 1))
            return 'roc', c * humide(y, s + 3 * i, g), 0.0
        return choisir
    coin = lambda s, y, g: ('roc', tints(g, GR, 0.05), 0.02)
    r = elever(b, rng, 0.225, 0.26, pierre, coin, (ENTREE, CHEVET, *FENETRES), lambda r: linteau(b, r, 'roc', GR * 0.98, 0.06, 3.0, chanfrein=0.045), long=(0.36, 1.05), profond=(0.22, 0.32),
               chanfrein=0.030, joint=0.014, jeu=0.016, sors=(0.0, 0.045), harpe=0.20, penche=3.0, rond=0.6, mortier=(0.46, 0.48, 0.52),
               coeur=dict(tint=(0.74, 0.77, 0.82), mortier=(0.48, 0.49, 0.52), pas=0.30, large=0.34), jambe=dict(longs=(0.34, 0.50), chanfrein=0.034, joint=0.014, jeu=0.010, sors=0.03))
    av, dr, ar, ga = r.dehors
    iav, idr, iar, iga = r.dedans
    for i, q0, q1, lo, hi in (CHEVET, *FENETRES):
        r.appui(b, i, ou(r.dehors[i], i, q0), ou(r.dehors[i], i, q1), lo, rng, 'roc', GR)
    bas = lambda q: abs(q[1] - 1.1) < 0.2 or abs(q[1] - 1.6) < 0.15                          # les appuis
    r.pierres_perdues(b, pierre(0, False), 0.26, (0.16, 0.32), bas)
    r.mousse(p, 0.55, sauf=bas)
    # --- le portail de bois sculpté, que l'effondrement a épargné
    zf = Z0 + 0.19
    for sg in (-1, 1):
        x = sg * 1.34
        poutre(bois, 'chene', (x, 0.0, Z0 + 0.10), (x, 3.08, Z0 + 0.10), 0.34, 0.18, Z, tints(rng, F, 0.04), 0.022, rng)
        frise(bois, 1, 'tresse', (x, 0.42, zf + 0.0015), (x, 2.92, zf + 0.0015), Z, 0.25, np.asarray(GRAVE[1]) * 1.1)
        block(bois, 'roc', (x, 0.13, Z0 + 0.12), (0.50, 0.26, 0.30), tints(rng, GR, 0.04), None, 0.035, 0.012, rng, 0.5)
    poutre(bois, 'chene', (-1.98, 3.30, Z0 + 0.12), (1.98, 3.30, Z0 + 0.12), 0.22, 0.46, UP, tints(rng, F, 0.03), 0.028, rng)
    frise(bois, 1, 'spirales', (-1.80, 3.30, Z0 + 0.2315), (1.80, 3.30, Z0 + 0.2315), Z, 0.34, np.asarray(GRAVE[1]) * 1.1)
    for sg in (-1, 1):
        sculpture(bois, 'dragon', 'chene', (sg * 1.86, 3.36, Z0 + 0.14), unit((sg, 0.34, 0.24)), UP, 1.05, F * 0.92, 3400, miroir=sg < 0, creux=0.45)
    # --- ce qui reste du pignon : une rive gravée, une tête de dragon, un bout de chevron
    a_, z_ = np.array((-4.95, 3.92, Z0 + 0.10)), np.array((-2.62, 6.18, Z0 + 0.10))
    planche(bois, 'chene', a_, z_, 0.40, 0.075, Z, tints(rng, F, 0.03), 0.012, rng)
    frise(bois, 1, 'runes', a_ + (z_ - a_) * 0.10 + Z * 0.002, a_ + (z_ - a_) * 0.93 + Z * 0.002, Z, 0.28, np.asarray(GRAVE[1]) * 1.1)
    sculpture(bois, 'dragon', 'chene', a_ + (0.06, 0.06, -0.03), unit((-1, 0.42, 0)), UP, 1.25, F * 0.92, 3400, creux=0.45)
    poutre(bois, 'chene', (-4.62, 4.05, J + 0.18), (-3.10, 5.52, J + 0.18), 0.15, 0.17, UP, tints(rng, F * 0.9, 0.05), 0.014, rng)
    poutre(bois, 'chene', (-3.42, 5.34, Z0 + 0.30), (-3.42, 5.30, J - 1.30), 0.16, 0.16, UP, tints(rng, F * 0.9, 0.05), 0.014, rng)
    # --- la flèche, tombée en travers de la nef : sa base sur le mur de droite, sa pointe au-dessus de la porte
    L = 11.0
    onde = rng.uniform(0, 6.28, 8)

    def garde(i, x, y):
        q = 0.62 * math.sin(1.7 * y + onde[i] + 1.1 * math.sin(1.9 * x + onde[i + 4])) + 0.42 * math.sin(3.9 * y + 2.6 * x + onde[(i + 2) % 8]) + 0.9 * (y / L - 0.42)
        return q > (-0.30, 0.10, 0.0, -0.22)[i]
    AD = (0.72, 0.74, 0.79)
    f, ard = fleche_de_charpente(rng, 1.22, L, F, AD, garde)
    P0 = np.array((4.55, 6.05, -1.45))
    axe = unit(np.array((-0.15, 3.86, 6.15)) - P0)
    haut = unit(UP - axe * axe[1])
    M = np.stack([np.cross(axe, haut), axe, haut], 1) @ turn(5)
    bois.merge(f, P0, matrix=M)
    t.merge(ard, P0, matrix=M)
    g_ = Bag()
    girouette(g_, (0, 0, 0), rng, 'corbeau', 1.35, 90, 0.9)
    b.merge(g_, P0 + axe * (L + 0.42), matrix=M @ turn(0, 9, -16))
    sur_l_axe = lambda z: P0 + axe * ((z - P0[2]) / axe[2])
    # --- la roue de cierges, pendue à ce qui reste
    q = sur_l_axe(2.6)
    roue_de_cierges(b, (q[0], 2.90, q[2]), q - UP * 0.10, rng)
    # --- l'autel : une dalle fendue sur deux pierres, la stèle au serpent, des braises
    z = AUTEL[2]
    R = np.array((0.60, 0.63, 0.70))
    for sg in (-1, 1):
        block(b, 'roc', (sg * 0.70, 0.39, z), (0.42, 0.78, 0.62), tints(rng, R, 0.05), None, 0.05, 0.016, rng, 0.5)
    block(b, 'roc', (0, 0.40, z - 0.05), (1.06, 0.74, 0.44), R * 1.25, None, 0.030, 0.010, rng, 0.5)
    signe(b, 1, 'noeud', (0, 0.42, z + 0.1745), Z, 0.58, UP, G)
    for x0, x1, roulis in ((-1.0, 0.30, -0.8), (0.33, 1.0, 1.6)):
        block(b, 'roc', ((x0 + x1) / 2, 0.865, z), (x1 - x0, 0.17, 0.80), R * 1.12, turn(0, 0, roulis), 0.032, 0.012, rng, 0.6)
    frise(b, 1, 'runes', (-0.92, 0.868, z + 0.4035), (0.24, 0.868, z + 0.4035), Z, 0.115, G)
    P = [(-0.56, 0.0), (0.56, 0.0), (0.58, 0.22), (0.50, 0.46), (0.30, 0.61), (0.04, 0.66), (-0.24, 0.62), (-0.48, 0.48), (-0.57, 0.26)]
    silhouette(b, 'roc', P, (-0.05, 0.94, z - 0.28), X, UP, 1.0, 0.13, R * 1.05)
    signe(b, 1, 'serpent', (-0.05, 1.255, z - 0.2125), Z, 0.58, UP, G)
    c = np.array((0.02, 0.95, z + 0.12))
    tournage(b, 'forge', [(0.0, 0.0), (0.10, 0.0), (0.11, 0.02), (0.06, 0.05), (0.13, 0.09), (0.19, 0.14), (0.20, 0.15), (0.17, 0.14), (0.0, 0.10)], c, UP, 20, FER_CLAIR)
    braises(b, c + UP * 0.115, 0.155, rng, 22, 0.05)
    b.halos.append([*(c + UP * 0.20), 'ff8a3a', 0.8])
    b.lights.append([*(c + (0, 0.55, 0.35)), 'ff9040', 6.5, 2.6, 0.4])
    b.smokes.append([*(c + UP * 0.22), 0.28, 1.8])
    for at, n in (((-0.70, 0.952, z + 0.02), 6), ((0.72, 0.945, z - 0.04), 5)):
        cierges(b, at, rng, n, 0.13, None, (0.06, 0.24), 0)
    corne(b, (0.44, 0.99, z + 0.24), unit((1, 0.05, 0.25)), 0.28, 0.032, UP, cercle=('laiton', (0.80, 0.82, 0.86)))
    # --- les bancs : des troncs fendus
    for k, at in enumerate(BANCS):
        with sur(bois, at, turn((-3, 2, 4)[k])) as o:
            poutre(o, 'chene', (-0.90, 0.385, 0), (0.90, 0.385, 0), 0.47, 0.13, UP, tints(rng, F * 1.1, 0.05), 0.035, rng)
            for sg in (-1, 1):
                block(o, 'roc', (sg * 0.62, 0.16, 0), (0.30, 0.32, 0.40), tints(rng, GR * 0.9, 0.06), None, 0.045, 0.014, rng, 0.5)
            frise(o, 1, 'entailles', (-0.80, 0.385, 0.2365), (0.80, 0.385, 0.2365), Z, 0.085, GRAVE[1])
            for _ in range(5):
                q = rng.uniform(-0.8, 0.8)
                block(p, 'gazon', at + (q, 0.455, rng.uniform(-0.2, 0.1)), (rng.uniform(0.12, 0.26), 0.045, rng.uniform(0.09, 0.16)), tints(rng, (0.68, 0.76, 0.48), 0.1), turn(rng.uniform(0, 360)), 0.020, 0.008, rng, 0.95)
    # --- deux pierres gravées, appuyées contre la façade
    for x, h, s_, a in ((2.45, 1.12, 'betes', 2), (3.45, 0.92, 'noeud', -4)):
        Q = [(-0.33, 0.0), (0.33, 0.0), (0.345, h * 0.60), (0.24, h * 0.88), (0.02, h), (-0.22, h * 0.90), (-0.34, h * 0.62)]
        with sur(b, (x, 0.0, Z0 + 0.24), turn(a) @ turn(0, -9, 0)) as o:
            silhouette(o, 'roc', Q, (0, 0, 0), X, UP, 1.0, 0.12, tints(rng, R * 1.1, 0.05))
            signe(o, 1, s_, (0, h * 0.52, 0.0615), Z, 0.56, UP, G)
            frise(o, 1, 'runes', (-0.27, 0.13, 0.0610), (0.27, 0.13, 0.0610), Z, 0.095, G)
    # --- une lanterne, que quelqu'un vient encore allumer
    tube(b, 'forge', Ch.spline(np.array([(-1.34, 2.36, Z0 + 0.19), (-1.34, 2.58, Z0 + 0.34), (-1.34, 2.55, Z0 + 0.56), (-1.34, 2.44, Z0 + 0.58)]), 10), 0.014, 7, tint=FER)
    b.merge(lanterne(1, 2.1, rng), (-1.34, 2.46, Z0 + 0.58))
    # --- le sol : de grandes dalles, des ardoises brisées, l'herbe entre elles
    def dalle(x, z, g):
        return np.asarray(tints(g, SC * 1.02, 0.10, 0.012)) * humide(0.8, x + 2 * z, g, 0.6)
    dallage(b, -I, I, -J, J, rng, 0.74, (0.60, 1.30), 'roc', SC, 0.045, 0.10, None, 0.030, 0.050, 0.024, dalle, terre=(0.42, 0.42, 0.40))
    dallage(b, -PORTE, PORTE, J, Z0 + 0.45, rng, 0.58, (0.6, 1.1), 'roc', SC, 0.050, 0.0, None, 0.030, 0.045, 0.020, dalle, terre=(0.42, 0.42, 0.40))
    tuiles_tombees(b, [(q[0], q[2]) for q in (sur_l_axe(z) for z in (0.4, 1.6, 2.8, 4.0, 5.1))] + [(-1.2, -2.3), (1.9, -3.4), (5.1, -1.6), (5.2, -0.4), (0.9, 7.3)], rng, AD, 'ardoise', (0.22, 0.016, 0.28), 0.90, 12)
    eboulis(b, rng, ((-4.15, 1.1, 0.55, 12), (4.15, 3.7, 0.40, 7), (-5.0, 1.0, 0.8, 12), (5.0, 3.6, 0.6, 7), (5.0, -4.2, 0.6, 6), (-1.6, -7.0, 0.7, 6), (3.2, -5.2, 0.5, 6)), SC, 'roc', (0.10, 0.26))
    # --- un sorbier dans la fenêtre de gauche, du lierre, des fougères, un corbeau
    jeune_arbre(p, (-4.15, 1.10, -2.45), 2.1, rng, feuilles=((0.80, 0.90, 0.58), (0.92, 0.80, 0.46), (0.95, 0.62, 0.38)), penche=(-0.10, 0.08), n=80)
    for _ in range(9):
        q = np.array((-4.30, 2.55, -2.35)) + rng.normal(0, 1, 3) * (0.34, 0.34, 0.40)
        rameaux(p, 'baies', [q], [rng.normal(0, 0.6, 3) - UP * 0.4], [rng.normal(0, 1, 3)], [0.24], [0], [(0.98, 0.62, 0.42)], [UP], 2, 1.0, rng=rng)
    sculpture(b, 'corbeau', 'ardoise', sur_l_axe(0.1) + UP * 1.30, unit((0.6, 0, 0.8)), UP, 0.80, (0.42, 0.43, 0.48), 2600)
    r.lierre(p, ga, 0.2, 3.1, lambda s: 3.6 - 0.8 * abs(s - 1.2), 170, tiges=4)
    r.lierre(p, ar, 5.6, 8.8, lambda s: 3.4 - 0.7 * abs(s - 7.6), 120, tiges=4)
    r.lierre(p, dr, 6.6, 8.9, lambda s: 3.9 - 0.8 * abs(s - 7.6), 120, tiges=4)
    r.lierre(p, av, 6.9, 8.9, lambda s: 3.3 - 1.0 * (8.9 - s) * 0.6, 60, tiges=3)
    r.herbes(p, 0.24, ((0, 0.24, 0.40), (1, 0.18, 0.28), (0, 0.18, 0.30)), (0.80, 0.92, 0.72), lambda q: bas(q) or q[1] > 5.0)
    for x, z, case, n in ((-3.4, 5.2, 0, 6), (3.4, 5.3, 0, 5), (3.4, 2.4, 2, 4), (-3.45, 3.2, 0, 5), (3.45, -1.6, 0, 5), (3.3, -5.2, 0, 4), (-3.4, -4.6, 0, 5), (-1.9, -5.4, 2, 3), (-4.95, 3.4, 0, 6), (-4.95, -1.0, 1, 5), (4.95, 5.0, 1, 6), (4.95, 0.8, 0, 5),
                          (4.95, -3.0, 2, 4), (-2.6, 6.95, 1, 6), (-3.9, 6.95, 0, 4), (4.3, 6.95, 0, 4), (0.0, -6.95, 0, 6), (3.0, -6.95, 1, 5)):
        plantes(p, rng, [(x + rng.normal(0, 0.20), 0.0, z + rng.normal(0, 0.20)) for _ in range(n)], case, (0.28, 0.56), (0.86, 0.95, 0.80), 3, 0.8)


# --- 2. La voûte debout ----------------------------------------------------------------------------------------------------------

NERVURE = np.array([(-0.13, -0.10), (-0.13, 0.10), (0.02, 0.10), (0.06, 0.075), (0.10, 0.045), (0.155, 0.045), (0.175, 0.0), (0.155, -0.045), (0.10, -0.045), (0.06, -0.075), (0.02, -0.10)])   # x vers le dedans de l'arc


def arc_nerf(S, K, q=1.0, n=49):
    """Un arc de voûte : il part debout de S et finit couché en K (q = 1), ou s'y brise en pointe (q > 1)."""
    S, K = np.asarray(S, float), np.asarray(K, float)
    a = math.acos(1 - 1 / q) * np.linspace(0, 1, n)
    return S + (K - S) * (1, 0, 1) * (q * (1 - np.cos(a)))[:, None] + UP * ((K - S)[1] * np.sin(a) / math.sin(a[-1]))[:, None]


def nervure(b, pts, rng, mat='taille', tint=CALCAIRE, k=1.0, jusqu=1.0, pas=0.36, chute=0.0):
    """Une nervure bâtie claveau par claveau le long d'un arc, jusqu'à la part « jusqu » de sa longueur."""
    s = lengths(pts)
    n = max(1, int(round(s[-1] * jusqu / pas)))
    plan = unit(np.cross((pts[-1] - pts[0]) * (1, 0, 1), UP))
    for i in range(n):
        u = np.linspace(s[-1] * jusqu * i / n + 0.004, s[-1] * jusqu * (i + 1) / n - 0.004, 3)
        q = np.stack([np.interp(u, s, pts[:, j]) for j in range(3)], 1) + rng.normal(0, 0.004, 3)
        prisme(b, mat, q, NERVURE * k, plan, tints(rng, tint, 0.045))
    return b


def voutain(b, F, G, jusqu, rng, centre, mat='taille', tint=CALCAIRE, rang=0.23, long=0.42, epais=0.13):
    """Ce qui reste d'un voûtain entre deux arcs (mêmes points, même naissance) : des rangs de pierres, rompus en haut. centre : le milieu de la travée."""
    M_ = (F + G) / 2
    s = lengths(M_)
    en = lambda P, u: np.array([np.interp(u, s, P[:, j]) for j in range(3)])
    rangs = int(s[-1] * jusqu / rang)
    for i in range(1, rangs):
        u = (i + 0.5) * rang
        f, g = en(F, u), en(G, u)
        w = np.linalg.norm(g - f)
        if w < 0.16:
            continue
        t = unit(en(M_, u + 0.05) - en(M_, u - 0.05))
        d = unit(g - f)
        t = unit(t - d * np.dot(t, d))
        N = np.cross(t, d)
        if np.dot(N, (f + g) / 2 - centre) < 0:
            f, g, d, N = g, f, -d, -N
        n = max(1, int(round(w / long)))
        cut = np.concatenate([[0], (np.arange(1, n) + rng.uniform(-0.18, 0.18, n - 1)) / n, [1]]) * w
        for a, z in zip(cut[:-1], cut[1:]):
            if rng.random() < (0.55 if i == rangs - 1 else 0.22 if i == rangs - 2 else 0.0):
                continue
            block(b, mat, f + d * (a + z) / 2 + N * 0.10, (z - a - 0.012, epais, rang - 0.012), tints(rng, tint, 0.06), np.stack([d, N, t], 1), 0.014, 0.004, rng, 0.35)
    return b


def labyrinthe(b, centre, R, rng, clair, sombre, coeur, tours=6, r0=0.44, y=0.042):
    """Un labyrinthe dans le dallage : des allées rondes entre des filets d'ardoise. Chacune s'ouvre sur la suivante à l'opposé de la précédente."""
    cx, cz = centre
    at = lambda s, q, k: np.stack([cx + np.asarray(s, float), np.broadcast_to(np.asarray(k, float), np.shape(s)), cz - np.asarray(q, float)], -1)
    rond = lambda r, a: np.stack([np.sin(a) * r, -np.cos(a) * r], 1)                        # l'angle 0 : vers l'entrée (+z)
    pas, f = (R - r0) / tours, 0.036

    def secteur(ra, rz, a0, a1, c, haut, chanfrein=0.012):
        a = np.linspace(a0, a1, 4)
        P = np.vstack([rond(rz, a), rond(ra, a)[::-1]])
        if np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]) < 0:
            P = P[::-1]
        pave(b, at, P, haut, chanfrein, 'taille', c, rng, 0.010, -0.02, 0.35)
    trou = [(math.pi * (k % 2)) for k in range(tours + 1)]                                   # où chaque filet s'interrompt
    for k in range(tours + 1):
        r = r0 + k * pas
        n = max(8, int(round(2 * math.pi * r / 0.42)))
        ecart = 0.19 / r
        for j in range(n):
            a0, a1 = 2 * math.pi * j / n, 2 * math.pi * (j + 1) / n
            m = ((a0 + a1) / 2 - trou[k] + math.pi) % (2 * math.pi) - math.pi
            ouvert = abs(m) < ecart + math.pi / n
            secteur(r - f, r + f, a0, a1, tints(rng, clair if ouvert else sombre, 0.06), y + (0 if ouvert else 0.004), 0.008)
        if k < tours:
            n = max(6, int(round(2 * math.pi * (r + pas / 2) / 0.36)))
            d = rng.uniform(0, 6.28)
            for j in range(n):
                a0 = d + 2 * math.pi * j / n
                if rng.random() < 0.02:
                    continue
                secteur(r + f, r + pas - f, a0, a0 + 2 * math.pi / n, tints(rng, clair, 0.055), y + rng.uniform(-0.006, 0.004))
            a = trou[k] + (0.30 / (r + pas / 2)) * (1 if k % 2 else -1)                      # le filet qui barre l'autre sens
            secteur(r + f, r + pas - f, a - 0.034 / (r + pas / 2), a + 0.034 / (r + pas / 2), tints(rng, sombre, 0.05), y + 0.008, 0.006)
    a = np.linspace(0, 2 * np.pi, 25)[:-1]
    pave(b, at, np.stack([np.sin(a), np.cos(a)], 1)[::-1] * (r0 - f), y + 0.004, 0.014, 'taille', coeur, rng, 0.010, -0.02, 0.35)
    return b


def liane(b, pts, rng, n=80, rayon=0.17, tint=(0.80, 0.92, 0.72), long=(0.16, 0.30), fleurs=None, cases=(2, 3), mat='lierre'):
    """Une plante enroulée le long d'une ligne, sa tige et ses roses. fleurs : (teinte, combien)."""
    s = lengths(pts)
    en = lambda u: np.array([np.interp(u, s, pts[:, j]) for j in range(3)])
    u = np.linspace(0, s[-1], 60)
    axe = unit(pts[-1] - pts[0])
    c, d = unit(np.cross(axe, UP + 0.3 * X)), None
    d = np.cross(axe, c)
    tube(b, 'ecorce', np.stack([en(q) + (c * math.cos(4.2 * q) + d * math.sin(4.2 * q)) * rayon * 0.92 for q in u]), np.linspace(0.024, 0.007, 60), 5, tint=(0.60, 0.54, 0.48))

    def autour(q):
        a = rng.uniform(0, 6.28)
        o = unit(c * math.cos(a) + d * math.sin(a) + UP * 0.35)
        return en(q) + o * rayon * rng.uniform(0.75, 1.15), o
    for _ in range(n):
        q, o = autour(s[-1] * rng.random() ** 1.15)
        rameaux(b, mat, [q], [axe * rng.normal(0.3, 0.8) + UP * 0.2 + rng.normal(0, 0.5, 3)], [o + rng.normal(0, 0.25, 3)], [rng.uniform(*long)], [int(cases[rng.integers(len(cases))])], [tints(rng, tint, 0.14, 0.03)], [o + UP * 0.5], 2, 1.0, rng=rng)
    for _ in range(fleurs[1] if fleurs else 0):
        q, o = autour(s[-1] * rng.random() ** 1.1)
        rose(b, q + o * 0.05, o, rng.uniform(0.055, 0.090), tints(rng, fleurs[0], 0.10, 0.02))
    return b


def fleuron(b, at, haut, r, rng, tint, reste=1.0):
    """Un pinacle à crochets : son dé, sa pointe à quatre arêtes, ses feuilles ; « reste » : la part que le temps a laissée."""
    at = np.asarray(at, float)
    block(b, 'taille', at + UP * haut * 0.14, (r * 2, haut * 0.28, r * 2), tints(rng, tint, 0.04), None, 0.018, 0.004, rng, 0.25)
    block(b, 'taille', at + UP * haut * 0.30, (r * 2.7, haut * 0.055, r * 2.7), tints(rng, np.asarray(tint) * 1.04, 0.03), None, 0.016, 0.004, rng, 0.25)
    n = 5
    y = np.linspace(0.33, 0.90, n + 1)
    for i in range(n):
        if (i + 1) / n > reste + 0.01:
            break
        w = [r * 0.98 * (1 - (q - 0.33) / 0.62) for q in (y[i], y[i + 1])]
        tournage(b, 'taille', [(0.0, haut * y[i] + 0.003), (w[0] * 1.414, haut * y[i] + 0.003), (w[1] * 1.414, haut * y[i + 1] - 0.003), (0.0, haut * y[i + 1] - 0.003)], at, UP, 4, tints(rng, tint, 0.05), facettes=True)
        for k in range(4):                                                                  # ses crochets
            d = np.array(((0, 0, 1), (1, 0, 0), (0, 0, -1), (-1, 0, 0))[k], float)
            q = at + UP * haut * (y[i] + 0.035) + d * w[0] * 1.36
            boule(b, 'taille', q + d * r * 0.10, r * 0.20, tints(rng, np.asarray(tint) * 1.05, 0.05), 7, 5, 0.85)
    if reste >= 1:
        tournage(b, 'taille', [(0.0, -0.10 * haut), (r * 0.16, -0.08 * haut), (r * 0.52, -0.035 * haut), (r * 0.44, 0.0), (r * 0.16, 0.012 * haut), (r * 0.30, 0.035 * haut), (0.0, 0.062 * haut)], at + UP * haut * 0.965, UP, 9, np.clip(np.asarray(tint) * 1.05, 0, 1))
    return b


def debout(e):
    b, v, p, vb, rng = e.partie('murs'), e.partie('voute'), e.partie('plantes'), e.partie('verre'), e.rng
    CR = np.array((0.800, 0.780, 0.745))
    CL, OG = CR * 1.07, Ogive(1.05)

    def pierre(i, dedans):
        def choisir(s, y, g):
            c = np.asarray(tints(g, CR, 0.075, 0.012)) * humide(y, s + 3 * i, g, 0.6)
            if not dedans and y < 0.46:
                return 'taille', c * 0.92, 0.070
            if 0.88 < y < 1.12:                                                             # le bandeau sous les fenêtres, dehors et dedans
                return 'taille', c * 1.05, 0.045
            return 'taille', c, 0.0
        return choisir
    coin = lambda s, y, g: ('taille', tints(g, CL, 0.04), 0.022)
    SC_ = A                                                                                 # le milieu du chevet

    def avant(r):
        linteau(b, r, 'taille', CL, 0.055, 2.9, jeu=0.003)
        r.baie(b, 2, SC_, 1.6, 1.4, 3.0, OG, 0.22, rng, 'taille', CL, CR * 1.20, 0.05, 12)
        r.niche(b, r.dedans[3], r.dedans[3].s(0, -0.80), 1.28, 0.62, 1.10, Ogive(0.50), 0.16, rng, 'taille', CL, 0.045, 8, 0.24, fond=(0.70, 0.68, 0.64), dedans=CR * 1.15)
    r = elever(b, rng, 0.30, 0.05, pierre, coin, (ENTREE, *FENETRES), avant, ECOINCONS, long=(0.44, 0.88), profond=(0.22, 0.30), chanfrein=0.016, joint=0.011, jeu=0.003, sors=(0.0, 0.014), harpe=0.20, penche=1.6, rond=0.35, mortier=(0.72, 0.69, 0.63),
               coeur=dict(tint=(0.82, 0.79, 0.73), mortier=(0.68, 0.65, 0.60), pas=0.30, large=0.34), jambe=dict(longs=(0.32, 0.50), chanfrein=0.028, joint=0.011, jeu=0.004, sors=0.03))
    av, dr, ar, ga = r.dehors
    iav, idr, iar, iga = r.dedans
    bas = lambda q: abs(q[1] - 1.1) < 0.2 or abs(q[1] - 1.6) < 0.15
    r.pierres_perdues(b, pierre(0, True), 0.14, (0.16, 0.28), bas)
    r.mousse(p, 0.36, (0.66, 0.74, 0.50), sauf=bas)
    for i, q0, q1, lo, hi in FENETRES:
        r.appui(b, i, ou(r.dehors[i], i, q0), ou(r.dehors[i], i, q1), lo, rng, 'taille', CL)
    # --- les arcs des fenêtres et du portail : leurs premières pierres
    r.depart(b, 3, ou(ga, 3, -2.5), 1.4, 2.72, Ogive(1.10), -1, 3, rng, 'taille', CL)
    r.depart(b, 3, ou(ga, 3, -2.5), 1.4, 2.72, Ogive(1.10), 1, 1, rng, 'taille', CL)
    r.depart(b, 1, ou(dr, 1, 0.8), 1.6, 2.95, Ogive(1.25), 1, 4, rng, 'taille', CL)
    r.depart(b, 1, ou(dr, 1, 0.8), 1.6, 2.95, Ogive(1.25), -1, 1, rng, 'taille', CL)
    r.depart(b, 1, ou(dr, 1, -3.3), 1.4, 2.72, Ogive(1.10), -1, 3, rng, 'taille', CL)
    r.depart(b, 0, A, 2.2, 3.60, Ogive(1.62), -1, 4, rng, 'taille', CL, 0.34, 12, 0.05)
    r.depart(b, 0, A, 2.2, 3.60, Ogive(1.62), 1, 2, rng, 'taille', CL, 0.34, 12, 0.05)
    # --- le portail : deux colonnes à feuilles, le soleil sur le linteau
    for sg in (-1, 1):
        colonne(b, (sg * 1.32, 0.0, Z0 + 0.17), 3.02, 0.105, rng, 'taille', CL, 14, 0.18, 'feuilles')
        frise(b, 2, 'pampre', (sg * 0.95 - 0.42, 3.30, Z0 + 0.0565), (sg * 0.95 + 0.42, 3.30, Z0 + 0.0565), Z, 0.30, np.asarray(GRAVE[2]))
    tournage(b, 'taille', [(0.0, 0.0), (0.30, 0.0), (0.31, 0.03), (0.27, 0.045), (0.0, 0.045)], (0, 3.30, Z0 + 0.05), Z, 28, CL)
    signe(b, 2, 'soleil', (0, 3.30, Z0 + 0.0965), Z, 0.50, UP, DORE)
    # --- la croisée d'ogives qui tient encore, au-dessus du chœur
    S1, S2, S3, S4 = (np.array((x, 2.25, z)) for x, z in ((-3.66, -5.66), (3.66, -5.66), (-3.66, -1.45), (3.66, -1.45)))
    K, T_, B_ = np.array((0.0, 6.25, -3.56)), np.array((0.0, 5.98, -1.45)), np.array((0.0, 5.84, -5.66))
    for S in (S1, S2, S3, S4):
        colonne(v, S * (1, 0, 1), 2.27, 0.115, rng, 'taille', CL, 14, 0.14, 'feuilles')
    CV = CR * 1.03
    diag = [arc_nerf(S, K) for S in (S1, S2, S3, S4)]
    for P in diag:
        nervure(v, P, rng, 'taille', CV)
    double = [arc_nerf(S, T_, 1.32) for S in (S3, S4)]
    fond = [arc_nerf(S, B_, 1.32) for S in (S1, S2)]
    for P in double:
        nervure(v, P, rng, 'taille', CV, 1.30)
    for P in fond:
        nervure(v, P, rng, 'taille', CV, 0.86)
    F1, F2 = arc_nerf(S1, (-3.66, 5.10, -3.56), 1.25), arc_nerf(S3, (-3.66, 5.10, -3.56), 1.25)
    G2 = arc_nerf(S4, (3.66, 5.10, -3.56), 1.25)
    nervure(v, F1, rng, 'taille', CV, 0.80)
    nervure(v, F2, rng, 'taille', CV, 0.80, 0.62)
    nervure(v, G2, rng, 'taille', CV, 0.80, 0.55)
    K2 = np.array((0.0, 6.25, 0.66))
    for S, q in ((S3, 0.30), (S4, 0.44)):                                                   # la travée suivante, tombée
        nervure(v, arc_nerf(S, K2), rng, 'taille', CV, 1.0, q)
    tournage(v, 'taille', [(0.0, -0.20), (0.24, -0.20), (0.33, -0.14), (0.35, 0.0), (0.33, 0.10), (0.20, 0.17), (0.0, 0.17)], K, UP, 22, CL)
    signe(v, 2, 'soleil', K - UP * 0.203, -UP, 0.46, Z, DORE)
    C_ = np.array((0.0, 2.25, -3.56))
    WEB = CR * 1.08
    for F, G, q in ((F1, diag[0], 0.86), (fond[0], diag[0], 0.84), (fond[1], diag[1], 0.66), (G2, diag[3], 0.60), (double[1], diag[3], 0.40), (double[0], diag[2], 0.52), (F2, diag[2], 0.56)):
        voutain(v, F, G, q, rng, C_, 'taille', WEB)
    # --- deux pinacles restés debout
    fleuron(v, (-3.85, 4.88, 6.15), 2.05, 0.21, rng, CL)
    fleuron(v, (4.15, 5.28, -1.15), 2.05, 0.21, rng, CL, 0.50)
    # --- le grand vitrail, à moitié crevé
    f_ = rng.uniform(0, 6.28, 4)
    cy = 2.02

    def couleur(x, y):
        q = math.sin(3.1 * x + f_[0] + 1.3 * math.sin(2.3 * y + f_[1])) + 0.8 * math.sin(4.7 * y + f_[2] - 2.2 * x) + 1.9 * (y - 1.45) + 1.3 * (abs(x) > 0.52)
        if q < -0.25:
            return None
        d, a = math.hypot(x, y - cy), math.atan2(x, y - cy)
        rayon = abs((a * 12 / (2 * math.pi) + 0.5) % 1 - 0.5)
        pal = ROUGES if abs(x) > 0.575 else ORS if d < 0.20 or (d < 0.66 and rayon < 0.40 * (1 - d / 0.78)) else ROUGES if abs(d - 0.74) < 0.055 else BLEUS
        return np.asarray(pal[int(rng.integers(len(pal)))]) * rng.uniform(0.95, 1.40) * 1.15
    verriere(b, vb, ar, SC_, 1.6, 1.4, 3.0, OG, -E / 2, rng, couleur)
    remplage(b, ar, SC_, 1.6, 1.4, 3.0, OG, -E / 2, 'taille', CL, 0.080)
    for at, ton, k in (((0.0, 3.3, -4.6), '5a86ff', 2.6), ((0.0, 3.7, -5.0), 'ffb850', 1.7), ((0.0, 3.4, -7.4), '5a86ff', 1.8)):
        b.lights.append([*at, ton, 7.0, k, 0.10])
    # --- l'autel de pierre, son drap rouge, un livre, des cierges
    z = AUTEL[2]
    block(b, 'taille', (0, 0.06, z), (1.96, 0.12, 0.78), CR, None, 0.016, 0.003, rng, 0.2)
    block(b, 'taille', (0, 0.46, z - 0.03), (1.74, 0.70, 0.54), CR * 0.96, None, 0.008)
    for x in (-0.80, -0.40, 0.40, 0.80):
        colonne(b, (x, 0.12, z + 0.29), 0.68, 0.042, rng, 'taille', CL, 12, 0.0, 'simple', 0.04, None)
    block(b, 'taille', (0, 0.875, z), (2.0, 0.15, 0.80), CL, None, 0.022, 0.003, rng, 0.2)
    frise(b, 2, 'arcs', (-0.94, 0.875, z + 0.4035), (0.94, 0.875, z + 0.4035), Z, 0.10, GRAVE[2])
    u = np.linspace(-0.40, 0.40, 23)
    y_ = np.array([0.40, 0.70, 0.945, 0.957, 0.957, 0.957, 0.957, 0.945, 0.80, 0.62, 0.44, 0.24])
    q_ = np.array([-0.425, -0.420, -0.408, -0.30, -0.10, 0.10, 0.30, 0.412, 0.425, 0.430, 0.434, 0.438])
    P = np.stack([np.stack([np.full(12, x), y_ - (0.10 * (0.5 + 0.5 * math.sin(9 * x + 1.0)) * (np.arange(12) == 11)), z + q_ + 0.016 * math.sin(x * 23) * (np.arange(12) > 7)], 1) for x in u])
    toile(b, P, 'laine', (0.62, 0.085, 0.10))
    U, V_ = np.meshgrid(np.linspace(0.5 - 0.26, 0.5 + 0.26, 9), np.linspace(0, 1, 9), indexing='ij')
    Q = np.stack([-0.40 + 0.80 * U, 0.80 - 0.42 * V_, np.full(U.shape, z + 0.4455)], -1)
    signe_sur(b, 2, 'soleil', Q, DORE)
    livre_ouvert(b, (0.0, 0.962, z + 0.12), 6, (0.36, 0.20, 0.14))
    for at, n, q in (((-0.68, 0.952, z + 0.02), 7, 0.16), ((0.70, 0.952, z + 0.02), 6, 0.15), ((-1.52, 0.045, z + 0.20), 6, 0.17), ((1.52, 0.045, z + 0.35), 5, 0.15)):
        cierges(b, at, rng, n, q, ('laiton', OR), (0.08, 0.32), 0)
    b.lights.append([0.0, 1.65, z + 0.75, 'ffb060', 8.0, 2.8, 0.25])
    q = iga.at(iga.s(0, -0.80), 1.285, -0.12)
    cierges(b, q, rng, 6, 0.15, ('laiton', OR), (0.10, 0.34), 0)
    b.lights.append([*(q + X * 0.55 + UP * 0.45), 'ffb060', 5.0, 1.7, 0.10])
    # --- les bancs de pierre
    for k, at in enumerate(BANCS):
        with sur(b, at) as o:
            block(o, 'taille', (0, 0.392, 0), (1.80, 0.115, 0.50), tints(rng, CL, 0.03), None, 0.026, 0.004, rng, 0.3)
            frise(o, 2, 'rosettes', (-0.86, 0.392, 0.2520), (0.86, 0.392, 0.2520), Z, 0.080, GRAVE[2])
            for sg in (-1, 1):
                silhouette(o, 'taille', [(-0.20, 0.0), (0.20, 0.0), (0.20, 0.05), (0.13, 0.12), (0.12, 0.22), (0.20, 0.335), (-0.20, 0.335), (-0.12, 0.22), (-0.13, 0.12), (-0.20, 0.05)], (sg * 0.62, 0, 0), -Z, UP, 1.0, 0.16, tints(rng, CR, 0.04))
    # --- le sol : des dalles claires, et le labyrinthe
    AR = np.array((0.52, 0.55, 0.62))
    ou_, R_ = (0.0, 2.55), 2.62
    libre = lambda x, z: math.hypot(x - ou_[0], z - ou_[1]) > R_ + 0.30
    dalle = lambda x, z, g: np.asarray(tints(g, CL, 0.06, 0.010)) * humide(0.95, x + z, g, 0.45)
    dallage(b, -I, I, -J, J, rng, 0.55, (0.55, 0.95), 'taille', CL, 0.040, 0.05, None, 0.016, 0.014, 0.003, lambda x, z, g: dalle(x, z, g) if libre(x, z) else dalle(x, z, g) * 0.96, terre=(0.56, 0.52, 0.45))
    a = np.linspace(0, 2 * np.pi, 49)
    b.add('taille', np.vstack([[(ou_[0], 0.052, ou_[1])], np.stack([ou_[0] + np.sin(a) * (R_ + 0.10), 0 * a + 0.052, ou_[1] + np.cos(a) * (R_ + 0.10)], 1)]), [(0, i, i + 1) for i in range(1, 49)], np.zeros((50, 2)), AR * 0.75, np.broadcast_to(UP, (50, 3)))
    labyrinthe(b, ou_, R_, rng, CL * 1.02, AR, (0.95, 0.80, 0.52), y=0.070)
    signe(b, 2, 'soleil', (ou_[0], 0.0765, ou_[1]), UP, 0.70, -Z, (0.62, 0.34, 0.18))
    dallage(b, -PORTE, PORTE, J, Z0 + 0.50, rng, 0.60, (0.8, 1.3), 'taille', CL, 0.055, 0.0, None, 0.024, 0.014, 0.005, None, terre=(0.56, 0.52, 0.45))
    eboulis(b, rng, ((-4.15, 1.1, 0.55, 9), (4.15, 3.7, 0.40, 6), (-5.0, 1.0, 0.8, 10), (5.0, 3.6, 0.6, 6), (5.0, -4.4, 0.6, 6), (3.2, -2.9, 0.45, 5), (1.8, -7.0, 0.7, 6)), CR * 0.97, 'taille', (0.10, 0.26))
    # --- des rosiers
    ROSE, BLANC = (0.86, 0.32, 0.35), (0.97, 0.92, 0.86)
    r.lierre(p, av, av.s(2.15, 0), av.s(4.45, 0), lambda s: 3.4 - 0.55 * (8.95 - s), 120, fleurs=(ROSE, 46), tiges=4, vide=0.22)
    r.lierre(p, ga, 8.6, 12.8, lambda s: 1.95, 130, fleurs=(BLANC, 46), tiges=4, vide=0.26)
    r.lierre(p, dr, 6.6, 9.0, lambda s: 4.4 - 0.9 * abs(s - 7.9), 130, fleurs=(ROSE, 40), tiges=4, vide=0.26)
    r.lierre(p, ar, 5.8, 8.8, lambda s: 3.4 - 0.6 * abs(s - 7.8), 110, tiges=4)
    n = int(len(diag[3]) * 0.80)
    liane(p, np.vstack([np.stack([np.full(6, 3.66), np.linspace(0.15, 2.1, 6), np.full(6, -1.45)], 1), diag[3][:n]]), rng, 150, 0.19, fleurs=(ROSE, 52))
    r.herbes(p, 0.18, ((4, 0.18, 0.30), (0, 0.20, 0.34), (2, 0.24, 0.40)), (0.86, 0.95, 0.80), lambda q: bas(q) or q[1] > 5.0)
    for x, z, case, n in ((-3.4, 5.2, 4, 6), (3.4, 5.3, 2, 5), (3.4, 2.4, 0, 4), (-3.45, 3.2, 2, 4), (3.45, 0.7, 4, 6), (3.3, -3.4, 2, 4), (-3.4, -3.6, 0, 4), (-4.95, 3.4, 2, 5), (-4.95, -1.0, 4, 7), (4.95, 5.0, 4, 7), (4.95, 0.8, 2, 5),
                          (4.95, -3.0, 4, 6), (-2.6, 6.95, 4, 7), (-3.9, 6.95, 2, 5), (2.2, 6.95, 4, 6), (0.0, -6.95, 0, 6), (3.0, -6.95, 2, 5)):
        plantes(p, rng, [(x + rng.normal(0, 0.20), 0.0, z + rng.normal(0, 0.20)) for _ in range(n)], case, (0.28, 0.58), (0.90, 0.96, 0.84), 3, 0.8)


# --- 3. La nef de la baleine -----------------------------------------------------------------------------------------------------

OS = np.array((0.96, 0.94, 0.89))


def vertebre(b, at, d, k, rng, tint=OS, epine=1.0, ailes=1.0):
    """Une vertèbre de baleine : son corps en bobine, son épine, ses deux ailes. d : le sens de l'échine ; k : sa taille (1 : 0.37 m de large)."""
    at, d = np.asarray(at, float), unit(d)
    u = unit(UP - d * d[1]) if abs(d[1]) < 0.94 else unit(Z - d * d[2])
    w = np.cross(d, u)
    c = tints(rng, tint, 0.05)
    tournage(b, 'os', [(0.0, -0.15 * k), (0.185 * k, -0.15 * k), (0.15 * k, -0.06 * k), (0.15 * k, 0.06 * k), (0.185 * k, 0.15 * k), (0.0, 0.15 * k)], at, d, 11, c, rng)
    if epine:
        poutre(b, 'os', at + u * 0.12 * k, at + u * (0.14 + 0.46 * epine) * k - d * 0.10 * k, 0.055 * k, 0.17 * k, d, tints(rng, tint, 0.05), 0.02 * k, rng)
    for sg in (-1, 1):
        if ailes:
            poutre(b, 'os', at + w * sg * 0.13 * k, at + w * sg * (0.13 + 0.50 * ailes) * k - u * 0.14 * k, 0.15 * k, 0.05 * k, u, tints(rng, tint, 0.05), 0.016 * k, rng)
    return b


def ammonite(u, t, tons=((0.92, 0.92, 0.89), (0.36, 0.45, 0.51), (0.76, 0.56, 0.40)), pas=1.95):
    """Une ammonite, pour galets() : son enroulement, ses côtes."""
    if u > 0.90:
        return tons[1]
    q = (math.log(max(u, 0.02) / 0.90) / math.log(pas) + t / (2 * math.pi)) % 1
    if q < 0.13:
        return tons[1]
    return tons[2] if (t * 26 / (2 * math.pi) + 1.1 * (q - 0.5) ** 2) % 1 < 0.40 and q < 0.88 else tons[0]


def baleine(e):
    b, os_, bois, p, vb, rng = e.partie('murs'), e.partie('os'), e.partie('bois'), e.partie('plantes'), e.partie('verre'), e.rng
    BL, QU = np.array((0.93, 0.94, 0.92)), np.array((0.80, 0.83, 0.84))
    GAL = ((0.74, 0.79, 0.82), (0.64, 0.70, 0.74), (0.85, 0.84, 0.80), (0.78, 0.71, 0.64), (0.88, 0.90, 0.90), (0.56, 0.62, 0.66))
    f = rng.uniform(0, 6.28, 8)

    def pierre(i, dedans):
        def choisir(s, y, g):
            chaux = math.sin(1.25 * s + f[i] + 0.9 * math.sin(1.2 * y + f[i + 4])) + 0.6 * math.sin(2.1 * y + f[(i + 2) % 8]) - 0.62 * abs(y - 1.9) + (1.05 if dedans else 0.80) + g.normal(0, 0.18)
            blanche = chaux > 0.0
            c = np.asarray(tints(g, BL, 0.03, 0.006)) if blanche else np.asarray(tints(g, GAL[int(g.integers(len(GAL)))], 0.08, 0.012))
            return ('taille' if blanche else 'lisse'), c * humide(y, s + 3 * i, g, 0.6), (0.012 if blanche else 0.0)
        return choisir
    coin = lambda s, y, g: ('taille', np.asarray(tints(g, QU, 0.05)), 0.02)
    ROND = 0.70

    def avant(r):
        linteau(b, r, 'bois', (0.92, 0.95, 0.95), 0.075, 3.3, chanfrein=0.05, jeu=0.014)
        r.baie(b, 2, A, 1.6, 1.4, 3.0, ROND, 0.21, rng, 'taille', QU, QU * 1.12, 0.045, 13)
    r = elever(b, rng, 0.27, 0.20, pierre, coin, (ENTREE, *FENETRES), avant, ECOINCONS, long=(0.24, 0.50), profond=(0.22, 0.32), chanfrein=0.070, joint=0.012, jeu=0.026, sors=(0.0, 0.045), harpe=0.16, penche=4.0, rond=0.95, mortier=(0.96, 0.96, 0.93),
               coeur=dict(tint=(0.70, 0.74, 0.76), mortier=(0.70, 0.71, 0.69), pas=0.28, large=0.32), jambe=dict(longs=(0.32, 0.50), chanfrein=0.036, joint=0.012, jeu=0.012, sors=0.03))
    av, dr, ar, ga = r.dehors
    iav, idr, iar, iga = r.dedans
    bas = lambda q: abs(q[1] - 1.1) < 0.2 or abs(q[1] - 1.6) < 0.15
    r.pierres_perdues(b, pierre(0, False), 0.20, (0.14, 0.26), bas)
    r.mousse(p, 0.22, (0.76, 0.82, 0.52), sauf=bas)
    for i, q0, q1, lo, hi in FENETRES:
        r.appui(b, i, ou(r.dehors[i], i, q0), ou(r.dehors[i], i, q1), lo, rng, 'taille', QU)
    frise(b, 3, 'vagues', (-1.50, 3.30, Z0 + 0.0775), (1.50, 3.30, Z0 + 0.0775), Z, 0.36, (0.52, 0.78, 0.84))
    # --- l'échine de la baleine, portée par un vieux mât, de la porte au chevet ; sa queue pend derrière
    c = Ch.spline(np.array([(0.0, 5.62, 5.10), (0.0, 5.90, 4.2), (0.0, 6.14, 2.4), (0.0, 6.16, 0.2), (0.0, 6.02, -2.0), (0.0, 5.90, -4.2), (0.0, 5.84, -6.0), (0.06, 5.42, -7.0), (0.16, 4.45, -7.45), (0.20, 3.35, -7.40), (0.12, 2.65, -7.15)]), 160)
    s = lengths(c)
    en = lambda u: np.array([np.interp(u, s, c[:, j]) for j in range(3)])
    u, k = 0.10, 1.0
    while u < s[-1]:
        t = u / s[-1]
        k = 1.42 - 1.02 * t ** 1.8
        q = en(u)
        if not (0.4 < q[2] < 1.7 and q[1] > 5):                                              # là où elle s'est rompue
            vertebre(os_, q + rng.normal(0, 0.012, 3), en(u + 0.05) - en(u - 0.05), k, rng, OS, (0.75 + 0.35 * math.sin(math.pi * min(t * 1.5, 1))) * (t < 0.93), 1.0 * (t < 0.90))
        u += 0.385 * k
    mat = [(0.0, 5.32, 5.35), (0.0, 5.62, 2.0), (0.0, 5.66, -2.0), (0.0, 5.50, -6.35)]
    tube(bois, 'bois', Ch.spline(np.array(mat), 14), np.linspace(0.125, 0.095, 14), 11, tint=(0.88, 0.90, 0.88))
    for z in (4.7, 2.2, -1.0, -3.0, -5.0):                                                  # ses liens
        y = float(np.interp(-z, -c[::-1][:, 2][::-1][:110], c[:110, 1]))
        for j in range(3):
            a = np.linspace(0, 2 * np.pi, 17)
            cord(bois, np.stack([0.24 * np.cos(a), (y + 5.60) / 2 + (0.24 + (y - 5.60) / 2) * np.sin(a), np.full(17, z + 0.035 * (j - 1))], 1), 0.013, 5, 0.95)
    # --- ses côtes, posées sur le haut des murs
    for z, gauche, droite in ((4.70, (4.95, 2.0), (4.95, 1.4)), (3.45, (3.65, 2.0), (2.95, 3.4)), (2.25, (2.45, 2.0), (2.05, 3.4)), (0.10, 0.42, 0.30), (-0.75, (-0.45, 3.0), (-0.35, 4.6)), (-1.95, (-1.45, 3.0), (-2.25, 4.6)),
                             (-3.35, (-3.55, 3.8), 0.40), (-4.45, (-4.55, 3.8), (-4.45, 2.4)), (-5.45, (-5.40, 4.5), (-5.40, 2.4))):
        y = float(np.interp(-z, -c[:110, 2], c[:110, 1]))
        for sg, pied in ((-1, gauche), (1, droite)):
            rompue = not isinstance(pied, tuple)
            zp, yp = (z + 0.1, 1.9) if rompue else pied
            P = Ch.spline(np.array([(sg * 0.16, y - 0.06, z), (sg * 1.15, y + 0.12, z + (zp - z) * 0.15), (sg * 2.65, y - 0.40, z + (zp - z) * 0.5), (sg * 3.75, (y * 0.62 + yp * 0.38), z + (zp - z) * 0.85), (sg * 4.14, yp - 0.02, zp)]), 34)
            n = int(34 * pied) if rompue else 34
            q = np.linspace(0, 1, 34)[:n]
            os_courbe(os_, P[:n], np.interp(q, (0, 0.10, 0.45, 0.85, 1), (0.115, 0.095, 0.120, 0.095, 0.070)) * (1 if not rompue else np.linspace(1, 0.55, n)), rng, 0.62, 10, 0, Z, OS)
    # --- le crâne, au-dessus de la porte
    crane_de_baleine(os_, (0.0, 5.56, 5.22), rng, 0.86, -90, -26, fanons=False)
    for sg, y in ((-1, 4.42), (1, 4.25)):                                                   # deux perches le portent, debout sur le mur
        tube(bois, 'bois', [(sg * 1.85, y, 6.12), (sg * -0.42, 5.62 + 0.10 * sg, 5.42 + 0.07 * sg)], (0.085, 0.060), 9, tint=tints(rng, (0.88, 0.90, 0.88), 0.05))
    for j in range(4):
        a = np.linspace(0, 2 * np.pi, 15)
        cord(bois, np.stack([0.16 * np.cos(a), 5.30 + 0.05 * j + 0.10 * np.sin(a), 5.46 + 0.15 * np.sin(a)], 1), 0.013, 5, 0.95)
    # --- trois vertèbres tombées, le long des murs
    for at, a, k in (((3.25, 0.20, 2.55), 30, 1.25), ((-3.30, 0.20, 4.70), 100, 1.30), ((3.30, 0.19, -4.70), 70, 1.15)):
        vertebre(os_, at, turn(a) @ np.array((0.25, 1.0, 0.1)), k, rng, OS, 0.5, 0.7)
    # --- le navire votif, pendu dans la nef ; les lanternes ; un filet entre deux côtes
    n_ = nef(rng, 1.75, mats=3)
    N0, NY = np.array((-1.20, 2.85, -2.75)), -52
    bois.merge(n_, N0, NY)
    for q in (-0.55, 0.52):
        o = N0 + turn(NY) @ np.array((q, 0.52, 0.0))
        cord(bois, [o, (0.0, 5.62, -2.6 + q * 0.3)], 0.013, 5, 0.95)
    for x, y, z, h in ((-2.45, 5.30, 3.55, 1.45), (2.45, 5.42, 2.15, 1.60), (2.60, 5.40, -2.12, 1.55), (-2.40, 5.36, -3.45, 1.45)):
        cord(b, [(x, y, z), (x, y - h, z)], 0.011, 5, 0.95)
        b.merge(lanterne(3, 2.9, rng), (x, y - h + 0.02, z))
    U, V_ = np.meshgrid(np.linspace(0, 1, 17), np.linspace(0, 1, 15), indexing='ij')
    x = -(1.15 + 2.95 * V_ ** 0.85)
    y = 6.05 - 1.10 * V_ - 2.55 * V_ ** 3.2 - 0.32 * np.sin(np.pi * U) * np.sin(np.pi * V_)
    filet_jete(b, np.stack([x, y, 3.50 - 1.10 * U + 0.05 * V_], -1), (0.40, 0.62, 0.64), 0.95, (), rng)
    for q in (0.15, 0.42, 0.70, 0.92):
        boule(b, 'bois', (-(1.15 + 2.95 * q ** 0.85), 6.05 - 1.10 * q - 2.55 * q ** 3.2 - 0.02, 3.55), 0.075, tints(rng, (0.95, 0.70, 0.44), 0.1), 10, 6, 0.8, X)
    # --- la fenêtre : un château arrière d'épave, ses carreaux de verre de mer
    MER = ((0.42, 0.78, 0.74), (0.32, 0.66, 0.70), (0.60, 0.86, 0.80), (0.50, 0.80, 0.62), (0.78, 0.90, 0.84))
    g_ = rng.uniform(0, 6.28, 3)

    def couleur(x, y):
        q = math.sin(4.1 * x + g_[0] + 1.4 * math.sin(2.1 * y + g_[1])) + 0.7 * math.sin(3.7 * y + g_[2]) + 1.1 * (y - 1.7)
        return None if q < -0.35 else np.asarray(MER[int(rng.integers(len(MER)))]) * rng.uniform(0.85, 1.10)
    verriere(b, vb, ar, A, 1.6, 1.4, 3.0, ROND, -E / 2, rng, couleur, (1.4 / 6, 0.265), ((0.90, 0.92, 0.90), 0.040), False)
    for q in (-0.235, 0.235):
        poutre(bois, 'bois', ar.at(A + q, 1.62, -E / 2), ar.at(A + q, 4.42, -E / 2), 0.075, 0.075, ar.n, (0.93, 0.95, 0.94), 0.008, rng)
    for y in (2.35, 3.15, 3.90):
        poutre(bois, 'bois', ar.at(A - 0.70, y, -E / 2), ar.at(A + 0.70, y, -E / 2), 0.070, 0.070, ar.n, (0.93, 0.95, 0.94), 0.008, rng)
    b.lights.append([0.0, 3.4, -4.9, '66e0d8', 7.0, 2.0, 0.08])
    # --- l'autel : galets et bois flotté, le bénitier géant, coraux et cierges
    z = AUTEL[2]
    with sur(b, (0, 0, z)) as o:
        q = Ruine(1.86, 0.70, [(-0.93, -0.35, 0.93, 0.35, 0, 0.80)], 0.34, 0.20, rng, 0.2)
        for i in range(4):
            q.parer(o, q.dehors[i], lambda s, y, g: ('lisse', tints(g, GAL[int(g.integers(len(GAL)))], 0.07, 0.012), 0.0), long=(0.18, 0.34), chanfrein=0.050, joint=0.010, jeu=0.018, sors=(0.0, 0.03), rond=0.95, mortier=(0.90, 0.91, 0.88), coins=(0, 1), quoin=0.20)
    for i, q in enumerate((-0.27, 0.0, 0.27)):
        planche(bois, 'bois', (-1.0 + 0.03 * (i == 1), 0.95, z + q), (1.0 - 0.04 * (i == 2), 0.95, z + q), 0.262, 0.14, UP, tints(rng, (0.93, 0.95, 0.94), 0.05), 0.018, rng)
    benitier(b, (0.0, 0.955, z - 0.02), 0.80, rng)
    cierges(b, (0.0, 1.005, z + 0.0), rng, 6, 0.15, None, (0.08, 0.26), 0)
    corail(b, (-0.66, 0.95, z - 0.12), 0.42, rng, (0.72, 0.36, 0.31))
    corail(b, (0.72, 0.95, z - 0.10), 0.34, rng, (0.90, 0.88, 0.84))
    for x, q in ((-0.62, 0.24), (0.60, 0.22), (0.86, 0.10)):
        coquille(b, (x, 0.958, z + q), UP, 0.14, -Z, (0.94, 0.86, 0.78), True)
        bougie(b, (x, 0.985, z + q), rng.uniform(0.08, 0.14), 0.022, pied=False, lumiere=False)
        b.halos.append([x, 1.16, z + q, 'ffb860', 0.35])
    b.lights.append([0.0, 1.60, z + 0.65, 'ffb870', 7.5, 2.6, 0.25])
    # --- les bancs de bois flotté sur des vertèbres
    for k, at in enumerate(BANCS):
        with sur(bois, at) as o:
            for i, q in enumerate((-0.125, 0.125)):
                planche(o, 'bois', (-0.90 + 0.04 * i, 0.45, q), (0.90 - 0.03 * i, 0.45, q), 0.242, 0.075, UP, tints(rng, (0.93, 0.95, 0.94), 0.06), 0.012, rng)
            for sg in (-1, 1):
                vertebre(o, (sg * 0.60, 0.19, 0), UP, 1.18, rng, OS, 0, 0)
    # --- des coquilles prises dans le mortier de la façade ; bouées, aviron
    for m, s0, s1, y in ((av, 0.25, 3.10, 2.62), (av, 5.95, 8.75, 2.62)):
        for q in np.arange(s0, s1, 0.36):
            coquille(b, m.at(q, y + 0.02 * math.sin(5 * q), 0.055), m.n, 0.155, UP, tints(rng, ((0.95, 0.82, 0.72), (0.92, 0.72, 0.62), (0.96, 0.92, 0.86))[int(rng.integers(3))], 0.05))
    aviron(bois, (3.95, 0.02, Z0 + 0.38), (3.55, 2.60, Z0 + 0.10), rng, pale=(0.30, 0.50, 0.56))
    for x, y, k, ton in ((2.10, 1.75, 0.135, (0.72, 0.22, 0.18)), (2.52, 1.42, 0.125, (0.26, 0.44, 0.54)), (-3.55, 1.60, 0.135, (0.80, 0.62, 0.26))):
        cord(b, [(x, y + 0.44, Z0 + 0.04), (x, y + 0.12, Z0 + 0.14)], 0.010, 5, 0.95)
        bouee(b, (x, y + 0.10, Z0 + 0.16), k, k * 2.5, (ton, (0.94, 0.92, 0.86)), -UP + 0.10 * X)
    # --- le sol : dalles claires, sable, et une ammonite de galets
    DA = np.array((0.72, 0.76, 0.78))
    ou_, R_ = (0.0, 2.55), 2.25
    libre = lambda x, z: math.hypot(x - ou_[0], z - ou_[1]) > R_ + 0.12
    dallage(b, -I, I, -J, J, rng, 0.52, (0.42, 0.90), 'taille', DA, 0.040, 0.12, libre, 0.024, 0.030, 0.016, None, 0.09, (0.86, 0.80, 0.68))
    dallage(b, -PORTE, PORTE, J, Z0 + 0.45, rng, 0.56, (0.6, 1.0), 'taille', DA, 0.048, 0.0, None, 0.026, 0.026, 0.012, None, 0.09, (0.86, 0.80, 0.68))
    galets(b, ou_, R_, rng, ammonite, 0.118)
    eboulis(b, rng, ((-4.15, 1.1, 0.55, 12), (4.15, 3.7, 0.40, 7), (-5.0, 1.0, 0.8, 12), (5.0, 3.6, 0.6, 7), (5.0, -4.4, 0.6, 6), (1.8, -7.0, 0.7, 6)), (0.62, 0.66, 0.68), 'lisse', (0.09, 0.22))
    for at, k, ton in (((-1.95, 0.02, 7.0), 0.12, (0.74, 0.44, 0.34)), ((1.55, 0.055, 0.2), 0.11, (0.74, 0.44, 0.34)), ((4.85, 0.02, 2.2), 0.12, (0.74, 0.44, 0.34))):
        etoile(b, at, k, rng.uniform(0, 70), UP, ton)
    r.herbes(p, 0.26, ((6, 0.26, 0.46), (7, 0.14, 0.22), (7, 0.14, 0.22)), (0.92, 0.96, 0.84), lambda q: bas(q) or q[1] > 5.0)
    r.lierre(p, ar, 5.9, 8.6, lambda s: 3.0 - 0.8 * abs(s - 7.4), 70, cases=(0, 1), tint=(0.84, 0.90, 0.80), tiges=3)
    for x, z, case, n in ((-3.4, 5.2, 6, 7), (3.4, 5.3, 6, 6), (3.45, 0.7, 7, 6), (-3.45, 3.2, 7, 6), (3.3, -3.4, 6, 6), (-3.4, -3.6, 7, 5), (-4.95, 3.4, 6, 8), (-4.95, -1.0, 7, 7), (4.95, 5.0, 6, 8), (4.95, 0.8, 7, 7),
                          (4.95, -3.0, 6, 7), (-2.6, 6.95, 7, 8), (-4.1, 6.95, 6, 7), (2.4, 6.95, 7, 7), (0.6, -6.95, 6, 8), (3.4, -6.95, 6, 7), (-3.6, -6.95, 7, 7)):
        plantes(p, rng, [(x + rng.normal(0, 0.22), 0.0, z + rng.normal(0, 0.20)) for _ in range(n)], case, (0.34, 0.66) if case == 6 else (0.16, 0.26), (0.92, 0.96, 0.84), 3, 0.8)


CHOIX = {
    'numero': 114, 'element': 'La chapelle effondrée', 'boite': (W, 5.4, D),
    'choix': {
        1: {'titre': 'La flèche couchée', 'texte': "schiste gris, la flèche d'ardoise tombée en travers de la nef, portail aux dragons, roue de cierges, pierres gravées", 'fait': couchee},
        2: {'titre': 'La voûte debout', 'texte': "pierre blanche, une croisée d'ogives encore dressée, vitrail au soleil à moitié crevé, labyrinthe au sol, rosiers", 'fait': debout},
        3: {'titre': 'La nef de la baleine', 'texte': "galets et chaux, squelette de baleine pour charpente, navire votif, bénitier géant, verre de mer", 'fait': baleine},
    },
}


def rang(scene=2, haut=2.7, demi=8.0, detail=((0.0, 1.5, -4.6), 2.7, 0, 12, 28), entree=((0.0, 2.3, 6.5), 3.1, 14), cap=36, arriere=-142, nuit=1.0, plongee=24, gens=(('farmer', 1.7, 8.6, 200, 3, ''),), **k):
    vue = {'scene': scene, 'creux': [-A, A, -Z0, Z0 + 0.45], 'look': [0.0, haut, 0.0], 'lentille': 28, **k}
    gens = [list(q) for q in gens]
    return [(940, [{**vue, 'cap': cap, 'plongee': plongee, 'half': demi, 'large': 1.22, 'gens': gens}, {**vue, 'cap': arriere, 'plongee': plongee - 5, 'half': demi, 'large': 1.04}]),
            (640, [{**vue, 'look': list(entree[0]), 'half': entree[1], 'cap': entree[2], 'plongee': 5, 'large': 1.0}, {**vue, 'look': list(detail[0]), 'half': detail[1], 'cap': detail[2], 'plongee': detail[3], 'lentille': detail[4], 'large': 0.95},
                   {**vue, 'nuit': 1, 'cap': cap - 8, 'plongee': plongee - 2, 'half': demi - 0.3, 'large': 1.2, 'clarte': nuit, 'gens': gens}])]


CHOIX['choix'][1]['vues'] = {'rangs': rang(detail=((0.1, 1.55, -4.6), 2.5, -14, 7, 52))}                          # de près : la flèche passe au-dessus de l'appareil
CHOIX['choix'][3]['vues'] = {'rangs': rang(scene=3)}
VUES = {'groupe_haut': 0, 'jeu': {'decor': 'maison:ruin_chapel', 'cap': 34, 'plongee': 24}, 'groupe': [('r0_0', 1.0)], 'rangs': rang()}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
