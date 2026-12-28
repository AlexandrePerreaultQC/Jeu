"""Les géants de pierre (47.1), sculptés en volume puis allégés.

    python geants.py <dossier> [porteur gardien]        # sculpte et range les mailles (bete_*.npz, lues par gardiens.load)
Tous regardent vers +z, pieds à y = 0. Le porteur, haut d'environ 2,8 m avant agrandissement, soutient une
dalle à bout de bras ; le gardien lève son épée vers +x (son jumeau est le même, en miroir).
"""
import os
import sys

import numpy as np

from baleine import _rough, _tools
from chantier import UP, spline, unit
from gardiens import _carve, _keep, _spiral


def _head(f, c, r, look, helmet=False, long=0.78):
    """Tête barbue. c : milieu du crâne ; r : taille ; look : vers où elle regarde (dans le plan yz) ; long : barbe, en mètres."""
    z = unit(look)
    y = unit(np.cross(z, (1.0, 0, 0)))
    y = y if y[1] > 0 else -y
    pitch = float(np.arcsin(np.clip(z[1], -1, 1)))
    at = lambda a, b, d: tuple(np.asarray(c, float) + np.array((a, 0, 0)) * r + y * b * r + z * d * r)
    rot = (pitch, 0, 0)
    f.ell(c, (0.84 * r, 1.0 * r, 0.96 * r), 0.03, rot)
    f.ell(at(0, -0.48, 0.22), (0.68 * r, 0.52 * r, 0.62 * r), 0.05, rot)                      # mâchoire
    f.ell(at(0.46, -0.20, 0.60), (0.26 * r, 0.20 * r, 0.22 * r), 0.04, rot, both=True)           # pommettes
    f.path([at(-0.68, 0.10, 0.62), at(-0.36, 0.22, 0.93), at(0, 0.12, 1.00), at(0.36, 0.22, 0.93), at(0.68, 0.10, 0.62)], (0.12 * r, 0.20 * r, 0.14 * r, 0.20 * r, 0.12 * r), 0.03, 22)      # arcade
    f.ell(at(0.34, -0.06, 1.02), (0.20 * r, 0.115 * r, 0.17 * r), 0.02, rot, 'cut', both=True)
    f.ell(at(0.335, -0.065, 0.835), (0.165 * r, 0.115 * r, 0.115 * r), 0.006, rot, both=True)       # œil
    f.path([at(0.17, -0.02, 0.93), at(0.34, 0.055, 0.96), at(0.52, -0.05, 0.86)], 0.035 * r, 0.008, 10, both=True)   # paupière
    f.path([at(0, 0.14, 0.96), at(0, -0.14, 1.16), at(0, -0.36, 1.26)], (0.12 * r, 0.15 * r, 0.20 * r), 0.03, 12)      # nez
    f.ell(at(0.15, -0.40, 1.10), (0.12 * r, 0.11 * r, 0.13 * r), 0.02, rot, both=True)
    drop = lambda p, k, d=0.0, side=0.0: tuple(np.asarray(p) + np.array((side * r, -k * r, d * r)))
    m = long / r
    f.ell(at(0, -0.92, 0.52), (0.66 * r, 0.50 * r, 0.44 * r), 0.05, rot)                            # masse de la barbe
    for k in range(9):                                                                              # mèches ondulées
        a = (k - 4) / 4 * 0.74
        p = at(a, -0.42 - 0.30 * (1 - abs(a)), 0.86 - 0.52 * abs(a) ** 1.5)
        s = 0.10 * (-1) ** k
        q = drop((p[0] * 0.55, p[1], p[2]), m * (0.98 - 0.42 * abs(a) + 0.08 * (k % 2)), 0.02)
        f.path([p, drop(p, m * 0.28, 0.16, s), drop((p[0] * 0.86, p[1], p[2]), m * 0.62, 0.12, -s), q], (0.17 * r, 0.21 * r, 0.17 * r, 0.02 * r), 0.016, 24)
    f.path([at(0.03, -0.56, 1.10), at(0.32, -0.60, 1.06), at(0.62, -0.84, 0.86), at(0.80, -1.22, 0.80), at(0.74, -1.55, 0.92)], (0.15 * r, 0.20 * r, 0.15 * r, 0.10 * r, 0.02 * r), 0.016, 22, both=True)      # moustache
    for k in range(3):                                                                              # anneaux de barbe
        q = drop(at(0, -0.80, 0.94), m * (0.40 + 0.20 * k), 0.16)
        f.path([(q[0] + 0.23 * r * np.sin(t) * (1 - 0.16 * k), q[1], q[2] + 0.23 * r * np.cos(t) * (1 - 0.16 * k)) for t in np.linspace(0, 2 * np.pi, 13)], 0.05 * r, 0.006, 26)
    if helmet:                                                                                      # casque à lunettes, crête et joues de fer
        f.ell(at(0, 0.36, -0.04), (0.99 * r, 0.84 * r, 1.10 * r), 0.01, rot)
        f.path([at(np.sin(t) * 1.02, 0.20 - 0.10 * np.cos(t), np.cos(t) * 1.10 - 0.03) for t in np.linspace(0, 2 * np.pi, 21)], 0.095 * r, 0.008, 44)
        for s in (-1, 1):
            f.path([at(s * (0.36 + 0.30 * np.sin(t)), -0.04 + 0.23 * np.cos(t), 1.05 - 0.26 * (0.36 + 0.30 * np.sin(t)) ** 2) for t in np.linspace(0, 2 * np.pi, 17)], 0.072 * r, 0.008, 34)
        f.path([at(0, 0.10, 1.12), at(0, -0.36, 1.40)], (0.12 * r, 0.09 * r), 0.01, 8, flat=(tuple(z), 0.55))
        f.path([at(0, 0.16, 1.10), at(0, 0.92, 0.80), at(0, 1.30, 0.0), at(0, 0.96, -0.86), at(0, 0.10, -1.16)], (0.11 * r, 0.15 * r, 0.20 * r, 0.15 * r, 0.10 * r), 0.012, 30)
        f.path([at(0.92, 0.10, 0.25), at(0.90, -0.42, 0.38), at(0.70, -0.86, 0.55)], (0.26 * r, 0.24 * r, 0.10 * r), 0.012, 12, flat=((1, 0, 0), 0.32), both=True)
    else:
        for k in range(11):                                                                         # cheveux tirés en arrière, bandeau
            t = (k - 5) / 5
            f.path([at(t * 0.74, 0.46 - 0.22 * abs(t), 0.66 - 0.35 * abs(t)), at(t * 0.86, 0.96 - 0.46 * abs(t), 0.0), at(t * 0.92, 0.10 - 0.1 * abs(t), -0.90), at(t * 1.0, -0.95, -0.95)], (0.10 * r, 0.17 * r, 0.18 * r, 0.10 * r), 0.014, 18)
        for s in (-1, 1):                                                                           # deux nattes devant les épaules
            for k in range(6):
                q = at(s * (0.94 + 0.03 * k), -0.10 - 0.30 * k, 0.12 + 0.05 * k)
                f.ell((q[0] + 0.03 * r * (-1) ** k, q[1], q[2]), (0.17 * r, 0.21 * r, 0.16 * r), 0.012, (0, 0, 0.4 * (-1) ** k))
        f.path([at(np.sin(t) * 0.92, 0.40, np.cos(t) * 1.00) for t in np.linspace(0, 2 * np.pi, 21)], 0.085 * r, 0.008, 44)
        f.ell(at(0, 0.42, 1.06), (0.18 * r, 0.18 * r, 0.09 * r), 0.008, rot)


