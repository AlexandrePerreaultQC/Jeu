"""Ce que tous les oiseaux partagent (poules, mouettes, corneilles, moineaux, pigeons) : la livrée (le dessin des plumes),
le plumage couché sur un volume, les plumes qui dépassent, le bec, l'œil, les pattes, la queue, l'aile ouverte et l'aile pliée.
Repère de la bête : y en haut, -z devant ; côté droit : +x. Toutes les longueurs sont des mètres, avant l'échelle de l'oiseau.
"""
import math

import numpy as np

import commun as C
from commun import At, F, K, L, M, T, vol


class Livree:
    """Un dessin de plumage. fond(q) -> couleurs du lieu ; motif(q, fond) -> couleurs dans la plume (bord, tuyau, barres) ;
    palette : les fonds que les plumes découpées savent prendre (une variante d'échantillon chacun)."""

    def __init__(self, fond, motif, palette):
        self.fond, self.motif, self.palette = fond, motif, np.asarray(palette, F)

    def dessin(self, q):
        return self.motif(q, self.fond(q).astype(F))

    def tones(self, P, N):
        """La variante dont le fond ressemble le plus au plumage de cet endroit."""
        n = len(P)
        half = np.full(n, 0.5, F)
        c = self.fond(C.Plume(P=np.asarray(P, F), N=np.asarray(N, F), s=half, x=half * 0, rim=half, r=half, q=half, h=half, here=np.asarray(P, F), D=np.asarray(N, F)))
        return ((c[:, None] - self.palette[None]) ** 2).sum(2).argmin(1)

    def carte(self, long, wide, **how):
        return C.carte(lambda q, g: self.motif(q, g), self.palette, long, wide, **how)


def simple(low=0.80, high=1.12, rim=None, line=None, seed=0):
    """Motif sobre : plume un peu plus claire au bout ; rim : (couleur, début, part) d'un liseré ; line : idem au tuyau."""
    def motif(q, g):
        c = g * (low + (high - low) * L.step(0.1, 0.9, q.s))[:, None] * (1 + 0.10 * (q.r - 0.5))[:, None]
        if rim is not None:
            c = L.mix(c, np.asarray(rim[0], F), L.step(rim[1], min(rim[1] + 0.10, 1.0), q.rim) * rim[2])
        if line is not None:
            c = L.mix(c, np.asarray(line[0], F), L.step(line[1], line[1] * 0.35, np.abs(q.x)) * L.step(1.0, 0.8, q.s) * line[2])
        return c
    return motif


class Cartes:
    """Un jeu de grandes plumes découpées : parts = [(fond, motif), …], une variante de l'échantillon chacune."""

    def __init__(self, *parts):
        self.palette = np.array([p[0] for p in parts], F)
        self.motifs = [p[1] for p in parts]

    def dessin(self, q, g):
        c = np.zeros_like(g)
        for k, motif in enumerate(self.motifs):
            m = q.k == k
            if m.any():
                c[m] = motif(q, g)[m]
        return c

    def carte(self, long, wide, **how):
        return C.carte(self.dessin, self.palette, long, wide, **how)


def suite(*steps):
    """Plusieurs motifs l'un après l'autre."""
    def motif(q, g):
        for one in steps:
            g = one(q, g)
        return g
    return motif


def bande(color, a, b, soft=0.03, amount=1.0, half=0):
    """Une barre en travers de la plume, de a à b (0 pied, 1 bout) ; half : ±1, sur un seul côté du tuyau."""
    def motif(q, g):
        m = L.step(a - soft, a + soft, q.s) * L.step(b + soft, b - soft, q.s) * amount
        if half:
            m = m * L.step(-0.05, 0.10, q.x * half)
        return L.mix(g, np.asarray(color, F), m)
    return motif


def barres(color, n, share=0.5, amount=1.0, phase=0.0, bend=0.10):
    """Des barres régulières, un peu cintrées."""
    def motif(q, g):
        w = np.abs(((q.s - bend * q.x * q.x) * n + phase) % 1 - 0.5) * 2
        return L.mix(g, np.asarray(color, F), L.step(1 - share - 0.10, 1 - share + 0.10, w) * amount)
    return motif


