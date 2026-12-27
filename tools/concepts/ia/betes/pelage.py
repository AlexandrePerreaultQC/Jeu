"""Le pelage des bêtes : des milliers de mèches couchées dans le sens du poil, qui se recouvrent
comme des tuiles. Les mêmes mèches servent à trois choses : gonfler la sculpture (Couche.relief),
peindre la texture (peindre) et planter de vraies mèches sur la silhouette (atelier.touffes).

Reperes : le sens et la longueur du poil, donnés par quelques lignes tracées sur la bête.
Couche : les mèches d'une taille ; toutes leurs cotes sont des parts de la longueur du poil.
"""
import math

import numpy as np
from numba import njit, prange

import opus_lib as L

F = np.float32


# --- Sens et longueur du poil ----------------------------------------------------

@njit(parallel=True, fastmath=True, cache=True)
def _guide(P, G, D, H, B):
    n = len(P)
    out, ln = np.empty((n, 3), np.float32), np.empty(n, np.float32)
    for q in prange(n):
        x = y = z = h = total = 0.0
        for g in range(len(G)):
            d = (P[q, 0] - G[g, 0]) ** 2 + (P[q, 1] - G[g, 1]) ** 2 + (P[q, 2] - G[g, 2]) ** 2
            w = d / (B[g] * B[g]) + 0.02
            w = 1.0 / (w * w)
            x += D[g, 0] * w
            y += D[g, 1] * w
            z += D[g, 2] * w
            h += H[g] * w
            total += w
        ln[q] = h / total
        r = math.sqrt(x * x + y * y + z * z) + 1e-9
        out[q, 0], out[q, 1], out[q, 2] = x / r, y / r, z / r
    return out, ln


class Reperes:
    """Lignes de sens du poil. ligne(points, longueurs) : le poil suit la ligne, du premier point
    au dernier ; both : aussi de l'autre côté ; reach : portée de la ligne."""

    def __init__(self):
        self.rows = []

    def ligne(self, points, longs, reach=0.10, n=9, both=True, lean=(0, 0, 0)):
        """lean : ajouté au sens (le poil des flancs retombe un peu)."""
        P = L.spline(points, n)
        D = L.unit(L.unit(np.gradient(P, axis=0)) + np.asarray(lean, float))
        for p, d, h in zip(P, D, L.spread(longs, n)):
            self.rows.append((*p, *d, h, reach))
            if both and (abs(p[0]) > 1e-4 or abs(d[0]) > 1e-4):
                self.rows.append((-p[0], p[1], p[2], -d[0], d[1], d[2], h, reach))
        return self

    def __call__(self, P, N=None):
        a = np.ascontiguousarray(np.array(self.rows, F))
        P = np.ascontiguousarray(np.asarray(P, F).reshape(-1, 3))
        d, h = _guide(P, a[:, :3].copy(), a[:, 3:6].copy(), a[:, 6].copy(), a[:, 7].copy())
        if N is not None:
            N = np.asarray(N, F)
            d = d - N * (d * N).sum(1, keepdims=True)
            d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
        return d, h


# --- Semis régulier sur une surface --------------------------------------------------

@njit(cache=True)
def _thin(C, r, lo, cell, dims):
    """Garde les points à plus de r les uns des autres (dans l'ordre reçu)."""
    n = len(C)
    head = np.full(dims[0] * dims[1] * dims[2], -1, np.int32)
    nxt = np.full(n, -1, np.int32)
    keep = np.zeros(n, np.bool_)
    for q in range(n):
        i, j, k = (int((C[q, 0] - lo[0]) / cell), int((C[q, 1] - lo[1]) / cell), int((C[q, 2] - lo[2]) / cell))
        m = int(r[q] / cell) + 1
        ok = True
        for a in range(max(i - m, 0), min(i + m + 1, dims[0])):
            for b in range(max(j - m, 0), min(j + m + 1, dims[1])):
                for c in range(max(k - m, 0), min(k + m + 1, dims[2])):
                    t = head[(a * dims[1] + b) * dims[2] + c]
                    while t >= 0:
                        if (C[q, 0] - C[t, 0]) ** 2 + (C[q, 1] - C[t, 1]) ** 2 + (C[q, 2] - C[t, 2]) ** 2 < r[q] * r[q]:
                            ok = False
                            break
                        t = nxt[t]
                    if not ok:
                        break
                if not ok:
                    break
            if not ok:
                break
        if ok:
            keep[q] = True
            at = (i * dims[1] + j) * dims[2] + k
            nxt[q], head[at] = head[at], q
    return keep


