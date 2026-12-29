"""47.2 Le Glacier aux ossements : la montagne a gelé autour du squelette d'un dragon ancêtre.

    python montagne_2.py <terrain-47.json.gz> <images> <sortie> <mailles>
Sa gueule ouverte est la porte ; on monte entre ses côtes, son échine borde le sentier jusqu'au sommet. Une aile
immense, dont la peau est devenue glace, couvre la falaise. La nuit, la moelle de ses os brisés luit en bleu.
"""
import sys

import numpy as np
from scipy import ndimage
from scipy.spatial import ConvexHull, HalfspaceIntersection

from chantier import TILE, UP, Bag, block, boulder, grid, mix, shield, spline, step, tints, tube, turn, unit
from colonnes import ancestor, stand
from gardiens import beast, load
from glacier import basis, burst, cascade, egg, fringe, glaze, icicle, shard
from montagne import COURT, PLATEAU, RAMP_HALF, Mountain
from montagne_1 import blade, polar, settle, wild
from ossements import IVORY, bone, marrow, rib, shaft
from pierres import ribbon, rune, spiral
from roche import SNOW, Cliffs, wave

ROCK = np.array((0.80, 0.85, 0.94))
ICE = np.array((0.86, 0.96, 1.0))
BLUE = np.array((0.46, 0.80, 1.0))                      # la moelle et les gravures
GLOW, FLAME = '6cc8ff', '4cb4ff'
SKULL, NOD = 6.2, 46.0                                  # taille du crâne (mètres par unité) ; de combien il pique du nez
HEART = 104.0                                           # le cœur pend au-dessus du sentier, à cette distance du sommet
DUG = 0.9


def wisp(b, at, size, reach=0.0, force=2.4, lift=None, pool=None):
    """Feu follet bleu."""
    at = np.asarray(at, float)
    b.flames.append([*at, size, 1.0])
    b.halos.append([*(at + UP * size * 0.45), FLAME, 1.7 * size])
    if reach:
        b.lights.append([*(at + UP * size * 0.9), '58b8ff', reach, force])
    b.pools.append([*(at + UP * 0.3), FLAME, pool or 3.2 * size, 0.34] + ([lift] if lift is not None else []))


