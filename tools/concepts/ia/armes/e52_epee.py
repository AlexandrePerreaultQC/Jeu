"""52. L'épée : lame corroyée à pommeau trilobé, longue lame de la guilde, feuille de bronze à queue de baleine.
python e52_epee.py <dossier> [choix] [brouillon]"""
from forge import *  # noqa: F401,F403


def tresses(e):
    """Large lame à gouttière, trois torsades au cœur ; garde et pommeau couverts d'entrelacs d'argent."""
    long = 1.020
    d = np.concatenate([[-0.012, 0.0], np.linspace(0.05, 0.80, 10), [0.86, 0.91, 0.95, 0.98, 1.002, 1.014, long]])
    demi = lambda q: pchip([-0.012, 0.0, 0.45, 0.80, 0.91, 0.98, 1.01, long], [0.0470, 0.0470, 0.0430, 0.0372, 0.0310, 0.0195, 0.0095, 0.0010], q)
    bag = L.Kitbag()
    lame(bag, 'metal_lame', d, -demi(d), demi(d), pchip([0, 0.6, 0.95, long], [0.0180, 0.0150, 0.0100, 0.0020], d),
         [(0, 0, 0), (0.17, 0.66, 0), (0.29, 1.0, 0), (0.35, 0.96, 1.0), (0.42, 0.9, 1.0), (0.58, 0.9, 1.0), (0.65, 0.96, 1.0), (0.71, 1.0, 0), (0.83, 0.66, 0), (1, 0, 0)], 0.42 * L.step(0.86, 0.78, d), -0.115)
    e.add('epee', bag, 'lame', 7)
    bag = L.Kitbag()
    # la garde : une barre épaisse qui se cambre vers la lame, ses bouts en museaux de bête
    x = np.linspace(-1, 1, 19)
    pts = np.stack([x * 0.112, 0 * x, -0.1130 - 0.0125 * np.abs(x) ** 2.2], 1)
    J.section(bag, 'metal_garde', pts, 0.0165 + 0.0045 * np.exp(-((np.abs(x) - 0.86) / 0.12) ** 2) - 0.0030 * (np.abs(x) > 0.97), 0.0245 - 0.0060 * np.abs(x) ** 2 + 0.0030 * np.exp(-((np.abs(x) - 0.84) / 0.10) ** 2) - 0.0050 * (np.abs(x) > 0.97), (0, 1.0, 0), 16, power=2.9)
    # le socle du pommeau
    x = np.linspace(-1, 1, 13)
    pts = np.stack([x * 0.060, 0 * x, 0.2015 + 0.0060 * np.abs(x) ** 2.2], 1)
    J.section(bag, 'metal_garde', pts, 0.0105 - 0.0020 * (np.abs(x) > 0.97), 0.0235 - 0.0050 * np.abs(x) ** 2, (0, 1.0, 0), 16, power=2.9)
    e.add('epee', bag, 'garde', 34)
    f = volume((-0.075, -0.034, 0.200), (0.075, 0.034, 0.292), 0.0016)
    f.box((0, 0, 0.2140), (0.0520, 0.0205, 0.0060), 0.005, 0.003)
    f.ell((0, 0, 0.2380), (0.0245, 0.0225, 0.0390), 0.004)
    f.ell((0.0350, 0, 0.2290), (0.0205, 0.0195, 0.0270), 0.004, (0, 0.42, 0), both=True)
    for s in (0.0185, 0.0215):                                              # deux fils perlés dans les creux
        f.stroke([(s, 0.030, 0.216), (s + 0.0012, 0.026, 0.240), (s + 0.0040, 0.010, 0.262), (s + 0.0045, -0.010, 0.262), (s + 0.0012, -0.026, 0.240), (s, -0.030, 0.216)], 0.0020, 0.0012, both=True)
    e.put('epee', f.object('pommeau', 'metal_pommeau', 1000))
    bag = L.Kitbag()
    r = lambda q: pchip([-0.100, -0.02, 0.06, 0.194], [0.0268, 0.0244, 0.0262, 0.0232], q)
    z = np.linspace(-0.100, 0.194, 6)
    fuseau(bag, 'cuir_ruban', z, r(z), r(z) * 0.82, 10)
    ruban(bag, 'cuir_ruban', -0.090, 0.184, 0.0270, 0.0030, r, 14, 0.82)
    for q in (-0.092, 0.186):
        bague(bag, 'metal_argent', q - 0.0045, [(float(r(q)) - 0.002, 0.0), (float(r(q)) + 0.0036, 0.0008), (float(r(q)) + 0.0050, 0.0045), (float(r(q)) + 0.0036, 0.0082), (float(r(q)) - 0.002, 0.0090)], 18, 0.84)
    e.add('epee', bag, 'soie', 42)

    noeuds = De.Dessin(0.24, 0.05)                                          # sur la garde : une tresse serrée entre deux filets
    noeuds.knot(De.plait(0.186, 0.0170, 13, 2), 0.0032, 0.0009)
    for y in (-0.0112, 0.0112):
        noeuds.stroke([(-0.098, y), (0.098, y)], 0.0010)
    pied = De.Dessin(0.06, 0.30, -0.03, 0.0)                                # au pied de la lame : un nœud, puis un mot
    pied.knot([P_ + [0, 0.052] for P_ in De.plait(0.0300, 0.0640, 2, 5)], 0.0030, 0.0009)
    for s in De.runes('nord.veille', 0.0150, gap=0.42):
        pied.stroke(np.stack([s[:, 1], s[:, 0] + 0.158], 1), 0.0021)
    lobe = De.Dessin(0.13, 0.09, -0.065, 0.205)
    lobe.knot([De.triquetra(0.0165, 270) + [0, 0.2380]], 0.0030, 0.0008)
    for s in (-1, 1):
        lobe.stroke(De.spiral(s * 0.0360, 0.2290, 0.0110, 1.8, 0.5 if s > 0 else math.pi - 0.5, s), 0.0021)

    def lame_(t):
        q = -0.115 - t.P[:, 2]
        c, h = corroye(t, t.P[:, 0], q, demi(q), 0.40, 2, 0.040, seed=1, run=5.0)
        c = c * (1 - 0.16 * L.step(0.44, 0.38, t.G) * L.step(0.86, 0.78, q))[:, None]
        plat = np.abs(t.F[:, 1]) > 0.6
        m, m3 = pied.read(t.P[:, 0], q) * plat, pied.read(t.P[:, 0], q, 4.0) * plat
        fond = L.step(0.205, 0.200, q) * L.step(0.40, 0.36, t.G) * plat
        c = L.mix(c, c * 0.62, fond * 0.8)
        return incruster(t, c, h, m, ARGENT, 2, m3, worn=0.12)

    def garde(t):
        c, h = fer(t, (50, 53, 60), (108, 114, 124), 3, rust=0.10, hammer=0.4)
        c, h = L.mix(c, (30, 31, 36), 0.35 * np.ones(len(t), F)), h
        x, z = t.P[:, 0], np.where(t.P[:, 2] > 0.1, (t.P[:, 2] - 0.2050) * 1.5, t.P[:, 2] + 0.1165 + 0.0125 * np.abs(t.P[:, 0] / 0.112) ** 2.2)
        plat = np.abs(t.N[:, 1]) > 0.35
        k = np.where(t.P[:, 2] > 0.1, 0.0, 1.0)
        m, m3 = noeuds.read(x, z) * plat * k, noeuds.read(x, z, 4.0) * plat * k
        # la tranche et le socle : des fils d'argent serrés, en arêtes de hareng
        fils = L.step(0.10, 0.40, np.abs(((x / 0.0042 + np.abs(z) * 120) % 1) - 0.5) * 2) * np.maximum(1 - plat, 1 - k)
        c, h = incruster(t, c, h, np.maximum(m, fils), ARGENT, 4, np.maximum(m3, fils * 0.6), worn=0.12)
        oeil = np.hypot(np.abs(x) - 0.1005, z) + 1 - k
        c = L.mix(c, (232, 232, 226), L.step(0.0056, 0.0050, oeil) * plat)
        return L.mix(c, (24, 24, 28), L.step(0.0034, 0.0028, oeil) * plat), h

    def pommeau(t):
        c, h = fer(t, (46, 49, 56), (104, 110, 120), 5, rust=0.08, hammer=0.3)
        plat = np.abs(t.N[:, 1]) > 0.25
        m, m3 = lobe.read(t.P[:, 0], t.P[:, 2]) * plat, lobe.read(t.P[:, 0], t.P[:, 2], 4.0) * plat
        c, h = incruster(t, c, h, m, ARGENT, 6, m3, worn=0.10)
        near = np.minimum(np.abs(np.abs(t.P[:, 0]) - (0.0200 + 5.0 * np.clip(t.P[:, 2] - 0.236, 0, 1) ** 2 * 1.6)), 1)
        perle = np.maximum(L.step(0.0032, 0.0022, near) * (t.P[:, 2] > 0.2215), L.step(0.0024, 0.0016, np.abs(t.P[:, 2] - 0.2165)))
        bead = 0.55 + 0.45 * np.sin((t.P[:, 2] + np.abs(t.P[:, 1]) + np.where(t.P[:, 2] < 0.2200, t.P[:, 0], 0)) * 2100)
        return L.mix(c, L.mix((92, 94, 100), (236, 236, 230), bead), perle * 0.9), h + 0.0005 * perle * bead

    e.recipes = {'metal_lame': lame_, 'metal_garde': garde, 'metal_pommeau': pommeau, 'metal_argent': lambda t: poli(t, *ARGENT, 7, (44, 44, 50), 0.45),
                 'cuir_ruban': lambda t: cuir(t, (40, 47, 60), (88, 102, 122), 8, 0.0270, stitch=0.0)}
    e.fine = {'metal_garde': 1.3, 'metal_pommeau': 1.3}


