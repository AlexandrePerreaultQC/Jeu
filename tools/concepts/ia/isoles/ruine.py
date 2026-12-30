"""Les murs en ruine des lieux isolés (113 la tour, 114 la chapelle) : un mur épais, bâti pierre à pierre sur ses deux faces, dont il reste une
hauteur différente à chaque endroit ; là où il est cassé, on voit son blocage. Tout part des blocs pleins du jeu (home_catalog.gd) : ce qui se
voit debout est ce qui arrête les flèches. Mêmes murs (s, y, n) et mêmes unités que ../batiments/batir.py.
"""
from abandon import *  # noqa: F401,F403
from abandon import Ch  # noqa: F401
from e92_lanternes import buche  # noqa: F401

PAS = 0.02                                                                                  # finesse (m) à laquelle on lit les blocs le long d'un mur


class Ruine:
    """blocs : les murs seulement, [(x0, z0, x1, z1, bas, haut)…] ; rang : la hauteur d'une assise ; W, D : l'emprise, murs compris."""

    def __init__(self, W, D, blocs, epais, rang, rng, inegal=0.16):
        self.blocs, self.epais, self.rng = np.asarray(blocs, float), epais, rng
        self.haut = float(self.blocs[:, 5].max())
        k = int(round(self.haut / rang))
        self.Y = np.linspace(0, self.haut, k + 1)
        self.Y[1:-1] += rng.uniform(-inegal, inegal, k - 1) * rang
        c = Corps(W, D, self.haut, 0.0)
        self.dehors = c.murs                                                                # avant, droite, arrière, gauche
        self.dedans = [Mur(m.b - m.n * epais, m.a - m.n * epais, self.haut) for m in c.murs]
        self.dessus, self.jambes = [], []                                                   # (point, sens du mur, longueur) à nu en haut ; les pierres d'embrasure
        self.niches = []                                                                    # (face, s, demi) : rien n'est posé à moins de demi(hauteur) de s
        self._joints = {}

    def plein(self, P):
        """Y a-t-il de la pierre en ces points ?"""
        q, B = np.asarray(P, float)[..., None, :], self.blocs
        return ((q[..., 0] > B[:, 0]) & (q[..., 0] < B[:, 2]) & (q[..., 2] > B[:, 1]) & (q[..., 2] < B[:, 3]) & (q[..., 1] > B[:, 4]) & (q[..., 1] < B[:, 5])).any(-1)

    def jambage(self, b, m, s, vers, pierre, longs=(0.30, 0.48), y0=0.0, y1=99.0, sors=0.025, chanfrein=0.03, joint=0.012, jeu=0.006):
        """Le bord d'une ouverture, une pierre par assise, de toute l'épaisseur du mur. s : ce bord sur la face de dehors m ; vers : -1 si le mur est à sa gauche."""
        r_, E = self.rng, self.epais
        axes = np.stack([m.d, UP, m.n], 1)
        for r in range(len(self.Y) - 1):
            lo, hi = self.Y[r], self.Y[r + 1]
            if (lo + hi) / 2 < y0 or (lo + hi) / 2 > y1 or not self.plein(m.at(s + vers * 0.06, (lo + hi) / 2, -E / 2)):
                continue
            w = longs[r % 2]
            mat, c, plus = pierre(s, (lo + hi) / 2, r_)
            d = sors + plus
            block(b, mat, m.at(s + vers * (w / 2 - sors * 0.6), (lo + hi) / 2, -E / 2), (w - joint, hi - lo - joint, E + 2 * d), c, axes, chanfrein, jeu, r_)
            self.jambes.append((m, *sorted((s, s + vers * w)), lo, hi))

    def _reserve(self, m, S, y):
        """Les endroits de cette face, à cette hauteur, déjà bâtis par une pierre d'embrasure."""
        out = np.zeros(len(S), bool)
        for q, s, demi in self.niches:
            if q is m:
                out |= np.abs(S - s) < demi(y)
        for q, s0, s1, lo, hi in self.jambes:
            if lo < y < hi:
                a, z = q.at(s0, 0, 0), q.at(s1, 0, 0)
                u = sorted((float(np.dot(a - m.a, m.d)), float(np.dot(z - m.a, m.d))))
                if abs(np.dot(q.d, m.d)) > 0.5 and abs(np.dot(a - m.a, m.n)) < self.epais + 0.1:
                    out |= (S > u[0]) & (S < u[1])
        return out

    def parer(self, b, m, pierre, long=(0.40, 0.80), profond=(0.24, 0.34), chanfrein=0.020, joint=0.012, jeu=0.0, sors=(0.006, 0.030), harpe=0.15, coins=(None, None), quoin=0.32, mortier=(0.52, 0.53, 0.56), penche=2.0, rond=0.5):
        """Les pierres d'une face. pierre(s, y, rng) : (matière, teinte, saillie de plus) ; coins : à chaque bout, la parité des assises dont la pierre d'angle
        appartient à cette face (None : pas d'angle) ; harpe : de combien une pierre dépasse la cassure plutôt que d'être coupée."""
        g, L, Y = self.rng, m.long, self.Y
        S = np.arange(PAS / 2, L, PAS)
        axes = np.stack([m.d, UP, m.n], 1)
        lots = {}
        avant = np.array([-9.0])
        for r in range(len(Y) - 1):
            lo, hi = Y[r], Y[r + 1]
            ym = (lo + hi) / 2
            dur = self.plein(m.at(S, ym, -0.05))
            cache = self.plein(m.at(S, ym, 0.05)) | self._reserve(m, S, ym)
            vu = dur & ~cache
            if not vu.any():
                avant = np.array([-9.0])
                continue
            au_dessus = self.plein(m.at(S, hi + 0.10, -0.05)) if r + 2 < len(Y) else np.zeros(len(S), bool)
            dessous = self.plein(m.at(S, lo - 0.10, -0.05)) if r else np.ones(len(S), bool)
            a_lui = [q is not None and r % 2 == q for q in coins]
            s0 = 0.0 if coins[0] is None else (-0.018 if a_lui[0] else quoin)
            s1 = L if coins[1] is None else (L + 0.018 if a_lui[1] else L - quoin)
            cut = [s0]
            while s1 - cut[-1] > long[1]:
                q = cut[-1] + g.uniform(*long)
                for _ in range(6):
                    if np.abs(avant - q).min() > 0.085:
                        break
                    q = cut[-1] + g.uniform(*long)
                cut.append(q)
            if len(cut) > 1 and s1 - cut[-1] < 0.6 * long[0]:
                cut[-1] = (cut[-2] + s1) / 2
            cut.append(s1)
            avant = np.array(cut[1:-1] or [-9.0])
            gardees = []
            for u, v in zip(cut[:-1], cut[1:]):
                i0, i1 = int(np.clip(u / PAS, 0, len(S) - 1)), int(np.clip(v / PAS, 1, len(S)))
                q = vu[i0:i1]
                if not q.any():
                    continue
                if q.all():
                    gardees.append((u, v))
                    continue
                bords = np.flatnonzero(np.diff(np.concatenate([[False], q, [False]]).astype(int)))
                for p, z in bords.reshape(-1, 2):
                    a, e = u if p == 0 else S[i0 + p] - PAS / 2, v if z == len(q) else S[i0 + z - 1] + PAS / 2
                    if p > 0:
                        a = a - 0.05 if cache[i0 + p - 1] else (u if a - u < harpe else a + g.uniform(-0.05, 0.05))
                    if z < len(q):
                        e = e + 0.05 if cache[min(i0 + z, len(S) - 1)] else (v if v - e < harpe else e + g.uniform(-0.05, 0.05))
                    if e - a > 0.13:
                        gardees.append((a, e))
            for a, e in gardees:
                i0, i1 = int(np.clip(a / PAS, 0, len(S) - 1)), int(np.clip(math.ceil(e / PAS), 1, len(S)))
                nu_haut = au_dessus[i0:i1].mean() < 0.65
                nu_bas = dessous[i0:i1].mean() < 0.5
                bout = lambda s: s < 0.0 or s > L or not (dur | cache)[int(np.clip(s / PAS, 0, len(S) - 1))]
                mat, c, plus = pierre((a + e) / 2, ym, g)
                d = g.uniform(*sors) + plus
                if nu_haut or nu_bas or bout(a - 0.09) or bout(e + 0.09):
                    p = g.uniform(*profond) + d
                    tour = turn(g.uniform(-1, 1) * penche, g.uniform(-1, 1) * penche * 0.6, g.uniform(-1, 1) * penche * 0.6) if nu_haut and penche else np.eye(3)
                    block(b, mat, m.at((a + e) / 2, ym - (g.uniform(0, 0.02) if nu_haut else 0), d - p / 2), (max(e - a - joint, 0.08), hi - lo - joint, p), c, axes @ tour, chanfrein * 1.25, max(jeu, 0.004), g)
                    if nu_haut:
                        self.dessus.append((m.at((a + e) / 2, hi, -p / 2 + d), m, e - a))
                else:
                    R, C, D_ = lots.setdefault(mat, ([], [], []))
                    R.append((a, e, lo, hi))
                    C.append(c)
                    D_.append(d)
            if mortier is not None:
                for a, e in _suites(gardees):
                    a, e = max(a + 0.02, 0.0), min(e - 0.02, L)
                    quad(b, 'crepi', m.at(a, lo, -0.034), m.at(e, lo, -0.034), m.at(e, hi, -0.034), m.at(a, hi, -0.034), tints(g, mortier, 0.05))
        for mat, (R, C, D_) in lots.items():
            paves(b, m.at, R, D_, chanfrein, mat, np.array(C), g, joint, rond=rond, jeu=jeu)
        return b

    def blocage(self, b, tint=(0.62, 0.62, 0.64), mortier=(0.50, 0.50, 0.52), mat='roc', pas=0.34, large=0.36, mousse=0.0):
        """Le cœur des murs, partout où il est à nu : des pierres brutes prises dans leur mortier."""
        g, E = self.rng, self.epais
        for i, m in enumerate(self.dehors):
            axes = np.stack([m.d, UP, m.n], 1)
            bord = 0.0 if i % 2 == 0 else E                                                 # l'angle est au mur de devant ou de derrière
            n = max(1, int(round((m.long - 2 * bord) / pas)))
            S = bord + (np.arange(n) + 0.5) * (m.long - 2 * bord) / n
            w = (m.long - 2 * bord) / n
            for r in range(len(self.Y) - 1):
                lo, hi = self.Y[r], self.Y[r + 1]
                ym, h = (lo + hi) / 2, hi - lo
                ici = self.plein(m.at(S, ym, -E / 2))
                sur = self.plein(m.at(S, hi + 0.10, -E / 2))
                sous = self.plein(m.at(S, lo - 0.10, -E / 2)) if r else np.ones(n, bool)
                g_, d_ = self.plein(m.at(S - w, ym, -E / 2)), self.plein(m.at(S + w, ym, -E / 2))
                for k in np.flatnonzero(ici & ~(sur & sous & g_ & d_)):
                    s = S[k] + g.uniform(-0.03, 0.03)
                    creux = g.uniform(0.02, 0.10) if not sur[k] else 0.0
                    quoi = self.jambes and any(q is m and a < S[k] < e and u < ym < v for q, a, e, u, v in self.jambes)
                    if quoi:
                        continue
                    retrait = 0.07 * ((not d_[k]) * 1.0 - (not g_[k]) * 1.0)
                    c = np.asarray(tints(g, tint, 0.13, 0.012))
                    if not sur[k] and g.random() < mousse:
                        c = c * (0.70, 0.86, 0.54)
                    boite(b, 'crepi', m.at(S[k] - retrait, lo + (h - creux - 0.05) / 2, -E / 2), (w + 0.02, h - creux - 0.05, E - 0.24), tints(g, mortier, 0.06), axes)
                    block(b, mat, m.at(s - retrait, lo + (h - creux) / 2, -E / 2 + g.uniform(-0.03, 0.03)), (w * g.uniform(0.82, 1.15), (h - creux) * g.uniform(0.90, 1.05), large * g.uniform(0.85, 1.2)), c, axes @ turn(g.uniform(-9, 9), g.uniform(-6, 6), g.uniform(-6, 6)), 0.055, 0.035, g, 0.5)
                    if not sur[k]:
                        self.dessus.append((m.at(S[k], hi - creux, -E / 2), m, w))
        return b

    def niche(self, b, m, s, y, w, h, arc, large, rng, mat='taille', tint=CALCAIRE, sors=0.05, n=12, profond=0.26, fond=(0.52, 0.52, 0.54), dedans=(0.62, 0.60, 0.58), cle=None):
        """Une baie aveugle dans une face : son arc de pierre, son renfoncement. À appeler avant parer()."""
        t = np.linspace(-1, 1, 41)
        xe, ye = trace_arc(w, h, arc, t, large * 0.93)
        haut, i = float(ye.max()), len(t) // 2 + 1
        bas = float(ye[-1])

        def demi(q):
            q = q - y
            return 0.0 if q < 0 or q > haut else (w / 2 + large * 0.93 if q <= bas else float(np.interp(-q, -ye[i:], xe[i:])))
        self.niches.append((m, s, demi))
        voussoirs(b, m, s, y, w, h, arc, large, sors, rng, mat, tint, n, 0.016, nu=0.0, cle=cle)
        top = arc_plein(w, h, arc)
        embrasure(b, m, s - w / 2, s + w / 2, y, y + h, profond, mat, dedans, top)
        k = 14
        x = np.linspace(0, w, k + 1)
        for a, e in zip(x[:-1], x[1:]):
            quad(b, 'crepi', m.at(s - w / 2 + a, y, -profond), m.at(s - w / 2 + e, y, -profond), m.at(s - w / 2 + e, y + float(top(e)), -profond), m.at(s - w / 2 + a, y + float(top(a)), -profond), fond)
        return b

    def mousse(self, b, part=0.5, tint=(0.68, 0.76, 0.48), taille=(0.10, 0.24), sauf=None):
        """Des coussins de mousse sur les pierres à nu."""
        g = self.rng
        for p, m, w in self.dessus:
            if g.random() > part or (sauf and sauf(p)):
                continue
            for _ in range(g.integers(1, 4)):
                k = g.uniform(*taille)
                q = p + m.d * g.uniform(-0.45, 0.45) * w + m.n * g.uniform(-0.12, 0.10)
                block(b, 'gazon', q + UP * k * 0.05, (k * 1.5, k * 0.40, k), tints(g, tint, 0.12, 0.01), turn(g.uniform(0, 360), g.uniform(-6, 6), 0), k * 0.17, k * 0.06, g, 0.95)
        return b

    def pierres_perdues(self, b, pierre, part=0.3, taille=(0.18, 0.36), sauf=None):
        """De petites pierres restées de travers sur le haut des murs : la ligne n'est plus droite."""
        g = self.rng
        for p, m, w in self.dessus:
            if g.random() < part and not (sauf and sauf(p)):
                k = g.uniform(*taille)
                mat, c, _ = pierre(0, p[1], g)
                q = p + m.d * g.uniform(-0.3, 0.3) * w + m.n * g.uniform(-0.10, 0.08)
                block(b, mat, q + UP * k * 0.20, (k * g.uniform(1.0, 1.5), k * g.uniform(0.45, 0.62), k * g.uniform(0.7, 1.0)), c, turn(g.uniform(0, 360), g.uniform(-9, 9), g.uniform(-9, 9)), k * 0.16, k * 0.06, g, 0.45)
        return b

    def lierre(self, b, m, s0, s1, haut, n=240, y0=0.0, mat='lierre', cases=(2, 3), tint=(0.80, 0.92, 0.72), long=(0.24, 0.44), vide=0.34, tiges=5, fleurs=None, pend=False):
        """Une nappe de feuilles sur un mur, du pied jusqu'à haut(s), avec ses trous ; rien où la pierre manque. fleurs : (teinte, combien) ; pend : elle tombe d'en haut."""
        g = self.rng
        p = g.uniform(0, 6.28, 4)
        dense = lambda s, y: 0.52 + 0.30 * math.sin(1.9 * s + p[0] + 0.8 * math.sin(1.3 * y + p[1])) + 0.26 * math.sin(2.7 * y + p[2] + 1.1 * math.sin(1.7 * s + p[3]))
        lieux = []
        for _ in range(12 * n):
            if len(lieux) >= n:
                break
            s = g.uniform(s0, s1)
            h = haut(s)
            y = y0 + (h - y0) * (1 - g.random() ** 1.25 if pend else g.random() ** 1.15)
            bord = min(s - s0, s1 - s, (y - y0 if pend else h - y) * 0.8) / 0.45
            if g.random() < dense(s, y) - vide + min(bord, 1) * 0.35 - (0.6 if bord < 0.25 else 0) and self.plein(m.at(s, y, -0.06)):
                lieux.append((s, y))
        for s, y in lieux:
            sens = (-UP if pend else UP) * 0.8 + m.d * g.normal(0, 0.9) + m.n * 0.14
            rameaux(b, mat, [m.at(s, y, 0.02 + 0.05 * g.random())], [sens], [m.n + g.normal(0, 0.24, 3)], [g.uniform(*long)], [int(cases[g.integers(len(cases))])], [tints(g, tint, 0.14, 0.03)], [m.n + UP * 0.5], 2, 1.0, rng=g)
        for k in range(tiges):
            s = s0 + (s1 - s0) * (0.2 + 0.6 * (k + g.random()) / max(tiges, 1))
            h = min(haut(s), self.haut) * g.uniform(0.55, 0.85)
            t = np.linspace(0, 1, 11)
            a, q = g.uniform(0, 6.28), g.uniform(0.10, 0.26)
            tube(b, 'ecorce', m.at(s + q * np.sin(3.1 * t + a) - q * math.sin(a), y0 + (h - y0) * t, np.full(11, 0.012)), np.linspace(0.026, 0.007, 11), 5, tint=(0.60, 0.54, 0.48))
        if fleurs and lieux:
            for _ in range(fleurs[1]):
                s, y = lieux[g.integers(len(lieux))]
                rose(b, m.at(s + g.uniform(-0.12, 0.12), y + g.uniform(0, 0.18), 0.12 + 0.05 * g.random()), unit(m.n + 0.5 * g.normal(size=3) + UP * 0.25), g.uniform(0.060, 0.095), tints(g, fleurs[0], 0.10, 0.02))
        return b

    def herbes(self, b, part=0.4, cases=((0, 0.22, 0.36), (5, 0.16, 0.28), (6, 0.22, 0.40)), tint=(0.86, 0.95, 0.80), sauf=None):
        """Ce qui a poussé sur le haut des murs. cases : (case de l'image « fleurs », hauteurs)."""
        g = self.rng
        for p, m, _ in self.dessus:
            if g.random() < part and not (sauf and sauf(p)):
                case, lo, hi = cases[g.integers(len(cases))]
                plantes(b, g, [p + (0, -0.03, 0)], case, (lo, hi), tint, 2, 0.8)
        return b


    def baie(self, b, i, s, y, w, h, arc, large, rng, mat, tint, dedans, sors=0.05, n=12):
        """Une baie à jour dans le mur i (s : son milieu, vu de dehors) : son arc et ses jambages sur les deux faces, l'épaisseur du mur. À appeler avant parer()."""
        t = np.linspace(-1, 1, 41)
        xe, ye = trace_arc(w, h, arc, t, large * 0.93)
        haut, k = float(ye.max()), len(t) // 2 + 1
        bas = float(ye[-1])

        def demi(q):
            q = q - y
            return 0.0 if q < 0 or q > haut else (w / 2 + large * 0.93 if q <= bas else float(np.interp(-q, -ye[k:], xe[k:])))
        for m, q in ((self.dehors[i], s), (self.dedans[i], self.dehors[i].long - s)):
            self.niches.append((m, q, demi))
            voussoirs(b, m, q, y, w, h, arc, large, sors, rng, mat, tint, n, 0.016)
        embrasure(b, self.dehors[i], s - w / 2, s + w / 2, y, y + h, self.epais, mat, dedans, arc_plein(w, h, arc))
        return b

    def depart(self, b, i, s, w, y, fleche, cote, combien, rng, mat, tint, large=0.30, n=12, sors=0.04):
        """Ce qui reste d'un arc rompu au-dessus d'une baie du mur i : ses premières pierres. s : le milieu de la baie ; y : sa naissance ; cote : -1, à gauche."""
        A_ = np.linspace(cote, 0, n // 2 + 1)
        for j in range(combien):
            t = np.linspace(A_[j], A_[j + 1], 4)
            (xi, yi), (xe, ye) = trace_arc(w, float(fleche), fleche, t), trace_arc(w, float(fleche), fleche, t, large)
            poly = np.vstack([np.stack([s + xi, y + yi], 1), np.stack([s + xe, y + ye], 1)[::-1]])
            c = tints(rng, tint, 0.04)
            for face_, k in ((self.dehors[i], 1), (self.dedans[i], -1)):
                P = poly if k > 0 else np.stack([face_.long - poly[:, 0], poly[:, 1]], 1)
                pave(b, face_.at, P[::-1] if (cote > 0) == (k > 0) else P, sors, 0.018, mat, c, rng, 0.008, -self.epais / 2)
        return b

    def appui(self, b, i, s0, s1, y, rng, mat, tint, sors=0.07, haut=0.15):
        """La dalle d'appui d'une fenêtre, d'un nu du mur à l'autre."""
        m = self.dehors[i]
        return block(b, mat, m.at((s0 + s1) / 2, y + 0.035 - haut / 2, -self.epais / 2), (abs(s1 - s0) - 0.012, haut, self.epais + 2 * sors), tints(rng, tint, 0.04), np.stack([m.d, UP, m.n], 1), 0.024, 0.006, rng)


def humide(y, s, g, fort=1.0):
    """La pierre verdit près du sol, par plaques : un facteur de teinte, à peine marqué."""
    k = fort * np.clip(1.15 - y / 1.5, 0, 1) * np.clip(0.45 + 0.75 * math.sin(1.3 * s + 0.6) * math.sin(0.8 * s + 2.1), 0, 1)
    return 1 - k * g.uniform(0.5, 1.0) * np.array((0.20, 0.11, 0.27))


def _suites(gardees):
    """Réunit les pierres qui se touchent."""
    out = []
    for a, e in gardees:
        if out and a - out[-1][1] < 0.02:
            out[-1][1] = e
        else:
            out.append([a, e])
    return out


def lambeau(b, S, rng, large, haut, champ, mat='laine', bas=0.22, bords=(0.0, 0.0, 0.0), trous=(), n=(27, 39), brule=None, fin=0.14, dos=0.012, fonce=None):
    """Ce qui reste d'une étoffe pendue ou d'un enduit. S(u, v) : ses points, u de gauche à droite et v vers le bas ; bas et bords (haut, gauche, droite) : la part
    mangée à chaque bord ; trous : [(u, v, rayon en m)] ; brule : la teinte de ses bords ; dos : l'écart de l'envers, ou None ; fonce(u, v) : son usure."""
    U, V_ = np.meshgrid(np.linspace(0, 1, n[0]), np.linspace(0, 1, n[1]), indexing='ij')
    p = rng.uniform(0, 6.28, 12)
    dents = lambda t, k: 0.50 + 0.30 * np.sin(5.1 * t + p[k]) + 0.20 * np.sin(12.7 * t + p[k + 1]) + 0.14 * np.sin(29 * t + p[k + 2])
    loin = np.full(U.shape, 9.0)
    if bas:
        loin = np.minimum(loin, (1 - bas * dents(U, 0) - V_) * haut)
    if bords[0]:
        loin = np.minimum(loin, (V_ - bords[0] * dents(U, 3)) * haut)
    if bords[1]:
        loin = np.minimum(loin, (U - bords[1] * dents(V_, 6)) * large)
    if bords[2]:
        loin = np.minimum(loin, (1 - bords[2] * dents(V_, 9) - U) * large)
    for i, (u, v, r) in enumerate(trous):
        a = np.arctan2((V_ - v) * haut, (U - u) * large)
        loin = np.minimum(loin, np.hypot((U - u) * large, (V_ - v) * haut) - r * (1 + 0.25 * np.sin(3 * a + p[3] + i) + 0.15 * np.sin(7 * a + p[4] + 2 * i)))
    P = S(U, V_)
    N = unit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)))
    q = np.clip(loin / fin, 0, 1)[..., None]
    C = np.asarray(teinte(champ)) * np.ones(P.shape)
    if fonce is not None:
        C = C * np.asarray(fonce(U, V_))[..., None]
    if brule is not None:
        C = C * q + np.asarray(teinte(brule)) * (1 - q)
    i, j = np.meshgrid(np.arange(n[0] - 1), np.arange(n[1] - 1), indexing='ij')
    garde = (loin[i, j] + loin[i + 1, j] + loin[i, j + 1] + loin[i + 1, j + 1]) > 0
    o = (i * n[1] + j)[garde]
    f = np.concatenate([np.stack([o, o + 1, o + n[1]], 1), np.stack([o + 1, o + n[1] + 1, o + n[1]], 1)])
    uv = np.stack([U * large, V_ * haut], -1) / np.asarray(TILE[mat])
    b.add(mat, P.reshape(-1, 3), f, uv.reshape(-1, 2), C.reshape(-1, 3), N.reshape(-1, 3))
    if dos is not None:
        b.add(mat, (P - N * dos).reshape(-1, 3), f[:, ::-1], uv.reshape(-1, 2), 0.75 * C.reshape(-1, 3), -N.reshape(-1, 3))
    return b


