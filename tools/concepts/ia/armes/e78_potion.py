"""78. La potion de vie posée au sol, toujours rouge pour se reconnaître de loin : la fiole du corbeau, le flacon de l'apothicaire, la bouteille à la mer.
python e78_potion.py <dossier> [choix] [brouillon]   (pièce : potion, environ 0,34 x 0,62 x 0,34 m, son milieu à l'origine)"""
from butin import *  # noqa: F401,F403

SANG = ((52, 4, 10), (148, 14, 26), (232, 78, 62))                          # au bord, au milieu, là où la lumière traverse


def elixir(fond, niveau, seed=1, sang=SANG, vide=((74, 86, 84), (140, 156, 150)), facettes=0, tour=0.0, reflets=((-0.55, 0.10), (-0.30, 0.035), (1.75, 0.09), (3.05, 0.07)), haut=None, axe=(0.0, 0.0)):
    """Le verre d'un flacon vu du dehors : la liqueur jusqu'à niveau, claire là où la lumière la traverse, des bulles, des reflets debout.
    facettes : nombre de pans taillés, le premier au milieu de l'angle tour ; haut : où s'arrêtent les reflets."""
    def peint_(t):
        x, y, z = t.P[:, 0] - F(axe[0]), t.P[:, 1], t.P[:, 2] - F(axe[1])
        a = np.arctan2(x, -z)
        v = np.clip((y - fond) / (niveau - fond), 0, 1)
        n = L.pmap(lambda p: L.fbm(p, 1.0, 3, seed), np.stack([np.cos(a) * 1.8, y * 11 + 0.5 * np.sin(a * 2), np.sin(a) * 1.8], 1).astype(F))
        k = 0.30 + 0.62 * np.exp(-(((v - 0.24) / 0.26) ** 2)) - 0.20 * v + 0.42 * n - 0.22 * L.step(0.06, 0.0, v)
        eclat = 0 * v
        if facettes:
            q = (a - tour) / (math.tau / facettes) + 0.5
            f = np.floor(q)
            eclat = 0.17 * np.sin(f * 2.4 + 1.0) + 0.42 * (q - f - 0.5) * np.where(f % 2 == 0, 1, -1)
            k = k + eclat
        c = np.where((k < 0.5)[:, None], L.mix(sang[0], sang[1], np.clip(k * 2, 0, 1)), L.mix(sang[1], sang[2], np.clip(k * 2 - 1, 0, 1)))
        d, _, b = L.pmap(lambda p: L.cells(p, 62, seed + 3), t.P)
        r = 0.10 + 0.16 * (b - 0.62) / 0.38
        bulle = (b > 0.62) * L.step(0.85, 0.35, v + 0.3 * n)
        c = L.mix(c, sang[2], np.exp(-(((d - r) / 0.035) ** 2)) * bulle * 0.75)
        c = L.mix(c, (252, 196, 176), L.step(0.07, 0.03, d) * bulle * 0.8)
        g = L.mix(vide[0], vide[1], np.clip(0.42 + 0.4 * n + 0.25 * np.cos(a * 2 + 0.5) + eclat * 1.4, 0, 1))
        goutte = L.step(0.18, 0.42, L.pmap(lambda p: L.gnoise(p, seed + 5), np.stack([np.cos(a) * 6, y * 5, np.sin(a) * 6], 1).astype(F)) - (y - niveau) * 9)
        g = L.mix(g, sang[1], goutte * 0.55)
        plein = L.step(niveau + 0.0012, niveau - 0.0012, y)
        c = L.mix(g, c, plein)
        c = L.mix(c, (244, 150, 128), np.exp(-(((y - niveau) / 0.0024) ** 2)) * 0.8)
        top = haut if haut is not None else float(t.P[:, 1].max())
        for at, w in reflets:                                               # la fenêtre qui s'y mire
            e = (a - at + math.pi) % math.tau - math.pi
            on = np.exp(-((e / w) ** 4)) * L.step(fond + 0.015, fond + 0.055, y) * L.step(top, top - 0.03, y) * (1 - 0.85 * L.step(0.006, 0.003, np.abs(y - (fond * 0.45 + niveau * 0.55))))
            c = L.mix(c, (250, 226, 214), on * 0.62)
        return L.mix(c, (252, 214, 198), np.clip(t.E * (0.34 if facettes else 0.7), 0, 1)) * (1 - 0.30 * t.D)[:, None], 0 * v
    return peint_


def liege(seed=1):
    return lambda t: (L.mix((92, 64, 42), (164, 122, 80), np.clip(0.5 + 0.7 * bruit(t, 70, 3, seed), 0, 1)) * (1 - 0.35 * L.step(0.30, 0.55, bruit(t, 150, 2, seed + 1)))[:, None], 0 * t.S)


