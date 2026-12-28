"""Les os du dragon ancêtre (47.2) : crâne, mâchoire et vertèbre sculptés en volume ; côtes et doigts d'aile balayés.

    python ossements.py <dossier> [crane machoire vertebre omoplate]

Le crâne regarde vers +z, la mâchoire est celle de droite (+x), la vertèbre s'enfile le long de z.
"""
import os
import sys

import numpy as np

from baleine import _rough, _tools
from chantier import TILE, UP, Bag, along, mix, round_section, spline, step, sweep, tints, unit
from gardiens import _carve, _keep, beast

IVORY = np.array((0.95, 0.92, 0.86))


def _tooth(f, at, way, long, r, k=0.010, both=True):
    """Croc : un cône effilé, courbé vers l'arrière."""
    at, way = np.asarray(at, float), unit(way)
    f.path([at - way * long * 0.10, at + way * long * 0.35 + np.array((0, 0, 0.05 * long)), at + way * long * 0.72 + np.array((0, 0, 0.01 * long)), at + way * long - np.array((0, 0, 0.13 * long))], (r, r * 0.86, r * 0.48, r * 0.03), k, 14, both=both)


def skull(L, folder):
    """Crâne de 3,7 de long : museau en bec, arcades froncées, joues en épines, crocs inégaux, cornes en lyre."""
    h = 0.030
    f = L.Field(L.ticks(-1.95, 1.95, h * 1.2, (-0.95, 0.95, h * 0.82)), L.ticks(-1.15, 2.45, h * 1.2, (-0.75, 1.15, h * 0.82)), L.ticks(-3.1, 2.35, h * 1.2, (-1.1, 2.3, h * 0.82)))
    f.ell((0, 0.50, -0.72), (0.55, 0.44, 0.70), 0.06)                                                    # boîte du crâne
    f.path([(0, 0.62, -0.30), (0, 0.57, 0.40), (0, 0.43, 1.05), (0, 0.33, 1.55), (0, 0.22, 1.92)], (0.42, 0.35, 0.25, 0.19, 0.11), 0.07, 28, flat=((0, 1, 0), 0.86))
    f.path([(0, 0.30, 1.72), (0, 0.20, 1.98), (0, -0.02, 2.12), (0, -0.20, 2.10)], (0.15, 0.13, 0.075, 0.012), 0.05, 14)     # le bec
    f.path([(0.60, 0.20, -0.25), (0.54, 0.08, 0.28), (0.45, 0.14, 0.74), (0.36, 0.03, 1.20), (0.21, 0.13, 1.62), (0.09, 0.17, 1.92)], (0.15, 0.155, 0.125, 0.150, 0.110, 0.085), 0.06, 36, both=True)
    f.path([(0.20, 0.80, 0.20), (0.24, 0.72, 0.62), (0.19, 0.60, 1.10), (0.13, 0.50, 1.50)], (0.05, 0.062, 0.055, 0.045), 0.04, 20, both=True)     # carène du museau
    f.path([(0.46, 0.92, -0.98), (0.72, 1.06, -0.52), (0.72, 0.94, 0.02), (0.46, 0.72, 0.46), (0.24, 0.62, 0.74)], (0.12, 0.17, 0.165, 0.115, 0.05), 0.05, 26, both=True)     # arcades froncées
    f.path([(0.76, 1.08, -0.42), (0.98, 1.24, -0.70), (1.08, 1.46, -1.04)], (0.115, 0.075, 0.006), 0.03, 14, both=True)
    f.path([(0.77, 1.00, -0.08), (0.94, 1.12, -0.26), (1.02, 1.26, -0.46)], (0.085, 0.055, 0.006), 0.03, 12, both=True)
    f.path([(0.55, 0.24, 0.02), (0.86, 0.12, -0.38), (0.96, 0.02, -0.82), (0.80, -0.06, -1.16)], (0.12, 0.135, 0.155, 0.16), 0.05, 20, both=True)     # pommettes
    f.path([(0.60, 0.62, -0.92), (0.82, 0.28, -1.12), (0.78, -0.20, -1.14)], (0.17, 0.15, 0.16), 0.06, 14, both=True)
    f.ell((0, 0.32, -1.40), (0.30, 0.27, 0.22), 0.08)
    f.ell((0.66, 0.52, 0.0), (0.30, 0.25, 0.37), 0.03, (0.10, 0.50, -0.25), 'cut', both=True)                 # orbites
    f.ell((0.44, 0.50, -0.04), (0.32, 0.20, 0.25), 0.03, None, 'cut', both=True)
    f.ell((0.50, 0.42, 0.50), (0.18, 0.13, 0.20), 0.03, (0.30, 0.30, 0), 'cut', both=True)                     # fenêtres du museau
    f.ell((0.40, 0.33, 0.92), (0.14, 0.085, 0.16), 0.03, (0.25, 0.30, 0), 'cut', both=True)
    f.ell((0.185, 0.41, 1.62), (0.085, 0.055, 0.16), 0.02, (0.30, 0.35, 0.35), 'cut', both=True)                  # narines fendues
    f.ell((0.64, 0.30, -0.70), (0.40, 0.13, 0.19), 0.03, None, 'cut', both=True)
    f.path([(0, 0.0, -1.2), (0, 0.10, 0.0), (0, 0.09, 1.0), (0, 0.10, 1.70)], (0.36, 0.38, 0.27, 0.10), 0.05, 20, 'cut', flat=((0, 1, 0), 0.60))      # palais creux
    for k, z in enumerate(np.linspace(-0.05, 1.05, 6)):
        f.path([(-0.31 + 0.035 * k, 0.24, z), (0, 0.30, z + 0.03), (0.31 - 0.035 * k, 0.24, z)], 0.026, 0.02, 10)
    f.path([(0, 0.52, 1.36), (0, 0.80, 1.44), (0, 1.04, 1.28)], (0.115, 0.075, 0.006), 0.05, 12)                      # corne du nez
    for z, t in ((0.98, 0.26), (0.62, 0.30), (0.24, 0.32), (-0.16, 0.34)):                                         # crête d'épines
        y = np.interp(z, (-0.2, 0.4, 1.0), (1.00, 0.88, 0.66))
        f.path([(0, y - 0.08, z), (0, y + t * 0.45, z - 0.10), (0, y + t * 0.85, z - 0.30)], (0.085, 0.050, 0.005), 0.03, 10)
    H = [(0.44, 0.86, -0.82), (0.80, 1.14, -1.16), (1.24, 1.34, -1.66), (1.52, 1.72, -2.12), (1.46, 2.26, -2.42)]
    R = (0.225, 0.205, 0.155, 0.095, 0.008)
    f.path(H, R, 0.05, 34, both=True)                                                                              # grandes cornes
    f.path([(0.88, 0.26, -1.08), (1.20, 0.26, -1.44), (1.46, 0.42, -1.76), (1.56, 0.68, -1.98)], (0.125, 0.10, 0.060, 0.006), 0.04, 20, both=True)
    f.path([(0.82, -0.12, -1.16), (1.08, -0.26, -1.48), (1.26, -0.24, -1.84)], (0.105, 0.070, 0.006), 0.04, 14, both=True)
    f.path([(0.28, 0.90, -1.05), (0.42, 1.26, -1.50), (0.50, 1.50, -1.98)], (0.11, 0.075, 0.006), 0.04, 16, both=True)
    gum = spline([(0.57, 0.08, -0.22), (0.52, -0.05, 0.28), (0.44, 0.03, 0.74), (0.35, -0.10, 1.20), (0.20, 0.03, 1.62), (0.07, 0.08, 1.96)], 60)
    for t, long, r in ((0.03, 0.22, 0.045), (0.11, 0.30, 0.052), (0.19, 0.40, 0.060), (0.27, 0.32, 0.054), (0.35, 0.24, 0.046), (0.43, 0.30, 0.050), (0.52, 0.40, 0.058), (0.62, 0.82, 0.098), (0.72, 0.36, 0.055), (0.80, 0.26, 0.046), (0.88, 0.46, 0.060)):
        _tooth(f, gum[int(t * 59)], (0.12, -1, 0.10), long, r)
    c = spline(H, 60)
    for k in range(8):                                                                                               # anneaux des cornes
        t = 0.08 + 0.095 * k
        i = int(t * 59)
        d = unit(c[i + 1] - c[i - 1])
        u = unit(np.cross(d, UP))
        w = np.cross(u, d)
        r = np.interp(t, np.linspace(0, 1, 5), R) + 0.004
        f.path([c[i] + (u * np.cos(q) + w * np.sin(q)) * r for q in np.linspace(0, 2 * np.pi, 11)], 0.017, 0.018, 22, both=True)
    _rough(f, L, 0.011, 0.34, 5)
    _rough(f, L, 0.004, 0.11, 6)
    seams = [[(0.02, 1.02, -0.80), (-0.03, 1.02, -0.48), (0.03, 1.00, -0.30)],
             [(0.10, 1.00, -0.62), (0.30, 0.98, -0.55), (0.46, 1.02, -0.62)], [(-0.10, 1.00, -0.62), (-0.30, 0.98, -0.55), (-0.46, 1.02, -0.62)],
             [(0.34, 0.80, 0.36), (0.40, 0.62, 0.72), (0.33, 0.45, 1.08), (0.30, 0.26, 1.40)], [(-0.34, 0.80, 0.36), (-0.40, 0.62, 0.72), (-0.33, 0.45, 1.08), (-0.30, 0.26, 1.40)]]
    _keep(L, f, 'crane', folder, 19000, _carve(f, seams, 0.028, 0.030))


