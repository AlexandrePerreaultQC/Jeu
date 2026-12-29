"""65. Le bouclier de fer : le serpent lové, l'écu cannelé, la coquille de bronze.
python e65_bouclier_fer.py <dossier> [choix] [brouillon]   (debout, la face vers -z ; vu de face, la droite est -x)"""
from forge import *  # noqa: F401,F403


def doublure(e, piece, contour, dos, mat='cuir_doublure', part=0.90, pace=0.085):
    """Une peau collée à l'envers, un peu en retrait du bord."""
    q = np.asarray(contour, float)
    c = q.mean(0)
    bag = L.Kitbag()
    tole(bag, mat, c + (q - c) * part, lambda x, y: 0 * x + 0.0016, (0, 0, 0), (X, Y, Z), (), pace, 0.050)
    bomber(bag, lambda x, y: np.array([float(dos(a, b)) for a, b in zip(x, y)]) + 0.0012)
    e.add(piece, bag, 'doublure', 60)


def love(e):
    """Un rond de fer à huit fuseaux rivés ; un serpent d'argent lové en relief, la tête dressée au milieu."""
    R = 0.342
    f = lambda x, y: -0.036 + 0.036 * (x * x + y * y) / R ** 2
    a = np.arange(48) / 48 * math.tau
    rond = np.stack([np.cos(a), np.sin(a)], 1) * R
    bag = L.Kitbag()
    tole(bag, 'metal_tole', rond, lambda x, y: 0 * x + 0.0034, (0, 0, 0), (X, Y, Z), (), 0.058, 0)
    bomber(bag, f)
    e.add('bouclier', bag, 'tole', 30)
    bag = L.Kitbag()
    n = 60
    b = np.arange(n) / n * math.tau                                         # le grand cercle du bord, plat, un jonc de chaque côté
    prof = [(0.0060, 0.0050), (0.0072, 0.0), (0.0060, -0.0060), (0.0020, -0.0082), (-0.0020, -0.0066), (-0.0360, -0.0066), (-0.0395, -0.0082), (-0.0425, -0.0036), (-0.0200, 0.0046)]
    rows = np.stack([np.stack([np.cos(b) * (R + dr), np.sin(b) * (R + dr), 0 * b + (-0.036 + 0.036 * ((R + dr) / R) ** 2) + dz], 1) for dr, dz in prof], 1)
    rows = np.concatenate([rows, rows[:1]])
    bag.grid('metal_cercle', rows, np.linspace(0, math.tau * R, n + 1), np.array([0, 0.005, 0.011, 0.016, 0.020, 0.054, 0.058, 0.063, 0.087, 0.115]), closed=True)
    e.add('bouclier', bag, 'cercle', 34)
    bag = L.Kitbag()
    for k in range(8):                                                      # les huit bandes rivées
        t0 = math.tau * (k + 0.5) / 8
        u = np.array([math.cos(t0), math.sin(t0), 0])
        q = np.array([0.020, 0.120, 0.220, 0.304])
        J.section(bag, 'metal_bande', [tuple(u * r_ + Z * (float(f(r_, 0)) - 0.0044)) for r_ in q], np.array([0.0110, 0.0120, 0.0135, 0.0170]), 0.0024, -Z, 8, power=4)
        for r_ in (0.236, 0.284):
            rivet(bag, 'metal_argent', tuple(u * r_ + Z * (float(f(r_, 0)) - 0.0064)), -Z, 0.0054, 0.6, 6)
    e.add('bouclier', bag, 'bandes', 34)
    # le serpent : une spirale qui s'épaissit du bord vers le milieu, puis le cou se dresse vers l'ennemi
    q = np.linspace(0, 1, 90)
    tours = 1.92
    aa = 2.35 - (1 - q) * tours * math.tau
    rr = 0.0720 + (0.262 - 0.0720) * (1 - q) ** 0.95
    fat = np.interp(q, [0, 0.04, 0.20, 0.55, 0.85, 1.0], [0.0020, 0.0070, 0.0150, 0.0230, 0.0262, 0.0255])
    P_ = np.stack([np.cos(aa) * rr, np.sin(aa) * rr, f(rr, 0) - 0.0030 - fat * 0.62], 1)
    fin = P_[-1]
    cou = L.spline([tuple(P_[-3]), tuple(fin), (fin[0] * 0.55 + 0.026, fin[1] * 0.62 - 0.002, fin[2] - 0.0120), (0.018, 0.034, fin[2] - 0.036), (0.0, 0.0380, fin[2] - 0.058)], 14)[4:]
    P_ = np.vstack([P_, cou])
    fat = np.concatenate([fat, np.interp(np.linspace(0, 1, len(cou)), [0, 0.6, 1], [0.0252, 0.0240, 0.0236])])
    S = L.arc_length(P_)
    m = 86
    s = np.linspace(0, S[-1], m)
    P_ = np.stack([np.interp(s, S, P_[:, k]) for k in range(3)], 1)
    fat = np.interp(s, S, fat)
    bag = L.Kitbag()
    cuts = [0, 21, 43, 64, m]
    for i, j in zip(cuts, cuts[1:]):
        j = min(j + 1, m)
        L.tube(bag, 'metal_serpent', P_[i:j], fat[i:j], 9, up=(0, 0, -1), u0=float(s[i]), caps=True)
    e.add('bouclier', bag, 'serpent', 60)
    o = P_[-1]
    fwd = L.unit(np.array([0, -0.80, -0.60]))
    up = L.unit(np.array([0, 0.60, -0.80]))
    k = 2.85
    at = lambda f_, x, h: tuple(o + k * (fwd * f_ + X * x + up * h))
    g = volume((-0.060, o[1] - 0.120, o[2] - 0.100), (0.060, o[1] + 0.078, o[2] + 0.050), 0.0019)
    g.path([at(-0.010, 0, -0.001), at(0.000, 0, 0.0)], [0.0088 * k, 0.0092 * k], 0.004, 8)
    g.path([at(0.001, 0, 0.0016), at(0.012, 0, 0.0022), at(0.0270, 0, -0.0004)], [0.0106 * k, 0.0104 * k, 0.0054 * k], 0.006, 18, flat=(tuple(up), 0.66))
    g.path([at(0.000, 0, -0.0060), at(0.013, 0, -0.0098), at(0.0235, 0, -0.0126)], [0.0084 * k, 0.0070 * k, 0.0036 * k], 0.0022, 18, flat=(tuple(up), 0.44))
    for x in (-1, 1):
        g.path([at(0.004, x * 0.0062, 0.0066), at(0.010, x * 0.0080, 0.0076), at(0.018, x * 0.0056, 0.0046)], [0.0022 * k, 0.0030 * k, 0.0012 * k], 0.0024, 16)
        g.ell(at(0.0116, x * 0.0104, 0.0040), (0.0070, 0.0074, 0.0070), 0.0012, op='sub')
        g.ell(at(0.0262, x * 0.0026, 0.0022), (0.0026, 0.0026, 0.0026), 0.0010, op='sub')
        g.path([at(0.002, x * 0.0072, 0.0060), at(-0.008, x * 0.0112, 0.0110), at(-0.018, x * 0.0124, 0.0118), at(-0.0250, x * 0.0112, 0.0090)], [0.0030 * k, 0.0024 * k, 0.0014 * k, 0.0002 * k], 0.0020, 26)
        g.path([at(0.002, x * 0.0094, -0.0020), at(-0.008, x * 0.0136, -0.0010), at(-0.0170, x * 0.0140, 0.0016)], [0.0026 * k, 0.0018 * k, 0.0002 * k], 0.0016, 20)
    e.put('bouclier', g.object('tete', 'metal_tete', 1000))
    bag = L.Kitbag()
    for x in (-1, 1):
        K.dome(bag, 'lueur_oeil', at(0.0114, x * 0.0088, 0.0040), X * x + up * 0.3 + fwd * 0.25, 0.0062, 0.8, 8, 2)
        pique(bag, 'metal_croc', at(0.0215, x * 0.0040, -0.0030), -up, 0.0034, 0.0225, 5, X, 0.62, 0.5)
        pique(bag, 'metal_croc', at(0.0215, x * 0.0032, -0.0110), up, 0.0026, 0.0130, 5, X, 0.62, 0.5)
    la = [at(0.010, 0, -0.0068), at(0.026, 0, -0.0072), at(0.0360, 0, -0.0052)]
    J.section(bag, 'cuir_langue', la, np.array([0.0056, 0.0046, 0.0036]), 0.0013, up, 6)
    for x in (-1, 1):
        L.tube(bag, 'cuir_langue', [at(0.0345, x * 0.0006, -0.0056), at(0.0400, x * 0.0030, -0.0040), at(0.0450, x * 0.0056, -0.0010)], np.array([0.0022, 0.0016, 0.0004]), 4)
    e.add('bouclier', bag, 'gueule', 60)
    dos = lambda x, y: float(f(x, y)) + 0.0034
    doublure(e, 'bouclier', rond, dos)
    enarmes(e, 'bouclier', 'cuir_enarme', 'metal_argent', lambda x, y: dos(x, y) + 0.0028)

    lg = math.tau * (R - 0.019)
    n = int(round(lg / 0.0300))
    tresse = De.Dessin(lg + 0.08, 0.05, -0.04, -0.025, 0.0004)
    tresse.knot([p_ + [lg / 2, 0] for p_ in De.plait(lg, 0.0260, n, 2, 2)], 0.0048, 0.0015)

    def cercle(t):
        c, h = fer(t, (50, 54, 63), (112, 118, 130), 3, 0.10, 0.5)
        x, y = -t.P[:, 0], t.P[:, 1]
        m = tresse.read((np.arctan2(y, x) / math.tau % 1) * lg, np.hypot(x, y) - (R - 0.019)) * L.step(-0.6, -0.8, t.N[:, 2])
        return incruster(t, c, h, m, ARGENT, 4, worn=0.2)

    def tole_(t):
        c, h = fer(t, (46, 50, 59), (106, 112, 125), 5, 0.13, 1.0)
        x, y = -t.P[:, 0], t.P[:, 1]
        r_ = np.hypot(x, y)
        s1 = np.exp(-(((x - 0.12) * 0.8 + (y - 0.18) * 0.6) / 0.0035) ** 2) * (np.abs((x - 0.12) * -0.6 + (y - 0.18) * 0.8) < 0.055)   # deux coups d'épée
        s2 = np.exp(-(((x + 0.16) * 0.5 - (y + 0.14) * 0.87) / 0.0030) ** 2) * (np.abs((x + 0.16) * 0.87 + (y + 0.14) * 0.5) < 0.045)
        k_ = np.clip(s1 + s2, 0, 1) * (t.N[:, 2] < -0.5)
        return L.mix(c, (176, 182, 192), k_ * 0.8), h - 0.0008 * k_

    def ecailles(t):
        u, v = t.S / 0.0118, t.V / 0.0132
        row = np.floor(u)
        x_ = ((v + 0.5 * (row % 2)) % 1) - 0.5
        y_ = u - row
        d_ = np.hypot(x_ * 1.15, y_ - 0.15)
        ec = L.step(0.62, 0.42, d_)
        c, h = poli(t, (128, 134, 144), (216, 220, 226), 6, (52, 54, 62), 0.35)
        c = L.mix(c * 0.38, c, np.clip(ec * (0.65 + 0.35 * y_), 0, 1))
        band = L.step(0.52, 0.62, np.abs(((t.S / 0.118) % 1) - 0.5) * 2)      # un anneau sombre de loin en loin
        return c * (1 - 0.30 * band)[:, None], h + 0.0007 * ec

    def tete(t):
        c, h = poli(t, (106, 112, 122), (184, 189, 198), 7, (42, 44, 52), 0.4)
        return L.mix(c, (34, 36, 42), np.clip(L.step(-50, -360, t.C1) * 0.7 + L.step(0.75, 0.3, t.O) * 0.6, 0, 0.85)), h
    e.recipes = {'metal_tole': tole_, 'metal_cercle': cercle, 'metal_bande': lambda t: fer(t, (62, 66, 76), (132, 138, 150), 8, 0.16), 'metal_argent': lambda t: poli(t, *ARGENT, 9, (44, 44, 50), 0.3), 'metal_serpent': ecailles, 'metal_tete': tete,
                 'metal_croc': lambda t: poli(t, (190, 188, 180), (236, 234, 226), 10, amount=0.1), 'lueur_oeil': lambda t: (np.tile(np.array([(120, 196, 224)], F), (len(t.P), 1)), 0 * t.S), 'cuir_langue': lambda t: (np.tile(np.array([(112, 34, 36)], F), (len(t.P), 1)), 0 * t.S),
                 'cuir_doublure': lambda t: cuir(t, (58, 50, 42), (98, 86, 72), 11), 'cuir_enarme': lambda t: cuir(t, (46, 54, 70), (88, 100, 122), 12)}
    e.fine = {'metal_tole': 0.8, 'cuir_doublure': 0.42, 'metal_cercle': 1.1, 'cuir_enarme': 0.6, 'metal_tete': 1.3}


