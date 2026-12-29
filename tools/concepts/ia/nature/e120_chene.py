"""120. Le chêne, l'arbre le plus commun de l'île : 7 m de haut, le tronc au centre (rayon 0.45 au pied), des feuilles à partir de 2 m.
Le vert, le jaune et le roux d'automne sont le même arbre, teinté par le jeu. python e120_chene.py <dossier> [choix] [brouillon]"""
import sys

from arbres import *  # noqa: F401,F403
from arbres import np, math  # noqa: F401


def brumes(e):
    """Un vieux chêne tors : le tronc se tord, de grosses branches basses portent des nuages de feuilles séparés, la mousse et le lichen pendent."""
    b, rng = e.partie('arbre'), e.rng
    tronc = spline(np.array([(0, 0, 0), (0.12, 0.7, 0.05), (-0.12, 1.5, 0.10), (0.20, 2.3, -0.08), (0.02, 3.2, -0.20)]), 14)
    bulles = [((-2.45, 3.65, 0.55), (1.45, 0.66, 1.25)), ((2.45, 4.10, 0.10), (1.45, 0.66, 1.20)), ((0.20, 6.35, -0.20), (1.75, 0.72, 1.50)), ((-1.75, 5.25, -0.95), (1.30, 0.60, 1.15)),
              ((1.55, 5.45, 0.95), (1.25, 0.58, 1.10)), ((0.35, 4.00, 2.45), (1.05, 0.50, 0.90)), ((0.50, 4.35, -2.40), (1.20, 0.58, 1.00))]
    branches = [np.array([tronc[k], tronc[k] + (np.array(c[0]) - tronc[k]) * 0.40 + (0, u, 0), tronc[k] + (np.array(c[0]) - tronc[k]) * 0.75 + (0, u * 0.3 - 0.25, 0), np.array(c[0]) - (0, c[1][1] * 0.65, 0)]) for k, c, u in
                ((7, bulles[0], -0.25), (8, bulles[1], -0.30), (13, bulles[2], 0.1), (12, bulles[3], 0.10), (11, bulles[4], -0.1), (9, bulles[5], -0.1), (10, bulles[6], -0.1))]
    N_, P_ = pousser(rng, couronne(rng, bulles, 560, 0.35), [tronc] + [spline(q + rng.normal(0, 0.13, q.shape) * ((0,), (1,), (1,), (0.3,)), 14) for q in branches], 0.22, 1.2, 0.46, bruit=0.36, inertie=0.5)
    r, _ = epaisseurs(P_, 0.40)
    ecorce = (0.84, 0.88, 0.90)
    pose = bois(b, 'ecorce1', N_, P_, r, rng, ecorce, 0.020, tronc=dict(cotes=20, cannelures=((3, 0.15, 0.05), (5, 0.12, 0.04), (8, 0.05, 0.02)), tour=2.6, bosses=0.05, evase=(0.45, 1.0)), bosses=0.09)
    pied = racines(b, 'ecorce1', rng, 7, 0.46, ecorce, 1.35, 0.85, jeu=0.30)
    feuiller(b, 'chenaie', N_, P_, r, bulles, rng, ((0.78, 0.92, 0.86), (0.70, 0.86, 0.82), (0.88, 0.97, 0.82)), taille=(0.82, 1.12), par=3, dehors=0.75, ciel=0.25, garde=0.8, bas=2.7)
    for x in pied:
        mousse_sur(b, x, rng, 0.15, rng.uniform(0.75, 0.95), 1.25, epais=0.02)
    mousse_sur(b, pose[0], rng, 0.12, 0.62, 0.75, vers_=(0.0, 0.0, 1.0), epais=0.03)
    mousse_sur(b, pose[0], rng, 0.30, 0.85, 0.60, vers_=(-1.0, 0.0, -0.2), epais=0.03)
    for x in sorted(pose[1:], key=lambda x: -x[1].max())[:12]:
        mousse_sur(b, x, rng, 0.18, 0.95, 1.30, epais=0.025)
    barbes(b, pose[1:], rng, 64, (0.40, 1.00), ((1.0, 1.0, 0.98), (0.90, 0.95, 0.90)), (0, 0, 0, 1), haut=2.7, large=0.7)


