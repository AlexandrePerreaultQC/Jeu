"""Verre volcanique taillé : éclats enlevés à la masse, lames de silex, peinture de l'obsidienne.

Un éclat est un coup de sphère dans le volume : il laisse un creux lisse à arêtes vives, comme sur
une pointe de flèche. On garde la liste des éclats, car la peinture y suit les ondes parties du
point frappé et y pose des reflets d'un seul tenant.
"""
import math
import random

import numpy as np

import coulee as G
import opus_lib as L

F = np.float32
CRIMSON = ((20, 4, 9), (116, 8, 20), (232, 34, 36), (255, 164, 108))      # lave vue à travers le verre
SKY, DUSK = L.unit((-0.42, 0.74, -0.52)), L.unit((0.80, 0.22, -0.42))       # d'où viennent les deux reflets peints


class Flakes:
    """Éclats enlevés à un volume."""

    def __init__(self, seed=1):
        self.g = random.Random(seed)
        self.spots = []                                                     # (centre, rayon, impact, portée)

    def bite(self, f, p, n, r, deep, soft=0.0008):
        """Enlève un éclat de rayon r, profond de deep, au point p de normale n."""
        p, n = np.asarray(p, float), L.unit(n)
        c = p + n * (r - deep)
        f.ell(c, (r, r, r), soft, None, 'cut')
        reach = math.sqrt(max(2 * r * deep - deep * deep, 1e-6))
        way = L.unit(np.cross(n, (self.g.uniform(-1, 1), self.g.uniform(-1, 1), self.g.uniform(-1, 1))))
        self.spots.append((c, r, p + way * reach * 0.95, reach))

    def knap(self, f, count, lo, hi, r=(0.08, 0.18), deep=(0.010, 0.024), skip=None, soft=0.0008, smooth=0.02):
        """Éclats au hasard sur la peau comprise dans la boîte lo-hi."""
        g, done = self.g, 0
        for _ in range(count * 6):
            if done >= count:
                break
            p = f.settle(np.array([[g.uniform(a, b) for a, b in zip(lo, hi)]]), 0.0, 14)[0]
            if abs(float(f.value(p[None])[0])) > 0.004 or (skip is not None and skip(p)):
                continue
            n = f.normal(p[None], smooth)[0].astype(float)
            if not np.linalg.norm(n) > 0.5:
                continue
            self.bite(f, p, n, g.uniform(*r), g.uniform(*deep), soft)
            done += 1

    def blade(self, f, points, width, thick, face, chips=5, shape=((0, 0.70), (0.30, 1.0), (0.70, 0.66), (1.0, 0.05)), n=22, k=0.006, bites=1.0):
        """Lame à deux tranchants le long de points ; face : direction du plat. Retouchée sur ses bords."""
        P = L.spline(np.asarray(points, float), n)
        s = np.linspace(0, 1, n)
        w = width * np.interp(s, *np.array(shape).T)
        face = L.unit(face)
        T_, N, D = L.frames(P, face)
        f.path(P, w, k, n * 2, flat=(face, thick / width))
        g = self.g
        for side in (-1, 1):
            for out in (-1, 1):
                for m in range(chips):
                    q = (m + 0.5 + g.uniform(-0.25, 0.25)) / chips * 0.94
                    i = min(int(q * (n - 1)), n - 1)
                    r = w[i] * g.uniform(0.95, 1.35)
                    if r < 0.010:
                        continue
                    e = P[i] + D[i] * side * w[i] * 0.82 + N[i] * out * w[i] * thick / width * 0.52
                    way = L.unit(N[i] * out * 0.86 + D[i] * side * 0.50)
                    self.bite(f, e, way, r, w[i] * thick / width * g.uniform(0.30, 0.52) * bites)
        return P

    def of(self, P, tol=0.0045):
        """Pour chaque point : numéro de son éclat (-1 : aucun) et distance au point frappé."""
        order = np.argsort(P[:, 1])
        Q = P[order]
        ys = Q[:, 1]
        err, who, far = np.full(len(P), tol, F), np.full(len(P), -1, np.int32), np.zeros(len(P), F)
        for j, (c, r, hit, reach) in enumerate(self.spots):
            mid = c + (hit - c) * 0.98
            y0, y1 = np.searchsorted(ys, (mid[1] - 2.4 * reach, mid[1] + 2.4 * reach))
            q = Q[y0:y1]
            m = np.nonzero((np.abs(q[:, 0] - F(mid[0])) < 2.4 * reach) & (np.abs(q[:, 2] - F(mid[2])) < 2.4 * reach))[0]
            if not len(m):
                continue
            e = np.abs(np.linalg.norm(q[m] - c.astype(F), axis=1) - F(r))
            i = m + y0
            ok = e < err[i]
            i = i[ok]
            err[i], who[i] = e[ok], j
            far[i] = np.linalg.norm(Q[i] - hit.astype(F), axis=1)
        a, b = np.empty_like(who), np.empty_like(far)
        a[order], b[order] = who, far
        return a, b


