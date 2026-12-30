"""Le travail du bois : scies rondes et longues, bancs, volants, murs de dosses, grue à tenailles, moulin à ailes, barque en chantier."""
from noble import *  # noqa: F401,F403
from e89_scierie import chaine_en_ligne, copeaux


def repere(normale):
    """Deux directions du plan qui a cette normale, et la normale."""
    n = unit(normale)
    u = unit(np.cross(UP, n)) if abs(n[1]) < 0.9 else X
    return u, np.cross(n, u), n


def lame_ronde(b, at, normale, r, dents=30, epais=0.014, tint=(0.74, 0.76, 0.80), mat='acier', moyeu=('forge', FER)):
    """Une scie ronde : ses dents couchées, son acier plus clair au bord, son moyeu boulonné."""
    at = np.asarray(at, float)
    u, w, n = repere(normale)
    a = np.linspace(0, 2 * np.pi, dents * 4 + 1)
    bord = np.r_[np.tile((0.880, 1.0, 0.985, 0.895), dents), 0.880]
    R = np.stack([np.full(len(a), q) for q in (0.02, 0.30, 0.62, 0.855)] + [bord]) * r
    C = np.asarray(teinte(tint)) * np.array((0.78, 0.84, 0.95, 1.06, 1.24))[:, None, None] * (1 + 0.05 * np.sin(3 * a))[None, :, None]
    for s in (1, -1):
        Q = at + (np.cos(a) * R)[..., None] * u + (np.sin(a) * R)[..., None] * w + n * s * epais / 2
        f = np.dot(np.cross(Q[1, 1] - Q[1, 0], Q[2, 0] - Q[1, 0]), n * s) < 0
        grid(b, mat, Q, np.stack([(Q - at) @ u, (Q - at) @ w], -1) / np.asarray(TILE[mat]), np.clip(C, 0, 1), np.broadcast_to(n * s, Q.shape), f)
        tournage(b, moyeu[0], [(r * 0.20, 0), (r * 0.20, 0.018), (r * 0.08, 0.030), (r * 0.06, 0.075), (0, 0.075)], at + n * s * epais / 2, n * s, 14, moyeu[1])
        for k in range(6):
            q = k * math.pi / 3
            rivet(b, at + (u * math.cos(q) + w * math.sin(q)) * r * 0.145 + n * s * (epais / 2 + 0.022), n * s, r * 0.022, moyeu[0], np.asarray(teinte(moyeu[1])) * 1.35, 0.7, 6)
    o = at + ((np.cos(a) * bord)[:, None] * u + (np.sin(a) * bord)[:, None] * w) * r
    T = np.stack([o + n * epais / 2, o - n * epais / 2], 1)
    N = np.repeat(unit(o - at)[:, None], 2, 1)
    grid(b, mat, T, np.stack([np.repeat((a * r)[:, None], 2, 1), np.repeat(((0, epais),), len(a), 0)], -1), np.clip(teinte(tint) * 1.2, 0, 1), N, np.dot(np.cross(T[0, 1] - T[0, 0], T[2, 0] - T[0, 0]), N[0, 0]) < 0)
    return b


def volant(b, at, normale, r, rng, mat='chene', tint=FUME, rais=6, jante=(0.11, 0.13), tour=0.0, manche=True, fer=FER):
    """Une grande roue pleine de rais, cerclée de fer, qu'on lance à la manivelle."""
    at = np.asarray(at, float)
    u, w, n = repere(normale)
    sur = lambda a, q: at + (u * math.cos(a) + w * math.sin(a)) * q
    t0 = math.radians(tour)
    for k in range(12):
        poutre(b, mat, sur(t0 + k * math.pi / 6, r), sur(t0 + (k + 1.02) * math.pi / 6, r), jante[0], jante[1], n, tints(rng, tint, 0.07), 0.012, rng, caps=False)
    for k in range(rais):
        poutre(b, mat, sur(t0 + (k + 0.5) * 2 * math.pi / rais, 0.05), sur(t0 + (k + 0.5) * 2 * math.pi / rais, r - 0.03), 0.075, 0.062, n, tints(rng, tint, 0.06), 0.010, rng, caps=False)
    tournage(b, mat, [(0, -0.12), (r * 0.15, -0.12), (r * 0.19, -0.05), (r * 0.19, 0.05), (r * 0.15, 0.12), (0, 0.12)], at, n, 14, tint)
    anneau(b, 'forge', at, n, r + jante[0] / 2 + 0.006, 0.013, fer, 34, 5)
    if manche:
        q = sur(t0 + math.pi / rais * 3, r * 0.72)
        tube(b, 'forge', [q, q + n * 0.12], (0.020, 0.018), 7, tint=fer)
        tube(b, 'chene', [q + n * 0.10, q + n * 0.34], (0.030, 0.026), 8, tint=MIEL)
    return b


