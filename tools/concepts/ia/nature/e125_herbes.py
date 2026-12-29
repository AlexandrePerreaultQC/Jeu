"""125. Les herbes hautes (2 m de rayon, 1 à 1.45 m : on s'y accroupit), et ce qui traîne au sol : fleurs, touffes, cailloux, coquillages (moins de 25 cm).
python e125_herbes.py <dossier> [choix] [brouillon]"""
import sys

from arbres import *  # noqa: F401,F403
from arbres import np, math  # noqa: F401
from objets import coquille, crabe, etoile  # noqa: E402

Ch.SOFT.update(moisson=0.70, fleurs=0.5, herbe=0.4, tapis=0.5, bois=0.45, ecorce2=0.45, lisse=0.6, croute=0.5, glacis=0.5)
Ch.SPARSE.update(moisson=0.20, bois=0.15, lisse=0.4, croute=0.2, glacis=0.2)
RAYON = 2.0


def nappe(b, rng, n, plante, r0=0.0, r1=RAYON, bas=0.72):
    """n pieds en rond, plus bas vers le bord. plante : (image, case(s), (hauteurs), teinte, part)."""
    w = np.array([p[4] for p in plante], float)
    who = rng.choice(len(plante), n, p=w / w.sum())
    k = np.arange(n)
    r = r0 + (r1 - r0) * np.sqrt((k + 0.5) / n)
    P = np.stack([r * np.cos(k * 2.4), 0 * r, r * np.sin(k * 2.4)], 1) + rng.normal(0, 0.06, (n, 3)) * (1, 0, 1)
    for i, (mat, case, haut, tint, _) in enumerate(plante):
        Q = P[who == i]
        f = 1 - (1 - bas) * np.clip(np.linalg.norm(Q, axis=1) / r1, 0, 1) ** 3
        for lo in (0, 1):                                                                                           # deux tailles : le cœur, le bord
            S = Q[(f < 0.9) == bool(lo)]
            if len(S):
                plantes(b, rng, S, case, (haut[0] * (0.82 if lo else 1), haut[1] * (0.82 if lo else 1)), tint, 2, 0.5 if mat == 'moisson' else 0.75, 0.10, 0.10, mat=mat, sombre=(0.60, 1.05))


def champignon(b, rng, at, h, r, chapeau=(0.55, 0.36, 0.22), pied=(0.86, 0.82, 0.74), points=False):
    d = unit(UP + rng.normal(0, 0.10, 3))
    at = np.asarray(at, float)
    tournage(b, 'lisse', [(r * 0.34, 0), (r * 0.26, h * 0.4), (r * 0.24, h * 0.86)], at, d, 8, pied)
    o = at + d * h * 0.78
    tournage(b, 'lisse', [(r * 0.24, h * 0.02), (r * 0.96, 0.0), (r, h * 0.05), (r * 0.88, h * 0.16), (r * 0.52, h * 0.27), (0.0, h * 0.31)], o, d, 11, np.array([np.asarray(pied) * 0.8, np.asarray(pied) * 0.7, np.asarray(chapeau) * 0.8, chapeau, np.asarray(chapeau) * 1.12, np.asarray(chapeau) * 1.18]))
    if points:
        for _ in range(9):
            a, q = rng.uniform(0, 6.28), rng.uniform(0.15, 0.85)
            m = vers(d)
            p = o + m @ np.array((math.cos(a) * r * q, h * 0.31 * (1 - q ** 2.4) + 0.001, math.sin(a) * r * q))
            boule(b, 'lisse', p, r * rng.uniform(0.06, 0.12), (0.97, 0.95, 0.90), 6, 3, 0.5, d)


def cailloux(b, rng, points, taille, mat, tint, mousse=0.0, fin=2):
    for q in points:
        s = rng.uniform(*taille)
        p, f = rocher(rng, np.array((s, s * rng.uniform(0.5, 0.75), s * rng.uniform(0.7, 1.0))) * 2, 8, fin, 0.06, None, ((1.0, 0.05),), 0.9, 0.5)
        m = poser_rocher(b, rng, p, f, q, mat, tints(rng, tint, 0.10), 0.6, rng.uniform(0, 360), 0.05)
        if rng.random() < mousse:
            tapisser(b, m, rng, tint=(0.74, 0.78, 0.66), seuil=0.45, epais=0.012, tache=s * 2.5, force=0.4, uv=0.6)


