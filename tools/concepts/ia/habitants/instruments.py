"""Instruments de musique : vielle à roue, harpe portative, luth. Bâtis à plat, puis posés contre
le musicien.

Repère d'un instrument (mètres) : x le long, du cul de la caisse aux chevilles ; y hors de la table
d'harmonie ; z en travers. Chaque fonction ajoute ses pièces à la pièce du corps qui le porte et
rend sa Place, pour y poser les mains et les courroies."""
import math

import numpy as np

import matieres as Mt
import objets as O
import opus_atours as K
import opus_lib as L
import opus_matieres as M
import opus_peinture as T

F = np.float32


class Place:
    """Où l'instrument est tenu : at, puis les directions de son x et de son y dans le buste."""

    def __init__(self, at, x, y):
        x = L.unit(np.asarray(x, float))
        y = np.asarray(y, float)
        y = L.unit(y - x * (y @ x))
        self.at, self.R = np.asarray(at, float), np.stack([x, y, np.cross(x, y)], 1)

    def __call__(self, *p):
        return self.R @ np.asarray(p, float) + self.at

    def way(self, *d):
        return self.R @ np.asarray(d, float)

    def local(self, t):
        """Les points de peinture, ramenés à plat."""
        other = T.Texels(**t.__dict__)
        other.P = ((t.P - self.at.astype(F)) @ self.R.astype(F)).astype(F)
        other.N = (t.N @ self.R.astype(F)).astype(F)
        return other

    def put(self, h, piece, bag, name, angle=50):
        obs = h.add(piece, bag, name, angle)
        for ob in obs:
            L.place(ob, self.at, matrix=self.R)
        return obs


def case(bag, mat, outline, ribs=12):
    """Caisse bombée, fermée par un dessus plat : outline = [(x, demi-largeur, profondeur)...]."""
    b = np.linspace(0, math.pi, ribs + 1)
    rows = []
    for x, w, d in outline:
        back = np.stack([np.full(len(b), x), -d * np.sin(b) ** 0.85, w * np.cos(b)], 1)
        rows.append(np.concatenate([back, [[x, 0.0, -w * 0.4], [x, 0.0, w * 0.4]]]))
    P = np.array(rows)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, ribs // 2], axis=0), axis=1))])
    bag.grid(mat, P, s, np.linspace(0, 1, P.shape[1] + 1), closed=True, caps=True)


def top(bag, mat, edge, outline, y=0.0034, arch=0.0, lap=0.003, r=0.0030):
    """Table d'harmonie et son filet."""
    c = np.array([-1.0, -0.55, 0.0, 0.55, 1.0])
    P = np.array([np.stack([0 * c + x, y + arch * (1 - c * c) * min(w / 0.08, 1), c * (w + lap)], 1) for x, w, d in outline])
    bag.grid(mat, P, np.array([o[0] for o in outline]), c)
    line = [(x, y - r * 0.6, w + lap) for x, w, d in outline] + [(x, y - r * 0.6, -w - lap) for x, w, d in outline[::-1]]
    K.closed_tube(bag, edge, np.array(line), r, 5, (0, 1, 0))


def box(bag, mat, x0, x1, half, y0, y1, taper=0.0, lid=0.0):
    """Boîte allongée aux arêtes cassées."""
    b = 0.0022
    rows = []
    for x, k in ((x0, 0.0), (x1, taper)):
        w, t = half * (1 - k), y1
        ring = [(y0, w), (t - b, w), (t, w - b), (t, -w + b), (t - b, -w), (y0, -w)]
        rows.append([(x, y, z) for y, z in ring])
    bag.grid(mat, np.array(rows), np.array([x0, x1]), np.linspace(0, 1, 7) * (half * 4 + (y1 - y0) * 2), closed=True, caps=True)


