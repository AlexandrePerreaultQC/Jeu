"""51. La dague : scramasaxe à dos brisé, miséricorde à rondelles, croc de morse gravé.
python e51_dague.py <dossier> [choix] [brouillon]"""
from forge import *  # noqa: F401,F403

BASE = -0.082            # où la lame quitte la garde (m)


def scramasaxe(e):
    """Un seul tranchant, dos épais qui casse vers la pointe ; barres tordues au milieu, runes d'argent."""
    d = np.array([-0.010, 0.0, 0.05, 0.11, 0.17, 0.23, 0.272, 0.290, 0.320, 0.360, 0.400, 0.435, 0.462, 0.478])
    dos = pchip([-0.010, 0.0, 0.20, 0.275, 0.290, 0.400, 0.478], [-0.0290, -0.0290, -0.0335, -0.0345, -0.0335, -0.0120, 0.0135], d)
    fil_ = pchip([-0.010, 0.0, 0.18, 0.300, 0.400, 0.455, 0.478], [0.0265, 0.0270, 0.0330, 0.0375, 0.0330, 0.0220, 0.0140], d)
    bag = L.Kitbag()
    lame(bag, 'metal_lame', d, dos, fil_, pchip([-0.01, 0.10, 0.30, 0.45, 0.478], [0.0150, 0.0150, 0.0130, 0.0070, 0.0016], d),
         [(0, 0.80, 0), (0.05, 1.0, 0), (0.33, 1.0, 0), (0.37, 0.88, 0), (0.62, 0.66, 0), (0.82, 0.38, 0), (1, 0, 0)], 0, BASE)
    e.add('dague', bag, 'lame', 7)
    bag = L.Kitbag()
    # la soie : ivoire de bois de cerf au bout, chêne noir au milieu, plaques d'argent entre eux
    z = np.array([-0.090, -0.084, -0.070, -0.055, -0.048])
    fuseau(bag, 'corne_bout', z, [0.0290, 0.0305, 0.0300, 0.0275, 0.0262], [0.0180, 0.0192, 0.0195, 0.0200, 0.0200], 20, 2.3)
    z = np.linspace(-0.046, 0.088, 9)
    fuseau(bag, 'bois_soie', z, pchip([-0.046, 0.02, 0.088], [0.0250, 0.0218, 0.0245], z), pchip([-0.046, 0.02, 0.088], [0.0205, 0.0190, 0.0205], z), 16, 2.3)
    z = np.array([0.090, 0.098, 0.108, 0.119, 0.129, 0.1355, 0.1390, 0.1402])
    fuseau(bag, 'corne_bout', z, [0.0250, 0.0272, 0.0294, 0.0302, 0.0288, 0.0240, 0.0150, 0.0040], [0.0205, 0.0213, 0.0221, 0.0222, 0.0208, 0.0170, 0.0105, 0.0030], 20, 2.3)
    for a in (-0.0915, -0.0475, 0.0885):
        z = a + np.array([-0.0022, -0.0020, 0.0020, 0.0022])
        w, h = {-0.0915: (0.0325, 0.0215), -0.0475: (0.0275, 0.0222), 0.0885: (0.0268, 0.0224)}[a]
        fuseau(bag, 'metal_argent', z, [w - 0.002, w, w, w - 0.002], [h - 0.002, h, h, h - 0.002], 20, 2.3)
    e.add('dague', bag, 'manche', 34)
    bag = L.Kitbag()
    fil(bag, 'corde_lien', -0.026, 0.062, 0.0019, lambda z: pchip([-0.046, 0.02, 0.088], [0.0250, 0.0218, 0.0245], z), 12, 0.88)
    for s in (-1, 1):                                                      # le lien se perd sous deux bagues d'argent
        z = (-0.026 if s < 0 else 0.062) + np.array([-0.0036, -0.0030, 0.0030, 0.0036])
        fuseau(bag, 'metal_argent', z, 0.0242 + np.array([0, 0.0016, 0.0016, 0]), 0.0212 + np.array([0, 0.0016, 0.0016, 0]), 14, 2.3)
    rivet(bag, 'metal_argent', (0, 0, 0.1400), (0, 0, 1.0), 0.0085, 0.6, 10)
    e.add('dague', bag, 'liens', 40)

    ruban_ = De.Dessin(0.075, 0.30, -0.0375, 0.0)                          # filet d'argent et mot de runes, au ras du dos
    axe = lambda q: pchip([0.0, 0.20, 0.275], [-0.0185, -0.0212, -0.0212], q)
    q = np.linspace(0.016, 0.270, 40)
    ruban_.stroke(np.stack([axe(q) - 0.0058, q], 1), 0.0010).stroke(np.stack([axe(q) + 0.0058, q], 1), 0.0010)
    for x in (0.016, 0.270):
        ruban_.stroke([(axe(x) - 0.0058, x), (axe(x) + 0.0058, x)], 0.0010)
    for s in De.runes('brume.garde.mes.pas', 0.0078, gap=0.62):                      # il se lit la pointe à droite
        ruban_.stroke(np.stack([axe(s[:, 0] + 0.142) + s[:, 1], s[:, 0] + 0.142], 1), 0.00125)

    def lame_(t):
        x, q = t.P[:, 0], BASE - t.P[:, 2]
        left = pchip([-0.010, 0.0, 0.20, 0.275, 0.290, 0.400, 0.478], [-0.0290, -0.0290, -0.0335, -0.0345, -0.0335, -0.0120, 0.0135], q)
        right = pchip([-0.010, 0.0, 0.18, 0.300, 0.400, 0.455, 0.478], [0.0265, 0.0270, 0.0330, 0.0375, 0.0330, 0.0220, 0.0140], q)
        w = right - left
        c, h = corroye(t, x - (left + 0.60 * w), q, w / 2, 0.40, 3, 0.022, seed=11, run=5.0)
        plat = np.abs(t.F[:, 1]) > 0.6
        c, h = incruster(t, c, h, ruban_.read(x, q) * plat, ARGENT, 12, ruban_.read(x, q, 3.5) * plat, worn=0.18)
        return c * (1 - 0.35 * L.step(0.012, 0.0, q))[:, None], h

    def chene(t):
        return frene(t, (34, 28, 26), (82, 64, 50), 13, rings=120, crack=0.5)

    def bois_cerf(t):
        c, h = os_(t, (142, 116, 84), (222, 206, 172), 14, pores=0.7)
        k = np.arctan2(t.P[:, 1] / 0.0195, t.P[:, 0] / 0.0300) / math.tau      # une ligne de points et cercles, à la gouge
        for z0 in (-0.0700, 0.1140):
            u = (k * 12) % 1 - 0.5
            r = np.hypot(u / 12 * math.tau * 0.027, t.P[:, 2] - z0)
            m = np.maximum(L.step(0.0010, 0.0006, np.abs(r - 0.0044)), L.step(0.0016, 0.0011, r))
            c, h = graver(t, c, h, m, (52, 36, 26), 0.0006)
        return c, h

    e.recipes = {'metal_lame': lame_, 'bois_soie': chene, 'corne_bout': bois_cerf, 'metal_argent': lambda t: poli(t, *ARGENT, 15, (44, 44, 50), 0.45),
                 'corde_lien': lambda t: torons(t, (54, 62, 74), (128, 142, 156), 0.0038, 0.0058, 16)}
    e.fine = {'metal_lame': 1.15, 'corne_bout': 1.2}


