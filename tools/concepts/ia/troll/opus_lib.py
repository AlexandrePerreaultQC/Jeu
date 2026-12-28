"""Atelier commun aux trois trolls d'Opus : volumes sculptés et pièces paramétrées.

L'idée : sculpter chaque grande forme dans un volume (Field, distances signées, au pas de 2 à
5 mm), en tirer une maille allégée pour le jeu, puis peindre dans la texture (opus_peinture.py)
tout le relief que la maille n'a plus : plis, muscles, écorce, pores...

Repère du jeu partout : y en haut, -z devant, mètres.
"""
import math
import sys
import random
from concurrent.futures import ThreadPoolExecutor

import bmesh
import bpy
import numpy as np

import forme
import kit

F = np.float32
WORKERS = 4


def pmap(fn, *arrays, size=160000):
    """Applique fn par tranches, sur plusieurs fils (numpy rend la main)."""
    n = len(arrays[0])
    spans = [(i, min(i + size, n)) for i in range(0, max(n, 1), size)]
    if len(spans) == 1:
        return fn(*arrays)
    with ThreadPoolExecutor(WORKERS) as pool:
        out = list(pool.map(lambda s: fn(*[a[s[0]:s[1]] for a in arrays]), spans))
    if isinstance(out[0], tuple):
        return tuple(np.concatenate([o[k] for o in out]) for k in range(len(out[0])))
    return np.concatenate(out)


# --- Bruits -----------------------------------------------------------------

_rng = np.random.default_rng(20261227)
_T = _rng.permutation(4096).astype(np.int32)
_g = _rng.normal(size=(4096, 3))
_GR = (_g / np.linalg.norm(_g, axis=1, keepdims=True)).astype(F)
_JIT = _rng.random((4096, 3)).astype(F)
_VAL = _rng.random(4096).astype(F)


def gnoise(p, seed=0):
    """Bruit de gradient, environ -1 à 1, taches d'une unité."""
    i = np.floor(p).astype(np.int32)
    f = (p - i).astype(F)
    i += seed * 57
    u = f * f * f * (f * (f * 6 - 15) + 10)
    out = np.zeros(len(p), F)
    for dx in (0, 1):
        hx = _T[(i[:, 0] + dx) & 4095]
        wx = u[:, 0] if dx else 1 - u[:, 0]
        for dy in (0, 1):
            hy = _T[(hx + i[:, 1] + dy) & 4095]
            wy = wx * (u[:, 1] if dy else 1 - u[:, 1])
            for dz in (0, 1):
                g = _GR[_T[(hy + i[:, 2] + dz) & 4095]]
                w = wy * (u[:, 2] if dz else 1 - u[:, 2])
                out += w * (g[:, 0] * (f[:, 0] - dx) + g[:, 1] * (f[:, 1] - dy) + g[:, 2] * (f[:, 2] - dz))
    return out * 1.7


def fbm(p, freq, octaves=3, seed=0, gain=0.5):
    """Somme d'octaves, centrée sur 0 ; freq : taches par mètre (nombre, ou un par axe)."""
    p = np.asarray(p, F) * np.asarray(freq, F)
    out, amp, total = np.zeros(len(p), F), 1.0, 0.0
    for o in range(octaves):
        out += amp * gnoise(p * (2.03 ** o), seed + o * 13)
        total += amp
        amp *= gain
    return out / total


def ridges(p, freq, octaves=3, seed=0, gain=0.5):
    """Crêtes fines (0 à 1) : veines, écorce, fissures."""
    p = np.asarray(p, F) * np.asarray(freq, F)
    out, amp, total = np.zeros(len(p), F), 1.0, 0.0
    for o in range(octaves):
        out += amp * (1 - np.minimum(np.abs(gnoise(p * (2.03 ** o), seed + o * 13)) * 1.6, 1))
        total += amp
        amp *= gain
    return out / total


def cells(p, freq, seed=0, jitter=1.0):
    """Cellules de Voronoï : distance au point le plus proche, au deuxième, numéro au hasard."""
    q = np.asarray(p, F) * np.asarray(freq, F)
    i = np.floor(q).astype(np.int32)
    f = (q - i).astype(F)
    i += seed * 91
    d1 = np.full(len(q), 9.0, F)
    d2 = np.full(len(q), 9.0, F)
    ident = np.zeros(len(q), F)
    for dx in (-1, 0, 1):
        hx = _T[(i[:, 0] + dx) & 4095]
        for dy in (-1, 0, 1):
            hy = _T[(hx + i[:, 1] + dy) & 4095]
            for dz in (-1, 0, 1):
                h = _T[(hy + i[:, 2] + dz) & 4095]
                j = 0.5 + (_JIT[h] - 0.5) * jitter
                d = np.sqrt((dx + j[:, 0] - f[:, 0]) ** 2 + (dy + j[:, 1] - f[:, 1]) ** 2 + (dz + j[:, 2] - f[:, 2]) ** 2)
                near = d < d1
                d2 = np.where(near, d1, np.minimum(d2, d))
                ident = np.where(near, _VAL[h], ident)
                d1 = np.minimum(d1, d)
    return d1, d2, ident


