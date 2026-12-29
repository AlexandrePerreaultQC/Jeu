"""94. La table et ses deux bancs (home_mesh.gd, « table » et « bench ») : table 1,4 x 0,75 x 0,9 m, bancs 1,4 x 0,45 x 0,35 m, à quinze centimètres d'elle.
Le même dessin s'allonge pour les tables de 1,8 à 3,2 m et rapetisse pour celles des chaumières.
python e94_table.py <dossier> [choix] [brouillon]"""
import sys

from interieur import *  # noqa: F401,F403

H, DX, DZ = 0.75, 0.70, 0.45
SALLE = dict(lampes=(-1.9, 2.2), zm=-2.3, z1=2.8, x0=-5.8, x1=7.4, poteaux=(-4.6, -2.9, -1.45, 1.45, 2.9, 4.4, 5.9))
HB, DB, ZB = 0.45, 0.175, 0.775


def bancs(e):
    """Les deux bancs, chacun sa partie ; rend (sac, son z, vers qui il regarde)."""
    return [(e.partie('banc_%d' % i), sg * ZB, sg) for i, sg in enumerate((-1, 1), 1)]


def clan(e):
    b, rng = e.partie('table'), e.rng
    piece_(e, 1, **SALLE)
    CH, AC = np.asarray(FUME) * 1.10, (0.44, 0.44, 0.46)
    for k, (z, l) in enumerate(((-0.30, 0.292), (0.0, 0.296), (0.30, 0.292))):                                            # trois madriers, au fil
        planche(b, 'chene', (-DX + rng.uniform(-0.02, 0.02), H, z), (DX + rng.uniform(-0.02, 0.02), H, z), l, 0.076, UP, tints(rng, CH * 1.12, 0.07), 0.014, rng)
    for sg in (-1, 1):
        frise(b, 1, 'runes', (-DX * sg + 0.03 * sg, H - 0.038, sg * 0.450), (DX * sg - 0.03 * sg, H - 0.038, sg * 0.450), Z * sg, 0.062, GRAVE[1])
    for x in (-0.55, 0.55):                                                                                                # les ferrures, par-dessus et sur les flancs
        bande(b, 'forge', [(x, H - 0.075, -0.462), (x, H + 0.003, -0.462), (x, H + 0.003, 0.462), (x, H - 0.075, 0.462)], [(0, 0, -1), (0, 1, -0.4), (0, 1, 0.4), (0, 0, 1)], 0.048, 0.006, AC, 0.002)
        rivets(b, [(x, H + 0.007, z) for z in (-0.38, -0.21, -0.09, 0.09, 0.21, 0.38)], UP, 0.011)
    for sx in (-1, 1):                                                                                                     # deux flancs découpés, deux bêtes nouées
        q = [(-0.33, 0.0), (0.33, 0.0), (0.34, 0.07), (0.20, 0.13), (0.155, 0.30), (0.20, 0.50), (0.33, 0.60), (0.33, 0.675), (-0.33, 0.675), (-0.33, 0.60), (-0.20, 0.50), (-0.155, 0.30), (-0.20, 0.13), (-0.34, 0.07)]
        silhouette(b, 'chene', q, (sx * 0.47, 0, 0), Z, UP, 1.0, 0.075, tints(rng, CH, 0.04))
        signe(b, 1, 'betes', (sx * 0.509, 0.345, 0), X * sx, 0.33, UP, (0.80, 0.82, 0.90))
        poutre(b, 'chene', (sx * 0.555, 0.19, 0), (sx * 0.555, 0.33, 0), 0.030, 0.050, Z, CH * 1.2, 0.006, rng)                     # la clé qui tient la traverse
    poutre(b, 'chene', (-0.60, 0.26, 0), (0.60, 0.26, 0), 0.060, 0.11, UP, tints(rng, CH, 0.04), 0.012, rng)
    for i, (o, z0, sg) in enumerate(bancs(e)):
        planche(o, 'chene', (-DX, HB, z0), (DX, HB, z0), 2 * DB - 0.02, 0.060, UP, tints(rng, CH * 1.10, 0.05), 0.014, rng)
        for s_ in (-1, 1):
            frise(o, 1, 'entailles', (-DX * s_ + 0.03 * s_, HB - 0.031, z0 + s_ * (DB - 0.010)), (DX * s_ - 0.03 * s_, HB - 0.031, z0 + s_ * (DB - 0.010)), Z * s_, 0.046, GRAVE[1])
        for sx in (-1, 1):
            silhouette(o, 'chene', [(-0.15, 0.0), (-0.05, 0.0), (0.0, 0.085), (0.05, 0.0), (0.15, 0.0), (0.105, 0.20), (0.145, 0.392), (-0.145, 0.392), (-0.105, 0.20)], (sx * 0.52, 0, z0), Z, UP, 1.0, 0.055, tints(rng, CH, 0.05))
        poutre(o, 'chene', (-0.54, 0.24, z0), (0.54, 0.24, z0), 0.040, 0.070, UP, tints(rng, CH, 0.04), 0.010, rng)
        if i == 1:
            peau(o, [(-0.52, HB + 0.022, z0), (-0.15, HB + 0.026, z0 + 0.01), (0.22, HB + 0.022, z0)], [UP] * 3, 0.27, (1.0, 0.99, 0.98), (0.80, 0.78, 0.78), rng, 13, 20, pattes=0.07, tombe=2.4, queue=False)
    # le repas : pain noir, fromage, ragoût, cornes et chopes ; une hache plantée au bout de la table
    chandelier(b, (0.02, H, -0.10), 3, 0.30, 0.13, 'forge', FER_CLAIR, 0.12, rng, 20)
    planche(b, 'chene', (-0.44, H + 0.011, 0.10), (-0.10, H + 0.011, 0.14), 0.24, 0.022, UP, np.asarray(MIEL) * 0.9, 0.006, rng)
    pain(b, (-0.33, H + 0.022, 0.13), 0.24, 0.13, 0.10, 12, rng, 0.82)
    fromage(b, (-0.17, H + 0.022, 0.15), 0.075, 0.055, 40, rng)
    couteau(b, (-0.24, H + 0.028, 0.045), unit((1, 0, 0.12)), 0.22)
    for x, z in ((0.34, 0.27), (-0.40, -0.27)):
        bol(b, (x, H, z), 0.088, 0.065, rng=rng)
        louche(b, np.array((x + 0.02, H + 0.05, z - 0.01)), np.array((x + 0.13, H + 0.12, z - 0.06)), 0.020, 'chene', VIEUX, rng)
    chope(b, (0.17, H, 0.30), 0.050, 0.13, 'chene', FUME, ('forge', FER_CLAIR), 30, True, rng)
    chope(b, (-0.17, H, -0.30), 0.050, 0.13, 'chene', FUME, ('forge', FER_CLAIR), 200, True, rng)
    corne(b, (-0.58, H + 0.035, 0.24), unit((0.9, 0.02, 0.45)), 0.27, 0.030, UP, cercle=('laiton', ARGENT))
    q = np.array((0.47, H + 0.135, -0.27))
    hache(b, q + unit((-0.62, 0.62, 0.30)) * 0.50, q - unit((-0.62, 0.62, 0.30)) * 0.05, (-0.70, -0.72, 0.0), rng, 0.19, FUME, 0.017)


