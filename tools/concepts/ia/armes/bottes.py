"""Les patrons des bottes proposées (70 à 72), dans le repère du genou droit : cheville à y = -0,335, sol à -0,412, bout du pied vers -z,
dehors vers +x. Pièces : « botte », la tige, qui suit le tibia, et « pied », qui tourne à la cheville (mêmes places que botte_N et pied_botte_N du jeu)."""
from armure import *  # noqa: F401,F403
from teintes import *  # noqa: E402,F401,F403
from scipy.ndimage import gaussian_filter  # noqa: E402
import arsenal as W  # noqa: E402
import chaussures as C  # noqa: E402
import dessin as De  # noqa: E402

CHEVILLE, SOL = C.ANKLE, C.GROUND
BAS = '/tmp/w/corps_bas/corps'                                             # le corps d'essai en chaussettes (corps.py … bas)
AXE = np.array([0.001, 0.0, 0.013])                                       # le milieu de la tige
PROFIL = ((-0.335, -0.300, -0.262, -0.225, -0.180, -0.130, -0.085), (0.0465, 0.0475, 0.0540, 0.0610, 0.0675, 0.0715, 0.0750))


class Botte:
    """Une botte de cuir sculptée. haut : le bord de la tige ; tige(y, angle, écart) et dessus(z, angle, écart) : sa surface, à la jambe
    (0 devant, + dehors) et sur le pied (0 dessus, + dehors)."""

    def __init__(self, haut=-0.150, profil=PROFIL, step=0.0019, taille=None, **more):
        f = C.field('botte', haut - SOL, step=step, **{'sole': 0.010, 'heel': 0.006, 'loose': 0.003, **more})
        X_, Y_, Z_ = np.meshgrid(*f.ax, indexing='ij', sparse=True)            # le dessus du pied, lissé : la grille y laissait des crans
        w = L.step(-0.02, -0.05, Z_) * L.step(SOL + 0.022, SOL + 0.034, Y_)
        f.d = (f.d + (gaussian_filter(f.d, 1.3) - f.d) * w).astype(F)
        ys = np.asarray(profil[0], float)
        for dz in (-0.0085, 0.0040):                                           # la jambe avance vers le genou, le mollet reste derrière
            f.path([(AXE[0], y, AXE[2] + dz * L.step(-0.27, -0.16, y)) for y in ys], profil[1], 0.012, 24)
        self.f, self.haut, self.lo, self.hi = f, haut, [a[0] for a in f.ax], [a[-1] for a in f.ax]
        f.shape(lambda X, Y, Z: Y - F(haut) + 0 * X + 0 * Z, self.lo, self.hi, 0.004, 'keep')

    def tige(self, y, a, off=0.0):
        d = np.array([math.sin(a), 0.0, -math.cos(a)])
        c = AXE + Y * y
        p = self.f.cast(c + d * 0.110, -d, 0.110)
        return (c + d * 0.05 if p is None else np.asarray(p, float)) + d * off

    def dessus(self, z, q, off=0.0):
        x = float(np.interp(-z, [-0.04, 0.045, 0.09, 0.128, 0.158], [0.0, 0.008, 0.006, 0.0, -0.006]))
        d = np.array([math.sin(q), math.cos(q), 0.0])
        c = np.array([x, SOL + 0.026, z])
        p = self.f.cast(c + d * 0.110, -d, 0.110)
        return (c + d * 0.03 if p is None else np.asarray(p, float)) + d * off

    def etoffe(self, e, mat, bas=None, tris=(620, 900)):
        e.put('botte', C._keep(self.f, -1).object('tige', mat, tris[0]))
        e.put('pied', C._keep(self.f, 1).object('chaussure', bas or mat, tris[1]))

    def plaque(self, e, piece, nom, mat, region, grow=0.0026, tris=260, net=0.0014):
        """Ce qui double la botte par endroits : bout, talon, revers. region(X, Y, Z) : négative dedans."""
        g = self.f.copy()
        g.d = g.d - F(grow)
        g.shape(lambda X, Y, Z: region(X, Y, Z) + 0 * X + 0 * Y + 0 * Z, self.lo, self.hi, net, 'keep')
        ici = self.f
        return e.put(piece, g.object(nom, mat, tris, cache=lambda P_: ici.value(P_) < -0.0012))

    def anneau(self, y, off, n=26):
        return np.array([self.tige(y, q, off) for q in np.arange(n) / n * math.tau])

    def lacet(self, bag, mat, y0, y1, tours, r=0.0030, flat=2.2, start=math.pi, off=0.0024, per=16):
        """Deux lanières croisées, de la cheville au mollet."""
        n = int(per * tours)
        for s in (-1, 1):
            u = np.linspace(0, 1, n)
            line = np.array([self.tige(y0 + (y1 - y0) * k, start + s * k * tours * math.tau, off) for k in u])
            up = L.unit((line - AXE) * [1, 0, 1])
            L.tube(bag, mat, line, r, 5, flat=flat, up=up)

    def cable(self, bag, mat, y, r, tours=1, off=None, ref=None):
        for k in range(tours):
            K.closed_tube(bag, mat, self.anneau(y - k * 1.9 * r, r * 0.8 if off is None else off, 18), r, 6, Y, ref=ref)

    def boucler(self, bag, mat, y, a, large=0.024, haut=0.029, off=0.0070, fil=0.0024):
        """Une boucle sur la tige."""
        n = np.array([math.sin(a), 0, -math.cos(a)])
        K.buckle(bag, mat, self.tige(y, a, off), n, np.cross(Y, n), large, haut, fil)

    def bride(self, bag, mat, z, wide=0.0190, q=1.40, thick=0.0036):
        """Une bride par-dessus le cou-de-pied."""
        K.strap(bag, mat, self.f, [self.dessus(z, k) for k in np.linspace(-q, q, 7)], wide, thick, 0.0006, 16, smooth=3)

    def lame(self, bag, mat, z0, z1, off=0.0030, lift=0.0050, q=1.50, cols=9, rim=None, r=0.0017, arete=0.0014, thick=0.0026, pli=0.0):
        """Une lame en travers du pied, de z0 (vers la jambe) à z1 (vers le bout), dont le bord avant se lève. pli : son bord en pointe."""
        u = np.linspace(-1, 1, cols)
        G = np.array([[self.dessus(z0 + (z1 - z0) * t - pli * (1 - abs(k)) * t, k * q, off + lift * t ** 1.5 + arete * (k == 0)) for k in u] for t in (0.0, 0.4, 0.75, 1.0)])
        coque(bag, mat, G, thick=thick, dedans=(0.0, SOL + 0.02, (z0 + z1) / 2))
        if rim:
            L.tube(bag, rim, G[-1], r, 5)
        return G

    def cercle(self, bag, mat, y0, y1, off=0.0004, epais=0.0030, n=30):
        """Un fer plat qui fait le tour de la semelle, de y0 à y1 au-dessus du sol."""
        b, d = (np.array([k[j] for k in self.semelle(y1, n, 0.0)]) for j in (0, 1))
        a, n = b - Y * (y1 - y0), len(b)                                         # droit : l'arche du talon coupe la semelle plus bas
        G = np.array([b - d * 0.002, b + d * (off + epais), a + d * (off + epais), a - d * 0.002])
        ln = float(np.linalg.norm(np.diff(a, axis=0), axis=1).sum())
        bag.grid(mat, G, np.array([0, epais, epais + y1 - y0, 2 * epais + y1 - y0]), np.linspace(0, ln * (n + 1) / n, n + 1), closed=True)

    def semelle(self, y=0.006, n=20, off=0.0):
        """Des points le long du bord de la semelle, et leurs sens vers dehors."""
        q = np.arange(n) / n * math.tau
        out = []
        for a in q:
            c = np.array([0.002, SOL + y, -0.050 - 0.055 * math.cos(a)])
            d = L.unit(np.array([math.sin(a), 0.0, -math.cos(a) * 0.75]))
            p = self.f.cast(c + d * 0.16, -d, 0.16)
            if p is not None:
                out.append((np.asarray(p, float) + d * off, d))
        return out


