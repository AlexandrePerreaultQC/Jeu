"""Anatomie commune aux trolls d'Opus : repère de tête, yeux, dents, poing, pied, peau.

Les trois trolls ont des têtes et des corps différents ; seuls sont partagés les gestes de
sculpture (paupières, poing qui serre une hampe, orteils) et les recettes de peau.
"""
import math

import numpy as np

import opus_lib as L

F = np.float32


class Local:
    """Un repère posé dans le volume : (x à droite du troll... côté +x, y en haut, f devant)."""

    def __init__(self, field, origin, pitch=0.0, scale=1.0, yaw=0.0, roll=0.0):
        self.field, self.o, self.s = field, np.asarray(origin, float), scale
        self.angles = (pitch, yaw, roll)
        self.R = L.turn(pitch, yaw, roll)

    def at(self, x, y, f):
        return self.o + self.R @ (np.array([x, y, -f], float) * self.s)

    def pts(self, points):
        return np.array([self.at(*p) for p in points])

    def _rot(self, rot):
        if rot is None and self.angles == (0.0, 0.0, 0.0):
            return None
        return self.R @ L.turn(*rot) if rot is not None else self.R

    def ell(self, c, r, k=0.02, rot=None, op='add', both=False):
        """rot : (tangage, lacet, roulis) dans le repère local."""
        if both:
            self.ell((-c[0], c[1], c[2]), r, k, (rot[0], -rot[1], -rot[2]) if rot else None, op)
        m = self._rot(rot)
        self.field.ell(self.at(*c), np.asarray(r) * self.s, k * self.s, euler(m) if m is not None else None, op)

    def box(self, c, half, r=0.008, k=0.01, rot=None, op='add', both=False):
        """Bloc aux arêtes arrondies ; rot : (tangage, lacet, roulis) dans le repère local."""
        if both:
            self.box((-c[0], c[1], c[2]), half, r, k, (rot[0], -rot[1], -rot[2]) if rot else None, op)
        m = self._rot(rot)
        self.field.box(self.at(*c), np.asarray(half, float) * self.s, r * self.s, k * self.s, euler(m) if m is not None else None, op)

    def path(self, points, radii, k=0.015, n=20, op='add', flat=None, both=False):
        if both:
            self.path([(-p[0], p[1], p[2]) for p in points], radii, k, n, op, ((-flat[0][0], flat[0][1], flat[0][2]), flat[1]) if flat else None)
        radii = np.asarray(radii, float) * self.s if not np.isscalar(radii) else radii * self.s
        if flat:
            flat = (self.R @ np.array([flat[0][0], flat[0][1], -flat[0][2]], float), flat[1])
        self.field.path(self.pts(points), radii, k * self.s, n, op, flat)

    def stroke(self, points, width, depth, rim=0.0, taper=0.75, n=18, wobble=0.0, seed=1, both=False):
        if both:
            self.stroke([(-p[0], p[1], p[2]) for p in points], width, depth, rim, taper, n, wobble, seed + 7)
        self.field.stroke(self.pts(points), width * self.s, depth * self.s, rim * self.s, taper, n, wobble, seed)

    def lumps(self, spots, both=False):
        """(x, y, f, rayon, hauteur) : posées sur la peau la plus proche."""
        if both:
            spots = list(spots) + [(-s[0],) + tuple(s[1:]) for s in spots]
        for x, y, f, r, h in spots:
            c = self.field.settle(self.at(x, y, f))[0]
            self.field.lumps([(c, r * self.s, h * self.s)])


def euler(M):
    """Angles (tangage, lacet, roulis) de L.turn à partir d'une matrice (Y @ X @ Z)."""
    rx = math.asin(max(-1.0, min(1.0, -M[1, 2])))
    ry = math.atan2(M[0, 2], M[2, 2])
    rz = math.atan2(M[1, 0], M[1, 1])
    return rx, ry, rz


