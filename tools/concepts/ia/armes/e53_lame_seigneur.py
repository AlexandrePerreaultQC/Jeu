"""53. La lame du seigneur, à deux mains : la veilleuse au corbeau, la flamboyante couronnée, le rostre.
python e53_lame_seigneur.py <dossier> [choix] [brouillon]"""
from forge import *  # noqa: F401,F403


def veilleuse(e):
    """Acier noirci, une gouttière où couve une lueur de brume ; la garde est un corbeau aux ailes ouvertes."""
    long = 1.400
    d = np.concatenate([[-0.014, 0.0], np.linspace(0.06, 1.16, 13), [1.22, 1.28, 1.33, 1.37, 1.390, long]])
    demi = lambda q: pchip([-0.014, 0.0, 0.10, 0.60, 1.10, 1.28, 1.37, long], [0.0640, 0.0640, 0.0700, 0.0640, 0.0560, 0.0430, 0.0180, 0.0008], q)
    bag = L.Kitbag()
    lame(bag, 'metal_lame', d, -demi(d), demi(d), pchip([0, 0.9, 1.3, long], [0.0270, 0.0230, 0.0150, 0.0022], d),
         [(0, 0, 0), (0.12, 0.50, 0), (0.25, 0.88, 0), (0.335, 1.0, 0), (0.375, 1.0, 1.0), (0.5, 1.0, 1.0), (0.625, 1.0, 1.0), (0.665, 1.0, 0), (0.75, 0.88, 0), (0.88, 0.50, 0), (1, 0, 0)], 0.50 * L.step(1.06, 0.98, d) * L.step(0.10, 0.14, d), -0.150)
    e.add('epee_seigneur', bag, 'lame', 7)
    # la lueur : un filet au fond de chaque gouttière, coupé de runes
    bag = L.Kitbag()
    for y in (-1, 1):
        q = np.linspace(0.150, 0.990, 14)
        th = pchip([0, 0.9, 1.3, long], [0.0270, 0.0230, 0.0150, 0.0022], q) / 2 * (1 - 0.50)
        G = np.stack([np.stack([w * demi(q) * 0.238, y * (th + 0.0014), -0.150 - q], 1) for w in (-1.0, 0.0, 1.0)], 1)
        bag.grid('lueur_brume', G if y > 0 else G[:, ::-1], q, np.array([-1.0, 0.0, 1.0]) * 0.0158)
    e.add('epee_seigneur', bag, 'lueur', 60, sheets=('lueur_brume',))
    # deux ailes de corbeau : l'épaule, trois rangs de plumes qui se couvrent, les rémiges en éventail
    bag = L.Kitbag()
    for s in (-1, 1):
        os_aile = [(s * 0.012, 0, -0.1160), (s * 0.075, 0, -0.1010), (s * 0.135, 0, -0.1080), (s * 0.188, 0, -0.1340), (s * 0.214, 0, -0.1700)]
        bras = L.spline(os_aile, 16)
        J.section(bag, 'metal_plume', bras, np.interp(np.linspace(0, 1, 16), [0, 0.2, 0.8, 1], [0.0200, 0.0165, 0.0120, 0.0060]), np.interp(np.linspace(0, 1, 16), [0, 0.3, 0.8, 1], [0.0235, 0.0170, 0.0110, 0.0055]), Y, 10, power=2.2)
        for rang, (n, l0, l1, w, y0, k0, k1) in enumerate(((9, 0.092, 0.150, 0.0270, 0.0000, 0.10, 0.99), (7, 0.060, 0.082, 0.0270, 0.0062, 0.12, 0.90), (6, 0.036, 0.046, 0.0260, 0.0112, 0.14, 0.82))):
            for y in ((0,) if rang == 0 else (-1, 1)):
                for k in range(n):
                    u = k0 + (k1 - k0) * k / (n - 1)
                    foot = np.array([np.interp(u, np.linspace(0, 1, 16), bras[:, j]) for j in range(3)])
                    a = math.radians(84 - 66 * u ** 1.25)                              # de la garde vers la pointe de l'aile
                    way = np.array([s * math.cos(a), 0, -math.sin(a)])
                    ln = l0 + (l1 - l0) * math.sin(u * math.pi * 0.62)
                    plume(bag, 'metal_plume', foot + Y * (y * y0 + (0.0016 * (k % 2) if rang == 0 else 0)) - way * 0.006, way, (0.10 * s, 1.0 if y >= 0 else -1.0, 0), ln, w * (1.0 - 0.25 * u * (rang == 0)), 0.0062 if rang == 0 else 0.0050, bend=0.012 * s * (1 if y >= 0 else -1), rows=6 if rang == 0 else 5)
    # la tête, au milieu, penchée sur la lame
    fuseau(bag, 'metal_plume', np.array([-0.158, -0.155, -0.128, -0.104, -0.098]), [0.0300, 0.0350, 0.0400, 0.0375, 0.0320], [0.0200, 0.0245, 0.0285, 0.0270, 0.0240], 14, 2.6)
    e.add('epee_seigneur', bag, 'ailes', 30)
    f = volume((-0.030, 0.000, -0.240), (0.030, 0.062, -0.085), 0.0016)
    f.ell((0, 0.0240, -0.1230), (0.0215, 0.0215, 0.0290), 0.008)
    f.ell((0, 0.0320, -0.1450), (0.0185, 0.0180, 0.0230), 0.008)
    f.path([(0, 0.0335, -0.1580), (0, 0.0330, -0.1820), (0, 0.0285, -0.2030), (0, 0.0215, -0.2210)], [0.0128, 0.0100, 0.0066, 0.0020], 0.005, 16, flat=((1.0, 0, 0), 0.70))
    f.stroke([(0.0110, 0.0300, -0.1640), (0.0085, 0.0270, -0.1860), (0.0035, 0.0205, -0.2100)], 0.0022, 0.0026, both=True)
    f.ell((0.0150, 0.0375, -0.1530), (0.0070, 0.0074, 0.0074), 0.002, op='sub', both=True)
    f.ell((0.0138, 0.0372, -0.1530), (0.0056, 0.0060, 0.0060), 0.0008, both=True)
    f.stroke([(0.0060, 0.0470, -0.1640), (0.0135, 0.0455, -0.1560), (0.0175, 0.0420, -0.1440)], 0.0030, -0.0016, both=True)
    for row in range(4):
        for j in range(3):
            x0, z0 = 0.0035 + 0.0075 * j + (0.0036 if row % 2 else 0), -0.1360 + row * 0.0105
            f.stroke([(x0 - 0.0036, 0.058 - 0.0016 * j, z0), (x0, 0.058 - 0.0016 * j, z0 + 0.0058), (x0 + 0.0036, 0.056 - 0.0022 * j, z0)], 0.0017, 0.0015, both=True)
    tete = f.object('corbeau', 'metal_corbeau', 900, weight=lambda p: np.where(p[:, 2] < -0.14, 0.6, 1.0))
    e.put('epee_seigneur', tete)
    dessous = L.twin(tete, 'corbeau_dessous')
    L.place(dessous, (0, 0, 0), (0, 0, math.pi))
    e.put('epee_seigneur', dessous)
    bag = L.Kitbag()
    for s in (-1, 1):
        for y in (-1, 1):
            K.dome(bag, 'lueur_oeil', (s * 0.0168, y * 0.0378, -0.1532), (s, y * 0.35, 0), 0.0038, 0.6, 7, 2)
    r = lambda q: pchip([-0.098, 0.02, 0.10, 0.20, 0.318], [0.0320, 0.0300, 0.0312, 0.0290, 0.0275], q)
    z = np.linspace(-0.104, 0.322, 7)
    fuseau(bag, 'cuir_ruban', z, r(z), r(z) * 0.88, 10)
    ruban(bag, 'cuir_ruban', -0.092, 0.104, 0.0340, 0.0034, r, 14, 0.88)
    ruban(bag, 'cuir_ruban', 0.124, 0.306, 0.0340, 0.0034, r, 14, 0.88)
    for q in (-0.0960, 0.1140, 0.3130):
        k = float(r(q))
        bague(bag, 'metal_argent', q - 0.0090, [(k - 0.002, 0.0), (k + 0.0040, 0.0010), (k + 0.0022, 0.0040), (k + 0.0062, 0.0090), (k + 0.0022, 0.0140), (k + 0.0040, 0.0170), (k - 0.002, 0.0180)], 20, 0.90)
    e.add('epee_seigneur', bag, 'soie', 42)
    # le pommeau : un croissant de lune qui serre une pierre de brume
    bag = L.Kitbag()
    q = np.linspace(math.radians(-140), math.radians(140), 25)
    ligne = np.stack([0.0400 * np.sin(q), 0 * q, 0.3620 - 0.0330 * np.cos(q)], 1)
    epais = 0.0145 * np.cos(q / math.radians(140) * math.pi / 2) ** 0.7 + 0.0016
    J.section(bag, 'metal_argent', ligne, epais, epais * 0.95, (0, 1.0, 0), 10, power=2.4)
    e.add('epee_seigneur', bag, 'lune', 40)
    bag = L.Kitbag()
    K.ball(bag, 'lueur_pierre', (0, 0, 0.3710), 0.0215, (0, 1, 0), 8, 14)
    e.add('epee_seigneur', bag, 'pierre', 50)

    mot = De.Dessin(0.90, 0.04, 0.10, -0.02)
    x = 0.180
    for word in ('je.veille', 'je.garde', 'je.reviens'):
        signes = De.runes(word, 0.0185, gap=0.52)
        lo_ = min(s[:, 0].min() for s in signes)
        w = max(s[:, 0].max() for s in signes) - lo_
        for s in signes:
            mot.stroke(s + [x - lo_, 0], 0.0030)
        x += w + 0.046

    def lame_(t):
        q = -0.150 - t.P[:, 2]
        c, h = corroye(t, t.P[:, 0], q, demi(q), 0.74, 4, 0.052, (22, 25, 32), (78, 87, 103), 1, ((60, 66, 78), (156, 166, 182)), 4.0)
        c = c * (1 - 0.25 * L.step(0.10, 0.0, q))[:, None]
        w = np.abs(t.P[:, 0]) / np.maximum(demi(q), 1e-4)
        sillon = L.step(0.34, 0.26, w) * L.step(1.06, 0.98, q) * L.step(0.10, 0.14, q)
        return L.mix(c, (52, 108, 130), sillon * (0.45 + 0.4 * bruit(t, 22, 3, 2))), h

    def lueur(t):
        q = -0.150 - t.P[:, 2]
        x = t.P[:, 0] * np.sign(t.P[:, 1])                                             # le mot se lit sur les deux faces
        m, halo = mot.read(q, x, 0.8), mot.read(q, x, 11.0)
        pouls = 0.62 + 0.30 * np.sin(q * 17) + 0.45 * bruit(t, 20, 3, 3)
        brume = np.clip(0.30 + 0.9 * bruit(t, 34, 3, 11), 0, 1) * L.step(0.0158, 0.0055, np.abs(t.V)) * L.step(0.995, 0.80, q)
        c = L.mix((12, 18, 25), (36, 78, 96), np.clip(brume * 0.55 * pouls + halo * 1.25, 0, 1))
        c = L.mix(c, (138, 212, 232), np.clip(m * (0.75 + 0.5 * pouls), 0, 1))
        return L.mix(c, (230, 250, 255), np.clip(m * 1.4 - 0.75, 0, 1) * 0.8), 0 * q

    def plumes(t):
        c, h = fer(t, (28, 31, 39), (84, 91, 108), 4, rust=0.0, hammer=0.0)
        barbe = np.sin(t.S * 1500 + np.abs(((t.V * 90) % 2) - 1) * 6)
        c = c * (1 + 0.12 * barbe * t.fine(0.0040))[:, None]
        c = L.mix(c, (52, 76, 112), L.step(0.0, 0.7, bruit(t, 16, 3, 5)) * 0.40)
        return L.mix(c, (176, 184, 196), np.clip(t.E * 0.55, 0, 1)), h + 0.0002 * barbe

    def corbeau(t):
        c, h = fer(t, (30, 32, 39), (92, 98, 112), 4, rust=0.04, hammer=0.15)
        c = L.mix(c, (54, 74, 104), L.step(0.1, 0.7, bruit(t, 14, 3, 5)) * 0.35)
        bec = L.step(-0.160, -0.170, t.P[:, 2])
        return L.mix(c, L.mix((44, 46, 54), (128, 133, 144), np.clip(0.5 + 0.5 * t.U + 0.4 * bruit(t, 60, 2, 6), 0, 1)), np.maximum(bec * 0.8, L.step(40, 260, t.C1) * 0.25)), h

    e.recipes = {'metal_lame': lame_, 'lueur_brume': lueur, 'metal_corbeau': corbeau, 'metal_plume': plumes, 'metal_argent': lambda t: poli(t, (112, 116, 126), (214, 218, 222), 7, (36, 38, 46), 0.5),
                 'cuir_ruban': lambda t: cuir(t, (24, 28, 37), (62, 72, 90), 8, 0.0340), 'lueur_oeil': lambda t: (L.mix((90, 190, 220), (236, 252, 255), L.step(0.004, 0.0, t.S)), 0 * t.S),
                 'lueur_pierre': lambda t: (L.mix(L.mix((22, 66, 92), (96, 186, 214), np.clip(0.45 + 0.75 * bruit(t, 38, 4, 9), 0, 1)), (226, 250, 255), L.step(0.30, 0.75, bruit(t, 55, 3, 10))), 0 * t.S)}
    e.fine = {'metal_corbeau': 1.2, 'metal_plume': 0.7, 'lueur_brume': 1.4, 'lueur_pierre': 0.8}