def jaw(L, folder):
    """Demi-mâchoire de droite, posée au sol : haute et mince à l'arrière, un éperon au menton, les crocs dressés."""
    h = 0.027
    f = L.Field(np.arange(-0.60, 0.45 + h, h), np.arange(-0.50, 1.60 + h, h), np.arange(-1.65, 2.35 + h, h))
    thin = ((1, 0, 0), 0.42)
    f.path([(0.06, 0.52, -1.30), (0.09, 0.30, -0.80), (0.06, 0.16, 0.0), (-0.05, 0.12, 0.95), (-0.24, 0.14, 1.60), (-0.38, 0.20, 1.98)], (0.24, 0.40, 0.29, 0.22, 0.21, 0.13), 0.05, 36, flat=thin)
    f.path([(0.07, -0.02, -0.95), (0.05, -0.08, 0.1), (-0.05, -0.05, 1.0), (-0.28, -0.04, 1.75)], (0.10, 0.085, 0.080, 0.090), 0.05, 26)       # bord du bas, arrondi
    f.path([(0.08, 0.60, -0.72), (0.06, 1.00, -0.90), (0.05, 1.30, -1.20)], (0.28, 0.20, 0.05), 0.06, 14, flat=((1, 0, 0), 0.34))
    f.ell((0.07, 0.66, -1.42), (0.17, 0.12, 0.13), 0.05)
    f.path([(0.08, -0.05, -1.05), (0.12, -0.22, -1.32), (0.14, -0.24, -1.60)], (0.11, 0.08, 0.008), 0.04, 12)
    f.ell((0.17, 0.34, -0.55), (0.10, 0.13, 0.30), 0.03, None, 'cut')
    for z in (0.35, 0.72, 1.06):
        f.ell((0.12 - 0.08 * z, 0.10, z), (0.06, 0.028, 0.05), 0.015, None, 'cut')
    f.path([(-0.34, 0.04, 1.86), (-0.35, -0.22, 2.02), (-0.33, -0.42, 1.96)], (0.115, 0.075, 0.008), 0.04, 12)                         # éperon du menton
    gum = spline([(0.08, 0.60, -0.45), (0.06, 0.38, 0.0), (0.00, 0.33, 0.55), (-0.08, 0.32, 1.05), (-0.24, 0.33, 1.60), (-0.38, 0.30, 1.96)], 60)
    for t, long, r in ((0.05, 0.26, 0.046), (0.15, 0.34, 0.052), (0.25, 0.42, 0.058), (0.35, 0.30, 0.050), (0.45, 0.38, 0.054), (0.55, 0.46, 0.060), (0.65, 0.32, 0.050), (0.77, 0.80, 0.090), (0.88, 0.36, 0.052), (0.97, 0.44, 0.056)):
        _tooth(f, gum[int(t * 59)], (0.10, 1, 0.14), long, r, both=False)
    _rough(f, L, 0.009, 0.32, 15)
    _rough(f, L, 0.004, 0.11, 16)
    _keep(L, f, 'machoire', folder, 5200, _carve(f, [[(0.20, 0.30, -0.95), (0.17, 0.12, -0.2), (0.15, 0.08, 0.3)]], 0.024, 0.024))


