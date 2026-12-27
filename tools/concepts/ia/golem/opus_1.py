"""Golem de magma n° 1 d'Opus : la Forge tombée du ciel.

La forge des dieux est tombée sur l'île et s'est relevée. Son ventre de briques est un fourneau
grillagé, sa couronne un creuset qui déborde, ses poumons un soufflet, ses poings deux enclumes
rougies. Le visage de fonte sculpté au-dessus de la porte s'est mis à regarder.

python opus_1.py <copie du jeu> <dossier de sortie> [brouillon]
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

import coulee as G
import armurerie as R
import commun as C
import feu as B
import forme
import opus_atours as K
import opus_lib as L
import opus_matieres as M
import opus_peinture as T

F = np.float32
STEP = 1.5 if DRAFT else 1.0
QUALITY = dict(size=1024, samples=8) if DRAFT else dict(size=2048, samples=28)
HOT = (176, 62, 14)                               # ce que la fournaise éclaire

# --- Mesures (hauteur, demi-largeur, devant, derrière) -------------------------------------------------
TOWER = ((0.700, 0.290, 0.240, 0.235), (0.780, 0.352, 0.295, 0.272), (0.880, 0.396, 0.332, 0.305), (1.020, 0.434, 0.366, 0.330), (1.180, 0.466, 0.386, 0.346), (1.320, 0.474, 0.376, 0.344), (1.430, 0.424, 0.326, 0.318), (1.520, 0.310, 0.246, 0.268), (1.580, 0.210, 0.170, 0.200))
DOOR = (0.995, 0.152, 0.835)                      # fournaise : hauteur du centre de l'arc, demi-largeur, seuil
AROUND = 32                                       # briques par rang
HEAD_AT, HEAD = np.array([0.0, 1.690, -0.160]), 0.96
CROWN = ((0.095, 0.200, 0.258), (0.180, 0.206, 0.264), (0.300, 0.232, 0.288))      # dans le repère de la tête : hauteur, largeur, profondeur
MIDDLE = -0.032                                   # axe du crâne, dans le même repère
WORD = ('e', 'l', 'd', 'f', 'a', 'th', 'i', 'r')  # eldfaðir : le père du feu
POINTS = 9                                        # pointes de la couronne
STACKS = (                                        # cheminées : écart, sommet, rayon, chapeau
    dict(x=-0.262, top=2.180, r=0.092, hat=False),
    dict(x=0.238, top=1.900, r=0.080, hat=True),
)


def door(x, y):
    """Distance signée à l'ouverture de la fournaise, vue de face (négative dedans)."""
    dx = np.abs(x)
    arc = np.hypot(dx, y - DOOR[0]) - DOOR[1]
    box = np.maximum(dx - DOOR[1], np.maximum(y - DOOR[0], DOOR[2] - y))
    return np.where(y > DOOR[0], arc, np.maximum(box, dx - DOOR[1]))


def crown(y, a, out=0.0):
    """Point de la couronne, dans le repère de la tête : hauteur, angle depuis l'avant."""
    q = np.array(CROWN)
    w, d = np.interp(y, q[:, 0], q[:, 1]) + out, np.interp(y, q[:, 0], q[:, 2]) + out
    return w * math.sin(a), y, MIDDLE + d * math.cos(a)


# =============================================================================
# Corps
# =============================================================================

def build_tower():
    """Tour de briques : quelques-unes avancent, d'autres sont tombées et laissent voir le feu."""
    s_ = 0.0070 * STEP

    def radius(Y, Q):
        r = C.oval(Y, Q, TOWER)
        d, ident = G.bricks(Q.ravel(), Y.ravel(), AROUND)
        d, ident = d.reshape(Y.shape), ident.reshape(Y.shape)
        flat = L.step(0.0, -0.006, d)
        r = r + 0.016 * flat * (ident > 0.90) * (Y < 1.44) - 0.030 * flat * (ident < 0.045) * (Y < 1.40)
        return r
    tower = C.Sheath(0.69, 1.60, radius)
    f = L.Field(L.ticks(-0.53, 0.53, s_), L.ticks(0.690, 1.590, s_), L.ticks(-0.45, 0.40, s_))
    f.shape(lambda X, Y, Z: np.maximum(np.maximum(tower.dist(X, Y, Z), F(0.720) - Y), Y - F(1.575)), (-0.53, 0.69, -0.45), (0.53, 1.59, 0.40), 0.004)

    def mouth(X, Y, Z):
        X, Y, Z = np.broadcast_arrays(X, Y, Z)
        return np.maximum(door(X, Y), Z - F(0.02)).astype(F)
    f.shape(mouth, (-0.2, DOOR[2] - 0.03, -0.45), (0.2, DOOR[0] + 0.19, 0.05), 0.004, 'cut')
    f.push(lambda p, n: 0.0035 * L.fbm(p, 14, 3, 3) - 0.010 * L.step(0.30, 0.08, L.cells(p, 11, 6)[0]) * (L.cells(p, 11, 6)[2] > 0.80))
    return f, tower


