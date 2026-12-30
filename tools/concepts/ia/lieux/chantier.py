"""Atelier de construction des lieux : planches, pierres, toits, cordages, puis le lieu entier.

Tout est en mètres, y vers le haut. Un Bag (sac) range les triangles par matière (matieres.py) ; un Place
(lieu) connaît le vrai terrain de l'île (releve.gd), y pose les sacs, calcule l'ombre des recoins et écrit
la pièce .glb et le plan que lieux.gd photographie. Aucun hasard global : chaque pièce reçoit son tirage.
"""
import gzip
import json
import math
import os
import struct

import numpy as np
from scipy import ndimage
from scipy.spatial import Voronoi

from matieres import PAINTS, TILE, step

UP = np.array((0.0, 1.0, 0.0))
SPARSE = {}                                                                                          # feuillages découpés : la part pleine de la carte
AIRY = {'filet', 'herbe', 'lueur'}                                                               # trop légères pour faire de l'ombre dans les recoins
SOFT = dict(herbe=0.2, neige=0.35, glace=0.5, givre=0.5, cristal=0.3)                              # matières claires : l'ombre des recoins y pèse moins


# --- Petits calculs ----------------------------------------------------------------------------------

def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def mix(a, b, t):
    return np.asarray(a, float) + (np.asarray(b, float) - np.asarray(a, float)) * t


def turn(yaw=0.0, pitch=0.0, roll=0.0):
    """Rotation en degrés : cap autour de y (z va vers x), puis tangage autour de x, puis roulis autour de z."""
    a, b, c = np.radians((yaw, pitch, roll))
    ry = np.array(((np.cos(a), 0, np.sin(a)), (0, 1, 0), (-np.sin(a), 0, np.cos(a))))
    rx = np.array(((1, 0, 0), (0, np.cos(b), -np.sin(b)), (0, np.sin(b), np.cos(b))))
    rz = np.array(((np.cos(c), -np.sin(c), 0), (np.sin(c), np.cos(c), 0), (0, 0, 1)))
    return ry @ rx @ rz


def spline(points, n=24):
    """Courbe lisse (Catmull-Rom) qui passe par les points."""
    p = np.asarray(points, float)
    if len(p) < 3:
        return p[0] + (p[-1] - p[0]) * np.linspace(0, 1, n)[:, None]
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    t = np.linspace(0, len(p) - 1 - 1e-6, n)
    i = t.astype(int)
    f = (t - i)[:, None]
    a, b, c, d = q[i], q[i + 1], q[i + 2], q[i + 3]
    return 0.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3)


def along(values, n):
    """Étale quelques valeurs sur n points."""
    v = np.asarray(values, float)
    if v.ndim == 0:
        return np.full(n, float(v))
    return np.interp(np.linspace(0, len(v) - 1, n), np.arange(len(v)), v)


def lengths(p):
    return np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])


def wobble(p, amp, scale, seed=0):
    """Léger gauchissement : rien n'est tout à fait droit dans un village."""
    rng = np.random.default_rng(seed)
    p = np.asarray(p, float)
    out = p.copy()
    for k in range(3):
        for _ in range(3):
            w = unit(rng.normal(size=3)) * 2 * np.pi / (scale * rng.uniform(0.7, 1.6))
            out[..., k] += amp / 3 * np.sin(p @ w + rng.uniform(0, 6.3))
    return out


def tints(rng, base, spread=0.08, hue=0.03, n=None):
    """Teintes voisines d'une teinte : chaque planche, chaque pierre a la sienne."""
    shape = (n,) if n else ()
    k = rng.normal(1, spread, shape + (1,)) + rng.normal(0, hue, shape + (3,))
    return np.clip(np.asarray(base, float) * np.clip(k, 0.55, 1.4), 0, 1.0)


# --- Le sac de triangles ---------------------------------------------------------------------------------

class Bag:
    def __init__(self):
        self.mats = {}
        self.lights, self.halos, self.pools, self.flames, self.smokes = [], [], [], [], []

    def add(self, mat, v, f, uv, tint=1.0, normals=None, smooth=False):
        v, uv = np.asarray(v, float).reshape(-1, 3), np.asarray(uv, float).reshape(-1, 2)
        f = np.asarray(f, int).reshape(-1, 3)
        c = np.asarray(tint, float)
        c = np.broadcast_to(c[:, None] if c.ndim == 1 and len(c) == len(v) and len(c) != 3 else c, (len(v), 3))
        if normals is None:
            face = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
            if smooth:
                normals = np.zeros_like(v)
                for k in range(3):
                    np.add.at(normals, f[:, k], face)
                normals = unit(normals)
            else:
                g = f.ravel()
                v, uv, c = v[g], uv[g], c[g]
                normals = np.repeat(unit(face), 3, axis=0)
                f = np.arange(len(v)).reshape(-1, 3)
        self.mats.setdefault(mat, []).append((v, f, uv, c.copy(), np.asarray(normals, float)))
        return self

    def boxed(self, mat, v, f, tint=1.0, soft=0.0, rng=None):
        """Triangles sans coordonnées : l'image est plaquée selon la face la plus proche. soft : arrondi (0 à 1)."""
        v, f = np.asarray(v, float), np.asarray(f, int).reshape(-1, 3)
        c = np.asarray(tint, float)
        c = np.broadcast_to(c[:, None] if c.ndim == 1 and len(c) == len(v) and len(c) != 3 else c, (len(v), 3))
        face = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
        n = np.repeat(unit(face), 3, axis=0)
        if soft > 0:
            s = np.zeros_like(v)
            for k in range(3):
                np.add.at(s, f[:, k], face)
            n = unit(n * (1 - soft) + unit(s)[f.ravel()] * soft)
        g = f.ravel()
        p = v[g]
        axis = np.repeat(np.abs(face).argmax(1), 3)
        sign = np.sign(np.repeat(face[np.arange(len(face)), np.abs(face).argmax(1)], 3))
        off = rng.random(2) if rng is not None else np.zeros(2)
        a = np.where(axis == 0, -p[:, 2] * sign, np.where(axis == 1, p[:, 0], p[:, 0] * sign))
        b = np.where(axis == 1, p[:, 2] * sign, -p[:, 1])
        uv = np.stack([a / TILE[mat][0] + off[0], b / TILE[mat][1] + off[1]], 1)
        return self.add(mat, p, np.arange(len(p)).reshape(-1, 3), uv, c[g], n)

    def merge(self, other, at=(0, 0, 0), yaw=0.0, pitch=0.0, roll=0.0, scale=1.0, matrix=None):
        """Ajoute une copie d'un autre sac, tournée, agrandie, puis posée."""
        m = (turn(yaw, pitch, roll) if matrix is None else np.asarray(matrix, float)) @ np.diag(np.broadcast_to(np.asarray(scale, float), 3))
        inv = np.linalg.inv(m).T
        flip = np.linalg.det(m) < 0
        at = np.asarray(at, float)
        for mat, parts in other.mats.items():
            for v, f, uv, c, n in parts:
                self.mats.setdefault(mat, []).append((v @ m.T + at, f[:, ::-1] if flip else f, uv, c.copy(), unit(n @ inv.T)))
        size = abs(np.linalg.det(m)) ** (1 / 3)
        for name in ('lights', 'halos', 'pools', 'flames', 'smokes'):
            for item in getattr(other, name):
                p = m @ np.asarray(item[:3], float) + at
                rest = list(item[3:])
                if name in ('flames', 'smokes'):
                    rest[0] *= size
                getattr(self, name).append([*p, *rest])
        return self

    def mirrored(self):
        return Bag().merge(self, matrix=np.diag((-1.0, 1, 1)))

    def bend(self, fn):
        """Déplace tous les points (fn) ; les normales suivent, par différences."""
        for mat, parts in self.mats.items():
            out = []
            for v, f, uv, c, n in parts:
                e = 0.01
                a = unit(np.cross(n, np.where(np.abs(n[:, 1:2]) < 0.9, UP, (1.0, 0, 0))))
                b = np.cross(n, a)
                p = fn(v)
                m = np.cross(fn(v + a * e) - p, fn(v + b * e) - p)
                m = unit(m) * np.sign(np.sum(np.cross(a, b) * n, 1))[:, None]
                out.append((p, f, uv, c, m))
            self.mats[mat] = out
        return self

    def tint(self, k):
        for parts in self.mats.values():
            for part in parts:
                part[3][:] = np.clip(part[3] * np.asarray(k, float), 0, 1)
        return self

    def triangles(self):
        return sum(len(p[1]) for parts in self.mats.values() for p in parts)


# --- Le bois -----------------------------------------------------------------------------------------------

def plank(bag, mat, a, b, wide, thick, front, tint=1.0, bevel=0.008, rng=None, ends=((0, 0), (0, 0)), seg=1, bow=0.0,
          back=False, caps=True, sides=True):
    """Planche de a à b (milieu de sa face avant) ; front : où elle regarde ; ends : coupes en biais (gauche, droite) aux deux bouts."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    L = np.linalg.norm(d)
    d = d / max(L, 1e-9)
    n = unit(np.asarray(front, float) - d * np.dot(front, d))
    w = np.cross(d, n)
    h, c = wide / 2, min(bevel, wide * 0.3)
    sect = np.array(((-h, -thick), (-h, -c), (-h + c, 0), (h - c, 0), (h, -c), (h, -thick)))
    t = np.linspace(0, 1, seg + 1)
    ru, rv = (rng.random(2) if rng is not None else (0.0, 0.0))
    side = (sect[:, 0] + h) / wide
    first = np.interp(side, (0, 1), ends[0])
    last = np.interp(side, (0, 1), ends[1])
    s = (first[None] * (1 - t[:, None]) + (L + last)[None] * t[:, None])                  # position le long, par point
    p = a + s[..., None] * d + sect[None, :, 0, None] * w + sect[None, :, 1, None] * n
    if bow:
        p = p + (bow * 4 * t * (1 - t))[:, None, None] * n
    peri = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(sect, axis=0), axis=1))])
    base = np.clip(np.asarray(tint, float) * np.ones(3), 0, 1)
    rows = [(1, 2, 0.95), (2, 3, 1.0), (3, 4, 0.95)] + ([(0, 1, 0.78), (4, 5, 0.78)] if sides else []) + ([(5, 0, 0.8)] if back else [])
    V, F, UV, C = [], [], [], []
    k = 0
    for i, j, shade in rows:
        q = np.stack([p[:, i], p[:, j]], 1).reshape(-1, 3)
        u = np.stack([s[:, i], s[:, j]], 1).reshape(-1) / TILE[mat][0] + ru
        v = np.tile((peri[i], peri[j] if j else peri[i] + wide), seg + 1) / TILE[mat][1] + rv
        for r in range(seg):
            o = k + 2 * r
            F += [(o, o + 1, o + 2), (o + 1, o + 3, o + 2)]
        V.append(q), UV.append(np.stack([u, v], 1)), C.append(np.tile(base * shade, (len(q), 1)))
        k += len(q)
    if caps:
        for r, order in ((0, (5, 4, 3, 2, 1, 0)), (seg, (0, 1, 2, 3, 4, 5))):
            q = p[r][list(order)]
            V.append(q)
            UV.append(np.stack([sect[list(order), 1] / TILE[mat][0] + ru, sect[list(order), 0] / TILE[mat][1] + rv], 1))
            C.append(np.tile(base * 0.72, (6, 1)))
            F += [(k, k + m, k + m + 1) for m in range(1, 5)]
            k += 6
    return bag.add(mat, np.vstack(V), F, np.vstack(UV), np.vstack(C))


def beam(bag, mat, a, b, wide, tall, up=UP, tint=1.0, bevel=0.015, rng=None, seg=1, bow=0.0):
    """Poutre équarrie de a à b, arêtes adoucies : deux planches dos à dos en un seul morceau."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    L = np.linalg.norm(d)
    d = d / max(L, 1e-9)
    up = np.asarray(up, float)
    if abs(np.dot(unit(up), d)) > 0.98:
        up = np.array((0.0, 0, 1)) if abs(d[2]) < 0.9 else np.array((1.0, 0, 0))
    n = unit(up - d * np.dot(up, d))
    w = np.cross(d, n)
    x, y, c = wide / 2, tall / 2, min(bevel, 0.3 * min(wide, tall))
    sect = np.array(((-x, -y + c), (-x, y - c), (-x + c, y), (x - c, y), (x, y - c), (x, -y + c), (x - c, -y), (-x + c, -y)))
    return sweep(bag, mat, a + d * (np.linspace(0, L, seg + 1))[:, None] + (bow * 4 * np.linspace(0, 1, seg + 1) * (1 - np.linspace(0, 1, seg + 1)))[:, None] * n,
                 sect, n, tint, rng, flat=True)


