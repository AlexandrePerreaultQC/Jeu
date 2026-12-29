"""60. L'arc : l'if aux corbeaux, l'arc laqué du guet, l'arc de baleine.
python e60_arc.py <dossier> [choix] [brouillon]   (les branches le long de z ; la corde, vers +y, est tendue par le jeu
entre (0, 0.30, -0.75) et (0, 0.30, 0.75) : les encoches doivent tomber là)"""
from forge import *  # noqa: F401,F403


def bois(pts, wide, thick, sides=12, power=2.2):
    """Les deux branches d'un seul tenant : pts = [(y, z)…] de la poignée au bout ; wide, thick : selon la distance
    au milieu. Rend la branche, et sa demi-longueur."""
    P_ = [(0, y, -z) for y, z in pts[::-1]] + [(0, y, z) for y, z in pts[1:]]
    half = [0.0]
    b = Branche(P_, lambda s: wide(np.abs(np.asarray(s) - half[0])), lambda s: thick(np.abs(np.asarray(s) - half[0])), (0, 1.0, 0), sides, power)
    half[0] = b.long / 2
    return b, half[0]


def local(b, m, P_):
    """(abscisse signée depuis le milieu, travers, hauteur vers la corde) de points posés sur une branche."""
    z = np.asarray(b.P[:, 2])
    s = np.interp(P_[:, 2], z, b.S)
    for _ in range(2):                                                       # au plus près de l'axe, pas à la même hauteur z
        s = s + np.einsum('ij,ij->i', P_ - b.at(s), b.way(s))
    n, w = b.sens(s)
    d = P_ - b.at(s)
    return s - m, np.einsum('ij,ij->i', d, w), np.einsum('ij,ij->i', d, n)


def poignee(bag, mat, a, b, r, flat, wide=0.026, thick=0.0028):
    ruban(bag, mat, a, b, wide, thick, r, 14, flat)


