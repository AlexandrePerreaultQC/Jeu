"""68. L'armure de niveau 2 : la cotte du corbeau, la demi-armure du guet, la cuirasse d'écailles.
python e68_armure_acier.py <dossier> [choix] [brouillon]   (pièces : torse, taille, casque, epaule, canon, cuisse ; voir armure.py)"""
from armure import *  # noqa: F401,F403
from e66_carquois import barbes

ARGENT_MAT = ((104, 100, 93), (184, 178, 165))                           # l'argent, tel que le moteur le rend sans bleuir
MAILLE = ((84, 81, 76), (13, 12, 12))
BLEU, BLEUTE = (32, 33, 37), (70, 73, 79)                                # le cuir gris-bleu des forgerons du nord


def cotte(e, m):
    """Une cotte de mailles, un pectoral corroyé au corbeau d'argent, un manteau de loup ; heaume à lunettes et camail."""
    b = Buste(m)
    g = Gilet(m, b, 0.010, bas=0.925, aisselle=1.205, aise=0.014, large=(0.186, 0.170, 0.168, 0.182))
    bag = L.Kitbag()
    g.etoffe(bag, 'metal_maille')
    e.add('torse', bag, 'cotte', 60)
    # le pectoral et ses quatre courroies
    c = np.asarray(m.env.front(0.0, 1.232), float) - Z * 0.026
    n_ = L.unit(np.array([0, 0.10, -1.0]))
    bag = L.Kitbag()
    disque(bag, 'metal_pectoral', c, n_, Y, 0.080, 0.012, 0.005, 26, 'metal_argent', 0.0040)
    for s in (-1, 1):
        way = [m.env.front(s * 0.050, 1.285), m.env.front(s * 0.088, 1.352), m.env.top(s * 0.115, -0.050), m.env.top(s * 0.118, 0.030), m.env.back(s * 0.085, 1.370), m.env.back(s * 0.030, 1.265)]
        sangle(bag, 'cuir_sangle', m.env, way, 0.032, 0.0045, 0.015, 15)
        way = [m.env.front(s * 0.052, 1.182), m.env.front(s * 0.105, 1.130), m.env.around(1.090, s * 1.25), m.env.around(1.090, s * 1.90), m.env.back(s * 0.110, 1.140), m.env.back(s * 0.030, 1.215)]
        sangle(bag, 'cuir_sangle', m.env, way, 0.032, 0.0045, 0.015, 15)
        for x, y in ((0.056, 1.288), (0.058, 1.178)):
            K.dome(bag, 'metal_argent', np.asarray(m.env.front(s * x, y), float) - Z * 0.0215, -Z + X * s * 0.2, 0.0088, 0.6, 9, 2)
    k = np.asarray(m.env.back(0.0, 1.240), float) + Z * 0.020
    K.closed_tube(bag, 'metal_argent', [k + X * math.cos(q) * 0.036 + Y * math.sin(q) * 0.036 for q in np.arange(16) / 16 * math.tau], 0.0050, 6, Z)
    e.add('torse', bag, 'pectoral', 45)
    # le manteau de loup, deux broches rondes et leur chaîne
    P_, N_ = pelerine(m, (0.074, 0.098, 0.124, 0.152, 0.180), (0.026, 0.034, 0.033, 0.030, 0.020), 40, forme=lambda a: 1 - 0.44 * math.cos(a) ** 2)
    toison(e, 'torse', 'manteau', P_, N_, (0.0, 0.6, 1.2, 1.8, 2.4, 3.0, 3.5), 0.056, 0.0130, out=0.30, stray=0.9, seed=4)
    fourrure(e, 'torse', 'cou', P_[0] + [0, 0.002, 0], 0.0170, way=N_[0] * [1, 0, 1] - Y * 0.5, closed=True, rows=(-0.6, 0.2, 1.0, 1.7), back=1, teeth=0.0130, seed=5)
    bag = L.Kitbag()
    pins = []
    for s in (-1, 1):
        p = np.asarray(m.env.front(s * 0.070, 1.392), float) + [0, 0, -0.040]
        nn = L.unit(np.array([s * 0.35, 0.45, -1.0]))
        disque(bag, 'metal_broche_%s' % ('g' if s < 0 else 'd'), p, nn, Y, 0.0250, 0.006, 0.004, 16, 'metal_argent', 0.0026)
        pins.append((p, nn))
    a_, b_ = pins[0][0], pins[1][0]
    t = np.linspace(0, 1, 9)[:, None]
    for sag in (0.020, 0.042):
        chaine(bag, 'metal_argent', a_ * (1 - t) + b_ * t - Y * (4 * t * (1 - t)) * sag - Z * 0.008 - Z * 0.010 * (4 * t * (1 - t)), 0.0145, 0.0017, 4, 8)
    e.add('torse', bag, 'broches', 45)

    # la jupe de mailles à pointes, un ceinturon à plaques
    bag = L.Kitbag()
    for a0, a1 in ((0.06, math.pi - 0.05), (math.pi + 0.05, math.tau - 0.06)):
        dent = lambda a, a0=a0, a1=a1: 0.722 - 0.026 * (1 - abs(((a - a0) / (a1 - a0) * 6) % 1 * 2 - 1))
        bandeau(bag, 'metal_maille_jupe', b.at, 0.935, dent, 24, (0.009, 0.014, 0.024, 0.036), levre=0.004, tour=(a0, a1))
    e.add('taille', bag, 'jupe', 60)
    ceinture(e, b, 0.950, 0.030, 'cuir_ceinture', off=0.014)
    bag = L.Kitbag()
    for a in np.linspace(0.50, math.tau - 0.50, 12):
        G = np.array([[b.at(0.950 + dy, a + da, 0.0215 + 0.0012 * (da == 0)) for da in (-0.085, 0.0, 0.085)] for dy in (0.021, -0.021)])
        coque(bag, 'metal_plaque', G, thick=0.0032)
    boucle_ = b.at(0.950, 0.0, 0.0225)
    disque(bag, 'metal_boucle', boucle_, -Z, Y, 0.040, 0.007, 0.004, 20, 'metal_argent', 0.0036)
    for s in (-1, 1):
        CP.box(bag, 'metal_argent', b.at(0.950, s * 0.285, 0.0215), (0.0060, 0.0300, 0.0030), (X, Y, Z))
    e.add('taille', bag, 'plaques', 45)

    # l'épaule : la manche de mailles, une peau de loup par-dessus ; le canon à éclisses
    ep = Epaule(m, 0.011)
    G, _ = ep.nappe(-0.30, 1.62, 6, 1.34, 13)
    G[-1] = [ep.at(1.62 + 0.26 * (j % 2), 1.34 * u, 0.004) for j, u in enumerate(np.linspace(-1, 1, 13))]                     # le bas, à pointes
    bag = L.Kitbag()
    coque(bag, 'metal_maille_bras', G, thick=0.0035, dedans=ep.C)
    dent = lambda a: -0.178 - 0.020 * (1 - abs((a / math.tau * 7) % 1 * 2 - 1))
    bandeau(bag, 'metal_maille_bras', point_par_point(m.bras), -0.070, dent, 21, (0.0060, 0.0095, 0.0125), levre=0.004)
    e.add('epaule', bag, 'manche', 60)
    P_, N_ = ep.nappe(-0.32, 0.92, 5, lambda t: 1.10 - 0.25 * t, 11, 0.012)
    toison(e, 'epaule', 'peau', P_, N_, (0.0, 0.7, 1.4, 2.1, 2.8), 0.052, 0.0130, out=0.34, closed=False, stray=0.9, seed=6)
    bag = L.Kitbag()
    W.bracer(bag, 'cuir_brassard', m.bras, -0.318, -0.458, 0.0055, rows=4, sides=14, rim='cuir_passepoil')
    for q in (0.10, 0.75, 1.40, 2.05, 2.70):
        eclisse(bag, 'metal_eclisse', m.bras, q, -0.330, -0.448, 0.0095, None, demi=0.20)
    for y in (-0.352, -0.426):
        courroie(bag, 'cuir_sangle_canon', m.bras, y, 0.0080, 0.0140)
        p = m.bras(y, 0.42, 0.0175)
        K.buckle(bag, 'metal_argent', p, (math.sin(0.42), 0, -math.cos(0.42)), (math.cos(0.42), 0, math.sin(0.42)), 0.019, 0.024, 0.0021)
    e.add('canon', bag, 'brassard', 45)

    # le heaume : timbre corroyé, bandes tressées d'argent, lunettes, un corbeau couché sur la crête, un camail
    tim = Timbre(m.hd, (91.0, 108.0, 107.0), (143.0, -10.0), 0.54, 34.0, 10.0)
    bord = lambda a: 37.0 - 11.0 * (1 - math.cos(a))
    bag = L.Kitbag()
    tim.coque(bag, 'metal_timbre', bord, 32, 8)
    e.add('casque', bag, 'timbre', 60)
    bag = L.Kitbag()
    cercle_du_front(bag, 'metal_cercle', tim, bord, 20.0, 4.4, 34)
    line, nor, _ = tim.crete(56.0, 34.0, 18, 1.0)
    bande(bag, 'metal_arceau', line, nor, 0.0150, 0.0034)
    side = np.concatenate([tim.ligne(math.pi / 2, 40, 141, 8, 1.0), tim.ligne(-math.pi / 2, 141, 40, 8, 1.0)])
    nor2 = np.concatenate([[tim.normale(y, s * math.pi / 2) for y in np.linspace(*q, 8)] for s, q in ((1, (40, 140)), (-1, (140, 40)))]).reshape(-1, 3)
    bande(bag, 'metal_arceau', side, nor2, 0.0150, 0.0030)
    e.add('casque', bag, 'cercles', 45)
    lunettes(e, m, 'metal_lunettes', 'metal_lunettes')
    bag = L.Kitbag()                                                            # le corbeau de la crête : queue derrière, tête au front, bec sur le nasal
    P2, N2, _ = tim.crete(92.0, 96.0, 15, 4.0)
    P2, N2 = P2[::-1], N2[::-1]
    tete = [tim.at(83.0, 0.0, 10.0), tim.at(74.0, 0.0, 15.0), tim.at(64.0, 0.0, 14.0), tim.at(50.0, 0.0, 8.0)]
    P3 = np.concatenate([P2, tete])
    N3 = np.concatenate([N2, np.repeat(tim.normale(74.0, 0.0).reshape(1, 3), 4, 0)])
    s = L.arc_length(P3) / L.arc_length(P3)[-1]
    J.section(bag, 'metal_corbeau', P3, np.interp(s, [0, 0.10, 0.45, 0.70, 0.80, 0.88, 0.94, 1.0], [0.0100, 0.0125, 0.0105, 0.0085, 0.0110, 0.0105, 0.0055, 0.0012]), np.interp(s, [0, 0.10, 0.45, 0.70, 0.80, 0.88, 0.94, 1.0], [0.0020, 0.0040, 0.0085, 0.0075, 0.0105, 0.0098, 0.0060, 0.0014]), N3, 8)
    for q in (-1, 1):                                                           # ses ailes, couchées de chaque côté du timbre
        for j in range(5):
            u = np.linspace(0, 1, 6)
            ys, as_ = 80.0 + 9.0 * j - (10.0 - 4.5 * j) * u + 9.0 * np.sin(u * math.pi) * (1 - 0.12 * j), q * (0.10 + (1.42 - 0.17 * j) * u)
            wide = np.interp(u, [0, 0.35, 0.8, 1.0], [5.5, 7.0, 5.5, 0.8])
            coque(bag, 'metal_corbeau', np.array([[tim.at(y_ + k * w_ * (1 - 0.15 * j), a_, 2.6 + 0.55 * (4 - j) + 1.3 * (k == 0)) for y_, a_, w_ in zip(ys, as_, wide)] for k in (1, 0, -1)]), thick=0.0016, dedans=m.hd.at(0, 60, 0))
        K.dome(bag, 'metal_oeil', tim.at(79.0, 0.0, 13.5) + X * q * 0.0100, X * q - Z * 0.4 + Y * 0.2, 0.0032, 0.7, 7, 2)
    e.add('casque', bag, 'corbeau', 60)
    bag = L.Kitbag()                                                            # le camail, ouvert sur le visage
    a = np.linspace(1.10, math.tau - 1.10, 23)
    G = np.array([tim.at(np.array([bord(q) + 6 for q in a]) * (1 - t) + low * t, a, -1.0 + k) for t, low, k in ((0.0, 0, 0.0), (0.33, -90, 1.0), (0.68, -98, 0.0), (1.0, -104, 4.0))])
    coque(bag, 'metal_maille_camail', G, thick=0.0040, dedans=m.hd.at(0, -20, 0))
    e.add('casque', bag, 'camail', 60)

    # les dessins : le corbeau du pectoral, les tresses
    oiseau = De.Dessin(0.17, 0.17, -0.085, -0.085, 0.00022)
    De.corbeau_eploye(oiseau, lambda q: np.asarray(q, float) * 0.0555 + [0, 0.0045], 0.95)
    rond_ = math.tau * 0.0685
    tresse = De.Dessin(rond_ + 0.04, 0.03, -0.02, -0.015, 0.0002)
    tresse.knot([p_ + [rond_ / 2, 0] for p_ in De.plait(rond_, 0.0125, 22, 2, 2)], 0.0026, 0.0008)
    frise = De.Dessin(0.72, 0.034, -0.02, -0.017, 0.00022)
    frise.knot([p_ + [0.34, 0] for p_ in De.plait(0.68, 0.0105, 26, 2, 2)], 0.0024, 0.0008)
    noeud = De.Dessin(0.06, 0.06, -0.03, -0.03, 0.0002)
    noeud.knot([De.triquetra(0.0180)], 0.0030, 0.0009)
    a_plat = plan(c, n_)

    def pectoral(t):
        x, y = a_plat(t.P)
        r, q = np.hypot(x, y), np.arctan2(y, x)
        c_, h = corroye(t, ((q / math.tau * 10) % 1 - 0.5) * 0.030, r, 0.016, 0.98, 1, 0.034, (48, 46, 44), (104, 100, 95), 1, ((66, 64, 61), (132, 128, 121)), 3.0)
        fond = L.step(0.0600, 0.0585, r)
        sombre, h2 = fer(t, (30, 29, 30), (66, 64, 63), 2, 0.05, 0.6)
        c_ = L.mix(c_, sombre, fond)
        m_ = np.maximum(oiseau.read(x, y), np.maximum(L.step(0.0011, 0.0007, np.abs(r - 0.0600)), L.step(0.0011, 0.0007, np.abs(r - 0.0770))))
        m_ = np.maximum(m_, tresse.read((q / math.tau % 1) * rond_, r - 0.0685))
        return incruster(t, c_, h * (1 - fond) + h2 * fond, m_ * (t.N[:, 2] < -0.3), ARGENT_MAT, 3, worn=0.12)

    def broche(at, nn, seed, zoom=1.0):
        lire = plan(at, nn)

        def peint_(t):
            x, y = lire(t.P)
            c_, h = fer(t, (34, 33, 33), (76, 74, 72), seed, 0.04, 0.4)
            return incruster(t, c_, h, noeud.read(x / zoom, y / zoom), ARGENT_MAT, seed, worn=0.10)
        return peint_

    def timbre(t):
        x, y, f = m.hd.local(t.P)
        q = np.arctan2(x, f + 5) / (math.pi / 2)
        q = (q - np.floor(q) - 0.5) * (math.pi / 2)
        return corroye(t, q * np.hypot(x, f) / 1000 * 1.17, y / 1000, 0.075, 0.96, 5, 0.040, (58, 55, 52), (98, 94, 88), 5, ((66, 64, 61), (132, 128, 121)), 4.0)

    def bandeau_(d0, s0, seed):
        def peint_(t):
            c_, h = fer(t, (34, 33, 33), (78, 76, 73), seed, 0.06, 0.4)
            u, v = (t.V, t.S - s0) if d0 == 'V' else (t.S, t.V)
            return incruster(t, c_, h, np.maximum(frise.read(u % 0.68, v), L.step(0.0010, 0.0006, np.abs(np.abs(v) - 0.0088))), ARGENT_MAT, seed, worn=0.14)
        return peint_

    def corbeau_(t):
        c_, h = poli(t, (36, 35, 36), (88, 86, 84), 8, (18, 18, 20), 0.4)
        k = np.abs(((t.S / 0.0085 + 0.5 * (np.floor(t.V / 0.0070) % 2)) % 1) - 0.5)       # des plumes couchées
        return L.mix(c_, (26, 28, 34), L.step(0.40, 0.48, k) * 0.7 * (t.S < 0.20)), h
    maille_ = lambda s, axe=(0, 2), r=0.09, c=0.0: (lambda t: Mt.mail(Q.with_coords(t, -t.P[:, 1], np.arctan2(t.P[:, axe[0]], -(t.P[:, axe[1]] - c)) * r), *MAILLE, 0.0105, s, 0.10, 1.35))

    def cotte_(t):
        S, V_ = autour(t)
        return Mt.mail(Q.with_coords(t, S, V_), *MAILLE, 0.0105, 9, 0.10, 1.35)
    argent = lambda s: (lambda t: poli(t, (92, 88, 82), (168, 162, 150), s, (34, 33, 33), 0.45))
    e.recipes.update({
        'metal_maille': cotte_, 'metal_maille_jupe': maille_(10, r=0.225), 'metal_maille_bras': maille_(11, r=0.085), 'metal_maille_camail': maille_(12, r=0.105), 'metal_pectoral': pectoral, 'metal_broche_g': broche(*pins[0], 13), 'metal_broche_d': broche(*pins[1], 14),
        'metal_argent': argent(15), 'metal_boucle': broche(boucle_, -Z, 16, 1.55), 'metal_plaque': lambda t: corroye(t, t.V - 0.015, t.S, 0.016, 0.9, 2, 0.026, (52, 50, 47), (104, 100, 94), 17, ((66, 64, 61), (138, 133, 125)), 2.0),
        'cuir_sangle': lambda t: Mt.leather(t, BLEU, BLEUTE, 0.032, stitch=0.010, thread=(150, 146, 132), seed=18), 'cuir_ceinture': lambda t: Mt.leather(t, BLEU, BLEUTE, 0.0, stitch=0.0, seed=19), 'cuir_brassard': lambda t: cuir(t, BLEU, BLEUTE, 20),
        'cuir_passepoil': lambda t: cuir(t, (28, 28, 31), (62, 64, 70), 21), 'cuir_sangle_canon': lambda t: cuir(t, (46, 32, 24), (100, 70, 46), 22), 'metal_eclisse': lambda t: corroye(t, t.V - 0.011, t.S, 0.012, 0.8, 2, 0.028, (52, 50, 47), (104, 100, 94), 23, ((66, 64, 61), (138, 133, 125)), 2.0),
        'metal_timbre': timbre, 'metal_cercle': bandeau_('V', 0.0150, 24), 'metal_arceau': bandeau_('S', 0.0, 25), 'metal_lunettes': lambda t: poli(t, (40, 38, 37), (96, 93, 88), 26, (20, 20, 21), 0.45), 'metal_corbeau': corbeau_, 'metal_oeil': lambda t: poli(t, *CUIVRE, 27),
        'cuir_doublure': lambda t: cuir(t, (34, 30, 28), (74, 64, 56), 28)})
    e.fine.update({'cuir_doublure': 0.35, 'metal_pectoral': 1.5, 'metal_broche_g': 1.3, 'metal_broche_d': 1.3, 'metal_cercle': 1.2, 'metal_argent': 0.7})