def bourgmestre(e):
    b, rng = e.partie('table'), e.rng
    piece_(e, 2, **SALLE)
    BO, R = np.asarray(MIEL) * (0.90, 0.84, 0.80), np.array((0.60, 0.10, 0.11))
    block(b, 'chene', (0, H - 0.022, 0), (2 * DX, 0.044, 2 * DZ), BO * 1.05, None, 0.016, 0.002, rng, 0.2)
    block(b, 'chene', (0, H - 0.055, 0), (2 * DX - 0.05, 0.026, 2 * DZ - 0.05), BO * 0.9, None, 0.008)
    quad_cadre(b, 'laiton', [np.array(k) for k in ((-DX, H + 0.0008, DZ), (DX, H + 0.0008, DZ), (DX, H + 0.0008, -DZ), (-DX, H + 0.0008, -DZ))], X, 0.055, 0.010, OR)
    for k in range(1, 4):
        z = -DZ + 2 * DZ * k / 4
        quad(b, 'lisse', (-DX + 0.07, H + 0.0007, z + 0.0015), (DX - 0.07, H + 0.0007, z + 0.0015), (DX - 0.07, H + 0.0007, z - 0.0015), (-DX + 0.07, H + 0.0007, z - 0.0015), BO * 0.45)

    def pieds(o, x, z, h, r):
        block(o, 'chene', (x, h - 0.055, z), (2.2 * r, 0.11, 2.2 * r), tints(rng, BO, 0.04), None, 0.006)
        tournage(o, 'chene', [(0.62 * r, 0.115), (1.05 * r, 0.135), (0.70 * r, 0.165), (0.95 * r, 0.24 * h / 0.7 + 0.06), (1.10 * r, 0.36 * h / 0.7 + 0.06), (0.62 * r, h - 0.17), (0.95 * r, h - 0.15), (0.62 * r, h - 0.13), (0.62 * r, h - 0.10)], (x, 0, z), UP, 14, BO * 1.05, rng)
        block(o, 'chene', (x, 0.075, z), (2.1 * r, 0.085, 2.1 * r), tints(rng, BO, 0.04), None, 0.006)
        tournage(o, 'chene', [(0.6 * r, 0.0), (0.95 * r, 0.012), (0.95 * r, 0.030), (0.6 * r, 0.036)], (x, 0, z), UP, 12, BO * 0.9, rng)
    for sx in (-1, 1):
        for sz in (-1, 1):
            pieds(b, sx * 0.60, sz * 0.36, H - 0.066, 0.045)
        poutre(b, 'chene', (sx * 0.60, 0.075, -0.36), (sx * 0.60, 0.075, 0.36), 0.045, 0.045, UP, BO, 0.008, rng)
        planche(b, 'chene', (sx * 0.60, H - 0.12, -0.33), (sx * 0.60, H - 0.12, 0.33), 0.11, 0.024, X * sx, BO * 0.95, 0.005, rng)
        z = 0.32 * sx
        frise(b, 2, 'arcs', (sx * 0.613, H - 0.12, z), (sx * 0.613, H - 0.12, -z), X * sx, 0.095, DORE)
        planche(b, 'chene', (-0.56, H - 0.12, sx * 0.36), (0.56, H - 0.12, sx * 0.36), 0.11, 0.024, Z * sx, BO * 0.95, 0.005, rng)
        frise(b, 2, 'arcs', (-0.55 * sx, H - 0.12, sx * 0.373), (0.55 * sx, H - 0.12, sx * 0.373), Z * sx, 0.095, DORE)
    poutre(b, 'chene', (-0.60, 0.075, 0), (0.60, 0.075, 0), 0.055, 0.045, UP, BO, 0.008, rng)
    tournage(b, 'chene', [(0.05, 0.0), (0.05, 0.02), (0.022, 0.04), (0.052, 0.09), (0.058, 0.13), (0.026, 0.18), (0.034, 0.20), (0.0, 0.25)], (0, 0.095, 0), UP, 16, BO * 1.05, rng)
    P = nappage(DX + 0.012, -0.19, 0.19, H + 0.007, 0.26, rng, 0.022, 0.006, (41, 11), 0.0)                                 # le chemin de table
    etaler(b, P, 'brocart', R, rng, ('frise2', DORE, 4))
    for sx in (-1, 1):
        for k in range(7):
            q = np.array((sx * (DX + 0.016), H - 0.285, -0.18 + 0.06 * k))
            tournage(b, 'laine', [(0.005, 0.0), (0.011, -0.012), (0.013, -0.055), (0.0, -0.056)][::-1], q, UP, 6, (0.88, 0.66, 0.30))
    for o, z0, sg in bancs(e):
        block(o, 'chene', (0, HB - 0.052, z0), (2 * DX, 0.036, 2 * DB), BO * 1.05, None, 0.012, 0.002, rng, 0.2)
        for sx in (-1, 1):
            for sz in (-1, 1):
                pieds(o, sx * 0.60, z0 + sz * 0.115, HB - 0.070, 0.030)
            poutre(o, 'chene', (sx * 0.60, 0.075, z0 - 0.11), (sx * 0.60, 0.075, z0 + 0.11), 0.032, 0.036, UP, BO, 0.006, rng)
        poutre(o, 'chene', (-0.60, 0.075, z0), (0.60, 0.075, z0), 0.036, 0.036, UP, BO, 0.006, rng)
        for sz in (-1, 1):
            planche(o, 'chene', (-0.57, HB - 0.105, z0 + sz * 0.125), (0.57, HB - 0.105, z0 + sz * 0.125), 0.075, 0.020, Z * sz, BO * 0.95, 0.004, rng)
            frise(o, 2, 'losanges', (-0.56 * sz, HB - 0.105, z0 + sz * 0.136), (0.56 * sz, HB - 0.105, z0 + sz * 0.136), Z * sz, 0.062, DORE)
        for sx in (-1, 1):
            coussin(o, (sx * 0.345, HB - 0.040, z0), 0.64, 0.33, 0.072, R, 'laine', ('laiton', OR))
    # le repas du bourgmestre : tourte, raisin, étain et vin
    chandelier(b, (0.0, H + 0.008, 0.0), 4, 0.36, 0.15, 'dorure', OR, 0.12, rng, 45)
    for x, z in ((-0.42, 0.31), (0.40, 0.31), (-0.40, -0.31), (0.42, -0.31)):
        assiette(b, (x, H, z), 0.105)
        gobelet(b, (x + 0.16, H, z - np.sign(z) * 0.03), 0.034, 0.105, 'dorure', OR)
    q = np.array((-0.36, H + 0.008, 0.0))
    assiette(b, q, 0.150, 'laiton', OR)
    tournage(b, 'croute', [(0.0, 0.0), (0.105, 0.0), (0.122, 0.055), (0.112, 0.062), (0.085, 0.080), (0.0, 0.090)], q + UP * 0.008, UP, 22, (0.98, 0.84, 0.62), rng)
    for k in range(3):
        for a in (0, 1):
            t = np.linspace(-1, 1, 7)
            o_ = (k - 1) * 0.055
            w = math.sqrt(max(0.105 ** 2 - o_ ** 2, 0))
            p = np.stack([t * w, 0.068 + 0.030 * (1 - (t * w) ** 2 / 0.0121 - o_ ** 2 / 0.0121), np.full(7, o_)], 1)
            p = p if a == 0 else p[:, ::-1] * 1.0
            p = p if a == 0 else np.stack([np.full(7, o_), 0.071 + 0.030 * (1 - (t * w) ** 2 / 0.0121 - o_ ** 2 / 0.0121), t * w], 1)
            tube(b, 'croute', p + q, 0.0085, 6, tint=(1.0, 0.88, 0.66))
    q = np.array((0.36, H + 0.008, 0.02))
    assiette(b, q, 0.130, 'laiton', OR)
    for k in range(34):                                                                                                    # une grappe
        a, r_ = rng.uniform(0, 6.28), 0.082 * math.sqrt(rng.uniform(0, 1))
        boule(b, 'glacis', q + (math.sin(a) * r_, 0.022 + 0.060 * (1 - (r_ / 0.09) ** 2) * rng.uniform(0.5, 1), math.cos(a) * r_), 0.0135, ((0.62, 0.30, 0.56), (0.54, 0.24, 0.46), (0.70, 0.42, 0.62))[k % 3], 7, 5)
    cruche(b, (0.14, H, -0.27), 0.062, 0.20, (0.80, 0.82, 0.86), 'acier', True, 40, rng)