def banc_de_scie(rng, mat='chene', tint=FUME, r=0.62, long=3.3, lame=(0.74, 0.76, 0.80), ecorce=(0.72, 0.68, 0.66), fer=FER):
    """La scie ronde sur son établi : une bille à moitié fendue, le volant qui la mène, la sciure dessous. La bille avance vers +x ; pieds à y = 0."""
    o = Bag()
    t, h = np.asarray(teinte(tint)), 0.84
    for x in (-long * 0.42, 0.62, long * 0.42):
        for z in (-0.46, 0.46):
            poutre(o, mat, (x, 0, z * 1.16), (x, h - 0.06, z * 0.94), 0.12, 0.12, X, tints(rng, t, 0.06), 0.014, rng)
        poutre(o, mat, (x, h - 0.12, -0.58), (x, h - 0.12, 0.58), 0.11, 0.12, UP, tints(rng, t * 0.95, 0.05), 0.012, rng)
    for z in (-0.50, 0.50):
        poutre(o, mat, (-long * 0.46, 0.27, z), (long * 0.46, 0.27, z), 0.07, 0.10, UP, tints(rng, t * 0.95, 0.05), 0.010, rng)
    for z in (-0.41, -0.165, 0.165, 0.41):
        poutre(o, mat, (-long / 2 + rng.uniform(-0.05, 0.05), h, z), (long / 2 + rng.uniform(-0.05, 0.05), h, z), 0.235, 0.075, UP, tints(rng, t * 1.12, 0.07), 0.012, rng)
    axe = np.array((0.30, h - 0.13, 0.0))
    lame_ronde(o, axe, Z, r, tint=lame, moyeu=('forge', fer))
    tube(o, 'forge', [axe - Z * 0.66, axe + Z * 0.96], 0.028, 8, tint=fer)
    for z in (-0.30, 0.30):
        block(o, 'forge', axe + Z * z, (0.17, 0.13, 0.08), fer, None, 0.02)
    volant(o, axe + Z * 0.86, Z, 0.58, rng, mat, t * 1.05, 6, (0.09, 0.11), 12, fer=fer)
    y = h + 0.04 + 0.20
    grume(o, (-long / 2 - 0.35, y, 0.0), (0.10, y, 0.0), 0.205, rng, tint=ecorce, mousse=0.15, noeuds=2, courbe=0.0, cotes=14)
    for sg in (-1, 1):                                                                              # les deux moitiés, au-delà de la lame
        buche(o, (0.44, h + 0.04, sg * 0.115), (long / 2 + 0.32, h + 0.04, sg * 0.15), 0.20, rng, 1, tint=ecorce, fendue=True, cotes=12, tourne=0 if sg > 0 else 180)
    sciure(o, (0.35, 0, 0.02), 0.68, 0.24, rng, (1.0, 0.92, 0.74), 'grains')
    sciure(o, (0.95, 0, -0.55), 0.42, 0.10, rng, (1.0, 0.92, 0.74), 'grains')
    copeaux(o, (-0.4, 0, 0.75), 0.55, 36, rng)
    return o


def passe_partout(b, m, s, y, long, n=0.10, tint=(0.66, 0.68, 0.72), bois=FUME, dents=26, penche=0.0):
    """La grande scie à deux mains, ventrue, pendue à plat contre le mur."""
    x = np.linspace(-long / 2, long / 2, 2 * dents + 1)
    ventre = -0.055 - 0.105 * np.cos(np.pi * x / long) - np.where(np.arange(len(x)) % 2 == 1, 0.034, 0.0)
    dos = np.linspace(long / 2, -long / 2, 9)
    pts = np.vstack([np.stack([x, ventre], 1), np.stack([dos, 0.050 + 0.020 * np.cos(np.pi * dos / long)], 1)])
    o = Bag()
    silhouette(o, 'acier', pts, (0, 0, 0), X, UP, 1.0, 0.010, tint, 0.9)
    for sg in (-1, 1):
        tube(o, 'chene', [(sg * (long / 2 - 0.02), -0.10, 0.005), (sg * (long / 2 + 0.02), 0.26, 0.005)], (0.024, 0.021), 8, tint=np.asarray(teinte(bois)) * 1.5)
    return b.merge(o, m.at(s, y, n), matrix=np.stack([m.d, UP, m.n], 1) @ turn(0, 0, penche))


