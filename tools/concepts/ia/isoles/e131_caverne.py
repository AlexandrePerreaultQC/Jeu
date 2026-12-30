"""131. Les cavernes (cave_catalog.gd) : une entrée dans la falaise, des galeries de 8 m sur 5,2 m, des salles de 24 m sur 17 m et 7,6 m de haut, un coffre caché
dans un coin. Le jeu trace chaque grotte ; on choisit ici de quoi elle est faite : sa roche, son entrée, ses cadres, ses lumières, les deux gros abris de la salle
(2,6 x 3 x 2,6 m) et le coin du coffre. Rien ne pend plus bas que 2,1 m là où l'on marche. python e131_caverne.py <dossier> [choix] [brouillon]"""
import sys

from grottes import *  # noqa: F401,F403
from grottes import Ch  # noqa: F401
from cristaux import *  # noqa: F401,F403
from cristaux import CYAN, OS_, VIOLET
from temple import *  # noqa: F401,F403
from temple import BLANCHE, SOMBRE_
from mine import *  # noqa: F401,F403
from mine import MADRIERS, PEPITE, RONDINS, STERILE  # noqa: F401
from atelier import chaine
from batir import silhouette  # noqa: F401
from e99_camp import terre_battue
from ruine import dallage, eboulis, monceau

FLAMME = 'ffc38c'                                                                             # la couleur des lampes à huile
ROCHE = ('galerie', 'voute', 'mur_g', 'mur_d')                                                # les parties de la paroi : on les ôte pour montrer la maquette


def fanal(b, at, taille, rng, portee=9.0, force=2.4, ton=FLAMME, fam=1):
    """Une lanterne pendue en « at » (son anneau), qui éclaire assez pour une grotte."""
    o = lanterne(fam, taille, rng)
    o.lights[-1][3:6] = [ton, portee, force]
    if fam < 3:                                                                                     # dans le noir, une flamme plus orange
        o.mats['lueur'] = [(v, f, uv, c * (1.0, 0.68, 0.62), n) for v, f, uv, c, n in o.mats['lueur']]
    return b.merge(o, at)


# --- 1. La vieille mine ------------------------------------------------------------------------------------------------------------------

def portail_de_mine(b, rng, demi=3.72, haut=4.62, z=0.70):
    """L'entrée : deux gros poteaux sculptés, un chapeau à runes, un pignon de planches au corbeau, un auvent, deux corbeaux qui guettent."""
    bois, gris = MADRIERS * 0.92, MADRIERS * 1.20
    g = 0.54
    for sx in (-1, 1):
        a, h = np.array((sx * (demi + 0.10), -0.2, z)), np.array((sx * demi, haut, z))
        poutre(b, 'chene', a, h, g, g, X, tints(rng, bois, 0.05), 0.066, rng)
        for f, nom, large in ((Z, 'tresse', 0.36), (-X * sx, 'spirales', 0.30)):
            k = lambda t: a + (h - a) * t + f * (g / 2 + 0.001)
            frise(b, 1, nom, k(0.20), k(0.84), f, large, GRAVE[1], retrait=0.004)
        for t in (0.17, 0.52, 0.875):
            c = a + (h - a) * t
            q = np.array(((-1, 1), (1, 1), (1, -1), (-1, -1), (-1, 1))) * (g / 2 + 0.008)
            bande(b, 'forge', [c + X * i + Z * j for i, j in q], [unit(X * i + Z * j) for i, j in q], 0.12, 0.016, FER)
            rivets(b, [c + Z * (g / 2 + 0.026) + X * i for i in (-0.18, 0, 0.18)], Z, 0.026, tint=FER_CLAIR)
        block(b, 'roc', (a[0], 0.10, z), (1.02, 0.56, 1.02), tints(rng, STERILE * 1.1, 0.06), turn(rng.uniform(-6, 6)), 0.10, 0.04, rng, 0.45)
        p = Ch.spline(np.array([(sx * (demi - 0.20), haut - 1.35, z), (sx * (demi - 0.62), haut - 0.52, z), (sx * (demi - 1.55), haut + 0.03, z)]), 9)
        prisme(b, 'chene', p, pan(0.30, 0.34, 0.05), np.broadcast_to(Z, p.shape), tints(rng, bois, 0.05), None, rng)
        # derrière le poteau, des planches jusqu'à la roche
        for i, y in enumerate(np.linspace(0.35, haut + 0.1, 12)):
            planche(b, 'chene', (sx * (demi - 0.05), y, z - 0.10), (sx * (demi + rng.uniform(1.0, 1.7)), y + rng.normal(0, 0.05), z - 0.40), 0.385, 0.06, Z, tints(rng, gris, 0.12), 0.012, rng, n=2)
        # la lanterne, au bout du chapeau
        q = np.array((sx * (demi + 0.78), haut - 0.02, z + 0.36))
        chaine(b, q + UP * 0.10, q - UP * 0.42, 0.0, 0.085, 0.012)
        fanal(b, q - UP * 0.42, 3.1, rng, 8.0, 2.0)
    y = haut + 0.30
    L = demi + 1.12
    poutre(b, 'chene', (-L, y, z), (L, y, z), 0.60, 0.60, UP, tints(rng, bois, 0.04), 0.075, rng, bouts=1, courbe=0.10, n=9)
    x = np.linspace(-L + 0.25, L - 0.25, 15)
    yy = y + 0.10 * (1 - (x / L) ** 2)
    frise_sur(b, 1, 'runes', np.stack([np.stack([x, yy + s * 0.19, np.full(15, z + 0.304)], 1) for s in (1, -1)], 1), GRAVE[1], normale=Z)
    # le pignon
    y0, pente = y + 0.34, 0.66
    r = L - 0.35
    yr = y0 + pente * r
    n = 19
    for i in range(n):
        x = (i - (n - 1) / 2) * 2 * r / n
        h = pente * (r - abs(x)) - 0.03
        if h > 0.12:
            planche(b, 'chene', (x, y0 - 0.1, z + 0.02), (x, y0 + h, z + 0.02), 2 * r / n - 0.008, 0.06, Z, tints(rng, gris * 0.92, 0.12), 0.012, rng)
    for sx in (-1, 1):
        d = unit((-sx, pente, 0))
        a, h = np.array((sx * (r + 0.55), y0 - 0.55 * pente - 0.02, z + 0.12)), np.array((-sx * 0.62, yr + 0.62 * pente - 0.02, z + 0.12))
        poutre(b, 'chene', a, h, 0.36, 0.17, Z, tints(rng, bois, 0.05), 0.030, rng, bouts=1)
        k = lambda t: a + (h - a) * t + Z * 0.087
        frise(b, 1, 'tresse', k(0.10) if sx < 0 else k(0.86), k(0.86) if sx < 0 else k(0.10), Z, 0.25, GRAVE[1], retrait=0.003)
        up = unit((sx * pente, 1, 0))                                                              # l'auvent : trois rangs de planches qui se recouvrent
        for i in range(8):
            q = np.array((sx * (r + 0.62), y0 - 0.62 * pente, 0)) + d * (0.22 + i * 0.62) + up * (0.24 + 0.012 * (i % 2))
            if sx * q[0] > -0.05:
                planche(b, 'chene', q + Z * (z + rng.uniform(0.98, 1.12)), q + Z * (z - 1.2), 0.70, 0.045, up + d * -0.10, tints(rng, gris * 0.86, 0.12), 0.010, rng, n=3)
    signe(b, 1, 'corbeau', (0, y0 + 0.98, z + 0.055), Z, 1.42, tint=(0.80, 0.83, 0.88))
    anneau(b, 'forge', (0, y0 + 0.98, z + 0.06), Z, 0.86, 0.045, FER, 36, 8)
    f = np.array((0, yr + 0.30, z + 0.20))                                                          # le guetteur, sur le faîte
    block(b, 'chene', f, (0.34, 0.16, 0.42), tints(rng, bois, 0.05), None, 0.02, 0.01, rng)
    sculpture(b, 'corbeau', 'ardoise', f + UP * 0.07, unit((0.42, 0, 1.0)), UP, 1.30, (0.50, 0.51, 0.56), 5000, creux=0.35)
    return b