def if_(e):
    """Un arc d'if à deux tons ; à chaque bout, une tête de corbeau en corne noire tient la corde dans son cou."""
    pts = [(-0.002, 0.0), (-0.003, 0.070), (0.004, 0.160), (0.036, 0.320), (0.100, 0.480), (0.184, 0.620), (0.258, 0.708), (0.296, 0.746)]
    b, m = bois(pts, lambda u: pchip([0, 0.05, 0.10, 0.18, 0.45, 0.72, 0.84], [0.0150, 0.0156, 0.0200, 0.0215, 0.0180, 0.0125, 0.0095], u),
                lambda u: pchip([0, 0.05, 0.10, 0.18, 0.45, 0.72, 0.84], [0.0200, 0.0196, 0.0156, 0.0138, 0.0118, 0.0098, 0.0092], u))
    bag = L.Kitbag()
    b.tronc(bag, 'bois_if', 0.004, b.long - 0.004, 38)
    e.add('arc', bag, 'bois', 60)
    bag = L.Kitbag()
    r = lambda q: 0.0178 + 0 * q
    poignee(bag, 'cuir_ruban', -0.058, 0.058, r, 1.27)
    for s in (-1, 1):
        c = m + s * 0.064
        b.virole(bag, 'metal_argent', c - 0.006, [(0.0010, 0.0), (0.0040, 0.0015), (0.0046, 0.0060), (0.0040, 0.0105), (0.0010, 0.0120)], 14)
        for u, w_ in ((0.300, 0.030), (0.560, 0.020)):
            c = m + s * u
            b.ligature(bag, 'corde_grise', c - w_ / 2, c + w_ / 2, 0.0022, 12)
        c = m + s * (m - 0.026)
        b.ligature(bag, 'metal_filet', c - 0.010, c + 0.010, 0.0016, 12)
    e.add('arc', bag, 'garniture', 42)
    # les corbeaux : a le long de la branche, f vers l'avant (là où part la flèche), x en travers
    yeux = L.Kitbag()
    for s in (-1, 1):
        o = np.array([0, 0.300, s * 0.750])
        d = L.unit(np.array([0, 0.70, s * 0.714]))
        w = L.unit(np.array([0, -0.714, s * 0.70]))
        at = lambda a, f, x=0.0: tuple(o + d * a + w * f + X * x)
        box = np.array([at(a, f) for a in (-0.040, 0.042) for f in (-0.026, 0.060)])
        g = volume((-0.022, box[:, 1].min(), box[:, 2].min()), (0.022, box[:, 1].max(), box[:, 2].max()), 0.0012)
        g.path([at(-0.026, 0.000), at(-0.008, 0.000), at(0.010, 0.002)], [0.0104, 0.0112, 0.0118], 0.004, 12)
        g.path([at(0.012, 0.003), at(0.022, 0.009)], [0.0140, 0.0132], 0.004, 8, flat=((1.0, 0, 0), 0.88))
        g.path([at(0.0225, 0.016), at(0.0270, 0.030), at(0.0235, 0.044), at(0.0130, 0.054)], [0.0092, 0.0072, 0.0050, 0.0006], 0.0025, 26, flat=((1.0, 0, 0), 0.74))
        g.path([at(0.0110, 0.013), at(0.0135, 0.027), at(0.0115, 0.040)], [0.0074, 0.0052, 0.0008], 0.0018, 20, flat=((1.0, 0, 0), 0.74))
        for k in (-1, 1):
            g.path([at(0.0215, -0.001, k * 0.0100), at(0.0275, 0.008, k * 0.0098), at(0.0285, 0.017, k * 0.0068)], [0.0030, 0.0036, 0.0018], 0.0022, 14)
            g.ell(at(0.0205, 0.0125, k * 0.0125), (0.0034, 0.0034, 0.0034), 0.0008, op='sub')
            for a, f, x in ((0.006, -0.0085, 0.0045), (0.002, 0.0000, 0.0102), (0.001, 0.0095, 0.0060), (-0.006, -0.0080, 0.0070), (-0.009, 0.0050, 0.0095)):
                g.path([at(a, f, k * x), at(a - 0.010, f * 1.45, k * x * 1.30), at(a - 0.0185, f * 1.55, k * x * 1.28)], [0.0052, 0.0036, 0.0003], 0.0012, 18)
            K.dome(yeux, 'metal_argent', at(0.0205, 0.0128, k * 0.0103), (k, 0, 0), 0.0024, 0.8, 7, 2)
        e.put('arc', g.object('corbeau_%s' % ('haut' if s > 0 else 'bas'), 'corne_noire', 820))
    e.add('arc', yeux, 'yeux', 60)

    mot = De.Dessin(0.42, 0.03, 0.0, -0.015)
    for q in De.runes('vole.droit', 0.0130, 0.300 / 2 + 0.030, 0, 0.62):
        mot.stroke(q, 0.0018)
    tresse = De.Dessin(0.46, 0.05, 0.0, -0.025)
    tresse.knot([p + [0.1830, 0] for p in De.plait(0.1980, 0.0270, 14, 2)], 0.0036, 0.0010)

    def bois_(t):
        u, x, h_ = local(b, m, t.P)
        coeur, h = frene(t, (92, 48, 26), (172, 100, 56), 11, rings=70, crack=0.25)
        aubier, _ = frene(t, (172, 140, 96), (228, 204, 158), 12, rings=60, crack=0.10)
        k = L.step(-0.0008, 0.0008, h_ + 0.0030 + 0.0016 * bruit(t, 16, 3, 13))
        c = L.mix(aubier, coeur, k)
        au = np.abs(u)
        brule = tresse.read(au, x) * (h_ < -0.0050)
        c = L.mix(c, (58, 36, 24), brule * 0.86)
        for u0 in (0.0800, 0.2830, 0.3180):
            c = L.mix(c, (46, 30, 22), L.step(0.0016, 0.0009, np.abs(au - u0)) * 0.8)
        m_ = mot.read(au, x * np.sign(u)) * (h_ > 0.0050)
        return incruster(t, c, h, m_, ARGENT, 14, None, worn=0.10)

    def plume_(t):
        c, h = corne(t, (24, 25, 32), (58, 62, 76), (98, 106, 126), 15)
        n = strie(t, 700, 240, 240, 16)
        c = c * (1 + 0.12 * n)[:, None]
        c = L.mix(c, (10, 10, 13), np.clip(L.step(-60, -500, t.C1) * 0.6 + (1 - t.O) * 0.4, 0, 0.85))
        return L.mix(c, (150, 160, 182), L.step(350, 1500, t.C1) * 0.45), h

    e.recipes = {'bois_if': bois_, 'corne_noire': plume_, 'metal_argent': lambda t: poli(t, *ARGENT, 17, (44, 44, 50), 0.35), 'cuir_ruban': lambda t: cuir(t, (40, 47, 60), (88, 102, 122), 18, 0.0260),
                 'corde_grise': lambda t: torons(t, (56, 64, 76), (142, 152, 164), 0.0044, 0.0058, 19), 'metal_filet': lambda t: torons(t, (112, 116, 126), (222, 226, 230), 0.0032, 0.0042, 20, True)}
    e.fine = {'corne_noire': 1.5}


