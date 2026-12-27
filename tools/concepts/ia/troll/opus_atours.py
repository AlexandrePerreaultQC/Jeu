"""Équipement et végétation des trolls d'Opus : tout s'appuie sur le volume du corps (Field), rien
n'est posé en l'air. Coordonnées de peinture : S le long, V en travers, en mètres, sauf pour les
tuiles (mèches, feuilles, chapeaux) où elles vont de 0 à 1."""
import math
import random

import numpy as np

import opus_lib as L

F = np.float32
DOWN = np.array([0.0, -1.0, 0.0])


def ring(field, y, n=32, center=(0.0, 0.0), tilt=0.0, sway=None, start=0.0, end=math.tau):
    """Tour du corps à la hauteur y (tilt : plus bas devant ; sway(angle) : hauteur en plus)."""
    out = []
    for k in range(n):
        a = start + (end - start) * (k / n if end - start >= math.tau - 1e-6 else k / (n - 1))
        h = y - tilt * math.cos(a) + (sway(a) if sway else 0.0)
        p = field.around(h, a, center)
        out.append(p if p is not None else np.array([center[0], h, center[1]]))
    return np.array(out)


def smooth_line(P, times, closed=False):
    P = np.asarray(P, float).copy()
    for _ in range(times):
        if closed:
            P = (np.roll(P, 1, 0) + 2 * P + np.roll(P, -1, 0)) / 4
        else:
            P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4
    return P


def resample(P, n, closed=False):
    P = np.asarray(P, float)
    if closed:
        P = np.vstack([P, P[:1]])
    s = L.arc_length(P)
    t = np.linspace(0, s[-1], n + 1 if closed else n)
    out = np.stack([np.interp(t, s, P[:, k]) for k in range(3)], 1)
    return out[:-1] if closed else out


def strap(bag, mat, field, points, width, thick=0.010, lift=0.002, n=44, closed=False, smooth=5, hollow=0.12, seed=1, fray=0.0, ends=None):
    """Sangle ou ceinture de cuir qui épouse le corps, bords roulés. Rend (points du dessus,
    normales, tangentes, travers) pour les clous, boucles et passants."""
    P = resample(L.spline(points, n * 3) if not closed else points, n, closed)
    P = field.settle(P, lift)
    P = smooth_line(P, smooth, closed)
    v = field.value(P)
    N = field.normal(P, 0.025).astype(float)
    N = L.unit(smooth_line(N, 4, closed))
    P = P + N * np.maximum(lift - v, 0)[:, None]
    P = smooth_line(P, 1, closed)
    if closed:
        T = L.unit(np.roll(P, -1, 0) - np.roll(P, 1, 0))
    else:
        T = L.unit(np.gradient(P, axis=0))
    B = L.unit(np.cross(N, T))
    rnd = np.random.default_rng(seed)
    w = np.full(len(P), width / 2)
    if fray:
        w = w * (1 + fray * smooth_line(np.stack([rnd.uniform(-1, 1, len(P))] * 3, 1), 1, closed)[:, 0])
    if ends:
        t = np.linspace(0, 1, len(P))
        w = w * np.interp(t, np.linspace(0, 1, len(ends)), ends)
    cols = [(-1.0, -0.004), (-1.0, thick * 0.62), (-0.90, thick), (-0.45, thick * (1 - hollow)), (0.0, thick * (1 - hollow * 0.8)), (0.45, thick * (1 - hollow)), (0.90, thick), (1.0, thick * 0.62), (1.0, -0.004)]
    rows = []
    for c, h in cols:
        q = P + B * (c * w)[:, None]
        gap = np.clip(field.value(q) - lift, -0.025, 0.025)
        gap = smooth_line(np.stack([gap] * 3, 1), 3, closed)[:, 0]
        q = q - N * (gap * 0.85)[:, None] + N * h
        if h > 0:  # jamais sous la peau, même sur une bosse
            q = q + N * np.clip(lift + h * 0.92 - field.value(q), 0, 0.03)[:, None]
        rows.append(q)
    G = np.stack(rows, 1)
    S = L.arc_length(P)
    if closed:
        G = np.concatenate([G, G[:1]])
        S = np.append(S, S[-1] + np.linalg.norm(P[0] - P[-1]))
    V = np.array([-width / 2 - thick, -width / 2, -width * 0.45, -width * 0.225, 0.0, width * 0.225, width * 0.45, width / 2, width / 2 + thick])
    bag.grid(mat, G, S, V)
    return rows[4].copy(), N, T, B


def along(info, spacing, start=0.5):
    """Points régulièrement espacés sur une sangle : (point, normale, tangente, travers)."""
    P, N, T, B = info
    s = L.arc_length(P)
    out = []
    d = start * spacing
    while d < s[-1]:
        k = min(int(np.searchsorted(s, d)), len(P) - 1)
        out.append((P[k], N[k], T[k], B[k]))
        d += spacing
    return out


def dome(bag, mat, at, normal, r, high=0.55, sides=8, rings=2, sink=0.25, base=1.25):
    """Clou à tête bombée, avec une collerette. S : 0 au sommet, 1 au bord ; V : tour."""
    n = L.unit(normal)
    u = L.unit(np.cross(n, [0.31, 0.2, 0.93]))
    w = np.cross(n, u)
    a = np.arange(sides) / sides * math.tau
    prof = [(0.05, high)] + [(math.sin(k / rings * math.pi / 2), high * math.cos(k / rings * math.pi / 2)) for k in range(1, rings)] + [(1.0, 0.10), (base, 0.02), (base, -sink)]
    P = np.array([np.asarray(at) + r * (h * n + q * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w)) for q, h in prof])
    bag.grid(mat, P, np.linspace(0, 1, len(prof)) * r * 2, np.linspace(0, 1, sides + 1) * r * 5, closed=True, caps=False)


def spike(bag, mat, at, normal, r, length, sides=6, collar=True):
    """Pointe de fer forgée, avec sa rondelle."""
    n = L.unit(normal)
    at = np.asarray(at, float)
    prof = [(1.0, -0.20), (1.0, 0.0), (0.62, 0.50), (0.05, 1.0)]
    u = L.unit(np.cross(n, [0.31, 0.2, 0.93]))
    w = np.cross(n, u)
    a = np.arange(sides) / sides * math.tau
    P = np.array([at + h * length * n + q * r * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w) for q, h in prof])
    bag.grid(mat, P, np.array([h * length for _, h in prof]) + 0.3 * length, np.linspace(0, 1, sides + 1) * r * 6, closed=True)
    if collar:
        prof = [(1.0, 0.10), (1.55, 0.07), (1.75, -0.02), (1.75, -0.25)]
        a = np.arange(sides + 3) / (sides + 3) * math.tau
        P = np.array([at + h * r * 1.6 * n + q * r * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w) for q, h in prof])
        bag.grid(mat, P, np.array([0, 0.5, 0.8, 1.2]) * r, np.linspace(0, 1, sides + 4) * r * 9, closed=True)


