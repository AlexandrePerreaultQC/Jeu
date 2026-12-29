"""Atelier des golems de magma d'Opus : lave, braises, métal en fusion, maçonnerie, tôles rivetées,
outils de forge. S'ajoute aux outils des chevaliers (../chevalier) et des trolls (../troll).

Repère du jeu : y en haut, -z devant, mètres (avant le facteur de taille 2,45). Le bras a son
origine à l'épaule (0,60, 1,40), la jambe à la hanche (0,25, 0,70) ; la même maille sert des deux
côtés, sans miroir : les deux sont donc pareilles vues de gauche et de droite.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(os.path.dirname(HERE), 'chevalier')]
import numpy as np

import armurerie as R
import commun as C
import feu as B
import opus_atours as K
import opus_lib as L
import opus_matieres as M
import opus_peinture as T

F = np.float32
SOLE = -0.700                                     # le sol, vu de la hanche
FIRE = ((255, 214, 104), (246, 98, 16), (122, 14, 6))  # flamme : pied, corps, pointe
MOLTEN = ((26, 15, 14), (128, 16, 5), (238, 84, 14), (255, 196, 76))   # peau, sombre, vif, blanc


# --- Peinture de la matière en fusion ------------------------------------------------------------------

def heat(k, colors=MOLTEN):
    """Couleur d'une matière chaude : k de 0 (peau noire) à 1 (presque blanc)."""
    c = L.mix(colors[0], colors[1], L.step(0.02, 0.34, k))
    c = L.mix(c, colors[2], L.step(0.30, 0.68, k))
    return L.mix(c, colors[3], L.step(0.70, 1.0, k))


def lava(t, seed=0, size=1.0, hot=0.5, colors=MOLTEN):
    """Coulée : plaques de croûte noire qui dérivent, joints en fusion. hot : part découverte."""
    P = t.P / F(size)
    w = np.stack([L.pmap(lambda p, j=j: L.fbm(p, 6.0, 3, seed + j), P) for j in range(3)], 1)
    d1, d2, k = L.pmap(lambda p: L.cells(p, 8.5, seed + 4), P + 0.055 * w)
    e1, e2, _ = L.pmap(lambda p: L.cells(p, 24.0, seed + 5), P + 0.030 * w)
    n = L.pmap(lambda p: L.fbm(p, 17, 3, seed + 6), P)
    wide = 0.10 + 0.55 * hot
    v = L.step(wide, 0.0, d2 - d1 + 0.12 * n) * 0.92 + L.step(0.20, 0.02, e2 - e1) * 0.34 + 0.34 * (hot - 0.5) + 0.20 * n * hot
    v = np.maximum(v, L.step(0.62, 0.95, k + 0.25 * n) * hot)
    return heat(np.clip(v, 0, 1), colors), 0.010 * size * (1 - np.clip(v, 0, 1)) * 0.3


def coals(t, seed=0, size=1.0, colors=MOLTEN):
    """Lit de braises : charbons noirs à cendre grise, cœurs orangés, fond presque blanc."""
    P = t.P / F(size)
    d1, d2, k = L.pmap(lambda p: L.cells(p, 21, seed), P)
    n = L.pmap(lambda p: L.fbm(p, 48, 3, seed + 1), P)
    gap = L.step(0.20, 0.02, d2 - d1)
    v = np.clip(0.18 + 0.75 * L.step(0.35, 0.95, k + 0.30 * n) + 0.75 * gap + 0.12 * n, 0, 1)
    c = heat(v, colors)
    ash = L.step(0.15, 0.45, n + 0.5 * t.U) * L.step(0.55, 0.30, v)
    return L.mix(c, (112, 96, 90), ash * 0.55), -0.006 * size * gap


