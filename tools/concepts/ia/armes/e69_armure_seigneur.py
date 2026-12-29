"""69. L'armure de niveau 3 : le dragon des brumes, le grand maître, le léviathan.
python e69_armure_seigneur.py <dossier> [choix] [brouillon]   (pièces : torse, taille, casque, epaule, canon, cuisse, jambiere ; voir armure.py)"""
from armure import *  # noqa: F401,F403
from forge import balanes

ARGENT_MAT = ((104, 100, 93), (184, 178, 165))
OR_MAT = ((96, 62, 24), (200, 152, 76))                                  # l'or d'une armure de parade
MAILLE = ((80, 77, 72), (13, 12, 12))
SOMBRE = ((42, 40, 39), (70, 68, 64))                                    # l'acier noirci du dragon
FIL = ((60, 58, 55), (132, 127, 119))


def oeil(at, normal, r, seed, fond=(92, 44, 10), vif=(224, 142, 40)):
    """Un œil de dragon dans l'ambre : des fibres, un anneau sombre, une pupille fendue."""
    lire = plan(at, normal)

    def peint_(t):
        x, y = lire(t.P)
        d, a = np.hypot(x, y) / r, np.arctan2(y, x)
        n = L.gnoise(np.stack([np.cos(a) * 5, np.sin(a) * 5, d * 1.5], 1).astype(F), seed)
        c = L.mix(fond, vif, np.clip(0.62 + 0.55 * n - 0.55 * np.abs(d - 0.45), 0, 1))
        c = L.mix(c, (24, 10, 6), np.maximum(L.step(0.80, 0.98, d), L.step(1.0, 0.72, np.abs(x) / (r * 0.17 * np.sqrt(np.clip(1 - (y / (r * 0.86)) ** 2, 0.001, 1))))))
        return L.mix(c, (255, 232, 190), L.step(0.16, 0.08, np.hypot(x / r + 0.30, y / r - 0.34))), 0 * x
    return peint_


