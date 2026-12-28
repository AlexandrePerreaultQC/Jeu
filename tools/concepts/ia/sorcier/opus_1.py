"""Sorcier des pierres n° 1 d'Opus : le Porteur de menhirs.

Le dernier gardien d'un cercle de pierres levées : quand on a voulu l'abattre, il l'a pris sur son
dos. Sept menhirs gravés, liés à une perche par des cordes, lui font une roue de pierre derrière la
tête. Manteau de laine brute lesté de galets, étole aux signes des anciens, épaulières d'ardoise,
et dans chaque main une pierre fendue dont le cœur luit.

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

import commun as C
import opus_anatomie as A
import opus_atours as K
import opus_lib as L
import opus_matieres as M
import opus_peinture as T

F = np.float32
STEP = 1.5 if DRAFT else 1.0
QUALITY = dict(size=1024, samples=8) if DRAFT else dict(size=2048, samples=28)
rnd = random.Random(221)
GLOW = ((40, 158, 186), (150, 236, 240))
FLESH = {name: (0.82, 1.03, 1.08) for name in ('derme_tete', 'derme_main')}
WOAD = (38, 66, 92)

# --- Mesures du costume (hauteur, demi-largeur, devant, derrière) ------------------------------------
TUNIC = ((0.03, 0.330, 0.318, 0.318), (0.50, 0.268, 0.240, 0.240), (0.93, 0.204, 0.158, 0.165), (1.02, 0.208, 0.160, 0.165), (1.20, 0.240, 0.172, 0.170), (1.40, 0.270, 0.148, 0.160), (1.48, 0.200, 0.115, 0.130), (1.57, 0.088, 0.088, 0.092))
CLOAK = ((0.03, 0.482, 0.446, 0.500), (0.50, 0.380, 0.342, 0.368), (0.95, 0.303, 0.243, 0.255), (1.22, 0.314, 0.222, 0.236), (1.40, 0.316, 0.184, 0.215), (1.50, 0.215, 0.146, 0.176), (1.58, 0.120, 0.118, 0.132))
OPENING = ((0.03, 0.50, 0.95, 1.30, 1.58), (0.158, 0.138, 0.118, 0.104, 0.060))
HEAD_AT = (0.0, 1.660, -0.050)
PIVOT = np.array([0.0, 1.20, 0.292])
STONES = (  # angle, début, fin, largeur, épaisseur, recul, graine
    (0.00, 0.16, 1.050, 0.212, 0.104, 0.000, 1), (0.330, 0.20, 0.930, 0.176, 0.086, 0.062, 2), (-0.345, 0.20, 0.965, 0.186, 0.092, 0.060, 3),
    (0.690, 0.20, 0.850, 0.168, 0.084, 0.000, 4), (-0.700, 0.20, 0.800, 0.160, 0.082, 0.002, 5), (1.060, 0.22, 0.690, 0.150, 0.076, 0.056, 6), (-1.075, 0.22, 0.715, 0.146, 0.078, 0.058, 7))


def opening(y):
    return np.interp(y, *OPENING)


def hem_line(a):
    """Bas du manteau, usé et inégal, selon l'angle."""
    return 0.052 + 0.016 * np.sin(a * 3 + 1) + 0.012 * np.sin(a * 7 + 2) + 0.010 * np.sin(a * 17) * np.sin(a * 5 + 1)


# --- Menhirs -------------------------------------------------------------------------------------------

