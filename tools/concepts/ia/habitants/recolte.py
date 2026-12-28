"""Objets des champs : légumes, panier, sac à semence, épis, ruche de paille, enfumoir, masque
d'osier, abeilles. Chaque légume = une fonction ; ses couleurs sont dans paints()."""
import math

import numpy as np

import matieres as Mt
import objets as O
import opus_atours as K
import opus_lib as L
import opus_matieres as M
import opus_peinture as T

F = np.float32


def oval(at, axis, long, prof, squash, n, wobble=None):
    """Anneaux ovales : prof = [(rayon, hauteur)...], squash : largeur en travers de long."""
    a, u, w = O.basis(axis, long)
    t = np.arange(n) / n * math.tau
    return np.array([np.asarray(at, float) + a * hh + (np.cos(t)[:, None] * u + np.sin(t)[:, None] * w * squash) * (r * (wobble(t, k) if wobble else 1.0))[:, None] if wobble else
                     np.asarray(at, float) + a * hh + (np.cos(t)[:, None] * u + np.sin(t)[:, None] * w * squash) * r for k, (r, hh) in enumerate(prof)])


def basket(bag, at, axis=(0, 1, 0), long=(1, 0, 0), r=(0.130, 0.165), tall=0.150, squash=0.74, fill=0.60, wood='osier', n=22, handle='arc', rim=0.0085):
    """Panier ovale : fond, paroi, bord tressé, dedans jusqu'à fill. Rend (axe, long, travers)."""
    a, u, w = O.basis(axis, long)
    at = np.asarray(at, float)
    r0, r1 = r
    prof = [(0.004, 0.0), (r0 * 0.96, 0.0), (r0 * 1.02, 0.010), ((r0 * 0.55 + r1 * 0.45) * 1.03, tall * 0.5), (r1, tall)]
    P = oval(at, axis, long, prof, squash, n)
    S = np.array([0, r0, r0 + 0.01, r0 + tall * 0.5, r0 + tall])
    V = np.linspace(0, 1, n + 1) * math.tau * (r0 + r1) * 0.5 * (1 + squash) * 0.5
    bag.grid(wood, P, S, V, closed=True)
    inside = [(r1 - 0.007, tall), ((r0 * 0.4 + r1 * 0.6) - 0.007, tall * fill), (0.004, tall * fill)]
    bag.grid(wood, oval(at, axis, long, inside, squash, n), np.array([0, tall * (1 - fill), tall * (1 - fill) + r1]), V, closed=True)
    t = np.arange(40) / 40 * math.tau
    for k, (off, up) in enumerate(((0.0, 0.0), (0.004, 0.009))):            # bord en deux torons
        ring = at + a * (tall + up)[..., None] if np.ndim(up) else at + a * (tall + up)
        ring = ring + (np.cos(t)[:, None] * u + np.sin(t)[:, None] * w * squash) * (r1 - off + 0.0022 * np.sin(9 * t + 3 * k))[:, None] + a * (0.0022 * np.cos(9 * t + 3 * k))[:, None]
        K.closed_tube(bag, 'osier_bord', ring, rim * 0.72, 5, a, ref=K.CORD)
    if handle == 'arc':
        q = np.linspace(0, math.pi, 13)
        arc = [at + a * (tall * 0.75 + math.sin(b) * tall * 1.45) + u * math.cos(b) * (r1 + 0.004) for b in q]
        K.rope(bag, 'osier_bord', [at + a * tall * 0.45 + u * (r1 - 0.004), *arc, at + a * tall * 0.45 - u * (r1 - 0.004)], rim * 1.05, 26, 6)
    return a, u, w


def carrot(bag, at, way, long=0.150, r=0.0185, seed=1, leaves=3, top=0.13):
    w = L.unit(np.asarray(way, float))
    at = np.asarray(at, float)
    rnd = np.random.default_rng(seed)
    side = L.unit(np.cross(w, rnd.normal(0, 1, 3)))
    ts = np.array([0.0, 0.03, 0.12, 0.35, 0.62, 0.86, 1.0])
    P = np.array([at - w * long * t + side * long * 0.05 * math.sin(3 * t + seed) for t in ts])
    L.tube(bag, 'carotte', P, np.array([0.45, 0.92, 1.0, 0.82, 0.55, 0.26, 0.05]) * r, 8, unit=True)
    for k in range(leaves):
        d = L.unit(w + side * 0.0 + rnd.normal(0, 0.30, 3))
        K.fern(bag, 'fane', 'fane_tige', at, d, top * rnd.uniform(0.8, 1.15), 0.050, 6, 0.55, seed + k, up=tuple(L.unit(np.cross(d, side) + 0.01)))


