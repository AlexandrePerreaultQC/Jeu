"""Les outils d'une mine (131.1) : rails et wagonnets, minerai, veines d'or, cadres de bois, trémie, roue de levage, haut fourneau, échafaudage.
Chaque pièce se bâtit autour de l'origine, son devant vers +z, posée sur y = 0."""
from grottes import *  # noqa: F401,F403
from grottes import Ch  # noqa: F401
from atelier import chaine
from batir import appareiller, voussoirs
from e105_grange import echelle
from ruine import monceau

RONDINS, MADRIERS = np.array((0.80, 0.74, 0.70)), np.array((0.60, 0.55, 0.53))              # le bois de mine : rondins écorcés, poutres
PEPITE = ('dorure', np.array((0.93, 0.87, 0.74)))
STERILE = np.array((0.66, 0.59, 0.54))                                                       # la roche qu'on sort


# --- Outils et petites charges ----------------------------------------------------------------------------------------------------------

def pioche(b, at, sens, plan, rng, long=0.86, fer=FER_CLAIR):
    """Une pioche : le bout du manche en « at », le fer à l'autre bout ; plan : la direction où pointent ses deux dents."""
    at, d = np.asarray(at, float), unit(sens)
    w = unit(np.asarray(plan, float) - d * np.dot(plan, d))
    tube(b, 'chene', [at, at + d * long * 0.5, at + d * (long + 0.05)], (0.019, 0.017, 0.022), 7, tint=tints(rng, BLOND, 0.06), rng=rng)
    x = np.linspace(-1, 1, 11)
    p = at + d * (long * (1 - 0.10 * x[:, None] ** 2)) + w * (x * 0.31)[:, None]
    prisme(b, 'forge', p, pan(0.042, 0.050, 0.010), np.cross(d, w), fer, scale=np.stack([np.interp(np.abs(x), (0, 0.25, 1), (1.25, 1.0, 0.16))] * 2, 1), rng=rng)
    return b


def pelle(b, at, sens, plan, rng, long=1.0):
    at, d = np.asarray(at, float), unit(sens)
    w = unit(np.cross(d, plan))
    n = np.cross(w, d)
    tube(b, 'chene', [at, at + d * long], (0.018, 0.017), 7, tint=tints(rng, BLOND, 0.06), rng=rng)
    u, v = np.meshgrid(np.linspace(-1, 1, 7), np.linspace(0, 1, 7), indexing='ij')
    P = at + d * (long + 0.34 * v)[..., None] + w * (0.125 * u * np.interp(v, (0, 0.6, 1), (0.92, 1.0, 0.30)))[..., None] + n * (0.030 * (u ** 2) - 0.02 * v)[..., None]
    toile(b, P, 'forge', FER_CLAIR)
    return b


def minerai(b, at, rx, rz, haut, rng, n=34, or_=0.22, roche=STERILE, taille=(0.13, 0.25), fond=True):
    """Une charge de minerai en dôme : des pierres cassées, et des pépites entre elles."""
    at = np.asarray(at, float)
    if fond:
        t, a = np.linspace(0, 1, 6), np.linspace(0, 2 * np.pi, 19)
        P = at + np.stack([np.outer(t, np.cos(a)) * rx, np.outer(1 - t ** 2, 0 * a + 1) * haut * 0.86 - 0.02, np.outer(t, np.sin(a)) * rz], -1)
        surface(b, 'terre', P, P[..., [0, 2]] / 1.6, np.broadcast_to((0.42, 0.38, 0.36), P.shape), UP)
    for _ in range(n):
        a, q = rng.uniform(0, 2 * np.pi), math.sqrt(rng.random()) * 0.97
        p = at + (math.cos(a) * q * rx, haut * (1 - q ** 2) * rng.uniform(0.86, 1.04), math.sin(a) * q * rz)
        k, s = rng.uniform(*taille), int(rng.integers(9999))
        if rng.random() < or_:
            pepite(b, p + UP * 0.03, k * 0.62, rng)
        else:
            boulder(b, p, (k * 1.35, k * 0.95, k * 1.10), s, 1, 'roc', tints(rng, roche, 0.16), turn(rng.uniform(0, 360)), 9, 0.10, 0.25)
    return b


def lingots(b, at, rng, rangs=(4, 3, 2), mat='dorure', tint=(0.93, 0.87, 0.74), long=0.26, large=0.105, haut=0.062, cap=0.0):
    """Une pile de lingots, chaque rang un peu décalé."""
    with sur(b, at, turn(cap)) as o:
        for r, n in enumerate(rangs):
            for i in range(n):
                x, z = (i - (n - 1) / 2) * (large + 0.012) + rng.normal(0, 0.003), rng.normal(0, 0.012)
                p = np.array(((x, r * (haut + 0.002) + haut / 2, z - long / 2), (x, r * (haut + 0.002) + haut / 2, z + long / 2)))
                prisme(o, mat, p, np.array(((-large / 2, -haut / 2), (-large * 0.36, haut / 2), (large * 0.36, haut / 2), (large / 2, -haut / 2))), UP, tints(rng, tint, 0.05), rng=rng)
    return b


def pepite(b, at, r, rng, tint=PEPITE[1]):
    """Une pépite : un éclat d'or à facettes vives."""
    boulder(b, at, (r * rng.uniform(1.0, 1.5), r * rng.uniform(0.7, 1.0), r), int(rng.integers(9999)), 1, PEPITE[0], tints(rng, np.asarray(tint) * rng.uniform(0.86, 1.08), 0.06), turn(*rng.uniform(0, 360, 3)), 11, 0.10, 0.02)