def smax(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.maximum(a, b) + h * h * k * 0.25


class Slab:
    """Une pierre dressée : axes (haut u, travers v, dehors n), taillée par des plans."""

    def __init__(self, angle, r0, r1, wide, thick, back, seed):
        self.u = np.array([math.sin(angle), math.cos(angle), 0.0])
        self.v = np.array([math.cos(angle), -math.sin(angle), 0.0])
        self.n = np.array([0, 0, 1.0])
        self.o = PIVOT + np.array([0, 0, back])
        self.r0, self.r1, self.wide, self.thick = r0, r1, wide, thick
        g = random.Random(seed)
        self.planes = []
        for s in (-1, 1):  # flancs : évasés puis resserrés vers le haut
            self.planes.append((s * 1.0, g.uniform(-0.10, -0.04), g.uniform(-0.10, 0.10), wide / 2 * (1.0 + g.uniform(-0.05, 0.06)), r0 + 0.45 * (r1 - r0)))
            self.planes.append((s * 1.0, g.uniform(0.04, 0.14), g.uniform(-0.16, 0.16), wide / 2, r0 + 0.66 * (r1 - r0)))
            self.planes.append((g.uniform(-0.10, 0.10), g.uniform(-0.02, 0.05), s * 1.0, thick / 2, r0 + 0.45 * (r1 - r0)))
        lean = g.choice((-1, 1))
        self.planes.append((lean * g.uniform(0.18, 0.50), 1.0, g.uniform(-0.25, 0.25), 0.0, r1 - wide * 0.06))
        self.planes.append((-lean * g.uniform(0.7, 1.3), 1.0, g.uniform(-0.4, 0.4), wide * g.uniform(0.22, 0.34), r1 - wide * 0.06))
        self.planes.append((0, -1.0, 0, 0.0, r0))
        for _ in range(3):  # éclats dans les arêtes
            s, q = g.choice((-1, 1)), g.choice((-1, 1))
            self.planes.append((s * 0.75, g.uniform(-0.5, 0.5), q * 0.75, (wide + thick) * 0.5 * 0.75 * g.uniform(0.84, 0.93), r0 + g.uniform(0.25, 0.9) * (r1 - r0)))

    def carve(self, f):
        rows = [(np.array([a, b, c]) / math.sqrt(a * a + b * b + c * c), d / math.sqrt(a * a + b * b + c * c), h) for a, b, c, d, h in self.planes]
        M3 = np.stack([self.v, self.u, self.n])  # lignes : v, u, n

        def fn(X, Y, Z):
            x, y, z = X - F(self.o[0]), Y - F(self.o[1]), Z - F(self.o[2])
            q = [x * F(M3[k, 0]) + y * F(M3[k, 1]) + z * F(M3[k, 2]) for k in range(3)]
            best = None
            for w, d, h in rows:
                e = q[0] * F(w[0]) + (q[1] - F(h)) * F(w[1]) + q[2] * F(w[2]) - F(d)
                best = e if best is None else smax(best, e, F(0.014))
            return best
        ends = np.array([self.o + self.u * r + self.v * s * self.wide for r in (self.r0, self.r1 + 0.05) for s in (-0.7, 0.7)])
        f.shape(fn, ends.min(0) - np.array([0.03, 0.03, self.thick]), ends.max(0) + np.array([0.03, 0.03, self.thick]), 0.003)

    def at(self, x, r, out=0.0):
        """Point du plan de la pierre : x en travers, r le long."""
        return self.o + self.v * x + self.u * r + self.n * out


def motifs():
    """Un signe des anciens par pierre, (x, y) dans une case de rayon 0,5."""
    lozenge = [(0, 0.46), (0.30, 0), (0, -0.46), (-0.30, 0), (0, 0.46)]
    return [
        [C.spiral(2.6, 0.46, 56, 0.4), [(-0.46, -0.62), (0, -0.78), (0.46, -0.62)], [(-0.46, -0.80), (0, -0.96), (0.46, -0.80)]],
        [C.circle(0.44, 30), C.circle(0.28, 24), C.circle(0.11, 14), [(0, -0.44), (0, -0.90)]],
        [lozenge, [(x * 0.52, y * 0.52) for x, y in lozenge], [(-0.30, -0.66), (0.0, -0.52), (0.30, -0.66)]],
        [[(-0.38, 0.30 - 0.26 * k), (0, 0.52 - 0.26 * k), (0.38, 0.30 - 0.26 * k)] for k in range(4)],
        [C.spiral(1.9, 0.30, 34, 1.0), [(x, y - 0.62) for x, y in C.spiral(1.9, 0.30, 34, 4.1, -1)]],
        [C.circle(0.34, 24, (0, 0.1)), C.circle(0.17, 16, (0, 0.1)), [(-0.26, -0.44), (0.26, -0.44)]],
        [[(-0.32, 0.36), (0.32, 0.10), (-0.32, -0.14), (0.32, -0.40)]],
    ]


def build_stones():
    f = L.Field(L.ticks(-0.70, 0.70, 0.0042 * STEP), L.ticks(1.28, 2.34, 0.0042 * STEP), L.ticks(0.16, 0.45, 0.0042 * STEP))
    slabs = [Slab(*s) for s in STONES]
    for s in slabs:
        s.carve(f)
    f.push(lambda p, n: 0.0060 * L.fbm(p, 9, 4, 3) - 0.0085 * L.step(0.72, 0.95, L.ridges(p, np.array([9, 5, 9], F), 2, 5)) * L.step(-0.1, 0.4, L.fbm(p, 5, 2, 8)) - 0.0040 * L.step(0.30, 0.10, L.cells(p, 34, 6)[0]))
    lines, back_lines = [], []
    for s, signs in zip(slabs, motifs()):
        size = s.wide * 0.70
        mid = s.r1 - s.wide * 0.92
        for sign in signs:
            for face, store in ((-1, lines), (1, back_lines)):
                if face > 0 and s is not slabs[0]:
                    continue
                pts = []
                for x, y in sign:
                    q = f.cast(s.at(x * size * -face * -1, mid + y * size, 0.20 * face), (0, 0, -face), 0.4)
                    if q is not None:
                        pts.append(q)
                if len(pts) > 1:
                    store.append(np.array(pts))
    for line in lines + back_lines:
        f.stroke(line, 0.0088, 0.0070, 0.0016, taper=0.15)
    return f, slabs, lines, back_lines


# --- Tissus ----------------------------------------------------------------------------------------------

def stole_paint(t):
    """Étole tissée : chevrons, losanges, spirales et cupules, ocre et bleu de guède sur écru."""
    w = 0.078
    x, y = t.V / w, t.S / w
    c, h = C.cloth(t, (152, 134, 102), (196, 178, 142), 31, nap=1.2, dust=None)
    ink = np.zeros(len(t), F)
    blue = np.zeros(len(t), F)
    red = np.zeros(len(t), F)
    k = np.floor(y / 1.9).astype(int)
    v = (y / 1.9 - k - 0.5) * 1.9
    for case in np.unique(k):
        m = np.nonzero(k == case)[0]
        if case % 3 == 0:
            blue[m] = np.maximum(blue[m], C.line_mask(x[m], v[m], [C.spiral(2.6, 0.62, 60, 0.3 * case)], 0.120))
        elif case % 3 == 1:
            for r in (0.62, 0.36):
                d = np.abs(np.abs(x[m]) / 0.95 + np.abs(v[m]) / 1.10 - r)
                red[m] = np.maximum(red[m], L.step(0.090, 0.055, d))
            red[m] = np.maximum(red[m], L.step(0.13, 0.09, np.hypot(x[m], v[m])))
        else:
            z = np.abs(((x[m] * 1.15 + 10) % 1) - 0.5) * 0.62
            ink[m] = L.step(0.10, 0.06, np.abs(((v[m] + z + 5) / 0.36 % 1) - 0.5) - 0.12) * (np.abs(v[m]) < 0.72)
        blue[m] = np.maximum(blue[m], L.step(0.055, 0.035, np.abs(np.abs(v[m]) - 0.86)))
    edge = np.abs(np.abs(x) - 0.88)
    red = np.maximum(red, L.step(0.055, 0.030, edge))
    knots = 0.80 + 0.28 * np.sin(t.S * 1150) * np.sin(t.V * 1150) * t.fine(0.0045)
    for on, col in ((ink, (92, 62, 38)), (blue, (44, 74, 100)), (red, (140, 62, 34))):
        c = L.mix(c, np.asarray(col, F) * knots[:, None], on * 0.92)
        h = h + 0.0008 * on
    grime = L.step(0.30, 0.95, t.S) * L.step(-0.3, 0.4, L.pmap(lambda p: L.fbm(p, 8, 3, 33), t.P))
    return L.mix(c, (70, 58, 44), grime * 0.55), h


def tape(c, h, x, s, half, seed=0):
    """Galon tissé : x en travers (de -half à half), s le long ; dents de loup crème et ocre."""
    u = x / half
    on = L.step(1.0, 0.94, np.abs(u))
    k = np.abs(((s / (half * 1.25)) % 1) - 0.5) * 2
    teeth = L.step(-0.06, 0.06, k - np.abs(u) * 1.25)
    col = L.mix((128, 66, 36), (196, 176, 132), teeth)
    side = L.step(0.80, 0.86, np.abs(u))
    col = L.mix(col, (42, 58, 70), side)
    col = col * (0.88 + 0.16 * np.sin(s * 1400))[:, None]
    return L.mix(c, col, on * 0.94), h + 0.0012 * on


# =============================================================================
# Corps
# =============================================================================

def build_body():
    print('étoffes', flush=True)
    ax = (L.ticks(-0.56, 0.56, 0.0054 * STEP), L.ticks(0.02, 1.62, 0.0056 * STEP), L.ticks(-0.52, 0.54, 0.0054 * STEP))
    tunic_ = C.Sheath(0.02, 1.62, lambda Y, Q: C.oval(Y, Q, TUNIC) + C.drape(Y, Q, 0.94, 0.03, 19, 0.026, 3, gather=0.004) + 0.5 * C.drape(Y, Q, 0.99, 1.40, 17, 0.010, 5, wave=0.0) * (Y > 0.97))
    cloak_ = C.Sheath(0.02, 1.62, lambda Y, Q: C.oval(Y, Q, CLOAK) + C.drape(Y, Q, 1.46, 0.03, 19, 0.050, 8, start=0.50))
    tunic = L.Field(*ax)
    tunic.shape(lambda X, Y, Z: np.maximum(tunic_.dist(X, Y, Z), np.maximum(F(0.045) - Y, Y - F(1.585))), (-0.6, 0.0, -0.6), (0.6, 1.7, 0.6), 0.004)
    tunic.shape(lambda X, Y, Z: np.maximum(tunic_.dist(X, Y, Z, -0.014), Y - F(0.16)), (-0.6, 0.0, -0.6), (0.6, 0.18, 0.6), 0.004, 'cut')
    # la ceinture serre la laine
    tunic.shape(lambda X, Y, Z: np.abs(np.sqrt((X / 0.222) ** 2 + (Z / 0.178) ** 2) * 0.19 - 0.202) + np.abs(Y - F(0.965)) * 0.55 - 0.014, (-0.30, 0.90, -0.25), (0.30, 1.03, 0.25), 0.012, 'cut')
    cloak = L.Field(*ax)

    def cut(X, Y, Z):
        e = np.interp(Y[0, :, 0], *OPENING).astype(F)[None, :, None]
        side = np.where(Z < 0, e - np.abs(X), F(-0.2))
        a = np.arctan2(X, -Z)
        return np.maximum(side, np.maximum(hem_line(a).astype(F) - Y, Y - F(1.585)))
    C.shell(cloak, cloak_, 0.0150, (-0.6, 0.0, -0.6), (0.6, 1.7, 0.6), 0.004, cut)
    both = tunic.copy()
    both.d = np.minimum(tunic.d, cloak.d)
    robe = tunic.object('laine_tunique', 'laine_ecrue', 5600, lambda p: np.where(p[:, 1] > 1.36, 0.6, 1.0))
    L.cull(robe, lambda p: (np.abs(p[:, 0]) > np.interp(p[:, 1], *OPENING) + 0.055) | (p[:, 2] > 0.0))
    coat = cloak.object('laine_manteau', 'laine_manteau', 10000, lambda p: np.where(p[:, 1] > 1.36, 0.55, 1.0))
    inside = lambda p: cloak_.polar(p)
    def hidden(p):
        a, r, R = inside(p)
        near = np.where(p[:, 2] < 0, np.abs(p[:, 0]) - np.interp(p[:, 1], *OPENING), 9)
        return (r < R - 0.0095) & (near > 0.050) & (p[:, 1] > 0.17)
    L.cull(coat, hidden)

    print('menhirs', flush=True)
    stones, slabs, lines, back_lines = build_stones()
    rock = stones.object('pierre_menhirs', 'roche_menhir', 5300, keep_largest=False)
    L.cull(rock, lambda p: p[:, 1] < 1.31)

    # --- Tête, capuche, barbe ----------------------------------------------------------------
    print('tête', flush=True)
    fine = 0.0021 * STEP
    hx = (L.ticks(-0.290, 0.290, 0.0042 * STEP, (-0.150, 0.150, fine)), L.ticks(1.36, 1.90, fine), L.ticks(-0.275, 0.255, 0.0042 * STEP, (-0.262, 0.05, fine)))
    hf = L.Field(*hx)
    hd = C.old_head(hf, HEAD_AT, pitch=-0.06, nose=1.05, hook=1.35, brow=1.15, frown=1.3, age=1.1, slant=0.16, lids=0.42)
    hf.push(lambda p, n: 0.0011 * L.fbm(p, 60, 3, 4))
    skull = hf.object('tete', 'derme_tete', 4600, lambda p: np.where((p[:, 2] < -0.085) & (p[:, 1] > 1.52), 0.25, 1.0))
    hood = L.Field(*hx)
    hood.ell((0, 1.706, 0.000), (0.134, 0.152, 0.152), 0.01)
    hood.path([(0, 1.760, 0.05), (0, 1.742, 0.120), (0, 1.690, 0.150)], [0.085, 0.052, 0.028], 0.05, 14)
    hood.path([(0.10, 1.62, 0.03), (0.125, 1.545, 0.01), (0.150, 1.485, 0.0)], [0.055, 0.050, 0.050], 0.04, 12, both=True)
    hood.ell((0, 1.535, 0.045), (0.150, 0.080, 0.110), 0.04)
    hood.ell((0, 1.704, -0.012), (0.118, 0.138, 0.136), 0.008, None, 'cut')
    hood.ell((0, 1.640, -0.150), (0.104, 0.140, 0.108), 0.016, (0.10, 0, 0), 'cut')
    hood.ell((0, 1.530, -0.060), (0.104, 0.090, 0.110), 0.016, None, 'cut')
    rim = [(-0.112, 1.560, -0.060), (-0.121, 1.640, -0.086), (-0.104, 1.745, -0.112), (-0.056, 1.818, -0.124), (0, 1.840, -0.127), (0.056, 1.818, -0.124), (0.104, 1.745, -0.112), (0.121, 1.640, -0.086), (0.112, 1.560, -0.060)]
    hood.path(rim, 0.0115, 0.010, 50)
    # col retourné : deux plis lourds autour du cou, plus bas devant
    for y, a, b, r, dip in ((1.538, 0.158, 0.142, 0.030, 0.035), (1.492, 0.206, 0.182, 0.031, 0.050), (1.446, 0.250, 0.206, 0.026, 0.060)):
        hood.path([(a * math.sin(q), y - dip * max(math.cos(q), -0.25) ** 1 * (1 if math.cos(q) > 0 else 0.6), 0.010 - b * math.cos(q)) for q in np.linspace(0, math.tau, 40)], r, 0.012, 80, flat=((0, 0.55, 1.0), 0.80))
    for s in (-1, 1):
        hood.stroke(hood.line([(s * 0.06, 1.835, -0.05), (s * 0.10, 1.79, 0.03), (s * 0.115, 1.70, 0.09)], 18), 0.013, 0.006, 0.002, wobble=0.004)
        hood.stroke(hood.line([(s * 0.128, 1.70, -0.04), (s * 0.130, 1.62, 0.02), (s * 0.115, 1.57, 0.08)], 18), 0.012, 0.007, 0.002, wobble=0.004, seed=3)
        hood.stroke(hood.line([(s * 0.02, 1.80, 0.09), (s * 0.035, 1.71, 0.14), (s * 0.05, 1.60, 0.14)], 18), 0.012, 0.006, 0.002, wobble=0.004, seed=5)
    hood.push(lambda p, n: 0.0030 * L.fbm(p, np.array([20, 9, 20], F), 3, 7))
    cap = hood.object('laine_capuche', 'laine_capuche', 3000, lambda p: np.where(p[:, 2] < -0.05, 0.55, 1.0))
    solid = C.Union(both, hood, hf)
    bag, eyes = L.Kitbag(), L.Kitbag()
    C.eyes(eyes, hd, ('lueur_oeil', 'lueur_oeil'))
    hair = L.Kitbag()
    beard(hair, hd, solid, hf)

    # --- Perche, cordes et harnais --------------------------------------------------------------
    print('harnais', flush=True)
    wood, cords, small, glow = L.Kitbag(), L.Kitbag(), L.Kitbag(), L.Kitbag()
    pole = [(-0.430, 1.432, 0.262), (-0.22, 1.452, 0.246), (0.02, 1.440, 0.250), (0.24, 1.458, 0.248), (0.445, 1.428, 0.266)]
    L.tube(wood, 'bois_perche', pole, [0.022, 0.026, 0.024, 0.027, 0.021], 8, n=14, ridge=0.05)
    for x, y, z, w in ((-0.31, 1.45, 0.26, (-0.3, 0.9, -0.5)), (0.33, 1.44, 0.262, (0.4, 0.7, 0.6))):
        L.tube(wood, 'bois_perche', [np.array((x, y, z)), np.array((x, y, z)) + L.unit(w) * 0.050], [0.014, 0.009], 6, n=3)
    mass = C.Union(stones, both)
    for r, over in ((0.345, 0), (0.392, 1), (0.545, 1)):  # cordes qui passent devant puis derrière les pierres
        pts = []
        for a in np.linspace(-1.20, 1.20, 60):
            way = np.array([math.sin(a), math.cos(a), 0])
            near = min(range(7), key=lambda i: abs(a - STONES[i][0]))
            order = sorted(range(7), key=lambda i: STONES[i][0]).index(near)
            face = -1 if (order + over) % 2 else 1
            c = PIVOT + way * r
            lift = 0.020 + 0.012 * math.cos((a - STONES[near][0]) * 9)
            q = stones.cast(c + np.array([0, 0, 0.25 * face]), (0, 0, -face), 0.5)
            pts.append((q if q is not None else c + np.array([0, 0, 0.022])) + np.array([0, 0, face * 0.010]) + 0 * lift)
        pts = K.smooth_line(np.array(pts), 3)
        for _ in range(10):
            pts = pts + stones.normal(pts, 0.012).astype(float) * np.clip(0.0085 - stones.value(pts), 0, 0.012)[:, None]
        K.rope(cords, 'corde', K.smooth_line(pts, 1)[::1], 0.0105, sides=4)
    for x in (-0.275, -0.13, 0.03, 0.155, 0.30):  # ligatures de la perche
        c = np.array([np.interp(x, [p[0] for p in pole], [p[k] for p in pole]) for k in range(3)])
        for d in (-0.017, 0.0, 0.017):
            K.closed_tube(cords, 'corde', [c + np.array([d + 0.004 * math.sin(b), 0.033 * math.cos(b), 0.033 * math.sin(b)]) for b in np.arange(9) / 9 * math.tau], 0.0085, 4, (1, 0, 0), ref=K.CORD)
    chest = C.Union(both, hood)
    for s in (-1, 1):  # bretelles : de la perche, par-dessus l'épaule, jusqu'à la ceinture
        for off in (0.0, 0.030):
            way = [(s * (0.235 + off * 0.8), 1.455, 0.232), (s * (0.232 + off), 1.500, 0.10), (s * (0.222 + off), 1.475, -0.06), (s * (0.180 + off), 1.330, -0.23), (s * (0.140 + off), 1.150, -0.26), (s * (0.112 + off * 0.9), 0.985, -0.23)]
            P = L.spline(way, 34)
            for _ in range(14):
                v = chest.value(P)
                P = P - chest.normal(P).astype(float) * np.clip(v - 0.0085, -0.02, 0.02)[:, None]
                P = K.smooth_line(P, 1)
            K.rope(cords, 'corde', P, 0.0105, sides=5)
    # --- Étole --------------------------------------------------------------------------------
    front = C.Union(tunic)
    rows = np.linspace(1.44, 0.235, 22)
    xs = np.linspace(-1, 1, 7)
    P = np.zeros((len(rows), 7, 3))
    for i, y in enumerate(rows):
        base = [tunic.front(x * 0.052, y) for x in xs[1:-1]]
        z = min(float(b[2]) for b in base if b is not None)
        for j, x in enumerate(xs):
            hang = 0.010 * math.sin(x * 2.2 + y * 7) * (y < 0.90)
            P[i, j] = (x * 0.078, y, z - 0.008 - hang - 0.004 * (1 - x * x))
    P[:, :, 2] = K.smooth_line(np.stack([P[:, 3, 2]] * 3, 1), 2)[:, :1] + (P[:, :, 2] - P[:, 3:4, 2])
    S = np.repeat((1.44 - rows)[:, None], 7, 1)
    small.nappe('etole', P, S, xs * 0.078)
    for j, s in ((0, 1), (6, -1)):  # tranches
        e = np.stack([P[:, j], P[:, j] + np.array([0, 0, 0.012])], 1)
        small.nappe('etole', e[:, ::s], S[:, :2], np.array([0.078, 0.074]) * (-1 if j == 0 else 1))
    K.fringe(hair, 'frange_laine', tunic, P[-1], 0.085, 0.0105, rows=2, puff=0.004, jag=0.75, sway=0.05, seed=5, ends=False, normals=(0, 0, -1), lift=0.010)

    # --- Ceinture, pierres trouées, outils du tailleur ---------------------------------------------
    ring = K.smooth_line(K.ring(tunic, 0.965, 48), 4, True)
    K.strap(small, 'cuir_ceinture', tunic, ring, 0.062, 0.010, lift=0.004, n=36, closed=True, smooth=5)
    gear(small, cords, wood, tunic, cloak, glow)
    # --- Galets cousus dans l'ourlet ------------------------------------------------------------------
    for k in range(26):
        a = math.tau * (k + 0.5) / 26 + rnd.uniform(-0.05, 0.05)
        y = float(hem_line(np.array(a))) + 0.040
        if abs(math.atan2(math.sin(a), math.cos(a))) < 0.52:
            continue
        p = cloak_.point(y, a, 0.003)
        out = np.array([math.sin(a), 0, -math.cos(a)])
        r = rnd.uniform(0.0125, 0.0185)
        K.ball(small, 'galet', p, r, L.unit(out + np.array([0, rnd.uniform(-0.2, 0.2), 0])), 3, 6, 0.62)
    # --- Traits lumineux au fond des gravures ------------------------------------------------------------
    for line in lines + back_lines:
        q = stones.settle(line, 0.0004)
        if len(q) > 14:
            q = K.resample(q, max(int(L.arc_length(q)[-1] / 0.015), 8))
        L.tube(glow, 'lueur_rune', q, 0.0030, 3, up=stones.normal(q, 0.02).astype(float), flat=1.1)
    corps = [robe, coat, rock, skull, cap] + eyes.objects('oeil', 85) + bag.objects('equip', 50) + hair.objects('poil', 70) + wood.objects('bois', 50) + cords.objects('cordes', 50) + small.objects('atours', 50) + glow.objects('lueurs', 60)
    info = dict(cloak=cloak_, tunic=tunic_, hd=hd, head=hf, stones=stones, slabs=slabs, lines=lines)
    return corps, info


def C3(points, z):
    return np.array([(x, y, z) for x, y in points])


def beard(bag, hd, solid, head):
    """Longue barbe en mèches, moustache, sourcils ; deux perles de pierre."""
    jaw = [(-0.150, -0.110, 0.050), (-0.132, -0.170, 0.095), (-0.100, -0.215, 0.150), (-0.060, -0.250, 0.190), (0, -0.268, 0.214), (0.060, -0.250, 0.190), (0.100, -0.215, 0.150), (0.132, -0.170, 0.095), (0.150, -0.110, 0.050)]
    g = random.Random(5)
    for k, x in enumerate((-0.105, -0.055, 0.0, 0.055, 0.105)):  # masse du fond : on ne voit pas entre les mèches
        a = hd.at(x, -0.215 - 0.030 * (1 - abs(x) / 0.105), 0.135)
        C.lock(bag, 'barbe', [a, a + np.array([x * 0.10, -0.09, -0.050]), a + np.array([-x * 0.10, -0.20, -0.055]), a + np.array([-x * 0.26, -0.34 + abs(x), -0.045])], 0.085, up=np.broadcast_to(np.array([0, 0, -1.0]), (9, 3)), solid=solid, lift=0.0, flat=0.36)
    for layer, (count, dy, back, ln, spread, wide) in enumerate(((12, -0.018, 0.040, 0.40, 0.75, 0.040), (14, 0.000, 0.014, 0.47, 0.62, 0.034), (12, 0.022, -0.004, 0.36, 0.50, 0.028))):
        line = K.resample(hd.pts([(x, y + dy, f - back) for x, y, f in jaw]), 60)
        roots = [line[int(q)] for q in np.linspace(2, 57, count)]
        tips = []
        for i, r in enumerate(roots):
            u = np.linspace(-1, 1, count)[i]
            fall = ln * (1 - 0.52 * abs(u) ** 1.5) * g.uniform(0.85, 1.12)
            tips.append(np.array([r[0] * spread + 0.020 * math.sin(i * 2.1 + layer), r[1] - fall, -0.235 - 0.012 * layer]))
        C.mane(bag, 'barbe', solid, roots, tips, wide, seed=11 + layer, bow=0.030 + 0.012 * layer, wave=0.016, lift=0.002)
    C.brows(bag, 'barbe_courte', hd, head)
    for s in (-1, 1):  # moustache
        for k in range(5):
            a = hd.at(s * (0.008 + 0.013 * k), -0.146 - 0.003 * k, 0.256 - 0.006 * k)
            b = hd.at(s * (0.060 + 0.022 * k), -0.47 + 0.060 * k, 0.225 - 0.020 * k)
            C.lock(bag, 'barbe', [a, a * 0.72 + b * 0.28 + np.array([s * 0.014, 0.012, -0.014]), a * 0.36 + b * 0.64 + np.array([s * 0.012, 0.004, -0.010]), b], 0.024 - 0.001 * k, up=np.broadcast_to(np.array([0, 0, -1.0]), (9, 3)), solid=head, lift=0.001)
        for k in range(5):  # cheveux qui sortent de la capuche
            a = hd.at(s * (0.176 + 0.006 * k), 0.110 - 0.060 * k, 0.040 - 0.004 * k)
            b = a + np.array([s * (0.010 + 0.006 * k), -0.235 + 0.018 * k, -0.095 + 0.006 * k])
            C.lock(bag, 'barbe', [a, a * 0.6 + b * 0.4 + np.array([s * 0.010, 0, -0.024]), b], 0.030, up=np.broadcast_to(np.array([0, 0, -1.0]), (9, 3)), solid=head, lift=0.001)


def gear(small, cords, wood, tunic, cloak, glow):
    """Pendus à la ceinture : pierres trouées, maillet, ciseau, bourse."""
    g = random.Random(9)
    for k, (x, ln, r) in enumerate(((-0.112, 0.085, 0.024), (-0.100, 0.165, 0.031), (-0.118, 0.250, 0.027), (0.116, 0.120, 0.029), (0.106, 0.205, 0.024))):
        top = tunic.front(x, 0.950) + np.array([0, 0, -0.012])
        z = min(float(tunic.front(x, 0.95 - ln)[2]), float(tunic.front(x, 0.95 - ln - r)[2])) - 0.016
        c = np.array([x, 0.950 - ln, z])
        L.tube(cords, 'corde', [top, (top + c) / 2 + np.array([0, 0, -0.004]), c + np.array([0, r * 0.75, 0])], 0.0036, 4, n=6, ref=K.CORD)
        tilt = g.uniform(-0.35, 0.35)
        ring = [c + np.array([math.cos(b) * r * 0.72 * math.cos(tilt), -r * 0.35 + math.sin(b) * r * 0.80, math.cos(b) * r * 0.4 * math.sin(tilt)]) for b in np.arange(11) / 11 * math.tau]
        K.closed_tube(small, 'galet_trou', ring, r * np.array([0.42 + 0.10 * math.sin(b * 2.0 + k) for b in np.arange(11) / 11 * math.tau]), 6, (0, 0, -1))
    # maillet de buis et ciseau, sur la hanche
    for x, tall, kind in ((0.150, 0.250, 'maillet'), (-0.158, 0.215, 'ciseau')):
        p = tunic.front(x, 0.95) + np.array([0, 0, -0.022])
        q = np.array([x * 1.05, 0.95 - tall, float(tunic.front(x, 0.95 - tall)[2]) - 0.034])
        if kind == 'maillet':
            L.tube(wood, 'bois_outil', [p + np.array([0, 0.055, 0]), (p + q) / 2, q], [0.0115, 0.0100, 0.0105], 7, n=5)
            d = L.unit(q - p)
            L.tube(wood, 'bois_outil', [q - d * 0.030, q - d * 0.024, q + d * 0.045, q + d * 0.052], [0.026, 0.033, 0.041, 0.034], 9)
        else:
            L.tube(small, 'metal_outil', [p + np.array([0, 0.045, 0]), p + np.array([0, 0.040, 0]), (p + q) / 2, q], [0.0125, 0.0105, 0.0085, 0.0100], 6, n=0, flat=1.0)
            L.tube(small, 'metal_outil', [q, q + L.unit(q - p) * 0.035], [0.0110, 0.0125], 6, flat=0.30, up=np.broadcast_to(np.array([1.0, 0, 0]), (2, 3)))
        K.closed_tube(cords, 'corde', [p + np.array([0.018 * math.cos(b), -0.012 + 0.006 * math.sin(b), 0.018 * math.sin(b)]) for b in np.arange(8) / 8 * math.tau], 0.0058, 4, (0, 1, 0), ref=K.CORD)


# =============================================================================
# Bras et jambes
# =============================================================================

SLEEVE = ((-0.640, 0.136, 0.104, 0.232), (-0.46, 0.118, 0.100, 0.172), (-0.27, 0.106, 0.098, 0.120), (-0.08, 0.112, 0.108, 0.112), (0.045, 0.092, 0.092, 0.092), (0.105, 0.030, 0.030, 0.030))


def build_arm():
    print('bras', flush=True)
    ax = (L.ticks(-0.19, 0.19, 0.0036 * STEP), L.ticks(-0.72, 0.15, 0.0036 * STEP), L.ticks(-0.19, 0.30, 0.0036 * STEP))
    low = lambda a: -0.525 - 0.050 * (0.5 - 0.5 * np.cos(a)) - 0.095 * (0.5 - 0.5 * np.cos(a)) ** 3
    sl = C.Sheath(-0.74, 0.13, lambda Y, Q: C.oval(Y, Q, SLEEVE) + C.drape(Y, Q, -0.02, -0.68, 10, 0.020, 4, start=0.35) + 0.006 * np.sin(Y * 95 + 3 * np.sin(Q * 2)) * np.exp(-((Y + 0.30) / 0.09) ** 2) * (0.5 + 0.5 * np.cos(Q)), pas=0.002)
    f = L.Field(*ax)

    def cut(X, Y, Z):
        return np.maximum(low(np.arctan2(X, -Z)).astype(F) - Y, Y - F(0.050))
    C.shell(f, sl, 0.0110, (-0.2, -0.74, -0.2), (0.2, 0.14, 0.31), 0.003, cut)
    f.ell((0, 0.006, 0), (0.110, 0.108, 0.108), 0.02)
    sleeve = f.object('laine_manche', 'laine_manche', 2700)
    L.cull(sleeve, lambda p: (sl.polar(p)[1] < sl.polar(p)[2] - 0.0075) & (p[:, 1] > low(sl.polar(p)[0]) + 0.075) & (p[:, 1] < 0.03))
    # main et avant-bras
    hf = L.Field(L.ticks(-0.125, 0.125, 0.0021 * STEP), L.ticks(-0.925, -0.36, 0.0021 * STEP), L.ticks(-0.160, 0.105, 0.0021 * STEP))
    hf.path([(0, -0.34, 0.012), (0, -0.46, 0.004), (0, -0.565, 0.0)], [0.048, 0.043, 0.031], 0.02, 14)
    tips, c = C.orb_hand(hf, thin=1.02)
    for s in (-0.5, 0.0, 0.5):  # tendons et rides du dos de la main
        hf.stroke(hf.line([(s * 0.018, -0.60, -0.04), (s * 0.045, -0.675, -0.05)], 10), 0.0045, 0.0016, 0.0008)
    hf.push(lambda p, n: 0.0009 * L.fbm(p, 70, 3, 5))
    hand = hf.object('main', 'derme_main', 2350, lambda p: np.where(p[:, 1] < -0.62, 0.45, 1.0))
    L.cull(hand, lambda p: p[:, 1] > -0.43)
    # pierre fendue : éclats serrés sur un cœur qui luit
    r = 0.0655
    of = L.Field(*[L.ticks(v - 0.085, v + 0.085, 0.0019 * STEP) for v in c])
    ctr = c.astype(F)

    def split(X, Y, Z):
        X, Y, Z = np.broadcast_arrays(X, Y, Z)
        p = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)
        q = p - ctr
        rr = np.linalg.norm(q, axis=1)
        d1, d2, k = L.pmap(lambda s: L.cells(s, 12.0, 3), q / np.maximum(rr, 1e-4)[:, None] * F(r) + np.array([0.3, 0.1, 0.2], F))
        body = rr - F(r) * (0.93 + 0.13 * k)
        gap = 0.0088 - (d2 - d1) * 0.042
        d = np.maximum(body, np.maximum(gap, F(r * 0.60) - rr))
        return d.reshape(X.shape)
    of.shape(split, c - 0.084, c + 0.084, 0.001)
    of.push(lambda p, n: 0.0012 * L.fbm(p, 55, 3, 6))
    geode = of.object('pierre_fendue', 'roche_eclat', 1700, keep_largest=False)
    heart, nails, bag, cords = L.Kitbag(), L.Kitbag(), L.Kitbag(), L.Kitbag()
    K.ball(heart, 'lueur_coeur', c, r * 0.84, rows=8, sides=14)
    for at, e, out, w in tips:
        A.nail(nails, 'corne', at - e * 0.010 + out * w * 0.45, e, out, w * 2.1, 0.026, 0.36, 0.25, 0.20, 0.45, rows=4)
    ring = K.ring(hf, -0.500, 18)
    K.strap(bag, 'cuir_poignet', hf, ring, 0.085, 0.0065, n=16, closed=True, smooth=3)
    for y in (-0.468, -0.500, -0.532):
        ring = K.ring(hf, y, 14)
        n = hf.normal(ring, 0.01).astype(float)
        K.closed_tube(cords, 'corde', ring + n * 0.0085 + np.array([0, 0.006, 0]) * np.sin(np.arange(14) / 14 * math.tau)[:, None], 0.0046, 4, n, ref=K.CORD)
    slates(bag, f)
    bras = [sleeve, hand, geode] + heart.objects('coeur', 85) + nails.objects('ongles', 70) + bag.objects('atours_bras', 35) + cords.objects('cordes_bras', 50)
    return bras, dict(low=low, sheath=sl, orb=c)


