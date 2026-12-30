"""La caverne aux cristaux (131.3) : gerbes de cristal, eau qui luit, squelette de la bête de mer, ammonites prises dans la roche, vers luisants.
Chaque pièce se bâtit autour de l'origine, son devant vers +z, posée sur y = 0."""
from temple import *  # noqa: F401,F403
from temple import basis_
from abandon import vertebre
from e104_taverne import os_courbe
from ponts import flotteur, grappe_de_moules  # noqa: F401

CYAN = ((0.42, 0.86, 1.0), (0.28, 0.70, 0.95), (0.62, 0.95, 1.0))
VIOLET = ((0.72, 0.52, 1.0), (0.56, 0.38, 0.92), (0.88, 0.70, 1.0))
OS_ = np.array((0.80, 0.77, 0.70))                                                           # l'os au grand jour ; dedans, ×1.15


def aiguilles(b, at, haut, rng, n=11, tons=CYAN, r=0.42, pied=0.55, ouvre=0.75, normale=UP):
    """Une grande gerbe de cristaux : un maître et les siens, qui s'ouvrent."""
    m, at = basis_(normale), np.asarray(at, float)
    for k in range(n):
        t = k / max(1, n - 1)
        a, penche = k * 2.4 + rng.uniform(-0.3, 0.3), 0.10 + ouvre * t * rng.uniform(0.8, 1.1)
        d = m @ np.array((math.sin(a) * math.sin(penche), math.cos(penche), math.cos(a) * math.sin(penche)))
        shard(b, 'cristal', at + m @ np.array((math.sin(a) * pied * t, -0.15, math.cos(a) * pied * t)), d * haut * (1 - 0.55 * t) * rng.uniform(0.88, 1.08), r * (1 - 0.45 * t), rng, tons[k % 3], 6, 0.30, 0.80, 1.0, 0.55)
    return b


def ammonite(b, at, normale, R, rng, tours=3.2, tint=(0.86, 0.80, 0.70), sens=1, cap=0.0):
    """Une grande ammonite fossile, à demi prise dans la roche."""
    m = face(normale, UP) if abs(unit(normale)[1]) < 0.95 else face(normale, Z)
    n = int(tours * 26)
    t = np.linspace(0, 1, n)
    a = cap + sens * t * tours * 2 * np.pi
    q = R * np.exp(-2.35 * t)
    P = np.stack([np.sin(a) * q, np.cos(a) * q, 0.10 * R * (1 - t)], 1) @ m.T + np.asarray(at, float)
    r = 0.285 * q * (1 + 0.13 * np.cos(np.arange(n) * np.pi))                                       # ses côtes, une section sur deux
    tube(b, 'fossile', P, np.maximum(r, 0.012), 9, 0, 0.80, unit(normale), tints(rng, tint, 0.05), rng, bump=0.02)
    return b


def bassin(g, b, rng, centre, rx, rz, tint=(0.10, 0.52, 0.56), graine=5):
    """Une eau qui luit, à fleur de sol, son bord de galets ; rend dedans(x, z) : la part du rayon où tombe un point."""
    cx, cz = centre
    a = np.linspace(0, 2 * np.pi, 73)
    bord = 1 + np.array([0.13 * bruit(math.sin(t) * 1.6, math.cos(t) * 1.6, 0.5, graine) + 0.06 * bruit(math.sin(t) * 4.2, math.cos(t) * 4.2, 0.5, graine + 1) for t in a])
    bord[-1] = bord[0]
    q = np.linspace(0, 1, 12)
    P = np.stack([cx + np.outer(np.sin(a) * bord, q) * rx, 0.035 + 0 * np.outer(a, q), cz + np.outer(np.cos(a) * bord, q) * rz], -1)
    c = np.asarray(tint) * (np.interp(q, (0, 0.55, 0.92, 1), (1.30, 1.0, 0.55, 0.30))[None, :, None]) * (1 + 0.16 * nuage(P.reshape(-1, 3), 0.8, 1, 0.5, graine + 3, 3).reshape(P.shape[:2])[..., None])
    surface(b, 'vitrail', P, P[..., [0, 2]] / 3.0, c, UP)
    for _ in range(int(26 * (rx + rz) / 2)):
        t = rng.uniform(0, 2 * np.pi)
        i = int(t / (2 * np.pi) * 72)
        s = bord[i] * rng.uniform(0.97, 1.10)
        k = rng.uniform(0.06, 0.17)
        boulder(b, (cx + math.sin(t) * s * rx, k * 0.30, cz + math.cos(t) * s * rz), (k * 1.6, k, k * 1.2), int(rng.integers(9999)), 1, 'roc', tints(rng, (0.52, 0.60, 0.68), 0.14), turn(rng.uniform(0, 360)), 7, 0.08, 0.4)
    return lambda x, z: np.hypot((np.asarray(x) - cx) / rx, (np.asarray(z) - cz) / rz)


