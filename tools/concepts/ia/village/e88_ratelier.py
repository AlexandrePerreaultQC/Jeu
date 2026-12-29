"""88. Le râtelier d'armes, dans une boîte de 2.2 x 1.2 x 0.6 m (les pointes dépassent).
python e88_ratelier.py <dossier> [choix] [brouillon]"""
import sys

from atelier import *  # noqa: F401,F403
from objets import *  # noqa: F401,F403


def clan(e):
    b, rng = e.partie(), e.rng
    F = np.asarray(FUME)
    for s in (-1, 1):                                                                                     # deux poteaux qui finissent en dragon
        x = s * 0.98
        poutre(b, 'chene', (x, 0.05, 0), (x, 1.24, 0), 0.115, 0.115, Z, tints(rng, F, 0.06), 0.018, rng, 0.6)
        poutre(b, 'chene', (x, 0.055, -0.30), (x, 0.055, 0.30), 0.125, 0.110, Y, F * 0.9, 0.020, rng, bouts=1)
        for z in (-1, 1):
            poutre(b, 'chene', (x, 0.08, z * 0.25), (x, 0.44, z * 0.04), 0.060, 0.060, X, F * 0.95, 0.010, rng)
        sculpture(b, 'dragon', 'chene', (x, 1.215, 0), (s, 0.55, 0.25), Y, 0.40, F * 1.10, 1700, s < 0)
        yeux(b, (x, 1.215, 0), (s, 0.55, 0.25), Y, 0.40, (0.80, 0.30, 0.08))
        for y in (0.60, 1.14):
            q = np.array([(-0.059, 0.059), (0.059, 0.059), (0.059, -0.059), (-0.059, -0.059), (-0.059, 0.059)])
            bande(b, 'forge', np.stack([q[:, 0] + x, np.full(5, y), q[:, 1]], 1), unit(np.stack([q[:, 0], 0 * q[:, 0], q[:, 1]], 1)), 0.036, 0.005, FER, caps=False)
        frise(b, 1, 'torsade', (x - 0.0, 1.10, 0.0585), (x, 0.64, 0.0585), Z, 0.085, GRAVE[1])
    poutre(b, 'chene', (-1.04, 0.955, 0), (1.04, 0.955, 0), 0.085, 0.120, Y, F, 0.012, rng, bouts=1)
    poutre(b, 'chene', (-1.0, 0.33, 0.02), (1.0, 0.33, 0.02), 0.110, 0.080, Y, F * 0.95, 0.012, rng)
    poutre(b, 'chene', (-1.0, 0.115, 0.05), (1.0, 0.115, 0.05), 0.170, 0.050, Y, F * 0.9, 0.012, rng)
    frise(b, 1, 'runes', (-0.90, 0.955, 0.0435), (0.90, 0.955, 0.0435), Z, 0.092, GRAVE[1])
    # cinq lances dans leurs crans, derrière la poutre
    for i, x in enumerate((-0.78, -0.56, -0.12, 0.34, 0.78)):
        k = rng.uniform(-0.03, 0.03)
        lance(b, (x, 0.14, -0.075), (x + k, 1.62 + 0.10 * np.sin(i * 2.1), -0.062), rng, (0.30, 0.36, 0.26, 0.38, 0.30)[i], (0.056, 0.048, 0.066, 0.052, 0.056)[i], (0.25 * np.sin(i), 0, 1), tints(rng, F * 1.35, 0.10), 0.85)
        poutre(b, 'chene', (x - 0.055, 0.945, -0.068), (x - 0.030, 0.945, -0.068), 0.05, 0.03, Y, F * 0.9, 0.004)
        poutre(b, 'chene', (x + 0.030, 0.945, -0.068), (x + 0.055, 0.945, -0.068), 0.05, 0.03, Y, F * 0.9, 0.004)
        if i in (1, 3):                                                                                 # des queues de cheval sous le fer
            p = np.array((x + k, 1.60 + 0.10 * np.sin(i * 2.1), -0.062))
            for a in np.linspace(0, 2 * np.pi, 7)[:-1]:
                cartes(b, 'poils', [p], (np.sin(a) * 0.35, -1, np.cos(a) * 0.35), (np.cos(a), 0, -np.sin(a)), 0.20, (0, 1, 2, 3), (0.62, 0.60, 0.60) if i == 1 else (0.50, 0.16, 0.13), rng, (np.sin(a), 0.2, np.cos(a)), 0.1, 1.2)
    # trois haches pendues à la poutre, par leur fer
    for x, l, tr in ((-0.34, 0.66, 1), (0.12, 0.60, -1), (0.56, 0.68, 1)):
        for w in (-0.03, 0.03):
            tournage(b, 'forge', [(0.008, 0), (0.007, 0.055), (0.010, 0.060), (0, 0.064)], (x + w, 0.915, 0.044), Z, 7, FER_CLAIR)
        hache(b, (x, 0.93 - l, 0.090), (x, 0.965, 0.080), (tr, 0, 0), rng, 0.185, F * 1.35, normale=Z)
    # les boucliers au pied, une peau de loup sur l'épaule, une épée au fourreau
    bouclier_rond(b, (-0.60, 0.40, 0.215), (0, 0.24, 1), 0.285, rng, (0.38, 0.105, 0.095), (0.34, 0.345, 0.37), quartiers=6)
    bouclier_rond(b, (0.02, 0.375, 0.235), (0.05, 0.26, 1), 0.265, rng, (0.60, 0.61, 0.62), (0.30, 0.31, 0.34), quartiers=2, embleme=(1, 'corbeau', (0.12, 0.12, 0.13)))
    bouclier_rond(b, (0.66, 0.40, 0.215), (0, 0.24, 1), 0.285, rng, (0.20, 0.27, 0.36), (0.52, 0.53, 0.55), quartiers=8)
    peau(b, [(-0.83, 0.66, -0.12), (-0.84, 0.97, -0.09), (-0.84, 1.030, 0.0), (-0.835, 0.96, 0.085), (-0.83, 0.62, 0.105)], [(0, 0.1, -1), (0, 0.7, -0.7), Y, (0, 0.7, 0.7), (0, 0.1, 1)], 0.15, (1.0, 0.98, 0.95), (0.60, 0.60, 0.63), rng, tombe=0.1, pattes=0.07, queue=True)
    fourreau(b, (0.865, 0.80, 0.085), (0.05, -1, 0.10), Z, 0.72, CUIR_NOIR, ('forge', FER_CLAIR))
    epee(b, (0.852, 0.990, 0.063), (0.05, -1, 0.10), Z, 0.9, rng, ('forge', FER_CLAIR), CUIR, lame_=False)
    sculpture(b, 'corbeau', 'forge', (-0.30, 1.015, 0.0), (0.8, 0, 0.6), Y, 0.25, (0.30, 0.31, 0.35))
    e.salir(0.14, 0.45)