def demi(e, m):
    """Plastron d'acier à arête bordé de laiton sur un gambison rouge ; épaulières à lames, salade à visière levée."""
    b = Buste(m)
    g = Gilet(m, b, 0.012, bas=0.945, aisselle=1.205, aise=0.008, large=(0.168, 0.152, 0.148, 0.152))
    bag = L.Kitbag()
    F0, D0 = cuirasse(g, 0, bombe=0.026, arete=0.008), cuirasse(g, 1, bombe=0.012, arete=0.0, creux=0.005)
    coque(bag, 'metal_plastron', F0, thick=0.0042, rim='metal_laiton', r=0.0044, dedans=(0, 1.15, 0.0))
    coque(bag, 'metal_dossiere', D0, thick=0.0042, rim='metal_laiton', r=0.0040, dedans=(0, 1.15, 0.0))
    e.add('torse', bag, 'plates', 50)
    bag = L.Kitbag()
    for s in (-1, 1):                                                          # les courroies d'épaule et de flanc
        i, j = (7 + s * 5), (7 - s * 5)
        way = [F0[1, i], F0[0, i] + [0, 0.006, -0.002], np.asarray(m.env.top(s * 0.105, -0.004), float) + Y * 0.021, D0[0, j] + [0, 0.006, 0.002], D0[1, j]]
        nor = [(0, 0.6, -1), (0, 1, -0.8), (0, 1, 0), (0, 1, 0.8), (0, 0.6, 1)]
        bande(bag, 'cuir_courroie', way, nor, 0.0150, 0.0050, 11)
        K.buckle(bag, 'metal_laiton', way[0] + np.array([0, 0.012, -0.006]), (0, 0.5, -1), (0, 1, 0.4), 0.030, 0.036, 0.0027)
        for y in (1.115, 1.010):
            way = [b.at(y, s * q, 0.0250 - 0.004 * abs(q - 1.57)) for q in np.linspace(1.18, 1.96, 6)]
            bande(bag, 'cuir_courroie', way, [L.unit(p * [1, 0, 1]) for p in way], 0.0115, 0.0040)
            K.buckle(bag, 'metal_laiton', b.at(y, s * 1.30, 0.0280), L.unit(b.at(y, s * 1.30) * [1, 0, 1]), np.cross(Y, b.at(y, s * 1.30)), 0.024, 0.030, 0.0023)
    e.add('torse', bag, 'courroies', 45)
    bag = L.Kitbag()                                                            # le gorgerin
    P_, N_ = pelerine(m, (0.082, 0.100, 0.120, 0.138), (0.025, 0.031, 0.035, 0.036), 32)
    S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P_, axis=0), axis=2).mean(1))])
    bag.grid('metal_gorgerin', np.concatenate([P_, [P_[-1] - N_[-1] * 0.006]]), np.append(S, S[-1] + 0.006), L.arc_length(np.vstack([P_[2], P_[2][:1]])), closed=True)
    bag.droit = {'metal_gorgerin'}
    K.closed_tube(bag, 'metal_laiton', P_[-1], 0.0036, 5, None)
    ruche = collerette(bag, 'metal_col', P_[0] - Y * 0.004, 0.044, 0.010, 0.006, pied=0.006)
    K.closed_tube(bag, 'metal_laiton', ruche, 0.0042, 5, Y)
    clous(bag, 'metal_laiton', SimpleNamespace(at=lambda y, q, o: sur_nappe(P_, 2.45, (q % math.tau) / math.tau * 32, o)), 0.0, np.arange(12) / 12 * math.tau + 0.26, 0.0006, 0.0042, 6)
    e.add('torse', bag, 'gorgerin', 45)

    # la braconnière : trois lames d'acier, une jupe matelassée rouge
    bag = L.Kitbag()
    for a0, a1 in ((0.05, math.pi - 0.04), (math.pi + 0.04, math.tau - 0.05)):
        bandeau(bag, 'laine_gambison', b.at, 0.900, 0.690, 20, (0.006, 0.015, 0.025, 0.033), levre=0.009, tour=(a0, a1))
        L.tube(bag, 'cuir_lisere', [b.at(0.692, a, 0.0315) for a in np.linspace(a0, a1, 18)], 0.0044, 5)
    e.add('taille', bag, 'jupe', 60)
    bag = L.Kitbag()
    for top, low, o in ((0.962, 0.914, 0.0095), (0.922, 0.866, 0.0140), (0.874, 0.814, 0.0190)):
        bandeau(bag, 'metal_lame', b.at, top, low, 36, (o, o + 0.0035, o + 0.0060), levre=0.005)
        K.closed_tube(bag, 'metal_laiton', [b.at(low + 0.002, a, o + 0.0065) for a in np.arange(36) / 36 * math.tau], 0.0030, 4, Y)
    clous(bag, 'metal_laiton', b, 0.898, np.linspace(0.35, math.tau - 0.35, 10), 0.0195, 0.0046, 6)
    e.add('taille', bag, 'lames', 45)
    # les tassettes, pendues à leurs courroies
    bag = L.Kitbag()
    for j, (y0, y1, o) in enumerate(((0.842, 0.786, 0.0295), (0.798, 0.734, 0.0315), (0.746, 0.672, 0.0335))):
        G = tassette(b, y0, y1, 0.13 + 0.02 * j, 1.30 - 0.05 * j, o, 0.0060, 4, 9, 0.0060, 0.014 if j == 2 else 0.004)
        coque(bag, 'metal_tassette', G, thick=0.0034, rim='metal_laiton' if j == 2 else None, r=0.0034, dedans=(0.0, -0.10, 0.05))
        if j < 2:
            L.tube(bag, 'metal_laiton', G[-1], 0.0026, 4)
        for i in (1, -2):
            K.dome(bag, 'metal_laiton', G[1, i], L.unit((G[1, i] + np.array(A.HIP)) * [1, 0, 1]), 0.0050, 0.6, 7, 1)
    for u in (0.36, 1.04):
        n_ = np.array([math.sin(u), 0.0, -math.cos(u)])
        way = [b.at(y, u, o) - np.array(A.HIP) for y, o in ((0.866, 0.0270), (0.842, 0.0345), (0.820, 0.0365))]
        bande(bag, 'cuir_courroie', way, n_ + Y * 0.1, 0.0100, 0.0040, 5)
        K.buckle(bag, 'metal_laiton', way[1] + n_ * 0.003, n_, Y, 0.022, 0.026, 0.0022)
    e.add('cuisse', bag, 'tassette', 45)

    # l'épaulière à cinq lames, le canon et sa cubitière
    ep = Epaule(m, 0.012)
    bag = L.Kitbag()
    ep.lames(bag, 'metal_epaule', (-0.32, 0.42, 0.80, 1.16, 1.52, 1.92), 1.26, 10, 'metal_laiton', arete=0.004)
    e.add('epaule', bag, 'lames', 45)
    bag = L.Kitbag()
    a = np.arange(16) / 16 * math.tau
    ys = np.array([-0.296, -0.304, -0.345, -0.400, -0.440, -0.458])
    ev = np.array([0.0110, 0.0075, 0.0085, 0.0075, 0.0085, 0.0135])
    G = np.array([[m.bras(y, q, k + 0.0045 * math.exp(-((q - 1.57) / 0.22) ** 2)) for q in a] for y, k in zip(ys, ev)])
    S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=2).mean(1))])
    c_ = G.mean(1, keepdims=True)
    bag.grid('metal_canon', np.concatenate([G[:1] + (c_[:1] - G[:1]) * 0.12, G, G[-1:] + (c_[-1:] - G[-1:]) * 0.12]), np.concatenate([[-0.006], S, [S[-1] + 0.006]]), L.arc_length(np.vstack([G[2], G[2][:1]])), closed=True)
    for i in (0, -1):
        K.closed_tube(bag, 'metal_laiton', G[i], 0.0034, 5, Y)
    cubitiere(bag, 'metal_canon', m, 'metal_laiton')
    e.add('canon', bag, 'canon', 45)

    # la salade, sa visière levée, une plume au côté
    tim = Timbre(m.hd, (92.0, 110.0, 112.0), (141.0, -14.0), 0.50, 34.0, -24.0, 2.1, 3.0)
    tour = lambda a: abs((a + math.pi) % math.tau - math.pi)
    bord = lambda a: float(pchip([0, 0.60, 1.00, 1.50, 2.10, math.pi], [44.0, 40.0, 20.0, -16.0, -46.0, -66.0], np.array([tour(a)]))[0])
    bag = L.Kitbag()
    G = tim.coque(bag, 'metal_salade', bord, 34, 9, thick=4.0)
    e.add('casque', bag, 'timbre', 60)
    bag = L.Kitbag()
    K.closed_tube(bag, 'metal_laiton', G[-1], 0.0042, 6, None)
    a = np.arange(26) / 26 * math.tau
    K.closed_tube(bag, 'laine_matelas', tim.at(np.array([bord(x) for x in a]) - 1.0, a, -7.5), 0.0076, 6, None)
    u = np.linspace(-1.36, 1.36, 15)
    q = np.abs(u) / 1.36
    bec = np.exp(-(u / 0.34) ** 2)
    V0 = [tim.at(108.0 - 34.0 * q ** 2.2, u, 4.0), tim.at(92.0 - 28.0 * q ** 2.0, u, 6.5 + 3 * bec), tim.at(80.0 - 20.0 * q ** 2.0, u, 11.0 + 7 * bec), tim.at(68.0 - 11.0 * q ** 2.0, u, 15.5 + 14 * bec)]
    coque(bag, 'metal_visiere', np.array(V0), thick=0.0036, rim='metal_laiton', r=0.0032, dedans=m.hd.at(0, 20, 0))
    for s in (-1, 1):
        K.dome(bag, 'metal_laiton', tim.at(66.0, s * 1.30, 8.0), tim.normale(66.0, s * 1.30).reshape(3), 0.0115, 0.6, 10, 2)
        p = [m.hd.at(s * x, y, f) for x, y, f in ((84, -14, 6), (76, -52, 14), (62, -92, 30))]
        bande(bag, 'cuir_courroie', p, (s, 0, 0), 0.0085, 0.0032, 5)
    for x in np.linspace(1.6, math.tau - 1.6, 9):
        K.dome(bag, 'metal_laiton', tim.at(bord(x) + 11, x, 1.0), tim.normale(bord(x) + 11, x).reshape(3), 0.0042, 0.6, 6, 1)
    foot = tim.at(74.0, 2.20, 3.0)
    way = L.unit(np.array([0.30, 0.80, 0.62]))
    O.lathe(bag, 'metal_laiton', foot, way, [(0.0110, -0.010), (0.0105, 0.004), (0.0080, 0.012), (0.0088, 0.030), (0.0070, 0.032)], 8, X)
    e.add('casque', bag, 'laitons', 45)
    bag = L.Kitbag()
    for bend, long, d in ((0.055, 0.215, 0.0), (0.085, 0.175, 0.30), (0.030, 0.165, -0.28)):
        w_ = L.unit(way + np.array([0.05, 0.0, 0.5 * d]) + X * 0.2 * d)
        panache(bag, 'plume_rouge', foot + way * 0.022, w_, X, long, 0.050, bend)
    e.add('casque', bag, 'plumes', 80, sheets=('plume_rouge',))

    grav = De.Dessin(0.46, 0.030, -0.23, -0.015, 0.0003)                              # un rinceau gravé le long des bords
    for k in range(14):
        x0, s = -0.21 + 0.030 * k, 1 if k % 2 else -1
        grav.stroke(De.spiral(x0, 0.0008 * s, 0.0085, 1.3, math.pi / 2 * s, s), np.linspace(0.0011, 0.0006, 70))
        grav.stroke(De.curve([(x0 - 0.0010, -0.0085 * s), (x0 + 0.014, -0.0105 * s), (x0 + 0.030, 0.0085 * s)], 20), 0.0009)

    def plastron(t):
        c_, h = plate(t, 41, meule='z')
        x, y = t.P[:, 0], t.P[:, 1]
        k = L.step(0.0165, 0.0150, np.abs(x)) * (y < 1.38) * (y > 0.965)                   # la bande gravée du milieu, et deux filets vers les épaules
        fond = np.tile(np.array([(58, 60, 66)], F), (len(x), 1))
        g_ = grav.read(((y * 1.0) % 0.42) - 0.21, x)
        c_ = L.mix(c_, fond * 0.62, k * (1 - g_) * 0.62)
        c_ = L.mix(c_, L.mix(*LAITON_MAT, 0.75 + 0 * x), k * g_ * 0.75)
        for d in (np.abs(np.abs(x) - 0.0165), np.abs(np.abs(x) - 0.030 - 0.30 * np.maximum(y - 1.10, 0)), np.abs(np.abs(x) - 0.036 - 0.30 * np.maximum(y - 1.10, 0))):
            c_ = c_ * (1 - 0.45 * L.step(0.0011, 0.0006, d))[:, None]
        return c_, h

    def lame_acier(seed, filet=0.0):
        def peint_(t):
            c_, h = plate(t, seed, meule='x')
            if filet:
                c_ = c_ * (1 - 0.45 * L.step(0.0010, 0.0005, np.abs(t.S - filet)))[:, None]
            return c_, h
        return peint_

    def tass(t):
        c_, h = plate(t, 47, meule='z')
        y = t.P[:, 1] + 0.82
        k = L.step(0.0140, 0.0125, np.abs(y - 0.725))
        q_ = np.arctan2(t.P[:, 0] + 0.115, -t.P[:, 2]) * 0.20
        g_ = grav.read(((q_ + 0.21) % 0.42) - 0.21, y - 0.725)
        c_ = L.mix(c_, (36, 35, 35), k * (1 - g_) * 0.62)
        return L.mix(c_, L.mix(*LAITON_MAT, 0.75 + 0 * y), k * g_ * 0.75), h

    def visiere(t):
        c_, h = plate(t, 48, meule='x')
        x, y, f = m.hd.local(t.P)
        q_ = np.arctan2(x, f)
        vue = L.step(1.0, 0.6, np.abs(y - (84.0 - 20 * (q_ / 1.36) ** 2)) / 3.6) * (np.abs(q_) < 0.86) * (np.abs(q_) > 0.10)          # la fente des yeux, et les trous du souffle
        trous = np.zeros(len(x), F)
        for i in range(4):
            for j in range(5):
                trous = np.maximum(trous, L.step(1.7, 1.2, np.hypot(np.abs(x) - 14 - 9 * j, y - 95 - 5.0 * i + 0.30 * j * j * 1.0)))
        return L.mix(c_, (22, 22, 26), np.maximum(vue, trous * 0.9)), h - 0.0006 * vue
    def plumet(t):
        d = np.abs((((t.S + t.V * 1.3) / 0.0030) % 1) - 0.5) * 2
        c_ = L.mix((44, 9, 10), (120, 30, 27), np.clip(t.V / 0.024 + 0.35 * bruit(t, 60, 2, 57), 0, 1)) * (0.74 + 0.30 * d)[:, None]
        return L.mix(c_, (150, 118, 88), L.step(0.0016, 0.0008, t.V)), 0 * d
    e.recipes.update({
        'metal_plastron': plastron, 'metal_dossiere': lame_acier(42), 'metal_gorgerin': lame_acier(43), 'metal_col': lame_acier(44), 'metal_lame': lame_acier(45), 'metal_epaule': lame_acier(46, 0.012), 'metal_tassette': tass, 'metal_canon': lame_acier(49), 'metal_salade': lame_acier(50), 'metal_visiere': visiere,
        'metal_laiton': lambda t: poli(t, *LAITON_MAT, 51, amount=0.42), 'cuir_courroie': lambda t: cuir(t, (52, 18, 16), (112, 42, 34), 52), 'cuir_lisere': lambda t: cuir(t, (34, 20, 17), (84, 50, 38), 53),
        'laine_gambison': lambda t: Mt.quilt(t, (84, 26, 25), 0.026, 54, thread=(150, 112, 80), puff=0.0030, wear=0.5, dirt=0.3), 'laine_matelas': lambda t: Mt.quilt(t, (142, 126, 98), 0.017, 55, puff=0.0020, wear=0.4), 'cuir_doublure': lambda t: cuir(t, (40, 32, 26), (88, 72, 56), 56),
        'plume_rouge': plumet})
    e.fine.update({'cuir_doublure': 0.35, 'metal_plastron': 1.2, 'metal_visiere': 1.3})