def eye_hole(hd, x, y, f, r, wide=1.05, tall=0.42, slant=0.12, lid=0.0085, droop=0.0):
    """Paupières autour d'un œil : un bourrelet fondu dans la face, fendu en amande. x > 0 ;
    fait aussi l'autre œil. slant > 0 : air méchant ; droop : paupière du haut plus basse."""
    hd.ell((x, y, f), (r + lid, r + lid * 0.9, r + lid * 0.6), 0.016, both=True)
    hd.ell((x, y - r * droop, f + r * 0.95), (r * wide, r * tall, r * 0.85), 0.003, (0, 0, slant), 'cut', both=True)
    hd.ell((x, y, f), (r + 0.0012,) * 3, 0.002, None, 'cut', both=True)
    up, low = [], []
    for k in range(9):
        a = math.pi * k / 8
        px, py = math.cos(a) * r * wide * 1.0, math.sin(a) * r * tall * 1.18
        for sign, out in ((1, up), (-1, low)):
            qx = px * math.cos(slant) - sign * py * math.sin(slant)
            qy = px * math.sin(slant) + sign * py * math.cos(slant) - r * droop
            qf = math.sqrt(max((r + lid * 0.42) ** 2 - qx * qx - qy * qy, 1e-5))
            out.append((x + qx, y + qy, f + qf))
    hd.path(up, [lid * 0.30, lid * 0.62, lid * 0.72, lid * 0.62, lid * 0.30], 0.006, 18, both=True)
    hd.path(low, [lid * 0.25, lid * 0.50, lid * 0.55, lid * 0.50, lid * 0.25], 0.006, 18, both=True)


def eyeball(bag, mat, centre, gaze, r, rings=9, sides=20):
    """Œil : la calotte vers le regard ; S : angle au centre de la pupille (0 à 1), V : tour."""
    g = L.unit(gaze)
    u = L.unit(np.cross([0, 1, 0], g))
    w = np.cross(g, u)
    a = np.linspace(0, 1, rings) ** 0.8 * 1.75
    t = np.arange(sides) / sides * math.tau
    P = [np.asarray(centre) + r * (math.cos(b) * g + math.sin(b) * (np.cos(t)[:, None] * u + np.sin(t)[:, None] * w)) for b in a]
    P[0] = np.repeat(np.asarray(centre)[None] + r * g, sides, 0) + 1e-5 * (np.cos(t)[:, None] * u + np.sin(t)[:, None] * w)
    bag.grid(mat, np.array(P), a / 1.75, np.linspace(0, 1, sides + 1), closed=True)


def tooth(bag, mat, foot, tip, r, flat=0.8, bend=0.0, sides=8, blunt=0.35, n=6):
    """Dent un peu courbe, bout émoussé ; blunt : part du rayon à la pointe. Rend son axe et ses
    rayons, pour y passer des anneaux."""
    a, b = np.asarray(foot, float), np.asarray(tip, float)
    d = b - a
    side = L.unit(np.cross(d, [0.3, 0.2, 1]))
    mid = (a + b) / 2 + side * bend * np.linalg.norm(d)
    t = np.linspace(0, 1, n)
    radii = r * (1 - (1 - blunt) * t ** 1.6)
    radii[-1] *= 0.55
    axis = L.spline([a, mid, b], n)
    L.tube(bag, mat, axis, radii, sides, flat=flat)
    return axis, radii


# --- Poing et pied ----------------------------------------------------------

GRIP = np.array([0.0, -0.72, 0.0])          # la poignée de l'arme, dans le repère du bras
HAFT = np.array([0.0, math.sin(0.5), -math.cos(0.5)])  # la hampe au repos : vers l'avant et le haut


