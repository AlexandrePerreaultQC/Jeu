"""Les grandes sculptures des repaires de boss (132) : les visages des anciens, les chevaliers de pierre, le crâne du colosse et son poing. Taillées comme celles
de ../village/sculptures.py (x vers l'avant, y en haut, z sur le côté ; quelques centimètres de haut, un millimètre de grain), puis posées à leur taille par
atelier.sculpture()."""
import math

import numpy as np

from sculptures import VOLUMES

X, Y, Z = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)
OEIL_ANCIEN = np.array((0.0098, 0.0917, 0.0152))                                              # le milieu de l'œil gauche : on y allume une lueur
OEIL_COLOSSE = np.array((0.0150, 0.0560, 0.0205))


def anneau_(g, c, a, b, u, v, r, k=0.0008, n=40, op='add'):
    """Un anneau ovale de centre c, dans le plan des directions u et v."""
    t = np.linspace(0, 2 * math.pi, 25)
    g.path(np.asarray(c, float) + np.outer(np.cos(t) * a, u) + np.outer(np.sin(t) * b, v), [r] * 25, k, n, op)


# --- Les anciens ------------------------------------------------------------------------------------------------------------------------

def _ancien(f, g):
    """Le visage d'un ancien, taillé dans une pierre levée : 13 cm de la pointe de la barbe au bandeau, le regard vers x ; son dos se noie dans la roche."""
    g.ell((-0.0140, 0.0880, 0), (0.0260, 0.0440, 0.0360), 0.004)
    g.path([(-0.0100, 0.0600, 0), (-0.0110, 0.0300, 0), (-0.0160, 0.0060, 0)], [0.0300, 0.0250, 0.0130], 0.008, 20, flat=(X, 0.62))
    for w in (-1, 1):
        g.ell((0.0005, 0.0785, w * 0.0190), (0.0130, 0.0125, 0.0120), 0.006)                                                              # la pommette
        g.path([(-0.0060, 0.1105, w * 0.0345), (0.0070, 0.1090, w * 0.0245), (0.0150, 0.1035, w * 0.0115), (0.0168, 0.0985, w * 0.0010)], [0.0050, 0.0068, 0.0072, 0.0060], 0.0035, 28)
    for w in (-1, 1):
        g.ell((0.0125, 0.0920, w * 0.0152), (0.0098, 0.0060, 0.0108), 0.0020, op='cut')                                                   # l'orbite
        g.ell((0.0032, 0.0916, w * 0.0152), (0.0070, 0.0052, 0.0088), 0.0004)                                                            # l'œil, sa paupière lourde
        g.path([(0.0030, 0.0935, w * 0.0250), (0.0098, 0.0962, w * 0.0155), (0.0092, 0.0930, w * 0.0062)], [0.0016, 0.0024, 0.0016], 0.0010, 18)
        g.path([(0.0030, 0.0890, w * 0.0245), (0.0088, 0.0868, w * 0.0150), (0.0092, 0.0890, w * 0.0064)], [0.0012, 0.0016, 0.0012], 0.0012, 18)
    g.path([(0.0150, 0.1000, 0), (0.0218, 0.0890, 0), (0.0285, 0.0770, 0), (0.0275, 0.0735, 0)], [0.0054, 0.0058, 0.0074, 0.0076], 0.0030, 24, flat=(Z, 0.95))                                # le nez
    for w in (-1, 1):
        g.ell((0.0205, 0.0738, w * 0.0076), (0.0068, 0.0046, 0.0050), 0.0016)
        g.ell((0.0245, 0.0698, w * 0.0046), (0.0026, 0.0018, 0.0026), 0.0010, op='cut')
    g.ell((0.0150, 0.0600, 0), (0.0062, 0.0040, 0.0100), 0.0016, op='cut')                                                                # la bouche entrouverte
    g.ell((0.0150, 0.0555, 0), (0.0082, 0.0034, 0.0092), 0.0014)
    for k in range(-3, 4):                                                                                                               # la barbe, sept mèches qui ondulent
        z, a = k * 0.0074, abs(k)
        bas = 0.0 if a == 0 else 0.0055 + 0.0050 * a
        ond = 0.0016 * (1 if k % 2 else -1)
        g.path([(0.0130 - 0.0016 * a, 0.0540 + 0.0010 * a, z), (0.0200 - 0.0022 * a, 0.0420, z * 1.08 + ond), (0.0190 - 0.0022 * a, 0.0260, z * 1.02 - ond), (0.0130 - 0.0016 * a, bas + 0.0080, z * 0.90 + ond), (0.0075, bas, z * 0.80)],
               [0.0050, 0.0062, 0.0056, 0.0042, 0.0012], 0.0010, 36)
    for y, r in ((0.0290, 0.0064), (0.0165, 0.0056)):                                                                                    # deux anneaux sur la mèche du milieu
        anneau_(g, (0.0192 - 0.10 * (0.029 - y), y, -0.0008), r, r, X, Z, 0.0016)
    for w in (-1, 1):                                                                                                                    # la moustache, roulée au bout
        g.path([(0.0238, 0.0672, w * 0.0018), (0.0232, 0.0635, w * 0.0110), (0.0180, 0.0520, w * 0.0218), (0.0135, 0.0395, w * 0.0272), (0.0128, 0.0325, w * 0.0236), (0.0150, 0.0340, w * 0.0188), (0.0160, 0.0385, w * 0.0202)],
               [0.0046, 0.0064, 0.0058, 0.0044, 0.0034, 0.0027, 0.0012], 0.0012, 44)
        for q in (-0.0020, 0.0020):
            g.stroke([(0.0290, 0.0650 + q, w * 0.0070), (0.0245, 0.0570 + q, w * 0.0200), (0.0180, 0.0420 + q, w * 0.0290)], 0.0012, 0.0011, n=26)
        g.stroke([(0.0220, 0.0760, w * 0.0128), (0.0170, 0.0690, w * 0.0205), (0.0110, 0.0600, w * 0.0245)], 0.0015, 0.0014, n=20)       # le pli de la joue
        for k in range(3):                                                                                                               # les cheveux, trois mèches qui tombent du bandeau
            x, z = -0.0035 - 0.0075 * k, 0.0330 + 0.0030 * k
            g.path([(x, 0.1140, w * z), (x + 0.0010, 0.0900, w * (z + 0.0040)), (x + 0.0030, 0.0620, w * (z + 0.0016)), (x + 0.0010, 0.0340 - 0.006 * k, w * (z - 0.0010)), (x - 0.0020, 0.0200 - 0.008 * k, w * (z - 0.0050))],
                   [0.0056, 0.0060, 0.0056, 0.0044, 0.0010], 0.0012, 32)
        for k in range(3):                                                                                                               # la patte d'oie
            g.stroke([(0.0060, 0.0900 - 0.002 * k, w * 0.0262), (0.0010, 0.0890 - 0.0050 * k, w * 0.0330)], 0.0011, 0.0010, n=10)
    for y in (0.1068, 0.1100):                                                                                                           # le front plissé
        g.stroke([(0.0120, y + 0.0014, -0.0160), (0.0190, y - 0.0010, 0), (0.0120, y + 0.0014, 0.0160)], 0.0011, 0.0010, n=24)
    b = [(-0.0170, 0.1205, -0.0395), (-0.0010, 0.1200, -0.0315), (0.0100, 0.1190, -0.0170), (0.0135, 0.1185, 0), (0.0100, 0.1190, 0.0170), (-0.0010, 0.1200, 0.0315), (-0.0170, 0.1205, 0.0395)]       # le bandeau
    g.path(b, [0.0072] * 7, 0.0010, 50, flat=(X, 0.42))
    for q in (-0.0052, 0.0052):
        g.stroke([(p[0] + 0.006, p[1] + q, p[2]) for p in b], 0.0011, 0.0014, taper=0.0, n=60)
    for k in range(-4, 5):
        if k:
            t = k * 0.0066
            x = float(np.interp(abs(t), (0, 0.0170, 0.0315), (0.0135, 0.0100, -0.0010)))
            g.ell((x + 0.0052, 0.1190, t), (0.0022, 0.0022, 0.0018), 0.0004, op='cut')
    g.ell((0.0160, 0.1186, 0), (0.0046, 0.0068, 0.0064), 0.0008)
    anneau_(g, (0.0196, 0.1186, 0), 0.0036, 0.0036, Y, Z, 0.0010, 0.0006, 30, 'cut')
    for k in range(-4, 5):                                                                                                               # les cheveux tirés en arrière, au-dessus du bandeau
        z = k * 0.0072
        x = 0.0080 - 0.55 * abs(z)
        g.path([(x, 0.1225, z), (x - 0.0060, 0.1310, z * 0.94), (x - 0.0190, 0.1360, z * 0.80), (x - 0.0320, 0.1350, z * 0.66)], [0.0040, 0.0056, 0.0062, 0.0050], 0.0014, 18)