def ecailles_(e, m):
    """Des écailles de bronze vert-de-gris, un hausse-col d'os gravé, deux coquilles aux épaules ; heaume-poisson à nageoire."""
    b = Buste(m)
    n, w = 26, 0.040
    bag = L.Kitbag()
    for j, top in enumerate((1.250, 1.180, 1.110, 1.040, 0.970)):
        bandeau(bag, 'metal_ecaille', b.at, top, top - 0.080, 40, (0.0065, 0.0110, 0.0135), S=0.080, V=n * w, v0=0.5 * w * (j % 2))
    for side in (0.0, math.pi):
        for j, (top, demi_) in enumerate(((1.320, 1.04), (1.388, 0.86))):
            bandeau(bag, 'metal_ecaille', b.at, top, top - 0.080, 13, (0.0070 + 0.001 * j, 0.0115 + 0.001 * j, 0.0140 + 0.001 * j), S=0.080, V=round(demi_ * 8) * w, v0=(round(demi_ * 8) % 2) * w / 2, tour=(side - demi_, side + demi_), bout='corde_bord')
    e.add('torse', bag, 'ecailles', 40)
    bag = L.Kitbag()
    for s in (-1, 1):                                                          # les bretelles de corde tressée
        for d in (-0.0095, 0.0095):
            way = [m.env.front(s * 0.100 + d, 1.340), m.env.front(s * 0.108 + d, 1.392), m.env.top(s * 0.118 + d, -0.030), m.env.top(s * 0.120 + d, 0.030), m.env.back(s * 0.108 + d, 1.400), m.env.back(s * 0.100 + d, 1.335)]
            line = poser(m.env, K.resample(L.spline(np.array(way, float), 40), 13), 0.0105)
            K.rope(bag, 'corde', line, 0.0088, sides=6)
    e.add('torse', bag, 'bretelles', 60)
    # le hausse-col : un croissant d'os bordé de bronze, gravé d'une baleine, des dents de cachalot dessous
    P_, N_ = pelerine(m, tuple(np.linspace(0.080, 0.136, 6)), 0.024, 40, forme=lambda a: 1.0)
    k = np.arange(-10, 11)
    pan = lambda i, j: sur_nappe(P_, np.clip(i * math.sqrt(max(1 - 0.92 * (abs(j) / 10) ** 2.6, 0.02)) + 0.15, 0, 5) * 0.98, (j * 1.0) % 40, 0.005 + 0.004 * math.sin(i / 5 * math.pi))
    G = np.array([[pan(i, j) for j in k] for i in np.linspace(0, 5, 6)])
    bag = L.Kitbag()
    coque(bag, 'os_hausse_col', G, thick=0.0060, rim='metal_bord', r=0.0034, dedans=(0, 1.40, 0.02))
    K.rope(bag, 'corde', [sur_nappe(P_, 0.35, j % 40, 0.008) for j in np.linspace(9.8, 30.2, 11)], 0.0070, sides=5)
    for j, l_ in ((-5, 0.030), (-3, 0.036), (-1, 0.042), (1, 0.042), (3, 0.036), (5, 0.030)):
        q0 = pan(5.0, j)
        out = L.unit(np.array([q0[0] * 1.2, 0.0, q0[2]]))
        dent(bag, 'os_dent', q0 + out * 0.004 + Y * 0.002, -Y + out * 0.55, l_, 0.0078, -0.006, out)
        K.ball(bag, 'corde_noeud', q0 + out * 0.003 + Y * 0.001, 0.0072, Y, 3, 7)
    e.add('torse', bag, 'hausse_col', 50)

    # la taille : un cordage, trois crocs de bronze, des pans d'écailles
    bag = L.Kitbag()
    for top, low, out in ((0.925, 0.842, 0.011), (0.856, 0.770, 0.019), (0.784, 0.700, 0.030)):
        for a0, a1 in ((0.08, 1.46), (1.62, 3.05), (3.23, 4.66), (4.82, math.tau - 0.08)):
            bandeau(bag, 'metal_ecaille', b.at, top, low, 9, (out, out + 0.008, out + 0.013), S=0.080, V=7 * w, tour=(a0, a1))
    e.add('taille', bag, 'pans', 40)
    bag = L.Kitbag()
    q = np.arange(30) / 30 * math.tau
    for y, o in ((0.962, 0.0165), (0.940, 0.0175)):
        K.closed_tube(bag, 'corde', [b.at(y, x, o) for x in q], 0.0120, 6, Y, ref=K.CORD)
    p = b.at(0.951, 0.0, 0.031)
    poisson(bag, 'metal_poisson', p, -Z, X, 0.105, 0.042)
    for a in (0.95, 1.10, 1.25):
        c_ = b.at(0.905 - 0.012 * (a == 1.10), a, 0.036)
        u = np.array([math.sin(a), 0, -math.cos(a)])
        dent(bag, 'os_dent', c_, -Y + u * 0.10, 0.062, 0.0125, 0.012, u, 8)
        K.closed_tube(bag, 'metal_bord', [c_ - Y * 0.006 + (X * math.cos(q_) + Z * math.sin(q_)) * 0.0122 for q_ in np.arange(8) / 8 * math.tau], 0.0026, 5, Y)
        K.rope(bag, 'corde', [c_ + Y * 0.002, b.at(0.945, a, 0.028)], 0.0040, 3, 4)
    e.add('taille', bag, 'corde', 55)

    # les coquilles des épaules sur un rang d'écailles ; le canon de bronze à nageoire
    ep = Epaule(m, 0.012)
    bag = L.Kitbag()
    G, _ = ep.nappe(1.05, 2.15, 4, 1.24, 10, lambda t: 0.004 + 0.010 * t)
    coque(bag, 'metal_ecaille', G, np.linspace(0, 0.080, 4), np.linspace(0, 6 * w, 10), 0.0045)
    coquille(bag, 'os_coquille', lambda k, x, o: ep.at(-0.42 + 1.96 * k * math.cos(x), 1.36 * k * math.sin(x), 0.014 + o), cotes=9, relief=0.0075, bombe=0.013, dedans=ep.C)
    e.add('epaule', bag, 'coquille', 50)
    bag = L.Kitbag()
    a = np.arange(14) / 14 * math.tau
    ys, ev = np.array([-0.312, -0.322, -0.385, -0.444, -0.458]), np.array([0.0105, 0.0065, 0.0075, 0.0065, 0.0115])
    G = np.array([[m.bras(y, q, k) for q in a] for y, k in zip(ys, ev)])
    S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=2).mean(1))])
    c_ = G.mean(1, keepdims=True)
    bag.grid('metal_brassard', np.concatenate([G[:1] + (c_[:1] - G[:1]) * 0.12, G, G[-1:] + (c_[-1:] - G[-1:]) * 0.12]), np.concatenate([[-0.006], S, [S[-1] + 0.006]]), L.arc_length(np.vstack([G[2], G[2][:1]])), closed=True)
    for y in (-0.334, -0.346, -0.428, -0.440):
        K.closed_tube(bag, 'corde', [m.bras(y, x, 0.0105) for x in np.arange(12) / 12 * math.tau], 0.0056, 5, Y, ref=K.CORD)
    ys = np.linspace(-0.352, -0.424, 5)
    nageoire(bag, 'os_epine', 'corne_voile', [m.bras(y, 1.75, 0.0065) for y in ys], [(math.sin(1.75), 0.75, -math.cos(1.75))] * 5, (0.050, 0.056, 0.050, 0.040, 0.026), 0.0032)
    e.add('canon', bag, 'brassard', 50)

    # le heaume : des écailles, un cercle de vagues, un nasal, deux joues en queue de poisson, la nageoire en crête
    tim = Timbre(m.hd, (91.0, 108.0, 108.0), (138.0, -12.0), 0.52, 34.0, -4.0, 2.1)
    bord = lambda a: 40.0 - 19.0 * (1 - math.cos(a))
    bag = L.Kitbag()
    tim.coque(bag, 'metal_ecaille_casque', bord, 30, 8)
    e.add('casque', bag, 'timbre', 60)
    bag = L.Kitbag()
    cercle_du_front(bag, 'metal_cercle', tim, bord, 20.0, 4.6, 32)
    N0 = np.array([[m.hd.at(x * w_, y, f - 0.10 * (x * w_) ** 2) for x in (-1, 0, 1)] for y, w_, f in ((46, 10, 111), (26, 7.5, 114), (4, 7.5, 122), (-20, 9.5, 131), (-40, 11.5, 130))])
    coque(bag, 'metal_cercle', N0, thick=0.0040, dedans=m.hd.at(0, 0, 0))
    joues = []
    for s in (-1, 1):
        G = np.array([[tim.at(y, s * (1.42 + k * u), o) for u in np.linspace(-1, 1, 7)] for y, k, o in ((24, 0.40, 1.0), (-8, 0.27, -1.0), (-40, 0.26, -5.0), (-62, 0.42, -7.0))])
        G[-1] -= Y * 0.014 * (np.abs(np.linspace(-1, 1, 7)) ** 1.3)[:, None] * 1.0
        coque(bag, 'metal_joue', G, thick=0.0040, rim='metal_bord', r=0.0028, dedans=m.hd.at(0, -20, 0))
        joues.append(G)
        O.lathe(bag, 'metal_bord', tim.at(70.0, s * 0.82, 1.0), tim.normale(70.0, s * 0.82).reshape(3), [(0.0165, -0.002), (0.0160, 0.004), (0.0115, 0.0052)], 14, Y)
        K.dome(bag, 'verre_oeil', tim.at(70.0, s * 0.82, 2.0), tim.normale(70.0, s * 0.82).reshape(3), 0.0118, 0.75, 12, 3, base=1.0)
    for x in np.linspace(0, math.tau, 12, endpoint=False) + 0.26:
        K.dome(bag, 'metal_bord', tim.at(bord(x) + 9, x, 4.8), tim.normale(bord(x) + 9, x).reshape(3), 0.0044, 0.6, 6, 1)
    e.add('casque', bag, 'cercle', 45)
    bag = L.Kitbag()
    P2, N2, T2 = tim.crete(66.0, 52.0, 11, 1.0)
    longs = 0.012 + 0.072 * np.sin(np.linspace(0.10, 1.0, 11) ** 0.8 * math.pi) ** 0.9
    nageoire(bag, 'os_epine', 'corne_voile', P2, L.unit(N2 + T2 * 0.55), longs, 0.0036, creux=0.24)
    e.add('casque', bag, 'nageoire', 60)

    marin = De.Dessin(0.30, 0.10, -0.15, -0.05, 0.00025)
    le_long = lambda P0, L_, x0, y0: np.asarray(P0) * L_ / 1.88 + [x0, y0]
    baleine = De.curve([(0.0, 0.05), (0.18, 0.26), (0.50, 0.34), (0.95, 0.27), (1.30, 0.10), (1.52, 0.06), (1.70, 0.24), (1.80, 0.34), (1.78, 0.12), (1.88, -0.12), (1.66, -0.02), (1.48, -0.05), (1.20, -0.14), (0.80, -0.24), (0.40, -0.24), (0.10, -0.12)], 160, True)
    marin.stroke(le_long(baleine, 0.098, -0.050, 0.004), 0.0014, 1, True)
    marin.disk(-0.0365, 0.0062, 0.0014)
    for j in range(4):
        marin.stroke(le_long([(0.30 + 0.14 * j, -0.20), (0.36 + 0.14 * j, -0.05), (0.40 + 0.14 * j, 0.0)], 0.098, -0.050, 0.004), 0.0009)
    for row in range(3):
        q = np.linspace(-0.13, 0.13, 300)
        marin.stroke(np.stack([q, -0.021 - 0.0068 * row + 0.0030 * np.abs(np.sin(q * 100 + row * 0.8)) + 1.6 * q ** 2], 1), 0.0011)
    BRZ = ((62, 46, 29), (140, 106, 64))
    VERTS = ((40, 56, 50), (84, 104, 92))
    MOUSSE = ((38, 54, 48), (92, 112, 98), 0.80)

    def hausse(t):
        c_, h = os_(t, (118, 104, 82), (206, 190, 160), 61, axis=0)
        x, y = -t.P[:, 0], t.P[:, 1]
        arc_ = np.arctan2(t.P[:, 0], -(t.P[:, 2] - 0.012)) * -0.115
        return graver(t, c_, h, marin.read(arc_, y - 1.402), dark=(38, 30, 24), depth=0.0005)

    def bronze(seed, amount=0.45):
        return lambda t: vert(t, *BRZ, seed=seed, amount=amount, green=VERTS)

    def ecaille(t):
        return en_ecailles(t, vert(t, *BRZ, seed=62, amount=0.10, green=VERTS), w, 0.0314, mousse=MOUSSE)

    def ecaille_casque(t):
        x, y, f = m.hd.local(t.P)
        tour_ = np.arctan2(x, f + 6) * 0.105 * 1.17
        return en_ecailles(Q.with_coords(t, (150.0 - y) / 1000 * 1.17, tour_ * np.sqrt(np.clip((146.0 - y) / 105.0, 0.05, 1.0))), vert(t, *BRZ, seed=63, amount=0.10, green=VERTS), 0.030, 0.0215, mousse=MOUSSE)

    def cercle(t):
        c_, h = vert(t, *BRZ, seed=64, amount=0.16, green=VERTS)
        x, y, f = m.hd.local(t.P)
        q_ = np.arctan2(x, f)
        v = np.array(y) - (40.0 - 19.0 * (1 - np.cos(q_))) - 9.0
        k = L.step(1.3, 0.7, np.abs(v - 2.6 * np.sin(q_ * 26)) ) * (np.abs(v) < 9)
        return graver(t, c_, h, k, depth=0.0006)

    def coq(t):
        k = np.abs(((t.V / float(np.ptp(t.V) + 1e-6)) % 1) - 0.5)
        c_, h = os_(t, (132, 112, 90), (212, 194, 166), 65, axis=1, pores=0.3)
        onde = 0.5 + 0.5 * np.sin(t.S * 330 + 2.0 * bruit(t, 20, 2, 66))
        c_ = L.mix(c_, (128, 84, 62), L.step(0.72, 1.0, onde) * 0.42)                    # les stries de croissance
        return c_ * (1 - 0.40 * t.D)[:, None], h + 0.0003 * onde + 0 * k

    def voile(t):
        c_, h = corne(t, (34, 30, 30), (92, 72, 52), (150, 122, 84), 67, axis=1)
        f_ = np.abs(((t.V / 0.0042) % 1) - 0.5)
        return c_ * (0.74 + 0.40 * L.step(0.10, 0.42, f_))[:, None], h
    e.recipes.update({
        'metal_ecaille': ecaille, 'metal_ecaille_casque': ecaille_casque, 'metal_cercle': cercle, 'metal_joue': bronze(68, 0.26), 'metal_bord': bronze(69, 0.12), 'metal_brassard': bronze(70, 0.26), 'os_dent': lambda t: os_(t, (112, 98, 76), (202, 186, 154), 71, axis=1), 'metal_poisson': bronze(72, 0.24), 'os_hausse_col': hausse,
        'os_coquille': coq, 'os_epine': lambda t: os_(t, seed=73, axis=1), 'corne_voile': voile, 'cuir_doublure': lambda t: cuir(t, (44, 40, 38), (92, 84, 76), 74),
        'verre_oeil': lambda t: (L.mix((28, 18, 12), (176, 112, 38), np.clip(0.55 + 0.6 * bruit(t, 60, 2, 75) + 0.3 * t.U, 0, 1)), 0 * t.S)})
    for k_, k2 in (('corde', 1.0), ('corde_bord', 0.86), ('corde_noeud', 0.92)):
        e.cord(k_, tuple(int(x * k2) for x in (92, 74, 48)), tuple(int(x * k2) for x in (180, 152, 108)))
    e.fine.update({'cuir_doublure': 0.35, 'os_hausse_col': 1.5, 'corne_voile': 0.8})