def corbeau_fiole(e):
    """Une fiole ronde cerclée de fer noir runé, sur trois serres ; un corbeau d'acier pour bouchon, un lacet et sa plume."""
    c, R = np.array([0, -0.120, 0]), 0.148
    bag = L.Kitbag()
    prof = [(0.0004, -R)] + [(R * math.sin(a), -R * math.cos(a)) for a in np.linspace(0.22, 2.78, 15)] + [(0.0440, 0.152), (0.0410, 0.185), (0.0410, 0.238), (0.0520, 0.246), (0.0525, 0.258), (0.0420, 0.262)]
    O.lathe(bag, 'verre_elixir', c, Y, prof, 28, Z)
    e.add('potion', bag, 'verre', 60)

    bag = L.Kitbag()
    O.lathe(bag, 'metal_runes', c, Y, [(R - 0.002, -0.0235), (R + 0.0060, -0.0225), (R + 0.0085, -0.0190), (R + 0.0085, 0.0190), (R + 0.0060, 0.0225), (R - 0.002, 0.0235)], 40, Z)
    for s, w in ((-1, 0.060), (1, 0.052)):                                  # les deux anneaux où tiennent les montants
        y = s * R * 0.925
        O.lathe(bag, 'metal_noir', c + Y * y, Y, [(w - 0.006, -0.009), (w + 0.005, -0.008), (w + 0.006, 0.006), (w - 0.006, 0.010)], 22, Z)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        d = np.array([math.sin(a), 0, -math.cos(a)])
        q = np.linspace(-1.24, 1.24, 17)
        n = np.cos(q)[:, None] * d + np.sin(q)[:, None] * Y
        bande(bag, 'metal_noir', c + n * (R + 0.0040), n, np.interp(np.abs(q), [0, 0.30, 0.60, 1.24], [0.0160, 0.0105, 0.0092, 0.0082]), 0.0060)
        rivet(bag, 'metal_argent', c + d * (R + 0.0080), d, 0.0088, 0.65, 10)
        for s in (-1, 1):
            m = c + (d * math.cos(0.36) + s * Y * math.sin(0.36)) * (R + 0.0066)
            rivet(bag, 'metal_noir', m, d * math.cos(0.36) + s * Y * math.sin(0.36), 0.0052, 0.6, 7)
    for k in range(3):                                                      # trois serres pour pieds
        a = math.pi / 3 + k * math.tau / 3
        d = np.array([math.sin(a), 0, -math.cos(a)])
        for j in (-1, 0, 1):
            s = np.cross(Y, d)
            u = L.unit(d + s * 0.55 * j)
            f = c + Y * (-R + 0.006) + d * 0.050
            L.tube(bag, 'metal_noir', [f, f + u * 0.030 + Y * 0.008, f + u * 0.056 - Y * 0.010, f + u * 0.070 - Y * 0.034], [0.0110, 0.0092, 0.0064, 0.0008], 6, n=8)
    O.lathe(bag, 'metal_argent', c + Y * 0.252, Y, [(0.0410, 0.0), (0.0560, 0.003), (0.0600, 0.011), (0.0560, 0.020), (0.0440, 0.026)], 20, Z)
    e.add('potion', bag, 'ferrures', 40)

    o = c + Y * 0.330                                                       # le corbeau
    g = volume((-0.075, 0.135, -0.165), (0.075, 0.305, 0.085), 0.0021)
    p = lambda f, s, h: o + np.array([s, h, -f])
    g.path([p(0.002, 0, -0.062), p(-0.004, 0, -0.030), p(0.004, 0, 0.004)], [0.0470, 0.0400, 0.0390], 0.012, 16)
    g.ell(p(0.012, 0, 0.022), (0.0385, 0.0350, 0.0480), 0.016)
    g.path([p(0.040, 0, 0.024), p(0.076, 0, 0.022), p(0.110, 0, 0.010), p(0.128, 0, -0.012)], [0.0225, 0.0185, 0.0120, 0.0020], 0.007, 20, flat=((1, 0, 0), 0.72))
    g.path([p(0.036, 0, 0.004), p(0.070, 0, 0.000), p(0.104, 0, -0.008)], [0.0180, 0.0115, 0.0026], 0.005, 16, flat=((1, 0, 0), 0.75))
    for s in (-1, 1):
        g.path([p(0.044, s * 0.020, 0.042), p(0.022, s * 0.031, 0.044), p(-0.006, s * 0.030, 0.036)], [0.0040, 0.0068, 0.0030], 0.006, 12)      # l'arcade
        g.lumps([(p(0.024, s * 0.0375, 0.026), 0.0125, -0.0058)])
        g.stroke(g.settle(np.array([p(0.034, s * 0.021, 0.012), p(0.060, s * 0.016, 0.0105), p(0.086, s * 0.011, 0.0055), p(0.114, s * 0.006, -0.0055)])), 0.0044, 0.0052, 0.0012, 0.35)
        g.stroke(g.settle(np.array([p(0.052, s * 0.013, 0.0335), p(0.066, s * 0.0125, 0.0300)])), 0.0040, 0.0028, 0.0, 0.3)
    rnd = np.random.default_rng(4)
    for j in range(5):                                                      # les plumes du crâne et du cou, en rangs
        for i in range(12):
            a = (i + 0.5 * (j % 2)) / 12 * math.tau
            if abs((a + math.pi) % math.tau - math.pi) < 0.9 and j < 2:
                continue
            h = 0.030 - 0.021 * j
            d = np.array([math.sin(a), 0, -math.cos(a)])
            q = g.cast(p(-0.004, 0, h) + d * 0.09, -d)
            if q is None:
                continue
            g.stroke(g.settle(np.array([q + Y * 0.013, q, q - Y * 0.012 + d * 0.002])), 0.0062, -0.0030, 0.0, 0.7, wobble=0.0015, seed=i + j * 13)
    e.put('potion', g.object('corbeau', 'metal_corbeau', 1500))
    bag = L.Kitbag()
    for s in (-1, 1):
        K.ball(bag, 'perle_oeil', p(0.024, s * 0.0330, 0.0262), 0.0072, X * s, 6, 10, 0.9)
    for r_, h, n, l in ((0.0440, -0.046, 13, 0.050), (0.0400, -0.030, 12, 0.046)):      # la collerette de plumes d'acier
        for i in range(n):
            a = (i + 0.5 * (n % 2)) / n * math.tau
            d = np.array([math.sin(a), 0, -math.cos(a)])
            plume(bag, 'metal_plume', p(0, 0, h) + d * r_, -Y + d * 0.42, d, l, 0.0240, 0.0034, 0.004 * (-1) ** i, 5, 5)
    e.add('potion', bag, 'plumes', 50)

    bag = L.Kitbag()                                                        # un lacet au col, une plume et un anneau d'argent
    col = c + Y * 0.222
    for j in range(4):
        t_ = np.linspace(0, math.tau, 22, endpoint=False)
        K.closed_tube(bag, 'corde_grise', col + np.stack([np.cos(t_) * 0.0445, 0 * t_ + 0.0074 * (j - 1.5) + 0.0012 * np.sin(t_), np.sin(t_) * 0.0445], 1), 0.0040, 5, Y, ref=K.CORD)
    at = col + np.array([0.030, -0.004, -0.036])
    noeud(bag, 'corde_grise', at, (0.55, 0, -0.8), (0.8, 0, 0.55), 0.0040, 0.022, (0.050, 0.040))
    foot = np.array([0.108, 0.018, -0.118])
    L.tube(bag, 'corde_grise', [at, at + [0.030, -0.018, -0.026], foot + [0, 0.014, 0]], 0.0030, 5, n=8, ref=K.CORD)
    O.lathe(bag, 'metal_argent', foot + Y * 0.016, (0.14, -1, -0.06), [(0.0036, 0.0), (0.0058, 0.002), (0.0058, 0.012), (0.0036, 0.014)], 9)
    plume(bag, 'plume_noire', foot, (0.16, -1, -0.06), (0.7, 0.05, -0.75), 0.135, 0.030, 0.0030, 0.012, 7, 5)
    plume(bag, 'plume_noire', foot + [0.004, 0, 0.004], (0.42, -1, 0.10), (0.7, 0.05, -0.75), 0.098, 0.024, 0.0030, 0.010, 6, 5)
    e.add('potion', bag, 'lacet', 60)

    lg = math.tau * (R + 0.0085)
    mot = De.Dessin(lg, 0.040, 0.0, -0.020, 0.00035)
    signes = De.runes('sang.des.brumes.rends.moi.le.souffle', 0.0215, 0, 0, 0.62)
    lo, hi = min(q[:, 0].min() for q in signes), max(q[:, 0].max() for q in signes)
    for q in signes:
        mot.stroke(np.stack([(q[:, 0] - lo) / (hi - lo + 0.014) * lg + 0.006, q[:, 1]], 1), 0.0030)
    for y in (-0.0155, 0.0155):
        mot.stroke(np.array([(0, y), (lg, y)]), 0.0011)

    def runes_(t):
        c_, h = fer(t, *METAUX['noirci'], 5, 0.04, 0.5)
        y = t.P[:, 1] - F(c[1])
        s = t.V % lg
        return incruster(t, c_, h, mot.read(s, y), ((112, 108, 100), (196, 190, 176)), 6, worn=0.08)

    def corbeau_(t):
        c_, h = fer(t, (30, 30, 32), (86, 86, 88), 7, 0.03, 0.15)
        f = o[2] - t.P[:, 2]
        fil_ = L.pmap(lambda q: L.gnoise(q, 8), (t.P * np.array([420, 60, 260], F)).astype(F))
        c_ = c_ * (1 + 0.22 * fil_ * (f < 0.040))[:, None]
        bec = L.step(0.040, 0.050, f + 0.012 * bruit(t, 60, 2, 9))
        ar = poli(t, *METAUX['argent'], 10, (30, 28, 28), 0.45)[0]
        c_ = L.mix(c_, ar * 0.80, bec)
        c_ = L.mix(c_, (112, 112, 110), L.step(70, 300, t.C1) * 0.42)
        return c_ * (1 - 0.45 * L.step(-30, -170, t.C1))[:, None], h * 0.4
    e.recipes = {'verre_elixir': elixir(-0.262, -0.052, 11, haut=0.0), 'metal_runes': runes_, 'metal_noir': fer_noir(12, 0.05, 0.7, 0.85), 'metal_argent': metal('argent', 13), 'metal_corbeau': corbeau_,
                 'metal_plume': lambda t: (lambda c_, h: (L.mix(c_, (156, 152, 144), L.step(0.6, 0.95, t.E)) * (0.80 + 0.30 * np.sin(t.S * 1500 + np.abs(t.V - 0.012) * 900))[:, None], h))(*fer(t, (34, 34, 37), (98, 98, 102), 14, 0.02, 0.1)),
                 'plume_noire': plumage(15), 'perle_oeil': lambda t: (L.mix((34, 4, 6), (176, 26, 22), np.clip(0.45 + 0.9 * t.N[:, 1] + 0.3 * bruit(t, 200, 2, 16), 0, 1)), 0 * t.S)}
    e.cord('corde_grise', (46, 50, 56), (116, 120, 124))