# --- Plumage couché ---------------------------------------------------------------------------------------------------------

def emplumer(b, name, piece, field, guide, livree, tris, seed=3, skin=None, dense=1.0, thin=None, relief=1.0, barb=0.0016, plum=None, lift=None, factor=0.003, cache=None, **look):
    """Couche des plumes sur un volume : relief, maille, peinture. skin(t, c, h) : la peau nue par-dessus. Rend (volume
    emplumé, volume lisse, plumage)."""
    how = {**dict(long=1.30, wide=0.92, space=0.50, lift=0.085, messy=0.07), **(plum or {})}
    lay = C.Plumage(field, guide, seed=seed, **how)
    plain = field.copy()
    lay.relief(field, relief)
    ob = field.object(name, 'plumage_' + name, tris, weight=thin, factor=factor, cache=cache)

    def paint(t):
        c, h = C.plumer(t, lay, livree.dessin, barb=barb, lift=lift, seed=seed, **look)
        return skin(t, c, h) if skin else (c, h)
    b.put(piece, ob, paint, dense)
    return field, plain, lay


def bordures(b, name, piece, dressed, guide, livree, space, where, seed=5, mat='plume', long=1.25, wide=0.80, lift=0.12, segs=2, roots=None, **how):
    """Plumes découpées, plantées là où where(points, normales) vaut 1, pour la silhouette."""
    field, plain, _ = dressed
    if roots is None:
        roots, _ = C.pelage.semer(plain, lambda q: np.full(len(q), space), seed, where)
    if len(roots) == 0:
        return None
    ob = C.plumes('%s_%s' % (name, piece), mat, how.pop('field', field), roots, guide, livree.tones, long=long, wide=wide, lift=lift, segs=segs, seed=seed, **how)
    return b.put(piece, ob)


# --- Bec, œil -----------------------------------------------------------------------------------------------------------------

def bec(b, piece, at, way, up, long, wide, deep, hook=0.10, low=0.88, gape=0.04, colors=((196, 150, 56), (120, 78, 30)), tip=None, spot=None, nostril=0.26, tris=300, taper=0.75, name='bec', ridge=None, cire=None):
    """Bec en deux mandibules. at : son milieu à la racine ; hook : crochet du bout (part de la longueur) ; gape : ouverture
    (rad) ; colors : (clair, sombre au pied) ; tip : (couleur, début) ; spot : (couleur, s, rayon) sous le bout ; cire :
    (couleur, fin) d'une peau à la racine."""
    d, u = L.unit(way), np.asarray(up, float)
    u = L.unit(u - d * (u @ d))
    s = np.cross(d, u)
    at = np.asarray(at, float)
    t = np.linspace(-0.12, 1, 9)
    pad = max(wide, deep) * 0.9
    box = lambda P: [(P[:, i].min() - pad, P[:, i].max() + pad) for i in range(3)]
    step = max(min(wide, deep) / 14, long / 90)
    prof = lambda q: np.clip(1 - np.clip(q, 0, 1), 0, 1) ** taper * 0.94 + 0.06
    turn = lambda P, a: at + (P - at) @ (np.outer(d, d) * math.cos(a) + np.outer(u, u) * math.cos(a) + np.outer(d, u) * math.sin(a) - np.outer(u, d) * math.sin(a) + np.outer(s, s))
    top = at + d * (long * t)[:, None] + u * (deep * 0.05 - hook * long * np.clip(t, 0, 1) ** 2.6)[:, None]
    f = vol(*box(top), step)
    f.loft(top, wide / 2 * prof(t), deep * 0.60 * prof(t), deep * 0.10 * prof(t), 0.0004, 26, up=u)
    if ridge:
        f.path(top + u * (deep * 0.50 * prof(t))[:, None], wide * ridge * prof(t), step * 2, 20)
    under = at - u * deep * 0.10 + d * (long * low * t)[:, None] - u * (hook * 0.35 * long * np.clip(t, 0, 1) ** 2.6)[:, None]
    under = turn(under, -gape)
    g = vol(*box(under), step)
    g.loft(under, wide * 0.44 * prof(t), deep * 0.06 * prof(t), deep * 0.34 * prof(t), 0.0004, 26, up=u)
    light, dark = np.asarray(colors[0], F), np.asarray(colors[1], F)

    def paint(t_):
        q = t_.P - at.astype(F)
        a = q @ d.astype(F) / F(long)
        side, high = np.abs(q @ s.astype(F)) / F(wide / 2), q @ u.astype(F) / F(deep)
        n = L.fbm(np.stack([a * 3, side * 2, high * 4], 1).astype(F), 1.6, 3, 5)
        c = L.mix(dark, light, L.step(-0.05, 0.34, a + 0.10 * n)) * (1 + 0.16 * n)[:, None]
        if cire is not None:
            c = L.mix(c, np.asarray(cire[0], F), L.step(cire[1], cire[1] - 0.10, a + 0.04 * n))
        if tip is not None:
            c = L.mix(c, np.asarray(tip[0], F), L.step(tip[1], min(tip[1] + 0.16, 1.05), a))
        if spot is not None:
            c = L.mix(c, np.asarray(spot[0], F), L.step(spot[2], spot[2] * 0.6, np.hypot(a - spot[1], (high + 0.26) * 0.6)))
        if nostril:
            hole = np.hypot((a - nostril) / 0.085, (high - 0.26) / 0.085)
            c = c * (1 - 0.82 * L.step(1.1, 0.6, hole) * L.step(0.2, 0.45, side))[:, None]
        c = c * (1 - 0.45 * L.step(0.055, 0.0, np.abs(high + 0.055 + 0.0 * a)))[:, None]
        return np.clip(c, 0, 255), (0.00004 * n).astype(F)
    b.put(piece, f.object(name + '_haut', name + '_haut', int(tris * 0.58)), paint, 1.6)
    b.put(piece, g.object(name + '_bas', name + '_bas', int(tris * 0.42)), paint, 1.4)
    return top[-1]