CHOIX = {'numero': 68, 'element': "L'armure de niveau 2, en acier", 'choix': {
    1: {'titre': 'La cotte du corbeau', 'texte': "Mailles, manteau de loup, pectoral corroyé au corbeau d'argent ; heaume à lunettes et camail.", 'fait': sur(cotte)},
    2: {'titre': 'La demi-armure du guet', 'texte': "Plastron à arête bordé de laiton, gambison rouge, tassettes ; salade à visière levée.", 'fait': sur(demi)},
    3: {'titre': "La cuirasse d'écailles", 'texte': "Écailles de bronze vert-de-gris, hausse-col d'os gravé, coquilles aux épaules ; heaume à nageoire.", 'fait': sur(ecailles_)}}}


VUES = {'jeu': {'main': 'fists', 'armure': 2, 'qui': 1, 'fond': 'ardoise', 'cap': -24, 'look': [0, 1.34, 0], 'half': 0.50},
        'groupe': [('r0_0', 0.40), ('r0_2', 0.60)],
        'rangs': [(880, [porte(-24, [0, 0.93, 0], 1.03, large=0.72), porte(156, [0, 0.93, 0], 1.03, large=0.72), porte(-34, [0, 1.36, 0], 0.50, large=1.10)]),
                  (560, [porte(-28, [0, 1.665, 0], 0.235), porte(-118, [0, 1.665, 0], 0.235), porte(-62, [0.20, 1.16, 0], 0.30), porte(-10, [0, 0.90, 0], 0.27)])]}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
