"""Versions compilées (numba) des calculs lourds de troll/opus_lib.py et opus_peinture.py : mêmes
fonctions, mêmes résultats, trois à vingt fois plus vite. install() les met à la place des
anciennes ; volumes, bruits, dépliage et image des bêtes passent tous par ici. En plus :
Volume.loft, un tronc ou un membre dont la section change le long d'une ligne ; un rangement des
îlots et une occlusion à nous, qui remplacent ceux de Blender (25 et 45 s par bête)."""
import math

import bpy  # noqa: F401  (Blender d'abord : bmesh n'existe qu'après lui)
import numpy as np
from numba import njit, prange
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

import opus_lib as L
import opus_peinture as T

F = np.float32
_T, _GR, _JIT, _VAL = L._T, L._GR, L._JIT, L._VAL


# --- Bruits (sans verrou : L.pmap les répartit sur les fils) -------------------

@njit(nogil=True, fastmath=True, cache=True)
def _gnoise(p, seed, T_, G):
    n = len(p)
    out = np.empty(n, np.float32)
    s = seed * 57
    for q in range(n):
        x, y, z = p[q, 0], p[q, 1], p[q, 2]
        ix, iy, iz = math.floor(x), math.floor(y), math.floor(z)
        fx, fy, fz = x - ix, y - iy, z - iz
        ix, iy, iz = int(ix) + s, int(iy) + s, int(iz) + s
        ux = fx * fx * fx * (fx * (fx * 6 - 15) + 10)
        uy = fy * fy * fy * (fy * (fy * 6 - 15) + 10)
        uz = fz * fz * fz * (fz * (fz * 6 - 15) + 10)
        acc = 0.0
        for dx in range(2):
            hx = T_[(ix + dx) & 4095]
            wx = ux if dx else 1 - ux
            for dy in range(2):
                hy = T_[(hx + iy + dy) & 4095]
                wy = wx * (uy if dy else 1 - uy)
                for dz in range(2):
                    h = T_[(hy + iz + dz) & 4095]
                    w = wy * (uz if dz else 1 - uz)
                    acc += w * (G[h, 0] * (fx - dx) + G[h, 1] * (fy - dy) + G[h, 2] * (fz - dz))
        out[q] = acc * 1.7
    return out


def gnoise(p, seed=0):
    return _gnoise(np.ascontiguousarray(p, F), int(seed), _T, _GR)


@njit(nogil=True, fastmath=True, cache=True)
def _cells(q, seed, jitter, T_, J, V):
    n = len(q)
    d1o, d2o, ido = np.empty(n, np.float32), np.empty(n, np.float32), np.empty(n, np.float32)
    s = seed * 91
    for a in range(n):
        x, y, z = q[a, 0], q[a, 1], q[a, 2]
        ix, iy, iz = math.floor(x), math.floor(y), math.floor(z)
        fx, fy, fz = x - ix, y - iy, z - iz
        ix, iy, iz = int(ix) + s, int(iy) + s, int(iz) + s
        d1, d2, who = 81.0, 81.0, 0
        for dx in range(-1, 2):
            hx = T_[(ix + dx) & 4095]
            for dy in range(-1, 2):
                hy = T_[(hx + iy + dy) & 4095]
                for dz in range(-1, 2):
                    h = T_[(hy + iz + dz) & 4095]
                    ex = dx + 0.5 + (J[h, 0] - 0.5) * jitter - fx
                    ey = dy + 0.5 + (J[h, 1] - 0.5) * jitter - fy
                    ez = dz + 0.5 + (J[h, 2] - 0.5) * jitter - fz
                    d = ex * ex + ey * ey + ez * ez
                    if d < d1:
                        d2, d1, who = d1, d, h
                    elif d < d2:
                        d2 = d
        d1o[a], d2o[a], ido[a] = math.sqrt(d1), math.sqrt(d2), V[who]
    return d1o, d2o, ido


def cells(p, freq, seed=0, jitter=1.0):
    q = np.ascontiguousarray(np.asarray(p, F) * np.asarray(freq, F), F)
    return _cells(q, int(seed), float(jitter), _T, _JIT, _VAL)


@njit(nogil=True, fastmath=True, cache=True)
def _seg_dist(p, line):
    n, m = len(p), len(line)
    best, along = np.empty(n, np.float32), np.empty(n, np.float32)
    acc = np.zeros(m, np.float32)
    for k in range(1, m):
        acc[k] = acc[k - 1] + math.sqrt((line[k, 0] - line[k - 1, 0]) ** 2 + (line[k, 1] - line[k - 1, 1]) ** 2 + (line[k, 2] - line[k - 1, 2]) ** 2)
    for q in range(n):
        b, al = 1e9, 0.0
        for k in range(m - 1):
            ax, ay, az = line[k, 0], line[k, 1], line[k, 2]
            bx, by, bz = line[k + 1, 0] - ax, line[k + 1, 1] - ay, line[k + 1, 2] - az
            l2 = bx * bx + by * by + bz * bz + 1e-12
            x, y, z = p[q, 0] - ax, p[q, 1] - ay, p[q, 2] - az
            t = min(max((x * bx + y * by + z * bz) / l2, 0.0), 1.0)
            x, y, z = x - t * bx, y - t * by, z - t * bz
            d = x * x + y * y + z * z
            if d < b:
                b, al = d, acc[k] + t * (acc[k + 1] - acc[k])
        best[q], along[q] = math.sqrt(b), al
    return best, along