def semer(field, space, seed=1, where=None, dense=5.0, most=900000):
    """Points de la surface d'un volume, espacés de space(points) mètres. where(points, normales) :
    probabilité (0 à 1) d'en garder un. Rend (points, normales)."""
    rnd = np.random.default_rng(seed)
    v, q = field.mesh()
    a, b, c, d = (v[q[:, k]] for k in range(4))
    area = (np.linalg.norm(np.cross(b - a, c - a), axis=1) + np.linalg.norm(np.cross(c - a, d - a), axis=1)) / 2
    mid = (a + b + c + d) / 4
    r = np.maximum(np.asarray(space(mid), float), 5e-4)
    weight = area / (r * r)
    count = int(min(dense * weight.sum() / 0.7, most))
    pick = rnd.choice(len(q), count, p=weight / weight.sum())
    s, t = rnd.random((2, count, 1)).astype(F)
    P = (a[pick] * (1 - s) + b[pick] * s) * (1 - t) + (d[pick] * (1 - s) + c[pick] * s) * t
    if where is not None:
        P = P[rnd.random(len(P)) < where(P, field.normal(P, 0.006))]
    if len(P) == 0:
        return np.zeros((0, 3), F), np.zeros((0, 3), F)
    r = np.asarray(space(P), F)
    lo = P.min(0) - 1e-3
    cell = max(float(np.percentile(r, 20)), float((np.ptp(P, 0).max())) / 400)
    dims = np.maximum(((P.max(0) - lo) / cell).astype(np.int64) + 1, 1)
    P = P[_thin(np.ascontiguousarray(P), r, lo, cell, dims)]
    P = field.settle(P, 0.0, 3).astype(F)
    return P, field.normal(P, 0.006)


# --- Mèches couchées -----------------------------------------------------------------

@njit(fastmath=True, inline='always')
def _hash1(i, s):
    h = (i * 374761393 + s * 668265263) & 0x7fffffff
    h = ((h ^ (h >> 13)) * 1274126177) & 0x7fffffff
    return ((h ^ (h >> 16)) & 0xffff) / 65535.0


@njit(fastmath=True, inline='always')
def _wave1(x, s):
    i = math.floor(x)
    f = x - i
    f = f * f * (3 - 2 * f)
    i = int(i)
    return _hash1(i, s) * (1 - f) + _hash1(i + 1, s) * f


@njit(fastmath=True, inline='always')
def _leaf(s):
    """Demi-largeur d'une mèche (0 à 1) : s 0 à la racine, 1 à la pointe."""
    a = min(max((s + 0.18) / 0.40, 0.0), 1.0)
    b = max((s - 0.40) / 0.60, 0.0)
    return (0.45 + 0.55 * a * a * (3 - 2 * a)) * (1 - b ** 1.7) if s < 1 else 0.0