def build_head():
    """Visage de fonte du père du feu : il hurle, la barbe en fers torsadés, la couronne en creuset."""
    fine = 0.0050 * STEP
    f = L.Field(L.ticks(-0.330, 0.330, fine), L.ticks(1.100, 2.130, fine), L.ticks(-0.540, 0.170, fine))
    h = C.old_head(f, HEAD_AT, scale=HEAD, age=0.6, gaunt=0.9, frown=1.7, brow=1.7, hook=1.2, nose=1.18, slant=0.17, ears=False, neck=False)
    h.path([(-0.166, -0.070, 0.010), (-0.158, -0.190, 0.070), (-0.096, -0.284, 0.170), (0, -0.308, 0.200), (0.096, -0.284, 0.170), (0.158, -0.190, 0.070), (0.166, -0.070, 0.010)], [0.040, 0.050, 0.052, 0.050, 0.052, 0.050, 0.040], 0.03, 34)
    h.ell((0, -0.212, 0.232), (0.086, 0.052, 0.085), 0.010, None, 'cut')                      # gueule grande ouverte
    h.ell((0.052, -0.098, 0.214), (0.040, 0.024, 0.040), 0.020, (0, -0.4, 0.5), both=True)       # joues levées par le cri
    for x in (-0.062, -0.037, -0.0125, 0.0125, 0.037, 0.062):                               # dents de fonte
        big = 1.25 if abs(x) > 0.05 else 1.0
        h.box((x, -0.176 - 0.004 * big, 0.238 - 7 * x * x), (0.0112, 0.0130 * big, 0.012), 0.004, 0.003, (0, 0, 0.03 * (x > 0) - 0.015))
        h.box((x * 0.94, -0.252 + 0.004 * big, 0.230 - 7 * x * x), (0.0112, 0.0125 * big, 0.012), 0.004, 0.003)
    # arcade : deux lames de fer qui se rejoignent, crosse au bout
    ridge = np.array([(0.004, 0.022, 0.266), (0.052, 0.060, 0.268), (0.110, 0.094, 0.230), (0.170, 0.102, 0.150), (0.212, 0.142, 0.080)])
    h.path(ridge, [0.021, 0.029, 0.027, 0.018, 0.005], 0.005, 40, both=True, flat=((0, 0.35, 1), 0.72))
    h.path([(0.030, 0.026, 0.262), (0.082, 0.052, 0.244), (0.140, 0.056, 0.184)], [0.007, 0.010, 0.004], 0.004, 24, both=True)
    brows = [(h.pts(L.spline(ridge * (s, 1, 1), 24)), 0.027 * HEAD) for s in (-1, 1)]
    strands, curls = [], []

    def strand(pts, r, turn, big, thick=(0.80, 1.0, 0.92, 0.40), n=26):
        """Mèche de fer torsadé : tige qui s'enroule au bout, du côté turn."""
        P = L.spline(np.array(pts, float), n)
        end, d = P[-1], L.unit(P[-1] - P[-2])
        side = np.array([turn, 0, 0], float)
        side = L.unit(side - d * (side @ d))
        c = end + side * big
        q = np.linspace(0, 1, 30)
        rr, a = big * (1 - 0.80 * q), q * math.tau * 1.20
        P = np.concatenate([P, (c - np.outer(np.cos(a) * rr, side) + np.outer(np.sin(a) * rr, d))[1:]])
        w = r * np.interp(np.linspace(0, 1, len(P)), (0, 0.22, 0.5, 1.0), thick)
        h.path(P, w, 0.005, len(P) * 2)
        strands.append((h.pts(P[:n + 4]), r * HEAD))
        curls.append(h.at(*c))
    h.ell((0, -0.325, 0.160), (0.140, 0.066, 0.085), 0.02)                                    # masse de la barbe
    strand([(0.0, -0.294, 0.234), (0.0, -0.365, 0.262), (-0.004, -0.430, 0.266)], 0.030, 1, 0.031)
    for s in (-1, 1):
        strand([(s * 0.044, -0.288, 0.224), (s * 0.060, -0.365, 0.252), (s * 0.068, -0.436, 0.256)], 0.031, s, 0.030)
        strand([(s * 0.090, -0.262, 0.192), (s * 0.120, -0.345, 0.232), (s * 0.150, -0.425, 0.242), (s * 0.168, -0.488, 0.236)], 0.031, s, 0.032)
        strand([(s * 0.122, -0.206, 0.144), (s * 0.176, -0.305, 0.194), (s * 0.226, -0.415, 0.212), (s * 0.244, -0.515, 0.200)], 0.030, s, 0.031)
        strand([(s * 0.152, -0.132, 0.066), (s * 0.206, -0.225, 0.118), (s * 0.262, -0.330, 0.150)], 0.028, s, 0.029)
        strand([(s * 0.012, -0.126, 0.304), (s * 0.062, -0.130, 0.284), (s * 0.114, -0.164, 0.236), (s * 0.142, -0.236, 0.218), (s * 0.140, -0.318, 0.250)], 0.0245, s, 0.026, (0.62, 1.10, 1.05, 0.40))
    # couronne : le bord d'un creuset, un bandeau gravé, des pointes de fer
    wide, deep = lambda Y: np.interp(Y, *np.array(CROWN)[:, (0, 1)].T), lambda Y: np.interp(Y, *np.array(CROWN)[:, (0, 2)].T)

    def bowl(inner, lo, hi):
        def fn(X, Y, Z):
            X, Y, Z = np.broadcast_arrays(X, Y, Z)
            y, x, z = (Y - F(HEAD_AT[1])) / F(HEAD), (X - F(HEAD_AT[0])) / F(HEAD), (F(HEAD_AT[2]) - Z) / F(HEAD) - F(MIDDLE)
            a, b = wide(y).astype(F) - F(inner), deep(y).astype(F) - F(inner)
            r = np.sqrt((x / a) ** 2 + (z / b) ** 2)
            d = (r - 1) * np.minimum(a, b)
            return (np.maximum(np.maximum(d, F(lo) - y), y - F(hi)) * F(HEAD)).astype(F)
        return fn
    box = (np.array([-0.27, 1.75, -0.48]), np.array([0.27, 2.05, 0.17]))
    f.shape(bowl(0.0, 0.095, 0.300), *box, 0.004)
    f.shape(bowl(-0.010, 0.098, 0.188), *box, 0.003)
    ang = np.linspace(0, math.tau, 61)
    for y, r, out in ((0.102, 0.0125, 0.012), (0.188, 0.0125, 0.014), (0.298, 0.0165, 0.002)):
        h.path([crown(y, a, out) for a in ang], r, 0.003, 120)
    for k in range(POINTS):
        a = math.tau * k / POINTS
        o = np.array([math.sin(a), 0, math.cos(a)])
        tall = 0.105 if k % 3 == 0 else 0.078
        h.path([crown(0.215, a, 0.004), crown(0.295, a, 0.004), np.array(crown(0.300, a, 0.012)) + (0, tall, 0)], [0.020, 0.040, 0.004], 0.004, 20, flat=((o[0], 0, o[2]), 0.42))
    f.shape(bowl(0.040, 0.235, 0.60), *box, 0.003, 'cut')
    lines = [h.pts(q) for q in G.runes(WORD, lambda u, v: crown(0.144 + v, -u / 0.232, 0.010), 0.062, 0.90)]
    for q in lines:
        f.stroke(f.settle(q), 0.0085, 0.0075, 0.0015, 0.95)
    f.lumps([(f.settle(h.at(*crown(0.244, math.tau * (k + 0.5) / 18, 0.0))[None])[0], 0.0150, 0.0085) for k in range(18)])
    f.push(lambda p, n: 0.0014 * L.fbm(p, 24, 3, 3))
    return f, h, dict(strands=strands, brows=brows, curls=np.array(curls), runes=lines)


def build_iron():
    """Joug de fonte : barre d'une épaule à l'autre, cuves retournées, collier."""
    s_ = 0.0074 * STEP
    f = L.Field(L.ticks(-0.790, 0.790, s_), L.ticks(1.180, 1.875, s_), L.ticks(-0.440, 0.340, s_))
    for s in (-1, 1):
        f.ell((s * 0.515, 1.545, 0.005), (0.246, 0.172, 0.246), 0.010, (0, 0, -s * 0.16))                      # cuve retournée
        f.ell((s * 0.570, 1.390, 0.005), (0.208, 0.120, 0.216), 0.004, None, 'cut')
        for y, r, w in ((1.468, 0.252, 0.0190), (1.530, 0.249, 0.0110)):
            f.path([(s * 0.523 + r * math.cos(q), y - s * 0.13 * r * math.cos(q), 0.005 + r * math.sin(q)) for q in np.linspace(0, math.tau, 45)], w, 0.004, 90)
        for k in range(8):                                                                                     # nervures
            a = math.tau * (k + 0.5) / 8
            q = [(s * 0.515 + r * math.cos(a), y - s * 0.13 * r * math.cos(a), 0.005 + r * math.sin(a)) for r, y in ((0.060, 1.712), (0.150, 1.683), (0.215, 1.625), (0.240, 1.560))]
            f.path(f.settle(np.array(q)), [0.0085, 0.0115, 0.0125, 0.0100], 0.005, 24)
        f.ell((s * 0.515, 1.718, 0.005), (0.074, 0.024, 0.074), 0.004)                                          # ombon et sa pointe
        f.path([(s * 0.515, 1.725, 0.005), (s * 0.522, 1.765, 0.005), (s * 0.545, 1.850, 0.005)], [0.046, 0.034, 0.004], 0.008, 16)
    f.path([(-0.440, 1.560, 0.050), (-0.220, 1.590, 0.090), (0, 1.590, 0.100), (0.220, 1.590, 0.090), (0.440, 1.560, 0.050)], [0.085, 0.100, 0.105, 0.100, 0.085], 0.03, 40)
    f.path([(0.250 * math.sin(a), 1.665 + 0.010 * math.cos(a), 0.060 - 0.190 * math.cos(a)) for a in np.linspace(0.75, math.tau - 0.75, 40)], 0.026, 0.01, 60)
    spots = [(f.settle(np.array([[s * 0.523 + 0.250 * math.cos(a), 1.498 - s * 0.032 * math.cos(a), 0.005 + 0.250 * math.sin(a)]]))[0], 0.0190, 0.0100) for s in (-1, 1) for a in np.linspace(0, math.tau, 16, endpoint=False)]
    f.lumps(spots)
    f.lumps([(f.settle(np.array([[0.640, 1.660, -0.100]]))[0], 0.075, -0.020), (f.settle(np.array([[-0.420, 1.680, 0.090]]))[0], 0.070, -0.016)])
    f.push(lambda p, n: 0.0022 * L.fbm(p, 15, 3, 5))
    return f


