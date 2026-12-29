"""L'atelier des armures proposées (67 à 72) : des plaques, des rangs de lamelles, des sangles, des fourrures et des
casques posés sur le corps d'essai (corps.py). Repères du jeu : torse, taille et casque dans celui du modèle debout ;
épaule et canon depuis l'épaule droite ; cuisse depuis la hanche droite ; jambière, botte et pied depuis le genou droit.
Les membres gauches sont le miroir des droits."""
from scipy.ndimage import gaussian_filter1d

from corps import *  # noqa: F401,F403
from mathutils.bvhtree import BVHTree  # noqa: E402
import poils as H  # noqa: E402

CORPS = os.environ.get('CORPS', '/tmp/w/corps/surfaces.pkl')


class Buste:
    """La surface du corps vêtu, sans ses plis, autour de l'axe du corps : at(hauteur, angle, écart) ; angle 0 devant,
    + vers sa droite (+x). Sous l'aisselle seulement : l'épaule est aux épaulières."""

    def __init__(self, m, ys=(0.56, 1.52), n=72, doux=(2.2, 2.4)):
        self.ys = np.arange(ys[0], ys[1] + 1e-6, 0.012)
        self.a = np.linspace(-math.pi, math.pi, n, endpoint=False)
        R = np.array([[self._far(m, y, a) for a in self.a] for y in self.ys])
        side = np.abs(np.abs(self.a) - math.pi / 2) < 0.75
        for i, y in enumerate(self.ys):                                          # le moignon de l'épaule n'en est pas
            if y > 1.24:
                R[i, side] = np.minimum(R[i, side], 0.212 - 0.35 * max(y - 1.36, 0) + 0.02 * np.abs(np.abs(self.a[side]) - math.pi / 2))
        up = np.max([np.roll(R, k, 1) for k in (-1, 0, 1)], 0)                    # par-dessus les plis
        self.R = gaussian_filter1d(gaussian_filter1d(up, doux[1], axis=1, mode='wrap'), doux[0], axis=0, mode='nearest')

    @staticmethod
    def _far(m, y, a):
        p = m.env.around(y, a)
        return 0.11 if p is None else math.hypot(p[0], p[2])

    def r(self, y, a):
        y, a = np.broadcast_arrays(np.asarray(y, float), np.asarray(a, float))
        i = np.clip((y - self.ys[0]) / (self.ys[1] - self.ys[0]), 0, len(self.ys) - 1.001)
        j = ((a + math.pi) / math.tau * len(self.a)) % len(self.a)
        i0, j0 = np.floor(i).astype(int), np.floor(j).astype(int)
        f, g = i - i0, j - j0
        j1 = (j0 + 1) % len(self.a)
        j0 = j0 % len(self.a)
        return (self.R[i0, j0] * (1 - g) + self.R[i0, j1] * g) * (1 - f) + (self.R[i0 + 1, j0] * (1 - g) + self.R[i0 + 1, j1] * g) * f

    def at(self, y, a, off=0.0):
        r = self.r(y, a) + off
        y, a, r = np.broadcast_arrays(np.asarray(y, float), np.asarray(a, float), r)
        return np.stack([np.sin(a) * r, y, -np.cos(a) * r], -1)


class Gilet:
    """Un vêtement sans manches taillé sur le corps : deux moitiés, devant et derrière, qui se rejoignent aux flancs et sur les
    épaules, échancrées aux bras et au cou ; aise : du jeu en plus sous le bras. Grilles du haut vers le bas, l'angle croissant (matière droite). Lignes fermées :
    encolure, emmanchures (droite, gauche), ourlet."""
    U = np.array([-1, -0.86, -0.72, -0.58, -0.45, -0.30, -0.15, 0, 0.15, 0.30, 0.45, 0.58, 0.72, 0.86, 1])
    COL = slice(4, 11)                                                          # les colonnes de l'encolure

    def __init__(self, m, b, off=0.008, bas=0.93, aisselle=1.225, large=(0.158, 0.140, 0.143, 0.168), col=(1.428, 1.462), cou=0.076, hauts=7, rangs=6, aise=0.0):
        self.m, self.off = m, off
        ys = np.linspace(aisselle, bas, rangs)
        self.demi = []
        for side, mid in ((-1, 0.0), (1, math.pi)):
            w = np.linspace(1, 1 / hauts * 0.75, hauts)
            wide = pchip([0, 0.33, 0.66, 1], large, w)
            flip = -side                                                          # derrière, l'angle croît vers la gauche
            up = np.array([[self._chemin(flip * u * x, side, q, col[0 if side < 0 else 1], cou, aisselle) for u in self.U] for q, x in zip(w, wide)])
            low = np.array([[b.at(y, mid + np.sign(u) * abs(u) ** (1 + 0.6 * lisse(y, aisselle - 0.20, aisselle)) * math.pi / 2, off) for u in self.U] for y in ys])
            for _ in range(2):                                                    # par-dessus les plis de l'étoffe
                q = up.copy()
                q[1:-1, 1:-1] = 0.4 * up[1:-1, 1:-1] + 0.15 * (up[:-2, 1:-1] + up[2:, 1:-1] + up[1:-1, :-2] + up[1:-1, 2:])
                gap = np.maximum(off * 0.75 - m.env.value(q.reshape(-1, 3).astype(F)).reshape(q.shape[:2]), 0)
                up = q + m.env.normal(q.reshape(-1, 3).astype(F), 0.02).reshape(q.shape) * gap[..., None]
            G = np.concatenate([up, low])
            if aise:                                                              # du jeu sous le bras, où l'étoffe de dessous bouge avec lui
                out = G * [1, 0, 1]
                k = np.abs(self.U[None]) ** 3 * np.exp(-((G[..., 1] - aisselle) / 0.085) ** 2)
                G = G + L.unit(out + 1e-9) * (k * aise)[..., None]
            self.demi.append(G)
        a, d = self.demi
        self.hauts = hauts
        for i in range(hauts):                                                     # les deux moitiés se touchent sur l'épaule
            if i == 0:
                for u in range(15):
                    if not 4 < u < 10:
                        a[0, u] = d[0, 14 - u] = (a[0, u] + d[0, 14 - u]) / 2
        k = hauts + 1
        self.encolure = np.concatenate([a[0, self.COL], d[0, self.COL][1:-1]])
        self.emmanchures = [np.concatenate([a[:k, -1], d[:k - 1, 0][::-1][:-1]]), np.concatenate([a[:k, 0], d[:k - 1, -1][::-1][:-1]])]
        self.ourlet = np.concatenate([a[-1, :-1], d[-1, :-1]])

    def _chemin(self, x, side, w, col, cou, base):
        """Dans le plan x : de la poitrine (0) à l'arête de l'épaule ou à l'encolure (1), à l'écart voulu de l'étoffe."""
        key = (round(x, 4), side)
        store = self.__dict__.setdefault('_vus', {})
        if key not in store:
            c = np.array([x, base, 0.0])
            pts = []
            for q in np.linspace(-0.05, math.pi / 2, 30):
                d = np.array([0, math.sin(q), side * math.cos(q)])
                p = self.m.env.cast(c + d * 0.42, -d, 0.42)
                if p is not None:
                    pts.append(p)
            P_ = np.array(pts)
            if abs(x) < cou + 1e-4:
                top = col + (P_[-1, 1] * 0 + 1.480 - col) * (abs(x) / cou) ** 2.4
                P_ = P_[P_[:, 1] < top]
            P_ = P_[P_[:, 1] > base + 0.004]
            P_ = P_ + self.m.env.normal(P_.astype(F), 0.022) * self.off
            store[key] = (L.arc_length(P_), P_)
        s, P_ = store[key]
        return np.array([np.interp(w * s[-1], s, P_[:, k]) for k in range(3)])

    def etoffe(self, bag, mat):
        """Pose les deux moitiés dans le sac. S : la distance sous l'épaule ; V : l'angle x 0.18 m (voir autour)."""
        for G in self.demi:
            S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=2).mean(1))])
            bag.grid(mat, G, S, L.arc_length(G[-3]))
        bag.droit = getattr(bag, 'droit', set()) | {mat}

    def lisere(self, bag, mat, r=0.0045, col=True, bas=True, sides=5):
        """Un passepoil sur ses bords."""
        for line in ([self.encolure] if col else []) + self.emmanchures + ([self.ourlet] if bas else []):
            K.closed_tube(bag, mat, smoothed(line, 2), r, sides, None)