def dosses(b, m, y0, y1, rng, haut=0.36, tint=MIEL, mat='chene', ecorce=(0.46, 0.42, 0.40), n=0.02, long=3.1, spread=0.12):
    """Un mur de dosses : des planches à bord sauvage clouées à clins, l'écorce encore au bord. Contourne les ouvertures, suit le pignon."""
    y, rangs = y0, max(1, int(round((y1 - y0) / haut)))
    pas = (y1 - y0) / rangs
    for k in range(rangs):
        a_, z_ = y0 + k * pas, y0 + (k + 1) * pas + 0.03
        ph = rng.uniform(0, 6.28, 3)
        onde = lambda s: -0.016 + 0.030 * np.sin(1.9 * s + ph[0]) + 0.018 * np.sin(4.7 * s + ph[1]) + 0.009 * np.sin(10.3 * s + ph[2])
        coupes = list(np.arange(rng.uniform(0.6, long), m.long, long)) if m.long > long else []
        bornes = sorted({0.0, m.long, *[float(t[i]) for t in m.trous if t[2] < z_ and t[3] > a_ for i in (0, 1)], *[float(q) for q in coupes]})
        for s0, s1 in zip(bornes[:-1], bornes[1:]):
            if s1 - s0 < 0.02:
                continue
            libres = [(a_, min(z_, y1))]
            for t in m.trous:
                if t[0] - 1e-6 <= (s0 + s1) / 2 <= t[1] + 1e-6:
                    libres = [q for a, z in libres for q in ((a, min(z, t[2])), (max(a, t[3]), z)) if q[1] - q[0] > 0.02]
            for a, z in libres:
                S = np.linspace(s0 + 0.003, s1 - 0.003, max(2, int((s1 - s0) / 0.15) + 1))
                lim = np.array([float(m.top(q)) for q in S]) - 0.01 if m.pignon else np.full(len(S), 99.0)
                bas, top = np.minimum(a + (onde(S) if a == a_ and k else 0.0), lim), np.minimum(z, lim)
                if np.max(top - bas) < 0.02:
                    continue
                c = tints(rng, tint, spread)
                ru, rv = rng.random(2)
                P_ = np.stack([m.at(S, bas, np.full(len(S), n + 0.052)), m.at(S, bas * 0.6 + top * 0.4, np.full(len(S), n + 0.044)), m.at(S, top, np.full(len(S), n + 0.010))])
                uv = np.stack([np.repeat((S / TILE[mat][0] + ru)[None], 3, 0), rv + np.stack([0 * S, (top - bas) * 0.4, top - bas]) / TILE[mat][1]], -1)
                f = np.dot(np.cross(P_[0, 1] - P_[0, 0], P_[1, 0] - P_[0, 0]), m.n) < 0
                grid(b, mat, P_, uv, np.clip(c * np.array((1.10, 1.0, 0.66))[:, None, None] * np.ones((1, len(S), 1)), 0, 1), np.broadcast_to(unit(m.n - UP * 0.12), P_.shape), f)
                T = np.stack([m.at(S, bas, np.full(len(S), n + 0.052)), m.at(S, bas - 0.004, np.full(len(S), n - 0.01))])      # la tranche, son écorce
                N = unit(m.n * 0.8 - UP * 0.6)
                T[1] = T[1] - UP * 0.012
                grid(b, 'ecorce', T, np.stack([np.repeat((S / 0.6)[None], 2, 0), np.repeat(((0.0,), (0.10,)), len(S), 1)], -1), np.clip(tints(rng, ecorce, 0.10), 0, 1), np.broadcast_to(N, T.shape), np.dot(np.cross(T[0, 1] - T[0, 0], T[1, 0] - T[0, 0]), N) < 0)
                L = np.stack([m.at(S, bas + 0.030, np.full(len(S), n + 0.0545)), m.at(S, bas, np.full(len(S), n + 0.054))])      # le liseré d'écorce en façade
                grid(b, 'ecorce', L, np.stack([np.repeat((S / 0.6)[None], 2, 0), np.repeat(((0.0,), (0.05,)), len(S), 1)], -1), np.clip(tints(rng, ecorce, 0.10), 0, 1), np.broadcast_to(m.n, L.shape), np.dot(np.cross(L[0, 1] - L[0, 0], L[1, 0] - L[0, 0]), m.n) < 0)
    return b


