"""Atelier des boss à taille d'homme d'Opus (sorciers, chevaliers) : robes et manches à plis, tête
et mains d'homme, mèches de barbe, tissus et broderies. S'ajoute aux outils des trolls
(tools/concepts/ia/troll/opus_*.py), dont il garde le repère : y en haut, -z devant, mètres.
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(HERE), os.path.join(os.path.dirname(HERE), 'troll')]
import bpy  # avant bmesh, que la boîte à outils importe
import numpy as np

import opus_anatomie as A
import opus_atours as K
import opus_lib as L
import opus_matieres as M
import opus_peinture as T

F = np.float32


# --- Étoffes en volume : un rayon par angle et par hauteur ---------------------------------------

class Sheath:
    """Étoffe qui tombe autour d'un axe vertical : rayon tabulé selon la hauteur et l'angle (0 :
    devant, pi/2 : côté +x). radius(Y, A) reçoit et rend des tableaux (hauteurs, angles)."""

    def __init__(self, y0, y1, radius, centre=(0.0, 0.0), na=1440, pas=0.003):
        self.y0, self.y1, self.centre, self.na = y0, y1, centre, na
        self.ys = np.linspace(y0, y1, int((y1 - y0) / pas) + 2)
        self.angles = np.arange(na) / na * math.tau - math.pi
        Y, Q = np.meshgrid(self.ys, self.angles, indexing='ij')
        self.R = np.asarray(radius(Y, Q), F)
        dy = np.gradient(self.R, self.ys, axis=0)
        da = (np.roll(self.R, -1, 1) - np.roll(self.R, 1, 1)) / (2 * math.tau / na) / np.maximum(self.R, 0.02)
        self.G = np.sqrt(1 + dy ** 2 + da ** 2).astype(F)

    def _rows(self, y):
        q = np.clip((y - self.y0) / (self.y1 - self.y0), 0, 1) * (len(self.ys) - 1)
        k = np.minimum(q.astype(int), len(self.ys) - 2)
        return k, (q - k).astype(F)

    def _cols(self, a):
        q = (np.asarray(a) + math.pi) / math.tau * self.na
        i = np.floor(q).astype(int)
        return i % self.na, (i + 1) % self.na, (q - i).astype(F)

    def dist(self, X, Y, Z, off=0.0):
        """Distance signée à l'étoffe épaissie de off (grilles de Field.shape)."""
        x, z = X[:, 0, 0] - self.centre[0], Z[0, 0, :] - self.centre[1]
        r = np.sqrt(x[:, None] ** 2 + z[None] ** 2)
        i, j, f = self._cols(np.arctan2(x[:, None], -z[None]))
        k, g = self._rows(Y[0, :, 0])
        R = self.R[k] * (1 - g)[:, None] + self.R[k + 1] * g[:, None]
        G = self.G[k]
        out = np.empty((len(k), len(x), len(z)), F)
        for q in range(len(k)):
            out[q] = (r - (R[q][i] * (1 - f) + R[q][j] * f) - off) / G[q][i]
        return out.transpose(1, 0, 2)

    def polar(self, p):
        """(angle, rayon, rayon de l'étoffe) de chaque point."""
        x, z = p[:, 0] - F(self.centre[0]), p[:, 2] - F(self.centre[1])
        a = np.arctan2(x, -z)
        i, j, f = self._cols(a)
        k, g = self._rows(p[:, 1])
        R = (self.R[k, i] * (1 - f) + self.R[k, j] * f) * (1 - g) + (self.R[k + 1, i] * (1 - f) + self.R[k + 1, j] * f) * g
        return a, np.hypot(x, z), R

    def arc(self, y, a):
        """Longueur d'étoffe, plis compris, du milieu du dos (a = -pi) à l'angle a, à la hauteur y."""
        if not hasattr(self, 'S'):
            da = math.tau / self.na
            slope = (np.roll(self.R, -1, 1) - np.roll(self.R, 1, 1)) / (2 * da)
            step = np.sqrt(self.R ** 2 + slope ** 2) * da
            self.S = np.concatenate([np.zeros((len(self.ys), 1), F), np.cumsum((step + np.roll(step, -1, 1)) / 2, 1)], 1).astype(F)
        y, a = np.broadcast_arrays(np.asarray(y, float), np.asarray(a, float))
        k, g = self._rows(y)
        q = np.clip((a + math.pi) / math.tau * self.na, 0, self.na - 1e-6)
        i = q.astype(int)
        f = q - i
        row = lambda m: self.S[m, i] * (1 - f) + self.S[m, i + 1] * f
        return row(k) * (1 - g) + row(k + 1) * g

    def ahead(self, p):
        """Longueur d'étoffe depuis le milieu du devant : positive du côté +x."""
        a = np.arctan2(p[:, 0] - F(self.centre[0]), -(p[:, 2] - F(self.centre[1])))
        return self.arc(p[:, 1], a) - self.arc(p[:, 1], 0.0)

    def behind(self, p):
        """Longueur d'étoffe depuis le milieu du dos : positive du côté +x (à droite, vu de dos)."""
        a = np.arctan2(p[:, 0] - F(self.centre[0]), -(p[:, 2] - F(self.centre[1])))
        s = self.arc(p[:, 1], a)
        return np.where(a > 0, self.arc(p[:, 1], math.pi) - s, -s)

    def from_edge(self, p, opening):
        """Longueur d'étoffe depuis le bord d'une ouverture du devant ; opening : (hauteurs, demi-largeurs)."""
        half = np.interp(self.ys, *opening)
        c = self.na // 2
        far = self.R[:, c:] * np.sin(self.angles[c:]) >= half[:, None]
        right = self.angles[c + np.argmax(far, 1)]
        far = -self.R[:, c::-1] * np.sin(self.angles[c::-1]) >= half[:, None]
        left = self.angles[c - np.argmax(far, 1)]
        a = np.arctan2(p[:, 0] - F(self.centre[0]), -(p[:, 2] - F(self.centre[1])))
        s = self.arc(p[:, 1], a)
        return np.where(a > 0, s - self.arc(p[:, 1], np.interp(p[:, 1], self.ys, right)), self.arc(p[:, 1], np.interp(p[:, 1], self.ys, left)) - s)

    def angle_behind(self, y, s):
        """Angle du point situé à la longueur s du milieu du dos (inverse de behind)."""
        self.arc(0.0, 0.0)
        k = int(np.clip(round((y - self.y0) / (self.y1 - self.y0) * (len(self.ys) - 1)), 0, len(self.ys) - 1))
        row = self.S[k]
        return float(np.interp(-s if s < 0 else row[-1] - s, row, np.linspace(-math.pi, math.pi, self.na + 1)))

    def point(self, y, a, off=0.0):
        """Point de l'étoffe à la hauteur y, dans la direction a."""
        k, g = self._rows(np.array([y]))
        i, j, f = self._cols(np.array([a]))
        r = float(((self.R[k, i] * (1 - f) + self.R[k, j] * f) * (1 - g) + (self.R[k + 1, i] * (1 - f) + self.R[k + 1, j] * f) * g)[0]) + off
        return np.array([self.centre[0] + math.sin(a) * r, y, self.centre[1] - math.cos(a) * r])