def capitaine(e):
    b, rng = e.partie('table'), e.rng
    piece_(e, 3, **SALLE)
    BOIS, OS_ = np.array((0.80, 0.79, 0.76)), np.array((1.0, 0.985, 0.94))
    BZ = np.asarray(BRONZE) * 1.25
    n = 6
    for k in range(n):                                                                                                     # un bout de pont : bordés et calfatage
        z = -DZ + 2 * DZ * (k + 0.5) / n
        planche(b, 'chene', (-DX, H, z), (DX, H, z), 2 * DZ / n - 0.008, 0.060, UP, tints(rng, BOIS, 0.07), 0.005, rng)
    block(b, 'goudron', (0, H - 0.034, 0), (2 * DX - 0.03, 0.046, 2 * DZ - 0.02), (0.30, 0.30, 0.32), None, 0.002)
    t = np.linspace(0, 2 * math.pi, 61)[:-1]
    c, s_ = np.cos(t), np.sin(t)
    tour_ = np.stack([np.sign(c) * np.minimum(np.abs(c) * 3.0, 1) ** 0.6 * (DX + 0.004), np.full(60, H - 0.030), np.sign(s_) * np.minimum(np.abs(s_) * 2.2, 1) ** 0.6 * (DZ + 0.004)], 1)
    cord(b, np.vstack([tour_, tour_[:1]]), 0.017, 7, 0.95)
    for sx in (-1, 1):                                                                                                     # quatre coins de bronze
        for sz in (-1, 1):
            block(b, 'laiton', (sx * (DX - 0.055), H + 0.002, sz * (DZ - 0.055)), (0.115, 0.010, 0.115), BZ, None, 0.004)
            for i, j in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                rivet(b, (sx * (DX - 0.055) + i * 0.038, H + 0.008, sz * (DZ - 0.055) + j * 0.038), UP, 0.007, 'laiton', BZ * 1.2)
    signe(b, 3, 'rose', (0.0, H + 0.001, 0.0), UP, 0.66, -Z, (0.24, 0.40, 0.46))
    for sx in (-1, 1):                                                                                                     # deux vertèbres de baleine pour pieds
        vertebre_debout(b, (sx * 0.43, 0.046, 0.0), 0.622, (-sx, 0, 0), tints(rng, OS_, 0.03))
        for y, r_ in ((0.026, 0.235), (0.678, 0.215)):
            tournage(b, 'chene', [(r_ * 0.96, -0.026), (r_, -0.016), (r_, 0.012), (r_ * 0.96, 0.020), (0.0, 0.020)] if y < 0.3 else [(0.0, -0.016), (r_ * 0.96, -0.016), (r_, -0.006), (r_, 0.012)], (sx * 0.43, y, 0), UP, 20, BOIS * 0.86, rng)
    for i, (o, z0, sg) in enumerate(bancs(e)):
        for k in range(2):
            planche(o, 'chene', (-DX, HB, z0 + (k - 0.5) * 0.170), (DX, HB, z0 + (k - 0.5) * 0.170), 0.164, 0.054, UP, tints(rng, BOIS, 0.07), 0.010, rng)
        for sx in (-1, 1):
            vertebre_debout(o, (sx * 0.44, 0.028, z0 + sg * 0.02), 0.366, (0, 0, -sg), tints(rng, OS_, 0.04), 3000)
            block(o, 'chene', (sx * 0.44, 0.014, z0 + sg * 0.01), (0.34, 0.028, 0.30), BOIS * 0.85, None, 0.008)
            for q in (-0.016, 0.016):                                                                                      # liés aux planches
                cord(o, np.array([(sx * 0.44 + q, HB + 0.006, z0 + v * 0.180 * (1 if abs(v) > 0.9 else 1)) for v in (-1, -0.5, 0, 0.5, 1)] + [(sx * 0.44 + q, HB - 0.06, z0 + 0.176), (sx * 0.44 + q, HB - 0.06, z0 - 0.176), (sx * 0.44 + q, HB + 0.006, z0 - 0.180)]), 0.008, 5, 0.9)
        if i == 1:
            coussin(o, (-0.30, HB + 0.002, z0), 0.52, 0.32, 0.085, (0.36, 0.48, 0.57), 'laine', 'corde')
        else:
            coussin(o, (0.28, HB + 0.002, z0), 0.52, 0.32, 0.085, (0.82, 0.83, 0.82), 'laine', 'corde')
    # la pêche du jour, un crabe, la lanterne et la carte
    o = lampe(3, 1.35, rng)
    b.merge(o, (0.02, H + 0.385, -0.12))
    tournage(b, 'chene', [(0.095, 0.0), (0.095, 0.018), (0.060, 0.030), (0.050, 0.030), (0.0, 0.028)], (0.02, H, -0.12), UP, 18, BOIS * 0.8, rng)
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.5
        d = np.array((math.sin(a), 0, math.cos(a)))
        tube(b, 'os', Ch.spline(np.array([(0.02, H + 0.015, -0.12) + d * 0.080, (0.02, H + 0.14, -0.12) + d * 0.125, (0.02, H + 0.30, -0.12) + d * 0.070, (0.02, H + 0.385, -0.12) + d * 0.004]), 14), (0.012, 0.007), 7, tint=np.asarray(IVOIRE) * 0.92)
    ligature(b, (0.02, H + 0.375, -0.12), UP, 0.012, 0.04, 0.007, (0.85, 0.82, 0.75))
    planche(b, 'chene', (-0.56, H + 0.012, 0.20), (-0.12, H + 0.012, 0.25), 0.26, 0.022, UP, BOIS * 0.80, 0.008, rng)
    for k in range(3):
        poisson(b, (-0.34 + 0.012 * k, H + 0.050, 0.155 + 0.075 * k), unit((1.0, 0, 0.12 + 0.05 * k)), unit((0, 0.35, 1)), 0.33 - 0.03 * k, ((0.60, 0.68, 0.72), (0.70, 0.66, 0.60), (0.55, 0.64, 0.70))[k], rng=rng)
    crabe(b, (0.44, H + 0.012, 0.22), 0.085, 30)
    chope(b, (0.24, H, 0.31), 0.050, 0.13, 'bois', (0.90, 0.90, 0.88), ('laiton', BRONZE), 20, True, rng)
    chope(b, (-0.26, H, -0.32), 0.050, 0.13, 'bois', (0.90, 0.90, 0.88), ('laiton', BRONZE), 190, True, rng)
    bouteille(b, (0.24, H, -0.30), 0.27, (0.20, 0.34, 0.32), 0, (0.56, 0.16, 0.13))
    u, v = np.meshgrid(np.linspace(-1, 1, 15), np.linspace(-1, 1, 7), indexing='ij')                                      # la carte, un coin roulé
    P = np.stack([0.50 + 0.15 * u, H + 0.006 + 0.030 * np.clip(np.abs(u) - 0.80, 0, 1) / 0.2, -0.20 + 0.11 * v], -1) @ np.eye(3)
    toile(b, P, 'lisse', (0.86, 0.80, 0.66))
    signe(b, 3, 'rose', (0.50, H + 0.0085, -0.20), UP, 0.16, -Z, (0.42, 0.20, 0.14))
    for x, z in ((0.40, -0.13), (0.60, -0.27)):
        coquille(b, (x, H + 0.012, z), UP, 0.030)


