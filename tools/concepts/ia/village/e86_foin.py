"""86. Le foin, dans une boîte de 2 x 1.3 x 1 m : un tas, une réserve ou une charge de foin.
python e86_foin.py <dossier> [choix] [brouillon]"""
import sys

from atelier import *  # noqa: F401,F403
from objets import *  # noqa: F401,F403


def pierre(b, at, r, rng, tint=(0.62, 0.64, 0.68), mat='roc', plat=0.8):
    block(b, mat, at, (r * 2, r * 2 * plat, r * 1.8), tints(rng, tint, 0.12), turn(rng.uniform(0, 360), rng.uniform(-12, 12), rng.uniform(-12, 12)), r * 0.42, r * 0.10, rng, 0.35)
    return b


def meulon(e):
    """86.1 : la meule des hautes terres, son mât sculpté, ses cordes lestées de pierres, la fourche, un loup sur le panneau."""
    b, rng = e.partie(), e.rng
    F = np.asarray(FUME)
    # une claie de rondins, au sec
    for z in (-0.32, 0.0, 0.32):
        poutre(b, 'chene', (-0.90, 0.055, z), (0.90, 0.055, z), 0.085, 0.085, Y, tints(rng, F * 0.9, 0.10), 0.018, rng, bouts=1)
    for k in range(9):
        x = -0.80 + 1.60 * k / 8
        poutre(b, 'chene', (x, 0.115, -0.44), (x + rng.uniform(-0.03, 0.03), 0.115, 0.44), 0.070, 0.045, Y, tints(rng, F, 0.12), 0.012, rng, bouts=1)
    ou = meule(b, (0, 0.10, 0), 0.86, 0.46, 1.12, rng, (0.92, 0.90, 0.92), 30, 11, 260, ((0, 0.10, 0.30, 0.55, 0.78, 0.92, 1.0), (0.95, 1.02, 1.0, 0.84, 0.56, 0.30, 0.05)))
    # le mât et sa tête de dragon
    tube(b, 'chene', [(0, 0.5, 0), (0, 1.36, 0)], (0.036, 0.030), 8, tint=F, rng=rng)
    sculpture(b, 'dragon', 'chene', (0, 1.33, -0.02), (0.25, 0.42, 1), Y, 0.26, F * 1.15, 1200)
    yeux(b, (0, 1.33, -0.02), (0.25, 0.42, 1), Y, 0.26, (0.80, 0.30, 0.08))
    ligature(b, (0, 1.24, 0), Y, 0.036, 0.09, 0.010, 0.85)
    # les cordes et leurs pierres
    for a in (18, 62, 118, 162, 205, 250, 292, 338):
        h = np.linspace(0.99, 0.20, 13)
        p, n = ou(np.full(13, a) + np.linspace(0, rng.uniform(-6, 6), 13), h)
        q = p + n * 0.014
        q[0] = (0, 1.20, 0)
        cord(b, q, 0.0095, 5, 0.85)
        s = q[-1] - Y * 0.10 + n[-1] * 0.045
        cord(b, [q[-1], s], 0.0085, 5, 0.85)
        pierre(b, s - Y * 0.045, rng.uniform(0.050, 0.064), rng)
        ring = np.array([s - Y * 0.045 + np.array((np.sin(t), 0, np.cos(t))) * 0.062 for t in np.linspace(0, 6.283, 9)[:-1]])
        tour_de_corde(b, ring, 0.006, 1, 0.85)
    for y in (0.40, 0.70):                                                                   # deux tours de corde ceignent la meule
        p, n = ou(np.linspace(0, 360, 41), np.full(41, y))
        cord(b, p + n * 0.016 + Y * 0.008 * np.sin(np.linspace(0, 25, 41))[:, None], 0.0095, 5, 0.85)
    # la fourche plantée, une peau pour s'y coucher, un corbeau
    p, n = ou(38, 0.55)
    fourche(b, p - n * 0.10 - (0.02, 0.10, 0), p + unit(n * 0.55 + Y * 0.8) * 0.86 + (0.05, 0, 0), rng, 3, 0.17, F * 1.7)
    p, n = ou(np.full(6, 100.0), np.linspace(0.84, 0.16, 6))
    peau(b, p + n * 0.02, n, 0.30, (1.0, 0.97, 0.93), (0.60, 0.60, 0.63), rng, tombe=0.35, pattes=0.12)
    p, n = ou(74, 0.86)
    sculpture(b, 'corbeau', 'forge', p + n * 0.012, (0.8, 0, 0.6), Y, 0.27, (0.30, 0.31, 0.35))
    for k in range(26):
        a = rng.uniform(0, 2 * np.pi)
        bouchon(b, (np.cos(a) * rng.uniform(0.80, 0.96), 0.02, np.sin(a) * rng.uniform(0.40, 0.50)), Y, rng, 0.16, (0.92, 0.90, 0.92), penche=1.2)
    e.salir(0.16, 0.35)


