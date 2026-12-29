"""66. Le carquois et ses traits : le carquois du loup, l'étui de la guilde, la peau de phoque.
python e66_carquois.py <dossier> [choix] [brouillon]   (pièces : carquois, porté au dos dans le repère du corps ; fleche et
carreau, centrés à l'origine, pointe vers -z, aux longueurs que le jeu fait voler)"""
from forge import *  # noqa: F401,F403

FLECHE, CARREAU, POINTE = 0.45, 0.28, 0.085    # demi-longueurs du fût et longueur de la pointe (loot_view.gd)
POSE = (np.array([0.05, 1.20, 0.235]), -0.45)     # le milieu du carquois sur le dos, et de combien il penche (rad)


def repere():
    c, s = math.cos(POSE[1]), math.sin(POSE[1])
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


def au_dos(bag):
    """Du repère du carquois (y le long, +z vers l'extérieur) à celui du corps."""
    R = repere()
    for vs, _, _, _ in bag.parts.values():
        for v in vs:
            v[:] = (v @ R.T + POSE[0]).astype(F)
    return bag


def local(t):
    """Les points d'une matière, revenus dans le repère du carquois."""
    return ((t.P - POSE[0].astype(F)) @ repere().astype(F)).astype(F)


def fut(bag, mat, a, b, r, way=(0, 0, -1.0), at=(0, 0, 0), sides=6, coche=True):
    """Un fût droit de a à b le long de way, avec sa coche à l'arrière."""
    w = L.unit(np.asarray(way, float))
    o = np.asarray(at, float)
    if coche:
        L.tube(bag, mat, [o + w * a, o + w * (a + 0.012), o + w * (a + 0.020), o + w * b], np.array([r * 1.18, r * 1.18, r, r]), sides)
    else:
        L.tube(bag, mat, [o + w * a, o + w * b], np.array([r, r]), sides)


def empennage(bag, mat, at, way, first, long, high, r, n=3, forme=((0.0, 0.10), (0.10, 0.62), (0.45, 0.94), (0.80, 1.0), (0.94, 0.80), (1.0, 0.16)), pas=None):
    """n plumes autour du fût : at l'arrière de l'empennage, way vers la pointe. forme : (part de la longueur depuis la pointe, part de la hauteur)."""
    w, u0 = L.unit(np.asarray(way, float)), np.asarray(first, float)
    u0 = L.unit(u0 - w * (u0 @ w))
    v0 = np.cross(w, u0)
    for k in range(n):
        a = (math.tau / n if pas is None else pas) * k
        u = u0 * math.cos(a) + v0 * math.sin(a)
        m = np.cross(u, w)
        P_ = np.array([[np.asarray(at, float) + w * long * (1 - q) + u * (r * 0.6 + y) for y in (0.0, h * high)] for q, h in forme])
        S = np.array([q * long for q, _ in forme])
        full = np.concatenate([P_ + m * 0.0007, (P_ - m * 0.0007)[:, ::-1]], 1)
        bag.grid(mat, full, S, np.array([0, high, high + 0.001, 2 * high + 0.001, 2 * high + 0.002]) + 0.10 * k, closed=True, caps=True)


def traits(e, bag_f, bag_c, mats, tete_f, tete_c, plume_f, plume_c, r_f=0.0068, r_c=0.0105, n_c=2):
    """La flèche et le carreau : fût, pointe (tete_*(bag, z)), empennage, ligatures."""
    fut(bag_f, mats['bois'], -FLECHE, FLECHE, r_f)
    tete_f(bag_f, -FLECHE)
    empennage(bag_f, mats['plume'], (0, 0, FLECHE - 0.026), (0, 0, -1), Y, *plume_f, r_f)
    fut(bag_c, mats['bois_c'], -CARREAU, CARREAU, r_c, coche=False)
    tete_c(bag_c, -CARREAU)
    empennage(bag_c, mats['plume'], (0, 0, CARREAU - 0.014), (0, 0, -1), X, *plume_c, r_c, n=n_c, pas=math.pi if n_c == 2 else None)
    for bag, h, z0, long, r in ((bag_f, FLECHE, FLECHE - 0.030, plume_f[0], r_f), (bag_c, CARREAU, CARREAU - 0.016, plume_c[0], r_c)):
        for z in (z0 - long - 0.012, z0 + 0.004):
            fuseau(bag, mats['lien'], [z, z + 0.002, z + 0.010, z + 0.012], [r, r + 0.0016, r + 0.0016, r], [r, r + 0.0016, r + 0.0016, r], 6)


