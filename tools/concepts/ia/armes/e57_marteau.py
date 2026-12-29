"""57. Le marteau de guerre, à deux mains : le bélier, le bec-de-corbin du guet, l'ancre brisée.
python e57_marteau.py <dossier> [choix] [brouillon]   (la face qui frappe regarde vers -y)"""
from forge import *  # noqa: F401,F403


def belier(e):
    """Un bloc de fer tressé d'argent ; au dos, une tête de bélier aux cornes enroulées ; frêne ferré, cuir et corde."""
    zc = -1.030
    bag = L.Kitbag()
    y = np.array([-0.1700, -0.1660, -0.1440, -0.1320, -0.1180, -0.0400, -0.0280, 0.0300, 0.0420, 0.0560])
    w = np.array([0.0560, 0.0640, 0.0640, 0.0560, 0.0530, 0.0530, 0.0570, 0.0570, 0.0520, 0.0400])
    J.section(bag, 'metal_bloc', np.stack([0 * y, y, 0 * y + zc], 1), w, w * 1.06, Z, 16, power=5.0)
    e.add('marteau', bag, 'bloc', 26)
    # la tête de bélier, baissée pour charger : le front vers l'arrière du marteau, le museau vers la main
    c0 = np.array([0, 0.0980, zc - 0.004])
    av = L.unit(np.array([0, 0.62, 0.785]))                                 # vers le museau
    ht = np.array([0, av[2], -av[1]])                                       # vers le dessus de la tête
    at = lambda x, a_, h_: tuple(c0 + X * x + av * a_ + ht * h_)
    f = volume((-0.072, 0.010, -1.130), (0.072, 0.262, -0.880), 0.0030)
    f.ell(at(0, -0.006, 0.004), (0.0430, 0.0500, 0.0500), 0.014)
    f.path([at(0, 0.010, -0.002), at(0, 0.060, -0.006), at(0, 0.100, -0.014)], [0.0410, 0.0330, 0.0270], 0.012, 16, flat=((1.0, 0, 0), 0.92))
    f.ell(at(0, 0.112, -0.012), (0.0275, 0.0230, 0.0230), 0.010)                      # le bout du nez, large et coupé
    f.ell(at(0, 0.076, -0.0300), (0.0200, 0.0400, 0.0120), 0.010)                      # la mâchoire
    f.stroke([at(0, 0.000, 0.052), at(0, 0.045, 0.032), at(0, 0.095, 0.014)], 0.0150, 0.0050)      # le chanfrein
    f.stroke([at(0.014, 0.010, 0.048), at(0.034, 0.026, 0.030), at(0.040, 0.050, 0.012)], 0.0090, 0.0075, both=True)   # l'arcade
    f.ell(at(0.0385, 0.030, 0.0120), (0.0110, 0.0135, 0.0105), 0.003, op='sub', both=True)
    f.ell(at(0.0325, 0.030, 0.0120), (0.0095, 0.0105, 0.0090), 0.001, both=True)
    f.ell(at(0.0150, 0.1290, -0.0060), (0.0070, 0.0100, 0.0052), 0.002, op='sub', both=True)       # les naseaux
    f.stroke([at(0.0010, 0.1300, -0.0270), at(0.0180, 0.1150, -0.0290), at(0.0250, 0.0800, -0.0260), at(0.0290, 0.0560, -0.0200)], 0.0042, -0.0058, both=True)
    for k in range(3):                                                      # plis du museau, cisélés
        f.stroke([at(0.0050, 0.085 - 0.014 * k, 0.0200 + 0.004 * k), at(0.0230, 0.092 - 0.014 * k, 0.0050 + 0.003 * k)], 0.0034, -0.0032, both=True)
    f.path([at(0.034, 0.004, -0.004), at(0.056, 0.022, -0.026), at(0.064, 0.044, -0.044)], [0.0110, 0.0125, 0.0030], 0.006, 12, both=True, flat=(tuple(ht), 0.45))
    for row in range(4):                                                    # le toupet laineux, sur le front
        for j in range(3):
            x0 = (j - 1) * 0.0175 + (0.0085 if row % 2 else 0)
            f.ell(at(x0, -0.030 + row * 0.0150, 0.0500 - abs(x0) * 0.40 - row * 0.0010), (0.0100, 0.0100, 0.0085), 0.004)
    e.put('marteau', f.object('belier', 'metal_belier', 1700, weight=lambda p: np.where((p - c0) @ av > 0.015, 0.75, 1.0)))
    bag = L.Kitbag()
    n = 30
    u = np.linspace(0, 1, n)
    q = np.radians(62) + u * 1.40 * math.tau                                # la corne part du front, passe derrière, revient sous l'œil
    for s in (-1, 1):
        r = 0.0660 * (1 - 0.66 * u ** 0.9)
        x = s * (0.0240 + 0.0720 * u ** 0.80)
        P_ = c0 + x[:, None] * X + (-0.034 + r * np.cos(q) * 1.02)[:, None] * av + (-0.010 + r * np.sin(q))[:, None] * ht
        big = np.interp(u, [0, 0.10, 0.6, 0.92, 1.0], [0.0215, 0.0245, 0.0165, 0.0070, 0.0008])
        L.tube(bag, 'metal_corne', P_, big, 8, flat=0.80, up=X)
    e.add('marteau', bag, 'cornes', 60)
    bag = L.Kitbag()
    for s in (-1, 1):
        K.dome(bag, 'metal_argent', at(s * 0.0375, 0.030, 0.0120), X * s + ht * 0.25 + av * 0.2, 0.0070, 0.7, 8, 2)
    # les ferrures : deux longues éclisses, trois frettes
    for s in (-1, 1):
        J.section(bag, 'metal_eclisse', [(s * 0.0255, 0, -0.985), (s * 0.0262, 0, -0.850), (s * 0.0260, 0, -0.690), (s * 0.0255, 0, -0.655), (s * 0.0250, 0, -0.610)], [0.0130, 0.0125, 0.0110, 0.0145, 0.0008], [0.0030, 0.0030, 0.0028, 0.0026, 0.0010], (s, 0, 0), 8, power=2.6)
        for z0 in (-0.930, -0.840, -0.750, -0.662):
            rivet(bag, 'metal_argent', (s * 0.0282, 0, z0), (s, 0, 0), 0.0056, 0.6, 8)
    e.add('marteau', bag, 'ferrures', 40)
    bag = L.Kitbag()
    for z0 in (-0.966, -0.885, -0.795):
        fuseau(bag, 'metal_eclisse', z0 + 0.0090 * np.array([-1.0, -0.9, 0.0, 0.9, 1.0]), [0.0260, 0.0300, 0.0315, 0.0300, 0.0260], [0.0270, 0.0310, 0.0325, 0.0310, 0.0270], 14)
    fuseau(bag, 'metal_eclisse', [0.400, 0.405, 0.440, 0.455, 0.480, 0.488], [0.0225, 0.0280, 0.0285, 0.0330, 0.0310, 0.0150], [0.0225, 0.0280, 0.0285, 0.0330, 0.0310, 0.0150], 10)
    # un coin de fer ferme l'oeil, au-dessus de la tête
    fuseau(bag, 'metal_eclisse', [-1.112, -1.106, -1.090, -1.070], [0.0220, 0.0300, 0.0330, 0.0330], [0.0220, 0.0300, 0.0330, 0.0330], 4, 3.0)
    e.add('marteau', bag, 'frettes', 28)
    bag = L.Kitbag()
    fuseau(bag, 'bois_hampe', np.array([-0.990, -0.60, -0.30, 0.0, 0.30, 0.420]), 0.0230 + 0 * np.arange(6), 0.0240 + 0 * np.arange(6), 14)
    e.add('marteau', bag, 'hampe', 50)
    garnitures(e, 'marteau', ((-0.400, -0.140), (-0.110, 0.140)), 'cuir_ruban', 'corde_lien', 0.0238, 14, 0.0340, 0.022, 0.0028)

    face = De.Dessin(0.18, 0.12, -0.085, -0.06)                             # le motif des joues : un noeud dans un cadre
    face.knot([p + [-0.0790 + 0.0, 0] for p in De.plait(0.0660, 0.0800, 5, 6)], 0.0052, 0.0013)
    cadre = np.array([(-0.1150, -0.0440), (-0.0430, -0.0440), (-0.0430, 0.0440), (-0.1150, 0.0440)])
    face2 = De.Dessin(0.18, 0.12, -0.130, -0.06)
    face2.knot([p + [-0.0790, 0] for p in De.plait(0.0640, 0.0760, 5, 6)], 0.0052, 0.0013)
    face2.stroke(cadre, 0.0018, 1, True)
    for k in range(9):
        face2.stroke([(-0.0320 + 0.0, -0.040 + k * 0.0100), (-0.0220, -0.035 + k * 0.0100), (-0.0320, -0.030 + k * 0.0100)], 0.0018)

    def bloc(t):
        c, h = fer(t, (44, 47, 55), (98, 104, 116), 1, rust=0.05, hammer=0.6)
        y_, z_, x_ = t.P[:, 1], t.P[:, 2] - zc, t.P[:, 0]
        cote = np.abs(t.N[:, 0]) > 0.72
        dessus = np.abs(t.N[:, 2]) > 0.72
        m = face2.read(y_, z_) * cote + face2.read(y_, x_) * dessus
        m3 = face2.read(y_, z_, 4.0) * cote + face2.read(y_, x_, 4.0) * dessus
        c, h = incruster(t, c, h, np.clip(m, 0, 1), ARGENT, 2, np.clip(m3, 0, 1), worn=0.10)
        coup = L.step(-0.1600, -0.1650, y_)                                 # la face, matée par les coups
        d, _, k = L.pmap(lambda p: L.cells(p, 46, 3), t.P)
        c = L.mix(c, L.mix((92, 96, 104), (170, 176, 186), np.clip(0.4 + 0.6 * k + 0.4 * bruit(t, 60, 2, 4), 0, 1)), coup * 0.8)
        return c, h - 0.0010 * coup * L.step(0.7, 0.1, d)

    def bete(t):
        c, h = fer(t, (46, 49, 57), (108, 114, 126), 5, rust=0.04, hammer=0.25)
        q = t.P - c0.astype(F)
        laine = L.step(0.040, 0.048, q @ ht.astype(F)) * L.step(0.030, 0.018, q @ av.astype(F))
        bouche = De.even(L.spline([at(0.0010, 0.1300, -0.0270), at(0.0180, 0.1150, -0.0290), at(0.0250, 0.0800, -0.0260), at(0.0290, 0.0560, -0.0200)], 24), 0.0015, False)
        noir = np.vstack([bouche, bouche * [-1, 1, 1]])
        d = cKDTree(noir).query(t.P)[0]
        n = cKDTree(np.array([at(0.0150, 0.1300, -0.0060), at(-0.0150, 0.1300, -0.0060)])).query(t.P)[0]
        c = L.mix(c, (196, 202, 212), np.clip(L.step(60, 380, t.C1) * 0.35, 0, 1))
        c = L.mix(c, (24, 25, 31), np.clip(laine * 0.45 + L.step(-30, -220, t.C1) * 0.6 + L.step(0.0040, 0.0018, d) + L.step(0.0100, 0.0060, n), 0, 0.88))
        return c, h

    def corne_(t):
        c, h = fer(t, (58, 61, 69), (126, 132, 143), 6, rust=0.03, hammer=0.2)
        s = np.sin(t.S * math.tau / 0.0125)
        c = c * (0.76 + 0.30 * L.step(-0.6, 0.6, s))[:, None]
        return L.mix(c, (206, 210, 218), L.step(0.75, 1.0, s) * 0.30), h + 0.0009 * s

    def hampe(t):
        c, h = frene(t, (100, 76, 52), (184, 152, 108), 7, rings=100)
        on, tone = tresse_ronde(t, 0.0235, 0.056, 3, 0.0054)
        z_ = t.P[:, 2]
        zone = ((z_ > -0.590) & (z_ < -0.430)) | ((z_ > 0.180) & (z_ < 0.380))
        fond = zone * (1 - on)
        c = L.mix(c, (36, 28, 24), fond * 0.78)
        c = np.where((zone & (on > 0))[:, None], c * (0.55 + 0.55 * tone)[:, None], c)
        return c, h - 0.0010 * fond

    e.recipes = {'metal_bloc': bloc, 'metal_belier': bete, 'metal_corne': corne_, 'metal_argent': lambda t: poli(t, *ARGENT, 8, (44, 44, 50), 0.42), 'metal_eclisse': lambda t: fer(t, (48, 51, 59), (108, 114, 125), 9, rust=0.06, hammer=0.7),
                 'bois_hampe': hampe, 'cuir_ruban': lambda t: cuir(t, (40, 47, 60), (88, 102, 122), 10, 0.0340), 'corde_lien': lambda t: torons(t, (70, 74, 78), (166, 172, 172), 0.0056, 0.0064, 11)}
    e.fine = {'metal_bloc': 1.35, 'metal_belier': 1.3, 'metal_corne': 1.1, 'bois_hampe': 0.62, 'cuir_ruban': 0.8}