def buckle(bag, mat, at, normal, tangent, width, high, r=0.007, tongue=True):
    """Boucle forgée rectangulaire aux coins ronds, avec son ardillon."""
    n, t = L.unit(normal), np.asarray(tangent, float)
    t = L.unit(t - n * (t @ n))
    b = np.cross(n, t)
    at = np.asarray(at, float)
    pts = []
    for k in range(20):
        a = math.tau * k / 20
        c, s = math.cos(a), math.sin(a)
        q = (abs(c) ** 5 + abs(s) ** 5) ** (-1 / 5)
        pts.append(at + t * c * q * width / 2 + b * s * q * high / 2 + n * r * 0.6)
    closed_tube(bag, mat, pts, r, 6, n)
    if tongue:
        L.tube(bag, mat, [at - t * width / 2 + n * r * 1.2, at + n * r * 2.2, at + t * width * 0.60 + n * r * 0.9], [r * 0.85, r * 0.8, r * 0.45], 6, n=5)


def closed_tube(bag, mat, points, r, sides=6, up=None, ref=0.0):
    """Anneau de forme libre (ref : comme L.tube)."""
    P = np.asarray(points, float)
    T = L.unit(np.roll(P, -1, 0) - np.roll(P, 1, 0))
    U = np.broadcast_to(np.asarray(up if up is not None else [0, 1, 0], float), P.shape)
    N = L.unit(U - T * (U * T).sum(1, keepdims=True))
    B = np.cross(T, N)
    a = np.arange(sides) / sides * math.tau
    rr = np.full(len(P), r) if np.isscalar(r) else np.asarray(r)
    rows = P[:, None] + rr[:, None, None] * (np.cos(a)[None, :, None] * N[:, None] + np.sin(a)[None, :, None] * B[:, None])
    rows = np.concatenate([rows, rows[:1]])
    S = np.append(L.arc_length(P), L.arc_length(np.vstack([P, P[:1]]))[-1])
    k = ref / float(rr.mean()) if ref else 1.0
    bag.grid(mat, rows, S * k, np.linspace(0, 1, sides + 1) * math.tau * float(rr.mean()) * k, closed=True)


def link(bag, mat, at, along_way, normal, length, wide, r, sides=5, seg=12):
    """Maillon de chaîne ovale."""
    t, n = L.unit(along_way), np.asarray(normal, float)
    n = L.unit(n - t * (n @ t))
    b = np.cross(n, t)
    pts = [np.asarray(at) + t * math.cos(a) * length / 2 + b * math.sin(a) * wide / 2 for a in np.arange(seg) / seg * math.tau]
    closed_tube(bag, mat, pts, r, sides, n)


def chain(bag, mat, points, size=0.036, r=0.0062, normals=None, seg=10, sides=5):
    """Chaîne : maillons alternés, à plat puis sur chant, qui se tiennent vraiment."""
    P = L.spline(points, 160)
    s = L.arc_length(P)
    pitch = size * 1.0 - r * 2.0
    count = max(int(s[-1] / pitch), 1)
    for k in range(count):
        d = (k + 0.5) * s[-1] / count
        i = min(max(int(np.searchsorted(s, d)), 1), len(P) - 2)
        t = P[i + 1] - P[i - 1]
        up = np.asarray(normals[min(int(i * len(normals) / len(P)), len(normals) - 1)] if normals is not None else [0, 0, -1], float)
        side = np.cross(L.unit(t), up)
        c = np.array([np.interp(d, s, P[:, a]) for a in range(3)])
        link(bag, mat, c, t, up if k % 2 == 0 else side, size * 1.12, size * 0.70, r, sides, seg)


CORD = 0.010  # rayon de la corde de l'échantillon peint : les autres tailles s'y ramènent


def rope(bag, mat, points, r, n=0, sides=6, up=None, **more):
    """Corde : tube dont le toronnage vient de l'échantillon (S, V ramenés au rayon CORD)."""
    L.tube(bag, mat, points, r, sides, n, up=up, ref=CORD, **more)


def coil(bag, mat, field, y0, y1, turns, r, n=0, center=(0.0, 0.0), sides=5, lift=None, wobble=0.004, seed=1, ref=0.0):
    """Corde, racine ou chaîne d'un tenant enroulée autour d'un membre, de y0 à y1."""
    rnd = random.Random(seed)
    steps = n or int(turns * 16)
    pts = []
    for k in range(steps + 1):
        a = math.tau * turns * k / steps
        y = y0 + (y1 - y0) * k / steps + wobble * math.sin(a * 0.7 + seed)
        p = field.around(y, a, center)
        if p is None:
            continue
        w = L.unit(np.array([p[0] - center[0], 0, p[2] - center[1]]))
        pts.append(p + w * (r * 0.55 if lift is None else lift))
    L.tube(bag, mat, np.array(pts), r, sides, ref=ref)