def salle_de_mine(e, g, rng):
    m, w, o_ = e.partie('machines'), e.partie('boisages'), e.partie('objets')
    # la voie, ses deux bras
    rails(w, ((0, 1.2), (0, -5), (0, -11), (-0.7, -15.0), (-3.2, -18.6), (-6.6, -20.0), (-9.4, -20.3)), rng)
    rails(w, ((0.0, -11.0), (0.5, -14.6), (2.0, -18.4), (2.9, -22.4), (3.0, -26.4)), rng)
    m.merge(wagonnet(rng, 0.26), (-6.35, 0, -19.92), yaw=82)
    m.merge(wagonnet(rng, 0.10), (2.78, 0, -21.6), yaw=-8)
    m.merge(tremie(rng), (-6.9, 0, -22.5), yaw=6)
    roue, bout = roue_de_levage(rng)
    m.merge(roue, (6.9, 0, -22.6), yaw=222)
    q = np.array((6.9, 0, -22.6)) + bout @ turn(222).T
    haut_ = np.array((q[0] - 0.5, 5.75, q[2] + 0.6))
    poulie(m, haut_, rng, 0.30, float(g.plafond(haut_[0], haut_[2])) - haut_[1] - 0.2, turn(222) @ X)
    cord(m, [q, haut_ + UP * 0.05 - Z * 0.24 + X * 0.16], 0.024, 5, 0.86)
    s = haut_ + Z * 0.26 - X * 0.18
    cord(m, [s, s - UP * 1.55], 0.024, 5, 0.86)
    with sur(m, s - UP * 2.45) as o:                                                                # le cuffat, plein, au-dessus des têtes
        tournage(o, 'chene', [(0.0, 0.0), (0.33, 0.0), (0.42, 0.34), (0.41, 0.66), (0.37, 0.66), (0.35, 0.60)], (0, 0, 0), UP, 16, MADRIERS * 1.2)
        for yy, rr in ((0.10, 0.362), (0.36, 0.424), (0.62, 0.415)):
            tournage(o, 'forge', [(rr, -0.03), (rr + 0.012, -0.028), (rr + 0.012, 0.028), (rr, 0.03)], (0, yy, 0), UP, 16, FER)
        minerai(o, (0, 0.58, 0), 0.36, 0.36, 0.20, rng, 16, 0.4, taille=(0.10, 0.16))
        for a in (0, 120, 240):
            v = np.array((math.sin(math.radians(a)) * 0.40, 0.64, math.cos(math.radians(a)) * 0.40))
            chaine(o, v, (0, 0.92, 0), 0.0, 0.060, 0.009)
    # la fonderie, au fond
    m.merge(haut_fourneau(rng), (-0.7, 0, -29.3))
    m.merge(soufflet(rng), (3.05, 0, -29.4), yaw=180)
    m.merge(grue_a_creuset(rng), (-4.05, 0, -26.6))
    monceau(o_, -6.4, -4.4, -29.9, -28.1, 0.95, rng, (0.27, 0.26, 0.28), 'roc', (0.16, 0.15, 0.16), 90, (0.12, 0.26))
    pelle(o_, (-4.7, 0.95, -27.6), (-0.42, -0.75, -0.52), (0, 0, 1), rng, 1.05)
    lingots(o_, (-1.05, 0.0, -25.6), rng, (4, 3, 2), 'acier', (0.62, 0.60, 0.62), cap=25)
    # le bois qui tient la roche
    for (x, z, cap, long) in ((-8.6, -29.5, 28, 3.2), (6.9, -30.05, -12, 3.4), (-11.0, -19.0, 98, 3.4), (11.0, -20.4, -92, 3.4)):
        with sur(w, (x, 0, z), turn(cap)) as o:
            boisage(o, rng, long)
    w.merge(echafaudage(rng), (9.3, 0, -27.2), yaw=-38)
    k = turn(-38)
    with sur(o_, np.array((9.3, 2.47, -27.2)), k) as o:                                               # sur l'échafaud : un tonneau, des outils
        o.merge(tonneau(0.24, 0.62, 14, 'chene', FUME, 'fer', rng), (1.45, 0, -0.95))
        pioche(o, (0.62, 0.02, -0.30), (0.15, 0.95, -0.28), X, rng)
    # les tas, les outils, les vivres
    monceau(o_, -11.3, -8.3, -24.9, -22.7, 1.05, rng, STERILE, 'roc', (0.40, 0.36, 0.34), 90, (0.18, 0.42))
    monceau(o_, 9.2, 11.4, -25.2, -23.0, 0.80, rng, STERILE, 'roc', (0.40, 0.36, 0.34), 70, (0.16, 0.36))
    for x, z, s_, p_ in ((-5.62, -21.1, (0.30, 0.93, -0.22), Z), (-5.40, -21.5, (0.34, 0.92, 0.10), X), (4.75, -29.0, (-0.10, 0.97, -0.25), X)):
        pioche(o_, (x, 0.0, z), s_, p_, rng)
    o_.merge(tonneau(0.30, 0.86, 18, 'chene', FUME, 'fer', rng), (5.1, 0, -28.9))
    o_.merge(tonneau(0.30, 0.86, 18, 'chene', FUME, 'fer', rng), (5.75, 0, -28.75))
    # le coin du coffre, derrière la trémie
    coffre(o_, (-11.4, 0.0, -27.5), 1, rng, 62)
    lingots(o_, (-10.6, 0, -28.3), rng, (4, 3, 2, 1), cap=40)
    lingots(o_, (-11.2, 0, -26.35), rng, (3, 2), cap=95)
    for _ in range(26):
        a, q = rng.uniform(0, 6.28), rng.uniform(0.6, 1.5)
        k = rng.uniform(0.05, 0.14)
        boulder(o_, (-11.0 + math.sin(a) * q, k * 0.3, -27.3 + math.cos(a) * q), (k * 1.2, k, k), int(rng.integers(9999)), 1, PEPITE[0], tints(rng, PEPITE[1], 0.10), None, 9, 0.22, 0.15)
    fanal(o_, (-9.75, 1.30, -28.72), 2.3, rng, 7.0, 2.7, 'ffe0b8')                                             # sur sa caisse, tout près
    caisse_ = np.array((-9.75, 0.0, -28.72))
    block(o_, 'chene', caisse_ + UP * 0.10, (0.52, 0.20, 0.46), MADRIERS * 1.2, turn(24), 0.012, 0.008, rng)
    pioche(o_, (-10.75, 0.35, -25.0), (0.10, 0.96, -0.22), X, rng, 1.15)                              # et une autre, au manche d'un pic planté dans le tas
    fanal(o_, (-10.62, 1.36, -25.28), 2.1, rng, 7.0, 2.6, 'ffe0b8')
    # les veines d'or
    v = e.partie('veines')
    for suite, large in ((((200, 6.0), (212, 4.5), (222, 5.0), (236, 3.8), (246, 4.5)), 0.30), (((172, 6.5), (160, 5.2), (148, 5.8), (138, 4.4), (128, 5.0)), 0.30), (((262, 2.6), (252, 1.8), (244, 2.5), (236, 1.7)), 0.22),
                         (((112, 4.6), (104, 3.6), (92, 4.4)), 0.24)):
        veine(g, v, rng, (0.0, -22.4), suite, large)
    # les lumières
    haut_l = float(g.plafond(0.6, -20.4))
    lustre(m, (0.6, 4.35, -20.4), haut_l - 4.35, rng)
    for x, y, z in ((-8.6, 3.26, -29.32), (6.9, 3.26, -29.86), (-10.8, 3.26, -19.0), (10.8, 3.26, -20.4)):
        fanal(o_, (x, y, z + (0.12 if abs(x) < 10 else 0)), 2.5, rng, 10.0, 2.6)


