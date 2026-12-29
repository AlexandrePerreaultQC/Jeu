"""59. Le sabre d'abordage : la langue de brume, le braquemart du guet, le sabre à la coquille.
python e59_sabre.py <dossier> [choix] [brouillon]   (le tranchant regarde vers +x)"""
from forge import *  # noqa: F401,F403

Z0 = -0.058             # la naissance de la lame


def soie(bag, mat, a=-0.056, b=0.118, fat=1.0):
    """La poignée, un peu renflée au milieu, cambrée comme celle d'un sabre. Rend son rayon."""
    r = lambda q: fat * pchip([-0.060, -0.02, 0.03, 0.08, 0.125], [0.0200, 0.0225, 0.0232, 0.0205, 0.0195], q)
    z = np.linspace(a, b, 8)
    fuseau(bag, mat, z, r(z), r(z) * 0.86, 12, 2.3)
    return r


def langue(e):
    """Lame courbe à contre-pointe, trempe ondée comme une brume ; garde de fer tordu mordue par un loup."""
    long = 0.765
    c = lambda q: 0.014 * np.sin(np.clip(q / long, 0, 1) * math.pi * 0.86) - 0.050 * (q / long) ** 2.6
    d = np.concatenate([[-0.012, 0.0], np.linspace(0.05, 0.56, 9), [0.60, 0.64, 0.68, 0.715, 0.742, 0.757, long]])
    dos = lambda q: c(q) - pchip([-0.012, 0.0, 0.50, 0.575, 0.65, 0.72, long], [0.0195, 0.0200, 0.0205, 0.0215, 0.0130, 0.0060, 0.0004], q)
    fil_ = lambda q: c(q) + pchip([-0.012, 0.0, 0.20, 0.55, 0.68, 0.74, long], [0.0205, 0.0210, 0.0230, 0.0240, 0.0185, 0.0085, 0.0004], q)
    bag = L.Kitbag()
    lame(bag, 'metal_lame', d, dos(d), fil_(d), pchip([0, 0.4, 0.7, long], [0.0165, 0.0135, 0.0090, 0.0014], d), DOS, 0.52 * L.step(0.60, 0.52, d) * L.step(0.02, 0.05, d), Z0)
    e.add('sabre', bag, 'lame', 9)
    bag = L.Kitbag()
    fuseau(bag, 'metal_garde', [-0.0740, -0.0720, -0.0600, -0.0500, -0.0480], [0.0255, 0.0300, 0.0320, 0.0290, 0.0240], [0.0130, 0.0175, 0.0215, 0.0215, 0.0170], 12, 2.8)
    # la branche : une barre carrée tordue, du quillon arrière à la gueule du loup
    P_ = L.spline([(-0.078, 0, -0.088), (-0.060, 0, -0.070), (-0.030, 0, -0.061), (0.026, 0, -0.061), (0.058, 0, -0.052), (0.074, 0, -0.020), (0.078, 0, 0.030), (0.077, 0, 0.080), (0.069, 0, 0.112), (0.050, 0, 0.1265), (0.028, 0, 0.1290)], 46)
    u = np.linspace(0, 1, 46)
    L.tube(bag, 'metal_garde', P_, np.interp(u, [0, 0.06, 0.25, 0.7, 1.0], [0.0050, 0.0082, 0.0090, 0.0080, 0.0058]), 4, 0, twist=5.5 * math.tau, up=Y)
    O.lathe(bag, 'metal_garde', P_[0] + (0.002, 0, 0.002), P_[0] - P_[1], [(0.0060, -0.0060), (0.0105, -0.0040), (0.0125, 0.0020), (0.0100, 0.0080), (0.0030, 0.0110)], 10, Y)
    e.add('sabre', bag, 'garde', 28)
    # le loup : il tient la branche dans sa gueule
    c0 = np.array([-0.002, 0, 0.1400])
    at = lambda f_, y, h_: (c0[0] + f_, y, c0[2] + h_)                      # f_ : vers le museau (+x) ; h_ : vers le crâne (+z)
    f = volume((-0.050, -0.040, 0.088), (0.064, 0.040, 0.188), 0.0013)
    f.path([at(0.002, 0, -0.0270), at(0.001, 0, -0.0200), at(-0.002, 0, -0.008)], [0.0232, 0.0230, 0.0226], 0.006, 10, flat=((0, 1.0, 0), 0.93))
    f.ell(at(-0.002, 0, 0.004), (0.0245, 0.0225, 0.0200), 0.007)                                                      # le crâne
    f.path([at(0.012, 0, 0.0065), at(0.028, 0, 0.0050), at(0.043, 0, 0.0040)], [0.0135, 0.0112, 0.0092], 0.0050, 14, flat=((0, 1.0, 0), 0.90))
    f.ell(at(0.0480, 0, 0.0085), (0.0046, 0.0066, 0.0044), 0.0012)                                                  # la truffe
    f.path([at(0.002, 0, -0.0170), at(0.020, 0, -0.0215), at(0.037, 0, -0.0220)], [0.0125, 0.0088, 0.0062], 0.0040, 12, flat=((0, 1.0, 0), 0.92))
    for s in (-1, 1):
        f.path([at(0.004, s * 0.0085, 0.0205), at(0.013, s * 0.0110, 0.0180), at(0.021, s * 0.0085, 0.0135)], [0.0050, 0.0058, 0.0030], 0.0030, 8)   # l'arcade
        f.ell(at(0.0165, s * 0.0150, 0.0100), (0.0058, 0.0040, 0.0036), 0.0010, op='sub')
        f.ell(at(0.0050, s * 0.0175, -0.0060), (0.0120, 0.0075, 0.0100), 0.0040)                                    # la joue
        f.path([at(-0.006, s * 0.0130, 0.0170), at(-0.018, s * 0.0185, 0.0290), at(-0.029, s * 0.0200, 0.0370)], [0.0088, 0.0066, 0.0008], 0.0030, 40, flat=((0.6, 0, -0.8), 0.50))
        f.path([at(-0.006, s * 0.0170, 0.0235), at(-0.019, s * 0.0220, 0.0330)], [0.0036, 0.0010], 0.0010, 30, op='sub')
        for k, (a_, h_, y_, l_) in enumerate(((0.004, -0.0120, 0.0205, 0.017), (-0.006, -0.0060, 0.0215, 0.020), (-0.014, 0.0030, 0.0190, 0.021), (-0.004, -0.0190, 0.0190, 0.018), (-0.014, -0.0110, 0.0185, 0.021), (-0.0205, -0.0040, 0.0130, 0.022))):
            f.path([at(a_, s * y_, h_), at(a_ - 0.0065, s * (y_ + 0.0030), h_ - l_ * 0.6), at(a_ - 0.0090, s * (y_ + 0.0010), h_ - l_)], [0.0056, 0.0036, 0.0003], 0.0014, 20, flat=((0, 1.0, 0), 0.60))
    for h_ in (0.0060, -0.0070, -0.0200):                                    # la crinière du dos
        f.path([at(-0.0215, 0, h_), at(-0.0285, 0, h_ - 0.0100), at(-0.0270, 0, h_ - 0.0200)], [0.0056, 0.0036, 0.0003], 0.0014, 20, flat=((1.0, 0, 0), 0.70))
    e.put('sabre', f.object('loup', 'metal_loup', 2100, weight=lambda p: np.where(p[:, 0] > 0.004, 0.70, 1.0)))
    bag = L.Kitbag()
    for s in (-1, 1):
        for x0, h_, w_ in ((0.0415, -0.0040, -1), (0.0350, -0.0165, 1), (0.0300, -0.0052, -1)):    # les crocs
            pique(bag, 'metal_argent', at(x0, s * 0.0068, h_), (0.05, 0, w_), 0.0024, 0.0085 if x0 > 0.032 else 0.0055, 5, X, 0.62, 0.5)
        K.dome(bag, 'metal_argent', at(0.0176, s * 0.0116, 0.0092), (0.45, s, -0.05), 0.0017, 0.8, 7, 2)
    r = soie(bag, 'cuir_ruban', -0.052, 0.104)
    ruban(bag, 'cuir_ruban', -0.040, 0.090, 0.0250, 0.0028, r, 14, 0.86)
    for z0 in (-0.0480, 0.0885):
        fil(bag, 'metal_filet', z0, z0 + 0.0100, 0.0017, lambda q: r(q) * 1.03, 14, 0.88)
    e.add('sabre', bag, 'poignee', 42)

    mot = De.Dessin(0.40, 0.03, 0.06, -0.015)
    for s in De.runes('langue.de.brume', 0.0085, 0.225, 0, 0.60):
        mot.stroke(s, 0.0013)

    def lame_(t):
        q = Z0 - t.P[:, 2]
        k = np.clip((t.P[:, 0] - dos(q)) / np.maximum(fil_(q) - dos(q), 1e-4), 0, 1)       # 0 au dos, 1 au fil
        c_, h = acier(t, (58, 63, 73), (120, 128, 141), 1, rust=0.0)
        onde = 0.66 + 0.050 * np.sin(q * 95 + 2.2 * bruit(t, 9, 2, 2)) + 0.075 * bruit(t, 26, 4, 3)
        vif, _ = acier(t, (118, 125, 137), (204, 210, 219), 4, rust=0.0)
        trempe = L.step(-0.030, 0.030, k - onde)
        c_ = L.mix(c_, vif, trempe)
        c_ = L.mix(c_, (222, 228, 236), np.exp(-(((k - onde) / 0.030) ** 2)) * 0.55)
        nues = np.clip(bruit(t, 40, 4, 5) * 1.6 - 0.15, 0, 1) * (1 - trempe) * L.step(0.32, 0.55, k)
        c_ = L.mix(c_, (150, 160, 174), nues * 0.45)
        haut_ = t.P[:, 0] - (dos(q) + 0.205 * (fil_(q) - dos(q)))
        m = mot.read(q, haut_ * np.sign(t.P[:, 1]) * -1) * (np.abs(haut_) < 0.007)
        return incruster(t, c_, h, m, ARGENT, 6, None, worn=0.06)

    def loup_(t):
        c_, h = fer(t, (44, 47, 55), (102, 108, 120), 7, rust=0.0, hammer=0.0)
        poil = strie(t, 900, 900, 70, 8)
        c_ = c_ * (1 + 0.16 * poil)[:, None]
        c_ = L.mix(c_, (22, 24, 30), np.clip(L.step(-60, -500, t.C1) * 0.7 + (1 - t.O) * 0.45, 0, 0.85))
        truffe = L.step(0.0062, 0.0050, L.seg_dist(t.P, np.array([at(0.0480, -0.004, 0.0090), at(0.0480, 0.004, 0.0090)]))[0])
        c_ = L.mix(c_, (20, 21, 26), truffe * 0.8)
        return L.mix(c_, (176, 183, 196), L.step(500, 1900, t.C1) * 0.30), h * 0.5 + 0.00006 * poil

    e.recipes = {'metal_lame': lame_, 'metal_garde': lambda t: fer(t, (46, 49, 57), (106, 112, 124), 9, rust=0.04, hammer=0.5), 'metal_loup': loup_, 'metal_argent': lambda t: poli(t, *ARGENT, 10, (44, 44, 50), 0.35),
                 'cuir_ruban': lambda t: cuir(t, (40, 47, 60), (88, 102, 122), 11, 0.0260), 'metal_filet': lambda t: torons(t, (112, 116, 126), (222, 226, 230), 0.0034, 0.0042, 12, True)}
    e.fine = {'metal_loup': 1.1}