def autour(t, rayon=0.180, haut=1.255):
    """Des coordonnées de peinture sans couture pour un gilet, d'après la place : (S : la profondeur sous 1,5 m ; V : la distance
    au milieu, devant et derrière)."""
    x, y, z = t.P[:, 0], t.P[:, 1], t.P[:, 2]
    a = np.arctan2(x, np.abs(z) + 1e-6)
    w = L.step(haut - 0.10, haut + 0.02, y)
    return 1.5 - y, (a * rayon) * (1 - w) + x * 1.12 * w


def collerette(bag, mat, ring, haut=0.045, evase=0.010, epais=0.010, pied=0.022, axe=(0, 0.012)):
    """Un col debout sur l'encolure : dehors, dessus arrondi, dedans. ring : la ligne fermée d'où il monte ; pied : de combien il
    déborde sur l'épaule. Rend sa ligne du haut."""
    q = smoothed(ring, 2)
    o = L.unit((q - [axe[0], 0, axe[1]]) * [1, 0, 1])
    rows = [q + o * pied - Y * (0.010 + 0.20 * pied), q + o * (pied * 0.75) - Y * 0.001, q + o * (0.35 * evase + 0.006) + Y * haut * 0.36, q + o * evase + Y * haut * 0.92, q + o * (evase - epais * 0.35) + Y * haut * 1.06, q + o * (evase - epais * 0.75) + Y * haut * 1.02, q + o * (evase * 0.4 - epais) + Y * haut * 0.45, q - o * epais - Y * 0.004]
    G = np.array(rows)
    S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=2).mean(1))])
    bag.grid(mat, G, S, L.arc_length(np.vstack([q, q[:1]])), closed=True)
    return rows[4]


def pelerine(m, rayons, leve, n=40, doux=1.5, forme=None):
    """Une nappe posée sur les épaules, autour du cou : P, N (rang, colonne, 3), du cou vers le bras. leve : hauteur (nombre ou par rang) ;
    forme(angle) : ce qui raccourcit ses rangs, sauf le premier (0 devant)."""
    q = np.arange(n) / n * math.tau
    k = np.ones(n) if forme is None else np.array([forme(a) for a in q])
    P_ = np.array([[dessus(m, a, rayons[0] + (r - rayons[0]) * f) for a, f in zip(q, k)] for r in rayons])
    P_ = gaussian_filter1d(P_, doux, axis=1, mode='wrap')
    lift = np.broadcast_to(np.asarray(leve, float).reshape(-1, 1), P_.shape[:2])
    du, dv = np.gradient(P_, axis=0), (np.roll(P_, -1, 1) - np.roll(P_, 1, 1)) / 2
    N_ = L.unit(np.cross(du, dv))
    N_ = N_ * np.where(N_[..., 1:2] < 0, -1, 1)
    N_ = L.unit(N_ + Y * 0.15)
    return P_ + N_ * lift[..., None], N_


def moignon(m, haut=0.42):
    """Ce qui habille l'épaule droite, buste et manche, dans son repère : loin(origine, sens) pour W.spaulder(fit=…)."""
    G = np.asarray(m.manche, float)
    n, k = G.shape[:2]
    faces = [(i * k + a, i * k + (a + 1) % k, (i + 1) * k + (a + 1) % k, (i + 1) * k + a) for i in range(n - 1) for a in range(k)]
    tree = BVHTree.FromPolygons(G.reshape(-1, 3).tolist(), faces)
    S = np.array(A.SHOULDER, float)

    def far(o, d, reach=0.24):
        o, d = np.asarray(o, float), np.asarray(d, float)
        _, _, _, s = tree.ray_cast((o + d * reach).tolist(), (-d).tolist(), reach)
        best = np.nan if s is None else reach - s
        p = m.env.cast(o + S + d * reach, -d, reach)
        if p is not None:
            best = np.nanmax([best, float((p - S - o) @ d)])
        return best
    return far


class Epaule:
    """La surface lisse d'une épaulière, posée sur ce qui habille l'épaule droite, dans son repère : at(q, p, écart) ; q : 0 dessus,
    pi/2 dehors, puis le long du bras ; p : - devant, + derrière."""

    def __init__(self, m, room=0.010, center=(-0.030, -0.036, 0.0), radii=(0.092, 0.086, 0.090), turn=(-0.35, 2.1), half=1.35):
        self.C, self.R, self.room = np.asarray(center, float), np.asarray(radii, float), room
        fit = moignon(m)
        qs, ps = np.meshgrid(np.linspace(*turn, 17), np.linspace(-half, half, 13), indexing='ij')
        raw = np.array([fit(*self._rayon(q, p)) for q, p in zip(qs.ravel(), ps.ravel())])
        ok = np.isfinite(raw)
        M_, w = self._termes(qs.ravel()[ok], ps.ravel()[ok]), np.ones(ok.sum())
        for _ in range(12):                                                        # lisse, par-dessus presque tous les plis
            self.c = np.linalg.lstsq(M_ * w[:, None], raw[ok] * w, rcond=None)[0]
            w = np.where(raw[ok] > M_ @ self.c, 6.0, 1.0)

    @staticmethod
    def _termes(q, p):
        return np.stack([np.ones_like(q), q, q * q, q ** 3, np.abs(p) ** 2, p, p * p * p, q * p * p, q * p, p ** 4], -1)

    def _rayon(self, q, p):
        d = self.R * np.array([math.sin(min(q, 1.5)) * math.cos(p), math.cos(min(q, 1.5)) * math.cos(p), math.sin(p)])
        return self.C + np.array([-0.10, -1.0, 0]) * max(q - 1.5, 0) * self.R[1], L.unit(d)

    def at(self, q, p, off=0.0):
        o, d = self._rayon(q, p)
        return o + d * (float(self._termes(np.float64(q), np.float64(p)) @ self.c) + self.room + off)

    def nappe(self, q0, q1, rows, half, cols, off=0.0):
        """Une grille et ses normales ; half, off : nombres, ou fonctions de la part du haut vers le bas (0 à 1)."""
        val = lambda f, t: float(f(t)) if callable(f) else float(f)
        G = np.array([[self.at(q0 + (q1 - q0) * t, val(half, t) * u, val(off, t)) for u in np.linspace(-1, 1, cols)] for t in np.linspace(0, 1, rows)])
        N_ = L.unit(G - self.C - np.array([0, 1.0, 0]) * np.minimum(G[..., 1:2] - self.C[1], 0))
        return G, N_

    def lames(self, bag, mat, bords, half=1.24, cols=9, rim=None, evase=0.007, recouvre=0.12, epais=0.0032, r=0.0030, pas=0.0016, arrondi=0.10, arete=0.0):
        """Des lames qui se recouvrent du cou vers le bras ; bords : leurs angles q ; rim : le liseré du bas de chacune."""
        n = len(bords) - 1
        for j in range(n):
            a, b_ = bords[j] - (0 if j == 0 else recouvre), bords[j + 1]
            o, w = pas * (n - j), half * (1.0 - arrondi * abs(j - 1.0))
            G = np.array([[self.at(q, p * w, k + arete * math.exp(-(p / 0.10) ** 2)) for p in np.linspace(-1, 1, cols)] for q, k in ((a, o), ((a + b_) / 2, o + 0.0025), (b_ - 0.06, o + 0.0035), (b_, o + evase))])
            coque(bag, mat, G, thick=epais, dedans=self.C + np.array([0, -0.03, 0]))
            if rim:
                L.tube(bag, rim, G[-1], r, 5) if j < n - 1 else K.closed_tube(bag, rim, np.concatenate([G[0], G[1:-1, -1], G[-1][::-1], G[1:-1, 0][::-1]]), r, 5, None)


def cuirasse(g, side, rangs=slice(1, None), cols=slice(None), bombe=0.018, arete=0.006, ecart=0.004, doux=5, haut=1.215, creux=0.0):
    """La plaque de devant (0) ou du dos (1) d'une cuirasse, tirée d'un gilet : lissée, bombée autour de la hauteur haut, à arête au
    milieu (ou creusée d'une gouttière). Rend sa grille, du haut vers le bas."""
    G, u = g.demi[side][rangs].copy(), g.U
    for _ in range(doux):
        G[1:-1, 1:-1] = 0.4 * G[1:-1, 1:-1] + 0.15 * (G[:-2, 1:-1] + G[2:, 1:-1] + G[1:-1, :-2] + G[1:-1, 2:])
    N_ = L.unit(np.cross(np.gradient(G, axis=0), np.gradient(G, axis=1)))
    N_ = N_ * np.where((N_ * (G * [1, 0, 1])).sum(-1, keepdims=True).mean() < 0, -1, 1)
    y = G[..., 1]
    prof = np.where(y > haut, np.exp(-((y - haut) / 0.13) ** 2), np.exp(-((y - haut) / 0.20) ** 2))
    ridge = np.exp(-(u / 0.09) ** 2)[None]
    off = ecart + (bombe * (1 - u ** 2)[None] ** 0.8 + arete * ridge - creux * ridge) * prof
    return (G + N_ * off[..., None])[:, cols]


