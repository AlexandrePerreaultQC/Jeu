"""Les ponts (119). Repère : x le long du pont, z en travers, y = 0 au tablier, à ses deux bouts (x = -demi et demi).
Dans le jeu (island_data.gd, « bridges » ; island_view.gd, _build_bridges), un pont fait 13, 18 ou 24 m de long et 6 m de large ; l'eau passe 0,90 m plus bas,
contre deux piles, à 55 centièmes de chaque moitié ; les garde-corps, hauts de 1,15 m, sont à 2,88 m du milieu ; au bout, une rampe de 3 m descend jusqu'au sol.
Tout ici prend « demi », la moitié de la longueur : le même dessin sert aux trois."""
from chasse import *  # noqa: F401,F403
from chasse import Ch  # noqa: F401
from batir import pave, paves  # noqa: F401
from arbres import poser_rocher, rocher, tapisser
from chasse import nappe  # noqa: F401  (celle d'epave.py)

LARGE, GARDE, HAUT, EAU, PILE = 3.0, 2.88, 1.15, -0.90, 0.55       # demi-largeur, axe et hauteur du garde-corps, niveau de l'eau, place des piles
LIT = ((0.0, -1.90), (1.8, -1.85), (3.2, -1.70), (4.4, -1.49), (5.4, -1.25), (6.4, -0.93), (7.4, -0.59), (8.3, -0.31), (9.1, -0.17), (9.8, -0.15))


def sol(x, demi):
    """La hauteur du sol à x du milieu : le lit de la rivière, puis la berge."""
    return np.interp(np.abs(np.asarray(x, float)) - (demi - 9.0), *zip(*LIT))


def le_long(demi, pas, bords=0.0):
    """Des places régulières d'un bout à l'autre, espacées d'environ « pas »."""
    n = max(2, int(round(2 * (demi - bords) / pas)))
    return np.linspace(-demi + bords, demi - bords, n + 1)


# --- Les berges ------------------------------------------------------------------------------------------------------------------------

def pierre(b, rng, at, taille, mat, tint, plans=13, fin=2, mousse=None, **k):
    """Un rocher posé où l'on veut, même sous le niveau du pré ; mousse : la teinte du tapis qui le couvre."""
    o = Bag()
    m = poser_rocher(o, rng, *rocher(rng, np.asarray(taille, float), plans, fin, 0.05, None, ((0.8, 0.05),), 0.8, 0.34), (0, 0, 0), mat, tint, 0.5, rng.uniform(0, 360), 0.08)
    if mousse is not None:
        tapisser(o, m, rng, tint=mousse, **{'seuil': 0.45, 'epais': 0.020, 'tache': 0.6, 'force': 0.45, 'uv': 0.7, **k})
    return b.merge(o, at)


def berges(b, rng, demi, tint, mat='roc', gros=((8.3, 3.75, 1.05), (8.9, -3.85, 1.15), (7.7, -4.75, 0.70), (7.35, 4.55, 0.62)), mousse=0.55, tapis_=(0.62, 0.70, 0.50), galets=26):
    """Des rochers au pied des culées, des galets jusque dans l'eau. gros : (écart au milieu pour un pont de 18 m, z, taille)."""
    for sx in (-1, 1):
        for x, z, t in gros:
            x, z = x + demi - 9.0 + rng.normal(0, 0.12), (z + rng.normal(0, 0.12)) * sx
            pierre(b, rng, (sx * x, float(sol(x, demi)) - 0.06, z), (t * rng.uniform(1.15, 1.5), t * rng.uniform(0.72, 0.95), t * rng.uniform(0.9, 1.2)), mat, tints(rng, tint, 0.07), 13, 3 if t > 0.9 else 2, tapis_ if rng.random() < mousse else None)
        for x, z in zip(demi - 9.0 + rng.uniform(6.1, 8.9, galets), rng.uniform(-6.2, 6.2, galets)):
            t = rng.uniform(0.07, 0.19)
            pierre(b, rng, (sx * x, float(sol(x, demi)) + 0.01, z), (t * 2, t * 1.25, t * 1.7), mat, tints(rng, tint, 0.10), 8, 1)


