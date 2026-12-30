"""Ce que les deux bateaux ont en commun : leurs coques à clins (cotes exactes de tools/blender/barque.py et navire.py), leurs ponts,
leurs voiles et leurs cordages. Mètres, repère du jeu : la proue vers -z, tribord vers +x, la ligne de flottaison à y = 0.

Un script eNNN_nom.py décrit un bateau : CHOIX (trois propositions, chacune une fonction qui reçoit un Bateau) et VUES (ses photos)."""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '../village'), os.path.join(HERE, '../lieux'), os.path.join(HERE, '../armes')]

from scipy.interpolate import PchipInterpolator  # noqa: E402

import figures  # noqa: E402  (ses sculptures s'ajoutent à celles de l'atelier)
from atelier import *  # noqa: E402,F401,F403
from objets import *  # noqa: E402,F401,F403

import sculptures  # noqa: E402
from sculptures import prendre  # noqa: E402

AVANT, ARRIERE, TRIBORD = -Z, Z, X


class Bateau(Objet):
    """Un objet qui flotte : rien ne l'assombrit par-dessous, et son ombre au sol se prend sous la quille."""

    def __init__(self, nom, graine=1):
        super().__init__(nom, graine)
        self.fond, self.quille, self.fin = -30.0, 0.0, {}

    def ground(self, x, z):
        return np.full(np.broadcast(np.asarray(x), np.asarray(z)).shape, self.fond)

    def ombre(self, path, marge=0.8, pas=0.02):
        for bag in self.objects.values():                                                    # posé sur sa quille le temps de la mesure
            for parts in bag.mats.values():
                for part in parts:
                    part[0][:, 1] -= self.quille
        out = super().ombre(path, marge, pas)
        for bag in self.objects.values():
            for parts in bag.mats.values():
                for part in parts:
                    part[0][:, 1] += self.quille
        return out + [self.quille]


def sortir(CHOIX, argv):
    """python eNNN_nom.py <dossier> [choix,…] [brouillon]"""
    dossier = os.path.abspath(argv[1])
    voulus = [int(k) for k in argv[2].split(',')] if len(argv) > 2 and argv[2][0].isdigit() else sorted(CHOIX['choix'])
    os.makedirs(dossier, exist_ok=True)
    for k in voulus:
        t0 = time.time()
        e = CHOIX.get('sorte', Bateau)('%s-%d' % (CHOIX['numero'], k), CHOIX['numero'] * 10 + k)
        CHOIX['choix'][k]['fait'](e)
        lo, hi = e.boite()
        e.finir(dossier, 'brouillon' in argv, **getattr(e, 'fin', {}))
        print('=== %s-%d %.1f s | x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f | %s' % (CHOIX['numero'], k, time.time() - t0, lo[0], hi[0], lo[1], hi[1], lo[2], hi[2],
                                                                                  ' '.join('%s %d' % (n, b.triangles()) for n, b in e.objects.items())))
        manque = [m for b in e.objects.values() for m in b.mats if not os.path.exists(os.path.join(IMAGES, m + '_a.png'))]
        if manque:
            V.make(IMAGES, sorted(set(manque)))


# --- Les deux coques du jeu --------------------------------------------------------------------------------------------------------------

class Coque:
    """Une coque dessinée par ses coupes : coupe(z) rend la demi-largeur, la hauteur du bord et celle de la quille (tableaux)."""

    def __init__(self, bow, stern, coupe, sections):
        self.bow, self.stern = bow, stern
        zz = np.linspace(bow, stern, sections + 1)                                            # les sections mêmes du jeu, reliées en douceur
        self.f = [PchipInterpolator(zz, q) for q in coupe(zz)]

    def coupe(self, z):
        z = np.clip(np.asarray(z, float), self.bow, self.stern)
        return tuple(f(z) for f in self.f)

    def p(self, z, v, dehors=0.0):
        """Un point du bordé de tribord : v de 0 (quille) à 1 (bord) ; dehors : de combien il s'écarte du bois."""
        z, v, o = np.broadcast_arrays(np.asarray(z, float), np.asarray(v, float), np.asarray(dehors, float))
        half, top, keel = self.coupe(z)
        a = np.clip(v, 0, 1) * np.pi / 2
        P = np.stack([half * np.sin(a) ** 0.72, keel + (top - keel) * (1 - np.cos(a)) ** 0.86, z], -1)
        return P + self.n(z, v) * o[..., None] if np.any(o) else P

    def n(self, z, v):
        """Où regarde le bordé, vers la mer."""
        z, v = np.broadcast_arrays(np.asarray(z, float), np.asarray(v, float))
        e, q = 2e-3, 1e-2
        lz = self.p(np.clip(z + e, self.bow, self.stern), v) - self.p(np.clip(z - e, self.bow, self.stern), v)
        lv = self.p(z, np.clip(v + q, 0, 1)) - self.p(z, np.clip(v - q, 0, 1))
        m = unit(np.cross(lv, lz))
        return m * np.where(m @ np.array((1.0, -0.35, 0.0)) < 0, -1, 1)[..., None]

    def v(self, z, y):
        """La part v du bordé qui est à cette hauteur."""
        z, y = np.broadcast_arrays(np.asarray(z, float), np.asarray(y, float))
        _, top, keel = self.coupe(z)
        k = np.clip((y - keel) / (top - keel), 0, 1) ** (1 / 0.86)
        return np.arccos(np.clip(1 - k, -1, 1)) / (np.pi / 2)

    def large(self, z, y):
        """Demi-largeur du bordé à cette hauteur."""
        return self.p(z, self.v(z, y))[..., 0]

    def bord(self, z):
        return self.coupe(np.asarray(z, float))[1]


def _coupe_barque(z):
    u = (np.asarray(z, float) + 3.2) / 5.9
    full = np.sin(np.pi * np.clip(u, 0, 1) ** 0.86) ** 0.62
    rise = np.abs(u - 0.52) * 2
    return 1.12 * full + 0.035, 0.62 + 0.58 * rise ** 2.6, -0.34 + 0.42 * rise ** 4


def _coupe_navire(z):
    u = np.clip((np.asarray(z, float) + 13.0) / 24.0, 0, 1)
    full = np.sin(np.pi * u ** 0.86) ** 0.55
    full = np.where(u > 0.55, np.maximum(full, 0.62 * (1 - (np.maximum(u - 0.55, 0) / 0.45) ** 6) + 0.10), full)
    rise = np.abs(u - 0.52) * 2
    return 3.9 * full + 0.07, 2.62 + 2.5 * rise ** 2.5, -1.35 + 1.5 * rise ** 4


BARQUE, NAVIRE = Coque(-3.2, 2.7, _coupe_barque, 14), Coque(-13.0, 11.0, _coupe_navire, 30)


# --- Bordé, membrures, lisses ----------------------------------------------------------------------------------------------------------------

def _pose(b, mat, P, uv, c, N, s):
    """Une nappe du bord s (1 : tribord, -1 : bâbord), tournée du bon côté."""
    P, N = P * (s, 1, 1), N * (s, 1, 1)
    i = P.shape[0] // 2
    w = np.cross(P[min(i + 1, len(P) - 1), 0] - P[i - 1, 0], P[i, 1] - P[i, 0])
    return grid(b, mat, P, uv, np.clip(c, 0, 1), N, np.dot(w, N[i, 0]) > 0)


def semis(b, mat, at, n, r=0.008, tint=1.0, haut=0.55, cotes=5):
    """Beaucoup de clous d'un coup : un petit dôme à pans chacun."""
    at = np.asarray(at, float).reshape(-1, 3)
    if not len(at):
        return b
    n = unit(np.broadcast_to(np.asarray(n, float), at.shape))
    m = len(at)
    r = np.broadcast_to(np.asarray(r, float), (m,))[:, None]
    u = unit(np.cross(np.where(np.abs(n[:, 1:2]) < 0.9, Y, X), n))
    w = np.cross(n, u)
    a = np.arange(cotes) * 2 * np.pi / cotes
    ring = at[:, None] + r[:, None] * (np.cos(a)[None, :, None] * u[:, None] + np.sin(a)[None, :, None] * w[:, None]) - n[:, None] * r[:, None] * 0.10
    side = np.cos(a)[None, :, None] * u[:, None] + np.sin(a)[None, :, None] * w[:, None]
    v = np.concatenate([ring, (at + n * r * haut)[:, None]], 1)
    nn = np.concatenate([unit(side * 0.8 + n[:, None] * 0.6), n[:, None]], 1)
    o = np.arange(m)[:, None] * (cotes + 1)
    j = np.arange(cotes)
    f = np.stack([o + j, o + (j + 1) % cotes, np.broadcast_to(o + cotes, (m, cotes))], -1)
    uv = np.concatenate([np.stack([np.cos(a), np.sin(a)], 1) * 0.02, np.zeros((1, 2))])[None] + (at[:, None, (0, 2)] + at[:, None, (1, 1)]) * 0.7
    c = teinte(tint) * np.array([0.72] * cotes + [1.18])[:, None]
    return b.add(mat, v.reshape(-1, 3), f.reshape(-1, 3), uv.reshape(-1, 2), np.clip(np.broadcast_to(c[None], v.shape), 0, 1).reshape(-1, 3), nn.reshape(-1, 3))