def panel(bag, mat, field, angle, top, bottom, width, center=(0.0, 0.0), flare=0.05, thick=0.010, rows=7, cols=4, taper=0.75, jag=0.35, fold=0.010, lift=0.012, seed=1, curl=0.0, both=True, variants=1, drape=0.0):
    """Pan de pagne (cuir, écorce, peau) qui pend de la ceinture : suit les hanches, s'écarte en
    bas, bord déchiré. drape : 0, raide comme une planche ; 1, s'écarte en haut puis tombe droit.
    S : hauteur (m), V : travers (m)."""
    rnd = random.Random(seed)
    base = field.around(top, angle, center)
    out = np.array([math.sin(angle), 0, -math.cos(angle)])
    side = np.array([math.cos(angle), 0, math.sin(angle)])
    r0 = float(np.linalg.norm((base - np.array([center[0], top, center[1]]))[[0, 2]]))
    ts = np.linspace(0, 1, rows)
    vs = np.linspace(-1, 1, cols)
    ends = [1 - jag * rnd.random() * (0.4 + 0.6 * abs(v)) for v in vs]
    phase = rnd.uniform(0, 6)
    P = np.zeros((rows, cols, 3))
    r_prev = np.full(cols, r0 + lift)
    for i, t in enumerate(ts):
        for j, v in enumerate(vs):
            y = top + (bottom - top) * t * ends[j]
            w = width / 2 * (1 - (1 - taper) * t)
            a = angle + v * w / max(r0, 0.1)
            hit = field.around(y, a, center)
            r = float(np.linalg.norm(hit[[0, 2]] - np.array(center))) if hit is not None else 0.0
            opens = (1 + drape * (1 + ts[1] - 2 * t)) if t > 0 else 0.0
            want = max(r + lift, r_prev[j] + flare * (ts[1] - ts[0]) * opens - 0.002)
            r_prev[j] = want
            rr = want + fold * math.sin(v * 2.6 + phase + t * 1.4) * t + curl * t * t
            P[i, j] = (center[0] + math.sin(a) * rr, y, center[1] - math.cos(a) * rr)
    outer = P
    inner = P - out * thick - np.array([0, 0, 0])
    S = ts * abs(top - bottom) + 100.0 * (seed % variants)
    V = vs * width / 2 * (1 if (seed // variants) % 2 else -1)
    bag.grid(mat, outer, S, V)
    if both:
        bag.nappe(mat, inner, np.repeat(S[:, None], cols, 1), V)  # mêmes diagonales que l'endroit : l'envers ne le perce pas
        # tranche : ferme le tour
        edge_o = np.concatenate([outer[:, 0], outer[-1, 1:], outer[::-1, -1][1:]])
        edge_i = np.concatenate([inner[:, 0], inner[-1, 1:], inner[::-1, -1][1:]])
        bag.grid(mat, np.stack([edge_i, edge_o], 1), np.minimum(L.arc_length(edge_o), abs(top - bottom)) + 100.0 * (seed % variants), np.array([0, thick]))
    return outer


def hang(bag, mat, field, roots, lengths, widths, out=0.010, steps=5, sway=0.25, lead=0.5, seed=1, closed=False, keel=0.30, gravity=0.9, normals=None):
    """Mèches qui pendent en suivant le corps sans le traverser (mousse, algues, poils)."""
    rnd = random.Random(seed)
    g = np.random.default_rng(seed)
    p = np.asarray(roots, float).reshape(-1, 3)
    n = len(p)
    if n == 0:
        return
    ln = np.broadcast_to(np.asarray(lengths, float), (n,)) * g.uniform(0.7, 1.3, n)
    wd = np.broadcast_to(np.asarray(widths, float), (n,)) * g.uniform(0.75, 1.25, n)
    nor = field.normal(p, 0.012).astype(float) if normals is None else np.asarray(normals, float)
    way = L.unit(nor * lead + DOWN * (1 - lead * 0.5) + g.normal(0, 0.18, (n, 3)))
    side = g.normal(0, 1, (n, 3)) * np.array([1, 0.2, 1])
    pts, ups = [p - nor * 0.010], [nor]
    gap = out * g.uniform(0.5, 1.8, n)
    for k in range(steps):
        way = L.unit(way * 0.6 + DOWN * gravity + side * sway * math.sin((k + 1) * 1.7) * 0.5)
        q = pts[-1] + way * (ln / steps)[:, None]
        v = field.value(q).astype(float)
        m = field.normal(q, 0.012).astype(float)
        q = q + m * np.clip(gap - v, 0, 0.06)[:, None]
        pts.append(q)
        ups.append(L.unit(ups[-1] * 0.5 + np.where(np.abs(v)[:, None] < 0.09, m, ups[-1])))
    pts, ups = np.stack(pts, 1), np.stack(ups, 1)
    prof = np.array([0.80, 1.0, 0.92, 0.70, 0.42, 0.04])
    prof = np.interp(np.linspace(0, 1, steps + 1), np.linspace(0, 1, len(prof)), prof)
    for i in range(n):
        lame(bag, mat, pts[i], wd[i] * prof, ups[i], keel, rnd, closed)


def fringe(bag, mat, field, line, length, gap=0.018, rows=3, lift=0.004, puff=0.012, jag=0.50, lead=0.30, gravity=0.55, sway=0.10,
           way=None, seed=1, closed=False, back=False, ends=True, cols=12, sink=0.006, normals=None):
    """Frange : nappe de touffes en pointe qui pend d'une ligne et suit le volume (mousse, lichen,
    poil, algues). Une colonne sur deux est une pointe, l'autre un creux (jag : part de longueur) ;
    puff : gonflement des touffes ; way : direction au départ ; ends : s'éteint aux deux bouts.
    Tuile : S du pied à la pointe, V en travers (cols colonnes par tuile)."""
    g = np.random.default_rng(seed)
    total = float(L.arc_length(np.vstack([line, line[:1]]) if closed else np.asarray(line, float))[-1])
    n = max(int(round(total / gap)), 2)
    if closed:
        n += n % 2
    P = resample(line, n if closed else n + 1, closed)
    n = len(P)
    nor = field.normal(P, 0.02).astype(float) if normals is None else np.broadcast_to(np.asarray(normals, float), P.shape)
    tip = np.arange(n) % 2 == 1
    wave = 1 + 0.28 * np.sin(np.arange(n) * 0.55 + g.uniform(0, 6)) + 0.16 * np.sin(np.arange(n) * 1.31 + g.uniform(0, 6))
    size = np.broadcast_to(np.asarray(length, float), (n,)) if np.ndim(length) == 0 or len(length) == n else np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(length)), length)
    size = size * wave * np.where(tip, g.uniform(0.62, 1.38, n), jag * g.uniform(0.6, 1.3, n))
    if ends and not closed:
        t = np.linspace(0, 1, n)
        size = size * (0.35 + 0.65 * np.minimum(1, 5 * np.minimum(t, 1 - t)))
    along_ = L.unit(np.gradient(P, axis=0))
    d = L.unit(nor * lead + DOWN * (1 - lead)) if way is None else L.unit(np.broadcast_to(np.asarray(way, float), P.shape))
    d = L.unit(d + along_ * (g.normal(0, 1, n) * sway * np.where(tip, 1.0, 0.3))[:, None])
    gapz = lift + puff * np.where(tip, g.uniform(0.5, 1.5, n), g.uniform(0.0, 0.35, n))
    q = P - nor * sink
    grid = [q]
    for r in range(rows):
        d = L.unit(d * (1 - gravity) + DOWN * gravity)
        q = q + d * (size / rows)[:, None]
        out = gapz * math.sin(math.pi * min((r + 1) / rows * 0.75 + 0.1, 1))
        for _ in range(3):  # une mèche tombée dans un volume bombé en ressort
            v = field.value(q).astype(float)
            q = q + field.normal(q, 0.015).astype(float) * np.clip(out - v, 0, 0.06)[:, None]
        grid.append(q)
    grid = np.array(grid)
    f = np.linspace(0, 1, rows + 1)[:, None] * np.where(tip, 1.0, 0.72)
    if (np.cross(grid[1] - grid[0], along_) * nor).sum() < 0:  # l'endroit vers l'extérieur
        grid, f = grid[:, ::-1], f[:, ::-1]
    if closed:
        grid, f = np.concatenate([grid, grid[:, :1]], 1), np.concatenate([f, f[:, :1]], 1)
    m = grid.shape[1]
    shift = int(g.integers(0, cols))
    a = 0
    while a < m - 1:
        b = min(a + cols - (a + shift) % cols, m - 1)
        u = ((a + shift) % cols + np.arange(b - a + 1)) / cols
        part, S = grid[:, a:b + 1], f[:, a:b + 1]
        for side in ((1, -1) if back else (1,)):
            A, B, U = (part, S, u) if side == 1 else (part[:, ::-1], S[:, ::-1], u[::-1])
            bag.nappe(mat, A, B, U)
        a = b


def tufts(bag, mat, field, points, wide, length, cols=5, seed=1, **more):
    """Touffes isolées : petites franges posées en travers de la pente."""
    g = np.random.default_rng(seed)
    points = np.asarray(points, float).reshape(-1, 3)
    if len(points) == 0:
        return
    nor = field.normal(points, 0.015).astype(float)
    side = L.unit(np.cross([0, 1, 0], nor) + 1e-6)
    for i, p in enumerate(points):
        w = wide * g.uniform(0.75, 1.3)
        s = L.unit(side[i] + np.array([0, g.uniform(-0.25, 0.25), 0]))
        line = field.settle(p + s * np.linspace(-w / 2, w / 2, cols)[:, None])
        fringe(bag, mat, field, line, length * g.uniform(0.7, 1.35), w / (cols - 1), seed=int(g.integers(1 << 30)), **more)


