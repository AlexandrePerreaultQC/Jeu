"""Glace et cristaux de la montagne (lieu 47) : aiguilles taillées, gerbes, plaques, chutes gelées, et l'œuf du dragon."""
import numpy as np

from chantier import TILE, UP, along, grid, lengths, mix, spline, step, tints, turn, unit


def basis(way):
    """Repère dont l'axe y suit way."""
    y = unit(way)
    x = unit(np.cross(y, (0.0, 0, 1) if abs(y[2]) < 0.9 else (1.0, 0, 0)))
    return np.stack([x, y, np.cross(x, y)], 1)


def shard(bag, mat, at, way, r, rng, tint=1.0, sides=6, tip=0.30, foot=0.78, flat=1.0, fade=0.55):
    """Aiguille taillée : prisme irrégulier qui finit en pointe. way : de la base à la pointe ; fade : part de lumière gardée au pied."""
    at, way = np.asarray(at, float), np.asarray(way, float)
    L = np.linalg.norm(way)
    m = basis(way)
    a = (np.arange(sides) + rng.uniform(-0.22, 0.22, sides)) * 2 * np.pi / sides + rng.uniform(0, 6.3)
    k = rng.uniform(0.82, 1.12, sides)
    cut = 1 - tip * rng.uniform(0.7, 1.35, sides)                                     # les facettes de la pointe ne partent pas de la même hauteur
    rows = [(np.zeros(sides), foot), (np.full(sides, 0.42), 1.0), (cut, 0.90)]
    V = [np.stack([np.cos(a) * k * r * w, h * L, np.sin(a) * k * r * w * flat], 1) for h, w in rows]
    V.append(np.array([[rng.uniform(-0.3, 0.3) * r, L, rng.uniform(-0.3, 0.3) * r]]))
    v = np.vstack(V)
    j = np.arange(sides)
    n = (j + 1) % sides
    f = [np.concatenate([np.stack([q * sides + j, (q + 1) * sides + j, q * sides + n], 1), np.stack([q * sides + n, (q + 1) * sides + j, (q + 1) * sides + n], 1)]) for q in range(2)]
    f = np.concatenate(f + [np.stack([2 * sides + j, np.full(sides, 3 * sides), 2 * sides + n], 1)])
    c = np.asarray(tint, float) * (fade + (1.12 - fade) * step(0, 0.9, v[:, 1] / L))[:, None]
    p = v @ m.T + at
    side = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
    if np.sum(side * (p[f].mean(1) - at - (p[f].mean(1) - at) @ m[:, 1:2] * m[:, 1])) < 0:
        f = f[:, ::-1]
    c = c[f.ravel()] * np.repeat(rng.uniform(0.80, 1.10, len(f)), 3)[:, None]          # chaque facette a sa clarté
    return bag.boxed(mat, p[f.ravel()], np.arange(len(f) * 3).reshape(-1, 3), np.clip(c, 0, 1), 0.0, rng)


def burst(bag, mat, at, high, rng, count=7, tint=(1, 1, 1), normal=UP, open_=0.75, thin=0.13, tints_=None, tall=1.0):
    """Gerbe : une grande aiguille et sa famille, qui s'ouvrent autour de normal."""
    at, m = np.asarray(at, float), basis(normal)
    for k in range(count):
        t = k / max(count - 1, 1)
        a = k * 2.39996 + rng.uniform(-0.4, 0.4)
        lean = open_ * (0.10 + 0.90 * t) * rng.uniform(0.75, 1.2)
        d = m @ np.array((np.cos(a) * np.sin(lean), np.cos(lean) * tall, np.sin(a) * np.sin(lean)))
        L = high * (1.0 - 0.62 * t) * rng.uniform(0.82, 1.12)
        c = np.asarray(tint if tints_ is None else tints_[int(rng.integers(len(tints_)))], float)
        shard(bag, mat, at + m @ np.array((np.cos(a), 0, np.sin(a))) * high * 0.10 * t - unit(d) * high * 0.08, d * L, L * thin * rng.uniform(0.8, 1.25), rng, np.clip(c * rng.uniform(0.85, 1.1), 0, 1))
    return bag


