"""Pierres taillées de la montagne (lieu 47) : marches, dalles, mégalithes, runes inventées, vasques de feu et chaînes."""
import numpy as np

from chantier import TILE, UP, Bag, block, boulder, lathe, lengths, mix, spline, step, tints, tube, turn, unit
from roche import SNOW

EMBER = np.array((1.0, 0.50, 0.18))                    # braise, dans les gravures
BRONZE = np.array((0.74, 0.56, 0.36))
FIRE = 'ff9440'


def slabs(bag, polys, top, deep, tint, rng, mat='roc', bevel=0.045, gap=0.015, tilt=0.008, soft=0.3, foot=0.55, under=False):
    """Pierres posées à plat, toutes d'un coup. polys (n, k, 2) : contours convexes (x, z) ; top, deep : hauteur du dessus et épaisseur ; under : dessous visible."""
    p = np.array(polys, float)
    n, k = p.shape[:2]
    if not n:
        return bag
    top, deep, bevel = (np.broadcast_to(np.asarray(q, float), n)[:, None] for q in (top, deep, bevel))
    x, z = p[..., 0], p[..., 1]
    turned = (x * np.roll(z, -1, 1) - np.roll(x, -1, 1) * z).sum(1) < 0
    p[turned] = p[turned][:, ::-1]
    e1, e2 = unit(p - np.roll(p, 1, 1)), unit(np.roll(p, -1, 1) - p)
    n1, n2 = np.stack([-e1[..., 1], e1[..., 0]], -1), np.stack([-e2[..., 1], e2[..., 0]], -1)
    inset = (n1 + n2) / np.maximum(1 + (n1 * n2).sum(-1, keepdims=True), 0.3)
    lean = rng.normal(0, tilt, (n, 2))
    level = lambda q: top + ((q - p.mean(1, keepdims=True)) * lean[:, None]).sum(-1)
    edge, cap = p + inset * gap, p + inset * (gap + bevel[..., None])
    rows = ((edge, level(edge) - deep, foot), (edge, level(edge) - bevel, 0.90), (cap, level(cap), 1.0))
    v = np.concatenate([np.stack([q[..., 0], y, q[..., 1]], -1) for q, y, _ in rows], 1).reshape(-1, 3)
    j = np.arange(k)
    m = (j + 1) % k
    f = np.concatenate([np.concatenate([np.stack([o + j, o + k + j, o + m], 1), np.stack([o + m, o + k + j, o + k + m], 1)]) for o in (0, k)]
                       + [np.array([(2 * k, 2 * k + q + 1, 2 * k + q) for q in range(1, k - 1)])] + ([np.array([(0, q, q + 1) for q in range(1, k - 1)])] if under else []))
    f = (f[None] + (np.arange(n) * 3 * k)[:, None, None]).reshape(-1, 3)
    tint = np.broadcast_to(np.asarray(tint, float), (n, 3))
    c = np.repeat(tint, 3 * k, 0) * np.tile(np.repeat([q[2] for q in rows], k), n)[:, None]
    return bag.boxed(mat, v, f, np.clip(c, 0, 1), soft, rng)


def wedges(radii, counts, rng=None, center=(0, 0), start=0.0, span=2 * np.pi):
    """Anneaux de voussoirs : contours (n, 6, 2) et numéro d'anneau."""
    out, which = [], []
    for k, (r0, r1, n) in enumerate(zip(radii[:-1], radii[1:], counts)):
        off = start if rng is None else start + rng.uniform(0, span / n)
        a = off + np.arange(n) * span / n
        t = np.stack([a, a + span / n / 2, a + span / n], 1)
        ring = lambda r, q: np.stack([center[0] + np.sin(q) * r, center[1] + np.cos(q) * r], -1)
        out.append(np.concatenate([ring(r0, t), ring(r1, t[:, ::-1])], 1)), which.append(np.full(n, k))
    return np.concatenate(out), np.concatenate(which)


def ribbon(bag, mat, p, normal, wide, tint):
    """Filet posé sur une face ; normal : où elle regarde (un vecteur, ou un par point)."""
    p = np.asarray(p, float)
    N = np.broadcast_to(np.asarray(normal, float), p.shape)
    d = unit(np.gradient(p, axis=0))
    side = unit(np.cross(d, N)) * (np.asarray(wide, float) / 2 * np.ones(len(p)))[:, None]
    v = np.stack([p - side, p + side], 1).reshape(-1, 3)
    o = np.arange(len(p) - 1) * 2
    f = np.concatenate([np.stack([o, o + 1, o + 2], 1), np.stack([o + 1, o + 3, o + 2], 1)])
    if np.cross(v[f[0, 1]] - v[f[0, 0]], v[f[0, 2]] - v[f[0, 0]]) @ N[0] < 0:
        f = f[:, ::-1]
    s = lengths(p)
    return bag.add(mat, v, f, np.stack([np.repeat(s, 2), np.tile((0, 1.0), len(p)) * np.max(wide)], 1) / TILE[mat][0], np.clip(tint, 0, 1), np.repeat(N, 2, 0))