def mousse_et_champignons(b, rng, q, n=20):
    """Une plaque de mousse et ses champignons bruns."""
    q = np.asarray(q, float)
    a = np.linspace(0, 2 * np.pi, n + 1)
    R = 0.24 * (1 + 0.35 * wave(np.stack([np.cos(a), np.sin(a), 0 * a], 1) + q, 1.1, 3))
    P = np.stack([q + np.stack([np.cos(a) * R * s, 0 * a + y, np.sin(a) * R * s], 1) for s, y in ((1.0, -0.01), (0.8, 0.022), (0.4, 0.036), (0.0, 0.040))])
    grid(b, 'tapis', P, P[..., (0, 2)] / 0.6, np.broadcast_to((0.78, 0.82, 0.70), P.shape), np.broadcast_to(UP, P.shape), True)
    for _ in range(6):
        champignon(b, rng, q + (rng.normal(0, 0.09), 0.022, rng.normal(0, 0.09)), rng.uniform(0.06, 0.13), rng.uniform(0.028, 0.052), tints(rng, (0.50, 0.36, 0.25), 0.14))


def coquillage(b, rng, q):
    coquille(b, q + UP * 0.012, unit(UP + rng.normal(0, 0.16, 3)), rng.uniform(0.055, 0.095), unit(rng.normal(size=3) * (1, 0.05, 1)), tints(rng, ((0.95, 0.92, 0.86), (0.93, 0.80, 0.74), (0.90, 0.89, 0.88))[rng.integers(3)], 0.06))


def bigorneau(b, rng, q, fin=(8, 5)):
    """Une spirale de boules."""
    a0 = rng.uniform(0, 6.28)
    for j in range(9):
        r = 0.020 * 0.80 ** j
        t = a0 + j * 1.15
        boule(b, 'lisse', q + np.array((math.cos(t) * r * 0.9, 0.016 + 0.0062 * j, math.sin(t) * r * 0.9)), r, tints(rng, (0.52, 0.42, 0.34), 0.06) * (1 + 0.04 * j), *fin)


def bois_flotte(b, rng, a, c, r):
    a, c = np.array(a), np.array(c)
    P = spline(np.array((a, (a + c) / 2 + rng.normal(0, 0.05, 3) * (1, 0.2, 1), c)), 9)
    tige(b, 'bois', P, r * np.array((0.55, 0.9, 1, 0.95, 1.0, 0.9, 0.7, 0.55, 0.30)), 8, (1.0, 0.98, 0.95), rng)
    tige(b, 'bois', [P[4], P[4] + (0.05, 0.05, 0.10), P[4] + (0.11, 0.075, 0.16)], (r * 0.5, r * 0.35, 0.006), 6, (1.0, 0.98, 0.95), rng, bout=False)


def devant(rng, n, x=(-1.25, 1.25), z=(2.05, 3.45)):
    return np.stack([rng.uniform(*x, n), np.zeros(n), rng.uniform(*z, n)], 1)


def lande(e):
    """Fougère aigle roussie et molinie aux plumets sombres ; au sol, bruyère, mousse, champignons, éclats de schiste, pommes de pin."""
    b, rng = e.partie('hautes'), e.rng
    nappe(b, rng, 120, (('moisson', 6, (1.02, 1.36), (0.86, 0.86, 0.80), 0.50), ('moisson', 5, (1.05, 1.42), (0.80, 0.82, 0.84), 0.50)))
    nappe(b, rng, 26, (('fleurs', 1, (0.42, 0.62), (0.92, 0.90, 0.95), 1.0),), 1.75, 2.25, 1.0)
    p = e.partie('petites')
    plantes(p, rng, devant(rng, 9), 1, (0.16, 0.24), (0.95, 0.92, 0.98), 2, 0.95)
    plantes(p, rng, devant(rng, 5), 0, (0.18, 0.25), (0.90, 0.95, 0.82), 3, 0.95)
    tufts(p, devant(rng, 26), (0.12, 0.22), rng, tint=(0.80, 0.84, 0.72))
    cailloux(p, rng, devant(rng, 13), (0.04, 0.14), 'schiste', (0.86, 0.86, 0.88), 0.6)
    for q in ((-0.42, 0, 2.62), (0.58, 0, 2.44)):
        mousse_et_champignons(p, rng, q)
    for q in devant(rng, 5):                                                                                          # pommes de pin
        cone(p, q + UP * 0.022, unit(rng.normal(size=3) * (1, 0.10, 1)), 0.12, (1.0, 0.92, 0.84), rng)


