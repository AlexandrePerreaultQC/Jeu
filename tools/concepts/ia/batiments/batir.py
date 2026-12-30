"""Atelier des bâtiments, en mètres : murs percés (pierre, torchis et pans de bois, planches, rondins, pierre taillée, brique), portes et
fenêtres à leur vraie place, toits (chaume, tuiles, ardoises, bardeaux), cheminées, lucarnes, et le dedans deviné par la porte.

Il prolonge ../village (atelier.py, objets.py) et ../nature (arbres.py). Un mur se dessine à plat : s de gauche à droite pour qui le
regarde de dehors, y vers le haut, n vers dehors. La façade d'une maison regarde +z, le faîte court le long de x, comme dans le jeu
(home_catalog.gd) : tailles, portes et fenêtres y sont reprises.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '../village'), os.path.join(HERE, '../nature')]

from atelier import *  # noqa: E402,F401,F403
from objets import *  # noqa: E402,F401,F403
from objets import bardeaux as pan_de_bardeaux  # noqa: E402
from arbres import autour, plantes, rameaux, wave  # noqa: E402,F401
import chantier as Ch  # noqa: E402
import de_loin  # noqa: E402
from chantier import Bag, UP, grid, mix, quad, tube, turn, unit  # noqa: E402

Ch.SOFT.update(crepi=0.80, taille=0.85, tuile=0.85, chaume=0.80, fleurs=0.5, lierre=0.5, feuillu=0.6)

# Teintes du bâti, pâles exprès : la lumière du jeu, froide et forte, les sature. Elles multiplient des images dont la couleur moyenne n'est pas blanche (chaume : 0.72, 0.56, 0.28).
CREME, CHAUX, GRIS_BLEU = (0.93, 0.90, 0.83), (0.97, 0.97, 0.94), (0.67, 0.69, 0.72)                          # crépi
CHAUME_OR, CHAUME_GRIS, CHAUME_SEL = (0.86, 0.85, 0.88), (0.58, 0.60, 0.72), (0.78, 0.84, 1.0)              # chaume : neuf, noirci, délavé
TERRE_CUITE, ARDOISE = (0.70, 0.47, 0.38), (0.82, 0.81, 0.82)                                                # tuile, ardoise
GRANIT, CALCAIRE = (0.78, 0.78, 0.79), (0.95, 0.92, 0.85)                                                    # roc, taille


# --- Le mur ------------------------------------------------------------------------------------------------------------

class Mur:
    """Une face de mur : son pied va de a (à gauche) à b (à droite), vue de dehors. pignon : pente des rampants (0 : mur droit)."""

    def __init__(self, a, b, haut, pignon=0.0):
        self.a, self.b, self.haut, self.pignon = np.asarray(a, float), np.asarray(b, float), haut, pignon
        self.long = float(np.linalg.norm(self.b - self.a))
        self.d = unit(self.b - self.a)
        self.n = unit(np.cross(self.d, UP))
        self.trous = []

    def at(self, s, y, n=0.0):
        s = np.asarray(s, float)
        return (self.a + np.multiply.outer(s, self.d) + np.multiply.outer(np.broadcast_to(np.asarray(y, float), s.shape), UP)
                + np.multiply.outer(np.broadcast_to(np.asarray(n, float), s.shape), self.n))

    def s(self, x, z):
        """L'abscisse, sur ce mur, du point (x, z) du plan."""
        return float(np.dot(np.array((x, self.a[1], z)) - self.a, self.d))

    def dn(self, s):
        """Le long du mur et dehors, en chaque abscisse."""
        k = (len(s), 3)
        return np.broadcast_to(self.d, k), np.broadcast_to(self.n, k)

    def top(self, s):
        return self.haut + self.pignon * (self.long / 2 - np.abs(np.asarray(s, float) - self.long / 2))

    def percer(self, s0, s1, y0, y1):
        self.trous.append((s0, s1, y0, y1))
        return self

    def decale(self, n, haut=None, base=0.0):
        """Le même mur, avancé de n et relevé de base (un étage en encorbellement)."""
        m = Mur(self.a + self.n * n + UP * base, self.b + self.n * n + UP * base, (self.haut if haut is None else haut) - base, self.pignon)
        m.trous = [(s0, s1, y0 - base, y1 - base) for s0, s1, y0, y1 in self.trous]
        return m


class MurRond(Mur):
    """Un mur rond (une tour) : s court sur son contour, de gauche à droite pour qui le regarde de dehors, de l'angle a0 à l'angle a1
    (degrés : 0 devant, 90 à droite). fruit : de combien il rentre par mètre de hauteur."""

    def __init__(self, centre, r, haut, a0=-180, a1=180, fruit=0.0, base=0.0):
        self.c, self.r, self.haut, self.fruit, self.pignon = np.array((centre[0], base, centre[1]), float), r, haut, fruit, 0.0
        self.a0 = math.radians(a0)
        self.long = r * math.radians(a1 - a0)
        self.trous = []
        self.a, self.b = self.at(0.0, 0.0), self.at(self.long, 0.0)
        self.d, self.n = (q[0] for q in self.dn(np.array((self.long / 2,))))

    def at(self, s, y, n=0.0):
        s = np.asarray(s, float)
        y, n = np.broadcast_to(np.asarray(y, float), s.shape), np.broadcast_to(np.asarray(n, float), s.shape)
        a, q = self.a0 + s / self.r, self.r - self.fruit * y + n
        return self.c + np.stack([np.sin(a) * q, y, np.cos(a) * q], -1)

    def dn(self, s):
        a = self.a0 + np.asarray(s, float) / self.r
        return np.stack([np.cos(a), 0 * a, -np.sin(a)], -1), np.stack([np.sin(a), 0 * a, np.cos(a)], -1)

    def cap(self, degres):
        """L'abscisse de cet angle."""
        return self.r * (math.radians(degres) - self.a0)

    def top(self, s):
        return self.haut + 0 * np.asarray(s, float)

    def plat(self, degres, large, n=0.0, y=0.0):
        """Le petit mur plat qui touche la tour à cet angle : pour y poser une fenêtre (percer=False), son milieu en large / 2."""
        a = math.radians(degres)
        d, o = np.array((math.cos(a), 0, -math.sin(a))), np.array((math.sin(a), 0, math.cos(a)))
        m = self.c + o * (self.r - self.fruit * y + n) + UP * y
        return Mur(m - d * large / 2, m + d * large / 2, self.haut - y)


class Corps:
    """Le gros œuvre d'une maison : ses quatre murs, le faîte le long de x."""

    def __init__(self, W, D, H, pente, centre=(0, 0), base=0.0):
        cx, cz = centre
        self.W, self.D, self.H, self.pente, self.base, self.centre = W, D, H, pente, base, (cx, cz)
        x, z = W / 2, D / 2
        A, B_, C, E = (cx - x, base, cz + z), (cx + x, base, cz + z), (cx + x, base, cz - z), (cx - x, base, cz - z)
        self.avant, self.droite, self.arriere, self.gauche = Mur(A, B_, H), Mur(B_, C, H, pente), Mur(C, E, H), Mur(E, A, H, pente)
        self.faite = base + H + pente * z

    @property
    def murs(self):
        return [self.avant, self.droite, self.arriere, self.gauche]


def _partager(lo, hi, pas, bords=()):
    """Des repères réguliers entre lo et hi, qui passent par les bords donnés."""
    marks = sorted({lo, hi} | {float(v) for v in bords if lo + 1e-6 < v < hi - 1e-6})
    out = [marks[0]]
    for a, b in zip(marks[:-1], marks[1:]):
        out += list(np.linspace(a, b, max(1, int(math.ceil((b - a) / pas))) + 1)[1:])
    return np.array(out)


def crepir(b, m, tint=CREME, mat='crepi', y0=0.0, y1=None, rng=None, bosse=0.014, pas=0.34, sale=0.40, n=0.0, trous=None, s0=0.0, s1=None, taches=0.10):
    """Un enduit sur tout un mur, pignon compris : un peu bosselé, sali au pied, sous les appuis et sous le toit."""
    rng = rng or np.random.default_rng(4)
    trous = m.trous if trous is None else trous
    s1 = m.long if s1 is None else s1
    haut = float(m.top(m.long / 2)) if y1 is None else y1
    S = _partager(s0, s1, pas, [t[k] for t in trous for k in (0, 1)] + ([m.long / 2] if m.pignon else []))
    T = _partager(y0, haut, pas, [t[k] for t in trous for k in (2, 3)] + ([m.haut] if m.pignon else []))
    f = rng.uniform(1.6, 4.2, (5, 2)) * rng.choice((-1, 1), (5, 2))
    p = rng.uniform(0, 6.28, 5)
    onde = lambda s, y: sum(np.sin(f[k, 0] * s + f[k, 1] * y + p[k]) for k in range(5)) / 5
    off = rng.random(2)
    P, UV, C, N_, F = [], [], [], [], []
    base = 0
    for i in range(len(S) - 1):
        for j in range(len(T) - 1):
            ms, my = (S[i] + S[i + 1]) / 2, (T[j] + T[j + 1]) / 2
            if any(t[0] < ms < t[1] and t[2] < my < t[3] for t in trous):
                continue
            poly = np.array(((S[i], T[j]), (S[i + 1], T[j]), (S[i + 1], T[j + 1]), (S[i], T[j + 1])))
            if m.pignon:
                t0, t1 = float(m.top(S[i])), float(m.top(S[i + 1]))
                k = (t1 - t0) / max(S[i + 1] - S[i], 1e-9)
                poly = Ch._clip(poly, -k, 1.0, t0 - k * S[i])
                if poly is None or len(poly) < 3:
                    continue
            s, y = poly[:, 0], poly[:, 1]
            z = n + bosse * onde(s, y)
            e = 0.02
            gs, gy = (onde(s + e, y) - onde(s - e, y)) / (2 * e) * bosse, (onde(s, y + e) - onde(s, y - e)) / (2 * e) * bosse
            d_, n_ = m.dn(s)
            nn = unit(n_ - gs[:, None] * d_ - gy[:, None] * UP[None])
            k = 1 + taches * onde(s * 0.7 + 3, y * 0.7)
            pied = np.clip(1 - (y - y0) / 0.75, 0, 1) ** 1.6 * sale
            sous = np.clip(1 - (m.top(s) - y) / 0.5, 0, 1) ** 2 * sale * 0.45
            coule = np.zeros(len(s))
            for t in trous:                                                                                  # la pluie noircit sous les appuis
                if t[2] > y0 + 0.25:
                    coule = np.maximum(coule, np.exp(-(np.maximum(np.maximum(t[0] - s, s - t[1]), 0) / 0.12) ** 2) * np.where(y < t[2] + 0.02, np.exp(-(t[2] - y) / 0.55), 0))
            c = np.asarray(teinte(tint))[None] * k[:, None]
            c = c * (1 - np.stack([pied * 0.75, pied * 0.85, pied], 1)) * (1 - (sous + 0.22 * coule * min(1, sale * 2))[:, None])
            P.append(m.at(s, y, z))
            UV.append(np.stack([s, -y], 1) / TILE[mat] + off)
            C.append(np.clip(c, 0, 1))
            N_.append(nn)
            F += [(base, base + q, base + q + 1) for q in range(1, len(s) - 1)]
            base += len(s)
    if P:
        b.add(mat, np.concatenate(P), F, np.concatenate(UV), np.concatenate(C), np.concatenate(N_))
    return b


_ANNEAU = np.array([t for i in range(4) for t in ((i, (i + 1) % 4, 4 + (i + 1) % 4), (i, 4 + (i + 1) % 4, 4 + i))] + [(4, 5, 6), (4, 6, 7)])


def paves(b, at, R, d, chanfrein, mat, C, rng, joint=0.008, fond=-0.03, rond=0.5, jeu=0.0, tourne=False):
    """Des pierres (ou des briques) rectangulaires sur un mur : R (n, 4) = s0, s1, y0, y1 ; d : de combien chacune sort ; C : ses teintes."""
    R = np.asarray(R, float).reshape(-1, 4)
    n = len(R)
    if not n:
        return b
    d = np.broadcast_to(np.asarray(d, float), (n,))
    C = np.broadcast_to(np.asarray(C, float), (n, 3))
    s0, s1, y0, y1 = R.T

    def coins(g):
        gs, gy = np.minimum(g, (s1 - s0) * 0.42), np.minimum(g, (y1 - y0) * 0.42)
        q = np.stack([np.stack([s0 + gs, y0 + gy], 1), np.stack([s1 - gs, y0 + gy], 1), np.stack([s1 - gs, y1 - gy], 1), np.stack([s0 + gs, y1 - gy], 1)], 1)
        return q + rng.uniform(-jeu, jeu, q.shape) if jeu else q
    ext, inn = coins(joint / 2), coins(joint / 2 + chanfrein)
    z = d[:, None] + rng.uniform(-0.15, 0.15, (n, 4)) * np.minimum(chanfrein, 0.02)
    P = np.concatenate([at(ext[..., 0], ext[..., 1], np.full((n, 4), fond)), at(inn[..., 0], inn[..., 1], z)], 1)              # (n, 8, 3)
    uv = np.concatenate([ext, inn], 1)[..., ::-1 if tourne else 1] * (1, -1) / np.asarray(TILE[mat]) + rng.random((n, 1, 2))
    T = P[:, _ANNEAU]                                                                                                         # (n, 10, 3, 3)
    fn = np.cross(T[:, :, 1] - T[:, :, 0], T[:, :, 2] - T[:, :, 0])
    sm = np.zeros_like(P)
    for q in range(3):
        for t in range(10):
            sm[:, _ANNEAU[t, q]] += fn[:, t]
    nn = unit((1 - rond) * np.repeat(unit(fn)[:, :, None], 3, 2) + rond * unit(sm)[:, _ANNEAU])
    shade = np.array([0.60] * 4 + [1.0] * 4)[_ANNEAU]
    col = C[:, None, None] * shade[None, ..., None]
    m = n * 30
    return b.add(mat, T.reshape(m, 3), np.arange(m).reshape(-1, 3), uv[:, _ANNEAU].reshape(m, 2), np.clip(col, 0, 1).reshape(m, 3), nn.reshape(m, 3))


def pave(b, at, poly, d, chanfrein, mat, c, rng, joint=0.010, fond=-0.03, rond=0.5):
    """La même pierre, de n'importe quel contour (s, y), donné dans le sens inverse des aiguilles."""
    poly = Ch.tidy(np.asarray(poly, float), 0.012)
    k = len(poly)
    if k < 3:
        return b
    mid = poly.mean(0)
    away = poly - mid
    far = np.maximum(np.linalg.norm(away, axis=1, keepdims=True), 1e-6)
    ext, inn = mid + away * np.maximum(1 - joint / 2 / far, 0.4), mid + away * np.maximum(1 - (joint / 2 + chanfrein * 1.35) / far, 0.25)
    P = np.vstack([at(ext[:, 0], ext[:, 1], np.full(k, fond)), at(inn[:, 0], inn[:, 1], np.full(k, d))])
    i = np.arange(k)
    j = (i + 1) % k
    f = np.concatenate([np.stack([i, j, k + j], 1), np.stack([i, k + j, k + i], 1), np.stack([np.full(k - 2, k), k + np.arange(1, k - 1), k + np.arange(2, k)], 1)])
    uv = np.vstack([ext, inn]) * (1, -1) / TILE[mat] + rng.random(2)
    shade = np.concatenate([np.full(k, 0.60), np.full(k, 1.0)])[:, None]
    face_ = np.cross(P[f[:, 1]] - P[f[:, 0]], P[f[:, 2]] - P[f[:, 0]])
    s = np.zeros_like(P)
    for q in range(3):
        np.add.at(s, f[:, q], face_)
    g = f.ravel()
    nn = unit((1 - rond) * np.repeat(unit(face_), 3, axis=0) + rond * unit(s)[g])
    return b.add(mat, P[g], np.arange(len(g)).reshape(-1, 3), uv[g], np.clip(np.asarray(teinte(c)) * shade, 0, 1)[g], nn)


def _recul(m, large):
    """De combien (m) le mortier passe derrière le nu du mur : derrière le pied des pierres (0,03), pour qu'aucune forme lointaine ne le fasse
    ressortir ; davantage sur un mur rond, où une pierre plate de cette largeur rentre un peu."""
    return 0.036 + (large ** 2 / (7.0 * m.r) if hasattr(m, 'r') else 0.0)


