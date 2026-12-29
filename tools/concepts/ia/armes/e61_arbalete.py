"""61. L'arbalète : le loup de proue, l'arbalète aux pompons, l'arbalète des baleiniers.
python e61_arbalete.py <dossier> [choix] [brouillon]
Repère du jeu : elle tire vers -y, son dessus regarde vers -z ; la main droite serre une poignée le long de z, à
l'origine. Ici tout s'écrit p(x, f, h) : f vers l'avant, h vers le haut. La corde est tendue par le jeu, de
(±0.42, f 0.42, h 0.03) à la noix (f 0.20, h 0.07)."""
from forge import *  # noqa: F401,F403

AV, HA = -Y, -Z         # l'avant, le haut


def p(x, f, h):
    return (x, -f, -h)


def fut(bag, mat, f, mid, tall, wide, n=26, sides=16, power=4.6):
    """Le fût : à chaque distance f, le milieu (h), la demi-hauteur et la demi-largeur."""
    f = np.asarray(f, float)
    g = np.linspace(f[0], f[-1], n)
    m, H, W = (pchip(f, np.asarray(v, float), g) for v in (mid, tall, wide))
    b = Branche([p(0, a, c) for a, c in zip(g, m)], lambda s: np.interp(s, g - g[0], W), lambda s: np.interp(s, g - g[0], H), HA, sides, power)
    b.tronc(bag, mat, 0, b.long, n)
    return (lambda q: pchip(f, np.asarray(mid, float), q)), (lambda q: pchip(f, np.asarray(tall, float), q)), (lambda q: pchip(f, np.asarray(wide, float), q)), b


def arc(points, tall, thick, sides=8, power=2.6):
    """L'arc de l'arbalète : points de la moitié droite [(x, f, h)…] ; tall et thick selon la distance au milieu."""
    P_ = [p(-x, f, h) for x, f, h in points[::-1]] + [p(x, f, h) for x, f, h in points[1:]]
    m = [0.0]
    b = Branche(P_, lambda s: tall(np.abs(np.asarray(s) - m[0])), lambda s: thick(np.abs(np.asarray(s) - m[0])), AV, sides, power)
    m[0] = b.long / 2
    return b, m[0]


def noix(bag, mat, wide=0.0165, r=0.0165, f=0.200, h=0.0560):
    """La noix : un cylindre en travers, deux doigts qui retiennent la corde."""
    O.lathe(bag, mat, p(-wide, f, h), X, [(0.0004, 0.0), (r, 0.0002), (r, wide * 2 - 0.0002), (0.0004, wide * 2)], 14, HA)
    for s in (-1, 1):
        CP.box(bag, mat, p(s * wide * 0.60, f + 0.004, h + r + 0.0030), (wide * 0.34, 0.0060, 0.0060), (X, AV, HA), 0.0020)


def carreau(bag, fut_, fer_, aile, f0=0.212, f1=0.585, h=0.0700, r=0.0062, tete=0.062, big=0.0125):
    """Le carreau posé sur le fût : hampe, fer à quatre pans, deux ailerons."""
    O.lathe(bag, fut_, p(0, f0, h), AV, [(r * 0.7, 0.0), (r, 0.0030), (r * 1.10, (f1 - f0) * 0.6), (r * 0.95, f1 - f0)], 8, HA)
    O.lathe(bag, fer_, p(0, f1 - 0.018, h), AV, [(r * 1.05, 0.0), (r * 1.30, 0.0020), (r * 1.20, 0.0180), (big, 0.0300), (big * 0.62, 0.0300 + tete * 0.45), (0.0004, 0.0300 + tete)], 4 if big > 0.009 else 8, HA + X)
    for s in (-1, 1):
        aa = [(0.0, 0.0), (0.004, 0.0170), (0.055, 0.0150), (0.092, 0.0)]
        rows = [[p(s * (r * 0.6), f0 + 0.012 + a, h + 0.0012), p(s * (r * 0.6 + w), f0 + 0.012 + a, h + 0.0004)] for a, w in aa]
        lows = [[p(s * (r * 0.6), f0 + 0.012 + a, h - 0.0012), p(s * (r * 0.6 + w), f0 + 0.012 + a, h - 0.0004)] for a, w in aa]
        G = np.array([[a[0], a[1], b[1], b[0]] for a, b in zip(rows, lows)])
        bag.grid(aile, G, np.array([a for a, _ in aa]), np.array([0, 0.017, 0.0175, 0.0345, 0.035]), closed=True, caps=True)


def flanc(t):
    """(f, h, côté) d'un point ; 1 sur les flancs du fût, 0 dessus et dessous."""
    return -t.P[:, 1], -t.P[:, 2], L.step(0.55, 0.75, np.abs(t.N[:, 0]))


