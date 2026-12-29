"""76. Le bandage posé au sol : les bandes du rebouteux, la trousse du barbier, la coquille à baume. Sans croix rouge : cet emblème est protégé
et ne sert pas de décor ; la lisière rouge le remplace.
python e76_bandage.py <dossier> [choix] [brouillon]   (pièce : bandage, 0,60 x 0,44 x 0,34 m, son milieu à l'origine)"""
from butin import *  # noqa: F401,F403


def rebouteux(e):
    """Trois rouleaux de lin à lisière rouge, liés d'une corde grise ; un brin d'achillée, une aiguille d'os et son fil."""
    r, long = 0.118, 0.300
    lieux = [np.array([-0.1190, -0.096, 0.0]), np.array([0.1190, -0.096, 0.006]), np.array([0.004, 0.106, -0.004])]
    bag = L.Kitbag()
    for k, c in enumerate(lieux):
        rouleau(bag, 'lin_bande', c, Z + X * 0.03 * (k - 1), r, long * (1.0, 0.96, 1.03)[k], 24, L.unit([math.cos(k * 2.1), math.sin(k * 2.1), 0]))
    e.add('bandage', bag, 'rouleaux', 46)
    # le bout libre du rouleau du haut passe sous les cordes, longe le rouleau de droite, puis pend
    bag = L.Kitbag()
    a, u, w = O.basis(Z)
    tour = enveloppe([(c * [1, 1, 0], r) for c in lieux], Z, 0.0036)
    q0 = [math.atan2(math.cos(q) * w[1] + math.sin(q) * w[0], math.cos(q) * u[1] + math.sin(q) * u[0]) for q in (0.35, 0.70, 0.95, 1.10, 1.30, 1.62)]
    pts, nrm = tour(q0)
    dessous = L.unit(np.array([0.10, -1.0, 0]))
    pts = np.vstack([pts, [pts[-1] + dessous * 0.060 + X * 0.004, pts[-1] + dessous * 0.105 + X * 0.022, pts[-1] + dessous * 0.140 + X * 0.052]])
    nrm = np.vstack([nrm, [[1, 0.1, 0], [0.9, 0.45, 0], [0.75, 0.66, 0]]])
    pan(bag, 'lin_pan', pts, nrm, long * 0.47, 3, 0.0, 28, 9, 0.0032, 0.006)
    e.add('bandage', bag, 'pan', 60)
    bag = L.Kitbag()
    for z, lift in ((-0.052, 0.0), (-0.036, 0.0), (0.062, 0.0)):
        tour_de_corde(bag, 'corde_grise', [(c * [1, 1, 0] + [0, 0, z], r + 0.0052) for c in lieux], 0.0074, Z, 44, lift)
    for z in (-0.044, 0.062):
        noeud(bag, 'corde_grise', (-0.074, 0.197, z), (-0.60, 0.80, 0), (0.80, 0.60, 0), 0.0072, 0.042, (0.110, 0.090))
    e.add('bandage', bag, 'corde', 70)
    bag = L.Kitbag()                                                        # l'achillée, glissée sous la corde du dessus
    for k, (x, l, s) in enumerate(((-0.030, 0.205, 1), (0.014, 0.235, 2), (0.052, 0.190, 3))):
        achillee(bag, (x * 0.6, 0.232 - abs(x) * 0.25, 0.118 - 0.02 * k), (x * 2.2, 0.10, -1), (x * 3.0, 1, 0), l, s, 13, r=0.0042)
    e.add('bandage', bag, 'achillee', 85)
    bag = L.Kitbag()                                                        # l'aiguille d'os, plantée dans un rouleau, et son fil rouge
    n0, n1 = np.array([-0.212, 0.064, -0.150]), np.array([-0.146, -0.052, -0.166])
    w = L.unit(n1 - n0)
    J.section(bag, 'os_aiguille', [n0, n0 + w * 0.010, n0 + w * 0.030, n0 + w * 0.10, n1 + w * 0.012], np.array([0.003, 0.0090, 0.0078, 0.0052, 0.0010]), np.array([0.002, 0.0040, 0.0042, 0.0042, 0.0008]), Z, 7)
    L.tube(bag, 'fil_rouge', [n0 + w * 0.012 + Z * 0.004, n0 + [-0.020, 0.016, -0.010], n0 + [-0.052, -0.030, -0.006], n0 + [-0.036, -0.092, -0.012], n0 + [0.010, -0.120, -0.016], n0 + [0.030, -0.165, -0.010]], 0.0023, 5, n=26)
    e.add('bandage', bag, 'aiguille', 50)
    e.recipes = {'lin_bande': lin(r, long, 3, tours=12), 'lin_pan': toile_pan(long * 0.47, 4), 'os_aiguille': os_vieux(5, 1, 0.1, 1.05), 'fil_rouge': lambda t: (L.mix((92, 20, 18), (160, 46, 38), np.clip(0.5 + 0.5 * np.sin(t.S * 3400 + t.V * 900), 0, 1)), 0 * t.S)}
    e.cord('corde_grise', (46, 50, 56), (116, 120, 124))
    herbes(e, 6)