def sweep(bag, mat, path, sect, up=None, tint=1.0, rng=None, flat=False, scale=None, caps=True, twist=None, uvs=None, along_u=0.0):
    """Section (points d'un contour, sens horaire vu de l'arrivée) promenée le long d'un chemin."""
    path, sect = np.asarray(path, float), np.asarray(sect, float)
    m, k = len(path), len(sect)
    d = unit(np.gradient(path, axis=0))
    up = np.asarray(UP if up is None else up, float)
    if up.ndim == 1:
        if abs(np.dot(unit(up), d[0])) > 0.98:
            up = np.array((0.0, 0, 1)) if abs(d[0][2]) < 0.9 else np.array((1.0, 0, 0))
        n = np.zeros_like(path)
        n[0] = unit(up - d[0] * np.dot(up, d[0]))
        for i in range(1, m):                                                    # transport : pas de torsion
            n[i] = unit(n[i - 1] - d[i] * np.dot(n[i - 1], d[i]))
    else:
        n = unit(up - d * np.sum(up * d, 1, keepdims=True))
    w = np.cross(d, n)
    size = np.ones((m, 2)) if scale is None else np.broadcast_to(np.asarray(scale, float).reshape(m, -1), (m, 2))
    x, y = sect[None, :, 0] * size[:, :1], sect[None, :, 1] * size[:, 1:]
    if twist is not None:
        a = np.asarray(twist, float)[:, None]
        x, y = x * np.cos(a) - y * np.sin(a), x * np.sin(a) + y * np.cos(a)
    p = path[:, None] + x[..., None] * w[:, None] + y[..., None] * n[:, None]
    ring = np.vstack([sect, sect[:1]])
    peri = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(ring, axis=0), axis=1))])
    s = lengths(path)
    ru, rv = (rng.random(2) if rng is not None else (0.0, 0.0))
    if uvs is None:
        U = np.repeat((s / TILE[mat][0] + ru + along_u)[:, None], k + 1, 1)
        V = np.repeat((peri / TILE[mat][1] + rv)[None], m, 0)
    else:
        U = np.repeat((s / uvs[0] + ru)[:, None], k + 1, 1)
        V = np.repeat((peri / peri[-1] * uvs[1])[None], m, 0)
    q = np.concatenate([p, p[:, :1]], 1)
    c = np.asarray(tint, float)
    c = np.broadcast_to(c[:, None] if c.ndim == 2 else (c[:, None, None] if c.ndim == 1 and len(c) == m and m != 3 else c), (m, k + 1, 3))
    i, j = np.meshgrid(np.arange(m - 1), np.arange(k), indexing='ij')
    o = (i * (k + 1) + j).ravel()
    f = np.concatenate([np.stack([o, o + 1, o + k + 1], 1), np.stack([o + 1, o + k + 2, o + k + 1], 1)])
    v = q.reshape(-1, 3)
    uv = np.stack([U, V], -1).reshape(-1, 2)
    if flat:
        bag.add(mat, v, f, uv, c.reshape(-1, 3))
    else:
        nn = np.zeros((m, k, 3))
        e1 = np.roll(p, -1, 1) - np.roll(p, 1, 1)
        e2 = np.gradient(p, axis=0)
        nn = unit(np.cross(e1, e2))
        nn = np.concatenate([nn, nn[:, :1]], 1).reshape(-1, 3)
        bag.add(mat, v, f, uv, c.reshape(-1, 3), nn)
    if caps:
        for r, order in ((0, np.arange(k)[::-1]), (m - 1, np.arange(k))):
            pts = p[r][order]
            if np.linalg.norm(pts - pts.mean(0), axis=1).max() < 0.004:
                continue
            uvc = np.stack([x[r][order] / TILE[mat][0], y[r][order] / TILE[mat][1]], 1) + (ru, rv)
            bag.add(mat, pts, [(0, t, t + 1) for t in range(1, k - 1)], uvc, np.broadcast_to(c[r, 0] * 0.82, (k, 3)))
    return bag


def round_section(k, flat=1.0):
    a = -np.linspace(0, 2 * np.pi, k, endpoint=False)
    return np.stack([np.cos(a), np.sin(a) * flat], 1)


def tube(bag, mat, points, radii, sides=8, n=0, flat=1.0, up=None, tint=1.0, rng=None, caps=True, bump=0.0, seed=0, facets=False):
    """Tige ronde le long d'une courbe ; radii : quelques rayons étalés ; bump : irrégularités (part du rayon)."""
    p = spline(points, n) if n else np.asarray(points, float)
    r = along(radii, len(p))
    if bump:
        r = r * (1 + bump * np.interp(lengths(p), np.linspace(0, lengths(p)[-1], len(p)), np.random.default_rng(seed).uniform(-1, 1, len(p))))
    big = max(r.max(), 1e-6)
    sect = round_section(sides, flat) * big
    return sweep(bag, mat, p, sect, up, tint, rng, scale=np.stack([r, r], 1) / big, caps=caps, flat=facets)


def rope(bag, a, b, sag=0.0, r=0.018, n=0, sides=5, tint=1.0):
    """Cordage entre deux points, avec du mou (mètres au milieu)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    n = n or (2 if sag == 0 else max(5, min(16, int(np.linalg.norm(b - a) * 1.5) + 3)))
    t = np.linspace(0, 1, n)
    p = a + (b - a) * t[:, None] - UP * (sag * 4 * t * (1 - t))[:, None]
    return cord(bag, p, r, sides, tint)


def cord(bag, p, r=0.018, sides=5, tint=1.0):
    big = max(1, round(r / 0.018))
    return sweep(bag, 'corde', p, round_section(sides) * r, None, tint, uvs=(0.16 * big, 1), caps=True)


def lashing(bag, at, axis, r, turns=5, width=0.12, thick=0.014, tint=0.9):
    """Tours de corde serrés autour d'un poteau (un seul manchon rayé : peu de triangles)."""
    at, axis = np.asarray(at, float), unit(axis)
    p = at + axis * (np.linspace(-0.5, 0.5, 2) * width)[:, None]
    side = np.cross(axis, UP if abs(axis[1]) < 0.9 else (1.0, 0, 0))
    return sweep(bag, 'corde', p, round_section(8) * (r + thick), unit(side), tint, uvs=(0.05 * 3, 6), caps=True)


# --- Surfaces ----------------------------------------------------------------------------------------------

def sheet(bag, mat, P, tint=1.0, uv=None, columns=None, normals=None):
    """Nappe (nu, nv, 3), u à droite et v vers le bas vue de face ; columns : une teinte par colonne (rayures)."""
    P = np.asarray(P, float)
    nu, nv = P.shape[:2]
    e1, e2 = np.gradient(P, axis=0), np.gradient(P, axis=1)
    N = unit(np.cross(e2, e1)) if normals is None else np.asarray(normals, float)
    if uv is None:
        su = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1))]) / TILE[mat][0]
        sv = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2).mean(0))]) / TILE[mat][1]
        uv = np.stack(np.meshgrid(su, sv, indexing='ij'), -1)
    c = np.asarray(tint, float)
    c = np.broadcast_to(c[..., None] if c.ndim == 2 else c, (nu, nv, 3))
    if columns is not None:
        for k in range(nu - 1):
            idx = np.array([k, k + 1])
            grid(bag, mat, P[idx], uv[idx], c[idx] * np.asarray(columns[k], float), N[idx])
        return bag
    return grid(bag, mat, P, uv, c, N)


def grid(bag, mat, P, uv, c, N, flip=False):
    nu, nv = P.shape[:2]
    i, j = np.meshgrid(np.arange(nu - 1), np.arange(nv - 1), indexing='ij')
    o = (i * nv + j).ravel()
    f = np.concatenate([np.stack([o, o + 1, o + nv], 1), np.stack([o + 1, o + nv + 1, o + nv], 1)])
    return bag.add(mat, P.reshape(-1, 3), f[:, ::-1] if flip else f, uv.reshape(-1, 2), np.asarray(c, float).reshape(-1, 3), N.reshape(-1, 3))


def quad(bag, mat, a, b, c, d, tint=1.0, uv=None, two=False):
    """Quatre coins dans le sens inverse des aiguilles, vus de face (a en bas à gauche)."""
    p = np.array((a, b, c, d), float)
    if uv is None:
        w, h = np.linalg.norm(p[1] - p[0]) / TILE[mat][0], np.linalg.norm(p[3] - p[0]) / TILE[mat][1]
        uv = ((0, h), (w, h), (w, 0), (0, 0))
    bag.add(mat, p, ((0, 1, 2), (0, 2, 3)), uv, tint)
    if two:
        bag.add(mat, p, ((0, 2, 1), (0, 3, 2)), uv, tint)
    return bag


def lathe(bag, mat, profile, sides=14, at=(0, 0, 0), tint=1.0, facets=False, rng=None, per=None):
    """Tour de potier : profil [(rayon, hauteur)] de bas en haut. per : une teinte par pan (douves d'un tonneau)."""
    prof = np.asarray(profile, float)
    a = np.linspace(0, 2 * np.pi, sides + 1)
    P = np.stack([prof[:, 0][None] * np.sin(a)[:, None], np.repeat(prof[:, 1][None], sides + 1, 0), prof[:, 0][None] * np.cos(a)[:, None]], -1) + np.asarray(at, float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))])
    ru, rv = rng.random(2) if rng is not None else (0, 0)
    big = prof[:, 0].max()
    V = np.repeat((a * big / TILE[mat][1])[:, None], len(prof), 1) + rv
    U = np.repeat((s / TILE[mat][0])[None], sides + 1, 0) + ru
    uv = np.stack([U, V], -1)
    P, uv = P[:, ::-1], uv[:, ::-1]
    if per is not None or facets:
        for k in range(sides):
            idx = np.array([k, k + 1])
            q = P[idx]
            n = unit(np.cross(np.gradient(q, axis=1), np.gradient(q, axis=0)))
            grid(bag, mat, q, uv[idx], np.broadcast_to(np.asarray(per[k] if per is not None else tint, float), (2, len(prof), 3)), n)
        return bag
    e1 = np.stack([np.cos(a), 0 * a, -np.sin(a)], 1)[:, None]
    e2 = np.gradient(P, axis=1)
    n = unit(np.cross(e2, np.broadcast_to(e1, P.shape)))
    c = np.broadcast_to(np.asarray(tint, float), P.shape)
    return grid(bag, mat, P, uv, c, n)