CHOIX = {'numero': 94, 'element': "La table et ses bancs", 'boite': (1.4, 0.75, 1.9), 'choix': {
    1: {'titre': "La table du clan", 'texte': "madriers ferrés, flancs découpés aux bêtes nouées, peau de mouton, une hache plantée dedans", 'fait': clan},
    2: {'titre': "La table du bourgmestre", 'texte': "pieds tournés, arcades dorées, chemin de table rouge, coussins, étain et tourte", 'fait': bourgmestre},
    3: {'titre': "La table du capitaine", 'texte': "bout de pont calfaté, vertèbres de baleine pour pieds, rose des vents peinte, coins de bronze", 'fait': capitaine}}}
V = {'creux': [-6.0, 7.6, -2.6, 3.0]}
VUES = {'groupe_haut': 560, 'jeu': {'decor': 'table', 'cap': 32, 'plongee': 20}, 'groupe': [('r0_0', 1.0)], 'rangs': [
    (900, [vue((0, 0.60, 0.05), 0.98, 1.42, 30, 17, **V), vue((0, 0.66, 0.0), 0.90, 0.86, -42, 11, **V)]),
    (720, [vue((0, 0.66, 0.05), 1.04, 1.24, 24, 12, nuit=1, clarte=2.0, **V), vue((0.0, 0.86, 0.05), 0.46, 1.10, -14, 34, **V), vue((0.42, 0.42, 0.55), 0.44, 0.78, 46, 9, **V)])]}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
