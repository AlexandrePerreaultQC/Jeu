"""58. La hallebarde : l'atgeir au corbeau, la hallebarde du guet, la gaffe des dépeceurs.
python e58_hallebarde.py <dossier> [choix] [brouillon]   (le tranchant regarde vers -y)"""
from forge import *  # noqa: F401,F403


def talons(bag, mat, z0, r, long, sides=8):
    """Une pointe de fer au bout de la hampe."""
    fuseau(bag, mat, [z0, z0 + 0.005, z0 + 0.030, z0 + 0.038, z0 + 0.055, z0 + long], [r, r + 0.0035, r + 0.0038, r + 0.0010, r - 0.0010, 0.0008], [r, r + 0.0035, r + 0.0038, r + 0.0010, r - 0.0010, 0.0008], sides)


def atgeir(e):
    """Une grande lame courbe à un tranchant, corroyée, un corbeau d'argent sur le plat, un croc au dos ; frêne et corde."""
    fil_ = De.curve([(-1.3900, -0.0480), (-1.4400, -0.0980), (-1.5400, -0.1360), (-1.6700, -0.1440), (-1.8100, -0.1160), (-1.9300, -0.0540), (-2.0200, 0.0280)], 54)
    dos = De.curve([(-2.0200, 0.0280), (-1.9200, 0.0200), (-1.7800, 0.0060), (-1.6600, 0.0100), (-1.5900, 0.0180)], 26)
    croc_ = np.vstack([De.curve([(-1.5900, 0.0180), (-1.6060, 0.0560), (-1.6400, 0.0940), (-1.6900, 0.1240)], 12), De.curve([(-1.6900, 0.1240), (-1.6300, 0.1160), (-1.5700, 0.0880), (-1.5300, 0.0480), (-1.4900, 0.0230)], 14)[1:]])
    bas = [(-1.4400, 0.0210), (-1.3900, 0.0210)]
    contour = np.vstack([fil_, dos[1:], croc_[1:], bas])
    df = lambda z, y: loin(np.stack([z, y], 1), fil_)

    def half(z, y):
        P2 = np.stack([z, y], 1)
        d, b = df(z, y), bord(P2, contour)
        plein = np.where(y > 0.022, np.minimum(0.0075, 0.0010 + 0.42 * b), 0.0098 - 0.0040 * np.clip((-y) / 0.13, 0, 1))
        plein = np.where((z > -1.47) & (y > -0.040), 0.0110, plein)
        plein = np.minimum(plein, 0.0030 + 0.8 * b)
        return np.where(d < 0.036, np.minimum(plein, 0.0062 * d / 0.036), plein)
    bag = L.Kitbag()
    tole(bag, 'metal_lame', contour, half, (0, 0, 0), (Z, Y, X), (), 0.0300, 0.0190, grads=lambda z, y: np.clip(1 - df(z, y) / 0.036, 0, 1), rails=[decale(fil_, 0.036, (-1.66, 0), 0.0200)])
    e.add('hallebarde', bag, 'fer', 16)
    bag = L.Kitbag()
    z = np.array([-1.4900, -1.4700, -1.4300, -1.3900, -1.2700, -1.2300, -1.2260])
    r = np.array([0.0080, 0.0180, 0.0235, 0.0240, 0.0250, 0.0255, 0.0215])
    fuseau(bag, 'metal_douille', z, r * np.array([0.9, 0.9, 0.95, 1, 1, 1, 1]), r, 12)
    for s in (-1, 1):
        J.section(bag, 'metal_douille', [(s * 0.0225, 0, -1.240), (s * 0.0232, 0, -1.120), (s * 0.0228, 0, -0.985), (s * 0.0224, 0, -0.955), (s * 0.0220, 0, -0.920)], [0.0105, 0.0100, 0.0090, 0.0125, 0.0008], [0.0026, 0.0026, 0.0024, 0.0022, 0.0010], (s, 0, 0), 8, power=2.6)
    talons(bag, 'metal_douille', 0.660, 0.0200, 0.140)
    e.add('hallebarde', bag, 'douille', 28)
    bag = L.Kitbag()
    for s in (-1, 1):
        for z0 in (-1.200, -1.110, -1.020):
            rivet(bag, 'metal_argent', (s * 0.0252, 0, z0), (s, 0, 0), 0.0052, 0.6, 7)
    for z1, k in ((-1.4080, 0.0245), (-1.2440, 0.0260), (-0.700, 0.0212), (-0.185, 0.0212), (0.150, 0.0212), (0.520, 0.0212)):
        bague(bag, 'metal_argent', z1 - 0.0060, [(k - 0.003, 0.0), (k + 0.0020, 0.0008), (k + 0.0006, 0.0040), (k + 0.0034, 0.0060), (k + 0.0006, 0.0080), (k + 0.0020, 0.0112), (k - 0.003, 0.0120)], 14)
    e.add('hallebarde', bag, 'argent', 36)
    bag = L.Kitbag()
    fuseau(bag, 'bois_hampe', np.array([-1.250, -0.80, -0.30, 0.20, 0.690]), 0.0205 + 0 * np.arange(5), 0.0212 + 0 * np.arange(5), 12)
    e.add('hallebarde', bag, 'hampe', 50)
    garnitures(e, 'hallebarde', ((-0.685, -0.205), (-0.110, 0.130)), 'cuir_ruban', 'corde_lien', 0.0211, 13, 0.0360, 0.022, 0.0028)
    bag = L.Kitbag()
    houppe(bag, 'crin_gris', -1.215, 0.210, 0.0300, 0.0520, 20, seed=5)
    e.add('hallebarde', bag, 'crin', 60, sheets=('crin_gris',))
    bag = L.Kitbag()
    fil(bag, 'corde_lien', -1.226, -1.196, 0.0030, lambda q: 0.0285 + 0 * q, 14)
    e.add('hallebarde', bag, 'lien', 50)

    oiseau = De.Dessin(0.60, 0.30, -2.03, -0.15)                            # un corbeau en vol, bec vers la pointe
    ici = lambda P: np.asarray(P, float) * [-0.170, 0.170] + [-1.5550, -0.0480]
    aile = [(0.64, 0.06), (0.60, 0.24), (0.51, 0.36), (0.36, 0.42), (0.18, 0.43), (0.25, 0.35), (0.08, 0.335), (0.20, 0.265), (0.05, 0.225), (0.20, 0.180), (0.09, 0.125), (0.30, 0.070)]
    sous = [(0.58, -0.06), (0.52, -0.22), (0.42, -0.32), (0.27, -0.36), (0.13, -0.34), (0.22, -0.28), (0.08, -0.245), (0.22, -0.20), (0.11, -0.150), (0.34, -0.09)]
    corps = De.curve([(0.86, 0.095), (0.79, 0.135), (0.69, 0.120), (0.55, 0.085), (0.30, 0.055), (0.10, 0.060), (-0.12, 0.085), (-0.16, 0.030), (-0.17, -0.025), (-0.12, -0.065), (0.10, -0.030), (0.30, -0.055), (0.48, -0.100), (0.64, -0.095), (0.76, -0.035), (0.86, 0.010)], 160, True)
    for part in (aile, sous):
        oiseau.area(ici(part))
    oiseau.stroke(ici(corps), 0.0040, 0.0, True).area(ici(corps))
    oiseau.area(ici([(0.84, 0.095), (0.93, 0.085), (1.06, 0.020), (1.08, -0.020), (0.98, 0.010), (0.85, 0.010)]))
    oiseau.stroke(ici([(0.86, 0.046), (0.96, 0.040), (1.05, 0.008)]), 0.0011, 0.0)
    oiseau.disk(*ici([(0.79, 0.070)])[0], 0.0052, 0.0).disk(*ici([(0.79, 0.070)])[0], 0.0024)
    for a_, b_ in (((0.55, 0.30), (0.20, 0.385)), ((0.54, 0.24), (0.12, 0.300)), ((0.53, 0.18), (0.10, 0.225)), ((0.52, 0.125), (0.15, 0.150)), ((0.46, -0.22), (0.17, -0.310)), ((0.47, -0.17), (0.14, -0.225)), ((0.47, -0.125), (0.18, -0.150)), ((0.10, 0.025), (-0.15, 0.045)), ((0.10, 0.000), (-0.16, 0.000)), ((0.10, -0.012), (-0.13, -0.040))):
        oiseau.stroke(ici([a_, b_]), 0.0015, 0.0)
    oiseau.stroke(ici(De.spiral(0.505, 0.005, 0.070, 1.6, 0.4, 1)), 0.0016, 0.0)
    for k in range(4):
        oiseau.stroke(ici([(0.72 - 0.030 * k, 0.095 - 0.01 * k), (0.70 - 0.030 * k, 0.030), (0.72 - 0.030 * k, -0.045 - 0.012 * k)]), 0.0011, 0.0)
    for k in range(3):                                                      # trois points de brume vers la pointe
        oiseau.disk(-1.800 - 0.040 * k, -0.044 + 0.017 * k, 0.0060 - 0.0012 * k).disk(-1.800 - 0.040 * k, -0.044 + 0.017 * k, 0.0024 - 0.0005 * k, 0.0)
    ligne = decale(fil_, 0.0430, (-1.66, 0.0), 0.004)
    oiseau.stroke(ligne, 0.0017)

    def lame_(t):
        z_, y_ = t.P[:, 2], t.P[:, 1]
        t.E = t.E * L.step(0.0060, 0.0030, bord(np.stack([z_, y_], 1), contour))
        c, h = fer(t, (44, 47, 56), (98, 104, 117), 1, rust=0.04, hammer=0.35)
        c = L.mix(c, c * (0.80 + 0.42 * L.step(-0.4, 0.4, np.sin((y_ * 0.8 + z_ * 0.25) * 560 + 5 * bruit(t, 12, 3, 2))))[:, None], 0.75)
        a_, ha = acier(t, *ACIER, 3, meule='z')
        on = L.step(0.02, 0.08, t.G)
        c, h = L.mix(c, a_, on), h * (1 - on)
        plat = np.abs(t.N[:, 0]) > 0.55
        m, m3 = oiseau.read(z_, y_) * plat, oiseau.read(z_, y_, 5.0) * plat
        c, h = incruster(t, c, h, m, ARGENT, 4, m3, worn=0.10)
        return L.mix(c, (190, 196, 207), np.clip(t.E * 0.5, 0, 1)), h

    def hampe(t):
        c, h = frene(t, (100, 76, 52), (184, 152, 108), 7, rings=100)
        on, tone = tresse_ronde(t, 0.0208, 0.054, 3, 0.0052)
        z_ = t.P[:, 2]
        zone = ((z_ > 0.180) & (z_ < 0.480))
        fond = zone * (1 - on)
        c = L.mix(c, (36, 28, 24), fond * 0.78)
        c = np.where((zone & (on > 0))[:, None], c * (0.55 + 0.55 * tone)[:, None], c)
        return c, h - 0.0010 * fond

    e.recipes = {'metal_lame': lame_, 'metal_douille': lambda t: fer(t, (46, 49, 57), (102, 108, 120), 5, rust=0.05, hammer=0.6), 'metal_argent': lambda t: poli(t, *ARGENT, 8, (44, 44, 50), 0.42), 'bois_hampe': hampe,
                 'cuir_ruban': lambda t: cuir(t, (40, 47, 60), (88, 102, 122), 10, 0.0360), 'corde_lien': lambda t: torons(t, (70, 74, 78), (166, 172, 172), 0.0056, 0.0064, 11), 'crin_gris': lambda t: frange(t, (38, 41, 49), (112, 119, 131), 12)}
    e.fine = {'metal_lame': 1.5, 'metal_douille': 1.0, 'bois_hampe': 0.62, 'cuir_ruban': 0.75, 'crin_gris': 0.7}