def _hand(f, wrist, way, palm, size, k=0.02, curl=0.6):
    """Main ouverte : way, vers les doigts ; palm, où regarde la paume."""
    way, palm = unit(way), unit(palm)
    side = np.cross(way, palm)
    c = np.asarray(wrist, float) + way * size * 0.50
    f.path([np.asarray(wrist, float), c, c + way * size * 0.30], (size * 0.40, size * 0.56, size * 0.52), k, 8, flat=(palm, 0.45))
    for j, t in enumerate((-0.40, -0.13, 0.14, 0.40)):
        p = c + way * size * 0.55 + side * t * size
        L = size * (0.78, 0.92, 0.88, 0.70)[j]
        f.path([p, p + way * L * 0.55 + palm * L * 0.10 * curl, p + way * L * (1 - 0.35 * curl) + palm * L * 0.55 * curl], (size * 0.155, size * 0.145, size * 0.10), 0.012, 8)
    p = c - side * size * 0.45
    f.path([p, p - side * size * 0.30 + way * size * 0.32, p - side * size * 0.26 + way * size * 0.66 + palm * size * 0.15], (size * 0.18, size * 0.16, size * 0.10), 0.02, 8)


def bearer(L, folder):
    """Le porteur : il soutient le sommet à bout de bras, la tête baissée vers ceux qui montent."""
    h = 0.024
    f = L.Field(L.ticks(-1.45, 1.45, h, (-0.36, 0.36, 0.0135)), L.ticks(-0.15, 3.12, h, (1.35, 2.58, 0.0145)), L.ticks(-0.70, 1.05, h, (0.12, 0.86, 0.0145)))
    f.path([(0.26, 1.02, 0.0), (0.36, 0.58, 0.20), (0.36, 0.10, 0.06)], (0.27, 0.215, 0.17), 0.05, 16, both=True)             # jambes
    f.ell((0.37, 0.52, 0.27), (0.14, 0.15, 0.11), 0.05, both=True)
    f.ell((0.38, 0.05, 0.20), (0.17, 0.11, 0.30), 0.04, both=True)
    for k in range(-1, 2):
        f.path([(0.38 + k * 0.085, 0.08, 0.36), (0.38 + k * 0.10, 0.05, 0.50)], (0.055, 0.05), 0.015, 5, both=True)
    f.ell((0, 1.08, 0), (0.42, 0.26, 0.30), 0.06)
    f.ell((0, 1.34, 0.06), (0.39, 0.30, 0.31), 0.06)
    f.ell((0, 1.68, 0.02), (0.53, 0.35, 0.34), 0.08)
    f.ell((0.23, 1.74, 0.27), (0.26, 0.18, 0.13), 0.04, (0.2, 0.25, 0.25), both=True)                               # poitrine
    for y, w in ((1.46, 0.13), (1.30, 0.13), (1.15, 0.12)):                                                    # ventre
        f.ell((0.115, y, 0.345), (w, 0.075, 0.06), 0.02, both=True)
    f.path([(0.45, 1.60, 0.16), (0.40, 1.42, 0.24), (0.33, 1.26, 0.26)], (0.08, 0.07, 0.04), 0.03, 10, both=True)
    f.path([(0.16, 2.02, 0.02), (0.40, 2.06, -0.02), (0.62, 2.00, 0.0)], (0.18, 0.20, 0.20), 0.07, 10, both=True)             # trapèzes
    f.ell((0.64, 1.98, 0.02), (0.235, 0.23, 0.23), 0.06, both=True)
    f.path([(0.66, 2.00, 0.02), (0.86, 2.14, 0.14), (1.02, 2.28, 0.20)], (0.20, 0.205, 0.155), 0.05, 12, both=True)
    f.ell((0.86, 2.23, 0.15), (0.13, 0.11, 0.13), 0.05, both=True)                                              # biceps
    f.path([(1.03, 2.28, 0.20), (0.99, 2.50, 0.13), (0.90, 2.74, 0.02)], (0.155, 0.150, 0.10), 0.04, 12, both=True)
    for y in (2.60, 2.66):
        f.path([(0.94 + 0.13 * np.cos(t), y, 0.06 + 0.13 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 13)], 0.030, 0.008, 26, both=True)      # bracelets de force
    for s in (-1, 1):
        _hand(f, (s * 0.90, 2.76, 0.0), (-s * 0.35, 0.25, 0.75), (0, 1, 0.1), 0.24, curl=0.35)
    f.path([(0, 1.96, 0.05), (0, 2.10, 0.22)], (0.24, 0.23), 0.06, 8)
    _head(f, (0, 2.22, 0.34), 0.285, (0, -0.36, 0.93), long=0.86)
    # Pagne lourd, ceinture tressée, pan orné devant.
    for k in range(17):
        a = (k - 8) / 8 * 2.5
        d = np.array((np.sin(a) * 0.45, 0, np.cos(a) * 0.35))
        f.path([d + UP * 1.12, d * 1.16 + UP * 0.84, d * 1.24 + UP * (0.60 + 0.05 * (k % 2))], (0.075, 0.085, 0.045), 0.03, 10)
    f.path([(0.47 * np.sin(t), 1.12, 0.36 * np.cos(t) + 0.01) for t in np.linspace(0, 2 * np.pi, 25)], 0.070, 0.012, 50, flat=((0, 1, 0), 1.3))
    f.ell((0, 1.12, 0.40), (0.15, 0.13, 0.07), 0.01)
    f.box((0, 0.76, 0.43), (0.15, 0.32, 0.035), 0.02, 0.015, (0.10, 0, 0))
    f.box((0, 2.99, 0.0), (1.25, 0.115, 0.50), 0.02, 0.012)                                                   # la dalle
    f.box((0, 2.86, 0.0), (1.12, 0.035, 0.42), 0.012, 0.010)
    _rough(f, L, 0.008, 0.30, 5)
    _rough(f, L, 0.004, 0.10, 6)
    lines = [_spiral((0, 1.12, 0.47), (1, 0, 0), (0, 1, 0), 0.085, 1.5), [(-0.09, 1.0, 0.47), (0, 0.90, 0.48), (0.09, 1.0, 0.47)], [(-0.09, 0.84, 0.48), (0, 0.74, 0.49), (0.09, 0.84, 0.48)], [(-0.09, 0.68, 0.49), (0, 0.58, 0.50), (0.09, 0.68, 0.49)],
             _spiral((0.27, 1.76, 0.41), (1, 0, 0), (0, 1, 0), 0.10, 1.5, 1, [(0.42, 1.90, 0.30), (0.58, 1.98, 0.25)]), _spiral((-0.27, 1.76, 0.41), (-1, 0, 0), (0, 1, 0), 0.10, 1.5, 1, [(-0.42, 1.90, 0.30), (-0.58, 1.98, 0.25)])]
    lines += [[(x, 2.93, 0.5), (x + 0.03, 3.05, 0.5)] if k % 2 else [(x, 2.93, 0.5), (x + 0.07, 2.99, 0.5), (x, 3.05, 0.5)] for k, x in enumerate(np.linspace(-1.08, 1.05, 18))]
    _keep(L, f, 'porteur', folder, 15000, _carve(f, lines, 0.026, 0.022))


