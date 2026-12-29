"""95. L'étagère des maisons et des boutiques (home_mesh.gd, « shelf ») : 1,8 x 1,9 x 0,45 m, adossée au mur (z = 0), quatre tablettes garnies.
python e95_etagere.py <dossier> [choix] [brouillon]"""
import sys

from interieur import *  # noqa: F401,F403

L_, H_ = 0.90, 1.90


def clan(e):
    """L'étagère aux corbeaux : deux montants runés, un crâne de loup, des pots, des peaux, des herbes à sécher."""
    b, rng = e.partie('etagere'), e.rng
    piece_(e, 1, lampes=(-1.62,), poteaux=(-4.6, -2.9, -1.62, 1.62, 2.9, 4.4))
    CH, AC = np.asarray(FUME) * 1.12, (0.62, 0.64, 0.70)
    for k in range(9):                                                                                                     # le fond, planches inégales
        x = -0.80 + 1.60 * (k + 0.5) / 9
        planche(b, 'chene', (x, 0.07, 0.085), (x, 1.80 + 0.10 * math.cos(x * 1.75) + rng.uniform(-0.015, 0.015), 0.085), 1.60 / 9 - 0.006, 0.030, Z, tints(rng, CH * 1.25, 0.08), 0.006, rng)
    for sx in (-1, 1):
        poutre(b, 'chene', (sx * 0.855, 0, 0.262), (sx * 0.855, 1.92, 0.262), 0.085, 0.375, Z, tints(rng, CH, 0.05), 0.012, rng)
        frise(b, 1, 'runes', (sx * 0.855, 0.10, 0.4505), (sx * 0.855, 1.84, 0.4505), Z, 0.066, GRAVE[1])
        frise_large(b, 1, 'tresse', (sx * 0.8985, 0.12, 0.262), (sx * 0.8985, 1.82, 0.262), X * sx, 0.20, AC, 1.6)
        poutre(b, 'chene', (sx * 0.855, 0.035, 0.05), (sx * 0.855, 0.035, 0.475), 0.115, 0.07, UP, CH * 0.9, 0.012, rng)
        poutre(b, 'chene', (sx * 0.855, 1.935, 0.05), (sx * 0.855, 1.935, 0.475), 0.115, 0.05, UP, CH * 0.95, 0.012, rng)
        sculpture(b, 'corbeau', 'chene', (sx * 0.850, 1.958, 0.255), unit((-sx * 0.55, 0, 1.0)), UP, 0.44, tints(rng, np.array((0.36, 0.38, 0.44)), 0.03), 2600)
    ys = (0.145, 0.575, 1.005, 1.435)
    for y in ys:
        planche(b, 'chene', (-0.812, y, 0.265), (0.812, y, 0.265), 0.345, 0.046, UP, tints(rng, CH * 1.05, 0.05), 0.010, rng)
        frise(b, 1, 'entailles', (-0.80, y - 0.023, 0.4385), (0.80, y - 0.023, 0.4385), Z, 0.036, GRAVE[1])
        if y > 0.3:
            for sx in (-1, 1):                                                                                             # les équerres de fer
                bande(b, 'forge', [(sx * 0.812, y - 0.15, 0.405), (sx * 0.810, y - 0.052, 0.405), (sx * 0.70, y - 0.049, 0.405)], [(-sx, 0, 0), (-sx, -1, 0), (0, -1, 0)], 0.034, 0.006, FER, 0.002)
    P = np.array([(-0.81, 0.0), (0.81, 0.0), (0.81, 0.07), (0.58, 0.10), (0.30, 0.17), (0.0, 0.20), (-0.30, 0.17), (-0.58, 0.10), (-0.81, 0.07)])
    silhouette(b, 'chene', [tuple(q) for q in P], (0, 1.80, 0.125), X, UP, 1.0, 0.050, CH)
    signe(b, 1, 'serpent', (0, 1.895, 0.151), Z, 0.165, UP, (0.82, 0.84, 0.92))
    # en bas : un tonnelet, un coffre ferré, des peaux roulées
    b.merge(tonneau(0.130, 0.335, 12, 'chene', FUME, 'fer', rng), (-0.62, ys[0], 0.275), 20)
    coffret(b, (-0.12, ys[0], 0.285), 0.46, 0.27, 0.27, rng, -4, 'chene', np.asarray(FUME) * 1.25)
    for q in ((0.40, ys[0] + 0.085, 0.24), (0.40, ys[0] + 0.080, 0.385), (0.40, ys[0] + 0.215, 0.315)):
        ballot_de_peaux(b, np.array(q) - X * 0.19, np.array(q) + X * 0.23, 0.076, rng, ((0.94, 0.92, 0.90), (0.80, 0.77, 0.76), (0.86, 0.80, 0.74))[int(rng.integers(3))])
    # au milieu : des pots de grès, une cruche, du pain
    for k, (x, r, h, t) in enumerate(((-0.70, 0.082, 0.235, (0.56, 0.50, 0.46)), (-0.51, 0.070, 0.185, (0.66, 0.44, 0.32)), (-0.33, 0.082, 0.260, (0.48, 0.50, 0.54)), (0.55, 0.080, 0.215, (0.62, 0.46, 0.36)), (0.72, 0.066, 0.165, (0.50, 0.52, 0.54)))):
        pot(b, (x, ys[1], 0.27 + 0.03 * (k % 2)), r, h, 'glacis', t, (0.80, 0.77, 0.70) if k % 2 == 0 else (0.52, 0.42, 0.36), rng)
    cruche(b, (-0.10, ys[1], 0.27), 0.085, 0.24, (0.50, 0.46, 0.44), yaw=60, rng=rng)
    bol(b, (0.15, ys[1], 0.31), 0.090, 0.070, soupe=None)
    bol(b, (0.15, ys[1] + 0.035, 0.31), 0.088, 0.068, soupe=None)
    chope(b, (0.36, ys[1], 0.29), 0.055, 0.14, 'chene', FUME, ('forge', FER_CLAIR), 40, False, rng)
    # à hauteur d'yeux : le crâne, les livres ferrés, une bougie
    livres(b, (-0.76, ys[2], 0.285), X, Z, 6, rng, (0.21, 0.29), (0.042, 0.062), 0.19, ((0.34, 0.30, 0.32), (0.30, 0.34, 0.42), (0.40, 0.25, 0.22), (0.46, 0.38, 0.30)), ARGENT)
    sculpture(b, 'crane', 'os', (0.03, ys[2] + 0.021, 0.265), unit((0.28, 0, 1.0)), UP, tint=(0.94, 0.94, 0.92), triangles=2600, taille=3.7, grain=1.6)
    bougie(b, (-0.23, ys[2], 0.35), 0.12, 0.020, ('forge', FER_CLAIR))
    bougie(b, (0.29, ys[2], 0.35), 0.08, 0.020, ('forge', FER_CLAIR))
    corne(b, (0.44, ys[2] + 0.050, 0.23), unit((1, 0.05, 0.25)), 0.32, 0.036, UP, cercle=('laiton', ARGENT))
    parchemin(b, (0.46, ys[2] + 0.024, 0.36), (0.76, ys[2] + 0.024, 0.33), 0.024)
    # en haut : les bocaux de l'herboriste
    for k, (x, c, h) in enumerate(((-0.74, (0.70, 0.46, 0.20), 0.17), (-0.61, (0.44, 0.52, 0.28), 0.14), (-0.49, (0.62, 0.22, 0.16), 0.19), (-0.36, (0.76, 0.70, 0.52), 0.15), (0.40, (0.36, 0.42, 0.56), 0.18), (0.53, (0.72, 0.50, 0.24), 0.14), (0.66, (0.50, 0.24, 0.34), 0.17), (0.76, (0.60, 0.62, 0.34), 0.13))):
        bocal(b, (x, ys[3], 0.27 + 0.05 * (k % 2)), 0.050, h, dedans=c)
    tournage(b, 'roc', [(0.0, 0.0), (0.050, 0.0), (0.056, 0.012), (0.046, 0.030), (0.078, 0.100), (0.080, 0.112), (0.066, 0.112), (0.050, 0.060), (0.0, 0.050)], (-0.03, ys[3], 0.29), UP, 16, (0.62, 0.64, 0.70))
    tube(b, 'chene', [(-0.01, ys[3] + 0.06, 0.30), (0.055, ys[3] + 0.20, 0.33)], (0.016, 0.011), 8, tint=MIEL)
    livres(b, (0.13, ys[3], 0.26), X, Z, 4, rng, (0.17, 0.22), (0.032, 0.046), 0.16, ((0.34, 0.30, 0.32), (0.40, 0.25, 0.22), (0.30, 0.36, 0.34)), ARGENT)
    tube(b, 'forge', [(-0.80, 1.775, 0.425), (0.80, 1.775, 0.425)], 0.008, 6, tint=FER_CLAIR)                              # la tringle aux herbes
    for x, l, t, f in ((-0.66, 0.25, (0.50, 0.55, 0.44), (0.80, 0.78, 0.70)), (-0.43, 0.20, (0.56, 0.56, 0.48), (0.46, 0.40, 0.58)), (-0.16, 0.26, (0.66, 0.60, 0.46), None), (0.20, 0.21, (0.48, 0.54, 0.44), (0.60, 0.30, 0.26)), (0.64, 0.25, (0.52, 0.55, 0.42), (0.78, 0.66, 0.36))):
        bouquet_sec(b, (x, 1.760, 0.425), rng, l, 0.036, t, fleurs=f)
    q = np.array((0.965, 1.60, 0.30))                                                                                      # une hache et une corde pendues au flanc
    rivet(b, (0.905, 1.62, 0.17), X, 0.012)
    hache(b, (0.930, 0.98, 0.17), (0.930, 1.62, 0.17), (0, 0, 1), rng, 0.17, FUME, 0.015)


