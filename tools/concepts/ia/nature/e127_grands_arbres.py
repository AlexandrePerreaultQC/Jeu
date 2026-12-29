"""127. Les autres arbres de l'île : le géant (18 m, fût de 1.5 m de rayon), l'arbre mort, le bouleau, l'érable, le pommier.
python e127_grands_arbres.py <dossier> [choix] [brouillon]"""
import sys

from arbres import *  # noqa: F401,F403
from arbres import np, math  # noqa: F401

Ch.SOFT.update(glacis=0.5, lisse=0.6, bois=0.6, feuillu=0.72)
OU = dict(geant=0.0, mort=17.0, bouleau=26.0, erable=36.0, pommier=46.0)                                    # chacun dans son coin du modèle


def poser(e, nom, faire):
    b = Bag()
    faire(b, e.rng)
    e.separees = True
    e.partie(nom).merge(b, (OU[nom], 0, 0))


def touffe_ronde(c, r, n=6, rng=None, plat=0.75, dedans=0.62):
    """Une grande masse découpée en plusieurs touffes, pour qu'elle ait du relief."""
    c = np.asarray(c, float)
    out = [(c + UP * r * plat * 0.45, (r * 0.62, r * plat * 0.60, r * 0.62))]
    for k in range(n):
        a = 2 * np.pi * (k + (rng.uniform(-0.2, 0.2) if rng is not None else 0)) / n
        out.append((c + np.array((math.cos(a) * r * dedans, r * plat * 0.12 * math.sin(2.7 * k), math.sin(a) * r * dedans)), (r * 0.52, r * plat * 0.55, r * 0.52)))
    return out


# --- 127.1 Les brumes -------------------------------------------------------------------------------------------------------

def geant_1(b, rng):
    """L'ancêtre : un fût énorme et tors, creux au pied, des contreforts qui courent, des nuages de feuilles noires, des barbes de lichen."""
    tronc = spline(np.array([(0, 0, 0), (0.18, 2.6, 0.10), (-0.30, 5.6, 0.18), (0.35, 9.0, -0.25), (-0.05, 12.2, -0.35), (0.25, 15.6, -0.15)]), 26)
    masses = [((0.2, 17.0, -0.2), 4.0), ((5.4, 13.2, 0.9), 2.7), ((-5.2, 14.4, -1.3), 2.8), ((0.7, 15.0, 5.0), 2.6), ((-0.4, 13.4, -5.2), 2.5), ((-3.8, 10.4, 3.6), 1.9)]
    bulles = [((c[0], c[1], c[2]), (r, r * 0.46, r * 0.92)) for c, r in masses]
    touffes = [t for c, r in masses for t in touffe_ronde(c, r, 5, rng, 0.52)]
    vers_ = [(25, 0, 0.0), (18, 1, 0.3), (20, 2, 0.2), (22, 3, 0.1), (19, 4, 0.2), (13, 5, 0.1)]
    pose, _ = arbre(b, rng, tronc, bulles, 1.45, 'ecorce1', (0.74, 0.78, 0.82), ('chenaie', (0, 1, 2, 3), ((0.70, 0.86, 0.80), (0.62, 0.80, 0.76), (0.80, 0.92, 0.78)), (1.45, 2.05)), vers_, 620, 0.50, 2.8, 1.05, 0.3,
                    0.34, 0.5, fourche=0.40, mini=0.045, fut=dict(cotes=30, cannelures=((4, 0.13, 0.04), (7, 0.10, 0.04), (12, 0.04, 0.02)), tour=1.9, bosses=0.05, evase=(0.62, 3.0)), bosses=0.08, touffes=touffes, par=2, mince=0.085, garde=0.75, bas=8.5, ciel=0.25, dehors=0.8, sortent=0.32)
    pied = racines(b, 'ecorce1', rng, 9, 1.70, (0.74, 0.78, 0.82), 3.4, 3.0, 0.25, 11, jeu=0.28, gros=0.36, bosses=0.07)
    for x in pied:
        mousse_sur(b, x, rng, 0.10, rng.uniform(0.80, 0.96), 1.15, epais=0.05, colonnes=11)
    for v in ((0.4, 0, 1.0), (-1, 0, 0.3), (0.9, 0, -0.5)):
        mousse_sur(b, pose[0], rng, 0.10, rng.uniform(0.34, 0.55), 0.55, vers_=v, epais=0.05, colonnes=11)
    for x in sorted(pose[1:], key=lambda x: -x[1].max())[:12]:
        mousse_sur(b, x, rng, 0.12, 0.92, 1.20, epais=0.05)
    cavite(b, pose[0], rng, 1.75 / lengths(pose[0][0])[-1], (0.05, 0, 1.0), 2.3, 1.25, tint=(0.70, 0.74, 0.78))
    polypores(b, pose[0], rng, 11, 0.12, 0.34, (-0.55, 0, 0.9), (0.16, 0.34), (0.56, 0.43, 0.32))
    barbes(b, pose[1:], rng, 90, (0.9, 2.2), ((1.0, 1.0, 0.98), (0.88, 0.94, 0.88)), (0, 0, 0, 1), haut=8.0, large=0.62)
    plantes(b, rng, autour(rng, 16, 2.9, 3.9), 0, (0.7, 1.15), (0.86, 0.94, 0.82))


