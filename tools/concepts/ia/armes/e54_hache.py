"""54. La hache : la barbue aux bêtes d'argent, la hache du guet à trèfles, la mâchoire du dépeceur.
python e54_hache.py <dossier> [choix] [brouillon]   (le tranchant regarde vers -y)"""
from forge import *  # noqa: F401,F403

TETE = -0.735           # l'axe de la tête, le long du manche (m)


def fer_de_hache(contour, oeil, epais, fil=0.030):
    """Demi-épaisseur d'une tête de hache : pleine autour du manche (oeil : rayon), elle descend jusqu'au fil.
    contour : le bord (z, y) ; fil : largeur du biseau."""
    y0, y1 = oeil, float(-contour[:, 1].min())

    def half(z, y):
        k = np.clip((-y - y0 * 0.6) / (y1 - y0 * 0.6), 0, 1)
        plein = epais * (1 - 0.62 * k ** 0.8)
        return plein
    return half


def barbue(e):
    """Hache barbue des gens du nord : une bête d'argent se mord la queue sur chaque joue ; frêne et corde."""
    bag = L.Kitbag()
    fil_ = De.curve([(-0.900, -0.3420), (-0.840, -0.3560), (-0.760, -0.3560), (-0.680, -0.3420), (-0.600, -0.3080), (-0.545, -0.2620)], 40)
    haut = De.curve([(-0.782, -0.0260), (-0.790, -0.0700), (-0.806, -0.1500), (-0.840, -0.2450), (-0.900, -0.3420)], 26)
    barbe = De.curve([(-0.545, -0.2620), (-0.590, -0.2350), (-0.640, -0.1900), (-0.672, -0.1300), (-0.684, -0.0750), (-0.690, -0.0260)], 26)
    talon = [(-0.6900, 0.0260), (-0.7000, 0.0340), (-0.7120, 0.0560), (-0.7600, 0.0560), (-0.7720, 0.0340), (-0.7820, 0.0260)]
    bord_ = np.vstack([haut, fil_[1:], barbe[1:], np.array(talon)])
    dist_fil = lambda z, y: loin(np.stack([z, y], 1), fil_)

    def half(z, y):
        k = np.clip((-y - 0.030) / 0.30, 0, 1)
        d = dist_fil(z, y)
        plein = 0.0255 - 0.0185 * k ** 0.55
        plein = np.where(y > -0.026, 0.0265 - 0.0060 * np.clip((y - 0.030) / 0.026, 0, 1), plein)
        return np.where(d < 0.034, np.minimum(plein, 0.0072 * d / 0.034), plein)
    tole(bag, 'metal_tete', bord_, half, (0, 0, 0), (Z, Y, X), (), 0.0190, 0.0110, grads=lambda z, y: np.clip(1 - dist_fil(z, y) / 0.034, 0, 1), rails=[decale(fil_, 0.034, (-0.74, 0), 0.0120)])
    e.add('hache', bag, 'tete', 14)
    bag = L.Kitbag()
    z = np.concatenate([[-0.812, -0.808, -0.790, -0.760, -0.700], np.linspace(-0.62, 0.10, 8), [0.150, 0.185, 0.205, 0.216, 0.220]])
    w = pchip([-0.812, -0.80, -0.70, -0.40, 0.0, 0.12, 0.18, 0.205, 0.220], [0.0150, 0.0190, 0.0190, 0.0190, 0.0200, 0.0205, 0.0240, 0.0230, 0.0060], z)
    h = pchip([-0.812, -0.80, -0.70, -0.40, 0.0, 0.12, 0.18, 0.205, 0.220], [0.0200, 0.0250, 0.0250, 0.0235, 0.0240, 0.0250, 0.0330, 0.0310, 0.0080], z)
    fuseau(bag, 'bois_manche', z, w, h, 14, 2.2)
    CP.box(bag, 'metal_coin', (0, 0, -0.8140), (0.0036, 0.0150, 0.0050), (X, Y, Z))
    e.add('hache', bag, 'manche', 46)
    bag = L.Kitbag()
    for z0 in (-0.684, -0.790):                                             # deux frettes d'argent serrent la tête
        fuseau(bag, 'metal_argent', z0 + np.array([-0.0050, -0.0040, 0.0, 0.0040, 0.0050]), np.array([0.019, 0.0225, 0.0240, 0.0225, 0.019]), np.array([0.025, 0.0285, 0.0300, 0.0285, 0.025]), 18, 2.2)
    for s in (-1, 1):                                                       # les éclisses de fer, le long du manche
        J.section(bag, 'metal_eclisse', [(s * 0.0200, 0, -0.680), (s * 0.0205, 0, -0.600), (s * 0.0200, 0, -0.520), (s * 0.0195, 0, -0.470), (s * 0.0188, 0, -0.440)], [0.0100, 0.0100, 0.0095, 0.0120, 0.0008], [0.0026, 0.0026, 0.0024, 0.0022, 0.0010], (s, 0, 0), 8, power=2.6)
        for z0 in (-0.650, -0.565, -0.478):
            rivet(bag, 'metal_argent', (s * 0.0224, 0, z0), (s, 0, 0), 0.0048, 0.6, 8)
    ruban(bag, 'cuir_ruban', -0.095, 0.120, 0.0300, 0.0032, lambda q: pchip([-0.4, 0.0, 0.12, 0.18], [0.0190, 0.0200, 0.0205, 0.0240], q), 14, 1.20)
    for a, b in ((-0.112, -0.090), (0.116, 0.138)):
        fil(bag, 'corde_lien', a, b, 0.0027, lambda q: pchip([-0.4, 0.0, 0.12, 0.18], [0.0194, 0.0204, 0.0210, 0.0244], q), 14, 1.22)
    # un lien de cuir passé dans le talon du manche, noué court
    anneau(bag, 'corde', (0, 0, 0.196), X, 0.0300, 0.0036, 16, 6, 1.0)
    e.add('hache', bag, 'garnitures', 40)

    bete = De.Dessin(0.42, 0.42, -0.93, -0.38)                              # la bête : un ruban qui se noue, sa tête mord sa queue
    corps = De.curve([(-0.812, -0.268), (-0.770, -0.226), (-0.716, -0.232), (-0.690, -0.268), (-0.720, -0.300), (-0.772, -0.292), (-0.800, -0.246), (-0.790, -0.186), (-0.744, -0.158), (-0.712, -0.186), (-0.728, -0.236), (-0.770, -0.262), (-0.806, -0.302), (-0.838, -0.300)], 260, True)
    bete.knot([corps], lambda u: 0.0185 - 0.0095 * np.abs(2 * u - 1) ** 3, 0.0024)
    pas = De.even(corps, 0.0078)                                            # une file de perles sombres sur le dos, sauf aux croisements
    rang = np.abs(np.arange(len(pas))[:, None] - np.arange(len(pas))[None])
    rang = np.minimum(rang, len(pas) - rang)
    libre = np.where(rang > 5, np.hypot(*(pas[:, None] - pas[None]).transpose(2, 0, 1)), 1.0).min(1) > 0.0150
    for z, y in pas[libre]:
        bete.disk(z, y, 0.0017, 0.0)
    for a, b, c, f_ in (((-0.700, -0.286), (-0.655, -0.300), (-0.640, -0.268), (-0.660, -0.246)), ((-0.752, -0.150), (-0.776, -0.112), (-0.744, -0.094), (-0.722, -0.118))):
        bete.stroke(De.curve([a, b, c, f_], 40), np.linspace(0.0085, 0.0022, 40))
    tete_ = De.curve([(-0.806, -0.286), (-0.824, -0.262), (-0.850, -0.262), (-0.874, -0.288), (-0.868, -0.302), (-0.846, -0.296), (-0.836, -0.312), (-0.812, -0.314)], 50, True)
    bete.stroke(tete_, 0.0060, 0.0, True).area(tete_)
    bete.disk(-0.8380, -0.2800, 0.0056, 0.0).disk(-0.8380, -0.2800, 0.0026)
    bete.stroke([(-0.8700, -0.2920), (-0.8520, -0.2890), (-0.8440, -0.2960)], 0.0018, 0.0)
    bete.stroke(De.curve([(-0.820, -0.264), (-0.806, -0.246), (-0.790, -0.250)], 16), np.linspace(0.0046, 0.0012, 16))
    cadre = De.even(np.vstack([haut[3:-5] + [0.0085, 0], fil_[4:-3] + [0, 0.050]]), 0.004, False)
    bete.stroke(De.curve([(-0.772, -0.052), (-0.784, -0.140), (-0.812, -0.222), (-0.848, -0.298)], 40), 0.0016)
    bete.stroke(De.curve([(-0.848, -0.298), (-0.780, -0.316), (-0.700, -0.306), (-0.624, -0.270), (-0.588, -0.244)], 40), 0.0016)
    bete.stroke(De.curve([(-0.700, -0.052), (-0.694, -0.100), (-0.678, -0.146), (-0.640, -0.200), (-0.588, -0.244)], 40), 0.0016)
    for k in range(7):                                                      # chevrons au-dessus de l'oeil
        bete.stroke([(-0.772 + 0.0115 * k, -0.046), (-0.7665 + 0.0115 * k, -0.034), (-0.761 + 0.0115 * k, -0.046)], 0.0017)

    def tete(t):
        z, y = t.P[:, 2], t.P[:, 1]
        c, h = fer(t, (46, 49, 57), (98, 105, 116), 1, rust=0.10, hammer=0.55)
        fil_net = L.step(0.02, 0.10, t.G)
        a_, ha = acier(t, *ACIER, 2, meule='x')
        strates = np.sin((y * 0.55 + z) * 620 + 5.0 * bruit(t, 16, 3, 3))                  # le tranchant rapporté, corroyé
        a_ = a_ * (1 - 0.14 * L.step(-0.2, 0.6, strates) * L.step(0.90, 0.5, t.G))[:, None]
        c, h = L.mix(c, a_, fil_net), h * (1 - fil_net)
        c = L.mix(c, (30, 30, 34), np.exp(-(((t.G - 0.06) / 0.035) ** 2)) * 0.5)
        plat = np.abs(t.N[:, 0]) > 0.6
        m, m3 = bete.read(z, y) * plat, bete.read(z, y, 5.0) * plat
        return incruster(t, c, h, m, ARGENT, 4, m3, worn=0.14)

    def manche(t):
        c, h = frene(t, (104, 78, 52), (190, 156, 110), 5, rings=90)
        z = t.P[:, 2]
        a = np.arctan2(t.P[:, 0] / 0.019, t.P[:, 1] / 0.024)
        for z0, z1 in ((-0.430, -0.330), (0.142, 0.172)):                                  # deux manchettes tressées, sculptées et noircies
            on = (z > z0) & (z < z1)
            u = (z - z0) / 0.0500 * math.tau * 0.5
            best = np.full(len(t), -9.0, F)
            tone = np.zeros(len(t), F)
            for k in range(3):
                p = u + k * math.tau / 3
                y_ = np.sin(p) * 0.92
                d = np.abs(np.angle(np.exp(1j * (a * 3 - y_ * 1.05)))) / 3 * 0.022
                up_ = np.cos(2 * p) + 0.0 * d
                w_ = L.step(0.0062, 0.0050, d)
                win = (w_ > 0.3) & (up_ > best)
                tone = np.where(win, 1 - (d / 0.0062) ** 2 * 0.55, tone)
                best = np.where(win, up_, best)
            fond = on * (best < -5)
            c = L.mix(c, (38, 28, 22), fond * 0.80)
            c = np.where((on & (best > -5))[:, None], c * (0.55 + 0.55 * tone)[:, None], c)
            h = h - 0.0012 * fond
            bordure = np.minimum(np.abs(z - z0), np.abs(z - z1))
            c = L.mix(c, (34, 26, 22), L.step(0.0026, 0.0016, bordure) * 0.85)
        return c, h

    e.recipes = {'metal_tete': tete, 'bois_manche': manche, 'metal_coin': lambda t: fer(t, seed=6), 'metal_eclisse': lambda t: fer(t, (50, 53, 60), (112, 118, 128), 7, hammer=0.5), 'metal_argent': lambda t: poli(t, *ARGENT, 8, (44, 44, 50), 0.45),
                 'cuir_ruban': lambda t: cuir(t, (40, 47, 60), (88, 102, 122), 9, 0.0300), 'corde_lien': lambda t: torons(t, (70, 74, 78), (166, 172, 172), 0.0054, 0.0066, 10)}
    e.cord('corde', (46, 40, 36), (112, 98, 82))
    e.fine = {'metal_tete': 1.1, 'bois_manche': 0.9}