def corbin(e):
    """Marteau à quatre dents, bec courbe et longue pointe ; panneaux bleuis, roses de laiton, hampe à pans noire et rouge."""
    zc = -0.900
    bag = L.Kitbag()
    y = np.array([-0.1060, -0.1040, -0.0860, -0.0740, -0.0560, -0.0400, 0.0380, 0.0440])
    w = np.array([0.0480, 0.0530, 0.0530, 0.0410, 0.0360, 0.0390, 0.0390, 0.0330])
    J.section(bag, 'metal_tete', np.stack([0 * y, y, 0 * y + zc], 1), w, w * 1.05, Z, 16, power=6.0)
    for sx in (-1, 1):                                                      # les quatre dents
        for sz in (-1, 1):
            pique(bag, 'metal_tete', (sx * 0.0245, -0.1040, zc + sz * 0.0255), (sx * 0.10, -1.0, sz * 0.10), 0.0300, 0.066, 4, L.unit(np.array([1.0, 0, 1.0])), 0.62, 0.42)
    # le bec : une griffe à arêtes, qui plonge
    P_ = L.spline([(0, 0.036, zc), (0, 0.090, zc - 0.006), (0, 0.150, zc + 0.006), (0, 0.205, zc + 0.036), (0, 0.246, zc + 0.082)], 12)
    u = np.linspace(0, 1, 12)
    J.section(bag, 'metal_tete', P_, np.interp(u, [0, 0.12, 0.5, 0.9, 1], [0.0350, 0.0315, 0.0215, 0.0070, 0.0006]), np.interp(u, [0, 0.12, 0.5, 0.9, 1], [0.0300, 0.0260, 0.0165, 0.0055, 0.0005]), X, 8, power=1.45)
    # la pointe du haut, à quatre pans
    O.lathe(bag, 'metal_tete', (0, 0, zc - 0.040), -Z, [(0.0300, 0.0), (0.0330, 0.0120), (0.0215, 0.0260), (0.0255, 0.0520), (0.0165, 0.1400), (0.0004, 0.2400)], 4, X)
    e.add('marteau', bag, 'tete', 22)
    bag = L.Kitbag()
    for s in (-1, 1):                                                       # des roses sur les joues, un cabochon au coeur
        O.lathe(bag, 'metal_laiton', (s * 0.0370, -0.0010, zc), (s, 0, 0), [(0.0300, 0.0), (0.0300, 0.0045), (0.0240, 0.0070), (0.0205, 0.0060), (0.0130, 0.0060)], 24, Y, wobble=lambda t, k: 1 + 0.13 * np.cos(8 * t) * (np.asarray(k) < 0.75))
        rivet(bag, 'pierre', (s * 0.0425, -0.0010, zc), (s, 0, 0), 0.0130, 0.62, 10)
        J.section(bag, 'metal_eclisse', [(s * 0.0240, 0, zc + 0.040), (s * 0.0245, 0, -0.700), (s * 0.0242, 0, -0.520), (s * 0.0240, 0, -0.485), (s * 0.0240, 0, -0.460), (s * 0.0236, 0, -0.420)], [0.0105, 0.0105, 0.0095, 0.0075, 0.0155, 0.0008], [0.0028, 0.0028, 0.0026, 0.0026, 0.0024, 0.0010], (s, 0, 0), 8, power=2.6)
        for z0 in (-0.800, -0.730, -0.660, -0.590, -0.520):
            rivet(bag, 'metal_laiton', (s * 0.0266, 0, z0), (s, 0, 0), 0.0050, 0.65, 7)
    for z0 in (zc + 0.0430,):
        bague(bag, 'metal_laiton', z0, [(0.0230, 0.0), (0.0330, 0.0012), (0.0345, 0.0070), (0.0300, 0.0125), (0.0330, 0.0190), (0.0310, 0.0240), (0.0230, 0.0250)], 16)
    for z0 in (-0.412, 0.136, 0.360):
        bague(bag, 'metal_laiton', z0, [(0.0220, 0.0), (0.0280, 0.0010), (0.0292, 0.0060), (0.0280, 0.0110), (0.0220, 0.0120)], 14)
    O.lathe(bag, 'metal_laiton', (0, 0, 0.400), Z, [(0.0220, 0.0), (0.0290, 0.0015), (0.0300, 0.0080), (0.0250, 0.0130), (0.0360, 0.0270), (0.0390, 0.0400), (0.0350, 0.0530), (0.0200, 0.0650), (0.0110, 0.0700), (0.0140, 0.0780), (0.0004, 0.0900)], 16, X)
    e.add('marteau', bag, 'laiton', 32)
    bag = L.Kitbag()
    O.lathe(bag, 'metal_rondelle', (0, 0, -0.440), Z, [(0.0230, 0.0), (0.0360, 0.0010), (0.0600, 0.0085), (0.0645, 0.0120), (0.0600, 0.0150), (0.0360, 0.0125), (0.0240, 0.0125)], 32, X, wobble=lambda t, k: 1 + 0.045 * np.cos(16 * t) * (np.asarray(k) > 0.30) * (np.asarray(k) < 0.90))
    e.add('marteau', bag, 'rondelle', 30)
    bag = L.Kitbag()
    fuseau(bag, 'bois_laque', np.array([-0.880, -0.40, 0.14, 0.410]), 0.0228 + 0 * np.arange(4), 0.0228 + 0 * np.arange(4), 8)
    z = np.linspace(-0.402, 0.138, 7)
    fuseau(bag, 'cuir_poignee', z, 0.0252 + 0 * z, 0.0252 + 0 * z, 12)
    e.add('marteau', bag, 'hampe', 30)
    bag = L.Kitbag()
    for w_ in (-1, 1):
        helice(bag, 'metal_filet', -0.400, 0.136, 3.5, lambda q: 0.0256 + 0 * q, 0.0020, 4, way=w_, per=12)
    e.add('marteau', bag, 'filet', 50)

    orne = De.Dessin(0.12, 0.12)
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        for s in (-1, 1):
            tige = De.curve([(0.0290 * math.cos(a), 0.0290 * math.sin(a)), (0.0400 * math.cos(a + 0.16 * s), 0.0400 * math.sin(a + 0.16 * s)), (0.0440 * math.cos(a + 0.40 * s), 0.0440 * math.sin(a + 0.40 * s))], 20)
            orne.stroke(tige, 0.0016)
            orne.stroke(De.spiral(tige[-1][0], tige[-1][1], 0.0045, 1.2, a, s), 0.0011)
    orne.stroke(np.array([(-0.0350, -0.0350), (0.0330, -0.0350), (0.0330, 0.0350), (-0.0350, 0.0350)]), 0.0016, 1, True)

    def tete(t):
        c, h = acier(t, (72, 77, 88), (168, 175, 188), 21, rust=0.0)
        y_, z_ = t.P[:, 1], t.P[:, 2] - zc
        joue = (np.abs(t.N[:, 0]) > 0.75) * L.step(-0.0390, -0.0370, y_) * L.step(0.0385, 0.0365, y_) * (np.abs(z_) < 0.041)
        c = L.mix(c, bleui(t, 22), joue * 0.95)
        m = orne.read(y_ + 0.001, z_) * joue
        for y1 in (-0.0800, -0.0950):
            m = np.maximum(m, L.step(0.0012, 0.0006, np.abs(y_ - y1)))
        m = np.maximum(m, L.step(0.0016, 0.0008, np.abs(np.abs(z_ + 0.066) - 0.0040)) * (z_ < -0.05))
        return incruster(t, c, h, m, OR, 23, None, worn=0.08)

    def laque(t):
        c, h = cuir(t, (20, 19, 24), (50, 45, 50), 26)
        s = np.abs(((np.arctan2(t.P[:, 1], t.P[:, 0]) / math.tau + t.P[:, 2] / 0.150) % 1) - 0.5) * 0.150
        c = L.mix(c, (104, 24, 30), L.step(0.0215, 0.0200, s) * 0.88)
        return L.mix(c, (200, 156, 82), L.step(0.0020, 0.0010, np.abs(s - 0.0228)) * 0.85), h

    def rondelle(t):
        c, h = acier(t, (84, 89, 100), (186, 193, 204), 27, rust=0.0)
        r = np.hypot(t.P[:, 0], t.P[:, 1])
        a = np.arctan2(t.P[:, 1], t.P[:, 0])
        c = L.mix(c, bleui(t, 28), L.step(0.0545, 0.0530, r) * L.step(0.031, 0.033, r) * 0.95)
        rayon = L.step(0.0016, 0.0008, np.abs(((a / math.tau * 16) % 1) - 0.5) / 16 * math.tau * r) * (r > 0.036) * (r < 0.050)
        m = np.maximum(np.maximum(L.step(0.0011, 0.0006, np.abs(r - 0.0535)), L.step(0.0011, 0.0006, np.abs(r - 0.0325))), rayon)
        return incruster(t, c, h, m, OR, 29, None, worn=0.08)

    e.recipes = {'metal_tete': tete, 'metal_laiton': lambda t: poli(t, *LAITON, 24, amount=0.32), 'metal_eclisse': lambda t: acier(t, (76, 81, 92), (172, 179, 191), 25), 'metal_rondelle': rondelle, 'bois_laque': laque,
                 'pierre': lambda t: _cabochon(t, zc), 'cuir_poignee': lambda t: cuir(t, (54, 14, 18), (108, 32, 34), 30), 'metal_filet': lambda t: poli(t, *OR, 31, (66, 42, 22), 0.40)}
    e.fine = {'metal_tete': 1.35, 'metal_laiton': 1.0, 'bois_laque': 0.62, 'cuir_poignee': 0.72, 'metal_rondelle': 1.0}


