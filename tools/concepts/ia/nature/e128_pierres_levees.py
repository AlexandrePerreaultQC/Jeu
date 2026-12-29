"""128. La pierre levée (1.44 x 3.7 x 0.84 m) et le cristal (2.7 m) des cercles de la forêt. python e128_pierres_levees.py <dossier> [choix] [brouillon]"""
import sys

from scipy.interpolate import LinearNDInterpolator, NearestNDInterpolator

from arbres import *  # noqa: F401,F403
from arbres import np, math  # noqa: F401
from atelier import signe_sur, frise, OR, VIEIL_OR, DORE  # noqa: E402
from objets import coquille, etoile, frise_ronde  # noqa: E402
from pierres import ribbon, rune, spiral  # noqa: E402
from glacier import shard, burst  # noqa: E402

Ch.SOFT.update(fleurs=0.5, tapis=0.6, lierre=0.5, cristal=0.22, glacis=0.5, lisse=0.6)
OU = dict(pierre=0.0, soeur=4.0, cristal=9.0)
Z = np.array((0.0, 0, 1))


def poser(e, nom, faire):
    b = Bag()
    faire(b, e.rng)
    e.separees = True
    e.partie(nom).merge(b, (OU[nom], 0, 0))


class Face:
    """La face avant d'une pierre (ce que rend poser_rocher), pour y graver : point(x, y) et normale(x, y)."""

    def __init__(self, pierre):
        p, n, _ = pierre
        ok = n[:, 2] > 0.12
        self.a, self.b = LinearNDInterpolator(p[ok][:, :2], p[ok][:, 2]), NearestNDInterpolator(p[ok][:, :2], p[ok][:, 2])
        self.p = p

    def z(self, x, y):
        q = self.a(x, y)
        return np.where(np.isnan(q), self.b(x, y), q)

    def pose(self, uv, sur=0.0):
        x, y = np.asarray(uv, float).T
        e = 0.035
        n = unit(np.stack([-(self.z(x + e, y) - self.z(x - e, y)) / (2 * e), -(self.z(x, y + e) - self.z(x, y - e)) / (2 * e), np.ones(len(x))], 1))
        z = ndimage.gaussian_filter1d(self.z(x, y), 0.8) if len(x) > 4 else self.z(x, y)
        return np.stack([x, y, z], 1) + n * sur, n

    def demi(self, y, h=0.10):
        """Le bord gauche et le bord droit à cette hauteur."""
        x = self.p[np.abs(self.p[:, 1] - y) < h][:, 0]
        return x.min(), x.max()


def graver(bag, face_, traits, large=0.022, tint=(0.72, 0.80, 0.88), mat='lisse', creux=(0.10, 0.10, 0.12), pas=0.022):
    """Des sillons sur une pierre : le creux sombre, puis l'arête claire que le ciseau a laissée du côté d'où vient le jour."""
    for q in traits:
        q = np.asarray(q, float)
        s = lengths(q)
        m = max(2, int(s[-1] / pas) + 1)
        q = np.stack([np.interp(np.linspace(0, s[-1], m), s, q[:, k]) for k in (0, 1)], 1)
        P, N = face_.pose(q, 0.004)
        ribbon(bag, 'lisse', P, N, large * 1.9, creux)
        P, N = face_.pose(q + (-0.10 * large, -0.10 * large), 0.0075)
        ribbon(bag, mat, P, N, large, tint)
    return bag


def bande_de_runes(rng, axe, haut, serre=0.92):
    """Des lettres inventées debout sur une ligne (axe : points du plan). Rend des traits."""
    s = lengths(axe)
    d = unit(np.concatenate([np.gradient(axe, axis=0), np.zeros((len(axe), 1))], 1))[:, :2]
    out = []
    for u in np.arange(haut * 0.6, s[-1] - haut * 0.5, haut * serre):
        c = np.array([np.interp(u, s, axe[:, k]) for k in (0, 1)])
        t = unit(np.array([np.interp(u, s, d[:, 0]), np.interp(u, s, d[:, 1]), 0]))[:2]
        up = np.array((-t[1], t[0]))
        for q in rune(rng):
            out.append(np.array([c + t * x * haut + up * (y - 0.5) * haut for x, y in q]))
    return out


def grille(face_, c, haut, large=None, n=9, sur=0.009):
    """Une nappe carrée sur la face (pour un emblème), de gauche à droite puis du haut vers le bas."""
    large = large or haut
    x, y = np.linspace(-large / 2, large / 2, n) + c[0], np.linspace(haut / 2, -haut / 2, n) + c[1]
    X, Y_ = np.meshgrid(x, y, indexing='ij')
    P, _ = face_.pose(np.stack([X.ravel(), Y_.ravel()], 1), sur)
    P = np.stack([X.ravel(), Y_.ravel(), face_.z(X.ravel(), Y_.ravel()) + sur], 1)
    return P.reshape(n, n, 3)


def pied_de_pierre(b, rng, rx, rz, n, case, haut, tint=(0.86, 0.95, 0.82), galets=6, mat='schiste', gris=(0.80, 0.80, 0.80)):
    """Ce qui pousse et traîne au pied."""
    P = autour(rng, n, 1.0, 1.32) * (rx, 1, rz)
    plantes(b, rng, P, case, haut, tint)
    for q in autour(rng, galets, 1.0, 1.5) * (rx, 1, rz):
        size = rng.uniform(0.14, 0.36) * np.array((1.2, 0.7, 1.0))
        p, f = rocher(rng, size, 9, 2, 0.04, None, ((0.8, 0.04),), 0.8, 0.40)
        poser_rocher(b, rng, p, f, q, mat, np.asarray(gris) * rng.uniform(0.85, 1.05), 0.35, rng.uniform(0, 360), 0.05)


# --- 128.1 Les brumes -------------------------------------------------------------------------------------------------------