def proue(e):
    """Fût de frêne tressé, arc d'acier corroyé, une tête de loup en figure de proue sous la pointe du carreau."""
    bag = L.Kitbag()
    mid, tall, wide, _ = fut(bag, 'bois_fut', [-0.150, -0.110, -0.050, 0.000, 0.070, 0.300, 0.540, 0.600], [-0.004, 0.004, 0.016, 0.024, 0.0300, 0.0310, 0.0310, 0.0300], [0.0420, 0.0430, 0.0360, 0.0300, 0.0250, 0.0245, 0.0245, 0.0235], [0.0215, 0.0225, 0.0225, 0.0225, 0.0220, 0.0220, 0.0225, 0.0220], 24)
    e.add('arbalete', bag, 'fut', 42)
    bag = L.Kitbag()
    pts = [(0, 0.560, 0.0290), (0.060, 0.560, 0.0290), (0.160, 0.545, 0.0290), (0.270, 0.510, 0.0292), (0.360, 0.462, 0.0296), (0.420, 0.419, 0.0300), (0.440, 0.414, 0.0300), (0.458, 0.420, 0.0300)]
    a, m = arc(pts, lambda u: pchip([0, 0.10, 0.30, 0.46, 0.53], [0.0190, 0.0185, 0.0140, 0.0095, 0.0080], u), lambda u: pchip([0, 0.10, 0.30, 0.46, 0.53], [0.0105, 0.0100, 0.0082, 0.0070, 0.0062], u))
    a.tronc(bag, 'metal_arc', 0, a.long, 26)
    e.add('arbalete', bag, 'arc', 34)
    bag = L.Kitbag()
    for s in (-1, 1):                                                       # les brides : l'arc est lié au fût
        a.ligature(bag, 'corde_grise', m + s * 0.050 - 0.024, m + s * 0.050 + 0.024, 0.0024, 10)
        a.ligature(bag, 'metal_filet', m + s * 0.455 - 0.012, m + s * 0.455 + 0.012, 0.0017, 8)
        for k in range(3):
            d = 0.0070 * (k - 1)
            L.tube(bag, 'corde_grise_b', L.spline([p(s * 0.028, 0.560 + d, 0.0110), p(s * 0.030, 0.566 + d, 0.0480), p(s * 0.022, 0.545 + d, 0.0610), p(0, 0.520 + d, 0.0625), p(-s * 0.022, 0.492 + d, 0.0560), p(-s * 0.0270, 0.482 + d, 0.0310), p(-s * 0.022, 0.488 + d, 0.0060), p(0, 0.505 + d, 0.0000)], 14), 0.0036, 5)
    r = lambda q: 0.0168 + 0.0016 * np.sin(np.clip(q / 0.09, 0, 1) * math.pi)
    fuseau(bag, 'cuir_ruban', np.linspace(-0.008, 0.094, 6), r(np.linspace(-0.008, 0.094, 6)), r(np.linspace(-0.008, 0.094, 6)) * 1.12, 12, 2.2)
    ruban(bag, 'cuir_ruban', 0.004, 0.084, 0.0250, 0.0028, r, 12, 1.12)
    e.add('arbalete', bag, 'liens', 46)
    bag = L.Kitbag()
    O.lathe(bag, 'metal_fer', (0, 0, 0.0860), Z, [(0.0170, 0.0), (0.0215, 0.0010), (0.0225, 0.0060), (0.0190, 0.0100), (0.0205, 0.0140), (0.0150, 0.0190), (0.0004, 0.0205)], 10, X)
    fuseau_ = np.linspace(-0.1530, -0.1320, 4)                               # la plaque de couche
    J.section(bag, 'metal_fer', [p(0, q, h) for q, h in zip(fuseau_, (-0.0048, -0.0042, -0.0010, 0.0008))], np.array([0.0185, 0.0235, 0.0240, 0.0236]), np.array([0.0385, 0.0440, 0.0444, 0.0440]), HA, 16, power=4.6)
    det = L.spline([p(0, 0.200, 0.0060), p(0, 0.170, -0.0060), p(0, 0.110, -0.0120), p(0, 0.066, -0.0280), p(0, 0.052, -0.0560), p(0, 0.062, -0.0680)], 12)
    J.section(bag, 'metal_fer', det, np.interp(np.linspace(0, 1, 12), [0, 0.7, 1], [0.0050, 0.0062, 0.0050]), 0.0036, HA, 6)
    for f_ in (0.150, 0.262):
        for s in (-1, 1):
            rivet(bag, 'metal_argent', p(s * 0.0218, f_, 0.0310), (s, 0, 0), 0.0050, 0.6, 8)
    noix(bag, 'os_noix')
    carreau(bag, 'bois_carreau', 'metal_fer', 'cuir_aile')
    e.add('arbalete', bag, 'fers', 34)
    # le loup de proue
    k = 1.22
    g = volume((-0.040, -0.690, -0.066), (0.040, -0.560, 0.030), 0.0016)
    at = loup(g, p(0, 0.618, 0.0160), AV, X, HA, k, 0.030)
    pelage(g, at, k, X, ((0.004, -0.0110, 0.0205, 0.020, -0.86, -0.50), (-0.006, -0.0020, 0.0215, 0.022, -0.95, -0.30), (-0.012, 0.0080, 0.0190, 0.022, -0.99, -0.10), (-0.003, -0.0190, 0.0185, 0.020, -0.80, -0.60), (-0.014, -0.0120, 0.0195, 0.022, -0.92, -0.40), (-0.020, -0.0010, 0.0200, 0.022, -0.98, -0.15)))
    e.put('arbalete', g.object('loup', 'metal_loup', 1700))
    bag = L.Kitbag()
    for s in (-1, 1):
        for f_, h_, w_ in ((0.0415, -0.0040, -1), (0.0350, -0.0165, 1), (0.0300, -0.0052, -1), (0.0270, -0.0150, 1)):
            pique(bag, 'metal_argent', at(f_, s * 0.0068, h_), HA * w_, 0.0028, 0.0100 if f_ > 0.032 else 0.0068, 5, X, 0.62, 0.5)
        K.dome(bag, 'metal_argent', at(0.0176, s * 0.0116, 0.0092), AV * 0.45 + X * s, 0.0022, 0.8, 7, 2)
    e.add('arbalete', bag, 'crocs', 50)

    tresse = De.Dessin(0.36, 0.05, 0.27, 0.006)
    tresse.knot([q + [0.3830, 0.0310] for q in De.plait(0.1760, 0.0320, 13, 2)], 0.0044, 0.0011)
    mot = De.Dessin(0.22, 0.06, -0.15, -0.02)
    for q in De.runes('mords', 0.0200, -0.0620, 0.0140, 0.60):
        mot.stroke(q, 0.0026)

    def bois_(t):
        f_, h_, cote = flanc(t)
        c, h = frene(t, (104, 78, 52), (190, 156, 110), 11, axis=1, rings=70, crack=0.3, wax=0.35)
        champ = L.step(0.0890, 0.0880, np.abs(f_ - 0.3830)) * L.step(0.0172, 0.0164, np.abs(h_ - 0.0310)) * cote
        c = L.mix(c, (52, 34, 24), champ * 0.88)
        noeud = tresse.read(f_, h_) * cote
        c = L.mix(c, (206, 176, 132), noeud * 0.92)
        cadre = np.minimum(np.abs(np.maximum(np.abs(f_ - 0.3830) - 0.0885, np.abs(h_ - 0.0310) - 0.0168)), 1)
        c, h = incruster(t, c, h - 0.0009 * champ * (1 - noeud), L.step(0.0014, 0.0008, cadre) * cote, ARGENT, 12, None, worn=0.10)
        rainure = L.step(0.0052, 0.0044, np.abs(t.P[:, 0])) * (h_ > 0.045) * (f_ > 0.215)
        c = L.mix(c, (46, 32, 24), rainure * 0.8)
        return incruster(t, c, h, mot.read(f_ * 1.0, h_) * cote, ARGENT, 13, None, worn=0.08)

    def arc_(t):
        c, h = corroye(t, -t.P[:, 2] - 0.029, t.P[:, 0], 0.020, 0.92, 2, 0.030, (38, 43, 52), (150, 159, 172), 14, edge=((82, 88, 99), (164, 172, 184)))
        return c, h

    e.recipes = {'bois_fut': bois_, 'metal_arc': arc_, 'metal_fer': lambda t: fer(t, (46, 49, 57), (108, 114, 126), 15, rust=0.04, hammer=0.5), 'metal_argent': lambda t: poli(t, *ARGENT, 16, (44, 44, 50), 0.35),
                 'metal_loup': lambda t: pelage_fer(t, ([at(0.0480, -0.004, 0.0090), at(0.0480, 0.004, 0.0090)], 0.0062), fx=(700, 60, 700)), 'cuir_ruban': lambda t: cuir(t, (40, 47, 60), (88, 102, 122), 18, 0.0250),
                 'corde_grise': lambda t: torons(t, (56, 64, 76), (142, 152, 164), 0.0048, 0.0062, 19), 'corde_grise_b': lambda t: M.cord(t, (56, 64, 76), (142, 152, 164), 0.0036, seed=20), 'metal_filet': lambda t: torons(t, (112, 116, 126), (222, 226, 230), 0.0034, 0.0044, 21, True),
                 'os_noix': lambda t: os_(t, seed=22), 'bois_carreau': lambda t: frene(t, (120, 92, 62), (196, 162, 116), 23, axis=1), 'cuir_aile': lambda t: cuir(t, (58, 64, 76), (132, 142, 156), 24)}
    e.fine = {'metal_loup': 1.2}


