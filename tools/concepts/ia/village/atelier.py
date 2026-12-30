"""Atelier du décor de village : bois assemblé, tonnellerie, roues, sacs, vivres, étoffes, peaux et cordages, prêts à poser.

Il prolonge celui des lieux (../lieux/chantier.py : sacs de triangles rangés par matière, ombre des recoins, écriture du .glb) et
ses images qui se répètent (matieres_village.py). Mètres, y en haut, l'objet posé sur y = 0, son devant vers +z.

Un script eNN_nom.py décrit un élément : CHOIX (ses trois propositions, chacune une fonction qui reçoit un Objet) et VUES
(ses photos, voir photo.gd). python eNN_nom.py <dossier> [choix] [brouillon] écrit NN-k.glb et NN-k.json.
"""
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '../lieux'), os.path.join(HERE, '../armes')]

import numpy as np  # noqa: E402

import chantier as Ch  # noqa: E402
import matieres_village as V  # noqa: E402
import sculptures  # noqa: E402
from chantier import (UP, Bag, Studio, along, block, boulder, coil, cord, grid, lathe, lengths, mix, net, quad, rope, round_section,  # noqa: E402,F401
                      sheet, spline, sweep, tube, tufts, turn, unit, wobble)
from matieres import PAINTS, TILE, step  # noqa: E402

Ch.AIRY |= {'fetus', 'poils', 'signe1', 'signe2', 'signe3', 'signe4', 'verre'}
Ch.SOFT['vitrail'] = 0.0                                                                      # un vitrail au fond de sa baie garde ses couleurs
X, Y, Z = np.eye(3)
IMAGES = os.environ.get('IMAGES', '/tmp/w/images')

# Teintes : elles multiplient des images dont la couleur moyenne n'est pas blanche (chêne : 0.65, 0.52, 0.39) ; sobres et froides.
FUME, NOIR, MIEL, BLOND, VIEUX = (0.53, 0.56, 0.63), (0.30, 0.33, 0.40), (0.84, 0.82, 0.77), (0.97, 1.0, 1.0), (0.69, 0.73, 0.80)       # chêne
DERIVE, CLAIR = (0.80, 0.84, 0.87), (1.0, 0.98, 0.94)                                                                                     # bois
FER, FER_CLAIR = (0.45, 0.46, 0.49), (0.74, 0.75, 0.78)                                                                                   # forge
OR, VIEIL_OR = (0.86, 0.89, 0.95), (0.62, 0.65, 0.76)                                                                                      # laiton
DORE, ARGENT = (0.88, 0.70, 0.38), (0.80, 0.81, 0.80)                                                                                         # emblèmes peints
BRONZE = (0.50, 0.58, 0.74)                                                                                                                # laiton
IVOIRE = (0.96, 0.95, 0.92)                                                                                                                # os
ECRU, LIN = (0.86, 0.80, 0.68), (0.98, 0.94, 0.85)                                                                                         # toile
GARANCE, SANG = (0.62, 0.105, 0.085), (0.42, 0.075, 0.070)                                                                                 # étoffe, peinture claire
CENDRE, SUIE = (0.52, 0.53, 0.56), (0.32, 0.32, 0.345)
INDIGO, HOULE = (0.20, 0.30, 0.44), (0.27, 0.50, 0.54)
CUIR, CUIR_NOIR, CUIR_ROUGE = (0.50, 0.34, 0.23), (0.22, 0.20, 0.195), (0.46, 0.14, 0.11)                                                  # basane
GRAVE = {1: (0.80, 0.83, 0.88), 2: (1.0, 0.98, 0.92), 3: (0.98, 1.0, 1.0)}                                                                 # frises de chaque famille


def tints(rng, base, spread=0.08, hue=0.012, n=None):
    """Chaque pièce un peu plus claire ou plus sombre que sa voisine, à peine plus chaude ou plus froide."""
    return Ch.tints(rng, base, spread, min(hue, 0.010), n)


# --- Repères -----------------------------------------------------------------------------------------------

def teinte(c):
    return np.asarray(c, float) * np.ones(3)


def usee(c, k=0.45, bois=(0.93, 0.92, 0.90)):
    """La teinte d'une arête polie par les mains : plus claire, un peu de bois nu."""
    c = teinte(c)
    return np.clip(c * (1 + 0.32 * k) + (np.asarray(bois) - c) * 0.10 * k + 0.01, 0, 1)


def vers(axe, ref=None):
    """Matrice qui couche l'axe y d'une pièce sur « axe » (ref : où regarde alors son +z)."""
    a = unit(axe)
    ref = np.asarray(ref if ref is not None else (Z if abs(a[2]) < 0.9 else X), float)
    z = unit(ref - a * np.dot(ref, a))
    return np.stack([np.cross(a, z), a, z], 1)


def face(normal, haut=Y):
    """Matrice d'une pièce dessinée de face (x à droite, y en haut, z vers l'œil) qui regarde « normal »."""
    n = unit(normal)
    u = np.asarray(haut, float) - n * np.dot(haut, n)
    if np.linalg.norm(u) < 1e-6:
        u = X - n * n[0]
    u = unit(u)
    return np.stack([np.cross(u, n), u, n], 1)


def arc(c, r, a0, a1, n, plan=(X, Y)):
    """Arc de cercle, angles en degrés, dans le plan (droite, haut)."""
    a = np.radians(np.linspace(a0, a1, n))[:, None]
    return np.asarray(c, float) + r * (np.cos(a) * np.asarray(plan[0]) + np.sin(a) * np.asarray(plan[1]))


# --- Bois assemblé --------------------------------------------------------------------------------------------

