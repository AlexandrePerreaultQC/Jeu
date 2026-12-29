"""55. La masse : l'étoile du nord, la masse du guet à ailettes ajourées, la pomme de touline.
python e55_masse.py <dossier> [choix] [brouillon]"""
from forge import *  # noqa: F401,F403

COEUR = -0.840          # le milieu de la tête


def etoile(e):
    """Tête de fer à quatre grandes pointes et huit petites, filets d'argent, hampe de fer tordue, cuir et corde."""
    bag = L.Kitbag()
    O.lathe(bag, 'metal_tete', (0, 0, -0.706), -Z, [(0.0220, 0.0), (0.0340, 0.004), (0.0360, 0.012), (0.0290, 0.020), (0.0420, 0.034), (0.0640, 0.062), (0.0700, 0.100), (0.0700, 0.168), (0.0640, 0.206), (0.0420, 0.234), (0.0290, 0.248), (0.0360, 0.256), (0.0340, 0.264), (0.0200, 0.268)], 16, X)
    grandes, petites = [], []
    for k in range(4):
        a = math.tau * k / 4
        w = np.array([math.cos(a), math.sin(a), 0])
        pique(bag, 'metal_tete', w * 0.050 + Z * COEUR, w, 0.0660, 0.102, 4, Z, 0.46, 0.46)
        grandes.append(w)
    for k in range(4):
        a = math.tau * (k + 0.5) / 4
        for s in (-1, 1):
            w = L.unit(np.array([math.cos(a), math.sin(a), s * 0.62]))
            pique(bag, 'metal_tete', w * 0.052 + Z * (COEUR + s * 0.018), w, 0.0400, 0.070, 4, Z, 0.46, 0.46)
            petites.append((w, s))
    pique(bag, 'metal_tete', (0, 0, -0.970), -Z, 0.0270, 0.072, 4, X, 0.62, 0.42)
    e.add('masse', bag, 'tete', 24)
    bag = L.Kitbag()
    for z0, r in ((-0.722, 0.0372), (-0.966, 0.0372)):                      # anneaux d'argent torsadé
        q = np.arange(28) / 28 * math.tau
        K.closed_tube(bag, 'metal_argent', np.stack([np.cos(q) * r, np.sin(q) * r, 0 * q + z0], 1), 0.0040, 6, Z)
    fuseau(bag, 'metal_argent', -0.135 + np.array([-0.0110, -0.0100, -0.0040, 0.0, 0.0040, 0.0100, 0.0110]), [0.0200, 0.0300, 0.0280, 0.0315, 0.0280, 0.0300, 0.0200], [0.0200, 0.0300, 0.0280, 0.0315, 0.0280, 0.0300, 0.0200], 16)
    e.add('masse', bag, 'argent', 40)
    bag = L.Kitbag()
    z = np.linspace(-0.712, -0.560, 3)
    fuseau(bag, 'metal_hampe', [-0.712, -0.570, -0.560], [0.0215, 0.0215, 0.0190], [0.0215, 0.0215, 0.0190], 8)
    fuseau(bag, 'metal_hampe', [-0.330, -0.320, -0.140], [0.0190, 0.0215, 0.0215], [0.0190, 0.0215, 0.0215], 8)
    L.tube(bag, 'metal_hampe', np.stack([0 * np.linspace(0, 1, 37), 0 * np.linspace(0, 1, 37), np.linspace(-0.566, -0.324, 37)], 1), 0.0262, 4, 0, twist=4.5 * math.tau, up=X)
    e.add('masse', bag, 'hampe', 28)
    bag = L.Kitbag()
    for z0 in (-0.610, -0.275):
        bague(bag, 'metal_hampe', z0 - 0.012, [(0.0200, 0.0), (0.0270, 0.0015), (0.0285, 0.0060), (0.0250, 0.0120), (0.0285, 0.0180), (0.0270, 0.0225), (0.0200, 0.0240)], 12)
    # le pommeau : une boule de fer aplatie, un anneau
    O.lathe(bag, 'metal_hampe', (0, 0, 0.140), Z, [(0.0200, 0.0), (0.0290, 0.0030), (0.0300, 0.0090), (0.0240, 0.0140), (0.0330, 0.0240), (0.0380, 0.0380), (0.0330, 0.0520), (0.0200, 0.0600), (0.0100, 0.0620)], 14, X)
    anneau(bag, 'metal_hampe', (0, 0, 0.2090), X, 0.0140, 0.0036, 14, 6)
    e.add('masse', bag, 'fer', 34)
    bag = L.Kitbag()
    fuseau(bag, 'cuir_ruban', [-0.128, 0.142], [0.0255, 0.0255], [0.0255, 0.0255], 12)
    ruban(bag, 'cuir_ruban', -0.108, 0.124, 0.0320, 0.0036, lambda q: 0.0262 + 0 * q, 14)
    for a, b in ((-0.126, -0.104), (0.118, 0.140)):
        fil(bag, 'corde_lien', a, b, 0.0028, lambda q: 0.0262 + 0 * q, 14)
    e.add('masse', bag, 'poignee', 42)

    axes_p = np.array([w for w, _ in petites])

    def tete(t):
        c, h = fer(t, (46, 49, 57), (104, 110, 122), 1, rust=0.07, hammer=0.8)
        q = t.P - np.array([0, 0, COEUR], F)
        net = np.zeros(len(t), F)
        noyau = np.interp(-0.706 - t.P[:, 2], [0.034, 0.062, 0.100, 0.168, 0.206, 0.234], [0.0420, 0.0640, 0.0700, 0.0700, 0.0640, 0.0420])
        hors = np.hypot(t.P[:, 0], t.P[:, 1]) > noyau + 0.0016
        for w in grandes:
            d = q @ w.astype(F)
            on = d > 0.050
            r = np.abs(np.linalg.norm(q - d[:, None] * w.astype(F), axis=1))
            on = on & (r < (0.154 - d) * 0.80)
            for d0, l in ((0.0720, 0.0017), (0.0770, 0.0008), (0.1180, 0.0014)):
                net = np.maximum(net, on * L.step(l, l * 0.55, np.abs(d - d0)))
        for (w, s) in petites:
            d = (q - np.array([0, 0, s * 0.018], F)) @ w.astype(F)
            r = np.linalg.norm(q - np.array([0, 0, s * 0.018], F) - d[:, None] * w.astype(F), axis=1)
            on = (d > 0.066) & (r < (0.122 - d) * 0.85)
            net = np.maximum(net, on * L.step(0.0014, 0.0008, np.abs(d - 0.0800)))
        c, h = incruster(t, c, h, net * hors, ARGENT, 4, None, worn=0.10)
        return L.mix(c, (206, 212, 222), np.clip(t.E * 0.55, 0, 1)), h

    e.recipes = {'metal_tete': tete, 'metal_argent': lambda t: _tors(t, ARGENT, (50, 50, 56)), 'metal_hampe': lambda t: fer(t, (48, 50, 57), (104, 109, 118), 5, rust=0.10, hammer=0.7),
                 'cuir_ruban': lambda t: cuir(t, (40, 47, 60), (88, 102, 122), 6, 0.0320), 'corde_lien': lambda t: torons(t, (70, 74, 78), (166, 172, 172), 0.0056, 0.0066, 7)}
    e.fine = {'metal_tete': 1.15}