# --- La pierre ---------------------------------------------------------------------------------------------

def _block_template():
    corners = np.array([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float)
    who, axis = np.repeat(np.arange(8), 3), np.tile(np.arange(3), 8)
    faces = []
    index = lambda c, a: c * 3 + a
    find = lambda s: int(np.where((corners == np.asarray(s)).all(1))[0][0])
    for a in range(3):
        b, c = (a + 1) % 3, (a + 2) % 3
        for s in (-1, 1):
            ring = []
            for sb, sc in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                v = [0, 0, 0]
                v[a], v[b], v[c] = s, sb, sc
                ring.append(index(find(v), a))
            faces += [(ring[0], ring[1], ring[2]), (ring[0], ring[2], ring[3])]
        for sb in (-1, 1):                                                       # arêtes le long de l'axe a
            for sc in (-1, 1):
                v0, v1 = [0, 0, 0], [0, 0, 0]
                v0[a], v0[b], v0[c] = -1, sb, sc
                v1[a], v1[b], v1[c] = 1, sb, sc
                p, q = find(v0), find(v1)
                faces += [(index(p, b), index(q, b), index(q, c)), (index(p, b), index(q, c), index(p, c))]
    for c in range(8):
        faces.append((index(c, 0), index(c, 1), index(c, 2)))
    faces = np.array(faces)
    test = corners[who] * np.where(axis[:, None] == np.arange(3)[None], 1.0, 0.7)
    n = np.cross(test[faces[:, 1]] - test[faces[:, 0]], test[faces[:, 2]] - test[faces[:, 0]])
    wrong = np.sum(n * test[faces].mean(1), 1) < 0
    faces[wrong] = faces[wrong][:, ::-1]
    return corners, who, axis, faces


_CORNERS, _WHO, _AXIS, _BLOCK = _block_template()


def block(bag, mat, at, size, tint=1.0, rot=None, chamfer=0.03, jitter=0.0, rng=None, soft=0.25):
    """Bloc taillé aux arêtes rabattues (44 triangles) ; jitter : coins irréguliers, en mètres."""
    h = np.asarray(size, float) / 2
    c = _CORNERS * h
    if jitter and rng is not None:
        c = c + rng.uniform(-jitter, jitter, c.shape)
    inset = np.where(_AXIS[:, None] == np.arange(3)[None], 0.0, np.minimum(chamfer, h * 0.45)) * _CORNERS[_WHO]
    v = c[_WHO] - inset
    if rot is not None:
        v = v @ np.asarray(rot, float).T
    return bag.boxed(mat, v + np.asarray(at, float), _BLOCK, tint, soft, rng)


def _ico(sub):
    t = (1 + 5 ** 0.5) / 2
    v = unit(np.array([(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)], float))
    f = np.array([(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)])
    for _ in range(sub):
        e = np.sort(np.concatenate([f[:, (0, 1)], f[:, (1, 2)], f[:, (2, 0)]]), 1)
        u, inv = np.unique(e, axis=0, return_inverse=True)
        mid = len(v) + inv.reshape(3, -1)
        v = np.vstack([v, unit(v[u].mean(1))])
        a, b, c = f.T
        f = np.concatenate([np.stack(q, 1) for q in ((a, mid[0], mid[2]), (b, mid[1], mid[0]), (c, mid[2], mid[1]), (mid[0], mid[1], mid[2]))])
    return v, f


_ICO = {k: _ico(k) for k in range(4)}


def boulder(bag, at, size, seed=0, sub=2, mat='roc', tint=1.0, rot=None, cuts=7, rough=0.10, soft=0.55, top=None):
    """Rocher : une boule taillée par des plans, puis bosselée. top : teinte du dessus (mousse, neige)."""
    rng = np.random.default_rng(seed)
    v, f = _ICO[sub]
    v = v.copy()
    r = np.ones(len(v))
    for _ in range(cuts):
        d = unit(rng.normal(size=3) * (1, 0.7, 1))
        r = np.minimum(r, rng.uniform(0.70, 0.95) / np.maximum(v @ d, 1e-3))
    v = v * r[:, None]
    v = v + unit(v) * (rough * (np.sin(v @ rng.normal(size=3) * 5 + 1) * np.sin(v @ rng.normal(size=3) * 4)))[:, None]
    v = v * np.asarray(size, float) / 2
    if rot is not None:
        v = v @ np.asarray(rot, float).T
    c = np.broadcast_to(np.asarray(tint, float), v.shape).copy()
    if top is not None:
        n = unit(v / (np.asarray(size, float) / 2) ** 2)
        c = mix(c, top, step(0.45, 0.85, n[:, 1])[:, None])
    return bag.boxed(mat, v + np.asarray(at, float), f, c, soft, rng)


def _clip(poly, a, b, c):
    """Garde la part du polygone où a.x + b.y <= c."""
    out = []
    for i in range(len(poly)):
        p, q = poly[i], poly[(i + 1) % len(poly)]
        dp, dq = a * p[0] + b * p[1] - c, a * q[0] + b * q[1] - c
        if dp <= 0:
            out.append(p)
        if (dp < 0) != (dq < 0) and abs(dp - dq) > 1e-9:
            out.append(p + (q - p) * (dp / (dp - dq)))
    return np.array(out) if len(out) > 2 else None


def cells(width, height, size, rng, aspect=1.0, holes=(), jitter=0.75, relax=1):
    """Pavage irrégulier d'un rectangle par des polygones (pierres d'un mur, dalles). holes : [x0, x1, y0, y1]."""
    nx, ny = max(1, round(width / size[0])), max(1, round(height / size[1]))
    gx, gy = np.meshgrid(np.arange(nx) + 0.5, np.arange(ny) + 0.5)
    gx = gx + 0.5 * (gy.astype(int) % 2) - 0.25
    p = np.stack([gx.ravel(), gy.ravel()], 1) + rng.uniform(-jitter / 2, jitter / 2, (nx * ny, 2))
    p = np.clip(p / (nx, ny), 0.01, 0.99) * (width, height)
    k = np.array((1.0, size[0] / size[1] * aspect))
    box = np.array((width, height))
    for turn_ in range(relax + 1):
        q = p * k
        W, H = box * k
        ghost = np.vstack([q, q * (-1, 1), (2 * W, 0) + q * (-1, 1), q * (1, -1), (0, 2 * H) + q * (1, -1)])
        vor = Voronoi(ghost)
        polys = [vor.vertices[vor.regions[vor.point_region[i]]] / k for i in range(len(p))]
        if turn_ < relax:
            p = np.array([c.mean(0) for c in polys]) * 0.6 + p * 0.4
    out = []
    for c, poly in zip(p, polys):
        a = poly - poly.mean(0)
        poly = poly[np.argsort(np.arctan2(a[:, 1], a[:, 0]))]
        gone = False
        for x0, x1, y0, y1 in holes:
            if x0 < c[0] < x1 and y0 < c[1] < y1:
                gone = True
                break
            if poly[:, 0].max() <= x0 or poly[:, 0].min() >= x1 or poly[:, 1].max() <= y0 or poly[:, 1].min() >= y1:
                continue
            gaps = {'l': x0 - c[0], 'r': c[0] - x1, 'b': y0 - c[1], 't': c[1] - y1}
            side = max(gaps, key=gaps.get)
            poly = _clip(poly, *{'l': (1, 0, x0), 'r': (-1, 0, -x1), 'b': (0, 1, y0), 't': (0, -1, -y1)}[side])
            if poly is None:
                gone = True
                break
        if not gone and poly is not None and len(poly) > 2:
            out.append(poly)
    return out


def tidy(poly, least):
    """Retire les coins trop serrés d'un polygone."""
    keep = [poly[0]]
    for p in poly[1:]:
        if np.linalg.norm(p - keep[-1]) > least:
            keep.append(p)
    if len(keep) > 3 and np.linalg.norm(keep[-1] - keep[0]) < least:
        keep.pop()
    return np.array(keep)


def rubble(bag, at, width, height, size=(0.46, 0.27), rng=None, holes=(), depth=(0.03, 0.10), gap=0.014, bevel=0.045, mat='roc',
           tint=(0.86, 0.87, 0.88), spread=0.10, top=None, back=True, seg=0.6):
    """Mur de pierres sèches, une à une. at(s, y, n) : place un point (le long, en haut, vers dehors)."""
    rng = rng or np.random.default_rng(0)
    for poly in cells(width, height, size, rng, holes=holes):
        if top is not None:                                                       # sommet irrégulier ou en pente
            lim = float(top(poly[:, 0].mean()))
            if poly[:, 1].mean() > lim:
                continue
            poly = _clip(poly, 0, 1, lim)
            if poly is None:
                continue
        poly = tidy(poly, 0.05)
        k = len(poly)
        if k < 3:
            continue
        mid = poly.mean(0)
        away = poly - mid
        far = np.maximum(np.linalg.norm(away, axis=1, keepdims=True), 1e-6)
        outer = mid + away * np.maximum(1 - gap / far, 0.4)
        inner = mid + away * np.maximum(1 - (gap + bevel * rng.uniform(0.7, 1.3)) / far, 0.25)
        d = rng.uniform(*depth)
        tilt = rng.uniform(-0.06, 0.06, 2)
        z = d + (inner - mid) @ tilt
        P = np.vstack([at(outer[:, 0], outer[:, 1], np.full(k, -0.03)), at(inner[:, 0], inner[:, 1], z)])
        i = np.arange(k)
        j = (i + 1) % k
        f = np.concatenate([np.stack([i, j, k + j], 1), np.stack([i, k + j, k + i], 1), np.stack([np.full(k - 2, k), k + np.arange(1, k - 1), k + np.arange(2, k)], 1)])
        uv = np.vstack([outer, inner]) * (1, -1) / TILE[mat] + rng.random(2)
        c = tints(rng, tint, spread, 0.011)
        shade = np.concatenate([np.full(k, 0.62), np.full(k, 1.0)])[:, None]
        face = np.cross(P[f[:, 1]] - P[f[:, 0]], P[f[:, 2]] - P[f[:, 0]])
        s = np.zeros_like(P)
        for q in range(3):
            np.add.at(s, f[:, q], face)
        g = f.ravel()
        n = unit(0.45 * np.repeat(unit(face), 3, axis=0) + 0.55 * unit(s)[g])
        bag.add(mat, P[g], np.arange(len(g)).reshape(-1, 3), uv[g], (c * shade)[g], n)
    if back:
        m = max(2, int(np.ceil(width / seg)) + 1)
        s = np.linspace(0, width, m)
        tops = np.array([min(height, float(top(v))) for v in s]) if top is not None else np.full(m, height)
        for q in range(m - 1):
            spans = [(0.0, 1.0)]
            for x0, x1, y0, y1 in holes:
                if x0 - 0.01 < (s[q] + s[q + 1]) / 2 < x1 + 0.01:
                    spans = [(0.0, max(0, y0 / max(tops[q], 0.01))), (min(1, y1 / max(tops[q], 0.01)), 1.0)]
            for lo, hi in spans:
                if hi - lo > 0.02:
                    xs, ys = np.array((s[q], s[q + 1], s[q + 1], s[q])), np.array((tops[q] * lo, tops[q + 1] * lo, tops[q + 1] * hi, tops[q] * hi))
                    quad(bag, 'terre', *at(xs, ys, np.full(4, -0.02)), tint=0.42)
    return bag


def flags(bag, ground, center, width, length, yaw=0.0, size=0.7, rng=None, tint=(0.80, 0.81, 0.82), high=0.05, mat='roc', drop=0.0, edge=0.0):
    """Dalles posées au sol, suivant le relief (ground(x, z) donne sa hauteur). drop : part de dalles manquantes."""
    rng = rng or np.random.default_rng(0)
    m = turn(yaw)
    for poly in cells(width, length, (size, size), rng):
        if rng.random() < drop:
            continue
        mid = poly.mean(0)
        if edge and min(mid[0], width - mid[0]) < rng.uniform(0, edge):
            continue
        poly = tidy(poly, 0.08)
        k = len(poly)
        if k < 3:
            continue
        away = poly - mid
        far = np.maximum(np.linalg.norm(away, axis=1, keepdims=True), 1e-6)
        rings = [mid + away * np.maximum(1 - g / far, 0.3) for g in (0.02, 0.06)]
        h = high * rng.uniform(0.5, 1.3)
        P = []
        for ring, y in zip(rings, (-0.05, h)):
            q = np.stack([ring[:, 0] - width / 2, np.zeros(k), ring[:, 1] - length / 2], 1) @ m.T + (center[0], 0, center[1])
            q[:, 1] = ground(q[:, 0], q[:, 2]) + y
            P.append(q)
        P = np.vstack(P)
        i = np.arange(k)
        j = (i + 1) % k
        f = np.concatenate([np.stack([i, k + j, j], 1), np.stack([i, k + i, k + j], 1), np.stack([np.full(k - 2, k), k + np.arange(2, k), k + np.arange(1, k - 1)], 1)])
        uv = np.vstack(rings) / TILE[mat] + rng.random(2)
        shade = np.concatenate([np.full(k, 0.60), np.full(k, 1.0)])[:, None]
        bag.add(mat, P, f, uv, tints(rng, tint, 0.09, 0.011) * shade)
    return bag


# --- Murs de planches, toits, herbe -----------------------------------------------------------------------

def flat_at(origin, normal):
    """Repère d'un mur droit : at(s, y, n) ; s va à droite pour qui regarde le mur de dehors."""
    o, n = np.asarray(origin, float), unit(normal)
    s_axis = unit(np.cross(UP, n))
    return lambda s, y, z=0.0: o + np.multiply.outer(np.asarray(s, float), s_axis) + np.multiply.outer(np.asarray(y, float), UP) + np.multiply.outer(np.asarray(z, float) * np.ones_like(np.asarray(s, float)), n)


def boarding(bag, at, normal, top, width, holes=(), mat='bois', tint=(0.8, 0.74, 0.66), board=0.2, thick=0.035, gap=0.006, rng=None,
             bottom=None, ragged=0.03, battens=False, out=0.0, start=0.0, spread=0.10, trim_tint=None):
    """Mur de planches debout. top(s) : hauteur du mur ; bottom(s) : son pied ; holes : [s0, s1, y0, y1]."""
    rng = rng or np.random.default_rng(0)
    bottom = bottom or (lambda s: 0.0)
    marks = sorted({start, width} | {h[0] for h in holes if start < h[0] < width} | {h[1] for h in holes if start < h[1] < width})
    lines = [marks[0]]
    for a, b in zip(marks[:-1], marks[1:]):
        n = max(1, round((b - a) / board))
        cut = np.linspace(a, b, n + 1)
        if n > 1:
            cut[1:-1] += rng.uniform(-0.18, 0.18, n - 1) * (b - a) / n
        lines += list(cut[1:])
    for a, b in zip(lines[:-1], lines[1:]):
        mid = (a + b) / 2
        spans = [(-np.inf, np.inf)]
        for h in holes:                                                                # une porte sous une fenêtre : deux trous dans la même planche
            if h[0] - 1e-6 <= mid <= h[1] + 1e-6:
                spans = [(max(lo, a_), min(hi, b_)) for lo, hi in spans for a_, b_ in ((-np.inf, h[2]), (h[3], np.inf)) if max(lo, a_) < min(hi, b_)]
        c = tints(rng, tint, spread, 0.02)
        z = out + rng.uniform(-0.006, 0.006)
        for lo, hi in spans:
            y0 = np.array((lo, lo), float) if np.isfinite(lo) else np.array((bottom(a), bottom(b)), float) - rng.uniform(0, ragged)
            y1 = np.array((hi, hi), float) if np.isfinite(hi) else np.array((top(a), top(b)), float)
            if (y1 - y0).max() < 0.04:
                continue
            p, q = at(mid, y0.mean(), z), at(mid, y1.mean(), z)
            plank(bag, mat, p, q, b - a - gap, thick, normal, c, rng=rng, ends=((y0[0] - y0.mean(), y0[1] - y0.mean()), (y1[0] - y1.mean(), y1[1] - y1.mean())),
                  sides=False, caps=not (np.isfinite(lo) and np.isfinite(hi)))
        if battens and b < width - 0.01 and not any(h[0] - 0.02 < b < h[1] + 0.02 for h in holes):
            plank(bag, mat, at(b, bottom(b) - rng.uniform(0, ragged), z + 0.025), at(b, top(b), z + 0.025), 0.055, 0.03, normal, c * 0.92, rng=rng, caps=False)
    return bag


def siding(bag, at, normal, span, height, holes=(), mat='rouge', tint=1.0, board=0.17, rng=None, lean=0.022, base=0.0, spread=0.05):
    """Mur de planches couchées à clins. span(y) : (gauche, droite) du mur à cette hauteur."""
    rng = rng or np.random.default_rng(0)
    marks = sorted({base, height} | {h[k] for h in holes for k in (2, 3) if base < h[k] < height})
    lines = [marks[0]]
    for a, b in zip(marks[:-1], marks[1:]):
        lines += list(np.linspace(a, b, max(1, round((b - a) / board)) + 1)[1:])
    for a, b in zip(lines[:-1], lines[1:]):
        mid = (a + b) / 2
        s0, s1 = np.array(span(a)), np.array(span(b))
        if s0[1] - s0[0] < 0.08:
            continue
        pieces = [(None, None)]
        for h in holes:
            if h[2] - 1e-6 <= mid <= h[3] + 1e-6:
                cuts = []
                for lo, hi in pieces:
                    l, r = (s0[0] if lo is None else lo), (s0[1] if hi is None else hi)
                    if h[1] <= l or h[0] >= r:
                        cuts.append((lo, hi))
                    else:
                        cuts += [(lo, h[0]), (h[1], hi)]
                pieces = cuts
        for lo, hi in pieces:
            l0, l1 = (s0[0], s1[0]) if lo is None else (lo, lo)
            r0, r1 = (s0[1], s1[1]) if hi is None else (hi, hi)
            if r0 - l0 < 0.05:
                continue
            c = tints(rng, tint, spread, 0.012)
            q = np.array((at(l0, a - 0.02, lean), at(r0, a - 0.02, lean), at(max(r1, l1), b, 0.0), at(l1, b, 0.0)))
            ru, rv = rng.random(2)
            uv = np.array(((l0, 0), (r0, 0), (max(r1, l1), b - a), (l1, b - a))) / (TILE[mat][0], -TILE[mat][1]) + (ru, rv)
            bag.add(mat, q, ((0, 1, 2), (0, 2, 3)), uv, c)
            e = np.array((at(l0, a - 0.02, -0.01), at(r0, a - 0.02, -0.01), at(r0, a - 0.02, lean), at(l0, a - 0.02, lean)))
            bag.add(mat, e, ((0, 1, 2), (0, 2, 3)), uv, c * 0.45)
    return bag


def shingles(bag, origin, s_axis, t_axis, width, length, mat='ardoise', tint=(0.62, 0.66, 0.70), row=0.26, wide=0.34, thick=0.022, rng=None,
             spread=0.13, jitter=0.02, lift=0.03, start=0.0, mossy=None, skip=0.0, stagger=True, clip=None):
    """Pan de toit couvert d'ardoises (ou de bardeaux) une à une. s_axis : le long de l'égout, t_axis : vers le faîte."""
    rng = rng or np.random.default_rng(0)
    o, s_axis, t_axis = np.asarray(origin, float), unit(s_axis), unit(t_axis)
    n = unit(np.cross(s_axis, t_axis))
    if n[1] < 0:
        n = -n
    flip = np.dot(np.cross(s_axis, t_axis), n) < 0
    rows = max(1, round(length / row))
    P, F, UV, C = [], [], [], []
    k = 0
    for r in range(rows):
        t0 = r * length / rows
        count = max(1, round(width / wide))
        cut = np.linspace(0, width, count + 1)
        if stagger and r % 2:
            cut = np.concatenate([[0], cut[:-1] + width / count / 2, [width]])
        cut[1:-1] += rng.uniform(-0.14, 0.14, len(cut) - 2) * wide
        for a, b in zip(cut[:-1], cut[1:]):
            if rng.random() < skip:
                continue
            if clip is not None and not clip((a + b) / 2, t0 + 0.5 * row):
                continue
            low = t0 - rng.uniform(0, jitter) - (0.03 if r == 0 else 0)
            up = t0 + length / rows * 1.12
            w0, w1 = lift + rng.uniform(0, 0.010), lift + rng.uniform(0, 0.010)
            a, b = a + 0.004, b - 0.004
            q = [o + s_axis * a + t_axis * low + n * w0, o + s_axis * b + t_axis * low + n * w1, o + s_axis * b + t_axis * up + n * 0.004, o + s_axis * a + t_axis * up + n * 0.004,
                 o + s_axis * a + t_axis * low + n * (w0 - thick), o + s_axis * b + t_axis * low + n * (w1 - thick)]
            c = tints(rng, tint, spread, 0.010)
            if mossy is not None:
                m = mossy((a + b) / 2 / width, t0 / length)
                if rng.random() < m:
                    c = mix(c, np.array((0.52, 0.60, 0.36)), rng.uniform(0.35, 0.8))
            P += q
            ru, rv = rng.random(2)
            tu, tv = TILE[mat]
            if mat == 'ardoise':
                uv = [((x) / tu + ru, (y) / tv + rv) for x, y in ((a, up), (b, up), (b, low), (a, low), (a, up + thick), (b, up + thick))]
                uv = [((x) / tu + ru, -(y) / tv + rv) for x, y in ((a, low), (b, low), (b, up), (a, up), (a, low - thick), (b, low - thick))]
            else:                                                                  # le fil du bois suit la pente
                uv = [((y) / tu + ru, (x) / tv + rv) for x, y in ((a, low), (b, low), (b, up), (a, up), (a, low - thick), (b, low - thick))]
            UV += uv
            C += [c, c, c * 0.86, c * 0.86, c * 0.5, c * 0.5]
            f = [(k, k + 1, k + 2), (k, k + 2, k + 3), (k + 4, k + 5, k + 1), (k + 4, k + 1, k)]
            F += [(x, z, y) for x, y, z in f] if flip else f
            k += 6
    return bag.add(mat, P, F, UV, C) if P else bag


def slab(bag, mat, origin, s_axis, t_axis, width, length, thick, tint=0.6, rng=None):
    """Plaque épaisse (dessous de toit, plancher), origine au coin, dessus sur le plan."""
    o, s, t = np.asarray(origin, float), unit(s_axis), unit(t_axis)
    n = unit(np.cross(s, t))
    if n[1] < 0:
        n = -n
    mid = o + s * width / 2 + t * length / 2 - n * thick / 2
    return block(bag, mat, mid, (width, thick, length), tint, np.stack([s, n, np.cross(s, n)], 1), 0.004, rng=rng, soft=0)


def tufts(bag, points, size=(0.30, 0.55), rng=None, up=UP, tint=(0.95, 0.97, 0.85), wide=(0.7, 1.1), spread=0.12, lean=0.16, yaw=None, cards=2):
    """Touffes d'herbe : deux cartes croisées par point, vues des deux côtés, éclairées comme le sol. wide : largeur pour un mètre de haut."""
    rng = rng or np.random.default_rng(0)
    points = np.asarray(points, float).reshape(-1, 3)
    ups = np.broadcast_to(np.asarray(up, float), points.shape)
    for p, u in zip(points, ups):
        a = rng.uniform(0, np.pi) if yaw is None else yaw + rng.normal(0, 0.25)
        h = rng.uniform(*size)
        w = h * rng.uniform(*wide)
        t = unit(u + lean * rng.normal(size=3))
        c = tints(rng, tint, spread, 0.05)
        shade = np.array((0.80, 0.80, 1.0, 1.0))[:, None] * c
        n = np.broadcast_to(unit(u + UP), (4, 3))
        for k in range(cards):
            d = np.array((np.cos(a + k * np.pi / cards), 0, np.sin(a + k * np.pi / cards)))
            d = unit(d - u * np.dot(d, u))
            o = rng.integers(4) / 4
            q = p - u * 0.05
            q = np.array((q - d * w / 2, q + d * w / 2, q + d * w / 2 + t * h, q - d * w / 2 + t * h))
            uv = np.array(((o + 0.004, 1), (o + 0.246, 1), (o + 0.246, 0.02), (o + 0.004, 0.02)))
            bag.add('herbe', q, ((0, 1, 2), (0, 2, 3)), uv, shade, n)
            bag.add('herbe', q, ((0, 2, 1), (0, 3, 2)), uv, shade, n)
    return bag


# --- Portes, fenêtres, lanternes ------------------------------------------------------------------------------

def frame(bag, at, normal, s0, s1, y0, y1, mat='bois', tint=1.0, wide=0.12, thick=0.07, out=0.05, rng=None, sill=True, lintel=0.0):
    """Encadrement d'une ouverture : deux montants, un linteau, un appui."""
    for s in (s0 - wide / 2, s1 + wide / 2):
        plank(bag, mat, at(s, y0 - (0.0 if sill else 0.02), out), at(s, y1, out), wide, thick, normal, tint, 0.012, rng)
    plank(bag, mat, at(s0 - wide - lintel, y1 + wide / 2, out + 0.015), at(s1 + wide + lintel, y1 + wide / 2, out + 0.015), wide, thick + 0.015, normal, tint, 0.012, rng)
    if sill:
        plank(bag, mat, at(s0 - wide - 0.04, y0 - wide * 0.4, out + 0.05), at(s1 + wide + 0.04, y0 - wide * 0.4, out + 0.05), wide * 0.8, thick + 0.05, normal, tint, 0.012, rng)
    return bag


def window(bag, at, normal, s0, s1, y0, y1, mat='bois', tint=1.0, panes=(2, 3), rng=None, shutters=None, shutter_tint=1.0, open_=1.0, deep=0.10, glass=1.0, wide=0.10):
    """Fenêtre éclairée du dedans : carreaux, croisillons, cadre et volets (matière) ouverts à plat."""
    uv = ((0.08, 0.92), (0.92, 0.92), (0.92, 0.08), (0.08, 0.08))
    quad(bag, 'vitre', at(s0, y0, -deep), at(s1, y0, -deep), at(s1, y1, -deep), at(s0, y1, -deep), glass, uv)
    reveal(bag, at, (((s0, y0), (s0, y1)), ((s1, y1), (s1, y0)), ((s0, y1), (s1, y1)), ((s1, y0), (s0, y0))), 0.02, -deep, 0.45)
    for k in range(1, panes[0]):
        s = s0 + (s1 - s0) * k / panes[0]
        plank(bag, mat, at(s, y0, -deep + 0.03), at(s, y1, -deep + 0.03), 0.035, 0.03, normal, tint, 0.006, rng, caps=False)
    for k in range(1, panes[1]):
        y = y0 + (y1 - y0) * k / panes[1]
        plank(bag, mat, at(s0, y, -deep + 0.026), at(s1, y, -deep + 0.026), 0.035, 0.03, normal, tint, 0.006, rng, caps=False)
    frame(bag, at, normal, s0, s1, y0, y1, mat, tint, wide, 0.05, 0.045, rng)
    if shutters:
        w = (s1 - s0) / 2
        for side in (-1, 1):
            hinge = (s0 - wide) if side < 0 else (s1 + wide)
            n = max(2, round(w / 0.16))
            for k in range(n):
                s = hinge + side * (k + 0.5) * w / n
                plank(bag, shutters, at(s, y0 + 0.01, 0.055), at(s, y1 - 0.01, 0.055), w / n - 0.005, 0.03, normal, tints(rng, shutter_tint, 0.05, 0.01), 0.006, rng)
            for y in (y0 + 0.2 * (y1 - y0), y1 - 0.2 * (y1 - y0)):
                plank(bag, shutters, at(hinge + side * 0.02, y, 0.085), at(hinge + side * (w - 0.02), y, 0.085), 0.07, 0.03, normal, np.asarray(shutter_tint) * 0.85, 0.006, rng)
    return bag


def reveal(bag, at, edges, z0, z1, tint):
    """L'épaisseur du mur autour d'une ouverture : une face par bord [(de), (à)], tournée vers le vide."""
    for a, b in edges:
        quad(bag, 'bois', at(*b, z0), at(*a, z0), at(*a, z1), at(*b, z1), tint)


def doorway(bag, at, normal, s0, s1, y0, y1, frame_mat='bois', frame_tint=0.7, wide=0.14, deep=0.12, rng=None):
    """L'encadrement d'une porte, l'épaisseur du mur et le seuil."""
    frame(bag, at, normal, s0, s1, y0, y1, frame_mat, frame_tint, wide, 0.09, 0.06, rng, sill=False, lintel=0.05)
    reveal(bag, at, (((s0, y0), (s0, y1)), ((s1, y1), (s1, y0)), ((s0, y1), (s1, y1))), 0.0, -deep - 0.10, 0.4)
    quad(bag, 'bois', at(s0 - wide, y0 + 0.02, 0.22), at(s1 + wide, y0 + 0.02, 0.22), at(s1 + wide, y0 + 0.04, -deep - 0.1), at(s0 - wide, y0 + 0.04, -deep - 0.1), 0.62)
    return bag


def door(bag, at, normal, s0, s1, y0, y1, mat='bois', tint=(0.6, 0.5, 0.42), rng=None, open_=0.0, straps=True, frame_mat='bois', frame_tint=0.7, wide=0.14, deep=0.12, right=False, cased=True):
    """Porte de planches ferrée ; open_ : degrés d'ouverture vers dedans (la nuit, le feu se voit) ; right : gonds à droite (180 : fermée) ;
    cased : avec son encadrement (doorway), sinon un seul battant."""
    w = s1 - s0
    bagd = Bag()
    n = max(3, round(w / 0.19))
    face = np.array((0.0, 0, 1))
    local = lambda s, y, z=0.0: np.array((s, y, z), float)
    for k in range(n):
        plank(bagd, mat, local((k + 0.5) * w / n, 0.03), local((k + 0.5) * w / n, y1 - y0 - 0.02), w / n - 0.006, 0.05, face, tints(rng, tint, 0.07, 0.015), 0.009, rng, back=True)
    if straps:
        for y in (0.22, 0.78):
            plank(bagd, 'fer', local(0.02, y * (y1 - y0), 0.014), local(w * 0.86, y * (y1 - y0), 0.014), 0.07, 0.014, face, 0.6, 0.004)
        ring = [local(w * 0.88 + 0.055 * np.sin(a), 0.48 * (y1 - y0) - 0.055 * np.cos(a) - 0.03, 0.03) for a in np.linspace(0, 2 * np.pi, 9)]
        tube(bagd, 'fer', ring, 0.010, 4, tint=0.75, caps=False)
    s_axis = at(1.0, 0.0) - at(0.0, 0.0)
    basis = np.stack([s_axis, UP, unit(normal)], 1)
    bag.merge(bagd, at(s1 if right else s0, y0, -deep), matrix=basis @ turn(open_))
    return doorway(bag, at, normal, s0, s1, y0, y1, frame_mat, frame_tint, wide, deep, rng) if cased else bag


def lantern(bag, at, scale=1.0, tone=(1.0, 0.72, 0.36), glow='ffa04a', force=1.0, reach=7.0, light=False, pool=2.6, ring=True, rng=None):
    """Lanterne de fer à six pans, suspendue par son anneau (at : le haut de l'anneau)."""
    b = Bag()
    lathe(b, 'lueur', [(0.062, -0.40), (0.078, -0.33), (0.078, -0.20), (0.060, -0.14)], 6, tint=tone, facets=True)
    lathe(b, 'fer', [(0.0, -0.05), (0.035, -0.07), (0.105, -0.145), (0.105, -0.16), (0.0, -0.15)][::-1], 6, tint=0.45, facets=True)
    lathe(b, 'fer', [(0.0, -0.44), (0.09, -0.43), (0.09, -0.40), (0.0, -0.39)], 6, tint=0.45, facets=True)
    for k in range(6):
        a = k * np.pi / 3
        d = np.array((np.sin(a), 0, np.cos(a))) * 0.084
        tube(b, 'fer', [d * 0.96 + UP * -0.41, d + UP * -0.27, d * 0.92 + UP * -0.14], 0.007, 3, tint=0.4, caps=False)
    if ring:
        tube(b, 'fer', [(0.03 * np.sin(a), -0.03 + 0.03 * np.cos(a), 0) for a in np.linspace(0, 2 * np.pi, 7)], 0.006, 3, tint=0.5, caps=False)
    b.halos.append([0, -0.27, 0, glow, 0.85 * force ** 0.5])
    if pool:
        b.pools.append([0, -0.27, 0, glow, pool, 0.30 * force])
    if light:
        b.lights.append([0, -0.27, 0, glow, reach, 1.6 * force])
    return bag.merge(b, at, scale=scale)


# --- Objets du quotidien ------------------------------------------------------------------------------------------

def barrel(bag, at, r=0.30, h=0.78, rng=None, tint=(0.72, 0.58, 0.44), lid=True, rot=None, sides=11, mat='bois'):
    rng = rng or np.random.default_rng(0)
    b = Bag()
    prof = [(r * 0.84, 0.0), (r * 0.97, h * 0.25), (r, h * 0.5), (r * 0.97, h * 0.75), (r * 0.84, h)]
    lathe(b, mat, prof, sides, per=tints(rng, tint, 0.09, 0.02, sides), rng=rng)
    for y in (0.10, 0.30, 0.70, 0.90):
        k = np.interp(y, (0, 0.25, 0.5, 0.75, 1), (0.84, 0.97, 1, 0.97, 0.84)) * r
        lathe(b, 'fer', [(k + 0.009, h * y - 0.024), (k + 0.009, h * y + 0.024)], sides, tint=0.55)
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    top = np.stack([np.sin(a) * r * 0.80, np.full(sides, h * (0.95 if lid else 0.90)), np.cos(a) * r * 0.80], 1)
    b.add(mat if lid else 'poisson', top, [(0, i, i + 1) for i in range(1, sides - 1)], top[:, (0, 2)] / 0.6, 0.62 if lid else 0.75)
    return bag.merge(b, at, matrix=turn(rng.uniform(0, 360)) if rot is None else rot)


def crate(bag, at, size=(0.7, 0.5, 0.5), rng=None, tint=(0.80, 0.70, 0.56), yaw=0.0, fill=None, slats=3):
    """Caisse à claire-voie ; fill : matière de ce qui la remplit."""
    rng = rng or np.random.default_rng(0)
    b = Bag()
    x, y, z = np.asarray(size, float) / (2, 1, 2)
    for n, half, off in (((0, 0, 1), x, z), ((0, 0, -1), x, z), ((1, 0, 0), z, x), ((-1, 0, 0), z, x)):
        at_ = flat_at(np.asarray(n, float) * off - unit(np.cross(UP, np.asarray(n, float))) * half, n)
        for k in range(slats):
            h = y / slats
            plank(b, 'bois', at_(0, (k + 0.5) * h), at_(2 * half, (k + 0.5) * h), h * 0.82, 0.022, n, tints(rng, tint, 0.08), 0.005, rng, back=True)
        for s in (0.05, 2 * half - 0.05):
            plank(b, 'bois', at_(s, 0, 0.02), at_(s, y, 0.02), 0.07, 0.022, n, tints(rng, tint, 0.06) * 0.9, 0.005, rng)
    if fill:
        top = y * 0.86
        q = np.array(((-x, top, z), (x, top, z), (x, top, -z), (-x, top, -z))) * (0.95, 1, 0.95)
        quad(b, fill, *q, tint=0.8)
    else:
        for k in range(slats):
            w = 2 * z / slats
            plank(b, 'bois', (-x, y + 0.022, -z + (k + 0.5) * w), (x, y + 0.022, -z + (k + 0.5) * w), w * 0.94, 0.022, UP, tints(rng, tint, 0.08), 0.005, rng)
    return bag.merge(b, at, yaw)


def fish(bag, at, long=0.62, down=True, yaw=0.0, rng=None, tint=(0.92, 0.88, 0.78), roll=0.0):
    """Poisson séché, pendu par la queue."""
    rng = rng or np.random.default_rng(0)
    b = Bag()
    t = np.array((0.0, 0.12, 0.45, 0.80, 1.0))
    w = np.array((0.035, 0.022, 0.10, 0.085, 0.02)) * long / 0.62
    p = np.stack([0.03 * np.sin(t * 3 + rng.uniform(0, 6)), -t * long, np.zeros(5)], 1)
    sweep(b, 'poisson', p, round_section(4), np.array((0.0, 0, 1)), tints(rng, tint, 0.10, 0.012), rng, scale=np.stack([w, np.array((0.006, 0.012, 0.030, 0.034, 0.008))], 1), flat=True, caps=False)
    q = np.array(((-0.02, -0.02, 0), (0.02, -0.02, 0), (0.09, 0.10, 0.01), (0, 0.05, 0), (-0.09, 0.10, -0.01))) * long / 0.62
    b.add('poisson', q, ((0, 1, 3), (1, 2, 3), (0, 3, 4)), q[:, :2], np.asarray(tint) * 0.7)
    return bag.merge(b, at, yaw, 0, roll)


def coil(bag, at, r=0.24, turns=4, thick=0.028, tint=0.95):
    """Glène de corde lovée au sol."""
    a = np.linspace(0, 2 * np.pi * turns, turns * 9)
    rad = r * (0.72 + 0.28 * np.abs(((a / (2 * np.pi)) % 2) - 1))
    p = np.stack([np.cos(a) * rad, thick + a / a[-1] * thick * turns * 0.9, np.sin(a) * rad], 1) + np.asarray(at, float)
    return cord(bag, p, thick, 4, tint)


def oar(bag, a, b, rng=None, tint=(0.82, 0.74, 0.62)):
    """Rame : manche rond, pale plate (du côté de b)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    t = np.array((0, 0.06, 0.72, 0.78, 0.86, 0.98, 1.0))
    p = a + (b - a) * t[:, None]
    w = np.array((0.026, 0.024, 0.030, 0.045, 0.085, 0.085, 0.05))
    h = np.array((0.026, 0.024, 0.028, 0.022, 0.014, 0.010, 0.008))
    return sweep(bag, 'bois', p, round_section(6), None, tints(rng, tint, 0.06) if rng is not None else tint, rng, scale=np.stack([w, h], 1))


def shield(bag, at, normal, r=0.42, rng=None, colors=((0.62, 0.20, 0.15), (0.88, 0.84, 0.74)), parts=4, up=UP):
    """Bouclier rond peint par quartiers, umbo et cercle de fer."""
    b = Bag()
    k = 20
    a = np.linspace(0, 2 * np.pi, k + 1)
    for i in range(k):
        c = np.asarray(colors[int(i * parts / k) % len(colors)])
        p = [(0, 0, 0.055)] + [(np.sin(a[j]) * r, np.cos(a[j]) * r, 0.0) for j in (i + 1, i)]
        b.add('bois', p, ((0, 1, 2),), [((q[0]) / 2.4, q[1] / 0.6) for q in p], np.clip(c * 1.15, 0, 1))
        b.add('bois', p, ((0, 2, 1),), [((q[0]) / 2.4, q[1] / 0.6) for q in p], 0.5)
    tube(b, 'fer', [(np.sin(x) * r, np.cos(x) * r, 0.0) for x in np.linspace(0, 2 * np.pi, 21)], 0.018, 4, tint=0.6, caps=False)
    m = turn(0, 90)
    boss = Bag()
    lathe(boss, 'fer', [(0.115, 0.0), (0.105, 0.03), (0.07, 0.075), (0.0, 0.095)], 10, tint=0.75)
    b.merge(boss, (0, 0, 0.035), matrix=m)
    n = unit(normal)
    x = unit(np.cross(up, n))
    return bag.merge(b, at, matrix=np.stack([x, np.cross(n, x), n], 1))


def net(bag, corners, sag=0.3, n=(9, 7), tint=(0.86, 0.84, 0.78), floats=0, rng=None, wave=0.08):
    """Filet tendu entre quatre coins (haut gauche, haut droit, bas droit, bas gauche), avec ses flotteurs."""
    rng = rng or np.random.default_rng(0)
    a, b, c, d = (np.asarray(p, float) for p in corners)
    u, v = np.linspace(0, 1, n[0]), np.linspace(0, 1, n[1])
    U, V = np.meshgrid(u, v, indexing='ij')
    P = (a * (1 - U)[..., None] + b * U[..., None]) * (1 - V)[..., None] + (d * (1 - U)[..., None] + c * U[..., None]) * V[..., None]
    side = unit(np.cross(b - a, d - a))
    P = P - UP * (sag * 4 * U * (1 - U) * (1 - 0.4 * V))[..., None] + side * (wave * np.sin(U * 9 + rng.uniform(0, 6)) * V)[..., None]
    sheet(bag, 'filet', P, tint)
    cord(bag, P[:, 0], 0.014, 4, 0.9)
    for k in range(floats):
        t = (k + 0.5) / floats
        p = np.array([np.interp(t, u, P[:, 0, i]) for i in range(3)])
        boulder(bag, p, (0.13, 0.10, 0.10), int(rng.integers(999)), 1, 'bois', tints(rng, (0.78, 0.68, 0.56), 0.1), cuts=0, rough=0, soft=1)
    return bag


# --- Coques ---------------------------------------------------------------------------------------------------------

def strakes(bag, mat, S, count, lip=0.04, nt=22, tint=(0.95, 0.92, 0.9), rng=None, spread=0.13, plank_len=3.6, length=10.0, down=True, rivets=0.0,
            mossy=None, both=True, inside=None, phi=(0.0, 1.0), trange=(0.0, 1.0), swell=0.0):
    """Bordé à clins. S(t, f) : point de la coque (t de l'avant à l'arrière, f du plat-bord à la quille), côté x > 0.
    down : chaque virure recouvre celle du dessous comme un toit ; inside : matière et teinte de la face du dedans."""
    rng = rng or np.random.default_rng(0)
    t = np.linspace(*trange, nt)
    edge = np.linspace(phi[0], phi[1], count + 1)

    def normal(tt, ff):
        e = 1e-3
        a = S(np.clip(tt + e, 0, 1), ff) - S(np.clip(tt - e, 0, 1), ff)
        b = S(tt, np.clip(ff + e, 0, 1)) - S(tt, np.clip(ff - e, 0, 1))
        m = unit(np.cross(b, a))
        return m * np.where(np.sum(m * (S(tt, ff) - (0, S(tt, ff * 0 + 0.4)[..., 1].mean(), 0)) * (1, 0.3, 0), -1, keepdims=True) < 0, -1, 1)

    for side in ((1, -1) if both else (1,)):
        for k in range(count):
            lo, hi = np.full(nt, edge[k]), np.full(nt, edge[k + 1])
            pl, ph = S(t, lo), S(t, hi)
            nl, nh = normal(t, lo), normal(t, hi)
            thin = np.minimum(lip, np.linalg.norm(ph - pl, axis=1) * 0.22)[:, None]
            a, b = (pl + nl * thin, ph + nh * 0.004) if down else (pl + nl * 0.004, ph + nh * thin)
            under = (pl - nl * 0.4 * thin) if down else (ph - nh * 0.4 * thin)
            cuts = [0]
            while cuts[-1] < nt - 1:
                cuts.append(min(nt - 1, cuts[-1] + max(2, int(rng.uniform(0.6, 1.3) * plank_len / length * nt / max(trange[1] - trange[0], 0.01)))))
            s = lengths(pl)
            for i0, i1 in zip(cuts[:-1], cuts[1:]):
                idx = np.arange(i0, i1 + 1)
                c = tints(rng, tint, spread, 0.012)
                out = rng.uniform(-0.005, 0.007)
                P = np.stack([a[idx] + nl[idx] * out, b[idx]], 1)
                N = np.stack([nl[idx], nh[idx]], 1)
                ru, rv = rng.random(2)
                wide = np.linalg.norm(b[idx] - a[idx], axis=1)
                uv = np.stack([np.stack([s[idx] / TILE[mat][0] + ru] * 2, 1), np.stack([np.full(len(idx), rv), rv + wide / TILE[mat][1]], 1)], -1)
                col = np.broadcast_to(c, (len(idx), 2, 3)).copy()
                if mossy is not None:
                    for e in range(2):
                        m = mossy(t[idx], (edge[k] if e == 0 else edge[k + 1]))[:, None]
                        col[:, e] = mix(col[:, e], np.array((0.62, 0.74, 0.40)), m)
                if side < 0:
                    P, N = P * (-1, 1, 1), N * (-1, 1, 1)
                e1, e2 = P[-1, 0] - P[0, 0], P[0, 1] - P[0, 0]
                flip = np.dot(np.cross(e2, e1), N[0, 0]) < 0
                grid(bag, mat, P, uv, col, N, flip)
                q = np.stack([under[idx], a[idx] + nl[idx] * out] if down else [b[idx], under[idx]], 1)
                w = np.stack([-unit(b[idx] - a[idx])] * 2, 1) * (1 if down else -1)
                if side < 0:
                    q, w = q * (-1, 1, 1), w * (-1, 1, 1)
                e1, e2 = q[-1, 0] - q[0, 0], q[0, 1] - q[0, 0]
                grid(bag, mat, q, uv * (1, 0.2), col * 0.42, w, np.dot(np.cross(e2, e1), w[0, 0]) < 0)
            if rivets:
                line = a if down else b
                for d in np.arange(rivets * rng.uniform(0.3, 0.9), s[-1], rivets):
                    p = np.array([np.interp(d, s, line[:, i]) for i in range(3)])
                    n = unit([np.interp(d, s, nl[:, i]) for i in range(3)])
                    u = unit([np.interp(d, s, (b - a)[:, i]) for i in range(3)]) * (1 if down else -1)
                    p = p + u * 0.045 + n * 0.002
                    if side < 0:
                        p, n, u = p * (-1, 1, 1), n * (-1, 1, 1), u * (-1, 1, 1)
                    x = np.cross(u, n)
                    q = np.array([p + x * 0.018, p + u * 0.018, p - x * 0.018, p - u * 0.018, p + n * 0.014])
                    f = np.array([(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)])
                    if np.dot(np.cross(q[1] - q[0], q[4] - q[0]), n) < 0:
                        f = f[:, ::-1]
                    bag.add('fer', q, f, q[:, :2], 0.62)
        if inside is not None:
            ff = np.linspace(phi[0], phi[1], max(4, count // 2) + 1)
            tt = np.linspace(*trange, max(6, nt // 2))
            T, G = np.meshgrid(tt, ff, indexing='ij')
            P = S(T.ravel(), G.ravel()).reshape(len(tt), len(ff), 3)
            N = normal(T.ravel(), G.ravel()).reshape(len(tt), len(ff), 3)
            P = P - N * 0.05
            if side < 0:
                P, N = P * (-1, 1, 1), N * (-1, 1, 1)
            uv = np.stack([T * length / TILE[inside[0]][0], G * 4.0 / TILE[inside[0]][1]], -1)
            e1, e2 = P[-1, 1] - P[0, 1], P[0, 2] - P[0, 1]
            grid(bag, inside[0], P, uv, np.broadcast_to(np.asarray(inside[1], float), P.shape), -N, np.dot(np.cross(e2, e1), -N[0, 1]) < 0)
    return bag


# --- Le lieu --------------------------------------------------------------------------------------------------------

class Place:
    """Le terrain relevé (releve.gd) et tout ce qu'on y pose."""
    ISLAND_N, ISLAND_CELL = 513, 4.0                                                     # island_data.gd

    def __init__(self, survey, name):
        with (gzip.open if survey.endswith('.gz') else open)(survey, 'rt', encoding='utf-8') as f:
            self.t = json.load(f)
        self.name = name
        self.i = np.array(self.t['i'], int)
        self.x, self.z = np.array(self.t['x'], float), np.array(self.t['z'], float)
        self.h0 = np.array(self.t['h'], float)
        self.h = self.h0.copy()
        self.road = np.array(self.t['road'], float)
        self.road0 = self.road.copy()
        self.inland = np.array(self.t['inland'], float)
        self.inland0 = self.inland.copy()
        ix, iz = self.i % self.ISLAND_N, self.i // self.ISLAND_N
        self.ix0, self.iz0 = ix.min(), iz.min()
        self.shape = (iz.max() - self.iz0 + 1, ix.max() - self.ix0 + 1)
        self.where = np.full(self.shape, -1)
        self.where[iz - self.iz0, ix - self.ix0] = np.arange(len(self.i))
        self.objects, self.plan = {}, dict(seed=self.t['seed'], at=self.t['at'], turn=self.t['turn'], views=[], people=[], trees=[])
        self.lights, self.halos, self.pools, self.flames, self.smokes = [], [], [], [], []
        self.floors = []                                                                 # [x0, x1, z0, z1, y] : quais et pontons où les lueurs se posent
        self.game = False                                                                # vrai dans jeu.py : maisons où l'on entre
        self.mirror = None                                                               # mirror(x, z) : la lanterne se reflète-t-elle dans l'eau ?

    def _world(self, x, z):
        a = self.t['turn']
        x, z = np.asarray(x, float), np.asarray(z, float)
        return self.t['at'][0] + x * np.cos(a) + z * np.sin(a), self.t['at'][1] - x * np.sin(a) + z * np.cos(a)

    def ground(self, x, z):
        """Hauteur du sol, comme le jeu la calcule (mélange des quatre points voisins)."""
        wx, wz = self._world(x, z)
        half = (self.ISLAND_N - 1) * self.ISLAND_CELL / 2
        fx = np.clip((wx + half) / self.ISLAND_CELL - self.ix0, 0, self.shape[1] - 1.001)
        fz = np.clip((wz + half) / self.ISLAND_CELL - self.iz0, 0, self.shape[0] - 1.001)
        ix, iz = fx.astype(int), fz.astype(int)
        tx, tz = fx - ix, fz - iz
        H = self.h[self.where]
        return (H[iz, ix] * (1 - tx) + H[iz, ix + 1] * tx) * (1 - tz) + (H[iz + 1, ix] * (1 - tx) + H[iz + 1, ix + 1] * tx) * tz

    def shape_ground(self, fn):
        """fn(x, z, h) -> nouvelles hauteurs."""
        self.h = np.asarray(fn(self.x, self.z, self.h), float)

    def clear_roads(self, radius, keep=lambda x, z: np.zeros(len(x), bool)):
        self.road = np.where((np.hypot(self.x, self.z) < radius) & ~keep(self.x, self.z), 99.0, self.road)

    def lane(self, points, half=1.6, n=40):
        """Chemin de terre : demi-largeur half ; le jeu en découpe le bord."""
        p = spline([(a, 0, b) for a, b in points], n)[:, (0, 2)]
        q = np.stack([self.x, self.z], 1)
        best = np.full(len(q), 99.0)
        for a, b in zip(p[:-1], p[1:]):
            d = b - a
            s = np.clip(((q - a) @ d) / max(d @ d, 1e-9), 0, 1)
            best = np.minimum(best, np.linalg.norm(q - a - s[:, None] * d, axis=1))
        self.road = np.minimum(self.road, best - half + 3.3)

    def yard(self, x, z, r):
        self.road = np.minimum(self.road, np.hypot(self.x - x, self.z - z) - r + 3.3)

    def put(self, bag, x=0.0, z=0.0, yaw=0.0, y=None, name=None, scale=1.0, sink=0.0, pitch=0.0, roll=0.0):
        """Pose un sac au sol (ou à la hauteur y). name : objet à part ; sans nom, il rejoint les objets de sa case de 14 m."""
        y = (float(self.ground(x, z)) if y is None else y) - sink
        key = name or 'divers_%d_%d' % (np.floor(x / 14), np.floor(z / 14))
        self.objects.setdefault(key, Bag()).merge(bag, (x, y, z), yaw, pitch, roll, scale)
        return y

    def view(self, name, start, to, fov=50, **more):
        self.plan['views'].append(dict(name=name, **{'from': list(map(float, start))}, to=list(map(float, to)), fov=fov, **more))

    def person(self, kind, x, z, yaw=0.0, variant=0, work='', y=None):
        self.plan['people'].append([kind, float(x), float(z), float(yaw), int(variant), work] + ([float(y)] if y is not None else []))

    def guest(self, kind, x, y, z, yaw=0.0, pose='bellow', **more):
        """Un dragon du jeu, tourné vers yaw, dans une attitude de dragon_view.gd ; il ne paraît que sur les vues guest=True."""
        self.plan.setdefault('guests', []).append(dict(kind=kind, at=[float(x), float(y), float(z)], yaw=float(yaw), pose=pose, more=more))

    def tree(self, kind, x, z, scale=1.0, yaw=0.0):
        self.plan['trees'].append([kind, float(x), float(z), float(yaw), float(scale)])

    # --- L'ombre des recoins -------------------------------------------------------------------------------------

    def indoors(self, v, n, k):
        """La clarté k des sommets d'une pièce où l'on entre : jeu.py la relève. Les planches n'en ont pas."""
        return k

    def shade(self, cell=0.20, strength=0.80, least=0.22, only=None):
        """Occlusion : le lieu en petits cubes, puis des cônes lancés depuis chaque sommet. only : ces objets seulement (et ce qui les entoure)."""
        wanted = {k: b for k, b in self.objects.items() if only is None or k in only}
        nom = lambda mat: mat.split('|')[0]                                                     # une matière peut porter un suffixe (../batiments/de_loin.py)
        parts = [(v, f, SPARSE.get(nom(mat), 1.0)) for bag in self.objects.values() for mat, ps in bag.mats.items() if nom(mat) not in AIRY for v, f, uv, c, n in ps]
        V = np.concatenate([v for bag in wanted.values() for ps in bag.mats.values() for v, *_ in ps])
        lo, hi = V.min(0) - 1.5, V.max(0) + 1.5
        if only is not None:
            parts = [q for q in parts if (q[0].max(0) > lo).all() and (q[0].min(0) < hi).all()]
        big = cell / 0.20                                                                    # de gros cubes : des cônes plus longs
        dims = np.ceil((hi - lo) / cell).astype(int) + 1
        occ = np.zeros(dims, np.float32)
        rng = np.random.default_rng(5)
        for v, f, full in parts:
            a, b, d = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
            area = np.linalg.norm(np.cross(b - a, d - a), axis=1) / 2 * full
            count = np.clip(np.ceil(area / (0.30 * cell ** 2)), 1, 4000).astype(int)
            who = np.repeat(np.arange(len(f)), count)
            r1, r2 = np.sqrt(rng.random(len(who))), rng.random(len(who))
            p = a[who] * (1 - r1)[:, None] + b[who] * (r1 * (1 - r2))[:, None] + d[who] * (r1 * r2)[:, None]
            k = np.floor((p - lo) / cell).astype(int)
            here = ((k >= 0) & (k < dims)).all(1)
            k, who = k[here], who[here]
            np.add.at(occ, (k[:, 0], k[:, 1], k[:, 2]), (area[who] / count[who] / cell ** 2).astype(np.float32))
        occ = np.minimum(occ, 1.0)
        gx, gz = np.meshgrid(lo[0] + (np.arange(dims[0]) + 0.5) * cell, lo[2] + (np.arange(dims[2]) + 0.5) * cell, indexing='ij')
        level = (self.ground(gx, gz) - lo[1]) / cell
        ys = np.arange(dims[1])[None, :, None]
        occ = np.maximum(occ, np.clip(level[:, None, :] - ys, 0, 1).astype(np.float32))
        occ = np.pad(occ, [(0, -d % 16) for d in occ.shape], mode='edge')
        mips = [occ]
        for _ in range(4):
            m = mips[-1]
            m = m.reshape(m.shape[0] // 2, 2, m.shape[1] // 2, 2, m.shape[2] // 2, 2).mean((1, 3, 5))
            mips.append(m)

        def sample(p, radius):
            k = min(4, max(0, int(round(math.log2(max(radius * 2 / cell, 1.0))))))
            q = (p - lo) / (cell * 2 ** k) - 0.5
            return ndimage.map_coordinates(mips[k], q.T, order=1, mode='nearest')

        for bag in wanted.values():
            for mat, ps in bag.mats.items():
                for index, (v, f, uv, c, n) in enumerate(ps):
                    n = unit(n)
                    a = unit(np.cross(n, np.where(np.abs(n[:, 1:2]) < 0.9, UP, (1.0, 0, 0))))
                    b = np.cross(n, a)
                    total = np.zeros(len(v))
                    for w, lean, turn_ in ((0.28, 0.0, 0.0), *((0.144, 1.05, k * 2 * np.pi / 5) for k in range(5))):
                        d = n * np.cos(lean) + (a * np.cos(turn_) + b * np.sin(turn_)) * np.sin(lean)
                        through = np.ones(len(v))
                        for far in (0.26, 0.50, 0.95, 1.8, 3.4):
                            through *= 1 - np.clip(sample(v + n * 0.10 * big + d * far * big, far * big * 0.42) * (0.9 if far < 1 else 0.7), 0, 1)
                        total += w * through
                    k = least + (1 - least) * np.clip(total / 0.80, 0, 1) ** 0.75
                    k = self.indoors(v, n, k)
                    if nom(mat) in ('lueur', 'vitre'):
                        k = np.ones(len(v))
                    k = 1 - strength * SOFT.get(nom(mat), 1.0) * (1 - k)
                    ps[index] = (v, f, uv, np.clip(c * k[:, None], 0, 1), n)
        return self

    # --- Écriture ---------------------------------------------------------------------------------------------------

    def write(self, folder, images, clear, extra=None):
        os.makedirs(folder, exist_ok=True)
        glb = os.path.join(folder, self.name + '.glb')
        save_glb(glb, self.objects)
        for bag in self.objects.values():
            self.lights += bag.lights
            self.halos += bag.halos
            self.pools += bag.pools
            self.flames += bag.flames
            self.smokes += bag.smokes
        moved = (np.abs(self.h - self.h0) > 1e-4) | (np.abs(self.road - self.road0) > 1e-4) | (np.abs(self.inland - self.inland0) > 1e-6)
        used = sorted({m for bag in self.objects.values() for m in bag.mats})
        num = lambda a: [round(float(v), 4) for v in a]

        def under(p):
            here = [f for f in self.floors if f[0] <= p[0] <= f[1] and f[2] <= p[2] <= f[3] and p[1] > f[4]]
            best = max(here, key=lambda f: f[4], default=None)
            return num((best[4], *best[:4])) if best else []
        plan = dict(self.plan, glb=os.path.abspath(glb), images=os.path.abspath(images), clear=clear,
                    paints={m: PAINTS[m] for m in used},
                    ground=dict(i=[int(k) for k in self.i[moved]], h=num(self.h[moved]), road=num(self.road[moved]), inland=num(self.inland[moved])),
                    pieces=[[key, 0, 0, 0, 0, 0, 0, 1] for key in self.objects],
                    lights=[[*num(l[:3]), l[3], *map(float, l[4:])] for l in self.lights],
                    halos=[[*num(h[:3]), h[3], float(h[4])] for h in self.halos],
                    pools=[[*num(p[:3]), p[3], float(p[4]), float(p[5]), *(num(p[6:7]) or under(p))] for p in self.pools],      # 7e valeur : dallage au-dessus du terrain
                    mirrors=[[*num(h[:3]), h[3], round(min(1.0, 0.42 * float(h[4])), 3)] for h in self.halos if self.mirror and h[1] > 0.3 and self.mirror(h[0], h[2])],
                    flames=[[*num(f[:3]), *map(float, f[3:])] for f in self.flames],
                    smokes=[[*num(s[:3]), *num(s[3:5])] for k, s in enumerate(self.smokes) if k % 3 != 1 or s[3] > 1.5], **(extra or {}))   # un foyer sur trois est froid
        path = os.path.join(folder, self.name + '.json')
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(plan, f)
        self.report()
        return path

    def report(self):
        count = {k: b.triangles() for k, b in self.objects.items()}
        big = {k: v for k, v in count.items() if not k.startswith('divers')}
        print('TRIANGLES total %d | %s | divers %d en %d morceaux' % (sum(count.values()), ' '.join('%s %d' % kv for kv in big.items()),
                                                                     sum(v for k, v in count.items() if k.startswith('divers')), len(count) - len(big)))
        by = {}
        for b in self.objects.values():
            for m, ps in b.mats.items():
                by[m] = by.get(m, 0) + sum(len(p[1]) for p in ps)
        print('  par matière :', ' '.join('%s %d' % kv for kv in sorted(by.items(), key=lambda kv: -kv[1])))
        print('  lumières %d halos %d taches %d flammes %d fumées %d' % tuple(map(len, (self.lights, self.halos, self.pools, self.flames, self.smokes))))


class Studio(Place):
    """Sol nu, sans l'île : juger une pièce en quelques secondes."""

    def __init__(self, name):
        self.name, self.objects = name, {}
        self.plan = dict(seed=1, at=[0, 0], turn=0, studio=True, views=[], people=[], trees=[])
        self.lights, self.halos, self.pools, self.flames, self.smokes, self.floors, self.mirror = [], [], [], [], [], [], None
        self.i = np.zeros(0, int)
        self.h = self.h0 = self.road = self.road0 = self.inland = self.inland0 = np.zeros(0)

    def ground(self, x, z):
        return np.zeros(np.broadcast(np.asarray(x), np.asarray(z)).shape)


def tangents(v, f, uv, n):
    """Tangentes pour les images de relief (vert vers le haut de l'image)."""
    e1, e2 = v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]
    d1, d2 = uv[f[:, 1]] - uv[f[:, 0]], uv[f[:, 2]] - uv[f[:, 0]]
    det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
    k = np.where(np.abs(det) > 1e-12, 1 / np.where(np.abs(det) > 1e-12, det, 1), 0)[:, None]
    tu = (e1 * d2[:, 1:] - e2 * d1[:, 1:]) * k
    tv = (e2 * d1[:, :1] - e1 * d2[:, :1]) * k
    T, B = np.zeros_like(v), np.zeros_like(v)
    for i in range(3):
        np.add.at(T, f[:, i], tu)
        np.add.at(B, f[:, i], tv)
    T = T - n * np.sum(T * n, 1, keepdims=True)
    bad = np.linalg.norm(T, axis=1) < 1e-9
    T[bad] = np.cross(n[bad], np.where(np.abs(n[bad][:, 1:2]) < 0.9, UP, (1.0, 0, 0)))
    T = unit(T)
    return np.concatenate([T, np.where(np.sum(np.cross(n, T) * -B, 1) < 0, -1.0, 1.0)[:, None]], 1)


def save_glb(path, objects):
    """Un nœud par objet, une surface par matière ; couleurs de sommets en espace linéaire."""
    blob, views, accs = bytearray(), [], []

    def push(array, kind, comp, target, bounds=False, norm=False):
        while len(blob) % 4:
            blob.append(0)
        data = array.tobytes()
        views.append(dict(buffer=0, byteOffset=len(blob), byteLength=len(data), target=target))
        blob.extend(data)
        acc = dict(bufferView=len(views) - 1, componentType=comp, count=len(array) if kind != 'SCALAR' else array.size, type=kind)
        if bounds:
            acc.update(min=[float(x) for x in array.min(0)], max=[float(x) for x in array.max(0)])
        if norm:
            acc['normalized'] = True
        accs.append(acc)
        return len(accs) - 1

    names = sorted({m for bag in objects.values() for m in bag.mats})
    meshes, nodes = [], []
    for key, bag in objects.items():
        prims = []
        for mat, parts in bag.mats.items():
            shift = np.cumsum([0] + [len(p[0]) for p in parts])
            v = np.concatenate([p[0] for p in parts])
            f = np.concatenate([p[1] + s for p, s in zip(parts, shift)])
            uv = np.concatenate([p[2] for p in parts])
            c = np.concatenate([p[3] for p in parts])
            n = unit(np.concatenate([p[4] for p in parts]))
            rgba = np.concatenate([np.clip(c, 0, 1) ** 2.2, np.ones((len(c), 1))], 1)
            prims.append(dict(attributes=dict(
                POSITION=push(v.astype('<f4'), 'VEC3', 5126, 34962, True), NORMAL=push(n.astype('<f4'), 'VEC3', 5126, 34962),
                TANGENT=push(tangents(v, f, uv, n).astype('<f4'), 'VEC4', 5126, 34962), TEXCOORD_0=push(uv.astype('<f4'), 'VEC2', 5126, 34962),
                COLOR_0=push((rgba * 65535 + 0.5).astype('<u2'), 'VEC4', 5123, 34962, norm=True)),
                indices=push(f.astype('<u4').ravel(), 'SCALAR', 5125, 34963), material=names.index(mat)))
        meshes.append(dict(name=key, primitives=prims))
        nodes.append(dict(name=key, mesh=len(meshes) - 1))
    doc = dict(asset=dict(version='2.0', generator='chantier.py'), scene=0, scenes=[dict(nodes=list(range(len(nodes))))], nodes=nodes, meshes=meshes,
               materials=[dict(name=m) for m in names], accessors=accs, bufferViews=views, buffers=[dict(byteLength=len(blob))])
    head = json.dumps(doc).encode()
    head += b' ' * (-len(head) % 4)
    while len(blob) % 4:
        blob.append(0)
    with open(path, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(head) + 8 + len(blob)))
        f.write(struct.pack('<II', len(head), 0x4E4F534A) + head)
        f.write(struct.pack('<II', len(blob), 0x004E4942) + bytes(blob))