def oeil(b, piece, spots, r, recipe, lid=(60, 48, 42), ring=0.24, name='oeil'):
    """Des yeux ronds : spots = [(place, regard)], avec leur paupière en anneau. À appeler une seule fois par pièce."""
    bag = L.Kitbag()
    for at, way in spots:
        way = L.unit(way)
        At.oeil(bag, name, at, way, r)
        u = L.unit(np.cross(way, [0.1, 1, 0.2]))
        w = np.cross(way, u)
        a = np.arange(14) / 14 * math.tau
        K.closed_tube(bag, 'paupiere', np.asarray(at) + way * r * 0.52 + r * 0.92 * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w), r * ring, 5, way)
    b.bag(piece, bag, {name: recipe, 'paupiere': lambda t: (np.tile(np.asarray(lid, F), (len(t), 1)) * (1 + 0.25 * L.fbm(t.P, 160, 2, 3))[:, None], np.zeros(len(t), F))}, weight=2.4)


def iris(inner, outer, pupil=0.44, white=None, dim=0.95):
    return At.iris(inner, outer, pupil=(pupil, pupil), wide=1.10, white=white or outer, spark=(0.50, 0.18, 0.20), dim=dim)


# --- Pattes ---------------------------------------------------------------------------------------------------------------------

def patte(b, piece, hip, ankle, sole, spec, name, feather=None):
    """Une patte : cuisse emplumée (feather : (guide, livrée, rayon)), tarse écailleux, doigts, griffes, palmes. hip, ankle,
    sole : hanche, cheville et sol sous elle (repère de la bête). spec : r, toe, back, spread, webbed, colors, claw, scale."""
    r, toe, side = spec['r'], spec['toe'], 1 if hip[0] >= 0 else -1
    hip, ankle, sole = (np.asarray(v, float) for v in (hip, ankle, sole))
    step = r / 3.2
    lo, hi = np.minimum(np.minimum(hip, ankle), sole) - toe * 1.25, np.maximum(np.maximum(hip, ankle), sole) + toe * 1.25
    lo[1], hi[1] = sole[1] - r * 2, ankle[1] + r * 6
    f = vol(*zip(lo, hi), step)
    ball = sole + np.array([0, r * 1.15, 0])
    f.loft([ankle + (hip - ankle) * 0.14, ankle, ankle * 0.5 + ball * 0.5, ball], [r * 1.05, r * 1.25, r * 0.86, r * 1.05], [r * 1.05, r * 1.30, r * 0.95, r * 1.1], None, r * 0.5, 24, up=(0, 0, -1))
    claws, tips = [], []
    for a, ln, out in ((-spec.get('spread', 0.62), 0.90, 1), (0.0, 1.06, 1), (spec.get('spread', 0.62), 0.94, 1), (math.pi - 0.18 * side, spec.get('back', 0.52), 0.9)):
        d = np.array([math.sin(a) * 1.0, 0, -math.cos(a)])
        e = ball + d * toe * ln
        mid = ball + d * toe * ln * 0.55 + np.array([0, r * 0.32, 0])
        e[1] = sole[1] + r * 0.62
        f.path([ball, mid, e], [r * 0.95 * out, r * 0.78 * out, r * 0.52 * out], r * 0.35, 18)
        for q in (0.40, 0.72):                                                                # jointures
            p = ball + d * toe * ln * q
            f.ell((p[0], sole[1] + r * 0.86, p[2]), (r * 0.84 * out,) * 3, r * 0.3)
        claws.append((e + d * r * 0.2, d))
        tips.append((ball + d * toe * ln * 0.94, d))
    f.shape(lambda X, Y, Z: -(Y - (sole[1] - 0.0)), tuple(lo), tuple(hi), step, 'keep')
    light, dark = (np.asarray(c, F) for c in spec['colors'])
    size = spec.get('scale', 5.2 / r)

    def paint(t):
        P = t.P
        e1, e2, k = L.cells(P * np.array([1, 0.62, 1], F), size / 6.0, 4)
        edge = L.step(0.02, 0.22, e2 - e1)
        up = (P[:, 1] - F(sole[1])) / F(r)
        ring = L.step(0.0, 0.5, np.abs(((up / 1.5) % 1) - 0.5) * 2)                             # écailles en travers, devant le tarse
        front = L.step(-0.1, 0.5, -t.N[:, 2]) * L.step(1.6, 2.6, up)
        cut = edge * (1 - front) + ring * front
        n = L.fbm(P, 0.35 / r, 3, 6)
        c = L.mix(dark, light, np.clip(0.30 + 0.52 * cut + 0.35 * n, 0, 1)) * (0.90 + 0.18 * k * (1 - front))[:, None]
        c = c * (1 - 0.35 * L.step(1.2, 0.2, up))[:, None]
        return c, (0.05 * r * (cut - 0.5)).astype(F)
    b.put(piece, f.object('tarse_' + name, 'tarse_' + name, spec.get('tris', 420)), paint, 1.5)
    bag = L.Kitbag()
    for at, d in claws:
        At.griffe(bag, 'griffe', at - d * r * 0.1, d + np.array([0, -0.20, 0]), (0, 1, 0), r * spec.get('nail', 2.2), r * 0.46, 0.7, 0.8, 5, 4)
    if spec.get('webbed'):                                                                     # palmes : deux nappes, dessus et dessous
        h = np.array([0, r * 0.42, 0])
        for i, j in ((0, 1), (1, 2)):
            A, B = tips[i][0], tips[j][0]
            A, B = np.array([A[0], sole[1] + r * 0.5, A[2]]), np.array([B[0], sole[1] + r * 0.5, B[2]])
            O = np.array([ball[0], sole[1] + r * 0.62, ball[2]])
            rows = []
            for q in np.linspace(0.06, 1, 5):
                line = np.array([(O + (A - O) * q) * (1 - w) + (O + (B - O) * q) * w for w in np.linspace(0, 1, 6)])
                sag = np.sin(np.linspace(0, math.pi, 6)) * q
                line = line + (O - (A + B) / 2) * (0.20 * sag)[:, None]
                rows.append(line)
            G = np.array(rows)
            bag.grid('palme', np.concatenate([G + h * 0.4, G[:, ::-1] - h * 0.4], 1), np.linspace(0, 1, 5), np.concatenate([np.linspace(0, 1, 6), np.linspace(1, 0, 6), [0]]), closed=True)
    b.bag(piece, bag, {'griffe': At.corne(spec.get('claw', (96, 84, 70)), (40, 34, 30))}, weight=0.9)
    if feather:
        guide, livree, w = feather
        up = L.unit(hip - ankle)
        g = vol(*((min(hip[i], ankle[i]) - w * 1.5, max(hip[i], ankle[i]) + w * 1.5) for i in range(3)), w / 11)
        top = hip + up * w * 0.85
        g.loft([top, hip * 0.62 + ankle * 0.38, hip * 0.30 + ankle * 0.70, ankle + up * r * 1.0], [w, w * 0.90, w * 0.58, r * 1.35], [w * 1.25, w * 1.15, w * 0.70, r * 1.5], [w * 1.25, w * 1.1, w * 0.66, r * 1.5], w * 0.2, 24, up=(0, 0, -1))
        return emplumer(b, 'cuisse_' + name, piece, g, guide, livree, spec.get('thigh', 340), seed=31 + side, plum=dict(lift=0.10))
    return None