def _dressee(b, rng, taille, penche, haut, mat, tint, lit=None, strates=None, graine=3, soft=0.25, plans=16, bosses=((0.8, 0.020), (0.22, 0.007)), pied=(0.66, 0.66, 0.58)):
    p, f = rocher(np.random.default_rng(graine), taille, plans, 4, 0.022, strates, bosses, 0.35, 0.62)
    p[:, 1] *= haut / p[:, 1].max()
    larg = np.interp(p[:, 1], (0, haut * 0.3, haut * 0.75, haut), (1.10, 1.06, 0.98, 0.90))                                       # assise en bas, élancée en haut
    p[:, 0] = p[:, 0] * larg + penche * p[:, 1]
    p[:, 2] *= larg
    return poser_rocher(b, rng, p, f, (0, 0, 0), mat, tint, soft, 0, 0.07, pied, lit)


def rune_1(b, rng, grande=True):
    """Une dalle noire penchée ; un serpent gravé en fait le tour, des lettres oubliées dans son corps, un corbeau au milieu."""
    lit = unit(np.array((0.96, 0.10, 0.26)))
    haut = 3.66 if grande else 3.35
    pierre = _dressee(b, rng, (1.62, 4.3, 0.86) if grande else (1.42, 4.0, 0.92), 0.035 if grande else -0.06, haut, 'roc', (0.50, 0.53, 0.60), None, (lit, 7, 0.022), 21 if grande else 34, 0.18)
    F = Face(pierre)
    clair, lueur = (0.66, 0.74, 0.82), (0.44, 0.72, 0.96)
    if grande:
        y = np.linspace(0.62, haut - 0.50, 22)
        g, d = np.array([F.demi(q) for q in y]).T
        g, d = ndimage.gaussian_filter1d(g, 2.5) + 0.25, ndimage.gaussian_filter1d(d, 2.5) - 0.25
        a = np.linspace(np.pi, 0, 15)[1:-1]
        c, r = (g[-1] + d[-1]) / 2, (d[-1] - g[-1]) / 2
        arc_ = np.stack([c + np.cos(a) * r, y[-1] + np.sin(a) * r * 0.62], 1)
        axe = np.concatenate([np.stack([g, y], 1), arc_, np.stack([d, y], 1)[::-1]])
        axe = spline(axe[::3], 90)
        t = unit(np.concatenate([np.gradient(axe, axis=0), np.zeros((90, 1))], 1))[:, :2]
        nn = np.stack([-t[:, 1], t[:, 0]], 1)
        w = 0.085 * np.interp(np.arange(90), (0, 10, 80, 89), (0.45, 1, 1, 1.15))[:, None]
        graver(b, F, [axe + nn * w, axe - nn * w], 0.020, clair)
        graver(b, F, bande_de_runes(rng, axe[5:84], 0.118, 0.98), 0.013, lueur, 'cristal', (0.05, 0.08, 0.12))
        q0, tq = axe[0], spiral(1.35, 30, 0.10)[::-1] * 0.15                                                                       # la queue s'enroule, la tête mord vers le milieu
        graver(b, F, [np.concatenate([axe[:1] + nn[:1] * 0, q0 + (tq - tq[0]) * (1, 1) ])], 0.020, clair)
        m = axe[-1]
        u = np.linspace(0, 1, 16)
        tete = lambda s: np.stack([m[0] - 0.36 * u + 0.02, m[1] - 0.10 * np.sin(u * 3.0) - 0.03 + s * 0.092 * np.sin(np.pi * np.clip(u * 0.86 + 0.14, 0, 1)) ** 0.7], 1)
        graver(b, F, [tete(1), tete(-1)], 0.020, clair)
        graver(b, F, [np.stack([m[0] - 0.13 + 0.026 * np.cos(np.linspace(0, 6.3, 12)), m[1] - 0.09 + 0.026 * np.sin(np.linspace(0, 6.3, 12))], 1)], 0.014, lueur, 'cristal')
        signe_sur(b, 1, 'corbeau', grille(F, (c - 0.01, 2.34), 0.62), (0.74, 0.82, 0.90))
        signe_sur(b, 1, 'triquetra', grille(F, (c - 0.02, 1.52), 0.50), (0.66, 0.74, 0.84))
    else:
        c = sum(F.demi(1.9)) / 2
        for k, x in enumerate((-0.20, 0.10)):
            y = np.linspace(2.75 - 0.10 * k, 0.95 + 0.25 * k, 12)
            graver(b, F, bande_de_runes(rng, np.stack([c + x + 0 * y, y], 1), 0.20, 1.0), 0.019, lueur, 'cristal', (0.05, 0.08, 0.12))
        signe_sur(b, 1, 'serpent', grille(F, (c - 0.02, 0.62), 0.42), (0.66, 0.74, 0.84))
    tapisser(b, pierre, rng, tint=(0.70, 0.75, 0.62), seuil=0.70, epais=0.035, tache=0.8, force=0.34, vers_=(0.25, 1.0, -0.35), graine=7)
    pied_de_pierre(b, rng, 0.85, 0.55, 9, (0, 0, 1), (0.40, 0.72))