def pompons(e):
    """Noyer aux filets d'os gravé, arc bleui à flammes d'or, étrier, détente de laiton et deux pompons de laine rouge."""
    bag = L.Kitbag()
    mid, tall, wide, _ = fut(bag, 'bois_noyer', [-0.150, -0.120, -0.060, 0.000, 0.060, 0.170, 0.230, 0.560, 0.605], [-0.012, -0.004, 0.012, 0.024, 0.0300, 0.0300, 0.0310, 0.0320, 0.0320], [0.0400, 0.0420, 0.0370, 0.0300, 0.0260, 0.0255, 0.0245, 0.0225, 0.0215], [0.0200, 0.0225, 0.0230, 0.0225, 0.0225, 0.0235, 0.0220, 0.0200, 0.0200], 26)
    e.add('arbalete', bag, 'fut', 42)
    bag = L.Kitbag()
    pts = [(0, 0.556, 0.0290), (0.060, 0.557, 0.0290), (0.160, 0.549, 0.0290), (0.270, 0.520, 0.0292), (0.360, 0.470, 0.0296), (0.412, 0.426, 0.0300), (0.430, 0.418, 0.0300), (0.444, 0.424, 0.0300), (0.448, 0.436, 0.0300)]
    a, m = arc(pts, lambda u: pchip([0, 0.10, 0.30, 0.46, 0.53], [0.0205, 0.0200, 0.0150, 0.0100, 0.0070], u), lambda u: pchip([0, 0.10, 0.30, 0.46, 0.53], [0.0105, 0.0098, 0.0080, 0.0066, 0.0060], u), 8, 3.2)
    a.tronc(bag, 'metal_arc', 0, a.long, 28)
    e.add('arbalete', bag, 'arc', 30)
    bag = L.Kitbag()
    # l'étrier, la bride, la détente, la plaque de couche et les viroles
    et = L.spline([p(0.019, 0.596, 0.0300), p(0.030, 0.614, 0.0300), p(0.046, 0.640, 0.0300), p(0.050, 0.668, 0.0300), p(0.034, 0.690, 0.0300), p(0, 0.696, 0.0300)], 12)
    et = np.vstack([et, (et * [-1, 1, 1])[::-1][1:]])
    J.section(bag, 'metal_acier', et, 0.0072, 0.0042, HA, 6)
    for f_, w in ((0.590, 0.0245), (0.5130, 0.0245)):
        q = np.linspace(-0.007, 0.007, 4)
        J.section(bag, 'metal_laiton', [p(0, f_ + d, float(mid(f_))) for d in q], w + np.array([0, 0.0016, 0.0016, 0]) - 0.0022, float(tall(f_)) + np.array([0.0012, 0.0030, 0.0030, 0.0012]), HA, 16, power=4.6)
    for s in (-1, 1):
        J.section(bag, 'metal_laiton', L.spline([p(s * 0.0225, 0.516, 0.0310), p(s * 0.0320, 0.540, 0.0310), p(s * 0.0320, 0.574, 0.0310), p(s * 0.0225, 0.594, 0.0310)], 8), 0.0205, 0.0030, X, 6, power=3.0)
    J.section(bag, 'metal_laiton', [p(0, q, h) for q, h in zip((-0.1540, -0.1520, -0.1420, -0.1340), (-0.0126, -0.0122, -0.0100, -0.0080))], np.array([0.0190, 0.0222, 0.0236, 0.0238]), np.array([0.0370, 0.0416, 0.0428, 0.0430]), HA, 16, power=4.6)
    det = L.spline([p(0, 0.206, 0.0060), p(0, 0.180, -0.0030), p(0, 0.120, -0.0100), p(0, 0.070, -0.0240), p(0, 0.050, -0.0520), p(0, 0.066, -0.0680), p(0, 0.080, -0.0640)], 16)
    J.section(bag, 'metal_laiton', det, np.interp(np.linspace(0, 1, 16), [0, 0.6, 0.9, 1], [0.0050, 0.0066, 0.0060, 0.0030]), 0.0038, HA, 6)
    O.lathe(bag, 'metal_laiton', (0, 0, 0.0820), Z, [(0.0165, 0.0), (0.0215, 0.0010), (0.0220, 0.0050), (0.0180, 0.0085), (0.0150, 0.0110), (0.0215, 0.0190), (0.0200, 0.0270), (0.0110, 0.0320), (0.0004, 0.0330)], 14, X)
    for f_ in (0.105, 0.150):
        for s in (-1, 1):
            rivet(bag, 'metal_laiton', p(s * 0.0232, f_, 0.0300), (s, 0, 0), 0.0050, 0.6, 9)
    noix(bag, 'os_noix')
    carreau(bag, 'bois_carreau', 'metal_acier', 'cuir_aile')
    e.add('arbalete', bag, 'garnitures', 34)
    bag = L.Kitbag()
    r = lambda q: pchip([-0.01, 0.02, 0.055, 0.09], [0.0185, 0.0180, 0.0195, 0.0165], q)
    q = np.linspace(-0.008, 0.086, 7)
    fuseau(bag, 'cuir_poignee', q, r(q), r(q) * 1.10, 14, 2.2)
    e.add('arbalete', bag, 'poignee', 50)
    bag = L.Kitbag()
    for w_ in (-1, 1):
        helice(bag, 'metal_filet', 0.0, 0.080, 1.5, lambda q: r(q) + 0.0006, 0.0016, 4, 1.10, way=w_)
    e.add('arbalete', bag, 'filet', 50)
    bag = L.Kitbag()                                                        # deux pompons sur l'arc
    rnd = np.random.default_rng(5)
    for s in (-1, 1):
        c = np.array(p(s * 0.066, 0.556, 0.0290))
        t_ = np.arange(14) / 14 * math.tau
        rows = [c + X * s * 0.027 * math.cos(b) + (max(math.sin(b), 0.30) * 0.0350 * (1 + 0.13 * rnd.uniform(-1, 1, 14)))[:, None] * (np.cos(t_)[:, None] * Y + np.sin(t_)[:, None] * Z) for b in np.linspace(0.15, math.pi - 0.15, 7)]
        bag.grid('laine_pompon', np.array(rows), np.linspace(0, 0.085, 7), np.linspace(0, 1, 15) * math.tau * 0.030, closed=True, caps=True)
        for x0 in (0.0370, 0.0950):
            a.virole(bag, 'metal_filet', m + s * x0, [(0.0002, -0.0030), (0.0030, -0.0016), (0.0030, 0.0016), (0.0002, 0.0030)], 10)
    e.add('arbalete', bag, 'pompons', 80)

    or_ = De.Dessin(0.90, 0.06, 0.0, -0.03)                                  # l'arc : de chaque côté, distance au milieu
    q = np.linspace(0.110, 0.380, 260)
    or_.stroke(np.stack([q, 0.0072 * np.interp(q, [0.11, 0.14, 0.34, 0.38], [0.2, 1, 1, 0.1]) * np.sin((q - 0.110) / 0.036 * math.pi)], 1), 0.0016)
    for k in range(7):
        q0, s = 0.128 + 0.036 * k, 1 if k % 2 == 0 else -1
        for b in De.petals(3, 0.0068, 0.0042, 0.08, 90 * s):
            or_.area(b + [q0, s * 0.0088])
    os2 = De.Dessin(0.80, 0.12, -0.16, -0.06)                                # le flanc du fût : filets et médaillons d'os
    tour = np.array([(-0.0100, 0.0), (0.0100, 0.0), (0.0100, 0.0190), (0.0122, 0.0190), (0.0122, 0.0275), (0.0072, 0.0275), (0.0072, 0.0235), (0.0026, 0.0235), (0.0026, 0.0275), (-0.0026, 0.0275), (-0.0026, 0.0235), (-0.0072, 0.0235), (-0.0072, 0.0275), (-0.0122, 0.0275), (-0.0122, 0.0190), (-0.0100, 0.0190)])
    trait = De.Dessin(0.80, 0.12, -0.16, -0.06)
    for f0, f1 in ((0.232, 0.318), (0.352, 0.500)):
        c0 = (f0 + f1) / 2
        lo = np.array([(f0, 0.0310), (f0 + 0.018, 0.0430), (f1 - 0.018, 0.0430), (f1, 0.0310), (f1 - 0.018, 0.0190), (f0 + 0.018, 0.0190)])
        os2.area(lo)
        trait.stroke(np.vstack([(lo - [c0, 0.031]) * [0.94, 0.82] + [c0, 0.031]] * 1), 0.0007, 1, True)
        b = np.linspace(f0 + 0.020, f1 - 0.020, 90)
        trait.stroke(np.stack([b, 0.0310 + 0.0046 * np.sin((b - f0) / 0.0125 * math.pi)], 1), 0.0009)
        for k in range(int((f1 - f0 - 0.040) / 0.0125) + 1):
            trait.disk(f0 + 0.0262 + 0.0125 * k, 0.0310 - 0.0042 * (1 if k % 2 == 0 else -1), 0.0019)
    os2.area(De.arc(0.0, 0.0, 0.0250, 0, 360, 40) + [-0.0820, 0.0030])
    trait.stroke(De.arc(0.0, 0.0, 0.0222, 0, 360, 40) + [-0.0820, 0.0030], 0.0010, 1, True)
    trait.area(tour * 1.05 + [-0.0820, 0.0030 - 0.0140])

    def noyer(t):
        f_, h_, cote = flanc(t)
        c, h = frene(t, (38, 22, 15), (92, 56, 34), 31, axis=1, rings=60, crack=0.15)
        o, _ = os_(t, (168, 144, 108), (234, 222, 196), 32, axis=1, pores=0.3)
        m_ = os2.read(f_, h_) * cote
        bord_ = L.step(0.0016, 0.0009, np.abs(np.abs(h_ - mid(f_)) - (tall(f_) - 0.0062))) * cote * (f_ > -0.128) * (f_ < 0.500)
        m_ = np.maximum(m_, bord_)
        dessus = L.step(0.0125, 0.0118, np.abs(t.P[:, 0])) * (t.N[:, 2] < -0.7) * L.step(0.226, 0.228, f_) * L.step(0.502, 0.500, f_)
        m_ = np.maximum(m_, dessus)
        c = L.mix(c, (18, 12, 10), L.step(0.0022, 0.0004, np.abs(m_ - 0.5)) * 0)
        c, h = L.mix(c, o, m_), h + 0.0002 * m_
        g = trait.read(f_, h_) * cote * (m_ > 0.5)
        c = L.mix(c, (46, 30, 24), g * 0.88)
        rainure = L.step(0.0048, 0.0040, np.abs(t.P[:, 0])) * dessus
        return L.mix(c, (92, 62, 40), rainure * 0.75), h

    def arc_(t):
        c, h = acier(t, (92, 97, 108), (190, 197, 208), 33, rust=0.0)
        u, v = np.abs(t.P[:, 0]), -t.P[:, 2] - 0.0292
        champ = L.step(0.396, 0.388, u + 0.010 * np.cos(v * 480))
        c = L.mix(c, bleui(t, 34), champ * 0.94)
        g = or_.read(u, v) * (np.abs(t.N[:, 2]) < 0.6)
        lim = a.wide(u * 1.05 + m) - 0.0030
        g = np.maximum(g, L.step(0.0010, 0.0005, np.abs(np.abs(v) - lim)) * champ)
        return incruster(t, c, h, g * champ, OR, 35, None, worn=0.08)

    def laine(t):
        n = L.fbm((t.P * 420).astype(F), 1.0, 2, 36)
        return L.mix((74, 12, 18), (176, 44, 46), np.clip(0.5 + 0.9 * n, 0, 1)), 0.0006 * n

    e.recipes = {'bois_noyer': noyer, 'metal_arc': arc_, 'metal_laiton': lambda t: poli(t, *LAITON, 37, amount=0.32), 'metal_acier': lambda t: acier(t, (66, 71, 81), (150, 158, 171), 38, rust=0.0), 'cuir_poignee': lambda t: cuir(t, (54, 14, 18), (108, 32, 34), 39),
                 'metal_filet': lambda t: poli(t, *OR, 40, (66, 42, 22), 0.40), 'laine_pompon': laine, 'os_noix': lambda t: os_(t, seed=41), 'bois_carreau': lambda t: frene(t, (92, 60, 38), (164, 118, 76), 42, axis=1), 'cuir_aile': lambda t: cuir(t, (84, 16, 22), (152, 40, 42), 43)}
    e.fine = {'bois_noyer': 1.15}


