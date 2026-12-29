"""64. Le bouclier de bois : le rond aux corbeaux, la targe du guet, l'œil de la barque.
python e64_bouclier_bois.py <dossier> [choix] [brouillon]   (debout, la face vers -z ; vu de face, la droite est -x ;
le fond reste au-dessus de z = -0,06 pour que le jeu puisse y peindre un blason, ce qui dépasse est un ornement à part)"""
from forge import *  # noqa: F401,F403


def planches(e, piece, mat, contour, coupes, dos_, demi=0.0055, jeu=0.0010, pace=0.062, step=0.030, seed=1, bascule=0.0):
    """Des planches debout, chacune un peu décalée, bombées ensemble par dos_(x, y)."""
    rnd = np.random.default_rng(seed)
    bag = L.Kitbag()
    for k, q in enumerate(tranches(contour, coupes)):
        c = q.mean(0)
        one = L.Kitbag()
        q = c + (q - c) * [1 - jeu / max(np.ptp(q[:, 0]) / 2, 1e-3), 1.0]
        tole(one, mat, q, lambda x, y: 0 * x + demi, (0, 0, float(rnd.uniform(-1, 1)) * 0.0012), (X, Y, Z), (), pace, step, seed=seed + k)
        if bascule:
            a = float(rnd.uniform(-1, 1)) * bascule
            for v in one.parts[mat][0]:
                v[:, :2] = (v[:, :2] - c) @ np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]]) + c
        bomber(one, dos_)
        for m, (vs, fs, us, gs) in one.parts.items():
            bag.add(m, np.concatenate(vs), fs, np.concatenate(us), np.concatenate(gs))
    e.add(piece, bag, 'planches', 30)


