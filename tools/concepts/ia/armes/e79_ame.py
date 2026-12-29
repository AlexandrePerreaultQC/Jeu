"""79. Le jeton d'âme posé au sol, toujours blanc : la sphère des veilleurs, la lanterne du clocher, la perle de la noyée. Sa flamme est une matière
« lueur_… » : elle luit la nuit, sans rien demander au nuanceur du jeu.
python e79_ame.py <dossier> [choix] [brouillon]   (pièce : ame, environ 0,42 x 0,60 x 0,42 m, son milieu à l'origine)"""
from butin import *  # noqa: F401,F403


def cerceau(bag, mat, c, axe, r0, r1, demi, up=Y, n=48, biseau=0.006):
    """Un anneau plat : r0 et r1, rayons du dedans et du dehors ; demi : demi-épaisseur le long de l'axe. S commence au dedans."""
    b = biseau
    prof = [(r0, -demi + b), (r0 + b, -demi), (r1 - b, -demi), (r1, -demi + b), (r1, demi - b), (r1 - b, demi), (r0 + b, demi), (r0, demi - b), (r0, -demi + b)]
    O.lathe(bag, mat, c, axe, prof, n, up)
    return prof


def support(e):
    """Le pied de la sphère : une colonne torse, trois corbeaux aux ailes serrées."""
    bag = L.Kitbag()
    y0 = -0.315
    O.lathe(bag, 'metal_noir', (0, 0, 0), Y, [(0.0004, y0), (0.0880, y0), (0.0940, y0 + 0.006), (0.0900, y0 + 0.016), (0.0600, y0 + 0.028), (0.0280, y0 + 0.042), (0.0200, y0 + 0.056), (0.0180, y0 + 0.078), (0.0240, y0 + 0.088), (0.0240, y0 + 0.094), (0.0004, y0 + 0.096)], 26)
    e.add('ame', bag, 'pied', 40)
    g = volume((-0.115, y0 + 0.004, -0.115), (0.115, y0 + 0.108, 0.115), 0.0021)
    for k in range(3):
        a = k * math.tau / 3 + math.pi / 3
        d = np.array([math.sin(a), 0, -math.cos(a)])
        s = np.cross(Y, d)
        p = lambda f, l, h: d * f + s * l + Y * (y0 + h)
        g.path([p(0.034, 0, 0.034), p(0.056, 0, 0.040), p(0.070, 0, 0.062)], [0.0150, 0.0175, 0.0120], 0.008, 12)      # le corps, dressé
        g.ell(p(0.0745, 0, 0.076), (0.0125, 0.0118, 0.0125), 0.006)
        g.path([p(0.082, 0, 0.078), p(0.096, 0, 0.074), p(0.107, 0, 0.064)], [0.0070, 0.0050, 0.0008], 0.003, 12)
        for q in (-1, 1):
            g.path([p(0.066, q * 0.012, 0.056), p(0.046, q * 0.021, 0.044), p(0.020, q * 0.020, 0.030)], [0.0090, 0.0105, 0.0030], 0.004, 12, flat=(tuple(s), 0.55))
            g.lumps([(p(0.0800, q * 0.0105, 0.0790), 0.0042, -0.0022)])
        g.path([p(0.040, 0, 0.030), p(0.016, 0, 0.026)], [0.0110, 0.0050], 0.004, 8)
        for j in range(4):
            for q in (-1, 1):
                g.stroke(g.settle(np.array([p(0.058 - 0.010 * j, q * 0.026, 0.053 - 0.004 * j), p(0.036 - 0.010 * j, q * 0.027, 0.036 - 0.003 * j)])), 0.0022, 0.0014, 0.0, 0.4)
    e.put('ame', g.object('corbeaux', 'metal_corbeau', 1300, keep_largest=False))