def pegs(bag, mat, at, count, step, way, out, long=0.026, r=0.0042):
    """Chevilles : tige et tête plate, le long de way, tournées vers out (de part et d'autre si +-)."""
    for k in range(count):
        p = np.asarray(at, float) + np.asarray(way, float) * step * k
        o = np.asarray(out, float) * (1 if k % 2 else -1)
        O.lathe(bag, mat, p, o, [(r * 0.8, 0.0), (r * 0.7, long * 0.45), (r * 1.7, long * 0.62), (r * 1.9, long * 0.85), (r * 0.8, long)], 6, wobble=lambda t, j: 1 - 0.45 * np.abs(np.sin(t)) * (j >= 2))


def strings(bag, mat, pairs, r=0.0010):
    for a, b in pairs:
        L.tube(bag, mat, [a, b], r, 3, caps=False)


# --- Vielle à roue ---------------------------------------------------------------------

def vielle(h, place, piece='torse', wood=((78, 48, 28), (142, 92, 52)), pale=((150, 112, 68), (206, 168, 112)), seed=1):
    """Vielle à roue : caisse de luth, roue couverte, clavier à sautereaux, manivelle à main droite."""
    out = [(-0.205, 0.016, 0.012), (-0.198, 0.050, 0.036), (-0.178, 0.074, 0.056), (-0.140, 0.096, 0.076), (-0.085, 0.110, 0.088), (-0.025, 0.110, 0.090), (0.040, 0.098, 0.082), (0.100, 0.078, 0.066), (0.150, 0.056, 0.048), (0.180, 0.036, 0.034), (0.190, 0.022, 0.022)]
    bag = L.Kitbag()
    case(bag, 'bois_caisse', out)
    top(bag, 'bois_table', 'bois_filet', out, arch=0.004)
    box(bag, 'bois_clavier', -0.020, 0.176, 0.027, 0.002, 0.044)                     # boîte à clavier et son couvercle
    box(bag, 'bois_couvercle', -0.026, 0.182, 0.031, 0.044, 0.051)
    for k in range(11):                                                              # touches, poussées par dessous
        O.lathe(bag, 'os_touche', (-0.006 + 0.0162 * k, 0.018 + 0.010 * (k % 2), 0.026), (0, 0, 1), [(0.0052, 0.0), (0.0054, 0.010 - 0.003 * (k % 2)), (0.0032, 0.0135 - 0.003 * (k % 2))], 4)
    a = np.linspace(-0.12, math.pi + 0.12, 13)                                       # couvre-roue
    band = [[(x, 0.004 + r * math.sin(b), r * math.cos(b)) for x, r in ((-0.081, 0.050), (-0.051, 0.050), (-0.051, 0.046), (-0.081, 0.046))] for b in a]
    bag.grid('bois_couvercle', np.array(band), a * 0.05, np.linspace(0, 0.07, 5), closed=True, caps=True)
    O.lathe(bag, 'bois_roue', (-0.0735, 0.0, 0), (1, 0, 0), [(0.004, 0.0), (0.042, 0.0), (0.043, 0.002), (0.043, 0.013), (0.042, 0.015), (0.004, 0.015)], 22)
    box(bag, 'bois_clavier', -0.176, -0.118, 0.018, 0.002, 0.017, 0.25)              # cordier
    strings(bag, 'boyau', [((-0.122, 0.0165, z), (-0.066, 0.0445, z)) for z in (-0.010, -0.0035, 0.0035, 0.010)] + [((-0.066, 0.0445, z), (-0.024, 0.036, z)) for z in (-0.010, -0.0035, 0.0035, 0.010)], 0.0012)
    strings(bag, 'boyau', [((-0.120, 0.012, s * 0.016), (0.186, 0.010, s * 0.030)) for s in (-1, 1)], 0.0012)
    # chevillier et tête d'oiseau
    neck = [(0.172, 0.030, 0.022), (0.205, 0.028, 0.020), (0.255, 0.020, 0.018), (0.275, 0.016, 0.016)]
    bag.grid('bois_caisse', np.array([[(x, 0.020 + b * math.sin(q), w * 0.86 * math.cos(q)) for q in np.arange(8) / 8 * math.tau] for x, w, b in neck]), np.array([n[0] for n in neck]), np.linspace(0, 0.13, 9), closed=True, caps=True)
    pegs(bag, 'bois_filet', (0.200, 0.022, 0.0), 6, 0.0105, (1, 0, 0), (0, 0, 1), 0.052, 0.0046)
    head = L.Field(L.ticks(0.235, 0.385, 0.0024), L.ticks(-0.02, 0.085, 0.0024), L.ticks(-0.032, 0.032, 0.0024))
    head.path([(0.245, 0.018, 0), (0.275, 0.026, 0), (0.296, 0.044, 0)], [0.016, 0.0145, 0.0165], 0.006, 14)
    head.ell((0.304, 0.050, 0), (0.0205, 0.0185, 0.0165), 0.006)
    head.path([(0.314, 0.050, 0), (0.338, 0.044, 0), (0.366, 0.028, 0)], [0.0120, 0.0075, 0.0022], 0.004, 14, flat=((0, 0, 1), 0.75))
    head.stroke([(0.318, 0.046, 0.0095), (0.340, 0.040, 0.0055), (0.360, 0.030, 0.002)], 0.0022, 0.0014, 0.0003, 0.5, both=False)
    head.stroke([(0.318, 0.046, -0.0095), (0.340, 0.040, -0.0055), (0.360, 0.030, -0.002)], 0.0022, 0.0014, 0.0003, 0.5, both=False)
    for s in (-1, 1):
        head.ell((0.310, 0.055, s * 0.0135), (0.0052, 0.0052, 0.0040), 0.0014)
        for j in range(3):
            head.stroke([(0.292 - 0.012 * j, 0.056 - 0.012 * j, s * 0.010), (0.284 - 0.012 * j, 0.040 - 0.008 * j, s * 0.0165), (0.290 - 0.012 * j, 0.026 - 0.006 * j, s * 0.012)], 0.0038, 0.0018, 0.0010, 0.6)
    ob = head.object('tete_oiseau', 'bois_oiseau', 520)
    L.place(ob, place.at, matrix=place.R)
    h.pieces[piece].append(ob)
    # manivelle : une pièce à part, tenue par la main droite, pour qu'elle tourne avec elle quand il joue
    c = 0.052
    knob, axis = np.array([-0.268, c, 0.026]), np.array([-0.268, 0.0, 0.0])
    y, z = np.array([-1.0, 0, 0]), L.unit(knob - axis)                              # dans la main : -z vers l'axe de la roue, y vers le dehors
    held = lambda q: (np.asarray(q, float) - knob) @ np.stack([np.cross(y, z), y, z], 1)
    crank = L.Kitbag()
    L.tube(crank, 'metal_manivelle', [held(q) for q in ((-0.200, 0.0, 0), (-0.226, 0.0, 0), (-0.231, 0.004, 0.002), (-0.234, c * 0.45, 0.012), (-0.236, c * 0.86, 0.022), (-0.241, c, 0.026), (-0.252, c, 0.026))], 0.0036, 6)
    O.lathe(crank, 'os_touche', held((-0.250, c, 0.026)), (0, 1, 0), [(0.004, 0.0), (0.0115, 0.004), (0.0135, 0.014), (0.0120, 0.026), (0.0060, 0.032), (0.001, 0.033)], 10)
    h.add('objet', crank, 'manivelle', 45)
    place.put(h, piece, bag, 'vielle', 45)
    place.crank_way, place.crank_up = place.way(*-z), place.way(*y)
    place.crank = place(-0.268, c, 0.026)
    place.keys = place(0.070, 0.014, 0.046)
    low, high = wood

    def back(t):
        q = place.local(t)
        k = np.floor((np.arctan2(-q.P[:, 1], q.P[:, 2]) / math.pi) * 12)
        c_, h_ = M.timber(q, low, high, seed, axis=0, rings=95, crack=0.3)
        c_ = L.mix(c_, np.asarray(pale[1], F) * 0.92, ((k % 2) > 0) * (q.P[:, 1] < -0.001) * 0.55)
        e = np.abs(((np.arctan2(-q.P[:, 1], q.P[:, 2]) / math.pi) * 12) % 1 - 0.5) * 2
        return c_ * (1 - 0.35 * L.step(0.90, 0.98, e) * (q.P[:, 1] < -0.001))[:, None], h_

    def board(t):
        q = place.local(t)
        c_, h_ = M.timber(q, *pale, seed + 3, axis=0, rings=170, crack=0.15)
        x, z = q.P[:, 0], q.P[:, 2]
        for x0, z0, r in ((0.060, 0.062, 0.017), (0.060, -0.062, 0.017)):             # ouïes rondes
            d = np.hypot(x - x0, z - z0)
            star = 0.5 + 0.5 * np.cos(np.arctan2(z - z0, x - x0) * 6)
            hole = L.step(r * 0.86, r * 0.78, d) * L.step(0.30 + 0.45 * d / r, 0.42 + 0.45 * d / r, 1 - star * L.step(0.1, 0.9, d / r))
            c_ = L.mix(c_, (30, 20, 14), hole * 0.92)
            c_ = L.mix(c_, (62, 36, 22), np.exp(-(((d - r) / 0.0016) ** 2)) * 0.9)
        rub = L.step(0.2, 0.6, Mt.noise(t, 22, 3, seed + 4)) * 0.3
        return L.mix(c_, np.asarray(pale[0], F) * 0.75, rub), h_
    h.recipes['bois_caisse'] = back
    h.recipes['bois_table'] = board
    h.recipes['bois_clavier'] = lambda t: M.timber(place.local(t), low, high, seed + 5, axis=0, rings=120, crack=0.3)

    def lid(t):
        q = place.local(t)
        c_, h_ = M.timber(q, np.asarray(low, F) * 0.8, np.asarray(high, F) * 0.85, seed + 6, axis=0, rings=120, crack=0.2)
        d = Mt.MOTIFS['noeuds']((q.P[:, 0] / 0.030) % 1 - 0.5, q.P[:, 2] / 0.050) * (np.abs(q.P[:, 2]) < 0.026) + (np.abs(q.P[:, 2]) >= 0.026)
        ink = L.step(0.09, 0.05, d) * (q.P[:, 1] > 0.046)
        return L.mix(c_, (206, 176, 120), ink * 0.85), h_ + 0.0004 * ink
    h.recipes['bois_couvercle'] = lid
    h.recipes['bois_filet'] = lambda t: ((lambda a: (np.where((a > 0.5)[:, None], np.array((196, 168, 120), F), np.array((44, 28, 20), F)), np.zeros(len(t), F)))((t.S / 0.011) % 1))
    h.recipes['bois_roue'] = lambda t: M.timber(place.local(t), (120, 82, 48), (176, 130, 84), seed + 7, axis=2, rings=120, crack=0.2)
    h.recipes['bois_oiseau'] = lambda t: (lambda q, e: (L.mix(M.timber(q, low, high, seed + 8, axis=0, rings=90, crack=0.4)[0], (20, 14, 12), e), M.timber(q, low, high, seed + 8, axis=0, rings=90, crack=0.4)[1]))(place.local(t), L.step(0.0042, 0.0030, np.hypot(place.local(t).P[:, 0] - 0.310, place.local(t).P[:, 1] - 0.055)) * (np.abs(place.local(t).P[:, 2]) > 0.013))
    h.recipes['os_touche'] = lambda t: M.ivory(t, (150, 128, 92), (222, 206, 170), 3)
    h.recipes['metal_manivelle'] = lambda t: M.iron(t, (70, 66, 62), (150, 142, 132), rust=(94, 60, 40), amount=0.35, seed=4)
    h.recipes['boyau'] = lambda t: (np.tile(np.array((206, 188, 146), F), (len(t), 1)), np.zeros(len(t), F))
    h.dense.update({'bois_table': 1.5, 'bois_couvercle': 1.6, 'bois_caisse': 1.2, 'bois_oiseau': 1.5, 'os_touche': 1.2, 'bois_filet': 1.4, 'boyau': 0.5})
    return place


