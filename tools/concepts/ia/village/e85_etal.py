"""85. L'étal de marché : une table de 2.6 x 1 x 1.2 m, ses poteaux et sa toile jusqu'à 2.55 m, le marchand derrière (-z).
python e85_etal.py <dossier> [choix] [brouillon]"""
import sys

from atelier import *  # noqa: F401,F403
from objets import *  # noqa: F401,F403


def plateau(b, rng, x, y, z0, z1, mat, tint, planches=5, epais=0.045, bord=None):
    """Le dessus d'une table : des planches en long, de -x à x, entre z0 et z1 ; dessus à y."""
    w = (z1 - z0) / planches
    for k in range(planches):
        z = z0 + w * (k + 0.5)
        planche(b, mat, (-x + rng.uniform(-0.012, 0.012), y, z), (x + rng.uniform(-0.012, 0.012), y, z), w - 0.004, epais, Y, tints(rng, tint, 0.10), 0.005, rng, use=0.7)
    if bord:
        bande(b, bord[0], [(-x, y - epais / 2, z1 + 0.001), (x, y - epais / 2, z1 + 0.001)], Z, epais * 0.86, 0.006, bord[1])


def crochet(b, at, long=0.10, mat='forge', tint=FER):
    at = np.asarray(at, float)
    tube(b, mat, [at, at - Y * long * 0.55, at + (0, -long * 0.9, 0.018), at + (0, -long * 0.72, 0.040)], 0.0045, 5, tint=tint)
    return b


def lapin(b, at, rng, long=0.42, tint=(0.62, 0.56, 0.50), yaw=0.0):
    """Lièvre pendu par les pattes de derrière : l'accroche en « at »."""
    o = Bag()
    prof = [(0.030, 0.0), (0.045, 0.22), (0.105, 0.40), (0.092, 0.62), (0.060, 0.78), (0.070, 0.88), (0.030, 0.99)]
    c = [mix(np.asarray(tint), np.asarray((0.92, 0.90, 0.86)), q) for q in (0.1, 0, 0, 0.15, 0, 0, 0)]
    tournage(o, 'fourrure', [(r * long * 1.5, -t * long) for r, t in prof], cotes=10, tint=np.array(c)[:, :])
    for s in (-1, 1):
        tube(o, 'fourrure', [(s * 0.012, 0.02, 0), (s * 0.030, -long * 0.12, 0.01), (s * 0.045, -long * 0.34, 0.012)], (0.010, 0.016, 0.030), 6, tint=tint)
        tube(o, 'fourrure', [(s * 0.040, -long * 0.66, 0.03), (s * 0.045, -long * 0.86, 0.05)], (0.018, 0.010), 5, tint=tint)
        tube(o, 'fourrure', [(s * 0.018, -long * 0.96, 0.0), (s * 0.030, -long * 1.10, 0.012), (s * 0.034, -long * 1.24, 0.004)], (0.010, 0.017, 0.006), 5, flat=0.5, tint=np.asarray(tint) * 0.9)
    tour_de_corde(o, [(np.sin(a) * 0.022, 0.006, np.cos(a) * 0.016) for a in np.linspace(0, 6.28, 8)[:-1]], 0.0045, 2, 0.95, serre=(0, 0.008, 0))
    return b.merge(o, at, yaw)