def _ancienne(f, g):
    """L'ancienne : les yeux clos sous son voile de pierre, deux nattes, un croissant couché au front. Mêmes mesures que l'ancien."""
    g.ell((-0.0130, 0.0870, 0), (0.0255, 0.0400, 0.0300), 0.004)
    g.path([(-0.0060, 0.0600, 0), (-0.0080, 0.0420, 0), (-0.0070, 0.0240, 0)], [0.0190, 0.0165, 0.0210], 0.008, 16)
    g.path([(-0.0120, 0.0300, 0), (-0.0120, 0.0120, 0), (-0.0170, 0.0000, 0)], [0.0330, 0.0340, 0.0280], 0.008, 16, flat=(X, 0.56))
    g.ell((0.0075, 0.0560, 0), (0.0082, 0.0068, 0.0086), 0.005)                                                                          # le menton
    for w in (-1, 1):
        g.ell((0.0015, 0.0775, w * 0.0160), (0.0115, 0.0115, 0.0110), 0.007)
        g.path([(-0.0030, 0.1020, w * 0.0285), (0.0080, 0.1052, w * 0.0190), (0.0125, 0.1030, w * 0.0090), (0.0135, 0.0980, w * 0.0010)], [0.0032, 0.0046, 0.0048, 0.0044], 0.0040, 26)
        g.ell((0.0135, 0.0935, w * 0.0140), (0.0085, 0.0064, 0.0098), 0.0030, op='cut')
        g.ell((0.0040, 0.0930, w * 0.0140), (0.0078, 0.0064, 0.0088), 0.0006)                                                            # la paupière close
        g.stroke([(0.0050, 0.0915, w * 0.0235), (0.0120, 0.0892, w * 0.0145), (0.0110, 0.0912, w * 0.0058)], 0.0014, 0.0020, taper=0.2, n=22)
        for k in range(3):                                                                                                               # des larmes de pluie, creusées par les siècles
            z = 0.0095 + 0.0042 * k
            g.stroke([(0.0110, 0.0868, w * z), (0.0125, 0.0760, w * (z + 0.0008)), (0.0095, 0.0620 + 0.003 * k, w * (z + 0.0022))], 0.0010, 0.0010, n=18)
    g.path([(0.0125, 0.0995, 0), (0.0185, 0.0890, 0), (0.0245, 0.0785, 0), (0.0238, 0.0750, 0)], [0.0042, 0.0044, 0.0055, 0.0054], 0.0030, 22)
    for w in (-1, 1):
        g.ell((0.0180, 0.0752, w * 0.0054), (0.0054, 0.0036, 0.0038), 0.0014)
        g.ell((0.0215, 0.0722, w * 0.0034), (0.0020, 0.0014, 0.0019), 0.0008, op='cut')
    g.ell((0.0085, 0.0655, 0), (0.0100, 0.0090, 0.0120), 0.004)
    g.path([(0.0110, 0.0652, -0.0088), (0.0172, 0.0676, -0.0034), (0.0178, 0.0670, 0), (0.0172, 0.0676, 0.0034), (0.0110, 0.0652, 0.0088)], [0.0010, 0.0022, 0.0021, 0.0022, 0.0010], 0.0010, 24)      # les lèvres
    g.path([(0.0110, 0.0646, -0.0084), (0.0174, 0.0622, 0), (0.0110, 0.0646, 0.0084)], [0.0010, 0.0028, 0.0010], 0.0010, 20)
    voile = [(-0.0080, 0.0260, 0.0350), (-0.0010, 0.0600, 0.0345), (0.0035, 0.0920, 0.0335), (0.0060, 0.1150, 0.0220), (0.0075, 0.1235, 0.0)]                                     # le voile, deux plis
    for d, r, x in ((0.0, 0.0056, 0.0), (0.0068, 0.0072, -0.0070)):
        p = [(a + x, b + d * (0.2 + 0.8 * (b > 0.1)), c + d * 0.8 * (c > 0)) for a, b, c in voile]
        g.path(p + [(a, b, -c) for a, b, c in p[-2::-1]], [r] * 9, 0.0016, 70)
    g.path([(-0.0220, 0.1220, 0), (-0.0120, 0.1300, 0), (-0.0020, 0.1290, 0)], [0.0340, 0.0310, 0.0240], 0.004, 14, flat=(Y, 0.40))
    croissant = [(0.0100, 0.1210, w_) for w_ in (-0.0085, -0.0050, 0.0, 0.0050, 0.0085)]                                                 # le croissant couché du diadème
    g.path([(0.0150 - abs(p[2]) * 0.35, 0.1165 - 0.0052 * (1 - (p[2] / 0.0085) ** 2) + 0.0010, p[2]) for p in croissant], [0.0005, 0.0019, 0.0027, 0.0019, 0.0005], 0.0006, 26)
    g.ell((0.0155, 0.1172, 0), (0.0024, 0.0024, 0.0024), 0.0004)
    for w in (-1, 1):                                                                                                                    # les nattes : deux brins qui se croisent
        axe = np.array([(0.0020, 0.0640, 0.0265), (0.0080, 0.0480, 0.0270), (0.0120, 0.0300, 0.0245), (0.0110, 0.0130, 0.0215), (0.0070, 0.0010, 0.0200)]) * (1, 1, w)
        t = np.linspace(0, 1, 60)
        c = np.stack([np.interp(t, np.linspace(0, 1, 5), axe[:, i]) for i in range(3)], 1)
        for q in (0.0, math.pi):
            a = 2 * math.pi * 3.4 * t + q
            g.path(c + np.stack([np.sin(2 * a) * 0.0014, 0 * a, np.cos(a) * 0.0034], 1), [0.0040] * 59 + [0.0014], 0.0008, 90)
        anneau_(g, (0.0082, 0.0050, w * 0.0202), 0.0052, 0.0052, X, Z, 0.0018)
    t = np.linspace(-1, 1, 15)                                                                                                           # le torque
    g.path(np.stack([0.0165 - 0.0170 * t ** 2, 0.0400 - 0.0100 * (1 - t ** 2), 0.0215 * t], 1), [0.0030] * 15, 0.0010, 40)
    for w in (-1, 1):
        g.ell((0.0010, 0.0400, w * 0.0212), (0.0040, 0.0040, 0.0040), 0.0008)
    a = np.linspace(0, 5.2 * math.pi, 60)                                                                                                # une spirale au creux de la gorge
    g.path(np.stack([0.0075 + 0 * a, 0.0170 + np.sin(a) * (0.0010 + 0.0042 * a / a[-1]), np.cos(a) * (0.0010 + 0.0042 * a / a[-1])], 1), [0.0011] * 60, 0.0005, 90)


