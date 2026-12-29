"""122. Le palmier des plages : 6.6 m, le tronc penché, le pied au centre (rayon 0.38). python e122_palmier.py <dossier> [choix] [brouillon]"""
import sys

from arbres import *  # noqa: F401,F403
from arbres import np, math  # noqa: F401


def fourre(e):
    """Un palmier de montagne, qui supporte la neige : tronc habillé de crin brun, feuilles en éventail, jupe de feuilles mortes."""
    b, rng = e.partie('arbre'), e.rng
    axe = spline(np.array([(0, 0, 0), (0.05, 1.4, 0.0), (0.24, 2.9, 0.03), (0.42, 4.4, 0.0), (0.50, 5.15, 0.0)]), 16)
    brun = np.array((0.94, 0.82, 0.70))
    peau_ = tige(b, 'fourrure', axe, along((0.27, 0.23, 0.25, 0.28, 0.27, 0.20), 16), 12, brun, rng, ((3, 0.05, 0.03),), 0.07, evase=(0.35, 0.5))
    racines(b, 'ecorce1', rng, 7, 0.26, (1.0, 0.94, 0.86), 0.55, 0.30, cotes=6, gros=0.30)
    s, L = lengths(axe), lengths(axe)[-1]
    pied, sens, dehors, cc = [], [], [], []
    for k in range(330):                                                                                                 # le crin qui dépasse, et les moignons des vieilles feuilles
        y = L * (0.06 + 0.90 * k / 330)
        a = k * 2.39996 + rng.normal(0, 0.2)
        c_ = np.array([np.interp(y, s, axe[:, q]) for q in range(3)])
        d = np.array((math.cos(a), 0, math.sin(a)))
        r = 0.21 + 0.03 * math.sin(3 * y / L)
        if k % 4 == 0:
            o = c_ + d * r * 0.92
            tige(b, 'stipe', [o, o + d * 0.06 + UP * 0.10, o + d * rng.uniform(0.09, 0.14) + UP * rng.uniform(0.19, 0.27)], (0.040, 0.030, 0.017), 5, tints(rng, (0.92, 0.82, 0.70), 0.10), rng)
        else:
            pied.append(c_ + d * r * 0.95 + UP * 0.10)
            sens.append(d * 0.45 - UP)
            dehors.append(d)
            cc.append(tints(rng, brun, 0.10, 0.015))
    dehors = np.array(dehors)
    cartes(b, 'poils', pied, sens, np.cross(dehors, UP), rng.uniform(0.28, 0.44, len(pied)), (0, 1, 2, 3), np.clip(cc, 0, 1), rng, dehors + UP * 0.4)
    cime = axe[-1]
    for k in range(17):                                                                                                  # la jupe morte
        a = k * 2.39996
        P = arc_de_palme(cime - UP * rng.uniform(0.10, 0.55), a, rng.uniform(-0.75, -0.25), rng.uniform(0.45, 0.62), 1.0, 4, depart=0.16)
        d = np.array((math.cos(a), 0, math.sin(a)))
        feuille_en_eventail(b, rng, P, rng.uniform(0.50, 0.66), d + UP * 0.3, tints(rng, (1.0, 0.72, 0.64), 0.08, 0.02), 0.45, 0.34, 0.012, bois_tint=(0.60, 0.46, 0.30))
    for k in range(34):
        t = k / 33
        a = k * 2.39996 + 0.4
        up = -0.18 + 1.52 * t ** 0.85
        P = arc_de_palme(cime + UP * 0.08 * t, a, up, 0.72 + 0.32 * math.sin(math.pi * min(t + 0.25, 1)), 0.55 - 0.3 * t, 5, depart=0.10)
        d = np.array((math.cos(a), 0, math.sin(a)))
        feuille_en_eventail(b, rng, P, 0.74 - 0.18 * t ** 2, UP * (0.55 + 0.4 * (1 - t)) + d * (0.75 - 1.3 * t), tints(rng, (0.84, 0.95, 0.90), 0.08, 0.02), 0.22, 0.16)


