"""93. Le lit des maisons (home_mesh.gd, « bed ») : 1,1 x 0,55 x 2,1 m, la tête contre le mur (z = 0), les pieds vers la pièce.
Ce qui dépasse 0,55 m (chevet, ciel de lit, proue) n'arrête personne, comme le chevet d'aujourd'hui.
python e93_lit.py <dossier> [choix] [brouillon]"""
import sys

from interieur import *  # noqa: F401,F403

L_, P_ = 0.55, 2.10


def clan(e):
    """Le lit du clan : chêne noir, têtes de dragon, peau de loup."""
    b, rng = e.partie('lit'), e.rng
    m = piece_(e, 1, lampes=(-1.35,))
    CH, AC = np.asarray(FUME) * 1.12, (0.62, 0.64, 0.70)
    for sx in (-1, 1):
        for z, h, k in ((0.075, 1.34, 0.46), (P_ - 0.06, 0.78, 0.36)):
            poutre(b, 'chene', (sx * 0.495, 0, z), (sx * 0.495, h, z), 0.115, 0.115, Z, tints(rng, CH, 0.05), 0.014, rng)
            av = unit((sx * 0.22, 0.02, 1.0))
            g = k / 0.46
            col = np.array([(sx * 0.495, h - 0.02, z), (sx * 0.495, h + 0.07 * g, z - 0.012), (sx * 0.497, h + 0.14 * g, z + 0.012), (sx * 0.505, h + 0.185 * g, z + 0.06 * g)])
            tube(b, 'chene', Ch.spline(col, 12), np.interp(np.linspace(0, 1, 12), (0, 0.33, 0.66, 1), (0.062, 0.050, 0.046, 0.050)) * (0.55 + 0.45 * g), 10, 12, 1.0, Z, CH * 1.1)
            for q in range(3):                                                                                              # la crinière, en crans
                c_ = col[0] + (0, 0.05 + 0.055 * q * g, -0.045 * g)
                tube(b, 'chene', [c_, c_ + (0, 0.035 * g, -0.045 * g), c_ + (0, 0.075 * g, -0.05 * g)], (0.020 * g, 0.014 * g, 0.002), 6, tint=CH * 1.2)
            sculpture(b, 'dragon', 'chene', (sx * 0.505, h + 0.185 * g, z + 0.055 * g), av, UP, k, tints(rng, CH * 1.15, 0.03), 3200)
            yeux(b, (sx * 0.505, h + 0.185 * g, z + 0.055 * g), av, UP, k, (0.98, 0.66, 0.24), 'laiton')
        # les longs pans, tressés
        planche(b, 'chene', (sx * 0.505, 0.33, 0.10), (sx * 0.505, 0.33, P_ - 0.10), 0.27, 0.055, X * sx, tints(rng, CH * 0.95, 0.04), 0.012, rng)
        a, z = (0.535, 0.33, P_ - 0.13), (0.535, 0.33, 0.14)
        frise_large(b, 1, 'tresse', (sx * a[0], a[1], a[2] if sx > 0 else z[2]), (sx * z[0], z[1], z[2] if sx > 0 else a[2]), X * sx, 0.19, AC, 1.7)
    for i, (y, l) in enumerate(((0.42, 0.24), (0.665, 0.24), (0.91, 0.24), (1.155, 0.24))):                               # le chevet
        planche(b, 'chene', (-0.45, y, 0.075), (0.45, y, 0.075), l, 0.050, Z, tints(rng, CH, 0.07), 0.010, rng)
    P = np.array([(-0.46, 1.27), (0.46, 1.27), (0.30, 1.42), (0.10, 1.52), (0.0, 1.55), (-0.10, 1.52), (-0.30, 1.42)])
    silhouette(b, 'chene', [tuple(q) for q in P], (0, 0, 0.075), X, UP, 1.0, 0.055, CH * 1.02)
    signe(b, 1, 'corbeau', (0, 1.13, 0.103), Z, 0.46, UP, (0.86, 0.88, 0.95))
    frise(b, 1, 'runes', (-0.42, 0.86, 0.102), (0.42, 0.86, 0.102), Z, 0.10, GRAVE[1])
    planche(b, 'chene', (-0.45, 0.46, P_ - 0.06), (0.45, 0.46, P_ - 0.06), 0.30, 0.050, Z, tints(rng, CH, 0.05), 0.010, rng)                       # le pied
    planche(b, 'chene', (-0.45, 0.72, P_ - 0.06), (0.45, 0.72, P_ - 0.06), 0.18, 0.050, Z, tints(rng, CH, 0.05), 0.010, rng)
    frise_large(b, 1, 'spirales', (-0.42, 0.72, P_ - 0.032), (0.42, 0.72, P_ - 0.032), Z, 0.14, AC, 1.3)
    signe(b, 1, 'betes', (0, 0.46, P_ - 0.034), Z, 0.27, UP, (0.80, 0.82, 0.90))
    rivets(b, [(sx * x, y, P_ - 0.034) for sx in (-1, 1) for x in (0.40, 0.33) for y in (0.38, 0.54)], Z, 0.012)
    # la couche : paille, laine grise, une peau de loup
    matelas(b, 0.92, 0.10, P_ - 0.09, 0.34, 0.56, (0.82, 0.80, 0.76), rng)
    bouchon(b, np.stack([rng.uniform(-0.46, 0.46, 60) * 0 + rng.choice((-0.44, 0.44), 60), rng.uniform(0.44, 0.50, 60), rng.uniform(0.3, 1.9, 60)], 1), UP * 0.2 + X * 0, rng, 0.10)
    etaler(b, nappage(0.475, 0.62, P_ - 0.10, 0.575, 0.10, rng, 0.05, 0.010), 'laine', (0.42, 0.47, 0.57), rng, ('frise1', (0.70, 0.72, 0.78), 3))
    etaler(b, nappage(0.480, 0.56, 0.80, 0.592, 0.11, rng, 0.05, 0.010, (41, 9)), 'laine', (0.86, 0.86, 0.86), rng)
    peau(b, [(0.02, 0.600, 0.92), (0.0, 0.612, 1.30), (-0.01, 0.612, 1.70), (0.0, 0.60, 1.99)], [UP] * 4, 0.50, (1.0, 0.99, 1.0), (0.60, 0.60, 0.66), rng, 15, 26, pattes=0.10, tombe=0.10, queue=False)
    oreiller(b, (0, 0.560, 0.355), 0.80, 0.44, 0.20, (0.88, 0.88, 0.88), -22, 0, rng=rng)
    tournage(b, 'laine', [(0.0, -0.42), (0.07, -0.41), (0.10, -0.36), (0.105, 0.0), (0.10, 0.36), (0.07, 0.41), (0.0, 0.42)], (0, 0.655, 0.175), X, 16, (0.46, 0.17, 0.17))
    # au montant : une corne à boire et sa courroie
    corne(b, (0.575, 0.98, 0.16), unit((0.1, 0.75, 0.55)), 0.26, 0.030, X, cercle=('laiton', ARGENT))
    s = e.partie('salle')
    bouclier_rond(s, m.at(4.05, 1.86, 0.11), m.n, 0.36, rng, (0.36, 0.42, 0.52), (0.20, 0.21, 0.24))


