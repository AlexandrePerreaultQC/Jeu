"""Orgues de basalte d'Opus : des colonnes à facettes, serrées en nid d'abeilles irrégulier et de
hauteurs inégales, qui sortent de la chair ; la peau autour gonfle, se fend et devient pierre.
Volume (pour gonfler la peau), maille nette et peinture viennent des mêmes nombres."""
import math
import random

import numpy as np

import opus_lib as L
import opus_matieres as M

F = np.float32


def _clip(poly, m, n, label):
    """Coupe un polygone [(point, étiquette du côté qui le suit)] par une droite ; garde le côté
    opposé à n."""
    out = []
    for i in range(len(poly)):
        (p, lp), (q, _) = poly[i], poly[(i + 1) % len(poly)]
        a, b = float((p - m) @ n), float((q - m) @ n)
        if a <= 0:
            out.append((p, lp))
            if b > 0:
                out.append((p + (q - p) * (a / (a - b)), label))
        elif b <= 0:
            out.append((p + (q - p) * (a / (a - b)), lp))
    return out


class Column:
    """Une colonne : polygone (repère du bouquet), voisines, bas et haut, dessus incliné, joints."""


class Organ:
    """Bouquet de colonnes. axis : vers le haut des colonnes ; across : axe x du bouquet ;
    heights(x, y, dessus, près, écart, hasard) -> (bas, haut) le long de l'axe, ou None. dessus :
    hauteur où l'axe de la colonne sort du corps (None s'il passe à côté) ; près, écart : hauteur
    où il en passe le plus près, et à quelle distance. spread : elles s'écartent vers le haut."""

    def __init__(self, body, origin, axis, across, pitch, heights, reach, spread=0.4, seed=1, jitter=0.17, gap=0.0028, first=0, span=1.0, joint=0.11, tilt=0.16):
        self.a = L.unit(axis)
        u = np.asarray(across, float)
        self.u = L.unit(u - self.a * (u @ self.a))
        self.v = np.cross(self.a, self.u)
        self.o, self.spread, self.first, self.pitch = np.asarray(origin, float), spread, first, pitch
        g = random.Random(seed)
        n = int(reach / pitch) + 3
        seeds = []
        for j in range(-n, n + 1):
            for i in range(-n, n + 1):
                seeds.append(np.array([pitch * (i + 0.5 * (j % 2)) + g.uniform(-1, 1) * jitter * pitch, pitch * 0.866 * j + g.uniform(-1, 1) * jitter * pitch]))
        hs = np.arange(-span, span, 0.006)
        self.columns, rank = [], {}
        for i, c in enumerate(seeds):
            if math.hypot(*c) > reach + pitch:
                continue
            d = body.value(self.at(np.repeat(c[None], len(hs), 0), hs))
            k = int(np.argmin(d))
            inside = np.nonzero(d < 0)[0]
            got = heights(c[0], c[1], float(hs[inside[-1]]) if len(inside) else None, float(hs[k]), float(d[k]), g)
            if got is None or got[1] - got[0] < 0.01:
                continue
            R = 1.3 * pitch
            poly = [(c + R * np.array(q, float), -1) for q in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            for j in sorted(range(len(seeds)), key=lambda j: float(((seeds[j] - c) ** 2).sum()))[1:13]:
                way = seeds[j] - c
                ln = float(np.linalg.norm(way))
                poly = _clip(poly, c + way * 0.5 - way / ln * gap, way / ln, j)
            while len(poly) > 4:  # côtés trop courts : fondus
                e = [float(np.linalg.norm(poly[(q + 1) % len(poly)][0] - poly[q][0])) for q in range(len(poly))]
                q = int(np.argmin(e))
                if e[q] > 0.27 * pitch:
                    break
                r = (q + 1) % len(poly)
                poly[r] = ((poly[q][0] + poly[r][0]) / 2, poly[r][1])
                del poly[q]
            col = Column()
            col.c, col.poly, col.labels = c, np.array([p for p, _ in poly]), [l for _, l in poly]
            col.low, col.high = got
            steep = tilt * (2.4 if g.random() < 0.22 else 1.0)  # quelques dessus cassés en biais
            col.tilt = (g.uniform(-1, 1) * steep, g.uniform(-1, 1) * steep)
            col.tone, col.seed = g.random(), g.randrange(10 ** 6)
            col.chip = g.randrange(len(poly)) if g.random() < 0.75 else -1
            col.joints, z = [], got[1] - joint * g.uniform(0.45, 1.2)
            while z > got[0] + 0.02:
                col.joints.append(z)
                z -= joint * g.uniform(0.7, 1.6)
            rank[i] = len(self.columns)
            self.columns.append(col)
        for col in self.columns:
            col.near = [rank.get(j, -1) for j in col.labels]

    def at(self, xy, h):
        """Repère du bouquet -> jeu."""
        xy = np.atleast_2d(np.asarray(xy, float))
        h = np.broadcast_to(np.asarray(h, float), (len(xy),))
        k = 1 + self.spread * h
        return self.o + self.a * h[:, None] + (self.u * xy[:, :1] + self.v * xy[:, 1:]) * k[:, None]

    def local(self, p):
        q = np.asarray(p, float) - self.o
        h = q @ self.a
        k = 1 + self.spread * h
        return (q @ self.u) / k, (q @ self.v) / k, h

    def top(self, col, xy):
        """Hauteur du dessus incliné d'une colonne."""
        xy = np.atleast_2d(xy)
        return col.high + (xy[:, 0] - col.c[0]) * col.tilt[0] + (xy[:, 1] - col.c[1]) * col.tilt[1]

    def summit(self, i, sink=0.0):
        """Milieu du dessus de la colonne i."""
        return self.at(self.columns[i].c, self.columns[i].high - sink)[0]

    def carve(self, *fields, margin=0.13):
        """Ajoute les colonnes à des volumes (distances justes jusqu'à margin)."""
        for col in self.columns:
            P0, P1 = self.at(col.poly, col.low), self.at(col.poly, col.high)
            mid = self.at(col.c, (col.low + col.high) / 2)[0]
            planes = [(self.a, float((P1 @ self.a).mean())), (-self.a, -float((P0 @ self.a).mean()))]
            for k in range(len(P0)):
                a, b, c = P0[k], P0[(k + 1) % len(P0)], P1[k]
                n = L.unit(np.cross(b - a, c - a))
                n = n if (a - mid) @ n > 0 else -n
                planes.append((n, float(a @ n)))

            def fn(X, Y, Z, planes=planes):
                best = None
                for n, d in planes:
                    q = X * F(n[0]) + Y * F(n[1]) + Z * F(n[2]) - F(d)
                    best = q if best is None else np.maximum(best, q)
                return best
            both = np.concatenate([P0, P1])
            for f in fields:
                f.shape(fn, both.min(0) - margin, both.max(0) + margin, 0.003)

    def build(self, bag, mat, body, sink=0.012, bevel=0.0075):
        """Maille : par tronçons un peu décalés, sans les faces noyées dans la chair ou cachées
        entre deux colonnes. Le dégradé G porte le numéro de la colonne."""
        for i, col in enumerate(self.columns):
            g = random.Random(col.seed)
            m = len(col.poly)
            proud = body.value(self.at(col.poly, col.high))
            if ((proud > 0.004).mean() < 0.6 or proud.max() < min(0.020, 0.30 * self.pitch)) and (body.value(self.at(col.poly, col.low)) > 0).mean() < 0.6:
                continue  # noyée dans la chair : il n'en dépasserait qu'un éclat
            ident = float(self.first + i)
            edge = np.concatenate([[0], np.cumsum(np.linalg.norm(np.roll(col.poly, -1, 0) - col.poly, axis=1))])
            cuts = [col.low] + [z for z in sorted(col.joints) if col.low + 0.02 < z < col.high - 0.02] + [col.high]
            for s in range(len(cuts) - 1):
                last = s == len(cuts) - 2
                shift = np.array([g.uniform(-1, 1), g.uniform(-1, 1)]) * 0.040 * self.pitch * (s > 0)
                grow = 1 - g.uniform(0.0, 0.060) * (s > 0)
                xy = col.c + (col.poly - col.c) * grow + shift
                h0 = cuts[s] - (0.004 if s else 0.0)
                up_ = self.top(col, xy) if last else np.full(m, cuts[s + 1])
                h1 = up_ - (bevel if last else 0.0)
                if last and col.chip >= 0:
                    h1[col.chip] -= self.pitch * g.uniform(0.12, 0.40)
                zs = np.linspace(h0, float(h1.mean()), 7)
                verts, faces, uvs = [], [], []
                for k in range(m):
                    l = (k + 1) % m
                    probe = np.concatenate([self.at(np.repeat((xy[k] * (1 - q) + xy[l] * q)[None], 7, 0), zs) for q in (0.05, 0.5, 0.95)])
                    seen = (body.value(probe) > -sink).reshape(3, 7).any(0)
                    j = col.near[k]
                    if j >= 0:
                        other = self.columns[j]
                        seen &= (zs < other.low + 0.014) | (zs > other.high - 0.030)
                    if not seen.any():
                        continue
                    w = np.nonzero(seen)[0]
                    a0, a1 = max(w[0] - 1, 0), min(w[-1] + 1, 6)
                    lo = zs[a0]
                    hk, hl = (h1[k], h1[l]) if a1 == 6 else (zs[a1], zs[a1])
                    b = len(verts)
                    verts += list(self.at(np.array([xy[k], xy[l], xy[l], xy[k]]), np.array([lo, lo, hl, hk])))
                    faces.append((b, b + 1, b + 2, b + 3))
                    uvs += [(lo, edge[k]), (lo, edge[k + 1]), (hl, edge[k + 1]), (hk, edge[k])]
                centre = self.at(col.c + shift, float(up_.mean()))
                if float(body.value(centre)[0]) > -sink * 0.5:  # dessus : chanfrein, puis éventail
                    inner = col.c + shift + (xy - col.c - shift) * (1 - (bevel * 1.25 / (0.5 * self.pitch)) if last else 1.0)
                    if last and col.chip >= 0:
                        inner[col.chip] = col.c + shift + (inner[col.chip] - col.c - shift) * g.uniform(0.62, 0.86)
                    b = len(verts)
                    top = self.top(col, inner) if last else np.full(m, cuts[s + 1])
                    ring = [list(self.at(xy, h1)), list(self.at(inner, top))] if last else [list(self.at(xy, top))]
                    verts += [p for r in ring for p in r] + [self.at(col.c + shift, float(top.mean()) + (g.uniform(-0.05, 0.04) * self.pitch if last else 0.0))[0]]
                    flat = lambda p: (float(p[0]) + 20.0, float(p[1]) + 20.0 * (i + 1))
                    if last:
                        for k in range(m):
                            l = (k + 1) % m
                            faces.append((b + k, b + l, b + m + l, b + m + k))
                            uvs += [flat(col.c + (q - col.c) * f) for q, f in ((xy[k], 1.1), (xy[l], 1.1), (inner[l], 1.0), (inner[k], 1.0))]
                    base = b + (m if last else 0)
                    pts = inner if last else xy
                    for k in range(m):
                        l = (k + 1) % m
                        faces.append((base + k, base + l, base + m))
                        uvs += [flat(pts[k]), flat(pts[l]), flat(col.c + shift)]
                if s == 0 and float(body.value(self.at(col.c, col.low))[0]) > -sink * 0.5:  # bout cassé, visible par-dessous
                    b = len(verts)
                    verts += list(self.at(xy, h0)) + [self.at(col.c, h0 + 0.25 * self.pitch)[0]]
                    flat = lambda p: (float(p[0]) + 40.0, float(p[1]) + 20.0 * (i + 1))
                    for k in range(m):
                        l = (k + 1) % m
                        faces.append((b + l, b + k, b + m))
                        uvs += [flat(xy[l]), flat(xy[k]), flat(col.c)]
                if faces:
                    bag.add(mat, np.array(verts), faces, uvs, np.full(len(verts), ident))


def basalt(t, organs, body, low=(39, 37, 39), high=(98, 93, 89), worn=(154, 147, 136), seed=0, wax=(), flames=()):
    """Basalte : stries de refroidissement en travers, joints, arêtes usées, coulures, lichens.
    wax : [(numéro G, point du dessus, rayon)] : une bougie y a coulé ; flames : points éclairés."""
    P = t.P
    n = L.pmap(lambda p: L.fbm(p, 7, 4, seed + 1), P)
    f = L.pmap(lambda p: L.fbm(p, 46, 3, seed + 2), P)
    grain = L.pmap(lambda p: L.gnoise(p * 210, seed + 3), P)
    pits = L.step(0.26, 0.08, L.pmap(lambda p: L.cells(p, 105, seed + 4), P)[0]) * L.step(-0.1, 0.3, n + 0.5 * f)
    c = L.mix(low, high, L.step(-0.52, 0.52, n + 0.45 * f))
    h = 0.0007 * f + 0.0003 * grain
    ident = np.round(t.G).astype(int)
    flows = {}
    for number, at, r in wax:
        flows.setdefault(number, []).append((np.asarray(at, float), r))
    for organ in organs:
        for i, col in enumerate(organ.columns):
            m = np.nonzero(ident == organ.first + i)[0]
            if len(m) == 0:
                continue
            x, y, z = organ.local(P[m])
            flat = np.abs(t.F[m] @ organ.a.astype(F)) > 0.55
            xy = np.stack([x, y], 1)
            corner = np.min([np.hypot(x - q[0], y - q[1]) for q in col.poly], 0)
            nxt = np.roll(col.poly, -1, 0)
            side = np.full(len(m), 9.0)
            for a, b in zip(col.poly, nxt):
                d = (b - a) / (np.linalg.norm(b - a) + 1e-9)
                side = np.minimum(side, np.abs((x - a[0]) * d[1] - (y - a[1]) * d[0]))
            drop = organ.top(col, xy) - z
            wob, tone = f[m], 0.78 + 0.46 * col.tone
            k = c[m] * tone
            # stries en travers, fines et irrégulières
            s = L.step(0.84, 0.985, L.ridges(np.stack([x * 15, y * 15, z * 62 + 0.8 * wob], 1).astype(F), 1.0, 1, col.seed % 97))
            where = L.step(-0.35, 0.35, L.gnoise(np.stack([x * 12, y * 12, z * 7], 1).astype(F), col.seed % 89)) * ~flat
            k = k * (1 - 0.24 * s * where + 0.11 * grain[m] + 0.10 * f[m])[:, None]
            k = L.mix(k, k * 0.50, pits[m] * 0.6)
            hm = h[m] - 0.0009 * s * where - 0.0012 * pits[m]
            # coulures : traînées claires et sombres le long
            run = L.gnoise(np.stack([np.arctan2(y - col.c[1], x - col.c[0]) * 3.4, z * 1.7 + col.seed % 50, z * 0], 1).astype(F), 7 + col.seed % 31)
            k = L.mix(k, k * 0.62, L.step(0.10, 0.42, run) * ~flat * 0.8)
            k = L.mix(k, (138, 136, 130), L.step(0.22, 0.55, -run + 0.25 * wob) * ~flat * 0.34)
            # joints entre tronçons
            for zj in col.joints:
                d = np.abs(z - zj - 0.0016 * wob)
                gap = L.step(0.0036, 0.0010, d) * ~flat
                k = L.mix(k, (20, 19, 21), gap * 0.88)
                k = L.mix(k, worn, L.step(0.0100, 0.0044, d) * (1 - gap) * ~flat * L.step(-0.3, 0.3, wob) * 0.42)
                hm = hm - 0.0028 * gap
            # arêtes usées, dessus poussiéreux
            edge = np.where(flat, L.step(0.0100, 0.0010, side + 0.0045 * wob), np.maximum(L.step(0.0100, 0.0008, corner + 0.0050 * wob), L.step(0.0120, 0.0015, drop + 0.0060 * wob)))
            k = L.mix(k, np.asarray(worn, F) * (0.86 + 0.24 * col.tone), edge * 0.66)
            k = np.where(flat[:, None], L.mix(k, (120, 117, 108), 0.40), k)
            if organ.first + i in flows:
                for at, r in flows[organ.first + i]:
                    d = np.linalg.norm((P[m] - at) - ((P[m] - at) @ organ.a)[:, None] * organ.a, axis=1)
                    pool = L.step(r * 2.3, r * 2.0, d + 0.012 * L.gnoise(P[m] * 55, 5)) * flat
                    lane = L.gnoise(np.stack([t.V[m] * 64, z * 0 + col.seed % 40, z * 3.0], 1).astype(F), 9)
                    long_ = organ.pitch * (0.15 + 2.6 * np.clip(lane, 0, 1))
                    run = L.step(0.0, 0.09, lane - 0.10 - 0.46 * np.clip(drop / long_, 0, 2) ** 1.6) * ~flat * (drop > -0.02)
                    on = np.maximum(pool, run)
                    k = L.mix(k, L.mix((122, 104, 76), (196, 179, 140), L.step(0.05, 0.50, np.where(flat, 0.3 + 0.4 * wob, lane))), on * 0.95)
                    hm = hm * (1 - on) + 0.0030 * on * np.sqrt(np.clip(np.where(flat, 0.6, lane * 2.2), 0, 1))
            c[m], h[m] = k, hm
    c2, h2 = M.lichens(t, c, h, (150, 154, 132), 0.24, 24, seed + 40, second=(132, 138, 120))
    c2, h2 = M.lichens(t, c2, h2, (164, 112, 48), 0.13, 30, seed + 50)
    keep = np.zeros(len(t), F)
    for number in flows:
        keep = np.maximum(keep, (ident == number).astype(F))
    c, h = L.mix(c2, c, keep), h2 * (1 - keep) + h * keep
    # le pied : terreux, dans l'ombre de la chair
    foot = L.step(0.050, 0.004, body.value(P) + 0.020 * n)
    return candlelit(P, L.mix(c, c * np.array([0.72, 0.58, 0.52], F), foot * 0.85), flames), h


def candlelit(P, c, flames, reach=0.085):
    """Lueur chaude des flammes sur ce qui les entoure."""
    w = np.zeros(len(P), F)
    for f in flames:
        w += np.exp(-(np.linalg.norm(P - np.asarray(f, F), axis=1) / reach) ** 1.6)
    w = np.clip(w, 0, 1.2)[:, None]
    return c * (1 + w * np.array([0.62, 0.26, -0.06], F)) + w * np.array([22, 9, 0], F)


class Shards:
    """Éclats : autour de points semés sur la peau, la surface se casse en facettes presque planes.
    gap(points) : écart entre points semés ; where(points) : vrai là où il en faut."""

    def __init__(self, field, lo, hi, gap, where, seed=1, tilt=0.10, tries=26000):
        g = np.random.default_rng(seed)
        p = field.settle(g.uniform(lo, hi, (tries, 3)))
        p = p[(np.abs(field.value(p)) < 0.003) & np.all((p >= np.asarray(lo) - 0.01) & (p <= np.asarray(hi) + 0.01), 1)]
        p = p[where(p)]
        far, chosen = gap(p), []
        for i in range(len(p)):
            if all(float(((p[i] - p[j]) ** 2).sum()) > far[i] ** 2 for j in chosen):
                chosen.append(i)
        self.s = p[chosen].astype(F) if chosen else np.zeros((1, 3), F) + 99
        n = field.normal(self.s, 0.012) + g.normal(0, tilt, self.s.shape)
        self.n = (n / np.linalg.norm(n, axis=1, keepdims=True)).astype(F)
        self.tone = g.random(len(self.s)).astype(F)

    def __call__(self, p):
        """(numéro, voisin, distance au bord de l'éclat, écart au plan de l'éclat)."""
        def some(q):
            d = ((q[:, None, :] - self.s[None]) ** 2).sum(2)
            i = np.argpartition(d, 1, axis=1)[:, :2]
            e = np.take_along_axis(d, i, 1)
            swap = e[:, 0] > e[:, 1]
            i[swap] = i[swap][:, ::-1]
            e = np.sort(e, 1)
            wide = np.linalg.norm(self.s[i[:, 0]] - self.s[i[:, 1]], axis=1)
            return np.stack([i[:, 0].astype(F), i[:, 1].astype(F), (e[:, 1] - e[:, 0]) / (2 * wide + 1e-6), ((q - self.s[i[:, 0]]) * self.n[i[:, 0]]).sum(1)], 1).astype(F)
        if len(self.s) < 2:
            return np.zeros(len(p), int), np.zeros(len(p), int), np.ones(len(p), F), np.zeros(len(p), F)
        out = L.pmap(some, np.asarray(p, F), size=30000)
        return out[:, 0].astype(int), out[:, 1].astype(int), out[:, 2], out[:, 3]

    def split(self, i, j):
        """Hasard (0 à 1) propre à chaque bord entre deux éclats : certains sont fendus, d'autres non."""
        a, b = np.minimum(i, j).astype(np.int64), np.maximum(i, j).astype(np.int64)
        return (((a * 7919 + b * 104729) % 1013) / 1012.0).astype(F)


def crusted(t, c, h, w, shards, noise, low=(46, 43, 43), high=(106, 99, 92), crack=(20, 16, 15), reach=None):
    """Peau qui devient pierre : w (0 à 1) part de pierre ; quelques fentes courent plus loin dans
    la chair (reach), de plus en plus fines."""
    far = w if reach is None else reach
    m = np.nonzero(far > 0.01)[0]
    if len(m) == 0:
        return c, h
    P = t.P[m]
    bent = P + 0.0045 * np.stack([L.gnoise(P * 48, 60 + k) for k in range(3)], 1) + 0.0016 * np.stack([L.gnoise(P * 150, 64 + k) for k in range(3)], 1)
    i, j, edge, _ = shards(bent)
    f = L.pmap(lambda p: L.fbm(p, 40, 3, 71), P)
    g = L.pmap(lambda p: L.gnoise(p * 210, 72), P)
    pits = L.step(0.30, 0.08, L.pmap(lambda p: L.cells(p, 120, 73), P)[0])
    luck = shards.split(i, j)
    stone = L.mix(low, high, L.step(-0.5, 0.5, noise[m] * 1.3 + 0.9 * f)) * (0.84 + 0.30 * shards.tone[i])[:, None]
    stone = L.mix(stone, stone * 1.35 + 8, L.step(0.35, 0.8, g) * 0.45)
    stone = L.mix(stone, stone * 0.55, pits * 0.55)
    part = L.step(0.30, 0.62, w[m] + 0.55 * (shards.tone[i] - 0.5) + 0.10 * f)
    k = L.mix(c[m], stone, part * 0.95)
    # une fente sur trois reste fermée dans la pierre ; dans la chair, une sur trois s'ouvre
    open_ = L.step(-0.06, 0.06, 0.28 + 0.46 * part - luck)
    wide = (0.0009 + 0.0019 * part) * (0.75 + 0.9 * np.clip(noise[m] + 0.5, 0, 1))
    seen = np.maximum(wide, 1.1 * t.R[m])  # jamais plus fine que le grain de l'image : elle pâlit plutôt
    line = L.step(seen, seen * 0.25, edge + 0.0010 * f) * open_ * L.step(0.05, 0.55, far[m]) * (wide / seen) ** 0.7
    rim = L.step(0.0065, 0.0025, edge + 0.0030 * f) * part * open_ * L.step(-0.35, 0.35, f + 0.3 * g)
    k = L.mix(k, (146, 138, 126), rim * 0.40)
    c[m] = L.mix(k, crack, line * (0.55 + 0.40 * part))
    h[m] = h[m] * (1 - part) + (0.0015 * f + 0.0006 * g - 0.0012 * pits) * part - (0.0014 + 0.0016 * part) * line
    c2, h2 = M.lichens(t, c, h, (150, 154, 132), 0.20, 26, 81, second=(170, 118, 52))
    on = np.zeros(len(t), F)
    on[m] = part
    return L.mix(c, c2, on), h * (1 - on) + h2 * on
