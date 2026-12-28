"""Golem de magma n° 3 d'Opus : le Cœur de météorite.

C'est l'étoile tombée elle-même. La croûte brûlée s'est fendue sur un colosse de fer-nickel, gravé
d'étoiles croisées comme les vraies météorites. Derrière sa tête, une moitié de l'astre est restée
ouverte : une géode géante, tapissée de cristaux d'olivine qui luisent comme une auréole.

python opus_3.py <copie du jeu> <dossier de sortie> [brouillon]
"""
import math
import os
import random
import sys

GAME, DEST = sys.argv[1], sys.argv[2]
DRAFT = 'brouillon' in sys.argv[3:]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(GAME, 'tools/blender'), HERE]
import numpy as np
from scipy.spatial import cKDTree

import coulee as G
import armurerie as R
import commun as C
import feu as B
import forme
import meteore as E
import opus_lib as L
import opus_peinture as T
import verre as V

F = np.float32
STEP = 1.45 if DRAFT else 1.0
QUALITY = dict(size=2048 if 'fin' in sys.argv[3:] else 1024, samples=8) if DRAFT else dict(size=2048, samples=28)

HEAD_AT, HEAD = np.array([0.0, 1.660, -0.215]), 0.92
GEODE = np.array([0.0, 1.240, -0.235])            # fente de la poitrine
BOWL, BOWL_R, SHELL = np.array([0.0, 1.700, 0.170]), np.array([0.450, 0.520, 0.340]), 0.056      # demi-astre du dos : centre, rayons, épaisseur
HOLLOW, HOLLOW_R = BOWL + (0, 0.010, -0.030), BOWL_R - SHELL
BREAK, BREAK_R = np.array([-0.128, 0.128, 0.120]), np.array([0.086, 0.100, 0.112])               # moitié brisée du visage, dans le repère de la tête
APEX = (0.0, 1.450, 0.560)                        # d'où partent les filets de la croûte


def body_field(grow=0.0):
    f = L.Field(L.ticks(-0.700, 0.700, 0.0078 * STEP), L.ticks(0.580, 1.780, 0.0078 * STEP), L.ticks(-0.420, 0.400, 0.0078 * STEP))
    g = grow
    f.ell((0, 1.340, -0.010), (0.365 + g, 0.255 + g, 0.250 + g), 0.03)
    f.ell((0.395, 1.475, 0.015), (0.215 + g, 0.170 + g, 0.200 + g), 0.05, (0, 0, -0.20), both=True)
    f.ell((0, 1.030, 0.0), (0.268 + g, 0.215 + g, 0.215 + g), 0.05)
    f.ell((0, 0.800, 0.0), (0.292 + g, 0.146 + g, 0.208 + g), 0.04)
    f.path([(0, 1.470, 0.020), (0, 1.600, -0.080)], [0.170 + g, 0.130 + g], 0.04, 10)
    return f


def build_core():
    """Le colosse de fer-nickel : pectoraux et ventre taillés à plat, poitrine ouverte."""
    f = body_field()
    flakes = V.Flakes(4)
    window = lambda p: p[2] > -0.05
    for x, y, z, r, deep in ((0.150, 1.420, -0.24, 0.30, 0.020), (0.250, 1.330, -0.20, 0.26, 0.018), (0.125, 1.050, -0.20, 0.16, 0.014), (0.130, 0.930, -0.20, 0.15, 0.013), (0.215, 1.170, -0.18, 0.20, 0.016)):
        for s in (-1, 1):
            p = f.settle(np.array([[s * x, y, z]]))[0]
            flakes.bite(f, p, f.normal(p[None], 0.03)[0].astype(float), r, deep, 0.002)
    f.stroke(f.line([(0, 1.02, -0.24), (0, 0.95, -0.24), (0, 0.86, -0.24)], 14), 0.012, 0.012)
    for y in (1.105, 0.985):
        f.stroke(f.line([(-0.20, y + 0.012, -0.17), (-0.10, y, -0.22), (0, y - 0.008, -0.24), (0.10, y, -0.22), (0.20, y + 0.012, -0.17)], 24), 0.012, 0.011)
    f.ell(GEODE + (0, 0, -0.030), (0.122, 0.158, 0.135), 0.006, None, 'cut')
    f.push(lambda p, n: 0.012 * L.fbm(p, 14, 3, 3) * L.step(0.06, 0.0, np.abs(np.linalg.norm((p - (GEODE + (0, 0, -0.03)).astype(F)) / np.array([0.122, 0.158, 0.135], F), axis=1) - 1) * 0.13))
    return f


def build_crust():
    """La croûte brûlée, cassée devant : elle couvre encore les épaules, les flancs, les hanches."""
    f = body_field(0.030)
    f.lumps([(f.settle(np.array([p]))[0], r, h) for p, r, h in (((0.45, 1.66, 0.02), 0.14, 0.030), ((-0.42, 1.65, -0.05), 0.13, 0.026), ((0.30, 0.86, 0.10), 0.10, 0.02), ((-0.30, 0.82, -0.08), 0.10, 0.02))])
    thumbs = V.Flakes(6)
    thumbs.knap(f, 34, (-0.66, 0.66, -0.40), (0.66, 1.72, 0.38), (0.10, 0.17), (0.014, 0.026), None, 0.012)
    thumbs.knap(f, 60, (-0.66, 0.66, -0.40), (0.66, 1.72, 0.38), (0.05, 0.09), (0.008, 0.016), None, 0.008)

    def window(X, Y, Z):
        X, Y, Z = np.broadcast_arrays(X, Y, Z)
        p = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1).astype(F)
        n = (0.060 * L.pmap(lambda q: L.fbm(q, 6.5, 3, 5), p) + 0.022 * L.pmap(lambda q: L.fbm(q, 24, 2, 6), p)).reshape(X.shape)
        a = np.sqrt((X / 0.300) ** 2 + ((Y - 1.200) / 0.420) ** 2) - 1                       # devant : la poitrine et le ventre
        b = np.sqrt((X / 0.200) ** 2 + ((Y - 1.640) / 0.170) ** 2) - 1                       # le cou
        return np.maximum(np.minimum(a * 0.30, b * 0.17) + n, Z + 0.06 + n).astype(F)
    f.shape(window, (-0.42, 0.62, -0.42), (0.42, 1.78, 0.06), 0.003, 'cut')
    inner = body_field(0.004)
    f.d = np.maximum(f.d, -inner.d - F(0.004))                                              # creuse : on ne garde que la croûte
    return f