def brumes(e, m):
    """Des lames d'acier noirci en écailles de ventre, un manteau de fourrure claire à deux dragons d'argent ; casque à tête de dragon."""
    b = Buste(m)
    g = Gilet(m, b, 0.013, bas=0.940, aisselle=1.205, aise=0.010, large=(0.172, 0.156, 0.152, 0.156))
    F0, D0 = cuirasse(g, 0, bombe=0.024, arete=0.010, ecart=0.002), cuirasse(g, 1, bombe=0.012, arete=0.0, ecart=0.002)
    n = F0.shape[0] - 1
    bag = L.Kitbag()
    for G, cuts, pointe in ((F0, (0.0, 2.4, 4.9, 7.1, 9.2, n), 1.15), (D0, (0.0, 3.0, 5.8, 8.4, n), 0.85)):
        for j in range(len(cuts) - 1):
            last = j == len(cuts) - 2
            lame_de(bag, 'metal_lame', G, cuts[j] - (0.0 if j == 0 else 0.35), (lambda u, z=cuts[j + 1]: z) if last else (lambda u, z=cuts[j + 1]: z + pointe * (1 - abs(u))), 0.0015, 0.0065, 4, 13, 'metal_argent', 0.0032)
        K.closed_tube(bag, 'metal_argent', np.concatenate([G[0], G[1:-1, -1], G[-1][::-1], G[1:-1, 0][::-1]]), 0.0036, 5, None)
    for s in (-1, 1):
        for y in (1.115, 1.010):
            way = [b.at(y, s * q, 0.0250 - 0.004 * abs(q - 1.57)) for q in np.linspace(1.18, 1.96, 6)]
            bande(bag, 'cuir_courroie', way, [L.unit(p * [1, 0, 1]) for p in way], 0.0115, 0.0040)
    e.add('torse', bag, 'lames', 45)
    bag = L.Kitbag()                                                            # les piquants du dos
    for r, l_ in ((3.2, 0.036), (4.7, 0.046), (6.1, 0.050), (7.5, 0.046), (8.9, 0.038), (10.2, 0.030)):
        p = sur_nappe(D0, r, 7.0, 0.004)
        dent(bag, 'corne_noire', p, Z + Y * 0.10, l_, 0.0100, -0.020, Y, 7)
        K.closed_tube(bag, 'metal_argent', [p + Z * 0.0035 + (X * math.cos(q) + Y * math.sin(q)) * 0.0112 for q in np.arange(9) / 9 * math.tau], 0.0026, 5, Z)
    e.add('torse', bag, 'piquants', 60)
    # le manteau
    P_, N_ = pelerine(m, (0.074, 0.100, 0.130, 0.160, 0.190), (0.030, 0.042, 0.043, 0.038, 0.026), 44, forme=lambda a: 1 - 0.40 * math.cos(a) ** 2)
    toison(e, 'torse', 'manteau', P_, N_, (0.0, 0.75, 1.5, 2.25, 3.0, 3.5), 0.068, 0.0165, out=0.34, tons=GIVRE, ton='givre', stray=0.9, seed=4)
    fourrure(e, 'torse', 'cou', P_[0] + [0, 0.004, 0], 0.0200, tons=GIVRE, ton='givre', way=N_[0] * [1, 0, 1] - Y * 0.5, closed=True, rows=(-0.5, 0.5, 1.5), back=1, teeth=0.0165, seed=5)
    k = 0.92
    c = np.asarray(m.env.front(0.0, 1.372), float) - Z * 0.050
    nn = L.unit(np.array([0, 0.30, -1.0]))
    up = L.unit(Y - nn * (Y @ nn))
    bag = L.Kitbag()
    for s in (-1, 1):                                                          # deux têtes de dragon tiennent l'anneau du manteau
        o = c + X * s * 0.064 + up * 0.006 - nn * 0.014 * 1.0
        fwd = L.unit(np.array([-s * 1.0, -0.16, 0.0]))
        fwd = L.unit(fwd - nn * (fwd @ nn))
        u2 = np.cross(nn, fwd) * (1 if np.cross(nn, fwd)[1] > 0 else -1)
        box = [np.minimum(o + fwd * 0.062 - u2 * 0.036 - nn * 0.028, np.minimum(o - fwd * 0.044 + u2 * 0.036 + nn * 0.028, np.minimum(o + fwd * 0.062 + u2 * 0.036 - nn * 0.028, o - fwd * 0.044 - u2 * 0.036 + nn * 0.028))) - 0.004,
               np.maximum(o + fwd * 0.062 + u2 * 0.036 + nn * 0.028, np.maximum(o - fwd * 0.044 - u2 * 0.036 - nn * 0.028, np.maximum(o + fwd * 0.062 - u2 * 0.036 + nn * 0.028, o - fwd * 0.044 + u2 * 0.036 - nn * 0.028))) + 0.004]
        v = volume(tuple(box[0]), tuple(box[1]), 0.0013)
        at = drake(v, o, fwd, nn, u2, k, garde=0.020)
        e.put('torse', v.object('dragon_%s' % ('g' if s < 0 else 'd'), 'metal_dragon', 760))
        K.dome(bag, 'metal_oeil', at(0.0122, 0.0140, 0.0076), nn, 0.0034 * k, 0.7, 8, 2)
        K.closed_tube(bag, 'metal_argent', [np.array(at(-0.016, 0, -0.002)) + (nn * math.cos(q) * 0.92 + u2 * math.sin(q)) * 0.0178 * k for q in np.arange(12) / 12 * math.tau], 0.0030, 5, fwd)
    K.closed_tube(bag, 'metal_argent', [c - up * 0.008 + (X * math.cos(q) + up * math.sin(q)) * 0.0215 for q in np.arange(18) / 18 * math.tau], 0.0036, 6, nn)
    t = np.linspace(0, 1, 9)[:, None]
    chaine(bag, 'metal_argent', (c - X * 0.074 - up * 0.006) * (1 - t) + (c + X * 0.074 - up * 0.006) * t - up * (4 * t * (1 - t)) * 0.052 + nn * 0.008, 0.0150, 0.0019, 4, 8)
    e.add('torse', bag, 'fermail', 45)

    # la taille : mailles à pointes, ceinturon, un œil de dragon à la boucle ; les tassettes d'écailles
    bag = L.Kitbag()
    for a0, a1 in ((0.06, math.pi - 0.05), (math.pi + 0.05, math.tau - 0.06)):
        dague = lambda a, a0=a0, a1=a1: 0.690 - 0.026 * (1 - abs(((a - a0) / (a1 - a0) * 6) % 1 * 2 - 1))
        bandeau(bag, 'metal_maille_jupe', b.at, 0.945, dague, 24, (0.008, 0.013, 0.022, 0.034), levre=0.004, tour=(a0, a1))
    e.add('taille', bag, 'jupe', 60)
    ceinture(e, b, 0.932, 0.032, 'cuir_ceinture', off=0.018)
    bag = L.Kitbag()
    for a in np.linspace(0.52, math.tau - 0.52, 12):
        G = np.array([[b.at(0.932 + dy, a + da, 0.0258 + 0.0014 * (da == 0)) for da in (-0.080, 0.0, 0.080)] for dy in (0.022, 0.0, -0.022)])
        coque(bag, 'metal_plaque', G, thick=0.0034, rim='metal_argent', r=0.0018)
    boucle_ = b.at(0.932, 0.0, 0.0275)
    disque(bag, 'metal_boucle', boucle_, -Z, Y, 0.050, 0.008, 0.005, 24, 'metal_argent', 0.0042)
    K.dome(bag, 'oeil_dragon', boucle_ - Z * 0.0068, -Z, 0.0205, 0.55, 16, 4)
    K.closed_tube(bag, 'metal_argent', [boucle_ - Z * 0.0090 + (X * math.cos(q) + Y * math.sin(q)) * 0.0212 for q in np.arange(16) / 16 * math.tau], 0.0026, 5, Z)
    e.add('taille', bag, 'plaques', 45)
    bag = L.Kitbag()
    hanche = np.array(A.HIP, float)
    sur_hanche = lambda q, p, o: b.at(0.880 - q, p, o) - hanche
    for j, (q, k_) in enumerate(((0.0, 4), (0.050, 3), (0.100, 4), (0.150, 3))):
        dp = 0.150
        for i in range(k_):
            ecaille_dure(bag, 'metal_ecaille', sur_hanche, q, 0.74 + (i - (k_ - 1) / 2) * 2 * dp, 0.086, dp * 1.06, 0.0215 + 0.0035 * j, 0.0315 + 0.0035 * j, 0.0045, (0, -0.10, 0.05))
    e.add('cuisse', bag, 'ecailles', 45)

    # l'épaule : mailles, quatre rangs d'écailles dures, trois piquants de corne
    ep = Epaule(m, 0.012)
    G, _ = ep.nappe(-0.32, 1.90, 6, 1.36, 13)
    bag = L.Kitbag()
    coque(bag, 'metal_maille_bras', G, thick=0.0035, dedans=ep.C)
    e.add('epaule', bag, 'mailles', 60)
    bag = L.Kitbag()
    for j, (q, k_) in enumerate(((-0.30, 6), (0.12, 7), (0.54, 6), (0.96, 7), (1.38, 6))):
        dp = 1.26 / 6.4
        for i in range(k_):
            p = (i - (k_ - 1) / 2) * 2 * dp
            ecaille_dure(bag, 'metal_ecaille', ep.at, q, p, 0.74, dp * 1.08, 0.0030 + 0.0010 * j, 0.0120 + 0.0014 * j, 0.0045, ep.C)
    e.add('epaule', bag, 'ecailles', 45)
    bag = L.Kitbag()
    for q, l_ in ((0.02, 0.058), (0.50, 0.050), (0.98, 0.038)):
        p = ep.at(q, 0.0, 0.010)
        w_ = L.unit(ep.at(q, 0.0, 0.04) - p + Y * 0.010)
        dent(bag, 'corne_noire', p, w_, l_, 0.0118, 0.012, Y, 7)
        K.closed_tube(bag, 'metal_argent', [p + w_ * 0.004 + (Z * math.cos(x) + np.cross(w_, Z) * math.sin(x)) * 0.0128 for x in np.arange(9) / 9 * math.tau], 0.0028, 5, w_)
    e.add('epaule', bag, 'piquants', 60)
    canon_ferme(e, m, 'metal_canon', 'metal_argent')
    bag = L.Kitbag()
    cubitiere(bag, 'metal_canon', m, 'metal_argent', haut=0.056, demi=1.20)
    dent(bag, 'corne_noire', m.bras(-0.262, 2.35, 0.028), L.unit(np.array([math.sin(2.35), 0.10, -math.cos(2.35)])), 0.040, 0.0100, 0.010, Y, 7)
    e.add('canon', bag, 'coude', 45)
    jambiere(e, m, 'metal_canon', 'metal_argent', 'cuir_courroie', 0.0)

    # le casque : un timbre à écailles, le nez du dragon au front, ses yeux d'ambre, ses cornes, ses crocs autour du visage
    hd = m.hd
    tim = Timbre(hd, (92.0, 108.0, 112.0), (140.0, -16.0), 0.50, 36.0, -18.0, 2.1)
    tour = lambda a: abs((a + math.pi) % math.tau - math.pi)
    bord = lambda a: float(pchip([0, 0.62, 1.02, 1.55, 2.2, math.pi], [54.0, 50.0, 22.0, -18.0, -34.0, -40.0], np.array([tour(a)]))[0])
    bag = L.Kitbag()
    G = tim.coque(bag, 'metal_timbre', bord, 34, 9, thick=4.0)
    e.add('casque', bag, 'timbre', 60)
    bag = L.Kitbag()
    st = ((78, 66, 112, 56), (98, 60, 104, 51), (118, 50, 92, 49), (138, 40, 82, 50), (156, 33, 77, 53), (170, 28, 76, 57), (178, 18, 72, 60))
    M_ = museau(bag, 'metal_museau', hd, st, 11, 0.0044)
    e.add('casque', bag, 'museau', 60)
    bag = L.Kitbag()
    for i in (0, -1):
        L.tube(bag, 'metal_argent', M_[:, i], 0.0032, 5)
    L.tube(bag, 'metal_argent', M_[-1], 0.0032, 5)
    for s in (-1, 1):
        w = lambda f: float(np.interp(f, [q[0] for q in st], [q[1] for q in st]))
        low = lambda f: float(np.interp(f, [q[0] for q in st], [q[3] for q in st]))
        L.tube(bag, 'metal_museau', [hd.at(s * x, y, f) for x, y, f in ((16, 90, 146), (28, 98, 128), (44, 107, 106), (62, 111, 78), (76, 116, 44))], [0.0050, 0.0088, 0.0100, 0.0082, 0.0028], 8)     # l'arcade
        L.tube(bag, 'metal_argent', [hd.at(s * x, y, f) for x, y, f in ((20, 95, 142), (32, 104, 126), (47, 114, 104), (64, 118, 78))], [0.0012, 0.0026, 0.0028, 0.0014], 5)
        K.dome(bag, 'metal_naseau', hd.at(s * 14, 79, 168), L.unit(np.array([s * 0.5, 0.75, -0.6])), 0.0090, 0.65, 9, 2)
    e.add('casque', bag, 'arcades', 60)
    yeux = []
    bag = L.Kitbag()
    for s in (-1, 1):
        n_ = L.unit(np.array([s * 0.80, 0.10, -0.62]))
        p = hd.at(s * 49.5, 84, 112)
        K.dome(bag, 'oeil_%s' % ('g' if s < 0 else 'd'), p, n_, 0.0135, 0.62, 14, 4)
        K.closed_tube(bag, 'metal_argent', [p + n_ * 0.0016 + (np.cross(Y, n_) * math.cos(q) + L.unit(Y - n_ * (Y @ n_)) * math.sin(q) * 0.92) * 0.0140 for q in np.arange(14) / 14 * math.tau], 0.0022, 5, n_)
        yeux.append((p, n_))
        for f, l_, r in ((172, 0.027, 0.0056), (158, 0.015, 0.0040), (146, 0.018, 0.0044), (133, 0.015, 0.0040), (120, 0.019, 0.0044), (106, 0.014, 0.0040)):
            dent(bag, 'os_dent', hd.at(s * (w(f) - 2.5), low(f) + 2, f - 2), -Y + X * s * 0.10 - Z * 0.05, l_, r, 0.004, Z, 6)
    e.add('casque', bag, 'yeux', 60)
    bag = L.Kitbag()
    for s in (-1, 1):                                                          # deux grandes cornes rejetées en arrière, deux petites dessous
        for (x, y, f), way, l_, r, bend in (((58, 116, 22), (s * 0.42, 0.62, 0.72), 0.170, 0.0150, 0.052), ((84, 66, -6), (s * 0.80, 0.20, 0.66), 0.082, 0.0100, 0.022)):
            p = hd.at(s * x, y, f)
            corne_annelee(bag, 'corne_noire', p, way, l_, r, bend, (0, 0.35, 1.0))
            w_ = L.unit(np.array(way, float))
            u_ = L.unit(np.cross(w_, Y))
            K.closed_tube(bag, 'metal_argent', [p + w_ * 0.006 + (u_ * math.cos(q) + np.cross(w_, u_) * math.sin(q)) * r * 1.05 for q in np.arange(12) / 12 * math.tau], 0.0032, 5, w_)
    e.add('casque', bag, 'cornes', 60)
    bag = L.Kitbag()                                                            # les joues, en mâchoire, et la nuque à lames
    for s in (-1, 1):
        G = np.array([[tim.at(y - 14 * (1 - u) * v, s * (a0 + (a1 - a0) * u), 2.0 + 3.0 * v) for u in np.linspace(0, 1, 6)] for v, y, a0, a1 in ((0.0, 26, 1.00, 1.66), (0.35, -12, 0.86, 1.62), (0.70, -42, 0.70, 1.52), (1.0, -62, 0.60, 1.34))])
        coque(bag, 'metal_museau', G, thick=0.0040, rim='metal_argent', r=0.0028, dedans=hd.at(0, -20, 0))
        for v, l_ in ((0.25, 0.013), (0.52, 0.015), (0.80, 0.020)):
            i = v * 3
            dent(bag, 'os_dent', sur_nappe(G, i, 0.05, 0.001), L.unit(np.array([-s * 0.55, 0.55, -0.62])), l_, 0.0042, 0.003, Y, 6)
    for j, (y0, y1, o) in enumerate(((-26, -56, 3.0), (-48, -78, 6.0), (-70, -100, 9.0))):
        a = np.linspace(1.62 + 0.05 * j, math.tau - 1.62 - 0.05 * j, 17)
        G = np.array([[tim.at(y0 + (y1 - y0) * t - (6.0 * (1 - abs((i % 4) - 2) / 2) if t == 1 else 0), x, o + 6.0 * t) for i, x in enumerate(a)] for t in (0.0, 0.5, 1.0)])
        coque(bag, 'metal_nuque', G, thick=0.0034, dedans=hd.at(0, -60, 0))
        L.tube(bag, 'metal_argent', G[-1], 0.0026, 5)
    e.add('casque', bag, 'joues', 45)
    bag = L.Kitbag()
    P2, N2, T2 = tim.crete(110.0, 8.0, 10, 1.0)
    longs = 0.014 + 0.046 * np.sin(np.linspace(0.12, 1.0, 10) ** 0.75 * math.pi) ** 0.9
    nageoire(bag, 'corne_noire', 'cuir_voile', P2, L.unit(N2 + T2 * 0.75), longs, 0.0040, creux=0.30)
    e.add('casque', bag, 'crete', 60)

    # les dessins
    frise = De.Dessin(0.72, 0.034, -0.02, -0.017, 0.00022)
    frise.knot([p_ + [0.34, 0] for p_ in De.plait(0.68, 0.0125, 24, 2, 2)], 0.0027, 0.0009)
    rond_ = math.tau * 0.0375
    tresse = De.Dessin(rond_ + 0.04, 0.03, -0.02, -0.015, 0.0002)
    tresse.knot([p_ + [rond_ / 2, 0] for p_ in De.plait(rond_, 0.0110, 14, 2, 2)], 0.0024, 0.0008)
    sur_boucle = plan(boucle_, -Z)

    def corroye_(seed, half=0.030, frise_=None, d=None):
        def peint_(t):
            s_, v = t.S, t.V
            c_, h = corroye(t, ((v / (2 * half)) % 1 - 0.5) * 2 * half, s_, half, 0.97, 2, 0.040, *SOMBRE, seed, FIL, 3.0)
            c_ = c_ * (0.80 + 0.45 * L.step(-0.10, 0.70, t.N[:, 1] + 0.1 * bruit(t, 8, 2, seed + 5)))[:, None]
            if frise_ is not None:
                m_, u, w_ = frise_(t)
                fond = L.step(w_ + 0.0012, w_ + 0.0002, np.abs(u))
                c_ = L.mix(c_, (24, 23, 24), fond * 0.85)
                c_, h = incruster(t, c_, h * (1 - fond), m_, ARGENT_MAT, seed, worn=0.12)
            return c_, h
        return peint_
    bande_ = lambda y0, axe=(0, 2), r=0.05, w_=0.0082: (lambda t: (frise.read((np.arctan2(t.P[:, axe[0]], -t.P[:, axe[1]]) * r) % 0.68, t.P[:, 1] - y0) * (np.abs(t.P[:, 1] - y0) < w_), t.P[:, 1] - y0, w_))

    def boucle_oeil(t):
        c_, h = fer(t, (34, 33, 33), (76, 74, 72), 21, 0.04, 0.4)
        x, y = sur_boucle(t.P)
        r, q = np.hypot(x, y), np.arctan2(y, x)
        return incruster(t, c_, h, tresse.read((q / math.tau % 1) * rond_, r - 0.0375), ARGENT_MAT, 21, worn=0.10)

    def dragon_argent(t):
        c_, h = poli(t, (84, 80, 74), (172, 166, 153), 22, (26, 25, 26), 0.5)
        return c_ * (1 - 0.65 * np.clip(L.step(-60, -420, t.C1) + 0.6 * L.step(0.75, 0.35, t.O), 0, 1))[:, None], h

    def ecaille(t):
        c_, h = plate(t, 23, (30, 29, 28), (92, 89, 84), 'z')
        c_ = L.mix(c_, (30, 30, 32), 0.45 * L.step(0.030, 0.0, t.S))
        b_ = bruit(t, 40, 2, 24)
        return L.mix(c_, np.array((66, 70, 76), F), L.step(0.2, 0.9, b_) * 0.35), h

    def timbre(t):
        x, y, f = hd.local(t.P)
        tour_ = np.arctan2(x, f + 6) * 0.105 * 1.17
        c_, h = plate(t, 25, (30, 29, 28), (96, 93, 88))
        return en_ecailles(Q.with_coords(t, (150.0 - y) / 1000 * 1.17, tour_ * np.sqrt(np.clip((146.0 - y) / 105.0, 0.05, 1.0))), (c_, h), 0.034, 0.0245, ombre=0.24)

    def noire(t):
        c_, h = corne(t, (16, 14, 14), (42, 36, 32), (78, 64, 52), 26, axis=1)
        an = 0.5 + 0.5 * np.sin(t.S * 620)
        return c_ * (0.78 + 0.34 * an)[:, None], h + 0.0004 * an

    def voile(t):
        c_, h = cuir(t, (26, 27, 31), (62, 65, 72), 27)
        return c_ * (0.80 + 0.30 * L.step(0.15, 0.45, np.abs(((t.V / 0.0060) % 1) - 0.5)))[:, None], h
    maille_ = lambda s, r: (lambda t: Mt.mail(Q.with_coords(t, -t.P[:, 1], np.arctan2(t.P[:, 0], -t.P[:, 2]) * r), *MAILLE, 0.0105, s, 0.06, 1.35))
    argent = lambda s: (lambda t: poli(t, (58, 55, 51), (120, 115, 106), s, (22, 21, 22), 0.60))
    e.recipes.update({
        'metal_lame': corroye_(11, 0.034), 'metal_plaque': corroye_(12, 0.014), 'metal_canon': corroye_(13, 0.024, bande_(-0.383)), 'metal_museau': corroye_(14, 0.022), 'metal_nuque': corroye_(15, 0.026), 'metal_timbre': timbre, 'metal_ecaille': ecaille,
        'metal_argent': argent(16), 'metal_dragon': dragon_argent, 'metal_boucle': boucle_oeil, 'metal_oeil': lambda t: poli(t, (120, 62, 18), (232, 150, 52), 17), 'metal_naseau': argent(18), 'metal_maille_jupe': maille_(19, 0.225), 'metal_maille_bras': maille_(20, 0.085),
        'oeil_dragon': oeil(boucle_ - Z * 0.0068, -Z, 0.0205, 31), 'oeil_g': oeil(*yeux[0], 0.0135, 32), 'oeil_d': oeil(*yeux[1], 0.0135, 33), 'corne_noire': noire, 'cuir_voile': voile, 'os_dent': lambda t: os_(t, (112, 98, 76), (204, 190, 160), 34, axis=1),
        'cuir_courroie': lambda t: cuir(t, (30, 26, 24), (72, 62, 54), 35), 'cuir_ceinture': lambda t: Mt.leather(t, (30, 28, 28), (68, 64, 62), 0.0, stitch=0.0, seed=36), 'cuir_doublure': lambda t: cuir(t, (34, 30, 28), (74, 64, 56), 37)})
    e.fine.update({'cuir_doublure': 0.35, 'metal_boucle': 1.4, 'oeil_dragon': 1.6, 'oeil_g': 1.5, 'oeil_d': 1.5, 'metal_dragon': 1.3, 'metal_argent': 0.7, 'metal_maille_jupe': 0.85})


