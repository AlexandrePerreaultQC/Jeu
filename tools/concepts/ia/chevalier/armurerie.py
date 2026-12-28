"""Armurerie des chevaliers maudits d'Opus : mailles, plaques d'acier, poings gantés, fêlures,
mufles de lion, lettres gothiques. S'ajoute à l'atelier des boss à taille d'homme
(../sorcier/commun.py) et aux outils des trolls (../troll/opus_*.py).

Repère du jeu : y en haut, -z devant, mètres. Le bras a son origine à l'épaule, la jambe à la
hanche ; la même maille sert des deux côtés, sans miroir.
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(os.path.dirname(HERE), 'sorcier')]
import numpy as np

import commun as C
import opus_anatomie as A
import opus_atours as K
import opus_lib as L
import opus_matieres as M
import opus_peinture as T

F = np.float32
GRIP, HAFT = A.GRIP, A.HAFT                       # poignée de l'épée dans le poing
LAY = ((1, 0, 0), (0, 0, 1), (0, -1, 0))          # une arme modelée debout, rangée couchée
SOLE = -0.850                                     # le sol, vu de la hanche


# --- Motifs peints -----------------------------------------------------------------------------------

def mail(u, v, pitch=0.0105):
    """Cotte de mailles dépliée (u en travers, v la hauteur, mètres) : (relief 0 à 1, numéro
    d'anneau au hasard). Chaque rang chevauche le suivant et penche à l'inverse de son voisin."""
    px, py = pitch, pitch * 0.60
    row = np.floor(v / py)
    best, ident = np.zeros(len(u), F), np.zeros(len(u), F)
    for dj in (-1, 0, 1, 2):
        j = row + dj
        odd = np.mod(j, 2)
        i0 = np.floor(u / px - 0.5 * odd)
        for di in (0, 1):
            i = i0 + di
            dx = u / px - i - 0.5 * odd
            dy = v / py - j
            r = np.sqrt((dx / 0.60) ** 2 + (dy / 1.04) ** 2)
            w = np.sqrt(np.clip(1 - ((r - 1) / 0.30) ** 2, 0, 1))
            z = w * (0.70 + 0.20 * np.clip(-dy, -1, 1) + 0.16 * dx * (2 * odd - 1))
            m = z > best
            best = np.where(m, z, best)
            ident = np.where(m, np.mod(np.sin(i * 12.9898 + j * 78.233) * 43758.5453, 1.0), ident)
    return best.astype(F), ident.astype(F)


def blackletter(x, y, lines, height, seed=1, gap=1.9):
    """Lettres gothiques inventées : jambages brisés, déliés en losange. x, y : plan de la pierre ;
    lines : (milieu, hauteur du bas, demi-largeur) de chaque ligne. Part gravée (0 à 1)."""
    out = np.zeros(len(x), F)
    pen = height * 0.155
    for n, (cx, y0, half) in enumerate(lines):
        m = np.nonzero((np.abs(x - cx) < half) & (y > y0 - height * 0.55) & (y < y0 + height * 1.65))[0]
        if len(m) == 0:
            continue
        g = random.Random(seed * 97 + n)
        strokes, at = [], -half + pen
        while at < half - pen * 4:
            word = g.randint(2, 6)
            for _ in range(word):
                legs = g.choice((1, 2, 2, 2, 3))
                for k in range(legs):
                    top = height * (1.55 if g.random() < 0.13 else 1.0)
                    low = -height * (0.45 if g.random() < 0.09 else 0.0)
                    b = at + k * pen * 2.15
                    strokes.append(((b, low + pen * 0.9), (b, top - pen * 0.9), pen))
                    for q, s in ((top - pen * 0.5, 1), (low + pen * 0.5, 1)):  # pieds en losange
                        strokes.append(((b - pen * 0.55, q + pen * 0.45 * s), (b + pen * 0.75, q - pen * 0.45 * s), pen * 0.92))
                    if k and g.random() < 0.55:
                        q = height * g.choice((0.94, 0.52, 0.06))
                        strokes.append(((b - pen * 2.0, q), (b, q + pen * 0.5), pen * 0.42))
                at += legs * pen * 2.15 + pen * 1.05
                if at > half - pen * 3:
                    break
            at += pen * gap
        p = np.stack([x[m] - cx, y[m] - y0], 1)
        d = np.full(len(m), 9.0, F)
        for a, b, w in strokes:
            a, b = np.array(a), np.array(b)
            ab = b - a
            t_ = np.clip((p - a) @ ab / float(ab @ ab), 0, 1)
            q = np.abs(p - a - t_[:, None] * ab)
            d = np.minimum(d, np.maximum(q[:, 0], q[:, 1] * 0.8) / (w * 0.5))
        out[m] = np.maximum(out[m], L.step(1.25, 0.75, d))
    return out


def cross_pattee(x, y, r, waist=0.16, flare=0.46):
    """Croix pattée de rayon r : distance signée approchée (négative dedans)."""
    ax, ay = np.abs(x), np.abs(y)
    long_, wide = np.maximum(ax, ay), np.minimum(ax, ay)
    edge = r * (waist + (flare - waist) * np.clip(long_ / r, 0, 1) ** 1.6)
    return np.maximum(wide - edge, long_ - r * (1.0 - 0.10 * (1 - np.clip(wide / (r * flare), 0, 1) ** 2)))


def quatrefoil(x, y, r):
    """Quadrilobe de rayon r : distance signée approchée."""
    ax, ay = np.abs(x), np.abs(y)
    a = np.minimum(np.hypot(ax - r * 0.48, ay), np.hypot(ax, ay - r * 0.48)) - r * 0.50
    return a


def heater(x, y, half, high):
    """Écu : (0, 0) au milieu du bord du haut, pointe à -high. Distance signée approchée."""
    q = np.clip(-y / high, 0, 1.2)
    edge = half * np.sqrt(np.clip(1 - np.clip((q - 0.30) / 0.72, 0, 1) ** 2.0, 0, 1))
    return np.maximum((np.abs(x) - edge) * 0.8, y)


# --- Fêlures ---------------------------------------------------------------------------------------------

def fracture(field, start, way, length, seed=1, pace=0.024, jag=0.62, branch=0.30, depth=1):
    """Fêlure qui court sur un volume : ligne brisée, avec des branches plus courtes."""
    g = random.Random(seed)
    p = field.settle(np.asarray(start, float)[None])[0]
    way = L.unit(way)
    pts, out, s, side_ = [p], [], 0.0, 1
    while s < length:
        n = field.normal(p[None], 0.012)[0].astype(float)
        w = L.unit(way - n * (way @ n))
        side = np.cross(n, w)
        a = side_ * g.uniform(0.15, 1.0) * jag
        side_ = -side_ if g.random() < 0.72 else side_
        d = pace * g.uniform(0.55, 1.5)
        q = field.settle((p + (w * math.cos(a) + side * math.sin(a)) * d)[None])[0]
        if np.linalg.norm(q - p) > 2.5 * d:
            break
        pts.append(q)
        if depth and s > pace and g.random() < branch:
            b = g.choice((-1, 1)) * g.uniform(0.6, 1.1)
            out += fracture(field, q, w * math.cos(b) + side * math.sin(b), (length - s) * g.uniform(0.25, 0.55), g.randrange(9999), pace * 0.8, jag, branch, depth - 1)
        p = q
        s += d
    return [np.array(pts)] + out


def near_lines(P, lines, reach=0.03):
    """Distance de chaque point à la fêlure la plus proche (9 au-delà de reach)."""
    d = np.full(len(P), 9.0, F)
    for line in lines:
        m = np.nonzero(np.all((P > line.min(0) - reach) & (P < line.max(0) + reach), 1))[0]
        if len(m):
            d[m] = np.minimum(d[m], L.seg_dist(P[m], line)[0])
    return d


def veins(bag, mat, field, lines, r=0.0030, lift=0.0004, sides=3, pace=0.0):
    """Trait de lumière au fond des fêlures, plus fin vers le bout."""
    for line in lines:
        if len(line) < 3:
            continue
        P = field.settle(line, lift)
        if pace:
            P = K.resample(P, max(int(L.arc_length(P)[-1] / pace), 3))
        t = np.linspace(0, 1, len(P))
        L.tube(bag, mat, P, r * (0.35 + 0.65 * np.sqrt(np.clip(1 - t, 0, 1))) * np.interp(t, (0, 0.06, 1), (0.6, 1, 1)), sides, up=field.normal(P, 0.02).astype(float), flat=1.2)


# --- Poing ganté, l'épée au creux -----------------------------------------------------------------------

def fist(f, r=0.0185, bar=0.0205):
    """Poing d'homme en gantelet, presque pareil vu des deux côtés ; rend le repère des doigts."""
    return A.fist(f, r=r, bar=bar, palm=0.96, knuckle=1.10)


def knuckles(info):
    """Milieu des phalanges, sur le dessus du poing : (point, dehors) par doigt."""
    d, w, R, span = info['d'], info['w'], info['R'], info['span']
    out = []
    for k in range(4):
        s = (1.5 - k) * span
        for deg in (100, 32):
            a = math.radians(deg)
            o = np.array([1.0, 0, 0]) * math.sin(a) - w * math.cos(a)
            out.append((GRIP + d * s + o * (R * 1.08 + info['r']), o))
    return out


# --- Plaques d'armure paramétrées ----------------------------------------------------------------------------

def plate(bag, mat, P, thick=0.005, bead=0.0, sides='tblr', shift=0.0, inner=True, flip=False):
    """Plaque : P (n, m, 3), face du dehors, lignes de haut en bas. bead : bourrelet du bord, sur
    les côtés de sides (t haut, b bas, l gauche, r droite). S : le long (m), V : en travers (m)."""
    P = np.asarray(P, float)

    def widen(P, low, high):
        """Ajoute deux rangs près de chaque bord à bourrelet (premier axe)."""
        rows, lift = [P[k] for k in range(len(P))], [0.0] * len(P)
        for on, a, b in ((low, 0, 1), (high, -1, -2)):
            if not on:
                continue
            e = P[b] - P[a]
            ln = np.maximum(np.linalg.norm(e, axis=1, keepdims=True), 1e-6)
            near = P[a] + e * np.minimum(bead * 0.95 / ln, 0.40)
            far = P[a] + e * np.minimum(bead * 1.9 / ln, 0.75)
            if a == 0:
                rows[1:1], lift[1:1] = [near, far], [1.0, 0.0]
                lift[0] = 0.35
            else:
                rows[-1:-1], lift[-1:-1] = [far, near], [0.0, 1.0]
                lift[-1] = 0.35
        return np.stack(rows), np.array(lift)
    lu, lv = np.zeros(P.shape[0]), np.zeros(P.shape[1])
    if bead:
        P, lu = widen(P, 't' in sides, 'b' in sides)
        Q, lv = widen(P.transpose(1, 0, 2), 'l' in sides, 'r' in sides)
        P = Q.transpose(1, 0, 2)
    n, m = P.shape[:2]
    N = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0))
    N = L.unit(N) * (-1 if flip else 1)
    out = P + N * (np.maximum(lu[:, None], lv[None]) * bead)[..., None]
    mid = P[:, m // 2]
    S = np.repeat(L.arc_length(mid)[:, None], m, 1) + shift
    row = P[n // 2]
    V = L.arc_length(row)
    V = V - V[-1] / 2
    order = slice(None) if flip else slice(None, None, -1)                   # faces tournées vers N
    bag.nappe(mat, out[:, order], S[:, order], V[order])
    under = P - N * thick
    if inner:                                                                 # l'envers : une ligne et une colonne sur deux
        i, j = np.unique([0, n // 2, n - 1]), np.unique(np.append(np.arange(0, m, 2), m - 1))
        j = j[order]
        bag.nappe(mat, under[np.ix_(i, j)][:, ::-1], S[np.ix_(i, j)][:, ::-1], V[j][::-1])
    edge = [(out[0], under[0], S[0], V, 0), (out[-1], under[-1], S[-1], V, 1), (out[:, 0], under[:, 0], S[:, 0], V[0], 2), (out[:, -1], under[:, -1], S[:, -1], V[-1], 3)]
    for a, b, s, v, k in edge:
        turn_ = (k in (0, 3)) != flip
        q = np.stack([a, b], 1)
        if k < 2:  # bords du haut et du bas : V court le long
            verts = q.reshape(-1, 3)
            faces, uv = [], []
            for i in range(len(a) - 1):
                f_ = (2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2)
                c = {2 * i: (s[i], v[i]), 2 * i + 1: (s[i] + 0.003, v[i]), 2 * i + 3: (s[i + 1] + 0.003, v[i + 1]), 2 * i + 2: (s[i + 1], v[i + 1])}
                f_ = f_ if turn_ else f_[::-1]
                faces.append(f_)
                uv += [c[x] for x in f_]
            bag.add(mat, verts, faces, uv, np.repeat(s, 2))
        else:
            verts = q.reshape(-1, 3)
            faces, uv = [], []
            for i in range(len(a) - 1):
                f_ = (2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2)
                c = {2 * i: (s[i], v), 2 * i + 1: (s[i], v * 0.97), 2 * i + 3: (s[i + 1], v * 0.97), 2 * i + 2: (s[i + 1], v)}
                f_ = f_ if turn_ else f_[::-1]
                faces.append(f_)
                uv += [c[x] for x in f_]
            bag.add(mat, verts, faces, uv, np.repeat(s, 2))
    return out, N


# --- Mufle de lion ----------------------------------------------------------------------------------------------

def lion(step=0.0024, seed=2):
    """Mufle de lion d'armurier, face vers -z, demi-largeur 0,11 avec sa crinière."""
    f = L.Field(L.ticks(-0.135, 0.135, step), L.ticks(-0.145, 0.140, step), L.ticks(-0.112, 0.062, step))
    g = random.Random(seed)
    for ring_, (r0, r1, count, back, fat) in enumerate(((0.058, 0.122, 17, 0.022, 0.0160), (0.050, 0.098, 14, -0.002, 0.0145))):  # crinière
        for k in range(count):
            a = math.tau * (k + 0.5 * ring_) / count + g.uniform(-0.06, 0.06)
            u, v = np.array([math.sin(a), math.cos(a), 0]), np.array([math.cos(a), -math.sin(a), 0])
            s = 1 if math.sin(a) > 0 else -1
            end = r1 * g.uniform(0.90, 1.08) * (1.06 if math.cos(a) < 0 else 0.94)
            f.path([u * r0 + (0, 0, back - 0.008), u * (r0 * 0.45 + end * 0.55) + v * s * 0.012 + (0, 0, back - 0.004), u * end * 0.94 + v * s * 0.004 + (0, 0, back + 0.010), u * end + v * s * -0.010 + (0, 0, back + 0.022)], [fat, fat * 1.05, fat * 0.62, 0.0030], 0.004, 14)
    f.ell((0, 0.004, 0.006), (0.064, 0.068, 0.056), 0.012)
    f.ell((0, -0.028, -0.044), (0.036, 0.029, 0.040), 0.016)
    f.path([(0, 0.044, -0.042), (0, 0.006, -0.062), (0, -0.012, -0.082)], [0.019, 0.0145, 0.0150], 0.010, 16)
    f.ell((0, -0.015, -0.090), (0.0175, 0.0100, 0.0090), 0.004)
    f.ell((0.018, -0.034, -0.077), (0.0205, 0.0155, 0.0150), 0.006, both=True)
    f.ell((0, -0.062, -0.054), (0.022, 0.015, 0.024), 0.009)
    f.path([(-0.040, -0.052, -0.046), (-0.018, -0.049, -0.080), (0, -0.043, -0.092), (0.018, -0.049, -0.080), (0.040, -0.052, -0.046)], [0.0030, 0.0060, 0.0050, 0.0060, 0.0030], 0.003, 24, 'cut')
    f.path([(0, -0.022, -0.100), (0, -0.040, -0.096)], [0.0022, 0.0022], 0.003, 6, 'cut')
    f.path([(0.008, 0.024, -0.060), (0.028, 0.038, -0.056), (0.054, 0.022, -0.034)], [0.0090, 0.0115, 0.0070], 0.007, 14, both=True)
    f.ell((0.029, 0.015, -0.062), (0.0145, 0.0085, 0.0130), 0.004, (0, 0.2, 0.25), 'cut', both=True)
    f.ell((0.029, 0.014, -0.047), (0.0095, 0.0090, 0.0100), 0.001, both=True)
    f.ell((0.047, -0.014, -0.032), (0.021, 0.026, 0.022), 0.012, both=True)
    f.ell((0.058, 0.060, -0.014), (0.0185, 0.0200, 0.0110), 0.006, (0, 0, -0.5), both=True)
    f.ell((0.060, 0.062, -0.027), (0.0105, 0.0125, 0.0080), 0.004, (0, 0, -0.5), 'cut', both=True)
    for k in range(3):  # plis du museau et moustaches gravées
        f.stroke([(0.014 + 0.006 * k, 0.006 - 0.004 * k, -0.072), (0.024 + 0.007 * k, -0.010 - 0.004 * k, -0.066), (0.030 + 0.007 * k, -0.022 - 0.005 * k, -0.058)], 0.0036, 0.0022, 0.0008, n=12, both=True)
    f.stroke([(0, 0.066, -0.052), (0, 0.044, -0.064)], 0.005, 0.003, 0.001, n=8)
    return f


# --- Aciers -----------------------------------------------------------------------------------------------------

def steel(t, low, high, seed=0, polish=1.0, scratch=1.0, rust=0.0, soot=(18, 18, 22), tint=None, edge=1.45, hammer=0.4):
    """Acier d'armure : larges reflets doux, martelage, rayures, coulées sombres dans les joints,
    arêtes polies. rust : part de piqûres ; tint : reflet bleui ou doré, en grandes plages."""
    P = t.P
    a = L.pmap(lambda p: L.fbm(p, 4.5, 4, seed + 1), P)
    b = L.pmap(lambda p: L.fbm(p, 26, 3, seed + 2), P)
    k = 0.46 + 0.55 * a + 0.16 * b + 0.30 * polish * np.clip(t.U, -0.5, 1)
    c = L.mix(low, high, np.clip(k, 0, 1))
    if tint is not None:
        c = L.mix(c, tint, L.step(0.0, 0.5, L.pmap(lambda p: L.fbm(p, 6.5, 3, seed + 3), P)) * 0.45)
    d1, _, _ = L.pmap(lambda p: L.cells(p, 46, seed + 4), P)
    dent = L.step(0.80, 0.10, d1) * hammer
    h = -0.0009 * dent
    for q, (fx, fy) in enumerate(((36, 320), (300, 44))):
        s = L.pmap(lambda p: L.gnoise(p, seed + 5 + q), np.stack([P[:, 0] * fx + P[:, 1] * fy, P[:, 1] * fx - P[:, 0] * fy, P[:, 2] * 70], 1).astype(F))
        on = L.step(0.60, 0.80, s) * scratch
        c = L.mix(c, np.minimum(c * 1.45 + 16, 255), on * 0.32)
    if rust:
        r = L.pmap(lambda p: L.fbm(p, 21, 4, seed + 8), P)
        w = L.step(0.34 - rust * 0.55, 0.60 - rust * 0.45, r - np.clip(t.C1, -200, 200) * 0.0009)
        grain = L.pmap(lambda p: L.gnoise(p * 280, seed + 9), P)
        red = np.asarray((122, 62, 32), F) * (0.80 + 0.40 * L.step(-0.4, 0.5, b))[:, None]
        c = L.mix(c, red * (1 + 0.28 * grain)[:, None], w * 0.88)
        h = h + w * (0.0004 + 0.0004 * grain)
    c = L.mix(c, soot, np.clip(L.step(-14, -170, t.C1) * 0.70 + L.step(-6, -60, t.C2) * 0.35 + L.step(0.70, 0.30, t.O) * 0.40, 0, 0.92))
    c = L.mix(c, np.minimum(np.asarray(high, F) * edge + 12, 255), L.step(55, 250, t.C1) * 0.75)
    return c, h


def engraved(t, c, h, on, dark=(24, 20, 18), gilt=None, depth=0.0011):
    """Gravure à l'eau-forte là où on vaut 1 ; gilt : (sombre, clair) si elle est dorée."""
    on = np.clip(on, 0, 1)
    if gilt is None:
        return L.mix(c, dark, on * 0.80), h - depth * on
    n = L.pmap(lambda p: L.fbm(p, 60, 3, 71), t.P)
    worn = L.step(-0.60, -0.15, L.pmap(lambda p: L.fbm(p, 24, 3, 72), t.P))
    g = L.mix(gilt[0], gilt[1], np.clip(0.50 + 0.6 * n + 0.30 * t.U, 0, 1))
    return L.mix(c, g, on * (0.35 + 0.65 * worn)), h + depth * 0.6 * on


def cross_outline(r, waist=0.16, flare=0.46, n=9):
    """Contour de cross_pattee : une ligne (x, y) par branche, d'un creux au suivant."""
    w = waist * 1.12
    side = [(waist + (flare - waist) * q ** 1.6, q) for q in np.linspace(w, 1.0, n)]
    end = [(x, 1.0 - 0.10 * (1 - (x / flare) ** 2)) for x in np.linspace(flare, -flare, n)][1:-1]
    arm = np.array(side + end + [(-x, y) for x, y in side[::-1]]) * r
    out = []
    for k in range(4):
        c, s = math.cos(k * math.pi / 2), math.sin(k * math.pi / 2)
        out.append(arm @ np.array([[c, s], [-s, c]]))
    return out


def orb(bag, mat, at, r, up=(0, 1, 0), rows=6, sides=10, squash=1.0):
    """Boule fermée par un seul point à chaque pôle : un anneau, même minuscule, y laisse un point
    sombre qui se voit au milieu d'un œil qui luit."""
    n = L.unit(up)
    u = L.unit(np.cross(n, [0.31, 0.2, 0.93]))
    w = np.cross(n, u)
    a = np.arange(sides) / sides * math.tau
    at = np.asarray(at, float)
    P = [at + n * r * squash]
    for b in np.linspace(0, math.pi, rows + 1)[1:-1]:
        P += list(at + n * r * squash * math.cos(b) + r * math.sin(b) * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w))
    P.append(at - n * r * squash)
    faces, uvs, last = [], [], len(P) - 1
    at_ = lambda i, k: 1 + (i - 1) * sides + k % sides
    for k in range(sides):
        v = k / sides, (k + 0.5) / sides, (k + 1) / sides
        faces.append((0, at_(1, k), at_(1, k + 1)))
        uvs += [(0.0, v[1]), (1 / rows, v[0]), (1 / rows, v[2])]
        for i in range(1, rows - 1):
            faces.append((at_(i, k), at_(i + 1, k), at_(i + 1, k + 1), at_(i, k + 1)))
            uvs += [(i / rows, v[0]), ((i + 1) / rows, v[0]), ((i + 1) / rows, v[2]), (i / rows, v[2])]
        faces.append((at_(rows - 1, k), last, at_(rows - 1, k + 1)))
        uvs += [((rows - 1) / rows, v[0]), (1.0, v[1]), ((rows - 1) / rows, v[2])]
    bag.add(mat, np.array(P), faces, uvs)


def crumbs(ob, keep=80):
    """Retire les miettes d'une pierre cassée : morceaux détachés de moins de keep triangles."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    seen, gone = set(), []
    for v in bm.verts:
        if v in seen:
            continue
        seen.add(v)
        heap, part, faces = [v], [], set()
        while heap:
            q = heap.pop()
            part.append(q)
            faces.update(q.link_faces)
            for e in q.link_edges:
                o = e.other_vert(q)
                if o not in seen:
                    seen.add(o)
                    heap.append(o)
        if len(faces) < keep:
            gone += part
    bmesh.ops.delete(bm, geom=gone, context='VERTS')
    bm.to_mesh(ob.data)
    bm.free()
    return ob