def molten(t, seed=0, colors=MOLTEN, skin=0.35):
    """Métal liquide : nappe claire, peau sombre qui se ride."""
    n = L.pmap(lambda p: L.fbm(p + 0.03 * np.stack([L.fbm(p, 14, 2, seed + j) for j in range(3)], 1), 13, 4, seed), t.P)
    r = L.pmap(lambda p: L.ridges(p, 20, 2, seed + 7), t.P)
    v = np.clip(0.88 - skin * L.step(-0.05, 0.45, n) - 0.30 * L.step(0.72, 0.95, r) + 0.10 * t.U, 0, 1)
    return heat(v, colors), 0.0006 * n


# --- Maçonnerie -------------------------------------------------------------------------------------------

def hashed(a, b, seed=0.0):
    return np.mod(np.sin(a * 12.9898 + b * 78.233 + seed * 3.7) * 43758.5453, 1.0).astype(F)


def bricks(a, y, around=30, high=0.042, joint=0.0050, long_=0.088, seed=0):
    """Appareil en panneresses autour d'un axe : a l'angle, y la hauteur. Rend (distance au joint,
    négative dans la brique ; numéro au hasard)."""
    row = np.floor(y / high)
    u = np.asarray(a) / math.tau * around + 0.5 * np.mod(row, 2) + 0.16 * hashed(row, 3.1, seed)
    col = np.floor(u)
    fx, fy = (u - col - 0.5) * long_, (y / high - row - 0.5) * high
    d = np.maximum(np.abs(fx) - (long_ - joint) / 2, np.abs(fy) - (high - joint) / 2)
    return d.astype(F), hashed(np.mod(col, around), row, seed)


def brick_paint(t, d, ident, seed=0, low=(74, 34, 27), high=(148, 72, 48), mortar=(104, 94, 84), soot=0.0):
    """Briques cuites : teintes d'une à l'autre, grain, éclats, joints creux, suie."""
    n = L.pmap(lambda p: L.fbm(p, 24, 4, seed + 1), t.P)
    g = L.pmap(lambda p: L.gnoise(p * 170, seed + 2), t.P) * t.fine(0.006)
    c = L.mix(low, high, np.clip(0.10 + 0.72 * ident + 0.45 * n, 0, 1))
    c = L.mix(c, (58, 38, 40), (ident > 0.80) * 0.60)                       # briques surcuites
    c = L.mix(c, (176, 128, 92), (ident < 0.10) * 0.45)
    c = c * (1 + 0.22 * g + 0.10 * n)[:, None]
    chip = L.step(0.30, 0.55, n + 14 * (d + 0.006))
    inside = L.step(0.0, -0.0030, d + 0.0020 * chip)
    c = L.mix(c * 0.80, c, L.step(-0.001, -0.008, d))
    c = L.mix(np.asarray(mortar, F) * (0.80 + 0.5 * n + 0.2 * g)[:, None], c, inside)
    h = 0.0050 * inside * (0.80 + 0.35 * ident) + 0.0010 * n
    c = L.mix(c, (20, 16, 16), np.clip(np.asarray(soot), 0, 1))
    return M.wear(t, c, edge=1.18, dirt=(24, 18, 17), grime=0.60, scale=0.45), h


# --- Fonte et tôle ----------------------------------------------------------------------------------------