def bellows(bag, at):
    """Soufflet dans le dos : deux planches ferrées, plis de cuir, tuyère de cuivre."""
    cx, cy, cz = at
    q = np.linspace(0, math.tau, 25)[:-1]

    def outline(scale, z):
        pts = []
        for a in q:
            w = 0.205 * math.sin(a) * (0.80 + 0.26 * math.cos(a)) * scale
            y = 0.250 * math.cos(a) * scale - 0.060 * (math.cos(a) < -0.6) * scale
            pts.append((cx + w, cy + y, z))
        return np.array(pts)
    n = 11
    rows, z = [], np.linspace(cz, cz + 0.200, n)
    for k in range(n):
        rows.append(outline(0.985 if k % 2 == 0 else 0.850, z[k] + 0.030 * (rows == [])))
    P = np.array(rows)
    U = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, 6], axis=0), axis=1))])
    V = np.linspace(0, 1, len(q) + 1) * 1.30
    bag.grid('cuir_soufflet', P[::-1], U, V, closed=True)
    G.slab(bag, 'bois_planche', outline(1.06, cz + 0.212), (0, 0, 1), 0.026, shift=(0.32, 0.0))
    for x in (-0.095, 0.095):                                                          # pentures de fer
        L.tube(bag, 'metal_bande', [(cx + x, cy + 0.215, cz + 0.228), (cx + x * 0.9, cy, cz + 0.229), (cx + x * 0.35, cy - 0.245, cz + 0.228)], [0.018, 0.0175, 0.015], 4, n=5, flat=0.35, up=(1.0, 0, 0), ref=0.018)
        for y in (0.165, 0.040, -0.085, -0.195):
            G.rivet(bag, 'metal_clou', (cx + x * (0.98 if y > 0 else 0.60 + 0.5 * (y + 0.25)), cy + y, cz + 0.234), (0, 0, 1), 0.0105)
    G.ring(bag, 'metal_bande', (cx, cy + 0.215, cz + 0.262), (1, 0, 0.1), 0.034, 0.0085, 12, 5, ref=0.018)
    G.lathe(bag, 'metal_cuivre', [(cx, cy - 0.260, cz + 0.090), (cx, cy - 0.330, cz + 0.070), (cx, cy - 0.420, cz + 0.010), (cx, cy - 0.450, cz - 0.050)], [0.062, 0.044, 0.036, 0.040], 9)


def stack(bag, fire, spec, g):
    """Cheminée de tôle rivetée, coudée à la sortie des briques ; certaines ont un chapeau."""
    x, r = spec['x'], spec['r']
    a, b = np.array([x, 1.440, 0.392]), np.array([x * 1.13, spec['top'], 0.410])
    G.lathe(bag, 'metal_tole', L.spline(np.array([(x * 0.98, 1.330, 0.230), (x * 0.99, 1.334, 0.320), (x, 1.365, 0.372), a]), 6), np.array([1.16, 1.16, 1.18, 1.18, 1.16, 1.13]) * r, 14)
    G.lathe(bag, 'metal_bande_large', [(x * 0.98, 1.330, 0.296), (x * 0.98, 1.330, 0.300), (x * 0.99, 1.332, 0.330), (x * 0.99, 1.332, 0.334)], [r * 1.18, r * 1.38, r * 1.38, r * 1.18], 14)
    d = L.unit(b - a)
    n = 7
    axis = [a + (b - a) * q + np.array([0.010 * math.sin(q * 5), 0, 0.008 * math.sin(q * 7)]) for q in np.linspace(0, 1, n)]
    G.lathe(bag, 'metal_tole', axis, r * np.linspace(1.12, 0.90, n), 14)
    for q in (0.03, 0.36, 0.68, 0.985):
        c = a + (b - a) * q
        w = r * (1.12 - 0.22 * q) * 1.06
        G.lathe(bag, 'metal_bande_large', [c - d * 0.016, c - d * 0.012, c + d * 0.012, c + d * 0.016], [w * 0.98, w * 1.05, w * 1.05, w * 0.98], 14)
        for k in range(5):
            t = math.tau * k / 5 + q * 3
            u = L.unit(np.cross(d, (0.31, 0.2, 0.93)))
            o = u * math.cos(t) + np.cross(d, u) * math.sin(t)
            G.rivet(bag, 'metal_clou', c + o * w * 1.045, o, 0.0105, 5)
    u = L.unit(np.cross(d, (0.31, 0.2, 0.93)))                                          # bord intérieur rougi et foyer
    v = np.cross(d, u)
    t = np.arange(14) / 14 * math.tau
    inner = [b + (np.cos(t)[:, None] * u + np.sin(t)[:, None] * v) * r * q - d * z for q, z in ((0.90, 0.0), (0.74, 0.004), (0.70, 0.050), (0.05, 0.070))]
    bag.grid('lueur_gueule', np.array(inner), np.array([0.0, 0.15, 0.7, 1.0]), np.linspace(0, 1, 15), closed=True)
    if spec['hat']:
        c = b + d * 0.085
        rows = [c + (np.cos(t)[:, None] * u + np.sin(t)[:, None] * v) * r * q + d * z for q, z in ((0.05, 0.082), (0.70, 0.040), (1.34, -0.004), (1.36, -0.016), (0.60, 0.022), (0.05, 0.050))]
        bag.grid('metal_tole', np.array(rows), np.array([0, 0.08, 0.17, 0.19, 0.27, 0.33]), np.linspace(0, 1, 15) * math.tau * r, closed=True)
        for k in range(4):
            q = math.tau * k / 4 + 0.4
            o = u * math.cos(q) + v * math.sin(q)
            L.tube(bag, 'metal_bande', [b + o * r * 0.90 - d * 0.010, b + o * r * 1.06 + d * 0.085], [0.0085, 0.0075], 4, ref=0.018)
    for k in range(4 if spec['hat'] else 8):
        q = g.uniform(0, math.tau)
        o = u * math.cos(q) + v * math.sin(q)
        B.tongue(fire, b + o * r * 0.46 - d * 0.020, d + o * (0.9 if spec['hat'] else 0.25), g.uniform(0.10, 0.17) if spec['hat'] else g.uniform(0.13, 0.28), 0.030, g, n=8, sides=4)