def guet(e):
    b, rng = e.partie(), e.rng
    M = np.asarray(MIEL)
    for s in (-1, 1):
        x = s * 1.00
        poutre(b, 'chene', (x, 0.10, -0.04), (x, 1.28, -0.04), 0.090, 0.090, Z, tints(rng, M, 0.05), 0.012, rng, 0.4)
        poutre(b, 'chene', (x, 0.055, -0.29), (x, 0.055, 0.29), 0.105, 0.090, Y, M * 0.85, 0.014, rng)
        sculpture_pomme(b, (x, 1.28, -0.04), 0.044)
        q = np.array([(-0.046, 0.046), (0.046, 0.046), (0.046, -0.046), (-0.046, -0.046), (-0.046, 0.046)])
        for y in (0.16, 0.70, 1.22):
            bande(b, 'laiton', np.stack([q[:, 0] + x, np.full(5, y), q[:, 1] - 0.04], 1), unit(np.stack([q[:, 0], 0 * q[:, 0], q[:, 1]], 1)), 0.034, 0.004, OR, caps=False)
    # le panneau rouge, son cadre et la tour
    for k in range(5):
        y = 0.46 + 0.125 * k
        planche(b, 'chene', (-0.955, y, -0.055), (0.955, y, -0.055), 0.122, 0.022, Z, tints(rng, (0.70, 0.17, 0.155), 0.05), 0.003, rng, use=0.25)
        planche(b, 'chene', (0.955, y, -0.080), (-0.955, y, -0.080), 0.122, 0.022, -Z, tints(rng, M * 0.9, 0.07), 0.003, rng)
    poutre(b, 'chene', (-1.02, 1.085, -0.05), (1.02, 1.085, -0.05), 0.090, 0.060, Y, M, 0.010, rng)
    poutre(b, 'chene', (-1.0, 0.375, -0.05), (1.0, 0.375, -0.05), 0.080, 0.055, Y, M, 0.010, rng)
    poutre(b, 'chene', (-1.0, 0.13, 0.04), (1.0, 0.13, 0.04), 0.30, 0.040, Y, M * 0.92, 0.010, rng)
    frise(b, 2, 'merlons', (-0.955, 1.020, -0.041), (0.955, 1.020, -0.041), Z, 0.085, GRAVE[2])
    q = [(-0.30, 0.44, -0.0425), (0.30, 0.44, -0.0425), (0.30, 0.965, -0.0425), (-0.30, 0.965, -0.0425)]
    quad_cadre(b, 'laiton', q, X, 0.0, 0.014, OR)
    signe(b, 2, 'tour', (0, 0.70, -0.0425), Z, 0.42)
    # l'étagère des chapels
    planche(b, 'chene', (-0.98, 1.135, -0.04), (0.98, 1.135, -0.04), 0.30, 0.026, Y, M, 0.005, rng)
    for x in (-0.62, 0.0, 0.62):
        casque(b, (x, 1.196, -0.03), 12 if x else -8, 0.86)
    # quatre hallebardes dans leurs anneaux de laiton
    for i, x in enumerate((-0.84, -0.46, 0.46, 0.84)):
        s = -1 if x < 0 else 1
        hallebarde(b, (x, 0.155, 0.085), (x, 1.80 + 0.05 * (i % 2), 0.072), (s, 0, 0.12), rng, 0.92, tints(rng, (0.72, 0.20, 0.18) if i % 2 else M, 0.05), 0.72)
        for y in (0.375, 0.985):
            anneau(b, 'laiton', (x, y, 0.078), Y, 0.026, 0.0055, OR, 14, 6)
            poutre(b, 'laiton', (x, y, -0.03), (x, y, 0.054), 0.014, 0.014, Y, OR, 0.002)
    # deux écus au pied, trois épées pendues au panneau
    ecu(b, (-0.65, 0.425, 0.185), (0, 0.20, 1), 0.46, 0.60, 2, 'tour')
    ecu(b, (0.65, 0.425, 0.185), (0, 0.20, 1), 0.46, 0.60, 2, 'cles', (0.92, 0.86, 0.72), (0.44, 0.09, 0.07), parti=(0.60, 0.13, 0.115))
    for x in (-0.20, 0.0, 0.20):
        for w in (-0.030, 0.030):
            tournage(b, 'laiton', [(0.007, 0), (0.006, 0.050), (0.010, 0.054), (0, 0.058)], (x + w, 0.905, -0.030), Z, 7, OR)
        epee(b, (x, 1.045, 0.000), (0, -1, 0.02), Z, 0.84, rng, manche=(CUIR_ROUGE, CUIR, CUIR_ROUGE)[int(round(x * 5)) + 1])
    # le fanion du poste, la lanterne
    tube(b, 'chene', [(-1.0, 1.36, -0.04), (-1.0, 1.98, -0.04)], (0.012, 0.010), 7, tint=M, rng=rng)
    sculpture_pomme(b, (-1.0, 1.98, -0.04), 0.018)
    fanion(b, (-1.0, 1.95, -0.04), (-1, 0, 0.25), 0.40, 0.24, 2, 'tour', rng, tint=(0.50, 0.095, 0.080))
    tube(b, 'laiton', spline([(1.0, 1.20, 0.0), (1.05, 1.42, 0.05), (1.12, 1.44, 0.09)], 7), 0.0075, 6, tint=OR)
    b.merge(lanterne(2, 0.95, rng), (1.12, 1.43, 0.09))
    e.salir(0.14, 0.30)


