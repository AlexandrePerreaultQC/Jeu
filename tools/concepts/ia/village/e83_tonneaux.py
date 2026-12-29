"""83. Les tonneaux : un groupe de trois, dans une boîte de 1.9 x 0.95 x 0.65 m.
python e83_tonneaux.py <dossier> [choix] [brouillon]"""
import sys

from atelier import *  # noqa: F401,F403
from objets import *  # noqa: F401,F403

COUCHE = np.stack([X, Z, -Y], 1)                                                            # un tonneau debout devient couché, son dessus vers l'avant


def berceau(b, rng, x, large, y, z, mat, tint, creux, tete=None, tete_tint=None, haut=0.10, yeux_=None):
    """Une traverse creusée qui porte un tonneau couché ; tete : la sculpture de ses deux bouts."""
    e = 0.085
    xs = np.linspace(-large / 2, large / 2, 9)
    top = np.where(np.abs(xs) < creux[0], creux[1] - np.sqrt(np.maximum(creux[2] ** 2 - xs ** 2, 0)), y + haut)
    top = np.clip(top, y * 0.55, y + haut)
    for k in range(8):                                                                      # le dessus suit le ventre du tonneau
        q = np.array([(xs[k], 0.0), (xs[k + 1], 0.0), (xs[k + 1], top[k + 1]), (xs[k], top[k])])
        for s in (1, -1):
            v = np.array([(x + p[0], p[1], z + s * e / 2) for p in q])
            f = [(0, 1, 2), (0, 2, 3)] if s > 0 else [(0, 2, 1), (0, 3, 2)]
            b.add(mat, v, f, np.stack([v[:, 0], v[:, 1]], 1) / TILE[mat], tint, np.broadcast_to((0, 0, s), (4, 3)))
        v = np.array([(x + xs[k], top[k], z + e / 2), (x + xs[k + 1], top[k + 1], z + e / 2), (x + xs[k + 1], top[k + 1], z - e / 2), (x + xs[k], top[k], z - e / 2)])
        b.add(mat, v, [(0, 1, 2), (0, 2, 3)], np.stack([v[:, 0], v[:, 2]], 1) / TILE[mat], usee(tint, 0.6))
    for s in (-1, 1):
        n = np.array((s, 0, 0.0))
        o = np.array((x + s * large / 2, 0, z))
        quad(b, mat, *[o + p for p in ((0, 0, s * e / 2), (0, 0, -s * e / 2), (0, top[-1], -s * e / 2), (0, top[-1], s * e / 2))], np.asarray(teinte(tint)) * 0.9)
        if tete:
            sculpture(b, tete, mat, o + (-s * 0.030, top[-1] - 0.012, 0), (s, 0.30, 0), Y, 0.200, tete_tint if tete_tint is not None else np.clip(np.asarray(teinte(tint)) * 1.35, 0, 1), 1100, s < 0)
            if yeux_:
                yeux(b, o + (-s * 0.030, top[-1] - 0.012, 0), (s, 0.30, 0), Y, 0.200, yeux_)
        del n
    return b


