"""56. La lance : la lance ailée, la pertuisane du guet, le harpon à la licorne de mer.
python e56_lance.py <dossier> [choix] [brouillon]"""
from forge import *  # noqa: F401,F403


def prises(e, piece, mat, cord, r, twist=1.0, sides=14):
    """Les deux garnitures de cuir où se posent les mains, et leurs ligatures."""
    bag = L.Kitbag()
    for a, b in ((-0.500, -0.235), (-0.115, 0.125)):
        ruban(bag, mat, a + 0.016, b - 0.016, 0.0320, 0.0032, lambda q: r + 0 * q, sides, 1.0)
        for z0 in (a, b - 0.020):
            fil(bag, cord, z0, z0 + 0.020, 0.0025, lambda q: r + 0.0006 + 0 * q, sides)
    e.add(piece, bag, 'prises', 42)


def ailee(e):
    """Fer en feuille d'acier corroyé, douille à deux ailes tressée d'argent, frêne, cuir gris-bleu, trois plumes."""
    long, z0 = 0.445, -1.555
    demi = lambda q: pchip([-0.012, 0.0, 0.045, 0.110, 0.200, 0.340, 0.415, long], [0.0130, 0.0140, 0.0320, 0.0520, 0.0480, 0.0270, 0.0125, 0.0006], q)
    d = np.concatenate([[-0.012, 0.0, 0.022, 0.045, 0.075], np.linspace(0.110, 0.380, 8), [0.412, 0.432, long]])
    bag = L.Kitbag()
    lame(bag, 'metal_lame', d, -demi(d), demi(d), pchip([0, 0.10, 0.35, long], [0.0250, 0.0200, 0.0140, 0.0016], d),
         [(0, 0, 0), (0.15, 0.34, 0), (0.30, 0.50, 0), (0.42, 0.62, 0), (0.5, 1.0, 0), (0.58, 0.62, 0), (0.70, 0.50, 0), (0.85, 0.34, 0), (1, 0, 0)], 0, z0)
    e.add('lance', bag, 'fer', 9)
    bag = L.Kitbag()
    z = np.array([-1.600, -1.585, -1.560, -1.535, -1.505, -1.400, -1.365, -1.360])
    r = np.array([0.0060, 0.0110, 0.0148, 0.0160, 0.0165, 0.0228, 0.0240, 0.0205])
    fuseau(bag, 'metal_douille', z, r, r, 14)
    aile = np.vstack([De.curve([(0.0120, -0.0300), (0.0360, -0.0240), (0.0620, -0.0020), (0.0800, 0.0340), (0.0830, 0.0560)], 14), De.curve([(0.0830, 0.0560), (0.0640, 0.0330), (0.0420, 0.0200), (0.0120, 0.0220)], 12)[1:]])
    for s in (-1, 1):
        tole(bag, 'metal_aile', aile, lambda x, y: np.minimum(0.0080, 0.0008 + 0.62 * bord(np.stack([x, y], 1), aile)), (0, 0, -1.4700), (s * X, -Z, Y), (), 0.0140, 0.0080)
    e.add('lance', bag, 'douille', 24)
    bag = L.Kitbag()
    for z1 in (-1.5400, -1.4080):
        rr = float(np.interp(z1, z, r))
        bague(bag, 'metal_argent', z1 - 0.0045, [(rr - 0.002, 0.0), (rr + 0.0030, 0.0008), (rr + 0.0038, 0.0045), (rr + 0.0030, 0.0082), (rr - 0.002, 0.0090)], 16)
    for z1 in (-1.330, -0.900, -0.545, 0.180, 0.560):
        bague(bag, 'metal_argent', z1 - 0.0060, [(0.0180, 0.0), (0.0225, 0.0008), (0.0212, 0.0040), (0.0236, 0.0060), (0.0212, 0.0080), (0.0225, 0.0112), (0.0180, 0.0120)], 14)
    for s in (-1, 1):
        rivet(bag, 'metal_argent', (0, s * 0.0228, -1.3860), (0, s, 0), 0.0058, 0.6, 8)
    e.add('lance', bag, 'argent', 36)
    bag = L.Kitbag()
    fuseau(bag, 'bois_hampe', np.array([-1.375, -0.90, -0.40, 0.0, 0.40, 0.690]), 0.0195 + 0 * np.arange(6), 0.0195 + 0 * np.arange(6), 12)
    e.add('lance', bag, 'hampe', 50)
    bag = L.Kitbag()
    fuseau(bag, 'metal_talon', [0.655, 0.660, 0.690, 0.700, 0.720, 0.800], [0.0200, 0.0230, 0.0235, 0.0205, 0.0190, 0.0008], [0.0200, 0.0230, 0.0235, 0.0205, 0.0190, 0.0008], 8)
    e.add('lance', bag, 'talon', 24)
    prises(e, 'lance', 'cuir_ruban', 'corde_lien', 0.0197)
    bag = L.Kitbag()
    fil(bag, 'corde_lien', -1.322, -1.270, 0.0027, lambda q: 0.0197 + 0 * q, 14)
    for k, (a, ln) in enumerate(((0.5, 0.150), (1.25, 0.175), (2.1, 0.140))):      # trois plumes prises dans la ligature
        w = np.array([math.cos(a), math.sin(a), 0])
        plume(bag, 'plume_grise', w * 0.0260 - Z * 1.290, w * 0.16 + Z, w, ln, 0.0290, 0.0030, bend=0.012 * (k - 1), rows=6)
    e.add('lance', bag, 'plumes', 40)

    noeuds = De.Dessin(0.150, 0.150, -0.075, -0.075)
    noeuds.knot(De.plait(0.1240, 0.0330, 12, 3), 0.0044, 0.0010)

    def lame_(t):
        q = z0 - t.P[:, 2]
        c, h = corroye(t, t.P[:, 0], q, demi(q), 0.60, 2, 0.030, (80, 86, 96), (170, 177, 188), seed=1, run=5.0)
        arete = L.step(0.10, 0.02, np.abs(t.P[:, 0]) / np.maximum(demi(q), 1e-4)) * L.step(0.0, 0.02, q)
        return L.mix(c, (206, 212, 222), arete * 0.55), h

    def douille(t):
        c, h = fer(t, (46, 49, 57), (100, 106, 118), 3, rust=0.03, hammer=0.4)
        a = np.arctan2(t.P[:, 1], t.P[:, 0])
        m = noeuds.read(((a / math.tau + 0.5) % 1 - 0.5) * 0.1240, (t.P[:, 2] + 1.4735)) * (np.abs(t.P[:, 2] + 1.4735) < 0.019)
        z_ = t.P[:, 2]
        for z1 in (-1.4960, -1.4510):
            m = np.maximum(m, L.step(0.0012, 0.0006, np.abs(z_ - z1)))
        dents = np.abs(((a / math.tau * 14) % 1) - 0.5) * 0.016
        m = np.maximum(m, L.step(0.0012, 0.0004, np.abs((z_ + 1.4300) - dents + 0.004)) * (np.abs(z_ + 1.4300) < 0.010))
        return incruster(t, c, h, m, ARGENT, 4, None, worn=0.10)

    def aile_(t):
        c, h = fer(t, (46, 49, 57), (104, 110, 122), 5, rust=0.03, hammer=0.4)
        q = np.stack([np.abs(t.P[:, 0]), -1.4700 - t.P[:, 2]], 1)
        d = bord(q, aile)
        return incruster(t, c, h, L.step(0.0013, 0.0007, np.abs(d - 0.0062)) * (q[:, 0] > 0.022), ARGENT, 6, None, worn=0.08)

    def hampe(t):
        c, h = frene(t, (100, 76, 52), (184, 152, 108), 7, rings=100)
        on, tone = tresse_ronde(t, 0.0195, 0.052, 3, 0.0050)
        z_ = t.P[:, 2]
        zone = ((z_ > -0.880) & (z_ < -0.660)) | ((z_ > 0.200) & (z_ < 0.400))
        fond = zone * (1 - on)
        c = L.mix(c, (36, 28, 24), fond * 0.78)
        c = np.where((zone & (on > 0))[:, None], c * (0.55 + 0.55 * tone)[:, None], c)
        for a_, b_ in ((-0.880, -0.660), (0.200, 0.400)):
            for q in (a_, b_):
                c = L.mix(c, (34, 27, 24), L.step(0.0026, 0.0016, np.abs(np.abs(z_ - q) - 0.0045)) * 0.85)
        return c, h - 0.0010 * fond

    e.recipes = {'metal_lame': lame_, 'metal_douille': douille, 'metal_aile': aile_, 'metal_argent': lambda t: poli(t, *ARGENT, 8, (44, 44, 50), 0.42), 'bois_hampe': hampe, 'metal_talon': lambda t: fer(t, seed=9, rust=0.10),
                 'cuir_ruban': lambda t: cuir(t, (40, 47, 60), (88, 102, 122), 10, 0.0320), 'corde_lien': lambda t: torons(t, (70, 74, 78), (166, 172, 172), 0.0052, 0.0062, 11), 'plume_grise': lambda t: plume_(t, (52, 56, 64), (168, 174, 180), 12)}
    e.fine = {'metal_lame': 1.7, 'metal_douille': 1.9, 'metal_aile': 1.6, 'metal_argent': 1.0, 'bois_hampe': 0.62, 'cuir_ruban': 0.85, 'corde_lien': 1.0, 'plume_grise': 1.0}