def fist(field, r=0.034, bar=0.050, palm=1.0, knuckle=1.0, count=4):
    """Poing fermé sur la hampe, presque pareil vu des deux côtés (la même maille sert aux deux
    mains) : les doigts font le tour, le pouce est posé dessus, vers l'avant."""
    d, x = HAFT, np.array([1.0, 0, 0])
    w = np.cross(x, d)
    w = w * (1 if w[1] > 0 else -1)          # au-dessus de la hampe
    R = bar + r * 0.86
    span = r * 1.62
    first = (count - 1) / 2
    tips = []
    # paume et dos de la main
    field.ell(GRIP + w * R * 0.62 - d * 0.006, (R * 1.16 * palm, 0.070 * palm, span * count * 0.47), 0.020, (0.5, 0, 0))
    field.ell(GRIP + w * R * 0.15, (R * 0.80, R * 0.80, span * count * 0.44), 0.015, (0.5, 0, 0))
    for k in range(count):
        s = (first - k) * span
        size = r * (1.0 if k in (1, 2) else 0.93 if k == 0 else 0.84)
        lag = 0.012 * abs(k - 1)
        pts, rad = [], []
        for deg, rr, bulk in ((128, 1.02, 1.08), (100, 1.10, 1.16 * knuckle), (62, 1.02, 0.92), (32, 1.09, 1.10 * knuckle), (0, 1.0, 0.90), (-34, 1.06, 1.02 * knuckle), (-66, 0.99, 0.88), (-92, 0.92, 0.72)):
            a = math.radians(deg)
            c = GRIP + d * (s - 0.004 * math.sin(a)) + (x * math.sin(a) - w * math.cos(a)) * (R * rr - lag * 0.3)
            pts.append(c)
            rad.append(size * bulk)
        field.path(pts, rad, 0.006, 34)
        a = math.radians(-84)
        tips.append((GRIP + d * s + (x * math.sin(a) - w * math.cos(a)) * R * 0.95, x * math.sin(a) - w * math.cos(a), d))
    # paume : remplit le poing vide (dans l'autre main, la hampe la recouvre)
    field.path([GRIP - d * span * 1.55, GRIP + d * span * 1.55], bar * 0.92, 0.012, 6)
    # pouce : le long du dessus, vers l'avant
    top = GRIP + w * (R * 1.02)
    field.path([top - d * span * 1.1 + w * 0.012, top + d * span * 0.6 + w * 0.022, top + d * span * 1.75 + w * 0.012, top + d * span * 2.55 - w * 0.004], [r * 1.35, r * 1.22, r * 1.06, r * 0.78], 0.016, 20)
    return {'d': d, 'w': w, 'R': R, 'span': span, 'tips': tips, 'thumb': top + d * span * 2.45, 'r': r}


def wrist_and_arm(field, up=0.150, elbow=0.098, fore=0.128, wrist=0.080, back=0.055, delt=(0.168, 0.165, 0.180)):
    """Bras légèrement plié : coude en arrière, avant-bras massif, jusqu'au poing."""
    field.ell((0, -0.015, 0.0), delt, 0.03)
    field.path([(0, -0.02, 0.005), (0, -0.18, 0.030), (0, -0.33, back)], [up, up * 0.86, elbow], 0.035, 16)
    field.ell((0, -0.185, -0.060), (up * 0.62, 0.105, 0.070), 0.035)   # biceps
    field.ell((0, -0.190, 0.105), (up * 0.66, 0.125, 0.055), 0.035)    # triceps
    field.ell((0, -0.355, back + 0.052), (0.050, 0.046, 0.036), 0.03)   # pointe du coude
    field.path([(0, -0.34, back), (0, -0.46, 0.022), (0, -0.565, 0.004), (0, -0.655, -0.004)], [elbow, fore, fore * 0.80, wrist], 0.03, 20)
    field.ell((0.034, -0.435, -0.040), (0.072, 0.100, 0.070), 0.035, both=True)  # muscles de l'avant-bras
    field.ell((0, -0.450, 0.085), (0.080, 0.110, 0.052), 0.035)