def lame(bag, mat, P, W, up, keel=0.3, rnd=random, closed=False, span=0.55):
    """Une mèche : deux pans autour d'une arête (et le dessous si closed), tuile en travers."""
    T, N, B = L.frames(P, up)
    f = L.arc_length(P)
    f = f / max(f[-1], 1e-6)
    a = rnd.uniform(0.0, 1.0 - span)
    b = a + span
    if rnd.random() < 0.5:
        a, b = b, a
    W = np.asarray(W)[:, None]
    left, mid, right = P - B * W / 2, P + N * W * keel, P + B * W / 2
    g = np.repeat(f, 4 if closed else 3)
    if closed:
        rows = np.stack([left, mid, right, P - N * W * keel * 0.5], 1)
        bag.grid(mat, rows, f, np.array([a, (a + b) / 2, b, (a + b) / 2, a]), closed=True, grads=g)
    else:
        bag.grid(mat, np.stack([left, mid, right], 1), f, np.array([a, (a + b) / 2, b]), grads=g)


def cap(bag, mat, stem_mat, base, up, high, radius, seed=1, sides=14, dome_=0.62, small=False, skirt=False):
    """Champignon : pied courbe et chapeau irrégulier. Tuile du chapeau : S de 0 (centre) à 0,6
    (bord) puis 1 (sous le chapeau, au pied) ; V : tour."""
    rnd = random.Random(seed)
    u = L.unit(up)
    b = np.asarray(base, float)
    side = L.unit(np.cross(u, [rnd.uniform(-1, 1), rnd.uniform(-0.3, 0.3), rnd.uniform(-1, 1)]))
    lean = side * high * rnd.uniform(0.05, 0.22)
    top = b + u * high + lean
    L.tube(bag, stem_mat, [b - u * 0.015, b + u * high * 0.45 + lean * 0.25, top], [radius * 0.40, radius * 0.25, radius * 0.27], 8 if skirt else 5, n=5 if skirt else 4, caps=False, unit=True)
    ax = L.unit(u + lean / max(high, 1e-3) * 0.8)
    s = L.unit(np.cross(ax, [0.3, 0.1, 0.9]))
    w = np.cross(ax, s)
    a = np.arange(sides) / sides * math.tau + rnd.uniform(0, 6)
    wob = 1 + 0.06 * np.sin(a * 2 + rnd.uniform(0, 6)) + 0.04 * np.sin(a * 3 + rnd.uniform(0, 6))
    lift = 0.05 * np.sin(a * 2 + rnd.uniform(0, 6))
    prof = [(0.04, dome_, 0.0), (0.42, dome_ * 0.92, 0.16), (0.76, dome_ * 0.62, 0.34), (0.96, dome_ * 0.18, 0.50), (1.0, -0.06, 0.60), (0.90, -0.10, 0.68), (0.30, 0.04, 1.0)]
    if small:
        prof = [(0.04, dome_, 0.0), (0.72, dome_ * 0.66, 0.32), (1.0, -0.04, 0.60), (0.30, 0.02, 1.0)]
    P = np.array([top + ax * radius * (h + lift[:, None] * q) + radius * q * wob[:, None] * (np.cos(a)[:, None] * s + np.sin(a)[:, None] * w) for q, h, _ in prof])
    bag.grid(mat, P, np.array([x for _, _, x in prof]), np.linspace(0, 1, sides + 1), closed=True)
    if skirt:  # anneau du pied, déchiré
        c = b + u * high * 0.62 + lean * 0.45
        ringed = np.array([c + radius * (q * (np.cos(a)[:, None] * s + np.sin(a)[:, None] * w) - (h + 0.05 * np.sin(a * 3))[:, None] * ax) for q, h in ((0.24, -0.04), (0.46, 0.13), (0.24, 0.02))])
        bag.grid(stem_mat, ringed, np.array([0.5, 0.95, 0.6]), np.linspace(0, 1, sides + 1), closed=True)

    def on_top(front, out=0.5):
        k = int(np.argmin((P[1] - top) @ -np.asarray(front, float)))
        p = P[0].mean(0) * (1 - out) + P[2][k] * out
        return p + ax * radius * 0.10, L.unit(ax + (P[2][k] - top) / radius * out)
    return on_top


def shelf(bag, mat, at, normal, radius, thick=0.30, seed=1, sides=11):
    """Polypore : console en demi-lune qui sort du flanc. Tuile comme cap()."""
    rnd = random.Random(seed)
    n = np.asarray(normal, float)
    n = L.unit(np.array([n[0], n[1] * 0.25, n[2]]))
    s = L.unit(np.cross([0, 1, 0], n))
    up = L.unit(np.array([0, 1.0, 0]) + n * 0.18)
    a = np.linspace(-1.75, 1.75, sides)
    wob = 1 + 0.07 * np.sin(a * 3 + rnd.uniform(0, 6))
    prof = [(0.05, 0.42, 0.02), (0.50, 0.36, 0.22), (0.86, 0.16, 0.45), (1.0, -0.02, 0.58), (0.94, -0.12, 0.66), (0.25, -0.26, 1.0)]
    P = np.array([np.asarray(at) - n * radius * 0.22 + up * radius * h * (thick / 0.30) + radius * q * wob[:, None] * (np.cos(a)[:, None] * n + np.sin(a)[:, None] * s) for q, h, _ in prof])
    bag.grid(mat, P, np.array([x for _, _, x in prof]), np.linspace(0, 1, sides))


def fern(bag, mat, rib_mat, base, way, length, width, pairs=11, droop=0.5, seed=1, up=(0, 1, 0)):
    """Fougère : nervure arquée et folioles par paires, plus petites vers la pointe."""
    rnd = random.Random(seed)
    b, w = np.asarray(base, float), L.unit(way)
    t = np.linspace(0, 1, 9)
    P = b + w * length * t[:, None] + DOWN * (droop * length * t ** 2.2)[:, None]
    L.tube(bag, rib_mat, P[::2], [0.0075, 0.006, 0.002], 3, unit=True, caps=False)
    T, N, B = L.frames(P, up)
    s = L.arc_length(P) / L.arc_length(P)[-1]
    for k in range(pairs):
        f = 0.16 + 0.82 * k / (pairs - 1)
        c = np.array([np.interp(f, s, P[:, a]) for a in range(3)])
        i = min(int(f * 8), 8)
        size = width * (0.55 + 0.45 * math.sin(min(f * 1.9, 1.0) * math.pi / 2)) * (1 - f) ** 0.55 + 0.012
        for side in (-1, 1):
            d = L.unit(B[i] * side + T[i] * (0.35 + 0.5 * f) + DOWN * 0.22 + np.array([rnd.uniform(-0.1, 0.1), rnd.uniform(-0.1, 0.1), rnd.uniform(-0.1, 0.1)]))
            leaf(bag, mat, c, d, N[i], size, size * 0.34, 0.16, rnd)