def gerbe(bag, mats, places, long, plume, r=0.0068, y0=0.100):
    """Le haut des flèches qui sortent du carquois : (x, z, sortie, penche en x, penche en z)."""
    for k, (x, z, out, tx, tz) in enumerate(places):
        w = L.unit(np.array([-tx, -1.0, -tz]))
        top = np.array([x + tx * out, y0 + out, z + tz * out])
        fut(bag, mats['bois'], 0.0, long, r, w, top, 5)
        empennage(bag, mats['plume'], top + w * 0.022, w, (math.cos(k * 1.7), 0, math.sin(k * 1.7)), *plume, r)
        L.tube(bag, mats['lien'], [top + w * (0.024 + plume[0]), top + w * (0.036 + plume[0])], r + 0.0015, 5)


def barbes(t, high, base, bord_, raie=None, seed=0):
    """Une plume : barbes en biais, tuyau clair, bord usé. raie(k, s, v) : teinte par-dessus."""
    k = np.floor((t.V + 1e-4) / 0.10).astype(int)
    v = (t.V + 1e-4) % 0.10
    v = np.where(v > high + 0.0005, np.clip(2 * high + 0.001 - v, 0, high), v)
    d = np.abs((((t.S + v * 1.1) / 0.0034) % 1) - 0.5) * 2
    c = L.mix(base, bord_, np.clip(v / high + 0.35 * bruit(t, 90, 2, seed), 0, 1))
    if raie is not None:
        c = raie(c, k, t.S, v)
    c = c * (0.80 + 0.26 * d)[:, None]
    trou = L.step(0.80, 0.95, L.gnoise(np.stack([np.floor((t.S + v * 1.1) / 0.0034) * 0.37, k * 3.1, 0 * v], 1).astype(F), seed + 1) + 0.5 * v / high)
    c = L.mix(c, np.asarray(c) * 0.45, trou * 0.6)
    return L.mix(c, (206, 194, 170), L.step(0.0026, 0.0014, v)), 0.0002 * d


def pointe_plate(bag, mat, z, contour, demi, sides=None):
    """Un fer plat : contour (recul depuis la pointe, demi-largeur) d'un côté ; mince au bord."""
    P_ = np.array(contour, float)
    q = np.vstack([np.stack([-P_[:, 0], P_[:, 1]], 1), np.stack([-P_[1:-1, 0], -P_[1:-1, 1]], 1)[::-1]]) if P_[-1, 1] == 0 else np.vstack([np.stack([-P_[:, 0], P_[:, 1]], 1), np.stack([-P_[1:, 0], -P_[1:, 1]], 1)[::-1]])
    q = q * [-1, 1] + [z, 0]
    tole(bag, mat, q, lambda a, b: np.minimum(demi, 0.0002 + 0.42 * bord(np.stack([a, b], 1), q)), (0, 0, 0), (Z, X, Y), (), 0.010, 0)


def sangles(bag, mat, metal, r, y0, y1, wide=0.017):
    """Le baudrier : une sangle qui part du haut, passe l'épaule et revient au bas (bouts seulement : le buste cache le reste)."""
    for y, s in ((y0, 1), (y1, -1)):
        a = np.linspace(-2.45, -0.70, 9)
        bande(bag, mat, np.stack([np.cos(a) * r(y), 0 * a + y, np.sin(a) * r(y) * 0.9], 1), np.stack([np.cos(a), 0 * a, np.sin(a)], 1), wide, 0.0036)