def bourgeois(e):
    """Le vaisselier : portes à panneaux, tiroirs, étains debout, corniche crénelée."""
    b, rng = e.partie('etagere'), e.rng
    piece_(e, 2, lampes=(1.55,), poteaux=(-4.6, -2.9, -1.55, 1.55, 2.9, 4.4))
    BO, S = np.asarray(MIEL) * (0.92, 0.86, 0.80), np.array((0.60, 0.46, 0.36))
    m = Mur((-0.90, 0, 0.44), (0.90, 0, 0.44), 2.0)
    # le corps du bas
    block(b, 'chene', (0, 0.455, 0.235), (1.74, 0.80, 0.39), BO * 0.90, None, 0.004)
    block(b, 'chene', (0, 0.05, 0.245), (1.80, 0.10, 0.44), BO * 0.85, None, 0.010, 0.001, rng, 0.2)
    block(b, 'chene', (0, 0.885, 0.240), (1.86, 0.045, 0.48), BO * 1.08, None, 0.016, 0.002, rng, 0.2)
    block(b, 'chene', (0, 0.850, 0.240), (1.80, 0.028, 0.45), BO * 0.85, None, 0.008)
    for sx in (-1, 1):
        for k in range(2):
            panneau(b, m, 0.90 + sx * 0.42 - 0.365, 0.90 + sx * 0.42 + 0.365, 0.115, 0.660, 0.0, rng, BO, 0.075, 0.030, champ=S) if k == 0 else None
        signe(b, 2, ('tour', 'soleil')[sx > 0], (sx * 0.42, 0.388, 0.4705), Z, 0.27, UP, DORE)
        poutre(b, 'chene', (sx * 0.42 - 0.365, 0.755, 0.452), (sx * 0.42 + 0.365, 0.755, 0.452), 0.150, 0.030, Z, tints(rng, BO * 1.02, 0.04), 0.012, rng)         # le tiroir
        frise(b, 2, 'losanges', (sx * 0.42 - 0.335, 0.755, 0.4680), (sx * 0.42 + 0.335, 0.755, 0.4680), Z, 0.080, DORE)
        for q in (-0.20, 0.20):
            boule(b, 'dorure', (sx * 0.42 + q, 0.755, 0.482), 0.017, OR, 10, 6)
        anneau(b, 'dorure', (sx * 0.105, 0.388, 0.486), Z, 0.026, 0.0055, OR, 16, 6)
        rivet(b, (sx * 0.105, 0.414, 0.474), Z, 0.012, 'dorure', OR)
        for y in (0.20, 0.575):                                                                                            # les pentures
            bande(b, 'dorure', [(sx * 0.79, y, 0.473), (sx * 0.60, y, 0.473)], Z, 0.026, 0.005, OR, 0.0015, scale=(1, 0.5))
        for y0, y1 in ((0.10, 0.84),):
            tournage(b, 'chene', [(0.032, 0.0), (0.040, 0.02), (0.026, 0.05), (0.036, 0.16), (0.038, 0.30), (0.026, 0.56), (0.036, 0.60), (0.028, 0.64), (0.040, 0.70), (0.034, 0.74)], (sx * 0.845, y0, 0.440), UP, 12, BO * 1.05, rng)
        poutre(b, 'chene', (sx * 0.845, 0.905, 0.165), (sx * 0.845, 1.815, 0.165), 0.055, 0.250, Z, tints(rng, BO, 0.04), 0.008, rng)
        tournage(b, 'chene', [(0.030, 0.0), (0.036, 0.02), (0.022, 0.045), (0.032, 0.14), (0.034, 0.30), (0.022, 0.72), (0.032, 0.76), (0.024, 0.80), (0.036, 0.86), (0.030, 0.90)], (sx * 0.842, 0.910, 0.305), UP, 12, BO * 1.05, rng)
    tournage(b, 'chene', [(0.028, 0.0), (0.034, 0.02), (0.022, 0.05), (0.032, 0.16), (0.034, 0.28), (0.022, 0.50), (0.034, 0.53), (0.028, 0.55)], (0, 0.112, 0.452), UP, 12, BO * 1.05, rng)
    # le corps du haut
    block(b, 'chene', (0, 1.36, 0.055), (1.68, 0.91, 0.03), BO * 0.75, None, 0.002)
    for k in range(8):
        x = -0.82 + 1.64 * (k + 0.5) / 8
        planche(b, 'chene', (x, 0.91, 0.085), (x, 1.80, 0.085), 1.64 / 8 - 0.005, 0.016, Z, tints(rng, BO * 1.10, 0.05), 0.005, rng)
    ys = (0.9075, 1.215, 1.515)
    for y in ys[1:]:
        planche(b, 'chene', (-0.818, y, 0.185), (0.818, y, 0.185), 0.190, 0.032, UP, tints(rng, BO, 0.04), 0.008, rng)
        frise(b, 2, 'perles', (-0.815, y - 0.016, 0.2815), (0.815, y - 0.016, 0.2815), Z, 0.024, DORE)
        tube(b, 'dorure', [(-0.815, y + 0.050, 0.178), (0.815, y + 0.050, 0.178)], 0.005, 6, tint=OR)
    block(b, 'chene', (0, 1.835, 0.180), (1.80, 0.040, 0.31), BO, None, 0.010)
    planche(b, 'chene', (-0.905, 1.915, 0.345), (0.905, 1.915, 0.345), 0.120, 0.022, Z, BO * 0.95, 0.004, rng)
    frise(b, 2, 'pampre', (-0.895, 1.915, 0.3465), (0.895, 1.915, 0.3465), Z, 0.100, DORE)
    block(b, 'chene', (0, 1.985, 0.190), (1.88, 0.030, 0.36), BO * 1.05, None, 0.010, 0.001, rng, 0.2)
    for k in range(9):                                                                                                     # la corniche est un rempart
        x = -0.86 + 1.72 * k / 8
        block(b, 'chene', (x, 2.030, 0.335), (0.105, 0.062, 0.050), tints(rng, BO * 1.05, 0.04), None, 0.006)
    for sx in (-1, 1):
        for z in (0.09, 0.20):
            block(b, 'chene', (sx * 0.895, 2.030, z), (0.050, 0.062, 0.085), tints(rng, BO * 1.05, 0.04), None, 0.006)
        frise(b, 2, 'pampre', (sx * 0.906, 1.915, 0.34 if sx > 0 else 0.03), (sx * 0.906, 1.915, 0.03 if sx > 0 else 0.34), X * sx, 0.100, DORE)
        planche(b, 'chene', (sx * 0.894, 1.915, 0.03), (sx * 0.894, 1.915, 0.345), 0.120, 0.022, X * sx, BO * 0.95, 0.004, rng)
    # les étains et la faïence, debout
    for y, n, r, motifs_ in ((ys[1], 5, 0.118, ('tour', None, 'soleil', None, 'cles')), (ys[2], 6, 0.104, (None,) * 6)):
        for k in range(n):
            x = -0.80 + 1.60 * (k + 0.5) / n
            faience = (k % 2 == 0) == (n == 5)
            assiette(b, (x, y + 0.002, 0.148), r, 'glacis' if faience else 'acier', (0.93, 0.93, 0.92) if faience else (0.78, 0.79, 0.82), Z, (2, motifs_[k], (0.20, 0.30, 0.52)) if motifs_[k] else None, 12)
    for k in range(4):
        gobelet(b, (-0.60 + 0.40 * k, ys[1], 0.238), 0.030, 0.094, 'dorure' if k % 2 else 'acier', OR if k % 2 else (0.80, 0.81, 0.84))
    for x in (-0.40, 0.13, 0.66):
        pot(b, (x, ys[2], 0.236), 0.038, 0.090, 'glacis', (0.92, 0.92, 0.90), None, rng, (0.24, 0.36, 0.60))
    # sur la tablette : la balance, les livres de comptes, un chandelier, une cruche
    livres(b, (-0.77, ys[0], 0.255), X, Z, 7, rng, (0.17, 0.25), (0.030, 0.052), 0.18)
    balance(b, (-0.16, ys[0], 0.275), 0.27, 0.27, 12, 'dorure', OR)
    cruche(b, (0.22, ys[0], 0.255), 0.072, 0.215, (0.93, 0.93, 0.92), 'glacis', True, 50, rng, (0.24, 0.36, 0.60))
    pommes_ = pomme()
    o = Bag()
    tournage(o, 'laiton', [(0.0, 0.0), (0.055, 0.0), (0.058, 0.010), (0.024, 0.026), (0.026, 0.036), (0.098, 0.066), (0.112, 0.092), (0.104, 0.092), (0.088, 0.070), (0.0, 0.050)], (0, 0, 0), UP, 20, OR)
    tas(o, pommes_, (0, 0.105, 0), (0.060, 0.060), 0.030, rng, 2)
    b.merge(o, (0.44, ys[0], 0.300))
    bougie(b, (0.68, ys[0], 0.30), 0.14, 0.016, ('dorure', OR))