def cast(t, low=(22, 21, 23), high=(82, 78, 78), seed=0, rust=0.10, edge=1.7, grain=1.0):
    """Fonte de fourneau : peau grenue, huilée, arêtes polies par les coups, rouille aux creux."""
    a = L.pmap(lambda p: L.fbm(p, 3.2, 4, seed + 1), t.P)
    b = L.pmap(lambda p: L.fbm(p, 17, 3, seed + 2), t.P)
    g = L.pmap(lambda p: L.gnoise(p * 120, seed + 3), t.P) * t.fine(0.008)
    c = L.mix(low, high, np.clip(0.42 + 0.55 * a + 0.22 * b + 0.25 * t.U, 0, 1))
    c = c * (1 + 0.14 * grain * g)[:, None]
    r = L.pmap(lambda p: L.fbm(p, 9, 4, seed + 5), t.P)
    w = L.step(0.42 - rust, 0.70 - rust, r - np.clip(t.C1, -60, 60) * 0.0035)
    c = L.mix(c, np.asarray((112, 54, 28), F) * (0.85 + 0.35 * b)[:, None], w * 0.80)
    c = L.mix(c, (12, 11, 12), np.clip(L.step(-5, -60, t.C1) * 0.70 + L.step(-2.5, -24, t.C2) * 0.35 + L.step(0.70, 0.30, t.O) * 0.40, 0, 0.92))
    c = L.mix(c, np.minimum(np.asarray(high, F) * edge + 14, 255), L.step(24, 110, t.C1) * 0.70)
    return c, 0.0010 * b + 0.0007 * grain * g


def glow_on(c, k, color=(168, 58, 14), keep=0.55):
    """Lueur reçue par une matière : k de 0 à 1."""
    k = np.clip(k, 0, 1)
    return L.mix(c, np.asarray(color, F) + c * keep, k)


def iron_swatch(low=(24, 23, 25), high=(92, 88, 88), seed=0, seam=0.0, rust=0.20):
    """Bande de fer : reflets en long, coups de marteau, bord clair. seam : pas des rivets peints."""
    def paint(t):
        n = L.fbm(t.P, 15, 3, seed)
        s = L.gnoise(np.stack([t.S * 14, t.V * 260, t.S * 0], 1).astype(F), seed + 1)
        c = L.mix(low, high, np.clip(0.48 + 0.5 * n + 0.20 * s, 0, 1))
        r = L.fbm(t.P, 34, 3, seed + 2)
        c = L.mix(c, (118, 58, 30), L.step(0.40 - rust, 0.72 - rust, r) * 0.70)
        return c, 0.0006 * n
    return paint


def red_hot(cold=(30, 28, 30), seed=0, start=0.35, colors=MOLTEN):
    """Tuile d'une barre rougie : froide au pied (v = 0), en fusion à la pointe."""
    def paint(u, v):
        n = L.gnoise(np.stack([np.cos(u * math.tau) * 2, np.sin(u * math.tau) * 2, v * 6], 1).astype(F), seed)
        k = L.step(start, 1.02, v + 0.10 * n)
        return L.mix(np.asarray(cold, F) * (1 + 0.3 * n)[:, None], heat(0.10 + 0.86 * k, colors), L.step(0.02, 0.22, k))
    return paint


def flame_tile(seed=0, colors=FIRE):
    return B.flame_tile(*colors, seed)


def eye_tile(core=(255, 236, 170), ring=(255, 122, 22), rim=(110, 12, 5)):
    """Œil de braise ; v : du regard vers l'arrière."""
    def paint(u, v):
        n = L.gnoise(np.stack([np.cos(u * math.tau) * 3, np.sin(u * math.tau) * 3, v * 9], 1).astype(F), 3)
        c = L.mix(core, ring, L.step(0.05, 0.24, v + 0.04 * n))
        return L.mix(c, rim, L.step(0.24, 0.58, v + 0.05 * n))
    return paint


# --- Pièces ----------------------------------------------------------------------------------------------------

def rivet(bag, mat, at, normal, r, sides=6, high=0.62):
    K.dome(bag, mat, at, normal, r, high, sides, 1)


def lathe(bag, mat, axis, profile, sides=16, up=None, wobble=0.0, start=0.0, reach=1.0):
    """Tour : axis, points (n, 3) de l'axe ; profile : rayon à chaque point. S le long, V autour."""
    P = np.asarray(axis, float)
    T_, N, D = L.frames(P, up)
    a = np.arange(sides) / sides * math.tau * reach + start
    r = np.asarray(profile, float)
    rows = [P[i] + r[i] * (1 + wobble * np.sin(a * 3 + i))[:, None] * (np.cos(a)[:, None] * N[i] + np.sin(a)[:, None] * D[i]) for i in range(len(P))]
    S = np.concatenate([[0], np.cumsum(np.hypot(np.linalg.norm(np.diff(P, axis=0), axis=1), np.diff(r)))])
    bag.grid(mat, np.array(rows), S, np.linspace(0, 1, sides + 1) * math.tau * float(np.max(r)), closed=True)
    return np.array(rows)