def guilde(e):
    """Longue lame de cavalier, quillons droits percés d'un trèfle, pommeau en poire godronnée."""
    long = 1.035
    d = np.concatenate([[-0.012, 0.0, 0.060, 0.066], np.linspace(0.12, 0.88, 10), [0.94, 0.985, 1.015, 1.028, long]])
    demi = lambda q: pchip([-0.012, 0.060, 0.066, 0.45, 0.88, 0.985, 1.02, long], [0.0350, 0.0350, 0.0420, 0.0350, 0.0240, 0.0145, 0.0075, 0.0006], q)
    bag = L.Kitbag()
    lame(bag, 'metal_lame', d, -demi(d), demi(d), pchip([0, 0.066, 0.6, 0.95, long], [0.0200, 0.0190, 0.0165, 0.0125, 0.0016], d),
         [(0, 0, 0), (0.07, 0.13, 0), (0.30, 0.46, 0.12), (0.44, 0.96, 0), (0.47, 1.0, 1.0), (0.53, 1.0, 1.0), (0.56, 0.96, 0), (0.70, 0.46, 0.12), (0.93, 0.13, 0), (1, 0, 0)], 0.62 * L.step(0.46, 0.40, d) * L.step(0.066, 0.09, d), -0.122)
    e.add('epee', bag, 'lame', 7)
    bag = L.Kitbag()
    # les quillons, à pans, finis en trèfle percé
    x = np.linspace(-1, 1, 17)
    pts = np.stack([x * 0.118, 0 * x, -0.112 + 0 * x], 1)
    J.section(bag, 'metal_laiton', pts, 0.0096 + 0.0016 * np.abs(x) ** 2, 0.0110 - 0.0010 * np.abs(x), (0, 1.0, 0), 8, power=2.0)
    trefle = np.vstack([De.arc(0.0000, 0.0105, 0.0128, -52, 172, 16), De.arc(0.0215, 0.0000, 0.0128, 0, 0, 1)])
    contour = [(-0.0060, 0.0098), (0.0000, 0.0128)]
    for (cx, cy), (a0, a1) in (((0.0110, 0.0165), (205, 15)), ((0.0290, 0.0), (72, -72)), ((0.0110, -0.0165), (-15, -205))):
        contour += [tuple(p) for p in De.arc(cx, cy, 0.0135, a0, a1, 15)]
    contour += [(0.0000, -0.0128), (-0.0060, -0.0098)]
    trous = [De.arc(cx, cy, 0.0062, 0, 360, 15)[:-1] for cx, cy in ((0.0110, 0.0165), (0.0290, 0.0), (0.0110, -0.0165))]
    bout = lambda px, py: 0.0064 - 0.0016 * np.clip(px / 0.04, 0, 1)
    for s in (-1, 1):
        tole(bag, 'metal_laiton', np.array(contour), bout, (s * 0.1120, 0, -0.112), (s * X, Z, Y), trous, 0.010, 0.006)
    # l'écusson, au milieu, et la chape qui coiffe la lame
    ecu = np.array([(-0.0265, -0.0170), (0.0265, -0.0170), (0.0270, 0.0060), (0.0200, 0.0240), (0.0, 0.0390), (-0.0200, 0.0240), (-0.0270, 0.0060)])
    tole(bag, 'metal_laiton', ecu, lambda px, py: 0.0172 - 0.0050 * np.clip((np.hypot(px, py) - 0.012) / 0.03, 0, 1), (0, 0, -0.112), (X, -Z, Y), (), 0.011, 0.012)
    e.add('epee', bag, 'garde', 30)
    bag = L.Kitbag()
    r = lambda q: pchip([-0.100, -0.045, 0.045, 0.055, 0.12, 0.196], [0.0225, 0.0250, 0.0262, 0.0262, 0.0228, 0.0196], q)
    z = np.concatenate([np.linspace(-0.100, 0.044, 14)])
    vague = lambda q: r(q) + 0.0008 * np.cos(q * math.tau / 0.024)
    fuseau(bag, 'cuir_soie', z, vague(z), vague(z) * 0.86, 14)
    fil(bag, 'metal_filigrane', 0.060, 0.192, 0.0022, lambda q: r(q) - 0.0012, 16, 0.88)
    for q, w in ((0.052, 0.0085), (-0.0960, 0.0050), (0.1935, 0.0050)):
        k = float(r(q))
        bague(bag, 'metal_laiton', q - w, [(k - 0.002, 0.0), (k + 0.0030, 0.0004), (k + 0.0034, w * 0.45), (k + 0.0018, w * 0.70), (k + 0.0046, w), (k + 0.0018, w * 1.30), (k + 0.0034, w * 1.55), (k + 0.0030, w * 1.996), (k - 0.002, w * 2)], 20, 0.90)
    # le pommeau : une poire à huit godrons, son bouton
    creux = lambda t, k: 1 - 0.13 * np.abs(np.cos(t * 4)) ** 1.6 * [0, 0.4, 0.9, 1, 1, 0.9, 0.6, 0.2, 0, 0, 0, 0][k]
    O.lathe(bag, 'metal_godron', (0, 0, 0.1985), (0, 0, 1.0), [(0.0180, 0.0), (0.0215, 0.0040), (0.0270, 0.0140), (0.0325, 0.0260), (0.0352, 0.0380), (0.0338, 0.0490), (0.0275, 0.0590), (0.0190, 0.0650), (0.0130, 0.0675), (0.0125, 0.0700), (0.0100, 0.0755), (0.0006, 0.0780)], 32, X, wobble=creux)
    e.add('epee', bag, 'soie', 32)

    rinceau = De.Dessin(0.09, 0.44, -0.045, 0.0)                            # la vigne dorée du pied de la lame
    y = np.linspace(0.072, 0.300, 200)
    tige = 0.0105 * np.sin((y - 0.072) / 0.038 * math.pi) * L.step(0.300, 0.250, y)
    for s in (-1, 1):
        rinceau.stroke(np.stack([s * (0.0195 + tige * 0.62) * L.step(0.36, 0.20, y) , y], 1), 0.0013)
    for k in range(6):
        y0 = 0.090 + k * 0.038
        for s in (-1, 1):
            w = -1 if k % 2 else 1
            cx = 0.0195 * float(L.step(0.36, 0.20, np.array(y0)))
            rinceau.stroke(De.spiral(s * (cx + w * -0.0020), y0, 0.0058, 1.1, 0.4 + (k % 2) * math.pi, s * w), 0.0010)
            for p in De.petals(3, 0.0062, 0.0040, 0.1, 90 + 30 * s * w):
                rinceau.area(p + [s * (cx + w * 0.0062), y0 + 0.010])
    rinceau.stroke([(-0.036, 0.0700), (0.036, 0.0700)], 0.0016)
    blason = De.Dessin(0.07, 0.08)
    tour = np.array([(-0.0075, -0.012), (0.0075, -0.012), (0.0075, 0.007), (0.0100, 0.007), (0.0100, 0.0150), (0.0060, 0.0150), (0.0060, 0.0115), (0.0022, 0.0115), (0.0022, 0.0150), (-0.0022, 0.0150), (-0.0022, 0.0115), (-0.0060, 0.0115), (-0.0060, 0.0150), (-0.0100, 0.0150), (-0.0100, 0.007), (-0.0075, 0.007)])
    blason.area(tour + [0, 0.0010]).area(np.array([(-0.0026, -0.012), (0.0026, -0.012), (0.0026, -0.0035), (0, -0.0005), (-0.0026, -0.0035)]) + [0, 0.0010], 0.0).disk(0, 0.0055, 0.0018, 0.0)
    bord_ = np.array([(-0.0228, -0.0130), (0.0228, -0.0130), (0.0228, 0.0055), (0.0168, 0.0210), (0.0, 0.0335), (-0.0168, 0.0210), (-0.0228, 0.0055)]) * [1, -1]
    blason.stroke(bord_, 0.0012, 1, True)

    def lame_(t):
        q = -0.122 - t.P[:, 2]
        c, h = acier(t, (104, 109, 118), (206, 212, 220), 21)
        c = c * (1 - 0.30 * L.step(0.10, 0.04, t.G) * L.step(0.45, 0.40, q))[:, None]
        m, m3 = rinceau.read(t.P[:, 0], q), rinceau.read(t.P[:, 0], q, 4.0)
        bleu = L.step(0.330, 0.200, q + 0.030 * bruit(t, 30, 2, 22)) * L.step(0.0685, 0.0705, q)
        c = L.mix(c, c * np.array([0.36, 0.42, 0.62], F), bleu * 0.85)
        return incruster(t, c, h, m, OR, 23, m3, worn=0.10)

    def laiton(t):
        c, h = poli(t, *LAITON, 24, amount=0.32)
        plat = np.abs(t.N[:, 1]) > 0.7
        z = -(t.P[:, 2] + 0.112)
        m = blason.read(t.P[:, 0], -z * -1) * plat
        dans = (np.abs(t.P[:, 0]) < 0.0222) & (z > -0.0126) & (z < 0.033) & plat
        c = L.mix(c, (74, 18, 24), dans * (bord(np.stack([t.P[:, 0], z], 1), bord_ * [1, -1]) > 0.0006) * inside(np.stack([t.P[:, 0], z], 1), bord_ * [1, -1]) * 0.88)
        return incruster(t, c, h, blason.read(t.P[:, 0], z) * plat, OR, 25, None, worn=0.0)

    e.recipes = {'metal_lame': lame_, 'metal_laiton': laiton, 'metal_godron': lambda t: poli(t, *LAITON, 26, amount=0.42), 'cuir_soie': lambda t: cuir(t, (52, 14, 18), (106, 32, 32), 27),
                 'metal_filigrane': lambda t: torons(t, (104, 74, 34), (220, 176, 96), 0.0044, 0.0052, 28, True)}
    e.fine = {'metal_laiton': 1.25, 'metal_godron': 1.1}