def _tors(t, metal, tarnish, seed=8):
    c, h = poli(t, *metal, seed, tarnish, 0.40)
    s = np.sin(t.S * math.tau / 0.0062 + t.V * math.tau / 0.0110)
    return c * (0.80 + 0.28 * L.step(-0.7, 0.5, s))[:, None], h + 0.0003 * s


def guet(e):
    """Masse du guet : sept ailettes d'acier à trèfles, un grenat au sommet, un ruban d'or sur la hampe, cuir rouge."""
    contour = np.vstack([De.curve([(-0.724, 0.022), (-0.732, 0.046), (-0.752, 0.060), (-0.776, 0.084), (-0.790, 0.112), (-0.804, 0.146)], 12),
                         De.curve([(-0.804, 0.146), (-0.820, 0.112), (-0.842, 0.096), (-0.872, 0.092), (-0.896, 0.100), (-0.914, 0.112)], 10)[1:],
                         De.curve([(-0.914, 0.112), (-0.922, 0.086), (-0.932, 0.058), (-0.946, 0.040), (-0.956, 0.022)], 8)[1:]])
    trous = [De.foil(3, 0.0215, 90)[::3] + [-0.806, 0.0800], De.foil(3, 0.0160, 90)[::4] + [-0.892, 0.0680], De.arc(-0.852, 0.0560, 0.0085, 0, 360, 8)[:-1]]

    fins = [De.foil(3, 0.0215, 90) + [-0.806, 0.0800], De.foil(3, 0.0160, 90) + [-0.892, 0.0680], De.arc(-0.852, 0.0560, 0.0085, 0, 360, 30)[:-1]]

    def half(z, r):
        d = bord(np.stack([z, r], 1), contour)
        plein = 0.0056
        return np.where(r > 0.030, np.clip(0.0012 + (plein - 0.0012) * np.clip(d / 0.0110, 0, 1), 0, plein), plein)
    bag = L.Kitbag()
    n = 7
    for k in range(n):
        a = math.tau * (k + 0.25) / n
        w = np.array([math.cos(a), math.sin(a), 0])
        tole(bag, 'metal_ailette', contour, half, (0, 0, 0), (Z, w, np.cross(Z, w)), trous, 0.0300, 0.0160, grads=lambda z, r: np.clip(1 - bord(np.stack([z, r], 1), contour) / 0.011, 0, 1))
    e.add('masse', bag, 'ailettes', 18)
    bag = L.Kitbag()
    fuseau(bag, 'metal_hampe', [-0.960, -0.720], [0.0300, 0.0300], [0.0300, 0.0300], 14)
    fuseau(bag, 'metal_hampe', [-0.700, -0.150], [0.0215, 0.0225], [0.0215, 0.0225], 8)
    e.add('masse', bag, 'hampe', 30)
    bag = L.Kitbag()
    O.lathe(bag, 'metal_laiton', (0, 0, -0.700), -Z, [(0.0215, -0.030), (0.0300, -0.028), (0.0315, -0.020), (0.0260, -0.014), (0.0310, -0.004), (0.0440, 0.006), (0.0455, 0.014), (0.0360, 0.022), (0.0280, 0.026)], 16, X)
    O.lathe(bag, 'metal_laiton', (0, 0, -0.954), -Z, [(0.0280, -0.002), (0.0420, 0.002), (0.0430, 0.010), (0.0320, 0.016), (0.0300, 0.022), (0.0350, 0.028), (0.0250, 0.032)], 16, X)
    for k in range(6):                                                      # six feuilles serrent le grenat
        a = math.tau * k / 6
        w = np.array([math.cos(a), math.sin(a), 0])
        P_ = np.array([w * 0.0290 - Z * 0.978, w * 0.0350 - Z * 0.992, w * 0.0330 - Z * 1.008, w * 0.0400 - Z * 1.020])
        J.section(bag, 'metal_laiton', P_, [0.0085, 0.0120, 0.0080, 0.0006], [0.0024, 0.0026, 0.0022, 0.0010], w, 6, power=1.5)
    for z0 in (-0.145,):                                                    # la rondelle qui garde la main
        q = np.arange(24)
        O.lathe(bag, 'metal_laiton', (0, 0, z0 - 0.008), Z, [(0.0220, 0.0), (0.0340, 0.0010), (0.0540, 0.0060), (0.0575, 0.0090), (0.0540, 0.0120), (0.0340, 0.0150), (0.0240, 0.0160)], 24, X, wobble=lambda t, k: 1 + 0.050 * np.cos(12 * t) * (np.asarray(k) > 0.25))
    O.lathe(bag, 'metal_laiton', (0, 0, 0.140), Z, [(0.0230, 0.0), (0.0330, 0.0020), (0.0340, 0.0080), (0.0270, 0.0130), (0.0390, 0.0230), (0.0420, 0.0330), (0.0390, 0.0430), (0.0240, 0.0560), (0.0130, 0.0620), (0.0150, 0.0700), (0.0110, 0.0790), (0.0004, 0.0830)], 16, X)
    e.add('masse', bag, 'laiton', 32)
    bag = L.Kitbag()
    O.lathe(bag, 'pierre', (0, 0, -0.976), -Z, [(0.0230, 0.0), (0.0290, 0.0120), (0.0270, 0.0280), (0.0170, 0.0480), (0.0006, 0.0640)], 8, X)
    e.add('masse', bag, 'grenat', 18)
    bag = L.Kitbag()
    fuseau(bag, 'cuir_poignee', np.linspace(-0.136, 0.142, 7), 0.0265 + 0.0022 * np.array([0, 0.5, 0.9, 1, 0.9, 0.5, 0]), 0.0265 + 0.0022 * np.array([0, 0.5, 0.9, 1, 0.9, 0.5, 0]), 12)
    e.add('masse', bag, 'poignee', 50)
    bag = L.Kitbag()
    rr = lambda z: 0.0265 + 0.0022 * np.clip(1 - ((z - 0.003) / 0.139) ** 2, 0, 1) + 0.0006
    for w in (-1, 1):
        for s0 in (0, math.pi):
            helice(bag, 'metal_filet', -0.134, 0.140, 1.5, rr, 0.0021, 4, start=s0, way=w, per=14)
    e.add('masse', bag, 'filet', 60)

    def ailette(t):
        c, h = acier(t, (86, 91, 102), (188, 195, 206), 21, rust=0.0)
        r = np.hypot(t.P[:, 0], t.P[:, 1])
        d = bord(np.stack([t.P[:, 2], r], 1), contour)
        plat = L.step(0.0105, 0.0125, d)
        bleu = L.mix((44, 51, 68), (96, 108, 132), np.clip(0.5 + 0.45 * bruit(t, 26, 3, 22), 0, 1))
        c = L.mix(c, bleu, plat * 0.85)
        filet = np.zeros(len(t), F)
        for f_, w_ in ((fins[0], 0.0020), (fins[1], 0.0017), (fins[2], 0.0015)):
            filet = np.maximum(filet, L.step(w_, w_ * 0.6, np.abs(bord(np.stack([t.P[:, 2], r], 1), f_) - 0.0034)))
        filet = np.maximum(filet, L.step(0.0009, 0.0005, np.abs(d - 0.0118)) * (r > 0.036))
        return incruster(t, c, h, filet, OR, 23, None, worn=0.08)

    def hampe(t):
        c, h = acier(t, (72, 77, 88), (160, 167, 180), 24, rust=0.0)
        a = np.arctan2(t.P[:, 1], t.P[:, 0]) / math.tau
        s = np.abs(((a + t.P[:, 2] / 0.112) % 1) - 0.5) * 0.112
        bande = L.step(0.0145, 0.0130, s)
        c = L.mix(c, L.mix((24, 34, 66), (60, 82, 132), np.clip(0.5 + 0.5 * bruit(t, 26, 3, 25), 0, 1)), bande * 0.92)
        feuille = np.abs(((a * 3 + t.P[:, 2] / 0.112 * 3) % 1) - 0.5)
        d = np.maximum(L.step(0.0012, 0.0006, np.abs(s - 0.0145)), L.step(0.0032, 0.0020, np.hypot(s, (feuille) * 0.040)))
        d = np.maximum(d, L.step(0.0010, 0.0005, np.abs(s - 0.0185)))
        return incruster(t, c, h, d, OR, 26, None, worn=0.10)

    e.recipes = {'metal_ailette': ailette, 'metal_hampe': hampe, 'metal_laiton': lambda t: poli(t, *LAITON, 27, amount=0.34), 'metal_filet': lambda t: _tors(t, OR, (70, 46, 24), 28),
                 'pierre': lambda t: verre(t, (0.004, 0.004, -0.996), (0.5, 0.6, -0.6), 0.034, seed=29), 'cuir_poignee': lambda t: cuir(t, (54, 14, 18), (112, 34, 34), 30)}
    e.fine = {'metal_ailette': 1.0}


