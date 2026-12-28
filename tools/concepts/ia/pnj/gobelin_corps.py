"""Corps des gobelins : grosse tête à longues oreilles réglée par des traits nommés, tronc voûté au
ventre en avant, bras trop longs, main gauche ouverte et griffue, pieds nus à trois orteils.

Mêmes articulations et mêmes tailles que src/view/goblin_view.gd : coude à 0,28 m sous l'épaule,
poignée à 0,33 m sous le coude. Repère local de la tête (Tete.at) : x à droite, y en haut, f devant,
en mètres, depuis CENTRE."""
import math
import random

import numpy as np

import atelier
from atelier import *
import base as B
import membres as C
import opus_anatomie as A

CENTRE = (0.0, 1.490, -0.120)
COUDE = np.array([0, -0.280, 0.0])
POIGNEE = np.array([0, -0.330, -0.020])
atelier.JOINTS['avant_bras_d'] = tuple(atelier.SHOULDER + COUDE)
atelier.JOINTS['poing_d'] = tuple(atelier.SHOULDER + COUDE + POIGNEE)

# Les traits d'une tête ordinaire ; chaque gobelin ne donne que ceux qui changent.
TRAITS = dict(
    largeur=1.0, crane=1.0, machoire=1.0, menton=1.0, galoche=0.0, joues=0.0, pommettes=1.0,
    arcade=1.0, fronce=0.6,                         # saillie des arcades ; froncement vers le nez
    nez=1.0, nez_gros=1.0, crochu=0.5, bosse=0.0,   # longueur, grosseur, bout qui pique, bosse du dos
    oeil=1.0, ecart=1.0, ouvert=0.66, pente=0.24, regard=(0.03, -0.04),
    bouche=1.0, sourire=0.5, gueule=0.5,            # largeur ; coins relevés ; ouverture de la gueule
    oreille=1.0, oreille_haut=1.0, leve=0.5, tombe=0.6, dechire=(),   # dechire : (côté, part, bord, rayon)
    rides=0.6, verrues=8, gras=0.0, cou=1.0, seed=1,
)