def obsidian(t, flakes=None, field=None, seed=0, sheen=1.0, thin=0.020, bright=1.0, colors=CRIMSON):
    """Obsidienne : noir profond, reflets nets, ondes de choc dans chaque éclat, bandes irisées,
    arêtes minces où la lumière du dedans passe en rouge. field : le volume, pour l'épaisseur."""
    P, N = t.P, t.N
    a = L.pmap(lambda p: L.fbm(p, 4.0, 3, seed + 1), P)
    b = L.pmap(lambda p: L.fbm(p, 22, 3, seed + 2), P)
    if flakes is not None and flakes.spots:
        who, far = flakes.of(P)
        tone = np.where(who >= 0, G.hashed(who.astype(F), 1.7, seed), 0.5).astype(F)
        hits = np.array([s[2] for s in flakes.spots], F)
        ray = L.unit(P - hits[np.maximum(who, 0)])
        wave = np.sin(far / F(0.0125) * F(math.tau) + 3 * tone + 2.2 * b) * np.exp(-far / F(0.11)) * (who >= 0)
    else:
        tone, ray, wave = np.full(len(P), 0.5, F), N, np.zeros(len(P), F)
    Q = L.unit(N + ray * (0.20 * wave * t.fine(0.006))[:, None] + 0.05 * np.stack([a, b, -a], 1))
    up, side = Q @ SKY.astype(F), Q @ DUSK.astype(F)
    c = L.mix((12, 10, 16), (40, 35, 52), np.clip(0.30 + 0.55 * a + 0.55 * (tone - 0.5) + 0.25 * up, 0, 1))
    warp = P[:, 1] * 0.8 + P[:, 0] * 0.35 + 0.10 * a + 0.02 * b                    # bandes de coulée
    band = np.sin(warp * 150 + 5 * tone)
    c = c * (1 + 0.16 * band * t.fine(0.02))[:, None]
    hue = np.mod(warp * 5.5 + 1.1 * up + 1.7 * tone, 1.0)
    tint = L.mix(L.mix((112, 40, 128), (34, 104, 132), L.step(0.0, 0.35, hue)), (150, 74, 70), L.step(0.45, 0.80, hue))
    tint = L.mix(tint, (112, 40, 128), L.step(0.88, 1.0, hue))
    c = L.mix(c, tint, L.step(0.05, 0.62, up) * L.step(1.0, 0.80, up) * 0.46 * sheen)
    c = L.mix(c, np.asarray((150, 160, 194), F) * bright, L.step(0.80, 0.93, up) * (0.34 + 0.40 * tone))
    c = L.mix(c, np.asarray((104, 88, 150), F) * bright, L.step(0.84, 0.95, side) * 0.42)
    c = L.mix(c, (206, 210, 228), L.step(70, 260, t.C1) * 0.52)                       # arêtes vives
    c = L.mix(c, (5, 4, 7), np.clip(L.step(-12, -120, t.C1) * 0.55 + L.step(0.62, 0.25, t.O) * 0.45, 0, 0.85))
    if field is not None and thin:
        deep = field.value(P - N * F(thin))
        k = L.step(-0.0085, 0.0080, deep)
        c = L.mix(c, L.mix((70, 6, 22), colors[2], k), k * 0.82)
        c = L.mix(c, (255, 116, 110), L.step(0.75, 1.0, k) * L.step(40, 200, t.C1) * 0.55)
    return c, 0.0007 * wave