def plume_(t, low, high, seed):
    """Barbes et rachis d'une plume."""
    q = np.sin(t.S * 700 + np.abs(t.V * 200) * 2)
    b = bruit(t, 34, 3, seed)
    c = L.mix(low, high, np.clip(0.45 + 0.22 * q * t.fine(0.005) + 0.5 * b, 0, 1))
    bande = L.step(0.2, 0.6, np.sin(t.S * 150 + 2 * b))
    return L.mix(c, low, bande * 0.45), 0.0001 * q


def pertuisane(e):
    """Large fer de parade bleui et doré, oreilles relevées, gland rouge et or, hampe à pans cloutée de laiton."""
    long, z0 = 0.470, -1.530
    demi = lambda q: pchip([-0.014, 0.0, 0.030, 0.100, 0.300, 0.430, long], [0.0290, 0.0300, 0.0480, 0.0440, 0.0270, 0.0110, 0.0006], q)
    d = np.concatenate([[-0.014, 0.0, 0.014, 0.030, 0.060], np.linspace(0.100, 0.400, 7), [0.435, 0.455, long]])
    bag = L.Kitbag()
    lame(bag, 'metal_lame', d, -demi(d), demi(d), pchip([0, 0.10, 0.40, long], [0.0230, 0.0190, 0.0110, 0.0016], d), [(0, 0, 0), (0.14, 0.40, 0), (0.36, 0.58, 0), (0.5, 1.0, 0), (0.64, 0.58, 0), (0.86, 0.40, 0), (1, 0, 0)], 0, z0)
    e.add('lance', bag, 'fer', 9)
    bag = L.Kitbag()
    oreille = np.vstack([De.curve([(0.0200, -0.0240), (0.0420, -0.0260), (0.0700, -0.0080), (0.0900, 0.0260), (0.0930, 0.0620)], 15), De.curve([(0.0930, 0.0620), (0.0760, 0.0400), (0.0620, 0.0320), (0.0520, 0.0420), (0.0440, 0.0260), (0.0200, 0.0280)], 16)[1:]])
    for s in (-1, 1):
        tole(bag, 'metal_oreille', oreille, lambda x, y: np.minimum(0.0062, 0.0006 + 0.50 * bord(np.stack([x, y], 1), oreille)), (0, 0, z0 - 0.0060), (s * X, -Z, Y), (), 0.0130, 0.0080)
    e.add('lance', bag, 'oreilles', 24)
    bag = L.Kitbag()
    O.lathe(bag, 'metal_laiton', (0, 0, -1.350), -Z, [(0.0200, 0.0), (0.0262, 0.0010), (0.0275, 0.0070), (0.0238, 0.0120), (0.0225, 0.0300), (0.0205, 0.0900), (0.0230, 0.0980), (0.0330, 0.1080), (0.0345, 0.1180), (0.0260, 0.1300), (0.0205, 0.1420), (0.0160, 0.1800), (0.0060, 0.2000)], 16, X)
    bague(bag, 'metal_laiton', -1.3300, [(0.0190, 0.0), (0.0245, 0.0010), (0.0255, 0.0060), (0.0245, 0.0110), (0.0190, 0.0120)], 14)
    for z1 in (-0.523, -0.224, -0.127, 0.118):
        bague(bag, 'metal_laiton', z1, [(0.0200, 0.0), (0.0252, 0.0008), (0.0262, 0.0055), (0.0252, 0.0102), (0.0200, 0.0110)], 14)
    O.lathe(bag, 'metal_laiton', (0, 0, 0.650), Z, [(0.0200, 0.0), (0.0245, 0.0010), (0.0250, 0.0090), (0.0222, 0.0140), (0.0222, 0.0700), (0.0262, 0.0780), (0.0262, 0.0900), (0.0180, 0.1000), (0.0120, 0.1120), (0.0170, 0.1240), (0.0160, 0.1380), (0.0006, 0.1500)], 14, X)
    for z1 in np.concatenate([np.arange(-1.270, -0.560, 0.0880), np.arange(0.175, 0.640, 0.0880)]):      # deux files de clous
        for a in (0, math.pi / 2, math.pi, 3 * math.pi / 2):
            w = np.array([math.cos(a), math.sin(a), 0])
            rivet(bag, 'metal_laiton', w * 0.0198 + Z * z1, w, 0.0046, 0.6, 6)
    e.add('lance', bag, 'laiton', 32)
    bag = L.Kitbag()
    fuseau(bag, 'bois_laque', np.array([-1.345, -0.60, 0.10, 0.665]), 0.0205 + 0 * np.arange(4), 0.0205 + 0 * np.arange(4), 8)
    for a, b in ((-0.514, -0.222), (-0.118, 0.120)):
        z = np.linspace(a, b, 5)
        fuseau(bag, 'cuir_poignee', z, 0.0232 + 0 * z, 0.0232 + 0 * z, 12)
    e.add('lance', bag, 'hampe', 30)
    bag = L.Kitbag()
    houppe(bag, 'laine_frange', -1.322, 0.150, 0.0270, 0.0470, 24)
    e.add('lance', bag, 'frange', 60, sheets=('laine_frange',))
    bag = L.Kitbag()
    O.lathe(bag, 'metal_filet', (0, 0, -1.3340), Z, [(0.0230, 0.0), (0.0305, 0.0030), (0.0325, 0.0100), (0.0305, 0.0170), (0.0270, 0.0200)], 18, X)
    for a, b in ((-0.514, -0.222), (-0.118, 0.120)):
        helice(bag, 'metal_filet', a, b, 3.0 if a < -0.3 else 2.5, lambda q: 0.0236 + 0 * q, 0.0019, 4, per=12)
    e.add('lance', bag, 'filet', 50)

    or_ = De.Dessin(0.13, 0.36, -0.065, -0.03)
    q = np.linspace(0.075, 0.250, 160)
    for s in (0, math.pi):
        or_.stroke(np.stack([0.0125 * np.sin((q - 0.075) / 0.058 * math.pi + s) * np.interp(q, [0.075, 0.2, 0.25], [1, 0.8, 0.1]), q], 1), 0.0017)
    for k in range(3):
        for s in (-1, 1):
            for p in De.petals(3, 0.0095, 0.0055, 0.08, 90 - 46 * s):
                or_.area(p + [s * 0.0145, 0.0800 + k * 0.0580])
    or_.disk(0, 0.262, 0.0035)
    tour = np.array([(-0.0125, 0.0), (0.0125, 0.0), (0.0125, 0.0240), (0.0150, 0.0240), (0.0150, 0.0340), (0.0090, 0.0340), (0.0090, 0.0290), (0.0032, 0.0290), (0.0032, 0.0340), (-0.0032, 0.0340), (-0.0032, 0.0290), (-0.0090, 0.0290), (-0.0090, 0.0340), (-0.0150, 0.0340), (-0.0150, 0.0240), (-0.0125, 0.0240)])
    or_.area(tour + [0, 0.0220]).area(np.array([(-0.0032, 0.0), (0.0032, 0.0), (0.0032, 0.0090), (0, 0.0125), (-0.0032, 0.0090)]) + [0, 0.0220], 0.0)

    def lame_(t):
        q = z0 - t.P[:, 2]
        c, h = acier(t, (86, 91, 102), (188, 195, 206), 21, rust=0.0)
        bleu = L.mix((24, 34, 66), (62, 84, 134), np.clip(0.5 + 0.45 * bruit(t, 20, 3, 22), 0, 1))
        on = L.step(0.300, 0.255, q + 0.35 * np.abs(t.P[:, 0])) * L.step(0.80, 0.72, t.G)
        c = L.mix(c, bleu, on * 0.94)
        filet = L.step(0.035, 0.018, np.abs(t.G - 0.76)) * (q < 0.262) * (q > 0.0)
        m = np.maximum(or_.read(t.P[:, 0], q), filet)
        return incruster(t, c, h, m, OR, 23, None, worn=0.08)

    def oreille_(t):
        c, h = acier(t, (80, 85, 96), (182, 189, 200), 24, rust=0.0)
        q = np.stack([np.abs(t.P[:, 0]), z0 - 0.0060 - t.P[:, 2]], 1)
        d = bord(q, oreille)
        bleu = L.mix((24, 34, 66), (62, 84, 134), np.clip(0.5 + 0.45 * bruit(t, 20, 3, 22), 0, 1))
        c = L.mix(c, bleu, L.step(0.0072, 0.0086, d) * 0.94)
        return incruster(t, c, h, L.step(0.0012, 0.0006, np.abs(d - 0.0078)), OR, 25, None, worn=0.08)

    def laque(t):
        c, h = cuir(t, (20, 19, 24), (50, 45, 50), 26)
        s = np.abs(((np.arctan2(t.P[:, 1], t.P[:, 0]) / math.tau + t.P[:, 2] / 0.352) % 1) - 0.5) * 0.352
        c = L.mix(c, (108, 24, 30), L.step(0.052, 0.050, s) * 0.88)
        return L.mix(c, (206, 160, 82), L.step(0.0022, 0.0012, np.abs(s - 0.054)) * 0.85), h

    e.recipes = {'metal_lame': lame_, 'metal_oreille': oreille_, 'metal_laiton': lambda t: poli(t, *LAITON, 27, amount=0.32), 'bois_laque': laque, 'cuir_poignee': lambda t: cuir(t, (54, 14, 18), (112, 34, 34), 28),
                 'laine_frange': lambda t: frange(t, (62, 12, 18), (134, 32, 34), 29, (-1.235, -1.205, (196, 154, 84))), 'metal_filet': lambda t: poli(t, *OR, 30, (66, 42, 22), 0.40)}
    e.fine = {'metal_lame': 1.7, 'metal_oreille': 1.5, 'metal_laiton': 0.9, 'bois_laque': 0.60, 'cuir_poignee': 0.75}


