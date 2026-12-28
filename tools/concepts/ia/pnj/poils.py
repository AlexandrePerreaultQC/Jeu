"""Cheveux, barbes, fourrures et plumes. Une chevelure est un volume sculpté (mèches creusées dans
le sens du poil) dont les bords se finissent en vraies mèches."""
import functools
import math
import random

import numpy as np

import opus_atours as K
import opus_lib as L
import opus_matieres as M
import opus_peinture as T

F = np.float32


def lay(way):
    """Sens du poil : way(points) -> direction voulue ; ramenée dans le plan de la surface."""
    def along(p, n):
        w = np.broadcast_to(np.asarray(way(p) if callable(way) else way, F), p.shape)
        d = w - n * (w * n).sum(1, keepdims=True)
        return (d / (np.linalg.norm(d, axis=1, keepdims=True) + 1e-6)).astype(F)
    return along


def combed(p, d, freq, stretch=0.10, seed=0, bend=0.35):
    """Coordonnées de bruit étirées dans le sens d. À garder pour un sens à peu près constant : d change
    d'un point à l'autre, et loin de l'origine les brins se brisent en vers (voir brins)."""
    q = p - d * ((p * d).sum(1, keepdims=True) * F(1 - stretch))
    if bend:
        q = q + F(bend / freq) * np.stack([L.gnoise(p * F(freq * 0.22), seed + k) for k in range(3)], 1)
    return q * F(freq)


def brins(p, d, freq, long, seed=0, bend=0.35):
    """Mèches couchées dans le sens d : la moyenne d'un bruit fin prise le long du brin, long mètres de
    part et d'autre. Rien ne tourbillonne là où le sens tourne (une mâchoire), au contraire de combed."""
    if bend:
        p = p + F(bend / freq) * np.stack([L.gnoise(p * F(freq * 0.22), seed + k) for k in range(3)], 1)
    n = int(np.clip(round(2 * long * freq / 0.6), 2, 9)) + 1
    step = 2 * long * freq / (n - 1)
    return sum(_poids(k, n) * L.gnoise(p * F(freq) + d * F((k - (n - 1) / 2) * step), seed) for k in range(n)) * _gain(n, round(step, 3))


def _poids(k, n):
    return F(1 - 0.6 * abs(2 * k / (n - 1) - 1))


@functools.lru_cache(None)
def _gain(n, step):
    """Ce qui rend à la moyenne l'ampleur d'un bruit seul."""
    q = np.random.default_rng(1).uniform(-40, 40, (6000, 3)).astype(F)
    way = np.array([0.6, 0.64, 0.48], F)
    return F(L.gnoise(q, 1).std() / sum(_poids(k, n) * L.gnoise(q + way * F((k - (n - 1) / 2) * step), 1) for k in range(n)).std())


def mane(field, where, thick, along, name, mat, tris, lock=26.0, groove=0.5, seed=1, lo=None, hi=None, weight=None, band=0.05, gros=0.35, frise=False):
    """Masse de cheveux ou de barbe sur un volume : where(points) > 0 où elle pousse, thick(points)
    son épaisseur (m), along : sens (lay). lock : mèches par mètre ; groove : leur profondeur ; gros :
    part des sillons gardée dans la maille, la peinture lit le reste. lo, hi : ne mailler que là.
    tris : environ deux fois les triangles gardés. frise : poil bouclé, comme fur."""

    def sillon(p, d, freq, seed_):
        if frise:
            return np.abs(L.gnoise(combed(p, d, freq, 0.08, seed_), seed_))
        return np.abs(brins(p, d, freq, 0.9 / lock, seed_))

    def layer(fine):
        out = field.copy()

        def depth(p, n):
            s = where(p)
            d = along(p, n)
            a = sillon(p, d, lock, seed) ** 0.7
            if fine:
                cut = 0.62 * a + 0.30 * sillon(p, d, lock * 2.6, seed + 5) ** 0.8
            else:
                cut = 0.62 * (gros * a + (1 - gros) * 0.42) + 0.126
            w = np.broadcast_to(np.asarray(thick(p) if callable(thick) else thick, F), (len(p),))
            return np.where(s > 0, w * (1 - groove * cut) * L.step(0.0, 1.0, s), 0.0) - 0.010 * L.step(0.15, -0.35, s)
        out.push(depth, lo, hi, band)
        return out
    out, deep = layer(False), layer(True)
    solid = out
    if lo is not None:
        solid = out.copy()
        for k in range(3):
            index = [slice(None)] * 3
            index[k] = (out.ax[k] < lo[k]) | (out.ax[k] > hi[k])
            solid.d[tuple(index)] = np.maximum(solid.d[tuple(index)], 0.02)

    aim = tris
    for again in (True, False):   # la peau dessous est retirée ensuite : viser la moitié de tris pour le poil seul
        ob = solid.object(name, mat, int(aim), weight, detail=deep)
        L.cull(ob, lambda p: (field.value(p) < 0.0004) | (where(p.astype(F)) < -0.2))
        kept = len(ob.data.polygons)
        if not again or 0.4 * tris < kept < 0.7 * tris:
            break
        aim = np.clip(aim * 0.5 * tris / max(kept, 1), 0.2 * tris, 6 * tris)
        L.bpy.data.objects.remove(ob)
    return ob, out