def bourgeois(e):
    """Le lit à ciel : chêne miel, rideaux rouges, courtepointe capitonnée."""
    b, rng = e.partie('lit'), e.rng
    piece_(e, 2, lampes=(1.42,))
    BO, R = np.asarray(MIEL) * (0.86, 0.80, 0.76), np.array((0.60, 0.10, 0.11))
    OR_ = ('dorure', OR)
    f = Mur((-0.47, 0, 0.055), (0.47, 0, 0.055), 2.0)
    planche(b, 'chene', (0, 0.30, 0.035), (0, 2.06, 0.035), 0.96, 0.040, Z, BO * 0.80, 0.004, rng)
    for i in range(3):
        panneau(b, f, 0.94 * i / 3 + 0.005, 0.94 * (i + 1) / 3 - 0.005, 0.60, 1.22, 0.0, rng, BO, 0.045, 0.028, champ=BO * 1.12)
    frise_large(b, 2, 'arcs', (-0.46, 1.34, 0.070), (0.46, 1.34, 0.070), Z, 0.19, DORE, 1.5)
    for y in (1.235, 1.445):
        poutre(b, 'chene', (-0.48, y, 0.075), (0.48, y, 0.075), 0.035, 0.05, Z, BO * 1.05, 0.008, rng)
    ecu(b, (0, 1.72, 0.085), Z, 0.34, 0.40, 2, 'tour', (0.60, 0.10, 0.11), DORE, OR_)
    for sx in (-1, 1):                                                                                                     # les montants du chevet, tournés, jusqu'au ciel
        poutre(b, 'chene', (sx * 0.505, 0, 0.075), (sx * 0.505, 2.08, 0.075), 0.095, 0.095, Z, tints(rng, BO, 0.04), 0.010, rng)
        poutre(b, 'chene', (sx * 0.505, 0.33, 0.10), (sx * 0.505, 0.33, P_ - 0.10), 0.055, 0.25, UP, tints(rng, BO, 0.04), 0.012, rng)
        z0, z1 = (P_ - 0.14, 0.15) if sx > 0 else (0.15, P_ - 0.14)
        frise_large(b, 2, 'losanges', (sx * 0.534, 0.33, z0), (sx * 0.534, 0.33, z1), X * sx, 0.17, DORE, 1.5)
        console(b, Mur((sx * 0.505 - 0.05, 0, 0.12), (sx * 0.505 + 0.05, 0, 0.12), 3), 0.05, 1.98, 0.40, 0.44, rng, BO, large=0.055)
        # au pied : des quilles tournées sous une boule d'or
        z = P_ - 0.065
        poutre(b, 'chene', (sx * 0.495, 0, z), (sx * 0.495, 0.80, z), 0.10, 0.10, Z, tints(rng, BO, 0.04), 0.010, rng)
        tournage(b, 'chene', [(0.048, 0.0), (0.052, 0.02), (0.028, 0.05), (0.034, 0.08), (0.046, 0.13), (0.040, 0.18), (0.022, 0.22), (0.040, 0.24), (0.040, 0.26), (0.0, 0.262)], (sx * 0.495, 0.80, z), UP, 14, BO * 1.05, rng)
        sculpture_pomme(b, (sx * 0.495, 1.055, z), 0.034, *OR_)
    g = Mur((-0.45, 0, P_ - 0.045), (0.45, 0, P_ - 0.045), 1)
    planche(b, 'chene', (0, 0.24, P_ - 0.065), (0, 0.80, P_ - 0.065), 0.90, 0.035, Z, BO * 0.8, 0.004, rng)
    for i in range(3):
        panneau(b, g, 0.90 * i / 3 + 0.005, 0.90 * (i + 1) / 3 - 0.005, 0.25, 0.68, 0.0, rng, BO, 0.04, 0.026, champ=BO * 1.12)
    poutre(b, 'chene', (-0.46, 0.815, P_ - 0.065), (0.46, 0.815, P_ - 0.065), 0.10, 0.05, UP, BO * 1.05, 0.014, rng)
    frise(b, 2, 'rosettes', (-0.44, 0.735, P_ - 0.040), (0.44, 0.735, P_ - 0.040), Z, 0.085, DORE)
    # le ciel : un petit rempart doré, sa pente d'étoffe, ses rideaux noués
    ZC = 0.70
    for y, l, h, t in ((2.02, 0.035, 0.05, 1.0), (2.115, 0.045, 0.14, 0.94), (2.205, 0.075, 0.04, 1.06)):
        d = l - 0.045
        for a, z in (((-0.58 - d, y, ZC + d), (0.58 + d, y, ZC + d)), ((-0.58 - d, y, 0.02), (-0.58 - d, y, ZC + d)), ((0.58 + d, y, 0.02), (0.58 + d, y, ZC + d))):
            poutre(b, 'chene', a, z, l, h, UP, BO * t, 0.008, rng)
    for a, z, n in (((-0.58, 2.115, ZC + 0.024), (0.58, 2.115, ZC + 0.024), Z), ((0.604, 2.115, ZC), (0.604, 2.115, 0.03), X), ((-0.604, 2.115, 0.03), (-0.604, 2.115, ZC), -X)):
        frise(b, 2, 'pampre', a, z, n, 0.115, DORE)
    for k in range(9):
        block(b, 'chene', ((k - 4) * 0.145, 2.255, ZC + 0.02), (0.085, 0.075, 0.035), tints(rng, BO, 0.04), None, 0.006)
    for sx in (-1, 1):
        for k in range(5):
            block(b, 'chene', (sx * 0.60, 2.255, ZC - 0.125 - 0.145 * k), (0.035, 0.075, 0.085), tints(rng, BO, 0.04), None, 0.006)
        sculpture_pomme(b, (sx * 0.60, 2.225, ZC + 0.02), 0.030, *OR_)
    quad(b, 'brocart', (-0.57, 2.03, 0.02), (0.57, 2.03, 0.02), (0.57, 2.03, ZC), (-0.57, 2.03, ZC), R * 0.9)
    quad(b, 'chene', (-0.57, 2.19, ZC), (0.57, 2.19, ZC), (0.57, 2.19, 0.02), (-0.57, 2.19, 0.02), BO * 0.6)
    galon = (0.95, 0.72, 0.32)
    rideau(b, (-0.565, 0, ZC - 0.01), (0.565, 0, ZC - 0.01), 2.03, 1.86, Z, 'brocart', R, rng, 9, 0.014, galon=galon, n=(73, 4))
    for sx in (-1, 1):
        rideau(b, (sx * 0.560, 0, 0.13), (sx * 0.560, 0, ZC - 0.02), 2.03, 1.86, X * sx, 'brocart', R, rng, 5, 0.014, galon=galon, n=(45, 4))
        rideau(b, (sx * 0.575, 0, 0.14), (sx * 0.575, 0, 0.62), 2.00, 0.24, X * sx, 'brocart', R * 1.02, rng, 6, 0.028, 1.10, 0.34, galon, vers=0.0)
    # la literie
    matelas(b, 0.92, 0.10, P_ - 0.10, 0.36, 0.56, (0.92, 0.90, 0.84), rng)
    etaler(b, nappage(0.485, 0.74, P_ - 0.10, 0.575, 0.12, rng, 0.05, 0.008), 'brocart', R, rng, ('frise2', DORE, 3))
    capiton(b, (0, 0.590, 1.36), X, -Z, UP, 0.88, 1.24, rng, 'brocart', R * 1.05, 0.15, 0.022, ('laiton', OR), bosse=0.012)
    etaler(b, nappage(0.490, 0.58, 0.84, 0.600, 0.13, rng, 0.05, 0.008, (41, 9)), 'laine', (0.92, 0.92, 0.90), rng, ('frise2', (0.90, 0.76, 0.52), 2))
    for sx in (-1, 1):
        oreiller(b, (sx * 0.225, 0.590, 0.36), 0.46, 0.44, 0.21, (0.92, 0.92, 0.90), -42, sx * 5, rng=rng)
    traversin(b, (0.0, 0.672, 0.575), 0.46, 0.074, R * 1.05, glands=(0.80, 0.62, 0.32))


