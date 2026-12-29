"""124. Le rocher : 3.7 m de large, 2.4 m de haut, 2.65 m de profond ; on s'abrite derrière. python e124_rochers.py <dossier> [choix] [brouillon]"""
import sys

from arbres import *  # noqa: F401,F403
from arbres import np, math  # noqa: F401
from objets import coquille, etoile  # noqa: E402

Ch.SOFT.update(fleurs=0.5, tapis=0.6, lierre=0.5)


def des_brumes(e):
    """Un bloc de schiste noir, penché, couché par couches ; la mousse coule du dessus, les fougères tiennent son pied."""
    b, rng = e.partie('rocher'), e.rng
    lit = unit(np.array((0.42, 0.88, 0.16)))
    p, f = rocher(rng, (3.35, 2.75, 2.55), 13, 4, 0.020, (lit, 11, 0.085), ((1.0, 0.030), (0.30, 0.008)), 0.75, 0.42)
    p[:, 0] += 0.16 * p[:, 1]
    p[:, 1] *= 2.42 / p[:, 1].max()
    grand = poser_rocher(b, rng, p, f, (-0.10, 0, 0), 'schiste', (0.84, 0.83, 0.83), 0.18, 0, 0.08, (0.70, 0.68, 0.62), lit)
    tapisser(b, grand, rng, tint=(0.76, 0.80, 0.68), seuil=0.56, epais=0.060, tache=1.0, force=0.36, graine=4)
    for size, at, cap, n in (((1.35, 0.95, 1.05), (1.45, 0, 0.72), 30, 5), ((0.85, 0.50, 0.80), (0.70, 0, 1.28), 80, 4), ((0.95, 0.70, 0.80), (-1.55, 0, 0.82), -20, 5)):
        p, f = rocher(rng, size, 10, 3, 0.025, (lit, n, 0.04), ((0.9, 0.03),), 0.8, 0.40)
        petit = poser_rocher(b, rng, p, f, at, 'schiste', (0.82, 0.81, 0.81), 0.2, cap, 0.08, (0.70, 0.68, 0.62), lit)
        tapisser(b, petit, rng, tint=(0.76, 0.80, 0.68), seuil=0.60, epais=0.040, tache=0.6, force=0.42)
    sol = np.array([(-1.15, 0, 1.22), (-0.45, 0, 1.38), (1.95, 0, 0.25), (1.50, 0, -0.85), (-1.90, 0, 0.10), (-1.10, 0, -1.25), (0.50, 0, -1.40), (0.05, 0, 1.45), (1.05, 0, 1.40), (-1.75, 0, -0.65)])
    plantes(b, rng, sol + rng.normal(0, 0.06, sol.shape) * (1, 0, 1), 0, (0.45, 0.78), (0.88, 0.96, 0.84))
    plantes(b, rng, autour(rng, 7, 1.75, 1.95) * (1.05, 1, 0.78), 1, (0.26, 0.38))


def granit_(e):
    """Des boules de granit usées par les saisons, posées l'une contre l'autre, grands lichens orange, herbes et marguerites."""
    b, rng = e.partie('rocher'), e.rng
    def boule_(size, at, cap, n=13, dur=0.055, tint=(0.80, 0.79, 0.775)):
        p, f = rocher(rng, size, n, 4 if max(size) > 1.6 else 3, dur, None, ((1.3, 0.060), (0.45, 0.024), (0.18, 0.006)), 0.95, 0.42)
        p[:, 1] *= size[1] * 0.86 / p[:, 1].max()
        return poser_rocher(b, rng, p, f, at, 'granit', tint, 0.85, cap, 0.05, (0.82, 0.78, 0.70))
    grand = boule_((2.75, 2.78, 2.45), (-0.38, 0, -0.08), 12)
    second = boule_((1.85, 1.62, 1.75), (1.12, 0, 0.34), -34)
    tiers = boule_((1.15, 0.82, 1.00), (0.10, 0, 1.12), 70, 7)
    quart = boule_((0.62, 0.42, 0.56), (-1.32, 0, 1.05), 10, 6)
    tapisser(b, grand, rng, tint=(0.80, 0.82, 0.64), seuil=0.90, epais=0.03, tache=0.7, force=0.36, graine=11)
    tapisser(b, second, rng, tint=(0.80, 0.82, 0.64), seuil=0.88, epais=0.03, tache=0.6, force=0.36, graine=5)
    tapisser(b, tiers, rng, tint=(0.80, 0.82, 0.64), seuil=0.95, epais=0.02, tache=0.5, force=0.4)
    del quart
    sol = np.array([(-1.45, 0, 0.78), (-0.72, 0, 1.24), (0.78, 0, 1.24), (1.98, 0, 0.55), (1.62, 0, -0.62), (0.25, 0, -1.30), (-1.62, 0, -0.52), (-0.98, 0, 1.22), (1.42, 0, 1.18)])
    tufts(b, np.repeat(sol, 5, 0) + rng.normal(0, 0.13, (len(sol) * 5, 3)) * (1, 0, 1), (0.22, 0.42), rng, tint=(0.95, 0.96, 0.84))
    plantes(b, rng, sol[[0, 1, 3, 5, 7]] + rng.normal(0, 0.10, (5, 3)) * (1, 0, 1), 4, (0.36, 0.54))
    plantes(b, rng, sol[[2, 4, 6, 8]] + rng.normal(0, 0.10, (4, 3)) * (1, 0, 1), (4, 5), (0.34, 0.50))