def bourgs(e):
    """Le grand chêne des places : un fût droit, un dôme plein et rond, du lierre d'un côté."""
    b, rng = e.partie('arbre'), e.rng
    tronc = spline(np.array([(0, 0, 0), (0.02, 1.0, 0.01), (-0.03, 2.2, 0.03), (0.04, 3.4, 0.0), (0.0, 4.6, 0.0)]), 14)
    bulles = [((0, 4.75, 0), (3.05, 2.35, 3.05))]
    N_, P_ = pousser(rng, couronne(rng, bulles, 900, 0.62), [tronc], 0.24, 2.4, 0.50, bruit=0.14, inertie=0.65, biais=(0, 0.06, 0))
    r, _ = epaisseurs(P_, 0.38, 0.50)
    ecorce = (1.0, 0.95, 0.88)
    touffes = [((0, 5.9, 0), (1.9, 1.2, 1.9))] + [((2.0 * math.cos(a), 4.6 + 0.45 * math.sin(3 * a + 1), 2.0 * math.sin(a)), (1.35, 1.15, 1.35)) for a in np.linspace(0, 2 * np.pi, 7, endpoint=False)] + \
              [((1.9 * math.cos(a), 3.35, 1.9 * math.sin(a)), (1.2, 0.8, 1.2)) for a in np.linspace(0.4, 0.4 + 2 * np.pi, 6, endpoint=False)]
    pose = bois(b, 'ecorce1', N_, P_, r, rng, ecorce, 0.022, tronc=dict(cotes=18, cannelures=((5, 0.09, 0.02), (9, 0.035, 0.015)), tour=0.35, bosses=0.03, evase=(0.50, 1.1)), bosses=0.05)
    racines(b, 'ecorce1', rng, 6, 0.44, ecorce, 0.80, 0.70)
    feuiller(b, 'chenaie', N_, P_, r, touffes, rng, ((1.0, 1.0, 0.92), (0.94, 0.98, 0.84), (1.0, 0.96, 0.78)), taille=(0.90, 1.25), par=3, dehors=0.9, ciel=0.15, garde=0.75, bas=1.9, moelle=0.65)
    for haut, cote in ((3.3, (0.45, 0, 0.85)), (2.4, (-0.80, 0, 0.5)), (2.9, (0.95, 0, -0.1)), (1.6, (-0.3, 0, -0.9))):
        lierre_haut(b, pose[0], rng, haut, cote, (0.94, 1.0, 0.88))