def cannele(e):
    """Un écu d'acier cannelé en éventail depuis la pointe, bordé de laiton, une tour d'or sur émail rouge."""
    haut = De.curve([(-0.322, 0.372), (-0.170, 0.352), (0.0, 0.372), (0.170, 0.352), (0.322, 0.372)], 22)
    droite = De.curve([(0.322, 0.372), (0.334, 0.200), (0.322, 0.030), (0.274, -0.150), (0.176, -0.310), (0.070, -0.410), (0.0, -0.458)], 26)
    contour = np.vstack([haut[:-1], droite[:-1], (droite * [-1, 1])[::-1][:-1]])
    pied = np.array([0.0, -0.640])                                         # les cannelures rayonnent d'un point sous la pointe
    pas = math.radians(6.9)

    def cannelure(x, y):
        a_ = np.arctan2(x - pied[0], y - pied[1])
        q = np.abs(((a_ / pas) + 0.5) % 1 - 0.5) * 2                          # 0 sur l'arête, 1 au creux
        r_ = np.hypot(x - pied[0], y - pied[1])
        return a_, q, np.clip((r_ - 0.20) / 0.35, 0, 1)

    def f(x, y):
        _, q, w = cannelure(x, y)
        d_ = bord(np.stack([np.atleast_1d(x), np.atleast_1d(y)], 1), contour)
        w = w * np.clip((d_ - 0.031) / 0.031, 0, 1)
        return -0.040 + 0.52 * x * x - 0.0115 * w * (1 - q) ** 1.0 + 0.0065 * w * q
    bag = L.Kitbag()
    clean = []                                                              # une ligne par arête et par creux ; ses bouts tombent là où la cannelure s'éteint
    for k in range(-6, 7):
        for half in (0.0, 0.5):
            a_ = (k + half) * pas
            r_ = np.linspace(0.20, 1.06, 700)
            q = np.stack([pied[0] + np.sin(a_) * r_, pied[1] + np.cos(a_) * r_], 1)
            d_ = np.where(inside(q, contour), bord(q, contour), 0.0)
            plein, eteint = np.where(d_ > 0.062)[0], np.where(d_ > 0.031)[0]
            if len(plein) < 20:
                continue
            i, j = plein[0], plein[-1]
            m = max(int(round((r_[j] - r_[i]) / 0.085)), 2)
            clean.append(q[np.unique(np.concatenate([[eteint[0]], np.linspace(i, j, m).astype(int), [eteint[-1]]]))])
    tole(bag, 'metal_ecu', contour, lambda x, y: 0 * x + 0.0036, (0, 0, 0), (X, Y, Z), (), 0.064, 0.036, rails=clean)
    bomber(bag, f)
    e.add('bouclier', bag, 'ecu', 13)
    # la bordure de laiton : une bande rivée, un jonc roulé
    lisse = lambda x, y: -0.040 + 0.52 * x * x
    bag = L.Kitbag()
    ligne = De.even(contour, 0.0290)
    P_ = np.stack([ligne[:, 0], ligne[:, 1], lisse(ligne[:, 0], ligne[:, 1])], 1)
    T_ = L.unit(np.roll(P_, -1, 0) - np.roll(P_, 1, 0))
    out = np.stack([T_[:, 1], -T_[:, 0], 0 * T_[:, 0]], 1)
    out = L.unit(out * np.where((out[:, :2] * (ligne - ligne.mean(0))).sum(1) < 0, -1, 1)[:, None])
    prof = [(-0.0310, -0.0040), (-0.0290, -0.0062), (-0.0040, -0.0064), (0.0010, -0.0100), (0.0064, -0.0046), (0.0064, 0.0046), (0.0010, 0.0088), (-0.0160, 0.0042)]
    rows = np.stack([P_ + out * a_ + Z * b_ for a_, b_ in prof], 1)
    rows = np.concatenate([rows, rows[:1]])
    s = np.append(L.arc_length(P_), L.arc_length(np.vstack([P_, P_[:1]]))[-1])
    bag.grid('metal_bordure', rows, s, np.array([0, 0.004, 0.028, 0.034, 0.042, 0.050, 0.058, 0.076, 0.100]), closed=True)
    e.add('bouclier', bag, 'bordure', 40)
    bag = L.Kitbag()
    for q in De.even(decale(contour, 0.0165, (0, 0), 0.0), 0.0660):
        rivet(bag, 'metal_clou', (q[0], q[1], float(lisse(q[0], q[1])) - 0.0060), -Z, 0.0060, 0.62, 6)
    # le médaillon : un anneau godronné, un fond d'émail, la tour en relief
    c0 = np.array([0.0, 0.070])
    zc = -0.0660
    O.lathe(bag, 'metal_bordure', (c0[0], c0[1], zc + 0.010), -Z, [(0.1080, -0.0120), (0.1080, 0.0060), (0.1010, 0.0130), (0.0930, 0.0150), (0.0870, 0.0120), (0.0850, 0.0080)], 28, Y, wobble=lambda t_, j: 1 + (0.018 * np.cos(14 * t_) if j in (1, 2, 3) else 0 * t_))
    O.lathe(bag, 'email', (c0[0], c0[1], zc + 0.010), -Z, [(0.0880, 0.0050), (0.0870, 0.0070), (0.0400, 0.0078), (0.0004, 0.0080)], 24, Y)
    tour = np.array([(-0.300, 0.0), (-0.260, 0.10), (-0.200, 0.16), (-0.185, 0.58), (-0.275, 0.68), (-0.275, 0.98), (-0.165, 0.98), (-0.165, 0.86), (-0.060, 0.86), (-0.060, 0.98), (0.060, 0.98), (0.060, 0.86), (0.165, 0.86), (0.165, 0.98), (0.275, 0.98), (0.275, 0.68), (0.185, 0.58), (0.200, 0.16), (0.260, 0.10), (0.300, 0.0)]) * 0.135 + c0 - [0, 0.066]
    porte = np.vstack([[(-0.080, 0.001), (-0.080, 0.17)], De.arc(0, 0.17, 0.080, 180, 0, 7)[1:-1], [(0.080, 0.17), (0.080, 0.001)]]) * 0.135 + c0 - [0, 0.0655]
    fente = np.array([(-0.030, 0.38), (-0.030, 0.52), (0.030, 0.52), (0.030, 0.38)]) * 0.135 + c0 - [0, 0.066]
    corps = np.vstack([tour[:1], porte[:1] * [1, 0] + [0, tour[0, 1]], porte[1:-1], porte[-1:] * [1, 0] + [0, tour[0, 1]], tour[-1:], tour[1:-1][::-1]])
    tole(bag, 'metal_tour', corps, lambda x, y: 0 * x + 0.0045, (0, 0, zc + 0.0010), (X, Y, Z), (fente,), 0.030, 0)
    e.add('bouclier', bag, 'laiton', 32)
    dos = lambda x, y: float(lisse(x, y)) + 0.0036
    doublure(e, 'bouclier', contour, lambda x, y: dos(x, y) + 0.0066, part=0.88)
    enarmes(e, 'bouclier', 'cuir_enarme', 'metal_clou', lambda x, y: dos(x, y) + 0.0100)

    rinceau = De.Dessin(0.72, 0.88, -0.36, -0.47, 0.0005)                   # des tiges d'or dans une cannelure sur deux
    for k in range(-5, 6):
        if k % 2:
            continue
        a_ = k * pas
        r_ = np.linspace(0.40, 0.94, 90)
        w = 0.0100 * np.sin((r_ - 0.40) * 40)
        u_, v_ = np.array([math.sin(a_), math.cos(a_)]), np.array([math.cos(a_), -math.sin(a_)])
        pts = pied + u_ * r_[:, None] + v_ * w[:, None]
        rinceau.stroke(pts, 0.0034)
        for j in range(4, 84, 13):
            sg = 1 if (j // 13) % 2 else -1
            rinceau.stroke(De.spiral(*(pts[j] + v_ * sg * 0.0120), 0.0095, 1.3, -a_ + (0 if sg > 0 else math.pi), sg), 0.0024)
            q = pts[min(j + 6, 89)] - v_ * sg * 0.0085
            for lobe in De.petals(3, 0.0070, 0.0042):
                rinceau.area(q + lobe)

    def ecu_(t):
        x, y = t.P[:, 0], t.P[:, 1]
        c, h = acier(t, (78, 84, 94), (146, 153, 163), 23, 0.02, meule='y')
        a_, q, w = cannelure(x, y)
        k = np.floor(a_ / pas + 0.5)
        face = t.N[:, 2] < 0
        b_ = (k.astype(int) % 2 == 0) * L.step(0.985, 0.93, q) * L.step(0.05, 0.12, w)
        bl = bleui(t, 24) * 0.80
        c = L.mix(c, bl, b_ * face * 0.92)
        c = L.mix(c, np.minimum(c * 1.35 + 12, 255), L.step(0.10, 0.02, q) * w * (0.75 - 0.60 * b_))       # l'arête polie
        c = L.mix(c, c * 0.45, L.step(0.93, 1.0, q) * w * 0.8)
        m = rinceau.read(-x, y) * face
        return L.mix(c, (222, 180, 98), m * (0.92 - 0.2 * np.clip(bruit(t, 60, 2, 25), 0, 1))), h

    def bordure(t):
        c, h = poli(t, *LAITON, 26, amount=0.32)
        m = L.step(0.30, 0.22, np.abs(((t.S / 0.0165) % 1) - 0.5) + np.abs(t.V - 0.016) / 0.020) * (t.V > 0.004) * (t.V < 0.028)
        return L.mix(c, (74, 48, 26), m * 0.75), h - 0.0003 * m

    def email(t):
        x, y = -(t.P[:, 0] - c0[0]), t.P[:, 1] - c0[1]
        c = L.mix((118, 20, 26), (74, 10, 18), np.clip(np.hypot(x, y) / 0.088, 0, 1))
        r_, a_ = np.hypot(x, y), np.arctan2(y, x)
        ondes = 0.5 + 0.5 * np.sin(a_ * 24 + 6 * np.sin(r_ * 160))
        return L.mix(c, (176, 46, 44), ondes * 0.35), 0 * t.S
    e.recipes = {'metal_ecu': ecu_, 'metal_bordure': bordure, 'metal_clou': lambda t: poli(t, *LAITON, 27, amount=0.25), 'email': email, 'metal_tour': lambda t: poli(t, *OR, 28, amount=0.25), 'cuir_doublure': lambda t: cuir(t, (66, 26, 24), (108, 50, 42), 29), 'cuir_enarme': lambda t: cuir(t, (62, 26, 24), (108, 50, 42), 30)}
    e.fine = {'cuir_doublure': 0.42, 'cuir_enarme': 0.6, 'metal_bordure': 0.85}


def coquille(e):
    """Une grande coquille de bronze vert-de-gris : onze côtes en éventail, la charnière à la pointe, une perle et une étoile de mer."""
    pied = np.array([0.0, -0.372])
    N = 11
    phi = math.radians(63)                                                  # demi-ouverture de l'éventail

    def rayon(a_):
        q = np.abs(a_) / phi
        lobe = np.abs(np.cos((a_ / phi * N / 2 + 0.5 * (N % 2 == 0)) * math.pi)) ** 0.55
        return (0.735 - 0.250 * q ** 2.3) * (0.962 + 0.038 * lobe)

    def cote(a_):
        return np.abs(np.cos((a_ / phi * N / 2) * math.pi)) ** 0.85           # 1 au dos d'une côte, 0 dans un sillon
    per = 4
    na = N * per + 1
    ang = np.linspace(-phi, phi, na)
    rr = np.linspace(0.0, 1.0, 13) ** 0.86

    def z_(x, y, a_, q):
        bombe = -0.052 + 0.050 * np.clip(np.hypot(x / 0.36, (y - 0.02) / 0.42), 0, 1.15) ** 2.2
        relief = 0.017 * np.clip(q * 1.3, 0, 1) * np.clip((1.02 - q) / 0.10, 0.35, 1)
        return bombe - relief * (cote(a_) - 0.5) - 0.0016 * np.sin(q * 46) * np.clip(q * 3 - 1, 0, 1)
    P_ = []
    for al in ang:                                                          # chaque colonne : le devant du pied au bord, puis l'envers du bord au pied
        r_ = 0.030 + (float(rayon(al)) - 0.030) * rr
        x, y = pied[0] + math.sin(al) * r_, pied[1] + math.cos(al) * r_
        z = np.maximum(z_(x, y, al, rr), -0.0585)
        P_.append(np.concatenate([np.stack([x, y, z], 1), np.stack([x, y, z + 0.0052], 1)[::-1]]))
    bag = L.Kitbag()
    bag.grid('metal_coquille', np.array(P_), np.linspace(-1, 1, na), np.concatenate([rr, 3 - rr, [3.1]]), closed=True, caps=True)
    e.add('bouclier', bag, 'coquille', 38)
    bag = L.Kitbag()
    oreilles = np.vstack([De.curve([(-0.030, -0.300), (-0.120, -0.306), (-0.196, -0.300)], 7), [(-0.188, -0.372)], De.curve([(-0.150, -0.418), (-0.070, -0.440), (0.0, -0.452), (0.070, -0.440), (0.150, -0.418)], 11), [(0.188, -0.372)], De.curve([(0.196, -0.300), (0.120, -0.306), (0.030, -0.300)], 7)])
    tole(bag, 'metal_charniere', oreilles, lambda x, y: 0.0065 - 0.0035 * np.clip(np.abs(x) / 0.19, 0, 1), (0, 0, -0.0060), (X, Y, Z), (), 0.050, 0.030)
    bomber(bag, lambda x, y: -0.012 + 0.012 * np.clip(np.abs(x) / 0.19, 0, 1))
    O.lathe(bag, 'metal_charniere', (0, -0.360, -0.012), -Z, [(0.0600, 0.0), (0.0590, 0.0130), (0.0530, 0.0190), (0.0440, 0.0180), (0.0420, 0.0120)], 20, Y)
    K.ball(bag, 'perle', np.array([0, -0.360, -0.0400]), 0.0380, -Z, 8, 14)
    for x in (-0.150, 0.150):
        rivet(bag, 'metal_clou', (x, -0.352, -0.0200), -Z, 0.0100, 0.6, 8)
    e.add('bouclier', bag, 'charniere', 36)
    env = lambda x, y: float(-0.052 + 0.050 * np.clip(np.hypot(x / 0.36, (y - 0.02) / 0.42), 0, 1.15) ** 2.2) + 0.0085 + 0.0075
    balanes(e, 'bouclier', [((x, y, float(np.maximum(z_(np.array(x), np.array(y), math.atan2(x, y - pied[1]), 0.9), -0.0585)) - 0.0010), (0, 0, -1), s_) for x, y, s_ in ((-0.236, 0.196, 0.0120), (-0.252, 0.170, 0.0086), (-0.216, 0.220, 0.0092), (-0.212, 0.186, 0.0070), (-0.262, 0.206, 0.0066), (0.262, 0.030, 0.0090), (0.276, 0.056, 0.0070))])
    bag = L.Kitbag()
    for sg in (-1, 1):                                                      # la charnière est liée à la coquille par du cordage
        for k in range(5):
            x0 = sg * (0.092 + 0.0098 * k)
            dy = 0.004 * math.sin(k * 2.1)
            L.tube(bag, 'corde', [(x0, -0.4400 + dy, 0.0020), (x0, -0.4370 + dy, -0.0230), (x0 * 1.01, -0.3420 + dy, -0.0270), (x0 * 1.03, -0.2660 + dy, -0.0345), (x0 * 1.04, -0.2520 + dy, -0.0170)], 0.0046, 4, ref=K.CORD)
    x, y = 0.128, 0.178
    al = math.atan2(x, y - pied[1])
    etoile(bag, 'corne_etoile', (x, y, float(z_(np.array(x), np.array(y), al, 0.78)) - 0.0060), (0.10, 0.05, -1.0), 0.0620, turn=0.5, seed=4)
    e.add('bouclier', bag, 'filet', 60)
    a_ = np.arange(26) / 26 * math.tau
    fond = np.stack([0.255 * np.cos(a_), 0.030 + 0.290 * np.sin(a_)], 1)
    doublure(e, 'bouclier', fond, env, part=1.0)
    enarmes(e, 'bouclier', 'corde', 'metal_clou', lambda x, y: env(x, y) + 0.0030, corde='corde')

    def coq(t):
        x, y = t.P[:, 0] - pied[0], t.P[:, 1] - pied[1]
        a2 = np.arctan2(x, y)
        q = np.clip(np.hypot(x, y) / np.maximum(rayon(a2), 1e-3), 0, 1.1)
        k = cote(a2)
        c, h = vert(t, (64, 44, 26), (156, 112, 62), seed=43, amount=0.30)
        c = L.mix(c, L.mix((30, 64, 62), (62, 112, 102), np.clip(0.5 + bruit(t, 26, 3, 41), 0, 1)), L.step(0.62, 0.20, k) * np.clip(0.75 + 0.6 * bruit(t, 16, 3, 44), 0, 1) * 0.92)
        c = L.mix(c, (204, 158, 90), L.step(0.84, 0.98, k) * np.clip(0.72 - 0.8 * bruit(t, 22, 3, 45), 0, 1) * 0.60)
        fines = L.step(0.55, 0.95, 0.5 + 0.5 * np.sin((q + 0.045 * k) * 230 + 0.8 * bruit(t, 9, 2, 46))) * np.clip(q * 2 - 0.3, 0, 1)
        c = c * (1 - 0.20 * fines)[:, None]
        for q0 in (0.40, 0.62, 0.81):                                       # trois arrêts de croissance, plus sombres
            c = L.mix(c, (34, 44, 42), L.step(0.013, 0.004, np.abs(q + 0.045 * k - q0 - 0.045)) * 0.70)
        return c, h - 0.0006 * fines

    def perle(t):
        n_ = t.N
        a3 = np.clip(0.5 + 0.5 * (n_[:, 1] * 0.8 - n_[:, 0] * 0.3), 0, 1)
        c = L.mix((120, 122, 138), (226, 222, 214), a3)
        irise = np.stack([np.sin(n_[:, 0] * 5 + 1), np.sin(n_[:, 1] * 6 + 3), np.sin(n_[:, 0] * 4 - n_[:, 1] * 5)], 1)
        return np.clip(c + irise * [12, 9, 14], 0, 255), 0 * t.S

    def etoile_(t):
        c = L.mix((110, 46, 30), (190, 98, 60), np.clip(0.5 + 0.6 * bruit(t, 60, 3, 52), 0, 1))
        d1, _, _ = L.pmap(lambda p: L.cells(p, 170, 53), t.P)
        return L.mix(c, (232, 196, 150), L.step(0.34, 0.20, d1) * 0.85), 0.0004 * L.step(0.34, 0.20, d1)

    def charn(t):
        c, h = vert(t, seed=47, amount=0.30)
        m = L.step(0.30, 0.12, np.abs(np.sin((t.P[:, 1] + 0.012 * np.sin(t.P[:, 0] * 60)) * 260))) * (np.abs(t.P[:, 0]) > 0.066)
        return c * (1 - 0.5 * m)[:, None], h - 0.0005 * m
    e.recipes = {'metal_coquille': coq, 'metal_charniere': charn, 'metal_clou': lambda t: poli(t, *BRONZE, 48, amount=0.3), 'cuir_doublure': lambda t: cuir(t, (74, 74, 72), (120, 118, 112), 49), 'perle': perle, 'corne_etoile': etoile_, **e.recipes}
    e.cord('corde', (88, 72, 48), (182, 156, 116))
    e.fine = {'cuir_doublure': 0.42, 'metal_coquille': 0.9, **e.fine}


CHOIX = {'numero': 65, 'element': 'Le bouclier de fer', 'choix': {
    1: {'titre': 'Le serpent lové', 'texte': 'Un rond de fer rivé, bordé de tresse d\'argent ; un serpent lové en relief dresse la tête au milieu.', 'fait': love},
    2: {'titre': "L'écu cannelé", 'texte': "De l'acier cannelé en éventail, bleui et doré, bordé de laiton ; la tour d'or sur émail rouge.", 'fait': cannele},
    3: {'titre': 'La coquille', 'texte': 'Une grande coquille de bronze vert-de-gris, onze côtes en éventail, une perle à la charnière, une étoile de mer.', 'fait': coquille}}}

VUES = {'pose': 'debout', 'jeu': 'bouclier:2', 'haut': 720, 'tour': [0, 0, 0], 'autre': [0, 180, 0], 'marge': 1.10,
        'pres': [((-0.05, 0.10, -0.05), 0.200, [-6, 34, 0]), ((0.0, 0.04, -0.06), 0.150, [24, -30, 0]), ((0.10, -0.18, -0.03), 0.220, [-10, 28, 0])],
        'main': {'bouclier': 2, 'main': 'sword', 'portebouclier': 1, 'armure': 2, 'qui': 1, 'cap': -52, 'look': [0, 1.02, 0], 'half': 0.78}}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
