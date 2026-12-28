"""Objets que portent les habitants : pièces tournées, bâtons, bols, paniers, sacs, fagots, filets.

Un objet tenu a sa poignée à l'origine et sa pointe vers -z (repère de la main du jeu) ; les autres
sont donnés dans le repère de la pièce du corps qui les porte."""
import math

import numpy as np

import matieres as Mt
import opus_atours as K
import opus_lib as L

F = np.float32


def basis(axis, up=(0, 1, 0.02)):
    """Deux vecteurs en travers d'un axe."""
    a = L.unit(np.asarray(axis, float))
    u = np.asarray(up, float)
    if abs(a @ L.unit(u)) > 0.98:
        u = np.array([0.0, 0.05, -1.0])
    u = L.unit(u - a * (u @ a))
    return a, u, np.cross(a, u)


def lathe(bag, mat, at, axis, profile, sides=16, up=(0, 1, 0.02), wobble=None, caps=False, ref=None, s0=0.0):
    """Pièce tournée : profile = [(rayon, hauteur le long de l'axe)...] ; S suit le profil, V le tour
    (m) ; wobble(angle, k) : facteur du rayon."""
    a, u, w = basis(axis, up)
    at = np.asarray(at, float)
    t = np.arange(sides) / sides * math.tau
    rows = []
    for k, (r, h) in enumerate(profile):
        rr = np.full(sides, r, float) * (wobble(t, k) if wobble else 1.0)
        rows.append(at + a * h + rr[:, None] * (np.cos(t)[:, None] * u + np.sin(t)[:, None] * w))
    P = np.array(rows)
    prof = np.array(profile, float)
    S = s0 + np.concatenate([[0], np.cumsum(np.hypot(np.diff(prof[:, 0]), np.diff(prof[:, 1])))])
    r = ref or float(prof[:, 0].max())
    bag.grid(mat, P, S, np.linspace(0, 1, sides + 1) * math.tau * r, closed=True, caps=caps)
    return P


def bowl(bag, mat, at, axis=(0, 1, 0), r=0.068, tall=0.046, thick=0.006, sides=18, chip=0.0, seed=1):
    """Bol creusé : dehors, bord, dedans."""
    rnd = np.random.default_rng(seed)
    bump = rnd.uniform(-1, 1, 6)
    wob = (lambda t, k: 1 + 0.02 * np.sin(2 * t + 1) + chip * sum(b * np.exp(-(((t - i) % math.tau) / 0.25) ** 2) for i, b in enumerate(bump)) * (k in (4, 5))) if chip else None
    prof = [(0.004, 0.0), (r * 0.46, 0.0), (r * 0.70, tall * 0.16), (r * 0.93, tall * 0.55), (r, tall), (r - thick * 0.5, tall + thick * 0.35), (r - thick, tall - 0.001), (r * 0.80, tall * 0.50), (r * 0.52, tall * 0.24), (0.004, tall * 0.18)]
    lathe(bag, mat, at, axis, prof, sides, wobble=wob)


def stick(bag, mat, points, r0, r1, knots=5, sides=7, seed=1, n=22, unit=False):
    """Bâton noueux : renflements, bouts arrondis."""
    rnd = np.random.default_rng(seed)
    P = L.spline(points, n)
    t = np.linspace(0, 1, n)
    R = r0 + (r1 - r0) * t
    for _ in range(knots):
        c = rnd.uniform(0.05, 0.95)
        R = R + rnd.uniform(0.15, 0.38) * (r0 + r1) / 2 * np.exp(-(((t - c) / 0.03) ** 2))
    P = P + np.stack([np.interp(t, np.linspace(0, 1, 9), rnd.normal(0, 0.10, 9)) * (r0 + r1), 0 * t, 0 * t], 1)
    R[0], R[-1] = R[0] * 0.55, R[-1] * 0.55
    L.tube(bag, mat, P, R, sides, unit=unit)