def clins(b, mat, C, bords, teintes, rng, nt=30, epais=0.022, long=1.6, spread=0.08, dedans=None, de=0.0, cotes=(1, -1), z=None, clous=None, mats=None, pincer=0.35, des=0, usure=0.0):
    """La coque à clins de C. bords : les hauteurs v où les virures se recouvrent (0 : quille, 1 : bord) ; teintes : une par virure, de la quille au bord ;
    dedans : teinte de la face intérieure, montrée au-dessus de v = de ; clous : (matière, teinte, rayon, écart) le long des recouvrements, à partir de la virure « des » ;
    mats : une matière par virure, ou une liste de (matière, teinte, chances) où chaque planche pioche ; pincer : sur combien de mètres les planches s'affinent aux deux bouts ; usure : part des planches bien plus claires ou plus sombres."""
    zz = np.linspace(*(z or (C.bow, C.stern)), nt)
    fin = np.clip(np.minimum(zz - C.bow, C.stern - zz) / pincer, 0.12, 1.0)
    for k, (lo, hi) in enumerate(zip(bords[:-1], bords[1:])):
        m = mats[k] if mats else mat
        choix_ = None if isinstance(m, str) else m
        niv = (lo, lo + (hi - lo) * 0.5, hi)
        eps = (epais if k else epais * 0.2, epais * 0.62, epais * 0.10 if k < len(bords) - 2 else epais * 0.4)
        P = np.stack([C.p(zz, v, e * fin) for v, e in zip(niv, eps)], 1)
        N = np.stack([C.n(zz, v) for v in niv], 1)
        L_ = lengths(P[:, 1])
        w = np.linalg.norm(np.diff(P, axis=1), axis=2)
        w = np.stack([0 * w[:, 0], w[:, 0], w[:, 0] + w[:, 1]], 1)
        dessous = np.stack([P[:, 0], C.p(zz, lo, 0.0)], 1)
        bas = np.stack([unit(C.p(zz, max(lo - 0.02, 0)) - C.p(zz, max(lo, 0.02)))] * 2, 1)
        if dedans is not None and hi > de:
            v0 = max(lo, de)
            Pi = np.stack([C.p(zz, v0, -0.006 * fin), C.p(zz, hi, -(0.006 + epais * 0.7) * fin)], 1)
            Ni = -np.stack([C.n(zz, v0), C.n(zz, hi)], 1)
            Po = np.stack([C.p(zz, hi, -(0.006 + epais * 0.7) * fin), C.p(zz, hi, -0.006 * fin)], 1)
        for s in cotes:
            cuts = [0]
            while cuts[-1] < nt - 1:
                n = int(np.searchsorted(L_, L_[cuts[-1]] + long * rng.uniform(0.6, 1.3)))
                cuts.append(nt - 1 if n >= nt - 3 else max(n, cuts[-1] + 1))
            for i0, i1 in zip(cuts[:-1], cuts[1:]):
                q = np.arange(i0, i1 + 1)
                t_ = teintes[k]
                if choix_:
                    m, t_, _ = choix_[rng.choice(len(choix_), p=np.array([w_[2] for w_ in choix_]) / sum(w_[2] for w_ in choix_))]
                c = tints(rng, np.asarray(t_, float), spread)
                if usure and rng.random() < usure:
                    c = np.clip(c * rng.choice((0.72, 1.24)), 0, 1)
                ru, rv = rng.random(2)
                uv = np.stack([np.repeat((L_[q] / TILE[m][0] + ru)[:, None], 3, 1), w[q] / TILE[m][1] + rv], -1)
                o = N[q] * rng.uniform(-0.0012, 0.0012) * (epais / 0.022)
                _pose(b, m, P[q] + o, uv, np.broadcast_to(c, (len(q), 3, 3)) * np.array((1.08, 1.0, 0.70))[None, :, None], N[q], s)
                _pose(b, m, dessous[q] + o[:, :2] * (1, 1, 1), uv[:, :2] * (1, 0.15), np.broadcast_to(c * 0.42, (len(q), 2, 3)), bas[q], s)
                if dedans is not None and hi > de:
                    ci = np.clip(teinte(dedans) * rng.uniform(0.86, 1.12), 0, 1)
                    _pose(b, mat, Pi[q], uv[:, :2] + 0.37, np.broadcast_to(ci, (len(q), 2, 3)) * np.array((0.80, 1.05))[None, :, None], Ni[q], s)
                    if k < len(bords) - 2:
                        _pose(b, mat, Po[q], uv[:, :2] * (1, 0.1), np.broadcast_to(ci * 1.1, (len(q), 2, 3)), np.stack([-bas[q][:, 0]] * 2, 1), s)
            if clous and k > des:
                cm, ct, cr, pas = clous
                t = np.arange(pas * 0.5, L_[-1], pas)
                zc = np.interp(t, L_, zz)
                fc = np.interp(zc, zz, fin)
                pw = np.interp(zc, zz, w[:, 2])
                vc = lo + (hi - lo) * np.clip(cr * 2.6 / pw, 0, 0.5)
                semis(b, cm, C.p(zc, vc, epais * 0.92 * fc) * (s, 1, 1), C.n(zc, vc) * (s, 1, 1), cr, ct)
    return b


def quille(b, mat, C, avant, arriere, large, epais, tint, rng, z=(2.36, -2.80), n=64, nb=13, dy=0.045, c=0.016, use=0.6):
    """L'étambot, la quille et l'étrave d'un seul élan. avant, arriere : des points (y, z[, part de la largeur, part de l'épaisseur]), de la quille vers le haut.
    Rend le chemin, de l'étambot à l'étrave, et la direction de son dos (vers la mer)."""
    zz = np.linspace(*z, nb)
    bas = np.stack([0 * zz, C.coupe(zz)[2] - dy, zz, 1 + 0 * zz, 1 + 0 * zz], 1)
    col = lambda L: np.array([(0, q[0], q[1], *(q[2:] or (1, 1))) for q in L], float)
    q = spline(np.vstack([col(arriere)[::-1], bas, col(avant)]), n)
    path = q[:, :3]
    d = unit(np.gradient(path, axis=0))
    dos = np.cross(d, X)                                                                      # de l'arrière vers l'avant : le dos regarde la mer
    poutre(b, mat, path, None, large, epais, dos, tint, c, rng, use, scale=np.clip(q[:, 3:], 0.05, None))
    return path, dos


def plat_bord(b, mat, C, large, haut, tint, rng, dy=0.010, n=34, use=0.9, c=0.010, dehors=0.0, cotes=(1, -1)):
    """Le plat-bord, d'un bout à l'autre."""
    for s in cotes:
        poutre(b, mat, ligne(C, 1.0, C.bow + 0.002, C.stern - 0.002, n, dehors, s, dy), None, large, haut, Y, tint, c, rng, use)
    return b


def sangle(b, C, z, v0, v1, s, mat, tint, large=0.035, epais=0.005, dehors=0.020, n=3, clou=0.007):
    """Un plat de métal debout contre le bordé : il borde une frise ou tient deux planches."""
    vv = np.linspace(v0, v1, n)
    bande(b, mat, C.p(z, vv, dehors) * (s, 1, 1), C.n(z, vv) * (s, 1, 1), large, epais, tint)
    if clou:
        semis(b, mat, C.p(z, vv[[0, -1]] + np.array((1, -1)) * (v1 - v0) * 0.18, dehors + epais) * (s, 1, 1), C.n(z, vv[[0, -1]]) * (s, 1, 1), clou, np.clip(teinte(tint) * 1.5, 0, 1))
    return b


def piqures(b, mat, a, z, n, large, haut, tint=1.0):
    """Beaucoup de points de couture d'un coup : de a à z, une petite arête bombée vers n (quatre triangles chacun)."""
    a, z = np.asarray(a, float).reshape(-1, 3), np.asarray(z, float).reshape(-1, 3)
    n = unit(np.broadcast_to(np.asarray(n, float), a.shape))
    m = len(a)
    d = unit(z - a)
    w = np.cross(n, d) * large / 2
    o = (a + z) / 2 + n * haut
    v = np.stack([a - w, a + w, z - w, z + w, a * 0.72 + o * 0.28 + n * haut * 0.45, z * 0.72 + o * 0.28 + n * haut * 0.45], 1)
    k = np.arange(m)[:, None] * 6
    f = np.concatenate([k + q for q in ((0, 4, 5), (0, 5, 2), (1, 5, 4), (1, 3, 5), (0, 1, 4), (2, 5, 3))])
    nn = np.stack([unit(n * 0.6 - w / large), unit(n * 0.6 + w / large)] * 2 + [n, n], 1)
    e1, e2 = v[:, 4] - v[:, 0], v[:, 5] - v[:, 0]
    if np.sum(np.einsum('ij,ij->i', np.cross(e1, e2), nn[:, 0])) < 0:
        f = f[:, ::-1]
    uv = np.broadcast_to(np.array(((0, 0), (0, 0.5), (0.4, 0), (0.4, 0.5), (0.1, 0.25), (0.3, 0.25)), float), (m, 6, 2)) + (np.arange(m) % 7)[:, None, None] * 0.13
    c = np.broadcast_to(teinte(tint) * np.array((0.7, 0.7, 0.7, 0.7, 1.15, 1.15))[:, None], (m, 6, 3))
    return b.add(mat, v.reshape(-1, 3), f, uv.reshape(-1, 2), np.clip(c, 0, 1).reshape(-1, 3), nn.reshape(-1, 3))


def coutures_bord(b, C, bords, rng, z0, z1, pas=0.085, corde=0.8, large=0.013, depuis=3, epais=0.024, brin=0.030, relief=0.016, pincer=0.35):
    """Une coque cousue : à chaque recouvrement, des points de corde de part et d'autre."""
    for v in bords[depuis:-1]:
        for s in (-1, 1):
            zz = np.arange(z0, z1, pas) + rng.uniform(-0.01, 0.01, len(np.arange(z0, z1, pas)))
            haut = np.linalg.norm(C.p(zz, v + 0.02) - C.p(zz, v - 0.02), axis=1) / 0.04                    # mètres par unité de v
            dv = brin / haut
            fin = np.clip(np.minimum(zz - C.bow, C.stern - zz) / pincer, 0.12, 1)
            lean = rng.uniform(-0.010, 0.010, len(zz)) * pas / 0.085
            a, z = C.p(zz + lean, v - dv, epais * 0.12), C.p(zz - lean, v + dv, epais * 0.80 * fin)
            piqures(b, 'corde', a * (s, 1, 1), z * (s, 1, 1), C.n(zz, v) * (s, 1, 1), large, relief, corde)
    return b


def ligne(C, v, z0, z1, n=24, dehors=0.0, s=1, dy=0.0):
    """Une ligne qui suit le bordé, de z0 à z1."""
    zz = np.linspace(z0, z1, n)
    return (C.p(zz, v, dehors) + (0, dy, 0)) * (s, 1, 1)


def nappe_bord(C, z0, z1, v0, v1, s, n=24, nv=3, dehors=0.004):
    """La peau du bordé entre deux hauteurs, prête pour une frise ou un signe : de gauche à droite pour qui regarde le bateau du large, puis de haut en bas."""
    zz = np.linspace(z0, z1, n) if s < 0 else np.linspace(z1, z0, n)
    lo, hi = (np.broadcast_to(np.interp(zz, (z0, z1), q) if np.ndim(q) else q, (n,)) for q in (v0, v1))
    return np.stack([C.p(zz, hi + (lo - hi) * t, dehors) * (s, 1, 1) for t in np.linspace(0, 1, nv)], 1)