def dattier(e):
    """Le dattier : un fût à losanges, une grande gerbe de palmes pleines, des régimes de dattes dorées."""
    b, rng = e.partie('arbre'), e.rng
    axe = spline(np.array([(0, 0, 0), (0.02, 1.4, 0.0), (0.14, 2.8, 0.0), (0.30, 4.55, 0.0)]), 14)
    ecorce = np.array((0.98, 0.93, 0.86))
    s, L = lengths(axe), lengths(axe)[-1]
    ray = lambda y: 0.255 + 0.05 * math.exp(-(y / 0.35) ** 2) + 0.045 * max(0.0, (y / L - 0.80) / 0.20)
    tige(b, 'stipe', axe, np.array([ray(y) for y in s]), 14, ecorce * 0.84, rng, bosses=0.02)
    racines(b, 'stipe', rng, 9, 0.27, ecorce, 0.40, 0.22, cotes=5, gros=0.24)
    for k in range(196):                                                                                                 # les pétioles coupés, en losanges
        y = L * (0.05 + 0.94 * (k + 0.5) / 196)
        a = k * 2 * np.pi * (13 / 34) + 0.05 * rng.normal()
        c_ = np.array([np.interp(y, s, axe[:, q]) for q in range(3)])
        d, w = np.array((math.cos(a), 0, math.sin(a))), np.array((-math.sin(a), 0, math.cos(a)))
        r = ray(y)
        g = 1.0 + 0.35 * max(0.0, (y / L - 0.75) / 0.25)
        q = [c_ + d * r * 0.93 - UP * 0.075 * g, c_ + d * r * 0.95 + w * 0.074 * g, c_ + d * (r + 0.055 * g) + UP * 0.062 * g, c_ + d * r * 0.95 - w * 0.074 * g, c_ + d * r * 0.88 + UP * 0.085 * g]
        t = tints(rng, ecorce * (0.80 + 0.14 * g), 0.05, 0.012)
        Q = np.array(q)
        b.boxed('stipe', Q, [(0, 2, 1), (0, 3, 2), (1, 2, 4), (2, 3, 4)], t, 0.35, rng)
    cime = axe[-1]
    rub = Rubans('palmes', 4, 1)
    for k in range(44):
        t = k / 43                                                                                                       # 0 : les plus vieilles, qui retombent ; 1 : les jeunes, dressées
        a = k * 2.39996
        up = -0.35 + 1.80 * t ** 0.9
        lon = (2.55 + 0.45 * math.sin(math.pi * min(t * 1.1, 1))) * rng.uniform(0.94, 1.06) * (1 - 0.30 * max(t - 0.85, 0) / 0.15)
        P = arc_de_palme(cime + UP * 0.10 * t, a, up, lon, 1.30 + 0.35 * (1 - t) - 0.75 * max(t - 0.7, 0) / 0.3, 9, depart=0.16)
        palme(rub, b, P, 0.62 + 0.10 * (1 - t), 2 if t > 0.86 else 0, tints(rng, (0.90, 0.95, 0.86), 0.07, 0.02), rng.uniform(0.35, 0.60), (0.034, 0.008), rng=rng)
    for k in range(9):                                                                                                   # les mortes, contre le tronc
        P = arc_de_palme(cime - UP * 0.12, k * 2.39996 + 1.0, -0.65, 1.9 * rng.uniform(0.8, 1.1), 0.80, 7, depart=0.16)
        palme(rub, b, P, 0.55, 3, tints(rng, (1.0, 0.94, 0.86), 0.08), 0.85, (0.028, 0.008), (0.62, 0.48, 0.32), rng=rng)
    rub.dans(b)
    for k in range(5):                                                                                                   # les régimes
        a = k * 2 * np.pi / 5 + 0.6
        d = np.array((math.cos(a), 0, math.sin(a)))
        P = arc_de_palme(cime + UP * 0.02, a, 0.35, 0.85, 2.0, 6, depart=0.12)
        tige(b, 'lisse', P, np.linspace(0.020, 0.012, 6), 5, (1.0, 0.82, 0.44), rng, bout=False)
        for q in range(26):
            v = unit(rng.normal(0, 1, 3) * (1, 0.3, 1) - UP * 1.5)
            f = P[-1] + v * rng.uniform(0.18, 0.46)
            tige(b, 'lisse', [P[-1], (P[-1] + f) / 2 + d * 0.02, f], (0.006, 0.005, 0.004), 3, (1.0, 0.80, 0.42), rng, bout=False)
            for j in range(3):
                boule(b, 'lisse', P[-1] + (f - P[-1]) * (0.55 + 0.22 * j) + rng.normal(0, 0.018, 3), 0.026, tints(rng, (1.0, 0.76, 0.36), 0.10, 0.03), 5, 4, 1.45)