def cascade(b, haut_, bas_, large, rng, brins=5, tint=(0.24, 0.52, 0.58)):
    """Une eau qui tombe en quelques filets inégaux, d'une fente de la roche au bassin ; elle s'effrange et s'éclaire en tombant."""
    h, p = np.asarray(haut_, float), np.asarray(bas_, float)
    d = unit((p - h) * (1, 0, 1))
    w = np.cross(UP, d)
    for k in range(brins):
        s = (k - (brins - 1) / 2) / brins * large + rng.normal(0, 0.05)
        t = np.linspace(0, rng.uniform(0.90, 1.0) if k % 2 else 1.0, 21)
        f0, f1 = rng.uniform(0, 6.28, 2)
        l = large / brins * rng.uniform(0.40, 1.0) * (0.45 + 0.75 * t) * (1 + 0.30 * np.sin(t * 9 + f0) + 0.18 * np.sin(t * 23 + f1))
        c_ = h + (p - h) * np.stack([t ** 0.55, t, t ** 0.55], 1) + w * (s * (1 + 0.45 * t) + 0.05 * np.sin(t * 6 + f1))[:, None] + d * (rng.uniform(-0.06, 0.06) + 0.04 * np.sin(t * 11 + f0))[:, None]
        P = np.stack([c_ + w * (e * l)[:, None] + d * (0.10 * l * (1 - e * e))[:, None] for e in (-1.0, -0.4, 0.4, 1.0)], 1)
        c = np.asarray(tint) * rng.uniform(0.75, 1.10) * (0.55 + 0.60 * t)[:, None, None] * np.array((0.45, 1.0, 0.85, 0.40))[None, :, None] * np.ones(P.shape)
        for sg in (1, -1):
            surface(b, 'vitrail', P + d * 0.004 * sg, np.stack([np.broadcast_to(np.array((0.0, 0.07, 0.16, 0.22)) + rng.random(), P.shape[:2]), np.broadcast_to((t * 1.6)[:, None], P.shape[:2])], -1), c, d * sg)
    for k in range(3):                                                                              # les ronds sur l'eau, au pied
        a = np.linspace(0, 2 * np.pi, 41)
        q = large * (0.55 + 0.42 * k)
        P = np.stack([np.stack([p[0] + np.sin(a) * r_, 0 * a + 0.045, p[2] + 0.25 + np.cos(a) * r_ * 0.6], 1) for r_ in (q, q + 0.07)], 1)
        surface(b, 'vitrail', P, P[..., [0, 2]] / 3, np.asarray(tint) * (1.5 - 0.35 * k), UP)
    for _ in range(34):                                                                             # l'écume
        a, q = rng.uniform(0, 6.28), rng.uniform(0.05, 0.50) * large
        boule(b, 'neige', p * (1, 0, 1) + (math.sin(a) * q, 0.05, math.cos(a) * q * 0.6), rng.uniform(0.04, 0.10), (0.70, 0.90, 0.94), 7, 4, 0.55)
    return b