def rune(rng):
    """Une lettre inventée : une hampe, des traits d'un seul côté. Traits dans une case de 0,7 de large sur 1 de haut."""
    s = 1 if rng.random() < 0.5 else -1
    out = [[(0, 0), (0, 1)]]
    kind = rng.integers(5)
    if kind < 2:
        for h in ((0.95, 0.62) if kind else (0.80,)):
            d = -0.24 if rng.random() < 0.6 else 0.20
            out.append([(0, h), (s * 0.34, h + d)])
    elif kind == 2:
        out.append([(0, 0.92), (s * 0.32, 0.70), (0, 0.48)])
    elif kind == 3:
        out += [[(s * 0.32, 0.10), (s * 0.32, 0.72)], [(0, 0.86), (s * 0.32, 0.58)]]
    else:
        out += [[(0, 0.55), (s * 0.32, 0.80)], [(s * 0.20, 0.14), (s * 0.20, 0.30)]]
    return [[(x - s * 0.15, y) for x, y in q] for q in out]


def runes(bag, place, normal, count, high, rng, tone=EMBER, wide=0.11, gap=0.95, mat='cristal'):
    """Une ligne de runes centrée : place(u, v) -> point (u : le long, v : vers le haut)."""
    for k in range(count):
        u0 = (k - (count - 1) / 2) * high * gap
        for q in rune(rng):
            ribbon(bag, mat, np.array([place(u0 + x * high, y * high) for x, y in q]), normal, wide * high, np.asarray(tone) * rng.uniform(0.75, 1.05))
    return bag


def spiral(turns=2.0, n=30, start=0.06):
    """Spirale dans le plan (u, v), rayon 1."""
    a = np.linspace(0, 2 * np.pi * turns, n)
    k = np.linspace(start, 1, n)
    return np.stack([np.sin(a) * k, np.cos(a) * k], 1)


def bowl(bag, at, r, rng, lit=True, reach=0.0, force=2.6, pool=None, lift=None):
    """Vasque de fer pleine de braises (at : son pied). reach : portée de sa lampe (0 : lueurs seulement) ; lift : dallage au-dessus du terrain."""
    b = Bag()
    lathe(b, 'acier', [(0.0, 0.0), (0.34, 0.02), (0.60, 0.12), (0.92, 0.40), (1.02, 0.60), (1.06, 0.64), (0.96, 0.68), (0.80, 0.44), (0.0, 0.36)], 12, tint=BRONZE)
    tube(b, 'acier', [(np.sin(a) * 0.985, 0.51, np.cos(a) * 0.985) for a in np.linspace(0, 2 * np.pi, 17)], 0.035, 5, tint=BRONZE * 1.2, caps=False)
    for k in range(4):                                                                          # quatre cornes de fer
        a = k * np.pi / 2 + 0.6
        d = np.array((np.sin(a), 0, np.cos(a)))
        tube(b, 'acier', [d * 0.90 + UP * 0.42, d * 1.16 + UP * 0.62, d * 1.12 + UP * 0.98], (0.07, 0.06, 0.01), 5, 6, tint=BRONZE)
    for k in range(9):
        a, q = k * 2.4, 0.22 * np.sqrt(k)
        boulder(b, (np.sin(a) * q, 0.52 - 0.18 * q, np.cos(a) * q), rng.uniform(0.26, 0.40, 3), int(rng.integers(999)), 0, 'lueur' if lit and k % 2 else 'roc', tint=(1.0, 0.36, 0.10) if lit and k % 2 else 0.30)
    for k in range(5):
        a = k * 1.3 + 0.4
        d = np.array((np.sin(a), 0, np.cos(a)))
        tube(b, 'bois', [d * 0.70 + UP * 0.50, d * 0.05 + UP * rng.uniform(0.85, 1.05)], 0.075, 5, tint=0.26, rng=rng)
    out = Bag().merge(b, scale=r)
    if lit:
        out.flames.append([0, 0.50 * r, 0, 3.1 * r])
        out.halos.append([0, 1.45 * r, 0, FIRE, 4.4 * r])
        if reach:
            out.lights.append([0, 2.4 * r, 0, 'ff8c3a', reach, force])
        out.pools.append([0, 0.6 * r, 0, FIRE, pool or 7.5 * r, 0.32] + ([lift] if lift is not None else []))
    return bag.merge(out, at)