@njit(cache=True, fastmath=True)
def _register(busy, lo, cell, dims, O, D, B, N, ln, wd, count_only, start, items):
    """Pour chaque case occupée par la surface, les mèches qui peuvent la couvrir."""
    m = cell * 0.87
    fill = np.zeros(len(busy) + 1, np.int64)
    for t in range(len(O)):
        reach = ln[t] * 1.05 + m
        i0, i1 = max(int((O[t, 0] - reach - lo[0]) / cell), 0), min(int((O[t, 0] + reach - lo[0]) / cell) + 1, dims[0])
        j0, j1 = max(int((O[t, 1] - reach - lo[1]) / cell), 0), min(int((O[t, 1] + reach - lo[1]) / cell) + 1, dims[1])
        k0, k1 = max(int((O[t, 2] - reach - lo[2]) / cell), 0), min(int((O[t, 2] + reach - lo[2]) / cell) + 1, dims[2])
        for i in range(i0, i1):
            x = lo[0] + (i + 0.5) * cell - O[t, 0]
            for j in range(j0, j1):
                y = lo[1] + (j + 0.5) * cell - O[t, 1]
                for k in range(k0, k1):
                    at = (i * dims[1] + j) * dims[2] + k
                    if not busy[at]:
                        continue
                    z = lo[2] + (k + 0.5) * cell - O[t, 2]
                    s = x * D[t, 0] + y * D[t, 1] + z * D[t, 2]
                    if s < -0.18 * ln[t] - m or s > ln[t] + m:
                        continue
                    if abs(x * B[t, 0] + y * B[t, 1] + z * B[t, 2]) > wd[t] * 1.35 + m:
                        continue
                    if abs(x * N[t, 0] + y * N[t, 1] + z * N[t, 2]) > ln[t] * 0.62 + m:
                        continue
                    if not count_only:
                        items[start[at] + fill[at]] = t
                    fill[at] += 1
    return fill


@njit(parallel=True, fastmath=True, cache=True)
def _cover(P, Q, lo, cell, dims, start, items, O, D, B, N, ln, wd, bend, rank, rag):
    """Mèche du dessus en chaque point : s le long, w en travers (-1 à 1), x en travers (m), numéro."""
    n = len(P)
    so, wo, xo, io = np.zeros(n, np.float32), np.zeros(n, np.float32), np.zeros(n, np.float32), np.full(n, -1, np.int32)
    for q in prange(n):
        i, j, k = int((P[q, 0] - lo[0]) / cell), int((P[q, 1] - lo[1]) / cell), int((P[q, 2] - lo[2]) / cell)
        if i < 0 or j < 0 or k < 0 or i >= dims[0] or j >= dims[1] or k >= dims[2]:
            continue
        at = (i * dims[1] + j) * dims[2] + k
        best = -9.0
        for e in range(start[at], start[at + 1]):
            t = items[e]
            if Q[q, 0] * N[t, 0] + Q[q, 1] * N[t, 1] + Q[q, 2] * N[t, 2] < 0.05:
                continue  # l'autre face d'une oreille
            x, y, z = P[q, 0] - O[t, 0], P[q, 1] - O[t, 1], P[q, 2] - O[t, 2]
            s = (x * D[t, 0] + y * D[t, 1] + z * D[t, 2]) / ln[t]
            if s < -0.18 or s > 1.12:
                continue
            c = x * B[t, 0] + y * B[t, 1] + z * B[t, 2] - bend[t] * wd[t] * s * s
            if abs(c) > wd[t]:
                continue
            e1 = s + rag * (_wave1(c / wd[t] * 3.1 + 40.0, t) - 0.5) * (0.3 + 0.7 * max(s, 0.0))
            half = wd[t] * _leaf(e1)
            if abs(c) >= half:
                continue
            level = s + rank[t]
            if level > best:
                best = level
                so[q], wo[q], xo[q], io[q] = s, c / half, c, t
    return so, wo, xo, io


@njit(parallel=True, fastmath=True, cache=True)
def _strands(x, s, ident, width, seed):
    """Brins : bruit fin en travers de la mèche, étiré le long (0 à 1)."""
    n = len(x)
    out = np.empty(n, np.float32)
    for q in prange(n):
        t = ident[q] * 3 + seed
        u = x[q] / width[q]
        a = _wave1(u + 0.8 * _wave1(s[q] * 2.0 + 9.0, t + 1) + 500.0, t)
        b = _wave1(u * 2.3 + 0.8 * _wave1(s[q] * 3.0 + 5.0, t + 2) + 900.0, t + 7)
        out[q] = 0.62 * a + 0.38 * b
    return out