def flamboyante(e):
    """Lame de parade à bords ondés, bleuie et dorée ; ricasso gainé de cuir, crocs de parade, couronne au pommeau."""
    long = 1.420
    onde = lambda q: 0.0085 * np.sin((q - 0.300) / 0.118 * math.tau) * L.step(0.300, 0.340, q) * L.step(1.36, 1.22, q)
    demi = lambda q: pchip([-0.014, 0.0, 0.215, 0.235, 0.262, 0.300, 0.90, 1.25, 1.36, long], [0.0330, 0.0330, 0.0350, 0.0480, 0.0540, 0.0520, 0.0450, 0.0330, 0.0170, 0.0006], q)
    d = np.concatenate([[-0.014, 0.0, 0.10, 0.200, 0.222, 0.240, 0.262, 0.285], np.linspace(0.315, 1.260, 49), [1.29, 1.33, 1.37, 1.40, long]])
    bag = L.Kitbag()
    lame(bag, 'metal_lame', d, -demi(d) + onde(d), demi(d) + onde(d), pchip([0, 0.21, 0.25, 0.9, 1.35, long], [0.0290, 0.0280, 0.0230, 0.0190, 0.0110, 0.0016], d),
         [(0, 0, 0), (0.13, 0.36, 0), (0.34, 0.78, 0), (0.5, 1.0, 0), (0.66, 0.78, 0), (0.87, 0.36, 0), (1, 0, 0)], 0, -0.150)
    e.add('epee_seigneur', bag, 'lame', 7)
    bag = L.Kitbag()
    # les crocs de parade, au-dessus du ricasso
    croc_ = np.vstack([De.curve([(0.0, -0.0300), (0.030, -0.0190), (0.062, 0.0040), (0.086, 0.0400), (0.090, 0.0700)], 30), De.curve([(0.0745, 0.0430), (0.052, 0.0220), (0.026, 0.0150), (0.0, 0.0240)], 24)])
    for s in (-1, 1):
        tole(bag, 'metal_croc', croc_, lambda px, py: np.minimum(0.0095 - 0.055 * np.clip(px - 0.02, 0, 1), 0.55 * bord(np.stack([px, py], 1), croc_) + 0.0004) , (s * 0.028, 0, -0.3930), (s * X, -Z, Y), (), 0.010, 0.007)
    e.add('epee_seigneur', bag, 'crocs', 34)
    bag = L.Kitbag()
    # la garde : longs quillons qui se courbent vers la lame et finissent en fleuron, anneaux de côté
    x = np.linspace(-1, 1, 41)
    pts = np.stack([x * 0.262, 0 * x, -0.128 - 0.062 * np.abs(x) ** 2.6], 1)
    for s in (-1, 1):
        half = pts[x * s >= 0][::s]
        u = np.linspace(0, 1, len(half))
        L.tube(bag, 'metal_or', half, 0.0172 - 0.0062 * u, 4, 0, twist=s * 34.0, flat=1.0, up=Y)
        way = L.unit(half[-1] - half[-2])
        O.lathe(bag, 'metal_or', half[-1] - way * 0.004, way, [(0.0060, -0.0070), (0.0125, -0.0050), (0.0140, 0.0), (0.0125, 0.0050), (0.0060, 0.0070)], 10, Y)
    fleur = [(-0.0070, -0.0040)] + [tuple(q) for q in De.curve([(-0.0070, 0.0060), (-0.0250, 0.0050), (-0.0310, 0.0200), (-0.0200, 0.0300), (-0.0125, 0.0230)], 26)] + [tuple(q) for q in De.curve([(-0.0110, 0.0300), (-0.0130, 0.0480), (0.0, 0.0730)], 14)]
    fleur = np.array(fleur + [(-a, b) for a, b in fleur[::-1][1:]])
    for s in (-1, 1):
        way = L.unit(np.array([s * 0.262, 0, -0.062 * 2.6]))
        tole(bag, 'metal_or', fleur, lambda px, py: 0.0018 + np.minimum(0.55 * bord(np.stack([px, py], 1), fleur), 0.0056), (s * 0.2600, 0, -0.1885), (np.cross(Y, way), way, Y), (), 0.0075, 0.0050)
    for y in (-1, 1):                                                                   # l'anneau de côté, torsadé
        a = np.linspace(-0.5 * math.pi, 1.5 * math.pi, 25)[:-1]
        K.closed_tube(bag, 'metal_or', np.stack([0.0480 * np.sin(a), y * (0.0200 + 0.0250 * (1 + np.cos(a)) * 0.92), -0.128 - 0.0150 * (1 + np.cos(a))], 1), 0.0062, 8, X)
        rivet(bag, 'verre_rubis', (0, y * 0.0165, -0.1290), (0, y, 0), 0.0125, 0.55, 12)
        bague(bag, 'metal_or', -0.1290, [(0.0125, 0.0)] * 2, 6)
        O.lathe(bag, 'metal_or', (0, y * 0.0140, -0.1290), (0, y, 0), [(0.0185, 0.0), (0.0185, 0.0036), (0.0160, 0.0056), (0.0136, 0.0050)], 18, X)
    fuseau(bag, 'metal_or', np.array([-0.158, -0.156, -0.128, -0.100, -0.098]), [0.0350, 0.0385, 0.0400, 0.0350, 0.0310], [0.0165, 0.0195, 0.0215, 0.0250, 0.0230], 12, 3.2)
    # une bague au bout de la gaine du ricasso
    fuseau(bag, 'metal_or', np.array([-0.3520, -0.3500, -0.3440, -0.3420]), [0.0340, 0.0385, 0.0385, 0.0340], [0.0150, 0.0190, 0.0190, 0.0150], 12, 3.2)
    e.add('epee_seigneur', bag, 'garde', 34)
    bag = L.Kitbag()
    fuseau(bag, 'cuir_ricasso', np.array([-0.158, -0.170, -0.250, -0.335, -0.345]), [0.0362, 0.0372, 0.0372, 0.0378, 0.0368], [0.0170, 0.0178, 0.0172, 0.0172, 0.0165], 16, 3.0)
    r = lambda q: pchip([-0.098, 0.02, 0.112, 0.125, 0.21, 0.318], [0.0290, 0.0305, 0.0322, 0.0322, 0.0282, 0.0262], q)
    z = np.linspace(-0.100, 0.320, 12)
    fuseau(bag, 'velours', z, r(z), r(z) * 0.90, 14)
    for w in (-1, 1):                                                                   # galon d'or en losanges, clouté
        for s in (0, 1):
            q = np.linspace(0, 1, 38)
            a = w * q * math.tau * 2.5 + s * math.pi
            zz = -0.094 + 0.406 * q
            rr = r(zz) + 0.0004
            L.tube(bag, 'metal_galon', np.stack([rr * np.cos(a), rr * 0.90 * np.sin(a), zz], 1), 0.0046, 4, flat=0.30, up=np.stack([-np.sin(a), np.cos(a), 0 * a], 1))
    for k in range(1, 10):
        zz = -0.094 + 0.406 * k / 10
        for s in (0, 1):
            a = math.tau * 2.5 * k / 10 * 0 + (math.pi / 2 if k % 2 else 0) + s * math.pi
            rivet(bag, 'metal_or', (float(r(zz)) * 1.03 * math.cos(a), float(r(zz)) * 0.93 * math.sin(a), zz), (math.cos(a), math.sin(a), 0), 0.0052, 0.6, 7)
    for q in (-0.0930, 0.3150):
        k = float(r(q))
        bague(bag, 'metal_or', q - 0.0065, [(k - 0.002, 0.0), (k + 0.0040, 0.0008), (k + 0.0058, 0.0065), (k + 0.0040, 0.0122), (k - 0.002, 0.0130)], 20, 0.92)
    e.add('epee_seigneur', bag, 'soie', 36)
    # le pommeau couronné
    bag = L.Kitbag()
    O.lathe(bag, 'metal_or', (0, 0, 0.3190), Z, [(0.0230, 0.0), (0.0300, 0.0040), (0.0350, 0.0120), (0.0372, 0.0200), (0.0362, 0.0250), (0.0385, 0.0265), (0.0385, 0.0330), (0.0362, 0.0345), (0.0340, 0.0345)], 28, X)
    O.lathe(bag, 'velours', (0, 0, 0.3530), Z, [(0.0330, 0.0), (0.0345, 0.0100), (0.0300, 0.0230), (0.0180, 0.0330), (0.0006, 0.0370)], 16, X)
    for k in range(8):                                                                  # huit fleurons sur le cercle
        a = math.tau * k / 8
        out = np.array([math.cos(a), math.sin(a), 0])
        side = np.array([-math.sin(a), math.cos(a), 0])
        tall = 0.030 if k % 2 == 0 else 0.019
        feuille = np.array([(-0.0085, 0.0), (-0.0060, 0.35 * tall), (-0.0100, 0.60 * tall), (-0.0040, 0.70 * tall), (0.0, tall), (0.0040, 0.70 * tall), (0.0100, 0.60 * tall), (0.0060, 0.35 * tall), (0.0085, 0.0)])
        tole(bag, 'metal_or', feuille, lambda px, py: 0.0012 + np.minimum(0.4 * bord(np.stack([px, py], 1), feuille), 0.0014), out * 0.0370 + Z * 0.3515, (side, Z, out), (), 0.02, 0.0)
        rivet(bag, 'verre_rubis' if k % 2 else 'metal_or', out * 0.0385 + Z * 0.3488, out, 0.0040, 0.6, 7)
    K.ball(bag, 'metal_or', (0, 0, 0.3930), 0.0085, Z, 5, 10)
    e.add('epee_seigneur', bag, 'couronne', 36)

    vigne = De.Dessin(0.12, 0.72, -0.06, 0.0)                                           # ronces et couronne dorées sur le bleu
    y = np.linspace(0.270, 0.690, 300)
    for s in (0, math.pi):
        vigne.stroke(np.stack([0.0125 * np.sin((y - 0.27) / 0.105 * math.pi + s) * L.step(0.70, 0.62, y), y], 1), 0.0019)
    for k in range(8):
        y0 = 0.2960 + k * 0.0525
        w = 1 if k % 2 else -1
        for s in (-1, 1):
            vigne.stroke(De.curve([(s * 0.0125, y0), (s * 0.0190, y0 + 0.0060), (s * 0.0225, y0 + 0.0170)], 14), np.linspace(0.0016, 0.0004, 13))
            for p in De.petals(3, 0.0085, 0.0050, 0.05, 90 - 40 * s):
                vigne.area(p + [s * 0.0150, y0 + 0.0240])
    vigne.stroke([(-0.046, 0.2640), (0.046, 0.2640)], 0.0022).stroke([(-0.046, 0.2585), (0.046, 0.2585)], 0.0010)

    def lame_(t):
        q = -0.150 - t.P[:, 2]
        x = t.P[:, 0] - onde(q)
        c, h = acier(t, (82, 87, 98), (184, 191, 202), 21)
        bleu = L.step(0.760, 0.560, q + 0.05 * bruit(t, 18, 2, 22)) * L.step(0.2570, 0.2590, q) * L.step(0.80, 0.70, t.G)
        c = L.mix(c, c * np.array([0.26, 0.30, 0.48], F), bleu * 0.92)
        m, m3 = vigne.read(x, q), vigne.read(x, q, 4.0)
        return incruster(t, c, h, m, OR, 23, m3, worn=0.10)

    def galon(t):
        c, h = torons(t, (120, 82, 34), (238, 196, 108), 0.0050, 0.0040, 24, True)
        return c, h

    e.recipes = {'metal_lame': lame_, 'metal_croc': lambda t: acier(t, (70, 75, 86), (160, 167, 180), 25), 'metal_or': lambda t: poli(t, *OR, 26, (66, 42, 22), 0.40),
                 'verre_rubis': lambda t: (L.mix((196, 26, 40), (64, 6, 18), np.clip(t.S / 0.018 + 0.2 * bruit(t, 70, 2, 27), 0, 1)), 0 * t.S), 'cuir_ricasso': lambda t: cuir(t, (52, 14, 18), (108, 34, 34), 28, 0.0),
                 'velours': lambda t: cuir(t, (58, 10, 18), (118, 26, 36), 29, 0.0), 'metal_galon': galon}
    e.fine = {'metal_or': 1.1, 'metal_galon': 0.7}


