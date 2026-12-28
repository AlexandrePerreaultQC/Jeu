"""Falaises de la montagne du dragon (lieu 47) : roche en gradins, orgues de basalte, neige posée sur les replats.

Le relief du jeu a un point tous les 4 m : ses falaises sont lisses. Ici, elles se couvrent de blocs debout
(cellules de Voronoï, ou hexagones pour le basalte). Le plus haut de deux voisins montre seul sa face : rien
n'est dessiné deux fois, et rien n'entre sur le sentier, le plateau ou la placette, où l'on joue.
"""
import numpy as np
from scipy.spatial import Voronoi, cKDTree

from chantier import TILE, UP, Bag, grid, mix, step, tints, unit
from montagne import COURT, PLATEAU, RAMP_HALF

ROCK = np.array((0.80, 0.81, 0.85))
WARM = np.array((0.86, 0.80, 0.72))                   # veines ocre
SNOW = np.array((0.95, 0.97, 1.0))
MOSS = np.array((0.56, 0.62, 0.42))


def wave(p, size, seed=0):
    """Bruit doux (somme d'ondes), entre -1 et 1 environ."""
    rng = np.random.default_rng(seed)
    out = 0
    for _ in range(6):
        w = unit(rng.normal(size=3)) * 2 * np.pi / (size * rng.uniform(0.55, 1.6))
        out = out + np.sin(p @ w + rng.uniform(0, 6.3) + 1.2 * np.sin(p @ w[[1, 2, 0]] * 0.7))
    return out / 2.9