def veine(g, b, rng, oeil, suite, large=0.24, amas=24, quartz=(0.62, 0.59, 0.57), or_=(0.95, 0.90, 0.74)):
    """Une veine d'or dans la paroi : un filon de quartz aux bords déchirés, des fils d'or qui y courent, des amas de pépites.
    oeil : d'où l'on regarde (x, z) ; suite : [(cap en degrés, hauteur)…], le chemin qu'elle suit."""
    s = np.asarray(suite, float)
    n = 26 * (len(s) - 1) + 1
    t = np.linspace(0, len(s) - 1, n)
    f1, f2, f3 = rng.uniform(0, 6, 3)
    cap = np.radians(np.interp(t, range(len(s)), s[:, 0])) + 0.016 * np.sin(t * 7.0 + f1)
    y = np.interp(t, range(len(s)), s[:, 1]) + 0.10 * np.sin(t * 9.0 + f2) + 0.05 * np.sin(t * 23.0 + f3)
    d = np.stack([np.sin(cap), 0 * cap, np.cos(cap)], 1)
    fuseau = np.interp(np.abs(t / t[-1] * 2 - 1), (0, 0.7, 1), (1.0, 0.85, 0.08))
    demi = large * fuseau * (0.72 + 0.45 * np.sin(t * 5.1 + f2) ** 2)

    def nappe_(k, ecart, sort, i0=0, i1=n):                                                         # une bande de la paroi, de « k » en « k » demi-largeurs du filon
        P, N = [], []
        for q in range(len(k)):
            o = np.stack([np.full(n, oeil[0]), y + demi * ecart + k[q], np.full(n, oeil[1])], 1)[i0:i1]
            p_, m_ = g.paroi(o, d[i0:i1])
            P.append(p_ + m_ * sort[q])
            N.append(m_)
        return np.stack(P, 1), np.stack(N, 1)

    rangs = np.array((-1.0, -0.62, -0.2, 0.2, 0.62, 1.0))
    bords = [demi * r * (1 + (0.45 * rng.normal(0, 1, n) if abs(r) == 1 else 0.10 * rng.normal(0, 1, n))) for r in rangs]
    P, N = nappe_(bords, 0.0, (-0.03, 0.028, 0.050, 0.050, 0.028, -0.03))
    uv = np.stack([np.broadcast_to(t[:, None] * 0.9, P.shape[:2]), np.broadcast_to(rangs * 0.16, P.shape[:2])], -1)
    surface(b, 'neige', P, uv, np.asarray(quartz) * (rng.uniform(0.70, 1.10, (n, 6, 1)) * np.array((0.55, 0.85, 1, 1, 0.85, 0.55))[None, :, None]), N[n // 2, 2])
    for j in range(7):                                                                              # les fils d'or, coupés çà et là
        i0 = int(rng.integers(0, max(1, n - 18)))
        i1 = min(n, i0 + int(rng.integers(12, 34)))
        e = 0.55 * np.sin(np.linspace(0, rng.uniform(3, 8), n) + rng.uniform(0, 6))
        w = rng.uniform(0.020, 0.048) * np.sin(np.linspace(0.12, np.pi - 0.12, i1 - i0)) * (1 + 0.5 * rng.normal(0, 0.6, i1 - i0))
        ligne = np.zeros((3, n))
        ligne[0, i0:i1], ligne[2, i0:i1] = -w, w
        P2, N2 = nappe_(ligne, e, (0.052, 0.078, 0.052), i0, i1)
        surface(b, PEPITE[0], P2, np.stack([np.broadcast_to(np.arange(i1 - i0)[:, None] * 0.08, P2.shape[:2]), np.broadcast_to((0.0, 0.04, 0.08), P2.shape[:2])], -1), np.asarray(or_) * rng.uniform(0.88, 1.08), N2[len(N2) // 2, 1])
    for _ in range(amas):                                                                           # les amas de pépites
        i = int(rng.integers(3, n - 3))
        gros = rng.uniform(0.09, 0.21) * (0.55 + 0.45 * fuseau[i])
        for q in range(int(rng.integers(4, 11))):
            j = int(np.clip(i + round(rng.normal(0, 1.4 + 2.0 * gros * 6) * (q > 0)), 1, n - 2))
            k = int(np.clip(round(2.5 + rng.normal(0, 1.1) * (q > 0)), 0, 5))
            pepite(b, P[j, k] + N[j, k] * 0.01, gros * (1.0 if q == 0 else rng.uniform(0.25, 0.70)), rng, or_)
    return P[:, 2], N[:, 2]


# --- La voie -----------------------------------------------------------------------------------------------------------------------------

def rails(b, pts, rng, ecart=0.66, bois=(0.50, 0.47, 0.46), y=0.0, pas=0.62):
    """Une voie posée sur ses traverses, le long de ces points (x, z). Rend sa ligne."""
    p = Ch.spline(np.array([(x, y, z) for x, z in pts], float), max(12, 8 * len(pts)))
    L = lengths(p)
    d = unit(np.gradient(p, axis=0))
    w = np.cross(d, UP)
    for s in np.arange(0.25, L[-1] - 0.1, pas):
        q, e = (np.array([np.interp(s, L, c[:, k]) for k in range(3)]) for c in (p, w))
        q = q + unit(np.cross(UP, e)) * rng.normal(0, 0.03)
        poutre(b, 'chene', q - e * rng.uniform(0.52, 0.60) + UP * 0.030, q + e * rng.uniform(0.52, 0.60) + UP * 0.030, 0.17, 0.09, UP, tints(rng, bois, 0.12), 0.016, rng, bouts=1)
    for sx in (-1, 1):
        prisme(b, 'acier', p + w * sx * ecart / 2 + UP * 0.112, pan(0.048, 0.080, 0.010), UP, (0.60, 0.55, 0.53), (0.8, 0.8, 0.9, 1.0, 1.5, 1.0, 0.9, 0.8), rng)
    return p


def wagonnet(rng, charge=0.22, bois=(0.60, 0.55, 0.53), long=1.52, haut=0.74, fer=(0.52, 0.50, 0.51)):
    """Un wagonnet, dans le sens de la voie (z), ses roues sur les rails. charge : la part d'or du minerai, ou None s'il est vide."""
    o = Bag()
    y0, y1, b0, b1, l0, l1 = 0.47, 0.47 + haut, 0.31, 0.50, long / 2 - 0.13, long / 2
    for sx in (-1, 1):
        poutre(o, 'chene', (sx * 0.22, 0.40, -long / 2 - 0.10), (sx * 0.22, 0.40, long / 2 + 0.10), 0.12, 0.13, UP, tints(rng, bois, 0.08), 0.016, rng, bouts=1)
        for z in (-0.40, 0.40):
            tournage(o, 'forge', [(0.0, -0.045), (0.150, -0.045), (0.190, -0.040), (0.190, -0.022), (0.165, -0.018), (0.165, 0.036), (0.105, 0.030), (0.060, 0.050), (0.0, 0.052)][::-1 if sx < 0 else 1],
                     (sx * 0.33, 0.315, z), X * sx, 18, fer)
        for i in range(4):
            t = (i + 0.5) / 4
            x, z, y = b0 + (b1 - b0) * t, l0 + (l1 - l0) * t, y0 + haut * t
            planche(o, 'chene', (sx * x, y, -z), (sx * x, y, z), haut / 4 * 1.01, 0.038, (sx * haut, -(b1 - b0), 0), tints(rng, bois, 0.10), 0.007, rng)
            planche(o, 'chene', (-x, y, sx * z), (x, y, sx * z), haut / 4 * 1.01, 0.038, (0, -(l1 - l0), sx * haut), tints(rng, bois, 0.10), 0.007, rng)
        for sz in (-1, 1):
            poutre(o, 'forge', (sx * (b0 + 0.008), y0 - 0.01, sz * (l0 + 0.008)), (sx * (b1 + 0.008), y1 + 0.01, sz * (l1 + 0.008)), 0.060, 0.060, X * sx, fer, 0.010, rng)
        n = unit((sx * haut, -(b1 - b0), 0))
        for z in (-0.30, 0.30):
            bande(o, 'forge', [(sx * b0, y0 + 0.02, z), (sx * b1, y1 - 0.02, z)], [n, n], 0.062, 0.009, fer)
            rivets(o, [np.array((sx * (b0 + (b1 - b0) * t), y0 + haut * t, z)) + n * 0.009 for t in (0.12, 0.37, 0.63, 0.88)], n, 0.013, tint=FER_CLAIR)
        poutre(o, 'forge', (sx * (b1 + 0.012), y1 + 0.012, -l1 - 0.03), (sx * (b1 + 0.012), y1 + 0.012, l1 + 0.03), 0.062, 0.036, UP, fer, 0.008, rng)
        poutre(o, 'forge', (-b1 - 0.03, y1 + 0.012, sx * (l1 + 0.012)), (b1 + 0.03, y1 + 0.012, sx * (l1 + 0.012)), 0.062, 0.036, UP, fer, 0.008, rng)
        anneau(o, 'forge', (0, 0.40, sx * (long / 2 + 0.17)), X, 0.055, 0.014, fer)
    block(o, 'chene', (0, y0 + 0.02, 0), (b0 * 1.9, 0.04, l0 * 1.9), (0.30, 0.27, 0.26))
    if charge is not None:
        minerai(o, (0, y1 - 0.12, 0), b1 * 0.93, l1 * 0.93, 0.36, rng, 40, charge)
    return o


# --- Le bois qui tient la roche ----------------------------------------------------------------------------------------------------------

def cadre(b, rng, demi=3.45, haut=3.55, gros=0.30, bois=MADRIERS, frise_=None, liens=True):
    """Un cadre de mine dans le plan z = 0 : deux poteaux un peu couchés vers le milieu, un chapeau, ses liens, ses coins, ses frettes."""
    for sx in (-1, 1):
        a, h = np.array((sx * (demi + 0.12), -0.12, 0)), np.array((sx * (demi - 0.02), haut, 0))
        poutre(b, 'chene', a, h, gros, gros, X, tints(rng, bois, 0.07), 0.040, rng)
        block(b, 'roc', (a[0], 0.05, 0), (gros * 1.9, 0.26, gros * 1.9), tints(rng, STERILE * 0.95, 0.10), turn(rng.uniform(-9, 9)), 0.05, 0.02, rng, 0.4)
        for t in (0.10, 0.90):
            c = a + (h - a) * t
            q = np.array(((-1, 1), (1, 1), (1, -1), (-1, -1), (-1, 1))) * (gros / 2 + 0.006)
            bande(b, 'forge', [c + X * i + Z * j for i, j in q], [unit(X * i + Z * j) for i, j in q], 0.075, 0.010, FER)
        if liens:
            p = Ch.spline(np.array([(sx * (demi - 0.12), haut - 1.02, 0), (sx * (demi - 0.44), haut - 0.40, 0), (sx * (demi - 1.10), haut + 0.02, 0)]), 8)
            prisme(b, 'chene', p, pan(0.19, 0.21, 0.030), np.broadcast_to(Z, p.shape), tints(rng, bois, 0.07), None, rng)
        for k in range(2):                                                                      # les coins, entre le chapeau et la roche
            block(b, 'chene', (sx * (demi - 0.4 - 1.3 * k), haut + gros + 0.10, 0), (0.30, 0.14, 0.18), tints(rng, bois * 1.25, 0.08), turn(rng.uniform(-20, 20)), 0.01)
    y = haut + gros * 0.56
    poutre(b, 'chene', (-demi - 0.46, y, 0), (demi + 0.46, y, 0), gros * 1.06, gros * 1.12, UP, tints(rng, bois, 0.06), 0.044, rng, bouts=1, courbe=-0.05, n=7)
    if frise_:
        for sz in (-1, 1):
            f = Z * sz
            frise(b, 1, frise_, (-sz * (demi + 0.40), y - 0.02, sz * gros * 0.54), (sz * (demi + 0.40), y - 0.02, sz * gros * 0.54), f, gros * 0.70, GRAVE[1], retrait=0.004)
    return b


def garnir(b, rng, z0, z1, demi=3.45, haut=3.55, bois=RONDINS, cotes=(-1, 1), rangs=9, ciel=8, trous=0.16):
    """Ce qui retient les pierres entre deux cadres : des lattes contre les côtés, des rondins au-dessus des chapeaux."""
    for sx in cotes:
        for y in np.linspace(0.32, haut - 0.12, rangs):
            if rng.random() < trous:
                continue
            x = sx * (demi + 0.34 - 0.04 * y)
            e = rng.uniform(-0.05, 0.22, 2)
            planche(b, 'chene', (x, y + rng.normal(0, 0.03), z0 - e[0]), (x, y + rng.normal(0, 0.03), z1 + e[1]), rng.uniform(0.19, 0.30), 0.05, -X * sx, tints(rng, bois * 0.90, 0.12), 0.010, rng, n=3)
    for x in np.linspace(-demi + 0.1, demi - 0.1, ciel):
        r = rng.uniform(0.070, 0.105)
        e = rng.uniform(0.05, 0.35, 2)
        tube(b, 'ecorce', [(x + rng.normal(0, 0.05), haut + 0.42, z0 - e[0]), (x, haut + 0.40, (z0 + z1) / 2), (x + rng.normal(0, 0.05), haut + 0.42, z1 + e[1])], (r, r * 0.95, r * 0.88), 9, tint=tints(rng, bois, 0.12), rng=rng, bump=0.03)
    return b


def boisage(b, rng, long=3.4, haut=3.5, gros=0.28, bois=MADRIERS):
    """Un pan de bois adossé à la paroi d'une salle : son devant à z = 0.15, la roche derrière z = -0.4."""
    for x in np.linspace(-long / 2, long / 2, 3 if long > 3.0 else 2):
        poutre(b, 'chene', (x, -0.12, 0.06), (x, haut, -0.10), gros, gros, Z, tints(rng, bois, 0.07), 0.038, rng)
        block(b, 'roc', (x, 0.04, 0.04), (gros * 1.8, 0.24, gros * 1.8), tints(rng, STERILE * 0.95, 0.10), turn(rng.uniform(-9, 9)), 0.05, 0.02, rng, 0.4)
    poutre(b, 'chene', (-long / 2 - 0.42, haut + 0.14, -0.10), (long / 2 + 0.42, haut + 0.14, -0.10), gros, gros * 1.1, UP, tints(rng, bois, 0.06), 0.040, rng, bouts=1, n=5)
    frise(b, 1, 'entailles', (-long / 2 - 0.36, haut + 0.13, -0.10 + gros * 0.51), (long / 2 + 0.36, haut + 0.13, -0.10 + gros * 0.51), Z, gros * 0.55, GRAVE[1], retrait=0.004)
    for y in np.linspace(0.28, haut - 0.10, 10):
        if rng.random() < 0.88:
            planche(b, 'chene', (-long / 2 - rng.uniform(0.1, 0.4), y, -0.20 - 0.045 * y), (long / 2 + rng.uniform(0.1, 0.4), y + rng.normal(0, 0.03), -0.20 - 0.045 * y), rng.uniform(0.24, 0.33), 0.05, Z, tints(rng, RONDINS * 0.88, 0.12), 0.010, rng, n=3)
    return b


def echafaudage(rng, long=4.4, prof=1.45, haut=2.45, bois=RONDINS):
    """Un échafaud de rondins contre la paroi, son plancher au-dessus des têtes, son échelle."""
    o = Bag()
    for x in np.linspace(-long / 2, long / 2, 3):
        for z in (0.0, -prof):
            tube(o, 'ecorce', [(x + rng.normal(0, 0.04), -0.1, z), (x, haut + (1.05 if z == 0 else 0.1), z)], (0.092, 0.074), 9, tint=tints(rng, bois, 0.10), rng=rng, bump=0.03)
        tube(o, 'ecorce', [(x, haut - 0.12, 0.28), (x, haut - 0.10, -prof - 0.24)], (0.070, 0.066), 8, tint=tints(rng, bois, 0.10), rng=rng, bump=0.03)
        ligature(o, (x, haut - 0.12, 0), UP, 0.095, 0.16, 0.016)
    for y in (haut + 0.52, haut + 0.96):
        tube(o, 'ecorce', [(-long / 2 - 0.3, y, 0.05), (0, y - 0.02, 0.06), (long / 2 + 0.3, y, 0.05)], (0.048, 0.050, 0.044), 8, tint=tints(rng, bois, 0.10), rng=rng, bump=0.03)
    for i, z in enumerate(np.linspace(0.10, -prof - 0.05, 7)):
        planche(o, 'chene', (-long / 2 - rng.uniform(0.15, 0.40), haut + 0.02, z), (long / 2 + rng.uniform(0.15, 0.40), haut + 0.02, z), 0.235, 0.050, UP, tints(rng, MADRIERS * 1.25, 0.12), 0.008, rng, n=3)
    tube(o, 'ecorce', [(-long / 2, 0.25, 0.09), (0, haut - 0.35, 0.09)], (0.052, 0.046), 8, tint=tints(rng, bois, 0.1), rng=rng)
    tube(o, 'ecorce', [(long / 2, 0.25, 0.09), (0, haut - 0.35, 0.14)], (0.052, 0.046), 8, tint=tints(rng, bois, 0.1), rng=rng)
    echelle(o, (-long / 2 + 0.72, 0.0, 0.72), (-long / 2 + 0.72, haut + 0.55, 0.16), rng, tint=RONDINS)
    return o


# --- Les deux grosses machines, qui servent d'abri (2,6 m de côté, 3 m de haut) --------------------------------------------------------------

def tremie(rng, bois=MADRIERS, fer=(0.50, 0.49, 0.51)):
    """La trémie : un grand entonnoir de planches plein de minerai, sa goulotte devant."""
    o = Bag()
    p, y0, y1 = 1.13, 1.32, 2.50
    for sx in (-1, 1):
        for sz in (-1, 1):
            poutre(o, 'chene', (sx * p, -0.05, sz * p), (sx * p, y1 - 0.02, sz * p), 0.25, 0.25, X, tints(rng, bois, 0.07), 0.034, rng)
            block(o, 'roc', (sx * p, 0.06, sz * p), (0.44, 0.22, 0.44), tints(rng, STERILE, 0.10), turn(rng.uniform(-8, 8)), 0.05, 0.02, rng, 0.4)
    for d, w in ((X, Z), (-X, -Z), (-Z, X)):                                                      # le bas, clos de planches sur trois côtés
        cloison(o, 'chene', d * (p + 0.02) + w * (p - 0.1) * (1 if d[2] == 0 else 1) * 1.0 + UP * 0.14, np.cross(UP, d), UP, 2 * (p - 0.1), y0 - 0.10, 5, 0.045, bois * 1.12, rng)
    block(o, 'chene', (0, 0.66, 0.30), (2.0, 1.25, 0.10), (0.16, 0.15, 0.15))
    for d in (X, -X, Z, -Z):
        w = np.cross(UP, d)
        poutre(o, 'chene', d * (p + 0.03) - w * (p + 0.20) + UP * y0, d * (p + 0.03) + w * (p + 0.20) + UP * y0, 0.21, 0.23, UP, tints(rng, bois, 0.06), 0.030, rng, bouts=1)
        for i in range(5):                                                                      # l'entonnoir : cinq rangs de planches qui s'évasent
            t = (i + 0.5) / 5
            e, y = 0.86 + 0.40 * t, y0 + 0.10 + (y1 - y0 - 0.10) * t
            planche(o, 'chene', d * e - w * (e + 0.02) + UP * y, d * e + w * (e + 0.02) + UP * y, 0.262, 0.050, d * (y1 - y0 - 0.1) - UP * 0.40, tints(rng, bois * 1.16, 0.10), 0.009, rng)
        poutre(o, 'chene', d * 1.29 - w * 1.42 + UP * (y1 + 0.05), d * 1.29 + w * 1.42 + UP * (y1 + 0.05), 0.15, 0.17, UP, tints(rng, bois, 0.06), 0.022, rng, bouts=1)
        n = unit(d * (y1 - y0 - 0.1) - UP * 0.40)
        for q in (-0.55, 0.0, 0.55):
            a, z = d * 0.90 + w * q + UP * (y0 + 0.13), d * 1.25 + w * q * 1.3 + UP * (y1 - 0.02)
            bande(o, 'forge', [a + n * 0.004, z + n * 0.004], [n, n], 0.075, 0.010, fer)
            rivets(o, [a + (z - a) * t + n * 0.012 for t in (0.1, 0.36, 0.63, 0.9)], n, 0.016, tint=FER_CLAIR)
    minerai(o, (0, y1 - 0.14, 0), 1.17, 1.17, 0.68, rng, 120, 0.14, taille=(0.17, 0.36))
    # la goulotte et sa vanne
    for sx in (-1, 1):
        planche(o, 'chene', (sx * 0.31, 1.22, 0.62), (sx * 0.31, 0.92, 1.62), 0.30, 0.045, X * sx, tints(rng, bois * 1.1, 0.08), 0.008, rng)
    planche(o, 'chene', (0, 1.10, 0.60), (0, 0.79, 1.62), 0.60, 0.045, UP, tints(rng, bois * 1.1, 0.08), 0.008, rng)
    for i in range(18):
        t = rng.uniform(0.05, 0.92)
        k = rng.uniform(0.12, 0.22)
        boulder(o, (rng.uniform(-0.20, 0.20), 1.18 - 0.31 * t + 0.04, 0.60 + 1.02 * t), (k * 1.2, k * 0.8, k), int(rng.integers(9999)), 1, *(('dorure', PEPITE[1]) if rng.random() < 0.2 else ('roc', tints(rng, STERILE, 0.14))), None, 9, 0.12, 0.25)
    planche(o, 'forge', (-0.30, 1.36, 1.02), (0.30, 1.36, 1.02), 0.44, 0.020, Z, fer, 0.004, rng)
    tube(o, 'chene', [(0.30, 1.60, 1.06), (0.92, 1.72, 1.34)], (0.030, 0.026), 7, tint=BLOND, rng=rng)
    return o


def roue_de_levage(rng, r=1.30, large=1.05, bois=MADRIERS, fer=(0.50, 0.49, 0.51)):
    """La grande roue où l'on marche pour lever les charges : deux joues pleines, son arbre, son tambour de corde, ses deux chevalets. L'arbre est le long de x."""
    o = Bag()
    yc, demi = r + 0.17, large / 2
    c = np.array((0, yc, 0))
    a = np.linspace(0, 2 * np.pi, 41)
    for sx in (-1, 1):
        anneau_ = c + np.stack([np.full(41, sx * demi), np.cos(a) * (r - 0.07), np.sin(a) * (r - 0.07)], 1)
        prisme(o, 'chene', anneau_, pan(0.17, 0.13, 0.020), np.broadcast_to(X * sx, anneau_.shape), tints(rng, bois, 0.05), None, rng, caps=False)
        n = 11
        for i in range(n):                                                                       # la joue : des planches debout, sciées en rond
            z = (i - (n - 1) / 2) * 2 * (r - 0.12) / n
            h = math.sqrt(max((r - 0.12) ** 2 - (abs(z) + 0.09) ** 2, 0.02))
            planche(o, 'chene', c + (sx * (demi + 0.01), -h, z), c + (sx * (demi + 0.01), h, z), 2 * (r - 0.12) / n - 0.006, 0.040, X * sx, tints(rng, bois * 1.22, 0.11), 0.008, rng)
        for k in range(4):                                                                       # les rayons, par-dessus
            d = np.array((0, math.cos(k * np.pi / 4 + 0.2), math.sin(k * np.pi / 4 + 0.2)))
            poutre(o, 'chene', c + X * sx * (demi + 0.06) - d * (r - 0.10), c + X * sx * (demi + 0.06) + d * (r - 0.10), 0.13, 0.085, X * sx, tints(rng, bois, 0.06), 0.016, rng)
        tournage(o, 'forge', [(0.0, 0.10), (0.19, 0.10), (0.22, 0.03), (0.22, 0.0)], c + X * sx * (demi + 0.08), X * sx, 16, fer)
        for q in np.linspace(0, 2 * np.pi, 8, endpoint=False):
            rivet(o, c + X * sx * (demi + 0.13) + 0.16 * np.array((0, math.cos(q), math.sin(q))), X * sx, 0.018, tint=FER_CLAIR)
        x = sx * (demi + 0.34)                                                                    # le chevalet
        for sz in (-1, 1):
            poutre(o, 'chene', (x, -0.05, sz * 1.02), (x, yc + 0.02, sz * 0.13), 0.21, 0.21, X, tints(rng, bois, 0.06), 0.028, rng)
        poutre(o, 'chene', (x, 0.46, -0.92), (x, 0.46, 0.92), 0.15, 0.17, UP, tints(rng, bois, 0.06), 0.022, rng, bouts=1)
        poutre(o, 'chene', (x, yc + 0.20, -0.34), (x, yc + 0.20, 0.34), 0.23, 0.18, UP, tints(rng, bois, 0.06), 0.024, rng, bouts=1)
        poutre(o, 'chene', (x, 0.03, -1.26), (x, 0.03, 1.26), 0.28, 0.13, UP, tints(rng, bois, 0.06), 0.022, rng, bouts=1)
    for q in np.linspace(0, 2 * np.pi, 34, endpoint=False):                                       # le chemin où l'on marche
        d = np.array((0, math.cos(q), math.sin(q)))
        planche(o, 'chene', c - X * demi + d * (r - 0.03), c + X * demi + d * (r - 0.03), 2 * np.pi * r / 34 - 0.012, 0.040, d, tints(rng, bois * 1.25, 0.12), 0.007, rng)
    tournage(o, 'chene', [(0.085, -demi - 0.62), (0.105, -demi - 0.60), (0.105, demi + 0.56), (0.085, demi + 1.34)], c, X, 12, tints(rng, bois, 0.05))
    b0 = demi + 0.52                                                                               # le tambour et sa corde
    tournage(o, 'chene', [(0.26, 0.0), (0.26, 0.05), (0.17, 0.06), (0.17, 0.56), (0.26, 0.57), (0.26, 0.62), (0.10, 0.63)], c + X * b0, X, 16, tints(rng, bois, 0.05))
    t = np.linspace(0, 9 * 2 * np.pi, 150)
    cord(o, c + np.stack([b0 + 0.09 + 0.44 * t / t[-1], np.cos(t) * 0.195, np.sin(t) * 0.195], 1), 0.024, 5, 0.86)
    return o, c + np.array((b0 + 0.30, 0.0, 0.195))


def poulie(b, at, rng, r=0.24, haut=0.62, plan=X):
    """Une grosse poulie dans sa chape, pendue à une chaîne sous la voûte ; « at » : son axe."""
    at, d = np.asarray(at, float), unit(plan)
    tournage(b, 'chene', [(0.0, -0.05), (r, -0.05), (r * 0.80, -0.012), (r * 0.80, 0.012), (r, 0.05), (0.0, 0.05)], at, d, 20, MADRIERS)
    for s in (-1, 1):
        bande(b, 'forge', [at + d * s * 0.075 - UP * 0.10, at + d * s * 0.075 + UP * r * 1.2, at + d * s * 0.02 + UP * (r * 1.2 + 0.10)], [d * s] * 3, 0.085, 0.014, FER)
    tournage(b, 'forge', [(0.0, -0.11), (0.045, -0.105), (0.045, 0.105), (0.0, 0.11)], at, d, 10, FER_CLAIR)
    chaine(b, at + UP * (r * 1.2 + 0.08), at + UP * (r * 1.2 + 0.08 + haut), 0.0, 0.10, 0.014)
    return b


# --- Le haut fourneau ----------------------------------------------------------------------------------------------------------------------

def tuyau_de_fer(b, pts, r, rng, tint=(0.44, 0.44, 0.48), viroles=0.62):
    """Un conduit de tôle rivetée, viroles comprises."""
    p = Ch.spline(np.array(pts, float), max(8, 4 * len(pts)))
    tube(b, 'forge', p, np.full(len(p), r), 16, tint=tint, rng=rng)
    L = lengths(p)
    d = unit(np.gradient(p, axis=0))
    for s in np.arange(0.12, L[-1], viroles):
        q, e = (np.array([np.interp(s, L, c[:, k]) for k in range(3)]) for c in (p, d))
        tournage(b, 'forge', [(r + 0.002, -0.05), (r + 0.022, -0.045), (r + 0.022, 0.045), (r + 0.002, 0.05)], q, e, 16, np.asarray(tint) * 1.12)
        u = unit(np.cross(e, (0.3, 0.2, 1.0)))
        w = np.cross(e, u)
        for a in np.linspace(0, 2 * np.pi, 10, endpoint=False):
            n = u * math.cos(a) + w * math.sin(a)
            rivet(b, q + n * (r + 0.022), n, 0.014, tint=FER_CLAIR)
    return b


def soufflet(rng, long=1.75, bois=MADRIERS, cuir=(0.62, 0.42, 0.32)):
    """Un grand soufflet de forge : ses deux joues, son cuir plissé, sa tuyère vers +x."""
    o = Bag()
    t = np.linspace(0, 1, 15)
    demi = 0.10 + 0.44 * np.sin(np.pi * np.clip(t, 0, 1) ** 0.62 * 0.93) * np.interp(t, (0, 0.12, 1), (0.9, 1, 1))
    demi = demi[::-1]
    x = np.linspace(-long / 2, long / 2, 15)
    ouvre = np.interp(x, (-long / 2, long / 2), (0.52, 0.05))
    for s in (-1, 1):
        y = 0.92 + s * ouvre / 2
        P = np.stack([np.stack([x, y, k * demi], 1) for k in (-1, -0.5, 0, 0.5, 1)], 1)
        for dy in (0.0, s * 0.045):
            Q = P + (0, dy, 0)
            surface(o, 'chene', Q, Q[..., [0, 2]] / np.asarray(TILE['chene']), np.broadcast_to(bois * (1.25 if dy else 0.7), Q.shape), UP * s * (1 if dy else -1))
        for e in (-1, 1):
            bord = np.stack([P[:, 0 if e < 0 else -1], P[:, 0 if e < 0 else -1] + (0, s * 0.045, 0)], 1)
            surface(o, 'chene', bord, bord[..., [0, 1]], np.broadcast_to(bois, bord.shape), Z * e)
    k = 25
    for e in (-1, 1):
        P = np.empty((15, k, 3))
        q = np.linspace(-1, 1, k)
        P[..., 0] = x[:, None]
        P[..., 1] = 0.92 + ouvre[:, None] / 2 * q
        P[..., 2] = e * (demi[:, None] + 0.055 * (1 - np.abs(((q * 3.5) % 1) * 2 - 1)) * np.interp(x, (-long / 2, long / 2), (1.2, 0.3))[:, None])
        surface(o, 'basane', P, P[..., [0, 1]] / 1.2, np.asarray(cuir) * (0.70 + 0.5 * (1 - np.abs(((q * 3.5) % 1) * 2 - 1)))[None, :, None] * np.ones(P.shape), Z * e)
    tournage(o, 'laiton', [(0.105, 0.0), (0.075, 0.12), (0.045, 0.60), (0.056, 0.62), (0.0, 0.62)], (long / 2 - 0.02, 0.92, 0), X, 12, (0.70, 0.66, 0.66))
    for sx in (-0.62, 0.45):
        for sz in (-1, 1):
            poutre(o, 'chene', (sx, -0.04, sz * 0.62), (sx, 1.52, sz * 0.56), 0.13, 0.13, X, tints(rng, bois, 0.06), 0.018, rng)
        poutre(o, 'chene', (sx, 0.56, -0.70), (sx, 0.56, 0.70), 0.12, 0.13, UP, tints(rng, bois, 0.06), 0.018, rng, bouts=1)
        poutre(o, 'chene', (sx, 1.50, -0.70), (sx, 1.50, 0.70), 0.12, 0.13, UP, tints(rng, bois, 0.06), 0.018, rng, bouts=1)
    tube(o, 'chene', [(-long / 2 + 0.1, 1.30, 0), (-long / 2 - 0.62, 1.06, 0)], (0.036, 0.030), 8, tint=BLOND, rng=rng)
    return o


def haut_fourneau(rng, pierre_=(0.50, 0.50, 0.55), fer=(0.44, 0.44, 0.48)):
    """Le haut fourneau, adossé à la paroi : trois étages de gros blocs cerclés de fer, une gueule à crocs entre deux dragons, sa hotte de tôle."""
    o = Bag()
    p = np.asarray(pierre_)
    etages = ((2.25, 1.45, 0.0, 2.36), (1.80, 1.20, 2.36, 3.86), (1.36, 0.96, 3.86, 4.96))              # demi-largeur, avancée, bas, haut
    w, h, y = 1.62, 1.62, 0.42                                                                       # la gueule
    for k, (dx, dz, y0, y1) in enumerate(etages):
        front, gauche, droite = Mur((-dx, 0, dz), (dx, 0, dz), y1), Mur((-dx, 0, -1.6), (-dx, 0, dz), y1), Mur((dx, 0, dz), (dx, 0, -1.6), y1)
        if k == 0:
            front.percer(dx - w / 2 - 0.02, dx + w / 2 + 0.02, y, y + h - 0.12)
        for m in (front, gauche, droite):
            appareiller(o, m, y0, y1, rng, 0.40, (0.50, 1.00), 'roc', p, (0.010, 0.045), 0.030, 0.014, 0.12, fond=(0.20, 0.19, 0.20), inegal=0.12)
        if k:                                                                                       # le rebord de l'étage du dessous, en glacis
            q, r = etages[k - 1][:2]
            for a, b, c, d in (((-q, y0 - 0.02, r), (q, y0 - 0.02, r), (dx, y0 + 0.30, dz), (-dx, y0 + 0.30, dz)), ((-q, y0 - 0.02, -1.6), (-q, y0 - 0.02, r), (-dx, y0 + 0.30, dz), (-dx, y0 + 0.30, -1.6)),
                               ((q, y0 - 0.02, r), (q, y0 - 0.02, -1.6), (dx, y0 + 0.30, -1.6), (dx, y0 + 0.30, dz))):
                quad(o, 'roc', a, b, c, d, p * 1.12)
        yb = y1 - 0.30                                                                              # la ceinture de fer
        c = [np.array(q, float) for q in ((-dx - 0.05, yb, -1.5), (-dx - 0.05, yb, dz + 0.05), (dx + 0.05, yb, dz + 0.05), (dx + 0.05, yb, -1.5))]
        for a, b, n in ((c[0], c[1], -X), (c[1], c[2], Z), (c[2], c[3], X)):
            bande(o, 'forge', [a, b], [n, n], 0.17, 0.022, fer)
            s = np.arange(0.18, np.linalg.norm(b - a), 0.36)
            rivets(o, [a + unit(b - a) * q + n * 0.022 for q in s], n, 0.030, tint=FER_CLAIR)
    front = Mur((-2.25, 0, 1.45), (2.25, 0, 1.45), 2.36)
    voussoirs(o, front, 2.25, y, w, h, w / 2, 0.36, 0.09, rng, 'roc', p * 1.18, 11, 0.030, 0.10, nu=0.02, cle=p * 1.4)
    block(o, 'roc', (0, y - 0.13, 1.56), (w + 1.0, 0.26, 0.42), tints(rng, p * 1.1, 0.05), None, 0.04, 0.02, rng, 0.4)
    # le feu dedans
    R = 1.0
    a = np.linspace(0, np.pi, 13)
    contour_ = np.vstack([[(w / 2, y)], np.stack([np.cos(a) * w / 2, y + h - w / 2 + np.sin(a) * w / 2], 1), [(-w / 2, y)]])
    P = np.stack([np.stack([contour_[:, 0] * k, y + (contour_[:, 1] - y) * k, np.full(len(contour_), 1.50 - R * d)], 1) for d, k in ((0, 1.0), (0.5, 0.94), (1.0, 0.72))], 1)
    surface(o, 'lueur', P, P[..., [0, 1]], np.array(((0.60, 0.16, 0.05), (1.0, 0.40, 0.10), (1.0, 0.62, 0.20)))[None] * np.ones((len(contour_), 1, 1)), -UP)
    fond_ = P[:, -1]
    o.add('lueur', np.vstack([[fond_.mean(0)], fond_]), [(0, i, i % len(fond_) + 1) for i in range(1, len(fond_) + 1)], np.vstack([[(0.5, 0.5)], fond_[:, :2]]), (1.0, 0.74, 0.30), np.broadcast_to(Z, (len(fond_) + 1, 3)))
    braises(o, (0, y + 0.02, 1.02), 0.68, rng, 60, 0.09)
    feu(o, (0, y + 0.16, 0.95), 0.62, 11.0, 3.6)
    for i, x in enumerate(np.linspace(-0.66, 0.66, 6)):                                              # les crocs
        long = (0.46, 0.34, 0.26, 0.26, 0.34, 0.46)[i]
        yt = y + h - w / 2 + math.sqrt(max((w / 2) ** 2 - x * x, 0)) + 0.06
        tournage(o, 'forge', [(0.085, 0.0), (0.066, long * 0.45), (0.0, long)], (x, yt, 1.58), -UP, 8, FER_CLAIR)
        if i in (0, 1, 4, 5):
            tournage(o, 'forge', [(0.075, 0.0), (0.056, 0.12), (0.0, 0.26)], (x, y - 0.01, 1.62), UP, 8, FER_CLAIR)
    for sx in (-1, 1):
        sculpture(o, 'dragon', 'ardoise', (sx * 1.52, 1.72, 1.62), unit((sx * 0.30, -0.10, 1.0)), UP, 1.75, p * (1.45, 1.42, 1.44), 3600, creux=0.55)
        yeux(o, (sx * 1.52, 1.72, 1.62), unit((sx * 0.30, -0.10, 1.0)), UP, 1.75)
        block(o, 'roc', (sx * 1.50, 1.30, 1.50), (0.46, 0.42, 0.34), tints(rng, p * 1.1, 0.05), None, 0.06, 0.02, rng, 0.4)
    # la hotte
    for i in range(8):
        a0, a1 = i * np.pi / 4 + np.pi / 8, (i + 1) * np.pi / 4 + np.pi / 8
        q = [np.array((math.sin(t) * r * 1.35, yy, math.cos(t) * r - 0.28)) for t, r, yy in ((a0, 1.02, 4.94), (a1, 1.02, 4.94), (a1, 0.52, 6.02), (a0, 0.52, 6.02))]
        quad(o, 'forge', *q, np.asarray(fer) * rng.uniform(0.9, 1.15))
        bande(o, 'forge', [q[0], q[3]], [unit(q[0] * (1, 0, 1) + UP * 0.4)] * 2, 0.09, 0.012, np.asarray(fer) * 1.15)
        rivets(o, [q[0] + (q[3] - q[0]) * t + unit(q[0] * (1, 0, 1)) * 0.016 for t in (0.1, 0.3, 0.5, 0.7, 0.9)], unit(q[0] * (1, 0, 1)), 0.022, tint=FER_CLAIR)
    tuyau_de_fer(o, [(0, 5.95, -0.28), (0, 7.2, -0.28), (0, 9.0, -0.30)], 0.50, rng, fer)
    # la rigole où coule le métal, et son bassin
    gouttiere = Ch.spline(np.array([(0, y + 0.03, 1.55), (-0.02, 0.36, 1.90), (-0.30, 0.24, 2.35), (-0.95, 0.20, 2.62)]), 14)
    d = unit(np.gradient(gouttiere, axis=0))
    ww = unit(np.cross(d, UP))
    for s in (-1, 1):
        prisme(o, 'roc', gouttiere + ww * s * 0.21 - UP * 0.03, pan(0.16, 0.24, 0.03), UP, p * 1.15, None, rng)
    P = np.stack([gouttiere + ww * s * 0.13 + UP * (0.005 + 0.012 * (s == 0)) for s in (-1, 0, 1)], 1)
    surface(o, 'lueur', P, np.stack(np.broadcast_arrays(np.linspace(0, 2, 14)[:, None], np.array((0.2, 0.5, 0.8))), -1), np.array(((1.0, 0.42, 0.10), (1.0, 0.80, 0.36), (1.0, 0.42, 0.10)))[None] * np.ones((14, 1, 1)), UP)
    c = np.array((-1.55, 0, 2.78))
    for i in range(9):
        t = i * 2 * np.pi / 9
        block(o, 'roc', c + (math.sin(t) * 0.60, 0.15, math.cos(t) * 0.60), (0.44, 0.34, 0.27), tints(rng, p * 1.12, 0.08), turn(math.degrees(t)), 0.05, 0.02, rng, 0.4)
    t = np.linspace(0, 2 * np.pi, 21)
    o.add('lueur', np.vstack([[c + UP * 0.225], c + np.stack([np.sin(t) * 0.52, 0 * t + 0.22, np.cos(t) * 0.52], 1)]), [(0, i, i + 1) for i in range(1, 21)], np.vstack([[(0.5, 0.5)], np.stack([np.sin(t), np.cos(t)], 1) * 0.4 + 0.5]),
          np.vstack([[(1.0, 0.86, 0.46)], np.tile((1.0, 0.46, 0.12), (21, 1))]), np.broadcast_to(UP, (22, 3)))
    o.lights.append([-1.45, 0.75, 2.70, 'ff8a34', 7.0, 2.2])
    o.halos.append([-1.55, 0.35, 2.78, 'ff8a34', 1.1])
    return o


def grue_a_creuset(rng, haut=3.1, bras=1.75, bois=MADRIERS):
    """Une potence qui tourne, son creuset plein de métal au bout d'une chaîne (au-dessus des têtes)."""
    o = Bag()
    poutre(o, 'chene', (0, -0.05, 0), (0, haut, 0), 0.26, 0.26, X, tints(rng, bois, 0.05), 0.034, rng)
    poutre(o, 'chene', (-0.45, haut - 0.10, 0), (bras + 0.18, haut - 0.10, 0), 0.20, 0.22, UP, tints(rng, bois, 0.05), 0.028, rng, bouts=1)
    poutre(o, 'chene', (0.10, haut - 1.10, 0), (bras * 0.72, haut - 0.20, 0), 0.16, 0.16, Z, tints(rng, bois, 0.05), 0.022, rng)
    block(o, 'roc', (0, 0.10, 0), (0.80, 0.28, 0.80), tints(rng, STERILE, 0.05), None, 0.06, 0.02, rng, 0.4)
    for y in (0.55, haut - 0.42):
        q = np.array(((-1, 1), (1, 1), (1, -1), (-1, -1), (-1, 1))) * 0.137
        bande(o, 'forge', [np.array((i, y, j)) for i, j in q], [unit(X * i + Z * j) for i, j in q], 0.09, 0.012, FER)
    y = haut - 0.98
    chaine(o, (bras, haut - 0.22, 0), (bras, y + 0.46, 0), 0.0, 0.075, 0.011)
    for s in (-1, 1):
        bande(o, 'forge', [(bras + s * 0.02, y + 0.46, 0), (bras + s * 0.33, y + 0.20, 0), (bras + s * 0.34, y - 0.04, 0)], [X * s] * 3, 0.055, 0.014, FER)
    tournage(o, 'forge', [(0.0, -0.36), (0.20, -0.35), (0.28, -0.20), (0.31, 0.06), (0.34, 0.08), (0.34, 0.12), (0.29, 0.12), (0.27, 0.04)], (bras, y, 0), UP, 18, (0.40, 0.39, 0.42))
    t = np.linspace(0, 2 * np.pi, 17)
    o.add('lueur', np.vstack([[(bras, y + 0.06, 0)], np.stack([bras + np.sin(t) * 0.28, 0 * t + y + 0.05, np.cos(t) * 0.28], 1)]), [(0, i, i + 1) for i in range(1, 17)], np.vstack([[(0.5, 0.5)], np.stack([np.sin(t), np.cos(t)], 1) * 0.4 + 0.5]), (1.0, 0.70, 0.30), np.broadcast_to(UP, (18, 3)))
    o.halos.append([bras, y + 0.12, 0, 'ff9a40', 0.7])
    return o


def lustre(b, at, haut, rng, r=0.92, n=8, tint=(0.46, 0.46, 0.49), ton='ffb873', portee=14.0, force=4.2):
    """Une couronne de fer et ses bougies, pendue à trois chaînes ; « at » : le milieu de la couronne ; haut : jusqu'à la voûte."""
    at = np.asarray(at, float)
    a = np.linspace(0, 2 * np.pi, 33)
    p = at + np.stack([np.sin(a) * r, 0 * a, np.cos(a) * r], 1)
    bande(b, 'forge', p, unit((p - at) * (1, 0, 1)), 0.11, 0.020, tint, caps=False)
    bande(b, 'forge', p[::-1] * 1.0 - unit((p[::-1] - at) * (1, 0, 1)) * 0.004, -unit((p[::-1] - at) * (1, 0, 1)), 0.11, 0.002, np.asarray(tint) * 0.7, caps=False)
    for k in range(n):
        q = at + np.array((math.sin(k * 2 * np.pi / n), 0, math.cos(k * 2 * np.pi / n))) * r
        tournage(b, 'forge', [(0.0, 0.04), (0.055, 0.045), (0.070, 0.075), (0.060, 0.075), (0.0, 0.06)], q, UP, 9, tint)
        tournage(b, 'crepi', [(0.026, 0.06), (0.025, 0.06 + rng.uniform(0.09, 0.15)), (0.0, 0.20)], q, UP, 8, (0.96, 0.90, 0.76))
        tournage(b, 'lueur', [(0, 0.20), (0.015, 0.225), (0.010, 0.265), (0, 0.30)], q, UP, 6, (1.0, 0.80, 0.42))
        b.halos.append([*(q + UP * 0.25), 'ffb760', 0.24])
    for k in range(3):
        q = at + np.array((math.sin(k * 2 * np.pi / 3 + 0.3), 0, math.cos(k * 2 * np.pi / 3 + 0.3))) * r * 0.98
        chaine(b, q + UP * 0.04, at + UP * 1.15, 0.0, 0.085, 0.011)
    chaine(b, at + UP * 1.13, at + UP * haut, 0.0, 0.11, 0.014)
    b.lights.append([at[0], at[1] + 0.1, at[2], ton, portee, force])
    return b