def corbeaux(e):
    """Huit planches de tilleul peintes : deux corbeaux tournent autour d'une bosse de fer tressée d'argent."""
    R = 0.344
    f = lambda x, y: -0.034 + 0.026 * (x * x + y * y) / R ** 2
    a = np.arange(56) / 56 * math.tau
    rond = np.stack([np.cos(a), np.sin(a)], 1) * R
    coupes = np.array([-0.36, -0.255, -0.172, -0.082, 0.004, 0.090, 0.176, 0.262, 0.36])
    planches(e, 'bouclier', 'bois_planche', rond, coupes, f)
    dos = lambda x, y: f(x, y) + 0.0058
    bag = L.Kitbag()
    # l'orle : une bande de cuir cru pliée sur le bord, cousue, tenue par six agrafes de fer
    n = 60
    b = np.arange(n) / n * math.tau
    prof = [(-0.0230, -0.0072), (-0.0040, -0.0086), (0.0042, -0.0060), (0.0052, 0.0000), (0.0042, 0.0062), (-0.0040, 0.0088), (-0.0210, 0.0074)]
    zr = float(f(R, 0))
    rows = np.stack([np.stack([np.cos(b) * (R + dr), np.sin(b) * (R + dr), 0 * b + zr + dz], 1) for dr, dz in prof], 1)
    rows = np.concatenate([rows, rows[:1]])
    bag.grid('cuir_orle', rows, np.linspace(0, math.tau * R, n + 1), np.array([0, 0.019, 0.028, 0.034, 0.040, 0.049, 0.068, 0.100]), closed=True)
    e.add('bouclier', bag, 'orle', 70)
    bag = L.Kitbag()
    for k in range(6):
        t0 = math.tau * (k + 0.5) / 6
        u, v = np.array([math.cos(t0), math.sin(t0), 0]), np.array([-math.sin(t0), math.cos(t0), 0])
        line = [u * (R - 0.040) + Z * (zr - 0.0076), u * (R - 0.006) + Z * (zr - 0.0100), u * (R + 0.0066) + Z * (zr - 0.0050), u * (R + 0.0074) + Z * zr, u * (R + 0.0066) + Z * (zr + 0.0060), u * (R - 0.006) + Z * (zr + 0.0108), u * (R - 0.036) + Z * (zr + 0.0088)]
        bande(bag, 'metal_agrafe', line, [-Z, -Z, L.unit(u - Z), u, L.unit(u + Z), Z, Z], [0.0060, 0.0110, 0.0120, 0.0120, 0.0120, 0.0110, 0.0060], 0.0024)
        rivet(bag, 'metal_agrafe', u * (R - 0.022) + Z * (zr - 0.0096), -Z, 0.0050, 0.6, 7)
    z0 = float(f(0.09, 0)) - 0.0050
    O.lathe(bag, 'metal_bosse', (0, 0, z0), -Z, [(0.1060, 0.0), (0.1050, 0.0036), (0.0800, 0.0046), (0.0740, 0.0100), (0.0720, 0.0240), (0.0620, 0.0420), (0.0430, 0.0560), (0.0200, 0.0630), (0.0150, 0.0640), (0.0150, 0.0700), (0.0120, 0.0740), (0.0004, 0.0760)], 30, Y)
    for k in range(8):
        t0 = math.tau * (k + 0.5) / 8
        rivet(bag, 'metal_argent', (math.cos(t0) * 0.0925, math.sin(t0) * 0.0925, z0 - 0.0036), -Z, 0.0056, 0.65, 8)
    e.add('bouclier', bag, 'fer', 34)
    bag = L.Kitbag()
    for y0 in (-0.170, 0.185):                                              # deux traverses à l'envers
        w = math.sqrt(R * R - y0 * y0) - 0.045
        xs = np.linspace(-w, w, 7)
        J.section(bag, 'bois_traverse', [(x, y0, float(dos(x, y0)) + 0.0070) for x in xs], 0.0180, 0.0080, Z, 8, power=4)
        for x in np.linspace(-w * 0.86, w * 0.86, 6):
            rivet(bag, 'metal_agrafe', (x, y0, float(dos(x, y0)) + 0.0145), Z, 0.0046, 0.6, 6)
    e.add('bouclier', bag, 'envers', 40)
    enarmes(e, 'bouclier', 'cuir_enarme', 'metal_agrafe', lambda x, y: float(f(x, y)) + 0.0055)

    # la peinture : u vers la droite de qui regarde
    d = De.Dessin(0.72, 0.72, step=0.0004)
    for q in (0, 1):
        def ici(P, q=q):
            P = np.asarray(P, float)
            t0 = math.pi * q + (P[:, 0] - 0.45) * 0.470 / 0.215 + 0.35
            r_ = 0.216 + P[:, 1] * np.where(P[:, 1] > 0, 0.215, 0.250)
            return np.stack([np.cos(t0) * r_, np.sin(t0) * r_], 1)
        De.corbeau(d, ici, 2.1)
    anneau_ = De.Dessin(math.tau * 0.0925 + 0.04, 0.03, -0.02, -0.015, 0.0002)
    lg = math.tau * 0.0925
    anneau_.knot([p_ + [lg / 2, 0] for p_ in De.plait(lg, 0.0150, 28, 2, 2)], 0.0028, 0.0009)
    entaille = De.Dessin(0.72, 0.72, step=0.0005)
    for x0, y0, x1, y1 in ((0.262, 0.150, 0.318, 0.110), (0.205, 0.250, 0.232, 0.205), (-0.285, -0.120, -0.225, -0.170), (0.030, -0.300, 0.075, -0.265), (-0.115, 0.245, -0.070, 0.300)):
        q = np.linspace(0, 1, 12)
        entaille.stroke(np.stack([x0 + (x1 - x0) * q, y0 + (y1 - y0) * q], 1), 0.0060 * np.sin(q * math.pi) + 0.0004)

    def planche_(t):
        x, y = t.P[:, 0], t.P[:, 1]
        bois, h = frene(t, (120, 94, 66), (178, 148, 108), 3, axis=1, rings=190, crack=0.5)
        k = np.searchsorted(coupes, x)
        bois = bois * (1 + 0.09 * np.sin(k * 4.1))[:, None]
        joint = L.step(0.010, 0.0, np.min(np.abs(x[:, None] - coupes[None].astype(F)), 1))
        face = t.N[:, 2] < -0.5
        r_ = np.hypot(x, y)
        u = -x
        fond = L.mix((52, 66, 84), (44, 54, 70), np.clip(0.5 + bruit(t, 6, 3, 4), 0, 1))
        c = L.mix(fond, (122, 60, 44), np.maximum(L.step(0.0085, 0.0079, np.abs(r_ - 0.3060)), L.step(0.0060, 0.0054, np.abs(r_ - 0.1180))))
        c = L.mix(c, (214, 204, 180), np.maximum(L.step(0.0020, 0.0014, np.abs(r_ - 0.2930)), L.step(0.0020, 0.0014, np.abs(r_ - 0.1290))))
        c = L.mix(c, (216, 206, 184), d.read(u, y))
        c, use = peint(t, bois, c, 5, 0.27, joint)
        m = entaille.read(u, y)
        c = L.mix(c, (196, 162, 116), L.step(0.05, 0.5, m) * 0.9)
        c = L.mix(c, (58, 40, 28), L.step(0.75, 0.98, m) * 0.9)
        c = c * (1 - 0.6 * L.step(0.0035, 0.0010, np.min(np.abs(x[:, None] - coupes[None].astype(F)), 1)))[:, None]
        return np.where(face[:, None], c, bois * 0.82), h - 0.0016 * m * face

    def bosse(t):
        c, h = fer(t, (56, 60, 70), (122, 128, 140), 7, 0.10, 0.8)
        x, y = -t.P[:, 0], t.P[:, 1]
        r_ = np.hypot(x, y)
        m = anneau_.read((np.arctan2(y, x) / math.tau % 1) * lg, r_ - 0.0925) * L.step(-0.6, -0.8, t.N[:, 2])
        for r0 in (0.0835, 0.1015):
            m = np.maximum(m, L.step(0.0011, 0.0006, np.abs(r_ - r0)))
        a_ = np.arctan2(y, x)
        rais = L.step(0.10, 0.04, np.abs(((a_ + 1.3 * r_ / 0.07) / math.tau * 3 % 1) - 0.5) * 1.0 * r_ / 0.07) * (r_ < 0.066) * (r_ > 0.018)   # trois virgules d'argent
        m = np.maximum(m, rais)
        return incruster(t, c, h, m, ARGENT, 8, worn=0.2)

    def orle(t):
        c, h = cuir(t, (116, 92, 64), (178, 150, 112), 9)
        pas = np.abs(((t.S / 0.0150) % 1) - 0.5) * 0.0150
        for v0 in (0.0050, 0.0640):
            m = L.step(0.0013, 0.0008, np.abs(t.V - v0)) * L.step(0.0052, 0.0046, pas)
            c = L.mix(c, (72, 52, 36), m)
        return c, h
    e.recipes = {'bois_planche': planche_, 'cuir_orle': orle, 'metal_bosse': bosse, 'metal_agrafe': lambda t: fer(t, (58, 60, 68), (128, 132, 142), 10, 0.18), 'metal_argent': lambda t: poli(t, *ARGENT, 11, (44, 44, 50), 0.3),
                 'bois_traverse': lambda t: frene(t, (92, 70, 48), (150, 122, 88), 12, axis=0, rings=200, crack=0.5), 'cuir_enarme': lambda t: cuir(t, (46, 54, 70), (88, 100, 122), 13)}
    e.fine = {'bois_planche': 1.0, 'cuir_orle': 0.8, 'bois_traverse': 0.5, 'cuir_enarme': 0.7, 'metal_bosse': 1.3}