def trappeur(e):
    """85.1 : chêne noirci, dragons au faîte, toile de laine rayée, fourrures, bois de cerf, couteaux et cornes."""
    b, rng = e.partie(), e.rng
    F = np.asarray(FUME)
    ya, yf, za, zf = 2.42, 2.06, -0.52, 0.66
    # quatre poteaux, les deux du fond montent en tête de dragon
    for s in (-1, 1):
        poutre(b, 'chene', (s * 1.22, 0, za), (s * 1.22, ya + 0.02, za), 0.105, 0.105, Z, tints(rng, F, 0.08), 0.012, rng, 0.6)
        poutre(b, 'chene', (s * 1.22, 0, 0.50), (s * 1.22, yf + 0.06, 0.62), 0.100, 0.100, Z, tints(rng, F, 0.08), 0.012, rng, 0.6)
        poutre(b, 'chene', (s * 1.22, ya - 0.05, za - 0.10), (s * 1.22, yf - 0.045, zf + 0.12), 0.075, 0.095, Y, tints(rng, F, 0.08), 0.010, rng, 0.6)
        sculpture(b, 'dragon', 'chene', (s * 1.22, yf + 0.005, zf + 0.08), (0, 0.42, 1), Y, 0.34, F * 1.05, 1500)
        yeux(b, (s * 1.22, yf + 0.005, zf + 0.08), (0, 0.42, 1), Y, 0.34, (0.80, 0.30, 0.08))
        for y in (0.22, 1.30):
            ligature(b, (s * 1.22, y, za if y > 1 else 0.51), Y, 0.055, 0.07, 0.009, 0.75, carre=(0.056, 0.056))
        poutre(b, 'chene', (s * 1.22, 0.42, za), (s * 1.22, 0.42, 0.55), 0.06, 0.08, Y, F * 0.9, 0.008, rng)
        poutre(b, 'chene', (s * 1.20, 1.60, za + 0.02), (s * 0.86, 2.00 + 0.30, za + 0.02), 0.055, 0.055, Z, F * 0.95, 0.008, rng)
    poutre(b, 'chene', (-1.34, ya + 0.045, za), (1.34, ya + 0.045, za), 0.085, 0.085, Y, F, 0.010, rng, 0.6, bouts=1)
    poutre(b, 'chene', (-1.34, yf + 0.030, zf - 0.02), (1.34, yf + 0.030, zf - 0.02), 0.070, 0.070, Y, F, 0.010, rng, 0.6, bouts=1)
    sculpture(b, 'corbeau', 'forge', (0.52, ya + 0.088, za), (-0.6, 0, 0.8), Y, 0.26, (0.30, 0.31, 0.35))
    # la toile : laine cendre et suie, son bord en loques
    g = [(0.66, 0.67, 0.68), (0.36, 0.37, 0.40)]
    auvent(b, ((-1.27, ya + 0.095, za), (1.27, ya + 0.095, za)), ((-1.27, yf + 0.072, zf), (1.27, yf + 0.072, zf)), g, 7, 0.075, 'laine', 0.24, 'loques', rng=rng)
    # la table : une façade sculptée
    plateau(b, rng, 1.30, 0.96, -0.40, 0.56, 'chene', F * 1.10, 5, 0.050)
    n = 13
    for k in range(n):                                                                                        # planches debout
        x = -1.17 + 2.34 * (k + 0.5) / n
        planche(b, 'chene', (x, 0.05 + rng.uniform(0, 0.03), 0.515), (x, 0.91, 0.515), 2.34 / n - 0.004, 0.028, Z, tints(rng, F * 0.94, 0.13), 0.005, rng)
    frise(b, 1, 'corbeaux', (-1.17, 0.80, 0.519), (1.17, 0.80, 0.519), Z, 0.150, GRAVE[1], retrait=0.004)
    frise(b, 1, 'tresse', (-1.17, 0.19, 0.519), (1.17, 0.19, 0.519), Z, 0.110, GRAVE[1], retrait=0.004)
    for y in (0.710, 0.262):
        poutre(b, 'chene', (-1.18, y, 0.525), (1.18, y, 0.525), 0.030, 0.026, Y, F * 0.8, 0.005, rng)
    for s in (-0.60, 0.60):
        signe(b, 1, 'betes', (s, 0.49, 0.519), Z, 0.36, tint=ARGENT)
    bouclier_rond(b, (0, 0.50, 0.545), Z, 0.235, rng, (0.36, 0.105, 0.095), (0.30, 0.31, 0.34))
    # sur la table : fourrures, cornes, couteaux, un pain de cire
    ballot_de_peaux(b, (-1.08, 1.045, -0.24), (-0.42, 1.045, -0.20), 0.085, rng, (1.0, 0.96, 0.92))
    ballot_de_peaux(b, (-1.02, 1.045, -0.05), (-0.40, 1.045, -0.02), 0.085, rng, (0.62, 0.60, 0.62))
    ballot_de_peaux(b, (-1.05, 1.185, -0.15), (-0.42, 1.185, -0.12), 0.080, rng, (0.92, 0.74, 0.58))
    laine = Bag()
    drap = np.stack([np.stack([np.full(9, x), np.array((0.966, 0.968, 0.967, 0.966, 0.962, 0.90, 0.78, 0.66, 0.60)), np.array((-0.34, -0.05, 0.25, 0.50, 0.575, 0.590, 0.594, 0.592, 0.596)) + 0.006 * np.sin(x * 40)], 1) for x in np.linspace(0.38, 1.12, 13)], 0)
    sheet(laine, 'laine', drap, (0.44, 0.14, 0.125))
    b.merge(laine)
    frange = drap[:, -1]
    cartes(b, 'poils', frange, -Y, X, 0.05, (0, 1, 2, 3), (0.44, 0.14, 0.125), rng, Z, 0.05, 1.6)
    for k, (x, l) in enumerate(((0.50, 0.30), (0.62, 0.26), (0.73, 0.34))):
        couteau(b, (x, 0.978, 0.40), (rng.uniform(-0.05, 0.05), 0, -1), l, Y, ('os' if k % 2 else 'chene', IVOIRE if k % 2 else VIEUX))
    fer_de_hache(b, (0.92, 0.984, -0.02), (0.15, 0, 1), (1, 0, -0.1), Y, 0.17, rng)
    tube(b, 'chene', [(0.90, 0.986, -0.10), (0.94, 0.986, 0.18), (0.99, 0.986, 0.42)], (0.013, 0.013, 0.015), 7, tint=np.clip(F * 1.6, 0, 1), rng=rng)
    corne(b, (0.98, 1.00, -0.26), (-0.75, 0.0, -0.2), 0.30, 0.034, Y)
    corne(b, (0.62, 1.00, -0.16), (-0.75, 0.0, 0.25), 0.27, 0.031, Y)
    o = tonneau(0.135, 0.24, 12, 'chene', F * 1.1, 'fer', rng, False, contenu=('lisse', (0.94, 0.88, 0.74), 0.9))
    b.merge(o, (0.21, 0.962, -0.20))
    bougie(b, (0.18, 0.962, 0.10), 0.11, 0.020, ('forge', FER))
    # pendus sous la toile : peaux, lièvres, tresse d'ail, lanterne
    y = yf - 0.02
    for x, t in ((-1.02, (0.72, 0.66, 0.60)), (-0.74, (0.50, 0.44, 0.40))):
        crochet(b, (x, y, zf - 0.03), 0.09)
        lapin(b, (x, y - 0.075, zf - 0.03), rng, 0.40, t, rng.uniform(-25, 25))
    for x, w, t, d in ((-0.62, 0.52, (1.0, 0.98, 0.95), (0.62, 0.62, 0.64)), (0.10, 0.50, (0.98, 0.78, 0.62), (0.66, 0.48, 0.36)), (0.80, 0.50, (0.86, 0.86, 0.90), (0.46, 0.46, 0.50))):
        peau(b, [(x, ya + 0.02, za + 0.060), (x, ya - 0.35, za + 0.075), (x, ya - 0.75, za + 0.060), (x, ya - 1.12, za + 0.070)], [Z] * 4, w * 0.62, t, d, rng, tombe=0.0)
    b.merge(lanterne(1, 1.25, rng), (0.98, y - 0.01, zf - 0.03))
    bois_de_cerf(b, (0.0, yf + 0.19, zf + 0.04), 0.40)
    # au pied : un sac, une peau roulée
    b.merge(sac(0.17, 0.46, rng, tint=(0.68, 0.67, 0.66)), (-0.98, 0, 0.74), roll=5, yaw=20)
    e.salir(0.20, 0.45)