def veilleurs(e, pied=True):
    """Deux cercles d'acier noir runé qui se croisent autour de la flamme blanche, sur un pied à trois corbeaux ; deux plumes.
    pied=False : la sphère seule, sans rien dessous ni rien qui pende."""
    c = np.array([0, 0.035 if pied else 0.0, 0])
    ax1, ax2 = L.unit(np.array([0.10, 0.0, 1.0])), L.unit(np.array([1.0, 0.0, -0.10]))
    bag = L.Kitbag()
    cerceau(bag, 'metal_runes', c, ax1, 0.178, 0.216, 0.0150)
    e.add('ame', bag, 'grand_cercle', 30)
    bag = L.Kitbag()
    cerceau(bag, 'metal_tresse', c, ax2, 0.142, 0.173, 0.0125, n=44, biseau=0.005)
    e.add('ame', bag, 'petit_cercle', 30)
    bag = L.Kitbag()
    for s in (-1, 1):                                                       # les pivots, en haut et en bas
        bout = [(0.0150, 0.049), (0.0170, 0.058), (0.0110, 0.068), (0.0004, 0.070)] if pied or s > 0 else [(0.0170, 0.040), (0.0170, 0.045), (0.0120, 0.050), (0.0085, 0.056), (0.0004, 0.058)]      # seul, il finit à ras du cercle, comme ses côtés
        O.lathe(bag, 'metal_argent', c + Y * s * 0.170, Y * s, [(0.0004, -0.030), (0.0085, -0.028), (0.0085, 0.0), (0.0135, 0.002), (0.0135, 0.008), (0.0085, 0.010), (0.0085, 0.046 if pied or s > 0 else 0.038), *bout], 12)
    for s in (-1, 1):
        for d in (ax2 * s,):
            O.lathe(bag, 'metal_argent', c + d * 0.214, d, [(0.0170, -0.004), (0.0170, 0.001), (0.0120, 0.006), (0.0085, 0.012), (0.0004, 0.014)], 12)
        rivet(bag, 'metal_argent', c + ax1 * s * 0.171, ax1 * s, 0.0110, 0.7, 10)
    e.add('ame', bag, 'pivots', 40)

    bag = L.Kitbag()                                                        # la coupelle à griffes où brûle la flamme
    foot = c - Y * 0.128
    O.lathe(bag, 'metal_noir', foot, Y, [(0.0004, -0.016), (0.0140, -0.015), (0.0180, -0.006), (0.0420, 0.012), (0.0600, 0.030), (0.0560, 0.034), (0.0380, 0.018), (0.0004, 0.010)], 18)
    for k in range(6):
        a = k * math.pi / 3 + 0.26
        d = np.array([math.sin(a), 0, -math.cos(a)])
        L.tube(bag, 'metal_noir', [foot + d * 0.048 + Y * 0.020, foot + d * 0.068 + Y * 0.048, foot + d * 0.064 + Y * 0.080, foot + d * 0.046 + Y * 0.104], [0.0085, 0.0074, 0.0052, 0.0006], 6, n=8)
    e.add('ame', bag, 'coupelle', 45)
    g = volume((-0.085, foot[1] - 0.01, -0.085), (0.085, c[1] + 0.150, 0.085), 0.0030)
    base = foot + Y * 0.012
    flamme(g, base, 0.236, 0.050, 4, 6, 1.1)
    e.put('ame', g.object('flamme', 'lueur_ame', 1100))

    if pied:
        support(e)

    if pied:
        bag = L.Kitbag()                                                    # deux plumes noires, liées à un pivot
        at = c + ax2 * -0.226
        for j in range(3):
            K.closed_tube(bag, 'corde_grise', [at + ax2 * (0.012 + 0.0050 * j) + (Y * math.cos(b) + ax1 * math.sin(b)) * 0.0140 for b in np.linspace(0, math.tau, 12, endpoint=False)], 0.0028, 5, None, ref=K.CORD)
        for dx, dz, l, w in ((-0.004, -0.006, 0.150, 0.030), (-0.014, 0.010, 0.118, 0.025)):
            f = at + np.array([dx - 0.004, -0.060, dz])
            L.tube(bag, 'corde_grise', [at + ax2 * 0.010 - Y * 0.012, (at + f) / 2 + [-0.006, 0, 0], f + Y * 0.004], 0.0024, 5, n=7, ref=K.CORD)
            plume(bag, 'plume_noire', f, (-0.10 + dx * 2, -1, dz * 3), (0.35, 0.05, -1), l, w, 0.0030, 0.010, 7, 5)
        e.add('ame', bag, 'plumes', 60)

    lg = math.tau * 0.197
    mot = De.Dessin(lg, 0.030, 0.0, -0.015, 0.0004)
    signes = De.runes('nul.ne.meurt.que.la.brume.garde', 0.0190, 0, 0, 0.62) if 'q' in De.RUNES else De.runes('nul.ne.meurt.si.la.brume.garde.son.nom', 0.0170, 0, 0, 0.62)
    lo, hi = min(q[:, 0].min() for q in signes), max(q[:, 0].max() for q in signes)
    for q in signes:
        mot.stroke(np.stack([(q[:, 0] - lo) / (hi - lo + 0.016) * lg + 0.006, q[:, 1]], 1), 0.0026)
    lt = math.tau * 0.1575
    tresse = De.Dessin(lt, 0.022, 0.0, -0.011, 0.00035)
    tresse.knot([p_ + [lt / 2, 0] for p_ in De.plait(lt * 0.995, 0.0150, 27, 2, 2)], 0.0030, 0.0009)

    def cercle_(axe, r, dessin, sens):
        a_, u_, w_ = O.basis(axe)

        def peint_(t):
            c_, h = fer(t, *METAUX['noirci'], 5, 0.04, 0.45)
            q = t.P - c.astype(F)
            x, y = q @ u_.astype(F), q @ w_.astype(F)
            face = t.N @ a_.astype(F)
            s = (np.arctan2(y, x) * np.where(face > 0, sens, -sens) / math.tau) % 1
            m = dessin.read(s * math.tau * r, np.hypot(x, y) - r) * (np.abs(face) > 0.75)
            return incruster(t, c_, h, m, ((112, 110, 104), (206, 204, 196)), 6, worn=0.06)
        return peint_

    def corbeau_(t):
        c_, h = fer(t, (30, 30, 32), (86, 86, 88), 7, 0.03, 0.15)
        c_ = L.mix(c_, (140, 138, 134), L.step(80, 420, t.C1) * 0.55)
        return c_ * (1 - 0.45 * L.step(-60, -320, t.C1))[:, None], h * 0.4
    e.recipes = {'metal_runes': cercle_(ax1, 0.197, mot, 1), 'metal_tresse': cercle_(ax2, 0.1575, tresse, 1), 'metal_argent': metal('argent', 13), 'metal_noir': fer_noir(12, 0.05, 0.6, 0.85), 'metal_corbeau': corbeau_, 'lueur_ame': feu_blanc(base, 0.236), 'plume_noire': plumage(15)}
    e.cord('corde_grise', (46, 50, 56), (116, 120, 124))


