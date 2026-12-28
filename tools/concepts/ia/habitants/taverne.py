"""Objets de taverne : chope, corne à boire, mousse, cartes à jouer, dés, pipe, petite hache.

Un objet tenu a sa poignée à l'origine et son haut vers -z (repère de la main du jeu)."""
import math

import numpy as np

import matieres as Mt
import objets as O
import opus_atours as K
import opus_lib as L
import opus_matieres as M

F = np.float32


def tankard(bag, at, axis=(0, 1, 0), side=(1, 0, 0), r=0.047, tall=0.125, staves='bois_chope', hoop='metal_cercle', drink='biere', sides=16, lid=False):
    """Chope cerclée ; at : milieu du fond ; side : côté de l'anse. Rend le milieu de l'anse."""
    a, u, w = O.basis(axis, side)
    at = np.asarray(at, float)
    if lid:
        prof = [(0.004, 0.0), (r * 1.14, 0.0), (r * 1.16, 0.006), (r * 1.04, 0.012), (r, tall * 0.30), (r * 0.95, tall * 0.72), (r * 0.98, tall)]
        O.lathe(bag, hoop, at, axis, prof, sides, side)
        O.lathe(bag, hoop, at + a * tall, axis, [(r * 1.05, -0.002), (r * 1.07, 0.004), (r * 0.98, 0.009), (r * 0.62, 0.018), (r * 0.24, 0.023), (0.0052, 0.027), (0.0085, 0.034), (0.0060, 0.041), (0.0006, 0.043)], sides, side)
        O.lathe(bag, hoop, at + a * tall * 0.42, axis, [(r * 0.985, -0.004), (r * 1.02, -0.002), (r * 1.02, 0.002), (r * 0.98, 0.004)], sides, side)
    else:
        prof = [(0.004, 0.0), (r * 1.08, 0.0), (r * 1.10, 0.005), (r * 1.02, tall * 0.5), (r * 0.97, tall), (r * 0.84, tall + 0.001), (r * 0.83, tall * 0.84)]
        O.lathe(bag, staves, at, axis, prof, sides, side)
        O.lathe(bag, drink, at + a * tall * 0.86, axis, [(r * 0.86, 0.0), (0.001, 0.001)], sides, side)
        for y, k in ((0.13, 1.075), (0.80, 1.0)):
            O.lathe(bag, hoop, at + a * tall * y, axis, [(r * k, -0.0075), (r * k + 0.0024, -0.0066), (r * k + 0.0024, 0.0066), (r * k, 0.0075)], sides, side)
    mat = hoop if lid else staves
    far = r + (0.036 if lid else 0.040)
    pts = [at + a * tall * 0.86 + u * r * 0.93, at + a * tall * 0.93 + u * (r + 0.016), at + a * tall * 0.80 + u * far, at + a * tall * 0.50 + u * (far + 0.003), at + a * tall * 0.25 + u * (r + 0.024), at + a * tall * 0.13 + u * r * 1.0]
    L.tube(bag, mat, pts, [0.0062, 0.0070, 0.0080, 0.0078, 0.0068, 0.0060] if not lid else [0.0045, 0.0050, 0.0056, 0.0054, 0.0050, 0.0056], 7, n=14, flat=1.35, up=w)
    return at + a * tall * 0.5 + u * far