def build_shell():
    """Demi-astre ouvert derrière la tête."""
    s_ = 0.0080 * STEP
    f = L.Field(L.ticks(-0.540, 0.540, s_), L.ticks(1.060, 2.290, s_), L.ticks(-0.080, 0.660, s_))
    f.ell(BOWL, BOWL_R, 0.06)
    f.ell((0, 1.290, 0.200), (0.360, 0.330, 0.250), 0.05)                                   # bas de la coque, contre le dos
    f.lumps([(f.settle(np.array([p]))[0], r, h) for p, r, h in (((0.30, 2.05, 0.30), 0.18, 0.040), ((-0.36, 1.86, 0.32), 0.16, 0.036), ((0.05, 1.60, 0.52), 0.20, 0.030), ((-0.22, 2.12, 0.26), 0.12, 0.030))])
    thumbs = V.Flakes(9)
    thumbs.knap(f, 40, (-0.50, 1.10, 0.10), (0.50, 2.20, 0.54), (0.11, 0.19), (0.018, 0.034), None, 0.014)
    thumbs.knap(f, 50, (-0.50, 1.10, 0.10), (0.50, 2.20, 0.54), (0.05, 0.09), (0.008, 0.017), None, 0.008)
    f.ell(HOLLOW, HOLLOW_R, 0.004, None, 'cut')
    f.push(lambda p, n: 0.010 * L.fbm(p, 16, 3, 4) * L.step(0.02, 0.0, np.abs(np.linalg.norm((p - HOLLOW.astype(F)) / HOLLOW_R.astype(F), axis=1) - 1) * 0.4))

    def front(X, Y, Z):
        X, Y, Z = np.broadcast_arrays(X, Y, Z)
        p = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1).astype(F)
        return (rim_z(p[:, 0], p[:, 1]) - p[:, 2] + 0.014 * L.pmap(lambda q: L.fbm(q, 22, 2, 3), p)).reshape(X.shape).astype(F)
    f.shape(front, (-0.56, 1.04, -0.10), (0.56, 2.30, 0.60), 0.002, 'keep')
    return f


def rim_z(x, y):
    """Bord cassé du demi-astre : profondeur où il commence, selon l'endroit du tour."""
    a = np.arctan2(np.asarray(x, F), np.asarray(y, F) - F(1.66))
    n = 0.075 * L.gnoise(np.stack([np.cos(a) * 2.6, np.sin(a) * 2.6, a * 0], 1).astype(F), 8) + 0.040 * L.gnoise(np.stack([np.cos(a) * 9, np.sin(a) * 9, a * 0], 1).astype(F), 9)
    return F(0.110) - F(0.10) * (np.asarray(y, F) - F(1.70)) + n