def lanterne(e):
    """Une lanterne à huit pans en forme de clocher : base et galerie crénelées, colonnes, flèche rouge, la flamme bien visible."""
    q8 = L.unit(np.array([math.sin(math.pi / 8), 0, -math.cos(math.pi / 8)]))
    pan_ = lambda r: r / math.cos(math.pi / 8)
    y0, y1, y2 = -0.300, -0.205, 0.090                                      # le bas, le plancher, la galerie
    bag = L.Kitbag()
    O.lathe(bag, 'metal_laiton', (0, 0, 0), Y, [(0.0004, y0), (pan_(0.128), y0), (pan_(0.132), y0 + 0.006), (pan_(0.132), y0 + 0.022), (pan_(0.112), y0 + 0.034), (pan_(0.108), y1 - 0.022), (pan_(0.122), y1 - 0.012), (pan_(0.122), y1), (pan_(0.050), y1 + 0.002), (0.0004, y1 + 0.002)], 8, q8)
    O.lathe(bag, 'metal_laiton', (0, 0, 0), Y, [(pan_(0.070), y2), (pan_(0.118), y2), (pan_(0.124), y2 + 0.008), (pan_(0.124), y2 + 0.030), (pan_(0.114), y2 + 0.031), (pan_(0.112), y2 + 0.016), (pan_(0.070), y2 + 0.016)], 8, q8)
    for k in range(8):
        a = k * math.pi / 4
        d, s = np.array([math.sin(a), 0, -math.cos(a)]), np.array([math.cos(a), 0, math.sin(a)])
        for j in (-1, 1):                                                   # les merlons de la galerie
            CP.box(bag, 'metal_laiton', d * 0.1190 + s * 0.0262 * j + Y * (y2 + 0.0400), (0.0125, 0.0115, 0.0048), (s, Y, d), 0.0014)
        b = a + math.pi / 8                                                 # les colonnes, aux angles
        o = np.array([math.sin(b), 0, -math.cos(b)]) * pan_(0.108)
        O.lathe(bag, 'metal_laiton', o + Y * y1, Y, [(0.0120, 0.0), (0.0120, 0.010), (0.0078, 0.014), (0.0070, 0.140), (0.0074, y2 - y1 - 0.018), (0.0120, y2 - y1 - 0.010), (0.0120, y2 - y1 + 0.001)], 8)
        # l'arc brisé entre deux colonnes
        w = pan_(0.108) * math.sin(math.pi / 8) - 0.006
        for sg in (-1, 1):
            pts = [d * 0.108 + s * sg * w + Y * (y2 - 0.052), d * 0.108 + s * sg * w * 0.86 + Y * (y2 - 0.030), d * 0.108 + s * sg * w * 0.48 + Y * (y2 - 0.012), d * 0.108 + Y * (y2 - 0.001)]
            J.section(bag, 'metal_laiton', L.spline(pts, 6), np.full(6, 0.0050), np.full(6, 0.0042), d, 5)
    O.lathe(bag, 'metal_laiton', (0, y1, 0), Y, [(0.0560, 0.0), (0.0580, 0.006), (0.0540, 0.020), (0.0400, 0.030), (0.0360, 0.026), (0.0004, 0.022)], 18)      # la coupelle
    e.add('ame', bag, 'laiton', 34)

    bag = L.Kitbag()                                                        # la flèche du clocher : tuiles rouges, arêtes de laiton
    yt = y2 + 0.016
    O.lathe(bag, 'ardoise', (0, 0, 0), Y, [(pan_(0.0960), yt), (pan_(0.0980), yt + 0.006), (pan_(0.0700), yt + 0.062), (pan_(0.0400), yt + 0.120), (pan_(0.0120), yt + 0.172)], 8, q8)
    e.add('ame', bag, 'fleche', 20)
    bag = L.Kitbag()
    for k in range(8):
        b = (k + 0.5) * math.pi / 4
        o = np.array([math.sin(b), 0, -math.cos(b)])
        pts = [o * pan_(r) + Y * y for r, y in ((0.0985, yt + 0.004), (0.0710, yt + 0.062), (0.0410, yt + 0.120), (0.0130, yt + 0.172))]
        L.tube(bag, 'metal_laiton', pts, [0.0050, 0.0044, 0.0040, 0.0036], 5, up=o)
    O.lathe(bag, 'metal_laiton', (0, yt + 0.166, 0), Y, [(0.0150, 0.0), (0.0170, 0.006), (0.0100, 0.012), (0.0085, 0.018), (0.0180, 0.026), (0.0200, 0.036), (0.0150, 0.046), (0.0060, 0.052), (0.0004, 0.053)], 14)
    ring = np.array([[math.cos(q) * 0.030, yt + 0.246 + math.sin(q) * 0.030, 0] for q in np.linspace(0, math.tau, 20, endpoint=False)])
    K.closed_tube(bag, 'metal_laiton', ring, 0.0046, 7, Z)
    # quatre lucarnes au pied de la flèche
    for k in range(4):
        a = k * math.pi / 2
        d, s = np.array([math.sin(a), 0, -math.cos(a)]), np.array([math.cos(a), 0, math.sin(a)])
        q = np.array([(-0.0130, 0.0), (0.0130, 0.0), (0.0130, 0.0240), (0.0, 0.0380), (-0.0130, 0.0240)])
        tole(bag, 'metal_laiton', q, lambda x, y: 0.0100 + 0 * x, d * 0.0790 + Y * (yt + 0.018), (s, Y, d), (np.array([(-0.0065, 0.0060), (0.0065, 0.0060), (0.0065, 0.0190), (0.0, 0.0260), (-0.0065, 0.0190)]),), 0.03, 0)
    e.add('ame', bag, 'aretes', 34)
    bag = L.Kitbag()                                                        # une petite cloche sous la flèche
    O.lathe(bag, 'metal_or', (0, y2 - 0.046, 0), Y, [(0.0260, 0.0), (0.0270, 0.003), (0.0200, 0.012), (0.0150, 0.030), (0.0110, 0.040), (0.0040, 0.044), (0.0036, 0.062)], 14)
    K.ball(bag, 'metal_laiton', (0, y2 - 0.050, 0), 0.0066, Y, 5, 8)
    e.add('ame', bag, 'cloche', 40)
    base = np.array([0, y1 + 0.022, 0])
    g = volume((-0.075, y1 + 0.01, -0.075), (0.075, y2 - 0.050, 0.075), 0.0028)
    flamme(g, base, 0.198, 0.047, 7, 6, 1.0)
    e.put('ame', g.object('flamme', 'lueur_ame', 1100))
    bag = L.Kitbag()                                                        # un ruban blanc noué à l'anneau
    at = np.array([0.0, yt + 0.218, -0.003])
    for j, (sx, l) in enumerate(((1, 0.215), (-1, 0.165))):
        pts = [at, at + [sx * 0.030, -0.012, -0.020], at + [sx * 0.072, -0.070, -0.050], at + [sx * 0.120, -0.125, -0.066], at + [sx * 0.138, -l, -0.078]]
        pan(bag, 'soie_blanche', pts, [(0, 1, -1), (0, 1, -1), (sx * 0.6, 0.5, -1), (sx * 0.8, 0.3, -1), (sx * 0.8, 0.1, -1)], 0.0110, 11 + j, 0.0032, 16, 5, 0.0022, 0.003)
    e.add('ame', bag, 'ruban', 60)

    tour = De.Dessin(0.12, 0.08, -0.06, -0.04, 0.0003)
    ici = lambda P, k: np.asarray(P, float) * k + [0, -k / 2]
    tour.area(ici([(-0.34, 0.0), (-0.235, 0.12), (-0.235, 0.62), (-0.32, 0.72), (-0.32, 0.98), (-0.20, 0.98), (-0.20, 0.87), (-0.075, 0.87), (-0.075, 0.98), (0.075, 0.98), (0.075, 0.87), (0.20, 0.87), (0.20, 0.98), (0.32, 0.98), (0.32, 0.72), (0.235, 0.62), (0.235, 0.12), (0.34, 0.0)], 0.030))
    tour.area(ici(np.vstack([[(-0.085, 0.0), (-0.085, 0.16)], De.arc(0, 0.16, 0.085, 180, 0, 12), [(0.085, 0.16), (0.085, 0.0)]]), 0.030), 0.0)
    for s in (-1, 1):
        tour.stroke(De.spiral(s * 0.024, 0.0, 0.0085, 1.6, 0 if s > 0 else math.pi, s), 0.0016)

    def laiton_(t):
        c_, h = metal('laiton', 24)(t)
        a = np.arctan2(t.P[:, 0], -t.P[:, 2])
        k = np.round(a / (math.pi / 4))
        d = a - k * math.pi / 4
        r = np.hypot(t.P[:, 0], t.P[:, 2])
        m = tour.read(np.sin(d) * r, t.P[:, 1] - (y0 + 0.056)) * (r > 0.095) * (t.P[:, 1] < y1 - 0.018) * (t.P[:, 1] > y0 + 0.036)
        c_, h = graver(t, c_, h, m, (56, 34, 16), 0.0006, 0.78)
        chaud = L.step(0.115, 0.050, r) * L.step(y1 - 0.002, y1 + 0.004, t.P[:, 1]) * L.step(y2 + 0.01, y2 - 0.12, t.P[:, 1])
        return L.mix(c_, (238, 236, 224), chaud * 0.45), h

    def ardoise(t):
        a = np.arctan2(t.P[:, 0], -t.P[:, 2])
        k = np.round(a / (math.pi / 4))
        x = np.tan(a - k * math.pi / 4) * (np.hypot(t.P[:, 0], t.P[:, 2]) * np.cos(a - k * math.pi / 4))
        v = (t.P[:, 1] - F(yt)) / 0.0165
        row = np.floor(v)
        u = x / 0.0170 + 0.5 * (row % 2)
        i = np.floor(u)
        ton = L.pmap(lambda q: L.gnoise(q, 31), np.stack([i * 3.7 + k * 9, row * 2.3, 0 * u], 1).astype(F))
        fu, fv = u - i - 0.5, v - row
        ecaille = L.step(0.05, 0.16, fv - 0.55 * fu * fu * 1.2) * L.step(0.5, 0.44, np.abs(fu))
        c_ = L.mix((66, 16, 16), (140, 38, 32), np.clip(0.52 + 0.75 * ton + 0.3 * bruit(t, 60, 2, 32), 0, 1))
        c_ = c_ * (0.42 + 0.58 * ecaille)[:, None]
        c_ = L.mix(c_, (190, 86, 66), L.step(0.16, 0.26, fv) * L.step(0.42, 0.26, fv) * ecaille * 0.35)
        return c_, (0.0008 * ecaille).astype(F)
    e.recipes = {'metal_laiton': laiton_, 'metal_or': metal('or', 26), 'ardoise': ardoise, 'lueur_ame': feu_blanc(base, 0.198, 8),
                 'soie_blanche': lambda t: (L.mix((150, 144, 134), (232, 228, 216), np.clip(0.55 + 0.35 * np.sin(t.V * 900) + 0.35 * bruit(t, 34, 3, 27), 0, 1)), 0 * t.S)}


