"""124, la suite : le rocher 124.1 refait en plus réaliste, sculpté puis peint d'un seul tenant (roches.py). 3.7 m de large, 2.4 m de haut, 2.65 m de profond.
python e124_realiste.py <dossier> [choix] [brouillon]"""
import sys

from arbres import *  # noqa: F401,F403
from arbres import np, math  # noqa: F401
from atelier import IMAGES  # noqa: E402
import roches as R  # noqa: E402
from roches import bloc, reperes  # noqa: E402

M = Ch.M if hasattr(Ch, 'M') else __import__('matieres')
for k in (4, 5, 6):
    M.TILE['roche124_%d' % k] = (1.0, 1.0)
    M.PAINTS['roche124_%d' % k] = dict(rough=0.92, spec=0.22, bump=1.0)
    Ch.SOFT['roche124_%d' % k] = 0.35
Ch.SOFT.update(fleurs=0.22, herbe=0.30)
TAILLE = (3.62, 2.34, 2.62)                                                                    # la mousse en ajoute un peu
VITE = 'brouillon' in sys.argv


def frondes(bag, rng, points, taille=(0.45, 0.75), n=(6, 9), tint=(1.0, 1.0, 0.86)):
    """Des fougères : chaque fronde part du cœur, monte, puis retombe sous son poids. L'image « fleurs », case 0."""
    u0, u1, v0, v1 = 0.012, 0.238, 0.035, 0.492
    for q in np.asarray(points, float).reshape(-1, 3):
        L0 = rng.uniform(*taille)
        k = int(rng.integers(n[0], n[1] + 1))
        a0 = rng.uniform(0, 6.28)
        for i in range(k):
            a = a0 + i * 2 * np.pi / k + rng.normal(0, 0.22)
            L = L0 * rng.uniform(0.75, 1.1)
            out, side = np.array((math.cos(a), 0, math.sin(a))), np.array((-math.sin(a), 0, math.cos(a)))
            el = np.radians(np.linspace(rng.uniform(66, 80), rng.uniform(-28, 8), 6))
            step_ = L / 5
            p = np.cumsum(np.vstack([[0, 0], np.stack([np.cos(el[:-1]), np.sin(el[:-1])], 1) * step_]), 0)
            mid = q - UP * 0.03 + p[:, :1] * out + p[:, 1:] * UP
            w = L * 0.30
            tilt = rng.normal(0, 0.22)
            s = unit(side + UP * tilt)
            P = np.stack([mid - s * w, mid + s * w], 1)
            t = np.linspace(0, 1, 6)
            UV = np.stack([np.stack([np.full(6, u0), v1 - (v1 - v0) * t], 1), np.stack([np.full(6, u1), v1 - (v1 - v0) * t], 1)], 1)
            c = tints(rng, tint, 0.12, 0.02) * (0.66 + 0.40 * t)[:, None]
            C = np.repeat(np.clip(c, 0, 1)[:, None], 2, 1)
            nn = unit(np.stack([-np.sin(el), np.cos(el)], 1)[:, :1] * out + np.cos(el)[:, None] * UP + 0.35 * UP)
            N = np.repeat(nn[:, None], 2, 1)
            f = np.array([(2 * j, 2 * j + 1, 2 * j + 3, 2 * j, 2 * j + 3, 2 * j + 2) for j in range(5)]).reshape(-1, 3)
            bag.add('fleurs', P, f, UV, C.reshape(-1, 3), N.reshape(-1, 3))
    return bag


def pied(vol, rng, n, dehors=(0.02, 0.16), cote=None):
    """Des points au sol, tout contre la pierre : là où l'herbe pousse. cote : garder ceux qui sont de ce côté."""
    y0 = int(round((0.05 - vol['org'][1]) / vol['pas']))
    plan = vol['D'][:, y0]
    from scipy import ndimage
    d = ndimage.distance_transform_edt(plan > 0) * vol['pas']
    ii, kk = np.nonzero((d > dehors[0]) & (d < dehors[1]))
    pick = rng.integers(0, len(ii), n * 3)
    p = np.stack([vol['org'][0] + ii[pick] * vol['pas'], np.zeros(len(pick)), vol['org'][2] + kk[pick] * vol['pas']], 1)
    if cote is not None:
        p = p[p @ np.asarray(cote, float) > 0]
    return p[:n]