def warden(L, folder):
    """Le gardien de la porte : casque ailé, bouclier rond contre la jambe, épée levée en travers du passage."""
    h = 0.023
    f = L.Field(L.ticks(-1.36, 2.62, h, (-0.33, 0.33, 0.0135)), L.ticks(-0.12, 3.95, h, (1.45, 2.80, 0.0145)), L.ticks(-0.72, 0.92, h, (0.0, 0.60, 0.0145)))
    for s in (-1, 1):
        f.path([(s * 0.21, 1.10, 0.02), (s * 0.26, 0.62, 0.10), (s * 0.27, 0.12, 0.04)], (0.235, 0.18, 0.15), 0.04, 14)
        f.ell((s * 0.28, 0.07, 0.17), (0.145, 0.12, 0.27), 0.03)
        f.path([(s * 0.27 + 0.165 * np.sin(t), 0.44, 0.075 + 0.165 * np.cos(t)) for t in np.linspace(0, 2 * np.pi, 13)], 0.035, 0.01, 26)
    f.ell((0, 1.18, 0.02), (0.38, 0.28, 0.28), 0.05)
    f.ell((0, 1.62, 0.03), (0.47, 0.42, 0.32), 0.06)
    f.ell((0.20, 1.76, 0.26), (0.22, 0.17, 0.10), 0.05, (0, 0.25, 0), both=True)
    for k in range(19):                                                                                         # tunique plissée
        a = (k - 9) / 9 * 2.9
        d = np.array((np.sin(a) * 0.40, 0, np.cos(a) * 0.31 + 0.02))
        f.path([d + UP * 1.20, d * 1.16 + UP * 0.92, d * 1.30 + UP * (0.60 + 0.02 * (k % 3))], (0.065, 0.080, 0.055), 0.03, 10)
    f.path([(0.44 * np.sin(t), 1.22, 0.335 * np.cos(t) + 0.02) for t in np.linspace(0, 2 * np.pi, 25)], 0.060, 0.010, 50)
    f.ell((0, 1.22, 0.37), (0.12, 0.11, 0.06), 0.01)
    # Le manteau : deux grands pans derrière les épaules, retenus par des agrafes.
    for k in range(13):
        a = np.pi + (k - 6) / 6 * 1.55
        d = np.array((np.sin(a), 0, np.cos(a)))
        w = 0.085 + 0.02 * (k % 2)
        f.path([d * (0.42, 0, 0.27) + UP * 1.98, d * (0.60, 0, 0.42) + UP * 1.35, d * (0.72, 0, 0.50) + UP * 0.62, d * (0.80, 0, 0.55) + UP * 0.02], (w, w * 1.25, w * 1.45, w * 1.5), 0.05, 18)
    rng = np.random.default_rng(7)
    for row, (y, rx, rz, n, long) in enumerate(((2.02, 0.56, 0.32, 22, 0.24), (2.10, 0.42, 0.25, 18, 0.20))):         # col de fourrure, en mèches
        for k in range(n):
            t = 2 * np.pi * (k + 0.5 * row) / n
            d = np.array((np.sin(t), 0, np.cos(t)))
            p = np.array((d[0] * rx, y + 0.02 * rng.normal(), d[2] * rz - 0.02))
            f.path([p, p + d * 0.10 - UP * 0.05, p + d * 0.15 - UP * long * rng.uniform(0.8, 1.2)], (0.085, 0.082, 0.012), 0.018, 9)
    f.ell((0.33, 1.92, 0.31), (0.10, 0.10, 0.06), 0.012, both=True)
    f.path([(0, 1.96, 0.02), (0, 2.18, 0.07)], (0.24, 0.21), 0.05, 8)
    _head(f, (0, 2.40, 0.12), 0.265, (0, -0.20, 1.0), helmet=True, long=0.72)
    # Le bras de l'épée, le poing, la lame qui barre le ciel.
    f.ell((0.60, 1.88, 0.0), (0.22, 0.21, 0.21), 0.05)
    f.path([(0.62, 1.90, 0.0), (0.86, 2.02, 0.12), (1.02, 2.16, 0.22)], (0.18, 0.175, 0.14), 0.04, 12)
    f.path([(1.02, 2.16, 0.22), (1.04, 2.40, 0.24), (1.02, 2.62, 0.22)], (0.145, 0.14, 0.095), 0.03, 12)
    f.path([(1.03 + 0.125 * np.sin(t), 2.46, 0.235 + 0.125 * np.cos(t)) for t in np.linspace(0, 2 * np.pi, 13)], 0.035, 0.01, 26)
    grip = np.array((1.02, 2.72, 0.22))
    way = unit((1.42, 1.02, 0.0))
    f.ell(grip, (0.135, 0.125, 0.135), 0.03)
    for k in range(4):
        q = grip + way * (k - 1.5) * 0.062 + np.array((0, 0, 0.10))
        f.path([q + (0.02, 0.075, 0), q + (0, 0, 0.045), q + (-0.01, -0.075, 0)], 0.036, 0.010, 8)
    f.path([grip - way * 0.26, grip + way * 0.22], 0.048, 0.008, 4)
    f.ell(grip - way * 0.30, (0.085, 0.085, 0.085), 0.01)
    n = np.array((-way[1], way[0], 0))
    f.path([grip + way * 0.24 - n * 0.30, grip + way * 0.21, grip + way * 0.24 + n * 0.30], (0.050, 0.065, 0.050), 0.01, 10)
    a, b = grip + way * 0.24, grip + way * 1.92
    f.path([a, a + (b - a) * 0.86, b], (0.125, 0.105, 0.012), 0.008, 22, flat=((0, 0, 1), 0.36))
    f.path([a + way * 0.05 + (0, 0, 0.05), a + (b - a) * 0.70 + (0, 0, 0.045)], (0.026, 0.018), 0.012, 12, 'cut')
    f.path([a + way * 0.05 - (0, 0, 0.05), a + (b - a) * 0.70 - (0, 0, 0.045)], (0.026, 0.018), 0.012, 12, 'cut')
    # Le bouclier, posé contre la jambe gauche, la main sur son bord.
    c = np.array((-0.66, 0.74, 0.36))
    nose = unit((-0.30, 0.06, 1.0))
    f.ell((-0.60, 1.88, 0.0), (0.21, 0.21, 0.21), 0.05)
    f.path([(-0.62, 1.90, 0.0), (-0.80, 1.66, 0.10), (-0.84, 1.48, 0.20)], (0.175, 0.16, 0.13), 0.04, 12)
    f.path([(-0.84, 1.48, 0.20), (-0.78, 1.40, 0.32), (-0.70, 1.33, 0.38)], (0.13, 0.12, 0.09), 0.03, 10)
    _hand(f, (-0.70, 1.36, 0.36), (0.05, -0.30, 0.30), (0.1, -0.6, -0.5), 0.17, curl=0.8)

    def disc(X, Y, Z):
        px, py, pz = X - c[0], Y - c[1], Z - c[2]
        d = px * nose[0] + py * nose[1] + pz * nose[2]
        r = np.sqrt(np.maximum(px * px + py * py + pz * pz - d * d, 0))
        return np.maximum(r - 0.63, np.abs(d + 0.16 * r * r) - 0.045)
    f.shape(disc, c - 0.75, c + 0.75, 0.012)
    u = unit(np.cross(UP, nose))
    w = np.cross(nose, u)
    rim = [c + (u * np.sin(t) + w * np.cos(t)) * 0.61 - nose * 0.055 for t in np.linspace(0, 2 * np.pi, 29)]
    f.path(rim, 0.052, 0.008, 60)
    f.ell(c + nose * 0.05, (0.15, 0.15, 0.13), 0.012)
    _rough(f, L, 0.007, 0.28, 15)
    _rough(f, L, 0.0035, 0.09, 16)
    lines = []
    for k in range(4):
        a0 = k * np.pi / 2 + 0.3
        d = u * np.cos(a0) + w * np.sin(a0)
        e = -u * np.sin(a0) + w * np.cos(a0)
        lines.append(_spiral(c + d * 0.37 + nose * 0.02, d, e, 0.13, 1.4, 1, [c + d * 0.30 + e * 0.24 + nose * 0.02, c + d * 0.05 + e * 0.27 + nose * 0.03]))
    lines += [_spiral((0, 1.22, 0.43), (1, 0, 0), (0, 1, 0), 0.07, 1.4)]
    for k in range(6):
        q = a + (b - a) * (0.10 + 0.11 * k) + np.array((0, 0, 0.05))
        lines.append([q - n * 0.035, q + way * 0.05, q + n * 0.035] if k % 2 else [q - n * 0.035, q + n * 0.035])
    _keep(L, f, 'gardien', folder, 17000, _carve(f, lines, 0.024, 0.020))


GIANTS = dict(porteur=bearer, gardien=warden)

if __name__ == '__main__':
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    tools = _tools()
    for which in sys.argv[2:] or list(GIANTS):
        GIANTS[which](tools, out)
