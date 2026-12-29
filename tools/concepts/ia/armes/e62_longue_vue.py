"""62. La longue-vue : le serpent guetteur, la lunette du guet, le poisson-lunette.
python e62_longue_vue.py <dossier> [choix] [brouillon]   (le grand verre devant, vers -z ; la main serre le tube à l'origine)"""
from forge import *  # noqa: F401,F403


def tube_(bag, mat, prof, sides=18):
    """Un tube tourné autour de z : prof = [(rayon, z)…], de l'avant (-z) vers l'œil."""
    O.lathe(bag, mat, (0, 0, 0), Z, prof, sides, X)


def verres(bag, z0, r0, z1, r1):
    """Les deux verres : le grand devant, le petit à l'œil, un peu enfoncés."""
    O.lathe(bag, 'metal_lentille', (0, 0, z0), -Z, [(r0, 0.0), (r0 * 0.72, 0.0032), (r0 * 0.36, 0.0050), (0.0003, 0.0056)], 18, X)
    O.lathe(bag, 'metal_lentille', (0, 0, z1), Z, [(r1, 0.0), (r1 * 0.6, 0.0014), (0.0003, 0.0020)], 12, X)


def lentille(z0, r0, z1, r1):
    def paint(t):
        devant = t.P[:, 2] < 0
        r = np.hypot(t.P[:, 0], t.P[:, 1]) / np.where(devant, r0, r1)
        a = np.arctan2(t.P[:, 1], t.P[:, 0])
        c = L.mix((16, 34, 52), (64, 116, 146), np.clip(r ** 2.2 + 0.10 * bruit(t, 60, 2, 3), 0, 1))
        c = L.mix(c, (150, 120, 170), np.exp(-(((r - 0.62) / 0.10) ** 2)) * 0.22)
        lune = np.exp(-(((r - 0.70) / 0.13) ** 2)) * L.step(0.75, 0.25, np.abs(np.angle(np.exp(1j * (a - 2.1)))))
        c = L.mix(c, (232, 246, 252), np.clip(lune, 0, 1) * 0.9)
        petit = np.exp(-(((t.P[:, 0] - 0.36 * r0) ** 2 + (t.P[:, 1] + 0.40 * r0) ** 2) / (0.10 * r0) ** 2)) * devant
        return L.mix(c, (232, 246, 252), petit * 0.8), 0 * r
    return paint


