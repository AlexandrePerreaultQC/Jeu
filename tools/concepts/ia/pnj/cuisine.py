"""Batterie de cuisine volée par les gobelins : couverts, poêle, passoire, râpe, couvercle, louche,
entonnoir, marmite. Les objets tournés sont modelés debout, à l'origine, puis couchés par vers()."""
import math

import numpy as np

from atelier import *
import armures as R
import attirail as X
import habits as H
import marine as S
import teintes as E
from bandit import acier


def vers(axe, haut=(0, 1, 0)):
    """Matrice qui couche un objet tourné : son axe y vers axe, son devant (-z) vers haut."""
    n = L.unit(np.asarray(axe, float))
    u = np.asarray(haut, float)
    u = L.unit(u - n * (u @ n))
    return np.stack([np.cross(n, -u), n, -u], 1)


# --- Couverts : pendus par le manche (à l'origine), la tête vers -y, le creux devant (-z) -----------

def _manche(bag, mat, long, bout, col, epais=0.42):
    L.tube(bag, mat, [(0, 0.003, 0), (0, -0.010, 0), (0, -long * 0.28, -0.002), (0, -long * 0.52, 0.002), (0, -long * 0.63, 0.0)], [bout * 0.55, bout, bout * 0.72, col, col * 1.15], 5, n=7, flat=epais, up=(1.0, 0, 0))


def fourchette(bag, mat, long=0.170, large=0.026, dents=4, arc=0.010):
    _manche(bag, mat, long, 0.0062, 0.0030)
    L.tube(bag, mat, [(0, -long * 0.61, 0), (0, -long * 0.67, -0.001), (0, -long * 0.735, -0.003), (0, -long * 0.77, -0.003)], [0.0030, large * 0.36, large * 0.50, large * 0.48], 6, n=6, flat=0.22, up=(1.0, 0, 0))
    for k in range(dents):
        x = (k / (dents - 1) - 0.5) * large * 0.86
        L.tube(bag, mat, [(x, -long * 0.755, -0.003), (x, -long * 0.83, -arc * 0.75), (x, -long * 0.93, -arc), (x * 0.97, -long, -arc * 0.55)], [0.0024, 0.0021, 0.0017, 0.0005], 4, n=5)


def cuilleron(bag, mat, centre, large, long, creux=0.009, sides=12):
    """Coque ovale, creuse devant (-z), bombée derrière."""
    c = np.asarray(centre, float)
    a = np.arange(sides) / sides * math.tau
    prof = ((0.03, creux * 0.62), (0.52, creux * 0.40), (0.88, -creux * 0.28), (1.0, -creux * 0.42), (1.05, -creux * 0.22), (0.80, creux * 0.62), (0.40, creux * 0.98), (0.03, creux * 1.08))
    P = np.array([[c + (q * large / 2 * math.sin(b) * (1 + 0.10 * math.cos(b)), q * long / 2 * math.cos(b), z) for b in a] for q, z in prof])
    S = np.array([0.0, 0.5, 0.86, 0.98, 1.05, 1.3, 1.7, 2.1]) * (large + long) / 4
    bag.grid(mat, P, S, np.linspace(0, (large + long) * 1.4, sides + 1), closed=True)


def cuillere(bag, mat, long=0.165, large=0.036):
    _manche(bag, mat, long, 0.0062, 0.0030)
    cuilleron(bag, mat, (0, -long * 0.80, -0.002), large, long * 0.38)


def couteau_table(bag, mat, bois, long=0.180, large=0.022):
    """Couteau de cuisine : manche de bois riveté, lame au dos droit."""
    L.tube(bag, bois, [(0, 0.004, 0), (0, -long * 0.10, 0), (0, -long * 0.38, 0)], [0.0072, 0.0092, 0.0074], 6, n=5, flat=0.62, up=(1.0, 0, 0))
    y0, y1 = -long * 0.37, -long
    G = []
    for t in np.linspace(0, 1, 7):
        y = y0 + (y1 - y0) * t
        dos, fil = -large * 0.42 * (1 - max(t - 0.75, 0) / 0.25 * 0.2), large * 0.58 * (1 - max(t - 0.55, 0) ** 1.6 * 4.6)
        fil = max(fil, dos + 0.0008)
        G.append([(dos, y, 0.0014), (dos, y, -0.0014), ((dos + fil) / 2, y, -0.0010), (fil, y, 0.0), ((dos + fil) / 2, y, 0.0010)])
    bag.grid(mat, np.array(G), np.linspace(0, long * 0.63, 7), np.linspace(0, large * 2, 6), closed=True, caps=True)


def louche(bag, mat, long=0.26, r=0.034):
    """Louche pendue par son crochet : bol rond, manche plat."""
    L.tube(bag, mat, [(0, 0.000, 0.004), (0, 0.012, 0.0), (0, 0.004, -0.010), (0, -0.018, -0.010), (0, -long * 0.5, -0.004), (0, -long * 0.86, 0.0)], [0.0030, 0.0036, 0.0040, 0.0056, 0.0046, 0.0050], 6, n=11, flat=0.55, up=(1.0, 0, 0))
    s = L.Kitbag()
    R.tourne(s, mat, [(r * 1.02, 0.0), (r * 1.00, -r * 0.20), (r * 0.82, -r * 0.58), (r * 0.46, -r * 0.88), (0.0, -r)], 14, inner=0.0022)
    H.fusionne(bag, s, (0, -long * 0.90, -r * 0.95), L.turn(0.22, 0, 0))


# --- Pièces tournées (axe y) ------------------------------------------------------------------------

def poele(bag, mat, at, axe, haut, r=0.140, fond=0.036, manche=0.21, sides=36):
    """Poêle vue de dessous : fond bombé vers axe, manche vers haut, anneau au bout. Rend la matrice."""
    s = L.Kitbag()
    R.tourne(s, mat, [(0.0, fond + 0.0020), (r * 0.45, fond + 0.0014), (r * 0.80, fond), (r * 0.88, fond * 0.84), (r * 0.985, 0.002), (r * 1.040, -0.001), (r * 1.036, -0.007)], sides, inner=0.0045)
    end = r + manche
    L.tube(s, mat, [(0, 0.006, -r * 0.90), (0, 0.010, -r * 1.16), (0, 0.017, -(r + manche * 0.55)), (0, 0.013, -end)], [0.0150, 0.0105, 0.0120, 0.0150], 7, n=9, flat=0.48, up=(1.0, 0, 0))
    X.anneau(s, mat, (0, 0.013, -end - 0.012), 0.0125, 0.0036, (0, 1.0, 0), 10, 4)
    for x in (-0.011, 0.011):
        K.dome(s, mat, (x, fond * 0.62, -r * 0.955), (0, 0.6, -0.8), 0.0062, 0.6, 7, 1)
    M_ = vers(axe, haut)
    H.fusionne(bag, s, at, M_)
    return M_


PASSOIRE = ((0.0, 0.116), (0.052, 0.116), (0.056, 0.134), (0.063, 0.134), (0.067, 0.114), (0.108, 0.100), (0.150, 0.072), (0.183, 0.034), (0.196, 0.004), (0.212, -0.001), (0.214, -0.009))


def passoire(bag, mat, bord, at, taille=(1.0, 1.06), sides=40, pente=0.0, anses=True):
    """Passoire retournée : elle coiffe ; son pied fait couronne. Rend la fonction qui place un trou."""
    s = L.Kitbag()
    R.tourne(s, mat, list(PASSOIRE), sides, (0, 0, 0), taille[0], taille[1], 0.0030)
    r = PASSOIRE[-2][0]
    K.closed_tube(s, bord, [(r * taille[0] * math.sin(a), -0.005, -r * taille[1] * math.cos(a)) for a in np.arange(sides) / sides * math.tau], 0.0058, 6, (0, 1.0, 0))
    if anses:
        for x in (-1, 1):
            c = np.array([x * r * taille[0], 0.0, 0.0])
            L.tube(s, bord, [c + (0, 0.004, -0.052), c + (x * 0.034, 0.010, -0.046), c + (x * 0.046, 0.013, 0.0), c + (x * 0.034, 0.010, 0.046), c + (0, 0.004, 0.052)], 0.0066, 6, n=13)
            for z in (-0.052, 0.052):
                K.dome(s, bord, c + (-x * 0.006, 0.010, z), (x, 0.5, 0), 0.0090, 0.4, 7, 1)
    H.fusionne(bag, s, at, L.turn(pente, 0, 0))

    def place(a, u):
        """Point de la passoire : angle a, part u de 0 (bord) à 1 (pied), et sa normale."""
        R_, Y_ = np.array(PASSOIRE).T
        i = np.interp(1 - u, [0, 1], [5, 8])
        q, y = np.interp(i, np.arange(len(R_)), R_), np.interp(i, np.arange(len(Y_)), Y_)
        M_ = L.turn(pente, 0, 0)
        w = np.array([math.sin(a), 0.7, -math.cos(a)])
        return np.asarray(at, float) + M_ @ np.array([q * taille[0] * math.sin(a), y, -q * taille[1] * math.cos(a)]), M_ @ L.unit(w)
    return place


def _profil(prof):
    """Abscisse le long du profil et rayon, comme R.tourne les range."""
    P = np.asarray(prof, float)
    return np.concatenate([[0], np.cumsum(np.hypot(np.diff(P[:, 0]), np.diff(P[:, 1])))]), P[:, 0]


