"""Le temple enfoui (131.2) : arcs, colonnes, sphère armillaire, porte ronde et façade que la guilde a bâtis sous la montagne, et qu'elle a repris.
Chaque pièce se bâtit autour de l'origine, son devant vers +z, posée sur y = 0."""
from grottes import *  # noqa: F401,F403
from grottes import Ch, _bloc, bruit  # noqa: F401
from chasse import oriente, rameaux
from batir import CALCAIRE, Mur, appareiller, pave, voussoirs  # noqa: F401
from glacier import burst, shard  # noqa: F401
from noble import colonne, modillons, moulure
from ruine import boite, monceau  # noqa: F401
from sacre import soleil

BLANCHE = np.array((0.84, 0.82, 0.77))                                                       # la pierre du temple
SOMBRE_ = np.array((0.60, 0.62, 0.64))                                                       # ses assises foncées
AIRAIN = np.array((0.80, 0.80, 0.70))                                                        # le bronze de ses machines, sur « laiton »
VERT = '6cf0b8'                                                                              # la lueur de son cristal
VERTS = ((0.36, 1.0, 0.72), (0.24, 0.90, 0.66), (0.60, 1.0, 0.82))


def section(demi=DEMI, haut=HAUT, rond=ROND, k=26):
    """L'arc d'une galerie, du pied droit au pied gauche, en k + 1 points à égale distance : points (x, y) et leurs normales vers la roche."""
    t = np.linspace(0, np.pi, 2000)
    c, s = np.cos(t), np.sin(t)
    p = np.stack([demi * np.sign(c) * np.abs(c) ** (2 / rond), haut * np.abs(s) ** (2 / rond)], 1)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    q = np.stack([np.interp(np.linspace(0, L[-1], k + 1), L, p[:, i]) for i in range(2)], 1)
    d = np.gradient(q, axis=0)
    return q, unit(np.stack([d[:, 1], -d[:, 0]], 1))


def doubleau(b, rng, demi=DEMI, haut=HAUT, k=25, epais=0.46, large=0.62, dedans=0.13, tint=BLANCHE, cle=None, manque=(), mat='taille'):
    """Un arc de pierre qui tient la galerie (dans le plan z = 0), ses deux pilastres et sa clé. dedans : ce qui dépasse de la roche ; manque : ses pierres tombées."""
    q, n = section(demi, haut, k=k)
    for i in range(k):
        if i in manque:
            continue
        a, z = np.array((*q[i], 0.0)), np.array((*q[i + 1], 0.0))
        d, o = unit(z - a), np.array((*unit(n[i] + n[i + 1]), 0.0))
        clef = i == k // 2
        e = epais + (0.16 if clef else 0.0)
        w = large + (0.12 if clef else 0.05 * (i % 2))
        at = (a + z) / 2 + o * (e / 2 - dedans - (0.10 if clef else 0))
        block(b, mat, at, (np.linalg.norm(z - a) - 0.014, e, w), tints(rng, np.asarray(tint) * (1.08 if clef else 1.0), 0.07, 0.01), np.stack([d, o, np.cross(d, o)], 1), 0.030, 0.008, rng, 0.3)
        if clef and cle:
            for sg in (-1, 1):
                signe(b, 2, cle, at + Z * sg * (w / 2 + 0.004), Z * sg, 0.44, tint=OR)
    for sx in (-1, 1):                                                                              # le socle et l'imposte de chaque pilastre
        for y, h, e, w in ((0.21, 0.42, 0.62, 0.84), (2.30, 0.20, 0.60, 0.80)):
            x = sx * (demi * (1 - (y / haut) ** ROND) ** (1 / ROND) + e / 2 - dedans - 0.07)
            block(b, mat, (x, y, 0), (e, h, w), tints(rng, np.asarray(tint) * 1.05, 0.05), None, 0.035, 0.006, rng, 0.3)
    return b