def capitaine(e):
    """L'étagère-barque : l'avant d'un canot dressé contre le mur, des tablettes à ridelle de corde."""
    b, rng = e.partie('etagere'), e.rng
    piece_(e, 3, lampes=(), poteaux=(-4.6, -2.9, -1.45, 1.45, 2.9, 4.4))
    BL, BOIS = np.array((0.92, 0.93, 0.92)), np.array((0.80, 0.79, 0.76))
    HT, G = 2.02, 0.44
    demi = lambda t: 0.90 * np.interp(t, (0, 0.03, 0.08, 0.16, 0.28, 0.45, 0.70, 1.0), (0.03, 0.17, 0.33, 0.52, 0.74, 0.91, 1.0, 0.97))

    def S(t, f):                                                                                                           # x : en haut, y : vers la pièce, z : sur le côté
        t, f = np.broadcast_arrays(np.asarray(t, float), np.asarray(f, float))
        g = G + 0.05 * (1 - t) ** 3
        bas = 0.035 + (g - 0.10) * np.clip(1 - t / 0.20, 0, 1) ** 1.7
        a = f * math.pi / 2
        return np.stack([HT * (1 - t), bas + (g - bas) * (1 - np.sin(a) ** 1.30), demi(t) * np.cos(a) ** 0.60], -1)

    o = Bag()
    bordage(o, 'blanc', S, 6, [np.array((0.36, 0.50, 0.54)), BL, BL, BL * 0.97, BL * 0.95, BL * 0.92], rng, 26, 0.016, 1.2, dedans=(0.86, 0.93, 0.94), spread=0.05)
    t = np.linspace(0.0, 1.0, 30)
    for sg in (1, -1):
        poutre(o, 'bois', S(t, 0 * t) * (1, 1, sg) + (0, 0.012, 0), None, 0.034, 0.055, (0, 1, 0), tints(rng, BOIS, 0.03), 0.010, rng)                             # la lisse
        cord(o, S(t[2:], 0 * t[2:] + 0.17) * (1, 1, sg) + (0, 0, sg * 0.022), 0.012, 6, 0.95)
        for q in np.linspace(0.16, 0.94, 7):                                                                               # les membrures
            f = np.linspace(0.02, 0.98, 12)
            c = S(np.full(12, q), f) * (1, 1, sg)
            dd = np.gradient(c, axis=0)
            n_ = unit(np.cross(dd, (1, 0, 0))) * sg
            n_ = np.where((n_[:, 1:2] < 0) & (np.abs(n_[:, 1:2]) > 0.02), -n_, n_)
            poutre(o, 'bois', c + n_ * 0.014, None, 0.034, 0.022, n_[6], BOIS * 0.92, 0.005, rng, caps=False)
    c = S(np.linspace(0.0, 0.30, 12), np.ones(12))
    poutre(o, 'bois', np.vstack([[(HT + 0.10, G + 0.05, 0), (HT + 0.03, G + 0.045, 0)], c - (0, 0.004, 0)]), None, 0.055, 0.075, (0, 1, 0), tints(rng, BOIS, 0.03), 0.012, rng)   # l'étrave
    ligature(o, (HT + 0.045, G + 0.035, 0), X, 0.040, 0.05, 0.009, (0.80, 0.78, 0.72), (0.034, 0.044))
    M = np.stack([UP, Z, X], 1)
    b.merge(o, (0, 0, 0), matrix=M)

    def tablette(y, ep=0.034, tint=BOIS):
        q = 1 - y / HT
        f = np.linspace(0.0, 0.94, 14)
        c = S(np.full(14, q), f)
        d = np.stack([np.maximum(c[:, 2] - 0.020, 0.01), -np.minimum(c[:, 1], G - 0.012)], 1)
        pts = [tuple(k) for k in d] + [(-k[0], k[1]) for k in d[::-1]]
        silhouette(b, 'chene', pts, (0, y - ep / 2, 0), X, -Z, 1.0, ep, tints(rng, tint, 0.05), 0.85)
        w = float(d[0, 0])
        k = np.linspace(-1, 1, 15)                                                                                         # la ridelle de corde
        cord(b, np.stack([k * (w - 0.004), y + 0.060 - 0.016 * (1 - k ** 2), np.full(15, G - 0.020)], 1), 0.0075, 6, 0.95)
        for x in (-w * 0.5, 0.0, w * 0.5):
            if w > 0.5 or x == 0.0:
                tube(b, 'laiton', [(x, y, G - 0.022), (x, y + 0.062, G - 0.022)], (0.008, 0.006), 7, tint=BRONZE)
                boule(b, 'laiton', (x, y + 0.064, G - 0.022), 0.011, np.asarray(BRONZE) * 1.25, 8, 5)
        return w
    ys = (0.090, 0.520, 0.930, 1.310, 1.620)
    for y in ys:
        tablette(y)
    planche(b, 'blanc', (-0.86, 0.045, G - 0.012), (0.86, 0.045, G - 0.012), 0.088, 0.030, Z, (0.48, 0.62, 0.65), 0.008, rng)
    # en bas : une glène de corde, une caisse, un tonnelet, une bouée
    for k in range(4):
        a = np.linspace(0, 2 * math.pi, 26)
        cord(b, np.stack([-0.56 + np.sin(a) * (0.135 - 0.004 * k), np.full(26, ys[0] + 0.016 + 0.029 * k), 0.26 + np.cos(a) * (0.135 - 0.004 * k)], 1), 0.0155, 7, 0.95)
    b.merge(caisse(0.40, 0.25, 0.26, rng, 'chene', np.asarray(VIEUX) * 1.1), (-0.10, ys[0], 0.255), -5)
    b.merge(tonneau(0.125, 0.32, 12, 'chene', (0.80, 0.80, 0.78), 'corde', rng), (0.36, ys[0], 0.26), 15)
    bouee(b, (0.68, ys[0] + 0.11, 0.285), 0.080, 0.19)
    # au-dessus : les pots à saumure, des livres de bord
    for k, (x, r, h, t_) in enumerate(((-0.70, 0.076, 0.225, (0.92, 0.92, 0.90)), (-0.53, 0.066, 0.175, (0.60, 0.74, 0.76)), (-0.36, 0.078, 0.245, (0.92, 0.92, 0.90)), (0.68, 0.072, 0.195, (0.60, 0.74, 0.76)))):
        pot(b, (x, ys[1], 0.27), r, h, 'glacis', t_, (0.82, 0.80, 0.74), rng, (0.26, 0.44, 0.52) if k % 2 == 0 else (0.92, 0.92, 0.90))
    livres(b, (-0.22, ys[1], 0.265), X, Z, 7, rng, (0.18, 0.27), (0.034, 0.056), 0.18, ((0.20, 0.32, 0.42), (0.30, 0.44, 0.48), (0.52, 0.34, 0.26), (0.78, 0.76, 0.70)), BRONZE)
    cruche(b, (0.44, ys[1], 0.28), 0.078, 0.22, (0.56, 0.70, 0.72), yaw=60, rng=rng)
    # à hauteur d'yeux : le navire en bouteille
    q = np.array((0.02, ys[2] + 0.108, 0.285))
    o = nef(rng, 0.215, mats=2)
    b.merge(o, q - UP * 0.078 - X * 0.030)
    for x, r in ((-0.166, 0.040), (-0.155, 0.068), (-0.125, 0.086), (0.085, 0.088), (0.120, 0.062), (0.142, 0.036), (0.182, 0.034), (0.192, 0.039)):                     # la bouteille : ses cercles et ses reflets
        anneau(b, 'verre', q + X * x, X, r, 0.0040, (0.62, 0.80, 0.77), 26, 5)
    prof = np.array([(-0.166, 0.040), (-0.155, 0.068), (-0.125, 0.086), (0.085, 0.088), (0.120, 0.062), (0.142, 0.036), (0.182, 0.034)])
    for a in (62, 78, 100, 232, 262, 290, 318):
        r_ = math.radians(a)
        d = np.array((0, math.sin(r_), math.cos(r_)))
        tube(b, 'verre', [q + X * x + d * w for x, w in prof], 0.0030, 5, tint=(0.70, 0.86, 0.83))
    tournage(b, 'chene', [(0.0, 0.0), (0.030, 0.0), (0.030, 0.045), (0.0, 0.046)], q + X * 0.176, X, 12, (0.76, 0.60, 0.44))
    for x in (-0.09, 0.07):
        block(b, 'chene', q + (x, -0.096, 0), (0.028, 0.026, 0.15), BOIS * 0.75, None, 0.005)
    for k, (x, c_) in enumerate(((-0.66, (0.92, 0.80, 0.62)), (-0.52, (0.50, 0.66, 0.68)), (-0.38, (0.86, 0.56, 0.42)))):
        bocal(b, (x, ys[2], 0.27 + 0.03 * (k % 2)), 0.054, 0.155 + 0.03 * (k % 2), dedans=c_)
    coquille(b, (0.36, ys[2] + 0.060, 0.29), unit((0.1, 0.35, 1)), 0.115, UP, (0.94, 0.78, 0.68))
    coquille(b, (0.52, ys[2] + 0.045, 0.32), unit((-0.2, 0.4, 1)), 0.085, UP, (0.92, 0.90, 0.84))
    lv = [(0.60, ys[2] + 0.034, 0.25), (0.74, ys[2] + 0.034, 0.30)]
    parchemin(b, lv[0], lv[1], 0.024, ruban=(0.20, 0.40, 0.46))
    # plus haut : la longue-vue, une étoile, des galets
    lo = Bag()
    tournage(lo, 'dorure', [(0.0, -0.17), (0.021, -0.17), (0.021, -0.06), (0.026, -0.055), (0.026, 0.05), (0.032, 0.055), (0.032, 0.165), (0.037, 0.17), (0.037, 0.185), (0.0, 0.185)], (0, 0, 0), X, 14, OR)
    tournage(lo, 'basane', [(0.0275, -0.045), (0.0275, 0.045)], (0, 0, 0), X, 14, (0.30, 0.42, 0.46))
    b.merge(lo, (-0.30, ys[3] + 0.040, 0.31), -8)
    for x in (-0.40, -0.18):
        block(b, 'chene', (x, ys[3] + 0.006, 0.31), (0.030, 0.014, 0.080), BOIS * 0.75, None, 0.003)
    etoile(b, (0.10, ys[3] + 0.070, 0.24), 0.085, 10, unit((0, 0.3, 1)))
    boule(b, 'verre', (0.33, ys[3] + 0.066, 0.29), 0.066, (0.52, 0.78, 0.74), 18, 12)
    for a in range(3):
        anneau(b, 'corde', (0.33, ys[3] + 0.066, 0.29), unit((math.cos(a * 1.047), 0.0, math.sin(a * 1.047))), 0.069, 0.0042, 0.9, 22, 5)
    bocal(b, (0.50, ys[3], 0.29), 0.042, 0.12, dedans=(0.90, 0.84, 0.66))
    crabe(b, (-0.02, ys[4] + 0.012, 0.31), 0.060, 15)
    b.merge(lampe(3, 1.15, rng), (0, HT - 0.035, G - 0.045))