# --- Grandes plumes ----------------------------------------------------------------------------------------------------------------

def queue(b, piece, root, spec, mat='rectrice'):
    """Éventail de la queue. root : (y, z) du croupion ; spec : n, long, wide, fan (rad, demi-ouverture), rise (rad), roof
    (toit, 0 à 1), fork (les plumes du bord plus longues), tones (fn(i, part) -> variante), cover (rang de couvertures)."""
    bag, n = L.Kitbag(), spec['n']
    y, z = root
    rise, roof = spec.get('rise', 0.0), spec.get('roof', 0.35)
    tone = spec.get('tones', lambda i, q: 0)
    for rank, (count, ln, wd, lift, nudge) in enumerate(((n, 1.0, 1.0, 0.0, 0.0),) + (((spec['cover'], spec.get('cover_long', 0.42), 1.05, 0.010, -0.012),) if spec.get('cover') else ())):
        order = sorted(range(count), key=lambda i: -abs(i - (count - 1) / 2))                  # celles du milieu par-dessus
        for level, i in enumerate(order):
            if rank == 0 and i in spec.get('sans', ()):                                             # une plume perdue
                continue
            q = (i - (count - 1) / 2) / max((count - 1) / 2, 1)
            a = q * spec['fan'] * (1.0 if rank == 0 else 0.8)
            d = np.array([math.sin(a), math.cos(a) * math.sin(rise) - roof * 0.12 * abs(q), math.cos(a) * math.cos(rise)])
            up = L.unit(np.array([q * roof * 1.6, math.cos(rise), -math.sin(rise)]))
            foot = np.array([q * spec.get('root', 0.020) * 1.0, y - roof * 0.030 * abs(q) + (level * 0.0011 + lift) * spec.get('unit', 1.0), z + nudge])
            long = spec['long'] * ln * (1 + spec.get('fork', 0.0) * (abs(q) - 0.5))
            C.penne(bag, mat, foot, d, up, long, spec['wide'] * wd, tone=tone(i, q) if rank == 0 else spec.get('cover_tone', tone(i, q)), bow=spec.get('bow', 0.03), side=0.05 * q, fold=0.10, n=spec.get('segs', 4), point=spec.get('point', 0.0), bare=0.02)
    b.bag(piece, bag, angle=70)


