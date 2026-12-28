"""Outils et ouvrages des métiers : écheveaux et pale de teinture, maillet, ciseau, équerre, fil à
plomb, marteau de cordonnier, besicles, souliers pendus, poche à outils. Repère des objets tenus :
la poignée à l'origine, la pointe vers -z."""
import math

import numpy as np

import chaussures as C
import objets as O
import opus_atours as K
import opus_lib as L

F = np.float32


def section(bag, mat, points, wide, thick, up, sides=10, unit=False, power=2.0):
    """Manche ou lame de section ovale : demi-largeur et demi-épaisseur le long d'une ligne (up : le
    côté mince). power : 2 ovale, 4 presque rectangulaire."""
    P = np.asarray(points, float)
    n = len(P)
    W, H = np.broadcast_to(np.asarray(wide, float), n), np.broadcast_to(np.asarray(thick, float), n)
    T_, N, B = L.frames(P, np.broadcast_to(np.asarray(up, float), P.shape))
    q = np.arange(sides) / sides * math.tau
    x, y = np.cos(q), np.sin(q)
    x, y = np.sign(x) * np.abs(x) ** (2 / power), np.sign(y) * np.abs(y) ** (2 / power)
    G = P[:, None] + B[:, None] * (x[None] * W[:, None])[..., None] + N[:, None] * (y[None] * H[:, None])[..., None]
    S = L.arc_length(P)
    V = np.linspace(0, 1, sides + 1) * 2 * math.pi * float(np.mean((W + H) / 2))
    if unit:
        S, V = S / S[-1], V / V[-1]
    bag.grid(mat, G, S, V, closed=True, caps=True)


# --- Teinture ------------------------------------------------------------------------

def skein(bag, mat, at, way=(0, -1, 0), up=(0, 0, 1), long=0.26, r=0.0135, turns=1.6, seed=1, loop=True):
    """Écheveau de laine tordu : deux brins épais enroulés, une boucle en haut, un bout replié."""
    a = L.unit(np.asarray(way, float))
    u = np.asarray(up, float)
    u = L.unit(u - a * (u @ a))
    w = np.cross(a, u)
    at = np.asarray(at, float)
    rnd = np.random.default_rng(seed)
    ph = rnd.uniform(0, math.tau)
    t = np.linspace(0, 1, 18)
    fat = np.interp(t, [0, 0.10, 0.5, 0.88, 1.0], [0.55, 0.95, 1.12, 0.95, 0.60])
    for k in (0, 1):
        q = ph + math.pi * k + turns * math.tau * t
        off = r * 0.92 * np.interp(t, [0, 0.12, 0.88, 1.0], [0.55, 1.0, 1.0, 0.70])
        P = at + a * (t * long)[:, None] + (u * np.cos(q)[:, None] + w * np.sin(q)[:, None]) * off[:, None]
        K.rope(bag, mat, P, r * fat, 0, 7)
    e = at + a * long
    K.rope(bag, mat, [e - u * r * 0.6 - a * r * 0.4, e - u * r * 0.7 + a * r * 1.2, e + a * r * 1.9, e + u * r * 0.7 + a * r * 1.2, e + u * r * 0.6 - a * r * 0.4], r * 0.72, 9, 6)
    if loop:
        K.rope(bag, mat, [at + u * r * 0.4 + a * r, at + u * r * 0.9 - a * r * 0.9, at - a * r * 2.0, at - u * r * 0.9 - a * r * 0.9, at - u * r * 0.4 + a * r], r * 0.62, 9, 6)


def paddle(bag, mat, top=-0.36, low=0.86, blade=0.30, wide=0.050, r=0.0135):
    """Pale à remuer les cuves : long manche, plat en bas."""
    z = np.concatenate([np.linspace(top, low - blade, 9), np.linspace(low - blade + 0.03, low, 7)])
    f = np.clip((z - (low - blade)) / blade, 0, 1)
    W = r + (wide - r) * L.step(0.0, 0.30, f) * (1 - 0.35 * L.step(0.85, 1.0, f))
    H = r * (1 - 0.42 * L.step(0.0, 0.35, f))
    P = np.stack([0.004 * np.sin(z * 5), 0.003 * np.cos(z * 4), z], 1)
    section(bag, mat, P, W, H, (0, 1, 0), 10)


def splashes(t, c, colors, seed=1, size=30.0, amount=0.5, where=None):
    """Éclaboussures de teinture : quelques gouttes et leurs coulures, une couleur par famille."""
    for k, col in enumerate(colors):
        q = t.P * np.array([1.0, 0.62, 1.0], F) + np.array([0.7 * k, 0.3 * k, 0.1], F)
        d, _, key = L.pmap(lambda p: L.cells(p, size, seed + 11 * k), q + 0.0022 * L.pmap(lambda p: L.fbm(p, 160, 2, seed), t.P)[:, None])
        on = L.step(0.30, 0.16, d + 0.16 * key) * (key > 1 - 0.34 * amount)
        on = on * (1.0 if where is None else np.clip(where(t.P), 0, 1))
        c = L.mix(c, c * (np.asarray(col, F) / 150) * 0.45 + np.asarray(col, F) * 0.55, on * 0.80)
    return c