def prisme(bag, mat, path, sect, up=Y, tint=1.0, faces=None, rng=None, scale=None, twist=None, caps=True, bouts=None, bout_tint=None, doux=True):
    """Une section promenée le long d'un chemin, comme chantier.sweep, mais chaque côté a sa teinte : arêtes usées, dessous sombres.
    faces : par côté, un facteur, une teinte ou None (côté absent) ; bouts : rang d'un bois scié (0 à 3) pour les deux bouts."""
    path, sect = np.asarray(path, float), np.asarray(sect, float)
    m, k = len(path), len(sect)
    d = unit(np.gradient(path, axis=0))
    up = np.asarray(up, float)
    if up.ndim == 1:
        if abs(np.dot(unit(up), d[0])) > 0.98:
            up = Z if abs(d[0][2]) < 0.9 else X
        n = np.zeros_like(path)
        n[0] = unit(up - d[0] * np.dot(up, d[0]))
        for i in range(1, m):
            n[i] = unit(n[i - 1] - d[i] * np.dot(n[i - 1], d[i]))
    else:
        n = unit(up - d * np.sum(up * d, 1, keepdims=True))
    w = np.cross(d, n)
    size = np.ones((m, 2)) if scale is None else np.broadcast_to(np.asarray(scale, float).reshape(m, -1), (m, 2))
    x, y = sect[None, :, 0] * size[:, :1], sect[None, :, 1] * size[:, 1:]
    if twist is not None:
        a = np.broadcast_to(np.asarray(twist, float), (m,))[:, None]
        x, y = x * np.cos(a) - y * np.sin(a), x * np.sin(a) + y * np.cos(a)
    p = path[:, None] + x[..., None] * w[:, None] + y[..., None] * n[:, None]
    q = np.concatenate([p, p[:, :1]], 1)
    ring = np.vstack([sect, sect[:1]])
    peri = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(ring, axis=0), axis=1))])
    ru, rv = rng.random(2) if rng is not None else (0.0, 0.0)
    u, v = lengths(path) / TILE[mat][0] + ru, peri / TILE[mat][1] + rv
    quadn = np.cross(q[:-1, 1:] - q[:-1, :-1], q[1:, :-1] - q[:-1, :-1])
    quadn = unit(quadn)                                                                        # (m-1, k, 3)
    if doux and m > 2:
        ringn = np.concatenate([quadn[:1], unit(quadn[:-1] + quadn[1:]), quadn[-1:]], 0)
    base = np.asarray(tint, float)
    base = np.broadcast_to(base[:, None] if base.ndim == 1 and len(base) == m and m != 3 else base, (m, 3))
    keep = [j for j in range(k) if faces is None or faces[j] is not None]
    P, N, UV, C = [], [], [], []
    for j in keep:
        f = np.ones(3) if faces is None else teinte(faces[j])
        a, b, c, e = q[:-1, j], q[:-1, j + 1], q[1:, j], q[1:, j + 1]
        P.append(np.stack([a, b, c, e], 1))
        nn = np.stack([ringn[:-1, j]] * 2 + [ringn[1:, j]] * 2, 1) if doux and m > 2 else np.repeat(quadn[:, j][:, None], 4, 1)
        N.append(nn)
        UV.append(np.stack([np.stack([u[:-1], np.full(m - 1, v[j])], 1), np.stack([u[:-1], np.full(m - 1, v[j + 1])], 1),
                            np.stack([u[1:], np.full(m - 1, v[j])], 1), np.stack([u[1:], np.full(m - 1, v[j + 1])], 1)], 1))
        lum = f if rng is None or j % 2 == 0 else f * rng.uniform(0.86, 1.16)
        C.append(np.stack([base[:-1] * lum] * 2 + [base[1:] * lum] * 2, 1))
    P, N, UV, C = (np.concatenate(o).reshape(-1, o[0].shape[-1]) for o in (P, N, UV, C))
    o = np.arange(len(P) // 4)[:, None] * 4
    bag.add(mat, P, np.concatenate([o + (0, 1, 2), o + (1, 3, 2)]), UV, np.clip(C, 0, 1), N)
    if caps:
        first, last = (True, True) if caps is True else caps
        for r, order, there in ((0, np.arange(k)[::-1], first), (m - 1, np.arange(k), last)):
            if not there:
                continue
            pts = p[r][order]
            tris = [(0, t, t + 1) for t in range(1, k - 1)]
            if bouts is None:
                uvc = np.stack([y[r][order] / TILE[mat][0], x[r][order] / TILE[mat][1]], 1) + (ru, rv)
                bag.add(mat, pts, tris, uvc, np.clip(teinte(bout_tint) if bout_tint is not None else base[r] * 0.74, 0, 1) * np.ones((k, 3)))
            else:
                off = rng.uniform(-0.05, 0.05, 2) + (0, 0.07) if rng is not None else np.zeros(2)
                cell = np.array(divmod(int(bouts), 2)[::-1], float) * 0.5 + 0.25
                far = np.stack([x[r][order], y[r][order]], 1)
                uvc = cell + np.clip(far * 1.05 + off, -0.21, 0.21)
                bag.add('bout', pts, tris, uvc, np.clip(teinte(bout_tint) if bout_tint is not None else base[r] * 1.05, 0, 1) * np.ones((k, 3)))
    return bag


def pan(large, haut, c=0.008):
    """Section d'une pièce de bois équarrie, arêtes rabattues ; côtés : gauche, arête, dessus, arête, droite, arête, dessous, arête."""
    a, b, c = large / 2, haut / 2, min(c, 0.32 * min(large, haut))
    return np.array(((-a, -b + c), (-a, b - c), (-a + c, b), (a - c, b), (a, b - c), (a, -b + c), (a - c, -b), (-a + c, -b)))


def poutre(bag, mat, a, b, large, haut, up=Y, tint=1.0, c=0.008, rng=None, use=0.5, n=0, bouts=None, courbe=0.0, sans=(), caps=True, scale=None, twist=None, pas=0.32, bois=(0.93, 0.92, 0.90)):
    """Pièce de bois de a à b (b absent : a est le chemin). use : usure des arêtes ; courbe : flèche vers up ; sans : côtés à taire
    (« dessous », « dessus », « gauche », « droite »)."""
    path = np.asarray(a, float) if b is None else None
    if path is None:
        a, b = np.asarray(a, float), np.asarray(b, float)
        n = n or max(1, int(math.ceil(np.linalg.norm(b - a) / pas)))
        t = np.linspace(0, 1, n + 1)[:, None]
        path = a + (b - a) * t
        if courbe:
            path = path + np.asarray(up, float) * (courbe * 4 * t * (1 - t))
    t0 = teinte(tint)
    edge = usee(t0, use, bois) / np.maximum(t0, 1e-3)
    names = ('gauche', None, 'dessus', None, 'droite', None, 'dessous', None)
    faces = [None if nm in sans else (edge if i % 2 else (0.86 if nm == 'dessous' else 1.0)) for i, nm in enumerate(names)]
    if scale is not None and len(np.atleast_1d(scale)) != len(path):
        scale = along(np.asarray(scale, float), len(path)) if np.ndim(scale) == 1 else np.stack([along(np.asarray(scale)[:, i], len(path)) for i in (0, 1)], 1)
    return prisme(bag, mat, path, pan(large, haut, c), up, t0, faces, rng, scale, twist, caps, bouts)


def planche(bag, mat, a, b, large, epais, dessus, tint=1.0, c=0.004, rng=None, **k):
    """Planche dont a et b sont les milieux de la face avant, tournée vers « dessus »."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = unit(b - a)
    n = unit(np.asarray(dessus, float) - d * np.dot(dessus, d))
    return poutre(bag, mat, a - n * epais / 2, b - n * epais / 2, large, epais, n, tint, c, rng, **k)


def cloison(bag, mat, coin, u, v, long, haut, planches, epais, tint, rng, jeu=0.003, out=0.002, spread=0.09, hue=0.012, bout_a_bout=0.0, trous=(), **k):
    """Planches côte à côte : couchées le long de u (long), empilées selon v (haut) ; la face regarde u x v. coin : en bas à gauche.
    out : de combien elles s'avancent plus ou moins ; bout_a_bout : bouts inégaux (m)."""
    coin, u, v = np.asarray(coin, float), unit(u), unit(v)
    n = np.cross(u, v)
    h = haut / planches
    for i in range(planches):
        if i in trous:
            continue
        o = coin + v * (i + 0.5) * h + n * rng.uniform(-out, out)
        a, b = rng.uniform(-bout_a_bout, bout_a_bout, 2)
        planche(bag, mat, o + u * a, o + u * (long + b), h - jeu, epais, n, tints(rng, tint, spread, hue), rng=rng, **k)
    return bag


# --- Fer, laiton, clous, cordages ----------------------------------------------------------------------------------

def bande(bag, mat, pts, dehors, large, epais=0.005, tint=FER, c=0.0015, n=0, caps=True, scale=None):
    """Fer plat qui suit une ligne, sa face vers « dehors » (une direction, ou une par point)."""
    pts = spline(pts, n) if n else np.asarray(pts, float)
    dehors = np.asarray(dehors, float)
    if dehors.ndim == 2 and len(dehors) != len(pts):
        dehors = unit(np.stack([np.interp(np.linspace(0, 1, len(pts)), np.linspace(0, 1, len(dehors)), dehors[:, i]) for i in range(3)], 1))
    elif dehors.ndim == 1:
        dehors = np.repeat(dehors[None], len(pts), 0)
    a, c = large / 2, min(c, epais * 0.6)
    sect = np.array(((-a, 0), (-a, epais - c), (-a + c, epais), (a - c, epais), (a, epais - c), (a, 0)))
    if scale is not None:
        scale = np.stack([along(scale, len(pts)), np.ones(len(pts))], 1)
    return prisme(bag, mat, pts, sect, dehors, tint, (0.85, 1.35, 1.0, 1.35, 0.85, None), None, scale, None, caps, None, np.clip(teinte(tint) * 0.9, 0, 1))


def rivet(bag, at, n, r=0.008, mat='forge', tint=FER_CLAIR, haut=0.55, cotes=7):
    """Tête de clou bombée."""
    m = vers(n)
    a = np.linspace(0, 2 * np.pi, cotes, endpoint=False)
    ring = lambda q, y: np.stack([np.sin(a) * q, np.full(cotes, y), np.cos(a) * q], 1)
    v = np.vstack([ring(r, 0), ring(r * 0.72, r * haut * 0.72), [(0, r * haut, 0)]])
    nn = np.vstack([ring(1, 0.35), ring(0.6, 0.8), [(0, 1, 0)]])
    i = np.arange(cotes)
    j = (i + 1) % cotes
    f = np.concatenate([np.stack([i, j, cotes + j], 1), np.stack([i, cotes + j, cotes + i], 1), np.stack([cotes + i, cotes + j, np.full(cotes, 2 * cotes)], 1)])
    c = np.clip(np.concatenate([np.full(cotes, 0.62), np.full(cotes, 1.0), [1.25]])[:, None] * teinte(tint), 0, 1)
    return bag.add(mat, v @ m.T + np.asarray(at, float), f, v[:, (0, 2)] / TILE[mat][0] + 0.3, c, unit(nn) @ m.T)


def rivets(bag, points, n, r=0.008, **k):
    for p in np.asarray(points, float).reshape(-1, 3):
        rivet(bag, p, n, r, **k)
    return bag


def anneau(bag, mat, at, axe, r, fil, tint=FER, n=16, cotes=6, tour=(0, 360), aplati=1.0, haut=None):
    m = vers(axe, haut)
    a = np.radians(np.linspace(*tour, n + 1))
    p = np.stack([np.sin(a) * r * aplati, 0 * a, np.cos(a) * r], 1) @ m.T + np.asarray(at, float)
    return tube(bag, mat, p, fil, cotes, up=np.broadcast_to(unit(axe), p.shape), tint=tint, caps=abs(tour[1] - tour[0]) < 359)


def chaine(bag, a, b, mou=0.05, maillon=0.045, fil=0.0055, mat='forge', tint=FER, cotes=5):
    a, b = np.asarray(a, float), np.asarray(b, float)
    t = np.linspace(0, 1, 60)
    p = a + (b - a) * t[:, None] - Y * (mou * 4 * t * (1 - t))[:, None]
    s = lengths(p)
    count = max(2, int(s[-1] / (maillon * 0.74)))
    for i in range(count):
        at = np.array([np.interp((i + 0.5) / count * s[-1], s, p[:, k]) for k in range(3)])
        q = np.array([np.interp((i + 0.55) / count * s[-1], s, p[:, k]) for k in range(3)])
        d = unit(q - at)
        side = unit(np.cross(d, Y if abs(d[1]) < 0.9 else X))
        n = side if i % 2 else np.cross(d, side)
        w = np.cross(n, d)
        a_ = np.linspace(0, 2 * np.pi, 11)
        ring = at + np.sin(a_)[:, None] * w * maillon * 0.30 + np.cos(a_)[:, None] * d * maillon * 0.5
        tube(bag, mat, ring, fil, cotes, up=np.broadcast_to(n, ring.shape), tint=tint, caps=False)
    return bag


def tour_de_corde(bag, pts, r, tours=1, mat_tint=1.0, n=26, cotes=5, serre=None):
    """Une corde qui fait plusieurs fois le tour d'une ligne fermée (pts), un tour au-dessus de l'autre (serre : décalage)."""
    P = np.asarray(pts, float)
    for k in range(tours):
        q = P + (np.asarray(serre, float) * (k - (tours - 1) / 2) if serre is not None else 0)
        cord(bag, np.vstack([q, q[:1]]), r, cotes, mat_tint)
    return bag


def noeud(bag, at, r=0.012, long=0.14, dehors=Z, tint=1.0, rng=None):
    """Un nœud et deux bouts qui pendent."""
    rng = rng or np.random.default_rng(3)
    at, n = np.asarray(at, float), unit(dehors)
    s = unit(np.cross(Y, n))
    lathe(b := Bag(), 'corde', [(0, -r * 1.7), (r * 1.5, -r), (r * 1.8, 0), (r * 1.5, r), (0, r * 1.7)], 7, tint=tint)
    bag.merge(b, at + n * r * 0.8)
    for k in (-1, 1):
        ln = long * rng.uniform(0.7, 1.1)
        cord(bag, spline([at + n * r, at + n * r * 1.6 + s * k * ln * 0.20 - Y * ln * 0.25, at + n * r * 1.1 + s * k * ln * 0.26 - Y * ln * 0.66, at + n * r * 0.8 + s * k * ln * 0.22 - Y * ln], 6), r * 0.72, 5, tint)
    return bag


def ligature(bag, at, axe, r, large=0.06, corde=0.010, tint=1.0, carre=None):
    """Tours de corde serrés autour d'une pièce ronde (r) ou carrée (carre : demi-largeurs selon (côté, autre côté))."""
    tours = max(2, int(large / (corde * 1.9)))
    m = vers(axe)
    a = np.linspace(0, 2 * np.pi, 15)
    for k in range(tours):
        y = (k - (tours - 1) / 2) * large / tours
        if carre is None:
            p = np.stack([np.sin(a) * (r + corde * 0.6), y + 0.004 * np.sin(a + k), np.cos(a) * (r + corde * 0.6)], 1)
        else:
            hx, hz = carre[0] + corde * 0.6, carre[1] + corde * 0.6
            s, c = np.sin(a), np.cos(a)
            q = 1 / np.maximum(np.abs(s) / hx, np.abs(c) / hz)
            q = np.minimum(q, np.hypot(hx, hz) * 0.94)
            p = np.stack([s * q, y + 0.003 * np.sin(a + k), c * q], 1)
        cord(bag, p @ m.T + np.asarray(at, float), corde, 4, np.asarray(teinte(tint)) * (0.92 + 0.08 * (k % 2)))
    return bag


# --- Pièces tournées ------------------------------------------------------------------------------------------------

def tournage(bag, mat, profil, at=(0, 0, 0), axe=Y, cotes=14, tint=1.0, rng=None, facettes=False, per=None):
    """Pièce de tour : profil [(rayon, hauteur)] le long de « axe » ; tint : une teinte, ou une par point du profil."""
    b = Bag()
    prof = np.asarray(profil, float)
    if prof[0, 1] > prof[-1, 1]:
        prof = prof[::-1]
        tint = tint[::-1] if np.ndim(tint) == 2 else tint
    c = np.asarray(tint, float)
    lathe(b, mat, prof, cotes, tint=c[None, ::-1] if c.ndim == 2 else c, facets=facettes, rng=rng, per=per)
    return bag.merge(b, at, matrix=vers(axe))


def boule(bag, mat, at, r, tint=1.0, cotes=9, rangs=5, plat=1.0, axe=Y, haut=None, rng=None):
    """Boule ou fruit ; plat : écrasée ; haut : teinte du dessus."""
    t = np.linspace(-np.pi / 2, np.pi / 2, rangs + 1)
    prof = np.stack([np.cos(t) * r, np.sin(t) * r * plat], 1)
    prof[0, 0] = prof[-1, 0] = 0
    c = teinte(tint)
    if haut is not None:
        c = np.stack([mix(c, teinte(haut), step(-0.3, 0.9, np.sin(q))) for q in t])
    return tournage(bag, mat, prof, at, axe, cotes, c, rng)


# --- Roues et tonneaux ----------------------------------------------------------------------------------------------

def roue(r=0.55, large=0.066, rais=12, jante=0.075, moyeu=(0.080, 0.26), mat='chene', tint=FUME, fer=FER, fer_mat='forge', style=1, rng=None, cloute=True):
    """Roue de charrette, l'axe sur z, le centre en 0 ; bois debout sur six jantes, bandage de fer, moyeu fretté."""
    rng = rng or np.random.default_rng(7)
    b = Bag()
    rj = r - 0.012 - jante / 2
    for k in range(6):
        a = np.radians(np.linspace(60 * k + 0.5, 60 * k + 59.5, 8))
        out = np.stack([np.cos(a), np.sin(a), 0 * a], 1)
        c = tints(rng, tint, 0.09, 0.02)
        e = usee(c, 0.6) / np.maximum(c, 1e-3)
        prisme(b, mat, out * rj, pan(large, jante, 0.011), out, c, (1, None, None, None, 1, e, 0.80, e), rng, caps=True)
    a = np.linspace(0, 2 * np.pi, 41)
    out = np.stack([np.cos(a), np.sin(a), 0 * a], 1)
    prisme(b, fer_mat, out * (r - 0.012), np.array(((-large / 2 - 0.003, -0.004), (-large / 2 - 0.003, 0.009), (-large / 2 + 0.003, 0.012), (large / 2 - 0.003, 0.012), (large / 2 + 0.003, 0.009), (large / 2 + 0.003, -0.004))),
           out, fer, (1.05, 1.4, 1.0, 1.4, 1.05, None), None, caps=False)
    rm, hm = moyeu[0], moyeu[1] / 2
    for k in range(rais):
        q = 2 * np.pi * (k + 0.5) / rais
        d = np.array((np.cos(q), np.sin(q), 0.0))
        c = tints(rng, tint, 0.07, 0.02)
        poutre(b, mat, d * rm * 0.80, d * (r - jante - 0.006), 0.036, 0.046, Z, c, 0.010, rng, 0.55, 3, scale=[(1.05, 1.0), (0.80, 0.86), (0.74, 0.72), (0.96, 0.80)], caps=False)
    prof = np.array([(0.0, -hm), (0.56, -hm), (0.66, -hm * 0.90), (0.70, -hm * 0.62), (0.90, -hm * 0.40), (1.0, -hm * 0.26), (1.0, hm * 0.26), (0.90, hm * 0.40), (0.70, hm * 0.62), (0.66, hm * 0.90), (0.56, hm), (0.0, hm)]) * (rm, 1)
    tournage(b, mat, prof, axe=Z, cotes=16, tint=tints(rng, tint, 0.03) * 0.95, rng=rng)
    for z in (-0.78, -0.33, 0.33, 0.78):                                                           # les frettes
        q = np.interp(abs(z), (0.26, 0.40, 0.62, 0.90), (1.0, 0.90, 0.70, 0.66)) * rm
        tournage(b, fer_mat, [(q, z * hm - 0.013), (q + 0.007, z * hm - 0.011), (q + 0.007, z * hm + 0.011), (q, z * hm + 0.013)], axe=Z, cotes=16, tint=fer)
    for s in (-1, 1):
        tournage(b, fer_mat, [(0.034, hm * 0.98), (0.036, hm + 0.012), (0.024, hm + 0.022), (0.0, hm + 0.026)], axe=(0, 0, s), cotes=10, tint=np.clip(teinte(fer) * 1.25, 0, 1))
    if cloute:
        for k in range(6):
            for s in (-1, 1):
                q = np.radians(60 * k)
                for w in (-0.045, 0.045):
                    rivet(b, (np.cos(q + w) * rj, np.sin(q + w) * rj, s * large / 2), (0, 0, s), 0.0085, fer_mat, np.clip(teinte(fer) * 1.4, 0, 1), cotes=6)
    return b


def galbe(t, r):
    """Rayon d'un tonneau à la hauteur t (0 à 1)."""
    return r * (0.835 + 0.165 * (1 - np.abs(2 * np.asarray(t) - 1) ** 2.2))


def tonneau(r=0.30, h=0.88, douves=18, mat='chene', tint=FUME, cercles='fer', rng=None, dessus=True, dessous=False, bonde=False, cercle_tint=None, vide=0.028, contenu=None):
    """Tonneau debout sur y = 0. cercles : « fer », « laiton » ou « corde » ; dessus, dessous : le fond se voit (False : ouvert) ;
    contenu : (matière, teinte, hauteur) dans un tonneau ouvert."""
    rng = rng or np.random.default_rng(9)
    b = Bag()
    ts = np.array((0.0, 0.03, 0.16, 0.34, 0.52, 0.68, 0.84, 0.97, 1.0))
    R = galbe(ts, r)
    w = 2 * np.pi / douves
    cols = np.array((0.012, 0.075, 0.5, 0.925, 0.988)) if douves <= 12 else np.array((0.014, 0.10, 0.90, 0.986))
    dent = np.where((np.arange(len(cols)) == 0) | (np.arange(len(cols)) == len(cols) - 1), -0.0032, 0.0)
    slope = np.gradient(R, ts * h)
    for k in range(douves):
        c = tints(rng, tint, 0.09, 0.010)
        lean = rng.uniform(-0.0012, 0.0016)
        a = (k + cols) * w
        P = np.stack([np.sin(a)[:, None] * (R + dent[:, None] + lean), np.repeat((ts * h)[None], len(cols), 0), np.cos(a)[:, None] * (R + dent[:, None] + lean)], -1)
        side = np.array((-0.75,) + (0,) * (len(cols) - 2) + (0.75,))
        n = np.stack([np.sin(a), 0 * a, np.cos(a)], 1)[:, None] - slope[None, :, None] * Y + side[:, None, None] * np.stack([np.cos(a), 0 * a, -np.sin(a)], 1)[:, None] * 0.8
        ru, rv = rng.random(2)
        uv = np.stack([np.repeat((ts * h / TILE[mat][0] + ru)[None], len(cols), 0), np.repeat((cols * w * r / TILE[mat][1] + rv)[:, None], len(ts), 1)], -1)
        shade = np.ones((len(cols), len(ts), 1))
        shade[0], shade[-1] = 0.52, 0.52
        shade[:, (0, -1)] *= 0.85
        edge = usee(c, 0.5)
        col = np.where((np.arange(len(ts)) % 8 == 0)[None, :, None], edge, c) * shade
        grid(b, mat, P[:, ::-1], uv[:, ::-1], col[:, ::-1], unit(n)[:, ::-1])
    for top in ((1, dessus), (0, dessous)):                                                        # la tranche des douves, le jable, le fond
        s = 1 if top[0] else -1
        y0, rr = (h if top[0] else 0.0), R[0]
        cote = Bag()
        prof = [(rr - 0.024, y0 - s * vide), (rr - 0.022, y0 - s * 0.002), (rr - 0.020, y0), (rr, y0)]
        lathe(cote, mat, prof if s < 0 else prof[::1], douves, tint=1.0, facets=True, per=[tints(rng, np.asarray(teinte(tint)) * 0.80, 0.10) for _ in range(douves)], rng=rng)
        for mt, parts in cote.mats.items():                                                         # les faces regardent vers le dedans et le haut
            for v, f, uv, c, n in parts:
                want = np.stack([-v[:, 0], np.full(len(v), 0.0), -v[:, 2]], 1)
                flat = np.abs(v[:, 1] - y0) < 0.003
                want = np.where(flat[:, None] & (np.hypot(v[:, 0], v[:, 2]) > rr - 0.0215)[:, None], np.array((0.0, s, 0.0)), unit(want))
                fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
                g = np.where((np.sum(fn * want[f].mean(1), 1) < 0)[:, None], f[:, ::-1], f)
                b.mats.setdefault(mt, []).append((v, g, uv, c, unit(want + 0.15 * s * Y)))
        if top[1]:
            fond(b, mat, rr - 0.022, y0 - s * vide, s, tint, rng, bonde and top[0] == 1)
        elif contenu and top[0]:
            mt, ct, level = contenu
            nappe(b, mt, rr * 1.02 if level < 0.9 else rr - 0.02, level * h, ct, rng, bosse=0.022)
            ys = np.array((level * h - 0.05, (level * h + h) / 2, h - vide + 0.002))                # la paroi du dedans
            aa = np.linspace(0, 2 * np.pi, douves + 1)
            q = galbe(ys / h, r) - 0.023
            P = np.stack([np.sin(aa)[:, None] * q, np.repeat(ys[None], douves + 1, 0), np.cos(aa)[:, None] * q], -1)
            N = np.broadcast_to(np.stack([-np.sin(aa), 0 * aa + 0.2, -np.cos(aa)], 1)[:, None], P.shape)
            grid(b, mat, P, np.stack([np.repeat((ys / TILE[mat][0])[None], douves + 1, 0), np.repeat((aa * r / TILE[mat][1])[:, None], 3, 1)], -1), np.broadcast_to(np.asarray(teinte(tint)) * 0.75, P.shape), unit(N))
    if cercles:
        place = ((0.045, 0.036), (0.165, 0.032), (0.300, 0.030), (0.700, 0.030), (0.835, 0.032), (0.955, 0.036))
        for t, wide in place:
            lo, hi = t - wide / 2 / h, t + wide / 2 / h
            q0, q1 = float(np.interp(lo, ts, R)), float(np.interp(hi, ts, R))
            if cercles == 'corde':
                g = 0.017
                qa = 0.5 * (q0 + q1)
                a = np.linspace(0, 2 * np.pi, 5)
                prof = [(q0 - 0.002, lo * h - 0.004), (qa + g * 0.75, (lo * 0.7 + hi * 0.3) * h), (qa + g * 0.75, (lo * 0.3 + hi * 0.7) * h), (q1 - 0.002, hi * h + 0.004)]
                corde_plate(b, prof, 24, 3, cercle_tint if cercle_tint is not None else 0.95)
                continue
            cm = 'laiton' if cercles == 'laiton' else 'forge'
            ct = teinte(cercle_tint if cercle_tint is not None else (OR if cercles == 'laiton' else FER))
            prof = [(q0 - 0.001, lo * h), (q0 + 0.0055, lo * h + 0.0015), (q1 + 0.0055, hi * h - 0.0015), (q1 - 0.001, hi * h)]
            lathe(b, cm, prof, 24, tint=ct, rng=rng)
            a = rng.uniform(0, 6.28)
            for da in (-0.05, 0.05):
                q = (q0 + q1) / 2 + 0.005
                rivet(b, (np.sin(a + da) * q, t * h, np.cos(a + da) * q), (np.sin(a), 0, np.cos(a)), 0.0065, cm, np.clip(ct * 1.35, 0, 1), cotes=6)
    return b


def corde_plate(bag, prof, cotes, brins, tint=1.0):
    """Des tours de corde serrés autour d'une forme ronde, d'une seule nappe : l'image fait les torons."""
    b = Bag()
    prof = np.asarray(prof, float)
    lathe(b, 'corde', prof, cotes, tint=tint)
    r = prof[:, 0].max()
    out = []
    for v, f, uv, c, n in b.mats['corde']:
        a = np.arctan2(v[:, 0], v[:, 2])
        a = np.linspace(0, 2 * np.pi, cotes + 1).repeat(len(prof)) if len(v) == (cotes + 1) * len(prof) else a
        s = lengths(np.column_stack([prof, 0 * prof[:, 0]]))
        w = np.tile(s[::-1] / s[-1], cotes + 1)
        out.append((v, f, np.stack([a * r / 0.16, w * brins], 1), c, n))
    b.mats['corde'] = out
    return bag.merge(b)


def fond(bag, mat, r, y, s, tint, rng, bonde=False, planches=5):
    """Fond rond de planches, à la hauteur y, vu du côté s (+1 : du dessus)."""
    cut = np.linspace(-r, r, planches + 1)
    cut[1:-1] += rng.uniform(-0.1, 0.1, planches - 1) * r / planches
    for x0, x1 in zip(cut[:-1], cut[1:]):
        x0, x1 = x0 + 0.0012, x1 - 0.0012
        xs = np.linspace(x0, x1, 4)
        z = np.sqrt(np.maximum(r * r - xs * xs, 0))
        q = np.concatenate([np.stack([xs, z], 1), np.stack([xs, -z], 1)[::-1]])
        y_ = y + s * rng.uniform(-0.001, 0.001)
        v = np.stack([q[:, 0], np.full(len(q), y_), q[:, 1]], 1)
        f = [(0, k, k + 1) for k in range(1, len(q) - 1)]
        fn = np.cross(v[f[0][1]] - v[0], v[f[0][2]] - v[0])
        if fn[1] * s < 0:
            f = [t[::-1] for t in f]
        uv = np.stack([q[:, 1] / TILE[mat][0], q[:, 0] / TILE[mat][1]], 1) + rng.random(2)
        bag.add(mat, v, f, uv, tints(rng, np.asarray(teinte(tint)) * 1.18, 0.09, 0.02))
    a = np.linspace(0, 2 * np.pi, 17)[:-1]
    v = np.stack([np.sin(a) * r, np.full(16, y - s * 0.004), np.cos(a) * r], 1)
    f = [(0, k, k + 1) if s > 0 else (0, k + 1, k) for k in range(1, 15)]
    bag.add(mat, v, f, v[:, (0, 2)], np.asarray(teinte(tint)) * 0.20)
    if bonde:
        tournage(bag, mat, [(0.026, 0.0), (0.024, 0.012), (0.018, 0.016), (0.0, 0.017)], (r * 0.45, y, r * 0.2), (0, s, 0), 9, np.clip(teinte(tint) * 1.5, 0, 1))
    return bag


def nappe(bag, mat, r, y, tint, rng, bosse=0.03, cotes=16, rangs=4, anis=1.0, haut=None):
    """Un contenu rond et bosselé (grain, farine, charbon menu) ; bosse : hauteur du milieu."""
    a = np.linspace(0, 2 * np.pi, cotes + 1)
    q = np.linspace(1, 0, rangs + 1)
    bump = rng.uniform(-0.18, 0.18, (cotes + 1, rangs + 1)) * bosse
    bump[-1] = bump[0]
    bump[:, -1] = 0
    P = np.stack([np.sin(a)[:, None] * q * r, y + bosse * (1 - q[None] ** 2) + bump, np.cos(a)[:, None] * q * r * anis], -1)
    uv = P[..., (0, 2)] / np.asarray(TILE[mat]) + rng.random(2)
    e1, e2 = np.gradient(P, axis=0), np.gradient(P, axis=1)
    n = unit(np.cross(e1, e2))
    n = np.where(n[..., 1:2] < 0, -n, n)
    n[:, -1] = Y
    c = np.broadcast_to(teinte(tint), P.shape) if haut is None else mix(np.broadcast_to(teinte(tint), P.shape), teinte(haut), (1 - q)[None, :, None])
    return grid(bag, mat, P, uv, c, n, flip=True)


# --- Sacs, paniers, caisses -------------------------------------------------------------------------------------------

def sac(r=0.20, h=0.52, rng=None, mat='toile', tint=ECRU, ouvert=None, lien=0.95, plat=1.0, mou=1.0):
    """Sac de toile debout sur y = 0. ouvert : (matière, teinte) de ce qu'il montre, le bord roulé ; sinon noué. plat : écrasé d'avant en arrière."""
    rng = rng or np.random.default_rng(4)
    b = Bag()
    n = 18
    a = np.linspace(0, 2 * np.pi, n + 1)
    if ouvert is None:
        t = np.array((0.0, 0.015, 0.10, 0.26, 0.45, 0.62, 0.74, 0.81, 0.85, 0.92, 1.0))
        q = np.array((0.55, 0.80, 0.97, 1.02, 0.97, 0.80, 0.50, 0.22, 0.20, 0.36, 0.50))
        fold = np.array((0, 0.0, 0.01, 0.01, 0.02, 0.07, 0.13, 0.16, 0.16, 0.24, 0.30))
    else:
        t = np.array((0.0, 0.015, 0.10, 0.28, 0.50, 0.72, 0.88, 0.95, 1.0, 0.99, 0.965, 0.945))
        q = np.array((0.55, 0.82, 0.98, 1.04, 1.00, 0.95, 0.93, 1.02, 0.97, 0.88, 0.84, 0.83))
        fold = np.array((0, 0, 0.01, 0.015, 0.02, 0.03, 0.04, 0.05, 0.05, 0.05, 0.04, 0.03))
    p1, p2, p3 = rng.uniform(0, 6.28, 3)
    k3 = rng.integers(8, 12)
    A = a[:, None]
    big = 1 + 0.055 * mou * np.sin(2 * A + p1) * np.sin(np.pi * t)[None] + 0.040 * mou * np.sin(3 * A + p2) * np.sin(np.pi * t)[None]
    rad = r * q[None] * big * (1 + fold[None] * np.cos(k3 * A + p3 + 2 * t[None]))
    lean = rng.uniform(-0.10, 0.10, 2) * r * (t ** 2)[:, None]
    sag = 0.010 * mou * np.sin(2 * A + p3) * np.sin(np.pi * np.clip(t, 0, 1))[None]
    P = np.stack([np.sin(A) * rad + lean[None, :, 0], (t * h)[None] + sag, np.cos(A) * rad * plat + lean[None, :, 1]], -1)
    P[-1] = P[0]
    s = lengths(np.column_stack([q * r, t * h, 0 * t]))
    uv = np.stack([np.repeat((a * r / TILE[mat][0])[:, None], len(t), 1), np.repeat((-s / TILE[mat][1])[None], n + 1, 0)], -1) * 1.7 + rng.random(2)
    e1, e2 = np.gradient(P, axis=0), np.gradient(P, axis=1)
    e1[0] = e1[-1] = (P[1] - P[-2]) / 2
    nn = unit(np.cross(e1, e2))
    c = teinte(tint) * (0.94 + 0.10 * np.cos(k3 * A + p3 + 2 * t[None])[..., None] * np.minimum(fold * 5, 1)[None, :, None])
    c = c * np.interp(t, (0, 0.12, 0.35), (0.62, 0.86, 1.0))[None, :, None]
    grid(b, mat, P[:, ::-1], uv[:, ::-1], np.clip(c, 0, 1)[:, ::-1], nn[:, ::-1])
    if ouvert is None:
        k = 8
        top = P[:, -1]
        mid = np.vstack([top, top.mean(0) - (0, r * 0.12, 0)])
        b.add(mat, mid, [(i, i + 1, n + 1) for i in range(n)], mid[:, (0, 2)] / TILE[mat][0], teinte(tint) * 0.42)
        ring = P[:-1, k] + unit(P[:-1, k] - P[:-1, k].mean(0)) * 0.004
        tour_de_corde(b, ring[::2], 0.0062, 3, 0.95 * lien, serre=(0, 0.0105, 0))
        noeud(b, ring[int(rng.integers(n))], 0.0075, 0.12, unit(ring[0] - ring.mean(0)), 0.95 * lien, rng)
    else:
        ct = P[:-1, -1].mean(0)
        g = Bag()
        nappe(g, ouvert[0], r * 0.84, 0, ouvert[1], rng, 0.07 if len(ouvert) < 3 else ouvert[2], anis=plat)
        b.merge(g, ct)
    return b


def panier(r=0.20, h=0.20, rng=None, evase=1.18, anse=True, tint=1.0, contenu=None, cotes=20, plat=1.0):
    """Panier d'osier, bord tressé ; contenu : (matière, teinte, bosse)."""
    rng = rng or np.random.default_rng(6)
    b = Bag()
    R0, R1 = r / evase, r
    prof = [(R0 * 0.96, 0.0), (R0 * 1.02, 0.012), (mix(R0, R1, 0.55) * 1.02, h * 0.5), (R1, h)]
    m = lambda bag_: b.merge(bag_, matrix=np.diag((1, 1, plat)))
    o = Bag()
    lathe(o, 'osier', prof, cotes, tint=tint, rng=rng)
    dedans = Bag()
    lathe(dedans, 'osier', [(q - 0.010, y) for q, y in prof], cotes, tint=np.asarray(teinte(tint)) * 0.55, rng=rng)
    for mt, parts in dedans.mats.items():
        o.mats.setdefault(mt, []).extend([(v, f[:, ::-1], uv, c, -n) for v, f, uv, c, n in parts])
    m(o)
    e = Bag()
    prof = [(R1 - 0.010, h - 0.006), (R1 + 0.012, h - 0.006), (R1 + 0.016, h + 0.006), (R1 + 0.004, h + 0.016), (R1 - 0.011, h + 0.010)]
    corde_plate(e, prof, cotes, 2, np.asarray(teinte(tint)) * (1.0, 0.90, 0.74))
    m(e)
    if contenu is not None:
        g = Bag()
        nappe(g, contenu[0], R1 * 0.95, h * 0.86, contenu[1], rng, contenu[2] if len(contenu) > 2 else 0.04)
        m(g)
    if anse:
        a = np.linspace(0, np.pi, 13)
        for z in (-0.012, 0.012):
            p = np.stack([np.cos(a) * R1, h + np.sin(a) * R1 * 0.95, np.full(13, z) + 0.010 * np.sin(a * 7 + (0 if z > 0 else np.pi))], 1)
            tube(b, 'osier', p, 0.0085, 6, tint=np.asarray(teinte(tint)) * 0.95, rng=rng)
    return b


def caisse(long, haut, prof, rng=None, mat='chene', tint=MIEL, lattes=3, jeu=0.008, epais=0.016, montant=0.050, couvercle=True, ferrure=None, dedans=None, bois_use=0.5):
    """Caisse de planches à montants d'angle, posée sur y = 0, le milieu en 0. ferrure : (matière, teinte) de ses coins ;
    couvercle : planches du dessus ; dedans : (matière, teinte, bosse) si elle est ouverte."""
    rng = rng or np.random.default_rng(5)
    b = Bag()
    x, z = long / 2, prof / 2
    for n, u, half, off in ((Z, X, x, z), (-Z, -X, x, z), (X, -Z, z, x), (-X, Z, z, x)):
        cloison(b, mat, n * (off - 0.010) - u * (half - 0.004), u, Y, 2 * half - 0.008, haut, lattes, epais, tint, rng, jeu, c=0.004, use=bois_use)
        for s in (-1, 1):
            p = n * off + u * s * (half - montant / 2)
            planche(b, mat, p, p + Y * haut, montant, 0.018, n, tints(rng, np.asarray(teinte(tint)) * 0.92, 0.06), 0.004, rng, use=bois_use)
            for y in (0.12, 0.5, 0.88):
                rivet(b, p + Y * haut * y, n, 0.0052, tint=FER, cotes=5)
    if couvercle:
        k = max(2, round(prof / 0.15))
        cloison(b, mat, (-x - 0.006, haut + epais, z + 0.006), X, -Z, long + 0.012, prof + 0.012, k, epais, tint, rng, 0.004, c=0.004, use=bois_use)
        for s in (-1, 1):
            planche(b, mat, (s * (x - 0.07), haut + epais * 2, -z), (s * (x - 0.07), haut + epais * 2, z), 0.055, epais, Y, tints(rng, np.asarray(teinte(tint)) * 0.92, 0.06), 0.004, rng, use=bois_use)
    else:
        for n, u, half, off in ((Z, X, x, z), (-Z, -X, x, z), (X, -Z, z, x), (-X, Z, z, x)):         # l'intérieur, plus sombre
            p = n * (off - 0.027)
            quad(b, mat, p + u * half * 0.97 + Y * 0.02, p - u * half * 0.97 + Y * 0.02, p - u * half * 0.97 + Y * haut * 0.995, p + u * half * 0.97 + Y * haut * 0.995, np.asarray(teinte(tint)) * 0.55)
        quad(b, mat, (-x, 0.02, z), (x, 0.02, z), (x, 0.02, -z), (-x, 0.02, -z), np.asarray(teinte(tint)) * 0.40)
        if dedans:
            tas_plat(b, dedans[0], (-x + 0.02, x - 0.02), (-z + 0.02, z - 0.02), haut * 0.86, dedans[1], rng, dedans[2] if len(dedans) > 2 else 0.05)
    if ferrure:
        fm, ft = ferrure
        for sx in (-1, 1):
            for sz in (-1, 1):
                for y0, y1 in ((0.0, 0.085), (haut - 0.070, haut + (epais * 2 if couvercle else 0) + 0.004)):
                    c = np.array((sx * (x + 0.001), 0, sz * (z + 0.001)))
                    pts = [c + (-sx * 0.085, 0, 0), c, c + (0, 0, -sz * 0.085)]
                    for a_, b_, n in ((pts[0], pts[1], (0, 0, sz)), (pts[1], pts[2], (sx, 0, 0))):
                        q = (np.asarray(a_) + b_) / 2 + Y * (y0 + y1) / 2 + np.asarray(n, float) * 0.0025
                        half = np.abs(np.asarray(b_) - a_) / 2 + np.abs(n) * 0.0025 + Y * (y1 - y0) / 2
                        block(b, fm, q, half * 2, ft, chamfer=0.002, rng=rng)
                        rivet(b, q + np.asarray(n) * 0.0025, n, 0.0075, fm, np.clip(teinte(ft) * 1.3, 0, 1), cotes=6)
    return b


def tas_plat(bag, mat, xs, zs, y, tint, rng, bosse=0.05, n=(9, 7)):
    """Un contenu bosselé dans un cadre rectangulaire."""
    x, z = np.linspace(*xs, n[0]), np.linspace(*zs, n[1])
    G, H = np.meshgrid(x, z, indexing='ij')
    u, v = np.meshgrid(np.linspace(0, 1, n[0]), np.linspace(0, 1, n[1]), indexing='ij')
    h = y + bosse * np.minimum(np.sin(np.pi * u), 0.9) * np.minimum(np.sin(np.pi * v), 0.9) + rng.uniform(-0.15, 0.15, G.shape) * bosse
    P = np.stack([G, h, H], -1)
    return sheet(bag, mat, P, tint, np.stack([G, H], -1) / np.asarray(TILE[mat]))


# --- Vivres et vaisselle ---------------------------------------------------------------------------------------------

def tas(bag, fn, centre, demi, r, rng, etages=2, serre=0.94, bosse=0.0):
    """Empile des choses rondes (fn(bag, at, r, rng)) en pyramide basse dans un rectangle (demi-côtés)."""
    c = np.asarray(centre, float)
    for e in range(etages):
        hx, hz = demi[0] - r - e * r * 0.95, demi[1] - r - e * r * 0.95
        if hx < -1e-6 or hz < -1e-6:
            break
        nx, nz = int(round(2 * hx / (2 * r * serre))) + 1, int(round(2 * hz / (1.74 * r * serre))) + 1
        for j in range(nz):
            for i in range(nx - (j % 2 if nx > 1 else 0)):
                x = (i + (0.5 * (j % 2) if nx > 1 else 0) - (nx - 1) / 2) * 2 * r * serre
                z = (j - (nz - 1) / 2) * 1.74 * r * serre
                p = c + (x, r + e * r * 1.55, z) + rng.uniform(-0.10, 0.10, 3) * r * (1, 0.5, 1)
                if bosse:
                    p[1] += bosse * (1 - (x / max(demi[0], 1e-3)) ** 2) * (1 - (z / max(demi[1], 1e-3)) ** 2)
                fn(bag, p, r * rng.uniform(0.90, 1.06), rng)
    return bag


def pomme(teintes=((0.66, 0.10, 0.06), (0.72, 0.26, 0.08), (0.52, 0.56, 0.16))):
    def fait(bag, at, r, rng):
        c = np.asarray(teintes[rng.integers(len(teintes))]) * rng.uniform(0.88, 1.12)
        ax = unit((rng.normal(0, 0.35), 1, rng.normal(0, 0.35)))
        t = np.linspace(-1.2, 1.22, 6)
        prof = [(0, -0.80 * r)] + [(np.cos(q) * r * 1.02, np.sin(q) * r * 0.90) for q in t] + [(0, 0.74 * r)]
        k = np.linspace(0, 1, len(prof))[:, None]
        tournage(bag, 'glacis', prof, at, ax, 9, np.clip(c * (0.82 + 0.25 * k) + np.array((0.10, 0.10, 0.02)) * k ** 3, 0, 1), rng)
        tube(bag, 'bois', [np.asarray(at) + ax * r * 0.70, np.asarray(at) + ax * r * 1.12 + (r * 0.10, 0, 0)], (0.0030, 0.0024), 4, tint=(0.42, 0.32, 0.22), caps=False)
    return fait


def legume(teintes, plat=0.9, mat='lisse', feuille=None):
    def fait(bag, at, r, rng):
        c = np.asarray(teintes[rng.integers(len(teintes))]) * rng.uniform(0.88, 1.12)
        ax = unit((rng.normal(0, 0.4), 1, rng.normal(0, 0.4)))
        boule(bag, mat, at, r, np.clip(c, 0, 1), 8, 5, plat, ax, np.clip(c * 1.15, 0, 1), rng)
        if feuille is not None:
            for k in range(3):
                d = unit(ax + rng.normal(0, 0.35, 3))
                tube(bag, 'lisse', [np.asarray(at) + ax * r * 0.7, np.asarray(at) + d * r * 1.7], (r * 0.10, r * 0.03), 4, tint=feuille, caps=False)
    return fait


def chou(bag, at, r, rng):
    """Un chou : une boule et ses feuilles ourlées."""
    boule(bag, 'lisse', at, r * 0.80, (0.44, 0.58, 0.30), 9, 5, 0.95, haut=(0.62, 0.72, 0.42), rng=rng)
    for k in range(7):
        a = 2 * np.pi * k / 7 + rng.uniform(-0.2, 0.2)
        d, s = np.array((np.cos(a), 0, np.sin(a))), np.array((-np.sin(a), 0, np.cos(a)))
        u, v = np.linspace(-1, 1, 5), np.linspace(0, 1, 5)
        U, W = np.meshgrid(u, v, indexing='ij')
        q = -1.1 + 1.9 * W
        rr = r * (0.86 + 0.14 * W + 0.05 * np.sin(U * 7 + k))
        P = np.asarray(at) + (np.cos(q) * rr)[..., None] * d + (np.sin(q) * rr * 0.95)[..., None] * Y + (U * r * 0.52 * np.sin(np.pi * (0.18 + 0.70 * W)))[..., None] * s
        c = mix((0.40, 0.54, 0.26), (0.66, 0.76, 0.46), np.clip(W * 0.7 + 0.3 * (1 - np.abs(U)), 0, 1)[..., None])
        n = unit(P - np.asarray(at))
        uv = P[..., :2] / 0.5
        grid(bag, 'lisse', P, uv, c, n)
        grid(bag, 'lisse', P, uv, c * 0.8, -n, flip=True)
    return bag


def pain(bag, at, long=0.26, large=0.13, haut=0.095, yaw=0.0, rng=None, tint=1.0, entailles=3):
    rng = rng or np.random.default_rng(2)
    b = Bag()
    t = np.linspace(0, 1, 8)
    w = np.sin(np.pi * np.clip(t, 0.02, 0.98)) ** 0.42
    p = np.stack([(t - 0.5) * long, np.full(8, haut * 0.46), 0.006 * np.sin(t * 5)], 1)
    a = -np.linspace(0, 2 * np.pi, 12, endpoint=False)
    sect = np.stack([np.cos(a) * large / 2, np.where(np.sin(a) > 0, np.sin(a) * haut * 0.54, np.maximum(np.sin(a) * haut * 0.62, -0.42 * haut))], 1)
    sweep(b, 'croute', p, sect, Y, tint, rng, scale=np.stack([w, 0.55 + 0.45 * w], 1))
    for k in range(entailles):
        x = (k - (entailles - 1) / 2) * long * 0.24
        d = np.array((0.34, 0, 0.94)) * large * 0.36
        c = np.array((x, haut * 0.985, 0))
        q = np.array([c - d - Y * haut * 0.13, c - (0.012, 0.0, 0), c + d - Y * haut * 0.13, c + (0.012, 0.0, 0)])
        b.add('croute', q, ((0, 2, 1), (0, 3, 2)) if np.cross(q[2] - q[0], q[1] - q[0])[1] > 0 else ((0, 1, 2), (0, 2, 3)), q[:, (0, 2)] / 0.4, np.clip(np.array((1.5, 1.45, 1.35)) * teinte(tint), 0, 1))
    return bag.merge(b, at, yaw)


def fromage(bag, at, r=0.12, h=0.075, yaw=0.0, rng=None, croute=(0.98, 0.88, 0.62), pate=(0.98, 0.88, 0.60), entame=60):
    """Une meule entamée (entame : degrés du morceau parti)."""
    b = Bag()
    n = 22
    a = np.radians(np.linspace(entame / 2, 360 - entame / 2, n))
    out = np.stack([np.sin(a), 0 * a, np.cos(a)], 1)
    for rows, nrm in ((((1.0, 0.10), (1.03, 0.5), (1.0, 0.90)), None),):
        P = np.stack([out * r * q + Y * h * y for q, y in rows[::-1]], 1)
        N = np.stack([unit(out + Y * k) for k in (0.4, 0, -0.4)], 1)
        uv = np.stack([np.repeat((a * r / 0.4)[:, None], 3, 1), np.repeat(np.array((0, 0.1, 0.2))[None], n, 0)], -1)
        grid(b, 'croute', P, uv, np.broadcast_to(teinte(croute), P.shape), N)
    for y, q, s in ((h, 0.90, 1), (0, 0.9, -1)):
        ring = np.stack([out * r * 0.985 + Y * abs(y - h * 0.08 * (1 if s > 0 else -1)), out * r * 0.93 + Y * y], 1)
        mid = np.vstack([ring[:, 1], [(0, y, 0)]])
        f = [(i, i + 1, n) if s > 0 else (i + 1, i, n) for i in range(n - 1)]
        b.add('croute', mid, f, mid[:, (0, 2)] / 0.4, teinte(croute) * 0.98)
    for k, sg in ((0, 1), (-1, -1)):
        d = out[k]
        q = np.array([(0, 0, 0), d * r, d * r * 1.0 + Y * h * 0.92, d * r * 0.93 + Y * h, (0, h, 0)])
        f = [(0, 1, 2), (0, 2, 3), (0, 3, 4)]
        w = np.cross(q[1] - q[0], q[4] - q[0])
        want = np.cross(Y, d) * -sg
        b.add('lisse', q, f if np.dot(w, want) > 0 else [t[::-1] for t in f], np.stack([q @ d, q[:, 1]], 1) / 0.5, teinte(pate))
    return bag.merge(b, at, yaw)


def cruche(bag, at, r=0.09, h=0.22, tint=(0.62, 0.34, 0.20), mat='glacis', anse=True, yaw=0.0, rng=None, bande_=None, cotes=16):
    """Pichet ou jarre tourné, un bandeau peint."""
    b = Bag()
    prof = np.array([(0.0, 0.0), (0.62, 0.0), (0.66, 0.03), (0.92, 0.24), (1.0, 0.42), (0.88, 0.62), (0.58, 0.78), (0.52, 0.86), (0.62, 0.97), (0.66, 1.0), (0.58, 1.0), (0.48, 0.90), (0.0, 0.86)]) * (r, h)
    c = np.repeat(teinte(tint)[None], len(prof), 0)
    c[-2:] *= 0.45
    if bande_ is not None:
        c[4:6] = teinte(bande_)
    tournage(b, mat, prof, cotes=cotes, tint=c, rng=rng)
    if anse:
        tube(b, mat, spline([(r * 0.56, h * 0.93, 0), (r * 1.10, h * 0.94, 0), (r * 1.42, h * 0.70, 0), (r * 1.22, h * 0.48, 0), (r * 0.94, h * 0.44, 0)], 12), (0.012, 0.010, 0.010, 0.011), 7, flat=1.4, tint=teinte(tint) * 0.95)
    return bag.merge(b, at, yaw)


def bouteille(bag, at, h=0.27, tint=(0.16, 0.26, 0.15), yaw=0.0, cire=None, couche=None):
    b = Bag()
    prof = [(0, 0), (0.036, 0), (0.040, 0.012), (0.040, h * 0.52), (0.030, h * 0.66), (0.0145, h * 0.76), (0.0135, h * 0.95), (0.0165, h * 0.955), (0.0165, h * 0.985), (0.0, h * 0.99)]
    tournage(b, 'glacis', prof, cotes=12, tint=tint)
    tournage(b, 'lisse', [(0.0175, h * 0.90), (0.0185, h * 0.93), (0.0180, h * 0.985), (0.010, h * 1.0), (0, h * 1.002)], cotes=9, tint=cire if cire is not None else (0.70, 0.55, 0.36))
    return bag.merge(b, at, yaw) if couche is None else bag.merge(b, at, matrix=vers(couche))


def chope(bag, at, r=0.050, h=0.125, mat='chene', tint=MIEL, cercle=('forge', FER), yaw=0.0, mousse=True, rng=None):
    """Chope à douves, deux cercles, une anse."""
    rng = rng or np.random.default_rng(8)
    b = Bag()
    lathe(b, mat, [(r * 1.06, 0), (r * 0.98, h)], 12, per=tints(rng, tint, 0.09, 0.02, 12), rng=rng)
    lathe(b, mat, [(r * 0.98, h), (r * 0.82, h), (r * 0.80, h * 0.80)], 12, tint=teinte(tint) * 0.8)
    for y in (0.14, 0.80):
        q = r * (1.06 - 0.08 * y)
        lathe(b, cercle[0], [(q, h * y - 0.007), (q + 0.003, h * y - 0.006), (q + 0.003, h * y + 0.006), (q, h * y + 0.007)], 14, tint=cercle[1])
    nappe(b, 'lisse', r * 0.84, h * 0.88, (0.98, 0.94, 0.82) if mousse else (0.30, 0.10, 0.08), rng, 0.022 if mousse else 0.0, 10, 2)
    poutre(b, mat, spline([(r * 0.95, h * 0.84, 0), (r * 1.62, h * 0.82, 0), (r * 1.72, h * 0.50, 0), (r * 1.60, h * 0.20, 0), (r * 0.98, h * 0.16, 0)], 9), None, 0.016, 0.012, Z, tint, 0.003, rng)
    return bag.merge(b, at, yaw)


def poisson(bag, at, sens=X, haut=Y, long=0.32, tint=(0.62, 0.68, 0.72), ventre=(0.95, 0.95, 0.92), rng=None, gras=1.0, courbe=0.0):
    """Poisson entier : le nez vers « sens », le dos vers « haut »."""
    rng = rng or np.random.default_rng(1)
    b = Bag()
    t = np.array((0.0, 0.05, 0.16, 0.34, 0.56, 0.76, 0.87))
    hh = np.array((0.010, 0.050, 0.092, 0.115, 0.092, 0.046, 0.026)) * gras
    ww = np.array((0.008, 0.032, 0.055, 0.062, 0.046, 0.020, 0.010)) * gras
    q = courbe * np.sin(np.pi * t)
    path = np.stack([0.5 - t, 0 * t, q], 1)
    a = -np.linspace(0, 2 * np.pi, 9, endpoint=False) + np.pi / 2
    sect = np.stack([np.cos(a), np.sin(a)], 1)
    d = unit(np.gradient(path, axis=0))
    w = np.cross(d, Y)
    P = path[:, None] + sect[None, :, 0, None] * ww[:, None, None] * w[:, None] + sect[None, :, 1, None] * hh[:, None, None] * Y
    c = mix(ventre, tint, step(-0.35, 0.45, sect[:, 1])[:, None])
    c = np.where((sect[:, 1] > 0.75)[:, None], np.asarray(tint) * 0.62, c)
    n = np.gradient(P, axis=0)
    n = unit(np.cross(np.roll(P, -1, 1) - np.roll(P, 1, 1), n))
    P, n = np.concatenate([P, P[:, :1]], 1), np.concatenate([n, n[:, :1]], 1)
    cc = np.broadcast_to(np.vstack([c, c[:1]]), P.shape)
    uv = np.stack([np.repeat((t * long)[:, None], 10, 1), np.repeat((np.linspace(0, 1, 10) * 0.32 * long)[None], 7, 0)], -1) * 2.4 + rng.random(2)
    grid(b, 'poisson', P, uv, cc, n)
    x = 0.5 - 0.87
    end = q[-1]
    fin = np.clip(np.asarray(tint) * 0.80, 0, 1)
    tail = np.array([(x + 0.02, 0.022, end), (x - 0.13, 0.105, end - courbe * 0.3), (x - 0.085, 0.0, end - courbe * 0.2), (x - 0.13, -0.105, end - courbe * 0.3), (x + 0.02, -0.022, end)])
    b.add('poisson', tail, ((0, 1, 2), (0, 2, 4), (4, 2, 3)), tail[:, :2], fin)
    k = np.interp(0.36, t, q)
    dos = np.array([(0.24, 0.105 * gras, k), (0.13, 0.175 * gras, k), (0.02, 0.150 * gras, k), (-0.04, 0.090 * gras, k)])
    b.add('poisson', dos, ((0, 1, 2), (0, 2, 3)), dos[:, :2], fin)
    for s in (-1, 1):
        o = np.array((0.24, -0.020, np.interp(0.26, t, q) + s * 0.054 * gras))
        q_ = np.array([o, o + (-0.10, -0.045, s * 0.020), o + (-0.085, 0.012, s * 0.016)])
        b.add('poisson', q_, ((0, 1, 2),), q_[:, :2], fin)
        rivet(b, (0.43, 0.018 * gras, np.interp(0.07, t, q) + s * 0.030 * gras), (0.15, 0.1, s), 0.013, 'glacis', (0.10, 0.10, 0.11), 0.5, 6)
    f = unit(sens)
    u = unit(np.asarray(haut, float) - f * np.dot(haut, f))
    return bag.merge(b, at, matrix=np.stack([f, u, np.cross(f, u)], 1), scale=long)


# --- Étoffes, peaux, paille --------------------------------------------------------------------------------------------

def drape(hauteur, xs, zs, n=(30, 22), pente=3.2, lissage=2, plis=0.006, rng=None, sol=0.0):
    """Une toile jetée sur des choses : hauteur(x, z) rend leur dessus ; pente : de combien elle retombe par mètre. Rend (nu, nv, 3), z décroissant."""
    from scipy import ndimage
    rng = rng or np.random.default_rng(3)
    x, z = np.linspace(*xs, n[0]), np.linspace(*zs[::-1], n[1])
    XX, ZZ = np.meshgrid(x, z, indexing='ij')
    H = np.maximum(hauteur(XX, ZZ), sol)
    dx, dz = abs(x[1] - x[0]), abs(z[1] - z[0])
    k = int(np.ceil((H.max() - H.min()) / pente / min(dx, dz))) + 1
    i, j = np.meshgrid(np.arange(-k, k + 1) * dx, np.arange(-k, k + 1) * dz, indexing='ij')
    H2 = ndimage.grey_dilation(H, structure=-np.hypot(i, j) * pente, mode='nearest')
    for _ in range(lissage):
        H2 = np.maximum(ndimage.gaussian_filter(H2, 0.9, mode='nearest'), H + 0.004)
    wave = sum(np.sin(XX * a + ZZ * b + c) for a, b, c in rng.uniform(-22, 22, (4, 3)))
    return np.stack([XX, np.maximum(H2 + plis * wave * 0.5, H + 0.003), ZZ], -1)


def toile(bag, P, mat='toile', tint=ECRU, rayures=None, dessous=True, ourlet=None):
    """Nappe de tissu (nu, nv, 3), vue des deux côtés ; rayures : teintes à tour de rôle par colonne."""
    if rayures is not None:
        sheet(bag, mat, P, 1.0, columns=[np.asarray(rayures[k % len(rayures)], float) for k in range(P.shape[0] - 1)])
    else:
        sheet(bag, mat, P, tint)
    if ourlet:
        r, mt, ct = ourlet
        edge = np.vstack([P[:, 0], P[-1, 1:], P[::-1, -1][1:], P[0, ::-1][1:]])
        tube(bag, mt, edge, r, 5, tint=ct, caps=False)
    return bag


def cartes(bag, mat, pieds, sens, larges, long, cellules, tint=1.0, rng=None, normale=None, jitter=0.15, chevauche=1.7):
    """Cartes à trous (poils, fétus) plantées le long d'une ligne : pieds (n, 3), sens où elles poussent, larges : direction de la ligne."""
    rng = rng or np.random.default_rng(1)
    pieds = np.asarray(pieds, float).reshape(-1, 3)
    m = len(pieds)
    sens, larges = np.broadcast_to(np.asarray(sens, float), (m, 3)), np.broadcast_to(np.asarray(larges, float), (m, 3))
    long = np.broadcast_to(np.asarray(long, float), (m,))
    c = np.asarray(tint, float)
    c = np.broadcast_to(c if c.ndim == 2 else teinte(c), (m, 3))
    for i in range(m):
        s = unit(sens[i] + rng.normal(0, jitter, 3))
        w = unit(larges[i]) * long[i] * 0.5 * chevauche * 0.55
        o = cellules[rng.integers(len(cellules))] / 4
        q = np.array((pieds[i] - w, pieds[i] + w, pieds[i] + w + s * long[i], pieds[i] - w + s * long[i]))
        uv = np.array(((o + 0.004, 1), (o + 0.246, 1), (o + 0.246, 0.02), (o + 0.004, 0.02)))
        n = np.cross(q[1] - q[0], q[3] - q[0]) if normale is None else np.asarray(normale[i] if np.ndim(normale) == 2 else normale, float)
        n = np.broadcast_to(unit(n), (4, 3))
        cc = c[i] * np.array((0.80, 0.80, 1.08, 1.08))[:, None] * rng.uniform(0.88, 1.12)
        for f in (((0, 1, 2), (0, 2, 3)), ((0, 2, 1), (0, 3, 2))):
            bag.add(mat, q, f, uv, np.clip(cc, 0, 1), n)
    return bag


def peau(bag, ligne, normales, large, tint=(0.62, 0.62, 0.66), dos=(0.34, 0.34, 0.38), rng=None, nu=11, nv=18, pattes=0.16, tombe=0.5, frange=0.055, epais=0.010, queue=True, strie=0.14):
    """Peau de bête jetée le long d'une ligne (l'échine), pattes et queue comprises. large : demi-largeur ; tombe : pente des flancs ; strie : ses rayures."""
    rng = rng or np.random.default_rng(12)
    L_ = spline(ligne, nv)
    N_ = unit(np.stack([np.interp(np.linspace(0, 1, nv), np.linspace(0, 1, len(normales)), np.asarray(normales, float)[:, i]) for i in range(3)], 1))
    d = unit(np.gradient(L_, axis=0))
    side = unit(np.cross(d, N_))
    t = np.linspace(0, 1, nv)
    bump = lambda c, w: np.exp(-((t - c) / w) ** 2)
    W = large * (0.62 + 0.30 * np.sin(np.pi * np.clip(t * 1.05, 0, 1)) - 0.40 * bump(0.0, 0.07) - 0.35 * bump(1.0, 0.06)) + pattes * (bump(0.22, 0.055) + 0.92 * bump(0.80, 0.055))
    u = np.linspace(-1, 1, nu)
    off = u[:, None] * W[None]
    drop = tombe * np.maximum(np.abs(off) - large * 0.45, 0) ** 1.25 * 1.6
    puff = epais * (1 - np.abs(u[:, None]) ** 4) + 0.003 * np.sin(off * 60 + t[None] * 20)
    P = L_[None] + off[..., None] * side[None] - drop[..., None] * N_[None] + puff[..., None] * N_[None]
    c = mix(tint, dos, (np.exp(-(u[:, None] / 0.30) ** 2) * (0.75 + 0.25 * np.sin(t * 9)[None]))[..., None])
    c = c * (0.90 + strie * np.sin(off * 34 + 3 * t[None]))[..., None]
    s = lengths(L_)
    uv = np.stack([np.broadcast_to(s[None], off.shape), off], -1) / 0.5
    e1, e2 = np.gradient(P, axis=0), np.gradient(P, axis=1)
    nn = unit(np.cross(e2, e1))
    if np.sum(nn * N_[None]) < 0:
        nn = -nn
    flip = np.dot(np.cross(P[nu // 2, 1] - P[nu // 2, 0], P[nu // 2 + 1, 0] - P[nu // 2, 0]), N_[0]) < 0
    grid(bag, 'fourrure', P, uv, np.clip(c, 0, 1), nn, flip)
    grid(bag, 'basane', P - nn * 0.004, uv, np.broadcast_to((0.52, 0.42, 0.32), P.shape), -nn, not flip)
    for k, sg in ((0, -1), (nu - 1, 1)):                                                             # le poil dépasse des bords
        i = np.arange(0, nv)
        cartes(bag, 'poils', P[k, i], side[i] * sg * 0.8 + d[i] * 0.55 - N_[i] * 0.25, d[i], frange, (0, 1, 2, 3), np.clip(c[k, i] * 1.05, 0, 1), rng, nn[k, i], 0.12, 2.3)
    for j, sg in ((0, -1), (nv - 1, 1)):
        i = np.arange(1, nu - 1)
        cartes(bag, 'poils', P[i, j], d[j] * sg - N_[j] * 0.2, side[j], frange, (0, 1, 2, 3), np.clip(c[i, j] * 1.05, 0, 1), rng, nn[i, j], 0.12, 2.0)
    if queue:
        q = L_[-1] + d[-1] * np.linspace(0, 0.30, 6)[:, None] - N_[-1] * (0.10 * np.linspace(0, 1, 6) ** 2)[:, None]
        tube(bag, 'fourrure', q, (0.018, 0.030, 0.034, 0.026, 0.004), 7, tint=np.asarray(dos) * 1.1, up=N_[-1])
        cartes(bag, 'poils', q[1:5], np.repeat((d[-1])[None], 4, 0) * 0.9 - N_[-1] * 0.1, side[-1], 0.07, (0, 1, 2, 3), np.asarray(dos) * 1.15, rng, N_[-1], 0.2, 2.4)
    return bag


def bouchon(bag, P, N_, rng, long=0.12, tint=1.0, mat='fetus', cellules=(0, 1), penche=0.45, bas=0.0):
    """Des brins qui sortent d'une surface de paille : P (n, 3), N_ (n, 3) ou une direction."""
    P = np.asarray(P, float).reshape(-1, 3)
    N_ = np.broadcast_to(np.asarray(N_, float), P.shape)
    w = np.cross(N_, rng.normal(size=P.shape))
    return cartes(bag, mat, P - unit(N_) * long * 0.12, N_ + rng.normal(0, penche, P.shape) - Y * bas, unit(w), long * rng.uniform(0.7, 1.2, len(P)), cellules, tint, rng, unit(N_ + 0.6 * Y))


def bordage(bag, mat, S, virures, teintes, rng, nt=16, epais=0.018, long=1.5, dedans=None, spread=0.08, f=(0.0, 1.0), t=(0.0, 1.0), cotes=(1, -1), bouts=True):
    """Coque à clins : S(t, f) rend le point du côté z > 0 (t de l'avant à l'arrière, f du plat-bord à la quille). Chaque virure recouvre
    celle du dessous. teintes : une par virure, de haut en bas ; dedans : la teinte de la face intérieure ; long : longueur des planches (m)."""
    T = np.linspace(*t, nt)
    bords = np.linspace(*f, virures + 1)

    def dehors(tt, ff):
        e = 1e-3
        a = S(np.clip(tt + e, 0, 1), ff) - S(np.clip(tt - e, 0, 1), ff)
        b = S(tt, np.clip(ff + e, 0, 1)) - S(tt, np.clip(ff - e, 0, 1))
        m = unit(np.cross(a, b))
        return m * np.where(m @ np.array((0.0, -0.35, 1.0)) < 0, -1, 1)[..., None]

    def pose(P, uv, c, N, s):
        P, N = P * (1, 1, s), N * (1, 1, s)
        i, j = P.shape[0] // 2, 0
        w = np.cross(P[min(i + 1, len(P) - 1), j] - P[i - 1, j], P[i, j + 1] - P[i, j])
        grid(bag, mat, P, uv, np.clip(c, 0, 1), N, np.dot(w, N[i, j]) > 0)

    for s in cotes:
        for k in range(virures):
            lo, hi = np.full(nt, bords[k]), np.full(nt, bords[k + 1])
            a, b = S(T, lo), S(T, hi)                                                       # a : le bord du haut, b : celui du bas, qui déborde
            na, nb = dehors(T, lo), dehors(T, hi)
            e = np.minimum(epais, np.linalg.norm(b - a, axis=1) * 0.30)[:, None]
            a, b2 = a + na * (0.002 if k else 0.0), b + nb * e
            m = (a + b2) / 2 + unit(na + nb) * np.linalg.norm(b - a, axis=1)[:, None] * 0.045
            cuts, L_ = [0], lengths(a)
            while cuts[-1] < nt - 1:
                want = L_[cuts[-1]] + long * rng.uniform(0.6, 1.3)
                n = int(np.searchsorted(L_, want))
                cuts.append(nt - 1 if n >= nt - 2 else max(n, cuts[-1] + 1))
            for i0, i1 in zip(cuts[:-1], cuts[1:]):
                q = np.arange(i0, i1 + 1)
                c = tints(rng, np.asarray(teintes[k], float), spread)
                o = (na[q] + nb[q]) * 0.5 * rng.uniform(-0.0015, 0.0015)
                P = np.stack([a[q] + o, m[q] + o, b2[q] + o], 1)
                N = np.stack([na[q], unit(na[q] + nb[q]), nb[q]], 1)
                ru, rv = rng.random(2)
                w = np.linalg.norm(b[q] - a[q], axis=1)
                uv = np.stack([np.repeat((L_[q] / TILE[mat][0] + ru)[:, None], 3, 1), np.stack([0 * w + rv, rv + w / 2 / TILE[mat][1], rv + w / TILE[mat][1]], 1)], -1)
                col = np.broadcast_to(c, P.shape) * np.array((0.80, 1.0, 1.06))[None, :, None]
                pose(P, uv, col, N, s)
                under = np.stack([b2[q] + o, b[q] - nb[q] * 0.004], 1)                             # la tranche du bas, à l'ombre
                pose(under, uv[:, :2] * (1, 0.15), np.broadcast_to(c * 0.55, under.shape), np.repeat(unit(b[q] - a[q])[:, None], 2, 1), s)
        if dedans is not None:
            ff = np.linspace(*f, 6)
            G, H = np.meshgrid(T, ff, indexing='ij')
            N = dehors(G.ravel(), H.ravel()).reshape(nt, 6, 3)
            P = S(G.ravel(), H.ravel()).reshape(nt, 6, 3) - N * 0.012
            uv = np.stack([np.repeat((lengths(P[:, 0]) / TILE[mat][0])[:, None], 6, 1), np.repeat((lengths(P[nt // 2]) / TILE[mat][1])[None], nt, 0)], -1)
            pose(P, uv, np.broadcast_to(teinte(dedans), P.shape), -N, s)
    return bag


# --- Frises, emblèmes, sculptures ------------------------------------------------------------------------------------------

def frise(bag, fam, nom, a, b, dessus, haut=0.10, tint=1.0, u0=0.0, retrait=0.0012, mat=None, part=(0.0, 1.0), renverse=False):
    """Bande sculptée posée sur une face : a et b, milieux de la bande, de gauche à droite pour qui la regarde. part : la partie de la bande gardée."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = unit(b - a)
    n = unit(np.asarray(dessus, float) - d * np.dot(dessus, d))
    if renverse:
        a, b, d = b, a, -d
    up = np.cross(n, d)
    L_ = np.linalg.norm(b - a)
    m = max(1, int(math.ceil(L_ / 0.35)))
    s = np.linspace(0, L_, m + 1)
    P = np.stack([a + d * s[:, None] + up * haut / 2, a + d * s[:, None] - up * haut / 2], 1) + n * retrait
    return frise_sur(bag, fam, nom, P, tint, u0, mat, part, n)


def frise_sur(bag, fam, nom, P, tint=1.0, u0=0.0, mat=None, part=(0.0, 1.0), normale=None):
    """La même bande sur une surface (nu, nv, 3), de gauche à droite puis du haut vers le bas."""
    P = np.asarray(P, float)
    row = V.FRISES[fam].index(nom)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, P.shape[1] // 2], axis=0), axis=1))])
    v = (row + 0.012 + 0.976 * (part[0] + (part[1] - part[0]) * np.linspace(0, 1, P.shape[1]))) / 8
    uv = np.stack(np.meshgrid(s / 0.96 + u0, v, indexing='ij'), -1)
    if normale is None:
        n = unit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)))
    else:
        n = np.broadcast_to(unit(normale), P.shape)
    c = np.broadcast_to(teinte(tint), P.shape)
    return grid(bag, mat or 'frise%d' % fam, P, uv, c, n)


def signe(bag, fam, nom, at, normal, haut, up=Y, tint=DORE, retrait=0.003):
    """Emblème peint, à plat."""
    m = face(normal, up)
    q = np.array(((-0.5, -0.5, 0), (0.5, -0.5, 0), (0.5, 0.5, 0), (-0.5, 0.5, 0))) * haut
    i, j = divmod(V.SIGNES[fam].index(nom), 2)
    uv = np.array(((j, i + 1), (j + 1, i + 1), (j + 1, i), (j, i)), float) / 2
    return bag.add('signe%d' % fam, q @ m.T + np.asarray(at, float) + unit(normal) * retrait, ((0, 1, 2), (0, 2, 3)), uv, teinte(tint), np.broadcast_to(unit(normal), (4, 3)))


def signe_sur(bag, fam, nom, P, tint=1.0):
    """Emblème sur une surface courbe (nu, nv, 3), de gauche à droite puis du haut vers le bas."""
    P = np.asarray(P, float)
    i, j = divmod(V.SIGNES[fam].index(nom), 2)
    u, v = np.linspace(j / 2, (j + 1) / 2, P.shape[0]), np.linspace(i / 2, (i + 1) / 2, P.shape[1])
    n = unit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)))
    return grid(bag, 'signe%d' % fam, P, np.stack(np.meshgrid(u, v, indexing='ij'), -1), np.broadcast_to(teinte(tint), P.shape), n)


def sculpture(bag, nom, mat, at, avant=X, haut=Y, long=0.14, tint=FUME, triangles=900, miroir=False, taille=None, grain=1.0, creux=0.0, debout=False):
    """Une tête ou une bête de sculptures.py ; long : sa longueur le long de « avant » (ou taille : le nombre de fois sa taille de réserve) ; at : la nuque (ou les pattes).
    creux : clarté minimale des creux (les lames minces sortent trop noires) ; grain : finesse du veinage ; debout : le fil du bois monte, comme dans un poteau."""
    v, t, n, c = sculptures.prendre(nom, triangles)
    c = np.maximum(c, creux)
    size = taille or (long / (v[:, 0].max() - v[:, 0].min()) if nom != 'queue' else long / v[:, 1].max())
    f = unit(avant)
    u = unit(np.asarray(haut, float) - f * np.dot(haut, f))
    m = np.stack([f, u, np.cross(f, u)], 1)
    b = Bag()
    g = t.ravel()
    p, nn = v[g] * size, n[g]
    big = np.abs(nn)
    ax = big.argmax(1)
    uv = np.where((ax == 0)[:, None], p[:, (1, 2) if debout else (2, 1)], np.where((ax == 1)[:, None], p[:, (0, 2)], p[:, (1, 0) if debout else (0, 1)])) * grain / np.asarray(TILE[mat]) + 0.21
    b.add(mat, p, np.arange(len(p)).reshape(-1, 3), uv, np.clip(teinte(tint) * c[g][:, None], 0, 1), nn)
    return bag.merge(b, at, matrix=m @ (np.diag((1.0, 1, -1)) if miroir else np.eye(3)))


def yeux(bag, at, avant, haut, long, tint=(1.0, 0.62, 0.18), mat='lisse', f=0.0116, s=0.0150, h=0.0080, r=0.0040):
    """Deux clous de cuivre pour les yeux d'une tête de dragon posée par sculpture()."""
    k = long / 0.123
    F_ = unit(avant)
    U_ = unit(np.asarray(haut, float) - F_ * np.dot(haut, F_))
    S_ = np.cross(F_, U_)
    for w in (-1, 1):
        rivet(bag, np.asarray(at, float) + k * (F_ * f + S_ * w * s + U_ * h), S_ * w, r * k, mat, tint, 0.8, 7)
    return bag


# --- L'objet ----------------------------------------------------------------------------------------------------------

class Objet(Studio):
    """Un élément proposé : des parties nommées (la caisse, le couvercle…), leurs lumières, leur feu."""
    jeu = False                                                                                 # vrai : bâti pour le jeu, dont le sol est plat (pas de marches qu'on traverserait)

    def __init__(self, nom, graine=1):
        super().__init__(nom)
        self.rng = np.random.default_rng(graine)
        self.arret = {}                                                                         # ce qu'un script veut dire à photo.gd
        self.separees = False                                                                   # des parties posées loin l'une de l'autre : chacune son ombrage, à sa taille
        self.finesse = 130                                                                      # l'ombrage : combien de petits cubes sur la plus grande longueur
        self.pose = True                                                                        # posé sur le pré, il y fait son ombre ; faux quand il apporte son propre sol

    def partie(self, nom='corps'):
        return self.objects.setdefault(nom, Bag())

    def salir(self, haut=0.22, fort=0.45, boue=(0.62, 0.52, 0.42)):
        """La boue du chemin : le bas de l'objet s'assombrit et brunit."""
        for bag in self.objects.values():
            for mat, parts in bag.mats.items():
                if mat in ('verre', 'lueur'):
                    continue
                for v, f, uv, c, n in parts:
                    k = np.clip(1 - v[:, 1] / haut, 0, 1)[:, None] ** 1.5 * fort
                    c[:] = c * (1 - k) + c * np.asarray(boue) * k * 0.85
        return self

    def boite(self):
        v = np.concatenate([p[0] for bag in self.objects.values() for parts in bag.mats.values() for p in parts])
        return v.min(0), v.max(0)

    def ombre(self, path, marge=0.8, pas=0.02):
        """L'ombre que l'objet fait au sol par un ciel couvert : nette sous ce qui touche, large et pâle sous ce qui est haut."""
        from PIL import Image
        from scipy import ndimage
        lo, hi = self.boite()
        x0, z0 = lo[0] - marge, lo[2] - marge
        nx, nz = int((hi[0] + marge - x0) / pas), int((hi[2] + marge - z0) / pas)
        rng = np.random.default_rng(3)
        light = np.ones((nz, nx))
        P = []
        for bag in self.objects.values():
            for mat, parts in bag.mats.items():
                if mat in Ch.AIRY:
                    continue
                for v, f, *_ in parts:
                    if v[:, 1].max() < 0.03:                                                        # une feuille à plat sur le sol n'y fait pas d'ombre
                        continue
                    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
                    k = np.clip(np.ceil(np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2 / (0.35 * pas * pas)), 1, 6000).astype(int)
                    who = np.repeat(np.arange(len(f)), k)
                    r1, r2 = np.sqrt(rng.random(len(who))), rng.random(len(who))
                    P.append(a[who] * (1 - r1)[:, None] + b[who] * (r1 * (1 - r2))[:, None] + c[who] * (r1 * r2)[:, None])
        P = np.concatenate(P)
        ix, iz = np.clip(((P[:, 0] - x0) / pas).astype(int), 0, nx - 1), np.clip(((P[:, 2] - z0) / pas).astype(int), 0, nz - 1)
        for y0, y1, flou, fort in ((-1, 0.06, 0.018, 0.55), (-1, 0.22, 0.07, 0.50), (0.10, 0.60, 0.17, 0.42), (0.40, 1.40, 0.34, 0.30), (1.2, 4.0, 0.60, 0.14)):
            here = (P[:, 1] >= y0) & (P[:, 1] < y1)
            m = np.zeros((nz, nx))
            m[iz[here], ix[here]] = 1
            m = ndimage.binary_closing(m, iterations=2) if here.any() else m
            light *= 1 - fort * np.clip(ndimage.gaussian_filter(m.astype(float), flou / pas), 0, 1)
        a = (np.clip(1 - light, 0, 1) * 255).astype('uint8')
        Image.merge('RGBA', [Image.new('L', (nx, nz), 255)] * 3 + [Image.fromarray(a)]).save(path)
        return [os.path.abspath(path), x0, x0 + nx * pas, z0, z0 + nz * pas]

    def finir(self, dossier, brouillon=False, cube=0.045, force=0.80, au_moins=0.22):
        lo, hi = self.boite()
        gros = lambda size: max(cube, float(size.max()) / self.finesse) * (1.8 if brouillon else 1.0)
        if self.separees:
            for nom, bag in self.objects.items():
                v = np.concatenate([q[0] for parts in bag.mats.values() for q in parts])
                self.shade(cell=gros(np.ptp(v, axis=0)), strength=force, least=au_moins, only=[nom])
        else:
            self.shade(cell=gros(hi - lo), strength=force, least=au_moins)
        os.makedirs(dossier, exist_ok=True)
        plus = dict(boite=[[round(float(x), 3) for x in lo], [round(float(x), 3) for x in hi]], triangles=sum(b.triangles() for b in self.objects.values()))
        if self.pose:
            plus['ombre'] = self.ombre(os.path.join(dossier, self.name + '_ombre.png'))
        plus['de'] = {sorte: [''] * len(getattr(self, sorte)) + [nom for nom, bag in self.objects.items() for _ in getattr(bag, sorte)] for sorte in ('lights', 'halos', 'pools', 'flames')}      # la partie de chaque lumière : taire l'une éteint l'autre
        fumees = [('', q) for q in self.smokes] + [(nom, q) for nom, bag in self.objects.items() for q in bag.smokes]
        plus['de']['smokes'] = [q[0] for k, q in enumerate(fumees) if k % 3 != 1 or q[1][3] > 1.5]                       # le tri de chantier.py write()
        return self.write(dossier, IMAGES, {}, {**plus, **self.arret})


def sortir(CHOIX, argv):
    """python eNN_nom.py <dossier> [choix,…] [brouillon]"""
    dossier = os.path.abspath(argv[1])
    voulus = [int(k) for k in argv[2].split(',')] if len(argv) > 2 and argv[2][0].isdigit() else sorted(CHOIX['choix'])
    os.makedirs(dossier, exist_ok=True)
    for k in voulus:
        t0 = time.time()
        e = Objet('%s-%d' % (CHOIX['numero'], k), CHOIX['numero'] * 10 + k)
        CHOIX['choix'][k]['fait'](e)
        lo, hi = e.boite()
        size = CHOIX.get('boite')
        e.finir(dossier, 'brouillon' in argv)
        print('=== %s-%d %.1f s | x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f%s' % (CHOIX['numero'], k, time.time() - t0, lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], ' | boîte %s' % (size,) if size else ''))
        manque = [m for b in e.objects.values() for m in b.mats if not os.path.exists(os.path.join(IMAGES, m + '_a.png'))]
        if manque:
            V.make(IMAGES, sorted(set(manque)))