def seg_dist(p, line):
    return _seg_dist(np.ascontiguousarray(p, F), np.ascontiguousarray(line, F))


# --- Volumes ------------------------------------------------------------------

ADD, CUT, KEEP = 0, 1, 2
OPS = {'add': ADD, 'cut': CUT, 'keep': KEEP}


@njit(inline='always', fastmath=True)
def _mixd(a, b, k, op):
    if op == 1:
        h = max(k - abs(a + b), 0.0) / k
        return max(a, -b) + h * h * k * 0.25
    if op == 2:
        h = max(k - abs(a - b), 0.0) / k
        return max(a, b) + h * h * k * 0.25
    h = max(k - abs(a - b), 0.0) / k
    return min(a, b) - h * h * k * 0.25


@njit(parallel=True, fastmath=True, cache=True)
def _ell(d, ax, ay, az, i0, i1, j0, j1, k0, k1, c, R, r, k, op):
    r2 = np.array([1 / (r[0] * r[0]), 1 / (r[1] * r[1]), 1 / (r[2] * r[2])])
    deep = -min(r[0], r[1], r[2])
    for i in prange(i0, i1):
        x = ax[i] - c[0]
        for j in range(j0, j1):
            y = ay[j] - c[1]
            for l in range(k0, k1):
                z = az[l] - c[2]
                a = b = 0.0
                for m in range(3):
                    q = x * R[m, 0] + y * R[m, 1] + z * R[m, 2]
                    q2 = q * q * r2[m]
                    a += q2
                    b += q2 * r2[m]
                a = math.sqrt(a)
                near = a * (a - 1) / (math.sqrt(b) + 1e-6) if a > 0.02 else deep  # au centre, 0 / 0
                d[i, j, l] = _mixd(d[i, j, l], near, k, op)


@njit(parallel=True, fastmath=True, cache=True)
def _path(d, ax, ay, az, i0, i1, j0, j1, k0, k1, P, R, k, op, fl, ff):
    n = len(P)
    for i in prange(i0, i1):
        x = ax[i]
        for j in range(j0, j1):
            y = ay[j]
            for l in range(k0, k1):
                z = az[l]
                best = 1e9
                for m in range(n - 1):
                    bx, by, bz = P[m + 1, 0] - P[m, 0], P[m + 1, 1] - P[m, 1], P[m + 1, 2] - P[m, 2]
                    l2 = bx * bx + by * by + bz * bz + 1e-12
                    u, v, w = x - P[m, 0], y - P[m, 1], z - P[m, 2]
                    t = min(max((u * bx + v * by + w * bz) / l2, 0.0), 1.0)
                    u, v, w = u - t * bx, v - t * by, w - t * bz
                    q = u * u + v * v + w * w
                    rr = R[m] + (R[m + 1] - R[m]) * t
                    if ff < 1.0:
                        e = u * fl[0] + v * fl[1] + w * fl[2]
                        e = e * e
                        a0 = math.sqrt(q + e * (1 / ff ** 2 - 1))
                        a1 = math.sqrt(q + e * (1 / ff ** 4 - 1)) + 1e-6
                        dd = (a0 - rr) * a0 / a1
                    else:
                        dd = math.sqrt(q) - rr
                    if dd < best:
                        best = dd
                d[i, j, l] = _mixd(d[i, j, l], best, k, op)


@njit(parallel=True, fastmath=True, cache=True)
def _loft(d, ax, ay, az, i0, i1, j0, j1, k0, k1, P, U, W, R, k, op):
    n = len(P)
    for i in prange(i0, i1):
        x = ax[i]
        for j in range(j0, j1):
            y = ay[j]
            for l in range(k0, k1):
                z = az[l]
                best = 1e9
                for m in range(n - 1):
                    bx, by, bz = P[m + 1, 0] - P[m, 0], P[m + 1, 1] - P[m, 1], P[m + 1, 2] - P[m, 2]
                    l2 = bx * bx + by * by + bz * bz + 1e-12
                    qx, qy, qz = x - P[m, 0], y - P[m, 1], z - P[m, 2]
                    t = min(max((qx * bx + qy * by + qz * bz) / l2, 0.0), 1.0)
                    qx, qy, qz = qx - t * bx, qy - t * by, qz - t * bz
                    ux, uy, uz = U[m, 0] + (U[m + 1, 0] - U[m, 0]) * t, U[m, 1] + (U[m + 1, 1] - U[m, 1]) * t, U[m, 2] + (U[m + 1, 2] - U[m, 2]) * t
                    wx, wy, wz = W[m, 0] + (W[m + 1, 0] - W[m, 0]) * t, W[m, 1] + (W[m + 1, 1] - W[m, 1]) * t, W[m, 2] + (W[m + 1, 2] - W[m, 2]) * t
                    u, w = qx * ux + qy * uy + qz * uz, qx * wx + qy * wy + qz * wz
                    side = R[m, 0] + (R[m + 1, 0] - R[m, 0]) * t
                    top = R[m, 1] + (R[m + 1, 1] - R[m, 1]) * t if u > 0 else R[m, 2] + (R[m + 1, 2] - R[m, 2]) * t
                    a2 = max(qx * qx + qy * qy + qz * qz - u * u - w * w, 0.0)
                    small = min(side, top)
                    a = math.sqrt((u / top) ** 2 + (w / side) ** 2 + a2 / (small * small))
                    if a > 0.02:
                        b = math.sqrt(u * u / top ** 4 + w * w / side ** 4 + a2 / small ** 4)
                        dd = a * (a - 1) / (b + 1e-9)
                    else:
                        dd = -small
                    if dd < best:
                        best = dd
                d[i, j, l] = _mixd(d[i, j, l], best, k, op)