def oval(Y, Q, rows):
    """Rayon d'une section ovale ; rows : (hauteur, demi-largeur x, demi-profondeur devant,
    demi-profondeur derrière), de bas en haut."""
    rows = np.asarray(rows, float)
    y = Y[:, 0]
    s = [_smooth(y, rows[:, 0], rows[:, k]) for k in range(1, 4)]
    a, front, back = (v[:, None] for v in s)
    w = 0.5 + 0.5 * np.cos(Q)
    b = back + (front - back) * L.step(0.25, 0.75, w)
    return a * b / np.sqrt((b * np.sin(Q)) ** 2 + (a * np.cos(Q)) ** 2)


def _smooth(x, xs, ys):
    """Interpolation douce qui passe par les points (Hermite, sans dépassement marqué)."""
    m = np.gradient(ys, xs)
    k = np.clip(np.searchsorted(xs, x) - 1, 0, len(xs) - 2)
    h = xs[k + 1] - xs[k]
    t = np.clip((x - xs[k]) / h, 0, 1)
    return (2 * t ** 3 - 3 * t ** 2 + 1) * ys[k] + (t ** 3 - 2 * t ** 2 + t) * h * m[k] + (-2 * t ** 3 + 3 * t ** 2) * ys[k + 1] + (t ** 3 - t ** 2) * h * m[k + 1]


def drape(Y, Q, top, low, count, depth, seed=1, start=0.35, drift=0.22, sharp=1.4, wave=0.045, gather=0.0, hollow=0.30):
    """Plis qui naissent entre top et low et s'ouvrent vers low. depth : saillie (m) ; start : part
    de la hauteur où naissent les plis les plus courts ; gather : fronces fines serrées sous top ;
    hollow : part de chaque pli prise en creux tout autour (0,30 resserre l'étoffe entière ; 0 : les
    plis s'ajoutent au rayon donné)."""
    g = np.random.default_rng(seed)
    out = np.zeros(Y.shape, F)
    y = Y[:, 0]
    a = Q[0]
    phase = g.uniform(0, math.tau)
    for k in range(count):
        c = math.tau * (k + g.uniform(-0.30, 0.30)) / count + phase
        w = math.tau / count * g.uniform(0.80, 1.45)
        born = low + (top - low) * (g.uniform(start, 1.0) if k % 3 else 1.0)
        s = np.clip((born - y) / (born - low), 0, 1)
        amp = depth * g.uniform(0.55, 1.45) * s ** 0.75
        way = c + drift * g.uniform(-1, 1) * s ** 1.6 + wave * np.sin(y * g.uniform(5, 9) + g.uniform(0, 6)) * s
        u = (a[None] - way[:, None] + math.pi) % math.tau - math.pi
        wide = w * (0.62 + 0.38 * s)
        u = np.clip(np.abs(u) / wide[:, None], 0, 1)
        ridge = (0.5 + 0.5 * np.cos(math.pi * u)) ** sharp
        out += (amp[:, None] * (ridge - hollow)).astype(F)
    if gather:
        s = np.clip(1 - (top - y) / 0.16, 0, 1) * (y <= top)
        n = count * 3
        out += (gather * s[:, None] * np.abs(np.sin(a[None] * n / 2 + 0.6 * np.sin(a[None] * 5 + seed)))).astype(F)
    return out