def foot(field, toes=4, width=0.125, length=0.30, thigh=0.158, knee=0.108, calf=0.112, ankle=0.078):
    """Jambe un peu fléchie et gros pied à orteils ; origine à la hanche, sol à -0,70."""
    field.path([(0, 0.03, 0.0), (0, -0.16, -0.020), (0, -0.305, -0.045)], [thigh, thigh * 0.90, knee], 0.03, 16)
    field.ell((0, -0.13, -0.075), (thigh * 0.70, 0.13, 0.075), 0.04)
    field.ell((0, -0.325, -0.080), (0.074, 0.066, 0.056), 0.028)
    field.path([(0, -0.31, -0.040), (0, -0.44, 0.008), (0, -0.585, 0.030)], [knee, calf * 0.93, ankle], 0.03, 16)
    field.ell((0, -0.425, 0.070), (calf * 0.80, 0.115, 0.066), 0.035)
    field.ell((0, -0.638, 0.070), (0.082, 0.062, 0.078), 0.03)         # talon
    field.ell((0, -0.640, -0.045), (width * 0.94, 0.066, 0.135), 0.04)
    field.ell((0, -0.660, -0.110), (width, 0.044, 0.110), 0.03)
    tips = []
    for k in range(toes):
        x = (k - (toes - 1) / 2) * width * 2.0 / toes
        r = (width / toes) * (1.02 if 0 < k < toes - 1 else 0.98)
        reach = -length + 0.035 * (abs(x) / width) ** 2
        field.path([(x * 0.86, -0.650, -0.150), (x * 1.02, -0.640, reach * 0.88), (x * 1.08, -0.662, reach)], [r * 1.02, r * 1.12, r * 0.92], 0.010, 12)
        tips.append((np.array([x * 1.08, -0.650, reach - r * 0.45]), r))
    field.shape(lambda X, Y, Z: -(Y + 0.6995), (-0.4, -0.76, -0.5), (0.4, -0.66, 0.3), 0.004, 'keep')
    return tips


def nail(bag, mat, at, way, up, width, length, bow=0.42, droop=0.18, thick=0.22, point=0.55, chip=0.0, rows=5, arc=5):
    """Ongle : plaque bombée en travers, épaisse au bout, qui sort de la peau. at : milieu de la
    racine ; way : vers la pointe ; up : dessus de l'ongle ; point : largeur au bout (part)."""
    way, up = L.unit(way), np.asarray(up, float)
    up = L.unit(up - way * (up @ way))
    side = np.cross(way, up)
    t = np.linspace(0, 1, rows)
    a = np.linspace(-1, 1, arc)
    wide = width / 2 * (1 - (1 - point) * t ** 2.2)
    grid = []
    for q, w in zip(t, wide):
        c = np.asarray(at, float) + way * length * q - up * droop * length * q * q
        end = (1 - 0.16 * np.abs(a) ** 2 - chip * (a > 0.2) * 0.12) if q == 1 else np.ones(arc)
        top = [c + way * length * (e - 1) + side * w * x + up * w * bow * 2 * (1 - x * x) for x, e in zip(a, end)]
        low = [c + way * length * (e - 1) + side * w * x * 0.86 + up * (w * bow * 2 * (1 - x * x) - width * thick * (0.35 + 0.65 * q)) for x, e in zip(a[::-1], end[::-1])]
        grid.append(top + low)
    V = np.concatenate([a, a[::-1], a[:1]]) * width / 2
    bag.grid(mat, np.array(grid), t * length, V, closed=True, caps=True, grads=np.repeat(t, 2 * arc))


# --- Peaux ------------------------------------------------------------------

def tone(c, t, center, radii, color, power=1.0, soft=0.55):
    """Teinte une zone de la peau : ellipsoïde doux (centre, rayons), couleur vers laquelle aller."""
    d = np.linalg.norm((t.P - np.asarray(center, F)) / np.asarray(radii, F), axis=1)
    return L.mix(c, color, L.step(1.0, 1 - soft, d) * power)