# --- Luth ------------------------------------------------------------------------------

def luth(h, place, piece='torse', wood=((70, 38, 24), (132, 78, 44)), pale=((168, 126, 74), (222, 184, 126)), ribs=11, seed=1, size=1.0, rose='etoiles'):
    """Luth : caisse en côtes alternées, rosace, manche à frettes, chevillier renversé."""
    k = size
    out = [(x * k, w * k, d * k) for x, w, d in ((-0.200, 0.020, 0.012), (-0.194, 0.058, 0.040), (-0.175, 0.090, 0.066), (-0.135, 0.120, 0.092), (-0.080, 0.134, 0.106), (-0.020, 0.130, 0.106), (0.045, 0.108, 0.092), (0.100, 0.080, 0.070), (0.145, 0.052, 0.048), (0.175, 0.031, 0.030))]
    bag = L.Kitbag()
    case(bag, 'bois_cotes', out, ribs)
    top(bag, 'bois_table', 'bois_filet', out)
    x0, x1 = 0.140 * k, 0.375 * k                                                    # manche
    rows, cols = [], []
    for x, w in ((x0, 0.030), (0.180 * k, 0.027), (x1, 0.022)):
        q = np.linspace(0, math.pi, 7)
        rows.append([(x, 0.0065, w * k)] + [(x, -0.022 * k * math.sin(b), w * k * math.cos(b)) for b in q] + [(x, 0.0065, -w * k)])
    bag.grid('bois_manche', np.array(rows), np.array([x0, 0.18 * k, x1]), np.linspace(0, 0.14, 10), closed=True, caps=True)
    box(bag, 'bois_touche', x0 - 0.010, x1, 0.026 * k, 0.0060, 0.0100, 0.16)
    for j in range(7):
        x = x1 - (x1 - x0) * (1 - 0.5 ** ((j + 1) / 6.5)) * 1.35
        w = np.interp(x, [x0, x1], [0.029, 0.0225]) * k
        L.tube(bag, 'boyau', [(x, 0.0104, -w), (x, 0.0116, 0), (x, 0.0104, w)], 0.0011, 4)
    # chevillier, renversé vers l'arrière
    d = L.unit([0.42, -0.91, 0.0])
    n = np.array([0.91, 0.42, 0.0])
    P = []
    for s, w, b in ((0.0, 0.022, 0.012), (0.05, 0.021, 0.011), (0.105, 0.018, 0.010), (0.125, 0.015, 0.008)):
        c = np.array([x1, 0.004, 0.0]) + d * s * k
        P.append([c + n * b * k + np.array([0, 0, w * k]), c + n * b * k - np.array([0, 0, w * k]), c - n * b * k - np.array([0, 0, w * k]), c - n * b * k + np.array([0, 0, w * k])])
    bag.grid('bois_manche', np.array(P), np.array([0, 0.05, 0.105, 0.125]), np.linspace(0, 0.09, 5), closed=True, caps=True)
    pegs(bag, 'bois_touche', np.array([x1, 0.004, 0.0]) + d * 0.016 * k, 8, 0.0122 * k, d, (0, 0, 1), 0.054 * k, 0.0046)
    L.tube(bag, 'os_sillet', [(x1, 0.0115, -0.020 * k), (x1, 0.0115, 0.020 * k)], 0.0022, 5)
    b0 = -0.128 * k                                                                  # chevalet
    box(bag, 'bois_touche', b0 - 0.007, b0 + 0.007, 0.046 * k, 0.0034, 0.0125, 0.0)
    strings(bag, 'boyau', [((b0, 0.0120, z * 1.75 * k), (x1, 0.0135, z * k)) for z in np.linspace(-0.0165, 0.0165, 8)], 0.0011)
    strings(bag, 'boyau', [((x1, 0.0130, z * k), tuple(np.array([x1, 0.004, z * 0.8 * k]) + d * (0.02 + 0.012 * j) * k + n * 0.0125 * k)) for j, z in enumerate(np.linspace(-0.0165, 0.0165, 8))], 0.0010)
    place.put(h, piece, bag, 'luth', 45)
    place.rose = place(0.015 * k, 0.030, 0.0)
    place.neck = place(0.285 * k, -0.010, 0.0)
    low, high = wood

    def back(t):
        q = place.local(t)
        a = np.arctan2(-q.P[:, 1], q.P[:, 2]) / math.pi * ribs
        c, hh = M.timber(q, low, high, seed, axis=0, rings=95, crack=0.2)
        c = L.mix(c, np.asarray(pale[0], F), ((np.floor(a) % 2) > 0) * 0.75)
        e = np.abs(a % 1 - 0.5) * 2
        return L.mix(c, (30, 18, 14), L.step(0.90, 0.97, e) * 0.8), hh

    def board(t):
        q = place.local(t)
        c, hh = M.timber(q, *pale, seed + 3, axis=0, rings=170, crack=0.1)
        x, z = q.P[:, 0] - 0.015 * k, q.P[:, 2]
        d_, a = np.hypot(x, z), np.arctan2(z, x)
        r = 0.040 * k
        lace = np.abs(np.sin(a * 6)) * 0.5 + 0.5 * np.abs(np.sin(d_ / r * math.pi * 2.0 + 0.6 * np.sin(a * 12)))
        c = L.mix(c, (34, 22, 16), L.step(r, r * 0.96, d_) * L.step(0.62, 0.50, lace) * 0.92)
        for q_, w in ((1.06, 0.0016), (1.20, 0.0010)):
            c = L.mix(c, (74, 40, 24), np.exp(-(((d_ - r * q_) / w) ** 2)) * 0.9)
        rub = np.exp(-(((x - 0.055 * k) / 0.05) ** 2 + ((z + 0.055 * k) / 0.028) ** 2)) * (0.4 + 0.4 * Mt.noise(t, 30, 3, seed + 4))
        return L.mix(c, np.asarray(pale[0], F) * 0.72, np.clip(rub, 0, 1)), hh
    h.recipes['bois_cotes'] = back
    h.recipes['bois_table'] = board
    h.recipes['bois_manche'] = lambda t: M.timber(place.local(t), low, high, seed + 5, axis=0, rings=110, crack=0.2)
    h.recipes['bois_touche'] = lambda t: M.timber(place.local(t), (34, 24, 20), (72, 52, 40), seed + 6, axis=0, rings=120, crack=0.2)
    h.recipes['bois_filet'] = lambda t: ((lambda a: (np.where((a > 0.5)[:, None], np.array((206, 178, 130), F), np.array((44, 26, 18), F)), np.zeros(len(t), F)))((t.S / 0.010) % 1))
    h.recipes['os_sillet'] = lambda t: M.ivory(t, (160, 138, 100), (226, 212, 178), 3)
    h.recipes['boyau'] = lambda t: (np.tile(np.array((214, 196, 154), F), (len(t), 1)), np.zeros(len(t), F))
    h.dense.update({'bois_table': 1.6, 'bois_cotes': 1.2, 'bois_filet': 1.4, 'boyau': 0.5, 'bois_touche': 1.0})
    return place