def bouclier_rond(b, at, normale, r, rng, teinte_a=GARANCE, teinte_b=SUIE, cercle=('forge', FER), quartiers=4):
    """Bouclier rond peint en quartiers, son umbo et son cercle."""
    m = face(normale)
    o = Bag()
    n = 24
    a = np.linspace(0, 2 * np.pi, n + 1)
    for k in range(n):
        c = teinte_a if (k * quartiers // n) % 2 == 0 else teinte_b
        q = np.stack([np.stack([np.sin(a[k:k + 2]) * g, np.cos(a[k:k + 2]) * g, np.full(2, 0.030 * (1 - (g / r) ** 2))], 1) for g in (r * 0.24, r * 0.62, r)], 1)
        grid(o, 'chene', q, q[..., (1, 0)] / TILE['chene'], np.broadcast_to(np.asarray(teinte(c)) * 1.25, q.shape), np.broadcast_to(Z, q.shape), True)
    p = np.stack([np.sin(a) * r, np.cos(a) * r, 0 * a], 1)
    bande(o, cercle[0], p, unit(p), 0.030, 0.007, cercle[1], caps=False)
    tournage(o, cercle[0], [(r * 0.34, 0.0), (r * 0.34, 0.010), (r * 0.25, 0.016), (r * 0.20, 0.050), (r * 0.10, 0.070), (0, 0.074)], (0, 0, 0.020), Z, 14, np.clip(teinte(cercle[1]) * 1.25, 0, 1))
    for k in range(8):
        t = 2 * np.pi * (k + 0.5) / 8
        rivet(o, (np.sin(t) * r * 0.90, np.cos(t) * r * 0.90, 0.010), Z, 0.009)
    return b.merge(o, at, matrix=m)


def citrouille(b, at, r, rng, tint=(0.72, 0.38, 0.14)):
    """Courge à côtes, sa queue sèche."""
    a = np.linspace(0, 2 * np.pi, 31)
    t = np.linspace(0.12, np.pi - 0.04, 9)
    cote = 1 - 0.10 * np.abs(np.cos(a * 5)) ** 3
    c = tints(rng, tint, 0.10)
    P = np.stack([np.stack([np.sin(a) * np.sin(q) * r * cote, np.full(31, r * 0.74 * (1 + np.cos(q)) - (0.10 * r if q < 0.3 else 0)), np.cos(a) * np.sin(q) * r * cote], 1) for q in t], 1) + np.asarray(at, float)
    N = unit(P - np.asarray(at, float) - (0, r * 0.74, 0))
    grid(b, 'lisse', P, np.stack(np.meshgrid(a / 6, t / 3, indexing='ij'), -1), np.clip(c * (0.72 + 0.34 * (cote - 0.9) / 0.1)[:, None, None] * np.ones(P.shape), 0, 1), N, np.dot(np.cross(P[1, 4] - P[0, 4], P[0, 5] - P[0, 4]), N[0, 4]) > 0)
    p = np.asarray(at, float) + (0, r * 1.36, 0)
    tube(b, 'chene', [p, p + (0.004, r * 0.22, 0), p + (0.018, r * 0.42, 0.006)], (r * 0.13, r * 0.075, r * 0.10), 6, tint=(0.62, 0.68, 0.42))
    return b


def marchand(e):
    """85.2 : bois miel, laiton, toile rouge et crème crénelée, gradins de fruits, pains et fromages, balance."""
    b, rng = e.partie(), e.rng
    M = np.asarray(MIEL)
    ya, yf, za, zf = 2.44, 2.10, -0.52, 0.66
    for s in (-1, 1):
        for z, y in ((za, ya), (0.56, yf)):
            poutre(b, 'chene', (s * 1.22, 0.10, z), (s * 1.22, y, z), 0.085, 0.085, Z, tints(rng, M, 0.06), 0.014, rng, 0.4)
            block(b, 'chene', (s * 1.22, 0.05, z), (0.13, 0.10, 0.13), M * 0.8, None, 0.012)
            for q in (0.14, 1.02, 1.85):
                p = np.array([(-0.043, 0.043), (0.043, 0.043), (0.043, -0.043), (-0.043, -0.043), (-0.043, 0.043)])
                bande(b, 'laiton', np.stack([p[:, 0] + s * 1.22, np.full(5, q), p[:, 1] + z], 1), unit(np.stack([p[:, 0], 0 * p[:, 0], p[:, 1]], 1)), 0.030, 0.004, OR, caps=False)
        poutre(b, 'chene', (s * 1.22, ya - 0.05, za), (s * 1.22, yf - 0.05, 0.60), 0.060, 0.075, Y, M, 0.010, rng)
        sculpture_pomme(b, (s * 1.22, ya + 0.02, za), 0.045)
        sculpture_pomme(b, (s * 1.22, yf + 0.045, 0.62), 0.045)
    poutre(b, 'chene', (-1.28, ya + 0.0, za), (1.28, ya + 0.0, za), 0.065, 0.065, Y, M, 0.010, rng, bouts=1)
    poutre(b, 'chene', (-1.28, yf + 0.0, zf - 0.04), (1.28, yf + 0.0, zf - 0.04), 0.060, 0.060, Y, M, 0.010, rng, bouts=1)
    rouge, creme = (0.56, 0.105, 0.090), (0.92, 0.87, 0.76)
    auvent(b, ((-1.27, ya + 0.045, za), (1.27, ya + 0.045, za)), ((-1.27, yf + 0.045, zf), (1.27, yf + 0.045, zf)), [rouge, creme], 9, 0.045, 'laine', 0.22, 'creneau', bord=('laiton', OR, 0.006), rng=rng)
    # la table : panneaux à arcades, une nappe courte
    plateau(b, rng, 1.30, 0.92, -0.42, 0.54, 'chene', M, 5, 0.045, ('laiton', VIEIL_OR))
    for k in range(4):
        x0, x1 = -1.17 + 2.34 * k / 4 + 0.018, -1.17 + 2.34 * (k + 1) / 4 - 0.018
        q = [(x0, 0.13, 0.480), (x1, 0.13, 0.480), (x1, 0.855, 0.480), (x0, 0.855, 0.480)]
        quad(b, 'chene', *q, (0.70, 0.17, 0.155) if k % 2 == 0 else M * 0.92)
        quad_cadre(b, 'laiton', [np.asarray(p) + (0, 0, 0.001) for p in q], X, 0.045, 0.012, OR)
        signe(b, 2, ('tour', 'soleil', 'cles', 'tour')[k], ((x0 + x1) / 2, 0.47, 0.482), Z, 0.34, tint=DORE if k % 2 == 0 else (0.46, 0.10, 0.08))
    for k in range(5):
        x = -1.17 + 2.34 * k / 4
        poutre(b, 'chene', (x, 0.10, 0.490), (x, 0.875, 0.490), 0.055, 0.050, Z, M * 0.9, 0.010, rng)
    poutre(b, 'chene', (-1.22, 0.11, 0.490), (1.22, 0.11, 0.490), 0.050, 0.075, Y, M * 0.8, 0.010, rng)
    frise(b, 2, 'merlons', (-1.20, 0.842, 0.518), (1.20, 0.842, 0.518), Z, 0.095, GRAVE[2])
    # les gradins : trois rangs de cagettes penchées
    y0 = 0.945
    for yy, z0, z1 in ((0.125, -0.36, 0.165), (0.255, -0.36, -0.095)):                                      # les marches, bordées de rouge
        planche(b, 'chene', (-1.21, y0 + yy, (z0 + z1) / 2), (-0.13, y0 + yy, (z0 + z1) / 2), z1 - z0, 0.018, Y, M * 0.95, 0.003, rng)
        planche(b, 'chene', (-1.205, y0 + yy / 2 - 0.01, z1 - 0.012), (-0.135, y0 + yy / 2 - 0.01, z1 - 0.012), yy - 0.018, 0.016, Z, (0.70, 0.17, 0.155), 0.003, rng)
        for s, x in ((-1, -1.205), (1, -0.135)):
            planche(b, 'chene', (x, y0 + yy / 2 - 0.01, z0), (x, y0 + yy / 2 - 0.01, z1 - 0.004), yy - 0.018, 0.016, (s, 0, 0), M * 0.88, 0.003, rng)
    boites = (('pommes', -0.94, 0), ('choux', -0.40, 0), ('carottes', -0.94, 1), ('poires', -0.40, 1), ('citrouilles', -0.94, 2), ('oignons', -0.40, 2))
    for quoi, x, k in boites:
        yy, zz = (0.0, 0.13, 0.26)[k], (0.30, 0.04, -0.22)[k]
        o = caisse(0.51, 0.095, 0.25, rng, 'chene', M * 1.06, 1, 0.002, 0.012, 0.026, couvercle=False)
        if quoi == 'pommes':
            tas(o, pomme(), (0, 0.065, 0), (0.22, 0.09), 0.038, rng, 2, 0.94)
        elif quoi == 'choux':
            for i in range(3):
                chou(o, (-0.155 + 0.155 * i, 0.115, 0.0), 0.080, rng)
        elif quoi == 'poires':
            tas(o, legume(((0.62, 0.62, 0.20), (0.70, 0.60, 0.24), (0.56, 0.58, 0.18)), 1.15), (0, 0.065, 0), (0.22, 0.09), 0.036, rng, 2, 0.94)
        elif quoi == 'oignons':
            tas(o, legume(((0.72, 0.48, 0.26), (0.62, 0.30, 0.26), (0.80, 0.60, 0.36)), 0.9), (0, 0.065, 0), (0.22, 0.09), 0.034, rng, 2, 0.94)
        elif quoi == 'citrouilles':
            for i, r_ in enumerate((0.082, 0.070, 0.078)):
                citrouille(o, (-0.16 + 0.16 * i, 0.055, 0.0), r_, rng)
        else:
            tas_plat(o, 'lisse', (-0.24, 0.24), (-0.11, 0.11), 0.05, (0.40, 0.20, 0.08), rng, 0.01)
            for i in range(17):
                p = np.array((-0.22 + 0.44 * i / 16, 0.088 + 0.022 * (i % 2), -0.09))
                d = np.array((rng.uniform(-0.12, 0.12), 0.05, 1.0))
                tube(o, 'lisse', [p, p + d * 0.10, p + d * 0.19], (0.017, 0.013, 0.003), 7, tint=tints(rng, (0.74, 0.34, 0.10), 0.1))
                bouchon(o, p, (0, 0.4, -1), rng, 0.09, (0.34, 0.50, 0.20), 'herbe', (0, 1), 0.3) if i % 2 == 0 else None
        b.merge(o, (x, y0 + yy, zz), pitch=14)
    # à droite : pains, fromages, œufs, la balance et la caisse du marchand
    for x, z, yw in ((0.36, 0.40, 15), (0.52, 0.37, -8), (0.43, 0.24, 80)):
        pain(b, (x, 0.945, z), 0.24, 0.12, 0.09, yw, rng)
    fromage(b, (0.42, 0.945, -0.08), 0.13, 0.085, 30, rng)
    fromage(b, (0.40, 1.030, -0.09), 0.105, 0.070, 200, rng, (0.86, 0.60, 0.30))
    balance(b, (0.98, 0.945, 0.30), 0.44, 0.36, -10)
    coffret(b, (0.94, 0.945, -0.10), 0.30, 0.17, 0.19, rng, -14)
    o = panier(0.120, 0.11, rng, 1.15, True, 1.0)
    tas_plat(o, 'paille', (-0.07, 0.07), (-0.07, 0.07), 0.060, (1.0, 0.95, 0.8), rng, 0.01)
    for i in range(9):
        a = i * 2.4
        boule(o, 'lisse', (np.sin(a) * 0.028 * np.sqrt(i), 0.085, np.cos(a) * 0.028 * np.sqrt(i)), 0.024, tints(rng, (0.90, 0.80, 0.68), 0.08), 8, 5, 1.25)
    b.merge(o, (0.70, 0.945, 0.10), yaw=30)
    cruche(b, (0.68, 0.945, -0.28), 0.085, 0.23, (0.88, 0.78, 0.60), yaw=40)
    # l'enseigne, la guirlande d'aulx et de saucissons
    for s in (-0.20, 0.20):
        chaine(b, (s, yf - 0.03, zf - 0.02), (s, yf - 0.20, zf - 0.02), 0.0, 0.034, 0.004, 'laiton', OR)
    for s in (1, -1):
        q = [(s * x, y, zf - 0.02 + s * 0.012) for x, y in ((-0.30, 1.655), (0.30, 1.655), (0.30, 1.90), (-0.30, 1.90))]
        quad(b, 'chene', *q, (0.66, 0.165, 0.150))
        quad_cadre(b, 'laiton', [np.asarray(p) + (0, 0, s * 0.001) for p in q], X * s, 0.012, 0.012, OR)
        signe(b, 2, 'balance', (0, 1.778, zf - 0.02 + s * 0.013), (0, 0, s), 0.20)
    for u, v in (((-0.30, 1.655), (0.30, 1.655)), ((-0.30, 1.90), (0.30, 1.90))):
        poutre(b, 'chene', (*u, zf - 0.02), (*v, zf - 0.02), 0.024, 0.030, Y, M * 0.8, 0.004)
    for x in (-0.98, -0.80, -0.62):
        crochet(b, (x, yf - 0.03, zf - 0.04), 0.07, 'laiton', OR)
        if x == -0.80:
            for i in range(9):                                                                           # une tresse d'ail
                boule(b, 'lisse', (x + 0.022 * np.sin(i * 2.2), yf - 0.12 - 0.034 * i, zf - 0.04 + 0.020 * np.cos(i * 2.2)), 0.026, tints(rng, (0.94, 0.90, 0.84), 0.05), 8, 5, 0.95)
            cord(b, [(x, yf - 0.08, zf - 0.04), (x, yf - 0.44, zf - 0.04)], 0.010, 5, 0.9)
        else:
            for i in range(3):
                p = np.array((x + (i - 1) * 0.036, yf - 0.10, zf - 0.04))
                tube(b, 'lisse', spline([p, p + (0, -0.03, 0), p + (0.004 * (i - 1), -0.13, 0.004), p + (0.002, -0.245, 0), p + (0.0, -0.262, 0)], 9), (0.004, 0.017, 0.020, 0.018, 0.004), 7, tint=tints(rng, (0.48, 0.20, 0.15), 0.12))
    b.merge(lanterne(2, 1.15, rng), (0.92, yf - 0.03, zf - 0.04))
    # au pied : paniers et sac de blé
    o = panier(0.18, 0.24, rng, 1.2, True, 0.95)
    tas(o, pomme(), (0, 0.19, 0), (0.12, 0.12), 0.040, rng, 2, 0.94)
    b.merge(o, (-0.98, 0, 0.76), yaw=20)
    b.merge(sac(0.165, 0.40, rng, tint=LIN, ouvert=('grains', (1.0, 0.90, 0.68), 0.07)), (0.98, 0, 0.75))
    e.salir(0.18, 0.35)


def poissonnier(e):
    """85.3 : une coque retournée pour table, côtes de baleine et avirons, voile rapiécée, la pêche du jour."""
    b, rng = e.partie(), e.rng
    D = np.asarray(DERIVE)
    ya, yf, za, zf = 2.42, 2.04, -0.50, 0.66
    # deux côtes de baleine devant, deux avirons derrière
    for s in (-1, 1):
        p = spline([(s * 1.18, 0.0, 0.52), (s * 1.30, 0.70, 0.60), (s * 1.27, 1.45, 0.66), (s * 1.10, yf + 0.02, 0.64), (s * 0.94, yf + 0.20, 0.60)], 15)
        sweep(b, 'os', p, np.array(((-1, 0), (-0.7, 0.55), (0, 0.8), (0.7, 0.55), (1, 0), (0.7, -0.55), (0, -0.8), (-0.7, -0.55))) * 0.058, Z, IVOIRE, rng, scale=np.interp(np.linspace(0, 1, 15), (0, 0.3, 0.8, 1), (1.15, 1.0, 0.78, 0.45))[:, None] * np.ones(2))
        ligature(b, p[11], unit(p[12] - p[10]), 0.046, 0.09, 0.011, 0.9)
        aviron(b, (s * 1.20, 0.02, za), (s * 1.16, ya + 0.24, za), rng, tint=(0.80, 0.80, 0.78), pale=(0.20, 0.32, 0.38))
        poutre(b, 'bois', (s * 1.24, 0, za + 0.05), (s * 1.18, ya, za + 0.05), 0.075, 0.075, Z, D * 0.95, 0.012, rng)
        for y in (0.60, 1.90):
            ligature(b, (s * (1.225 if y < 1 else 1.193), y, za + 0.025), Y, 0.055, 0.07, 0.010, 0.9, carre=(0.045, 0.062))
        poutre(b, 'bois', (s * 1.18, ya - 0.06, za), (s * 1.12, yf - 0.03, 0.66), 0.055, 0.060, Y, D, 0.010, rng)
    tube(b, 'bois', [(-1.34, ya + 0.02, za), (0, ya - 0.005, za), (1.34, ya + 0.015, za)], (0.036, 0.040, 0.034), 9, tint=D, rng=rng)
    tube(b, 'bois', [(-1.34, yf + 0.02, zf), (0, yf - 0.01, zf), (1.34, yf + 0.02, zf)], (0.034, 0.038, 0.032), 9, tint=D, rng=rng)
    # la voile rapiécée
    P = auvent(b, ((-1.27, ya + 0.060, za), (1.27, ya + 0.060, za)), ((-1.27, yf + 0.060, zf + 0.01), (1.27, yf + 0.060, zf + 0.01)), [(0.80, 0.78, 0.71), (0.74, 0.73, 0.68), (0.82, 0.79, 0.70)], 7, 0.10, 'toile', 0.17, 'loques', rng=rng)
    N_ = unit(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)))
    N_ = np.where(N_[..., 1:2] < 0, -N_, N_)
    for i, j, w, h, c in ((5, 2, 5, 2, (0.24, 0.38, 0.44)), (26, 1, 6, 2, (0.56, 0.24, 0.19)), (33, 3, 5, 2, (0.62, 0.58, 0.48))):
        q = P[i:i + w, j:j + h + 1] + N_[i:i + w, j:j + h + 1] * 0.006
        sheet(b, 'toile', q[::-1], c)
        r = np.vstack([q[:, 0], q[-1, 1:], q[::-1, -1][1:], q[0, ::-1][1:]])
        cord(b, r + (0, 0.002, 0), 0.0035, 4, 0.75)
    # la table : une coque retournée sur deux tréteaux, un tablier à clins
    xs = 1.28
    for k in range(5):
        z = -0.40 + 0.98 * (k + 0.5) / 5
        planche(b, 'bois', (-xs + rng.uniform(-0.03, 0.03), 0.92, z), (xs + rng.uniform(-0.03, 0.03), 0.92, z), 0.98 / 5 - 0.006, 0.04, Y, tints(rng, D * 1.05, 0.12), 0.006, rng, use=0.8)
    for r_ in range(4):
        y0, y1 = 0.13 + 0.190 * r_, 0.13 + 0.190 * (r_ + 1) + 0.020
        zz = 0.500 - 0.012 * (3 - r_) + 0.024
        t = [(0.42, 0.52, 0.55), (0.80, 0.84, 0.86), (0.80, 0.84, 0.86), (0.42, 0.52, 0.55)][r_]
        for s in (-1, 1):
            planche(b, 'bois', (min(s * 1.17, 0), (y0 + y1) / 2, zz), (max(s * 1.17, 0), (y0 + y1) / 2, zz), y1 - y0, 0.022, (0, -0.12, 1), tints(rng, t, 0.08), 0.004, rng, use=0.9)
        rivets(b, [(x, y1 - 0.022, zz + 0.006) for x in np.linspace(-1.10, 1.10, 9)], Z, 0.007, mat='laiton', tint=BRONZE)
    for x in (-1.12, 0, 1.12):
        poutre(b, 'bois', (x, 0, 0.44), (x, 0.90, 0.44), 0.075, 0.075, Z, D * 0.85, 0.010, rng)
        poutre(b, 'bois', (x, 0, -0.36), (x, 0.90, -0.32), 0.075, 0.075, Z, D * 0.85, 0.010, rng)
        poutre(b, 'bois', (x, 0.30, -0.35), (x, 0.30, 0.44), 0.050, 0.065, Y, D * 0.8, 0.010, rng)
    cord(b, [(x, 0.845 - 0.050 * np.sin(np.pi * ((x + 1.2) % 0.6) / 0.6), 0.552) for x in np.linspace(-1.2, 1.2, 41)], 0.013, 6, 0.95)
    for x in (-1.2, -0.6, 0, 0.6, 1.2):
        boule(b, 'bois', (x, 0.850, 0.565), 0.034, tints(rng, (0.84, 0.70, 0.56), 0.1), 9, 5, 0.85)
    # sur la table : trois claies de poissons sur la glace, coquilles, crabes, une planche à découper
    for x, n_, t in ((-0.92, 5, (0.58, 0.72, 0.80)), (-0.28, 4, (0.72, 0.52, 0.42))):
        o = caisse(0.58, 0.10, 0.62, rng, 'bois', D * 1.02, 1, 0.01, 0.012, 0.03, couvercle=False)
        tas_plat(o, 'verre', (-0.27, 0.27), (-0.29, 0.29), 0.080, (0.80, 0.92, 0.95), rng, 0.015)
        for _ in range(26):
            block(o, 'glacis', (rng.uniform(-0.25, 0.25), 0.090, rng.uniform(-0.27, 0.27)), rng.uniform(0.02, 0.045, 3), (0.80, 0.92, 0.96), turn(*rng.uniform(0, 360, 3)), 0.004)
        for i in range(n_):
            q = -0.235 + 0.47 * i / (n_ - 1)
            poisson(o, (q, 0.115 + 0.012 * (i % 2), rng.uniform(-0.02, 0.02)), (rng.uniform(-0.10, 0.10), 0.03, 1 if i % 2 else -1), (1, 0.18, 0), 0.54 * rng.uniform(0.9, 1.05), t, (1.0, 1.0, 1.0), rng, 1.05 if n_ == 5 else 1.35)
        for i in range(6):
            bouchon(o, (rng.uniform(-0.26, 0.26), 0.085, rng.choice((-0.27, 0.27))), Y, rng, 0.10, (0.24, 0.36, 0.20), 'herbe', (0, 1), 0.9)
        b.merge(o, (x, 0.945, 0.10), pitch=9, yaw=rng.uniform(-2, 2))
    planche(b, 'bois', (0.16, 0.972, 0.24), (0.66, 0.972, 0.28), 0.27, 0.030, Y, (1.0, 0.98, 0.94), 0.008, rng)
    poisson(b, (0.40, 1.008, 0.27), (1, 0, 0.08), (0, 0.12, -1), 0.44, (0.66, 0.74, 0.78), (1, 1, 1), rng, 1.2)
    couteau(b, (0.62, 0.996, 0.40), (-1, 0, -0.12), 0.27, Y, ('os', IVOIRE), ('laiton', BRONZE))
    crabe(b, (0.30, 0.945, -0.12), 0.17, 25)
    crabe(b, (0.52, 0.945, -0.24), 0.15, -40)
    o = panier(0.165, 0.13, rng, 1.2, False, 0.9)
    tas_plat(o, 'roc', (-0.10, 0.10), (-0.10, 0.10), 0.09, (0.20, 0.22, 0.27), rng, 0.02)
    for _ in range(38):
        q, a = 0.135 * np.sqrt(rng.random()), rng.uniform(0, 6.28)
        d = unit(rng.normal(size=3) * (1, 0.45, 1))
        tournage(o, 'glacis', np.array([(0, -0.036), (0.012, -0.022), (0.016, 0.006), (0.010, 0.028), (0, 0.036)]), (np.sin(a) * q, 0.115 + 0.03 * (1 - q / 0.135), np.cos(a) * q), d, 6, np.asarray((0.15, 0.18, 0.27)) * rng.uniform(0.8, 1.4))
    b.merge(o, (0.98, 0.945, 0.26))
    for x, z, k, yw in ((0.80, 0.02, 0.085, 0), (0.98, -0.06, 0.075, 1), (0.90, -0.20, 0.080, 2), (1.10, -0.18, 0.070, 3)):
        coquille(b, (x, 0.952, z), (0.1 * (yw - 1.5), 1, 0.25), k, tint=((0.92, 0.80, 0.70), (0.84, 0.66, 0.58), (0.95, 0.90, 0.82), (0.70, 0.62, 0.62))[yw])
    # pendus : poissons secs, flotteurs-lanternes, une nasse, le filet
    for i, x in enumerate((-0.98, -0.80, -0.62, -0.44, -0.26)):
        cord(b, [(x, yf + 0.03, zf), (x, yf - 0.06, zf)], 0.004, 4, 0.9)
        poisson(b, (x, yf - 0.06 - 0.165, zf), (0.04, 1, 0), (1, 0, 0.3 * (-1) ** i), 0.33 * rng.uniform(0.9, 1.1), (0.72, 0.60, 0.44), (0.90, 0.80, 0.60), rng, 0.8)
    b.merge(lanterne(3, 1.35, rng), (0.40, yf - 0.01, zf))
    b.merge(lanterne(3, 1.0, rng, False), (0.62, yf - 0.03, zf))
    xs_ = np.linspace(0.75, 1.32, 10)
    filet_jete(b, np.stack([np.stack([xs_ + 0.03 * np.sin(q * 4), ya - 0.02 - 1.25 * q + 0.05 * np.sin(xs_ * 14) * q, np.full(10, za - 0.055) - 0.02 * np.sin(xs_ * 22 + q * 5)], 1) for q in np.linspace(0, 1, 9)], 1)[::-1], flotteurs=(1, 3, 5, 7), rng=rng)
    # au pied : un tonneau de sel, la nasse, une corde lovée
    o = tonneau(0.20, 0.50, 14, 'bois', D, 'corde', rng, False, contenu=('grains', (1.0, 1.0, 1.0), 0.90))
    b.merge(o, (-1.02, 0, 0.80))
    nasse(b, (0.98, 0, 0.82), 0.50, 0.19, rng, yaw=-12)
    for k in range(4):
        a = np.linspace(0, 2 * np.pi, 21)
        r = 0.15 + 0.010 * (k % 2)
        cord(b, np.stack([np.sin(a) * r - 0.62, 0.015 + 0.022 * k + 0.004 * np.sin(3 * a), np.cos(a) * r + 0.80], 1), 0.0135, 6, 0.95 - 0.05 * k)
    e.salir(0.20, 0.35, (0.66, 0.60, 0.52))