def apothicaire(e):
    """Un flacon à huit pans : base et col crénelés de laiton, bouchon taillé, étiquette à la tour, sceau de cire et son ruban."""
    q8 = L.unit(np.array([math.sin(math.pi / 8), 0, -math.cos(math.pi / 8)]))      # un pan plein face
    prof = [(0.0004, -0.276), (0.104, -0.276), (0.124, -0.262), (0.152, -0.186), (0.152, -0.096), (0.118, -0.012), (0.056, 0.040), (0.0430, 0.062), (0.0410, 0.150), (0.0560, 0.158), (0.0560, 0.176), (0.0400, 0.180), (0.0004, 0.180)]
    bag = L.Kitbag()
    O.lathe(bag, 'verre_elixir', (0, 0, 0), Y, prof, 8, q8)
    e.add('potion', bag, 'verre', 12)
    bag = L.Kitbag()                                                        # le bouchon taillé
    O.lathe(bag, 'verre_bouchon', (0, 0, 0), Y, [(0.0300, 0.176), (0.0300, 0.192), (0.0560, 0.216), (0.0660, 0.240), (0.0480, 0.274), (0.0200, 0.292), (0.0004, 0.292)], 8, Z)
    e.add('potion', bag, 'bouchon', 12)

    bag = L.Kitbag()
    pan_ = lambda r: r / math.cos(math.pi / 8)
    r0, r1 = pan_(0.1175), pan_(0.1275)
    O.lathe(bag, 'metal_laiton', (0, 0, 0), Y, [(0.0004, -0.290), (r0 - 0.012, -0.290), (r0 + 0.001, -0.284), (r1, -0.246), (r1 - 0.006, -0.242), (r1 - 0.012, -0.252)], 8, q8)
    for k in range(8):                                                      # la base, crénelée vers le haut
        a = k * math.pi / 4
        d, s = np.array([math.sin(a), 0, -math.cos(a)]), np.array([math.cos(a), 0, math.sin(a)])
        for j in (-1, 1):
            CP.box(bag, 'metal_laiton', d * 0.1290 + s * 0.0270 * j - Y * 0.2360, (0.0130, 0.0125, 0.0042), (s, L.unit(Y + d * 0.30), L.unit(d - Y * 0.30)), 0.0015)
        rivet(bag, 'metal_laiton', d * (0.1228 + 0.0012) - Y * 0.2660, L.unit(d - Y * 0.24), 0.0072, 0.6, 8)
    # la couronne crénelée au pied du col
    O.lathe(bag, 'metal_laiton', (0, 0, 0), Y, [(0.052, 0.040), (0.0660, 0.034), (0.0720, 0.040), (0.0680, 0.050), (0.0640, 0.054), (0.0660, 0.084), (0.0600, 0.086), (0.0570, 0.060), (0.0440, 0.062)], 24, Z)
    for k in range(8):
        a = (k + 0.5) * math.pi / 4
        d, s = np.array([math.sin(a), 0, -math.cos(a)]), np.array([math.cos(a), 0, math.sin(a)])
        CP.box(bag, 'metal_laiton', d * 0.0634 + Y * 0.0935, (0.0125, 0.0115, 0.0040), (s, Y, d), 0.0014)
    O.lathe(bag, 'metal_laiton', (0, 0.112, 0), Y, [(0.0415, 0.0), (0.0480, 0.002), (0.0480, 0.010), (0.0415, 0.012)], 20, Z)
    O.lathe(bag, 'metal_laiton', (0, 0.180, 0), Y, [(0.0560, -0.004), (0.0590, -0.001), (0.0560, 0.004), (0.0300, 0.006)], 20, Z)
    e.add('potion', bag, 'laiton', 40)

    d0 = np.array([0, 0, -1.0])                                             # l'étiquette, sur le pan de devant
    b_ = 0.152 * math.cos(math.pi / 8)
    bag = L.Kitbag()
    n_ = 9
    y = np.linspace(-0.183, -0.099, 7)
    x = np.linspace(-0.0500, 0.0500, n_)
    rnd = np.random.default_rng(5)
    dents = lambda k: 0.0016 * rnd.uniform(-1, 1, k)
    G = np.array([[(xx + (dents(1)[0] if i in (0, n_ - 1) else 0), yy + (dents(1)[0] if j in (0, 6) else 0), -b_ - 0.0016 - (0.0040 if (i in (0, n_ - 1) and j in (0, 6)) else 0)) for i, xx in enumerate(x)] for j, yy in enumerate(y)])
    full = np.concatenate([G, (G + [0, 0, 0.0014])[:, ::-1]], 1)
    bag.grid('papier', full, y - y[0], np.concatenate([x - x[0], 0.10 + 0.002 + (x - x[0]), [0.21]]), closed=True, caps=True)
    e.add('potion', bag, 'etiquette', 60)

    # le ruban rouge et le sceau, pendus au col
    bag = L.Kitbag()
    t_ = np.linspace(0, math.tau, 26, endpoint=False)
    ring = np.stack([np.sin(t_), 0 * t_, -np.cos(t_)], 1)
    bande(bag, 'soie_ruban', np.vstack([ring, ring[:1]]) * [0.0440, 1, 0.0440] + Y * 0.132, np.vstack([ring, ring[:1]]), 0.0085, 0.0030)
    s = L.unit(np.array([0.70, 0, -0.72]))
    trav = np.cross(Y, s)
    for j, (l, w) in enumerate(((0.155, -0.010), (0.128, 0.022))):
        a = s * 0.046 + Y * 0.130
        pts = [a, a + s * 0.030 - Y * 0.014 + trav * w * 0.5, s * 0.088 + Y * 0.074 + trav * w, s * 0.118 + Y * 0.020 + trav * w * 1.3, s * 0.146 - Y * (l - 0.105) + trav * w * 1.6]
        pan(bag, 'soie_ruban', pts, [s + Y, s + Y * 0.6, s + Y * 0.5, s + Y * 0.5, s + Y * 0.2], 0.0115, 7 + j, 0.0030, 16, 5, 0.0022, 0.003)
    c = s * 0.128 + Y * 0.012
    nn = L.unit(s + Y * 0.45)
    O.lathe(bag, 'cire_sceau', c, nn, [(0.0004, -0.002), (0.0270, -0.002), (0.0310, 0.002), (0.0290, 0.0085), (0.0225, 0.0098), (0.0205, 0.0070), (0.0004, 0.0070)], 22, Y, wobble=lambda q, k: 1 + (0.075 * np.sin(3 * q + 0.6) + 0.05 * np.sin(5 * q + 2)) * (k in (1, 2, 3)))
    e.add('potion', bag, 'ruban', 60)

    tour = De.Dessin(0.12, 0.12, -0.06, -0.06, 0.0003)
    ici = lambda P, k=1.0, x0=0.0, y0=0.0: np.asarray(P, float) * k + [x0, y0]
    plan = [(-0.34, 0.0), (-0.235, 0.12), (-0.235, 0.62), (-0.32, 0.72), (-0.32, 0.98), (-0.20, 0.98), (-0.20, 0.87), (-0.075, 0.87), (-0.075, 0.98), (0.075, 0.98), (0.075, 0.87), (0.20, 0.87), (0.20, 0.98), (0.32, 0.98), (0.32, 0.72), (0.235, 0.62), (0.235, 0.12), (0.34, 0.0)]
    porte = np.vstack([[(-0.085, 0.0), (-0.085, 0.16)], De.arc(0, 0.16, 0.085, 180, 0, 12), [(0.085, 0.16), (0.085, 0.0)]])
    tour.area(ici(plan, 0.026, 0, -0.013)).area(ici(porte, 0.026, 0, -0.013), 0.0)
    page = De.Dessin(0.110, 0.092, -0.055, -0.046, 0.0002)                   # l'étiquette : cadre, cœur couronné d'une tour, trois lignes d'écriture
    for m, w in ((0.0035, 0.0012), (0.0060, 0.0006)):
        page.stroke(np.array([(-0.048 + m, -0.040 + m), (0.048 - m, -0.040 + m), (0.048 - m, 0.040 - m), (-0.048 + m, 0.040 - m)]), w, 1.0, True)
    a = np.linspace(0, math.tau, 80)
    coeur = np.stack([16 * np.sin(a) ** 3, 13 * np.cos(a) - 5 * np.cos(2 * a) - 2 * np.cos(3 * a) - np.cos(4 * a)], 1) * 0.00088 + [0, 0.0120]
    rouge = De.Dessin(0.110, 0.092, -0.055, -0.046, 0.0002).area(coeur).area(ici(plan, 0.0115, 0, 0.0055), 0.0)
    rnd = np.random.default_rng(9)
    for j, (yy, w) in enumerate(((-0.0095, 0.066), (-0.0175, 0.074), (-0.0255, 0.048))):
        x0 = -w / 2
        while x0 < w / 2 - 0.004:
            l = rnd.uniform(0.006, 0.013)
            u = np.linspace(0, 1, 14)
            page.stroke(np.stack([x0 + u * l, yy + 0.0012 * np.sin(u * l * 2600 + rnd.uniform(0, 6))], 1), 0.0008)
            x0 += l + 0.0028

    def papier(t):
        n, m = bruit(t, 30, 4, 21), bruit(t, 130, 2, 22)
        c_ = L.mix((166, 140, 96), (222, 204, 164), np.clip(0.60 + 0.42 * n + 0.12 * m, 0, 1))
        x, yy = t.P[:, 0], t.P[:, 1] + 0.141
        on = (t.N[:, 2] < -0.3)
        c_ = L.mix(c_, (52, 34, 24), page.read(-x, yy) * on * 0.85)
        c_ = L.mix(c_, (138, 24, 20), rouge.read(-x, yy) * on * 0.92)
        return L.mix(c_, (124, 88, 48), L.step(0.042, 0.051, np.maximum(np.abs(x), np.abs(yy) * 1.18) + 0.003 * n) * 0.55), (0.0002 * m).astype(F)

    def sceau(t):
        q = t.P - c.astype(F)
        u_ = L.unit(np.cross(Y, nn))
        v_ = np.cross(nn, u_)
        x, yy = q @ u_.astype(F), q @ v_.astype(F)
        m = tour.read(x, yy) * (np.hypot(x, yy) < 0.021)
        c_ = L.mix((70, 8, 10), (158, 28, 24), np.clip(0.52 + 0.4 * bruit(t, 60, 3, 23) + 0.45 * (t.N[:, 1] - 0.3), 0, 1))
        c_ = L.mix(c_, (204, 74, 56), m * 0.75)
        return c_ * (1 - 0.35 * t.D)[:, None], 0.0010 * m
    e.recipes = {'verre_elixir': elixir(-0.262, -0.030, 24, facettes=8, reflets=((-0.62, 0.06), (0.94, 0.05), (2.52, 0.06), (-2.2, 0.05)), haut=0.0), 'metal_laiton': metal('laiton', 25), 'papier': papier, 'cire_sceau': sceau,
                 'verre_bouchon': elixir(0.170, 0.171, 26, facettes=8, tour=math.pi / 8, vide=((92, 56, 54), (214, 168, 156)), reflets=()),
                 'soie_ruban': lambda t: (L.mix((84, 12, 14), (164, 34, 32), np.clip(0.5 + 0.35 * np.sin(t.V * 900) + 0.35 * bruit(t, 34, 3, 27), 0, 1)), 0 * t.S)}