def appareiller(b, m, y0, y1, rng, rang=0.26, long=(0.42, 0.82), mat='taille', tint=CALCAIRE, sors=(0.004, 0.016), chanfrein=0.012, joint=0.010, spread=0.07, hue=0.012, trous=None,
                s0=0.0, s1=None, fond=(0.62, 0.58, 0.50), jeu=0.0, inegal=0.0, tourne=False, choix=None, mousse=0.0):
    """Des assises de pierres taillées (ou de briques) sur un mur percé, pignon compris. inegal : assises plus ou moins hautes ; choix(rng) : une teinte par pierre."""
    trous = m.trous if trous is None else trous
    s1 = m.long if s1 is None else s1
    haut = min(y1, float(m.top(m.long / 2))) if m.pignon else y1
    k = max(1, int(round((haut - y0) / rang)))
    Y_ = np.linspace(y0, haut, k + 1)
    if inegal and k > 2:
        Y_[1:-1] += rng.uniform(-inegal, inegal, k - 1) * rang
    dans, b = b, Bag()
    if fond is not None:
        mortier = crepir(Bag(), m, fond, 'crepi', y0, haut, rng, 0.004, 0.8, 0.3, -_recul(m, long[1]), trous, s0, s1)
        de_loin.ajoute(dans, mortier, de_loin.PRES)                                                                # de loin, on ne le voit plus : sa couleur ne compte pas
    R, C, D_ = [], [], []
    une = choix or (lambda r: tints(r, tint, spread, hue))
    for r in range(k):
        lo, hi = Y_[r], Y_[r + 1]
        libres = [(s0, s1)]
        if m.pignon and lo > m.haut - 1e-6:                                                                    # dans le pignon, la rangée se resserre
            g = (hi - m.haut) / m.pignon
            libres = [(max(s0, g - 0.6 * rang), min(s1, m.long - g + 0.6 * rang))]
        for t in trous:
            if t[2] < hi - 0.3 * (hi - lo) and t[3] > lo + 0.3 * (hi - lo):
                libres = [(a, z) for u, v in libres for a, z in ((u, min(v, t[0])), (max(u, t[1]), v)) if z - a > 0.03]
        for u, v in libres:
            cut = [u]
            while v - cut[-1] > long[1]:
                cut.append(cut[-1] + rng.uniform(*long))
            if len(cut) > 1 and v - cut[-1] < 0.45 * long[0]:
                cut[-1] = (cut[-2] + v) / 2
            cut.append(v)
            if r % 2 == 0 and len(cut) == 2 and v - u > 1.1 * long[0]:
                cut.insert(1, (u + v) / 2)
            for a, z in zip(cut[:-1], cut[1:]):
                c = une(rng)
                if mousse:
                    c = mix(c, np.asarray(c) * (0.62, 0.74, 0.48), np.clip(mousse * (1.3 - (lo - y0) / 1.2) + rng.normal(0, 0.18), 0, 0.85))
                d = rng.uniform(*sors)
                if m.pignon and hi > m.haut + 1e-6 and (float(m.top(a)) < hi or float(m.top(z)) < hi):
                    poly = np.array(((a, lo), (z, lo), (z, hi), (a, hi)))
                    p = m.pignon
                    poly = Ch._clip(poly, -p, 1.0, m.haut)
                    poly = None if poly is None else Ch._clip(poly, p, 1.0, m.haut + p * m.long)
                    if poly is not None and np.ptp(poly[:, 1]) > 0.03 and np.ptp(poly[:, 0]) > 0.03:
                        pave(b, m.at, poly, d, chanfrein, mat, c, rng, joint)
                    continue
                R.append((a, z, lo, hi))
                C.append(c)
                D_.append(d)
    paves(b, m.at, R, D_, chanfrein, mat, np.array(C).reshape(-1, 3), rng, joint, jeu=jeu, tourne=tourne)
    return _de_loin(dans, b, m, 'appareil' if rang > 0.14 else mat, y0, haut, (sors[0] + sors[1]) / 2, trous, s0, s1)


def _de_loin(b, plein, m, mat, y0, y1, n, trous, s0=0.0, s1=None):
    """Range un pan de mur fait pièce à pièce, et la surface unie qui le remplace de loin (de_loin.py)."""
    rond = hasattr(m, 'r')
    s1 = m.long if s1 is None else s1
    plus = 0.0 if rond else max(n, 0.0)                                                                            # deux murs se rejoignent à l'angle
    return de_loin.a_plat(b, plein, mat, lambda sac, teinte_: crepir(sac, m, teinte_, mat, y0, y1, np.random.default_rng(4), 0.0, 1.2, 0.0, n, trous, s0 - plus, s1 + plus, 0.0), None if rond else m.n)


def moellons(b, m, y0, y1, rng, taille=(0.44, 0.26), tint=GRANIT, mat='roc', profond=(0.03, 0.09), bevel=0.04, spread=0.10, trous=None, joint=(0.48, 0.45, 0.40), mousse=0.0, chaux=0.0):
    """Un mur de pierres brutes, une à une, avec leur mortier en retrait. chaux : 0 à 1, le lait de chaux qui efface les joints."""
    trous = m.trous if trous is None else trous
    de_loin.ajoute(b, crepir(Bag(), m, joint, 'crepi', y0, y1, rng, 0.004, 0.7, 0.3, -_recul(m, 1.5 * taille[0]), trous), de_loin.PRES)
    bas = Bag()
    at = lambda s, y, n=0.0: m.at(s, np.asarray(y) + y0, n)
    top = None
    haut = y1 - y0
    if m.pignon and y1 > m.haut:
        top = lambda s: float(m.top(s)) - y0
    Ch.rubble(bas, at, m.long, haut, taille, rng, [(t[0], t[1], t[2] - y0, t[3] - y0) for t in trous if t[3] > y0 and t[2] < y1], profond, 0.012, bevel, mat, tint, spread, top, False)
    if mousse:
        for ps in bas.mats.values():
            for v, f, uv, c, nn in ps:
                k = np.clip(mousse * (1.25 - (v[:, 1].mean() - m.a[1] - y0) / 1.0) + rng.normal(0, 0.22), 0, 0.8)
                c[:] = c * (1 - k) + c * np.array((0.66, 0.75, 0.56)) * k
    if chaux:
        for ps in bas.mats.values():
            for v, f, uv, c, nn in ps:
                c[:] = c + (np.asarray(teinte(tint)) - c) * chaux
    return _de_loin(b, bas, m, 'moellon', y0, y1, (profond[0] + profond[1]) / 2, trous)


def chaine_d_angle(b, coin, n1, n2, y0, y1, rng, rang=0.30, long=(0.24, 0.46), mat='taille', tint=CALCAIRE, sors=0.03, chanfrein=0.016, spread=0.05):
    """Les pierres d'angle, longues et courtes tour à tour. coin : le pied de l'angle ; n1, n2 : dehors des deux murs."""
    coin, n1, n2 = np.asarray(coin, float), unit(n1), unit(n2)
    k = max(1, int(round((y1 - y0) / rang)))
    h = (y1 - y0) / k
    for i in range(k):
        l1, l2 = long if i % 2 else long[::-1]                                                                  # le long du mur 1 (vers -n2), du mur 2 (vers -n1)
        size = np.abs(n2) * (l1 + sors) + np.abs(n1) * (l2 + sors) + UP * (h - 0.010)
        mid = coin + n2 * (sors - l1) / 2 + n1 * (sors - l2) / 2 + UP * (y0 + (i + 0.5) * h)
        block(b, mat, mid, size, tints(rng, tint, spread, 0.010), None, chanfrein, 0.003, rng, 0.2)
    return b


# --- Pans de bois --------------------------------------------------------------------------------------------------------

def piece(b, m, p, q, large, epais, tint, rng, sors=0.035, mat='chene', use=0.5, arc=0.0, c=0.010, chevilles=0, n=0.0, dehors=False, bouts=None):
    """Une pièce de bois prise dans le mur, de p à q (s, y) ; large : ce qu'on en voit ; arc : elle se cintre dans le plan du mur.
    dehors : posée sur le mur, on en voit aussi le dos (une rive, une console)."""
    p, q = np.asarray(p, float), np.asarray(q, float)
    L = np.linalg.norm(q - p)
    k = max(1, int(math.ceil(L / 0.9))) if not arc else 9
    t = np.linspace(0, 1, k + 1)
    side = np.array((-(q - p)[1], (q - p)[0])) / max(L, 1e-6)
    w = p + (q - p) * t[:, None] + side * (arc * 4 * t * (1 - t))[:, None]
    path = m.at(w[:, 0], w[:, 1], n + sors - epais / 2)
    poutre(b, mat, path, None, large, epais, m.n, tints(rng, tint, 0.06), c, rng, use, sans=() if dehors else ('dessous',), bouts=bouts)
    for i in range(chevilles):
        for e in ((0.0, 1.0) if chevilles > 1 else (0.0,)):
            o = w[0] + (w[-1] - w[0]) * (0.07 / max(L, 0.2) if e == 0 else 1 - 0.07 / max(L, 0.2)) + side * large * (0.22 if i % 2 else -0.22)
            rivet(b, m.at(o[0], o[1], n + sors), m.n, 0.013, mat, np.asarray(teinte(tint)) * 1.25, 0.5, 6)
    return b


def colombage(b, m, y0, y1, poteaux, motifs, rng, tint=NOIR, large=0.17, sors=0.034, epais=0.14, sabliere=(0.20, 0.20), traverse=0.12, arc=0.0, mi=0.5, n=0.0, c=0.012, chevilles=True, irregulier=0.012):
    """Un étage de pans de bois : une sablière en bas et en haut, des poteaux aux abscisses données, et dans chaque travée un motif :
    « x » croix, « / » ou « \\ » écharpe, « v » ou « ^ » deux écharpes, « o » losange, « = » traverse, « # » grille, « k » traverse et deux goussets, « . » rien.
    Un motif suivi d'une paire (bas, haut) ne remplit que cette part de l'étage : ('x', 0.0, 0.35) sous une fenêtre."""
    P = [float(p) for p in poteaux]
    bas, haut = y0 + sabliere[0], y1 - sabliere[1]
    s0, s1 = P[0] - large / 2, P[-1] + large / 2
    if sabliere[0]:
        piece(b, m, (s0, y0 + sabliere[0] / 2), (s1, y0 + sabliere[0] / 2), sabliere[0], epais + 0.04, tint, rng, sors + 0.012, c=c, n=n)
    if sabliere[1]:
        piece(b, m, (s0, y1 - sabliere[1] / 2), (s1, y1 - sabliere[1] / 2), sabliere[1], epais + 0.04, tint, rng, sors + 0.012, c=c, n=n)
    for i, s in enumerate(P):
        e = rng.uniform(-irregulier, irregulier, 2) if 0 < i < len(P) - 1 else (0, 0)
        piece(b, m, (s + e[0], bas - 0.01), (s + e[1], haut + 0.01), large * (1.12 if i in (0, len(P) - 1) else 1.0), epais, tint, rng, sors, c=c, chevilles=2 if chevilles else 0, n=n)
    for i, mo in enumerate(motifs):
        for un in (mo if isinstance(mo, list) else [mo]):
            nom, lo, hi = un if isinstance(un, tuple) else (un, 0.0, 1.0)
            a, z = P[i] + large / 2, P[i + 1] - large / 2
            u, v = bas + (haut - bas) * lo, bas + (haut - bas) * hi
            w, k = traverse, dict(epais=epais * 0.8, tint=tint, rng=rng, sors=sors - 0.008, c=c, n=n)
            pp = lambda p, q, larg=w, ar=0.0: piece(b, m, p, q, larg, arc=ar, **k)
            if lo > 0.02:
                pp((a - 0.01, u), (z + 0.01, u))
            if hi < 0.98:
                pp((a - 0.01, v), (z + 0.01, v))
            u, v = u + (w / 2 if lo > 0.02 else 0), v - (w / 2 if hi < 0.98 else 0)
            e = w * 0.35
            if nom == 'x':
                pp((a - 0.01, u + e), (z + 0.01, v - e), ar=arc)
                piece(b, m, (a - 0.01, v - e), (z + 0.01, u + e), w, arc=arc, **{**k, 'sors': k['sors'] - 0.010})
            elif nom == '/':
                pp((a - 0.01, u + e), (z + 0.01, v - e), ar=arc)
            elif nom == '\\':
                pp((a - 0.01, v - e), (z + 0.01, u + e), ar=-arc)
            elif nom in 'v^':
                x = (a + z) / 2
                lo_, hi_ = (u + e, v - e)
                y_a, y_x = (hi_, lo_) if nom == 'v' else (lo_, hi_)
                pp((a - 0.01, y_a), (x, y_x), ar=arc if nom == 'v' else -arc)
                pp((x, y_x), (z + 0.01, y_a), ar=arc if nom == 'v' else -arc)
            elif nom == 'o':
                x, y = (a + z) / 2, (u + v) / 2
                for p, q in (((a, y), (x, v - e)), ((x, v - e), (z, y)), ((z, y), (x, u + e)), ((x, u + e), (a, y))):
                    pp(p, q, w * 0.85)
            elif nom == '=':
                pp((a - 0.01, u + (v - u) * mi), (z + 0.01, u + (v - u) * mi))
            elif nom == '#':
                x = (a + z) / 2
                for y in (u + (v - u) / 3, u + (v - u) * 2 / 3):
                    pp((a - 0.01, y), (z + 0.01, y), w * 0.8)
                pp((x, u), (x, v), w * 0.8)
            elif nom == 'k':
                y = u + (v - u) * mi
                pp((a - 0.01, y), (z + 0.01, y))
                pp((a - 0.01, y + (z - a) * 0.55), (a + (z - a) * 0.5, y + 0.02), w * 0.8, arc)
                pp((z + 0.01, y + (z - a) * 0.55), (z - (z - a) * 0.5, y + 0.02), w * 0.8, -arc)
    return b


def colombage_pignon(b, m, y0, rng, tint=NOIR, large=0.16, sors=0.034, epais=0.13, entraits=(0.45,), poincon=True, liens=True, trous_libres=(), n=0.0, c=0.012, montants=(), arc=0.0):
    """Les pans de bois d'un pignon : deux arbalétriers sous le toit, des entraits (parts de la hauteur du triangle), un poinçon, des liens."""
    mid, rise = m.long / 2, m.pignon * m.long / 2
    k = dict(epais=epais, tint=tint, rng=rng, sors=sors, c=c, n=n)
    d = large / 2 * math.hypot(1, m.pignon)
    for sg in (-1, 1):
        piece(b, m, (mid + sg * mid, m.haut - d), (mid, m.haut + rise - d), large, **k)
    demi = lambda y: (m.haut + rise - d - y) / m.pignon - large * 0.4
    niveaux = [y0] + [m.haut + rise * e for e in entraits]
    for y in niveaux[1:]:
        w = demi(y)
        piece(b, m, (mid - w, y), (mid + w, y), large * 0.95, **{**k, 'sors': sors + 0.006})
    if poincon:
        piece(b, m, (mid, niveaux[-1]), (mid, m.haut + rise - d), large * 0.95, **k)
    for i, s in enumerate(montants):
        hi = min(niveaux[1] if len(niveaux) > 1 else 1e9, float(m.top(mid + s)) - d)
        piece(b, m, (mid + s, y0), (mid + s, hi), large * 0.9, **k)
    if liens and len(niveaux) > 1:
        y = niveaux[-1]
        w = demi(y)
        for sg in (-1, 1):
            piece(b, m, (mid + sg * w * 0.52, y + 0.02), (mid + sg * 0.04, y + (m.haut + rise - d - y) * 0.62), large * 0.72, arc=sg * arc, **{**k, 'sors': sors - 0.008})
    return b


# --- Rondins, planches ----------------------------------------------------------------------------------------------------

def sommiers(b, m, y, rng, tint, large=0.24, fam=None, nom=None, n=0.0, sors=0.06):
    """La grosse poutre qui porte l'étage, sculptée."""
    piece(b, m, (-0.02, y), (m.long + 0.02, y), large, 0.24, tint, rng, sors, n=n, c=0.018)
    if fam:
        frise(b, fam, nom, m.at(0.10, y, n + sors + 0.002), m.at(m.long - 0.10, y, n + sors + 0.002), m.n, large * 0.72, GRAVE[fam])