def rostre(e):
    """Le rostre d'un monstre du large, ses dents ferrées de bronze, monté sur un manche de vergue."""
    long = 1.380
    d = np.linspace(-0.05, long, 24)
    demi = lambda q: pchip([-0.05, 0.0, 0.10, 0.80, 1.25, 1.34, long], [0.0430, 0.0460, 0.0480, 0.0380, 0.0270, 0.0210, 0.0070], q)
    ep = lambda q: pchip([-0.05, 0.10, 0.80, 1.30, long], [0.0360, 0.0360, 0.0270, 0.0180, 0.0080], q)
    bag = L.Kitbag()
    lame(bag, 'os_rostre', d, -demi(d), demi(d), ep(d), [(0, 0.34, 0), (0.05, 0.62, 0), (0.18, 0.86, 0), (0.30, 0.80, 0), (0.36, 0.72, 0), (0.44, 0.96, 0), (0.5, 1.0, 0), (0.56, 0.96, 0), (0.64, 0.72, 0), (0.70, 0.80, 0), (0.82, 0.86, 0), (0.95, 0.62, 0), (1, 0.34, 0)], 0, -0.140)
    e.add('epee_seigneur', bag, 'lame', 30)
    bag = L.Kitbag()
    rnd = np.random.default_rng(12)
    dents = []
    for k in range(13):
        q = 0.150 + k * 0.0930
        for s in (-1, 1):
            q1 = q + rnd.uniform(-0.010, 0.010) + (0.018 if s > 0 else 0)
            ln = (0.082 - 0.030 * (k / 12) ** 1.3) * rnd.uniform(0.90, 1.08) * (0.55 if (k, s) in ((4, 1), (9, -1)) else 1.0)
            lean = 0.30 + 0.25 * k / 12
            foot = np.array([s * (float(demi(q1)) - 0.012), 0, -0.140 - q1])
            way = L.unit(np.array([s * 1.0, 0, -lean]))
            u = np.array([0.10, 0.36, 0.68, 0.90, 1.0])
            P_ = foot + way * (u * (ln + 0.012))[:, None] - Z * (0.010 * u ** 2)[:, None]
            big = np.interp(u, [0, 0.2, 0.6, 0.88, 1.0], [0.0150, 0.0145, 0.0105, 0.0048, 0.0005]) * (1.05 - 0.25 * k / 12)
            J.section(bag, 'os_dent', P_, big, big * 0.42, Y, 6, power=1.7)
            dents.append((s, q1))
            if (k, s) not in ((4, 1), (9, -1)) and k % 2 == 0:                          # une sur deux est coiffée de bronze
                u = np.array([0.52, 0.72, 0.92, 1.05])
                P_ = foot + way * (u * (ln + 0.012))[:, None] - Z * (0.010 * u ** 2)[:, None]
                big2 = np.interp(u, [0, 0.2, 0.6, 0.88, 1.0, 1.05], [0.0150, 0.0145, 0.0105, 0.0058, 0.0028, 0.0004]) * (1.05 - 0.25 * k / 12) + 0.0016
                J.section(bag, 'metal_dent', P_, big2, big2 * 0.48, Y, 6, power=1.7)
    e.add('epee_seigneur', bag, 'dents', 48)
    bag = L.Kitbag()
    # trois bandes de bronze rivetées, une plaque au pied
    for q in (0.075, 0.520, 0.985):
        w, h = float(demi(q)) + 0.0035, float(ep(q)) / 2 + 0.0030
        z = -0.140 - q + np.array([0.0170, 0.0165, 0.0120, -0.0120, -0.0165, -0.0170])
        fuseau(bag, 'metal_bronze', z, w + np.array([-0.003, 0.0, 0.0022, 0.0022, 0.0, -0.003]), h + np.array([-0.003, 0.0, 0.0016, 0.0016, 0.0, -0.003]), 18, 3.4)
        for y in (-1, 1):
            for s in (-1, 0, 1):
                rivet(bag, 'metal_bronze', (s * w * 0.60, y * (h * (0.96 if s else 1.0) + 0.0012), -0.140 - q), (0, y, 0), 0.0058, 0.6, 6)
    # la garde : deux bois flottés croisés, liés de cordage
    e.add('epee_seigneur', bag, 'bandes', 34)
    bag = L.Kitbag()
    for s, y in ((-1, 0.0150), (1, -0.0150)):
        q = np.linspace(-1, 1, 15)
        P_ = np.stack([q * 0.196, y + 0 * q, -0.1230 - 0.0440 * s * q - 0.0240 * np.abs(q) ** 2.4], 1)
        rr = 0.0175 - 0.0050 * np.abs(q) ** 1.5 + 0.0016 * np.sin(q * 9 + s)
        L.tube(bag, 'bois_flotte', P_, rr, 9)
    e.add('epee_seigneur', bag, 'garde', 50)
    bag = L.Kitbag()
    for a in (-1, 1):                                                                   # le croisillon de cordage
        for k in range(4):
            u = L.unit(np.array([a * 1.0, 0, -0.9]))
            v = Y
            c = np.array([0, 0, -0.1230]) + np.cross(u, v) * (k - 1.5) * 0.0100
            q = np.arange(14) / 14 * math.tau
            pw = lambda x: np.sign(x) * np.abs(x) ** 0.62
            K.closed_tube(bag, 'corde', c + pw(np.cos(q))[:, None] * u * 0.0470 + pw(np.sin(q))[:, None] * v * (0.0400 + 0.002 * a), 0.0056, 5, np.cross(u, v), ref=K.CORD)
    r = lambda q: pchip([-0.100, 0.02, 0.12, 0.22, 0.330], [0.0300, 0.0275, 0.0295, 0.0270, 0.0290], q)
    e.add('epee_seigneur', bag, 'croisillon', 60)
    bag = L.Kitbag()
    z = np.linspace(-0.110, 0.345, 12)
    fuseau(bag, 'bois_manche', z, r(z), r(z) * 0.92, 12)
    e.add('epee_seigneur', bag, 'manche', 50)
    bag = L.Kitbag()
    fil(bag, 'corde_noire', -0.074, 0.096, 0.0047, lambda q: r(q) * 1.0, 14, 0.95, smooth=True)
    fil(bag, 'corde_noire', 0.150, 0.290, 0.0047, lambda q: r(q) * 1.0, 14, 0.95, smooth=True)
    for zz in (0.123,):
        for k in (-1, 1):
            bague(bag, 'metal_bronze', zz + k * 0.011 - 0.005, [(0.026, 0.0), (0.0345, 0.0012), (0.0355, 0.005), (0.0345, 0.0088), (0.026, 0.010)], 16, 0.94)
    e.add('epee_seigneur', bag, 'liens', 46)
    # le pommeau : une vertèbre
    f = volume((-0.070, -0.070, 0.290), (0.070, 0.070, 0.445), 0.0021)
    f.path([(0, 0, 0.334), (0, 0, 0.362), (0, 0, 0.386)], [0.0350, 0.0270, 0.0350], 0.006, 12)
    f.ell((0, 0, 0.4330), (0.0330, 0.0330, 0.0190), 0.004, op='sub')
    for k, ln in ((0, 0.050), (1, 0.043), (2, 0.043)):
        a = math.radians(90 + 120 * k)
        u = np.array([math.cos(a), math.sin(a), 0])
        f.path([u * 0.022 + Z * 0.372, u * 0.040 + Z * 0.374, u * (0.012 + ln) + Z * 0.384], [0.0120, 0.0085, 0.0062], 0.007, 10, flat=((0, 0, 1.0), 0.80))
    ob = f.object('vertebre', 'os_vertebre', 1000)
    e.put('epee_seigneur', ob)

    grave = De.Dessin(0.10, 1.40, -0.05, 0.0)                                           # le serpent de mer, gravé tout du long
    y = np.linspace(0.135, 0.940, 400)
    corps = 0.0150 * np.sin((y - 0.135) / 0.115 * math.pi)
    large = np.interp(y, [0.135, 0.20, 0.80, 0.94], [0.0015, 0.0070, 0.0078, 0.0070])
    haut = np.stack([corps + large / 2, y], 1)
    bas = np.stack([corps - large / 2, y], 1)
    grave.stroke(haut, 0.0014).stroke(bas, 0.0014)
    for k in range(0, 400, 7):
        grave.stroke([haut[k], (haut[k] + bas[k]) / 2 + [0, 0.0040], bas[k]], 0.0007)
    for k in range(20, 380, 9):
        grave.stroke([haut[k], haut[k] + [0.0042, 0.0020]], 0.0009)
    tete = De.curve([(corps[-1] + 0.0036, 0.940), (corps[-1] + 0.0080, 0.955), (corps[-1] + 0.0050, 0.978), (corps[-1] - 0.0020, 0.990), (corps[-1] - 0.0030, 0.972), (corps[-1] - 0.0100, 0.968), (corps[-1] - 0.0060, 0.950)], 50, True)
    grave.stroke(tete, 0.0014, 1, True).disk(corps[-1] + 0.0015, 0.9620, 0.0015)

    plein = De.Dessin(0.10, 1.40, -0.05, 0.0, 0.0006)
    plein.area(np.vstack([haut, bas[::-1]])).area(tete)
    De_corps = plein.read

    def os_grave(t):
        q = -0.140 - t.P[:, 2]
        c, h = os_(t, (120, 98, 70), (214, 198, 166), 31, pores=0.6)
        m = grave.read(t.P[:, 0], q, 0.6) * (np.abs(t.N[:, 1]) > 0.3)
        ventre = De_corps(t.P[:, 0], q) * (np.abs(t.N[:, 1]) > 0.3)
        c = L.mix(c, (96, 72, 50), ventre * 0.55)
        c, h = graver(t, c, h, m, (32, 26, 26), 0.0005, 0.92)
        pied = np.zeros(len(t), F)
        for s, q1 in dents:                                                             # la gencive séchée au pied des dents
            pied = np.maximum(pied, np.exp(-(((q - q1) / 0.017) ** 2 + ((np.abs(t.P[:, 0]) - demi(q)) / 0.013) ** 2)) * (np.sign(t.P[:, 0]) == s))
        return L.mix(c, (92, 58, 44), pied * 0.55), h

    e.recipes = {'os_rostre': os_grave, 'os_dent': lambda t: os_(t, (152, 128, 92), (232, 220, 192), 32, axis=0, pores=0.4), 'metal_dent': lambda t: vert(t, (120, 86, 48), (224, 180, 108), 33, amount=0.26),
                 'metal_bronze': lambda t: vert(t, seed=34, amount=0.52), 'bois_flotte': lambda t: frene(t, (92, 84, 74), (172, 162, 146), 35, axis=0, rings=70, crack=0.9), 'bois_manche': lambda t: frene(t, (70, 58, 46), (134, 114, 90), 36),
                 'corde_noire': lambda t: torons(t, (38, 32, 28), (104, 88, 68), 0.0094, 0.0090, 37), 'os_vertebre': lambda t: os_(t, (92, 74, 52), (186, 170, 138), 38, pores=1.0)}
    e.cord('corde', (84, 70, 48), (182, 160, 120))
    e.fine = {'os_rostre': 1.1, 'bois_flotte': 0.8, 'bois_manche': 0.6}


CHOIX = {'numero': 53, 'element': 'La lame du seigneur', 'choix': {
    1: {'titre': 'La veilleuse', 'texte': "Acier noirci où couve une lueur de brume, un corbeau aux ailes ouvertes pour garde, un croissant de lune au pommeau.", 'fait': veilleuse},
    2: {'titre': 'La flamboyante', 'texte': 'Lame de cour aux bords ondés, bleuie et couverte de ronces d\'or, crocs de parade, pommeau couronné.', 'fait': flamboyante},
    3: {'titre': 'Le rostre', 'texte': "L'arme d'un monstre du large : vingt-six dents, une sur deux coiffée de bronze, un serpent gravé dans l'os.", 'fait': rostre}}}

VUES = {'pose': 'plat', 'jeu': 'lordblade', 'haut': 560, 'tour': [18, 0, 0], 'marge': 1.05,
        'pres': [((0, 0, -0.42), 0.27, [22, -14, 38]), ((0, 0, -0.12), 0.235, [24, -26, 38]), ((0, 0, 0.25), 0.170, [22, 44, 38])],
        'main': {'main': 'lordblade', 'armure': 1, 'qui': 1, 'cap': -42, 'look': [0.10, 1.10, -0.40], 'half': 1.10}}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