def prairie(e):
    """Graminées, oseille, marguerites et digitales ; au sol, fleurs de toutes les couleurs, trèfle, galets ronds, champignons rouges."""
    b, rng = e.partie('hautes'), e.rng
    nappe(b, rng, 128, (('moisson', 4, (1.02, 1.42), (0.92, 0.94, 0.86), 0.74), ('fleurs', 4, (0.95, 1.20), (1.0, 1.0, 1.0), 0.13), ('fleurs', 5, (0.90, 1.12), (1.0, 1.0, 1.0), 0.06), ('fleurs', 2, (1.15, 1.45), (1.0, 1.0, 1.0), 0.07)))
    nappe(b, rng, 22, (('fleurs', 4, (0.40, 0.62), (1.0, 1.0, 1.0), 0.6), ('fleurs', 5, (0.40, 0.60), (1.0, 1.0, 1.0), 0.4)), 1.75, 2.20, 1.0)
    p = e.partie('petites')
    plantes(p, rng, devant(rng, 12), 4, (0.16, 0.25), (1.0, 1.0, 1.0), 2, 0.95)
    plantes(p, rng, devant(rng, 6), 5, (0.16, 0.25), (1.0, 1.0, 1.0), 2, 0.95)
    plantes(p, rng, devant(rng, 7), 7, (0.18, 0.25), (1.0, 1.0, 1.0), 2, 0.6, mat='moisson')
    tufts(p, devant(rng, 34), (0.12, 0.24), rng, tint=(0.95, 0.98, 0.84))
    cailloux(p, rng, devant(rng, 12), (0.03, 0.11), 'granit', (0.82, 0.80, 0.77))
    q = np.array((0.10, 0, 2.62))
    for k in range(7):
        champignon(p, rng, q + (rng.normal(0, 0.12), 0, rng.normal(0, 0.10)), rng.uniform(0.07, 0.16), rng.uniform(0.035, 0.062), tints(rng, (0.74, 0.17, 0.12), 0.08), points=True)


def dune(e):
    """Oyats argentés et chardons bleus ; au sol, armérie, coquillages, bois flotté, étoile de mer et petit crabe."""
    b, rng = e.partie('hautes'), e.rng
    nappe(b, rng, 122, (('fleurs', 6, (1.05, 1.42), (0.94, 0.95, 0.92), 0.82), ('fleurs', 3, (0.80, 1.05), (0.80, 0.95, 1.0), 0.18)))
    nappe(b, rng, 20, (('fleurs', 7, (0.26, 0.40), (1.0, 1.0, 1.0), 0.7), ('fleurs', 6, (0.50, 0.70), (0.95, 0.96, 0.92), 0.3)), 1.80, 2.25, 1.0)
    p = e.partie('petites')
    plantes(p, rng, devant(rng, 9), 7, (0.15, 0.24), (1.0, 1.0, 1.0), 2, 0.95)
    plantes(p, rng, devant(rng, 6), 6, (0.16, 0.25), (0.95, 0.95, 0.9), 2, 0.75)
    cailloux(p, rng, devant(rng, 15), (0.03, 0.12), 'roc', (0.74, 0.72, 0.69))
    for q in devant(rng, 11):
        coquillage(p, rng, q)
    for q in devant(rng, 5):
        bigorneau(p, rng, q)
    etoile(p, (0.34, 0.010, 2.60), 0.085, 25, UP, (0.66, 0.50, 0.42))
    crabe(p, np.array((-0.50, 0.0, 2.72)), 0.115, 35, (0.58, 0.46, 0.42))
    for a, c, r in (((-1.0, 0.035, 2.34), (-0.12, 0.05, 2.20), 0.036), ((0.62, 0.028, 2.95), (1.18, 0.034, 2.66), 0.026)):
        bois_flotte(p, rng, a, c, r)


CHOIX = {'numero': 125, 'element': "Les herbes hautes et les petites choses du sol", 'boite': (4.0, 1.45, 4.0), 'choix': {
    1: {'titre': 'La lande', 'texte': "fougères rousses, molinie ; bruyère, mousse, champignons et ardoise au sol", 'fait': lande},
    2: {'titre': 'La prairie en fleurs', 'texte': "graminées, marguerites, digitales ; galets et champignons rouges au sol", 'fait': prairie},
    3: {'titre': 'La dune', 'texte': "oyats argentés, chardons bleus ; coquillages, bois flotté et crabe au sol", 'fait': dune}}}

VUES = {'jeu': {'decor': 'herbes', 'cap': 15, 'plongee': 14}, 'groupe': [('r0_0', 0.6), ('r0_1', 0.4)], 'rangs': [
    (700, [{'scene': 2, 'cap': 18, 'plongee': 10, 'look': [0.10, 0.95, 0.6], 'half': 1.45, 'lentille': 28, 'gens': [['farmer', 0.75, 0.25, 14, 2, '']], 'large': 1.35},
           {'scene': 2, 'cap': 8, 'plongee': 34, 'look': [0.0, 0.10, 2.70], 'half': 0.62, 'lentille': 28, 'large': 1.0}])]}
CHOIX['choix'][3]['vues'] = {'rangs': [(h, [{**p, 'scene': 3} for p in r]) for h, r in VUES['rangs']]}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