def hide(t, low, high, warm=None, cool=None, blotch=0.5, scale=1.0, pore=1.0, seed=0, belly=None, dirt=(0.64, 0.55, 0.52), fold=1.0, grain=1.0):
    """Peau épaisse : grandes plages de teinte, taches de crapaud, plis fins, grain de cuir, pores ;
    rend (couleurs, relief). belly : (y bas, y haut, couleur, force). Les détails trop fins pour
    l'image s'effacent (t.fine) au lieu de grésiller. dirt : assombrissement du fond des plis."""
    P = t.P
    bent = P + 0.045 * np.stack([L.pmap(lambda p, k=k: L.fbm(p, 4.0, 2, seed + 40 + k), P) for k in range(3)], 1)
    a = L.pmap(lambda p: L.fbm(p, 4.5 * scale, 4, seed + 1), bent)
    b = L.pmap(lambda p: L.fbm(p, 2.4 * scale, 3, seed + 2), P)
    c = L.mix(low, high, L.step(-0.36, 0.36, a))
    if warm is not None:
        c = L.mix(c, warm, L.step(0.04, 0.45, b) * 0.55)
    if cool is not None:
        c = L.mix(c, cool, L.step(0.04, 0.45, -b) * 0.45)
    if belly is not None:
        y0, y1, color, force = belly
        w = L.step(y1, y0, P[:, 1] + a * 0.10) * L.step(-0.15, 0.65, -t.N[:, 2])
        c = L.mix(c, color, w * force)
    # taches : bord assez net, cœur plus sombre ; quelques îles pâles
    s = L.pmap(lambda p: L.fbm(p, 11 * scale, 4, seed + 3, 0.55), bent)
    c = c * (1 - blotch * (0.20 * L.step(0.13, 0.21, s) + 0.17 * L.step(0.23, 0.40, s)))[:, None]
    s = L.pmap(lambda p: L.fbm(p, 14 * scale, 3, seed + 4), bent)
    c = L.mix(c, np.minimum(c * 1.16 + 7, 255), L.step(0.17, 0.27, s) * 0.55 * blotch)
    m = L.pmap(lambda p: L.fbm(p, 26 * scale, 2, seed + 5), P)
    c = c * (1 + 0.09 * m)[:, None]
    # plis couchés, par endroits
    q = P + 0.010 * np.stack([L.pmap(lambda p, k=k: L.gnoise(p * 16, seed + 50 + k), P) for k in range(3)], 1)
    where = L.step(-0.25, 0.30, L.pmap(lambda p: L.fbm(p, 3.4, 2, seed + 6), P))
    long_ = L.step(0.84, 0.97, L.pmap(lambda p: L.ridges(p, np.array([11, 38, 11], F) * scale, 1, seed + 7), q)) * where * t.fine(0.0050) * fold
    small = L.step(0.84, 0.97, L.pmap(lambda p: L.ridges(p, np.array([34, 74, 34], F) * scale, 1, seed + 8), q)) * (0.35 + 0.65 * where) * t.fine(0.0034) * fold
    # grain de cuir : mailles souples, jamais des écailles
    e1, e2, k1 = L.pmap(lambda p: L.cells(p, 96 * scale, seed + 9), q * np.array([1, 1.3, 1], F))
    seam = L.step(0.20, 0.0, e2 - e1) * L.step(-0.3, 0.3, m) * t.fine(0.0032) * grain
    p1, _, pk = L.pmap(lambda p: L.cells(p, 230 * scale, seed + 10), P)
    hole = L.step(0.34, 0.08, p1) * (pk > 0.35) * t.fine(0.0028) * pore
    b1, _, bk = L.pmap(lambda p: L.cells(p, 62 * scale, seed + 11), P)
    bump = np.clip(1 - (b1 / 0.32) ** 2, 0, 1) * (bk > 0.84) * t.fine(0.0050) * grain
    h = 0.0006 * m - 0.0008 * long_ - 0.00045 * small - 0.00034 * seam - 0.00028 * hole + 0.0010 * bump + 0.00025 * (k1 - 0.5) * t.fine(0.006)
    c = c * (1 - 0.13 * long_ - 0.075 * small - 0.07 * seam - 0.12 * hole)[:, None]
    c = L.mix(c, np.minimum(c * 1.14 + 8, 255), bump * 0.6)
    # crasse au fond des plis, usure claire sur les bosses
    c = c * L.mix((1, 1, 1), dirt, L.step(-60, -620, t.C1) * 0.75 + L.step(-20, -120, t.C2) * 0.25)
    c = L.mix(c, np.minimum(c * 1.18 + 6, 255), L.step(45, 190, t.C1) * 0.45)
    return c, h