def build_body():
    print('briques', flush=True)
    tower, sheath = build_tower()
    print('fonte', flush=True)
    iron = build_iron()
    head, h, marks = build_head()
    solid = C.Union(head, iron, tower)
    metal, trims, fire, glow, wood = (L.Kitbag() for _ in range(5))
    g = random.Random(5)
    sill = DOOR[2]
    print('ferrures', flush=True)
    # cadre de la fournaise : arc de fonte à rivets, seuil en bec, grille à pointes
    w = DOOR[1] + 0.020
    arc = [(w, sill - 0.010), (w, sill + 0.055), (w, sill + 0.110)] + [(w * math.cos(a), DOOR[0] + w * math.sin(a)) for a in np.linspace(0, math.pi, 17)] + [(-w, sill + 0.110), (-w, sill + 0.055), (-w, sill - 0.010)]
    front = lambda x, y, out=0.0: np.array(sheath.point(y, math.asin(max(-0.95, min(0.95, x / 0.42))), out)) * np.array([0, 1, 1]) + np.array([x, 0, 0])
    line = np.array([front(x, y, 0.012) for x, y in arc])
    L.tube(metal, 'metal_bande_large', K.smooth_line(line, 1), 0.034, 6, flat=0.62, up=(0, 0, -1.0))
    for k in range(1, len(line) - 1, 2):
        G.rivet(trims, 'metal_clou', line[k] + (0, 0, -0.034), (0, 0.05, -1), 0.0155)
    rows = []
    for u in np.linspace(0, 1, 4):
        rows.append([(v * (0.210 - 0.040 * u), sill - 0.010 - 0.026 * u + 0.006 * abs(v), front(0, sill)[2] - 0.010 - 0.105 * u + 0.030 * v * v) for v in np.linspace(-1, 1, 9)])
    P = np.array(rows)
    R.plate(metal, 'metal_plaque', P, 0.020, 0.0120, flip=B.facing(P, (0, 1, 0)))
    z0 = front(0, DOOR[0])[2]
    for x in (-0.104, -0.052, 0.0, 0.052, 0.104):
        top = DOOR[0] + math.sqrt(max(DOOR[1] ** 2 - x * x, 0))
        L.tube(glow, 'lueur_barreau', [(x, top + 0.010, z0 + 0.018), (x, DOOR[0], z0 + 0.004), (x, sill + 0.002, z0 + 0.014)], [0.0125, 0.0135, 0.0125], 6, n=5, unit=True)
        L.tube(metal, 'metal_bande', [(x, DOOR[0] - 0.008, z0 + 0.004), (x, DOOR[0] + 0.015, z0 + 0.002), (x, DOOR[0] + 0.040, z0 + 0.003)], [0.0150, 0.0235, 0.0040], 6, ref=0.018)
    L.tube(metal, 'metal_bande', [(-DOOR[1], DOOR[0] - 0.010, z0 + 0.016), (0, DOOR[0] - 0.010, z0 - 0.002), (DOOR[1], DOOR[0] - 0.010, z0 + 0.016)], [0.0135] * 3, 5, n=5, ref=0.018)
    # cerclages de la tour
    for y, wide in ((0.782, 0.050), (1.352, 0.046), (1.476, 0.050)):
        P = np.array([[sheath.point(y + wide * (0.5 - u), q, 0.013) for q in np.linspace(-math.pi, math.pi, 45)] for u in np.linspace(0, 1, 3)])
        R.plate(metal, 'metal_plaque', P, 0.014, 0.0070, sides='tb', inner=False)
        for q in np.linspace(-math.pi, math.pi, 20, endpoint=False):
            if (y > 1.3 and abs(q) < 0.62) or (y > 1.4 and abs(math.sin(q)) > 0.80):
                continue
            p = sheath.point(y, q, 0.013)
            G.rivet(trims, 'metal_clou', p, (p[0], 0, p[2]), 0.0135, 5)
    for s in (-1, 1):                                                                 # chaînes de levage, à plat sur la brique
        pts = [sheath.point(y, s * a, 0.020) for y, a in ((1.345, 0.62), (1.240, 0.64), (1.130, 0.66), (1.010, 0.64), (0.900, 0.60), (0.796, 0.54))]
        P = L.spline(np.array(pts), 30)
        N = np.array([L.unit((p[0], 0, p[2])) for p in P])
        K.chain(metal, 'metal_maillon', P, 0.060, 0.0100, N, 8, 4)
    # vannes et tuyaux de cuivre, du fourneau aux cuves
    for s in (-1, 1):
        a = s * 1.00
        p = sheath.point(1.130, a, 0.030)
        n = L.unit((p[0], 0, p[2]))
        G.lathe(metal, 'metal_cuivre', [p - n * 0.030, p + n * 0.004, p + n * 0.006, p + n * 0.026], [0.050, 0.050, 0.028, 0.024], 10)
        G.ring(metal, 'metal_cuivre_fil', p + n * 0.032, n, 0.054, 0.0095, 12, 5, ref=0.0125)
        for k in range(4):
            u = L.unit(np.cross(n, (0, 1, 0)))
            o = u * math.cos(k * math.pi / 2 + 0.3) + np.cross(n, u) * math.sin(k * math.pi / 2 + 0.3)
            L.tube(metal, 'metal_cuivre_fil', [p + n * 0.030, p + n * 0.032 + o * 0.052], [0.0078, 0.0068], 4, ref=0.0125)
        pipe = L.spline(np.array([sheath.point(1.150, a, 0.018), sheath.point(1.230, a * 1.02, 0.030), sheath.point(1.330, a * 1.02, 0.036), (s * 0.400, 1.440, -0.225), (s * 0.420, 1.520, -0.160)]), 10)
        G.lathe(metal, 'metal_cuivre', pipe, [0.0225] * 10, 8)
        for q in (2, 6):
            t = L.unit(pipe[q + 1] - pipe[q - 1])
            G.lathe(metal, 'metal_cuivre', [pipe[q] - t * 0.013, pipe[q] - t * 0.011, pipe[q] + t * 0.011, pipe[q] + t * 0.013], [0.0230, 0.0335, 0.0335, 0.0230], 8)
    # soufflet, cheminées, outils
    bellows(wood, (0.0, 1.185, 0.330))
    for spec in STACKS:
        stack(metal, fire, spec, g)
    G.tools(wood, (
        ('pince', sheath.point(1.335, 2.02, 0.040), (0.05, -1, 0.02), (0.88, 0, 0.48), 0.40),
        ('tisonnier', sheath.point(1.335, 2.24, 0.040), (0.0, -1, 0.0), (0.76, 0, 0.64), 0.44),
        ('marteau', sheath.point(1.335, -2.06, 0.044), (-0.03, -1, 0.02), (-0.88, 0, 0.48), 0.34),
        ('marteau', sheath.point(1.335, -2.30, 0.044), (0.02, -1, 0.0), (-0.74, 0, 0.66), 0.27),
    ))
    # le feu : lit de braises, flammes derrière la grille, yeux, gueule, creuset
    print('feu', flush=True)
    sb = 0.0062 * STEP
    low = sill + 0.082
    bed = L.Field(L.ticks(-0.185, 0.185, sb), L.ticks(sill - 0.035, DOOR[0] + 0.190, sb), L.ticks(-0.365, 0.060, sb))
    bed.shape(lambda X, Y, Z: np.maximum(np.maximum(Y - F(low) - F(0.42) * (Z + F(0.24)) - F(0.030) * np.cos(X * F(16)), F(sill - 0.022) - Y), np.maximum(np.abs(X) - F(0.168), F(-0.345) - Z)), (-0.185, sill - 0.035, -0.365), (0.185, DOOR[0] + 0.19, 0.02), 0.004)
    bed.box((0, DOOR[0] - 0.005, 0.030), (0.180, 0.200, 0.022), 0.01, 0.004)
    for _ in range(34):
        x, z = g.uniform(-0.150, 0.150), g.uniform(-0.325, -0.03)
        r = g.uniform(0.018, 0.034)
        bed.ell((x, low + 0.42 * (z + 0.24) + 0.030 * math.cos(x * 16) - 0.004, z), (r, r * 0.8, r * 0.9), 0.003, (g.uniform(-1, 1), g.uniform(-1, 1), 0))
    for k in range(9):
        x, z = -0.126 + 0.0315 * k, g.uniform(-0.24, -0.10)
        B.tongue(fire, (x, low + 0.020 + 0.42 * (z + 0.24), z), (0.10 * math.sin(k * 2), 1.0, -0.10), g.uniform(0.11, 0.21) * (1.0 - 1.6 * abs(x)), 0.030, g, n=8, sides=4)
    for s in (-1, 1):
        R.orb(glow, 'lueur_oeil', h.at(s * 0.080, -0.002, 0.184), 0.0320 * HEAD, h.R @ np.array([s * 0.06, -0.10, -1.0]), 6, 12)
    R.orb(glow, 'lueur_gorge', h.at(0, -0.212, 0.130), 0.104, (0, 0, -1), 6, 14, 0.68)
    for x, ln in ((-0.040, 0.100), (0.006, 0.135), (0.046, 0.085)):                     # le feu sort de la gueule
        B.tongue(fire, h.at(x, -0.222, 0.196), (x * 1.2, 0.75, -1.0), ln, 0.024, g, n=7, sides=4)
    pool = L.Field(L.ticks(-0.330, 0.330, sb), L.ticks(1.320, 2.050, sb), L.ticks(-0.520, 0.200, sb))
    pool.ell(h.at(0, 0.246, MIDDLE), np.array([0.196, 0.026, 0.252]) * HEAD, 0.004)
    for _ in range(14):
        a, r = g.uniform(0, math.tau), g.uniform(0.02, 0.8)
        pool.ell(h.at(0.17 * r * math.sin(a), 0.266, MIDDLE + 0.22 * r * math.cos(a)), (g.uniform(0.012, 0.030), 0.012, g.uniform(0.012, 0.030)), 0.008)
    for a, falls, r in (                                                                # coulures par-dessus bord, entre les pointes
        (-1.06, [(-0.184, 0.020, 0.080), (-0.186, -0.060, 0.070), (-0.178, -0.150, 0.096), (-0.214, -0.250, 0.150), (-0.246, -0.330, 0.180)], 0.0175),
        (1.04, [(0.186, 0.030, 0.080), (0.186, -0.050, 0.064), (0.182, -0.130, 0.080), (0.210, -0.200, 0.120)], 0.0165),
        (-0.35, [], 0.0140), (0.36, [], 0.0115),
        (1.78, [(0.190, 0.010, -0.070), (0.180, -0.060, -0.080)], 0.0170),
        (-2.42, [(-0.130, 0.030, -0.215), (-0.120, -0.050, -0.215)], 0.0180),
        (2.92, [], 0.0165),
    ):
        lip = [h.at(*crown(0.262, a, -0.070)), h.at(*crown(0.312, a, -0.022)), h.at(*crown(0.322, a, 0.004))]
        down = [crown(0.292, a, 0.022), crown(0.262 - 0.03 * (a > 0), a, 0.012)] + ([crown(0.190, a, 0.026), crown(0.100, a, 0.020)] if falls else []) + falls
        P = np.concatenate([lip, solid.line(h.pts(down), 40 if falls else 14, 0.005)])
        for _ in range(5):
            P[2:-1] = (P[1:-2] + 2 * P[2:-1] + P[3:]) / 4
        q = np.linspace(0, 1, 9)
        pool.path(P, r * np.interp(q, (0, 0.15, 0.4, 0.85, 1.0), (1.0, 1.15, 0.85, 0.70, 1.05)), 0.006, len(P) * 2)
    for k in range(9):
        a = g.uniform(0, math.tau)
        B.tongue(fire, h.at(0.100 * math.sin(a), 0.262, MIDDLE + 0.140 * math.cos(a)), (0.30 * math.sin(a), 1.0, -0.30 * math.cos(a) + 0.15), g.uniform(0.10, 0.21), 0.028, g, n=8, sides=4)
    print('allègement', flush=True)

    def buried(p, deep):
        a, r, r0 = sheath.polar(p)
        return (r < r0 - deep) & (p[:, 1] < 1.56) & (p[:, 1] > 0.70)
    briques = tower.object('briques', 'brique', 5200, lambda p: np.where((np.abs(p[:, 0]) < 0.24) & (p[:, 2] < -0.2), 0.7, 1.0))
    L.cull(briques, lambda p: (p[:, 1] < 0.728) | ((p[:, 1] > 1.50) & (np.abs(p[:, 0]) < 0.2) & (p[:, 2] > -0.1) & (p[:, 2] < 0.2)))
    fonte = iron.object('fonte', 'metal_fonte', 5300, keep_largest=False)
    R.crumbs(fonte)
    L.cull(fonte, lambda p: buried(p, 0.030))
    visage = head.object('visage', 'metal_visage', 8700, lambda p: np.where((p[:, 2] < -0.22) & (p[:, 1] < 1.80), 0.62, 1.25), keep_largest=False)
    R.crumbs(visage, 40)
    L.cull(visage, lambda p: buried(p, 0.030) | ((p[:, 1] < 1.62) & (p[:, 2] > -0.10)))
    lit = bed.object('lit', 'lueur_braises', 1000)
    creuset = pool.object('creuset', 'lueur_metal', 2300, keep_largest=False)
    corps = [briques, fonte, visage, lit, creuset] + metal.objects('ferrures', 45, fix=False) + trims.objects('clous', 60) + wood.objects('bois', 40, fix=False) + fire.objects('flammes', 75) + glow.objects('lueurs', 70)
    return corps, dict(tower=sheath, h=h, **marks)