CHOIX = {'numero': 85, 'element': "L'étal de marché", 'boite': (2.6, 2.55, 1.2), 'choix': {
    1: {'titre': "L'étal du trappeur", 'texte': "chêne noirci à têtes de dragon, laine rayée en loques, fourrures, gibier, cornes et couteaux", 'fait': trappeur},
    2: {'titre': "L'étal du marchand", 'texte': "toile rouge et crème crénelée, gradins de fruits et légumes, pains, fromages, balance et enseigne", 'fait': marchand},
    3: {'titre': "L'étal du poissonnier", 'texte': "côtes de baleine et avirons, voile rapiécée, poissons sur la glace, crabes, coquilles et flotteurs", 'fait': poissonnier}}}

VUES = {'jeu': {'decor': 'stall'}, 'groupe': [('r0_0', 1.0)], 'rangs': [
    (720, [{'cap': 24, 'plongee': 9, 'marge': 1.04, 'large': 1.0}, {'scene': 1, 'cap': -20, 'plongee': 6, 'look': [0.24, 1.25, 0], 'half': 1.44, 'gens': [['villager', 0.25, -0.86, 0, 4, ''], ['villager', 1.86, 0.72, -118, 2, '']], 'large': 1.0}]),
    (440, [{'cap': 8, 'plongee': 24, 'look': [-0.62, 1.10, 0.1], 'half': 0.46, 'large': 1.0}, {'cap': 8, 'plongee': 22, 'look': [0.68, 1.10, 0.1], 'half': 0.46, 'large': 1.0},
           {'cap': -28, 'plongee': 4, 'look': [-0.60, 1.86, 0.5], 'half': 0.46, 'large': 1.0}, {'cap': -150, 'plongee': 12, 'marge': 1.04, 'large': 1.0}])]}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