def cristal_1(b, rng):
    """Des aiguilles de givre bleu qui ont fendu un bloc noir ; le cœur éclaire la fente."""
    glace = ((0.60, 0.74, 0.92), (0.74, 0.86, 0.98), (0.54, 0.68, 0.88))
    for (x, z), size, cap in (((-0.52, 0.16), (0.95, 1.05, 0.95), 15), ((0.55, -0.12), (0.90, 0.86, 1.0), 120), ((0.10, 0.60), (0.95, 0.55, 0.62), 75), ((0.02, -0.62), (1.0, 0.80, 0.62), -30), ((0.78, 0.52), (0.48, 0.34, 0.44), 40), ((-0.86, 0.66), (0.42, 0.26, 0.36), 200)):
        lit = unit(np.array((0.35, 0.9, 0.2)))
        p, f = rocher(rng, size, 11, 3, 0.022, (lit, 6, 0.03), ((0.8, 0.03),), 0.8, 0.40)
        q = poser_rocher(b, rng, p, f, (x, 0, z), 'schiste', (0.62, 0.64, 0.70), 0.18, cap, 0.08, None, lit)
        tapisser(b, q, rng, tint=(0.66, 0.74, 0.66), seuil=0.76, epais=0.022, tache=0.5, force=0.34)
    shard(b, 'cristal', (0.02, 0.05, 0.02), (0.10, 2.62, -0.06), 0.40, rng, glace[1], 6, 0.34, 0.80, 0.9, 0.42)
    for at, way, r in (((-0.20, 0.10, 0.12), (-0.62, 1.85, 0.30), 0.21), ((0.24, 0.10, 0.08), (0.72, 1.52, 0.34), 0.20), ((0.10, 0.10, -0.24), (0.34, 1.95, -0.62), 0.20), ((-0.16, 0.10, -0.18), (-0.66, 1.25, -0.52), 0.16), ((0.05, 0.10, 0.28), (0.14, 1.12, 0.74), 0.15), ((-0.30, 0.08, 0.02), (-0.98, 0.98, 0.05), 0.12), ((0.34, 0.08, -0.05), (1.02, 0.80, -0.16), 0.12)):
        shard(b, 'cristal', at, way, r, rng, glace[int(rng.integers(3))], 6, 0.36, 0.80, 0.9, 0.42)
    for x, y, z in ((-0.62, 0.62, 0.52), (0.62, 0.56, 0.36), (0.28, 0.36, 0.86), (-0.78, 0.44, -0.28), (0.55, 0.52, -0.55)):
        burst(b, 'cristal', (x, y * 0.72, z), 0.46, rng, 7, glace[0], unit(np.array((x, 0.9, z))), 0.7, 0.13)
    b.halos.append([0, 1.25, 0, '7fb8ff', 2.4])
    b.lights.append([0, 1.10, 0.0, '78b4ff', 9.0, 1.7])
    b.pools.append([0, 0, 0, '78b4ff', 3.6, 0.26])
    plantes(b, rng, autour(rng, 7, 1.15, 1.45), 0, (0.30, 0.50), (0.76, 0.90, 0.92))


# --- 128.2 Les bourgs -------------------------------------------------------------------------------------------------------

def borne_2(b, rng, grande=True):
    """Un pilier taillé de main de maître, coiffé comme une tour : socle, montants moulurés, médaillon, frises, bandeau de laiton, couronne de créneaux."""
    haut = 3.66 if grande else 3.22
    pierre, sombre = (0.90, 0.88, 0.84), (0.74, 0.72, 0.68)
    w, d = 0.46, 0.355
    dalle(b, rng, w * 1.42, d * 1.18 + 0.03, -0.2, 0.22, sombre)
    dalle(b, rng, w * 1.24, d * 1.08 + 0.03, 0.22, 0.40, pierre)
    y1 = haut - 0.62
    k1 = 0.90                                                                                                                      # le fût, un peu plus mince en haut
    fut(b, rng, w, d, 0.40, y1, k1, pierre)
    for y, k, h in ((y1, 1.02, 0.07), (y1 + 0.07, 1.16, 0.08), (y1 + 0.15, 1.30, 0.17)):                                              # l'encorbellement, puis les créneaux
        dalle(b, rng, w * k, d * k + 0.02 * (k - 1), y, y + h, pierre, 0.02)
    yc, W, D = y1 + 0.32, w * 1.30, d * 1.30 + 0.006
    for sx in (-1, 0, 1):
        for sz in (-1, 0, 1):
            if sx == 0 and sz == 0:
                continue
            m = Bag()
            dalle(m, rng, 0.135 if sx else 0.115, 0.115 if sz else 0.095, 0.0, 0.20, pierre, 0.02)
            b.merge(m, (sx * (W - 0.135), yc, sz * (D - 0.115)))
    dalle(b, rng, W - 0.2, D - 0.18, yc, yc + 0.045, sombre, 0.01)
    L = lambda y: float(np.interp(y, (0.40, y1), (1.0, k1)))
    cy = y1 - 0.50
    for ang in range(4):                                                                                                          # les quatre faces
        m = turn(90 * ang)
        lw, ld = (w, d) if ang % 2 == 0 else (d, w)
        f = Bag()
        F = lambda y: ld * L(y) + 0.001
        r = min(lw * 0.80, 0.33)
        c = Bag()
        medaillon(c, rng, (0, 0, 0), r, 1, pierre)
        signe_sur(c, 2, 'tour' if ang % 2 == 0 else 'cles', np.array([[(x * r * 0.76, y * r * 0.76, 0.030) for y in (1, 0, -1)] for x in np.linspace(-1, 1, 3)]), DORE)
        f.merge(c, (0, cy, F(cy)))
        for y, nom, h in ((cy - 0.50, 'arcs', 0.15), (0.62, 'merlons', 0.13)):
            frise(f, 2, nom, (-lw * L(y) * 0.80, y, F(y)), (lw * L(y) * 0.80, y, F(y)), (0, 0, 1), h, (0.98, 0.95, 0.88), retrait=0.010)
        g, hh = lw * 0.74, cy - 0.64
        P = np.array([(-g, 1.16, F(1.16)), (-g * 0.97, hh, F(hh)), (g * 0.97, hh, F(hh)), (g, 1.16, F(1.16)), (-g, 1.16, F(1.16))])                 # un panneau creusé
        for a_, b_ in zip(P[:-1], P[1:]):
            tube(f, 'taille', np.array((a_, b_)), 0.022, 6, tint=np.asarray(pierre) * 1.02)
        if ang == 0:
            q0 = (1.16 + hh) / 2
            signe_sur(f, 2, 'balance' if grande else 'soleil', np.array([[(x * 0.27, q0 + y * 0.27, F(q0 + y * 0.27) + 0.006) for y in (1, 0, -1)] for x in np.linspace(-1, 1, 3)]), (0.40, 0.36, 0.30))
        b.merge(f, matrix=m)
    y = 0.98
    bandeau(b, rng, w * L(y), d * L(y), y, 0.085)
    boule(b, 'laiton', (0, yc + 0.17, 0), 0.135, OR, 16, 10)
    tournage(b, 'laiton', [(0.12, yc + 0.03), (0.09, yc + 0.06), (0.07, yc + 0.10)], (0, 0, 0), UP, 14, VIEIL_OR, rng)
    lierre_plat(b, rng, w, d, 1.75 if grande else 1.2)
    tufts(b, autour(rng, 46, 1.0, 1.25) * (0.80, 1, 0.56), (0.18, 0.36), rng, tint=(0.95, 0.96, 0.84))
    plantes(b, rng, autour(rng, 7, 1.0, 1.3) * (0.85, 1, 0.62), (4, 5), (0.34, 0.52))