# =============================================================================
# Bras et jambes
# =============================================================================

def build_arm():
    print('bras', flush=True)
    s_ = 0.0052 * STEP
    f = L.Field(L.ticks(-0.240, 0.240, s_), L.ticks(-0.990, 0.140, s_), L.ticks(-0.310, 0.290, s_))
    f.ell((0, -0.030, 0), (0.150, 0.150, 0.155), 0.01)
    G.drum(f, (0, -0.210, 0), (0, 1, 0), 0.105, 0.112)
    for y, r in ((-0.150, 0.120), (-0.225, 0.116), (-0.304, 0.118)):
        f.path([(r * math.sin(a), y, -r * math.cos(a)) for a in np.linspace(0, math.tau, 33)], 0.0145, 0.004, 64)
    f.path([(0, -0.482, -0.004), (0, -0.560, -0.010), (0, -0.665, -0.016)], [0.130, 0.150, 0.172], 0.006, 12)       # chaudière de l'avant-bras
    f.box((0, -0.392, 0), (0.22, 0.066, 0.22), 0.004, 0.003, None, 'cut')
    for y, r in ((-0.474, 0.138), (-0.572, 0.158), (-0.662, 0.178)):
        f.path([(r * math.sin(a), y, -0.010 - r * math.cos(a)) for a in np.linspace(0, math.tau, 41)], 0.0155, 0.004, 80)
    for s in (-1, 1):                                                                 # charnière à roue dentée
        G.gear(f, (s * 0.118, -0.392, 0), 0.094, 0.017, 12)
        G.drum(f, (s * 0.146, -0.392, 0), (1, 0, 0), 0.010, 0.026)
        f.box((s * 0.088, -0.345, 0), (0.014, 0.062, 0.030), 0.006, 0.004)
        f.box((s * 0.088, -0.440, -0.004), (0.014, 0.062, 0.034), 0.006, 0.004)
    for k in range(8):                                                                # évents
        a = math.tau * (k + 0.5) / 8
        d = np.array([math.sin(a), 0, -math.cos(a)])
        f.box((0.158 * d[0], -0.618, -0.013 + 0.158 * d[2]), (0.018, 0.024, 0.045), 0.003, 0.004, (0, -a, 0), 'cut')
    # l'enclume : table en bas, corne devant, talon derrière
    f.box((0, -0.705, -0.018), (0.128, 0.040, 0.128), 0.020, 0.020)
    f.box((0, -0.848, -0.016), (0.162, 0.090, 0.168), 0.016, 0.010)
    f.path([(0, -0.872, -0.165), (0, -0.884, -0.235), (0, -0.900, -0.296)], [0.074, 0.050, 0.010], 0.010, 14)
    f.box((0, -0.868, 0.190), (0.106, 0.058, 0.072), 0.012, 0.010)
    for s in (-1, 1):
        f.box((s * 0.162, -0.742, -0.020), (0.020, 0.030, 0.095), 0.010, 0.010)
    f.shape(lambda X, Y, Z: F(-0.932) - Y, (-0.24, -0.99, -0.31), (0.24, -0.88, 0.29), 0.008, 'keep')
    spots = [(f.settle(np.array([[r * math.sin(a), y, z - r * math.cos(a)]]))[0], 0.0160, 0.0085) for y, r, z in ((-0.640, 0.174, -0.013), (-0.266, 0.112, 0)) for a in np.linspace(0, math.tau, 8, endpoint=False)]
    spots += [(f.settle(np.array([[s * 0.164, -0.852, z]]))[0], 0.0230, 0.0120) for s in (-1, 1) for z in (-0.12, -0.02, 0.08)]
    f.lumps(spots)
    f.push(lambda p, n: 0.0022 * L.fbm(p, 16, 3, 5) - 0.0060 * L.step(0.30, 0.08, L.cells(p, 13, 6)[0]) * (L.cells(p, 13, 6)[2] > 0.84))
    arm = f.object('bras', 'metal_bras', 5200, keep_largest=False)
    R.crumbs(arm)
    e = L.Field(L.ticks(-0.190, 0.190, 0.0075 * STEP), L.ticks(-0.700, -0.280, 0.0075 * STEP), L.ticks(-0.200, 0.180, 0.0075 * STEP))
    e.path([(0, -0.310, 0), (0, -0.392, 0), (0, -0.470, -0.004)], [0.086, 0.074, 0.092], 0.02, 16)
    e.path([(0, -0.580, -0.012), (0, -0.650, -0.014)], [0.136, 0.148], 0.01, 8)
    e.push(lambda p, n: 0.014 * L.fbm(p, 16, 3, 5))
    glow = e.object('coeur_bras', 'lueur_lave', 620, keep_largest=False)
    return [arm, glow]


