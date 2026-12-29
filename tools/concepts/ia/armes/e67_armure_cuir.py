"""67. L'armure de niveau 1, en cuir : la broigne du loup, la brigandine du guet, le gilet de liège.
python e67_armure_cuir.py <dossier> [choix] [brouillon]   (pièces : torse, taille, casque, epaule, canon ; voir armure.py)"""
from armure import *  # noqa: F401,F403

NU, USE = (44, 35, 29), (98, 80, 64)                                  # le cuir bouilli de la broigne


def broigne(e, m):
    """Des lamelles de cuir bouilli brun-gris, lacées de lin, un col de loup ; bonnet de cuir cerclé de fer."""
    b = Buste(m)
    n, w = 22, 0.047                                                          # lamelles par tour, et leur largeur
    bag = L.Kitbag()
    for j, top in enumerate((1.255, 1.185, 1.115, 1.045, 0.975)):                    # les rangs qui font le tour, du haut vers le bas
        bandeau(bag, 'cuir_lamelle', b.at, top, top - 0.080, 38, (0.0055, 0.0105, 0.0135), S=0.080, V=n * w, v0=1.7 * w * j)
    for side in (0.0, math.pi):                                                  # la poitrine et le dos, échancrés aux bras
        for j, (top, demi) in enumerate(((1.325, 1.02), (1.392, 0.80))):
            bandeau(bag, 'cuir_lamelle', b.at, top, top - 0.078, 12, (0.0065 + 0.001 * j, 0.0115 + 0.001 * j, 0.0145 + 0.001 * j), S=0.080, V=round(demi * 7) * w, v0=(round(demi * 7) % 2) * w / 2, tour=(side - demi, side + demi), bout='cuir_passepoil')
    e.add('torse', bag, 'lamelles', 40)
    bag = L.Kitbag()
    for s in (-1, 1):                                                          # les bretelles, leurs boucles
        way = [m.env.front(s * 0.092, 1.335), m.env.front(s * 0.098, 1.390), m.env.top(s * 0.108, -0.030), m.env.top(s * 0.110, 0.030), m.env.back(s * 0.100, 1.400), m.env.back(s * 0.092, 1.335)]
        sangle(bag, 'cuir_sangle', m.env, way, 0.040, 0.0050, 0.013, 14)
        boucle(bag, 'metal_boucle', b.at(1.340, s * 0.62, 0.0225), (s * 0.55, 0.10, -1), (0, 1, 0), 0.046, 0.034, 0.0034)
    e.add('torse', bag, 'bretelles', 50)
    # le col de loup : une peau couchée sur les épaules, un bourrelet au cou, une fibule de fer
    P_, N_ = pelerine(m, (0.074, 0.092, 0.110, 0.128, 0.144), (0.026, 0.034, 0.031, 0.025, 0.012), 36)
    toison(e, 'torse', 'col', P_, N_, (0.0, 0.6, 1.2, 1.8, 2.4, 3.0, 3.5), 0.052, 0.0125, out=0.30, stray=0.9, seed=4)
    fourrure(e, 'torse', 'cou', P_[0] + [0, 0.002, 0], 0.0150, way=N_[0] * [1, 0, 1] - Y * 0.5, closed=True, rows=(-0.6, 0.3, 1.2), back=1, teeth=0.0150, seed=5)
    bag = L.Kitbag()
    c = np.array(m.env.front(0.0, 1.405)) + [0.004, 0, -0.040]
    q = np.linspace(0.5, math.tau - 0.1, 15)
    L.tube(bag, 'metal_fibule', [c + X * math.cos(x) * 0.0235 + Y * math.sin(x) * 0.0235 for x in q], 0.0040, 6)
    pique(bag, 'metal_fibule', c + [0.036, 0.022, -0.004], (-1.0, -0.62, 0), 0.0032, 0.082, 5)
    for x in (q[0], q[-1]):
        K.ball(bag, 'metal_fibule', c + X * math.cos(x) * 0.0235 + Y * math.sin(x) * 0.0235, 0.0062, Z, 4, 7)
    e.add('torse', bag, 'fibule', 45)

    # la taille : une large ceinture de cuir, un anneau de fer, des pans de lamelles
    bag = L.Kitbag()
    for top, low, out in ((0.925, 0.842, 0.010), (0.856, 0.770, 0.013)):
        for a0, a1 in ((0.10, 1.42), (1.62, 3.02), (3.26, 4.66), (4.86, 6.18)):
            bandeau(bag, 'cuir_lamelle', b.at, top, low, 8, (out, out + 0.007, out + 0.011), S=0.080, V=5 * w, tour=(a0, a1))
    e.add('taille', bag, 'pans', 40)
    ceinture(e, b, 0.948, 0.031, 'cuir_ceinture')
    bag = L.Kitbag()
    c = b.at(0.948, 0.0, 0.0215)
    K.closed_tube(bag, 'metal_boucle', [c + X * math.cos(q) * 0.034 + Y * math.sin(q) * 0.034 for q in np.linspace(0, math.tau, 18, endpoint=False)], 0.0052, 6, Z)
    for s in (-1, 1):
        CP.box(bag, 'metal_boucle', c + X * s * 0.041 + Z * 0.004, (0.0110, 0.0200, 0.0030), (X, Y, Z))
    clous(bag, 'metal_boucle', b, 0.948, np.linspace(0.42, math.tau - 0.42, 13), 0.0180, 0.0072)
    e.add('taille', bag, 'boucle', 45)

    # l'épaule : trois rangs de lamelles ; le canon : cuir lacé, éclisses de fer, doublure de poil
    bag = L.Kitbag()
    W.spaulder(bag, 'cuir_epaule', 'cuir_passepoil', lames=3, center=(-0.030, -0.036, 0.0), radii=(0.092, 0.086, 0.090), turn=(-0.12, 1.86), half=1.22, cols=10, rivet=False, fit=moignon(m), room=0.011)
    e.add('epaule', bag, 'lames', 45)
    bag = L.Kitbag()
    W.bracer(bag, 'cuir_brassard', m.bras, -0.322, -0.458, 0.0050, rows=4, sides=14, rim='cuir_passepoil', laces='lacet', seam=-1.9)
    for q in (0.55, 1.25, 1.95):
        eclisse(bag, 'metal_eclisse', m.bras, q, -0.335, -0.446, 0.0095, 'metal_boucle')
    e.add('canon', bag, 'brassard', 45)
    fourrure(e, 'canon', 'poignet', [m.bras(-0.321, x, 0.004) for x in np.arange(14) / 14 * math.tau], 0.0085, way=(0, 1.0, 0), closed=True, rows=(-0.2, 0.9), back=0, teeth=0.0165, long=2.6, seed=8)

    # le casque : quatre quartiers de cuir cousus, cerclés de fer
    tim = Timbre(m.hd, (89.0, 106.0, 105.0), (140.0, -10.0), 0.52, 34.0, 12.0)
    bord = lambda a: 40.0 - 16.0 * (1 - math.cos(a)) - 10 * math.exp(-((abs((a + math.pi) % math.tau - math.pi) - 1.55) / 0.45) ** 2)
    bag = L.Kitbag()
    tim.coque(bag, 'cuir_casque', bord, 28, 7)
    e.add('casque', bag, 'timbre', 60)
    bag = L.Kitbag()
    cercle_du_front(bag, 'metal_cercle', tim, bord, 18.0, 4.2, 32)
    line, nor, _ = tim.crete(54.0, 38.0, 18, 1.0)                                    # l'arceau d'avant en arrière, puis d'une oreille à l'autre
    bande(bag, 'metal_cercle', line, nor, 0.026, 0.0034)
    side = np.concatenate([tim.ligne(math.pi / 2, 40, 138, 8, 1.0), tim.ligne(-math.pi / 2, 138, 40, 8, 1.0)])
    nor = np.concatenate([[tim.normale(y, s * math.pi / 2) for y in np.linspace(*q, 8)] for s, q in ((1, (40, 137)), (-1, (137, 40)))]).reshape(-1, 3)
    bande(bag, 'metal_cercle', side, nor, 0.026, 0.0030)
    top = tim.at(139.0, 0.0, 3.5)
    J.section(bag, 'metal_cercle', [top - Y * 0.004, top + Y * 0.004, top + Y * 0.010, top + Y * 0.026, top + Y * 0.032], np.array([0.021, 0.019, 0.0095, 0.0085, 0.0015]), np.array([0.021, 0.019, 0.0095, 0.0085, 0.0015]), Z, 9)
    for q in np.linspace(0, math.tau, 12, endpoint=False) + 0.26:
        K.dome(bag, 'metal_boucle', tim.at(bord(q) + 8, q, 4.6), tim.normale(bord(q) + 8, q).reshape(3), 0.0046, 0.6, 6, 1)
    e.add('casque', bag, 'cercles', 45)
    bag = L.Kitbag()                                                            # les joues et la nuque, bordées de poil
    bords = []
    for s in (-1, 1):
        G = np.array([[tim.at(y, s * (1.50 + 0.52 * u * (1 - 0.45 * v)), 1.5 - 7 * v) for u in np.linspace(-1, 1, 6)] for v, y in zip(np.linspace(0, 1, 5), np.linspace(22, -78, 5))])
        coque(bag, 'cuir_casque', G, None, None, 0.0042, None, 0.0028, m.hd.at(0, -20, 0))
        L.tube(bag, 'lacet', [G[-1, 3], G[-1, 3] + [0, -0.020, -0.006], G[-1, 3] + [s * 0.004, -0.052, -0.004]], 0.0022, 4)
        bords.append(np.concatenate([G[1:, 0], G[-1, 1:-1], G[1:, -1][::-1]]))
    G = np.array([[tim.at(y, math.pi + 1.02 * u, 1.5 - 3 * v) for u in np.linspace(-1, 1, 11)] for v, y in zip(np.linspace(0, 1, 4), np.linspace(16, -52, 4))])
    coque(bag, 'cuir_casque', G, None, None, 0.0042, None, 0.0028, m.hd.at(0, -20, 0))
    bords.append(np.concatenate([G[1:, 0], G[-1, 1:-1], G[1:, -1][::-1]]))
    e.add('casque', bag, 'joues', 50)
    for j, line in enumerate(bords):
        c = line.mean(0)
        fourrure(e, 'casque', 'joue_%d' % j, line, 0.0058, way=L.unit(line - c - Y * 0.02), rows=(-0.2, 1.0), back=1, teeth=0.0130, long=2.4, out=0.5, seed=9 + j)

    def casque_(t):
        c, h = cuir(t, NU, USE, 15)
        x, y, f = m.hd.local(t.P)
        for d in (np.abs(x), np.abs(f + 8)):                                       # les coutures des quartiers, à côté des arceaux
            on = L.step(0.0009, 0.0005, np.abs(d / 1000 * 1.17 - 0.0185)) * L.step(0.30, 0.36, np.abs(((y / 6.0) % 1) - 0.5) * 2) * (y > 30)
            c = L.mix(c, (178, 164, 134), on)
        return c, h
    gris = ((56, 55, 55), (122, 118, 112))
    e.recipes.update({
        'cuir_lamelle': lambda t: lamelles(t, 0.047, 0.080, NU, USE, (164, 152, 126), seed=3), 'cuir_epaule': lambda t: lamelles(t, 0.036, 0.062, NU, USE, (164, 152, 126), seed=4, rangs=(0.42,)),
        'cuir_sangle': lambda t: Mt.leather(t, (46, 32, 24), (100, 70, 46), 0.040, stitch=0.012, thread=(176, 160, 126), seed=5), 'cuir_ceinture': lambda t: Mt.leather(t, (46, 32, 24), (100, 70, 46), 0.0, stitch=0.0, seed=8),
        'cuir_brassard': lambda t: cuir(t, NU, USE, 9), 'cuir_passepoil': lambda t: cuir(t, (28, 25, 24), (62, 54, 48), 10), 'cuir_casque': casque_, 'cuir_doublure': lambda t: cuir(t, (34, 30, 28), (74, 64, 56), 12),
        'metal_boucle': lambda t: fer(t, (62, 61, 61), (136, 132, 126), 6, 0.06, 0.4), 'metal_fibule': lambda t: fer(t, (66, 65, 64), (146, 142, 136), 16, 0.05, 0.3),
        'metal_eclisse': lambda t: fer(t, *gris, 11, 0.12, 0.7), 'metal_cercle': lambda t: fer(t, *gris, 14, 0.10, 0.7)})
    e.cord('lacet', (110, 98, 76), (192, 178, 148))
    e.fine.update({'cuir_doublure': 0.35})