def guet(e):
    """Fer en croissant creux percé d'une croix de trèfles, bec ajouré, longue pointe carrée, gland rouge et or."""
    fil_ = De.curve([(-1.7100, -0.2300), (-1.6400, -0.1880), (-1.5700, -0.1740), (-1.5000, -0.1880), (-1.4300, -0.2300)], 32)
    haut = De.curve([(-1.6350, -0.0180), (-1.6300, -0.0700), (-1.6450, -0.1300), (-1.6800, -0.1800), (-1.7100, -0.2300)], 18)
    bas = De.curve([(-1.4300, -0.2300), (-1.4600, -0.1800), (-1.4950, -0.1300), (-1.5100, -0.0700), (-1.5050, -0.0180)], 18)
    contour = np.vstack([haut, fil_[1:], bas[1:]])
    trous = [De.foil(4, 0.0330, 45)[::3] + [-1.5700, -0.1130]] + [De.arc(-1.5700 + s * 0.0520, -0.1300, 0.0085, 0, 360, 9)[:-1] for s in (-1, 1)] + [De.arc(-1.5700, -0.0550, 0.0085, 0, 360, 9)[:-1]]
    df = lambda z, y: loin(np.stack([z, y], 1), fil_)

    def half(z, y):
        d = df(z, y)
        plein = 0.0110 - 0.0050 * np.clip(-y / 0.17, 0, 1)
        return np.where(d < 0.026, np.minimum(plein, 0.0060 * d / 0.026), plein)
    bag = L.Kitbag()
    tole(bag, 'metal_fer', contour, half, (0, 0, 0), (Z, Y, X), trous, 0.0260, 0.0150, grads=lambda z, y: np.clip(1 - df(z, y) / 0.026, 0, 1), rails=[decale(fil_, 0.026, (-1.57, 0), 0.0160)])
    bec = np.vstack([De.curve([(-1.6250, 0.0180), (-1.6350, 0.0600), (-1.6200, 0.1100), (-1.5650, 0.1560), (-1.4950, 0.1820)], 16), De.curve([(-1.4950, 0.1820), (-1.5320, 0.1420), (-1.5480, 0.1060), (-1.5320, 0.0700), (-1.5150, 0.0180)], 14)[1:]])
    trou = [De.foil(3, 0.0165, 90)[::3] + [-1.5830, 0.0780]]
    tole(bag, 'metal_fer', bec, lambda z, y: np.minimum(0.0090, 0.0008 + 0.55 * bord(np.stack([z, y], 1), bec)), (0, 0, 0), (Z, Y, X), trou, 0.0240, 0.0150)
    O.lathe(bag, 'metal_fer', (0, 0, -1.655), -Z, [(0.0200, 0.0), (0.0300, 0.0100), (0.0300, 0.0180), (0.0190, 0.0300), (0.0225, 0.0560), (0.0150, 0.2000), (0.0004, 0.3950)], 4, X)
    fuseau(bag, 'metal_fer', [-1.665, -1.655, -1.480, -1.465], [0.0200, 0.0240, 0.0250, 0.0230], [0.0200, 0.0240, 0.0250, 0.0230], 8)
    e.add('hallebarde', bag, 'fer', 18)
    bag = L.Kitbag()
    O.lathe(bag, 'metal_laiton', (0, 0, -1.360), -Z, [(0.0220, 0.0), (0.0290, 0.0010), (0.0300, 0.0080), (0.0262, 0.0130), (0.0252, 0.0600), (0.0268, 0.0900), (0.0340, 0.0980), (0.0350, 0.1080), (0.0270, 0.1160)], 16, X)
    for s in (-1, 1):
        O.lathe(bag, 'metal_laiton', (s * 0.0215, 0, -1.5700), (s, 0, 0), [(0.0210, 0.0), (0.0210, 0.0040), (0.0170, 0.0062), (0.0110, 0.0055)], 20, Y, wobble=lambda t, k: 1 + 0.14 * np.cos(6 * t) * (np.asarray(k) < 0.7))
        rivet(bag, 'pierre', (s * 0.0268, 0, -1.5700), (s, 0, 0), 0.0105, 0.62, 9)
    for z1 in (-0.712, -0.200, -0.127, 0.118):
        bague(bag, 'metal_laiton', z1, [(0.0210, 0.0), (0.0262, 0.0008), (0.0272, 0.0055), (0.0262, 0.0102), (0.0210, 0.0110)], 14)
    O.lathe(bag, 'metal_laiton', (0, 0, 0.660), Z, [(0.0205, 0.0), (0.0255, 0.0010), (0.0260, 0.0090), (0.0230, 0.0140), (0.0230, 0.0600), (0.0270, 0.0680), (0.0270, 0.0800), (0.0180, 0.0900), (0.0120, 0.1020), (0.0170, 0.1140), (0.0160, 0.1280), (0.0006, 0.1400)], 14, X)
    for z1 in np.concatenate([np.arange(-1.120, -0.740, 0.0920), np.arange(0.180, 0.640, 0.0920)]):
        for a in (0, math.pi / 2, math.pi, 3 * math.pi / 2):
            w = np.array([math.cos(a), math.sin(a), 0])
            rivet(bag, 'metal_laiton', w * 0.0206 + Z * z1, w, 0.0048, 0.6, 6)
    e.add('hallebarde', bag, 'laiton', 32)
    bag = L.Kitbag()
    fuseau(bag, 'bois_laque', np.array([-1.365, -0.70, 0.10, 0.675]), 0.0213 + 0 * np.arange(4), 0.0213 + 0 * np.arange(4), 8)
    for a, b in ((-0.703, -0.198), (-0.118, 0.120)):
        z = np.linspace(a, b, 5)
        fuseau(bag, 'cuir_poignee', z, 0.0240 + 0 * z, 0.0240 + 0 * z, 12)
    e.add('hallebarde', bag, 'hampe', 30)
    bag = L.Kitbag()
    houppe(bag, 'laine_frange', -1.332, 0.170, 0.0290, 0.0520, 24)
    e.add('hallebarde', bag, 'frange', 60, sheets=('laine_frange',))
    bag = L.Kitbag()
    O.lathe(bag, 'metal_filet', (0, 0, -1.3440), Z, [(0.0240, 0.0), (0.0325, 0.0030), (0.0345, 0.0100), (0.0325, 0.0170), (0.0285, 0.0200)], 18, X)
    for a, b in ((-0.703, -0.198), (-0.118, 0.120)):
        helice(bag, 'metal_filet', a, b, 5.0 if a < -0.3 else 2.5, lambda q: 0.0244 + 0 * q, 0.0019, 4, per=11)
    e.add('hallebarde', bag, 'filet', 50)

    fins = [De.foil(4, 0.0330, 45) + [-1.5700, -0.1130]] + [De.arc(-1.5700 + s * 0.0520, -0.1300, 0.0085, 0, 360, 30)[:-1] for s in (-1, 1)] + [De.arc(-1.5700, -0.0550, 0.0085, 0, 360, 30)[:-1], De.foil(3, 0.0165, 90) + [-1.5830, 0.0780]]
    orne = De.Dessin(0.34, 0.46, -1.74, -0.25)
    for f_, k in zip(fins, (1.20, 1.45, 1.45, 1.45, 1.26)):
        c0 = f_.mean(0)
        orne.stroke((f_ - c0) * k + c0, 0.0019, 1, True)
    orne.stroke(decale(fil_, 0.0330, (-1.57, 0), 0.003), 0.0021).stroke(decale(fil_, 0.0390, (-1.57, 0), 0.003), 0.0010)
    for s in (-1, 1):
        tige = De.curve([(-1.5700 + s * 0.0300, -0.0420), (-1.5700 + s * 0.0440, -0.0700), (-1.5700 + s * 0.0400, -0.0980), (-1.5700 + s * 0.0560, -0.1060)], 40)
        orne.stroke(tige, np.linspace(0.0022, 0.0012, 40))
        for q, r_, w in ((12, 0.0070, 1), (24, 0.0075, -1), (38, 0.0060, 1)):
            orne.stroke(De.spiral(tige[q][0] + s * w * r_ * 0.9, tige[q][1], r_, 1.3, 0.0 if s * w < 0 else math.pi, s * w), 0.0012)
        for p in De.petals(3, 0.0130, 0.0070, 0.10, 270 + s * 40):
            orne.area(p + [-1.5700 + s * 0.0950, -0.1810])

    def fer_(t):
        z_, y_ = t.P[:, 2], t.P[:, 1]
        plat = (np.abs(t.N[:, 0]) > 0.55) * (np.abs(t.P[:, 0]) < 0.0125)
        d_ = np.where(y_ > 0.018, bord(np.stack([z_, y_], 1), bec), bord(np.stack([z_, y_], 1), contour))
        t.E = np.where(plat, t.E * L.step(0.0060, 0.0030, d_), t.E)
        c, h = acier(t, (80, 85, 96), (180, 187, 199), 21, rust=0.0, meule='z')
        champ = plat * L.step(0.0330, 0.0345, loin(np.stack([z_, y_], 1), fil_)) * (y_ < 0.0) + plat * L.step(0.0045, 0.0060, bord(np.stack([z_, y_], 1), bec)) * (y_ > 0.018)
        c = L.mix(c, bleui(t, 22), np.clip(champ, 0, 1) * 0.95)
        m = orne.read(z_, y_) * plat
        for z1 in (-1.700, -1.706):
            m = np.maximum(m, L.step(0.0012, 0.0006, np.abs(z_ - z1)) * (np.abs(y_) < 0.026))
        return incruster(t, c, h, m, OR, 23, None, worn=0.08)

    def laque(t):
        c, h = cuir(t, (20, 19, 24), (50, 45, 50), 26)
        s = np.abs(((np.arctan2(t.P[:, 1], t.P[:, 0]) / math.tau + t.P[:, 2] / 0.300) % 1) - 0.5) * 0.300
        c = L.mix(c, (104, 24, 30), L.step(0.044, 0.042, s) * 0.88)
        return L.mix(c, (200, 156, 82), L.step(0.0022, 0.0012, np.abs(s - 0.0460)) * 0.85), h

    def pierre(t):
        d = np.hypot(t.P[:, 1], t.P[:, 2] + 1.5700) / 0.0105
        c = L.mix((172, 24, 36), (58, 6, 16), np.clip(d * 1.05, 0, 1))
        return L.mix(c, (255, 224, 214), np.exp(-(((t.P[:, 1] / 0.0105 + 0.30) ** 2 + ((t.P[:, 2] + 1.57) / 0.0105 + 0.32) ** 2) / 0.035)) * 0.9), 0 * d

    e.recipes = {'metal_fer': fer_, 'metal_laiton': lambda t: poli(t, *LAITON, 27, amount=0.32), 'bois_laque': laque, 'cuir_poignee': lambda t: cuir(t, (54, 14, 18), (108, 32, 34), 28), 'pierre': pierre,
                 'laine_frange': lambda t: frange(t, (62, 12, 18), (134, 32, 34), 29, (-1.225, -1.190, (196, 154, 84))), 'metal_filet': lambda t: poli(t, *OR, 30, (66, 42, 22), 0.40)}
    e.fine = {'metal_fer': 1.45, 'metal_laiton': 0.9, 'bois_laque': 0.60, 'cuir_poignee': 0.72}