def chain(bag, a, b, sag, link=0.9, wire=0.12, tint=0.42, sides=5):
    """Chaîne de gros maillons entre deux points ; sag : le creux, en mètres."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    t = np.linspace(0, 1, 80)
    p = a + (b - a) * t[:, None] - UP * (4 * sag * t * (1 - t))[:, None]
    s = lengths(p)
    n = max(2, int(s[-1] / (link * 0.72)))
    k = np.linspace(0, s[-1], n)
    c = np.stack([np.interp(k, s, p[:, q]) for q in range(3)], 1)
    d = unit(np.gradient(c, axis=0))
    q = np.linspace(0, 2 * np.pi, 11)
    loop = np.stack([np.cos(q) * link * 0.27, np.sin(q) * link * 0.33 + np.sign(np.sin(q)) * link * 0.15, 0 * q], 1)
    one = tube(Bag(), 'fer', loop, wire, sides, tint=tint, caps=False)
    for i in range(n):
        x = unit(np.cross(d[i], UP if abs(d[i][1]) < 0.95 else (1.0, 0, 0)))
        z = np.cross(x, d[i])
        if i % 2:
            x, z = z, -x
        bag.merge(one, c[i], matrix=np.stack([x, d[i], z], 1))
    return bag


def menhir(bag, at, size, yaw, rng, tint=(0.88, 0.87, 0.86), lean=(0, 0), snow=0.0, rough=0.10, cut=0.0, mat='roc'):
    """Pierre dressée (at : milieu de son pied, au sol) : size = largeur, hauteur, épaisseur ; plus étroite en haut ; cut : sommet en biais."""
    w, h, t = size
    deep = min(1.6, 0.3 * h + 0.4)
    rows = 4
    y = np.linspace(-deep, h, rows + 1)
    k = np.interp(y, (-deep, 0, h), (1.04, 1.0, 0.80))
    base = np.array(((-1, -0.62), (-0.70, -1), (0.70, -1), (1, -0.62), (1, 0.62), (0.70, 1), (-0.70, 1), (-1, 0.62)))
    n = len(base)
    ring = np.stack([base[:, 0] * w / 2, base[:, 1] * t / 2], 1)
    V = np.stack([np.stack([ring[:, 0] * k[i], np.full(n, y[i]), ring[:, 1] * k[i]], 1) for i in range(rows + 1)])
    V = V + rng.uniform(-rough, rough, V.shape) * (1, 0.6, 1) * min(w, t) * 0.5
    V[-1, :, 1] = h + V[-1, :, 0] / w * cut * 2 + rng.uniform(-rough, rough, n) * 0.5
    top = V[-1] * (0.72, 1, 0.72) + UP * 0.10 * min(w, t)
    v = np.vstack([V.reshape(-1, 3), top, [top.mean(0) + UP * 0.03]])
    j = np.arange(n)
    m = (j + 1) % n
    f = np.vstack([np.concatenate([np.stack([q * n + j, (q + 1) * n + j, q * n + m], 1), np.stack([q * n + m, (q + 1) * n + j, (q + 1) * n + m], 1)]) for q in range(rows + 1)]
                  + [np.stack([(rows + 1) * n + j, np.full(n, (rows + 2) * n), (rows + 1) * n + m], 1)])
    out = (np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]) * (v[f].mean(1) * (1, 0, 1)))[: 2 * n * rows].sum()
    if out < 0:
        f = f[:, ::-1]
    c = tints(rng, tint, 0.06, 0.012) * (0.80 + 0.22 * step(-0.3, 1.6, v[:, 1]))[:, None]
    b = Bag().boxed(mat, v, f, np.clip(c, 0, 1), 0.35, rng)
    if snow:
        q = top * (1.12, 1, 1.12)
        mid = q.mean(0)
        S = np.vstack([q - UP * 0.10, q * (1.06, 1, 1.06) + UP * snow * 0.45, mid + (q - mid) * 0.6 + UP * snow, [mid + UP * snow * 1.15]])
        F = np.vstack([np.concatenate([np.stack([o + j, o + n + j, o + m], 1), np.stack([o + m, o + n + j, o + n + m], 1)]) for o in (0, n)] + [np.stack([2 * n + j, np.full(n, 3 * n), 2 * n + m], 1)])
        if np.cross(S[F[-1, 1]] - S[F[-1, 0]], S[F[-1, 2]] - S[F[-1, 0]])[1] < 0:
            F = F[:, ::-1]
        b.add('neige', S, F, S[:, [0, 2]] / TILE['neige'][0], SNOW, smooth=True)
    return bag.merge(b, at, yaw, *lean)


def beam_stone(bag, a, b, wide, tall, rng, tint=(0.86, 0.85, 0.85), snow=0.0, rough=0.10):
    """Linteau : pierre longue de a à b (milieu de son dessous), un peu bombée et ébréchée."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    L = np.linalg.norm(d)
    d = d / L
    side = unit(np.cross(d, UP))
    up = np.cross(side, d)
    s = np.array((0, 0.10, 0.34, 0.66, 0.90, 1.0))
    base = np.array(((-1, 0.10), (-0.86, 0), (0.86, 0), (1, 0.10), (1, 0.80), (0.70, 1), (-0.70, 1), (-1, 0.80)))
    n = len(base)
    k = np.array((0.90, 1.0, 1.03, 1.03, 1.0, 0.90))
    V = np.stack([a + d * (L * t) + side * (base[:, :1] * wide / 2 * q) + up * ((base[:, 1:] - 0.5) * q + 0.5) * tall for t, q in zip(s, k)])
    V = V + rng.uniform(-rough, rough, V.shape) * 0.5 * min(wide, tall)
    v = np.vstack([V.reshape(-1, 3), [V[0].mean(0)], [V[-1].mean(0)]])
    j = np.arange(n)
    m = (j + 1) % n
    r = len(s)
    f = np.vstack([np.concatenate([np.stack([q * n + j, (q + 1) * n + j, q * n + m], 1), np.stack([q * n + m, (q + 1) * n + j, (q + 1) * n + m], 1)]) for q in range(r - 1)]
                  + [np.stack([np.full(n, r * n), j, m], 1), np.stack([np.full(n, r * n + 1), (r - 1) * n + m, (r - 1) * n + j], 1)])
    mid = v.mean(0)
    face = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    f = np.where((np.einsum('ij,ij->i', face, v[f].mean(1) - mid) < 0)[:, None], f[:, ::-1], f)
    bag.boxed('roc', v, f, tints(rng, tint, 0.05, 0.01), 0.35, rng)
    if snow:
        q = V[:, 4:8]                                                                          # les quatre points du dessus, d'un bout à l'autre
        S = np.stack([q[:, 0] - up * 0.05, q[:, 1] + up * snow * 0.8, q[:, 2] + up * snow * 0.9, q[:, 3] - up * 0.05], 1)
        S = np.concatenate([S[:1] - up * snow * 0.7 + d * 0.0, S, S[-1:] - up * snow * 0.7], 0)
        o = (np.arange(len(S) - 1)[:, None] * 4 + np.arange(3)).ravel()
        F = np.concatenate([np.stack([o, o + 1, o + 4], 1), np.stack([o + 1, o + 5, o + 4], 1)])
        w = S.reshape(-1, 3)
        if np.cross(w[F[4, 1]] - w[F[4, 0]], w[F[4, 2]] - w[F[4, 0]]) @ up < 0:
            F = F[:, ::-1]
        bag.add('neige', w, F, w[:, [0, 2]] / TILE['neige'][0], SNOW, smooth=True)
    return bag


