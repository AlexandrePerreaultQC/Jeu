"""Têtes humaines sculptées : un crâne lofté sur des coupes mesurées, puis les traits.

Cotes en millimètres dans le repère de la tête (x vers la droite du modèle, y en haut, f devant),
origine entre les deux yeux, à l'aplomb des oreilles. Un visage = un dictionnaire de réglages
(FACE) : chaque habitant ne donne que ce qui le distingue."""
import math

import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.ndimage import gaussian_filter1d

import opus_lib as L
from opus_anatomie import Local

F = np.float32
COLLARBONE = 0.034  # arrondi entre le haut du buste et le devant, au bas de la gorge (m)
NAPE = (-60.0, -125.0)  # derrière les oreilles, un cou épais s'élargit de l'une à l'autre de ces hauteurs (mm)

# Demi-contours d'un crâne moyen, du milieu du front au milieu de la nuque : (y, [(x, f)...]).
ROWS = [
    (112, [(0, 6), (5, 3), (7, -4), (6, -12), (0, -15)]),
    (106, [(0, 34), (21, 27), (32, -4), (25, -34), (0, -44)]),
    (95, [(0, 60), (27, 53), (48, 29), (57, -6), (51, -41), (29, -67), (0, -76)]),
    (70, [(0, 83), (25, 79), (46, 65), (61, 38), (69, 2), (70, -25), (61, -59), (37, -84), (0, -95)]),
    (45, [(0, 94), (20, 92), (40, 82), (56, 61), (66, 36), (73, 0), (76, -25), (69, -60), (43, -89), (0, -101)]),
    (20, [(0, 97), (15, 96), (30, 92), (45, 82), (57, 63), (66, 38), (71, 5), (74, -25), (68, -60), (43, -89), (0, -100)]),
    (2, [(0, 90), (12, 86), (31, 85), (45, 77), (57, 62), (66, 38), (70, 8), (71, -20), (64, -57), (41, -83), (0, -94)]),
    (-18, [(0, 92), (15, 89), (31, 86), (45, 79), (58, 61), (67, 38), (69, 8), (67, -18), (59, -51), (38, -74), (0, -84)]),
    (-30, [(0, 94), (17, 91), (31, 87), (46, 77), (59, 57), (66, 33), (67, 5), (64, -18), (55, -46), (35, -67), (0, -75)]),
    (-48, [(0, 98), (17, 93), (30, 87), (46, 73), (58, 52), (64, 29), (65, 5), (59, -18), (50, -42), (32, -60), (0, -68)]),
    (-70, [(0, 97), (15, 94), (28, 86), (42, 71), (54, 49), (60, 26), (61, 6), (55, -16), (46, -39), (30, -56), (0, -65)]),
    (-88, [(0, 91), (15, 89), (28, 79), (42, 58), (52, 34), (57, 13), (55, -5), (48, -25), (40, -46), (27, -58), (0, -65)]),
    (-102, [(0, 95), (12, 93), (24, 81), (37, 57), (47, 34), (52, 13), (50, -6), (45, -28), (39, -49), (27, -60), (0, -66)]),
    (-112, [(0, 90), (12, 87), (22, 72), (33, 47), (42, 24), (46, 5), (46, -13), (44, -32), (39, -51), (27, -62), (0, -68)]),
    (-119, [(0, 62), (13, 58), (23, 46), (34, 28), (41, 10), (45, -6), (46, -20), (45, -36), (39, -54), (26, -64), (0, -70)]),
    (-130, [(0, 40), (14, 37), (28, 26), (39, 9), (45, -8), (47, -24), (46, -40), (40, -56), (27, -67), (0, -73)]),
    (-155, [(0, 33), (15, 30), (30, 20), (43, 3), (49, -14), (51, -30), (50, -46), (43, -61), (28, -72), (0, -78)]),
    (-190, [(0, 34), (18, 32), (37, 20), (52, 1), (61, -17), (66, -34), (64, -50), (54, -66), (32, -78), (0, -84)]),
    (-230, [(0, 44), (24, 41), (52, 26), (76, 4), (90, -16), (96, -34), (92, -52), (76, -70), (42, -84), (0, -90)]),
]

FACE = {  # réglages d'un visage ; 0 ou 1 : la moyenne
    'long': 1.0, 'wide': 1.0,       # étirements du visage sous les yeux, de toute la tête en largeur
    'fat': 0.0,                      # -1 creusé, +1 joufflu
    'jaw': 0.0, 'chin': 0.0,         # mâchoire plus large, menton plus avancé (mm)
    'jawline': 0.7,                  # os de la mâchoire marqué
    'chin_wide': 13.0, 'cleft': 0.0,
    'brow': 1.0,                     # arcade sourcilière
    'brow_y': 0.0, 'frown': 0.0,     # hauteur des sourcils, froncement
    'brow_tail': 0.0,                # bout du sourcil relevé (mm)
    'forehead': 0.0,                 # front fuyant (mm)
    'cheekbone': 1.0, 'cheek_y': 0.0,
    'full': 0.0, 'orbit': 1.0,       # joues pleines ; orbites creusées
    'soft': 0.0,                     # plans du visage fondus (0 à 1) : femmes, jeunes gens
    'eye': 1.0, 'eye_gap': 31.5, 'open_': 1.0, 'slant': 0.05, 'hood': 0.3, 'bag': 0.3, 'squint': 0.0,
    'nose': 1.0, 'nose_long': 0.0, 'nose_wide': 1.0, 'hump': 0.0, 'tip': 1.0, 'tip_up': 0.0, 'crooked': 0.0,
    'mouth': 25.0, 'lip_up': 1.0, 'lip_low': 1.0, 'smile': 0.0, 'gape': 0.0, 'mouth_y': 0.0, 'pout': 0.0,
    'ear': 1.0, 'ear_out': 0.42,
    'fold': 0.5,                     # sillon du nez aux lèvres
    'age': 0.3,                      # rides, bajoues
    'neck': 1.0, 'adam': 1.0, 'jowl': 0.0,
    'crook': 1.0,                    # légère dissymétrie
}