def glaze(bag, center, r, height, rng, tint=(0.86, 0.95, 1.0), mat='glace', rings=5, sides=26, edge=0.05, lobes=0.16):
    """Plaque de verglas : un disque qui a coulé, plus épais au milieu ; height(x, z) donne le dessus."""
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    w = 1 + lobes * (np.sin(a * 3 + rng.uniform(0, 6)) * 0.6 + np.sin(a * 5 + rng.uniform(0, 6)) * 0.4 + np.sin(a * 9 + rng.uniform(0, 6)) * 0.25)
    t = np.concatenate([[0.0], np.linspace(0.3, 1, rings)])
    V = [np.array([[center[0], 0, center[1]]])]
    for q in t[1:]:
        V.append(np.stack([center[0] + np.cos(a) * r * q * w, np.full(sides, q), center[1] + np.sin(a) * r * q * w], 1))
    v = np.vstack(V)
    lift = np.concatenate([[1.0], np.repeat(np.sqrt(np.clip(1 - t[1:] ** 4, 0, 1)), sides)])
    v[:, 1] = height(v[:, 0], v[:, 2]) + edge * lift + 0.004
    j = np.arange(sides)
    n = (j + 1) % sides
    f = [np.stack([np.zeros(sides, int), 1 + n, 1 + j], 1)]
    for q in range(rings - 1):
        o = 1 + q * sides
        f += [np.stack([o + j, o + n, o + sides + j], 1), np.stack([o + n, o + sides + n, o + sides + j], 1)]
    f = np.vstack(f)
    face = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    if face[:, 1].sum() < 0:
        f = f[:, ::-1]
    c = np.asarray(tint, float) * (0.80 + 0.25 * np.concatenate([[0], np.repeat(t[1:], sides)]))[:, None]
    return bag.add(mat, v, f, v[:, [0, 2]] / TILE[mat][0], np.clip(c, 0, 1), smooth=True)