def grue(b, pied, vers_, rng, haut=4.9, bras=2.6, mat='chene', tint=FUME, fer=FER, pend=1.35, bille=(2.7, 0.21), sens=(1, 0.10, 0.2), ecorce=(0.72, 0.68, 0.66)):
    """La grue à tenailles : un mât calé de pierres, un bras tourné vers vers_, sa chaîne et une bille au bout, couchée le long de sens."""
    p, d = np.asarray(pied, float), unit(np.asarray(vers_, float) * (1, 0, 1))
    t = np.asarray(teinte(tint))
    y = haut - 0.55
    tube(b, mat, [p - UP * 0.1, p + UP * haut * 0.5, p + UP * haut], (0.185, 0.165, 0.140), 12, tint=t, rng=rng)
    for k in range(9):
        a = k * 2 * math.pi / 9 + rng.uniform(-0.1, 0.1)
        boulder(b, p + (math.sin(a) * 0.38, 0.09, math.cos(a) * 0.38), (0.36, 0.27, 0.30), int(rng.integers(99)), 2, 'roc', tints(rng, (0.72, 0.74, 0.76), 0.08), rough=0.05)
    bout = p + UP * (y + 0.18) + d * bras
    poutre(b, mat, p + UP * y - d * 0.42, bout, 0.17, 0.20, UP, t * 1.05, 0.018, rng, bouts=2)
    poutre(b, mat, p + UP * (y - 1.35) + d * 0.10, p + UP * (y + 0.02) + d * bras * 0.58, 0.12, 0.13, UP, t, 0.014, rng)
    for q in (y - 0.16, y + 0.24):
        anneau(b, 'forge', p + UP * q, Y, 0.165, 0.016, fer, 18, 5)
    rouet = bout - d * 0.16 - UP * 0.24
    s = np.cross(UP, d)
    tournage(b, mat, [(0, -0.05), (0.15, -0.05), (0.115, 0), (0.15, 0.05), (0, 0.05)], rouet, s, 16, MIEL)
    for sg in (-1, 1):
        planche(b, 'forge', rouet + s * sg * 0.075 + UP * 0.20, rouet + s * sg * 0.075 - UP * 0.06, 0.06, 0.012, s * sg, fer, 0.002)
    croc = rouet + d * 0.15 - UP * pend
    chaine_en_ligne(b, [rouet + d * 0.15, croc], 0.085, 0.011, 'forge', FER_CLAIR)
    long, r = bille
    o = croc - UP * (0.38 + r)
    ax = unit(sens)
    ecart = unit(np.cross(UP, ax))
    grume(b, o - ax * long / 2, o + ax * long / 2, r, rng, tint=ecorce, mousse=0.1, noeuds=2, courbe=0.0, cotes=14)
    for sg in (-1, 1):                                                                              # les tenailles
        L = ecart * sg
        tube(b, 'forge', [croc - L * 0.07, croc - UP * 0.14 + L * 0.02, croc - UP * 0.28 + L * (r + 0.075), croc - UP * (0.40 + r * 0.9) + L * (r + 0.055), croc - UP * (0.42 + r * 1.15) + L * (r - 0.05)], (0.016, 0.020, 0.020, 0.017, 0.005), 7, tint=fer)
    rivet(b, croc - UP * 0.10, unit(ax * (1, 0, 1)), 0.030, 'forge', fer, 0.6, 8)
    anneau(b, 'forge', croc - UP * 0.01, ax, 0.05, 0.011, fer, 12, 5)
    # la corde qui monte la charge, son treuil contre le mât
    w = p + UP * 1.05 - d * 0.30
    tournage(b, mat, [(0, -0.26), (0.10, -0.26), (0.10, -0.22), (0.075, -0.20), (0.075, 0.20), (0.10, 0.22), (0.10, 0.26), (0, 0.26)], w, s, 12, t * 1.1)
    ligature(b, w, s, 0.078, 0.26, 0.013)
    cord(b, [w + UP * 0.06, p + UP * (y + 0.32) - d * 0.30, p + UP * (y + 0.36) + d * bras * 0.5, rouet + UP * 0.14], 0.014, 5, 0.9)
    tube(b, 'forge', [w + s * 0.26, w + s * 0.34, w + s * 0.34 + UP * 0.30, w + s * 0.52 + UP * 0.30], 0.014, 6, tint=fer)
    return b


