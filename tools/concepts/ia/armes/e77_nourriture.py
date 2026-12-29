"""77. La nourriture posée au sol : le jambon fumé, la planche du bourg, les harengs séchés.
python e77_nourriture.py <dossier> [choix] [brouillon]   (pièce : nourriture, environ 0,45 x 0,50 x 0,30 m, son milieu à l'origine)"""
from butin import *  # noqa: F401,F403


def genievre(bag, foot, way, up, long, seed=1, aiguille='aiguille', baie='baie', bois='rameau', n=13, baies=6):
    """Un brin de genévrier : rameau, aiguilles en étages, baies bleues."""
    rnd = np.random.default_rng(seed)
    w, u = L.unit(np.asarray(way, float)), np.asarray(up, float)
    u = L.unit(u - w * (u @ w))
    s = np.cross(w, u)
    o = np.asarray(foot, float)
    line = L.spline([o, o + w * long * 0.5 + u * long * 0.05, o + w * long + u * long * 0.02], n + 2)
    L.tube(bag, bois, line, np.linspace(0.0040, 0.0016, n + 2), 5)
    for k in range(1, n + 2):
        for j in range(3):
            a = k * 1.1 + j * math.tau / 3 + rnd.uniform(-0.25, 0.25)
            d = L.unit(w * 0.75 + s * math.cos(a) + u * math.sin(a))
            K.leaf(bag, aiguille, line[k], d, w, long * rnd.uniform(0.17, 0.24), long * 0.045, 0.15, rnd, 0.05)
    for j in range(baies):
        k = 2 + (j * 5) % (n - 2)
        a = j * 2.4
        K.ball(bag, baie, line[k] + (s * math.cos(a) + u * abs(math.sin(a))) * 0.012, 0.0085, w, 5, 8)