# --- Harpe portative -------------------------------------------------------------------

def harpe(h, place, piece='torse', wood=((86, 52, 32), (150, 98, 58)), pale=((160, 120, 74), (212, 176, 120)), count=17, seed=1, size=1.0):
    """Petite harpe : ici x s'éloigne du joueur, y monte, z est en travers des cordes."""
    k = size
    base, crown = np.array([0.045, 0.0, 0.0]) * k, np.array([-0.075, 0.50, 0.0]) * k
    axis = L.unit(crown - base)
    front = np.array([axis[1], -axis[0], 0.0])                                       # vers les cordes
    long_ = float(np.linalg.norm(crown - base))
    bag = L.Kitbag()
    rows = []
    for s, w, d in ((-0.03, 0.046, 0.040), (0.0, 0.058, 0.060), (0.30, 0.050, 0.054), (0.65, 0.037, 0.042), (0.95, 0.026, 0.030), (1.03, 0.020, 0.022)):
        c = base + axis * s * long_
        ring = [c + front * 0.004 + np.array([0, 0, w * k]), c + front * 0.004 + np.array([0, 0, 0]), c + front * 0.004 - np.array([0, 0, w * k])]
        ring += [c - front * d * k * math.sin(b) - np.array([0, 0, w * k * math.cos(b)]) for b in np.linspace(0.12, math.pi - 0.12, 7)]
        rows.append(ring)
    bag.grid('bois_caisse', np.array(rows), np.array([-0.03, 0, 0.3, 0.65, 0.95, 1.03]) * long_, np.linspace(0, 1, 11), closed=True, caps=True)
    # console et colonne, d'un seul volume sculpté
    f = L.Field(L.ticks(-0.12 * k, 0.36 * k, 0.0032), L.ticks(-0.06 * k, 0.60 * k, 0.0032), L.ticks(-0.034 * k, 0.034 * k, 0.0032))
    neck = np.array([(-0.075, 0.500, 0), (-0.030, 0.515, 0), (0.040, 0.485, 0), (0.120, 0.450, 0), (0.200, 0.462, 0), (0.262, 0.505, 0)]) * k
    f.path(neck, np.array([0.017, 0.019, 0.018, 0.017, 0.019, 0.021]) * k, 0.004, 40, flat=((0, 0, 1), 0.66))
    pillar = np.array([(0.262, 0.505, 0), (0.285, 0.40, 0), (0.268, 0.26, 0), (0.205, 0.12, 0), (0.115, 0.02, 0), (0.050, -0.012, 0)]) * k
    f.path(pillar, np.array([0.020, 0.0165, 0.0155, 0.0165, 0.0185, 0.022]) * k, 0.006, 44)
    a = np.linspace(0, 1, 30)                                                        # volute au sommet
    spin = 0.4 + a * 7.2
    r = 0.040 * (1 - 0.82 * a)
    c = np.array([0.285, 0.548, 0]) * k
    f.path([c + k * np.array([-q * math.cos(b), -q * math.sin(b), 0]) for q, b in zip(r, spin)], np.interp(a, [0, 1], [0.016, 0.0065]) * k, 0.002, 60, flat=((0, 0, 1), 0.90))
    line = L.spline(pillar, 60)
    s = np.linspace(0, 1, 60)

    def carve(P, N):                                                                 # torsade de la colonne
        from scipy.spatial import cKDTree
        d_, i = cKDTree(line).query(P)
        ang = np.arctan2(P[:, 2], (P - line[i])[:, 0] + 1e-6)
        on = L.step(0.16, 0.24, s[i]) * L.step(0.84, 0.76, s[i]) * L.step(0.03, 0.022, d_)
        return (0.0026 * k * on * (np.abs(((s[i] * 9 + ang / math.tau) % 1) - 0.5) * 2 - 0.5)).astype(F)
    f.push(carve)
    ob = f.object('cadre', 'bois_cadre', 1500)
    L.place(ob, place.at, matrix=place.R)
    h.pieces[piece].append(ob)
    curve = L.spline(neck, 80)
    pairs = []
    for j in range(count):
        t = j / (count - 1)
        a_ = base + axis * long_ * (0.055 + 0.86 * t) + front * 0.0045
        b_ = curve[int(np.clip((1 - t) * 0.90 + 0.05, 0, 1) * 79)] + np.array([0, -0.010 * k, 0.0125 * k])
        pairs.append((a_, b_))
        O.lathe(bag, 'metal_cheville', b_ + np.array([0, 0.010 * k, -0.026 * k]), (0, 0, 1), [(0.0028, 0.0), (0.0028, 0.030 * k), (0.0008, 0.031 * k)], 5)
        K.dome(bag, 'metal_cheville', a_, front, 0.0032, 0.5, 5, 1)
    strings(bag, 'boyau', pairs, 0.0010)
    for j in (0, 3, 7, 10, 14):                                                      # cordes repères, teintes
        a_, b_ = pairs[j]
        L.tube(bag, 'boyau_rouge', [a_ + (b_ - a_) * 0.02, b_ - (b_ - a_) * 0.02], 0.0013, 3, caps=False)
    place.put(h, piece, bag, 'harpe', 45)
    place.pairs = pairs
    low, high = wood

    def body(t):
        q = place.local(t)
        c_, h_ = M.timber(q, low, high, seed, axis=1, rings=95, crack=0.25)
        u = (q.P - base.astype(F)) @ axis.astype(F)
        z = q.P[:, 2]
        face = (q.N @ front.astype(F)) > 0.6
        pc, ph = M.timber(q, *pale, seed + 2, axis=1, rings=160, crack=0.1)
        c_ = L.mix(c_, pc, face * 1.0)
        for v in (0.24, 0.46, 0.66):                                                 # ouïes
            w = 0.050 - 0.030 * v
            for sgn in (-1, 1):
                d_ = np.hypot((u - v * long_) / 1.6, z - sgn * w * 0.55 * k)
                c_ = L.mix(c_, (28, 18, 14), L.step(0.0072 * k, 0.0060 * k, d_) * face * 0.92)
                c_ = L.mix(c_, (84, 48, 28), np.exp(-(((d_ - 0.0088 * k) / 0.0010) ** 2)) * face * 0.8)
        c_ = L.mix(c_, (96, 56, 32), np.exp(-((np.abs(z) - 0.004) / 0.0012) ** 2) * face * 0.7)
        return c_, h_
    h.recipes['bois_caisse'] = body

    def frame(t):
        q = place.local(t)
        c_, h_ = M.timber(q, low, high, seed + 4, axis=1, rings=95, crack=0.25)
        d_ = np.linalg.norm(q.P[:, None, :2] - np.array(neck[:, :2], F)[None], axis=2).min(1)
        knot = Mt.MOTIFS['noeuds']((q.P[:, 0] / (0.034 * k)) % 1 - 0.5, (q.P[:, 1] - np.interp(q.P[:, 0], neck[:, 0], neck[:, 1]).astype(F)) / (0.032 * k))
        on = L.step(0.10, 0.05, knot) * (np.abs(q.N[:, 2]) > 0.6) * (q.P[:, 1] > 0.42 * k) * (q.P[:, 0] < 0.235 * k)
        return L.mix(c_, (214, 178, 112), on * 0.75), h_ + 0.0004 * on
    h.recipes['bois_cadre'] = frame
    h.recipes['metal_cheville'] = lambda t: Mt.metal(t, (110, 84, 48), (206, 168, 104), 4)
    h.recipes['boyau'] = lambda t: (np.tile(np.array((222, 208, 170), F), (len(t), 1)), np.zeros(len(t), F))
    h.recipes['boyau_rouge'] = lambda t: (np.tile(np.array((150, 52, 40), F), (len(t), 1)), np.zeros(len(t), F))
    h.dense.update({'bois_caisse': 1.3, 'bois_cadre': 1.4, 'boyau': 0.4, 'boyau_rouge': 0.4, 'metal_cheville': 0.8})
    return place