def veins(t, c, h, seed=5, scale=1.0, where=1.0, color=(0.74, 0.80, 0.86), height=0.0011):
    """Veines sous la peau, là où where vaut 1."""
    v = L.pmap(lambda p: L.ridges(p + 0.03 * L.gnoise(p * 9, seed)[:, None], 8.5 * scale, 1, seed + 1), t.P)
    w = L.step(0.90, 0.985, v) * where
    return L.mix(c, c * np.asarray(color, F), w * 0.8), h + height * w


def lines(t, c, h, strokes, dark=0.66, seed=3):
    """Rides fines peintes : (points 3D collés à la peau, largeur, profondeur)."""
    for pts, width, depth in strokes:
        pts = np.asarray(pts, F)
        lo, hi = pts.min(0) - width * 4, pts.max(0) + width * 4
        m = np.nonzero(np.all((t.P >= lo) & (t.P <= hi), 1))[0]
        if len(m) == 0:
            continue
        p = t.P[m] + 0.0016 * np.stack([L.gnoise(t.P[m] * 60, seed + k) for k in range(3)], 1)
        d, along = L.seg_dist(p, pts)
        total = float(np.linalg.norm(np.diff(pts, axis=0), axis=1).sum())
        fade = 1 - np.abs(along / max(total, 1e-6) * 2 - 1) ** 2.5
        w = np.clip(1 - (d / (width * (0.35 + 0.65 * fade))) ** 2, 0, 1) * L.step(0, 0.25, fade)
        h[m] -= depth * w
        h[m] += depth * 0.35 * np.exp(-(((d - width * 1.5) / (width * 0.7)) ** 2)) * fade
        c[m] = L.mix(c[m], c[m] * dark, w * 0.8)
    return c, h


def scar(t, c, h, pts, width=0.007, color=(176, 134, 118), stitches=0.0, thread=(40, 28, 22), seed=9):
    """Cicatrice : sillon pâle, bords boursouflés, points de suture (tous les stitches mètres)."""
    pts = np.asarray(pts, F)
    m = np.nonzero(np.all((t.P >= pts.min(0) - width * 6) & (t.P <= pts.max(0) + width * 6), 1))[0]
    if len(m) == 0:
        return c, h
    p = t.P[m] + 0.0022 * np.stack([L.gnoise(t.P[m] * 45, seed + k) for k in range(3)], 1)
    d, along = L.seg_dist(p, pts)
    total = float(np.linalg.norm(np.diff(pts, axis=0), axis=1).sum())
    fade = 1 - 0.75 * np.abs(along / max(total, 1e-6) * 2 - 1) ** 3
    w = width * fade
    core = L.step(w, w * 0.3, d)
    edge = np.exp(-(((d - w * 1.25) / (w * 0.55)) ** 2))
    c[m] = L.mix(c[m], c[m] * (0.72, 0.60, 0.60), edge * 0.75)
    c[m] = L.mix(c[m], color, core * 0.85)
    h[m] += 0.0016 * edge - 0.0012 * core
    if stitches:
        k = np.abs(((along / stitches) % 1) - 0.5)
        tick = L.step(0.40, 0.47, k) * (d < width * 2.4) * (fade > 0.5)
        c[m] = L.mix(c[m], thread, tick)
        h[m] += 0.0016 * tick
    return c, h