def tassette(b, y0, y1, a0, a1, ecart=0.022, evase=0.020, rows=5, cols=7, arete=0.005, bas=0.0):
    """La grille d'une plaque de cuisse, dans le repère de la hanche droite, posée devant la jupe (b : le buste vêtu)."""
    u = np.linspace(-1, 1, cols)
    G = np.array([[b.at(y - bas * (1 - abs(x) ** 1.7) * t, (a0 + a1) / 2 + (a1 - a0) / 2 * x * (1 - 0.10 * t), ecart + evase * t + arete * math.exp(-(x / 0.12) ** 2)) for x in u] for t, y in zip(np.linspace(0, 1, rows), np.linspace(y0, y1, rows))])
    return G - np.array(A.HIP, float)


def disque(bag, mat, at, normal, up, r, bombe=0.008, epais=0.004, sides=24, rim=None, rr=0.0034):
    """Un disque bombé ; peint avec plan()."""
    prof = [(r * 0.02, bombe), (r * 0.50, bombe * 0.80), (r * 0.86, bombe * 0.30), (r, 0.0), (r, -epais), (r * 0.86, -epais)]
    P_ = O.lathe(bag, mat, at, normal, prof, sides, up)
    if rim:
        K.closed_tube(bag, rim, P_[3], rr, 6, L.unit(np.asarray(normal, float)))


def plan(at, normal, up=Y):
    """Les coordonnées à plat (x vers la droite de qui regarde, y vers le haut) d'une plaque tournée vers normal."""
    n_ = L.unit(np.asarray(normal, float))
    y_ = L.unit(np.asarray(up, float) - n_ * (np.asarray(up, float) @ n_))
    x_ = np.cross(y_, n_)
    return lambda P_: ((P_ - np.asarray(at, F)) @ x_.astype(F), (P_ - np.asarray(at, F)) @ y_.astype(F))


def cubitiere(bag, mat, m, rim, y=-0.262, q0=2.35, haut=0.052, demi=1.15, ecart=0.008, bombe=0.024, rows=7, cols=9, arete=0.004):
    """Une coupe d'acier sur le coude, pointue au milieu (m.bras : la surface de la manche)."""
    G = np.array([[m.bras(y + s * haut * (1 - 0.18 * u * u), q0 + demi * u * math.sqrt(1 - 0.62 * s * s), ecart + bombe * math.exp(-1.5 * (s * s + 0.8 * u * u)) + arete * math.exp(-(u / 0.16) ** 2) * (1 - s * s)) for u in np.linspace(-1, 1, cols)] for s in np.linspace(1, -1, rows)])
    coque(bag, mat, G, thick=0.0034, rim=rim, r=0.0030, dedans=(0.0, y, 0.0))
    return G


def lame_de(bag, mat, G, r0, r1, off=0.002, lift=0.006, rows=4, cols=None, rim=None, r=0.0036, thick=0.0034, dedans=(0, 1.15, 0.0), c0=0.0, c1=None):
    """Une lame taillée dans la surface d'une cuirasse (grille G) : du rang r0(u) au rang r1(u), u de -1 à 1 ; lift : ce dont son bas
    s'écarte ; rim : le liseré du bas. Rend sa grille."""
    c1 = G.shape[1] - 1 if c1 is None else c1
    cols = cols or G.shape[1]
    f = lambda q, u: float(q(u)) if callable(q) else float(q)
    A_ = np.array([[sur_nappe(G, f(r0, u) + (f(r1, u) - f(r0, u)) * t, c0 + (c1 - c0) * (u + 1) / 2, off + lift * t ** 1.5) for u in np.linspace(-1, 1, cols)] for t in np.linspace(0, 1, rows)])
    coque(bag, mat, A_, thick=thick, dedans=dedans)
    if rim:
        L.tube(bag, rim, A_[-1], r, 5)
    return A_


def ecaille_dure(bag, mat, at, q, p, dq, dp, off0=0.003, off1=0.012, arete=0.004, dedans=None, thick=0.0030, bout=0.05):
    """Une écaille épaisse et pointue, à arête, posée sur at(q, p, écart) : de q (racine) à q + dq (pointe), large de 2 dp."""
    G = np.array([[at(q + dq * t, p + dp * u * w, off0 + (off1 - off0) * t + arete * (u == 0) * (1 - 0.5 * t)) for u in (-1, 0, 1)] for t, w in ((0.0, 0.92), (0.55, 1.0), (0.82, 0.66), (1.0, bout))])
    coque(bag, mat, G, thick=thick, dedans=dedans)


def merlons(bag, mat, ring, n, wide, high, thick, evase=0.0, axe=(0, 0.012)):
    """Des créneaux posés sur une ligne fermée (le haut d'un col, d'une couronne)."""
    P_ = np.vstack([ring, ring[:1]])
    s = L.arc_length(P_)
    at = lambda q: np.array([np.interp(q % s[-1], s, P_[:, k]) for k in range(3)])
    for j in range(n):
        q = (j + 0.5) * s[-1] / n
        a, c, b_ = at(q - wide / 2), at(q), at(q + wide / 2)
        o = L.unit((c - [axe[0], 0, axe[1]]) * [1, 0, 1])
        G = np.array([[a - Y * 0.004, c - Y * 0.004, b_ - Y * 0.004], [a + Y * high + o * evase, c + Y * high + o * evase, b_ + Y * high + o * evase]])
        coque(bag, mat, G + o * thick / 2, thick=thick, dedans=(axe[0], float(c[1]), axe[1]))


def museau(bag, mat, hd, stations, cols=9, thick=0.0040, plat=2.6):
    """Le nez d'une bête au front d'un casque : stations (avant, demi-largeur, dessus, bord du bas) en mm, du crâne au bout. Rend sa grille."""
    a = np.linspace(-1, 1, cols)
    G = []
    for f, w, top, low in stations:
        x = np.sign(a) * w * np.clip(1.32 * np.abs(a), 0, 1) ** 0.9
        y = np.where(np.abs(a) < 0.72, top - (top - low) * 0.42 * (np.abs(a) / 0.72) ** plat, low + (top - low) * 0.58 * np.clip((1 - np.abs(a)) / 0.28, 0, 1))
        G.append(hd.pts(np.stack([x, y, np.full(cols, float(f)) - 3.0 * np.abs(a) ** 2], 1)))
    G = np.array(G)
    coque(bag, mat, G, thick=thick, dedans=hd.at(0, stations[0][3] - 30, stations[0][0]))
    return G


def lunettes(e, m, mat, bord_, bas=-23.0):
    """Le masque à lunettes d'un heaume : deux anneaux autour des yeux, de gros sourcils et un nasal."""
    bag = L.Kitbag()
    fond = lambda x: 113.0 - 25.0 * (np.abs(x) / 62.0) ** 2.2
    q = np.arange(18) / 18 * math.tau
    for s in (-1, 1):
        cx = s * 33.0
        rows = []
        for rx, ry, df in ((17.0, 12.0, -5.0), (17.5, 12.5, 1.0), (22.5, 17.0, 5.0), (29.0, 23.0, 2.5), (30.0, 24.0, -3.5)):
            x = cx + np.cos(q) * rx
            y = np.sin(q) * np.where(np.sin(q) > 0, ry + (13.0 if rx > 25 else 3.0 if rx > 20 else 0.0), ry)
            x = np.where(x * s < 3.0, 3.0 * s, x)
            rows.append(m.hd.pts(np.stack([x, y, fond(x) + df], 1)))
        bag.grid(mat, np.array(rows)[::-1] if s > 0 else np.array(rows), np.linspace(0, 0.020, 5), np.linspace(0, 0.16, 19), closed=True)
        x = np.linspace(4.0, 62.0, 8)                                               # le sourcil
        line = m.hd.pts(np.stack([s * x, 27.0 - 9.0 * ((x - 24) / 38.0) ** 2, fond(x) + 5.5], 1))
        J.section(bag, bord_, line, np.interp(x, [4, 20, 62], [0.0055, 0.0062, 0.0030]), np.interp(x, [4, 20, 62], [0.0050, 0.0058, 0.0028]), Y, 7)
    G = np.array([[m.hd.at(u * w, y, f - 0.050 * (u * w) ** 2) for u in (-1, -0.5, 0, 0.5, 1)] for y, w, f in ((20, 8.0, 118), (6, 7.0, 122), (-14, 8.0, 131), (-34, 10.5, 131), (-44, 7.0, 128))])
    coque(bag, mat, G, thick=0.0040, dedans=m.hd.at(0, 0, 0))
    e.add('casque', bag, 'lunettes', 50)