def appuyer(m, pas, bord=0.11):
    """Les poteaux d'un mur : aux angles, de part et d'autre de chaque baie, et ce qu'il faut entre."""
    fixes = [bord, m.long - bord]
    for t in m.trous:
        fixes += [t[0] - 0.12, t[1] + 0.12]
    fixes = sorted(fixes)
    P_ = [fixes[0]]
    for a, z in zip(fixes[:-1], fixes[1:]):
        dans = any(t[0] - 0.13 < (a + z) / 2 < t[1] + 0.13 for t in m.trous)
        n = 1 if dans else max(1, int(round((z - a) / pas)))
        P_ += list(np.linspace(a, z, n + 1)[1:])
    return P_


def motifs(m, P_, bande, haut_=('.',), angle='/', part=0.30):
    """Un étage ordonné : la bande des allèges court sous les appuis (ses motifs à tour de rôle, en miroir), une écharpe tient chaque angle,
    et le haut des autres travées suit « haut_ »."""
    n = len(P_) - 1
    out = []
    for i in range(n):
        mid = (P_[i] + P_[i + 1]) / 2
        fen = any(t[0] < mid < t[1] for t in m.trous)
        k = min(i, n - 1 - i)
        bas = bande[k % len(bande)]
        if i in (0, n - 1) and not fen and angle:
            out.append(angle if i == 0 else {'/': '\\', '\\': '/'}[angle])
        elif fen:
            out.append([(bas, 0.0, part)])
        else:
            h = haut_[k % len(haut_)]
            h = {'/': '\\', '\\': '/'}.get(h, h) if mid > m.long / 2 else h
            out.append([(bas, 0.0, part), (h, part + 0.001, 1.0)])
    return out


def rondins(b, m, y0, y1, r, rng, tint=NOIR, mat='chene', depasse=0.34, decale=0.0, cotes=9, mousse=(0.40, 0.44, 0.34), bout=(1.05, 1.02, 0.95), jeu=0.06):
    """Des rondins couchés d'un mur percé, qui dépassent aux angles ; de la mousse entre eux. decale : 0 ou r, un mur sur deux monte d'un demi-rondin."""
    crepir(b, m, mousse, 'crepi', y0, y1, rng, 0.0, 1.2, 0.2, -r * 0.45)
    n = int(math.ceil((y1 - y0) / (2 * r)))
    for i in range(n):
        y = y0 + r + decale + i * 2 * r
        if y > y1 + 0.2 * r:
            break
        libres = [(-depasse - r, m.long + depasse + r)]
        for t in m.trous:
            if t[2] < y + 0.55 * r and t[3] > y - 0.55 * r:
                libres = [(a, z) for u, v in libres for a, z in ((u, min(v, t[0])), (max(u, t[1]), v)) if z - a > 0.05]
        for u, v in libres:
            u2, v2 = (u + rng.uniform(-jeu, jeu) if u < 0 else u), (v + rng.uniform(-jeu, jeu) if v > m.long else v)
            k = max(2, int((v2 - u2) / 1.4) + 1)
            s = np.linspace(u2, v2, k)
            grume(b, m.at(s[0], y, -r * 0.35), m.at(s[-1], y, -r * 0.35), r * rng.uniform(0.97, 1.05), rng, mat, tints(rng, tint, 0.08), 2 if (u < 0 or v > m.long) else 0, bout, cotes, 0, 0.0, 0.0)
    return b


# --- Vantaux, portes, fenêtres ------------------------------------------------------------------------------------------

def vantail(rng, w, h, tint, mat='chene', sorte='planches', arc=None, ferrure=None, epais=0.045, planches=None, dos=True):
    """Un battant à plat, gonds en s = 0, sa belle face vers +z. arc(s) : la hauteur de son bord du haut.
    sorte : « planches » (debout, deux barres), « z » (barres et écharpe), « panneaux » (cadre et panneaux), « lames » (persienne)."""
    b = Bag()
    at = lambda s, y, z=0.0: np.array((s, y, z), float)
    top = arc or (lambda s: h)
    t = np.asarray(teinte(tint))

    def uni(sac, teinte_):                                                                                        # de loin : un panneau
        k = 1 if arc is None else 6
        ss = np.linspace(0, w, k + 1)
        hh = np.array([float(top(q)) for q in ss])
        for z in (epais, 0.0):
            for i in range(k):
                q = [at(ss[i], 0, z), at(ss[i + 1], 0, z), at(ss[i + 1], hh[i + 1], z), at(ss[i], hh[i], z)]
                quad(sac, 'bardage', *(q if z else q[::-1]), teinte_, tuple((p[0] / TILE['bardage'][0], -p[1] / TILE['bardage'][1]) for p in (q if z else q[::-1])))
    if sorte == 'panneaux':
        k = max(1, int(round(h / 0.75)))
        cloison(b, mat, at(0, 0, 0), X, Y, w, h, max(2, int(h / 0.16)), epais * 0.5, t * 0.86, rng, out=0.0)
        for s in (0.045, w - 0.045):
            planche(b, mat, at(s, 0, 0.018), at(s, top(s), 0.018), 0.09, epais, Z, t, 0.006, rng)
        for i in range(k + 1):
            y = 0.045 + (h - 0.09) * i / k
            planche(b, mat, at(0.09, y, 0.016), at(w - 0.09, y, 0.016), 0.09, epais, Z, t, 0.006, rng)
        for i in range(k):
            y = 0.045 + (h - 0.09) * (i + 0.5) / k
            block(b, mat, at(w / 2, y, 0.004), (w - 0.24, (h - 0.09) / k - 0.15, 0.022), t * 1.06, None, 0.022, 0, rng, 0.1)
    elif sorte == 'lames':
        for s in (0.03, w - 0.03):
            planche(b, mat, at(s, 0, 0.01), at(s, h, 0.01), 0.06, epais, Z, t, 0.005, rng)
        for y in (0.035, h / 2, h - 0.035):
            planche(b, mat, at(0.06, y, 0.010), at(w - 0.06, y, 0.010), 0.07, epais, Z, t, 0.005, rng)
        for y in np.arange(0.10, h - 0.08, 0.062):
            if abs(y - h / 2) > 0.05:
                poutre(b, mat, at(0.06, y, -0.008), at(w - 0.06, y, -0.008), 0.052, 0.012, unit((0, 0.55, 1)), t * 0.94, 0.003, rng)
    else:
        n = planches or max(2, int(round(w / 0.17)))
        for i in range(n):
            s0, s1 = i * w / n, (i + 1) * w / n
            y0, y1 = top(s0), top(s1)
            Ch.plank(b, mat, at((s0 + s1) / 2, 0, 0), at((s0 + s1) / 2, (y0 + y1) / 2, 0), w / n - 0.005, epais, Z, tints(rng, t, 0.07, 0.012), 0.008, rng, ((0, 0), (y0 - (y0 + y1) / 2, y1 - (y0 + y1) / 2)), back=dos)
        if sorte in ('planches', 'z'):
            ys = (0.16 * h, 0.82 * min(h, float(top(w * 0.1)), float(top(w * 0.9))))
            for y in ys:
                planche(b, mat, at(0.02, y, 0.026), at(w - 0.02, y, 0.026), min(0.11, w * 0.24), 0.028, Z, t * 0.90, 0.006, rng)
            if sorte == 'z':
                planche(b, mat, at(0.05, ys[0] + 0.05, 0.024), at(w - 0.05, ys[1] - 0.05, 0.024), min(0.10, w * 0.22), 0.024, Z, t * 0.88, 0.006, rng)
    if ferrure:
        fer, genre = ferrure
        ys = (0.17 * h, 0.82 * min(h, float(top(w * 0.1)), float(top(w * 0.9))))
        z = 0.030 if sorte in ('planches', 'z') else (0.022 if sorte == 'panneaux' else 0.012)
        z = 0.004 if sorte == 'nu' else z
        for y in ys:
            L = w * 0.84
            planche(b, 'forge', at(-0.02, y, z + 0.006), at(L, y, z + 0.006), 0.045, 0.008, Z, fer, 0.002)
            for s in np.linspace(0.05, L - 0.06, max(3, int(w / 0.16))):
                rivet(b, at(s, y, z + 0.006), Z, 0.010, 'forge', FER_CLAIR)
            if genre == 'crosses':                                                                              # deux crosses qui s'enroulent
                for sg in (-1, 1):
                    a = np.linspace(0, 1.35 * np.pi, 12)
                    rr = 0.075 * (1 - 0.55 * a / a[-1]) * min(1.0, w / 0.8)
                    o = at(L * 0.62, y + sg * 0.085 * min(1.0, w / 0.8), z)
                    pts = o + np.stack([np.sin(a) * rr + a * 0.012, -sg * np.cos(a) * rr, 0 * a + 0.006], 1)
                    tube(b, 'forge', pts, np.linspace(0.011, 0.005, 12), 5, tint=fer, flat=0.7, up=Z)
            elif genre == 'lance':
                q = np.array(((L - 0.01, y - 0.050), (L + 0.075, y), (L - 0.01, y + 0.050)))
                b.add('forge', np.stack([q[:, 0], q[:, 1], np.full(3, z + 0.006)], 1), ((0, 1, 2),), q * 3, fer)
        if w > 0.6:                                                                                               # l'anneau et sa platine
            o = at(w - 0.13, 0.47 * h, z)
            tournage(b, 'forge', [(0.055, 0), (0.055, 0.006), (0.030, 0.012), (0, 0.013)], o, Z, 12, fer)
            anneau(b, 'forge', o + (0, -0.050, 0.022), unit((0, 0.15, 1)), 0.052, 0.0085, FER_CLAIR, 14, 5)
    return de_loin.a_plat(Bag(), b, 'bardage', uni, Z)


def bardage(b, m, haut, mat, tint, board, thick, gap, rng, bas=None, ragged=0.0, battens=True, trous=None, **k):
    """Un mur de planches debout (chantier.boarding), de bas(s) à haut(s)."""
    plein, trous = Bag(), m.trous if trous is None else trous
    Ch.boarding(plein, m.at, m.n, haut, m.long, trous, mat, tint, board, thick, gap, rng, bas, ragged, battens, **k)
    y0 = min(float(bas(s)) for s in (0.0, m.long / 2, m.long)) if bas else 0.0
    plus = float(haut(m.long / 2)) - float(m.top(m.long / 2))
    haut_ = m if abs(plus) < 1e-6 else Mur(m.a, m.b, m.haut + plus, m.pignon)
    return _de_loin(b, plein, haut_, 'bardage', y0, float(haut_.top(m.long / 2)), thick * 0.5, trous)


def poser_vantail(b, m, s, y, n, leaf, angle, droite=False):
    """Pose un battant sur ses gonds, en s ; angle : 0 fermé (à plat dans le mur), positif : il s'ouvre vers dehors."""
    base = np.stack([m.d, UP, m.n], 1)
    if droite:                                                                                                    # gonds à droite : le battant est vu en miroir
        base = np.stack([-m.d, UP, m.n], 1)
        return b.merge(leaf, m.at(s, y, n), matrix=base @ turn(-angle))
    return b.merge(leaf, m.at(s, y, n), matrix=base @ turn(-angle))


class Ogive(float):
    """La flèche d'un arc brisé (plus haute que la demi-largeur de sa baie) : se donne partout où l'on donne la flèche d'un arc rond."""


def _brise(w, arc):
    """Un arc brisé, ce sont deux cercles : (l'écart de leur centre au milieu, leur rayon)."""
    f = max(float(arc), w / 2 + 1e-4)
    c = (f * f - w * w / 4) / w
    return c, w / 2 + c


def trace_arc(w, h, arc, t, d=0.0):
    """Les points (x compté du milieu, y) d'un arc, t de -1 (sa naissance à gauche) à 1 (à droite) ; d : de combien on s'en écarte vers dehors."""
    t = np.asarray(t, float)
    if isinstance(arc, Ogive):
        c, q = _brise(w, arc)
        q = q + d
        a = (1 - np.abs(t)) * np.arccos(np.clip(c / q, -1, 1))
        return np.where(t < 0, -1.0, 1.0) * (q * np.cos(a) - c), h - float(arc) + q * np.sin(a)
    r = (w * w / 4 + arc * arc) / (2 * arc)
    lim = math.asin(min(1.0, (w / 2) / r)) if arc <= w / 2 else math.pi / 2
    return np.sin(t * lim) * (r + d), h - r + np.cos(t * lim) * (r + d)


def arc_plein(w, h, fleche):
    """Le bord du haut d'une baie de largeur w, haute de h à son sommet, dont l'arc monte de « fleche » : rend y(s), s de 0 à w."""
    if not fleche:
        return lambda s: np.full(np.shape(s), h) if np.ndim(s) else h
    if isinstance(fleche, Ogive):
        c, r = _brise(w, fleche)
        return lambda s: h - float(fleche) + np.sqrt(np.maximum(r * r - (np.abs(np.asarray(s, float) - w / 2) + c) ** 2, 0))
    r = (w * w / 4 + fleche * fleche) / (2 * fleche)
    return lambda s: h - r + np.sqrt(np.maximum(r * r - (np.asarray(s, float) - w / 2) ** 2, 0))


def tympan(b, m, s0, w, y, top, h, mat, tint, n, rng, k=10):
    """Remplit le mur entre un arc et le haut du trou carré qui le contient."""
    s = np.linspace(0, w, k + 1)
    lo, hi = y + top(s), np.full(k + 1, y + h)
    P = np.stack([m.at(s0 + s, lo, np.full(k + 1, n)), m.at(s0 + s, hi, np.full(k + 1, n))], 1)
    uv = np.stack([np.stack([s, -lo], 1), np.stack([s, -hi], 1)], 1) / TILE[mat]
    c = np.broadcast_to(teinte(tint), P.shape)
    grid(b, mat, P, uv, c, np.broadcast_to(m.n, P.shape), True)
    return b


def embrasure(b, m, s0, s1, y0, y1, profond, mat='crepi', tint=(0.7, 0.68, 0.62), top=None, k=8, n=0.0, seuil=True):
    """L'épaisseur du mur autour d'une baie, du nu du mur (n) jusqu'au verre."""
    w, sac = s1 - s0, Bag()
    c = np.asarray(teinte(tint))
    bord = [(s0, y1 if top is None else y0 + float(top(0.0))), (s0, y0), (s1, y0), (s1, y1 if top is None else y0 + float(top(w)))]
    if top is None:
        tour = bord + [bord[0]]
    else:
        ss = np.linspace(w, 0, k + 1)
        tour = bord[:-1] + [(s0 + s, y0 + float(top(s))) for s in ss]
    for (a, u), (z, v) in zip(tour[:-1], tour[1:]):
        if not seuil and abs(u - y0) < 1e-6 and abs(v - y0) < 1e-6:
            continue
        k_ = 0.62 if v < u - 1e-6 or v > u + 1e-6 else (0.95 if abs(u - y0) < 1e-6 else 0.45)
        quad(sac, mat, m.at(a, u, n), m.at(z, v, n), m.at(z, v, n - profond), m.at(a, u, n - profond), c * k_)
    return de_loin.ajoute(b, sac, de_loin.TOUT)                                                                    # sans elle, on verrait entre les deux faces du mur


def plombs(b, m, s0, s1, y0, y1, n, pas=0.15, tint=(0.24, 0.25, 0.28), large=0.011, top=None, sorte='losanges'):
    """Les plombs d'un vitrail en losanges (ou en carreaux), d'une baie rectangulaire ou en arc."""
    w, h = s1 - s0, y1 - y0
    lim = top or (lambda s: h)

    def trait(p, q):
        t = np.linspace(0, 1, 40)
        pts = np.asarray(p, float) + (np.asarray(q, float) - p) * t[:, None]
        ok = (pts[:, 0] >= -1e-6) & (pts[:, 0] <= w + 1e-6) & (pts[:, 1] >= -1e-6) & (pts[:, 1] <= np.array([float(lim(min(max(s, 0), w))) for s in pts[:, 0]]) + 1e-6)
        if ok.sum() < 2:
            return
        i = np.where(ok)[0]
        p, q = pts[i[0]], pts[i[-1]]
        d = (q - p) / max(np.linalg.norm(q - p), 1e-6)
        o = np.array((-d[1], d[0])) * large / 2
        A = [p - o, q - o, q + o, p + o]
        quad(b, 'forge', *[m.at(s0 + a[0], y0 + a[1], n) for a in A], tint=tint)
    if sorte == 'losanges':
        r = 1.35                                                                                                   # losanges plus hauts que larges
        for k in np.arange(-math.ceil(h / r / pas), math.ceil((w + h / r) / pas) + 1) * pas:
            trait((k, 0), (k + h / r, h))
            trait((k, 0), (k - h / r, h))
    else:
        for s in np.arange(1, int(round(w / pas))) * w / max(1, round(w / pas)):
            trait((s, 0), (s, h))
        for y in np.arange(1, int(round(h / pas / 1.25))) * h / max(1, round(h / pas / 1.25)):
            trait((0, y), (w, y))
    return b