def baleiniers(e):
    """Une mâchoire de baleine pour fût, un arc de fanons lié de cordage, une défense de morse en main ; un petit
    harpon de bronze, sa ligne lovée sous le fût."""
    bag = L.Kitbag()
    mid, tall, wide, _ = fut(bag, 'os_machoire', [-0.150, -0.125, -0.060, 0.000, 0.060, 0.200, 0.330, 0.460, 0.560, 0.610], [-0.016, -0.010, 0.010, 0.022, 0.0290, 0.0310, 0.0300, 0.0295, 0.0310, 0.0320], [0.0330, 0.0400, 0.0385, 0.0310, 0.0265, 0.0245, 0.0240, 0.0260, 0.0250, 0.0210], [0.0170, 0.0220, 0.0230, 0.0220, 0.0215, 0.0225, 0.0205, 0.0215, 0.0220, 0.0190], 28, 14, 3.0)
    e.add('arbalete', bag, 'fut', 50)
    bag = L.Kitbag()
    pts = [(0, 0.558, 0.0290), (0.060, 0.558, 0.0290), (0.160, 0.548, 0.0290), (0.270, 0.516, 0.0292), (0.360, 0.466, 0.0296), (0.420, 0.420, 0.0300), (0.452, 0.392, 0.0300)]
    a, m = arc(pts, lambda u: pchip([0, 0.10, 0.30, 0.46, 0.53], [0.0210, 0.0205, 0.0165, 0.0120, 0.0075], u), lambda u: pchip([0, 0.10, 0.30, 0.46, 0.53], [0.0135, 0.0125, 0.0095, 0.0072, 0.0050], u), 8, 3.0)
    a.tronc(bag, 'corne_fanon', 0, a.long, 28)
    # une seconde lame, plus courte, doublée devant la première
    b2 = Branche([tuple(np.array(a.at(q, 0, 0.0125 * float(pchip([0, 0.10, 0.28], [1.45, 1.35, 0.55], abs(q - m)))))) for q in np.linspace(m - 0.27, m + 0.27, 15)], lambda s: pchip([0, 0.03, 0.27, 0.51, 0.54], [0.0080, 0.0135, 0.0170, 0.0135, 0.0080], s), lambda s: pchip([0, 0.06, 0.27, 0.48, 0.54], [0.0020, 0.0062, 0.0085, 0.0062, 0.0020], s), AV, 8, 3.0)
    b2.tronc(bag, 'corne_fanon', 0, b2.long, 14)
    e.add('arbalete', bag, 'arc', 34)
    bag = L.Kitbag()
    for s in (-1, 1):
        for x0 in (0.140, 0.262):
            for k in range(3):
                q = np.arange(12) / 12 * math.tau
                at_ = m + s * (x0 + 0.0078 * k)
                n_, w_ = a.sens(at_)
                big = 0.0100 * float(pchip([0, 0.10, 0.28], [1.6, 1.4, 0.5], x0))
                K.closed_tube(bag, 'corde', a.at(at_, 0, big * 0.5) + np.cos(q)[:, None] * w_ * (float(a.wide(at_)) + 0.0030) + np.sin(q)[:, None] * n_ * (float(a.thick(at_)) + 0.0030 + big * 0.6), 0.0040, 4, a.way(at_), ref=K.CORD)
        for k in range(4):                                                  # les brides en croix
            d = 0.0085 * (k - 1.5)
            L.tube(bag, 'corde', L.spline([p(s * 0.030, 0.560 + d, 0.0040), p(s * 0.034, 0.572 + d, 0.0290), p(s * 0.030, 0.560 + d, 0.0560), p(0, 0.528 + d, 0.0610), p(-s * 0.026, 0.494 + d, 0.0520), p(-s * 0.0270, 0.486 + d, 0.0300), p(-s * 0.022, 0.492 + d, 0.0060), p(0, 0.505 + d, 0.0000)], 13), 0.0043, 4, ref=K.CORD)
    # la ligne du harpon : elle court sur le flanc, puis se love sous le fût
    L.tube(bag, 'corde', L.spline([p(0.0, 0.600, 0.0790), p(0.0140, 0.560, 0.0740), p(0.0260, 0.470, 0.0560), p(0.0280, 0.400, 0.0250), p(0.0180, 0.375, -0.0020)], 14), 0.0032, 4, ref=K.CORD)
    for k in range(4):
        q = np.arange(16) / 16 * math.tau
        c = np.array(p(0.0075 * (k - 1.5), 0.330 + 0.004 * (k % 2), -0.0300 - 0.002 * k))
        K.closed_tube(bag, 'corde', c + np.cos(q)[:, None] * AV * (0.0560 + 0.003 * (k % 3)) + np.sin(q)[:, None] * HA * (0.0270 + 0.002 * (k % 2)) + X * (0.0030 * np.sin(q * 2 + k))[:, None], 0.0040, 4, X, ref=K.CORD)
    for f_ in (0.296, 0.366):
        for k in range(3):
            q = np.arange(12) / 12 * math.tau
            K.closed_tube(bag, 'corde', np.array(p(0, f_ + 0.0075 * k, 0.0240)) + np.cos(q)[:, None] * X * 0.0255 + np.sin(q)[:, None] * HA * 0.0350 - HA * 0.0, 0.0038, 4, AV, ref=K.CORD)
    e.add('arbalete', bag, 'cordes', 70)
    bag = L.Kitbag()
    # la défense de morse, serrée dans une douille de bronze
    d_ = L.spline([(0, -0.004, -0.012), (0, -0.002, 0.020), (0, 0.000, 0.060), (0, -0.006, 0.100), (0, -0.022, 0.136), (0, -0.036, 0.154)], 14)
    J.section(bag, 'os_defense', d_, np.interp(np.linspace(0, 1, 14), [0, 0.5, 0.8, 1], [0.0180, 0.0172, 0.0120, 0.0010]), np.interp(np.linspace(0, 1, 14), [0, 0.5, 0.8, 1], [0.0205, 0.0200, 0.0135, 0.0010]), Y, 12)
    e.add('arbalete', bag, 'defense', 60)
    bag = L.Kitbag()
    O.lathe(bag, 'metal_bronze', (0, -0.003, -0.0060), Z, [(0.0230, 0.0), (0.0260, 0.0020), (0.0260, 0.0070), (0.0215, 0.0110), (0.0205, 0.0180)], 14, X)
    for f_, w in ((0.592, 0.0215), (-0.128, 0.0215)):
        q = np.linspace(-0.011, 0.011, 5)
        J.section(bag, 'metal_bronze', [p(0, f_ + d, float(mid(f_ + d))) for d in q], np.array([float(wide(f_ + d)) for d in q]) + np.array([0.0004, 0.0034, 0.0022, 0.0034, 0.0004]), np.array([float(tall(f_ + d)) for d in q]) + np.array([0.0004, 0.0034, 0.0022, 0.0034, 0.0004]), HA, 14, power=3.0)
    anneau(bag, 'metal_bronze', p(0, 0.628, 0.0300), X, 0.0170, 0.0040, 14, 6)
    det = L.spline([p(0, 0.206, 0.0060), p(0, 0.180, -0.0030), p(0, 0.120, -0.0090), p(0, 0.074, -0.0240), p(0, 0.058, -0.0520), p(0, 0.072, -0.0660)], 12)
    J.section(bag, 'metal_bronze', det, 0.0058, 0.0038, HA, 6)
    noix(bag, 'metal_bronze')
    # le petit harpon : hampe d'os, fer de bronze à deux barbes, un œil pour la ligne
    O.lathe(bag, 'os_hampe', p(0, 0.212, 0.0710), AV, [(0.0050, 0.0), (0.0072, 0.0030), (0.0078, 0.2000), (0.0066, 0.3850)], 8, HA)
    fer_ = np.array([(0.575, 0.0070), (0.612, 0.0080), (0.606, 0.0250), (0.650, 0.0150), (0.706, 0.0)])
    fer_ = np.vstack([fer_, (fer_ * [1, -1])[::-1][1:]])
    tole(bag, 'metal_bronze', fer_, lambda u, v: np.minimum(0.0078 - 0.0040 * np.clip(np.abs(v) / 0.025, 0, 1), 0.0006 + 0.6 * bord(np.stack([u, v], 1), fer_)), p(0, 0, 0.0710), (AV, X, HA), (), 0.0120, 0.0080)
    O.lathe(bag, 'metal_bronze', p(0, 0.566, 0.0710), AV, [(0.0074, 0.0), (0.0100, 0.0015), (0.0100, 0.0110), (0.0078, 0.0140)], 10, HA)
    e.add('arbalete', bag, 'bronze', 32)
    balanes(e, 'arbalete', [(p(-0.0190 - 0.002 * (k % 2), -0.040 - 0.014 * k, 0.018 + 0.006 * (k % 3)), (-1, 0, 0), 0.0045 + 0.0012 * (k % 3)) for k in range(4)])

    grave = De.Dessin(0.80, 0.12, -0.16, -0.06)
    b_ = De.curve([(0.0, 0.05), (0.18, 0.26), (0.50, 0.34), (0.95, 0.27), (1.30, 0.10), (1.52, 0.06), (1.70, 0.24), (1.80, 0.34), (1.78, 0.12), (1.88, -0.12), (1.66, -0.02), (1.48, -0.05), (1.20, -0.14), (0.80, -0.24), (0.40, -0.24), (0.10, -0.12)], 160, True)
    grave.stroke((b_ * [-1, 1]) * 0.062 + [0.2150, 0.0270], 0.0017, 1, True).disk(0.2150 - 0.44 * 0.062, 0.0300, 0.0018)
    for k in np.linspace(0.12, 0.95, 7):
        grave.stroke(np.array([(-k, -0.10), (-k - 0.12, -0.21)]) * 0.062 + [0.2150, 0.0270], 0.0011)
    for k in range(3):
        q = np.linspace(-0.130, 0.060, 160)
        grave.stroke(np.stack([q, -0.0200 + 0.0100 * k + 0.0030 * np.sin(q * 190 + k * 1.3) + np.interp(q, [-0.13, 0.06], [0.0, 0.026])], 1), np.interp(q, [-0.13, -0.11, 0.03, 0.06], [0.0003, 0.0015, 0.0015, 0.0003]))
    for f0 in (0.425, 0.455):                                               # deux barques
        grave.stroke([(f0 - 0.0110, 0.0300), (f0 - 0.0070, 0.0240), (f0 + 0.0070, 0.0240), (f0 + 0.0110, 0.0300), (f0 - 0.0110, 0.0300)], 0.0013).stroke([(f0, 0.0300), (f0, 0.0460), (f0 + 0.0080, 0.0360), (f0, 0.0340)], 0.0012)
    grave.stroke(np.stack([np.linspace(0.405, 0.480, 60), 0.0190 + 0.0016 * np.sin(np.linspace(0, 40, 60))], 1), 0.0012)

    def machoire(t):
        f_, h_, cote = flanc(t)
        c, h = os_(t, (142, 116, 82), (226, 212, 180), 51, axis=1, pores=1.0)
        c = L.mix(c, (110, 86, 58), L.step(0.560, 0.610, f_) * 0.3)
        return graver(t, c, h, grave.read(f_, h_) * cote, (38, 32, 32), 0.0005, 0.90)

    def fanon(t):
        c, h = corne(t, (20, 18, 20), (52, 44, 40), (104, 88, 70), 52, axis=0)
        n = strie(t, 14, 900, 900, 53)
        return c * (1 + 0.20 * n)[:, None], h + 0.0002 * n

    e.recipes = {'os_machoire': machoire, 'corne_fanon': fanon, 'metal_bronze': lambda t: vert(t, seed=54, amount=0.40), 'os_defense': lambda t: os_(t, (176, 152, 116), (240, 230, 206), 55, pores=0.2), 'os_hampe': lambda t: os_(t, seed=56, axis=1)}
    e.cord('corde', (88, 72, 48), (186, 162, 120))
    e.fine = {'corne_fanon': 0.8}