def targe(e):
    """Une targe de joute, creusée d'une encoche pour la lance : la tour d'or devant un soleil levant."""
    haut = De.curve([(-0.292, 0.392), (-0.150, 0.372), (0.020, 0.372), (0.160, 0.390)], 14)
    coche = np.array([0.232, 0.272])
    enc = np.stack([coche[0] + 0.082 * np.cos(np.radians(np.linspace(140, 308, 12))), coche[1] + 0.082 * np.sin(np.radians(np.linspace(140, 308, 12)))], 1)
    droite = De.curve([(0.306, 0.190), (0.300, 0.040), (0.292, -0.130), (0.246, -0.290), (0.130, -0.392), (0.0, -0.440)], 22)
    gauche = De.curve([(0.0, -0.440), (-0.130, -0.392), (-0.246, -0.290), (-0.296, -0.130), (-0.306, 0.060), (-0.300, 0.240), (-0.292, 0.392)], 28)
    contour = np.vstack([haut[:-1], [(0.1600, 0.3700)], enc, droite, gauche[1:-1]])

    def f(x, y):
        z = -0.044 + 0.62 * x * x - 0.0085 * np.exp(-(np.abs(x) / 0.020) ** 1.4)
        return z - 0.0110 * np.clip((y - 0.20) / 0.19, 0, 1) ** 1.6 + 0.010 * np.clip((-y - 0.22) / 0.22, 0, 1) ** 1.6
    bag = L.Kitbag()
    tole(bag, 'bois_targe', contour, lambda x, y: 0 * x + 0.0065, (0, 0, 0), (X, Y, Z), (), 0.056, 0.028, rails=[np.stack([0 * np.linspace(-0.40, 0.36, 14), np.linspace(-0.40, 0.36, 14)], 1)])
    bomber(bag, f)
    e.add('bouclier', bag, 'targe', 24)
    # l'orle doré : un jonc qui suit le bord
    ligne = De.even(contour, 0.0230)
    P_ = np.stack([ligne[:, 0], ligne[:, 1], f(ligne[:, 0], ligne[:, 1])], 1)
    T_ = L.unit(np.roll(P_, -1, 0) - np.roll(P_, 1, 0))
    out = L.unit(np.cross(T_, Z))
    c_ = ligne.mean(0)
    out *= np.where((out[:, :2] * (ligne - c_)).sum(1) < 0, -1, 1)[:, None]
    prof = [(-0.0150, -0.0082), (0.0010, -0.0108), (0.0068, -0.0050), (0.0068, 0.0050), (0.0010, 0.0108), (-0.0130, 0.0082)]
    rows = np.stack([P_ + out * a_ + Z * b_ for a_, b_ in prof], 1)
    rows = np.concatenate([rows, rows[:1]])
    s = np.append(L.arc_length(P_), L.arc_length(np.vstack([P_, P_[:1]]))[-1])
    bag = L.Kitbag()
    bag.grid('cuir_orle', rows, s, np.array([0, 0.016, 0.026, 0.036, 0.046, 0.062, 0.090]), closed=True)
    e.add('bouclier', bag, 'orle', 60)
    bag = L.Kitbag()
    inn = decale(contour, 0.0290, c_, 0.0)
    pts = De.even(inn, 0.0640)
    for q in pts:
        rivet(bag, 'metal_clou', (q[0], q[1], float(f(q[0], q[1])) - 0.0066), -Z, 0.0070, 0.62, 6)
    e.add('bouclier', bag, 'clous', 60)
    enarmes(e, 'bouclier', 'cuir_enarme', 'metal_clou', lambda x, y: float(f(x, y)) + 0.0065)
    # l'envers : un coussin de feutre piqué
    bag = L.Kitbag()
    co = np.stack([-0.0 + 0.150 * np.cos(np.arange(28) / 28 * math.tau), 0.150 * np.sin(np.arange(28) / 28 * math.tau)], 1)
    co = np.sign(co) * np.abs(co / 0.150) ** 0.62 * [0.150, 0.170]
    tole(bag, 'laine_coussin', co, lambda x, y: 0.0012 + 0.0110 * np.clip(bord(np.stack([x, y], 1), co) / 0.030, 0, 1) ** 0.6 * (0.62 + 0.38 * np.abs(np.sin((x + y) / 0.050 * math.pi) * np.sin((x - y) / 0.050 * math.pi)) ** 0.5), (0, 0, 0.0085), (X, Y, Z), (), 0.030, 0.024)
    bomber(bag, f)
    e.add('bouclier', bag, 'coussin', 60)

    d = De.Dessin(0.66, 0.88, step=0.0004)                                  # la tour
    tx, ty = 0.0, -0.105
    ici = lambda P: np.asarray(P, float) * 0.30 + [tx, ty]
    d.area(ici([(-0.34, 0.0), (-0.30, 0.10), (-0.265, 0.14), (-0.235, 0.62), (-0.32, 0.72), (-0.32, 0.98), (-0.20, 0.98), (-0.20, 0.87), (-0.075, 0.87), (-0.075, 0.98), (0.075, 0.98), (0.075, 0.87), (0.20, 0.87), (0.20, 0.98), (0.32, 0.98), (0.32, 0.72), (0.235, 0.62), (0.265, 0.14), (0.30, 0.10), (0.34, 0.0)]))
    trait = De.Dessin(0.66, 0.88, step=0.0004)
    for y0 in (0.10, 0.62, 0.72):
        w = 0.30 if y0 == 0.10 else (0.235 if y0 == 0.62 else 0.32)
        trait.stroke(ici([(-w, y0), (0, y0), (w, y0)]), 0.0032)
    porte = np.vstack([[(-0.085, 0.0), (-0.085, 0.16)], De.arc(0, 0.16, 0.085, 180, 0, 16), [(0.085, 0.16), (0.085, 0.0)]])
    trait.area(ici(porte))
    for x0, y0 in ((-0.11, 0.44), (0.11, 0.44)):
        trait.area(ici(np.vstack([[(x0 - 0.024, y0 - 0.07), (x0 - 0.024, y0)], De.arc(x0, y0, 0.024, 180, 0, 10), [(x0 + 0.024, y0 - 0.07)]])))
    rnd = np.random.default_rng(5)
    for j in range(13):                                                     # quelques joints de pierre
        yy = 0.15 + 0.036 * j
        for x0 in rnd.uniform(-0.20, 0.20, 2):
            if not (abs(x0) < 0.12 and yy < 0.28) and not (abs(abs(x0) - 0.11) < 0.06 and 0.34 < yy < 0.50):
                trait.stroke(ici([(x0 - 0.035, yy), (x0 + 0.035, yy)]), 0.0016)
    soleil = De.Dessin(0.66, 0.88, step=0.0005)
    s0 = np.array([0.0, 0.062])
    for k in range(24):                                                     # rais droits et rais ondés
        a_ = math.tau * k / 24
        u_, v_ = np.array([math.cos(a_), math.sin(a_)]), np.array([-math.sin(a_), math.cos(a_)])
        if k % 2:
            soleil.area(np.array([s0 + u_ * 0.138 + v_ * 0.0135, s0 + u_ * 0.236, s0 + u_ * 0.138 - v_ * 0.0135]))
        else:
            q = np.linspace(0, 1, 26)
            soleil.stroke(s0 + u_ * (0.134 + 0.124 * q)[:, None] + v_ * (0.0085 * np.sin(q * math.tau * 1.5))[:, None], 0.0150 * (1 - q) + 0.0012)
    soleil.disk(*s0, 0.128)
    dents = De.Dessin(0.66, 0.88, step=0.0005)                              # la douve : des vagues en rangs, une volute à chaque crête
    creux = De.Dessin(0.66, 0.88, step=0.0005)
    for k in range(7):
        y0 = -0.126 - 0.043 * k
        for j in range(-5, 6):
            x0 = 0.074 * (j + 0.5 * (k % 2))
            dents.stroke(De.curve([(x0 - 0.037, y0 - 0.0080), (x0 - 0.016, y0 - 0.0040), (x0 + 0.002, y0 + 0.0110), (x0 + 0.018, y0 + 0.0130), (x0 + 0.024, y0 + 0.0030), (x0 + 0.015, y0 - 0.0010), (x0 + 0.011, y0 + 0.0050)], 40), np.interp(np.linspace(0, 1, 40), [0, 0.45, 1], [0.0050, 0.0070, 0.0024]))
            creux.stroke(De.curve([(x0 - 0.030, y0 - 0.0200), (x0 - 0.004, y0 - 0.0110), (x0 + 0.030, y0 - 0.0170)], 20), 0.0026)

    def bois_(t):
        x, y = -t.P[:, 0], t.P[:, 1]
        bois, h = frene(t, (110, 82, 56), (164, 130, 92), 23, axis=1, rings=190, crack=0.4)
        face = t.N[:, 2] < -0.45
        P2 = np.stack([t.P[:, 0], y], 1)
        d_ = bord(P2, contour)
        champ = L.mix((112, 34, 34), (88, 24, 28), np.clip(0.5 + bruit(t, 5, 3, 24), 0, 1))
        a_, b_ = (x + y) / 0.0520, (x - y) / 0.0520                            # un semis de losanges et de petites fleurs
        fa, fb = np.abs(a_ - np.round(a_)), np.abs(b_ - np.round(b_))
        los = np.maximum(L.step(0.030, 0.018, fa), L.step(0.030, 0.018, fb))
        ca, cb = (a_ % 1) - 0.5, (b_ % 1) - 0.5
        rr, aa = np.hypot(ca, cb), np.arctan2(cb, ca)
        fleur = L.step(0.02, -0.02, rr - 0.17 * (0.62 + 0.38 * np.cos(4 * aa)))
        champ = L.mix(champ, (170, 84, 48), los * 0.55)
        champ = L.mix(champ, (196, 140, 70), fleur * 0.75)
        sol = L.step(-0.096, -0.101, y + 0.004 * np.sin(x * 60))
        champ = L.mix(champ, L.mix((44, 60, 78), (30, 42, 60), np.clip((-0.10 - y) / 0.30, 0, 1)), sol * 0.98)
        champ = L.mix(champ, (84, 104, 122), creux.read(x, y) * sol)
        champ = L.mix(champ, (212, 202, 176), dents.read(x, y) * sol)
        so = soleil.read(x, y) * (1 - sol)
        so_r = np.hypot(x - s0[0], y - s0[1])
        champ = L.mix(champ, L.mix((228, 176, 78), (196, 128, 48), np.clip((so_r - 0.05) / 0.17, 0, 1)), so)
        champ = L.mix(champ, (112, 60, 26), L.step(0.0028, 0.0018, np.abs(so_r - 0.1285)) * (1 - sol) + L.step(0.0020, 0.0012, np.abs(so_r - 0.1130)) * (1 - sol) * 0.7)
        m = d.read(x, y)
        champ = L.mix(champ, (28, 20, 20), np.clip(d.read(x, y, 9.0) * 1.6, 0, 1) * 0.85)
        champ = L.mix(champ, L.mix((232, 222, 196), (186, 172, 146), L.step(-0.02, 0.07, x)), m)
        champ = L.mix(champ, (40, 26, 24), trait.read(x, y) * m)
        for lo, hi, col in ((0.0165, 0.0225, (212, 164, 84)), (0.0355, 0.0375, (212, 164, 84))):
            champ = L.mix(champ, col, L.step(lo - 0.0004, lo + 0.0002, d_) * L.step(hi + 0.0004, hi - 0.0002, d_))
        champ = L.mix(champ, (38, 24, 26), L.step(0.0225, 0.0231, d_) * L.step(0.0355, 0.0349, d_))
        c, use = peint(t, bois, champ, 25, 0.16)
        return np.where(face[:, None], c, L.mix(bois * 0.8, (74, 34, 30), 0.35)), h * 0.5

    def coussin(t):
        c = L.mix((78, 30, 30), (118, 54, 48), np.clip(0.5 + 0.6 * bruit(t, 260, 2, 27) + 0.2 * bruit(t, 12, 3, 28), 0, 1))
        for q in ((t.P[:, 0] + t.P[:, 1]), (t.P[:, 0] - t.P[:, 1])):
            c = c * (1 - 0.45 * L.step(0.0020, 0.0006, np.abs(q / 0.050 - np.round(q / 0.050)) * 0.050))[:, None]
        return c, 0 * t.S
    e.recipes = {'bois_targe': bois_, 'cuir_orle': lambda t: poli(t, (150, 102, 48), (222, 176, 96), 29, (64, 36, 24), 0.55), 'metal_clou': lambda t: poli(t, *LAITON, 30, amount=0.3), 'cuir_enarme': lambda t: cuir(t, (62, 26, 24), (108, 50, 42), 31), 'laine_coussin': coussin}
    e.fine = {'cuir_orle': 0.55, 'laine_coussin': 0.45, 'cuir_enarme': 0.6}