def touline(e):
    """Pomme de touline : le gros noeud des lanceurs d'amarres, serré sur un galet, hérissé de clous de bronze ;
    une côte de baleine pour hampe."""
    c0 = np.array([0, 0, COEUR])
    r, core, n = 0.0118, 0.0540, 4
    bag = L.Kitbag()
    q = np.arange(18) / 18 * math.tau
    for a, b, c in ((X, Y, Z), (Y, Z, X), (Z, X, Y)):                       # trois nappes : chacune passe sur la suivante
        for k in range(n):
            off = (k - (n - 1) / 2) * 2 * r * 0.98
            big = (core + 2 * r) * (1 - 0.16 * (off / (n * r)) ** 2)
            rad = big - r * 0.98 * np.cos(2 * q)
            K.closed_tube(bag, 'corde', c0 + np.cos(q)[:, None] * a * rad[:, None] + np.sin(q)[:, None] * b * rad[:, None] + c * off, r, 5, c, ref=K.CORD)
    e.add('masse', bag, 'noeud', 70)
    bag = L.Kitbag()
    K.dome(bag, 'pierre_galet', c0, Z, core + r * 0.9, 1.0, 14, 6)
    K.dome(bag, 'pierre_galet', c0, -Z, core + r * 0.9, 1.0, 14, 6)
    e.add('masse', bag, 'galet', 60)
    bag = L.Kitbag()
    for sx in (-1, 1):                                                      # huit clous de bateau, aux huit coins
        for sy in (-1, 1):
            for sz in (-1, 1):
                w = L.unit(np.array([sx, sy, sz * 0.92]))
                O.lathe(bag, 'metal_clou', c0 + w * 0.060, w, [(0.0170, 0.0), (0.0175, 0.0060), (0.0150, 0.0100), (0.0120, 0.0140), (0.0070, 0.0480), (0.0005, 0.0800)], 6, Z)
    e.add('masse', bag, 'clous', 26)
    # la hampe : une côte de baleine, à peine arquée, plus forte en haut
    bag = L.Kitbag()
    pts = np.array([(0, 0, -0.900), (0, 0, -0.760), (0.004, 0, -0.600), (0.0055, 0, -0.450), (0.004, 0, -0.300), (0, 0, -0.150), (0, 0, 0.0), (0, 0, 0.140), (0, 0, 0.186)])
    P_ = L.spline(pts, 20)
    u = np.linspace(0, 1, 20)
    J.section(bag, 'os_hampe', P_, np.interp(u, [0, 0.2, 0.5, 0.8, 0.96, 1.0], [0.0245, 0.0240, 0.0205, 0.0225, 0.0265, 0.0200]), np.interp(u, [0, 0.2, 0.5, 0.8, 0.96, 1.0], [0.0225, 0.0215, 0.0180, 0.0210, 0.0250, 0.0190]), Y, 14, power=2.2)
    e.add('masse', bag, 'hampe', 60)
    bag = L.Kitbag()
    bague(bag, 'metal_bronze', -0.702, [(0.0225, 0.0), (0.0305, 0.0010), (0.0320, 0.0060), (0.0290, 0.0110), (0.0290, 0.0290), (0.0320, 0.0340), (0.0305, 0.0390), (0.0225, 0.0400)], 14)
    for z0 in (-0.420, -0.160):
        bague(bag, 'metal_bronze', z0, [(0.0195, 0.0), (0.0258, 0.0010), (0.0270, 0.0060), (0.0258, 0.0110), (0.0195, 0.0120)], 14, x=0.005 if z0 < -0.3 else 0)
    bague(bag, 'metal_bronze', 0.150, [(0.0230, 0.0), (0.0290, 0.0010), (0.0300, 0.0070), (0.0280, 0.0130), (0.0300, 0.0190), (0.0285, 0.0250), (0.0230, 0.0260)], 14)
    e.add('masse', bag, 'bronze', 32)
    bag = L.Kitbag()
    for k in range(5):                                                      # le tour mort, sous la pomme
        a = np.arange(16) / 16 * math.tau
        K.closed_tube(bag, 'corde', np.stack([np.cos(a) * (0.0300 + 0.0030 * (k % 2)), np.sin(a) * (0.0290 + 0.0030 * (k % 2)), -0.716 - k * 0.0092 + 0.0016 * np.sin(a + k)], 1), 0.0056, 5, Z, ref=K.CORD)
    # la boucle du poignet, passée dans la hampe
    boucle = L.spline([(0.020, 0, 0.170), (0.050, 0.006, 0.188), (0.060, 0.012, 0.150), (0.052, 0.014, 0.095), (0.036, 0.010, 0.070), (0.031, 0.002, 0.090)], 14)
    L.tube(bag, 'corde', boucle, 0.0042, 5, ref=K.CORD)
    e.add('masse', bag, 'corde', 70)
    bag = L.Kitbag()
    fil(bag, 'corde_goudron', -0.132, 0.140, 0.0043, lambda q: 0.0232 + 0.0018 * np.clip(1 - ((q - 0.004) / 0.136) ** 2, 0, 1), 14, smooth=True)
    e.add('masse', bag, 'poignee', 70)
    bag = L.Kitbag()
    for k, (a, z0) in enumerate(((0.4, -0.735), (2.3, -0.742), (4.4, -0.733))):   # trois petites plumes de cormoran prises dans la ligature
        w = np.array([math.cos(a), math.sin(a), 0])
        plume(bag, 'plume_noire', w * 0.033 + Z * z0, w * 0.35 + Z, w, 0.115 - 0.012 * k, 0.024, 0.0030, bend=0.010, rows=5)
    e.add('masse', bag, 'plumes', 40)

    spire = De.Dessin(0.30, 0.18, -0.70, 0, 0.0004)
    def os_grave(t):
        c, h = os_(t, (120, 98, 68), (214, 200, 166), 41, pores=0.9)
        a = np.arctan2(t.P[:, 1], t.P[:, 0] - 0.004) / math.tau
        z = t.P[:, 2]
        m = np.zeros(len(t), F)
        for z0, z1, p in ((-0.645, -0.435, 0.060), (-0.395, -0.185, 0.060)):
            on = (z > z0) & (z < z1)
            s = np.abs(((a * 1 + z / p) % 1) - 0.5) * p
            m = np.maximum(m, on * L.step(0.0011, 0.0006, np.abs(s - 0.0085)))
            k = ((a * 4 + z / p * 4) % 1) - 0.5
            m = np.maximum(m, on * L.step(0.0012, 0.0006, np.abs(s - np.abs(k) * 0.0130)) * (s < 0.0075))
            for q in (z0, z1):
                m = np.maximum(m, L.step(0.0011, 0.0006, np.abs(np.abs(z - q) - 0.0030)))
        return graver(t, c, h, m, (44, 34, 30), 0.0005, 0.88)

    e.recipes = {'pierre_galet': lambda t: frene(t, (40, 42, 46), (84, 86, 90), 42), 'metal_clou': lambda t: vert(t, seed=43, amount=0.45), 'metal_bronze': lambda t: vert(t, seed=44, amount=0.42), 'os_hampe': os_grave,
                 'corde_goudron': lambda t: torons(t, (32, 28, 27), (96, 82, 66), 0.0086, 0.0090, 45), 'plume_noire': lambda t: _plume(t)}
    e.cord('corde', (92, 74, 48), (190, 164, 118))
    e.fine = {'os_hampe': 0.9, 'pierre_galet': 0.35, 'metal_clou': 0.9}


