"""72. Les bottes de niveau 3 : les ailes du corbeau, le courrier du roi, le poisson volant.
python e72_bottes_messager.py <dossier> [choix] [brouillon]   (pièces : botte, pied ; voir bottes.py)"""
from bottes import *  # noqa: F401,F403

FIN = (PROFIL[0], tuple(r - k for r, k in zip(PROFIL[1], (0.001, 0.0015, 0.002, 0.0015, 0.0008, 0.0, 0.0))))


def ailes(e):
    """Cuir noir ajusté, un col de plumes noires, un entrelacs d'argent ; à la cheville, une aile de corbeau en acier noirci, couchée par la course."""
    b = Botte(-0.100, FIN, loose=0.0, heel=0.012, sole=0.009, bumps=0.3, width=0.95, point=0.006)
    b.etoffe(e, 'cuir_botte')
    b.plaque(e, 'pied', 'bout', 'metal_bout', BOUT(0.150, 2.0), 0.0024, 240, 0.0009)
    b.plaque(e, 'botte', 'bande', 'metal_bande', entre(-0.214, -0.192), 0.0030, 360, 0.0008)
    rng = np.random.default_rng(7)
    for k, (y, n, long, off) in enumerate(((-0.142, 24, 0.046, 0.0026), (-0.122, 25, 0.044, 0.0046), (-0.103, 26, 0.040, 0.0066))):      # le col : trois rangs de plumes
        bag = L.Kitbag()
        for j in range(n):
            a = (j + 0.5 * (k % 2)) / n * math.tau + rng.uniform(-0.05, 0.05)
            d = np.array([math.sin(a), 0, -math.cos(a)])
            way = L.unit(-Y + d * (0.13 + 0.05 * k) + np.cross(Y, d) * rng.uniform(-0.13, 0.13))
            plume(bag, 'plume_noire', b.tige(y, a, off), way, d, long * rng.uniform(0.86, 1.10), 0.0175, 0.0020, rng.uniform(-0.003, 0.003), 5, 4)
        e.add('botte', bag, 'col_%d' % k, 50, sheets=())
    bag = L.Kitbag()
    pivot = b.tige(-0.318, 1.45, 0.0070)                                       # l'aile : les rémiges, puis deux rangs de couvertures
    u, v = L.unit(np.array([0.16, 0.10, 1.0])), Y
    for rang, (n, a0, a1, l0, l1, wide, dehors) in enumerate(((8, -8, 62, 0.138, 0.078, 0.0190, 0.0), (7, -4, 62, 0.082, 0.052, 0.0170, 0.0036), (5, 0, 58, 0.046, 0.034, 0.0150, 0.0070))):
        for j in range(n):
            t = j / (n - 1)
            q = math.radians(a0 + (a1 - a0) * t)
            way = L.unit(u * math.cos(q) + v * math.sin(q) + X * (0.10 + 0.05 * t))
            foot = pivot + X * (dehors + 0.0008 * j) + way * 0.006
            plume(bag, 'metal_plume', foot, way, X, l0 + (l1 - l0) * t, wide, 0.0030, 0.010 * (1 - t) + 0.003, 6, 6)
    disque(bag, 'metal_moyeu', pivot + X * 0.0085, X, Y, 0.0135, 0.0050, 0.0030, 16, 'metal_argent', 0.0017)
    e.add('botte', bag, 'aile', 40)
    bag = L.Kitbag()
    for z in (-0.024, -0.052):
        b.bride(bag, 'cuir_bride', z, 0.0120, 1.36, 0.0032)
    K.strap(bag, 'cuir_bride', b.f, [b.tige(-0.318, q) for q in np.linspace(1.45, 1.45 + math.tau, 14)[:-1]], 0.0150, 0.0034, 0.0008, 24, closed=True, smooth=3)
    e.add('botte', bag, 'brides', 45)
    frise = De.Dessin(0.0720, 0.0200, 0.0, -0.0100, 0.00014)                   # un nœud fermé, répété autour de la jambe
    frise.knot([P_ + [0.0360, 0.0] for P_ in De.plait(0.0660, 0.0125, 8, 2)], 0.0021, 0.0006)

    def bande_(t):
        a, y = tour(t.P)
        c, h = fer(t, (26, 25, 25), (60, 58, 56), 11, 0.04, 0.2)
        x = (a / math.tau % 1) * 0.0720 * 6 % 0.0720
        m = np.maximum(frise.read(x, y + 0.203), L.step(0.0008, 0.0004, np.abs(np.abs(y + 0.203) - 0.0088)))
        return incruster(t, c, h, m, ((104, 100, 93), (184, 178, 165)), 12, worn=0.10)

    def plume_(t):
        c, h = plate(t, 13, (20, 20, 21), (62, 61, 60), 'z')
        d = np.abs((((t.S + np.abs(((t.V / 0.018) % 1) - 0.5) * 0.018) / 0.0040) % 1) - 0.5) * 2
        return L.mix(c * (0.62 + 0.42 * d)[:, None], (112, 107, 100), np.clip(t.E * 0.42, 0, 1)), h + 0.0002 * d

    def moyeu(t):
        c, h = fer(t, (26, 25, 25), (62, 60, 58), 14, 0.04, 0.2)
        p = t.P - (pivot + X * 0.0085).astype(F)
        r, q = np.hypot(p[:, 1], p[:, 2]), np.arctan2(p[:, 1], p[:, 2])
        m = L.step(0.0009, 0.0004, np.abs(((r - 0.0022 * (q / math.tau * 3 % 1) * 1.0) % 0.0046) - 0.0023)) * (r > 0.002)
        return incruster(t, c, h, m, ((104, 100, 93), (184, 178, 165)), 15, worn=0.10)
    e.recipes.update({
        'cuir_botte': cousu(((22, 20, 19), (54, 48, 43)), 4, 0.18, COTES, 0.4, 0.4), 'cuir_bride': cuir_gras('noir', 5, 0.3), 'metal_bande': bande_, 'metal_plume': plume_, 'metal_moyeu': moyeu, 'metal_argent': metal('argent', 16),
        'metal_bout': lambda t: plate(t, 17, (22, 22, 22), (62, 60, 58)), 'plume_noire': plumage(18, (13, 13, 14), (42, 42, 45), (44, 50, 60))})
    e.fine.update({'metal_bande': 1.6, 'metal_moyeu': 1.5, 'metal_plume': 1.15})