def build_head():
    """Visage de colosse à demi brisé : arcade énorme, nez écrasé, bouche en ligne de dents de roc ;
    l'autre moitié du front et de la joue s'est ouverte sur les cristaux."""
    fine = 0.0046 * STEP
    f = L.Field(L.ticks(-0.260, 0.260, fine), L.ticks(1.270, 1.960, fine), L.ticks(-0.560, 0.060, fine))
    h = C.old_head(f, HEAD_AT, scale=HEAD, age=0, gaunt=0.65, frown=1.5, brow=2.0, hook=-0.4, nose=1.30, slant=0.20, lids=0.42, droop=0.08, ears=False, neck=False, tip=0.80)
    h.box((0, -0.050, 0.345), (0.080, 0.150, 0.060), 0.010, 0.008, (0.10, 0, 0), 'cut')                          # nez écrasé
    h.path([(0, 0.030, 0.232), (0, -0.040, 0.256), (0, -0.095, 0.264)], [0.026, 0.031, 0.034], 0.014, 20, flat=((0, 0, 1), 0.62))
    h.ell((0.036, -0.104, 0.250), (0.025, 0.021, 0.027), 0.012, (0, 0.3, -0.2), both=True)
    h.path([(-0.178, -0.050, 0.010), (-0.186, -0.170, 0.050), (-0.140, -0.262, 0.130), (0, -0.296, 0.180), (0.140, -0.262, 0.130), (0.186, -0.170, 0.050), (0.178, -0.050, 0.010)], [0.046, 0.062, 0.066, 0.060, 0.066, 0.062, 0.046], 0.026, 40)
    h.ell((0, -0.188, 0.180), (0.106, 0.060, 0.062), 0.024)                                                     # museau
    h.box((0, -0.262, 0.220), (0.070, 0.030, 0.026), 0.016, 0.022)
    h.path([(-0.184, 0.040, 0.120), (-0.112, 0.068, 0.206), (-0.040, 0.040, 0.250), (0, 0.026, 0.250), (0.040, 0.040, 0.250), (0.112, 0.068, 0.206), (0.184, 0.040, 0.120)], [0.026, 0.036, 0.035, 0.026, 0.035, 0.036, 0.026], 0.010, 44)
    h.path([(0.060, -0.078, 0.214), (0.116, -0.052, 0.186), (0.170, -0.010, 0.100)], [0.012, 0.024, 0.014], 0.016, 26, both=True)
    flakes = V.Flakes(12)
    for x, y, z, r, deep in ((0.086, 0.160, 0.19, 0.16, 0.013), (0.140, -0.120, 0.14, 0.11, 0.011), (0.060, -0.262, 0.22, 0.10, 0.006), (0.165, 0.120, 0.05, 0.13, 0.011), (0.176, -0.180, 0.06, 0.11, 0.010), (0.030, 0.230, 0.13, 0.14, 0.010)):
        for s in (-1, 1):
            p = f.settle(h.at(s * x, y, z)[None])[0]
            flakes.bite(f, p, f.normal(p[None], 0.02)[0].astype(float), r, deep, 0.002)
    teeth = [(-0.098, -0.190), (-0.072, -0.176), (-0.052, -0.198), (-0.030, -0.177), (-0.008, -0.200), (0.014, -0.178), (0.036, -0.199), (0.056, -0.177), (0.076, -0.196), (0.098, -0.184)]
    mouth = f.settle(np.concatenate([np.linspace(h.at(*a, 0.24), h.at(*b, 0.24), 6)[:-1] for a, b in zip(teeth, teeth[1:])] + [h.at(*teeth[-1], 0.24)[None]]))
    f.stroke(mouth, 0.0060, 0.0160, 0.0, 0.8)
    cracks = R.fracture(f, h.at(0.030, 0.150, 0.22), (0.62, -1.0, 0.10), 0.24, 6, 0.018, 0.62, 0.42) + R.fracture(f, h.at(0.120, -0.060, 0.19), (0.30, -0.9, 0.0), 0.18, 15, 0.018, 0.62, 0.35)
    for q in cracks:
        f.stroke(q, 0.0052, 0.0056, 0.0, 0.6)

    # calotte de croûte sur le crâne, les tempes et la mâchoire
    cap = L.Field(*f.ax)
    s = HEAD
    cap.ell(h.at(0, 0.100, -0.036), np.array([0.208, 0.228, 0.262]) * s, 0.02)
    cap.path(h.pts([(0.186, 0.080, 0.030), (0.206, -0.030, 0.012), (0.212, -0.150, 0.040), (0.172, -0.262, 0.100)]), np.array([0.046, 0.042, 0.040, 0.030]) * s, 0.02, 20)
    cap.path(h.pts([(-0.186, 0.080, 0.030), (-0.206, -0.030, 0.012), (-0.212, -0.150, 0.040), (-0.172, -0.262, 0.100)]), np.array([0.046, 0.042, 0.040, 0.030]) * s, 0.02, 20)
    V.Flakes(14).knap(cap, 40, (-0.22, 1.40, -0.46), (0.22, 1.98, 0.06), (0.05, 0.10), (0.008, 0.015), None, 0.006)
    face = h.at(0, 0.020, 0.200)

    def bare(X, Y, Z):                                                                # le front et le visage restent nus
        X, Y, Z = np.broadcast_arrays(X, Y, Z)
        p = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1).astype(F)
        n = (0.030 * L.pmap(lambda q: L.fbm(q, 13, 3, 5), p)).reshape(X.shape)
        d = np.sqrt((X / 0.176) ** 2 + ((Y - F(face[1])) / 0.215) ** 2 + ((Z - F(face[2])) / 0.190) ** 2) - 1
        return (d * F(0.17) + n).astype(F)
    cap.shape(bare, (-0.27, 1.27, -0.60), (0.27, 2.0, 0.08), 0.002, 'cut')

    def broken(grow, wave):
        def fn(X, Y, Z):
            X, Y, Z = np.broadcast_arrays(X, Y, Z)
            p = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1).astype(F)
            q = ((p - h.at(*BREAK).astype(F)) @ h.R.astype(F)) / (BREAK_R * s).astype(F)
            n = wave * L.pmap(lambda v: L.fbm(v, 15, 3, 9), p)
            return ((np.linalg.norm(q, axis=1) - 1) * F(0.11 * s) - F(grow) + n).reshape(X.shape).astype(F)
        return fn
    f.shape(broken(0.0, 0.022), (-0.26, 1.27, -0.56), (0.06, 1.96, 0.06), 0.002, 'cut')
    cap.shape(broken(0.020, 0.030), (-0.26, 1.27, -0.56), (0.06, 1.96, 0.06), 0.002, 'cut')
    return f, h, cap, cracks, mouth