def barbier(e):
    """Une trousse de cuir rouge, sa tour de laiton, trois rouleaux qui dépassent, des ciseaux et une fiole."""
    W2, D2, bas, haut = 0.262, 0.118, -0.235, 0.050
    bag = L.Kitbag()
    ys = [bas, bas + 0.004, bas + 0.016, -0.10, haut - 0.004, haut]
    w, d = np.array([W2 - 0.016, W2 - 0.004, W2, W2 + 0.004, W2 + 0.002, W2 - 0.004]), np.array([D2 - 0.014, D2 - 0.003, D2, D2 + 0.003, D2 + 0.001, D2 - 0.005])
    J.section(bag, 'cuir_trousse', [(0, y, 0) for y in ys], w, d, Z, 28, power=6.0)
    e.add('bandage', bag, 'trousse', 40)
    r, long = 0.076, 0.215
    bag = L.Kitbag()
    for k, x in enumerate((-0.170, -0.004, 0.166)):
        rouleau(bag, 'lin_bande', (x, haut + (0.034, 0.066, 0.026)[k], 0.004 - 0.010 * (k == 1)), Y + X * (0.10, 0.02, -0.12)[k] + Z * (0.03, -0.04, 0.02)[k], r, long, 22)
    e.add('bandage', bag, 'rouleaux', 46)
    bag = L.Kitbag()                                                        # une bande qui retombe devant
    x = -0.004
    pts = [(x, haut + 0.176, -0.020), (x + 0.004, haut + 0.176, -0.058), (x + 0.012, haut + 0.140, -0.100), (x + 0.020, haut + 0.030, -0.136), (x + 0.024, -0.050, -0.140), (x + 0.020, -0.118, -0.134), (x + 0.028, -0.168, -0.152)]
    pan(bag, 'lin_pan', pts, [(0, 1, 0), (0, 1, -0.3), (0, 0.5, -1), (0, 0.05, -1), (0, 0, -1), (0, 0.1, -1), (0, 0.5, -1)], 0.058, 5, 0.006, 24, 7, 0.0030, 0.004)
    e.add('bandage', bag, 'pan', 60)

    bag = L.Kitbag()                                                        # sangle, coins, charnières et tour de laiton
    a = np.linspace(0, math.tau, 44, endpoint=False)
    pw = lambda v, p: np.sign(v) * np.abs(v) ** (2 / p)
    ceint = np.stack([pw(np.cos(a), 6.0) * (W2 + 0.007), 0 * a - 0.050, pw(np.sin(a), 6.0) * (D2 + 0.007)], 1)
    for y in (-0.165,):
        bande(bag, 'cuir_sangle', np.vstack([ceint, ceint[:1]]) + [0, y + 0.050, 0], np.vstack([L.unit(ceint * [1 / W2 ** 2, 0, 1 / D2 ** 2])] * 1 + [L.unit(ceint[:1] * [1 / W2 ** 2, 0, 1 / D2 ** 2])]), 0.0155, 0.0050)
    for sx in (-1, 1):
        for sz in (-1, 1):
            for y, s in ((bas + 0.022, 1), (haut - 0.020, -1)):
                K.ball(bag, 'metal_laiton', (sx * (W2 - 0.014), y, sz * (D2 - 0.014)), 0.0225, Y, 8, 14, 1.0)
    bord_ = lambda k: np.stack([pw(np.cos(a), 6.0) * (W2 + k), 0 * a, pw(np.sin(a), 6.0) * (D2 + k)], 1)
    bag.grid('metal_laiton', np.array([bord_(0.0005) + [0, haut - 0.016, 0], bord_(0.0045) + [0, haut - 0.015, 0], bord_(0.0045) + [0, haut + 0.003, 0], bord_(-0.004) + [0, haut + 0.004, 0], bord_(-0.012) + [0, haut - 0.004, 0]]), np.array([0, 0.004, 0.022, 0.030, 0.040]), np.linspace(0, 1, 45) * 1.2, closed=True)
    for x in (-0.205, -0.165, 0.165, 0.205):
        rivet(bag, 'metal_laiton', (x, -0.165, -(D2 + 0.0115)), -Z, 0.0080, 0.55, 8)
    for x in np.linspace(-0.225, 0.225, 7):                                 # la gueule crénelée : une dent sur deux
        CP.box(bag, 'metal_laiton', (x, haut + 0.004, -(D2 - 0.001)), (0.0190, 0.0170, 0.0044), (X, Y, Z), 0.002)
        CP.box(bag, 'metal_laiton', (x, haut + 0.004, D2 - 0.001), (0.0190, 0.0170, 0.0044), (X, Y, Z), 0.002)
    for z in (-0.055, 0.055):
        for sx in (-1, 1):
            CP.box(bag, 'metal_laiton', (sx * (W2 - 0.001), haut + 0.004, z), (0.0048, 0.0150, 0.0190), (X, Y, Z), 0.002)
    e.add('bandage', bag, 'laiton', 40)

    bag = L.Kitbag()                                                        # les ciseaux, glissés sous la sangle à droite
    at = np.array([0.158, -0.070, -(D2 + 0.018)])
    for s in (-1, 1):
        t_ = L.unit(np.array([s * 0.13, -1.0, 0]))
        p = np.cross(t_, Z)
        J.section(bag, 'metal_ciseaux', [at - t_ * 0.012, at + t_ * 0.020, at + t_ * 0.070, at + t_ * 0.128], np.array([0.0080, 0.0098, 0.0080, 0.0010]), np.array([0.0030, 0.0032, 0.0026, 0.0008]) + (0 if s > 0 else 0.0004), Z, 6, power=2.6)
        L.tube(bag, 'metal_laiton', [at - t_ * 0.004 + Z * 0.002 * s, at - t_ * 0.034 + p * 0.004, at - t_ * 0.062 + p * s * 0.002], [0.0058, 0.0046, 0.0052], 7, n=7)
        anneau(bag, 'metal_laiton', at - t_ * 0.088 - X * s * 0.006, Z, 0.0250, 0.0052, 16, 7, 1.12, Y)
    rivet(bag, 'metal_laiton', at - Z * 0.004, -Z, 0.0075, 0.5, 9)
    e.add('bandage', bag, 'ciseaux', 40)
    bag = L.Kitbag()                                                        # une fiole de vinaigre, à gauche
    c = np.array([-0.172, -0.222, -(D2 + 0.030)])
    O.lathe(bag, 'verre_fiole', c, Y, [(0.0005, 0.0), (0.0260, 0.0), (0.0315, 0.008), (0.0320, 0.060), (0.0260, 0.078), (0.0125, 0.090), (0.0120, 0.108), (0.0165, 0.112), (0.0165, 0.118)], 14)
    O.lathe(bag, 'liege', c + Y * 0.112, Y, [(0.0115, 0.0), (0.0130, 0.016), (0.0110, 0.021), (0.0005, 0.021)], 10)
    e.add('bandage', bag, 'fiole', 50)

    d_ = De.Dessin(0.30, 0.30, -0.15, -0.20, 0.0004)
    ici = lambda P: np.asarray(P, float) * 0.140 + [0, -0.143]
    d_.area(ici([(-0.34, 0.0), (-0.30, 0.10), (-0.265, 0.14), (-0.235, 0.62), (-0.32, 0.72), (-0.32, 0.98), (-0.20, 0.98), (-0.20, 0.87), (-0.075, 0.87), (-0.075, 0.98), (0.075, 0.98), (0.075, 0.87), (0.20, 0.87), (0.20, 0.98), (0.32, 0.98), (0.32, 0.72), (0.235, 0.62), (0.265, 0.14), (0.30, 0.10), (0.34, 0.0)]))
    d_.area(ici(np.vstack([[(-0.085, 0.0), (-0.085, 0.16)], De.arc(0, 0.16, 0.085, 180, 0, 16), [(0.085, 0.16), (0.085, 0.0)]])), 0.0)

    def trousse(t):
        c_, h = cuir_gras('rouge', 21, 0.5, 0.5, (10, 30, 10))(t)
        x, y = t.P[:, 0], t.P[:, 1]
        for y0 in (bas + 0.040, haut - 0.034):
            c_ = L.mix(c_, (30, 12, 11), L.step(0.0032, 0.0018, np.abs(y - y0)) * 0.8)
            u = (np.where(np.abs(t.N[:, 0]) > 0.7, t.P[:, 2], x) / 0.0120) % 1
            c_ = L.mix(c_, (176, 146, 98), L.step(0.0014, 0.0008, np.abs(y - y0 - 0.0065)) * L.step(0.14, 0.24, u) * L.step(0.82, 0.72, u))
        for s in (-1, 1):                                                   # la tour d'or, devant et derrière, de part et d'autre
            m = d_.read(x * -s * (1 if s < 0 else 1), y) * (t.N[:, 2] * s > 0.75) * (s > 0)
            c_ = L.mix(c_, dorure(t, 'or', 22), m * 0.92)
        return c_, h
    e.recipes = {'cuir_trousse': trousse, 'cuir_sangle': cuir_gras('marron', 23), 'metal_laiton': metal('laiton', 24), 'metal_ciseaux': lambda t: acier(t, *METAUX['acier'], 25, 0.02), 'lin_bande': lin(r, long, 26, tours=8, lisere=GARANCE, tache=0.12, teinte=((164, 156, 138), (218, 212, 194))),
                 'lin_pan': toile_pan(0.058, 27, ((164, 156, 138), (218, 212, 194))), 'liege': lambda t: (L.mix((108, 76, 48), (170, 130, 88), np.clip(0.5 + 0.7 * bruit(t, 130, 2, 28), 0, 1)), 0 * t.S), 'verre_fiole': fiole((62, 40, 20), (150, 104, 50), c, 0.0320, 0.062)}
    e.fine = {}