def serpent(e):
    """Un tube de chêne noir cerclé de fer ; un serpent d'argent s'y enroule et regarde par-dessus le verre."""
    bag = L.Kitbag()
    R = lambda z: pchip([-0.340, -0.20, -0.060], [0.0315, 0.0290, 0.0262], z)
    z = np.linspace(-0.338, -0.056, 9)
    tube_(bag, 'bois_noir', [(float(R(q)), q) for q in z], 18)
    e.add('longue_vue', bag, 'tube', 46)
    bag = L.Kitbag()
    tube_(bag, 'metal_fer', [(0.0270, -0.3400), (0.0268, -0.3520), (0.0340, -0.3540), (0.0366, -0.3480), (0.0366, -0.3360), (0.0335, -0.3300), (0.0325, -0.3180), (0.0316, -0.3176)], 20)
    tube_(bag, 'metal_fer', [(0.0262, -0.0740), (0.0290, -0.0730), (0.0298, -0.0660), (0.0290, -0.0560), (0.0262, -0.0520), (0.0205, -0.0515)], 18)
    tube_(bag, 'metal_fer', [(0.0205, 0.0600), (0.0236, 0.0610), (0.0242, 0.0660), (0.0232, 0.0710), (0.0186, 0.0720)], 16)
    for q in (-0.2320, -0.1500):
        tube_(bag, 'metal_fer', [(float(R(q)), q - 0.0042), (float(R(q)) + 0.0018, q - 0.0034), (float(R(q)) + 0.0018, q + 0.0034), (float(R(q)) - 0.0002, q + 0.0042)], 18)
    e.add('longue_vue', bag, 'fer', 34)
    bag = L.Kitbag()
    r = lambda q: 0.0212 + 0 * q
    tube_(bag, 'cuir_ruban', [(0.0212, -0.0530), (0.0212, 0.0620)], 14)
    ruban(bag, 'cuir_ruban', -0.0440, 0.0520, 0.0240, 0.0026, r, 14)
    for z0 in (-0.0520, 0.0500):
        fil(bag, 'metal_filet', z0, z0 + 0.0090, 0.0016, r, 14)
    e.add('longue_vue', bag, 'prise', 42)
    bag = L.Kitbag()
    tube_(bag, 'corne_oeil', [(0.0186, 0.0700), (0.0180, 0.1100), (0.0190, 0.1300), (0.0226, 0.1470), (0.0240, 0.1540), (0.0215, 0.1560), (0.0150, 0.1500), (0.0130, 0.1440)], 16)
    e.add('longue_vue', bag, 'oeilleton', 46)
    bag = L.Kitbag()
    verres(bag, -0.3440, 0.0268, 0.1450, 0.0130)
    e.add('longue_vue', bag, 'verres', 60)
    # le serpent : deux tours et demi, la tête dressée au-dessus du bord
    turns, a0 = 2.45, math.radians(90)
    q = np.linspace(0, 1, 60)
    zz = -0.0900 + (-0.3060 + 0.0900) * q
    aa = a0 - (1 - q) * turns * math.tau
    fat = np.interp(q, [0, 0.10, 0.35, 0.80, 1.0], [0.0012, 0.0036, 0.0066, 0.0078, 0.0072])
    rad = R(zz) + fat * 0.72
    P_ = np.stack([np.cos(aa) * rad, np.sin(aa) * rad, zz], 1)
    cou = L.spline([tuple(P_[-3]), tuple(P_[-1]), (-0.0030, 0.0450, -0.3230), (0.0, 0.0540, -0.3380), (0.0, 0.0555, -0.3500)], 12)[4:]
    P_ = np.vstack([P_, cou])
    fat = np.concatenate([fat, np.interp(np.linspace(0, 1, len(cou)), [0, 0.6, 1], [0.0070, 0.0064, 0.0072])])
    S = L.arc_length(P_)
    long = S[-1]
    s = np.linspace(0, long, 66)
    P_ = np.stack([np.interp(s, S, P_[:, k]) for k in range(3)], 1)
    fat = np.interp(s, S, fat)
    bag = L.Kitbag()
    for i, j in ((0, 23), (22, 45), (44, 66)):                              # trois morceaux : une longue bande gaspille l'image
        L.tube(bag, 'metal_serpent', P_[i:j], fat[i:j], 8, up=np.stack([P_[i:j, 0], P_[i:j, 1], 0 * P_[i:j, 0]], 1) + [0, 1e-3, 0], u0=float(s[i]), caps=True)
    e.add('longue_vue', bag, 'serpent', 60)
    c = P_[-1]
    g = volume((-0.018, c[1] - 0.018, c[2] - 0.040), (0.018, c[1] + 0.018, c[2] + 0.014), 0.0008)
    at = lambda f, x, h: (x, c[1] + h, c[2] - f)
    g.path([at(-0.010, 0, -0.001), at(0.000, 0, 0.0)], [0.0070, 0.0082], 0.003, 6)
    g.path([at(0.001, 0, 0.0012), at(0.012, 0, 0.0012), at(0.0260, 0, -0.0010)], [0.0096, 0.0094, 0.0050], 0.003, 16, flat=((0, 1.0, 0), 0.62))
    g.path([at(0.002, 0, -0.0052), at(0.014, 0, -0.0062), at(0.0225, 0, -0.0070)], [0.0074, 0.0066, 0.0034], 0.0014, 14, flat=((0, 1.0, 0), 0.42))
    for k in (-1, 1):
        g.path([at(0.004, k * 0.0060, 0.0052), at(0.010, k * 0.0072, 0.0060), at(0.016, k * 0.0052, 0.0040)], [0.0020, 0.0026, 0.0012], 0.0012, 12)
        g.ell(at(0.0110, k * 0.0092, 0.0026), (0.0022, 0.0026, 0.0024), 0.0006, op='sub')
        g.path([at(0.003, k * 0.0060, 0.0050), at(-0.007, k * 0.0092, 0.0095), at(-0.014, k * 0.0100, 0.0105)], [0.0022, 0.0015, 0.0003], 0.0010, 16)
    e.put('longue_vue', g.object('tete', 'metal_tete', 700))
    bag = L.Kitbag()
    for k in (-1, 1):
        K.dome(bag, 'lueur_oeil', at(0.0110, k * 0.0074, 0.0026), (k, 0, 0), 0.0019, 0.8, 7, 2)
        pique(bag, 'metal_argent', at(0.0215, k * 0.0030, -0.0024), (0, -1, 0), 0.0010, 0.0052, 4, Z)
    e.add('longue_vue', bag, 'yeux', 60)

    mot = De.Dessin(0.20, 0.03, 0, -0.015)
    for s_ in De.runes('je.vois', 0.0100, 0.10, 0, 0.62):
        mot.stroke(s_, 0.0015)

    def bois_(t):
        c, h = frene(t, (24, 21, 21), (74, 64, 58), 4, rings=90, crack=0.5)
        a = np.arctan2(t.P[:, 1], t.P[:, 0])
        joint = np.abs(((a / math.tau * 9) % 1) - 0.5) * math.tau / 9 * 0.029
        c = c * (1 - 0.55 * L.step(0.0010, 0.0003, joint))[:, None]
        return c, h - 0.0004 * L.step(0.0010, 0.0003, joint)

    def ecailles(t):
        u, v = t.S / 0.0066, t.V / 0.0052
        row = np.floor(u)
        x_ = ((v + 0.5 * (row % 2)) % 1) - 0.5
        y_ = u - row
        d = np.hypot(x_ * 1.15, y_ - 0.15)
        ec = L.step(0.62, 0.42, d)
        c, h = poli(t, *ARGENT, 5, (44, 46, 54), 0.45)
        c = L.mix(c * 0.42, c, np.clip(ec * (0.65 + 0.35 * y_), 0, 1))
        return c, h + 0.0004 * ec

    def tete(t):
        c, h = poli(t, (92, 96, 106), (184, 189, 198), 6, (38, 40, 48), 0.55)
        return L.mix(c, (30, 32, 40), np.clip(L.step(-80, -700, t.C1) * 0.7 + (1 - t.O) * 0.5, 0, 0.88)), h

    e.recipes = {'bois_noir': bois_, 'metal_fer': lambda t: fer(t, (50, 53, 61), (114, 120, 132), 7, rust=0.05, hammer=0.4), 'cuir_ruban': lambda t: cuir(t, (40, 47, 60), (88, 102, 122), 8, 0.0240), 'metal_filet': lambda t: torons(t, (112, 116, 126), (222, 226, 230), 0.0032, 0.0042, 9, True),
                 'corne_oeil': lambda t: corne(t, (28, 26, 28), (78, 62, 50), (150, 124, 90), 10), 'metal_lentille': lentille(-0.3440, 0.0268, 0.1450, 0.0130), 'metal_serpent': ecailles, 'metal_tete': tete, 'metal_argent': lambda t: poli(t, *ARGENT, 11, (44, 44, 50), 0.3),
                 'lueur_oeil': lambda t: (np.tile(np.array([(120, 214, 232)], F), (len(t.P), 1)), np.zeros(len(t.P), F))}
    e.fine = {'metal_tete': 1.4, 'metal_serpent': 1.1}