def leek(bag, at, way, long=0.30, r=0.0135, seed=1, leaves=5):
    """Poireau : fût blanc, feuilles plates en éventail, racines."""
    w = L.unit(np.asarray(way, float))
    at = np.asarray(at, float)
    rnd = np.random.default_rng(seed)
    side = L.unit(np.cross(w, [0.3, 0.1, 1.0]))
    out = np.cross(side, w)
    L.tube(bag, 'poireau', [at, at + w * long * 0.05, at + w * long * 0.30, at + w * long * 0.52], [r * 0.9, r * 1.12, r, r * 1.1], 8, unit=True)
    for k in range(leaves):
        s = (k - (leaves - 1) / 2) / leaves * 2
        d = L.unit(w + side * s * 0.42 + out * rnd.uniform(-0.16, 0.16))
        base = at + w * long * 0.46 + side * s * r * 0.8
        ln = long * rnd.uniform(0.50, 0.68)
        droop = side * s * ln * 0.30 - w * ln * 0.10 * abs(s) + out * rnd.uniform(-0.03, 0.03)
        Pt = np.array([base, base + d * ln * 0.35, base + d * ln * 0.72 + droop * 0.4, base + d * ln + droop])
        N = L.unit(out + side * 0.15 * s)
        W = np.array([0.8, 1.15, 0.95, 0.12]) * r * 1.35
        T_ = L.unit(np.gradient(Pt, axis=0))
        B = L.unit(np.cross(T_, N))
        G = np.stack([Pt - B * W[:, None], Pt + N * W[:, None] * 0.35, Pt + B * W[:, None]], 1)
        u = np.array([0.50, 0.68, 0.86, 1.0])
        bag.grid('poireau', G, u, np.array([0.0, 0.5, 1.0]))
        bag.grid('poireau', G[:, ::-1] - N * 0.0012, u, np.array([1.0, 0.5, 0.0]))


def cabbage(bag, at, r=0.075, up=(0, 1, 0), seed=1, leaves=6):
    """Chou : cœur rond et feuilles qui s'écartent."""
    a, u, w = O.basis(up, (1, 0, 0.1))
    at = np.asarray(at, float)
    rnd = np.random.default_rng(seed)
    rows, cols = 6, 5
    for k in range(leaves + 3):
        inner = k >= leaves                                                  # les trois du cœur se referment dessus
        b = k * 2.399 + seed
        d = u * math.cos(b) + w * math.sin(b)
        e = np.cross(a, d)
        lean = 0.30 if inner else rnd.uniform(0.95, 1.30)
        size = r * (0.90 if inner else rnd.uniform(1.00, 1.18))
        half = 1.15 if inner else 0.92
        G = np.zeros((rows, cols, 3))
        for i in range(rows):
            f = i / (rows - 1)
            th = 2.75 - f * (2.75 - (0.05 if inner else lean * 0.75))        # du pied vers le haut
            for j in range(cols):
                q = (j / (cols - 1) * 2 - 1) * half * math.sin(min(f * 2.6 + 0.35, math.pi * 0.62))
                rr = size * (1 + (0.0 if inner else 0.16 * f ** 3 + 0.05 * math.sin(j * 2.2 + k) * f * f))
                G[i, j] = at + rr * (math.cos(th) * a + math.sin(th) * (math.cos(q) * d + math.sin(q) * e))
        n = G - at
        S, V = np.linspace(0, 1, rows), np.linspace(0, 1, cols)
        front = np.cross(G[1, 2] - G[0, 2], G[0, 3] - G[0, 2]) @ n[0, 2] < 0
        A = G if front else G[:, ::-1]
        bag.grid('feuille_chou', A, S, V)
        if not inner:
            bag.grid('feuille_chou', (A - L.unit(n if front else n[:, ::-1]) * 0.0022)[:, ::-1], S, V)


def turnip(bag, at, up, r=0.034, seed=1, leaves=3):
    a, u, w = O.basis(up, (1, 0, 0.1))
    at = np.asarray(at, float)
    O_ = [(0.0006, -1.75), (0.10, -1.30), (0.45, -0.95), (0.86, -0.55), (1.0, -0.05), (0.90, 0.42), (0.55, 0.72), (0.16, 0.80)]
    P = np.array([at + a * hh * r * 0.86 + (np.cos(t := np.arange(10) / 10 * math.tau)[:, None] * u + np.sin(t)[:, None] * w) * q * r for q, hh in O_])
    bag.grid('navet', P, np.linspace(0, 1, 8), np.linspace(0, 1, 11), closed=True)
    rnd = np.random.default_rng(seed)
    for k in range(leaves):
        d = L.unit(a + rnd.normal(0, 0.35, 3))
        K.leaf(bag, 'feuille_navet', at + a * r * 0.66, d, L.unit(np.cross(d, u) + 0.2 * w), 0.105 * rnd.uniform(0.8, 1.1), 0.030, 0.25, rnd, 0.5)