def frise_bord(b, C, fam, nom, z0, z1, v0, v1, s, tint=1.0, n=26, dehors=0.004, **k):
    P = nappe_bord(C, z0, z1, v0, v1, s, n, 3, dehors)
    N_ = unit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)))
    c = np.broadcast_to(teinte(tint), P.shape)
    row = V.FRISES[fam].index(nom)
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, 1], axis=0), axis=1))])
    haut = np.linalg.norm(P[:, 0] - P[:, 2], axis=1).mean()
    tour = k.get('tour', 1.0) * 0.12 / max(haut, 1e-3)                                        # une bande plus haute : un motif plus grand
    uv = np.stack(np.meshgrid(d / 0.96 * tour + k.get('u0', 0.0), (row + 0.012 + 0.976 * np.linspace(0, 1, 3)) / 8, indexing='ij'), -1)
    return grid(b, k.get('mat') or 'frise%d' % fam, P, uv, c, N_)


def frise_libre(b, fam, nom, P, tint=1.0, u0=0.0, normale=None, mat=None):
    """Une frise sur une bande (nu, nv, 3), de gauche à droite puis de haut en bas, au bon rapport quelle que soit sa hauteur."""
    P = np.asarray(P, float)
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, P.shape[1] // 2], axis=0), axis=1))])
    haut = np.linalg.norm(P[:, 0] - P[:, -1], axis=1).mean()
    n = unit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0))) if normale is None else np.broadcast_to(unit(normale), P.shape)
    uv = np.stack(np.meshgrid(d / 0.96 * 0.12 / haut + u0, (V.FRISES[fam].index(nom) + 0.012 + 0.976 * np.linspace(0, 1, P.shape[1])) / 8, indexing='ij'), -1)
    return grid(b, mat or 'frise%d' % fam, P, uv, np.broadcast_to(teinte(tint), P.shape), n)


def lisse(b, mat, path, large, haut, tint, rng, up=Y, c=0.010, use=0.7, bouts=None, scale=None, twist=None):
    """Une longue pièce qui suit une ligne courbe."""
    return poutre(b, mat, np.asarray(path, float), None, large, haut, up, tint, c, rng, use, bouts=bouts, scale=scale, twist=twist)


def membrure(b, C, z, v0, v1, mat, tint, rng, large=0.050, haut=0.050, cotes=(1, -1), n=8, dedans=0.010, scale=None, c=0.008):
    """Une côte de bois contre l'intérieur du bordé."""
    vv = np.linspace(v0, v1, n)
    P, N_ = C.p(z, vv, -dedans - haut / 2), C.n(z, vv)
    for s in cotes:
        poutre(b, mat, P * (s, 1, 1), None, large, haut, -N_ * (s, 1, 1), tints(rng, tint, 0.07), c, rng, 0.6, bouts=1, scale=scale)
    return b


def plancher(b, mat, largeur, z0, z1, y, large, tint, rng, epais=0.022, jeu=0.004, n=26, xs=None, spread=0.09, clous=None, calfat=None, long=None, joints=(), creux=None):
    """Un pont : des planches d'un seul tenant, taillées selon largeur(z), la demi-largeur permise. creux(x, z) : vrai où il n'y en a pas.
    clous : (matière, teinte, rayon, [z…]) deux par planche sur chaque barrot ; calfat : la teinte du joint noir entre les planches."""
    zz = np.linspace(z0, z1, n)
    reach = np.maximum(np.array([largeur(q) for q in zz], float), 0.0)
    big = reach.max()
    count = int(np.ceil(big / large - 0.5))
    for k in range(-count, count + 1):
        lo, hi = k * large - large / 2 + jeu / 2, k * large + large / 2 - jeu / 2
        ok = (np.maximum(lo, -reach) < np.minimum(hi, reach) - 0.012)
        if not ok.any():
            continue
        i = np.nonzero(ok)[0]
        if len(i) < 2:
            continue
        q = zz[i[0]:i[-1] + 1]
        r = reach[i[0]:i[-1] + 1]
        if xs is not None and not (xs[0] <= k * large <= xs[1]):
            continue
        a, d = np.maximum(lo, -r), np.minimum(hi, r)
        droit = np.r_[False, (np.abs(np.diff(a, 2)) < 1e-9) & (np.abs(np.diff(d, 2)) < 1e-9), False] & (np.arange(len(q)) % 2 == 1)      # là où ses bords sont droits, une coupe sur deux suffit (l'ombre s'y pose)
        q, r, a, d = q[~droit], r[~droit], a[~droit], d[~droit]
        c0 = tints(rng, tint, spread)
        h = y + rng.uniform(-0.0015, 0.0015)
        ru, rv = rng.random(2)
        e = min(0.005, large * 0.06)
        rows = np.stack([np.stack([a, 0 * a + h - epais, q], 1), np.stack([a, 0 * a + h - e, q], 1), np.stack([a + e, 0 * a + h, q], 1),
                         np.stack([d - e, 0 * a + h, q], 1), np.stack([d, 0 * a + h - e, q], 1), np.stack([d, 0 * a + h - epais, q], 1)], 1)
        for j, (n_, k_) in enumerate((((-1, 0, 0), 0.45), ((-0.7, 0.7, 0), 0.75), ((0, 1, 0), 1.0), ((0.7, 0.7, 0), 0.75), ((1, 0, 0), 0.45))):
            P = rows[:, j:j + 2]
            uv = np.stack([np.repeat((q / TILE[mat][0] + ru)[:, None], 2, 1), (P[..., 0] + (0.02 if j in (0, 4) else 0) * np.array((0, 1))) / TILE[mat][1] + rv], -1)
            N_ = np.broadcast_to(unit(n_), P.shape)
            w = np.cross(P[1, 0] - P[0, 0], P[0, 1] - P[0, 0])
            grid(b, mat, P, uv, np.clip(np.broadcast_to(c0 * k_, P.shape), 0, 1), N_, np.dot(w, np.asarray(n_, float)) > 0)
        for end, sg in ((0, -1), (-1, 1)):
            P = rows[end]
            f = [(0, j, j + 1) for j in range(1, 5)]
            w = np.cross(P[2] - P[0], P[3] - P[0])
            b.add(mat, P, f if w[2] * sg > 0 else [t[::-1] for t in f], P[:, (0, 1)] / 0.6, np.clip(c0 * 0.6, 0, 1), np.broadcast_to((0, 0, sg), P.shape))
        if clous:
            cm, ct, cr, rangs = clous
            pts = [(x, h, zc + rng.uniform(-0.006, 0.006)) for zc in rangs if q[0] + 0.02 < zc < q[-1] - 0.02
                   for x in (np.interp(zc, q, a) + large * 0.22, np.interp(zc, q, d) - large * 0.22) if np.interp(zc, q, d) - np.interp(zc, q, a) > large * 0.6]
            semis(b, cm, pts, Y, cr, ct, 0.25)
    if calfat is not None:
        P = np.stack([np.stack([-reach, 0 * reach + y - epais * 0.35, zz], 1), np.stack([reach, 0 * reach + y - epais * 0.35, zz], 1)], 1)
        uv = np.stack([P[..., 2] / 2.4, P[..., 0] / 0.6], -1)
        w = np.cross(P[1, 0] - P[0, 0], P[0, 1] - P[0, 0])
        grid(b, mat, P, uv, np.broadcast_to(teinte(calfat), P.shape), np.broadcast_to(Y, P.shape), w[1] > 0)
    return b


# --- Gréement --------------------------------------------------------------------------------------------------------------------------------

def poulie(b, at, haut, plat, k=1.0, mat='chene', tint=FUME, fer=('forge', FER), corde=None):
    """Une poulie : sa caisse en olive, son réa, son estrope. haut : vers où elle est pendue ; plat : la normale de ses joues."""
    m = vers(haut, plat)
    o = Bag()
    a = np.linspace(-1.35, 1.35, 5)
    for s in (-1, 1):
        tournage(o, mat, [(0.034 * np.cos(q) ** 0.8, 0.055 * np.sin(q)) for q in a], (0, 0, s * 0.011), cotes=7, tint=tint)
    cord(o, [(0.026 * np.sin(q) * 1.05, 0.060 * np.cos(q) * 1.02, 0) for q in np.linspace(0, 2 * np.pi, 9)], 0.0065, 4, 0.85)
    semis(o, fer[0], [(0, 0, 0.030), (0, 0, -0.030)], [Z, -Z], 0.007, fer[1])
    return b.merge(o, at, matrix=m, scale=k)


def taquet(b, at, normale, sens, k=1.0, mat='chene', tint=FUME, corde=0.9, tours=3):
    """Un taquet et le cordage qui y est tourné."""
    n, d = unit(normale), unit(sens)
    at = np.asarray(at, float)
    tube(b, mat, [at - d * 0.085 * k + n * 0.050 * k, at - d * 0.030 * k + n * 0.034 * k, at + d * 0.030 * k + n * 0.034 * k, at + d * 0.085 * k + n * 0.050 * k], np.array((0.008, 0.014, 0.014, 0.008)) * k, 6, tint=tint)
    tube(b, mat, [at - n * 0.004, at + n * 0.030 * k], 0.017 * k, 6, tint=tint)
    for q in range(tours):
        h = (0.018 + 0.010 * q) * k
        s = np.cross(n, d)
        r = 0.030 * k
        w = 1 if q % 2 else -1
        cord(b, [at + n * h - d * 0.050 * k + s * r * w, at + n * (h + 0.012 * k), at + n * h + d * 0.050 * k - s * r * w, at + n * h + d * 0.060 * k + s * r * w * 0.4, at + n * h + d * 0.040 * k + s * r * w], 0.0065 * k, 4, corde)
    return b


