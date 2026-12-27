"""Cheveux, barbes, sourcils et fourrures : des mèches guides peignées sur la peau, fondues en un
seul volume, puis peintes brin par brin dans le sens de chaque mèche.

Une mèche guide = une ligne, sa grosseur, et la normale de la peau sous elle. La peinture
retrouve pour chaque point la mèche la plus proche : les brins suivent donc toujours le poil."""
import math

import numpy as np
from scipy.spatial import cKDTree

import opus_lib as L

F = np.float32
DOWN = np.array([0.0, -1.0, 0.0])


class Locks:
    """Un ensemble de mèches guides."""

    def __init__(self):
        self.lines, self.radii, self.normals, self.flat = [], [], [], []

    def add(self, points, radii, normals, flat=0.55):
        P = np.asarray(points, float)
        n = len(P)
        self.lines.append(P)
        self.radii.append(L.spread(radii, n))
        N = np.broadcast_to(np.asarray(normals, float), (n, 3)).copy()
        self.normals.append(L.unit(N))
        self.flat.append(flat)

    def __len__(self):
        return len(self.lines)

    def extend(self, other):
        for k in ('lines', 'radii', 'normals', 'flat'):
            getattr(self, k).extend(getattr(other, k))

    def mirrored(self):
        out = Locks()
        m = np.array([-1.0, 1, 1])
        for p, r, n, f in zip(self.lines, self.radii, self.normals, self.flat):
            out.add(p * m, r, n * m, f)
        return out

    def fuse(self, field, k=0.0016, base=None):
        """Fond toutes les mèches dans le volume."""
        for P, R, N, f in zip(self.lines, self.radii, self.normals, self.flat):
            field.path(P, R, k, len(P), flat=(N[len(P) // 3], f))
        return field

    def tree(self):
        """Points échantillonnés le long des mèches, pour la peinture."""
        P, T, N, S, W, I = [], [], [], [], [], []
        rnd = np.random.default_rng(7)
        for k, (line, rad, nor) in enumerate(zip(self.lines, self.radii, self.normals)):
            s = L.arc_length(line)
            n = max(int(s[-1] / 0.0035), 3)
            t = np.linspace(0, s[-1], n)
            q = np.stack([np.interp(t, s, line[:, a]) for a in range(3)], 1)
            m = np.stack([np.interp(t, s, nor[:, a]) for a in range(3)], 1)
            P.append(q)
            T.append(L.unit(np.gradient(q, axis=0)))
            N.append(L.unit(m))
            S.append(np.stack([t, t / max(s[-1], 1e-6)], 1))
            W.append(np.interp(t, s, rad))
            I.append(np.full(n, k))
        self.P, self.T, self.N = np.concatenate(P), np.concatenate(T), np.concatenate(N)
        self.S, self.W, self.I = np.concatenate(S), np.concatenate(W), np.concatenate(I)
        self.tint = rnd.random(len(self.lines)).astype(F)
        self.kd = cKDTree(self.P)
        return self

    def paint(self, t, root, mid, tip, grey=None, seed=0, fine=1.0, shine=0.30, contrast=1.0, dark=0.52):
        """Recette : brins dans le sens des mèches. root, mid, tip : couleurs du pied à la pointe ;
        grey : (couleur, part) de mèches blanchies."""
        if not hasattr(self, 'kd'):
            self.tree()
        d, i = self.kd.query(t.P, workers=4)
        T, N = self.T[i].astype(F), self.N[i].astype(F)
        q = t.P - self.P[i].astype(F)
        B = np.cross(T, N)
        across, along = (q * B).sum(1), self.S[i, 0].astype(F) + (q * T).sum(1)
        lift = (q * N).sum(1)
        u = np.arctan2(across, lift + self.W[i].astype(F) * 0.6) * self.W[i].astype(F) + across * 0.4
        f = self.S[i, 1].astype(F)
        lock = self.I[i]
        wave = 0.0010 * L.gnoise(np.stack([along * 55, lock * 3.7, 0 * u], 1).astype(F), seed + 9)

        def streak(freq, stretch, k):
            return L.pmap(lambda p: L.gnoise(p, seed + k), np.stack([(u + wave) * freq * fine, along * stretch, lock * 1.37], 1).astype(F))
        a = streak(460, 9, 1)
        b = streak(1000, 16, 2) * t.fine(0.0014)
        c = streak(190, 5, 3)
        tint = self.tint[lock]
        lum = 0.50 + 0.34 * (tint - 0.5) + contrast * (0.22 * a + 0.16 * b + 0.18 * c)
        col = L.mix(root, mid, np.clip(L.step(0.0, 0.35, f) * 0.75 + (lum - 0.5) * 0.9 + 0.10, 0, 1))
        col = L.mix(col, tip, np.clip(L.step(0.35, 1.0, f) * 0.55 + (lum - 0.5) * 1.1, 0, 1) * 0.85)
        if grey is not None:
            g = L.step(1 - grey[1] - 0.12, 1 - grey[1] + 0.12, tint * 0.75 + 0.25 * (0.5 + 0.5 * a) + 0.12 * c)
            col = L.mix(col, np.asarray(grey[0], F) * (0.80 + 0.42 * lum)[:, None], g * 0.92)
        col = col * (0.80 + 0.42 * lum)[:, None]
        # reflet doux sur le dessus des mèches, fond des sillons sombre
        gloss = np.exp(-(((t.U - 0.42 + 0.10 * c) / 0.26) ** 2)) * L.step(-0.2, 0.7, lum - 0.3)
        col = L.mix(col, np.minimum(np.asarray(tip, F) * 1.35 + 22, 255), gloss * shine)
        groove = L.step(-20, -420, t.C1)
        col = col * (1 - dark * groove)[:, None]
        return col, 0.00045 * a + 0.00030 * b + 0.0004 * c - 0.0009 * groove


def comb(field, root, way, length, steps=9, lift=(0.004, 0.010, 0.003), gravity=0.25, sway=0.0, rnd=None, curl=0.0, stiff=0.7, free=0.0):
    """Peigne une mèche : part de root dans la direction way, suit le volume à la hauteur lift
    (pied, milieu, pointe), puis tombe. curl : boucles (m) ; free : la pointe quitte la peau.
    Rend (points, normales)."""
    rnd = rnd or np.random.default_rng(1)
    p = np.asarray(root, float).copy()
    d = L.unit(np.asarray(way, float))
    ds = length / steps
    pts, nor = [], []
    side0 = rnd.normal(0, 1, 3)
    ph = rnd.uniform(0, 6.28)
    for k in range(steps + 1):
        f = k / steps
        n = field.normal(p, 0.006)[0].astype(float)
        v = float(field.value(p)[0])
        want = np.interp(f, [0, 0.5, 1], lift)
        if v < want:
            p = p + n * min(want - v, 0.02)
        elif v < 0.05 and not (free and f > 0.5):
            p = p - n * (v - want) * 0.7
        pts.append(p.copy())
        nor.append(n if v < 0.06 else (nor[-1] if nor else n))
        near = max(0.0, 1 - v / 0.05)
        w = d * stiff + DOWN * gravity * (0.4 + f) + L.unit(np.cross(n, d)) * sway * math.sin(ph + f * 5)
        w = w - n * (w @ n) * near
        d = L.unit(w)
        p = p + d * ds
        if curl:
            b = np.cross(d, n)
            p = p + (b * math.cos(ph + f * 11) + n * math.sin(ph + f * 11)) * curl * f * 0.5
    return np.array(pts), np.array(nor)


def scatter(points, count, gap, seed=1):
    """Choisit des points bien répartis (au moins gap entre eux)."""
    rnd = np.random.default_rng(seed)
    pts = np.asarray(points, float)
    order = rnd.permutation(len(pts))
    keep = []
    cell = {}
    for i in order:
        p = pts[i]
        c = tuple(np.floor(p / gap).astype(int))
        ok = True
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for q in cell.get((c[0] + dx, c[1] + dy, c[2] + dz), ()):
                        if ((p - q) ** 2).sum() < gap * gap:
                            ok = False
                            break
                    if not ok:
                        break
                if not ok:
                    break
            if not ok:
                break
        if ok:
            keep.append(p)
            cell.setdefault(c, []).append(p)
            if len(keep) >= count:
                break
    return np.array(keep).reshape(-1, 3)


def surface(field, want, seed=1, budget=60000):
    """Sommets de la surface du volume qui vérifient want(points)."""
    v, _ = field.mesh()
    v = v[want(v)]
    if len(v) > budget:
        v = v[np.random.default_rng(seed).choice(len(v), budget, replace=False)]
    return v


def cover(field, want, way, length, gap, radius, seed=1, count=4000, lift=(0.002, 0.007, 0.002), gravity=0.25, jitter=0.18, steps=7, flat=0.5, curl=0.0, sway=0.15, stiff=0.7, profile=(0.55, 1.0, 0.92, 0.60, 0.10), free=0.0, vary=0.25):
    """Couvre une zone de mèches : want(points) dit où ; way(point, normale) la direction ;
    length(point) ou nombre. Rend des Locks."""
    rnd = np.random.default_rng(seed)
    roots = scatter(surface(field, want, seed), count, gap, seed)
    out = Locks()
    if len(roots) == 0:
        return out
    nor = field.normal(roots, 0.006).astype(float)
    order = np.argsort(-roots[:, 1])
    for p, n in zip(roots[order], nor[order]):
        w = np.asarray(way(p, n), float) + rnd.normal(0, jitter, 3)
        w = w - n * (w @ n) * 0.85
        ln = (length(p) if callable(length) else length) * rnd.uniform(1 - vary, 1 + vary)
        if ln < 0.004:
            continue
        r = (radius(p) if callable(radius) else radius) * rnd.uniform(0.8, 1.2)
        pts, nn = comb(field, p, w, ln, steps, lift, gravity, sway, rnd, curl, stiff, free)
        out.add(pts, r * np.interp(np.linspace(0, 1, steps + 1), np.linspace(0, 1, len(profile)), profile), nn, flat)
    return out


def braid(points, radius, turns, normals=(0, 0, -1), seed=1, taper=0.55):
    """Tresse à trois brins le long d'une ligne."""
    axis = L.spline(points, max(int(turns * 14), 24))
    T, N, B = L.frames(axis, np.broadcast_to(np.asarray(normals, float), axis.shape))
    t = np.linspace(0, 1, len(axis))
    size = radius * (1 - (1 - taper) * t)
    out = Locks()
    for k in range(3):
        ph = math.tau * (t * turns + k / 3)
        x, y = np.sin(ph) * 0.62, np.sin(2 * ph) * 0.34
        P = axis + (B * x[:, None] + N * y[:, None]) * size[:, None]
        out.add(P, size * 0.56, N, 0.80)
    return out