def fut(b, rng, w, d, y0, y1, k, tint, c=0.045):
    """Un fût carré qui s'affine, ses arêtes abattues."""
    ring = lambda y, e: np.array([(sx * (w * e - (c if q else 0)), y, sz * (d * e - (0 if q else c))) for sx, sz, q in ((-1, 1, 1), (1, 1, 1), (1, 1, 0), (1, -1, 0), (1, -1, 1), (-1, -1, 1), (-1, -1, 0), (-1, 1, 0))])
    ys = np.linspace(y0, y1, 8)
    v = np.vstack([ring(y, 1 + (k - 1) * (y - y0) / (y1 - y0)) for y in ys])
    j = np.arange(8)
    n = (j + 1) % 8
    f = np.concatenate([np.concatenate([np.stack([r * 8 + j, r * 8 + n, r * 8 + 8 + n], 1), np.stack([r * 8 + j, r * 8 + 8 + n, r * 8 + 8 + j], 1)]) for r in range(7)])
    g = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    f = np.where((np.sum(g * (v[f].mean(1) * (1, 0, 1)), 1) < 0)[:, None], f[:, ::-1], f)
    p = v[f].reshape(-1, 3)
    col = np.asarray(tint) * (0.84 + 0.16 * step(0.4, 1.5, p[:, 1]))[:, None] * (1 + 0.05 * wave(p, 0.7, 5))[:, None]
    return b.boxed('taille', p, np.arange(len(p)).reshape(-1, 3), np.clip(col, 0, 1), 0.0, rng)


def dalle(b, rng, w, d, y0, y1, tint, c=0.03):
    """Un bloc droit aux arêtes abattues."""
    x = np.array([(-w, -d), (w, -d), (w, d), (-w, d)], float)
    lo = np.column_stack([x[:, 0], np.full(4, y0), x[:, 1]])
    mi = np.column_stack([x[:, 0], np.full(4, y1 - c), x[:, 1]])
    k = np.sign(x) * c
    hi = np.column_stack([x[:, 0] - k[:, 0], np.full(4, y1), x[:, 1] - k[:, 1]])
    v = np.vstack([lo, mi, hi])
    f = []
    for q in range(4):
        n = (q + 1) % 4
        for o in (0, 4):
            f += [(o + q, o + 4 + q, o + n), (o + n, o + 4 + q, o + 4 + n)]
    f += [(8, 10, 9), (8, 11, 10)]
    f = np.array(f)
    g = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    out = np.sum(g * (v[f].mean(1) - (0, (y0 + y1) / 2, 0)), 1)
    f = np.where((out < 0)[:, None], f[:, ::-1], f)
    return b.boxed('taille', v, f, tints(rng, tint, 0.03, 0.01), 0.0, rng)


def medaillon(b, rng, at, r, s, tint):
    """Un disque creusé, son bourrelet, son fond sombre."""
    a = np.linspace(0, 2 * np.pi, 33)
    ring = np.stack([np.cos(a) * r, np.sin(a) * r, 0 * a], 1) + at
    tube(b, 'taille', ring, 0.032, 7, tint=np.asarray(tint) * 1.03, caps=False)
    v = np.vstack([ring[:-1] + (0, 0, s * 0.010), [np.asarray(at) + (0, 0, s * 0.012)]])
    f = np.array([(i, (i + 1) % 32, 32) for i in range(32)])
    f = f if s > 0 else f[:, ::-1]
    b.boxed('ardoise', v, f, (0.52, 0.56, 0.66), 0.0, rng)
    tube(b, 'laiton', np.stack([np.cos(a) * r * 0.86, np.sin(a) * r * 0.86, 0 * a], 1) + at + (0, 0, s * 0.016), 0.010, 5, tint=OR, caps=False)


def bandeau(b, rng, w, d, y, h):
    """Une ceinture de laiton autour de la pierre, ses rivets."""
    e = 0.012
    P = np.array([(-w - e, y, d + e), (w + e, y, d + e), (w + e, y, -d - e), (-w - e, y, -d - e)])
    for q in range(4):
        a, c = P[q], P[(q + 1) % 4]
        n = unit(np.cross(UP, c - a)) * (1, 1, 1)
        n = n if n @ ((a + c) / 2 - (0, y, 0)) > 0 else -n
        up = UP * h / 2
        v = np.array((a - up, c - up, c + up, a + up))
        f = np.array(((0, 1, 2), (0, 2, 3)))
        if np.cross(v[1] - v[0], v[2] - v[0]) @ n < 0:
            f = f[:, ::-1]
        L = np.linalg.norm(c - a)
        b.add('laiton', v, f, np.array(((0, 0), (L, 0), (L, h), (0, h))) / 0.6, VIEIL_OR, np.broadcast_to(n, (4, 3)))
        for s in (-1, 1):
            tube(b, 'laiton', np.array((a + up * s, c + up * s)), 0.009, 5, tint=OR)
        for u in np.linspace(0.08, 0.92, max(2, int(L / 0.18))):
            boule(b, 'laiton', a + (c - a) * u + n * 0.004, 0.015, OR, 7, 4, 0.7, n)


def lierre_plat(b, rng, w, d, haut):
    """Un pied de lierre qui monte sur le côté gauche et déborde sur la face."""
    for _ in range(34):
        u, v = rng.random() ** 1.1 * haut, rng.random()
        k = 1 - u / haut
        if v < 0.55:
            o, n = np.array((-w - 0.015, 0.05 + u, d * (0.95 - 1.7 * rng.random()))), np.array((-1.0, 0.15, 0.1))
        else:
            o, n = np.array((-w + 0.52 * k * rng.random(), 0.05 + u * 0.92, d + 0.015)), np.array((0.1, 0.15, 1.0))
        L = rng.uniform(0.26, 0.42)
        rameaux(b, 'lierre', [o + n * 0.02], [UP + rng.normal(0, 0.45, 3)], [n + rng.normal(0, 0.18, 3)], [L], [int(rng.integers(2, 4))], [tints(rng, (0.92, 0.98, 0.84), 0.10, 0.03)], [n + UP * 0.4], 2, 1.0, rng=rng)