def brasseur(e):
    b, rng = e.partie(), e.rng
    # à gauche, un fût debout ceint de runes, son maillet et sa corne
    h = 0.92
    o = tonneau(0.30, h, 18, 'chene', FUME, 'fer', rng)
    R = lambda y: float(galbe(y / h, 0.30)) + 0.001
    frise_ronde(o, 1, 'tresse', R, h * 0.5 - 0.062, h * 0.5 + 0.062, GRAVE[1])
    for s in (-1, 1):
        poignee(o, (s * (R(h * 0.90) - 0.004), h * 0.905, 0), (s, 0, 0), 0.036)
    maillet(o, (0.05, h - 0.028, -0.02), 40, 1.0, VIEUX, rng)
    b.merge(o, (-0.635, 0, 0), yaw=12)
    corne(b, (-0.86, 0.80, 0.27), (0.15, -1, 0.05), 0.26, 0.032, (-0.5, 0.1, 0.9))
    # au milieu, un fût couché sur un berceau à têtes de dragon, sa cannelle et son seau
    r, l, yc = 0.262, 0.62, 0.455
    o = tonneau(r, l, 18, 'chene', np.asarray(FUME) * 1.04, 'fer', rng, True, True)
    signe(o, 1, 'triquetra', (0, l - 0.027, -0.045), Y, 0.25, up=(0, 0, -1), tint=(0.80, 0.80, 0.77))
    robinet(o, (0, l - 0.028, 0.160), Y, 'forge', FER_CLAIR)
    b.merge(o, (0.03, yc, -l / 2), matrix=COUCHE)
    for z in (-0.19, 0.19):
        berceau(b, rng, 0.03, 0.60, 0.20, z, 'chene', np.asarray(FUME) * 1.15, (0.20, yc + 0.002, r - 0.002), 'dragon', yeux_=(0.80, 0.30, 0.08) if z > 0 else None)
    for s in (-1, 1):
        poutre(b, 'chene', (0.03 + s * 0.205, 0.045, -0.29), (0.03 + s * 0.205, 0.045, 0.29), 0.055, 0.055, Y, np.asarray(FUME) * 0.8, 0.006, rng, bouts=1)
    seau(b, (0.03, 0.215, 0.375), 0.082, 0.125, 'chene', FUME, rng=rng, dedans=('lisse', (0.30, 0.17, 0.08)), corde=0.085)
    sculpture(b, 'corbeau', 'forge', (0.06, yc + r + 0.006, -0.02), (0.55, 0, 0.84), Y, 0.21, (0.30, 0.31, 0.35))
    # à droite, un fût ouvert de bière noire et sa louche
    h = 0.80
    o = tonneau(0.285, h, 18, 'chene', np.asarray(FUME) * 0.95, 'fer', rng, False, contenu=('glacis', (0.22, 0.115, 0.06), 0.87))
    nappe(o, 'lisse', 0.165, h * 0.890, (0.86, 0.80, 0.68), rng, 0.014, 14, 3)
    for a, r_ in ((0.6, 0.20), (1.5, 0.215), (2.6, 0.19), (3.4, 0.205), (4.4, 0.19), (5.4, 0.21)):
        boule(o, 'lisse', (np.sin(a) * r_, h * 0.888, np.cos(a) * r_), 0.026, (0.86, 0.80, 0.68), 8, 4, 0.45)
    R = lambda y: float(galbe(y / h, 0.285)) + 0.001
    frise_ronde(o, 1, 'runes', R, h * 0.5 - 0.060, h * 0.5 + 0.060, GRAVE[1])
    louche(o, (-0.06, h * 0.86, 0.03), (0.215, h + 0.30, -0.10), 0.055, 'chene', VIEUX, rng)
    for s in (-1, 1):
        poignee(o, (0, h * 0.905, s * (R(h * 0.90) - 0.004)), (0, 0, s), 0.036)
    b.merge(o, (0.655, 0, 0), yaw=-35)
    chaine(b, (-0.335, 0.795, 0.02), (-0.255, 0.325, 0.19), 0.05, 0.034, 0.0045)
    e.salir(0.20, 0.40)


def cave(e):
    b, rng = e.partie(), e.rng
    # un chantier de trois futailles, deux dessous, une dessus
    r, l = 0.205, 0.60
    for x, y, k in ((-0.735, 0.255, 0), (-0.305, 0.255, 1), (-0.520, 0.255 + 0.372, 2)):
        o = tonneau(r, l, 16, 'chene', tints(rng, MIEL, 0.06), 'laiton', rng, True, True)
        signe(o, 2, ('tour', 'soleil', 'cles')[k], (0, l - 0.0255, -0.025), Y, 0.19, up=(0, 0, -1), tint=(0.44, 0.09, 0.07))
        if k < 2:
            robinet(o, (0, l - 0.027, 0.130), Y, 'laiton', OR, 0.86)
        else:
            tournage(o, 'lisse', [(0.030, 0), (0.028, 0.008), (0, 0.010)], (0, l - 0.027, 0.125), Y, 10, (0.62, 0.07, 0.05))
        b.merge(o, (x, y, -l / 2), matrix=COUCHE @ turn(0, 0, 0))
    for z in (-0.20, 0.20):
        poutre(b, 'chene', (-0.985, 0.040, z), (-0.055, 0.040, z), 0.075, 0.080, Y, np.asarray(MIEL) * 0.88, 0.008, rng, bouts=1)
        for x in (-0.965, -0.52, -0.075):
            o = np.array((x, 0.078, z))
            haut = 0.115 if abs(x + 0.52) < 0.1 else 0.225
            poutre(b, 'chene', o, o + (0, haut, 0), 0.048, 0.062, Z, tints(rng, MIEL, 0.05), 0.007, rng, 0.8, bouts=1)
            if haut > 0.2 and z > 0:
                sculpture_pomme(b, o + (0, haut, 0), 0.026)
    frise(b, 2, 'merlons', (-0.985, 0.040, 0.2385), (-0.055, 0.040, 0.2385), Z, 0.070, GRAVE[2])
    # un tonneau debout, table du receveur : nappe rouge à galon, pichet, gobelets, pain, fromage, chandelle
    h = 0.80
    o = tonneau(0.30, h, 18, 'chene', MIEL, 'laiton', rng)
    signe_rond(o, 2, 'balance', 0.30, h * 0.415, 0.19, 0, (0.44, 0.09, 0.07))
    jupe(o, 0.272, h, 0.20, (0.50, 0.10, 0.09), 'brocart', 8, ('laiton', OR), rng, 1.24)
    cruche(o, (-0.10, h + 0.004, -0.06), 0.074, 0.215, (0.80, 0.77, 0.66), bande_=(0.42, 0.10, 0.08), yaw=200, rng=rng)
    gobelet(o, (0.075, h + 0.004, 0.085))
    gobelet(o, (-0.035, h + 0.004, 0.150))
    fromage(o, (0.110, h + 0.004, -0.095), 0.078, 0.050, 250, rng)
    pain(o, (-0.165, h + 0.004, 0.085), 0.155, 0.085, 0.062, 50, rng)
    bougie(o, (0.020, h + 0.004, -0.165), 0.115)
    b.merge(o, (0.615, 0, -0.01))
    # une manne de bouteilles entre les deux
    p = panier(0.135, 0.20, rng, 1.10, False, 0.95)
    nappe(p, 'paille', 0.125, 0.16, (1.0, 0.95, 0.80), rng, 0.03)
    for k, (x, z) in enumerate(((0.0, 0.055), (0.062, -0.012), (-0.060, -0.004), (0.004, -0.066))):
        bouteille(p, (x, 0.075, z), 0.265, ((0.10, 0.20, 0.13), (0.24, 0.07, 0.07), (0.10, 0.17, 0.20), (0.20, 0.17, 0.07))[k], 0, ((0.62, 0.07, 0.05), (0.80, 0.62, 0.36))[k % 2], couche=(x * 1.6, 1, z * 1.6))
    b.merge(p, (0.120, 0, 0.115))
    e.salir(0.18, 0.30)