def braquemart(e):
    """Large lame de fauchon bleuie, coquille de laiton godronnée, branche moulurée, une tour crénelée pour pommeau."""
    long = 0.760
    d = np.concatenate([[-0.012, 0.0], np.linspace(0.06, 0.52, 8), [0.56, 0.60, 0.64, 0.68, 0.715, 0.742, long]])
    dos = lambda q: pchip([-0.012, 0.0, 0.30, 0.52, 0.56, 0.62, 0.68, 0.73, long], [-0.0200, -0.0205, -0.0230, -0.0290, -0.0290, -0.0160, 0.0010, 0.0140, 0.0205], q)
    fil_ = lambda q: pchip([-0.012, 0.0, 0.12, 0.35, 0.55, 0.66, 0.73, long], [0.0205, 0.0210, 0.0240, 0.0360, 0.0470, 0.0440, 0.0330, 0.0212], q)
    bag = L.Kitbag()
    lame(bag, 'metal_lame', d, dos(d), fil_(d), pchip([0, 0.4, 0.7, long], [0.0160, 0.0125, 0.0090, 0.0014], d), DOS, 0.50 * L.step(0.55, 0.47, d) * L.step(0.02, 0.05, d), Z0)
    e.add('sabre', bag, 'lame', 9)
    bag = L.Kitbag()
    O.lathe(bag, 'metal_laiton', (0.0080, 0, -0.0680), Z, [(0.0160, -0.0030), (0.0340, -0.0010), (0.0500, 0.0070), (0.0585, 0.0170), (0.0600, 0.0215), (0.0570, 0.0220), (0.0480, 0.0125), (0.0330, 0.0045), (0.0160, 0.0030)], 28, X,
            wobble=lambda t, k: (1 + 0.24 * np.cos(t) ** 2) * (1 + 0.045 * np.cos(14 * t) * (np.abs(np.asarray(k) - 0.5) < 0.36)))
    fuseau(bag, 'metal_laiton', [-0.0800, -0.0780, -0.0700, -0.0560, -0.0480, -0.0460], [0.0245, 0.0280, 0.0300, 0.0290, 0.0270, 0.0230], [0.0130, 0.0160, 0.0200, 0.0210, 0.0205, 0.0165], 12, 2.8)
    P_ = L.spline([(0.050, 0, -0.054), (0.072, 0, -0.034), (0.078, 0, 0.010), (0.075, 0, 0.060), (0.060, 0, 0.104), (0.034, 0, 0.126), (0.016, 0, 0.128)], 20)
    u = np.linspace(0, 1, 20)
    J.section(bag, 'metal_laiton', P_, np.interp(u, [0, 0.42, 0.5, 0.58, 1.0], [0.0085, 0.0060, 0.0115, 0.0060, 0.0065]), np.interp(u, [0, 0.42, 0.5, 0.58, 1.0], [0.0050, 0.0042, 0.0060, 0.0042, 0.0045]), Y, 8, power=2.6)
    q_ = L.spline([(-0.040, 0, -0.058), (-0.060, 0, -0.062), (-0.076, 0, -0.080)], 7)
    J.section(bag, 'metal_laiton', q_, np.array([0.0070, 0.0062, 0.0056, 0.0052, 0.0058, 0.0090, 0.0030]), np.array([0.0060, 0.0055, 0.0050, 0.0048, 0.0052, 0.0070, 0.0026]), Y, 8)
    # la tour : socle, fût à huit pans, encorbellement, créneaux
    O.lathe(bag, 'metal_laiton', (0, 0, 0.1140), Z, [(0.0180, 0.0), (0.0235, 0.0012), (0.0245, 0.0060), (0.0205, 0.0100)], 16, X)
    O.lathe(bag, 'metal_laiton', (0, 0, 0.1220), Z, [(0.0200, 0.0), (0.0190, 0.0040), (0.0180, 0.0220), (0.0225, 0.0290), (0.0225, 0.0360), (0.0165, 0.0360), (0.0165, 0.0330), (0.0004, 0.0330)], 8, L.unit(np.array([1.0, 0.4142, 0])))
    for k in range(8):
        a = math.tau * (k + 0.5) / 8 + math.radians(22.5)
        w = np.array([math.cos(a), math.sin(a), 0])
        CP.box(bag, 'metal_laiton', w * 0.0186 + Z * 0.1610, (0.0028, 0.0046, 0.0046), (w, np.cross(Z, w), Z))
    e.add('sabre', bag, 'laiton', 32)
    bag = L.Kitbag()
    r = soie(bag, 'cuir_poignee', -0.050, 0.118, 1.04)
    e.add('sabre', bag, 'poignee', 50)
    bag = L.Kitbag()
    for w_ in (-1, 1):
        helice(bag, 'metal_filet', -0.047, 0.114, 2.5, lambda q: r(q) + 0.0005, 0.0017, 4, 0.86, way=w_, per=12)
    e.add('sabre', bag, 'filet', 50)

    or_ = De.Dessin(0.44, 0.10, 0.0, -0.05)
    centre = lambda q: (dos(q) * 0.42 + fil_(q) * 0.58)
    q = np.linspace(0.070, 0.330, 260)
    ampl = 0.0095 * np.interp(q, [0.07, 0.10, 0.28, 0.33], [0.2, 1, 1, 0.1])
    or_.stroke(np.stack([q, ampl * np.sin((q - 0.07) / 0.044 * math.pi)], 1), 0.0016)
    for k in range(6):
        q0 = 0.0920 + 0.0440 * k
        s = 1 if k % 2 == 0 else -1
        or_.stroke(De.spiral(q0 + 0.0060, -s * 0.0010, 0.0062, 1.5, math.pi / 2 * s, -s), 0.0013)
        for p in De.petals(3, 0.0080, 0.0046, 0.08, 90 * s):
            or_.area(p + [q0 + 0.0020, s * 0.0110])
    tour = np.array([(-0.0100, 0.0), (0.0100, 0.0), (0.0100, 0.0190), (0.0122, 0.0190), (0.0122, 0.0275), (0.0072, 0.0275), (0.0072, 0.0235), (0.0026, 0.0235), (0.0026, 0.0275), (-0.0026, 0.0275), (-0.0026, 0.0235), (-0.0072, 0.0235), (-0.0072, 0.0275), (-0.0122, 0.0275), (-0.0122, 0.0190), (-0.0100, 0.0190)])
    or_.area(tour[:, ::-1] * 0.95 + [0.0310, 0]).area(np.array([(0.0, -0.0026), (0.0, 0.0026), (0.0075, 0.0026), (0.0105, 0.0), (0.0075, -0.0026)]) * 0.95 + [0.0310, 0], 0.0)

    def lame_(t):
        q = Z0 - t.P[:, 2]
        c_, h = acier(t, (78, 83, 94), (180, 187, 199), 21, rust=0.0)
        k = np.clip((t.P[:, 0] - dos(q)) / np.maximum(fil_(q) - dos(q), 1e-4), 0, 1)
        fin = 0.345 + 0.020 * np.sin(k * 9)
        champ = L.step(fin + 0.010, fin - 0.010, q) * L.step(0.84, 0.81, k) * L.step(0.010, 0.013, q)
        c_ = L.mix(c_, bleui(t, 22), champ * 0.95)
        m = or_.read(q, t.P[:, 0] - centre(q))
        m = np.maximum(m, L.step(0.0010, 0.0005, np.abs(k - 0.835) * (fil_(q) - dos(q))) * (q < fin) * (q > 0.012))
        m = np.maximum(m, L.step(0.0014, 0.0007, np.abs(q - fin)) * (k < 0.84))
        return incruster(t, c_, h, m, OR, 23, None, worn=0.08)

    def laiton_(t):
        c_, h = poli(t, *LAITON, 24, amount=0.32)
        porte = L.step(0.0040, 0.0034, np.hypot(t.P[:, 0], (t.P[:, 2] - 0.1330) * 0.7)) * (np.abs(t.P[:, 1]) > 0.012) * (np.abs(t.P[:, 2] - 0.1330) < 0.008)
        a = np.arctan2(t.P[:, 1], t.P[:, 0] - 0.008)
        rayon = np.cos(14 * a) * (t.P[:, 2] < -0.040) * (np.hypot(t.P[:, 0] - 0.008, t.P[:, 1]) > 0.030)
        c_ = c_ * (1 - 0.30 * L.step(0.2, -0.8, rayon) * (rayon != 0))[:, None]
        return L.mix(c_, (40, 28, 20), porte * 0.9), h + 0.0004 * rayon

    e.recipes = {'metal_lame': lame_, 'metal_laiton': laiton_, 'cuir_poignee': lambda t: cuir(t, (54, 14, 18), (108, 32, 34), 25), 'metal_filet': lambda t: poli(t, *OR, 26, (66, 42, 22), 0.40)}


