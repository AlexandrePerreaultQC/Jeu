"""100. Les stalles de l'écurie et la meule des champs (home_catalog.gd, « stable » : « stall », « hay » ; countryside_view.gd, « _stacks »).
Une séparation de 1,6 m de long, 1,4 m de haut et 12 cm d'épais, pleine : elle cache et arrête les flèches ; ce qui monte plus haut est ajouré. Bottes de 1,6 x 0,6 x 0,8 m
(on monte dessus), litière de 1,5 x 0,35 x 0,8, tas du coin de 1,1 x 1,0 x 1,1. Meule des champs : 1,4 m de rayon, 2,5 m de haut, son mât vers 2,9 m.
Parties : « stalle », « foin », « sellerie » (selles, brides, auge déjà choisie au 91 : à poser ou non), « meule » (bâtie à x = 40, photographiée seule) et « salle » (reste sur la planche).
python e100_ecurie.py <dossier> [choix] [brouillon]"""
import sys

from interieur import *  # noqa: F401,F403
from e86_foin import poupee  # noqa: E402
from e91_clotures import auge_1, auge_2, auge_3  # noqa: E402
from e104_taverne import os_courbe  # noqa: E402
from e105_grange import echelle  # noqa: E402
from e106_ecurie import porte_selle  # noqa: E402
from sellerie import fer_a_cheval, filet_a_foin, selle  # noqa: E402

XS, XM = 1.30, 40.0                                                                             # les deux séparations ; la meule, loin de la pièce
OS_ = (1.0, 0.985, 0.94)


# --- Le foin -----------------------------------------------------------------------------------------------------------------------------

