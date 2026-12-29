"""63. Le luth : le luth au dragon, le luth de la guilde, la barque chantante.
python e63_luth.py <dossier> [choix] [brouillon]   (la table regarde vers +y ; le manche est serré à l'origine, la caisse
va vers -z, le chevillier vers +z)"""
from forge import *  # noqa: F401,F403

TABLE = 0.020           # la hauteur (y) de la table d'harmonie
SILLET, CHEVALET = 0.094, -0.840


def coque(bag, mat, prof, ribs, bomb=0.85, y0=TABLE - 0.002):
    """Le fond d'une caisse, fermé par un dessus plat caché sous la table : prof = [(z, demi-largeur, profondeur)…]."""
    b = np.linspace(0, math.pi, ribs + 1)
    rows = []
    for z, w, d in prof:
        back = np.stack([w * np.cos(b), y0 - d * np.sin(b) ** bomb, 0 * b + z], 1)
        rows.append(np.concatenate([back, [[-w * 0.4, y0, z], [w * 0.4, y0, z]]]))
    P_ = np.array(rows)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P_[:, ribs // 2], axis=0), axis=1))])
    bag.grid(mat, P_, s, np.linspace(0, 1, P_.shape[1] + 1) * 0.5, closed=True, caps=True)


def contour(prof, n=90):
    """Le bord de la table, lisse : (x, z) d'un côté puis de l'autre."""
    P_ = np.array([(w, z) for z, w, _ in prof])
    a = De.curve(P_, n)
    return np.vstack([a, (a * [-1, 1])[::-1]])


def table(bag, mat, bord_, high=0.0045):
    """La table : une plaque mince à bord franc."""
    tole(bag, mat, bord_, lambda x, z: 0 * x + high / 2, (0, TABLE, 0), (X, Z, Y), (), 0.050, 0.018)


def manche(bag, mat, z0, z1, w0, w1, d0, d1, y1=TABLE + 0.0005, n=8):
    """Le manche : dessus plat, dos rond."""
    rows = []
    for z in np.linspace(z0, z1, n):
        k = (z - z0) / (z1 - z0)
        w, d = w0 + (w1 - w0) * k, d0 + (d1 - d0) * k
        q = np.linspace(0, math.pi, 9)
        rows.append([(w * math.cos(a), y1 - 0.004 - d * math.sin(a), z) for a in q] + [(-w, y1, z), (w, y1, z)])
    P_ = np.array(rows)
    bag.grid(mat, P_, np.linspace(0, abs(z1 - z0), n), np.linspace(0, 0.14, P_.shape[1] + 1), closed=True, caps=True)


def cordes(bag, mat, xs, spread=1.75, y0=0.0300, y1=0.0370, r=0.0011):
    for x in xs:
        L.tube(bag, mat, [(x, y0, SILLET), (x * spread, y1, CHEVALET)], r, 4, caps=False)


def cheville(bag, mat, at, way, long=0.046, r=0.0062, flat=0.40):
    """Cheville : une tige, une tête plate qu'on tourne."""
    O.lathe(bag, mat, at, way, [(r * 0.62, 0.0), (r * 0.55, long * 0.42), (r * 1.25, long * 0.56), (r * 1.60, long * 0.80), (r * 1.15, long * 0.96), (0.0004, long)], 8, Y,
            wobble=lambda t, j: 1 / np.sqrt(np.cos(t) ** 2 + (np.sin(t) / (flat if j >= 2 else 1.0)) ** 2))


def au_bord(t, bord_):
    """(chemin le long du bord, distance au bord) pour les points de la table."""
    P_ = np.stack([t.P[:, 0], 0 * t.P[:, 0], t.P[:, 2]], 1).astype(F)
    line = np.vstack([bord_, bord_[:1]])
    d, s = L.seg_dist(P_, np.stack([line[:, 0], 0 * line[:, 0], line[:, 1]], 1))
    return s, d


def dragon(e):
    """Une caisse creusée d'un seul bloc de bouleau, une tresse brûlée sur tout le bord, un dragon au bout du manche."""
    prof = [(-0.372, 0.026, 0.030), (-0.400, 0.036, 0.044), (-0.450, 0.070, 0.058), (-0.520, 0.116, 0.066), (-0.610, 0.156, 0.070), (-0.710, 0.184, 0.072), (-0.800, 0.194, 0.072), (-0.880, 0.182, 0.071), (-0.945, 0.144, 0.068), (-0.985, 0.086, 0.060), (-1.000, 0.030, 0.040)]
    bord_ = contour(prof)
    bag = L.Kitbag()
    coque(bag, 'bois_caisse', prof, 12, 0.36)
    e.add('luth', bag, 'caisse', 46)
    bag = L.Kitbag()
    table(bag, 'bois_table', bord_)
    e.add('luth', bag, 'table', 40)
    bag = L.Kitbag()
    manche(bag, 'bois_manche', 0.100, -0.430, 0.0250, 0.0300, 0.0250, 0.0330)
    # le chevillier : une boîte droite, puis le cou du dragon
    J.section(bag, 'bois_manche', [(0, 0.0060, 0.086), (0, 0.0030, 0.120), (0, -0.0040, 0.162)], np.array([0.0245, 0.0232, 0.0205]), np.array([0.0180, 0.0185, 0.0195]), Y, 10, power=4.0)
    e.add('luth', bag, 'manche', 46)
    # le cou part du chevillier, monte et se retourne ; la tête regarde derrière le joueur
    k = 1.28
    o, fwd = np.array([0, -0.0860, 0.2160]), L.unit(np.array([0, -0.90, -0.44]))
    up = L.unit(np.array([0, -0.44, 0.90]))
    g = volume((-0.036, -0.196, 0.122), (0.036, 0.026, 0.268), 0.0016)
    g.path([(0, -0.0040, 0.146), (0, -0.0100, 0.176), (0, -0.0300, 0.2060), (0, -0.0580, 0.2180), tuple(o)], [0.0190, 0.0200, 0.0205, 0.0205, 0.0200], 0.004, 30, flat=((1.0, 0, 0), 0.88))
    at = drake(g, o, fwd, X, up, k)
    for y, z, ny, nz, r in ((0.0085, 0.1800, 0.55, 0.83, 0.0078), (-0.0080, 0.2120, 0.35, 0.94, 0.0088), (-0.0340, 0.2330, -0.10, 0.99, 0.0092), (-0.0610, 0.2420, -0.35, 0.94, 0.0088)):   # la crinière : des mèches qui s'enroulent
        n_, t_ = np.array([0, ny, nz]), np.array([0, nz, -ny])
        c = np.array([0, y, z])
        g.path([tuple(c - t_ * 0.010 - n_ * 0.004), tuple(c + t_ * 0.002 + n_ * 0.007), tuple(c + t_ * 0.012 + n_ * 0.008), tuple(c + t_ * 0.017 + n_ * 0.002), tuple(c + t_ * 0.011 - n_ * 0.001)], [r * 0.62, r * 0.60, r * 0.50, r * 0.38, r * 0.26], 0.0012, 30, flat=((1.0, 0, 0), 0.80))
    e.put('luth', g.object('dragon', 'bois_dragon', 2100))
    bag = L.Kitbag()
    for s in (-1, 1):
        K.dome(bag, 'metal_argent', at(0.0122, s * 0.0148, 0.0076), X * s, 0.0038 * k, 0.55, 9, 2)
        for f_, h_, w_, l_ in ((0.0490, -0.0010, -1, 0.0078), (0.0405, -0.0052, -1, 0.0054), (0.0335, -0.0062, -1, 0.0050), (0.0440, -0.0150, 1, 0.0066), (0.0355, -0.0150, 1, 0.0050), (0.0275, -0.0140, 1, 0.0044)):
            pique(bag, 'os_dent', at(f_, s * 0.0056, h_), up * w_, 0.0017 * k, l_ * k, 5, X, 0.62, 0.5)
    for j in range(4):
        cheville(bag, 'os_cheville', (0.0190 * (1 if j % 2 else -1), 0.0040 - 0.0030 * j, 0.108 + 0.0135 * j), X * (1 if j % 2 else -1))
    J.section(bag, 'os_sillet', [(-0.0250, TABLE + 0.0060, SILLET), (0.0250, TABLE + 0.0060, SILLET)], 0.0030, 0.0050, Y, 6, power=3)
    e.add('luth', bag, 'os', 46)
    bag = L.Kitbag()
    # le chevalet : un petit pont ajouré, posé sur la table
    pont = np.array([(-0.062, 0.0), (-0.050, 0.0), (-0.036, 0.0080), (-0.018, 0.0080), (-0.008, 0.0), (0.008, 0.0), (0.018, 0.0080), (0.036, 0.0080), (0.050, 0.0), (0.062, 0.0), (0.052, 0.0130), (0.036, 0.0180), (-0.036, 0.0180), (-0.052, 0.0130)])
    tole(bag, 'bois_pont', pont, lambda x, y: 0.0050 - 0.0016 * np.clip(y / 0.018, 0, 1), (0, TABLE + 0.0010, CHEVALET), (X, Y, Z), (), 0.020, 0.010)
    J.section(bag, 'bois_pont', [(0, TABLE + 0.0040, -0.930), (0, TABLE + 0.0070, -0.965), (0, TABLE - 0.0040, -1.002)], np.array([0.0300, 0.0200, 0.0110]), np.array([0.0045, 0.0050, 0.0050]), Y, 8, power=3)
    e.add('luth', bag, 'pont', 40)
    bag = L.Kitbag()
    xs = np.linspace(-0.0150, 0.0150, 4)
    cordes(bag, 'boyau', xs, 1.95)
    for j, x in enumerate(xs):
        L.tube(bag, 'boyau', [(x * 1.95, 0.0370, CHEVALET), (x * 1.2, TABLE + 0.0090, -0.936)], 0.0011, 4, caps=False)
        L.tube(bag, 'boyau', [(x, 0.0300, SILLET), (x * 0.8, 0.0190 - 0.0030 * j, 0.108 + 0.0135 * j)], 0.0011, 4, caps=False)
    e.add('luth', bag, 'cordes', 60)

    long = float(L.arc_length(np.vstack([bord_, bord_[:1]]))[-1])
    n = int(round(long / 0.0185))
    tresse = De.Dessin(long + 0.06, 0.040, -0.03, -0.020, 0.0003)
    tresse.knot([q + [long / 2, 0] for q in De.plait(long, 0.0210, n, 2, 2)], 0.0036, 0.0011)
    ouies = De.Dessin(0.40, 0.40, -0.20, -0.86)
    for s in (-1, 1):
        a = De.arc(s * 0.030, -0.640, 0.062, 60 if s > 0 else 240, -60 if s > 0 else 120, 40)
        b = De.arc(s * 0.012, -0.640, 0.0635, -47 if s > 0 else 133, 47 if s > 0 else 227, 40)
        ouies.area(np.vstack([a, b]))
        for z in (-0.708, -0.572):
            ouies.disk(s * 0.046, z, 0.0052)
    cerne = De.Dessin(0.40, 0.40, -0.20, -0.86)
    for s in (-1, 1):
        a = De.arc(s * 0.030, -0.640, 0.0675, 64 if s > 0 else 244, -64 if s > 0 else 116, 40)
        b = De.arc(s * 0.012, -0.640, 0.0580, -52 if s > 0 else 128, 52 if s > 0 else 232, 40)
        cerne.stroke(np.vstack([a, b]), 0.0016, 1, True)
    mot = De.Dessin(0.40, 0.05, -0.20, -0.025)
    for q in De.runes('chante.la.brume', 0.0170, 0, 0, 0.60):
        mot.stroke(q, 0.0022)

    def table_(t):
        c, h = epicea(t, (156, 116, 72), (206, 170, 118), 3)
        s, d = au_bord(t, bord_)
        champ = L.step(0.0290, 0.0282, d) * L.step(0.0030, 0.0036, d)
        c = L.mix(c, (58, 38, 26), champ * 0.90)
        c = L.mix(c, (212, 178, 126), tresse.read(s, d - 0.0160) * champ * 0.95)
        x, z = t.P[:, 0], t.P[:, 2]
        trou = ouies.read(x, z)
        c = L.mix(c, (72, 44, 28), cerne.read(x, z) * 0.85)
        use = np.exp(-(((x - 0.045) / 0.05) ** 2 + ((z + 0.735) / 0.045) ** 2)) * np.clip(0.4 + 0.6 * bruit(t, 26, 3, 4), 0, 1)
        c = L.mix(c, (150, 112, 70), use * 0.6)
        return L.mix(c, (18, 14, 14), trou * 0.96), h - 0.0010 * trou - 0.0004 * champ

    # le dos : un médaillon brûlé, un nœud tressé dans un cercle de points
    dos = De.Dessin(0.32, 0.42, -0.16, -0.94, 0.0003)
    centre = np.array([0.0, -0.745])
    dos.knot([q + centre for q in De.plait(0.150, 0.150, 5, 5, 3)], 0.0088, 0.0026)
    dos.stroke(De.arc(0, centre[1], 0.1020, 0, 360, 80), 0.0030, 1, True).stroke(De.arc(0, centre[1], 0.1180, 0, 360, 80), 0.0030, 1, True)
    for j in range(36):
        a_ = math.tau * j / 36
        dos.disk(0.110 * math.cos(a_), centre[1] + 0.110 * math.sin(a_), 0.0026)

    def caisse_(t):
        c, h = frene(t, (128, 92, 58), (172, 132, 88), 5, rings=230, crack=0.25)
        d1, d2, _ = L.pmap(lambda p: L.cells(p, 44, 55), t.P * np.array([1, 1, 0.45], F))   # les coups de gouge
        ga = d2 - d1
        c = L.mix(c, (206, 168, 118), L.step(0.12, 0.02, ga) * 0.40) * (0.90 + 0.16 * L.step(0.0, 0.5, ga))[:, None]
        under = L.step(-0.45, -0.62, t.N[:, 1])
        m = dos.read(t.P[:, 0], t.P[:, 2]) * under
        rond = L.step(0.1000, 0.0994, np.hypot(t.P[:, 0], t.P[:, 2] - centre[1])) * under
        c = L.mix(c, (70, 46, 30), rond * 0.72)
        c = L.mix(c, L.mix((52, 34, 24), (206, 170, 120), rond), m * 0.94)
        flanc_ = L.step(0.55, 0.75, np.abs(t.N[:, 0]) + np.abs(t.N[:, 2]) * 0.5) * (t.N[:, 1] > -0.7)
        m = mot.read((t.P[:, 2] + 0.700) * np.where(t.P[:, 0] > 0, -1, 1), t.P[:, 1] + 0.014) * flanc_
        return graver(t, c, h, m, (50, 32, 22), 0.0006, 0.9)

    def bete(t):
        c, h = sculpte(t, (108, 74, 47), (144, 102, 66), 6)
        a_ = (t.P - o.astype(F)) / k                                          # l'œil cerné, la lèvre, les écailles du cou
        f_, h_, s_ = a_ @ fwd.astype(F), a_ @ up.astype(F), np.abs(t.P[:, 0]) / k
        cou_ = L.step(0.004, -0.004, f_)
        q = np.stack([L.arc_length(np.zeros((2, 3)))[0] + t.P[:, 1] * 0 + np.arctan2(t.P[:, 1] + 0.055, t.P[:, 2] - 0.160) * 0.050, s_ * k], 1)
        ligne = np.floor(q[:, 0] / 0.0105)
        u = (q[:, 1] / 0.0125 + 0.5 * (ligne % 2)) % 1 - 0.5
        v = (q[:, 0] / 0.0105) % 1
        ecaille = np.abs(v - (0.16 + 1.9 * u * u))
        c = L.mix(c, (44, 28, 20), L.step(0.16, 0.05, ecaille) * cou_ * 0.70)
        return c, h

    e.recipes = {'bois_caisse': caisse_, 'bois_table': table_, 'bois_manche': lambda t: frene(t, (88, 60, 40), (142, 102, 68), 7, rings=230, crack=0.2, wax=0.4), 'bois_dragon': bete, 'bois_pont': lambda t: frene(t, (52, 36, 28), (100, 72, 52), 8, axis=0),
                 'metal_argent': lambda t: poli(t, *ARGENT, 9, (44, 44, 50), 0.3), 'os_dent': lambda t: os_(t, seed=10), 'os_cheville': lambda t: os_(t, seed=11, axis=0), 'os_sillet': lambda t: os_(t, seed=12, axis=0), 'boyau': lambda t: (np.tile(np.array([(226, 212, 176)], F), (len(t.P), 1)), np.zeros(len(t.P), F))}
    e.fine = {'bois_table': 1.0, 'bois_caisse': 0.62, 'bois_dragon': 1.2, 'boyau': 0.5}


def guilde(e):
    """Un dos à treize côtes claires et sombres, une rosace de cathédrale, un chevillier renversé, un ruban de soie rouge."""
    prof = [(-0.372, 0.030, 0.028), (-0.400, 0.044, 0.044), (-0.460, 0.078, 0.074), (-0.540, 0.120, 0.104), (-0.630, 0.160, 0.130), (-0.720, 0.188, 0.144), (-0.800, 0.200, 0.148), (-0.870, 0.196, 0.142), (-0.930, 0.170, 0.122), (-0.975, 0.122, 0.090), (-1.000, 0.064, 0.050), (-1.008, 0.024, 0.020)]
    bord_ = contour(prof)
    ribs = 13
    bag = L.Kitbag()
    coque(bag, 'bois_cotes', prof, ribs, 0.88)
    e.add('luth', bag, 'caisse', 11)
    bag = L.Kitbag()
    table(bag, 'bois_table', bord_)
    e.add('luth', bag, 'table', 40)
    bag = L.Kitbag()
    line = np.stack([bord_[:, 0] * 1.004, 0 * bord_[:, 0] + TABLE, bord_[:, 1]], 1)[::3]
    K.closed_tube(bag, 'bois_filet', line, 0.0042, 5, Y)
    e.add('luth', bag, 'filet', 60)
    bag = L.Kitbag()
    manche(bag, 'bois_manche', 0.100, -0.430, 0.0245, 0.0310, 0.0240, 0.0330)
    J.section(bag, 'bois_touche', [(0, TABLE + 0.0022, 0.092), (0, TABLE + 0.0022, -0.160), (0, TABLE + 0.0024, -0.430)], np.array([0.0232, 0.0262, 0.0296]), 0.0024, Y, 8, power=6)
    # le chevillier : une boîte qui part vers l'arrière, terminée par un écu
    d = L.unit(np.array([0, -0.94, 0.34]))
    n_ = np.array([0, 0.34, 0.94])
    o = np.array([0, 0.0100, 0.0980])
    J.section(bag, 'bois_manche', [tuple(o - d * 0.012), tuple(o + d * 0.050), tuple(o + d * 0.150), tuple(o + d * 0.156)], np.array([0.0242, 0.0235, 0.0200, 0.0180]), np.array([0.0125, 0.0120, 0.0100, 0.0080]), n_, 10, power=5)
    e.add('luth', bag, 'manche', 40)
    bag = L.Kitbag()
    ecu = np.vstack([[(-0.0230, 0.0), (0.0230, 0.0)], De.curve([(0.0230, 0.0), (0.0225, 0.0180), (0.0140, 0.0340), (0.0, 0.0440)], 10)[1:], De.curve([(0.0, 0.0440), (-0.0140, 0.0340), (-0.0225, 0.0180), (-0.0230, 0.0)], 10)[1:-1]])
    tole(bag, 'metal_ecu', ecu, lambda x, y: 0 * x + 0.0032, tuple(o + d * 0.150), (X, d, n_), (), 0.014, 0.008)
    J.section(bag, 'os_sillet', [(-0.0245, TABLE + 0.0064, SILLET), (0.0245, TABLE + 0.0064, SILLET)], 0.0030, 0.0052, Y, 6, power=3)
    for j in range(10):
        s = 1 if j % 2 else -1
        cheville(bag, 'bois_cheville', tuple(o + d * (0.018 + 0.0125 * j) + X * s * 0.0190), X * s, 0.0440, 0.0056)
    for j in range(9):                                                      # les frettes de boyau
        z = 0.094 - 0.934 * (1 - 0.5 ** ((j + 1) / 12))
        w = float(np.interp(z, [-0.430, -0.160, 0.092], [0.0300, 0.0266, 0.0236]))
        L.tube(bag, 'boyau', [(-w, TABLE + 0.0036, z), (0, TABLE + 0.0052, z), (w, TABLE + 0.0036, z)], 0.0011, 4)
    e.add('luth', bag, 'garniture', 40)
    bag = L.Kitbag()
    pont = np.vstack([De.curve([(-0.0880, 0.0090), (-0.0820, 0.0020), (-0.0720, 0.0060), (-0.0600, -0.0040), (-0.0460, -0.0075)], 14), De.curve([(0.0460, -0.0075), (0.0600, -0.0040), (0.0720, 0.0060), (0.0820, 0.0020), (0.0880, 0.0090)], 14), De.curve([(0.0880, 0.0090), (0.0740, 0.0130), (0.0600, 0.0075), (0.0460, 0.0075)], 8)[1:], De.curve([(-0.0460, 0.0075), (-0.0600, 0.0075), (-0.0740, 0.0130), (-0.0880, 0.0090)], 8)[:-1]])
    tole(bag, 'bois_touche', pont, lambda x, y: np.where(np.abs(x) < 0.050, 0.0080, 0.0026), (0, TABLE + 0.0040, CHEVALET), (X, -Z, Y), (), 0.016, 0.0065)
    e.add('luth', bag, 'pont', 40)
    bag = L.Kitbag()
    xs = np.concatenate([[c - 0.0014, c + 0.0014] for c in np.linspace(-0.0180, 0.0180, 5)])
    cordes(bag, 'boyau', xs, 2.15, 0.0310, 0.0330, 0.0009)
    for j, x in enumerate(xs):
        L.tube(bag, 'boyau', [(x, 0.0310, SILLET), tuple(o + d * (0.018 + 0.0125 * j) + n_ * 0.0140 + X * (0.013 if j % 2 else -0.013))], 0.0009, 3, caps=False)
    e.add('luth', bag, 'cordes', 60)
    # le ruban noué au bas du manche : un nœud, deux boucles, deux pans
    bag = L.Kitbag()

    def pan(pts, wide, name='soie_ruban'):
        P_ = L.spline(pts, 12)
        t_ = np.linspace(0, 1, 12)
        T_ = L.unit(np.gradient(P_, axis=0))
        b_ = L.unit(np.cross(T_, L.unit(np.stack([0.35 * np.sin(t_ * 5), 1 + 0 * t_, 0.25 * np.cos(t_ * 4)], 1))))
        w = np.interp(t_, [0, 0.12, 0.5, 1.0], [0.35, 0.9, 1.0, 1.05]) * wide
        n2 = np.cross(b_, T_) * 0.0009
        G = np.stack([P_ - b_ * w[:, None], P_ - b_ * w[:, None] * 0.35 + n2 * 2.2, P_ + b_ * w[:, None] * 0.35 - n2 * 2.2, P_ + b_ * w[:, None]], 1)
        full = np.concatenate([G + n2[:, None], (G - n2[:, None])[:, ::-1]], 1)
        bag.grid(name, full, L.arc_length(P_), np.concatenate([np.linspace(-1, 1, 4), np.linspace(1, -1, 4), [-1]]) * wide, closed=True, caps=True)
    q = np.array([0.0330, 0.0060, -0.3560])
    pan([tuple(q), (0.0640, 0.0300, -0.3280), (0.1000, 0.0320, -0.3300), (0.0960, 0.0140, -0.3560), (0.0600, 0.0050, -0.3640), tuple(q + [0.002, -0.004, -0.004])], 0.0130)
    pan([tuple(q), (0.0560, 0.0340, -0.3860), (0.0860, 0.0420, -0.4100), (0.0960, 0.0220, -0.4040), (0.0660, 0.0060, -0.3740), tuple(q + [0.002, -0.004, 0.004])], 0.0130)
    pan([tuple(q), (0.0520, -0.0100, -0.3380), (0.0600, -0.0420, -0.3160), (0.0820, -0.0700, -0.3220), (0.0860, -0.1080, -0.3000)], 0.0120)
    pan([tuple(q), (0.0560, -0.0180, -0.3700), (0.0540, -0.0560, -0.3860), (0.0720, -0.0900, -0.3780), (0.0660, -0.1320, -0.3960)], 0.0120)
    K.ball(bag, 'soie_noeud', q + [0.004, 0.004, 0], 0.0115, X, 6, 8)
    a = np.arange(16) / 16 * math.tau
    for dz in (-0.0055, 0.0, 0.0055):
        K.closed_tube(bag, 'soie_noeud', np.stack([np.cos(a) * 0.0325, 0.0010 + np.sin(a) * np.where(np.sin(a) > 0, 0.0265, 0.0325), 0 * a - 0.3560 + dz], 1), 0.0036, 5, Z)
    e.add('luth', bag, 'ruban', 70)

    # la rosace : un anneau de douze lancettes, six rosaces, une étoile
    ROSE = (0.0, -0.640)
    ro = De.Dessin(0.18, 0.18, -0.09, -0.09)
    for k in range(12):
        a_ = math.tau * k / 12
        c = np.array([math.cos(a_), math.sin(a_)])
        ro.stroke(De.arc(*(c * 0.0505), 0.0098, 0, 360, 28), 0.0022, 1, True)
        ro.stroke(np.array([c * 0.0400, c * 0.0300]), 0.0018)
    for k in range(6):
        a_ = math.tau * (k + 0.5) / 6
        c = np.array([math.cos(a_), math.sin(a_)])
        ro.stroke(De.arc(*(c * 0.0255), 0.0128, 0, 360, 34), 0.0021, 1, True)
        for b in range(3):
            w = a_ + math.tau * b / 3
            ro.stroke(De.arc(*(c * 0.0255 + np.array([math.cos(w), math.sin(w)]) * 0.0062), 0.0052, 0, 360, 20), 0.0013, 1, True)
    for k in range(6):
        a_ = math.tau * k / 6
        ro.stroke(np.array([(0, 0), (math.cos(a_) * 0.0135, math.sin(a_) * 0.0135)]), 0.0020)
    ro.stroke(De.arc(0, 0, 0.0130, 0, 360, 30), 0.0016, 1, True).disk(0, 0, 0.0042)
    ro.stroke(De.arc(0, 0, 0.0400, 0, 360, 60), 0.0020, 1, True)

    def cotes(t):
        x, y = t.P[:, 0], TABLE - 0.002 - t.P[:, 1]
        zz = np.array([p_[0] for p_ in prof])[::-1]
        w = np.interp(t.P[:, 2], zz, [p_[1] for p_ in prof][::-1])
        dd = np.interp(t.P[:, 2], zz, [p_[2] for p_ in prof][::-1])
        a = np.arctan2(np.clip(y / np.maximum(dd, 1e-3), 0, 1) ** (1 / 0.88), x / np.maximum(w, 1e-3)) / math.pi * ribs
        k = np.floor(np.clip(a, 0, ribs - 1e-3))
        c, h = frene(t, (72, 42, 26), (118, 74, 46), 21, rings=230, crack=0.1)
        c2, _ = frene(t, (170, 126, 78), (208, 164, 110), 22, rings=230, crack=0.1)
        c = L.mix(c, c2, (k % 2) * 1.0)
        c = c * (1 + 0.07 * np.sin(k * 7.3))[:, None]
        return L.mix(c, (238, 226, 200), L.step(0.045, 0.030, np.abs(a - np.round(a))) * 0.9), h

    def table_(t):
        c, h = epicea(t, (178, 122, 66), (222, 172, 106), 23, pace=0.0018)
        x, z = t.P[:, 0] - ROSE[0], t.P[:, 2] - ROSE[1]
        r = np.hypot(x, z)
        dent = ro.read(x, z)
        trou = L.step(0.0605, 0.0598, r)
        c = L.mix(c, L.mix((20, 14, 14), (214, 172, 112), dent), trou)
        for r0, w in ((0.0630, 0.0012), (0.0695, 0.0012)):
            c = L.mix(c, (46, 26, 18), L.step(w, w * 0.5, np.abs(r - r0)) * 0.9)
        damier = L.step(0.0026, 0.0020, np.abs(r - 0.0662))
        a = np.arctan2(z, x)
        c = L.mix(c, np.where((np.floor(a / math.tau * 48) % 2 > 0)[:, None], np.array((232, 220, 194), F), np.array((60, 26, 22), F)), damier)
        s, d_ = au_bord(t, bord_)
        c = L.mix(c, (70, 38, 24), L.step(0.0013, 0.0007, np.abs(d_ - 0.0090)) * 0.85)
        use = np.exp(-(((x - 0.050) / 0.05) ** 2 + ((z + 0.085) / 0.045) ** 2)) * np.clip(0.4 + 0.6 * bruit(t, 26, 3, 24), 0, 1)
        return L.mix(c, (166, 118, 68), use * 0.55), h + 0.0010 * trou * (dent - 1)

    def touche(t):
        c, h = frene(t, (24, 19, 19), (62, 48, 42), 25, rings=120, crack=0.15)
        z = t.P[:, 2]
        for z0 in (0.030, -0.070, -0.160, -0.250, -0.330):
            d_ = np.abs(t.P[:, 0]) / 0.0070 + np.abs(z - z0) / 0.0150
            c = L.mix(c, (232, 220, 192), L.step(1.0, 0.93, d_) * (t.P[:, 1] > TABLE) * 0.95)
        return c, h

    def ecu_(t):
        c, h = poli(t, *LAITON, 26, amount=0.3)
        u, v = t.P[:, 0], (t.P - (o + d * 0.150).astype(F)) @ d.astype(F)
        P_ = np.stack([u, v], 1)
        champ = L.step(0.0030, 0.0036, bord(P_, ecu)) * (np.abs(t.N @ n_.astype(F)) > 0.6)
        c = L.mix(c, (120, 26, 32), champ * 0.95)
        tour_ = L.step(0.0076, 0.0070, np.abs(u)) * L.step(0.0100, 0.0106, v) * L.step(0.0290, 0.0284, v)
        crene = L.step(0.0095, 0.0089, np.abs(u)) * L.step(0.0060, 0.0066, v) * L.step(0.0120, 0.0114, v) * (np.abs(((u / 0.0063 + 0.5) % 1) - 0.5) < 0.32)
        porte = L.step(0.0026, 0.0020, np.abs(u)) * L.step(0.0205, 0.0211, v) * (v < 0.0290)
        return L.mix(c, (240, 200, 116), np.clip(np.maximum(tour_, crene) - porte, 0, 1) * champ), h

    def soie(t):
        c = L.mix((110, 16, 24), (190, 40, 46), np.clip(0.5 + 0.35 * strie(t, 60, 60, 60, 27) + 0.25 * np.sin(t.V * 900), 0, 1))
        return L.mix(c, (226, 176, 96), L.step(0.0100, 0.0106, np.abs(t.V)) * 0.9), 0 * t.S

    damier2 = lambda t: (np.where(((t.S / 0.0100) % 1 > 0.5)[:, None], np.array((226, 206, 166), F), np.array((44, 26, 20), F)), np.zeros(len(t.P), F))
    e.recipes = {'bois_cotes': cotes, 'bois_table': table_, 'bois_filet': damier2, 'bois_manche': lambda t: frene(t, (60, 36, 24), (102, 64, 42), 28, rings=260, crack=0.15), 'bois_touche': touche, 'bois_cheville': lambda t: frene(t, (30, 22, 20), (76, 56, 46), 29, axis=0),
                 'metal_ecu': ecu_, 'os_sillet': lambda t: os_(t, seed=30, axis=0), 'soie_ruban': soie, 'soie_noeud': lambda t: (L.mix((110, 16, 24), (186, 40, 46), np.clip(0.5 + 0.5 * bruit(t, 160, 3, 31), 0, 1)), 0 * t.S), 'boyau': lambda t: (np.tile(np.array([(228, 214, 180)], F), (len(t.P), 1)), np.zeros(len(t.P), F))}
    e.fine = {'bois_table': 1.0, 'bois_cotes': 0.62, 'boyau': 0.5, 'bois_filet': 1.0}


def barque(e):
    """Une petite barque à clins : la peau de phoque est lacée sur le bord, un hublot de bronze chante, une rame fait le manche."""
    z_ = np.array([-0.360, -0.420, -0.500, -0.600, -0.700, -0.790, -0.870, -0.940, -0.990, -1.020])
    w_ = np.array([0.0300, 0.0720, 0.1220, 0.1640, 0.1880, 0.1920, 0.1740, 0.1300, 0.0720, 0.0100])
    d_ = np.array([0.0420, 0.0720, 0.0960, 0.1140, 0.1240, 0.1260, 0.1200, 0.1040, 0.0800, 0.0560])
    prof = list(zip(z_, w_, d_))
    bord_ = contour(prof)
    zs = np.linspace(-0.360, -1.018, 15)
    W, D = (lambda z: pchip(z_[::-1], w_[::-1], z)), (lambda z: pchip(z_[::-1], d_[::-1], z))
    n = 5
    bag = L.Kitbag()
    for s in (-1, 1):                                                       # les clins : chaque bordage recouvre le suivant
        for k in range(n):
            a0, a1 = math.pi / 2 * k / n, math.pi / 2 * (k + 1.18) / n
            rows = []
            for z in zs:
                w, d = float(W(z)), float(D(z))
                f = lambda a, r: (s * (w * math.cos(a) ** 0.92 + r * math.cos(a)) if a < math.pi / 2 else -s * 0.004, TABLE - 0.001 - (d * math.sin(min(a, math.pi / 2)) ** 1.05 + r * math.sin(a)), z)
                rows.append([f(a0, 0.0010), f((a0 + a1) / 2, 0.0056), f(a1, 0.0096), f(a1, 0.0010), f(a0, -0.0030)])
            bag.grid('bois_clin_%d' % (0 if k == 0 else 1 + k % 2), np.array(rows), np.abs(zs - zs[0]), np.array([0, 0.030, 0.060, 0.066, 0.120, 0.124]), closed=True, caps=True)
    e.add('luth', bag, 'clins', 34)
    bag = L.Kitbag()
    # la quille et l'étrave, qui remonte et s'enroule
    q = L.spline([(0, -0.0320, -0.372), (0, -0.0640, -0.450), (0, -0.1040, -0.620), (0, -0.1160, -0.780), (0, -0.0960, -0.920), (0, -0.0500, -0.995), (0, 0.0050, -1.030), (0, 0.0500, -1.036), (0, 0.0760, -1.018), (0, 0.0740, -0.996), (0, 0.0580, -0.994)], 30)
    J.section(bag, 'bois_quille', q, np.interp(np.linspace(0, 1, 30), [0, 0.5, 0.85, 1], [0.0085, 0.0095, 0.0085, 0.0050]), np.interp(np.linspace(0, 1, 30), [0, 0.5, 0.85, 1], [0.0090, 0.0125, 0.0100, 0.0050]), X, 8, power=3)
    e.add('luth', bag, 'quille', 40)
    bag = L.Kitbag()
    table(bag, 'cuir_peau', bord_, 0.0040)
    e.add('luth', bag, 'peau', 40)
    bag = L.Kitbag()
    line = np.stack([bord_[:, 0] * 1.012, 0 * bord_[:, 0] + TABLE + 0.0005, bord_[:, 1]], 1)[::3]
    K.closed_tube(bag, 'corde', line, 0.0056, 5, Y, ref=K.CORD)
    # le laçage : des points qui passent du bord à la peau
    P_ = np.vstack([bord_, bord_[:1]])
    S = L.arc_length(P_)
    m = 40
    for k in range(m):
        s0 = (k + 0.5) / m * S[-1]
        p0 = np.array([np.interp(s0, S, P_[:, j]) for j in (0, 1)])
        p1 = np.array([np.interp((s0 + 0.013) % S[-1], S, P_[:, j]) for j in (0, 1)])
        if p0[1] > -0.400:
            continue
        inn = np.array([0, -0.70]) - p1
        i1 = p1 + inn / np.linalg.norm(inn) * 0.0260
        L.tube(bag, 'corde', [(p0[0] * 1.02, TABLE - 0.0010, p0[1]), (*(p0 * 0.6 + i1 * 0.4)[:1], TABLE + 0.0068, (p0 * 0.6 + i1 * 0.4)[1]), (i1[0], TABLE + 0.0018, i1[1])], 0.0026, 4, ref=K.CORD)
    e.add('luth', bag, 'lacage', 70)
    bag = L.Kitbag()
    c = np.array([0, TABLE + 0.0016, -0.640])
    O.lathe(bag, 'metal_bronze', c, Y, [(0.0640, 0.0), (0.0640, 0.0040), (0.0600, 0.0068), (0.0520, 0.0068), (0.0480, 0.0044), (0.0480, 0.0004)], 28, X)
    for k in range(8):
        a = math.tau * (k + 0.5) / 8
        rivet(bag, 'metal_bronze', c + np.array([math.cos(a) * 0.0560, 0.0066, math.sin(a) * 0.0560]), Y, 0.0046, 0.6, 7)
    O.lathe(bag, 'fond_trou', c, Y, [(0.0490, 0.0010), (0.0200, 0.0008), (0.0003, 0.0008)], 24, X)
    for s in (-1, 1):                                                       # deux barres devant le trou, comme un hublot
        J.section(bag, 'metal_bronze', [tuple(c + np.array([s * 0.0170, 0.0040, -0.0470])), tuple(c + np.array([s * 0.0170, 0.0040, 0.0470]))], 0.0030, 0.0022, Y, 6)
    bague(bag, 'metal_bronze', -0.3840, [(0.0300, 0.0), (0.0352, 0.0020), (0.0358, 0.0140), (0.0352, 0.0260), (0.0295, 0.0280)], 16, 0.92, y=-0.0060)
    e.add('luth', bag, 'bronze', 34)
    bag = L.Kitbag()
    # la rame : un bras rond, puis la pelle, rejetée en arrière, où passent les chevilles
    L.tube(bag, 'bois_rame', [(0, -0.0050, -0.420), (0, -0.0040, -0.300), (0, -0.0020, -0.120), (0, 0.0, 0.0), (0, 0.0020, 0.070), (0, 0.0030, 0.104)], np.array([0.0290, 0.0275, 0.0248, 0.0232, 0.0226, 0.0240]), 12)
    J.section(bag, 'bois_rame', [(0, 0.0150, 0.098), (0, 0.0150, -0.050), (0, 0.0140, -0.250), (0, 0.0130, -0.420)], np.array([0.0215, 0.0225, 0.0245, 0.0265]), 0.0085, Y, 8, power=5)
    d = L.unit(np.array([0, -0.42, 0.91]))
    n_ = np.array([0, 0.91, 0.42])
    o = np.array([0, 0.0040, 0.0960])
    J.section(bag, 'bois_pelle', [tuple(o + d * a) for a in (-0.010, 0.012, 0.034, 0.080, 0.125, 0.150, 0.156)], np.array([0.0200, 0.0250, 0.0370, 0.0440, 0.0430, 0.0360, 0.0280]), np.array([0.0140, 0.0125, 0.0100, 0.0082, 0.0066, 0.0050, 0.0030]), n_, 10, power=3.4)
    e.add('luth', bag, 'rame', 46)
    bag = L.Kitbag()
    for j in range(4):
        s = 1 if j % 2 else -1
        at = o + d * (0.052 + 0.0230 * j) + X * s * 0.0200 + n_ * 0.006
        O.lathe(bag, 'os_cheville', tuple(at - n_ * 0.022), n_, [(0.0040, 0.0), (0.0040, 0.0180), (0.0034, 0.0260), (0.0062, 0.0290), (0.0062, 0.0340), (0.0030, 0.0370)], 9, X)
        cheville(bag, 'os_cheville', tuple(at - n_ * 0.014), -n_, 0.0360, 0.0058)
    J.section(bag, 'os_sillet', [(-0.0215, TABLE + 0.0064, SILLET), (0.0215, TABLE + 0.0064, SILLET)], 0.0030, 0.0054, Y, 6, power=3)
    queue = np.vstack([De.curve([(0.0100, 0.0), (0.0110, 0.0060), (0.0300, 0.0120), (0.0560, 0.0200), (0.0760, 0.0200)], 14), De.curve([(0.0760, 0.0200), (0.0560, 0.0100), (0.0400, 0.0), (0.0350, -0.0060)], 8)[1:]])
    pont = np.array([(-0.0600, 0.0), (-0.0440, 0.0), (-0.0300, 0.0060), (-0.0140, 0.0060), (-0.0080, 0.0), (0.0080, 0.0), (0.0140, 0.0060), (0.0300, 0.0060), (0.0440, 0.0), (0.0600, 0.0), (0.0720, 0.0130), (0.0440, 0.0140), (0.0360, 0.0170), (0.0060, 0.0170), (0.0, 0.0140), (-0.0060, 0.0170), (-0.0360, 0.0170), (-0.0440, 0.0140), (-0.0720, 0.0130)])
    tole(bag, 'os_pont', pont, lambda x, y: 0.0052 - 0.0018 * np.clip(y / 0.017, 0, 1), (0, TABLE + 0.0010, CHEVALET), (X, Y, Z), (), 0.020, 0.010)
    e.add('luth', bag, 'os', 46)
    bag = L.Kitbag()
    xs = np.linspace(-0.0150, 0.0150, 4)
    cordes(bag, 'boyau', xs, 1.95, 0.0310, 0.0375)
    for j, x in enumerate(xs):
        L.tube(bag, 'boyau', [(x * 1.95, 0.0375, CHEVALET), (x * 0.6, TABLE + 0.0050, -0.990)], 0.0011, 4, caps=False)
        s = 1 if j % 2 else -1
        L.tube(bag, 'boyau', [(x, 0.0310, SILLET), tuple(o + d * (0.052 + 0.0230 * j) + X * s * 0.0200 + n_ * 0.0130)], 0.0011, 4, caps=False)
    for k in range(4):                                                      # la rame est liée à la barque
        a = np.arange(14) / 14 * math.tau
        K.closed_tube(bag, 'corde', np.stack([np.cos(a) * 0.0285, -0.0020 + np.sin(a) * 0.0280, -0.330 - 0.0085 * k + 0.002 * np.sin(a + k)], 1), 0.0044, 4, Z, ref=K.CORD)
    e.add('luth', bag, 'cordes', 60)
    bag = L.Kitbag()
    o2 = np.array([0.0420, -0.0340, 0.1640])
    L.tube(bag, 'corde', L.spline([(0.0220, -0.0120, 0.1000), (0.0360, -0.0160, 0.1300), tuple(o2 + [0, 0.006, -0.0180])], 7), 0.0024, 4, ref=K.CORD)
    flotteur(bag, o2, 0.0190, Z, 5, 0.0018, 4)
    e.add('luth', bag, 'flotteur', 70)
    e.swatches['verre_flotteur'] = VERRE_MARIN()

    def clin(seed, low, high, bleu=0.0):
        def paint(t):
            c, h = frene(t, low, high, seed, rings=210, crack=0.5)
            if bleu:
                use = np.clip(0.88 - 0.9 * np.clip(bruit(t, 36, 3, seed + 5), 0, 1) - 0.5 * t.E, 0, 1)
                c = L.mix(c, L.mix((40, 76, 96), (62, 106, 124), np.clip(0.5 + bruit(t, 9, 3, seed + 6), 0, 1)), use * bleu)
            clou = np.abs(((t.P[:, 2] / 0.0440) % 1) - 0.5) * 0.0440
            k = L.step(0.0042, 0.0034, np.hypot(clou, np.abs(t.V - 0.0500)))
            c = L.mix(c, (150, 116, 64), k * 0.9)
            c = L.mix(c, (54, 64, 58), L.step(-0.04, -0.12, t.P[:, 1]) * np.clip(0.30 + 0.5 * bruit(t, 14, 3, seed + 1), 0, 1) * 0.45)
            c = c * (1 - 0.62 * L.step(0.0240, 0.0110, t.V))[:, None]             # l'ombre sous le bordage du dessus
            return c * (1 - 0.55 * L.step(0.0590, 0.0610, t.V))[:, None], h + 0.0008 * k
        return paint

    def peau(t):
        c, h = cuir(t, (112, 102, 88), (164, 152, 132), 43)
        d1, d2, _ = L.pmap(lambda p: L.cells(p, 30, 46), t.P + 0.006 * np.stack([bruit(t, 40, 2, 47 + j) for j in range(3)], 1).astype(F))
        taille = np.clip(0.36 + 0.5 * bruit(t, 9, 2, 50), 0.05, 0.6)
        c = L.mix(c, (62, 58, 54), L.step(taille, taille - 0.12, d1) * 0.80)          # les taches du phoque, cernées de clair
        c = L.mix(c, (184, 172, 150), L.step(0.07, 0.02, np.abs(d1 - taille - 0.05)) * 0.35)
        poil = strie(t, 700, 700, 60, 51)
        s_, d3 = au_bord(t, bord_)
        return L.mix(c * (1 + 0.10 * poil)[:, None], (74, 62, 52), L.step(0.026, 0.0, d3) * 0.45), h

    def pelle(t):
        c, h = frene(t, (104, 92, 78), (160, 146, 126), 45, rings=240, crack=0.8)
        a = (t.P - o.astype(F)) @ d.astype(F)
        bande = np.maximum(L.step(0.0040, 0.0034, np.abs(a - 0.142)), L.step(0.0100, 0.0094, np.abs(a - 0.124)))
        return L.mix(c, (44, 74, 92), bande * np.clip(0.9 - 0.5 * np.clip(bruit(t, 60, 3, 46), 0, 1), 0, 1)), h

    e.recipes = {'bois_clin_0': clin(41, (96, 84, 70), (152, 136, 114), 0.92), 'bois_clin_1': clin(47, (104, 90, 72), (164, 146, 120)), 'bois_clin_2': clin(57, (74, 62, 50), (124, 106, 86)), 'bois_quille': lambda t: frene(t, (58, 48, 40), (104, 88, 72), 48, rings=210, crack=0.5), 'cuir_peau': peau, 'metal_bronze': lambda t: vert(t, seed=49, amount=0.40),
                 'fond_trou': lambda t: (np.tile(np.array([(16, 18, 20)], F), (len(t.P), 1)), np.zeros(len(t.P), F)), 'bois_rame': lambda t: frene(t, (100, 88, 74), (156, 142, 122), 50, rings=240, crack=0.6, wax=0.3), 'bois_pelle': pelle, 'os_cheville': lambda t: os_(t, seed=51),
                 'os_sillet': lambda t: os_(t, seed=52, axis=0), 'os_pont': lambda t: os_(t, seed=53, axis=0), 'boyau': lambda t: (np.tile(np.array([(226, 212, 176)], F), (len(t.P), 1)), np.zeros(len(t.P), F))}
    e.cord('corde', (88, 72, 48), (186, 162, 120))
    e.fine = {'cuir_peau': 0.8, 'bois_clin_0': 0.75, 'bois_clin_1': 0.75, 'bois_clin_2': 0.75, 'boyau': 0.5}


CHOIX = {'numero': 63, 'element': 'Le luth', 'choix': {
    1: {'titre': 'Le luth au dragon', 'texte': "Creusé d'un seul bloc de bouleau, une tresse brûlée sur tout le bord, un dragon au bout du manche.", 'fait': dragon,
        'vues': {'pres': [((0, 0.02, -0.700), 0.230, [-32, -24, 20]), ((0, -0.060, 0.180), 0.118, [66, 14, 0]), ((0, -0.030, -0.760), 0.270, [18, 160, -14])]}},
    2: {'titre': 'Le luth de la guilde', 'texte': 'Treize côtes claires et sombres, une rosace de cathédrale, dix chevilles, un ruban de soie rouge.', 'fait': guilde},
    3: {'titre': 'La barque chantante', 'texte': 'Une petite barque à clins couverte de peau de phoque, un hublot de bronze, une rame pour manche.', 'fait': barque}}}

VUES = {'pose': 'plat', 'jeu': 'lute', 'haut': 640, 'tour': [0, 0, 0], 'autre': [34, 160, 0], 'marge': 1.08,
        'pres': [((0, 0.02, -0.700), 0.230, [-32, -24, 20]), ((0, -0.030, 0.120), 0.150, [30, 48, 0]), ((0, -0.030, -0.760), 0.270, [18, 160, -14])],
        'main': {'main': 'lute', 'armure': 1, 'qui': 1, 'cap': 18, 'geste': 'joue', 'look': [0, 1.12, -0.2], 'half': 0.62}}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