def oeil(e):
    """Des planches de proue liées de cordage : l'œil peint de la barque, un flotteur de verre pour prunelle."""
    R = 0.330
    f = lambda x, y: -0.030 + 0.020 * (x * x + y * y) / R ** 2
    rnd = np.random.default_rng(8)
    coupes = np.array([-0.342, -0.246, -0.148, -0.052, 0.046, 0.150, 0.246, 0.342])
    pts_h, pts_b = [], []
    for a_, b_ in zip(coupes, coupes[1:]):                                  # chaque planche s'arrête où elle veut
        m = math.sqrt(max(R * R - ((a_ + b_) / 2) ** 2, 0.02))
        h0, h1 = m * 1.10 + rnd.uniform(-0.030, 0.034), m * 1.10 + rnd.uniform(-0.040, 0.030)
        pts_h.append([(a_ + 0.001, h0 - 0.010), (a_ + 0.004, h0), ((a_ + b_) / 2, h0 + rnd.uniform(-0.010, 0.012)), (b_ - 0.004, h0 + rnd.uniform(-0.016, 0.012)), (b_ - 0.001, h0 - 0.020)])
        pts_b.append([(a_ + 0.001, -h1 + 0.010), (a_ + 0.004, -h1), ((a_ + b_) / 2, -h1 + rnd.uniform(-0.012, 0.010)), (b_ - 0.004, -h1 + rnd.uniform(-0.010, 0.016)), (b_ - 0.001, -h1 + 0.020)])
    bag = L.Kitbag()
    for k, (hh, bb) in enumerate(zip(pts_h, pts_b)):
        q = np.vstack([hh, bb[::-1]])
        c = q.mean(0)
        a_ = float(rnd.uniform(-1, 1)) * 0.014
        q = (q - c) @ np.array([[math.cos(a_), math.sin(a_)], [-math.sin(a_), math.cos(a_)]]) * [0.985, 1] + c
        one = L.Kitbag()
        tole(one, 'bois_epave', q, lambda x, y: 0 * x + 0.0068, (0, 0, float(rnd.uniform(-1, 1)) * 0.0026), (X, Y, Z), (), 0.075, 0.034, seed=k + 3)
        bomber(one, f)
        for m, (vs, fs, us, gs) in one.parts.items():
            bag.add(m, np.concatenate(vs), fs, np.concatenate(us), np.concatenate(gs))
    e.add('bouclier', bag, 'planches', 30)
    bag = L.Kitbag()
    ro = 0.292
    a = np.arange(42) / 42 * math.tau
    w = lambda t_: ro + 0.004 * np.sin(t_ * 5 + 1)
    for z_, r_ in ((-0.0170, 0.0118), (0.0150, 0.0080)):                      # le câble, devant et derrière
        x, y = np.cos(a) * w(a), np.sin(a) * w(a)
        K.closed_tube(bag, 'corde', np.stack([x, y, f(x, y) + z_], 1), r_, 6, Z, ref=K.CORD)
    for k in range(14):                                                     # les tours qui le cousent aux planches
        t0 = math.tau * (k + 0.5) / 14
        u, v = np.array([math.cos(t0), math.sin(t0), 0]), np.array([-math.sin(t0), math.cos(t0), 0])
        zc = float(f(ro, 0))
        for dv in (-0.0075, 0.0, 0.0075):
            loop = [u * (w(t0) - 0.0200) + Z * (zc - 0.0070), u * (w(t0) - 0.0100) + Z * (zc - 0.0275), u * (w(t0) + 0.0100) + Z * (zc - 0.0275), u * (w(t0) + 0.0200) + Z * (zc - 0.0070)]
            L.tube(bag, 'corde', [p_ + v * dv for p_ in loop], 0.0042, 4, ref=K.CORD)
    e.add('bouclier', bag, 'cable', 70)
    # la prunelle : un flotteur de verre dans son filet, assis dans un tour de corde
    bag = L.Kitbag()
    z0 = -0.038
    b = np.arange(26) / 26 * math.tau
    for r_, dz, fat in ((0.0640, -0.004, 0.0090), (0.0590, -0.0180, 0.0080)):
        K.closed_tube(bag, 'corde', np.stack([np.cos(b) * r_, np.sin(b) * r_, 0 * b + z0 + dz], 1), fat, 6, Z, ref=K.CORD)
    flotteur(bag, (0, 0, z0 - 0.0400), 0.0520, Z, 6, 0.0030, 4)
    e.add('bouclier', bag, 'prunelle', 70)
    e.swatches['verre_flotteur'] = VERRE_MARIN()
    balanes(e, 'bouclier', [((x, y, float(f(x, y)) - 0.0068), (0, 0, -1), s_) for x, y, s_ in ((0.196, -0.176, 0.0110), (0.214, -0.158, 0.0080), (0.176, -0.196, 0.0088), (0.206, -0.198, 0.0066), (0.232, -0.176, 0.0062), (-0.190, 0.198, 0.0086), (-0.206, 0.180, 0.0064))])
    bag = L.Kitbag()
    for y0, sg in ((-0.150, 1), (0.165, -1)):                                 # deux membrures courbes à l'envers
        xs = np.linspace(-0.235, 0.235, 9)
        J.section(bag, 'bois_membrure', [(x, y0 + sg * 0.022 * (x / 0.235) ** 2, float(f(x, y0)) + 0.0150) for x in xs], 0.0165 - 0.004 * np.abs(xs / 0.235), 0.0105, Z, 8, power=3.4)
        for x in np.linspace(-0.19, 0.19, 5):
            rivet(bag, 'metal_clou', (x, y0 + sg * 0.022 * (x / 0.235) ** 2, float(f(x, y0)) + 0.0250), Z, 0.0052, 0.5, 6)
    e.add('bouclier', bag, 'membrures', 40)
    enarmes(e, 'bouclier', 'corde', 'metal_clou', lambda x, y: float(f(x, y)) + 0.0070, corde='corde')

    d = De.Dessin(0.78, 0.86, step=0.0005)                                  # l'œil : le blanc, l'iris, les traits
    haut = De.curve([(-0.262, -0.030), (-0.170, 0.074), (-0.030, 0.136), (0.110, 0.110), (0.262, 0.006)], 60)
    bas = De.curve([(0.262, 0.006), (0.140, -0.086), (0.000, -0.124), (-0.140, -0.106), (-0.262, -0.030)], 60)
    amande = np.vstack([haut, bas[1:]])
    blanc = De.Dessin(0.78, 0.86, step=0.0005)
    blanc.area(amande)
    q = np.linspace(0, 1, 60)
    d.stroke(haut, 0.010 + 0.022 * np.sin(q * math.pi) ** 0.8)
    d.stroke(bas, 0.008 + 0.009 * np.sin(np.linspace(0, 1, len(bas)) * math.pi))
    d.stroke(De.curve([(-0.262, -0.030), (-0.292, -0.066), (-0.286, -0.110)], 24), np.linspace(0.013, 0.003, 24))     # la larme
    d.stroke(De.curve([(0.250, 0.010), (0.292, 0.034), (0.322, 0.076)], 24), np.linspace(0.016, 0.003, 24))
    d.stroke(De.curve([(-0.225, 0.118), (-0.110, 0.196), (0.040, 0.218), (0.190, 0.170), (0.262, 0.108)], 60), 0.004 + 0.020 * np.sin(np.linspace(0, 1, 60) ** 0.8 * math.pi))       # le sourcil
    vague = De.Dessin(0.78, 0.86, step=0.0006)
    x = np.linspace(-0.36, 0.36, 200)
    for y0, w_ in ((-0.205, 0.0085), (-0.236, 0.0060), (-0.262, 0.0044)):
        vague.stroke(np.stack([x, y0 + 0.012 * np.sin(x * 46 + y0 * 60)], 1), w_)

    def epave(t):
        x, y = -t.P[:, 0], t.P[:, 1]
        bois, h = frene(t, (104, 94, 82), (176, 164, 146), 43, axis=1, rings=170, crack=0.9)
        k = np.searchsorted(coupes, t.P[:, 0])
        bois = bois * (1 + 0.10 * np.sin(k * 5.3 + 1))[:, None]
        bois = L.mix(bois, (72, 82, 70), L.step(0.1, 0.6, bruit(t, 8, 3, 44)) * L.step(-0.05, -0.30, y) * 0.45)
        face = t.N[:, 2] < -0.45
        joint = L.step(0.012, 0.0, np.min(np.abs(t.P[:, 0][:, None] - coupes[None].astype(F)), 1))
        r_ = np.hypot(x, y)
        fond = L.mix((62, 92, 102), (50, 74, 86), np.clip(0.5 + bruit(t, 6, 3, 45), 0, 1))
        fond = L.mix(fond, (206, 200, 182), vague.read(x, y))
        bl = blanc.read(x, y)
        c = L.mix(fond, (214, 206, 186), bl)
        iris = L.step(0.1090, 0.1080, r_) * bl
        ray = 0.5 + 0.5 * np.sin(np.arctan2(y, x) * 26 + 3 * bruit(t, 30, 2, 46))
        c = L.mix(c, L.mix((150, 92, 40), (206, 146, 62), ray * np.clip((r_ - 0.055) / 0.045, 0, 1)), iris)
        c = L.mix(c, (26, 26, 32), L.step(0.0072, 0.0062, np.abs(r_ - 0.1090)) * bl)
        c = L.mix(c, (26, 26, 32), d.read(x, y))
        c, use = peint(t, bois, c, 47, 0.30, joint)
        c = np.where(face[:, None], c, bois * 0.80)
        clou = np.minimum(np.hypot(((t.P[:, 0] - 0.0) / 0.098 + 0.5) % 1 - 0.5, 9), 9)
        return c, h
    e.recipes = {'bois_epave': epave, 'bois_membrure': lambda t: frene(t, (84, 72, 60), (146, 130, 110), 48, axis=0, rings=180, crack=0.8), 'metal_clou': lambda t: vert(t, seed=49, amount=0.35), **e.recipes}
    e.cord('corde', (92, 74, 48), (186, 160, 118))
    e.fine = {'bois_membrure': 0.5, **e.fine}