def shell(f, sheath, thick, lo, hi, k=0.004, mask=None, op='add', off=0.0):
    """Étoffe creuse d'épaisseur thick ; mask(X, Y, Z) : distance signée à la partie gardée
    (négatif : gardé), pour ouvrir un manteau devant ou découper un ourlet."""
    def fn(X, Y, Z):
        d = sheath.dist(X, Y, Z, off)
        d = np.maximum(d, -d - thick)
        if mask is not None:
            m = mask(X, Y, Z)
            h = np.maximum(0.006 - np.abs(d - m), 0) / 0.006
            d = np.maximum(d, m) + h * h * 0.006 * 0.25
        return d
    f.shape(fn, lo, hi, k, op)


# --- Tête d'homme, en unités de troll (œil : 0,032) puis mise à l'échelle ----------------------------

HEAD = 0.47  # une tête d'homme un peu héroïque : 29 cm du menton au crâne


def old_head(f, at, scale=HEAD, pitch=0.0, yaw=0.0, gaunt=1.0, nose=1.0, hook=1.0, brow=1.0, frown=1.0, age=1.0, ears=True, neck=True, slant=0.12, lids=0.50, droop=0.06, tip=1.0):
    """Vieil homme maigre : crâne, arcade, orbites creuses, nez long, lèvres minces, rides. Rend le
    repère de la tête : (x, y, f) avec les yeux en (±0.080, -0.002, 0.186)."""
    h = A.Local(f, at, pitch=pitch, scale=scale, yaw=yaw)
    if neck:
        h.path([(0, -0.10, -0.045), (0, -0.30, -0.050), (0, -0.52, -0.075)], [0.120, 0.112, 0.135], 0.05, 12)
        h.path([(0.095, -0.16, -0.06), (0.062, -0.34, 0.030), (0.026, -0.47, 0.058)], [0.020, 0.022, 0.016], 0.024, 14, both=True)
        h.ell((0, -0.355, 0.058), (0.022, 0.032, 0.026), 0.024)
    h.ell((0, 0.100, -0.032), (0.186, 0.206, 0.240), 0.05)
    h.ell((0, 0.118, 0.110), (0.150, 0.118, 0.106), 0.05)
    h.ell((0, -0.085, 0.082), (0.138, 0.185, 0.134), 0.06)
    h.path([(-0.152, -0.070, 0.000), (-0.142, -0.176, 0.045), (-0.080, -0.252, 0.158), (0, -0.270, 0.196), (0.080, -0.252, 0.158), (0.142, -0.176, 0.045), (0.152, -0.070, 0.000)], [0.040, 0.043, 0.041, 0.044, 0.041, 0.043, 0.040], 0.04, 30)
    h.ell((0.102, -0.054, 0.158), (0.054, 0.028, 0.044), 0.042, (0, -0.5, 0.22), both=True)            # pommettes
    if gaunt:                                                                                            # joues creuses
        h.ell((0.138, -0.140, 0.140), (0.024 * gaunt, 0.050, 0.046), 0.044, None, 'cut', both=True)
    h.ell((0.186, 0.055, 0.110), (0.030, 0.060, 0.060), 0.036, None, 'cut', both=True)                 # tempes
    b = 0.026 * brow
    h.path([(-0.152, 0.022, 0.138), (-0.104, 0.058, 0.196), (-0.042, 0.040, 0.232), (0, 0.026, 0.230), (0.042, 0.040, 0.232), (0.104, 0.058, 0.196), (0.152, 0.022, 0.138)], [b * 0.75, b * 1.04, b * 1.08, b * 0.84, b * 1.08, b * 1.04, b * 0.75], 0.018, 40)
    h.ell((0.080, -0.006, 0.240), (0.047, 0.030, 0.040), 0.018, None, 'cut', both=True)
    A.eye_hole(h, 0.080, -0.002, 0.186, 0.0320, wide=1.04, tall=lids, slant=slant, droop=droop)
    # nez long et busqué
    n = 0.030 * hook
    h.path([(0, 0.026, 0.222), (0, -0.008, 0.262 + n * 0.3), (0, -0.052, 0.296 + n * 0.5), (0, -0.104, 0.318)], [0.019, 0.0225 * nose, 0.0245 * nose, 0.026 * nose], 0.013, 26)
    h.ell((0, -0.112 - 0.006 * hook, 0.316 + 0.006 * hook), (0.032 * nose, 0.030 * tip, 0.032 * tip), 0.012)
    h.ell((0.030 * nose, -0.110, 0.280), (0.020, 0.019, 0.030), 0.016, (0, 0.2, -0.25), both=True)
    h.path([(0.018, -0.140, 0.300), (0.022, -0.124, 0.286), (0.024, -0.106, 0.268)], [0.0085, 0.0105, 0.006], 0.005, 10, 'cut', both=True)
    # bouche mince, coins tombants
    h.path([(-0.072, -0.184, 0.186), (-0.034, -0.172, 0.226), (0, -0.174, 0.236), (0.034, -0.172, 0.226), (0.072, -0.184, 0.186)], [0.003, 0.0052, 0.0060, 0.0052, 0.003], 0.004, 26, 'cut')
    h.path([(-0.068, -0.172, 0.194), (-0.030, -0.159, 0.232), (0, -0.163, 0.240), (0.030, -0.159, 0.232), (0.068, -0.172, 0.194)], [0.006, 0.0095, 0.0090, 0.0095, 0.006], 0.008, 26)
    h.path([(-0.062, -0.193, 0.192), (0, -0.193, 0.238), (0.062, -0.193, 0.192)], [0.006, 0.0125, 0.006], 0.008, 22)
    h.ell((0, -0.262, 0.210), (0.050, 0.034, 0.038), 0.022)
    if ears:
        h.ell((0.196, -0.020, -0.012), (0.019, 0.074, 0.046), 0.010, (0.12, 0.45, 0.10), both=True)
        h.ell((0.214, -0.012, 0.004), (0.013, 0.050, 0.028), 0.008, (0.12, 0.45, 0.10), 'cut', both=True)
        h.path([(0.200, 0.046, 0.026), (0.214, 0.056, -0.014), (0.215, 0.010, -0.052), (0.208, -0.052, -0.038), (0.198, -0.086, 0.002)], [0.0085, 0.010, 0.010, 0.0095, 0.014], 0.006, 24, both=True)
        h.path([(0.204, 0.022, 0.012), (0.212, -0.008, -0.022), (0.206, -0.042, -0.014)], [0.005, 0.0065, 0.005], 0.007, 14, both=True)
        h.ell((0.196, -0.030, 0.026), (0.010, 0.014, 0.009), 0.007, both=True)
    # rides : front, lion, pattes d'oie, poches, sillons du nez à la bouche
    if age:
        for k, (y, w) in enumerate(((0.098, 0.118), (0.126, 0.124), (0.155, 0.112), (0.182, 0.088))):
            h.stroke([(x * w, y + 0.007 * math.sin(x * 2.4 + k) - 0.016 * x * x, 0.215) for x in np.linspace(-1, 1, 7)], 0.0086, 0.0040 * age, 0.0022, wobble=0.004 / scale * 0.4, seed=k)
    h.stroke([(0.013, 0.020, 0.255), (0.020, 0.052, 0.250), (0.012, 0.086, 0.232)], 0.0072, 0.0072 * frown, 0.002, both=True)
    if age:
        for k in range(4):
            h.stroke([(0.120, -0.002 - 0.009 * k, 0.176), (0.146, 0.004 - 0.018 * k, 0.140), (0.166, 0.010 - 0.030 * k, 0.095)], 0.0052, 0.0030 * age, 0.0012, both=True)
        for k in range(3):
            h.stroke([(0.044, -0.036 - 0.011 * k, 0.226), (0.080, -0.050 - 0.012 * k, 0.214), (0.116, -0.040 - 0.013 * k, 0.180)], 0.0058, 0.0028 * age, 0.0012, both=True)
        h.stroke([(0.046, -0.094, 0.262), (0.084, -0.140, 0.222), (0.098, -0.205, 0.172)], 0.0095, 0.0082 * age, 0.0026, both=True)
        h.stroke([(0.104, -0.076, 0.196), (0.130, -0.126, 0.146), (0.132, -0.190, 0.108)], 0.0085, 0.0056 * age, 0.0022, both=True)
        h.stroke([(-0.05, -0.226, 0.226), (0, -0.232, 0.240), (0.05, -0.226, 0.226)], 0.0095, 0.0050 * age, 0.002)
        for x in (-0.050, -0.030, -0.010, 0.012, 0.032, 0.052):
            h.stroke([(x, -0.140, 0.246), (x * 1.04, -0.156, 0.252)], 0.0040, 0.0018 * age, 0.0006, n=8)
    return h