def misericorde(e):
    """Lame à quatre pans creux, faite pour les défauts des armures ; deux rondelles godronnées, cuir rouge."""
    d = np.concatenate([[-0.012, 0.0, 0.004], np.linspace(0.03, 0.40, 9), [0.425, 0.445, 0.462, 0.474]])
    w = pchip([-0.012, 0.0, 0.05, 0.30, 0.40, 0.445, 0.474], [0.0215, 0.0215, 0.0205, 0.0150, 0.0128, 0.0075, 0.0004], d)
    h = pchip([-0.012, 0.0, 0.05, 0.30, 0.40, 0.445, 0.474], [0.0230, 0.0230, 0.0220, 0.0180, 0.0170, 0.0100, 0.0006], d)
    bag = L.Kitbag()
    lame(bag, 'metal_lame', d, -w, w, h, [(0, 0, 0), (0.10, 0.10, 0), (0.30, 0.34, 0.35), (0.42, 0.62, 0.35), (0.5, 1.0, 0), (0.58, 0.62, 0.35), (0.70, 0.34, 0.35), (0.90, 0.10, 0), (1, 0, 0)], L.step(0.44, 0.38, d) * L.step(0.0, 0.03, d), BASE - 0.022)
    e.add('dague', bag, 'lame', 9)
    bag = L.Kitbag()
    lobe = lambda n, k0: (lambda t, k: 1 - 0.105 * np.abs(np.sin(t * n / 2)) ** 0.8 * k0[k])
    # la rondelle de garde, godronnée, sous une embase carrée
    bague(bag, 'metal_laiton', -0.099, [(0.004, 0.0), (0.0270, 0.0), (0.0300, 0.0020), (0.0520, 0.0034), (0.0560, 0.0064), (0.0560, 0.0088), (0.0500, 0.0118), (0.0300, 0.0140), (0.0250, 0.0165), (0.004, 0.0165)], 48)
    O.lathe(bag, 'metal_godron', (0, 0, -0.1012), (0, 0, 1.0), [(0.0200, 0.0), (0.0300, 0.0008), (0.0470, 0.0022), (0.0490, 0.0040)], 48, X, wobble=lobe(16, [0.3, 0.8, 1.0, 1.0]))
    z = np.array([-0.117, -0.1160, -0.1060, -0.0995])
    fuseau(bag, 'metal_laiton', z, [0.0205, 0.0235, 0.0255, 0.0285], [0.0135, 0.0160, 0.0185, 0.0220], 8, 8.0)
    # la rondelle du pommeau et son grenat
    bague(bag, 'metal_laiton', 0.106, [(0.004, 0.0), (0.0235, 0.0), (0.0265, 0.0030), (0.0440, 0.0052), (0.0480, 0.0080), (0.0480, 0.0104), (0.0430, 0.0136), (0.0290, 0.0170), (0.0200, 0.0190), (0.004, 0.0195)], 48)
    O.lathe(bag, 'metal_godron', (0, 0, 0.1262), (0, 0, -1.0), [(0.0175, -0.0040), (0.0290, 0.0010), (0.0395, 0.0062), (0.0415, 0.0085)], 48, X, wobble=lobe(16, [0.3, 0.8, 1.0, 1.0]))
    bague(bag, 'metal_laiton', 0.1240, [(0.0165, 0.0), (0.0165, 0.0044), (0.0150, 0.0060), (0.0125, 0.0060)], 20)
    e.add('dague', bag, 'laiton', 32)
    bag = L.Kitbag()
    O.lathe(bag, 'verre_grenat', (0, 0, 0.1270), (0, 0, 1.0), [(0.0138, 0.0), (0.0128, 0.0050), (0.0098, 0.0092), (0.0052, 0.0116), (0.0004, 0.0122)], 14, X)
    z = np.linspace(-0.083, 0.107, 13)
    r = lambda q: pchip([-0.083, -0.030, 0.035, 0.107], [0.0200, 0.0222, 0.0236, 0.0205], q)
    fuseau(bag, 'cuir_soie', z, r(z), r(z) * 0.94, 8)
    for s in range(4):                                                     # quatre fils de laiton montent en hélice
        q = np.linspace(0, 1, 34)
        a = q * math.tau * 1.25 + s * math.pi / 2
        zz = -0.081 + 0.186 * q
        rr = r(zz) * octo(a) + 0.0007
        torsade(bag, 'metal_fil', np.stack([rr * np.cos(a), rr * 0.95 * np.sin(a), zz], 1), 0.0016, 700.0, 4, 0)
    e.add('dague', bag, 'soie', 30)

    vigne = De.Dessin(0.05, 0.20, 0.0, 0.0)                                # le pied de la lame, doré : des quatre-feuilles dans leurs losanges
    pas = 0.0150
    for k in range(6):
        y0 = 0.012 + k * pas
        w0 = 0.0182 - 0.0006 * k
        vigne.stroke([(0.0024, y0), (w0, y0 + pas / 2), (0.0024, y0 + pas), (0.0024, y0)], 0.0008, 1, True)
        vigne.area(De.foil(4, 0.0040) + [0.0078, y0 + pas / 2])
        vigne.disk(0.0078, y0 + pas / 2, 0.0012, 0.0)
        vigne.disk(w0 - 0.0012, y0 + pas * 0.02, 0.0011)
    vigne.stroke([(0.0, 0.0085), (0.020, 0.0085)], 0.0014).stroke([(0.0, 0.1045), (0.017, 0.1045)], 0.0010)
    for x in np.linspace(0.003, 0.0150, 4):
        vigne.stroke([(x - 0.0020, 0.1050), (x, 0.1130 - 0.12 * x), (x + 0.0020, 0.1050)], 0.0008)

    def lame_(t):
        q = BASE - 0.022 - t.P[:, 2]
        c, h = acier(t, (104, 109, 118), (204, 210, 218), 21, rust=0.0)
        creux = L.step(0.55, 0.25, t.G) * L.step(0.04, 0.16, t.G)
        c = c * (1 - 0.20 * creux)[:, None]
        x = np.abs(t.P[:, 0])
        m = vigne.read(x, q)
        pied = L.step(0.1055, 0.1040, q) * L.step(0.0005, 0.0015, x)
        c = L.mix(c, c * np.array([0.52, 0.54, 0.62], F), pied * 0.8)
        return incruster(t, c, h, m, OR, 22, vigne.read(x, q, 3.0), worn=0.12)

    def laiton(t):
        c, h = poli(t, *LAITON, 23, amount=0.32)
        r_ = np.hypot(t.P[:, 0], t.P[:, 1])
        a = np.arctan2(t.P[:, 1], t.P[:, 0])
        perle = np.zeros(len(t), F)                                         # un rang de perles au bord des rondelles
        for r0, n in ((0.0525, 64), (0.0445, 54)):
            b = ((a / math.tau * n) % 1 - 0.5) * math.tau * r0 / n
            perle = np.maximum(perle, L.step(0.0022, 0.0010, np.hypot(b, r_ - r0)) * (np.abs(t.N[:, 2]) > 0.4))
        c = L.mix(c * (1 - 0.35 * L.step(0.0042, 0.0026, np.minimum(np.abs(r_ - 0.0525), np.abs(r_ - 0.0445))) * (np.abs(t.N[:, 2]) > 0.4) * (1 - perle))[:, None], (250, 220, 150), perle * 0.55)
        return c, h + 0.0009 * perle

    e.recipes = {'metal_lame': lame_, 'metal_laiton': laiton, 'metal_godron': lambda t: poli(t, *LAITON, 24, amount=0.55), 'verre_grenat': lambda t: verre(t, (0, 0, 0.127), Z, 0.0138, seed=25),
                 'cuir_soie': lambda t: cuir(t, (52, 14, 18), (104, 32, 32), 26), 'metal_fil': lambda t: poli(t, *LAITON, 27, amount=0.2)}
    e.fine = {'verre_grenat': 1.4, 'metal_laiton': 1.15, 'metal_fil': 0.6}


