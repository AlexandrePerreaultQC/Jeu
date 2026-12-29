"""Ornements tracés à plat, en mètres : entrelacs qui passent dessus et dessous, filets, rosaces, gravures de
marin. Une recette de peinture relit le tracé où elle veut (Dessin.read) pour le graver, l'incruster ou le peindre.
Tout est tracé par code : aucun motif n'est copié."""
import math

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, map_coordinates

F = np.float32


def smooth(P, times=2, closed=True):
    """Coins adoucis (Chaikin)."""
    P = np.asarray(P, float)
    for _ in range(times):
        Q = np.roll(P, -1, 0) if closed else P[1:]
        A = P if closed else P[:-1]
        R = np.empty((len(A) * 2, P.shape[1]))
        R[0::2], R[1::2] = A * 0.75 + Q * 0.25, A * 0.25 + Q * 0.75
        P = R if closed else np.vstack([P[:1], R, P[-1:]])
    return P


def even(P, gap, closed=True):
    """La même ligne, un point tous les gap mètres."""
    P = np.asarray(P, float)
    if closed:
        P = np.vstack([P, P[:1]])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    n = max(int(round(s[-1] / gap)), 8)
    t = np.linspace(0, s[-1], n, endpoint=not closed)
    return np.stack([np.interp(t, s, P[:, k]) for k in range(P.shape[1])], 1)


def arc(cx, cy, r, a0, a1, n=24):
    """Arc de cercle, angles en degrés (0 : vers +x, 90 : vers +y)."""
    a = np.radians(np.linspace(a0, a1, n))
    return np.stack([cx + r * np.cos(a), cy + r * np.sin(a)], 1)