def build_leg():
    print('jambe', flush=True)
    s_ = 0.0050 * STEP
    f = L.Field(L.ticks(-0.210, 0.210, s_), L.ticks(-0.720, 0.080, s_), L.ticks(-0.330, 0.250, s_))
    f.ell((0, -0.020, 0), (0.140, 0.120, 0.145), 0.01)
    G.drum(f, (0, -0.150, -0.002), (0, 1, 0), 0.090, 0.122)
    for y, r in ((-0.100, 0.132), (-0.228, 0.130)):
        f.path([(r * math.sin(a), y, -r * math.cos(a)) for a in np.linspace(0, math.tau, 33)], 0.0150, 0.004, 64)
    # pied de poêle : jarret galbé, coquille au genou, patte à griffes
    f.path([(0, -0.365, -0.030), (0, -0.430, -0.034), (0, -0.520, -0.010), (0, -0.600, -0.006), (0, -0.650, -0.030)], [0.112, 0.136, 0.104, 0.088, 0.118], 0.012, 40)
    f.box((0, -0.290, 0), (0.20, 0.046, 0.20), 0.004, 0.003, None, 'cut')
    for k in range(7):                                                                # coquille cannelée
        a = -1.05 + 0.35 * k
        f.path([(0, -0.470, -0.140), (0.060 * math.sin(a), -0.420 + 0.030 * math.cos(a), -0.168), (0.108 * math.sin(a), -0.388 + 0.072 * math.cos(a) - 0.02, -0.142)], [0.010, 0.0175, 0.0145], 0.004, 14)
    f.ell((0, -0.476, -0.146), (0.026, 0.022, 0.024), 0.006)
    for s in (-1, 1):                                                                 # volutes des côtés
        q = np.linspace(0, 1, 26)
        rr, a = 0.052 * (1 - 0.80 * q), q * math.tau * 1.4
        f.path(np.stack([s * (0.120 - 0.010 * q), -0.430 + rr * np.cos(a), 0.010 + rr * np.sin(a)], 1), 0.0125, 0.004, 60)
    f.ell((0, -0.655, -0.060), (0.150, 0.060, 0.165), 0.02)
    for x, turn in ((-0.092, -0.34), (-0.032, -0.11), (0.032, 0.11), (0.092, 0.34)):          # quatre doigts griffus
        d = np.array([math.sin(turn), 0, -math.cos(turn)])
        p = np.array([x, -0.640, -0.150])
        f.path([p, p + d * 0.050 + (0, 0.014, 0), p + d * 0.095 + (0, -0.018, 0)], [0.036, 0.0375, 0.032], 0.010, 14)
        f.path([p + d * 0.105 + (0, -0.014, 0), p + d * 0.140 + (0, -0.030, 0), p + d * 0.160 + (0, -0.054, 0)], [0.0190, 0.0135, 0.0030], 0.003, 10)
    f.path([(0, -0.645, 0.090), (0, -0.662, 0.150)], [0.060, 0.032], 0.014, 8)
    f.shape(lambda X, Y, Z: -(Y - F(G.SOLE)), (-0.21, -0.72, -0.33), (0.21, -0.62, 0.25), 0.005, 'keep')
    f.lumps([(f.settle(np.array([[0.125 * math.sin(a), -0.166, -0.125 * math.cos(a)]]))[0], 0.0160, 0.0090) for a in np.linspace(0, math.tau, 8, endpoint=False)])
    f.push(lambda p, n: 0.0022 * L.fbm(p, 16, 3, 7))
    leg = f.object('jambe', 'metal_jambe', 4200, keep_largest=False)
    R.crumbs(leg)
    e = L.Field(L.ticks(-0.140, 0.140, 0.0075 * STEP), L.ticks(-0.400, -0.200, 0.0075 * STEP), L.ticks(-0.160, 0.130, 0.0075 * STEP))
    e.path([(0, -0.220, -0.004), (0, -0.290, -0.014), (0, -0.370, -0.030)], [0.104, 0.086, 0.104], 0.02, 14)
    e.push(lambda p, n: 0.014 * L.fbm(p, 16, 3, 9))
    glow = e.object('coeur_jambe', 'lueur_lave', 360)
    return [leg, glow]


# =============================================================================
# Peinture
# =============================================================================