def grange(e):
    """86.2 : la réserve de la grange : gerbes debout liées de rouge, mangeoire à barreaux, faucille, poupée de blé et panier."""
    b, rng = e.partie(), e.rng
    M = np.asarray(MIEL)
    # un râtelier à foin : deux montants, des barreaux tournés
    for s in (-1, 1):
        poutre(b, 'chene', (s * 0.92, 0, -0.38), (s * 0.92, 1.02, -0.38), 0.085, 0.085, Z, tints(rng, M, 0.06), 0.012, rng)
        poutre(b, 'chene', (s * 0.92, 0, 0.14), (s * 0.92, 0.74, 0.20), 0.085, 0.085, Z, tints(rng, M, 0.06), 0.012, rng)
        poutre(b, 'chene', (s * 0.92, 0.70, 0.22), (s * 0.92, 0.98, -0.40), 0.060, 0.070, Y, M * 0.95, 0.010, rng)
        poutre(b, 'chene', (s * 0.92, 0.17, 0.16), (s * 0.92, 0.17, -0.40), 0.060, 0.070, Y, M * 0.90, 0.010, rng)
        sculpture_pomme(b, (s * 0.92, 1.02, -0.38), 0.036)
        sculpture_pomme(b, (s * 0.92, 0.74, 0.20), 0.036)
        for y, z in ((0.10, -0.38), (0.10, 0.145), (0.92, -0.38)):
            q = np.array([(-0.044, 0.044), (0.044, 0.044), (0.044, -0.044), (-0.044, -0.044), (-0.044, 0.044)])
            bande(b, 'laiton', np.stack([q[:, 0] + s * 0.92, np.full(5, y), q[:, 1] + z], 1), unit(np.stack([q[:, 0], 0 * q[:, 0], q[:, 1]], 1)), 0.030, 0.004, OR, caps=False)
    poutre(b, 'chene', (-0.98, 0.715, 0.215), (0.98, 0.715, 0.215), 0.070, 0.060, Y, M, 0.012, rng, bouts=1)
    poutre(b, 'chene', (-0.98, 0.20, 0.155), (0.98, 0.20, 0.155), 0.070, 0.060, Y, M, 0.012, rng, bouts=1)
    poutre(b, 'chene', (-0.98, 0.955, -0.40), (0.98, 0.955, -0.40), 0.070, 0.060, Y, M, 0.012, rng, bouts=1)
    planche(b, 'chene', (-0.90, 0.17, -0.12), (0.90, 0.17, -0.12), 0.52, 0.025, Y, M * 0.8, 0.004, rng)
    for k in range(11):
        x = -0.78 + 1.56 * k / 10
        o = Bag()
        balustre(o, (0, 0, 0), 0.47, 0.024, 'chene', tints(rng, M * 1.05, 0.06), rng, 8)
        b.merge(o, (x, 0.226, 0.160), pitch=6.5)
    signe_plaque(b, (0, 0.47, 0.232), rng)
    # le foin du râtelier déborde entre les barreaux
    ou = meule(b, (0, 0.18, -0.13), 0.84, 0.235, 1.04, rng, (0.92, 0.91, 0.92), 30, 11, 230, ((0, 0.10, 0.45, 0.66, 0.80, 0.91, 0.97, 1.0), (0.90, 1.0, 1.05, 1.0, 0.84, 0.56, 0.30, 0.05)))
    # trois gerbes debout devant, liées de rouge ; l'une a glissé
    gerbe(b, (-0.66, 0, 0.36), 0.98, 0.115, rng, yaw=-20, penche=-7)
    gerbe(b, (-0.42, 0, 0.40), 0.92, 0.110, rng, yaw=25, penche=-6)
    o = gerbe(Bag(), (0, 0, 0), 0.95, 0.110, rng)
    b.merge(o, (0.20, 0.11, 0.40), yaw=90, pitch=0, roll=0, matrix=turn(4) @ np.array([(0, 1, 0), (-1, 0, 0), (0, 0, 1)], float).T @ np.diag((1.0, 1, 1)))
    # panier d'épis, faucille, poupée de blé au montant, fourche
    o = panier(0.135, 0.17, rng, 1.2, True, 1.0)
    for i in range(3):
        a = i * 2.1
        gerbe(o, (np.sin(a) * 0.04, 0.02, np.cos(a) * 0.04), 0.36, 0.050, rng, penche=14, yaw=np.degrees(a))
    b.merge(o, (0.80, 0, 0.42), yaw=-25)
    faucille(b, (0.62, 0.70, 0.262), (0, 0.05, 1), (0.10, 1, 0), 0.27, rng)
    poupee(b, (-0.80, 0.72, 0.262), 0.30, rng)
    fourche(b, (0.52, 0.42, -0.30), (0.46, 1.42, -0.52), rng, 3, 0.18, M * 1.1)
    e.salir(0.16, 0.30)