def gems(bag, h, g):
    """Cristaux : couronne et tapis du demi-astre, poitrine, visage brisé, épaules."""
    m_ = 'lueur_cristal'
    grow = lambda p, way, ln, slim: E.crystal(bag, m_, np.asarray(p) - L.unit(way) * ln * 0.12, L.unit(way), ln, ln * slim, g)
    for k in range(34):                                                               # couronne : le long du bord, tournée vers le dehors
        a = -2.25 + 4.5 * (k + g.uniform(-0.3, 0.3)) / 33
        x, y = math.sin(a) * HOLLOW_R[0], HOLLOW[1] + math.cos(a) * HOLLOW_R[1]
        z = max(float(rim_z(np.array([x]), np.array([y]))[0]), 0.0) + g.uniform(0.02, 0.06)
        q = math.sqrt(max(1 - ((z - HOLLOW[2]) / HOLLOW_R[2]) ** 2, 0.05))
        big = k % 2 == 0
        grow((x * q, HOLLOW[1] + (y - HOLLOW[1]) * q, z), (math.sin(a) * g.uniform(0.25, 0.75), math.cos(a) * g.uniform(0.25, 0.75), -1.0), g.uniform(0.17, 0.26) if big else g.uniform(0.09, 0.14), 0.165 if big else 0.21)
    n = 0
    while n < 66:                                                                     # tapis du fond
        a, b = g.uniform(0, math.tau), math.acos(g.uniform(0.12, 1.0))
        d = np.array([math.sin(b) * math.sin(a), math.sin(b) * math.cos(a), math.cos(b)])
        p = HOLLOW + d * HOLLOW_R
        if p[1] < 1.44 or (abs(p[0]) < 0.11 and p[1] < 1.72 and p[2] > 0.30):
            continue
        grow(p, -d * 0.55 + np.array([d[0] * 0.25, d[1] * 0.25, -0.80]) + [g.uniform(-0.28, 0.28) for _ in range(3)], g.uniform(0.10, 0.19), g.uniform(0.17, 0.25))
        n += 1
    for k in range(30):                                                               # poitrine : ils pointent hors de la fente
        a = math.tau * k / 30 * 2.62
        q = math.sqrt((k + 0.5) / 30)
        p = GEODE + np.array([math.sin(a) * 0.108 * q, math.cos(a) * 0.144 * q, 0.060 - 0.075 * q * q])
        way = (math.sin(a) * 0.55 * q + g.uniform(-0.15, 0.15), math.cos(a) * 0.55 * q + g.uniform(-0.15, 0.15), -1.0)
        grow(p, way, g.uniform(0.090, 0.130) * (1.75 - 1.0 * q), g.uniform(0.17, 0.24))
    way = L.unit((-0.50, 0.62, 0.62))                                                   # crâne fendu : du fond de la brèche vers le dehors
    out = h.R @ (way * (1, 1, 1))
    n = 0
    while n < 22:
        d = L.unit([g.uniform(-1, 1) for _ in range(3)])
        if d @ way > 0.10:
            continue
        p = h.at(*(BREAK + d * BREAK_R * 0.98))
        if p[2] > HEAD_AT[2] + 0.04:
            continue
        near = 1 - abs(d @ way)
        grow(p, out * 1.2 - (h.R @ d) * 0.45 + [g.uniform(-0.25, 0.25) for _ in range(3)], g.uniform(0.085, 0.130) * (1.45 - 0.6 * near), g.uniform(0.18, 0.24))
        n += 1
    for x, y, z, wx, wy, wz, ln in ((-0.120, 0.150, 0.075, -0.30, 1.0, 0.28, 0.300), (-0.082, 0.165, 0.095, 0.02, 1.0, 0.42, 0.215), (-0.158, 0.140, 0.060, -0.78, 1.0, 0.10, 0.240), (-0.118, 0.150, 0.020, -0.25, 1.0, -0.22, 0.225),
                                    (-0.168, 0.110, 0.075, -1.0, 0.55, 0.25, 0.185), (-0.100, 0.140, 0.140, -0.30, 0.8, 0.90, 0.165)):        # la gerbe
        grow(h.at(x, y, z), h.R @ np.array([wx, wy, wz]), ln, 0.155)
    for s in (-1, 1):                                                                 # grappes des épaules
        for x, y, z, wx, wz, ln in ((0.400, 1.640, 0.020, 0.25, 0.10, 0.220), (0.340, 1.640, -0.040, -0.05, -0.35, 0.150), (0.455, 1.620, -0.050, 0.60, -0.40, 0.165), (0.440, 1.620, 0.085, 0.45, 0.45, 0.175), (0.360, 1.640, 0.080, 0.0, 0.30, 0.130), (0.495, 1.590, 0.020, 0.95, 0.05, 0.120)):
            grow((s * x, y - 0.012, z), (s * wx, 1.0, wz), ln * g.uniform(0.9, 1.1), 0.175)


def tail(bag, g):
    """Traîne de feu : trois rangs de flammes couchées vers l'arrière par la chute. Chacune naît d'un
    point sous la croûte, lèche la coque, puis la quitte."""
    grow = ((0.0, 0.10), (0.10, 0.62), (0.30, 1.0), (0.55, 0.80), (0.80, 0.40), (1.0, 0.03))
    feet = []
    for z, count, reach, ln, r in ((0.200, 15, 1.85, 0.42, 0.056), (0.330, 13, 1.80, 0.50, 0.064), (0.450, 9, 1.80, 0.44, 0.060)):
        for k in range(count):
            a = reach * (2 * (k + g.uniform(-0.25, 0.25)) / (count - 1) - 1)
            side = np.array([math.sin(a), math.cos(a), 0.0])
            at = lambda z, q: BOWL + side * BOWL_R * math.sqrt(max(1 - ((z - BOWL[2]) / BOWL_R[2]) ** 2, 0.02)) * q + (0, 0, z - BOWL[2])
            ln_ = ln * g.uniform(0.66, 1.25) * (0.72 + 0.28 * math.cos(a))
            way = L.unit(side * 0.42 + (g.uniform(-0.12, 0.12), 0.62, 0.62 + 0.6 * z))
            p = [at(z - 0.03, 0.90), at(z + 0.03, 1.00)]
            feet.append(p[1])
            p += [p[1] + way * ln_ * 0.34, p[1] + way * ln_ * 0.66 + (g.uniform(-0.04, 0.04), 0.03, 0.03), p[1] + way * ln_ + (g.uniform(-0.05, 0.05), 0.11, 0.05)]
            L.tube(bag, 'lueur_flamme', p, np.interp(np.linspace(0, 1, 10), *np.array(grow).T) * r * g.uniform(0.80, 1.15), 6, 10, flat=0.46, up=side, unit=True)
    return np.array(feet)