@njit(nogil=True, fastmath=True, cache=True)
def _value(d, ax, ay, az, p, out):
    nx, ny, nz = len(ax), len(ay), len(az)
    for q in range(len(p)):
        x, y, z = p[q, 0], p[q, 1], p[q, 2]
        i = min(max(np.searchsorted(ax, x, 'right') - 1, 0), nx - 2)
        j = min(max(np.searchsorted(ay, y, 'right') - 1, 0), ny - 2)
        k = min(max(np.searchsorted(az, z, 'right') - 1, 0), nz - 2)
        fx = min(max((x - ax[i]) / (ax[i + 1] - ax[i]), 0.0), 1.0)
        fy = min(max((y - ay[j]) / (ay[j + 1] - ay[j]), 0.0), 1.0)
        fz = min(max((z - az[k]) / (az[k + 1] - az[k]), 0.0), 1.0)
        a = (d[i, j, k] * (1 - fz) + d[i, j, k + 1] * fz) * (1 - fy) + (d[i, j + 1, k] * (1 - fz) + d[i, j + 1, k + 1] * fz) * fy
        b = (d[i + 1, j, k] * (1 - fz) + d[i + 1, j, k + 1] * fz) * (1 - fy) + (d[i + 1, j + 1, k] * (1 - fz) + d[i + 1, j + 1, k + 1] * fz) * fy
        out[q] = a * (1 - fx) + b * fx


class Volume(L.Field):
    """opus_lib.Field, dont les formes et la lecture sont compilées."""

    def copy(self):
        out = Volume(*self.ax)
        out.d = self.d.copy()
        return out

    def _span(self, lo, hi):
        w = self.window(lo, hi)
        return None if w is None else tuple(v for s in w[0] for v in (s.start, s.stop))

    def ell(self, c, r, k=0.03, rot=None, op='add', both=False):
        if both:
            self.ell((-c[0], c[1], c[2]), r, k, (rot[0], -rot[1], -rot[2]) if rot else None, op)
        c, r = np.asarray(c, float), np.asarray(r, float)
        if r.ndim == 0:
            r = np.full(3, float(r))
        R = (L.turn(*rot) if rot else np.eye(3)).T
        ext = np.sqrt(((R * r[:, None]) ** 2).sum(0)) + k * 1.2 + 0.012
        s = self._span(c - ext, c + ext)
        if s:
            _ell(self.d, *self.ax, *s, c, np.ascontiguousarray(R), r, max(k, 1e-5), OPS[op])

    def path(self, points, radii, k=0.02, n=20, op='add', flat=None, both=False):
        if both:
            m = np.array([-1, 1, 1])
            self.path(np.asarray(points) * m, radii, k, n, op, (np.asarray(flat[0]) * m, flat[1]) if flat else None)
        P = L.spline(points, n)
        R = L.spread(radii, n)
        pad = float(R.max()) + k * 1.2 + 0.012
        s = self._span(P.min(0) - pad, P.max(0) + pad)
        if s:
            fl, ff = (L.unit(flat[0]), float(flat[1])) if flat else (np.zeros(3), 1.0)
            _path(self.d, *self.ax, *s, np.ascontiguousarray(P), np.ascontiguousarray(R), max(k, 1e-5), OPS[op], fl, ff)

    def loft(self, points, side, top, bottom=None, k=0.02, n=24, op='add', up=(0, 1, 0)):
        """Volume de section variable le long d'une courbe : demi-largeur side, hauteur au-dessus
        top et au-dessous bottom de la ligne (listes réparties, en mètres). up : le dessus."""
        P = L.spline(points, n)
        R = np.stack([L.spread(v, n) for v in (side, top, top if bottom is None else bottom)], 1)
        _, U, W = L.frames(P, up)
        pad = float(R.max()) + k * 1.2 + 0.012
        s = self._span(P.min(0) - pad, P.max(0) + pad)
        if s:
            _loft(self.d, *self.ax, *s, *(np.ascontiguousarray(v) for v in (P, U, W, R)), max(k, 1e-5), OPS[op])

    def coque(self, G, k=0.02, op='add'):
        """Volume fermé donné par sa peau : G (sections, points, 3), sections fermées sur elles-mêmes,
        resserrées aux deux bouts, points serrés (2 à 3 mm). Pour une forme qu'aucun boudin ne donne."""
        G = np.asarray(G, float)
        flat = G.reshape(-1, 3)
        du = np.gradient(G, axis=0)
        dv = np.roll(G, -1, 1) - np.roll(G, 1, 1)
        nor = np.cross(du, dv).reshape(-1, 3)
        ln = np.linalg.norm(nor, axis=1)
        keep = ln > 1e-12
        flat, nor = flat[keep], nor[keep] / ln[keep][:, None]
        mid = G.mean(1).repeat(G.shape[1], 0)[keep]
        if ((flat - mid) * nor).sum() < 0:
            nor = -nor
        pad = 0.05 + k * 1.2
        w = self.window(flat.min(0) - pad, flat.max(0) + pad)
        if w is None:
            return
        P = np.stack([v.ravel() for v in np.meshgrid(*(self.ax[i][s] for i, s in enumerate(w[0])), indexing='ij')], 1)
        far, i = cKDTree(flat).query(P, workers=-1)
        d = ((P - flat[i]) * nor[i]).sum(1)
        d = np.where(far > 0.02, np.sign(d) * far, d)
        self.blend(w[0], d.reshape([s.stop - s.start for s in w[0]]).astype(F), k, op)

    def value(self, p):
        p = np.ascontiguousarray(np.asarray(p, F).reshape(-1, 3))

        def at(q):
            out = np.empty(len(q), F)
            _value(self.d, *self.ax, np.ascontiguousarray(q), out)
            return out
        return L.pmap(at, p)