def through(c, k, colors=CRIMSON):
    """Lave vue à travers le verre : k de 0 à 1."""
    k = np.clip(k, 0, 1)
    return L.mix(c, np.asarray(colors[1], F) * (0.55 + 0.9 * k)[:, None] + c * 0.55, k)


def crack_paint(t, c, lines, width=0.0042, halo=0.030, colors=CRIMSON, force=1.0):
    """Fêlures où passe la lave : trait clair, bords noirs, halo dans le verre."""
    import armurerie as R
    d = R.near_lines(t.P, lines, halo * 1.3)
    c = through(c, L.step(halo, width, d) * 0.75 * force, colors)
    return L.mix(c, G.heat(np.clip(0.62 + 0.36 * L.step(width, 0, d), 0, 1), colors), L.step(width * 1.2, width * 0.7, d))


# --- Peau de plaques taillées -------------------------------------------------------------------------------

class Mosaic:
    """Peau de verre : plaques taillées comme des pierres fines (facettes planes, chanfrein, tranche
    droite), posées sur un corps et séparées par des joints où la lave passe. Chaque plaque est
    l'intersection de quelques demi-espaces : arêtes parfaites et peu de triangles.
    gap : largeur des joints ; lift : épaisseur au centre ; sink : profondeur des tranches."""

    def __init__(self, seed=1, gap=0.013, lift=0.030, sink=0.030, tilt=0.20, facets=3, bevel=0.010):
        self.g = random.Random(seed)
        self.gap, self.lift, self.sink, self.tilt, self.facets, self.bevel = gap, lift, sink, tilt, facets, bevel
        self.C, self.N, self.real = [], [], []

    def add(self, p, n, real=True):
        """Pose un centre ; real=False : une place vide, où les plaques voisines s'arrêtent."""
        self.C.append(np.asarray(p, float))
        self.N.append(L.unit(n))
        self.real.append(real)

    def sow(self, f, count, lo, hi, space, skip=None, smooth=0.03):
        """Centres des plaques, au hasard sur la peau, à space mètres au moins les uns des autres."""
        g, near = self.g, 0
        for _ in range(count * 40):
            if near >= count:
                break
            p = f.settle(np.array([[g.uniform(a, b) for a, b in zip(lo, hi)]]), 0.0, 12)[0].astype(float)
            if abs(float(f.value(p[None])[0])) > 0.004 or (skip is not None and skip(p)):
                continue
            n = f.normal(p[None], smooth)[0].astype(float)
            if np.linalg.norm(n) < 0.5 or any(np.linalg.norm(p - c) < space and n @ m > -0.3 for c, m in zip(self.C, self.N)):
                continue
            self.add(p, n)
            near += 1

    def build(self, bag, mat, reach=0.16):
        """Taille les plaques et les range dans bag."""
        from scipy.spatial import ConvexHull, HalfspaceIntersection, cKDTree
        g = self.g
        self.C, self.N = np.array(self.C), np.array(self.N)
        M, H = [], []
        for n in self.N:
            u = L.unit(np.cross(n, (0.31, 0.77, 0.21)))
            v = np.cross(n, u)
            a0 = g.uniform(0, math.tau)
            for k in range(self.facets):
                a = a0 + math.tau * (k + g.uniform(-0.25, 0.25)) / self.facets
                M.append(L.unit(n + self.tilt * g.uniform(0.5, 1.5) * (math.cos(a) * u + math.sin(a) * v)))
                H.append(self.lift * g.uniform(0.80, 1.25))
        self.M = np.array(M, F).reshape(len(self.C), self.facets, 3)
        self.H = np.array(H, F).reshape(len(self.C), self.facets)
        self.tree = cKDTree(self.C)
        for i, (c, n) in enumerate(zip(self.C, self.N)):
            if not self.real[i]:
                continue
            m, h = self.M[i].astype(float), self.H[i].astype(float)
            half = [np.append(q, -(q @ c + e)) for q, e in zip(m, h)] + [np.append(-n, n @ c - self.sink)]
            u = L.unit(np.cross(n, (0.31, 0.77, 0.21)))
            v = np.cross(n, u)
            sides = [(math.cos(a) * u + math.sin(a) * v, reach * g.uniform(0.85, 1.0)) for a in np.arange(7) / 7 * math.tau]
            for k in self.tree.query_ball_point(c, reach * 2.4):
                o = self.C[k] - c
                ln = np.linalg.norm(o)
                if k != i and ln > 1e-6 and self.N[k] @ n > -0.25:
                    sides.append((o / ln, ln / 2 - self.gap / 2))
            for d, r in sides:
                half.append(np.append(d, -(d @ c + r)))
                t = L.unit(d - n * (d @ n))
                top = min((e - (q @ t) * r) / max(q @ n, 0.2) for q, e in zip(m, h))              # hauteur de la plaque à ce bord
                q = L.unit(t * 0.72 + n * 0.70)
                half.append(np.append(q, -(q @ (c + t * r + n * (top - self.bevel * g.uniform(0.6, 1.5))))))
            try:
                V_ = HalfspaceIntersection(np.array(half), c - n * 0.004).intersections
            except Exception:
                continue
            V_ = np.unique(np.round(V_, 5), axis=0)
            if len(V_) < 5:
                continue
            hull = ConvexHull(V_, qhull_options='QJ')
            mid = V_[hull.vertices].mean(0)
            faces = []
            for f in hull.simplices:
                a, b, e = V_[f]
                w = np.cross(b - a, e - a)
                ln = np.linalg.norm(w)
                if ln < 1e-9:
                    continue
                if w @ (a - mid) < 0:
                    f, w = f[::-1], -w
                if (w / ln) @ n > -0.85:                                              # le dessous ne se voit pas
                    faces.append(tuple(int(k) for k in f))
            o = V_ - c                                                               # dépliage : la plaque vue de dessus, tranches rabattues vers le dehors
            x, y, high = o @ u, o @ v, o @ n
            wide = 1 + (high.max() - high) / np.maximum(np.hypot(x, y), 1e-3)
            flat = np.stack([x * wide, y * wide], 1)
            bag.add(mat, V_, faces, flat[np.array(faces)].reshape(-1, 2))

    def read(self, P):
        """(plaque, distance au milieu du joint, hauteur au-dessus de la facette, facette)."""
        d, q = self.tree.query(P, k=2, workers=4)
        a, b = q[:, 0], q[:, 1]
        wall = (d[:, 1] ** 2 - d[:, 0] ** 2) / (2 * np.linalg.norm(self.C[a] - self.C[b], axis=1) + 1e-6)
        o = (P - self.C[a]).astype(F)
        h = np.einsum('ij,ikj->ik', o, self.M[a]) - self.H[a]
        j = h.argmax(1)
        return a, wall.astype(F), h.max(1), j