def aile(b, piece, k, shoulder, spec, livree, guide_size, mat='remige', cover='couverture', under='dessous'):
    """Aile ouverte, à plat, du côté k (1 droite, -1 gauche) : le bras emplumé, les rémiges, deux rangs de couvertures dessus,
    un dessous. spec : long (épaule au bout), lead [(part, z)] bord d'attaque, wrist (part), primaries, secondaries, chord,
    fingers (écart des bouts), tones(kind, i, q) -> variante."""
    long, lead, wrist = spec['long'], np.asarray(spec['lead'], float), spec['wrist']
    u = spec.get('unit', 1.0)
    S = np.asarray(shoulder, float)
    zl = lambda t: np.interp(t, lead[:, 0], lead[:, 1]) * u
    yl = lambda t: (0.045 * np.sin(np.clip(t / 0.9, 0, 1) * math.pi * 0.8) - 0.03 * t ** 2) * u * spec.get('arch', 1.0)
    at = lambda t, dz=0.0, dy=0.0: S + np.array([k * long * t, yl(t) + dy * u, zl(t) + dz * u])
    tip = spec.get('hand', 0.80)
    chord = lambda t: np.interp(t, [0, 0.10, wrist, tip], [0.105, 0.100, 0.070, 0.020]) * u * spec.get('arm', 1.0)
    thick = lambda t: np.interp(t, [0, wrist, tip], [0.032, 0.022, 0.007]) * u
    lo = at(0) - np.array([0.06, 0.09, 0.32]) * u
    hi = at(0) + np.array([0.06, 0.12, 0.34]) * u
    if k > 0:
        hi[0] = S[0] + long * (tip + 0.04)
    else:
        lo[0] = S[0] - long * (tip + 0.04)
    f = vol(*zip(lo, hi), 0.0056 * u)
    t = np.linspace(0, tip, 12)
    f.loft([at(q, chord(q) * 0.92 / u) for q in t], chord(t), thick(t), thick(t) * 0.8, 0.01 * u, 40, up=(0, 1, 0))
    f.path([at(q, 0.022) for q in t], thick(t) * np.interp(t, [0, wrist, tip], [0.95, 0.85, 0.7]), 0.012 * u, 34)   # le bord d'attaque, rond
    guide = C.pelage.Reperes()
    size = guide_size
    for dz, ln in ((0.03, 0.62), (0.09, 0.95), (0.17, 1.15)):
        for q in (0.02, 0.18, 0.34, wrist, (wrist + tip) / 2):
            a = np.interp(q, [0, wrist, tip], [0.05, 0.30, 0.85])
            P0 = at(q, dz * chord(q) / 0.1 / u)
            guide.ligne([P0, P0 + np.array([k * math.sin(a), 0, math.cos(a)]) * 0.05 * u], [size * ln, size * ln], 0.11 * u)
    dressed = emplumer(b, 'bras' + piece[-2:], piece, f, guide, livree, spec.get('tris', 520), seed=11, dense=0.9, plum=dict(lift=0.07), **spec.get('look', {}))
    bag = L.Kitbag()
    tone = spec['tones']
    ns, np_ = spec['secondaries'], spec['primaries']
    fan = spec.get('fan', 1.22)
    rows = []
    for i in range(ns):                                                                        # rémiges secondaires, du corps au poignet
        q = i / max(ns - 1, 1)
        ti = 0.02 + (wrist - 0.02) * q
        a = -0.10 + 0.32 * q
        rows.append(('s', i, q, ti, a, spec['chord'] * (1.0 - 0.10 * abs(q - 0.45)), spec.get('swide', 0.085)))
    for i in range(np_):                                                                       # primaires, du poignet au bout
        q = i / max(np_ - 1, 1)
        ti = wrist + (tip - wrist) * q ** 0.9
        a = 0.26 + (fan - 0.26) * q ** spec.get('open', 1.0)
        rows.append(('p', i, q, ti, a, spec['hand_long'][0] + (spec['hand_long'][1] - spec['hand_long'][0]) * math.sin(min(q * 1.15, 1) * math.pi / 2) - spec.get('last', 0.0) * max(q - 0.8, 0) * 5, spec.get('pwide', 0.072)))
    total = len(rows)
    for n, (kind, i, q, ti, a, ln, wd) in enumerate(rows):
        d = np.array([k * math.sin(a), -0.02 - 0.03 * (kind == 'p') * q, math.cos(a)])
        up = L.unit(np.array([-k * 0.10, 1.0, 0.06]))
        foot = at(ti, chord(ti) * 1.05 / u, -0.004 - 0.0012 * n)
        C.penne(bag, mat, foot, d, up, ln * u, wd * u, tone=tone(kind, i, q), bow=0.05, side=(0.10 if kind == 'p' else -0.04) * k, fold=0.10, n=5 if kind == 'p' else 4, point=spec.get('point', 0.45) if kind == 'p' else 0.10,
                bare=0.02, lean=-0.30 * k if kind == 'p' else 0.0)
    m = spec.get('covers', 13)
    for rank, (share, dz, dy, wide) in enumerate(((0.46, 0.95, 0.007, 1.25),) + (((0.28, 0.62, 0.014, 1.15),) if spec.get('ranks', 2) > 1 else ())):   # grandes et moyennes couvertures
        for i in range(m):
            q = i / (m - 1)
            ti = 0.02 + (tip - 0.05) * q
            a = np.interp(ti, [0, wrist, tip], [-0.06, 0.28, fan * 0.88])
            ln = spec['chord'] * share * np.interp(ti, [0, wrist, tip], [1.0, 1.0, 0.85])
            C.penne(bag, cover, at(ti, chord(ti) * dz / u, dy - 0.0010 * i), (k * math.sin(a), -0.02, math.cos(a)), (-k * 0.08, 1.0, 0.05), ln * u, spec.get('swide', 0.085) * wide * np.interp(ti, [wrist, tip], [1.0, 0.55]) * u, tone=tone('c%d' % rank, i, q), bow=0.04, n=4, point=0.0, bare=0.0)
    for i in range(spec.get('unders', 13)):                                                      # couvertures du dessous
        q = i / (spec.get('unders', 13) - 1)
        ti = 0.03 + (tip - 0.07) * q
        a = np.interp(ti, [0, wrist, tip], [-0.05, 0.28, fan * 0.88])
        C.penne(bag, under, at(ti, chord(ti) * 0.55 / u, -0.016 * np.interp(ti, [0, tip], [1.6, 0.9])), (k * math.sin(a), 0.0, math.cos(a)), (0, -1.0, 0.06), spec['chord'] * 0.56 * u, spec.get('swide', 0.085) * np.interp(ti, [wrist, tip], [1.45, 0.55]) * u, tone=tone('u', i, q), bow=-0.02, n=4, point=0.0, bare=0.0)
    b.bag(piece, bag, angle=75)
    return dressed