def queue(e):
    """Feuille de bronze repêchée d'une épave ; garde en queue de baleine, un flotteur de verre au pommeau."""
    long = 1.030
    d = np.concatenate([[-0.012, 0.0], np.linspace(0.05, 0.86, 13), [0.91, 0.95, 0.98, 1.005, 1.020, long]])
    demi = lambda q: pchip([-0.012, 0.0, 0.18, 0.45, 0.66, 0.80, 0.92, 1.0, long], [0.0340, 0.0340, 0.0300, 0.0430, 0.0535, 0.0480, 0.0300, 0.0110, 0.0006], q)
    bag = L.Kitbag()
    lame(bag, 'metal_lame', d, -demi(d), demi(d), pchip([0, 0.5, 0.9, long], [0.0230, 0.0205, 0.0150, 0.0020], d),
         [(0, 0, 0), (0.12, 0.30, 0), (0.17, 0.42, 0), (0.20, 0.34, 0), (0.37, 0.50, 0), (0.42, 0.96, 0), (0.5, 1.0, 0), (0.58, 0.96, 0), (0.63, 0.50, 0), (0.80, 0.34, 0), (0.83, 0.42, 0), (0.88, 0.30, 0), (1, 0, 0)], 0, -0.108)
    e.add('epee', bag, 'lame', 8)
    bag = L.Kitbag()
    # la queue de baleine, en os : deux palmes qui se relèvent vers la lame
    haut = [(0.0, 0.0040), (0.022, 0.0120), (0.060, 0.0270), (0.105, 0.0440), (0.145, 0.0620), (0.168, 0.0780)]
    bas = [(0.172, 0.0755), (0.158, 0.0470), (0.128, 0.0150), (0.090, -0.0060), (0.056, -0.0165), (0.030, -0.0230), (0.0, -0.0270)]
    demi_ = np.vstack([De.curve(haut, 40), De.curve(bas, 44)])
    plein = np.vstack([demi_, (demi_ * [-1, 1])[::-1][1:-1]])
    corps = lambda px, py: np.clip(0.0225 * np.exp(-(px / 0.030) ** 2) + 0.0085 * (1 - (np.abs(px) / 0.185) ** 1.4) - 0.0016 * np.clip(np.cos((py - 0.30 * np.abs(px)) * 380), 0, 1) * (np.abs(px) > 0.03), 0.0016, 1) * L.step(-0.0002, 0.0075, bord(np.stack([px, py], 1), plein)) ** 0.6 + 0.0012
    tole(bag, 'os_queue', plein, corps, (0, 0, -0.1080), (X, -Z, Y), (), 0.0085, 0.0085)
    e.add('epee', bag, 'garde', 40)
    bag = L.Kitbag()
    r = lambda q: pchip([-0.098, -0.02, 0.07, 0.190], [0.0250, 0.0228, 0.0250, 0.0222], q)
    z = np.linspace(-0.098, 0.196, 9)
    fuseau(bag, 'os_soie', z, r(z), r(z) * 0.86, 12)
    fil(bag, 'corde_noire', -0.092, -0.050, 0.0032, lambda q: r(q) * 1.0, 14, 0.90)
    fil(bag, 'corde_noire', 0.148, 0.190, 0.0032, lambda q: r(q) * 1.0, 14, 0.90)
    for s in (0, 1):                                                        # un filin croisé entre les deux
        for w in (-1, 1):
            q = np.linspace(0, 1, 30)
            a = w * q * math.tau * 1.5 + s * math.pi
            zz = -0.050 + 0.198 * q
            rr = r(zz) + 0.0010 + 0.0012 * (w > 0)
            L.tube(bag, 'corde', np.stack([rr * np.cos(a), rr * 0.88 * np.sin(a), zz], 1), 0.0030, 5, ref=K.CORD)
    # le flotteur de verre dans son filet
    c = np.array([0, 0, 0.2360])
    K.ball(bag, 'verre_flotteur', c, 0.0335, (0, 0, 1), 10, 20)
    for k in range(6):
        a = math.tau * k / 6
        u = np.array([math.cos(a), math.sin(a), 0])
        q = np.linspace(0.30, math.pi - 0.12, 12)
        L.tube(bag, 'corde', c + 0.0350 * (np.sin(q)[:, None] * u + np.cos(q)[:, None] * -Z), 0.0023, 5, ref=K.CORD)
    for q in (0.95, 1.62, 2.25):
        anneau(bag, 'corde', c - Z * 0.0350 * math.cos(q), Z, 0.0350 * math.sin(q), 0.0023, 18, 5)
    fil(bag, 'corde_noire', 0.1965, 0.2060, 0.0030, lambda q: 0.0195 + 0 * q, 12)
    rivet(bag, 'corde_noire', (0, 0, 0.2690), Z, 0.0100, 0.55, 8)
    e.add('epee', bag, 'soie', 46)
    # quelques balanes au talon de la lame : elle vient du fond
    bag = L.Kitbag()
    rnd = np.random.default_rng(4)
    for k in range(9):
        q = 0.030 + 0.150 * rnd.random() ** 1.4
        xx = float(demi(q)) * rnd.uniform(-0.62, -0.20)
        size = rnd.uniform(0.0050, 0.0092)
        O.lathe(bag, 'balane', (xx, 0.0040, -0.108 - q), (0.1 * rnd.normal(), 1.0, 0.1 * rnd.normal()), [(size, 0.0), (size * 0.86, size * 0.40), (size * 0.62, size * 0.80), (size * 0.50, size * 0.84), (size * 0.34, size * 0.45)], 8, X, wobble=lambda t, j: 1 + 0.10 * np.cos(t * 4 + 1))
    e.add('epee', bag, 'balanes', 40)

    points_ = De.Dessin(0.40, 0.12, -0.20, -0.04)                           # la palme gravée : des lignes de vagues et une rose des vents
    for w in (-1, 1):
        for k in range(4):
            q = np.linspace(0.045, 0.140 - 0.012 * k, 50)
            points_.stroke(np.stack([w * q, 0.30 * q - 0.0050 - 0.0062 * k + 0.0018 * np.sin(q * 330 + k)], 1), 0.0009)
    for k in range(8):
        a = k * math.pi / 4
        ln = 0.0150 if k % 2 == 0 else 0.0090
        points_.area([(ln * math.cos(a), -0.0085 + ln * math.sin(a)), (0.0030 * math.cos(a + 0.5), -0.0085 + 0.0030 * math.sin(a + 0.5)), (0, -0.0085)])
        points_.stroke([(0, -0.0085), (ln * math.cos(a), -0.0085 + ln * math.sin(a))], 0.0005)
    points_.ring(0, -0.0085, 0.0112, 0.0007)

    def lame_(t):
        q = -0.108 - t.P[:, 2]
        c, h = vert(t, (112, 80, 44), (214, 168, 98), 31, amount=0.42)
        c = L.mix(c, (232, 196, 128), L.step(0.80, 0.97, t.G) * 0.75)
        c = c * (1 - 0.18 * L.step(0.60, 0.40, t.G) * L.step(0.12, 0.2, t.G))[:, None]
        algue = L.step(0.20, 0.0, q + 0.05 * bruit(t, 24, 3, 32))
        return L.mix(c, (58, 74, 58), algue * 0.45), h

    def palme(t):
        c, h = os_(t, (150, 126, 92), (228, 214, 184), 33, axis=0, pores=0.9)
        m = points_.read(t.P[:, 0], -(t.P[:, 2] + 0.108), 0.6) * (np.abs(t.N[:, 1]) > 0.3)
        return graver(t, c, h, m, (38, 32, 30), 0.0005, 0.88)

    e.recipes = {'metal_lame': lame_, 'os_queue': palme, 'os_soie': lambda t: os_(t, seed=34), 'corde_noire': lambda t: torons(t, (38, 32, 28), (104, 88, 68), 0.0064, 0.0074, 35)}
    e.cord('corde', (92, 78, 54), (190, 170, 128))
    e.swatches['verre_flotteur'] = T.Swatch(verre_marin, 0.10, 0.16, 1.2, unit=True, lie='across')
    e.swatches['balane'] = T.Swatch(M.barnacle_tile((214, 206, 188), (128, 118, 104), (34, 30, 30), 2), 0.016, 0.045, 1.3, unit=True, lie='across')
    e.fine = {'os_queue': 1.2}