def leaf(bag, mat, base, way, normal, length, width, fold=0.2, rnd=random, bend=0.15):
    """Feuille épaisse à nervure, quatre pans et un dessous. Tuile : S du pied à la pointe."""
    b, d = np.asarray(base, float), L.unit(way)
    n = np.asarray(normal, float)
    n = L.unit(n - d * (n @ d))
    s = np.cross(d, n)
    m1 = b + d * length * 0.40 + n * width * fold
    tip = b + d * length - n * length * bend
    l, r = b + d * length * 0.38 - s * width / 2, b + d * length * 0.38 + s * width / 2
    under = b + d * length * 0.40 - n * width * 0.08
    V = [b, l, r, m1, tip, under]
    faces = [(0, 1, 3), (0, 3, 2), (1, 4, 3), (3, 4, 2), (0, 5, 1), (0, 2, 5), (1, 5, 4), (5, 2, 4)]
    uv = {0: (0.0, 0.5), 1: (0.40, 0.0), 2: (0.40, 1.0), 3: (0.42, 0.5), 4: (1.0, 0.5), 5: (0.42, 0.5)}
    bag.add(mat, V, faces, [uv[i] for f in faces for i in f])


def snail(bag, shell_mat, body_mat, at, normal, way, size=0.022):
    """Escargot : coquille en spirale et corps qui glisse sur la surface."""
    n, w = L.unit(normal), np.asarray(way, float)
    w = L.unit(w - n * (w @ n))
    s = np.cross(n, w)
    c = np.asarray(at, float) + n * size * 0.95
    t = np.linspace(0, 1, 20)
    a = t * math.tau * 2.2
    r = size * (0.10 + 0.72 * t ** 1.25)
    P = c + (np.cos(a) * r)[:, None] * w - (np.sin(a) * r)[:, None] * n + (size * 0.40 * (1 - t))[:, None] * s
    L.tube(bag, shell_mat, P, size * (0.12 + 0.40 * t ** 1.1), 6, unit=True)
    q = np.asarray(at, float) + n * size * 0.16
    L.tube(bag, body_mat, [q - w * size * 1.6, q, q + w * size * 1.4, q + w * size * 1.9 + n * size * 0.55], [size * 0.05, size * 0.34, size * 0.32, size * 0.18], 5, n=7, unit=True)
    for k in (-1, 1):
        L.tube(bag, body_mat, [q + w * size * 1.95 + n * size * 0.6 + s * k * size * 0.10, q + w * size * 2.4 + n * size * 1.15 + s * k * size * 0.34], [size * 0.05, size * 0.06], 4)


def human_skull(step=0.0016):
    """Crâne sculpté (volume), demi-largeur 0,07 m, face vers -z, centré sur la boîte crânienne."""
    f = L.Field(L.ticks(-0.085, 0.085, step), L.ticks(-0.125, 0.085, step), L.ticks(-0.105, 0.095, step))
    f.ell((0, 0.010, 0.012), (0.068, 0.062, 0.078), 0.01)
    f.ell((0, 0.018, -0.030), (0.057, 0.046, 0.046), 0.02)
    f.path([(-0.054, 0.006, -0.052), (-0.026, 0.010, -0.074), (0, 0.003, -0.078), (0.026, 0.010, -0.074), (0.054, 0.006, -0.052)], [0.008, 0.0095, 0.008, 0.0095, 0.008], 0.010, 24)
    f.path([(-0.030, -0.052, -0.056), (0, -0.050, -0.072), (0.030, -0.052, -0.056)], [0.016, 0.022, 0.016], 0.014, 16)
    f.ell((0, -0.030, -0.052), (0.030, 0.034, 0.026), 0.016)
    f.path([(0.036, -0.030, -0.058), (0.056, -0.026, -0.036), (0.066, -0.020, 0.004)], [0.0105, 0.0095, 0.006], 0.010, 14, both=True)
    f.path([(0.060, -0.022, 0.004), (0.060, -0.066, -0.002), (0.046, -0.094, -0.034), (0.018, -0.104, -0.064), (0, -0.105, -0.068)], [0.010, 0.012, 0.012, 0.013, 0.013], 0.010, 24, both=True)
    f.ell((0.0275, -0.010, -0.074), (0.0195, 0.0175, 0.030), 0.006, (0.0, 0.18, -0.12), 'cut', both=True)
    f.path([(0, -0.024, -0.096), (0.0065, -0.040, -0.092), (0.0065, -0.040, -0.078)], [0.004, 0.0075, 0.006], 0.004, 10, 'cut')
    f.path([(0, -0.024, -0.096), (-0.0065, -0.040, -0.092), (-0.0065, -0.040, -0.078)], [0.004, 0.0075, 0.006], 0.004, 10, 'cut')
    f.ell((0.066, 0.004, -0.028), (0.014, 0.026, 0.026), 0.012, None, 'cut', both=True)
    f.box((0, -0.080, -0.040), (0.030, 0.0052, 0.045), 0.003, 0.004, None, 'cut')
    for k in range(-4, 5):
        x = k * 0.0072
        z = -0.0785 + 9.0 * x * x
        f.path([(x, -0.062, z), (x, -0.0775, z - 0.002)], [0.0042, 0.0036], 0.002, 4)
        f.path([(x, -0.098, z + 0.003), (x, -0.0835, z)], [0.0042, 0.0034], 0.002, 4)
    rnd = random.Random(3)
    line = [(0.004, 0.071, -0.03), (-0.002, 0.066, -0.052), (0.006, 0.055, -0.068), (0.001, 0.045, -0.075)]
    f.stroke(line, 0.0030, 0.0045, 0.0, 0.3, 14)
    f.stroke([(-0.04, 0.058, -0.02), (-0.048, 0.044, -0.034), (-0.044, 0.030, -0.052)], 0.0022, 0.003, 0.0, 0.3, 14)
    f.push(lambda p, n: 0.0011 * L.fbm(p, 60, 3, 5))
    return f


def pick(points, count, gap, seed=1):
    """Choisit au plus count points espacés d'au moins gap."""
    g = np.random.default_rng(seed)
    points = np.asarray(points, float).reshape(-1, 3)
    out = []
    for i in g.permutation(len(points)):
        p = points[i]
        if all(((p - q) ** 2).sum() > gap * gap for q in out):
            out.append(p)
            if len(out) >= count:
                break
    return np.array(out).reshape(-1, 3)


def pouch(name, mat, tris, seed=1, step=0.0024):
    """Bourse de cuir froncée par un lien, modelée face à -z (à poser avec opus_lib.place)."""
    f = L.Field(L.ticks(-0.08, 0.08, step), L.ticks(-0.11, 0.08, step), L.ticks(-0.06, 0.05, step))
    f.ell((0, -0.030, 0), (0.056, 0.058, 0.036), 0.01)
    f.ell((0, 0.028, 0.002), (0.040, 0.034, 0.024), 0.02)
    f.path([(-0.036, 0.036, -0.012), (0, 0.030, -0.026), (0.036, 0.036, -0.012)], 0.0062, 0.004, 14)
    f.path([(-0.040, 0.050, 0.0), (0, 0.054, -0.018), (0.040, 0.050, 0.0)], [0.010, 0.013, 0.010], 0.01, 12)
    for k in range(7):
        x = (k - 3) * 0.0125
        f.stroke([(x * 0.8, 0.028, -0.026), (x * 1.15, 0.000, -0.034), (x * 1.3, -0.030, -0.036)], 0.0052, 0.0042, 0.001, 0.9, 10, seed=seed + k)
    f.push(lambda p, n: 0.0016 * L.fbm(p, 40, 3, seed))
    return f.object(name, mat, tris)