def ailes(b, moyeu, rng, R=3.7, angle=22, bois=('chene', FUME), voile=LIN, bande=None, large=0.86, fer=FER):
    """Quatre ailes de moulin qui regardent +z : la vergue, le treillis, la toile à moitié roulée au bout."""
    c = np.asarray(moyeu, float)
    t = np.asarray(teinte(bois[1]))
    prof = lambda w: 0.10 - 0.26 * w                                                                # le treillis se vrille : il prend le vent
    for k in range(4):
        a = math.radians(angle + 90 * k)
        d, s = np.array((math.cos(a), math.sin(a), 0.0)), np.array((-math.sin(a), math.cos(a), 0.0))
        P = lambda q, w, z=0.0: c + d * q + s * w + Z * (prof(w) + z)
        poutre(b, bois[0], c, c + d * R, 0.13, 0.15, Z, tints(rng, t, 0.05), 0.014, rng)
        for w in (large * 0.52, large):
            poutre(b, bois[0], P(0.78, w), P(R - 0.05, w), 0.040, 0.045, Z, tints(rng, t * 1.1, 0.06), 0.006, rng)
        for q in np.arange(0.80, R - 0.02, 0.34):
            poutre(b, bois[0], P(q, -0.12), P(q, large + 0.04), 0.036, 0.040, Z, tints(rng, t * 1.1, 0.06), 0.006, rng)
        U_, V_ = np.meshgrid(np.linspace(0.84, R * 0.86, 13), np.linspace(0.09, large - 0.02, 6), indexing='ij')
        vv = (V_ - 0.09) / (large - 0.11)
        uu = (U_ - 0.84) / (R * 0.86 - 0.84)
        Q = c + U_[..., None] * d + V_[..., None] * s + Z * (prof(V_) + 0.035 + 0.055 * np.sin(np.pi * uu) * np.sin(np.pi * vv) + 0.012 * np.sin(9 * uu + 2 * vv + k))[..., None]
        if bande is None:
            toile(b, Q, 'toile', tints(rng, voile, 0.03))
        else:
            toile(b, Q, 'toile', None, [bande if 7 <= i <= 9 else voile for i in range(12)])
        for ligne in (Q[:, 0], Q[:, -1]):
            cord(b, ligne + Z * 0.004, 0.010, 4, 0.9)
        tube(b, 'toile', [P(R * 0.88, 0.06, 0.05), P(R * 0.89, large * 0.5, 0.07), P(R * 0.88, large, 0.05)], (0.045, 0.060, 0.045), 8, tint=np.asarray(teinte(voile)) * 0.95)
    tournage(b, 'forge', [(0, -0.05), (0.24, -0.05), (0.26, 0.06), (0.20, 0.20), (0.09, 0.26), (0, 0.27)], c, Z, 12, fer)
    for k in range(4):
        a = math.radians(angle + 90 * k)
        planche(b, 'forge', c + Z * 0.085 + np.array((math.cos(a), math.sin(a), 0)) * 0.15, c + Z * 0.085 + np.array((math.cos(a), math.sin(a), 0)) * 0.72, 0.09, 0.014, Z, fer, 0.003)
    return b


class Barque:
    """Les formes d'une barque de long mètres, l'étrave vers -x : S(t, f), t de l'étrave à l'étambot, f du plat-bord à la quille (côté z > 0)."""

    def __init__(self, long=5.4, demi=0.98, sol=0.52, creux=0.98):
        self.long, self.demi, self.sol, self.creux = long, demi, sol, creux

    def quille(self, t):
        t = np.asarray(t, float)
        return self.sol + 0.42 * np.clip(1 - t / 0.30, 0, 1) ** 2.4 + 0.20 * np.clip((t - 0.80) / 0.20, 0, 1) ** 2

    def bord(self, t):
        t = np.asarray(t, float)
        return self.sol + self.creux + 0.62 * (1 - t) ** 3.0 + 0.30 * t ** 4

    def S(self, t, f):
        t, f = np.broadcast_arrays(np.asarray(t, float), np.asarray(f, float))
        b = self.demi * np.maximum(np.sin(np.pi * np.clip(0.02 + 0.93 * t, 0, 1) ** 0.72) ** 0.70, 0.02)
        y0, y1 = self.bord(t), self.quille(t)
        x = self.long * (t - 0.5) - 0.62 * (1 - f) ** 1.3 * np.clip(1 - t / 0.35, 0, 1) ** 2 + 0.18 * (1 - f) * np.clip((t - 0.8) / 0.2, 0, 1) ** 2
        return np.stack([x, y1 + (y0 - y1) * (1 - np.sin(f * np.pi / 2) ** 1.35), b * np.cos(f * np.pi / 2) ** 0.72], -1)