def signe_plaque(b, at, rng):
    """La plaque peinte de la guilde, au milieu du râtelier."""
    at = np.asarray(at, float)
    o = Bag()
    tournage(o, 'chene', [(0.150, 0.0), (0.150, 0.020), (0.0, 0.020)], (0, 0, 0), Z, 20, (0.70, 0.17, 0.155), rng)
    a = np.linspace(0, 2 * np.pi, 21)
    p = np.stack([np.sin(a) * 0.150, np.cos(a) * 0.150, 0 * a + 0.010], 1)
    bande(o, 'laiton', p, unit(p * (1, 1, 0)), 0.026, 0.005, OR, caps=False)
    signe(o, 2, 'soleil', (0, 0, 0.022), Z, 0.24)
    return b.merge(o, at, pitch=6)


def poupee(b, at, h, rng):
    """Poupée de blé tressé, nouée de rouge : porte-bonheur des moissons."""
    at = np.asarray(at, float)
    t = (1.0, 0.94, 0.80)
    for s in (-1, 1):
        cord(b, spline([at, at + (s * h * 0.22, -h * 0.10, 0.012), at + (s * h * 0.20, -h * 0.34, 0.016), at + (0, -h * 0.46, 0.010)], 9), 0.011, 6, (1.5, 1.32, 0.95))
    cartes(b, 'fetus', np.repeat((at + (0, -h * 0.44, 0.010))[None], 9, 0), np.stack([np.linspace(-0.55, 0.55, 9), np.full(9, -1.0), np.full(9, 0.08)], 1), np.repeat(X[None], 9, 0), h * 0.62, (2, 3), t, rng, Z, 0.06, 1.0)
    ligature(b, at + (0, -h * 0.45, 0.010), Y, 0.016, 0.026, 0.006, (0.95, 0.18, 0.14))
    noeud(b, at + (0, -h * 0.45, 0.026), 0.008, 0.10, Z, (0.95, 0.18, 0.14), rng)
    cord(b, [at, at + (0, 0.05, -0.01)], 0.006, 4, 0.9)
    return b