def eyes(bag, h, mats, gaze=(0.10, -0.06), rings=7, sides=16, r=0.0322):
    """Les deux yeux de old_head ; mats : matière à gauche (-x) puis à droite."""
    for s, mat in zip((-1, 1), mats):
        A.eyeball(bag, mat, h.at(s * 0.080, -0.002, 0.186), h.R @ np.array([s * gaze[0], gaze[1], -1.0]), r * h.s, rings=rings, sides=sides)


# --- Main qui tient une sphère par le dessus ---------------------------------------------------------

def orb_hand(f, y=-0.800, z=-0.030, orb=0.070, thin=1.0, reach=1.0, wrist=(0, -0.560, 0.0), knots=1.0, spread=(-1.30, -0.44, 0.44, 1.30)):
    """Main osseuse, la paume sur une sphère : quatre doigts devant, le pouce derrière. Presque
    symétrique, car la même maille sert aux deux bras. Rend les bouts des doigts : (point,
    direction, dehors, rayon) pour les ongles, et le centre de la sphère."""
    c = np.array([0.0, y, z])
    palm = c + np.array([0, orb + 0.026, 0.004])
    w = np.asarray(wrist, float)
    f.path([w, (w + palm) / 2 + np.array([0, 0.004, 0.003]), palm + np.array([0, 0.018, 0])], [0.031 * thin, 0.0245 * thin, 0.027 * thin], 0.012, 14)
    f.ell(palm + np.array([0, 0.006, -0.004]), (0.040, 0.019, 0.037), 0.014)
    f.ell(w + np.array([0.022 * thin, -0.012, 0.004]), (0.010, 0.014, 0.012), 0.010, both=True)
    tips = []
    for k, a in enumerate(list(spread) + [math.pi]):
        d = np.array([math.sin(a), 0, -math.cos(a)])
        thumb = k == len(spread)
        ln = (0.93, 1.06, 1.02, 0.88)[k % 4] * reach if not thumb else 0.80 * reach
        r = (0.0118 if not thumb else 0.0135) * thin
        R = orb + r * 0.95
        pts, rad = [], []
        # l'angle part du sommet de la sphère et descend le long du doigt
        for q, rr, bulk in ((0.30, 0.86, 1.22), (0.72, 1.03, 1.30 * knots), (1.12, 1.03, 0.96), (1.50, 1.10, 1.22 * knots), (1.88, 1.05, 0.92), (2.20, 1.09, 1.10 * knots), (2.52, 1.04, 0.84), (2.80, 1.00, 0.62)):
            b = q * (0.66 + 0.34 * ln)
            pts.append(c + (d * math.sin(b) + np.array([0, 1.0, 0]) * math.cos(b)) * (R * rr))
            rad.append(r * bulk)
        f.path(pts, rad, 0.0045, 30)
        f.path([palm + d * 0.012 + np.array([0, 0.014, 0]), pts[0] + np.array([0, 0.006, 0]), pts[1]], [r * 0.55, r * 0.62, r * 0.50], 0.007, 12)  # tendon
        e = L.unit(pts[-1] - pts[-2])
        tips.append((pts[-1], e, L.unit(pts[-1] - c), r * 0.62))
    return tips, c