def cadre_arc(b, m, s, y, w, h, arc, large, epais, nu, rng, mat, tint):
    """Le bois cintré (en deux pièces si l'arc est brisé) qui suit le haut d'une baie."""
    for a, z in (((-1, 0), (0, 1)) if isinstance(arc, Ogive) else ((-1, 1),)):
        x, q = trace_arc(w, h, arc, np.linspace(a, z, 9 if isinstance(arc, Ogive) else 15), large / 2)
        if isinstance(arc, Ogive):
            x = np.abs(x) * (-1 if a < 0 else 1)
        ton = tints(rng, tint, 0.05)
        cintre, droit = Bag(), Bag()
        poutre(cintre, mat, m.at(s + x, y + q, np.full(len(x), nu - epais / 2)), None, large, epais, m.n, ton, 0.010, rng)
        de_loin.ajoute(b, cintre, de_loin.PRES)
        if de_loin.ACTIF:                                                                                          # de loin, un linteau droit au-dessus : une boîte autour de l'arc boucherait la baie
            u = s + np.array((x[0], x[-1]))
            poutre(droit, mat, m.at(u[0], y + h + large / 2, nu - epais / 2), m.at(u[1], y + h + large / 2, nu - epais / 2), large, epais, m.n, ton, 0.010, rng)
            de_loin.ajoute(b, droit, de_loin.LOIN)
    return b


def fenetre(b, m, s, y, w, h, rng, bois=('chene', FUME), profond=0.14, cadre=0.10, sors=0.045, meneaux=(1, 1), barre=0.045, plomb=None, volets=None, fleurs=None, arc=0.0, mur_=('crepi', (0.70, 0.67, 0.60)),
            verre=1.0, appui=True, linteau=0.0, percer=True, n=0.0, encadre=True, ouvrant=True, plomb_pas=0.15, vb=None):
    """Une fenêtre centrée en s, son bas en y : verre en retrait, croisée, embrasure, cadre et appui.
    meneaux : barres debout et couchées ; plomb : « losanges » ou « carreaux » ; arc : flèche du haut ; volets : dict(tint, sorte, ouvert, mat, ferrure) ;
    fleurs : dict(tons, bac) ; linteau : de combien il dépasse ; vb : le sac du verre et de son châssis (le jeu pourra l'ouvrir : on y tire)."""
    vb = b if vb is None else vb
    s0, s1, y1 = s - w / 2, s + w / 2, y + h
    if percer:
        m.percer(s0, s1, y, y1)
    mat, tint = bois
    t = np.asarray(teinte(tint))
    top = arc_plein(w, h, arc) if arc else None
    z = n - profond
    if top is None:
        quad(vb, 'vitre', m.at(s0, y, z), m.at(s1, y, z), m.at(s1, y1, z), m.at(s0, y1, z), verre, ((0.08, 0.92), (0.92, 0.92), (0.92, 0.08), (0.08, 0.08)))
    else:
        k = 12
        ss = np.linspace(0, w, k + 1)
        P = np.stack([m.at(s0 + ss, np.full(k + 1, y), np.full(k + 1, z)), m.at(s0 + ss, y + top(ss), np.full(k + 1, z))], 1)
        uv = np.stack([np.stack([0.08 + 0.84 * ss / w, np.full(k + 1, 0.92)], 1), np.stack([0.08 + 0.84 * ss / w, 0.92 - 0.84 * top(ss) / h], 1)], 1)
        grid(vb, 'vitre', P, uv, np.broadcast_to(teinte(verre), P.shape), np.broadcast_to(m.n, P.shape), True)
        tympan(b, m, s0, w, y, top, h, mur_[0], mur_[1], n, rng)
    embrasure(b, m, s0, s1, y, y1, profond + 0.004, mur_[0], mur_[1], top, n=n)
    if plomb:
        plombs(vb, m, s0, s1, y, y1, z + 0.006, plomb_pas, top=top, sorte=plomb)
    lim = (lambda q: h) if top is None else top
    if ouvrant:                                                                                                    # le châssis contre le verre
        for q in (barre / 2, w - barre / 2):
            planche(vb, mat, m.at(s0 + q, y, z + 0.035), m.at(s0 + q, y + float(lim(q)), z + 0.035), barre, 0.035, m.n, t * 0.95, 0.005, rng)
        planche(vb, mat, m.at(s0, y + barre / 2, z + 0.034), m.at(s1, y + barre / 2, z + 0.034), barre, 0.034, m.n, t * 0.95, 0.005, rng)
        if top is None:
            planche(vb, mat, m.at(s0, y1 - barre / 2, z + 0.034), m.at(s1, y1 - barre / 2, z + 0.034), barre, 0.034, m.n, t * 0.95, 0.005, rng)
    for k in range(1, meneaux[0] + 1):
        q = w * k / (meneaux[0] + 1)
        planche(vb, mat, m.at(s0 + q, y, z + 0.045), m.at(s0 + q, y + float(lim(q)), z + 0.045), barre * 1.15, 0.045, m.n, t, 0.006, rng)
    for k in range(1, meneaux[1] + 1):
        q = y + h * k / (meneaux[1] + 1)
        planche(vb, mat, m.at(s0, q, z + 0.040), m.at(s1, q, z + 0.040), barre, 0.040, m.n, t, 0.005, rng)
    if encadre:
        c = cadre
        for q in (s0 - c / 2, s1 + c / 2):
            planche(b, mat, m.at(q, y - 0.01, n + sors), m.at(q, y + float(lim(0.0 if q < s else w)) + (0.0 if arc else 0.01), n + sors), c, 0.07, m.n, tints(rng, t, 0.05), 0.009, rng)
        if arc:
            cadre_arc(b, m, s, y, w, h, arc, c, 0.07, n + sors, rng, mat, t)
        else:
            planche(b, mat, m.at(s0 - c - linteau, y1 + c / 2, n + sors + 0.012), m.at(s1 + c + linteau, y1 + c / 2, n + sors + 0.012), c * 1.1, 0.085, m.n, tints(rng, t, 0.05), 0.010, rng)
        if appui:
            poutre(b, mat, m.at(s0 - c - 0.05, y - 0.045, n + sors + 0.010), m.at(s1 + c + 0.05, y - 0.045, n + sors + 0.010), 0.17, 0.07, UP, tints(rng, t * 0.96, 0.05), 0.010, rng)
    if volets:
        v = {'sorte': 'z', 'mat': mat, 'tint': t, 'ouvert': 168, 'ferrure': (FER, 'droit'), 'epais': 0.034, **volets}
        vw = w / 2 + (cadre * 0.35 if encadre else 0.0)
        for sg in (-1, 1):
            haut = lim if not arc else (lambda q, g=sg: float(top(min(max((q if g > 0 else w / 2 - q) + (w / 2 if g > 0 else 0), 0), w))))
            leaf = vantail(rng, vw, h + 0.04, v['tint'], v['mat'], v['sorte'], None, v['ferrure'], v['epais'])
            if v.get('decor'):
                v['decor'](leaf, vw, h + 0.04)
            del haut
            poser_vantail(b, m, s0 - (cadre if encadre else 0.0) - 0.006 if sg < 0 else s1 + (cadre if encadre else 0.0) + 0.006, y - 0.02, n + sors + 0.022,
                          leaf if sg < 0 else leaf, v['ouvert'] + rng.uniform(-5, 5), droite=sg > 0)
    if fleurs:
        jardiniere(b, m, s, y - 0.10, w * 1.02, rng, n + sors + 0.02, **fleurs)
    return b


def jardiniere(b, m, s, y, w, rng, n=0.06, bac=('chene', VIEUX), tons=((0.95, 0.42, 0.38), (1.0, 0.96, 0.92)), cases=(7, 6, 3), haut=(0.24, 0.36), deborde=True):
    """Un bac de fleurs sous une fenêtre ; y : le haut du bac."""
    h, d = 0.17, 0.20
    mat, tint = bac
    planche(b, mat, m.at(s - w / 2, y - h / 2, n + d), m.at(s + w / 2, y - h / 2, n + d), h, 0.022, m.n, tint, 0.005, rng)
    for sg in (-1, 1):
        planche(b, mat, m.at(s + sg * w / 2, y - h / 2, n), m.at(s + sg * w / 2, y - h / 2, n + d), h, 0.022, m.d * sg, tint, 0.005, rng)
        q = m.at(s + sg * w * 0.36, y - h, n)
        poutre(b, 'forge', q + m.n * 0.02 - UP * 0.16, q + m.n * (d - 0.03), 0.022, 0.022, UP, FER, 0.004)
    quad(b, mat, m.at(s - w / 2, y - h, n), m.at(s - w / 2, y - h, n + d), m.at(s + w / 2, y - h, n + d), m.at(s + w / 2, y - h, n), np.asarray(teinte(tint)) * 0.5)
    quad(b, 'terre', m.at(s - w / 2, y - 0.03, n + d), m.at(s + w / 2, y - 0.03, n + d), m.at(s + w / 2, y - 0.03, n), m.at(s - w / 2, y - 0.03, n), 0.45)
    k = max(4, int(w / 0.085))
    for ton in tons:
        pts = m.at(s + rng.uniform(-w / 2 + 0.05, w / 2 - 0.05, k), np.full(k, y - 0.02), n + rng.uniform(0.03, d - 0.03, k))
        plantes(b, rng, pts, cases, haut, ton, 2, 1.0, vers_=m.n * 0.20)
    if deborde:                                                                                                    # quelques tiges de lierre qui retombent
        for _ in range(max(3, int(w / 0.22))):
            o = m.at(s + rng.uniform(-w / 2, w / 2), y - 0.02, n + d + 0.012)
            rameaux(b, 'lierre', [o], [-UP + rng.normal(0, 0.25, 3)], [m.n], [rng.uniform(0.20, 0.34)], [int(rng.integers(2, 4))], [tints(rng, (0.94, 1.0, 0.82), 0.10, 0.03)], [m.n + UP * 0.4], 2, 1.0, rng=rng)
    return b


def porte(b, m, s, w, h, rng, bois=('chene', VIEUX), cadre=('chene', FUME), large=0.16, arc=0.0, ouverte=70, sorte='planches', ferrure=(FER, 'crosses'), profond=0.20, sors=0.05, mur_=('crepi', (0.60, 0.57, 0.50)),
          droite=False, percer=True, n=0.0, deux=False, encadre=True, linteau=0.10, decor=None, seuil=('roc', (0.70, 0.71, 0.74)), y=0.0, planches=None, gonds=None):
    """Une porte centrée en s : trou, embrasure, cadre, seuil et battant (deux : une porte à deux battants), ouvert vers dedans.
    gonds : à quelle profondeur pend le battant (par défaut dans l'embrasure ; au ras du mur du dedans, il peut s'ouvrir tout contre lui)."""
    s0, s1 = s - w / 2, s + w / 2
    if percer:
        m.percer(s0, s1, y, y + h)
    top = arc_plein(w, h, arc) if arc else None
    embrasure(b, m, s0, s1, y, y + h, profond + 0.05, mur_[0], mur_[1], top, n=n, seuil=False)
    if arc:
        tympan(b, m, s0, w, y, top, h, mur_[0], mur_[1], n, rng)
    lim = top or (lambda q: h)
    vw = w / 2 if deux else w
    for sg in ((-1, 1) if deux else ((1,) if droite else (-1,))):
        bord = (lambda q, g=sg: float(lim(min(max(q if g < 0 else w - q, 0.0), w))) - 0.02)
        leaf = vantail(rng, vw - 0.012, h - 0.02, bois[1], bois[0], sorte, bord, ferrure, 0.055, planches)
        if decor:
            decor(leaf, vw - 0.012, h - 0.02)
        poser_vantail(b, m, s0 + 0.006 if sg < 0 else s1 - 0.006, y + 0.015, n - profond + 0.05 if gonds is None else n - gonds, leaf, -ouverte, droite=sg > 0)
    if encadre:
        mat, tint = cadre
        t = np.asarray(teinte(tint))
        for sg in (-1, 1):
            q = s + sg * (w / 2 + large / 2)
            piece(b, m, (q, y), (q, y + float(lim(0.0)) + (0.0 if arc else 0.01)), large, 0.14, t, rng, sors, mat, chevilles=0, n=n)
        if arc:
            cadre_arc(b, m, s, y, w, h, arc, large, 0.14, n + sors, rng, mat, t)
        else:
            piece(b, m, (s0 - large - linteau, y + h + large * 0.55), (s1 + large + linteau, y + h + large * 0.55), large * 1.15, 0.17, t, rng, sors + 0.02, mat, n=n)
    if seuil:
        block(b, seuil[0], m.at(s, y - 0.03, n + 0.10), np.abs(m.d) * (w + 0.36) + np.abs(m.n) * 0.52 + UP * 0.16, seuil[1], None, 0.03, 0.008, rng, 0.3)
    return b


def dedans(b, c, rng, epais=0.25, sol=0.06, murs=(0.52, 0.46, 0.38), plancher=('chene', VIEUX), haut=None, lueur='ff9a48', force=1.5, ou=(0.0, 1.0, 0.0)):
    """Ce qu'on devine par la porte ouverte : le plancher, l'envers des murs, un plafond sombre, la lumière du foyer."""
    e, (cx, cz) = epais, c.centre
    x, z, h = c.W / 2 - e, c.D / 2 - e, c.H if haut is None else haut
    A, B_, C, D_ = (cx - x, sol, cz + z), (cx + x, sol, cz + z), (cx + x, sol, cz - z), (cx - x, sol, cz - z)
    quad(b, plancher[0], A, B_, C, D_, np.asarray(teinte(plancher[1])) * 0.8)
    for p, q, trous in ((D_, C, None), (C, B_, None), (A, D_, None)):                                                # le fond et les côtés, vus de dedans
        m = Mur(p, q, h - sol)
        crepir(b, m, murs, 'crepi', 0, h - sol, rng, 0.0, 1.1, 0.5, 0.0, [])
    quad(b, 'chene', (cx - x, h, cz - z), (cx + x, h, cz - z), (cx + x, h, cz + z), (cx - x, h, cz + z), 0.30)
    if lueur:
        o = (cx + ou[0], ou[1], cz + ou[2])
        b.lights.append([*o, lueur, max(c.W, c.D) * 0.85, force * 1.8, force * 0.5])                                   # la dernière : sa force en plein jour
    return b


_GRILLE = np.random.default_rng(77).random((64, 64))


def bruit(x, z, taille, graine=0):
    """Bruit doux de 0 à 1 : des taches de « taille » mètres."""
    from scipy import ndimage
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
    q = np.stack([(x / taille + 17.3 * graine).ravel(), (z / taille + 9.1 * graine).ravel()])
    return ndimage.map_coordinates(_GRILLE, q, order=3, mode='grid-wrap').reshape(x.shape)


def nappes(x, z, part, graine=0, taille=1.1):
    """La mousse en nappes irrégulières : 0 à 1. part : ce qu'elle couvre à peu près."""
    n = 0.52 * bruit(x, z, taille, graine) + 0.30 * bruit(x, z, taille * 0.42, graine + 1) + 0.18 * bruit(x, z, taille * 0.17, graine + 2)
    return np.clip((n - (0.72 - 0.44 * part)) * 5.5, 0, 1)


# --- Toits --------------------------------------------------------------------------------------------------------------

