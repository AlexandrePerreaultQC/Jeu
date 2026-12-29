"""121. Le sapin, l'arbre des forêts et des hauteurs : 9 m, le tronc au centre (rayon 0.38). python e121_sapin.py <dossier> [choix] [brouillon]"""
import sys

from arbres import *  # noqa: F401,F403
from arbres import np, math  # noqa: F401


def epicea(e):
    """Un épicéa sombre et maigre : des étages irréguliers qui pleurent, des trous, des branches mortes, du lichen."""
    b, rng = e.partie('arbre'), e.rng
    axe = spline(np.array([(0, 0, 0), (0.06, 2.2, 0.04), (-0.05, 4.6, -0.03), (0.06, 6.8, 0.05), (0.26, 8.75, 0.02)]), 40)
    ecorce = (0.80, 0.84, 0.90)
    tronc, lignes = resineux(b, rng, axe, 0.34, 2.05, 1.9, 22, 7, ecorce, ((0.88, 1.0, 1.0), (0.80, 0.96, 1.0), (0.96, 1.0, 0.96)), 1, 0.85, (0.30, -0.28), 0.50, 0.16, 0.66, 0.08, 0.80, 0.24, 0.50, sombre=(0.66, 1.15), sec=9, petits=2)
    pied = racines(b, 'ecorce2', rng, 6, 0.38, ecorce, 1.05, 0.60)
    for x in pied:
        mousse_sur(b, x, rng, 0.2, 0.92, 1.2, epais=0.02)
    mousse_sur(b, tronc, rng, 0.01, 0.24, 0.8, vers_=(0.1, 0, 1.0), epais=0.02)
    barbes(b, lignes, rng, 60, (0.30, 0.80), ((1.0, 1.0, 0.98), (0.90, 0.96, 0.92)), (0,), haut=1.4, large=0.6)


def sapin(e):
    """Un beau sapin plein, régulier, les pointes claires, des cônes dressés près de la cime."""
    b, rng = e.partie('arbre'), e.rng
    axe = spline(np.array([(0, 0, 0), (0.02, 3.0, 0.01), (-0.02, 6.0, 0.0), (0.0, 8.8, 0.0)]), 40)
    ecorce = (0.98, 0.93, 0.88)
    tronc, lignes = resineux(b, rng, axe, 0.33, 2.30, 1.05, 20, 8, ecorce, ((1.0, 1.0, 0.90), (0.94, 1.0, 0.88), (1.0, 0.98, 0.82)), 0, 0.80, (0.50, -0.05), 0.42, 0.26, 0.72, 0.0, 0.0, 0.07, 0.62, sombre=(0.52, 1.25), petits=3)
    racines(b, 'ecorce2', rng, 6, 0.36, ecorce, 0.75, 0.55)
    for P, r in lignes:
        if P[0, 1] > 5.6 and rng.random() < 0.55:
            for x in (2, 3)[:1 + int(rng.random() < 0.5)]:
                cone(b, P[x] - UP * 0.01, (0, 1, 0), 0.19, tints(rng, (0.98, 0.76, 0.56), 0.08), rng, gros=0.42)