def barque(e):
    """Le lit-bateau : une petite coque à clins, des côtes de baleine, une courtepointe de carreaux."""
    b, rng = e.partie('lit'), e.rng
    piece_(e, 3, lampes=())
    BL, OS_ = np.array((0.92, 0.93, 0.92)), np.asarray(IVOIRE) * (0.90, 0.88, 0.83)
    BOIS = np.array((0.78, 0.77, 0.74))
    DEMI = P_ / 2
    large = lambda t: 0.55 * np.interp(t, (0, 0.06, 0.18, 0.34, 0.55, 0.8, 1.0), (0.05, 0.36, 0.70, 0.92, 1.0, 0.99, 0.93))
    livet = lambda t: 0.62 + 0.36 * np.clip(1 - t / 0.42, 0, 1) ** 2.2 + 0.10 * np.clip((t - 0.7) / 0.3, 0, 1) ** 2

    def S(t, f):
        t, f = np.broadcast_arrays(np.asarray(t, float), np.asarray(f, float))
        w, h = large(t), livet(t)
        bas = 0.10 + 0.16 * np.clip(1 - t / 0.22, 0, 1) ** 1.6
        a = f * math.pi / 2
        elan = 0.16 * np.clip(1 - t / 0.20, 0, 1) * (1 - f)                                                                 # l'étrave s'élance
        return np.stack([DEMI - P_ * t + elan * 0.6, bas + (h - bas) * (1 - np.sin(a) ** 1.25), w * np.cos(a) ** 0.62], -1)

    o = Bag()
    teintes = [np.array((0.36, 0.50, 0.54)), BL, BL, BL * 0.97, BL * 0.95, BL * 0.92]
    bordage(o, 'blanc', S, 6, teintes, rng, 22, 0.016, 1.3, dedans=(0.60, 0.58, 0.54), spread=0.05)
    t = np.linspace(0.0, 1.0, 26)
    for sg in (1, -1):                                                                                                     # la lisse et son cordage
        lisse_ = S(t, 0 * t) * (1, 1, sg)
        poutre(o, 'bois', lisse_ + (0, 0.018, 0), None, 0.055, 0.036, UP, tints(rng, BOIS, 0.03), 0.010, rng)
        cord(o, S(t[2:], 0 * t[2:] + 0.16) * (1, 1, sg) + (0, 0, sg * 0.022), 0.013, 6, 0.95)
        for q in (0.40, 0.70):
            p = S(np.array((q,)), np.array((0.0,)))[0] * (1, 1, sg)
            anneau(o, 'laiton', p + (0, 0.065, 0), X, 0.030, 0.007, BRONZE, 14, 6)
    et = np.array([S(np.array((0.0,)), np.array((f,)))[0] * (1, 1, 0) for f in np.linspace(1.0, 0.0, 9)])
    et = np.vstack([[(DEMI - 0.55, 0.075, 0)], et + (0.012, 0, 0), [et[-1] + (0.055, 0.14, 0), et[-1] + (0.075, 0.24, 0)]])
    poutre(o, 'bois', Ch.spline(et, 26), None, 0.060, 0.085, Z, tints(rng, BOIS, 0.03), 0.012, rng)                         # l'étrave
    sculpture(o, 'queue', 'os', et[-1] - (0.004, 0.035, 0), (1, 0.1, 0), UP, 0.24, OS_, 3000)
    ligature(o, et[-1] - (0.004, 0.02, 0), (0.12, 1, 0), 0.045, 0.06, 0.010, (0.80, 0.78, 0.72), (0.040, 0.050))
    poutre(o, 'bois', (DEMI - 0.45, 0.075, 0), (-DEMI + 0.03, 0.075, 0), 0.07, 0.09, UP, BOIS * 0.9, 0.012, rng)             # la quille
    for x in (0.42, -0.62):                                                                                                # les deux bers
        q = np.array([(-0.36, 0.0), (0.36, 0.0), (0.33, 0.19), (0.25, 0.145), (0.14, 0.115), (0.0, 0.105), (-0.14, 0.115), (-0.25, 0.145), (-0.33, 0.19)])
        silhouette(o, 'bois', [tuple(k) for k in q], (x, 0, 0), Z, UP, 1.0, 0.075, BOIS * 0.86)
    b.merge(o, (0, 0, DEMI), -90)
    # le tableau, à la tête : des planches bleues, la baleine, deux côtes nouées en ogive
    q = [(-0.50, 0.22), (0.50, 0.22), (0.53, 0.70), (0.47, 0.98), (0.30, 1.13), (0.0, 1.18), (-0.30, 1.13), (-0.47, 0.98), (-0.53, 0.70)]
    silhouette(b, 'blanc', q, (0, 0, 0.050), X, UP, 1.0, 0.05, (0.48, 0.62, 0.65))
    for k in range(1, 6):
        x = -0.53 + 1.06 * k / 6
        h = float(np.interp(abs(x), (0, 0.30, 0.47, 0.53), (1.17, 1.12, 0.97, 0.70)))
        quad(b, 'lisse', (x - 0.004, 0.30, 0.0765), (x + 0.004, 0.30, 0.0765), (x + 0.004, h, 0.0765), (x - 0.004, h, 0.0765), (0.16, 0.22, 0.24))
    signe(b, 3, 'baleine', (0, 0.92, 0.076), Z, 0.40, UP, (0.95, 0.95, 0.92))
    for sx in (-1, 1):
        c = Ch.spline(np.array([(sx * 0.545, 0.10, 0.10), (sx * 0.605, 0.60, 0.105), (sx * 0.545, 1.15, 0.11), (sx * 0.31, 1.58, 0.115), (-sx * 0.06, 1.86, 0.12 + 0.02 * sx)]), 26)
        tube(b, 'os', c, np.interp(np.linspace(0, 1, 26), (0, 0.4, 0.85, 1), (0.046, 0.042, 0.030, 0.010)), 10, 24, 0.78, Z, tints(rng, OS_, 0.03), rng, bump=0.02, seed=5 + sx)
        ligature(b, c[9], c[10] - c[8], 0.044, 0.07, 0.010, (0.80, 0.78, 0.72))
    ligature(b, (0, 1.80, 0.12), UP, 0.034, 0.08, 0.012, (0.80, 0.78, 0.72))
    b.merge(lampe(3, 1.45, rng), (0, 1.76, 0.16))
    # la couche : une courtepointe de carreaux bleus et blancs
    f_ = np.linspace(0, 1, 60)
    zs = np.linspace(0.05, 2.0, 40)
    dans = np.array([np.interp(0.42, *(lambda q: (q[::-1, 1], q[::-1, 2]))(S(np.full(60, 1 - z / P_), f_))) for z in zs])   # la demi-largeur de la coque, là où pose le matelas
    matelas(b, 0.94, 0.09, 1.80, 0.36, 0.56, (0.93, 0.92, 0.88), rng, raies=(0.62, 0.72, 0.80), taille=lambda z: np.clip((np.interp(z, zs, dans) - 0.035) / 0.47, 0.05, 1.0))
    P = nappage(0.505, 0.62, 1.80, 0.578, 0.02, rng, 0.05, 0.004, (41, 37), 0.03)
    P[..., 0] *= np.interp(P[..., 2], (0.6, 1.25, 1.55, 1.80), (1.0, 0.96, 0.82, 0.60))
    tons = [(0.30, 0.43, 0.56), (0.90, 0.91, 0.90), (0.46, 0.62, 0.68), (0.74, 0.80, 0.82), (0.22, 0.32, 0.44), (0.86, 0.80, 0.70)]
    ci, cj = np.linspace(0, len(P) - 1, 8).astype(int), np.linspace(0, P.shape[1] - 1, 10).astype(int)
    pris = {}
    for i in range(7):
        for j in range(9):
            libres = [k for k in range(6) if k not in (pris.get((i - 1, j)), pris.get((i, j - 1)))]
            pris[i, j] = k = libres[int(rng.integers(len(libres)))]
            q = P[ci[i]:ci[i + 1] + 1, cj[j]:cj[j + 1] + 1].copy()
            U, W = np.meshgrid(np.linspace(-1, 1, q.shape[0]), np.linspace(-1, 1, q.shape[1]), indexing='ij')
            q[..., 1] += 0.012 * (1 - U ** 4) * (1 - W ** 4)
            etaler(b, q, 'laine', np.array(tons[k]) * rng.uniform(0.93, 1.05))
    etaler(b, nappage(0.500, 0.52, 0.76, 0.592, 0.02, rng, 0.05, 0.004, (41, 9)), 'laine', (0.96, 0.95, 0.92), rng)
    oreiller(b, (0.02, 0.575, 0.33), 0.78, 0.42, 0.20, (0.90, 0.91, 0.91), -26, 0, rng=rng)
    oreiller(b, (-0.12, 0.670, 0.43), 0.38, 0.32, 0.15, (0.36, 0.48, 0.57), -44, 8, rng=rng)
    bouee(b, (0.60, 0.44, 1.10), 0.085, 0.20)
    cord(b, [(0.565, 0.64, 1.10), (0.605, 0.60, 1.10), (0.60, 0.545, 1.10)], 0.008, 5, 0.9)