def mort_1(b, rng):
    """Un arbre noir et griffu, tordu sur lui-même, troué par les pics, des champignons et du lichen."""
    t = spline(np.array([(0, 0, 0), (0.12, 0.9, 0.05), (-0.16, 1.9, 0.10), (0.14, 2.9, -0.10), (-0.10, 3.9, 0.05), (0.18, 4.75, 0.02), (0.05, 5.35, 0.10)]), 26)
    c = (0.60, 0.59, 0.64)
    pose = squelette(b, 'ecorce1', rng, t, np.interp(np.linspace(0, 1, 26), (0, 0.35, 0.7, 0.9, 1), (0.31, 0.25, 0.16, 0.06, 0.012)), c,
                     [(11, (-1.0, 0.45, 0.45), 1.55, 0.105), (13, (1.0, 0.50, 0.15), 1.90, 0.125), (17, (-0.9, 0.65, -0.45), 1.65, 0.095), (19, (0.5, 0.75, -0.8), 1.35, 0.080), (21, (0.6, 0.8, 0.7), 1.15, 0.060)],
                     fut=dict(cannelures=((3, 0.17, 0.10), (5, 0.12, 0.08)), tour=3.6, bosses=0.08, evase=(0.60, 0.9)), tordu=0.52, tombe=0.02)
    pied = racines(b, 'ecorce1', rng, 7, 0.34, c, 1.10, 0.60, jeu=0.3)
    cavite(b, pose[0], rng, 0.36, (0.25, 0, 1), 0.46, 0.22, tint=c)
    cavite(b, pose[0], rng, 0.53, (0.7, 0, 0.8), 0.13, 0.11, tint=c)
    polypores(b, pose[0], rng, 8, 0.08, 0.34, (-0.5, 0, 1.0), (0.055, 0.12), (0.52, 0.40, 0.31))
    mousse_sur(b, pose[0], rng, 0.02, 0.27, 0.8, vers_=(0.8, 0, 0.5), epais=0.018)
    for x in pied:
        mousse_sur(b, x, rng, 0.2, 0.85, 1.1, epais=0.018)
    barbes(b, [x for x in pose[1:] if x[1].max() > 0.028], rng, 30, (0.25, 0.70), ((1.0, 1.0, 0.98), (0.92, 0.96, 0.90)), (0,), haut=2.0, large=0.6)


def bouleau_1(b, rng):
    """Trois fûts maigres partis du même pied, l'écorce qui s'écaille, un feuillage rare d'un jaune éteint."""
    for k, (a, L, r) in enumerate(((0.3, 0.95, 0.15), (2.5, 0.80, 0.125), (4.4, 0.70, 0.115))):
        d = np.array((math.cos(a), 0, math.sin(a)))
        t = spline(np.array([d * 0.13, d * 0.26 + UP * 1.4, d * 0.52 + UP * 3.2 * L ** 0.5, d * 0.70 + UP * 5.2 * L, d * 1.02 + UP * 7.2 * L]), 24)
        bulles = [(t[23] + UP * 0.10, (0.62, 0.75, 0.62)), (t[18] + d * 0.55, (0.72, 0.62, 0.70)), (t[15] - d * 0.45 + (0.2, 0, 0.3), (0.62, 0.52, 0.60)), (t[19] + np.array((-d[2], 0, d[0])) * 0.65, (0.62, 0.58, 0.6))]
        pose, _ = arbre(b, rng, t, bulles, r, 'ecorce3', (0.86, 0.87, 0.90), ('feuillu', (1,), ((0.86, 0.80, 0.50), (0.74, 0.76, 0.52), (0.92, 0.76, 0.42)), (0.70, 1.0)), [(16, 1, 0.2), (13, 2, 0.2), (17, 3, 0.2)], 190, 0.18, 0.9, 0.36, 0.25,
                        0.30, 0.5, (0, 0.05, 0), fourche=0.55, mini=0.013, fut=dict(cotes=10, cannelures=((3, 0.05, 0.02),), tour=0.4, bosses=0.03, evase=(0.55, 0.5)), bosses=0.03, par=2, garde=0.62, ciel=-0.35, dehors=0.5, bas=1.9)
        mousse_sur(b, pose[0], rng, 0.01, 0.16, 0.9, vers_=(0.2, 0, 1), epais=0.012)
    racines(b, 'ecorce3', rng, 7, 0.26, (0.70, 0.71, 0.74), 0.55, 0.30, jeu=0.3)


def erable_1(b, rng):
    """Un érable de sang : bas, large, presque noir sous un feuillage rouge sombre."""
    tronc = spline(np.array([(0, 0, 0), (0.10, 0.7, 0.06), (-0.08, 1.4, 0.04), (0.10, 2.2, -0.05), (0.0, 3.0, 0.0)]), 14)
    bulles = [((-2.25, 4.0, 0.5), (1.40, 0.62, 1.20)), ((2.30, 4.35, 0.2), (1.45, 0.62, 1.20)), ((0.1, 6.0, -0.1), (1.75, 0.80, 1.55)), ((-1.5, 5.1, -1.2), (1.25, 0.58, 1.1)), ((1.4, 5.2, 1.1), (1.25, 0.58, 1.1)), ((0.2, 4.1, 2.3), (1.1, 0.5, 0.95)), ((0.4, 4.3, -2.3), (1.15, 0.55, 1.0))]
    pose, _ = arbre(b, rng, tronc, bulles, 0.36, 'ecorce1', (0.58, 0.56, 0.58), ('feuillu', (3,), ((0.76, 0.21, 0.15), (0.62, 0.15, 0.13), (0.88, 0.32, 0.18)), (0.80, 1.10)), [(7, 0, -0.2), (8, 1, -0.2), (13, 2, 0.1), (12, 3, 0.1), (11, 4, 0.0), (9, 5, 0.0), (10, 6, 0.0)], 540, bruit=0.34,
                    fourche=0.43, fut=dict(cotes=16, cannelures=((3, 0.13, 0.04), (5, 0.10, 0.03)), tour=1.8, bosses=0.05), bosses=0.08, par=3, garde=0.85, bas=2.6, ciel=0.2)
    pied = racines(b, 'ecorce1', rng, 6, 0.42, (0.58, 0.56, 0.58), 1.1, 0.7)
    for x in pied:
        mousse_sur(b, x, rng, 0.15, 0.9, 1.2, epais=0.018)
    au_sol(b, rng, 46, 2.6, 'feuillu', 3, ((0.56, 0.16, 0.12), (0.70, 0.26, 0.15)))