def boite(b, mat, at, size, tint, rot=None):
    """Une simple boîte, aux arêtes vives (12 triangles) : ce qui bouche les vides derrière les pierres."""
    h = np.asarray(size, float) / 2
    r = np.eye(3) if rot is None else np.asarray(rot, float)
    at = np.asarray(at, float)
    for a in range(3):
        for s in (-1, 1):
            n = np.zeros(3)
            n[a] = s
            u = np.zeros(3)
            u[(a + 1) % 3] = 1
            v = np.cross(n, u)
            q = [n * h[a] + (i * u + j * v) * h for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            quad(b, mat, *[at + r @ p for p in q], tint)
    return b


def dallage(b, x0, x1, z0, z1, rng, rang=0.62, long=(0.55, 1.05), mat='taille', tint=CALCAIRE, y=0.035, manque=0.12, garde=None, chanfrein=0.022, joint=0.030, jeu=0.012, choix=None, spread=0.09, terre=(0.50, 0.44, 0.38)):
    """Un sol de dalles usées : il en manque, d'autres se sont enfoncées. garde(x, z) : où il y en a ; choix(x, z, rng) : leur teinte."""
    n = max(1, int(round((z1 - z0) / rang)))
    h = (z1 - z0) / n
    R, C, D_ = [], [], []
    for r in range(n):
        cut = [0.0]
        while (x1 - x0) - cut[-1] > long[1]:
            cut.append(cut[-1] + rng.uniform(*long))
        if len(cut) > 1 and (x1 - x0) - cut[-1] < 0.5 * long[0]:
            cut.pop()
        cut.append(x1 - x0)
        for a, e in zip(cut[:-1], cut[1:]):
            x, z = x0 + (a + e) / 2, z1 - (r + 0.5) * h
            if rng.random() < manque or (garde and not garde(x, z)):
                continue
            R.append((a, e, r * h, (r + 1) * h))
            C.append(choix(x, z, rng) if choix else tints(rng, tint, spread, 0.014))
            D_.append(y + rng.uniform(-0.016, 0.012))
    at = lambda s, q, k: np.stack([x0 + np.asarray(s, float), np.broadcast_to(np.asarray(k, float), np.shape(s)), z1 - np.asarray(q, float)], -1)
    if terre is not None:
        sol_de_terre(b, x0, x1, z0, z1, rng, terre, 0.012)
    return paves(b, at, R, D_, chanfrein, mat, np.array(C).reshape(-1, 3), rng, joint, -0.02, 0.35, jeu)


def sol_de_terre(b, x0, x1, z0, z1, rng, tint=(0.50, 0.44, 0.38), y=0.012, pas=0.45):
    """La terre entre les dalles."""
    X_, Z_ = np.linspace(x0, x1, max(2, int((x1 - x0) / pas))), np.linspace(z1, z0, max(2, int((z1 - z0) / pas)))
    P = np.stack(np.meshgrid(X_, Z_, indexing='ij'), -1)
    P = np.stack([P[..., 0], np.full(P.shape[:2], y), P[..., 1]], -1)
    k = 1 + 0.16 * wave(P * (1, 0, 1), 1.6, 5)[..., None]
    return grid(b, 'terre', P, P[..., [0, 2]] / np.asarray(TILE['terre']), np.clip(np.asarray(teinte(tint)) * k, 0, 1), np.broadcast_to(UP, P.shape), np.dot(np.cross(P[0, 1] - P[0, 0], P[1, 0] - P[0, 0]), UP) >= 0)


def eboulis(b, rng, zones, tint, mat='roc', taille=(0.12, 0.34), choix=None, enfonce=0.35, chanfrein=0.16):
    """Des pierres tombées au pied des murs. zones : [(x, z, rayon, combien)]."""
    for x, z, r, n in zones:
        for _ in range(n):
            a, q = rng.uniform(0, 2 * np.pi), r * math.sqrt(rng.random())
            k = rng.uniform(*taille) * (1.15 - 0.5 * q / max(r, 1e-6))
            s = np.array((k * rng.uniform(0.95, 1.7), k * rng.uniform(0.55, 0.85), k * rng.uniform(0.7, 1.1)))
            m, c = (mat, tints(rng, tint, 0.12, 0.012)) if choix is None else choix(rng)
            block(b, m, (x + math.sin(a) * q, s[1] * (0.5 - enfonce * rng.random()), z + math.cos(a) * q), s, c, turn(rng.uniform(0, 360), rng.uniform(-16, 16), rng.uniform(-16, 16)), k * chanfrein, k * 0.07, rng, 0.45)
    return b


def monceau(b, x0, x1, z0, z1, haut, rng, tint, mat='roc', terre=(0.48, 0.44, 0.40), n=70, taille=(0.16, 0.38), choix=None, bord=0.12):
    """Le tas de pierres qui remplit un bloc « rubble » du jeu. Rend dessus(x, z)."""
    cx, cz, rx, rz = (x0 + x1) / 2, (z0 + z1) / 2, (x1 - x0) / 2 + bord, (z1 - z0) / 2 + bord
    p = rng.uniform(0, 6.28, 3)

    def dessus(x, z):
        u, v = (np.asarray(x, float) - cx) / rx, (np.asarray(z, float) - cz) / rz
        q = np.clip(1 - np.abs(u) ** 3.2 - np.abs(v) ** 3.2, 0, 1)
        return (haut - 0.10) * q ** 0.55 * (0.93 + 0.07 * np.sin(5 * u + p[0]) * np.sin(4 * v + p[1]))
    U, V_ = np.meshgrid(np.linspace(-1, 1, 15), np.linspace(1, -1, 13), indexing='ij')
    X_, Z_ = cx + U * rx, cz + V_ * rz
    P = np.stack([X_, dessus(X_, Z_) - 0.03, Z_], -1)
    N = unit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)))
    N = N * np.sign(N[..., 1:2] + 1e-9)
    grid(b, 'terre', P, P[..., [0, 2]] / np.asarray(TILE['terre']), np.broadcast_to(teinte(terre), P.shape), N, np.dot(np.cross(P[7, 7] - P[7, 6], P[8, 6] - P[7, 6]), UP) >= 0)
    for i in range(n):
        u, v = rng.uniform(-1, 1, 2) * 0.98
        x, z = cx + u * rx, cz + v * rz
        k = rng.uniform(*taille) * (1.1 if i < n * 0.4 else 0.75)
        e = 0.05
        g = np.array((-(dessus(x + e, z) - dessus(x - e, z)) / (2 * e), 1.0, -(dessus(x, z + e) - dessus(x, z - e)) / (2 * e)))
        up = unit(0.55 * unit(g) + 0.45 * UP + rng.normal(0, 0.16, 3))
        a = unit(np.cross(up, rng.normal(size=3)))
        rot = np.stack([a, up, np.cross(a, up)], 1)
        s = np.array((k * rng.uniform(1.0, 1.7), k * rng.uniform(0.55, 0.85), k * rng.uniform(0.7, 1.1)))
        m, c = (mat, tints(rng, tint, 0.13, 0.012)) if choix is None else choix(rng)
        block(b, m, np.array((x, float(dessus(x, z)), z)) + up * s[1] * rng.uniform(-0.18, 0.22), s, c, rot, k * 0.16, k * 0.07, rng, 0.45)
    return dessus