def build_body():
    print('noyau', flush=True)
    core, crust = build_core(), build_crust()
    print('astre', flush=True)
    shell = build_shell()
    print('tête', flush=True)
    head, h, cap, cracks, mouth = build_head()
    bag, fire, glow = L.Kitbag(), L.Kitbag(), L.Kitbag()
    g = random.Random(8)
    gems(bag, h, g)
    feet = tail(fire, g)
    # lueur sombre au fond des géodes
    s_ = 0.0100 * STEP
    lining = L.Field(L.ticks(-0.460, 0.460, s_), L.ticks(1.040, 2.260, s_), L.ticks(-0.300, 0.500, s_))
    lining.ell(HOLLOW, HOLLOW_R + 0.012, 0.002)
    lining.ell(HOLLOW, HOLLOW_R - 0.010, 0.002, None, 'cut')
    lining.push(lambda p, n: 0.012 * L.fbm(p, 14, 3, 6))
    lining.shape(lambda X, Y, Z: (F(0.200) - F(0.10) * (Y - F(1.70)) - Z) + X * 0, (-0.46, 1.04, -0.30), (0.46, 2.26, 0.50), 0.002, 'keep')
    lining.ell(GEODE + (0, 0, 0.030), (0.110, 0.146, 0.080), 0.004)
    for s in (-1, 1):
        R.orb(glow, 'lueur_oeil', h.at(s * 0.080, -0.002, 0.185), 0.0320 * HEAD, h.R @ np.array([s * 0.05, -0.08, -1.0]), 6, 12)
    print('allègement', flush=True)
    noyau = core.object('noyau', 'metal_grave', 5200, lambda p: np.where(p[:, 2] < -0.05, 0.8, 1.3))
    L.cull(noyau, lambda p: (p[:, 2] > 0.12) | ((np.abs(p[:, 0]) > 0.47) & (p[:, 1] > 1.25)) | (p[:, 1] < 0.72))
    croute = crust.object('croute', 'croute', 7000, keep_largest=False)
    R.crumbs(croute, 60)
    inner = body_field(0.004)
    L.cull(croute, lambda p: (inner.value(p) < 0.006) & (inner.value(p) > -0.05))
    astre = shell.object('astre', 'coquille', 6200, keep_largest=False)
    R.crumbs(astre, 60)
    visage = head.object('visage', 'metal_visage', 5400, lambda p: np.where(p[:, 2] < -0.30, 0.55, 1.4))
    L.cull(visage, lambda p: p[:, 2] > -0.10)
    calotte = cap.object('calotte', 'croute_tete', 2400, keep_largest=False)
    R.crumbs(calotte, 60)
    L.cull(calotte, lambda p: p[:, 2] > -0.03)
    fond = lining.object('fond', 'lueur_fond', 700, keep_largest=False)
    corps = [noyau, croute, astre, visage, calotte, fond] + bag.objects('cristaux', 5, fix=False) + fire.objects('flammes', 75) + glow.objects('lueurs', 70)
    return corps, dict(h=h, cracks=cracks, mouth=mouth, feet=feet)


# =============================================================================
# Bras et jambes
# =============================================================================

def sheath(f, inner_grow, thumbs, lo, hi, counts):
    """Croûte épaisse autour d'un membre, marquée de creux de pouce."""
    thumbs.knap(f, counts[0], lo, hi, (0.07, 0.12), (0.010, 0.020), None, 0.009)
    thumbs.knap(f, counts[1], lo, hi, (0.035, 0.06), (0.006, 0.012), None, 0.006)


def broken(line, wave, seed, up):
    """Bord cassé : garde ce qui est au-dessus (up) ou au-dessous de la hauteur line."""
    def fn(X, Y, Z):
        X, Y, Z = np.broadcast_arrays(X, Y, Z)
        p = np.stack([X.ravel(), Y.ravel() * 0.3, Z.ravel()], 1).astype(F)
        n = (wave * L.pmap(lambda q: L.fbm(q, 12, 3, seed), p)).reshape(X.shape)
        return ((F(line) - Y + n) if up else (Y - F(line) + n)).astype(F)
    return fn