def fur(t, along, root, mid, tip, freq=150.0, seed=0, stripe=None, gloss=0.30, frise=False):
    """Peinture de poil : brins couchés dans le sens along, fond sombre, reflet en travers. frise : les
    brins se brisent en boucles (la projection de combed, prise loin de l'origine)."""
    P, d = t.P, along(t.P, t.N)

    def poil(share, stretch, long, k, bend=0.35):
        if frise:
            return L.pmap(lambda p, w: L.gnoise(combed(p, w, freq * share, stretch, seed + k, bend), seed + k), P, d)
        return L.pmap(lambda p, w: brins(p, w, freq * share, long, seed + k, bend), P, d)
    a = poil(0.22, 0.10, 0.030, 0)
    b = poil(1.0, 0.06, 0.012, 3) * t.fine(0.0030)
    f = poil(2.4, 0.05, 0.006, 6, 0.2) * t.fine(0.0013)
    wide = L.pmap(lambda p: L.fbm(p, 9, 2, seed + 9), P)
    v = 0.46 + 0.34 * a + 0.34 * b + 0.26 * f + 0.22 * wide
    c = L.mix(root, mid, L.step(0.05, 0.60, v))
    c = L.mix(c, tip, L.step(0.55, 1.10, v))
    c = c * np.clip(0.86 + 0.30 * b + 0.26 * f, 0.4, 1.4)[:, None]
    if gloss:   # reflet : bande claire là où la mèche regarde le ciel
        up = np.clip(t.N[:, 1] * 0.8 - t.N[:, 2] * 0.35, 0, 1)
        c = L.mix(c, np.minimum(np.asarray(tip, F) * 1.25 + 10, 255), np.clip(up * (0.5 + 0.8 * b), 0, 1) * gloss)
    if stripe is not None:
        c = stripe(t, c)
    c = L.mix(c, np.asarray(root, F) * 0.6, L.step(-60, -420, t.C1) * 0.6 + L.step(-15, -90, t.C2) * 0.35)
    return c, 0.0010 * b + 0.0005 * f + 0.0010 * a


def strands(root, mid, tip, seed=1, count=26, gap=0.62, wave=0.030, wide=0.14, long=0.20, res=1.0):
    """Échantillon de mèches (franges, touffes)."""
    return T.Swatch(M.strand_tile(root, mid, tip, seed, count, wave=wave, gap=gap), wide, long, res, unit=True)


def locks(bag, mat, lines, widths, up=None, flat=0.42, sides=6, n=9, tip=0.10):
    """Mèches épaisses et pointues le long de lignes (tresses défaites, barbe fourchue) ; tuile."""
    for k, line in enumerate(lines):
        P = L.spline(line, n)
        w = widths[k] if not np.isscalar(widths) else widths
        t = np.linspace(0, 1, n)
        r = w / 2 * np.interp(t, [0, 0.15, 0.55, 0.85, 1.0], [0.70, 1.0, 0.86, 0.48, tip])
        u = None if up is None else (up[k] if isinstance(up, (list, tuple)) else up)
        L.tube(bag, mat, P, r, sides, flat=flat, up=u, unit=True, caps=False)