# --- Les chevaliers de pierre -----------------------------------------------------------------------------------------------------------

def unit_(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def _marche(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


class Repere_:
    """Un repère à soi dans le volume g : l'origine o, l'unité k, où l'on regarde (avant) et où est le haut. Les points s'écrivent (avant, haut, côté)."""

    def __init__(self, g, o, k, avant=X, haut=Y):
        self.g, self.o, self.k = g, np.asarray(o, float), k
        f = unit_(avant)
        u = unit_(np.asarray(haut, float) - f * (np.asarray(haut, float) @ f))
        self.axes = np.stack([f, u, np.cross(f, u)])

    def __call__(self, *q):
        return self.o + self.k * np.asarray(q, float) @ self.axes

    def r(self, *q):
        return [a * self.k for a in q]

    def local(self, x, y, z):
        """Les coordonnées (avant, haut, côté) de points du volume."""
        d = [(q - o) / self.k for q, o in zip((x, y, z), self.o)]
        return [sum(d[i] * a[i] for i in range(3)) for a in self.axes]

    def forme(self, fn, lo, hi, k, op='add'):
        """Une forme libre donnée dans ce repère : fn(avant, haut, côté) rend une distance, en unités du repère."""
        c = np.array([self(a, b, q) for a in (lo[0], hi[0]) for b in (lo[1], hi[1]) for q in (lo[2], hi[2])]).reshape(-1, 3)
        self.g.shape(lambda x, y, z: fn(*self.local(x, y, z)) * self.k, c.min(0), c.max(0), k * self.k, op)


def _heaume_(g, o, k, avant=X, haut=Y, fin=False):
    """Un grand heaume fermé : sa proue descend en pointe devant la gorge, une seule fente, basse au milieu, et, comme sur les blasons de la guilde, une couronne
    de créneaux autour du crâne. o : le milieu de son bord ; k : son rayon ; il monte à 2.2 k. fin : les détails d'une grande tête."""
    m = Repere_(g, o, k, avant, haut)
    angle = lambda a, c: np.abs(np.arctan2(c, a))

    def rayon(b):
        return np.interp(b, (-0.5, 0.0, 0.7, 1.16, 1.26, 1.62, 1.95), (0.94, 0.97, 1.04, 1.05, 0.98, 0.94, 0.83))

    def rho(a, c):                                                                                                                       # pincé à l'avant : la proue
        q = np.maximum(a, 0)
        return np.sqrt(a * a * np.where(a > 0, 0.80, 0.96) + c * c + 0.80 * q * np.abs(c))

    def bas(a, c):
        return -0.46 * np.maximum(np.cos(angle(a, c)), 0) ** 2.0

    def pente(a, c):
        return 0.15 * np.minimum(angle(a, c) / 1.1, 1.0)

    def casque(a, b, c):
        dome = (np.sqrt((a * a + c * c) / 0.86 + np.maximum(b - 1.45, 0) ** 2 / 0.40) - 1.0) * 0.68
        return np.maximum(np.maximum(rho(a, c) - rayon(b), dome), (bas(a, c) - b) * 0.90)

    def anneau(b0, b1, saillie, ouvre=9.0, suit=None):
        def f(a, b, c):
            y = b - (suit(a, c) if suit else 0.0)
            return np.maximum(np.maximum(np.abs(y - (b0 + b1) / 2) - (b1 - b0) / 2, np.abs(rho(a, c) - rayon(b)) - saillie), angle(a, c) - ouvre)
        return f

    boite = ((-1.5, -0.75, -1.5), (1.75, 2.5, 1.5))
    m.forme(casque, *boite, 0.02)
    m.forme(anneau(0.0, 0.15, 0.080, suit=bas), *boite, 0.03)                                                                             # le bord
    m.forme(anneau(1.28, 1.40, 0.105, 1.36, pente), *boite, 0.03)                                                                         # le sourcil et la lèvre de la fente
    m.forme(anneau(0.98, 1.08, 0.070, 1.36, pente), *boite, 0.03)
    m.forme(anneau(1.60, 1.76, 0.095), *boite, 0.02)                                                                                      # la couronne

    def creneaux(a, b, c):
        n = 8
        q = np.abs(np.mod(np.arctan2(c, a) * n / (2 * math.pi), 1.0) - 0.5)
        return np.maximum(np.maximum(np.abs(b - 1.86) - 0.20, np.abs(rho(a, c) - 0.99 - 0.22 * (b - 1.7)) - 0.080), (0.22 - q) * 2 * math.pi / n)

    m.forme(creneaux, *boite, 0.015)
    m.forme(lambda a, b, c: np.maximum(np.maximum(np.abs(b - pente(a, c) - 1.18) - 0.090, angle(a, c) - 1.16), 0.76 - rho(a, c)), *boite, 0.02, 'cut')       # la fente
    pas = np.linspace(0.32, 0.98, 6) if fin else (0.36, 0.66, 0.96)
    for w in (-1, 1):                                                                                                                    # les fentes d'air, en éventail sur chaque joue
        for i, t in enumerate(pas):
            u = 1.02 / math.sqrt(0.80 * math.cos(t) ** 2 + math.sin(t) ** 2 + 0.80 * math.cos(t) * math.sin(t))
            h0, h1 = 0.70 - 0.10 * abs(i / (len(pas) - 1) - 0.35), 0.18 + 0.12 * i / (len(pas) - 1)
            r = 0.045 if fin else 0.075
            g.path([m(u * math.cos(t), h1, w * u * math.sin(t)), m(u * math.cos(t), h0, w * u * math.sin(t))], m.r(r, r), 0.012 * k, 10, op='cut', flat=(m(math.cos(t), 0, w * math.sin(t)) - m(0, 0, 0), 1.0))
        g.ell(m(0.04, 1.20, w * 1.05), m.r(0.17, 0.17, 0.15), 0.02 * k)                                                                    # le clou de la visière
    if fin:
        for t in np.linspace(-math.pi, math.pi, 26, endpoint=False):
            u = 1.0 / math.sqrt((0.80 if math.cos(t) > 0 else 0.96) * math.cos(t) ** 2 + math.sin(t) ** 2 + 0.80 * max(math.cos(t), 0) * abs(math.sin(t)))
            y = 0.075 - 0.46 * max(math.cos(t), 0) ** 2
            g.ell(m(u * 1.05 * math.cos(t), y, u * 1.05 * math.sin(t)), m.r(0.050, 0.050, 0.050), 0.01 * k)                                  # ses rivets
            g.ell(m(u * 1.025 * math.cos(t), 1.68, u * 1.025 * math.sin(t)), m.r(0.045, 0.045, 0.045), 0.01 * k)
        g.path([m(1.20, 0.92, 0), m(1.21, 0.40, 0), m(1.13, -0.30, 0)], m.r(0.055, 0.070, 0.050), 0.03 * k, 16)                             # l'arête de la proue
    return m


def fente_(o, k, avant=X, haut=Y, fond=0.80, demi=0.085, n=21, ouvre=1.0):
    """Ce qu'on voit au fond de la fente d'un heaume posé en o : une bande de points (n, 2, 3), dans le repère de la sculpture, où allumer une lueur."""
    m = Repere_(None, o, k, avant, haut)
    t = np.linspace(-ouvre, ouvre, n)
    r = fond / np.sqrt(0.80 * np.cos(t) ** 2 + np.sin(t) ** 2 + 0.80 * np.cos(t) * np.abs(np.sin(t)))
    b = 1.18 + 0.15 * np.minimum(np.abs(t) / 1.1, 1.0)
    return np.stack([np.stack([m(r[i] * math.cos(t[i]), b[i] + w * demi, r[i] * math.sin(t[i])) for i in range(n)]) for w in (1, -1)], 1)


PENCHE = math.radians(9)
HEAUMES = {'chevalier': ((0.0014, 0.1172, 0), 0.0098, (math.cos(PENCHE), -math.sin(PENCHE), 0), (math.sin(PENCHE), math.cos(PENCHE), 0)), 'tete': ((0.0, 0.0140, 0), 0.0420, X, Y),
           'heaume': ((0.0, 0.0195, 0), 0.0420, X, Y)}


def _ecu_(g, o, large, haut, avant=X, up=Y, ep=0.0032):
    """Un écu bombé, son rebord, et la tour des hauts bourgs en relief. o : le milieu de son bord du haut ; il descend de haut."""
    m = Repere_(g, o, 1.0, avant, up)
    W, H = large / 2, haut

    def plan(b, c):                                                                                                                      # la distance au contour (b : sous le bord du haut, négatif)
        t = np.clip((-b - 0.30 * H) / (0.70 * H), 0, 1)
        w = W * (1 - t ** 2.1)
        return np.maximum((np.abs(c) - w) * np.interp(t, (0, 0.5, 1), (1.0, 0.92, 0.62)), b - 0.030 * H * (1 - (c / W) ** 2))

    def tour(b, c):
        b = b + 0.60 * H
        u = H / 0.070
        q = lambda x, w, y0, y1: np.maximum(np.abs(c - x * u) - w * u, np.abs(b - (y0 + y1) / 2 * u) - (y1 - y0) / 2 * u)
        d = np.minimum(q(0, 0.0060, 0.0, 0.0225), q(0, 0.0086, 0.0215, 0.0265))
        for x in (-0.0068, 0.0, 0.0068):
            d = np.minimum(d, q(x, 0.0018, 0.0260, 0.0310))
        d = np.minimum(d, q(0, 0.0080, -0.0030, 0.0010))
        porte = np.minimum(q(0, 0.0022, -0.0005, 0.0060), np.sqrt(c * c + (b - 0.0060 * u) ** 2) - 0.0022 * u)
        return np.maximum(d, -porte)

    def corps(a, b, c):
        p = plan(b, c)
        x = a + c * c / (2.3 * large) + 0.03 * b
        x = x - 0.0011 * _marche(-0.0030, -0.0022, p) - 0.0013 * _marche(0.0004, -0.0004, tour(b, c))
        return np.maximum(np.abs(x) - ep / 2, p)

    m.forme(corps, (-0.012, -H - 0.003, -W - 0.003), (0.008, 0.004, W + 0.003), 0.0006)
    return m


def _chevalier(f, g):
    """Un chevalier de pierre, gardien d'une tombe : la tête un peu penchée, les deux mains sur son grand écu posé au sol, sa cape en longs plis. 14 cm, le regard vers x."""
    g.path([(-0.0010, 0.000, 0), (-0.0005, 0.030, 0), (0, 0.056, 0), (0, 0.073, 0)], [0.0238, 0.0188, 0.0152, 0.0136], 0.004, 30, flat=(X, 0.70))                       # la cotte
    for k in range(-5, 6):
        a = k * 0.36
        g.stroke([(0.0168 * math.cos(a), 0.001, 0.0244 * math.sin(a)), (0.0134 * math.cos(a), 0.028, 0.0194 * math.sin(a)), (0.0104 * math.cos(a), 0.060, 0.0148 * math.sin(a))], 0.0024, 0.0024, taper=0.5, n=26)
    for w in (-1, 1):
        g.path([(0.0080, 0.0045, w * 0.0125), (0.0200, 0.0032, w * 0.0160), (0.0285, 0.0018, w * 0.0180)], [0.0056, 0.0046, 0.0014], 0.0014, 14, flat=(Y, 0.75))          # les solerets
        for q in (0.35, 0.6):
            x = 0.0080 + 0.0205 * q
            g.stroke([(x, 0.0010, w * 0.0118), (x + 0.0012, 0.0080, w * 0.0150), (x, 0.0010, w * 0.0205)], 0.0010, 0.0008, n=10)
    anneau_(g, (0.0, 0.0710, 0), 0.0104, 0.0146, X, Z, 0.0019, 0.0006)                                                                    # la ceinture d'armes
    g.path([(0.0, 0.0720, 0), (0.0006, 0.0860, 0), (0.0012, 0.1010, 0), (0.0, 0.1120, 0)], [0.0128, 0.0126, 0.0166, 0.0138], 0.003, 26, flat=(X, 0.72))                   # le torse
    g.path([(-0.0010, 0.1080, 0), (0.0, 0.1180, 0)], [0.0156, 0.0106], 0.003, 10, flat=(X, 0.80))                                          # le camail
    for w in (-1, 1):
        for y, z, r in ((0.1112, 0.0182, (0.0096, 0.0064, 0.0082)), (0.1056, 0.0200, (0.0086, 0.0046, 0.0068)), (0.1012, 0.0208, (0.0074, 0.0036, 0.0058))):          # les spallières
            g.ell((0, y, w * z), r, 0.0008)
        g.path([(0.0, 0.1020, w * 0.0206), (0.0002, 0.0930, w * 0.0226), (0.0016, 0.0880, w * 0.0228)], [0.0048, 0.0044, 0.0046], 0.0014, 14)
        g.ell((0.0014, 0.0878, w * 0.0232), (0.0056, 0.0054, 0.0050), 0.0008)                                                           # la cubitière
        g.path([(0.0030, 0.0874, w * 0.0218), (0.0120, 0.0836, w * 0.0150), (0.0210, 0.0800, w * 0.0076)], [0.0048, 0.0044, 0.0036], 0.0012, 16)
        for q in (0.0, 0.012):
            g.path([(0.0075 + q * 0.75, 0.0896 - q * 0.36, w * (0.0186 - q * 0.55)), (0.0062 + q * 0.75, 0.0852 - q * 0.36, w * (0.0232 - q * 0.55))], [0.0014, 0.0014], 0.0008, 8)
    _ecu_(g, (0.0262, 0.0752, 0), 0.0420, 0.0745)
    for w in (-1, 1):                                                                                                                    # les gantelets, posés sur l'écu
        g.ell((0.0228, 0.0790, w * 0.0062), (0.0062, 0.0036, 0.0056), 0.0010)
        for k in range(4):
            z = w * (0.0022 + 0.0027 * k)
            g.path([(0.0255, 0.0806, z), (0.0292, 0.0790, z), (0.0300, 0.0738 + 0.0004 * k, z)], [0.0018, 0.0018, 0.0012], 0.0004, 14)
    _heaume_(g, *HEAUMES['chevalier'])
    g.path([(-0.0080, 0.1130, 0), (-0.0120, 0.0750, 0), (-0.0165, 0.0350, 0), (-0.0200, 0.0005, 0)], [0.0178, 0.0212, 0.0252, 0.0296], 0.0024, 34, flat=(X, 0.24))      # la cape
    for w in (-1, 1):                                                                                                                    # ses deux pans, qui encadrent le corps
        g.path([(-0.0030, 0.1130, w * 0.0176), (-0.0060, 0.0900, w * 0.0240), (-0.0070, 0.0500, w * 0.0268), (-0.0060, 0.0005, w * 0.0300)], [0.0044, 0.0044, 0.0050, 0.0062], 0.0014, 32)
        g.path([(-0.0010, 0.0860, w * 0.0262), (0.0000, 0.0480, w * 0.0286), (0.0020, 0.0005, w * 0.0318)], [0.0020, 0.0032, 0.0042], 0.0010, 28)
        g.path([(0.0060, 0.1160, w * 0.0100), (0.0010, 0.1168, w * 0.0140), (-0.0070, 0.1155, w * 0.0140), (-0.0110, 0.1140, 0)], [0.0022, 0.0032, 0.0036, 0.0036], 0.0014, 20)
        g.ell((0.0096, 0.1130, w * 0.0090), (0.0024, 0.0034, 0.0034), 0.0006)                                                           # les fermaux
    g.path([(0.0104, 0.1126, -0.0080), (0.0124, 0.1100, 0), (0.0104, 0.1126, 0.0080)], [0.0011, 0.0013, 0.0011], 0.0006, 18)
    for k in range(-4, 5):
        g.stroke([(-0.0275, 0.001, k * 0.0062), (-0.0215, 0.050, k * 0.0050), (-0.0125, 0.100, k * 0.0034)], 0.0028, 0.0030, taper=0.4, n=30)


def _tete(f, g):
    """La tête d'un chevalier colossal, tombée de sa statue : le heaume couronné d'un _chevalier en plus fin, brisé au cou, un créneau parti, une fêlure en travers.
    11 cm du cou à la couronne ; elle se pose sur le côté, à demi enterrée."""
    _heaume_(g, *HEAUMES['tete'], fin=True)
    r = 0.0400                                                                                                                           # le camail, puis le cou brisé
    g.path([(-0.0010, 0.0160, 0), (-0.0015, 0.0060, 0), (-0.0020, -0.0040, 0)], [r, r * 1.06, r * 1.12], 0.002, 14)
    for j, y in enumerate(np.arange(-0.0040, 0.0130, 0.0034)):
        rr = float(np.interp(y, (-0.004, 0.006, 0.016), (r * 1.12, r * 1.06, r)))
        for q in np.linspace(0, 2 * math.pi, 58, endpoint=False) + (j % 2) * math.pi / 58:
            g.ell((-0.0016 + math.cos(q) * rr, y, math.sin(q) * rr), (0.0019, 0.0022, 0.0019), 0.0006)
    for c, q in (((-0.0400, 0.1020, -0.0300), (0.0240, 0.0260, 0.0240)), ((-0.0130, 0.0980, -0.0430), (0.0150, 0.0130, 0.0140)), ((0.0100, 0.1010, 0.0420), (0.0130, 0.0100, 0.0120))):       # des créneaux partis
        g.ell(c, q, 0.0010, op='cut')
    for s, ligne in enumerate(([(0.0200, 0.0900, 0.0330), (0.0250, 0.0740, 0.0360), (0.0160, 0.0560, 0.0420), (0.0060, 0.0400, 0.0440), (-0.0060, 0.0260, 0.0430)],
                               [(0.0440, 0.0420, -0.0080), (0.0380, 0.0320, -0.0200), (0.0300, 0.0180, -0.0290)], [(-0.0380, 0.0700, 0.0220), (-0.0430, 0.0480, 0.0060), (-0.0420, 0.0300, -0.0060)])):
        g.stroke(ligne, 0.0014, 0.0028, taper=0.3, n=60, wobble=0.0035, seed=11 + s)


def _heaume_vide(f, g):
    """Le même heaume, vide, posé par terre ou sur une tombe : 9 cm du bord à la couronne."""
    m = _heaume_(g, *HEAUMES['heaume'], fin=True)
    g.ell(m(0.0, -0.20, 0), m.r(0.84, 1.00, 0.80), 0.0006, op='cut')
    g.stroke([m(0.55, 1.50, 0.75), m(0.70, 1.00, 0.85), m(0.55, 0.60, 1.02), m(0.62, 0.30, 0.95)], 0.0016, 0.0022, taper=0.4, n=40, wobble=0.002, seed=4)                   # le coup qui l'a fendu


def _gisant(f, g):
    """Un chevalier couché sur sa dalle, tête vers -x : 24 cm, son écu sur le corps, les mains dessus, un chien à ses pieds ; 4 cm d'épaisseur."""
    g.box((-0.0990, 0.0050, 0), (0.0170, 0.0060, 0.0250), 0.0045, 0.002, (0, 0, 0))                                                        # le coussin, ses quatre glands
    for w in (-1, 1):
        for x in (-0.0830, -0.1150):
            g.ell((x, 0.0050, w * 0.0250), (0.0036, 0.0036, 0.0036), 0.0010)
        g.stroke([(-0.1100, 0.0110, w * 0.0170), (-0.0980, 0.0115, w * 0.0110), (-0.0860, 0.0110, w * 0.0160)], 0.0016, 0.0010, n=14)
    q = math.radians(12)                                                                                                                 # le heaume regarde le ciel, un peu vers ses pieds
    _heaume_(g, (-0.0860, 0.0200, 0), 0.0112, (math.sin(q), math.cos(q), 0), (-math.cos(q), math.sin(q), 0))
    g.path([(-0.0870, 0.0180, 0), (-0.0780, 0.0150, 0)], [0.0118, 0.0150], 0.002, 8, flat=(Y, 0.80))
    g.path([(-0.0800, 0.0110, 0), (-0.0600, 0.0140, 0), (-0.0350, 0.0125, 0), (-0.0100, 0.0110, 0)], [0.0150, 0.0190, 0.0158, 0.0160], 0.003, 28, flat=(Y, 0.66))           # le torse
    g.path([(-0.0120, 0.0100, 0), (0.0250, 0.0100, 0), (0.0520, 0.0085, 0)], [0.0160, 0.0172, 0.0184], 0.003, 24, flat=(Y, 0.55))                                           # la cotte, ses plis
    for w in (-1, 1):
        for x, z, r in ((-0.0740, 0.0195, (0.0076, 0.0086, 0.0082)), (-0.0670, 0.0212, (0.0060, 0.0078, 0.0070)), (-0.0615, 0.0218, (0.0050, 0.0068, 0.0060))):
            g.ell((x, 0.0125, w * z), r, 0.0008)
        g.path([(-0.0620, 0.0115, w * 0.0220), (-0.0500, 0.0105, w * 0.0238), (-0.0430, 0.0125, w * 0.0232)], [0.0050, 0.0046, 0.0050], 0.0012, 16)
        g.ell((-0.0430, 0.0125, w * 0.0238), (0.0054, 0.0054, 0.0050), 0.0008)
        g.path([(-0.0430, 0.0140, w * 0.0220), (-0.0400, 0.0215, w * 0.0140), (-0.0400, 0.0262, w * 0.0060)], [0.0046, 0.0042, 0.0034], 0.0010, 16)
        g.path([(0.0480, 0.0090, w * 0.0085), (0.0680, 0.0085, w * 0.0085), (0.0840, 0.0080, w * 0.0085)], [0.0076, 0.0068, 0.0058], 0.0012, 18)                               # les jambes
        for x in (0.0590, 0.0680):
            anneau_(g, (x, 0.0085, w * 0.0085), 0.0072, 0.0072, Y, Z, 0.0010, 0.0006)
        g.path([(0.0835, 0.0080, w * 0.0088), (0.0870, 0.0160, w * 0.0105), (0.0890, 0.0230, w * 0.0118)], [0.0062, 0.0046, 0.0012], 0.0012, 14)                               # les solerets, pointes en l'air
    for z in (-0.0110, -0.0055, 0.0, 0.0055, 0.0110):
        g.stroke([(0.0100, 0.0190, z * 0.9), (0.0300, 0.0180, z), (0.0560, 0.0170, z * 1.1)], 0.0022, 0.0020, taper=0.4, n=20)
    _ecu_(g, (-0.0500, 0.0228, 0), 0.0330, 0.0600, Y, (-1.0, 0.0, 0.0), 0.0030)
    for w in (-1, 1):                                                                                                                    # les mains, l'une sur l'autre au bord de l'écu
        g.ell((-0.0420 - 0.0040 * w, 0.0275, w * 0.0044), (0.0046, 0.0030, 0.0062), 0.0008)
        for k in range(4):
            x = -0.0452 - 0.0040 * w + 0.0022 * k
            g.path([(x, 0.0296, w * 0.0030), (x + 0.0002, 0.0296, w * -0.0024), (x + 0.0004, 0.0272, w * -0.0064)], [0.0014, 0.0014, 0.0010], 0.0003, 12)
    g.path([(0.0960, 0.0060, -0.0190), (0.1010, 0.0085, -0.0060), (0.1000, 0.0085, 0.0070), (0.0950, 0.0080, 0.0140)], [0.0064, 0.0082, 0.0078, 0.0062], 0.003, 24)            # le chien, couché en rond
    g.ell((0.0930, 0.0140, 0.0170), (0.0060, 0.0056, 0.0054), 0.0020)
    g.path([(0.0905, 0.0125, 0.0200), (0.0870, 0.0100, 0.0245)], [0.0036, 0.0022], 0.0012, 8)
    for w in (-1, 1):
        g.path([(0.0950, 0.0172, 0.0170 + w * 0.0038), (0.0985, 0.0160, 0.0170 + w * 0.0070)], [0.0026, 0.0012], 0.0008, 8, flat=(Y, 0.5))
        g.path([(0.0930, 0.0060, 0.0110 + w * 0.0040), (0.0850, 0.0030, 0.0150 + w * 0.0040)], [0.0030, 0.0024], 0.0010, 8)
    g.path([(0.0990, 0.0060, -0.0200), (0.0930, 0.0040, -0.0260), (0.0860, 0.0035, -0.0240)], [0.0026, 0.0020, 0.0010], 0.0010, 14)


# --- Le colosse --------------------------------------------------------------------------------------------------------------------------

def _colosse(f, g):
    """Le crâne d'un géant à cornes, posé sur sa mâchoire : 12 cm du menton à la nuque, deux défenses qui remontent. Ses cornes se posent à part, à RACINE."""
    g.ell((-0.0280, 0.0640, 0), (0.0400, 0.0330, 0.0400), 0.004)                                                                         # le crâne
    g.ell((-0.0100, 0.0560, 0), (0.0300, 0.0250, 0.0330), 0.008)
    g.path([(0.0060, 0.0420, 0), (0.0220, 0.0370, 0), (0.0340, 0.0320, 0)], [0.0250, 0.0215, 0.0165], 0.008, 18, flat=(Y, 0.80))           # le mufle
    g.path([(-0.0560, 0.0900, 0), (-0.0260, 0.1000, 0), (0.0000, 0.0880, 0), (0.0160, 0.0740, 0)], [0.0050, 0.0070, 0.0060, 0.0030], 0.006, 26, flat=(Z, 0.6))                                                      # la crête
    for w in (-1, 1):
        g.path([(-0.0020, 0.0790, w * 0.0370), (0.0140, 0.0770, w * 0.0250), (0.0205, 0.0700, w * 0.0110), (0.0215, 0.0640, 0)], [0.0070, 0.0088, 0.0080, 0.0066], 0.0060, 28)                                        # l'arcade
        g.path([(0.0220, 0.0440, w * 0.0225), (0.0080, 0.0430, w * 0.0350), (-0.0120, 0.0440, w * 0.0400), (-0.0320, 0.0500, w * 0.0360)], [0.0056, 0.0062, 0.0056, 0.0070], 0.005, 30, flat=(Z, 0.75))                 # la pommette
        g.path([(-0.0230, 0.0830, w * 0.0300), (-0.0260, 0.0880, w * 0.0430)], [0.0150, 0.0132], 0.006, 12)                                # la racine de la corne
        anneau_(g, (-0.0262, 0.0884, w * 0.0436), 0.0130, 0.0130, X, unit_((0, 1, -0.33 * w)), 0.0026, 0.0016)
    for w in (-1, 1):
        g.ell((0.0190, 0.0575, w * 0.0205), (0.0190, 0.0122, 0.0125), 0.0020, op='cut')                                                  # l'orbite
        g.ell((-0.0160, 0.0620, w * 0.0420), (0.0160, 0.0130, 0.0100), 0.0040, op='cut')                                                 # la tempe
        g.path([(0.0390, 0.0480, w * 0.0030), (0.0420, 0.0400, w * 0.0062), (0.0400, 0.0370, w * 0.0040)], [0.0026, 0.0052, 0.0030], 0.0016, 14, op='cut')                                                          # le nez
        for q in range(3):
            g.stroke([(0.0290, 0.0470 - 0.004 * q, w * 0.0130), (0.0200, 0.0440 - 0.004 * q, w * 0.0215), (0.0060, 0.0420 - 0.003 * q, w * 0.0330)], 0.0011, 0.0010, n=18)
    g.path([(0.0400, 0.0510, 0), (0.0470, 0.0400, 0)], [0.0024, 0.0016], 0.0012, 8)
    g.path([(-0.0400, 0.0290, 0), (-0.0060, 0.0270, 0), (0.0260, 0.0220, 0), (0.0420, 0.0200, 0)], [0.0230, 0.0210, 0.0130, 0.0070], 0.0030, 26, op='cut')                                                          # la gueule
    for w in (-1, 1):                                                                                                                    # la mâchoire du bas
        g.path([(-0.0340, 0.0440, w * 0.0350), (-0.0360, 0.0220, w * 0.0360), (-0.0260, 0.0070, w * 0.0340), (0.0060, 0.0050, w * 0.0270), (0.0320, 0.0070, w * 0.0160), (0.0420, 0.0085, w * 0.0030)],
               [0.0060, 0.0088, 0.0088, 0.0080, 0.0078, 0.0080], 0.004, 44, flat=(Z, 0.72))
        g.path([(0.0340, 0.0120, w * 0.0175), (0.0430, 0.0260, w * 0.0225), (0.0450, 0.0430, w * 0.0250), (0.0390, 0.0580, w * 0.0245)], [0.0062, 0.0056, 0.0040, 0.0006], 0.0014, 28)                                   # la défense
        for q in range(6):
            x, z = 0.0250 - 0.0088 * q, 0.0165 + 0.0026 * q
            g.path([(x, 0.0300 + 0.0008 * q, w * z), (x + 0.0006, 0.0225, w * (z + 0.0004))], [0.0040, 0.0018], 0.0010, 9)
            g.path([(x - 0.0040, 0.0100, w * (z + 0.0030)), (x - 0.0040, 0.0180, w * (z + 0.0026))], [0.0036, 0.0016], 0.0010, 9)
    for q in (-1, 1):
        g.path([(0.0400, 0.0285, q * 0.0045), (0.0420, 0.0210, q * 0.0045)], [0.0036, 0.0020], 0.0010, 8)
        g.path([(0.0440, 0.0130, q * 0.0045), (0.0450, 0.0200, q * 0.0045)], [0.0032, 0.0016], 0.0010, 8)
    for s, ligne in enumerate(([(0.0020, 0.0990, 0.0060), (-0.0100, 0.0980, 0.0170), (-0.0220, 0.0920, 0.0230), (-0.0360, 0.0880, 0.0330)], [(-0.0040, 0.0960, -0.0090), (-0.0200, 0.0960, -0.0200), (-0.0380, 0.0900, -0.0250)])):    # les fêlures
        g.stroke(ligne, 0.0012, 0.0022, taper=0.4, n=50, wobble=0.0030, seed=5 + s)


RACINE = np.array((-0.0262, 0.0900, 0.0470))                                                                                            # la racine de la corne gauche du colosse


def _poing(f, g):
    """Un poing d'os et de griffes qui sort de terre, refermé sur une pierre : 12 cm de haut, les doigts vers x."""
    g.path([(-0.0120, -0.0060, 0.0140), (-0.0110, 0.0240, 0.0110), (-0.0120, 0.0460, 0.0120)], [0.0150, 0.0118, 0.0140], 0.004, 22, flat=(X, 0.8))       # les deux os de l'avant-bras
    g.path([(-0.0130, -0.0060, -0.0150), (-0.0130, 0.0240, -0.0120), (-0.0130, 0.0460, -0.0110)], [0.0130, 0.0104, 0.0130], 0.004, 22, flat=(X, 0.8))
    for i, z in enumerate((-0.0200, -0.0070, 0.0070, 0.0190)):                                                                           # le poignet, puis le dos de la main
        g.ell((-0.0100, 0.0530, z), (0.0115, 0.0085, 0.0082), 0.0020)
        zz = z * 1.45
        g.path([(-0.0110, 0.0570, z), (-0.0160, 0.0760, zz * 0.95), (-0.0110, 0.0960, zz)], [0.0068, 0.0054, 0.0080], 0.0020, 20)
        h = (0.1020, 0.1070, 0.1060, 0.0990)[i]
        a, b, c, d = np.array((-0.0070, 0.0980, zz)), np.array((0.0160, h + 0.0060, zz * 1.02)), np.array((0.0330, h - 0.0140, zz * 0.98)), np.array((0.0350, h - 0.0350, zz * 0.92))
        for p, q, r0, r1 in ((a, b, 0.0078, 0.0070), (b, c, 0.0070, 0.0062)):                                                             # les phalanges, renflées aux deux bouts
            m = (p + q) / 2
            g.path([p, m, q], [r0, r1 * 0.66, r1], 0.0014, 16)
            g.ell(q, (r1 * 1.12,) * 3, 0.0010)
        g.path([c, d, d + (-0.0070, -0.0140, 0), d + (-0.0190, -0.0230, 0)], [0.0064, 0.0060, 0.0040, 0.0006], 0.0012, 24)                 # la griffe
        anneau_(g, c * 0.45 + d * 0.55, 0.0060, 0.0060, X, Z, 0.0012, 0.0008)
    g.path([(-0.0040, 0.0560, 0.0270), (0.0140, 0.0620, 0.0360), (0.0280, 0.0720, 0.0330)], [0.0080, 0.0056, 0.0070], 0.0020, 18)             # le pouce, par-dessus
    g.path([(0.0280, 0.0720, 0.0330), (0.0370, 0.0790, 0.0220), (0.0400, 0.0800, 0.0080), (0.0380, 0.0770, -0.0040)], [0.0068, 0.0056, 0.0040, 0.0006], 0.0012, 22)


VOLUMES.update({
    'ancien': (_ancien, (-0.046, -0.006, -0.048), (0.040, 0.142, 0.048), 0.00095),
    'ancienne': (_ancienne, (-0.046, -0.014, -0.050), (0.036, 0.142, 0.050), 0.00095),
    'chevalier': (_chevalier, (-0.032, -0.004, -0.040), (0.036, 0.146, 0.040), 0.00080),
    'tete': (_tete, (-0.056, -0.010, -0.056), (0.062, 0.116, 0.056), 0.00105),
    'heaume': (_heaume_vide, (-0.056, -0.006, -0.056), (0.062, 0.118, 0.056), 0.00115),
    'gisant': (_gisant, (-0.122, -0.004, -0.034), (0.114, 0.044, 0.034), 0.00088),
    'colosse': (_colosse, (-0.074, -0.008, -0.064), (0.056, 0.112, 0.064), 0.00105),
    'poing': (_poing, (-0.036, -0.010, -0.044), (0.054, 0.124, 0.050), 0.00095),
})
