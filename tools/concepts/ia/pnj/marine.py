"""Attirail des naufrageurs : fanaux de bord, hublots, cuivre riveté, filets, flotteurs de verre,
coquillages, algues, os de baleine et dents de requin."""
import math
import random

import numpy as np

import armures as R
import habits as H
import opus_atours as K
import opus_lib as L
import opus_matieres as M
import teintes as E
from atelier import F, T

CUIVRE = dict(low=(56, 25, 15), high=(182, 96, 58), green=(56, 106, 94))


# --- Matières ------------------------------------------------------------------------------

def cuivre(seed=0, verdigris=0.45, polish=0.6, dents=0.7, **more):
    """Cuivre battu : vert-de-gris dans les creux et sous les rivets."""
    base = dict(CUIVRE)
    base.update(more)
    return lambda t: E.laiton(t, seed=seed, verdigris=verdigris, polish=polish, dents=dents, **base)


def lueur(center, edge, high=0.0, ribs=8):
    """Verre éclairé du dedans : center au milieu, edge vers les bords. high : hauteur d'une lentille
    de fanal (S descend du haut), coupée en gradins sombres."""
    def paint(t):
        n = L.pmap(lambda q: L.fbm(q, 70, 2, 3), t.P)
        if high:
            u = np.clip(t.S / high, 0, 1)
            d = np.abs(u - 0.52) * 1.9
            d = d ** 1.6 + 0.55 * np.exp(-(((u * ribs) % 1 - 0.5) / 0.17) ** 2) + 0.20 * n
        else:
            d = np.abs(t.N[:, 1]) + 0.25 * n
        return L.mix(center, edge, np.clip(d, 0, 1)), np.zeros(len(t), F)
    return paint


def sel(t, c, y, wide=0.030, seed=0, amount=0.8, color=(150, 156, 150)):
    """Auréoles de sel autour des hauteurs y (l'eau y a séché)."""
    n = L.pmap(lambda q: L.fbm(q, 11, 4, seed + 3), t.P)
    g = L.pmap(lambda q: L.fbm(q, 90, 2, seed + 4), t.P)
    for level in np.atleast_1d(y):
        d = t.P[:, 1] - level - 0.055 * n
        on = np.exp(-(d / (wide * 0.16)) ** 2) + 0.35 * np.exp(-np.abs(d) / wide) * (d < 0)
        c = L.mix(c, color, np.clip(on * (0.65 + 0.9 * g), 0, 1) * amount)
    return c


def coquillages(p, shell=(152, 146, 130), groove=(80, 74, 66)):
    """Matières des coquillages et des algues posés par balanes(), K.starfish et K.kelp."""
    p.tile(balane=T.Swatch(M.barnacle_tile(shell, groove, (24, 22, 24), 3), 0.030, 0.020, 1.3, unit=True),
           etoile=T.Swatch(M.flat_tile((92, 30, 18), (178, 86, 48), 4, 14.0), 0.030, 0.040, 1.0, unit=True),
           varech=T.Swatch(M.kelp_tile((22, 32, 18), (58, 70, 34), (112, 112, 54), 5), 0.030, 0.110, 1.1, unit=True))


# --- Objets --------------------------------------------------------------------------------