def au_sol(b, rng, n, rayon, mat, case, teintes):
    """Des feuilles tombées, à plat autour du pied."""
    P = autour(rng, n, 0.6, rayon) + UP * 0.012
    a = rng.uniform(0, 6.28, n)
    S = np.stack([np.cos(a), 0 * a, np.sin(a)], 1)
    c = np.array([tints(rng, teintes[rng.integers(len(teintes))], 0.12, 0.03) for _ in range(n)])
    rameaux(b, mat, P, S, np.broadcast_to(UP, P.shape), rng.uniform(0.30, 0.55, n), np.full(n, case), c, np.broadcast_to(UP, P.shape), rng=rng, sombre=(1.0, 1.0))


def pommier_1(b, rng):
    """Un vieux pommier creux, noueux, plein de gui ; de petites pommes sombres."""
    tronc = spline(np.array([(0, 0, 0), (0.12, 0.45, 0.05), (-0.06, 0.95, 0.08), (0.14, 1.45, -0.02)]), 10)
    bulles = [((-1.55, 2.75, 0.35), (1.0, 0.62, 0.9)), ((1.60, 2.95, 0.15), (1.0, 0.62, 0.9)), ((0.1, 3.85, -0.1), (1.25, 0.68, 1.1)), ((-0.6, 3.1, -1.45), (0.95, 0.58, 0.85)), ((0.5, 2.9, 1.5), (0.95, 0.55, 0.85))]
    pose, noeuds = arbre(b, rng, tronc, bulles, 0.33, 'ecorce1', (0.76, 0.76, 0.78), ('feuillu', (2,), ((0.80, 0.90, 0.72), (0.72, 0.84, 0.66), (0.90, 0.92, 0.66)), (0.60, 0.86)), [(6, 0, 0.25), (7, 1, 0.25), (9, 2, 0.1), (8, 3, 0.2), (8, 4, 0.2)], 380, 0.18, 1.0, 0.36,
                    bruit=0.42, fourche=0.46, mini=0.014, fut=dict(cotes=15, cannelures=((3, 0.15, 0.08), (5, 0.10, 0.06)), tour=1.6, bosses=0.09, evase=(0.40, 0.5)), bosses=0.13, par=3, garde=0.75, bas=1.7)
    pied = racines(b, 'ecorce1', rng, 5, 0.36, (0.76, 0.76, 0.78), 0.8, 0.42)
    cavite(b, pose[0], rng, 0.75 / lengths(pose[0][0])[-1], (-0.15, 0, 1), 0.46, 0.24, tint=(0.74, 0.74, 0.76))
    for x in pied + pose[1:7]:
        mousse_sur(b, x, rng, 0.12, 0.9, 1.2, epais=0.016)
    for at, r in (((-1.30, 2.35, 1.25), 0.34), ((1.75, 2.45, 1.00), 0.30), ((0.25, 4.45, 0.55), 0.30), ((0.35, 2.55, -1.90), 0.28)):
        gui(b, rng, at, r)
    fruits(b, rng, noeuds, bulles, 40, 0.050, ((0.46, 0.10, 0.11), (0.56, 0.17, 0.13)), 1.5, (0.30, 0.46), dessous=(0.50, 0.34, 0.18))
    for q in autour(rng, 7, 0.9, 2.1):
        boule(b, 'glacis', q + UP * 0.045, 0.048, tints(rng, (0.52, 0.14, 0.11), 0.1), 8, 5, 0.94)


# --- 127.2 Les bourgs -------------------------------------------------------------------------------------------------------

def geant_2(b, rng):
    """Le roi de la forêt : un fût droit comme un pilier d'église, des arcs-boutants réguliers, une seule grande coupole dorée, du lierre."""
    tronc = spline(np.array([(0, 0, 0), (0.05, 3.0, 0.03), (-0.06, 6.5, 0.05), (0.06, 10.0, -0.04), (0.0, 14.5, 0.0)]), 26)
    bulles = [((0, 14.6, 0), (6.4, 4.0, 6.4))]
    touffes = [((0, 17.2, 0), (3.6, 1.9, 3.6))] + [((4.0 * math.cos(a), 15.4 + 0.7 * math.sin(3 * a), 4.0 * math.sin(a)), (2.5, 1.9, 2.5)) for a in np.linspace(0, 2 * np.pi, 8, endpoint=False)] + \
              [((4.5 * math.cos(a), 12.6 + 0.4 * math.sin(2 * a), 4.5 * math.sin(a)), (2.2, 1.4, 2.2)) for a in np.linspace(0.35, 0.35 + 2 * np.pi, 9, endpoint=False)]
    pose, _ = arbre(b, rng, tronc, bulles, 1.38, 'ecorce1', (0.94, 0.90, 0.84), ('chenaie', (0, 1, 2, 3), ((0.96, 0.98, 0.86), (0.90, 0.95, 0.80), (1.0, 0.94, 0.72)), (1.60, 2.25)), (), 900, 0.52, 4.5, 1.05, 0.60, 0.14, 0.62, (0, 0.08, 0),
                    fourche=0.50, mini=0.045, fut=dict(cotes=30, cannelures=((8, 0.09, 0.05), (16, 0.03, 0.02)), tour=0.25, bosses=0.02, evase=(0.70, 2.6)), bosses=0.05, touffes=touffes, par=2, mince=0.085, garde=0.7, bas=9.6, ciel=0.15, dehors=0.9, moelle=0.65)
    racines(b, 'ecorce1', rng, 8, 1.72, (0.94, 0.90, 0.84), 2.5, 2.8, 0.25, 11, jeu=0.08, gros=0.34, bosses=0.04)
    for haut, cote in ((7.5, (0.45, 0, 0.9)), (5.0, (-0.8, 0, 0.5)), (6.2, (0.95, 0, -0.2)), (3.5, (-0.3, 0, -0.9)), (4.0, (0.05, 0, 1.0))):
        lierre_haut(b, pose[0], rng, haut, cote, (0.92, 0.98, 0.86), morceau=2.1, demi=0.62, epais=0.10)
    plantes(b, rng, autour(rng, 14, 2.8, 3.9), (2, 4), (0.55, 0.95))
    tufts(b, autour(rng, 40, 2.4, 3.9), (0.25, 0.5), rng, tint=(0.95, 0.97, 0.84))