def fut_brise(b, at, r, haut, rng, mat='taille', tint=BLANCHE, cannelures=20, casse=0.55, axe=UP, chair=(0.92, 0.90, 0.85), bas=0.0):
    """Un tambour de colonne cannelé, cassé en haut (et en bas si « bas ») : rayon r, haut m le long de « axe »."""
    n = cannelures * 4
    a = np.linspace(0, 2 * np.pi, n + 1)
    f = 1 - 0.035 * np.array([0.0, 0.72, 1.0, 0.72])[np.arange(n + 1) % 4]
    g, pente = int(rng.integers(9999)), rng.uniform(0, 6.28)
    m, at = basis_(axe), np.asarray(at, float)

    def bris(x, z, s):
        """La cassure : de grands éclats plats, l'un plus haut que l'autre."""
        i, j, _ = _bloc(x / (0.62 * r) + 9.1 + s, z / (0.62 * r) + 4.3, 0.5, g, 0.55)[0], 0, 0
        return 0.55 * (i - 0.5) + 0.55 * bruit(x / r * 1.2 + s, z / r * 1.2, 0.5, g + 3) + 0.42 * (x * math.cos(pente + s) + z * math.sin(pente + s)) / r

    def bout(y, s, ampleur):
        return np.array([y + ampleur * bris(math.sin(t) * r, math.cos(t) * r, s) for t in a[:-1]] + [y + ampleur * bris(0.0 + math.sin(0) * r, r, s)])
    h1 = bout(haut - casse * 0.5, 0.0, casse)
    h0 = bout(0.0, 5.0, bas) if bas else 0 * a
    k = max(4, int(haut / 0.5))
    t = np.linspace(0, 1, k + 1)
    Y_ = h0[:, None] + (h1 - h0)[:, None] * t
    R_ = (r * f)[:, None] * (1 - 0.03 * t)
    P = np.stack([np.sin(a)[:, None] * R_, Y_, np.cos(a)[:, None] * R_], -1)
    c = np.asarray(tints(rng, tint, 0.04)) * (0.86 + 0.18 * (f - f.min()) / (f.max() - f.min()))[:, None, None] * np.ones(P.shape)
    surface(b, mat, P @ m.T + at, np.stack([np.broadcast_to((a * r)[:, None], Y_.shape), Y_], -1) / np.asarray(TILE[mat]), c, (*(at + m @ np.array((0, haut / 2, 0))), 1))
    for y, sg, s, ampleur in ((haut - casse * 0.5, 1, 0.0, casse), (0.0, -1, 5.0, bas)):
        if not ampleur:
            continue
        v, F_ = [(0.0, y + ampleur * bris(0.0, 0.0, s), 0.0)], []
        for q in (0.36, 0.70):
            v += [(math.sin(w) * r * q, y + ampleur * bris(math.sin(w) * r * q, math.cos(w) * r * q, s), math.cos(w) * r * q) for w in a[:-1:4]]
        v += [(math.sin(w) * r * f[i] * 0.985, (h1 if sg > 0 else h0)[i], math.cos(w) * r * f[i] * 0.985) for i, w in enumerate(a[:-1])]
        c0 = cannelures
        F_ += [(0, 1 + i, 1 + (i + 1) % c0) for i in range(c0)]
        for i in range(c0):
            j = (i + 1) % c0
            F_ += [(1 + i, 1 + c0 + i, 1 + c0 + j), (1 + i, 1 + c0 + j, 1 + j)]
            e = 1 + 2 * c0
            F_ += [(1 + c0 + i, e + 4 * i + q, e + 4 * i + q + 1) for q in range(2)] + [(1 + c0 + i, e + 4 * i + 2, 1 + c0 + j), (1 + c0 + j, e + 4 * i + 2, e + 4 * i + 3), (1 + c0 + j, e + 4 * i + 3, e + (4 * i + 4) % n)]
        v = np.array(v)
        F_ = oriente(v, F_, (0, sg, 0))
        q = v[F_].reshape(-1, 3)
        nn = np.repeat(unit(np.cross(q[1::3] - q[0::3], q[2::3] - q[0::3])), 3, 0)
        teintes = np.repeat(np.asarray(chair) * rng.uniform(0.84, 1.10, (len(F_), 1)), 3, 0)
        b.add('roc', q @ m.T + at, np.arange(len(q)).reshape(-1, 3), q[:, [0, 2]] / 1.4, np.clip(teintes, 0, 1), nn @ m.T)
    return b


def basis_(axe):
    y = unit(np.asarray(axe, float))
    x = unit(np.cross(y, (0.0, 0, 1) if abs(y[2]) < 0.9 else (1.0, 0, 0)))
    return np.stack([x, y, np.cross(x, y)], 1)


def souche(rng, r=1.02, tint=BLANCHE):
    """Le premier abri de la salle (2,6 x 3 x 2,6 m) : ce qui reste d'une colonne géante, sur son socle."""
    o = Bag()
    c = np.asarray(tint)
    for y, h, w in ((0.17, 0.34, 2.60), (0.47, 0.26, 2.40)):
        for ix in (-1, 0, 1):
            for iz in (-1, 0, 1):
                if ix or iz:
                    block(o, 'taille', (ix * w / 3, y, iz * w / 3), (w / 3 - 0.008, h, w / 3 - 0.008), tints(rng, c * 0.96, 0.06, 0.01), None, 0.035, 0.010, rng, 0.35)
    tournage(o, 'taille', [(1.14, 0.60), (1.20, 0.68), (1.20, 0.80), (1.14, 0.88), (1.06, 0.92), (1.05, 0.98), (1.10, 1.03), (1.10, 1.10), (1.02, 1.16)], (0, 0, 0), UP, 48, tints(rng, c * 1.03, 0.03))
    tournage(o, 'laiton', [(1.055, 0.925), (1.085, 0.95), (1.055, 0.975)], (0, 0, 0), UP, 48, OR)
    fut_brise(o, (0, 1.14, 0), r, 2.10, rng, tint=c, casse=0.70)
    return o