def mine_(e):
    rng = e.rng
    e.separees, e.pose = True, False
    g = Grotte(131, DUR, creux=((-11.3, 1.2, -27.4, 2.6, 2.6, 2.3), (-0.7, 2.8, -30.4, 3.0, 4.6, 1.6)), falaise=(0.10, 0.10, 12.8, 0.012, 6.8))
    ocre = np.array((0.76, 0.68, 0.61))

    def veines_(p, n, c):
        rouille = pas_a_pas(nuage(p, 3.4, 2.2, 3.4, 77, 3), 0.18, 0.62)[:, None]
        return c * (1 + (np.array((1.04, 0.91, 0.80)) - 1) * rouille)
    peint = teinte_de_roche(g, ocre, plus=veines_)
    tailler(g, e, 'roc', peint, ('roc', teinte_de_roche(g, ocre * 1.02, 'dehors', plus=veines_)), echelle=1.7)
    maquette(g, e.partie('maquette'), 'roc', peint, ('crepi', (0.66, 0.62, 0.59)))
    plancher_de_roche(g, e.partie('sol'), 'terre', (0.80, 0.74, 0.69), rng, z=(-33.0, 0.4))
    # la galerie
    c = e.partie('cadres')
    zs = (-3.6, -6.8, -10.0, -13.2)
    for i, z in enumerate(zs):
        with sur(c, (0, 0, z)) as o:
            cadre(o, rng, frise_=('entailles', 'tresse')[i % 2])
        garnir(c, rng, z if i else z + 1.8, z - 3.2 if i < 3 else z - 1.0)
        fanal(c, (2.35 * (1 if i % 2 else -1), 3.46, z + 0.05), 2.2, rng, 7.5, 2.0)
    # dehors
    p = e.partie('entree')
    terre_battue(p, 0, 1.6, 5.6, 7.2, rng, (0.80, 0.74, 0.69), 0.05)
    portail_de_mine(p, rng)
    rails(p, ((0, 0.2), (0, 2.2), (-0.6, 4.4), (-2.8, 6.4), (-5.6, 7.0)), rng)
    p.merge(wagonnet(rng, 0.30), (-3.9, 0, 6.80), yaw=74)
    monceau(p, -9.4, -5.6, 1.4, 4.6, 1.35, rng, STERILE * 1.08, 'roc', (0.52, 0.47, 0.43), 130, (0.20, 0.52))
    for i, (x, y) in enumerate(((5.5, 0.17), (5.86, 0.17), (6.22, 0.17), (5.68, 0.47), (6.04, 0.47))):
        grume(p, (x + 0.1, y, 1.2 + rng.uniform(-0.1, 0.1)), (x, y, 4.4 + rng.uniform(-0.15, 0.15)), 0.165, rng, tint=(0.70, 0.64, 0.60))
    p.merge(tonneau(0.32, 0.92, 18, 'chene', FUME, 'fer', rng), (4.95, 0, 1.75))
    pioche(p, (4.60, 0.0, 1.62), (-0.10, 0.96, -0.26), X, rng)
    pelle(p, (4.72, 1.06, 1.25), (0.05, -0.98, 0.20), Z, rng, 0.95)
    salle_de_mine(e, g, rng)
    caillasse(e.partie('sol'), g, rng, STERILE, 150)


# --- 2. Le temple enfoui -----------------------------------------------------------------------------------------------------------------