def fall(bag, line, wide, rng, out, mat='glace', tint=(0.84, 0.94, 1.0), lobes=5, deep=0.55, seg=None, spread=1.25, drips=True, snow=True):
    """Chute gelée : une nappe de colonnes soudées qui suit line (du haut vers le bas) ; out : vers où elle regarde."""
    p = np.asarray(line, float)
    n = seg or max(5, int(lengths(p)[-1] / 1.3))
    p = np.stack([np.interp(np.linspace(0, lengths(p)[-1], n), lengths(p), p[:, k]) for k in range(3)], 1)
    o = unit(np.asarray(out, float) * (1, 0, 1))
    side = np.cross(UP, o)
    u = np.linspace(-1, 1, lobes * 4 + 1)
    t = np.linspace(0, 1, n)
    phase = rng.uniform(0, 6.3, 4)
    W = wide * (0.72 + (spread - 0.72) * t ** 1.4) * (1 + 0.10 * np.sin(t * 9 + phase[0]))
    warp = u[None] * lobes / 2 + 0.22 * np.sin(t[:, None] * 5 + u[None] * 3 + phase[1])
    lobe = np.abs(np.cos(np.pi * warp)) ** 0.7
    big = np.sqrt(np.clip(1 - u ** 2, 0, 1))[None]
    bulge = deep * big * (0.35 + 0.65 * lobe) * (0.55 + 0.75 * t[:, None] ** 0.8) * (1 + 0.22 * np.sin(t[:, None] * 13 + 2 * warp + phase[2]))
    P = p[:, None] + side * (u[None] * W[:, None] / 2)[..., None] + o * (bulge - 0.12)[..., None]
    e1, e2 = np.gradient(P, axis=1), np.gradient(P, axis=0)
    N = unit(np.cross(e1, e2))
    N = N * np.where((N @ o).mean() < 0, -1, 1)
    uv = np.stack([np.broadcast_to(u[None] * wide / 2 / TILE[mat][0], P.shape[:2]), np.broadcast_to((lengths(p) / TILE[mat][1] / 1.8)[:, None], P.shape[:2])], -1) + rng.random(2)
    c = np.asarray(tint, float) * (0.62 + 0.50 * lobe[..., None]) * (0.90 + 0.16 * np.sin(t * 7 + phase[3]))[:, None, None]
    c = mix(c, (0.97, 0.99, 1.0), (0.75 * step(0.10, 0.0, t))[:, None, None])
    mid = P[n // 2, len(u) // 2]
    flip = np.dot(np.cross(P[n // 2, len(u) // 2 + 1] - mid, P[n // 2 + 1, len(u) // 2] - mid), o) < 0
    grid(bag, mat, P, uv, np.clip(c, 0, 1), N, flip)
    if drips:
        for k in range(int(n * 0.8)):
            i, j = int(rng.integers(1, n - 1)), int(rng.integers(2, len(u) - 2))
            L = rng.uniform(0.5, 1.6) * (0.5 + deep)
            icicle(bag, P[i, j] + o * 0.05, L, L * 0.09, rng, mat, tint)
    return P


def cascade(bag, surface, start, out, wide, reach, rng, top=None, mat='givre', tint=(0.97, 0.99, 1.0), lobes=6, thick=0.55, step_=0.42, drips=26):
    """Cascade gelée qui épouse la roche : surface(points (n, 2)) donne sa hauteur ; de start (x, z) vers out, sur reach mètres.
    top : hauteur d'où elle tombe d'abord dans le vide. La nappe s'élargit en descendant et finit en langue."""
    o = unit(np.asarray(out, float))[:2]
    side = np.array((o[1], -o[0]))
    nr, nu = int(reach / step_) + 1, lobes * 4 + 1
    r, u = np.linspace(0, reach, nr), np.sort(np.clip(np.linspace(-1, 1, nu) + rng.uniform(-0.3, 0.3, nu) / nu, -1, 1))
    t = r / reach
    phase = rng.uniform(0, 6.3, 4)
    W = wide * (0.62 + 0.38 * np.minimum(t * 3, 1)) * np.where(t > 0.8, np.sqrt(np.clip(1 - ((t - 0.8) / 0.21) ** 2, 0.02, 1)), 1) * (1 + 0.12 * np.sin(r * 0.9 + phase[0]))
    Q = np.asarray(start, float) + o * r[:, None, None] + side * (u[None] * W[:, None] / 2)[..., None]
    y = np.full((nr, nu), -1e9)
    for dr in (-0.5, 0.0, 0.5):                                                       # le plus haut des environs : la nappe passe par-dessus les arêtes
        for du in (-0.45, 0.45):
            y = np.maximum(y, surface((Q + o * dr + side * du).reshape(-1, 2)).reshape(nr, nu))
    y = np.minimum.accumulate(y, 0)
    gaps = np.cumsum(rng.uniform(0.45, 1.5, lobes + 1))                                 # des colonnes de toutes les largeurs, soudées
    ends = (gaps - gaps[0]) / (gaps[-1] - gaps[0]) * 2 - 1
    mid, half = (ends[1:] + ends[:-1]) / 2, (ends[1:] - ends[:-1]) / 2 * 1.22
    force = rng.uniform(0.55, 1.25, lobes)
    sway = 0.10 * np.sin(r[:, None] * rng.uniform(0.5, 1.1, lobes) + rng.uniform(0, 6.3, lobes))
    col = np.sqrt(np.clip(1 - ((u[None, :, None] - mid - sway[:, None]) / half) ** 2, 0, 1)) * force
    lobe = np.clip(col.max(2), 0, 1.25)
    big = np.sqrt(np.clip(1 - u ** 2, 0, 1))[None]
    bulge = big * (0.30 + 0.80 * lobe)
    P = np.concatenate([Q + o * (bulge * thick * (1 + 0.25 * np.sin(y * 1.7 + phase[2])))[..., None], (y + thick * bulge * 0.7 - 0.06)[..., None]], 2)[..., (0, 2, 1)]
    if top is not None:                                                                # chute libre : elle part du bord, au-dessus
        high = np.stack([P[0, :, 0], np.full(nu, top), P[0, :, 2]], 1)
        high[:, (0, 2)] = np.asarray(start) + (high[:, (0, 2)] - np.asarray(start)) * 0.86
        P, lobe = np.concatenate([high[None], P]), np.concatenate([lobe[:1], lobe])
    s = np.concatenate([np.zeros((1, nu)), np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2), 0)])
    rows = np.linspace(0, 1, max(8, int(s[-1].mean() / 0.75)))                                 # un rang tous les 75 cm le long de la glace, même dans les à-pics
    where = s / s[-1:]
    P = np.stack([np.stack([np.interp(rows, where[:, k], P[:, k, q]) for q in range(3)], 1) for k in range(nu)], 1)
    lobe = np.stack([np.interp(rows, where[:, k], lobe[:, k]) for k in range(nu)], 1)
    s = rows[:, None] * s[-1:]
    knot = np.sin(s * 1.9 + 7.0 * u[None] + phase[0]) * 0.5 + np.sin(s * 3.7 - 11.0 * u[None] + phase[3]) * 0.3 + rng.normal(0, 0.35, s.shape)       # renflements : l'eau a gelé par vagues
    P[..., (0, 2)] += o * (big * thick * 0.20 * knot)[..., None]
    e1, e2 = np.gradient(P, axis=1), np.gradient(P, axis=0)
    N = unit(np.cross(e1, e2))
    face = np.array((o[0], 0.6, o[1]))
    N = N * np.where((N @ face).mean() < 0, -1, 1)
    uv = np.stack([np.broadcast_to(u[None] * wide / 2 / TILE[mat][0], s.shape), s / TILE[mat][1]], -1) + rng.random(2)
    fall_ = np.clip(np.linalg.norm(np.gradient(P, axis=0)[..., (0, 2)], axis=2) / np.maximum(np.linalg.norm(np.gradient(P, axis=0), axis=2), 1e-6), 0, 1)
    c = np.asarray(tint, float) * mix((0.36, 0.66, 0.86), (1.0, 1.0, 1.0), step(0.1, 0.95, lobe + 0.22 * knot)[..., None])
    c = mix(c, (0.97, 0.99, 1.0), (0.80 * step(0.75, 0.97, fall_))[..., None])          # la neige tient sur les replats
    i, j = len(P) // 2, nu // 2
    flip = np.dot(np.cross(P[i, j + 1] - P[i, j], P[i + 1, j] - P[i, j]), N[i, j]) < 0
    grid(bag, mat, P, uv, np.clip(c, 0, 1), N, flip)
    drop = -np.diff(P[..., 1], axis=0)
    edges = np.argwhere(drop[:, 2:-2] > 1.6)
    for i, j in edges[rng.permutation(len(edges))[:drips]]:
        L = min(rng.uniform(0.7, 2.6), drop[i, j + 2] * 0.8)
        icicle(bag, P[i, j + 2] + face * (1, 0, 1) * 0.12, L, 0.05 + 0.055 * L, rng, mat, tint)
    return P


def icicle(bag, at, long, r, rng, mat='givre', tint=(0.90, 0.97, 1.0), sides=5):
    """Glaçon pendu en at."""
    at = np.asarray(at, float)
    a = np.arange(sides) * 2 * np.pi / sides + rng.uniform(0, 6)
    top = np.stack([np.cos(a) * r, np.full(sides, 0.12 * long), np.sin(a) * r], 1)
    mid = np.stack([np.cos(a) * r * 0.55, np.full(sides, -0.45 * long), np.sin(a) * r * 0.55], 1)
    v = np.vstack([top, mid, [[0, -long, 0]]]) + at
    j = np.arange(sides)
    n = (j + 1) % sides
    f = np.vstack([np.stack([j, n, sides + j], 1), np.stack([n, sides + n, sides + j], 1), np.stack([sides + j, sides + n, np.full(sides, 2 * sides)], 1)])
    return bag.add(mat, v, f, v[:, [0, 1]] / TILE[mat][0], np.clip(np.asarray(tint, float) * 1.05, 0, 1), smooth=True)


def fringe(bag, a, b, long, rng, gap=0.35, out=(0, 0, 0), **more):
    """Rangée de glaçons sous une arête."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    for t in np.arange(rng.uniform(0.2, 0.8) * gap, np.linalg.norm(b - a), gap):
        L = long * rng.uniform(0.35, 1.15)
        icicle(bag, a + unit(b - a) * (t + rng.uniform(-0.3, 0.3) * gap) + np.asarray(out, float), L, 0.05 + 0.05 * L, rng, **more)
    return bag


def egg(bag, at, high, tone, rng, shell=(0.62, 0.66, 0.74), mat='roc', rows=13, glow='lueur', lean=8.0, open_=0.16):
    """L'œuf : des écailles en pointe qui se chevauchent sur un cœur qui luit."""
    m = turn(rng.uniform(0, 360), lean, 0)
    prof = lambda t: high * 0.37 * np.sin(np.pi * np.clip(t, 0, 1)) ** 0.62 * (1.10 - 0.26 * t)      # plus gros en bas
    at = np.asarray(at, float)
    t = np.linspace(0.02, 0.985, 11)
    a = np.linspace(0, 2 * np.pi, 15)
    P = np.stack([prof(t)[None] * np.cos(a)[:, None], np.broadcast_to(t * high, (15, 11)), prof(t)[None] * np.sin(a)[:, None]], -1) * (0.955, 1, 0.955)
    e1, e2 = np.gradient(P, axis=0), np.gradient(P, axis=1)
    N = unit(np.cross(e2, e1))
    N = N * np.where((N * (P * (1, 0, 1))).sum(-1).mean() < 0, -1, 1)
    grid(bag, glow, P @ m.T + at, np.stack(np.broadcast_arrays(a[:, None] / 2, t[None]), -1), np.broadcast_to(np.asarray(tone, float), P.shape), N @ m.T, np.dot(np.cross(P[0, 6] - P[0, 5], P[1, 5] - P[0, 5]), N[0, 5]) < 0)
    for r in range(rows):
        t0 = 0.04 + 0.92 * r / rows
        n = max(5, int(round(2 * np.pi * prof(t0 + 0.04) / (high * 0.155))))
        for k in range(n):
            b = (k + 0.5 * (r % 2)) * 2 * np.pi / n
            wide = np.pi / n * 1.03
            rad = lambda q: prof(q)
            pt = lambda q, da, lift: np.array(((rad(q) + lift) * np.cos(b + da), q * high, (rad(q) + lift) * np.sin(b + da)))
            q0, q1, q2 = t0 - 0.045, t0 + 0.035, min(t0 + 0.092, 0.995)
            z = high * open_ * 0.30
            v = np.array((pt(q0, 0, z * 1.0), pt(q1, wide, z * 0.40), pt(q2, wide * 0.85, 0.0), pt(q2, -wide * 0.85, 0.0), pt(q1, -wide, z * 0.40), pt(q1, 0, z * 1.05)))
            f = np.array(((0, 5, 1), (1, 5, 2), (2, 5, 3), (3, 5, 4), (4, 5, 0)))
            face = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
            if (face @ np.array((np.cos(b), 0.1, np.sin(b)))).sum() < 0:
                f = f[:, ::-1]
            c = np.asarray(tints(rng, shell, 0.10, 0.02)) * np.array((1.15, 0.92, 0.70, 0.70, 0.92, 1.05))[:, None]
            bag.boxed(mat, v @ m.T + at, f, np.clip(c, 0, 1), 0.35, rng)
    return bag