def croc(e):
    """Une défense de morse affûtée, son fil bordé de bronze ; une tête de phoque au pommeau."""
    n = 18
    d = np.linspace(0, 1, n) ** 0.92 * 0.490 - 0.012
    axe = lambda q: pchip([-0.012, 0.10, 0.25, 0.38, 0.478], [0.0, 0.0020, 0.0135, 0.0400, 0.0760], q) - 0.012
    demi = lambda q: pchip([-0.012, 0.03, 0.16, 0.30, 0.42, 0.478], [0.0265, 0.0275, 0.0262, 0.0200, 0.0100, 0.0008], q)
    ep = lambda q: pchip([-0.012, 0.03, 0.16, 0.30, 0.42, 0.478], [0.0340, 0.0330, 0.0270, 0.0190, 0.0100, 0.0012], q)
    bag = L.Kitbag()
    lame(bag, 'os_croc', d, axe(d) - demi(d), axe(d) + demi(d) * 0.72, ep(d), [(0, 0, 0), (0.04, 0.42, 0), (0.13, 0.76, 0), (0.30, 0.98, 0), (0.45, 1.0, 0), (0.62, 0.90, 0), (0.80, 0.66, 0), (0.93, 0.44, 0), (1.0, 0.36, 0)], 0, BASE)
    # le fil de bronze, dentelé là où on l'a martelé
    q = np.linspace(0.028, 0.480, 24)
    dent = 0.0011 * np.sin(np.arange(24) * 2.1) * (np.arange(24) < 22)
    lame(bag, 'metal_fil', q, axe(q) + demi(q) * 0.60 - 0.0015, axe(q) + demi(q) * (0.70 + 0.30 * L.step(0.028, 0.050, q)) + 0.0030 * L.step(0.028, 0.060, q) * (q < 0.478) + dent, np.maximum(ep(q) * 0.66 + 0.0034, 0.0018), [(0, 0.9, 0), (0.18, 1.0, 0), (0.45, 0.94, 0), (0.72, 0.45, 0), (1, 0, 0)], 0, BASE)
    e.add('dague', bag, 'lame', 24)
    bag = L.Kitbag()
    for k in np.linspace(0.055, 0.365, 6):                                 # ses rivets
        x = float(axe(k) + demi(k) * 0.68)
        for s in (-1, 1):
            rivet(bag, 'metal_bronze', (x, s * (float(ep(k)) * 0.33 + 0.0012), BASE - k), (0, s, 0), 0.0032, 0.7, 7)
    # une virole de bronze à deux lobes tient lieu de garde
    x = np.linspace(-1, 1, 13)
    pts = np.stack([x * 0.050, 0 * x, BASE + 0.002 + 0.020 * np.abs(x) ** 2.4], 1)
    J.section(bag, 'metal_bronze', pts, 0.0100 - 0.0030 * np.abs(x) + 0.0050 * (np.abs(x) > 0.92), 0.0195 - 0.0110 * np.abs(x) ** 0.8, (0, 1.0, 0), 10, power=2.4)
    bague(bag, 'metal_bronze', BASE + 0.004, [(0.0235, 0.0), (0.0275, 0.002), (0.0275, 0.010), (0.0240, 0.013)], 16, 0.86)
    z = np.linspace(-0.066, 0.092, 9)
    r = lambda q_: pchip([-0.066, 0.0, 0.05, 0.092], [0.0218, 0.0205, 0.0222, 0.0196], q_)
    fuseau(bag, 'cuir_requin', z, r(z) * 1.04, r(z) * 0.94, 14, 2.2)
    e.add('dague', bag, 'garde', 36)
    bag = L.Kitbag()
    for a, b in ((-0.066, -0.040), (0.066, 0.092)):                        # bouts pris dans la ficelle goudronnée
        fil(bag, 'corde_bout', a, b, 0.0026, lambda q_: r(q_) * 1.02, 12, 0.92)
    e.add('dague', bag, 'liens', 40)
    # la tête de phoque, tournée vers l'arrière, taillée dans une dent
    f = volume((-0.036, -0.032, -0.048), (0.036, 0.036, 0.046), 0.0010)
    f.path([(0, 0, 0.024), (0, 0.001, 0.010), (0, 0.004, -0.006)], [0.0165, 0.0200, 0.0215], 0.004, 10)
    f.ell((0, 0.0060, -0.0130), (0.0215, 0.0205, 0.0210), 0.008)                     # le crâne
    f.ell((0, -0.0015, -0.0300), (0.0125, 0.0100, 0.0115), 0.006)                    # le museau
    f.ell((0.0062, -0.0035, -0.0345), (0.0072, 0.0066, 0.0070), 0.003, both=True)    # les babines
    f.ell((0, 0.0032, -0.0405), (0.0046, 0.0032, 0.0032), 0.0015)                    # la truffe
    f.ell((0.0112, 0.0105, -0.0265), (0.0056, 0.0060, 0.0056), 0.0025, op='sub', both=True)
    f.ell((0.0104, 0.0098, -0.0250), (0.0050, 0.0052, 0.0050), 0.0006, both=True)    # l'œil, rond et doux
    f.stroke([(0.0090, 0.0175, -0.0270), (0.0140, 0.0160, -0.0240), (0.0180, 0.0125, -0.0195)], 0.0022, -0.0009, both=True)
    f.stroke([(0, -0.0010, -0.0415), (0, -0.0060, -0.0400), (0.0050, -0.0088, -0.0365), (0.0105, -0.0075, -0.0310)], 0.0011, 0.0011, both=True)
    f.ell((0.0195, 0.0070, -0.0080), (0.0022, 0.0030, 0.0022), 0.001, op='sub', both=True)
    for k in range(3):                                                     # la fourrure, en plis de gouge
        f.stroke([(0.004, 0.0262 - k * 0.0005, 0.002 + k * 0.009), (0.014, 0.0190 - k * 0.0006, 0.006 + k * 0.009), (0.0205, 0.0060, 0.004 + k * 0.009), (0.0190, -0.0080, 0.008 + k * 0.008)], 0.0014, 0.0010, both=True)
    ob = f.object('phoque', 'os_phoque', 1100, weight=lambda p: np.where(p[:, 2] < -0.012, 0.55, 1.0))
    L.place(ob, (0, 0, 0.114), (0, math.pi, 0))
    e.put('dague', ob)

    marin = De.Dessin(0.10, 0.50, -0.05, 0.0, 0.00018)                     # gravé à l'aiguille, noirci au goudron
    def le_long(P, at, high):                                              # (long, travers) sur la courbe de la dent
        P = np.asarray(P, float)
        q_ = at + P[:, 0] * high
        return np.stack([axe(q_) + P[:, 1] * high, q_], 1)
    baleine = De.curve([(0.0, 0.05), (0.18, 0.26), (0.50, 0.34), (0.95, 0.27), (1.30, 0.10), (1.52, 0.06), (1.70, 0.24), (1.80, 0.34), (1.78, 0.12), (1.88, -0.12), (1.66, -0.02), (1.48, -0.05), (1.20, -0.14), (0.80, -0.24), (0.40, -0.24), (0.10, -0.12)], 160, True)
    marin.stroke(le_long(baleine, 0.120, 0.036), 0.00075, 1, True)
    for k in np.linspace(0.12, 0.95, 9):                                   # les plis du ventre
        marin.stroke(le_long([(k, -0.10), (k + 0.12, -0.22 + 0.06 * abs(k - 0.5))], 0.120, 0.036), 0.0005)
    marin.stroke(le_long(De.curve([(0.05, 0.0), (0.25, 0.02), (0.42, -0.06)], 20), 0.120, 0.036), 0.0006)
    marin.disk(*le_long([(0.44, 0.06)], 0.120, 0.036)[0], 0.0008)
    for s in (-1, 1):                                                      # son souffle
        marin.stroke(le_long(De.curve([(0.22, 0.32), (0.16 + 0.02 * s, 0.50), (0.12 + 0.16 * s, 0.58), (0.08 + 0.24 * s, 0.48)], 20), 0.120, 0.036), 0.0006)
    for row in range(3):                                                   # les vagues sous elle, puis des étoiles
        x_ = np.linspace(0.200 + 0.010 * row, 0.285 - 0.008 * row, 60)
        marin.stroke(np.stack([axe(x_) + 0.0055 - 0.0050 * row + 0.0017 * np.sin((x_ - 0.2) * 520 + row), x_], 1), 0.0006)
    for x_, y_, r_ in ((0.305, 0.002, 0.0042), (0.330, -0.003, 0.0030), (0.350, 0.001, 0.0022), (0.090, 0.004, 0.0040), (0.070, -0.006, 0.0026)):
        for k in range(3):
            v = np.array([math.cos(k * math.pi / 3), math.sin(k * math.pi / 3)]) * r_
            marin.stroke([(float(axe(x_)) + y_ - v[1], x_ - v[0]), (float(axe(x_)) + y_ + v[1], x_ + v[0])], 0.0005)
    for q_ in (0.018, 0.024, 0.052):
        w = float(demi(q_))
        marin.stroke([(float(axe(q_)) - w, q_), (float(axe(q_)) + w * 0.66, q_)], 0.0009 if q_ < 0.05 else 0.0006)
    for k in range(9):
        x_ = float(axe(0.038)) - 0.022 + k * 0.0050
        marin.stroke([(x_, 0.028), (x_ + 0.0025, 0.048), (x_ + 0.0050, 0.028)], 0.0006)

    def ivoire(t):
        q_ = BASE - t.P[:, 2]
        c, h = os_(t, (164, 136, 98), (236, 224, 196), 31, pores=0.25)
        x_ = (t.P[:, 0] - axe(q_)) / np.maximum(demi(q_), 1e-4)
        c = L.mix(c, (196, 172, 128), L.step(0.25, 0.0, np.abs(x_ + 0.12)) * 0.25)     # le cœur de la dent se devine
        c = L.mix(c, (108, 74, 44), np.clip(L.step(0.05, -0.012, q_) * 0.6 + L.step(-0.80, -1.0, x_) * 0.22, 0, 1))
        c, h = graver(t, c, h, marin.read(t.P[:, 0], q_, 0.6) * (np.abs(t.N[:, 1]) > 0.35), (34, 28, 28), 0.0004, 0.92)
        return L.mix(c, (246, 240, 222), L.step(0.40, 0.478, q_) * 0.4), h

    traits = [[(0.0030, -0.0046, -0.0405), (0.0070, -0.0072, -0.0372), (0.0112, -0.0070, -0.0318), (0.0142, -0.0046, -0.0262)], [(0, 0.0004, -0.0436), (0, -0.0046, -0.0428)]]
    traits += [[(0.0075, -0.0030 + 0.0022 * k, -0.0400), (0.0130, -0.0040 + 0.0034 * k, -0.0350), (0.0170, -0.0046 + 0.0046 * k, -0.0290)] for k in range(-1, 2)]        # moustaches
    traits += [[(0.0055, 0.0170, -0.0285), (0.0105, 0.0182, -0.0245), (0.0155, 0.0160, -0.0200)]]                                                                         # arcades
    traits += [[(0.0010, 0.0268, -0.004 + 0.008 * k), (0.0115, 0.0228, -0.001 + 0.008 * k), (0.0190, 0.0120, -0.003 + 0.008 * k), (0.0212, 0.0010, 0.001 + 0.008 * k)] for k in range(3)]
    traits = [L.spline(np.array(p) * [1, 1, -1] + [0, 0, 0.114], 14) for p in traits]

    def phoque(t):
        c, h = os_(t, (118, 94, 66), (204, 184, 150), 32, pores=0.5)
        P_ = np.abs(t.P * np.array([1, 0, 0], F)) + t.P * np.array([0, 1, 1], F)
        near = np.min([L.seg_dist(P_, l)[0] for l in traits], axis=0)
        c, h = graver(t, c, h, L.step(0.0010, 0.0004, near + 0.0002 * bruit(t, 200, 2, 40)), (44, 32, 28), 0.0004, 0.85)
        oeil = L.step(0.0086, 0.0078, np.linalg.norm(P_ - np.array([0.0104, 0.0098, 0.1390], F), axis=1))
        c = L.mix(c, (24, 21, 24), oeil * 0.95)
        c = L.mix(c, (240, 236, 224), L.step(0.0019, 0.0013, np.linalg.norm(P_ - np.array([0.0126, 0.0142, 0.1448], F), axis=1)) * 0.9)
        nez = L.step(0.0050, 0.0036, np.linalg.norm(P_ - np.array([0, 0.0034, 0.1550], F), axis=1))
        return L.mix(c, (46, 34, 30), nez * 0.85), h

    e.recipes = {'os_croc': ivoire, 'os_phoque': phoque, 'metal_fil': lambda t: vert(t, seed=33, amount=0.46), 'metal_bronze': lambda t: vert(t, seed=34, amount=0.55),
                 'cuir_requin': lambda t: galuchat(t, (40, 58, 64), (132, 154, 152), 0.0030, 35), 'corde_bout': lambda t: torons(t, (46, 38, 32), (116, 98, 76), 0.0052, 0.0066, 36)}
    e.fine = {'os_croc': 1.25, 'os_phoque': 1.3, 'metal_bronze': 0.9}