def build_arm():
    print('bras', flush=True)
    s_ = 0.0056 * STEP
    ax = (L.ticks(-0.250, 0.250, s_), L.ticks(-1.000, 0.220, s_), L.ticks(-0.270, 0.260, s_))
    lo, hi = [a[0] for a in ax], [a[-1] for a in ax]
    f = L.Field(*ax)                                                                 # os de fer gravé
    f.ell((0, -0.020, 0), (0.130, 0.130, 0.135), 0.02)
    f.path([(0, -0.060, 0), (0, -0.200, 0.004), (0, -0.345, 0)], [0.118, 0.112, 0.088], 0.02, 20)
    f.path([(0, -0.450, 0), (0, -0.560, -0.010), (0, -0.700, -0.010)], [0.092, 0.118, 0.105], 0.02, 16)
    for s in (-1, 1):                                                               # biceps devant, triceps derrière
        f.path([(s * 0.034, -0.130, -0.070), (s * 0.042, -0.215, -0.092), (s * 0.028, -0.310, -0.062)], [0.034, 0.052, 0.030], 0.016, 16)
        f.path([(s * 0.050, -0.120, 0.062), (s * 0.058, -0.200, 0.082), (s * 0.036, -0.300, 0.058)], [0.036, 0.050, 0.028], 0.016, 16)
    f.box((0, -0.398, 0), (0.2, 0.036, 0.2), 0.004, 0.006, None, 'cut')
    flakes = V.Flakes(21)
    flakes.knap(f, 12, (-0.13, -0.34, -0.13), (0.13, -0.08, 0.13), (0.10, 0.16), (0.006, 0.011), None, 0.002)
    r = L.Field(*ax)                                                                 # croûte : épaulière, avant-bras, poing
    r.ell((0, 0.010, 0), (0.172, 0.158, 0.178), 0.02)
    r.path([(0, -0.470, 0.0), (0, -0.560, -0.006), (0, -0.690, -0.010)], [0.128, 0.168, 0.150], 0.02, 20)
    r.box((0, -0.765, -0.012), (0.142, 0.085, 0.128), 0.040, 0.03)
    for x in (-0.106, -0.0355, 0.0355, 0.106):                                         # quatre doigts repliés
        r.box((x, -0.830, -0.118), (0.0325, 0.060, 0.044), 0.018, 0.004, (0.15, 0, 0))
        r.box((x, -0.898, -0.060), (0.0315, 0.034, 0.066), 0.016, 0.004, (0.20, 0, 0))
    r.box((0, -0.862, 0.062), (0.118, 0.050, 0.052), 0.026, 0.012)
    sheath(r, 0, V.Flakes(25), (-0.18, -0.80, -0.19), (0.18, 0.17, 0.19), (30, 40))
    r.shape(broken(-0.105, 0.09, 5, True), (-0.25, -0.36, -0.27), (0.25, 0.10, 0.26), 0.002, 'keep')
    r.d[:, np.searchsorted(ax[1], -0.355):np.searchsorted(ax[1], -0.300), :] = 1.0
    hollow = lambda X, Y, Z: (np.sqrt((X / 0.070) ** 2 + ((Y + 0.585) / 0.105) ** 2 + ((Z + 0.175) / 0.075) ** 2) - 1) * F(0.07)       # géode de l'avant-bras
    for q in (r, f):
        q.shape(lambda X, Y, Z: (hollow(X, Y, Z)).astype(F), (-0.09, -0.71, -0.27), (0.09, -0.46, -0.08), 0.006, 'cut')
    r.push(lambda p, n: 0.004 * L.fbm(p, 14, 3, 3))
    arm = f.object('bras_fer', 'metal_grave_bras', 1700, keep_largest=False)
    L.cull(arm, lambda p: (p[:, 1] < -0.52) | (p[:, 1] > -0.03))
    rock = r.object('bras_croute', 'croute_bras', 4600, keep_largest=False)
    R.crumbs(rock, 60)
    e = L.Field(L.ticks(-0.150, 0.150, 0.0080 * STEP), L.ticks(-0.720, -0.320, 0.0080 * STEP), L.ticks(-0.190, 0.140, 0.0080 * STEP))
    e.path([(0, -0.345, 0), (0, -0.398, 0), (0, -0.460, 0)], [0.072, 0.084, 0.078], 0.02, 12)
    e.push(lambda p, n: 0.012 * L.fbm(p, 16, 3, 5))
    glow = e.object('coeur_bras', 'lueur_or', 300, keep_largest=False)
    e = L.Field(L.ticks(-0.100, 0.100, 0.0080 * STEP), L.ticks(-0.720, -0.450, 0.0080 * STEP), L.ticks(-0.190, -0.040, 0.0080 * STEP))
    e.ell((0, -0.585, -0.104), (0.076, 0.112, 0.042), 0.004)
    e.push(lambda p, n: 0.010 * L.fbm(p, 18, 3, 5))
    bed = e.object('fond_bras', 'lueur_fond', 180, keep_largest=False)
    bag, g = L.Kitbag(), random.Random(3)
    for k in range(15):                                                               # cristaux de l'avant-bras
        a, q = math.tau * k / 13 + g.uniform(-0.2, 0.2), g.uniform(0.35, 0.95) if k else 0.0
        p = np.array([math.sin(a) * 0.056 * q, -0.585 + math.cos(a) * 0.088 * q, -0.128 - 0.012 * (1 - q)])
        ln = g.uniform(0.070, 0.100) * (1.45 - 0.55 * q)
        E.crystal(bag, 'lueur_cristal', p, L.unit((math.sin(a) * 0.5 * q, math.cos(a) * 0.5 * q, -1.0)), ln, ln * 0.23, g)
    for x, z, wx, wz, ln in ((0.0, 0.0, 0.0, 0.10, 0.175), (0.055, -0.045, 0.40, -0.45, 0.120), (-0.055, -0.045, -0.40, -0.45, 0.120), (0.060, 0.050, 0.50, 0.40, 0.130), (-0.060, 0.050, -0.50, 0.40, 0.130)):
        way = L.unit((wx, 1.0, wz))
        E.crystal(bag, 'lueur_cristal', np.array([x, 0.135, z]) - way * 0.020, way, ln, ln * 0.20, g)
    return [arm, rock, glow, bed] + bag.objects('cristaux_bras', 5, fix=False)