def glene(b, at, r=0.17, tours=4, fil=0.011, tint=0.92, rng=None, bout=None):
    """Une glène de cordage lovée à plat, son bout qui dépasse."""
    rng = rng or np.random.default_rng(4)
    a = np.linspace(0, 2 * np.pi * tours, tours * 13)
    rad = r * (1.0 - 0.52 * a / a[-1]) + 0.006 * np.sin(a * 2.3)
    p = np.stack([np.cos(a) * rad, fil * (1.0 + 0.25 * np.sin(a * 1.7)) + 0 * a, np.sin(a) * rad], 1)
    a2 = np.linspace(0, 2 * np.pi * (tours - 1), (tours - 1) * 13)
    r2 = r * (0.50 + 0.42 * a2 / a2[-1]) + 0.006 * np.sin(a2 * 1.9)
    q = np.stack([np.cos(a2 + 0.7) * r2, fil * 2.9 + 0 * a2, np.sin(a2 + 0.7) * r2], 1)
    o = Bag()
    cord(o, p, fil, 5, tint)
    cord(o, q, fil, 5, np.asarray(tint) * 1.04)
    if bout is not None:
        cord(o, spline([p[0], p[0] * (1.12, 1, 1) + (0, 0, 0.05), bout], 8), fil, 5, tint)
    return b.merge(o, at)


def rouleau_pendu(b, at, normale, long=0.30, tours=5, fil=0.011, tint=0.9, rng=None, large=0.07):
    """Un cordage lové et pendu à un cabillot."""
    rng = rng or np.random.default_rng(6)
    n = unit(normale)
    s = np.cross(Y, n)
    for k in range(tours):
        w = large * (0.55 + 0.16 * k) * rng.uniform(0.9, 1.1)
        l_ = long * rng.uniform(0.86, 1.06)
        o = np.asarray(at, float) + n * (fil * (0.8 + 0.7 * (k % 3))) + s * (k - (tours - 1) / 2) * fil * 0.5
        cord(b, spline([o, o + s * w * 0.8 - Y * l_ * 0.35, o + s * w - Y * l_ * 0.75, o - Y * l_, o - s * w - Y * l_ * 0.75, o - s * w * 0.8 - Y * l_ * 0.35, o], 15), fil, 5, np.asarray(tint) * rng.uniform(0.9, 1.08))
    q = np.asarray(at, float) + n * fil * 1.6 - Y * long * 0.24
    cord(b, [q - s * large * 0.8, q + n * fil * 1.6, q + s * large * 0.8, q - n * fil * 0.8, q - s * large * 0.8 + Y * fil * 2, q + n * fil * 1.8 + Y * fil * 2, q + s * large * 0.8 + Y * fil * 2], fil, 5, tint)
    return b


def cabillot(b, at, haut=Y, k=1.0, mat='chene', tint=MIEL):
    """La cheville tournée où l'on amarre un cordage."""
    return tournage(b, mat, [(0.0, -0.13 * k), (0.010 * k, -0.125 * k), (0.012 * k, 0.0), (0.020 * k, 0.004 * k), (0.016 * k, 0.030 * k), (0.021 * k, 0.085 * k), (0.014 * k, 0.108 * k), (0, 0.112 * k)], at, haut, 7, tint)


def voile(b, f, nu, nv, laizes, mat='toile', ralingue=(0.012, 'corde', 0.86), coutures=None, epais=0.0):
    """La voile f(u, v) -> points (u de bâbord à tribord, v de la vergue au bas). laizes : la teinte de chaque lé, de bâbord à tribord, ou (matière, teinte).
    coutures : teinte du double fil entre deux lés."""
    u, v = np.linspace(0, 1, nu * len(laizes) + 1), np.linspace(0, 1, nv + 1)
    G, H = np.meshgrid(u, v, indexing='ij')
    P = f(G, H)
    e1, e2 = np.gradient(P, axis=0), np.gradient(P, axis=1)
    N_ = unit(np.cross(e2, e1))
    su = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1))])
    sv = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2).mean(0))])
    for k, l in enumerate(laizes):
        m, c = l if isinstance(l[0], str) else (mat, l)
        q = np.arange(k * nu, (k + 1) * nu + 1)
        uv = np.stack(np.meshgrid(su[q] / TILE[m][0] + 0.37 * k, sv / TILE[m][1] + 0.23 * k, indexing='ij'), -1)
        c = np.asarray(c, float)
        cc = np.broadcast_to(c if c.ndim > 1 else teinte(c), (len(q), len(v), 3)) * (1 - 0.10 * np.abs(np.linspace(-1, 1, len(q))) ** 6)[:, None, None]
        grid(b, m, P[q], uv, np.clip(cc, 0, 1), N_[q])
    if coutures is not None:
        for k in range(1, len(laizes)):
            i = k * nu
            for s in (-1, 1):
                w = unit(e1[i]) * 0.008
                o = N_[i] * 0.0025 * s
                for d in (-1, 1):
                    q = np.stack([P[i] + o + w * d * 1.3 - w * 0.22, P[i] + o + w * d * 1.3 + w * 0.22], 0)
                    grid(b, mat, q, np.stack(np.meshgrid((0, 0.01), sv / 1.5, indexing='ij'), -1), np.broadcast_to(teinte(coutures), q.shape), np.stack([N_[i]] * 2) * s, s > 0)
    if ralingue:
        r, rm, rt = ralingue
        edge = np.vstack([P[:, 0], P[-1, 1:], P[::-1, -1][1:], P[0, ::-1][1:]])
        if rm == 'corde':
            cord(b, edge, r, 5, rt)
        else:
            tube(b, rm, edge, r, 5, tint=rt, caps=False)
    return P, N_


def sur_voile(f, u0, u1, v0, v1, n=9, dehors=0.006, face_=-1):
    """Un morceau de la voile, prêt pour un signe : de gauche à droite pour qui le regarde, puis de haut en bas. face_ : -1 vu de l'avant (la proue), 1 vu de l'arrière."""
    u = np.linspace(u0, u1, n) if face_ > 0 else np.linspace(u1, u0, n)
    v = np.linspace(v0, v1, n)
    G, H = np.meshgrid(u, v, indexing='ij')
    P = f(G, H)
    nn = unit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)))
    nn = nn * np.where(nn[..., 2:] * face_ < 0, -1, 1)
    return P + nn * dehors


def signe_net(b, fam, nom, P, tint=1.0, part=1.0):
    """signe_sur(), mais le milieu seul de l'emblème : part, la part gardée de sa case (pour laisser son cercle dehors)."""
    P = np.asarray(P, float)
    i, j = divmod(V.SIGNES[fam].index(nom), 2)
    u, v = ((q + 0.5 + np.linspace(-0.5, 0.5, n) * part) / 2 for q, n in ((j, P.shape[0]), (i, P.shape[1])))
    n = unit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)))
    return grid(b, 'signe%d' % fam, P, np.stack(np.meshgrid(u, v, indexing='ij'), -1), np.broadcast_to(teinte(tint), P.shape), n)


def signe_disque(b, fam, nom, f, cu, cv, r, part, tint, face_, dehors=0.020, n=48, nr=7):
    """Le milieu rond d'un emblème, peint sur la voile : part, jusqu'où on le garde (le corbeau : 0,70, sans l'anneau qui l'entoure) ; r : son rayon en mètres."""
    W, H = mesures(f, cu, cv)
    a, q = np.linspace(0, 2 * np.pi, n + 1), np.linspace(0, 1, nr + 1)
    A, Q = np.meshgrid(a, q, indexing='ij')
    x, y = np.sin(A) * Q, -np.cos(A) * Q                                                       # vers la droite et vers le bas, pour qui le regarde
    U, V_ = cu + x * r / W * face_, cv + y * r / H
    P = f(U, V_)
    e = 1e-3
    N_ = unit(np.cross(f(U + e, V_) - f(U - e, V_), f(U, V_ + e) - f(U, V_ - e)))
    N_ = N_ * np.where(N_[..., 2:] * face_ < 0, -1, 1)
    i, j = divmod(V.SIGNES[fam].index(nom), 2)
    uv = np.stack([(j + 0.5 + x * part / 2) / 2, (i + 0.5 + y * part / 2) / 2], -1)
    w = np.cross(P[3, -1] - P[2, -1], P[2, -2] - P[2, -1])
    return grid(b, 'signe%d' % fam, P + N_ * dehors, uv, np.broadcast_to(teinte(tint), P.shape), N_, np.dot(w, N_[2, -1]) < 0)


def mesures(f, cu, cv):
    """Combien de mètres de toile pour une unité de u, et de v, autour d'un point."""
    e = 0.02
    p = lambda u, v: f(np.array([u]), np.array([v]))[0]
    return np.linalg.norm(p(cu + e, cv) - p(cu - e, cv)) / (2 * e), np.linalg.norm(p(cu, cv + e) - p(cu, cv - e)) / (2 * e)


def rond_peint(b, f, cu, cv, r0, r1, mat, tint, face_, n=48, dehors=0.008, flou=0.0, rng=None, lobes=0, creux=0.0, nr=1):
    """Un anneau (r0 > 0) ou un disque (r0 = 0) peint sur la voile, en mètres ; lobes, creux : son bord festonné ; flou : son bord inégal."""
    W, H = mesures(f, cu, cv)
    a = np.linspace(0, 2 * np.pi, n + 1)
    j = lambda: (1 + (flou * rng.uniform(-1, 1, n + 1) if flou else 0 * a))
    lob = 1 - creux * np.abs(np.sin(a * lobes / 2)) if lobes else 1 + 0 * a
    inner, outer = r0 * j() * (lob if r0 else 1), r1 * j() * lob
    inner[-1], outer[-1] = inner[0], outer[0]
    rr = np.stack([inner + (outer - inner) * t for t in np.linspace(0, 1, nr + 1)], 1)
    U, V_ = cu + rr * np.cos(a)[:, None] / W * face_, cv + rr * np.sin(a)[:, None] / H
    P = f(U, V_)
    e = 1e-3
    N_ = unit(np.cross(f(U + e, V_) - f(U - e, V_), f(U, V_ + e) - f(U, V_ - e)))
    N_ = N_ * np.where(N_[..., 2:] * face_ < 0, -1, 1)
    P = P + N_ * dehors
    uv = np.stack([(U - cu) * W, (V_ - cv) * H], -1) / np.asarray(TILE[mat])
    i = n // 5
    w = np.cross(P[i + 1, -1] - P[i, -1], P[i, 0] - P[i, -1])
    return grid(b, mat, P, uv, np.broadcast_to(teinte(tint), P.shape), N_, np.dot(w, N_[i, -1]) < 0)