def colonnade(b, rng, salle, tint, casses=None, haut=4.42):
    """Les colonnes adossées tout autour de la salle, et la frise de pierre qu'elles portent. casses : {numéro : ce qu'il en reste, en mètres} du côté droit.
    Rend le pied de chaque colonne debout (x, z), et ce qui le relie au suivant."""
    casses = casses or {}
    p, q, _ = contour((salle[0], salle[1], salle[2] + 0.28, salle[3] + 0.28, salle[4]))
    devant = int(np.argmin(np.abs(p[:, 0] - 5.05) + 9 * (p[:, 1] < salle[1])))
    fond_ = int(np.argmin(np.abs(p[:, 0] - 3.15) + 9 * (p[:, 1] > salle[1])))
    ordre = np.arange(devant, fond_ - 720, -1) % 720
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p[ordre], axis=0), axis=1))])
    pieds = {}
    for cote in (1, -1):
        rang = [np.array([np.interp(s, L, p[ordre, i]) for i in (0, 1)]) * (cote, 1) for s in np.linspace(0, L[-1], 9)]
        reste = [casses.get(k, haut) if cote > 0 else haut for k in range(9)]
        for k, (x, z) in enumerate(rang):
            if reste[k] < haut:
                block(b, 'taille', (x, 0.19, z), (0.98, 0.38, 0.98), tints(rng, tint, 0.05), None, 0.03, 0.008, rng, 0.3)
                fut_brise(b, (x, 0.36, z), 0.34, reste[k], rng, tint=tint, casse=0.45, cannelures=16)
            else:
                colonne(b, (x, 0, z), haut, 0.34, rng, 'taille', tint, 14, 0.38, 'feuilles', bague=(0.985,))
        for k in range(8):
            if min(reste[k], reste[k + 1]) < haut:
                continue
            a, z = (np.array((r[0], 0.0, r[1])) for r in (rang[k], rang[k + 1]))
            d = unit(z - a)
            n = np.cross(UP, d)
            n = n if np.dot(n, np.array((salle[0], 0, salle[1])) - a) > 0 else -n
            axes = np.stack([np.cross(UP, n), UP, n], 1)
            for y, h, e, k_ in ((haut + 0.24, 0.48, 0.60, 1.0), (haut + 0.56, 0.16, 0.86, 1.06)):
                block(b, 'taille', (a + z) / 2 + UP * y, (np.linalg.norm(z - a) - 0.012, h, e), tints(rng, np.asarray(tint) * k_, 0.05, 0.01), axes, 0.026, 0.005, rng, 0.3)
            u, v = (a, z) if np.dot(np.cross(UP, n), d) > 0 else (z, a)
            frise(b, 2, ('arcs', 'losanges')[k % 2], u + UP * (haut + 0.24) + n * 0.30, v + UP * (haut + 0.24) + n * 0.30, n, 0.34, OR, retrait=0.006)
        pieds[cote] = (rang, [r >= haut for r in reste])
    return pieds


def nervures(b, rng, salle, pieds, tint, bas=5.02, haut=8.0, anneau_=(3.0, 2.2), k=10):
    """De chaque colonne debout, une nervure de pierre monte sous la voûte jusqu'à un anneau."""
    c = np.array((salle[0], 0.0, salle[1]))
    for cote, (rang, debout) in pieds.items():
        for i, ((x, z), ok) in enumerate(zip(rang, debout)):
            if not ok:
                continue
            a = np.array((x, 0, z))
            d = unit(a - c)
            fin = c + np.array((d[0] * anneau_[0], 0, d[2] * anneau_[1]))
            t = np.linspace(0, 1, k + 1)
            P = a + (fin - a) * t[:, None] + UP * (bas + (haut - bas) * np.sin(np.pi / 2 * t ** 0.8))[:, None]
            for j in range(k):
                e = unit(P[j + 1] - P[j])
                w = unit(np.cross(e, UP))
                o = np.cross(w, e)
                block(b, 'taille', (P[j] + P[j + 1]) / 2 + o * 0.10, (0.40, np.linalg.norm(P[j + 1] - P[j]) - 0.012, 0.44), tints(rng, tint, 0.07, 0.01), np.stack([w, e, np.cross(w, e)], 1), 0.030, 0.008, rng, 0.3)
    n = 22
    for j in range(n):
        a = 2 * math.pi * (j + 0.5) / n
        d = np.array((math.sin(a), 0, math.cos(a)))
        at = c + np.array((d[0] * anneau_[0], haut + 0.05, d[2] * anneau_[1]))
        e = unit(np.array((d[2] * anneau_[0], 0, -d[0] * anneau_[1])))
        block(b, 'taille', at, (0.86, 0.52, 0.46), tints(rng, np.asarray(tint) * 1.04, 0.05), np.stack([e, UP, np.cross(e, UP)], 1), 0.030, 0.006, rng, 0.3)
    return b