def cristal_2(b, rng):
    """Un grand cristal d'ambre taillé à facettes, tenu par trois griffes de laiton sur un socle rond sculpté."""
    ambre = ((0.96, 0.80, 0.56), (1.0, 0.88, 0.68), (0.92, 0.72, 0.48))
    P = [(0.96, -0.15), (0.96, 0.16), (0.90, 0.20), (0.84, 0.22), (0.78, 0.30), (0.76, 0.52), (0.80, 0.58), (0.86, 0.62), (0.86, 0.70), (0.80, 0.735), (0.0, 0.735)]
    tournage(b, 'taille', P, (0, 0, 0), UP, 28, (0.90, 0.88, 0.84), rng)
    frise_ronde(b, 2, 'arcs', lambda y: 0.775, 0.34, 0.50, (0.98, 0.95, 0.88), 48, 0.010)
    a = np.linspace(0, 2 * np.pi, 41)
    for r, y in ((0.865, 0.66), (0.90, 0.18)):
        tube(b, 'laiton', np.stack([np.cos(a) * r, 0 * a + y, np.sin(a) * r], 1), 0.013, 6, tint=OR, caps=False)

    def taille_(at, haut, r, cotes, tint, cap=0.0, lean=(0, 0)):
        """Un prisme régulier : le pied en pointe, une ceinture, une couronne à deux rangs de facettes."""
        c = np.arange(cotes) * 2 * np.pi / cotes + cap
        c2 = c + np.pi / cotes
        rows = [(c * 0, 0.0, 0.0), (c, 0.16, 0.86), (c, 0.24, 1.0), (c, 0.70, 0.94), (c2, 0.82, 0.70), (c, 0.93, 0.34), (c * 0, 1.0, 0.0)]
        V, Fs = [np.array([[0.0, 0.0, 0.0]])], []
        for ang, h, k in rows[1:-1]:
            V.append(np.stack([np.cos(ang) * r * k, np.full(cotes, h * haut), np.sin(ang) * r * k], 1))
        V.append(np.array([[0.0, haut, 0.0]]))
        v = np.vstack(V)
        j = np.arange(cotes)
        n = (j + 1) % cotes
        o = lambda q: 1 + q * cotes
        Fs.append(np.stack([np.zeros(cotes, int), o(0) + j, o(0) + n], 1))
        for q in range(4):
            Fs += [np.stack([o(q) + j, o(q + 1) + j, o(q) + n], 1), np.stack([o(q) + n, o(q + 1) + j, o(q + 1) + n], 1)]
        Fs.append(np.stack([o(4) + j, np.full(cotes, len(v) - 1), o(4) + n], 1))
        f = np.concatenate(Fs)
        v = v + np.outer(v[:, 1], (lean[0], 0, lean[1]))
        g = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
        ax = np.outer(v[f].mean(1)[:, 1], (lean[0], 1, lean[1]))
        f = np.where((np.sum(g * (v[f].mean(1) - ax + (0, 0, 0)), 1) + np.where(v[f].mean(1)[:, 1] > haut * 0.9, g[:, 1], 0) < 0)[:, None], f[:, ::-1], f)
        q = v[f.ravel()] + at
        k = np.repeat(rng.uniform(0.78, 1.10, len(f)), 3)
        col = np.asarray(tint) * (0.50 + 0.62 * step(0, 0.9, v[f.ravel()][:, 1] / haut))[:, None] * k[:, None]
        b.boxed('cristal', q, np.arange(len(q)).reshape(-1, 3), np.clip(col, 0, 1), 0.0, rng)

    taille_((0, 0.62, 0), 2.08, 0.40, 8, ambre[0], 0.2)
    for ang, h, r in ((0.6, 0.80, 0.150), (1.65, 1.05, 0.165), (2.75, 0.72, 0.140), (3.7, 0.95, 0.160), (4.8, 0.78, 0.145), (5.75, 1.00, 0.160)):
        d = np.array((math.cos(ang), 0, math.sin(ang)))
        taille_(d * 0.46 + UP * 0.64, h, r, 6, ambre[int(rng.integers(3))], ang, (d[0] * 0.30, d[2] * 0.30))
    for k in range(3):                                                                                                          # trois griffes
        ang = 0.55 + k * 2 * np.pi / 3
        d = np.array((math.cos(ang), 0, math.sin(ang)))
        path = spline(np.array([d * 0.72 + UP * 0.70, d * 0.74 + UP * 1.05, d * 0.60 + UP * 1.42, d * 0.445 + UP * 1.62, d * 0.375 + UP * 1.86]), 16)
        tube(b, 'laiton', path, np.linspace(0.045, 0.018, 16), 8, tint=OR)
        boule(b, 'laiton', path[-1], 0.034, OR, 10, 7)
        boule(b, 'laiton', path[0] + UP * 0.02, 0.072, VIEIL_OR, 12, 7, 0.6)
    ring = np.stack([np.cos(a) * 0.405, 0 * a + 1.62, np.sin(a) * 0.405], 1)
    tube(b, 'laiton', ring, 0.020, 7, tint=OR, caps=False)
    b.halos.append([0, 1.7, 0, 'ffb458', 2.2])
    b.lights.append([0, 1.6, 0.0, 'ffae58', 9.0, 1.7])
    b.pools.append([0, 0, 0, 'ffae58', 3.6, 0.26])
    tufts(b, autour(rng, 60, 0.98, 1.25), (0.16, 0.34), rng, tint=(0.95, 0.96, 0.84))
    plantes(b, rng, autour(rng, 8, 1.05, 1.35), (4, 5), (0.30, 0.46))


# --- 128.3 La côte ----------------------------------------------------------------------------------------------------------

