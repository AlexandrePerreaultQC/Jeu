"""Cheveux, barbes et moustaches posés sur un Visage, dans son repère (x, y, f)."""
import math
import random

import numpy as np

import opus_lib as L
from atelier import F, STEP
from poils import lay, mane


def local(v):
    """Fonction points du modèle -> (x, y, f) du visage."""
    o, s = np.asarray(v.hd.o, F), F(v.t['echelle'])
    return lambda p: ((p[:, 0] - o[0]) / s, (p[:, 1] - o[1]) / s, -(p[:, 2] - o[2]) / s)


def _flat(x, y, line):
    """Distance à une ligne vue de face, et part de longueur."""
    q = np.stack([x, y, x * 0], 1).astype(F)
    P = np.asarray(L.spline([(a, b, 0) for a, b in line], 24), F)
    d, along = L.seg_dist(q, P)
    return d, along / max(float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum()), 1e-6)


def moustache(v, name='moustache', mat='poil_barbe', thick=0.010, wide=0.0085, droop=0.010, reach=0.036, tris=420, seed=2, up=0.0, lock=62, **more):
    """Moustache fournie ; droop : bouts tombants (m) ; up : bouts relevés ; more : voir poils.mane."""
    q, m = local(v), v.mouth
    line = [(0.0025, m + 0.0125), (0.0150, m + 0.0118), (reach * 0.80, m + 0.0045), (reach, m - 0.0060 - droop + up)]

    def where(p):
        x, y, f = q(p)
        d, u = _flat(np.abs(x), y, line)
        w = wide * np.interp(u, [0, 0.12, 0.55, 1.0], [0.55, 1.0, 0.92, 0.35])
        return np.where(f > 0.045, (w - d) / 0.0035, -1.0).astype(F)

    def deep(p):
        x, y, f = q(p)
        _, u = _flat(np.abs(x), y, line)
        return (thick * np.interp(u, [0, 0.10, 0.45, 1.0], [0.60, 1.0, 0.95, 0.45])).astype(F)

    def way(p):
        x, y, f = q(p)
        s = np.sign(x)
        u = np.clip(np.abs(x) / reach, 0, 1)
        return np.stack([s * (1.0 - 0.6 * u), -0.35 - 1.0 * u + 2.2 * up / 0.02 * u ** 3, x * 0], 1).astype(F)
    o, s = v.hd.o, v.t['echelle']
    lo, hi = v.hd.at(-0.060, m - 0.050 - droop, 0.14), v.hd.at(0.060, m + 0.040, 0.03)
    return mane(v.f, where, deep, lay(way), name, mat, tris, lock, 0.42, seed, np.minimum(lo, hi), np.maximum(lo, hi), None, 0.02, **more)


def barbe(v, name='barbe', mat='poil_barbe', full=0.010, chin=0.012, low=-0.128, tris=1500, seed=1, lock=40, groove=0.45, cheek=0.0, side=0.030, soul=0.0, back=0.004, where_more=None, swell=None, **more):
    """Barbe courte ou moyenne sur la mâchoire ; cheek : monte plus haut sur les joues ; side :
    hauteur des favoris ; swell(x, y, f) : volume en plus ; more : voir poils.mane."""
    q, m, lg = local(v), v.mouth, v.t['longueur']
    top = ([0, 0.0090, 0.0140, 0.0290, 0.0350, 0.0480, 0.0600, 0.0720, 0.0900], [m - 0.0205 + soul, m - 0.0195 + soul, m - 0.0165, m - 0.0060, m + 0.0060 + cheek * 0.5, m + 0.0150 + cheek, m + 0.0330 + cheek, side, side])

    def where(p):
        x, y, f = q(p)
        a = np.abs(x)
        s = (np.interp(a, *top) - y) / 0.0050
        s = np.minimum(s, (y - low) / 0.008)
        s = np.minimum(s, (f - back + 0.10 * np.maximum(-0.060 - y, 0)) / 0.006)
        return (np.minimum(s, where_more(x, y, f)) if where_more else s).astype(F)

    def deep(p):
        x, y, f = q(p)
        w = full * (0.45 + 0.55 * L.step(-0.010, -0.075, y)) + chin * np.exp(-(x / 0.030) ** 2) * L.step(-0.078, -0.105, y) * L.step(0.02, 0.06, f)
        return (w + (swell(x, y, f) if swell else 0)).astype(F)

    def way(p):
        x, y, f = q(p)
        return np.stack([x * 5, -1.0 + 0 * x, -0.35 * L.step(0.03, 0.08, f)], 1).astype(F)
    lo, hi = v.hd.at(-0.13, low - 0.03, 0.15), v.hd.at(0.13, 0.06, -0.06)
    return mane(v.f, where, deep, lay(way), name, mat, tris, lock, groove, seed, np.minimum(lo, hi), np.maximum(lo, hi), None, 0.04, **more)


HAIRLINE = ([-0.110, -0.060, -0.040, -0.026, -0.016, 0.010, 0.017, 0.026, 0.036, 0.058, 0.085, 0.110], [-0.072, -0.070, -0.058, -0.024, 0.020, 0.022, 0.000, -0.012, 0.024, 0.050, 0.060, 0.060])