def coque_aile(body, k, P, high, thick, u=1.0, step=0.0048):
    """Le bras replié : la peau du corps gonflée de thick, le long de la ligne P et sur high de part et d'autre. L'aile
    rentre ainsi sous les plumes du corps tout autour. Rend (volume, ligne posée sur la peau, 16 points)."""
    line = L.spline(P, 24)
    h = np.interp(np.linspace(0, 1, 24), np.linspace(0, 1, len(high)), high) * u
    lo, hi = (line[:, 1:] - h[:, None]).min(0) - 0.012 * u, (line[:, 1:] + h[:, None]).max(0) + 0.012 * u
    wide = np.abs(line[:, 0]).max() + thick + 0.05 * u
    f = vol(*(((0.012 * u, wide) if k > 0 else (-wide, -0.012 * u)), (lo[0], hi[0]), (lo[1], hi[1])), step * u)
    X, Y, Z = np.meshgrid(*f.ax, indexing='ij')
    y, z = np.meshgrid(f.ax[1], f.ax[2], indexing='ij')
    m = 1 - np.min([np.hypot(y - a[1], z - a[2]) / r for a, r in zip(line, h)], axis=0)
    s = np.broadcast_to(L.step(0.0, 0.60, m)[None], X.shape)
    skin = body.value(np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1).astype(F)).reshape(X.shape)
    f.d[...] = np.maximum(skin - (thick * s - 0.006 * u * (1 - s)), -(skin + 0.020 * u)).astype(f.d.dtype)
    line = L.spline(P, 16)
    for _ in range(4):                                                                         # la ligne se pose sur la peau
        q = line.astype(F)
        n = body.normal(q, 0.01 * u) * np.array([1, 0, 0], F)
        line = line - (n * (body.value(q) - 0.3 * thick)[:, None])
    return f, line