def slates(bag, f):
    """Épaulière : trois rangs d'ardoises percées, cousues sur l'épaule."""
    g = random.Random(4)
    for row, (y, ln, count, start) in enumerate(((-0.070, 0.105, 9, 0.0), (-0.012, 0.100, 9, 0.5), (0.046, 0.092, 8, 0.0), (0.088, 0.074, 6, 0.5))):
        for k in range(count):
            a = math.tau * (k + start) / count + g.uniform(-0.05, 0.05)
            p = f.around(y, a)
            if p is None:
                continue
            o = np.array([math.sin(a), 0, -math.cos(a)])
            s = np.array([math.cos(a), 0, math.sin(a)])
            low = f.around(y - ln * 0.8, a)
            down = L.unit(L.unit(low - p) + o * (0.14 + g.uniform(-0.03, 0.06)) + s * g.uniform(-0.08, 0.08))
            n = np.cross(s, down)
            n = L.unit(n * (1 if n @ f.normal(p, 0.02)[0] > 0 else -1))
            w = math.tau * (0.118, 0.116, 0.092, 0.062)[row] / count * 0.62 * g.uniform(0.95, 1.12)
            q = p + n * (0.007 + 0.004 * row) - down * 0.012
            e = [g.uniform(-0.010, 0.010) for _ in range(5)]
            shape = [(-w * 0.80, 0.0), (-w * 1.02, ln * 0.45 + e[0]), (-w * 0.88, ln * 0.86 + e[1]), (-w * 0.15, ln * 1.0 + e[2]), (w * 0.70, ln * 0.92 + e[3]), (w * 1.03, ln * 0.42 + e[4]), (w * 0.82, 0.0)]
            th = 0.0085
            face = [q + s * x + down * v + n * 0.0008 for x, v in shape]
            inner = [q + (s * x + down * v) * 0.90 + down * 0.004 + n * th * 0.75 for x, v in shape]
            back = [v - n * th for v in face]
            m = len(shape)
            verts = inner + face + back
            shift = T.VARIANT * g.randrange(3)
            uv = [(v + shift + 0.004, x) for x, v in shape]
            faces, uvs = [tuple(range(m))], list(uv)
            for i in range(m):
                j = (i + 1) % m
                faces += [(i, m + i, m + j, j), (m + i, 2 * m + i, 2 * m + j, m + j)]
                uvs += [uv[i], uv[i], uv[j], uv[j]] * 2
            bag.add('ardoise', verts, faces, uvs)