def cheveux(v, name='cheveux_c', mat='poil_tete', thick=0.014, tris=2200, seed=1, lock=26, groove=0.5, way=(0, 0.2, 1.0), line=HAIRLINE, high=0.0, recede=0.0, swell=None, where_more=None, **more):
    """Chevelure courte ou plaquée : high : front plus haut ; recede : tempes dégarnies ;
    way : sens du peigne (vecteur ou fonction de x, y, f)."""
    q = local(v)

    def where(p):
        x, y, f = q(p)
        a = np.abs(x)
        h = np.interp(f, *line) + high * L.step(0.03, 0.07, f) + recede * np.exp(-((a - 0.040) / 0.016) ** 2) * L.step(0.02, 0.06, f)
        s = (y - h) / 0.0055
        return (np.minimum(s, where_more(x, y, f)) if where_more else s).astype(F)

    def deep(p):
        x, y, f = q(p)
        w = thick * (0.55 + 0.45 * L.step(-0.02, 0.07, y)) * np.ones_like(x)
        return (w + (swell(x, y, f) if swell else 0)).astype(F)

    def comb(p):
        if callable(way):
            return np.stack(way(*q(p)), 1).astype(F)
        return np.broadcast_to(np.asarray(way, F), p.shape)
    return mane(v.f, where, deep, lay(comb), name, mat, tris, lock, groove, seed, None, None, None, 0.05, **more)


def masse(paths, name, mat, tris, step=0.0030, along=(0, -1, 0), thick=0.006, lock=30, groove=0.9, seed=1, cut=None, k=0.018, flat=None, room=0.03):
    """Volume de cheveux ou de barbe libre (longue barbe, chignon) : paths, liste de (points,
    rayons). cut(points) > 0 : à retirer. Rend (objet, volume)."""
    pts = np.concatenate([np.asarray(P, float) for P, _ in paths])
    big = max(float(np.max(r)) for _, r in paths) + room
    lo, hi = pts.min(0) - big, pts.max(0) + big
    f = L.Field(*[L.ticks(a, b, step * STEP) for a, b in zip(lo, hi)])
    for P, r in paths:
        f.path(P, r, k, max(len(P) * 5, 12), flat=flat) if flat is not None else f.path(P, r, k, max(len(P) * 5, 12))
    way = lay(along)
    ob, out = mane(f, lambda p: np.full(len(p), 2.0, F), thick, way, name, mat, tris, lock, groove, seed)
    if cut is not None:
        L.cull(ob, cut)
    return ob, out


def meches(bag, mat, v, starts, lengths, widths, way, seed=1, steps=7, gravity=0.55, lift=0.004, keel=0.22, body=None, wave=0.12, closed=False, hug=0.55):
    """Cheveux en mèches plates qui suivent le crâne puis tombent. hug : part de la
    longueur qui reste plaquée au crâne. starts : points locaux (x, y, f)
    sur la peau ; way(x, y, f) : direction de départ (repère du visage) ; body : volume que les
    mèches ne traversent pas plus bas (épaules). Tuile de mèches (poils.strands)."""
    rnd = random.Random(seed)
    import opus_atours as K
    fields = [v.f] + ([body] if body is not None else [])

    def clear(q):
        """Repousse un point hors des volumes."""
        for f in fields:
            d = float(f.value(np.array([q], F))[0])
            lo, hi = [a[0] for a in f.ax], [a[-1] for a in f.ax]
            if all(lo[i] < q[i] < hi[i] for i in range(3)) and d < lift:
                n = f.normal(np.array([q], F), 0.01)[0].astype(float)
                q = q + n * (lift - d)
        return q
    for k, s in enumerate(starts):
        long = lengths[k] if not np.isscalar(lengths) else lengths
        wide = widths[k] if not np.isscalar(widths) else widths
        long, wide = long * rnd.uniform(0.86, 1.14), wide * rnd.uniform(0.85, 1.15)
        p = np.asarray(v.f.settle([v.at(*s)], lift * 0.3)[0], float)
        d = np.asarray(way(*s), float)
        d = L.unit(np.array([d[0], d[1], -d[2]]) + np.array([rnd.uniform(-0.12, 0.12), 0, rnd.uniform(-0.12, 0.12)]))
        P, U = [p], [v.f.normal(np.array([p]), 0.01)[0].astype(float)]
        ph = rnd.uniform(0, 6)
        for i in range(1, steps):
            g = gravity * i / steps
            side = L.unit(np.cross(d, U[-1]))
            d = L.unit(d * (1 - g) + np.array([0, -1.0, 0]) * g + side * math.sin(ph + i * 1.7) * wave)
            q = P[-1] + d * long / (steps - 1)
            far = float(v.f.value(np.array([q], F))[0])
            if i / steps < hug and lift < far < 0.06:   # la mèche épouse le crâne
                q = q - v.f.normal(np.array([q], F), 0.01)[0].astype(float) * (far - lift)
            q = clear(q)
            n = U[-1] - d * (U[-1] @ d)
            for f in fields:
                lo, hi = [a[0] for a in f.ax], [a[-1] for a in f.ax]
                if all(lo[j] < q[j] < hi[j] for j in range(3)) and float(f.value(np.array([q], F))[0]) < 0.03:
                    n = f.normal(np.array([q], F), 0.02)[0].astype(float)
                    break
            d = L.unit(q - P[-1])
            P.append(q)
            U.append(L.unit(n - d * (n @ d)))
        t = np.linspace(0, 1, steps)
        W_ = wide / 2 * np.interp(t, [0, 0.18, 0.60, 0.88, 1.0], [0.62, 1.0, 0.92, 0.55, 0.06])
        K.lame(bag, mat, np.array(P), W_, np.array(U), keel, rnd, closed)
