"""Batterie de cuisine volée par les gobelins : couverts, poêle, passoire, râpe, couvercle, louche,
entonnoir, marmite. Les objets tournés sont modelés debout, à l'origine, puis couchés par vers()."""
import math

import numpy as np

from atelier import *
import armures as R
import attirail as X
import habits as H
import teintes as E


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