def maree(e):
    """Des orgues de basalte brisées : la mer a laissé des algues, des balanes, des moules et une petite mare."""
    b, rng = e.partie('rocher'), e.rng
    r = 0.335
    pas = r * math.sqrt(3) * 1.015
    tetes = []
    for i in range(-4, 5):
        for j in range(-4, 5):
            x, z = pas * (i + j / 2), pas * j * math.sqrt(3) / 2
            d = math.hypot((x + 0.22) / 1.72, z / 1.18)
            if d > 1.0:
                continue
            h = float(np.interp(d + rng.normal(0, 0.06), (0, 0.25, 0.55, 0.80, 1.05), (2.32, 2.10, 1.42, 0.72, 0.30))) * rng.uniform(0.86, 1.05)
            h = min(max(h, 0.22), 2.38)
            lean = np.array((0.10 + 0.05 * x, 0, 0.05 * z)) * h
            foot, head = np.array((x, -0.12, z)), np.array((x, h, z)) + lean
            prism(b, foot, head, r, rng, tint=(0.62, 0.64, 0.68), cap='basalte', cap_tint=(0.72, 0.72, 0.73), slant=0.16, spin=math.pi / 6, bevel=0.028, rough=0.03)
            tetes.append((head, d))
    # deux tronçons tombés au pied
    for a, c, k in (((1.42, 0.22, 1.18), (2.02, 0.26, 0.52), 0.30), ((-1.70, 0.16, 0.98), (-1.12, 0.20, 1.32), 0.24)):
        prism(b, a, c, k, rng, tint=(0.60, 0.62, 0.66), cap='basalte', cap_tint=(0.70, 0.70, 0.71), slant=0.25, bevel=0.025, fond=True)
    bas = [(h, d) for h, d in tetes if h[1] < 1.05]
    for h, d in bas:                                                                                                          # les algues : une nappe sur les têtes basses, des lanières qui pendent
        n = rng.integers(3, 6)
        a0 = math.atan2(h[2], h[0])
        for _ in range(n):
            a = a0 + rng.uniform(-1.1, 1.1)
            o = h + np.array((math.cos(a), 0, math.sin(a))) * r * 0.92
            L = min(rng.uniform(0.28, 0.62), h[1] + 0.05)
            out = np.array((math.cos(a), 0, math.sin(a)))
            rameaux(b, 'lierre', [o + out * 0.05 - UP * L], [UP - out * 0.10], [out + UP * 0.2], [L * 1.05], [1], [tints(rng, ((0.86, 0.77, 0.56), (0.66, 0.72, 0.50), (0.80, 0.66, 0.49))[rng.integers(3)], 0.10)], [out + UP * 0.5], 2, 0.62, sombre=(0.9, 1.0))
        if rng.random() < 0.80:                                                                                              # une nappe mince, rongée, qui couvre une part de la tête
            a = np.linspace(0, 2 * np.pi, 25)
            R = r * np.clip(0.66 + 0.30 * wave(np.stack([np.cos(a), np.sin(a), 0 * a], 1) * 1.0 + h, 0.8, 3) + 0.12 * wave(np.stack([np.cos(a), np.sin(a), 0 * a], 1) + h, 0.25, 4), 0.2, 0.90)
            dec = np.array((math.cos(a0), 0, math.sin(a0))) * r * 0.12
            P = np.stack([h + dec * (1 - k) + np.stack([np.cos(a) * R * k, 0 * a + y, np.sin(a) * R * k], 1) for k, y in ((1.0, -0.022), (0.86, 0.020), (0.45, 0.030), (0.01, 0.026))])
            t = tints(rng, ((0.88, 0.80, 0.58), (0.66, 0.72, 0.52))[rng.integers(2)], 0.08)
            grid(b, 'tapis', P, P[..., (0, 2)] / 0.6, np.broadcast_to(t, P.shape), np.broadcast_to(UP, P.shape), True)
    for h, d in tetes:                                                                                                       # balanes : de petits cônes blancs, par bancs, à hauteur de marée
        if d < 0.40:
            continue
        for q in range(6):
            a = (q + 0.5) * math.pi / 3 + math.pi / 6
            out = np.array((math.cos(a), 0, math.sin(a)))
            if out @ np.array((h[0], 0, h[2])) < 0.1 or rng.random() < 0.35:
                continue
            side = np.array((-out[2], 0, out[0]))
            y0 = rng.uniform(0.16, max(0.18, min(h[1] - 0.10, 0.62)))
            for _ in range(rng.integers(9, 20)):
                y = np.clip(y0 + rng.normal(0, 0.075), 0.03, h[1] - 0.05)
                lean = np.array((0.10 + 0.05 * (h[0] / (1 + 0.05 * h[1])), 0, 0.05 * h[2])) * (h[1] - y)
                o = np.array((h[0], y, h[2])) - lean + out * (r * math.cos(math.pi / 6) + 0.001) + side * np.clip(rng.normal(0, 0.055), -0.14, 0.14)
                k = rng.uniform(0.008, 0.019)
                tournage(b, 'os', [(k, -0.004), (k * 0.72, k * 0.8), (k * 0.40, k * 1.05), (0.001, k * 0.80)], o, out, 6, tints(rng, (0.90, 0.89, 0.85), 0.08))
    for c0, n in (((1.05, 0.34, 0.98), 26), ((-1.20, 0.30, 0.92), 20), ((1.62, 0.28, -0.18), 18)):                              # moules, par paquets
        near = min(tetes, key=lambda q: abs(q[0][0] - c0[0]) + abs(q[0][2] - c0[2]))[0]
        out = unit(np.array((near[0], 0, near[2])))
        for _ in range(n):
            o = near + out * r * 0.93 + np.cross(out, UP) * rng.normal(0, 0.07) - UP * abs(rng.normal(0.02, 0.09))
            d = unit(rng.normal(0, 1, 3) + out * 1.4 + UP * 0.6)
            boule(b, 'glacis', o + d * 0.012, 0.020, tints(rng, (0.27, 0.30, 0.42), 0.18), 8, 5, 1.9, axe=d)
    h = min((q for q, d in tetes if 0.45 < q[1] < 1.0 and q[2] > 0.3), key=lambda q: -q[2])                                    # la mare, dans une colonne creuse
    a = np.linspace(0, 2 * np.pi, 13)
    bord = np.stack([np.cos(a), 0 * a, np.sin(a)], 1) * r * 0.74
    grid(b, 'verre', np.stack([h + bord * k + UP * 0.022 for k in (1.0, 0.02)], 0), np.zeros((2, 13, 2)) + 0.3, (0.40, 0.60, 0.62), np.broadcast_to(UP, (2, 13, 3)), True)
    etoile(b, h + (0.05, 0.030, 0.04), 0.085, 20, UP, (0.72, 0.36, 0.22))
    coquille(b, h + (-0.10, 0.030, 0.07), UP, 0.055)
    etoile(b, (1.30, 0.012, 1.42), 0.075, 50, UP, (0.68, 0.34, 0.24))
    plantes(b, rng, np.array([(-1.62, 0, -0.55), (1.90, 0, -0.52), (0.20, 0, -1.38), (-1.75, 0, 0.42)]), 6, (0.45, 0.75), vers_=(0.15, 0, 0))
    for h, d in tetes:                                                                                                         # la fiente et le lichen des oiseaux sur les plus hautes
        if h[1] > 1.7 and rng.random() < 0.8:
            for _ in range(3):
                boule(b, 'os', h + (rng.normal(0, 0.10), 0.004, rng.normal(0, 0.10)), rng.uniform(0.012, 0.030), (1.0, 1.0, 0.96), 7, 2, 0.18)