def dessus(vol, rng, n, seuil=0.75):
    """Des points sur la mousse du dessus."""
    D, M_ = vol['D'], vol['M']
    i, j, k = np.nonzero((np.abs(D[:, :-1]) < vol['pas']) & (D[:, :-1] < 0) & (D[:, 1:] > 0) & (M_[:, :-1] > seuil))
    y = vol['org'][1] + j * vol['pas']
    ok = y > 0.35
    i, j, k = i[ok], j[ok], k[ok]
    q = rng.integers(0, len(i), n)
    return vol['org'] + np.stack([i[q], j[q], k[q]], 1) * vol['pas']


def poser(e, k, fiche, graine):
    b = e.partie('rocher')
    return b, R.rocher_sculpte(b, 'roche124_%d' % k, R.ajuster(fiche, TAILLE), IMAGES, graine, 0.022 if VITE else 0.012, 9000 if VITE else 14000, 2048 if VITE else 4096)


def herbes(b, vol, rng, n=70, haut=(0.12, 0.34), tint=(0.74, 0.80, 0.60)):
    tufts(b, pied(vol, rng, n), haut, rng, tint=tint, wide=(0.8, 1.4))


def schiste_(e):
    """Le 124.1 refait : un banc de schiste noir penché, cassé en marches, des dalles tombées devant ; mousse, lichens et fougères."""
    rng = np.random.default_rng(3)
    lit = unit(np.array((0.46, 0.86, 0.20)))
    ax = reperes(lit, 12)
    blocs = [(*bloc(rng, (-0.30, 0.72, -0.12), (2.55, 1.75, 2.10), ax, 0.09, 6), 0.026),
             (*bloc(rng, (0.38, 1.18, -0.36), (1.65, 1.45, 1.60), ax, 0.09, 5), 0.022),
             (*bloc(rng, (-0.95, 0.42, 0.42), (1.25, 1.30, 1.35), ax, 0.10, 5), 0.022),
             (*bloc(rng, (0.75, 0.30, 0.55), (1.45, 0.75, 1.15), ax, 0.10, 4), 0.020)]
    for c, t, cap, penche in (((1.52, 0.17, 0.98), (1.00, 0.30, 0.72), 40, 0.28), ((0.52, 0.10, 1.36), (0.70, 0.22, 0.50), -25, -0.15), ((-1.52, 0.13, 1.02), (0.62, 0.30, 0.46), 70, 0.35), ((1.72, 0.12, 0.10), (0.46, 0.30, 0.42), 10, 0.3), ((-0.35, 0.05, 1.42), (0.30, 0.16, 0.26), 110, 0.2)):
        blocs.append((*bloc(rng, c, t, reperes((penche, 1.0, 0.18 * penche), cap), 0.12, 4), 0.014))
    F = []
    for q, (axis, d, w, prof, onde, part) in enumerate(((0, -0.46, 0.034, 0.45, 0.060, 0.62), (0, 0.80, 0.020, 0.26, 0.050, 0.42), (2, 0.40, 0.022, 0.30, 0.060, 0.40), (2, -0.62, 0.018, 0.25, 0.050, 0.40), (1, 0.62, 0.022, 0.30, 0.026, 0.52), (1, 1.12, 0.026, 0.32, 0.024, 0.60), (1, 0.20, 0.016, 0.22, 0.024, 0.45))):
        n = unit(ax[axis] + rng.normal(0, 0.10, 3))
        F.append((*n, d, w, prof, onde, part))
    fiche = dict(blocs=blocs, lit=lit, feuillets=(0.050, 0.75, 0.012, 0.22), feuille=0.017, terrasse=0.055, gauche=0.050, fentes=F,
                 usure=(1.5, 0.020, 0.0065, 0.009), mousse=dict(plat=1.05, creux=0.95, tache=0.75, seuil=0.58, epais=0.036, bas=0.18),
                 veines=((0.30, -0.45, 0.84, 0.30, 0.0085), (0.80, 0.50, -0.33, 0.25, 0.0050)))
    b, vol = poser(e, 4, fiche, 41)
    g = np.random.default_rng(8)
    herbes(b, vol, g)
    frondes(b, g, np.vstack([pied(vol, g, 5, (0.04, 0.22), (0.2, 0, 1)), pied(vol, g, 4, (0.04, 0.22), (-0.4, 0, -1))]), (0.42, 0.72))