def onion(bag, at, up, r=0.028):
    a, u, w = O.basis(up, (1, 0, 0.1))
    t = np.arange(10) / 10 * math.tau
    P = np.array([np.asarray(at, float) + a * hh * r + (np.cos(t)[:, None] * u + np.sin(t)[:, None] * w) * q * r for q, hh in ((0.05, -0.92), (0.60, -0.76), (0.98, -0.12), (0.84, 0.46), (0.34, 0.86), (0.13, 1.20), (0.10, 1.9))])
    bag.grid('oignon', P, np.linspace(0, 1, 7), np.linspace(0, 1, 11), closed=True)


def wheat(bag, at, way, long=0.16, seed=1, mat='ble', grains=6, up=(0, 0, 1)):
    """Épi : tige, deux rangs de grains, barbes."""
    w = L.unit(np.asarray(way, float))
    at = np.asarray(at, float)
    rnd = np.random.default_rng(seed)
    s = L.unit(np.cross(w, up))
    n = np.cross(s, w)
    bend = n * rnd.uniform(-0.02, 0.02) + s * rnd.uniform(-0.015, 0.015)
    L.tube(bag, mat, [at, at + w * long * 0.35 + bend * 0.3, at + w * long * 0.66 + bend], [0.0016, 0.0015, 0.0013], 4, n=5)
    for k in range(grains):
        c = at + w * long * (0.62 + 0.36 * k / grains) + bend * (1 + 0.3 * k / grains)
        for side in (-1, 1):
            d = L.unit(w + s * side * 0.42 + n * (0.18 if k % 2 else -0.18))
            L.tube(bag, mat, [c, c + d * 0.0075, c + d * 0.0150], [0.0014, 0.0036, 0.0006], 4)
            if k % 2 == (side > 0):
                L.tube(bag, mat, [c + d * 0.012, c + d * 0.014 + w * 0.040 + s * side * 0.010], [0.0006, 0.0002], 3)


def skep(bag, at, up=(0, 1, 0), r=0.140, tall=0.245, front=(0, 0, 1), mat='paille_ruche', n=24):
    """Ruche de paille cousue en boudins, trou d'envol en bas devant, poignée au sommet."""
    prof = [(0.004, 0.0), (r * 0.93, 0.0), (r * 1.02, 0.006), (r * 1.03, 0.028), (r * 1.0, 0.075), (r * 0.97, tall * 0.52), (r * 0.86, tall * 0.72), (r * 0.66, tall * 0.88), (r * 0.36, tall * 0.975), (r * 0.12, tall), (0.0006, tall + 0.002)]
    O.lathe(bag, mat, at, up, prof, n, front, ref=r)
    a, u, w = O.basis(up, front)
    top = np.asarray(at, float) + a * tall
    K.closed_tube(bag, 'osier_bord', [top + a * (0.004 + 0.020 * (1 - math.cos(q))) + w * 0.024 * math.sin(q) for q in np.linspace(0, math.tau, 14, endpoint=False)], 0.0062, 5, u, ref=K.CORD)
    return a, u, w


def skep_paint(at, up, front, r, tall, band=0.020, seed=3):
    a, u, w = O.basis(up, front)
    at = np.asarray(at, F)

    def paint(t):
        c, h = Mt.straw(t, (206, 168, 98), (118, 84, 44), band, seed, 0.35)
        d = t.P - at
        y, z, x = d @ a.astype(F), d @ u.astype(F), d @ w.astype(F)
        q = np.maximum(np.hypot(x, np.maximum(y - 0.016, 0)) - 0.021, 0) * 1000
        hole = (z > 0) * L.step(1.4, 0.0, q)
        rim = (z > 0) * np.exp(-(((q - 3.2) / 1.6) ** 2))
        c = L.mix(c, (92, 62, 34), rim * 0.75)
        return L.mix(c, (22, 16, 12), hole * 0.96), h - 0.004 * hole
    return paint