def machoire(b, at, r, rng, normale=Z, dents=17):
    """Mâchoire de requin ouverte."""
    m = face(normale)
    o = Bag()
    for s, a0, a1, k in ((1, 14, 166, 1.0), (-1, 200, 340, 0.92)):
        a = np.radians(np.linspace(a0, a1, 13))
        p = np.stack([np.cos(a) * r * 1.12, np.sin(a) * r * k, 0.04 * r * np.cos(2 * a)], 1)
        tube(o, 'os', p, np.interp(np.linspace(0, 1, 13), (0, 0.5, 1), (0.7, 1.0, 0.7)) * r * 0.105, 7, flat=0.7, tint=(0.90, 0.88, 0.82), rng=rng)
        for rang, (n, h) in enumerate(((dents, 0.20), (dents - 1, 0.13))):
            t = np.linspace(0.05, 0.95, n)
            for q in t:
                j = q * 12
                i = int(j)
                c = p[i] * (1 - j + i) + p[min(i + 1, 12)] * (j - i)
                d = unit(-c * (1, 1, 0))
                u = np.array((-d[1], d[0], 0))
                big = r * h * (0.75 + 0.35 * np.sin(np.pi * q))
                z = np.array((0, 0, r * (0.05 - 0.07 * rang)))
                lame(o, np.array([(-0.42, 0), (0.42, 0), (0.0, 1.0)]) * big, c + d * r * 0.07 + z, u, d, 0.006, 0.3, 0.98, 1.0, 'os', (0, big * 0.3))
    for s in (-1, 1):
        boule(o, 'os', (s * r * 1.12, r * 0.02, 0), r * 0.14, (0.88, 0.86, 0.80), 8, 5)
    return b.merge(o, at, matrix=m)