def jambon(e):
    """Un jambon fumé à l'os, sa couenne quadrillée, pendu à une corde grise ; un brin de genièvre."""
    axe = [np.array(p, float) for p in ((-0.155, -0.150, -0.035), (-0.085, -0.080, -0.010), (0.000, 0.000, 0.0), (0.070, 0.080, 0.004), (0.118, 0.142, 0.006))]
    g = volume((-0.33, -0.32, -0.21), (0.21, 0.25, 0.19), 0.0044)
    g.path(axe, [0.118, 0.142, 0.128, 0.082, 0.047], 0.02, 30, flat=((0.3, -0.3, 1.0), 0.86))
    g.ell((-0.090, -0.120, 0.010), (0.150, 0.110, 0.115), 0.05, (0, 0, 0.75))
    plein = g.copy()
    n0 = L.unit(np.array([-0.62, -0.36, -0.70]))                            # la coupe, tournée vers l'avant
    p0 = np.array([-0.128, -0.132, -0.040])
    g.shape(lambda X_, Y_, Z_: (p0[0] - X_) * n0[0] + (p0[1] - Y_) * n0[1] + (p0[2] - Z_) * n0[2] + 0.012, [a[0] for a in g.ax], [a[-1] for a in g.ax], 0.010, 'cut')
    fil_ = L.spline(axe, 60)
    dirs = L.unit(np.gradient(fil_, axis=0))
    s_ = L.arc_length(fil_)
    ref = np.array([0.3, -0.3, 1.0])

    def repere(P):
        """Le long de l'os (m), et le tour (m) à la couenne."""
        P = np.asarray(P, float)
        i = cKDTree(fil_).query(P, workers=-1)[1]
        d = P - fil_[i]
        a = dirs[i]
        u = ref - a * (a @ ref)[:, None]
        u /= np.linalg.norm(u, axis=1, keepdims=True)
        v = np.cross(a, u)
        s = s_[i] + (d * a).sum(1)
        return s.astype(F), (np.arctan2((d * v).sum(1), (d * u).sum(1)) * 0.120).astype(F)

    def quadrille(P):
        s, v = repere(P)
        n = 0.004 * L.gnoise(np.asarray(P, F) * 18, 3)
        a, b = (s + v + n) / 0.040, (s - v - n) / 0.040
        return np.minimum(np.abs(a - np.round(a)), np.abs(b - np.round(b))) * 0.040, s, v

    def incise(P, N):
        d, s, _ = quadrille(P)
        peau = L.step(-0.010, 0.006, plein.value(P) + 0.004) * L.step(0.330, 0.250, s)
        return (-0.0062 * np.exp(-((d / 0.0044) ** 2)) * peau + 0.0016 * L.fbm(P, 16, 3, 4)).astype(F)
    g.push(incise)
    e.put('nourriture', g.object('jambon', 'viande', 2500))

    os__ = volume((0.05, 0.07, -0.05), (0.27, 0.30, 0.06), 0.0026)          # l'os et ses deux têtes
    os__.path([(0.085, 0.102, 0.004), (0.140, 0.166, 0.006), (0.186, 0.220, 0.006)], [0.0235, 0.0185, 0.0205], 0.01, 16)
    for s in (-1, 1):
        os__.ell(np.array([0.198, 0.232, 0.006]) + np.array([0.76, -0.65, 0]) * 0.0165 * s, (0.0220, 0.0220, 0.0215), 0.010)
    os__.push(lambda P, N: (0.0010 * L.fbm(P, 40, 3, 6)).astype(F))
    e.put('nourriture', os__.object('os', 'os_jambon', 420))

    w = L.unit(np.array([0.62, 0.785, 0.0]))                                # la corde, au creux du jarret
    c = np.array([0.112, 0.134, 0.006])
    bag = L.Kitbag()
    for k in range(4):
        q = c + w * (-0.013 + 0.0100 * k)
        r = float(np.interp(k, [0, 3], [0.0515, 0.0440]))
        a_, u_, v_ = O.basis(w + np.array([0, 0, 0.10 * (-1) ** k]), Z)
        t = np.linspace(0, math.tau, 26, endpoint=False)
        K.closed_tube(bag, 'corde_grise', q + (np.cos(t)[:, None] * u_ * 0.93 + np.sin(t)[:, None] * v_) * r, 0.0056, 6, w, ref=K.CORD)
    side = np.array([w[1], -w[0], 0.0])
    n1 = c - side * 0.046 + w * 0.010
    noeud(bag, 'corde_grise', n1 - Z * 0.012, -side * 0.8 - Z * 0.7, w, 0.0056, 0.030, (0.085, 0.066))
    L.tube(bag, 'corde_grise', [n1, n1 + w * 0.050 - side * 0.040, n1 + w * 0.128 - side * 0.056, n1 + w * 0.165 - side * 0.010, n1 + w * 0.120 + side * 0.012, n1 + w * 0.046 - side * 0.010, n1 + w * 0.004], 0.0056, 6, n=34, ref=K.CORD)
    e.add('nourriture', bag, 'corde', 70)
    bag = L.Kitbag()                                                        # clous de girofle au croisement des entailles
    pts = []
    for i in range(-3, 9):
        for j in range(-9, 10):
            s, v = (i + j) * 0.020 + 0.110, (i - j) * 0.020
            if not (0.075 < s < 0.235 and abs(v) < 0.36) or (i + j) % 2:
                continue
            k = int(np.argmin(np.abs(s_ - s)))
            a = dirs[k]
            u = L.unit(ref - a * (a @ ref))
            q = v / 0.120
            o = u * math.cos(q) + np.cross(a, u) * math.sin(q)
            p = g.cast(fil_[k] + o * 0.30, -o)
            if p is not None and (p - p0) @ n0 < -0.022:
                pts.append((p, o))
    for p, o in pts[::2]:
        K.ball(bag, 'girofle', p + o * 0.001, 0.0062, o, 4, 7, 0.9)
    foot = c - w * 0.034 - side * 0.046 - Z * 0.026
    genievre(bag, foot, -w * 0.9 - side * 0.35 - Z * 0.55, -side - Z, 0.150, 5)
    genievre(bag, foot + side * 0.018 - Z * 0.010, -w * 0.75 + side * 0.10 - Z * 0.75, -Z, 0.122, 8, n=10, baies=4)
    e.add('nourriture', bag, 'genievre', 60)

    def viande(t):
        P = t.P
        creux = -plein.value(P)                                             # profondeur sous la couenne
        coupe = L.step(-0.006, -0.001, (P - p0.astype(F)) @ n0.astype(F) - 0.012 + 0.004) * L.step(0.0015, 0.0045, creux)
        d, s, v = quadrille(P)
        a, m, f = bruit(t, 9, 3, 11), bruit(t, 34, 3, 12), bruit(t, 130, 2, 13)
        net = L.step(0.330, 0.240, s)                                       # les entailles s'effacent vers le jarret
        dore = np.clip(0.40 + 0.38 * a + 0.20 * m + (0.30 * L.step(0.004, 0.018, d) - 0.10) * net - 0.10 * L.step(0.20, 0.34, s), 0, 1)
        c = L.mix((58, 24, 12), (164, 84, 34), dore)
        c = L.mix(c, (196, 126, 62), L.step(0.62, 0.98, dore + 0.25 * m) * 0.55)
        c = L.mix(c, (34, 15, 10), np.exp(-((d / 0.0036) ** 2)) * 0.85 * net)
        c = L.mix(c, (190, 132, 84), np.exp(-(((d - 0.0062) / 0.0022) ** 2)) * 0.45 * net)
        c = L.mix(c, (44, 20, 14), L.step(0.45, 0.80, m + 0.5 * f) * 0.5)
        # la coupe : couenne, gras, chair rose marbrée, os
        axe0 = fil_[4]
        q = P - axe0.astype(F)
        q = q - (q @ n0.astype(F))[:, None] * n0.astype(F)
        ro = np.linalg.norm(q - np.array([0.012, -0.004, 0.0], F), axis=1) + 0.002 * m
        chair = L.mix((128, 44, 38), (184, 92, 78), np.clip(0.48 + 0.42 * a + 0.32 * m, 0, 1))
        veine = np.abs(bruit(t, 17, 3, 14) + 0.25 * m)
        chair = L.mix(chair, (214, 172, 146), L.step(0.055, 0.015, veine) * 0.75)
        for x0, y0, r0 in ((0.055, 0.030, 0.048), (-0.050, 0.030, 0.042)):   # les muscles, séparés par un filet de gras
            u1 = L.unit(np.cross(n0, Y))
            v1 = np.cross(n0, u1)
            rr = np.hypot(q @ u1.astype(F) - x0, q @ v1.astype(F) - y0)
            chair = L.mix(chair, (216, 178, 152), np.exp(-(((rr - r0 - 0.006 * m) / 0.0022) ** 2)) * 0.8)
        gras = L.step(0.0205, 0.0150, creux + 0.0045 * m)
        chair = L.mix(chair, L.mix((196, 160, 126), (226, 204, 172), np.clip(0.5 + 0.6 * m, 0, 1)), gras)
        chair = L.mix(chair, (120, 66, 34), L.step(0.0070, 0.0035, creux) * 0.8)
        chair = L.mix(chair, (206, 188, 152), L.step(0.0215, 0.0195, ro))
        chair = L.mix(chair, (126, 62, 48), L.step(0.0125, 0.0105, ro))
        c = L.mix(c, chair, coupe)
        return c * (1 - 0.25 * t.D)[:, None], (0.0004 * m * (1 - coupe) + 0.0003 * f * coupe).astype(F)
    e.recipes = {'viande': viande, 'os_jambon': os_vieux(15, 1, 0.25, 1.02), 'girofle': lambda t: (L.mix((26, 16, 12), (70, 44, 30), np.clip(0.5 + 0.6 * bruit(t, 150, 2, 16), 0, 1)), 0 * t.S),
                 'baie': lambda t: (L.mix((26, 32, 52), (84, 96, 126), np.clip(0.42 + 0.6 * bruit(t, 90, 2, 17) + 0.3 * t.N[:, 1], 0, 1)), 0 * t.S), 'rameau': lambda t: (L.mix((58, 42, 30), (112, 84, 58), np.clip(0.5 + 0.6 * bruit(t, 120, 2, 18), 0, 1)), 0 * t.S),
                 'aiguille': lambda t: (L.mix((26, 44, 32), (88, 112, 78), np.clip(0.35 + 0.5 * t.S + 0.3 * bruit(t, 60, 2, 19) - 0.4 * (np.abs(t.V - 0.5) < 0.12), 0, 1)), 0 * t.S)}
    e.cord('corde_grise', (46, 50, 56), (116, 120, 124))