def fiole(sombre, clair, foot, r, niveau, seed=9, vide=((92, 104, 98), (150, 164, 156))):
    """Le verre plein d'une petite bouteille, vu du dehors : liquide jusqu'à niveau, reflet debout, fond épais."""
    f = np.asarray(foot, F)

    def peint_(t):
        y = t.P[:, 1] - f[1]
        a = np.arctan2(t.P[:, 0] - f[0], -(t.P[:, 2] - f[2]))
        plein = L.step(niveau + 0.0012, niveau - 0.0012, y)
        c = L.mix(vide[0], vide[1], np.clip(0.4 + 0.5 * bruit(t, 40, 2, seed) + 0.3 * np.cos(a * 2), 0, 1))
        c = L.mix(c, L.mix(sombre, clair, np.clip(0.35 + 0.5 * np.cos(a * 2 + 0.6) + 0.4 * (y / niveau - 0.5), 0, 1)), plein)
        c = L.mix(c, (232, 226, 206), np.exp(-(((np.abs(np.mod(a + 0.55 + math.pi, math.tau) - math.pi)) / 0.10) ** 2)) * L.step(0.006, 0.014, y) * 0.75)
        return L.mix(c, (222, 214, 190), np.exp(-(((y - niveau) / 0.0014) ** 2)) * 0.5), 0 * y
    return peint_