def fendu(e):
    """Un gros bloc de gneiss que le gel a ouvert en deux : la fente est pleine de mousse, une fougère y pousse."""
    rng = np.random.default_rng(12)
    lit = unit(np.array((-0.22, 0.95, 0.24)))
    ax = reperes(lit, -20)
    blocs = [(*bloc(rng, (-0.62, 0.98, -0.02), (1.95, 2.60, 2.30), ax, 0.13, 8), 0.050),
             (*bloc(rng, (0.98, 0.74, 0.10), (1.35, 2.05, 2.00), ax, 0.13, 8), 0.050),
             (*bloc(rng, (0.30, 0.10, 0.95), (1.60, 0.65, 0.95), ax, 0.12, 5), 0.040)]
    for c, t, cap in (((1.60, 0.12, 1.12), (0.62, 0.42, 0.52), 30), ((-1.55, 0.12, 1.10), (0.70, 0.46, 0.55), -40), ((-0.55, 0.06, 1.45), (0.34, 0.24, 0.30), 80), ((1.95, 0.06, 0.45), (0.30, 0.22, 0.26), 10)):
        blocs.append((*bloc(rng, c, t, reperes((0.2, 1.0, 0.1), cap), 0.16, 6), 0.030))
    F = [(*unit(np.array((0.955, -0.16, 0.25))), 0.17, 0.105, 1.25, 0.045, 1.30), (*unit(ax[2] + 0.1), 0.35, 0.018, 0.30, 0.040, 0.55), (*unit(ax[1]), 0.72, 0.020, 0.30, 0.045, 0.62), (*unit(ax[0]), -0.95, 0.018, 0.26, 0.040, 0.55)]
    fiche = dict(blocs=blocs, lit=lit, feuillets=(0.16, 0.60, 0.05, 0.45), feuille=0.011, terrasse=0.060, gauche=0.045, fentes=F,
                 usure=(1.9, 0.026, 0.0080, 0.012), mousse=dict(plat=0.95, creux=1.05, tache=0.80, seuil=0.50, epais=0.038, bas=0.20),
                 veines=((0.55, 0.70, 0.45, 0.95, 0.0075), (-0.35, 0.80, 0.48, 0.55, 0.0045)),
                 reglages={1: 0.30, 2: 0.26, 3: 0.34, 4: 2.8, 6: 0.46, 9: 0.24, 12: 0.26, 20: 0.45, 21: 1.3})
    b, vol = poser(e, 5, fiche, 52)
    g = np.random.default_rng(9)
    herbes(b, vol, g, 75)
    frondes(b, g, np.vstack([pied(vol, g, 4, (0.04, 0.2), (0.3, 0, 1)), pied(vol, g, 3, (0.04, 0.2), (-0.3, 0, -1))]), (0.42, 0.70))
    frondes(b, g, ((0.20, 0.62, 0.92), (0.10, 1.35, 0.35)), (0.34, 0.46))
    d = dessus(vol, g, 14)
    tufts(b, d, (0.08, 0.20), g, tint=(0.80, 0.84, 0.58), wide=(0.8, 1.3))