# --- Image : triangles -> points ------------------------------------------------

@njit(fastmath=True, cache=True)
def _rast(X, Y, base, size, best, tid, bary):
    for k in range(len(X)):
        x0f, x1f, x2f = X[k, 0], X[k, 1], X[k, 2]
        y0f, y1f, y2f = Y[k, 0], Y[k, 1], Y[k, 2]
        area = (x1f - x0f) * (y2f - y0f) - (x2f - x0f) * (y1f - y0f)
        if abs(area) < 1e-6:
            continue
        x0, x1 = max(int(min(x0f, x1f, x2f) - 1.5), 0), min(int(max(x0f, x1f, x2f) + 2.5), size)
        y0, y1 = max(int(min(y0f, y1f, y2f) - 1.5), 0), min(int(max(y0f, y1f, y2f) + 2.5), size)
        e0 = abs(area) / max(math.hypot(x2f - x1f, y2f - y1f), 1e-6)
        e1 = abs(area) / max(math.hypot(x2f - x0f, y2f - y0f), 1e-6)
        e2 = abs(area) / max(math.hypot(x1f - x0f, y1f - y0f), 1e-6)
        for y in range(y0, y1):
            gy = y + 0.5
            for x in range(x0, x1):
                gx = x + 0.5
                w1 = ((gx - x0f) * (y2f - y0f) - (x2f - x0f) * (gy - y0f)) / area
                w2 = ((x1f - x0f) * (gy - y0f) - (gx - x0f) * (y1f - y0f)) / area
                d = min((1 - w1 - w2) * e0, w1 * e1, w2 * e2)
                if d > best[y, x]:
                    best[y, x] = min(d, 0.01)
                    tid[y, x] = base + k
                    bary[y, x, 0], bary[y, x, 1] = w1, w2


def raster(objects, size):
    best = np.full((size, size), -1.3, F)
    tid = np.full((size, size), -1, np.int32)
    bary = np.zeros((size, size, 2), F)
    data, base = [], 0
    for index, ob in enumerate(objects):
        me = ob.data
        me.calc_loop_triangles()
        t = len(me.loop_triangles)
        tl, tv = np.empty(t * 3, np.int32), np.empty(t * 3, np.int32)
        me.loop_triangles.foreach_get('loops', tl)
        me.loop_triangles.foreach_get('vertices', tv)
        tl, tv = tl.reshape(t, 3), tv.reshape(t, 3)
        uv = np.empty(len(me.loops) * 2, F)
        me.uv_layers['UVMap'].uv.foreach_get('vector', uv)
        uv = uv.reshape(-1, 2)[tl].astype(np.float64)
        data.append((index, base, t, tl, tv))
        _rast(uv[:, :, 0] * size, (1 - uv[:, :, 1]) * size, base, size, best, tid, bary)
        base += t
    return tid, bary, data