def panache(bag, mat, foot, way, side, long, wide, bend=0.03, n=9, fall=(0, -0.45, 1.0)):
    """Une plume d'autruche : une hampe qui retombe (bend, vers fall) et des barbes en touffe tout autour ; side : son travers."""
    w = L.unit(np.asarray(way, float))
    s_ = np.asarray(side, float)
    s_ = L.unit(s_ - w * (s_ @ w))
    n_ = np.cross(w, s_)
    spine = lambda u: np.asarray(foot, float) + w * (u * long * (1 - 0.18 * u ** 3)) + L.unit(np.asarray(fall, float)) * (bend * u ** 2.4)
    half = lambda u: wide / 2 * float(np.interp(u, [0, 0.10, 0.40, 0.80, 1.0], [0.30, 0.62, 1.0, 0.92, 0.55]))
    vs, uv, faces = [], [], []
    for k in range(3):
        for sign in (-1, 1):
            a = k * math.pi / 3
            d = (s_ * math.cos(a) + n_ * math.sin(a)) * sign
            for j in range(n):
                u0, u1 = 0.05 + 0.90 * j / n, 0.05 + 0.90 * (j + 1.35) / n
                p0, p1, r = spine(u0), spine(min(u1, 1.0)), half(u0 + 0.05)
                tip = spine(min(u1 + 0.05, 1.04)) + d * r + (p1 - p0) * 0.15 - Y * r * 0.10
                mid = (p0 + p1) / 2 + d * r * 0.62 - w * 0.10 * (u1 - u0) * long
                i = len(vs)
                vs += [p0, mid, tip, p1]
                uv += [(u0 * long, 0.0), (u0 * long, r * 0.62), (u1 * long, r), (u1 * long, 0.0)]
                faces += [(i, i + 1, i + 2), (i, i + 2, i + 3)]
    vs, uv = np.array(vs), np.array(uv)
    faces = faces + [tuple(x + len(vs) for x in f[::-1]) for f in faces]
    vs, uv = np.concatenate([vs, vs]), np.concatenate([uv, uv])
    bag.add(mat, vs, faces, [uv[i] for f in faces for i in f])
    bag.droit = getattr(bag, 'droit', set()) | {mat}


def poisson(bag, mat, at, normal, along, long, high, epais=0.012):
    """Un poisson de métal couché sur une boucle : le corps bombé, la queue fendue."""
    n_, d = L.unit(np.asarray(normal, float)), L.unit(np.asarray(along, float))
    up = np.cross(n_, d)
    u = np.array([0.0, 0.06, 0.20, 0.42, 0.62, 0.74, 0.86, 1.0])
    half = np.array([0.02, 0.42, 0.86, 1.0, 0.62, 0.26, 0.62, 1.0]) * high / 2
    fat = np.array([0.10, 0.60, 1.0, 1.0, 0.70, 0.40, 0.25, 0.12]) * epais
    c = np.asarray(at, float)[None] + d * ((u - 0.5) * long)[:, None]
    J.section(bag, mat, c, half, fat, n_, 10, power=1.7)
    K.dome(bag, mat, c[1] + d * 0.008 + n_ * fat[2] * 0.85 + up * 0.004, n_, 0.0036, 0.8, 7, 2)


def poser(env, line, off, times=4):
    """Ramène une ligne à l'écart voulu de ce qui est porté."""
    line = np.asarray(line, float).copy()
    for _ in range(times):
        q = line.astype(F)
        line += env.normal(q, 0.02) * (off - env.value(q))[:, None]
    return line


def dent(bag, mat, at, way, long, r, bend=0.0, vers=Z, sides=7):
    """Une dent de cachalot : un cône courbé, la racine creuse. way : où va la pointe."""
    w = L.unit(np.asarray(way, float))
    u = np.array([0.0, 0.10, 0.35, 0.65, 0.88, 1.0])
    line = np.asarray(at, float) + w * (u * long)[:, None] + np.asarray(vers, float) * (bend * u ** 2)[:, None]
    J.section(bag, mat, line, r * np.array([0.78, 1.0, 0.94, 0.66, 0.34, 0.05]), r * np.array([0.72, 0.90, 0.86, 0.62, 0.32, 0.05]), L.unit(np.asarray(vers, float) + 1e-6), sides)


def nageoire(bag, epine, voile, pied, sens, longs, r=0.0034, epais=0.0022, creux=0.22, penche=None):
    """Une nageoire : des épines plantées sur la ligne pied, dans la direction sens (une par épine), et la membrane entre elles,
    échancrée au bord. longs : leurs longueurs."""
    pied, sens = np.asarray(pied, float), L.unit(np.asarray(sens, float))
    longs = np.asarray(longs, float)
    n = len(pied)
    q = np.linspace(0, n - 1, 2 * n - 1)
    lire = lambda a: np.stack([np.interp(q, np.arange(n), a[:, k]) for k in range(3)], 1)
    F_, D_ = lire(pied), L.unit(lire(sens))
    ln = np.interp(q, np.arange(n), longs) * np.where(np.arange(len(q)) % 2, 1 - creux, 0.94)
    G = np.array([F_ + D_ * (ln * t)[:, None] for t in (0.0, 0.5, 1.0)])
    side = L.unit(np.cross(np.gradient(F_, axis=0), D_))
    rows = np.concatenate([G + side * epais / 2, G[::-1] - side * epais / 2])
    S = np.array([0, 0.5, 1.0, 1.0, 0.5, 0.0]) * float(longs.mean())
    bag.grid(voile, np.concatenate([rows, rows[:1]]), np.append(S, 0.0), L.arc_length(F_))
    for p, d, l in zip(pied, sens, longs):
        L.tube(bag, epine, [p - d * 0.004, p + d * l * 0.5, p + d * l * 1.02], [r, r * 0.8, r * 0.22], 5)


def coquille(bag, mat, at, r=1.0, cotes=9, ouvert=1.12, relief=0.007, bombe=0.012, epais=0.0045, rows=6, dedans=None):
    """Une valve de coquille Saint-Jacques posée sur une surface : at(rayon de 0 à 1, angle, écart) ; cotes : le nombre de ses côtes."""
    m = 2 * cotes + 1
    a = np.linspace(-ouvert, ouvert, m)
    G = []
    for k in np.linspace(0.08, 1.0, rows):
        G.append([at(k * (1 - 0.10 * (x / ouvert) ** 2) * (1 + 0.035 * (1 if j % 2 else -1) * k ** 3), x, bombe * math.sin(math.pi * min(k, 1) ** 0.75) + relief * (1 if j % 2 else -0.4) * k) for j, x in enumerate(a)])
    return coque(bag, mat, np.array(G), thick=epais, dedans=dedans)


# --- Fourrures ----------------------------------------------------------------------------------

LOUP = ((50, 44, 39), (110, 98, 86), (172, 158, 138))
LAITON_MAT = ((92, 65, 32), (186, 147, 84))                                # le laiton d'une armure qui a servi
GIVRE = ((70, 62, 54), (130, 118, 104), (184, 172, 154))


def _duvet(e, base, meche, tons, seed, res=2.0):
    mid, tip = (np.clip(np.asarray(c, F) * 1.15, 0, 240) for c in tons[1:3])
    e.recipes[base] = lambda t: (L.mix(mid, tip, np.clip(0.45 + 0.7 * Mt.noise(t, 220, 3, seed), 0, 1)), np.zeros(len(t), F))
    e.fine[base] = 0.5
    e.swatches.setdefault(meche, H.lock_swatch(np.asarray(tons[0]) * 1.10, tons[1], tons[2], seed, res=res, strands=20, gloss=0.06, edge=0.14, contrast=0.26))