def guet(e):
    """Hache du guet : croissant d'acier ajouré de trèfles, bec au talon, hampe laquée de noir, clous de laiton."""
    bag = L.Kitbag()
    fil_ = De.curve([(-0.955, -0.2080), (-0.930, -0.2700), (-0.870, -0.3200), (-0.790, -0.3480), (-0.700, -0.3480), (-0.620, -0.3200), (-0.560, -0.2700), (-0.535, -0.2080)], 46)
    haut = De.curve([(-0.790, -0.0240), (-0.794, -0.0800), (-0.822, -0.1360), (-0.884, -0.1700), (-0.955, -0.2080)], 24)
    bas = De.curve([(-0.535, -0.2080), (-0.606, -0.1700), (-0.668, -0.1360), (-0.696, -0.0800), (-0.700, -0.0240)], 24)
    corps = np.vstack([haut, fil_[1:], bas[1:], [(-0.700, 0.0240), (-0.790, 0.0240)]])
    dist_fil = lambda z, y: loin(np.stack([z, y], 1), fil_)
    trous = [De.foil(3, 0.0300, -90) + [-0.745, -0.2120], De.foil(3, 0.0205, -115) + [-0.836, -0.2160], De.foil(3, 0.0205, -65) + [-0.654, -0.2160]]
    trous += [De.arc(-0.745, -0.1360, 0.0100, 0, 360, 13)[:-1]]

    def half(z, y):
        d = dist_fil(z, y)
        k = np.clip((-y - 0.024) / 0.10, 0, 1)
        plein = 0.0230 - 0.0158 * k ** 0.7
        return np.where(d < 0.030, np.minimum(plein, 0.0072 * d / 0.030), plein)
    tole(bag, 'metal_tete', corps, half, (0, 0, 0), (Z, Y, X), trous, 0.0200, 0.0100, grads=lambda z, y: np.clip(1 - dist_fil(z, y) / 0.030, 0, 1), rails=[decale(fil_, 0.030, (-0.74, 0), 0.0130)])
    # le bec, au dos : une pointe à quatre pans qui plonge
    P_ = L.spline([(0, 0.020, -0.745), (0, 0.055, -0.748), (0, 0.092, -0.738), (0, 0.120, -0.712)], 9)
    J.section(bag, 'metal_tete', P_, [0.0230, 0.0215, 0.0195, 0.0170, 0.0145, 0.0115, 0.0085, 0.0050, 0.0006], [0.0220, 0.0190, 0.0165, 0.0140, 0.0118, 0.0092, 0.0066, 0.0038, 0.0005], X, 8, power=1.5)
    e.add('hache', bag, 'tete', 14)
    bag = L.Kitbag()
    for z0, w in ((-0.806, 0.012), (-0.684, 0.012)):                        # viroles moulurées de part et d'autre
        fuseau(bag, 'metal_laiton', z0 + w * np.array([-1.0, -0.95, -0.5, 0.0, 0.5, 0.95, 1.0]), [0.0200, 0.0262, 0.0240, 0.0285, 0.0240, 0.0262, 0.0200], [0.0210, 0.0272, 0.0250, 0.0295, 0.0250, 0.0272, 0.0210], 16)
    # un fleuron de laiton au sommet
    O.lathe(bag, 'metal_laiton', (0, 0, -0.816), -Z, [(0.0230, 0.0), (0.0250, 0.0040), (0.0180, 0.0100), (0.0110, 0.0160), (0.0150, 0.0240), (0.0185, 0.0340), (0.0150, 0.0460), (0.0070, 0.0580), (0.0006, 0.0660)], 16, X)
    for s in (-1, 1):                                                       # longues éclisses finies en lys
        J.section(bag, 'metal_eclisse', [(s * 0.0205, 0, -0.676), (s * 0.0208, 0, -0.560), (s * 0.0206, 0, -0.420), (s * 0.0204, 0, -0.392), (s * 0.0202, 0, -0.372), (s * 0.0200, 0, -0.345)], [0.0085, 0.0085, 0.0080, 0.0060, 0.0130, 0.0006], [0.0024, 0.0024, 0.0024, 0.0024, 0.0022, 0.0010], (s, 0, 0), 8, power=2.6)
        for z0 in (-0.650, -0.590, -0.530, -0.470, -0.415):
            rivet(bag, 'metal_laiton', (s * 0.0226, 0, z0), (s, 0, 0), 0.0044, 0.65, 8)
    bague(bag, 'metal_laiton', 0.186, [(0.0200, 0.0), (0.0270, 0.0010), (0.0285, 0.0060), (0.0250, 0.0100), (0.0285, 0.0150), (0.0270, 0.0240), (0.0180, 0.0330), (0.0006, 0.0370)], 16)
    for z0 in (-0.118, 0.140):
        bague(bag, 'metal_laiton', z0 - 0.006, [(0.0190, 0.0), (0.0252, 0.0008), (0.0262, 0.0060), (0.0252, 0.0112), (0.0190, 0.0120)], 16)
    e.add('hache', bag, 'laiton', 34)
    bag = L.Kitbag()
    z = np.array([-0.812, -0.60, -0.35, -0.115, -0.110, 0.0, 0.135, 0.140, 0.190])
    r = np.array([0.0200, 0.0200, 0.0205, 0.0205, 0.0205, 0.0215, 0.0210, 0.0210, 0.0215])
    fuseau(bag, 'bois_laque', z, r, r * 1.08, 8)
    z = np.linspace(-0.112, 0.134, 5)
    fuseau(bag, 'cuir_poignee', z, 0.0238 + 0 * z, 0.0252 + 0 * z, 8)
    e.add('hache', bag, 'hampe', 30)
    bag = L.Kitbag()
    for k in range(9):                                                      # clous en quinconce dans le cuir
        for j in range(8):
            if (k + j) % 2 == 0:
                a = math.tau * (j + 0.5) / 8
                n = np.array([math.cos(a), math.sin(a), 0])
                rivet(bag, 'metal_laiton', n * np.array([0.0221, 0.0234, 0]) + Z * (-0.098 + k * 0.0272), n, 0.0042, 0.6, 6)
    e.add('hache', bag, 'clous', 50)

    trace = De.Dessin(0.46, 0.36, -0.975, -0.36)                            # filets d'or autour des jours
    for f_, r_ in zip(trous[:3], (0.0300, 0.0205, 0.0205)):
        c0 = f_.mean(0)
        trace.stroke((f_ - c0) * 1.22 + c0, 0.0022, 1, True)
    trace.stroke(fil_[2:-2] + [0, 0.0430], 0.0022)
    trace.stroke(fil_[3:-3] + [0, 0.0500], 0.0010)
    for k in range(17):
        q = fil_[4 + int(k * (len(fil_) - 9) / 16)] + [0, 0.0605]
        trace.disk(q[0], q[1], 0.0026)
    trace.stroke([(-0.790, -0.0700), (-0.700, -0.0700)], 0.0020).stroke([(-0.792, -0.0760), (-0.698, -0.0760)], 0.0010)

    for s in (-1, 1):                                                       # des rinceaux dans le col bleui
        tige = De.curve([(-0.745 + s * 0.004, -0.0800), (-0.745 + s * 0.022, -0.0940), (-0.745 + s * 0.026, -0.1160), (-0.745 + s * 0.020, -0.1340)], 40)
        trace.stroke(tige, np.linspace(0.0026, 0.0014, 40))
        for q, r_ in ((14, 0.0070), (26, 0.0080), (38, 0.0060)):
            trace.stroke(De.spiral(tige[q][0] - s * r_ * 0.9, tige[q][1] + 0.001, r_, 1.3, 0.0 if s > 0 else math.pi, s), 0.0013)
        for p in De.petals(3, 0.0150, 0.0085, 0.10, 270 + 52 * s):
            trace.area(p + [-0.745 + s * 0.0480, -0.2400])
    for r_ in (0.0070, 0.0036):
        trace.stroke(np.array([(0, 1), (1, 0), (0, -1), (-1, 0)]) * r_ + [-0.745, -0.0500], 0.0014, 1, True)

    def tete(t):
        z, y = t.P[:, 2], t.P[:, 1]
        c, h = acier(t, (92, 97, 107), (194, 200, 210), 21, meule='z')
        c = c * (0.80 + 0.20 * L.step(0.02, 0.12, t.G))[:, None]
        haut_ = De.curve([(-0.935, -0.2010), (-0.862, -0.1720), (-0.800, -0.1480), (-0.745, -0.1620), (-0.690, -0.1480), (-0.628, -0.1720), (-0.555, -0.2010)], 60)
        col = L.step(-0.0012, 0.0012, y - np.interp(z, haut_[:, 0], haut_[:, 1])) * (y < 0.026)
        bleu = L.mix((24, 34, 66), (62, 84, 134), np.clip(0.5 + 0.45 * bruit(t, 20, 3, 27) + 0.15 * bruit(t, 70, 2, 28), 0, 1))
        c = L.mix(c, L.mix(bleu, (188, 196, 210), np.clip(t.E * 0.8, 0, 1)), col * 0.94)
        c = L.mix(c, (232, 192, 108), np.exp(-(((y - np.interp(z, haut_[:, 0], haut_[:, 1])) / 0.0011) ** 2)) * 0.9)
        plat = np.abs(t.N[:, 0]) > 0.6
        m, m3 = trace.read(z, y) * plat, trace.read(z, y, 5.0) * plat
        return incruster(t, c, h, m, OR, 22, m3, worn=0.10)

    def laque(t):
        c, h = cuir(t, (22, 20, 24), (52, 46, 50), 23)
        z = t.P[:, 2]
        spirale = np.abs(((np.arctan2(t.P[:, 1], t.P[:, 0]) / math.tau + z / 0.092) % 1) - 0.5) * 0.092
        bande = L.step(0.0110, 0.0090, spirale) * (z < -0.13) * (z > -0.34)
        c = L.mix(c, (112, 26, 30), bande * 0.88)
        return L.mix(c, (196, 152, 78), L.step(0.0016, 0.0008, np.abs(spirale - 0.0115)) * (z < -0.13) * (z > -0.34) * 0.8), h

    e.recipes = {'metal_tete': tete, 'metal_laiton': lambda t: poli(t, *LAITON, 24, amount=0.34), 'metal_eclisse': lambda t: acier(t, (84, 89, 99), (176, 183, 194), 25), 'bois_laque': laque,
                 'cuir_poignee': lambda t: cuir(t, (54, 14, 18), (110, 34, 34), 26)}
    e.fine = {'metal_tete': 1.1}