def wiped(t, c, marks, seed=1):
    """Mains essuyées sur l'étoffe : quatre traînées de doigts. marks : [(x, y, longueur, pente, couleur)...]
    en mètres, vues de face."""
    x, y = t.P[:, 0], t.P[:, 1]
    n = L.pmap(lambda p: L.fbm(p * np.array([1.0, 0.25, 1.0], F), 60, 4, seed), t.P)
    m = L.pmap(lambda p: L.fbm(p, 24, 3, seed + 1), t.P)
    for k, (cx, cy, ln, lean, col) in enumerate(marks):
        on = np.zeros(len(t.P), F)
        for f in range(4):                                                  # les doigts, inégaux
            u = np.clip((cy + (0.012, 0.020, 0.016, 0.0)[f] - y) / (ln * (0.86, 1.0, 0.94, 0.72)[f]), 0, 1)
            axis = cx + 0.0185 * (f - 1.5) + lean * u * ln
            d = np.hypot(x - axis, np.maximum(y - cy - 0.018, 0) + np.maximum(cy - ln - y, 0))
            on = np.maximum(on, L.step(0.0125, 0.0045, d + 0.0060 * n) * (1 - 0.80 * u ** 0.8))
        palm = L.step(0.042, 0.018, np.hypot(x - cx, (y - cy + 0.004) * 1.25) + 0.014 * n) * 0.55
        on = np.clip(np.maximum(on, palm) * (0.86 + 0.5 * m), 0, 0.92) * (t.N[:, 2] < 0.2)
        c = L.mix(c, c * (np.asarray(col, F) / 150) * 0.5 + np.asarray(col, F) * 0.5, on)
    return c


# --- Pierre --------------------------------------------------------------------------

def mallet(bag, wood='bois_maillet', handle='bois_manche'):
    """Maillet de tailleur de pierre : cloche de bois tournée, manche court."""
    O.lathe(bag, handle, (0, 0, 0.085), (0, 0, -1), [(0.0005, -0.003), (0.0150, 0.0), (0.0175, 0.012), (0.0150, 0.040), (0.0155, 0.090), (0.0165, 0.150)], 10, (0, 1, 0))
    O.lathe(bag, wood, (0, 0, -0.052), (0, 0, -1), [(0.0150, 0.0), (0.0440, 0.003), (0.0500, 0.012), (0.0535, 0.040), (0.0600, 0.085), (0.0650, 0.128), (0.0630, 0.140), (0.0500, 0.147), (0.0005, 0.148)], 16, (0, 1, 0))


def chisel(bag, mat='metal_ciseau', long=0.235, head=-0.085):
    """Ciseau : corps à pans, tranchant plat vers +z, tête écrasée par les coups."""
    z = np.array([head, head + 0.006, head + 0.020, head + 0.12, head + long * 0.72, head + long * 0.90, head + long])
    section(bag, mat, np.stack([0 * z, 0 * z, z], 1), [0.0100, 0.0135, 0.0098, 0.0096, 0.0105, 0.0160, 0.0175], [0.0100, 0.0135, 0.0098, 0.0096, 0.0090, 0.0050, 0.0012], (0, 1, 0), 8, power=3.0)


def square(bag, mat, at, normal, up, a=0.200, b=0.135, wide=0.020, thick=0.0032):
    """Équerre de fer, un bras le long de up, l'autre en travers."""
    n = L.unit(np.asarray(normal, float))
    u = np.asarray(up, float)
    u = L.unit(u - n * (u @ n))
    w = np.cross(u, n)
    at = np.asarray(at, float)
    for d, side, ln in ((u, w, a), (w, u, b)):
        P = np.array([at - d * wide * 0.5, at + d * ln * 0.5, at + d * ln])
        section(bag, mat, P + n * (0.0006 if d is u else 0.0), wide / 2, thick / 2, n, 8, power=5.0)