def aile_pliee(b, piece, k, P, spec, livree, guide_size, body, mat='remige', prefix='pli'):
    """Aile repliée contre le flanc, côté k. P : (épaule, milieu, arrière) du bras replié, côté droit ; spec : high (demi-
    hauteurs), thick, tertials, secondaries, primaries : (nombre, longueur, largeur), slope (rad, vers le bas), back : où
    pointent les primaires, tones(kind, i, q) ; body : le volume du corps, que l'aile épouse en arrière."""
    u = spec.get('unit', 1.0)
    P = np.asarray(P, float) * [k, 1, 1]
    high, thick = spec['high'], spec.get('thick', 0.026) * u
    f, line = coque_aile(body, k, P, high, thick, u, spec.get('step', 0.0048))
    guide = C.pelage.Reperes()
    fall = spec.get('slope', 0.16)
    for dy, ln in ((0.6, 0.85), (0.0, 1.0), (-0.6, 1.1)):
        Q = np.array([line[j] + np.array([k * 0.01 * u, dy * np.interp(j, np.linspace(0, 15, len(high)), high) * u, 0]) for j in (0, 5, 10, 15)])
        guide.ligne(Q, np.array([0.55, 0.9, 1.1, 1.25]) * guide_size * ln, 0.08 * u, lean=(0, -fall, 0))
    dressed = emplumer(b, prefix + ('_d' if k > 0 else '_g'), piece, f, guide, livree, spec.get('tris', 420), seed=13, dense=1.0, plum=dict(lift=0.08), cache=lambda v: body.value(v) < -0.004 * u, **spec.get('look', {}))
    bag, tone = L.Kitbag(), spec['tones']
    n = L.unit([k, 0.35, 0.0])
    whole = At.reunir(body, f, 0.012 * u)                                # les grandes plumes épousent l'aile, puis le croupion
    hold = lambda q: L.step(spec.get('loose', 0.33), spec.get('loose', 0.33) - 0.10, q[:, 2])
    tall = lambda j: np.interp(j, np.linspace(0, 15, len(high)), high) * u
    layer = 0
    end = line[-1]
    close = spec.get('close', 0.10)
    count, ln, wd = spec['secondaries']
    for i in range(count):                                                                     # de bas en haut : chacune couvre la précédente
        q = i / max(count - 1, 1)
        j = 9.5 + 3.0 * q
        at = np.array([np.interp(j, range(16), line[:, x]) for x in range(3)])
        foot = at + np.array([0, (-0.62 + 0.95 * q) * tall(j), 0]) + n * thick * (0.55 + 0.35 * q)
        C.penne(bag, mat, foot, (-k * close, -math.tan(fall) + 0.10 * q, 1.0), n, ln * u * (0.80 + 0.20 * q), wd * u, tone=tone('s', i, q), bow=0.0, fold=0.22, n=5, point=0.10, bare=0.02, suivre=C.epouser(whole, (0.003 + 0.0021 * layer) * u, hold))
        layer += 1
    count, ln, wd = spec['tertials']
    for i in range(count):                                                                     # et celles-là se ferment sur le dos
        q = i / max(count - 1, 1)
        j = 9.0 - 2.5 * q
        at = np.array([np.interp(j, range(16), line[:, x]) for x in range(3)])
        foot = at + np.array([-k * 0.030 * q * u, (0.42 + 0.62 * q) * tall(j), 0]) + n * thick * (0.8 - 0.9 * q)
        C.penne(bag, mat, foot, (-k * (close + 0.05 * q), 0.02 - 0.05 * q, 1.0), n * (1 - q) + np.array([0, 0.4 + 0.6 * q, 0]), ln * u * (1.0 - 0.10 * q), wd * u, tone=tone('t', i, q), bow=0.0, fold=0.22, n=5, point=spec.get('blunt', 0.12), bare=0.02, suivre=C.epouser(whole, (0.003 + 0.0021 * layer) * u, hold))
        layer += 1
    count, ln, wd = spec['primaries']
    goal = np.asarray(spec['back'], float) * [k, 1, 1]
    for i in range(count):                                                                     # la main repliée, sous les tertiaires
        q = i / max(count - 1, 1)
        foot = end - np.array([0, (0.30 - 0.20 * q) * high[-1] * u, 0]) + n * thick * 0.05 - n * 0.0014 * i * u
        d = L.unit(goal + np.array([0, -0.030 * u * (1 - q), 0]) - foot)
        C.penne(bag, mat, foot, d, L.unit(n * 0.75 + np.array([0, 0.75, 0])), ln * u * (0.62 + 0.38 * q), wd * u, tone=tone('p', i, q), bow=-0.01, fold=0.08, n=4, point=spec.get('point', 0.45), bare=0.02)
    b.bag(piece, bag, angle=75)
    return dressed