def cocotier(e):
    """Le cocotier du large : il plonge vers la mer puis se redresse, ses palmes déchirées filent sous le vent."""
    b, rng = e.partie('arbre'), e.rng
    axe = spline(np.array([(0, 0, 0), (0.18, 0.55, 0.0), (0.78, 1.75, 0.04), (1.42, 3.2, 0.0), (1.78, 4.6, -0.03), (1.92, 5.75, 0.0)]), 40)
    ecorce = np.array((0.96, 0.94, 0.92))
    s, L = lengths(axe), lengths(axe)[-1]
    r = 0.155 + 0.17 * np.exp(-(s / 0.42) ** 1.6) - 0.040 * s / L
    r = r * np.where(np.arange(40) % 2, 1.035, 0.985)
    tige(b, 'stipe', axe, r, 12, ecorce, rng, bosses=0.02)
    racines(b, 'stipe', rng, 14, 0.30, ecorce, 0.42, 0.20, cotes=5, gros=0.14)
    cime = axe[-1]
    rub = Rubans('palmes', 4, 1)
    vent = np.array((0.55, -0.05, 0.12))
    for k in range(27):
        t = k / 26
        a = k * 2.39996 + 0.9
        up = -0.40 + 1.62 * t ** 0.85
        lon = (2.35 + 0.55 * math.sin(math.pi * min(t * 1.05, 1))) * rng.uniform(0.88, 1.08)
        P = arc_de_palme(cime + UP * 0.08 * t, a, up, lon, 1.55 + 0.45 * (1 - t), 9, vent * (0.6 + 0.8 * (1 - t)), depart=0.12)
        palme(rub, b, P, 0.74, 1 if rng.random() < 0.75 else 0, tints(rng, (0.88, 0.94, 0.90), 0.08, 0.02), rng.uniform(0.45, 0.9), (0.034, 0.008), rng=rng)
    for k in range(4):
        P = arc_de_palme(cime - UP * 0.10, k * 1.7 + 0.4, -0.75, 1.7, 0.75, 7, vent * 0.4, depart=0.14)
        palme(rub, b, P, 0.62, 3, tints(rng, (1.0, 0.94, 0.86), 0.08), 0.9, (0.028, 0.008), (0.62, 0.48, 0.32), rng=rng)
    rub.dans(b)
    for k in range(9):                                                                                                   # les noix
        a = k * 2.39996
        q = cime + np.array((math.cos(a) * 0.23, -0.16 - 0.07 * (k % 3), math.sin(a) * 0.23))
        boule(b, 'lisse', q, 0.118, tints(rng, ((0.62, 0.70, 0.40), (0.74, 0.70, 0.44), (0.58, 0.46, 0.35))[k % 3], 0.08), 9, 7, 1.18, haut=None)
    for q, z in (((-0.75, 0.10, 0.85), 0.4), ((0.55, 0.10, 1.10), 1.9)):                                                    # deux tombées au pied
        boule(b, 'lisse', q, 0.115, (0.56, 0.44, 0.34), 9, 7, 1.15, unit((math.cos(z), 0.3, math.sin(z))))


CHOIX = {'numero': 122, 'element': "Le palmier", 'boite': (5.5, 6.6, 5.5), 'choix': {
    1: {'titre': 'Le palmier fourré', 'texte': "celui qui supporte la neige : crin brun, feuilles en éventail, jupe morte", 'fait': fourre},
    2: {'titre': 'Le dattier des ports', 'texte': "fût à losanges, gerbe de palmes pleines, régimes dorés", 'fait': dattier},
    3: {'titre': 'Le cocotier du large', 'texte': "il plonge puis se redresse, palmes déchirées par le vent", 'fait': cocotier}}}

GENS = [['villager', -1.3, 1.3, 20, 3, '']]


def rang(x=0.5, haut=5.3, pied=0.2, demi=1.75, gens=GENS):
    c, s = math.cos(math.radians(20)), math.sin(math.radians(20))
    return [(900, [{'scene': 3, 'cap': 20, 'plongee': 3, 'look': [x * c * c, 3.45, -x * c * s], 'half': 3.85, 'lentille': 26, 'gens': gens, 'large': 1.15},
                   {'scene': 3, 'cap': -35, 'plongee': 3, 'look': [pied, 1.55, 0], 'half': 1.75, 'lentille': 30, 'large': 0.8},
                   {'scene': 3, 'cap': 40, 'plongee': -6, 'look': [x, haut, 0], 'half': demi, 'lentille': 28, 'large': 1.05}])]


VUES = {'groupe_haut': 660, 'jeu': {'decor': 'arbre:palm', 'cap': 28, 'plongee': 6}, 'groupe': [('r0_0', 1.0)], 'rangs': rang()}
CHOIX['choix'][2]['vues'] = {'rangs': rang(0.3, 4.75, 0.1)}
CHOIX['choix'][3]['vues'] = {'rangs': rang(1.55, 5.7, 0.5, 1.85, [['villager', 1.7, 1.5, 0, 3, '']])}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