def _cabochon(t, zc):
    s = np.where(t.P[:, 0] > 0, 1.0, -1.0)
    d = np.hypot(t.P[:, 1] + 0.001, t.P[:, 2] - zc) / 0.013
    c = L.mix((172, 24, 36), (58, 6, 16), np.clip(d * 1.05 + 0.25 * bruit(t, 60, 2, 32), 0, 1))
    spot = np.exp(-((((t.P[:, 1] + 0.001) / 0.013 + 0.30) ** 2 + ((t.P[:, 2] - zc) / 0.013 + 0.32) ** 2) / 0.035))
    return L.mix(c, (255, 224, 214), np.clip(spot, 0, 0.9)), 0 * s


def ancre(e):
    """L'ancre d'un navire perdu : une patte entière au dos, un moignon qui frappe ; rouille, balanes, chaîne et cordage."""
    f = volume((-0.060, -0.150, -1.140), (0.060, 0.330, -0.560), 0.0044)
    f.path([(0, 0, -0.545), (0, 0, -0.700), (0, 0, -0.880), (0, 0, -1.050)], [0.0245, 0.0260, 0.0290, 0.0350], 0.006, 24, flat=((1.0, 0, 0), 0.92))
    f.path([(0, 0.000, -1.066), (0, 0.075, -1.052), (0, 0.150, -1.008), (0, 0.215, -0.935), (0, 0.262, -0.838), (0, 0.284, -0.760)], [0.0400, 0.0350, 0.0295, 0.0240, 0.0165, 0.0030], 0.016, 40, flat=((1.0, 0, 0), 0.80))
    f.path([(0, 0.000, -1.066), (0, -0.060, -1.056), (0, -0.120, -1.032)], [0.0400, 0.0370, 0.0350], 0.014, 20, flat=((1.0, 0, 0), 0.90))
    f.path([(0, 0.0, -1.070), (0, 0.0, -1.118)], [0.0260, 0.0060], 0.018, 10)          # la croisée finit en pointe
    ob = f.object('ancre', 'metal_ancre', 1300)
    e.put('marteau', ob)
    bag = L.Kitbag()
    patte = np.vstack([De.curve([(-0.0120, -0.016), (-0.0600, 0.010), (-0.0820, 0.048), (-0.0560, 0.104), (0.0, 0.172)], 14), De.curve([(0.0, 0.172), (0.0560, 0.104), (0.0820, 0.048), (0.0600, 0.010), (0.0120, -0.016)], 14)[1:]])
    way = L.unit(np.array([0, 0.284 - 0.196, -0.760 + 0.958]))
    nor = np.array([0, -way[2], way[1]])                                               # la patte regarde la verge
    tole(bag, 'metal_patte', patte, lambda x, y: np.minimum(0.0090, 0.0012 + 0.42 * bord(np.stack([x, y], 1), patte)), np.array([0, 0.196, -0.958]) + nor * 0.0200, (X, way, nor), (), 0.0240, 0.0170)
    # le moignon qui frappe, cerclé de bronze
    way = L.unit(np.array([0, -0.120, 0.034]))
    O.lathe(bag, 'metal_bronze', np.array([0, -0.085, -1.046]), way, [(0.0360, 0.0), (0.0480, 0.0020), (0.0490, 0.0120), (0.0450, 0.0170), (0.0460, 0.0420), (0.0520, 0.0480), (0.0520, 0.0600), (0.0430, 0.0620)], 14, X)
    O.lathe(bag, 'metal_face', np.array([0, -0.085, -1.046]) + way * 0.050, way, [(0.0430, 0.0), (0.0500, 0.0160), (0.0530, 0.0280), (0.0490, 0.0400), (0.0300, 0.0450), (0.0004, 0.0440)], 14, X, wobble=lambda t, k: 1 + 0.05 * np.sin(3 * t + 1) + 0.03 * np.sin(7 * t))
    e.add('marteau', bag, 'patte', 34)
    bag = L.Kitbag()
    anneau(bag, 'metal_ancre', (0, 0, 0.462), X, 0.0400, 0.0082, 16, 6)                 # l'organeau, au talon
    fuseau(bag, 'metal_ancre', [0.380, 0.386, 0.420, 0.432, 0.440], [0.0210, 0.0265, 0.0265, 0.0220, 0.0120], [0.0210, 0.0265, 0.0265, 0.0220, 0.0120], 10)
    chaine(bag, 'metal_ancre', L.spline([(0.012, 0.165, -0.985), (0.034, 0.120, -0.965), (0.040, 0.066, -0.945), (0.034, 0.018, -0.925), (0.004, -0.036, -0.910), (-0.034, -0.012, -0.895), (-0.034, 0.024, -0.880)], 40), 0.0540, 0.0066, 4, 8)
    e.add('marteau', bag, 'chaine', 60)
    bag = L.Kitbag()
    pts = L.spline([(0, 0, -0.640), (0.002, 0.001, -0.520), (0, 0, -0.400), (0, 0, 0.0), (0, 0, 0.200), (0.002, -0.001, 0.300), (0, 0, 0.400)], 16)
    L.tube(bag, 'bois_derive', pts, 0.0225 + 0.0012 * np.sin(np.arange(16) * 1.9), 11)
    e.add('marteau', bag, 'hampe', 60)
    bag = L.Kitbag()
    for z0, k, r in ((-0.655, 6, 0.0290), (-0.150, 3, 0.0268), (0.330, 3, 0.0268)):     # ligatures : le bois tient sur la verge
        for j in range(k):
            b = np.arange(12) / 12 * math.tau
            K.closed_tube(bag, 'corde', np.stack([np.cos(b) * r, np.sin(b) * r, z0 + j * 0.0098 + 0.0016 * np.sin(b + j)], 1), 0.0054, 4, Z, ref=K.CORD)
    # trois tours en croix sur le collet de l'ancre
    for w_ in (-1, 1):
        for j in range(3):
            q = np.arange(14) / 14 * math.tau
            u_ = L.unit(np.array([0, w_ * 1.0, 1.0]))
            pw = lambda v: np.sign(v) * np.abs(v) ** 0.72
            K.closed_tube(bag, 'corde', np.array([0, 0, -1.040]) + np.cross(u_, X) * (j - 1) * 0.0112 + pw(np.cos(q))[:, None] * u_ * 0.0540 + pw(np.sin(q))[:, None] * X * 0.0410, 0.0058, 4, np.cross(u_, X), ref=K.CORD)
    e.add('marteau', bag, 'corde', 70)
    garnitures(e, 'marteau', ((-0.400, -0.160), (-0.108, 0.140)), 'cuir_phoque', 'corde_noire', 0.0236, 13, 0.0340, 0.022, 0.0032)
    rnd = np.random.default_rng(9)
    spots = []
    for k in range(9):
        z0 = rnd.uniform(-0.99, -0.70)
        a = rnd.uniform(0, math.tau)
        r = float(np.interp(z0, [-1.05, -0.88, -0.70], [0.0330, 0.0280, 0.0252]))
        spots.append((np.array([math.cos(a) * r, math.sin(a) * r, z0]), (math.cos(a), math.sin(a), 0), rnd.uniform(0.0065, 0.0135)))
    for k in range(7):                                                                 # une grappe au creux de la croisée
        spots.append((np.array([(-1) ** k * 0.0290, 0.050 + rnd.uniform(-0.022, 0.050), -1.052 + rnd.uniform(-0.012, 0.022)]), ((-1) ** k, 0, 0), rnd.uniform(0.0070, 0.0140)))
    balanes(e, 'marteau', spots)

    def face_(t):
        c, h = rouille(t, seed=41, amount=0.25)
        return L.mix(c, L.mix((92, 92, 96), (178, 180, 184), np.clip(0.5 + 0.6 * bruit(t, 50, 3, 42), 0, 1)), L.step(-0.158, -0.172, t.P[:, 1]) * 0.8), h

    e.recipes = {'metal_ancre': lambda t: rouille(t, seed=41), 'metal_patte': lambda t: rouille(t, seed=43), 'metal_face': face_, 'metal_bronze': lambda t: vert(t, seed=47, amount=0.42), 'bois_derive': lambda t: frene(t, (88, 80, 70), (168, 158, 140), 44, rings=74, crack=0.9),
                 'cuir_phoque': lambda t: cuir(t, (52, 50, 48), (118, 114, 106), 45, 0.0340), 'corde_noire': lambda t: torons(t, (38, 32, 28), (104, 88, 68), 0.0064, 0.0080, 46)}
    e.cord('corde', (86, 72, 50), (184, 162, 122))
    e.fine = {'metal_ancre': 1.0, 'metal_patte': 1.0, 'bois_derive': 0.62, 'cuir_phoque': 0.8}


CHOIX = {'numero': 57, 'element': 'Le marteau de guerre', 'choix': {
    1: {'titre': 'Le bélier', 'texte': "Un bloc de fer tressé d'argent ; au dos, une tête de bélier aux cornes enroulées.", 'fait': belier},
    2: {'titre': 'Le bec-de-corbin du guet', 'texte': 'Quatre dents devant, une griffe derrière, une longue pointe ; joues bleuies et roses de laiton.', 'fait': corbin, 'vues': {'marge': 1.16}},
    3: {'titre': "L'ancre brisée", 'texte': "L'ancre d'un navire perdu, montée en marteau : une patte entière, un moignon cerclé de bronze, chaîne et balanes.", 'fait': ancre}}}

VUES = {'pose': 'profil', 'jeu': 'warhammer', 'haut': 520, 'tour': [0, 22, 0], 'marge': 1.08,
        'pres': [((0, 0.02, -1.000), 0.270, [14, 34, -14]), ((0, 0.02, -1.000), 0.270, [16, 146, 14]), ((0, 0, -0.130), 0.330, [14, -20, 38])],
        'main': {'main': 'warhammer', 'armure': 1, 'qui': 1, 'cap': -42, 'look': [0.10, 1.12, -0.35], 'half': 1.15}}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