ROUGE, ROUGI = (38, 16, 14), (86, 37, 30)                              # le cuir rouge de la guilde


def brigandine(e, m):
    """Drap rouge sombre clouté de laiton sur des plaques cachées, col matelassé ; salade gainée de cuir rouge."""
    b = Buste(m)
    g = Gilet(m, b, 0.013, bas=0.925, aisselle=1.195, aise=0.017)
    bag = L.Kitbag()
    g.etoffe(bag, 'laine_brigande')
    e.add('torse', bag, 'gilet', 60)
    bag = L.Kitbag()
    g.lisere(bag, 'cuir_lisere', 0.0050, col=False, bas=False)
    ruche = collerette(bag, 'laine_matelas', g.encolure, 0.050, 0.004, 0.012)
    K.closed_tube(bag, 'cuir_lisere', ruche, 0.0042, 5, Y)
    e.add('torse', bag, 'bords', 60)
    bag = L.Kitbag()                                                            # la patte du devant et ses quatre courroies
    ys = np.linspace(1.405, 0.935, 9)
    face = lambda y, x, off: np.asarray(m.env.front(x, y)) - Z * off
    G = np.array([[(lambda p: np.array([x, y, p]))(min(face(y, 0.0, 0.0)[2], face(y, x, 0.0)[2]) - 0.0160) for x in np.linspace(-0.026, 0.026, 3)] for y in ys])
    coque(bag, 'cuir_patte', G, thick=0.0050, dedans=(0, 1.15, 0.2))
    for y in (1.335, 1.225, 1.115, 1.005):
        z = face(y, 0, 0.0195)
        pts = np.array([[x, y, (z[2] + 0.0060 * (abs(x) / 0.040) ** 2)] for x in np.linspace(-0.042, 0.042, 5)])
        bande(bag, 'cuir_courroie', pts, -Z, 0.0090, 0.0034)
        K.buckle(bag, 'metal_laiton', np.array([0.012, y, z[2] - 0.0022]), -Z, X, 0.024, 0.028, 0.0021)
        for x in (-0.034, 0.036):
            K.dome(bag, 'metal_laiton', np.array([x, y, z[2] + 0.0024]), -Z, 0.0040, 0.6, 6, 1)
    e.add('torse', bag, 'courroies', 45)

    # la taille : trois volants cloutés, fendus devant et aux flancs, sous une ceinture à boucle de laiton
    bag = L.Kitbag()
    for top, low, out in ((0.925, 0.850, 0.012), (0.865, 0.790, 0.023), (0.804, 0.728, 0.036)):
        for a0, a1 in ((0.09, 1.48), (1.60, 3.05), (3.23, 4.68), (4.80, math.tau - 0.09)):
            bandeau(bag, 'laine_volant', b.at, top, low, 7, (out, out + 0.006, out + 0.009), S=0.090, V=0.24, tour=(a0, a1))
            L.tube(bag, 'metal_laiton', [b.at(low, a, out + 0.0062) for a in np.linspace(a0, a1, 8)], 0.0036, 5)
    e.add('taille', bag, 'volants', 45)
    ceinture(e, b, 0.950, 0.027, 'cuir_ceinture')
    bag = L.Kitbag()
    c = b.at(0.950, 0.0, 0.0200)
    G = np.array([[c + X * x + Y * y - Z * (0.0030 + 0.0020 * (1 - (x / 0.036) ** 2)) for x in np.linspace(-0.036, 0.036, 5)] for y in (0.034, 0.012, -0.012, -0.034)])
    coque(bag, 'metal_plaque', G, thick=0.0040, rim='metal_laiton', r=0.0034, dedans=c + Z)
    for a in (0.36, 0.52, -0.36, -0.52, 1.1, -1.1):
        u = np.array([math.sin(a), 0, -math.cos(a)])
        CP.box(bag, 'metal_laiton', b.at(0.950, a, 0.0165), (0.0060, 0.0270, 0.0030), (np.cross(Y, u), Y, u))
    way = [b.at(y, 0.30 + 0.03 * k, o) for k, (y, o) in enumerate(((0.940, 0.0200), (0.905, 0.0240), (0.850, 0.0260), (0.790, 0.0330)))]
    bande(bag, 'cuir_courroie', way, [math.sin(0.33), 0.1, -math.cos(0.33)], 0.0125, 0.0036, 6)
    bande(bag, 'metal_laiton', [way[-1] + Y * 0.004, way[-1] - Y * 0.022], [math.sin(0.33), 0.1, -math.cos(0.33)], 0.0138, 0.0060)
    e.add('taille', bag, 'boucle', 45)

    # les épaules cloutées ; les canons de cuir rouge à éclisses de laiton
    bag = L.Kitbag()
    W.spaulder(bag, 'laine_lame', 'metal_laiton', lames=4, center=(-0.030, -0.036, 0.0), radii=(0.092, 0.086, 0.090), turn=(-0.05, 1.92), half=1.20, cols=9, rivet=False, fit=moignon(m), room=0.014)
    e.add('epaule', bag, 'lames', 45)
    bag = L.Kitbag()
    W.bracer(bag, 'cuir_brassard', m.bras, -0.300, -0.458, 0.0055, rows=5, sides=14, rim='cuir_lisere')
    for q in (0.25, 0.95, 1.65, 2.35):
        eclisse(bag, 'metal_laiton', m.bras, q, -0.318, -0.444, 0.0095, None)
    for y in (-0.342, -0.418):
        ring = np.array([m.bras(y, q, 0.0135) for q in np.arange(14) / 14 * math.tau])
        o = L.unit((ring - ring.mean(0)) * [1, 0, 1])
        G = np.array([ring + Y * 0.0085 - o * 0.003, ring + Y * 0.0085 + o * 0.0012, ring - Y * 0.0085 + o * 0.0012, ring - Y * 0.0085 - o * 0.003])
        bag.grid('cuir_courroie_canon', G, np.array([0, 0.003, 0.020, 0.023]), np.linspace(0, 0.32, 15), closed=True)
        q = 3.6
        p = m.bras(y, q, 0.0160)
        K.buckle(bag, 'metal_laiton', p, (math.sin(q), 0, -math.cos(q)), (math.cos(q), 0, math.sin(q)), 0.020, 0.026, 0.0021)
    e.add('canon', bag, 'brassard', 45)

    # la salade gainée de cuir : crête et bord de laiton, écusson à la tour, matelassure
    tim = Timbre(m.hd, (91.0, 109.0, 110.0), (136.0, -12.0), 0.50, 34.0, -26.0, 2.15)
    col = lambda a: abs((a + math.pi) % math.tau - math.pi)
    bord = lambda a: float(pchip([0, 0.55, 0.95, 1.50, 2.10, math.pi], [40.0, 37.0, 22.0, -16.0, -50.0, -72.0], np.array([col(a)]))[0])
    bag = L.Kitbag()
    G = tim.coque(bag, 'cuir_casque', bord, 32, 9, thick=4.0)
    e.add('casque', bag, 'timbre', 60)
    bag = L.Kitbag()
    K.closed_tube(bag, 'metal_laiton', G[-1], 0.0044, 6, None)
    a = np.arange(26) / 26 * math.tau
    ed = np.array([bord(x) for x in a])
    K.closed_tube(bag, 'laine_matelas', tim.at(ed - 1.0, a, -7.5), 0.0078, 6, None)
    line, nor, _ = tim.crete(96.0, -52.0, 22, 0.8)
    s = np.linspace(0, 1, 22)
    J.section(bag, 'metal_laiton', line + nor * 0.0030, 0.0062 * np.sin(np.clip(s * 1.02 + 0.10, 0, 1) * math.pi) ** 0.3 + 0.0012, 0.0046 + 0.0045 * np.sin(s * math.pi) ** 1.5, nor, 6, power=1.6)
    for x in np.linspace(0, math.tau, 14, endpoint=False) + 0.22:
        K.dome(bag, 'metal_laiton', tim.at(bord(x) + 11, x, 1.0), tim.normale(bord(x) + 11, x).reshape(3), 0.0042, 0.6, 6, 1)
    # l'écusson
    H_ = [(-1, 1), (0, 1.0), (1, 1), (0.96, 0.10), (0.62, -0.62), (0, -1.06), (-0.62, -0.62), (-0.96, 0.10)]
    q = np.array(H_) * [18.0, 21.0]
    P_ = np.array([tim.at(67.0 + y, x / 104.0, 3.6) for x, y in q])
    c = tim.at(67.0, 0.0, 7.0)
    n_ = L.unit(tim.normale(67.0, 0.0).reshape(3))
    bag.grid('metal_ecu', np.array([np.repeat(c[None], 8, 0) + (P_ - c) * 0.02, P_ * 0.45 + c * 0.55 + n_ * 0.0002, P_, P_ - n_ * 0.006]), np.array([0, 0.010, 0.020, 0.026]), np.linspace(0, 0.13, 9), closed=True)
    K.closed_tube(bag, 'metal_laiton', P_, 0.0021, 5, None)
    for s in (-1, 1):                                                          # la jugulaire
        p = [m.hd.at(s * x, y, f) for x, y, f in ((84, -14, 6), (76, -52, 14), (62, -92, 30))]
        bande(bag, 'cuir_courroie', p, (s, 0, 0), 0.0085, 0.0032, 5)
    e.add('casque', bag, 'laitons', 45)

    rivets = dict(color=((88, 62, 30), (190, 150, 86)))

    def drap(t, seed):
        return Mt.cloth(t, (66, 23, 22), (46, 16, 17), 'serge', 0.0028, wear=0.45, dirt=0.25, dirt_at=Mt.low(0.75, 1.10), nap=0.5, seed=seed)

    def corps_(t):
        S, V_ = autour(t)
        q = Q.with_coords(t, S, V_)
        return W.riveted(q, *drap(q, 21), gap=(0.046, 0.052), r=0.0041, seed=22, **rivets)

    def volant(t):
        c, h = drap(t, 23)
        x = (t.V / 0.040) % 1 - 0.5                                                # les plaques cachées, puis un rang de clous
        k = np.exp(-((np.abs(x) - 0.5) * 0.040 / 0.0022) ** 2)
        c, h = c * (1 - 0.42 * k)[:, None], h - 0.0010 * k + 0.0006 * np.cos(x * math.pi)
        d = np.minimum(np.hypot(x * 0.040, t.S - 0.034), np.hypot(x * 0.040, t.S - 0.066)) / 0.0043
        lit = np.clip(0.55 + 0.55 * np.clip(1 - d, 0, 1), 0, 1)
        c = c * (1 - 0.5 * L.step(1.6, 1.05, d))[:, None]
        c = L.mix(c, L.mix(*rivets['color'], lit), L.step(1.05, 0.88, d))
        return c, h + 0.0012 * np.sqrt(np.clip(1 - np.minimum(d, 1) ** 2, 0, 1))

    def lame_(t):
        c, h = drap(t, 24)
        x = (t.V / 0.030) % 1 - 0.5
        d = np.hypot(x * 0.030, t.S - 0.020) / 0.0040
        c = c * (1 - 0.5 * L.step(1.6, 1.05, d))[:, None]
        c = L.mix(c, L.mix(*rivets['color'], np.clip(0.55 + 0.55 * np.clip(1 - d, 0, 1), 0, 1)), L.step(1.05, 0.88, d))
        return c, h + 0.0012 * np.sqrt(np.clip(1 - np.minimum(d, 1) ** 2, 0, 1))

    def ecu(t):
        x, y, _ = m.hd.local(t.P)
        c, h = np.tile(np.array([(70, 16, 18)], F), (len(t.P), 1)) * (0.85 + 0.35 * bruit(t, 60, 3, 25))[:, None], 0 * t.S
        return incruster(t, c, h, W.tower(x / 1000, (y - 66.0) / 1000, 0.0125), LAITON_MAT, 26, raise_=0.0006)

    def plaque_(t):
        c, h = poli(t, *LAITON_MAT, 27, amount=0.40)
        on = W.tower(t.P[:, 0], t.P[:, 1] - 0.950, 0.0225, line=0.0030)
        return graver(t, c, h, on)

    def casque_(t):
        c, h = cuir(t, ROUGE, ROUGI, 28)
        x, y, f = m.hd.local(t.P)
        on = L.step(0.9, 0.5, np.abs(np.abs(x) - 13.0)) * L.step(0.30, 0.36, np.abs(((np.hypot(y - 20, f) * np.arctan2(y - 20, f) / 6.0) % 1) - 0.5) * 2) * (y > -40)
        return L.mix(c, (188, 160, 108), on * 0.85), h
    e.recipes.update({
        'laine_brigande': corps_, 'laine_volant': volant, 'laine_lame': lame_, 'cuir_lisere': lambda t: cuir(t, (34, 20, 17), (84, 50, 38), 29), 'cuir_patte': lambda t: cuir(t, ROUGE, ROUGI, 30, 0.0, stitch=0.0),
        'laine_matelas': lambda t: Mt.quilt(t, (142, 126, 98), 0.017, 31, puff=0.0020, wear=0.4, dirt=0.3), 'cuir_courroie': lambda t: cuir(t, (38, 24, 19), (92, 58, 42), 32), 'cuir_courroie_canon': lambda t: cuir(t, (38, 24, 19), (92, 58, 42), 33),
        'cuir_ceinture': lambda t: Mt.leather(t, (40, 24, 18), (92, 56, 38), 0.0, stitch=0.0, seed=34), 'cuir_brassard': lambda t: cuir(t, ROUGE, ROUGI, 35), 'cuir_casque': casque_, 'cuir_doublure': lambda t: cuir(t, (40, 32, 26), (88, 72, 56), 36),
        'metal_laiton': lambda t: poli(t, *LAITON_MAT, 37, amount=0.45), 'metal_plaque': plaque_, 'metal_ecu': ecu})
    e.fine.update({'cuir_doublure': 0.35, 'metal_ecu': 1.6, 'metal_plaque': 1.3})