def goemon(e):
    """86.3 : le foin des dunes sur un traîneau en os de baleine, sous un filet lesté de flotteurs, avec les longs avirons."""
    b, rng = e.partie(), e.rng
    D = np.asarray(DERIVE)
    # deux patins : des mâchoires de baleine
    for s in (-1, 1):
        z = s * 0.36
        p = spline([(-0.96, 0.060, z), (-0.40, 0.036, z), (0.30, 0.036, z), (0.74, 0.080, z), (0.95, 0.30, z), (0.94, 0.52, z)], 19)
        sweep(b, 'os', p, np.array(((-1, 0), (-0.7, 0.6), (0, 0.85), (0.7, 0.6), (1, 0), (0.7, -0.6), (0, -0.85), (-0.7, -0.6))) * 0.040, (0, 0, 1), IVOIRE, rng, scale=np.interp(np.linspace(0, 1, 19), (0, 0.2, 0.7, 1), (0.6, 1.05, 1.0, 0.5))[:, None] * np.ones(2))
        for x in (-0.66, -0.05, 0.52):
            poutre(b, 'bois', (x, 0.04, z), (x, 0.20, z), 0.060, 0.060, Z, tints(rng, D, 0.10), 0.010, rng)
            ligature(b, (x, 0.066, z), Y, 0.045, 0.05, 0.009, 0.9, carre=(0.040, 0.044))
    for x in (-0.66, -0.05, 0.52):
        poutre(b, 'bois', (x, 0.215, -0.46), (x, 0.215, 0.46), 0.070, 0.055, Y, tints(rng, D, 0.10), 0.012, rng, bouts=2)
    for k in range(6):
        z = -0.40 + 0.80 * k / 5
        planche(b, 'bois', (-0.90 + rng.uniform(-0.04, 0.04), 0.262, z), (0.80 + rng.uniform(-0.04, 0.04), 0.262, z), 0.145, 0.026, Y, tints(rng, D, 0.13), 0.005, rng, use=0.9)
    tube(b, 'bois', [(0.93, 0.50, -0.44), (0.95, 0.50, 0.44)], (0.024, 0.024), 8, tint=D, rng=rng)
    # la charge, plus pâle et salée, et ses flocons de goémon
    ou = meule(b, (-0.06, 0.25, 0), 0.80, 0.44, 0.92, rng, (0.88, 0.89, 0.86), 30, 11, 200, ((0, 0.10, 0.35, 0.62, 0.84, 0.95, 1.0), (0.92, 1.0, 1.02, 0.93, 0.68, 0.38, 0.05)))
    p, n = ou(rng.uniform(0, 360, 34), rng.uniform(0.02, 0.35, 34))
    bouchon(b, p, n * 0.7 - Y * 0.5, rng, 0.20, (0.30, 0.38, 0.24), 'herbe', (0, 1), 0.5)
    # le filet : une nappe qui suit la charge, sa corde, ses flotteurs
    ang = np.linspace(0, 360, 33)
    hs = np.array((1.0, 0.95, 0.86, 0.72, 0.56, 0.40, 0.26, 0.15))
    P = np.stack([(lambda q: q[0] + q[1] * 0.022)(ou(ang, np.full(33, h + (0.05 * np.sin(np.radians(ang) * 6) if h < 0.3 else 0)))) for h in hs], 1)
    P[-1] = P[0]
    sheet(b, 'filet', P, (0.40, 0.46, 0.42))
    cord(b, P[:, -1], 0.0105, 5, 0.9)
    for i in range(0, 32, 4):
        q, nn = P[i, -1], unit((P[i, -1] - (-0.06, 0.4, 0)) * (1, 0, 1))
        if i % 8 == 0:
            boule(b, 'verre', q + nn * 0.045 - Y * 0.02, 0.052, (0.66, 0.86, 0.82), 12, 7)
            for ax in (X, Z):
                a = np.linspace(0, 2 * np.pi, 15)
                cord(b, q + nn * 0.045 - Y * 0.02 + np.stack([np.sin(a) * ax[0], np.cos(a), np.sin(a) * ax[2]], 1) * 0.054, 0.0035, 4, 0.9)
        else:
            boule(b, 'bois', q + nn * 0.030, 0.036, tints(rng, (0.86, 0.72, 0.58), 0.1), 9, 5, 0.8, X)
    for a in (40, 140, 220, 320):                                                             # quatre cordes tiennent la charge au traîneau
        h = np.linspace(0.97, 0.12, 11)
        p, n = ou(np.full(11, a), h)
        q = p + n * 0.030
        s = np.array((np.sign(q[-1][0]) * 0.60, 0.215, np.sign(q[-1][2]) * 0.46))
        cord(b, np.vstack([q, [s]]), 0.0115, 6, 0.95)
        ligature(b, s, Z, 0.036, 0.04, 0.009, 0.95)
    # l'aviron, la fourche d'os, un panier de coquilles, la corde de halage
    aviron(b, (-1.02, 0.302, 0.455), (0.90, 0.302, 0.470), rng, pale=(0.20, 0.32, 0.38))
    fourche(b, (0.42, 0.60, 0.26), (0.72, 1.40, 0.10), rng, 3, 0.16, (0.86, 0.84, 0.78), 'os')
    for k in range(4):
        a = np.linspace(0, 2 * np.pi, 21)
        r = 0.105 + 0.008 * (k % 2)
        cord(b, np.stack([0.965 + 0.016 * k + 0 * a, 0.40 + np.cos(a) * r, 0.24 + np.sin(a) * r * 0.9], 1), 0.0100, 5, 0.95 - 0.05 * k)
    for x, z, k in ((-0.86, 0.47, 0.06), (0.74, 0.48, 0.055)):
        coquille(b, (x, 0.012, z), Y, k)
    etoile(b, (-0.70, 0.290, 0.455), 0.055, 20, (0, 1, 0.5))
    e.salir(0.16, 0.30, (0.66, 0.60, 0.52))