def coquille(e):
    """Vieille lame ébréchée aux vagues gravées, deux coquilles pour garde, galuchat, un cordage en branche."""
    long = 0.755
    rnd = np.random.default_rng(8)
    d = np.concatenate([[-0.012, 0.0], np.linspace(0.04, 0.66, 32), [0.68, 0.70, 0.72, 0.738, 0.750, long]])
    c = lambda q: 0.010 * np.sin(np.clip(q / long, 0, 1) * math.pi * 0.9) - 0.032 * (q / long) ** 2.4
    dos = lambda q: c(q) - pchip([-0.012, 0.0, 0.55, 0.64, 0.72, long], [0.0225, 0.0230, 0.0260, 0.0225, 0.0110, 0.0004], q)
    fil_ = lambda q: c(q) + pchip([-0.012, 0.0, 0.30, 0.56, 0.66, 0.72, long], [0.0235, 0.0240, 0.0275, 0.0300, 0.0255, 0.0160, 0.0004], q)
    breche = np.where((d > 0.10) & (d < 0.66), np.where(rnd.random(len(d)) < 0.28, rnd.uniform(0.0015, 0.0055, len(d)), 0), 0)
    bag = L.Kitbag()
    lame(bag, 'metal_lame', d, dos(d), fil_(d) - breche, pchip([0, 0.4, 0.7, long], [0.0165, 0.0130, 0.0090, 0.0014], d), [(0, 0.86, 0), (0.07, 1.0, 0), (0.45, 0.80, 0), (0.78, 0.44, 0), (1, 0, 0)], 0, Z0)
    e.add('sabre', bag, 'lame', 9)
    bag = L.Kitbag()
    # deux coquilles Saint-Jacques, l'une devant, l'autre derrière, ouvertes vers la lame
    nb = 25
    a = np.radians(np.linspace(-74, 74, nb))
    ribs = np.where(np.arange(nb) % 2, 1.0, -1.0)
    U_, V_ = np.array([0.10, 0.34, 0.60, 0.84, 1.0]) * 0.07, np.linspace(-1, 1, nb) * 0.075
    for s in (-1, 1):
        rows = []
        for u in U_ / 0.07:
            r = 0.0720 * u * (0.60 + 0.40 * np.cos(a * 1.05)) * (1 + 0.026 * ribs * (u > 0.9))
            y = 0.0170 + 0.0230 * math.sin(u * math.pi * 0.62) + 0.0022 * ribs * u ** 0.6 - 0.0050 * (a / 1.29) ** 2 * u
            rows.append(np.stack([np.sin(a) * r * 1.02 + 0.002, s * y, -0.0460 - np.cos(a) * r], 1))
        G = np.array(rows)
        inn = G - np.array([0, s * 0.0030, 0])
        inn[-1] = G[-1]
        back = lambda g: g[:, ::-1]
        bag.grid('coquille', back(G) if s < 0 else G, U_, -V_[::-1] if s < 0 else V_)
        bag.grid('nacre', inn if s < 0 else back(inn), U_, V_ if s < 0 else -V_[::-1])
        CP.box(bag, 'coquille', (0.002, s * 0.0215, -0.0470), (0.0230, 0.0050, 0.0075), (X, Y, Z), 0.002)
    e.add('sabre', bag, 'coquilles', 105, sheets=('coquille', 'nacre'))
    bag = L.Kitbag()
    fuseau(bag, 'metal_bronze', [-0.0640, -0.0620, -0.0500, -0.0400, -0.0380], [0.0260, 0.0305, 0.0320, 0.0290, 0.0245], [0.0140, 0.0185, 0.0225, 0.0225, 0.0180], 12, 2.8)
    P_ = L.spline([(-0.024, 0, -0.050), (-0.050, 0, -0.056), (-0.068, 0, -0.076)], 6)
    L.tube(bag, 'metal_bronze', P_, np.array([0.0085, 0.0075, 0.0066, 0.0060, 0.0072, 0.0030]), 8)
    bague(bag, 'metal_bronze', 0.1040, [(0.0170, 0.0), (0.0225, 0.0010), (0.0235, 0.0050), (0.0225, 0.0090), (0.0170, 0.0100)], 14, 0.90)
    e.add('sabre', bag, 'bronze', 34)
    bag = L.Kitbag()
    r = soie(bag, 'cuir_requin', -0.042, 0.108, 1.02)
    e.add('sabre', bag, 'poignee', 50)
    bag = L.Kitbag()
    bow = L.spline([(0.026, 0, -0.050), (0.054, 0, -0.046), (0.072, 0, -0.018), (0.076, 0, 0.030), (0.069, 0, 0.080), (0.046, 0, 0.116), (0.014, 0, 0.128)], 22)
    T_ = L.unit(np.gradient(bow, axis=0))
    side = np.cross(T_, Y)
    q = np.linspace(0, 1, 22) * 5.0 * math.tau
    for k in range(2):                                                      # deux bouts tordus ensemble
        off = np.cos(q + k * math.pi)[:, None] * side * 0.0050 + np.sin(q + k * math.pi)[:, None] * Y * 0.0050
        L.tube(bag, 'corde', bow + off, 0.0052, 5, ref=K.CORD)
    fil(bag, 'corde_noire', -0.0360, -0.0220, 0.0023, lambda q: r(q) * 1.02, 14, 0.90)
    # une petite pomme de touline pour pommeau
    c0, rr, core = np.array([0, 0, 0.1420]), 0.0056, 0.0135
    q = np.arange(12) / 12 * math.tau
    for a_, b_, c_ in ((X, Y, Z), (Y, Z, X), (Z, X, Y)):
        for k in range(3):
            off = (k - 1) * 2 * rr * 0.98
            rad = (core + 2 * rr) * (1 - 0.14 * (off / (3 * rr)) ** 2) - rr * 0.98 * np.cos(2 * q)
            K.closed_tube(bag, 'corde', c0 + np.cos(q)[:, None] * a_ * rad[:, None] + np.sin(q)[:, None] * b_ * rad[:, None] + c_ * off, rr, 4, c_, ref=K.CORD)
    K.ball(bag, 'corde_noire', c0, core + rr, Z, 6, 10)
    e.add('sabre', bag, 'cordes', 70)

    vague = De.Dessin(0.70, 0.08, 0.0, -0.04)
    q = np.linspace(0.10, 0.52, 500)
    for k in range(3):
        vague.stroke(np.stack([q, -0.0060 + 0.0056 * k + 0.0030 * np.sin(q * 150 + k * 1.2)], 1), np.interp(q, [0.10, 0.14, 0.44, 0.52], [0.0003, 0.0013, 0.0013, 0.0003]))
    for k in range(4):                                                      # trois lames qui déferlent, un soleil
        q0 = 0.150 + 0.095 * k
        vague.stroke(De.spiral(q0, 0.0145, 0.0080, 1.4, math.pi, -1), 0.0015)
        vague.stroke(De.curve([(q0 - 0.0080, 0.0145), (q0 - 0.0180, 0.0050), (q0 - 0.0360, 0.0045)], 20), np.linspace(0.0015, 0.0005, 20))

    def lame_(t):
        q = Z0 - t.P[:, 2]
        k = np.clip((t.P[:, 0] - dos(q)) / np.maximum(fil_(q) - dos(q), 1e-4), 0, 1)
        c_, h = acier(t, (72, 76, 80), (158, 164, 168), 31, rust=0.30, stain=(98, 66, 44))
        sel = L.step(0.10, 0.60, bruit(t, 18, 4, 32) + 0.4 * bruit(t, 70, 2, 33) - 0.6 * k)
        c_ = L.mix(c_, L.mix((58, 44, 38), (120, 78, 52), np.clip(0.5 + 0.6 * bruit(t, 60, 3, 34), 0, 1)), sel * 0.55)
        c_ = L.mix(c_, (206, 212, 214), L.step(0.86, 0.96, k) * 0.65)
        m = vague.read(q, t.P[:, 0] - (dos(q) * 0.62 + fil_(q) * 0.38))
        return graver(t, c_, h, m, (34, 34, 38), 0.0004, 0.80)

    def coquille_(t, inner=False):
        u, v = t.S / 0.07, t.V / 0.075
        n = bruit(t, 40, 3, 35)
        cote = np.cos((v + 1) / 2 * (nb - 1) * math.pi)
        c_ = L.mix((196, 150, 126), (240, 222, 200), np.clip(0.55 - 0.35 * cote + 0.3 * n, 0, 1))
        anneaux = np.exp(-((np.abs(((u * 5.2 + 0.10 * n) % 1) - 0.5) / 0.13) ** 2)) * (u > 0.2)
        c_ = L.mix(c_, (150, 92, 78), anneaux * 0.42)
        if inner:
            c_ = L.mix(c_, (232, 228, 226), 0.7)
        return c_ * (1 - 0.22 * (1 - t.O))[:, None], 0.0004 * -cote

    e.recipes = {'metal_lame': lame_, 'coquille': coquille_, 'nacre': lambda t: coquille_(t, True), 'metal_bronze': lambda t: vert(t, seed=36, amount=0.40), 'cuir_requin': lambda t: galuchat(t, (40, 66, 74), (120, 150, 152), 0.0028, 37),
                 'corde_noire': lambda t: torons(t, (38, 32, 28), (104, 88, 68), 0.0046, 0.0060, 38)}
    e.cord('corde', (92, 76, 52), (192, 168, 126))


CHOIX = {'numero': 59, 'element': "Le sabre d'abordage", 'choix': {
    1: {'titre': 'La langue de brume', 'texte': "Une trempe qui ondule comme la brume, un serment d'argent, un loup qui mord la garde de fer tordu.", 'fait': langue},
    2: {'titre': 'Le braquemart du guet', 'texte': 'Une large lame bleue et or, une coquille de laiton, une petite tour crénelée au pommeau.', 'fait': braquemart},
    3: {'titre': 'Le sabre aux coquilles', 'texte': 'Une vieille lame ébréchée gravée de vagues, deux coquilles pour garde, du galuchat et du cordage.', 'fait': coquille}}}

VUES = {'pose': 'plat', 'jeu': 'cutlass', 'haut': 420, 'tour': [16, 0, 0], 'marge': 1.08,
        'pres': [((0.0, 0, -0.300), 0.260, [16, -20, 38]), ((0.012, 0, 0.020), 0.150, [18, 26, 40]), ((0.012, 0, 0.020), 0.150, [40, 150, -30])],
        'main': {'main': 'cutlass', 'armure': 1, 'qui': 1, 'cap': -42, 'look': [0.24, 1.02, -0.48], 'half': 0.66}}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