def loup_gris(e):
    """Un étui de cuir gris-bleu à col de fourrure de loup, plaques tressées d'argent ; plumes d'oie, pointes corroyées."""
    r = lambda y: pchip([-0.31, -0.20, 0.0, 0.14, 0.20], [0.0520, 0.0560, 0.0620, 0.0680, 0.0690], y)
    ys = np.array([-0.310, -0.300, -0.200, -0.080, 0.040, 0.140, 0.186, 0.190, 0.120])
    rr = np.array([0.0400, 0.0505, 0.0560, 0.0600, 0.0640, 0.0680, 0.0690, 0.0640, 0.0610])
    bag = L.Kitbag()
    J.section(bag, 'cuir_etui', [(0, y, 0) for y in ys[:7]], rr[:7], rr[:7] * 0.90, Z, 16, power=2.2)
    e.add('carquois', au_dos(bag), 'etui', 50)
    bag = L.Kitbag()
    O.lathe(bag, 'fond', (0, 0.180, 0), Y, [(0.0660, 0.0), (0.0640, 0.0065), (0.0004, 0.0065)], 14, Z, wobble=lambda t_, j: 1 - 0.05 * np.abs(np.cos(t_)))
    J.section(bag, 'metal_ferret', [(0, y, 0) for y in (-0.330, -0.322, -0.296, -0.262, -0.256)], np.array([0.0200, 0.0440, 0.0545, 0.0560, 0.0530]), np.array([0.0180, 0.0400, 0.0492, 0.0505, 0.0480]), Z, 16, power=2.2)
    for y in (-0.080, 0.060):
        J.section(bag, 'metal_ferret', [(0, y + d, 0) for d in (-0.0135, -0.0120, 0.0120, 0.0135)], np.array([r(y) - 0.002, r(y) + 0.0026, r(y) + 0.0026, r(y) - 0.002]), np.array([r(y) - 0.002, r(y) + 0.0026, r(y) + 0.0026, r(y) - 0.002]) * 0.90, Z, 16, power=2.2)
    e.add('carquois', au_dos(bag), 'ferrures', 40)
    bag = L.Kitbag()                                                        # le lacet du devant
    for k in range(6):
        y = -0.225 + 0.0235 * k
        for s in (-1, 1):
            z = float(r(y)) * 0.90
            L.tube(bag, 'cuir_lacet', [(s * 0.0170, y, z * 0.975 + 0.0010), (0, y + 0.0118, z + 0.0050), (-s * 0.0170, y + 0.0235, float(r(y + 0.0235)) * 0.90 * 0.975 + 0.0010)], 0.0026, 4)
    e.add('carquois', au_dos(bag), 'lacet', 60)
    bag = L.Kitbag()
    col_de_poil(bag, 'poil_col', r, 0.100, 0.196, plat=0.92)
    e.add('carquois', au_dos(bag), 'col', 80)
    mats = {'bois': 'bois_fut', 'bois_c': 'bois_fut', 'plume': 'plume_oie', 'lien': 'fil_lien'}
    bag = L.Kitbag()
    forme = ((0.0, 0.06), (0.12, 0.46), (0.40, 0.82), (0.72, 1.0), (0.92, 0.94), (1.0, 0.30))
    gerbe(bag, mats, ((-0.030, 0.014, 0.145, -0.05, 0.03), (0.002, 0.026, 0.172, 0.0, 0.07), (0.032, 0.012, 0.138, 0.07, 0.02), (-0.016, -0.018, 0.160, -0.03, -0.06), (0.020, -0.020, 0.126, 0.04, -0.05)), 0.170, (0.112, 0.026), y0=0.180)
    # une plume de corbeau qui pend au lacet
    foot = np.array([0.047, 0.022, 0.058])
    L.tube(bag, 'cuir_lacet', [(0.034, 0.060, 0.056), (0.044, 0.042, 0.062), tuple(foot)], 0.0020, 4)
    plume(bag, 'plume_corbeau', foot, (0.16, -1, -0.02), (0.55, 0, 1), 0.135, 0.030, 0.0028, 0.010, 6, 5)
    e.add('carquois', au_dos(bag), 'fleches', 60)

    def bodkin(bag, z, k=1.0):
        fuseau(bag, 'metal_pointe', [z + 0.018, z + 0.016, z - 0.012, z - 0.016], np.array([0.0076, 0.0092, 0.0084, 0.0060]) * k, np.array([0.0076, 0.0092, 0.0084, 0.0060]) * k, 8)
        fuseau(bag, 'metal_pointe', [z - 0.014, z - 0.026, z - 0.040, z - POINTE], np.array([0.0062, 0.0125, 0.0110, 0.0004]) * k, np.array([0.0062, 0.0125, 0.0110, 0.0004]) * k, 4, power=2.0)
    f, c = L.Kitbag(), L.Kitbag()
    traits(e, f, c, mats, bodkin, lambda b, z: bodkin(b, z, 1.40), (0.130, 0.028), (0.110, 0.030))
    e.add('fleche', f, 'fleche', 40)
    e.add('carreau', c, 'carreau', 40)

    lg = math.tau * 0.062
    tresse = De.Dessin(lg + 0.06, 0.030, -0.03, -0.015, 0.00025)
    n = 13
    tresse.knot([p_ + [lg / 2, 0] for p_ in De.plait(lg, 0.0190, n, 2, 2)], 0.0036, 0.0011)
    mot = De.Dessin(0.20, 0.03, -0.10, -0.015, 0.00025)
    for q in De.runes('siffle', 0.0150, 0, 0, 0.60):
        mot.stroke(q, 0.0022)

    def etui(t):
        c, h = cuir(t, (40, 46, 56), (80, 90, 104), 3)
        q = local(t)
        dev = q[:, 2] > 0
        fente = L.step(0.0040, 0.0020, np.abs(q[:, 0])) * dev * (q[:, 1] < -0.085) * (q[:, 1] > -0.252)
        c = L.mix(c, (24, 26, 32), fente)
        cout = L.step(0.0011, 0.0006, np.abs(np.abs(q[:, 0]) - 0.0110)) * L.step(0.20, 0.28, np.abs(((q[:, 1] / 0.0100) % 1) - 0.5)) * dev * (q[:, 1] < -0.085)
        c = L.mix(c, (178, 166, 140), cout)
        return c, h

    def ferret(t):
        c, h = fer(t, (56, 60, 70), (124, 130, 142), 4, 0.10, 0.5)
        q = local(t)
        s_ = (np.arctan2(q[:, 2] / 0.90, q[:, 0]) / math.tau % 1) * lg
        m = np.maximum(tresse.read(s_, q[:, 1] + 0.080), tresse.read(s_, q[:, 1] - 0.060))
        return incruster(t, c, h, m, ARGENT, 5, worn=0.15)

    def fut_(t):
        c, h = frene(t, (116, 92, 64), (176, 148, 108), 8, rings=420)
        z = t.P[:, 2]
        for z0 in (0.295, 0.283, 0.271):
            c = L.mix(c, (48, 60, 84), L.step(0.0042, 0.0036, np.abs(z - z0)))
        return c, h

    def pointe(t):
        c = corroye(t, t.P[:, 0], np.abs(t.P[:, 2]), 0.012, 0.9, 3, 0.030, (92, 97, 106), (168, 175, 185), 9)
        return c if isinstance(c, tuple) else (c, 0 * t.S)
    e.recipes = {'cuir_etui': etui, 'fond': lambda t: (np.tile(np.array([(20, 21, 25)], F), (len(t.P), 1)), 0 * t.S), 'metal_ferret': ferret, 'cuir_lacet': lambda t: cuir(t, (44, 34, 28), (92, 74, 58), 10), 'poil_col': lambda t: poil(t, seed=6), 'bois_fut': fut_,
                 'plume_oie': lambda t: barbes(t, 0.028, (150, 152, 156), (214, 212, 206), lambda c, k, s, v: L.mix(c, (62, 74, 98), (k == 0) * 0.85), 11), 'fil_lien': lambda t: (L.mix((44, 54, 78), (92, 106, 134), np.clip(0.5 + 0.5 * np.sin(t.S * 5200), 0, 1)), 0 * t.S),
                 'plume_corbeau': lambda t: (L.mix((18, 20, 26), (62, 70, 88), np.clip(0.4 + 0.5 * np.sin((t.S + np.abs(t.V) * 1.2) * 1500), 0, 1)), 0 * t.S), 'metal_pointe': pointe}
    e.fine = {'poil_col': 0.6, 'bois_fut': 0.8, 'fond': 0.3, 'plume_oie': 1.0}