def smoker(h, piece, at=(0, -0.118, 0), r=0.052, tall=0.088, clay='terre_enfumoir', metal='metal_enfumoir', name='enfumoir'):
    """Pot à fumée : terre cuite trouée d'où l'on voit la braise, anse de fer à l'origine."""
    bag = L.Kitbag()
    at = np.asarray(at, float)
    O.lathe(bag, clay, at - [0, tall * 0.5, 0], (0, 1, 0), [(0.003, 0.0), (r * 0.62, 0.0), (r * 0.70, 0.004), (r * 0.98, tall * 0.34), (r * 1.0, tall * 0.55), (r * 0.80, tall * 0.86), (r * 0.72, tall * 0.96), (r * 0.80, tall * 1.02), (r * 0.76, tall * 1.06), (r * 0.60, tall * 1.03)], 18, (0, 0, -1))
    O.lathe(bag, clay, at + [0, tall * 0.53, 0], (0, 1, 0), [(r * 0.74, 0.0), (r * 0.70, 0.006), (r * 0.42, 0.018), (r * 0.18, 0.023), (0.0075, 0.030), (0.0095, 0.036), (0.0004, 0.042)], 16, (0, 0, -1))
    O.lathe(bag, metal, at + [0, tall * 0.42, 0], (0, 1, 0), [(r * 0.74, -0.004), (r * 0.79, -0.003), (r * 0.79, 0.003), (r * 0.74, 0.004)], 18, (0, 0, -1))
    y0 = at[1] + tall * 0.42
    K.rope(bag, metal, [(0, y0, -r * 0.80), (0, y0 + 0.028, -r * 0.98), (0, -0.006, -r * 0.62), (0, 0.0, -r * 0.2), (0, 0.0, r * 0.2), (0, -0.006, r * 0.62), (0, y0 + 0.028, r * 0.98), (0, y0, r * 0.80)], 0.0030, 22, 5)
    L.tube(bag, 'bois_anse', [(0, 0.0, -0.040), (0, 0.001, 0.0), (0, 0.0, 0.040)], [0.0090, 0.0105, 0.0090], 8, n=6)
    holes = []
    for k in range(9):
        q = k / 9 * math.tau
        d = np.array([math.sin(q), 0, -math.cos(q)])
        y = -tall * 0.02 + (0.013 if k % 2 else -0.006)
        c = at + d * r * 1.0 + [0, y, 0]
        holes.append(c)
        K.disc(bag, 'lueur_braise', c + d * 0.0006, d, (0, 1, 0), 0.0062, 0.05, 8, 0.0008)
    h.add(piece, bag, name, 60)
    holes = np.array(holes, F)

    def terre(t):
        n = Mt.noise(t, 22, 4, 7)
        c = L.mix((96, 60, 42), (156, 104, 74), L.step(-0.5, 0.5, n))
        ring = np.abs(np.sin((t.P[:, 1] - at[1]) * 420))
        c = c * (0.90 + 0.10 * ring)[:, None]
        d = np.min(np.linalg.norm(t.P[:, None] - holes[None], axis=2), 1)
        c = L.mix(c, (34, 24, 20), L.step(0.013, 0.006, d) * 0.85)
        soot = L.step(0.0, 0.035, t.P[:, 1] - at[1]) * (0.6 + 0.5 * n)
        return L.mix(c, (38, 32, 30), np.clip(soot, 0, 1) * 0.75), (0.0003 * n + 0.0002 * ring).astype(F)
    h.recipes[clay] = terre


def mask(bag, at, normal, up, half=(0.082, 0.108), deep=0.050, mat='osier_masque', rows=9, cols=11):
    """Masque d'osier bombé, vu des deux côtés, avec son bord."""
    n = L.unit(np.asarray(normal, float))
    u = np.asarray(up, float)
    u = L.unit(u - n * (u @ n))
    w = np.cross(u, n)
    at = np.asarray(at, float)
    G = np.zeros((rows, cols, 3))
    for i, y in enumerate(np.linspace(-1, 1, rows)):
        wide = math.sqrt(max(1 - (y * 0.97) ** 2, 0.0))
        for j, x in enumerate(np.linspace(-1, 1, cols)):
            q = (x * wide) ** 2 + y * y
            G[i, j] = at + u * y * half[1] + w * x * wide * half[0] + n * deep * (1 - q) ** 0.8 if q < 1 else at + u * y * half[1] + w * x * wide * half[0]
    S, V = np.linspace(0, half[1] * 2, rows), np.linspace(0, half[0] * 2, cols)
    if np.cross(G[1, 5] - G[0, 5], G[0, 6] - G[0, 5]) @ n < 0:
        bag.grid(mat, G, S, V)
        bag.grid(mat, (G - n * 0.004)[:, ::-1], S, V)
    else:
        bag.grid(mat, G[:, ::-1], S, V)
        bag.grid(mat, G - n * 0.004, S, V)
    K.closed_tube(bag, 'osier_bord', [at + u * math.sin(q) * half[1] + w * math.cos(q) * half[0] - n * 0.002 for q in np.linspace(0, math.tau, 30, endpoint=False)], 0.0058, 5, n, ref=K.CORD)


def bee(bag, at, normal, way, size=0.0062):
    n = L.unit(np.asarray(normal, float))
    w = np.asarray(way, float)
    w = L.unit(w - n * (w @ n))
    s = np.cross(n, w)
    at = np.asarray(at, float) + n * size * 0.7
    K.ball(bag, 'abeille', at, size, w, 5, 6, 1.45)
    for k in (-1, 1):
        a, b = at + n * size * 0.75, at + n * size * 1.1 - w * size * 1.9 + s * k * size * 1.2
        c = at + n * size * 1.0 - w * size * 0.5 + s * k * size * 1.5
        bag.add('aile', [a, b, c], [(0, 1, 2), (2, 1, 0)], [(0, 0), (1, 0.5), (0.5, 1), (0.5, 1), (1, 0.5), (0, 0)])