def mort_2(b, rng):
    """Foudroyé : une longue cicatrice de bois clair du haut en bas, la tête arrachée en échardes, des champignons couleur de miel."""
    t = spline(np.array([(0, 0, 0), (0.03, 1.3, 0.02), (-0.03, 2.7, 0.03), (0.05, 3.75, 0.0)]), 24)
    c = (0.88, 0.82, 0.76)
    pose = squelette(b, 'ecorce1', rng, t, np.interp(np.linspace(0, 1, 24), (0, 0.5, 1), (0.30, 0.25, 0.20)), c,
                     [(13, (0.95, 0.60, -0.25), 1.75, 0.115), (16, (-1.0, 0.70, 0.10), 1.55, 0.100), (20, (0.45, 0.85, 0.65), 1.45, 0.080), (18, (-0.3, 0.6, -0.95), 1.10, 0.075)],
                     fut=dict(cannelures=((5, 0.07, 0.04),), tour=0.3, bosses=0.03, evase=(0.55, 0.8)), tordu=0.34)
    P, N = pose[0][2], pose[0][3]
    n = P.shape[1] - 1
    rows = np.arange(2, P.shape[0])
    j0 = int((N[8, :n] @ unit(np.array((0.45, 0, 1.0)))).argmax()) + np.interp(rows, (0, len(rows)), (1.6, -1.2)) + 0.22 * np.sin(rows * 0.9)                 # elle tourne avec le fil du bois
    demi = np.interp(rows, (2, 5, 9, P.shape[0] - 1), (0.0, 0.42, 0.95, 2.0))
    u = np.linspace(-1, 1, 7)
    get = lambda G: np.stack([ndimage.map_coordinates(np.concatenate([G[:, :n]] * 3, 1)[..., q], (np.repeat(rows[:, None], 7, 1), (j0 + n)[:, None] + u[None] * demi[:, None]), order=1) for q in range(3)], -1)
    p, nn = get(P), unit(get(N))
    p = p + nn * (0.006 + 0.012 * (1 - np.abs(u[None]) ** 2))[..., None]
    uv = np.stack(np.broadcast_arrays(rows[:, None] * 0.16 / TILE['bois'][0], (u[None] * demi[:, None]) * 0.12 / TILE['bois'][1]), -1)
    flip = np.cross(p[9, 3] - p[8, 3], p[8, 4] - p[8, 3]) @ nn[8, 3] > 0
    pale = np.array((0.94, 0.90, 0.84)) * np.interp(np.abs(u), (0, 0.6, 1), (1, 0.92, 0.42))[None, :, None]                                                   # brûlé au bord
    grid(b, 'bois', p, uv, np.broadcast_to(pale, p.shape), nn, flip)
    for side in (0, 6):
        tige(b, 'ecorce1', p[:, side] + nn[:, side] * 0.006, np.linspace(0.010, 0.024, len(rows)), 6, (0.48, 0.45, 0.44), rng, bout=False)
    top, r = t[-1], 0.20
    for k in range(17):                                                                                             # la cassure : une couronne d'échardes
        a = k * 2.4 + rng.uniform(-0.1, 0.1)
        d = np.array((math.cos(a), 0, math.sin(a)))
        o = top + d * r * (0.86 if k < 11 else 0.42) - UP * 0.16
        h = rng.uniform(0.28, 0.62) + 0.42 * max(0.0, -d[0])
        tige(b, 'bois', [o, o + UP * h * 0.55 + d * 0.015, o + UP * h - d * 0.03], (r * 0.34, r * 0.20, 0.003), 5, tints(rng, (1.0, 0.92, 0.80), 0.10), rng, bout=False)
    racines(b, 'ecorce1', rng, 6, 0.32, c, 0.85, 0.52)
    polypores(b, pose[0], rng, 13, 0.06, 0.46, (-0.75, 0, 0.7), (0.06, 0.13), (0.74, 0.55, 0.34))
    cavite(b, pose[0], rng, 0.66, (-0.35, 0, 1.0), 0.15, 0.13, tint=c)
    plantes(b, rng, autour(rng, 9, 0.45, 0.85), 0, (0.32, 0.55), (0.95, 1.0, 0.86))