def pave_peint(b, f, cu, cv, coins, mat, tint, face_, dehors=0.010, pas=0.20):
    """Un quadrilatère peint sur la voile ; coins : bas gauche, bas droite, haut droite, haut gauche, en mètres autour de (cu, cv), vus par celui qui regarde (y en haut)."""
    W, H = mesures(f, cu, cv)
    q = np.asarray(coins, float)
    nx = max(1, int(np.ceil(max(np.linalg.norm(q[1] - q[0]), np.linalg.norm(q[2] - q[3])) / pas)))
    ny = max(1, int(np.ceil(max(np.linalg.norm(q[3] - q[0]), np.linalg.norm(q[2] - q[1])) / pas)))
    s, t = np.meshgrid(np.linspace(0, 1, nx + 1), np.linspace(1, 0, ny + 1), indexing='ij')
    M_ = (q[0] * ((1 - s) * (1 - t))[..., None] + q[1] * (s * (1 - t))[..., None] + q[2] * (s * t)[..., None] + q[3] * ((1 - s) * t)[..., None])
    U, V_ = cu + M_[..., 0] / W * face_, cv - M_[..., 1] / H
    P = f(U, V_)
    e = 1e-3
    N_ = unit(np.cross(f(U + e, V_) - f(U - e, V_), f(U, V_ + e) - f(U, V_ - e)))
    N_ = N_ * np.where(N_[..., 2:] * face_ < 0, -1, 1)
    w = np.cross(P[0, 1] - P[0, 0], P[1, 0] - P[0, 0])
    return grid(b, mat, P + N_ * dehors, M_ / np.asarray(TILE[mat]) + 0.13, np.broadcast_to(teinte(tint), P.shape), N_, np.dot(w, N_[0, 0]) < 0)


def chateau_peint(b, f, cu, cv, k, face_, clair, sombre, dehors=0.020, pas=0.12, dessus=0.008):
    """L'emblème des hauts bourgs, bien net : un château à trois tours, sa porte et ses fenêtres. k : sa demi-hauteur en mètres ; clair, sombre : (matière, teinte)."""
    pave = lambda x0, x1, y0, y1, c=clair, d=0.0, e=0.0: pave_peint(b, f, cu, cv, np.array(((x0 - e, y0), (x1 + e, y0), (x1, y1), (x0, y1))) * k, *c, face_, dehors + d, pas)
    pave(-0.86, 0.86, -1.0, -0.86)                                                             # le socle
    pave(-0.80, 0.80, -0.83, -0.02)                                                            # la courtine et ses créneaux
    for x in (-0.36, 0.0, 0.36):
        pave(x - 0.10, x + 0.10, -0.02, 0.13)
    for s in (-1, 1):                                                                        # les deux tours
        x = s * 0.66
        pave(x - 0.20, x + 0.20, -0.02, 0.34)
        pave(x - 0.27, x + 0.27, 0.34, 0.47)
        for q in (-0.19, 0.0, 0.19):
            pave(x + q - 0.062, x + q + 0.062, 0.47, 0.62)
        pave(x - 0.055, x + 0.055, -0.30, 0.10, sombre, dessus)
    pave(-0.24, 0.24, 0.13, 0.66)                                                              # le donjon
    pave(-0.32, 0.32, 0.66, 0.80)
    for q in (-0.24, 0.0, 0.24):
        pave(q - 0.075, q + 0.075, 0.80, 1.0)
    pave(-0.062, 0.062, 0.26, 0.54, sombre, dessus)
    pave(-0.21, 0.21, -0.83, -0.42, sombre, dessus)                                             # la porte et son arc
    a = np.linspace(0, np.pi, 7)
    for p, q in zip(a[:-1], a[1:]):
        pave_peint(b, f, cu, cv, np.array(((np.cos(q) * 0.21, -0.42), (np.cos(p) * 0.21, -0.42), (np.cos(p) * 0.21, -0.42 + np.sin(p) * 0.24), (np.cos(q) * 0.21, -0.42 + np.sin(q) * 0.24))) * k, *sombre, face_, dehors + dessus, pas)
    for y in (-0.62, -0.42, -0.22):                                                            # les joints des pierres
        for s in (-1, 1):
            pave(*sorted((s * 0.30, s * (0.80 if y != -0.22 else 0.56))), y - 0.012, y + 0.012, sombre, dessus * 0.8)
    for s in (-1, 1):
        pave(*sorted((s * 0.52, s * 0.54)), -0.62, -0.42, sombre, dessus * 0.8)
        pave(*sorted((s * 0.40, s * 0.42)), -0.42, -0.22, sombre, dessus * 0.8)
        pave(*sorted((s * 0.40, s * 0.42)), -0.83, -0.62, sombre, dessus * 0.8)


def garcettes(b, f, vs, n, long=0.22, r=0.006, tint=0.9, rng=None):
    """Les rangs de petits cordages qui servent à réduire la voile, des deux côtés."""
    rng = rng or np.random.default_rng(3)
    for v in vs:
        for u in (np.arange(n) + 0.5) / n:
            p = f(np.array([u]), np.array([v]))[0]
            for s in (-1, 1):
                o = p + (0, 0, s * 0.010)
                cord(b, [o, o + (rng.uniform(-0.01, 0.01), -long * 0.5, s * 0.020), o + (rng.uniform(-0.03, 0.03), -long * rng.uniform(0.85, 1.1), s * 0.012)], r, 4, tint)
            rivet(b, p + (0, 0, 0.004), Z, r * 1.8, 'corde', tint, 0.5, 5)
            rivet(b, p - (0, 0, 0.004), -Z, r * 1.8, 'corde', tint, 0.5, 5)
    return b


def poser_figure(b, nom, mat, at, avant, haut, taille, tint, triangles, autre=None, creux=0.0, grain=1.0, nuance=None):
    """Comme sculpture(), avec un second ton : autre = (fonction des points de la figure -> vrai ou faux, matière, teinte) ; nuance : fonction des
    points de la figure -> teinte de chacun (à la place de tint). Rend la fonction qui place un point de la figure."""
    v, t, n, c = prendre(nom, triangles)
    c = np.maximum(c, creux)
    ton = np.array([teinte(q) for q in nuance(v)]) if nuance else None
    f = unit(avant)
    u = unit(np.asarray(haut, float) - f * np.dot(haut, f))
    m = np.stack([f, u, np.cross(f, u)], 1)
    masks = [(np.ones(len(t), bool), mat, tint)]
    if autre is not None:
        who = np.asarray(autre[0](v[t].mean(1)), bool)
        masks = [(~who, mat, tint), (who, autre[1], autre[2])]
    for mask, mt, ct in masks:
        g = t[mask].ravel()
        if not len(g):
            continue
        p, nn = v[g] * taille, n[g]
        ax = np.abs(np.cross(p.reshape(-1, 3, 3)[:, 1] - p.reshape(-1, 3, 3)[:, 0], p.reshape(-1, 3, 3)[:, 2] - p.reshape(-1, 3, 3)[:, 0])).argmax(1).repeat(3)
        uv = np.where((ax == 0)[:, None], p[:, (1, 2)], np.where((ax == 1)[:, None], p[:, (0, 2)], p[:, (1, 0)])) * grain / np.asarray(TILE[mt]) + 0.21
        o = Bag()
        o.add(mt, p, np.arange(len(p)).reshape(-1, 3), uv, np.clip((teinte(ct) if ton is None else ton[g]) * c[g][:, None], 0, 1), nn)
        b.merge(o, at, matrix=m)
    return lambda q: np.asarray(at, float) + (np.asarray(q, float) * taille) @ m.T


def crocs(b, place, liste, taille, mat='os', tint=IVOIRE, gros=0.30):
    """Des dents plantées dans une figure : liste de (racine, sens, longueur) dans son repère."""
    o = place((0, 0, 0))
    for at, way, l_ in liste:
        a = place(at)
        d = unit(place(way) - o)
        long = l_ * taille
        tube(b, mat, [a - d * long * 0.25, a + d * long * 0.45 , a + d * long + (0, 0, long * 0.06)], (long * gros * 0.95, long * gros * 0.72, long * 0.02), 6, tint=tint)
    return b