def build_leg():
    print('jambes', flush=True)
    f = L.Field(L.ticks(-0.12, 0.12, 0.0036 * STEP), L.ticks(-0.72, 0.06, 0.0036 * STEP), L.ticks(-0.29, 0.13, 0.0036 * STEP))
    C.boot(f)
    for k in range(5):
        f.stroke(f.line([(-0.045, -0.565 - 0.018 * k, -0.045), (0, -0.560 - 0.020 * k, -0.075), (0.045, -0.565 - 0.018 * k, -0.045)], 10), 0.007, 0.0034, 0.002, seed=k)
    f.push(lambda p, n: 0.0014 * L.fbm(p, 34, 3, 5))
    leg = f.object('botte', 'cuir_botte', 1300)
    L.cull(leg, lambda p: p[:, 1] > 0.0)
    cords = L.Kitbag()
    for flip in (1, -1):
        K.coil(cords, 'corde', f, -0.360, -0.600, 3.0 * flip, 0.0056, n=30, center=(0, 0.004), sides=4, ref=K.CORD)
    return [leg] + cords.objects('cordes_jambe', 50)


# =============================================================================
# Peinture
# =============================================================================

def main():
    corps, info = build_body()
    bras, sleeve = build_arm()
    jambe = build_leg()
    hd, cloak, stones = info['hd'], info['cloak'], info['stones']
    zero = lambda t: np.zeros(len(t), F)

    def manteau(t):
        c, h = C.cloth(t, (34, 38, 36), (76, 80, 68), 2, hem=(0.06, 0.34), worn=(1.30, 12))
        a, r, R = cloak.polar(t.P)
        y = t.P[:, 1]
        front = np.where(t.P[:, 2] < 0.0, np.abs(t.P[:, 0]) - np.interp(y, *OPENING), 9.0)
        outer = L.step(0.012, 0.004, R - r)
        m = np.nonzero((front < 0.062) & (outer > 0) & (y < 1.44))[0]
        if len(m):
            c[m], h[m] = tape(c[m], h[m], front[m] - 0.030, y[m], 0.0235)
        rise = y - hem_line(a)
        m = np.nonzero((rise < 0.13) & (rise > 0.066) & (outer > 0) & (front > 0.05))[0]
        if len(m):
            c[m], h[m] = tape(c[m], h[m], rise[m] - 0.098, a[m] * 0.44, 0.0235)
        # grands signes brodés, usés, dans le dos
        m = np.nonzero((t.P[:, 2] > 0.05) & (outer > 0) & (y > 0.18) & (y < 1.25))[0]
        if len(m):
            x_, y_ = a[m] - np.sign(a[m]) * math.pi, y[m]
            x_ = x_ * 0.36
            ink = np.zeros(len(m), F)
            for cx, cy, size, lines in ((0.0, 0.72, 0.30, [C.spiral(3.2, 0.5, 90, 0.2)]), (-0.30, 0.44, 0.17, [C.circle(0.48), C.circle(0.28), C.circle(0.10, 12)]), (0.30, 0.44, 0.17, [C.circle(0.48), C.circle(0.28), C.circle(0.10, 12)]), (0, 0.34, 0.16, [[(0, 0.46), (0.34, 0), (0, -0.46), (-0.34, 0), (0, 0.46)], [(0, 0.24), (0.17, 0), (0, -0.24), (-0.17, 0), (0, 0.24)]])):
                q = np.nonzero((np.abs(x_ - cx) < size * 0.62) & (np.abs(y_ - cy) < size * 0.62))[0]
                ink[q] = np.maximum(ink[q], C.line_mask((x_[q] - cx) / size, (y_[q] - cy) / size, lines, 0.0125 / size))
            worn = L.step(-0.55, 0.05, L.pmap(lambda p: L.fbm(p, 24, 3, 14), t.P[m]))
            thread = 0.84 + 0.26 * np.sin((x_ + y_) * 1300) * t.fine(0.0045)[m]
            c[m] = L.mix(c[m], np.asarray((168, 150, 112), F) * thread[:, None], ink * worn * 0.85)
            h[m] += 0.0010 * ink * worn
        c, h = M.mossy(t, c, h, (70, 82, 40), 0.02 + 0.30 * L.step(1.30, 1.50, y) * L.step(0.0, 0.08, t.P[:, 2]), 21, up=0.55, thick=0.0016)
        return c, h

    def ecrue(t):
        c, h = C.cloth(t, (124, 108, 82), (182, 164, 130), 12, hem=(0.05, 0.36), worn=(1.12, 8), fold=1.15)
        band = L.step(0.0040, 0.0020, np.abs(np.abs(t.P[:, 1] - 0.205) - 0.022))
        a = np.arctan2(t.P[:, 0], -t.P[:, 2])
        zig = L.step(0.0055, 0.0030, np.abs(t.P[:, 1] - 0.205 - 0.013 * (np.abs(((a * 7.5) % 1) - 0.5) * 4 - 1)))
        c = L.mix(c, (112, 56, 34), np.maximum(band, zig) * 0.82)
        return c, h

    def capuche(t):
        c, h = C.cloth(t, (32, 36, 35), (72, 76, 66), 5, worn=(1.32, 12))
        c = L.mix(c, c * 0.45, L.step(0.55, 0.25, t.O) * 0.5)
        return M.mossy(t, c, h, (70, 82, 40), 0.08 * L.step(-0.02, 0.10, t.P[:, 2]), 23, up=0.55, thick=0.0014)

    def manche(t):
        c, h = C.cloth(t, (44, 44, 38), (88, 86, 70), 15, worn=(1.28, 12), fold=1.2)
        a, r, R = sleeve['sheath'].polar(t.P)
        rise = t.P[:, 1] - sleeve['low'](a)
        m = np.nonzero((rise < 0.075) & (rise > 0.008) & (r > R - 0.006))[0]
        if len(m):
            c[m], h[m] = tape(c[m], h[m], rise[m] - 0.040, a[m] * 0.115, 0.0220)
        return L.mix(c, c * 0.55, L.step(R - 0.006, R - 0.009, r) * 0.6), h

    fine = []
    for s in (-1, 1):
        for k in range(5):
            fine.append((info['head'].line([hd.at(s * (0.045 + 0.004 * k), -0.040 - 0.008 * k, 0.235), hd.at(s * 0.085, -0.054 - 0.009 * k, 0.225), hd.at(s * (0.125 - 0.002 * k), -0.044 - 0.010 * k, 0.175)], 12), 0.0013, 0.0005))
            fine.append((info['head'].line([hd.at(s * (0.112 + 0.004 * k), -0.080 - 0.020 * k, 0.185), hd.at(s * (0.132 + 0.003 * k), -0.110 - 0.022 * k, 0.14), hd.at(s * (0.150 + 0.001 * k), -0.130 - 0.026 * k, 0.08)], 12), 0.0013, 0.0005))

    def local(p):
        q = (p - hd.o.astype(F)) @ hd.R.astype(F) / F(hd.s)
        return q[:, 0], q[:, 1], -q[:, 2]

    def tete(t):
        c, h = A.hide(t, (122, 98, 82), (182, 156, 134), (190, 128, 104), (116, 112, 112), blotch=0.45, scale=2.4, pore=0.7, dirt=(0.62, 0.52, 0.50))
        x, y, f = local(t.P)
        rosy, wine = (176, 104, 86), (92, 58, 62)
        s = hd.s
        c = A.tone(c, t, hd.at(0, -0.108, 0.320), np.array((0.060, 0.058, 0.06)) * s, rosy, 0.60)
        for k in (-1, 1):
            c = A.tone(c, t, hd.at(k * 0.080, -0.004, 0.200), np.array((0.056, 0.038, 0.05)) * s, wine, 0.72)
            c = A.tone(c, t, hd.at(k * 0.118, -0.056, 0.185), np.array((0.050, 0.036, 0.05)) * s, rosy, 0.40)
            c = A.tone(c, t, hd.at(k * 0.200, -0.02, 0.0), np.array((0.05, 0.09, 0.06)) * s, rosy, 0.40)
        lip = np.linalg.norm(np.stack([x / 0.070, (y + 0.178) / 0.024, (f - 0.225) / 0.05], 1), axis=1)
        c = L.mix(c, (142, 82, 74), L.step(1.1, 0.7, lip) * 0.55)
        # signes au bleu de guède : spirale au front, points et traits sur les pommettes
        m = np.nonzero((f > 0.05) & (y > -0.14))[0]
        u, v = x[m], y[m]
        ink = C.line_mask(u / 0.10, (v - 0.150) / 0.10, [C.spiral(2.2, 0.46, 40, -1.6)], 0.105)
        for k in range(3):
            ink = np.maximum(ink, L.step(0.0105, 0.0070, np.hypot(np.abs(u) - 0.108 - 0.020 * k, v + 0.078 - 0.010 * k)))
        for q in (0.0, 0.016):
            ink = np.maximum(ink, C.line_mask(np.abs(u), v, [[(0.066, -0.118 - q), (0.100, -0.108 - q), (0.140, -0.080 - q)]], 0.0070))
        worn = L.step(-0.45, 0.10, L.pmap(lambda p: L.fbm(p, 85, 3, 3), t.P[m]))
        c[m] = L.mix(c[m], WOAD, ink * worn * 0.85)
        return A.lines(t, c, h, fine)

    def main_(t):
        c, h = A.hide(t, (110, 90, 78), (172, 146, 126), (178, 118, 98), (108, 106, 108), blotch=0.6, scale=2.4, pore=0.6, seed=3)
        c, h = A.veins(t, c, h, 6, 3.0, 0.7, height=0.0006)
        c = L.mix(c, (150, 88, 74), L.step(-0.80, -0.90, t.P[:, 1]) * 0.45)
        a = np.arctan2(t.P[:, 0], -t.P[:, 2])
        y = t.P[:, 1]
        ink = np.maximum(L.step(0.0030, 0.0018, np.abs(y + 0.585)), L.step(0.0030, 0.0018, np.abs(y + 0.602 - 0.005 * np.sin(a * 6))))
        return L.mix(c, WOAD, ink * 0.75), h

    def menhir(t):
        c, h = M.rock(t, (74, 80, 86), (146, 150, 148), 4, 0.35, cell=5.2, warm=(126, 118, 104))
        c = c * (0.80 + 0.26 * L.step(1.35, 1.95, t.P[:, 1]))[:, None]
        c, h = M.lichens(t, c, h, (178, 128, 52), 0.20, 15, 31, second=(150, 158, 132))
        c, h = M.lichens(t, c, h, (166, 172, 150), 0.22, 26, 37)
        y = t.P[:, 1]
        c, h = M.mossy(t, c, h, (66, 84, 34), 0.14 + 0.36 * L.step(1.62, 1.36, y), 41, up=0.30)
        d = np.full(len(t), 9.0, F)
        for line in info['lines']:
            m = np.nonzero(np.all((t.P > line.min(0) - 0.05) & (t.P < line.max(0) + 0.05), 1))[0]
            d[m] = np.minimum(d[m], L.seg_dist(t.P[m], line[::2] if len(line) > 12 else line)[0])
        c = L.mix(c, (46, 128, 146), L.step(0.017, 0.003, d) * 0.60)
        return c, h

    def eclat(t):
        c, h = M.rock(t, (66, 70, 76), (150, 152, 150), 14, 0.4, cell=20)
        d = np.linalg.norm(t.P - sleeve['orb'].astype(F), axis=1)
        return L.mix(c, (90, 210, 222), L.step(0.0625, 0.048, d) * 0.95), h

    def lueur(t):
        n = L.fbm(t.P, 60, 3, 3)
        return L.mix(*GLOW, L.step(-0.5, 0.5, n)), zero(t)

    def coeur(t):
        n = L.fbm(t.P, 45, 3, 5)
        return L.mix((60, 180, 204), (214, 252, 250), L.step(-0.45, 0.35, n)), zero(t)

    recipes = {
        'laine_ecrue': ecrue, 'laine_manteau': manteau, 'laine_capuche': capuche, 'laine_manche': manche,
        'derme_tete': tete, 'derme_main': main_, 'roche_menhir': menhir, 'roche_eclat': eclat,
        'lueur_rune': lueur, 'lueur_coeur': coeur, 'lueur_oeil': pale_eye,
        'cuir_ceinture': lambda t: M.leather(t, (52, 35, 24), (98, 66, 42), 0.062, seed=4),
        'cuir_poignet': lambda t: M.leather(t, (58, 40, 28), (104, 72, 48), 0.085, seed=6),
        'cuir_botte': lambda t: M.leather(t, (44, 32, 24), (92, 66, 46), seed=8),
        'metal_outil': lambda t: M.iron(t, (72, 70, 68), (128, 124, 118), seed=5),
    }
    swatches = {
        'barbe': T.Swatch(C.hair_tile((96, 90, 78), (162, 156, 142), (224, 220, 208), 5, 15), 0.30, 0.10, 1.35, unit=True),
        'barbe_courte': T.Swatch(M.strand_tile((92, 84, 72), (168, 162, 148), (232, 228, 216), 9, 22, gap=0.6), 0.05, 0.10, 1.2, unit=True),
        'corde': T.Swatch(lambda t: M.cord(t, (84, 66, 42), (172, 148, 106), K.CORD, seed=3), 0.1634, math.tau * K.CORD, 1.6, wrap=True, lie='across'),
        'bois_perche': T.Swatch(lambda t: M.bark(t, (78, 66, 52), (146, 130, 106), seed=5, across=110, along_=8, lichen=(150, 158, 122)), 0.40, 0.17, 0.9, wrap=True, lie='across'),
        'bois_outil': T.Swatch(lambda t: M.bark(t, (112, 80, 48), (176, 138, 90), seed=9, across=60, along_=5, deep=0.4), 0.30, 0.20, 0.8, wrap=True, lie='across'),
        'etole': T.Swatch(stole_paint, 1.215, 0.160, 1.35, v0=-0.080),
        'frange_laine': T.Swatch(M.strand_tile((96, 78, 52), (160, 140, 102), (204, 186, 146), 6, 18, gap=0.7), 0.10, 0.13, 1.0, unit=True),
        'galet': T.Swatch(M.speckle_tile((128, 130, 126), (84, 84, 84), 5), 0.05, 0.10, 0.9, unit=True),
        'galet_trou': T.Swatch(lambda t: M.rock(t, (112, 112, 108), (182, 180, 170), 17, 0.6, cell=40), 0.16, 0.075, 1.1, wrap=True, lie='across'),
        'ardoise': T.Swatch(slate_paint, 0.125, 0.115, 1.1, v0=-0.0575, variants=3),
        'corne': T.Swatch(lambda t: M.horn(t, (96, 78, 58), (160, 138, 104), 6), 0.030, 0.034, 1.3, v0=-0.017),
    }
    face_at = hd.at(0, -0.03, 0.2)

    def regions(ob, p):
        if ob.name == 'tete':
            return np.where((p[:, 2] < -0.095) & (p[:, 1] > 1.52), 1, 0)
        if ob.name == 'pierre_menhirs':
            return np.where(p[:, 2] < 0.31, 1, 0)
        if ob.name == 'laine_manteau':
            return np.where(p[:, 2] > 0.04, 1, 0)
        return None

    def density(ob, p):
        n = len(p)
        if ob.name == 'tete':
            return np.where(np.linalg.norm(p - face_at, axis=1) < 0.13, 2.9, 0.8)
        if ob.name == 'laine_manteau':
            return np.where(p[:, 1] > 1.2, 0.95, 0.72)
        for start, value in (('oeil', 4.0), ('main', 1.7), ('pierre_menhirs', 0.92), ('pierre_fendue', 1.5), ('laine_capuche', 1.35), ('laine_tunique', 0.85), ('laine_manche', 1.0), ('lueurs', 0.8), ('coeur', 0.8), ('botte', 0.7)):
            if ob.name.startswith(start):
                return np.full(n, value)
        return np.full(n, 0.9)

    print('peinture', flush=True)
    T.finish({'sorcier_corps': corps, 'sorcier_bras': bras, 'sorcier_jambe': jambe}, os.path.join(DEST, 'monstres.png'), os.path.join(DEST, 'monstres.glb'), recipes, swatches, density=density, regions=regions, shadows=FLESH, **QUALITY)