COUVERCLE = ((0.0, 0.094), (0.012, 0.093), (0.019, 0.084), (0.016, 0.072), (0.009, 0.064), (0.011, 0.056), (0.030, 0.053), (0.056, 0.046), (0.062, 0.049), (0.068, 0.045), (0.092, 0.030), (0.108, 0.010), (0.112, 0.001), (0.122, -0.003), (0.122, -0.010))


def couvercle(bag, mat, bouton, at, axe, haut=(0, 1, 0), taille=1.0, sides=28, sx=1.0):
    """Couvercle de marmite à bouton : une épaulière toute trouvée."""
    s = L.Kitbag()
    prof = [(q * taille, y * taille) for q, y in COUVERCLE]
    R.tourne(s, bouton, prof[:6], 10, inner=0.0)
    R.tourne(s, mat, prof[5:], sides, (0, 0, 0), sx, 1.0, 0.0036)
    H.fusionne(bag, s, at, vers(axe, haut))


def rape(bag, mat, dents, bord, field, ys=(-0.045, -0.095, -0.150, -0.205), lift=0.011, center=(0.0, -0.010), rangs=5, par=10, face=(0.35, 5.9)):
    """Râpe roulée en canon d'avant-bras ; ses dents se dressent dehors, sur les angles face."""
    G = H.fut(bag, mat, field, ys, 16, lift, center, 0.0034, 0.0042, bord)
    S = np.linspace(0, len(ys) - 1, rangs + 2)[1:-1]
    a = np.arange(16) / 16 * math.tau
    for k, s in enumerate(S):
        i = min(int(s), len(ys) - 2)
        row = G[i] * (1 - s + i) + G[i + 1] * (s - i)
        c = row.mean(0)
        for j in range(par):
            b = (face[0] + (face[1] - face[0]) * (j + 0.5 * (k % 2) + 0.25) / par) % math.tau
            f = b / math.tau * 16
            m = int(f) % 16
            q = row[m] * (1 - f + int(f)) + row[(m + 1) % 16] * (f - int(f))
            n = L.unit((q - c) * (1, 0, 1))
            L.tube(bag, dents, [q - n * 0.002, q + n * 0.005 + (0, 0.0015, 0), q + n * 0.0095 + (0, 0.0060, 0)], [0.0042, 0.0030, 0.0004], 4, n=3)
    return G


def lanterne_rape(bag, mat, bord, at, large=0.058, haut=0.150, tour=0.4):
    """Râpe carrée pendue par sa poignée, une chandelle dedans : la lumière sort par les trous."""
    s = L.Kitbag()
    d = math.sqrt(2)
    R.tourne(s, mat, [(large * 0.66 * d, -0.030), (large * 0.82 * d, -0.030 - haut * 0.5), (large * d, -0.030 - haut)], 4, inner=0.0, start=math.pi / 4)
    top = [(large * 0.70 * d * math.sin(a), -0.029, -large * 0.70 * d * math.cos(a)) for a in np.arange(4) / 4 * math.tau + math.pi / 4]
    low = [(large * 1.02 * d * math.sin(a), -0.030 - haut, -large * 1.02 * d * math.cos(a)) for a in np.arange(4) / 4 * math.tau + math.pi / 4]
    for loop in (top, low):
        for i in range(4):
            L.tube(s, bord, [loop[i], loop[(i + 1) % 4]], 0.0046, 5, n=2)
    for a, b in zip(top, low):
        L.tube(s, bord, [a, b], 0.0036, 5, n=2)
    R.tourne(s, bord, [(0.0, -0.016), (large * 0.70 * d, -0.030), (large * 0.70 * d, -0.033)], 4, inner=0.0, start=math.pi / 4)
    L.tube(s, bord, [(-large * 0.44, -0.026, 0), (-large * 0.40, 0.002, 0), (0, 0.010, 0), (large * 0.40, 0.002, 0), (large * 0.44, -0.026, 0)], 0.0046, 6, n=11)
    H.fusionne(bag, s, at, L.turn(0, tour, 0))


def marmite(bag, mat, at, r=0.135, high=0.20, sides=26, anses=True, pieds=True, pente=0.0):
    """Petite marmite ventrue, ouverte en haut ; at : le milieu du fond."""
    s = L.Kitbag()
    prof = [(r * 0.86, high), (r * 0.94, high + 0.004), (r * 0.95, high - 0.010), (r * 0.80, high - 0.022), (r * 0.94, high * 0.66), (r, high * 0.42), (r * 0.86, high * 0.14), (r * 0.52, 0.010), (0.0, 0.0)]
    R.tourne(s, mat, prof, sides, inner=0.0050)
    if anses:
        for x in (-1, 1):
            X.anneau(s, mat, (x * r * 0.99, high * 0.70, 0), 0.026, 0.0052, (1.0, 0.0, 0.0), 12, 5)
    if pieds:
        for k in range(3):
            a = k / 3 * math.tau + 0.5
            w = np.array([math.sin(a), 0, -math.cos(a)])
            L.tube(s, mat, [w * r * 0.55 + (0, 0.020, 0), w * r * 0.74 + (0, -0.014, 0), w * r * 0.80 + (0, -0.036, 0)], [0.016, 0.0105, 0.0085], 6, n=4)
    H.fusionne(bag, s, at, L.turn(pente, 0, 0))


# --- Peinture ---------------------------------------------------------------------------------------

def percer(recipe, trous, fond=(9, 8, 8), bord=1.45, creux=0.0008):
    """La même matière, percée : trous(t) rend la distance (m) au bord du trou le plus proche."""
    fond = np.asarray(fond, F)

    def paint(t):
        c, h = recipe(t)
        d = trous(t)
        rim = np.exp(-(((d - 0.0011) / 0.0009) ** 2))
        c = np.minimum(c * (1 + (bord - 1) * rim)[:, None], 250)
        m = L.step(0.0006, -0.0004, d)
        return L.mix(c, fond, m), h + creux * 0.5 * rim - creux * m
    return paint


def trous_passoire(taille=(1.0, 1.06), rayon=0.0052, pas=0.0205, bande=(0.088, 0.285)):
    """Trous d'une passoire tournée : des rangs serrés, deux sur trois, qui dessinent des bandes."""
    S, R_ = _profil(PASSOIRE)
    ring = math.tau * float(np.mean(R_)) * (taille[0] + taille[1]) / 2

    def far(t):
        a = t.V / F(ring)
        k = np.round((t.S - bande[0]) / pas)
        r = np.interp(bande[0] + k * pas, S, R_)
        n = np.maximum(np.round(math.tau * r / (pas * 1.02) / 6) * 6, 6)
        u = (a * n + 0.5 * (k % 2)) % 1 - 0.5
        d = np.hypot(u * math.tau * r / n, t.S - bande[0] - k * pas) - rayon
        out = (t.S < bande[0] - pas * 0.5) | (t.S > bande[1]) | (k % 4 == 3) | (t.G > 2.5)
        return np.where(out, 0.02, d).astype(F)
    return far


def trous_rape(pas=(0.0165, 0.0150), taille=0.0040, bord=0.010):
    """Trous en goutte d'une râpe, en quinconce ; S : de haut en bas, V : en travers (mètres)."""
    def far(t):
        k = np.round(t.S / pas[0])
        u = ((t.V / pas[1] + 0.5 * (k % 2)) % 1 - 0.5) * pas[1]
        v = t.S - k * pas[0]
        d = np.hypot(u * (1.0 + 0.9 * np.clip(v / taille, 0, 1.4)), v * 0.62) - taille
        return np.where(t.G < 1 + bord, 0.02, d).astype(F)
    return far


def rape_lueur(large=0.058, haut=0.150, chaud=(255, 190, 92), vif=(255, 232, 176), tole=(30, 27, 25)):
    """Tôle sombre d'une râpe éclairée du dedans : chaque trou brûle, plus clair vers la flamme."""
    d2 = math.sqrt(2)
    S1 = math.hypot(large * 0.34 * d2, haut)
    ring = math.tau * large * d2 * (0.66 + 0.82 + 1.0) / 3

    def paint(t):
        u = (t.V / F(ring) * 4) % 1 - 0.5                      # -0,5 à 0,5 sur une face
        s = t.S / F(S1)
        n = L.pmap(lambda q: L.fbm(q, 40, 3, 4), t.P)
        c = np.asarray(tole, F) * (1.0 + 0.45 * n)[:, None]
        rows, cols = 7, 4
        k = np.floor(s * rows)
        x = (u + 0.5 * 0.9) / 0.9 * cols + 0.5 * (k % 2) - 0.25
        j = np.floor(x)
        fx, fy = x - j - 0.5, s * rows - k - 0.5
        d = np.hypot(fx * (1.0 + 0.8 * np.clip(fy * 2.2, 0, 1)), fy * 0.86)
        on = L.step(0.33, 0.25, d) * (np.abs(u) < 0.45) * (s > 0.04) * (s < 0.96) * ((x > 0.02) & (x < cols - 0.02))
        near = np.exp(-(((s - 0.60) / 0.34) ** 2) - (u / 0.42) ** 2)
        glow = L.mix(chaud, vif, near)
        c = L.mix(c, np.asarray(chaud, F) * 0.42, np.exp(-((np.maximum(d - 0.28, 0) / 0.13) ** 2)) * near * 0.65)
        return L.mix(c, glow * (0.62 + 0.42 * near)[:, None], on), np.zeros(len(t), F)
    return paint