def plume_sur(b, C, z, v, sens, long, large, s, mat, tint, dehors=0.010, n=7, courbe=0.0, epais=0.010, contraste=1.0, rachis=None):
    """Une plume plaquée contre le bordé : du pied (z, v) vers sens (dz, dv en mètres le long de la peau), renflée au milieu, son rachis en creux."""
    t = np.linspace(0, 1, n)
    d = np.asarray(sens, float) / np.linalg.norm(sens)
    haut = np.linalg.norm(C.p(z, min(v + 0.05, 1)) - C.p(z, max(v - 0.05, 0))) / 0.10            # mètres par unité de v, ici
    w = large * np.clip(np.minimum(0.72 + 1.6 * t, 1.0) * np.sqrt(np.clip(1 - (np.clip(t - 0.70, 0, 1) / 0.30) ** 2, 0, 1)), 0.03, None)
    cz, cy = d[0] * long * t, d[1] * long * t + courbe * long * t ** 2
    q = np.array((-d[1], d[0]))
    rows = []
    for a, e in ((-1.0, 0.10), (-0.50, 0.85), (0.0, 0.50), (0.50, 0.95), (1.0, 0.55)):
        rows.append(C.p(np.clip(z + cz + q[0] * w * a, C.bow, C.stern), np.clip(v + (cy + q[1] * w * a) / haut, 0, 1.0), dehors + epais * e * np.clip(1.15 - 0.5 * t, 0, 1)))
    P = np.stack(rows, 1) * (s, 1, 1)
    N_ = unit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)))
    if np.sum(N_ * (s, 0, 0)) < 0:
        N_ = -N_
    uv = np.stack([np.repeat((t * long)[:, None], 5, 1), np.linspace(-1, 1, 5)[None] * large * np.ones((n, 1))], -1) / np.asarray(TILE[mat])
    c = teinte(tint) * (1 + (np.array((0.55, 1.0, 0.60, 1.08, 0.80)) - 1) * contraste)[None, :, None] * (0.74 + 0.36 * t)[:, None, None]
    w_ = np.cross(P[n // 2, 0] - P[n // 2 - 1, 0], P[n // 2, 1] - P[n // 2, 0])
    grid(b, mat, P, uv, np.clip(c, 0, 1), N_, np.dot(w_, N_[n // 2, 0]) > 0)
    if rachis:                                                                              # sa tige, dans le creux
        k = max(2, int(round(n * 0.85)))
        tube(b, rachis[0], (P[:, 2] + N_[:, 2] * rachis[2] * 0.35)[:k], (rachis[2], rachis[2] * 0.9, rachis[2] * 0.4), 4, tint=rachis[1], caps=False)
    return b


# --- À bord --------------------------------------------------------------------------------------------------------------------------------------

def grappin(b, at, rng, k=1.0, fer=('forge', FER), yaw=35):
    """Un grappin à quatre pattes posé sur le côté."""
    o = Bag()
    tube(o, fer[0], [(0, 0, 0), (0, 0.42, 0)], (0.014, 0.011), 7, tint=fer[1])
    anneau(o, fer[0], (0, 0.455, 0), Z, 0.034, 0.008, fer[1], 12, 5)
    for q in range(4):
        d = np.array((np.cos(q * np.pi / 2 + 0.6), 0, np.sin(q * np.pi / 2 + 0.6)))
        tube(o, fer[0], spline([(0, 0.0, 0), d * 0.085 - Y * 0.018, d * 0.150 + Y * 0.045, d * 0.165 + Y * 0.115], 6), (0.013, 0.012, 0.010, 0.007), 6, tint=fer[1])
        lame(o, [(-0.026, 0.0), (0.0, 0.062), (0.026, 0.0), (0.0, -0.012)], d * 0.160 + Y * 0.085, np.cross(d, Y), Y, 0.007, 0.3, 0.5)
    return b.merge(o, at, yaw, 0, 84, k)


def coussin(b, at, large, prof, haut, mat, tint, rng, gland=None, yaw=0.0):
    """Un coussin rebondi, ses quatre coins qui tirent."""
    o = Bag()
    u = np.linspace(-1, 1, 11)
    U, W = np.meshgrid(u, u, indexing='ij')
    pince, pince2 = 1 - 0.07 * (1 - U ** 2), 1 - 0.07 * (1 - W ** 2)
    h = haut / 2 * np.clip((1 - U ** 4) * (1 - W ** 4), 0, 1) ** 0.42 * (1 + 0.05 * np.sin(U * 5 + 1) * np.sin(W * 4))
    for s in (1, -1):
        P = np.stack([U * large / 2 * pince2, haut / 2 + s * h, -W * prof / 2 * pince], -1)
        uv = np.stack([U * large, W * prof], -1) / 2 / np.asarray(TILE[mat])
        N_ = unit(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)))
        N_ = np.where((N_[..., 1:2] * s) < 0, -N_, N_)
        w = np.cross(P[5, 6] - P[5, 5], P[6, 5] - P[5, 5])
        grid(o, mat, P, uv, np.clip(np.broadcast_to(teinte(tint) * (1.0 if s > 0 else 0.6), P.shape), 0, 1), N_, w[1] * s < 0)
    if gland:
        bord = np.stack([U * large / 2 * pince2, 0 * U + haut / 2, -W * prof / 2 * pince], -1)
        cord(o, np.concatenate([bord[:, 0], bord[-1, 1:], bord[::-1, -1][1:], bord[0, ::-1][1:]]), 0.0062, 5, gland)
        for sx in (-1, 1):
            for sz in (-1, 1):
                gland_(o, np.array((sx * large / 2, haut / 2, sz * prof / 2)), unit((sx, -0.9, sz)), 1.0, gland)
    return b.merge(o, at, yaw)


def gland_(b, at, sens=-Y, k=1.0, tint=DORE):
    """Un gland de passementerie."""
    d = unit(sens)
    boule(b, 'corde', np.asarray(at, float) + d * 0.012 * k, 0.012 * k, tint, 7, 4)
    tournage(b, 'corde', [(0.009 * k, 0.0), (0.012 * k, 0.012 * k), (0.017 * k, 0.055 * k), (0, 0.055 * k)], np.asarray(at, float) + d * 0.018 * k, d, 7, tint)


def pieces(b, f, rng, liste, fil=(0.80, 0.72, 0.58)):
    """Des pièces cousues sur la voile, à gros points : (u, v, demi-largeur, demi-hauteur, teinte)."""
    for u, w, du, dv, c in liste:
        jeu = rng.uniform(-0.012, 0.012, (8, 8, 1)) * (1, 0.6, 0) * (np.abs(np.linspace(-1, 1, 8))[:, None, None] > 0.9)
        for s in (-1, 1):
            P = sur_voile(f, u - du, u + du, w - dv, w + dv, 8, 0.012, s) + jeu
            sheet(b, 'toile', P, c)
            N_ = unit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)))
            N_ = N_ * np.where(N_[..., 2:] * s < 0, -1, 1)
            for edge, ne in ((P[:, 0], N_[:, 0]), (P[-1], N_[-1]), (P[::-1, -1], N_[::-1, -1]), (P[0, ::-1], N_[0, ::-1])):
                L_ = lengths(edge)
                d = np.arange(0.03, L_[-1], 0.050)
                at = lambda q: np.stack([np.interp(d, L_, q[:, k]) for k in range(3)], 1)
                p, n = at(edge), unit(at(ne))
                t = unit(edge[-1] - edge[0])
                w_ = np.cross(n, t)
                piqures(b, 'corde', p + w_ * 0.018 - t * 0.006 + n * 0.001, p - w_ * 0.018 + t * 0.006 + n * 0.001, n, 0.008, 0.005, fil)


def coffre_ferre(b, at, long, haut, prof, rng, tint, fer, mat='chene', serrure=True, yaw=0.0):
    """Un coffre de bord au couvercle bombé, ses bandes et sa serrure ; sa longueur sur x, son devant vers +z."""
    o = Bag()
    h = haut * 0.62
    e_ = 0.020
    for s in (1, -1):
        cloison(o, mat, (-long / 2, 0, prof / 2) if s > 0 else (long / 2, 0, -prof / 2), X * s, Y, long, h, 2, e_, tint, rng)
    for s in (-1, 1):
        cloison(o, mat, (s * long / 2, 0, prof / 2 * s), -Z * s, Y, prof, h, 2, e_, np.asarray(teinte(tint)) * 0.92, rng)
    a = np.linspace(0, np.pi, 9)
    arc_ = np.stack([-np.cos(a) * (prof / 2 + 0.010), h + 0.006 + np.sin(a) * (haut - h)], 1)[::-1]
    for i in range(8):
        P = np.array([[(x, y, z) for z, y in arc_[i:i + 2]] for x in (-long / 2 - 0.008, long / 2 + 0.008)])
        m = arc_[i:i + 2].mean(0) - (0, h)
        n = unit((0, m[1], m[0]))
        w = np.cross(P[1, 0] - P[0, 0], P[0, 1] - P[0, 0])
        grid(o, mat, P, np.stack([P[..., 0] / 2.4, (P[..., 2] + P[..., 1]) / 0.6 + rng.random()], -1), np.broadcast_to(tints(rng, tint, 0.08), P.shape), np.broadcast_to(n, P.shape), np.dot(w, n) > 0)
    for s in (-1, 1):
        q = np.array([(s * (long / 2 + 0.008), y, z) for z, y in arc_])
        f_ = [(0, i, i + 1) for i in range(1, 8)]
        w = np.cross(q[2] - q[0], q[4] - q[0])
        o.add(mat, q, f_ if w[0] * s > 0 else [t[::-1] for t in f_], q[:, (2, 1)] / 0.6, np.asarray(teinte(tint)) * 0.85, np.broadcast_to((s, 0, 0), q.shape))
    m_, c_ = fer
    for x in (-long * 0.34, long * 0.34):
        p = np.array([(x, 0.0, prof / 2 + 0.001), (x, h, prof / 2 + 0.001)] + [(x, y + 0.001, z) for z, y in arc_] + [(x, h, -prof / 2 - 0.001), (x, 0, -prof / 2 - 0.001)])
        out = unit(np.array([(0, 0, 1), (0, 0, 1)] + [unit((0, y - h, z)) for z, y in arc_] + [(0, 0, -1), (0, 0, -1)], float))
        bande(o, m_, p, out, 0.040, 0.006, c_)
        semis(o, m_, [(x, y, prof / 2 + 0.006) for y in (0.03, h * 0.55, h - 0.02)], Z, 0.007, np.clip(teinte(c_) * 1.6, 0, 1))
    if serrure:
        planche(o, m_, (0, h - 0.055, prof / 2 + 0.007), (0, h + 0.040, prof / 2 + 0.007), 0.062, 0.006, Z, c_, 0.002, rng)
        anneau(o, m_, (0, h - 0.050, prof / 2 + 0.018), X, 0.018, 0.0045, np.clip(teinte(c_) * 1.6, 0, 1), 12, 5)
    for s in (-1, 1):
        cord(o, spline([(s * (long / 2 + 0.006), h * 0.72, 0.055), (s * (long / 2 + 0.030), h * 0.52, 0.035), (s * (long / 2 + 0.030), h * 0.52, -0.035), (s * (long / 2 + 0.006), h * 0.72, -0.055)], 7), 0.009, 5, 0.75)
    return b.merge(o, at, yaw)


def crosse(centre, r0, r1, a0, a1, n, sens=1):
    """Les points (y, z) d'une spirale dans le plan de la quille ; sens 1 : elle s'enroule vers l'avant en montant."""
    a = np.radians(np.linspace(a0, a1, n))
    r = np.linspace(r0, r1, n)
    return [(centre[0] + np.sin(q) * w, centre[1] - sens * np.cos(q) * w) for q, w in zip(a, r)]


def tapis(b, xs, zs, y, rng, mat='brocart', tint=(0.52, 0.10, 0.09), bord=(0.95, 0.74, 0.38), frange=0.045):
    """Une carpette : son champ, son galon et ses franges."""
    x0, x1 = xs
    z0, z1 = zs
    n = 7
    zz = np.linspace(z0, z1, n)
    onde = rng.uniform(-0.001, 0.002, n)
    P = np.stack([np.stack([np.full(n, x), y + onde, zz], 1) for x in (x0, x1)], 0)
    sheet(b, mat, P, tint)
    for q0, q1 in ((x0 + 0.012, x0 + 0.050), (x1 - 0.050, x1 - 0.012)):
        frise_sur(b, 2, 'losanges', np.stack([np.stack([np.full(n, x), y + onde + 0.0015, zz], 1) for x in (q0, q1)], 1), bord)
    for z, s in ((z0, -1), (z1, 1)):
        x = np.arange(x0 + 0.01, x1, 0.017)
        a = np.stack([x, 0 * x + y + 0.002, 0 * x + z], 1)
        piqures(b, 'corde', a, a + np.stack([rng.uniform(-0.006, 0.006, len(x)), 0 * x - 0.002, 0 * x + s * frange], 1), Y, 0.008, 0.003, bord)