# Visages types, à compléter : {**FEMME, 'nose': 0.9}
JEUNE_FEMME = {'age': 0.08, 'fat': 0.05, 'full': 1.1, 'orbit': 0.3, 'soft': 0.9, 'jawline': 0.0, 'eye': 1.18, 'nose': 0.76, 'nose_long': -3, 'tip': 0.86, 'tip_up': 2.0, 'nose_wide': 0.86,
               'long': 0.92, 'bag': 0.0, 'hood': 0.0, 'fold': 0.08, 'lip_up': 1.2, 'lip_low': 1.3, 'mouth': 22, 'smile': 0.2, 'brow': 0.15, 'brow_tail': 5.0, 'jaw': -7, 'chin': -1.0, 'chin_wide': 9,
               'neck': 0.82, 'adam': 0, 'wide': 0.96, 'slant': 0.12, 'crook': 0.5}
FEMME = {'age': 0.38, 'fat': 0.15, 'full': 0.8, 'orbit': 0.5, 'soft': 0.7, 'jawline': 0.15, 'eye': 1.10, 'nose': 0.86, 'nose_long': -1, 'tip': 0.9, 'nose_wide': 0.9, 'long': 0.95, 'bag': 0.2, 'hood': 0.2,
         'fold': 0.25, 'lip_up': 0.95, 'lip_low': 1.05, 'mouth': 23, 'smile': 0.1, 'brow': 0.3, 'brow_tail': 3.5, 'jaw': -4, 'chin': -1, 'chin_wide': 11, 'neck': 0.88, 'adam': 0, 'cheekbone': 1.1,
         'wide': 0.98, 'slant': 0.08, 'crook': 0.7}
VIEILLE_FEMME = {'age': 0.74, 'fat': 0.20, 'full': 0.8, 'orbit': 0.6, 'soft': 0.45, 'jowl': 0.25, 'jawline': 0.0, 'eye': 1.10, 'nose': 0.84, 'hump': 0.6, 'nose_wide': 0.95, 'long': 0.92, 'bag': 0.45, 'hood': 0.5,
                 'fold': 0.45, 'lip_up': 0.55, 'lip_low': 0.65, 'mouth': 22.5, 'smile': 0.45, 'brow': 0.35, 'brow_tail': 2.0, 'jaw': -5, 'chin': -1.5, 'chin_wide': 10, 'neck': 0.86, 'adam': 0,
                 'open_': 0.95, 'squint': 0.12, 'cheekbone': 1.05, 'wide': 0.98}


def axis(*parts):
    """Graduations par tronçons : (de, à, pas), bout à bout."""
    out = [np.linspace(a, b, max(int(round((b - a) / s)), 1) + 1)[:-1] for a, b, s in parts]
    return np.append(np.concatenate(out), parts[-1][1])