def percee_3(b, rng, grande=True):
    """Une pierre pâle que la mer a percée ; des spirales et une baleine gravées avant les bourgs, des balanes au pied, des offrandes de pêcheurs."""
    haut = 3.62 if grande else 3.1
    n, m = 76, 26
    th = np.linspace(0, 2 * np.pi, n + 1)
    c = np.array((0.02, haut * 0.665)) if grande else np.array((-0.03, haut * 0.70))
    ph = np.random.default_rng(5 if grande else 9).uniform(0, 6.28, 6)
    lisse_ = lambda a: 1 + 0.045 * np.sin(2 * a + ph[0]) + 0.030 * np.sin(3 * a + ph[1]) + 0.016 * np.sin(5 * a + ph[2])
    trou = (0.27 if grande else 0.20) * (1 + 0.10 * np.sin(2 * th + ph[3]) + 0.05 * np.sin(3 * th + ph[4]))
    dx, dy = np.sin(th), np.cos(th)                                                                                              # 0 : vers le haut
    demi_l = 0.70 if grande else 0.60

    def bord(x, y):                                                                                                               # le contour : une amande, large aux deux tiers, coupée au sol
        t = np.clip(y / haut, 0, 1)
        w = demi_l * np.interp(t, (0, 0.12, 0.35, 0.60, 0.80, 0.92, 1.0), (0.80, 0.78, 0.86, 1.0, 0.90, 0.62, 0.0))
        return np.abs(x) < w

    R = np.zeros(n + 1)
    for i in range(n + 1):
        lo, hi = 0.2, 4.0
        for _ in range(30):
            mid_ = (lo + hi) / 2
            x, y = c[0] + dx[i] * mid_, c[1] + dy[i] * mid_
            ok = y > -0.35 and (bord(x, max(y, 0.0)) if y < haut else False)
            lo, hi = (mid_, hi) if ok else (lo, mid_)
        R[i] = lo
    R = ndimage.gaussian_filter1d(R[:-1], 1.3, mode='wrap')
    R = np.append(R, R[0]) * lisse_(th)
    a = np.linspace(0, 2 * np.pi, m + 1)
    ca, sa = np.cos(a), np.sin(a)
    k = 0.5 - 0.5 * np.sign(ca) * np.abs(ca) ** 0.72                                                                              # 0 : au bord du trou, 1 : au bord de la pierre
    rad = trou[:, None] + (R - trou)[:, None] * k[None]
    X, Y_ = c[0] + dx[:, None] * rad, c[1] + dy[:, None] * rad
    ep = 0.36 * np.interp(np.clip(Y_ / haut, 0, 1), (0, 0.3, 0.7, 1.0), (1.08, 1.0, 0.86, 0.60))
    Z_ = np.sign(sa)[None] * np.abs(sa)[None] ** 0.62 * ep
    P = np.stack([X, Y_, Z_], -1)
    q = P.reshape(-1, 3)
    amp = 0.030 * wave(q, 0.9, 31) + 0.018 * wave(q, 0.30, 32) + 0.006 * wave(q, 0.10, 33)
    N = unit(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)))
    if N[0, m // 4] @ Z < 0:
        N = -N
    P = P + N * amp.reshape(P.shape[:2])[..., None]
    P[-1], P[:, -1] = P[0], P[:, 0]
    v = P[:-1, :-1].reshape(-1, 3)
    ii, jj = np.meshgrid(np.arange(n), np.arange(m), indexing='ij')
    id_ = lambda i, j: (i % n) * m + j % m
    f = np.concatenate([np.stack([id_(ii, jj), id_(ii + 1, jj), id_(ii + 1, jj + 1)], -1).reshape(-1, 3), np.stack([id_(ii, jj), id_(ii + 1, jj + 1), id_(ii, jj + 1)], -1).reshape(-1, 3)])
    g = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    if np.sum(g * N[:-1, :-1].reshape(-1, 3)[f[:, 0]]) < 0:
        f = f[:, ::-1]
    v[:, 0] += 0.045 * v[:, 1] * (1 if grande else -1)
    pierre = poser_rocher(b, rng, v, f, (0, 0, 0), 'granit', (0.92, 0.94, 0.96), 0.85, 0, 0.05, (0.62, 0.66, 0.58))
    F = Face(pierre)
    pen = lambda y: 0.045 * y * (1 if grande else -1)
    ocre, blanc = (0.60, 0.30, 0.22), (0.96, 0.95, 0.90)
    traits = []
    if grande:
        for (x, y), r, tours, s in (((-0.24, 1.42), 0.20, 2.4, 1), ((0.24, 1.36), 0.18, 2.2, -1), ((0.0, 1.06), 0.13, 1.8, 1)):       # trois spirales qui se tiennent
            traits.append(spiral(tours, 46, 0.08) * (s * r, r) + (x + pen(y), y))
        x = np.linspace(-0.42, 0.42, 40)
        for k_ in range(3):
            traits.append(np.stack([x + pen(0.55), 0.62 - 0.085 * k_ + 0.030 * np.sin(x * 22 + k_)], 1))
        r_ = np.linspace(0, 2 * np.pi, 50)
        for e_ in (0.105, 0.165):
            traits.append(np.stack([c[0] + pen(c[1]) + np.sin(r_) * (0.27 + e_), c[1] + np.cos(r_) * (0.27 + e_) * 1.02], 1))
        for q in np.linspace(0, 2 * np.pi, 18, endpoint=False):                                                                    # le soleil autour du trou
            traits.append(np.array([(c[0] + pen(c[1]) + math.sin(q) * r1, c[1] + math.cos(q) * r1) for r1 in (0.455, 0.53)]))
        graver(b, F, traits, 0.026, ocre, 'lisse', (0.30, 0.22, 0.20))
    else:
        signe_sur(b, 3, 'baleine', grille(F, (pen(1.45), 1.45), 0.80, 0.80), (0.56, 0.30, 0.24))
        x = np.linspace(-0.40, 0.40, 40)
        graver(b, F, [np.stack([x + pen(0.9), 0.95 - 0.09 * k_ + 0.032 * np.sin(x * 20 + k_)], 1) for k_ in range(3)], 0.026, ocre, 'lisse', (0.30, 0.22, 0.20))
    if grande:                                                                                                                      # une corde passée dans le trou, ses offrandes
        lo = c + (pen(c[1]), 0)
        yb = float(lo[1] - 0.27)
        pts = np.array([(lo[0] + 0.10, yb - 0.62, F.z(lo[0] + 0.10, yb - 0.62) + 0.03), (lo[0] + 0.09, yb - 0.25, F.z(lo[0] + 0.09, yb - 0.25) + 0.022), (lo[0] + 0.08, yb - 0.02, 0.34), (lo[0] + 0.07, yb + 0.035, 0.12), (lo[0] + 0.07, yb + 0.035, -0.12), (lo[0] + 0.07, yb - 0.05, -0.36), (lo[0] + 0.06, yb - 0.7, -0.42)])
        tube(b, 'corde', spline(pts, 40), 0.018, 7, tint=(0.84, 0.78, 0.64))
        boule(b, 'verre', pts[0] - UP * 0.10 + Z * 0.05, 0.105, (0.44, 0.72, 0.64), 14, 9)
        for ax in (0.0, 1.05, 2.1):
            w = np.linspace(0, 2 * np.pi, 15)
            side = np.array((math.cos(ax), 0, math.sin(ax)))
            tube(b, 'corde', pts[0] - UP * 0.10 + Z * 0.05 + (np.cos(w)[:, None] * side + np.sin(w)[:, None] * UP) * 0.110, 0.0055, 4, tint=(0.84, 0.78, 0.66))
        for k_, (x, y) in enumerate(((0.02, 0.30), (0.17, 0.24), (0.07, 0.42))):
            coquille(b, pts[0] + (x - 0.03, y, 0.02), (0.1, -0.2, 1), 0.050, tint=(0.94, 0.88, 0.80))
    bas = pierre[0][(pierre[0][:, 1] > 0.02) & (pierre[0][:, 1] < 0.62)]
    nb = pierre[1][(pierre[0][:, 1] > 0.02) & (pierre[0][:, 1] < 0.62)]
    for c0 in rng.integers(0, len(bas), 12):                                                                                      # balanes, par bancs
        d2 = np.linalg.norm(bas - bas[c0], axis=1)
        for i in rng.permutation(np.flatnonzero(d2 < 0.24))[:16]:
            o = bas[i] + rng.normal(0, 0.030, 3) * (1 - np.abs(nb[i]))
            k_ = rng.uniform(0.010, 0.022)
            tournage(b, 'os', [(k_, -0.012), (k_ * 0.72, k_ * 0.8), (k_ * 0.40, k_ * 1.05), (0.001, k_ * 0.80)], o, nb[i], 6, tints(rng, (0.92, 0.91, 0.87), 0.08))
    plantes(b, rng, autour(rng, 9, 1.0, 1.3) * (0.80, 1, 0.55), (6, 6, 7), (0.40, 0.72), vers_=(0.15, 0, 0))
    for q in autour(rng, 5, 1.05, 1.5) * (0.85, 1, 0.6):
        p, f = rocher(rng, rng.uniform(0.16, 0.34) * np.array((1.2, 0.7, 1.0)), 9, 2, 0.08, None, ((0.8, 0.04),), 0.8, 0.40)
        poser_rocher(b, rng, p, f, q, 'granit', (0.86, 0.88, 0.90), 0.9, rng.uniform(0, 360), 0.05)
    coquille(b, (0.62, 0.02, 0.62), UP, 0.075, tint=(0.94, 0.88, 0.80))
    etoile(b, (-0.66, 0.014, 0.58), 0.085, 30, UP, (0.62, 0.40, 0.32))


def cristal_3(b, rng):
    """Du verre que la mer a poli : des colonnes rondes, vertes et bleues, fondues ensemble, sur un socle de balanes et de coquillages."""
    tons = ((0.56, 0.80, 0.73), (0.68, 0.89, 0.82), (0.52, 0.72, 0.78), (0.78, 0.93, 0.85))

    def colonne(at, haut, r, tint, lean=(0, 0), graine=1):
        n, m = 15, 20
        t = np.linspace(0, 1, m)
        prof = np.interp(t, (0, 0.10, 0.35, 0.70, 0.88, 0.96, 1.0), (1.05, 1.08, 1.0, 0.82, 0.62, 0.36, 0.02))
        prof = ndimage.gaussian_filter1d(prof, 1.0) * np.interp(t, (0.97, 1), (1, 0.05))
        a = np.linspace(0, 2 * np.pi, n + 1)
        g = np.random.default_rng(graine)
        f1, f2 = g.uniform(0, 6.28, 2)
        P = np.stack([np.stack([np.cos(a) * r * k * (1 + 0.09 * np.cos(3 * a + f1 + 2.0 * u) + 0.05 * np.cos(5 * a + f2 - 1.5 * u)), np.full(n + 1, u * haut), np.sin(a) * r * k * (1 + 0.09 * np.sin(3 * a + f1 + 2.0 * u))], 1) for u, k in zip(t, prof)])
        P[..., 0] += lean[0] * P[..., 1] + 0.05 * r * np.sin(P[..., 1] * 3 + f1)
        P[..., 2] += lean[1] * P[..., 1] + 0.05 * r * np.cos(P[..., 1] * 3 + f2)
        P = P + np.asarray(at, float)
        N = unit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)))
        N[-1] = UP
        if N[3, 0] @ (P[3, 0] - P[3].mean(0)) < 0:
            N = -N
        uv = np.stack(np.broadcast_arrays(np.linspace(0, 1, n + 1)[None] * 0.34, t[:, None] * haut * 0.13), -1)
        c = np.asarray(tint) * np.interp(t, (0, 0.25, 0.75, 1), (0.42, 0.72, 1.0, 1.10))[:, None, None] * g.uniform(0.94, 1.06, (m, 1, 1))
        flip = np.cross(P[1, 0] - P[0, 0], P[0, 1] - P[0, 0]) @ N[0, 0] > 0
        grid(b, 'cristal', P, uv, np.clip(np.broadcast_to(c, P.shape), 0, 1), N, flip)

    colonne((0, 0, 0), 2.66, 0.44, tons[1], (0.03, 0.0), 1)
    for k, (x, z, h, r, lx, lz) in enumerate(((0.50, 0.20, 1.80, 0.30, 0.08, 0.05), (-0.46, 0.16, 1.46, 0.29, -0.10, 0.05), (0.10, -0.46, 1.95, 0.29, 0.03, -0.09), (0.16, 0.52, 0.98, 0.25, 0.02, 0.10), (-0.32, -0.42, 1.10, 0.25, -0.09, -0.09), (0.62, -0.30, 0.82, 0.22, 0.12, -0.04), (-0.62, 0.46, 0.62, 0.19, -0.10, 0.10), (0.62, 0.58, 0.50, 0.17, 0.10, 0.10))):
        colonne((x, 0, z), h, r, tons[k % 4], (lx, lz), 10 + k)
    for size, at, cap in (((0.75, 0.42, 0.60), (-0.62, 0, -0.10), 20), ((0.70, 0.36, 0.60), (0.46, 0, 0.84), 70), ((0.62, 0.38, 0.55), (0.86, 0, 0.02), 130), ((0.62, 0.34, 0.55), (-0.22, 0, 0.86), -20), ((0.7, 0.36, 0.6), (-0.10, 0, -0.86), 10)):
        p, f = rocher(rng, size, 12, 3, 0.08, None, ((0.8, 0.05), (0.3, 0.02)), 0.85, 0.40)
        q = poser_rocher(b, rng, p, f, at, 'granit', (0.74, 0.78, 0.80), 0.9, cap, 0.05, (0.66, 0.70, 0.62))
        haut_ = q[0][(q[0][:, 1] > 0.06)]
        nn = q[1][(q[0][:, 1] > 0.06)]
        for i in rng.integers(0, len(haut_), 26):
            k_ = rng.uniform(0.010, 0.022)
            tournage(b, 'os', [(k_, -0.010), (k_ * 0.72, k_ * 0.8), (k_ * 0.40, k_ * 1.05), (0.001, k_ * 0.80)], haut_[i] + rng.normal(0, 0.012, 3), nn[i], 6, tints(rng, (0.92, 0.91, 0.87), 0.08))
    for at, k_ in (((-0.55, 0.36, 0.22), 0.10), ((0.58, 0.32, 0.92), 0.085), ((0.10, 0.02, 1.16), 0.09), ((-0.86, 0.02, 0.60), 0.08), ((1.02, 0.02, 0.46), 0.08)):
        coquille(b, at, (rng.normal(0, 0.3), 1, 0.4), k_, tint=((0.94, 0.88, 0.80), (0.90, 0.82, 0.78), (0.84, 0.86, 0.88))[int(rng.integers(3))])
    etoile(b, (0.30, 0.37, 0.86), 0.10, 30, (0.1, 1, 0.3), (0.62, 0.40, 0.32))
    etoile(b, (-0.98, 0.014, 0.10), 0.085, 70, UP, (0.56, 0.36, 0.34))
    b.halos.append([0, 1.3, 0, '6fe8cc', 2.4])
    b.lights.append([0, 1.2, 0.0, '70e6cc', 9.0, 1.7])
    b.pools.append([0, 0, 0, '70e6cc', 3.6, 0.26])
    plantes(b, rng, autour(rng, 7, 1.15, 1.45), 6, (0.36, 0.62), vers_=(0.15, 0, 0))