def temple_(e):
    rng = e.rng
    e.separees, e.pose = True, False
    salle = (0.0, -22.4, 13.2, 9.7, 8.4)
    g = Grotte(262, BANCS, salle=(salle,), creux=((-12.4, 1.4, -28.6, 2.8, 2.6, 2.4), (11.0, 3.6, -28.4, 3.4, 3.6, 3.0), (8.9, 9.6, -26.4, 1.25, 4.4, 1.15), (0.0, 2.4, -31.6, 2.9, 3.0, 1.4)),
               tailles=((0, -7.6, -0.5, -1.6, 7.6, 9.6, 6.0), (2, -8.3, -0.5, -3.8, 8.3, 9.5, -1.6), (1, -4.0, -0.5, -4.4, 4.0, 5.2, -1.5)), falaise=(0.5, 0.10, 13.6, 0.012, 8.2))
    pierre_, roche = BLANCHE * (0.98, 0.98, 1.0), np.array((0.72, 0.73, 0.72))
    peint = teinte_de_roche(g, roche, bancs=(0.72, 0.12, (1.06, 0.99, 0.92)), plus=lambda p, n, c: c * (1 + (np.array((0.78, 0.96, 0.80)) - 1) * (pas_a_pas(nuage(p, 3.0, 2.0, 3.0, 55, 3), 0.05, 0.5) * pas_a_pas(-p[:, 1], -4.5, -0.5))[:, None]))
    tailler(g, e, 'falaise', peint, ('falaise', teinte_de_roche(g, roche * (1.08, 1.05, 1.0), 'dehors', bancs=(0.72, 0.12, (1.06, 0.99, 0.92)))), echelle=0.62, x=(-16.9, 16.9))
    maquette(g, e.partie('maquette'), 'falaise', peint, ('crepi', (0.70, 0.70, 0.68)))
    # dehors
    f = e.partie('entree')
    facade(f, rng)
    dallage(f, -7.4, 7.4, -1.6, 3.9, rng, 0.92, (0.85, 1.6), 'taille', SOMBRE_ * 1.12, 0.04, 0.10, garde=lambda x, z: z < 2.4 + 1.3 * math.cos(x * 0.33) - 0.5 * math.sin(x * 2.1), terre=(0.62, 0.58, 0.52))
    for x in (-5.98, 5.98):
        f.merge(brasero_de_bronze(rng, 1.25), (x, 0.03, 0.85))
    monceau(f, 6.6, 9.8, -0.9, 0.7, 0.85, rng, BLANCHE * 0.95, 'taille', (0.44, 0.42, 0.38), 46, (0.22, 0.52))
    eboulis(f, rng, [(8.6, 1.9, 2.0, 16), (5.2, 2.7, 0.9, 5), (-7.6, 0.9, 1.0, 6)], BLANCHE * 0.92, 'taille', (0.10, 0.30))
    for a, z, l, n in (((-7.5, 9.55, -1.45), (-4.6, 9.55, -1.45), (0.9, 2.6), 11), ((-1.6, 9.6, -1.4), (1.2, 9.6, -1.4), (0.3, 0.9), 6), ((3.6, 9.55, -1.45), (7.6, 9.55, -1.45), (1.0, 3.6), 17), ((5.0, 7.2, -0.35), (6.2, 7.1, -0.5), (0.8, 2.2), 7), ((-7.4, 7.2, -0.2), (-6.4, 7.2, -0.2), (0.5, 1.6), 5)):
        rideau_de_lierre(f, a, z, l, rng, n)
    touffes(f, rng, [(x, z, 3) for x, z in ((-7.2, 1.2), (-6.4, 3.0), (6.2, 3.2), (7.6, 1.4), (9.4, 1.0), (10.4, 0.6), (-8.2, 0.2), (8.4, 3.4), (3.4, 3.7), (-3.0, 3.8))], (0, 6, 5), (0.30, 0.62))
    # la galerie
    c = e.partie('arcs')
    for i, z in enumerate((-2.1, -5.0, -8.0, -11.0)):
        with sur(c, (0, 0, z)) as o:
            doubleau(o, rng, tint=pierre_, cle=('soleil', 'tour', 'cles', 'balance')[i], large=0.80 if i == 0 else 0.62, manque=() if i != 2 else (17, 18))
    for i, z in enumerate((-3.5, -6.5, -9.5)):
        y = float(g.plafond(0.0, z))
        chaine(c, (0, y, z), (0, 4.15, z), 0.0, 0.070, 0.009)
        fanal(c, (0, 4.15, z), 2.5, rng, 9.0, 2.6, fam=2)
    s = e.partie('sol')
    plancher_de_roche(g, s, 'terre', (0.60, 0.58, 0.53), rng, z=(-34.0, 0.6), bosses=0.02)
    dallage(s, -3.75, 3.75, -14.2, -1.6, rng, 0.90, (0.80, 1.45), 'taille', SOMBRE_, 0.040, 0.05, choix=lambda x, z, r: tints(r, BLANCHE * 0.80 if abs(x) < 1.1 else SOMBRE_, 0.08, 0.012), terre=None)
    dans = lambda x, z: (abs(x / 11.9) ** 4 + abs((z + 22.4) / 8.4) ** 4) < 1 and math.hypot(x - 1.0, z + 22.6) > 2.62 and z < -14.2 and math.hypot(x - 10.6, z + 27.9) > 2.6 + 0.7 * math.sin(x * 3 + z)
    dallage(s, -12.0, 12.0, -30.9, -14.2, rng, 0.98, (0.85, 1.6), 'taille', SOMBRE_, 0.040, 0.05, garde=dans, choix=lambda x, z, r: tints(r, BLANCHE * 0.80 if abs(x) < 1.7 or abs(abs(x) - 9.4) < 0.6 else SOMBRE_, 0.08, 0.012), terre=None)
    rosace_au_sol(s, (1.0, -22.6), 2.45, rng)
    # la salle
    col = e.partie('colonnes')
    casses = {5: 2.3, 6: 1.1}
    pieds = colonnade(col, rng, SALLE, pierre_, casses)
    nervures(col, rng, SALLE, pieds, pierre_)
    m = e.partie('machines')
    m.merge(sphere_armillaire(rng, pierre_), (-4.9, 0, -23.2), yaw=14)
    m.merge(souche(rng, tint=pierre_), (6.3, 0, -19.6), yaw=8)
    m.merge(porte_ronde(rng, tint=pierre_), (0.0, 2.28, -31.05))
    for x, z in ((-2.75, -29.9), (2.75, -29.9), (10.9, -17.0), (-10.9, -17.0)):
        m.merge(brasero_de_bronze(rng, 1.2), (x, 0.04, z), yaw=20 * x)
    o_ = e.partie('objets')
    # le coin éboulé, sous le puits de jour
    monceau(o_, 8.9, 12.6, -30.2, -26.6, 1.5, rng, BLANCHE * 0.95, 'taille', (0.42, 0.42, 0.36), 90, (0.24, 0.62))
    for at, axe, h in (((8.6, 0.35, -25.6), (0.7, 0.02, 0.7), 1.3), ((9.9, 0.75, -26.4), (0.9, 0.30, -0.3), 1.2)):
        fut_brise(o_, at, 0.33, h, rng, tint=pierre_, casse=0.25, axe=axe, bas=0.25, cannelures=16)
    plantes(o_, rng, [(9.8 + rng.normal(0, 1.3), 0.25 + rng.uniform(0, 0.6), -27.2 + rng.normal(0, 1.1)) for _ in range(34)], (0, 0, 6), (0.45, 0.95), (0.80, 1.0, 0.74), 3, 0.9)
    h = float(g.plafond(8.9, -25.1))
    rideau_de_lierre(o_, (7.9, h, -25.4), (9.9, h, -25.4), (1.0, 3.4), rng, 14, dehors=unit((-0.5, 0, 1.0)))
    e.arret['rayons'] = [[8.9, 9.8, -26.4, 0.15, 0.95, 2.0, 'cfe8ff', 0.32]]
    o_.lights.append([8.9, 5.2, -26.0, 'cfe4ff', 10.0, 3.0, 2.0])
    # deux gardes de pierre, de chaque côté de la porte
    for x in (-5.35, 5.35):
        block(o_, 'taille', (x, 0.32, -30.75), (1.10, 0.64, 1.10), tints(rng, pierre_, 0.04), None, 0.04, 0.006, rng, 0.3)
        sculpture(o_, 'garde', 'taille', (x, 0.62, -30.75), Z, UP, tint=pierre_ * 1.02, triangles=6000, taille=22.0, creux=0.62)
    # le coin du coffre
    coffre(o_, (-12.2, 0.0, -28.8), 2, rng, 52)
    for x, z, k, ton in ((-13.0, -27.5, 1.05, (0.40, 0.55, 0.62)), (-12.7, -26.8, 0.72, (0.70, 0.36, 0.28)), (-11.0, -30.0, 0.95, (0.88, 0.84, 0.74)), (-10.4, -30.25, 0.62, (0.40, 0.55, 0.62))):
        urne(o_, (x, 0.0, z), k, rng, ton, nom=('rosettes', 'losanges', 'pampre')[int(k * 10) % 3])
    pieces_d_or(o_, (-11.35, 0.045, -27.9), 0.95, 170, rng)
    pieces_d_or(o_, (-12.75, 0.0, -29.75), 0.55, 90, rng, 0.24)
    fanal(o_, (-13.0, 1.25, -28.3), 1.9, rng, 6.0, 2.4, fam=2)
    fanal(o_, (-10.4, 2.6, -29.2), 2.5, rng, 8.0, 2.8, fam=2)
    chaine(o_, (-10.4, 2.6, -29.2), (-10.4, 4.5, -29.2), 0.0, 0.070, 0.009)