def heap(h, piece, at, long, squash, r, high, mat='grain_tas', name='grains', tris=360, seed=1, axis=(0, 1, 0)):
    """Tas de grains bombé, au ras d'un sac."""
    a, u, w = O.basis(axis, long)
    at = np.asarray(at, float)
    f = L.Field(*[L.ticks(c - r - 0.02, c + r + 0.02, 0.0030 * h.step) for c in at])
    rot = np.stack([u, a, w], 1)
    f.shape(lambda X, Y, Z: _ellipsoid(X, Y, Z, at, rot, (r, high, r * squash)), [x[0] for x in f.ax], [x[-1] for x in f.ax], 0.001)
    f.push(lambda p, n: (0.0016 * (0.6 - L.cells(p, 240, seed)[0]) + 0.004 * L.fbm(p, 16, 2, seed)).astype(F))
    ob = f.object(name, mat, tris)
    L.cull(ob, lambda v: ((v - at) @ a) < -0.004)
    h.pieces[piece].append(ob)


def _ellipsoid(X, Y, Z, at, rot, radii):
    q = np.stack([a.ravel() for a in np.broadcast_arrays(X, Y, Z)], 1) - at.astype(F)
    q = q @ rot.astype(F) / np.asarray(radii, F)
    d = np.linalg.norm(q, axis=1)
    return ((d - 1) * min(radii)).reshape(np.broadcast_shapes(X.shape, Y.shape, Z.shape)).astype(F)


def paints(h):
    """Couleurs des récoltes : tuiles (u en travers, v du pied à la pointe) et recettes."""
    def root(low, high, top, ring=0.0, seed=1):
        def paint(u, v):
            n = L.fbm(np.stack([u * 5, v * 9, 0 * u], 1).astype(F), 1.0, 3, seed)
            c = L.mix(low, high, np.clip(0.5 + 0.6 * n + 0.25 * np.sin(u * math.tau), 0, 1))
            if ring:
                k = np.abs(((v * 11 + 0.4 * n) % 1) - 0.5)
                c = c * (1 - ring * L.step(0.16, 0.03, k) * (np.sin(u * 19 + v * 30) > -0.2))[:, None]
            return L.mix(c, top[0], L.step(top[1] + 0.08 * n, top[2], v))
        return paint

    def leaf(dark, light, vein, white=0.0, seed=1, pairs=7):
        def paint(u, v):
            x = np.abs(u - 0.5) * 2
            n = L.fbm(np.stack([u * 7, v * 8, 0 * u], 1).astype(F), 1.0, 3, seed)
            c = L.mix(dark, light, np.clip(0.45 + 0.5 * n + 0.25 * x, 0, 1))
            rib = np.abs(((v * pairs - x * 1.5) % 1) - 0.5)
            c = L.mix(c, vein, np.clip(L.step(0.10, 0.02, rib) * L.step(1.0, 0.5, x) * 0.6 + L.step(0.085 * (1.1 - v), 0.02, x) * 0.9, 0, 1))
            return L.mix(c, (190, 192, 156), L.step(0.34, 0.0, v) * white)
        return paint

    def poireau(u, v):
        s = L.gnoise(np.stack([u * 26, v * 2, 0 * u], 1).astype(F), 3)
        c = L.mix((200, 196, 164), (128, 146, 92), L.step(0.30, 0.52, v))
        c = L.mix(c, (54, 80, 60), L.step(0.50, 0.78, v))
        c = L.mix(c, (118, 96, 62), L.step(0.05, 0.0, v))
        return c * (1 + 0.16 * s)[:, None]

    def oignon(u, v):
        s = L.gnoise(np.stack([u * 22, v * 1.5, 0 * u], 1).astype(F), 5)
        c = L.mix((142, 84, 38), (196, 134, 70), np.clip(0.5 + 0.7 * s, 0, 1))
        return L.mix(c, (186, 158, 104), L.step(0.80, 1.0, v))

    def ble(t):
        s = L.pmap(lambda p: L.gnoise(p, 4), np.stack([t.V * 900, t.S * 60, 0 * t.S], 1).astype(F))
        return L.mix((150, 112, 54), (206, 168, 96), np.clip(0.55 + 0.5 * s, 0, 1)), np.zeros(len(t), F)

    def abeille(t):
        on = np.sin(t.S * 1500) > 0.0
        c = np.where(on[:, None], np.array((190, 132, 44), F), np.array((36, 26, 20), F))
        return c.astype(F), np.zeros(len(t), F)
    unit = lambda paint, res=1.0, lie='down': T.Swatch(paint, 1.0, 1.0, res, unit=True, lie=lie)
    h.swatches.update({
        'carotte': unit(root((150, 70, 24), (198, 108, 44), ((112, 116, 60), 0.05, 0.0), 0.30, 2), 1.0),
        'navet': unit(root((176, 166, 142), (204, 196, 172), ((122, 56, 82), 0.42, 0.74), 0.0, 3), 1.0),
        'feuille_navet': unit(leaf((48, 70, 36), (90, 112, 58), (150, 156, 104), 0.0, 4)),
        'feuille_chou': unit(leaf((84, 108, 84), (132, 150, 114), (186, 192, 158), 0.75, 5), 1.3),
        'poireau': unit(poireau, 1.0), 'oignon': unit(oignon, 0.9),
        'fane': unit(leaf((44, 72, 32), (86, 116, 52), (120, 140, 74), 0.0, 6), 0.8),
        'aile': unit(lambda u, v: np.tile(np.array((176, 172, 158), F), (len(u), 1)), 0.4)})
    h.recipes.update({
        'osier': lambda t: Mt.wicker(t, (150, 112, 68), (76, 50, 30), seed=3), 'osier_masque': lambda t: Mt.wicker(t, (158, 120, 74), (80, 54, 32), 0.0085, 0.020, seed=4),
        'fane_tige': lambda t: (np.tile(np.array((96, 118, 58), F), (len(t), 1)), np.zeros(len(t), F)), 'ble': ble, 'abeille': abeille,
        'grain_tas': grain, 'metal_enfumoir': lambda t: M.iron(t, (70, 66, 62), (140, 132, 122), rust=(94, 60, 40), amount=0.4, seed=7), 'bois_anse': lambda t: M.timber(t, (92, 62, 38), (156, 112, 70), 8, axis=2, rings=110, crack=0.3)})
    h.dense.update({'abeille': 1.4, 'ble': 0.8, 'fane_tige': 0.4, 'grain_tas': 1.6, 'osier': 1.1, 'osier_masque': 1.3})
    h.cord_swatch('osier_bord', (92, 62, 36), (176, 134, 84))