def foam(h, piece, at, axis, r, high=0.016, drips=2, name='mousse', seed=1, tris=360, drop=0.05):
    """Mousse qui déborde : des bulles fondues dans un volume."""
    a, u, w = O.basis(axis)
    at = np.asarray(at, float)
    rnd = np.random.default_rng(seed)
    q = at + a * 0.0
    f = L.Field(*[L.ticks(c - r - 0.022 - drop * abs(a[k]), c + r + 0.022 + high * 1.5, 0.0024 * h.step) for k, c in enumerate(q)])
    f.ell(at + a * high * 0.1, np.abs(a) * high * 0.8 + (1 - np.abs(a)) * r * 0.92, 0.006)
    for k in range(13):
        b, d = k * 2.4, r * math.sqrt((k + 0.5) / 13) * 0.92
        s = rnd.uniform(0.30, 0.46) * r
        f.ell(at + (u * math.cos(b) + w * math.sin(b)) * d + a * high * rnd.uniform(0.1, 0.7) * (1.3 - d / r), (s, s, s), 0.005)
    for k in range(drips):
        b = 0.9 + k * 2.3
        o = (u * math.cos(b) + w * math.sin(b)) * (r + 0.004)
        ln = drop * (1.0 - 0.35 * k)
        f.path([at + o * 0.9 + a * 0.004, at + o * 1.02 - a * ln * 0.4, at + o * 1.0 - a * ln], [0.011, 0.0065, 0.0075], 0.006, 10)
    h.pieces.setdefault(piece, []).append(f.object(name, 'mousse_biere', tris))
    h.recipes.setdefault('mousse_biere', _froth)


def _froth(t):
    d, _, k = L.pmap(lambda p: L.cells(p, 260, 5), t.P)
    c = L.mix((188, 168, 128), (222, 208, 174), L.step(0.55, 0.15, d) * 0.6 + 0.4 * k)
    return L.mix(c, (150, 120, 76), L.step(-40, -400, t.C1) * 0.6), (0.0006 * L.step(0.6, 0.1, d)).astype(F)


def beer(t):
    return L.mix((112, 66, 22), (170, 112, 44), L.step(-0.4, 0.5, Mt.noise(t, 60, 2, 3))), np.zeros(len(t), F)


def horn(bag, mat, points, radii, rim='metal_corne', wide=0.024, n=20, sides=12, drink=None):
    """Corne à boire : points et rayons de la gueule à la pointe, gueule et bout cerclés."""
    P = L.spline(points, n)
    R = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(radii)), radii)
    L.tube(bag, mat, P, R, sides, caps=False)
    out = L.unit(P[0] - P[1])
    up = np.array([0.0, 1.0, 0.05])
    r = float(R[0])
    O.lathe(bag, rim, P[0], -out, [(r * 0.86, 0.006), (r * 0.90, -0.003), (r * 1.04, -0.004), (r * 1.07, 0.0), (r * 1.03, wide * 0.5), (r * 0.985, wide), (r * 0.95, wide + 0.0012)], sides + 2, up)
    if drink:
        O.lathe(bag, drink, P[0], -out, [(r * 0.90, 0.004), (0.001, 0.004)], sides, up)
    tip = L.unit(P[-1] - P[-3])
    q = float(R[-1])
    O.lathe(bag, rim, P[-1] - tip * 0.026, tip, [(q * 1.55, 0.0), (q * 1.75, 0.003), (q * 1.45, 0.020), (q * 1.05, 0.028), (q * 1.9, 0.034), (q * 1.6, 0.043), (0.0006, 0.048)], 9, up)
    return P, R


# --- Cartes ---------------------------------------------------------------------------

CARD = (0.058, 0.090)


def card(bag, mat, at, up, normal, index, size=CARD, bow=0.0035, back=9):
    """Carte tenue par le bas en at : S de bas en haut (0 à 1), V = numéro + travers ; le dos porte
    le numéro back."""
    u = L.unit(np.asarray(up, float))
    n = np.asarray(normal, float)
    n = L.unit(n - u * (n @ u))
    w = np.cross(u, n)                                                       # la gauche de la carte, vue de face
    v = np.linspace(0, 1, 4)
    at = np.asarray(at, float)
    face = np.array([[at + u * (s * size[1]) - w * ((x - 0.5) * size[0]) + n * bow * (1 - (2 * x - 1) ** 2) for x in v] for s in (0.0, 1.0)])
    S = np.array([[0.0] * 4, [1.0] * 4])
    front = face + n * 0.0005
    if np.cross(front[1, 0] - front[0, 0], front[0, 1] - front[0, 0]) @ n > 0:
        bag.nappe(mat, front, S, index + v)
        bag.nappe(mat, face[:, ::-1] - n * 0.0005, S, back + v)
    else:
        bag.nappe(mat, front[:, ::-1], S, index + v[::-1])
        bag.nappe(mat, face - n * 0.0005, S, back + v)