def tesserae(t, mosaic, seed=0, sheen=0.8, bright=1.0, colors=CRIMSON, hot=1.0):
    """Peinture des plaques : chaque facette a son reflet, ses ondes de choc et ses bords où passe la
    lumière du dedans ; la tranche rougeoie vers le bas."""
    P, N = t.P, t.N
    a, wall, top, j = mosaic.read(P)
    M_ = mosaic.M[a, j]
    flat = L.step(0.97, 0.995, (N * M_).sum(1))                                     # 1 : dessus ; 0 : chanfrein ou tranche
    key = (a * 7 + j).astype(F)
    tone, tone2 = G.hashed(key, 1.7, seed), G.hashed(key, 9.1, seed)
    n = L.pmap(lambda p: L.fbm(p, 5.0, 3, seed + 1), P)
    b = L.pmap(lambda p: L.fbm(p, 26, 3, seed + 2), P)
    o = P - mosaic.C[a].astype(F)
    u = L.unit(np.cross(M_, np.array([0.31, 0.77, 0.21], F)))
    v = np.cross(M_, u)
    ang = tone2 * F(math.tau)
    way = np.cos(ang)[:, None] * u + np.sin(ang)[:, None] * v                      # d'où est parti le coup
    q = o - way * F(0.085)
    far = np.linalg.norm(q, axis=1)
    wave = np.sin(far / F(0.0150) * F(math.tau) * (1 - far * 1.6) + 2.0 * b) * np.exp(-far / F(0.080))
    Q = L.unit(N + L.unit(q) * (0.12 * wave * t.fine(0.006) + 0.9 * (far - 0.085))[:, None] * flat[:, None])
    up, side = Q @ SKY.astype(F), Q @ DUSK.astype(F)
    c = L.mix((9, 8, 12), (38, 34, 47), np.clip(0.22 + 0.35 * n + 0.75 * (tone - 0.5) + 0.40 * up, 0, 1))
    warp = P[:, 1] * 0.9 + P[:, 0] * 0.35 + 0.10 * n + 0.02 * b
    c = c * (1 + 0.14 * np.sin(warp * 170 + 6 * tone) * t.fine(0.02))[:, None]
    hue = np.mod(warp * 4.0 + 1.3 * tone, 1.0)
    tint = L.mix(L.mix((92, 34, 96), (30, 84, 112), L.step(0.0, 0.4, hue)), (128, 62, 52), L.step(0.5, 0.85, hue))
    c = L.mix(c, tint, L.step(0.10, 0.70, up) * 0.34 * sheen * L.step(0.30, 0.75, tone2))
    c = L.mix(c, np.asarray((134, 142, 172), F) * bright, L.step(0.62, 0.90, up) * (0.10 + 0.62 * tone ** 2) * flat)
    c = L.mix(c, np.asarray((84, 74, 122), F) * bright, L.step(0.74, 0.93, side) * 0.36)
    edge = (1 - flat) * L.step(-0.016, -0.006, top)                                  # chanfrein : filet clair, rouge par transparence
    c = L.mix(c, L.mix((96, 14, 24), (170, 160, 178), L.step(0.25, 0.80, up)), edge * 0.72)
    rim = wall - F(mosaic.gap / 2)
    c = through(c, L.step(0.026, 0.004, rim + 0.008 * b) * 0.42 * hot * flat, colors)
    deep = (1 - flat) * L.step(-0.012, -0.030, top)
    return L.mix(c, G.heat(0.24 + 0.42 * L.step(-0.016, -0.050, top) + 0.2 * b, colors), deep * 0.95), 0.0005 * wave * flat