def noyee(e):
    """Une huître géante entrouverte, nacre au dedans : une grosse perle luit, une flamme blanche en monte ; bernacles, étoile, varech."""
    n = 21
    char = np.array([0, -0.160, 0.122])                                     # la charnière, derrière
    rnd = np.random.default_rng(6)
    onde = rnd.uniform(-1, 1, (3, 7))

    def valve(ouvre, creux, seed):
        """Une valve : u, l'angle autour de la charnière (-1 à 1) ; w, du crochet au bord. ouvre : son inclinaison (rad)."""
        R = L.turn(ouvre, 0, 0)

        def f(u, w, d):
            a = u * 1.62
            large = 0.200 * (1 + 0.05 * math.sin(a * 3 + seed) + 0.030 * math.sin(a * 7 + seed * 2))
            fwd = 0.105 + 0.145 * math.cos(a * 0.92)
            x = math.sin(a) * large * w ** 0.85 * (1 - 0.10 * abs(math.sin(a)) * w) + u * 0.082 * (1 - w) ** 2          # une vraie charnière, large de 16 cm
            z = -(fwd * w) * (0.5 + 0.5 * math.cos(a * 0.60)) * 1.12
            bord_ = 0.0150 * w ** 5 * math.sin(a * 9 + seed) + 0.010 * w ** 4 * math.sin(a * 4 + 1 + seed)
            y = -creux * math.sin(math.pi * min(w * 0.82, 1.0)) ** 0.8 * (1 - 0.30 * u * u) + bord_
            return np.array([x, y + d, z])
        return lambda u, w, d: R @ f(u, w, d) + char
    bas, haut_ = valve(0.05, 0.100, 1.0), valve(1.16, -0.066, 2.4)
    us, ws = np.linspace(-1, 1, 33), np.array([0.0, 0.08, 0.20, 0.38, 0.58, 0.75, 0.88, 0.96, 1.0])
    for nom, f, s in (('bas', bas, 1), ('haut', haut_, -1)):
        bag = L.Kitbag()
        ep = 0.0120
        dehors = np.array([[f(u, w, -s * ep * (1 - 0.6 * w ** 3)) for u in us] for w in ws])
        dedans = np.array([[f(u, w, 0.0) for u in us] for w in ws[::-1]])
        G = np.concatenate([dehors, dedans])
        S = np.concatenate([ws, 2.0 - ws[::-1] + 0.001])
        bag.grid('nacre', G if s > 0 else G[:, ::-1], S, (us + 1) / 2)
        for side, way in ((0, 1), (-1, -1)):
            ed = np.stack([dehors[:, side], dedans[::-1, side]], 1)
            bag.grid('nacre', ed if way * s > 0 else ed[:, ::-1], ws, np.array([0.0, 0.01]))
        e.add('ame', bag, 'valve_' + nom, 55)
    bag = L.Kitbag()                                                        # le ligament, brun, qui tient les deux valves
    L.tube(bag, 'ligament', [char + [q * 0.090, -0.004 + 0.004 * math.cos(q * 5), 0.006 - 0.004 * abs(q)] for q in np.linspace(-1, 1, 9)], 0.0135 * np.array([0.45, 0.8, 1.0, 1.1, 1.15, 1.1, 1.0, 0.8, 0.45]), 8)
    e.add('ame', bag, 'ligament', 60)
    # les feuillets rugueux du dehors
    bag = L.Kitbag()
    for f, s, sd in ((bas, 1, 3), (haut_, -1, 4)):
        r_ = np.random.default_rng(sd)
        for w0 in (0.34, 0.52, 0.70, 0.86):
            for u0 in np.arange(-0.92, 0.93, 0.26):
                u = u0 + r_.uniform(-0.05, 0.05)
                w = w0 + r_.uniform(-0.03, 0.03)
                a_, b_ = f(u - 0.115, w, -s * 0.0080), f(u + 0.115, w, -s * 0.0080)
                m = f(u, min(w + 0.13, 1.0), -s * 0.0165)
                m2 = f(u - 0.065, min(w + 0.10, 1.0), -s * 0.0155)
                m3 = f(u + 0.065, min(w + 0.10, 1.0), -s * 0.0155)
                c0, c1 = f(u, w - 0.02, -s * 0.0065), f(u, min(w + 0.05, 1), -s * 0.0060)
                V = np.array([a_, b_, m2, m, m3, c0, c1])
                tri = [(0, 2, 6), (2, 3, 6), (3, 4, 6), (4, 1, 6), (0, 6, 1), (0, 5, 2), (5, 3, 2), (5, 4, 3), (5, 1, 4), (0, 1, 5)]
                uv = {0: (0.0, 0.0), 1: (0.0, 1.0), 2: (0.7, 0.25), 3: (1.0, 0.5), 4: (0.7, 0.75), 5: (0.0, 0.5), 6: (0.3, 0.5)}
                bag.add('feuillet', V, tri, [uv[i] for q in tri for i in q])
    e.add('ame', bag, 'feuillets', 40)

    p = np.array([0.0, -0.142, -0.022])                                     # la perle, dans sa chair
    g = volume((-0.13, -0.24, -0.115), (0.13, -0.11, 0.11), 0.0030)
    g.ell(p + [0, -0.052, 0.004], (0.112, 0.030, 0.082), 0.01)
    for k in range(11):
        a = k / 11 * math.tau
        g.ell(p + [math.cos(a) * 0.092, -0.046 + 0.006 * math.sin(a * 3), math.sin(a) * 0.066 + 0.004], (0.022, 0.0135, 0.019), 0.012)
    e.put('ame', g.object('chair', 'chair_huitre', 620))
    g = volume(p - 0.068, p + 0.068, 0.0036)
    g.ell(p, (0.058, 0.058, 0.058), 0.001)
    e.put('ame', g.object('perle', 'lueur_perle', 420))
    base = p + Y * 0.046
    g = volume((-0.09, base[1] - 0.01, -0.105), (0.09, base[1] + 0.27, 0.075), 0.0031)
    flamme(g, base, 0.250, 0.040, 11, 6, 1.3)
    e.put('ame', g.object('flamme', 'lueur_ame', 1100))

    bag = L.Kitbag()
    r_ = np.random.default_rng(12)
    for f, s, spots in ((bas, 1, ((-0.62, 0.62), (-0.52, 0.72), (-0.66, 0.78), (0.70, 0.55), (0.60, 0.66), (0.05, 0.80), (0.14, 0.88))), (haut_, -1, ((0.45, 0.70), (0.56, 0.60), (0.36, 0.60), (-0.30, 0.45), (-0.40, 0.56)))):
        for u, w in spots:
            q, d = f(u, w, -s * 0.012), f(u, w, -s * 0.030) - f(u, w, -s * 0.012)
            K.barnacle(bag, 'bernacle', q, L.unit(d), r_.uniform(0.0105, 0.0170), int(r_.integers(1, 99)))
    e.add('ame', bag, 'bernacles', 50)
    bag = L.Kitbag()
    q = haut_(-0.42, 0.72, 0.018)
    etoile(bag, 'etoile_mer', q, L.unit(haut_(-0.42, 0.72, 0.030) - haut_(-0.42, 0.72, 0.0)), 0.056, Y, 0.5, 3)
    for k, (u0, l, sd) in enumerate(((0.58, 0.150, 1), (0.74, 0.185, 2), (0.90, 0.130, 3))):      # le varech retenu au bord
        a0 = bas(u0, 0.98, 0.006)
        o = L.unit(a0 * [1, 0, 1])
        pan(bag, 'algue', [bas(u0, 0.72, 0.010), a0 + Y * 0.006, a0 + o * 0.022 - Y * 0.030, a0 + o * 0.030 - Y * l * 0.65, a0 + o * (0.020 + 0.03 * (k % 2)) - Y * l], [Y, Y + o, o + Y * 0.3, o, o], 0.0155, 20 + sd, 0.0065, 16, 5, 0.0026)
    e.add('ame', bag, 'varech', 60)

    def nacre(t):
        dehors = t.S < 1.0
        w = np.where(dehors, t.S, 2.001 - t.S)
        a, m = bruit(t, 16, 4, 41), bruit(t, 70, 3, 42)
        rides = 0.5 + 0.5 * np.sin(w * 62 + 3.4 * a + 0.8 * m)
        c_ = L.mix((54, 52, 50), (150, 142, 126), np.clip(0.30 + 0.45 * rides + 0.55 * a, 0, 1))
        c_ = L.mix(c_, (74, 84, 68), L.step(0.15, 0.60, bruit(t, 9, 3, 43)) * 0.45)
        iris = L.pmap(lambda q: L.fbm(q, 1.0, 3, 44), (t.P * np.array([9, 9, 9], F)).astype(F)) + 0.10 * np.sin(w * 30)
        d = L.mix((118, 114, 120), (190, 184, 178), np.clip(0.55 + 0.35 * m + 0.4 * np.sin(w * 26 + a * 3) * 0.5, 0, 1))
        d = L.mix(d, (176, 134, 150), L.step(0.05, 0.40, iris) * 0.55)
        d = L.mix(d, (104, 154, 160), L.step(-0.05, -0.40, iris) * 0.60)
        d = L.mix(d, (96, 84, 92), L.step(0.90, 0.99, w) * 0.70)
        d = L.mix(d, (170, 204, 224), L.step(0.17, 0.05, np.linalg.norm(t.P - p.astype(F), axis=1)) * 0.6)
        return L.mix(d, c_, dehors.astype(F)) * (1 - 0.30 * t.D)[:, None], (0.0012 * (rides - 0.5) * dehors).astype(F)

    def perle(t):
        q = (t.P - p.astype(F)) / 0.058
        m = bruit(t, 16, 3, 45)
        c_ = L.mix((50, 72, 98), (128, 138, 138), np.clip(0.40 + 0.62 * q[:, 1] - 0.30 * q[:, 2] + 0.20 * m, 0, 1))
        c_ = L.mix(c_, (136, 100, 114), L.step(0.08, 0.45, m) * 0.50)
        c_ = L.mix(c_, (66, 114, 116), L.step(-0.10, -0.45, m) * 0.45)
        return L.mix(c_, (236, 240, 240), L.step(0.44, 0.16, np.linalg.norm(q - np.array([-0.34, 0.60, -0.70], F), axis=1))), 0 * m
    e.recipes = {'nacre': nacre, 'lueur_perle': perle, 'lueur_ame': feu_blanc(base, 0.250, 9),
                 'chair_huitre': lambda t: (L.mix((122, 110, 116), (214, 200, 190), np.clip(0.5 + 0.6 * bruit(t, 40, 3, 46) + 0.012 * np.clip(t.C1, -60, 60), 0, 1)), 0.0006 * bruit(t, 60, 2, 47)),
                 'ligament': lambda t: (L.mix((40, 28, 22), (98, 70, 48), np.clip(0.5 + 0.7 * bruit(t, 60, 3, 50), 0, 1)), 0 * t.S),
                 'feuillet': lambda t: (L.mix((62, 58, 54), (172, 162, 142), np.clip(0.25 + 0.55 * t.S + 0.45 * bruit(t, 40, 3, 48), 0, 1)), 0 * t.S),
                 'algue': lambda t: (L.mix((28, 34, 20), (84, 86, 42), np.clip(0.50 + 0.6 * bruit(t, 34, 3, 49), 0, 1)), 0 * t.S),
                 'etoile_mer': lambda t: (L.mix((116, 48, 34), (190, 104, 70), np.clip(0.5 + 0.6 * bruit(t, 90, 3, 40), 0, 1)), 0.0008 * bruit(t, 160, 2, 41))}
    e.swatches['bernacle'] = T.Swatch(M.barnacle_tile(), 0.05, 0.05, 1.0, unit=True, lie='across')