def fonte(seed=3, gras=0.5, rouille=0.18):
    """Fonte noire culottée : suie mate, reflets de graisse, rouille au bord."""
    def paint(t):
        a = L.pmap(lambda q: L.fbm(q, 14, 4, seed), t.P)
        b = L.pmap(lambda q: L.fbm(q, 70, 3, seed + 1), t.P)
        c = L.mix((20, 19, 21), (62, 60, 62), np.clip(0.38 + 0.55 * a + 0.35 * b, 0, 1))
        c = L.mix(c, (104, 100, 98), L.step(0.18, 0.55, a + 0.5 * b) * gras * 0.55)
        c = L.mix(c, (112, 60, 34), L.step(0.22, 0.55, L.pmap(lambda q: L.fbm(q, 9, 4, seed + 2), t.P) + 0.25 * b) * rouille * 2.2)
        edge = np.where(t.G < 2.5, np.exp(-(((t.G - 1.0) / 0.0035) ** 2)), 0)
        c = L.mix(c, (150, 146, 142), edge * 0.55)
        return c, 0.0006 * b + 0.0004 * a
    return paint


def sourire(recipe, r, tour=0.0, seed=2, craie=(206, 200, 178)):
    """Grimace de gobelin tracée à la craie grasse au fond d'une poêle (fond tourné vers le dehors).
    tour : angle du manche depuis le haut, dans le sens des aiguilles d'une montre."""
    def paint(t):
        c, h = recipe(t)
        ring = float(t.V.max()) + 1e-6
        a, q = t.V / ring * math.tau + F(tour), t.S / F(r)
        x, y = q * np.sin(a), q * np.cos(a)
        n = L.pmap(lambda p: L.fbm(p, 60, 3, seed), t.P)
        n2 = L.pmap(lambda p: L.gnoise(p * 240, seed + 1), t.P)
        d = np.full(len(t), 9.0, F)
        for s in (-1, 1):       # yeux en amande, sourcils
            e = np.hypot((x - s * 0.34) / 0.21, (y - 0.24 - s * (x - s * 0.34) * 0.45) / 0.125) - 1
            d = np.minimum(d, np.abs(e) * 0.14)
            d = np.minimum(d, np.maximum(np.hypot(x - s * 0.32, y - 0.24) - 0.045, 0))
            d = np.minimum(d, np.abs(y - 0.47 - s * (x - s * 0.34) * 0.55) + np.where(np.abs(x - s * 0.34) < 0.23, 0, 9))
        m = -0.30 + 0.50 * x * x
        wide = np.abs(x) < 0.62
        d = np.minimum(d, np.where(wide, np.abs(y - m), 9))
        low = m - 0.21 * np.clip(1 - (x / 0.62) ** 2, 0, 1)
        d = np.minimum(d, np.where(wide, np.abs(y - low), 9))
        zig = np.abs(((x * 5.2) % 1) - 0.5) * 2
        d = np.minimum(d, np.where(wide & (y < m) & (y > low), np.abs(y - (low + (m - low) * zig)) * 0.55, 9))
        on = L.step(0.050, 0.022, d + 0.018 * n) * np.clip(0.78 + 0.55 * n2 + 0.5 * n, 0, 1) * (t.G < 2.5) * (q < 0.94)
        return L.mix(c, craie, on * 0.88), h + 0.0003 * on
    return paint


def carreaux(u, v, pas, clair, sombre, demi=None):
    """Toile à carreaux (vichy) : u, v en mètres, pas : largeur d'une bande."""
    a = L.step(-0.06, 0.06, np.sin(u / pas * math.pi))
    b = L.step(-0.06, 0.06, np.sin(v / pas * math.pi))
    demi = (np.asarray(clair, F) + np.asarray(sombre, F)) / 2 if demi is None else np.asarray(demi, F)
    c = L.mix(clair, demi, np.abs(a - b))
    return L.mix(c, sombre, a * b)


def torchon(clair=(168, 156, 128), sombre=(118, 32, 26), pas=0.0150, seed=4, dirt=0.5, center=(0.0, 0.0), radius=0.16, plan=False):
    """Torchon de lin à carreaux, taché ; plan : sur une nappe (S, V), sinon autour du corps."""
    def paint(t):
        c, h = E.drap(t, clair, tuple(min(q * 1.16, 235) for q in clair), seed, weave=0.0030, dirt=dirt, worn=0.3)
        if plan:
            u, v = t.V, t.S
        else:
            u = np.arctan2(t.P[:, 0] - F(center[0]), -(t.P[:, 2] - F(center[1]))) * radius
            v = t.P[:, 1]
        k = carreaux(u, v, pas, (255, 255, 255), tuple(255 * s / q for s, q in zip(sombre, clair)))
        return c * k / 255, h
    return paint


# --- Armes ------------------------------------------------------------------------------------------

def ciseau():
    """Une moitié de grands ciseaux à tondre : la lame, l'œil du pivot, l'anneau pour les doigts."""
    import base as B
    regime(1.0)
    w = Perso('arme')
    w.put('arme', R.lame_epee('lame', 'metal_lame', 0.036, 0.085, 0.550, tip=0.200, thick=0.0088, fuller=0.0, tris=760, curve=lambda y: -0.010 + 0.030 * ((y - 0.085) / 0.465) ** 1.5,
                              edge=lambda y: float(np.interp((y - 0.085) / 0.465, [0, 0.08, 0.30, 0.70, 1.0], [0.62, 0.92, 1.05, 0.98, 1.0])), notch=[(0.30, 0.0036), (0.39, 0.0050)]))
    b = L.Kitbag()
    for z in (-1, 1):   # l'axe des ciseaux, limé
        K.dome(b, 'metal_laiton', (0.002, 0.130, z * 0.0050), (0, 0, z), 0.0145, 0.42, 12, 2)
    L.tube(b, 'metal_fers', [(-0.004, 0.100, 0), (-0.002, 0.075, 0), (0.0, 0.040, 0), (0.0, -0.050, 0), (0.004, -0.078, 0)], [0.0150, 0.0125, 0.0105, 0.0105, 0.0110], 8, n=9)
    a = np.linspace(0, 9 * math.tau, 74)
    K.rope(b, 'corde', [(0.0142 * math.cos(q), 0.060 - 0.106 * k / 73, 0.0142 * math.sin(q)) for k, q in enumerate(a)], 0.0056, 74, sides=5)
    c = np.array([0.012, -0.122, 0])
    K.closed_tube(b, 'metal_fers', [c + (0.040 * math.sin(q) * (1 + 0.12 * math.cos(q)), 0.046 * math.cos(q), 0) for q in np.arange(18) / 18 * math.tau], [0.0092 + 0.0022 * math.cos(q) for q in np.arange(18) / 18 * math.tau], 7, (0, 0, 1.0))
    for k in range(5):   # chiffon rouge noué à l'anneau
        q = c + (0.036, -0.012, 0)
        d = L.unit(np.array([0.5 + 0.15 * k, -0.9 + 0.2 * k, 0.25 * math.sin(k * 2.1)]))
        K.lame(b, 'etoffe_chiffon', np.array([q, q + d * 0.030, q + d * 0.066 + (0, -0.010, 0.006), q + d * (0.084 + 0.008 * (k % 2)) + (0, -0.026, 0.0)]), np.array([0.006, 0.013, 0.011, 0.004]), np.repeat(np.array([[0, 0, -1.0]]), 4, 0), 0.25, random.Random(k), True)
    w.bag('arme', b, 44)
    return w


# --- L'attirail du tireur ---------------------------------------------------------------------------

def entonnoir(bag, mat, at, r=0.205, cone=0.150, bec=0.095, pente=0.0, roulis=0.0, sides=32, penche=0.0):
    """Entonnoir retourné en chapeau, jonc au bord, anse sur le côté. Rend le haut du bec."""
    s = L.Kitbag()
    h = cone + bec

    def warp(a, q, y):
        return 0.0, 0.0
    R.tourne(s, mat, [(0.0, h - 0.006), (0.0125, h - 0.004), (0.0170, h), (0.0205, h - 0.008), (0.0250, cone + bec * 0.45), (0.0330, cone + 0.004), (0.0500, cone * 0.90), (r * 0.62, cone * 0.42), (r * 0.94, 0.012), (r, 0.004), (r * 1.035, 0.0), (r * 1.035, -0.006)], sides, inner=0.0032, warp=warp)
    for y, q in ((0.004, r * 1.030), (cone * 0.93, 0.0475), (h - 0.004, 0.0195)):
        K.closed_tube(s, mat, [(q * math.sin(a), y, -q * math.cos(a)) for a in np.arange(sides) / sides * math.tau], 0.0044, 5, (0, 1.0, 0))
    X.anneau(s, mat, (r * 0.80 + 0.018, cone * 0.40, 0), 0.026, 0.0046, (0, 0, 1.0), 12, 5)
    M_ = L.turn(pente, 0, roulis)
    H.fusionne(bag, s, at, M_)
    return np.asarray(at, float) + M_ @ np.array([0, h, 0]), M_


def moule(bag, mat, at, axe, haut=(0, 1, 0), r=0.100, high=0.060, cannelures=8, taille=1.0):
    """Moule à gâteau cannelé, vu de dessous."""
    s = L.Kitbag()

    def warp(a, q, y):
        k = math.sin(math.pi * min(max((q - 0.020) / (r - 0.020), 0.0), 1.0)) ** 0.6 if 0.020 < q < r else 0.0
        return 0.0095 * k * math.cos(cannelures * a), 0.0
    R.tourne(s, mat, [(0.0, high * 0.72), (0.017, high * 0.74), (0.028, high * 0.98), (0.046, high), (0.068, high * 0.84), (0.088, high * 0.42), (r, 0.004), (r * 1.08, 0.0), (r * 1.08, -0.006)], cannelures * 4, inner=0.0030, warp=warp)
    H.fusionne(bag, s, at, vers(axe, haut), taille)