def fanal(bag, at, r=0.044, high=0.104, glow='lueur_feu', metal='metal_cuivre', sides=12, bars=4, turned=None, ring=True):
    """Fanal de bord debout : lentille à gradins, chapeau à cheminée, socle, arceaux. at : dessous."""
    b = L.Kitbag()
    y0, y1 = 0.016, 0.016 + high
    steps = [(r * (0.90 if k % 2 else 1.0) * (1.0 - 0.10 * abs(2 * t - 1) ** 3), y1 + (y0 - y1) * t) for k, t in enumerate(np.linspace(0, 1, 9))]
    R.tourne(b, glow, steps, sides, (0, 0, 0), 1, 1, 0.0)
    R.tourne(b, metal, [(0.0, y1 + r * 1.02), (r * 0.30, y1 + r * 1.00), (r * 0.40, y1 + r * 0.82), (r * 0.36, y1 + r * 0.62), (r * 0.72, y1 + r * 0.44), (r * 1.16, y1 + r * 0.10), (r * 1.20, y1 - r * 0.02), (r * 0.90, y1 - r * 0.02)], sides, (0, 0, 0), 1, 1, 0.0)
    R.tourne(b, metal, [(r * 0.92, y0 + 0.002), (r * 1.14, y0), (r * 1.20, 0.004), (r * 1.12, 0.0), (0.0, 0.0)], sides, (0, 0, 0), 1, 1, 0.0)
    for k in range(bars):
        a = (k + 0.5) / bars * math.tau
        w = np.array([math.sin(a), 0, -math.cos(a)])
        L.tube(b, metal, [w * r * 1.08 + (0, y0, 0), w * r * 1.16 + (0, (y0 + y1) / 2, 0), w * r * 1.08 + (0, y1, 0)], [0.0030] * 3, 4, n=3, caps=False)
    K.closed_tube(b, metal, [(r * 1.13 * math.sin(a), (y0 + y1) / 2, r * 1.13 * math.cos(a)) for a in np.arange(sides) / sides * math.tau], 0.0028, 4, (0, 1.0, 0))
    if ring:
        K.closed_tube(b, metal, [(r * 0.34 * math.sin(a), y1 + r * 1.22 + r * 0.34 * math.cos(a), 0) for a in np.arange(10) / 10 * math.tau], 0.0032, 4, (0, 0, 1.0))
    H.fusionne(bag, b, at, turned)


def hublot(bag, at, normal, r, metal='metal_cuivre', verre='lueur_hublot', bolts=8, croix=True, wire=0.0105, bombe=0.22):
    """Hublot boulonné : bride, jonc, boulons, verre bombé et grille en croix."""
    from attirail import repere
    c, n = np.asarray(at, float), L.unit(np.asarray(normal, float))
    M_ = repere(n)
    put = lambda x, y, z=0.0: c + M_ @ np.array([x, y, -z])
    a = np.arange(22) / 22 * math.tau
    if verre:
        K.dome(bag, verre, c + n * 0.001, n, r * 0.98, bombe, 18, 3, 0.0, 1.0)
    K.closed_tube(bag, metal, [put(r * math.sin(q), r * math.cos(q), 0.004) for q in a], wire, 6, n)
    if croix:
        for q in (0, math.pi / 2):
            d = np.array([math.sin(q), math.cos(q)])
            L.tube(bag, metal, [put(*(d * r * u), 0.010 + r * bombe * (1 - u * u)) for u in np.linspace(-1, 1, 5)], [0.0040] * 5, 4, n=5, caps=False)
    for k in range(bolts):
        q = (k + 0.5) / bolts * math.tau
        K.dome(bag, metal, put(r * 1.02 * math.sin(q), r * 1.02 * math.cos(q), 0.004 + wire * 0.80), n, wire * 0.62, 0.8, 6, 1)


def filet(bag, mat, G, r=0.0020, knots=None, skip=None, slack=0.0):
    """Filet à mailles en losange : G (n, m, 3), les nœuds ; un rang sur deux est décalé."""
    G = np.asarray(G, float)
    n, m = G.shape[:2]
    for i in range(n - 1):
        for j in range(m):
            for e in ((0, 1) if i % 2 else (-1, 0)):
                if not 0 <= j + e < m or (skip is not None and skip(i, j, e)):
                    continue
                a, b = G[i, j], G[i + 1, j + e]
                pts = [a, b] if not slack else [a, (a + b) / 2 - (0, slack, 0), b]
                L.tube(bag, mat, pts, [r] * len(pts), 3, n=len(pts), caps=False)
    if knots:
        for q in G.reshape(-1, 3):
            K.ball(bag, knots, q, r * 2.1, rows=3, sides=4)