def moussue(e):
    """Une grosse pierre ronde laissée par un glacier, que la forêt a presque avalée : la mousse coule, un petit houx y a pris racine."""
    rng = np.random.default_rng(23)
    lit = unit(np.array((0.18, 0.96, -0.20)))
    ax = reperes(lit, 35)
    blocs = [(*bloc(rng, (-0.22, 0.86, -0.06), (2.95, 2.75, 2.35), ax, 0.22, 16, (0.74, 0.92)), 0.120),
             (*bloc(rng, (1.28, 0.36, 0.52), (1.35, 1.10, 1.25), ax, 0.22, 11, (0.76, 0.94)), 0.075)]
    for c, t, cap in (((-1.50, 0.18, 0.95), (0.82, 0.60, 0.70), 20), ((0.45, 0.10, 1.40), (0.56, 0.38, 0.46), -30), ((1.72, 0.08, -0.55), (0.48, 0.34, 0.44), 60), ((-0.62, 0.05, 1.42), (0.30, 0.20, 0.26), 100)):
        blocs.append((*bloc(rng, c, t, reperes((0.15, 1.0, 0.1), cap), 0.2, 9, (0.76, 0.95)), 0.045))
    F = [(*unit(ax[0] + rng.normal(0, 0.1, 3)), 0.35, 0.022, 0.34, 0.060, 0.60), (*unit(ax[2] + rng.normal(0, 0.1, 3)), -0.25, 0.018, 0.28, 0.060, 0.55)]
    fiche = dict(blocs=blocs, lit=lit, feuillets=(0.30, 0.5, 0.10, 0.6), feuille=0.004, terrasse=0.030, gauche=0.070, fentes=F,
                 usure=(1.6, 0.040, 0.0100, 0.016), mousse=dict(plat=0.95, creux=0.70, tache=0.95, seuil=0.16, epais=0.050, bas=0.30),
                 reglages={1: 0.06, 2: 0.20, 3: 0.30, 4: 2.2, 6: 0.46, 9: 0.24, 12: 0.26, 18: 0.34, 20: 0.0, 21: 1.9})
    b, vol = poser(e, 6, fiche, 63)
    g = np.random.default_rng(10)
    herbes(b, vol, g, 75)
    frondes(b, g, np.vstack([pied(vol, g, 5, (0.04, 0.2), (0.2, 0, 1)), pied(vol, g, 4, (0.04, 0.2), (-0.2, 0, -1))]), (0.44, 0.78))
    d = dessus(vol, g, 26)
    tufts(b, d[:20], (0.07, 0.20), g, tint=(0.78, 0.84, 0.56), wide=(0.8, 1.3))
    frondes(b, g, d[20:23], (0.26, 0.38))


CHOIX = {'numero': 124, 'element': "Le rocher", 'suite': "Le rocher 124.1 refait, plus réaliste : trois versions", 'boite': (3.7, 2.4, 2.65), 'choix': {
    4: {'titre': 'Le banc de schiste', 'texte': "le 124.1 refait : couches cassées en marches, dalles tombées, lichens et mousse", 'fait': schiste_},
    5: {'titre': 'Le bloc fendu', 'texte': "le gel l'a ouvert en deux, mousse et fougères dans la fente", 'fait': fendu},
    6: {'titre': 'La pierre moussue', 'texte': "ronde et usée, presque avalée par la mousse de la forêt", 'fait': moussue}}}
VUES = {'jeu': {'decor': 'arbre:rock', 'cap': 28, 'plongee': 8}, 'groupe': [('r0_0', 1.0)], 'rangs': [
    (760, [{'scene': 2, 'cap': 20, 'plongee': 8, 'look': [0.30, 1.10, 0], 'half': 1.55, 'lentille': 26, 'gens': [['villager', 2.45, 0.75, 10, 3, '']], 'large': 1.35},
           {'scene': 2, 'cap': -18, 'plongee': 14, 'look': [0.05, 1.05, 0.6], 'half': 0.62, 'lentille': 26, 'large': 0.95}]),
    (560, [{'scene': 2, 'cap': 100, 'plongee': 8, 'look': [0.0, 1.08, 0], 'half': 1.55, 'lentille': 26, 'gens': [], 'large': 1.0},
           {'scene': 2, 'cap': 152, 'plongee': 8, 'look': [0.0, 1.08, 0], 'half': 1.55, 'lentille': 26, 'gens': [], 'large': 1.0},
           {'scene': 2, 'cap': 262, 'plongee': 8, 'look': [0.0, 1.08, 0], 'half': 1.55, 'lentille': 26, 'gens': [], 'large': 1.0}])]}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