def canon_ferme(e, m, mat, rim, haut=-0.296, bas=-0.458, crete=0.0045, r=0.0034, plus=0.0):
    """Le canon d'avant-bras : un tube d'acier évasé au poignet, à arête."""
    bag = L.Kitbag()
    a = np.arange(18) / 18 * math.tau
    ys = haut + (bas - haut) * np.array([0, 0.05, 0.30, 0.64, 0.88, 1.0])
    ev = np.array([0.0110, 0.0075, 0.0085, 0.0075, 0.0090, 0.0145]) + plus
    G = np.array([[m.bras(y, q, k + crete * math.exp(-((q - 1.57) / 0.22) ** 2)) for q in a] for y, k in zip(ys, ev)])
    S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=2).mean(1))])
    c_ = G.mean(1, keepdims=True)
    bag.grid(mat, np.concatenate([G[:1] + (c_[:1] - G[:1]) * 0.12, G, G[-1:] + (c_[-1:] - G[-1:]) * 0.12]), np.concatenate([[-0.006], S, [S[-1] + 0.006]]), L.arc_length(np.vstack([G[2], G[2][:1]])), closed=True)
    for i in (0, -1):
        K.closed_tube(bag, rim, G[i], r, 5, Y)
    e.add('canon', bag, 'canon', 45)


def jambiere(e, m, mat, rim, strap, wing=0.030, lift=0.0035, keel=0.007):
    """La grève et la genouillère, dans le repère du genou droit."""
    bag = L.Kitbag()
    W.greave(bag, mat, m.tibia, -0.092, -0.322, 1.72, 7, 11, lift, rim, keel, strap)
    W.poleyn(bag, mat, lambda y, q, o=0.0: m.tibia(y, q, o - 0.003), rim, strap, 0.0, 0.066, 1.25, 0.018, wing)
    e.add('jambiere', bag, 'greve', 45)