def bat_fourchette(bag, metal, bois, plume, at, way, face, long=0.62, seed=1, tete=0.200, large=0.034):
    """Flèche de gobelin : une fourchette liée au bout d'une baguette. at : le talon ; way : la pointe."""
    rnd = random.Random(seed)
    w = L.unit(np.asarray(way, float))
    n = np.asarray(face, float)
    n = L.unit(n - w * (n @ w))
    o = np.asarray(at, float)
    top = o + w * (long - tete * 0.62)
    L.tube(bag, bois, [o, o + w * long * 0.4 + n * 0.003, top + w * 0.03], [0.0062, 0.0056, 0.0060], 6, n=4)
    s = L.Kitbag()
    fourchette(s, metal, tete, large)
    H.fusionne(bag, s, top - w * 0.02 + n * 0.007, X.repere(n, -w))
    for k in range(3):
        c = top + w * (0.004 + 0.012 * k)
        K.closed_tube(bag, 'corde', [c + (n * math.cos(a) + np.cross(w, n) * math.sin(a)) * 0.0105 for a in np.arange(8) / 8 * math.tau], 0.0034, 4, w)
    if plume:
        for k in range(3):
            a = k / 3 * math.tau + 0.4
            d = n * math.cos(a) + np.cross(w, n) * math.sin(a)
            K.leaf(bag, plume, o + w * 0.015, w + d * 0.18, np.cross(w, d), 0.090, 0.024, 0.05, rnd, 0.02)


def bouteilles(bag, metal, verre, v, avance=0.010, r=0.0470):
    """Lunettes : deux culs de bouteille sertis de cuivre devant les yeux d'une Tete."""
    x, y, f, re = v.oeil
    marks = []
    for s in (-1, 1):
        c = np.asarray(v.at(s * (x + 0.004), y + 0.004, f + re * 0.95), float)
        axe = L.unit(np.array([s * 0.24, 0.04, -1.0]))
        M_ = vers(axe, (0, 1, 0))
        k = L.Kitbag()
        R.tourne(k, metal, [(r * 0.90, avance + 0.0150), (r * 0.97, avance + 0.0190), (r * 1.06, avance + 0.0160), (r * 1.08, avance), (r * 1.14, avance * 0.5 - 0.004), (r * 1.17, -0.022), (r * 1.06, -0.034)], 24, inner=0.0040)
        H.fusionne(bag, k, c, M_)
        a = np.arange(24) / 24 * math.tau
        q = (0.02, 0.30, 0.58, 0.82, 1.0)
        P = np.array([[c + M_ @ np.array([r * 0.97 * u * math.sin(b), avance + 0.0150 + 0.0130 * (1 - u * u), -r * 0.97 * u * math.cos(b)]) for b in a] for u in q])
        bag.grid(verre, P, np.array(q), np.arange(25) / 24, closed=True)
        for b in np.arange(4) / 4 * math.tau + 0.5:
            K.dome(bag, metal, c + M_ @ np.array([r * 1.115 * math.sin(b), avance * 0.5, -r * 1.115 * math.cos(b)]), M_ @ np.array([math.sin(b) * 0.6, 1.0, -math.cos(b) * 0.6]), 0.0055, 0.6, 6, 1)
        marks.append((c, M_))
    a, b = marks
    p0, p1 = a[0] + a[1] @ np.array([r * 1.10, avance * 0.6, 0]), b[0] + b[1] @ np.array([-r * 1.10, avance * 0.6, 0])
    if p0[0] > p1[0]:
        p0, p1 = p1, p0
    L.tube(bag, metal, [p0 + (-0.012, 0, 0.004), p0 + (0.004, 0.012, -0.006), (p0 + p1) / 2 + (0, 0.020, -0.010), p1 + (-0.004, 0.012, -0.006), p1 + (0.012, 0, 0.004)], 0.0070, 6, n=9)
    return marks


def botte(step=0.0032, large=1.0):
    """Vieille botte éculée, coordonnées prises du genou : tige plissée, semelle clouée. Rend le volume."""
    f = L.Field(L.ticks(-0.092, 0.092, step * STEP), L.ticks(-0.420, -0.030, step * STEP), L.ticks(-0.260, 0.108, step * STEP))
    f.path([(0, -0.052, 0.004), (0, -0.120, 0.002), (0, -0.230, 0.006), (0, -0.330, 0.012)], [0.071, 0.066, 0.057, 0.052], 0.02, 18)
    f.path([(0, -0.330, 0.018), (0, -0.362, 0.030), (0, -0.372, -0.030), (0, -0.374, -0.110), (0, -0.372, -0.178)], [0.050, 0.050, 0.047, 0.045 * large, 0.040 * large], 0.030, 26)
    f.ell((0, -0.360, -0.180), (0.054 * large, 0.038, 0.052), 0.03)
    f.path([(0, -0.020, 0.004), (0, -0.090, 0.004)], [0.063, 0.052], 0.004, 8, 'cut')
    f.path([(-0.030, -0.050, -0.066), (0, -0.058, -0.074), (0.030, -0.050, -0.066)], [0.014, 0.018, 0.014], 0.010, 8, 'cut')

    def plis(p, n):
        y, a = p[:, 1], np.arctan2(p[:, 0], -p[:, 2])
        k = np.sin(y * 118 + 1.3 * np.sin(a * 2 + 1) + 0.8 * np.sin(a * 5))
        ankle = np.exp(-((y + 0.300) / 0.040) ** 2) + 0.55 * np.exp(-((y + 0.180) / 0.070) ** 2)
        sole = L.step(-0.388, -0.394, y)
        return (0.0058 * k * ankle * (1 - sole) + 0.0062 * sole + 0.0018 * L.fbm(p, 26, 3, 5)).astype(F)
    f.push(plis, None, None, 0.02)
    f.shape(lambda X, Y, Z: F(-0.4115) - Y, (-0.2, -0.43, -0.4), (0.2, -0.36, 0.2), 0.003, 'keep')
    f.box((0, -0.404, -0.036), (0.060, 0.010, 0.016), 0.003, 0.004, None, 'cut')                        # cambrure devant le talon
    return f


# --- Peinture du tireur -----------------------------------------------------------------------------

def pieces(p, pas=(0.080, 0.074), seed=3, radius=0.19, center=(0.0, 0.0)):
    """Patchwork autour du corps : clé de la pièce (0 à 1), distance à la couture, place dans la pièce."""
    p = np.asarray(p, F)
    u = np.arctan2(p[:, 0] - F(center[0]), -(p[:, 2] - F(center[1]))) * F(radius)
    v = p[:, 1] + F(0.006) * np.sin(u * 30)
    j = np.floor(v / pas[1])
    w = u / pas[0] + 0.5 * (j % 2) + 0.25 * np.sin(j * 12.9 + seed)
    i = np.floor(w)
    x, y = (w - i) * pas[0], v - j * pas[1]
    d = np.minimum(np.minimum(x, pas[0] - x), np.minimum(y, pas[1] - y))
    key = np.modf(np.abs(np.sin(i * 127.1 + j * 311.7 + seed * 17.0) * 43758.5453))[0]
    return key.astype(F), d.astype(F), x.astype(F), y.astype(F)


def bourre(pas=(0.080, 0.074), seed=3, radius=0.19, center=(0.0, 0.0), haut=0.0068, plis=None):
    """Relief assorti à rapiece() : chaque pièce est bombée, la couture en creux."""
    def relief(q, n):
        _, d, _, _ = pieces(q, pas, seed, radius, center)
        h = haut * np.sqrt(np.clip(d / 0.026, 0, 1)) - 0.0020 * np.exp(-(d / 0.0030) ** 2)
        return (h + (plis(q, n) if plis else 0)).astype(F)
    return relief


ETOFFES = (   # (clair, sombre, motif) : motif 0 uni, 1 carreaux, 2 rayures
    ((140, 128, 102), (88, 26, 22), 1), ((98, 70, 32), (78, 54, 26), 0), ((124, 120, 108), (28, 38, 62), 1), ((50, 54, 36), (38, 42, 28), 0),
    ((118, 110, 92), (60, 47, 35), 2), ((72, 25, 26), (56, 18, 21), 0), ((80, 67, 53), (52, 43, 36), 2))


def rapiece(pas=(0.080, 0.074), seed=3, radius=0.19, center=(0.0, 0.0), dirt=0.55, fil=(176, 160, 124)):
    """Peinture du patchwork : étoffes de toutes sortes, coutures sombres, gros points clairs."""
    def paint(t):
        key, d, x, y = pieces(t.P, pas, seed, radius, center)
        base, h = E.drap(t, (150, 150, 150), (178, 178, 178), seed, weave=0.0030, dirt=dirt, worn=0.35)
        kind = np.minimum((key * len(ETOFFES)).astype(int), len(ETOFFES) - 1)
        c = np.zeros((len(t), 3), F)
        for k, (clair, sombre, motif) in enumerate(ETOFFES):
            m = kind == k
            if not m.any():
                continue
            if motif == 1:
                q = carreaux(x[m], y[m], 0.0160, clair, sombre)
            elif motif == 2:
                s = 0.5 + 0.5 * np.sin(x[m] * math.tau / 0.0135)
                q = L.mix(sombre, clair, L.step(0.35, 0.60, s))
            else:
                q = np.broadcast_to(np.asarray(clair, F), (int(m.sum()), 3))
            c[m] = q
        c = c * base / 164
        c = c * (1 - 0.62 * np.exp(-(d / 0.0024) ** 2))[:, None]
        along = np.where(np.minimum(x, pas[0] - x) < np.minimum(y, pas[1] - y), y, x)
        stitch = np.exp(-(((d - 0.0062) / 0.0013) ** 2)) * (np.sin(along * math.tau / 0.0125) > -0.1)
        c = L.mix(c, fil, stitch * 0.85)
        return c, h + 0.0006 * stitch
    return paint