class Chaume:
    """Un toit de chaume épais, faîte le long de x : rives et égouts arrondis, gerbes tranchées dessous. y(x, z) : sa surface, pour y poser le reste.
    leve : [(x, large, haut, côté)] le chaume se soulève au-dessus d'une porte (côté 1 : devant, -1 : derrière) ; coule : flèche du faîte ;
    yeux : [(x, z, large, haut)] une lucarne en sourcil : le chaume monte jusqu'à z puis s'arrête net, au-dessus d'une petite fenêtre."""

    def __init__(self, c, rng, debord=0.60, cote=0.55, epais=0.36, rond=0.20, vagues=0.030, leve=(), coule=0.06, rangs=0, lippe=0.045, bout=0.55, yeux=()):
        self.yeux = yeux
        self.c, self.rng, self.epais, self.rond, self.leve, self.coule, self.rangs, self.lippe, self.bout = c, rng, epais, rond, leve, coule, rangs, lippe, bout
        self.p = c.pente
        self.zm, self.xm = c.D / 2 + debord, c.W / 2 + cote
        self.ev = epais * math.hypot(1, self.p)
        self.r = epais * 1.1
        self.f = rng.uniform(0.7, 2.4, (6, 2)) * rng.choice((-1, 1), (6, 2))
        self.o = rng.uniform(0, 6.28, 6)
        self.vagues = vagues

    def onde(self, x, z, k=1.0):
        return sum(np.sin(self.f[i, 0] * x * k + self.f[i, 1] * z * k + self.o[i]) for i in range(6)) / 6

    def dessous(self, x, z):
        return self.c.faite - self.p * np.abs(z) + self.souleve(x, z) - self.coule * (1 - (np.asarray(x, float) / self.xm) ** 2)

    def souleve(self, x, z):
        out = 0.0 * (np.asarray(x, float) + np.asarray(z, float))
        for x0, large, haut, cote in self.leve:
            loin = np.clip((np.asarray(z, float) * cote - 0.30 * self.zm) / (0.70 * self.zm), 0, 1.2)
            out = out + haut * np.exp(-((np.asarray(x, float) - x0) / large) ** 2) * loin ** 1.6
        for x0, zl, large, haut in self.yeux:
            z_ = np.asarray(z, float) * np.sign(zl)
            t = np.clip((z_ - 0.12 * abs(zl)) / (0.88 * abs(zl)), 0, 1) * (z_ <= abs(zl))
            out = out + haut * np.exp(-((np.asarray(x, float) - x0) / large) ** 2) * t
        return out

    def rive(self, x, z):
        """La part de l'épaisseur qui reste près des bords : 1 au milieu du toit."""
        r = self.r
        k = np.clip((np.abs(x) - self.xm + r) / r, 0, 1)
        g = np.clip((np.abs(z) - self.zm + r) / r, 0, 1)
        return (1 - self.bout + self.bout * np.sqrt(np.maximum(1 - k * k, 0))) * (1 - self.bout + self.bout * np.sqrt(np.maximum(1 - g * g, 0)))

    def y(self, x, z, gradin=True):
        x, z = np.asarray(x, float), np.asarray(z, float)
        w = self.rond
        base = self.dessous(x, z) - self.p * (np.sqrt(z * z + w * w) - np.abs(z)) * 0.9
        out = base + self.ev * self.rive(x, z) + self.vagues * self.onde(x, z)
        if self.rangs and gradin:
            t = np.clip((np.abs(z) - 0.35) / (self.zm - 0.35), 0, 0.99999) * self.rangs
            out = out + self.lippe * ((t % 1.0) - 0.5) * (np.abs(z) > 0.35)
        return out

    def normale(self, x, z):
        e = 0.03
        gx = (self.y(np.asarray(x) + e, z, False) - self.y(np.asarray(x) - e, z, False)) / (2 * e)
        gz = (self.y(x, np.asarray(z) + e, False) - self.y(x, np.asarray(z) - e, False)) / (2 * e)
        return unit(np.stack([-gx, np.ones_like(gx), -gz], -1))

    def poser(self, b, tint=CHAUME_OR, mousse=0.0, vert=(0.56, 0.80, 0.52), pas=0.20, coupe=(0.62, 0.58, 0.52), frange=0.15, serre=0.085, brins=0, sombre_bas=0.80, dessous=('chene', VIEUX), tache=0.16, trou=None):
        """Dessine le chaume. mousse : 0 à 1, en nappes ; brins : fétus qui s'échappent, par mètre carré ; trou(x, z) : là où il n'y en a pas (une lucarne)."""
        rng, xm, zm = self.rng, self.xm, self.zm
        r = self.r
        bout_ = lambda m: -(m - r + r * np.sin(np.linspace(np.pi / 2, 0, 6)))
        X_ = np.concatenate([bout_(xm), _partager(-xm + r, xm - r, pas)[1:-1], -bout_(xm)[::-1]])
        bords = [0.35 + (zm - 0.35) * k / self.rangs for k in range(1, self.rangs)] if self.rangs else []
        nets = [abs(o[1]) for o in self.yeux]
        demi = np.concatenate([_partager(0, zm - r, pas, [0.12, 0.35] + [q for q in bords + nets if q < zm - r]), zm - r + r * np.sin(np.linspace(0, np.pi / 2, 7))[1:]])
        fin = []
        for q in demi:                                                                                             # deux lignes à chaque gradin : l'une dessus, l'autre dessous
            if any(abs(q - g) < 1e-9 for g in bords + nets):
                fin += [q - 1e-4, q + 1e-4]
            else:
                fin.append(q)
        demi = np.array(fin)
        reg = demi.copy()                                                                                          # où prendre la normale : jamais à cheval sur une marche
        for g in nets:
            reg[np.abs(demi - (g - 1e-4)) < 1e-6] -= 0.05
            reg[np.abs(demi - (g + 1e-4)) < 1e-6] += 0.05
        for o in self.yeux:                                                                                        # la lucarne veut des colonnes plus serrées
            X_ = np.unique(np.round(np.concatenate([X_, np.linspace(o[0] - 2.2 * o[2], o[0] + 2.2 * o[2], 25)]), 4))
        X_ = X_[np.concatenate([[True], np.diff(X_) > 0.02])]
        X_ = np.clip(X_, -xm, xm)
        t0 = np.asarray(teinte(tint))
        for sg in (1, -1):
            G, H_ = np.meshgrid(X_, demi * sg, indexing='ij')
            P = np.stack([G, self.y(G, H_), H_], -1)
            N_ = self.normale(G, np.broadcast_to(reg * sg, G.shape))
            s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(demi), self.p * np.diff(demi)))])
            uv = np.stack([np.broadcast_to(s[None], G.shape) + 0.05 * self.onde(G, H_, 2.2), G + 0.04 * self.onde(H_, G, 2.0)], -1) / TILE['chaume'][0] + rng.random(2)
            c = t0[None, None] * (1 + tache * self.onde(G, H_ * 0.6, 1.6) + 0.06 * self.onde(G, H_, 5.0))[..., None]
            if self.rangs:                                                                                         # sous chaque gradin, une ligne d'ombre
                t = np.clip((np.abs(H_) - 0.35) / (zm - 0.35), 0, 0.99999) * self.rangs % 1.0
                c = c * (0.80 + 0.24 * np.clip(t * 3, 0, 1))[..., None]
            if mousse:
                g = nappes(G, H_ * 1.3, mousse + 0.14 * (np.abs(H_) / zm - 0.5), int(self.o[0] * 9))[..., None] * 0.85
                c = c * (1 - g) + c * np.asarray(vert) * g * 1.05
            c = c * (1 - (1 - sombre_bas) * np.clip((np.abs(H_) - zm + r) / r, 0, 1) ** 2)[..., None]
            if trou is None:
                grid(b, 'chaume', P, uv, np.clip(c, 0, 1), N_, sg < 0)
            else:
                nu, nv = G.shape
                i, j = np.meshgrid(np.arange(nu - 1), np.arange(nv - 1), indexing='ij')
                mx, mz = (G[:-1, :-1] + G[1:, 1:]) / 2, (H_[:-1, :-1] + H_[1:, 1:]) / 2
                o = (i * nv + j)[~trou(mx, mz)]
                f = np.concatenate([np.stack([o, o + 1, o + nv], 1), np.stack([o + 1, o + nv + 1, o + nv], 1)])
                b.add('chaume', P.reshape(-1, 3), f[:, ::-1] if sg < 0 else f, uv.reshape(-1, 2), np.clip(c, 0, 1).reshape(-1, 3), N_.reshape(-1, 3))
            # la tranche de l'égout : le bout des gerbes
            e0 = P[:, -1]
            zi = zm - 0.55 * self.ev * (1 - self.bout) - 0.05
            e1 = np.stack([X_, self.dessous(X_, np.full(len(X_), zi * sg)) + 0.01, np.full(len(X_), zi * sg)], 1)
            Q = np.stack([e0, (e0 + e1) / 2 + (0, -0.02, 0.0), e1], 1)
            uv = np.stack([np.repeat(X_[:, None], 3, 1), np.broadcast_to(np.array((0, 0.14, 0.28))[None], (len(X_), 3))], -1) / TILE['paille'][0]
            co = np.asarray(coupe)[None, None] * np.array((1.0, 0.72, 0.50))[None, :, None] * np.ones((len(X_), 3, 1))
            nn = np.broadcast_to(unit((0, -0.75, sg)), Q.shape)
            grid(b, 'paille', Q, uv, co, nn, sg < 0)
            # dessous, jusqu'au mur
            zw = self.c.D / 2 - 0.05
            q0, q1 = e1, np.stack([X_, self.dessous(X_, np.full(len(X_), zw * sg)), np.full(len(X_), zw * sg)], 1)
            Q = np.stack([q0, q1], 1)
            uv = np.stack([np.repeat(X_[:, None], 2, 1), np.broadcast_to(np.array((0, zi - zw))[None], (len(X_), 2))], -1) / TILE[dessous[0]]
            grid(b, dessous[0], Q, uv, np.broadcast_to(np.asarray(teinte(dessous[1])) * 0.55, Q.shape), np.broadcast_to((0, -1.0, 0), Q.shape), sg < 0)
            if frange:
                k = int(2 * xm / serre)
                x = np.linspace(-xm + 0.05, xm - 0.05, k) + rng.uniform(-0.03, 0.03, k)
                z = np.full(k, zm * sg)
                feet = np.stack([x, self.y(x, z) - 0.02, z - 0.03 * sg], 1)
                cartes(b, 'fetus', feet, (0, -1.0, 0.42 * sg), X, frange * rng.uniform(0.7, 1.25, k), (0, 1), t0 * 1.02, rng, unit((0, 0.5, sg)), 0.16, 2.1)
                for g in bords:
                    k2 = int(2 * xm / (serre * 1.15))
                    x = np.linspace(-xm + 0.10, xm - 0.10, k2) + rng.uniform(-0.03, 0.03, k2)
                    z = np.full(k2, (g - 0.02) * sg)
                    if trou is not None:
                        ok = ~trou(x, z)
                        x, z = x[ok], z[ok]
                    feet = np.stack([x, self.y(x, z) + 0.004, z], 1)
                    d = unit((0, -self.p, sg))
                    cc = t0 * (1 + 0.10 * self.onde(x, z, 1.6))[:, None]
                    if mousse:
                        q = nappes(x, z * 1.3, mousse + 0.14 * (g / zm - 0.5), int(self.o[0] * 9))[:, None] * 0.85
                        cc = cc * (1 - q) + cc * np.asarray(vert) * q
                    cartes(b, 'fetus', feet, d + UP * 0.10, X, frange * rng.uniform(0.7, 1.2, len(x)), (0, 1), np.clip(cc, 0, 1), rng, unit((0, 1, self.p * sg)), 0.10, 2.1)
        # les deux rives : une tranche droite, du dessus vers le dessous
        Zs = np.concatenate([-demi[::-1], demi[1:]])
        for sx in (-1, 1):
            x = np.full(len(Zs), xm * sx)
            hi, lo = self.y(x, Zs), self.dessous(x, Zs) + 0.005
            lo = np.minimum(lo, hi - 0.02)
            Q = np.stack([np.stack([x, hi, Zs], 1), np.stack([x - 0.03 * sx, (hi + lo) / 2, Zs], 1), np.stack([x - 0.10 * sx, lo, Zs], 1)], 1)
            uv = np.stack([np.repeat(Zs[:, None] * math.hypot(1, self.p), 3, 1), np.broadcast_to(np.array((0, 0.17, 0.34))[None], (len(Zs), 3))], -1) / TILE['paille'][0]
            co = np.asarray(coupe)[None, None] * np.array((1.0, 0.80, 0.52))[None, :, None] * np.ones((len(Zs), 3, 1))
            grid(b, 'paille', Q, uv, co, np.broadcast_to(unit((sx, -0.25, 0)), Q.shape), sx > 0)
            xw = self.c.W / 2 - 0.05
            Q = np.stack([Q[:, 2], np.stack([np.full(len(Zs), xw * sx), self.dessous(np.full(len(Zs), xw * sx), Zs), Zs], 1)], 1)
            uv = np.stack([np.repeat(Zs[:, None], 2, 1), np.broadcast_to(np.array((0, xm - xw))[None], (len(Zs), 2))], -1) / TILE[dessous[0]]
            grid(b, dessous[0], Q, uv, np.broadcast_to(np.asarray(teinte(dessous[1])) * 0.55, Q.shape), np.broadcast_to((0, -1.0, 0), Q.shape), sx > 0)
            if frange:
                k = int(2 * zm * 1.3 / serre)
                z = np.linspace(-zm + 0.05, zm - 0.05, k)
                x = np.full(k, xm * sx)
                feet = np.stack([x - 0.03 * sx, self.y(x, z) - 0.03, z], 1)
                s = np.sign(z)[:, None]
                cartes(b, 'fetus', feet, np.array((0.55 * sx, -0.75, 0)) + s * np.array((0, -0.15, 0.4)), Z, frange * 0.85 * rng.uniform(0.7, 1.2, k), (0, 1), t0 * 0.98, rng, unit((sx, 0.4, 0)), 0.16, 2.1)
        if brins:
            k = int(brins * 4 * xm * zm)
            x, z = rng.uniform(-xm + 0.2, xm - 0.2, k), rng.uniform(-zm + 0.2, zm - 0.2, k)
            P = np.stack([x, self.y(x, z), z], 1)
            bouchon(b, P, self.normale(x, z), rng, 0.13, t0, penche=0.7, bas=0.3)
        return b

    def faitage(self, b, tint=CHAUME_OR, demi=0.62, creux=0.20, pas=0.62, epais=0.055, forme='festons', baguettes=('chene', MIEL), croix=True, n=None):
        """Le chapeau du faîte : un second lit de chaume au bord découpé (« festons », « pointes », « droit »), cousu de baguettes de noisetier."""
        rng, xm = self.rng, self.xm - 0.02
        k = n or int(2 * xm / 0.055)
        X_ = np.linspace(-xm, xm, k)
        ph = (X_ / pas) % 1.0
        bord = {'festons': np.sqrt(np.maximum(1 - (2 * ph - 1) ** 2, 0)), 'pointes': 1 - np.abs(2 * ph - 1), 'droit': np.ones(k)}[forme]
        zc = demi - creux + creux * bord
        s = np.array((0, 0.10, 0.22, 0.4, 0.6, 0.8, 0.93, 1.0, 1.0))
        e = np.array((1, 1, 1, 1, 1, 1, 1, 0.92, -0.2)) * epais
        t0 = np.asarray(teinte(tint))
        for sg in (1, -1):
            G = np.repeat(X_[:, None], len(s), 1)
            H_ = zc[:, None] * s[None] * sg
            n_ = self.normale(G, H_)
            P = np.stack([G, self.y(G, H_, False), H_], -1) + n_ * e[None, :, None]
            uv = np.stack([np.abs(H_) * math.hypot(1, self.p), G], -1) / TILE['chaume'][0] + rng.random(2)
            c = t0[None, None] * (1.04 + 0.10 * self.onde(G, H_, 2.0))[..., None] * np.array((1, 1, 1, 1, 1, 1, 0.98, 0.72, 0.45))[None, :, None]
            grid(b, 'chaume', P, uv, np.clip(c, 0, 1), n_, sg < 0)
        for sx in (-1, 1):                                                                                         # ses deux bouts
            z = np.linspace(-1, 1, 13) * zc[0 if sx < 0 else -1]
            x = np.full(13, xm * sx)
            p = np.stack([x, self.y(x, z, False), z], 1)
            nn = self.normale(x, z)
            Q = np.stack([p + nn * epais, p - nn * 0.02], 1)
            uv = np.stack([np.repeat(z[:, None], 2, 1), np.broadcast_to(np.array((0, 0.1))[None], (13, 2))], -1)
            grid(b, 'paille', Q, uv, np.broadcast_to((0.62, 0.58, 0.52), Q.shape), np.broadcast_to((sx, 0, 0.0), Q.shape), sx > 0)
        if baguettes:
            mat, ton = baguettes
            for sg in (1, -1):
                lignes = [(demi - creux) * 0.40, (demi - creux) * 0.92]
                for zz in lignes:
                    x = np.linspace(-xm + 0.04, xm - 0.04, int(xm * 2 / 0.35))
                    z = np.full(len(x), zz * sg)
                    P = np.stack([x, self.y(x, z, False), z], 1) + self.normale(x, z) * (epais + 0.010)
                    tube(b, mat, P, 0.013, 5, tint=tints(rng, ton, 0.05))
                if croix:
                    m = int(2 * xm / (pas * 0.5))
                    xs = np.linspace(-xm + 0.06, xm - 0.06, m + 1)
                    for i in range(m):
                        for a, z in ((0, 1), (1, 0)):
                            t = np.linspace(0, 1, 4)
                            x = xs[i] + (xs[i + 1] - xs[i]) * t
                            zz = (lignes[a] + (lignes[z] - lignes[a]) * t) * sg
                            P = np.stack([x, self.y(x, zz, False), zz], 1) + self.normale(x, zz) * (epais + 0.016 + 0.006 * a)
                            tube(b, mat, P, 0.010, 4, tint=tints(rng, ton, 0.06), caps=False)
        return b