# --- 3. La caverne aux cristaux ------------------------------------------------------------------------------------------------------------

def cristaux_(e):
    rng = e.rng
    e.separees, e.pose = True, False
    g = Grotte(319, USEE, creux=((12.0, 1.4, -28.0, 2.7, 2.5, 2.4), (-3.0, 5.6, -31.0, 1.5, 1.7, 1.6)),
               piliers=((10.4, -0.5, -17.0, 9.7, 8.6, -17.6, 1.05, 0.95), (-9.9, -0.5, -28.4, -9.0, 8.6, -27.8, 0.85, 1.15), (6.9, 5.2, -29.6, 6.4, 9.0, -29.4, 0.20, 1.10)), falaise=(0.3, 0.10, 14.0, 0.012, 7.4))
    roche = np.array((0.70, 0.73, 0.78))
    bleute = lambda p, n, c: c * (1 + (np.array((0.86, 0.95, 1.0)) - 1) * pas_a_pas(nuage(p, 3.2, 2.0, 3.2, 41, 3), 0.0, 0.5)[:, None])
    peint = teinte_de_roche(g, roche, plus=bleute, pied=(0.70, 0.80, 0.86))
    tailler(g, e, 'roc', peint, ('roc', teinte_de_roche(g, np.array((0.72, 0.72, 0.73)), 'dehors', plus=bleute)), echelle=1.8, x=(-16.9, 16.9))
    maquette(g, e.partie('maquette'), 'roc', peint, ('crepi', (0.62, 0.65, 0.68)))
    dedans = bassin(g, Bag(), np.random.default_rng(1), (-3.0, -27.3), 5.4, 2.8)
    plancher_de_roche(g, e.partie('sol'), 'terre', (0.60, 0.65, 0.70), rng, z=(-34.0, 0.6), bosses=0.05, hauteur=lambda x, z: -0.22 * pas_a_pas(1.12 - dedans(x, z), 0.0, 0.5))
    # dehors : la gueule
    f = e.partie('entree')
    gueule(f, rng)
    terre_battue(f, 0, 1.4, 5.0, 7.0, rng, (0.80, 0.80, 0.78), 0.05)
    for at, h, n, tons, normale in (((-6.9, 0.1, 0.3), 3.3, 12, CYAN, (-0.15, 1, 0.45)), ((7.4, 0.1, 0.2), 2.6, 11, VIOLET, (0.2, 1, 0.5)), ((-6.4, 5.6, -0.9), 1.9, 8, CYAN, (-0.4, 0.5, 1)), ((6.6, 5.2, -0.9), 1.6, 8, VIOLET, (0.6, 0.4, 1)), ((-9.6, 0.0, 1.0), 1.1, 6, CYAN, (0, 1, 0.3))):
        aiguilles(f, at, h, rng, n, tons, 0.13 * h, 0.17 * h, 0.75, normale)
    f.lights.append([-6.5, 2.2, 2.2, '7fe0ff', 8.0, 2.4, 0.8])
    for x, y, z, r in ((-6.0, 0.24, 2.6, 0.24), (-5.7, 0.17, 3.2, 0.17), (6.6, 0.26, 2.3, 0.26), (7.3, 0.18, 2.9, 0.18), (6.2, 0.15, 3.1, 0.15)):
        flotteur(f, (x, y, z), r, rng)
    for x, z, k, cap in ((-3.1, 4.6, 0.20, 20), (3.3, 5.4, 0.16, 70), (2.2, 6.6, 0.14, 130), (-7.6, 3.5, 0.24, 200)):
        etoile(f, (x, 0.055, z), k, cap, UP, (0.92, 0.50, 0.36))
    for x, z, k in ((3.7, 4.2, 0.24), (-2.4, 6.1, 0.20), (6.9, 4.2, 0.30), (-6.6, 4.4, 0.26)):
        coquille(f, (x, 0.07, z), UP, k, None, (0.95, 0.86, 0.80))
    touffes(f, rng, [(x, z, 3) for x, z in ((-8.2, 2.0), (-10.4, 1.8), (8.8, 1.6), (9.8, 1.2), (5.9, 4.6), (-5.4, 5.6))], (6, 6, 7), (0.30, 0.60))
    # la galerie : ses côtes, des cristaux entre elles, des flotteurs allumés
    c = e.partie('cotes')
    cage_de_la_bete(c, rng, -0.6, -13.6, OS_ * 1.12, manque=((3, 1), (6, -1)))
    for k, z in enumerate((-2.6, -5.8, -9.0, -12.2)):
        x = 1.5 * (1 if k % 2 else -1)
        y = float(g.plafond(x, z))
        cord(c, [(x, y, z), (x, 3.75, z)], 0.012, 5, 0.86)
        fanal(c, (x, 3.75, z), 2.7, rng, 7.5, 2.3, 'c4fff0', 3)
    for z, y, cote, h, tons in ((-3.4, 0.6, -1, 0.95, CYAN), (-6.9, 1.7, 1, 0.80, VIOLET), (-10.3, 0.5, 1, 1.05, CYAN), (-11.4, 2.0, -1, 0.75, CYAN)):
        q, n = g.paroi(np.array((0.0, y, z)), np.array((cote, 0.0, 0.0)))
        aiguilles(c, q - n * 0.15, h, rng, 7, tons, 0.12 * h, 0.16 * h, 0.85, n + UP * 0.35)
    # la salle : l'eau, la cascade
    eau = e.partie('eau')
    bassin(g, eau, rng, (-3.0, -27.3), 5.4, 2.8)
    cascade(eau, (-3.0, 6.3, -30.9), (-3.0, 0.05, -29.3), 1.7, rng)
    eau.lights += [[-3.0, 0.9, -27.2, '58e6e0', 11.0, 3.4], [-3.0, 3.6, -28.9, '9ff2ff', 8.0, 2.2]]
    eau.merge(barque_plate(rng, 2.7, 1.05, 0.30, dedans=1.6), (-6.0, 0.02, -26.9), yaw=28)
    p = Ch.spline(np.array([(-7.0, 0.20, -26.4), (-7.15, 1.25, -26.3), (-6.95, 1.72, -26.4), (-6.62, 1.70, -26.58)]), 12)
    tube(eau, 'bois', p, np.linspace(0.034, 0.020, 12), 6, tint=(0.80, 0.80, 0.78), rng=rng)
    fanal(eau, (-6.62, 1.68, -26.58), 2.2, rng, 6.5, 2.4, 'c4fff0', 3)
    # les deux abris
    a = e.partie('abris')
    aiguilles(a, (-6.1, 0, -20.6), 3.45, rng, 15, CYAN, 0.52, 1.02, 0.78)
    a.lights.append([-5.6, 2.6, -19.4, '7fdcff', 11.0, 3.6])
    sculpture(a, 'vertebre', 'os', (6.5, 0.95, -19.6), unit((-0.55, 0.30, 0.80)), unit((0.10, 1.0, -0.25)), tint=OS_ * 1.16, triangles=9000, taille=44.0, creux=0.86, grain=2.2)   # la vertèbre géante, à demi enfouie
    aiguilles(a, (6.9, 0.55, -18.6), 1.9, rng, 9, VIOLET, 0.25, 0.40, 0.75, unit((0.15, 1, 0.45)))
    aiguilles(a, (5.6, 0.0, -18.9), 1.25, rng, 8, VIOLET, 0.17, 0.30, 0.8, unit((-0.6, 1, 0.4)))
    aiguilles(a, (7.5, 0.9, -20.2), 1.5, rng, 7, VIOLET, 0.20, 0.30, 0.8, unit((0.7, 1, -0.1)))
    a.lights.append([6.0, 2.5, -18.0, 'b48cff', 10.0, 3.6])
    # les parois
    mur_ = e.partie('gerbes')
    o0 = np.array((0.0, 1.6, -22.4))
    for cap, y, h, n, tons in ((205, 5.0, 2.0, 9, CYAN), (228, 0.2, 2.6, 11, CYAN), (247, 4.6, 1.8, 9, CYAN), (262, 0.2, 2.2, 10, CYAN), (290, 3.9, 1.6, 8, VIOLET), (302, 0.2, 2.0, 9, CYAN), (166, 4.6, 2.1, 10, VIOLET), (146, 0.2, 2.4, 11, CYAN), (121, 5.2, 1.7, 9, VIOLET),
                               (100, 0.2, 2.7, 11, VIOLET), (78, 4.4, 1.6, 8, CYAN), (62, 0.2, 1.8, 9, VIOLET), (177, 6.4, 1.7, 9, CYAN), (212, 0.2, 1.5, 9, VIOLET), (155, 0.2, 1.3, 8, VIOLET)):
        d = np.array((math.sin(math.radians(cap)), 0.0, math.cos(math.radians(cap))))
        q, m = g.paroi(np.array((0.0, max(y, 0.7), -22.4)), d)
        q = q * (1, 0, 1) + UP * y if y < 1 else q
        aiguilles(mur_, q - m * 0.20, h, rng, n, tons, 0.12 * h, 0.17 * h, 0.85, unit(m * (1, 0.3, 1) + UP * (0.9 if y < 1 else -0.10)))
        for _ in range(5):                                                                          # les petits, autour
            o = q + np.cross(m, UP) * rng.normal(0, 0.62 * h) + UP * (rng.normal(0, 0.45 * h) if y > 1 else 0)
            q2, m2 = g.paroi(o + m * 1.2, -m) if y > 1 else (o, m)
            aiguilles(mur_, q2 - m2 * 0.06, h * rng.uniform(0.16, 0.34), rng, 5, tons, 0.045 * h, 0.05 * h, 0.9, unit(m2 + UP * 0.3))
    for cap, y, ton in ((232, 2.6, '7fdcff'), (268, 2.0, '7fdcff'), (160, 4.6, 'b48cff'), (92, 2.2, 'b48cff'), (112, 4.6, 'b48cff'), (205, 4.8, '7fdcff')):
        d = np.array((math.sin(math.radians(cap)), 0.0, math.cos(math.radians(cap))))
        q, m = g.paroi(np.array((0.0, y, -22.4)), d)
        mur_.lights.append([*(q + m * 1.3), ton, 6.5, 2.0])
    # les fossiles dans la roche
    for cap, y, R, sens in ((131, 2.9, 1.40, 1), (277, 2.7, 1.20, -1), (113, 3.3, 0.62, -1), (217, 3.4, 0.80, 1)):
        d = np.array((math.sin(math.radians(cap)), 0.0, math.cos(math.radians(cap))))
        q, m = g.paroi(np.array((0.0, y, -22.4)), d)
        ammonite(mur_, q + m * 0.02, unit(m * (1, 0.4, 1)), R, rng, tint=(0.80, 0.78, 0.74), sens=sens, cap=rng.uniform(0, 6))
    # la voûte
    v = e.partie('pointes')
    lieux = [(rng.uniform(-10.5, 10.5), rng.uniform(-29.5, -15.4)) for _ in range(34)]
    bouts = stalactites(g, v, rng, lieux, roche * 1.05, long=(0.7, 2.6), r=(0.12, 0.34), bas=3.3)
    for p in bouts[::2]:
        shard(v, 'cristal', p + UP * 0.16, (0, -0.42, 0), 0.050, rng, CYAN[int(rng.integers(3))], 5, 0.5, 0.8, 1.0, 0.8)
    vers_luisants(g, v, rng)
    # le coin du coffre
    o_ = e.partie('objets')
    coffre(o_, (12.1, 0.0, -28.5), 3, rng, -50)
    for x, z, k, cap, pitch in ((13.0, -27.3, 0.85, -60, 0), (11.0, -29.6, 0.70, -20, 0)):                                                                             # des bénitiers géants, leur perle
        with sur(o_, (x, 0.10, z), turn(cap)) as o:
            coquille(o, (0, 0.02, 0.10), UP, k, (0, 0, -1), (0.94, 0.90, 0.88), True)
            coquille(o, (0, 0.30 * k, -0.42 * k), unit((0, -0.35, 1.0)), k, (0, -1, -0.2), (0.96, 0.88, 0.86), True)
            boule(o, 'lisse', (0, 0.30 * k, 0.04), 0.155 * k, (0.98, 0.94, 0.95), 14, 9)
    for _ in range(46):
        a_, q = rng.uniform(0, 6.28), rng.uniform(0.0, 0.9)
        k = rng.uniform(0.018, 0.045)
        boule(o_, 'lisse', (11.35 + math.sin(a_) * q, k + 0.02, -27.7 + math.cos(a_) * q * 0.7), k, (0.97, 0.92, 0.95), 8, 5)
    pieces_d_or(o_, (11.5, 0.03, -27.6), 0.9, 70, rng)
    fanal(o_, (10.6, 2.7, -29.3), 3.2, rng, 7.5, 2.8, 'c4fff0', 3)
    y = float(g.plafond(10.6, -29.3))
    cord(o_, [(10.6, y, -29.3), (10.6, 2.7, -29.3)], 0.012, 5, 0.86)
    q, m = g.paroi(np.array((11.6, 0.8, -27.6)), np.array((0.95, 0.10, -0.2)))
    aiguilles(o_, q - m * 0.15, 0.95, rng, 8, CYAN, 0.12, 0.17, 0.85, unit(m + UP * 0.5))
    o_.lights.append([*(q + m * 0.8 + UP * 0.5), '7fdcff', 5.0, 2.2])
    for x, z, k in ((3.6, -17.0, 0.20), (-1.6, -18.6, 0.16), (2.6, -29.0, 0.24), (-9.4, -23.4, 0.22), (8.6, -23.8, 0.18)):
        coquille(o_, (x, 0.05, z), UP, k, None, (0.95, 0.86, 0.80))
    caillasse(e.partie('sol'), g, rng, (0.50, 0.56, 0.64), 130)