def bouleau_2(b, rng):
    """Un bouleau d'allée : blanc, élancé, ses rameaux dorés pleurent comme une fontaine."""
    tronc = spline(np.array([(0, 0, 0), (0.03, 1.8, 0.02), (-0.03, 3.8, 0.02), (0.04, 5.8, -0.02), (0.02, 7.6, 0.0)]), 28)
    bulles = [((0.02, 7.35, 0), (0.85, 0.95, 0.85)), ((0.0, 5.75, 0), (1.55, 1.15, 1.55)), ((0.0, 4.20, 0), (1.70, 0.95, 1.70))]
    touffes = [((0.02, 7.45, 0), (0.80, 0.95, 0.80))] + [((1.05 * math.cos(a), 5.9 + 0.3 * math.sin(2 * a), 1.05 * math.sin(a)), (0.80, 1.0, 0.80)) for a in np.linspace(0, 2 * np.pi, 5, endpoint=False)] + [((1.25 * math.cos(a), 4.15, 1.25 * math.sin(a)), (0.75, 1.0, 0.75)) for a in np.linspace(0.6, 0.6 + 2 * np.pi, 6, endpoint=False)]
    arbre(b, rng, tronc, bulles, 0.225, 'ecorce3', (1.0, 1.0, 0.98), ('feuillu', (1,), ((1.0, 0.88, 0.46), (0.94, 0.92, 0.56), (1.0, 0.80, 0.36)), (1.00, 1.50)), (), 420, 0.20, 2.0, 0.42, 0.55, 0.16, 0.55, (0, 0.18, 0),
          fourche=0.55, mini=0.014, fut=dict(cotes=14, cannelures=((3, 0.04, 0.01),), tour=0.2, bosses=0.02, evase=(0.55, 0.6)), bosses=0.03, touffes=touffes, par=2, garde=0.75, bas=2.6, ciel=-2.2, dehors=0.30, ouvert=0.30, sortent=0.30, large_=0.60, pose=(0.05, 0.30))
    racines(b, 'ecorce3', rng, 6, 0.25, (0.84, 0.83, 0.80), 0.6, 0.35)
    au_sol(b, rng, 26, 1.9, 'feuillu', 1, ((1.0, 0.84, 0.42), (0.92, 0.86, 0.50)))


def erable_2(b, rng):
    """L'érable des places : une grosse boule régulière, orange et or."""
    tronc = spline(np.array([(0, 0, 0), (0.02, 1.0, 0.01), (-0.02, 2.0, 0.02), (0.03, 3.2, 0.0), (0.0, 4.4, 0.0)]), 14)
    bulles = [((0, 4.75, 0), (2.75, 2.30, 2.75))]
    touffes = [((0, 6.05, 0), (1.7, 1.15, 1.7))] + [((1.75 * math.cos(a), 4.75 + 0.35 * math.sin(3 * a), 1.75 * math.sin(a)), (1.25, 1.15, 1.25)) for a in np.linspace(0, 2 * np.pi, 7, endpoint=False)] + [((1.7 * math.cos(a), 3.45, 1.7 * math.sin(a)), (1.1, 0.8, 1.1)) for a in np.linspace(0.4, 0.4 + 2 * np.pi, 6, endpoint=False)]
    arbre(b, rng, tronc, bulles, 0.36, 'ecorce1', (0.96, 0.92, 0.88), ('feuillu', (3,), ((0.98, 0.52, 0.20), (1.0, 0.70, 0.28), (0.90, 0.38, 0.16)), (0.85, 1.20)), (), 1100, 0.24, 2.4, 0.44, 0.35, 0.14, 0.65, (0, 0.06, 0),
          fourche=0.50, fut=dict(cotes=16, cannelures=((5, 0.07, 0.02),), tour=0.3, bosses=0.03), bosses=0.05, touffes=touffes, par=3, garde=0.75, bas=2.0, ciel=0.15, dehors=0.9, moelle=0.65)
    racines(b, 'ecorce1', rng, 6, 0.42, (0.96, 0.92, 0.88), 0.8, 0.65)
    au_sol(b, rng, 60, 2.8, 'feuillu', 3, ((1.0, 0.56, 0.18), (1.0, 0.72, 0.26)))


def pommier_2(b, rng):
    """Un pommier de verger bien taillé : une coupe ouverte, chargé de belles pommes, deux branches étayées."""
    tronc = spline(np.array([(0, 0, 0), (0.01, 0.5, 0.0), (0.0, 1.05, 0.01), (0.02, 1.55, 0.0)]), 10)
    bulles = [((1.45 * math.cos(a), 3.05 + 0.15 * math.sin(2 * a), 1.45 * math.sin(a)), (0.95, 0.80, 0.95)) for a in np.linspace(0.2, 0.2 + 2 * np.pi, 6, endpoint=False)] + [((0, 3.80, 0), (1.15, 0.62, 1.15))]
    pose, noeuds = arbre(b, rng, tronc, bulles, 0.29, 'ecorce1', (0.98, 0.94, 0.90), ('feuillu', (2,), ((0.98, 1.0, 0.86), (0.90, 0.97, 0.80), (1.0, 0.98, 0.72)), (0.62, 0.90)), [(8, k, 0.10) for k in range(6)] + [(9, 6, 0.0)], 470, 0.20, 1.1, 0.40,
                    bruit=0.2, fourche=0.48, mini=0.015, fut=dict(cotes=14, cannelures=((4, 0.05, 0.03),), tour=0.2, bosses=0.03, evase=(0.40, 0.45)), bosses=0.05, par=3, garde=0.8, bas=1.9)
    racines(b, 'ecorce1', rng, 5, 0.33, (0.98, 0.94, 0.90), 0.6, 0.38)
    fruits(b, rng, noeuds, bulles, 95, 0.058, ((0.74, 0.15, 0.11), (0.80, 0.27, 0.14), (0.66, 0.11, 0.10)), 1.6, (0.30, 0.46))
    for k in (0, 3):                                                                                                # deux étais fourchus
        c = np.array(bulles[k][0])
        o = np.array((c[0] * 1.10, -0.05, c[2] * 1.10))
        h = np.array((c[0] * 0.86, 2.34, c[2] * 0.86))
        tige(b, 'bois', [o, (o + h) / 2 + (0.02, 0, 0.02), h], (0.045, 0.040, 0.036), 8, (0.95, 0.90, 0.82), rng)
        s = unit(np.cross(h - o, (0, 1, 0)))
        for q in (-1, 1):
            tige(b, 'bois', [h - UP * 0.03, h + s * q * 0.09 + UP * 0.14, h + s * q * 0.13 + UP * 0.30], (0.032, 0.026, 0.020), 7, (0.95, 0.90, 0.82), rng)
    for q in autour(rng, 9, 1.0, 2.2):
        boule(b, 'glacis', q + UP * 0.052, 0.056, tints(rng, (0.70, 0.17, 0.11), 0.1), 8, 5, 0.94)
    plantes(b, rng, autour(rng, 9, 0.5, 1.3), 4, (0.24, 0.36))