def net(bag, mat, cloth, cell=6, r=0.0016, sides=3, rows=None, step=2, lift=0.002, knots=None, big=2.0, where=None):
    """Filet de pêche : les cordons suivent les diagonales d'une étoffe simulée. cell : maille, en
    colonnes ; step : rangées entre deux points ; where(points) : où il existe."""
    P = cloth.P + cloth.N * lift
    n, m = P.shape[:2]
    r0, r1 = rows or (0, n - 1)
    pick = np.arange(r0, r1 + 1, step)
    if pick[-1] != r1:
        pick = np.append(pick, r1)
    starts = range(0, m, cell) if cloth.closed else range(-(r1 - r0), m + (r1 - r0), cell)
    count = 0
    for way in (1, -1):
        for start in starts:
            k = start + way * (pick - r0)
            ok = np.ones(len(k), bool) if cloth.closed else (k >= 0) & (k < m)
            line, up = P[pick, k % m], cloth.N[pick, k % m]
            if where is not None:
                ok = ok & np.asarray(where(line), bool)
            i = np.nonzero(ok)[0]
            for part in np.split(i, np.nonzero(np.diff(i) > 1)[0] + 1):
                if len(part) >= 2:
                    L.tube(bag, mat, line[part], r, sides, up=up[part], ref=K.CORD, caps=False)
                    count += 1
                    if knots and way > 0:
                        for q in line[part][::max(cell // step // 2, 1)]:
                            K.ball(bag, mat, q, r * big, rows=2, sides=4)
    return count


def faggot(bag, mat, twig, center, axis, count=34, long=0.80, r=0.085, seed=1, sides=5, flat=0.80, up=(0, 1, 0), cut=None):
    """Fagot : branches serrées, bouts inégaux, brindilles. Rend (axe, haut, travers)."""
    rnd = np.random.default_rng(seed)
    a, u, w = basis(axis, up)
    c = np.asarray(center, float)
    golden = math.pi * (3 - math.sqrt(5))
    for k in range(count):
        q = math.sqrt((k + 0.5) / count) * r
        b = k * golden
        size = rnd.uniform(0.0075, 0.0135) * (1.15 if k > count * 0.6 else 1.0)
        off = u * math.cos(b) * q * flat + w * math.sin(b) * q
        ln = long * rnd.uniform(0.72, 1.12)
        slide = rnd.uniform(-0.07, 0.07)
        tilt = (u * rnd.normal(0, 0.030) + w * rnd.normal(0, 0.030))
        bow = (u * rnd.normal(0, 0.014) + w * rnd.normal(0, 0.014))
        A, B = c + off * 1.06 + a * (slide - ln / 2) - tilt, c + off * 1.06 + a * (slide + ln / 2) + tilt
        mid = c + off + bow
        bark = mat[k % len(mat)] if isinstance(mat, (list, tuple)) else mat
        L.tube(bag, bark, [A, (A + mid) / 2 + bow * 0.5, mid, (B + mid) / 2 + bow * 0.4, B], np.array([1.0, 1.08, 1.0, 0.90, 0.72]) * size, sides, n=6, caps=not cut)
        if cut:                                                   # bouts sciés, plus clairs
            for p, q, r_ in ((A, A - mid, size), (B, B - mid, size * 0.72)):
                lathe(bag, cut, p - L.unit(q) * 0.001, q, [(r_ * 1.02, 0.0), (0.0004, 0.0015)], sides)
        if k > count * 0.45 and rnd.random() < 0.65:              # brindille qui dépasse
            t = rnd.choice([-1, 1])
            p = mid + a * t * ln * rnd.uniform(0.25, 0.45)
            o = L.unit(off + a * t * r * 0.9 + u * rnd.normal(0, 0.02))
            L.tube(bag, twig or bark, [p, p + o * 0.05, p + o * 0.10 + a * t * 0.03], [size * 0.5, size * 0.35, size * 0.12], 4, n=4)
    return a, u, w


def loop_rope(bag, mat, center, axis, r, cord=0.006, turns=2, flat=0.84, up=(0, 1, 0), seed=1):
    """Tours de corde qui serrent un paquet rond."""
    a, u, w = basis(axis, up)
    c = np.asarray(center, float)
    n = 24
    for k in range(turns):
        t = np.arange(n) / n * math.tau
        P = np.array([c + a * ((k - (turns - 1) / 2) * cord * 2.0 + 0.004 * math.sin(2 * x + seed)) + u * math.cos(x) * r * flat + w * math.sin(x) * r for x in t])
        K.closed_tube(bag, mat, P, cord, 5, a, ref=K.CORD)


def sling(bag, mat, field, points, width, faces, thick=0.0045, lift=0.004, n=72, pull=260, hollow=0.12):
    """Courroie tendue entre deux attaches écartées du corps (les bouts d'un instrument, d'un éventaire) : couchée
    sur le corps là où elle le touche, droite dans le vide. points : d'une attache à l'autre, en passant par le
    corps ; faces : de quel côté regarde son cuir à chaque attache."""
    P = K.resample(L.spline(points, n * 3), n)
    P = K.smooth_line(np.where((field.value(P) < 0.03)[:, None], field.settle(P, lift), P), 2)       # d'abord posée là où on l'a voulue
    for _ in range(pull):
        N, T = field.normal(P, 0.025).astype(float), L.unit(np.gradient(P, axis=0))
        way = np.zeros_like(P)
        way[1:-1] = ((P[:-2] + P[2:]) / 2 - P[1:-1]) * 0.9
        held = N * np.maximum((way * N).sum(1), 0)[:, None] + T * (way * T).sum(1)[:, None]      # sur le corps, elle ne glisse pas de travers
        P += np.where((field.value(P) < lift + 0.001)[:, None], held, way)
        P[1:-1] += (N * np.clip(lift - field.value(P), 0, 0.02)[:, None])[1:-1]
    on = np.nonzero(field.value(P) < lift + 0.004)[0]
    first, last, S = on[0], on[-1], L.arc_length(P)
    ease = lambda a, b: (lambda t: (t * t * (3 - 2 * t))[:, None])(np.clip((S - a) / (b - a), 0, 1))
    N = field.normal(P, 0.025).astype(float)
    start, end = ease(S[0], S[first]), 1 - ease(S[last], S[-1])
    N = np.where(start < 1, np.asarray(faces[0], float) * (1 - start) + N[first] * start, N)
    N = np.where(end < 1, np.asarray(faces[1], float) * (1 - end) + N[last] * end, N)
    T = L.unit(np.gradient(P, axis=0))
    N = K.smooth_line(N, 10)
    N = L.unit(N - T * (N * T).sum(1, keepdims=True))
    B, laid = np.cross(N, T), K.smooth_line(np.clip(1 - (field.value(P) - lift) / 0.010, 0, 1)[:, None], 2)      # 1 : couchée sur le corps
    rows = []
    for c, h in ((-1.0, 0.0), (-1.0, 0.62), (-0.90, 1.0), (-0.45, 1 - hollow), (0.0, 1 - hollow * 0.8), (0.45, 1 - hollow), (0.90, 1.0), (1.0, 0.62), (1.0, 0.0)):
        q = P + B * c * width / 2
        gap = K.smooth_line(np.clip(field.value(q) - lift, -0.025, 0.025)[:, None], 6)
        q = q - N * gap * 0.85 * laid + N * (h * thick - (0.004 * laid if h == 0 else 0))
        rows.append(q + (N * np.clip(lift + h * thick * 0.92 - field.value(q), 0, 0.03)[:, None] if h > 0 else 0))
    half = width / 2
    bag.grid(mat, np.stack(rows, 1), S, np.array([-half - thick, -half, -half * 0.9, -half * 0.45, 0.0, half * 0.45, half * 0.9, half, half + thick, half * 3 + thick]), closed=True, caps=True)


def fish(bag, mat, at, way, normal, long=0.13, tall=0.036, seed=1):
    """Petit poisson séché, vu de côté. Tuile : S de la tête à la queue, V de bas en haut."""
    t = L.unit(way)
    n = L.unit(np.asarray(normal, float) - t * (np.asarray(normal, float) @ t))
    b = np.cross(n, t)
    prof = [(0.0, 0.05, 0.05), (0.06, 0.42, 0.34), (0.20, 0.86, 0.50), (0.40, 1.0, 0.46), (0.62, 0.72, 0.30), (0.80, 0.34, 0.16), (0.88, 0.24, 0.09), (0.94, 0.62, 0.05), (1.0, 1.05, 0.03)]
    a = np.arange(8) / 8 * math.tau
    P = np.array([np.asarray(at) + t * long * s + (b * np.cos(a)[:, None] * h + n * np.sin(a)[:, None] * d) * tall / 2 for s, h, d in prof])
    bag.grid(mat, P, np.array([s for s, _, _ in prof]), np.linspace(0, 1, 9), closed=True, caps=False)
    for s, h0, h1, side in ((0.36, 0.95, 1.45, 1), (0.52, -0.85, -1.25, -1)):
        q = np.asarray(at) + t * long * s
        fin = np.array([[q + b * tall / 2 * h0, q + t * long * 0.16 + b * tall / 2 * h0 * 0.75], [q + t * 0.012 + b * tall / 2 * h1, q + t * long * 0.20 + b * tall / 2 * h1 * 0.85]])
        bag.grid(mat, fin, np.array([0.90, 0.98]), np.array([0.1, 0.9]))
        bag.grid(mat, fin[:, ::-1], np.array([0.90, 0.98]), np.array([0.9, 0.1]))


def fish_tile(back=(74, 78, 74), side=(158, 150, 126), belly=(196, 180, 146), seed=1):
    def paint(u, v):
        y = 0.5 - 0.5 * np.cos(u * math.tau)              # 0 et 1 : dos, 0,5 : ventre
        n = L.fbm(np.stack([v * 9, u * 6, 0 * u], 1).astype(F), 1.0, 3, seed)
        c = L.mix(back, side, L.step(0.10, 0.45, y + 0.10 * n))
        c = L.mix(c, belly, L.step(0.55, 0.90, y))
        d, d2, k = L.cells(np.stack([v * 26, y * 9, 0 * u], 1).astype(F), 1.0, seed + 1)
        c = c * (0.80 + 0.30 * L.step(0.1, 0.5, d2 - d) * (v < 0.86) + 0.08 * (k - 0.5))[:, None]
        rib = np.abs(((v * 24 + y * 2) % 1) - 0.5)
        c = c * (1 - 0.18 * L.step(0.16, 0.04, rib) * (v > 0.24) * (v < 0.82))[:, None]
        c = L.mix(c, (30, 26, 24), L.step(0.030, 0.020, np.hypot((v - 0.095), (np.minimum(y, 1) - 0.30) * 0.28)))
        c = L.mix(c, (70, 56, 44), np.exp(-(((v - 0.20) / 0.012) ** 2)) * 0.6)
        ray = np.sin(y * 60 + v * 20) * (v > 0.86)
        return np.minimum(c * (1 + 0.16 * ray + 0.14 * n)[:, None], 255)
    return paint


def birch(t, seed=0, white=(196, 190, 176), dark=(48, 42, 38)):
    """Écorce de bouleau : blanche, traits sombres en travers. S le long, V autour."""
    n = Mt.noise(t, 30, 3, seed)
    c = L.mix((150, 140, 124), white, L.step(-0.4, 0.3, n))
    q = np.stack([t.S * 95, t.V * 26, 0 * t.S], 1).astype(F)
    c = L.mix(c, dark, L.step(0.34, 0.52, L.gnoise(q, seed + 1)) * 0.85)
    c = L.mix(c, (108, 84, 62), L.step(0.25, 0.5, Mt.noise(t, 11, 3, seed + 2)) * 0.5)
    return c, 0.0004 * n


def rings(t, light=(196, 162, 112), dark=(140, 104, 66), seed=0):
    """Bois de bout : cernes. V autour, S du bord au cœur."""
    n = Mt.noise(t, 60, 2, seed)
    c = L.mix(dark, light, 0.5 + 0.35 * np.sin(t.S * 5200) + 0.3 * n)
    return c, np.zeros(len(t), F)