def pin(e):
    """Un pin de la côte : le tronc rouge et nu, tordu par le vent, des plateaux d'aiguilles tout en haut."""
    b, rng = e.partie('arbre'), e.rng
    tronc = spline(np.array([(0, 0, 0), (0.06, 1.4, 0.02), (0.36, 3.0, -0.04), (0.42, 4.6, 0.06), (0.92, 6.0, 0.0), (1.05, 7.3, -0.05)]), 26)
    bulles = [((0.95, 8.35, 0.0), (1.65, 0.48, 1.45)), ((2.75, 7.10, 0.45), (1.35, 0.42, 1.10)), ((-0.85, 6.85, 0.30), (1.35, 0.42, 1.10)), ((1.45, 6.35, -1.70), (1.20, 0.38, 0.95)), ((0.75, 6.10, 1.85), (1.10, 0.36, 0.90)),
              ((2.35, 5.25, -0.55), (0.90, 0.32, 0.75))]
    branches = [np.array([tronc[k], tronc[k] + (np.array(c[0]) - tronc[k]) * 0.45 + (0, u, 0), np.array(c[0]) - (0, c[1][1] * 0.9, 0)]) for k, c, u in
                ((25, bulles[0], 0.0), (22, bulles[1], -0.20), (21, bulles[2], -0.15), (20, bulles[3], -0.15), (19, bulles[4], -0.10), (16, bulles[5], -0.10))]
    N_, P_ = pousser(rng, couronne(rng, bulles, 460, 0.2), [tronc] + [spline(q + rng.normal(0, 0.10, q.shape) * ((0,), (1,), (0.3,)), 12) for q in branches], 0.24, 1.2, 0.50, bruit=0.30, inertie=0.5)
    r, _ = epaisseurs(P_, 0.34, 0.56)
    r[N_[:, 1] < 4.4] = np.maximum(r[N_[:, 1] < 4.4], 0.25)
    pose = bois(b, 'ecorce2', N_, P_, r, rng, (1.0, 0.90, 0.80), 0.020, tronc=dict(cotes=14, cannelures=((3, 0.07, 0.02), (5, 0.05, 0.02)), tour=0.6, bosses=0.03, evase=(0.40, 0.9)), bosses=0.06)
    racines(b, 'ecorce2', rng, 6, 0.40, (0.94, 0.88, 0.82), 1.35, 0.60, jeu=0.35)
    for k in range(7):                                                                                                 # des chicots de branches mortes
        y, a = rng.uniform(1.9, 5.0), rng.uniform(0, 6.28)
        o = np.array([np.interp(y, tronc[:, 1], tronc[:, q]) for q in range(3)])
        d = np.array((math.cos(a), rng.uniform(-0.1, 0.35), math.sin(a)))
        L = rng.uniform(0.40, 1.0)
        tige(b, 'ecorce2', [o, o + d * L * 0.6, o + d * L + UP * rng.uniform(-0.1, 0.1)], (0.055, 0.035, 0.012), 6, (0.80, 0.80, 0.82), rng)
    feuiller(b, 'aiguille', N_, P_, r, bulles, rng, ((1.0, 1.0, 0.92), (0.92, 1.0, 0.92), (0.98, 0.96, 0.82)), cases=(2,), taille=(0.85, 1.15), par=4, dehors=0.45, ciel=0.75, garde=0.8, bas=4.6, ouvert=0.6, sortent=0.55)
    for x in pose[3:18:2]:
        q = x[0][-1]
        cone(b, q, (rng.normal(0, 0.3), -1, rng.normal(0, 0.3)), 0.17, (0.95, 0.72, 0.52), rng, gros=0.5)


CHOIX = {'numero': 121, 'element': "Le sapin", 'boite': (4.6, 9.0, 4.6), 'choix': {
    1: {'titre': "L'épicéa des brumes", 'texte': "étages qui pleurent, bois mort, lichen gris", 'fait': epicea},
    2: {'titre': 'Le sapin des bourgs', 'texte': "plein et régulier, pointes claires, cônes dressés", 'fait': sapin},
    3: {'titre': 'Le pin de la côte', 'texte': "tronc rouge et nu, plateaux d'aiguilles tournés par le vent", 'fait': pin}}}

GENS = [['villager', 1.7, 1.5, 40, 3, '']]


def rang(x=0.0, haut=6.9, pres=0.95):
    return [(960, [{'scene': 2, 'cap': 24, 'plongee': 3, 'look': [x, 4.55, 0], 'half': 4.95, 'lentille': 26, 'gens': GENS, 'large': 1.0},
                   {'scene': 2, 'cap': -40, 'plongee': 2, 'look': [x * 0.3, 1.9, 0], 'half': 2.1, 'lentille': 30, 'large': 0.9},
                   {'scene': 2, 'cap': 60, 'plongee': 1, 'look': [x * pres, haut, 0], 'half': 1.9, 'lentille': 26, 'large': 0.9}])]


VUES = {'groupe_haut': 760, 'jeu': {'decor': 'arbre:pine', 'cap': 28, 'plongee': 6}, 'groupe': [('r0_0', 1.0)], 'rangs': rang()}
CHOIX['choix'][3]['vues'] = {'rangs': rang(0.9, 6.9)}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