# --- 127.3 La côte ----------------------------------------------------------------------------------------------------------

def geant_3(b, rng):
    """Le grand pin du large : un mât rouge et nu, cannelé, la cime cassée par les tempêtes, des plateaux d'aiguilles tournés vers la terre."""
    tronc = spline(np.array([(0, 0, 0), (0.08, 3.0, 0.03), (0.30, 6.5, -0.05), (0.62, 10.5, 0.08), (1.10, 14.5, 0.0), (1.35, 17.0, -0.05)]), 30)
    plats = [((2.0, 18.2, 0.1), 3.4), ((6.0, 15.8, 0.7), 3.0), ((-3.4, 15.5, 0.4), 2.8), ((2.6, 14.2, -4.6), 2.7), ((1.6, 13.5, 4.8), 2.8), ((5.4, 12.0, -1.2), 2.2), ((-2.9, 12.1, -1.6), 1.9)]
    bulles = [(c, (r, r * 0.27, r * 0.86)) for c, r in plats]
    touffes = [t for c, r in plats for t in touffe_ronde(c, r, 5, rng, 0.30, 0.58)]
    vers_ = [(29, 0, 0.0), (26, 1, -0.4), (25, 2, -0.3), (23, 3, -0.3), (22, 4, -0.3), (20, 5, -0.2), (20, 6, -0.2)]
    pose, _ = arbre(b, rng, tronc, bulles, 1.42, 'ecorce2', (1.0, 0.84, 0.74), ('aiguille', (2,), ((1.0, 1.0, 0.82), (0.94, 1.0, 0.84), (1.0, 0.96, 0.72)), (1.9, 2.6)), vers_, 900, 0.46, 2.8, 0.80, 0.1, 0.30, 0.5, (0.12, 0.10, 0),
                    fourche=0.42, mini=0.045, fut=dict(cotes=30, cannelures=((7, 0.11, 0.05), (13, 0.06, 0.03)), tour=0.45, bosses=0.03, evase=(0.62, 2.6)), bosses=0.05, touffes=touffes, par=3, mince=0.085, garde=0.8, bas=9.5, ciel=0.70, dehors=0.45, ouvert=0.6, sortent=0.5)
    racines(b, 'ecorce2', rng, 9, 1.72, (0.96, 0.84, 0.76), 4.0, 2.6, 0.25, 11, jeu=0.32, gros=0.34, bosses=0.06)
    for k in range(11):                                                                                                # des chicots, tout le long du mât
        y, a = 4.6 + 0.75 * k + rng.uniform(-0.3, 0.3), 0.4 + k * 2.4
        o = np.array([np.interp(y, tronc[:, 1], tronc[:, q]) for q in range(3)])
        d = np.array((math.cos(a), rng.uniform(0.10, 0.45), math.sin(a)))
        L = rng.uniform(1.9, 3.1)
        tige(b, 'ecorce2', [o, o + d * L * 0.55, o + d * L * 0.8 + UP * 0.05, o + d * L + UP * rng.uniform(-0.1, 0.25)], (0.24, 0.17, 0.10, 0.02), 8, (0.96, 0.84, 0.76), rng, bosses=0.08)
    top = pose[0][0][-1]
    for k in range(9):
        a = k * 0.70
        d = np.array((math.cos(a), 0, math.sin(a)))
        tige(b, 'bois', [top + d * 0.22 - UP * 0.2, top + d * 0.20 + UP * rng.uniform(0.3, 0.7), top + d * 0.12 + UP * rng.uniform(0.7, 1.5)], (0.13, 0.08, 0.01), 5, (1.0, 0.98, 0.95), rng, bout=False)
    plantes(b, rng, autour(rng, 16, 2.7, 3.9), 6, (0.6, 1.0), vers_=(0.15, 0, 0))