def nest(bag, twig_mat, egg_mat, at, up, r=0.085, seed=1, eggs=3):
    """Nid : anneau de brindilles emmêlées, creux au milieu, et des œufs (tuiles)."""
    rnd = random.Random(seed)
    n = L.unit(up)
    u = L.unit(np.cross(n, [0.3, 0.1, 0.9]))
    w = np.cross(n, u)
    at = np.asarray(at, float)
    a = np.arange(14) / 14 * math.tau
    prof = [(1.00, -0.25), (1.16, 0.10), (1.02, 0.42), (0.80, 0.40), (0.62, 0.10), (0.05, -0.02)]
    P = np.array([at + r * (q * (1 + 0.05 * np.sin(a * 5 + q * 9))[:, None] * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w) + (h + 0.05 * np.sin(a * 3))[:, None] * n) for q, h in prof])
    bag.grid(twig_mat, P, np.linspace(0, 1, len(prof)), np.linspace(0, 1, 15) * 0.999, closed=True)
    for k in range(16):
        b, h = rnd.uniform(0, 6.28), rnd.uniform(-0.05, 0.42)
        q = rnd.uniform(0.92, 1.14)
        c = at + r * (q * (math.cos(b) * u + math.sin(b) * w) + h * n)
        t = -math.sin(b) * u + math.cos(b) * w + (math.cos(b) * u + math.sin(b) * w) * rnd.uniform(-0.45, 0.45) + n * rnd.uniform(-0.3, 0.4)
        ln = r * rnd.uniform(0.5, 1.0)
        L.tube(bag, twig_mat, [c - t * ln, c + (c - at) * 0.10, c + t * ln], [0.0022, 0.0034, 0.0012], 4, n=4, unit=True)
    for k in range(eggs):
        b = math.tau * k / eggs + 0.4
        c = at + r * (0.27 * (math.cos(b) * u + math.sin(b) * w) + 0.22 * n)
        ax = L.unit(math.cos(b + 1.2) * u + math.sin(b + 1.2) * w + 0.5 * n)
        L.tube(bag, egg_mat, [c + ax * r * x for x in (-0.31, -0.24, -0.06, 0.14, 0.28, 0.335)], r * np.array([0.03, 0.15, 0.235, 0.20, 0.10, 0.02]), 8, unit=True)


# --- Mer : nageoires, balanes, étoiles, boucliers, bordages --------------------

def fin(bag, web, spine_mat, bases, tips, normal, scallop=0.22, thick=0.004, spike=0.10, r=0.006, rows=4, bow=0.0, sides=4, torn=0.0, seed=1):
    """Nageoire : rayons en éventail et membrane échancrée entre eux, peinte des deux côtés.
    bases, tips : (n, 3) ; normal : côté bombé (bow) ; torn : inégalité des échancrures. Tuile :
    S du pied au bord, V d'un rayon à l'autre."""
    A, B = np.asarray(bases, float), np.asarray(tips, float)
    n = len(A)
    scallop = scallop * (1 + torn * np.random.default_rng(seed).uniform(-1, 1, 2 * n - 1))
    k = np.linspace(0, n - 1, 2 * n - 1)
    i = np.minimum(k.astype(int), n - 2)
    f = (k - i)[:, None]
    foot = A[i] * (1 - f) + A[i + 1] * f
    edge = B[i] * (1 - f) + B[i + 1] * f
    edge = foot + (edge - foot) * (1 - scallop * (np.arange(2 * n - 1) % 2))[:, None]
    nor = np.broadcast_to(L.unit(normal), foot.shape)
    t = np.linspace(0, 1, rows)
    P = np.array([foot + (edge - foot) * q + nor * (bow * math.sin(math.pi * q) * np.linalg.norm(edge - foot, axis=1))[:, None] for q in t])
    S = np.repeat(t[:, None], 2 * n - 1, 1)
    V = np.linspace(0, 1, 2 * n - 1)
    side = np.cross(P[1] - P[0], np.gradient(P[0], axis=0))
    way = 1 if (side * nor).sum() > 0 else -1
    for face in (1, -1):
        Q = P + nor * thick * 0.5 * face
        if face * way > 0:
            bag.nappe(web, Q, S, V)
        else:
            bag.nappe(web, Q[:, ::-1], S[:, ::-1], V[::-1])
    out = L.Kitbag()
    for a, b in zip(A, B):
        ln = np.linalg.norm(b - a)
        mid = (a + b) / 2 + nor[0] * bow * ln
        L.tube(out, spine_mat, [a, mid, b + (b - a) * spike], [r * 1.25, r, r * 0.15], sides, n=5, unit=True)
    return out


def barnacle(bag, mat, at, normal, r, seed=1, sides=6):
    """Balane : petit cratère de plaques calcaires. Tuile : S du pied (0) au bord (0,6) puis au
    fond du trou (1), V : tour."""
    rnd = random.Random(seed)
    n = L.unit(np.asarray(normal, float) + np.array([rnd.gauss(0, 0.16), rnd.gauss(0, 0.16), rnd.gauss(0, 0.16)]))
    u = L.unit(np.cross(n, [0.31, 0.2, 0.93]))
    w = np.cross(n, u)
    a = np.arange(sides) / sides * math.tau + rnd.uniform(0, 6)
    high = r * rnd.uniform(0.75, 1.15)
    wob = 1 + 0.10 * np.sin(a * 2 + rnd.uniform(0, 6))
    P = np.array([np.asarray(at) + n * h + (r * q * wob)[:, None] * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w) for q, h in ((1.05, -0.15 * r), (0.56, high), (0.30, high * 0.45))])
    bag.grid(mat, P, np.array([0.0, 0.60, 1.0]), np.linspace(0, 1, sides + 1), closed=True)


def crust(bag, mat, field, centre, spread_, count, r, seed=1, sides=6):
    """Colonie de balanes serrées sur la surface, plus petites au bord."""
    g = np.random.default_rng(seed)
    c = field.settle(centre)[0]
    n = field.normal(c, 0.02)[0].astype(float)
    u = L.unit(np.cross(n, [0.31, 0.2, 0.93]))
    w = np.cross(n, u)
    done = []
    for k in range(count * 6):
        a, q = g.uniform(0, math.tau), math.sqrt(g.uniform(0, 1))
        size = r * (1.15 - 0.65 * q) * g.uniform(0.75, 1.25)
        p = field.settle(c + (u * math.cos(a) + w * math.sin(a)) * q * spread_)[0]
        if all(np.linalg.norm(p - o) > (size + s) * 0.86 for o, s in done):
            done.append((p, size))
            barnacle(bag, mat, p, field.normal(p, 0.012)[0], size, seed * 100 + k, sides if size > 0.8 * r else sides - 1)
            if len(done) >= count:
                break
    return np.array([p for p, _ in done]), np.array([s for _, s in done])