def galets(b, centre, R, rng, motif, pas=0.098):
    """Un rond de galets couchés dans la terre. motif(u, t) : la teinte de chacun, u du centre (0) au bord (1), t : l'angle."""
    cx, cz = centre
    a = np.linspace(0, 2 * np.pi, 49)
    P = np.vstack([[(cx, 0.030, cz)], np.stack([cx + np.sin(a) * (R + 0.05), 0 * a + 0.030, cz + np.cos(a) * (R + 0.05)], 1)])
    b.add('terre', P, [(0, i, i + 1) for i in range(1, 49)], P[:, [0, 2]], (0.80, 0.77, 0.71), np.broadcast_to(UP, P.shape))
    for i in range(int(R / pas) + 1):
        q = i * pas
        m = max(1, int(round(2 * np.pi * q / pas)))
        for j in range(m):
            t = 2 * np.pi * (j + 0.5 * (i % 2)) / m
            if q > R * 0.97 or rng.random() < 0.05:
                continue
            c = motif(q / R, t)
            k = pas * rng.uniform(0.94, 1.08)
            boule(b, 'lisse', (cx + math.sin(t) * q, 0.034, cz + math.cos(t) * q), k / 2, tints(rng, c, 0.10, 0.012), 6, 3, 0.55)
    return b