def braid(bag, mat, line, width, turns=6, up=(0, 0, -1), sides=5, n=0, tail=0.06, tie=None):
    """Tresse à trois brins le long d'une ligne, avec sa mèche libre et son lien."""
    n = n or int(turns * 7)
    P = L.spline(line, n)
    T_, N, B = L.frames(P, up)
    s = L.arc_length(P)
    s = s / s[-1]
    size = np.interp(s, [0, 0.12, 0.85, 1.0], [0.75, 1.0, 0.82, 0.55]) * width
    for k in range(3):
        a = math.tau * (turns * s + k / 3)
        Q = P + B * (np.sin(a) * size * 0.30)[:, None] + N * (np.sin(2 * a) * size * 0.16)[:, None]
        L.tube(bag, mat, Q, size * 0.27, sides, unit=True, up=N)
    if tail:
        e, w = P[-1], L.unit(P[-1] - P[-3])
        for k in range(4):
            q = L.unit(w + B[-1] * (k - 1.5) * 0.22)
            L.tube(bag, mat, [e - w * 0.006, e + q * tail * 0.5, e + q * tail], [width * 0.16, width * 0.15, width * 0.02], 4, n=4, unit=True)
    if tie:
        K.closed_tube(bag, tie, [P[-1] + (N[-1] * math.cos(a) + B[-1] * math.sin(a)) * width * 0.34 for a in np.arange(9) / 9 * math.tau], width * 0.10, 4, T_[-1])
    return P


def feather(bag, mat, base, way, normal, length, width, bend=0.12, rows=5, rnd=random, split=0.0, both=False):
    """Plume : deux pans autour du rachis, un peu bombée. Tuile : S du pied à la pointe, V en travers."""
    b, d = np.asarray(base, float), L.unit(way)
    n = np.asarray(normal, float)
    n = L.unit(n - d * (n @ d))
    s = np.cross(d, n)
    t = np.linspace(0, 1, rows)
    prof = np.interp(t, [0, 0.12, 0.45, 0.80, 1.0], [0.30, 0.78, 1.0, 0.82, 0.06]) * width / 2
    tilt = rnd.uniform(-0.12, 0.12)
    mid = b + d * (t * length)[:, None] - n * (bend * length * t ** 2)[:, None] + n * width * 0.12 + s * (tilt * length * t ** 2)[:, None]
    left = mid - s * prof[:, None] - n * width * 0.12
    right = mid + s * prof[:, None] - n * width * 0.12
    P = np.stack([left, mid, right], 1)
    S = np.repeat(t[:, None], 3, 1)
    V = np.array([0.0, 0.5, 1.0])
    if np.cross(P[1, 1] - P[0, 1], P[1, 2] - P[1, 1]) @ n < 0:
        P, V = P[:, ::-1], V[::-1]
    bag.nappe(mat, P, S, V)
    if both:
        bag.nappe(mat, P[:, ::-1] - n * 0.0008, S, V[::-1])


def feather_tile(root, web, edge, quill, seed=0, sheen=None, bars=0.0):
    """Plume : rachis clair, barbes en chevron, bord échancré, reflet."""
    root, web, edge, quill = (np.asarray(k, F) for k in (root, web, edge, quill))

    def paint(u, v):
        x = np.abs(u - 0.5) * 2
        barb = L.gnoise(np.stack([(v * 30 - x * 7), x * 1.5, (u > 0.5) * 9.0], 1).astype(F), seed)
        fine = L.gnoise(np.stack([(v * 95 - x * 22), x * 2.0, (u > 0.5) * 5.0], 1).astype(F), seed + 1)
        c = L.mix(root, web, L.step(0.0, 0.45, v + 0.12 * barb))
        c = L.mix(c, edge, L.step(0.55, 1.0, x + 0.18 * barb) * 0.55 + L.step(0.80, 1.0, v) * 0.35)
        if sheen is not None:
            c = L.mix(c, np.asarray(sheen, F), np.exp(-(((x - 0.42) / 0.20) ** 2)) * L.step(0.10, 0.55, v) * 0.55 * np.clip(0.7 + 0.8 * barb, 0, 1))
        c = c * np.clip(0.90 + 0.22 * barb + 0.24 * fine, 0.4, 1.4)[:, None]
        if bars:
            c = c * (1 - bars * L.step(0.1, 0.6, np.sin(v * 24 + 1.5 * barb)))[:, None]
        c = L.mix(c, quill, L.step(0.085, 0.035, x) * L.step(1.0, 0.8, v) * 0.85)
        c = c * (1 - 0.40 * np.exp(-(((x - 0.13) / 0.05) ** 2)))[:, None]
        return c * (0.52 + 0.48 * L.step(0.0, 0.30, v))[:, None]
    return paint