def laque(e):
    """Un arc à double courbure, laqué noir et rouge, rinceaux d'or ; des bouts raides coiffés de laiton."""
    pts = [(0.006, 0.0), (0.002, 0.055), (-0.018, 0.130), (-0.032, 0.240), (-0.004, 0.375), (0.078, 0.505), (0.176, 0.608), (0.258, 0.692), (0.302, 0.748), (0.306, 0.790)]
    b, m = bois(pts, lambda u: pchip([0, 0.055, 0.12, 0.24, 0.50, 0.68, 0.76, 0.93], [0.0145, 0.0150, 0.0200, 0.0235, 0.0220, 0.0150, 0.0092, 0.0078], u),
                lambda u: pchip([0, 0.055, 0.12, 0.24, 0.50, 0.68, 0.76, 0.93], [0.0200, 0.0190, 0.0118, 0.0098, 0.0092, 0.0108, 0.0130, 0.0095], u), 12, 2.7)
    end = m
    bag = L.Kitbag()
    b.tronc(bag, 'bois_laque', 0.030, b.long - 0.030, 44)
    e.add('arc', bag, 'bois', 50)
    bag = L.Kitbag()
    b.anneaux(bag, 'cuir_poignee', m + np.linspace(-0.058, 0.058, 8), 0.0022, 14)
    e.add('arc', bag, 'poignee', 50)
    bag = L.Kitbag()
    for w_ in (-1, 1):
        b.helice(bag, 'metal_filet', m - 0.054, m + 0.054, 2.0, 0.0016, w_, 0.0026)
    e.add('arc', bag, 'filet', 60)
    bag = L.Kitbag()
    for s in (-1, 1):
        c = m + s * 0.062
        prof = [(0.0004, -0.0075), (0.0050, -0.0060), (0.0062, 0.0), (0.0050, 0.0060), (0.0004, 0.0075)]
        b.virole(bag, 'metal_laiton', c, prof, 16)
        b.virole(bag, 'metal_laiton', m + s * 0.084, [(0.0002, -0.0028), (0.0026, -0.0018), (0.0026, 0.0018), (0.0002, 0.0028)], 14)
        b.virole(bag, 'metal_laiton', m + s * 0.690, [(0.0002, -0.0050), (0.0030, -0.0036), (0.0036, 0.0), (0.0030, 0.0036), (0.0002, 0.0050)], 14)
        # le bout : une chape de laiton, sa gorge pour la corde, un petit bouton
        q = np.array([0.080, 0.078, 0.060, 0.0585, 0.0480, 0.0465, 0.0300, 0.0120, 0.0040])
        g = np.array([0.0004, 0.0022, 0.0022, 0.0006, 0.0006, 0.0026, 0.0030, 0.0026, 0.0010])
        st = (b.long - q) if s > 0 else q
        k = np.argsort(st)
        b.anneaux(bag, 'metal_laiton', st[k], g[k], 12)
        tip, way = b.at(b.long if s > 0 else 0.0), b.way(b.long if s > 0 else 0.0) * s
        O.lathe(bag, 'metal_laiton', tip - way * 0.004, way, [(0.0080, -0.002), (0.0060, 0.0030), (0.0095, 0.0070), (0.0105, 0.0120), (0.0070, 0.0175), (0.0006, 0.0200)], 12, X)
    e.add('arc', bag, 'laiton', 34)

    or_ = De.Dessin(0.62, 0.06, 0.0, -0.03)
    q = np.linspace(0.135, 0.660, 420)
    amp = 0.0088 * np.interp(q, [0.135, 0.17, 0.56, 0.66], [0.2, 1, 1, 0.25])
    or_.stroke(np.stack([q, amp * np.sin((q - 0.135) / 0.050 * math.pi)], 1), 0.0017)
    for k in range(10):
        q0, s = 0.160 + 0.050 * k, 1 if k % 2 == 0 else -1
        big = float(np.interp(q0, [0.135, 0.17, 0.56, 0.66], [0.4, 1, 1, 0.5]))
        or_.stroke(De.spiral(q0 + 0.0060 * big, -s * 0.0010, 0.0062 * big, 1.4, math.pi / 2 * s, -s), 0.0013)
        for p in De.petals(3, 0.0084 * big, 0.0050 * big, 0.08, 90 * s):
            or_.area(p + [q0, s * 0.0108 * big])
    tour = np.array([(-0.0100, 0.0), (0.0100, 0.0), (0.0100, 0.0190), (0.0122, 0.0190), (0.0122, 0.0275), (0.0072, 0.0275), (0.0072, 0.0235), (0.0026, 0.0235), (0.0026, 0.0275), (-0.0026, 0.0275), (-0.0026, 0.0235), (-0.0072, 0.0235), (-0.0072, 0.0275), (-0.0122, 0.0275), (-0.0122, 0.0190), (-0.0100, 0.0190)])
    or_.area(tour[:, ::-1] * 1.0 + [0.0940, 0]).area(np.array([(0.0, -0.0026), (0.0, 0.0026), (0.0075, 0.0026), (0.0105, 0.0), (0.0075, -0.0026)]) + [0.0940, 0], 0.0)

    def bois_(t):
        u, x, h_ = local(b, m, t.P)
        au = np.abs(u)
        c, h = cuir(t, (17, 16, 21), (44, 41, 47), 21)
        plat = L.step(0.55, 0.72, np.abs(np.einsum('ij,ij->i', t.N, b.sens(np.clip(u + m, 0, b.long))[0])))
        large = b.wide(u + m) - 0.0052
        rouge = L.step(large, large - 0.0010, np.abs(x)) * plat * L.step(0.092, 0.094, au) * L.step(0.672, 0.670, au)
        cr, _ = cuir(t, (84, 16, 22), (140, 34, 38), 22)
        c = L.mix(c, cr, rouge * 0.96)
        borde = L.step(0.0011, 0.0005, np.abs(np.abs(x) - large)) * plat * (au > 0.0925) * (au < 0.6715)
        borde = np.maximum(borde, L.step(0.0011, 0.0005, np.minimum(np.abs(au - 0.0930), np.abs(au - 0.6710))) * plat * (np.abs(x) < large))
        fil_ = L.step(0.0012, 0.0006, np.abs(h_)) * (plat < 0.5) * (au > 0.095) * (au < 0.675)
        g = np.maximum(np.maximum(or_.read(au, x * np.sign(u)) * plat, borde), fil_)
        c = L.mix(c, np.minimum(c * 1.5 + 30, 255), t.E * 0.5)
        return incruster(t, c, h, g, OR, 23, None, worn=0.10)

    e.recipes = {'bois_laque': bois_, 'metal_laiton': lambda t: poli(t, *LAITON, 24, amount=0.32), 'cuir_poignee': lambda t: cuir(t, (54, 14, 18), (108, 32, 34), 25), 'metal_filet': lambda t: poli(t, *OR, 26, (66, 42, 22), 0.40)}