# --- La sphère armillaire ---------------------------------------------------------------------------------------------------------------

def cercle(b, centre, axe, r, large, epais, tint, mat='laiton', n=64, frise_=None, plat=False):
    """Un anneau de métal ; large : sa largeur le long de l'axe (ou, « plat », dans son plan)."""
    m = basis_(axe)
    a = np.linspace(0, 2 * np.pi, n + 1)
    o = np.stack([np.sin(a), 0 * a, np.cos(a)], 1) @ m.T
    c = np.asarray(centre, float)
    if plat:                                                                                       # l'horizon : une couronne plate, vue de dessus et de dessous
        for sg in (1, -1):
            P = np.stack([c + o * q + m[:, 1] * sg * epais / 2 for q in (r - large / 2, r + large / 2)], 1)
            surface(b, mat, P, np.stack([np.broadcast_to((a * r)[:, None], P.shape[:2]), np.broadcast_to((0.0, large), P.shape[:2])], -1) / 0.5, tint, m[:, 1] * sg)
        for q, sg in ((r - large / 2, -1), (r + large / 2, 1)):
            P = np.stack([c + o * q + m[:, 1] * k * epais / 2 for k in (-1, 1)], 1)
            surface(b, mat, P, np.stack([np.broadcast_to((a * r)[:, None], P.shape[:2]), np.broadcast_to((0.0, epais), P.shape[:2])], -1) / 0.5, tint, (*c, 1) if sg > 0 else (*c, 1)) if sg > 0 else _dedans(b, mat, P, a * r, tint, c)
        return b
    for q, sg in ((r, 1), (r - epais, -1)):
        P = np.stack([c + o * q + m[:, 1] * k * large / 2 for k in (-1, 1)], 1)
        if sg > 0:
            surface(b, mat, P, np.stack([np.broadcast_to((a * r)[:, None], P.shape[:2]), np.broadcast_to((0.0, large), P.shape[:2])], -1) / 0.5, tint, (*c, 1))
        else:
            _dedans(b, mat, P, a * r, tint, c)
    for k in (-1, 1):
        P = np.stack([c + o * q + m[:, 1] * k * large / 2 for q in (r - epais, r)], 1)
        surface(b, mat, P, np.stack([np.broadcast_to((a * r)[:, None], P.shape[:2]), np.broadcast_to((0.0, epais), P.shape[:2])], -1) / 0.5, np.asarray(tint) * 1.08, m[:, 1] * k)
    if frise_:
        P = np.stack([c + o * (r + 0.003) + m[:, 1] * k * large * 0.36 for k in (1, -1)], 1)
        frise_sur(b, 2, frise_, P, OR)
    return b


def _dedans(b, mat, P, s, tint, c):
    """L'intérieur d'un anneau : la face qui regarde son centre."""
    N = unit(np.asarray(c, float) - P)
    return nappe(b, mat, P, np.stack([np.broadcast_to(np.asarray(s)[:, None], P.shape[:2]), np.broadcast_to((0.0, 0.1), P.shape[:2])], -1) / 0.5, np.broadcast_to(np.asarray(tint, float) * 0.80, P.shape), N)