def curve(points, n=60, closed=False):
    """Courbe lisse (Catmull-Rom) par les points."""
    P = np.asarray(points, float)
    if closed:
        P = np.vstack([P[-1:], P, P[:2]])
    else:
        P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    m = len(P) - 3
    out = []
    for i in range(m):
        t = np.linspace(0, 1, max(n // m, 4), endpoint=False)[:, None]
        a, b, c, d = P[i:i + 4]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    if not closed:
        out.append(P[-2:-1])
    return np.vstack(out)


def plait(wide, high, m, n, times=3):
    """Tresse rectangulaire : des brins qui rebondissent sur les bords d'une grille m par n. Rend des lignes
    fermées, centrées en 0, dans wide par high (m)."""
    seen, out = set(), []
    for start in range(1, 2 * m, 2):
        if start in seen:
            continue
        x, y, dx, dy, line = start, 0, 1, 1, []
        while not line or (x, y, dx) != (start, 0, 1):
            if y == 0:
                seen.add(x)
            line.append((x, y))
            x, y = x + dx, y + dy
            dx = -dx if x in (0, 2 * m) else dx
            dy = -dy if y in (0, 2 * n) else dy
        P = np.array(line, float) / [2 * m, 2 * n] - 0.5
        out.append(smooth(P * [wide, high], times))
    return out


def weave(curves, gap=0.0004):
    """Lignes fermées qui passent tour à tour dessus et dessous. Rend les lignes (points réguliers) et leurs
    passages du dessus : (ligne, abscisse, ligne du dessous, abscisse, sinus de l'angle)."""
    rnd = np.random.default_rng(5)                          # un rien de hasard : jamais deux points confondus
    lines = [even(c, gap) for c in curves]
    lines = [P + rnd.normal(0, gap * 0.002, P.shape) for P in lines]
    passes = []                                            # (ligne, abscisse, croisement, côté)
    crossings = 0
    for a in range(len(lines)):
        for b in range(a, len(lines)):
            P, Q = lines[a], lines[b]
            p2, q2 = np.roll(P, -1, 0), np.roll(Q, -1, 0)
            d, e = p2 - P, q2 - Q
            for i0 in range(0, len(P), 256):
                i = np.arange(i0, min(i0 + 256, len(P)))
                w = Q[None] - P[i][:, None]
                den = d[i][:, None, 0] * e[None, :, 1] - d[i][:, None, 1] * e[None, :, 0]
                den = np.where(np.abs(den) < 1e-14, 1e-14, den)
                t = (w[..., 0] * e[None, :, 1] - w[..., 1] * e[None, :, 0]) / den
                u = (w[..., 0] * d[i][:, None, 1] - w[..., 1] * d[i][:, None, 0]) / den
                hit = (t >= 0) & (t < 1) & (u >= 0) & (u < 1)
                for r, j in zip(*np.nonzero(hit)):
                    k = i[r]
                    if a == b and (j <= k + 2 or (k == 0 and j >= len(P) - 3) or j - k > len(P) - 3):
                        continue
                    passes.append((a, k + float(t[r, j]), crossings, 0))
                    passes.append((b, j + float(u[r, j]), crossings, 1))
                    crossings += 1
    # chaque brin alterne ; chaque croisement a un dessus et un dessous
    links = {}
    along = {}
    for q, (l, s, c, side) in enumerate(passes):
        along.setdefault(l, []).append((s, q))
    for l in along:
        along[l].sort()
        order = [q for _, q in along[l]]
        for x, y in zip(order, order[1:] + order[:1]):
            if x != y and len(order) % 2 == 0:
                links.setdefault(x, []).append(y)
                links.setdefault(y, []).append(x)
    twin = {}
    for q, (l, s, c, side) in enumerate(passes):
        twin.setdefault(c, []).append(q)
    for x, y in twin.values():
        links.setdefault(x, []).append(y)
        links.setdefault(y, []).append(x)
    up = {}
    for q in range(len(passes)):
        if q in up:
            continue
        up[q] = 1
        todo = [q]
        while todo:
            x = todo.pop()
            for y in links.get(x, ()):
                if y not in up:
                    up[y] = -up[x]
                    todo.append(y)
    overs = []
    for q, (l, s, c, side) in enumerate(passes):
        if up[q] > 0:
            m, r = passes[[x for x in twin[c] if x != q][0]][:2]
            d = lines[l][(int(s) + 1) % len(lines[l])] - lines[l][int(s) % len(lines[l])]
            e = lines[m][(int(r) + 1) % len(lines[m])] - lines[m][int(r) % len(lines[m])]
            sine = abs(d[0] * e[1] - d[1] * e[0]) / max(np.hypot(*d) * np.hypot(*e), 1e-12)
            overs.append((l, s, m, r, max(float(sine), 0.35)))
    return lines, overs


class Dessin:
    """Une feuille de wide par high mètres, coin bas gauche en (x0, y0) ; 1 où c'est gravé."""

    def __init__(self, wide, high, x0=None, y0=None, step=0.00022):
        self.step = step
        self.x0, self.y0 = -wide / 2 if x0 is None else x0, -high / 2 if y0 is None else y0
        self.size = (max(int(math.ceil(wide / step)), 4), max(int(math.ceil(high / step)), 4))
        self.img = Image.new('L', self.size, 0)
        self.pen = ImageDraw.Draw(self.img)
        self._read = None

    def _px(self, P):
        P = np.atleast_2d(np.asarray(P, float))
        return np.stack([(P[:, 0] - self.x0) / self.step, self.size[1] - (P[:, 1] - self.y0) / self.step], 1)

    def stroke(self, P, width, value=1.0, closed=False):
        """Trait de largeur donnée (un nombre, ou une largeur par point)."""
        Q = self._px(P)
        if closed:
            Q = np.vstack([Q, Q[:1]])
        v = int(round(255 * value))
        w = np.asarray(width, float)
        w = (np.full(len(P), float(w)) if w.ndim == 0 else np.interp(np.linspace(0, 1, len(P)), np.linspace(0, 1, len(w)), w)) / self.step
        if closed:
            w = np.append(w, w[0])
        for a, b, ra, rb in zip(Q[:-1], Q[1:], w[:-1], w[1:]):
            d = b - a
            ln = float(np.hypot(*d))
            if ln > 1e-6:
                nx = np.array([-d[1], d[0]]) / ln
                self.pen.polygon([tuple(a + nx * ra / 2), tuple(b + nx * rb / 2), tuple(b - nx * rb / 2), tuple(a - nx * ra / 2)], fill=v)
            r = ra / 2
            if r >= 0.8:
                self.pen.ellipse((a[0] - r, a[1] - r, a[0] + r, a[1] + r), fill=v)
        r = w[-1] / 2
        if r >= 0.8:
            self.pen.ellipse((Q[-1][0] - r, Q[-1][1] - r, Q[-1][0] + r, Q[-1][1] + r), fill=v)
        self._read = None
        return self

    def strip(self, P, width, value=1.0):
        """Un court ruban d'un seul tenant, coupé net aux deux bouts."""
        Q = self._px(P)
        w = np.broadcast_to(np.asarray(width, float), (len(P),)) / self.step / 2
        d = np.gradient(Q, axis=0)
        nx = np.stack([-d[:, 1], d[:, 0]], 1) / np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-9)[:, None]
        side = np.concatenate([Q + nx * w[:, None], (Q - nx * w[:, None])[::-1]])
        self.pen.polygon([tuple(q) for q in side], fill=int(round(255 * value)))
        self._read = None
        return self

    def area(self, P, value=1.0):
        self.pen.polygon([tuple(q) for q in self._px(P)], fill=int(round(255 * value)))
        self._read = None
        return self

    def disk(self, x, y, r, value=1.0):
        a, b = self._px((x, y))[0]
        r = r / self.step
        self.pen.ellipse((a - r, b - r, a + r, b + r), fill=int(round(255 * value)))
        self._read = None
        return self

    def ring(self, x, y, r, width, value=1.0):
        return self.stroke(arc(x, y, r, 0, 360, 72)[:-1], width, value, True)

    def knot(self, curves, width, gap=0.0, outline=0.0, value=1.0, vein=0.0):
        """Entrelacs : chaque brin, large de width (un nombre, ou une fonction de 0 à 1 par brin), s'efface sur
        gap mètres de part et d'autre de celui qui passe dessus. outline : seulement ses deux bords, de cette
        épaisseur. vein : un filet au milieu."""
        lines, overs = weave(curves)
        W = [np.array(width(np.arange(len(P)) / len(P)) if callable(width) else np.full(len(P), width), float) for P in lines]

        for P, w in zip(lines, W):
            self.stroke(P, w, value, True)
        if outline:
            for P, w in zip(lines, W):
                self.stroke(P, w - 2 * outline, 0.0, True)
        if vein:
            for P in lines:
                self.stroke(P, vein, value, True)
        for l, s, m, r, sine in overs:
            P, w = lines[l], W[l]
            pace = float(np.linalg.norm(P[1] - P[0]))
            reach = (W[m][int(r) % len(W[m])] * 0.5 + gap) / sine + w[int(s) % len(w)] * 0.5 * math.sqrt(max(1 - sine * sine, 0)) / sine
            k = int(math.ceil(reach / pace))
            i = np.arange(int(s) - k, int(s) + k + 2) % len(P)
            self.strip(P[i], w[i] + 2 * gap, 0.0)
            j = np.arange(int(s) - k - 2, int(s) + k + 4) % len(P)
            self.strip(P[j], w[j], value)
            if outline:
                self.strip(P[j], np.maximum(w[j] - 2 * outline, 0), 0.0)
            if vein:
                self.strip(P[j], vein, value)
        self._read = None
        return self

    def add(self, other, x=0.0, y=0.0):
        """Pose un autre dessin par-dessus (son origine en x, y)."""
        a, b = self._px((other.x0 + x, other.y0 + y))[0]
        big = Image.new('L', self.size, 0)
        big.paste(other.img, (int(round(a)), int(round(b)) - other.size[1]))
        self.img = Image.fromarray(np.maximum(np.asarray(self.img), np.asarray(big)))
        self.pen = ImageDraw.Draw(self.img)
        self._read = None
        return self

    def read(self, x, y, soft=0.7):
        """Part gravée (0 à 1) en chaque point ; 0 hors de la feuille."""
        if self._read is None or self._read[0] != soft:
            self._read = (soft, gaussian_filter(np.asarray(self.img, F) / 255.0, soft) if soft else np.asarray(self.img, F) / 255.0)
        a = (np.asarray(x, F) - self.x0) / self.step - 0.5
        b = self.size[1] - (np.asarray(y, F) - self.y0) / self.step - 0.5
        return map_coordinates(self._read[1], [b, a], order=1, mode='constant', cval=0.0).astype(F)

    def show(self, path):
        self.img.save(path)


# --- Motifs --------------------------------------------------------------------------------

def triquetra(r, turn=90.0):
    """Trois pointes nouées, d'un seul brin : une ligne fermée."""
    a = np.linspace(0, math.tau, 240, endpoint=False)
    x, y = np.sin(a) + 2 * np.sin(2 * a), np.cos(a) - 2 * np.cos(2 * a)
    q = math.radians(turn - 90)
    x, y = x * math.cos(q) - y * math.sin(q), x * math.sin(q) + y * math.cos(q)
    return np.stack([x, y], 1) * r / 3.0


def spiral(cx, cy, r, turns=2.2, start=0.0, way=1, n=70):
    a = np.linspace(0, turns * math.tau, n)
    q = r * (1 - a / a[-1]) ** 0.9 + r * 0.03
    return np.stack([cx + q * np.cos(start + way * a), cy + q * np.sin(start + way * a)], 1)


def petals(n, r, wide, inner=0.12, turn=90.0):
    """Rosace à n pétales pointus : une ligne fermée par pétale."""
    out = []
    for k in range(n):
        q = math.radians(turn + 360.0 * k / n)
        t = np.linspace(0, 1, 16)
        w = wide / 2 * np.sin(math.pi * t ** 0.85)
        d = r * (inner + (1 - inner) * t)
        P = np.concatenate([np.stack([d, w], 1), np.stack([d, -w], 1)[::-1]])
        out.append(np.stack([P[:, 0] * math.cos(q) - P[:, 1] * math.sin(q), P[:, 0] * math.sin(q) + P[:, 1] * math.cos(q)], 1))
    return out


def foil(n, r, turn=90.0, points=0.0):
    """Trèfle à n lobes de l'art gothique, dans un cercle de rayon r ; points : écoinçons aigus entre les lobes."""
    q = r / (1 + math.sin(math.pi / n) * 1.02)
    lobe = r - q
    out = []
    for k in range(n):
        a = turn + 360.0 * k / n
        reach = 90 + 180.0 / n * 0.92
        out.append(arc(q * math.cos(math.radians(a)), q * math.sin(math.radians(a)), lobe, a - reach, a + reach, 18))
    P = np.vstack(out)
    return P * (1 + points)


# Runes inventées pour ce jeu : des traits droits taillés dans le bois, hauteur 1.
# Signes à nous : les runes que des groupes extrémistes ont prises pour emblème (odal, sig, tiwaz, algiz et son inverse)
# n'y sont pas, remplacées par des formes inventées (o, s, t, y, z).
RUNES = {
    'a': [[(0, 0), (0, 1)], [(0, 1), (0.42, 0.72)], [(0, 0.70), (0.42, 0.42)]],
    'e': [[(0, 0), (0, 1)], [(0.5, 0), (0.5, 1)], [(0, 1), (0.25, 0.72)], [(0.25, 0.72), (0.5, 1)]],
    'i': [[(0.2, 0), (0.2, 1)]],
    'o': [[(0.25, 0), (0.25, 0.42)], [(0.25, 0.42), (0.03, 0.71)], [(0.25, 0.42), (0.47, 0.71)], [(0.03, 0.71), (0.25, 1)], [(0.47, 0.71), (0.25, 1)]],
    'u': [[(0, 0), (0, 1)], [(0, 1), (0.42, 0.66)], [(0.42, 0.66), (0.42, 0)]],
    'r': [[(0, 0), (0, 1)], [(0, 1), (0.40, 0.74)], [(0.40, 0.74), (0, 0.50)], [(0, 0.50), (0.42, 0)]],
    's': [[(0.05, 1), (0.40, 0.72)], [(0.40, 0.72), (0.05, 0.44)], [(0.05, 0.44), (0.05, 0)]],
    't': [[(0, 0), (0.25, 1)], [(0.5, 0), (0.25, 1)], [(0.125, 0.5), (0.5, 0.74)]],
    'n': [[(0.25, 0), (0.25, 1)], [(0.02, 0.64), (0.48, 0.38)]],
    'l': [[(0.06, 0), (0.06, 1)], [(0.06, 1), (0.42, 0.68)]],
    'm': [[(0, 0), (0, 1)], [(0.56, 0), (0.56, 1)], [(0, 1), (0.56, 0.58)], [(0.56, 1), (0, 0.58)]],
    'k': [[(0.40, 0.92), (0.05, 0.5)], [(0.05, 0.5), (0.40, 0.08)]],
    'g': [[(0, 0), (0.5, 1)], [(0, 1), (0.5, 0)]],
    'v': [[(0, 0), (0, 1)], [(0, 1), (0.42, 0.78)], [(0.42, 0.78), (0, 0.56)]],
    'd': [[(0, 0), (0, 1)], [(0.6, 0), (0.6, 1)], [(0, 1), (0.6, 0)], [(0.6, 1), (0, 0)]],
    'p': [[(0, 0), (0, 1)], [(0, 1), (0.30, 0.80)], [(0, 0), (0.30, 0.20)], [(0.30, 0.80), (0.44, 1)], [(0.30, 0.20), (0.44, 0)]],
    'f': [[(0, 0), (0, 1)], [(0, 0.78), (0.42, 1.0)], [(0, 0.50), (0.42, 0.72)]],
    'j': [[(0.30, 0), (0.30, 1)], [(0.30, 1), (0, 0.78)], [(0.30, 0), (0, 0.22)]],
    'y': [[(0.25, 0), (0.25, 0.5)], [(0.25, 0.5), (0, 1)], [(0.25, 0.5), (0.5, 1)]],
    'z': [[(0.25, 1), (0.25, 0.5)], [(0.25, 0.5), (0, 0)], [(0.25, 0.5), (0.5, 0)]],
    'h': [[(0, 0), (0, 1)], [(0.46, 0), (0.46, 1)], [(0, 0.64), (0.46, 0.38)]],
    'c': [[(0.06, 0), (0.06, 1)], [(0.06, 0.52), (0.42, 0.86)]],
    'b': [[(0, 0), (0, 1)], [(0, 1), (0.38, 0.76)], [(0.38, 0.76), (0, 0.52)], [(0, 0.52), (0.38, 0.26)], [(0.38, 0.26), (0, 0)]],
}


def corbeau(d, ici, k=1.0, value=1.0, creux=0.0):
    """Un corbeau en vol dessiné dans d. ici : place les points de l'oiseau (bec en x = 1.08, queue en -0.17, ailes de
    -0.36 à 0.43) ; k : l'épaisseur des traits (1 pour un oiseau de 17 cm)."""
    aile = [(0.64, 0.06), (0.60, 0.24), (0.51, 0.36), (0.36, 0.42), (0.18, 0.43), (0.25, 0.35), (0.08, 0.335), (0.20, 0.265), (0.05, 0.225), (0.20, 0.180), (0.09, 0.125), (0.30, 0.070)]
    sous = [(0.58, -0.06), (0.52, -0.22), (0.42, -0.32), (0.27, -0.36), (0.13, -0.34), (0.22, -0.28), (0.08, -0.245), (0.22, -0.20), (0.11, -0.150), (0.34, -0.09)]
    corps = curve([(0.86, 0.095), (0.79, 0.135), (0.69, 0.120), (0.55, 0.085), (0.30, 0.055), (0.10, 0.060), (-0.12, 0.085), (-0.16, 0.030), (-0.17, -0.025), (-0.12, -0.065), (0.10, -0.030), (0.30, -0.055), (0.48, -0.100), (0.64, -0.095), (0.76, -0.035), (0.86, 0.010)], 160, True)
    fin = lambda P, n=8: np.vstack([np.linspace(a, b, n, endpoint=False) for a, b in zip(np.asarray(P, float), np.asarray(P, float)[1:])] + [np.asarray(P, float)[-1:]])
    for part in (aile, sous):
        d.area(ici(fin(part + part[:1])), value)
    d.stroke(ici(corps), 0.0040 * k, creux, True).area(ici(corps), value)
    d.area(ici(fin([(0.84, 0.095), (0.93, 0.085), (1.06, 0.020), (1.08, -0.020), (0.98, 0.010), (0.85, 0.010), (0.84, 0.095)])), value)
    d.stroke(ici(fin([(0.86, 0.046), (0.96, 0.040), (1.05, 0.008)])), 0.0011 * k, creux)
    oeil = ici(np.array([(0.79, 0.070)]))[0]
    d.disk(*oeil, 0.0052 * k, creux).disk(*oeil, 0.0024 * k, value)
    for a, b in (((0.55, 0.30), (0.20, 0.385)), ((0.54, 0.24), (0.12, 0.300)), ((0.53, 0.18), (0.10, 0.225)), ((0.52, 0.125), (0.15, 0.150)), ((0.46, -0.22), (0.17, -0.310)), ((0.47, -0.17), (0.14, -0.225)), ((0.47, -0.125), (0.18, -0.150)), ((0.10, 0.025), (-0.15, 0.045)), ((0.10, 0.000), (-0.16, 0.000)), ((0.10, -0.012), (-0.13, -0.040))):
        d.stroke(ici(fin([a, b])), 0.0015 * k, creux)
    d.stroke(ici(spiral(0.505, 0.005, 0.070, 1.6, 0.4, 1)), 0.0016 * k, creux)
    for j in range(4):
        d.stroke(ici(fin([(0.72 - 0.030 * j, 0.095 - 0.01 * j), (0.70 - 0.030 * j, 0.030), (0.72 - 0.030 * j, -0.045 - 0.012 * j)])), 0.0011 * k, creux)
    return d


def corbeau_eploye(d, ici, k=1.0, value=1.0, creux=0.0):
    """Un corbeau de face, ailes ouvertes, la tête tournée, le bec fort : ailes de -1 à 1, queue en -0.92. k : l'épaisseur des
    traits (1 pour 12 cm d'envergure)."""
    fin = lambda P, n=6: np.vstack([np.linspace(a, b, n, endpoint=False) for a, b in zip(np.asarray(P, float), np.asarray(P, float)[1:])] + [np.asarray(P, float)[-1:]])
    aile = [(0.08, 0.34), (0.22, 0.46), (0.40, 0.62), (0.58, 0.70), (0.74, 0.62), (0.88, 0.46), (1.00, 0.20), (0.87, 0.24), (0.96, -0.06), (0.81, 0.04), (0.86, -0.28), (0.70, -0.12), (0.70, -0.44), (0.55, -0.22), (0.50, -0.48), (0.39, -0.26), (0.31, -0.42), (0.22, -0.18), (0.10, -0.12)]
    for s in (-1, 1):
        P = np.array(aile) * [s, 1]
        d.area(ici(fin(np.vstack([P, P[:1]]))), value)
    corps = curve([(0.0, 0.44), (0.12, 0.36), (0.17, 0.14), (0.13, -0.16), (0.07, -0.40), (-0.07, -0.40), (-0.13, -0.16), (-0.17, 0.14), (-0.12, 0.36)], 90, True)
    d.stroke(ici(corps), 0.0011 * k, creux, True).area(ici(corps), value)
    queue = [(0.06, -0.40), (0.27, -0.84), (0.15, -0.79), (0.07, -0.93), (0.0, -0.82), (-0.07, -0.93), (-0.15, -0.79), (-0.27, -0.84), (-0.06, -0.40), (0.06, -0.40)]
    d.area(ici(fin(queue)), value)
    tete = curve([(-0.02, 0.76), (0.10, 0.70), (0.13, 0.56), (0.12, 0.40), (0.0, 0.36), (-0.11, 0.42), (-0.14, 0.56), (-0.12, 0.70)], 70, True)
    d.stroke(ici(tete), 0.0010 * k, creux, True).area(ici(tete), value)
    d.area(ici(fin([(-0.08, 0.72), (-0.24, 0.68), (-0.38, 0.57), (-0.41, 0.47), (-0.33, 0.52), (-0.20, 0.515), (-0.10, 0.50), (-0.08, 0.72)])), value)
    d.stroke(ici(fin([(-0.13, 0.595), (-0.25, 0.585), (-0.36, 0.53)])), 0.0006 * k, creux)
    oeil = ici(np.array([(-0.035, 0.625)]))[0]
    d.disk(*oeil, 0.0024 * k, creux).disk(*oeil, 0.0011 * k, value)
    for s in (-1, 1):
        for a, b in (((0.70, 0.44), (0.87, 0.25)), ((0.62, 0.36), (0.81, 0.05)), ((0.52, 0.28), (0.70, -0.11)), ((0.42, 0.20), (0.555, -0.21)), ((0.31, 0.12), (0.395, -0.25)), ((0.22, 0.06), (0.225, -0.17))):
            d.stroke(ici(fin([(a[0] * s, a[1]), (b[0] * s, b[1])])), 0.0007 * k, creux)
        d.stroke(ici(curve([(0.19 * s, 0.30), (0.40 * s, 0.42), (0.62 * s, 0.50), (0.78 * s, 0.42)], 30)), 0.0008 * k, creux)
        d.stroke(ici(fin([(0.03 * s, -0.46), (0.15 * s, -0.77)])), 0.0006 * k, creux)
        d.stroke(ici(fin([(0.09 * s, -0.36), (0.17 * s, -0.50), (0.13 * s, -0.56)])), 0.0011 * k, value).stroke(ici(fin([(0.17 * s, -0.50), (0.23 * s, -0.53)])), 0.0009 * k, value)
    for y in (0.24, 0.12, 0.0, -0.12):
        d.stroke(ici(fin([(-0.075, y + 0.045), (0.0, y - 0.03), (0.075, y + 0.045)])), 0.0006 * k, creux)
    return d


def runes(word, high, x=0.0, y=0.0, gap=0.34):
    """Un mot en runes, de gauche à droite, centré en (x, y) : des traits."""
    out, at = [], 0.0
    for letter in word:
        if letter == ' ':
            at += 0.5
            continue
        if letter == '.':
            out.append([(at, 0.42), (at + 0.02, 0.58)])
            at += gap
            continue
        bits = RUNES[letter]
        out += [[(at + a, b) for a, b in s] for s in bits]
        at += max(a for s in bits for a, _ in s) + gap
    wide = at - gap
    return [np.array([((a - wide / 2) * high + x, (b - 0.5) * high + y) for a, b in s]) for s in out]