def corne_annelee(bag, mat, at, way, long, r, bend, vers, sides=9, rows=11):
    """Une corne de bête, courbée, à anneaux."""
    w, v = L.unit(np.asarray(way, float)), L.unit(np.asarray(vers, float))
    u = np.linspace(0, 1, rows)
    line = np.asarray(at, float) + w * (u * long * (1 - 0.12 * u ** 2))[:, None] + v * (bend * u ** 2)[:, None]
    size = r * (1 - u) ** 0.72 * (1 + 0.07 * (np.arange(rows) % 2)) + 0.0006
    J.section(bag, mat, line, size, size * 0.88, L.unit(np.cross(w, v)), sides)


def maitre(e, m):
    """L'acier cannelé et l'or, un col crénelé comme un rempart ; casque fermé à couronne de tours, grand panache."""
    b = Buste(m)
    g = Gilet(m, b, 0.013, bas=0.945, aisselle=1.205, aise=0.009, large=(0.172, 0.156, 0.152, 0.156))
    F0, D0 = cuirasse(g, 0, bombe=0.030, arete=0.009), cuirasse(g, 1, bombe=0.014, arete=0.0, creux=0.006)
    n = F0.shape[0] - 1
    bag = L.Kitbag()
    coque(bag, 'metal_plastron', F0, thick=0.0044, rim='metal_or', r=0.0056, dedans=(0, 1.15, 0.0))
    coque(bag, 'metal_dossiere', D0, thick=0.0044, rim='metal_or', r=0.0050, dedans=(0, 1.15, 0.0))
    e.add('torse', bag, 'plates', 50)
    bag = L.Kitbag()
    rs = np.linspace(n - 0.4, 2.6, 9)
    for G, cs in ((F0, (1.6, 3.4, 5.2, 8.8, 10.6, 12.4)), (D0, (2.4, 4.8, 9.2, 11.6))):          # les nervures d'or, en éventail depuis la taille
        for c in cs:
            line = [sur_nappe(G, r, 7 + (c - 7) * (0.42 + 0.58 * ((n - 0.4 - r) / (n - 3.0)) ** 0.8), 0.0012) for r in rs]
            L.tube(bag, 'metal_or', line, [0.0022] + [0.0028] * 6 + [0.0024, 0.0008], 5)
    for s in (-1, 1):
        for y in (1.115, 1.010):
            way = [b.at(y, s * q, 0.0250 - 0.004 * abs(q - 1.57)) for q in np.linspace(1.18, 1.96, 6)]
            bande(bag, 'cuir_courroie', way, [L.unit(p * [1, 0, 1]) for p in way], 0.0115, 0.0040)
            K.buckle(bag, 'metal_or', b.at(y, s * 1.30, 0.0285), L.unit(b.at(y, s * 1.30) * [1, 0, 1]), np.cross(Y, b.at(y, s * 1.30)), 0.024, 0.030, 0.0025)
    e.add('torse', bag, 'nervures', 45)
    rondelles = []
    bag = L.Kitbag()
    for s in (-1, 1):                                                          # deux rondelles à la tour, au creux des bras
        p = sur_nappe(F0, 4.4, 7 + s * 6.3, 0.020)
        nn = L.unit(np.array([s * 0.42, 0.16, -1.0]))
        disque(bag, 'metal_rondelle_%s' % ('g' if s < 0 else 'd'), p, nn, Y, 0.0440, 0.007, 0.004, 22, 'metal_or', 0.0042)
        rondelles.append((p, nn))
    e.add('torse', bag, 'rondelles', 45)
    bag = L.Kitbag()                                                            # le gorgerin, son col en rempart
    P_, N_ = pelerine(m, (0.082, 0.100, 0.122, 0.144), (0.027, 0.034, 0.039, 0.041), 36)
    S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P_, axis=0), axis=2).mean(1))])
    bag.grid('metal_gorgerin', np.concatenate([P_, [P_[-1] - N_[-1] * 0.006]]), np.append(S, S[-1] + 0.006), L.arc_length(np.vstack([P_[2], P_[2][:1]])), closed=True)
    bag.droit = {'metal_gorgerin'}
    K.closed_tube(bag, 'metal_or', P_[-1], 0.0048, 5, None)
    haut_ = collerette(bag, 'metal_col', P_[0] - Y * 0.004, 0.056, 0.011, 0.006, pied=0.006)
    K.closed_tube(bag, 'metal_or', haut_, 0.0040, 5, Y)
    K.closed_tube(bag, 'metal_or', (P_[0] * 0.55 + P_[1] * 0.45) + Y * 0.0035, 0.0032, 5, Y)
    e.add('torse', bag, 'gorgerin', 45)

    # la taille : brocart rouge à franges d'or, trois lames, une ceinture de plaques
    bag = L.Kitbag()
    for a0, a1 in ((0.05, math.pi - 0.04), (math.pi + 0.04, math.tau - 0.05)):
        bandeau(bag, 'laine_brocart', b.at, 0.900, 0.660, 20, (0.006, 0.017, 0.029, 0.041), levre=0.007, tour=(a0, a1))
    e.add('taille', bag, 'jupe', 60)
    bag = L.Kitbag()
    for top, low, o in ((0.962, 0.916, 0.0095), (0.924, 0.870, 0.0140), (0.878, 0.822, 0.0190)):
        bandeau(bag, 'metal_lame', b.at, top, low, 36, (o, o + 0.0035, o + 0.0060), levre=0.005)
        K.closed_tube(bag, 'metal_or', [b.at(low + 0.002, a, o + 0.0068) for a in np.arange(36) / 36 * math.tau], 0.0036, 5, Y)
    for i, a in enumerate(np.linspace(0, math.tau, 14, endpoint=False)):
        G = np.array([[b.at(0.888 + dy, a + da, 0.0262 + 0.0016 * (da == 0)) for da in (-0.092, 0.0, 0.092)] for dy in (0.021, 0.0, -0.021)])
        coque(bag, 'metal_or', G, thick=0.0040)
        p = b.at(0.888, a, 0.0275)
        K.dome(bag, 'email_rouge' if i % 2 == 0 else 'metal_acier', p, L.unit(p * [1, 0, 1]), 0.0118, 0.5, 10, 2)
    e.add('taille', bag, 'lames', 45)
    bag = L.Kitbag()
    for j, (y0, y1, o) in enumerate(((0.846, 0.786, 0.0320), (0.800, 0.728, 0.0365), (0.742, 0.650, 0.0410))):
        G = tassette(b, y0, y1, 0.12 + 0.03 * j, 1.32 - 0.05 * j, o, 0.0070, 5, 9, 0.0075, 0.034 if j == 2 else 0.006)
        coque(bag, 'metal_tassette', G, thick=0.0036, rim='metal_or', r=0.0036, dedans=(0.0, -0.10, 0.05))
        for i in (1, -2):
            K.dome(bag, 'metal_or', G[1, i], L.unit((G[1, i] + np.array(A.HIP)) * [1, 0, 1]), 0.0056, 0.6, 7, 1)
    W.greave(bag, 'metal_canon', m.cuisse, -0.175, -0.345, 1.42, 6, 9, 0.003, 'metal_or', 0.006, 'cuir_courroie')
    e.add('cuisse', bag, 'tassette', 45)

    # l'épaulière et sa garde levée, le bras, la jambe
    ep = Epaule(m, 0.013)
    bag = L.Kitbag()
    ep.lames(bag, 'metal_epaule', (-0.42, 0.34, 0.82, 1.24, 1.66, 2.08), 1.42, 11, 'metal_or', evase=0.010, epais=0.0036, r=0.0036, arete=0.006)
    G = np.array([[ep.at(-0.16 + 0.06 * h, p, 0.008) + Y * 0.050 * h * math.cos(p / 1.02) ** 0.45 - X * 0.004 * h + X * 0.010 * h * h for p in np.linspace(-1.0, 1.0, 11)] for h in (0.0, 0.35, 0.7, 1.0)])
    coque(bag, 'metal_garde_haute', G, thick=0.0036, rim='metal_or', r=0.0036, dedans=ep.C - X * 0.12)
    e.add('epaule', bag, 'lames', 45)
    canon_ferme(e, m, 'metal_canon', 'metal_or', r=0.0042, plus=0.001)
    bag = L.Kitbag()
    cubitiere(bag, 'metal_canon', m, 'metal_or', haut=0.060, demi=1.25, bombe=0.028)
    coude = m.bras(-0.262, 1.62, 0.020)
    disque(bag, 'metal_rosace', coude, X, Y, 0.0360, 0.008, 0.004, 18, 'metal_or', 0.0036)
    e.add('canon', bag, 'coude', 45)
    jambiere(e, m, 'metal_canon', 'metal_or', 'cuir_courroie', 0.034)

    # le casque : bassinet fermé, visière à arête d'or, couronne de tours, panache
    hd = m.hd
    tim = Timbre(hd, (94.0, 111.0, 113.0), (156.0, -20.0), 0.58, 34.0, -8.0, 2.1, 3.0)
    tour = lambda a: abs((a + math.pi) % math.tau - math.pi)
    bord = lambda a: float(pchip([0, 0.50, 0.92, 1.25, 1.8, math.pi], [44.0, 38.0, -30.0, -76.0, -82.0, -82.0], np.array([tour(a)]))[0])
    bag = L.Kitbag()
    G = tim.coque(bag, 'metal_casque', bord, 36, 10, thick=4.0)
    e.add('casque', bag, 'timbre', 60)
    bag = L.Kitbag()
    K.closed_tube(bag, 'metal_or', G[-1], 0.0040, 6, None)
    ys = np.array([58.0, 44.0, 26.0, 9.0, 3.6, -3.6, -14.0, -36.0, -64.0, -97.0])
    nez = np.interp(ys, [-97, -64, -36, -14, -4, 4, 26, 58], [20, 34, 41, 36, 26, 24, 12, 3])
    us = np.linspace(-1.30, 1.30, 17)
    vis = lambda y, q, u, o=0.0: tim.at(y - 10.0 * (abs(u) / 1.3) ** 2 * (1 if y > 20 else 0) + (22.0 * (abs(u) / 1.3) ** 2.2 if y < -40 else 0), u, 6.0 + q * math.exp(-(u / 0.44) ** 2) + 3.5 * math.exp(-(u / 0.09) ** 2) + o)
    V0 = np.array([[vis(y, q, u) for u in us] for y, q in zip(ys, nez)])
    coque(bag, 'metal_visiere', V0, thick=0.0038, rim='metal_or', r=0.0036, dedans=hd.at(0, -10, 0))
    L.tube(bag, 'metal_or', [vis(y, q, 0.0, 1.0) for y, q in zip(ys[1:], nez[1:])], [0.0030] + [0.0036] * 7 + [0.0020], 6)
    for s in (-1, 1):
        ring = [vis(y, 25.0, s * u, 0.6) for y, u in ((6.5, 0.12), (7.5, 0.36), (6.5, 0.62), (4.0, 0.82), (-4.0, 0.82), (-6.5, 0.62), (-7.0, 0.36), (-6.5, 0.12))]
        K.closed_tube(bag, 'metal_or', ring, 0.0021, 5, None)
        O.lathe(bag, 'metal_or', tim.at(30.0, s * 1.36, 6.0), tim.normale(30.0, s * 1.36).reshape(3), [(0.0190, -0.003), (0.0185, 0.004), (0.0130, 0.0070), (0.0060, 0.0100), (0.0004, 0.0105)], 14, Y)
    e.add('casque', bag, 'visiere', 50)
    bag = L.Kitbag()                                                            # la couronne : un bandeau, dix tours, des grenats entre elles
    base = lambda a: 58.0 + 5.0 * (1 - math.cos(a)) / 2
    a = np.arange(40) / 40 * math.tau
    rang = [tim.at(np.array([base(x) + y for x in a]), a, o) for y, o in ((16.0, 0.5), (16.0, 6.5), (0.0, 6.5), (0.0, 0.5))]
    bag.grid('metal_couronne', np.array(rang), np.array([0, 0.007, 0.026, 0.033]), np.linspace(0, 0.72, 41), closed=True)
    bag.droit = {'metal_couronne'}
    for y in (0.5, 15.5):
        K.closed_tube(bag, 'metal_or', tim.at(np.array([base(x) + y for x in a]), a, 6.5), 0.0026, 5, Y)
    for j in range(10):
        q = j / 10 * math.tau
        p, up_ = tim.at(base(q) + 16.0, q, 4.6), Y
        out = L.unit(np.array([math.sin(q), 0.0, -math.cos(q)]))
        side = np.cross(up_, out)
        tour_ = np.array([(-0.0130, -0.002), (0.0130, -0.002), (0.0110, 0.0210), (0.0150, 0.0230), (0.0150, 0.0340), (0.0085, 0.0340), (0.0085, 0.0285), (0.0035, 0.0285), (0.0035, 0.0340), (-0.0035, 0.0340), (-0.0035, 0.0285), (-0.0085, 0.0285), (-0.0085, 0.0340), (-0.0150, 0.0340), (-0.0150, 0.0230), (-0.0110, 0.0210)])
        tole(bag, 'metal_or', tour_, lambda x, y: 0.0028 + 0 * x, p, (side, L.unit(Y + out * 0.10), out), (), 0.05, 0)
        q2 = q + math.tau / 20
        K.dome(bag, 'email_rouge', tim.at(base(q2) + 8.0, q2, 6.0), np.array([math.sin(q2), 0.0, -math.cos(q2)]), 0.0058, 0.75, 9, 2)
    e.add('casque', bag, 'couronne', 45)
    foot = tim.at(153.0, 2.6, 0.0)
    bag = L.Kitbag()
    O.lathe(bag, 'metal_or', foot, L.unit(np.array([0, 0.92, 0.40])), [(0.0150, -0.010), (0.0140, 0.004), (0.0090, 0.012), (0.0105, 0.030), (0.0082, 0.032)], 10, X)
    e.add('casque', bag, 'douille', 45)
    bag = L.Kitbag()
    way = L.unit(np.array([0, 0.92, 0.40]))
    for side_, long, bend, fall in ((0.0, 0.250, 0.170, (0, -0.55, 1.0)), (0.32, 0.225, 0.150, (0.25, -0.55, 1.0)), (-0.32, 0.225, 0.150, (-0.25, -0.55, 1.0)), (0.0, 0.175, 0.150, (0, -0.8, 1.0))):
        panache(bag, 'plume_rouge', foot + way * 0.024, way + X * side_, X, long, 0.092, bend, 11, fall)
    e.add('casque', bag, 'plumes', 80, sheets=('plume_rouge',))

    # les dessins
    lire = [plan(*r) for r in rondelles]

    def canne(seed, meule='z', filets=None, ton=1.0):
        """Acier poli à cannelures : filets(t) donne une coordonnée où chaque unité est une cannelure."""
        def peint_(t):
            c_, h = plate(t, seed, meule=meule, ton=ton)
            if filets is not None:
                k, on = filets(t)
                q = np.abs((k % 1) - 0.5) * 2
                c_ = c_ * (1 - (0.34 * L.step(0.35, 0.05, q) - 0.16 * L.step(0.50, 0.85, q)) * on)[:, None]
                c_ = c_ * (1 - 0.30 * L.step(0.95, 1.0, q) * on)[:, None]
                h = h + 0.0010 * q * on
            return c_, h
        return peint_
    eventail = lambda t: (np.arctan2(t.P[:, 0], np.maximum(t.P[:, 1] - 0.70, 0.05)) * 17.0 + 0.5, L.step(1.36, 1.30, t.P[:, 1]) * L.step(0.965, 0.985, t.P[:, 1]))
    tournant = lambda per: (lambda t: (np.arctan2(t.P[:, 0], -t.P[:, 2]) * per, 1.0 + 0 * t.S))

    def rondelle(k):
        def peint_(t):
            x, y = lire[k](t.P)
            c_, h = poli(t, *OR_MAT, 71 + k, amount=0.40)
            fond, h2 = cuir(t, (56, 14, 13), (104, 30, 26), 73)
            r = np.hypot(x, y)
            dedans = L.step(0.0335, 0.0325, r) * (1 - W.tower(x, y + 0.001, 0.0185))
            c_ = L.mix(c_, fond, dedans * 0.95)
            return c_ * (1 - 0.5 * L.step(0.0012, 0.0004, np.abs(r - 0.0332)))[:, None], h * (1 - dedans) - 0.0006 * dedans
        return peint_

    def rosace(t):
        c_, h = plate(t, 75)
        p = t.P - coude.astype(F)
        q, r = np.arctan2(p[:, 1], p[:, 2]), np.hypot(p[:, 1], p[:, 2])
        k = np.abs(((q / math.tau * 12) % 1) - 0.5) * 2
        return c_ * (0.66 + 0.44 * k)[:, None], h

    def brocart(t):
        c_ = L.mix((60, 14, 14), (104, 30, 27), np.clip(0.5 + 0.5 * bruit(t, 12, 3, 76), 0, 1)) * (0.92 + 0.10 * np.sin(t.V * 5200))[:, None]
        a_ = np.arctan2(t.P[:, 0], -t.P[:, 2]) * 0.235
        y = t.P[:, 1]
        gx, gy = 0.078, 0.078
        row = np.floor((0.905 - y) / gy)
        u, v = ((a_ / gx + 0.5 * (row % 2)) % 1 - 0.5) * gx, ((0.905 - y) / gy % 1 - 0.5) * gy
        motif = np.maximum(W.tower(u, -v + 0.001, 0.0190), L.step(0.0016, 0.0009, np.abs(np.abs(u) / gx + np.abs(v) / gy - 0.480) * gx * 0.7))
        bas_ = L.step(0.691, 0.689, y)
        orf, ho = poli(t, *OR_MAT, 77, amount=0.35)
        fil_ = 0.72 + 0.30 * np.sin((u + v) * 5200)
        c_ = L.mix(c_, orf * fil_[:, None], np.maximum(motif * (1 - bas_), L.step(0.0016, 0.0010, np.abs(y - 0.6930))) * 0.92)
        fr = 0.5 + 0.5 * np.sin(a_ * 1700 + 0.8 * bruit(t, 60, 2, 78))
        c_ = L.mix(c_, orf * (0.45 + 0.65 * fr)[:, None], bas_)
        return c_ * (1 - 0.35 * t.D)[:, None], 0.0005 * motif + 0.0006 * bas_ * fr

    def visiere(t):
        c_, h = plate(t, 79, meule='x')
        x, y, f = hd.local(t.P)
        q = np.arctan2(x, f + 5)
        fente = L.step(1.0, 0.7, np.abs(y) / 4.6) * (np.abs(q) < 0.80) * (np.abs(q) > 0.10)
        trous = np.zeros(len(x), F)
        for i in range(5):
            for j in range(4):
                cx, cy = 0.20 + 0.105 * j, -26 - 11.5 * i + 5.0 * (j % 2)
                trous = np.maximum(trous, L.step(1.0, 0.75, np.hypot((np.abs(q) - cx) * 118 / 1.9, (y - cy) / 3.6)))
        c_ = c_ * (1 - 0.25 * L.step(0.3, 0.05, np.abs(((q * 9.0) % 1) - 0.5) * 2) * (y < -16))[:, None]
        return L.mix(c_, (14, 14, 16), np.maximum(fente, trous)), h - 0.0006 * np.maximum(fente, trous)

    def couronne(t):
        c_, h = poli(t, *OR_MAT, 80, amount=0.40)
        return c_, h

    def plumet(t):
        d = np.abs((((t.S + t.V * 1.3) / 0.0034) % 1) - 0.5) * 2
        c_ = L.mix((44, 9, 10), (124, 32, 28), np.clip(t.V / 0.044 + 0.35 * bruit(t, 60, 2, 57), 0, 1)) * (0.72 + 0.32 * d)[:, None]
        return L.mix(c_, (150, 118, 88), L.step(0.0016, 0.0008, t.V)), 0 * d

    def email(t):
        a_ = bruit(t, 50, 3, 81)
        c_ = L.mix((70, 8, 12), (168, 30, 34), np.clip(0.42 + 0.55 * a_ + 0.35 * t.U, 0, 1))
        return c_, 0 * a_
    e.recipes.update({
        'metal_plastron': canne(61, 'z', eventail), 'metal_dossiere': canne(62, 'z', eventail), 'metal_gorgerin': canne(63, 'x', tournant(7.0)), 'metal_col': canne(64), 'metal_lame': canne(65, 'x'), 'metal_tassette': canne(66, 'z', lambda t: (np.arctan2(t.P[:, 0] + 0.115, -t.P[:, 2]) * 7.0, 1.0 + 0 * t.S)),
        'metal_epaule': canne(67, 'x', lambda t: (np.arctan2(t.P[:, 2], t.P[:, 0] + 0.03) * 5.0, 1.0 + 0 * t.S)), 'metal_garde_haute': canne(68), 'metal_canon': canne(69, 'z', tournant(3.8)), 'metal_casque': canne(70, 'z', lambda t: (np.arctan2(t.P[:, 0], -t.P[:, 2]) * 5.0, L.step(1.700, 1.745, t.P[:, 1]))), 'metal_acier': canne(82),
        'metal_visiere': visiere, 'metal_or': lambda t: poli(t, *OR_MAT, 83, amount=0.36), 'metal_couronne': couronne, 'metal_rondelle_g': rondelle(0), 'metal_rondelle_d': rondelle(1), 'metal_rosace': rosace, 'email_rouge': email, 'laine_brocart': brocart, 'plume_rouge': plumet,
        'cuir_courroie': lambda t: cuir(t, (52, 18, 16), (112, 42, 34), 84), 'cuir_doublure': lambda t: cuir(t, (40, 32, 26), (88, 72, 56), 85)})
    e.fine.update({'cuir_doublure': 0.35, 'metal_plastron': 1.1, 'metal_visiere': 1.3, 'metal_rondelle_g': 1.5, 'metal_rondelle_d': 1.5, 'laine_brocart': 1.2})