def blade_bone(L, folder):
    """Omoplate debout, qui sert de stèle : un col étroit, un éventail creusé, l'épine au dos. Haute de 2,2, face vers +z."""
    h = 0.026
    f = L.Field(np.arange(-0.98, 0.98 + h, h), np.arange(-0.30, 2.25 + h, h), np.arange(-0.48, 0.34 + h, h))
    wide = [(-0.24, 0.24), (-0.20, 0.21), (-0.28, 0.27), (-0.50, 0.40), (-0.72, 0.58), (-0.86, 0.72), (-0.90, 0.80), (-0.86, 0.80)]
    ys = np.array((-0.3, 0.15, 0.50, 0.90, 1.30, 1.65, 1.92, 2.12))
    a, b = np.array(wide).T
    def fan(X, Y, Z):
        lo, hi = np.interp(Y, ys, a), np.interp(Y, ys, b)
        mid, half = (lo + hi) / 2, (hi - lo) / 2
        t = (X - mid) / half
        edge = (np.abs(t) - 1) * half                                              # distance au bord
        lid = Y - (2.10 + 0.05 * np.sin(X * 6 + 1.0) - 0.62 * np.abs(t) ** 2.4 + 0.10 * X)
        rim = np.exp(-(np.minimum(-edge, np.maximum(-lid, 0)) / 0.10) ** 2)
        thick = 0.075 + 0.060 * rim + 0.10 * np.clip((0.5 - Y) / 0.5, 0, 1)
        bend = 0.16 * t * t * np.clip(Y - 0.2, 0, 1.2) - 0.02
        return np.maximum(np.maximum(np.abs(Z - bend) - thick, edge * 0.8), lid * 0.8)
    f.shape(fan, (-0.98, -0.30, -0.48), (0.98, 2.25, 0.34), 0.03)
    f.path([(0.05, 0.10, -0.06), (0.10, 0.70, -0.22), (0.14, 1.30, -0.26), (0.18, 1.85, -0.10)], (0.10, 0.10, 0.085, 0.03), 0.05, 20)     # l'épine, au dos
    f.ell((0, 0.02, 0.02), (0.36, 0.22, 0.26), 0.08)                                                                          # la tête, dans la neige
    f.ell((0.56, 1.42, 0), (0.05, 0.075, 0.4), 0.02, (0, 0, 0.4), 'cut')                                                          # un trou d'usure
    _rough(f, L, 0.006, 0.40, 35)
    _keep(L, f, 'omoplate', folder, 4200, [])