def machoire(e):
    """La hache des dépeceurs : une mâchoire de baleine ferrée de bronze, liée à un bois de dérive."""
    f = volume((-0.052, -0.330, -0.965), (0.052, 0.150, -0.500), 0.0034)
    # la lame d'os : une palme large, plus mince vers le fil, un crochet au dos
    contour = np.vstack([De.curve([(-0.800, 0.036), (-0.812, -0.060), (-0.850, -0.150), (-0.915, -0.220), (-0.945, -0.262)], 26),
                         De.curve([(-0.945, -0.262), (-0.880, -0.300), (-0.780, -0.314), (-0.680, -0.300), (-0.590, -0.258), (-0.535, -0.205)], 34)[1:],
                         De.curve([(-0.535, -0.205), (-0.610, -0.170), (-0.662, -0.110), (-0.680, -0.040), (-0.684, 0.036)], 26)[1:],
                         De.curve([(-0.684, 0.036), (-0.700, 0.084), (-0.735, 0.118), (-0.790, 0.134), (-0.770, 0.100), (-0.782, 0.064), (-0.800, 0.036)], 26)[1:-1]])

    def palme(Xg, Yg, Zg):
        """Distance approchée : le contour pour (z, y), l'épaisseur selon y."""
        shape = np.broadcast(Xg, Yg, Zg).shape
        x = np.broadcast_to(Xg, shape).ravel()
        y = np.broadcast_to(Yg, shape).ravel()
        z = np.broadcast_to(Zg, shape).ravel()
        q = np.stack([z, y], 1)
        d = np.empty(len(q))
        for i in range(0, len(q), 200000):
            part = q[i:i + 200000]
            d[i:i + 200000] = np.where(inside(part, contour), -1, 1) * bord(part, contour)
        k = np.clip((-y - 0.02) / 0.29, 0, 1)
        dos = np.clip((y - 0.03) / 0.10, 0, 1)
        half = 0.0290 - 0.0180 * k ** 0.7 - 0.0170 * dos
        half = np.where(d < 0, half * np.clip(-d / 0.020, 0, 1) ** 0.45, 0)
        plan = np.abs(x) - half
        return np.maximum(plan * 0.8, d).reshape(shape).astype(F)
    f.shape(palme, (-0.045, -0.325, -0.955), (0.045, 0.145, -0.525), 0.002)
    for s in (-1, 1):                                                       # le relief d'un os : une nervure, des sillons, un trou de nerf
        f.stroke([(s * 0.026, 0.020, -0.742), (s * 0.022, -0.090, -0.742), (s * 0.016, -0.190, -0.770), (s * 0.012, -0.250, -0.820)], 0.020, -0.0050)
        f.stroke([(s * 0.022, -0.080, -0.705), (s * 0.016, -0.170, -0.690), (s * 0.012, -0.230, -0.640)], 0.0070, 0.0036)
        f.stroke([(s * 0.022, -0.090, -0.780), (s * 0.016, -0.180, -0.826), (s * 0.012, -0.235, -0.880)], 0.0060, 0.0030)
        f.ell((s * 0.024, -0.060, -0.716), (0.012, 0.0080, 0.0060), 0.003, op='sub')
    ob = f.object('machoire', 'os_lame', 1500)
    e.put('hache', ob)
    bag = L.Kitbag()
    # le fil de bronze, coulé sur l'os et riveté
    ligne = De.curve([(-0.952, -0.2540), (-0.884, -0.3020), (-0.780, -0.3180), (-0.676, -0.3040), (-0.584, -0.2600), (-0.527, -0.2000)], 25)
    T_ = L.unit(np.gradient(ligne, axis=0))
    out = np.stack([-T_[:, 1], T_[:, 0]], 1)
    out = np.where((out[:, 1] > 0)[:, None], -out, out)
    ronge = 0.0022 * np.sin(np.arange(25) * 2.3) * np.sin(np.arange(25) * 0.7)
    fade = np.clip(np.minimum(np.arange(25), 24 - np.arange(25)) / 3, 0.12, 1)
    rows = []
    for (z, y), (a, b), g, k in zip(ligne, out, ronge, fade):
        prof = [(-0.026, 0.0105), (-0.022, 0.0125), (-0.004, 0.0100), (0.026 + g, 0.0002)]
        ring = [(k * h, y + b * d * k, z + a * d * k) for d, h in prof] + [(-k * h, y + b * d * k, z + a * d * k) for d, h in prof[::-1]]
        rows.append(ring)
    rows = np.array(rows)
    bag.grid('metal_fil', rows, L.arc_length(rows[:, 0]), np.array([0, 0.005, 0.024, 0.054, 0.0545, 0.084, 0.103, 0.108, 0.129]), closed=True, caps=True, grads=np.tile([0, 0, 0.35, 1, 1, 0.35, 0, 0], 25))
    e.add('hache', bag, 'fil', 24)
    bag = L.Kitbag()
    for k in (4, 8, 12, 16, 20):
        z, y = ligne[k] - out[k] * 0.0120
        for s in (-1, 1):
            rivet(bag, 'metal_bronze', (s * 0.0120, y, z), (s, 0, 0), 0.0062, 0.6, 8)
    e.add('hache', bag, 'rivets', 50)
    # le manche, un bois de dérive un peu tors
    bag = L.Kitbag()
    pts = L.spline([(0.000, 0.004, -0.835), (0.003, 0.002, -0.740), (-0.005, -0.004, -0.600), (0.005, 0.004, -0.440), (-0.002, 0.002, -0.280), (0, 0, -0.140), (0, 0, 0.0), (0, 0, 0.120), (0.002, -0.006, 0.190), (0.004, -0.012, 0.222)], 26)
    u = np.linspace(0, 1, 26)
    rr = np.interp(u, [0, 0.03, 0.10, 0.5, 0.80, 0.92, 0.98, 1.0], [0.0130, 0.0215, 0.0225, 0.0208, 0.0212, 0.0230, 0.0250, 0.0130])
    for c0, a in ((0.30, 0.20), (0.44, 0.14), (0.60, 0.18)):
        rr = rr + 0.0205 * a * np.exp(-(((u - c0) / 0.022) ** 2))
    L.tube(bag, 'bois_derive', pts, rr, 11)
    e.add('hache', bag, 'manche', 60)
    bag = L.Kitbag()
    for z0, n in ((-0.800, 4), (-0.690, 4)):                                # deux ligatures serrent l'os sur le bois
        for k in range(n):
            q = np.arange(16) / 16 * math.tau
            pw = lambda v: np.sign(v) * np.abs(v) ** 0.75
            K.closed_tube(bag, 'corde', np.stack([pw(np.cos(q)) * 0.0330, 0.004 + pw(np.sin(q)) * 0.0420, z0 + (k - (n - 1) / 2) * 0.0112 + 0.002 * np.sin(q + k)], 1), 0.0060, 5, Z, ref=K.CORD)
    for s in (-1, 1):                                                       # croisées sur les joues
        for w in (-1, 1):
            L.tube(bag, 'corde', L.spline([(s * 0.0320, 0.038, -0.745 + w * 0.050), (s * 0.0370, 0.010, -0.745 + w * 0.022), (s * 0.0370, -0.022, -0.745 - w * 0.022), (s * 0.0320, -0.046, -0.745 - w * 0.050)], 9), 0.0056, 5, ref=K.CORD)
    e.add('hache', bag, 'corde', 60)
    bag = L.Kitbag()
    ruban(bag, 'cuir_phoque', -0.104, 0.118, 0.0340, 0.0040, lambda q: 0.0242 + 0 * q, 14, 1.0)
    fil(bag, 'corde_noire', -0.128, -0.096, 0.0036, lambda q: 0.0240 + 0 * q, 13)
    fil(bag, 'corde_noire', 0.110, 0.142, 0.0036, lambda q: 0.0242 + 0 * q, 13)
    # trois dents enfilées sur la ligature du haut
    e.add('hache', bag, 'poignee', 42)
    bag = L.Kitbag()
    for k, (y, z, a) in enumerate(((0.036, -0.660, 0.5), (0.030, -0.650, 0.1), (0.022, -0.644, -0.3))):
        way = L.unit(np.array([0.55, -0.75, 0.30 + 0.2 * a]))
        foot = np.array([0.0250, y - 0.02, z])
        q = np.linspace(0, 1, 5)
        P_ = foot + way * (q * 0.046)[:, None] + Z * (0.010 * q ** 2)[:, None]
        J.section(bag, 'os_dent', P_, 0.0075 * np.array([0.7, 1.0, 0.85, 0.5, 0.05]), 0.0050 * np.array([0.7, 1.0, 0.85, 0.5, 0.05]), X, 6)
    e.add('hache', bag, 'dents', 50)

    marque = De.Dessin(0.46, 0.36, -0.975, -0.34)                           # gravé dans l'os : une baleine et son baleineau, une ligne de houle
    grande = De.curve([(0.0, 0.05), (0.18, 0.26), (0.50, 0.34), (0.95, 0.27), (1.30, 0.10), (1.52, 0.06), (1.70, 0.24), (1.80, 0.34), (1.78, 0.12), (1.88, -0.12), (1.66, -0.02), (1.48, -0.05), (1.20, -0.14), (0.80, -0.24), (0.40, -0.24), (0.10, -0.12)], 160, True)
    for sc, z0, y0 in ((0.082, -0.838, -0.232), (0.042, -0.752, -0.176)):
        marque.stroke(grande * [sc, sc] + [z0, y0], 0.0022 if sc > 0.05 else 0.0016, 1, True)
        marque.disk(z0 + 0.42 * sc, y0 + 0.07 * sc, 0.0024 if sc > 0.05 else 0.0014)
        for k in np.linspace(0.12, 0.95, 8):
            marque.stroke(np.array([(k, -0.10), (k + 0.12, -0.21)]) * sc + [z0, y0], 0.0012)
    for row in range(3):
        z = np.linspace(-0.700, -0.600 + 0.012 * row, 60)
        marque.stroke(np.stack([z, -0.196 - 0.0135 * row - (z + 0.700) * 0.25 + 0.0034 * np.sin(z * 260 + row)], 1), 0.0017)

    def lame_(t):
        c, h = os_(t, (142, 118, 84), (220, 206, 174), 31, axis=1, pores=0.9)
        m = marque.read(t.P[:, 2], t.P[:, 1], 0.6) * (np.abs(t.N[:, 0]) > 0.45)
        c, h = graver(t, c, h, m, (40, 32, 30), 0.0007, 0.90)
        lien = np.exp(-(((np.abs(t.P[:, 2] + 0.745) - 0.055) / 0.030) ** 2)) * L.step(-0.075, -0.040, t.P[:, 1])
        return L.mix(c, (84, 62, 44), lien * 0.55), h

    e.recipes = {'os_lame': lame_, 'metal_fil': lambda t: _fil_bronze(t), 'metal_bronze': lambda t: vert(t, seed=33, amount=0.40), 'bois_derive': lambda t: frene(t, (88, 80, 70), (168, 158, 140), 34, rings=74, crack=0.9),
                 'cuir_phoque': lambda t: cuir(t, (52, 50, 48), (118, 114, 106), 35, 0.0340), 'corde_noire': lambda t: torons(t, (38, 32, 28), (104, 88, 68), 0.0072, 0.0080, 36), 'os_dent': lambda t: os_(t, (160, 136, 98), (236, 224, 196), 37, axis=1, pores=0.3)}
    e.cord('corde', (84, 70, 48), (182, 160, 120))
    e.fine = {'os_lame': 1.05, 'bois_derive': 0.85}