def leviathan(e, m):
    """Les côtes d'une baleine sur une cuirasse de bronze, ses vertèbres dans le dos, ses omoplates aux épaules ; un crâne pour casque."""
    b = Buste(m)
    g = Gilet(m, b, 0.013, bas=0.940, aisselle=1.205, aise=0.009, large=(0.172, 0.156, 0.152, 0.156))
    F0, D0 = cuirasse(g, 0, bombe=0.020, arete=0.004), cuirasse(g, 1, bombe=0.012, arete=0.0)
    n = F0.shape[0] - 1
    bag = L.Kitbag()
    for G in (F0, D0):
        coque(bag, 'metal_cuirasse', G, thick=0.0040, rim='metal_bord', r=0.0044, dedans=(0, 1.15, 0.0))
    e.add('torse', bag, 'plates', 50)
    bag = L.Kitbag()
    for s in (-1, 1):
        for j, y in enumerate((1.158, 1.098, 1.038, 0.984)):                       # les côtes : du dos au sternum, elles plongent vers le flanc
            a = np.linspace(0.10, 2.98, 14)
            line = [b.at(y + 0.020 - 0.054 * math.sin(x) ** 1.4 + 0.012 * math.cos(x), s * x, 0.0210 + 0.005 * math.sin(x)) for x in a]
            r = np.interp(a, [0.10, 0.4, 1.6, 2.6, 2.98], [0.0100, 0.0122, 0.0140, 0.0136, 0.0105])
            J.section(bag, 'os_cote', line, r, r * 0.66, Y, 7)
        for r0, c1 in ((2.9, 6.4), (4.6, 6.7)):
            for G, k in ((F0, 0.9), (D0, 0.8)):
                q = np.linspace(k, c1, 7)
                line = [sur_nappe(G, r0 + 1.0 * (x - k) / (c1 - k) - 0.10 * x, 7 + s * x, 0.006) for x in q]
                r = np.interp(q, [k, 2.5, c1], [0.0100, 0.0125, 0.0085])
                J.section(bag, 'os_cote', line, r, r * 0.66, Y, 7)
    e.add('torse', bag, 'cotes', 60)
    bag = L.Kitbag()
    large_ = lambda r: 0.98 * math.sin(math.pi * np.clip((r - 0.2) / 9.6, 0.04, 0.96)) ** 0.45 * (1.0 - 0.05 * r)
    G = np.array([[sur_nappe(F0, r, 7 + u * large_(r) * 1.35, 0.0100 + 0.004 * (1 - u * u)) for u in np.linspace(-1, 1, 5)] for r in np.linspace(0.7, 10.2, 10)])
    coque(bag, 'os_sternum', G, thick=0.0070, dedans=(0, 1.15, 0.0))
    for j, r in enumerate(np.linspace(1.0, 10.9, 9)):                              # les vertèbres
        p = sur_nappe(D0, r, 7.0, 0.006)
        O.lathe(bag, 'os_vertebre', p + Y * 0.013, -Y, [(0.0120, 0.0), (0.0185, 0.003), (0.0150, 0.013), (0.0185, 0.023), (0.0120, 0.026)], 9, Z)
        dent(bag, 'os_vertebre', p + Z * 0.010, Z + Y * -0.25, 0.034 + 0.010 * math.sin(j / 8 * math.pi), 0.0088, -0.010, Y, 6)
        for s in (-1, 1):
            dent(bag, 'os_vertebre', p + X * s * 0.012 + Z * 0.002, X * s + Z * 0.30, 0.030, 0.0068, -0.006, Y, 5)
    e.add('torse', bag, 'echine', 50)
    # le col : une corde, des plaques d'os, une boule de verre à la gorge
    P_, N_ = pelerine(m, tuple(np.linspace(0.080, 0.150, 5)), (0.026, 0.034, 0.038, 0.038, 0.034), 40)
    bag = L.Kitbag()
    for j in range(12):
        c = (j + 0.5) / 12 * 40
        G = np.array([[sur_nappe(np.concatenate([P_, P_[:, :1]], 1), i, (c + u * (1.42 - 0.10 * i)) % 40, 0.002 + 0.003 * (u == 0) + 0.002 * i) for u in (-1, 0, 1)] for i in (0.0, 1.2, 2.5, 3.9 if j % 2 else 3.5)])
        coque(bag, 'os_col', G, thick=0.0058, dedans=(0, 1.40, 0.02))
    K.closed_tube(bag, 'corde', P_[0] + Y * 0.010, 0.0110, 7, Y, ref=K.CORD)
    K.closed_tube(bag, 'corde', P_[2] + N_[2] * 0.0085, 0.0052, 5, Y, ref=K.CORD)
    e.add('torse', bag, 'col', 50)

    # la taille : trois rangs d'écailles de bronze, une double corde à queue de baleine, un filet et ses flotteurs
    w = 0.040
    bag = L.Kitbag()
    for top, low, out in ((0.925, 0.842, 0.011), (0.856, 0.770, 0.019), (0.784, 0.690, 0.030)):
        for a0, a1 in ((0.08, 1.46), (1.62, 3.05), (3.23, 4.66), (4.82, math.tau - 0.08)):
            bandeau(bag, 'metal_ecaille', b.at, top, low, 9, (out, out + 0.008, out + 0.013), S=0.088, V=7 * w, tour=(a0, a1))
    e.add('taille', bag, 'pans', 40)
    bag = L.Kitbag()
    q = np.arange(30) / 30 * math.tau
    for y, o in ((0.960, 0.0195), (0.936, 0.0205)):
        K.closed_tube(bag, 'corde', [b.at(y, x, o) for x in q], 0.0130, 6, Y, ref=K.CORD)
    queue = De.curve([(0.0, -0.030), (0.010, -0.018), (0.013, 0.000), (0.030, 0.006), (0.052, 0.020), (0.064, 0.036), (0.044, 0.033), (0.022, 0.029), (0.0, 0.020), (-0.022, 0.029), (-0.044, 0.033), (-0.064, 0.036), (-0.052, 0.020), (-0.030, 0.006), (-0.013, 0.000), (-0.010, -0.018)], 40, True)
    tole(bag, 'metal_queue', queue, lambda x, y: 0.0065 - 0.045 * np.maximum(np.abs(x) - 0.02, 0), b.at(0.944, 0.0, 0.0385), (-X, Y, -Z), (), 0.014, 0)
    e.add('taille', bag, 'corde', 55)
    bag = L.Kitbag()
    fx = lambda u, v: b.at(0.930 - 0.205 * v * (1 - 0.30 * (2 * u - 1) ** 2), -(0.62 + 1.05 * u), 0.034 + 0.030 * v)           # le filet, sur la hanche gauche
    for k in range(-4, 7):
        for d in (1, -1):
            pts = [(u, (u * 6 * d + (k if d > 0 else k + 1)) / 5.0) for u in np.linspace(0, 1, 13)]
            pts = [p_ for p_ in pts if -0.01 <= p_[1] <= 1.01]
            if len(pts) > 1:
                L.tube(bag, 'corde_filet', [fx(*p_) for p_ in pts], 0.0019, 3, caps=False)
    L.tube(bag, 'corde_filet', [fx(u, 1.0) for u in np.linspace(0, 1, 9)], 0.0042, 5)
    boules = []
    for u, r in ((0.24, 0.0230), (0.52, 0.0270), (0.80, 0.0230)):
        c = fx(u, 1.0) - Y * (r + 0.002)
        flotteur(bag, c, r)
        boules.append((c, r))
    e.add('taille', bag, 'filet', 60)

    # l'omoplate et ses dents, sur un rang d'écailles
    ep = Epaule(m, 0.013)
    bag = L.Kitbag()
    G, _ = ep.nappe(0.90, 2.20, 5, 1.28, 11, lambda t: 0.004 + 0.012 * t)
    coque(bag, 'metal_ecaille', G, np.linspace(0, 0.110, 5), np.linspace(0, 6 * w, 11), 0.0045)
    for k_, (q0, ouv, long, off) in enumerate(((-0.10, 1.18, 1.80, 0.012), (-0.46, 1.10, 1.50, 0.026))):
        f = lambda k, x, o, q0=q0, long=long, off=off: ep.at(q0 + long * k * math.cos(x), (0.10 + 1.28 * k) * math.sin(x), off + o)
        O_ = coquille(bag, 'os_omoplate', f, cotes=5, ouvert=ouv, relief=0.0022, bombe=0.016, epais=0.0075, rows=6, dedans=ep.C)
        L.tube(bag, 'metal_bord', O_[-1], 0.0034, 5)
        if k_ == 0:
            for j in (1, 3, 5, 7, 9):
                p = O_[-1][j]
                dent(bag, 'os_dent', p, L.unit(p - O_[-2][j]) + (p - ep.C) * 1.5, 0.036, 0.0082, 0.0, Y, 7)
    e.add('epaule', bag, 'omoplate', 50)
    r_ = np.random.default_rng(3)
    spots = []
    for _ in range(7):
        q_, p_ = r_.uniform(-0.2, 0.5), r_.uniform(-0.7, 0.7)
        at_ = ep.at(q_, p_, 0.041)
        spots.append((at_, L.unit(at_ - ep.C), r_.uniform(0.0055, 0.0090)))
    balanes(e, 'epaule', spots)
    canon_ferme(e, m, 'metal_brassard', 'metal_bord', haut=-0.302, crete=0.0)
    bag = L.Kitbag()
    for q_ in (0.35, 1.15, 1.95, 2.75):
        eclisse(bag, 'os_eclisse', m.bras, q_, -0.318, -0.446, 0.0150, None, demi=0.17, epais=0.0050)
    for y in (-0.338, -0.350, -0.416, -0.428):
        K.closed_tube(bag, 'corde', [m.bras(y, x, 0.0200) for x in np.arange(12) / 12 * math.tau], 0.0054, 5, Y, ref=K.CORD)
    ys = np.linspace(-0.318, -0.440, 6)
    nageoire(bag, 'os_epine', 'corne_voile', [m.bras(y, 1.57, 0.012) for y in ys], [(1.0, 0.70, 0.10)] * 6, (0.044, 0.066, 0.070, 0.058, 0.044, 0.026), 0.0036)
    e.add('canon', bag, 'eclisses', 50)
    jambiere(e, m, 'metal_brassard', 'metal_bord', None, 0.0)
    bag = L.Kitbag()
    for q_ in (-0.78, 0.0, 0.78):
        eclisse(bag, 'os_eclisse', m.tibia, q_, -0.112, -0.306, 0.0125, None, demi=0.20, rangs=5, epais=0.0060)
    for y in (-0.140, -0.152, -0.270, -0.282):
        K.closed_tube(bag, 'corde', [m.tibia(y, x, 0.0165 if abs((x + math.pi) % math.tau - math.pi) < 1.3 else 0.004) for x in np.arange(14) / 14 * math.tau], 0.0058, 5, Y, ref=K.CORD)
    coquille(bag, 'os_omoplate', lambda k, x, o: m.tibia(0.046 - 0.100 * k * math.cos(x), 1.30 * k * math.sin(x), 0.0185 + o), cotes=4, ouvert=1.15, relief=0.003, bombe=0.010, rows=5, dedans=(0, 0, 0))
    e.add('jambiere', bag, 'eclisses', 50)

    # le casque : un crâne de baleine, son bec au-dessus des yeux, un rideau de fanons, une crête d'épines
    hd = m.hd
    tim = Timbre(hd, (93.0, 110.0, 112.0), (142.0, -18.0), 0.50, 36.0, -6.0, 2.1)
    tour = lambda a: abs((a + math.pi) % math.tau - math.pi)
    bord = lambda a: float(pchip([0, 0.70, 1.20, math.pi], [52.0, 46.0, 24.0, 6.0], np.array([tour(a)]))[0])
    bag = L.Kitbag()
    G = tim.coque(bag, 'os_crane', bord, 34, 9, thick=5.0)
    e.add('casque', bag, 'crane', 60)
    bag = L.Kitbag()
    st = ((70, 72, 118, 54), (92, 63, 110, 51), (114, 52, 101, 49), (136, 43, 92, 48), (155, 35, 83, 48), (170, 25, 74, 50), (179, 12, 66, 54))
    M_ = museau(bag, 'os_crane', hd, st, 11, 0.0060, 2.0)
    e.add('casque', bag, 'bec', 60)
    bag = L.Kitbag()
    cercle_du_front(bag, 'metal_bord', tim, lambda a: bord(a) + 0.0, 15.0, 5.5, 34)
    L.tube(bag, 'metal_bord', [hd.at(x, y, f) for x, y, f in ((0, 118.5, 74), (0, 111, 92), (0, 102, 114), (0, 93, 136), (0, 84, 155), (0, 75, 170), (0, 67, 178))], [0.0026, 0.0042, 0.0046, 0.0044, 0.0040, 0.0034, 0.0020], 6)
    yeux = []
    for s in (-1, 1):                                                          # ses dents, courbées vers l'arrière
        for f, l_, r in ((173, 0.021, 0.0056), (158, 0.026, 0.0064), (141, 0.024, 0.0062), (124, 0.021, 0.0056), (108, 0.017, 0.0050)):
            w_ = float(np.interp(f, [q[0] for q in st], [q[1] for q in st]))
            dent(bag, 'os_dent', hd.at(s * (w_ - 3.5), float(np.interp(f, [q[0] for q in st], [q[3] for q in st])) + 3, f - 2), -Y + X * s * 0.16, l_, r, 0.006, Z, 7)
        p, n_ = hd.at(s * 60.5, 88, 86), L.unit(np.array([s * 0.86, 0.22, -0.46]))
        O.lathe(bag, 'metal_bord', p, n_, [(0.0195, -0.004), (0.0190, 0.0035), (0.0135, 0.0050), (0.0130, 0.0010)], 14, Y)
        K.dome(bag, 'verre_%s' % ('g' if s < 0 else 'd'), p + n_ * 0.0005, n_, 0.0134, 0.62, 13, 4)
        yeux.append((p, n_))
        L.tube(bag, 'os_crane', [hd.at(s * x, y, f) for x, y, f in ((34, 103, 122), (52, 112, 100), (70, 110, 72), (84, 98, 40))], [0.0046, 0.0092, 0.0092, 0.0040], 8)
    e.add('casque', bag, 'bronzes', 60)
    bag = L.Kitbag()
    r_ = np.random.default_rng(8)
    aa = np.linspace(1.04, math.tau - 1.04, 21)
    for j, a in enumerate(aa):                                                 # les fanons, en lames, leurs agrafes de bronze
        long = 86 + r_.uniform(-5, 6) - 22 * L.step(1.55, 1.05, np.array([tour(a)]))[0]
        o, d = 2.0 + 3.6 * (j % 2), 0.122
        G = np.array([[tim.at(bord(a) + 8 - long * t, a + d * u * (1 - 0.10 * t), o + 9.0 * t * t + 1.6 * (u == 0)) for u in (-1, 0, 1)] for t in (0.0, 0.5, 1.0)])
        G[-1, 1] -= Y * 0.014
        coque(bag, 'corne_fanon', G, thick=0.0026, dedans=hd.at(0, -20, 0))
        if j % 2:
            K.dome(bag, 'metal_bord', tim.at(bord(a) - 9, a, o + 2.0), tim.normale(bord(a) - 9, a).reshape(3), 0.0052, 0.6, 7, 1)
    e.add('casque', bag, 'fanons', 60)
    bag = L.Kitbag()
    P2, N2, T2 = tim.crete(120.0, 30.0, 8, 0.0)
    for p, n_, t_, l_ in zip(P2, N2, T2, (0.030, 0.044, 0.056, 0.062, 0.060, 0.052, 0.042, 0.032)):
        w_ = L.unit(n_ + t_ * 0.75)
        J.section(bag, 'os_vertebre', [p - n_ * 0.004, p + w_ * l_ * 0.5, p + w_ * l_ + t_ * 0.010], np.array([0.0145, 0.0105, 0.0012]), np.array([0.0060, 0.0046, 0.0010]), L.unit(np.cross(w_, X)), 8)
    e.add('casque', bag, 'crete', 60)

    BRZ = ((62, 46, 29), (140, 106, 64))
    VERTS = ((40, 56, 50), (84, 104, 92))
    MOUSSE = ((38, 54, 48), (92, 112, 98), 0.80)
    VIEIL = ((112, 98, 76), (200, 184, 152))
    marin = De.Dessin(0.09, 0.40, -0.045, -0.20, 0.00025)                              # le serpent de mer gravé sur le sternum
    yy = np.linspace(-0.150, 0.135, 200)
    corps = np.stack([0.0105 * np.sin((yy + 0.15) * 46) * np.interp(yy, [-0.15, 0.0, 0.135], [0.5, 1.0, 0.9]), yy], 1)
    marin.stroke(corps, np.interp(yy, [-0.150, -0.05, 0.10, 0.135], [0.0012, 0.0052, 0.0060, 0.0046]))
    marin.stroke(corps, np.interp(yy, [-0.150, -0.05, 0.10, 0.135], [0.0002, 0.0034, 0.0042, 0.0028]), 0.0)
    marin.stroke(corps + [0.0004, 0], 0.0007)
    t0 = corps[-1]
    marin.stroke(De.curve([t0 + [-0.006, -0.002], t0 + [-0.010, 0.010], t0 + [0.002, 0.020], t0 + [0.016, 0.012], t0 + [0.024, 0.004], t0 + [0.010, 0.004], t0 + [0.005, -0.002]], 50, True), 0.0010, 1, True)
    marin.disk(t0[0] + 0.004, t0[1] + 0.011, 0.0014)

    def os_vieux(seed, axis=1, fissure=0.0, k=1.0):
        def peint_(t):
            c_, h = os_(t, tuple(k * x for x in VIEIL[0]), tuple(k * x for x in VIEIL[1]), seed, axis=axis)
            if fissure:
                cr = np.abs(bruit(t, 26, 3, seed + 7))
                c_ = L.mix(c_, (58, 46, 34), L.step(0.030, 0.008, cr) * L.step(0.0, 0.5, bruit(t, 9, 2, seed + 8)) * fissure)
            return c_ * (1 - 0.35 * t.D)[:, None], h
        return peint_

    def sternum(t):
        c_, h = os_vieux(41, 1)(t)
        return graver(t, c_, h, marin.read(t.P[:, 0], t.P[:, 1] - 1.180) * (t.N[:, 2] < -0.2), dark=(26, 20, 16), depth=0.0006)

    def cuirasse_(t):
        c_, h = vert(t, *BRZ, seed=42, amount=0.12, green=VERTS)
        c_ = L.mix(c_, L.mix(MOUSSE[0], MOUSSE[1], np.clip(0.5 + 0.6 * bruit(t, 60, 2, 61), 0, 1)), np.clip(t.D * 0.9 + L.step(0.92, 0.55, t.O) * 0.75, 0, 0.85))
        d, _, r = L.pmap(lambda p: L.cells(p, 58, 43), t.P)
        return c_ * (0.88 + 0.20 * r)[:, None], h - 0.0006 * L.step(0.6, 0.0, d)

    def fanon(t):
        c_, h = corne(t, (18, 17, 15), (46, 43, 39), (82, 76, 68), 44, axis=1)
        q = np.abs(((t.V / 0.0030) % 1) - 0.5)
        bas_ = L.step(0.068, 0.080, t.S + 0.010 * np.sin(t.V * 900))
        return L.mix(c_ * (0.74 + 0.40 * L.step(0.10, 0.42, q))[:, None], (150, 134, 104), bas_ * 0.85), h

    def verre_(k):
        p, n_ = yeux[k]
        lire = plan(p, n_)

        def peint_(t):
            x, y = lire(t.P)
            d = np.hypot(x, y) / 0.0134
            c_ = L.mix((10, 34, 36), (70, 134, 128), np.clip(0.55 + 0.5 * bruit(t, 90, 2, 46) - 0.45 * d + 0.35 * y / 0.0134, 0, 1))
            c_ = L.mix(c_, (6, 14, 16), L.step(0.44, 0.36, d))
            return L.mix(c_, (226, 246, 240), L.step(0.20, 0.10, np.hypot(x / 0.0134 + 0.32, y / 0.0134 - 0.36))), 0 * d
        return peint_

    def voile(t):
        c_, h = corne(t, (34, 30, 30), (92, 72, 52), (150, 122, 84), 47, axis=1)
        return c_ * (0.74 + 0.40 * L.step(0.10, 0.42, np.abs(((t.V / 0.0042) % 1) - 0.5)))[:, None], h
    bronze = lambda s, a_=0.2: (lambda t: vert(t, *BRZ, seed=s, amount=a_, green=VERTS))
    e.recipes.update({
        'metal_cuirasse': cuirasse_, 'metal_bord': bronze(48, 0.12), 'metal_brassard': bronze(49, 0.26), 'metal_queue': bronze(50, 0.16), 'metal_ecaille': lambda t: en_ecailles(t, vert(t, *BRZ, seed=51, amount=0.10, green=VERTS), w, 0.0314, mousse=MOUSSE),
        'os_cote': os_vieux(52, 0, 0.4), 'os_sternum': sternum, 'os_vertebre': os_vieux(53, 1), 'os_col': os_vieux(54, 1, 0.3), 'os_omoplate': os_vieux(55, 1, 0.7, 0.96), 'os_dent': os_vieux(56, 1), 'os_eclisse': os_vieux(57, 1, 0.3), 'os_epine': os_vieux(58, 1), 'os_crane': os_vieux(59, 1, 0.8, 0.98),
        'corne_voile': voile, 'corne_fanon': fanon, 'verre_g': verre_(0), 'verre_d': verre_(1), 'cuir_doublure': lambda t: cuir(t, (44, 40, 38), (92, 84, 76), 60)})
    for k_, k2 in (('corde', 1.0), ('corde_filet', 0.74)):
        e.cord(k_, tuple(int(x * k2) for x in (92, 74, 48)), tuple(int(x * k2) for x in (180, 152, 108)))
    e.recipes['balane'] = lambda t: os_(t, (84, 80, 72), (166, 158, 140), 62, axis=1)
    e.recipes.setdefault('verre_flotteur', e.recipes['verre_g'])
    e.fine.update({'cuir_doublure': 0.35, 'os_sternum': 1.5, 'verre_g': 1.5, 'verre_d': 1.5, 'os_cote': 0.8})