# --- Mèches : barbe, cheveux, crins ------------------------------------------------------------------

LOCK = np.array([0.42, 0.86, 1.0, 0.98, 0.86, 0.66, 0.42, 0.18, 0.03])


def brows(bag, mat, h, head, long_=1.0, rows=2, lift=0.0, seed=3):
    """Sourcils broussailleux de old_head, en franges qui suivent l'arcade."""
    s_ = h.s
    crest = ((0.022, 0.030, 0.246), (0.052, 0.052, 0.240), (0.086, 0.070, 0.222), (0.118, 0.070, 0.192), (0.146, 0.050, 0.152), (0.162, 0.024, 0.118))
    for s in (-1, 1):
        for k in range(rows):
            line = head.settle([h.at(s * x, y + lift + 0.013 * k, f) for x, y, f in crest])
            way = h.R @ np.array([s * 0.72, 0.10 + 0.26 * k, -0.80])
            ln = 0.062 * s_ * long_ * (1 - 0.18 * k)
            K.fringe(bag, mat, head, line, [ln * 0.7, ln, ln * 1.25, ln * 1.45, ln * 1.2], 0.0092 * s_, rows=3, lift=0.004 * s_, puff=0.010 * s_, jag=0.40, way=way, gravity=0.30, sway=0.16, seed=seed + k + 3 * (s > 0), sink=0.004 * s_)


def lock(bag, mat, points, width, up=None, flat=0.42, sides=5, n=9, twist=0.0, prof=LOCK, solid=None, lift=0.0):
    """Une mèche épaisse et souple : tube aplati qui finit en pointe ; tuile S du pied à la pointe,
    V autour. solid : volume qu'elle ne doit pas traverser (à lift près)."""
    P = L.spline(points, n)
    if solid is not None:
        for _ in range(4):
            v = solid.value(P).astype(float)
            P = P + solid.normal(P, 0.012).astype(float) * np.clip(lift + width * flat * 0.45 - v, 0, 0.05)[:, None]
        P = K.smooth_line(P, 1)
    r = width / 2 * np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(prof)), prof)
    T_, N, B = L.frames(P, up)
    S = L.arc_length(P)
    a = np.arange(sides) / sides * math.tau
    rows = []
    for i in range(n):
        b = a + twist * i / (n - 1)
        rows.append(P[i] + r[i] * (flat * np.cos(b)[:, None] * N[i] + np.sin(b)[:, None] * B[i]))
    bag.grid(mat, np.array(rows), S / S[-1], np.linspace(0, 1, sides + 1), closed=True, grads=np.repeat(S / S[-1], sides))
    return P


def mane(bag, mat, solid, roots, tips, widths, seed=1, bow=0.030, wave=0.012, lift=0.004, flat=0.42, n=9, sides=5, front=(0, 0, -1.0), waves=2.2):
    """Rangée de mèches de roots à tips : elles partent vers l'avant, puis tombent en ondulant."""
    g = random.Random(seed)
    out = []
    for i, (a, b) in enumerate(zip(np.asarray(roots, float), np.asarray(tips, float))):
        d = b - a
        w = widths[i] if np.ndim(widths) else widths
        side = L.unit(np.cross(d, front))
        ph, q = g.uniform(0, 6), []
        for t in (0.0, 0.14, 0.34, 0.56, 0.78, 1.0):
            s = math.sin(ph + t * waves * math.tau / 2.2)
            q.append(a + d * t + np.asarray(front, float) * bow * math.sin(min(t * 2.2, 1.0) * math.pi * 0.62) * (1 - 0.45 * t) + side * wave * s * (0.25 + t) + np.array([0, 0.010 * math.sin(math.pi * min(t * 3, 1)), 0]))
        out.append(lock(bag, mat, q, w * g.uniform(0.82, 1.2), up=np.broadcast_to(np.asarray(front, float), (n, 3)), flat=flat, sides=sides, n=n, twist=g.uniform(-0.7, 0.7), solid=solid, lift=lift))
    return out


def hair_tile(root, mid, tip, seed=0, strands=16, tangle=0.05):
    """Mèche de cheveux : brins longs, reflets par paquets, pointes claires."""
    return M.strand_tile(root, mid, tip, seed, strands, wave=tangle, gap=0.62, grow=0.85, short=0.55)