def plumb(bag, at, cord='corde', wood='bois_manche', metal='metal_plomb', drop=0.13, n=(0, 0, -1)):
    """Fil à plomb : bobine de bois et son plomb qui pend."""
    at, n = np.asarray(at, float), L.unit(np.asarray(n, float))
    s = np.cross([0, 1.0, 0], n)
    O.lathe(bag, wood, at - s * 0.024, s, [(0.0005, 0.0), (0.0150, 0.0), (0.0150, 0.006), (0.0085, 0.009), (0.0085, 0.039), (0.0150, 0.042), (0.0150, 0.048), (0.0005, 0.048)], 10)
    for k in range(5):
        p = at + s * (-0.012 + 0.006 * k)
        K.closed_tube(bag, cord, [p + (n * math.cos(q) + np.array([0, 1.0, 0]) * math.sin(q)) * 0.0108 for q in np.linspace(0, math.tau, 10, endpoint=False)], 0.0030, 4, s, ref=K.CORD)
    p = at + n * 0.0125
    K.rope(bag, cord, [p, p - [0, drop * 0.5, 0] + n * 0.002, p - [0, drop, 0]], 0.0018, 6, 4)
    O.lathe(bag, metal, p - [0, drop - 0.004, 0], (0, -1, 0), [(0.0005, 0.0), (0.0050, 0.001), (0.0050, 0.006), (0.0145, 0.012), (0.0160, 0.022), (0.0125, 0.036), (0.0005, 0.056)], 10)


def dusty(paint, color=(204, 194, 176), amount=0.6, up=0.35, seed=5, freq=9.0):
    """Une matière couverte de poussière de pierre : ce qui regarde le ciel, et des nuages."""
    def recipe(t):
        c, h = paint(t)
        n = L.pmap(lambda p: L.fbm(p, freq, 4, seed), t.P)
        on = L.step(-0.15, 0.75, t.N[:, 1] * up + 0.75 * n + 0.10) * amount
        return L.mix(c, color, np.clip(on, 0, 0.92)), h
    return recipe


# --- Cordonnerie ---------------------------------------------------------------------

def hammer(bag, wood='bois_manche', metal='metal_marteau'):
    """Marteau de cordonnier : panne large et ronde d'un côté, fine de l'autre (en y)."""
    z = np.linspace(0.105, -0.165, 9)
    section(bag, wood, np.stack([0 * z, 0 * z, z], 1), np.interp(z, [-0.165, -0.05, 0.06, 0.105], [0.0085, 0.0100, 0.0135, 0.0120]), np.interp(z, [-0.165, 0.105], [0.0115, 0.0150]), (0, 1, 0), 8)
    c = np.array([0, 0, -0.158])
    Y = np.array([-0.066, -0.060, -0.030, -0.012, 0.012, 0.026, 0.040, 0.046, 0.050, 0.051])
    W = [0.0020, 0.0060, 0.0105, 0.0135, 0.0135, 0.0115, 0.0165, 0.0215, 0.0190, 0.0010]
    H = [0.0190, 0.0185, 0.0125, 0.0135, 0.0135, 0.0115, 0.0165, 0.0215, 0.0190, 0.0010]
    section(bag, metal, c + np.stack([0 * Y, Y, 0 * Y], 1), W, H, (0, 0, 1), 12)


def spectacles(h, mat='os_besicles', rivet='metal_rivet', r=19.0, low=-15.0, gap=28.0, thick=0.0022, up=11.0):
    """Besicles à rivet : deux cercles d'os posés sur le nez, joints par deux bras cloués. low : hauteur
    des verres (mm), up : du centre des verres au rivet."""
    hd = h.head
    ahead = L.unit(hd.at(0, 0, 100) - hd.at(0, 0, 0))
    k = hd.scale / 1000.0

    def face(x, y):                                                  # avancée de la peau (mm)
        p = hd.field.cast(hd.at(x, y, 170), -ahead)
        return float(hd.local(p[None])[2][0]) if p is not None else 60.0
    nose = face(0, low + up) + 2.0                                   # le rivet est à cheval sur le nez
    q = np.linspace(0, math.tau, 26, endpoint=False)
    ring = [(gap + r * math.cos(a), low + r * math.sin(a)) for a in q]
    lean = 0.12                                                      # le bas revient vers la joue
    back = max(face(x, y) + 2.5 - lean * (y - low) for x, y in ring)
    back = max(back, face(gap - r * 0.95, low) + 2.0)
    bag = L.Kitbag()
    top = hd.at(0, low + up, nose + 1.0)
    for s in (-1, 1):
        K.closed_tube(bag, mat, np.array([hd.at(s * x, y, back + lean * (y - low)) for x, y in ring]), thick * 1.05, 6, ahead)
        a = hd.at(s * (gap - r * 0.80), low + r * 0.62, back + lean * r * 0.62 + 0.5)
        section(bag, mat, L.spline([a, hd.at(s * 7.0, low + up + 1.5, (nose + back) / 2 + 2.0), top], 7), np.array([2.6, 2.7, 2.9, 3.1, 3.3, 3.6, 3.8]) * k, 0.0015, ahead, 8)
    K.dome(bag, rivet, top + ahead * 0.0020, ahead, 0.0036, 0.6, 8, 2)
    h.add('tete', bag, 'besicles', 60)
    h.dense[mat] = 1.6
    return back