def step(a, b, x):
    t = np.clip((x - a) / (b - a + 1e-9), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    a = np.asarray(a, F)
    b = np.asarray(b, F)
    return a + (b - a) * np.asarray(t, F)[..., None]


def unit(v):
    v = np.asarray(v, dtype=np.float64)
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


def turn(rx=0.0, ry=0.0, rz=0.0):
    """Matrice de rotation (repère du jeu) : roulis z, puis tangage x (> 0 : le devant monte), puis lacet y."""
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    X = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Y = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Z = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Y @ X @ Z


def spline(points, n=24):
    """Courbe lisse passant par les points (n, d)."""
    pts = np.asarray(points, dtype=np.float64)
    if len(pts) == 2:
        t = np.linspace(0, 1, n)[:, None]
        return pts[0] + (pts[1] - pts[0]) * t
    ext = np.vstack([2 * pts[0] - pts[1], pts, 2 * pts[-1] - pts[-2]])
    s = np.linspace(0, len(pts) - 1, n)
    k = np.minimum(s.astype(int), len(pts) - 2)
    t = (s - k)[:, None]
    p0, p1, p2, p3 = ext[k], ext[k + 1], ext[k + 2], ext[k + 3]
    return 0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t ** 2 + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3)


def spread(values, n):
    """Répartit une liste de valeurs sur n pas (nombre : constant)."""
    if np.isscalar(values):
        return np.full(n, float(values))
    values = np.asarray(values, float)
    if len(values) == n:
        return values
    return np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(values)), values)


def seg_dist(p, line):
    """Distance de chaque point (n, 3) à la ligne brisée, et abscisse (m) du point le plus proche."""
    line = np.asarray(line, F)
    best = np.full(len(p), 1e9, F)
    along = np.zeros(len(p), F)
    acc = 0.0
    for a, b in zip(line, line[1:]):
        ab = b - a
        l2 = float(ab @ ab) or 1e-9
        t = np.clip((p - a) @ ab / l2, 0.0, 1.0)
        q = p - a - t[:, None] * ab
        d = np.einsum('ij,ij->i', q, q)
        m = d < best
        best[m] = d[m]
        along[m] = acc + t[m] * math.sqrt(l2)
        acc += math.sqrt(l2)
    return np.sqrt(best), along


# --- Volume : les formes s'y fondent et s'y sculptent ------------------------

def ticks(lo, hi, pas, fine=None):
    """Graduations d'un axe ; fine : (de, à, pas), une zone plus serrée (le visage)."""
    if fine is None:
        return np.linspace(lo, hi, int(round((hi - lo) / pas)) + 1)
    a, b, s = max(fine[0], lo), min(fine[1], hi), fine[2]
    out = [np.linspace(a, b, int(round((b - a) / s)) + 1)]
    if a > lo:
        out.insert(0, np.linspace(lo, a, max(int(round((a - lo) / pas)), 1) + 1)[:-1])
    if b < hi:
        out.append(np.linspace(b, hi, max(int(round((hi - b) / pas)), 1) + 1)[1:])
    return np.concatenate(out)


