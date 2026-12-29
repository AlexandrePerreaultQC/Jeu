"""123. Le buisson où l'on se cache : 3.4 m de large, 2.2 m de haut, plein au milieu. python e123_buisson.py <dossier> [choix] [brouillon]"""
import sys

from arbres import *  # noqa: F401,F403
from arbres import np, math  # noqa: F401

Ch.SOFT.update(feuillu=0.62, broussaille=0.62, baies=0.35, gazon=0.55, fleurs=0.5)                                          # un buisson est petit : le jour entre partout


def dedans(b, rng, bulles, mat, n, teinte_, case, taille, creux=0.62):
    """Une première couche de feuilles, à l'ombre, qui bouche les trous de celle du dehors."""
    petites = [(c, np.asarray(a, float) * 0.86) for c, a, *_ in bulles]
    buissonner(b, mat, rng, petites, n, (teinte_,), (case,), taille, creux, monte=0.35, sortent=0.10, spread=0.06)


def houx(e):
    """Du houx sombre à baies rouges, des ronces qui s'en échappent et retombent."""
    b, rng = e.partie('buisson'), e.rng
    bulles = [((0.05, 1.05, 0.0), (1.05, 1.02, 1.00)), ((-0.85, 0.72, 0.35), (0.72, 0.72, 0.70)), ((0.85, 0.80, 0.25), (0.72, 0.78, 0.68)), ((0.10, 0.62, -0.90), (0.80, 0.66, 0.65)), ((0.15, 0.55, 0.95), (0.70, 0.58, 0.60))]
    coeur(b, rng, bulles, (0.40, 0.46, 0.38))
    dedans(b, rng, bulles, 'feuillu', 230, (0.52, 0.58, 0.46), 0, (0.52, 0.72))
    cepee(b, 'ecorce1', rng, bulles, 12, 0.045, (0.80, 0.82, 0.86))
    buissonner(b, 'feuillu', rng, bulles, 520, ((0.86, 0.92, 0.72), (0.74, 0.82, 0.66), (0.98, 0.98, 0.72)), (0,), (0.46, 0.68), monte=0.45, sortent=0.25)
    buissonner(b, 'baies', rng, bulles, 46, ((1.0, 1.0, 1.0),), (0,), (0.40, 0.56), 0.92, 0.35, sors=0.10, spread=0.05, hue=0.0, sortent=0.0)
    for k in range(9):                                                                                                       # les ronces
        a = k * 0.70 + rng.uniform(-0.2, 0.2)
        d = np.array((math.cos(a), 0, math.sin(a)))
        L = rng.uniform(1.45, 1.95)
        P = spline(np.array([d * 0.55 + UP * 0.75, d * 1.05 + UP * rng.uniform(1.25, 1.75), d * (L - 0.15) + UP * rng.uniform(0.60, 0.95), d * (L + 0.08) + UP * 0.03]), 10)
        tige(b, 'lisse', P, np.linspace(0.014, 0.006, 10), 4, (0.52, 0.26, 0.24), rng, bout=False)
        q = P[2:].repeat(3, 0)
        habiller(b, 'broussaille', q, np.broadcast_to(d, q.shape), [((0, 0.6, 0), (1, 1, 1))], rng, ((0.95, 0.95, 0.90), (0.82, 0.90, 0.80)), (2,), (0.28, 0.40), ciel=0.1, sortent=0.6)
    plantes(b, rng, autour(rng, 13, 1.15, 1.65), 0, (0.42, 0.68), (0.88, 0.95, 0.85))


def haie(e):
    """La haie du bourg : une boule ronde et pleine, des fleurs blanches et roses, des marguerites au pied."""
    b, rng = e.partie('buisson'), e.rng
    bulles = [((0.0, 1.10, 0.0), (1.20, 1.05, 1.15)), ((-0.72, 0.85, 0.42), (0.80, 0.80, 0.78)), ((0.75, 0.88, 0.40), (0.80, 0.82, 0.78)), ((0.0, 0.80, -0.80), (0.95, 0.78, 0.72)), ((0.02, 0.72, 0.92), (0.80, 0.70, 0.62))]
    coeur(b, rng, bulles, (0.46, 0.52, 0.36))
    dedans(b, rng, bulles, 'broussaille', 170, (0.60, 0.68, 0.56), 3, (0.52, 0.72))
    cepee(b, 'ecorce1', rng, bulles, 14, 0.036, (0.95, 0.88, 0.80), 0.45)
    buissonner(b, 'broussaille', rng, bulles, 470, ((0.92, 0.96, 0.90), (0.82, 0.90, 0.82), (0.98, 0.96, 0.84)), (3,), (0.48, 0.70), monte=0.45, sortent=0.22)
    buissonner(b, 'baies', rng, bulles, 105, ((1.0, 1.0, 1.0),), (1,), (0.46, 0.64), 0.94, 0.30, sors=0.12, spread=0.04, hue=0.0, sortent=0.0)
    plantes(b, rng, autour(rng, 14, 1.30, 1.70), (4, 4, 2), (0.40, 0.58))
    plantes(b, rng, autour(rng, 8, 1.35, 1.70), 5, (0.34, 0.50))