def ring(bag, mat, at, normal, r, thick, sides=18, tube=6, ref=0.0, up=(0.31, 0.2, 0.93)):
    """Anneau rond de fil épais."""
    n = L.unit(normal)
    u = L.unit(np.cross(n, up))
    v = np.cross(n, u)
    a = np.linspace(0, math.tau, sides + 1)[:-1]
    K.closed_tube(bag, mat, [np.asarray(at, float) + r * (math.cos(q) * u + math.sin(q) * v) for q in a], thick, tube, ref=ref)


def slab(bag, mat, outline, normal, thick, shift=(0.0, 0.0), rings=(1.0,)):
    """Planche découpée : outline (m, 3), vue de face depuis normal. Peinture : plan de la planche en
    mètres (S vers le bas, V à droite)."""
    O = np.asarray(outline, float)
    n = L.unit(normal)
    up = np.array([0, 1.0, 0]) - n * n[1]
    up = L.unit(up)
    side = np.cross(up, n)
    mid = O.mean(0)
    m = len(O)
    uv = lambda p: (float(-(p - mid) @ up) + shift[0], float((p - mid) @ side) + shift[1])
    for front in (1, -1):
        base = O + n * (thick / 2) * front
        V = np.concatenate([[base.mean(0)], base])
        faces = [(0, 1 + k, 1 + (k + 1) % m) for k in range(m)]
        f = faces[0]
        if (np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]) @ n) * front < 0:
            faces = [q[::-1] for q in faces]
        bag.add(mat, V, faces, [uv(V[i]) for q in faces for i in q])
    a, b = O + n * thick / 2, O - n * thick / 2
    V = np.concatenate([a, b])
    faces = [(k, m + k, m + (k + 1) % m, (k + 1) % m) for k in range(m)]
    f = faces[0]
    out = V[f[0]] - mid
    if np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[1]]) @ (out - n * (out @ n)) < 0:
        faces = [q[::-1] for q in faces]
    bag.add(mat, V, faces, [uv(V[i]) for q in faces for i in q])


def tools(bag, spots, wood='bois_manche', metal='metal_outil'):
    """Outils accrochés : (genre, crochet, direction du bas, dehors, longueur)."""
    for kind, at, way, out, ln in spots:
        at, d, o = np.asarray(at, float), L.unit(way), L.unit(out)
        s = np.cross(d, o)
        ring(bag, metal, at, s, 0.0140, 0.0040, 9, 4, ref=0.012)
        p = at + d * 0.012
        if kind == 'marteau':
            L.tube(bag, wood, [p, p + d * ln * 0.5, p + d * ln], [0.0105, 0.0125, 0.0115], 6, up=o, ref=0.0125)
            q = p + d * ln * 0.93
            L.tube(bag, metal, [q - s * 0.056, q - s * 0.050, q + s * 0.022, q + s * 0.062], [0.0190, 0.0235, 0.0200, 0.0060], 4, up=o, ref=0.012)
        elif kind == 'pince':
            for e in (-1, 1):
                L.tube(bag, metal, [p + s * 0.020 * e, p + d * ln * 0.45 + s * 0.012 * e, p + d * ln * 0.66, p + d * ln * 0.82 - s * 0.030 * e, p + d * ln - s * 0.004 * e], [0.0070, 0.0085, 0.0100, 0.0085, 0.0060], 5, n=9, up=o, ref=0.012)
            rivet(bag, metal, p + d * ln * 0.66 + o * 0.008, o, 0.0100)
        else:                                                               # tisonnier
            L.tube(bag, metal, [p, p + d * ln * 0.6, p + d * ln * 0.94, p + d * ln * 1.0 + o * 0.022], [0.0068, 0.0075, 0.0070, 0.0020], 5, up=s, ref=0.012)
            ring(bag, metal, p + d * 0.030, o, 0.0180, 0.0050, 9, 4, ref=0.012)