def licorne(e):
    """Une défense de licorne de mer, une pointe de bronze à barbes, une ligne lovée le long d'un bois de dérive."""
    bag = L.Kitbag()
    turns, sides = 5.0, 10
    n = int(turns * sides) + 1
    z = np.linspace(-1.170, -1.905, n)
    u = np.linspace(0, 1, n)
    R = np.interp(u, [0, 0.06, 0.5, 1.0], [0.0285, 0.0290, 0.0225, 0.0110])
    a = np.arange(sides) / sides * math.tau
    tw = u * turns * math.tau                                                        # d'un rang à l'autre, la torsade avance d'un sommet
    prof = 1 + 0.105 * np.cos(2 * (a[None] - tw[:, None]))
    G = np.stack([R[:, None] * prof * np.cos(a)[None], R[:, None] * prof * np.sin(a)[None], np.broadcast_to(z[:, None], (n, sides))], 2)
    bag.grid('os_defense', G[:, ::-1], -z, np.linspace(0, 1, sides + 1) * math.tau * 0.022, closed=True, caps=True)
    e.add('lance', bag, 'defense', 70)
    bag = L.Kitbag()
    O.lathe(bag, 'metal_bronze', (0, 0, -1.830), -Z, [(0.0125, 0.0), (0.0195, 0.0010), (0.0205, 0.0080), (0.0170, 0.0140), (0.0150, 0.0500), (0.0135, 0.0800)], 12, X)
    pointe = np.array([-0.0, 0.02, 0.05, 0.08, 0.105, 0.120])
    lame(bag, 'metal_bronze', pointe, -np.array([0.0130, 0.0200, 0.0185, 0.0125, 0.0060, 0.0005]), np.array([0.0130, 0.0200, 0.0185, 0.0125, 0.0060, 0.0005]), np.array([0.0230, 0.0220, 0.0170, 0.0120, 0.0070, 0.0012]), LOSANGE, 0, -1.885)
    barbe = np.vstack([De.curve([(0.0100, 0.0520), (0.0220, 0.0300), (0.0420, 0.0020), (0.0660, -0.0240)], 12), De.curve([(0.0660, -0.0240), (0.0420, -0.0160), (0.0230, -0.0060), (0.0100, 0.0040)], 10)[1:]])
    for s in (-1, 1):
        tole(bag, 'metal_bronze', barbe, lambda x, y: np.minimum(0.0062, 0.0006 + 0.5 * bord(np.stack([x, y], 1), barbe)), (0, 0, -1.865), (s * X, -Z, Y), (), 0.0120, 0.0080)
    O.lathe(bag, 'metal_bronze', (0, 0, -1.100), -Z, [(0.0220, 0.0), (0.0290, 0.0010), (0.0305, 0.0080), (0.0275, 0.0130), (0.0290, 0.0600), (0.0310, 0.1000), (0.0335, 0.1060), (0.0335, 0.1180), (0.0290, 0.1230)], 14, X)
    anneau(bag, 'metal_bronze', (0, 0.0430, -1.128), X, 0.0150, 0.0040, 12, 6)
    e.add('lance', bag, 'bronze', 30)
    bag = L.Kitbag()                                                                # le bois de dérive, droit où l'on tient
    pts = L.spline([(0, 0, -1.150), (0.002, 0.003, -0.980), (-0.003, 0.002, -0.760), (0, 0, -0.560), (0, 0, -0.300), (0, 0, 0.0), (0, 0, 0.200), (0.003, 0.002, 0.420), (-0.002, -0.002, 0.620), (0, 0, 0.740)], 22)
    u = np.linspace(0, 1, 22)
    rr = 0.0205 + 0.0016 * np.sin(u * 23)
    for c0 in (0.13, 0.19, 0.86):
        rr = rr + 0.0040 * np.exp(-(((u - c0) / 0.016) ** 2))
    L.tube(bag, 'bois_derive', pts, rr, 11)
    e.add('lance', bag, 'hampe', 60)
    bag = L.Kitbag()
    O.lathe(bag, 'os_talon', (0, 0, 0.700), Z, [(0.0215, 0.0), (0.0270, 0.0040), (0.0275, 0.0160), (0.0240, 0.0260), (0.0200, 0.0560), (0.0120, 0.0840), (0.0010, 0.1000)], 12, X)
    e.add('lance', bag, 'talon', 40)
    # la ligne : nouée à l'anneau, elle suit la hampe puis se love devant la main arrière
    bag = L.Kitbag()
    ligne = [(0, 0.0560, -1.125), (0.004, 0.0420, -1.080), (0.010, 0.0300, -1.030)]
    t_ = np.linspace(0, 1, 34)
    aa = math.radians(70) + t_ * math.tau * 2.6
    ligne = np.vstack([L.spline(ligne, 6)[:-1], np.stack([np.cos(aa) * 0.0268, np.sin(aa) * 0.0268, -1.010 + t_ * 0.440], 1)])
    L.tube(bag, 'corde', ligne, 0.0046, 4, ref=K.CORD)
    for z0, k in ((-0.990, 3), (-0.575, 4), (0.180, 4), (0.690, 3)):
        for q in range(k):
            b = np.arange(12) / 12 * math.tau
            K.closed_tube(bag, 'corde', np.stack([np.cos(b) * 0.0250, np.sin(b) * 0.0250, z0 + q * 0.0090 + 0.0016 * np.sin(b + q)], 1), 0.0050, 4, Z, ref=K.CORD)
    for k in range(3):                                                              # trois boucles pendent, comme une ligne lovée
        a0 = -math.pi / 2 + 0.25 * (k - 1)
        w = np.array([math.cos(a0), math.sin(a0), 0])
        big = 0.115 + 0.018 * k
        b = np.linspace(0, 1, 13)
        boucle = w * (0.022 + 0.040 * np.sin(b * math.pi))[:, None] + Z * (0.215 + big * (1 - np.cos(b * math.tau)) / 2 * 1.25)[:, None] + np.cross(Z, w) * (0.022 * np.sin(b * math.tau))[:, None]
        L.tube(bag, 'corde', boucle, 0.0046, 4, ref=K.CORD)
    e.add('lance', bag, 'ligne', 70)
    bag = L.Kitbag()
    for a_, b_ in ((-0.500, -0.235), (-0.115, 0.125)):
        ruban(bag, 'cuir_phoque', a_ + 0.016, b_ - 0.016, 0.0340, 0.0036, lambda q: 0.0222 + 0 * q, 13)
        for z0 in (a_, b_ - 0.022):
            fil(bag, 'corde_noire', z0, z0 + 0.022, 0.0032, lambda q: 0.0226 + 0 * q, 13)
    e.add('lance', bag, 'prises', 42)

    def defense(t):
        c, h = os_(t, (150, 126, 92), (232, 220, 190), 41, pores=0.5)
        a = np.arctan2(t.P[:, 1], t.P[:, 0])
        s = np.cos(2 * (a + (t.P[:, 2] + 1.170) / 0.735 * turns * math.tau))
        creux = L.step(-0.45, -0.95, s)
        c = L.mix(c, (96, 72, 48), creux * 0.70)
        fil_ = np.sin(12 * (a + (t.P[:, 2] + 1.170) / 0.735 * turns * math.tau))
        return c * (1 + 0.05 * fil_)[:, None], h - 0.0009 * creux + 0.0001 * fil_

    e.recipes = {'os_defense': defense, 'metal_bronze': lambda t: vert(t, seed=42, amount=0.42), 'bois_derive': lambda t: frene(t, (88, 80, 70), (168, 158, 140), 43, rings=74, crack=0.9), 'os_talon': lambda t: os_(t, seed=44),
                 'cuir_phoque': lambda t: cuir(t, (52, 50, 48), (118, 114, 106), 45, 0.0340), 'corde_noire': lambda t: torons(t, (38, 32, 28), (104, 88, 68), 0.0064, 0.0080, 46)}
    e.cord('corde', (88, 72, 48), (186, 162, 120))
    e.fine = {'os_defense': 1.3, 'metal_bronze': 1.4, 'bois_derive': 0.62, 'cuir_phoque': 0.8}


CHOIX = {'numero': 56, 'element': 'La lance', 'choix': {
    1: {'titre': 'La lance ailée', 'texte': "Une feuille d'acier corroyé, deux ailes sur une douille tressée d'argent, trois plumes au vent.", 'fait': ailee},
    2: {'titre': 'La pertuisane du guet', 'texte': 'Un large fer bleu et or marqué de la tour, un gland rouge, une hampe rubanée et cloutée de laiton.', 'fait': pertuisane},
    3: {'titre': 'La licorne de mer', 'texte': 'Une défense torse ferrée de bronze à barbes, sa ligne enroulée sur un bois de dérive.', 'fait': licorne}}}

VUES = {'pose': 'plat', 'jeu': 'spear', 'haut': 250, 'tour': [18, 0, 0], 'marge': 1.03,
        'pres': [((0, 0, -1.750), 0.290, [20, -24, 40]), ((0, 0, -1.400), 0.210, [30, 18, 40]), ((0, 0, -0.200), 0.350, [20, -10, 40])],
        'main': {'main': 'spear', 'armure': 1, 'qui': 1, 'cap': -42, 'look': [0.06, 1.60, -0.35], 'half': 1.66}}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