BRUNE = ((38, 31, 26), (82, 69, 56), (134, 116, 95))                       # une fourrure de loup brun
NOIRE = ((20, 18, 17), (48, 43, 39), (86, 78, 70))                         # et une d'ours noir
PHOQUE = lambda seed, k=1.0: (lambda t: phoque(t, tuple(k * x for x in (54, 49, 44)), tuple(k * x for x in (100, 92, 82)), tuple(k * x for x in (36, 32, 29)), seed, 56.0))


def entre(lo, hi, axis=1):
    """La région entre deux hauteurs (axis 1) ou deux profondeurs (axis 2)."""
    return (lambda X, Y_, Z_: np.maximum(F(lo) - Y_, Y_ - F(hi))) if axis == 1 else (lambda X, Y_, Z_: np.maximum(F(lo) - Z_, Z_ - F(hi)))


def tour(P_):
    """L'angle et la hauteur d'un point de la tige."""
    return np.arctan2(P_[:, 0] - AXE[0], -(P_[:, 2] - AXE[2])), P_[:, 1]


def cousu(teinte, seed, boue=0.35, lignes=(), plis=0.7, usure=0.5):
    """Le cuir d'une botte : rides, boue, semelle sombre ; lignes : fonctions(P) nulles sur une couture."""
    fait = cuir_gras(teinte, seed, plis, usure)

    def peint_(t):
        c, h = fait(t)
        y = t.P[:, 1] - SOL
        w = L.step(0.085, 0.014, y + 0.03 * bruit(t, 26, 4, seed + 7))
        c = L.mix(c, np.array((92, 78, 60), F) * (0.88 + 0.3 * bruit(t, 60, 2, seed + 8))[:, None], w * boue)
        for f in lignes:
            d = f(t.P)
            c = c * (1 - 0.45 * L.step(0.0011, 0.0005, np.abs(d)))[:, None]
            s = (np.abs(((np.where(np.abs(t.N[:, 1]) < 0.75, t.P[:, 1], t.P[:, 2]) + 0.3 * t.P[:, 0]) / 0.0052) % 1 - 0.5) < 0.30) * L.step(0.0009, 0.0004, np.abs(np.abs(d) - 0.0024))
            c = L.mix(c, (150, 132, 100), s * 0.8)
        c = L.mix(c, np.array((34, 27, 22), F) * (0.8 + 0.4 * bruit(t, 60, 2, seed + 3))[:, None], L.step(0.0125, 0.0105, y) * 0.92)
        return c * (1 - 0.45 * L.step(0.0012, 0.0004, np.abs(y - 0.0115)))[:, None], h
    return peint_