def roseliere(b, rng, lieux, demi, haut=(0.50, 0.95), herbe=(0.94, 1.0, 0.80), jonc=(1.0, 1.0, 0.86)):
    """Des laîches et quelques roseaux, les pieds dans l'eau. lieux : (côté, écart au milieu pour un pont de 18 m, z, combien, étalement)."""
    for sx, x, z, n, large in lieux:
        for k, cases, plus, ton in ((n, (4, 4, 5), 0.0, herbe), (max(1, n // 3), (1, 2), 0.42, jonc)):
            a = np.stack([sx * (x + demi - 9.0 + rng.normal(0, large * 0.42, k)), np.zeros(k), z + rng.normal(0, large, k)], 1)
            a[:, 1] = sol(a[:, 0], demi) - 0.05
            plumets(b, a, UP + rng.normal(0, 0.08, a.shape), rng.normal(size=a.shape) * (1, 0.05, 1), np.maximum(EAU - a[:, 1], 0) + plus + rng.uniform(*haut, k), rng, ton, cases, 0.62 if plus == 0 else 0.46, (1.0, 1.0))


def rampe(b, rng, demi, cote, mat='terre', tint=(0.80, 0.83, 0.84), long=4.4, demi_large=2.72, bas=-0.15):
    """Le chemin foulé qui monte au pont ; il se perd dans l'herbe."""
    t, w = np.meshgrid(np.linspace(0, 1, 13), np.linspace(-1, 1, 15), indexing='ij')
    f = rng.uniform(0, 6.28, 4)
    bord = demi_large * (1 - 0.20 * t ** 2) + 0.16 * np.sin(6 * t + f[0] + (w > 0)) * t + 0.10 * np.sin(15 * t + f[1])
    fin = np.clip((t - 0.80) / 0.20, 0, 1) * (1 - 0.35 * np.abs(np.sin(3 * w + f[2])))
    y = np.interp(t * long, (0, 3.0, long), (0.0, bas, bas)) + 0.028 + 0.012 * np.sin(9 * w + 5 * t) - 0.10 * np.clip(np.abs(w) - 0.84, 0, 1) / 0.16 - 0.09 * fin
    y = y - 0.014 * np.exp(-((np.abs(w * bord) - 0.85) / 0.17) ** 2)                         # deux ornières
    P = np.stack([cote * (demi - 0.06 + t * long), y, w * bord], -1)
    c = np.asarray(tint, float) * (1 - 0.10 * np.exp(-((np.abs(w * bord) - 0.85) / 0.22) ** 2) + 0.05 * np.sin(7 * t + 4 * w))[..., None]
    nappe(b, mat, P, P[..., (0, 2)] / np.asarray(TILE[mat]), c, np.broadcast_to(UP, P.shape))


def tablier(b, rng, demi, y, pas, epais, choix, deborde=(3.02, 3.14), jeu=(0.012, 0.026), biais=0.008, n=3, coupe=0.0):
    """Des planches en travers. y(x) : la hauteur du tablier ; pas : largeurs (mini, maxi) ; choix(rng) : (matière, teinte) ; coupe : la part des rangs faits de deux bouts."""
    x = -demi
    k = 0
    while x < demi - 0.05:
        l = min(rng.uniform(*pas), demi - x)
        if demi - x - l < pas[0] * 0.6:
            l = demi - x
        m = x + l / 2
        d = rng.uniform(*jeu)
        h, dx = rng.normal(0, 0.004), rng.normal(0, biais) * 3
        g, r = rng.uniform(*deborde), rng.uniform(*deborde)
        pente = float(y(m + 0.05) - y(m - 0.05)) / 0.10
        q = [-g] + ([rng.uniform(-1.5, 1.5)] if rng.random() < coupe else []) + [r]
        for a, z in zip(q[:-1], q[1:]):
            mat, tint = choix(rng)
            planche(b, mat, (m + dx, float(y(m)) + h, a), (m - dx, float(y(m)) - h, z - 0.012), l - d, epais, (-pente, 1, 0), tint, min(0.012, epais * 0.2), rng, n=n, use=0.7)
        x += l
        k += 1
    return k


# --- Pierre de taille ----------------------------------------------------------------------------------------------------------------

def _aire(p):
    q = np.roll(p, -1, 0)
    return abs(float(np.sum(p[:, 0] * q[:, 1] - p[:, 1] * q[:, 0]))) / 2


def _couper(p, contour):
    """Ce qui reste d'un polygone dans un contour convexe (tous deux dans le sens inverse des aiguilles)."""
    for a, z in zip(contour, np.roll(contour, -1, 0)):
        e = z - a
        p = Ch._clip(p, e[1], -e[0], e[1] * a[0] - e[0] * a[1])
        if p is None:
            return None
    return p


def assises(b, at, contour, rng, ton, rang=0.30, long=(0.42, 0.80), mat='taille', sors=(0.004, 0.018), chanfrein=0.014, joint=0.010, percer=None):
    """Des pierres par rangs, dans un contour convexe (s, y). at(s, y, n) : la surface ; ton((s, y), rng) : la teinte de chaque pierre ;
    percer(pierre) : ce qu'une arche en laisse, ou None."""
    c = np.asarray(contour, float)
    (x0, y0), (x1, y1) = c.min(0), c.max(0)
    k = max(1, int(round((y1 - y0) / rang)))
    h = (y1 - y0) / k
    R, C, D = [], [], []
    for i in range(k):
        x, lo = x0 - rng.uniform(0, long[0]), y0 + i * h
        while x < x1 - 0.02:
            l = rng.uniform(*long)
            p = _couper(np.array(((x, lo), (x + l, lo), (x + l, lo + h), (x, lo + h))), c)
            x += l
            if p is not None and percer:
                p = percer(p)
            if p is None or _aire(p) < 0.010:
                continue
            t, d = ton(p.mean(0), rng), rng.uniform(*sors)
            if len(p) == 4 and abs(_aire(p) - np.ptp(p[:, 0]) * np.ptp(p[:, 1])) < 1e-6:
                R.append((p[:, 0].min(), p[:, 0].max(), p[:, 1].min(), p[:, 1].max()))
                C.append(t)
                D.append(d)
            else:
                pave(b, at, p, d, chanfrein, mat, t, rng, joint)
    return paves(b, at, R, np.array(D), chanfrein, mat, np.array(C).reshape(-1, 3), rng, joint)


def parement(b, coins, rng, ton, fond=(0.48, 0.47, 0.45), **k):
    """Une face plane et convexe, bâtie d'assises. coins : en 3D, dans le sens inverse des aiguilles vus de dehors, le bas d'abord ; ton(point, rng)."""
    P = np.asarray(coins, float)
    o, u = P[0], unit(P[1] - P[0])
    n = unit(np.cross(P[1] - P[0], P[-1] - P[0]))
    v = np.cross(n, u)
    q = np.stack([(P - o) @ u, (P - o) @ v], 1)

    def at(s, y, e=0.0):
        s = np.asarray(s, float)
        return o + s[..., None] * u + np.broadcast_to(y, s.shape)[..., None] * v + np.broadcast_to(e, s.shape)[..., None] * n
    b.add('crepi', P - n * 0.020, [(0, i, i + 1) for i in range(1, len(P) - 1)], q / np.asarray(TILE['crepi']), fond, np.broadcast_to(n, P.shape))
    return assises(b, at, q, rng, lambda p, r: ton(o + p[0] * u + p[1] * v, r), **k)


class Arche:
    """Une arche en arc de cercle, dans le plan (x, y). x : son milieu ; large : son ouverture aux naissances ; cle : le dessous de la clé ; monte : sa flèche ;
    anneau : l'épaisseur de ses voussoirs."""

    def __init__(self, x, large, cle, monte, anneau):
        self.x, self.demi, self.cle, self.monte, self.anneau = x, large / 2, cle, monte, anneau
        self.r = (self.demi ** 2 + monte ** 2) / (2 * monte)
        self.c = np.array((x, cle - self.r))
        self.lim = math.asin(min(1.0, self.demi / self.r))

    def point(self, a, d=0.0):
        a = np.asarray(a, float)
        return self.c + np.stack([np.sin(a), np.cos(a)], -1) * (self.r + np.asarray(d, float))[..., None]

    def dessous(self, x):
        """La hauteur de l'arche à x ; rien hors de son ouverture."""
        x = np.asarray(x, float) - self.x
        return np.where(np.abs(x) < self.demi, self.c[1] + np.sqrt(np.maximum(self.r ** 2 - x ** 2, 0)), np.nan)

    def percer(self, p):
        m = p.mean(0)
        if abs(m[0] - self.x) < self.demi and m[1] < self.cle - self.monte:
            return None
        o = m - self.c
        loin = np.linalg.norm(p - self.c, axis=1)
        if abs(math.atan2(o[0], o[1])) > self.lim + 0.04 or loin.min() > self.r + self.anneau:
            return p
        if loin.max() < self.r + self.anneau:
            return None
        d = o / np.linalg.norm(o)
        return Ch._clip(p, -d[0], -d[1], -(float(d @ self.c) + self.r + self.anneau))

    def voussoirs(self, b, at, n, rng, tons, sors=0.035, chanfrein=0.016, cle=None, mat='taille'):
        a = np.linspace(-self.lim, self.lim, n + 1)
        for i in range(n):
            t = np.linspace(a[i], a[i + 1], 3)
            clef = cle is not None and i == n // 2
            haut = self.anneau * (1.20 if clef else rng.uniform(0.97, 1.05))
            p = np.vstack([self.point(t), self.point(t[::-1], np.full(3, haut))])
            pave(b, at, p, sors * (1.7 if clef else rng.uniform(0.85, 1.15)), chanfrein, mat, tints(rng, cle if clef else tons[i % len(tons)], 0.05, 0.01), rng, 0.009, -0.03)

    def voute(self, b, rng, ton, demi_large, rang, mat='taille', long=(0.55, 1.0)):
        """Le dessous de l'arche, d'une tête à l'autre."""
        def at(s, y, e=0.0):
            a = -self.lim + np.asarray(y, float) / self.r
            q = self.r - np.asarray(e, float)
            return np.stack([self.c[0] + np.sin(a) * q, self.c[1] + np.cos(a) * q, demi_large - np.asarray(s, float)], -1)
        L_ = 2 * self.lim * self.r
        a, s = np.meshgrid(np.linspace(0, L_, 13), np.array((0, 2 * demi_large)), indexing='ij')
        P = at(s, a, -0.02)
        nappe(b, 'crepi', P, np.stack([a, s], -1), (0.40, 0.39, 0.37), P * 0 + unit(np.array((self.c[0], self.c[1], 0)) - np.array((self.x, self.cle, 0))))
        return assises(b, at, [(0, 0), (2 * demi_large, 0), (2 * demi_large, L_), (0, L_)], rng, lambda p, r: ton(float(at(np.array(p[0]), np.array(p[1]))[1]), r), rang, long, mat, (0.0, 0.014), 0.014)


def courbe_de_pierre(b, x0, x1, y, z, sect, rng, tint, cote=1, pas=0.95, mat='taille', joint=0.010, spread=0.06, manque=()):
    """Une moulure (corniche, couronnement) qui suit la courbe y(x), en pierres d'environ « pas ». sect : (dehors, haut), dans le sens des aiguilles ; cote : dehors vers +z ou -z."""
    n = max(1, int(round((x1 - x0) / pas)))
    q = np.linspace(x0, x1, n + 1)
    for i in range(n):
        if i in manque:
            continue
        t = np.linspace(q[i] + joint / 2, q[i + 1] - joint / 2, 4)[::cote]
        prisme(b, mat, np.stack([t, y(t), np.full(4, z)], 1), np.asarray(sect, float), UP, tints(rng, tint, spread, 0.01), None, rng, np.full((4, 2), 1 + rng.uniform(-0.015, 0.015)), None, True)


# --- Cordages -----------------------------------------------------------------------------------------------------------------------

def lacage(b, chemin, r, rng, tours, corde=0.011, tint=0.90, par_tour=8):
    """Une corde qui s'enroule tout le long d'une autre et de ce qu'elle porte. chemin : ses points ; r : (demi-largeur, demi-hauteur) de ce qu'elle serre."""
    p = Ch.spline(np.asarray(chemin, float), int(tours * par_tour) + 1)
    a = np.linspace(0, 2 * np.pi * tours, len(p)) + rng.uniform(0, 6)
    d = unit(np.gradient(p, axis=0))
    s = unit(np.cross(d, UP))
    return cord(b, p + s * (np.cos(a) * r[0])[:, None] + np.cross(s, d) * (np.sin(a) * r[1])[:, None], corde, 4, tint)


def flotteur(b, at, r, rng, tint=(0.52, 0.78, 0.74), filet=0.90):
    """Une boule de verre soufflé dans son filet de corde, comme en rejette la mer."""
    at = np.asarray(at, float)
    boule(b, 'verre', at, r, tint, 14, 9)
    t = np.linspace(0, 2 * np.pi, 15)
    for k in range(3):
        a = k * np.pi / 3 + rng.uniform(-0.1, 0.1)
        d = np.array((math.cos(a), 0, math.sin(a)))
        cord(b, at + (np.sin(t)[:, None] * d + np.cos(t)[:, None] * UP) * r * 1.04, r * 0.055, 4, filet)
    cord(b, at + np.stack([np.cos(t), 0 * t, np.sin(t)], 1) * r * 1.05, r * 0.055, 4, filet)


def grappe_de_moules(b, at, dehors, rng, n=8, large=0.13, tint=(0.20, 0.26, 0.36)):
    at, d = np.asarray(at, float), unit(np.asarray(dehors, float))
    s = unit(np.cross(d, UP))
    for _ in range(n):
        q = at + s * rng.normal(0, large) * 0.7 + UP * rng.normal(0, large) + d * rng.uniform(0, 0.02)
        boule(b, 'glacis', q, 0.045, tints(rng, tint, 0.12), 6, 4, 0.55, unit(d + rng.normal(0, 0.5, 3)))