def trail(M, rng):
    """Le sentier : une coulée de neige tassée, creusée par les pas, en corniche au-dessus du vide ; des os pour marches."""
    S = np.arange(-1.0, M.foot + 0.9, 0.62)
    A = np.array((-8.4, -7.5, -6.6, -5.6, -4.4, -3.2, -2.1, -1.1, 0.0, 1.1, 2.1, 3.2, 4.4, 5.6, 6.6, 7.5, 8.5, 9.5, 10.5, 11.2, 11.5))
    wander = lambda s: 1.5 * np.sin(s * 0.085 + 0.6) + 0.6 * np.sin(s * 0.21)
    s, a = np.meshgrid(S, A, indexing='ij')
    edge = a + np.where(a > 8.6, 0.7 * np.sin(s * 0.31) + 0.4 * np.sin(s * 0.83 + 2), 0)
    xz = M.path(s.ravel(), edge.ravel()).reshape(*s.shape, 2)
    y = M.path_y(s)
    p3 = np.stack([xz[..., 0], y * 0, xz[..., 1]], -1)
    h = 0.05 + 0.13 * wave(p3, 5.0, 31) + 0.05 * wave(p3, 1.8, 32)
    h += 0.65 * np.clip((np.abs(a) - 5.4) / 2.6, 0, 1.3) ** 1.6 * (1 + 0.5 * wave(p3, 7.0, 33))
    h -= np.interp(a, (9.4, 10.5, 11.2, 11.5), (0, 0.45, 1.3, 2.9))
    h -= 0.20 * np.exp(-((a - wander(s)) / 1.35) ** 2)
    P = np.stack([xz[..., 0], y + h, xz[..., 1]], -1)
    e1, e2 = np.gradient(P, axis=0), np.gradient(P, axis=1)
    N = unit(np.cross(e2, e1))
    N *= np.where(N[..., 1:2] < 0, -1, 1)
    c = SNOW * (1 - 0.13 * np.exp(-((a - wander(s)) / 1.0) ** 2))[..., None]
    c = mix(c, (0.70, 0.86, 0.97), step(10.4, 11.5, a)[..., None])                                 # le dessous de la corniche est bleu
    flip = np.cross(P[0, 1] - P[0, 0], P[1, 0] - P[0, 0])[1] < 0
    for part in range(8):
        k = np.nonzero((S >= part * 19.4 - 1.1) & (S <= (part + 1) * 19.4 + 0.63 - 1.1))[0]
        bag = M.objects.setdefault('neige_%d' % part, Bag())
        grid(bag, 'neige', P[k], xz[k] / TILE['neige'][0], c[k], N[k], flip)
        for i in k[1::2]:                                                                         # glaçons sous la corniche
            if rng.random() < 0.5:
                icicle(bag, P[i, -2], rng.uniform(0.5, 1.9), rng.uniform(0.07, 0.13), rng)
    for q in np.arange(1.2, M.foot - 7.0, 1.24):                                                  # marches : des os, à demi enfouis
        if rng.random() < 0.10:
            continue
        w = rng.uniform(1.3, 2.4)
        o = wander(q) + rng.uniform(-0.3, 0.3)
        t = rng.uniform(-0.28, 0.28)
        bend = rng.uniform(-0.12, 0.12)
        ends = [np.array((*M.path(q + e * t + bend * (e == 0), o + e * w), 0))[[0, 2, 1]] + UP * (float(M.path_y(q + e * t)) - 0.01) for e in (-1, 0, 1)]
        shaft(M.objects['neige_%d' % min(int((q + 1.1) // 19.4), 7)], ends, rng.uniform(0.11, 0.16), rng, 9, 7, 1.0, (2.0, 1.8))
    return wander


def spine(M, s):
    """L'échine : (écart, hauteur) au-dessus du sentier ; elle passe au milieu, puis plonge vers le vide et borde le chemin."""
    S = (0.0, 4, 20, 58, 66, 73, 80, 87, 96, 112, 126, 134)
    a = np.interp(s, S, (8.0, 8.2, 8.5, 8.7, 8.9, 8.8, 5.2, 1.2, 0, 0, 0, 0))
    h = np.interp(s, S, (0.75, 0.8, 1.05, 1.5, 2.4, 6.0, 10.4, 12.2, 12.8, 13.0, 12.0, 10.4))
    p = M.path(s, a)
    return np.stack([p[..., 0], M.path_y(s) + h, p[..., 1]], -1)


def skull_frame(M):
    """Où est le crâne : (origine, repère) ; put(q) = origine + repère @ q * SKULL."""
    s0 = 141.5
    d, c = M.down(s0), M.path(s0)
    D = np.array((d[0], 0, d[1]))
    p = np.radians(NOD)
    z = D * np.cos(p) - UP * np.sin(p)
    x = unit(np.cross(UP, z))
    return np.array((c[0], float(M.path_y(s0)) + 9.4, c[1])), np.stack([x, np.cross(z, x), z], 1)


def carcass(M, rng, folder):
    """Vertèbres du cou à la queue, et les côtes qui font du sentier un tunnel."""
    big, small = bone(folder, 'vertebre', snow=SNOW, share=0.9), bone(folder, 'vertebre_petit', snow=SNOW, share=0.9)
    head, m = skull_frame(M)
    nape = head + m @ (np.array((0, 0.32, -1.62)) * SKULL)
    S = np.linspace(2.0, 135.0, 3000)
    k = int(np.searchsorted(S, 121.0))
    P = spine(M, S)
    P[k:] = _neck(P, k, nape, m[:, 2])
    size = np.interp(S, (2, 30, 60, 84, 92, 121, 135), (0.72, 1.25, 1.75, 2.35, 2.6, 2.6, 2.0))
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    at, n, cage = 0.0, 0, []
    while at < L[-1]:
        i = min(int(np.searchsorted(L, at)), len(S) - 1)
        s, z = S[i], size[i]
        d = unit(P[min(i + 12, len(S) - 1)] - P[max(i - 12, 0)])                                  # vers la tête
        o = M.out(s)
        x = unit(np.cross(UP, d))
        y = np.cross(d, x)
        roll = rng.uniform(-0.12, 0.12) + (0.20 * np.sin(s * 0.3) if s < 66 else 0)
        x, y = x * np.cos(roll) + y * np.sin(roll), y * np.cos(roll) - x * np.sin(roll)
        bag = M.objects.setdefault('echine_%d' % int(s // 22), Bag())
        if not (s < 70 and rng.random() < 0.05):
            bag.merge(big if s > 76 else small, P[i] + rng.normal(0, 0.04, 3), scale=z, matrix=np.stack([x, y, d], 1))
        if s < 66 and n % 7 == 3:                                                                 # un feu follet dans une vertèbre sur sept
            wisp(bag, P[i] + UP * z * 0.55 - np.array((o[0], 0, o[1])) * z * 0.55, 0.95, 13.0 if n % 14 == 3 else 0.0, 2.3, DUG + 0.2)
        if 88 < s < 124:
            for side in (-1, 1):
                wide = np.interp(s, (88, 100, 118, 127), (0.94, 1.0, 1.0, 0.86))
                r = rng.random()
                if r < 0.05:
                    continue
                broken = 0.05 < r < (0.24 if side > 0 else 0.15)
                pts = [(0.95, 0.15), (5.2 if side > 0 else 4.5, 0.35), (8.4 if side > 0 else 6.2, -3.4), (9.5 if side > 0 else 6.1, -8.4), (8.6 if side > 0 else 5.4, -13.4)]
                q = []
                for t, (a, h) in enumerate(pts):
                    lag = 0.55 * t + rng.uniform(-0.15, 0.15)                                         # les côtes partent vers la queue
                    c = M.path(s - lag, side * a * wide)
                    q.append((c[0], float(P[i][1]) + h - (float(M.path_y(s)) - float(M.path_y(s - lag))), c[1]))
                if broken:
                    q = q[:3] + [np.asarray(q[3]) + (np.asarray(q[2]) - np.asarray(q[3])) * rng.uniform(0.1, 0.7)]
                p = rib(bag, q, rng.uniform(0.46, 0.56), rng, 20, broken)
                cage.append((s, side, p))
                if rng.random() < 0.7:                                                                # glaçons sous l'arc
                    for e in rng.integers(3, 10, 5):
                        icicle(bag, p[e] - UP * 0.20, rng.uniform(0.6, 2.4), rng.uniform(0.09, 0.15), rng)
        at += z * 0.97
        n += 1
    heart(M, rng, cage, P, S)


def _neck(P, k, nape, way):
    """Le cou : de l'échine à la nuque, en courbe."""
    q = spline([P[k - 1], P[k - 1] + (P[k - 1] - P[k - 60]) * 1.6, nape - way * 2.2, nape], 300)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    t = np.linspace(0, L[-1], len(P) - k + 1)[1:]
    return np.stack([np.interp(t, L, q[:, e]) for e in range(3)], 1)


def heart(M, rng, cage, P, S):
    """Le cœur de l'ancêtre, changé en cristal, pendu à ses veines gelées : il éclaire tout le tunnel."""
    b = Bag()
    p = M.path(HEART, 0.0)
    y = float(M.path_y(HEART))
    d, o = M.down(HEART), M.out(HEART)
    D, O = np.array((d[0], 0, d[1])), np.array((o[0], 0, o[1]))
    c = np.array((p[0], y + 7.4, p[1]))
    tone = np.array((0.36, 0.68, 0.92))
    for at, size, seed in (((-0.80, 0.70, 0), (2.5, 2.6, 2.3), 3), ((0.85, 0.50, 0.1), (2.2, 2.3, 2.1), 4), ((0.05, -0.75, 0), (2.6, 3.7, 2.4), 5)):
        facets(b, c + O * at[0] + UP * at[1] + D * at[2], size, seed, tone, rng)
    for k in range(13):                                                                                     # éclats qui poussent dessus
        a = k * 2.39996
        q = O * np.cos(a) * 1.25 + D * np.sin(a) * 1.1 + UP * rng.uniform(-1.3, 1.1)
        burst(b, 'cristal', c + q * 0.82, rng.uniform(0.7, 1.4), rng, 4, tone * 1.35, unit(q), 0.7)
    top = c + UP * 1.6
    i = int(np.searchsorted(S, HEART))
    ends = [P[i - 40], P[i + 40]] + [q[int(rng.integers(5, 11))] for s, _, q in cage if abs(s - HEART) < 8.5]
    for k, e in enumerate(ends):                                                                             # les veines
        way = unit((e - top) * (1, 0, 1)) if k > 1 else np.zeros(3)
        mid = (top + e) / 2 - UP * rng.uniform(0.2, 1.4) + way * rng.uniform(0.2, 0.9)
        r = rng.uniform(0.17, 0.27) if k > 1 else 0.42
        pts = [c + UP * 0.9 + way * 0.8, top + way * 1.2 + UP * 0.3, mid, e]
        tube(b, 'glace', pts, (r * 1.9, r * 1.3, r * 0.75, r * 0.60, r * 1.1), 8, 16, tint=(0.86, 0.97, 1.0), rng=rng, bump=0.10, seed=k)
        q = spline(pts[1:], 12)
        for t in rng.integers(2, 10, 4):
            icicle(b, q[t] - UP * 0.10, rng.uniform(0.4, 1.7), 0.085, rng)
        if k > 1:                                                                                              # une veinule, à mi-chemin
            t = q[int(rng.integers(5, 8))]
            tube(b, 'glace', [t, t + way * 0.9 - UP * rng.uniform(0.3, 0.9), t + way * 1.7 + UP * rng.uniform(-0.6, 0.6) + D * rng.uniform(-1, 1)], (r * 0.6, r * 0.35, 0.03), 6, 7, tint=(0.86, 0.97, 1.0), rng=rng)
    for k in range(9):
        icicle(b, c + O * rng.uniform(-0.8, 0.8) + D * rng.uniform(-0.7, 0.7) - UP * rng.uniform(1.6, 2.3), rng.uniform(0.8, 2.4), 0.13, rng)
    b.halos += [[*c, GLOW, 8.5], [*c, 'bfeaff', 3.0]]
    M.home(b).lights.append([*(c - UP * 0.4), '6cc8ff', 27.0, 5.4])
    M.home(b).pools.append([p[0], y + 1.0, p[1], GLOW, 10.0, 0.42])
    M.objects['coeur'] = b
    M.pivots['coeur'] = (c, 0.0)


def facets(b, at, size, seed, tone, rng, planes=30):
    """Gros cristal taillé : une trentaine de plans autour d'un ovoïde ; chaque facette a sa clarté."""
    r = np.random.default_rng(seed)
    k = np.arange(planes) + 0.5
    y, a = 1 - 2 * k / planes, k * 2.39996
    n = unit(np.stack([np.sqrt(1 - y * y) * np.cos(a), y, np.sqrt(1 - y * y) * np.sin(a)], 1) + r.normal(0, 0.16, (planes, 3)))
    v = HalfspaceIntersection(np.column_stack([n, -r.uniform(0.82, 1.0, planes)]), np.zeros(3)).intersections * np.asarray(size, float) / 2
    hull = ConvexHull(v)
    keys = {}
    for tri, eq in zip(hull.simplices, hull.equations):
        side = keys.setdefault(tuple(np.round(eq, 3)), r.uniform(0.62, 1.40))
        p = v[tri]
        if np.cross(p[1] - p[0], p[2] - p[0]) @ eq[:3] < 0:
            p = p[::-1]
        b.boxed('cristal', p + np.asarray(at), [[0, 1, 2]], np.clip(tone * side * np.array((0.9, 1.0, 1.1))[:, None], 0, 1), 0.0, rng)


def face(cliffs, phi, y):
    """Distance de la falaise au milieu, dans la direction phi (degrés) à la hauteur y : là où la roche passe sous y."""
    phi, y = np.broadcast_arrays(np.radians(np.asarray(phi, float)), np.asarray(y, float))
    r = np.arange(24.0, 64, 0.5)
    q = np.stack([np.sin(phi)[..., None] * r, np.cos(phi)[..., None] * r], -1)
    under = cliffs.surface(q.reshape(-1, 2)).reshape(q.shape[:-1]) < y[..., None]
    run = under[..., :-4] & under[..., 1:-3] & under[..., 2:-2] & under[..., 3:-1]
    out = r[np.where(run.any(-1), run.argmax(-1), 0)]
    return np.where(y > 150, 25.5 + (y - 150) * 0.10, out)


def wing(M, cliffs, rng):
    """L'aile : bras, doigts, et la peau devenue glace, drapée sur la falaise."""
    W = (-34.0, 129.0)
    lines = dict(bras=((-31, 78), (-18, 90), (-6, 101)), avant=((-6, 101), (-17, 118), W), pouce=(W, (-41, 134), (-45, 143)),
                 doigt1=(W, (-33, 148), (-27, 166), (-19, 178)), doigt2=(W, (-16, 143), (5, 146), (25, 137)), doigt3=(W, (-13, 131), (10, 124), (27, 107)), doigt4=(W, (-20, 119), (-1, 106), (11, 84)))
    curve = {}
    for name, pts in lines.items():
        q = spline([(a, h, 0) for a, h in pts], 15)
        r = face(cliffs, q[:, 0], q[:, 1])
        r = ndimage.gaussian_filter1d(ndimage.maximum_filter1d(r, 3, mode='nearest'), 1.3, mode='nearest')
        curve[name] = np.column_stack([q[:, :2], r])
    place = lambda c, more=0.0: np.stack([np.sin(np.radians(c[..., 0])) * (c[..., 2] + more), c[..., 1], np.cos(np.radians(c[..., 0])) * (c[..., 2] + more)], -1)
    b = Bag()
    for name, r in (('bras', 1.75), ('avant', 1.45)):
        shaft(b, place(curve[name], r + 0.5)[::2], r * 0.92, rng, 18, 12, 0.92, (1.7, 1.6))
    for name, r in (('doigt1', 1.0), ('doigt2', 0.95), ('doigt3', 0.95), ('doigt4', 0.95), ('pouce', 0.9)):
        p = place(curve[name], r + 0.5)
        cut = (5, 10) if name != 'pouce' else (7,)
        ends = [0, *cut, 14]
        for i, (u, v) in enumerate(zip(ends[:-1], ends[1:])):                                        # phalanges
            k = r * (1 - 0.24 * i)
            last = v == 14
            shaft(b, p[u:v + 1], k * 0.86, rng, 12, 10, 0.92, (1.65, 1.5 if not last else 0.10))
    boulder(b, place(np.array([[W[0], W[1], face(cliffs, W[0], W[1])]]), 1.9)[0], (4.0, 4.4, 4.0), 5, 2, 'fossile', IVORY, rough=0.05, cuts=3, soft=0.8)
    M.objects['aile'] = b
    skin = Bag()
    for k, (one, two, reach, sag) in enumerate((('doigt2', 'doigt3', 1.0, 0.26), ('doigt3', 'doigt4', 1.0, 0.24), ('doigt4', 'bras', 0.96, 0.10))):
        A, B = curve[one][:, :2], (curve[two] if two != 'bras' else np.concatenate([curve['avant'][::-1][::2], curve['bras'][::-1][::2]]))[:, :2]
        nt, nw = 26, 15
        t, w = np.linspace(0.03, 1, nt)[:, None], np.linspace(0, 1, nw)[None]
        lim = reach * (1 - sag * np.sin(np.pi * w) ** 0.8 * (1 + 0.25 * np.sin(w * 17 + k)))                # bord en festons
        T = np.clip(t * lim, 0, 1)
        read = lambda C: np.stack([np.interp(T, np.linspace(0, 1, len(C)), C[:, q]) for q in range(2)], -1)
        C = read(A) * (1 - w)[..., None] + read(B) * w[..., None]
        r = face(cliffs, C[..., 0], C[..., 1])
        r = ndimage.gaussian_filter(ndimage.maximum_filter(r, 5, mode='nearest'), 1.6, mode='nearest')
        fold = np.sin(w * np.pi * 7 + 1.3 * np.sin(t * 4 + k)) * 0.42 * t * np.sin(np.pi * w) ** 0.4
        P = place(np.dstack([C, r]), 0.35)
        d = unit(P * (1, 0, 1))
        P = P + d * fold[..., None]
        e1, e2 = np.gradient(P, axis=0), np.gradient(P, axis=1)
        N = unit(np.cross(e1, e2))
        N *= np.where(((N * d).sum(-1)).mean() < 0, -1, 1)
        s = np.concatenate([np.zeros((1, nw)), np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2), 0)])
        x = np.concatenate([np.zeros((nt, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), 1)], 1)
        tone = mix((0.70, 0.86, 0.96), (1.0, 1.0, 1.0), 0.5 + 0.5 * np.sin(w * np.pi * 7 + 1.3 * np.sin(t * 4 + k))[..., None]) * (1.04 - 0.22 * t)[..., None]
        flip = np.dot(np.cross(P[5, 6] - P[5, 5], P[6, 5] - P[5, 5]), N[5, 5]) < 0
        grid(skin, 'voile', P, np.stack([x / TILE['voile'][0] + 0.37 * k, s / TILE['voile'][1]], -1), np.clip(tone, 0, 1), N, flip)
        for i in range(nw - 1):                                                                            # la frange de glaçons
            for q in np.linspace(0.1, 0.9, 4):
                e = P[-1, i] * (1 - q) + P[-1, i + 1] * q
                icicle(skin, e + UP * 0.15, rng.uniform(0.8, 3.4), rng.uniform(0.12, 0.24), rng)
    M.objects['peau_de_glace'] = skin
    for q in ((-10, 128), (8, 112), (-8, 96)):
        p = place(np.array([[*q, face(cliffs, *q)]]), 6.5)[0]
        M.lights.append([*p, '7cc8ff', 19.0, 2.2])


def gate(M, rng, g, folder):
    """La gueule : on entre entre ses mâchoires, barrées par son dernier souffle, gelé en touchant le sol."""
    s0 = 141.5
    down, out = M.down(s0), M.out(s0)
    D, O = np.array((down[0], 0, down[1])), np.array((out[0], 0, out[1]))
    c = M.path(s0)
    base = np.array((c[0], float(M.path_y(s0)), c[1]))
    head, m = skull_frame(M)
    put = lambda q: head + m @ (np.asarray(q, float) * SKULL)
    b = Bag()
    b.merge(bone(folder, 'crane', snow=SNOW, share=0.75, mark=BLUE, tile=0.55), head, scale=SKULL, matrix=m)
    for s in (-1, 1):                                                                                 # le feu bleu au fond des orbites
        burst(b, 'cristal', put((s * 0.40, 0.44, -0.04)), 1.3, rng, 6, (0.60, 0.88, 1.0), unit(m @ np.array((s * 0.8, 0.4, 0.5))), 1.0)
        wisp(b, put((s * 0.60, 0.40, 0.08)), 2.7)
        b.halos += [[*put((s * 0.70, 0.55, 0.16)), 'c8eeff', 1.9], [*put((s * 0.74, 0.55, 0.18)), GLOW, 4.4]]
        M.lights.append([*put((s * 1.10, 0.75, 0.55)), '58b8ff', 16.0, 3.4])
        for q in range(9):                                                                              # glace aux dents et aux cornes
            t = rng.uniform(0, 1)
            icicle(b, put((s * np.interp(t, (0, 0.5, 1), (0.60, 0.45, 0.22)), 0.0, np.interp(t, (0, 0.5, 1), (-0.2, 0.75, 1.62)))), rng.uniform(0.7, 2.2), 0.12, rng)
            e = spline([(0.80, 1.05, -1.16), (1.24, 1.22, -1.66), (1.50, 1.62, -2.10)], 12)[int(rng.integers(0, 11))]
            icicle(b, put(e * (s, 1, 1)), rng.uniform(0.7, 2.0), 0.12, rng)
    M.objects['crane'] = b
    b = Bag()
    slope = np.radians(33.0)
    zj = D * np.cos(slope) - UP * np.sin(slope)
    half = bone(folder, 'machoire', snow=SNOW, share=0.6, tile=0.55)
    for s in (-1, 1):
        way = unit(zj + O * s * 0.06)
        xj = unit(np.cross(UP, way))
        mj = np.stack([xj, np.cross(way, xj), way], 1)
        right = 1 if xj @ O > 0 else -1                                                                   # la demi-mâchoire de droite va du côté +x
        b.merge(half if s * right > 0 else half.mirrored(), base + O * s * 7.6 + UP * 0.5, scale=SKULL * 0.94, matrix=mj)
    M.objects['machoires'] = b
    breath(M, rng, put)


def breath(M, rng, put):
    """Le souffle : un jet pris par le froid entre la gueule et le sol, et l'éclatement qui ferme le passage."""
    b = Bag()
    q0 = M.foot - 6.4
    c = M.path(q0)
    foot = np.array((c[0], float(M.path_y(q0)) - 0.3, c[1]))
    d, o = M.down(q0), M.out(q0)
    slope = float(M.path_y(q0 - 2) - M.path_y(q0 + 2)) / 4
    D, O = unit((d[0], -slope, d[1])), np.array((o[0], 0, o[1]))
    U = unit(np.cross(O, D))
    U = U * np.sign(U[1])
    top = put((0, 0.10, 0.62))
    path = spline([top, top * 0.62 + foot * 0.38 + D * 0.7, top * 0.25 + foot * 0.75 + D * 0.5, foot], 15)
    r = np.interp(np.linspace(0, 1, 15), (0, 0.3, 0.75, 1), (0.62, 0.80, 1.10, 1.9))
    a = np.linspace(0, 2 * np.pi, 33)                                                                      # le jet : des filets d'eau tordus, soudés par le gel
    t = np.linspace(0, 1, 15)
    turnw = a[None] + 1.1 * t[:, None]
    R = r[:, None] * (0.86 + 0.26 * np.abs(np.sin(a * 3.5 + 0.7))[None] + 0.12 * np.sin(a * 2 + 9 * t[:, None])) * (1 + 0.09 * np.sin(t[:, None] * 27 + 2.5 * np.sin(a)))
    P = path[:, None] + O * (np.cos(turnw) * R)[..., None] + D * (np.sin(turnw) * R)[..., None]
    P[:, -1] = P[:, 0]
    e1, e2 = np.gradient(P, axis=0), np.gradient(P, axis=1)
    N = unit(np.cross(e1, e2))
    N *= np.where((N * (P - path[:, None])).sum(-1).mean() < 0, -1, 1)
    tone = mix((0.50, 0.80, 0.95), (1.0, 1.0, 1.0), step(0.80, 1.10, R / r[:, None])[..., None])
    uv = np.stack([np.broadcast_to(a[None] * 0.35, R.shape), np.broadcast_to(t[:, None] * 1.6, R.shape)], -1)
    grid(b, 'givre', P, uv, tone, N, np.dot(np.cross(P[4, 6] - P[4, 5], P[5, 5] - P[4, 5]), N[4, 5]) < 0)
    for k in range(18):                                                                                     # gouttes étirées le long du jet
        i = int(rng.integers(1, 12))
        q = k * 2.39996
        side = O * np.cos(q) + D * np.sin(q)
        way = unit(path[i + 1] - path[i] + side * rng.uniform(0.05, 0.45))
        L = rng.uniform(1.6, 3.6)
        shard(b, 'cristal' if k % 3 == 0 else 'glace', path[i] + side * r[i] * 0.8, way * L, L * 0.075, rng, (0.80, 0.94, 1.0), 5, 0.5, 0.35)
    for k in range(74):                                                                                      # l'éclatement : tout part du même point, en étoile
        q = k * 2.39996 + rng.uniform(-0.15, 0.15)
        up = np.radians(8 + 66 * ((k * 0.61803) % 1) ** 0.9)
        out = O * np.cos(q) + D * np.sin(q)
        reach = np.interp(abs(np.cos(q)), (0, 1), (5.0, 8.6)) * np.interp(up, (0.1, 0.9, 1.3), (1.0, 0.98, 0.84)) * rng.uniform(0.66, 1.12)
        way = unit(out * np.cos(up) + U * np.sin(up) + rng.normal(0, 0.05, 3))
        shine = rng.random() < 0.28
        shard(b, 'cristal' if shine else 'glace', foot + out * rng.uniform(0.2, 1.5) - U * 0.5, way * reach, reach * rng.uniform(0.050, 0.082), rng,
              np.clip((np.array((0.55, 0.84, 1.0)) if shine else ICE) * rng.uniform(0.85, 1.08), 0, 1), 6, 0.42, 0.62)
    for s in (-1, 1):                                                                                            # contre la roche et la mâchoire, plus une fente
        for k in range(6):
            at = foot + O * s * rng.uniform(5.4, 7.6) + D * rng.uniform(-1.8, 1.4) - U * 0.5
            burst(b, 'glace', at, rng.uniform(2.6, 5.0), rng, 5, ICE * rng.uniform(0.85, 1.05), unit(U + O * s * rng.uniform(-0.5, 0.2) + D * rng.uniform(0.0, 0.4)), 0.62, thin=0.10)
    for x in (-0.55, 0.0, 0.55):
        b.halos.append([*(foot + O * x * 7 + U * 2.6 + D * 2.6), GLOW, 4.6])
    b.halos += [[*(foot + U * 1.6), 'bfeaff', 3.6], [*(path[3]), 'bfeaff', 2.4]]
    M.objects['souffle'] = b
    at = M.home(b)
    at.lights.append([*(foot + D * 6.4 + UP * 2.6), '78ccff', 16.0, 3.4])
    at.lights.append([*(foot - D * 4.5 + UP * 4.5), '78ccff', 13.0, 2.8])
    at.lights.append([*(path[4] + D * 3.0), '78ccff', 10.0, 2.4])
    at.pools.append([*(foot + D * 6.5 + UP * 0.6), GLOW, 9.0, 0.38])


def crackle(b, q, y, wide, mat, tint, rng, forks=0.35):
    """Fente dans la glace : une ligne brisée, qui s'effile et se ramifie. q : quelques points (x, z)."""
    q = [np.asarray(p, float) for p in q]
    for _ in range(2):                                                                                         # chaque segment se casse en deux
        out = [q[0]]
        for u, v in zip(q[:-1], q[1:]):
            n = np.array((-(v - u)[1], (v - u)[0]))
            out += [(u + v) / 2 + n * rng.uniform(-0.16, 0.16), v]
        q = out
    w = np.linspace(1, 0.25, len(q)) * wide * rng.uniform(0.55, 1.35, len(q))
    ribbon(b, mat, [(p[0], y, p[1]) for p in q], UP, w, tint)
    for i in range(2, len(q) - 2):
        if rng.random() < forks:
            d = q[i + 1] - q[i]
            d = d / max(np.linalg.norm(d), 1e-6)
            n = np.array((-d[1], d[0])) * rng.choice((-1, 1))
            L = rng.uniform(0.4, 1.6)
            e1 = q[i] + (d * 0.6 + n * 0.8) * L * 0.5
            e2 = e1 + (d * 0.8 + n * rng.uniform(0.1, 0.9)) * L * 0.5
            ribbon(b, mat, [(p[0], y, p[1]) for p in (q[i], e1, e2)], UP, np.array((0.6, 0.4, 0.12)) * wide, tint)
    return q


def court(M, rng, g):
    """Un étang gelé : glace bleue fendue, congères au bord, armes prises dans la glace."""
    b = Bag()
    level = lambda x, z: np.full(np.shape(x), M.court_y + 0.10)
    glaze(b, M.court, 12.9, level, rng, (0.80, 0.93, 1.0), rings=9, sides=56, edge=0.03, lobes=0.05)
    a = np.linspace(0, 2 * np.pi, 73)                                                                        # congères
    r = np.array((11.6, 12.6, 13.8, 15.2, 16.8))
    R, A = np.meshgrid(r, a, indexing='xy')
    X, Z = M.court[0] + np.cos(A) * R * (1 + 0.02 * np.sin(A * 5)), M.court[1] + np.sin(A) * R * (1 + 0.02 * np.sin(A * 5))
    n = 0.5 + 0.5 * wave(np.stack([X, 0 * X, Z], -1), 6.0, 41)
    lift = np.array((0.0, 0.34, 0.62, 0.40, -0.25))[None] * (0.45 + 0.9 * n)
    s, ac = M.locate(X, Z)
    lift = np.where((s >= 0) & (s < 153) & (np.abs(ac) < RAMP_HALF + 0.6), 0.02, lift)                          # rien devant l'escalier
    base = np.where(R < 14.5, M.court_y + 0.10, np.maximum(M.court_y, M.ground(X, Z)))
    P = np.stack([X, base + lift, Z], -1)
    P[-1] = P[0]
    e1, e2 = np.gradient(P, axis=0), np.gradient(P, axis=1)
    N = unit(np.cross(e2, e1))
    N *= np.where(N[..., 1:2] < 0, -1, 1)
    grid(b, 'neige', P, np.stack([X, Z], -1) / TILE['neige'][0], SNOW, N, np.cross(P[0, 1] - P[0, 0], P[1, 0] - P[0, 0])[1] < 0)
    for k in range(9):                                                                                          # grandes fentes blanches
        a0 = k * 0.70 + rng.uniform(-0.2, 0.2)
        q = [M.court + polar(rng.uniform(0.4, 2.0), a0)[[0, 2]]]
        while np.linalg.norm(q[-1] - M.court) < 11.0:
            a0 += rng.uniform(-0.45, 0.45)
            q.append(q[-1] + polar(rng.uniform(1.0, 2.2), a0)[[0, 2]])
        crackle(b, q, M.court_y + 0.150, 0.10, 'givre', (1, 1, 1), rng)
    for k in range(13):                                                                                         # lames et boucliers dans la glace
        a0, r0 = k * 2.39996 + 0.4, 2.2 + 2.3 * np.sqrt(k * 0.9)
        x, z = M.court + polar(r0, a0)[[0, 2]]
        if min(np.linalg.norm(np.array((x, z)) - q) for q in M.statues + [M.stele]) < 3.2:
            continue
        if k % 3:
            blade(b, (x, M.court_y - 0.35, z), unit(UP + polar(1, a0 + k) * rng.uniform(0.1, 0.6)), rng.uniform(1.5, 1.9), rng)
        else:
            shield(b, (x, M.court_y + 0.16, z), unit(UP + polar(1, a0) * rng.uniform(0.2, 0.9)), 0.55, rng, (((0.20, 0.36, 0.50), (0.86, 0.86, 0.80)), ((0.56, 0.18, 0.15), (0.86, 0.82, 0.72)))[k % 2], (4, 8)[k % 2])
    M.objects['etang'] = b


def guardians(M, rng, g, folder):
    """Trois bêtes de glace sur leurs blocs, chacune sous un arc de côtes ; celle qui a répondu brille de l'intérieur."""
    foot = [M.path(M.foot + 0.8, t) for t in (3.0, 0.0, -3.0)]
    for k, (name, q) in enumerate(zip(('renard', 'corbeau', 'loup'), M.statues)):
        yaw = float(np.degrees(np.arctan2(M.gate[0] - q[0], M.gate[1] - q[1])))
        on = k == 1 or M.game
        b = Bag()
        boulder(b, (0, 0.40, 0), (3.9, 1.9, 3.7), 40 + k, 2, 'glace', ICE * (1.0 if on else 0.85), rough=0.05, cuts=9, soft=0.25)
        block(b, 'glace', (0, 0.92, 0.05), (2.6, 0.5, 2.7), ICE, turn(8 * (k - 1)), 0.12, 0.08, rng)
        if on:
            body = beast(folder, name, 'cristal', (0.70, 0.93, 1.0), (1, 1, 1), (0.34, 0.66, 0.92), None, 0, (1.0, 1.0, 1.0), size=1.5, seed=k)
        else:
            body = beast(folder, name, 'givre', (0.78, 0.90, 0.97), (1, 1, 1), (0.40, 0.62, 0.78), SNOW, 0.7, BLUE * 0.7, size=1.5, seed=k)
        b.merge(body, (0, 1.14, 0.1))
        for s in (-1, 1):                                                                                          # l'arc de côtes
            p = rib(b, [(s * 2.3, -0.6, -1.5), (s * 2.95, 2.0, -1.65), (s * 2.35, 4.7, -1.6), (s * 0.55, 6.2, -1.3), (-s * 0.35, 6.35, -1.1)], 0.29, rng, 18)
            for t in rng.integers(9, 16, 5):
                icicle(b, p[t] - UP * 0.16, rng.uniform(0.4, 1.3), 0.07, rng)
        for t in range(6):
            a = t * 1.05 + 0.3
            burst(b, 'glace', (np.sin(a) * 1.75, 0.0, np.cos(a) * 1.75), rng.uniform(0.5, 1.1), rng, 4, ICE, unit(polar(1, a) * 0.6 + UP), 0.7)
        if on:
            b.halos += [[0, 2.8, 0.6, GLOW, 4.2], [0, 1.2, 1.2, GLOW, 2.4]]
            b.lights.append([0, 3.0, 3.0, '78ccff', 13.0, 3.2])
            b.pools.append([0, 1.0, 1.5, GLOW, 6.0, 0.40])
        M.put(b, q[0], q[1], yaw, y=g(*q), name='gardien_%s' % name)
        m = np.radians(yaw)
        fwd = np.array((np.sin(m), np.cos(m)))
        start = q + fwd * 1.9                                                                                    # la fente qui court jusqu'à la gueule
        crack = Bag()
        way = foot[k] - start
        side = np.array((-way[1], way[0])) / np.linalg.norm(way)
        q = [start + way * t + side * rng.uniform(-0.5, 0.5) * (0 < t < 1) for t in np.linspace(0, 1, 7)]
        if M.game:                                                                                                # la fente éteinte, et la lueur à part
            crackle(crack, q, M.court_y + 0.152, 0.12, 'givre', (0.86, 0.95, 1.0), np.random.default_rng(850 + k), 0.55)
            M.objects['fente_%s' % name], crack = crack, Bag()
            M.objects['feu_%s' % name] = crack
            rng = np.random.default_rng(850 + k)                                                                    # le même tracé
        q = crackle(crack, q, M.court_y + (0.165 if M.game else 0.155), 0.26 if on else 0.12, 'cristal' if on else 'givre', (0.72, 0.95, 1.0) if on else (0.86, 0.95, 1.0), rng, 0.55)
        if on:                                                                                                    # allumée : des cristaux y poussent
            for i, p in enumerate(q):
                burst(crack, 'cristal', (p[0], M.court_y + 0.05, p[1]), rng.uniform(0.20, 0.62), rng, 4, (0.66, 0.93, 1.0), unit(UP + rng.normal(0, 0.25, 3)), 0.9)
                if i % 4 == 1:
                    crack.halos.append([p[0], M.court_y + 0.5, p[1], GLOW, 1.7])
                    crack.pools.append([p[0], M.court_y + 0.4, p[1], GLOW, 3.0, 0.34])
        M.objects.setdefault('fente_%s' % name, crack)


def stele(M, rng, g, folder):
    """L'omoplate gravée : le dragon enroulé, et trois vertèbres où trois bêtes disent l'ordre."""
    x, z = M.stele
    y = g(x, z)
    yaw = float(np.degrees(np.arctan2(M.court[0] - x, M.court[1] - z)))
    b = Bag()
    big = 2.95
    b.merge(bone(folder, 'omoplate', snow=SNOW, share=0.6, tile=0.6), (0, 0.1, 0), scale=big)
    v, tri, nv, _, _ = load(folder, 'omoplate')
    tri = tri[nv[tri].mean(1)[:, 2] > 0.15]
    A, B, C = (v[tri[:, e]] for e in range(3))
    def f(px, py):                                                                                                    # le devant de l'os au point (px, py)
        q = np.array((px / big, (py - 0.1) / big))
        u, w, e = B[:, :2] - A[:, :2], C[:, :2] - A[:, :2], q - A[:, :2]
        det = u[:, 0] * w[:, 1] - u[:, 1] * w[:, 0]
        det = np.where(np.abs(det) < 1e-9, 1e-9, det)
        s1, s2 = (e[:, 0] * w[:, 1] - e[:, 1] * w[:, 0]) / det, (u[:, 0] * e[:, 1] - u[:, 1] * e[:, 0]) / det
        hit = (s1 > -0.02) & (s2 > -0.02) & (s1 + s2 < 1.02)
        z = (A[:, 2] + s1 * (B[:, 2] - A[:, 2]) + s2 * (C[:, 2] - A[:, 2]))[hit]
        return np.array((px, py, (z.max() if len(z) else 0.05) * big + 0.035))
    n = np.array((0, 0, 1.0))
    body = spiral(2.1, 70, 0.10) * (1.22, 1.30) + (-0.18, 3.95)
    ribbon(b, 'cristal', [f(*q) for q in body], n, np.interp(np.arange(70), (0, 10, 58, 69), (0.10, 0.18, 0.18, 0.03)), BLUE)
    for i in range(14, 66, 5):                                                                                       # les écailles du dos
        d = unit(body[i + 1] - body[i - 1])
        o = np.array((-d[1], d[0]))
        o = o * (-1 if (body[i] - (-0.18, 3.95)) @ o < 0 else 1)
        ribbon(b, 'cristal', [f(*(body[i] + o * 0.08)), f(*(body[i] + o * 0.28 - d * 0.10))], n, (0.11, 0.02), BLUE * 0.9)
    for s in (-1, 1):
        for i in range(4):
            q = np.array((s * (0.46 + 0.17 * i) - 0.06, 1.55 + 0.42 * i))
            for stroke in rune(rng):
                ribbon(b, 'cristal', [f(*(q + np.array(p) * 0.34)) for p in stroke], n, 0.042, BLUE * 0.85)
    drum = bone(folder, 'vertebre', snow=SNOW, share=0.35, tile=0.5)
    up = np.stack([np.array((1.0, 0, 0)), np.array((0, 0, -1.0)), np.array((0, 1.0, 0))], 1)                               # la vertèbre debout, son épine vers l'arrière
    for q, name in enumerate(('corbeau', 'renard', 'loup')):
        px = (q - 1) * 1.72
        pz = 1.75 - 0.25 * (q == 1)
        b.merge(drum, (px, 0.34, pz), scale=1.12, matrix=up)
        boulder(b, (px, 1.10, pz - 0.02), (1.06, 0.26, 1.02), q, 2, 'neige', SNOW, cuts=2, rough=0.04, soft=1.0)                 # un coussin de neige comble le creux de l'os
        M.sign(b, q, name, beast(folder, name + '_petit', 'givre', (0.82, 0.93, 0.99), (1, 1, 1), (0.40, 0.62, 0.78), None, 0, BLUE * 0.8, size=0.46, seed=q), (px, 1.20, pz), x, y, z, yaw)
        for t in range(q + 1):
            c = np.array((px + (t - q / 2) * 0.24, 0.34, pz + 0.38))
            ring = np.array([c + (np.sin(e) * 0.085, np.cos(e) * 0.085, 0) for e in np.arange(8) * np.pi / 4])
            b.boxed('lueur', np.vstack([ring, [c + (0, 0, 0.06)]]), np.stack([np.arange(8), np.full(8, 8), (np.arange(8) + 1) % 8], 1), (0.45, 0.82, 1.0), 0, rng)
    for t in range(9):
        a = t * 0.72
        burst(b, 'glace', (np.sin(a) * 1.5, -0.1, -0.35 + np.cos(a) * 0.9), rng.uniform(0.4, 1.0), rng, 4, ICE, unit(polar(1, a) * 0.5 + UP), 0.7)
    b.halos.append([0, 4.0, 0.9, GLOW, 2.6])
    M.put(b, x, z, yaw, y=y, name='stele')
    d = unit((M.court[0] - x, 0, M.court[1] - z))
    M.lights.append([x + d[0] * 3.0, y + 3.0, z + d[2] * 3.0, '78ccff', 8.5, 2.0])
    drifts = Bag()                                                                                                      # la neige gagne le pied de la montagne
    for k in range(90):
        a, r = np.radians(rng.uniform(-170, 95)), rng.uniform(16.5, 34)
        q = M.court + np.array((np.sin(a), np.cos(a))) * r
        s, ac = M.locate(*q)
        gx, gz = (float(M.ground(q[0] + 2, q[1]) - M.ground(q[0] - 2, q[1])) / 4, float(M.ground(q[0], q[1] + 2) - M.ground(q[0], q[1] - 2)) / 4)
        if (s >= 0 and abs(ac) < 13) or np.hypot(gx, gz) > 0.5:
            continue
        w = rng.uniform(4.5, 9.5)
        n = unit((-gx, 1, -gz))                                                                                          # la congère se couche sur la pente
        x = unit(np.cross(n, (0, 0, 1.0)))
        high = rng.uniform(0.7, 1.5) * (0.6 if M.game else 1.0)                                                            # dans le jeu, on y marche
        boulder(drifts, (q[0], float(M.ground(*q)) - 0.10, q[1]), (w, high, w * rng.uniform(0.6, 0.9)), k, 2, 'neige', SNOW, np.stack([x, n, np.cross(x, n)], 1) @ turn(rng.uniform(0, 360)), cuts=2, rough=0.05, soft=1.0)
    M.objects['congeres'] = drifts


def summit(M, rng, g, folder):
    top = M.top
    gap = np.radians(178)
    crown = [Bag() for _ in range(6)]
    for k in range(52):                                                                                          # couronne de lames de glace, couchées par le vent
        q = 9 + 342 * (k + rng.uniform(-0.25, 0.25)) / 51
        phi = gap + np.radians(q)
        d = polar(1, phi)
        big = (0.35 + 0.65 * np.sin(np.radians(q) / 2) ** 0.8) * rng.uniform(0.55, 1.15)                              # plus haute du côté opposé au sentier
        r = 25.4 + rng.uniform(-0.4, 1.3)
        b = crown[int(q // 60)]
        burst(b, 'glace', polar(r, phi, top - 1.2), 16.5 * big, rng, 6 if big > 0.5 else 5, ICE * rng.uniform(0.85, 1.05), unit(d * rng.uniform(0.25, 0.70) + UP + polar(1, phi + 1.57) * rng.uniform(0.10, 0.42)), 0.46, thin=0.078)
        if k % 3 == 0:
            b.halos.append([*polar(r, phi, top + 2.0), GLOW, 3.6])
            b.pools.append([*polar(22.4, phi, top + 0.6), GLOW, 4.6, 0.26])
        if k % 8 == 4:
            M.lights.append([*polar(21.8, phi, top + 2.6), '78ccff', 13.0, 2.2])
    for k, b in enumerate(crown):
        M.objects['couronne_%d' % k] = b
    tail = Bag()                                                                                                  # la queue suit le bord, puis s'enroule autour du nid
    small = bone(folder, 'vertebre_petit', snow=SNOW, share=0.9)
    t = np.linspace(0, 1, 2400)
    phi = gap - np.radians(8) - t * np.radians(470)
    r = np.interp(t, (0, 0.05, 0.42, 0.62, 0.80, 1), (24.6, 22.4, 21.6, 14.5, 8.2, 6.4))
    P = np.stack([np.sin(phi) * r, np.full(len(t), top + 0.25), np.cos(phi) * r], 1)
    size = np.interp(t, (0, 1), (0.80, 0.34))
    if M.game:                                                                                                    # prise dans la neige : le dragon et les joueurs passent dessus
        P[:, 1] = top + 0.40 - (max(v[:, 1].max() for parts in small.mats.values() for v, *_ in parts) - 0.22) * size
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    at = 0.0
    while at < L[-1]:
        i = min(int(np.searchsorted(L, at)), len(t) - 1)
        d = unit(P[max(i - 12, 0)] - P[min(i + 12, len(t) - 1)])
        x = unit(np.cross(UP, d))
        if not (0.16 < t[i] < 0.20 or 0.33 < t[i] < 0.37 or 0.50 < t[i] < 0.56 or 0.665 < t[i] < 0.70):               # des passages
            tail.merge(small, P[i] - UP * 0.22 * size[i] + rng.normal(0, 0.02, 3), scale=size[i], matrix=np.stack([x, UP, d], 1) @ turn(0, 0, rng.uniform(-9, 9)))
        at += size[i] * 0.98
    M.objects['queue'] = tail
    ice = Bag()
    for k, q in enumerate(M.rocks):                                                                                 # six séracs où s'abriter
        y0 = g(*q)
        a = np.arctan2(q[0], q[1])
        for e, (w, h, o) in enumerate(((3.0, 4.6, 0), (2.2, 3.2, 1.35), (1.9, 2.2, -1.4))):
            c = np.array((q[0], y0, q[1])) + polar(1, a + 1.57) * o + polar(1, a) * rng.uniform(-0.5, 0.5)
            boulder(ice, c + UP * h * 0.36, (w, h * 1.25, w * 0.85), 60 + 7 * k + e, 2, 'glace', ICE * rng.uniform(0.88, 1.05), turn(np.degrees(a) + rng.uniform(-20, 20), rng.uniform(-8, 8), rng.uniform(-8, 8)), cuts=10, rough=0.05, soft=0.22, top=None)
            boulder(ice, c + UP * h * 0.90, (w * 0.80, 0.55, w * 0.70), 90 + 7 * k + e, 2, 'neige', SNOW, soft=0.9, cuts=3, rough=0.05)
        ice.halos.append([*(np.array((q[0], y0 + 1.6, q[1])) - polar(1, a) * 1.6), GLOW, 2.6])
    M.objects['seracs'] = ice
    nest(M, rng, top, folder)


def nest(M, rng, top, folder):
    """Le nid : des côtes plantées en couronne, un lit de neige et d'os, l'œuf bleu."""
    b = Bag()
    for k in range(15):
        a = k * 2 * np.pi / 15 + rng.uniform(-0.07, 0.07)
        if k == 3 or M.arrival(a, 0.26):
            continue
        h = rng.uniform(4.2, 5.6)
        out, side = polar(1, a), polar(1, a + np.pi / 2)
        broken = k % 5 == 1
        q = [out * 4.1 - UP * 0.7, out * 4.95 + UP * h * 0.32 + side * 0.15, out * 4.35 + UP * h * 0.74 + side * 0.3, out * 2.75 + UP * h * 1.02 + side * 0.4]
        p = rib(b, q[:3] if broken else q, rng.uniform(0.23, 0.31), rng, 16, broken)
        for t in rng.integers(10, 15, 2 if not broken else 0):
            icicle(b, p[t] - UP * 0.12, rng.uniform(0.4, 1.1), 0.06, rng)
    for k in range(22):                                                                                                # os épars et entrelacés au pied des côtes
        a = k * 2.39996
        r = rng.uniform(3.5, 4.9)
        long = rng.uniform(0.5, 0.95)
        if M.arrival(a, 0.20 + 0.4 * long):
            continue
        shaft(b, [polar(r, a - long * 0.4, rng.uniform(0.1, 0.5)), polar(r + 0.1, a, rng.uniform(0.3, 0.8)), polar(r, a + long * 0.4, rng.uniform(0.15, 0.7))], rng.uniform(0.10, 0.19), rng, 8, 6)
    for k in range(18):
        a, r = k * 2.4, 0.62 * np.sqrt(k)
        boulder(b, polar(r, a, 0.12 + 0.05 * r), rng.uniform(0.8, 1.3, 3) * (1, 0.45, 1), k, 1, 'neige', SNOW, soft=0.9, cuts=3)
    for k in range(9):
        a = k * 0.71 + 0.2
        if M.arrival(a, 0.36):
            continue
        shield(b, polar(5.3 + rng.uniform(-0.1, 0.3), a, 0.55), unit(polar(1, a) + UP * rng.uniform(0.3, 0.8)), rng.uniform(0.62, 0.78), rng, (((0.20, 0.36, 0.50), (0.86, 0.86, 0.80)), ((0.56, 0.18, 0.15), (0.86, 0.82, 0.72)), ((0.24, 0.26, 0.30), (0.62, 0.70, 0.76)))[k % 3], (4, 8, 6)[k % 3])
    for k in range(12):
        a = k * 0.53 + 0.4
        if M.arrival(a, 0.36):
            continue
        blade(b, polar(rng.uniform(4.9, 6.6), a, -0.2), unit(UP * 2.2 + polar(1, a) * rng.uniform(-0.3, 0.9) + polar(1, a + 1.57) * rng.uniform(-0.6, 0.6)), rng.uniform(1.6, 2.1), rng)
    settle(M, b, lambda bag: egg(bag, (0, 0.25, 0), 3.5, (0.42, 0.80, 1.0), rng, (0.80, 0.90, 0.98), 'givre', open_=0.20), top,
        [0, 2.3, 0, GLOW, 5.6], [0, 5.0, 0, '78ccff', 17.0, 3.6], [0, 0.5, 0, GLOW, 10.0, 0.36])


def frozen(M, cliffs, rng):
    """Cascades gelées au-dessus du sentier, et langues de glace qui débordent du sommet."""
    for k, (s, wide, back) in enumerate(((120.0, 6.0, -17.0), (62.0, 6.5, -14.5), (106.0, 4.0, -17.0), (40.0, 5.0, -13.0))):
        b = Bag()
        cascade(b, cliffs.surface, M.path(s, back), M.out(s), wide, -back - 6.4, rng, lobes=6, thick=0.8)
        M.objects['chute_%d' % k] = b
        if k < 2:
            p = M.path(s, -4.0)
            M.lights.append([p[0], float(M.path_y(s)) + 3.5, p[1], '78ccff', 13.0, 2.0])
    for k, (deg, wide, r0, reach) in enumerate(((44.0, 7.0, 24.6, 16.0), (-62.0, 6.0, 24.6, 17.0))):
        b = Bag()
        a = np.radians(deg)
        d = np.array((np.sin(a), np.cos(a)))
        cascade(b, cliffs.surface, d * r0, d, wide, reach, rng, lobes=7, thick=1.0)
        M.objects['langue_%d' % k] = b


def mountain(survey, folder, M=None):
    M = M or Mountain(survey, 'montagne-2')
    M.prepare(DUG)
    g = lambda x, z: float(M.floor(x, z))
    rng = np.random.default_rng(472)
    cliffs = Cliffs(M, 5.4, 2, uneven=0.62, follow=(0.08, 0.45))

    def ice(c, top, rng):
        """Le glacier : une langue bleue qui descend du sommet jusque derrière l'étang, et des séracs semés dans la roche."""
        deg = np.degrees(np.arctan2(c[0], c[1]))
        mid = np.interp(top, (54, 80, 110, 140), (4, 10, 14, 6))
        half = np.interp(top, (54, 80, 110, 140), (17, 13, 14, 26))
        w = 5.0 * wave(np.array([[c[0], top, c[1]]]), 14.0, 77)[0]
        if abs(deg - mid) + w < half or rng.random() < 0.08:
            return 'glace', ICE * rng.uniform(0.80, 1.06)
        return None
    cliffs.build(lambda k: M.objects.setdefault('falaise_%d' % k, Bag()), base=ROCK, snow=(42.0, 84.0), tile=1.4, thick=0.62, other=ice, moss=False, kerbs=True)
    trail(M, rng)
    stand(M, ancestor(M, folder), 6200)
    carcass(M, np.random.default_rng(81), folder)
    wing(M, cliffs, np.random.default_rng(82))
    gate(M, np.random.default_rng(83), g, folder)
    court(M, np.random.default_rng(84), g)
    guardians(M, np.random.default_rng(85), g, folder)
    stele(M, np.random.default_rng(86), g, folder)
    summit(M, np.random.default_rng(87), g, folder)
    frozen(M, cliffs, np.random.default_rng(88))
    wild(M, np.random.default_rng(73), g)
    for part in M.objects['eboulis'].mats.values():                                                                       # ici, les rochers sont enneigés
        for q in part:
            q[3][:] = mix(q[3], SNOW, (0.9 * step(0.25, 0.6, q[4][:, 1]))[:, None])
    at = lambda s, a, up: (float(M.path(s, a)[0]), float(M.path_y(s)) + up, float(M.path(s, a)[1]))
    M.view('haut', (-50, 98, 98), (-8, 108, 14), 74, hour=8.3, cloud=0.25)
    M.view('placette', (-1.5, 70.5, 99.0), (-2.2, 57.5, 72), 62, hour=8.3, cloud=0.25)
    M.view('porte', (2.6, 56.0, 78.8), (-12, 62.6, 71.8), 68, hour=8.3, cloud=0.25)
    M.view('gardiens', (-4.5, 55.9, 78.0), (6.4, 57.2, 76.4), 60, hour=14.5, cloud=0.25)
    M.view('stele', (-6.2, 55.9, 76.2), (-8.0, 57.1, 84.6), 58, hour=13.0, cloud=0.25)
    M.view('aile', (-46, 118, 62), (-12, 128, 26), 66, hour=7.4, cloud=0.25)
    M.view('montee', at(116, 2.5, 1.9), at(101, -0.3, 7.6), 74, hour=9.0, cloud=0.25)
    M.view('montee2', at(30, 2.2, 2.2), at(62, 1.5, 1.0), 66, hour=9.0, cloud=0.25)
    M.view('sommet', (11.4, 153.9, 6.6), (-3.0, 153.6, -4.0), 62, hour=8.3, cloud=0.25)
    M.view('nuit', (-50, 98, 98), (-8, 108, 14), 74, hour=22.5, night=1.0)
    M.view('nuit2', (-1.5, 70.5, 99.0), (-2.2, 57.5, 72), 62, hour=22.5, night=1.0)
    M.view('nuit3', (11.4, 153.9, 6.6), (-3.0, 153.6, -4.0), 62, hour=22.5, night=1.0)
    M.view('nuit4', (2.6, 56.0, 78.8), (-12, 62.6, 71.8), 68, hour=22.5, night=1.0)
    M.view('profil', (-50, 84, 112), (-11, 94, 30), 70, hour=10.0, cloud=0.25)
    M.view('profil2', (-50, 84, 112), (-11, 94, 30), 70, hour=22.5, night=1.0)
    M.view('coeur', at(116, 2.5, 1.9), at(101, -0.3, 7.6), 74, hour=22.5, night=1.0)
    M.view('abri', at(33.0, 0.5, 1.8), at(26.0, 2.6, 2.6), 66, hour=9.0, cloud=0.25)
    M.view('abri2', at(74.0, -0.5, 1.9), at(64.0, -2.4, 2.8), 70, hour=9.0, cloud=0.25)
    M.view('abri3', at(74.0, -0.5, 1.9), at(64.0, -2.4, 2.8), 70, hour=22.5, night=1.0)
    M.view('abri4', at(105.0, 0.5, 2.0), at(92.0, 0.5, 3.4), 72, hour=9.0, cloud=0.25)
    M.host('mist_dragon')
    M.person('militia', -7.5, 77.0, 234, 1)
    M.person('militia', *map(float, M.path(108.0, 1.2)), float(np.degrees(np.arctan2(*-np.asarray(M.down(108.0))))), 4, y=float(M.path_y(108.0)) + 0.05)
    return M


if __name__ == '__main__':
    M = mountain(sys.argv[1], sys.argv[4])
    fine = [k for k in M.objects if k.startswith(('etang', 'eboulis', 'souffle', 'gardien', 'stele', 'fente', 'coeur'))]
    high = [k for k in M.objects if k in ('seracs', 'queue', 'nid')]
    M.shade(cell=0.6, strength=0.55, only=[k for k in M.objects if k not in fine + high])
    M.shade(cell=0.2, strength=0.62, only=fine)
    M.shade(cell=0.2, strength=0.62, only=high)
    M.write(sys.argv[3], sys.argv[2], dict(dragon=True, radius=100, spare=[[-50, 112, 38]]))