def saloir(e):
    b, rng = e.partie(), e.rng
    # à gauche, une tonne ouverte : les harengs en rosace dans le sel
    h = 0.78
    o = tonneau(0.295, h, 18, 'bois', DERIVE, 'corde', rng, False, contenu=('grains', (0.98, 0.98, 1.0), 0.925))
    y = h * 0.945
    for ring, count, long, lift in ((0.150, 13, 0.215, 0.0), (0.075, 7, 0.19, 0.028)):
        for k in range(count):
            a = 2 * np.pi * (k + 0.5 * (ring < 0.1)) / count
            d = np.array((np.sin(a), 0, np.cos(a)))
            poisson(o, d * ring + (0, y + lift + 0.006 * (k % 2), 0), d + Y * 0.10, np.cross(Y, d) + Y * 0.55, long, (0.58, 0.72, 0.80), (1.0, 1.0, 1.0), rng, 0.95)
    for _ in range(26):
        a, q = rng.uniform(0, 6.28), 0.23 * rng.random() ** 0.5
        block(o, 'grains', (np.sin(a) * q, y + 0.035 * (1 - q / 0.23) + 0.012, np.cos(a) * q), rng.uniform(0.008, 0.018, 3), 1.0, turn(*rng.uniform(0, 360, 3)), 0.002)
    b.merge(o, (-0.635, 0, 0), yaw=20)
    # au milieu, une tonne couchée entre deux côtes de baleine
    r, l, yc = 0.258, 0.62, 0.435
    o = tonneau(r, l, 18, 'bois', np.asarray(DERIVE) * 0.94, 'corde', rng, True, True)
    signe(o, 3, 'baleine', (0, l - 0.027, -0.05), Y, 0.27, up=(0, 0, -1), tint=(0.20, 0.34, 0.42))
    robinet(o, (0, l - 0.028, 0.158), Y, 'os', IVOIRE)
    b.merge(o, (0.03, yc, -l / 2), matrix=COUCHE)
    for z in (-0.20, 0.20):
        a = np.radians(np.linspace(-168, -12, 13))
        c = np.stack([0.03 + np.cos(a) * (r + 0.036), yc + 0.02 + np.sin(a) * (r + 0.036), np.full(13, z)], 1)
        c[:3, 0] -= np.array((0.045, 0.022, 0.006))
        c[-3:, 0] += np.array((0.006, 0.022, 0.045))
        tube(b, 'os', c, along((0.016, 0.030, 0.036, 0.030, 0.016), 13), 8, flat=0.85, up=Z, tint=IVOIRE, rng=rng)
        for s in (-1, 1):
            poutre(b, 'bois', (0.03 + s * 0.26, 0.0, z), (0.03 + s * 0.175, 0.235, z), 0.062, 0.050, Z, (0.80, 0.80, 0.79), 0.010, rng, bouts=2)
            ligature(b, (0.03 + s * 0.200, 0.190, z), (-s * 0.34, 1, 0), 0.03, 0.055, 0.0085, 0.95, (0.044, 0.040))
        tube(b, 'bois', [(0.03 - 0.30, 0.075, z), (0.03 + 0.30, 0.075, z)], 0.020, 7, tint=(0.80, 0.80, 0.78), rng=rng)
    coquille(b, (0.20, yc + 0.20, 0.135), (0.62, 0.75, 0.1), 0.085)
    etoile(b, (-0.05, yc + r + 0.010, 0.02), 0.075, 20)
    # à droite, une tonne fermée : le filet, la planche à vider, le crabe et le flotteur
    h = 0.84
    o = tonneau(0.29, h, 18, 'bois', np.asarray(DERIVE) * 1.02, 'corde', rng)
    top = h
    a = np.linspace(-1.5, 1.35, 13)
    rows = []
    for q in np.linspace(0, 1, 8):
        if q < 0.30:
            k = 0.45 + q / 0.30 * 0.50
            rows.append(np.stack([np.sin(a) * 0.262 * k, np.full(13, top + 0.012), np.cos(a) * 0.262 * k], 1))
        else:
            y_ = top - (q - 0.30) / 0.70 * (0.46 + 0.05 * np.sin(a * 5))
            R = galbe(y_ / h, 0.29) + 0.020 + 0.010 * np.sin(a * 9 + q * 3)
            rows.append(np.stack([np.sin(a) * R, y_, np.cos(a) * R], 1))
    filet_jete(o, np.stack(rows, 1), flotteurs=(1, 4, 7, 10), rng=rng, bordure=(False, True, True, True))
    planche(o, 'bois', (-0.215, top + 0.030, -0.03), (0.225, top + 0.030, 0.05), 0.20, 0.024, Y, (0.98, 0.98, 0.96), 0.006, rng, bouts=2, use=0.8)
    poisson(o, (-0.02, top + 0.052, 0.025), (0.95, 0, 0.18), (0.18, 0.12, -0.95), 0.34, (0.60, 0.70, 0.76), (1.0, 1.0, 1.0), rng)
    couteau(o, (0.05, top + 0.034, 0.11), (0.93, 0, -0.32), 0.22, Y, ('os', IVOIRE), ('laiton', BRONZE))
    crabe(o, (-0.14, top + 0.004, -0.150), 0.090, 200)
    b.merge(o, (0.645, 0, 0), yaw=-8)
    f = Bag()
    lanterne_ = lanterne(3, 1.05, rng)
    f.merge(lanterne_)
    tube(b, 'os', spline([(0.86, 0.60, -0.26), (0.90, 0.98, -0.27), (0.86, 1.22, -0.16), (0.76, 1.28, -0.03)], 10), (0.020, 0.018, 0.014, 0.009), 7, tint=IVOIRE, rng=rng)
    for y in (0.66, 0.80):
        ligature(b, (0.872 + 0.06 * (y - 0.60), y, -0.262), (0.1, 1, 0), 0.020, 0.030, 0.006, 0.95)
    b.merge(f, (0.765, 1.275, -0.035))
    e.salir(0.20, 0.35, (0.66, 0.60, 0.52))