def fourrure(e, piece, nom, line, r=0.016, tons=LOUP, way=(0, -1.0, 0), closed=False, rows=(-0.4, 0.5, 1.4, 2.2), back=1, teeth=0.0135, long=1.9, out=0.36, sides=6, seed=1, front=None, ton='loup'):
    """Une bordure de fourrure : un boudin et des rangs de poils serrés (poils.pelage). ton : ce que partagent les fourrures d'une couleur."""
    line = np.asarray(line, float)
    W_ = np.broadcast_to(np.asarray(way, float), line.shape).copy()
    N_ = None if front is None else np.broadcast_to(np.asarray(front, float), line.shape)
    if closed:
        line, W_ = np.vstack([line, line[:1]]), np.vstack([W_, W_[:1]])
        N_ = None if N_ is None else np.vstack([N_, N_[:1]])
    s = L.arc_length(line)
    q = np.linspace(0, s[-1], max(int(s[-1] / max(r * 1.6, 0.018)), 6))
    even = lambda a: np.stack([np.interp(q, s, a[:, k]) for k in range(3)], 1)
    P_, W_, N_ = even(line), even(W_), None if N_ is None else even(N_)
    R = r * (1 + 0.16 * np.random.default_rng(seed).uniform(-1, 1, len(q)))
    if closed:
        R[-1] = R[0]
    bag = L.Kitbag()
    if closed:
        K.closed_tube(bag, 'duvet_' + ton, P_[:-1], R[:-1] * 0.92, sides, tuple(-W_.mean(0)))
    else:
        L.tube(bag, 'duvet_' + ton, P_, R * 0.92, sides)
    e.add(piece, bag, 'boudin_' + nom, 80)
    e.put(piece, H.pelage('pelage_' + nom, 'meche_' + ton, P_, R, W_, rows, teeth, long, out, back, closed, seed=seed, front=N_))
    _duvet(e, 'duvet_' + ton, 'meche_' + ton, tons, 1)


def toison(e, piece, nom, P_, N_, rows, long=0.046, teeth=0.0165, lift=0.003, out=0.30, closed=True, tons=LOUP, seed=1, stray=0.35, ton='loup', dessous=True):
    """Une fourrure couchée sur une nappe (rang, colonne, 3) ; dessous : la nappe elle-même, en duvet."""
    if dessous:
        bag = L.Kitbag()
        S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P_, axis=0), axis=2).mean(1))])
        V_ = np.linspace(0, float(np.linalg.norm(np.diff(P_[-1], axis=0), axis=1).sum()), P_.shape[1] + (1 if closed else 0))
        bag.grid('duvet_' + ton, P_, S, V_, closed=closed)
        bag.droit = {'duvet_' + ton}
        e.add(piece, bag, 'nappe_' + nom, 80)
    e.put(piece, H.toison('toison_' + nom, 'meche_' + ton, P_, N_, rows, long, teeth, lift, out, closed, seed=seed, stray=stray))
    _duvet(e, 'duvet_' + ton, 'meche_' + ton, tons, 1)


def coque(bag, mat, G, S=None, V=None, thick=0.0035, rim=None, r=0.0034, dedans=None, bords=(0, 1, 2, 3)):
    """Ferme une grille (rang, colonne, 3) en plaque épaisse. S, V : ses coordonnées en mètres, si la peinture compte dessus (elles
    dépendent sinon de la grille) ; rim : la matière d'un bord roulé ; bords : ceux qu'il suit (0 haut, 1 droite, 2 bas, 3 gauche) ;
    dedans : un point du côté du corps."""
    G = np.asarray(G, float)
    c = G.mean((0, 1)) * [0.0, 1, 0.0] if dedans is None else np.asarray(dedans, float)
    n, m = G.shape[:2]
    S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G[:, m // 2], axis=0), axis=1))]) if S is None else np.asarray(S, float)
    v = L.arc_length(G[n // 2]) if V is None else np.asarray(V, float)
    normal = lambda g: L.unit(np.cross(np.gradient(g, axis=1), np.gradient(g, axis=0)))
    N = normal(G)
    if (N * (G - c)).sum() < 0:
        G, v = G[:, ::-1], v[::-1]
        N = normal(G)
    loop = np.concatenate([G, (G - N * thick)[:, ::-1]], 1)
    way = 1 if v[-1] >= v[0] else -1
    V_ = np.concatenate([v, v[-1] + way * (thick + np.abs(v[::-1] - v[-1])), [v[-1] + way * (2 * thick + 2 * abs(v[-1] - v[0]))]])
    first, last = loop[:1].copy(), loop[-1:].copy()
    first[0, m:], last[0, m:] = first[0, :m][::-1], last[0, :m][::-1]
    bag.grid(mat, np.concatenate([first, loop, last]), np.concatenate([[S[0] - thick], S, [S[-1] + thick]]), V_, closed=True)
    if rim:
        sides = [G[0], G[:, -1], G[-1][::-1], G[:, 0][::-1]]
        if len(bords) == 4:
            K.closed_tube(bag, rim, np.concatenate([sides[0], sides[1][1:-1], sides[2], sides[3][1:-1]]), r, 5, None)
        else:
            for k in bords:
                L.tube(bag, rim, sides[k], r, 5)
    return G


def point_par_point(surface):
    """Rend une surface(y, angle, écart) utilisable avec des listes de hauteurs et d'angles."""
    def at(y, a, off=0.0):
        y, a, off = np.broadcast_arrays(np.asarray(y, float), np.asarray(a, float), np.asarray(off, float))
        return np.array([surface(float(p), float(q), float(o)) for p, q, o in zip(y.ravel(), a.ravel(), off.ravel())]).reshape(y.shape + (3,))
    return at


def bandeau(bag, mat, at, haut, bas, n=66, ecarts=(0.004, 0.008, 0.012), levre=0.006, S=None, V=None, tour=(0.0, math.tau), v0=0.0, bout=None):
    """Un rang qui fait le tour du corps ou d'un membre (at(y, angle, écart)) : haut, bas : hauteurs (nombres ou fonctions
    de l'angle) ; ecarts : du haut au bas ; levre : l'épaisseur qu'on voit dessous. tour : ses angles, s'il est ouvert.
    S, V : sa hauteur et sa largeur, en mètres, telles que sa peinture les compte (nombre de lamelles x leur largeur) ;
    bout : la matière d'un liseré à ses deux bouts."""
    closed = abs(tour[1] - tour[0] - math.tau) < 1e-6
    a = np.linspace(tour[0], tour[1], n + 1)
    b = a[:-1] if closed else a
    val = lambda f: np.array([f(x) for x in b]) if callable(f) else np.full(len(b), float(f))
    h, l = val(haut), val(bas)
    q = np.linspace(0, 1, len(ecarts))
    G = np.array([at(h * (1 - t) + l * t, b, o) for t, o in zip(q, ecarts)])
    tall = float(np.mean(h - l)) if S is None else S
    wide = V if V is not None else float(np.linalg.norm(np.diff(np.vstack([G[1], G[1][:1]]) if closed else G[1], axis=0), axis=1).sum())
    v = np.linspace(0, wide, n + 1) + v0
    if closed:
        G = np.concatenate([G, [at(l + 0.0004, b, ecarts[-1] - levre), at(l + min(0.35 * float(np.mean(h - l)), 0.02), b, ecarts[-2] - levre)]])
        bag.grid(mat, G, np.append(q * tall, [tall + levre, tall + levre + 0.02]), v, closed=True)
        bag.droit = getattr(bag, 'droit', set()) | {mat}
    else:
        coque(bag, mat, G, q * tall, v, levre, bout, 0.0040, bords=(1, 3))
    return G


def panneau(at, bas, haut, demi, ecart, rows=9, cols=13, centre=0.0):
    """La grille d'une plaque de buste : bas(u), haut(u) : hauteurs, u de -1 à 1 ; demi(v) : demi-angle à la hauteur v de 0 à 1 ;
    ecart(u, v) : au-dessus de l'étoffe. centre : 0 devant, pi derrière."""
    u, v = np.linspace(-1, 1, cols), np.linspace(0, 1, rows)
    f = lambda g, *q: g(*q) if callable(g) else np.full(np.broadcast(*q).shape, float(g))
    U, V_ = np.meshgrid(u, v)
    y = f(bas, U) * (1 - V_) + f(haut, U) * V_
    a = centre + U * f(demi, V_)
    return at(y, a, f(ecart, U, V_))


def sangle(bag, mat, env, points, wide=0.034, thick=0.0045, lift=0.004, n=40):
    """Une sangle posée sur ce qui est porté."""
    return K.strap(bag, mat, env, np.array([p for p in points if p is not None]), wide, thick, lift, n, smooth=4)


def meches(bag, mat, P_, N_, D_, long=0.045, wide=0.009, out=0.010, seed=1, rough=0.25, fin=True):
    """Des mèches de fourrure : au point P, couchées de N vers D. long, wide, out : longueur, largeur, gonflant."""
    rnd = np.random.default_rng(seed)
    P_, N_, D_ = (np.broadcast_to(np.asarray(q, float), np.shape(P_)) for q in (P_, N_, D_))
    for p, n, d in zip(P_, N_, D_):
        n = L.unit(n)
        d = L.unit(d + rnd.normal(0, rough, 3) * 0.6)
        d = L.unit(d - n * (d @ n) * 0.85)
        ln, w, o = long * rnd.uniform(0.78, 1.25), wide * rnd.uniform(0.75, 1.25), out * rnd.uniform(0.7, 1.3)
        J.section(bag, mat, [tuple(p - n * 0.003), tuple(p + n * o + d * ln * 0.45), tuple(p + n * o * 0.45 + d * ln)],
                  np.array([w * 0.85, w, w * 0.08]), np.array([w * 0.55, w * 0.62, w * 0.07]), tuple(n), 3 if fin else 4)


def dessus(m, q, r, recul=0.012):
    """Le point de l'encolure et des épaules vu d'en haut, dans la direction q, à r du cou (moins loin s'il n'y a plus rien)."""
    while r > 0.03:
        p = m.env.top(math.sin(q) * r, recul - math.cos(q) * r)
        if p is not None and p[1] > 1.20:
            return np.asarray(p, float)
        r -= 0.006
    return np.array([0, 1.50, recul])


def boucle(bag, mat, at, normal, along, wide=0.034, long=0.036, wire=0.0030):
    K.buckle(bag, mat, np.asarray(at, float), L.unit(np.asarray(normal, float)), L.unit(np.asarray(along, float)), wide, long, wire)


def ceinture(e, b, y, demi, mat, off=0.012, n=36, piece='taille', epais=0.0100):
    """Une ceinture de cuir autour de la taille ; demi : demi-hauteur."""
    bag = L.Kitbag()
    q = np.array([b.at(y, a, off) for a in np.linspace(0, math.tau, n, endpoint=False)])
    o = L.unit(q * [1, 0, 1])
    k = demi * 0.23
    G = np.stack([q - o * (epais - 0.006) + Y * demi, q + o * 0.0045 + Y * demi, q + o * 0.006 + Y * (demi - k), q + o * 0.006 - Y * (demi - k), q + o * 0.0045 - Y * demi, q - o * (epais - 0.006) - Y * demi])
    bag.grid(mat, G, np.array([0, 0.008, 0.016, 0.016 + 2 * (demi - k), 0.024 + 2 * (demi - k), 0.032 + 2 * (demi - k)]), np.linspace(0, float(np.linalg.norm(np.diff(np.vstack([q, q[:1]]), axis=0), axis=1).sum()), n + 1), closed=True)
    bag.droit = {mat}
    e.add(piece, bag, 'ceinture', 45)


def clous(bag, mat, b, y, angles, off, r, sides=7):
    for q in angles:
        K.dome(bag, mat, b.at(y, q, off), np.array([math.sin(q), 0, -math.cos(q)]), r, 0.6, sides, 1)


def eclisse(bag, mat, surface, q, y0, y1, off, clou=None, demi=0.15, rangs=4, epais=0.0028, r=0.0042):
    """Une latte de métal couchée sur un membre, à l'angle q ; clou : la matière de ses deux rivets."""
    G = np.array([[surface(y, q + d, off + 0.0014 * (d == 0)) for d in (-demi, 0.0, demi)] for y in np.linspace(y0, y1, rangs)])
    c = surface((y0 + y1) / 2, q + math.pi, 0.0)
    coque(bag, mat, G, thick=epais, dedans=c)
    for y in (y0 + (y1 - y0) * 0.10, y1 - (y1 - y0) * 0.10) if clou else ():
        p = surface(y, q, off + 0.0018)
        K.dome(bag, clou, p, L.unit((p - np.array([0, y, -0.005])) * [1, 0, 1]), r, 0.6, 6, 1)


def courroie(bag, mat, surface, y, demi, off, n=14):
    """Une courroie serrée autour d'un membre (surface(y, angle, écart))."""
    ring = np.array([surface(y, q, off) for q in np.arange(n) / n * math.tau])
    o = L.unit((ring - ring.mean(0)) * [1, 0, 1])
    G = np.array([ring + Y * demi - o * 0.003, ring + Y * demi + o * 0.0012, ring - Y * demi + o * 0.0012, ring - Y * demi - o * 0.003])
    bag.grid(mat, G, np.array([0, 0.003, 0.003 + 2 * demi, 0.006 + 2 * demi]), np.linspace(0, float(np.linalg.norm(np.diff(ring, axis=0), axis=1).sum()) * (n + 1) / n, n + 1), closed=True)


def pave(bag, mat, at, haut, coin=0.12, sous=0.002):
    """Un pavé rembourré posé sur une surface : at(s, t, écart), s et t de 0 à 1 ; coin : la largeur de ses flancs, en part."""
    q = np.array([0, coin, 0.5, 1 - coin, 1])
    lift = lambda i, j: sous if min(i, j, 4 - i, 4 - j) == 0 else haut * (0.86 if (i in (1, 3)) or (j in (1, 3)) else 1.0)
    G = np.array([[at(s, t, lift(i, j)) for j, t in enumerate(q)] for i, s in enumerate(q)])
    S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G[:, 2], axis=0), axis=1))])
    bag.grid(mat, G, S, L.arc_length(G[2]))
    bag.droit = getattr(bag, 'droit', set()) | {mat}