class Couche:
    """Des mèches d'une taille, posées sur un volume. long, wide, space, lift : parts de la longueur
    du poil (Reperes) ; messy : désordre du sens (rad) ; rag : pointes effilochées."""

    def __init__(self, field, guide, long=1.0, wide=0.34, space=0.30, lift=0.10, messy=0.22, bend=0.35, rag=0.5, seed=1, where=None, low=0.0012, swirl=0.35):
        self.guide, self.seed, self.rag = guide, seed, rag
        size = lambda p: np.maximum(guide(p)[1], low / max(space, 1e-3))
        O, N = semer(field, lambda p: size(p) * space, seed, where)
        rnd = np.random.default_rng(seed + 100)
        n = len(O)
        D, h = guide(O, N)
        h = np.maximum(h, low / max(space, 1e-3))
        turn = rnd.normal(0, messy, n) + swirl * L.fbm(O, 9.0, 2, seed + 3)
        side = np.cross(N, D)
        D = L.unit(D * np.cos(turn)[:, None] + side * np.sin(turn)[:, None]).astype(F)
        self.O, self.N, self.D, self.B = (np.ascontiguousarray(a.astype(F)) for a in (O, N, D, np.cross(N, D)))
        self.h = h.astype(F)
        self.ln = (h * long * rnd.uniform(0.72, 1.28, n)).astype(F)
        self.wd = (h * wide / 2 * rnd.uniform(0.75, 1.3, n)).astype(F)
        self.lift = lift
        self.bend = (rnd.normal(0, bend, n)).astype(F)
        self.rank = (rnd.uniform(0, 0.30, n)).astype(F)
        self.tone = rnd.random(n).astype(F)      # hasard propre à chaque mèche
        self.tone2 = rnd.random(n).astype(F)

    def __len__(self):
        return len(self.O)

    def at(self, P, Q):
        """Mèche du dessus aux points P (normales Q) : (s, w, x, numéro)."""
        P, Q = np.ascontiguousarray(np.asarray(P, F)), np.ascontiguousarray(np.asarray(Q, F))
        lo = P.min(0) - 1e-3
        cell = float(np.clip(np.median(self.ln) * 0.35, 0.0022, 0.02))
        cell = max(cell, float((np.ptp(P, 0) + 0.002).prod() / 4e7) ** (1 / 3))
        dims = ((P.max(0) - lo) / cell).astype(np.int64) + 1
        c = ((P - lo) / F(cell)).astype(np.int64)
        busy = np.zeros(int(dims.prod()), np.bool_)
        busy[(c[:, 0] * dims[1] + c[:, 1]) * dims[2] + c[:, 2]] = True
        lo = lo.astype(np.float64)
        args = (busy, lo, cell, dims, self.O, self.D, self.B, self.N, self.ln, self.wd)
        none = np.zeros(1, np.int64)
        fill = _register(*args, True, none, np.zeros(1, np.int32))
        start = np.concatenate([[0], np.cumsum(fill)])
        items = np.empty(max(int(start[-1]), 1), np.int32)
        _register(*args, False, start, items)
        return _cover(P, Q, lo, cell, dims, start, items, self.O, self.D, self.B, self.N, self.ln, self.wd, self.bend, self.rank, float(self.rag))

    def height(self, s, w, ident):
        """Relief (m) de la mèche : elle monte vers la pointe, bombée en travers."""
        h = self.h[np.maximum(ident, 0)] * self.lift
        return np.where(ident >= 0, h * (0.25 + 0.75 * np.clip(s, 0, 1)) * (1 - 0.62 * w * w), 0).astype(F)

    def relief(self, field, amount=1.0, smooth=0.006):
        """Gonfle un volume de ces mèches ; lift s'y applique, fois amount."""
        def rise(p, n):
            q = p - n * field_value(p)[:, None]
            s, w, _, i = self.at(q, n)
            return self.height(s, w, i) * amount
        before = field.copy()
        field_value = before.value
        i, j, k = np.nonzero(np.abs(before.d) < 0.03)
        p = np.stack([field.ax[0][i], field.ax[1][j], field.ax[2][k]], 1)
        n = before.normal(p, smooth)
        field.d[i, j, k] -= rise(p, n)
        return field