CHOIX = {'numero': 64, 'element': 'Le bouclier de bois', 'choix': {
    1: {'titre': 'Le rond aux corbeaux', 'texte': "Huit planches peintes, deux corbeaux qui tournent autour d'une bosse de fer tressée d'argent.", 'fait': corbeaux},
    2: {'titre': 'La targe du guet', 'texte': "Une targe à encoche pour la lance : la tour blanche devant un soleil d'or, bord doré et cloué.", 'fait': targe},
    3: {'titre': "L'œil de la barque", 'texte': "Des planches de proue liées de câble, l'œil peint des barques, un flotteur de verre pour prunelle.", 'fait': oeil}}}

VUES = {'pose': 'debout', 'jeu': 'bouclier:1', 'haut': 720, 'tour': [0, 0, 0], 'autre': [0, 180, 0], 'marge': 1.10,
        'pres': [((-0.05, 0.10, -0.05), 0.200, [-6, 34, 0]), ((0.0, 0.0, -0.06), 0.150, [24, -30, 0]), ((0.02, 0.0, 0.03), 0.240, [-14, 218, 0])],
        'main': {'bouclier': 1, 'main': 'sword', 'portebouclier': 1, 'armure': 1, 'qui': 1, 'cap': -52, 'look': [0, 1.02, 0], 'half': 0.78}}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