class Tete:
    """Volume de la tête, avec ses repères : yeux, gueule, nez, oreilles."""

    def __init__(self, step=0.0026, **traits):
        t = dict(TRAITS)
        unknown = set(traits) - set(t)
        if unknown:
            raise ValueError('traits inconnus : %s' % unknown)
        t.update(traits)
        self.t = t
        o, fine, wide = CENTRE, step * STEP, 0.0042 * STEP
        far = 0.175 + 0.440 * t['oreille']
        self.f = L.Field(L.ticks(-far, far, wide, (-0.158, 0.158, fine)),
                         L.ticks(o[1] - 0.225, o[1] + 0.200 + 0.06 * max(t['leve'], 0) + 0.10 * max(t['crane'] - 1, 0), wide, (o[1] - 0.172, o[1] + 0.085, fine)),
                         L.ticks(o[2] - 0.300 - 0.115 * t['nez'], o[2] + 0.215, wide, (o[2] - 0.285, o[2] - 0.095, fine)))
        self.hd = A.Local(self.f, o)
        for part in (self._os, self._yeux, self._nez, self._bouche, self._oreilles, self._rides):
            part(self.hd, t)

    def at(self, x, y, f):
        return self.hd.at(x, y, f)

    def sur(self, x, y, out=0.0):
        """Point de la peau vu de devant en (x, y), avancé de out."""
        return np.asarray(self.f.cast(self.hd.at(x, y, 0.50), np.array([0, 0, 1.0])), float) + (0, 0, -out)

    def pli(self, points, width, depth, rim=0.0, taper=0.75, n=18, wobble=0.0, seed=1, both=False):
        """Sillon couché sur la peau : les points, donnés à peu près, y sont ramenés."""
        for s in ((1, -1) if both else (1,)):
            P = self.f.settle(np.array([self.hd.at(s * q[0], q[1], q[2]) for q in points], float))
            self.f.stroke(np.asarray(P, float), width, depth, rim, taper, n, wobble, seed + (7 if s < 0 else 0))

    def _os(self, h, t):
        w, c = t['largeur'], t['crane']
        h.ell((0, 0.030, -0.022), (0.186 * w, 0.122 * c, 0.172), 0.02)
        h.ell((0, 0.046, 0.098), (0.150 * w, 0.072 * c, 0.086), 0.05)
        h.ell((0, -0.046, 0.066), (0.142 * w, 0.092, 0.118), 0.05)
        j = t['machoire'] * w
        h.path([(-0.150 * j, -0.018, -0.006), (-0.140 * j, -0.092, 0.042), (-0.086 * j, -0.134, 0.112), (0, -0.146, 0.150),
                (0.086 * j, -0.134, 0.112), (0.140 * j, -0.092, 0.042), (0.150 * j, -0.018, -0.006)], [0.040, 0.042, 0.037, 0.034, 0.037, 0.042, 0.040], 0.045, 34)
        h.ell((0, -0.118, 0.060), (0.092 * j, 0.046, 0.096), 0.05)
        m = t['menton']
        h.ell((0, -0.152, 0.152 + 0.034 * t['galoche']), (0.036 * m, 0.026 * m, 0.030), 0.028)
        h.ell((0.016 * m, -0.156, 0.172 + 0.034 * t['galoche']), (0.017 * m, 0.014 * m, 0.013), 0.018, both=True)
        p = t['pommettes']
        h.ell((0.114 * w, -0.020, 0.126), (0.046 * p, 0.032 * p, 0.050), 0.040, (0.0, 0.62, 0.22), both=True)
        full = 0.034 + 0.030 * t['joues']
        h.ell((0.092 * w, -0.074, 0.112), (0.048, 0.050, full), 0.045, (0, 0.40, 0), both=True)
        if t['joues'] < 0:
            h.ell((0.142 * w, -0.066, 0.138), (0.030, 0.044, 0.050), 0.06, (0, 0.4, 0.1), 'cut', both=True)
        if t['gras']:   # double menton
            g = t['gras']
            h.path([(-0.132 * w, -0.110, 0.020), (-0.080, -0.170, 0.084), (0, -0.184, 0.116), (0.080, -0.170, 0.084), (0.132 * w, -0.110, 0.020)], [0.034 * g, 0.046 * g, 0.048 * g, 0.046 * g, 0.034 * g], 0.05, 24)
        a, fr = t['arcade'], t['fronce']
        h.path([(0.160 * w, 0.050, 0.086), (0.116 * w, 0.076, 0.146), (0.062, 0.064 - 0.012 * fr, 0.182), (0.022, 0.046 - 0.014 * fr, 0.194), (0, 0.044 - 0.012 * fr, 0.194)],
               [0.012, 0.016 + 0.006 * a, 0.015 + 0.008 * a, 0.013 + 0.006 * a, 0.012 + 0.004 * a], 0.026, 26, both=True)
        k = t['cou']
        h.path([(0, -0.030, -0.052), (0, -0.090, -0.100), (0, -0.140, -0.142)], [0.108 * k, 0.098 * k, 0.106 * k], 0.05, 10)

    def casque(self, gonfle=0.012, step=0.0040):
        """La tête sans nez, gueule ni oreilles, gonflée : volume où tailler un bonnet ou un heaume."""
        o = CENTRE
        f = L.Field(L.ticks(-0.262, 0.262, step * STEP), L.ticks(o[1] - 0.225, o[1] + 0.225, step * STEP), L.ticks(o[2] - 0.262, o[2] + 0.235, step * STEP))
        self._os(A.Local(f, o), self.t)
        f.d -= F(gonfle)
        return f

    def _yeux(self, h, t):
        r = 0.0345 * t['oeil']
        x, y0, f0 = 0.0720 * t['ecart'], 0.0170, 0.1470
        self.oeil = (x, y0, f0, r)
        lid, slant, wide, tall = 0.0080, t['pente'], 1.10, t['ouvert']
        h.ell((x - 0.002, y0 + 0.002, 0.2120), (0.0500, 0.0290, 0.0320), 0.028, (0, 0.12, slant * 0.7), 'cut', both=True)
        h.ell((x, y0, f0), (r + lid * 0.95, r + lid * 0.75, r + lid * 0.75), 0.024, both=True)
        h.ell((x, y0 - r * 0.08, f0 + r * 0.95), (r * wide, r * tall, r * 0.85), 0.006, (0, 0, slant), 'cut', both=True)
        h.ell((x, y0, f0), (r + 0.0016,) * 3, 0.0035, None, 'cut', both=True)
        for sign, thick in ((1, 0.80), (-1, 0.52)):   # bourrelets des paupières
            P = []
            for k in range(9):
                a = math.pi * k / 8
                px, py = math.cos(a) * r * wide, math.sin(a) * r * tall * 1.16
                qx, qy = px * math.cos(slant) - sign * py * math.sin(slant), px * math.sin(slant) + sign * py * math.cos(slant) - r * 0.08
                P.append((x + qx, y0 + qy, f0 + math.sqrt(max((r + lid * (0.62 if sign > 0 else 0.45)) ** 2 - qx * qx - qy * qy, 1e-5))))
            h.path(P, np.array([0.30, 0.80, 1.0, 0.82, 0.30]) * lid * thick, 0.010, 18, both=True)
        self.pli([(x - 0.036, y0 - 0.028, 0.186), (x - 0.004, y0 - 0.046, 0.186), (x + 0.032, y0 - 0.036, 0.164)], 0.0100, 0.0042, 0.0026, 0.75, both=True)   # poche
        self.pli([(x - 0.030, y0 - 0.044, 0.186), (x + 0.004, y0 - 0.060, 0.182), (x + 0.040, y0 - 0.046, 0.158)], 0.0080, 0.0030, 0.0018, 0.75, both=True)

    def _nez(self, h, t):
        n, g, c = t['nez'], t['nez_gros'], t['crochu']
        P = [(0, 0.040, 0.176), (0, 0.014 + 0.004 * t['bosse'], 0.206 + 0.016 * n + 0.014 * t['bosse']), (0, -0.020, 0.226 + 0.050 * n + 0.010 * t['bosse']), (0, -0.054 - 0.010 * c, 0.228 + 0.092 * n - 0.006 * c), (0, -0.078 - 0.030 * c, 0.216 + 0.112 * n - 0.034 * c)]
        h.path(P, [0.017 * g, 0.0205 * g, 0.0255 * g, 0.0275 * g, 0.0150 * g], 0.022, 30, flat=((1.0, 0, 0), 0.84))
        self.nez = P
        h.ell((0, -0.036, 0.200), (0.034 * g, 0.036, 0.036), 0.026)
        h.ell((0.0250 * g, -0.052, 0.220 + 0.022 * n), (0.0150 * g, 0.0150 * g, 0.0270), 0.021, (0.16, 0.24, 0.12), both=True)     # ailes
        h.path([(0.0165 * g, -0.076, 0.234 + 0.026 * n), (0.0180 * g, -0.063, 0.224 + 0.024 * n), (0.0185 * g, -0.053, 0.212 + 0.020 * n)], [0.0076, 0.0080, 0.0055], 0.005, 8, 'cut', both=True)
        self.pli([(0.040 * g, -0.030, 0.204), (0.049 * g, -0.052, 0.198), (0.044 * g, -0.072, 0.194)], 0.0085, 0.0040, 0.0008, 0.7, both=True)

    def _bouche(self, h, t):
        c, s, g = 0.102 * t['bouche'], t['sourire'], t['gueule']
        y = -0.104
        h.ell((0, y + 0.004, 0.142), (0.076, 0.044, 0.052), 0.04)                                                # museau
        line = [(-1.0, 0.030 * s), (-0.72, 0.010 * s), (-0.36, -0.002), (0, -0.005), (0.36, -0.002), (0.72, 0.010 * s), (1.0, 0.030 * s)]
        slit = [self._face(u * c, y + dy) for u, dy in line]
        self.fente, self.baille = slit, 0.0035 + 0.0200 * g
        gap = np.array([0.16, 0.66, 0.96, 1.0, 0.96, 0.66, 0.16]) * self.baille
        up = [(px, py + r + 0.003, pf - 0.004) for (px, py, pf), r in zip(slit, gap)]
        low = [(px, py - r - 0.004, pf - 0.004) for (px, py, pf), r in zip(slit, gap)]
        h.path(up, [0.004, 0.0082, 0.0094, 0.0086, 0.0094, 0.0082, 0.004], 0.014, 34)
        h.path(low, [0.004, 0.0092, 0.0118, 0.0126, 0.0118, 0.0092, 0.004], 0.014, 34)
        h.path([(px, py, pf + 0.004) for px, py, pf in slit], gap, 0.005, 40, 'cut')
        h.path([(px * 0.86, py, pf - 0.024) for px, py, pf in slit], gap * 0.92, 0.005, 40, 'cut')
        for k in (0, 1):   # plis des coins
            self.pli([(c * (1.02 + 0.10 * k), y + 0.034 * s + 0.022, 0.140), (c * (1.12 + 0.12 * k), y + 0.030 * s - 0.004, 0.122), (c * (1.06 + 0.12 * k), y + 0.030 * s - 0.034, 0.116)], 0.0095, 0.0042, 0.0020, 0.75, both=True)

    def _face(self, x, y):
        p = self.f.cast(self.hd.at(x, y, 0.42), np.array([0, 0, 1.0]))
        return (x, y, CENTRE[2] - float(p[2]))

    def _lame(self, points, radii, k, n, op, side, ff, both=False):
        """Feuille épaisse le long d'une courbe, aplatie bien en travers de chaque tronçon. (L.path
        garde une seule direction : sur une courbe de biais il fait des côtes, comme une fougère.)"""
        for s in ((1, -1) if both else (1,)):
            P = L.spline(np.array([self.hd.at(s * q[0], q[1], q[2]) for q in points], float), n)
            R_ = L.spread(radii, n)
            T_ = L.unit(np.gradient(P, axis=0))
            W = np.array([s * side[0], side[1], -side[2]], float)
            W = L.unit(W - T_ * (T_ @ W)[:, None])
            pad = float(R_.max()) + k * 1.2 + 0.012
            w = self.f.window(P.min(0) - pad, P.max(0) + pad)
            if w is None:
                continue
            sl, X, Y, Z = w
            best = None
            for i in range(n - 1):
                a, ba = P[i], P[i + 1] - P[i]
                dx, dy, dz = X - F(a[0]), Y - F(a[1]), Z - F(a[2])
                u = np.clip((dx * F(ba[0]) + dy * F(ba[1]) + dz * F(ba[2])) * F(1 / (ba @ ba)), 0, 1)
                dx, dy, dz = dx - u * F(ba[0]), dy - u * F(ba[1]), dz - u * F(ba[2])
                q = dx * dx + dy * dy + dz * dz
                r = F(R_[i]) + F(R_[i + 1] - R_[i]) * u
                g = [F(W[i, j]) + F(W[i + 1, j] - W[i, j]) * u for j in range(3)]
                e = (dx * g[0] + dy * g[1] + dz * g[2]) ** 2
                k0 = np.sqrt(q + e * F(1 / ff ** 2 - 1))
                k1 = np.sqrt(q + e * F(1 / ff ** 4 - 1)) + F(1e-6)
                d = (k0 - r) * k0 / k1
                best = d if best is None else np.minimum(best, d)
            self.f.blend(sl, best, k, op)

    def _oreilles(self, h, t):
        ln, hi, up, dr = t['oreille'], t['oreille_haut'], t['leve'], t['tombe']
        self.axe = [(0.146, 0.018, 0.012), (0.176 + 0.120 * ln, 0.034 + 0.062 * up, -0.024), (0.172 + 0.265 * ln, 0.040 + 0.082 * up - 0.030 * dr, -0.064), (0.168 + 0.405 * ln, 0.022 + 0.074 * up - 0.118 * dr, -0.098)]
        self.haut = [0.056 * hi, 0.075 * hi, 0.054 * hi, 0.0150]
        side = L.unit(np.array([-0.26, 0.0, 1.0]))
        self._lame(self.axe, self.haut, 0.022, 36, 'add', side, 0.22, both=True)
        cup = [(x + side[0] * 0.0190, y, f + side[2] * 0.0190) for x, y, f in self.axe]
        self._lame(cup, [q * k for q, k in zip(self.haut, (0.55, 0.82, 0.76, 0.20))], 0.010, 36, 'cut', side, 0.24, both=True)
        P = [np.array(q) for q in L.spline(np.array(self.axe, float), 9)]   # un pli de cartilage dans la conque
        h.path([tuple(P[1] + (0.0, 0.018, 0.010)), tuple(P[3] + (0, 0.006, 0.006)), tuple(P[5] + (0, -0.004, 0.004))], [0.0080, 0.0085, 0.0030], 0.010, 14, both=True)
        line, wide = L.spline(np.array(self.axe, float), 41), np.interp(np.linspace(0, 1, 41), np.linspace(0, 1, 4), self.haut)
        for a, b, edge in ((9, 17, 0.70), (15, 24, 0.66), (22, 31, 0.58), (8, 15, -0.72), (14, 23, -0.68), (21, 30, -0.60)):   # nervures, de la tige vers le bord
            c = line[(a + b) // 2]
            h.path([tuple(line[a] + (0, 0.10 * edge * wide[a], 0.004)), tuple(c + (0, 0.45 * edge * wide[(a + b) // 2], 0.0035)), tuple(line[b] + (0, edge * wide[b], 0.0045))], [0.0030, 0.0036, 0.0022], 0.009, 8, both=True)
        for sx, part, edge, r in t['dechire']:   # échancrures : côté (±1), place le long, bord (+1 haut, -1 bas), rayon
            i = int(part * 40)
            c = line[i] + (0, edge * wide[i] * 0.98, 0)
            h.path([(sx * (c[0] - r * 0.2), c[1] + edge * r * 0.7, c[2]), (sx * c[0], c[1], c[2]), (sx * (c[0] + r * 0.5), c[1] - edge * r * 1.3, c[2])], [r * 1.25, r * 0.85, r * 0.14], 0.003, 8, 'cut')

    def oreille(self, sx, part, edge=0.0):
        """Point du modèle sur l'oreille : sx côté (±1), part le long, edge en travers (-1 bas, +1 haut)."""
        q = L.spline(np.array(self.axe, float), 41)[int(round(part * 40))]
        wide = float(np.interp(part, np.linspace(0, 1, 4), self.haut))
        return self.at(sx * q[0], q[1] + edge * wide, q[2])

    def _rides(self, h, t):
        r = t['rides']
        rnd = random.Random(t['seed'])
        if r > 0.2:
            for k, y in enumerate((0.092, 0.112, 0.130)):
                self.pli([(x * 0.104, y - 0.012 * x * x + 0.003 * math.sin(5 * x + k), 0.17) for x in np.linspace(-1, 1, 9)], 0.0090, 0.0030 * r, 0.0014 * r, 0.8, wobble=0.003, seed=k)
            for k in range(3):   # rides du nez
                self.pli([(-0.026, 0.030 - 0.014 * k, 0.20), (0, 0.022 - 0.014 * k, 0.24), (0.026, 0.030 - 0.014 * k, 0.20)], 0.0066, 0.0024 * r, 0.0010 * r, 0.7)
            for k in range(3):   # patte d'oie
                self.pli([(0.118, 0.012 - 0.010 * k, 0.160), (0.136, 0.020 - 0.018 * k, 0.142), (0.150, 0.026 - 0.028 * k, 0.112)], 0.0075, 0.0026 * r, 0.0010 * r, 0.8, both=True)
            self.pli([(0.012, 0.050, 0.205), (0.015, 0.070, 0.198), (0.012, 0.088, 0.186)], 0.0085, 0.0042 * r, 0.0014 * r, 0.7, both=True)
            for k in range(3):   # joues
                self.pli([(0.104 + 0.010 * k, -0.050 - 0.004 * k, 0.150), (0.118 + 0.010 * k, -0.082, 0.126), (0.112 + 0.010 * k, -0.116, 0.104)], 0.0085, 0.0026 * r, 0.0010 * r, 0.8, both=True)
        spots = []
        for k in range(t['verrues']):
            spots.append((rnd.uniform(-0.15, 0.15), rnd.choice((rnd.uniform(0.07, 0.13), rnd.uniform(-0.13, -0.02))), 0.16, rnd.uniform(0.0055, 0.0105), rnd.uniform(0.0030, 0.0060)))
        if spots:
            h.lumps(spots)

    def masque_gueule(self, p, grow=0.0):
        """1 dans la gueule, 0 sur la peau."""
        d, s = L.seg_dist(np.asarray(p, F), np.array([self.at(*q) for q in self.fente]))
        far = np.array([0.16, 0.66, 0.96, 1.0, 0.96, 0.66, 0.16], F) * self.baille
        total = float(np.linalg.norm(np.diff(np.array([self.at(*q) for q in self.fente]), axis=0), axis=1).sum())
        r = np.interp(s / total, np.linspace(0, 1, 7), far)
        q = np.asarray(p, F)
        face = np.interp(q[:, 0], [k[0] for k in self.fente], [CENTRE[2] - k[2] for k in self.fente])
        return np.clip(np.maximum(L.step(r + 0.003 + grow, r - 0.001 + grow, d), 0) * L.step(-0.002, 0.004, q[:, 2] - face), 0, 1)

    def peau(self, name='peau_tete', mat='chair_gob', tris=4400):
        o = np.array(CENTRE)

        def weight(p):
            q = p - o
            x, y, f = np.abs(q[:, 0]), q[:, 1], -q[:, 2]
            core = (x < 0.125) & (y > -0.150) & (y < 0.070) & (f > 0.130)
            face = (x < 0.160) & (y > -0.175) & (y < 0.110) & (f > 0.085)
            ear = x > 0.190
            return np.where(core, 0.16, np.where(face, 0.32, np.where(ear, 0.55, 1.0)))
        return self.f.object(name, mat, tris, weight, factor=0.0014)

    def yeux(self, bag, mat='lueur_oeil', cotes=(-1, 1)):
        x, y, f, r = self.oeil
        gx, gy = self.t['regard']
        for side in cotes:
            A.eyeball(bag, mat, self.at(side * x, y, f), np.array([side * 0.06 + gx, gy, -1.0]), r, rings=8, sides=18)

    def dents(self, bag, mat='dent_gob', haut=9, bas=9, crocs=(0.60, 0.034), seed=1, manque=0.12):
        """Dents pointues de travers ; crocs : (place 0 à 1 vers le coin, longueur) des deux défenses."""
        rnd = random.Random(seed)
        line = L.spline(np.array([self.at(*q) for q in self.fente], float), 61)
        gap = np.interp(np.linspace(0, 1, 61), np.linspace(0, 1, 7), np.array([0.16, 0.66, 0.96, 1.0, 0.96, 0.66, 0.16]) * self.baille)
        for sign, count in ((-1, haut), (1, bas)):
            for k in range(count):
                u = 0.12 + 0.76 * (k + 0.5) / count + rnd.uniform(-0.012, 0.012)
                if rnd.random() < manque:
                    continue
                i = int(u * 60)
                near = abs(abs(2 * u - 1) - crocs[0]) < 0.42 / count if crocs else False
                long = crocs[1] if near and sign > 0 else rnd.uniform(0.012, 0.021) * (0.7 + 0.5 * gap[i] / self.baille)
                r = 0.0088 if near and sign > 0 else rnd.uniform(0.0052, 0.0076)
                root = line[i] + (0, -sign * (gap[i] + 0.004), 0.004)
                lean = np.array([rnd.uniform(-0.25, 0.25), sign, -0.22 if near and sign > 0 else rnd.uniform(-0.15, 0.10)])
                tip = root + L.unit(lean) * (long + 0.004)
                L.tube(bag, mat, [root, (root + tip) / 2 + (rnd.uniform(-0.002, 0.002), 0, -0.002), tip], [r, r * 0.80, r * 0.10], 6, n=5)


# --- Tronc et membres ---------------------------------------------------------------------------

def tronc(ventre=1.0, maigre=0.4, bosse=1.0, carrure=1.0, mamelles=0.0, step=0.0042):
    """Du haut des cuisses à la base du cou : ventre en avant, dos rond, vertèbres saillantes."""
    v = ventre
    f = L.Field(L.ticks(-0.365, 0.365, step * STEP), L.ticks(0.500, 1.560, step * STEP), L.ticks(-0.265 - 0.10 * v, 0.330, step * STEP))
    f.ell((0, 0.775, 0.004), (0.176 + 0.018 * v, 0.140, 0.146), 0.03)
    f.ell((0.106, 0.690, 0.000), (0.098, 0.140, 0.106), 0.05, both=True)
    f.ell((0, 0.930, -0.044 - 0.018 * v), (0.188 + 0.034 * v, 0.158 + 0.022 * v, 0.140 + 0.050 * v), 0.06)
    f.ell((0, 0.850, -0.070 * v), (0.150 + 0.030 * v, 0.090 + 0.02 * v, 0.100 + 0.050 * v), 0.06)
    f.ell((0, 1.200, 0.012), (0.206 * carrure, 0.205, 0.150), 0.06)
    f.path([(-0.240 * carrure, 1.360, 0.018), (-0.120, 1.415, 0.044), (0, 1.425, 0.052), (0.120, 1.415, 0.044), (0.240 * carrure, 1.360, 0.018)], [0.074, 0.080, 0.086, 0.080, 0.074], 0.06, 24)
    f.ell((0, 1.335, 0.110), (0.176 * carrure, 0.142 * bosse, 0.110 * bosse), 0.06)                       # bosse
    f.ell((0, 1.440, -0.030), (0.092, 0.080, 0.090), 0.05)                                               # cou
    f.ell((0.088, 1.268 - 0.04 * mamelles, -0.104), (0.080, 0.044 + 0.040 * mamelles, 0.024 + 0.044 * mamelles), 0.040, (0.15, 0.25, 0.10), both=True)   # poitrine
    f.ell((0.118, 1.265, 0.146), (0.064, 0.086, 0.026), 0.040, (-0.10, -0.25, 0.20), both=True)          # omoplates
    f.path([(0.030, 1.405, -0.060), (0.110, 1.418, -0.050), (0.215, 1.400, -0.010)], [0.014, 0.012, 0.014], 0.022, 14, both=True)   # clavicules
    f.ell((0.292, 1.368, 0.002), (0.064, 0.068, 0.066), 0.04, both=True)                                 # moignons
    for k in range(11):   # épine dorsale
        y = 1.430 - 0.052 * k
        q = f.back(0.0, y)
        if q is not None:
            f.lumps([(np.asarray(q, float), 0.0200, 0.0095 * (0.6 + 0.6 * maigre) * (1.0 if y > 1.0 else 0.6))])
    if maigre > 0.15:
        for k in range(5):   # côtes
            P = [f.around(1.235 - 0.045 * k - 0.030 * math.sin(max(a - 0.5, 0)), a) for a in (0.42, 0.80, 1.20, 1.65, 2.10)]
            f.stroke(np.array(P, float), 0.0115, 0.0068 * maigre, 0.0026 * maigre, 0.6, 18, both=True)
    f.stroke(np.array([f.front(x, 0.870 - 0.040 * v * (1 - (x / 0.15) ** 2)) for x in np.linspace(-0.15, 0.15, 7)], float), 0.0130, 0.0070 * v, 0.0030 * v, 0.7, 20)   # pli sous le ventre
    nav = np.asarray(f.front(0.0, 0.955), float)
    f.ell(nav, (0.0110, 0.0150, 0.0180), 0.010, None, 'cut')
    f.nombril = nav
    for s in (-1, 1):
        f.lumps([(np.asarray(f.front(s * 0.100, 1.252 - 0.07 * mamelles), float), 0.0085, 0.0034)])
    return f


def griffe(bag, mat, at, way, long=0.034, r=0.0110, bend=(0, -0.35, 0)):
    """Griffe courbe, noire à la pointe (S de 0 à long)."""
    p, w = np.asarray(at, float), L.unit(np.asarray(way, float))
    b = np.asarray(bend, float)
    L.tube(bag, mat, [p - w * r * 0.6, p + w * long * 0.45, p + w * long * 0.95 + b * long * 0.5], [r, r * 0.78, r * 0.08], 6, n=6)


def miroir(bag):
    """Le même sac pour l'autre côté (x -> -x)."""
    out = L.Kitbag()
    for mat, (vs, fs, us, gs) in bag.parts.items():
        uv, k, faces, uvs = np.concatenate(us), 0, [], []
        for face in fs:
            n = len(face)
            faces.append(tuple(face[::-1]))
            uvs.append(uv[k:k + n][::-1])
            k += n
        out.add(mat, np.concatenate(vs) * np.array([-1, 1, 1], F), faces, np.concatenate(uvs), np.concatenate(gs))
    return out


def bras(gros=1.0, maigre=0.4):
    g, m = gros, maigre
    f = L.Field(L.ticks(-0.115, 0.125, 0.0034 * STEP), L.ticks(-0.352, 0.112, 0.0034 * STEP), L.ticks(-0.112, 0.112, 0.0034 * STEP))
    f.path([(0, 0.020, 0), (0.004, -0.060, 0), (0, -0.140, 0.002), (0, -0.230, 0.002), (0, -0.300, 0)], [0.068 * g, 0.062 * g, 0.047 * g, 0.040 * g, 0.037 * g], 0.02, 20)
    f.ell((0.022, -0.012, 0), (0.060 * g, 0.082, 0.068 * g), 0.03)
    f.ell((0.002, -0.132, -0.026), (0.034 * g, 0.076, 0.029 * g), 0.022)
    f.ell((0.002, -0.140, 0.028), (0.033 * g, 0.088, 0.027 * g), 0.022)
    f.stroke([(0.046, -0.060, -0.040), (0.050, -0.110, -0.014), (0.046, -0.190, 0.000)], 0.0120, 0.0050 * (0.5 + m), 0.0, 0.7)
    f.stroke([(-0.030, -0.070, -0.040), (-0.036, -0.140, -0.012), (-0.034, -0.210, 0.000)], 0.0110, 0.0040 * (0.5 + m), 0.0, 0.7)
    return f


def avant_bras(gros=1.0, main=False):
    """Du coude au poignet (0, -0,28, -0,014) ; main : la gauche, ouverte et griffue, d'un seul tenant."""
    g = gros
    low = -0.505 if main else -0.322
    f = L.Field(L.ticks(-0.095, 0.105, 0.0030 * STEP), L.ticks(low, 0.078, 0.0030 * STEP), L.ticks(-0.142 if main else -0.100, 0.100, 0.0030 * STEP))
    f.path([(0, 0.015, 0), (0, -0.060, 0.002), (0, -0.130, 0.000), (0, -0.205, -0.008), (0, -0.265, -0.013), (0, -0.282 if not main else -0.300, -0.016)],
           [0.049 * g, 0.055 * g, 0.056 * g, 0.045 * g, 0.033 * g, 0.031 * g], 0.02, 24)
    f.ell((0, 0.004, 0.036), (0.027 * g, 0.034, 0.031 * g), 0.018)                                        # pointe du coude
    f.ell((0.016, -0.090, -0.024), (0.036 * g, 0.080, 0.032 * g), 0.022)
    f.ell((0.022 * g, -0.262, 0.004), (0.014, 0.020, 0.015), 0.014)                                       # os du poignet
    for x, z in ((0.020, -0.040), (-0.012, -0.044), (0.040, -0.004)):
        f.stroke([(x, -0.110, z), (x * 0.8, -0.180, z * 0.95), (x * 0.6, -0.258, z * 0.8)], 0.0085, 0.0030, 0.0010, 0.7)
    marks = {}
    if main:
        f.ell((0, -0.338, -0.016), (0.030, 0.056, 0.050), 0.022, (0, 0, 0.05))
        f.ell((0.020, -0.330, -0.040), (0.024, 0.034, 0.026), 0.018)                                      # base du pouce
        marks['bouts'] = []
        for k in range(3):
            z = -0.052 + 0.040 * k
            P = [(-0.002, -0.366, z * 0.80 - 0.006), (-0.006, -0.408, z * 1.12 - 0.008), (0.010, -0.446, z * 1.24 - 0.010), (0.032, -0.468, z * 1.26 - 0.012)]
            f.path(P, [0.0185, 0.0165, 0.0165, 0.0125], 0.012, 20)
            f.ell(P[1], (0.0190, 0.0170, 0.0185), 0.008)
            f.ell(P[2], (0.0180, 0.0160, 0.0175), 0.008)
            marks['bouts'].append((np.array(P[3]), np.array([0.70, -0.72, 0.0])))
        P = [(0.016, -0.318, -0.052), (0.026, -0.352, -0.084), (0.040, -0.386, -0.094), (0.052, -0.408, -0.092)]
        f.path(P, [0.0190, 0.0175, 0.0165, 0.0120], 0.012, 18)
        marks['bouts'].append((np.array(P[3]), np.array([0.50, -0.86, 0.05])))
        for k in range(3):   # tendons du dos de la main
            z = -0.052 + 0.040 * k
            f.stroke([(-0.030, -0.310, z * 0.5 - 0.014), (-0.028, -0.345, z * 0.75 - 0.010), (-0.020, -0.372, z * 0.95 - 0.008)], 0.0080, -0.0030, 0.0, 0.7)
    return f, marks


def cuisse(gros=1.0):
    g = gros
    f = L.Field(L.ticks(-0.130, 0.130, 0.0038 * STEP), L.ticks(-0.478, 0.062, 0.0038 * STEP), L.ticks(-0.135, 0.130, 0.0038 * STEP))
    f.path([(0, 0.010, 0), (0.006, -0.090, -0.006), (0.004, -0.220, -0.012), (0, -0.330, -0.010), (0, -0.425, -0.002)], [0.090 * g, 0.088 * g, 0.071 * g, 0.050 * g, 0.041 * g], 0.02, 22)
    f.ell((0.010, -0.170, -0.046), (0.050 * g, 0.120, 0.040 * g), 0.03)
    f.stroke([(0.052, -0.110, -0.050), (0.048, -0.220, -0.040), (0.036, -0.330, -0.030)], 0.0130, 0.0044, 0.0, 0.7)
    return f


def tibia(gros=1.0):
    g = gros
    f = L.Field(L.ticks(-0.100, 0.100, 0.0033 * STEP), L.ticks(-0.392, 0.072, 0.0033 * STEP), L.ticks(-0.105, 0.115, 0.0033 * STEP))
    f.path([(0, 0.010, 0), (0.006, -0.080, 0.012), (0.006, -0.160, 0.018), (0, -0.260, 0.012), (0, -0.350, 0.006)], [0.051 * g, 0.052 * g, 0.050 * g, 0.037 * g, 0.035 * g], 0.02, 22)
    f.ell((0, 0.002, -0.034), (0.041 * g, 0.046, 0.030), 0.018)                                           # rotule
    f.ell((0.004, -0.120, 0.046), (0.038 * g, 0.076, 0.030 * g), 0.026)                                   # mollet
    f.stroke([(0.006, -0.050, -0.052), (0.004, -0.170, -0.040), (0, -0.300, -0.030)], 0.0085, -0.0050, 0.0, 0.8)   # crête du tibia
    return f


def pied(large=1.0):
    """Pied nu, coordonnées prises du genou : cheville à -0,335, plante à -0,412, trois orteils."""
    w = large
    f = L.Field(L.ticks(-0.112, 0.112, 0.0029 * STEP), L.ticks(-0.420, -0.238, 0.0029 * STEP), L.ticks(-0.250, 0.112, 0.0029 * STEP))
    f.path([(0, -0.275, 0.010), (0, -0.335, 0.008)], [0.026, 0.040], 0.02, 8)
    f.ell((0.030, -0.332, 0.010), (0.014, 0.017, 0.017), 0.014, None, both=True)                          # chevilles
    f.ell((0, -0.380, 0.044), (0.038, 0.034, 0.044), 0.022)
    f.path([(0, -0.336, -0.010), (0, -0.362, -0.050), (0, -0.382, -0.100)], [0.040, 0.043 * w, 0.040 * w], 0.024, 14, flat=((0, 1.0, 0), 0.80))
    marks = []
    for k in range(3):
        x = (k - 1) * 0.052 * w
        far = -0.196 - 0.018 * (k == 1)
        P = [(x * 0.62, -0.382, -0.090), (x * 1.02, -0.381, -0.142), (x * 1.18, -0.394, far)]
        f.path(P, [0.0265, 0.0255, 0.0200], 0.014, 16)
        f.ell(P[1], (0.0265, 0.0235, 0.0260), 0.010)
        f.stroke([(x * 0.40, -0.352, -0.040), (x * 0.70, -0.360, -0.088), (x * 0.98, -0.360, -0.136)], 0.0095, -0.0036, 0.0, 0.7)
        marks.append((np.array(P[2]), np.array([x * 0.9, -0.012, -0.100])))
    f.shape(lambda X, Y, Z: F(-0.4115) - Y, (-0.2, -0.43, -0.4), (0.2, -0.36, 0.2), 0.004, 'keep')
    return f, marks


def membres(p, gros=1.0, maigre=0.4, mat='chair_gob', ongle='griffe', jambes=True, tris=(820, 820, 1250, 1250, 760, 700, 900), nus='d'):
    """Pose tous les membres nus ; rend les volumes à habiller : bras, avant, main (gauche), cuisse, tibia, pied.
    nus : côté de la jambe nue ; 'd' vaut pour les deux, 'g' laisse la droite à une botte."""
    out = {}
    out['bras'] = f = bras(gros, maigre)
    p.put('bras_d', f.object('peau_bras_d', mat, tris[0]))
    out['avant'], _ = f, _ = avant_bras(gros)
    p.put('avant_bras_d', f.object('peau_avant_d', mat, tris[1]))
    out['main'], marks = f, marks = avant_bras(gros, True)
    p.put('avant_bras_g', f.object('peau_avant_g', mat, tris[2], lambda q: np.where(q[:, 1] < -0.290, 0.45, 1.0)))
    b = L.Kitbag()
    for at, way in marks['bouts']:
        griffe(b, ongle, at + L.unit(way) * 0.004, way, 0.040, 0.0112, (0.35, -0.10, 0))
    p.bag('avant_bras_g', b, 60)
    f, marks = C.poing(1.16)
    for k, q in enumerate(marks['jointures']):
        f.lumps([(np.asarray(q, float), 0.0120, 0.0035)])
    p.put('poing_d', f.object('peau_poing_d', mat, tris[3], lambda q: np.where(q[:, 0] > -0.03, 0.45, 1.0)))
    b = L.Kitbag()
    r = marks['r']
    for at, out_ in marks['bouts']:
        griffe(b, ongle, np.asarray(at) + out_ * r * 0.55 + (-0.004, 0, 0), (-0.95, -0.22, 0.0), 0.030, r * 0.62, (0, 0.30, 0))
    at, out_ = marks['pouce']
    griffe(b, ongle, at + L.unit(out_) * r * 0.30, (0.92, 0.10, 0.30), 0.032, r * 0.70, (0, 0.30, 0))
    p.bag('poing_d', b, 60)
    if jambes:
        out['cuisse'] = f = cuisse(gros)
        p.put('cuisse_d', f.object('peau_cuisse_d', mat, tris[4]))
        out['tibia'] = f = tibia(gros)
        p.put('tibia_' + nus, f.object('peau_tibia_' + nus, mat, tris[5]))
        out['pied'], marks = f, marks = pied()
        p.put('pied_' + nus, f.object('peau_pied_' + nus, mat, tris[6], lambda q: np.where(q[:, 2] < -0.09, 0.6, 1.0)))
        b = L.Kitbag()
        for at, way in marks:
            griffe(b, ongle, at + L.unit(way) * 0.010 + (0, 0.004, 0), way, 0.040, 0.0135, (0, -0.22, 0))
        p.bag('pied_' + nus, b, 60)
    return out


def deux_cotes(p, piece, bag, angle=50, fix=True):
    """Pose le même accessoire à droite et à gauche, pour l'avant-bras dont la main gauche est à part."""
    other = miroir(bag)
    p.bag(piece + '_d', bag, angle, fix)
    p.bag(piece + '_g', other, angle, fix)


# --- Peinture -------------------------------------------------------------------------------------

PEAUX = {   # (creux, plein, ventre, sang, tache)
    'olive': ((28, 36, 16), (78, 92, 42), (128, 126, 78), (112, 52, 38), (44, 40, 18)),
    'mousse': ((20, 36, 24), (60, 92, 56), (116, 132, 88), (110, 54, 44), (24, 44, 30)),
    'blafarde': ((62, 58, 56), (128, 122, 108), (164, 154, 134), (138, 74, 72), (86, 74, 74)),
    'lilas': ((46, 38, 52), (104, 92, 112), (146, 132, 140), (128, 60, 78), (70, 54, 80)),
    'ardoise': ((28, 34, 40), (78, 90, 96), (124, 128, 124), (110, 58, 56), (44, 50, 58)),
    'terre': ((40, 30, 22), (98, 78, 56), (140, 120, 92), (120, 56, 42), (62, 44, 32)),
    'marais': ((25, 34, 21), (66, 84, 47), (122, 128, 86), (114, 54, 42), (34, 44, 24)),
    'prune': ((38, 26, 38), (92, 66, 86), (138, 114, 124), (140, 60, 70), (58, 36, 54)),
    'basalte': ((32, 30, 40), (88, 84, 104), (134, 124, 142), (132, 62, 96), (50, 45, 64)),
    'soufre': ((52, 48, 16), (122, 116, 48), (160, 152, 96), (130, 64, 36), (84, 66, 24)),
}


def ventre_clair(p):
    """Où la peau pâlit : le devant du tronc (repère du modèle)."""
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    return L.step(0.04, -0.09, z) * L.step(0.19, 0.09, np.abs(x)) * L.step(0.70, 0.80, y) * L.step(1.42, 1.28, y)


def peau(teinte='olive', seed=0, taches=0.6, clair=None, sang=None, sale=0.3, extra=None):
    """Cuir de crapaud : marbrures, taches cernées, grains, creux sombres, sang sous la peau fine.
    clair(points), sang(points) -> 0..1 : où elle pâlit, où elle rougit. extra(t, c, h) -> (c, h)."""
    dark, light, pale, blush, spot = (np.asarray(k, F) for k in PEAUX[teinte])

    def paint(t):
        n1 = L.pmap(lambda q: L.fbm(q, 7, 4, seed + 1), t.P)
        n2 = L.pmap(lambda q: L.fbm(q, 34, 3, seed + 2), t.P)
        c = L.mix(dark, light, np.clip(0.52 + 0.75 * n1 + 0.40 * n2, 0, 1))
        if clair is not None:
            c = L.mix(c, pale, np.clip(clair(t.P) * (0.85 + 0.5 * n1), 0, 1) * 0.85)
        d1, d2, key = L.pmap(lambda q: L.cells(q + 0.010 * np.stack([L.gnoise(q * 40, k) for k in range(3)], 1), 19, seed + 3), t.P)
        mine = key > 1 - 0.55 * taches
        c = L.mix(c, spot, L.step(0.40, 0.26, d1) * mine * 0.62)
        c = L.mix(c, light * 1.12, np.exp(-(((d1 - 0.40) / 0.05) ** 2)) * mine * 0.35)
        g1, _, gk = L.pmap(lambda q: L.cells(q, 105, seed + 4), t.P)
        grain = L.step(0.42, 0.12, g1) * (0.4 + 0.6 * gk)
        c = c * (0.93 + 0.13 * grain)[:, None]
        if sang is not None:
            c = L.mix(c, blush, np.clip(sang(t.P) * (0.8 + 0.7 * n2), 0, 1) * 0.62)
        vein = L.step(0.955, 0.995, L.pmap(lambda q: L.ridges(q + 0.01 * np.stack([L.gnoise(q * 30, 9)] * 3, 1), 13, 2, seed + 5), t.P))
        c = L.mix(c, dark * 0.9 + blush * 0.15, vein * 0.30)
        c = L.mix(c, dark * 0.62 + blush * 0.06, L.step(-18, -150, t.C1) * 0.56)      # les plis : de l'ombre, pas de l'encre
        c = L.mix(c, dark * 0.66, L.step(-10, -65, t.C2) * 0.40)
        c = L.mix(c, np.minimum(light * 1.30 + 10, 235), L.step(28, 170, t.C1) * 0.38)
        if sale:
            c = L.mix(c, (34, 28, 22), L.step(0.10, 0.50, n1 + 0.4 * n2) * L.step(0.95, 0.45, t.O) * sale)
        h = 0.0011 * grain + 0.0006 * n2
        if extra is not None:
            c, h = extra(t, c, h)
        return c, h
    return paint


def visage(v, teinte='olive', seed=0, taches=0.5, sang=1.0, cerne=0.6, gorge=(66, 14, 16), extra=None, **more):
    """Peau de la tête : nez, joues et oreilles irrigués, cernes, lèvres sombres, gueule rouge."""
    o = np.array(CENTRE, F)
    blush = np.asarray(PEAUX[teinte][3], F)
    dark = np.asarray(PEAUX[teinte][0], F)
    ex, ey, ef, er = v.oeil
    tip = np.array(v.at(*v.nez[-2]), F)

    def rouge(p):
        q = p - o
        ear = L.step(0.200, 0.330, np.abs(q[:, 0])) * (0.55 + 0.45 * L.step(-0.02, 0.03, -q[:, 2] + 0.18 * (np.abs(q[:, 0]) - 0.2)))
        nose = np.exp(-((np.linalg.norm(p - tip, axis=1) / 0.040) ** 2))
        cheek = np.exp(-(((np.abs(q[:, 0]) - 0.115) / 0.034) ** 2 + ((q[:, 1] + 0.026) / 0.026) ** 2)) * (q[:, 2] < 0)
        return np.clip(0.70 * ear + 0.75 * nose + 0.45 * cheek, 0, 1) * sang

    def pale(p):
        q = p - o
        return L.step(0.10, 0.03, np.abs(q[:, 0])) * L.step(-0.06, -0.13, q[:, 1]) * (q[:, 2] < 0) * 0.7

    def dessus(t, c, h):
        q = t.P - o
        x, y = np.abs(q[:, 0]), q[:, 1]
        front = q[:, 2] < -0.10
        ring = np.exp(-(((x - ex) / (er * 1.45)) ** 2 + ((y - ey) / (er * 1.15)) ** 2) ** 1.5) * front
        c = L.mix(c, dark * 0.45 + blush * 0.12, ring * cerne)
        m = v.masque_gueule(t.P)
        lip = np.clip(v.masque_gueule(t.P, 0.008) - m, 0, 1)
        c = L.mix(c, dark * 0.55 + blush * 0.32, lip * 0.75)
        c = L.mix(c, np.asarray(gorge, F) * (0.6 + 0.5 * L.step(0.2, 0.8, t.O))[:, None], m)
        return extra(t, q, c, h) if extra is not None else (c, h)
    return peau(teinte, seed, taches, pale, rouge, extra=dessus, **more)


def oeil(iris=(196, 128, 20), blanc=(78, 66, 26), fente=0.26, bord=(40, 22, 6)):
    """Œil de nuit qui luit : iris fibreux, pupille en fente verticale (fente : sa largeur)."""
    iris, blanc, bord = (np.asarray(k, F) for k in (iris, blanc, bord))

    def paint(t):
        a, th = t.S, t.V * math.tau
        x, y = a * np.cos(th), a * np.sin(th)
        fib = L.gnoise(np.stack([np.cos(th) * 9, np.sin(th) * 9, a * 4], 1).astype(F), 5)
        c = L.mix(blanc, blanc * np.array([0.8, 0.5, 0.4], F), L.step(0.45, 0.80, a))
        ir = L.mix(iris * 1.20, iris * 0.55, L.step(0.08, 0.44, a + 0.05 * fib)) * (0.92 + 0.34 * fib)[:, None]
        c = L.mix(c, ir, L.step(0.46, 0.43, a))
        c = L.mix(c, bord, np.exp(-(((a - 0.445) / 0.030) ** 2)) * 0.9)
        c = L.mix(c, (5, 4, 4), L.step(1.08, 0.92, np.hypot(x / (0.33 * fente), y / 0.34)))
        c = c * (1 - 0.55 * L.step(0.10, 0.45, y))[:, None]
        shine = L.step(0.070, 0.042, np.hypot(x + 0.12, y - 0.13))
        return L.mix(c, (244, 240, 224), shine * 0.95), np.zeros(len(t), F)
    return paint


def griffe_peinte(t):
    """Corne jaune sale au pied, noire à la pointe."""
    n = L.gnoise(t.P * F(160), 3)
    return L.mix((120, 104, 72), (20, 17, 15), np.clip(t.S / 0.030 + 0.25 * n, 0, 1)), np.zeros(len(t), F)


def dent_peinte(t):
    n = L.gnoise(t.P * F(170), 4)
    return L.mix((116, 92, 48), (206, 194, 152), np.clip(t.S / 0.014 + 0.30 * n, 0, 1)), np.zeros(len(t), F)


def peindre(p, v, teinte='olive', iris=(196, 128, 20), seed=0, taches=0.6, corps=None, **tete):
    """Recettes du corps nu : tête, tronc et membres de même teinte, yeux, griffes, dents."""
    p.paint(chair_gob=corps or peau(teinte, seed, taches, ventre_clair), lueur_oeil=oeil(iris), griffe=griffe_peinte, dent_gob=dent_peinte, chair_visage=visage(v, teinte, seed, taches * 0.8, **tete))
    p.finesse('peau_tete', lambda q: np.where((np.abs(q[:, 0]) < 0.165) & (q[:, 2] < -0.18), 1.75, 1.1))
    p.finesse('tete_lueur_oeil', 1.8)


def nu(p, v, ventre=1.0, maigre=0.4, bosse=1.0, gros=1.0, carrure=1.0, mamelles=0.0, taille=0.86, dents=None, tris=(2300, 1500, 4400), nus='d', sculpte=None, poids=None, yeux=(-1, 1)):
    """Tout le corps nu d'un gobelin, prêt à habiller. Rend les volumes : tronc et membres.
    sculpte(tronc) : ce qu'on y creuse avant de le mailler ; poids : où garder de la finesse ;
    yeux : côtés qui ont un œil."""
    out = membres(p, gros, maigre, nus=nus)
    out['tronc'] = f = tronc(ventre, maigre, bosse, carrure, mamelles)
    if sculpte:
        sculpte(f)
    B.haut_bas(p, f, 'peau', 'chair_gob', tris[:2], cut=taille, weight=poids)
    p.put('tete', v.peau(mat='chair_visage', tris=tris[2]))
    bag = L.Kitbag()
    v.yeux(bag, cotes=yeux)
    p.bag('tete', bag, 80)
    bag = L.Kitbag()
    v.dents(bag, **(dents or {}))
    p.bag('tete', bag, 60)
    return out