class Poil:
    """Ce qu'une robe (coat) reçoit en chaque point : P où lire la couleur, N, s le long du poil,
    r et r1 hasards de la petite et de la grande mèche, h longueur du poil."""

    def __init__(self, **k):
        self.__dict__.update(k)


def peindre(t, big, small, coat, strand=0.0016, deep=0.56, tip=1.12, tones=0.16, relief=1.0, strands=0.34, seed=0, sleek=(0.008, 0.045)):
    """Pelage peint : t (Texels, repère de la bête), deux couches de mèches, coat(Poil) -> couleurs.
    deep et tip : lumière à la racine et à la pointe ; strand : largeur d'un brin (m) ; tones :
    écarts de ton entre mèches ; sleek : un poil plus court que le premier nombre (m) est lisse, plus
    long que le deuxième, tout en mèches. Rend (couleurs, relief)."""
    n = len(t)
    s1, w1, x1, i1 = big.at(t.P, t.N)
    s2, w2, x2, i2 = small.at(t.P, t.N)
    j1, j2 = np.maximum(i1, 0), np.maximum(i2, 0)
    see = t.fine(small.wd[j2] * 2 * 0.9) * (i2 >= 0)            # la petite couche se voit-elle ?
    # la couleur se lit surtout à la racine de la mèche : les taches se découpent en mèches
    at = t.P * F(0.35) + (small.O[j2] + small.D[j2] * (small.ln[j2] * 0.45)[:, None]) * F(0.65)
    at = np.where((i2 >= 0)[:, None], at, t.P)
    far = np.linalg.norm(at - t.P, axis=1) > small.ln[j2] * 1.2
    at[far] = t.P[far]
    length = big.h[j1]
    r1, r2 = big.tone[j1], small.tone[j2]
    c = coat(Poil(P=at, N=t.N, s=np.clip(s2 * 0.6 + s1 * 0.4, 0, 1), s1=s1, s2=s2, r=r2, r1=r1, q=small.tone2[j2], h=length, here=t.P, U=t.U)).astype(F)
    wide = np.maximum(np.full(n, strand, F), t.R * 2.0)
    b = _strands(x2 + x1 * F(0.35), s2, i2, wide, seed + 5) - F(0.5)
    b *= L.step(0.8, 1.6, wide / np.maximum(t.R, 1e-5) * 0.8)
    a1 = np.where(i1 >= 0, L.step(-0.15, 0.85, s1), 0.0)
    a2 = np.where(i2 >= 0, L.step(-0.15, 0.80, s2), 0.0)
    up = 0.45 * a1 + 0.55 * (a2 * see + a1 * (1 - see))
    shag = 0.25 + 0.75 * L.step(sleek[0], sleek[1], length)
    light = 1 + (deep + (tip - deep) * up - 1) * shag
    light *= 1 - (0.14 * w1 * w1 * (i1 >= 0) + 0.12 * w2 * w2 * see) * shag
    light *= 1 + (tones * (r1 - 0.5) + tones * 0.9 * (r2 - 0.5) * see) * shag
    light *= 1 + strands * b * (0.45 + 0.55 * up)
    c = c * light[:, None]
    h = big.height(s1, w1, i1) * 0.30 + small.height(s2, w2, i2) * see + 0.00030 * b * np.minimum(wide / 0.0016, 2.0)
    return c, (h * relief).astype(F)