def build_leg():
    print('jambe', flush=True)
    s_ = 0.0054 * STEP
    ax = (L.ticks(-0.220, 0.220, s_), L.ticks(-0.730, 0.150, s_), L.ticks(-0.330, 0.240, s_))
    f = L.Field(*ax)
    f.ell((0, -0.015, 0), (0.140, 0.125, 0.145), 0.02)
    f.path([(0, -0.050, 0), (0, -0.150, 0), (0, -0.255, -0.004)], [0.132, 0.126, 0.102], 0.02, 16)
    V.Flakes(31).knap(f, 14, (-0.14, -0.24, -0.14), (0.14, 0.02, 0.14), (0.12, 0.22), (0.007, 0.013), None, 0.002)
    r = L.Field(*ax)
    r.path([(0, -0.350, -0.014), (0, -0.450, -0.018), (0, -0.560, -0.008), (0, -0.660, -0.020)], [0.122, 0.146, 0.150, 0.166], 0.02, 24)
    r.ell((0, -0.340, -0.080), (0.100, 0.078, 0.080), 0.02)                               # genou
    for x, turn in ((-0.092, -0.30), (0.0, 0.0), (0.092, 0.30)):                          # trois orteils de roc
        d = np.array([math.sin(turn), 0, -math.cos(turn)])
        r.box(np.array([x, -0.660, -0.130]) + d * 0.060, (0.044, 0.044, 0.080), 0.024, 0.008, (0, -turn, 0))
    r.box((0, -0.665, 0.105), (0.085, 0.040, 0.060), 0.024, 0.02)
    sheath(r, 0, V.Flakes(35), (-0.17, -0.70, -0.22), (0.17, -0.28, 0.17), (22, 30))
    r.shape(broken(-0.338, 0.05, 7, False), (-0.22, -0.46, -0.05), (0.22, -0.18, 0.24), 0.002, 'keep')
    r.push(lambda p, n: 0.004 * L.fbm(p, 14, 3, 3))
    r.shape(lambda X, Y, Z: -(Y - F(G.SOLE)), (-0.22, -0.73, -0.33), (0.22, -0.62, 0.24), 0.005, 'keep')
    leg = f.object('jambe_fer', 'metal_grave_jambe', 1300, keep_largest=False)
    rock = r.object('jambe_croute', 'croute_jambe', 3200, keep_largest=False)
    R.crumbs(rock, 60)
    e = L.Field(L.ticks(-0.140, 0.140, 0.0080 * STEP), L.ticks(-0.400, -0.200, 0.0080 * STEP), L.ticks(-0.150, 0.130, 0.0080 * STEP))
    e.path([(0, -0.235, -0.004), (0, -0.300, -0.008), (0, -0.370, -0.014)], [0.088, 0.094, 0.096], 0.02, 12)
    e.push(lambda p, n: 0.012 * L.fbm(p, 16, 3, 9))
    bag, g = L.Kitbag(), random.Random(5)
    for x, y, wx, ln in ((0.0, -0.330, 0.0, 0.110), (0.046, -0.350, 0.45, 0.080), (-0.046, -0.350, -0.45, 0.080)):
        way = L.unit((wx, 0.55, -1.0))
        E.crystal(bag, 'lueur_cristal', np.array([x, y, -0.135]) - way * 0.015, way, ln, ln * 0.23, g)
    return [leg, rock, e.object('coeur_jambe', 'lueur_or', 340)] + bag.objects('cristaux_jambe', 5, fix=False)


# =============================================================================
# Peinture
# =============================================================================