def slate_paint(t):
    """Ardoise fendue : feuillets, bords clairs, trou de couture."""
    def one(t, k):
        P = np.stack([t.V, t.S, t.S * 0 + k], 1).astype(F)
        a = L.fbm(P, np.array([14, 9, 1], F), 4, 3 + k)
        c = L.mix(((46, 52, 60), (52, 56, 58), (44, 50, 62))[k], ((104, 112, 122), (112, 114, 112), (96, 106, 122))[k], L.step(-0.45, 0.45, a))
        leaf = L.step(0.86, 0.97, L.ridges(P, np.array([10, 24, 1], F), 2, 8 + k))
        c = c * (1 - 0.35 * leaf)[:, None]
        c, h = M.lichens(t, c, -0.0010 * leaf + 0.0006 * a, (172, 166, 118), 0.18, 34, 5 + k)
        hole = np.hypot(t.V, t.S - 0.018)
        c = L.mix(c, (18, 18, 20), L.step(0.0058, 0.0042, hole))
        return c * (0.70 + 0.30 * L.step(0.0, 0.035, t.S))[:, None], h
    return t.by_variant(one)


def pale_eye(t):
    """Œil de sorcier : iris presque blanc, cerné de sombre, qui éclaire."""
    a, th = t.S, t.V * math.tau
    x, y = a * np.cos(th), a * np.sin(th)
    fib = L.gnoise(np.stack([np.cos(th) * 9, np.sin(th) * 9, a * 5], 1).astype(F), 5)
    c = L.mix((150, 168, 166), (74, 70, 70), L.step(0.30, 0.75, a))
    ir = L.mix((226, 254, 252), (62, 176, 196), L.step(0.04, 0.36, a + 0.06 * fib))
    c = L.mix(c, ir, L.step(0.420, 0.385, a))
    c = L.mix(c, (14, 40, 50), L.step(0.050, 0.0, np.abs(a - 0.415)) * 0.85)
    c = L.mix(c, (10, 26, 34), L.step(0.115, 0.085, a))
    return c * (1 - 0.55 * L.step(0.05, 0.46, y))[:, None], np.zeros(len(t), F)


if __name__ == '__main__':
    main()