# --- Tissus ----------------------------------------------------------------------------------------------

def cloth(t, low, high, seed=0, nap=1.0, fold=1.0, worn=(1.22, 10), dust=(118, 104, 82), hem=None, mud=(66, 54, 42), patchy=0.5, velvet=0.0):
    """Laine ou velours : plages de teinte, fibres, creux des plis assombris, arêtes usées, bas
    crotté. hem : (hauteur du bas, hauteur où la boue s'arrête) ; velvet : reflet des plis."""
    P = t.P
    a = L.pmap(lambda p: L.fbm(p, 5.0, 4, seed + 1), P)
    b = L.pmap(lambda p: L.fbm(p, 17, 3, seed + 2), P)
    c = L.mix(low, high, L.step(-0.5, 0.5, a * patchy * 2 + 0.35 * b))
    warp = L.pmap(lambda p: L.gnoise(p, seed + 3), P * np.array([330, 34, 330], F)) * t.fine(0.0040)
    weft = L.pmap(lambda p: L.gnoise(p, seed + 4), P * np.array([46, 300, 46], F)) * t.fine(0.0042)
    pill = L.pmap(lambda p: L.gnoise(p * 150, seed + 5), P) * t.fine(0.0060)
    c = c * (1 + (0.085 * warp + 0.075 * weft + 0.060 * pill) * nap)[:, None]
    h = (0.00035 * warp + 0.00030 * weft + 0.00040 * pill) * nap
    deep = np.clip(-t.C2 / 90, 0, 1) * fold
    c = c * (1 - 0.34 * deep)[:, None]
    ridge = np.clip(t.C2 / 70, 0, 1) * fold
    c = L.mix(c, np.minimum(c * (1.16 + velvet) + 5 + 22 * velvet, 255), ridge * 0.7)
    edge = L.step(70, 260, t.C1) * L.step(-0.35, 0.30, b)
    c = L.mix(c, np.minimum(c * worn[0] + worn[1], 255), edge * 0.7)
    if dust is not None:
        c = L.mix(c, dust, L.step(0.10, 0.55, L.pmap(lambda p: L.fbm(p, 3.1, 3, seed + 6), P) + 0.12 * t.U) * 0.20)
    if hem is not None:
        n = L.pmap(lambda p: L.fbm(p, np.array([15, 6, 15], F), 4, seed + 7), P)
        w = L.step(hem[1], hem[0], P[:, 1] + (hem[1] - hem[0]) * 0.75 * n)
        c = L.mix(c, np.asarray(mud, F) * (0.9 + 0.35 * b)[:, None], w * 0.82)
    return c, h


def gold(t, c, h, on, seed=0, low=(118, 82, 34), high=(224, 184, 104), rise=0.0011, stitch=0.0042, lean=1.0):
    """Broderie d'or là où on vaut 1 : fils couchés en biais, plus sombres aux bords."""
    q = t.P[:, 1] + lean * (t.P[:, 0] + t.P[:, 2])
    s = 0.5 + 0.5 * np.sin(q * math.tau / stitch)
    n = L.pmap(lambda p: L.fbm(p, 34, 3, seed + 21), t.P)
    k = np.clip(0.30 + 0.30 * s * t.fine(stitch * 0.9) + 0.55 * n + 0.25 * t.U, 0, 1)
    col = L.mix(low, high, k)
    on = np.clip(on, 0, 1)
    worn = L.step(-0.55, -0.20, L.pmap(lambda p: L.fbm(p, 21, 3, seed + 22), t.P))
    return L.mix(c, col, on * (0.55 + 0.45 * worn)), h + rise * on * (0.75 + 0.25 * s)


def line_mask(x, y, lines, width, soft=0.35):
    """Part couverte (0 à 1) par des traits d'épaisseur width ; lines : listes de (x, y)."""
    p = np.stack([x, y, x * 0], 1).astype(F)
    d = np.full(len(x), 9.0, F)
    for line in lines:
        d = np.minimum(d, L.seg_dist(p, np.array([(a, b, 0) for a, b in line], F))[0])
    return L.step(width * (0.5 + soft), width * (0.5 - soft), d)


def spiral(turns=2.4, r=0.42, n=44, start=0.0, hand=1):
    """Spirale (x, y) de rayon r."""
    return [(r * (0.06 + 0.94 * k / n) * math.cos(start + hand * math.tau * turns * k / n), r * (0.06 + 0.94 * k / n) * math.sin(start + hand * math.tau * turns * k / n)) for k in range(n + 1)]


def circle(r, n=30, at=(0.0, 0.0), a0=0.0, a1=math.tau):
    return [(at[0] + r * math.cos(a), at[1] + r * math.sin(a)) for a in np.linspace(a0, a1, n)]


# --- Bottes -------------------------------------------------------------------------------------------------