def sphere_armillaire(rng, tint=BLANCHE, r=1.18, emblemes=('soleil', 'cles', 'tour', 'balance')):
    """Le second abri : un socle à huit pans, plein sur 2 m, et sur lui la sphère de bronze qui tourne autour d'un cristal."""
    o = Bag()
    c = np.asarray(tint)
    apo = 1.13
    for k in range(8):                                                                              # le socle : un pan sur deux porte un emblème, l'autre une niche
        t = math.radians(45 * k)
        n, d = np.array((math.sin(t), 0, math.cos(t))), np.array((math.cos(t), 0, -math.sin(t)))
        axes = np.stack([d, UP, n], 1)
        f = 2 * math.tan(math.pi / 8)
        for y, h, e, k_ in ((0.14, 0.28, 0.17, 0.96), (0.36, 0.16, 0.09, 1.0), (1.72, 0.12, 0.05, 1.02), (1.89, 0.22, 0.16, 1.06)):
            block(o, 'taille', n * (apo + e - 0.20) + UP * y, ((apo + e) * f - 0.004, h, 0.40), tints(rng, c * k_, 0.04, 0.008), axes, 0.026, 0.003, rng, 0.3)
        block(o, 'taille', n * (apo - 0.20) + UP * 1.05, (apo * f - 0.004, 1.24, 0.40), tints(rng, c * 0.97, 0.04, 0.008), axes, 0.014, 0.003, rng, 0.25)
        q = n * (apo + 0.003) + UP * 1.05
        if k % 2 == 0:
            tournage(o, 'laiton', [(0.40, 0.0), (0.40, 0.035), (0.345, 0.035), (0.33, 0.012)], q, n, 32, OR)
            tournage(o, 'taille', [(0.0, 0.010), (0.34, 0.010)], q, n, 32, (0.27, 0.42, 0.46))
            signe(o, 2, emblemes[k // 2], q + n * 0.012, n, 0.52, tint=(0.95, 0.90, 0.78))
        else:
            for sx in (-1, 1):
                block(o, 'taille', q + d * sx * 0.30 + n * 0.02, (0.09, 1.02, 0.06), tints(rng, c * 1.05, 0.03), axes, 0.014, 0.002, rng, 0.3)
            for j in range(3):
                soleil(o, q + UP * (0.33 - 0.33 * j) + n * 0.015, n, 0.13, 'laiton', OR, 8)
    P = np.array([(math.sin(math.radians(22.5 + 45 * k)) * 1.38, 2.0, math.cos(math.radians(22.5 + 45 * k)) * 1.38) for k in range(8)])
    o.add('taille', np.vstack([[(0, 2.0, 0)], P]), oriente(np.vstack([[(0, 2.0, 0)], P]), [(0, i + 1, (i + 1) % 8 + 1) for i in range(8)], UP), np.vstack([[(0, 0)], P[:, [0, 2]]]) / 1.5, c * 0.98, np.broadcast_to(UP, (9, 3)))
    tournage(o, 'laiton', [(0.80, 2.0), (0.80, 2.05), (0.62, 2.09), (0.34, 2.13), (0.20, 2.20), (0.16, 2.30), (0.26, 2.36), (0.14, 2.42), (0.0, 2.44)], (0, 0, 0), UP, 28, AIRAIN)
    h = 2.36 + r + 0.10
    m = np.array((0, h, 0))
    for k in range(4):                                                                              # quatre bras portent l'horizon
        t = math.radians(45 + 90 * k)
        u = np.array((math.sin(t), 0, math.cos(t)))
        p = Ch.spline(np.array([UP * 2.10 + u * 0.55, UP * 2.30 + u * 1.12, UP * (h - 0.55) + u * (r + 0.24), UP * (h - 0.02) + u * (r + 0.10)]), 15)
        tube(o, 'laiton', p, np.linspace(0.052, 0.036, 15), 8, tint=AIRAIN * 1.05)
        for q, rr in ((0, 0.085), (7, 0.066), (14, 0.075)):
            boule(o, 'laiton', p[q], rr, OR, 10, 6)
    cercle(o, m, UP, r + 0.10, 0.20, 0.035, AIRAIN * 1.10, plat=True, n=72)
    pole = unit((math.sin(math.radians(24)), math.cos(math.radians(24)), 0.0))
    cercle(o, m, Z, r, 0.10, 0.045, AIRAIN, n=72)                                                   # le méridien
    e1 = unit(np.cross(pole, Z))
    cercle(o, m, e1, r - 0.055, 0.055, 0.030, AIRAIN * 0.95, n=64)
    cercle(o, m, pole, r - 0.055, 0.085, 0.030, AIRAIN * 1.05, n=64, frise_='perles')               # l'équateur
    cercle(o, m, unit(pole + Z * 0.44), r - 0.10, 0.22, 0.026, OR, n=72, frise_='losanges')          # le zodiaque
    for sg in (-1, 1):
        t = sg * 0.62
        cercle(o, m + pole * (r - 0.06) * math.sin(t), pole, (r - 0.06) * math.cos(t), 0.045, 0.024, AIRAIN * 0.95, n=56)
    tube(o, 'laiton', [m - pole * (r + 0.20), m + pole * (r + 0.24)], 0.020, 8, tint=OR)
    for sg in (-1, 1):
        boule(o, 'laiton', m + pole * sg * (r + 0.16), 0.055, OR, 10, 6)
    for q, rr, t, ton in ((0.62, 0.050, 0.6, (0.62, 0.72, 0.76)), (0.76, 0.075, 2.7, (0.90, 0.62, 0.44)), (0.90, 0.060, 4.4, (0.95, 0.86, 0.60))):      # trois astres sur leur fil
        cercle(o, m, unit(pole + np.array((0.2 * math.sin(t), 0.1, 0.3 * math.cos(t)))), q, 0.014, 0.010, OR, n=48)
        x_ = basis_(unit(pole + np.array((0.2 * math.sin(t), 0.1, 0.3 * math.cos(t)))))
        boule(o, 'laiton', m + x_ @ np.array((math.sin(t), 0, math.cos(t))) * q, rr, ton, 12, 8)
    for k in range(7):                                                                              # le cristal
        t = k * 2.4
        d = unit(np.array((math.sin(t) * 0.75, 1.0 if k % 2 else -1.0, math.cos(t) * 0.75)))
        shard(o, 'cristal', m - d * 0.06, d * (0.46 if k > 1 else 0.60), 0.105 if k > 1 else 0.15, rng, VERTS[k % 3], 6, 0.45, 0.80, 1.0, 0.75)
    o.lights.append([*(m + UP * 0.05), VERT, 15.0, 4.6, 0.8])
    o.halos.append([*m, VERT, 1.5])
    return o


# --- La porte ronde ---------------------------------------------------------------------------------------------------------------------

def porte_ronde(rng, r=1.85, tint=BLANCHE):
    """Une porte de bronze ronde, fermée, dans son cadre de pierre ; son dos est en z = 0."""
    o = Bag()
    c = np.asarray(tint)
    for k in range(28):                                                                             # le cadre : des claveaux tout autour
        a = 2 * math.pi * (k + 0.5) / 28
        u, d = np.array((math.sin(a), math.cos(a), 0)), np.array((math.cos(a), -math.sin(a), 0))
        gros = k % 7 == 3
        e = 0.52 + 0.12 * gros
        block(o, 'taille', u * (r + 0.05 + e / 2) + Z * 0.16, (2 * math.pi * (r + 0.32) / 28 - 0.012, e, 0.42 + 0.10 * gros), tints(rng, c * (1.05 if gros else 0.96), 0.05, 0.01), np.stack([d, u, np.cross(d, u)], 1), 0.030, 0.006, rng, 0.3)
    tournage(o, 'laiton', [(r + 0.06, 0.0), (r + 0.06, 0.20), (r - 0.02, 0.22), (r - 0.04, 0.10), (r - 0.10, 0.10), (r - 0.12, 0.17), (1.38, 0.19), (1.36, 0.13), (0.86, 0.13), (0.84, 0.21), (0.62, 0.23), (0.60, 0.28), (0.40, 0.30), (0.0, 0.31)][::-1], (0, 0, 0), Z, 72, AIRAIN * 0.92)
    a = np.linspace(0, 2 * np.pi, 97)
    for nom, r0, r1, z in (('arcs', r - 0.13, 1.42, 0.186), ('perles', 0.80, 0.66, 0.226)):
        P = np.stack([np.stack([np.sin(a) * q, np.cos(a) * q, 0 * a + z], 1) for q in (r0, r1)], 1)
        frise_sur(o, 2, nom, P, OR, normale=Z)
    for k in range(8):                                                                              # quatre emblèmes et quatre soleils
        t = 2 * math.pi * (k + 0.5) / 8
        q = np.array((math.sin(t) * 1.11, math.cos(t) * 1.11, 0.13))
        tournage(o, 'laiton', [(0.225, 0.0), (0.225, 0.040), (0.190, 0.042), (0.180, 0.012), (0.0, 0.010)][::-1], q, Z, 24, OR if k % 2 else AIRAIN * 1.1)
        if k % 2:
            signe(o, 2, ('soleil', 'cles', 'tour', 'balance')[k // 2], q + Z * 0.014, Z, 0.30, tint=(0.98, 0.94, 0.84))
        else:
            soleil(o, q + Z * 0.014, Z, 0.16, 'laiton', OR, 10)
    for k in range(16):                                                                             # les verrous
        t = 2 * math.pi * k / 16
        u = np.array((math.sin(t), math.cos(t), 0))
        tournage(o, 'laiton', [(0.052, 0.0), (0.052, 0.060), (0.034, 0.085), (0.0, 0.088)], u * (r - 0.07) + Z * 0.10, Z, 10, OR)
    dents = 18                                                                                      # la roue du milieu, son moyeu et ses cinq poignées
    for k in range(dents):
        t = 2 * math.pi * k / dents
        u = np.array((math.sin(t), math.cos(t), 0))
        block(o, 'laiton', u * 0.47 + Z * 0.32, (0.075, 0.10, 0.06), AIRAIN * 1.1, np.stack([np.array((math.cos(t), -math.sin(t), 0)), u, -Z], 1), 0.010, 0.0, rng)
    tournage(o, 'laiton', [(0.43, 0.28), (0.43, 0.36), (0.36, 0.38), (0.34, 0.33), (0.16, 0.33), (0.15, 0.42), (0.09, 0.47), (0.0, 0.48)][::-1], (0, 0, 0), Z, 36, AIRAIN * 1.08)
    for k in range(5):
        t = 2 * math.pi * k / 5
        u = np.array((math.sin(t), math.cos(t), 0))
        tube(o, 'laiton', [u * 0.10 + Z * 0.43, u * 0.40 + Z * 0.46, u * 0.60 + Z * 0.50], (0.030, 0.024, 0.024), 8, tint=OR)
        boule(o, 'laiton', u * 0.63 + Z * 0.505, 0.050, OR, 10, 6)
    P = np.stack([np.stack([np.sin(a) * q, np.cos(a) * q, 0 * a + 0.105], 1) for q in (r - 0.02, r - 0.045)], 1)                                          # la lumière passe au bord
    surface(o, 'cristal', P, P[..., :2], (0.40, 1.0, 0.74), Z)
    return o


def brasero_de_bronze(rng, haut=1.15, feu_=None, tint=AIRAIN):
    """Une vasque de bronze sur trois pieds, pleine de braises ; feu_(sac, point, taille) y met la flamme."""
    o = Bag()
    prof = [(0.0, haut - 0.16), (0.18, haut - 0.155), (0.34, haut - 0.09), (0.43, haut + 0.02), (0.47, haut + 0.05), (0.455, haut + 0.075), (0.41, haut + 0.05), (0.34, haut - 0.02)]
    tournage(o, 'laiton', prof[:6], (0, 0, 0), UP, 28, tint)
    P = np.stack([np.stack([np.sin(a_ := np.linspace(0, 2 * np.pi, 29)) * q, 0 * a_ + y, np.cos(a_) * q], 1) for q, y in ((0.455, haut + 0.075), (0.36, haut - 0.03))], 1)
    _dedans(o, 'laiton', P, np.linspace(0, 2.7, 29), tint, (0, haut + 0.5, 0))
    for k in range(3):
        t = 2 * math.pi * k / 3 + 0.4
        u = np.array((math.sin(t), 0, math.cos(t)))
        p = Ch.spline(np.array([u * 0.36 + UP * (haut - 0.07), u * 0.44 + UP * haut * 0.72, u * 0.24 + UP * haut * 0.34, u * 0.42 + UP * 0.03]), 13)
        tube(o, 'laiton', p, np.linspace(0.038, 0.026, 13), 7, tint=np.asarray(tint) * 1.05)
        boule(o, 'laiton', u * 0.43 + UP * 0.045, 0.050, OR, 9, 5)
    cercle(o, (0, haut * 0.36, 0), UP, 0.27, 0.030, 0.018, OR, n=32)
    braises(o, (0, haut - 0.01, 0), 0.34, rng, 26, 0.05)
    (feu_ or (lambda b, at, k: feu(b, at, k, 11.0, 2.8)))(o, (0, haut + 0.05, 0), 0.62)
    return o


def urne(b, at, haut, rng, tint=(0.40, 0.55, 0.62), fam=2, nom='rosettes'):
    """Un vase de pierre peinte, sa frise dorée autour de la panse."""
    h = haut
    tournage(b, 'blanc', [(0.0, 0.0), (0.16 * h, 0.0), (0.17 * h, 0.03 * h), (0.11 * h, 0.08 * h), (0.20 * h, 0.24 * h), (0.29 * h, 0.46 * h), (0.29 * h, 0.60 * h), (0.20 * h, 0.77 * h), (0.12 * h, 0.85 * h), (0.12 * h, 0.94 * h), (0.17 * h, 1.0 * h), (0.13 * h, 0.99 * h), (0.0, 0.94 * h)], at, UP, 20, tints(rng, tint, 0.06))
    a = np.linspace(0, 2 * np.pi, 33)
    P = np.stack([np.asarray(at, float) + np.stack([np.sin(a) * q, 0 * a + y, np.cos(a) * q], 1) for q, y in ((0.296 * h, 0.58 * h), (0.296 * h, 0.47 * h))], 1)
    return frise_sur(b, fam, nom, P, OR)


# --- Ce qui pend et ce qui pousse ---------------------------------------------------------------------------------------------------------

def rideau_de_lierre(b, a, z, long, rng, n=9, tint=(0.82, 0.94, 0.74), ecart=0.10, dehors=Z):
    """Du lierre qui pend d'une arête, de a à z ; long : (le plus court, le plus long)."""
    a, z = np.asarray(a, float), np.asarray(z, float)
    for _ in range(n):
        p = a + (z - a) * rng.random() + np.asarray(dehors, float) * rng.uniform(0.02, ecart)
        l = rng.uniform(*long)
        k = max(2, int(l / 0.24))
        for i in range(k):                                                                          # des rameaux pendus l'un sous l'autre, de plus en plus petits
            q = p - UP * (i * 0.24) + rng.normal(0, 0.05, 3) * (1, 0.2, 0.6)
            rameaux(b, 'lierre', [q], [-UP + rng.normal(0, 0.16, 3)], [unit(dehors) + rng.normal(0, 0.25, 3)], [rng.uniform(0.34, 0.52) * (1 - 0.45 * i / k)], [int(rng.integers(2, 4))],
                    [tints(rng, tint, 0.12, 0.03)], [unit(dehors) + UP * 0.4], 2, 1.0, rng=rng)
    return b


# --- La façade --------------------------------------------------------------------------------------------------------------------------

def facade(b, rng, z=-1.6, demi=7.6, R=4.0, depart=1.2, tint=BLANCHE):
    """La façade taillée dans la falaise : quatre colonnes aux chapiteaux dorés, un grand arc, un entablement, un étage au soleil d'or entre deux gardes.
    Son coin droit est tombé."""
    c = np.asarray(tint)
    m = Mur((-demi, 0, z), (demi, 0, z), 9.5)
    k = 12
    for i in range(k):
        y0, y1 = 6.0 * i / k, 6.0 * (i + 1) / k
        if y0 < depart + R:
            w = math.sqrt(max(R * R - max(y0 - depart, 0) ** 2, 0.01)) + 0.10
            m.percer(demi - w, demi + w, y0, y1)
    appareiller(b, m, 0.0, 6.0, rng, 0.5, (0.8, 1.5), 'taille', c * 0.92, (0.010, 0.040), 0.030, 0.014, 0.08, fond=(0.40, 0.40, 0.40), inegal=0.0)
    voussoirs(b, m, demi, 0.0, 2 * R, depart + R, R, 0.66, 0.16, rng, 'taille', c * 1.03, 23, 0.040, 0.06, nu=0.03, cle=c * 1.10)
    soleil(b, m.at(demi, depart + R + 0.42, 0.36), Z, 0.44, 'laiton', OR, 16)
    # les colonnes, et celle qui est tombée
    zc = z + 0.64
    for x in (-6.78, -5.16, 5.16):
        colonne(b, (x, 0, zc), 6.0, 0.36, rng, 'taille', c * 1.02, 20, 0.40, 'feuilles', bague=(0.02, 0.985))
    block(b, 'taille', (6.78, 0.20, zc), (1.05, 0.40, 1.05), tints(rng, c, 0.04), None, 0.03, 0.006, rng, 0.3)
    tournage(b, 'taille', [(0.47, 0.40), (0.50, 0.50), (0.46, 0.60), (0.38, 0.70)], (6.78, 0, zc), UP, 24, tints(rng, c, 0.03))
    fut_brise(b, (6.78, 0.68, zc), 0.36, 1.5, rng, tint=c, casse=0.5, cannelures=16)
    for at, axe, h in (((8.30, 0.36, 1.10), (0.85, 0.03, 0.52), 1.5), ((7.10, 0.34, 2.30), (0.55, -0.02, -0.84), 1.1), ((9.55, 0.36, 2.60), (0.2, 0.04, 0.98), 0.9)):
        fut_brise(b, at, 0.35, h, rng, tint=c, casse=0.25, axe=axe, bas=0.25, cannelures=16)
    # l'entablement
    bout = 5.92
    x = -7.40
    while x < bout - 0.3:
        l = min(rng.uniform(1.15, 1.55), bout - x)
        q = x + l / 2
        for y, h, d, k_ in ((6.19, 0.38, 1.02, 1.0), (6.60, 0.44, 0.92, 0.94), (7.19, 0.18, 1.42, 1.06)):
            block(b, 'taille', (q, y, z + d / 2), (l - 0.010, h, d), tints(rng, c * k_, 0.05, 0.01), None, 0.024, 0.005, rng, 0.3)
        x += l
    m2 = Mur((-7.40, 0, z + 0.92), (bout, 0, z + 0.92), 9.0)
    frise(b, 2, 'losanges', m2.at(0.04, 6.60), m2.at(m2.long - 0.04, 6.60), Z, 0.36, OR, retrait=0.012)
    modillons(b, m2, 6.82, 0.20, 0.34, rng, 0.44, 0.17, 'taille', c)
    moulure(b, m2, 7.02, 0.26, 0.52, rng, 'corniche', 'taille', c * 1.05)
    with sur(b, (6.55, 6.12, z + 0.55), turn(6, 0, -9)) as o:                                       # la dernière pierre, qui penche
        block(o, 'taille', (0, 0, 0), (1.10, 0.42, 0.92), tints(rng, c * 0.96, 0.04), None, 0.05, 0.03, rng, 0.35)
    # l'étage
    haut_ = Mur((-demi, 7.28, z), (demi, 7.28, z), 2.0)
    appareiller(b, haut_, 0.0, 1.95, rng, 0.48, (0.8, 1.5), 'taille', c * 0.95, (0.010, 0.040), 0.030, 0.014, 0.08, fond=(0.40, 0.40, 0.40), inegal=0.0)
    moulure(b, haut_, 1.95, 0.32, 0.42, rng, 'corniche', 'taille', c * 1.05)
    q = np.array((0, 8.24, z + 0.03))
    for r0, r1, n, k_ in ((0.98, 1.26, 24, 1.04),):
        for i in range(n):
            a = 2 * math.pi * (i + 0.5) / n
            u, d = np.array((math.sin(a), math.cos(a), 0)), np.array((math.cos(a), -math.sin(a), 0))
            block(b, 'taille', q + u * (r0 + r1) / 2 + Z * 0.08, (2 * math.pi * (r0 + r1) / 2 / n - 0.010, r1 - r0, 0.28), tints(rng, c * k_, 0.04), np.stack([d, u, np.cross(d, u)], 1), 0.022, 0.004, rng, 0.3)
    tournage(b, 'taille', [(0.0, 0.03), (0.99, 0.03)], q, Z, 40, (0.24, 0.40, 0.45))
    soleil(b, q + Z * 0.09, Z, 0.90, 'laiton', OR, 20)
    for sx in (-1, 1):
        for x in (2.25, 3.55):                                                                      # deux arcs aveugles de chaque côté
            s = demi + sx * x
            voussoirs(b, haut_, s, 0.16, 0.78, 1.52, 0.39, 0.16, 0.07, rng, 'taille', c * 1.03, 9, 0.016, 0.05)
            P = np.array([haut_.at(s + i * 0.39, y, 0.045) for i, y in ((-1, 0.16), (1, 0.16), (1, 1.68), (-1, 1.68))])
            quad(b, 'taille', *P, (0.30, 0.44, 0.48))
            for y in (0.42, 0.80, 1.18):
                soleil(b, haut_.at(s, y, 0.075), Z, 0.15, 'laiton', OR, 8)
    block(b, 'taille', (-5.95, 7.38, zc), (1.10, 0.24, 1.10), tints(rng, c, 0.04), None, 0.03, 0.006, rng, 0.3)
    sculpture(b, 'garde', 'taille', (-5.95, 7.49, zc), Z, UP, tint=c * 1.02, triangles=7000, taille=16.5, creux=0.62)
    with sur(b, (9.0, 0.30, 0.35), turn(140, 0, 84)) as o:                                          # l'autre garde est tombé avec le coin
        sculpture(o, 'garde', 'taille', (0, 0, 0), Z, UP, tint=c * 0.96, triangles=6000, taille=15.5, creux=0.62)
    return m


def rosace_au_sol(b, centre, R, rng, y=0.045, tint=BLANCHE):
    """Un soleil de pierres de couleur au milieu du dallage, serti de bronze."""
    cx, cz = centre
    at = lambda s, q, k: np.stack([cx + np.asarray(s, float), np.broadcast_to(np.asarray(k, float), np.shape(s)), cz - np.asarray(q, float)], -1)
    pt = lambda r, a: np.stack([np.sin(a) * r, np.cos(a) * r], -1)
    bleu, clair, rouge = np.array((0.25, 0.40, 0.46)), np.asarray(tint) * 1.05, np.array((0.60, 0.30, 0.24))

    def pierre_(poly, c):
        pave(b, at, poly[::-1] if np.sum(poly[:, 0] * np.roll(poly[:, 1], -1) - poly[:, 1] * np.roll(poly[:, 0], -1)) < 0 else poly, y + rng.uniform(-0.006, 0.006), 0.014, 'taille', tints(rng, c, 0.07, 0.01), rng, 0.012, 0.0)
    n = 16
    for i in range(n):
        a0, a1, am = 2 * np.pi * i / n, 2 * np.pi * (i + 1) / n, 2 * np.pi * (i + 0.5) / n
        arc = lambda r, u, v, k=4: pt(r, np.linspace(u, v, k))
        pierre_(np.vstack([pt(0.22 * R, a0), pt(0.72 * R, am), pt(0.22 * R, a1)]), clair if i % 2 else np.array((0.86, 0.66, 0.36)))                  # un rayon
        pierre_(np.vstack([pt(0.22 * R, a1), pt(0.72 * R, am), arc(0.72 * R, am, am + 2 * np.pi / n), ]), bleu)
        pierre_(np.vstack([arc(0.78 * R, a0, a1), arc(1.0 * R, a1, a0)]), rouge if i % 2 else clair * 0.92)
    a = np.linspace(0, 2 * np.pi, 65)
    for r0, r1 in ((0.72, 0.78), (1.0, 1.04), (0.16, 0.22)):
        P = np.stack([np.stack([cx + np.sin(a) * r * R, 0 * a + y + 0.012, cz + np.cos(a) * r * R], 1) for r in (r0, r1)], 1)
        surface(b, 'laiton', P, P[..., [0, 2]] / 0.6, OR, UP)
    tournage(b, 'laiton', [(0.0, y + 0.03), (0.16 * R, y + 0.01)][::-1], (cx, 0, cz), UP, 32, AIRAIN)
    return b


def pieces_d_or(b, at, r, n, rng, tas=0.0):
    """Des pièces d'or répandues ; tas : la hauteur du monticule du milieu."""
    at = np.asarray(at, float)
    for _ in range(n):
        a, q = rng.uniform(0, 6.28), math.sqrt(rng.random())
        k = rng.uniform(0.028, 0.040)
        axe = unit(UP + rng.normal(0, 0.28 + 0.35 * (tas > 0), 3))
        tournage(b, 'dorure', [(k, 0.0), (k, 0.007), (0.0, 0.0075)], at + (math.sin(a) * q * r, 0.012 + tas * max(0.0, 1 - 1.5 * q), math.cos(a) * q * r), axe, 9, (0.93, 0.87, 0.74), facettes=True)
    if tas:
        t, a = np.linspace(0, 1, 6), np.linspace(0, 2 * np.pi, 25)
        P = at + np.stack([np.outer(t, np.sin(a)) * r * 0.68, np.outer(1 - t ** 1.4, 0 * a + 1) * tas * 0.96, np.outer(t, np.cos(a)) * r * 0.68], -1)
        surface(b, 'dorure', P, P[..., [0, 2]] / 0.3, (0.74, 0.66, 0.50), UP)
    return b