def courrier(e):
    """Cuir rouge ajusté à liserés d'or, revers crème à créneaux, patte d'éperon en papillon, éperons d'or à molette."""
    b = Botte(-0.100, FIN, loose=0.0, heel=0.018, sole=0.009, bumps=0.3, width=0.95, point=0.004)
    b.etoffe(e, 'cuir_botte')
    b.plaque(e, 'pied', 'bout', 'metal_or', BOUT(0.160, 2.0), 0.0022, 220, 0.0009)
    b.plaque(e, 'pied', 'talon', 'cuir_talon', TALON(-0.338), 0.0018, 200)

    def revers(X_, Y_, Z_):
        a = np.arctan2(X_ - F(AXE[0]), -(Z_ - F(AXE[2])))
        return F(-0.156) - F(0.0125) * (np.abs(((a / math.tau * 8) % 1) - 0.5) < 0.27).astype(F) - Y_
    b.plaque(e, 'botte', 'revers', 'cuir_revers', revers, 0.0050, 720, 0.0007)
    bag = L.Kitbag()
    G = []                                                                     # la patte d'éperon : un papillon sur le cou-de-pied
    for t in np.linspace(-1, 1, 5):
        G.append([b.dessus(-0.040 + t * (0.011 + 0.017 * abs(q / 1.15) ** 1.3) * (1 - 0.5 * max(abs(q) - 0.95, 0) / 0.2), q, 0.0036 + 0.0022 * (abs(t) < 0.6)) for q in np.linspace(-1.15, 1.15, 11)])
    coque(bag, 'cuir_patte', np.array(G), thick=0.0030, rim='metal_or', r=0.0012, dedans=(0, SOL + 0.02, -0.04))
    p = b.dessus(-0.040, 0.0, 0.0070)
    disque(bag, 'metal_or', p, L.unit(np.array([0, 1.0, -0.35])), Z, 0.0100, 0.0036, 0.0024, 14, 'metal_or', 0.0012)
    K.strap(bag, 'cuir_patte', b.f, [b.dessus(-0.034, q) for q in (1.10, 1.45, 1.75)], 0.0120, 0.0030, 0.0010, 8, smooth=1)
    K.strap(bag, 'cuir_patte', b.f, [b.dessus(-0.034, -q) for q in (1.10, 1.45, 1.75)], 0.0120, 0.0030, 0.0010, 8, smooth=1)
    y = -0.352                                                                 # l'éperon : un étrier autour du talon, un col courbé, une molette
    fer_ = np.array([b.tige(y + 0.004 * abs(math.cos(q / 2 - math.pi / 2)), q, 0.0036) for q in np.linspace(1.25, math.tau - 1.25, 13)])
    L.tube(bag, 'metal_or', fer_, np.interp(np.linspace(-1, 1, 13), [-1, -0.3, 0, 0.3, 1], [0.0026, 0.0032, 0.0044, 0.0032, 0.0026]), 6, flat=0.6, up=np.tile(Y, (13, 1)))
    for s in (0, -1):
        K.dome(bag, 'metal_or', fer_[s], X * (1 if s == 0 else -1), 0.0052, 0.6, 7, 1)
    talon = fer_[6]
    col = np.array([talon, talon + [0, 0.003, 0.012], talon + [0, 0.002, 0.024], talon + [0, -0.004, 0.034]])
    L.tube(bag, 'metal_or', col, [0.0046, 0.0036, 0.0032, 0.0030], 6)
    axe = col[-1] + [0, -0.003, 0.006]
    for s in (-1, 1):
        L.tube(bag, 'metal_or', [col[-1] + X * s * 0.0016, axe + X * s * 0.0030, axe + [s * 0.0030, -0.002, 0.004]], [0.0020, 0.0018, 0.0014], 5)
    for j in range(8):
        q = j / 8 * math.tau
        pique(bag, 'metal_or', axe, np.array([0, math.sin(q), math.cos(q)]), 0.0030, 0.0145, 4, X, 0.62, 0.45)
    e.add('pied', bag, 'eperon', 45)
    bag = L.Kitbag()
    for y in (-0.178, -0.306):
        K.closed_tube(bag, 'metal_or', b.anneau(y, 0.0012, 22), 0.0021, 5, Y)
    e.add('botte', bag, 'liseres', 50)
    d = De.Dessin(0.130, 0.120, step=0.0002)                                   # le décor du tibia : deux rinceaux et une tour
    for s in (-1, 1):
        d.stroke(De.curve([(0.0, -0.054), (s * 0.014, -0.040), (s * 0.018, -0.018), (s * 0.008, -0.002), (s * 0.010, 0.016), (s * 0.026, 0.026)], 60), [0.0016, 0.0012, 0.0010])
        for x_, y_, r_, st, w_ in ((s * 0.0265, -0.022, 0.0075, 200 if s > 0 else -20, s), (s * 0.0220, 0.0165, 0.0080, 180 if s > 0 else 0, -s), (s * 0.0345, 0.034, 0.0070, 200 if s > 0 else -20, s)):
            d.stroke(De.spiral(x_, y_, r_, 1.5, math.radians(st), w_), 0.0010)
            d.disk(x_, y_, 0.0014)
        for a_, b__ in (((s * 0.017, -0.030), (s * 0.029, -0.038)), ((s * 0.0165, -0.012), (s * 0.030, -0.006)), ((s * 0.009, 0.008), (s * 0.001, 0.014))):
            m_ = (np.array(a_) + np.array(b__)) / 2 + [0, 0.004]
            d.stroke(De.curve([a_, tuple(m_), b__], 12), [0.0006, 0.0034, 0.0004])
    tige_ = cousu(((58, 18, 16), (124, 42, 34)), 24, 0.10, (), 0.35, 0.5)

    def botte_(t):
        c, h = tige_(t)
        a, y = tour(t.P)
        x = a * 0.066
        jambe = (y > -0.310) * (y < -0.176)
        m = np.maximum(d.read(x, y + 0.250) * (np.abs(a) < 1.15), W.tower(x, y + 0.216, 0.026) * (np.abs(a) < 0.5)) * jambe
        m = np.maximum(m, L.step(0.0009, 0.0005, np.abs(np.abs(a) - math.pi / 2) * 0.066) * jambe)
        m = np.maximum(m, L.step(0.0008, 0.0004, np.abs(np.abs(a) * 0.066 - math.pi / 2 * 0.066 - 0.0042)) * jambe)
        orf = dorure(t, 'or', 25)
        c = c * (1 - 0.35 * np.clip(d.read(x, y + 0.250, 2.5) * (np.abs(a) < 1.15) * jambe - m, 0, 1))[:, None]
        return L.mix(c, orf, m * 0.94), h - 0.0003 * m

    def revers_(t):
        c, h = cuir_gras(((92, 80, 61), (146, 131, 104)), 26, 0.7)(t)
        a, y = tour(t.P)
        k = ((a / math.tau * 8) % 1) - 0.5
        bas_ = -0.156 - 0.0125 * (np.abs(k) < 0.27)
        d_ = np.minimum(np.abs(y - bas_ - 0.0034), np.where(y < -0.1545, np.abs(np.abs(np.abs(k) - 0.27) * math.tau / 8 * 0.074 - 0.0034 * np.sign(0.27 - np.abs(k))), 1.0))
        orf = dorure(t, 'or', 27)
        m = np.maximum(L.step(0.0010, 0.0006, d_), W.tower(k * math.tau / 8 * 0.074, y + 0.136, 0.0150))
        return L.mix(c, orf, m * 0.92), h
    e.recipes.update({'cuir_botte': botte_, 'cuir_revers': revers_, 'cuir_talon': cousu(((38, 14, 13), (84, 30, 26)), 28, 0.10), 'cuir_patte': cuir_gras(((44, 15, 14), (94, 33, 28)), 29, 0.3), 'metal_or': metal('or', 30, 0.36)})
    e.fine.update({'cuir_botte': 1.25, 'cuir_revers': 1.35})