def losanges(at, rows, cols):
    """Nœuds d'un filet pour filet() : at(u, v) -> point, u de 0 à 1 le long, v de 0 à 1 en travers."""
    return np.array([[at(i / (rows - 1), (j + (0.5 if i % 2 else 0.0)) / (cols - 0.5)) for j in range(cols)] for i in range(rows)], float)


def flotteur(bag, at, r=0.045, verre='lueur_flotteur', corde='corde_filet', wire=0.0030, up=(0, 1.0, 0), sides=12):
    """Flotteur de verre soufflé dans ses cordelettes."""
    c, u = np.asarray(at, float), L.unit(np.asarray(up, float))
    K.ball(bag, verre, c, r, u, 7, sides)
    s = L.unit(np.cross(u, (0.31, 0.2, 0.93)))
    w = np.cross(u, s)
    a = np.arange(12) / 12 * math.tau
    for k in range(3):
        d = s * math.cos(k / 3 * math.pi) + w * math.sin(k / 3 * math.pi)
        K.closed_tube(bag, corde, [c + (u * math.cos(q) + d * math.sin(q)) * r * 1.03 for q in a], wire, 3, np.cross(u, d))
    K.closed_tube(bag, corde, [c + (s * math.cos(q) + w * math.sin(q)) * r * 1.03 for q in a], wire, 3, u)
    K.ball(bag, corde, c + u * r * 1.06, wire * 2.4, rows=4, sides=6)
    return c + u * r * 1.12


def algue(bag, field, at, long=0.16, count=5, wide=0.030, seed=1, spread_=0.03, mat='varech'):
    """Bouquet de varech accroché à un volume."""
    rnd = np.random.default_rng(seed)
    c = field.settle(at)[0].astype(float)
    n = field.normal(c[None].astype(F), 0.02)[0].astype(float)
    u = L.unit(np.cross(n, (0.0, 1.0, 0.2)))
    roots = field.settle(c + u * rnd.uniform(-1, 1, count)[:, None] * spread_ + np.array([0, 1.0, 0]) * rnd.uniform(-0.3, 0.3, count)[:, None] * spread_)
    K.kelp(bag, mat, field, roots, long, wide, seed, 5, lift=0.007)


def balanes(bag, field, at, spread_=0.045, count=12, r=0.0105, seed=1, sides=6):
    """Colonie de balanes (tuile balane)."""
    K.crust(bag, 'balane', field, at, spread_, count, r, seed, sides)


def os_courbe(bag, mat, P, r, up=None, flat=0.55, sides=6, n=9):
    """Côte ou lame d'os le long d'une ligne, un peu renflée aux bouts. up : direction du côté large,
    ou la normale de la surface en chaque point (l'os s'y pose à plat)."""
    P = np.asarray(P, float)
    t = np.linspace(0, 1, n)
    wide = r * np.interp(t, [0, 0.08, 0.3, 0.7, 0.92, 1], [0.75, 1.05, 0.90, 0.82, 0.95, 0.60])
    if up is not None and np.ndim(up) == 2:
        up = np.asarray(up, float)
        up = np.stack([np.interp(t, np.linspace(0, 1, len(up)), up[:, k]) for k in range(3)], 1)
        up = np.cross(L.unit(np.gradient(L.spline(P, n), axis=0)), up)
    L.tube(bag, mat, L.spline(P, n), wide, sides, flat=flat, up=up)


def dent(bag, mat, at, way, face, size=0.030, wide=0.62):
    """Dent de requin : un triangle bombé, tranchant sur les côtés."""
    a, d, n = np.asarray(at, float), L.unit(np.asarray(way, float)), L.unit(np.asarray(face, float))
    s = L.unit(np.cross(d, n))
    n = np.cross(s, d)
    w = size * wide / 2
    base = [a - s * w, a + n * size * 0.15, a + s * w, a - n * size * 0.07]
    tip = a + d * size + n * size * 0.03
    V_ = np.array(base + [tip])
    faces = [(1, 0, 4), (2, 1, 4), (3, 2, 4), (0, 3, 4), (0, 1, 2, 3)]      # la base, pour que la dent soit fermée : on sait où est son dehors
    uv = [(0.5, 0.0), (0.0, 0.0), (0.5, 1.0)] * 4 + [(0.5, 0.0)] * 4
    bag.add(mat, V_, faces, uv)