def bouteille(e):
    """Une bouteille ventrue de verre de mer dans un filet : dent de cachalot gravée pour bouchon, anse de corde, coquillages."""
    prof = [(0.0004, -0.262), (0.070, -0.268), (0.104, -0.278), (0.128, -0.262), (0.150, -0.208), (0.156, -0.150), (0.142, -0.086), (0.102, -0.026), (0.062, 0.020), (0.0450, 0.062), (0.0400, 0.112), (0.0390, 0.160), (0.0530, 0.166), (0.0540, 0.186), (0.0400, 0.192)]
    P_ = np.array(prof[2:12])
    ray = lambda y: pchip(P_[:, 1], P_[:, 0], np.asarray(y, float))
    bag = L.Kitbag()
    O.lathe(bag, 'verre_elixir', (0, 0, 0), Y, prof, 28, Z, wobble=lambda t, k: 1 + 0.012 * np.sin(2 * t + k))
    e.add('potion', bag, 'verre', 60)

    bag = L.Kitbag()                                                        # le filet
    n, y0, y1 = 9, -0.262, 0.012
    pas = np.array([y0, -0.205, -0.140, -0.075, -0.024, y1])
    pt = lambda a, y, d=0.0036: np.array([math.sin(a) * (float(ray(y)) + d), y, -math.cos(a) * (float(ray(y)) + d)])
    for j in range(len(pas) - 1):
        for i in range(n):
            a = (i + 0.5 * (j % 2)) / n * math.tau
            for s in (-1, 1):
                b = a + s * math.pi / n
                L.tube(bag, 'corde', [pt(a + (b - a) * u, pas[j] + (pas[j + 1] - pas[j]) * u) for u in (0.0, 0.33, 0.67, 1.0)], 0.0036, 4, ref=K.CORD)
            K.ball(bag, 'corde', pt(a, pas[j], 0.0052), 0.0072, pt(a, pas[j]) - pt(a, pas[j], 0.0), 4, 6, 0.8)
    t_ = np.linspace(0, math.tau, 26, endpoint=False)
    rond = lambda y, r: np.stack([np.sin(t_) * r, 0 * t_ + y, -np.cos(t_) * r], 1)
    for y, d, r in ((-0.270, 0.004, 0.0075), (0.018, 0.0050, 0.0062), (0.030, 0.0050, 0.0062)):
        K.closed_tube(bag, 'corde', rond(y, float(ray(max(y, -0.262))) + d), r, 6, Y, ref=K.CORD)
    for j in range(5):
        K.closed_tube(bag, 'corde', rond(0.086 + 0.0100 * j, 0.0465), 0.0055, 5, Y, ref=K.CORD)
    for s in (-1, 1):                                                       # l'anse, du col au ventre
        L.tube(bag, 'corde', [(-0.046, 0.112, 0.006 * s), (-0.100, 0.136, 0.007 * s), (-0.152, 0.092, 0.007 * s), (-0.164, 0.010, 0.006 * s), (-0.140, -0.050, 0.005 * s)], 0.0066, 6, n=22, ref=K.CORD)
    anse = L.spline([(-0.046, 0.112, 0), (-0.100, 0.136, 0), (-0.152, 0.092, 0), (-0.164, 0.010, 0), (-0.140, -0.050, 0)], 40)
    for i in (11, 13, 21, 23, 31, 33):                                      # des tours serrés, en travers
        w = np.cross(L.unit(anse[i + 1] - anse[i - 1]), Z)
        K.closed_tube(bag, 'corde', [anse[i] + w * math.cos(b) * 0.0096 + Z * math.sin(b) * 0.0165 for b in np.linspace(0, math.tau, 12, endpoint=False)], 0.0034, 5, None, ref=K.CORD)
    noeud(bag, 'corde', (0.030, 0.104, -0.040), (0.6, 0, -0.8), (0.8, 0, 0.6), 0.0048, 0.026, (0.072, 0.090))
    e.add('potion', bag, 'filet', 70)

    bag = L.Kitbag()                                                        # la dent de cachalot
    line = L.spline([(0, 0.176, 0), (0, 0.215, 0.0), (0.004, 0.262, -0.006), (0.020, 0.306, -0.016), (0.044, 0.332, -0.026)], 14)
    L.tube(bag, 'ivoire_dent', line, pchip([0, 0.12, 0.35, 0.7, 0.92, 1.0], [0.0345, 0.0395, 0.0385, 0.0270, 0.0110, 0.0010], np.linspace(0, 1, 14)), 14, flat=0.86, up=Z)
    e.add('potion', bag, 'dent', 60)
    bag = L.Kitbag()                                                        # ce qui pend : une coquille, une bille, un bout de bois de mer
    a0 = np.array([0.036, 0.094, -0.042])
    for k, (p, l) in enumerate(((np.array([0.082, 0.006, -0.112]), 0.0), (np.array([0.118, -0.026, -0.092]), 1.0))):
        L.tube(bag, 'corde', [a0, a0 + (p - a0) * 0.5 + [0.008, 0.012, -0.012], p + Y * 0.020], 0.0030, 5, n=9, ref=K.CORD)
    flotteur(bag, np.array([0.121, -0.030, -0.095]), 0.0230, Y, 6, 0.0022, 5)
    c = np.array([0.083, 0.024, -0.116])
    n1 = L.unit(np.array([0.60, 0.10, -0.78]))
    u_ = L.unit(np.cross(Y, n1))
    us, ws = np.linspace(-1, 1, 17), np.array([0.04, 0.30, 0.65, 0.90, 1.0])
    def coque(u, w, d):
        cote = 0.5 + 0.5 * np.cos(u * math.pi * 8)
        r = 0.058 * w * (1 - 0.14 * u * u + 0.05 * cote * w)
        return c + u_ * math.sin(u * 0.95) * r * 0.95 - Y * math.cos(u * 0.95) * r + n1 * (0.0125 * math.sin(w * math.pi * 0.62) * (1 - 0.4 * u * u) + 0.0026 * (cote - 0.5) * w + d)
    A = np.array([[coque(u, w, 0.0016) for u in us] for w in ws])
    B_ = np.array([[coque(u, w, -0.0016) for u in us] for w in ws[::-1]])
    bag.grid('coquillage', np.concatenate([A, B_])[:, ::-1], np.concatenate([ws, 2.0 - ws[::-1] + 0.001]), (us + 1) / 2)
    K.ball(bag, 'coquillage', c + Y * 0.004 + n1 * 0.003, 0.0088, n1, 5, 8, 0.8)
    e.add('potion', bag, 'pendants', 60)
    e.swatches['verre_flotteur'] = VERRE_MARIN()
    e.cord('corde', (88, 72, 48), (182, 156, 116))

    d = De.Dessin(0.26, 0.13, -0.13, 0.180, 0.0003)                          # gravé dans la dent : une baleine, des vagues, une étoile
    bal = De.curve([(-0.046, 0.232), (-0.040, 0.250), (-0.016, 0.260), (0.012, 0.256), (0.030, 0.244), (0.042, 0.246), (0.052, 0.262), (0.050, 0.246), (0.060, 0.238), (0.044, 0.236), (0.026, 0.232), (0.0, 0.222), (-0.026, 0.222)], 90, True)
    d.stroke(bal, 0.0014, 1.0, True)
    for k in range(5):
        d.stroke(np.array([(-0.040 + 0.010 * k, 0.2275), (-0.030 + 0.010 * k, 0.2300)]), 0.0009)
    d.disk(-0.030, 0.240, 0.0016)
    for k in range(3):
        d.stroke(De.curve([(-0.034, 0.262), (-0.040 - 0.004 * k, 0.272 + 0.003 * k), (-0.050 + 0.010 * k, 0.281)], 16), 0.0010)
    x = np.linspace(-0.125, 0.125, 400)
    for k in range(3):
        d.stroke(np.stack([x, 0.206 + 0.0062 * k + 0.0022 * np.sin(x * 260 + k * 2)], 1), 0.0010)

    def dent(t):
        c_, h = os_vieux(41, 1, 0.20, 1.08)(t)
        ang = np.arctan2(t.P[:, 0], -t.P[:, 2]) * 0.0390
        m = d.read(-ang + 0.010, t.P[:, 1])
        c_ = L.mix(c_, (116, 88, 56), L.step(0.215, 0.190, t.P[:, 1]) * 0.45)
        return graver(t, c_, h, m, (34, 30, 34), 0.0003, 0.85)

    def coquillage(t):
        w = np.where(t.S < 1.0, t.S, 2.001 - t.S)
        cote = 0.5 + 0.5 * np.cos((t.V * 2 - 1) * math.pi * 8)
        c_ = L.mix((146, 84, 62), (224, 190, 156), np.clip(0.30 + 0.55 * cote + 0.35 * np.sin(w * 22) * 0.5 + 0.3 * bruit(t, 60, 2, 42), 0, 1))
        return c_ * (1 - 0.3 * t.D)[:, None], 0 * w

    base = elixir(-0.255, -0.046, 43, vide=((34, 70, 64), (110, 158, 142)), haut=0.0)

    def verre_(t):                                                          # le verre vert se voit au bord du fond, à l'épaule et au col
        c_, h = base(t)
        fond = L.step(-0.248, -0.262, t.P[:, 1])
        c_ = L.mix(c_, L.mix((18, 40, 34), (60, 98, 84), np.clip(0.5 + 0.6 * bruit(t, 40, 3, 44), 0, 1)), fond * 0.85)
        return L.mix(c_, (196, 200, 184), L.step(0.50, 0.75, bruit(t, 22, 4, 45) + 0.25 * bruit(t, 150, 2, 46)) * 0.35), h
    e.recipes = {'verre_elixir': verre_, 'ivoire_dent': dent, 'coquillage': coquillage}


CHOIX = {'numero': 78, 'element': 'La potion de vie', 'image': 1024, 'choix': {
    1: {'titre': 'La fiole du corbeau', 'texte': "verre rond cerclé de fer noir aux runes d'argent, trois serres, un corbeau d'acier pour bouchon", 'fait': corbeau_fiole},
    2: {'titre': "Le flacon de l'apothicaire", 'texte': "huit pans taillés, laiton crénelé, étiquette au cœur, ruban et sceau de cire à la tour", 'fait': apothicaire},
    3: {'titre': 'La bouteille à la mer', 'texte': "verre de mer dans un filet, dent de cachalot gravée pour bouchon, anse de corde, coquillage", 'fait': bouteille}}}

VUES = {'jeu': {'sol': 'potion'}, 'groupe': [('r0_0', 0.5), ('r0_2', 0.5)], 'rangs': [
    (560, [{'pose': 'debout', 'turn': [10, -22, 0], 'marge': 1.10}, {'pose': 'debout', 'turn': [10, 150, 0], 'marge': 1.10}, {'sol': True, 'piece': 'potion', 'large': 0.9}])]}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