def _tous(p, c):
    def faire(e):
        poser(e, 'pierre', p)
        poser(e, 'soeur', lambda b, rng: p(b, rng, False))
        poser(e, 'cristal', c)
    return faire


CHOIX = {'numero': 128, 'element': "Les pierres levées et leur cristal", 'boite': (12.0, 3.7, 2.4), 'choix': {
    1: {'titre': 'Les pierres au serpent', 'texte': "dalles noires et moussues, serpent gravé, lettres bleues, cristal de givre", 'fait': _tous(rune_1, cristal_1)},
    2: {'titre': 'Les piliers des bourgs', 'texte': "pierre taillée, créneaux, médaillon à la tour, laiton, cristal d'ambre sur socle", 'fait': _tous(borne_2, cristal_2)},
    3: {'titre': 'Les pierres percées', 'texte': "pierres pâles trouées par la mer, spirales ocre, cristal de verre poli", 'fait': _tous(percee_3, cristal_3)}}}

HOMME = ['villager', 1.35, 0.7, 34, 3, '']


def cercle(k, n=8, r=6.6):
    """Le cercle, comme le jeu le pose : les pierres regardent le cristal."""
    out = []
    for i in range(n):
        a = 2 * np.pi * (i + 0.5) / n + math.radians(14)
        nom = 'soeur' if i % 2 else 'pierre'
        dx, dz = math.sin(a), math.cos(a)
        s = 0.88 + 0.24 * ((i * 0.618) % 1)
        turn = a + np.pi                                                                     # la face gravée vers le centre
        ox, oz = OU[nom] * s * math.cos(turn), -OU[nom] * s * math.sin(turn)                 # la partie n'est pas à l'origine du modèle
        out.append([f'/tmp/w/128/128-{k}.json', dx * r - ox, 0, dz * r - oz, math.degrees(turn), [q for q in OU if q != nom], s])
    return out


def rang(k):
    seul = lambda nom, y, half, large=1.0, **o: {'scene': 2, 'cap': 22, 'plongee': 3, 'look': [0, y, 0], 'half': half, 'lentille': 26, 'sans': [q for q in OU if q != nom], 'glisse': [-OU[nom], 0, 0], 'large': large, **o}
    return [(780, [seul('pierre', 1.86, 2.1, 0.86, gens=[HOMME]), seul('pierre', 1.75, 1.25, 0.86, cap=8, soleil=48), seul('cristal', 1.40, 1.75, 0.90, gens=[['villager', 1.65, 0.6, 34, 3, '']])]),
            (560, [seul('cristal', 1.75, 3.1, 1.75, nuit=1, plongee=7, cap=14, avec=cercle(k)), seul('soeur', 1.72, 2.0, 0.87, cap=-24)])]


VUES = {'jeu': {'decor': 'campagne:standing_stone', 'cap': 28, 'plongee': 6}, 'groupe': [('r0_0', 0.5), ('r0_2', 0.5)], 'rangs': rang(1)}
for _k in (2, 3):
    CHOIX['choix'][_k]['vues'] = {'rangs': rang(_k)}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