def sur_nappe(G, i, u, off=0.0):
    """Le point d'une nappe (rang, colonne) réels, écarté le long de sa normale."""
    n, m = G.shape[:2]
    i, u = float(np.clip(i, 0, n - 1.001)), float(np.clip(u, 0, m - 1.001))
    a, b_ = int(i), int(u)
    f, g = i - a, u - b_
    c = (G[a, b_], G[a, b_ + 1], G[a + 1, b_], G[a + 1, b_ + 1])
    p = (c[0] * (1 - g) + c[1] * g) * (1 - f) + (c[2] * (1 - g) + c[3] * g) * f
    lo, hi, le, ri = max(a - 1, 0), min(a + 2, n - 1), max(b_ - 1, 0), min(b_ + 2, m - 1)
    d = np.cross(G[a, ri] - G[a, le] + G[a + 1, ri] - G[a + 1, le], G[hi, b_] - G[lo, b_] + G[hi, b_ + 1] - G[lo, b_ + 1])
    d = L.unit(d)
    d = -d if d @ (p - np.array([0, p[1] - 0.05, 0])) < 0 else d
    return p + d * off


# --- Casques ---------------------------------------------------------------------------------

class Timbre:
    """La coque d'un casque, en mm dans le repère de la tête : at(hauteur, angle, écart). demi : largeur, avant, arrière ;
    sommet : hauteur et recul ; pointe : 0.5 un dôme, 0.9 une ogive ; base : hauteur où le dôme commence ; nuque : de
    combien il rentre derrière, plus bas ; carre : 2 rond, 3 carré ; arete : crête d'avant en arrière (mm)."""

    def __init__(self, hd, demi=(90.0, 107.0, 106.0), sommet=(146.0, -8.0), pointe=0.56, base=34.0, nuque=16.0, carre=2.2, arete=0.0, joues=0.0):
        self.hd, self.demi, self.sommet, self.pointe, self.base, self.nuque, self.carre, self.arete, self.joues = hd, demi, sommet, pointe, base, nuque, carre, arete, joues

    def mm(self, y, a, off=0.0):
        y, a, off = np.broadcast_arrays(np.asarray(y, float), np.asarray(a, float), np.asarray(off, float))
        u, t = np.clip((y - self.base) / (self.sommet[0] - self.base), 0, 1), np.clip((self.base - y) / 100.0, 0, 1)
        k = np.maximum(1 - u ** 2, 0) ** self.pointe
        nape = t * t * (3 - 2 * t)
        s, c = np.sin(a), np.cos(a)
        deep = np.where(c > 0, self.demi[1], self.demi[2] - self.nuque * nape)
        wide = self.demi[0] - self.joues * nape
        r = ((np.abs(s) / wide) ** self.carre + (np.abs(c) / deep) ** self.carre) ** (-1 / self.carre) * k
        r = r + self.arete * np.exp(-(s / 0.13) ** 2) * np.clip(k * 3, 0, 1)
        lift = off * np.clip(k * 1.6, 0, 1)                                      # près du sommet, l'écart monte au lieu d'élargir
        return np.stack([(r + lift) * s, y + off - lift, self.sommet[1] * u ** 1.6 + (r + lift) * c - 5.0], -1)

    def at(self, y, a, off=0.0):
        q = self.mm(y, a, off)
        return self.hd.pts(q.reshape(-1, 3)).reshape(q.shape)

    def normale(self, y, a):
        e = 0.6
        du, da = self.mm(y + e, a) - self.mm(y - e, a), self.mm(y, np.asarray(a) + 0.01) - self.mm(y, np.asarray(a) - 0.01)
        n = np.cross(du, da)
        out = self.mm(y, a) - np.array([0, 20.0, 0])
        n = n * np.where((n * out).sum(-1, keepdims=True) < 0, -1, 1)
        return L.unit(n * [1, 1, -1])

    def coque(self, bag, mat, bord, sides=36, rows=8, off=0.0, dessous='cuir_doublure', thick=3.0, haut=None, serre=1.6, V=None, tour=(0.0, math.tau)):
        """Le timbre : du sommet (ou de haut, une hauteur) au bord(angle) ; dessous : la matière de sa doublure, qu'on voit au bord.
        Rend la grille du dehors."""
        closed = abs(tour[1] - tour[0] - math.tau) < 1e-6
        a = np.linspace(tour[0], tour[1], sides + 1)
        b = a[:-1] if closed else a
        e = np.array([float(bord(x)) for x in b])
        top = (self.sommet[0] - 0.4) if haut is None else haut
        w = np.linspace(0, 1, rows)
        w = 0.40 * w + 0.60 * w ** serre if haut is None else w
        G = np.array([self.at(top + (e - top) * q, b, off) for q in w])
        S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=2).mean(1))])
        V_ = np.linspace(0, V or float(np.linalg.norm(np.diff(np.vstack([G[-1], G[-1][:1]]), axis=0), axis=1).sum()), sides + 1)
        if closed:
            bag.grid(mat, G, S, V_, closed=True)
            bag.grid(dessous, np.array([G[-1], self.at(e + 0.5, b, off - thick), self.at(e + 10, b, off - thick - 1.5), self.at(e + 26, b, off - thick - 2.5)]), np.array([0.0, 0.004, 0.016, 0.034]), V_, closed=True)
            bag.droit = getattr(bag, 'droit', set()) | {mat, dessous}
        else:
            c = self.hd.at(0, 20, -5)
            coque(bag, mat, G, thick=thick / 1000 * self.hd.scale, dedans=c)
        return G

    def ligne(self, a, y0, y1, n=12, off=0.0):
        """Un méridien du casque, de la hauteur y0 à y1."""
        return self.at(np.linspace(y0, y1, n), np.full(n, float(a)), off)

    def crete(self, front, back, n=24, off=0.0):
        """La ligne du milieu : du front (hauteur devant) au bas de la nuque, par le sommet. Rend (points, normales, avant)."""
        top = self.sommet[0]
        k = n // 2
        q = np.linspace(0, 1, k)
        one = self.at(front + (top - 0.6 - front) * np.sin(q * math.pi / 2), np.zeros(k), off)
        two = self.at(top - 0.6 + (back - top + 0.6) * (1 - np.cos(np.linspace(0, 1, n - k + 1)[1:] * math.pi / 2)), np.full(n - k, math.pi), off)
        P_ = np.concatenate([one, two])
        T_ = L.unit(np.gradient(P_, axis=0))
        return P_, L.unit(np.cross(X, T_)) * -1.0, T_