# --- Lames de verre ---------------------------------------------------------------------------------------------

EDGE = 0.060                                        # demi-largeur de la tuile des lames


def shard(bag, mat, points, width, thick, face, g, n=10, shape=((0, 0.66), (0.22, 1.0), (0.60, 0.80), (0.86, 0.40), (1.0, 0.0)), jag=0.09, meander=0.24):
    """Lame éclatée à deux tranchants : quatre points par section, l'arête du milieu serpente, le fil
    est dentelé ; chaque triangle est une facette. S se compte depuis la pointe."""
    import opus_peinture as T
    P = L.spline(np.asarray(points, float), n * 6)
    s = np.concatenate([[0], np.cumsum([g.uniform(0.55, 1.45) for _ in range(n - 1)])])
    s /= s[-1]
    P = np.stack([np.interp(s, np.linspace(0, 1, n * 6), P[:, k]) for k in range(3)], 1)
    w = width * np.interp(s, *np.array(shape).T) + 0.0012
    h = thick * np.interp(s, (0, 0.25, 0.7, 1.0), (0.80, 1.0, 0.72, 0.04)) + 0.0010
    T_, N, D = L.frames(P, L.unit(face))
    rows, turn = [], [g.choice((-1, 1)), g.choice((-1, 1))]
    for i in range(n):
        a, b = 1 + jag * (g.uniform(-1, 1) + (i % 2) - 0.5), 1 + jag * (g.uniform(-1, 1) - (i % 2) + 0.5)
        turn = [-q if g.random() < 0.66 else q for q in turn]
        m1, m2 = (meander * q * g.uniform(0.1, 1.15) for q in turn)
        slip = T_[i] * w[i] * 0.10 * g.uniform(-1, 1)
        rows.append([P[i] + D[i] * w[i] * a + slip, P[i] + D[i] * w[i] * m1 + N[i] * h[i] * g.uniform(0.85, 1.15),
                     P[i] - D[i] * w[i] * b - slip, P[i] + D[i] * w[i] * m2 - N[i] * h[i] * g.uniform(0.85, 1.15)])
    S = L.arc_length(P)
    bag.grid(mat, np.array(rows)[::-1], (S[-1] - S)[::-1] + T.VARIANT * g.randrange(3), np.array([EDGE, 0, -EDGE, 0, EDGE]), closed=True, caps=True)
    return P