def vertebra(L, folder):
    """Vertèbre : un corps en bobine, l'arche, une épine penchée en arrière et deux ailerons."""
    h = 0.032
    f = L.Field(np.arange(-1.15, 1.15 + h, h), np.arange(-0.50, 1.85 + h, h), np.arange(-0.72, 0.72 + h, h))
    f.path([(0, 0, -0.46), (0, 0, -0.32), (0, 0.02, 0.0), (0, 0, 0.32), (0, 0, 0.46)], (0.40, 0.41, 0.29, 0.41, 0.40), 0.03, 16)
    f.ell((0, 0, 0.56), (0.30, 0.30, 0.12), 0.04, None, 'cut')
    f.path([(0, 0.40, -0.34), (0, 0.44, 0.34)], (0.27, 0.25), 0.05, 8)
    f.path([(0, 0.36, -0.7), (0, 0.36, 0.7)], 0.105, 0.02, 4, 'cut')
    f.path([(0, 0.52, 0.06), (0, 1.02, -0.06), (0, 1.42, -0.24), (0, 1.70, -0.48)], (0.24, 0.19, 0.15, 0.03), 0.05, 18, flat=((1, 0, 0), 0.42))
    f.path([(0.22, 0.30, 0.02), (0.66, 0.42, -0.06), (1.0, 0.34, -0.20)], (0.17, 0.12, 0.085), 0.05, 12, both=True, flat=((0, 1, 0), 0.6))
    f.ell((0.20, 0.52, 0.42), (0.11, 0.09, 0.16), 0.04, both=True)
    f.ell((0.20, 0.50, -0.44), (0.11, 0.08, 0.16), 0.04, both=True)
    f.ell((0.40, 0.10, 0.0), (0.10, 0.12, 0.16), 0.03, None, 'cut', both=True)
    _rough(f, L, 0.014, 0.34, 25)
    _keep(L, f, 'vertebre', folder, 1300, [])


BONES = dict(crane=skull, machoire=jaw, vertebre=vertebra, omoplate=blade_bone)


def bone(folder, name, tint=IVORY, snow=None, share=0.8, mark=None, tile=0.6, seed=0):
    """Os sculpté prêt à poser : arêtes claires, creux bruns ; snow : teinte de ce qui s'est posé dessus."""
    return beast(folder, name, 'fossile', tint, (1, 1, 0.98), (0.46, 0.42, 0.40), snow, share, mark, 'cristal', 1.0, seed, tile)