def baleine(e):
    """Deux côtes de baleine liées à la poignée ; des encoches de bronze en queue de baleine, des gravures au trait."""
    def cote(s):
        """Une côte, de son talon (au-delà de la poignée) à son bout ; s : +1 vers +z."""
        P_ = [(s * 0.0095, 0.010, -s * 0.118), (s * 0.0098, 0.002, -s * 0.060), (s * 0.0095, -0.002, 0.0), (s * 0.0086, -0.003, s * 0.070), (s * 0.0060, 0.006, s * 0.170), (s * 0.0030, 0.046, s * 0.330), (0, 0.116, s * 0.490), (0, 0.202, s * 0.630), (0, 0.268, s * 0.715), (0, 0.300, s * 0.750)]
        k = lambda v: np.asarray(v, float)
        return Branche(P_, lambda q: pchip([0, 0.03, 0.12, 0.19, 0.30, 0.55, 0.80, 1.0], [0.0085, 0.0118, 0.0104, 0.0108, 0.0195, 0.0185, 0.0135, 0.0095], k(q)) * (1 + 0.035 * np.sin(k(q) * 41 + s)),
                       lambda q: pchip([0, 0.03, 0.12, 0.19, 0.30, 0.55, 0.80, 1.0], [0.0110, 0.0150, 0.0160, 0.0155, 0.0128, 0.0112, 0.0100, 0.0085], k(q)) * (1 + 0.030 * np.sin(k(q) * 33 + 2 * s)), (0, 1.0, 0), 12, 2.1)
    cotes = {s: cote(s) for s in (-1, 1)}
    bag = L.Kitbag()
    for s in (-1, 1):
        cotes[s].tronc(bag, 'os_cote_haut' if s > 0 else 'os_cote_bas', 0.0, cotes[s].long, 34)
    e.add('arc', bag, 'cotes', 60)
    bag = L.Kitbag()
    r = lambda q: 0.0228 + 0 * q
    poignee(bag, 'cuir_phoque', -0.052, 0.052, r, 0.90, 0.028, 0.0030)
    for z0 in (-0.0700, 0.0480):
        fil(bag, 'corde_noire', z0, z0 + 0.0220, 0.0030, lambda q: 0.0230 + 0 * q, 13, 0.88)
    e.add('arc', bag, 'prise', 42)
    bag = L.Kitbag()
    for s in (-1, 1):                                                       # le talon de chaque côte, bridé sur l'autre
        for k in range(4):
            q = np.arange(16) / 16 * math.tau
            zz = s * (0.0830 + 0.0085 * k)
            K.closed_tube(bag, 'corde', np.stack([np.cos(q) * 0.0232, 0.0035 + np.sin(q) * 0.0205, zz + 0.0020 * np.sin(q + k)], 1), 0.0045, 5, Z, ref=K.CORD)
        c = cotes[s]
        for k in range(3):
            q = np.arange(14) / 14 * math.tau
            at = c.long * 0.565 + 0.0085 * k
            n, w = c.sens(at)
            K.closed_tube(bag, 'corde', c.at(at) + np.cos(q)[:, None] * w * (float(c.wide(at)) + 0.0030) + np.sin(q)[:, None] * n * (float(c.thick(at)) + 0.0030), 0.0042, 5, c.way(at), ref=K.CORD)
    e.add('arc', bag, 'cordes', 70)
    # une queue de baleine en bronze à chaque bout, sa gorge pour la corde juste dessous
    bag = L.Kitbag()
    for s in (-1, 1):
        c = cotes[s]
        ln = c.long
        c.anneaux(bag, 'metal_bronze', [ln - 0.052, ln - 0.0505, ln - 0.040, ln - 0.0385, ln - 0.012, ln - 0.0105, ln - 0.002], [0.0004, 0.0030, 0.0034, 0.0020, 0.0018, 0.0036, 0.0030], 14)
        d = c.way(ln)
        n, _ = c.sens(ln)
        o = c.at(ln)
        # la queue : deux lobes balayés vers l'arrière, une encoche entre eux
        demi = np.vstack([De.curve([(0.0090, -0.0060), (0.0082, 0.0080), (0.0130, 0.0165), (0.0290, 0.0225), (0.0520, 0.0360)], 16), De.curve([(0.0520, 0.0360), (0.0390, 0.0370), (0.0230, 0.0345), (0.0090, 0.0330), (0.0, 0.0255)], 12)[1:]])
        queue = np.vstack([demi, (demi * [-1, 1])[::-1][1:]])
        tole(bag, 'metal_queue', queue, lambda x, a: np.minimum(0.0066 - 0.0036 * np.clip(np.abs(x) / 0.05, 0, 1), 0.0008 + 0.55 * bord(np.stack([x, a], 1), queue)), tuple(o), (X, d, n), (), 0.0090, 0.0060)
    e.add('arc', bag, 'bronze', 34)
    bag = L.Kitbag()                                                        # un petit flotteur porte-bonheur, sous la poignée
    o = np.array([0.0300, 0.0060, -0.1360])
    L.tube(bag, 'corde', L.spline([(0.0240, 0.0040, -0.0980), (0.0300, 0.0070, -0.1080), tuple(o + (0, 0, 0.016))], 6), 0.0026, 5, ref=K.CORD)
    flotteur(bag, o, 0.0170, -Z, 5, 0.0017, 4)
    e.add('arc', bag, 'flotteur', 70)
    e.swatches['verre_flotteur'] = VERRE_MARIN()
    balanes(e, 'arc', [(tuple(cotes[1].at(0.430 + 0.011 * k, (0.012 if k % 2 else 0.003), -0.0112)), tuple(-cotes[1].sens(0.450)[0]), 0.0042 + 0.0012 * (k % 3)) for k in range(5)])

    grave = De.Dessin(0.80, 0.06, 0.0, -0.03)                                # a : distance au milieu ; en travers : x
    b_ = De.curve([(0.0, 0.05), (0.18, 0.26), (0.50, 0.34), (0.95, 0.27), (1.30, 0.10), (1.52, 0.06), (1.70, 0.24), (1.80, 0.34), (1.78, 0.12), (1.88, -0.12), (1.66, -0.02), (1.48, -0.05), (1.20, -0.14), (0.80, -0.24), (0.40, -0.24), (0.10, -0.12)], 160, True)
    for a0, k_ in ((0.225, 0.034), (0.470, 0.030)):
        grave.stroke(b_ * k_ + [a0, -0.0015], 0.0013, 1, True).disk(a0 + 0.44 * k_, 0.05 * k_ - 0.0015, 0.0012)
        for k in np.linspace(0.12, 0.95, 6):
            grave.stroke(np.array([(k, -0.10), (k + 0.12, -0.20)]) * k_ + [a0, -0.0015], 0.0008)
    for a0, a1 in ((0.150, 0.210), (0.305, 0.385), (0.545, 0.660)):
        q = np.linspace(a0, a1, 90)
        for k in range(3):
            grave.stroke(np.stack([q, -0.0070 + 0.0065 * k + 0.0020 * np.sin(q * 260 + k * 1.4)], 1), np.interp(q, [a0, a0 + 0.012, a1 - 0.012, a1], [0.0003, 0.0012, 0.0012, 0.0003]))
    for a0 in (0.140, 0.300, 0.392, 0.535, 0.668):
        grave.stroke([(a0, -0.0220), (a0, 0.0220)], 0.0014)

    def os_cote(s):
        def paint(t):
            c, h = os_(t, (146, 120, 84), (228, 214, 184), 31 + s, pores=1.0)
            b = cotes[s]
            a, x, h_ = local(b, 0.0, t.P)
            plat = np.abs(h_) > 0.0045
            mm = grave.read(a - 0.118, x * s * np.sign(h_)) * plat
            c = L.mix(c, (120, 96, 66), L.step(0.03, 0.0, a) * 0.35)
            return graver(t, c, h, mm, (38, 32, 32), 0.0004, 0.88)
        return paint

    e.recipes = {'os_cote_haut': os_cote(1), 'os_cote_bas': os_cote(-1), 'metal_bronze': lambda t: vert(t, seed=36, amount=0.40), 'metal_queue': lambda t: vert(t, (112, 80, 46), (218, 174, 104), 37, amount=0.40),
                 'cuir_phoque': lambda t: cuir(t, (52, 50, 48), (118, 114, 106), 38, 0.0280), 'corde_noire': lambda t: torons(t, (38, 32, 28), (104, 88, 68), 0.0060, 0.0076, 39)}
    e.cord('corde', (88, 72, 48), (186, 162, 120))
    e.fine = {'metal_queue': 1.3}


CHOIX = {'numero': 60, 'element': "L'arc", 'choix': {
    1: {'titre': "L'if aux corbeaux", 'texte': "De l'if à deux tons, une tresse brûlée, des runes d'argent ; deux corbeaux de corne tiennent la corde.", 'fait': if_},
    2: {'titre': "L'arc laqué du guet", 'texte': 'Un arc à double courbure, laqué noir et rouge, des rinceaux dorés et des bouts de laiton.', 'fait': laque},
    3: {'titre': "L'arc de baleine", 'texte': 'Deux côtes de baleine gravées, liées de cordage, une queue de baleine en bronze à chaque bout.', 'fait': baleine}}}

VUES = {'pose': 'profil', 'jeu': 'bow', 'corde': 'bow', 'haut': 560, 'tour': [205, 0, 0], 'marge': 1.10,
        'pres': [((0, 0.02, 0.0), 0.200, [215, 0, 35]), ((0, 0.265, 0.700), 0.120, [205, 25, 20]), ((0, 0.020, 0.200), 0.200, [40, 0, -20])],
        'main': {'main': 'bow', 'armure': 1, 'qui': 1, 'cap': -42, 'look': [0.0, 1.05, -0.2], 'half': 1.10, 'geste': 'bande'}}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