def cercle_du_front(bag, mat, tim, bord, haut=18.0, epais=4.2, n=36):
    """Le cercle qui borde un timbre, du bord vers le haut ; haut, epais : en mm."""
    a = np.linspace(0, math.tau, n + 1)[:-1]
    ed = np.array([bord(q) for q in a])
    G = np.array([tim.at(ed - 1.0, a, -1.0), tim.at(ed - 1.5, a, epais * 0.8), tim.at(ed + haut * 0.45, a, epais), tim.at(ed + haut * 0.95, a, epais * 0.8), tim.at(ed + haut, a, -0.5)])[::-1]
    bag.grid(mat, G, np.array([0, 0.005, 0.014, 0.025, 0.030]), np.linspace(0, 0.68, n + 1), closed=True)
    bag.droit = getattr(bag, 'droit', set()) | {mat}


def lisse(x, a, b):
    """0 en a, 1 en b, sans angle."""
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# --- Peintures ----------------------------------------------------------------------------------

def lamelles(t, w=0.030, tall=0.075, low=(38, 44, 54), high=(84, 94, 108), lace=(176, 164, 136), seed=1, rangs=(0.20, 0.55), fil=0.0026, rond=0.40, base=None):
    """Un rang de lamelles lacées : t.V fait le tour, t.S descend le rang (m). w, tall : leur taille ; rangs : où passent les lacets (part de la hauteur) ; rond : arrondi du bas. base(t) : la matière (cuir par défaut)."""
    c, h = (cuir(t, low, high, seed) if base is None else base(t))
    u = t.V / w
    k = np.floor(u)
    x = (u - k - 0.5) * w
    s = np.clip(t.S, 0, tall)
    rnd = np.random.default_rng(seed + 50)
    tone = rnd.uniform(0.84, 1.12, 4096)[(k.astype(int) * 7 + int(seed) * 13) % 4096]
    c = c * tone[:, None]
    edge = w / 2 - np.abs(x)                                                    # le bord de chaque lamelle, arrondi en bas
    r = rond * w
    low_ = tall - s
    corner = np.hypot(np.maximum(np.abs(x) - (w / 2 - r), 0), np.maximum(r - low_, 0))
    edge = np.where((np.abs(x) > w / 2 - r) & (low_ < r), r - corner, np.minimum(edge, low_))
    c = L.mix(c, np.asarray(high, F) * 1.28 + 6, L.step(0.0034, 0.0016, edge) * L.step(0.0004, 0.0012, edge) * 0.55)
    c = L.mix(c, np.asarray(low, F) * 0.30, L.step(0.0010, 0.0002, edge))
    h = h + 0.0010 * L.step(0.0, 0.0030, edge)
    for q in rangs:
        y = q * tall
        for dx in (-0.22, 0.22):
            hole = np.hypot(x - dx * w, s - y - 0.004 * np.sign(dx))
            c = L.mix(c, np.asarray(low, F) * 0.35, L.step(0.0030, 0.0020, hole))
        d = np.abs(s - y - 0.008 * (x / w))                                        # le lacet, d'un trou à l'autre
        on = L.step(fil, fil * 0.7, d) * L.step(0.52, 0.46, np.abs(x) / w)
        lay = 0.5 + 0.5 * np.sin((x + s * 0.8) * 2600)
        c = L.mix(c, L.mix(np.asarray(lace, F) * 0.62, lace, lay), on)
        c = L.mix(c, np.asarray(low, F) * 0.4, L.step(fil * 1.8, fil, d) * (1 - on) * 0.6)
        h = h + 0.0009 * on
    return c, h


def ecailles(t, base, w=0.034, tall=0.030, seed=1, sombre=0.32, clair=1.25):
    """Un rang d'écailles en écusson : comme lamelles, sans lacet, une arête au milieu, un rivet en haut."""
    c, h = base(t)
    k = np.floor(t.V / w)
    x = (t.V / w - k - 0.5) * w
    s = np.clip(t.S, 0, tall)
    rnd = np.random.default_rng(seed + 50)
    c = c * rnd.uniform(0.82, 1.14, 4096)[(k.astype(int) * 7 + int(seed) * 13) % 4096][:, None]
    r = w * 0.5
    low_ = tall - s
    edge = np.where(low_ < r, r - np.hypot(x, r - low_), r - np.abs(x))
    c = L.mix(c, np.minimum(np.asarray(c, F) * clair + 10, 255), L.step(0.0036, 0.0018, edge) * L.step(0.0002, 0.0012, edge) * 0.8)
    c = c * (1 - (1 - sombre) * L.step(0.0010, 0.0, edge))[:, None]
    return c, h + 0.0012 * L.step(0.0, 0.0040, edge) + 0.0004 * np.exp(-(x / 0.0022) ** 2)


