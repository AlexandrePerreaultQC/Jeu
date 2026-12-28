"""Ronces et roses des chevaliers d'Opus : tiges à épines crochues, feuilles à folioles, fleurs
pétale par pétale, fruits qui rougeoient. Tout est en pièces paramétrées (Kitbag), à deux faces.

Tuiles attendues : 'ronce' (S le long, V autour, au rayon REF), 'epine', 'feuille', 'petale'
(S du pied à la pointe, V en travers, de 0 à 1).
"""
import math
import random

import numpy as np

import opus_atours as K
import opus_lib as L

F = np.float32
REF = 0.010  # rayon de la tige de l'échantillon peint


def sheet(bag, mat, P, S, V, thick=0.0010):
    """Feuille mince à deux faces : P (n, m, 3)."""
    P = np.asarray(P, float)
    N = L.unit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)))
    bag.nappe(mat, P + N * thick, np.asarray(S, float), np.asarray(V, float))
    bag.nappe(mat, (P - N * thick)[:, ::-1], np.asarray(S, float)[:, ::-1], np.asarray(V, float)[::-1])


def thorn(bag, at, out, down, size, mat='epine'):
    """Épine crochue, un peu tournée vers le pied de la tige (down)."""
    o, d = L.unit(out), np.asarray(down, float)
    d = L.unit(d - o * (d @ o))
    s = np.cross(o, d)
    base = [np.asarray(at) - o * size * 0.10 + size * q for q in (d * 0.42, -d * 0.36 + s * 0.17, -d * 0.36 - s * 0.17)]
    mid = [np.asarray(at) + o * size * 0.52 + size * q for q in (d * 0.20, -d * 0.02 + s * 0.080, -d * 0.02 - s * 0.080)]
    tip = np.asarray(at) + o * size * 0.95 + d * size * 0.26
    faces, uv = [], []
    for i in range(3):
        j = (i + 1) % 3
        faces += [(i, j, 3 + j, 3 + i), (3 + i, 3 + j, 6)]
        a, b = i / 3, (i + 1) / 3
        uv += [(0.0, a), (0.0, b), (0.55, b), (0.55, a), (0.55, a), (0.55, b), (1.0, (a + b) / 2)]
    V = np.array(base + mid + [tip])
    f = faces[0]
    if np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]) @ (V[f[0]] - np.mean(base, 0)) < 0:
        faces = [f[::-1] for f in faces]
        uv2, k = [], 0
        for f in faces:
            uv2 += uv[k:k + len(f)][::-1]
            k += len(f)
        uv = uv2
    bag.add(mat, V, faces, uv)


def sprig(bag, at, way, up, size, count=5, seed=1, mat='feuille', stem='ronce'):
    """Feuille de rosier : une foliole au bout, les autres par paires."""
    g = random.Random(seed)
    d, n = L.unit(way), np.asarray(up, float)
    n = L.unit(n - d * (n @ d))
    s = np.cross(d, n)
    at = np.asarray(at, float)
    L.tube(bag, stem, [at, at + d * size * 0.48 - n * size * 0.02, at + d * size * 0.90 - n * size * 0.08], [0.0019, 0.0010], 3, n=3, ref=REF)
    spots = [(1.0, 0.0, 1.0)] + [(0.66, k, 0.86) for k in (-1, 1)] + ([(0.32, k, 0.68) for k in (-1, 1)] if count > 3 else [])
    for along, side, big in spots:
        p = at + d * size * along * 0.86 - n * size * 0.10 * along * along
        w = L.unit(d * (1.0 if side == 0 else 0.42) + s * side * 0.92 - n * g.uniform(0.02, 0.24))
        K.leaf(bag, mat, p, w, n + s * g.uniform(-0.25, 0.25), size * 0.56 * big * g.uniform(0.9, 1.12), size * 0.38 * big, g.uniform(0.10, 0.26), g, g.uniform(0.05, 0.22))