def machoire(bag, os_, dents, c, M_, half=(0.150, 0.175), r=0.0125, count=(17, 15), size=0.040, gap=0.16):
    """Mâchoire de requin ouverte autour d'un visage : deux arcs articulés, deux rangs de dents.
    c, M_ : centre et repère (face vers -z)."""
    c, M_ = np.asarray(c, float), np.asarray(M_, float)
    put = lambda x, y, z=0.0: c + M_ @ np.array([x, y, z])
    for up, n in ((1, count[0]), (-1, count[1])):
        a = np.linspace(-math.pi / 2 + gap, math.pi / 2 - gap, 15)
        bow = lambda q: put(half[0] * math.sin(q) * 1.02, up * (half[1] * math.cos(q) + 0.004), -0.030 * math.cos(q) + 0.012)
        L.tube(bag, os_, [bow(q) for q in a], r * np.interp(np.abs(a), [0, 0.9, 1.45], [0.92, 1.05, 1.30]), 7, n=17, flat=0.72, up=[M_ @ np.array([math.sin(q), up * math.cos(q), 0]) for q in np.linspace(a[0], a[-1], 17)])
        for row in (0, 1):
            for k in range(n - row):
                q = (k + 0.5 + 0.5 * row) / n * 2 - 1
                q = q * (math.pi / 2 - gap - 0.10)
                inward = np.array([-math.sin(q), -up * math.cos(q), 0.0])
                s = size * (0.55 + 0.50 * math.cos(q)) * (1.0 if not row else 0.62)
                dent(bag, dents, bow(q) + M_ @ (inward * r * 0.45 + np.array([0, 0, -0.005 + 0.012 * row])), M_ @ (inward + np.array([0, 0, -0.42 + 0.35 * row])), M_ @ np.array([0, 0, -1.0]), s)
    for s in (-1, 1):
        K.ball(bag, os_, put(s * half[0] * 1.01, 0, 0.014), r * 1.35, rows=5, sides=8)


def echarpe(name, mat, center=(0.0, 1.482, 0.012), half=(0.104, 0.112), r=0.031, turns=2, seed=1, tris=900, tilt=0.012, pitch=0.030):
    """Écharpe enroulée autour du cou : des boudins de laine aux plis tournants. Rend (objet, volume)."""
    from atelier import STEP
    c = np.asarray(center, float)
    f = L.Field(*[L.ticks(c[k] - w, c[k] + w, 0.0036 * STEP) for k, w in enumerate((half[0] + r + 0.03, r * 2 + 0.03 + pitch, half[1] + r + 0.03))])
    a = np.linspace(0, math.tau, 28)
    for k in range(turns):
        y = pitch * (k - (turns - 1) / 2)
        g = 1.0 - 0.05 * k
        P = [c + (half[0] * g * math.sin(q), y - tilt * math.cos(q) + 0.007 * math.sin(3 * q + seed + 2 * k), -half[1] * g * math.cos(q) - 0.006 * math.cos(2 * q + k)) for q in a]
        f.path(P, [r * (1 + 0.10 * math.sin(4 * q + seed + k)) for q in a], 0.006, 56)
    ang = lambda q: np.arctan2(q[:, 0], -(q[:, 2] - F(c[2])))

    def folds(q, n):   # plis qui filent autour du cou, un peu en biais
        t = ang(q)
        return 0.0050 * np.sin(q[:, 1] * 300 + 2.2 * np.sin(2 * t + seed) + 1.3 * np.sin(5 * t)) * L.step(0.95, 0.6, np.abs(n[:, 1])) + 0.0016 * L.fbm(q - c.astype(F), 40, 2, seed)
    f.push(folds, None, None, 0.02)
    return f.object(name, mat, tris), f