def _table(face):
    """r(y, angle) d'après ROWS et les réglages."""
    ang = np.linspace(0, math.pi, 121)
    ys, rs = [], []
    for y, pts in ROWS:
        p = np.array(pts, float)
        x, f = p[:, 0], p[:, 1]
        low = np.clip(-y / 60.0, 0, 1) if y > -119 else np.clip((230 + y) / 111.0, 0, 1)
        side = np.clip(x / 45.0, 0, 1)
        front = np.clip((f + 25) / 60.0, 0, 1)
        # joues, bajoues, mâchoire
        cheek = math.exp(-((y + 52) / 30.0) ** 2)
        jaw = math.exp(-((y + 86) / 26.0) ** 2)
        # une mâchoire étroite l'est jusqu'à son bord, sinon le bas du visage fait une arête
        slim = jaw if face['jaw'] > 0 or y > -86 else math.exp(-((min(y + 108, 0)) / 16.0) ** 2)
        x = x + side * front * (5.5 * face['fat'] * cheek + (4.0 * max(face['fat'], 0) + 5 * face['jowl']) * jaw + face['jaw'] * slim)
        f = f + (2.5 * face['fat'] * cheek + 1.0 * face['jaw'] * jaw * side) * front * np.clip(x / 25.0, 0, 1) * (1 - 0.5 * side)
        if y <= -100:                                             # double menton, cou épais
            under = math.exp(-((y + 128) / 20.0) ** 2)
            f = f + front * under * (16 * max(face['fat'], 0) + 8 * face['jowl']) * (1 - 0.5 * side)
            x = x + side * under * 4 * max(face['fat'], 0)
        if -121 < y < -84:                                        # menton
            t = math.exp(-((y + 104) / 13.0) ** 2)
            f = f + face['chin'] * t * np.clip(1 - x / 34.0, 0, 1)
            x = x * (1 + (face['chin_wide'] / 13.0 - 1) * t * 0.35 * np.clip(f / 60.0, 0, 1))
        if y > 20:                                                # front fuyant
            f = f - face['forehead'] * np.clip((y - 20) / 60.0, 0, 1) * np.clip((f + 10) / 70.0, 0, 1)
        k = face['neck']
        if y <= -125:
            f = np.where(f > -20, -20 + (f + 20) * (0.5 + 0.5 * k), -20 + (f + 20) * (0.7 + 0.3 * k))
            x = x * k
        elif k > 1 and y < NAPE[0]:                               # un cou épais part du crâne : commencé d'un coup, il fait une marche à la nuque
            part = np.clip((y - NAPE[0]) / (NAPE[1] - NAPE[0]), 0, 1) * np.clip((-5 - f) / 20.0, 0, 1)
            x = x * (1 + (k - 1) * part)
            f = np.where(f > -20, f, -20 + (f + 20) * (1 + 0.3 * (k - 1) * part))
        x = x * face['wide']
        a = np.arctan2(x, f)
        a[0], a[-1] = 0.0, math.pi
        r = np.hypot(x, f)
        # contour symétrique : pente nulle devant et derrière
        c = CubicSpline(a, r, bc_type=((1, 0.0), (1, 0.0)))
        ys.append(y * (face['long'] if -119 <= y < 0 else 1.0) + (-119 * (face['long'] - 1) if y < -119 else 0.0))
        rs.append(c(ang))
    order = np.argsort(ys)
    ys, rs = np.array(ys)[order], np.array(rs)[order]
    fine = np.arange(ys[0], ys[-1] + 0.25, 0.5)
    table = PchipInterpolator(ys, rs, axis=0)(fine)
    # lissage entre les coupes : fort sur les grandes surfaces, presque nul sous le menton et au sommet
    soft, tight = gaussian_filter1d(table, 9, axis=0, mode='nearest'), gaussian_filter1d(table, 3, axis=0, mode='nearest')
    w = np.clip(np.minimum(np.abs(fine + 119) / 16.0, (ys[-1] - fine) / 14.0), 0, 1)[:, None]
    return fine / 1000.0, ang, (tight + (soft - tight) * w) / 1000.0