class Field:
    """Volume de distances signées (négatif dedans)."""

    def __init__(self, x, y, z):
        self.ax = [np.asarray(a, F) for a in (x, y, z)]
        self.d = np.ones([len(a) for a in self.ax], F)

    def copy(self):
        out = Field(*self.ax)
        out.d = self.d.copy()
        return out

    def window(self, lo, hi):
        sl = []
        for ax, a, b in zip(self.ax, lo, hi):
            i0 = max(int(np.searchsorted(ax, a)) - 1, 0)
            i1 = min(int(np.searchsorted(ax, b)) + 1, len(ax))
            if i1 - i0 < 2:
                return None
            sl.append(slice(i0, i1))
        x, y, z = (ax[s] for ax, s in zip(self.ax, sl))
        return tuple(sl), x[:, None, None], y[None, :, None], z[None, None, :]

    def blend(self, sl, b, k, op='add'):
        a = self.d[sl]
        k = max(k, 1e-5)
        if op == 'cut':
            h = np.maximum(k - np.abs(a + b), 0) / k
            self.d[sl] = np.maximum(a, -b) + h * h * k * 0.25
        elif op == 'keep':
            h = np.maximum(k - np.abs(a - b), 0) / k
            self.d[sl] = np.maximum(a, b) + h * h * k * 0.25
        else:
            h = np.maximum(k - np.abs(a - b), 0) / k
            self.d[sl] = np.minimum(a, b) - h * h * k * 0.25

    def ell(self, c, r, k=0.03, rot=None, op='add', both=False):
        """Ellipsoïde ; rot : (tangage, lacet, roulis) ; both : aussi de l'autre côté (x -> -x)."""
        if both:
            self.ell((-c[0], c[1], c[2]), r, k, (rot[0], -rot[1], -rot[2]) if rot else None, op)
        c, r = np.asarray(c, float), np.asarray(r, float)
        R = (turn(*rot) if rot else np.eye(3)).T
        ext = np.sqrt(((R * r[:, None]) ** 2).sum(0)) + k * 1.2 + 0.012
        w = self.window(c - ext, c + ext)
        if w is None:
            return
        sl, X, Y, Z = w
        X, Y, Z = X - F(c[0]), Y - F(c[1]), Z - F(c[2])
        a = b = 0.0
        for i in range(3):
            q = X * F(R[i, 0]) + Y * F(R[i, 1]) + Z * F(R[i, 2]) if rot else (X, Y, Z)[i]
            q2 = q * q
            a = a + q2 * F(1 / r[i] ** 2)
            b = b + q2 * F(1 / r[i] ** 4)
        a = np.sqrt(a)
        self.blend(sl, a * (a - 1) / (np.sqrt(b) + F(1e-6)), k, op)

    def path(self, points, radii, k=0.02, n=20, op='add', flat=None, both=False):
        """Boudin le long d'une courbe ; flat : (direction, facteur < 1) pour l'aplatir."""
        if both:
            m = np.array([-1, 1, 1])
            self.path(np.asarray(points) * m, radii, k, n, op, (np.asarray(flat[0]) * m, flat[1]) if flat else None)
        P = spline(points, n)
        R = spread(radii, n)
        pad = float(R.max()) + k * 1.2 + 0.012
        w = self.window(P.min(0) - pad, P.max(0) + pad)
        if w is None:
            return
        sl, X, Y, Z = w
        best = None
        if flat:
            fl, ff = unit(flat[0]), flat[1]
        for a, b, ra, rb in zip(P, P[1:], R, R[1:]):
            ba = b - a
            l2 = float(ba @ ba) or 1e-12
            dx, dy, dz = X - F(a[0]), Y - F(a[1]), Z - F(a[2])
            t = np.clip((dx * F(ba[0]) + dy * F(ba[1]) + dz * F(ba[2])) * F(1 / l2), 0, 1)
            dx, dy, dz = dx - t * F(ba[0]), dy - t * F(ba[1]), dz - t * F(ba[2])
            q = dx * dx + dy * dy + dz * dz
            r = F(ra) + F(rb - ra) * t
            if flat:
                e = dx * F(fl[0]) + dy * F(fl[1]) + dz * F(fl[2])
                e = e * e
                k0 = np.sqrt(q + e * F(1 / ff ** 2 - 1))
                k1 = np.sqrt(q + e * F(1 / ff ** 4 - 1)) + F(1e-6)
                d = (k0 - r) * k0 / k1
            else:
                d = np.sqrt(q) - r
            best = d if best is None else np.minimum(best, d)
        self.blend(sl, best, k, op)

    def box(self, c, half, r=0.01, k=0.01, rot=None, op='add', both=False):
        """Bloc aux arêtes arrondies (r)."""
        if both:
            self.box((-c[0], c[1], c[2]), half, r, k, (rot[0], -rot[1], -rot[2]) if rot else None, op)
        c, half = np.asarray(c, float), np.asarray(half, float)
        R = (turn(*rot) if rot else np.eye(3)).T
        ext = np.abs(R * half[:, None]).sum(0) + k * 1.2 + 0.012
        w = self.window(c - ext, c + ext)
        if w is None:
            return
        sl, X, Y, Z = w
        X, Y, Z = X - F(c[0]), Y - F(c[1]), Z - F(c[2])
        out, inn = 0.0, None
        for i in range(3):
            q = np.abs(X * F(R[i, 0]) + Y * F(R[i, 1]) + Z * F(R[i, 2])) - F(half[i] - r)
            out = out + np.maximum(q, 0) ** 2
            inn = q if inn is None else np.maximum(inn, q)
        self.blend(sl, np.sqrt(out) + np.minimum(inn, 0) - F(r), k, op)

    def shape(self, fn, lo, hi, k=0.01, op='add'):
        """Forme libre : fn(X, Y, Z) rend une distance signée."""
        w = self.window(lo, hi)
        if w is not None:
            sl, X, Y, Z = w
            self.blend(sl, fn(X, Y, Z).astype(F), k, op)

    # sculpture de la surface

    def skin_nodes(self, lo, hi, band=0.035):
        w = self.window(lo, hi)
        if w is None:
            return None, None
        sl = w[0]
        i, j, k = np.nonzero(np.abs(self.d[sl]) < band)
        i, j, k = i + sl[0].start, j + sl[1].start, k + sl[2].start
        return (i, j, k), np.stack([self.ax[0][i], self.ax[1][j], self.ax[2][k]], 1)

    def stroke(self, line, width, depth, rim=0.0, taper=0.75, n=0, wobble=0.0, seed=1, both=False):
        """Sillon (depth > 0) ou bourrelet (< 0) le long d'une ligne ; rim : bords relevés."""
        line = np.asarray(line, float)
        if both:
            self.stroke(line * np.array([-1, 1, 1]), width, depth, rim, taper, n, wobble, seed + 7)
        if n:
            line = self.settle(spline(line, n))
        pad = width * 3
        idx, p = self.skin_nodes(line.min(0) - pad, line.max(0) + pad)
        if idx is None or len(p) == 0:
            return
        if wobble:
            p = p + np.stack([gnoise(p * 30, seed + k) for k in range(3)], 1) * F(wobble)
        d, along = seg_dist(p, line)
        length = float(np.linalg.norm(np.diff(line, axis=0), axis=1).sum())
        u = along / max(length, 1e-6) * 2 - 1
        fade = (1 - taper * np.abs(u) ** 2.5) * step(1.0, 0.78, np.abs(u))
        w = width * (0.5 + 0.5 * fade)
        v = depth * np.clip(1 - (d / w) ** 2, 0, 1) ** 2 * fade
        if rim:
            v -= rim * np.exp(-(((d - w * 1.15) / (w * 0.6)) ** 2)) * fade
        self.d[idx] += v.astype(F)

    def lumps(self, spots, both=False):
        """Bosses (hauteur > 0) ou creux : (centre, rayon, hauteur)."""
        if both:
            spots = list(spots) + [((-c[0], c[1], c[2]), r, h) for c, r, h in spots]
        for c, r, h in spots:
            c = np.asarray(c, float)
            idx, p = self.skin_nodes(c - r, c + r, band=0.035 + abs(h))
            if idx is None or len(p) == 0:
                continue
            q = ((p - c.astype(F)) ** 2).sum(1) / F(r * r)
            self.d[idx] -= (h * np.clip(1 - q, 0, 1) ** 2).astype(F)

    def push(self, fn, lo=None, hi=None, band=0.03):
        """Relief libre : la surface avance de fn(points, normales) mètres. Par tranches, pour
        ménager la mémoire."""
        lo = [a[0] for a in self.ax] if lo is None else lo
        hi = [a[-1] for a in self.ax] if hi is None else hi
        w = self.window(lo, hi)
        if w is None:
            return
        before = self.copy()
        sx, sy, sz = w[0]
        for x0 in range(sx.start, sx.stop, 16):
            part = (slice(x0, min(x0 + 16, sx.stop)), sy, sz)
            i, j, k = np.nonzero(np.abs(before.d[part]) < band)
            if len(i) == 0:
                continue
            i, j, k = i + x0, j + sy.start, k + sz.start
            p = np.stack([self.ax[0][i], self.ax[1][j], self.ax[2][k]], 1)
            self.d[i, j, k] -= pmap(fn, p, before.normal(p, 0.012)).astype(F)

    # lecture

    def value(self, p):
        """Distance en chaque point (interpolée)."""
        p = np.asarray(p, F).reshape(-1, 3)

        def at(p):
            i, f = [], []
            for k in range(3):
                ax = self.ax[k]
                a = np.clip(np.searchsorted(ax, p[:, k], 'right') - 1, 0, len(ax) - 2)
                i.append(a)
                f.append(np.clip((p[:, k] - ax[a]) / (ax[a + 1] - ax[a]), 0, 1).astype(F))
            out = np.zeros(len(p), F)
            for a in (0, 1):
                wa = f[0] if a else 1 - f[0]
                for b in (0, 1):
                    wb = wa * (f[1] if b else 1 - f[1])
                    for c in (0, 1):
                        out += wb * (f[2] if c else 1 - f[2]) * self.d[i[0] + a, i[1] + b, i[2] + c]
            return out
        return pmap(at, p)

    def normal(self, p, e=0.005):
        p = np.asarray(p, F).reshape(-1, 3)
        g = np.empty_like(p)
        for k in range(3):
            o = np.zeros(3, F)
            o[k] = e
            g[:, k] = self.value(p + o) - self.value(p - o)
        return g / (np.linalg.norm(g, axis=1, keepdims=True) + 1e-9)

    def curvature(self, p, e=0.005):
        """Courbure à l'échelle e : > 0 sur les bosses, < 0 dans les creux (1/m)."""
        p = np.asarray(p, F).reshape(-1, 3)
        s = -6 * self.value(p)
        for k in range(3):
            o = np.zeros(3, F)
            o[k] = e
            s += self.value(p + o) + self.value(p - o)
        return s / F(e * e)

    def settle(self, p, offset=0.0, steps=8):
        """Pose des points proches sur la surface (offset : au-dessus)."""
        p = np.asarray(p, F).reshape(-1, 3).copy()
        for _ in range(steps):
            p -= self.normal(p, 0.006) * np.clip(self.value(p) - offset, -0.05, 0.05)[:, None]
        return p.astype(np.float64)

    def line(self, points, n=20, offset=0.0):
        return self.settle(spline(points, n), offset)

    def cast(self, origin, way, reach=3.0):
        """Premier point de la surface depuis origin dans la direction way (None si raté)."""
        o, w = np.asarray(origin, float), unit(way)
        t = np.arange(0, reach, 0.004)
        v = self.value(o + w * t[:, None])
        k = np.nonzero(v < 0)[0]
        if len(k) == 0:
            return None
        k = k[0]
        if k == 0:
            return o
        f = v[k - 1] / (v[k - 1] - v[k] + 1e-9)
        return o + w * (t[k - 1] + f * 0.004)

    def front(self, x, y):
        return self.cast((x, y, float(self.ax[2][0])), (0, 0, 1))

    def back(self, x, y):
        return self.cast((x, y, float(self.ax[2][-1])), (0, 0, -1))

    def top(self, x, z):
        return self.cast((x, float(self.ax[1][-1]), z), (0, -1, 0))

    def around(self, y, angle, center=(0.0, 0.0)):
        """Point à la hauteur y, vu depuis l'angle (0 : devant, pi/2 : côté +x)."""
        w = np.array([math.sin(angle), 0, -math.cos(angle)])
        return self.cast(np.array([center[0], y, center[1]]) + w * 1.2, -w)

    # sortie

    def mesh(self):
        """Maille (sommets, quads) de la surface : un sommet par cellule traversée."""
        d, (ax, ay, az) = self.d, self.ax
        s = d < 0
        c = np.zeros([n - 1 for n in d.shape], np.uint8)
        corners = [(a, b, e) for a in (0, 1) for b in (0, 1) for e in (0, 1)]
        for a, b, e in corners:
            c += s[a:d.shape[0] - 1 + a, b:d.shape[1] - 1 + b, e:d.shape[2] - 1 + e]
        cell = np.flatnonzero((c > 0) & (c < 8))
        i, j, k = np.unravel_index(cell, c.shape)
        val = np.stack([d[i + a, j + b, k + e] for a, b, e in corners], 1)
        pos = np.stack([np.stack([ax[i + a], ay[j + b], az[k + e]], 1) for a, b, e in corners], 1)
        acc = np.zeros((len(cell), 3), F)
        cnt = np.zeros(len(cell), F)
        for u in range(8):
            for v in range(u + 1, 8):
                if bin(u ^ v).count('1') != 1:
                    continue
                m = (val[:, u] < 0) != (val[:, v] < 0)
                t = (val[m, u] / (val[m, u] - val[m, v]))[:, None]
                acc[m] += pos[m, u] + (pos[m, v] - pos[m, u]) * t
                cnt[m] += 1
        verts = acc / cnt[:, None]
        ident = np.full(c.size, -1, np.int32)
        ident[cell] = np.arange(len(cell), dtype=np.int32)
        ident = ident.reshape(c.shape)
        quads = []
        for axis in range(3):
            lo = [slice(None)] * 3
            hi = [slice(None)] * 3
            lo[axis], hi[axis] = slice(None, -1), slice(1, None)
            diff = s[tuple(lo)] != s[tuple(hi)]
            u, v = [(1, 2), (2, 0), (0, 1)][axis]
            edge = [slice(None)] * 3
            edge[u], edge[v] = slice(1, -1), slice(1, -1)
            e = np.nonzero(diff[tuple(edge)])
            e = [e[0].copy(), e[1].copy(), e[2].copy()]
            e[u] += 1
            e[v] += 1
            inside = s[tuple(e)]

            def cell_at(du, dv):
                q = [e[0], e[1], e[2]]
                q[u] = e[u] + du
                q[v] = e[v] + dv
                return ident[tuple(q)]
            q = np.stack([cell_at(-1, -1), cell_at(0, -1), cell_at(0, 0), cell_at(-1, 0)], 1)
            q[~inside] = q[~inside][:, ::-1]
            quads.append(q)
        return verts, np.concatenate(quads)

    def object(self, name, mat, tris, weight=None, factor=0.003, keep_largest=True, detail=None, tidy=True, cache=None):
        """Objet Blender allégé à tris triangles. weight(points) : 1 = allègement normal, moins =
        plus de triangles à cet endroit (0,5 : le visage). detail : le même volume, gravé en plus ;
        la peinture y lira les gravures, trop fines pour la maille. tidy : déplie les faces repliées
        (à couper pour des dents, que ce nettoyage fondrait). cache(points) : vrai où rien ne se
        voit ; ces faces partent avant l'allègement, tous les triangles vont au reste."""
        v, q = self.mesh()
        if len(v) == 0:
            raise ValueError('volume vide : %s' % name)
        if keep_largest:
            v, q = largest(v, q)
        if cache is not None:
            q = q[~np.asarray(cache(v), bool)[q].all(1)]
            used = np.unique(q)
            new = np.zeros(len(v), q.dtype)
            new[used] = np.arange(len(used))
            v, q = v[used], new[q]
        ob = raw_object(name, v, q, mat)
        if LIGHT:   # version du jeu : moins de triangles, sans toucher aux toutes petites pièces
            tris = max(min(tris, 120), tris * LIGHT_SHARE)
        ratio = tris / (2.0 * len(q))
        if ratio < 1:
            forme.only(ob)
            m = ob.modifiers.new('m', 'DECIMATE')
            m.ratio = ratio
            if weight is not None:
                group = ob.vertex_groups.new(name='poids')
                w = np.round(np.clip(weight(v), 0.02, 1.0), 2)
                for value in np.unique(w):
                    group.add(np.nonzero(w == value)[0].tolist(), float(value), 'REPLACE')
                m.vertex_group, m.vertex_group_factor = 'poids', factor
            bpy.ops.object.modifier_apply(modifier='m')
            ob.vertex_groups.clear()
            if tidy:
                unfold(ob, self)
        own_normals(ob, self)
        FIELDS[ob.name] = detail or self
        return ob