def boot(f, toe=0.250, width=0.062, sole=-0.695, shaft=0.062, up=0.02):
    """Jambe et botte souple ; origine à la hanche (cachée par la robe)."""
    f.path([(0, up, 0.0), (0, -0.20, -0.008), (0, -0.36, -0.010)], [0.088, 0.078, 0.060], 0.02, 14)
    f.path([(0, -0.36, -0.010), (0, -0.47, 0.012), (0, -0.62, 0.016)], [0.060, shaft * 1.02, shaft * 0.74], 0.02, 14)
    f.ell((0, sole + 0.040, 0.030), (0.041, 0.048, 0.050), 0.02)
    f.path([(0, sole + 0.052, 0.000), (0, sole + 0.044, -0.080), (0, sole + 0.036, -0.150), (0, sole + 0.036, -toe)], [0.046, width * 0.86, width * 0.80, width * 0.42], 0.02, 18, flat=((0, 1, 0), 0.80))
    f.shape(lambda X, Y, Z: -(Y - F(sole)), (-0.2, sole - 0.06, -0.45), (0.2, sole + 0.03, 0.2), 0.004, 'keep')


# --- Volumes réunis, découpes et petites pièces ---------------------------------------------------------------

class Union:
    """Plusieurs volumes vus comme un seul, pour y poser cordes, mèches et sangles."""

    def __init__(self, *fields):
        self.fields = fields
        self.ax = fields[0].ax

    def value(self, p):
        p = np.asarray(p, F).reshape(-1, 3)
        out = []
        for f in self.fields:
            lo, hi = np.array([a[0] for a in f.ax]), np.array([a[-1] for a in f.ax])
            far = np.linalg.norm(np.maximum(np.maximum(lo - p, p - hi), 0), axis=1)
            out.append(np.where(far > 0, far + 0.02, f.value(p)))
        return np.min(out, 0).astype(F)

    normal = L.Field.normal
    settle = L.Field.settle
    line = L.Field.line

    def front(self, x, y):
        best = [b for b in (f.front(x, y) for f in self.fields) if b is not None]
        return min(best, key=lambda b: b[2]) if best else None

    def back(self, x, y):
        best = [b for b in (f.back(x, y) for f in self.fields) if b is not None]
        return max(best, key=lambda b: b[2]) if best else None

    def around(self, y, angle, center=(0.0, 0.0)):
        best = [b for b in (f.around(y, angle, center) for f in self.fields) if b is not None]
        c = np.array([center[0], y, center[1]])
        return max(best, key=lambda b: float(np.linalg.norm(b - c))) if best else None


def wrapped(solid, way, n=34, lift=0.0085, times=14):
    """Ligne tendue sur un volume : corde, bretelle ou collier qui le touche partout."""
    P = L.spline(way, n)
    for _ in range(times):
        v = solid.value(P)
        P = P - solid.normal(P).astype(float) * np.clip(v - lift, -0.02, 0.02)[:, None]
        P = K.smooth_line(P, 1)
    return P


def open_front(opening, hem, top):
    """Masque de shell : manteau ouvert devant sur opening (hauteurs, demi-largeurs), bas à la
    hauteur hem(angle), haut à top."""
    def cut(X, Y, Z):
        e = np.interp(Y[0, :, 0], *opening).astype(F)[None, :, None]
        side = np.where(Z < 0, e - np.abs(X), F(-0.2))
        return np.maximum(side, np.maximum(np.asarray(hem(np.arctan2(X, -Z)), F) - Y, Y - F(top)))
    return cut


def strip_tube(bag, mat, P, S, V, closed):
    """Tube à section polygonale : P (n, m, 3), sommets partagés ; S : longueur à chaque rang (n + 1
    valeurs si le tube se referme) ; V : (début, fin) de chacune des m faces de la section."""
    n, m = P.shape[:2]
    faces, uv = [], []
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        for k in range(m):
            l = (k + 1) % m
            faces.append((i * m + k, j * m + k, j * m + l, i * m + l))
            uv += [(S[i], V[k][0]), (S[i + 1], V[k][0]), (S[i + 1], V[k][1]), (S[i], V[k][1])]
    if not closed:
        for i, order in ((0, range(m)), (n - 1, range(m - 1, -1, -1))):
            faces.append(tuple(i * m + k for k in order))
            uv += [(S[i] + 0.002 * (k % 2), V[k][0]) for k in order]
    bag.add(mat, P.reshape(-1, 3), faces, uv)


def band_ring(bag, mat, centre, normal, r, width, thick, sides=44, start=(1, 0, 0), flat=False, arc=math.tau):
    """Anneau de métal plat : bande de largeur width le long de son axe (flat : dans son plan).
    Peinture : S le long, V en travers (de -width/2 à width/2)."""
    n = L.unit(normal)
    u = np.asarray(start, float)
    u = L.unit(u - n * (u @ n))
    w = np.cross(n, u)
    whole = arc > math.tau - 1e-6
    angles = np.linspace(0, arc, sides + 1)
    a = angles[:-1] if whole else angles
    out = np.cos(a)[:, None] * u + np.sin(a)[:, None] * w
    c = np.asarray(centre, float)
    v, t = width / 2, thick / 2
    if flat:
        P = [c + out * (r + h) + n * q for h, q in ((v, t), (-v, t), (-v, -t), (v, -t))]
        V = ((v, -v), (-v, -v * 0.86), (-v, v), (v, v * 0.86))
    else:
        P = [c + out * (r + q) + n * h for q, h in ((t, -v), (t, v), (-t, v), (-t, -v))]
        V = ((-v, v), (v, v * 0.86), (v, -v), (-v, -v * 0.86))
    strip_tube(bag, mat, np.stack(P, 1), angles * r, V, whole)
    return c + np.cos(angles)[:, None] * u * r + np.sin(angles)[:, None] * w * r