# --- Volumes -------------------------------------------------------------------------------------------------

def drum(f, c, axis, half, r, k=0.004, op='add', soft=0.004):
    """Cylindre à bouts plats dans un volume : axis, son axe ; half, sa demi-longueur."""
    c, n = np.asarray(c, F), L.unit(axis).astype(F)

    def fn(X, Y, Z):
        X, Y, Z = X - c[0], Y - c[1], Z - c[2]
        a = X * n[0] + Y * n[1] + Z * n[2]
        d = np.sqrt(np.maximum(X * X + Y * Y + Z * Z - a * a, 0))
        u, v = np.abs(a) - F(half - soft), d - F(r - soft)
        return (np.minimum(np.maximum(u, v), 0) + np.sqrt(np.maximum(u, 0) ** 2 + np.maximum(v, 0) ** 2) - F(soft)).astype(F)
    ext = np.abs(n) * half + np.sqrt(np.maximum(1 - n * n, 0)) * r + k + 0.012
    f.shape(fn, c - ext, c + ext, k, op)


def gear(f, c, r, half, teeth=12, hub=0.45):
    """Roue dentée d'axe x : disque creusé, moyeu, dents carrées."""
    c = np.asarray(c, float)
    drum(f, c, (1, 0, 0), half, r)
    s = 1 if c[0] >= 0 else -1
    drum(f, c + (s * half, 0, 0), (1, 0, 0), half * 0.45, r * 0.78, 0.003, 'cut')
    drum(f, c + (s * half * 0.35, 0, 0), (1, 0, 0), half, r * hub)
    for k in range(teeth):
        a = math.tau * (k + 0.5) / teeth
        f.box(c + (0, r * 1.05 * math.cos(a), r * 1.05 * math.sin(a)), (half, r * 0.13, r * 0.125), 0.003, 0.003, (-a, 0, 0))


# --- Runes ----------------------------------------------------------------------------------------------------
# Traits droits dans une case de hauteur 1 centrée sur l'origine. Des lettres de l'ancien futhark, sauf o, s, t et z :
# des groupes haineux se sont emparés des vraies, celles-ci sont inventées (de même dans armes/dessin.py). Ne pas les remettre.