def _drop(x, y, r):
    return np.maximum(np.hypot(x - r * 0.62, y) - r, np.hypot(x + r * 0.62, y) - r)


def _wave(x, y):
    d = np.full(len(x), 9.0, F)
    for k in (-1, 0, 1):
        d = np.minimum(d, np.abs(y - 0.115 * k - 0.035 * np.sin(x * 24 + k)) - 0.022)
    return np.maximum(d, np.abs(x) - 0.26)


def _flame(x, y):
    out = _drop(x + 0.02 * np.sin(y * 20), y - 0.02, 0.34)
    hole = _drop(x, y + 0.10, 0.17)
    return np.maximum(out, -hole)


def _tower(x, y):
    body = np.maximum(np.abs(x) - 0.13, np.abs(y + 0.04) - 0.22)
    top = np.maximum(np.maximum(np.abs(x) - 0.19, np.abs(y - 0.24) - 0.07), -np.maximum(np.abs(np.abs(x) - 0.075) - 0.028, 0.255 - y))
    door = np.maximum(np.abs(x) - 0.045, y + 0.12)
    return np.maximum(np.minimum(body, top), -door)


def _leafy(x, y):
    d = _drop(x, y - 0.03, 0.31)
    vein = np.maximum(np.minimum(np.abs(x) - 0.012, np.abs(np.abs(x) - 0.55 * ((y * 7) % 1) / 7 * 6) - 0.010), y - 0.2)
    return np.minimum(np.maximum(d, -vein), np.maximum(np.abs(x) - 0.016, np.abs(y + 0.30) - 0.07))


SUITS = [(_wave, (52, 74, 92)), (_leafy, (62, 84, 54)), (_flame, (140, 48, 38)), (_tower, (58, 52, 50))]


def cards_paint(faces, back=9, dark=(98, 38, 38), light=(176, 142, 92)):
    """faces : enseigne (0 à 3) de chaque numéro de carte ; toutes sont des as."""
    def paint(t):
        k = np.floor(t.V)
        x, y = (t.V - k) - 0.5, (t.S - 0.5) * CARD[1] / CARD[0]
        half = 0.5 * CARD[1] / CARD[0]
        n = Mt.noise(t, 60, 3, 4)
        c = L.mix((172, 152, 112), (208, 192, 154), L.step(-0.5, 0.5, n))
        edge = np.minimum(0.5 - np.abs(x), half - np.abs(y))
        c = L.mix(c, (120, 96, 64), L.step(0.045, 0.0, edge) * 0.7)
        for i, suit in enumerate(faces):
            on = np.nonzero(k == i)[0]
            if not len(on):
                continue
            shape, ink = SUITS[suit]
            d = shape(x[on], y[on])
            q = L.mix(c[on], ink, L.step(0.012, -0.012, d) * 0.94)
            for s in (-1, 1):                                                # petites enseignes aux coins
                d = shape((x[on] * s + 0.36) * 3.6, (y[on] * s - half + 0.14) * 3.6)
                q = L.mix(q, ink, L.step(0.03, -0.03, d) * 0.9)
            c[on] = L.mix(q, (96, 78, 54), L.step(0.010, 0.004, np.abs(edge[on] - 0.055)) * 0.6)
        on = np.nonzero(k == back)[0]
        if len(on):
            a, b = (x[on] + y[on]) * 6.5, (x[on] - y[on]) * 6.5
            grid = np.minimum(np.abs(a % 1 - 0.5), np.abs(b % 1 - 0.5))
            q = L.mix(np.tile(np.asarray(dark, F), (len(on), 1)), light, L.step(0.10, 0.04, grid) * 0.8)
            q = L.mix(q, light, L.step(0.12, 0.08, np.hypot(a % 1 - 0.5 - np.round(a % 1 - 0.5), b % 1 - 0.5 - np.round(b % 1 - 0.5))) * 0.8)
            c[on] = L.mix(q, (190, 172, 134), L.step(0.058, 0.050, edge[on]))
        return c * (0.94 + 0.08 * n)[:, None], np.zeros(len(t), F)
    return paint