CHOIX = {'numero': 69, 'element': "L'armure de niveau 3, celle des seigneurs", 'choix': {
    1: {'titre': 'Le dragon des brumes', 'texte': "Lames d'acier noirci, écailles aux épaules, dragons d'argent ; casque à tête de dragon.", 'fait': sur(brumes)},
    2: {'titre': 'Le grand maître', 'texte': "Acier cannelé et or, col en rempart, brocart rouge ; casque fermé à couronne de tours.", 'fait': sur(maitre)},
    3: {'titre': 'Le léviathan', 'texte': "Côtes, vertèbres et omoplates de baleine sur du bronze ; crâne et rideau de fanons.", 'fait': sur(leviathan)}}}


VUES = {'jeu': {'main': 'fists', 'armure': 3, 'qui': 1, 'fond': 'ardoise', 'cap': -24, 'look': [0, 1.34, 0], 'half': 0.50},
        'groupe': [('r0_0', 0.40), ('r0_2', 0.60)],
        'rangs': [(880, [porte(-24, [0, 0.95, 0], 1.06, large=0.72), porte(156, [0, 0.95, 0], 1.06, large=0.72), porte(-34, [0, 1.38, 0], 0.52, large=1.10)]),
                  (560, [porte(-28, [0, 1.675, 0], 0.255), porte(-118, [0, 1.675, 0], 0.255), porte(-62, [0.20, 1.16, 0], 0.30), porte(-14, [0, 0.42, 0], 0.40)])]}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