CHOIX = {'numero': 61, 'element': "L'arbalète", 'choix': {
    1: {'titre': 'Le loup de proue', 'texte': "Un fût de frêne tressé d'argent, un arc d'acier corroyé, une tête de loup sous la pointe du carreau.", 'fait': proue},
    2: {'titre': "L'arbalète aux pompons", 'texte': "Du noyer incrusté d'os gravé, un arc bleui à rinceaux d'or, un étrier, deux pompons de laine rouge.", 'fait': pompons},
    3: {'titre': "L'arbalète des baleiniers", 'texte': "Une mâchoire de baleine, un arc de fanons lié de cordage, un petit harpon et sa ligne lovée.", 'fait': baleiniers}}}

VUES = {'pose': 'crosse', 'jeu': 'crossbow', 'corde': 'crossbow', 'haut': 700, 'tour': [46, 0, 0], 'autre': [14, 34, 0], 'marge': 1.06,
        'pres': [(p(0, 0.02, 0.01), 0.170, [12, 28, 0]), (p(0, 0.560, 0.03), 0.170, [28, -42, 0]), (p(0, 0.340, 0.02), 0.200, [-14, -22, 0])],
        'main': {'main': 'crossbow', 'armure': 1, 'qui': 1, 'cap': -50, 'look': [0.0, 1.05, -0.2], 'half': 0.80}}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