def block(bag, mats, centre, axes, half):
    """Bloc à six faces ; mats : matière des faces ±x, ±y, ±z (paires) ; S et V en mètres depuis le
    coin et le milieu de chaque face."""
    c, M3, h = np.asarray(centre, float), np.asarray(axes, float), np.asarray(half, float)
    for k in range(3):
        i, j = (k + 1) % 3, (k + 2) % 3
        for s in (-1, 1):
            m = mats[k][0 if s < 0 else 1] if isinstance(mats[k], tuple) else mats[k]
            q = [c + M3[k] * s * h[k] + M3[i] * a * h[i] + M3[j] * b * h[j] for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            uv = [((b + 1) * h[j], a * h[i]) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            f = (0, 1, 2, 3) if s > 0 else (3, 2, 1, 0)
            bag.add(m, q, [(0, 1, 2, 3)], [uv[x] for x in f]) if s > 0 else bag.add(m, [q[x] for x in f], [(0, 1, 2, 3)], [uv[x] for x in f])


def scatter(u, v, freq, seed=0, jitter=0.8):
    """Semis de points dans un plan : écart (du, dv, en mètres) au point le plus proche, et son
    numéro au hasard (0 à 1)."""
    q = np.stack([u, v], 1) * freq
    i = np.floor(q).astype(np.int64)
    best = np.full(len(q), 1e9)
    out = np.zeros((len(q), 3), F)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            c = i + (dx, dy)
            h = (c[:, 0] * 73856093 ^ c[:, 1] * 19349663 ^ (seed * 83492791)) & 0x7fffffff
            a, b, k = ((h * m % 1000003) / 1000003.0 for m in (7919, 104729, 15485863))
            d = np.stack([c[:, 0] + 0.5 + (a - 0.5) * jitter - q[:, 0], c[:, 1] + 0.5 + (b - 0.5) * jitter - q[:, 1]], 1)
            r = (d ** 2).sum(1)
            m = r < best
            best[m] = r[m]
            out[m, 0], out[m, 1], out[m, 2] = -d[m, 0] / freq, -d[m, 1] / freq, k[m]
    return out[:, 0], out[:, 1], out[:, 2]


def star_shape(x, y, r, points=4, sharp=0.55):
    """Étoile à pointes fines, de rayon r : part couverte (0 à 1)."""
    d = np.hypot(x, y)
    a = np.arctan2(y, x)
    k = np.abs(((a / math.tau * points) % 1) - 0.5) * 2  # 1 dans l'axe d'une pointe
    edge = r * (0.16 + 0.84 * k ** (2.4 / sharp))
    return L.step(1.12, 0.80, d / np.maximum(edge, 1e-5))


def moon_shape(x, y, r, phase):
    """Quartier de lune (phase 0 : nouvelle, pi : pleine) : (part éclairée, pourtour)."""
    d = np.hypot(x, y)
    edge = np.sqrt(np.clip(r * r - y * y, 0, None)) * math.cos(phase)
    lit = L.step(1.04, 0.95, d / r) * L.step(-0.04 * r, 0.04 * r, x - edge)
    return lit, L.step(0.075, 0.040, np.abs(d / r - 1.0))


def brass(t, low=(92, 64, 28), high=(206, 162, 84), seed=0, green=0.25, engrave=None, bright=(248, 218, 148)):
    """Laiton ciselé : patine sombre dans les creux, vert-de-gris, arêtes polies. engrave (0 à 1) :
    traits gravés, noircis."""
    P = t.P
    n = L.pmap(lambda p: L.fbm(p, 16, 4, seed + 1), P)
    m = L.pmap(lambda p: L.fbm(p, 70, 2, seed + 2), P)
    c = L.mix(low, high, np.clip(0.52 + 0.75 * n + 0.22 * m + 0.20 * t.U, 0, 1))
    brush = L.pmap(lambda p: L.gnoise(p, seed + 3), np.stack([t.S * 30, t.V * 900, t.S * 0], 1).astype(F)) * t.fine(0.0022)
    c = c * (1 + 0.10 * brush)[:, None]
    c = L.mix(c, (62, 92, 74), L.step(0.16, 0.45, L.pmap(lambda p: L.fbm(p, 23, 3, seed + 4), P) - 0.0010 * t.C1) * green)
    c = L.mix(c, (34, 24, 14), np.clip(L.step(-20, -260, t.C1) * 0.75 + L.step(0.70, 0.35, t.O) * 0.45, 0, 1))
    c = L.mix(c, bright, L.step(40, 240, t.C1) * 0.70)
    h = 0.0004 * m
    if engrave is not None:
        c = L.mix(c, (30, 20, 12), engrave * 0.85)
        h = h - 0.0012 * engrave
    return c, h


def rim_ring(bag, mat, inner, outer, thick, up=(0, 1, 0)):
    """Couronne plate fermée entre deux lignes (n, 3), d'épaisseur thick. S le long, V du bord
    intérieur (négatif) au bord extérieur."""
    a, b = np.asarray(inner, float), np.asarray(outer, float)
    v = np.linalg.norm(b - a, axis=1).mean() / 2
    mid = (a + b) / 2
    n = np.asarray(up, float) * thick / 2
    strip_tube(bag, mat, np.stack([b + n, a + n, a - n, b - n], 1), L.arc_length(np.vstack([mid, mid[:1]])), ((v, -v), (-v, -v * 0.86), (-v, v), (v, v * 0.86)), True)