def gaffe(e):
    """Un couteau à lard en os de baleine au fil de bronze, le croc d'une gaffe, un bec d'espadon, un flotteur de verre."""
    bag = L.Kitbag()
    fil_ = De.curve([(-1.6900, -0.1500), (-1.6450, -0.1900), (-1.5700, -0.2060), (-1.4700, -0.1960), (-1.4050, -0.1500)], 30)
    lame_o = np.vstack([De.curve([(-1.6150, 0.0100), (-1.6250, -0.0500), (-1.6550, -0.1050), (-1.6900, -0.1500)], 14), fil_[1:], De.curve([(-1.4050, -0.1500), (-1.4550, -0.1050), (-1.4850, -0.0500), (-1.4900, 0.0100)], 14)[1:]])
    df = lambda z, y: loin(np.stack([z, y], 1), fil_)
    tole(bag, 'os_lame', lame_o, lambda z, y: np.minimum(0.0150 - 0.0060 * np.clip(-y / 0.18, 0, 1), 0.0035 + 0.7 * bord(np.stack([z, y], 1), lame_o)), (0, 0, 0), (Z, Y, X), [De.arc(-1.5500, -0.0900, 0.0150, 0, 360, 11)[:-1]], 0.0260, 0.0170)
    e.add('hallebarde', bag, 'os', 38)
    bag = L.Kitbag()
    T_ = L.unit(np.gradient(fil_, axis=0))
    out = np.stack([-T_[:, 1], T_[:, 0]], 1)
    out = np.where((out[:, 1] > 0)[:, None], -out, out)
    n = len(fil_)
    fade = np.clip(np.minimum(np.arange(n), n - 1 - np.arange(n)) / 3, 0.15, 1)
    rows = []
    for (z, y), (a, b), k, g in zip(fil_, out, fade, 0.0016 * np.sin(np.arange(n) * 2.1)):
        prof = [(-0.026, 0.0100), (-0.022, 0.0118), (-0.002, 0.0098), (0.027 + g, 0.0002)]
        rows.append([(k * h, y + b * d * k, z + a * d * k) for d, h in prof] + [(-k * h, y + b * d * k, z + a * d * k) for d, h in prof[::-1]])
    rows = np.array(rows)
    bag.grid('metal_fil', rows, L.arc_length(rows[:, 0]), np.array([0, 0.005, 0.024, 0.054, 0.0545, 0.084, 0.103, 0.108, 0.129]), closed=True, caps=True, grads=np.tile([0, 0, 0.35, 1, 1, 0.35, 0, 0], n))
    e.add('hallebarde', bag, 'fil', 24)
    bag = L.Kitbag()
    for k in (4, 10, 15, 20, 25):
        z, y = fil_[k] - out[k] * 0.0120
        for s in (-1, 1):
            rivet(bag, 'metal_bronze', (s * 0.0118, y, z), (s, 0, 0), 0.0062, 0.6, 7)
    # le croc de la gaffe : une douille, un crochet rond, sa pointe
    P_ = L.spline([(0, 0.014, -1.5400), (0, 0.070, -1.5560), (0, 0.128, -1.5360), (0, 0.158, -1.4840), (0, 0.142, -1.4320), (0, 0.104, -1.4100)], 18)
    u = np.linspace(0, 1, 18)
    L.tube(bag, 'metal_bronze', P_, np.interp(u, [0, 0.2, 0.7, 0.94, 1.0], [0.0210, 0.0180, 0.0140, 0.0060, 0.0006]), 9)
    O.lathe(bag, 'metal_bronze', (0, 0, -1.340), -Z, [(0.0235, 0.0), (0.0310, 0.0010), (0.0325, 0.0080), (0.0285, 0.0130), (0.0275, 0.0700), (0.0290, 0.1300), (0.0330, 0.1360), (0.0330, 0.1480), (0.0290, 0.1540), (0.0280, 0.2600), (0.0330, 0.2680), (0.0330, 0.2800), (0.0240, 0.2880), (0.0200, 0.3000)], 14, X)
    e.add('hallebarde', bag, 'bronze', 34)
    # le bec d'un espadon : plat, long, dentelé d'un rien
    bag = L.Kitbag()
    d = np.linspace(0, 0.400, 12)
    demi = np.interp(d, [0, 0.03, 0.20, 0.36, 0.400], [0.0180, 0.0230, 0.0170, 0.0085, 0.0008])
    lame(bag, 'os_bec', d, -demi, demi, np.interp(d, [0, 0.2, 0.38, 0.400], [0.0260, 0.0170, 0.0080, 0.0015]), [(0, 0.10, 0), (0.12, 0.55, 0), (0.36, 0.92, 0), (0.5, 0.80, 0), (0.64, 0.92, 0), (0.88, 0.55, 0), (1, 0.10, 0)], 0, -1.620)
    e.add('hallebarde', bag, 'bec', 40)
    bag = L.Kitbag()
    pts = L.spline([(0, 0, -1.360), (0.002, 0.002, -1.150), (-0.002, 0.001, -0.920), (0, 0, -0.700), (0, 0, -0.300), (0, 0, 0.0), (0, 0, 0.200), (0.002, 0.002, 0.420), (0, 0, 0.740)], 20)
    u = np.linspace(0, 1, 20)
    L.tube(bag, 'bois_derive', pts, 0.0215 + 0.0012 * np.sin(u * 23), 10)
    e.add('hallebarde', bag, 'hampe', 60)
    bag = L.Kitbag()
    O.lathe(bag, 'os_bec', (0, 0, 0.700), Z, [(0.0225, 0.0), (0.0275, 0.0040), (0.0280, 0.0160), (0.0245, 0.0260), (0.0200, 0.0560), (0.0120, 0.0840), (0.0010, 0.1000)], 11, X)
    e.add('hallebarde', bag, 'talon', 40)
    # l'os est lié à la douille ; un flotteur pend court, serré contre la hampe
    bag = L.Kitbag()
    for w_ in (-1, 1):
        for j in range(3):
            q = np.arange(14) / 14 * math.tau
            u_ = L.unit(np.array([0, w_ * 1.0, 1.0]))
            pw = lambda v: np.sign(v) * np.abs(v) ** 0.72
            K.closed_tube(bag, 'corde', np.array([0, 0.004, -1.5530]) + np.cross(u_, X) * (j - 1) * 0.0112 + pw(np.cos(q))[:, None] * u_ * 0.0500 + pw(np.sin(q))[:, None] * X * 0.0350, 0.0056, 4, np.cross(u_, X), ref=K.CORD)
    c = np.array([0.0, 0.0640, -1.1700])
    flotteur(bag, c, 0.0440, Z, 6, 0.0028, 4)
    for z0, k in ((-1.2650, 3), (-1.1000, 3), (0.180, 3), (0.690, 3)):
        for j in range(k):
            b = np.arange(12) / 12 * math.tau
            K.closed_tube(bag, 'corde', np.stack([np.cos(b) * 0.0258, np.sin(b) * 0.0258, z0 + j * 0.0092 + 0.0016 * np.sin(b + j)], 1), 0.0051, 4, Z, ref=K.CORD)
    for a in (-1, 1):                                                       # deux bouts retiennent le filet
        L.tube(bag, 'corde', L.spline([(0, 0.0640, -1.1700 + a * 0.044), (0, 0.0520, -1.1700 + a * 0.066), (0, 0.0300, -1.1700 + a * 0.080)], 6), 0.0042, 4, ref=K.CORD)
    e.add('hallebarde', bag, 'corde', 70)
    garnitures(e, 'hallebarde', ((-0.690, -0.200), (-0.115, 0.130)), 'cuir_phoque', 'corde_noire', 0.0226, 12, 0.0400, 0.022, 0.0032)

    marque = De.Dessin(0.32, 0.24, -1.71, -0.21)                            # gravé : une baleine sous les vagues, des barques au-dessus
    b_ = De.curve([(0.0, 0.05), (0.18, 0.26), (0.50, 0.34), (0.95, 0.27), (1.30, 0.10), (1.52, 0.06), (1.70, 0.24), (1.80, 0.34), (1.78, 0.12), (1.88, -0.12), (1.66, -0.02), (1.48, -0.05), (1.20, -0.14), (0.80, -0.24), (0.40, -0.24), (0.10, -0.12)], 160, True)
    marque.stroke(b_ * [0.072, 0.072] + [-1.6200, -0.1480], 0.0019, 1, True).disk(-1.5880, -0.1430, 0.0020)
    for k in np.linspace(0.12, 0.95, 8):
        marque.stroke(np.array([(k, -0.10), (k + 0.12, -0.21)]) * 0.072 + [-1.6200, -0.1480], 0.0011)
    for k in range(2):
        z = np.linspace(-1.6000, -1.5000, 80)
        marque.stroke(np.stack([z, -0.0600 + 0.0110 * k + 0.0026 * np.sin(z * 300 + k)], 1), 0.0014)
    for z0 in (-1.5850, -1.5180):
        marque.stroke([(z0 - 0.0110, -0.0360), (z0 - 0.0070, -0.0420), (z0 + 0.0070, -0.0420), (z0 + 0.0110, -0.0360), (z0 - 0.0110, -0.0360)], 0.0013).stroke([(z0, -0.0360), (z0, -0.0200), (z0 + 0.0070, -0.0300), (z0, -0.0320)], 0.0012)

    def lame_(t):
        c, h = os_(t, (142, 118, 84), (220, 206, 174), 41, axis=1, pores=0.9)
        m = marque.read(t.P[:, 2], t.P[:, 1], 0.6) * (np.abs(t.N[:, 0]) > 0.45)
        return graver(t, c, h, m, (40, 32, 30), 0.0006, 0.90)

    def fil_bronze(t):
        c, h = vert(t, (116, 82, 46), (222, 176, 104), 42, amount=0.42)
        return L.mix(c, (238, 204, 138), L.step(0.55, 0.95, t.G) * 0.75), h

    def bec_(t):
        c, h = os_(t, (112, 92, 68), (206, 190, 156), 43, pores=0.6)
        return L.mix(c, (74, 66, 62), L.step(-1.80, -2.00, t.P[:, 2]) * 0.45), h

    e.recipes = {'os_lame': lame_, 'metal_fil': fil_bronze, 'metal_bronze': lambda t: vert(t, seed=44, amount=0.42), 'os_bec': bec_, 'bois_derive': lambda t: frene(t, (88, 80, 70), (168, 158, 140), 45, rings=74, crack=0.9),
                 'cuir_phoque': lambda t: cuir(t, (52, 50, 48), (118, 114, 106), 46, 0.0400), 'corde_noire': lambda t: torons(t, (38, 32, 28), (104, 88, 68), 0.0064, 0.0080, 47)}
    e.swatches['verre_flotteur'] = VERRE_MARIN()
    e.cord('corde', (86, 72, 50), (184, 162, 122))
    e.fine = {'os_lame': 1.4, 'metal_fil': 1.3, 'metal_bronze': 1.0, 'bois_derive': 0.60, 'cuir_phoque': 0.72}


CHOIX = {'numero': 58, 'element': 'La hallebarde', 'choix': {
    1: {'titre': "L'atgeir au corbeau", 'texte': "Une longue lame courbe où plonge un corbeau d'argent, un croc au dos, du crin gris sous la douille.", 'fait': atgeir},
    2: {'titre': 'La hallebarde du guet', 'texte': "Un croissant bleu et or percé d'un quatre-feuilles, un bec ajouré, une longue pointe, un gland rouge.", 'fait': guet},
    3: {'titre': 'La gaffe des dépeceurs', 'texte': "Un couteau à lard en os au fil de bronze, le croc d'une gaffe, un bec d'espadon et un flotteur de verre.", 'fait': gaffe}}}

VUES = {'pose': 'profil', 'jeu': 'halberd', 'haut': 360, 'tour': [0, 20, 0], 'marge': 1.14,
        'pres': [((0, -0.02, -1.640), 0.340, [10, 26, -14]), ((0, -0.02, -1.640), 0.340, [10, 154, 14]), ((0, 0, -0.300), 0.420, [14, -20, 38])],
        'main': {'main': 'halberd', 'armure': 1, 'qui': 1, 'cap': -42, 'look': [0.06, 1.55, -0.35], 'half': 1.62}}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