def cote_os(b, C, z, v0, haut, rng, r=0.036, mat='os', tint=(0.80, 0.76, 0.68), cotes=(1, -1), dedans=0.012, n=15, creux=0.10):
    """Une côte de baleine pour membrure : elle suit le dedans du bordé, dépasse du bord et se recourbe."""
    vv = np.linspace(v0, 0.98, 8)
    P = C.p(z, vv, -dedans - r * 0.8)
    top, t = P[-1], unit(P[-1] - P[-2])
    out = np.array((1.0, 0, 0))
    plus = [top + t * haut * 0.34 + out * creux * 0.16, top + t * haut * 0.70 + out * creux * 0.14, top + t * haut - out * creux * 0.22]
    p = np.vstack([P, plus])
    for s in cotes:
        q = spline(p * (s, 1, 1), n) + (0, 0, 0)
        q[:, 2] += rng.uniform(-0.012, 0.012) * np.linspace(0, 1, n) ** 2
        tube(b, mat, q, (r * 0.92, r * 1.08, r, r * 0.92, r * 0.80, r * 0.24), 8, tint=tints(rng, tint, 0.06), rng=rng, flat=0.72, up=unit(np.stack([np.full(n, s * 1.0), 0 * q[:, 1], 0 * q[:, 1]], 1)))


def crane_marin(b, at, avant, haut, taille, tint, ouvert=20.0, t1=3600, t2=2200, mat='os'):
    """Le crâne de la bête de mer et sa mâchoire, ouverte de tant de degrés. Rend la fonction qui place un point (avant, haut, côté) en mètres."""
    f = unit(avant)
    u = unit(np.asarray(haut, float) - f * np.dot(haut, f))
    at = np.asarray(at, float)
    poser_figure(b, 'leviathan', mat, at, f, u, taille, tint, t1, creux=0.30, grain=0.8)
    q = np.radians(ouvert)
    f2, u2 = f * np.cos(q) - u * np.sin(q), u * np.cos(q) + f * np.sin(q)
    tj = taille * 1.18
    pivot = at + f * (-0.050 * tj + 0.0115 * taille) + u * (0.015 * tj - 0.0250 * taille)          # contre la joue du crâne
    poser_figure(b, 'b_machoire', mat, pivot + f2 * 0.050 * tj - u2 * 0.015 * tj, f2, u2, tj, tint, t2, creux=0.30, grain=0.8)
    return lambda a, h, c=0.0: at + f * a + u * h + np.cross(f, u) * c


def flotteur(b, at, r, rng, tint=(0.40, 0.68, 0.62), fil=0.055):
    """Une boule de verre dans ses tours de corde ; fil : leur grosseur, en part du rayon."""
    o = Bag()
    tournage(o, 'glacis', [(np.cos(t) * r if abs(t) < 1.5 else 0, np.sin(t) * r) for t in np.linspace(-np.pi / 2, np.pi / 2, 7)], (0, 0, 0), cotes=11, tint=tints(rng, tint, 0.10))
    a = np.linspace(0, 2 * np.pi, 11)
    c = np.stack([np.sin(a), 0 * a, np.cos(a)], 1) * r * 1.05
    tilt = turn(rng.uniform(0, 360), rng.uniform(-25, 25), rng.uniform(-25, 25))
    for m in (np.array(((1, 0, 0), (0, 0, 1), (0, -1, 0)), float), np.array(((0, 1, 0), (-1, 0, 0), (0, 0, 1)), float)):
        cord(o, c @ m.T, fil * r, 3, 0.72)
    return b.merge(o, at, matrix=tilt)


def aile(b, C, s, mat, tint, dehors=0.030, k=1.0, large=1.0, rel=1.0, os_=True, contraste=1.0, rachis=None):
    """L'aile repliée d'un cygne, couchée contre les virures du haut : trois rangs de plumes, de l'étrave vers le milieu.
    k : ses longueurs, large : ses largeurs, rel : son relief (1 : ceux de la barque)."""
    c = teinte(tint)
    z = lambda q: C.bow + k * (q + 3.2)
    for i in range(6, -1, -1):                                                               # les grandes plumes, celle du haut par-dessus
        plume_sur(b, C, z(-2.72 + 0.030 * i), 0.940 - 0.052 * i, (1, 0.012 - 0.030 * i), k * (1.50 - 0.125 * i), 0.058 * large, s, mat, np.clip(c * (0.98 - 0.03 * (i % 2)), 0, 1), dehors + rel * 0.0016 * (6 - i), 9, -0.020 * k, 0.010 * rel, contraste, rachis)
    for i in range(5, -1, -1):
        plume_sur(b, C, z(-2.88 + 0.024 * i), 0.945 - 0.060 * i, (1, 0.0 - 0.045 * i), k * (0.80 - 0.060 * i), 0.060 * large, s, mat, np.clip(c * (1.04 - 0.03 * (i % 2)), 0, 1), dehors + rel * (0.0115 + 0.0016 * (5 - i)), 8, -0.03 * k, 0.010 * rel, contraste, rachis)
    for r, (z0, long, n) in enumerate(((-2.88, 0.40, 5), (-2.98, 0.26, 5))):
        for i in range(n - 1, -1, -1):
            plume_sur(b, C, z(z0 + 0.018 * i), 0.945 - 0.070 * i, (1, -0.02 - 0.06 * i), k * (long - 0.02 * i), 0.062 * large, s, mat, np.clip(c * 1.05, 0, 1), dehors + rel * (0.022 + 0.0105 * r + 0.0016 * (n - i)), 7, -0.02 * k, 0.010 * rel, contraste, rachis)
    if os_:                                                                                  # l'os de l'aile
        p = np.array([C.p(z(q), v, dehors + rel * d) * (s, 1, 1) for q, v, d in ((-3.12, 0.90, 0.010), (-2.95, 0.960, 0.032), (-2.6, 0.972, 0.026), (-2.2, 0.970, 0.014), (-1.85, 0.965, 0.004))])
        tube(b, mat, spline(p, 14), np.array((0.026, 0.036, 0.028, 0.020, 0.010)) * rel, 7, tint=np.clip(c * 1.05, 0, 1))
    return b


def plume_libre(b, pied, bout, large, normale, mat, tint, courbe=0.0, epais=0.02, n=8, envers=None, contraste=1.0, rachis=None):
    """Une plume dressée, vue des deux côtés : du pied au bout, le plat vers « normale » ; courbe : de combien son bout se recourbe vers elle.
    bout absent : pied est le chemin de son rachis (et normale peut en donner une par point) ; rachis : (matière, teinte, rayon) de sa tige."""
    if bout is None:
        axe = np.asarray(pied, float)
        n, L_ = len(axe), lengths(axe)
        t, long, m = L_ / L_[-1], L_[-1], np.broadcast_to(unit(normale), axe.shape)
    else:
        a, z = np.asarray(pied, float), np.asarray(bout, float)
        d = unit(z - a)
        m = unit(np.asarray(normale, float) - d * np.dot(normale, d))
        t, long = np.linspace(0, 1, n), np.linalg.norm(z - a)
        axe = a + (z - a) * t[:, None] + m * (courbe * t ** 2)[:, None]
        m = np.broadcast_to(m, axe.shape)
    dm = unit(np.gradient(axe, axis=0))
    mm = unit(m - dm * np.sum(dm * m, 1)[:, None])
    w = np.cross(mm, dm)
    r = large * np.clip(np.minimum(0.45 + 1.4 * t, 1.0) * np.sqrt(np.clip(1 - (np.clip(t - 0.66, 0, 1) / 0.34) ** 2, 0, 1)), 0.03, None)
    for s, c in ((1, tint), (-1, envers if envers is not None else np.asarray(teinte(tint)) * 0.85)):
        rows = [axe + w * (r * q)[:, None] + mm * (s * epais * e * (1.1 - 0.7 * t))[:, None] for q, e in ((-1.0, 0.0), (-0.5, 0.8), (0.0, 0.45), (0.5, 0.8), (1.0, 0.0))]
        P = np.stack(rows, 1)
        N_ = unit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)))
        N_ = N_ * np.where(np.sum(N_ * mm[:, None] * s, -1, keepdims=True) < 0, -1, 1)
        uv = np.stack([np.repeat((t * long)[:, None], 5, 1), np.linspace(-1, 1, 5)[None] * large * np.ones((n, 1))], -1) / np.asarray(TILE[mat])
        cc = teinte(c) * (1 + (np.array((0.62, 1.05, 0.62, 1.05, 0.62)) - 1) * contraste)[None, :, None] * (0.76 + 0.32 * t)[:, None, None]
        q = np.cross(P[2, 1] - P[2, 0], P[3, 0] - P[2, 0])
        grid(b, mat, P, uv, np.clip(cc, 0, 1), N_, np.dot(q, N_[2, 0]) < 0)
    if rachis:
        k = max(2, int(round(n * 0.85)))
        tube(b, rachis[0], (axe + mm * (epais * 0.55 * (1.1 - 0.7 * t))[:, None])[:k], (rachis[2], rachis[2] * 0.9, rachis[2] * 0.4), 4, tint=rachis[1], caps=False)
    return b