def falaises(e):
    """Le chêne des falaises : couché par le vent du large, des plateaux de feuilles qui filent tous du même côté, l'écorce blanchie par le sel."""
    b, rng = e.partie('arbre'), e.rng
    tronc = spline(np.array([(0, 0, 0), (0.06, 0.7, 0.0), (0.30, 1.5, 0.06), (0.82, 2.3, -0.04), (1.50, 3.0, 0.0)]), 14)
    bulles = [((0.45, 4.85, 0.15), (1.35, 0.42, 1.15)), ((1.95, 5.65, 0.10), (1.75, 0.42, 1.30)), ((3.55, 4.95, -0.20), (1.45, 0.36, 1.10)), ((2.65, 4.00, 1.45), (1.50, 0.36, 0.90)), ((2.75, 6.45, -0.45), (1.40, 0.36, 0.95)),
              ((2.45, 4.20, -1.55), (1.45, 0.36, 0.90)), ((-0.45, 3.70, 0.45), (0.80, 0.30, 0.70))]
    branches = [np.array([tronc[k], tronc[k] + (np.array(c[0]) - tronc[k]) * 0.42 + g, tronc[k] + (np.array(c[0]) - tronc[k]) * 0.78 + np.array(g) * 0.5, np.array(c[0]) - (0, c[1][1] * 0.7, 0)]) for k, c, g in
                ((10, bulles[0], (-0.50, 0.15, 0)), (12, bulles[1], (-0.55, 0.25, 0)), (13, bulles[2], (-0.2, 0.30, 0)), (11, bulles[3], (-0.25, 0.10, 0.1)), (13, bulles[4], (-0.50, 0.2, 0)), (12, bulles[5], (-0.25, 0.10, -0.1)), (7, bulles[6], (-0.2, 0.1, 0)))]
    N_, P_ = pousser(rng, couronne(rng, bulles, 480, 0.2), [tronc] + [spline(q + rng.normal(0, 0.09, q.shape) * ((0,), (1,), (1,), (0.3,)), 14) for q in branches], 0.22, 1.2, 0.46, bruit=0.28, inertie=0.55, biais=(0.35, 0.05, 0))
    r, _ = epaisseurs(P_, 0.37, 0.50)
    ecorce = (1.0, 1.0, 1.0)
    pose = bois(b, 'ecorce1', N_, P_, r, rng, ecorce, 0.020, tronc=dict(cotes=18, cannelures=((2, 0.13, 0.03), (4, 0.12, 0.05), (7, 0.05, 0.02)), tour=1.5, bosses=0.05, evase=(0.45, 0.9)), bosses=0.09)
    racines(b, 'ecorce1', rng, 7, 0.44, ecorce, 1.5, 0.75, cap0=0.3, jeu=0.35)
    feuiller(b, 'feuillu', N_, P_, r, bulles, rng, ((0.96, 0.98, 0.94), (0.88, 0.94, 0.92), (1.0, 1.0, 0.94)), cases=(0,), taille=(0.80, 1.10), par=3, dehors=0.5, ciel=0.40, garde=0.8, bas=2.6)


CHOIX = {'numero': 120, 'element': "Le chêne", 'boite': (6.5, 7.1, 6.5), 'choix': {
    1: {'titre': 'Le vieux des brumes', 'texte': "tronc tors, touffes en nuages, mousse et barbes de lichen", 'fait': brumes},
    2: {'titre': 'Le chêne des places', 'texte': "fût droit, grand dôme plein, lierre qui grimpe", 'fait': bourgs},
    3: {'titre': 'Le couché du vent', 'texte': "couronne en drapeau, écorce blanchie, feuillage argenté", 'fait': falaises}}}

GENS = [['villager', 1.6, 1.3, 40, 3, '']]


def rang(x=0.35, y=3.75, bas=0.2):
    """La vue de tous les jours, le pied de près, puis l'automne de l'autre côté. x : le milieu de la couronne."""
    c, s = math.cos(math.radians(24)), math.sin(math.radians(24))
    return [(900, [{'scene': 2, 'cap': 24, 'plongee': 3, 'look': [x * c * c, y, -x * c * s], 'half': 4.15, 'lentille': 26, 'gens': GENS, 'large': 1.35},
                   {'scene': 2, 'cap': -58, 'plongee': 2, 'look': [bas, 1.75, 0], 'half': 1.95, 'lentille': 30, 'large': 1.0},
                   {'scene': 2, 'cap': 150, 'plongee': 3, 'look': [x, y, 0], 'half': 4.15, 'lentille': 26, 'teintes': {'chenaie': [1.75, 0.80, 0.42], 'feuillu': [1.45, 0.74, 0.42]}, 'large': 0.95}])]


VUES = {'groupe_haut': 640, 'jeu': {'decor': 'arbre:oak', 'cap': 28, 'plongee': 6}, 'groupe': [('r0_0', 1.0)], 'rangs': rang()}
CHOIX['choix'][3]['vues'] = {'rangs': rang(1.6, 3.6, 0.5)}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