@njit(fastmath=True, cache=True)
def _under(uv, co, way, size):
    n = len(uv)
    owner = np.full((size, size), -1, np.int32)
    where = np.zeros((size, size, 3), np.float32)
    back = np.zeros(n, np.bool_)
    for k in range(n):
        x0f, x1f, x2f = uv[k, 0, 0], uv[k, 1, 0], uv[k, 2, 0]
        y0f, y1f, y2f = uv[k, 0, 1], uv[k, 1, 1], uv[k, 2, 1]
        area = (x1f - x0f) * (y2f - y0f) - (x2f - x0f) * (y1f - y0f)
        if abs(area) < 0.2:
            continue
        x0, x1 = max(int(min(x0f, x1f, x2f)), 0), min(int(max(x0f, x1f, x2f)) + 1, size)
        y0, y1 = max(int(min(y0f, y1f, y2f)), 0), min(int(max(y0f, y1f, y2f)) + 1, size)
        for y in range(y0, y1):
            for x in range(x0, x1):
                gx, gy = x + 0.5, y + 0.5
                w1 = ((gx - x0f) * (y2f - y0f) - (x2f - x0f) * (gy - y0f)) / area
                w2 = ((x1f - x0f) * (gy - y0f) - (gx - x0f) * (y1f - y0f)) / area
                if w1 <= 0 or w2 <= 0 or w1 + w2 >= 1:
                    continue
                sx = co[k, 0, 0] + w1 * (co[k, 1, 0] - co[k, 0, 0]) + w2 * (co[k, 2, 0] - co[k, 0, 0])
                sy = co[k, 0, 1] + w1 * (co[k, 1, 1] - co[k, 0, 1]) + w2 * (co[k, 2, 1] - co[k, 0, 1])
                sz = co[k, 0, 2] + w1 * (co[k, 1, 2] - co[k, 0, 2]) + w2 * (co[k, 2, 2] - co[k, 0, 2])
                o = owner[y, x]
                front = True
                if o >= 0:
                    gx3, gy3, gz3 = sx - where[y, x, 0], sy - where[y, x, 1], sz - where[y, x, 2]
                    if gx3 * gx3 + gy3 * gy3 + gz3 * gz3 > 0.006 ** 2:
                        nx, ny, nz = way[k, 0] + way[o, 0], way[k, 1] + way[o, 1], way[k, 2] + way[o, 2]
                        if gx3 * nx + gy3 * ny + gz3 * nz < 0:
                            back[k] = True
                            front = False
                        else:
                            back[o] = True
                if front:
                    owner[y, x] = k
                    where[y, x, 0], where[y, x, 1], where[y, x, 2] = sx, sy, sz
    return back


def hidden(ob, real, chosen, size=1100):
    me = ob.data
    me.calc_loop_triangles()
    t = len(me.loop_triangles)
    tl, tv, tp = (np.empty(k, np.int32) for k in (t * 3, t * 3, t))
    me.loop_triangles.foreach_get('loops', tl)
    me.loop_triangles.foreach_get('vertices', tv)
    me.loop_triangles.foreach_get('polygon_index', tp)
    uv = np.empty(len(me.loops) * 2, F)
    me.uv_layers['UVMap'].uv.foreach_get('vector', uv)
    keep = np.nonzero(chosen[tp])[0]
    uv = (uv.reshape(-1, 2)[tl.reshape(t, 3)[keep]] * size).astype(np.float64)
    co = real.reshape(-1, 3)[tv.reshape(t, 3)[keep]].astype(np.float64)
    way = L.unit(np.cross(co[:, 1] - co[:, 0], co[:, 2] - co[:, 0]))
    out = np.zeros(len(me.polygons), bool)
    if len(keep):
        out[tp[keep[_under(uv, co, way, size)]]] = True
    return out


# --- Rangement des îlots dans l'image ----------------------------------------------
# Blender met 25 s à ranger une bête ; ici : une grille, les plus grands îlots d'abord, chacun à la
# première place libre, dans deux sens.

CELLS = 1024  # la grille ; un îlot garde une case d'écart avec ses voisins

@njit(fastmath=True, cache=True)
def _boxes(uv, isl, count):
    """Angle qui donne à chaque îlot la plus petite boîte."""
    best, angle = np.full(count, 1e18), np.zeros(count)
    for k in range(30):
        a = k * math.pi / 60
        c, s = math.cos(a), math.sin(a)
        lo, hi = np.full((count, 2), 1e18), np.full((count, 2), -1e18)
        for q in range(len(uv)):
            i = isl[q]
            x, y = uv[q, 0] * c - uv[q, 1] * s, uv[q, 0] * s + uv[q, 1] * c
            lo[i, 0], hi[i, 0] = min(lo[i, 0], x), max(hi[i, 0], x)
            lo[i, 1], hi[i, 1] = min(lo[i, 1], y), max(hi[i, 1], y)
        for i in range(count):
            area = (hi[i, 0] - lo[i, 0]) * (hi[i, 1] - lo[i, 1])
            if area < best[i] * 0.999:
                best[i], angle[i] = area, a
    return angle


@njit(fastmath=True, cache=True)
def _stamp(tri, w, h):
    """Cases touchées par les triangles d'un îlot (en cases), élargies d'une case."""
    m = np.zeros((h, w), np.uint8)
    for k in range(len(tri)):
        x0f, x1f, x2f = tri[k, 0, 0], tri[k, 1, 0], tri[k, 2, 0]
        y0f, y1f, y2f = tri[k, 0, 1], tri[k, 1, 1], tri[k, 2, 1]
        area = (x1f - x0f) * (y2f - y0f) - (x2f - x0f) * (y1f - y0f)
        x0, x1 = max(int(min(x0f, x1f, x2f) - 1), 0), min(int(max(x0f, x1f, x2f) + 2), w)
        y0, y1 = max(int(min(y0f, y1f, y2f) - 1), 0), min(int(max(y0f, y1f, y2f) + 2), h)
        if abs(area) < 1e-9:
            m[y0:y1, x0:x1] = 1
            continue
        e0 = abs(area) / max(math.hypot(x2f - x1f, y2f - y1f), 1e-9)
        e1 = abs(area) / max(math.hypot(x2f - x0f, y2f - y0f), 1e-9)
        e2 = abs(area) / max(math.hypot(x1f - x0f, y1f - y0f), 1e-9)
        for y in range(y0, y1):
            for x in range(x0, x1):
                gx, gy = x + 0.5, y + 0.5
                w1 = ((gx - x0f) * (y2f - y0f) - (x2f - x0f) * (gy - y0f)) / area
                w2 = ((x1f - x0f) * (gy - y0f) - (gx - x0f) * (y1f - y0f)) / area
                if min((1 - w1 - w2) * e0, w1 * e1, w2 * e2) > -1.25:
                    m[y, x] = 1
    return m