def shard_paint(colors=CRIMSON, seed=0, glow=1.0):
    """Tuile des lames : éclats partis des deux tranchants, ondes, reflets, fil et pointe où passe le
    feu. S depuis la pointe, V en travers (±EDGE)."""
    def paint(t):
        S, V_ = t.S, t.V
        P = np.stack([S, V_, S * 0 + seed * 0.7], 1).astype(F)
        b = L.fbm(P, 40, 3, seed)
        n = L.fbm(P, 9, 3, seed + 1)
        e = F(EDGE) - np.abs(V_)
        k = (V_ > 0).astype(F)
        ds = F(0.044)
        x = (S + 0.45 * e + 0.006 * n) / ds + 0.5 * k
        i = np.floor(x)
        f = x - i - 0.5
        tone, tone2 = G.hashed(i, k * 3 + 1, seed), G.hashed(i, k * 5 + 2, seed + 1)
        d = np.hypot(f * ds, e + 0.004)
        wave = np.sin(d / F(0.0066) * F(math.tau) * (1 - 4 * d) + 1.5 * b) * np.exp(-d / F(0.030))
        ang = (tone2 - 0.5) * 2.2 + 1.1
        lit = np.cos(ang) * f * 2 + np.sin(ang) * (e / EDGE * 2 - 1) + 0.16 * wave + 0.10 * n
        c = L.mix((9, 8, 12), (42, 37, 52), np.clip(0.15 + 0.8 * tone * L.step(-0.6, 0.6, lit) + 0.2 * n, 0, 1))
        hue = np.mod(S * 3.1 + 0.8 * tone + 2 * n, 1.0)
        tint = L.mix(L.mix((92, 34, 96), (30, 84, 112), L.step(0.0, 0.4, hue)), (128, 62, 52), L.step(0.5, 0.85, hue))
        c = L.mix(c, tint, L.step(0.0, 0.7, lit) * 0.26)
        c = L.mix(c, (142, 150, 180), L.step(0.36, 0.62, lit) * L.step(1.15, 0.80, lit) * (0.12 + 0.60 * tone))
        c = L.mix(c, (4, 4, 6), L.step(0.32, 0.49, f) * 0.6)
        c = L.mix(c, (132, 138, 166), L.step(-0.36, -0.49, f) * 0.34)
        c = L.mix(c, (150, 156, 184), L.step(0.0060, 0.0010, np.abs(V_)) * 0.30)
        fire = np.maximum(L.step(0.020, 0.001, e + 0.008 * b) * 0.85, L.step(0.150, 0.010, S + 0.03 * n) * 0.90) * glow
        c = through(c, fire, colors)
        c = L.mix(c, colors[3], L.step(0.0042, 0.0012, e) * 0.45 * glow)
        return c, 0.0006 * wave
    return paint