def planche(e):
    """Une planche à la tour gravée : pain de ménage, coin de fromage à la cire rouge, saucisson, pomme, linge à carreaux."""
    haut = -0.150                                                           # le dessus de la planche
    a = np.linspace(0, math.tau, 60, endpoint=False)
    pw = lambda v, p: np.sign(v) * np.abs(v) ** (2 / p)
    pourtour = np.stack([pw(np.cos(a), 5.0) * 0.232 - 0.030, pw(np.sin(a), 5.0) * 0.140 + 0.010], 1)
    poignee = [(0.196, 0.044), (0.226, 0.040), (0.262, 0.046), (0.284, 0.032), (0.290, 0.010), (0.284, -0.012), (0.262, -0.026), (0.226, -0.020), (0.196, -0.024)]
    i0 = [k for k in range(60) if not (pourtour[k, 0] > 0.190 and -0.030 < pourtour[k, 1] < 0.050)]
    haut_ = [pourtour[k] for k in i0 if pourtour[k, 1] >= 0.010]
    bas_ = [pourtour[k] for k in i0 if pourtour[k, 1] < 0.010]
    contour = np.array(sorted(haut_, key=lambda p: math.atan2(p[1] - 0.010, p[0] + 0.030)) + sorted(bas_, key=lambda p: math.atan2(p[1] - 0.010, p[0] + 0.030) % math.tau) + poignee[::-1])
    bag = L.Kitbag()
    tole(bag, 'bois_planche', contour, lambda x, y: 0.0135 - 0.0060 * L.step(0.010, 0.0, bord(np.stack([x, y], 1), contour)), (0, haut - 0.0135, 0), (X, Z, Y), (De.arc(0.262, 0.010, 0.0105, 0, 360, 14)[:-1],), 0.03, 0.012)
    e.add('nourriture', bag, 'planche', 40)
    bag = L.Kitbag()                                                        # le linge à carreaux, sous le pain, qui retombe devant
    pts = [(-0.085, haut + 0.004, 0.118), (-0.082, haut + 0.005, 0.040), (-0.076, haut + 0.005, -0.060), (-0.070, haut + 0.005, -0.122), (-0.066, haut - 0.008, -0.142), (-0.064, haut - 0.052, -0.146), (-0.060, haut - 0.102, -0.150)]
    nrm = [(0, 1, 0), (0, 1, 0), (0, 1, 0), (0, 1, -0.25), (0, 0.6, -1), (0, 0.05, -1), (0, 0, -1)]
    pan(bag, 'lin_carreaux', pts, nrm, 0.128, 4, 0.0075, 26, 13, 0.0032, 0.004)
    e.add('nourriture', bag, 'linge', 60)

    g = volume((-0.27, haut - 0.02, -0.15), (0.09, 0.09, 0.17), 0.0040)     # le pain
    c = np.array([-0.092, haut + 0.058, 0.010])
    g.ell(c, (0.148, 0.098, 0.112), 0.01, (0, 0.18, 0))
    g.ell(c + [0, -0.022, 0], (0.156, 0.070, 0.118), 0.03, (0, 0.18, 0))
    g.shape(lambda X_, Y_, Z_: Y_ - (haut + 0.007), [q[0] for q in g.ax], [q[-1] for q in g.ax], 0.010, 'cut')
    entailles = []
    for k, x in enumerate((-0.062, 0.000, 0.062)):
        p = [c + np.array([x - 0.034, 0.2, 0.072]), c + np.array([x + 0.004, 0.2, 0.0]), c + np.array([x + 0.030, 0.2, -0.076])]
        line = L.spline(p, 16)
        line = np.array([g.cast(q, (0, -1.0, 0)) for q in line])
        entailles.append(line)
        g.stroke(line, 0.0170, 0.0165, 0.0085, 0.55, wobble=0.004, seed=k)
    g.push(lambda P, N: (0.0022 * L.fbm(P, 14, 4, 21) + 0.0008 * L.gnoise(P * 95, 22)).astype(F))
    e.put('nourriture', g.object('pain', 'pain', 1700))
    trous = [cKDTree(L.spline(q, 80)) for q in entailles]

    f = volume((0.02, haut - 0.01, -0.13), (0.21, 0.0, 0.14), 0.0030)       # le fromage : un coin de meule, la cire sur l'arrondi
    o = np.array([0.052, haut + 0.044, -0.098])
    R, a0, a1 = 0.180, 0.16, 1.16
    n_a, n_b = np.array([math.sin(a0), -math.cos(a0)]), np.array([-math.sin(a1), math.cos(a1)])

    def coin(X_, Y_, Z_):
        x, z = X_ - o[0], Z_ - o[2]
        rr = np.sqrt(x * x + z * z)
        d1, d2 = x * n_a[0] + z * n_a[1], x * n_b[0] + z * n_b[1]
        m = np.maximum(np.maximum(rr - R, np.abs(Y_ - o[1]) - 0.043), np.maximum(d1, d2) + 0 * Y_)
        return m
    f.shape(coin, [q[0] for q in f.ax], [q[-1] for q in f.ax], 0.001)
    f.d = f.d - 0.0025
    rnd = np.random.default_rng(3)
    for k in range(11):                                                     # les yeux du fromage, sur les deux coupes
        q, y = rnd.uniform(0.035, R - 0.022), rnd.uniform(-0.030, 0.030)
        a_ = a0 if k % 2 else a1
        d_ = np.array([math.cos(a_), 0, math.sin(a_)])
        s = rnd.uniform(0.0065, 0.0125)
        f.ell(o + d_ * q + [0, y, 0], (s, s * 0.85, s), 0.002, op='cut')
    for k in range(4):
        q, a_ = rnd.uniform(0.05, R - 0.03), rnd.uniform(a0 + 0.2, a1 - 0.2)
        s = rnd.uniform(0.006, 0.011)
        f.ell(o + np.array([math.cos(a_) * q, 0.044, math.sin(a_) * q]), (s, s * 0.7, s), 0.002, op='cut')
    e.put('nourriture', f.object('fromage', 'fromage', 900))

    bag = L.Kitbag()                                                        # le saucisson, couché derrière, appuyé au pain ; deux rondelles
    line = L.spline([(0.014, haut + 0.034, 0.112), (0.070, haut + 0.044, 0.106), (0.140, haut + 0.038, 0.092), (0.196, haut + 0.030, 0.066)], 22)
    u = np.linspace(0, 1, 22)
    L.tube(bag, 'saucisson', line, 0.0310 * np.clip(np.sin(np.clip(u, 0.012, 0.988) * math.pi), 0, 1) ** 0.24, 12, up=Y)
    for q, s in ((line[0], -1), (line[-1], 1)):
        w_ = L.unit(line[-1] - line[-4]) if s > 0 else L.unit(line[0] - line[3])
        L.tube(bag, 'ficelle', [q - w_ * 0.002, q + w_ * 0.010, q + w_ * 0.022 + Y * 0.006], [0.0060, 0.0036, 0.0050], 6)
    for k in (5, 10, 15):
        t_ = L.unit(line[k + 1] - line[k - 1])
        K.closed_tube(bag, 'ficelle', De_cercle(line[k], t_, 0.0318), 0.0018, 4, None)
    e.add('nourriture', bag, 'saucisson', 60)
    bag = L.Kitbag()
    for k, (x, z, tilt) in enumerate(((0.030, -0.106, 0.10), (0.000, -0.094, 0.42))):
        ax = L.unit([0.25 * k, 1.0, -tilt])
        O.lathe(bag, 'rondelle', (x, haut + 0.006 + 0.007 * k, z), ax, [(0.0004, 0.0), (0.0285, 0.0), (0.0300, 0.0014), (0.0300, 0.0056), (0.0285, 0.0070), (0.0004, 0.0070)], 14)
    e.add('nourriture', bag, 'rondelles', 40)

    p = np.array([0.196, haut + 0.032, -0.092])                             # la pomme
    bag = L.Kitbag()
    O.lathe(bag, 'pomme', p - Y * 0.034, L.unit([0.12, 1, -0.16]), [(0.0004, 0.008), (0.010, 0.003), (0.022, 0.0025), (0.0330, 0.014), (0.0375, 0.032), (0.0350, 0.050), (0.0250, 0.0615), (0.0120, 0.0625), (0.0050, 0.0560), (0.0004, 0.0530)], 16, wobble=lambda t, k: 1 + 0.022 * np.cos(5 * t) * (k in (1, 2, 6, 7)))
    top = p + L.unit([0.12, 1, -0.16]) * 0.022
    L.tube(bag, 'queue', [top - Y * 0.002, top + [0.004, 0.014, 0.0], top + [0.012, 0.026, -0.003]], [0.0018, 0.0016, 0.0024], 5)
    K.leaf(bag, 'feuille', top + [0.004, 0.013, 0], (0.8, 0.35, -0.5), (0, 1, 0.2), 0.040, 0.022, 0.2, np.random.default_rng(1), 0.1)
    e.add('nourriture', bag, 'pomme', 60)

    d = De.Dessin(0.60, 0.40, -0.30, -0.20, 0.0005)                          # la tour, marquée au fer sur la poignée
    ici = lambda P: np.asarray(P, float)[:, ::-1] * [0.060, 0.060] + [0.198, 0.010]
    d.area(ici([(-0.34, 0.0), (-0.235, 0.14), (-0.235, 0.62), (-0.32, 0.72), (-0.32, 0.98), (-0.20, 0.98), (-0.20, 0.87), (-0.075, 0.87), (-0.075, 0.98), (0.075, 0.98), (0.075, 0.87), (0.20, 0.87), (0.20, 0.98), (0.32, 0.98), (0.32, 0.72), (0.235, 0.62), (0.235, 0.14), (0.34, 0.0)]))

    def bois(t):
        c_, h = frene(t, (88, 58, 36), (160, 116, 74), 31, axis=0, rings=70, crack=0.4)
        k = np.floor((t.P[:, 2] + 0.2) / 0.094)
        c_ = c_ * (1 + 0.16 * (L.gnoise(np.stack([k * 3.3, 0 * k, 0 * k], 1).astype(F), 32)))[:, None]
        z = ((t.P[:, 2] + 0.2) / 0.094) % 1
        c_ = L.mix(c_, (40, 26, 18), L.step(0.022, 0.008, np.minimum(z, 1 - z)) * 0.8)
        m = d.read(t.P[:, 0], t.P[:, 2]) * (np.abs(t.N[:, 1]) > 0.8)
        c_ = L.mix(c_, (40, 24, 18), m * 0.8)
        cut = L.step(0.55, 0.72, L.pmap(lambda q: L.gnoise(q, 33), np.stack([t.P[:, 0] * 420 + t.P[:, 2] * 160, t.P[:, 2] * 24 - t.P[:, 0] * 30, 0 * t.S], 1).astype(F))) * (np.abs(t.N[:, 1]) > 0.8)
        return L.mix(c_, (186, 146, 100), cut * 0.45), h - 0.0004 * m

    def carreaux(t):
        c_, h = Mt.cloth(t, (206, 196, 170), (176, 164, 136), 'toile', 0.0040, wear=0.4, dirt=0.12, seed=34)
        v = np.where(t.V > 0.2575, 0.515 - t.V, t.V)
        for q in (t.S, v):
            x = np.abs((q / 0.0360) % 1 - 0.5)
            c_ = L.mix(c_, c_ * np.asarray((0.72, 0.24, 0.20), F), L.step(0.27, 0.23, x) * 0.80)
        d_ = np.minimum(v, 0.256 - v)
        return L.mix(c_, (120, 32, 28), L.step(0.0085, 0.0065, np.abs(d_ - 0.010)) * 0.0), h

    def pain(t):
        a_, m, k = bruit(t, 11, 4, 35), bruit(t, 46, 3, 36), bruit(t, 190, 2, 37)
        up = np.clip((t.P[:, 1] - haut) / 0.15, 0, 1)
        q = np.minimum.reduce([tr.query(t.P, workers=-1)[0] for tr in trous]).astype(F)
        croute = L.mix((74, 36, 16), (176, 106, 50), np.clip(0.30 + 0.45 * a_ + 0.25 * m + 0.38 * (1 - up), 0, 1))
        croute = L.mix(croute, (54, 26, 14), L.step(0.35, 0.75, up + 0.5 * a_ - 0.2) * 0.45)
        mie = L.mix((176, 132, 80), (222, 190, 138), np.clip(0.5 + 0.5 * m + 0.4 * k, 0, 1))
        c_ = L.mix(croute, mie, L.step(0.0135, 0.0095, q + 0.003 * m))
        c_ = L.mix(c_, (48, 24, 12), np.exp(-(((q - 0.0145 + 0.003 * m) / 0.0026) ** 2)) * 0.75)
        farine = L.step(0.18, 0.60, bruit(t, 17, 3, 38) + 0.35 * k + 0.25 * t.N[:, 1] - 0.10) * L.step(0.012, 0.020, q)
        c_ = L.mix(c_, (226, 212, 184), farine * 0.55)
        c_ = L.mix(c_, (62, 34, 20), L.step(0.022, 0.006, t.P[:, 1] - haut) * 0.6)
        return c_, (0.0005 * m + 0.0003 * k).astype(F)

    def fromage(t):
        x, z = t.P[:, 0] - F(o[0]), t.P[:, 2] - F(o[2])
        rr = np.hypot(x, z)
        a_, m = bruit(t, 18, 3, 39), bruit(t, 80, 2, 40)
        pate = L.mix((184, 136, 56), (226, 188, 98), np.clip(0.55 + 0.4 * a_ + 0.12 * m + 0.012 * np.clip(t.C1, -60, 40), 0, 1))
        pate = pate * (0.62 + 0.38 * L.step(0.55, 0.95, t.O))[:, None]
        cire = L.mix((92, 20, 16), (160, 44, 34), np.clip(0.5 + 0.5 * a_ + 0.3 * m, 0, 1))
        return L.mix(pate, cire, L.step(R - 0.0035, R - 0.0015, rr)), (0.0003 * m).astype(F)

    def saucisson(t):
        a_, m = bruit(t, 22, 3, 41), bruit(t, 90, 3, 42)
        c_ = L.mix((62, 22, 18), (120, 54, 42), np.clip(0.45 + 0.5 * a_ + 0.2 * m, 0, 1))
        c_ = L.mix(c_, (190, 176, 154), L.step(0.05, 0.55, bruit(t, 34, 4, 43) + 0.2 * m) * 0.60)
        return c_, (0.0012 * L.pmap(lambda q: L.ridges(q, 1.0, 2, 44), (t.P * np.array([30, 80, 80], F)).astype(F))).astype(F)

    def rondelle(t):
        m = bruit(t, 60, 2, 45)
        d_, _, k = L.pmap(lambda q: L.cells(q, 190, 46), t.P)
        c_ = L.mix((112, 34, 28), (166, 66, 50), np.clip(0.5 + 0.6 * m, 0, 1))
        c_ = L.mix(c_, (218, 184, 158), L.step(0.34, 0.24, d_) * (k > 0.42))
        dos = np.abs(t.N[:, 1]) < 0.6
        return L.mix(c_, (176, 158, 134), dos * 0.75), 0 * m

    def pomme(t):
        q = (t.P - p.astype(F)) / 0.0375
        a_ = np.arctan2(q[:, 0], q[:, 2])
        m, k = bruit(t, 30, 3, 47), bruit(t, 260, 1, 48)
        raies = L.pmap(lambda q_: L.gnoise(q_, 49), np.stack([np.cos(a_) * 7, np.sin(a_) * 7, q[:, 1] * 0.9], 1).astype(F))
        c_ = L.mix((166, 116, 44), (138, 22, 18), np.clip(0.86 + 0.50 * raies + 0.3 * m + 0.20 * np.cos(a_ + 0.6), 0, 1))
        c_ = L.mix(c_, (216, 186, 120), L.step(0.62, 0.70, k) * 0.5)
        c_ = L.mix(c_, (112, 108, 48), L.step(0.36, 0.12, np.hypot(q[:, 0], q[:, 2])) * (q[:, 1] > 0) * 0.8)
        return L.mix(c_, (240, 214, 196), np.exp(-(((a_ + 2.5) / 0.30) ** 2 + ((q[:, 1] - 0.45) / 0.20) ** 2)) * 0.65), 0 * m
    e.recipes = {'bois_planche': bois, 'lin_carreaux': carreaux, 'pain': pain, 'fromage': fromage, 'saucisson': saucisson, 'rondelle': rondelle, 'pomme': pomme,
                 'ficelle': lambda t: (L.mix((96, 78, 52), (180, 156, 114), np.clip(0.5 + 0.5 * np.sin((t.S + t.V) * 2600), 0, 1)), 0 * t.S), 'queue': lambda t: (L.mix((54, 38, 24), (108, 80, 50), np.clip(0.5 + 0.6 * bruit(t, 200, 2, 50), 0, 1)), 0 * t.S),
                 'feuille': lambda t: (L.mix(L.mix((34, 58, 26), (96, 124, 58), np.clip(0.5 + 0.5 * bruit(t, 70, 2, 51), 0, 1)), (150, 164, 96), L.step(0.08, 0.02, np.abs(t.V - 0.5))), 0 * t.S)}