@njit(fastmath=True, cache=True)
def _edge(m):
    """Cases du bord d'un tampon : elles suffisent à tester une place."""
    h, w = m.shape
    out = []
    for y in range(h):
        for x in range(w):
            if m[y, x] and (y == 0 or x == 0 or y == h - 1 or x == w - 1 or not (m[y - 1, x] and m[y + 1, x] and m[y, x - 1] and m[y, x + 1])):
                out.append((y, x))
    a = np.empty((len(out), 2), np.int32)
    order = np.arange(len(out)) * 7919 % max(len(out), 1) if len(out) % 7919 else np.arange(len(out))
    for i in range(len(out)):
        a[i, 0], a[i, 1] = out[order[i]]
    return a


@njit(fastmath=True, cache=True)
def _spot(full, e, w, h, limit):
    """Première place libre (la plus basse), avant la ligne limit."""
    n = full.shape[0]
    step = 1 if len(e) < 160 else 2
    for y in range(0, min(n - h, limit) + 1, step):
        x = 0
        while x <= n - w:
            ok = True
            for k in range(len(e)):
                if full[y + e[k, 0], x + e[k, 1]]:
                    ok = False
                    break
            if ok:
                return y, x
            x += step
    return -1, -1


@njit(fastmath=True, cache=True)
def _place(tri, start, order, scale, cells):
    """Range tous les îlots à cette échelle ; rend (réussi, position et sens de chacun)."""
    full = np.zeros((cells, cells), np.uint8)
    at = np.zeros((len(order), 3))
    for i in order:
        t = tri[start[i]:start[i + 1]] * scale
        found = (cells + 1, 0, 0)
        keep = np.zeros((1, 1), np.uint8)
        for way in range(2):
            q = t.copy()
            if way:
                q[:, :, 0], q[:, :, 1] = -t[:, :, 1], t[:, :, 0].copy()
            lx, ly = q[:, :, 0].min(), q[:, :, 1].min()
            q[:, :, 0] -= lx - 1.5
            q[:, :, 1] -= ly - 1.5
            w, h = int(q[:, :, 0].max() + 2.5), int(q[:, :, 1].max() + 2.5)
            if w > cells or h > cells:
                continue
            m = _stamp(q, w, h)
            y, x = _spot(full, _edge(m), w, h, found[0] - 1)
            if y >= 0 and y < found[0]:
                found = (y, x, way)
                keep = m
                at[i, 0], at[i, 1], at[i, 2] = x + 1.5 - lx, y + 1.5 - ly, way
        if found[0] > cells:
            return False, at
        for y in range(keep.shape[0]):
            for x in range(keep.shape[1]):
                if keep[y, x]:
                    full[found[0] + y, found[1] + x] = 1
    return True, at


def _labels(me):
    """Numéro d'îlot de chaque coin : même sommet et même point du dépliage, même îlot."""
    nl = len(me.loops)
    uv, vi = np.empty(nl * 2, F), np.empty(nl, np.int32)
    me.uv_layers['UVMap'].uv.foreach_get('vector', uv)
    me.loops.foreach_get('vertex_index', vi)
    uv = np.round(uv.reshape(-1, 2) * 20000).astype(np.int64)
    _, node = np.unique(np.stack([vi.astype(np.int64), uv[:, 0], uv[:, 1]], 1), axis=0, return_inverse=True)
    node = node.ravel()
    me.calc_loop_triangles()
    tl = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get('loops', tl)
    tl = tl.reshape(-1, 3)
    lab = _join(node[tl].astype(np.int64), int(node.max()) + 1)
    names, isl = np.unique(lab[node], return_inverse=True)
    return isl.ravel(), tl, len(names)


@njit(cache=True)
def _join(tri, n):
    up = np.arange(n)
    for k in range(len(tri)):
        for a, b in ((0, 1), (1, 2)):
            i, j = tri[k, a], tri[k, b]
            while up[i] != i:
                up[i] = up[up[i]]
                i = up[i]
            while up[j] != j:
                up[j] = up[up[j]]
                j = up[j]
            if i != j:
                up[max(i, j)] = min(i, j)
    for i in range(n):
        j = i
        while up[j] != j:
            j = up[j]
        up[i] = j
    return up