# --- Dés ------------------------------------------------------------------------------

PIPS = {1: [(0, 0)], 2: [(-1, -1), (1, 1)], 3: [(-1, -1), (0, 0), (1, 1)], 4: [(-1, -1), (1, 1), (-1, 1), (1, -1)], 5: [(-1, -1), (1, 1), (-1, 1), (1, -1), (0, 0)],
        6: [(-1, -1), (1, 1), (-1, 1), (1, -1), (-1, 0), (1, 0)]}


def dice(h, piece, mat, places, half=0.0085, bone=((150, 132, 98), (206, 190, 152)), ink=(40, 28, 24), name='des'):
    """Dés en os : places = [(milieu, trois angles)...]."""
    bag = L.Kitbag()
    at, turns = [], []
    for c, (a, b, g) in places:
        Rx = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
        Ry = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
        Rz = np.array([[math.cos(g), -math.sin(g), 0], [math.sin(g), math.cos(g), 0], [0, 0, 1]])
        R = Ry @ Rx @ Rz
        at.append(np.asarray(c, float))
        turns.append(R)
        e = half * 0.80                                                      # cube aux arêtes rabattues
        ring = lambda y, s: [R @ np.array(p) + c for p in ((s, y, e if s > e else s), (e if s > e else s, y, s), (-(e if s > e else s), y, s), (-s, y, e if s > e else s), (-s, y, -(e if s > e else s)), (-(e if s > e else s), y, -s), (e if s > e else s, y, -s), (s, y, -(e if s > e else s)))]
        rows = [[R @ np.array((0, -half, 0)) + c] * 8, ring(-half, e), ring(-e, half), ring(e, half), ring(half, e), [R @ np.array((0, half, 0)) + c] * 8]
        bag.grid(mat, np.array(rows), np.arange(6) * half, np.arange(9) * half, closed=True)
    h.add(piece, bag, name, 30)
    at, turns = np.array(at), np.array(turns)

    def paint(t):
        i = np.argmin(((t.P[:, None].astype(float) - at[None]) ** 2).sum(2), 1)
        q = np.einsum('nij,ni->nj', turns[i], t.P.astype(float) - at[i]) / half
        ax = np.argmax(np.abs(q), 1)
        up = np.take_along_axis(q, ax[:, None], 1)[:, 0] > 0
        u, v = np.take_along_axis(q, ((ax + 1) % 3)[:, None], 1)[:, 0], np.take_along_axis(q, ((ax + 2) % 3)[:, None], 1)[:, 0]
        c = L.mix(bone[0], bone[1], L.step(-0.6, 0.5, Mt.noise(t, 90, 3, 6)))
        for axis, low in ((0, 1), (1, 2), (2, 3)):
            for side, value in ((True, low), (False, 7 - low)):
                on = np.nonzero((ax == axis) & (up == side))[0]
                if len(on):
                    d = np.min([np.hypot(u[on] - 0.46 * a, v[on] - 0.46 * b) for a, b in PIPS[value]], 0)
                    c[on] = L.mix(c[on], ink, L.step(0.20, 0.13, d) * 0.92)
        return c.astype(F), np.zeros(len(t), F)
    h.recipes[mat] = paint
    h.dense[mat] = 2.2


# --- Pipe, hache -----------------------------------------------------------------------