def barque_en_chantier(rng, q=None, neuf=(0.98, 0.93, 0.83), virures=(0.52, 1.0, 5), peinte=None, cales=DERIVE):
    """Une barque sur ses tins : quille, étrave, couples, lisses, et les premières virures déjà clouées."""
    o, q = Bag(), q or Barque()
    N_ = np.asarray(teinte(neuf))
    t = np.linspace(0, 1, 27)
    K = q.S(t, np.ones(27)) * (1, 1, 0)
    for i in range(26):                                                                            # la quille
        poutre(o, 'chene', K[i] - UP * 0.03, K[i + 1] - UP * 0.03, 0.085, 0.16, UP, N_ * 0.95, 0.010, rng, caps=i in (0, 25))
    for k, tt in ((0, 0.0), (1, 1.0)):                                                             # l'étrave, l'étambot
        f = np.linspace(1, 0, 9)
        E = q.S(np.full(9, tt), f) * (1, 1, 0)
        E = np.vstack([E, E[-1] + unit(E[-1] - E[-2]) * 0.24])
        for i in range(9):
            poutre(o, 'chene', E[i], E[i + 1], 0.10, 0.17, np.cross(Z, unit(E[i + 1] - E[i])), N_ * 0.95, 0.012, rng, caps=i in (0, 8))
    for tt in np.linspace(0.10, 0.92, 11):                                                         # les couples
        f = np.linspace(0.985, 0.0, 10)
        for sg in (1, -1):
            p = q.S(np.full(10, tt), f) * (1, 1, sg)
            p = np.vstack([p, p[-1] + unit(p[-1] - p[-2]) * rng.uniform(0.05, 0.16)])
            p = p - (0, 0, 0.035 * sg)
            for i in range(10):
                out = unit(np.cross(X, p[i + 1] - p[i]))
                poutre(o, 'chene', p[i], p[i + 1], 0.065, 0.075, out, tints(rng, N_, 0.05), 0.008, rng, caps=i == 9)
        a = q.S(tt, 0.62)
        poutre(o, 'chene', a * (1, 1, 1), a * (1, 1, -1), 0.06, 0.11, UP, tints(rng, N_, 0.05), 0.008, rng)
    for f in (0.04, 0.26):                                                                         # les lisses provisoires
        for sg in (1, -1):
            L = q.S(t, np.full(27, f)) * (1, 1, sg) + (0, 0, 0.030 * sg)
            tube(o, 'chene', L, 0.026, 6, flat=0.55, up=UP, tint=np.clip(N_ * 1.02, 0, 1), rng=rng)
    f0, f1, n = virures
    bordage(o, 'chene', q.S, n, [N_ * (0.90 + 0.06 * (k % 2)) if peinte is None or k < n - 2 else np.asarray(peinte) for k in range(n)], rng, 24, 0.020, 1.5, N_ * 0.6, f=(f0, f1))
    for x in (-0.33, 0.02, 0.36):                                                                  # les tins, les étais
        tt = 0.5 + x
        y = float(q.quille(tt)) - 0.11
        poutre(o, 'bois', (q.long * x, y - 0.11, -0.62), (q.long * x, y - 0.11, 0.62), 0.24, 0.22, UP, tints(rng, cales, 0.05), 0.016, rng)
        poutre(o, 'bois', (q.long * x, (y - 0.22) / 2, -0.40), (q.long * x, (y - 0.22) / 2, 0.40), 0.22, max(y - 0.22, 0.05), UP, tints(rng, cales, 0.05), 0.016, rng)
        for sg in (1, -1):
            a = q.S(tt + 0.04, 0.20) * (1, 1, sg)
            poutre(o, 'bois', a + (0, 0, 0.02 * sg), (a[0] + 0.05, 0.0, a[2] + 0.62 * sg), 0.075, 0.075, X, tints(rng, cales, 0.07), 0.010, rng)
    return o