CHOIX = {'numero': 83, 'element': 'Les tonneaux', 'boite': (1.9, 0.95, 0.65), 'choix': {
    1: {'titre': 'Les fûts du brasseur', 'texte': "chêne noirci cerclé de fer, runes et entrelacs, berceau à têtes de dragon, bière noire à la louche", 'fait': brasseur},
    2: {'titre': 'La cave du receveur', 'texte': "futailles empilées aux cercles de laiton, marque de la tour, nappe rouge, pichet, pain et fromage", 'fait': cave},
    3: {'titre': 'Le saloir', 'texte': "bois de mer cerclé de corde, harengs au sel, côtes de baleine, filet, crabe et flotteur de verre", 'fait': saloir}}}

VUES = {'jeu': {'decor': 'barrels'}, 'groupe': [('r0_0', 1.0)], 'rangs': [
    (560, [{'cap': 22, 'plongee': 14, 'marge': 1.06, 'large': 1.0}, {'scene': 1, 'cap': -16, 'plongee': 9, 'look': [0.12, 0.88, 0], 'half': 0.98, 'gens': [['villager', 1.36, -0.20, -70, 4, '']], 'large': 1.0}]),
    (420, [{'cap': 10, 'plongee': 24, 'look': [-0.60, 0.68, 0], 'half': 0.40, 'large': 1.0}, {'cap': 8, 'plongee': 12, 'look': [0.03, 0.45, 0.2], 'half': 0.40, 'large': 1.0},
           {'cap': 24, 'plongee': 28, 'look': [0.62, 0.80, 0], 'half': 0.40, 'large': 1.0}, {'cap': -150, 'plongee': 16, 'marge': 1.06, 'large': 1.0}])]}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