DEDANS = {'scene': 4, 'nuit': 1}
OUVERTE = {'scene': 4, 'nuit': 1, 'clarte': 3.6, 'jour': 0.75, 'brume': 0, 'cap': 72, 'plongee': 48, 'look': [0.0, 0, -17.2], 'lentille': 20, 'half': 12.6}


def loin(half, lentille):
    return half / math.tan(math.radians(lentille / 2))


def regard(oeil, cible, lentille, large, **k):
    """Une vue donnée par la place de l'œil et ce qu'il regarde."""
    o, c = np.asarray(oeil, float), np.asarray(cible, float)
    d = o - c
    r = float(np.linalg.norm(d))
    return {'look': [float(q) for q in c], 'half': r * math.tan(math.radians(lentille / 2)), 'lentille': lentille, 'cap': math.degrees(math.atan2(d[0], d[2])),
            'plongee': math.degrees(math.asin(d[1] / r)), 'large': large, **k}


def vues(salle, entree, galerie, coin, plan_, sans_plan=(), clarte=3.3):
    """Les cinq vues d'une caverne : la salle, l'entrée, la galerie, la grotte ouverte, le coin du coffre. clarte : combien de fois le fond de lumière du jeu."""
    dans = {**DEDANS, 'clarte': clarte}
    return {'rangs': [(520, [{**dans, 'sans': ['maquette'], **salle}]), (400, [{'scene': 2, 'creux': [-20, 20, -9, 1.6], 'penombre': [5.6, 6.4, -1.8, -10.0, 7, 0.24], 'sans': ['maquette'], **entree}, {**dans, 'sans': ['maquette'], **galerie}]),
                      (360, [{**OUVERTE, 'sans': [*ROCHE, 'falaise', 'entree', *sans_plan], **plan_}, {**dans, 'sans': ['maquette'], **coin}])]}