def loupe(iris=(206, 150, 30), verre=(58, 104, 66), fente=0.30):
    """Cul de bouteille : l'œil énorme derrière, déformé, cerné de verre vert à ronds épais."""
    iris, verre = np.asarray(iris, F), np.asarray(verre, F)

    def paint(t):
        a, th = np.clip(t.S, 0, 1), t.V * math.tau
        x, y = a * np.sin(th), a * np.cos(th)
        fib = L.gnoise(np.stack([np.cos(th) * 9, np.sin(th) * 9, a * 4], 1).astype(F), 5)
        c = L.mix(verre * 1.15, verre * 0.42, L.step(0.62, 1.0, a))
        c = c * (1 + 0.20 * np.sin(a * 44) * L.step(0.55, 0.70, a))[:, None]
        ir = L.mix(iris * 1.16, iris * 0.46, L.step(0.10, 0.60, a + 0.05 * fib)) * (0.90 + 0.32 * fib)[:, None]
        c = L.mix(c, ir, L.step(0.63, 0.59, a))
        c = L.mix(c, (30, 18, 6), np.exp(-(((a - 0.60) / 0.040) ** 2)) * 0.85)
        c = L.mix(c, (5, 4, 4), L.step(1.08, 0.92, np.hypot(x / (0.46 * fente), y / 0.47)))
        arc = L.step(0.075, 0.030, np.abs(a - 0.78)) * L.step(0.50, 0.20, np.abs(th - 5.6))
        c = L.mix(c, (232, 240, 222), np.clip(L.step(0.110, 0.070, np.hypot(x + 0.30, y - 0.34)) + 0.60 * arc, 0, 1) * 0.92)
        return c, np.zeros(len(t), F)
    return paint


def arc_ressort():
    """Arc de deux ressorts de charrette : lames empilées, colliers de fer, poignée de rouleau à
    pâtisserie. Les bouts tombent où le jeu attache sa corde : (0, ±0.75, 0.30)."""
    regime(1.0)
    w = Perso('arme')
    b = L.Kitbag()
    dos = lambda y: 0.30 * (abs(y) / 0.75) ** 1.7
    for s in (-1, 1):
        for long, lift, large, epais in ((0.75, 0.0, 0.0215, 0.30), (0.52, 0.0125, 0.0225, 0.27), (0.34, 0.0240, 0.0232, 0.26)):
            ys = np.linspace(0.02, long, 9 if long > 0.6 else 6)
            P = [(0, s * y, dos(y) - lift * (1 - 0.15 * y)) for y in ys]
            r = [large * (1 - 0.42 * (y / 0.75) ** 2) for y in ys]
            if long < 0.6:
                r[-1] *= 0.55
            L.tube(b, 'metal_ressort', P, r, 4 if long < 0.6 else 6, n=26 if long > 0.6 else 13, flat=epais, up=(1.0, 0, 0))
        for y, r in ((0.135, 0.030), (0.330, 0.0262), (0.500, 0.0215)):              # colliers
            c = np.array([0, s * y, dos(y) - 0.0145])
            t = L.unit(np.array([0, s, 0.30 * 1.7 / 0.75 * (y / 0.75) ** 0.7]))
            n = np.cross((1.0, 0, 0), t)
            K.closed_tube(b, 'metal_fers', [c + np.array([1.0, 0, 0]) * r * 1.02 * math.cos(a) + n * 0.0245 * math.sin(a) for a in np.arange(12) / 12 * math.tau], 0.0062, 5, t)
            K.dome(b, 'metal_fers', c + (r * 1.05, 0, 0), (1.0, 0, 0), 0.0085, 0.6, 6, 1)
        X.anneau(b, 'metal_fers', (0, s * 0.748, 0.298), 0.0130, 0.0040, (1.0, 0, 0), 10, 5)       # l'œil où passe la corde
    L.tube(b, 'bois_manche', [(0, -0.105, -0.004), (0, -0.090, -0.004), (0, 0.0, -0.004), (0, 0.090, -0.004), (0, 0.105, -0.004)], [0.0170, 0.0235, 0.0250, 0.0235, 0.0170], 10, n=0)
    a = np.linspace(0, 6 * math.tau, 54)
    K.rope(b, 'corde', [(0.0262 * math.cos(q), 0.036 - 0.078 * k / 53, -0.004 + 0.0262 * math.sin(q)) for k, q in enumerate(a)], 0.0056, 54, sides=5)
    s_ = L.Kitbag()                                                                                # une fourchette en baïonnette, une cuiller qui pend
    fourchette(s_, 'metal_couvert', 0.205, 0.036)
    H.fusionne(b, s_, (0.0, 0.158, dos(0.158) - 0.046), X.repere((0, 0.30, -1.0), (0, -1.0, -0.30)))
    s_ = L.Kitbag()
    cuillere(s_, 'metal_couvert', 0.120, 0.030)
    H.fusionne(b, s_, (0.0, -0.500, dos(0.5) - 0.045), X.repere((0.3, 0, -1.0)))
    for k in range(4):                                                                              # chiffon rouge
        q = np.array([0.004, -0.500, dos(0.5) - 0.030])
        d = L.unit(np.array([-0.45 + 0.22 * k, -0.85, -0.10 + 0.14 * (k % 2)]))
        K.lame(b, 'etoffe_chiffon', np.array([q, q + d * 0.034, q + d * 0.074 + (0, -0.010, 0.004), q + d * (0.092 + 0.010 * (k % 2)) + (0, -0.030, 0.0)]), np.array([0.006, 0.013, 0.012, 0.004]), np.repeat(np.array([[0, 0, -1.0]]), 4, 0), 0.25, random.Random(k), True)
    w.bag('arme', b, 40)
    b = L.Kitbag()
    bat_fourchette(b, 'metal_couvert', 'bois_manche', None, (0, -0.45, 0), (0, 1, 0), (0, 0, -1.0), 0.93, 3, 0.215, 0.040)
    for k in range(3):                                                                              # empennage de chiffon
        a = k / 3 * math.tau
        d = np.array([math.cos(a), 0, math.sin(a)])
        K.lame(b, 'etoffe_chiffon', np.array([(0, -0.430, 0), d * 0.022 + (0, -0.420, 0), d * 0.030 + (0, -0.375, 0), d * 0.004 + (0, -0.320, 0)]), np.array([0.004, 0.010, 0.010, 0.003]), np.repeat(np.cross(d, (0, 1.0, 0))[None], 4, 0), 0.1, random.Random(k), True)
    w.bag('fleche', b, 40)
    return w


# --- Le trésor du roi Casserole ---------------------------------------------------------------------

def cuivre_noirci(seed=4, verdigris=0.42, suie=0.62):
    """Cuivre de cuisine jamais récuré : brun, vert dans les creux, léché par la fumée."""
    base = S.cuivre(seed, verdigris, 0.75, 0.9, low=(42, 21, 14), high=(156, 86, 54), green=(50, 92, 82))

    def paint(t):
        c, h = base(t)
        n = L.pmap(lambda p: L.fbm(p, 12, 4, seed + 5), t.P)
        m = L.pmap(lambda p: L.fbm(p, 46, 3, seed + 6), t.P)
        k = np.clip(L.step(-0.05, 0.55, n + 0.40 * m - 0.22 * t.U) * suie, 0, 1)
        return L.mix(c, (32, 21, 17), k), h
    return paint


def chaudron(bag, mat, rangs, sx=1.0, sz=1.0, n=36, inner=0.006):
    """Ventre de chaudron dont l'axe suit le dos : rangs, liste de (rayon, hauteur, z de l'axe) du
    haut vers le bas ; seules les lèvres ont un dedans. Rend la nappe du dehors et ses normales."""
    a = np.arange(n) / n * math.tau
    P = np.array([[(r * sx * math.sin(b), y, z - r * sz * math.cos(b)) for b in a] for r, y, z in rangs])
    N_ = L.unit(np.cross(np.roll(P, -1, 1) - np.roll(P, 1, 1), np.gradient(P, axis=0)))
    S_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, 0], axis=0), axis=1))])
    I = P - N_ * inner
    rows = np.concatenate([I[[2, 0]], P, I[[-1, -3]]])
    s = np.concatenate([[-2 * inner, -inner], S_, [S_[-1] + inner, S_[-1] + 2 * inner]])
    d = np.concatenate([[3.0, 3.0], 1 + np.minimum(S_, S_[-1] - S_), [3.0, 3.0]])
    ring = math.tau * float(np.mean([q[0] for q in rangs])) * (sx + sz) / 2
    bag.grid(mat, rows, s, np.linspace(0, ring, n + 1), closed=True, grads=np.repeat(d, n))
    return P, N_


