"""Les trois gardiens de l'énigme (renard, corbeau, loup), sculptés en volume puis allégés.

    python gardiens.py <dossier> [renard corbeau loup]      # sculpte et range les mailles (bete_*.npz)
Chacun regarde vers +z, assis à y = 0, haut d'environ 2,3 m. Leurs silhouettes se reconnaissent de loin : le renard
dresse ses oreilles et s'entoure de sa queue, le corbeau ouvre ses ailes, le loup hurle vers le ciel. Les
gravures (spirales, chevrons) sont rangées avec la maille : elles s'allument quand l'écho répond juste.
"""
import os
import sys

import numpy as np

from baleine import _rough, _tools
from chantier import TILE, UP, Bag, mix, spline, step, unit


def _keep(L, field, name, folder, tris, lines):
    """Range la maille, ses normales, sa courbure (creux et arêtes) et ses gravures ; puis une petite sœur, pour les stèles."""
    _store(L, field, name, folder, tris, lines)
    _store(L, field, name + '_petit', folder, tris // 5, lines)


def _store(L, field, name, folder, tris, lines):
    import bpy
    v, q = field.mesh()
    v, q = L.largest(v, q)
    ob = L.raw_object('bete', v, q, 'pierre')
    L.forme.only(ob)
    m = ob.modifiers.new('m', 'DECIMATE')
    m.ratio = min(1.0, tris / (2.0 * len(q)))
    bpy.ops.object.modifier_apply(modifier='m')
    p = L.points(ob)
    ob.data.calc_loop_triangles()
    f = np.empty(len(ob.data.loop_triangles) * 3, np.int32)
    ob.data.loop_triangles.foreach_get('vertices', f)
    f = f.reshape(-1, 3)
    n = field.normal(p.astype(np.float32), 0.02)
    face = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
    if np.sum(np.einsum('ij,ij->i', face, n[f].mean(1)) < 0) > len(f) / 2:
        f = f[:, ::-1]
    k = field.curvature(p.astype(np.float32), 0.035)
    marks = {'g%d' % i: np.asarray(a) for i, a in enumerate(lines)}
    np.savez_compressed(os.path.join(folder, 'bete_%s.npz' % name), v=p.astype(np.float32), f=f.astype(np.int32), n=n.astype(np.float32), k=k.astype(np.float32), **marks)
    print('  %s : %d triangles, %d gravures' % (name, len(f), len(lines)))


def _carve(field, lines, width=0.030, depth=0.026):
    """Sillons gravés ; rend les lignes posées sur la surface d'origine."""
    out = []
    for a in lines:
        s = field.settle(spline(a, max(10, 6 * len(a))))
        out.append(s)
    for s in out:
        field.stroke(s, width, depth, rim=0.006, taper=0.35)
    return out


def _spiral(c, u, w, r, turns=1.6, sign=1, tail=None):
    """Spirale nordique dans le plan (u, w), avec une queue facultative."""
    a = np.linspace(0, 2 * np.pi * turns, 15)
    k = np.linspace(0.12, 1, 15)
    p = np.asarray(c, float) + (np.cos(a) * k * r)[:, None] * np.asarray(u, float) + (sign * np.sin(a) * k * r)[:, None] * np.asarray(w, float)
    return np.vstack([p] + ([np.asarray(tail, float)] if tail is not None else []))


def _chevrons(L, f, lo, hi, amp, size, drop=1.0):
    """Pelage taillé en chevrons."""
    def fn(p, n):
        t = (p[:, 1] + drop * np.abs(p[:, 0]) * 0.9) / size
        t = t - np.floor(t)
        inside = np.ones(len(p), np.float32)
        for a in range(3):
            w = 0.10
            inside *= np.clip((p[:, a] - lo[a]) / w, 0, 1) * np.clip((hi[a] - p[:, a]) / w, 0, 1)
        return (amp * (t - 0.5) * inside).astype(np.float32)
    f.push(fn, lo, hi, band=0.08)


def fox(L, folder):
    h = 0.020
    f = L.Field(np.arange(-0.95, 1.15 + h, h), np.arange(-0.12, 2.42 + h, h), np.arange(-1.15, 0.95 + h, h))
    f.ell((0, 0.42, -0.30), (0.42, 0.42, 0.48), 0.05)
    f.ell((0.31, 0.36, -0.12), (0.19, 0.36, 0.40), 0.05, both=True)
    f.path([(0.33, 0.12, -0.05), (0.35, 0.09, 0.32)], (0.11, 0.10), 0.05, 8, both=True)
    f.path([(0, 0.50, -0.25), (0, 0.95, -0.03), (0, 1.32, 0.10)], (0.41, 0.34, 0.24), 0.08)
    f.ell((0, 1.02, 0.18), (0.25, 0.38, 0.19), 0.10)
    f.path([(0.15, 0.95, 0.16), (0.165, 0.5, 0.29), (0.155, 0.08, 0.33)], (0.13, 0.088, 0.085), 0.05, 12, both=True)
    f.ell((0.155, 0.07, 0.40), (0.10, 0.08, 0.15), 0.04, both=True)
    f.path([(0, 1.25, 0.08), (0, 1.58, 0.16)], (0.22, 0.17), 0.08, 8)
    f.ell((0, 1.74, 0.20), (0.235, 0.20, 0.24), 0.05)                                           # tête
    f.path([(0, 1.69, 0.32), (0, 1.625, 0.50), (0, 1.60, 0.68)], (0.135, 0.085, 0.045), 0.06, 10)
    f.ell((0, 1.625, 0.71), (0.045, 0.036, 0.036), 0.02)
    f.path([(0.17, 1.68, 0.20), (0.30, 1.56, 0.10), (0.38, 1.44, 0.00)], (0.13, 0.085, 0.012), 0.05, 10, both=True, flat=((0.5, 0, 1), 0.7))       # joues en pointe
    f.path([(0.13, 1.86, 0.14), (0.19, 2.08, 0.10), (0.235, 2.34, 0.06)], (0.135, 0.095, 0.012), 0.04, 12, both=True, flat=((0.25, 0, 1), 0.42))
    f.path([(0.145, 1.90, 0.235), (0.19, 2.06, 0.19), (0.225, 2.22, 0.13)], (0.068, 0.055, 0.008), 0.02, 10, 'cut', both=True)
    f.path([(0, 1.92, 0.30), (0, 1.80, 0.43), (0, 1.70, 0.60)], (0.055, 0.045, 0.03), 0.05, 10)          # arête du museau
    f.ell((0.115, 1.775, 0.385), (0.075, 0.034, 0.05), 0.02, (0, 0.35, 0.45), 'cut', both=True)
    f.ell((0.112, 1.772, 0.365), (0.055, 0.024, 0.045), 0.008, (0, 0.35, 0.45), both=True)
    f.path([(0.02, 1.575, 0.68), (0.075, 1.565, 0.52), (0.12, 1.60, 0.36)], (0.010, 0.014, 0.010), 0.012, 10, 'cut', both=True)
    tail = [(0, 0.24, -0.70), (0.40, 0.20, -0.82), (0.80, 0.24, -0.42), (0.80, 0.25, 0.14), (0.48, 0.21, 0.56), (0.10, 0.15, 0.74)]
    f.path(tail, (0.12, 0.21, 0.27, 0.27, 0.20, 0.02), 0.03, 30)
    _chevrons(L, f, (-0.30, 0.62, 0.10), (0.30, 1.50, 0.55), 0.050, 0.135)

    def brush(p, n):                                                                             # mèches de la queue, en biais
        a = np.arctan2(p[:, 2] + 0.12, p[:, 0] - 0.18)
        t = (a * 0.62 + p[:, 1] * 1.1) / 0.15
        out = np.clip((np.hypot(p[:, 0] - 0.18, p[:, 2] + 0.12) - 0.42) / 0.10, 0, 1) * np.clip((0.62 - p[:, 1]) / 0.08, 0, 1)
        return (0.040 * (t - np.floor(t) - 0.5) * out).astype(np.float32)
    f.push(brush, (0.0, -0.1, -1.1), (1.15, 0.62, 0.95), band=0.08)
    _rough(f, L, 0.006, 0.30, 5)
    lines = [_spiral((-0.49, 0.42, -0.10), (0, 0, 1), (0, 1, 0), 0.20, 1.7, 1, [(-0.40, 0.80, -0.12), (-0.33, 1.05, -0.12)]),
             _spiral((0.46, 0.62, -0.16), (0, 0, 1), (0, 1, 0), 0.12, 1.4, -1, [(0.36, 0.95, -0.12), (0.28, 1.20, -0.10)]),
             [(-0.12, 1.955, 0.27), (0, 1.86, 0.40), (0.12, 1.955, 0.27)], [(0, 1.86, 0.40), (0, 1.72, 0.52)],
             [(-0.30, 0.55, -0.62), (-0.24, 0.95, -0.38), (-0.17, 1.35, -0.13)], [(0.30, 0.55, -0.62), (0.24, 0.95, -0.38), (0.17, 1.35, -0.13)]]
    _keep(L, f, 'renard', folder, 6500, _carve(f, lines))


def wolf(L, folder):
    h = 0.021
    f = L.Field(np.arange(-1.0, 0.85 + h, h), np.arange(-0.12, 2.72 + h, h), np.arange(-1.25, 1.0 + h, h))
    f.ell((0, 0.46, -0.34), (0.46, 0.46, 0.52), 0.05)
    f.ell((0.35, 0.40, -0.12), (0.21, 0.40, 0.44), 0.05, both=True)
    f.path([(0.37, 0.13, -0.05), (0.40, 0.10, 0.36)], (0.13, 0.12), 0.05, 8, both=True)
    f.path([(0, 0.55, -0.28), (0, 1.05, -0.05), (0, 1.46, 0.10)], (0.46, 0.42, 0.34), 0.08)
    f.ell((0, 1.12, 0.18), (0.31, 0.44, 0.25), 0.10)
    f.path([(0.20, 1.02, 0.16), (0.215, 0.55, 0.32), (0.20, 0.10, 0.36)], (0.17, 0.115, 0.11), 0.05, 12, both=True)
    f.ell((0.20, 0.085, 0.44), (0.135, 0.095, 0.18), 0.04, both=True)
    for s in (-1, 1):
        for k in (-1, 0, 1):
            f.path([(s * 0.20 + k * 0.045, 0.02, 0.50), (s * 0.20 + k * 0.045, 0.10, 0.64)], (0.020, 0.012), 0.012, 4, 'cut')
    f.path([(0, 1.40, 0.06), (0, 1.80, 0.20), (0, 2.02, 0.26)], (0.35, 0.27, 0.21), 0.08, 12)
    axis = unit((0, 0.80, 0.60))                                                                  # la tête hurle vers le ciel
    base = np.array((0, 2.02, 0.26))
    g = lambda a, b=0.0, x=0.0: tuple(base + axis * a + unit((0, 0.60, -0.80)) * b + np.array((x, 0, 0)))
    f.ell(g(0.06), (0.235, 0.235, 0.235), 0.05)
    f.path([g(0.16, 0.05), g(0.36, 0.045), g(0.56, 0.03)], (0.165, 0.115, 0.070), 0.05, 12)
    f.ell(g(0.60, 0.045), (0.05, 0.045, 0.045), 0.02)
    f.path([g(0.10, -0.13), g(0.28, -0.20), g(0.44, -0.23)], (0.10, 0.075, 0.042), 0.04, 10)
    f.path([g(0.24, -0.09), g(0.42, -0.10), g(0.60, -0.12)], (0.060, 0.062, 0.070), 0.02, 10, 'cut')                 # gueule ouverte
    for s in (-1, 1):
        for a, b, d in ((0.50, 0.0, -0.085), (0.42, 0.0, -0.05), (0.34, 0.0, -0.045)):                     # crocs
            f.path([g(a, b - 0.01, s * 0.055), g(a + 0.01, b + d, s * 0.05)], (0.020, 0.005), 0.01, 5)
        f.path([g(0.41, -0.18, s * 0.04), g(0.42, -0.11, s * 0.04)], (0.018, 0.005), 0.01, 5)
    f.path([g(0.02, 0.10, 0.12), g(-0.16, 0.24, 0.17), g(-0.34, 0.34, 0.19)], (0.10, 0.075, 0.012), 0.04, 10, both=True, flat=((1, 0.4, 0), 0.5))        # oreilles couchées
    f.ell(g(0.19, 0.075, 0.115), (0.040, 0.055, 0.055), 0.015, (-0.6, 0, 0), 'cut', both=True)
    f.path([g(0.14, 0.09, 0.14), g(0.25, 0.10, 0.10)], (0.018, 0.022), 0.012, 6, both=True)
    rng = np.random.default_rng(3)
    for row, (y, r, z, n, long) in enumerate(((1.86, 0.25, 0.18, 11, 0.30), (1.62, 0.33, 0.12, 13, 0.36), (1.34, 0.40, 0.06, 13, 0.40))):    # collerette de mèches
        for k in range(n):
            a = 2 * np.pi * (k + 0.5 * (row % 2)) / n
            d = np.array((np.sin(a), 0, np.cos(a) * 0.92))
            p = np.array((0, y, z)) + d * r * 0.86
            f.path([p, p + d * 0.10 - UP * long * 0.55, p + d * 0.13 - UP * long * rng.uniform(0.95, 1.15)], (0.085, 0.062, 0.008), 0.022, 8, flat=(d, 0.6))
    f.path([(0, 0.24, -0.72), (-0.30, 0.18, -1.0), (-0.68, 0.16, -0.78), (-0.80, 0.13, -0.32)], (0.13, 0.20, 0.19, 0.015), 0.04, 24)
    _rough(f, L, 0.007, 0.30, 15)
    lines = [_spiral((0.54, 0.46, -0.10), (0, 0, 1), (0, 1, 0), 0.23, 1.7, 1, [(0.47, 0.85, -0.14)]),
             _spiral((-0.54, 0.46, -0.10), (0, 0, 1), (0, 1, 0), 0.23, 1.7, 1, [(-0.47, 0.85, -0.14)]),
             [(0.22, 1.00, 0.40), (0.0, 0.84, 0.46), (-0.22, 1.00, 0.40)], [(0.20, 0.86, 0.41), (0.0, 0.70, 0.45), (-0.20, 0.86, 0.41)],
             [(0.24, 0.62, 0.42), (0.23, 0.36, 0.46)], [(-0.24, 0.62, 0.42), (-0.23, 0.36, 0.46)]]
    _keep(L, f, 'loup', folder, 7500, _carve(f, lines))


def crow(L, folder):
    h = 0.021
    f = L.Field(np.arange(-1.45, 1.45 + h, h), np.arange(-0.12, 2.40 + h, h), np.arange(-1.05, 1.15 + h, h))
    f.ell((0, 0.02, 0.02), (0.52, 0.24, 0.48), 0.03)                                             # la pierre qu'il serre
    f.path([(0, 0.70, -0.16), (0, 1.10, -0.02), (0, 1.45, 0.06)], (0.33, 0.40, 0.30), 0.06)
    f.ell((0, 1.12, 0.20), (0.32, 0.42, 0.26), 0.08)
    f.path([(0, 1.45, 0.06), (0, 1.76, 0.12)], (0.27, 0.20), 0.08, 8)
    f.ell((0, 1.90, 0.17), (0.215, 0.195, 0.245), 0.05)
    f.path([(0, 1.905, 0.34), (0, 1.915, 0.55), (0, 1.86, 0.76), (0, 1.72, 0.90)], (0.125, 0.098, 0.062, 0.012), 0.03, 16, flat=((1, 0, 0), 0.72))       # bec
    f.path([(0, 1.80, 0.32), (0, 1.775, 0.52), (0, 1.735, 0.70)], (0.085, 0.060, 0.012), 0.02, 12, flat=((1, 0, 0), 0.8))
    f.path([(0.10, 1.835, 0.34), (0.075, 1.83, 0.56), (0.03, 1.795, 0.74)], (0.012, 0.014, 0.008), 0.010, 10, 'cut', both=True)
    f.ell((0.150, 1.945, 0.315), (0.050, 0.050, 0.050), 0.02, None, 'cut', both=True)
    f.ell((0.148, 1.945, 0.300), (0.040, 0.040, 0.040), 0.006, both=True)
    f.path([(0.17, 2.03, 0.18), (0.155, 2.02, 0.32), (0.09, 1.99, 0.42)], (0.030, 0.040, 0.02), 0.03, 8, both=True)      # sourcil
    for k in range(5):                                                                             # gorge hérissée
        a = (k - 2) * 0.42
        d = np.array((np.sin(a), 0, np.cos(a)))
        p = np.array((0, 1.66, 0.12)) + d * 0.20
        f.path([p, p + d * 0.10 - UP * 0.18, p + d * 0.09 - UP * 0.36], (0.075, 0.058, 0.008), 0.02, 8, flat=(d, 0.6))
    # Ailes entrouvertes, comme un manteau : l'os du haut, puis trois rangs de plumes.
    for s in (-1, 1):
        f.path([(s * 0.26, 1.46, -0.04), (s * 0.70, 1.72, -0.16), (s * 1.12, 1.62, -0.20)], (0.17, 0.13, 0.09), 0.06, 14)
        top = lambda t: np.array((s * np.interp(t, (0, 0.5, 1), (0.30, 0.72, 1.14)), np.interp(t, (0, 0.5, 1), (1.42, 1.68, 1.58)), np.interp(t, (0, 1), (-0.10, -0.22))))
        for n, long, r, lift in ((8, 1.22, 0.100, 0.0), (7, 0.80, 0.092, 0.055), (6, 0.42, 0.085, 0.10)):
            for k in range(n):
                t = (k + 0.5) / n
                p = top(t) + (0, 0.02, lift)
                way = unit((s * (0.05 + 0.42 * t), -1, -0.10 - 0.05 * t))
                L_ = long * (1.0 - 0.18 * abs(t - 0.62) * 2)
                q = [p, p + way * L_ * 0.5 + np.array((0, 0, 0.03)), p + way * L_]
                f.path(q, (r, r * 1.02, r * 0.35), 0.010, 10, flat=((0.15 * s, 0, 1), 0.30))
    for k in range(5):                                                                             # queue
        a = (k - 2) * 0.17
        f.path([(a * 0.6, 0.66, -0.38), (a * 1.6, 0.30, -0.66), (a * 2.4, 0.02, -0.88)], (0.10, 0.105, 0.045), 0.012, 10, flat=((0, 0.6, 1), 0.32))
    f.path([(0.17, 0.72, 0.10), (0.185, 0.46, 0.14), (0.185, 0.27, 0.13)], (0.14, 0.085, 0.060), 0.04, 10, both=True)
    for s in (-1, 1):
        for a in (-0.45, 0.0, 0.45):
            d = np.array((np.sin(a), 0, np.cos(a)))
            p = np.array((s * 0.185, 0.25, 0.12))
            f.path([p, p + d * 0.17 + UP * 0.02, p + d * 0.32 - UP * 0.09], (0.052, 0.046, 0.012), 0.015, 8)

    def scales(p, n):                                                                              # petites plumes de la poitrine
        u, y = np.arctan2(p[:, 0], p[:, 2] + 0.2) * 0.42 / 0.105, p[:, 1] / 0.105
        r = np.floor(y)
        q = np.abs((u + 0.5 * (r % 2)) % 1 - 0.5)
        t = y - r - 0.9 * q
        t = t - np.floor(t)
        out = np.clip((0.44 - np.abs(p[:, 0])) / 0.08, 0, 1) * np.clip((p[:, 1] - 0.62) / 0.1, 0, 1) * np.clip((1.72 - p[:, 1]) / 0.08, 0, 1) * np.clip((p[:, 2] + 0.02) / 0.06, 0, 1)
        return (0.034 * (t - 0.5) * out).astype(np.float32)
    f.push(scales, (-0.5, 0.6, -0.05), (0.5, 1.75, 0.6), band=0.08)
    _rough(f, L, 0.006, 0.30, 25)
    lines = [[(-0.13, 2.06, 0.20), (0, 2.09, 0.24), (0.13, 2.06, 0.20)], [(0, 2.09, 0.24), (0, 2.02, 0.40), (0, 1.965, 0.60)],
             _spiral((0.62, 1.66, 0.0), (1, 0, 0), (0, 1, 0), 0.10, 1.4, 1, [(0.90, 1.68, 0.0), (1.10, 1.62, 0.0)]),
             _spiral((-0.62, 1.66, 0.0), (-1, 0, 0), (0, 1, 0), 0.10, 1.4, 1, [(-0.90, 1.68, 0.0), (-1.10, 1.62, 0.0)]),
             [(0.22, 1.30, 0.40), (0, 1.12, 0.48), (-0.22, 1.30, 0.40)], [(0.20, 1.10, 0.40), (0, 0.92, 0.46), (-0.20, 1.10, 0.40)]]
    _keep(L, f, 'corbeau', folder, 9000, _carve(f, lines))


BEASTS = dict(renard=fox, corbeau=crow, loup=wolf)


def load(folder, name):
    d = np.load(os.path.join(folder, 'bete_%s.npz' % name))
    return d['v'].astype(float), d['f'], d['n'].astype(float), d['k'].astype(float), [d[k].astype(float) for k in sorted(d.files) if k[0] == 'g']


def stone(bag, mat, v, f, n, tint, scale=1.0, rng=None):
    """Maille sculptée : l'image est plaquée selon la face, les normales viennent du volume."""
    g = f.ravel()
    p, m = v[g], n[g]
    face = np.cross(p[1::3] - p[0::3], p[2::3] - p[0::3])
    axis = np.repeat(np.abs(face).argmax(1), 3)
    sign = np.sign(np.repeat(face[np.arange(len(face)), np.abs(face).argmax(1)], 3))
    a = np.where(axis == 0, -p[:, 2] * sign, np.where(axis == 1, p[:, 0], p[:, 0] * sign))
    b = np.where(axis == 1, p[:, 2] * sign, -p[:, 1])
    o = rng.random(2) if rng is not None else np.zeros(2)
    uv = np.stack([a / TILE[mat][0], b / TILE[mat][1]], 1) / scale + o
    c = np.asarray(tint, float)
    return bag.add(mat, p, np.arange(len(p)).reshape(-1, 3), uv, np.clip(c[g] if c.ndim == 2 else c, 0, 1), m)


def beast(folder, name, mat, base, high=None, low=None, top=None, top_share=0.75, mark=None, mark_mat='cristal', size=1.0, seed=0, tile=1.0):
    """Une statue habillée. high : teinte des arêtes ; low : des creux ; top : ce qui s'est posé dessus (neige, mousse) ; mark : couleur des gravures."""
    v, f, n, k, lines = load(folder, name)
    bag = Bag()
    c = np.tile(np.asarray(base, float), (len(v), 1))
    if low is not None:
        c = mix(c, low, step(-2, -22, k)[:, None] * 0.85)
    if high is not None:
        c = mix(c, high, step(3, 26, k)[:, None] * 0.75)
    if top is not None:
        c = mix(c, top, (top_share * step(0.45, 0.85, n[:, 1]))[:, None])
    stone(bag, mat, v, f, n, c, tile, np.random.default_rng(seed))
    if mark is not None:
        for a in lines:
            d = unit(np.gradient(a, axis=0))
            near = ((a[:, None] - v[None]) ** 2).sum(2).argmin(1)
            up = n[near]
            side = unit(np.cross(d, up))
            w = 0.021 * np.sin(np.linspace(0.30, np.pi - 0.30, len(a)))[:, None]
            q = a + up * 0.006                                                         # juste au-dessus du sillon, allégé avec la maille
            P = np.stack([q - side * w, q + side * w], 1)
            m, o = len(a), np.arange(len(a) - 1) * 2
            F = np.concatenate([np.stack([o, o + 1, o + 2], 1), np.stack([o + 1, o + 3, o + 2], 1)])
            F = np.concatenate([F, F[:, ::-1]])
            bag.add(mark_mat, P.reshape(-1, 3), F, np.stack([P.reshape(-1, 3)[:, 0], P.reshape(-1, 3)[:, 1]], 1), mark, np.repeat(up, 2, 0))
    return Bag().merge(bag, scale=size) if size != 1.0 else bag


if __name__ == '__main__':
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    tools = _tools()
    for which in sys.argv[2:] or list(BEASTS):
        BEASTS[which](tools, out)