def argousier(e):
    """L'argousier des dunes : du bois gris et griffu, des feuilles d'argent, des grappes orange, tout penché par le vent."""
    b, rng = e.partie('buisson'), e.rng
    bulles = [((0.10, 1.15, 0.0), (0.95, 0.85, 0.90)), ((0.95, 1.35, 0.10), (0.72, 0.68, 0.68)), ((-0.72, 0.72, 0.30), (0.72, 0.62, 0.66)), ((0.75, 0.66, 0.72), (0.70, 0.55, 0.62)), ((0.30, 0.68, -0.85), (0.82, 0.60, 0.65)), ((-0.30, 0.60, 0.92), (0.58, 0.50, 0.50))]
    coeur(b, rng, bulles, (0.52, 0.54, 0.48), 0.60)
    dedans(b, rng, bulles, 'broussaille', 170, (0.66, 0.70, 0.68), 0, (0.52, 0.74))
    cepee(b, 'ecorce1', rng, bulles, 20, 0.055, (1.0, 1.0, 1.0), 0.55, 6)
    for k in range(9):                                                                                                       # du bois mort et blanchi sort du feuillage
        c, a = (np.asarray(x, float) for x in bulles[k % len(bulles)][:2])
        o = unit(rng.normal(size=3) * (1, 0.5, 1) + (0.35, 0.55, 0))
        P = [c + o * a * 0.70]
        d = unit(o + UP * 0.35)
        for _ in range(5):
            d = unit(d + np.array((0.12, 0.05, 0)) + rng.normal(0, 0.26, 3))
            P.append(P[-1] + d * 0.15)
        P = np.array(P)
        tige(b, 'bois', P, np.linspace(0.017, 0.004, 6), 5, (1.05, 1.03, 1.0), rng, bout=False)
        for i in (2, 3, 4):
            e_ = unit(d + rng.normal(0, 0.7, 3))
            tige(b, 'bois', [P[i], P[i] + e_ * 0.10, P[i] + e_ * 0.20 + rng.normal(0, 0.03, 3)], (0.008, 0.006, 0.002), 4, (1.05, 1.03, 1.0), rng, bout=False)
    buissonner(b, 'broussaille', rng, bulles, 450, ((0.94, 0.96, 0.94), (0.84, 0.90, 0.90), (0.94, 0.97, 0.88)), (0,), (0.50, 0.78), 0.74, dehors=0.5, monte=0.55, sortent=0.42)
    buissonner(b, 'baies', rng, bulles, 74, ((1.0, 1.0, 1.0),), (2,), (0.38, 0.54), 0.90, 0.30, sors=0.08, spread=0.05, hue=0.0, sortent=0.1)
    plantes(b, rng, autour(rng, 16, 1.10, 1.70), 6, (0.55, 0.92), vers_=(0.18, 0, 0))
    plantes(b, rng, autour(rng, 7, 1.30, 1.72), 7, (0.26, 0.36))


CHOIX = {'numero': 123, 'element': "Le buisson", 'boite': (3.4, 2.2, 3.4), 'choix': {
    1: {'titre': 'Le houx et les ronces', 'texte': "feuillage noir, baies rouges, ronces qui débordent, fougères au pied", 'fait': houx},
    2: {'titre': 'La haie fleurie', 'texte': "ronde et pleine, fleurs blanches et roses, marguerites au pied", 'fait': haie},
    3: {'titre': "L'argousier des dunes", 'texte': "bois gris et griffu, feuilles d'argent, grappes orange", 'fait': argousier}}}

VUES = {'jeu': {'decor': 'buisson', 'cap': 28, 'plongee': 8}, 'groupe': [('r0_0', 1.0)], 'rangs': [
    (720, [{'scene': 2, 'cap': 22, 'plongee': 7, 'look': [0.25, 1.10, 0], 'half': 1.42, 'lentille': 26, 'gens': [['villager', 1.95, 0.35, 10, 3, '']], 'large': 1.35},
           {'scene': 2, 'cap': -28, 'plongee': 10, 'look': [0.0, 1.15, 0.6], 'half': 0.72, 'lentille': 26, 'large': 0.85},
           {'scene': 2, 'cap': 158, 'plongee': 9, 'look': [0.0, 1.10, 0], 'half': 1.42, 'lentille': 26, 'gens': [['bandit', 0.55, 0.75, 150, 5, '']], 'large': 1.0}])]}
CHOIX['choix'][3]['vues'] = {'rangs': [(h, [{**p, 'scene': 3} for p in r]) for h, r in VUES['rangs']]}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