UNIS = {'ardoise': 'ardoises', 'tuile': 'tuiles'}                                                                   # de loin, la matière d'un toit couvert pièce à pièce


def bardeaux(b, faite, egout, rangs, mat='chene', tint=FUME, rng=None, large=0.16, epais=0.016, *a, **k):
    """Un pan couvert pièce à pièce (objets.py) ; de loin, une seule face."""
    pieces, (f0, f1), (e0, e1), uni = Bag(), faite, egout, UNIS.get(mat, 'bardage')
    pan_de_bardeaux(pieces, faite, egout, rangs, mat, tint, rng, large, epais, *a, **k)
    n = unit(np.cross(np.asarray(e1) - e0, (np.asarray(f0) + f1 - e0 - e1) / 2))
    return de_loin.a_plat(b, pieces, uni, lambda sac, teinte_: quad(sac, uni, *(np.asarray(q) + n * epais * 1.5 for q in (e0, e1, f1, f0)), teinte_), n)


def couvrir(b, c, rng, debord=0.45, cote=0.45, mat='tuile', tint=TERRE_CUITE, rang=0.24, large=0.20, epais=0.018, forme='ecaille', mousse=0.0, spread=0.12, hue=0.014, recouvre=1.45, bois=('chene', FUME), chevrons=0.62,
            coule=0.05, leve=0.07, dessous=True, irregulier=0.5, cotes=(1, -1), vert=(0.70, 0.76, 0.56), dessin=None, tuiles=True):
    """Un toit à deux pentes couvert pièce à pièce : tuiles, ardoises ou bardeaux, posés sur des voliges et des chevrons qui dépassent.
    Rend la hauteur du faîte fini. coule : flèche du faîte (le toit d'une vieille maison) ; dessin(x, montée, teinte) : un motif de couleurs."""
    t = Bag()
    p, k = c.pente, math.hypot(1, c.pente)
    ze, xm, yr = c.D / 2 + debord, c.W / 2 + cote, c.faite
    cx, cz = c.centre
    ye = yr - p * ze
    rangs = max(2, int(round(ze * k / rang)))
    for s in cotes:
        n = np.array((0, 1, s * p)) / k
        g, d = (-xm, xm) if s > 0 else (xm, -xm)
        up = n * leve
        if tuiles:
            pieces = Bag()
            pan_de_bardeaux(pieces, (np.array((g, yr, 0)) + up, np.array((d, yr, 0)) + up), (np.array((g, ye, s * ze)) + up, np.array((d, ye, s * ze)) + up), rangs, mat, tint, rng, large, epais, recouvre, forme, irregulier, spread, hue, mousse, vert, dessin)

            def pan(sac, teinte_, s=s, g=g, d=d, n=n, up=up, uni=UNIS.get(mat, 'bardage')):
                G, T_ = np.meshgrid(np.linspace(g, d, 2 + int(2 * xm / 3.0) if coule else 2), np.array((0.0, 1.0)), indexing='ij')
                Q = np.stack([G, ye + (yr - ye) * T_, s * ze * (1 - T_)], -1) + up + n * epais * 1.5
                grid(sac, uni, Q, np.stack([G * s, -T_ * ze * k], -1) / TILE[uni], np.broadcast_to(teinte_, Q.shape), np.broadcast_to(n, Q.shape))
            de_loin.a_plat(t, pieces, UNIS.get(mat, 'bardage'), pan, n)
            if de_loin.ACTIF:                                                                                      # sous les pièces, un lit sombre : le soleil ne passe pas entre elles
                lit = Bag()
                pan(lit, np.asarray(teinte(tint)) * 0.45, up=up * 0.93 - n * epais * 1.5, uni=mat)
                t.merge(de_loin.marque(lit, de_loin.PRES))
        if dessous:
            G, T_ = np.meshgrid(np.linspace(g, d, max(3, int(2 * xm / 0.9))), np.linspace(0, 1, 5), indexing='ij')                     # les voliges, vues de dessous
            Q = np.stack([G, ye + (yr - ye) * T_, s * ze * (1 - T_)], -1) + up * 0.9
            uv = np.stack([G, T_ * ze * k], -1) / TILE[bois[0]]
            grid(t, bois[0], Q, uv, np.broadcast_to(np.asarray(teinte(bois[1])) * 0.55, Q.shape), np.broadcast_to(-n, Q.shape))
            planche(t, bois[0], np.array((g, ye - 0.012, s * (ze + 0.004))) + up * 0.55, np.array((d, ye - 0.012, s * (ze + 0.004))) + up * 0.55, 0.075, 0.022, (0, 0, s), np.asarray(teinte(bois[1])) * 0.85, 0.005, rng, n=max(3, int(2 * xm / 0.9)))
            for x in np.linspace(-xm + 0.10, xm - 0.10, max(2, int(round(2 * xm / chevrons)))):
                a = np.array((x, ye, s * ze)) - n * 0.045 + (0, 0.02 * p, -s * 0.02)
                poutre(t, bois[0], a + unit((0, p, -s)) * (debord * k + 0.25), a, 0.085, 0.115, n, tints(rng, bois[1], 0.06), 0.012, rng, sans=('dessus',))
    if coule:
        t.bend(lambda v: v - np.stack([0 * v[:, 0], coule * (1 - np.clip(np.abs(v[:, 0]) / xm, 0, 1) ** 2) * np.clip((v[:, 1] - ye) / (yr - ye), 0, 1), 0 * v[:, 0]], 1))
    b.merge(t, (cx, 0, cz))
    return yr + leve * k


def faitieres(b, c, rng, y, cote=0.45, r=0.13, long=0.36, mat='tuile', tint=TERRE_CUITE, coule=0.05, epais=0.016, mortier=(0.80, 0.77, 0.70), spread=0.08):
    """Les tuiles rondes du faîte, l'une sur l'autre."""
    xm = c.W / 2 + cote
    cx, cz = c.centre
    n = max(2, int(round(2 * xm / long)))
    a = np.linspace(-1.25, 1.25, 8)
    fl = lambda x: -coule * (1 - np.clip(np.abs(x) / xm, 0, 1) ** 2)
    for i in range(n):
        x0, x1 = -xm + 2 * xm * i / n - 0.03, -xm + 2 * xm * (i + 1) / n
        r0, r1 = r * 1.10, r * 0.98
        P = np.stack([np.stack([np.full(8, x), y + fl(x) - r * 0.62 + np.cos(a) * q, np.sin(a) * q * 1.12], 1) for x, q in ((x0, r0), (x1, r1))])
        nn = np.broadcast_to(np.stack([0 * a, np.cos(a), np.sin(a)], 1)[None], P.shape)
        uv = np.stack([np.broadcast_to(np.array((x0, x1))[:, None], (2, 8)), np.broadcast_to((a * r)[None], (2, 8))], -1) / TILE[mat] + rng.random(2)
        cc = tints(rng, tint, spread, 0.012)
        grid(b, mat, P + (cx, 0, cz), uv, np.broadcast_to(cc, P.shape), nn, False)
        R = np.stack([P[0], P[0] + np.stack([0 * a, -np.cos(a) * epais * 1.4, -np.sin(a) * epais * 1.4], 1)], 1)                 # la tranche du bord
        grid(b, mat, R + (cx, 0, cz), uv[:1].repeat(2, 0).transpose(1, 0, 2), np.broadcast_to(cc * 0.62, R.shape), np.broadcast_to((-1.0, 0, 0), R.shape), False)
    for sx in (-1, 1):
        x = xm * sx
        pts = np.stack([np.full(8, x), y + fl(x) - r * 0.62 + np.cos(a) * r * 0.97, np.sin(a) * r * 1.08], 1) + (cx, 0, cz)
        b.add('crepi', np.vstack([pts, [(x + cx, y - r * 0.6, cz)]]), [((8, i, i + 1) if sx < 0 else (8, i + 1, i)) for i in range(7)], np.vstack([pts[:, 1:], [(0, 0)]]), mortier)
    return b


def rives(b, c, rng, y, cote=0.45, debord=0.45, large=0.22, epais=0.045, mat='chene', tint=FUME, frise_=None, croise=0.0, coule=0.05, bas=0.0, bouts=None, cotes=(-1, 1)):
    """Les planches de rive des deux pignons. y : le faîte fini ; frise_ : (famille, nom, teinte) ; croise : de combien elles se croisent au-dessus du faîte.
    Rend, par bout croisé, (le point, la direction)."""
    p = c.pente
    k = math.hypot(1, p)
    ze = c.D / 2 + debord
    cx, cz = c.centre
    out = []
    for sx in cotes:
        x = cx + sx * (c.W / 2 + cote + epais * 0.5 + 0.004)
        for sz in (1, -1):
            u = unit((0, p, -sz))
            top = np.array((x, y - large * 0.42 * k, cz))
            a = top - u * (ze * k - bas)
            z = top + u * croise
            o = np.array((sx, 0, 0.0))
            dec = o * (epais * 0.52 * (1 if sz > 0 else -1)) if croise else 0
            planche(b, mat, a + o * epais / 2 + dec, z + o * epais / 2 + dec, large, epais, o, tints(rng, tint, 0.05), 0.010, rng)
            if frise_:
                fam, nom, ton = frise_
                i0, i1 = a + u * 0.10 + o * epais / 2 + dec, z - u * 0.06 + o * epais / 2 + dec
                frise(b, fam, nom, *((i0, i1) if sx * sz < 0 else (i1, i0)), o, large * 0.68, ton, retrait=0.003)
            if croise:
                out.append((z + dec, u, o, sz))
    return out


def console(b, m, s, y, saillie, haut, rng, tint=FUME, mat='chene', large=0.12, n=0.0, courbe=0.10):
    """Un corbeau de bois cintré qui porte un étage en saillie ou un avant-toit."""
    t = np.linspace(0, 1, 7)
    pts = m.at(np.full(7, s), y - haut * (1 - t) ** 1.0, n + 0.02 + saillie * (t ** (1.0 + courbe * 8)) * 0.96)
    poutre(b, mat, pts, None, large, 0.13, unit(m.n + UP * 0.6), tints(rng, tint, 0.05), 0.014, rng)
    return b


# --- Cheminées, lucarnes, plantes ----------------------------------------------------------------------------------------

def cheminee(b, at, y1, large, prof, rng, sorte='moellon', tint=None, chapeau='dalle', fumee=1.0, retrait=0.0, mitre=0, solin=None, mousse=0.0):
    """Une souche de cheminée de at (x, y, z : le milieu de son pied) jusqu'à y1. sorte : « moellon », « brique », « taille », « chaux »."""
    x, y0, z = at
    h = y1 - y0
    w, d = large / 2, prof / 2
    coins = [(x - w, y0, z + d), (x + w, y0, z + d), (x + w, y0, z - d), (x - w, y0, z - d)]
    faces = [Mur(coins[i], coins[(i + 1) % 4], h) for i in range(4)]
    for f in faces:
        if sorte == 'moellon':
            moellons(b, f, 0, h, rng, (0.30, 0.18), GRANIT if tint is None else tint, profond=(0.015, 0.05), bevel=0.028, mousse=mousse)
        elif sorte == 'brique':
            t = np.asarray((0.60, 0.35, 0.27) if tint is None else tint)
            appareiller(b, f, 0, h, rng, 0.078, (0.19, 0.24), 'tuile', t, (0.0, 0.006), 0.005, 0.011, 0.13, 0.02, fond=(0.74, 0.70, 0.62))
        elif sorte == 'taille':
            appareiller(b, f, 0, h, rng, 0.22, (0.26, 0.46), 'taille', CALCAIRE if tint is None else tint, (0.0, 0.010), 0.012, 0.010, mousse=mousse)
        else:
            crepir(b, f, CHAUX if tint is None else tint, 'crepi', rng=rng, bosse=0.02, pas=0.22, sale=0.5)
    if sorte in ('brique', 'taille'):                                                                               # deux rangs qui débordent
        for i, (o, e) in enumerate(((0.035, 0.09), (0.07, 0.10))):
            block(b, 'tuile' if sorte == 'brique' else 'taille', (x, y1 + 0.045 + i * 0.095, z), (large + 2 * o, e, prof + 2 * o), np.asarray(((0.60, 0.35, 0.27) if sorte == 'brique' else CALCAIRE) if tint is None else tint) * (0.92 + 0.08 * i), None, 0.012, 0.003, rng, 0.1)
        y1 += 0.19
    if chapeau == 'dalle':
        block(b, 'ardoise', (x, y1 + 0.045, z), (large + 0.22, 0.09, prof + 0.22), 0.72, turn(rng.uniform(-3, 3)), 0.02, 0.014, rng)
        for sx in (-1, 1):
            block(b, 'roc', (x + sx * w * 0.62, y1 + 0.18, z), (0.14, 0.20, prof * 0.8), 0.72, None, 0.02, 0.012, rng)
        block(b, 'ardoise', (x, y1 + 0.32, z), (large + 0.10, 0.07, prof + 0.10), 0.62, turn(rng.uniform(-5, 5)), 0.02, 0.014, rng)
        y1 += 0.26
    elif chapeau == 'mitre':
        for i in range(max(1, mitre)):
            q = x + (i - (max(1, mitre) - 1) / 2) * large / max(1, mitre)
            r = min(0.13, large / max(1, mitre) * 0.40)
            tournage(b, 'tuile', [(r * 1.05, 0), (r * 1.05, 0.05), (r * 0.88, 0.08), (r * 0.80, 0.34), (r * 0.98, 0.38), (r * 0.98, 0.44), (r * 0.72, 0.44), (r * 0.70, 0.20)], (q, y1, z), Y, 12, tints(rng, (0.66, 0.40, 0.31), 0.07), rng)
        y1 += 0.40
    elif chapeau == 'plat':
        block(b, 'crepi' if sorte == 'chaux' else 'roc', (x, y1 + 0.05, z), (large + 0.14, 0.11, prof + 0.14), np.asarray(teinte(CHAUX if tint is None else tint)) * 0.95, None, 0.025, 0.006, rng, 0.4)
        y1 += 0.10
    if solin is not None:                                                                                            # l'étanchéité au ras du toit
        block(b, 'crepi', (x, solin, z), (large + 0.12, 0.10, prof + 0.12), (0.66, 0.63, 0.57), None, 0.03, 0.01, rng, 0.4)
    if fumee:
        b.smokes.append([x, y1 + 0.10, z, 0.9 * fumee, 6.5])
    return y1