RUNES = {
    'f': (((-0.14, -0.5), (-0.14, 0.5)), ((-0.14, 0.02), (0.24, 0.40)), ((-0.14, -0.26), (0.24, 0.12))),
    'a': (((-0.14, -0.5), (-0.14, 0.5)), ((-0.14, 0.50), (0.22, 0.22)), ((-0.14, 0.18), (0.22, -0.10))),
    'th': (((-0.14, -0.5), (-0.14, 0.5)), ((-0.14, 0.28), (0.20, 0.02), (-0.14, -0.24))),
    'r': (((-0.16, -0.5), (-0.16, 0.5)), ((-0.16, 0.50), (0.18, 0.24), (-0.16, 0.0), (0.22, -0.5))),
    'k': (((0.18, 0.36), (-0.16, 0.0), (0.18, -0.36)),),
    'n': (((0.0, -0.5), (0.0, 0.5)), ((-0.22, 0.16), (0.22, -0.14))),
    'i': (((0.0, -0.5), (0.0, 0.5)),),
    'j': (((-0.02, 0.36), (-0.22, 0.14), (-0.02, -0.08)), ((0.02, 0.08), (0.22, -0.14), (0.02, -0.36))),
    's': (((-0.16, 0.5), (0.18, 0.22), (-0.16, -0.06), (-0.16, -0.5)),),
    't': (((-0.25, -0.5), (0.0, 0.5), (0.25, -0.5)), ((-0.125, 0.0), (0.25, 0.24))),
    'e': (((-0.24, -0.5), (-0.24, 0.5), (0.0, 0.16), (0.24, 0.5), (0.24, -0.5)),),
    'm': (((-0.24, -0.5), (-0.24, 0.5), (0.24, 0.06)), ((0.24, -0.5), (0.24, 0.5), (-0.24, 0.06))),
    'l': (((-0.10, -0.5), (-0.10, 0.5), (0.20, 0.18)),),
    'd': (((-0.26, -0.5), (-0.26, 0.5), (0.26, -0.5), (0.26, 0.5), (-0.26, -0.5)),),
    'o': (((0.0, -0.5), (0.24, 0.0), (0.0, 0.5), (-0.24, 0.0), (0.0, -0.5)),),
    'z': (((0.0, 0.5), (0.0, 0.0)), ((-0.25, -0.5), (0.0, 0.0), (0.25, -0.5))),
    'h': (((-0.20, -0.5), (-0.20, 0.5)), ((0.20, -0.5), (0.20, 0.5)), ((-0.20, 0.16), (0.20, -0.16))),
    'u': (((-0.20, -0.5), (-0.20, 0.5), (0.20, 0.10), (0.20, -0.5)),),
}


def runes(word, place, high, gap=0.78, n=9):
    """Traits d'un mot ; place(u, v) : point de la surface à u mètres le long du bandeau, v en
    hauteur. Rend des lignes de points."""
    lines = []
    for i, name in enumerate(word):
        u0 = (i - (len(word) - 1) / 2) * high * gap
        for stroke in RUNES[name]:
            q = L.spline(np.array(stroke, float), n) if len(stroke) == 2 else np.concatenate([np.linspace(a, b, 6)[:-1] for a, b in zip(stroke, stroke[1:])] + [np.array(stroke[-1:])])
            lines.append(np.array([place(u0 + x * high, y * high) for x, y in q], float))
    return lines


def rune_paint(t, c, lines, width=0.0045, fire=0.78, halo=0.030, color=(190, 66, 14)):
    """Runes creusées où le feu couve : cœur clair, bord noir, halo sur la matière."""
    d = R.near_lines(t.P, lines, halo * 1.2)
    c = glow_on(c, L.step(halo, width, d) * 0.45, color, 0.60)
    c = L.mix(c, (14, 9, 9), L.step(width * 1.9, width * 1.35, d) * 0.85)
    return L.mix(c, heat(np.clip(fire + 0.20 * L.step(width, 0, d), 0, 1)), L.step(width * 1.25, width * 0.75, d))


def twisted(P, strands, pitch=0.052, lobes=4):
    """Fer torsadé : (part couverte, creux entre les brins de 0 à 1) pour des mèches (ligne, rayon)."""
    on, wave, best = np.zeros(len(P), F), np.zeros(len(P), F), np.full(len(P), 9.0, F)
    for line, r in strands:
        line = np.asarray(line, F)
        m = np.nonzero(np.all((P > line.min(0) - 0.05) & (P < line.max(0) + 0.05), 1))[0]
        if not len(m):
            continue
        d, s = L.seg_dist(P[m], line)
        near = d < best[m]
        T_, N, D = L.frames(line)
        q = np.clip(np.searchsorted(L.arc_length(line), s), 0, len(line) - 1)
        o = P[m] - line[q]
        a = np.arctan2((o * D[q]).sum(1), (o * N[q]).sum(1))
        w = 0.5 + 0.5 * np.cos(a * lobes + s / pitch * math.tau)
        i = m[near]
        best[i] = d[near]
        on[i] = L.step(r * 1.55, r * 1.15, d[near])
        wave[i] = w[near]
    return on, wave