def liege_(e, m):
    """Un gilet de toile à voile garni de pavés de liège bridés de corde ; peau de phoque aux épaules et sur les reins."""
    b = Buste(m)
    g = Gilet(m, b, 0.007, bas=0.925)
    bag = L.Kitbag()
    g.etoffe(bag, 'toile_voile')
    e.add('torse', bag, 'gilet', 60)
    epais = 0.027
    grille = sur_nappe
    bag = L.Kitbag()
    rnd = np.random.default_rng(3)
    rangs = ((4.2, 6.75, ((2.5, 4.55), (4.65, 6.75), (7.25, 9.35), (9.45, 11.5))), (6.95, 9.05, ((0.1, 2.2), (2.3, 4.5), (4.6, 6.75), (7.25, 9.4), (9.5, 11.7), (11.8, 13.9))), (9.25, 11.6, ((0.1, 2.2), (2.3, 4.5), (4.6, 6.75), (7.25, 9.4), (9.5, 11.7), (11.8, 13.9))))
    for G in g.demi:
        for i0, i1, spans in rangs:
            for u0, u1 in spans:
                o = epais * rnd.uniform(0.90, 1.08)
                pave(bag, 'liege', lambda s, t, q: grille(G, i0 + (i1 - i0) * s, u0 + (u1 - u0) * t, q), o)
    e.add('torse', bag, 'paves', 62)
    bag = L.Kitbag()                                                            # les brides de corde, les cabillots d'os
    for G in g.demi:
        for i, u0, u1 in ((5.2, 2.0, 12.0), (8.0, 0.0, 14.0), (10.4, 0.0, 14.0)):
            line = [grille(G, i, u, epais + 0.0030) for u in np.linspace(u0, u1, 17)]
            K.rope(bag, 'corde', line, 0.0058, sides=5)
    for i in (5.2, 8.0, 10.4):
        p = grille(g.demi[0], i, 7.0, epais + 0.0060)
        J.section(bag, 'os_cabillot', [p + X * x for x in (-0.030, -0.018, 0.0, 0.018, 0.030)], np.array([0.0035, 0.0070, 0.0082, 0.0070, 0.0035]), np.array([0.0035, 0.0070, 0.0082, 0.0070, 0.0035]), Z, 7)
    g.lisere(bag, 'corde_bord', 0.0052, col=False)
    e.add('torse', bag, 'cordes', 60)
    # la pèlerine de phoque
    P_, N_ = pelerine(m, (0.076, 0.100, 0.128, 0.156, 0.180), (0.0170, 0.0180, 0.0200, 0.0220, 0.0230), 44, forme=lambda a: 1 - 0.42 * math.cos(a) ** 2)
    k = np.arange(44) / 44 * math.tau
    P_[-1] = P_[-1] - Y * (0.010 * (0.5 + 0.5 * np.cos(k * 11)))[:, None]
    bag = L.Kitbag()
    S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P_, axis=0), axis=2).mean(1))])
    V_ = L.arc_length(np.vstack([P_[2], P_[2][:1]]))
    bag.grid('cuir_phoque', np.concatenate([P_, [P_[-1] - N_[-1] * 0.007]]), np.append(S, S[-1] + 0.007), V_, closed=True)
    bag.droit = {'cuir_phoque'}
    K.closed_tube(bag, 'corde_bord', P_[-1], 0.0036, 5, None)
    e.add('torse', bag, 'pelerine', 60)
    fourrure(e, 'torse', 'cou', P_[0] + [0, 0.004, 0], 0.0200, tons=GIVRE, ton='givre', way=N_[0] * [1, 0, 1] - Y * 0.6, closed=True, rows=(-0.8, -0.2, 0.4, 1.0, 1.6), back=1, teeth=0.0115, long=2.0, out=0.24, seed=5)
    bag = L.Kitbag()
    for j in range(11):                                                         # une rondelle d'os cousue à chaque feston
        i = int(round((j + 0.5) * 4)) % 44
        p, n_ = P_[-1, i] * 0.72 + P_[-2, i] * 0.28, N_[-1, i]
        K.dome(bag, 'os_cabillot', p, n_, 0.0085, 0.35, 8, 1)
    e.add('torse', bag, 'rondelles', 50)

    # la taille : trois tours de corde, un flotteur de verre, des pans de phoque
    bag = L.Kitbag()
    for top, low, out, ranks in ((0.925, 0.755, 0.013, ((0.10, 1.05), (1.15, 2.05), (2.15, 3.05), (3.23, 4.13), (4.23, 5.13), (5.23, 6.18))),):
        for j, (a0, a1) in enumerate(ranks):
            mid = (a0 + a1) / 2
            bas_ = lambda a, mid=mid, half=(a1 - a0) / 2: low - 0.050 * (1 - (abs(a - mid) / half) ** 1.6)
            bandeau(bag, 'cuir_phoque_pan', b.at, top, bas_, 8, (out, out + 0.009, out + 0.018, out + 0.028), levre=0.0045, tour=(a0, a1))
            L.tube(bag, 'corde_bord', [b.at(top - 0.03, a0, out + 0.006), b.at((top + low) / 2, a0, out + 0.0160)] + [b.at(bas_(a), a, out + 0.0265) for a in np.linspace(a0, a1, 9)] + [b.at((top + low) / 2, a1, out + 0.0160), b.at(top - 0.03, a1, out + 0.006)], 0.0033, 4)
    e.add('taille', bag, 'pans', 50)
    bag = L.Kitbag()
    q = np.arange(30) / 30 * math.tau
    for y, o in ((0.966, 0.0150), (0.948, 0.0175), (0.930, 0.0165)):
        K.closed_tube(bag, 'corde', [b.at(y, x, o) for x in q], 0.0098, 6, Y, ref=K.CORD)
    p = b.at(0.955, 0.16, 0.030)
    K.ball(bag, 'corde_noeud', p, 0.0190, Z, 5, 9, squash=0.8)
    for dx, long in ((-0.010, 0.125), (0.014, 0.095)):
        end = p + [dx * 2.2, -long, -0.004]
        K.rope(bag, 'corde', [p, p + [dx, -long * 0.4, -0.010], end], 0.0068, 6, 5)
        K.ball(bag, 'corde_noeud', end, 0.0105, Y, 4, 7)
    c = b.at(0.858, 1.36, 0.066)                                                    # le flotteur, à sa hanche
    flotteur(bag, c, 0.047, axis=Y, ribs=5)
    K.rope(bag, 'corde', [c + Y * 0.044, c + Y * 0.066 - X * 0.014, b.at(0.945, 1.36, 0.024)], 0.0042, 5, 5)
    e.add('taille', bag, 'corde', 60)

    # l'épaule et le canon de phoque, serrés de corde
    bag = L.Kitbag()
    W.spaulder(bag, 'cuir_phoque_pan', 'corde_bord', lames=2, center=(-0.030, -0.036, 0.0), radii=(0.092, 0.086, 0.090), turn=(0.15, 1.80), half=1.20, cols=10, rivet=False, fit=moignon(m), room=0.008)
    e.add('epaule', bag, 'lames', 45)
    bag = L.Kitbag()
    W.bracer(bag, 'cuir_phoque_pan', m.bras, -0.312, -0.458, 0.0050, rows=5, sides=14)
    for y in (-0.318, -0.329, -0.340, -0.430, -0.441, -0.452):
        K.closed_tube(bag, 'corde', [m.bras(y, x, 0.0075) for x in np.arange(12) / 12 * math.tau], 0.0052, 5, Y, ref=K.CORD)
    for q in (0.9, 1.7, 2.5):
        G = np.array([[m.bras(y, q + d, 0.0095 + 0.0030 * (d == 0)) for d in (-0.20, 0.0, 0.20)] for y in np.linspace(-0.350, -0.421, 3)])
        coque(bag, 'os_latte', G, thick=0.004, dedans=m.bras(-0.385, q + math.pi, 0.0))
    e.add('canon', bag, 'brassard', 50)

    # le bonnet de phoque : oreilles nouées, visière d'os gravée de vagues
    tim = Timbre(m.hd, (92.0, 109.0, 108.0), (134.0, -10.0), 0.46, 34.0, 8.0, 2.1)
    bord = lambda a: 40.0 - 20.0 * (1 - math.cos(a)) - 6 * math.exp(-((abs((a + math.pi) % math.tau - math.pi) - 1.55) / 0.45) ** 2)
    bag = L.Kitbag()
    tim.coque(bag, 'cuir_bonnet', bord, 28, 8)
    for s in (-1, 1):
        G = np.array([[tim.at(y, s * (1.55 + 0.50 * u * (1 - 0.42 * v)), 3.0 - 6 * v) for u in np.linspace(-1, 1, 6)] for v, y in zip(np.linspace(0, 1, 5), np.linspace(32, -82, 5))])
        coque(bag, 'cuir_bonnet', G, thick=0.0060, dedans=m.hd.at(0, -20, 0))
        K.rope(bag, 'corde', [G[-1, 3], G[-1, 3] + [0, -0.022, -0.006], G[-1, 3] + [s * 0.004, -0.066, -0.004]], 0.0030, 4, 4)
        K.ball(bag, 'corde_noeud', G[-1, 3] + [s * 0.004, -0.068, -0.004], 0.0060, Y, 4, 6)
    e.add('casque', bag, 'bonnet', 60)
    a = np.concatenate([np.linspace(0.92, 1.02, 2), np.linspace(2.1, math.tau - 2.1, 14), np.linspace(-1.02, -0.92, 2)])
    fourrure(e, 'casque', 'bord', [tim.at(bord(x) + 2, x, 2.0) for x in np.linspace(2.02, math.tau - 2.02, 16)], 0.0120, tons=GIVRE, ton='givre', way=(0, -1.0, 0), rows=(-0.4, 0.5, 1.4), back=0, teeth=0.0150, seed=9, front=[[math.sin(x), 0, -math.cos(x)] for x in np.linspace(2.02, math.tau - 2.02, 16)])
    bag = L.Kitbag()
    u = np.linspace(-1.18, 1.18, 13)                                                # la visière : une côte de baleine courbée
    haut, bas_v = 60.0 - 6 * (u / 1.18) ** 2, 31.0 - 4 * np.abs(u / 1.18) ** 2 + 6 * np.exp(-(u / 0.16) ** 2)
    G = np.array([tim.at(haut + (bas_v - haut) * v, u, 3.4 + o) for v, o in ((0.0, 0.0), (0.28, 3.4), (0.62, 5.6), (1.0, 13.0))])
    coque(bag, 'os_visiere', G, thick=0.0050, dedans=m.hd.at(0, 30, 0))
    K.rope(bag, 'corde', [tim.at(48.0 - 4 * abs(x / 1.6) ** 2, x, 3.0) for x in np.linspace(1.12, math.tau - 1.12, 18)], 0.0040, sides=5)
    for s in (-1, 1):
        K.dome(bag, 'metal_clou', tim.at(47.0, s * 1.10, 7.5), tim.normale(47.0, s * 1.10).reshape(3), 0.0056, 0.6, 7, 1)
    top = tim.at(133.4, 0.0, 1.0)
    K.closed_tube(bag, 'corde', [top + [math.cos(x) * 0.016, 0.002, math.sin(x) * 0.016] for x in np.arange(10) / 10 * math.tau], 0.0052, 5, Y, ref=K.CORD)
    K.dome(bag, 'os_cabillot', top, Y, 0.0130, 0.8, 9, 2)
    e.add('casque', bag, 'visiere', 50)

    def visiere(t):
        c, h = os_(t, seed=41, axis=0)
        x, y, _ = m.hd.local(t.P)
        v = np.arctan2(x, 60.0)
        for y0, amp in ((49.0, 2.2), (43.0, 2.2)):                                  # deux lignes de vagues, gravées et noircies
            c, h = graver(t, c, h, L.step(1.0, 0.55, np.abs(y - y0 - amp * np.abs(np.sin(v * 19)) + 3 * v ** 2)), dark=(44, 40, 38), depth=0.0004)
        return c, h

    def toile(t):
        S, V_ = autour(t)
        return Mt.cloth(Q.with_coords(t, S, V_), (132, 122, 100), (104, 94, 76), 'toile', 0.0032, wear=0.5, dirt=0.45, dirt_at=Mt.low(0.85, 1.15), seed=42)
    peau = lambda s: (lambda t: phoque(t, (66, 61, 56), (124, 115, 104), (32, 29, 28), s))
    e.recipes.update({
        'toile_voile': toile, 'liege': lambda t: liege(t, (112, 82, 54), (182, 146, 104), 43), 'cuir_phoque': peau(44), 'cuir_phoque_pan': peau(45), 'cuir_bonnet': peau(46), 'os_cabillot': lambda t: os_(t, seed=47, axis=0), 'os_latte': lambda t: os_(t, seed=48, axis=1), 'os_visiere': visiere,
        'cuir_doublure': lambda t: cuir(t, (44, 40, 38), (92, 84, 76), 49), 'metal_clou': lambda t: vert(t, seed=50, amount=0.4)})
    for k, k2 in (('corde', 1.0), ('corde_bord', 0.86), ('corde_noeud', 0.92)):
        e.cord(k, tuple(int(x * k2) for x in (92, 74, 48)), tuple(int(x * k2) for x in (180, 152, 108)))
    e.swatches['verre_flotteur'] = VERRE_MARIN()
    e.fine.update({'cuir_doublure': 0.35, 'liege': 0.85, 'os_visiere': 1.4})