def guilde(e):
    """Un étui de cuir rouge à quatre pans, coins de laiton, la tour d'or repoussée ; hampes noires, plumes rouges et blanches."""
    def pan(bag, mat, ys, w, d, grow=0.0, power=7.0, sides=16):
        J.section(bag, mat, [(0, y, 0) for y in ys], np.array(w) + grow, np.array(d) + grow, Z, sides, power=power)
    ys = [-0.315, -0.305, -0.120, 0.080, 0.172, 0.182]
    w, d = [0.0480, 0.0520, 0.0580, 0.0660, 0.0700, 0.0690], [0.0360, 0.0390, 0.0430, 0.0480, 0.0500, 0.0490]
    bag = L.Kitbag()
    pan(bag, 'cuir_etui', ys, w, d)
    e.add('carquois', au_dos(bag), 'etui', 40)
    wy, dy = (lambda y: float(np.interp(y, ys, w))), (lambda y: float(np.interp(y, ys, d)))
    bag = L.Kitbag()
    # le pied et la gueule de laiton, la gueule crénelée
    pan(bag, 'metal_laiton', [-0.328, -0.324, -0.286, -0.280], [0.0420, 0.0545, 0.0556, 0.0530], [0.0300, 0.0416, 0.0424, 0.0400])
    for y, h in ((0.150, 0.010), (-0.030, 0.007)):
        pan(bag, 'metal_laiton', [y - h - 0.002, y - h, y + h, y + h + 0.002], [wy(y) - 0.002, wy(y) + 0.0036, wy(y) + 0.0036, wy(y) - 0.002], [dy(y) - 0.002, dy(y) + 0.0036, dy(y) + 0.0036, dy(y) - 0.002])
    pan(bag, 'fond', [0.176, 0.184], [0.0655, 0.0640], [0.0460, 0.0450])
    for x in (-0.0560, -0.0190, 0.0190, 0.0560):
        for z in (-0.0482, 0.0482):
            CP.box(bag, 'metal_laiton', (x, 0.185, z), (0.0098, 0.0110, 0.0030), (X, Y, Z))
    for z in (-0.0170, 0.0170):
        for x in (-0.0682, 0.0682):
            CP.box(bag, 'metal_laiton', (x, 0.185, z), (0.0030, 0.0110, 0.0085), (X, Y, Z))
    for y in (-0.200, 0.060):
        for sx in (-1, 1):
            for sz in (1,):
                rivet(bag, 'metal_laiton', (sx * (wy(y) - 0.013), y, dy(y) + 0.0008), Z, 0.0046, 0.6, 6)
    # le couvercle rabattu sur le côté, tenu par sa charnière
    pan(bag, 'cuir_etui', [0.0, 0.002, 0.026, 0.034, 0.036], [0.0690, 0.0720, 0.0720, 0.0600, 0.0520], [0.0490, 0.0520, 0.0520, 0.0420, 0.0360])
    for m, (vs, _, _, _) in bag.parts.items():
        if m == 'cuir_etui':
            v = vs[-1]
            q = v.copy()
            v[:, 0], v[:, 1] = -0.0745 - q[:, 1], 0.092 + q[:, 0]
    CP.box(bag, 'metal_laiton', (-0.0725, 0.158, 0), (0.0042, 0.0130, 0.0240), (X, Y, Z))
    e.add('carquois', au_dos(bag), 'laiton', 40)
    mats = {'bois': 'bois_fut', 'bois_c': 'bois_fut', 'plume': 'plume_teinte', 'lien': 'fil_lien'}
    bag = L.Kitbag()
    gerbe(bag, mats, ((-0.036, 0.018, 0.140, -0.04, 0.02), (-0.006, 0.020, 0.158, 0.0, 0.05), (0.030, 0.018, 0.146, 0.05, 0.03), (-0.024, -0.016, 0.152, -0.02, -0.05), (0.008, -0.018, 0.134, 0.02, -0.04), (0.038, -0.014, 0.150, 0.06, -0.03)), 0.165, (0.108, 0.026), y0=0.182)
    e.add('carquois', au_dos(bag), 'fleches', 60)

    def large(bag, z):
        fuseau(bag, 'metal_laiton', [z + 0.022, z + 0.020, z + 0.004, z - 0.004, z - 0.008, z - 0.018], [0.0078, 0.0096, 0.0088, 0.0112, 0.0092, 0.0050], [0.0078, 0.0096, 0.0088, 0.0112, 0.0092, 0.0050], 8)
        pointe_plate(bag, 'metal_fer', z - POINTE - 0.004, [(0.0, 0.0006), (0.020, 0.0105), (0.044, 0.0185), (0.078, 0.0260), (0.066, 0.0130), (0.062, 0.0060), (0.078, 0.0050)], 0.0034)

    def pyramide(bag, z):
        fuseau(bag, 'metal_laiton', [z + 0.024, z + 0.022, z + 0.004, z - 0.002, z - 0.006], [0.0120, 0.0142, 0.0132, 0.0160, 0.0130], [0.0120, 0.0142, 0.0132, 0.0160, 0.0130], 8)
        fuseau(bag, 'metal_fer', [z - 0.004, z - 0.022, z - 0.036, z - POINTE], [0.0085, 0.0175, 0.0165, 0.0005], [0.0085, 0.0175, 0.0165, 0.0005], 4)
    droite = ((0.0, 0.10), (0.05, 0.55), (0.55, 1.0), (0.97, 1.0), (1.0, 0.86))
    f, c = L.Kitbag(), L.Kitbag()
    traits(e, f, c, mats, large, pyramide, (0.126, 0.027, ), (0.106, 0.029), n_c=2)
    e.add('fleche', f, 'fleche', 34)
    e.add('carreau', c, 'carreau', 34)

    d_ = De.Dessin(0.13, 0.52, -0.065, -0.33, 0.0003)
    ici = lambda P: np.asarray(P, float) * 0.098 + [0, 0.020]
    d_.area(ici([(-0.34, 0.0), (-0.30, 0.10), (-0.265, 0.14), (-0.235, 0.62), (-0.32, 0.72), (-0.32, 0.98), (-0.20, 0.98), (-0.20, 0.87), (-0.075, 0.87), (-0.075, 0.98), (0.075, 0.98), (0.075, 0.87), (0.20, 0.87), (0.20, 0.98), (0.32, 0.98), (0.32, 0.72), (0.235, 0.62), (0.265, 0.14), (0.30, 0.10), (0.34, 0.0)]))
    d_.area(ici(np.vstack([[(-0.085, 0.0), (-0.085, 0.16)], De.arc(0, 0.16, 0.085, 180, 0, 16), [(0.085, 0.16), (0.085, 0.0)]])), 0.0)
    for s in (-1, 1):                                                       # un rinceau qui monte sous la tour
        y = np.linspace(-0.270, -0.055, 90)
        x = s * (0.0155 + 0.0125 * np.sin((y + 0.27) * 58))
        d_.stroke(np.stack([x, y], 1), 0.0020)
        for j in range(6, 84, 15):
            q = 1 if (j // 15) % 2 else -1
            d_.stroke(De.spiral(x[j] + s * q * 0.0075, y[j], 0.0064, 1.3, 0 if s * q < 0 else math.pi, s * q), 0.0014)
    d_.stroke(np.array([(0, -0.275), (0, -0.050)]), 0.0016)
    for y in (-0.262, -0.205, -0.148, -0.091):
        for q in De.petals(4, 0.0062, 0.0038):
            d_.area(q + [0, y])

    def etui(t):
        c, h = cuir(t, (74, 22, 26), (134, 42, 42), 21)
        q = local(t)
        m = d_.read(q[:, 0], q[:, 1]) * (q[:, 2] > 0.030)
        c = L.mix(c, (46, 14, 18), np.clip(d_.read(q[:, 0], q[:, 1], 6.0) * 1.4, 0, 1) * (q[:, 2] > 0.030) * 0.6)
        bo = L.step(0.0014, 0.0008, np.abs(np.abs(q[:, 0]) - (np.interp(q[:, 1], ys, w) - 0.0085))) * (q[:, 2] > 0.030)
        return L.mix(c, (218, 172, 92), np.maximum(m, bo) * (0.95 - 0.35 * np.clip(bruit(t, 50, 3, 22), 0, 1))), h + 0.0004 * m

    def fut_(t):
        c, h = frene(t, (26, 20, 22), (62, 48, 44), 23, rings=300)
        z = t.P[:, 2]
        for z0, col in ((0.288, (196, 150, 74)), (0.276, (150, 40, 40)), (0.264, (196, 150, 74))):
            c = L.mix(c, col, L.step(0.0040, 0.0034, np.abs(z - z0)))
        return c, h

    def raies(c, k, s, v):
        return L.mix(c, (138, 30, 36), np.where(k == 0, 1.0, L.step(0.30, 0.24, np.abs(((s / 0.036) % 1) - 0.5))) * 0.92)
    e.recipes = {'cuir_etui': etui, 'metal_laiton': lambda t: poli(t, *LAITON, 24, amount=0.32), 'fond': lambda t: (np.tile(np.array([(22, 14, 15)], F), (len(t.P), 1)), 0 * t.S), 'bois_fut': fut_, 'plume_teinte': lambda t: barbes(t, 0.027, (206, 198, 184), (236, 230, 218), raies, 25),
                 'fil_lien': lambda t: (L.mix((150, 108, 44), (226, 186, 104), np.clip(0.5 + 0.5 * np.sin(t.S * 5200), 0, 1)), 0 * t.S), 'metal_fer': lambda t: acier(t, (104, 110, 120), (186, 192, 200), 26, 0.03)}
    e.fine = {'bois_fut': 0.8, 'fond': 0.3}


def phoque(e):
    """Une peau de phoque tachetée, cerclée de côtes de baleine, sous un filet ; bois flotté, plumes de goéland, pointes d'os."""
    r = lambda y: pchip([-0.31, -0.24, -0.05, 0.12, 0.20], [0.0440, 0.0560, 0.0640, 0.0660, 0.0640], y)
    bag = L.Kitbag()
    ys = np.array([-0.312, -0.296, -0.220, -0.100, 0.020, 0.120, 0.196])
    J.section(bag, 'cuir_phoque', [(0, y, 0) for y in ys], r(ys), r(ys) * 0.92, Z, 16, power=2.1)
    e.add('carquois', au_dos(bag), 'peau', 60)
    bag = L.Kitbag()
    a = np.arange(26) / 26 * math.tau
    for y, k in ((0.190, 1.06), (-0.246, 1.05)):                              # deux cercles d'os
        K.closed_tube(bag, 'os_cercle', np.stack([np.cos(a) * r(y) * k, 0 * a + y, np.sin(a) * r(y) * 0.92 * k], 1), 0.0088, 6, Y)
    for s in (-1, 1):                                                       # deux côtes de baleine en montants
        q = np.linspace(-0.300, 0.236, 9)
        J.section(bag, 'os_cote', [(s * (float(r(min(y, 0.2))) + 0.0050 + 0.020 * max((y - 0.15) / 0.09, 0) ** 2), y, 0.012) for y in q], np.interp(q, [-0.30, 0.0, 0.236], [0.0085, 0.0115, 0.0040]), np.interp(q, [-0.30, 0.0, 0.236], [0.0050, 0.0068, 0.0030]), X * s, 8)
    O.lathe(bag, 'fond', (0, 0.186, 0), Y, [(0.0630, 0.0), (0.0004, 0.001)], 14, Z)
    e.add('carquois', au_dos(bag), 'os', 50)
    bag = L.Kitbag()
    n, rangs = 9, 6                                                        # le filet : des losanges noués
    for k in range(n):
        for s in (-1, 1):
            q = np.linspace(0, 1, 13)
            y = -0.236 + 0.306 * q
            b = math.tau * k / n + s * q * math.tau * rangs / n / 2
            rad = r(y) + 0.0024
            L.tube(bag, 'corde', np.stack([np.cos(b) * rad, y, np.sin(b) * rad * 0.92], 1), 0.0019, 3, ref=K.CORD)
    for y in (0.112, 0.121, 0.130, -0.262, -0.270):
        K.closed_tube(bag, 'corde', np.stack([np.cos(a) * (r(y) + 0.0040), 0 * a + y, np.sin(a) * (r(y) * 0.92 + 0.0040)], 1), 0.0048, 5, Y, ref=K.CORD)
    for s in (-1, 1):                                                       # chaque côte est liée aux cercles
        for y0 in (0.186, -0.246):
            for dy in (-0.007, 0.0, 0.007):
                b = np.linspace(0, math.tau, 9)[:-1]
                K.closed_tube(bag, 'corde', np.stack([s * (r(min(y0, 0.2)) + 0.0070 + np.cos(b) * 0.0150), 0 * b + y0 + dy, 0.012 + np.sin(b) * 0.0170], 1), 0.0030, 4, Y, ref=K.CORD)
    L.tube(bag, 'corde', L.spline([(0.066, 0.118, 0.034), (0.082, 0.080, 0.046), (0.080, 0.036, 0.052)], 7), 0.0026, 4, ref=K.CORD)
    flotteur(bag, (0.080, 0.012, 0.052), 0.0240, Y, 5, 0.0019, 4)
    e.add('carquois', au_dos(bag), 'filet', 70)
    e.swatches['verre_flotteur'] = VERRE_MARIN()
    mats = {'bois': 'bois_fut', 'bois_c': 'bois_fut', 'plume': 'plume_goeland', 'lien': 'fil_lien'}
    bag = L.Kitbag()
    gerbe(bag, mats, ((-0.030, 0.012, 0.150, -0.07, 0.02), (0.004, 0.028, 0.174, 0.0, 0.08), (0.034, 0.008, 0.142, 0.08, 0.02), (-0.012, -0.022, 0.158, -0.03, -0.06), (0.022, -0.020, 0.130, 0.05, -0.05)), 0.170, (0.118, 0.026), y0=0.186)
    e.add('carquois', au_dos(bag), 'fleches', 60)

    def harpon(bag, z, k=1.0):
        J.section(bag, 'os_pointe', [(0, 0, z + 0.034), (0, 0, z + 0.010), (0, 0, z - 0.030), (0, 0, z - POINTE - 0.006)], np.array([0.0080, 0.0100, 0.0105, 0.0006]) * k, np.array([0.0072, 0.0085, 0.0070, 0.0005]) * k, Y, 7)
        for s, q in ((1, 0.012), (-1, 0.030), (1, 0.048)):                       # les barbelures
            J.section(bag, 'os_pointe', [(s * 0.004 * k, 0, z - q - 0.016), (s * 0.0120 * k, 0, z - q - 0.002), (s * 0.0205 * k, 0, z - q + 0.014)], np.array([0.0064, 0.0052, 0.0005]) * k, np.array([0.0046, 0.0036, 0.0004]) * k, Y, 5)
        for j in range(4):
            fuseau(bag, 'fil_lien', [z + 0.030 - j * 0.0062, z + 0.0290 - j * 0.0062, z + 0.0255 - j * 0.0062, z + 0.0245 - j * 0.0062], np.array([0.0092, 0.0106, 0.0106, 0.0092]) * k, np.array([0.0088, 0.0098, 0.0098, 0.0088]) * k, 7)
    f, c = L.Kitbag(), L.Kitbag()
    traits(e, f, c, mats, harpon, lambda b, z: harpon(b, z, 1.38), (0.136, 0.028), (0.112, 0.030))
    e.add('fleche', f, 'fleche', 44)
    e.add('carreau', c, 'carreau', 44)

    def peau(t):
        c, h = cuir(t, (100, 94, 86), (156, 148, 134), 43)
        d1, _, _ = L.pmap(lambda p: L.cells(p, 40, 46), t.P + 0.005 * np.stack([bruit(t, 50, 2, 47 + j) for j in range(3)], 1).astype(F))
        taille = np.clip(0.36 + 0.5 * bruit(t, 11, 2, 50), 0.05, 0.6)
        c = L.mix(c, (54, 52, 50), L.step(taille, taille - 0.12, d1) * 0.82)
        c = L.mix(c, (182, 172, 152), L.step(0.07, 0.02, np.abs(d1 - taille - 0.05)) * 0.35)
        return c * (1 + 0.12 * strie(t, 700, 60, 700, 51))[:, None], h
    e.recipes = {'cuir_phoque': peau, 'os_cercle': lambda t: os_(t, seed=52, axis=0), 'os_cote': lambda t: os_(t, seed=53, axis=1), 'os_pointe': lambda t: os_(t, seed=54), 'fond': lambda t: (np.tile(np.array([(20, 20, 21)], F), (len(t.P), 1)), 0 * t.S), 'bois_fut': lambda t: frene(t, (104, 94, 82), (178, 166, 146), 55, rings=300, crack=0.6),
                 'plume_goeland': lambda t: barbes(t, 0.028, (206, 206, 202), (238, 236, 230), lambda c, k, s, v: L.mix(c, (44, 46, 52), L.step(0.042, 0.034, s) * 0.9), 56), 'fil_lien': lambda t: (L.mix((96, 78, 52), (188, 164, 122), np.clip(0.5 + 0.5 * np.sin(t.S * 4200), 0, 1)), 0 * t.S), **e.recipes}
    e.cord('corde', (88, 72, 48), (182, 156, 116))
    e.fine = {'bois_fut': 0.8, 'fond': 0.3, **e.fine}


CHOIX = {'numero': 66, 'element': 'Le carquois, la flèche et le carreau', 'choix': {
    1: {'titre': 'Le carquois du loup gris', 'texte': "Cuir gris-bleu à col de fourrure, bagues tressées d'argent ; plumes d'oie, pointes corroyées.", 'fait': loup_gris},
    2: {'titre': "L'étui de la guilde", 'texte': "Cuir rouge à quatre pans, gueule de laiton crénelée, la tour d'or ; plumes rouges et blanches.", 'fait': guilde},
    3: {'titre': 'La peau de phoque', 'texte': 'Peau tachetée tenue par des côtes de baleine et un filet ; plumes de goéland, pointes de harpon en os.', 'fait': phoque}}}

COTE = lambda z: {'pieces': [['fleche', [0.0, 0, 0]], ['carreau', [0.105, 0, z]]], 'pose': 'plat'}
VUES = {'jeu': {'decor': 'carquois', 'image': 'equipement', 'pose': 'dos', 'marge': 1.06}, 'groupe': [('r0_0', 0.42), ('r0_2', 0.58)], 'rangs': [
    (640, [{'piece': 'carquois', 'pose': 'dos', 'turn': [0, 0, 0], 'marge': 1.08}, {'piece': 'carquois', 'pose': 'dos', 'turn': [-14, 62, 0], 'marge': 1.08}, {**COTE(0.0), 'marge': 1.10, 'large': 2.05}]),
    (548, [{'piece': 'carquois', 'pose': 'dos', 'turn': [8, -24, 0], 'look': [0.150, 1.395, 0.24], 'half': 0.150},
           {**COTE(CARREAU - FLECHE), 'turn': [28, 24, 0], 'look': [0.052, 0, -0.455], 'half': 0.110}, {**COTE(FLECHE - CARREAU), 'turn': [24, -28, 0], 'look': [0.052, 0, 0.355], 'half': 0.110},
           {'porte': {'back': 'carquois'}, 'corps': 'torse_nu', 'main': 'bow', 'armure': 1, 'qui': 1, 'cap': 205, 'look': [0.05, 1.18, 0], 'half': 0.60}])]}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