def mort_3(b, rng):
    """Un squelette d'arbre blanchi par le sel, couché par le vent ; un balbuzard y a bâti son nid, un pêcheur y a pendu ses flotteurs."""
    t = spline(np.array([(0, 0, 0), (0.08, 0.9, 0.0), (0.32, 1.9, 0.05), (0.78, 2.9, -0.04), (1.20, 3.75, 0.0), (1.45, 4.35, 0.02)]), 24)
    c = (1.0, 1.0, 1.0)
    pose = squelette(b, 'bois', rng, t, np.interp(np.linspace(0, 1, 24), (0, 0.35, 0.8, 1), (0.31, 0.25, 0.145, 0.09)), c,
                     [(23, (1.0, 0.75, 0.25), 1.35, 0.075), (23, (-0.35, 1.0, 0.45), 0.95, 0.065), (23, (0.25, 0.95, -0.85), 1.05, 0.065), (15, (0.95, 0.28, 0.85), 1.90, 0.105), (12, (-0.5, 0.9, 0.3), 1.35, 0.085), (18, (0.9, 0.3, -0.9), 1.45, 0.080)],
                     fut=dict(cannelures=((2, 0.14, 0.06), (5, 0.10, 0.06)), tour=2.6, bosses=0.06, evase=(0.60, 0.9)), tordu=0.38, vers_=(0.10, 0, 0))
    racines(b, 'bois', rng, 7, 0.34, c, 1.35, 0.62, jeu=0.35)
    nid(b, rng, t[-1] + (0.16, 0.12, 0.0), 0.52, 0.36, 130)
    g = min(pose[1:], key=lambda x: np.linalg.norm(x[0][1] - t[15]) + 9 * (x[1].max() < 0.10))[0][2:]                                                            # la grosse branche du devant
    for u, L, r, q in ((0.55, 0.55, 0.105, (0.44, 0.70, 0.62)), (0.72, 0.92, 0.080, (0.66, 0.78, 0.52)), (0.80, 0.42, 0.065, (0.40, 0.62, 0.72))):
        a = spline(g, 41)[int(u * 40)]
        f = a - UP * (L + r)
        boule(b, 'verre', f, r, q, 14, 9)
        for ax in (0.0, 1.05, 2.1):
            w = np.linspace(0, 2 * np.pi, 15)
            side = np.array((math.cos(ax), 0, math.sin(ax)))
            tube(b, 'corde', f + (np.cos(w)[:, None] * side + np.sin(w)[:, None] * UP) * (r + 0.004), 0.0055, 4, tint=(0.84, 0.78, 0.66))
        tube(b, 'corde', np.array((f + UP * r, a - UP * 0.03)), 0.007, 5, tint=(0.84, 0.78, 0.66))
        w = np.linspace(0, 4 * np.pi, 21)
        tube(b, 'corde', a + np.stack([np.linspace(-0.02, 0.02, 21), np.cos(w) * 0.055, np.sin(w) * 0.055], 1), 0.007, 4, tint=(0.84, 0.78, 0.66))
    plantes(b, rng, autour(rng, 10, 0.5, 1.1), 6, (0.45, 0.8), vers_=(0.2, 0, 0))


def bouleau_3(b, rng):
    """Un bouleau couché par le vent, nu d'un côté, ses feuilles d'argent qui filent."""
    tronc = spline(np.array([(0, 0, 0), (0.05, 1.3, 0.0), (0.35, 2.9, 0.04), (1.05, 4.4, -0.03), (2.05, 5.6, 0.0)]), 26)
    bulles = [((2.75, 5.95, 0.0), (1.05, 0.48, 0.75)), ((2.35, 5.0, 0.75), (0.95, 0.42, 0.62)), ((1.55, 5.65, -0.55), (0.95, 0.42, 0.62)), ((1.75, 4.05, -0.65), (0.85, 0.38, 0.55)), ((1.30, 3.55, 0.65), (0.70, 0.34, 0.5))]
    arbre(b, rng, tronc, bulles, 0.215, 'ecorce3', (0.98, 1.0, 1.0), ('feuillu', (1,), ((0.76, 0.88, 0.88), (0.68, 0.82, 0.86), (0.90, 0.94, 0.84)), (0.66, 0.95)), [(24, 1, 0.1), (20, 2, 0.1), (17, 3, 0.0), (15, 4, 0.0)], 300, 0.18, 0.9, 0.36, 0.2, 0.28, 0.55,
          (0.40, 0.03, 0), fourche=0.54, mini=0.013, fut=dict(cotes=13, cannelures=((2, 0.07, 0.02),), tour=0.6, bosses=0.03, evase=(0.55, 0.6)), bosses=0.05, par=3, garde=0.8, ciel=0.10, dehors=0.40, bas=2.4)
    racines(b, 'ecorce3', rng, 7, 0.25, (0.80, 0.81, 0.82), 0.95, 0.38, jeu=0.3)


def erable_3(b, rng):
    """Un érable bas et étalé, en vagues, rose et cuivre."""
    tronc = spline(np.array([(0, 0, 0), (0.05, 0.6, 0.0), (0.22, 1.3, 0.04), (0.60, 2.1, -0.03), (1.05, 2.7, 0.0)]), 14)
    bulles = [((0.2, 4.4, 0.1), (1.45, 0.46, 1.2)), ((1.75, 5.05, -0.1), (1.70, 0.46, 1.35)), ((3.2, 4.25, 0.3), (1.35, 0.40, 1.1)), ((1.9, 3.7, 1.7), (1.45, 0.38, 0.95)), ((2.1, 3.8, -1.7), (1.45, 0.38, 0.95)), ((-0.9, 3.3, 0.4), (0.95, 0.34, 0.8))]
    arbre(b, rng, tronc, bulles, 0.35, 'ecorce1', (0.96, 0.96, 0.98), ('feuillu', (3,), ((1.0, 0.64, 0.66), (1.0, 0.80, 0.70), (0.90, 0.52, 0.56)), (0.78, 1.08)), [(9, 0, -0.1), (12, 1, 0.1), (13, 2, 0.1), (11, 3, 0.0), (11, 4, 0.0), (6, 5, 0.1)], 500, bruit=0.28, biais=(0.30, 0.05, 0), creux=0.2,
          fourche=0.47, fut=dict(cotes=16, cannelures=((2, 0.12, 0.03), (5, 0.08, 0.03)), tour=1.2, bosses=0.05), bosses=0.08, par=3, garde=0.85, bas=2.3, ciel=0.35, dehors=0.5)
    racines(b, 'ecorce1', rng, 7, 0.40, (0.96, 0.96, 0.98), 1.3, 0.65, jeu=0.35)
    au_sol(b, rng, 34, 2.8, 'feuillu', 3, ((0.98, 0.62, 0.62), (1.0, 0.76, 0.66)))