CHOIX = {'numero': 79, 'element': "Le jeton d'âme", 'image': 1024, 'choix': {
    1: {'titre': 'La sphère des veilleurs', 'texte': "deux cercles d'acier noir aux runes d'argent autour d'une flamme blanche, trois corbeaux au pied", 'fait': veilleurs},
    2: {'titre': 'La lanterne du clocher', 'texte': "huit colonnes de laiton, galerie crénelée, flèche de tuiles rouges, ruban blanc", 'fait': lanterne},
    3: {'titre': 'La perle de la noyée', 'texte': "huître géante doublée de nacre, perle qui luit, flamme blanche, bernacles et varech", 'fait': noyee},
    # Le choix d'Alexandre (29 déc.) : le premier, sans « la partie sous la sphère ».
    4: {'titre': 'La sphère des veilleurs, sans support', 'texte': "deux cercles d'acier noir aux runes d'argent autour d'une flamme blanche", 'fait': lambda e: veilleurs(e, False)}}}

VUES = {'jeu': {'sol': 'soul'}, 'groupe': [('r0_0', 0.5), ('r0_2', 0.5)], 'rangs': [
    (560, [{'pose': 'debout', 'turn': [12, -24, 0], 'marge': 1.10}, {'pose': 'debout', 'turn': [12, 160, 0], 'marge': 1.10}, {'sol': True, 'piece': 'ame', 'large': 0.9}])]}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