def grain(t):
    d, e, k = L.pmap(lambda p: L.cells(p, 240, 1), t.P)
    c = L.mix((118, 82, 40), (206, 162, 94), np.clip(0.25 + 0.75 * k, 0, 1))
    return L.mix(c, (70, 46, 24), L.step(0.16, 0.0, e - d) * 0.8), (0.0008 * L.step(0.6, 0.0, d)).astype(F)


def sack(h, piece, at, up, long, r=0.125, tall=0.200, squash=0.72, env=None, mat='lin_sac', name='sac', fill=0.030, folds=9, seed=1, n=44, gather=0.30):
    """Sac de toile ouvert, plein de grain : plis froncés, bord roulé. at : milieu de l'ouverture ;
    up : vers où elle regarde ; env : ce contre quoi il s'appuie. Rend point(angle), sur le bord."""
    a, u, w = O.basis(up, long)
    at = np.asarray(at, float)
    q = np.arange(n) / n * math.tau
    rnd = np.random.default_rng(seed)
    ph = rnd.uniform(0, 6, 3)
    fold = np.sin(folds * q + ph[0] + 0.9 * np.sin(2 * q + ph[1])) + 0.45 * np.sin((folds * 2 - 3) * q + ph[2])
    prof = [(1.00, 0.00, 0.55), (0.985, 0.05, 0.75), (0.96, 0.13, 1.1), (0.99, 0.26, 1.3), (1.06, 0.42, 1.1), (1.13, 0.60, 0.8), (1.12, 0.76, 0.7), (0.95, 0.89, 1.0), (0.62, 0.97, 1.3), (gather, 1.0, 1.0), (0.02, 1.01, 0.2)]
    rows = []
    for k, t, f in prof:
        lay = L.step(0.0, 0.7, t)                                             # l'anneau du haut suit l'ouverture, le bas pend droit
        ax = L.unit(a * (1 - lay) + np.array([0, 1.0, 0]) * lay)
        u1 = L.unit(u - ax * (u @ ax))
        w1 = np.cross(ax, u1)
        c = at - np.array([0, tall * t, 0]) - a * 0.0
        rr = r * k * (1 + 0.052 * f * fold + 0.030 * np.sin(2 * q + 0.8 + 2.5 * t) * t)
        dip = a * (0.0060 * fold * (1 - L.step(0.0, 0.30, t)))[:, None]                # le bord fait des vagues
        rows.append(c + dip + rr[:, None] * (np.cos(q)[:, None] * u1 + np.sin(q)[:, None] * w1 * squash))
    G = np.array(rows)
    if env is not None:                                                        # il s'aplatit contre le corps
        p = G.reshape(-1, 3)
        for _ in range(3):
            v = env.value(p)
            near = v < 0.005
            if near.any():
                p[near] += env.normal(p[near], 0.02) * (0.005 - v[near])[:, None]
        G = p.reshape(G.shape)
    rim = G[0]
    mid = rim.mean(0)
    out = L.unit(rim - mid)
    inner = [rim + a * 0.006 + out * 0.004, rim + a * 0.004 - out * 0.006, rim - a * fill * 0.5 - out * 0.008, rim - a * (fill + 0.012) - out * 0.012]
    bag = L.Kitbag()
    full = np.array(inner[::-1] + list(G))
    S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(full, axis=0), axis=2).mean(1))])
    bag.grid(mat, full, S, np.linspace(0, 1, n + 1) * math.tau * r * 0.87, closed=True)
    h.add(piece, bag, name, 60)
    bag = L.Kitbag()                                                           # le grain, un peu bombé
    base = rim - a * fill - out * 0.007
    dome = [mid - a * fill + (base - (mid - a * fill)) * k + a * (0.020 * (1 - k * k) + 0.0022 * np.sin(5 * q + 9 * k)[:, None] * (k > 0.05)) for k in (1.0, 0.85, 0.66, 0.45, 0.24, 0.02)]
    bag.grid('grain_tas', np.array(dome), np.linspace(0, r, 6), np.linspace(0, 1, n + 1) * math.tau * r * 0.8, closed=True)
    for _ in range(46):
        k, b = math.sqrt(rnd.random()) * 0.92, rnd.uniform(0, math.tau)
        p = mid - a * fill + (np.cos(b) * u + np.sin(b) * w * squash) * r * k * 0.95 + a * (0.020 * (1 - k * k) + 0.0010)
        d = L.unit(rnd.normal(0, 1, 3) * [1, 0.25, 1])
        L.tube(bag, 'ble', [p - d * 0.0042, p, p + d * 0.0042], [0.0007, 0.0024, 0.0007], 5)
    h.add(piece, bag, name + '_grain', 70)
    return lambda b: rim[int(round((b % math.tau) / math.tau * n)) % n] + a * 0.004