def _fil_bronze(t):
    c, h = vert(t, (116, 82, 46), (222, 176, 104), 32, amount=0.42)
    return L.mix(c, (238, 204, 138), L.step(0.55, 0.95, t.G) * 0.75), h


CHOIX = {'numero': 54, 'element': 'La hache', 'choix': {
    1: {'titre': 'La barbue', 'texte': "Un long fer barbu où une bête d'argent se noue sur elle-même, un manche de frêne tressé au couteau.", 'fait': barbue},
    2: {'titre': 'La hache du guet', 'texte': 'Un croissant ajouré de trèfles et cerné d\'or, un bec au dos, une hampe noire et rouge cloutée de laiton.', 'fait': guet},
    3: {'titre': 'La mâchoire', 'texte': "L'outil des dépeceurs : un os de baleine au fil de bronze, lié de cordage à un bois de dérive.", 'fait': machoire}}}

VUES = {'pose': 'profil', 'jeu': 'axe', 'haut': 640, 'tour': [0, 16, 0], 'marge': 1.05,
        'pres': [((0, -0.15, -0.735), 0.225, [10, 26, -14]), ((0, -0.02, -0.03), 0.180, [14, -24, 38]), ((0, -0.13, -0.735), 0.235, [10, 158, 14])],
        'main': {'main': 'axe', 'armure': 1, 'qui': 1, 'cap': -42, 'look': [0.20, 1.06, -0.44], 'half': 0.70}}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