LIGHT = 'leger' in sys.argv[3:]   # « leger » en ligne de commande : la version branchée dans le jeu
LIGHT_SHARE = 0.45
FIELDS = {}  # objet -> volume d'où il vient : la peinture y relit le relief perdu
PLACES = {}  # objet -> (rotation, position, échelle) s'il a été sculpté ailleurs puis posé


def points(ob):
    """Sommets d'un objet, repère du jeu."""
    co = np.empty(len(ob.data.vertices) * 3, F)
    ob.data.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3)
    return np.stack([co[:, 0], co[:, 2], -co[:, 1]], 1)


def set_points(ob, v):
    v = np.asarray(v, F)
    ob.data.vertices.foreach_set('co', np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1).ravel())
    ob.data.update()


def place(ob, at, rot=(0, 0, 0), scale=1.0, matrix=None):
    """Pose un objet sculpté dans son propre volume (rot : tangage, lacet, roulis)."""
    R = np.asarray(matrix, float) if matrix is not None else turn(*rot)
    set_points(ob, points(ob) * scale @ R.T + np.asarray(at, float))
    if 'wn' in ob.data.attributes:
        n = np.empty(len(ob.data.loops) * 3, F)
        ob.data.attributes['wn'].data.foreach_get('vector', n)
        ob.data.attributes['wn'].data.foreach_set('vector', (n.reshape(-1, 3) @ R.T.astype(F)).ravel())
    PLACES[ob.name] = (R, np.asarray(at, float), float(scale))
    return ob