def main():
    corps, info = build_body()
    bras = build_arm()
    jambe = build_leg()

    def hearth(t):
        """Chaleur reçue de la fournaise, de 0 à 1."""
        d = np.where(t.P[:, 2] < -0.05, door(t.P[:, 0], t.P[:, 1]), 9.0)
        return L.step(0.120, 0.0, d)

    def brique(t):
        a, r, r0 = info['tower'].polar(t.P)
        y = t.P[:, 1]
        d, ident = G.bricks(a, y, AROUND)
        ring_ = np.where(t.P[:, 2] < 0, door(t.P[:, 0], y), 9.0)
        vous = (ring_ < 0.100) & (ring_ > -0.03) & (y > DOOR[0])                       # claveaux de l'arc
        turn = np.arctan2(t.P[:, 0], y - DOOR[0])
        k = np.floor(turn / math.pi * 17 + 0.5)
        dv = np.maximum(np.abs(turn / math.pi * 17 - k) * 0.046 - 0.0215, ring_ - 0.094)
        d = np.where(vous, dv, d)
        ident = np.where(vous, G.hashed(k, 2.0), ident)
        n = L.pmap(lambda p: L.fbm(p, 4.5, 3, 31), t.P)
        soot = np.clip(L.step(1.30, 1.56, y + 0.10 * n) * 0.75 + L.step(0.24, 0.0, np.abs(t.P[:, 0])) * L.step(1.20, 1.34, y) * (t.P[:, 2] < 0) * 0.65 + L.step(0.05, 0.45, n) * 0.35, 0, 0.88)
        c, h = G.brick_paint(t, d, ident, 3, soot=soot)
        gone = (ident < 0.045) * (y < 1.40) * ~vous * L.step(0.0, -0.006, d)
        c = L.mix(c, G.heat(0.55 + 0.35 * L.pmap(lambda p: L.fbm(p, 20, 3, 8), t.P)), gone * 0.95)
        inside = (t.P[:, 2] > -0.30) * (door(t.P[:, 0], y) < 0.010) * (t.P[:, 2] < 0.05)
        c = L.mix(c, G.heat(0.42 + 0.30 * n), inside * 0.85)
        warm = hearth(t)
        seam = L.step(-0.006, 0.0, d)
        c = G.glow_on(c, warm * (0.40 + 0.45 * seam), HOT, 0.70)
        moss_ = L.step(0.92, 0.74, y + 0.06 * n)
        return L.mix(c, (30, 24, 22), moss_ * 0.45), h

    LOW, HIGH = (21, 20, 22), (72, 68, 68)

    def iron(t, seed, rust, edge=1.42):
        return G.cast(t, LOW, HIGH, seed, rust, edge)

    def knot(t, c, h, u, v, half, period, strands=2):
        """Entrelacs moulé dans la fonte : fond noir, brins de bronze."""
        band = L.step(half * 1.02, half * 0.94, np.abs(v))
        on, high = B.plait(u, v, half, period, strands, 0.24, 0.66)
        low_ = c * 0.40
        grain = L.pmap(lambda p: L.fbm(p, 30, 3, 6), t.P)
        top = L.mix((96, 58, 30), (186, 122, 64), np.clip(0.45 + 0.8 * grain, 0, 1)) * (0.50 + 0.62 * high)[:, None]
        return L.mix(c, L.mix(low_, top, on), band), h + 0.0040 * band * (on * high - 0.4)

    def fonte(t):
        c, h = iron(t, 11, 0.10)
        x, y, z = t.P.T
        s = np.sign(x)
        a = np.arctan2(z - 0.005, (x - s * 0.523) * s)
        v = y + 0.13 * s * (x - s * 0.523) - 1.499
        c, h = knot(t, c, h, a * 0.250, np.where(np.abs(x) > 0.27, v, 9.0), 0.0185, math.tau * 0.250 / 16)
        under = L.step(1.45, 1.38, y) * (np.abs(x) > 0.36)
        return G.glow_on(c, np.maximum(under * 0.35, hearth(t) * 0.5), HOT, 0.6), h

    def visage(t):
        c, h = G.cast(t, (24, 22, 24), (92, 85, 82), 15, 0.05, 1.45)
        q = info['h']
        spots = [(q.at(s * 0.080, -0.002, 0.200), 0.066) for s in (-1, 1)] + [(q.at(x, -0.198, 0.225), 0.085) for x in (-0.05, 0.0, 0.05)]
        k = np.max([L.step(r, r * 0.35, np.linalg.norm(t.P - np.asarray(p, F), axis=1)) for p, r in spots], 0)
        c = G.glow_on(c, k * 0.80, (190, 66, 14), 0.5)
        on, wave = G.twisted(t.P, info['strands'])
        on = on * (1 - 0.6 * L.step(0.5, 0.9, k))
        c = L.mix(c, L.mix(c * 0.58, np.minimum(c * 1.06 + 8, 255), L.step(0.0, 0.70, wave)), on)
        h = h + 0.0040 * on * (wave - 0.5)
        hair, hatch = G.twisted(t.P, info['brows'], 0.0105, 1)
        c = L.mix(c, L.mix(c * 0.62, np.minimum(c * 1.06 + 6, 255), L.step(0.20, 0.80, hatch)), hair)
        h = h + 0.0022 * hair * (hatch - 0.5)
        tip = np.min([np.linalg.norm(t.P - np.asarray(p, F), axis=1) for p in info['curls']], 0)
        c = L.mix(c, (150, 84, 42), L.step(0.036, 0.018, tip) * 0.45)
        up = (t.P[:, 1] - HEAD_AT[1]) / HEAD
        n = L.pmap(lambda p: L.fbm(p, 12, 3, 9), t.P)
        c = L.mix(c, G.heat(np.clip(0.06 + 0.60 * L.step(0.262, 0.345, up + 0.020 * n), 0, 1)), L.step(0.250, 0.290, up + 0.020 * n) * 0.95)
        c = G.rune_paint(t, c, info['runes'], 0.0048)
        low = L.step(1.30, 1.18, t.P[:, 1])
        return G.glow_on(c, low * 0.35, HOT, 0.7), h

    def bras_(t):
        c, h = iron(t, 21, 0.12)
        x, y, z = t.P.T
        n = L.pmap(lambda p: L.fbm(p, 9, 4, 22), t.P)
        a = np.arctan2(x, -z)
        c, h = knot(t, c, h, a * 0.150, y + 0.524, 0.0290, math.tau * 0.150 / 9)
        gear_ = L.step(0.090, 0.098, np.abs(x)) * L.step(0.122, 0.116, np.hypot(y + 0.392, z))
        brass, _ = G.cast(t, (62, 38, 20), (166, 106, 54), 23, 0.0, 1.35)
        c = L.mix(c, brass, gear_ * 0.92)
        k = L.step(-0.800, -0.934, y + 0.045 * n)
        c = L.mix(c, G.heat(0.08 + 0.66 * k), L.step(0.02, 0.35, k))
        gap = L.step(0.100, 0.050, np.abs(y + 0.392)) * (1 - gear_)
        vent = L.step(0.045, 0.012, np.abs(y + 0.618)) * (np.hypot(x, z + 0.013) < 0.164)
        return G.glow_on(c, np.maximum(gap * 0.60, vent * 0.8), HOT, 0.6), h

    def jambe_(t):
        c, h = iron(t, 31, 0.14)
        x, y, z = t.P.T
        shell = L.step(0.115, 0.095, np.hypot(x, y + 0.420)) * (z < -0.110)
        bronze, _ = G.cast(t, (54, 32, 18), (158, 96, 50), 33, 0.0, 1.30)
        c = L.mix(c, bronze, shell * 0.90)
        gap = L.step(0.085, 0.040, np.abs(y + 0.290))
        return G.glow_on(c, gap * 0.60, HOT, 0.6), h

    def joint(t):
        """Cœur des coudes et des genoux : presque blanc au milieu, rouge contre la fonte, veiné."""
        y = t.P[:, 1]
        far = np.where(y < -0.55, 0.2, np.minimum(np.abs(y + 0.392), np.abs(y + 0.290)) / 0.058)
        n = L.pmap(lambda p: L.fbm(p * np.array([1, 0.45, 1], F), 21, 4, 5), t.P)
        r = L.pmap(lambda p: L.ridges(p, 15, 3, 7), t.P)
        k = 0.86 - 0.42 * np.clip(far, 0, 1.2) ** 2 + 0.34 * n - 0.40 * L.step(0.62, 0.92, r)
        return G.heat(np.clip(k, 0.08, 0.97)), 0.0

    def fusion(t):
        """Le métal du creuset : clair dans la cuve, plus sombre et croûté au bout des coulures."""
        c, h = G.molten(t, 6, skin=0.55)
        cold = L.step(1.880, 1.440, t.P[:, 1]) * (t.P[:, 1] < 1.90)
        n = L.pmap(lambda p: L.fbm(p, 30, 3, 5), t.P)
        return L.mix(c, G.heat(np.clip(0.56 - 0.34 * cold + 0.5 * n, 0, 1)), 0.25 + 0.65 * L.step(0.0, 0.35, cold)), h

    flame = G.flame_tile(3)
    recipes = {
        'brique': brique, 'metal_fonte': fonte, 'metal_visage': visage, 'metal_bras': bras_, 'metal_jambe': jambe_,
        'lueur_braises': lambda t: G.coals(t, 5), 'lueur_metal': fusion, 'lueur_lave': joint,
        'metal_plaque': lambda t: (lambda c, h: (G.glow_on(c, hearth(t) * 0.14, HOT, 0.7), h))(*iron(t, 41, 0.0)),
    }
    swatches = {
        'lueur_flamme': T.Swatch(flame, 0.22, 0.14, 1.0, unit=True, shade=1.0),
        'lueur_oeil': T.Swatch(G.eye_tile(), 0.06, 0.06, 1.2, unit=True, shade=1.0),
        'lueur_gorge': T.Swatch(G.eye_tile((255, 206, 96), (242, 92, 14), (90, 10, 5)), 0.08, 0.08, 0.9, unit=True, shade=1.0),
        'lueur_gueule': T.Swatch(mouth_tile, 0.10, 0.12, 0.9, unit=True, shade=1.0),
        'lueur_barreau': T.Swatch(G.red_hot((30, 28, 30), 4, 0.30), 0.22, 0.05, 1.0, unit=True, shade=1.0),
        'metal_bande': T.Swatch(G.iron_swatch(seed=3), 0.30, math.tau * 0.018, 0.9, wrap=True, lie='across'),
        'metal_bande_large': T.Swatch(G.iron_swatch(seed=4), 0.36, 0.62, 0.45, wrap=True, lie='across'),
        'metal_tole': T.Swatch(sheet_iron, 0.700, math.tau * 0.104, 0.60, wrap=True),
        'metal_clou': T.Swatch(G.iron_swatch((36, 34, 36), (122, 116, 114), 5), 0.06, 0.10, 0.8, wrap=True),
        'metal_maillon': T.Swatch(G.iron_swatch((30, 28, 30), (104, 100, 98), 6), 0.30, 0.070, 0.8, wrap=True, lie='across'),
        'metal_outil': T.Swatch(G.iron_swatch((34, 33, 36), (124, 122, 122), 7), 0.30, 0.080, 0.8, wrap=True, lie='across'),
        'metal_cuivre': T.Swatch(lambda t: C.brass(t, (84, 40, 22), (196, 112, 64), 5, 0.30, bright=(246, 176, 120)), 0.36, 0.40, 0.6, wrap=True),
        'metal_cuivre_fil': T.Swatch(lambda t: C.brass(t, (84, 40, 22), (196, 112, 64), 6, 0.20, bright=(246, 176, 120)), 0.30, math.tau * 0.0125, 0.8, wrap=True, lie='across'),
        'cuir_soufflet': T.Swatch(folds, 0.86, 1.32, 0.55, wrap=False),
        'bois_planche': T.Swatch(planks, 0.66, 0.48, 0.85, v0=-0.24),
        'bois_manche': T.Swatch(lambda t: M.timber(t, (74, 48, 30), (140, 98, 62), 4), 0.40, math.tau * 0.0125, 0.8, wrap=True, lie='across'),
    }

    def regions(ob, p):
        if ob.name == 'visage':
            return np.zeros(len(p), int)
        if ob.name in ('briques', 'fonte'):
            return np.where(p[:, 2] < 0, 0, 1)
        return None

    def density(ob, p):
        n = len(p)
        if ob.name == 'visage':
            return np.where((p[:, 2] < -0.25) & (p[:, 1] > 1.40), 1.55, 1.0)
        for start, value in (('briques', 1.05), ('fonte', 0.80), ('bras', 0.85), ('jambe', 0.85), ('lit', 0.8), ('creuset', 0.75), ('coeur', 0.5), ('ferrures', 0.7)):
            if ob.name.startswith(start):
                return np.full(n, value)
        return np.full(n, 0.8)

    print('peinture', flush=True)
    T.finish({'golem_corps': corps, 'golem_bras': bras, 'golem_jambe': jambe}, os.path.join(DEST, 'golem.png'), os.path.join(DEST, 'golem.glb'), recipes, swatches, density=density, regions=regions, **QUALITY)