def unwrap(obs, density, regions=None, limit=62, margin=0.0011):
    """opus_peinture.unwrap, rangée par la grille ci-dessus."""
    free = [ob for ob in obs if 'param' not in ob.data.uv_layers]
    for ob in obs:
        me = ob.data
        if 'UVMap' not in me.uv_layers:
            me.uv_layers.new(name='UVMap')
            if 'param' in me.uv_layers:
                flat = np.empty(len(me.loops) * 2, F)
                me.uv_layers['param'].uv.foreach_get('vector', flat)
                me.uv_layers['UVMap'].uv.foreach_set('vector', flat)
        me.uv_layers.active = me.uv_layers['UVMap']
    T._project(free, regions, limit)
    labels = [_labels(ob.data) for ob in obs]
    T._islands(obs, density)
    uvs, isl, tris, owner, base, corner = [], [], [], [], 0, 0
    for ob, (lab, tl, count) in zip(obs, labels):
        uv = np.empty(len(ob.data.loops) * 2, F)
        ob.data.uv_layers['UVMap'].uv.foreach_get('vector', uv)
        uvs.append(uv.reshape(-1, 2).astype(float))
        isl.append(lab + base)
        tris.append(tl + corner)
        owner.append(lab[tl[:, 0]] + base)
        base += count
        corner += len(lab)
    uv, isl, tris, owner = np.concatenate(uvs), np.concatenate(isl), np.concatenate(tris), np.concatenate(owner)
    a = _boxes(uv, isl, base)[isl]
    uv = np.stack([uv[:, 0] * np.cos(a) - uv[:, 1] * np.sin(a), uv[:, 0] * np.sin(a) + uv[:, 1] * np.cos(a)], 1)
    order = np.argsort(owner, kind='stable')
    tri = np.ascontiguousarray(uv[tris[order]])
    start = np.concatenate([[0], np.cumsum(np.bincount(owner, minlength=base))])
    d, e = tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
    area = np.abs(d[:, 0] * e[:, 1] - d[:, 1] * e[:, 0]).sum() / 2
    size = np.zeros(base)
    for k in range(2):
        lo, hi = np.full(base, 1e18), np.full(base, -1e18)
        np.minimum.at(lo, isl, uv[:, k])
        np.maximum.at(hi, isl, uv[:, k])
        size = np.maximum(size, hi - lo)
    by_size = np.argsort(-size)
    scale = min(math.sqrt(0.86 / area), 0.985 / size.max()) * CELLS
    for _ in range(40):
        done, at = _place(tri, start, by_size, scale, CELLS)
        if done:
            break
        scale *= 0.965
    q = uv * scale
    turned = at[isl, 2] > 0.5
    q = np.where(turned[:, None], np.stack([-q[:, 1], q[:, 0]], 1), q)
    q = (q + at[isl, :2]) / CELLS
    k = 0
    for ob in obs:
        n = len(ob.data.loops)
        ob.data.uv_layers['UVMap'].uv.foreach_set('vector', q[k:k + n].astype(F).ravel())
        k += n


# --- Occlusion ------------------------------------------------------------------------
# Cycles met 45 s par bête ; ici : des cases pleines là où passe la maille, et des rayons qui les
# traversent depuis chaque point de l'image.

@njit(fastmath=True, cache=True)
def _fill_cells(tri, lo, cell, dims, solid):
    for k in range(len(tri)):
        a, b, c = tri[k, 0], tri[k, 1], tri[k, 2]
        long_ = 0.0
        for u, v in ((a, b), (b, c), (c, a)):
            long_ = max(long_, math.sqrt((u[0] - v[0]) ** 2 + (u[1] - v[1]) ** 2 + (u[2] - v[2]) ** 2))
        n = int(long_ / (cell * 0.45)) + 1
        for i in range(n + 1):
            for j in range(n + 1 - i):
                s, t = i / n, j / n
                x = a[0] + (b[0] - a[0]) * s + (c[0] - a[0]) * t
                y = a[1] + (b[1] - a[1]) * s + (c[1] - a[1]) * t
                z = a[2] + (b[2] - a[2]) * s + (c[2] - a[2]) * t
                solid[int((x - lo[0]) / cell), int((y - lo[1]) / cell), int((z - lo[2]) / cell)] = 1