def vers_luisants(g, b, rng, n=190, bas=4.6, tons=((0.50, 1.0, 0.92), (0.42, 0.90, 1.0), (0.80, 1.0, 0.95))):
    """Des vers luisants sous la voûte, comme un ciel d'étoiles."""
    amas = [(rng.uniform(-9.5, 9.5), rng.uniform(-29, -16)) for _ in range(14)]
    for _ in range(n):
        x, z = amas[int(rng.integers(14))] + rng.normal(0, 1.1, 2)
        y = float(g.plafond(x, z))
        if y > bas and y < 9.5:
            boule(b, 'cristal', (x, y - 0.015, z), rng.uniform(0.014, 0.034), tons[int(rng.integers(3))], 5, 3)
    return b


def cage_de_la_bete(b, rng, z0, z1, tint=OS_, demi=DEMI, haut=HAUT, pas=1.55, manque=()):
    """La galerie passe dans la bête : son échine sous la voûte, ses côtes le long des parois. manque : [(rang, côté)] des côtes brisées à mi-hauteur."""
    n = int((z0 - z1) / 0.78)
    for i in range(n):
        z = z0 - (i + 0.5) * (z0 - z1) / n
        sculpture(b, 'vertebre', 'os', (0.06 * math.sin(z), haut + 0.14, z), -Z, -UP, tint=tints(rng, tint, 0.05), triangles=620, taille=17.0, creux=0.55, grain=1.6)
    q, m = section(demi, haut, k=40)
    for k, z in enumerate(np.arange(z0 - 0.7, z1, -pas)):
        for cote in (1, -1):
            fin = 41 if (k, cote) not in manque else 26
            pt, nn = (a[20:fin] if cote < 0 else a[:21][::-1][:fin - 20] for a in (q, m))            # du sommet vers le pied
            t = np.linspace(0, 1, len(pt))
            P = np.stack([pt[:, 0] + nn[:, 0] * 0.06, pt[:, 1] + nn[:, 1] * 0.06 - 0.10 * (1 - t), z + 0.30 * np.sin(t * 2.6) - 0.15 + rng.normal(0, 0.01, len(pt))], 1)
            os_courbe(b, P, np.interp(t, (0, 0.10, 0.55, 1), (0.17, 0.145, 0.120, 0.070)), rng, 0.70, 8, 0, Z, tint)
    return b


def gueule(b, rng, z=-0.5, y=8.75, long=11.6, tint=OS_):
    """L'entrée : le crâne de la bête penché au-dessus du passage, sa mâchoire ouverte de chaque côté, au sol."""
    sculpture(b, 'leviathan', 'os', (0, y, z), unit((0, -0.40, 1.0)), unit((0, 1.0, 0.40)), long, tint, 17000, creux=0.72, grain=2.0)
    for cote in (-1, 1):
        P = Ch.spline(np.array([(cote * 4.55, 3.55, -1.6), (cote * 4.95, 2.30, -0.2), (cote * 5.05, 1.05, 1.7), (cote * 4.70, 0.42, 3.7), (cote * 4.05, 0.30, 5.3)]), 34)
        t = np.linspace(0, 1, 34)
        r = np.interp(t, (0, 0.12, 0.5, 0.9, 1), (0.30, 0.42, 0.40, 0.30, 0.17))
        os_courbe(b, P, r, rng, 0.62, 12, 0, X * cote, tint)
        d = unit(np.gradient(P, axis=0))
        for k in range(9):                                                                          # ses dents
            i = int(6 + k * 3.1)
            u = unit(UP - d[i] * d[i, 1] + Z * -0.10 - X * cote * 0.10)
            l = (0.62, 0.95, 0.60, 0.52, 0.98, 0.56, 0.50, 0.66, 1.10)[k]
            q = P[i] + u * r[i] * 0.55
            pts = np.stack([q + u * l * w + d[i] * -0.22 * l * w ** 2 for w in np.linspace(0, 1, 7)])
            tube(b, 'os', pts, np.interp(np.linspace(0, 1, 7), (0, 0.3, 1), (0.125, 0.115, 0.012)) * (0.7 + 0.5 * l), 8, tint=np.asarray(tint) * (1.06, 1.05, 1.02))
    return b