def volant(e):
    """Peau de saumon aux écailles d'argent vert, lisérés de bronze ; de grandes nageoires de poisson volant à la cheville, une dorsale au mollet."""
    b = Botte(-0.100, FIN, loose=0.0, heel=0.006, sole=0.009, bumps=0.3, width=0.96, point=0.010)
    b.etoffe(e, 'cuir_saumon', 'cuir_pied')
    b.plaque(e, 'pied', 'bout', 'metal_bronze', BOUT(0.158, 2.0), 0.0024, 220, 0.0009)
    b.plaque(e, 'botte', 'col', 'metal_col', lambda X_, Y_, Z_: F(-0.128) + F(0.010) * np.abs(np.sin(np.arctan2(X_ - F(AXE[0]), -(Z_ - F(AXE[2]))) * 5)) - Y_, 0.0036, 460, 0.0008)
    bag = L.Kitbag()
    for y in (-0.300,):
        K.closed_tube(bag, 'metal_bronze', b.anneau(y, 0.0014, 22), 0.0026, 5, Y)
    n = 8                                                                      # la grande nageoire : huit rayons, de la cheville vers l'arrière et le haut
    base = [b.tige(-0.352 + 0.050 * t, 1.35 + 0.35 * t, 0.0014) for t in np.linspace(0, 1, n)]
    sens = [np.array([0.26 + 0.08 * t, math.sin(math.radians(-6 + 64 * t ** 1.15)), math.cos(math.radians(-6 + 64 * t ** 1.15))]) for t in np.linspace(0, 1, n)]
    nageoire(bag, 'os_epine', 'corne_voile', base, sens, np.array([0.082, 0.122, 0.150, 0.160, 0.146, 0.120, 0.092, 0.064]), 0.0027, 0.0018, 0.09)
    m_ = 7                                                                     # la dorsale, derrière le mollet
    ys = np.linspace(-0.285, -0.150, m_)
    nageoire(bag, 'os_epine', 'corne_voile', [b.tige(y, math.pi, 0.0006) for y in ys], [np.array([0, 0.55 + 0.25 * t, 1.0]) for t in np.linspace(0, 1, m_)], np.array([0.018, 0.030, 0.038, 0.040, 0.036, 0.028, 0.018]), 0.0024, 0.0018, 0.16)
    e.add('botte', bag, 'nageoires', 40)
    bag = L.Kitbag()
    perle = b.tige(-0.326, 1.42, 0.0060)
    K.dome(bag, 'verre_perle', perle, X, 0.0098, 0.75, 12, 3)
    K.closed_tube(bag, 'metal_bronze', np.array([perle + (Y * math.sin(q) + Z * math.cos(q)) * 0.0104 for q in np.arange(14) / 14 * math.tau]), 0.0022, 5, X)
    e.add('botte', bag, 'perle', 60)
    bag = L.Kitbag()
    for z in (-0.020, -0.028, -0.036):
        K.rope(bag, 'corde', [b.dessus(z, q, 0.0022) for q in np.linspace(-1.95, 1.95, 11)], 0.0026, 13, 5)
    b.cercle(bag, 'metal_bronze', 0.0062, 0.0118, 0.0010, 0.0022, 30)
    e.add('pied', bag, 'cordes', 50)

    def saumon(t):
        a, y = tour(t.P)
        dos = 0.5 + 0.5 * np.cos(a)                                            # le devant sombre, comme un dos
        n_ = bruit(t, 22, 3, 41)
        c = L.mix((96, 98, 90), (30, 40, 42), np.clip(dos * 1.25 - 0.25 + 0.20 * n_, 0, 1))
        c = L.mix(c, (118, 84, 72), np.exp(-((np.abs(a) - 1.75) / 0.42) ** 2) * 0.30)
        d, _, k = L.pmap(lambda p: L.cells(p, 84, 42), t.P)
        c = L.mix(c, (22, 24, 24), L.step(0.24, 0.12, d) * (k > 0.45) * L.step(0.35, 0.65, dos) * 0.85)
        t2 = Q.with_coords(t, -y, a * 0.068)
        c, h = en_ecailles(t2, (c, 0 * n_), 0.0118, 0.0090, ombre=0.46, clair=1.28)
        return c * (1 - 0.30 * t.D)[:, None], h
    bas_ = cousu(((30, 34, 34), (72, 76, 72)), 43, 0.22)

    def pied_(t):
        (c, h), (c2, h2) = saumon(t), bas_(t)
        k = L.step(-0.345, -0.352, t.P[:, 1])
        return L.mix(c, c2, k), h * (1 - k) + h2 * k

    def voile(t):
        n_ = bruit(t, 30, 3, 44)
        k = np.clip(t.S / 0.105, 0, 1)                                         # de la racine au bord : sarcelle sombre, puis ambre
        c = L.mix(L.mix((18, 34, 38), (46, 70, 70), np.clip(k * 1.8, 0, 1)), (116, 98, 62), L.step(0.50, 1.0, k + 0.12 * n_))
        c = c * (0.74 + 0.40 * L.step(0.10, 0.42, np.abs(((t.V / 0.0036) % 1) - 0.5)))[:, None]
        tache = L.pmap(lambda p: L.cells(p, 62, 45)[0], t.P)
        return L.mix(c, (16, 26, 30), L.step(0.30, 0.16, tache) * 0.7), 0.0001 * n_
    e.recipes.update({'cuir_saumon': saumon, 'cuir_pied': pied_, 'metal_bronze': bronze(45, 0.10), 'metal_col': bronze(46, 0.12, 0.3), 'os_epine': os_vieux(47, 1, 0.2, 0.94), 'corne_voile': voile, 'verre_perle': verre_mer(perle, X, 0.0098, 48)})
    e.cord('corde', (74, 60, 40), (150, 128, 92))
    e.fine.update({'cuir_saumon': 1.3, 'verre_perle': 1.5})


CHOIX = {'numero': 72, 'element': 'Les bottes de messager (niveau 3)', 'choix': {
    1: {'titre': 'Les ailes du corbeau', 'texte': "Cuir noir, col de plumes, entrelacs d'argent, aile d'acier noirci à la cheville.", 'fait': ailes},
    2: {'titre': 'Le courrier du roi', 'texte': "Cuir rouge à rinceaux d'or, revers à créneaux, éperons d'or à molette.", 'fait': courrier},
    3: {'titre': 'Le poisson volant', 'texte': "Peau de saumon, grandes nageoires de corne à la cheville, bronze et verre marin.", 'fait': volant}}}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