COTES = (lambda P_: np.where(P_[:, 1] > -0.37, (np.abs(tour(P_)[0]) - math.pi / 2) * 0.05, 1.0),)      # deux coutures, sur les côtés
DEVANT = (lambda P_: np.where(P_[:, 1] > -0.36, tour(P_)[0] * 0.05, 1.0),)                             # une seule, devant
BOUT = lambda z, creux=5.0: (lambda X, Y_, Z_: np.maximum(Z_ + F(z) - F(creux) * X * X, F(SOL + 0.011) - Y_))      # un bout rapporté
TALON = lambda haut=-0.340: (lambda X, Y_, Z_: np.maximum(np.maximum(F(0.022) - Z_ + 0.6 * np.maximum(Y_ + F(0.36), 0), F(SOL + 0.011) - Y_), Y_ - F(haut)))


def pied(cap, look, half, **more):
    """Une photo des bottes portées, sur l'ardoise."""
    return {**porte(cap, look, half), 'personne': BAS, **more}


VUES = {'jeu': {'main': 'fists', 'qui': 1, 'fond': 'ardoise', 'cap': -34, 'look': [0, 0.22, 0], 'half': 0.28},
        'groupe': [('r0_0', 0.52), ('r0_1', 0.48)],
        'rangs': [(700, [pied(-34, [0, 0.215, 0], 0.255, large=1.0), pied(146, [0, 0.215, 0], 0.255, large=1.0), pied(-112, [0.05, 0.215, 0], 0.250, large=0.9)]),
                  (520, [pied(-52, [0.15, 0.095, -0.05], 0.135, large=1.2), pied(-88, [0.15, 0.225, 0.0], 0.150, large=1.0), pied(-20, [0.12, 0.260, 0.0], 0.130, large=1.0)])]}