def bouilloire(bag, mat, bois, at, axe, haut, taille=1.0, sides=18):
    """Bouilloire ventrue : couvercle à bouton, bec recourbé vers haut, anse rabattue."""
    s = L.Kitbag()
    R.tourne(s, bois, [(0.0, 0.124), (0.008, 0.123), (0.0115, 0.115), (0.008, 0.106)], 8, inner=0.0)
    R.tourne(s, mat, [(0.006, 0.108), (0.012, 0.102), (0.034, 0.096), (0.046, 0.088), (0.047, 0.082), (0.052, 0.080), (0.074, 0.066), (0.090, 0.042), (0.094, 0.016), (0.088, -0.008), (0.093, -0.014), (0.091, -0.021)], sides, inner=0.0)
    L.tube(s, mat, [(0, 0.010, -0.080), (0, 0.020, -0.112), (0, 0.050, -0.134), (0, 0.082, -0.150), (0, 0.092, -0.168)], [0.0240, 0.0175, 0.0128, 0.0100, 0.0118], 8, n=9)
    for x in (-1, 1):
        K.dome(s, mat, (x * 0.070, 0.066, 0.0), (x, 0.9, 0), 0.0105, 0.6, 7, 1)
        L.tube(s, mat, [(x * 0.072, 0.066, 0), (x * 0.088, 0.086, 0.020), (x * 0.072, 0.104, 0.052), (x * 0.046, 0.112, 0.070)], 0.0045, 5, n=7)
    L.tube(s, bois, [(-0.046, 0.112, 0.070), (0, 0.118, 0.080), (0.046, 0.112, 0.070)], [0.0085, 0.0110, 0.0085], 7, n=5)
    H.fusionne(bag, s, at, vers(axe, haut), taille)


def saucisses(bag, mat, ficelle, pts, n=8, r=0.0165, sag=0.0, seed=3):
    """Chapelet de saucisses le long d'une ligne, serré de ficelle entre chacune."""
    rnd = random.Random(seed)
    P = K.resample(L.spline(np.asarray(pts, float), 80), n * 6 + 1)
    for k in range(n):
        q = P[k * 6:k * 6 + 7].copy()
        q[:, 1] -= sag * np.sin(np.linspace(0, math.pi, 7))
        g = r * rnd.uniform(0.92, 1.12)
        L.tube(bag, mat, q, [g * 0.20, g * 0.80, g, g * 1.02, g, g * 0.80, g * 0.20], 8)
        if k:
            w = L.unit(P[k * 6 + 1] - P[k * 6 - 1])
            u = L.unit(np.cross(w, (0.31, 0.2, 0.93)))
            z = np.cross(w, u)
            K.closed_tube(bag, ficelle, [P[k * 6] + (u * math.cos(a) + z * math.sin(a)) * r * 0.36 for a in np.arange(6) / 6 * math.tau], 0.0030, 4, w)


def tresse_ail(bag, gousse, tige, top, out, n=6, r=0.0235, seed=5):
    """Tresse d'ail pendue : têtes en quinconce, fanes nattées."""
    rnd = random.Random(seed)
    o, out = np.asarray(top, float), L.unit(np.asarray(out, float))
    side = np.cross((0, 1.0, 0), out)
    for ph in (0.0, 2.1, 4.2):
        t = np.linspace(0, 1, 13)
        L.tube(bag, tige, [o + (0, 0.030 - 0.030 * n * q, 0) + side * 0.0060 * math.cos(q * 17 + ph) + out * (0.010 + 0.0045 * math.sin(q * 34 + ph)) for q in t], 0.0046, 4)
    for k in range(n):
        s = -1 if k % 2 else 1
        ln = r * rnd.uniform(0.86, 1.10)
        ax = L.unit(np.array([0, 0.75, 0]) + side * -s * 0.75 - out * 0.35)
        c = o + (0, -0.012 - 0.030 * k, 0) + side * s * 0.0165 + out * 0.0150
        g = L.Kitbag()
        ph = rnd.uniform(0, 6)
        R.tourne(g, gousse, [(0.0022, 1.75 * ln), (0.0030, 1.32 * ln), (0.36 * ln, 0.86 * ln), (0.86 * ln, 0.30 * ln), (ln, -0.22 * ln), (0.76 * ln, -0.66 * ln), (0.0, -0.84 * ln)], 12, inner=0.0, warp=lambda a, q, y: (0.085 * q * math.cos(6 * a + ph) if y < ln else 0.0, 0.0))
        H.fusionne(bag, g, c, vers(ax, out))


def hachoir(bag, metal, bois, long=0.215):
    """Couperet pendu par son manche : lame carrée, trou au coin, tranchant ébréché."""
    L.tube(bag, bois, [(0, 0.004, 0), (0, -0.030, 0), (0, -0.082, 0)], [0.0090, 0.0120, 0.0090], 7, n=5, flat=0.70, up=(1.0, 0, 0))
    G = []
    for t in np.linspace(0, 1, 6):
        y = -0.078 - (long - 0.078) * t
        dos, fil = -0.018 - 0.004 * t, 0.068 + 0.006 * math.sin(t * 9) - 0.030 * max(0.12 - t, 0) / 0.12
        G.append([(dos, y, 0.0026), (dos, y, -0.0026), (fil * 0.55, y, -0.0022), (fil, y, 0.0), (fil * 0.55, y, 0.0022)])
    bag.grid(metal, np.array(G), np.linspace(0, long - 0.078, 6), np.linspace(0, 0.2, 6), closed=True, caps=True)
    X.anneau(bag, metal, (0.036, -0.100, -0.001), 0.0085, 0.0022, (0, 0, 1.0), 10, 4)


def couronne_lustre(bag, laiton, cuivre, couvert, verre, cire, meche, flamme, at, pente=0.06, sx=0.97, sz=1.04, haut=1.28, bras=(-0.50, 0.50, -1.30, 1.30, -2.48, 2.48), piques=(0.0, -0.92, 0.92, -1.90, 1.90, math.pi)):
    """Couronne du roi : un lustre d'auberge retourné sur la tête, un moule à gelée en guise de
    tiare, une fourchette entre deux chandelles. Rend les flammes (points du modèle)."""
    s = L.Kitbag()
    R.tourne(s, laiton, [(0.176, 0.050), (0.187, 0.053), (0.194, 0.045), (0.189, 0.036), (0.192, 0.014), (0.203, 0.008), (0.205, -0.004), (0.196, -0.012), (0.182, -0.012)], 36, sx=sx, sz=sz, inner=0.0)
    creux = lambda a, q, y: ((0.0085 if 0.06 < q < 0.165 else 0.0) * math.cos(9 * a), 0.0)
    R.tourne(s, cuivre, [(q, y * haut) for q, y in ((0.0, 0.196), (0.016, 0.194), (0.030, 0.182), (0.050, 0.176), (0.062, 0.160), (0.066, 0.132), (0.092, 0.122), (0.108, 0.106), (0.112, 0.078), (0.146, 0.064), (0.162, 0.046), (0.172, 0.026), (0.176, 0.010))], 36, sx=sx, sz=sz, inner=0.0, warp=creux)
    for k in range(9):                                                    # tourelles du moule
        a = math.tau * (k + 0.5) / 9
        c = np.array([0.130 * sx * math.sin(a), 0.066 * haut, -0.130 * sz * math.cos(a)])
        R.tourne(s, cuivre, [(0.0, 0.066), (0.012, 0.062), (0.0195, 0.048), (0.0220, 0.026), (0.0230, 0.0)], 8, c, inner=0.0)
    lumieres = []
    for k, a in enumerate(bras):                                          # bras, bobèches et chandelles
        w = np.array([sx * math.sin(a), 0, -sz * math.cos(a)])
        z = L.unit(np.cross(w, (0, 1.0, 0)))
        L.tube(s, laiton, [w * 0.188 + (0, 0.022, 0), w * 0.214 + (0, 0.004, 0), w * 0.246 + (0, -0.004, 0), w * 0.274 + (0, 0.012, 0), w * 0.280 + (0, 0.036, 0)], [0.0080, 0.0066, 0.0062, 0.0062, 0.0074], 6, n=10)
        L.tube(s, laiton, [w * 0.236 + (0, -0.002, 0), w * 0.232 + (0, 0.020, 0), w * 0.246 + (0, 0.026, 0), w * 0.250 + (0, 0.014, 0)], [0.0044, 0.0040, 0.0034, 0.0020], 5, n=7)
        cup = w * 0.280 + (0, 0.040, 0)
        R.tourne(s, laiton, [(0.0265, 0.010), (0.0285, 0.008), (0.0225, 0.001), (0.0090, -0.005), (0.0, -0.007)], 12, cup, inner=0.0022)
        high = 0.050 + 0.022 * ((k * 5) % 3)
        lumieres.append(X.bougie(s, cire, meche, flamme, cup + (0, 0.004, 0), 0.0135, high, k + 2, size=1.75))
        for j, (r, y) in enumerate(((0.262, 0.000), (0.216, -0.002))):      # pendeloques
            q = w * r + (0, y, 0)
            L.tube(s, verre, [q, q + (0, -0.010, 0), q + (0, -0.026, 0), q + (0, -0.040 + 0.008 * j, 0)], [0.0014, 0.0042, 0.0068, 0.0008], 5)
    for k, b in enumerate(piques):                                        # fourchettes, dents en l'air
        w = np.array([sx * math.sin(b), 0, -sz * math.cos(b)])
        f = L.Kitbag()
        fourchette(f, couvert, 0.262 if k == 0 else 0.222, 0.050 if k == 0 else 0.042)
        H.fusionne(s, f, w * 0.202 + (0, -0.020, 0), X.repere(w, -L.unit(w * 0.17 + (0, 1.0, 0))))
        K.dome(s, cuivre, w * 0.197 + (0, 0.022, 0), w, 0.0105, 0.6, 8)
    M_ = L.turn(pente, 0, 0)
    H.fusionne(bag, s, at, M_)
    return [np.asarray(at, float) + M_ @ q for q in lumieres]