def starfish(bag, mat, field, at, r, seed=1, lift=0.007, turn_=0.3):
    """Étoile de mer plaquée sur la surface : cinq bras à arête. Tuile : S du centre à la pointe."""
    rnd = random.Random(seed)
    c = field.settle(at)[0]
    n = field.normal(c, 0.02)[0].astype(float)
    u = L.unit(np.cross(n, [0.31, 0.2, 0.93]))
    w = np.cross(n, u)
    ring = []
    for k in range(20):
        a = math.tau * k / 20 + turn_
        q = (0.30, 0.60, 1.0, 0.60)[k % 4]
        a += (0.11 if k % 4 == 1 else -0.11) if k % 2 else rnd.uniform(-0.08, 0.08)
        ring.append((q * (1 if k % 4 != 2 else rnd.uniform(0.9, 1.1)), a))
    edge = field.settle([c + (u * math.cos(a) + w * math.sin(a)) * r * q for q, a in ring], 0.0008)
    ridge = field.settle([c + (u * math.cos(a) + w * math.sin(a)) * r * q * 0.55 for q, a in ring], lift)
    P = np.array([np.repeat((c + n * lift * 1.5)[None], 20, 0), ridge, edge, edge - n * 0.006])
    S = np.array([[0.02] * 20 + [0.02], [0.45 * q for q, _ in ring] + [0.45 * ring[0][0]], [q for q, _ in ring] + [ring[0][0]], [1.0] * 21])
    bag.grid(mat, P, np.clip(S, 0, 1), np.linspace(0, 1, 21), closed=True)


def mussel(bag, mat, at, normal, way, size, seed=1):
    """Moule : deux valves bombées, l'arête en haut. Tuile : S de la charnière au bord."""
    n, w = L.unit(normal), np.asarray(way, float)
    w = L.unit(w - n * (w @ n))
    s = np.cross(n, w)
    at = np.asarray(at, float)
    prof = [(-0.05, 0.05, 0.05), (0.25, 0.30, 0.34), (0.62, 0.38, 0.40), (0.95, 0.22, 0.24), (1.08, 0.03, 0.05)]
    P = np.array([[at + w * size * t + n * size * (0.05 + b * math.sin(a) * 0.9) + s * size * wd * math.cos(a) * 0.62 for a in np.linspace(-0.4, math.pi + 0.4, 6)] for t, wd, b in prof])
    bag.nappe(mat, P, np.repeat(np.linspace(0, 1, len(prof))[:, None], 6, 1), np.linspace(0, 1, 6))


def disc(bag, mat, centre, normal, up, r, dome_=0.16, sides=18, thick=0.016, rings=(0.0, 0.40, 0.76, 1.0)):
    """Bouclier rond bombé ; coordonnées de peinture : plan du bouclier, en mètres (S vers le bas,
    V à droite, centre au milieu de l'échantillon)."""
    n = L.unit(normal)
    v = np.asarray(up, float)
    v = L.unit(v - n * (v @ n))
    s = np.cross(v, n)
    a = np.arange(sides) / sides * math.tau
    C = np.asarray(centre, float)
    verts, param = [], []
    prof = [(q, dome_ * r * (1 - q * q)) for q in rings[1:]] + [(1.0, -thick), (0.55, dome_ * r * 0.55 - thick), (0.02, dome_ * r * 0.9 - thick)]
    verts.append(C + n * dome_ * r)
    param.append((0.0, 0.0))
    for q, h in prof:
        for b in a:
            verts.append(C + n * h + (s * math.cos(b) + v * math.sin(b)) * r * q)
            param.append((-math.sin(b) * r * q, math.cos(b) * r * q))
    faces = [(0, 1 + k, 1 + (k + 1) % sides) for k in range(sides)]
    for j in range(len(prof) - 1):
        for k in range(sides):
            l = (k + 1) % sides
            faces.append((1 + j * sides + k, 1 + (j + 1) * sides + k, 1 + (j + 1) * sides + l, 1 + j * sides + l))
    V = np.array(verts)
    f0 = faces[0]
    if np.cross(V[f0[1]] - V[f0[0]], V[f0[2]] - V[f0[0]]) @ n < 0:
        faces = [f[::-1] for f in faces]
    bag.add(mat, V, faces, [(param[i][0] + r, param[i][1]) for f in faces for i in f])


def strake(bag, mat, P, out, width, thick=0.013, lap=0.014, shift=0.0, jag=0.3, seed=1):
    """Bordage de coque à clin : planche courbe dont le bas recouvre celle du dessous, bout éclaté.
    P : ligne du bas (n, 3) ; out : normales vers l'extérieur ; S le long (décalé de shift), V :
    hauteur (m). Rend (bas, haut) de la face du dehors."""
    rnd = random.Random(seed)
    P, out = np.asarray(P, float), np.asarray(out, float)
    T = L.unit(np.gradient(P, axis=0))
    up = L.unit(np.cross(out, T))
    up = up * np.where(up[:, 1:2] < 0, -1, 1)
    v = np.array([0.0, 0.34, 0.68, 1.0]) * width
    face = np.stack([P + out * lap * (1 - q / width) + up * q for q in v], 1)
    cut = np.array([rnd.uniform(-1.0, 0.45) for _ in v]) * width * jag
    cut[rnd.randrange(4)] = width * jag * 0.6  # au moins une écharde qui dépasse
    face[-1] += T[-1] * cut[:, None]
    face[-2] += T[-1] * cut[:, None] * 0.15
    S = np.repeat(L.arc_length(P)[:, None], 4, 1)
    S[-1] += cut
    S = np.maximum(S, 0) + shift
    way = 1 if np.cross(face[1, 0] - face[0, 0], face[0, 1] - face[0, 0]) @ out[0] > 0 else -1
    inner = np.stack([face[:, 0], face[:, -1]], 1) - out[:, None] * thick
    if way > 0:
        bag.nappe(mat, face, S, v)
        bag.nappe(mat, inner[:, ::-1], S[:, [3, 0]], v[[3, 0]])
    else:
        bag.nappe(mat, face[:, ::-1], S[:, ::-1], v[::-1])
        bag.nappe(mat, inner, S[:, [0, 3]], v[[0, 3]])
    for k, j, low in ((0, 0, 0.0), (3, 1, width)):  # chants du bas et du haut
        edge = np.stack([inner[:, j], face[:, k]], 1)
        flip = (k == 0) == (way > 0)
        bag.nappe(mat, edge if flip else edge[:, ::-1], S[:, [k, k]], np.array([low, low + 0.004]) if flip else np.array([low + 0.004, low]))
    end = np.stack([face[-1], np.stack([inner[-1, 0], inner[-1, 0] * 0.66 + inner[-1, 1] * 0.34, inner[-1, 0] * 0.32 + inner[-1, 1] * 0.68, inner[-1, 1]])], 0)
    bag.nappe(mat, end if way > 0 else end[:, ::-1], np.stack([S[-1], S[-1] + 0.006]), v if way > 0 else v[::-1])
    return face[:, 0], face[:, -1]