def _plume(t):
    q = np.sin(t.S * 900 + np.abs(t.V * 200) * 2)
    c = L.mix((22, 24, 30), (58, 64, 78), np.clip(0.5 + 0.3 * q * t.fine(0.004) + 0.4 * bruit(t, 40, 3, 46), 0, 1))
    return L.mix(c, (120, 132, 150), np.clip(t.E * 0.35, 0, 1)), 0.0001 * q


CHOIX = {'numero': 55, 'element': 'La masse', 'choix': {
    1: {'titre': "L'étoile du nord", 'texte': 'Un bloc de fer à douze pointes cerclées d\'argent, au bout d\'une barre tordue à la forge.', 'fait': etoile},
    2: {'titre': 'La masse du guet', 'texte': "Sept ailettes d'acier percées de trèfles, un grenat au sommet, une hampe bleuie au ruban d'or.", 'fait': guet},
    3: {'titre': 'La pomme de touline', 'texte': "Le gros nœud des lanceurs d'amarres, serré sur un galet et hérissé de clous de bronze, sur une côte de baleine.", 'fait': touline, 'vues': {'marge': 1.22}}}}

VUES = {'pose': 'plat', 'jeu': 'mace', 'haut': 470, 'tour': [16, 0, 0], 'marge': 1.05,
        'pres': [((0, 0, -0.840), 0.185, [24, -30, 40]), ((0, 0, 0.020), 0.185, [20, 26, 40]), ((0, 0, -0.840), 0.185, [52, 38, -30])],
        'main': {'main': 'mace', 'armure': 1, 'qui': 1, 'cap': -42, 'look': [0.20, 1.10, -0.48], 'half': 0.72}}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