def rose(bag, mat, at, normal, r, seed=1, rings=((1.0, 6, 1.30), (0.76, 5, 0.92), (0.54, 4, 0.52)), rows=4, cols=4, sepals=True, green='feuille'):
    """Rose ouverte de rayon r : rangs de pétales (part du rayon, nombre, ouverture depuis l'axe)."""
    g = random.Random(seed)
    n = L.unit(normal)
    u = L.unit(np.cross(n, [0.31, 0.2, 0.93]))
    w = np.cross(n, u)
    at = np.asarray(at, float)
    for i, (q, count, wide) in enumerate(rings):
        for k in range(count):
            a = math.tau * (k + 0.5 * i) / count + g.uniform(-0.12, 0.12)
            o, t = math.cos(a) * u + math.sin(a) * w, -math.sin(a) * u + math.cos(a) * w
            ln = r * q * g.uniform(0.92, 1.10)
            half = min(ln * math.sin(math.pi / count) * 1.45, ln * 0.62)
            s = np.linspace(0, 1, rows)
            ang = wide * (0.50 + 0.62 * s) + g.uniform(-0.06, 0.06)
            step = ln / (rows - 1)
            c, P = at - n * r * 0.10 * i * 0, np.zeros((rows, cols, 3))
            v = np.linspace(-1, 1, cols)
            curl = g.uniform(0.6, 1.3)
            for j in range(rows):
                d = n * math.cos(ang[j]) + o * math.sin(ang[j])
                m = n * math.sin(ang[j]) - o * math.cos(ang[j])
                if j:
                    c = c + d * step
                span = half * (0.36, 0.90, 1.0, 0.74)[int(round(j * 3 / (rows - 1)))]
                for h in range(cols):
                    lift = 0.42 * v[h] ** 2 * span - (0.16 * ln * curl if j == rows - 1 else 0.0) * (0.4 + 0.6 * (1 - v[h] ** 2)) + 0.05 * ln * math.sin(v[h] * 3 + k) * s[j]
                    P[j, h] = c + t * span * v[h] + m * lift - d * (0.10 * ln * v[h] ** 2 if j == rows - 1 else 0)
            sheet(bag, mat, P, np.repeat(s[:, None], cols, 1) * 0.999 + 0.0, (v + 1) / 2, r * 0.010)
    # bouton serré au milieu
    core = r * rings[-1][0] * 0.42
    a = np.arange(6) / 6 * math.tau
    P = [at + n * r * h + core * f * (np.cos(a + h * 2)[:, None] * u + np.sin(a + h * 2)[:, None] * w) for h, f in ((0.02, 0.6), (0.26, 1.0), (0.42, 0.85), (0.50, 0.12))]
    bag.grid(mat, np.array(P), np.array([0.05, 0.35, 0.75, 0.9]), np.linspace(0, 1, 7), closed=True)
    if sepals:
        for k in range(5):
            a = math.tau * k / 5 + 0.3
            o = math.cos(a) * u + math.sin(a) * w
            K.leaf(bag, green, at - n * r * 0.06, o * 0.86 - n * 0.30, n, r * 0.92, r * 0.30, 0.10, g, 0.15)


class Briar:
    """Tiges de ronce posées une à une ; épines, feuilles et fruits suivent."""

    def __init__(self, seed=1, mat='ronce'):
        self.mat = mat
        self.bag, self.leaves, self.glow = L.Kitbag(), L.Kitbag(), L.Kitbag()
        self.g = random.Random(seed)
        self.count = 0

    def stem(self, points, r0, r1=None, n=22, sides=5, prick=0.045, size=0.017, solid=None, lift=None, twist=0.0):
        """Tige de rayon r0 à r1 ; prick : écart entre deux épines (0 : aucune) ; solid : volume que
        la tige longe sans y entrer. Rend sa ligne et ses normales."""
        g = self.g
        r1 = r0 * 0.45 if r1 is None else r1
        P = L.spline(points, n)
        if solid is not None:
            gap = r0 * 0.7 if lift is None else lift
            for _ in range(8):
                v = solid.value(P).astype(float)
                P = P + solid.normal(P, 0.012).astype(float) * np.clip(gap - v, 0, 0.03)[:, None]
                P = K.smooth_line(P, 1)
        t = np.linspace(0, 1, n)
        R = (r0 + (r1 - r0) * t) * (1 + 0.10 * np.sin(np.arange(n) * 1.7 + self.count))
        L.tube(self.bag, self.mat, P, R, sides, ref=REF, twist=twist)
        T, N, B = L.frames(P)
        if prick:
            s = L.arc_length(P)
            d = prick * g.uniform(0.3, 0.9)
            while d < s[-1] * 0.985:
                k = min(int(np.searchsorted(s, d)), n - 1)
                a = g.uniform(0, math.tau)
                o = N[k] * math.cos(a) + B[k] * math.sin(a)
                p = np.array([np.interp(d, s, P[:, q]) for q in range(3)])
                if solid is not None and float(solid.value((p + o * size)[None])[0]) < 0.004:  # jamais vers l'intérieur
                    o = -o
                thorn(self.bag, p + o * R[k] * 0.80, o, -T[k], size * g.uniform(0.75, 1.25) * (0.65 + 0.35 * R[k] / r0))
                d += prick * g.uniform(0.9, 2.3)
        self.count += 1
        return P, N, T

    def leaf(self, line, spots, size=0.060, count=5, up=(0, 0.6, 0), solid=None):
        """Feuilles le long d'une tige rendue par stem ; spots : parts de la longueur."""
        P, N, T = line
        g = self.g
        for q in spots:
            k = int(np.clip(round(q * (len(P) - 1)), 0, len(P) - 1))
            a = g.uniform(0, math.tau)
            side = N[k] * math.cos(a) + np.cross(T[k], N[k]) * math.sin(a)
            if solid is not None:
                n = solid.normal(P[k][None], 0.012)[0].astype(float)
                side = L.unit(side - n * min(side @ n, 0) + n * 0.55)
            way = L.unit(side + T[k] * 0.35 + np.asarray(up, float) * 0.4)
            sprig(self.leaves, P[k], way, L.unit(np.asarray(up, float) + side * 0.25 + 1e-3), size * g.uniform(0.8, 1.2), count, g.randrange(9999), stem=self.mat)

    def hip(self, at, way, r=0.0085):
        """Fruit rouge qui luit, au bout d'un petit pédoncule."""
        w = L.unit(way)
        c = np.asarray(at, float) + w * r * 1.9
        K.ball(self.glow, 'lueur_fruit', c, r, w, 3, 6, 1.25)
        L.tube(self.bag, self.mat, [np.asarray(at, float), c - w * r], [0.0022, 0.0018], 3, ref=REF)

    def objects(self, name):
        return self.bag.objects(name + '_tiges', 50, fix=False) + self.leaves.objects(name + '_feuilles', 40, fix=False) + self.glow.objects(name + '_fruits', 85)