def botte(b, at, long, haut, prof, rng, tint, liens=(-0.25, 0.25), corde=0.8, fil=0.010, yaw=0.0, brins=120, coins=8.0, matrix=None, pince=0.060, mat_corde=None):
    """Une botte de foin serrée : ses faces bombées, pincées là où passent les liens (en part de sa longueur). at : le milieu de son dessous, sa longueur le long de x."""
    o, m = Bag(), 40
    a = np.linspace(0, 2 * math.pi, m + 1)
    s, c = np.sin(a), np.cos(a)
    q = (np.abs(s) ** coins + np.abs(c) ** coins) ** (-1 / coins)
    sect = np.stack([c * q * haut / 2, s * q * prof / 2], 1)
    u = np.unique(np.concatenate([[-1, -0.992, -0.972, -0.94], np.linspace(-0.90, 0.90, 25), [0.94, 0.972, 0.992, 1]] + [np.array((-0.03, 0, 0.03)) / long + 2 * l for l in liens]))
    x = u * long / 2
    creux = np.sum([np.exp(-((x - l * long) / 0.028) ** 2) for l in liens], 0) if liens else 0 * x
    bord = np.interp(np.abs(u), (0, 0.90, 0.94, 0.972, 0.992, 1.0), (1, 1, 0.990, 0.962, 0.90, 0.83))
    ph = rng.uniform(0, 6.28, 6)
    A, U = np.meshgrid(a, x, indexing='ij')
    bosse = 0.016 * np.sin(3 * A + ph[0] + U * 9) + 0.011 * np.sin(7 * A + ph[1] - U * 17) + 0.010 * np.sin(U * 31 + ph[2] + 2 * A) + 0.006 * np.sin(13 * A + ph[3] + U * 43)
    k = (bord * (1 - pince * creux))[None] * (1 + bosse)
    P = np.stack([U, sect[:, 0][:, None] * k + haut / 2, sect[:, 1][:, None] * k], -1)
    P[..., 1] = np.maximum(P[..., 1], 0.002)
    P[-1] = P[0]
    e0, e1 = np.gradient(P, axis=0), np.gradient(P, axis=1)
    e0[0] = e0[-1] = (P[1] - P[-2]) / 2
    N = unit(np.cross(e0, e1))
    tour = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(sect, axis=0), axis=1))])
    uv = np.stack([np.broadcast_to(x[None], A.shape), np.broadcast_to(tour[:, None], A.shape)], -1) / np.asarray(TILE['paille']) + rng.random(2)
    C = teinte(tint) * ((0.92 + 0.10 * np.sin(5 * A + U * 13 + ph[4]) * np.sin(U * 23 + ph[5])) * (1 - 0.30 * creux[None]) * np.interp(P[..., 1], (0, haut * 0.35, haut), (0.66, 0.94, 1.06)))[..., None]
    sens = lambda P_, N_, i, j: np.dot(np.cross(P_[i, j + 1] - P_[i, j], P_[i + 1, j] - P_[i, j]), N_[i, j]) < 0
    grid(o, 'paille', P, uv, np.clip(C, 0, 1), N, sens(P, N, 5, len(x) // 2))
    for j, sg in ((0, -1), (-1, 1)):                                                             # les deux bouts, les brins coupés
        f = np.array((1.0, 0.72, 0.40, 0.0))
        c0 = np.array((x[j], haut / 2, 0))
        E = c0 + (P[:, j] - c0)[:, None] * f[None, :, None] + X * sg * 0.020 * (1 - f[None, :, None] ** 2)
        grid(o, 'paille', E, E[..., [2, 1]] / np.asarray(TILE['paille']) * 1.5, np.clip(np.broadcast_to(teinte(tint) * 1.04, E.shape) * np.array((0.86, 1.0, 1.0, 1.0))[None, :, None], 0, 1), np.broadcast_to(X * sg, E.shape), sens(E, np.broadcast_to(X * sg, E.shape), 5, 1))
        i = rng.integers(0, m, brins // 5)
        p = c0 + (P[i, j] - c0) * rng.uniform(0.2, 0.98, len(i))[:, None]
        cartes(o, 'fetus', p, X * sg + rng.normal(0, 0.5, p.shape), np.cross(X * sg, rng.normal(size=p.shape)), rng.uniform(0.06, 0.12, len(i)), (0, 1), np.clip(teinte(tint) * 1.05, 0, 1), rng, unit(X * sg + 0.4 * UP), 0.0, 1.8)
    i, j = rng.integers(0, m, brins), rng.integers(1, len(x) - 1, brins)
    n = N[i, j]
    ok = n[:, 1] > -0.5
    p, n = P[i, j][ok], n[ok]
    d = n * 0.32 + np.cross(n, unit(rng.normal(size=n.shape)))
    cartes(o, 'fetus', p - n * 0.006, d, np.cross(n, d), rng.uniform(0.09, 0.19, len(p)), (0, 1), np.clip(teinte(tint) * 1.06, 0, 1), rng, unit(n + 0.3 * UP), 0.0, 1.8)
    for l in liens:
        j = int(np.argmin(np.abs(x - l * long)))
        for w in (-1, 1):
            r = P[:, j] + N[:, j] * fil * 0.75 + X * w * fil * 1.02
            r[:, 1] = np.maximum(r[:, 1], fil * 0.8)
            tube(o, mat_corde or 'corde', r, fil, 5, tint=corde, caps=False)
        noeud(o, P[m // 4, j] + N[m // 4, j] * fil * 1.2 + UP * haut * 0.12, fil * 1.15, 0.15, Z, corde, rng)
    return b.merge(o, at, yaw, matrix=matrix)


def litiere(b, rng, tint, z=0.50):
    """La paille fraîche au fond d'une stalle : 1,5 x 0,35 x 0,8 m."""
    meule(b, (0, 0, z), 0.80, 0.44, 0.34, rng, tint, 30, 8, 230, ((0, 0.12, 0.35, 0.62, 0.82, 0.94, 1.0), (1.18, 1.10, 0.98, 0.80, 0.56, 0.32, 0.05)), long=0.20)


def eparpiller(b, n, x0, x1, z0, z1, rng, tint, y=0.022, long=0.17):
    """Des brins perdus sur le sol."""
    a = rng.uniform(0, 2 * math.pi, n)
    p = np.stack([rng.uniform(x0, x1, n), y + rng.uniform(0, 0.012, n), rng.uniform(z0, z1, n)], 1)
    cartes(b, 'fetus', p, np.stack([np.sin(a), 0 * a + 0.03, np.cos(a)], 1), np.stack([np.cos(a), 0 * a, -np.sin(a)], 1), long * rng.uniform(0.7, 1.5, n), (0, 1), tint, rng, UP, 0.02, 1.7)


def couverture_sur(b, at, large, demi, tombe, rng, tons, n=(47, 21)):
    """Une couverture de laine rayée jetée en travers d'une botte : elle pend devant et derrière ; at : le milieu de son dessus ; demi : la demi-profondeur de la botte."""
    P = nappage(demi + 0.012, -large / 2, large / 2, 0.034, tombe, rng, 0.05, 0.016, n, 0.0, 8.0, 0.010)
    P = np.stack([P[..., 2] + 0.03 * np.sin(P[..., 0] * 3), P[..., 1], -P[..., 0]], -1) + np.asarray(at, float)
    a, z, g = tons
    rayures = [a, a, z, g, z, a, a, a, z, z, z, a, a, a, z, g, z, a, a]
    N = unit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)))
    N = np.where((N[n[0] // 2, n[1] // 2] @ UP) < 0, -N, N)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, n[1] // 2], axis=0), axis=1))])
    uv = np.stack(np.meshgrid(s, np.linspace(0, large, n[1]), indexing='ij'), -1) / np.asarray(TILE['laine'])
    flip = np.dot(np.cross(P[23, 11] - P[23, 10], P[24, 10] - P[23, 10]), N[23, 10]) < 0
    for j in range(n[1] - 1):
        t = np.asarray(rayures[int(j / (n[1] - 1) * len(rayures))], float)
        q = slice(j, j + 2)
        grid(b, 'laine', P[:, q], uv[:, q], np.broadcast_to(t, P[:, q].shape), N[:, q], flip)
        grid(b, 'laine', P[:, q] - N[:, q] * 0.007, uv[:, q], np.broadcast_to(t * 0.55, P[:, q].shape), -N[:, q], not flip)
    for k in (0, -1):                                                                             # ses franges, devant et derrière
        for j in range(0, n[1]):
            p = P[k, j]
            tube(b, 'laine', [p, p - UP * 0.035 + X * rng.uniform(-0.006, 0.006), p - UP * 0.065 + X * rng.uniform(-0.012, 0.012)], (0.0065, 0.0060, 0.0035), 5, tint=tons[1])


# --- Ce qui pend aux murs et aux poteaux ---------------------------------------------------------------------------------------------------

def collier(b, mat, c, dx, dz, large, tint, epais=0.007, clous=None):
    """Un fer plat qui ceint un poteau carré ; c : son milieu ; dx, dz : les demi-largeurs du poteau ; clous : (matière, teinte)."""
    c = np.asarray(c, float)
    q = np.array([(-dx, dz), (dx, dz), (dx, -dz), (-dx, -dz), (-dx, dz)])
    bande(b, mat, np.stack([q[:, 0] + c[0], np.full(5, c[1]), q[:, 1] + c[2]], 1), unit(np.stack([q[:, 0] / dx, 0 * q[:, 0], q[:, 1] / dz], 1)), large, epais, tint, caps=False)
    if clous:
        for n, d in ((X, dx), (-X, dx), (Z, dz), (-Z, dz)):
            rivet(b, c + n * (d + epais), n, 0.013, clous[0], clous[1])


def bride(b, at, k=1.0, cuir=(0.52, 0.35, 0.26), mors=('forge', FER_CLAIR), boucles=('forge', FER_CLAIR)):
    """Une bride pendue à son clou : têtière, montants, muserolle, mors à deux anneaux, rênes."""
    o, c = Bag(), np.asarray(cuir)
    lan = lambda pts, w=0.024, t=1.0: bande(o, 'cuir', Ch.spline(np.array(pts, float), 16), Z, w, 0.006, c * t)
    for s in (-1, 1):
        lan([(0, 0, 0.03), (s * 0.055, -0.03, 0.022), (s * 0.095, -0.20, 0.018), (s * 0.085, -0.44, 0.018)])
        anneau(o, mors[0], (s * 0.085, -0.465, 0.024), Z, 0.033, 0.0055, mors[1])
        for y in (-0.17, -0.34):
            block(o, boucles[0], (s * 0.096, y, 0.028), (0.034, 0.030, 0.008), boucles[1], None, 0.003)
    lan([(-0.092, -0.15, 0.026), (0, -0.175, 0.060), (0.092, -0.15, 0.026)], 0.026, 1.15)
    lan([(-0.094, -0.33, 0.026), (0, -0.375, 0.065), (0.094, -0.33, 0.026)], 0.026, 1.15)
    tube(o, mors[0], [(-0.085, -0.465, 0.024), (0, -0.480, 0.050), (0.085, -0.465, 0.024)], 0.008, 6, tint=mors[1])
    lan([(-0.085, -0.47, 0.030), (-0.140, -0.70, 0.024), (-0.030, -0.93, 0.030), (0.110, -0.74, 0.040), (0.085, -0.47, 0.030)], 0.019, 0.85)
    return b.merge(o, at, scale=k)


def collier_de_trait(b, at, k=1.0, cuir=(0.46, 0.31, 0.24), bois=('chene', MIEL), bouts=('laiton', OR), raie=None):
    """Un collier de cheval de trait, pendu à plat contre le mur : son bourrelet, ses deux attelles de bois, leurs boules."""
    o = Bag()
    t = np.linspace(0, 2 * math.pi, 45)
    p = np.stack([np.sin(t) * (0.215 - 0.045 * np.cos(t)), -0.36 + np.cos(t) * 0.33, 0 * t + 0.075], 1)
    tube(o, 'cuir', p, 0.058 + 0.014 * (1 - np.cos(t)) / 2, 11, up=np.broadcast_to(Z, p.shape), tint=cuir, caps=False)
    if raie is not None:
        tube(o, 'cuir', p + Z * 0.040, 0.030, 8, up=np.broadcast_to(Z, p.shape), tint=raie, caps=False)
    for s in (-1, 1):
        a = np.radians(np.linspace(8, 172, 15)) * s
        q = np.stack([np.sin(a) * (0.255 - 0.045 * np.cos(a)), -0.36 + np.cos(a) * 0.36, 0 * a + 0.118], 1)
        q = np.vstack([[q[0] + (s * 0.050, 0.14, 0)], q])
        poutre(o, bois[0], q, None, 0.040, 0.030, Z, bois[1], 0.010, None, 0.7)
        boule(o, bouts[0], q[0] + UP * 0.02, 0.030, bouts[1], 10, 6)
        for i in (5, 10):
            anneau(o, bouts[0], q[i] + Z * 0.030, unit((s, 0.2, 0.2)), 0.026, 0.0055, bouts[1])
    return b.merge(o, at, scale=k)


def grille(b, mat, tint, y0, pts, r, pas, rb, z0, z1, boules=None, volute=0.0):
    """Ce qui dépasse d'une séparation, ajouré : une main courante qui descend du mur en col de cygne (pts : z et y), ses barreaux posés sur la lisse à y0."""
    P = Ch.spline(np.array([(0.0, y, z) for z, y in pts]), 44)
    if volute:                                                                                   # le bout s'enroule
        t = np.linspace(0, 1, 26)[1:]
        d = unit(P[-1] - P[-2])
        n = np.cross(X, d) * (1 if np.cross(X, d)[1] < 0 else -1)
        rr = volute * (1 - 0.80 * t)
        a = t * 3.6 * math.pi
        c = P[-1] + n * volute
        P = np.vstack([P, c - n * (rr * np.cos(a))[:, None] + d * (rr * np.sin(a))[:, None]])
    tube(b, mat, P, r, 9, tint=tint)
    Q = P[:44]
    for z in np.arange(z0, z1, pas):
        y = float(np.interp(z, Q[:, 2], Q[:, 1]))
        if y - y0 < 0.03:
            continue
        tube(b, mat, [(0, y0 - 0.01, z), (0, y, z)], rb, 6, tint=np.asarray(teinte(tint)) * 0.94)
        if boules:
            boule(b, mat, (0, (y0 + y) / 2, z), boules, tint, 8, 5)
        lathe(b, mat, [(rb * 2.0, 0.0), (rb * 2.0, 0.008), (rb, 0.018)], 8, at=(0, y0, z), tint=tint)
    return P


def cheval(b, mat, at, k, tint, avant=Z, oeil=(1.0, 0.62, 0.18), triangles=6000, **opt):
    """La tête de cheval sculptée, haute de 13 cm fois k, ses yeux de cuivre."""
    sculpture(b, 'cheval', mat, at, avant, UP, tint=tint, triangles=triangles, taille=k, debout=mat == 'chene', **opt)
    f = unit(avant)
    s = np.cross(f, UP)
    for w in (-1, 1):
        rivet(b, np.asarray(at, float) + k * (f * 0.0385 + UP * 0.0970 + s * w * 0.0126), s * w, 0.0031 * k, 'lisse', oeil, 0.6, 9)
    return b


def corde_pendue(b, at, rng, long=0.80, r=0.0125, tint=0.9, dehors=X):
    """Une longe passée dans un anneau : une boucle, un bout qui pend."""
    at, n = np.asarray(at, float), unit(dehors)
    s = np.cross(UP, n)
    cord(b, Ch.spline(np.array([at + n * 0.02, at + n * 0.05 + s * 0.05 - UP * long * 0.30, at + n * 0.04 + s * 0.02 - UP * long * 0.62, at + n * 0.045 - s * 0.05 - UP * long * 0.36, at + n * 0.02 - s * 0.01]), 26), r, 6, tint)
    cord(b, Ch.spline(np.array([at + n * 0.03, at + n * 0.045 - s * 0.03 - UP * long * 0.45, at + n * 0.035 + s * 0.015 - UP * long]), 16), r, 6, tint)
    boule(b, 'corde', at + n * 0.035 + s * 0.015 - UP * long, r * 2.0, tint, 7, 5)


# --- 1. Les stalles aux chevaux de bois ----------------------------------------------------------------------------------------------------

BOIS1 = np.array((0.66, 0.64, 0.66))


def stalle_1(b, rng, dehors):
    """Quatre madriers équarris entre deux poteaux ; dehors : le côté (±1) qui montre les bêtes gravées."""
    W = BOIS1
    poutre(b, 'chene', (0, -0.02, 0.085), (0, 1.36, 0.085), 0.15, 0.15, Z, tints(rng, W * 0.92, 0.04), 0.018, rng, 0.6)
    y = 0.045
    for h in (0.345, 0.325, 0.305, 0.285):
        poutre(b, 'chene', (0, y + h / 2, 0.14), (0, y + h / 2, 1.43), 0.098 + rng.uniform(-0.006, 0.006), h - 0.005, UP, tints(rng, W, 0.10), 0.020, rng, 0.8)
        y += h
    poutre(b, 'chene', (0, 1.352, 0.02), (0, 1.352, 1.44), 0.150, 0.105, UP, tints(rng, W * 1.05, 0.03), 0.020, rng, 0.8)
    for s in (-1, 1):
        a, z = (s * 0.0765, 1.352, 1.38 if s > 0 else 0.10), (s * 0.0765, 1.352, 0.10 if s > 0 else 1.38)
        frise(b, 1, 'tresse', a, z, X * s, 0.078, (0.86, 0.87, 0.90))
        for q in (0.34, 1.20):                                                                   # les pentures
            bande(b, 'forge', [(s * 0.051, 0.05, q), (s * 0.051, 1.29, q)], X * s, 0.062, 0.008, FER_CLAIR)
            for yy in (0.12, 0.30, 0.47, 0.64, 0.80, 0.95, 1.10, 1.24):
                rivet(b, (s * 0.059, yy, q), X * s, 0.0125, 'forge', FER_CLAIR)
    signe(b, 1, 'betes', (dehors * 0.056, 0.68, 0.77), X * dehors, 0.70, UP, (0.88, 0.89, 0.92), 0.004)
    fer_a_cheval(b, (-dehors * 0.052, 0.80, 0.77), X * -dehors, UP, 0.19, 'forge', FER_CLAIR)
    # le poteau de tête : ses runes, ses fers, son cheval
    z = 1.50
    poutre(b, 'chene', (0, -0.02, z), (0, 1.50, z), 0.195, 0.195, Z, tints(rng, W * 1.04, 0.03), 0.024, rng, 0.8)
    frise(b, 1, 'runes', (0, 1.22, z + 0.0985), (0, 0.30, z + 0.0985), Z, 0.125, (0.90, 0.91, 0.94))
    for s in (-1, 1):
        frise(b, 1, 'torsade', (s * 0.0985, 1.22, z), (s * 0.0985, 0.30, z), X * s, 0.125, (0.86, 0.87, 0.90))
    for y in (0.17, 1.30):
        collier(b, 'forge', (0, y, z), 0.0975, 0.0975, 0.070, FER_CLAIR, 0.009, ('forge', FER_CLAIR))
    block(b, 'chene', (0, 1.505, z), (0.235, 0.050, 0.235), W * 1.10, None, 0.016, 0.002, rng, 0.3)
    cheval(b, 'chene', (0, 1.540, z), 3.35, W * 1.22, creux=0.42)
    grille(b, 'forge', FER_CLAIR, 1.405, ((0.015, 1.96), (0.22, 1.945), (0.46, 1.80), (0.68, 1.60), (0.92, 1.475), (1.10, 1.455)), 0.0165, 0.118, 0.0095, 0.10, 0.90, 0.016, 0.034)
    block(b, 'forge', (0, 1.96, 0.012), (0.09, 0.13, 0.014), FER, None, 0.006)


def brumes(e):
    """100.1 : madriers fumés, bêtes gravées, têtes de cheval, grilles forgées ; bottes liées de corde ; meule des hautes terres."""
    rng, F = e.rng, np.asarray(FUME)

    def sol(s, x0, x1, z1, rng_):
        u, v = np.meshgrid(np.linspace(x0, x1, 66), np.linspace(0, z1, 32), indexing='ij')
        y = 0.030 + 0.012 * np.sin(u * 2.3 + v * 1.7) * np.sin(v * 3.1 + 1) + 0.006 * np.sin(u * 7.1 + 2 * v)
        P = np.stack([u, y, v], -1)
        c = np.array((0.74, 0.68, 0.62)) * (1 - 0.10 * np.sin(u * 1.4 + 2) * np.sin(v * 2.2))[..., None]
        grid(s, 'terre', P, P[..., [0, 2]] / np.asarray(TILE['terre']), np.clip(c, 0, 1), np.broadcast_to(UP, P.shape), np.dot(np.cross(P[0, 1] - P[0, 0], P[1, 0] - P[0, 0]), UP) < 0)
        eparpiller(s, 230, x0 + 0.5, x1 - 0.5, 0.6, 3.2, rng_, (0.94, 0.91, 0.90), 0.050)
    m = piece_(e, 1, lampes=(-1.98, 1.98), sol=sol, poteaux=(-4.6, -2.9, -1.3, 1.3, 2.9, 4.4))
    st, foin, sel = e.partie('stalle'), e.partie('foin'), e.partie('sellerie')
    for s in (-1, 1):
        o = Bag()
        stalle_1(o, rng, s)
        poignee(o, (-s * 0.080, 1.352, 1.28), X * -s, 0.042)
        if s < 0:
            corde_pendue(o, (-s * 0.090, 1.315, 1.28), rng, 0.86, 0.013, 0.92, X * -s)
        st.merge(o, (s * XS, 0, 0))
    T = (0.94, 0.92, 0.93)
    litiere(foin, rng, T)
    for x, a in ((-2.98, 2.0), (-2.16, -1.5)):
        botte(foin, (x, 0, 0.52), 0.80, 0.60, 0.80, rng, T, (-0.24, 0.24), 0.62, 0.011, a, 130)
    couverture_sur(foin, (-2.92, 0.605, 0.52), 0.62, 0.41, 0.36, rng, ((0.47, 0.54, 0.63), (0.74, 0.72, 0.68), (0.60, 0.24, 0.20)))
    ou = meule(foin, (-4.42, 0, 0.62), 0.58, 0.56, 1.02, rng, T, 28, 11, 230, ((0, 0.10, 0.30, 0.55, 0.78, 0.92, 1.0), (1.08, 1.04, 0.98, 0.82, 0.56, 0.30, 0.05)))
    p, n = ou(42, 0.62)
    fourche(foin, p - n * 0.14 - (0, 0.08, 0), p + unit(n * 0.40 + UP) * 1.10, rng, 3, 0.19, F * 1.6)
    # le râtelier de fer au mur, plein de foin
    for y, z, r in ((1.24, 0.07, 0.014), (1.90, 0.44, 0.016), (1.90, 0.05, 0.014)):
        tube(foin, 'forge', [(-0.86, y, z), (0.86, y, z)], r, 8, tint=FER_CLAIR)
    for x in np.linspace(-0.82, 0.82, 13):
        tube(foin, 'forge', Ch.spline(np.array([(x, 1.24, 0.07), (x, 1.36, 0.26), (x, 1.62, 0.40), (x, 1.90, 0.44)]), 12), 0.0085, 6, tint=FER_CLAIR)
    for x in (-0.86, 0.86):
        tube(foin, 'forge', [(x, 1.90, 0.02), (x, 1.90, 0.44)], 0.013, 7, tint=FER_CLAIR)
        boule(foin, 'forge', (x, 1.90, 0.46), 0.030, FER_CLAIR, 9, 6)
    o = Bag()
    meule(o, (0, 0, 0), 0.80, 0.17, 0.92, rng, T, 30, 9, 240, ((0, 0.12, 0.40, 0.70, 0.86, 0.95, 1.0), (0.50, 0.72, 0.98, 1.02, 0.84, 0.50, 0.05)), long=0.20)
    foin.merge(o, (0, 1.20, 0.23))
    # la sellerie : l'auge choisie, une selle, un collier, une bride, des fers
    o = Bag()
    auge_1(o, rng)
    sel.merge(o, (2.62, 0, 0.52), 0)
    porte_selle(sel, (4.05, 0, 1.15), 64, rng, tints(rng, F * 1.1, 0.04), 'chene', 0.98, cuir=(0.40, 0.29, 0.24), tapis=(0.24, 0.30, 0.42), bord=(0.80, 0.82, 0.86))
    poutre(sel, 'chene', (1.75, 1.80, 0.13), (4.55, 1.80, 0.13), 0.13, 0.05, Z, F * 1.15, 0.010, rng, 0.6)
    for x in (2.45, 2.95, 3.45, 3.95, 4.35):
        tube(sel, 'forge', [(x, 1.80, 0.15), (x, 1.79, 0.23), (x, 1.825, 0.26)], 0.010, 6, tint=FER_CLAIR)
    collier_de_trait(sel, (2.70, 1.72, 0.15), 1.05, (0.42, 0.32, 0.27), ('chene', F * 1.25), ('forge', FER_CLAIR), (0.30, 0.36, 0.46))
    bride(sel, (3.45, 1.80, 0.20), 1.12, (0.40, 0.30, 0.25))
    bride(sel, (3.95, 1.80, 0.20), 1.05, (0.50, 0.38, 0.30))
    for x, t in ((2.02, 8), (2.24, -6)):
        fer_a_cheval(sel, (x, 1.80, 0.158), Z, turn(0, 0, t) @ UP, 0.15, 'forge', FER_CLAIR)
    seau(sel, (3.62, 0.44, 1.62), 0.145, 0.27, rng=rng, dedans=('verre', (0.36, 0.52, 0.56)), corde=0.16)
    # la meule des champs
    b = Bag()
    champ_1(b, rng)
    e.partie('meule').merge(b, (XM, 0, 0))
    e.separees = True


def couches(b, ou, hs, n, long, rng, tint, dehors=0.30):
    """Des rangs de paille couchés comme un chaume, l'un sur l'autre : hs, la hauteur du haut de chaque rang."""
    for i, h in enumerate(hs):
        a = np.linspace(0, 360, n, endpoint=False) + rng.uniform(-3, 3, n)
        p, m = ou(a, np.full(n, h) + rng.uniform(-0.012, 0.012, n))
        q, _ = ou(a, np.full(n, max(h - 0.10, 0.0)))
        d = unit(q - p) + m * dehors
        cartes(b, 'fetus', p + m * 0.012, d, np.cross(m, d), long * rng.uniform(0.85, 1.20, n), (0, 1), np.clip(teinte(tint) * (0.92 + 0.10 * (i % 2)), 0, 1), rng, unit(m + 0.35 * UP), 0.05, 2.0)


PROFIL = ((0, 0.04, 0.12, 0.28, 0.38, 0.50, 0.64, 0.78, 0.90, 1.0), (0.94, 0.98, 1.0, 1.01, 0.98, 0.86, 0.67, 0.46, 0.26, 0.05))


def champ_1(b, rng):
    """La meule des hautes terres : cordes lestées de pierres, chaume en rangs, un corbeau qui s'envole du mât."""
    F, T = np.asarray(FUME), (0.93, 0.90, 0.91)
    for k in range(9):
        a = 2 * math.pi * k / 9
        d = np.array((math.sin(a), 0, math.cos(a)))
        poutre(b, 'chene', d * 0.55 + UP * 0.075, d * 1.60 + UP * 0.075, 0.15, 0.13, UP, tints(rng, F * 1.05, 0.08), 0.030, rng, 0.8, bouts=1)
    ou = meule(b, (0, 0.10, 0), 1.40, 1.40, 2.38, rng, T, 52, 17, 700, PROFIL, long=0.26)
    couches(b, ou, (0.40, 0.52, 0.63, 0.74, 0.84, 0.92), 58, 0.40, rng, (0.80, 0.77, 0.78))
    tube(b, 'chene', [(0, 2.0, 0), (0, 2.88, 0)], (0.052, 0.042), 9, tint=F * 1.25, rng=rng)
    tournage(b, 'chene', [(0.0, 0.0), (0.10, 0.0), (0.115, 0.030), (0.075, 0.065), (0.0, 0.065)], (0, 2.85, 0), UP, 14, F * 1.35)
    for y in (2.55, 2.78):
        ligature(b, (0, y, 0), UP, 0.046, 0.075, 0.011, 0.80)
    sculpture(b, 'envol', 'chene', (0, 2.905, 0), (1, 0, 0.42), UP, tint=F * 0.85, triangles=6000, taille=4.4)
    for a in range(0, 360, 36):
        a = a + rng.uniform(-6, 6)
        h = np.linspace(0.985, 0.235, 19)
        p, n = ou(np.full(19, a) + np.linspace(0, rng.uniform(-8, 8), 19), h)
        q = p + n * 0.030
        q[0] = (0, 2.55, 0)
        cord(b, q, 0.0155, 6, 0.80)
        s = q[-1] - UP * 0.16 + n[-1] * 0.05
        cord(b, [q[-1], s], 0.013, 5, 0.80)
        r = rng.uniform(0.085, 0.115)
        c = s - UP * r * 0.75
        block(b, 'roc', c, (r * 2, r * 1.6, r * 1.8), tints(rng, (0.66, 0.68, 0.74), 0.10), turn(rng.uniform(0, 360), rng.uniform(-12, 12), 6), r * 0.44, r * 0.10, rng, 0.4)
        for ax in (X, Z):
            t = np.linspace(0, 2 * math.pi, 15)
            cord(b, c + np.stack([np.sin(t) * ax[0] * r * 1.06, np.cos(t) * r * 0.90, np.sin(t) * ax[2] * r * 0.98], 1), 0.0105, 5, 0.80)
    for y in (0.30, 0.52):
        p, n = ou(np.linspace(0, 360, 61), np.full(61, y))
        cord(b, p + n * 0.034 + UP * 0.012 * np.sin(np.linspace(0, 38, 61))[:, None], 0.0155, 6, 0.80)
    p, n = ou(28, 0.36)
    fourche(b, p - n * 0.16 - (0.02, 0.12, 0), p + unit(n * 0.60 + UP * 0.8) * 1.18, rng, 3, 0.21, F * 1.6)
    p, n = ou(-52, 0.70)
    echelle(b, (-1.78, 0.0, 1.36), p + n * 0.10 + UP * 0.20, rng, tints(rng, F * 1.45, 0.03), 0.44, 0.31)
    for x, z, a, k in ((0.92, 1.52, 30, 1.0), (1.22, 1.30, 44, 0.92)):
        gerbe(b, (x, 0, z), 0.98 * k, 0.125, rng, (1.0, 0.98, 0.95), (0.46, 0.47, 0.52), -9, a)
    a = rng.uniform(0, 2 * math.pi, 70)
    bouchon(b, np.stack([np.cos(a) * rng.uniform(1.35, 1.66, 70), 0 * a + 0.02, np.sin(a) * rng.uniform(1.35, 1.66, 70)], 1), UP, rng, 0.22, T, penche=1.2)


# --- 2. Les boxes du relais ------------------------------------------------------------------------------------------------------------------

BOIS2 = np.array((0.86, 0.70, 0.55))
POLI = ('dorure', (0.92, 0.86, 0.76))                                                              # le laiton qu'on frotte chaque matin
ROUGE = np.array((0.74, 0.20, 0.17))


def stalle_2(b, rng):
    """Une séparation de menuisier : deux panneaux rouges par face, un médaillon doré au cheval, un soleil ; le poteau tourné et sa boule de laiton."""
    M = BOIS2
    block(b, 'chene', (0, 0.075, 0.76), (0.150, 0.150, 1.44), M * 0.92, None, 0.022, 0.002, rng, 0.3)
    for z, w in ((0.075, 0.13), (0.755, 0.12), (1.355, 0.11)):
        poutre(b, 'chene', (0, 0.14, z), (0, 1.30, z), 0.108, w, Z, tints(rng, M, 0.04), 0.010, rng, 0.4)
    for y, h in ((0.215, 0.13), (1.205, 0.15)):
        poutre(b, 'chene', (0, y, 0.06), (0, y, 1.38), 0.104, h, UP, tints(rng, M, 0.04), 0.010, rng, 0.4)
    for z0, z1 in ((0.14, 0.695), (0.815, 1.30)):
        zc, w = (z0 + z1) / 2, z1 - z0
        block(b, 'chene', (0, 0.705, zc), (0.052, 0.86, w), ROUGE * 0.80, turn(0) @ np.eye(3), 0.002)
        block(b, 'chene', (0, 0.705, zc), (0.080, 0.74, w - 0.12), tints(rng, ROUGE, 0.03), None, 0.016, 0.001, rng, 0.2)
        for s in (-1, 1):
            q = np.array([(z0 + 0.012, 0.292), (z1 - 0.012, 0.292), (z1 - 0.012, 1.118), (z0 + 0.012, 1.118), (z0 + 0.012, 0.292)])
            for a, z in zip(q[:-1], q[1:]):                                                       # un jonc doré dans la feuillure
                tube(b, 'dorure', [(s * 0.034, a[1], a[0]), (s * 0.034, z[1], z[0])], 0.0085, 6, tint=POLI[1])
    for s in (-1, 1):
        c = np.array((s * 0.041, 0.71, 0.4175))
        t = np.linspace(0, 2 * math.pi, 41)
        ring = np.stack([0 * t, np.cos(t) * 0.190, np.sin(t) * 0.190], 1)
        tube(b, 'dorure', c + ring, 0.0125, 8, tint=POLI[1], caps=False)
        tube(b, 'dorure', c + ring * 0.86, 0.0055, 6, tint=POLI[1], caps=False)
        sculpture(b, 'cheval', 'dorure', c + (0, -0.150, -0.045), Z, UP, tint=np.asarray(POLI[1]) * 1.05, triangles=3000, taille=2.12)
        signe(b, 2, 'soleil', (s * 0.0415, 0.71, 1.0575), X * s, 0.34, UP, DORE, 0.003)
        frise(b, 2, 'arcs', (s * 0.0535, 1.205, 1.30 if s > 0 else 0.14), (s * 0.0535, 1.205, 0.14 if s > 0 else 1.30), X * s, 0.105, DORE)
    # la lisse moulurée, son cuir de laiton, la grille en col de cygne
    poutre(b, 'chene', (0, 1.325, 0.01), (0, 1.325, 1.42), 0.135, 0.060, UP, M * 1.02, 0.014, rng, 0.3)
    poutre(b, 'chene', (0, 1.373, 0.01), (0, 1.373, 1.42), 0.165, 0.046, UP, M * 1.10, 0.016, rng, 0.4)
    bande(b, 'dorure', [(0, 1.396, 0.02), (0, 1.396, 1.42)], UP, 0.095, 0.006, POLI[1])
    grille(b, *POLI, 1.402, ((0.02, 2.02), (0.20, 2.02), (0.44, 1.93), (0.68, 1.74), (0.94, 1.60), (1.22, 1.555), (1.42, 1.55)), 0.0205, 0.108, 0.0088, 0.10, 1.38, 0.0165)
    tournage(b, 'dorure', [(0.055, 0.0), (0.055, 0.012), (0.026, 0.022), (0.026, 0.05)], (0, 2.02, 0.004), Z, 14, POLI[1])
    # le poteau
    z = 1.50
    block(b, 'chene', (0, 0.15, z), (0.205, 0.30, 0.205), M * 0.98, None, 0.022, 0.002, rng, 0.3)
    bande(b, 'dorure', [(-0.1025, 0.045, z + 0.1025), (0.1025, 0.045, z + 0.1025)], Z, 0.070, 0.006, POLI[1])
    prof = [(0.092, 0.30), (0.100, 0.325), (0.078, 0.350), (0.072, 0.385), (0.084, 0.42), (0.090, 0.55), (0.084, 0.80), (0.074, 1.05), (0.070, 1.16), (0.086, 1.18), (0.086, 1.205), (0.072, 1.225), (0.072, 1.25), (0.094, 1.275), (0.094, 1.30)]
    tournage(b, 'chene', prof, (0, 0, z), UP, 22, tints(rng, M * 1.04, 0.02), rng)
    for y, r in ((0.405, 0.085), (1.192, 0.090)):
        tournage(b, 'dorure', [(r * 0.96, 0.0), (r * 1.06, 0.006), (r * 1.06, 0.020), (r * 0.96, 0.026)], (0, y - 0.013, z), UP, 22, POLI[1])
    block(b, 'chene', (0, 1.395, z), (0.185, 0.19, 0.185), M * 1.02, None, 0.020, 0.002, rng, 0.3)
    signe(b, 2, 'cles', (0, 1.395, z + 0.0945), Z, 0.145, UP, DORE, 0.003)
    tournage(b, 'dorure', [(0.105, 0.0), (0.112, 0.012), (0.080, 0.028), (0.034, 0.042), (0.030, 0.060), (0.046, 0.074), (0.030, 0.086)], (0, 1.488, z), UP, 20, POLI[1])
    boule(b, 'dorure', (0, 1.660, z), 0.100, np.asarray(POLI[1]) * 1.05, 24, 14)
    tournage(b, 'dorure', [(0.022, 0.0), (0.028, 0.010), (0.010, 0.024), (0.0, 0.030)], (0, 1.755, z), UP, 12, POLI[1])


def relais(e):
    """100.2 : panneaux rouges, médaillons au cheval, cols-de-cygne et boules de laiton ; petites bottes carrées ; meule ronde sous son chaume, un soleil de paille."""
    rng, M = e.rng, BOIS2

    def sol(s, x0, x1, z1, rng_):
        quad(s, 'crepi', (x0, 0.0, z1), (x1, 0.0, z1), (x1, 0.0, 0), (x0, 0.0, 0), (0.30, 0.28, 0.26))
        dallage(s, x0, x1, z1, 0.0, 0.010, rng_, 'taille', (0.76, 0.73, 0.70), (0.34, 0.235))
        eparpiller(s, 170, x0 + 0.5, x1 - 0.5, 0.5, 3.0, rng_, (1.0, 0.96, 0.84), 0.030)
    piece_(e, 2, lampes=(-1.98, 1.98), sol=sol, poteaux=(-4.6, -2.9, -1.3, 1.3, 2.9, 4.4))
    st, foin, sel = e.partie('stalle'), e.partie('foin'), e.partie('sellerie')
    for s in (-1, 1):
        o = Bag()
        stalle_2(o, rng)
        anneau(o, 'dorure', (-s * 0.108, 1.02, 1.50), X, 0.050, 0.0075, POLI[1], 20, 7)
        tournage(o, 'dorure', [(0.024, 0.0), (0.024, 0.008), (0.012, 0.030)], (-s * 0.076, 1.07, 1.50), X * -s, 10, POLI[1])
        if s < 0:
            corde_pendue(o, (-s * 0.105, 0.975, 1.50), rng, 0.72, 0.0125, (1.0, 0.30, 0.24), X * -s)
        st.merge(o, (s * XS, 0, 0))
    T, L = (0.98, 0.95, 0.88), (0.95, 0.20, 0.16)
    litiere(foin, rng, T)
    for i, (x, z, y, a) in enumerate([(x, z, y, 0) for y in (0.0, 0.30) for x in (-3.0, -2.2) for z in (0.32, 0.72)]):       # huit petites bottes, comme des briques
        botte(foin, (x + rng.uniform(-0.012, 0.012), y, z), 0.79, 0.30, 0.40, rng, tints(rng, T, 0.05), (-0.25, 0.25), L, 0.0085, rng.uniform(-1.2, 1.2), 46, 9.0)
    for y in (0.0, 0.335, 0.67):
        for k in (-1, 1):
            c, a = ((-4.42 + k * 0.275, y, 0.60), 90) if int(y / 0.33) % 2 else ((-4.42, y, 0.60 + k * 0.275), 0)
            botte(foin, c, 1.09, 0.333, 0.54, rng, tints(rng, T, 0.05), (-0.28, 0.28), L, 0.0095, a + rng.uniform(-1.5, 1.5), 60, 9.0)
    fourche(foin, (-3.78, 0.02, 0.95), (-3.62, 1.52, 0.16), rng, 3, 0.19, M * 1.05)
    # la mangeoire de bois au mur
    for y, z, h in ((1.16, 0.10, 0.075), (1.86, 0.44, 0.075)):
        poutre(foin, 'chene', (-0.92, y, z), (0.92, y, z), 0.070, h, UP, M, 0.012, rng, 0.4)
    for x in (-0.90, 0.90):
        planche(foin, 'chene', (x, 1.12, 0.10), (x, 1.90, 0.42), 0.060, 0.045, X, M * 0.95, 0.008, rng)
        poutre(foin, 'chene', (x, 1.87, 0.02), (x, 1.87, 0.42), 0.055, 0.060, UP, M * 0.95, 0.010, rng)
        sculpture_pomme(foin, (x, 1.895, 0.44), 0.036)
    for x in np.linspace(-0.78, 0.78, 12):
        o = Bag()
        balustre(o, (0, 0, 0), 0.735, 0.021, 'chene', tints(rng, M * 1.06, 0.04), rng, 8)
        foin.merge(o, (x, 1.17, 0.115), pitch=24.5)
    o = Bag()
    meule(o, (0, 0, 0), 0.82, 0.16, 0.86, rng, T, 30, 9, 230, ((0, 0.12, 0.40, 0.70, 0.86, 0.95, 1.0), (0.42, 0.62, 0.90, 1.02, 0.86, 0.52, 0.05)), long=0.19)
    foin.merge(o, (0, 1.20, 0.20))
    # la sellerie
    o = Bag()
    auge_2(o, rng)
    sel.merge(o, (2.62, 0, 0.62))
    porte_selle(sel, (4.12, 0, 1.45), 62, rng, tints(rng, M, 0.04), 'chene', 0.98, cuir=(0.60, 0.36, 0.24), tapis=(0.62, 0.12, 0.10), bord=(0.96, 0.78, 0.42), etriers=('laiton', OR), ornement=('laiton', OR))
    poutre(sel, 'chene', (3.10, 1.72, 0.085), (4.75, 1.72, 0.085), 0.14, 0.05, Z, M * 1.04, 0.012, rng, 0.4)
    for x in (3.35, 3.90, 4.45):
        tournage(sel, 'laiton', [(0.030, 0.0), (0.030, 0.008), (0.011, 0.016), (0.011, 0.070), (0.022, 0.082), (0.0, 0.096)], (x, 1.72, 0.108), Z, 12, OR)
    bride(sel, (3.35, 1.72, 0.17), 1.10, (0.58, 0.34, 0.23), ('laiton', OR), ('laiton', OR))
    collier_de_trait(sel, (3.90, 1.66, 0.13), 1.0, (0.52, 0.32, 0.23), ('chene', ROUGE * 1.05), ('laiton', OR), (0.92, 0.72, 0.36))
    bride(sel, (4.45, 1.72, 0.17), 1.05, (0.42, 0.16, 0.13), ('laiton', OR), ('laiton', OR))
    seau(sel, (3.52, 0.45, 1.80), 0.150, 0.28, 'chene', M, ('laiton', OR), rng, ('lisse', (0.86, 0.72, 0.44)), 0.16)
    for k, (dx, dz) in enumerate(((-0.05, 0.02), (0.05, 0.05), (0.0, -0.06), (0.01, 0.0))):
        pomme(((0.72, 0.13, 0.08),))(sel, (3.52 + dx, 0.265 + (0.055 if k == 3 else 0.0), 1.80 + dz), 0.052, rng)
    poupee(sel, (-2.08, 1.62, 0.09), 0.34, rng)
    b = Bag()
    champ_2(b, rng)
    e.partie('meule').merge(b, (XM, 0, 0))
    e.separees = True


def cone_de_chaume(b, r0, y0, r1, y1, rng, tint, epais=0.17, feston=0.0, nf=12, n=96, m=12, bombe=0.07, sombre=0.80):
    """Un toit rond de chaume peigné, de (r0, y0), l'égout, à (r1, y1), le faîte ; feston : la découpe de son bord. Rend S(angle, u)."""
    a, u = np.linspace(0, 2 * math.pi, n + 1), np.linspace(0, 1, m)
    ph = rng.uniform(0, 6.28, 3)

    def S(A_, U_, d=0.0):
        A_, U_ = np.broadcast_arrays(np.asarray(A_, float), np.asarray(U_, float))
        f = feston * (0.5 + 0.5 * np.cos(A_ * nf)) ** 0.7 if feston else 0.0
        v = U_ * (1 - f) + f
        r = r0 + (r1 - r0) * v + bombe * np.sin(np.pi * v)
        y = y0 + (y1 - y0) * v + bombe * 0.8 * np.sin(np.pi * v)
        k = 1 + (0.010 * np.sin(5 * A_ + ph[0]) + 0.007 * np.sin(11 * A_ + ph[1]) + 0.004 * np.sin(29 * A_ + ph[2])) * (1 - 0.6 * U_)
        nr = unit((y1 - y0, r0 - r1))
        return np.stack([np.sin(A_) * (r * k + d * nr[0]), y + d * nr[1], np.cos(A_) * (r * k + d * nr[0])], -1)
    A, U = np.meshgrid(a, u, indexing='ij')
    P = S(A, U)
    P[-1] = P[0]
    e0, e1 = np.gradient(P, axis=0), np.gradient(P, axis=1)
    e0[0] = e0[-1] = (P[1] - P[-2]) / 2
    N = unit(np.cross(e0, e1))
    pente = float(np.hypot(r0 - r1, y1 - y0))
    uv = np.stack([A * r0 / TILE['chaume'][0], -U * pente / TILE['chaume'][1]], -1)
    c = teinte(tint) * ((0.95 + 0.07 * np.sin(17 * A + ph[0]) * np.sin(7 * A + ph[1])) * np.interp(U, (0, 0.10, 1), (sombre, 0.98, 1.04)))[..., None]
    grid(b, 'chaume', P, uv, np.clip(c, 0, 1), N, np.dot(np.cross(P[0, 5] - P[0, 4], P[1, 4] - P[0, 4]), N[0, 4]) < 0)
    # la tranche coupée net, et le dessous
    e = np.stack([P[:, 0], P[:, 0] * (0.955, 1, 0.955) - UP * epais * 0.62, P[:, 0] * (0.84, 1, 0.84) - UP * epais * 0.55], 1)
    for j, t in ((0, 0.62), (1, 0.34)):
        q = e[:, j:j + 2]
        nn = unit(np.stack([np.sin(a), 0 * a - (0.35 if j == 0 else 2.0), np.cos(a)], 1))
        M_ = np.repeat(nn[:, None], 2, 1)
        grid(b, 'chaume', q, np.stack([np.repeat((a * r0 / TILE['chaume'][0])[:, None], 2, 1), np.array((0.0, epais / TILE['chaume'][1]))[None] * np.ones((n + 1, 1))], -1), np.clip(np.broadcast_to(teinte(tint) * t, q.shape), 0, 1), M_, np.dot(np.cross(q[0, 1] - q[0, 0], q[1, 0] - q[0, 0]), nn[0]) < 0)
    return S


def champ_2(b, rng):
    """La meule du relais : sa margelle taillée, ses tresses de paille, un chaume peigné à deux étages, un soleil de paille au faîte."""
    T, D = (0.92, 0.88, 0.83), (0.80, 0.74, 0.68)
    assises_rondes(b, 1.18, 1.40, 0.0, 0.32, 2, 22, rng, 'taille', (0.84, 0.80, 0.75), 0.018, 0.05)
    ou = meule(b, (0, 0.28, 0), 1.33, 1.33, 1.26, rng, T, 56, 14, 420, ((0, 0.10, 0.40, 0.70, 0.86, 0.94, 1.0), (0.98, 1.0, 1.035, 1.065, 1.04, 0.80, 0.40)), long=0.15)
    for y, r in ((0.14, 0.034), (0.43, 0.040), (0.72, 0.034)):                                    # trois tresses de paille
        for w in (-1, 1):
            t = np.linspace(0, 360, 181)
            p, n = ou(t, np.full(181, y))
            q = np.radians(t) * 45 + (0 if w > 0 else math.pi)
            tube(b, 'corde', p + n * (0.022 + 0.014 * np.cos(q))[:, None] + UP * (r * 0.62 * np.sin(q))[:, None], r * 0.62, 6, tint=(1.18, 1.04, 0.74), caps=False)
    for k in range(8):                                                                             # des rubans rouges en guirlande entre deux tresses
        a = np.linspace(k * 45, k * 45 + 45, 15)
        p, n = ou(a, 0.43 - 0.155 * np.sin(np.pi * (a - k * 45) / 45) ** 0.9)
        bande(b, 'laine', p + n * 0.055, n, 0.050, 0.006, (0.70, 0.13, 0.11))
        p, n = ou(k * 45.0, 0.43)
        noeud(b, p + n * 0.052, 0.020, 0.26, n, (0.95, 0.20, 0.16), rng)
    S = cone_de_chaume(b, 1.74, 1.36, 0.10, 2.56, rng, D, 0.19, m=16)
    S2 = cone_de_chaume(b, 0.86, 2.055, 0.06, 2.66, rng, (0.80, 0.72, 0.65), 0.10, 0.22, 11, 88, 9, 0.05, 0.86)
    for u in (0.10, 0.20):                                                                         # deux cordes courent sur le bord du chaume
        cord(b, S(np.linspace(0, 2 * math.pi, 97), u, 0.012), 0.0135, 6, (1.10, 0.96, 0.70))
    for k in range(22):                                                                            # et des baguettes en croisillons entre elles
        a = 2 * math.pi * k / 22
        for w in (-1, 1):
            tube(b, 'chene', [S(a, 0.095, 0.016), S(a + w * 2 * math.pi / 22, 0.205, 0.016)], 0.0095, 5, tint=MIEL)
    cord(b, S2(np.linspace(0, 2 * math.pi, 61), 0.42, 0.012), 0.012, 6, (1.10, 0.96, 0.70))
    # le faîte et son soleil de paille
    tournage(b, 'corde', [(0.13, 0.0), (0.150, 0.030), (0.120, 0.062), (0.100, 0.085), (0.062, 0.110), (0.0, 0.120)], (0, 2.60, 0), UP, 18, (1.15, 1.0, 0.72))
    tube(b, 'chene', [(0, 2.66, 0), (0, 2.86, 0)], (0.030, 0.026), 8, tint=MIEL, rng=rng)
    c, f = np.array((0, 3.06, 0)), unit((0.28, 0, 1))
    s = np.cross(UP, f)
    t = np.linspace(0, 2 * math.pi, 41)
    for r, g in ((0.150, 0.030), (0.105, 0.022), (0.060, 0.022)):
        tube(b, 'corde', c + np.outer(np.sin(t) * r, s) + np.outer(np.cos(t) * r, UP), g, 8, tint=(1.22, 1.06, 0.74), caps=False)
    boule(b, 'corde', c, 0.050, (0.95, 0.22, 0.17), 12, 7, 0.7, f)
    for k in range(18):
        a = 2 * math.pi * k / 18
        d = s * math.sin(a) + UP * math.cos(a)
        w = np.cross(f, d)
        cartes(b, 'fetus', [c + d * 0.150], [d], [w], [0.30 if k % 2 == 0 else 0.22], (2, 3), (1.0, 0.95, 0.80), rng, unit(f * 0.6 + UP * 0.6), 0.0, 1.9)
    noeud(b, (0.0, 2.84, 0.03), 0.018, 0.24, f, (0.95, 0.20, 0.16), rng)
    # au pied : une échelle, des gerbes, un panier de pommes et une cruche
    echelle(b, (-1.92, 0, 1.18), S(math.radians(-58), 0.30, 0.05) + UP * 0.12, rng, tints(rng, BOIS2 * 1.05, 0.03), 0.44, 0.31)
    for x, z, a, k in ((0.74, 1.62, 22, 1.0), (1.05, 1.44, 36, 0.94), (1.34, 1.20, 50, 0.90)):
        gerbe(b, (x, 0, z), 1.0 * k, 0.130, rng, (1.0, 0.98, 0.90), (0.62, 0.12, 0.09), -10, a)
    fourche(b, (0.34, 0.02, 1.72), (0.22, 1.55, 1.42), rng, 3, 0.20, BOIS2 * 1.05)
    o = panier(0.19, 0.17, rng, 1.2, True, 1.0)
    for k in range(7):
        q = 2 * math.pi * k / 6
        pomme(((0.72, 0.13, 0.08), (0.80, 0.62, 0.20)))(o, (0.10 * math.sin(q) * (k < 6), 0.155 + (0.03 if k == 6 else 0), 0.10 * math.cos(q) * (k < 6)), 0.056, rng)
    b.merge(o, (-0.72, 0, 1.78), 30)
    cruche(b, (-1.06, 0, 1.70), 0.095, 0.25, (0.30, 0.38, 0.56), rng=rng)


# --- 3. Les stalles du quai ------------------------------------------------------------------------------------------------------------------

BLANC, SARCELLE, FLOT = np.array((0.95, 0.96, 0.95)), np.array((0.42, 0.60, 0.64)), np.array(DERIVE)


def stalle_3(b, rng, dehors):
    """Un bordage à clins, comme un flanc de barque : six virures par face, une bitte d'amarrage et son hippocampe, une côte de baleine au-dessus."""
    y, tons = 0.05, (SARCELLE * 0.92, BLANC, BLANC * 0.98, BLANC, BLANC * 0.98, SARCELLE)
    block(b, 'bois', (0, 0.70, 0.78), (0.050, 1.32, 1.40), FLOT * 0.45, None, 0.002)
    for t in tons:                                                                                 # du bas vers le haut : chaque planche recouvre celle du dessous
        h = 0.222
        for s in (-1, 1):
            n = unit((1.0 * s, 0.10, 0))
            u = unit(np.cross(n, Z)) * (1 if np.cross(n, Z)[1] > 0 else -1)
            c = np.array((s * 0.050, y + h / 2, 0.0))
            planche(b, 'blanc', c + Z * 0.05, c + Z * 1.44, h + 0.022, 0.024, n, tints(rng, t, 0.05), 0.006, rng)
            for z in np.arange(0.16, 1.40, 0.155):
                rivet(b, c + Z * z - u * (h * 0.40) + n * 0.001, n, 0.0085, 'laiton', (0.82, 0.62, 0.50))
        y += h
    poutre(b, 'bois', (0, 1.378, 0.02), (0, 1.378, 1.44), 0.150, 0.050, UP, tints(rng, FLOT * 1.02, 0.03), 0.016, rng, 0.8)
    for z in (0.40, 1.10):                                                                         # deux membrures
        for s in (-1, 1):
            poutre(b, 'bois', (s * 0.066, 0.04, z), (s * 0.066, 1.355, z), 0.050, 0.030, X * s, tints(rng, FLOT * 0.92, 0.04), 0.010, rng, 0.8)
    signe(b, 3, 'baleine', (dehors * 0.066, 0.76, 0.75), X * dehors, 0.52, UP, (0.24, 0.42, 0.50), 0.004)
    signe(b, 3, 'rose', (-dehors * 0.066, 0.76, 0.75), X * -dehors, 0.50, UP, (0.24, 0.42, 0.50), 0.004)
    # le poteau du mur et la bitte de l'allée
    poutre(b, 'bois', (0, -0.02, 0.07), (0, 1.40, 0.07), 0.140, 0.130, Z, tints(rng, FLOT * 0.95, 0.04), 0.022, rng, 0.8)
    z = 1.52
    tournage(b, 'bois', [(0.124, -0.02), (0.120, 0.08), (0.107, 0.26), (0.101, 0.80), (0.100, 1.28), (0.104, 1.315), (0.128, 1.335), (0.130, 1.395), (0.118, 1.425), (0.090, 1.462), (0.0, 1.472)], (0, 0, z), UP, 18, tints(rng, FLOT * 1.02, 0.02), rng)
    for yy, h in ((0.36, 0.13), (1.10, 0.19)):
        ligature(b, (0, yy, z), UP, 0.106, h, 0.0125, 0.98)
    sculpture(b, 'hippocampe', 'os', (0, 1.470, z), Z, UP, tint=OS_, triangles=6000, taille=3.50, grain=2.2, creux=0.80)
    # la côte de baleine descend du mur, un filet tendu dessous
    P = Ch.spline(np.array([(0, 2.06, 0.02), (0, 2.03, 0.26), (0, 1.86, 0.62), (0, 1.62, 0.98), (0, 1.46, 1.30), (0, 1.40, 1.42)]), 30)
    os_courbe(b, P, np.interp(np.linspace(0, 1, 30), (0, 0.15, 0.6, 1), (0.066, 0.056, 0.046, 0.028)), rng, 0.72, 11, 0, X, OS_)
    ligature(b, P[25], P[26] - P[24], 0.034, 0.10, 0.011, 0.98)
    q = np.linspace(0, 1, 15)
    haut = np.stack([np.interp(q, np.linspace(0, 1, 30), P[:, k]) for k in range(3)], 1)[1:13]
    bas = haut * (1, 0, 1) + UP * 1.402
    F = bas[:, None] + (haut - bas)[:, None] * np.linspace(0, 1, 6)[None, :, None]
    sheet(b, 'filet', F, (0.62, 0.70, 0.66))
    for i in range(0, 12, 2):
        cord(b, [bas[i], haut[i]], 0.0075, 5, 0.95)
    for i in (2, 5, 8):
        boule(b, 'verre', bas[i] + UP * 0.055, 0.052, (0.52, 0.78, 0.74), 14, 8)
        for ax in (X, Z):
            t = np.linspace(0, 2 * math.pi, 17)
            cord(b, bas[i] + UP * 0.055 + np.stack([np.sin(t) * ax[0], np.cos(t), np.sin(t) * ax[2]], 1) * 0.054, 0.0038, 4, 0.95)


def quai(e):
    """100.3 : flancs de barque, hippocampes d'os, côtes de baleine et filets ; bottes sous filet ; meule dans des côtes, coiffée d'une voile."""
    rng, D = e.rng, FLOT

    def sol(s, x0, x1, z1, rng_):
        plancher(s, x0, x1, 0.0, z1, rng_, PIECES[3]['sol'] * 1.02, 0.24)
        eparpiller(s, 170, x0 + 0.5, x1 - 0.5, 0.5, 3.0, rng_, (0.94, 0.94, 0.88), 0.026)
        for x, z, k in ((-1.9, 2.4, 0.07), (2.1, 2.0, 0.06), (0.9, 2.7, 0.055)):
            coquille(s, (x, 0.020, z), UP, k, None, (0.92, 0.84, 0.76), True)
        etoile(s, (-0.55, 0.026, 2.75), 0.075, 25)
    piece_(e, 3, lampes=(-1.98, 1.98), sol=sol, poteaux=(-4.6, -2.9, -1.3, 1.3, 2.9, 4.4))
    st, foin, sel = e.partie('stalle'), e.partie('foin'), e.partie('sellerie')
    for s in (-1, 1):
        o = Bag()
        stalle_3(o, rng, s)
        if s < 0:
            corde_pendue(o, (-s * 0.115, 1.05, 1.52), rng, 0.78, 0.0135, 0.98, X * -s)
        else:
            cord(o, [(-s * 0.09, 1.20, 1.60), (-s * 0.10, 0.98, 1.655)], 0.010, 6, 0.98)
            bouee(o, (-s * 0.10, 0.74, 1.665), 0.082, 0.20)
        st.merge(o, (s * XS, 0, 0))
    T = (0.92, 0.93, 0.89)
    litiere(foin, rng, T)
    c = np.array((-2.58, 0, 0.52))
    botte(foin, c, 1.58, 0.59, 0.80, rng, T, (-0.33, 0.0, 0.33), 0.98, 0.0125, 0, 210, 6.0, pince=0.085)
    a = np.linspace(-1, 1, 25)                                                                      # le filet jeté dessus, ses flotteurs
    g = np.linspace(-0.68, 0.68, 23)
    P = np.array([[(c[0] + x * 0.62 + 0.03 * math.sin(z * 9), 0.612 - 0.012 * math.sin(x * 7 + z * 5) if abs(z) < 0.41 else 0.60 - (abs(z) - 0.41) * 1.0, c[2] + np.clip(z, -0.422, 0.422) + (0.012 * math.sin(x * 11) if abs(z) > 0.41 else 0)) for z in g] for x in a])
    if np.cross(P[1, 11] - P[0, 11], P[0, 12] - P[0, 11])[1] < 0:
        P = P[::-1]
    filet_jete(foin, P, (0.56, 0.66, 0.62), 0.95, (), rng, (True, True, True, True), 0.0095)
    for i in range(1, 25, 5):
        boule(foin, 'verre', P[i, -1] + (0, 0.0, 0.040), 0.050, (0.52, 0.78, 0.74), 14, 8)
        t = np.linspace(0, 2 * math.pi, 17)
        for ax in (X, Z):
            cord(foin, P[i, -1] + (0, 0.0, 0.040) + np.stack([np.sin(t) * ax[0], np.cos(t), np.sin(t) * ax[2]], 1) * 0.052, 0.0038, 4, 0.95)
    ou = meule(foin, (-4.42, 0, 0.62), 0.58, 0.56, 1.0, rng, T, 28, 11, 210, ((0, 0.10, 0.30, 0.55, 0.78, 0.92, 1.0), (1.08, 1.04, 0.98, 0.82, 0.56, 0.30, 0.05)))
    p, n = ou(rng.uniform(0, 360, 26), rng.uniform(0.02, 0.35, 26))
    bouchon(foin, p, n * 0.7 - UP * 0.5, rng, 0.20, (0.34, 0.42, 0.28), 'herbe', (0, 1), 0.5)
    p, n = ou(42, 0.60)
    fourche(foin, p - n * 0.14 - (0, 0.08, 0), p + unit(n * 0.40 + UP) * 1.05, rng, 3, 0.19, (0.90, 0.88, 0.82), 'os')
    for x, k in ((-0.55, 1.0), (0.42, 1.12)):                                                         # deux filets à foin pendent au mur
        tube(foin, 'forge', [(x, 2.10, 0.02), (x, 2.12, 0.20), (x, 2.05, 0.29)], 0.013, 7, tint=FER_CLAIR)
        filet_a_foin(foin, (x, 2.06, 0.29), rng, k, (0.98, 0.96, 0.88), 0.95)
    # la sellerie : l'auge-barque, une selle sur un tonneau, des aussières
    o = Bag()
    auge_3(o, rng)
    sel.merge(o, (2.68, 0, 0.62))
    o = tonneau(0.27, 0.86, 16, 'bois', D * 0.95, 'corde', rng, True, True)
    M_ = np.array([(0, 1, 0), (1, 0, 0), (0, 0, -1)], float)
    q = Bag()
    q.merge(o, (-0.43, 0, 0), matrix=M_)
    for x in (-0.24, 0.24):                                                                           # son berceau
        for sg in (-1, 1):
            poutre(q, 'bois', (x, -0.02 - 0.20, sg * 0.16), (x * 1.12, -0.66, sg * 0.30), 0.075, 0.065, X, tints(rng, D * 0.9, 0.05), 0.012, rng)
        poutre(q, 'bois', (x, -0.26, -0.26), (x, -0.26, 0.26), 0.070, 0.075, UP, tints(rng, D * 0.9, 0.05), 0.012, rng)
    selle(q, (0, 0.315, 0), 0, rng, cuir=(0.50, 0.40, 0.33), tapis=(0.28, 0.44, 0.54), bord=(0.95, 0.95, 0.92), etriers=('laiton', BRONZE))
    sel.merge(q, (4.12, 0.66, 1.30), 62)
    poutre(sel, 'bois', (1.75, 1.78, 0.075), (4.75, 1.78, 0.075), 0.13, 0.05, Z, D, 0.014, rng, 0.8)
    for x in (2.55, 3.30, 3.85, 4.40):
        tube(sel, 'os', [(x, 1.77, 0.09), (x, 1.76, 0.18), (x, 1.82, 0.225)], (0.018, 0.015, 0.007), 7, tint=OS_)
    for k in range(5):                                                                                # une aussière lovée
        t = np.linspace(0, 2 * math.pi, 33)
        r = 0.185 + 0.012 * (k % 3)
        cord(sel, np.stack([2.55 + np.sin(t) * r, 1.57 + np.cos(t) * r * 1.25 + 0.01 * k, 0.115 + 0.020 * k + 0 * t], 1), 0.0135, 6, 0.98 - 0.04 * (k % 2))
    bride(sel, (3.30, 1.77, 0.16), 1.10, (0.46, 0.38, 0.32), ('laiton', BRONZE), ('laiton', BRONZE))
    collier_de_trait(sel, (3.85, 1.70, 0.10), 1.0, (0.50, 0.42, 0.36), ('bois', D), ('os', OS_), (0.34, 0.50, 0.58))
    bride(sel, (4.40, 1.77, 0.16), 1.04, (0.34, 0.42, 0.48), ('laiton', BRONZE), ('laiton', BRONZE))
    seau(sel, (3.46, 0.45, 1.78), 0.150, 0.28, 'bois', D, ('corde', 0.95), rng, ('verre', (0.36, 0.52, 0.56)), 0.16)
    b = Bag()
    champ_3(b, rng)
    e.partie('meule').merge(b, (XM, 0, 0))
    e.separees = True


def champ_3(b, rng):
    """La meule des grèves : huit côtes de baleine plantées en couronne, une voile rayée nouée par-dessus, lestée de pierres et de flotteurs."""
    T, D = (1.0, 0.98, 0.93), FLOT
    ou = meule(b, (0, 0.02, 0), 1.36, 1.36, 2.40, rng, T, 52, 17, 620, PROFIL, long=0.24)
    N = 8
    for k in range(N):                                                                                  # les côtes, nouées au mât
        a = 2 * math.pi * (k + 0.5) / N
        d = np.array((math.sin(a), 0, math.cos(a)))
        c = Ch.spline(np.array([d * 1.50 - UP * 0.12, d * 1.62 + UP * 0.45, d * 1.55 + UP * 1.15, d * 1.16 + UP * 1.88, d * 0.58 + UP * 2.40, d * 0.05 + UP * 2.66 + np.cross(UP, d) * 0.07]), 34)
        os_courbe(b, c, np.interp(np.linspace(0, 1, 34), (0, 0.12, 0.6, 1), (0.090, 0.082, 0.062, 0.034)), rng, 0.66, 11, 0, d, OS_)
        for q in range(3):
            block(b, 'roc', d * 1.52 + np.cross(UP, d) * (q - 1) * 0.17 + d * (0.10 if q == 1 else 0) + UP * 0.06, (0.20, 0.17, 0.18), tints(rng, (0.76, 0.78, 0.80), 0.08), turn(rng.uniform(0, 360), 6, -5), 0.055, 0.012, rng, 0.8)
    tube(b, 'bois', [(0, 1.9, 0), (0, 3.42, 0)], (0.050, 0.034), 9, tint=D, rng=rng)
    ligature(b, (0, 2.66, 0), UP, 0.085, 0.16, 0.016, 0.98)
    boule(b, 'os', (0, 3.45, 0), 0.055, OS_, 12, 8)
    # la voile, jetée par-dessus les côtes : elle se tend sur chacune, se creuse entre deux, son bord en festons
    m, r = 17, 97
    A, V_ = np.meshgrid(np.linspace(0, 2 * math.pi, r), np.linspace(0, 1, m), indexing='ij')
    creux = np.abs(np.cos(A * N / 2)) ** 1.4                                                              # 1 entre deux côtes, 0 sur elles
    y = 2.800 - (2.800 - (1.50 + 0.20 * creux)) * V_ ** 1.15
    rayon = np.interp(y, (1.15, 1.50, 1.88, 2.15, 2.40, 2.60, 2.72, 2.80), (1.55, 1.41, 1.18, 0.93, 0.63, 0.345, 0.185, 0.100))
    rayon = rayon + 0.066 - 0.105 * creux * np.sin(np.pi * np.clip(V_ * 0.92, 0, 1)) + 0.010 * np.sin(A * 23 + V_ * 9) * V_
    P = np.stack([np.sin(A) * rayon, y, np.cos(A) * rayon], -1)
    P[-1] = P[0]
    cols = [((0.84, 0.82, 0.76), (0.34, 0.47, 0.55))[int(k // 6) % 2] for k in range(r - 1)]
    if np.dot(np.cross(P[0, 8] - P[0, 7], P[1, 7] - P[0, 7]), Z) < 0:
        P, cols = P[::-1], cols[::-1]
    toile(b, P, 'toile', 1.0, rayures=cols)
    cord(b, P[:, -1] + UP * 0.004, 0.017, 7, 0.98)
    for k in range(N):                                                                                    # une corde par feston, un lest au bout
        i = int(round((k + 0.5) * (r - 1) / N)) % (r - 1)
        q = P[i, -1]
        d = unit(q * (1, 0, 1))
        s = d * 1.74 + UP * (0.86 if k % 2 else 0.66)
        cord(b, Ch.spline(np.array([q, (q + s) / 2 + d * 0.03, s]), 9), 0.0125, 6, 0.98)
        anneau(b, 'laiton', q, d, 0.032, 0.007, BRONZE)
        if k % 2:
            boule(b, 'verre', s - UP * 0.10, 0.105, (0.52, 0.78, 0.74), 18, 10)
            t = np.linspace(0, 2 * math.pi, 23)
            for w in (d, np.cross(UP, d), unit(d + np.cross(UP, d)), unit(d - np.cross(UP, d))):
                cord(b, s - UP * 0.10 + np.outer(np.sin(t), w) * 0.109 + np.outer(np.cos(t), UP) * 0.109, 0.0065, 5, 0.95)
            cord(b, s - UP * 0.10 + np.outer(np.sin(t), d) * 0.110 + np.outer(np.cos(t), np.cross(UP, d)) * 0.110, 0.0065, 5, 0.95)
        else:
            block(b, 'roc', s - UP * 0.09, (0.21, 0.17, 0.19), tints(rng, (0.78, 0.80, 0.82), 0.08), turn(rng.uniform(0, 360), 8, -6), 0.055, 0.010, rng, 0.8)
            t = np.linspace(0, 2 * math.pi, 17)
            for w in (d, np.cross(UP, d)):
                cord(b, s - UP * 0.09 + np.outer(np.sin(t), w) * 0.108 + np.outer(np.cos(t), UP) * 0.092, 0.0100, 5, 0.95)
    fanion(b, (0, 3.36, 0), (1, 0, -0.35), 0.95, 0.36, 3, 'baleine', rng, 'laine', (0.36, 0.53, 0.63), (0.92, 0.91, 0.87))
    # au pied : un aviron, une nasse, un panier de coquilles, la fourche d'os
    aviron(b, (-1.52, 0.02, 1.02), (-1.02, 2.20, 0.98), rng, pale=(0.20, 0.32, 0.38))
    p, n = ou(24, 0.34)
    fourche(b, p - n * 0.16 - (0.02, 0.12, 0), p + unit(n * 0.62 + UP * 0.8) * 1.10, rng, 3, 0.21, (0.90, 0.88, 0.82), 'os')
    nasse(b, (0.92, 0.0, 1.74), 0.62, 0.21, rng, 38)
    o = panier(0.19, 0.16, rng, 1.2, True, 1.0)
    for k in range(5):
        a = 2 * math.pi * k / 5
        coquille(o, (0.09 * math.sin(a), 0.150, 0.09 * math.cos(a)), unit((0.4 * math.sin(a), 1, 0.4 * math.cos(a))), 0.070, None, (0.92, 0.84, 0.76), True)
    b.merge(o, (-0.62, 0, 1.92), 20)
    etoile(b, (0.30, 0.012, 1.98), 0.09, 15)


# --- La planche --------------------------------------------------------------------------------------------------------------------------------

CHOIX = {'numero': 100, 'element': "Les stalles de l'écurie et la meule des champs", 'boite': (2.7, 1.4, 1.6), 'choix': {
    1: {'titre': 'Les stalles aux chevaux de bois', 'texte': 'madriers gravés, têtes sculptées, grilles forgées ; meule lestée de pierres, corbeau au mât', 'fait': brumes},
    2: {'titre': 'Les boxes du relais', 'texte': 'panneaux rouges et or, laiton poli, petites bottes ; meule sous chaume, soleil de paille', 'fait': relais},
    3: {'titre': 'Les stalles du quai', 'texte': "flancs de barque, hippocampes d'os, filets ; meule dans des côtes de baleine, sous sa voile", 'fait': quai}}}
DEHORS = ['salle', 'stalle', 'foin', 'sellerie']


def champ(look, half, large, cap, plongee, scene=2, **k):
    return {'scene': scene, 'lentille': 32, 'creux': [-1.5, 1.5, -1.5, 1.5], 'sans': DEHORS, 'glisse': [-XM, 0, 0], 'look': list(look), 'half': half, 'large': large, 'cap': cap, 'plongee': plongee, **k}


def rangs(scene, sorte, race):
    ici = lambda *a, **k: vue(*a, sans=['meule'], **k)
    bete = [[sorte, 0.06, 1.20, 0, race]]
    return [(900, [ici((-0.12, 1.12, 0.85), 1.66, 1.36, -23, 13, betes=bete), ici((1.42, 1.06, 0.9), 1.46, 0.86, 36, 11, betes=bete)]),
            (800, [champ((0.20, 1.55, 0), 2.24, 1.10, 8, 7, scene, gens=[['farmer', 2.12, 0.95, -14, 2, '']]), ici((-0.10, 1.16, 0.85), 1.60, 1.12, -14, 12, betes=bete, nuit=1, clarte=1.9)]),
            (560, [ici((-1.30, 1.42, 1.35), 0.68, 1.0, -38, 9), ici((-2.72, 0.66, 0.6), 0.86, 1.0, -16, 15), champ((0, 2.62, 0), 1.02, 1.0, 30, 6, scene)])]


VUES = {'groupe_haut': 560, 'jeu': {'decor': 'stalle', 'cap': 28, 'plongee': 16}, 'groupe': [('r0_0', 1.2), ('r1_0', 0.9)], 'rangs': rangs(2, 'horse', 1)}
CHOIX['choix'][2]['vues'] = {'rangs': rangs(2, 'courser', 1)}
CHOIX['choix'][3]['vues'] = {'rangs': rangs(3, 'horse', 0)}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