def trous_bassinoire(centre, r=0.150):
    """Rosace percée d'une bassinoire, vue de face (x, y) : distance (m) au trou le plus proche."""
    rangs = ((0.0, 1, 0.0105, 0.0105), (0.034, 6, 0.0095, 0.0130), (0.064, 12, 0.0062, 0.0150), (0.092, 18, 0.0062, 0.0080), (0.112, 24, 0.0042, 0.0062))

    def far(p):
        x, y = p[:, 0] - F(centre[0]), p[:, 1] - F(centre[1])
        q, a = np.hypot(x, y) * F(0.150 / r), np.arctan2(x, y)
        d = np.full(len(p), 0.05, F)
        for k, (at, n, large, long) in enumerate(rangs):
            u = ((a / F(math.tau) * n + 0.5 * (k % 2)) % 1 - 0.5) * F(math.tau) * max(at, 1e-3) / n if n > 1 else a * 0
            v = q - F(at)
            d = np.minimum(d, (np.hypot(u / F(large), v / F(long)) - 1) * F(min(large, long)))
        return d
    return far


def tole_braise(trous, seed=3, tole=(44, 25, 17), chaud=(250, 122, 34), vif=(255, 206, 116)):
    """Tôle de cuivre noircie percée au-dessus d'un feu : braise dans les trous, halo sur leur bord."""
    def paint(t):
        d = trous(t.P)
        n = L.pmap(lambda q: L.fbm(q, 22, 3, seed), t.P)
        m = L.pmap(lambda q: L.fbm(q, 70, 3, seed + 1), t.P)
        c = np.asarray(tole, F) * (1.0 + 0.5 * m)[:, None]
        feu = L.mix(chaud, vif, np.clip(0.45 + 1.1 * n, 0, 1))
        c = L.mix(c, np.asarray(chaud, F) * 0.45, np.exp(-((np.maximum(d, 0) / 0.0042) ** 2)) * np.clip(0.75 + 0.8 * n, 0, 1))
        return L.mix(c, feu * (0.86 + 0.3 * n)[:, None], L.step(0.0006, -0.0008, d)), 0.0008 * np.exp(-(((d - 0.0014) / 0.0012) ** 2))
    return paint


def bassinoire():
    """Masse du roi : une bassinoire pleine de braises, hérissée de pointes, au bout d'un manche de
    pelle à four."""
    regime(1.0)
    w = Perso('arme')
    b = L.Kitbag()
    c, r = np.array([0, 0.852, 0.0]), 0.150
    for z in (-1, 1):
        s, bord_ = L.Kitbag(), L.Kitbag()
        R.tourne(s, 'lueur_bassinoire', [(0.0, 0.058), (0.040, 0.056), (0.078, 0.048), (0.108, 0.036), (0.128, 0.024)], 32, inner=0.0)
        R.tourne(bord_, 'metal_cuivre', [(0.127, 0.0255), (0.131, 0.0265), (0.140, 0.018), (0.148, 0.008), (0.152, 0.000)], 32, inner=0.0)
        M_ = vers((0, 0, z), (0, 1, 0))
        H.fusionne(b, s, c, M_)
        H.fusionne(b, bord_, c, M_)
    K.closed_tube(b, 'metal_laiton', [c + (0.153 * math.sin(a), 0.153 * math.cos(a), 0) for a in np.arange(36) / 36 * math.tau], 0.0095, 6, (0, 0, 1.0))
    for k in range(9):                                                    # pointes forgées tout autour
        a = math.tau * k / 9
        d = np.array([math.sin(a), math.cos(a), 0])
        if d[1] < -0.8:
            continue
        ln = 0.044 if k else 0.056
        L.tube(b, 'metal_fers', [c + d * 0.150, c + d * 0.166, c + d * (0.160 + ln)], [0.0185, 0.0150, 0.0010], 6)
    for x in (-1, 1):                                                     # charnière et loquet
        L.tube(b, 'metal_laiton', [c + (x * 0.160, -0.026, 0), c + (x * 0.160, 0.026, 0)], 0.0105, 7)
    R.tourne(b, 'metal_cuivre', [(0.034, 0.742), (0.037, 0.712), (0.029, 0.690), (0.024, 0.640), (0.0260, 0.632), (0.0255, 0.622), (0.0200, 0.618)], 14, inner=0.0, sz=0.85)
    L.tube(b, 'bois_manche', [(0, -0.165, 0), (0.002, 0.020, 0), (-0.002, 0.300, 0), (0, 0.640, 0)], [0.0165, 0.0175, 0.0160, 0.0185], 8, n=13)
    a = np.linspace(0, 9 * math.tau, 72)
    K.rope(b, 'cuir_lacet', [(0.0205 * math.cos(q), 0.075 - 0.150 * k / 71, 0.0205 * math.sin(q)) for k, q in enumerate(a)], 0.0066, 72, sides=5)
    for y in (0.110, 0.430, 0.470):
        K.closed_tube(b, 'metal_laiton', [(0.0195 * math.cos(q), y, 0.0195 * math.sin(q)) for q in np.arange(10) / 10 * math.tau], 0.0058, 5, (0, 1.0, 0))
    X.anneau(b, 'metal_fers', (0, -0.186, 0), 0.0200, 0.0046, (0, 0, 1.0), 12, 5)
    s = L.Kitbag()                                                        # tisonnier lié le long du manche
    L.tube(s, 'metal_fers', [(0.024, 0.250, -0.012), (0.026, 0.420, -0.012), (0.030, 0.600, -0.014), (0.052, 0.650, -0.018), (0.064, 0.628, -0.020)], [0.0060, 0.0056, 0.0056, 0.0050, 0.0010], 6, n=14)
    H.fusionne(b, s)
    w.bag('arme', b, 44)
    w.paint(lueur_bassinoire=tole_braise(trous_bassinoire(c)), metal_cuivre=cuivre_noirci(5, 0.30, 0.55), metal_laiton=lambda t: E.laiton(t, seed=6, verdigris=0.35), metal_fers=acier(0.55, 0.7, 5), cuir_lacet=E.cuir((34, 24, 18), (90, 62, 42), seed=3),
            bois_manche=lambda t: M.timber(t, (46, 32, 22), (112, 82, 52), 4, rings=80.0))
    w.finesse('arme_lueur_bassinoire', 1.4)
    return w