@njit(parallel=True, fastmath=True, cache=True)
def _shade(P, N, solid, lo, cell, dirs, reach):
    n, m = len(P), len(dirs)
    nx, ny, nz = solid.shape
    out = np.empty(n, np.float32)
    for q in prange(n):
        a, b, c = N[q, 0], N[q, 1], N[q, 2]
        r = math.sqrt(a * a + b * b + c * c) + 1e-9
        a, b, c = a / r, b / r, c / r
        if abs(b) < 0.9:                                  # repère tangent
            ux, uy, uz = c, 0.0, -a
        else:
            ux, uy, uz = 0.0, -c, b
        r = math.sqrt(ux * ux + uy * uy + uz * uz) + 1e-9
        ux, uy, uz = ux / r, uy / r, uz / r
        vx, vy, vz = b * uz - c * uy, c * ux - a * uz, a * uy - b * ux
        spin = ((q * 1103515245 + 12345) & 0x7fffffff) / 0x7fffffff * math.tau
        cs, sn = math.cos(spin), math.sin(spin)
        up, free = 1.7, False
        while up < 5.5:                                   # au creux d'un pli, le premier pas tombe dans la matière
            ox, oy, oz = P[q, 0] + a * cell * up, P[q, 1] + b * cell * up, P[q, 2] + c * cell * up
            i, j, l = int((ox - lo[0]) / cell), int((oy - lo[1]) / cell), int((oz - lo[2]) / cell)
            if i < 0 or j < 0 or l < 0 or i >= nx or j >= ny or l >= nz or not solid[i, j, l]:
                free = True
                break
            up += 0.7
        if not free:                                      # caché : sombre, sans faire de tache noire au bord
            out[q] = 0.30
            continue
        hits = 0.0
        for k in range(m):
            e, f, g = dirs[k, 0] * cs - dirs[k, 1] * sn, dirs[k, 0] * sn + dirs[k, 1] * cs, dirs[k, 2]
            dx, dy, dz = ux * e + vx * f + a * g, uy * e + vy * f + b * g, uz * e + vz * f + c * g
            j1, j2 = (k * 0.7548776662 + spin) % 1.0 - 0.5, (k * 0.5698402910 + spin * 3.7) % 1.0 - 0.5
            sx, sy, sz = ox + (ux * j1 + vx * j2) * cell * 1.5, oy + (uy * j1 + vy * j2) * cell * 1.5, oz + (uz * j1 + vz * j2) * cell * 1.5   # départs éparpillés : sans eux, l'ombre dessine les cases
            t = 0.0
            while t < reach:
                i, j, l = int((sx + dx * t - lo[0]) / cell), int((sy + dy * t - lo[1]) / cell), int((sz + dz * t - lo[2]) / cell)
                if i < 0 or j < 0 or l < 0 or i >= nx or j >= ny or l >= nz:
                    break
                if solid[i, j, l]:
                    hits += 1.0 - 0.35 * (t / reach)
                    break
                t += cell * (0.8 + 0.8 * t / reach)
        out[q] = 1.0 - hits / m
    return out


def bake_ao(groups, size, samples, distance):
    """Part de ciel visible en chaque point de l'image ; chaque pièce est seule."""
    solo, home = [], []
    for g, obs in enumerate(groups):
        for ob in obs:
            if not ob.get('shared'):
                solo.append(ob)
                home.append(g)
    tid, bary, data = raster(solo, size)
    iy, ix = np.nonzero(tid >= 0)
    tri, w = tid[iy, ix], bary[iy, ix]
    W = np.clip(np.stack([1 - w[:, 0] - w[:, 1], w[:, 0], w[:, 1]], 1), 0, 1)
    W /= W.sum(1, keepdims=True)
    out = np.ones((size, size), F)
    m = 28
    z = 1 - (np.arange(m) + 0.5) / m
    z = np.sqrt(z)                                        # réparties en cosinus
    a = np.arange(m) * 2.399963
    dirs = np.stack([np.sqrt(1 - z * z) * np.cos(a), np.sqrt(1 - z * z) * np.sin(a), z], 1)
    cell = max(distance / 60, 0.0016)
    for g, obs in enumerate(groups):
        soup = []
        for ob in obs:
            if ob.name.startswith('meches_') or ob.material_slots[0].material.name.startswith('lueur_'):
                continue                                  # le poil laisse passer le jour ; ce qui luit n'assombrit pas ses bords
            me = ob.data
            me.calc_loop_triangles()
            tv = np.empty(len(me.loop_triangles) * 3, np.int32)
            me.loop_triangles.foreach_get('vertices', tv)
            soup.append(L.points(ob)[tv.reshape(-1, 3)])
        soup = np.ascontiguousarray(np.concatenate(soup).astype(np.float64))
        lo = soup.reshape(-1, 3).min(0) - cell * 2
        dims = ((soup.reshape(-1, 3).max(0) - lo) / cell).astype(int) + 3
        fine = cell
        while dims.prod() > 1.2e8:
            fine *= 1.25
            dims = ((soup.reshape(-1, 3).max(0) - lo) / fine).astype(int) + 3
        solid = np.zeros(tuple(dims), np.uint8)
        _fill_cells(soup, lo, fine, dims, solid)
        for (index, base, count, tl, tv), ob, h in zip(data, solo, home):
            if h != g or ob.name.startswith('nuancier_'):
                continue
            s = np.nonzero((tri >= base) & (tri < base + count))[0]
            if len(s) == 0:
                continue
            P, N, _, _, _ = T._corner_data(ob, tl, tv, tri[s] - base, W[s])
            out[iy[s], ix[s]] = _shade(np.ascontiguousarray(P.astype(F)), np.ascontiguousarray(N.astype(F)), solid, lo, fine, dirs, distance)
    seen = (tid >= 0).astype(F)                           # le grain des rayons et les cases s'effacent
    soft = gaussian_filter(out * seen, 1.6) / np.maximum(gaussian_filter(seen, 1.6), 1e-3)
    return np.where(tid >= 0, soft, 1.0).astype(F)


def install():
    """Remplace les versions lentes ; à appeler une fois, avant tout."""
    L.gnoise, L.cells, L.seg_dist, L.Field = gnoise, cells, seg_dist, Volume
    T._raster, T._hidden, T.unwrap, T.bake_ao = raster, hidden, unwrap, bake_ao


install()