def twin(ob, name):
    """Copie d'un objet (avant place) qui réutilisera sa peinture."""
    new = ob.copy()
    new.data = ob.data.copy()
    new.name = name
    bpy.context.collection.objects.link(new)
    FIELDS[new.name] = FIELDS.get(ob.name)
    new['twin'] = ob.name
    return new


def aim(way, up=(0, 1, 0)):
    """Rotation qui tourne l'avant (-z) vers way, le haut au plus près de up."""
    f = unit(way)
    u = np.asarray(up, float)
    u = unit(u - f * (u @ f))
    return np.stack([np.cross(f, u), u, -f], 1)


def cull(ob, hidden):
    """Retire les faces cachées : hidden(points) vrai sur tous leurs sommets."""
    m = np.asarray(hidden(points(ob)), bool)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    gone = [f for f in bm.faces if all(m[v.index] for v in f.verts)]
    bmesh.ops.delete(bm, geom=gone, context='FACES')
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def largest(v, q):
    """Garde le plus gros morceau (les creux laissent parfois des miettes)."""
    lab = np.arange(len(v), dtype=np.int32)
    while True:
        m = lab[q].min(1)
        new = lab.copy()
        for k in range(4):
            np.minimum.at(new, q[:, k], m)
        new = new[new]
        if np.array_equal(new, lab):
            break
        lab = new
    names, count = np.unique(lab[q[:, 0]], return_counts=True)
    if len(names) == 1:
        return v, q
    q = q[lab[q[:, 0]] == names[count.argmax()]]
    used = np.unique(q)
    back = np.zeros(len(v), np.int32)
    back[used] = np.arange(len(used))
    return v[used], back[q]