CHOIX = {'numero': 93, 'element': "Le lit", 'boite': (1.1, 0.55, 2.1), 'choix': {
    1: {'titre': "Le lit du clan", 'texte': "chêne noir, têtes de dragon aux montants, tresses sculptées, peau de loup", 'fait': clan},
    2: {'titre': "Le lit à ciel", 'texte': "chêne miel, petit rempart doré, rideaux rouges noués d'or, courtepointe capitonnée", 'fait': bourgeois},
    3: {'titre': "Le lit-bateau", 'texte': "coque à clins, deux côtes de baleine en ogive, lanterne de verre, courtepointe de carreaux", 'fait': barque}}}
VUES = {'groupe_haut': 560, 'jeu': {'decor': 'lit', 'cap': 32, 'plongee': 20}, 'groupe': [('r0_0', 1.0)], 'rangs': [
    (980, [vue((0, 0.98, 1.05), 1.56, 1.24, 34, 15), vue((0, 1.02, 1.05), 1.56, 0.80, -20, 9)]),
    (720, [vue((0, 0.98, 1.05), 1.56, 1.24, 38, 13, nuit=1, clarte=2.0), vue((0.0, 1.16, 0.3), 0.80, 0.92, 18, 12), vue((0.40, 0.66, 1.95), 0.56, 0.78, 40, 14)])]}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