def clog_straw(h, count=34, seed=4, mat='paille'):
    """Paille qui dépasse des sabots."""
    bag = L.Kitbag()
    rnd = np.random.default_rng(seed)
    for k in range(count):
        a = k / count * math.tau + rnd.normal(0, 0.06)
        p = np.array([0.034 * math.sin(a), -0.412 + 0.076 + 0.006 * rnd.random(), 0.012 - 0.047 * math.cos(a)])
        w = L.unit(np.array([math.sin(a) * rnd.uniform(0.3, 1.1), rnd.uniform(0.4, 1.0), -math.cos(a) * rnd.uniform(0.3, 1.1)]))
        L.tube(bag, mat, [p - w * 0.012, p + w * 0.014, p + w * rnd.uniform(0.022, 0.040) - [0, 0.006, 0]], [0.0020, 0.0017, 0.0010], 3)
    h.add('pied_d', bag, 'paille')
    h.swatches[mat] = T.Swatch(M.flat_tile((140, 108, 58), (214, 184, 118), 3, 5.0, 14.0), 0.04, 0.012, 1.0, unit=True)


def gourd(h, piece, at, up=(0.05, 1, 0), size=1.0, name='gourde'):
    """Gourde de calebasse : deux ventres, cordon au cou, bouchon de bois."""
    bag = L.Kitbag()
    k = size
    O.lathe(bag, 'ecorce_gourde', at, up, [(0.002 * k, -0.150 * k), (0.026 * k, -0.146 * k), (0.043 * k, -0.126 * k), (0.049 * k, -0.100 * k), (0.043 * k, -0.074 * k), (0.026 * k, -0.054 * k), (0.018 * k, -0.044 * k), (0.022 * k, -0.034 * k), (0.030 * k, -0.018 * k), (0.028 * k, -0.002 * k), (0.016 * k, 0.012 * k), (0.0095 * k, 0.018 * k), (0.0095 * k, 0.026 * k)], 14)
    O.lathe(bag, 'bois_bouchon', np.asarray(at, float) + L.unit(np.asarray(up, float)) * 0.022 * k, up, [(0.0082 * k, 0.0), (0.0082 * k, 0.008 * k), (0.0105 * k, 0.010 * k), (0.0095 * k, 0.017 * k), (0.0005, 0.018 * k)], 8)
    a, u, w = O.basis(up)
    for j in range(2):
        K.closed_tube(bag, 'corde', [np.asarray(at, float) - a * (0.0445 - 0.006 * j) * k + (u * math.cos(b) + w * math.sin(b)) * 0.0205 * k for b in np.linspace(0, math.tau, 14, endpoint=False)], 0.0034, 5, a, ref=K.CORD)
    h.add(piece, bag, name, 60)

    def ecorce(t):
        n = Mt.noise(t, 14, 4, 3)
        c = L.mix((134, 88, 42), (188, 138, 74), L.step(-0.5, 0.4, n))
        f = L.step(0.10, 0.45, Mt.noise(t, 46, 3, 5))
        return L.mix(c, (98, 60, 32), f * 0.5), (0.0002 * n).astype(F)
    h.recipes['ecorce_gourde'] = ecorce
    h.recipes['bois_bouchon'] = lambda t: M.timber(t, (88, 58, 36), (150, 106, 66), 5, axis=1, rings=200, crack=0.2)