def pommier_3(b, rng):
    """Un pommier de bord de mer, presque couché, une béquille d'os sous sa grosse branche ; des pommes jaunes et vertes."""
    tronc = spline(np.array([(0, 0, 0), (0.05, 0.4, 0.0), (0.22, 0.85, 0.02), (0.60, 1.25, 0.0)]), 10)
    bulles = [((-0.55, 2.55, 0.2), (0.95, 0.48, 0.85)), ((0.75, 3.25, 0.0), (1.20, 0.48, 1.05)), ((2.05, 2.75, 0.15), (1.10, 0.45, 0.95)), ((1.05, 2.35, 1.30), (1.0, 0.42, 0.75)), ((1.15, 2.45, -1.30), (1.0, 0.42, 0.75))]
    pose, noeuds = arbre(b, rng, tronc, bulles, 0.31, 'ecorce1', (0.98, 0.98, 1.0), ('feuillu', (2,), ((0.86, 0.95, 0.84), (0.80, 0.90, 0.80), (0.94, 0.98, 0.80)), (0.58, 0.84)), [(6, 0, 0.15), (8, 1, 0.1), (9, 2, 0.0), (8, 3, 0.0), (8, 4, 0.0)], 380, 0.18, 1.0, 0.36, bruit=0.34, biais=(0.25, 0.05, 0), creux=0.2,
          fourche=0.47, mini=0.014, fut=dict(cotes=14, cannelures=((2, 0.12, 0.06), (5, 0.08, 0.05)), tour=1.2, bosses=0.07, evase=(0.40, 0.5)), bosses=0.10, par=3, garde=0.8, bas=1.5, ciel=0.3, dehors=0.5)
    racines(b, 'ecorce1', rng, 6, 0.34, (0.98, 0.98, 1.0), 1.0, 0.42, jeu=0.35)
    h = np.array((1.72, 2.05, 0.10))
    tige(b, 'os', [h * (1.12, 0, 1) - UP * 0.05, h * (1.10, 0.5, 1) + (0.10, 0, 0), h], (0.060, 0.050, 0.042), 9, (0.96, 0.93, 0.86), rng)
    w = np.linspace(0, 6 * np.pi, 31)
    tube(b, 'corde', h + np.stack([np.cos(w) * 0.075, np.linspace(-0.05, 0.04, 31), np.sin(w) * 0.075], 1), 0.010, 5, tint=(0.80, 0.74, 0.62))
    fruits(b, rng, noeuds, bulles, 60, 0.055, ((0.84, 0.70, 0.24), (0.66, 0.72, 0.28), (0.86, 0.54, 0.24)), 1.35, (0.28, 0.44), dessous=(0.66, 0.70, 0.30))
    for q in autour(rng, 7, 0.9, 2.1):
        boule(b, 'glacis', q + (0.5, 0.050, 0), 0.052, tints(rng, (0.84, 0.70, 0.22), 0.1), 8, 5, 0.94)
    plantes(b, rng, autour(rng, 8, 0.5, 1.1), 6, (0.4, 0.7), vers_=(0.2, 0, 0))


def _tous(k):
    def faire(e):
        for nom, f in zip(OU, {1: (geant_1, mort_1, bouleau_1, erable_1, pommier_1), 2: (geant_2, mort_2, bouleau_2, erable_2, pommier_2), 3: (geant_3, mort_3, bouleau_3, erable_3, pommier_3)}[k]):
            poser(e, nom, f)
    return faire


CHOIX = {'numero': 127, 'element': "Le géant, l'arbre mort, le bouleau, l'érable, le pommier", 'boite': (60.0, 19.0, 14.0), 'choix': {
    1: {'titre': 'Les anciens des brumes', 'texte': "géant creux et moussu, bois tors, érable de sang, gui dans le pommier", 'fait': _tous(1)},
    2: {'titre': 'Les beaux arbres des bourgs', 'texte': "géant droit au dôme doré, bouleau pleureur, verger bien taillé", 'fait': _tous(2)},
    3: {'titre': 'Les couchés du large', 'texte': "grand pin rouge à la cime cassée, bois blanchi, feuilles d'argent", 'fait': _tous(3)}}}


def vue(nom, y, half, x=0.0, large=1.0, gens=((1.3, 1.3),), **k):
    return {'scene': 2, 'cap': 22, 'plongee': 3, 'look': [x, y, 0], 'half': half, 'lentille': 26, 'sans': [q for q in OU if q != nom], 'glisse': [-OU[nom], 0, 0], 'gens': [['villager', gx, gz, 34, 3, ''] for gx, gz in gens], 'large': large, **k}


def rang(dx, haut=9.6, demi=10.8):
    return [(820, [vue('geant', haut, demi, dx[0], 1.35, ((3.4, 3.4),)), vue('mort', 2.75, 3.15, dx[1], 0.72, ((1.55, 0.7),)), vue('bouleau', 4.05, 4.5, dx[2], 0.72)]),
            (640, [vue('erable', 3.5, 3.95, dx[3], 1.0), vue('pommier', 2.35, 2.75, dx[4], 1.0), vue('geant', 2.6, 3.4, 0.0, 1.0, ((3.0, 2.6),))])]


VUES = {'groupe_haut': 640, 'jeu': {'decor': 'campagne:giant', 'cap': 28, 'plongee': 4}, 'groupe': [('r0_0', 1.0)], 'rangs': rang((0.2, 0.0, 0.1, 0.0, 0.0))}
CHOIX['choix'][3]['vues'] = {'rangs': rang((1.2, 0.9, 1.2, 1.2, 0.7), 10.2, 11.5)}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