def raw_object(name, v, q, mat):
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(v))
    v = np.asarray(v, F)
    me.vertices.foreach_set('co', np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1).ravel())
    me.loops.add(q.size)
    me.loops.foreach_set('vertex_index', np.asarray(q, np.int32).ravel())
    me.polygons.add(len(q))
    me.polygons.foreach_set('loop_start', np.arange(0, q.size, q.shape[1], dtype=np.int32))
    me.update(calc_edges=True)
    me.materials.append(kit.material(mat))
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    return ob


def unfold(ob, field, times=10, relax=6):
    """L'allègement replie parfois des faces dans les plis serrés (éclats noirs) : on fond leur
    plus petit côté, puis on détend ce qui reste, à partir du tour « relax »."""
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    counts = []
    for turn_ in range(times):
        bmesh.ops.dissolve_degenerate(bm, dist=0.0004, edges=bm.edges)
        many = [f for f in bm.faces if len(f.verts) > 3]
        if many:
            bmesh.ops.triangulate(bm, faces=many)
        bm.faces.ensure_lookup_table()
        bm.verts.index_update()
        co = np.array([[tuple(v.co) for v in f.verts] for f in bm.faces], float)
        co = np.stack([co[..., 0], co[..., 2], -co[..., 1]], -1)
        big = np.cross(co[:, 1] - co[:, 0], co[:, 2] - co[:, 0])
        way = unit(big)
        ids = np.array([[v.index for v in f.verts] for f in bm.faces])
        total = np.zeros((len(bm.verts), 3))
        for k in range(3):
            np.add.at(total, ids[:, k], big)
        around = unit(total[ids].sum(1) - 2 * big)  # l'avis des faces voisines
        bad = np.nonzero(((way * field.normal(co.mean(1), 0.006)).sum(1) < 0.05) & ((way * around).sum(1) < 0.25))[0]
        counts.append(len(bad))
        if len(bad) == 0:
            break
        busy, chosen = set(), []
        for i in bad:
            f = bm.faces[i]
            if any(v in busy for v in f.verts):
                continue
            e = min(f.edges, key=lambda e: e.calc_length())
            if turn_ >= relax or e.calc_length() > 0.012:  # trop grand pour être fondu : on détend
                bmesh.ops.smooth_vert(bm, verts=list(f.verts), factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
            else:
                chosen.append(e)
            for v in f.verts:
                busy.add(v)
        if chosen:
            bmesh.ops.collapse(bm, edges=chosen)
    bm.to_mesh(me)
    bm.free()
    print('   %s : faces repliées %s' % (ob.name, counts), flush=True)


def own_normals(ob, field, e=0.006):
    """Range dans « wn » les normales fines du volume : l'éclairage du jeu suit la sculpture."""
    me = ob.data
    n = len(me.vertices)
    co = np.empty(n * 3, F)
    me.vertices.foreach_get('co', co)
    co = co.reshape(n, 3)
    g = np.stack([co[:, 0], co[:, 2], -co[:, 1]], 1)
    nor = field.normal(g, e)
    flat = np.empty(n * 3, F)
    me.vertex_normals.foreach_get('vector', flat)
    flat = flat.reshape(n, 3)
    flat = np.stack([flat[:, 0], flat[:, 2], -flat[:, 1]], 1)
    # là où le volume et la maille ne sont pas d'accord (arêtes vives), la maille l'emporte
    agree = step(0.2, 0.7, (nor * flat).sum(1))
    nor = unit(flat + (nor - flat) * agree[:, None])
    vi = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get('vertex_index', vi)
    attr = me.attributes.new('wn', 'FLOAT_VECTOR', 'CORNER')
    attr.data.foreach_set('vector', nor[vi].astype(F).ravel())


# --- Pièces paramétrées : bandes, tubes, mèches ------------------------------

class Kitbag:
    """Comme kit.Batch, avec en plus les coordonnées (u le long, v en travers, en mètres ou en
    parts) de chaque coin : elles servent à peindre cordes, cuirs et bois dans leur sens, ou à
    poser une tuile (mèches, feuilles)."""

    def __init__(self):
        self.parts = {}

    def add(self, mat, verts, faces, uvs, grads=None):
        """uvs : par coin, dans l'ordre des faces."""
        vs, fs, us, gs = self.parts.setdefault(mat, ([], [], [], []))
        base = sum(len(v) for v in vs)
        verts = np.asarray(verts, F).reshape(-1, 3)
        vs.append(verts)
        fs.extend(tuple(base + i for i in f) for f in faces)
        us.append(np.asarray(uvs, F).reshape(-1, 2))
        gs.append(np.zeros(len(verts), F) if grads is None else np.asarray(grads, F))

    def grid(self, mat, P, U, V, closed=False, caps=False, grads=None):
        """Nappe de points P (n, m, 3) ; U (n,), V (m,) ou (m+1,) si fermée en travers."""
        P = np.asarray(P, float)
        n, m = P.shape[:2]
        U = np.broadcast_to(np.asarray(U, float).reshape(n, -1), (n, m + 1)) if np.ndim(U) == 1 else np.asarray(U)
        V = np.asarray(V, float)
        faces, uvs = [], []
        last = m if closed else m - 1
        for i in range(n - 1):
            for k in range(last):
                l = (k + 1) % m
                faces.append((i * m + k, i * m + l, (i + 1) * m + l, (i + 1) * m + k))
                uvs += [(U[i, k], V[k]), (U[i, k + 1 if closed else l], V[k + 1 if closed else l]), (U[i + 1, k + 1 if closed else l], V[k + 1 if closed else l]), (U[i + 1, k], V[k])]
        if caps:
            for i in (0, n - 1):
                ring = [i * m + k for k in range(m)]
                faces.append(tuple(ring[::-1] if i == 0 else ring))
                order = range(m - 1, -1, -1) if i == 0 else range(m)
                r = float(np.ptp(V)) / math.tau
                uvs += [(U[i, 0] + r * math.cos(math.tau * k / m), V[0] + r * math.sin(math.tau * k / m)) for k in order]
        self.add(mat, P.reshape(-1, 3), faces, uvs, grads)

    def nappe(self, mat, P, S, V):
        """Nappe ouverte dont S est donné en chaque point (n, m) et V par colonne (m,)."""
        n, m = P.shape[:2]
        faces, uvs = [], []
        for i in range(n - 1):
            for k in range(m - 1):
                faces.append((i * m + k, (i + 1) * m + k, (i + 1) * m + k + 1, i * m + k + 1))
                uvs += [(S[i, k], V[k]), (S[i + 1, k], V[k]), (S[i + 1, k + 1], V[k + 1]), (S[i, k + 1], V[k + 1])]
        self.add(mat, P.reshape(-1, 3), faces, uvs, S.reshape(-1))

    def objects(self, prefix, angle=50, fix=True):
        out = []
        for mat, (vs, fs, us, gs) in self.parts.items():
            v = np.concatenate(vs)
            me = bpy.data.meshes.new('%s_%s' % (prefix, mat))
            sizes = np.fromiter((len(f) for f in fs), np.int32, len(fs))
            me.vertices.add(len(v))
            me.vertices.foreach_set('co', np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1).ravel())
            me.loops.add(int(sizes.sum()))
            me.loops.foreach_set('vertex_index', np.fromiter((i for f in fs for i in f), np.int32, int(sizes.sum())))
            me.polygons.add(len(fs))
            me.polygons.foreach_set('loop_start', np.concatenate([[0], np.cumsum(sizes)[:-1]]).astype(np.int32))
            layer = me.uv_layers.new(name='param')
            layer.uv.foreach_set('vector', np.concatenate(us).ravel())
            attr = me.attributes.new('grad', 'FLOAT', 'POINT')
            attr.data.foreach_set('value', np.concatenate(gs))
            me.update(calc_edges=True)
            me.validate(clean_customdata=False)  # faces écrasées ou en double
            me.materials.append(kit.material(mat))
            ob = bpy.data.objects.new(me.name, me)
            bpy.context.collection.objects.link(ob)
            if fix:
                bm = bmesh.new()
                bm.from_mesh(me)
                bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
                bm.to_mesh(me)
                turned = inward(me)
                if len(turned):
                    bm.faces.ensure_lookup_table()
                    bmesh.ops.reverse_faces(bm, faces=[bm.faces[i] for i in turned])
                    bm.to_mesh(me)
                bm.free()
            forme.soft(ob, angle)
            out.append(ob)
        self.parts = {}
        return out