# --- Tuiles et échantillons --------------------------------------------------------------------------------

def petal_tile(deep, mid, rim, seed=0, burn=0.35):
    """Pétale velouté : pied presque noir, veines, bord plus clair et un peu brûlé."""
    def paint(u, v):
        x = np.abs(u - 0.5) * 2
        n = L.gnoise(np.stack([u * 7, v * 5, u * 0], 1).astype(F), seed)
        vein = L.gnoise(np.stack([(u - 0.5) * 34 / (0.45 + v), v * 2.2, u * 0 + 4], 1).astype(F), seed + 1)
        c = L.mix(deep, mid, L.step(0.02, 0.62, v + 0.16 * n))
        c = L.mix(c, rim, L.step(0.70, 1.02, v + 0.10 * x + 0.10 * n) * 0.8)
        c = c * (1 + 0.16 * vein)[:, None]
        edge = L.step(0.93, 1.0, np.maximum(v, x) + 0.05 * n)
        return L.mix(c, np.asarray((58, 26, 18), F), edge * burn)
    return paint


def thorn_tile(root, tip):
    def paint(u, v):
        n = L.gnoise(np.stack([u * 6, v * 9, u * 0], 1).astype(F), 3)
        c = L.mix(root, tip, L.step(0.15, 0.95, v + 0.12 * n))
        return c * (0.62 + 0.38 * L.step(0.0, 0.25, v))[:, None]
    return paint


def stem_paint(t, bark=((50, 42, 30), (98, 82, 52)), green=(66, 78, 38), red=(104, 44, 32), seed=0):
    """Tige : écorce striée dans la longueur, flanc vert, flanc rougi, nœuds plus sombres."""
    turn = t.V / (math.tau * REF)
    P = np.stack([np.cos(turn * math.tau) * 0.6, np.sin(turn * math.tau) * 0.6, t.S * 14], 1).astype(F)
    a = L.fbm(P, 2.2, 3, seed)
    s = L.gnoise(np.stack([np.cos(turn * math.tau) * 5, np.sin(turn * math.tau) * 5, t.S * 32], 1).astype(F), seed + 1)
    c = L.mix(bark[0], bark[1], np.clip(0.5 + 0.7 * s + 0.4 * a, 0, 1))
    side = np.cos(turn * math.tau)
    c = L.mix(c, green, L.step(0.0, 0.8, side + 0.5 * a) * 0.65)
    c = L.mix(c, red, L.step(0.1, 0.9, -side + 0.5 * a) * 0.50)
    knot = L.step(0.86, 0.98, np.cos(t.S * math.tau / 0.082 + 2 * a))
    c = c * (1 - 0.35 * knot)[:, None]
    return c, 0.0005 * s + 0.0008 * knot