def lip_nails(h, count=3, mat='metal_clou', long=19.0, side=1):
    """Clous de cordonnier tenus au coin des lèvres, en éventail."""
    hd = h.head
    mw, my, _, sm = hd.mouth
    ahead, out = L.unit(hd.at(0, 0, 100) - hd.at(0, 0, 0)), L.unit(hd.at(100, 0, 0) - hd.at(0, 0, 0)) * side
    bag = L.Kitbag()
    for j in range(count):
        x = mw * 0.40 + 4.6 * j
        p = hd.field.cast(hd.at(side * x, my + 6.5 * sm * (x / mw) ** 2 - 0.4, 170), -ahead)
        way = L.unit(ahead * 0.62 + out * (0.42 + 0.26 * j) + np.array([0, -0.40 + 0.17 * j, 0]))
        ln = long * hd.scale / 1000
        L.tube(bag, mat, [p - way * 0.004, p + way * ln * 0.5, p + way * ln], [0.0012, 0.0013, 0.0015], 5)
        O.lathe(bag, mat, p + way * (ln - 0.0008), way, [(0.0003, 0.0), (0.0040, 0.0005), (0.0037, 0.0018), (0.0003, 0.0024)], 8)
    h.add('tete', bag, 'clous', 60)


def shoe_prop(h, piece, name, mat, at, matrix, kind='soulier', tris=420, scale=1.0, shaft=0.085, **more):
    """Un soulier seul, à pendre ou à tenir : son origine est au milieu de la semelle, pointe vers -z."""
    f = C.field(kind, shaft, step=0.0026 * h.step, **more)
    ob = f.object(name, mat, tris)
    v = L.points(ob).copy()
    v[:, 1] -= C.GROUND
    L.set_points(ob, v)
    L.place(ob, np.asarray(at, float), scale=scale, matrix=matrix)
    # le volume reste dans son repère d'origine
    R, _, k = L.PLACES[ob.name]
    L.PLACES[ob.name] = (R, np.asarray(at, float) - (R @ np.array([0, C.GROUND, 0])) * k, k)
    h.pieces.setdefault(piece, []).append(ob)
    return ob


def pocket(h, env, x, y, wide=0.085, tall=0.085, mat='cuir_poche', piece='torse', thread='lacet', name='poche', deep=0.012, at=None):
    """Poche de cuir cousue, un peu bâillante en haut. at(x, y) : point de l'étoffe (env.front par
    défaut). Rend (point du bord, normale)."""
    at = at or env.front
    cols, rows = 7, 5
    G = np.zeros((rows, cols, 3))
    N = np.zeros((rows, cols, 3))
    for i in range(rows):
        for j in range(cols):
            u, v = j / (cols - 1) * 2 - 1, i / (rows - 1)
            p = at(x + u * wide / 2 * (1 - 0.10 * v ** 3), y - v * tall + (0.010 * u * u if v == 0 else 0) + 0.012 * (abs(u) ** 3) * (v ** 4))
            n = env.normal([p], 0.02)[0].astype(float)
            G[i, j] = p + n * (0.0030 + deep * (1 - u * u) * (0.35 + 0.65 * (1 - v)) * (1 - 0.9 * v ** 4))
            N[i, j] = n
    bag = L.Kitbag()
    S, V = np.linspace(0, tall, rows), np.linspace(0, wide, cols)
    if np.cross(G[0, 4] - G[0, 3], G[1, 3] - G[0, 3]) @ N[0, 3] < 0:                # la face vue regarde dehors
        bag.grid(mat, G[:, ::-1], S, V[::-1])
    else:
        bag.grid(mat, G, S, V)
    L.tube(bag, mat, G[0] + N[0] * 0.0006, 0.0028, 5)
    h.add(piece, bag, name, 60, fix=False)
    m = cols // 2
    return G[0, m] - N[0, m] * deep * 0.55, N[0, m]


def awl(bag, at, way, long=0.070, wood='bois_alene', metal='metal_outil', r=0.0088):
    """Alène ou poinçon : manche de bois en poire qui dépasse (way), la lame plonge dans la poche."""
    O.lathe(bag, wood, np.asarray(at, float), way, [(0.0055, 0.0), (0.0062, 0.006), (0.0058, 0.012), (r * 0.80, long * 0.42), (r, long * 0.72), (r * 0.78, long * 0.93), (0.0004, long)], 8)
    w = L.unit(np.asarray(way, float))
    L.tube(bag, metal, [np.asarray(at, float) + w * 0.002, np.asarray(at, float) - w * 0.030], [0.0024, 0.0008], 5)