class Cliffs:
    """Cellules debout sur les pentes raides. size : largeur moyenne d'un bloc ; uneven : écart entre petits et gros ;
    follow : part de la pente que suit le dessus des blocs (peu : gradins, beaucoup : dalles couchées) ;
    hexes : colonnes de basalte, dont les têtes s'alignent par bouquets de clump mètres."""

    def __init__(self, M, size, seed, reach=96.0, steep=0.95, gap=0.35, rim=0.4, uneven=0.45, follow=(0.25, 0.85), hexes=False, clump=8.0, skip=None):
        self.M, self.size, self.hexes = M, size, hexes
        self.rng = rng = np.random.default_rng(seed)
        self.w, self.rim = RAMP_HALF + gap, PLATEAU + rim
        if hexes:
            a = np.arange(-reach, reach, size)
            b = np.arange(-reach, reach, size * np.sqrt(3) / 2)
            gx, gz = np.meshgrid(a, b)
            gx = gx + size / 2 * (np.arange(len(b)) % 2)[:, None]
            p = np.stack([gx.ravel(), gz.ravel()], 1) + rng.normal(0, size * 0.015, (gx.size, 2))
            empty = self.hollow(p, size * 0.40)
        else:
            edge, flag = self._borders(size * 0.85)
            g = self._scatter(edge, size, uneven, reach)
            p = np.vstack([edge, g])
            empty = np.concatenate([~flag, self.hollow(g)])
        far = np.linalg.norm(p, axis=1)
        vor = Voronoi(p)
        self.p, self.vor = p, vor
        at = np.clip(vor.vertices, -reach * 1.2, reach * 1.2)
        self.at, self.gv = at, M.first(at[:, 0], at[:, 1])
        self.poly = [np.array([k for k in vor.regions[r] if k >= 0]) for r in vor.point_region]
        self.ground = M.first(p[:, 0], p[:, 1])
        e = 1.8
        grad = np.stack([M.first(p[:, 0] + e, p[:, 1]) - M.first(p[:, 0] - e, p[:, 1]), M.first(p[:, 0], p[:, 1] + e) - M.first(p[:, 0], p[:, 1] - e)], 1) / (2 * e)
        slope = np.linalg.norm(grad, axis=1)
        drop = np.array([np.ptp(self.gv[k]) if len(k) else 0 for k in self.poly])
        s, a = M.locate(p[:, 0], p[:, 1])
        zone = (far < 66) | ((s >= 0) & (a > 0) & (a < 26)) | (np.linalg.norm(p - M.court, axis=1) < COURT + 14)
        rock = ~empty & zone & (far < reach - size * 1.5) & ((slope > steep) | (drop > steep * size * 1.1))
        if skip is not None:
            rock &= ~skip(p[:, 0], p[:, 1])
        near = {}
        for (i, j), (q, r) in zip(vor.ridge_points, vor.ridge_vertices):
            if q >= 0 and r >= 0:
                near.setdefault(i, []).append((j, q, r)), near.setdefault(j, []).append((i, q, r))
        self.near = near
        border = np.array([any(empty[j] for j, _, _ in near.get(i, ())) for i in range(len(p))])
        rock |= border & ~empty & zone & (np.abs(self.ground - np.where(s >= 0, M.path_y(s), 1e3)) > 1.2) & (s > 4) & (np.abs(a) < self.w + size)
        for _ in range(2):                                                                # pas de trou au milieu des blocs
            rock |= ~empty & zone & np.array([len(near.get(i, ())) > 0 and np.mean([rock[j] or empty[j] for j, _, _ in near[i]]) > 0.62 and any(rock[j] for j, _, _ in near[i]) for i in range(len(p))])
        self.empty, self.rock, self.s, self.a = empty, rock, s, a
        # Le terrain sous chaque bloc, tous les mètres : rien ne doit dépasser.
        fine = np.stack(np.meshgrid(np.arange(-reach, reach, 1.0), np.arange(-reach, reach, 1.0)), -1).reshape(-1, 2)
        _, who = cKDTree(p).query(fine)
        order = np.argsort(who, kind='stable')
        cut = np.searchsorted(who[order], np.arange(len(p) + 1))
        self.under = [np.vstack([at[self.poly[i]], fine[order[cut[i]:cut[i + 1]]]]) if rock[i] else np.zeros((0, 2)) for i in range(len(p))]
        rest = lambda q: np.maximum(M.first(q[:, 0], q[:, 1]), M.ground(q[:, 0], q[:, 1]))
        peak = np.array([rest(q).max() if len(q) else 0 for q in self.under])
        # Le dessus de chaque bloc : un plan qui suit plus ou moins la pente, jamais sous le terrain.
        self.lip = (s >= 0) & (a > 0) & (a < self.w + size * 1.1) & (peak < M.path_y(s) + 3.2)
        self.crown = rock & ~self.lip & (far < self.rim + size * 0.9)
        wild = np.array([any(not rock[j] and not empty[j] for j, _, _ in near.get(i, ())) for i in range(len(p))])      # au bord du terrain nu : on s'y fond
        f = rng.uniform(*follow, len(p)) if not hexes else np.zeros(len(p))
        f = np.where(wild & (not hexes), np.maximum(f, 0.9), f)
        self.tilt = f
        self.g = grad * f[:, None] * np.minimum(1, 1.7 / np.maximum(slope, 1e-6))[:, None] + (0 if hexes else 1) * rng.normal(0, 0.12, (len(p), 2))
        self.kerb = rng.uniform(-0.10, 0.55, len(p)) if not hexes else rng.uniform(0.35, 1.5, len(p))
        self.h = np.zeros(len(p))
        for i in np.nonzero(rock)[0]:
            q = self.under[i]
            self.h[i] = (rest(q) - (q - p[i]) @ self.g[i]).max()
        if hexes:
            self._clumps(clump)

    def _clumps(self, clump):
        """Orgues : les colonnes d'un même bouquet s'arrêtent à la même hauteur, à quelques pouces près."""
        rng, rock = self.rng, self.rock
        n = int(192 / clump)
        c = (np.stack(np.meshgrid(np.arange(n), np.arange(n)), -1).reshape(-1, 2) + rng.uniform(0.1, 0.9, (n * n, 2))) * clump - 96
        _, who = cKDTree(c).query(self.p)
        for k in np.unique(who[rock]):
            m = rock & (who == k)
            level = np.quantile(self.h[m], 0.72)
            self.h[m] = np.maximum(self.h[m], level) + rng.normal(0, 0.28, m.sum()) + np.where(rng.random(m.sum()) < 0.07, rng.uniform(0.8, 2.6, m.sum()), 0)

    def _scatter(self, edge, size, uneven, reach):
        """Points semés, serrés ou espacés par grandes plages : gros contreforts et petits éclats."""
        rng = self.rng
        n = int((2 * reach / size) ** 2 * 7)
        q = rng.uniform(-reach, reach, (n, 2))
        k = wave(np.stack([q[:, 0], 0 * q[:, 0], q[:, 1]], 1), 26.0, 71)
        r = size * np.exp(uneven * k)
        far, _ = cKDTree(edge).query(q)
        out, rad = np.empty((n, 2)), np.empty(n)
        m = 0
        for i in np.nonzero(far > 0.72 * np.minimum(r, size * 1.3))[0]:
            if m and (np.hypot(out[:m, 0] - q[i, 0], out[:m, 1] - q[i, 1]) < 0.5 * (rad[:m] + r[i])).any():
                continue
            out[m], rad[m] = q[i], r[i]
            m += 1
        return out[:m]

    def tops(self, i, q):
        """Hauteur du dessus du bloc i aux points q."""
        M = self.M
        if self.lip[i]:
            if self.hexes:
                return np.full(len(q), float(M.path_y(self.s[i])) + self.kerb[i])
            s, a = M.locate(q[:, 0], q[:, 1])
            return M.path_y(np.where(s < 0, self.s[i], s)) + self.kerb[i] - np.maximum(a - self.w, 0) * self.tilt[i] * 1.5
        flat = self.h[i] + (q - self.p[i]) @ self.g[i]
        if self.crown[i]:
            return np.minimum(flat, M.top + self.kerb[i] * 1.3 - np.maximum(np.linalg.norm(q, axis=1) - self.rim, 0) * self.tilt[i] * 1.5)
        return flat

    def shelf(self, q, y, jitter=0.12):
        """Taille un replat à la hauteur y sous les points q (n, 2)."""
        _, who = cKDTree(self.p).query(np.asarray(q, float))
        k = np.unique(who)
        k = k[~self.empty[k]]
        self.rock[k], self.lip[k], self.crown[k] = True, False, False
        self.g[k], self.tilt[k], self.h[k] = 0, 0, y - self.rng.uniform(0, jitter, len(k))

    def surface(self, q):
        """Hauteur de la roche construite (ou du sentier, ou du sol) aux points q (n, 2)."""
        q = np.asarray(q, float)
        s, a = self.M.locate(q[:, 0], q[:, 1])
        y = np.where((s >= 0) & (np.abs(a) < self.w), self.M.path_y(np.maximum(s, 0)), self.M.first(q[:, 0], q[:, 1]))
        _, who = cKDTree(self.p).query(q)
        for i in np.unique(who):
            if self.rock[i]:
                y[who == i] = self.tops(i, q[who == i])
        return y

    def hollow(self, p, more=0.0):
        """Là où l'on joue : sentier, plateau, placette."""
        s, a = self.M.locate(p[:, 0], p[:, 1])
        return ((s >= 0) & (np.abs(a) < self.w + more)) | (np.linalg.norm(p, axis=1) < self.rim + more) | (np.linalg.norm(p - self.M.court, axis=1) < COURT + 0.4 + more)

    def _borders(self, size):
        """Paires de points de part et d'autre des bords : la limite entre deux cellules tombe pile sur le bord."""
        M, e, step_ = self.M, size * 0.40, size * 0.82
        P, F = [], []
        s = np.arange(-2, M.foot + 1, step_)
        for side in (-1, 1):
            for q, rock in ((self.w - e, False), (self.w + e, True)):
                P.append(M.path(s, side * q)), F.append(np.full(len(s), rock))
        for c, r in ((np.zeros(2), self.rim), (M.court, COURT + 0.4)):
            a = np.arange(0, 2 * np.pi, step_ / r)
            for q, rock in ((r - e, False), (r + e, True)):
                P.append(c + q * np.stack([np.cos(a), np.sin(a)], 1)), F.append(np.full(len(a), rock))
        P, F = np.vstack(P), np.concatenate(F)
        F &= ~self.hollow(P, -0.02)
        keep = np.ones(len(P), bool)
        for i, j in sorted(cKDTree(P).query_pairs(size * 0.5)):                         # deux bords qui se croisent : on garde le premier
            if keep[i] and keep[j] and F[i] == F[j]:
                keep[j] = False
        return P[keep], F[keep]

    # --- Les faces ------------------------------------------------------------------------------------------

    def _warp(self, p, mid, rough):
        """Usure de la roche : strates, bosses, fissures ; ne dépend que du point et du bloc, donc sans fente aux arêtes."""
        if rough <= 0:
            return p
        way = unit((p - mid) * (1, 0, 1))
        y = p[..., 1]
        beds = np.abs(((y + 0.7 * wave(p * (1, 0, 1), 11.0, 3)) / 2.3) % 2 - 1) - 0.5
        push = rough * (0.42 * beds + 0.42 * wave(p, 3.4, 5) + 0.16 * wave(p, 1.2, 6)) + 0.045 * (mid[1] - y)
        return p + way * push[..., None] + rough * 0.14 * np.stack([wave(p, 1.7, 7), 0.6 * wave(p, 1.5, 8), wave(p, 1.6, 9)], -1)

    def _line(self, i, a, b, cols, bevel):
        """Arête du haut du bloc i, de a vers b, coins adoucis ; et les points nets, au sol. Une colonne de basalte garde
        ses coins (sinon on verrait le terrain entre deux) : ce sont ses faces qui avancent."""
        q = a + (b - a) * cols[:, None]
        r = q.copy()
        if self.hexes:
            r[1:-1] += unit((a + b) / 2 - self.p[i]) * bevel
        else:
            r[[0, -1]] += unit(self.p[i] - q[[0, -1]]) * bevel
        y = self.tops(i, q)
        return np.stack([r[:, 0], y, r[:, 1]], 1), q

    def _under(self, q, n):
        """Le sol au pied d'une paroi, jusqu'à 3 m devant elle."""
        return np.min([self.M.ground(q[:, 0] + n[0] * d, q[:, 1] + n[1] * d) for d in (0.0, 1.2, 3.0)], 0)

    def build(self, bags, mat='falaise', base=ROCK, rough=0.55, tile=1.25, snow=(72.0, 104.0), thick=0.45, bevel=0.16, paint=None, ledges=0.0, bottom=0.6, other=None, moss=True, kerbs=False):
        """Range les blocs dans des sacs par secteur : bags(secteur) -> Bag. snow : altitudes où la neige commence et où elle couvre tout.
        other(milieu, hauteur, tirage) -> (matière, teinte) pour les blocs d'une autre matière (glace), sinon None ;
        moss : mousse sur la roche basse ; kerbs : les blocs du bord du sentier sont toujours enneigés."""
        rng, common = self.rng, (mat, base)
        count = 0
        for i in np.nonzero(self.rock)[0]:
            c = self.p[i]
            mid = np.array((c[0], float(self.tops(i, c[None])[0]), c[1]))
            top = mid[1]
            bag = bags(int((np.arctan2(c[1], c[0]) + np.pi) / (2 * np.pi) * 11.999))
            mat, base = (other(c, top, rng) if other is not None else None) or common
            tone = np.asarray(base) * rng.normal(1, 0.07) * (1 + rng.normal(0, 0.02, 3))
            if paint is not None:
                tone = paint(tone, c, top, rng)
            edges = []
            for j, a, b in self.near.get(i, ()):                                         # vu de dehors, A est à gauche
                A, B = self.at[a], self.at[b]
                if (A[0] - c[0]) * (B[1] - c[1]) - (A[1] - c[1]) * (B[0] - c[0]) > 0:
                    A, B = B, A
                edges.append((np.arctan2(*(A + B - 2 * c)[::-1]), j, A, B))
            edges.sort(key=lambda q: -q[0])
            cover = np.clip((top + 7 * np.sin(c[0] * 0.13) + 5 * np.sin(c[1] * 0.17 + 1) - snow[0]) / (snow[1] - snow[0]), 0, 1)
            lean = np.linalg.norm(self.g[i]) if not (self.lip[i] or self.crown[i]) else 0.3
            white = rng.random() < cover * 1.25 * (1 - 0.8 * step(0.9, 1.5, lean)) or (kerbs and self.lip[i])
            ring, drift = [], []
            for _, j, A, B in edges:
                L = np.linalg.norm(B - A)
                if L < 0.02:
                    continue
                if self.hexes:
                    cols = np.array((0.0, 0.10, 0.90, 1.0))
                else:
                    n = max(1, int(round((L - 0.5) / (tile * 1.15))))
                    k = min(0.24, 0.30 / L)
                    cols = np.concatenate([[0], np.linspace(k, 1 - k, n + 1), [1]]) if L > 0.7 else np.array((0.0, 0.5, 1.0))
                line, q = self._line(i, A, B, cols, bevel)
                n = unit((A + B) / 2 - c)
                if self.rock[j]:
                    below = self.tops(j, q)
                    low = below - bottom
                else:
                    below = self._under(q, n)
                    low = below - 1.0
                last = 1 if self.hexes else -1                                            # les coins suffisent à la tête d'une colonne
                ring.append(line[:last]), drift.append((self.rock[j] and True) & (below[:last] > line[:last, 1] + 0.4))
                if (line[:, 1] - below).max() < 0.10:
                    continue
                low = np.minimum(low, line[:, 1] - 0.05)
                H = (line[:, 1] - low).max()
                if self.hexes:
                    deep = np.array((0, 0.10, H)) if H < 7 else np.array((0, 0.10, H * 0.5, H))
                else:
                    m = int(np.ceil((H - 0.28) / tile)) + 1
                    deep = np.concatenate([[0, 0.28], 0.28 + tile * np.arange(1, m)])
                P = np.repeat(line[:, None], len(deep), 1)
                P[..., 1] = np.maximum(line[:, 1:2] - deep[None], low[:, None])
                P[:, 0] += (unit(mid - P[:, 0]) * (1, 0, 1)) * bevel * 0.9                    # arête du haut cassée
                y = P[..., 1].copy()
                P = self._warp(P, mid, rough)
                f = np.stack([np.gradient(P, axis=0), np.gradient(P, axis=1)])
                N = unit(np.cross(f[1], f[0]))
                shade = 1 + 0.10 * wave(P, 4.5, 11) + 0.05 * np.sign(np.sin(y * 2.2 + wave(P * (1, 0, 1), 9.0, 12) * 2))
                shade[:, 0] *= 1.10
                shade[[1, -2]] *= 1.05
                shade *= mix(1.0, 0.72, np.clip((below[:, None] + 1.1 - y) / 1.6, 0, 1))
                col = tone * shade[..., None]
                if not self.hexes and mat == common[0]:
                    col = mix(col, col * WARM / ROCK, (0.75 * step(0.15, 0.8, wave(P * (0.5, 1.6, 0.5), 6.0, 13)))[..., None])
                    if moss:
                        col = mix(col, col * MOSS / ROCK, (0.8 * step(-0.2, 0.8, wave(P, 5.0, 14)) * step(92, 62, y))[..., None])
                su = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
                o = rng.random(2) * (1, 0 if self.hexes else 1)
                if mat == 'basalte':                                                      # les fissures longues suivent la colonne
                    uv = np.stack([-y / TILE[mat][0], np.broadcast_to(su[:, None] / TILE[mat][1], y.shape)], -1) + o[::-1]
                else:
                    uv = np.stack([np.broadcast_to(su[:, None] / TILE[mat][0], y.shape), -y / TILE[mat][1]], -1) + o
                grid(bag, mat, P, uv, np.clip(col, 0, 1), N)
                count += 1
                if ledges and H > 3.2 and cover > 0.15 and not self.hexes:
                    self._ledges(bag, P, N, rng, ledges * cover)
            if len(ring) > 2:
                self._cap(bag, np.vstack(ring), np.concatenate(drift), mid, tone, white, thick * (0.55 + 0.75 * cover), rng, mat, rough, bevel, moss)
        print('  falaises : %d blocs, %d faces' % (self.rock.sum(), count))
        return self

    def _ledges(self, bag, P, N, rng, chance):
        """Neige retenue par une strate, au milieu d'une paroi."""
        nu, nv = P.shape[:2]
        for k in range(2, nv - 1):
            if rng.random() > chance * 0.55 or nu < 3:
                continue
            a = rng.integers(0, max(1, nu - 2))
            b = rng.integers(a + 2, nu) if a + 2 < nu else nu - 1
            q, n = P[a:b + 1, k], unit(N[a:b + 1, k] * (1, 0, 1))
            t = np.sin(np.linspace(0.12, np.pi - 0.12, len(q)))[:, None] * rng.uniform(0.7, 1.3)
            S = np.stack([q + UP * 0.30 * t - n * 0.04, q + UP * 0.08 * t + n * 0.22 * t, q - UP * 0.10 * t + n * 0.02], 1)
            f = np.stack([np.gradient(S, axis=0), np.gradient(S, axis=1)])
            uv = np.stack([S[..., 0] + S[..., 2], S[..., 1]], -1) / 4.0
            grid(bag, 'neige', S, uv, SNOW, unit(unit(np.cross(f[1], f[0])) + UP * 0.6))

    def _cap(self, bag, ring, drift, mid, tone, white, thick, rng, mat, rough, bevel, moss=True):
        """Dessus d'un bloc : neige bombée qui déborde, ou roche nue moussue."""
        n = len(ring)
        r = self._warp(ring + unit(mid - ring) * (1, 0, 1) * bevel * 0.9, mid, rough)
        out = unit((ring - mid) * (1, 0, 1))
        core = r.mean(0)
        if white:
            sag = rng.uniform(0.10, 0.42, n) * (0.6 + thick)
            a = r + out * np.where(drift, -0.05, 0.10)[:, None] - UP * np.where(drift, -0.1, sag)[:, None]
            b = r + out * np.where(drift, 0.05, 0.13)[:, None] + UP * (thick * np.where(drift, 1.35, 0.30))[:, None]
            c = r + (core - r) * 0.30 + UP * (thick * np.where(drift, 1.15, 0.86))[:, None]
            rows, mat_, tint = [a, b, c], 'neige', SNOW
            peak = core + UP * thick * rng.uniform(0.9, 1.25)
        else:
            a = r
            b = r + (core - r) * 0.16 + UP * 0.10
            rows, mat_, tint = [a, b], mat, np.clip(np.asarray(tone) * (MOSS / ROCK if moss and mat == 'falaise' and rng.random() < 0.5 and mid[1] < 100 else 1.0) * 1.08, 0, 1)
            peak = core + UP * rng.uniform(0.06, 0.24)
        v = np.vstack(rows + [peak[None]])
        k = np.arange(n)
        m = np.roll(k, -1)
        F = [np.concatenate([np.stack([k + q * n, k + (q + 1) * n, m + q * n], 1), np.stack([m + q * n, k + (q + 1) * n, m + (q + 1) * n], 1)]) for q in range(len(rows) - 1)]
        F.append(np.stack([k + (len(rows) - 1) * n, np.full(n, len(rows) * n), m + (len(rows) - 1) * n], 1))
        F = np.vstack(F)
        face = np.cross(v[F[:, 1]] - v[F[:, 0]], v[F[:, 2]] - v[F[:, 0]])
        if face[:, 1].sum() < 0:
            F = F[:, ::-1]
        uv = v[:, [0, 2]] / TILE[mat_][0] + rng.random(2)
        bag.add(mat_, v, F, uv, tint, smooth=True)