def pipe(bag, mouth, stem, bowl_up=(0, 1, 0), wood='bois_pipe', ring='metal_cercle', ember='lueur_braise', r=0.0175, tall=0.040):
    """Pipe à long tuyau : stem = points après la bouche, jusque sous le fourneau."""
    P = L.spline([mouth, *stem], 16)
    L.tube(bag, wood, P, np.interp(np.linspace(0, 1, 16), [0, 0.08, 0.5, 1.0], [0.0034, 0.0032, 0.0040, 0.0062]), 8)
    a, u, w = O.basis(bowl_up)
    foot = P[-1] + a * 0.002
    O.lathe(bag, wood, foot, bowl_up, [(0.001, -0.012), (r * 0.52, -0.009), (r * 0.86, 0.002), (r * 1.02, tall * 0.42), (r * 0.98, tall * 0.78), (r * 1.05, tall * 0.93), (r * 1.0, tall), (r * 0.76, tall), (r * 0.72, tall * 0.84)], 14)
    O.lathe(bag, ember, foot + a * tall * 0.86, bowl_up, [(r * 0.75, 0.0), (r * 0.4, 0.0025), (0.0006, 0.003)], 12)
    if ring:
        k = 12
        T = L.unit(P[k + 1] - P[k - 1])
        O.lathe(bag, ring, P[k], T, [(0.0050, -0.004), (0.0066, -0.003), (0.0066, 0.003), (0.0054, 0.004)], 8)
    return foot


def hatchet(bag, at, way, blade, long=0.40, wood='bois_manche', metal='metal_hache', big=1.0):
    """Petite hache : at, l'œil du fer ; way : vers le bout du manche ; blade : vers le tranchant."""
    w, b, n = O.basis(way, blade)
    at = np.asarray(at, float)
    P = [at - w * 0.026, at, at + w * long * 0.35 + b * 0.006, at + w * long * 0.72 - b * 0.004, at + w * long * 0.95 + b * 0.007, at + w * long]
    L.tube(bag, wood, P, [0.0105, 0.0108, 0.0104, 0.0108, 0.0132, 0.0112], 8, n=16, flat=0.72, up=b)
    rows = []
    S = [0.0]
    for d, h0, h1, thick in ((-0.024, 0.014, 0.014, 0.0085), (-0.012, 0.0165, 0.0165, 0.0125), (0.010, 0.0165, 0.0165, 0.0125), (0.026, 0.015, 0.017, 0.0078), (0.055, 0.018, 0.031, 0.0046), (0.085, 0.027, 0.052, 0.0022), (0.094, 0.030, 0.057, 0.0004)):
        d, h0, h1 = d * big, h0 * big, h1 * big
        rows.append([at + b * (d + bow) + w * y + n * z for y, z, bow in ((-h0, 0, -0.004 * (thick < 0.003)), (-h0 * 0.8, thick, 0), (h1 * 0.2, thick, 0.003 * (thick < 0.003)), (h1 * 0.85, thick, 0), (h1, 0, -0.008 * (thick < 0.003)), (h1 * 0.85, -thick, 0), (h1 * 0.2, -thick, 0.003 * (thick < 0.003)), (-h0 * 0.8, -thick, 0))])
        S.append(d)
    bag.grid(metal, np.array(rows), np.array(S[1:]), np.linspace(0, 1, 9) * 0.10, closed=True, caps=True)


def spoon(bag, mat, at, way, front, long=0.17):
    """Cuillère de bois glissée dans une ceinture ; way : vers le bout du manche."""
    w, f, s = O.basis(way, front)
    at = np.asarray(at, float)
    L.tube(bag, mat, [at, at + w * long * 0.5 + f * 0.004, at + w * long], [0.0060, 0.0044, 0.0058], 6, n=8)
    G = []
    for r, z in ((0.0, 0.006), (0.55, 0.0045), (1.0, 0.0), (0.92, -0.0016), (0.5, 0.0028), (0.0, 0.0040)):
        G.append([at - w * (0.022 - 0.027 * r * math.cos(q) * (1.0 if math.cos(q) > 0 else 1.15)) + s * 0.0185 * r * math.sin(q) - f * z * 1.6 for q in np.linspace(0, math.tau, 12, endpoint=False)])
    bag.grid(mat, np.array(G), np.arange(6) * 0.008, np.linspace(0, 1, 13) * 0.09, closed=True)


def glow(low=(150, 44, 12), high=(255, 176, 74), freq=240):
    """Braise dans un fourneau."""
    def paint(t):
        d, _, k = L.pmap(lambda p: L.cells(p, freq, 3), t.P)
        return L.mix(low, high, L.step(0.7, 0.1, d) * (0.4 + 0.6 * k)), np.zeros(len(t), F)
    return paint