def comb(bag, at, normal, up, half=(0.056, 0.046), thick=0.021, mat='cire_rayon', drops=3, seed=2):
    """Rayon de miel : plaque arrondie en bas, alvéoles des deux côtés (hexes)."""
    n = L.unit(np.asarray(normal, float))
    u = np.asarray(up, float)
    u = L.unit(u - n * (u @ n))
    w = np.cross(u, n)
    at = np.asarray(at, float)
    rnd = np.random.default_rng(seed)
    m = 26
    q = np.arange(m) / m * math.tau
    bump = 1 + 0.05 * np.sin(3 * q + 1) + 0.04 * np.sin(5 * q + 2)
    x = np.sign(np.cos(q)) * np.abs(np.cos(q)) ** 0.62 * half[0] * bump
    y = np.sign(np.sin(q)) * np.abs(np.sin(q)) ** 0.62 * half[1] * bump
    ring = lambda k, z: at + w * (x * k)[:, None] + u * (y * k)[:, None] + n * z
    for s in (1, -1):
        G = np.array([ring(k, s * thick * z) for k, z in ((0.02, 0.50), (0.5, 0.52), (0.92, 0.50), (1.0, 0.40))])
        X = np.stack([(G - at) @ u, (G - at) @ w], -1)
        G, X = (G, X) if s > 0 else (G[:, ::-1], X[:, ::-1])
        for a in range(3):
            for b in range(m):
                b1 = (b + 1) % m
                idx = [(a, b), (a + 1, b), (a + 1, b1), (a, b1)]
                bag.add(mat, [G[i] for i in idx], [(0, 1, 2), (0, 2, 3)], [tuple(X[idx[j]]) for j in (0, 1, 2, 0, 2, 3)])
    bag.grid('cire_bord', np.array([ring(1.0, thick * 0.40), ring(1.015, 0.0), ring(1.0, -thick * 0.40)]), np.array([0, thick * 0.4, thick * 0.8]), np.linspace(0, 1, m + 1) * 0.3, closed=True)
    for k in range(drops):
        p = at + w * half[0] * rnd.uniform(-0.6, 0.6) - u * half[1] * 0.96 + n * rnd.uniform(-0.3, 0.3) * thick
        ln = rnd.uniform(0.010, 0.024)
        L.tube(bag, 'miel', [p + u * 0.004, p - u * ln * 0.6, p - u * ln, p - u * (ln + 0.004)], [0.0030, 0.0016, 0.0036, 0.0008], 6, n=7)


def honey(t, cell=0.0062, seed=5):
    """Alvéoles : cire pâle, miel ambré, quelques cellules fermées. S : hauteur, V : travers."""
    x, y = t.V / cell, t.S / cell
    r3 = math.sqrt(3.0)
    ax, ay = (x % 1.0) - 0.5, (y % r3) - r3 / 2
    bx, by = ((x - 0.5) % 1.0) - 0.5, ((y - r3 / 2) % r3) - r3 / 2
    one = ax * ax + ay * ay < bx * bx + by * by
    gx, gy = np.where(one, ax, bx), np.where(one, ay, by)
    d = 0.5 - np.maximum(np.abs(gx) * 0.5 + np.abs(gy) * r3 / 2, np.abs(gx))
    key = np.stack([np.round(x - gx, 2), np.round(y - gy, 2), 0 * x], 1).astype(F)
    k = 0.5 + 0.7 * L.gnoise(key * 0.37 + 0.31, seed) + 0.25 * L.gnoise(key * 1.7 + 0.2, seed + 1)
    full = L.step(0.36, 0.42, k)
    wall = L.step(0.10, 0.045, d)
    c = L.mix((84, 46, 18), (206, 128, 34), L.step(0.02, 0.5, d + 0.10 * (k - 0.5)))
    c = L.mix(c, (222, 190, 122), (1 - full) * 0.88)
    c = L.mix(c, (212, 170, 98), wall)
    glint = np.exp(-(((gx + 0.14) / 0.09) ** 2 + ((gy - 0.16) / 0.07) ** 2)) * full
    return L.mix(c, (255, 226, 160), glint * 0.65), (0.0010 * wall - 0.0014 * full * (1 - wall)).astype(F)


def honey_paints(h):
    h.recipes['cire_rayon'] = honey
    h.recipes['cire_bord'] = lambda t: (L.mix((168, 118, 58), (214, 172, 100), L.step(-0.4, 0.4, Mt.noise(t, 60, 3, 4))), (0.0005 * Mt.noise(t, 200, 2, 5)).astype(F))
    h.recipes['miel'] = lambda t: (L.mix((156, 82, 20), (232, 158, 52), np.clip(0.5 + 0.5 * t.U, 0, 1)), np.zeros(len(t), F))
    h.dense.update({'cire_rayon': 1.9, 'miel': 1.4})