CHOIX = {'numero': 51, 'element': 'La dague', 'choix': {
    1: {'titre': 'Le scramasaxe', 'texte': "Un dos épais qui casse vers la pointe, trois barres d'acier tordues ensemble, un serment en runes d'argent.", 'fait': scramasaxe},
    2: {'titre': 'La miséricorde', 'texte': 'La dague du guet : une aiguille à quatre pans pour les défauts des armures, deux rondelles de laiton, un grenat.', 'fait': misericorde},
    3: {'titre': 'Le croc de morse', 'texte': 'Une défense affûtée au fil de bronze, une baleine gravée à l\'aiguille, un phoque au pommeau.', 'fait': croc}}}

VUES = {'pose': 'plat', 'jeu': 'dagger', 'haut': 340, 'tour': [18, 0, 0],
        'pres': [((0, 0, -0.20), 0.125, [22, -14, 38]), ((0, 0, -0.005), 0.108, [24, -28, 38]), ((0, 0, 0.02), 0.108, [-22, 205, 38])],
        'main': {'main': 'dagger', 'armure': 1, 'qui': 1, 'cap': -42, 'look': [0.24, 1.10, -0.28], 'half': 0.48}}
CHOIX['choix'][2]['vues'] = {'pres': [((0, 0, -0.20), 0.125, [22, -14, 38]), ((0, 0, -0.02), 0.115, [24, -40, 38]), ((0, 0, 0.055), 0.090, [24, 48, 38])]}
CHOIX['choix'][3]['vues'] = {'pres': [((0, 0, -0.24), 0.125, [20, -10, 30]), ((0, 0, -0.02), 0.110, [24, -30, 38]), ((0, 0, 0.118), 0.058, [22, 60, 24])]}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