def liege(t, low=(112, 78, 48), high=(178, 138, 94), seed=0, fil=1):
    """Du liège (ou de l'écorce) : des grains, des lenticelles sombres et allongées, des arêtes ébréchées. fil : l'axe de ses fentes."""
    q = np.array(t.P, F).copy()
    q[:, fil] *= 0.35
    d, e_, k = L.pmap(lambda p: L.cells(p, 210, seed + 1), t.P)
    c = L.mix(low, high, np.clip(0.52 + 0.55 * bruit(t, 26, 3, seed) + 0.30 * (k - 0.5), 0, 1))
    c = c * (1 - 0.20 * L.step(0.08, 0.0, e_ - d))[:, None]
    d2, _, k2 = L.pmap(lambda p: L.cells(p, 74, seed + 2), q)
    pit = L.step(0.30, 0.16, d2) * (k2 > 0.45)
    c = L.mix(c, np.asarray(low, F) * 0.38, pit * 0.85)
    c = L.mix(c, np.minimum(np.asarray(high, F) * 1.14, 255), np.clip(t.E, 0, 1) * 0.5)
    return c * (1 - 0.40 * t.D)[:, None], 0.0003 * (k - 0.5) - 0.0010 * pit


def phoque(t, low=(58, 53, 48), high=(116, 106, 94), tache=(30, 27, 26), seed=0, taille=34.0):
    """Une peau de phoque : poil ras couché vers le bas, taches sombres cernées de clair, de toutes les grosseurs."""
    poil_ = L.pmap(lambda p: L.gnoise(p * np.array([760, 70, 760], F), seed + 3), t.P)
    fin_ = L.pmap(lambda p: L.gnoise(p * np.array([1500, 150, 1500], F), seed + 4), t.P)
    tordu = 0.0035 * np.stack([L.pmap(lambda p, j=j: L.gnoise(p * 70, seed + 5 + j), t.P) for j in range(3)], 1).astype(F)
    c = L.mix(low, high, np.clip(0.50 + 0.45 * bruit(t, 7, 3, seed) + 0.24 * poil_ + 0.16 * fin_, 0, 1))
    for grain, part, fort in ((taille, 0.56, 0.88), (taille * 1.7, 0.74, 0.55)):
        d, _, k = L.pmap(lambda p, g=grain: L.cells(p * np.array([1, 0.62, 1], F), g, seed + int(g)), t.P + tordu)
        r = 0.20 + 0.26 * k
        spot = L.step(r + 0.10, r - 0.08, d + 0.10 * poil_ + 0.06 * fin_) * (k > part)
        c = L.mix(c, np.asarray(high, F) * 1.18, L.step(r + 0.18, r + 0.06, d) * (1 - spot) * (k > part) * 0.45)
        c = L.mix(c, np.asarray(tache, F) * (1 + 0.30 * poil_)[:, None], spot * fort)
    return c * (1 - 0.35 * t.D)[:, None], 0.00016 * poil_


def plate(t, seed=0, low=(44, 42, 40), high=(150, 145, 136), meule='x', rust=0.0, reflet=1.0, ton=1.0):
    """Acier de plate poli : il reflète un ciel gris en haut, une ligne d'horizon sombre, deux lueurs debout de chaque côté."""
    a, b = bruit(t, 6, 3, seed + 1), bruit(t, 24, 3, seed + 2)
    n_ = t.N
    u = n_[:, 1] + 0.10 * a + 0.05 * b
    q = np.arctan2(n_[:, 0], -n_[:, 2]) + 0.16 * a
    q = np.minimum(np.abs(q), math.pi - np.abs(q))
    ciel = L.step(0.02, 0.72, u)
    sol = L.step(-0.20, -0.75, u)
    nuit = np.exp(-((u + 0.10) / 0.10) ** 2)
    raie = np.exp(-((q - 0.52) / 0.17) ** 2) * (1 - ciel) * (1 - sol)
    g = (strie(t, 20, 60, 760, seed + 3) if meule == 'x' else strie(t, 760, 760, 20, seed + 3)) * t.fine(0.0013)
    k = 0.40 + reflet * (0.36 * ciel + 0.10 * sol - 0.16 * nuit + 0.24 * raie) + 0.07 * a + 0.05 * b + 0.05 * g
    c = L.mix(low, high, np.clip(k, 0, 1)) * ton
    s = L.step(0.66, 0.88, strie(t, 150, 90, 30, seed + 4)) * 0.22
    c = L.mix(c, np.minimum(c * 1.25 + 8, 255), s)
    d, _, r = L.pmap(lambda p: L.cells(p, 34, seed + 5), t.P)                         # les coups du marteau, presque effacés
    c = c * (0.965 + 0.07 * r)[:, None]
    if rust:
        c = L.mix(c, (92, 66, 48), L.step(0.80, 1.10, 0.6 * b + 0.5 * a + 0.9 * t.D) * min(rust * 14, 1))
    c = L.mix(c, np.minimum(np.asarray(high, F) * 1.18 + 12, 255), np.clip(t.E * 0.80, 0, 1))
    return c * (1 - 0.42 * t.D)[:, None], 0.00005 * g - 0.00016 * L.step(0.5, 0.0, d)


def toit(t, w, tall, long=1.55):
    """Des écailles en toit : t.S descend, t.V fait le tour. Rend (distance au bord, x, part de la hauteur, un nombre au hasard par écaille)."""
    base = np.floor(t.S / tall)
    n = len(t.S)
    bord_, x_, s_, k_ = np.full(n, -1.0, F), np.zeros(n, F), np.zeros(n, F), np.zeros(n, F)
    fait_ = np.zeros(n, bool)
    rnd = np.random.default_rng(9).uniform(0, 1, 8192)
    for up in (math.ceil(long) - 1, *range(math.ceil(long) - 2, -1, -1)):
        r = base - up
        s = t.S - r * tall
        v = t.V / w + 0.5 * (r % 2)
        k = np.floor(v)
        x = (v - k - 0.5) * w
        low_ = long * tall - s
        rad = w * 0.5
        edge = np.where(low_ < rad, rad - np.hypot(x, rad - low_), rad - np.abs(x))
        here = (edge > 0) & (low_ > 0) & ~fait_
        bord_, x_, s_ = np.where(here, edge, bord_), np.where(here, x, x_), np.where(here, s / (long * tall), s_)
        k_ = np.where(here, rnd[(k.astype(int) * 31 + r.astype(int) * 977) % 8192], k_)
        fait_ |= here
    return bord_, x_, s_, k_


def en_ecailles(t, base, w, tall, long=1.55, ombre=0.34, clair=1.22, arete=0.0004, relief=0.0014, mousse=None):
    """Peint une matière (couleur, relief) en écailles qui se couvrent : une ombre sous chacune, un bord usé, une fine arête.
    mousse : la teinte (sombre, claire) de ce qui s'amasse à la racine de chacune, et sa force."""
    c, h = base
    edge, x, s, k = toit(t, w, tall, long)
    if mousse is not None:
        b_ = bruit(t, 70, 3, 91)
        sale = L.step(0.74, 0.30, s + 0.30 * b_ - 0.24 * (k - 0.5)) * mousse[2]
        c = L.mix(c, L.mix(mousse[0], mousse[1], np.clip(0.5 + 0.7 * b_, 0, 1)), sale)
    c = c * (0.80 + 0.34 * k)[:, None] * (0.72 + 0.34 * s)[:, None]
    c = L.mix(c, np.minimum(c * clair + 12, 255), L.step(0.0030, 0.0014, edge) * L.step(0.0002, 0.0009, edge) * 0.85)
    c = c * (1 - (1 - ombre) * L.step(0.0009, 0.0, edge))[:, None]
    return c, h + relief * L.step(0.0, 0.0040, edge) * s + arete * np.exp(-(x / 0.0016) ** 2)


def noir(t, c=(20, 20, 22)):
    return np.tile(np.array([c], F), (len(t.P), 1)), 0 * t.S


def sur(fait):
    """Une armure bâtie sur le corps d'essai : fait(établi, mannequin)."""
    return lambda e: fait(e, Mannequin(CORPS))


def porte(cap, look, half, **more):
    """Une photo de l'armure portée par le corps d'essai, sur l'ardoise."""
    return {'personne': CORPS[:-len('surfaces.pkl')] + 'corps', 'porte': 'tout', 'fond': 'ardoise', 'cap': cap, 'look': look, 'half': half, **more}


def smoothed(P_, times=3):
    """Une ligne fermée, adoucie."""
    P_ = np.asarray(P_, float)
    for _ in range(times):
        P_ = 0.5 * P_ + 0.25 * (np.roll(P_, 1, 0) + np.roll(P_, -1, 0))
    return P_