def tour(e):
    """Trois tirages de laiton, cuir rouge à rose des vents, un pavillon crénelé comme la tour des hauts bourgs."""
    bag = L.Kitbag()
    tube_(bag, 'cuir_rouge', [(0.0318, -0.3080), (0.0318, -0.2150), (0.0318, -0.1240)], 20)
    e.add('longue_vue', bag, 'cuir', 46)
    bag = L.Kitbag()
    # le pavillon : une tour, avec son encorbellement et ses créneaux
    tube_(bag, 'metal_laiton', [(0.0285, -0.3420), (0.0285, -0.3500), (0.0375, -0.3500), (0.0375, -0.3380), (0.0350, -0.3330), (0.0322, -0.3270), (0.0318, -0.3180), (0.0345, -0.3160), (0.0350, -0.3110), (0.0320, -0.3070)], 24)
    for k in range(10):
        a = math.tau * (k + 0.5) / 10
        w = np.array([math.cos(a), math.sin(a), 0])
        CP.box(bag, 'metal_laiton', w * 0.0332 - Z * 0.3530, (0.0043, 0.0066, 0.0050), (w, np.cross(-Z, w), -Z), 0.0008)
    tube_(bag, 'metal_laiton', [(0.0320, -0.1270), (0.0346, -0.1255), (0.0355, -0.1200), (0.0346, -0.1140), (0.0310, -0.1110), (0.0262, -0.1105)], 24)
    tube_(bag, 'metal_tirage', [(0.0258, -0.1110), (0.0258, -0.0560), (0.0258, 0.0000)], 20)
    tube_(bag, 'metal_laiton', [(0.0258, -0.0030), (0.0284, -0.0020), (0.0290, 0.0030), (0.0284, 0.0080), (0.0256, 0.0100), (0.0214, 0.0104)], 20)
    tube_(bag, 'metal_tirage', [(0.0212, 0.0100), (0.0212, 0.0550), (0.0212, 0.0980)], 18)
    tube_(bag, 'metal_laiton', [(0.0212, 0.0960), (0.0236, 0.0970), (0.0240, 0.1010), (0.0222, 0.1060), (0.0212, 0.1200), (0.0236, 0.1400), (0.0262, 0.1500), (0.0262, 0.1530), (0.0236, 0.1540), (0.0150, 0.1500), (0.0135, 0.1430)], 20)
    e.add('longue_vue', bag, 'laiton', 34)
    bag = L.Kitbag()
    verres(bag, -0.3400, 0.0284, 0.1440, 0.0135)
    e.add('longue_vue', bag, 'verres', 60)

    # une rose des vents dessus et dessous, une torsade aux deux bouts, la tour entre les deux
    ro = De.Dessin(0.24, 0.24, -0.12, -0.12)                                  # u : le long, depuis le milieu du cuir ; v : autour (m)
    TOUR = math.tau * 0.0318
    tour_ = np.array([(-0.0100, 0.0), (0.0100, 0.0), (0.0100, 0.0190), (0.0122, 0.0190), (0.0122, 0.0275), (0.0072, 0.0275), (0.0072, 0.0235), (0.0026, 0.0235), (0.0026, 0.0275), (-0.0026, 0.0275), (-0.0026, 0.0235), (-0.0072, 0.0235), (-0.0072, 0.0275), (-0.0122, 0.0275), (-0.0122, 0.0190), (-0.0100, 0.0190)])
    for c0 in (0.0, -TOUR / 2, TOUR / 2):
        for k in range(8):
            a, r1 = math.tau * k / 8, 0.0290 if k % 2 == 0 else 0.0180
            w, n = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
            o = np.array([0.0, c0])
            ro.area(np.array([o, o + w * 0.0075 + n * 0.0050, o + w * r1]))
            ro.stroke(np.array([o + w * r1, o + w * 0.0075 - n * 0.0050, o]), 0.0008)
        ro.stroke(De.arc(0.0, c0, 0.0215, 0, 360, 60), 0.0010, 1, True).stroke(De.arc(0.0, c0, 0.0238, 0, 360, 60), 0.0007, 1, True)
    for c0 in (-TOUR / 4, TOUR / 4):
        ro.area(np.stack([-(tour_[:, 1] - 0.0137), tour_[:, 0] + c0], 1) * [1.15, 1.0] + [0, 0])
        ro.area(np.array([(0.0157, c0 - 0.003), (0.0157, c0 + 0.003), (0.0070, c0 + 0.003), (0.0040, c0), (0.0070, c0 - 0.003)]), 0.0)
        for s_ in (-1, 1):
            for b in De.petals(4, 0.0070, 0.0044, 0.10, 45):
                ro.area(b + [s_ * 0.0430, c0])
    q = np.linspace(-TOUR * 0.6, TOUR * 0.6, 700)
    for c0 in (-0.0760, 0.0760):
        for ph in (0, math.pi):
            ro.stroke(np.stack([c0 + 0.0042 * np.sin(q / TOUR * math.tau * 9 + ph), q], 1), 0.0014)
        for d in (-0.0072, 0.0072):
            ro.stroke(np.stack([c0 + d + 0 * q, q], 1), 0.0010)

    def rouge(t):
        c, h = cuir(t, (62, 14, 20), (122, 34, 38), 21)
        a = np.arctan2(-t.P[:, 0], t.P[:, 1])
        return incruster(t, c, h, ro.read(t.P[:, 2] + 0.2160, a * 0.0318), OR, 22, None, worn=0.16)

    def tirage(t):
        c, h = poli(t, (122, 86, 40), (232, 190, 108), 23, amount=0.22)
        z = t.P[:, 2]
        for q0 in (-0.0960, -0.0920, 0.0200, 0.0240, 0.0880):
            c = L.mix(c, (74, 48, 24), L.step(0.0008, 0.0004, np.abs(z - q0)) * 0.75)
        return c, h

    e.recipes = {'cuir_rouge': rouge, 'metal_laiton': lambda t: poli(t, *LAITON, 24, amount=0.30), 'metal_tirage': tirage, 'metal_lentille': lentille(-0.3400, 0.0284, 0.1440, 0.0135)}