def inward(me):
    """Faces des morceaux retournés comme un gant. recalc_face_normals se fie à la face la plus
    lointaine, qui est parfois le dedans d'un rebord : on voyait au travers d'un tonneau. Un morceau
    fermé dont le volume est négatif, ou presque fermé et bien négatif, regarde vers le dedans."""
    me.calc_loop_triangles()
    n = len(me.loop_triangles)
    if n == 0:
        return np.empty(0, np.int32)
    co, tri, face = np.empty(len(me.vertices) * 3, F), np.empty(n * 3, np.int32), np.empty(n, np.int32)
    edge, corner = np.empty(len(me.edges) * 2, np.int32), np.empty(len(me.loops), np.int32)
    me.vertices.foreach_get('co', co)
    me.loop_triangles.foreach_get('vertices', tri)
    me.loop_triangles.foreach_get('polygon_index', face)
    me.edges.foreach_get('vertices', edge)
    me.loops.foreach_get('edge_index', corner)
    co, tri, edge = co.reshape(-1, 3), tri.reshape(-1, 3), edge.reshape(-1, 2)
    lab = np.arange(len(co), dtype=np.int32)
    while True:
        low, new = np.minimum(lab[edge[:, 0]], lab[edge[:, 1]]), lab.copy()
        np.minimum.at(new, edge[:, 0], low)
        np.minimum.at(new, edge[:, 1], low)
        new = new[new]
        if np.array_equal(new, lab):
            break
        lab = new
    pieces, part = np.unique(lab[tri[:, 0]], return_inverse=True)
    count = np.bincount(part)
    mid = np.stack([np.bincount(part, co[tri][:, :, k].mean(1)) for k in range(3)], 1) / count[:, None]
    q = co[tri] - mid[part][:, None]
    volume = np.bincount(part, np.einsum('ij,ij->i', q[:, 0], np.cross(q[:, 1], q[:, 2])) / 6)
    lo, hi = np.full((len(pieces), 3), np.inf), np.full((len(pieces), 3), -np.inf)
    for k in range(3):
        np.minimum.at(lo, part, co[tri[:, k]])
        np.maximum.at(hi, part, co[tri[:, k]])
    box = np.prod(np.maximum(hi - lo, 0.002), 1)
    owner = np.searchsorted(pieces, lab[edge[:, 0]])
    owner = np.where(np.isin(lab[edge[:, 0]], pieces), owner, 0)
    single = np.bincount(corner, minlength=len(edge)) == 1
    free = np.bincount(owner, single, len(pieces)) / np.maximum(np.bincount(owner, minlength=len(pieces)), 1)
    bad = np.where(free < 0.02, volume < 0, volume < -0.3 * box)
    return np.unique(face[bad[part]])