def lantern(bag, metal, glow, top, size=0.060, tall=0.135, sides=6):
    """Lanterne de fer à toit pointu, pendue par son anneau (top : l'anneau). Tuile des vitres : S
    du haut au bas, V le tour (une vitre = 1/sides). Rend le centre de la flamme."""
    top = np.asarray(top, float)
    a = np.arange(sides) / sides * math.tau
    ringed = lambda r, y: top + np.stack([np.cos(a) * r, np.full(sides, y), np.sin(a) * r], 1)
    y0 = -size * 0.62
    hoop = [top + np.array([math.cos(b) * size * 0.28, math.sin(b) * size * 0.32 - size * 0.10, 0]) for b in np.arange(9) / 9 * math.tau]
    closed_tube(bag, metal, hoop, size * 0.062, 4, (0, 0, 1))
    roof = [(0.05, 0.34), (0.20, 0.30), (0.22, 0.12), (0.46, 0.06), (0.60, -0.18), (1.34, -0.62), (1.40, -0.72), (1.26, -0.78), (0.86, -0.74)]
    bag.grid(metal, np.array([ringed(size * r, y0 + size * y) for r, y in roof]), np.linspace(0, 0.16, len(roof)), np.linspace(0, 0.34, sides + 1), closed=True)
    y1 = y0 - size * 0.74
    bag.grid(glow, np.array([ringed(size * r, y1 - tall * q) for r, q in ((0.86, 0.0), (0.97, 0.45), (0.90, 1.0))]), np.array([0.0, 0.45, 1.0]), np.linspace(0, 1, sides + 1), closed=True)
    y2 = y1 - tall
    base = [(0.86, 0.02), (1.16, 0.0), (1.22, -0.20), (1.02, -0.30), (0.70, -0.42), (0.28, -0.52), (0.16, -0.72), (0.03, -0.80)]
    bag.grid(metal, np.array([ringed(size * r, y2 + size * y) for r, y in base]), np.linspace(0, 0.14, len(base)), np.linspace(0, 0.34, sides + 1), closed=True)
    for b in a:
        d = np.array([math.cos(b), 0, math.sin(b)])
        L.tube(bag, metal, [top + d * size * r + (0, y, 0) for r, y in ((0.94, y1 + 0.004), (1.05, y1 - tall * 0.45), (0.98, y2 - 0.002))], size * 0.085, 4, caps=False)
    for q, r in ((0.30, 0.965), (0.72, 0.955)):
        closed_tube(bag, metal, ringed(size * r, y1 - tall * q), size * 0.050, 4, (0, 1, 0))
    return top + np.array([0, y1 - tall * 0.5, 0])


def kelp(bag, mat, field, roots, lengths, widths, seed=1, steps=5, lead=0.35, gravity=0.55, ruffle=0.22, curl=0.35, lift=0.012, back=True, normals=None):
    """Lames de varech : rubans à nervure et bords froncés qui suivent le volume. Tuile : S du pied
    à la pointe, V en travers."""
    g = np.random.default_rng(seed)
    p = np.asarray(roots, float).reshape(-1, 3)
    n = len(p)
    ln = np.broadcast_to(np.asarray(lengths, float), (n,)) * g.uniform(0.62, 1.38, n)
    wd = np.broadcast_to(np.asarray(widths, float), (n,)) * g.uniform(0.75, 1.30, n)
    nor = field.normal(p, 0.015).astype(float) if normals is None else np.broadcast_to(np.asarray(normals, float), (n, 3))
    side = L.unit(np.cross(DOWN, nor) + g.normal(0, 0.05, (n, 3)))
    way = L.unit(nor * lead + DOWN * (1 - lead) + side * g.normal(0, 0.22, n)[:, None])
    phase = g.uniform(0, 6, n)
    q, up = p - nor * 0.006, nor
    pts, ups = [q], [up]
    gap = lift * g.uniform(0.4, 1.7, n)
    for k in range(steps):
        way = L.unit(way * (1 - gravity) + DOWN * gravity + side * (curl * np.sin(phase + k * 1.25))[:, None] + nor * (0.16 * np.sin(phase * 1.7 + k * 1.6))[:, None])
        q = q + way * (ln / steps)[:, None]
        v, m = field.value(q).astype(float), field.normal(q, 0.015).astype(float)
        q = q + m * np.clip(gap - v, 0, 0.06)[:, None]
        up = L.unit(up * 0.55 + np.where(np.abs(v)[:, None] < 0.08, m, up) * 0.45)
        pts.append(q)
        ups.append(up)
    pts, ups = np.stack(pts, 1), np.stack(ups, 1)
    t = np.linspace(0, 1, steps + 1)
    prof = np.interp(t, [0, 0.12, 0.38, 0.72, 1.0], [0.36, 0.70, 1.0, 0.82, 0.10])
    S = np.repeat(t[:, None], 3, 1)
    twist = g.uniform(-0.9, 0.9, n)
    for i in range(n):
        T = L.unit(np.gradient(pts[i], axis=0))
        s = L.unit(np.cross(T, ups[i]))
        a = twist[i] * t
        c = L.unit(np.cross(s, T))
        s, c = s * np.cos(a)[:, None] + c * np.sin(a)[:, None], c * np.cos(a)[:, None] - s * np.sin(a)[:, None]
        w = wd[i] * prof[:, None] / 2
        k = np.arange(steps + 1)
        left = pts[i] - s * w + c * w * 2 * ruffle * np.sin(k * 2.2 + phase[i])[:, None]
        right = pts[i] + s * w + c * w * 2 * ruffle * np.sin(k * 2.5 + phase[i] * 1.9 + 1)[:, None]
        P = np.stack([left, pts[i] - c * w * 0.25, right], 1)
        V = np.array([0.0, 0.5, 1.0])
        if np.cross(P[1, 1] - P[0, 1], P[1, 2] - P[1, 1]) @ ups[i, 0] < 0:
            P, V = P[:, ::-1], V[::-1]
        bag.nappe(mat, P, S, V)
        if back:
            bag.nappe(mat, P[:, ::-1], S, V[::-1])


def ball(bag, mat, at, r, up=(0, 1, 0), rows=6, sides=10, squash=1.0):
    """Boule (flotteur de verre, bouchon) ; tuile : S d'un pôle à l'autre, V le tour."""
    n = L.unit(up)
    u = L.unit(np.cross(n, [0.31, 0.2, 0.93]))
    w = np.cross(n, u)
    a = np.arange(sides) / sides * math.tau
    P = [np.asarray(at) + n * r * squash * math.cos(b) + r * max(math.sin(b), 0.02) * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w) for b in np.linspace(0, math.pi, rows + 1)]
    bag.grid(mat, np.array(P), np.linspace(0, 1, rows + 1), np.linspace(0, 1, sides + 1), closed=True)


def floats(bag, mat, points, r=0.017, half=0.024):
    """Flotteurs de liège enfilés sur une ralingue ; points : (position, direction)."""
    for p, d in points:
        d = L.unit(d)
        L.tube(bag, mat, [np.asarray(p) + d * half * q for q in (-1.0, -0.72, 0.72, 1.0)], [r * 0.62, r, r, r * 0.62], 7, unit=True)


def hook(bag, mat, at, way, normal, size=0.05, r=0.0030):
    """Hameçon planté en at : hampe vers way, courbe du côté de normal, œillet et ardillon."""
    w = L.unit(way)
    n = np.asarray(normal, float)
    n = L.unit(n - w * (n @ w))
    at = np.asarray(at, float)
    arc = [at + n * size * 0.30 * (1 - math.cos(b)) - w * size * 0.30 * math.sin(b) for b in np.linspace(0.0, math.pi * 1.05, 7)]
    line = [at + w * size, at + w * size * 0.5] + arc
    L.tube(bag, mat, line, [r] * 7 + [r * 0.8, r * 0.15], 4, n=12)
    closed_tube(bag, mat, [at + w * (size + 0.006 + 0.007 * math.sin(b)) + n * 0.007 * math.cos(b) for b in np.arange(6) / 6 * math.tau], r * 0.75, 3, np.cross(w, n))
    return at + w * (size + 0.012)