class Head:
    """Une tête : son volume (field), son repère (at, pts) et ses repères anatomiques."""

    def __init__(self, face=None, eye_y=1.662, eye_z=0.012, scale=1.08, step=0.0014, pitch=0.0, chest=None):
        self.face = dict(FACE)
        for key, value in (face or {}).items():
            if key not in FACE:
                raise KeyError('réglage de visage inconnu : %s' % key)
            self.face[key] = value
        s = scale
        o = np.array([0.0, eye_y, eye_z])
        self.scale, self.origin = s, o
        # plus serré aux yeux et à la bouche, plus large sur le crâne et le cou
        t, big, eye = step, step * 1.8, step * 0.66
        g = self.face['eye_gap'] / 1000.0
        far = -(self.face['long'] - 1) * 0.07
        self.field = L.Field(
            s * axis((-0.150, -0.122, big * 2), (-0.122, -0.092, big), (-0.092, -g - 0.019, t), (-g - 0.019, -g + 0.018, eye), (-g + 0.018, g - 0.018, t), (g - 0.018, g + 0.019, eye), (g + 0.019, 0.092, t), (0.092, 0.122, big), (0.122, 0.150, big * 2)),
            o[1] + s * axis((-0.290, -0.225, big * 2), (-0.225, -0.125 + far, big), (-0.125 + far, -0.080 + far, t), (-0.080 + far, -0.062 + far, eye), (-0.062 + far, -0.014, t), (-0.014, 0.014, eye), (0.014, 0.068, t), (0.068, 0.128, big)),
            o[2] + s * axis((-0.142, -0.100, t), (-0.100, -0.072, eye), (-0.072, 0.036, t), (0.036, 0.116, big)))
        self.hd = Local(self.field, o, pitch, s)
        self.eyes = []
        self._base()
        self._features()
        if chest is not None:
            self._chest(chest)

    # repère

    def at(self, x, y, f):
        return self.hd.at(x / 1000.0, y / 1000.0, f / 1000.0)

    def pts(self, points):
        return np.array([self.at(*p) for p in points])

    def local(self, P):
        """Points du monde -> repère de tête, en mm."""
        q = (np.asarray(P, F) - self.origin.astype(F)) @ self.hd.R.astype(F) / F(self.scale) * 1000
        return q[:, 0], q[:, 1], -q[:, 2]

    def skin(self, points, n=16, lift=0.0):
        """Ligne collée à la peau ; points (x, y, f) en mm, f approché."""
        return self.field.line(self.pts(points), n, lift)

    def _mm(self, spots):
        return [tuple(np.array(p) / 1000.0) for p in spots]

    def ell(self, c, r, k=6, rot=None, op='add', both=True):
        c, r = np.array(c) / 1000.0, np.array(r) / 1000.0
        self.hd.ell(tuple(c), tuple(r), k / 1000.0, rot, op, both and abs(c[0]) > 1e-6)

    def path(self, pts, radii, k=4, n=20, op='add', flat=None, both=True):
        radii = np.asarray(radii, float) / 1000.0 if not np.isscalar(radii) else radii / 1000.0
        self.hd.path(self._mm(pts), radii, k / 1000.0, n, op, flat, both and any(abs(p[0]) > 1e-6 for p in pts))

    def stroke(self, pts, width, depth, rim=0.0, taper=0.75, n=18, wobble=0.0, seed=1, both=True):
        self.hd.stroke(self._mm(pts), width / 1000.0, depth / 1000.0, rim / 1000.0, taper, n, wobble / 1000.0, seed, both)

    def lump(self, x, y, f, r, h, both=True):
        self.hd.lumps([(x / 1000.0, y / 1000.0, f / 1000.0, r / 1000.0, h / 1000.0)], both and abs(x) > 1e-6)

    # sculpture

    def _base(self):
        ys, ang, tab = _table(self.face)
        f = self.field
        dr_a = np.gradient(tab, ang, axis=1)
        dr_y = np.gradient(tab, ys, axis=0)
        norm = (1 / np.sqrt(1 + (dr_a / np.maximum(tab, 0.004)) ** 2 + np.clip(dr_y, -6, 6) ** 2)).astype(F)
        tab = tab.astype(F)
        s = F(self.scale)
        y = (f.ax[1] - F(self.origin[1])) / s
        top = y > F(ys[-1])
        iy = np.interp(np.clip(y, ys[0], ys[-1]), ys, np.arange(len(ys)))
        i0 = np.minimum(iy.astype(int), len(ys) - 2)
        wy = (iy - i0).astype(F)
        X = f.ax[0] / s
        Fd = -(f.ax[2] - F(self.origin[2])) / s
        rho = np.hypot(X[:, None], Fd[None, :])
        a = np.arctan2(np.abs(X)[:, None], Fd[None, :]) / math.pi * (len(ang) - 1)
        j0 = np.minimum(a.astype(int), len(ang) - 2)
        wa = (a - j0).astype(F)
        for j in range(len(y)):
            row = tab[i0[j]] * (1 - wy[j]) + tab[i0[j] + 1] * wy[j]
            nr = norm[i0[j]] * (1 - wy[j]) + norm[i0[j] + 1] * wy[j]
            r = row[j0] * (1 - wa) + row[j0 + 1] * wa
            g = nr[j0] * (1 - wa) + nr[j0 + 1] * wa
            d = (rho - r) * g
            if top[j]:
                d = np.maximum(d, np.sqrt(rho * rho + (y[j] - ys[-1]) ** 2))
            f.d[:, j, :] = d * s
        self.ell((0, 60, -5), (65 * self.face['wide'], 58.5, 80), 14, both=False)   # calotte ronde

    def _chest(self, table):
        """Le haut du buste (table de anatomie.torso_table), fondu au bas du cou."""
        f = self.field
        ys, ang, tab = table
        ny = int(np.searchsorted(f.ax[1], 1.50))
        X, Y, Z = f.ax[0][:, None, None], f.ax[1][None, :ny, None], f.ax[2][None, None, :]
        rho = np.hypot(X, Z)
        a = np.arctan2(np.abs(X), -Z)
        fa = np.interp(a.ravel(), ang, np.arange(len(ang))).reshape(a.shape)
        fy = np.interp(f.ax[1][:ny], ys, np.arange(len(ys)))
        out = np.empty((len(f.ax[0]), ny, len(f.ax[2])), F)
        for j in range(ny):
            i = min(int(fy[j]), len(ys) - 2)
            row = tab[i] * (1 - fy[j] + i) + tab[i + 1] * (fy[j] - i)
            r = np.interp(fa[:, 0, :].ravel(), np.arange(len(ang)), row).reshape(fa[:, 0, :].shape)
            out[:, j, :] = (rho[:, 0, :] - r) * 0.8
        slope = (f.ax[1][None, :ny, None] - F(1.452) - 0.10 * Z) * F(0.9)          # s'arrête au bas du cou
        near = np.maximum(F(COLLARBONE) - np.abs(out - slope), 0)          # l'angle est arrondi : vif, il barrait la gorge d'une ligne claire
        f.blend((slice(None), slice(0, ny), slice(None)), np.maximum(out, slope) + near * near / F(4 * COLLARBONE), 0.034)

    def _features(self):
        p = self.face
        b, age, fat = p['brow'], p['age'], p['fat']
        long_ = p['long']
        dn = lambda y: y * long_ if y < 0 else y            # tout ce qui est sous les yeux suit l'étirement
        thin = max(-fat, 0)
        # --- arcade sourcilière, tempes, orbites
        by = p['brow_y']
        tail = p['brow_tail']
        self.path([(7, 16 + by * 0.4, 88), (22, 20 + by, 87.5), (38, 21 + by + 0.5 * tail, 78.5), (52, 14 + by + tail, 61)], [6.5 * b, 7.5 * b, 6.8 * b, 5.0 * min(0.4 + 0.6 * b, 1)], 13, 20)
        if p['frown']:
            self.lump(9, 15, 96, 12, 2.2 * p['frown'])
        self.lump(58, 26, 48, 24, -2.5 - 2.5 * thin)
        ex = p['eye_gap']
        deep = 6.0 * (1 - p['orbit'])
        self.ell((ex - 13, 3, 95 + deep), (12, 12, 12), 9, (0, 0, 0), 'cut')
        self.ell((ex + 3, 5, 98 + deep), (18, 10.5, 12.5), 9, (0, 0.15, -0.10), 'cut')
        # --- pommettes et joues
        cy = -25 + p['cheek_y']
        self.ell((43 * p['wide'], dn(cy), 63), (17 * p['cheekbone'], 10, 15), 20, (0, 0.62, 0.15))
        # os de la mâchoire : il suit la largeur du visage, et s'efface sur un visage doux
        j, w, jl = p['jaw'], p['wide'], p['jawline']
        self.path([(61 * w, dn(-42), -3), (57 * w + 0.52 * j, dn(-76), 10), (44 * w + (0.98 if j < 0 else 0.84) * j, dn(-97), 44), (22 * w + (0.48 if j < 0 else 0.28) * j, dn(-108), 76)], np.array([6, 7.5, 7, 6]) * (0.55 + 0.45 * jl if jl > 0.7 else 0.20 + 0.95 * jl), 16, 22)
        if p['full']:                                                   # joues pleines, sans creux sous la pommette
            self.lump(47 * w, dn(-58), 62, 30, 4.2 * p['full'])
            self.lump(24, dn(-88), 84, 20, 1.6 * p['full'])
        if thin or age > 0.55:
            self.lump(43, dn(-56), 72, 27, -5.0 * thin - 2.0 * max(age - 0.55, 0))
        if fat > 0:
            self.ell((36, dn(-46), 68), (19, 18, 14), 16)
        if p['soft']:                                                   # visage doux : les plans se fondent avant de poser les traits
            self._melt(0.0055 * self.scale, F(p['soft']))
        # --- nez
        ns, nl, nw, tip, up = p['nose'], p['nose_long'], p['nose_wide'], p['tip'], p['tip_up']
        ty = dn(-37) - nl + up
        tf = 113 + 5 * (ns - 1) * 4
        cx = p['crooked']
        self.path([(0, 13, 90), (0, 3, 90.5), (cx * 0.8, dn(-12), 98 + p['hump']), (cx, dn(-26) - nl * 0.5, 105 + p['hump'] * 0.5 + (tf - 113) * 0.6), (0, ty, tf - 4)],
                  [6.0, 5.4 * ns, 6.4 * ns, 7.4 * ns, 8.6 * tip], 7, 26, both=False)
        self.ell((0, ty - 0.5, tf - 5.5), (9.6 * tip, 8.4 * tip, 9.0 * tip), 6, both=False)
        ax = 12.5 * nw
        ay = dn(-41) - nl * 0.9
        self.ell((ax, ay, 97), (6.4 * nw, 7.4, 10.5), 5, (0.25, 0.35, 0.10))                 # ailes
        self.path([(0, ty - 5.5, tf - 6), (0, ay - 5.5, 101), (0, ay - 7.5, 96)], [4.6 * tip, 4.0, 3.6], 4, 12, both=False)   # cloison
        self.stroke([(ax + 2.0, ay + 8.5, 98), (ax + 6.3 * nw, ay + 2.5, 95), (ax + 5.6 * nw, ay - 5.5, 91)], 3.6, 1.8, 0.0, 0.5)
        self.ell((6.6 * nw, ay - 8.0, 101.5), (3.5 * nw, 4.2, 6.6), 2.0, (0.35, 0.42, -0.25), 'cut')   # narines
        self.stroke([(4.5, ty + 5, tf - 1), (9.5 * nw, ay + 6.5, 103), (13 * nw, ay + 7, 98)], 4.0, 0.9, 0.0, 0.7)
        # --- bouche
        mw, my = p['mouth'], dn(-69.5) + p['mouth_y'] - nl * 0.35
        sm, g = p['smile'], p['gape']
        lu, ll, po = p['lip_up'], p['lip_low'], p['pout']
        mw = mw + 2.0 * max(sm, 0)
        cor = my + 6.5 * sm - 0.5                                                              # commissures
        cf = 86.5 - 2.0 * abs(sm)
        self.ell((0, my + 1, 84), (30 - 3.0 * p['soft'], 19 - 2.0 * p['soft'], 14), 14, both=False)   # museau des dents
        self.stroke([(0, my + 17, 100), (0, my + 9.5, 100)], 5.6, 1.15, 0.35, 0.15, both=False)   # philtrum
        self.path([(mw, cor, cf), (mw * 0.62, my + 3.1 + 1.6 * sm, 94), (mw * 0.20, my + 5.4 * (0.6 + 0.4 * lu), 98.6 + po), (0, my + 4.2 * (0.6 + 0.4 * lu), 98.8 + po)],
                  [1.2, 3.1 * lu, 4.0 * lu, 3.7 * lu], 3.4, 26)
        self.path([(mw * 0.94, cor - 0.8, cf), (mw * 0.55, my - 4.6 - g * 0.5 + 0.9 * sm, 93), (mw * 0.18, my - 6.4 - g, 96.6 + po), (0, my - 6.2 - g, 96.8 + po)],
                  [1.2, 3.7 * ll, 5.1 * ll, 4.9 * ll], 3.8, 26)
        self.stroke([(mw * 0.72, my - 12 - g, 88), (0, dn(-85) - g, 91), (-mw * 0.72, my - 12 - g, 88)], 8.5, 2.3 + 0.8 * ll, 0.0, 0.8, both=False)
        if g > 0.5:
            self.path([(mw * 0.80, cor - 0.4, 86), (mw * 0.45, my - 0.5 - g * 0.55 + 1.6 * sm, 92), (0, my - g * 0.5, 96), (-mw * 0.45, my - 0.5 - g * 0.55 + 1.6 * sm, 92), (-mw * 0.80, cor - 0.4, 86)],
                      [0.6, g * 0.62, g * 0.74, g * 0.62, 0.6], 1.2, 30, 'cut', both=False)
            self.ell((0, my - g * 0.5, 86), (mw * 0.80, g * 0.9 + 2.5, 13), 1.5, None, 'cut', both=False)
        else:
            self.path([(mw * 0.99, cor, cf + 2.0), (mw * 0.62, my - 0.1 + 1.4 * sm, 98), (mw * 0.22, my + 0.6, 103), (0, my - 0.3, 104), (-mw * 0.22, my + 0.6, 103), (-mw * 0.62, my - 0.1 + 1.4 * sm, 98), (-mw * 0.99, cor, cf + 2.0)],
                      [0.35, 0.95, 1.15, 1.2, 1.15, 0.95, 0.35], 1.0, 44, 'cut', both=False)
        self.lump(mw + 2.5, cor - 0.5, cf - 1, 7.0, -1.2)
        self.mouth_line = [(x, my + (cor - my) * (abs(x) / mw) ** 2) for x in np.linspace(-mw, mw, 25)]
        self.mouth = (mw, my, g, sm)
        # --- menton
        cw = p['chin_wide']
        self.ell((0, dn(-102), 84 + p['chin']), (cw, 10.5, 9.5), 11, both=False)
        if p['cleft']:
            self.stroke([(0, dn(-95), 96), (0, dn(-110), 94)], 4.0, 1.8 * p['cleft'], 0.3, 0.3, both=False)
        # --- yeux
        self._eyes()
        # --- plis
        fo = p['fold'] + 0.35 * max(sm, 0)
        self.stroke([(ax + 7.0, ay + 6.5, 94), (ax + 13.5, ay - 6, 90), (mw + 8.0, my + 6, 83), (mw + 8.5, my - 6, 78)], 7.5, 2.0 * fo, 0.7 * fo, 0.6, wobble=0.5)
        if sm > 0.25:
            self.lump(39, dn(-33), 82, 22, 4.6 * sm)
            self.lump(mw + 9, my + 5, 80, 11, 2.4 * sm)
        if age > 0.5:
            q = (age - 0.5) * 2
            self.stroke([(mw + 3, my - 7, 82), (mw + 5.5, my - 18, 76), (mw + 3.5, my - 28, 72)], 8.5, 0.95 * q, 0.5 * q, 0.6, wobble=0.6)
            self.lump(41, dn(-86), 52, 17, 3.2 * q + 2.5 * p['jowl'])
        self._neck()
        self._ears()
        self._wrinkles()
        if p['crook']:                                                  # aucun visage n'est symétrique
            k = 0.0011 * p['crook'] * self.scale

            def shift(q, n):                                            # sauf autour des yeux : une paupière est mince
                room = np.min([np.linalg.norm(q - o, axis=1) - r for o, r in self.eyes], 0)
                return (k * L.fbm(q, 16, 2, 31) + 0.35 * k * L.fbm(q, 45, 2, 32)) * L.step(0.004, 0.014, room)
            self.field.push(shift, band=0.02)
        self._lids()

    def _melt(self, sigma, w):
        """Fond les plans du visage : moyenne locale qui respecte le pas variable de la grille."""
        d = self.field.d
        for k in range(3):
            x = self.field.ax[k].astype(float)
            u = (x[None, :] - x[:, None])
            K = np.exp(-0.5 * (u / sigma) ** 2) * np.gradient(x)[None, :]
            s0, s1, s2 = K.sum(1), (K * u).sum(1), (K * u * u).sum(1)
            M = (K * (s2[:, None] - s1[:, None] * u) / (s0 * s2 - s1 * s1)[:, None]).astype(F)
            d = np.moveaxis(np.tensordot(M, d, axes=(1, k)), 0, k)
        self.field.d = (self.field.d * (1 - w) + d * w).astype(F)

    def _eyes(self):
        p = self.face
        r = 12.6 * p['eye']
        ex, ez = p['eye_gap'], 74.6 + (12.6 - r) * 0.6
        a = 15.2 * p['eye']
        hu, hl = 5.7 * p['eye'] * p['open_'] * (1 - 0.35 * p['squint']), 4.0 * p['eye'] * (0.6 + 0.4 * p['open_']) * (1 - 0.6 * p['squint'])
        slant = p['slant']
        lid = 2.4
        self.ell((ex, 0, ez), (r + lid + 0.8, r + lid - 0.3, r + lid), 7)
        c = self.at(ex, 0, ez)
        s = self.scale / 1000.0
        R = self.hd.R

        def fissure(side):
            o = self.at(side * ex, 0, ez)

            def d(X, Y, Z):
                q = [(X - F(o[0])) * F(R[0, k]) + (Y - F(o[1])) * F(R[1, k]) + (Z - F(o[2])) * F(R[2, k]) for k in range(3)]
                x, y, f = q[0] * F(side / s), q[1] / F(s), -q[2] / F(s)
                y = y - x * F(slant) + F(0.4)
                u = np.clip(x / F(a), -1, 1)
                # le haut culmine vers le nez, le bas vers la tempe
                hi = F(hu) * (1 - np.abs(u + 0.10 * (1 - u * u)) ** 2.3)
                lo = F(-hl) * (1 - np.abs(u - 0.16 * (1 - u * u)) ** 2.1)
                e = np.maximum(np.maximum(y - hi, lo - y) * 0.92, np.abs(x) - F(a))
                return np.maximum(e, F(r * 0.25) - f) * F(s)
            return o, d
        for side in (1, -1):
            o, d = fissure(side)
            m = 0.024 * self.scale
            self.field.shape(d, o - m, o + m, 0.0009, 'cut')
            self.field.ell(o, (r * s + 0.0003,) * 3, 0.0006, None, 'cut')
            self.eyes.append((o, r * s))
        # pli de la paupière, cernes
        h = p['hood']
        cr = hu + 3.2
        self.stroke([(ex - a * 0.92, 1.0, 82), (ex - a * 0.45, cr * 0.86, 89), (ex + a * 0.15, cr, 90), (ex + a * 0.75, cr * 0.72 + slant * a, 85), (ex + a * 1.12, 1.0 + slant * a, 78)], 2.3, 1.5, 0.3, 0.45)
        if h:
            self.path([(ex - a * 0.55, cr + 4.2, 87.5), (ex + a * 0.20, cr + 3.6 - h, 89), (ex + a * 0.90, cr + 0.6 - 2.2 * h, 82)], [2.0, 2.0 + 2.2 * h, 1.8 + 1.8 * h], 5, 16)
        bag = p['bag']
        self.stroke([(ex - a * 0.95, -4.5, 83), (ex - a * 0.4, -9.8, 87), (ex + a * 0.35, -10.6, 86), (ex + a * 1.0, -6.0, 78)], 3.4, 0.8 + 1.7 * bag, 0.0, 0.6)
        if bag > 0.2:
            self.path([(ex - a * 0.6, -6.6, 86), (ex, -8.2, 87.5), (ex + a * 0.7, -6.8, 83)], [1.2, 1.4 + 1.6 * bag, 1.2], 3.4, 14)
            self.stroke([(ex - a * 1.0, -9, 84), (ex - a * 0.3, -15.5, 88), (ex + a * 0.55, -16.0, 84)], 3.2, 1.5 * bag, 0.4, 0.6)
        self.fissure = fissure
        self.eye_shape = dict(a=a, hu=hu, hl=hl, slant=slant, r=r, ex=ex, ez=ez, crease=cr)

    def _lids(self):
        """Loin de la fente, la paupière est pleine et passe toujours au-dessus de l'œil : une lame
        trop mince se trouerait. À poser après tout ce qui déplace la peau."""
        for side, (o, r) in zip((1, -1), self.eyes):
            d = self.fissure(side)[1]

            def full(X, Y, Z):
                ball = np.sqrt((X - F(o[0])) ** 2 + (Y - F(o[1])) ** 2 + (Z - F(o[2])) ** 2) - F(r + 0.0010)
                return np.maximum(ball, F(0.0017) - d(X, Y, Z))
            m = r + 0.004
            self.field.shape(full, o - m, o + m, 0.0006)

    def _neck(self):
        p = self.face
        k = p['neck']
        dy = -119 * (p['long'] - 1)
        # muscles du cou, larynx, trapèzes
        self.path([(54 * k, -36 + dy * 0.3, -26), (43 * k, -100 + dy, -8), (28 * k, -155 + dy, 14), (12, -205 + dy, 33)], [7, 8.5, 8, 6], 18, 20)
        if p['adam']:
            self.ell((0, -147 + dy, 31), (8.0, 12, 7.0 * p['adam']), 13, both=False)
        if p['age'] > 0.55:
            q = (p['age'] - 0.55) * 2.2
            sink = lambda v: -20 + (v + 20) * (0.5 + 0.5 * k) - 2.5 * (1 - k) / 0.14
            self.path([(9 * k, -112 + dy, sink(62)), (11 * k, -140 + dy, sink(38)), (10 * k, -185 + dy, sink(36))], [2.0, 3.0, 2.0], 5, 18)

    def _ears(self):
        """Oreille : plaque, ourlet, anthélix, conque, tragus, lobe."""
        p = self.face
        e, out = p['ear'], p['ear_out']
        w = p['wide']
        base = np.array([67.5 * w, -11.0, -8.0])
        ca, sa = math.cos(out), math.sin(out)
        tilt = 0.20

        def q(back, up, thick=0.0):
            b = back * math.cos(tilt) + up * math.sin(tilt)
            u = -back * math.sin(tilt) * 0.6 + up * math.cos(tilt)
            return (base[0] + (b * sa + thick * ca) * e, base[1] + u * e, base[2] + (-b * ca + thick * sa) * e)
        r = lambda *v: [x * e for x in v]
        self.path([q(4, -20, 0), q(7, -4, 1.0), q(13, 12, 1.4), q(17, 21, 1.4)], r(5.5, 11.0, 13.0, 10.5), 4, 14, flat=((ca, 0, sa), 0.30))
        self.path([q(16, -8, 1.0), q(20, 8, 1.4)], r(9.5, 9.5), 4, 8, flat=((ca, 0, sa), 0.30))
        self.path([q(3, 2, 3.4), q(2, 13, 2.8), q(5, 25, 2.6), q(14, 32.5, 3.0), q(24, 28, 3.6), q(30, 15, 4.0), q(29, 0, 3.8), q(23, -12, 3.4), q(15, -21, 2.6)],
                  r(1.7, 2.1, 2.5, 2.8, 2.8, 2.7, 2.5, 2.3, 2.2), 1.6, 40)
        self.path([q(12, 22, 3.6), q(18, 13, 4.6), q(20, 2, 4.8), q(16, -9, 4.4), q(9, -13, 4.0)], r(1.6, 2.4, 2.7, 2.6, 2.2), 2.0, 26)
        self.ell(q(10, 0, 5.4), r(7.0, 9.6, 5.0), 2.2, (0, out, 0), 'cut')
        self.ell(q(23.0, 13, 5.6), r(1.8, 8.0, 2.2), 1.8, (0, out, 0.25), 'cut')
        self.ell(q(1.8, -3.5, 4.0), r(3.0, 4.8, 3.2), 2.4, (0, out, 0))
        self.ell(q(8.5, -22.5, 1.8), r(6.6, 7.6, 3.6), 3.4, (0, out, 0))
        self.ear_at = q(12, 5, 0)

    def _wrinkles(self):
        p = self.face
        age, fr = p['age'], p['frown']
        ex, a = self.eye_shape['ex'], self.eye_shape['a']
        if age > 0.25 or p['brow_y'] > 1.5:
            q = np.clip((age - 0.25) * 1.5, 0.15, 1.1)
            for j, (y, w) in enumerate(((37, 34), (47, 40), (57, 38), (66, 28))[:2 + int(age > 0.45) + int(age > 0.7)]):
                pts = [(x, y + 1.6 * math.sin(x * 0.10 + j * 1.9) - 0.0018 * x * x, 94 - 0.012 * x * x) for x in np.linspace(-w, w, 9)]
                self.stroke(pts, 3.6, 0.90 * q, 0.45 * q, 0.5, 30, 0.5, 40 + j, both=False)
        if fr or age > 0.4:
            q = max(fr, (age - 0.4))
            self.stroke([(6.0, 9, 96), (7.5, 19, 98), (6.6, 28, 97)], 3.0, 1.7 * q, 0.7 * q, 0.5, wobble=0.3)
        if age > 0.35:
            q = (age - 0.35) * 1.5
            for j, (dy, ln) in enumerate(((5.5, 14), (0.5, 17), (-5, 15), (-10, 12))):
                self.stroke([(ex + a + 4.0, dy * 0.45, 74), (ex + a + 4 + ln * 0.55, dy * 1.05, 64), (ex + a + 4 + ln, dy * 1.9 - 1, 53)], 5.0, 0.50 * q, 0.28 * q, 0.6, 14, 0.4, 50 + j)
        if age > 0.65:
            q = (age - 0.65) * 2.4
            mw, my, g, sm = self.mouth
            for j, x in enumerate((-13, -7.5, 7, 12.5)):                    # lèvre plissée
                self.stroke([(x, my + 13, 98 - abs(x) * 0.3), (x * 0.94, my + 6.5, 99 - abs(x) * 0.3)], 2.2, 0.8 * q, 0.2, 0.7, 10, 0.2, 60 + j, both=False)
            for j in range(3):                                               # joues
                self.stroke([(50 - 4 * j, -40 - 9 * j, 66 + 2 * j), (47 - 4 * j, -58 - 8 * j, 66 + 2 * j), (40 - 3 * j, -74 - 6 * j, 66)], 8.0, 0.26 * q * (1 - np.clip(p['fat'] + 0.6 * p['full'], 0, 1)), 0.2, 0.7, 18, 0.8, 70 + j)