CHOIX = {'numero': 67, 'element': "L'armure de niveau 1, en cuir", 'choix': {
    1: {'titre': 'La broigne du loup', 'texte': 'Lamelles de cuir bouilli lacées de lin, col de loup ; bonnet de cuir cerclé de fer.', 'fait': sur(broigne)},
    2: {'titre': 'La brigandine du guet', 'texte': 'Drap rouge clouté de laiton sur des plaques cachées ; salade gainée de cuir, à la tour.', 'fait': sur(brigandine)},
    3: {'titre': 'Le gilet de liège', 'texte': 'Pavés de liège bridés de corde, peau de phoque ; bonnet à visière d\'os gravée.', 'fait': sur(liege_)}}}


VUES = {'jeu': {'main': 'fists', 'armure': 1, 'qui': 1, 'fond': 'ardoise', 'cap': -24, 'look': [0, 1.34, 0], 'half': 0.50},
        'groupe': [('r0_0', 0.40), ('r0_2', 0.60)],
        'rangs': [(880, [porte(-24, [0, 0.93, 0], 1.03, large=0.72), porte(156, [0, 0.93, 0], 1.03, large=0.72), porte(-34, [0, 1.36, 0], 0.50, large=1.10)]),
                  (560, [porte(-28, [0, 1.665, 0], 0.235), porte(-118, [0, 1.665, 0], 0.235), porte(-62, [0.20, 1.16, 0], 0.30), porte(-10, [0, 0.93, 0], 0.27)])]}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