# --- Tuiles et échantillons -----------------------------------------------------------------------------------

def mouth_tile(u, v):
    """Gueule de cheminée : bord rougi, foyer clair au fond."""
    n = L.gnoise(np.stack([np.cos(u * math.tau) * 2, np.sin(u * math.tau) * 2, v * 4], 1).astype(F), 3)
    return G.heat(np.clip(0.22 + 0.80 * v + 0.18 * n, 0, 1))


def sheet_iron(t):
    """Tôle de cheminée : couture rivetée en long, suie en haut, coulures de rouille."""
    n = L.fbm(t.P, 7, 4, 3)
    s = L.fbm(t.P * np.array([1, 0.12, 1], F), 34, 3, 4)
    c = L.mix((34, 32, 34), (104, 98, 96), np.clip(0.45 + 0.5 * n + 0.2 * s, 0, 1))
    c = L.mix(c, (126, 60, 30), L.step(0.02, 0.38, s + 0.4 * n) * 0.62)
    seam = np.abs(t.V - 0.06)
    c = c * (1 - 0.55 * L.step(0.006, 0.002, np.abs(seam - 0.016)))[:, None]
    dot = np.hypot(seam, np.mod(t.S, 0.045) - 0.0225)
    c = L.mix(c, (150, 142, 138), L.step(0.0085, 0.0055, dot) * 0.8)
    c = L.mix(c, (16, 14, 15), L.step(0.24, 0.0, L.fbm(t.P, 3, 2, 8) * 0.12 + np.minimum(t.S, 0.70 - t.S)) * 0.0 + L.step(0.30, 0.70, t.S) * 0.55)
    return c, 0.0025 * L.step(0.0090, 0.0040, dot)


def folds(t):
    """Cuir du soufflet : arêtes claires et usées, fonds noirs, coutures."""
    c, h = M.leather(t, (46, 22, 18), (112, 54, 38), seed=5)
    ph = np.abs(np.mod(t.S / 0.0355, 2.0) - 1.0)
    c = c * (0.42 + 0.72 * L.step(0.0, 0.9, ph))[:, None]
    c = L.mix(c, (158, 92, 62), L.step(0.90, 1.0, ph) * 0.55)
    return c, h


def planks(t):
    """Trois planches cerclées, brûlées sur les bords."""
    c, h = M.timber(t, (72, 46, 30), (142, 98, 62), 6)
    k = np.abs(np.mod(t.V / 0.125 + 0.5, 1.0) - 0.5)
    seam = L.step(0.47, 0.49, k)
    c = c * (1 - 0.70 * seam)[:, None]
    edge = L.step(0.150, 0.215, np.abs(t.V)) * 0.5 + L.step(0.26, 0.31, np.abs(t.S - 0.33)) * 0.5
    return L.mix(c, (24, 17, 14), np.clip(edge, 0, 1) * 0.7), h - 0.004 * seam


if __name__ == '__main__':
    forme.clear()
    main()