CHOIX = {'numero': 124, 'element': "Le rocher", 'boite': (3.7, 2.4, 2.65), 'choix': {
    1: {'titre': 'Le bloc des brumes', 'texte': "schiste noir couché en feuillets, mousse, fougères et bruyère", 'fait': des_brumes},
    2: {'titre': 'Les boules de granit', 'texte': "pierre claire et ronde, grands lichens orange, marguerites", 'fait': granit_},
    3: {'titre': 'Les orgues brisées', 'texte': "colonnes noires ; sur la côte, algues, moules et petite mare", 'fait': maree}}}

VUES = {'jeu': {'decor': 'arbre:rock', 'cap': 28, 'plongee': 8}, 'groupe': [('r0_0', 1.0)], 'rangs': [
    (720, [{'scene': 2, 'cap': 22, 'plongee': 8, 'look': [0.36, 1.12, 0], 'half': 1.50, 'lentille': 26, 'gens': [['villager', 2.10, 0.95, 10, 3, '']], 'large': 1.35},
           {'scene': 2, 'cap': -20, 'plongee': 16, 'look': [0.15, 0.95, 0.6], 'half': 0.78, 'lentille': 26, 'large': 0.85},
           {'scene': 2, 'cap': 160, 'plongee': 9, 'look': [0.0, 1.10, 0], 'half': 1.45, 'lentille': 26, 'gens': [['bandit', -1.05, -1.75, 150, 5, '']], 'large': 1.0}])]}
CHOIX['choix'][3]['vues'] = {'rangs': [(h, [{**p, 'scene': 3} for p in r]) for h, r in VUES['rangs']]}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