CHOIX = {
    'numero': 131, 'element': 'Les cavernes',
    'choix': {
        1: {'titre': 'La vieille mine', 'texte': "veines d'or, wagonnets, haut fourneau aux dragons ; la trémie et la grande roue servent d'abris", 'fait': mine_,
            'vues': vues(regard((0.9, 2.5, -13.0), (-0.3, 2.45, -28), 46, 1.0, gens=[['goblin', -3.6, -21.6, 150, 1, '', 0], ['goblin', 4.3, -24.6, 200, 2, '', 0], ['militia', 0.9, -17.4, 185, 1, '', 0]]),
                         regard((7.0, 3.0, 20.5), (-0.4, 4.15, 0.5), 34, 0.60),
                         regard((-1.3, 1.9, -1.0), (0.5, 2.1, -16), 60, 0.40),
                         regard((-7.4, 1.9, -24.6), (-11.0, 1.15, -28.2), 48, 0.50),
                         {'large': 0.50})},
        2: {'titre': 'Le temple enfoui', 'texte': "bâti sous la montagne par la guilde ; la sphère de bronze et la colonne géante servent d'abris", 'fait': temple_,
            'vues': vues(regard((1.6, 2.6, -13.2), (-0.1, 2.75, -28), 50, 1.0, gens=[['goblin', 3.6, -26.0, 200, 1, '', 0], ['goblin', -1.4, -26.4, 160, 2, '', 0], ['militia', 1.5, -17.4, 190, 1, '', 0]]),
                         regard((6.6, 2.6, 17.4), (0.3, 4.95, -1.0), 37, 0.60),
                         regard((-1.3, 1.9, 0.6), (0.2, 2.5, -16), 60, 0.40),
                         regard((-9.1, 1.65, -26.2), (-12.3, 0.95, -28.8), 50, 0.50),
                         {'large': 0.50, 'half': 14.0, 'look': [0.6, 0, -17.4]})},
        3: {'titre': 'La caverne aux cristaux', 'texte': "on y entre par la gueule d'une bête de mer ; l'eau luit, la gerbe bleue et la vertèbre géante servent d'abris", 'fait': cristaux_,
            'vues': vues(regard((0.6, 2.5, -13.0), (-0.3, 2.55, -28), 50, 1.0, gens=[['militia', 0.9, -17.2, 188, 1, '', 0]], betes=[['spider', 3.4, -24.6, 215, ''], ['brood_spider', 4.6, -23.2, 230, ''], ['brood_spider', 2.2, -26.0, 200, '']]),
                         regard((8.6, 2.9, 19.6), (0.0, 4.3, 0.5), 36, 0.60),
                         regard((-1.0, 1.9, -0.8), (0.3, 2.5, -16), 60, 0.40),
                         regard((8.7, 1.7, -25.4), (12.0, 0.95, -28.4), 50, 0.50),
                         {'large': 0.50}, clarte=3.8)},
    },
}
VUES = {'jeu': {'image': '/tmp/w/grottes/goblin_warren_normal_1_11_salle_hall.png'}, 'groupe_haut': 0, 'rangs': [(520, []), (400, []), (360, [])], 'groupe': [('r0_0', 1.0)]}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