CHOIX = {'numero': 86, 'element': 'Le foin', 'boite': (2.0, 1.3, 1.0), 'choix': {
    1: {'titre': 'La meule des hautes terres', 'texte': "mât à tête de dragon, cordes lestées de pierres, claie de rondins, fourche et fourrure", 'fait': meulon},
    2: {'titre': 'Le râtelier de la grange', 'texte': "barreaux tournés, soleil doré, gerbes liées de rouge, faucille, poupée de blé", 'fait': grange},
    3: {'titre': 'Le traîneau du foin des dunes', 'texte': "patins en os de baleine, filet à flotteurs de verre, goémon, aviron et fourche d'os", 'fait': goemon}}}

VUES = {'jeu': {'decor': 'hay'}, 'groupe': [('r0_0', 1.0)], 'rangs': [
    (560, [{'cap': 24, 'plongee': 14, 'marge': 1.06, 'large': 1.0}, {'scene': 1, 'cap': -18, 'plongee': 8, 'look': [0.16, 0.88, 0], 'half': 0.98, 'gens': [['villager', 1.48, 0.0, -75, 4, '']], 'large': 1.0}]),
    (420, [{'cap': 16, 'plongee': 20, 'look': [-0.45, 0.62, 0.2], 'half': 0.42, 'large': 1.0}, {'cap': 30, 'plongee': 18, 'look': [0.50, 0.60, 0.2], 'half': 0.42, 'large': 1.0},
           {'cap': 10, 'plongee': 12, 'look': [0.0, 1.08, 0.1], 'half': 0.38, 'large': 1.0}, {'cap': -150, 'plongee': 14, 'marge': 1.06, 'large': 1.0}])]}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