def frames(P, up=None):
    """(tangente, normale, travers) le long d'une ligne, sans vrille ; up : normales voulues."""
    P = np.asarray(P, float)
    T = unit(np.gradient(P, axis=0))
    N = np.empty_like(P)
    if up is not None:
        up = np.broadcast_to(np.asarray(up, float), P.shape)
        N = unit(up - T * (up * T).sum(1, keepdims=True))
    else:
        n = np.array([0, 1.0, 0]) if abs(T[0][1]) < 0.9 else np.array([1.0, 0, 0])
        for i, t in enumerate(T):
            n = n - t * (n @ t)
            n = n / (np.linalg.norm(n) + 1e-9)
            N[i] = n
    return T, N, np.cross(T, N)


def arc_length(P):
    return np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])


def tube(bag, mat, points, radii, sides=8, n=0, flat=1.0, up=None, g0=0.0, g1=1.0, twist=0.0, ridge=0.0, caps=True, u0=0.0, ref=0.0, unit=False):
    """Tube ; S : mètres le long, V : mètres autour. ref : rayon de l'échantillon peint quand la
    matière est partagée (cordes de toutes tailles, même image) ; unit : S et V de 0 à 1 (tuile)."""
    P = spline(points, n) if n else np.asarray(points, float)
    R = spread(radii, len(P))
    T, N, B = frames(P, up)
    S = arc_length(P)
    a = np.arange(sides) / sides * math.tau
    rows = []
    for i in range(len(P)):
        r = R[i] * (1 + ridge * math.sin(i * 2.4))
        b = a + twist * S[i]
        rows.append(P[i] + r * (np.cos(b)[:, None] * N[i] + flat * np.sin(b)[:, None] * B[i]))
    k = ref / float(R.mean()) if ref else 1.0
    V = np.linspace(0, 1, sides + 1) * math.tau * float(R.mean()) * k
    grads = np.repeat(g0 + (g1 - g0) * S / max(S[-1], 1e-6), sides)
    if unit:
        S, V = S / max(S[-1], 1e-6), V / V[-1]
    bag.grid(mat, np.array(rows), S * k + u0, V, closed=True, caps=caps, grads=grads)