def shaft(bag, points, r, rng, n=14, sides=10, flat=0.88, ends=(1.75, 1.6), tint=IVORY, up=None, mat='fossile'):
    """Os long : fin au milieu, renflé aux deux bouts, avec deux condyles à chaque tête."""
    p = spline(points, n)
    t = np.linspace(0, 1, n)
    k = np.interp(t, (0, 0.03, 0.09, 0.22, 0.50, 0.78, 0.91, 0.97, 1), (ends[0] * 0.55, ends[0] * 0.95, ends[0] * 0.92, 1.02, 0.78, 0.98, ends[1] * 0.92, ends[1] * 0.95, ends[1] * 0.55))
    c = np.asarray(tints(rng, tint, 0.04, 0.004))[None] * np.interp(t, (0, 0.12, 0.3, 0.7, 0.88, 1), (0.86, 0.93, 1.03, 1.03, 0.93, 0.86))[:, None]
    a = -np.linspace(0, 2 * np.pi, sides, endpoint=False)
    sweep(bag, mat, p, np.stack([np.cos(a), np.sin(a) * flat], 1) * r, up, np.clip(c, 0, 1), rng, scale=np.stack([k, k], 1))
    if r > 0.3:
        for end, o, e in ((p[0], unit(p[0] - p[1]), ends[0]), (p[-1], unit(p[-1] - p[-2]), ends[1])):
            if e < 1:
                continue
            side = unit(np.cross(o, UP if abs(o[1]) < 0.9 else (1.0, 0, 0)))
            for s in (-1, 1):
                knob(bag, end - o * r * 0.35 + side * s * r * e * 0.52, r * e * 0.66, rng, tint, mat)
    return p


def knob(bag, at, r, rng, tint=IVORY, mat='fossile'):
    """Condyle : une boule un peu bosselée."""
    from chantier import boulder
    boulder(bag, at, (2 * r,) * 3, int(rng.integers(1 << 30)), 1, mat, np.asarray(tint) * 0.97, rough=0.05, cuts=0, soft=1.0)


def rib(bag, points, r, rng, n=20, broken=False, tint=IVORY, tip=0.34, sides=10):
    """Côte : ovale, creusée d'une gouttière derrière, épaissie à l'attache ; broken : cassée net, la moelle luit."""
    p = spline(points, n)
    t = np.linspace(0, 1, n)
    k = np.interp(t, (0, 0.03, 0.09, 0.18, 0.5, 0.86, 0.96, 1), (0.8, 1.35, 1.20, 0.90, 1.12, 0.90, 0.62, tip * 0.6) if not broken else (0.8, 1.35, 1.20, 0.90, 1.10, 1.0, 0.95, 0.9))
    a = -np.linspace(0, 2 * np.pi, sides, endpoint=False)
    q = np.stack([np.cos(a), 0.66 * np.sin(a) * (1 - 0.28 * np.exp(-((a + 1.5 * np.pi) / 0.5) ** 2))], 1)
    c = np.asarray(tints(rng, tint, 0.05, 0.004))[None] * np.interp(t, (0, 0.15, 0.4, 0.9, 1), (0.84, 0.94, 1.03, 1.0, 0.86))[:, None]
    sweep(bag, 'fossile', p, q * r, None, np.clip(c, 0, 1), rng, scale=np.stack([k, k], 1))
    if broken:
        marrow(bag, p[-1], unit(p[-1] - p[-2]), r * 0.66, rng)
    return p


def marrow(bag, at, way, r, rng, tone=(0.46, 0.80, 1.0)):
    """Os brisé : esquilles, et la moelle devenue lumière."""
    from glacier import basis, shard
    m = basis(way)
    for k in range(5):
        a = k * 1.257 + rng.uniform(-0.3, 0.3)
        o = m @ np.array((np.cos(a), 0, np.sin(a)))
        shard(bag, 'fossile', at + o * r * 0.95 - unit(way) * r * 0.4, unit(way) * r * rng.uniform(1.0, 2.4) + o * r * 0.2, r * 0.36, rng, IVORY * 0.95, 5, 0.6, 1.0, 1.0, 0.9)
    shard(bag, 'cristal', at - unit(way) * r * 0.5, unit(way) * r * 1.5, r * 0.62, rng, tone, 6, 0.5, 1.0, 1.0, 0.9)
    bag.halos.append([*(at + unit(way) * r * 0.8), '6cc8ff', 3.2 * r + 0.8])


if __name__ == '__main__':
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    tools = _tools()
    for which in sys.argv[2:] or list(BONES):
        BONES[which](tools, out)