def grimpante(b, m, s, y0, y1, rng, large=0.9, n=0.03, mat='lierre', cases=(2, 3), tint=(0.94, 1.0, 0.84), pieds=26, long=(0.28, 0.44), tiges=True, fleurs=None, forme=None):
    """Une plante qui monte le long d'un mur, du pied (s) vers le haut ; forme(t) : son écart latéral ; fleurs : (teinte, nombre)."""
    forme = forme or (lambda t: 0.30 * math.sin(2.4 * t + 0.4))
    if tiges:
        for k in range(3):
            t = np.linspace(0, 1, 9)
            w = s + np.array([forme(q) for q in t]) * large + (k - 1) * 0.07 * (1 + t) + 0.03 * np.sin(7 * t + k)
            tube(b, 'ecorce', m.at(w, y0 + (y1 - y0) * t * (0.8 + 0.1 * k), np.full(9, n + 0.012)), np.linspace(0.022, 0.006, 9), 5, tint=(0.62, 0.56, 0.50))
    for _ in range(pieds):
        t = rng.random() ** 0.8
        o = s + forme(t) * large + rng.normal(0, 0.20) * large * (1 - 0.35 * t)
        p = m.at(o, y0 + (y1 - y0) * t, n + 0.02 + 0.03 * rng.random())
        rameaux(b, mat, [p], [UP * 0.9 + m.d * rng.normal(0, 0.8) + m.n * 0.10], [m.n + rng.normal(0, 0.22, 3)], [rng.uniform(*long)], [int(cases[rng.integers(len(cases))])], [tints(rng, tint, 0.10, 0.03)], [m.n + UP * 0.5], 2, 1.0, rng=rng)
    if fleurs:
        ton, k = fleurs
        for _ in range(k):
            t = 0.12 + 0.88 * rng.random() ** 0.8
            o = s + forme(t) * large + rng.normal(0, 0.19) * large
            p = m.at(o, y0 + (y1 - y0) * t, n + 0.08 + 0.05 * rng.random())
            rose(b, p, unit(m.n + 0.5 * rng.normal(size=3) + UP * 0.25), rng.uniform(0.032, 0.050), tints(rng, ton, 0.10, 0.02))
    return b


def rose(b, at, n, r, tint):
    """Une rose ouverte : trois couronnes de pétales qui se serrent."""
    a_, b_ = vers(n)[:, 0], vers(n)[:, 1]
    at = np.asarray(at, float)
    for k, (rr, h, m, d) in enumerate(((1.0, 0.05, 5, 0.0), (0.72, 0.30, 5, 0.6), (0.40, 0.50, 4, 0.2))):
        for i in range(m):
            a = d + 2 * np.pi * i / m
            u = a_ * math.cos(a) + b_ * math.sin(a)
            v = np.cross(n, u)
            p = np.array((at, at + (u * 0.62 - v * 0.42) * r * rr + n * r * h * 0.7, at + u * r * rr * 1.02 + n * r * h, at + (u * 0.62 + v * 0.42) * r * rr + n * r * h * 0.7))
            for f in (((0, 1, 2), (0, 2, 3)), ((0, 2, 1), (0, 3, 2))):
                b.add('lisse', p, f, p[:, :2] * 2, np.clip(np.asarray(tint)[None] * np.array((0.55, 0.92, 1.10, 0.92))[:, None] * (0.86 + 0.09 * k), 0, 1), np.broadcast_to(unit(n + 0.35 * u), (4, 3)))
    return b


def herbes_au_pied(b, c, rng, n=60, cases=(0, 6, 4, 3), haut=(0.22, 0.46), tint=(0.86, 0.95, 0.82), sauf=(), large=0.28):
    """Des herbes et des fleurs au pied des murs. sauf : [(x, z, rayon)], devant une porte."""
    cx, cz = c.centre
    w, d = c.W / 2, c.D / 2
    tour = 2 * (c.W + c.D)
    pts = []
    for u in rng.uniform(0, tour, n):
        e = rng.uniform(0.05, large)
        if u < c.W:
            q = (-w + u, 0, d + e)
        elif u < c.W + c.D:
            q = (w + e, 0, d - (u - c.W))
        elif u < 2 * c.W + c.D:
            q = (w - (u - c.W - c.D), 0, -d - e)
        else:
            q = (-w - e, 0, -d + (u - 2 * c.W - c.D))
        if all(math.hypot(q[0] - x, q[2] - z) > r for x, z, r in sauf):
            pts.append((q[0] + cx, 0, q[2] + cz))
    return plantes(b, rng, pts, cases, haut, tint, 2, 0.85)


def dalles(b, pts, rng, tint=(0.72, 0.74, 0.78), mat='roc', haut=0.05):
    """Des pierres plates devant une porte : pts [(x, z, large, profond)]."""
    for x, z, w, d in pts:
        block(b, mat, (x, haut * 0.35, z), (w, haut * 1.5, d), tints(rng, tint, 0.08, 0.01), turn(rng.uniform(-14, 14)), 0.045, 0.035, rng, 0.35)
    return b


# --- Étages, pierres d'encadrement, lucarnes, faîtes de fer ------------------------------------------------------------------

def voussoirs(b, m, s, y, w, h, arc, large, sors, rng, mat='taille', tint=CALCAIRE, n=9, chanfrein=0.014, spread=0.05, nu=0.0, cle=None, jambes=None):
    """Les pierres d'un arc autour d'une baie (centre s, bas y, large w, haute h au sommet, flèche arc), et ses jambages. cle : la teinte de la clé."""
    if isinstance(arc, Ogive):
        n += n % 2                                                                                                 # un arc brisé n'a pas de clé : un joint à sa pointe
    A = np.linspace(-1, 1, n + 1)
    for i in range(n):
        tt = np.linspace(A[i], A[i + 1], 4)
        k = 1.14 if cle is not None and n % 2 and i == n // 2 else 1.0
        (xi, yi), (xe, ye) = trace_arc(w, h, arc, tt), trace_arc(w, h, arc, tt, large * k)
        if isinstance(arc, Ogive) and i == n // 2 - 1:
            xi[-1], xe[-1] = 0.0, 0.0
        poly = np.vstack([np.stack([s + xi, y + yi], 1), np.stack([s + xe, y + ye], 1)[::-1]])
        c = tints(rng, cle if k > 1 else tint, spread, 0.01)
        pave(b, m.at, poly, nu + sors * (1.35 if k > 1 else rng.uniform(0.9, 1.1)), chanfrein, mat, c, rng, 0.008, nu - 0.05)
    bas_arc = float(arc_plein(w, h, arc)(0.0))
    k = max(1, int(round(bas_arc / 0.34)))
    R, C = [], []
    for i in range(k):
        for sg in (-1, 1):
            l = large * (1.0 if i % 2 else 1.42)
            e = s + sg * w / 2
            R.append((min(e, e + sg * l), max(e, e + sg * l), y + bas_arc * i / k, y + bas_arc * (i + 1) / k))
            C.append(tints(rng, jambes if jambes is not None else tint, spread, 0.01))
    return paves(b, m.at, R, nu + sors, chanfrein, mat, np.array(C), rng, 0.008, nu - 0.05)


def cadre_de_pierre(b, m, s, y, w, h, rng, large=0.15, sors=0.04, mat='taille', tint=CALCAIRE, chanfrein=0.014, nu=0.0, linteau=0.12, appui=0.10, harpes=True, spread=0.05):
    """Une fenêtre droite encadrée de pierre : jambages longs et courts, linteau d'une pièce, appui saillant."""
    k = max(2, int(round(h / 0.26)))
    R, C = [], []
    for i in range(k):
        for sg in (-1, 1):
            l = large * (1.0 if i % 2 or not harpes else 1.45)
            e = s + sg * w / 2
            R.append((min(e, e + sg * l), max(e, e + sg * l), y + h * i / k, y + h * (i + 1) / k))
            C.append(tints(rng, tint, spread, 0.01))
    R.append((s - w / 2 - large - linteau, s + w / 2 + large + linteau, y + h, y + h + large * 1.45))
    C.append(tints(rng, tint, spread, 0.01))
    paves(b, m.at, R, nu + sors, chanfrein, mat, np.array(C), rng, 0.008, nu - 0.05)
    size = np.abs(m.d) * (w + 2 * large + 2 * appui) + np.abs(m.n) * 0.24 + UP * 0.11
    return block(b, mat, m.at(s, y - 0.055, nu + 0.05), size, tints(rng, tint, spread, 0.01), None, 0.02, 0.004, rng, 0.2)


def abouts(b, m, y, rng, pas=0.62, saillie=0.30, large=0.15, haut=0.17, tint=FUME, mat='chene', n=0.0, bord=0.12, tete=None):
    """Les bouts des solives sous un étage en saillie, un à un ; tete(b, at, dehors, i) : ce qui est sculpté au bout de chacune."""
    k = max(2, int(round((m.long - 2 * bord) / pas)))
    for i, s in enumerate(np.linspace(bord, m.long - bord, k + 1)):
        a, z = m.at(s, y, n - 0.15), m.at(s, y, n + saillie)
        poutre(b, mat, a, z, large, haut, UP, tints(rng, tint, 0.06), 0.02, rng, sans=('dessus',))
        if tete:
            tete(b, z, m.n, i)
    return b


def lucarne(b, vb, c, x, rng, w=1.25, h=1.05, cote=1, recul=0.55, pente=1.0, mur_=('crepi', CREME), bois=('chene', FUME), couverture=None, baie=(0.72, 0.72), plomb='losanges', debord=(0.16, 0.22), leve=0.07, arc=0.0,
            rive=None, volets=None, fronton=None, epaisseur=0.14, entrait=True):
    """Une lucarne à fronton sur un pan du toit. recul : de combien sa face est en arrière du mur ; h : hauteur de ses joues devant ; baie : (large, haut) ou None.
    couverture : dict(mat, tint, rang, large, epais, forme) comme couvrir ; fronton(b, mur) : ce qui orne son triangle ; entrait : la barre à son pied."""
    p, k = c.pente, math.hypot(1, c.pente)
    cx, cz = c.centre
    fl = lambda z: c.faite + leve * k - p * abs(z)                                                               # la hauteur du toit fini, z compté du faîte
    zf = c.D / 2 - recul
    yf = fl(zf) - 0.12
    ye, yr = fl(zf) + h, fl(zf) + h + pente * w / 2
    L = Bag()
    face_ = Mur((-w / 2, yf, zf), (w / 2, yf, zf), ye - yf, pente)
    cv = {'mat': 'tuile', 'tint': TERRE_CUITE, 'rang': 0.18, 'large': 0.17, 'epais': 0.014, 'forme': 'ecaille', 'mousse': 0.0, **(couverture or {})}
    V_ = Bag()
    if baie:
        fenetre(L, face_, w / 2, (ye - yf - baie[1]) * 0.62, baie[0], baie[1], rng, bois, 0.07, 0.085, 0.045, (1, 0), 0.035, plomb, volets, arc=arc, mur_=mur_, vb=V_, plomb_pas=0.13)
    crepir(L, face_, mur_[1], mur_[0], rng=rng, bosse=0.004, pas=0.4, sale=0.25)
    for sg in (-1, 1):
        s = w / 2 + sg * (w / 2 - 0.05)
        piece(L, face_, (s, 0), (s, ye - yf), 0.10, 0.12, bois[1], rng, 0.045, bois[0])
        piece(L, face_, (w / 2 + sg * (w / 2 + 0.02), ye - yf - 0.02), (w / 2, yr - yf - 0.06), 0.10, 0.10, bois[1], rng, 0.05, bois[0])
    if entrait:
        piece(L, face_, (0, ye - yf - 0.02), (w, ye - yf - 0.02), 0.10, 0.12, bois[1], rng, 0.055, bois[0])
    zb = lambda y: (c.faite + leve * k - y) / p
    for sg in (-1, 1):                                                                                             # les joues, triangles qui meurent dans le toit
        q = np.array(((sg * w / 2, yf, zf), (sg * w / 2, ye, zf), (sg * w / 2, ye, zb(ye))))
        L.add(mur_[0], q, ((0, 1, 2),) if sg < 0 else ((0, 2, 1),), q[:, (2, 1)] / TILE[mur_[0]], np.asarray(teinte(mur_[1])) * 0.8)
    o, av = debord
    demi = w / 2 + o
    yo = ye - pente * o
    r = max(2, int(round(demi * math.hypot(1, pente) / cv['rang'])))
    n_ = lambda sg: np.array((sg * pente, 1, 0)) / math.hypot(1, pente) * 0.045
    for sg in (1, -1):
        f0, f1 = np.array((0, yr, zf + av)), np.array((0, yr, zb(yr) - 0.05))
        e0, e1 = np.array((sg * demi, yo, zf + av)), np.array((sg * demi, yo, zb(yo) - 0.05))
        F_, E_ = ((f0, f1), (e0, e1)) if sg > 0 else ((f1, f0), (e1, e0))
        bardeaux(L, tuple(q + n_(sg) for q in F_), tuple(q + n_(sg) for q in E_), r, cv['mat'], cv['tint'], rng, cv['large'], cv['epais'], forme=cv['forme'], mousse=cv['mousse'])
        q = np.array((f0, e0, e1, f1)) + n_(sg) * 0.6
        L.add('chene', q, ((0, 1, 2), (0, 2, 3)) if sg < 0 else ((0, 2, 1), (0, 3, 2)), ((0, 0), (0.3, 0), (0.3, 1), (0, 1)), np.asarray(teinte(bois[1])) * 0.55)
        a, z = np.array((sg * (demi + 0.01), yo - 0.02, zf + av + 0.012)), np.array((0, yr + 0.02, zf + av + 0.012))
        planche(L, bois[0], a, z, 0.14, 0.035, Z, tints(rng, (rive or bois)[1], 0.05), 0.007, rng)
    tube(L, cv['mat'], [(0, yr + 0.055, zf + av + 0.02), (0, yr + 0.055, zb(yr) - 0.1)], 0.055, 7, tint=np.asarray(teinte(cv['tint'])) * 0.92)
    if fronton:
        fronton(L, face_)
    rot = turn(0 if cote > 0 else 180)
    b.merge(L, (cx + x, 0, cz), matrix=rot)
    (vb if vb is not None else b).merge(V_, (cx + x, 0, cz), matrix=rot)
    return b


def epi(b, at, haut, rng, sorte='fer', k=1.0):
    """L'épi du bout d'un faîte : « fer » (une flèche et sa volute), « or » (boules de laiton), « bois » (tourné), « os »."""
    at = np.asarray(at, float)
    if sorte == 'fer':
        tube(b, 'forge', [at - UP * 0.25, at + UP * haut * 0.55, at + UP * haut], (0.030 * k, 0.018 * k, 0.003), 6, tint=FER)
        boule(b, 'forge', at + UP * haut * 0.34, 0.058 * k, FER_CLAIR, 10, 6)
        for sg in (-1, 1):
            a = np.linspace(0, 1.5 * np.pi, 11)
            rr = 0.13 * k * (1 - 0.5 * a / a[-1])
            tube(b, 'forge', at + UP * haut * 0.52 + np.stack([sg * (0.02 + np.sin(a / 1.5) * 0.09 * k + rr * 0.5 * (1 - np.cos(a))), np.sin(a) * rr, 0 * a], 1), np.linspace(0.012, 0.005, 11) * k, 5, tint=FER)
    elif sorte == 'or':
        tournage(b, 'laiton', [(0.09 * k, -0.2), (0.09 * k, 0), (0.045 * k, 0.05), (0.04 * k, haut * 0.22), (0.10 * k, haut * 0.32), (0.115 * k, haut * 0.40), (0.09 * k, haut * 0.48), (0.035 * k, haut * 0.55), (0.055 * k, haut * 0.62), (0.03 * k, haut * 0.70), (0.0, haut)], at, Y, 14, OR)
    else:
        mat, t = ('chene', FUME) if sorte == 'bois' else ('os', IVOIRE)
        tournage(b, mat, [(0.07 * k, -0.3), (0.07 * k, 0.05), (0.11 * k, 0.12), (0.05 * k, haut * 0.32), (0.09 * k, haut * 0.5), (0.03 * k, haut * 0.8), (0.0, haut)], at, Y, 10, t)
    return b