def main():
    corps, info = build_body()
    bras = build_arm()
    jambe = build_leg()

    def reach(t, spots):
        """Lumière des cristaux reçue par la matière : (centre, portée)."""
        return np.max([L.step(r, r * 0.25, np.linalg.norm(t.P - np.asarray(c, F), axis=1)) for c, r in spots], 0)
    green = (120, 136, 24)

    def noyau(t):
        c, h = E.etched(t, 3, 0.0300)
        d = np.hypot(t.P[:, 0] / 0.122, (t.P[:, 1] - GEODE[1]) / 0.158)
        c = L.mix(c, (206, 200, 178), L.step(1.22, 1.06, d) * L.step(0.86, 1.0, d) * (t.P[:, 2] < -0.1) * 0.55)       # lèvre polie de la géode
        c = G.glow_on(c, L.step(1.9, 0.95, d) * (t.P[:, 2] < -0.05) * 0.62, green, 0.65)
        return L.mix(c, G.heat(0.32, E.OLIVINE), L.step(0.98, 0.86, d) * (t.P[:, 2] < -0.05) * 0.8), h

    def croute(t):
        n = L.pmap(lambda p: L.fbm(p, 5, 3, 77), t.P)
        front = L.step(-0.02, -0.20, t.P[:, 2])
        c, h = E.crust(t, 11, APEX, np.clip(front * 0.9 + n - 0.15, 0, 1))
        return G.glow_on(c, reach(t, [((s * 0.40, 1.66, 0.02), 0.20) for s in (-1, 1)]) * 0.5, green, 0.7), h

    def coquille(t):
        front = L.step(0.34, 0.14, t.P[:, 2]) + 0.5 * L.pmap(lambda p: L.fbm(p, 5, 3, 31), t.P)
        c, h = E.crust(t, 21, APEX, np.clip(front, 0, 1))
        q = np.linalg.norm((t.P - HOLLOW.astype(F)) / HOLLOW_R.astype(F), axis=1)
        inside = L.step(1.045, 1.015, q)
        a, _ = E.etched(t, 5, 0.0240)
        edge = L.step(1.015, 1.045, q) * L.step(0.06, 0.02, t.P[:, 2] - rim_z(t.P[:, 0], t.P[:, 1])) * L.step(0.20, 0.50, -t.N[:, 2])
        c = L.mix(c, a, edge * 0.92)                                                    # tranche : le fer sous la croûte
        c = L.mix(c, G.heat(0.10 + 0.22 * L.fbm(t.P, 12, 3, 5), E.OLIVINE), inside * 0.94)
        c = G.glow_on(c, edge * 0.42, green, 0.75)
        d = cKDTree(info['feet']).query(t.P, workers=4)[0] + 0.02 * L.fbm(t.P, 20, 2, 7)                       # pied des flammes : la croûte rougeoie
        c = G.glow_on(c, L.step(0.090, 0.030, d) * 0.80, (176, 78, 12), 0.45)
        return L.mix(c, (232, 150, 44), L.step(0.042, 0.018, d) * 0.85), h

    def visage(t):
        c, h = E.etched(t, 9, 0.0230, tone=0.95)
        q = info['h']
        k = np.max([L.step(0.056, 0.020, np.linalg.norm(t.P - q.at(s * 0.080, -0.002, 0.198).astype(F), axis=1)) for s in (-1, 1)], 0)
        c = G.glow_on(c, k * 0.80, (150, 140, 26), 0.45)
        for lines, w, far in ((info['cracks'], 0.0044, 0.50), ([info['mouth']], 0.0052, 0.36)):
            d = R.near_lines(t.P, lines, 0.035)
            c = G.glow_on(c, L.step(0.020, 0.004, d) * far, (140, 100, 18), 0.55)
            c = L.mix(c, G.heat(np.clip(0.60 + 0.36 * L.step(w, 0, d), 0, 1), E.GOLD), L.step(w, w * 0.62, d))
        d = np.linalg.norm(((t.P - q.at(*BREAK).astype(F)) @ q.R.astype(F)) / (BREAK_R * HEAD).astype(F), axis=1)      # brèche : tranche de fer poli, fond de cristal
        d = d + 0.10 * L.pmap(lambda p: L.fbm(p, 15, 3, 9), t.P)
        c = G.glow_on(c, L.step(1.75, 1.0, d) * 0.55, green, 0.65)
        c = L.mix(c, (150, 146, 138), L.step(1.20, 1.10, d) * L.step(0.98, 1.04, d) * 0.55)
        return L.mix(c, G.heat(0.16 + 0.24 * L.fbm(t.P, 22, 3, 5), E.OLIVINE), L.step(1.04, 0.97, d) * 0.94), h

    def limb(seed, hot):
        def paint(t):
            c, h = E.crust(t, seed, (0, 0.30, 0.10), hot(t))
            return c, h
        return paint

    fist = lambda t: np.clip(L.step(-0.74, -0.92, t.P[:, 1]) + 0.6 * L.fbm(t.P, 7, 3, 9) * (t.P[:, 1] < -0.45), 0, 1)
    foot = lambda t: np.clip(0.7 * L.fbm(t.P, 7, 3, 9) + 0.25, 0, 1)

    def knuckles(t):
        c, h = limb(41, fist)(t)
        k = L.step(-0.862, -0.935, t.P[:, 1] + 0.03 * L.fbm(t.P, 14, 3, 6))                  # le poing porte encore le feu de la chute
        c = L.mix(c, G.heat(0.10 + 0.62 * k, E.GOLD), L.step(0.05, 0.5, k) * 0.9)
        d = np.sqrt((t.P[:, 0] / 0.070) ** 2 + ((t.P[:, 1] + 0.585) / 0.105) ** 2) * (t.P[:, 2] < -0.06) + 9.0 * (t.P[:, 2] >= -0.06)
        return G.glow_on(c, L.step(1.8, 1.0, d) * 0.6, green, 0.6), h

    def molten(t):
        n = L.pmap(lambda p: L.fbm(p, 15, 4, 5), t.P)
        r = L.pmap(lambda p: L.ridges(p, 13, 3, 7), t.P)
        return G.heat(np.clip(0.68 + 0.42 * n - 0.40 * L.step(0.62, 0.92, r), 0.08, 0.97), E.GOLD), 0.0

    recipes = {
        'metal_grave': noyau, 'croute': croute, 'coquille': coquille, 'metal_visage': visage, 'croute_tete': limb(15, lambda t: np.zeros(len(t), F)),
        'metal_grave_bras': lambda t: E.etched(t, 7, 0.0320, tone=0.85), 'croute_bras': knuckles, 'metal_grave_jambe': lambda t: E.etched(t, 8, 0.0320, tone=0.85), 'croute_jambe': limb(43, foot),
        'lueur_or': molten, 'lueur_fond': lambda t: (G.heat(np.clip(0.16 + 0.34 * L.fbm(t.P, 10, 3, 5) + 0.16 * L.ridges(t.P, 9, 2, 4), 0, 1), E.OLIVINE), 0.0),
    }
    swatches = {
        'lueur_cristal': T.Swatch(E.gem_tile(), 0.16, 0.16, 0.8, unit=True, shade=1.0),
        'lueur_flamme': T.Swatch(G.flame_tile(3, E.TAIL), 0.22, 0.14, 1.0, unit=True, shade=1.0),
        'lueur_oeil': T.Swatch(G.eye_tile((255, 246, 190), (226, 200, 40), (70, 70, 8)), 0.06, 0.06, 1.2, unit=True, shade=1.0),
    }

    def density(ob, p):
        if ob.name == 'visage':
            return np.where(p[:, 2] < -0.28, 1.9, 0.8)
        return np.full(len(p), {'noyau': 1.15, 'croute': 0.85, 'astre': 0.80, 'calotte': 0.9, 'bras_fer': 1.0, 'bras_croute': 0.9, 'jambe_fer': 1.0, 'jambe_croute': 0.8}.get(ob.name, 0.45))

    def regions(ob, p):
        if ob.name == 'visage':
            return np.zeros(len(p), int)
        if ob.name in ('croute', 'noyau'):
            return np.where(p[:, 2] < 0, 0, 1)
        return None

    print('peinture', flush=True)
    T.finish({'golem_corps': corps, 'golem_bras': bras, 'golem_jambe': jambe}, os.path.join(DEST, 'golem.png'), os.path.join(DEST, 'golem.glb'), recipes, swatches, density=density, regions=regions, **QUALITY)


if __name__ == '__main__':
    forme.clear()
    main()