def De_cercle(c, axe, r, n=18):
    a = L.unit(np.asarray(axe, float))
    _, u, w = O.basis(a)
    return np.array([np.asarray(c, float) + (u * math.cos(q) + w * math.sin(q)) * r for q in np.arange(n) / n * math.tau])


def harengs(e):
    """Trois harengs fumés pendus par la queue à une barre d'os de baleine ; corde, varech, perle de verre."""
    haut = 0.196
    lieux = ((-0.128, 0.012, 0.050, 0.94), (0.004, -0.026, -0.030, 1.06), (0.134, 0.014, -0.075, 0.97))       # x, z, penche, taille
    long = 0.375
    g = volume((-0.245, -0.285, -0.105), (0.245, 0.235, 0.085), 0.0031)
    axes = []
    for x, z, tilt, k in lieux:
        w = L.unit(np.array([tilt, -1.0, -0.02]))                           # de la queue vers la tête
        q = np.array([x, haut - 0.030, z])
        u = L.unit(np.cross(Z, w))                                          # du ventre vers le dos
        axes.append((q, w, u, k))
        pts = [q + w * long * k * s + u * d * k for s, d in ((0.0, 0.0), (0.10, 0.0), (0.30, -0.004), (0.52, -0.007), (0.72, -0.004), (0.88, 0.0), (0.985, -0.003))]
        g.path(pts, np.array([0.0120, 0.0150, 0.0350, 0.0520, 0.0500, 0.0360, 0.0110]) * k, 0.012, 26, flat=((0, 0, 1), 0.50))
        for s in (-1, 1):
            c = q + w * long * k * 0.785
            arc_ = np.array([c + u * 0.040 * math.cos(b) * k + w * (0.012 - 0.030 * math.sin(b)) * k + Z * s * 0.0245 * k for b in np.linspace(0.25, math.pi - 0.25, 12)])
            g.stroke(g.settle(arc_), 0.0066, 0.0046, 0.0024, 0.4)           # l'ouïe
            m_ = q + w * long * k * 0.965
            g.stroke(g.settle(np.array([m_ + w * 0.012 * k - u * 0.004 * k + Z * s * 0.004, m_ - w * 0.014 * k - u * 0.012 * k + Z * s * 0.012])), 0.0040, 0.0038, 0.0, 0.2)
            g.lumps([(q + w * long * k * 0.895 + u * 0.0085 * k + Z * s * 0.0150 * k, 0.0120 * k, -0.0030)])
    g.push(lambda P, N: (0.0009 * L.fbm(P, 24, 3, 3)).astype(F))
    corps = g.object('poissons', 'poisson', 2600, keep_largest=False)
    e.put('nourriture', corps)
    bag = L.Kitbag()
    for q, w, u, k in axes:
        def nageoire(pied, bout, normal=Z, n=5, ep=0.0022):
            pied, bout = np.asarray(pied, float), np.asarray(bout, float)
            a_, b_ = L.spline(pied, n), L.spline(bout, n)
            K.fin(bag, 'nageoire', 'nageoire_os', a_, b_, normal, 0.13, ep, 0.0, 0.0016, 4, 0.0, 3, 0.5, 2)      # les rayons sont peints
        p = lambda s, d, z_=0.0: q + w * long * k * s + u * d * k + Z * z_ * k
        nageoire([p(0.030, 0.008), p(0.022, 0.0), p(0.030, -0.008)], [p(-0.140, 0.062), p(-0.060, 0.0), p(-0.140, -0.062)], n=9)        # la queue
        nageoire([p(0.44, 0.040), p(0.53, 0.044), p(0.62, 0.043)], [p(0.36, 0.066), p(0.46, 0.078), p(0.60, 0.080)], n=6)                # le dos
        nageoire([p(0.24, -0.026), p(0.31, -0.036), p(0.38, -0.045)], [p(0.19, -0.044), p(0.26, -0.058), p(0.36, -0.064)], n=5)          # le ventre
        for s in (-1, 1):
            a_ = p(0.735, -0.022, s * 0.0225)
            nageoire([a_, a_ + u * 0.012 * k], [a_ - w * 0.052 * k - u * 0.014 * k + Z * s * 0.020, a_ - w * 0.062 * k + u * 0.012 * k + Z * s * 0.017], Z * s, n=4)
            o_ = p(0.895, 0.0085, s * 0.0118)
            K.ball(bag, 'oeil', o_, 0.0072 * k, Z * s, 5, 10, 0.75)
    e.add('nourriture', bag, 'nageoires', 60, ('nageoire',))

    bag = L.Kitbag()                                                        # la barre d'os et ses deux têtes
    x_ = np.array([-0.226, -0.221, -0.208, -0.196, -0.12, 0.0, 0.12, 0.196, 0.208, 0.221, 0.226])
    J.section(bag, 'os_barre', [(x, haut + 0.012 + 0.010 * (x / 0.2) ** 2, 0) for x in x_], np.array([0.004, 0.015, 0.0195, 0.0130, 0.0125, 0.0145, 0.0125, 0.0130, 0.0195, 0.015, 0.004]), np.array([0.004, 0.014, 0.0180, 0.0120, 0.0115, 0.0130, 0.0115, 0.0120, 0.0180, 0.014, 0.004]), Y, 9)
    e.add('nourriture', bag, 'barre', 50)
    bag = L.Kitbag()                                                        # chaque queue y est nouée
    for (q, w, u, k), dx in zip(axes, (0.0, 0.0, 0.0)):
        for j in range(3):
            K.closed_tube(bag, 'corde', De_cercle(q + w * (0.006 + 0.0078 * j), w + X * 0.12 * (-1) ** j, 0.0148 * k, 14), 0.0040, 5, None, ref=K.CORD)
        top = np.array([q[0], haut + 0.012, 0.0])
        for j in (-1, 1):
            K.closed_tube(bag, 'corde', De_cercle(top + X * 0.0056 * j, X + Z * 0.15 * j, 0.0175, 14), 0.0040, 5, None, ref=K.CORD)
        for s in (-1, 1):
            L.tube(bag, 'corde', [q + w * 0.008 + X * s * 0.012 + Z * 0.004 * s, (q + top) / 2 + X * s * 0.010 + [0, 0.004, 0], top + X * s * 0.0075 - Y * 0.012], 0.0040, 5, n=7, ref=K.CORD)
    for s in (-1, 1):                                                       # l'anse
        for j in range(3):
            K.closed_tube(bag, 'corde', De_cercle((s * (0.176 - 0.0095 * j), haut + 0.0195, 0), X, 0.0185, 14), 0.0050, 6, None, ref=K.CORD)
    L.tube(bag, 'corde', [(-0.168, haut + 0.036, 0), (-0.125, haut + 0.078, 0.004), (-0.045, haut + 0.112, 0), (0.045, haut + 0.112, 0), (0.125, haut + 0.078, -0.004), (0.168, haut + 0.036, 0)], 0.0056, 6, n=34, ref=K.CORD)
    noeud(bag, 'corde', (0.0, haut + 0.117, -0.004), (0, 0.4, -1), X, 0.0052, 0.028, (0.060, 0.048))
    e.add('nourriture', bag, 'cordes', 70)
    bag = L.Kitbag()                                                        # un ruban de varech et une bille de verre au bout de la barre
    pts = [(0.186, haut + 0.028, -0.010), (0.200, haut + 0.004, -0.028), (0.206, haut - 0.060, -0.020), (0.200, haut - 0.130, -0.012), (0.212, haut - 0.200, -0.020)]
    pan(bag, 'algue', pts, [(0.2, 1, -1), (0.3, 0.3, -1), (0.2, 0, -1), (0.1, 0, -1), (0.4, 0, -1)], 0.0170, 6, 0.0065, 20, 5, 0.0026)
    pan(bag, 'algue', [(0.180, haut + 0.026, 0.012), (0.190, haut - 0.004, 0.026), (0.186, haut - 0.060, 0.030), (0.176, haut - 0.118, 0.026)], [(0.2, 1, 1), (0.1, 0.2, 1), (0, 0, 1), (0, 0, 1)], 0.0145, 7, 0.0060, 16, 5, 0.0026)
    L.tube(bag, 'corde', [(-0.176, haut + 0.002, -0.004), (-0.190, haut - 0.022, -0.012), (-0.198, haut - 0.052, -0.012)], 0.0034, 5, n=8, ref=K.CORD)
    flotteur(bag, np.array([-0.199, haut - 0.078, -0.012]), 0.0265, Y, 6, 0.0025, 5)
    e.add('nourriture', bag, 'varech', 60)
    e.swatches['verre_flotteur'] = VERRE_MARIN()
    e.cord('corde', (88, 72, 48), (182, 156, 116))

    qq = np.array([a_[0] for a_ in axes])

    def poisson(t):
        i = np.argmin(np.abs(t.P[:, :1] - (qq[:, 0].astype(F) + (haut - 0.030 - t.P[:, 1:2]) * np.array([L_[2] for L_ in lieux], F))), 1)
        s, d = np.empty(len(t), F), np.empty(len(t), F)
        for j, (q, w, u, k) in enumerate(axes):
            on = i == j
            r_ = t.P[on] - q.astype(F)
            s[on], d[on] = r_ @ w.astype(F) / (long * k), r_ @ u.astype(F) / (0.052 * k)
        a_, m = bruit(t, 16, 3, 61), bruit(t, 70, 2, 62)
        c = L.mix((150, 104, 52), (196, 156, 92), np.clip(0.55 + 0.4 * a_ + 0.2 * m, 0, 1))      # le flanc, doré par la fumée
        c = L.mix(c, (30, 36, 38), L.step(0.10, 0.62, d + 0.14 * a_) * 0.94)
        c = L.mix(c, (206, 184, 140), L.step(-0.35, -0.80, d + 0.10 * a_) * 0.80)
        gx, gy = s * long / 0.0112, d * 0.052 / 0.0092                       # les écailles, en rangs décalés
        row = np.floor(gx)
        ex, ey = gx - row, gy + 0.5 * (row % 2)
        ey = ey - np.floor(ey) - 0.5
        ar = np.hypot(ex - 0.10, ey * 1.25)
        ec = L.step(0.62, 0.50, ar)
        corps_ = L.step(0.055, 0.10, s) * L.step(0.745, 0.715, s + 0.03 * d * d)
        c = c * (1 - 0.34 * np.exp(-(((ar - 0.62) / 0.11) ** 2)) * corps_ + 0.12 * (ec - 0.5) * corps_)[:, None]
        c = L.mix(c, (226, 206, 156), L.step(0.34, 0.10, np.hypot(ex - 0.35, ey)) * corps_ * L.step(0.55, 0.05, d) * 0.40)
        c = L.mix(c, (70, 56, 40), np.exp(-(((d - 0.10) / 0.035) ** 2)) * corps_ * 0.35)
        tete = L.step(0.735, 0.765, s + 0.03 * d * d)
        c = L.mix(c, L.mix((92, 68, 42), (190, 152, 92), np.clip(0.5 + 0.5 * a_ - 0.45 * d + 0.3 * m, 0, 1)), tete * 0.8)
        c = L.mix(c, (46, 30, 22), L.step(-20, -110, t.C1) * 0.7)
        c = L.mix(c, (112, 48, 30), L.step(0.30, 0.70, bruit(t, 26, 3, 63) + 0.3 * m) * 0.30)
        return c, (0.0006 * ec * corps_ + 0.0002 * m).astype(F)

    def algue(t):
        m = bruit(t, 34, 3, 64)
        v = np.minimum(t.V % 0.036, 0.034) / 0.034
        c = L.mix((28, 34, 20), (84, 86, 42), np.clip(0.45 + 0.5 * m + 0.45 * np.abs(v - 0.5), 0, 1))
        return c, (0.0006 * m).astype(F)
    e.recipes = {'poisson': poisson, 'algue': algue, 'os_barre': os_vieux(65, 0, 0.35),
                 'nageoire': lambda t: (L.mix((58, 46, 34), (164, 128, 78), np.clip(0.42 + 0.42 * np.cos(t.V * math.tau * 4) + 0.30 * t.S - 0.12 + 0.2 * bruit(t, 90, 2, 66), 0, 1)), 0 * t.S)}

    def oeil(t):
        i = np.argmin(np.linalg.norm(t.P[:, None] - np.array([[q + w * long * k * 0.895 + u * 0.0085 * k + Z * s * 0.0118 * k for s in (-1, 1)] for q, w, u, k in axes]).reshape(-1, 3).astype(F)[None], axis=2), 1)
        c0 = np.array([[q + w * long * k * 0.895 + u * 0.0085 * k for s in (-1, 1)] for q, w, u, k in axes]).reshape(-1, 3).astype(F)[i]
        r_ = np.hypot(t.P[:, 0] - c0[:, 0], t.P[:, 1] - c0[:, 1]) / 0.0072
        c = L.mix((16, 14, 14), (188, 158, 92), L.step(0.50, 0.60, r_))
        c = L.mix(c, (52, 38, 28), L.step(0.86, 0.96, r_))
        return L.mix(c, (232, 228, 214), L.step(0.24, 0.14, np.hypot(t.P[:, 0] - c0[:, 0] + 0.0020, t.P[:, 1] - c0[:, 1] - 0.0024) / 0.0072)), 0 * r_
    e.recipes['oeil'] = oeil


CHOIX = {'numero': 77, 'element': 'La nourriture', 'image': 1024, 'choix': {
    1: {'titre': 'Le jambon fumé', 'texte': "couenne quadrillée et clous de girofle, coupe rose et son os, corde grise, brins de genièvre", 'fait': jambon},
    2: {'titre': 'La planche du bourg', 'texte': "pain de ménage, coin de fromage à la cire rouge, saucisson, pomme, linge à carreaux", 'fait': planche},
    3: {'titre': 'Les harengs fumés', 'texte': "trois poissons dorés pendus à une barre d'os de baleine, corde, varech et bille de verre", 'fait': harengs}}}

VUES = {'jeu': {'sol': 'food'}, 'groupe': [('r0_0', 0.5), ('r0_2', 0.5)], 'rangs': [
    (560, [{'pose': 'debout', 'turn': [16, -16, 0], 'marge': 1.10}, {'pose': 'debout', 'turn': [16, 205, 0], 'marge': 1.10}, {'sol': True, 'piece': 'nourriture', 'large': 0.9}])]}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