def harponneurs(e):
    b, rng = e.partie(), e.rng
    D = np.asarray(DERIVE)
    for s in (-1, 1):                                                                                      # deux mâchoires de baleine dressées
        p = spline([(s * 0.86, 0.0, 0.02), (s * 1.04, 0.45, 0.02), (s * 1.02, 0.95, 0.0), (s * 0.84, 1.36, -0.02)], 15)
        sweep(b, 'os', p, np.array(((-1, 0), (-0.7, 0.55), (0, 0.8), (0.7, 0.55), (1, 0), (0.7, -0.55), (0, -0.8), (-0.7, -0.55))) * 0.066, Z, IVOIRE, rng, scale=np.interp(np.linspace(0, 1, 15), (0, 0.3, 0.8, 1), (1.20, 1.0, 0.74, 0.42))[:, None] * np.ones(2))
        poutre(b, 'bois', (s * 0.88, 0.055, -0.29), (s * 0.88, 0.055, 0.29), 0.13, 0.09, Y, D * 0.9, 0.018, rng, bouts=2)
        ligature(b, (s * 0.90, 0.13, 0.02), Y, 0.080, 0.08, 0.011, 0.95)
        frise_os(b, p, s)
    for y, z, r in ((0.98, 0.0, 0.040), (0.36, 0.02, 0.042)):
        tube(b, 'bois', [(-1.10, y, z), (0, y + 0.012, z), (1.10, y, z)], (r * 0.95, r, r * 0.9), 9, tint=tints(rng, D, 0.06), rng=rng)
        for s in (-1, 1):
            ligature(b, (s * (1.025 if y > 0.5 else 1.015), y, z), X, 0.055, 0.11, 0.011, 0.95)
    # harpons, trident et lance à découper
    for i, x in enumerate((-0.80, -0.55, 0.30, 0.62)):
        harpon(b, (x * 0.96, 0.02, -0.12), (x + 0.02, 1.36 + 0.06 * np.sin(i * 2), -0.050), rng, (0.3 * np.sin(i * 1.7), 0, 1), tints(rng, (0.96, 0.95, 0.92), 0.06), 0.42)
    trident(b, (0.88, 0.02, -0.12), (0.82, 1.42, -0.050), rng, (0.2, 0, 1), (0.92, 0.92, 0.90))
    for x in (-0.80, -0.55, 0.30, 0.62):                                                                      # des chevilles d'os les tiennent
        for w in (-0.034, 0.034):
            tube(b, 'os', [(x + w, 0.99, -0.01), (x + w, 1.035, -0.075)], (0.010, 0.007), 6, tint=IVOIRE)
    # la mâchoire de requin au milieu, deux haches d'abordage, le filet, les bouées
    cord(b, spline([(-0.30, 0.985, 0.045), (-0.20, 0.90, 0.075), (-0.125, 0.845, 0.085)], 7), 0.009, 5, 0.95)
    cord(b, spline([(0.06, 0.985, 0.045), (-0.03, 0.90, 0.075), (-0.115, 0.845, 0.085)], 7), 0.009, 5, 0.95)
    machoire(b, (-0.12, 0.66, 0.085), 0.175, rng)
    for x, tr in ((-0.42, -1), (0.46, 1)):
        for w in (-0.028, 0.028):
            tube(b, 'os', [(x + w, 0.965, 0.030), (x + w, 0.978, 0.105)], (0.010, 0.007), 6, tint=IVOIRE)
        hache(b, (x, 0.40, 0.095), (x, 1.015, 0.078), (tr, 0, 0), rng, 0.165, (0.88, 0.88, 0.86))
        lame(b, [(-0.012, 0.030), (-0.105, 0.0), (-0.012, -0.030)], (x, 0.982, 0.079), (tr, 0, 0), Y, 0.014, 0.3, 0.6)
    xs = np.linspace(0.18, 1.02, 13)
    rows = [np.stack([xs + 0.02 * np.sin(q * 5), np.interp(q, (0, 0.2, 1), (1.03, 0.99, 0.30)) + 0.05 * np.sin(np.pi * (xs - 0.18) / 0.84) * -q * 1.5, 0.050 + 0.055 * np.sin(q * 2.6) + 0.012 * np.sin(xs * 26 + q * 6)], 1) for q in np.linspace(0, 1, 10)]
    filet_jete(b, np.stack(rows, 1), flotteurs=(1, 3, 6, 9, 11), rng=rng)
    for (x, y, z), t, ax in (((0.16, 0.10, 0.22), ((0.58, 0.18, 0.14), (0.90, 0.89, 0.84)), (0.35, 0.9, 0.2)), ((0.36, 0.085, 0.24), ((0.22, 0.38, 0.47), (0.90, 0.89, 0.84)), (-0.9, 0.35, 0.3))):
        bouee(b, (x, y - 0.06, z), 0.080, 0.19, t, ax)
    for k in range(5):                                                                                       # la ligne de harpon, lovée dans sa baille
        a = np.linspace(0, 2 * np.pi, 23)
        r = 0.150 + 0.008 * (k % 2)
        cord(b, np.stack([np.sin(a) * r - 0.60, 0.235 + 0.022 * k + 0.004 * np.sin(3 * a), np.cos(a) * r + 0.13], 1), 0.0130, 6, 0.95 - 0.04 * k)
    b.merge(tonneau(0.185, 0.27, 14, 'bois', D, 'corde', rng, False, contenu=('corde', (0.7, 0.7, 0.7), 0.75)), (-0.60, 0.0, 0.13))
    aviron(b, (1.10, 0.02, 0.20), (0.99, 1.66, -0.02), rng, pale=(0.20, 0.32, 0.38))
    b.merge(lanterne(3, 1.0, rng), (-0.835, 1.345, 0.03))
    e.salir(0.14, 0.30, (0.66, 0.60, 0.52))