def poisson(e):
    """Un poisson d'os gravé d'écailles : sa gueule tient le grand verre, sa queue l'œilleton ; nageoires de bronze."""
    zz = np.array([-0.350, -0.344, -0.325, -0.290, -0.240, -0.180, -0.120, -0.070, -0.050])
    rr = np.array([0.0300, 0.0318, 0.0345, 0.0375, 0.0385, 0.0350, 0.0295, 0.0245, 0.0232])
    R = lambda z: pchip(zz, rr, z)
    haut = lambda z: pchip([-0.35, -0.32, -0.24, -0.12, -0.05], [1.0, 1.05, 1.13, 1.08, 1.0], z)     # plus haut que large
    bag = L.Kitbag()
    st = np.concatenate([[-0.350, -0.345], np.linspace(-0.330, -0.050, 13)])
    q = np.arange(20) / 20 * math.tau
    G = np.stack([np.stack([np.cos(q) * R(z), np.sin(q) * R(z) * haut(z), 0 * q + z], 1) for z in st])
    bag.grid('os_poisson', G, st - st[0], np.linspace(0, 1, 21) * math.tau * 0.034, closed=True, caps=True)
    e.add('longue_vue', bag, 'corps', 60)
    bag = L.Kitbag()
    tube_(bag, 'metal_bronze', [(0.0262, -0.3500), (0.0262, -0.3580), (0.0320, -0.3590), (0.0345, -0.3540), (0.0345, -0.3480), (0.0316, -0.3440)], 20)
    tube_(bag, 'metal_bronze', [(0.0228, -0.0560), (0.0262, -0.0550), (0.0268, -0.0500), (0.0258, -0.0450), (0.0215, -0.0445)], 18)
    tube_(bag, 'metal_bronze', [(0.0205, 0.0480), (0.0244, 0.0490), (0.0250, 0.0540), (0.0240, 0.0590), (0.0190, 0.0600)], 16)
    # l'œilleton, dans la fourche de la queue
    tube_(bag, 'metal_bronze', [(0.0186, 0.0980), (0.0200, 0.1200), (0.0238, 0.1430), (0.0248, 0.1510), (0.0222, 0.1540), (0.0150, 0.1490), (0.0130, 0.1430)], 16)
    dorsale = np.vstack([De.curve([(-0.2780, 0.0360), (-0.2600, 0.0560), (-0.2360, 0.0680), (-0.2000, 0.0660), (-0.1560, 0.0520), (-0.1180, 0.0300)], 22), De.curve([(-0.1180, 0.0300), (-0.2000, 0.0300), (-0.2780, 0.0360)], 6)[1:-1]])
    tole(bag, 'metal_nageoire', dorsale, lambda z, y: np.minimum(0.0042 - 0.030 * np.clip(y - 0.034, 0, 0.1), 0.0006 + 0.4 * bord(np.stack([z, y], 1), dorsale)), (0, 0, 0), (Z, Y, X), (), 0.0130, 0.0075)
    for s in (-1, 1):
        pect = np.vstack([De.curve([(-0.2720, 0.0), (-0.2560, 0.0240), (-0.2220, 0.0430), (-0.1880, 0.0440)], 14), De.curve([(-0.1880, 0.0440), (-0.2020, 0.0260), (-0.2180, 0.0100), (-0.2400, 0.0)], 12)[1:]])
        n = L.unit(np.array([s * 0.62, 0.78, 0]))
        w = np.cross(Z, n) * -s
        w = w if w[0] * s > 0 else -w
        tole(bag, 'metal_nageoire', pect, lambda z, y: np.minimum(0.0036, 0.0006 + 0.4 * bord(np.stack([z, y], 1), pect)), (s * 0.0330, -0.0140, 0), (Z, w, n), (), 0.0120, 0.0075)
    for s in (-1, 1):                                                       # la queue : deux lobes, au-dessus et au-dessous du tube
        lobe = np.vstack([De.curve([(0.0600, 0.0170), (0.0800, 0.0250), (0.1080, 0.0480), (0.1330, 0.0640)], 14), De.curve([(0.1330, 0.0640), (0.1270, 0.0440), (0.1180, 0.0300), (0.1080, 0.0180)], 12)[1:]])
        tole(bag, 'metal_nageoire', lobe, lambda z, y: np.minimum(0.0050 - 0.040 * np.clip(y - 0.02, 0, 0.1), 0.0006 + 0.4 * bord(np.stack([z, y], 1), lobe)), (0, 0, 0), (Z, s * Y, X), (), 0.0120, 0.0075)
    e.add('longue_vue', bag, 'bronze', 34)
    bag = L.Kitbag()
    tube_(bag, 'os_poisson', [(0.0190, 0.0580), (0.0184, 0.0800), (0.0186, 0.1000)], 14)
    e.add('longue_vue', bag, 'col', 60)
    bag = L.Kitbag()
    tube_(bag, 'cuir_requin', [(0.0216, -0.0470), (0.0226, 0.0000), (0.0212, 0.0500)], 16)
    e.add('longue_vue', bag, 'prise', 60)
    bag = L.Kitbag()
    for z0 in (-0.0430, 0.0330):
        fil(bag, 'corde_noire', z0, z0 + 0.0140, 0.0024, lambda q: 0.0222 + 0 * q, 14)
    e.add('longue_vue', bag, 'fils', 42)
    bag = L.Kitbag()
    for s in (-1, 1):
        n = L.unit(np.array([s, 0.36, -0.20]))
        c = np.array([s * 0.0318, 0.0128, -0.3130])
        O.lathe(bag, 'metal_bronze', c - n * 0.0030, n, [(0.0105, 0.0), (0.0112, 0.0030), (0.0098, 0.0052), (0.0078, 0.0050)], 14, Y)
        K.dome(bag, 'metal_oeil', c + n * 0.0002, n, 0.0082, 0.72, 12, 3)
    verres(bag, -0.3500, 0.0262, 0.1440, 0.0130)
    e.add('longue_vue', bag, 'yeux', 50)

    def corps(t):
        z, a = t.P[:, 2], np.arctan2(t.P[:, 1], t.P[:, 0])
        c, h = os_(t, (148, 122, 86), (230, 216, 186), 31, pores=0.4)
        tour_ = np.where(z < 0, R(np.clip(z, -0.35, -0.05)), 0.0188)
        u = (z + 0.2700) / 0.0135
        row = np.floor(u)
        v = a * 0.034 / 0.0152 * 1.0
        nb = 14
        x_ = ((a / math.tau * nb + 0.5 * (row % 2)) % 1) - 0.5
        y_ = u - row
        d = np.hypot(x_ * 1.05, (1 - y_) * 0.9 - 0.02)
        ligne = L.step(0.10, 0.045, np.abs(d - 0.62)) * L.step(-0.262, -0.255, z) * (z < -0.05)
        c = L.mix(c, (46, 38, 36), ligne * 0.80)
        c = c * (1 - 0.16 * L.step(0.5, 0.0, y_) * L.step(-0.262, -0.255, z) * (z < -0.05))[:, None]
        ouie = np.abs(z + 0.2720 - 0.0170 * np.cos(np.clip(np.abs(np.abs(a) - math.pi / 2) - 0.0, 0, 2) * 1.0 + math.pi / 2 * 0) + 0.010)
        g = L.step(0.0016, 0.0008, ouie)
        c = L.mix(c, (40, 32, 32), g * 0.85)
        for k in range(3):                                                  # trois plis derrière la bouche
            c = L.mix(c, (70, 56, 46), L.step(0.0012, 0.0005, np.abs(z + 0.3390 - 0.0052 * k)) * 0.5)
        return c, h - 0.0005 * ligne - 0.0006 * g

    def nageoire(t):
        c, h = vert(t, seed=33, amount=0.46)
        ray = np.sin((t.P[:, 2] * 0.55 + np.abs(t.P[:, 1]) * 0.55 + np.abs(t.P[:, 0]) * 0.3) * 1150)
        c = c * (1 - 0.26 * L.step(0.2, 1.0, ray))[:, None]
        return L.mix(c, (232, 196, 128), t.E * 0.55), h - 0.0004 * L.step(0.2, 1.0, ray)

    def oeil(t):
        r = np.minimum(np.hypot(t.P[:, 1] - 0.0128, t.P[:, 2] + 0.3135), 0.02) / 0.0082
        c = L.mix((226, 178, 84), (112, 66, 22), np.clip(r + 0.2 * bruit(t, 300, 2, 34), 0, 1))
        c = L.mix(c, (12, 12, 16), L.step(0.50, 0.42, r))
        return L.mix(c, (250, 250, 246), L.step(0.20, 0.12, np.hypot(t.P[:, 1] - 0.0158, t.P[:, 2] + 0.3160) / 0.0082)), 0 * r

    e.recipes = {'os_poisson': corps, 'metal_bronze': lambda t: vert(t, seed=32, amount=0.36), 'metal_nageoire': nageoire, 'cuir_requin': lambda t: galuchat(t, (40, 66, 74), (120, 150, 152), 0.0028, 35),
                 'corde_noire': lambda t: torons(t, (38, 32, 28), (104, 88, 68), 0.0048, 0.0062, 36), 'metal_oeil': oeil, 'metal_lentille': lentille(-0.3500, 0.0262, 0.1440, 0.0130)}


CHOIX = {'numero': 62, 'element': 'La longue-vue', 'choix': {
    1: {'titre': 'Le serpent guetteur', 'texte': "Du chêne noir cerclé de fer ; un serpent d'argent s'y enroule et regarde par-dessus le verre.", 'fait': serpent},
    2: {'titre': 'La lunette du guet', 'texte': 'Trois tirages de laiton, du cuir rouge à rose des vents, un pavillon crénelé comme une tour.', 'fait': tour},
    3: {'titre': 'Le poisson-lunette', 'texte': "Un poisson d'os gravé : sa gueule tient le grand verre, sa queue l'œilleton ; nageoires de bronze.", 'fait': poisson}}}

VUES = {'pose': 'plat', 'jeu': 'spyglass', 'haut': 520, 'tour': [24, 0, 0], 'marge': 1.10,
        'pres': [((0, 0.012, -0.290), 0.085, [18, -52, 0]), ((0, 0.0, -0.215), 0.095, [-34, 14, 24]), ((0, 0.0, 0.080), 0.100, [22, 40, 0])],
        'main': {'main': 'spyglass', 'armure': 1, 'qui': 1, 'cap': -42, 'look': [0.30, 0.98, -0.32], 'half': 0.42}}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