CHOIX = {'numero': 95, 'element': "L'étagère", 'boite': (1.8, 1.9, 0.45), 'choix': {
    1: {'titre': "L'étagère aux corbeaux", 'texte': "montants gravés de runes, deux corbeaux, crâne de loup, bocaux et herbes à sécher", 'fait': clan},
    2: {'titre': "Le vaisselier", 'texte': "portes à panneaux dorés, étains et faïence, balance, corniche en petit rempart", 'fait': bourgeois},
    3: {'titre': "L'étagère-barque", 'texte': "un avant de canot dressé, ridelles de corde, navire en bouteille, lanterne en verre de mer", 'fait': capitaine}}}
VUES = {'groupe_haut': 560, 'jeu': {'decor': 'etagere', 'cap': 28, 'plongee': 12}, 'groupe': [('r0_0', 1.0)], 'rangs': [
    (960, [vue((0, 1.10, 0.2), 1.36, 1.36, 26, 8), vue((0, 1.10, 0.2), 1.32, 0.90, -36, 7)]),
    (720, [vue((0, 1.12, 0.2), 1.38, 1.10, 20, 6, nuit=1, clarte=2.0), vue((-0.05, 1.22, 0.25), 0.52, 1.24, 10, 9), vue((0.36, 0.44, 0.3), 0.50, 0.80, 24, 12)])]}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