def courses(bag, frame, front, half, top, bottom, rng, high=1.5, wide=2.4, deep=2.4, batter=0.35, tint=(0.80, 0.79, 0.80), floor=True, rugged=0.0):
    """Socle maçonné : rangs de gros blocs sur trois faces. frame(x, z) -> (x, z) du lieu ; front : distance de la face avant ; half : demi-largeur."""
    y = top
    row = 0
    while y > bottom:
        z1, h = front + batter * row, half + batter * row
        polys = []
        cut = lambda a, b: np.linspace(a, b, max(2, int(round((b - a) / (wide * rng.uniform(0.85, 1.15)))) + 1)) + 0.0
        x = cut(-h, h)
        x[1:-1] += rng.uniform(-0.25, 0.25, len(x) - 2)
        polys += [[(a, z1 - deep), (b, z1 - deep), (b, z1 + e), (a, z1 + e)] for a, b, e in zip(x[:-1], x[1:], rng.uniform(-rugged, rugged, len(x)))]
        z = cut(z1 - deep - 6.5, z1 - deep)
        for s in (-1, 1):
            polys += [[(s * h, a), (s * h, b), (s * (h - deep), b), (s * (h - deep), a)] for a, b in zip(z[:-1], z[1:])]
        if row == 0 and floor:
            polys += [[(a, c), (b, c), (b, d), (a, d)] for a, b in zip(*(lambda q: (q[:-1], q[1:]))(cut(-h + deep, h - deep))) for c, d in zip(z[:-1], z[1:])]
        P = np.array([[frame(*q) for q in poly] for poly in polys])
        slabs(bag, P, y + rng.uniform(-0.05, 0.05, len(P)), high + 0.25, tints(rng, tint, 0.09, 0.014, len(P)), rng, bevel=0.10, gap=0.02, tilt=0.006, foot=0.80)
        y -= high
        row += 1
    return bag