def frise_os(b, p, s):
    """Scrimshaw : une bande gravée au milieu de la mâchoire."""
    i = 6
    d = unit(p[i + 1] - p[i - 1])
    m = np.stack([np.cross(d, Z), d, Z], 1)
    a = np.linspace(-1.1, 1.1, 7)
    r = 0.058
    P = np.stack([np.stack([np.sin(a) * r * 1.02, np.full(7, y), np.cos(a) * r * 0.86], 1) for y in (0.13, -0.13)], 1) @ m.T + p[i]
    P = P + unit(P - p[i] - d * ((P - p[i]) @ d)[..., None]) * 0.003
    frise_sur(b, 3, 'vagues', np.swapaxes(P, 0, 1), GRAVE[3])
    return b


CHOIX = {'numero': 88, 'element': "Le râtelier d'armes", 'boite': (2.2, 1.2, 0.6), 'choix': {
    1: {'titre': 'Le râtelier du clan', 'texte': "poteaux à têtes de dragon, poutre de runes, lances, haches, boucliers ronds, peau de loup", 'fait': clan},
    2: {'titre': 'Le râtelier du guet', 'texte': "panneau rouge à la tour, hallebardes dans leurs anneaux, chapels de fer, épées et écus", 'fait': guet},
    3: {'titre': 'Le râtelier des harponneurs', 'texte': "mâchoires de baleine gravées, harpons, trident, haches d'abordage, mâchoire de requin", 'fait': harponneurs}}}

VUES = {'jeu': {'decor': 'rack'}, 'groupe': [('r0_0', 1.0)], 'rangs': [
    (640, [{'cap': 20, 'plongee': 8, 'marge': 1.05, 'large': 1.0}, {'scene': 1, 'cap': -18, 'plongee': 6, 'look': [0.22, 1.02, 0], 'half': 1.14, 'gens': [['villager', 1.62, 0.1, -80, 3, '']], 'large': 1.0}]),
    (420, [{'cap': 14, 'plongee': 10, 'look': [-0.62, 0.92, 0.05], 'half': 0.44, 'large': 1.0}, {'cap': -14, 'plongee': 10, 'look': [0.62, 0.92, 0.05], 'half': 0.44, 'large': 1.0},
           {'cap': 10, 'plongee': 14, 'look': [0.0, 0.42, 0.15], 'half': 0.44, 'large': 1.0}, {'cap': -156, 'plongee': 10, 'marge': 1.05, 'large': 1.0}])]}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