def verre_marin(u, v):
    """Verre soufflé vert de mer : fond sombre, bulles, reflet du ciel."""
    P_ = np.stack([np.cos(u * math.tau) * np.sin(v * math.pi), np.sin(u * math.tau) * np.sin(v * math.pi), np.cos(v * math.pi)], 1).astype(F)
    n = L.fbm(P_, 2.2, 3, 5)
    c = L.mix((16, 62, 58), (66, 150, 128), np.clip(0.42 + 0.55 * n, 0, 1))
    d1, _, k = L.cells(P_, 6.0, 9)
    c = L.mix(c, (168, 222, 200), L.step(0.10, 0.05, d1) * 0.6)
    ciel = np.exp(-(((P_[:, 1] - 0.80) / 0.20) ** 2)) * np.exp(-(((P_[:, 0] + 0.25) / 0.30) ** 2))
    return L.mix(c, (236, 250, 244), ciel * 0.85)


CHOIX = {'numero': 52, 'element': "L'épée", 'choix': {
    1: {'titre': "L'épée aux tresses", 'texte': "Lame corroyée des forgerons du nord, garde et pommeau à trois lobes couverts d'entrelacs d'argent.", 'fait': tresses},
    2: {'titre': "L'épée de la guilde", 'texte': 'Longue lame bleuie et dorée, quillons droits percés de trèfles, tour en écusson, pommeau godronné.', 'fait': guilde},
    3: {'titre': 'La queue de baleine', 'texte': "Une feuille de bronze repêchée d'une épave, une garde taillée dans l'os, un flotteur de verre au pommeau.", 'fait': queue}}}

VUES = {'pose': 'plat', 'jeu': 'sword', 'haut': 460, 'tour': [18, 0, 0],
        'pres': [((0, 0, -0.27), 0.185, [22, -14, 38]), ((0, 0, -0.03), 0.165, [24, -30, 38]), ((0, 0, 0.10), 0.165, [22, 42, 38])],
        'main': {'main': 'sword', 'armure': 1, 'qui': 1, 'cap': -42, 'look': [0.26, 1.06, -0.52], 'half': 0.92}}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