def crete(b, x0, x1, y, z, rng, haut=0.30, pas=0.34, coule=None, tint=FER, sorte='lance', mat='forge'):
    """Une crête de fer le long du faîte : une lisse, des pointes et des anneaux. coule(x) : la flèche du faîte."""
    f = coule or (lambda x: 0.0)
    x = np.linspace(x0, x1, max(3, int((x1 - x0) / 0.5)))
    for h in (0.05, haut * 0.50):
        tube(b, mat, np.stack([x, y + h + np.array([f(q) for q in x]), np.full(len(x), z)], 1), 0.013, 5, tint=tint)
    n = int((x1 - x0) / pas)
    for i in range(n + 1):
        q = x0 + (x1 - x0) * i / n
        o = np.array((q, y + f(q), z))
        g = haut * (1.35 if i % 4 == 0 else 1.0)
        tube(b, mat, [o - UP * 0.04, o + UP * g * 0.8, o + UP * g], (0.011, 0.009, 0.001), 5, tint=tint)
        t = np.array(((-0.032, 0.74, 0), (0, 0.62, 0), (0.032, 0.74, 0), (0, 1.02, 0))) * (1, g, 1)
        b.add(mat, o + t, ((0, 1, 2), (0, 2, 3), (0, 2, 1), (0, 3, 2)), t[:, :2] * 3, tint)
        if i < n and sorte == 'lance':
            m = o + (pas / 2, haut * 0.27, 0)
            anneau(b, mat, m, Z, haut * 0.19, 0.008, tint, 12, 4)
    return b


def enseigne(b, m, s, y, rng, fam=2, motif='cles', saillie=0.95, k=1.0, champ=GARANCE, or_=DORE, fer=('forge', FER), n=0.0, forme='ecu', bois=('chene', FUME)):
    """Une enseigne pendue à sa potence, perpendiculaire au mur : lisible des deux côtés."""
    a, z = m.at(s, y, n), m.at(s, y, n + saillie * k)
    mat, t = fer
    tube(b, mat, [a, z], 0.017 * k, 6, tint=t)
    boule(b, mat, z, 0.030 * k, t, 9, 5)
    q = np.linspace(0, 1, 9)
    tube(b, mat, m.at(np.full(9, s), y - 0.42 * k * (1 - q) ** 1.6, n + saillie * k * 0.72 * q), 0.012 * k, 5, tint=t)
    a_ = np.linspace(0.2, 1.75 * np.pi, 13)
    rr = 0.11 * k * (1 - 0.55 * a_ / a_[-1])
    tube(b, mat, m.at(np.full(13, s), y - 0.14 * k + np.sin(a_) * rr, n + saillie * k * 0.30 + np.cos(a_) * rr), np.linspace(0.010, 0.005, 13) * k, 5, tint=t)
    w, h = 0.56 * k, 0.62 * k
    c = m.at(s, y - 0.12 * k - h / 2, n + saillie * k * 0.60)
    for e in (-0.18, 0.18):
        chaine(b, c + UP * h / 2 + m.n * e * k, m.at(s, y, n + saillie * k * 0.60 + e * k), 0.0, 0.035, 0.0045, mat, t)
    for sg in (-1, 1):
        u, v = m.n * -sg, UP                                                                                       # à droite pour qui regarde cette face
        side = m.d * sg
        if forme == 'ecu':
            bord = [(-0.5, 0.5), (-0.5, -0.05), (-0.38, -0.30), (0, -0.5), (0.38, -0.30), (0.5, -0.05), (0.5, 0.5)]
        elif forme == 'rond':
            bord = [(0.5 * math.cos(x), 0.5 * math.sin(x)) for x in np.linspace(np.pi, 3 * np.pi, 17)[:-1]]
        else:
            bord = [(-0.5, 0.5), (-0.5, -0.5), (0.5, -0.5), (0.5, 0.5)]
        p = np.array([c + u * x * w + v * q_ * h + side * 0.022 * k for x, q_ in bord])
        mid = c + side * 0.022 * k
        P = np.vstack([p, mid])
        b.add('blanc', P, [(len(p), i, (i + 1) % len(p)) for i in range(len(p))], np.vstack([np.array(bord), [(0, 0)]]), champ, np.broadcast_to(side, P.shape))
        signe(b, fam, motif, c + side * 0.022 * k + UP * 0.02 * k, side, h * 0.80, UP, or_, 0.004)
    pts = np.array([c + m.n * x * w + UP * q_ * h for x, q_ in bord])
    bande(b, mat, np.vstack([pts, pts[:1]]), unit(np.vstack([pts, pts[:1]]) - c), 0.060 * k, 0.012 * k, t, caps=False)
    return b


def redans(b, c, sx, rng, marches=6, epais=0.36, sail=0.10, mat='taille', tint=CHAUX, chaperon=('taille', CALCAIRE), au_dessus=0.45, bas=0.0, fond=('crepi', CHAUX)):
    """Un pignon à redans : le mur monte en escalier plus haut que le toit, coiffé de dalles. sx : 1 à droite, -1 à gauche."""
    m = c.droite if sx > 0 else c.gauche
    D, rise = m.long, c.pente * m.long / 2
    top = m.haut + rise + au_dessus
    lar = (D + 0.16) / 2
    for i in range(marches):
        y0 = m.haut - 0.25 + (top - m.haut + 0.25) * i / marches
        y1 = m.haut - 0.25 + (top - m.haut + 0.25) * (i + 1) / marches
        g = lar * (1 - (i) / marches) + (0.34 if i == marches - 1 else 0.10)
        g = max(g, 0.55)
        for (q0, q1) in ((D / 2 - g, D / 2 + g),):
            f = Mur(m.at(q0, y0 - bas, sail), m.at(q1, y0 - bas, sail), y1 - y0)
            r = Mur(m.at(q1, y0 - bas, sail - epais), m.at(q0, y0 - bas, sail - epais), y1 - y0)
            for w in (f, r):
                crepir(b, w, tint, mat if mat != 'taille' else 'crepi', rng=rng, bosse=0.006, pas=0.5, sale=0.15)
            for w in (Mur(r.b, f.a, y1 - y0), Mur(f.b, r.a, y1 - y0)):
                crepir(b, w, tint, mat if mat != 'taille' else 'crepi', rng=rng, bosse=0.0, pas=0.5, sale=0.10)
            g1 = max(lar * (1 - (i + 1) / marches) + (0.34 if i + 1 == marches - 1 else 0.10), 0.55) if i < marches - 1 else 0.0
            for a_, z_ in (((D / 2 - g - 0.05, D / 2 - g1 + 0.02), (D / 2 + g1 - 0.02, D / 2 + g + 0.05)) if g1 else ((D / 2 - g - 0.05, D / 2 + g + 0.05),)):
                size = np.abs(m.d) * (z_ - a_) + np.abs(m.n) * (epais + 0.12) + UP * 0.085
                block(b, chaperon[0], m.at((a_ + z_) / 2, y1 + 0.035, sail - epais / 2), size, tints(rng, chaperon[1], 0.05), None, 0.018, 0.004, rng, 0.2)
    return m.at(D / 2, top, sail - epais / 2)


SILHOUETTES = {                                                                                                    # vues de côté, tournées vers +x, larges d'environ 1
    'coq': ((0.50, 0.50), (0.42, 0.55), (0.42, 0.60), (0.40, 0.69), (0.36, 0.62), (0.33, 0.71), (0.29, 0.62), (0.25, 0.68), (0.24, 0.58), (0.20, 0.46), (0.08, 0.34), (-0.08, 0.32), (-0.18, 0.38), (-0.26, 0.58), (-0.38, 0.69),
            (-0.54, 0.64), (-0.42, 0.59), (-0.36, 0.50), (-0.54, 0.51), (-0.62, 0.39), (-0.47, 0.42), (-0.36, 0.34), (-0.52, 0.30), (-0.55, 0.18), (-0.41, 0.26), (-0.28, 0.20), (-0.16, 0.08), (-0.04, 0.03), (-0.04, 0.0), (0.05, 0.0),
            (0.05, 0.03), (0.14, 0.06), (0.26, 0.18), (0.33, 0.32), (0.36, 0.40), (0.40, 0.33), (0.42, 0.44), (0.42, 0.48)),
    'cheval': ((0.12, 0.0), (0.15, 0.16), (0.17, 0.30), (0.22, 0.42), (0.34, 0.40), (0.47, 0.31), (0.56, 0.29), (0.62, 0.35), (0.59, 0.46), (0.47, 0.58), (0.36, 0.72), (0.30, 0.79), (0.30, 0.95), (0.21, 0.82), (0.13, 0.84), (0.06, 0.76),
               (0.0, 0.76), (-0.05, 0.65), (-0.11, 0.64), (-0.14, 0.52), (-0.20, 0.49), (-0.20, 0.36), (-0.26, 0.31), (-0.25, 0.16), (-0.30, 0.10), (-0.30, 0.0))}


def trianguler(q):
    """Les triangles d'un contour simple, creux ou non (on retire une oreille à la fois)."""
    q = np.asarray(q, float)
    aire = np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1])
    reste = list(range(len(q))) if aire > 0 else list(range(len(q)))[::-1]
    vu = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    out = []
    while len(reste) > 3:
        for i in range(len(reste)):
            a, b, c = reste[i - 1], reste[i], reste[(i + 1) % len(reste)]
            if vu(q[a], q[b], q[c]) > 1e-12 and not any(min(vu(q[a], q[b], q[k]), vu(q[b], q[c], q[k]), vu(q[c], q[a], q[k])) >= 0 for k in reste if k not in (a, b, c)):
                break
        out.append((a, b, c))
        reste.pop(i)
    return np.array(out + [tuple(reste)])


def silhouette(b, mat, pts, at, ex, ey, k, epais, tint, bord=0.62):
    """Une forme découpée dans une planche ou une tôle. pts : son contour (ou un nom de SILHOUETTES), k : sa taille ; ex, ey : où vont ses deux axes."""
    q = np.asarray(SILHOUETTES[pts] if isinstance(pts, str) else pts, float) * k
    ex, ey = unit(ex), unit(ey)
    n = np.cross(ex, ey)
    f = trianguler(q)
    P = np.asarray(at, float) + q[:, :1] * ex + q[:, 1:] * ey
    for sg in (1, -1):
        v = P + n * epais / 2 * sg
        b.add(mat, v, oriente(v, f, n * sg), q / np.asarray(TILE[mat]) * (0.30 if mat in ('laiton', 'forge', 'fer', 'acier') else 1.0), tint, np.broadcast_to(n * sg, v.shape))
    m = len(q)
    sens = np.sign(np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]))
    for i in range(m):
        j = (i + 1) % m
        a, z = (P[i], P[j]) if sens > 0 else (P[j], P[i])
        quad(b, mat, a - n * epais / 2, z - n * epais / 2, z + n * epais / 2, a + n * epais / 2, np.asarray(teinte(tint)) * bord, two=False)
    return b


def girouette(b, at, rng, sorte='corbeau', k=1.0, cap=35, haut=0.9):
    """Une girouette : sa tige, sa flèche, et ce qui tourne au vent (« corbeau », « poisson », « fanion », ou un nom de SILHOUETTES : « coq », « cheval »)."""
    at = np.asarray(at, float)
    mat, t = ('forge', FER) if sorte == 'corbeau' else ('laiton', BRONZE if sorte == 'poisson' else OR)
    tube(b, mat, [at - UP * 0.2, at + UP * haut * k], (0.020 * k, 0.012 * k), 6, tint=t)
    boule(b, mat, at + UP * haut * 0.42 * k, 0.050 * k, t, 10, 6)
    g = Bag()
    L = 0.62 * k
    tube(g, mat, [(-L, 0, 0), (L, 0, 0)], 0.011 * k, 5, tint=t)
    q = np.array(((L, 0.055 * k, 0), (L + 0.13 * k, 0, 0), (L, -0.055 * k, 0)))
    g.add(mat, q, ((0, 2, 1), (0, 1, 2)), q[:, :2], t)
    if sorte == 'corbeau':
        sculpture(g, 'corbeau', 'forge', (-0.10 * k, 0.09 * k, 0), X, UP, 0.42 * k, (0.40, 0.41, 0.45), 900)
        q = np.array(((-L, 0.10 * k, 0), (-L, -0.10 * k, 0), (-L + 0.20 * k, 0, 0)))
        g.add(mat, q, ((0, 1, 2), (0, 2, 1)), q[:, :2], t)
    elif sorte in SILHOUETTES:
        silhouette(g, mat, sorte, (0, 0.03 * k, 0), X, UP, 0.92 * k, 0.012 * k, t)
    elif sorte == 'poisson':
        poisson(g, (-0.32 * k, 0.12 * k, 0), X, UP, 0.62 * k, (0.60, 0.72, 0.70), (0.75, 0.80, 0.74), rng)
    else:
        a = [(-L, 0.02, 0), (-L, 0.30 * k, 0), (-0.12 * k, 0.25 * k, 0), (-0.26 * k, 0.16 * k, 0), (-0.10 * k, 0.05 * k, 0)]
        g.add(mat, a, [(0, i, i + 1) for i in range(1, 4)] + [(0, i + 1, i) for i in range(1, 4)], np.array(a)[:, :2] * 2, t)
    return b.merge(g, at + UP * haut * 0.86 * k, cap)


def hublot(b, vb, m, s, y, r, rng, bois=('blanc', (0.95, 0.95, 0.92)), n=0.03, rais=4):
    """Une fenêtre ronde à rayons, posée sur un mur plein."""
    a = np.linspace(0, 2 * np.pi, 25)
    P = np.vstack([m.at(s, y, n + 0.012)[None], m.at(s + np.cos(a) * r, y + np.sin(a) * r, np.full(25, n + 0.012))])
    vb.add('vitre', P, [(0, i, i + 1) for i in range(1, 25)], np.vstack([(0.5, 0.5), np.stack([0.5 + 0.42 * np.cos(a), 0.5 - 0.42 * np.sin(a)], 1)]), 1.0, np.broadcast_to(m.n, P.shape))
    ring = m.at(s + np.cos(a) * (r + 0.05), y + np.sin(a) * (r + 0.05), np.full(25, n + 0.03))
    for i in range(24):
        poutre(b, bois[0], ring[i], ring[i + 1], 0.13, 0.08, m.n, bois[1], 0.012, rng, caps=False)
    for k in range(rais):
        d = np.array((math.cos(k * np.pi / rais + 0.0), math.sin(k * np.pi / rais + 0.0))) * r
        planche(vb, bois[0], m.at(s - d[0], y - d[1], n + 0.045), m.at(s + d[0], y + d[1], n + 0.045), 0.035, 0.03, m.n, np.asarray(teinte(bois[1])) * 0.96, 0.005, rng)
    q = Bag()
    tournage(q, bois[0], [(0.075, 0), (0.07, 0.03), (0.03, 0.05), (0, 0.052)], cotes=12, tint=bois[1])
    return b.merge(q, m.at(s, y, n + 0.03), matrix=vers(m.n))


def ancre_de_mur(b, m, s, y, haut, n=0.03, tint=FER):
    """Le fer en S qui tient une poutre à travers le mur."""
    t = np.linspace(0, 1, 15)
    x = 0.11 * haut * np.sin(2 * np.pi * t) * 1.3
    return tube(b, 'forge', m.at(s + x, y + haut * t, np.full(15, n + 0.02)), 0.018, 6, tint=tint, flat=0.7, up=m.n)


def medaillon(b, m, s, y, r, rng, fam, motif, champ, dessin, bord=('chene', FUME), n=0.03):
    """Un grand disque peint sur la façade : le métier ou l'emblème de la maison."""
    a = np.linspace(0, 2 * np.pi, 33)
    P = np.vstack([m.at(s, y, n + 0.05)[None], m.at(s + np.cos(a) * r, y + np.sin(a) * r, np.full(33, n + 0.045))])
    b.add('blanc', P, [(0, i, i + 1) for i in range(1, 33)], np.vstack([(0, 0), np.stack([np.cos(a), np.sin(a)], 1) * r]), champ, np.broadcast_to(m.n, P.shape))
    ring = m.at(s + np.cos(a) * r, y + np.sin(a) * r, np.full(33, n + 0.04))
    for i in range(32):
        poutre(b, bord[0], ring[i], ring[i + 1], 0.10, 0.10, m.n, bord[1], 0.014, rng, caps=False)
    return signe(b, fam, motif, m.at(s, y, n + 0.052), m.n, r * 1.42, UP, dessin, 0.006)