def coquille(e):
    """Une grande coquille Saint-Jacques pleine de baume ; devant, un rouleau de lin noué d'une algue et d'une corde à bille de verre."""
    n, R, yb = 13, 0.265, -0.215
    foot = np.array([0.0, yb, 0.060])

    def valve(u, w, e_=0.0):
        """u : de -1 à 1 d'un bord à l'autre de l'éventail ; w : 0 à la charnière, 1 au bord. La face creuse regarde -z."""
        a = u * 1.02
        cote = 0.5 + 0.5 * np.cos(u * math.pi * (n - 1))
        r = R * w * (1.62 - 0.30 * u * u + 0.045 * cote * w)
        x = np.sin(a) * r * 1.02
        y = np.cos(a) * r
        z = 0.115 * np.sin(np.clip(w, 0, 1) * math.pi * 0.62) * (1 - 0.35 * u * u) + (0.016 * cote - 0.008) * w ** 0.8 - 0.028 * w ** 3
        return foot + np.stack([x, y, z + e_], -1)
    us, ws = np.linspace(-1, 1, (n - 1) * 4 + 1), np.array([0.03, 0.10, 0.22, 0.38, 0.55, 0.72, 0.86, 0.95, 1.0])
    A = np.array([[valve(np.float64(u), np.float64(w), 0.0075) for u in us] for w in ws])
    B_ = np.array([[valve(np.float64(u), np.float64(w), -0.0030) for u in us] for w in ws[::-1]])
    bag = L.Kitbag()
    G = np.concatenate([A, B_])
    bag.grid('coquille', G, np.concatenate([ws, 2.0 - ws[::-1] + 0.001]), (us + 1) / 2)
    for s, side in ((-1, 0), (1, -1)):                                     # les deux petits côtés
        edge = np.stack([A[:, side], B_[::-1, side]], 1)
        bag.grid('coquille', edge if s > 0 else edge[:, ::-1], ws, np.array([0.0, 0.01]))
    for s in (-1, 1):                                                       # les oreilles de la charnière
        q = np.array([[0, -0.018], [0.086, -0.012], [0.100, 0.030], [0.052, 0.072], [0, 0.070]]) * [s, 1]
        tole(bag, 'coquille_oreille', q if s > 0 else q[::-1], lambda a, b: 0.0060 + 0 * a, foot + [0, 0.004, 0.012], (X, Y, Z), (), 0.03, 0)
    e.add('bandage', bag, 'coquille', 50)

    g = volume((-0.24, yb + 0.02, 0.02), (0.24, 0.16, 0.19), 0.0050)     # le baume, lissé au doigt
    g.ell((0, -0.030, 0.112), (0.185, 0.135, 0.050), 0.01)
    g.ell((-0.03, 0.010, 0.092), (0.120, 0.085, 0.042), 0.02)
    for k in range(4):
        a = 0.5 + k * 0.5
        g.stroke(g.line([(-0.12 + 0.05 * k, 0.085 - 0.01 * k, 0.07), (-0.05 + 0.05 * k, 0.045 + 0.01 * k, 0.06), (0.04 + 0.03 * k, 0.065 + 0.008 * k, 0.07)], 14) if hasattr(g, 'line') else [(-0.12 + 0.05 * k, 0.085, 0.07), (0.04 + 0.03 * k, 0.065, 0.07)], 0.018, 0.0060, 0.0040, 0.6, seed=k)
    def derriere(X_, Y_, Z_):                                               # rien ne dépasse au dos de la coquille
        a = np.arctan2(X_ / 1.02, np.maximum(Y_ - yb, 1e-4))
        u = np.clip(a / 1.02, -1, 1)
        w = np.clip(np.hypot(X_ / 1.02, Y_ - yb) / (R * (1.62 - 0.30 * u * u)), 0, 1)
        return (foot[2] + 0.115 * np.sin(w * math.pi * 0.62) * (1 - 0.35 * u * u) - 0.006 - Z_).astype(F)
    g.shape(derriere, [q[0] for q in g.ax], [q[-1] for q in g.ax], 0.003, 'cut')
    e.put('bandage', g.object('baume', 'baume', 520))

    r, long = 0.112, 0.215
    c, ax = np.array([-0.052, -0.106, -0.048]), L.unit([0.30, 0.02, 1.0])
    bag = L.Kitbag()
    rouleau(bag, 'lin_bande', c, ax, r, long, 26)
    e.add('bandage', bag, 'rouleau', 46)
    a_, u_, w_ = O.basis(ax)
    bag = L.Kitbag()                                                        # le bout libre, déroulé vers la droite
    t0 = np.linspace(-0.15, 1.30, 5)
    side = np.cross(ax, Y)
    side = side if side[0] > 0 else -side
    up = np.cross(side, ax) if np.cross(side, ax)[1] > 0 else -np.cross(side, ax)
    rond = [c + (up * math.cos(q) + side * math.sin(q)) * (r + 0.0035) for q in t0]
    fin = [c + side * (r + 0.052) - up * 0.060, c + side * (r + 0.108) - up * 0.092, c + side * (r + 0.165) - up * 0.078, c + side * (r + 0.196) - up * 0.092]
    nrm = [up * math.cos(q) + side * math.sin(q) for q in t0] + [side * 0.6 + up, up + side * 0.2, up - side * 0.2, up + side * 0.3]
    pan(bag, 'lin_pan', np.array(rond + fin), np.array(nrm), long * 0.47, 7, 0.006, 26, 9, 0.0032, 0.006)
    e.add('bandage', bag, 'pan', 60)
    bag = L.Kitbag()                                                        # l'algue et la corde qui le serrent
    q = np.linspace(0, math.tau, 34, endpoint=False)
    d = np.cos(q)[:, None] * u_ + np.sin(q)[:, None] * w_
    for z, w, k in ((-0.004, 0.0250, 1),):
        rr = r + 0.0060 + 0.0016 * np.sin(q * 5)
        bande(bag, 'algue', np.vstack([c + ax * z + d * rr[:, None], (c + ax * z + d * rr[:, None])[:1]]), np.vstack([d, d[:1]]), w, 0.0040)
    for z in (-0.012, 0.0, 0.012):
        K.closed_tube(bag, 'corde', c + ax * z + d * (r + 0.0130), 0.0062, 6, ax, ref=K.CORD)
    top = c + (up * 0.96 - side * 0.28) * (r + 0.014)
    noeud(bag, 'corde', top, up * 0.96 - side * 0.28, side, 0.0062, 0.036, (0.10, 0.08))
    e.add('bandage', bag, 'liens', 70)
    bag = L.Kitbag()
    p = c + (up * 0.72 - side * 0.68) * (r + 0.022) - ax * (long * 0.5 + 0.004)
    L.tube(bag, 'corde', [top - ax * 0.004, top - ax * 0.060 + up * 0.010, p + up * 0.036 + ax * 0.012, p + up * 0.022], 0.0036, 5, n=12, ref=K.CORD)
    flotteur(bag, p, 0.0290, up, 6, 0.0026, 5)
    e.add('bandage', bag, 'bille', 60)
    bag = L.Kitbag()
    etoile(bag, 'etoile_mer', valve(np.float64(0.62), np.float64(0.80), -0.004) + [0, 0, -0.002], (0.15, 0.1, -1), 0.052, Y, 0.4, 3)
    e.add('bandage', bag, 'etoile', 60)
    e.swatches['verre_flotteur'] = VERRE_MARIN()
    e.cord('corde', (88, 72, 48), (182, 156, 116))

    def coque(t):
        dehors = t.S < 1.0
        w = np.where(dehors, t.S, 2.001 - t.S)
        m, k = bruit(t, 20, 3, 31), bruit(t, 80, 2, 32)
        cote = 0.5 + 0.5 * np.cos((t.V * 2 - 1) * math.pi * (n - 1))
        crue = np.sin(w * 46 + 2.2 * m) * 0.5 + 0.5
        c = L.mix((150, 82, 58), (222, 186, 150), np.clip(0.35 + 0.55 * cote - 0.30 * crue + 0.3 * m, 0, 1))
        dedans = L.mix((196, 172, 152), (236, 226, 212), np.clip(0.5 + 0.4 * cote + 0.4 * m, 0, 1))
        dedans = L.mix(dedans, (176, 112, 92), L.step(0.80, 1.0, w) * 0.65)
        c = L.mix(dedans, c, dehors.astype(F))
        return c * (1 - 0.32 * t.D)[:, None], (0.0008 * (crue - 0.5) * dehors + 0.0004 * k).astype(F)

    def baume(t):
        m, k = bruit(t, 26, 3, 33), bruit(t, 120, 2, 34)
        c = L.mix((104, 118, 78), (178, 188, 138), np.clip(0.55 + 0.45 * m + 0.012 * np.clip(t.C1, -60, 60), 0, 1))
        return L.mix(c, (74, 88, 52), L.step(0.42, 0.62, k) * 0.7), 0.0004 * m

    def algue(t):
        m = bruit(t, 34, 3, 35)
        c = L.mix((28, 36, 22), (78, 84, 44), np.clip(0.45 + 0.5 * m + 0.25 * np.cos(t.V / 0.025 * math.pi), 0, 1))
        d, _, kk = L.pmap(lambda p_: L.cells(p_, 60, 36), t.P)
        return L.mix(c, (120, 122, 66), L.step(0.24, 0.12, d) * (kk > 0.5) * 0.8), 0.0008 * m
    e.recipes = {**e.recipes, 'coquille': coque, 'coquille_oreille': lambda t: (L.mix((160, 100, 74), (220, 190, 160), np.clip(0.5 + 0.5 * bruit(t, 40, 3, 37) + 0.3 * np.sin(t.P[:, 1] * 240), 0, 1)), 0 * t.S), 'baume': baume, 'algue': algue, 'lin_bande': lin(r, long, 38, tours=11, lisere=(62, 96, 104)), 'lin_pan': toile_pan(long * 0.47, 39, lisere=(62, 96, 104)),
                 'etoile_mer': lambda t: (L.mix((116, 48, 34), (190, 104, 70), np.clip(0.5 + 0.6 * bruit(t, 90, 3, 40), 0, 1)), 0.0008 * bruit(t, 160, 2, 41))}


CHOIX = {'numero': 76, 'element': 'Le bandage', 'image': 1024, 'choix': {
    1: {'titre': 'Les bandes du rebouteux', 'texte': "trois rouleaux de lin à lisière rouge, corde grise, achillée séchée, aiguille d'os et son fil", 'fait': rebouteux},
    2: {'titre': 'La trousse du barbier', 'texte': "cuir rouge à la tour d'or, gueule crénelée de laiton, rouleaux blancs, ciseaux et fiole", 'fait': barbier},
    3: {'titre': 'La coquille à baume', 'texte': "grande coquille pleine de baume vert, rouleau de lin serré d'une algue et d'une corde", 'fait': coquille}}}

VUES = {'jeu': {'sol': 'bandage'}, 'groupe': [('r0_0', 0.5), ('r0_2', 0.5)], 'rangs': [
    (560, [{'pose': 'debout', 'turn': [16, 28, 0], 'marge': 1.12}, {'pose': 'debout', 'turn': [16, 205, 0], 'marge': 1.12}, {'sol': True, 'piece': 'bandage', 'large': 0.9}])]}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