def plaque_foyer():
    """Bouclier du roi : une plaque de cheminée en fonte à tête de gobelin, encore rouge derrière
    les yeux et les dents ; l'anneau du nez servait à la tirer."""
    regime(1.0)
    w = Perso('bouclier')
    creux = lambda X_, Y: -0.052 * (1 - np.clip((X_ / 0.31) ** 2 + ((Y + 0.03) / 0.47) ** 2, 0, 1))

    def dalle(X_, Y, Z):
        up = np.maximum(Y - F(0.105), 0)
        half = np.where(Y > 0.105, np.sqrt(np.maximum(F(0.272 ** 2) - up ** 2, 0)), F(0.272) - F(0.040) * np.clip((F(0.105) - Y) / F(0.54), 0, 1) ** 2)
        side = np.maximum(np.abs(X_) - half, F(-0.440) - Y)
        return np.maximum(side, np.abs(Z - creux(X_, Y)) - F(0.0090)).astype(F)
    f = L.Field(L.ticks(-0.425, 0.425, 0.0046 * STEP), L.ticks(-0.470, 0.400, 0.0046 * STEP), L.ticks(-0.176, 0.036, 0.0042 * STEP))
    f.shape(dalle, [a[0] for a in f.ax], [a[-1] for a in f.ax], 0.003)
    z = lambda x, y: float(creux(F(x), F(y)))
    at = lambda x, y, out=0.0: (x, y, z(x, y) - 0.009 - out)
    arc = [(-0.232, -0.424), (-0.262, -0.18), (-0.268, 0.08), (-0.240, 0.215), (-0.150, 0.325), (0, 0.366), (0.150, 0.325), (0.240, 0.215), (0.268, 0.08), (0.262, -0.18), (0.232, -0.424)]
    f.path([at(x, y, 0.004) for x, y in arc], [0.0155] * len(arc), 0.006, 60)
    f.path([at(-0.232, -0.424, 0.004), at(0, -0.430, 0.004), at(0.232, -0.424, 0.004)], [0.0155] * 3, 0.006, 24)
    # Le visage : arcades en colère, joues, nez crochu, lèvres
    f.path([at(0.018, 0.062, 0.018), at(0.075, 0.098, 0.022), at(0.150, 0.150, 0.016), at(0.205, 0.158, 0.004)], [0.020, 0.024, 0.019, 0.009], 0.018, 24, both=True)
    f.ell(at(0.150, -0.045, 0.004), (0.068, 0.050, 0.030), 0.03, both=True)
    f.path([at(0, 0.080, 0.012), at(0, 0.010, 0.034), at(0, -0.050, 0.056), at(0, -0.092, 0.040)], [0.022, 0.029, 0.036, 0.020], 0.020, 22)
    f.ell(at(0.033, -0.064, 0.022), (0.022, 0.018, 0.020), 0.012, both=True)
    f.ell(at(0, 0.258, 0.002), (0.052, 0.034, 0.016), 0.02)
    for s in (0.030, 0.062):                                              # rides du front
        f.stroke([at(-0.110, 0.180 + s), at(0, 0.160 + s), at(0.110, 0.180 + s)], 0.010, 0.0055, 0.0030, 0.8, 24)
    bouche = [(-0.190, -0.128), (-0.120, -0.205), (0, -0.236), (0.120, -0.205), (0.190, -0.128)]
    f.path([at(x, y, 0.000) for x, y in bouche], [0.032, 0.058, 0.066, 0.058, 0.032], 0.012, 34, flat=((0, 0, 1.0), 0.62))
    # Oreilles de fonte, au-delà de la plaque
    for s in (-1, 1):
        f.path([(s * 0.262, 0.070, -0.010), (s * 0.330, 0.110, -0.016), (s * 0.412, 0.165, -0.024)], [0.066, 0.046, 0.006], 0.012, 20, flat=((0, 0, 1.0), 0.20))
        f.path([(s * 0.282, 0.076, -0.028), (s * 0.330, 0.108, -0.030), (s * 0.388, 0.146, -0.032)], [0.030, 0.022, 0.003], 0.005, 16, 'cut', flat=((0, 0, 1.0), 0.32))
    # Ouvertures : les yeux et la gueule traversent
    for s in (-1, 1):
        f.path([(s * 0.104, 0.052, -0.14), (s * 0.104, 0.052, 0.03)], [0.040, 0.040], 0.004, 6, 'cut')
    for q in np.linspace(-0.10, 0.03, 8):
        f.path([(x * 0.94, y, q) for x, y in bouche], [0.012, 0.036, 0.043, 0.036, 0.012], 0.002, 30, 'cut')
    f.push(lambda q, n: 0.0016 * L.fbm(q, 20, 4, 5) + 0.0010 * L.gnoise(q * F(150), 6))
    w.put('bouclier', f.object('plaque', 'metal_fonte', 4200, tidy=False))
    b = L.Kitbag()
    feu = lambda pts, back: np.array([[(x, y, z(x, y) + back) for x, y in row] for row in pts])
    for s in (-1, 1):                                                     # braise derrière les yeux
        G_ = feu([[(s * 0.104 + r * math.sin(a), 0.052 + r * math.cos(a)) for a in np.arange(17) / 16 * math.tau] for r in (0.052, 0.001)], 0.0125)
        H.coque(b, 'lueur_braise', G_, 0.002, (0, 0, -1.0))
        L.tube(b, 'metal_fonte_lisse', [(s * 0.101, 0.096, z(0.104, 0.09) - 0.006), (s * 0.104, 0.052, z(0.104, 0.05) - 0.014), (s * 0.107, 0.010, z(0.104, 0.01) - 0.006)], [0.0055, 0.0125, 0.0055], 6, n=7, flat=0.7, up=(1.0, 0, 0))     # la pupille est un barreau
        K.closed_tube(b, 'metal_fonte_lisse', [at(s * 0.104 + 0.043 * math.sin(a), 0.052 + 0.043 * math.cos(a), 0.004) for a in np.arange(18) / 18 * math.tau], 0.0075, 5, (0, 0, 1.0))
    line = L.spline(np.array([(x, y, 0) for x, y in bouche], float), 15)[:, :2]
    G_ = feu([[(x * 0.99, y + e * 0.052) for x, y in line] for e in (1, 0, -1)], 0.0125)
    H.coque(b, 'lueur_braise', G_, 0.002, (0, 0, -1.0))
    for k in range(13):                                                   # dents de fonte, en grille
        t = (k + 0.5) / 13
        i = t * 14
        x, y = line[int(i)] * (1 - i % 1) + line[min(int(i) + 1, 14)] * (i % 1)
        e = 1 if k % 2 else -1
        h = 0.050 - 0.030 * abs(t - 0.5) * 1.6
        big = 1.25 if k in (3, 9) else 1.0
        L.tube(b, 'metal_fonte_lisse', [at(x, y + e * h * 0.95, 0.000), at(x, y + e * h * 0.40, 0.006), at(x + 0.004 * e, y - e * h * 0.62 * big, 0.004)], [0.0150, 0.0118, 0.0014], 5, n=5, flat=0.75, up=(1.0, 0, 0))
    tip = np.array(at(0, -0.074, 0.052))
    X.anneau(b, 'metal_laiton', tip + (0, -0.026, 0.004), 0.0330, 0.0062, (0, 0.15, 1.0), 18, 6)       # anneau du nez
    for s in (-1, 1):
        X.anneau(b, 'metal_laiton', (s * 0.352, 0.078, -0.026), 0.0190, 0.0040, (1.0, 0.2, 0.3), 12, 5)
    H.rivets(b, 'metal_fonte_lisse', np.array([at(x, y, 0.016) for x, y in ((-0.246, -0.30), (0.246, -0.30), (-0.266, -0.05), (0.266, -0.05), (-0.105, 0.348), (0.105, 0.348), (-0.12, -0.428), (0.12, -0.428))]), np.broadcast_to(np.array([0, 0, -1.0]), (8, 3)), 0.0110)
    for y in (-0.30, 0.20):                                               # gonds arrachés
        L.tube(b, 'metal_fonte_lisse', [(-0.272, y - 0.032, -0.012), (-0.272, y + 0.032, -0.012)], 0.0150, 8)
    for y in (0.13, -0.13):                                               # énarmes
        L.tube(b, 'cuir_enarme', [(-0.090, y, 0.004), (-0.062, y, 0.044), (0.0, y, 0.056), (0.062, y, 0.044), (0.090, y, 0.004)], [0.017] * 5, 6, n=9, flat=0.28, up=(0, 0, 1.0))
    w.bag('bouclier', b, 44)

    def fonte_chaude(base):
        """Fonte bleuie, puis rougie, au bord des ouvertures."""
        gueule = np.array([(x, y) for x, y in L.spline(np.array([(x, y, 0) for x, y in bouche], float), 24)[:, :2]], F)

        def paint(t):
            c, h = base(t)
            q = t.P[:, :2]
            d = np.minimum(np.hypot(np.abs(q[:, 0]) - F(0.104), q[:, 1] - F(0.052)) - F(0.040), np.min(np.hypot(q[:, None, 0] - gueule[None, :, 0], q[:, None, 1] - gueule[None, :, 1]), 1) - F(0.040))
            n = L.pmap(lambda p: L.fbm(p, 30, 3, 8), t.P)
            c = L.mix(c, (104, 62, 74), np.exp(-(((d - 0.026 - 0.010 * n) / 0.012) ** 2)) * 0.30)
            return L.mix(c, (188, 66, 22), np.exp(-((np.maximum(d - 0.002 - 0.008 * n, 0) / 0.011) ** 2)) * 0.72), h
        return paint
    w.paint(metal_fonte=fonte_chaude(fonte(6, 0.55, 0.34)), metal_fonte_lisse=fonte(7, 0.6, 0.20), lueur_braise=lambda t: E.fournaise(t, 4, size=14), metal_laiton=lambda t: E.laiton(t, seed=5, verdigris=0.3), cuir_enarme=E.cuir((40, 28, 20), (98, 70, 46), seed=4))
    w.finesse('bouclier_lueur_braise', 0.8)
    return w


def gaufre(base, pas=0.021):
    """Fer à gaufres : la même matière, quadrillée de creux."""
    def paint(t):
        c, h = base(t)
        u, v = (t.S / F(pas)) % 1 - 0.5, (t.V / F(pas)) % 1 - 0.5
        k = np.maximum(np.abs(u), np.abs(v))
        fond_ = L.step(0.40, 0.31, k)
        arete = np.exp(-(((k - 0.42) / 0.05) ** 2))
        c = c * (1 - 0.55 * fond_ + 0.55 * arete)[:, None]
        return c, h - 0.0022 * fond_
    return paint


def boyau(low=(66, 24, 18), high=(150, 70, 46), seed=3):
    """Peau de saucisse sèche : rouge sombre marbré de gras, un peu fleurie de blanc."""
    def paint(t):
        n = L.pmap(lambda p: L.fbm(p, 55, 4, seed), t.P)
        m = L.pmap(lambda p: L.fbm(p, 190, 2, seed + 1), t.P)
        c = L.mix(low, high, np.clip(0.42 + 0.9 * n, 0, 1))
        c = L.mix(c, (190, 150, 118), L.step(0.22, 0.42, m) * 0.55)
        return L.mix(c, (168, 160, 146), L.step(0.10, 0.60, t.U + 0.8 * n) * 0.20), 0.0005 * n
    return paint


def gousse_ail(seed=4):
    """Tête d'ail : pelure crème, côtes mauves, racines sombres."""
    def paint(t):
        n = L.pmap(lambda p: L.fbm(p, 70, 3, seed), t.P)
        cote = 0.5 + 0.5 * np.sin(t.V / F(0.0042) + 2.0 * n)
        c = L.mix((150, 136, 112), (206, 196, 172), np.clip(0.55 + 0.6 * n, 0, 1))
        c = L.mix(c, (128, 88, 104), L.step(0.62, 0.95, cote) * 0.42)
        return c, 0.0004 * cote
    return paint