def caisse_(b, at, long, haut, prof, rng, tint=MIEL, yaw=0.0, mat='chene', fer=None, couvercle=True):
    """Une caisse de planches, légère en triangles ; fer : (matière, teinte) de ses coins."""
    o = Bag()
    x, z = long / 2, prof / 2
    for n, u, half, off in ((Z, X, x, z), (-Z, -X, x, z), (X, -Z, z, x), (-X, Z, z, x)):
        for k in range(3):
            y = haut * (k + 0.5) / 3
            planche(o, mat, n * (off - 0.012) - u * half + Y * y, n * (off - 0.012) + u * half + Y * y, haut / 3 - 0.010, 0.02, n, tints(rng, tint, 0.09), 0.006, rng, n=1, caps=False)
        for s in (-1, 1):
            p = n * (off + 0.006) + u * s * (half - 0.040)
            planche(o, mat, p, p + Y * haut, 0.085, 0.022, n, tints(rng, np.asarray(teinte(tint)) * 0.86, 0.06), 0.006, rng, n=1)
            semis(o, 'forge', [p + Y * haut * q + n * 0.001 for q in (0.12, 0.30, 0.70, 0.88)], n, 0.010, FER)
            if fer:
                for y in (0.05, haut - 0.05):
                    planche(o, fer[0], p + Y * y + n * 0.010 - u * s * 0.03 - Y * 0.045, p + Y * y + n * 0.010 - u * s * 0.03 + Y * 0.045, 0.15, 0.010, n, fer[1], 0.003, rng, n=1)
    if couvercle:
        k = max(2, int(round(prof / 0.20)))
        for i in range(k):
            q = -z + prof * (i + 0.5) / k
            planche(o, mat, (-x - 0.010, haut + 0.024, q), (x + 0.010, haut + 0.024, q), prof / k - 0.008, 0.026, Y, tints(rng, tint, 0.09), 0.006, rng, n=1)
    return b.merge(o, at, yaw)


def cellules(graines, contour, serre=1.0):
    """Les plaques d'une écaille : à chaque graine, ce qui est plus près d'elle que des autres, dans le contour (polygones, dans le sens du contour)."""
    out = []
    for i, a in enumerate(graines):
        poly = [np.asarray(q, float) for q in contour]
        for j, z in enumerate(graines):
            if i == j or not poly:
                continue
            m, d = (np.asarray(a, float) + z) / 2, np.asarray(z, float) - a
            new = []
            for p, q in zip(poly, poly[1:] + poly[:1]):
                dp, dq = np.dot(p - m, d), np.dot(q - m, d)
                if dp <= 0:
                    new.append(p)
                if dp * dq < 0:
                    new.append(p + (q - p) * dp / (dp - dq))
            poly = new
        keep = [p for p, q in zip(poly, poly[-1:] + poly[:-1]) if np.linalg.norm(p - q) > 0.03 * serre]
        out.append(np.array(keep))
    return out


def carapace(b, at, normale, r, rng, haut=Y, tint=(0.50, 0.41, 0.27), sombre=(0.15, 0.13, 0.09), bord=0.66, mat='lisse', tour=20):
    """Une carapace de tortue tendue sur un bouclier : cinq plaques au milieu, quatre de chaque côté, de petites tout autour, chacune bombée et cernée d'un creux."""
    m = face(normale, haut)
    o = Bag()
    clair, sombre = teinte(tint), teinte(sombre)
    ex, ey = 0.92 * r, 1.0 * r
    dome = lambda P: 0.30 * r * np.clip(1 - (P[..., 0] / ex) ** 2 - (P[..., 1] / ey) ** 2, 0, 1) ** 0.72
    a = np.linspace(0, 2 * np.pi, tour + 1)
    q = np.array((0.0, 0.55, 0.88, 1.0))                                                       # le fond, qu'on voit dans les creux
    F = np.stack([np.sin(a)[:, None] * q * ex, np.cos(a)[:, None] * q * ey], -1)
    F = np.concatenate([F, (dome(F) - 0.012 * r)[..., None]], -1)
    grid(o, mat, F, F[..., :2] / 0.5, np.broadcast_to(sombre * 0.55, F.shape), unit(F * (1, 1, 0) * 1.4 + Z * r * 0.8), True)

    def plaque(poly, h, ton):
        c = poly.mean(0)
        P = np.stack([c + (poly - c) * k for k in (0.965, 0.80, 0.42, 0.0)], 1)
        P = np.concatenate([P, P[:1]])
        z = dome(P) + np.array((-0.010, 0.75, 1.0, 1.06)) * h
        P = np.concatenate([P, z[..., None]], -1)
        N_ = unit(np.cross(np.gradient(P, axis=0) + 1e-9, np.gradient(P, axis=1)))
        N_ = N_ * np.where(N_[..., 2:] < 0, -1, 1)
        N_[:, -1] = unit(N_[:, 2].mean(0))
        c_ = np.stack([sombre, clair * 0.92, clair * 1.18, clair * 0.62]) * ton
        w = np.cross(P[0, 2] - P[0, 1], P[1, 1] - P[0, 1])
        grid(o, mat, P, P[..., :2] / 0.5 + rng.random(2), np.clip(np.broadcast_to(c_[None], P.shape), 0, 1), N_, w[2] < 0)
    k = 0.80
    contour = [(np.sin(t) * ex * k, np.cos(t) * ey * k) for t in np.linspace(0, 2 * np.pi, 22, endpoint=False)]
    graines = [(0.0, y * r) for y in (0.62, 0.31, 0.0, -0.31, -0.62)] + [(s * x * r, y * r) for s in (-1, 1) for x, y in ((0.46, 0.47), (0.54, 0.155), (0.54, -0.155), (0.46, -0.47))]
    for i, poly in enumerate(cellules(np.array(graines), contour, r / 0.48)):
        plaque(poly, 0.050 * r * (1.25 if i < 5 else 1.0), rng.uniform(0.86, 1.10))
    n = tour
    for i in range(n):                                                                       # les petites plaques du bord
        t = (np.array((i, i + 1)) + (0.03, -0.03)) / n * 2 * np.pi
        quad = np.array([(np.sin(t[0]) * ex * 0.83, np.cos(t[0]) * ey * 0.83), (np.sin(t[1]) * ex * 0.83, np.cos(t[1]) * ey * 0.83), (np.sin(t[1]) * ex * 1.02, np.cos(t[1]) * ey * 1.02), (np.sin(t[0]) * ex * 1.02, np.cos(t[0]) * ey * 1.02)])
        c = quad.mean(0)
        z = lambda P, h: np.concatenate([P, (dome(P) + h * r)[..., None]], -1)
        out, top = z(quad, -0.010), z(c + (quad - c) * 0.66, 0.030)
        N0 = unit(np.append(c / (ex, ey), 0.9))
        v = np.vstack([out, top])
        f = [t_ for j in range(4) for t_ in ((j, (j + 1) % 4, 4 + (j + 1) % 4), (j, 4 + (j + 1) % 4, 4 + j))] + [(4, 5, 6), (4, 6, 7)]
        if np.cross(v[5] - v[4], v[6] - v[4])[2] < 0:
            f = [t_[::-1] for t_ in f]
        N_ = np.vstack([unit(np.concatenate([(quad - c) / r * 3, np.full((4, 1), 0.7)], 1)), np.broadcast_to(N0, (4, 3))])
        ton = rng.uniform(0.80, 1.05)
        o.add(mat, v, f, v[:, :2] / 0.5, np.clip(np.vstack([np.broadcast_to(sombre, (4, 3)), np.broadcast_to(clair * ton, (4, 3))]), 0, 1), N_)
    p = np.stack([np.sin(a) * ex, np.cos(a) * ey, 0 * a - 0.02 * r], 1)
    cord(o, p * (1.035, 1.035, 1), 0.062 * r, 5, bord)
    v = np.vstack([p[:-1] - Z * 0.01, [(0, 0, -0.03 * r)]])                                    # le dos, en planches
    f = [((i + 1) % tour, i, tour) for i in range(tour)]
    o.add('chene', v, f if np.cross(v[f[0][1]] - v[f[0][0]], v[f[0][2]] - v[f[0][0]])[2] < 0 else [t_[::-1] for t_ in f], v[:, :2] / 0.6, (0.40, 0.38, 0.36), np.broadcast_to(-Z, v.shape))
    return b.merge(o, at, matrix=m)


def balanes(b, points, normales, rng, r=0.05, tint=(0.80, 0.78, 0.72)):
    """Des balanes collées sur le bois, la bouche ouverte."""
    for p, n in zip(points, normales):
        k = r * rng.uniform(0.6, 1.25)
        tournage(b, 'os', [(k, -0.1 * k), (k * 0.86, 0.35 * k), (k * 0.52, 0.80 * k), (k * 0.36, 0.72 * k), (0, 0.45 * k)], p, unit(np.asarray(n, float) + rng.uniform(-0.2, 0.2, 3)), 7, tints(rng, tint, 0.08))
    return b


def vertebre(b, at, r, haut, trou, rng, ivoire, lames=((90, 1.0), (-90, 1.0), (180, 1.1)), epais=0.30):
    """Une grande vertèbre posée à plat, percée au milieu (trou) : le corps en bobine et ses lames, chacune (direction en degrés, longueur en rayons)."""
    at = np.asarray(at, float)
    prof = [(trou, 0.02), (0.90, 0.0), (1.0, 0.06), (0.97, 0.16), (0.80, 0.34), (0.78, 0.56), (0.95, 0.80), (1.0, 0.92), (0.92, 1.0), (0.62, 0.96), (trou, 0.90)]
    tournage(b, 'os', [((x * r if x != trou else trou), y * haut) for x, y in prof], at, Y, 18, tints(rng, ivoire, 0.05))
    for q, l_ in lames:
        d = np.array((math.sin(math.radians(q)), 0, math.cos(math.radians(q))))
        o = at + Y * haut * 0.52
        tube(b, 'os', spline([o + d * r * 0.60, o + d * r * (0.95 + 0.35 * l_) + Y * haut * 0.06, o + d * r * (0.95 + 0.75 * l_) + Y * haut * 0.14, o + d * r * (0.95 + 1.0 * l_) + Y * haut * 0.20], 9),
             np.array((0.34, 0.24, 0.26, 0.40, 0.44, 0.30)) * haut, 8, tint=tints(rng, ivoire, 0.05), rng=rng, flat=epais, up=np.broadcast_to(np.cross(Y, d), (9, 3)))
    return b


def robe(q):                                                                             # ardoise dessus et au bord, le ventre des nageoires blanc et taché
    z, y = np.abs(q[:, 2]), q[:, 1]
    fond = 1 - np.clip(np.hypot((z - 0.040) / 0.034, (y - 0.1005) / 0.0125 - (z - 0.040) * 9) - 0.45, 0, 1) / 0.75
    tache = np.sin(z * 310 + y * 190) * np.sin(y * 420 - z * 130) + 0.5 * np.sin(z * 700 + 1)
    k = np.clip(fond * 1.25 - 0.45 * np.clip(tache, 0, 1), 0, 1)[:, None]
    return np.asarray((0.30, 0.37, 0.42)) * (1 - k) + np.asarray((0.80, 0.80, 0.77)) * k
